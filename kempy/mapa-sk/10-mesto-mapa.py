# Plochá mapa „Kemp a mesto“ v štýle reliéfu: rovnaké farby aj svetlo zo severozápadu, budovy a stromy s jemným tieňom. Bez Blendera, asi minúta.
#   python kempy/mapa-sk/10-mesto-mapa.py        -> web/mapa/mesto.webp a web/mapa/mesto.json (prevod polohy na pixel, popisky)
import json, math, os, pickle, time
import numpy as np
from PIL import Image, ImageDraw
import farby
from mapa import DATA, HERE, N, proj, rozsah_ok
from rastre import rozmaz, vzorka
T0 = time.time(); M = N['mesto']; W, H = M['obraz']; SS = 2; w, h = W * SS, H * SS; WEB = os.path.normpath(os.path.join(HERE, '..', N['kemp']['slug'], 'web', 'mapa')); D = pickle.load(open(os.path.join(DATA, 'mesto-osm.pkl'), 'rb')); F = json.load(open(os.path.join(HERE, 'farby.json'), encoding='utf-8'))
def pis(*a): print('[%3.0f s]' % (time.time() - T0), *a, flush=True)
# prevod: x = (dĺžka − lon0) · kx, y = (lat0 − šírka) · ky; sever je presne hore
f0 = math.radians(M['stred'][0]); ml, mb = 111412.84 * math.cos(f0) - 93.5 * math.cos(3 * f0), 111132.92 - 559.82 * math.cos(2 * f0) + 1.175 * math.cos(4 * f0); m = M['vyska_km'] * 1000 / H; KX, KY = ml / m, mb / m; LON0, LAT0 = M['stred'][1] - W / 2 / KX, M['stred'][0] + H / 2 / KY
P = lambda lo, la: ((lo - LON0) * KX * SS, (LAT0 - la) * KY * SS); q = m / SS                              # q = metrov na pixel pracovného obrazu
hx = lambda s: tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)); body = lambda r: [P(*b) for b in r]
A = Image.new('RGB', (w, h), hx(M['farby']['zem'])); d = ImageDraw.Draw(A); C = M['farby']
def plocha(dr, p, f, diera=None):
    for r in p['von']: dr.polygon(body(r), fill=f)
    if p['dnu'] and diera is not None: [dr.polygon(body(r), fill=diera) for r in p['dnu']]
def trieda(t):
    if t.get('natural') == 'water' or t.get('landuse') in ('reservoir', 'basin') or t.get('waterway') in ('riverbank', 'dock') or t.get('leisure') == 'swimming_pool': return 'voda'
    if t.get('natural') == 'wood' or t.get('landuse') == 'forest': return 'les'
    if t.get('leisure') in ('park', 'garden') or t.get('landuse') in ('cemetery',): return 'park'
    if t.get('leisure') in ('pitch', 'track', 'golf_course', 'stadium'): return 'ihrisko'
    if t.get('landuse') in ('grass', 'meadow', 'village_green', 'recreation_ground', 'orchard', 'vineyard', 'allotments') or t.get('natural') in ('grassland', 'scrub', 'heath') or t.get('tourism') in ('camp_site', 'caravan_site'): return 'trava'
    if t.get('landuse') in ('residential', 'education', 'institutional', 'religious') or t.get('amenity') in ('school', 'kindergarten', 'hospital', 'college'): return 'obytne'
    if t.get('landuse') in ('industrial', 'commercial', 'retail', 'railway', 'garages', 'construction', 'brownfield', 'farmyard'): return 'priemysel'
    if t.get('natural') in ('sand', 'beach'): return 'piesok'
    if t.get('landuse') == 'farmland': return 'pole'
    if t.get('amenity') == 'parking' or t.get('highway') and t.get('area') == 'yes' or t.get('place') == 'square': return 'parkovisko'
PL = {k: [] for k in ('pole', 'obytne', 'priemysel', 'trava', 'park', 'les', 'ihrisko', 'piesok', 'voda', 'parkovisko')}
plo = lambda p: abs(sum(a[0] * b[1] - b[0] * a[1] for r in p['von'] for a, b in zip(r, r[1:] + r[:1]))) / 2 * ml * mb
for p in D['plochy']:
    k = trieda(p['t'])
    if k and not ('building' in p['t']): PL[k].append(p)
for k in PL: PL[k].sort(key=plo, reverse=True)
def maska(k, okraj=0):
    I = Image.new('L', (w, h), 0); e = ImageDraw.Draw(I)
    for p in PL[k]: plocha(e, p, 255, 0)
    return I
for k in ('pole', 'obytne', 'priemysel', 'trava', 'park', 'ihrisko', 'piesok'): A.paste(hx(C[k]), (0, 0), maska(k))
les, voda = maska('les'), maska('voda'); A.paste(hx(C['les']), (0, 0), les)
if M.get('areal'): ImageDraw.Draw(A).polygon([P(lo, la) for la, lo in M['areal']], fill=hx(C['areal']))                       # areál kempu, aby ho hosť na mape hneď našiel
pis('plochy')
# potoky a kanály ako čiary, potom hladiny
def ciara(dr, c, f, sir):
    b = [P(x, y) for _, x, y in c['n']]; s = max(1, round(sir / q)); dr.line(b, fill=f, width=s, joint='curve')
    if s > 2: [dr.ellipse([x - s / 2, y - s / 2, x + s / 2, y + s / 2], fill=f) for x, y in (b[0], b[-1])]
e = ImageDraw.Draw(voda)
for c in D['cesty']:
    if c['t'].get('waterway') in ('river', 'canal', 'stream') and c['t'].get('tunnel') in (None, 'no'): ciara(e, c, 255, {'river': 8, 'canal': 7, 'stream': 5}[c['t']['waterway']])
A.paste(hx(C['voda']), (0, 0), voda); A.paste(hx(C['parkovisko']), (0, 0), maska('parkovisko'))
# ulice: najprv lem všetkých, potom výplň od najmenších; mosty navrch
S = {'motorway': 24, 'motorway_link': 11, 'trunk': 22, 'trunk_link': 10, 'primary': 21, 'primary_link': 10, 'secondary': 19, 'secondary_link': 10, 'tertiary': 14, 'tertiary_link': 8, 'unclassified': 9, 'residential': 9, 'living_street': 8, 'road': 8, 'pedestrian': 8, 'service': 5, 'track': 3.6, 'cycleway': 4, 'footway': 2.6, 'path': 2.6, 'steps': 2.6, 'bridleway': 2.6}
R = [c for c in D['cesty'] if c['t'].get('highway') in S and c['t'].get('tunnel') not in ('yes', 'building_passage') and c['t'].get('area') != 'yes' and len(c['n']) > 1]; R.sort(key=lambda c: S[c['t']['highway']])
HL = lambda c: S[c['t']['highway']] >= 13; most = lambda c: c['t'].get('bridge') not in (None, 'no')
def ulice(L):
    for c in L:
        s = S[c['t']['highway']]
        if s > 4: ciara(d, c, hx(C['lem_hlavne' if s >= 13 else 'lem']), s + (4.6 if s >= 13 else 3))
        elif most(c): ciara(d, c, hx(C['lem']), s + 3)
    for c in L: ciara(d, c, hx(C['ulica'] if S[c['t']['highway']] > 4 or most(c) else C['chodnik']), S[c['t']['highway']])
d = ImageDraw.Draw(A); ulice([c for c in R if not most(c)])
for c in D['cesty']:
    if c['t'].get('railway') in ('rail', 'light_rail') and c['t'].get('service') not in ('yard', 'spur'): ciara(d, c, hx(C['kolaj']), 5.5); ciara(d, c, hx(C['kolaj_stred']), 1.6)
ulice([c for c in R if most(c)])
# cyklotrasy: vlastné cyklochodníky a cesty, po ktorých vedie značená cyklotrasa
zn = {i for t in D['trasy'] if t['t'].get('route') == 'bicycle' for i in t['c']}; cy = [c for c in D['cesty'] if c['t'].get('highway') and (c['t']['highway'] == 'cycleway' or c['id'] in zn)]
for c in cy: ciara(d, c, hx(C['cyklo_lem']), M['cyklo_m'] + 4.5)
for c in cy: ciara(d, c, hx(C['cyklo']), M['cyklo_m'])
pis('ulice', len(R), 'cyklotrasy', len(cy))
# budovy a výšky
Bu = Image.new('L', (w, h), 0); e = ImageDraw.Draw(Bu); r2 = ImageDraw.Draw(A); nb = 0
def vyska(p):
    t = p['t']
    try: return float(t['height'].replace('m', '').replace(',', '.'))
    except (KeyError, ValueError): pass
    try: return float(t['building:levels']) * 3.1 + 1.5
    except (KeyError, ValueError): return {'apartments': 16, 'hotel': 15, 'hospital': 16, 'church': 15, 'industrial': 9, 'warehouse': 9, 'retail': 8, 'supermarket': 7, 'garage': 3, 'garages': 3, 'shed': 3, 'hut': 3, 'roof': 5}.get(t.get('building'), 6.5 if plo(p) < 260 else 9)
for p in sorted((p for p in D['plochy'] if p['t'].get('building') not in (None, 'no')), key=vyska):
    v = min(vyska(p), 45); plocha(e, p, int(min(255, v * 5)), 0); f = hx(C['budova_velka' if plo(p) > 1500 else 'budova']); nb += 1
    for r in p['von']: r2.polygon(body(r), fill=f)
    for r in p['dnu']: r2.polygon(body(r), fill=hx(C['dvor']))
pis('budovy', nb)
# ---- výškové pole: terén + budovy + koruny stromov
xs, ys = (np.arange(w) + .5) / SS / KX + LON0, LAT0 - (np.arange(h) + .5) / SS / KY; dem = rozmaz(np.load(os.path.join(DATA, 'dem-ok.npy')), 2.2); k = 16; X, Y = np.meshgrid(xs[::k], ys[::k]); px, py = proj(Y, X); z = vzorka(dem, rozsah_ok(), N['okolie']['dem_m'], px, py, True); del dem
Z = np.asarray(Image.fromarray(z.astype(np.float32)).resize((w, h), Image.BICUBIC, box=(0, 0, w / k, h / k)), np.float32) * M['prevysenie']; les = np.asarray(les, np.float32) / 255; voda = np.asarray(voda, np.float32) / 255
def koruny(cell, seed):
    """koruny stromov: v každej bunke mriežky jeden kopček na náhodnom mieste; vráti výšku 0–1 a náhodný odtieň"""
    g = np.random.default_rng(seed); gw, gh = int(w / cell) + 3, int(h / cell) + 3; jx, jy, rr, od = (g.random((gh, gw), np.float32) for _ in range(4)); V, O = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32); x = np.arange(w, dtype=np.float32) / cell; ix = x.astype(int)
    for y0 in range(0, h, 512):
        y = np.arange(y0, min(h, y0 + 512), dtype=np.float32) / cell; iy = y.astype(int); b, o = np.zeros((len(y), w), np.float32), np.zeros((len(y), w), np.float32)
        for a in range(3):
            for c in range(3):
                r, s = (iy + a)[:, None], (ix + c)[None, :]; dx, dy = x[None, :] - (s - 1 + jx[r, s]), y[:, None] - (r - 1 + jy[r, s]); v = 1 - (dx * dx + dy * dy) / (.62 + .30 * rr[r, s]) ** 2; n = v > b; b = np.where(n, v, b); o = np.where(n, od[r, s], o)
        V[y0:y0 + 512], O[y0:y0 + 512] = np.sqrt(np.maximum(b, 0)), o
    return V, O
kv, ko = koruny(M['strom_m'] / q, 4); par = np.asarray(maska('park'), np.float32) / 255 * (ko > .62); dom = np.asarray(Bu, np.float32) / 5; volno = np.asarray(A.convert('L')); str_ = np.maximum(les, par * .0); lb = rozmaz(les, 1.2)
bl = np.zeros((h, w), np.uint8); S1 = Image.fromarray(bl); e = ImageDraw.Draw(S1)                                    # jednotlivé stromy a stromoradia z OSM
for b in D['body']:
    if b['t'].get('natural') == 'tree': x, y = P(b['lon'], b['lat']); r = 4.2 / q; e.ellipse([x - r, y - r, x + r, y + r], fill=255)
for c in D['cesty']:
    if c['t'].get('natural') == 'tree_row' or c['t'].get('barrier') == 'hedge': ciara(e, c, 255, 7 if 'natural' in c['t'] else 2.5)
stm = np.asarray(S1, np.float32) / 255 * (dom < .5); G = Z + dom * M['budova_nasob'] + lb * (4 + 9 * kv) * M['strom_nasob'] * (dom < .5) + rozmaz(stm, 2.0) * 9 * M['strom_nasob']; pis('vysky')
# ---- svetlo ako v Blenderi: slnko zo severozápadu s mäkkým tieňom, obloha, kúty tmavšie
V = N['vzhlad']; az, el, sila, uhol = V['slnko']; gy, gx = np.gradient(G, q); a, b = math.radians(az), math.radians(el); sl = (math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b)); n = 1 / np.sqrt(gx * gx + gy * gy + 1); dif = np.maximum((-gx * sl[0] + gy * sl[1] + sl[2]) * n, 0).astype(np.float32); del gx, gy, n
tien = np.zeros((h, w), np.float32); uh = np.linspace(el - uhol, el + uhol, 7)
for u in uh:                                                                                                       # tieň po uhlopriečke (azimut 315°): výška horizontu sa posúva po riadkoch
    c_ = math.sqrt(2) * q * math.tan(math.radians(u)); r = np.full(w, -1e9, np.float32)
    for i in range(h): r = np.concatenate([[-1e9], r[:-1]]) - c_; tien[i] += (r > G[i] + .4); r = np.maximum(r, G[i])
tien = rozmaz(tien / len(uh), 1.0) * M['tien']; kut = np.zeros((h, w), np.float32)
for s, v in ((3, .28), (9, .28), (26, .25)): kut += v * np.clip((rozmaz(G, s) - G) / (s * q * .9), 0, 1)
pis('tiene'); obl = V['obloha'] * (1 - .75 * kut); L = np.stack([dif * (1 - tien) * sila / math.pi * V['slnko_rgb'][i] + obl * V['obloha_rgb'][i] + .10 * tien for i in range(3)], -1).astype(np.float32); del kut, dif
al = (np.asarray(A, np.float32) / 255); lin = np.where(al <= .04045, al / 12.92, ((al + .055) / 1.055) ** 2.4).astype(np.float32); od = 1 + (lb * ((ko - .5) * .34 - .16 * (1 - kv)))[..., None]; lin *= od; g = np.array([int(C['strom'][i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32) ** 2.2; t = rozmaz(stm, .8)[..., None] * .9; lin = lin * (1 - t) + g * t
L = L * (1 - voda[..., None]) + voda[..., None] * np.array([sila * sl[2] / math.pi * V['slnko_rgb'][i] + V['obloha'] * V['obloha_rgb'][i] for i in range(3)], np.float32) * (1 - .35 * tien[..., None])        # hladina je rovná
x = lin * L; x = x.reshape(H, SS, W, SS, 3).mean((1, 3)); o = np.concatenate([x, np.ones((H, W, 2), np.float32)], -1); im = farby.uloz(farby.dokonci(o), os.path.join(DATA, 'obrazy', 'mesto.png'))
for k in range(84, 40, -4):
    p = os.path.join(WEB, 'mesto.webp'); im.save(p, quality=k, method=6)
    if os.path.getsize(p) <= M['najviac_kB'] * 1024: break
pis('mesto.webp', W, 'x', H, 'kvalita', k, os.path.getsize(p) // 1024, 'kB, %.2f m na pixel' % m)
# ---- prevod a popisky
Q = lambda la, lo: [round((lo - LON0) * KX, 1), round((LAT0 - la) * KY, 1)]
J = {'w': W, 'h': H, 'prevod': {'popis': 'x = (lon - lon0) * kx; y = (lat0 - lat) * ky', 'lon0': round(LON0, 8), 'lat0': round(LAT0, 8), 'kx': round(KX, 4), 'ky': round(KY, 4)}, 'metrov_na_px': round(m, 4), 'kemp': {'vychod': Q(*M['vychod']), 'brana': Q(*M['brana']), 'stred': Q(48.5765, 17.8340)}, 'popisky': [{'n': b['n'], 'd': b['d'], 'bod': Q(b['lat'], b['lon']), 'uhol': b.get('uhol', 0)} for b in M['popisky']]}
json.dump(J, open(os.path.join(WEB, 'mesto.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':')); print(json.dumps(J['prevod']), J['kemp'])
