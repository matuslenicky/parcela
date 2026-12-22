# Miesta dennej potreby pri kempe: z výberu data/mesto-vyber.json a z OpenStreetMap spraví web/data/mesto.json.
#   python kempy/mapa-sk/11-mesto-miesta.py
# Poloha, telefón a web sú z OSM. Cesta sa počíta po sieti ulíc z OSM: pešo a na bicykli od východu z kempu na cyklotrasu, autom od brány.
import heapq, json, math, os, pickle, sys
import numpy as np
from mapa import DATA, HERE, N
M = N['mesto']; D = pickle.load(open(os.path.join(DATA, 'mesto-osm.pkl'), 'rb')); WEB = os.path.normpath(os.path.join(HERE, '..', N['kemp']['slug'], 'web')); V = json.load(open(os.path.join(HERE, 'data', 'mesto-vyber.json'), encoding='utf-8')); J = json.load(open(os.path.join(WEB, 'mapa', 'mesto.json'), encoding='utf-8')); q = J['prevod']
f0 = math.radians(M['stred'][0]); ML, MB = 111412.84 * math.cos(f0) - 93.5 * math.cos(3 * f0), 111132.92 - 559.82 * math.cos(2 * f0); xy = lambda la, lo: (lo * ML, la * MB); K0 = xy(48.5765, 17.8340)
NIE = ('no', 'private'); HL = ('motorway', 'motorway_link', 'trunk', 'trunk_link')
def pesi(t, blizko):
    h = t['highway']; f = t.get('foot')
    if h in HL or h == 'construction' or f == 'no' or (t.get('access') in NIE and f not in ('yes', 'designated', 'permissive') and not blizko): return None
    if t.get('area') == 'yes' and h not in ('pedestrian', 'footway'): return None
    return {'footway': 1, 'path': 1, 'pedestrian': 1, 'cycleway': 1, 'steps': 1.1, 'residential': 1.05, 'living_street': 1.02, 'service': 1.05, 'track': 1.1, 'unclassified': 1.1, 'tertiary': 1.12, 'secondary': 1.3, 'primary': 1.35}.get(h, 1.2), 4.8, 0
def bicykel(t, blizko):
    h = t['highway']; b = t.get('bicycle'); ok = b in ('yes', 'designated', 'permissive')
    if h in HL or h == 'construction' or (t.get('access') in NIE and not ok and not blizko): return None
    if h in ('footway', 'pedestrian', 'path', 'steps') and not ok or b in ('no', 'dismount'): return None if t.get('foot') == 'no' else ({'path': 1.7, 'steps': 7}.get(h, 3.2), 11 if h == 'path' else 4.5, 0)           # tu sa bicykel vedie
    c = {'cycleway': 1, 'residential': 1.1, 'living_street': 1.1, 'service': 1.15, 'unclassified': 1.15, 'track': 1.25, 'tertiary': 1.25, 'secondary': 1.6, 'primary': 2.0, 'path': 1.05, 'footway': 1.15, 'pedestrian': 1.2}.get(h, 1.4)
    return c, 14, 1 if (t.get('oneway') == 'yes' or t.get('junction') == 'roundabout') and t.get('oneway:bicycle') != 'no' else 0
def auto(t, blizko):
    h = t['highway']; v = {'motorway': 100, 'motorway_link': 50, 'trunk': 60, 'trunk_link': 40, 'primary': 40, 'primary_link': 32, 'secondary': 40, 'secondary_link': 32, 'tertiary': 33, 'tertiary_link': 28, 'unclassified': 30, 'residential': 27, 'living_street': 14, 'service': 18}.get(h)
    if not v or t.get('access') in NIE or t.get('motor_vehicle') in NIE + ('permit', 'delivery') or t.get('vehicle') in NIE or t.get('motorcar') in NIE: return None
    return 40 / v, v, {'yes': 1, '-1': -1}.get(t.get('oneway'), 1 if t.get('junction') == 'roundabout' or h == 'motorway' else 0)

def siet(prav):
    """uzly každých najviac 12 m, aby sa miesto pripojilo k najbližšiemu bodu ulice"""
    U, X, H = {}, [], []
    def uz(k, p):
        if k not in U: U[k] = len(X); X.append(p); H.append([])
        return U[k]
    for c in D['cesty']:
        t = c['t']
        if 'highway' not in t or t['highway'] in ('proposed', 'construction', 'corridor', 'platform', 'bus_stop', 'elevator'): continue
        p0 = xy(c['n'][len(c['n']) // 2][2], c['n'][len(c['n']) // 2][1]); r = prav(t, math.hypot(p0[0] - K0[0], p0[1] - K0[1]) < 190)
        if not r: continue
        f, v, sm = r
        for (i, lo, la), (j, lo2, la2) in zip(c['n'], c['n'][1:]):
            a, b = xy(la, lo), xy(la2, lo2); d = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, math.ceil(d / 12)); u = uz(i, a)
            for s in range(1, n + 1):
                w = uz(j, b) if s == n else uz((c['id'], i, s), (a[0] + (b[0] - a[0]) * s / n, a[1] + (b[1] - a[1]) * s / n)); e = d / n
                if sm >= 0: H[u].append((w, e * f, e, e / v * 3.6))
                if sm <= 0: H[w].append((u, e * f, e, e / v * 3.6))
                elif sm and prav is bicykel: H[w].append((u, e * 3.4, e, e / 4.5 * 3.6))                     # proti jednosmerke sa bicykel vedie
                u = w
    return np.array(X), H
def cesty(prav, od):
    X, H = siet(prav); s = int(np.hypot(*(X - np.array(xy(*od))).T).argmin()); z = float(np.hypot(*(X[s] - np.array(xy(*od))))); C = {s: (0.0, z, z / (4.8 / 3.6))}; Q = [(0.0, s)]; hot = set()
    while Q:
        c, u = heapq.heappop(Q)
        if u in hot: continue
        hot.add(u); _, L, T = C[u]
        for w, e, d, t in H[u]:
            if w not in C or c + e < C[w][0] - 1e-9: C[w] = (c + e, L + d, T + t); heapq.heappush(Q, (c + e, w))
    dos = np.fromiter(C, int); XD = X[dos]
    def ciel(la, lo, najviac):
        d = np.hypot(*(XD - np.array(xy(la, lo))).T); k = np.argsort(d)[:60]; k = min((i for i in k if d[i] <= max(najviac, d[k[0]] + 1)), key=lambda i: C[int(dos[i])][0] + d[i] * 3); _, L, T = C[int(dos[k])]; return L + d[k], T + d[k] / (4.8 / 3.6), d[k]
    print(prav.__name__, 'uzlov', len(X), 'dosiahnutych', len(dos), 'start %.0f m od siete' % z); return ciel

B = {b['id']: (b['lat'], b['lon'], b['t']) for b in D['body']}
for p in D['plochy']: r = p['von'][0]; B[p['id']] = (sum(a[1] for a in r[:-1]) / max(1, len(r) - 1), sum(a[0] for a in r[:-1]) / max(1, len(r) - 1), p['t'])
P, C, A = cesty(pesi, M['vychod']), cesty(bicykel, M['vychod']), cesty(auto, M['brana']); von, chyby = [], []
minuty = lambda s: max(1, round(s / 60))
for v in V['miesta']:
    if v['osm'] not in B: chyby.append(v['id']); continue
    la, lo, t = B[v['osm']]; la, lo = v.get('lat', la), v.get('lon', lo); p, c, a = P(la, lo, 70), C(la, lo, 90), A(la, lo, 170); x, y = (lo - q['lon0']) * q['kx'], (q['lat0'] - la) * q['ky']
    tel = None if v.get('bez_telefonu') else (t.get('phone') or t.get('contact:phone') or '').split(';')[0].strip() or None; web = None if v.get('bez_webu') else (t.get('website') or t.get('contact:website') or '').split(';')[0].strip() or None
    if tel: tel = tel.replace(' ', ''); tel = tel[:4] + ' ' + (tel[4:6] + ' ' + tel[6:9] + ' ' + tel[9:11] + ' ' + tel[11:] if tel[4:6] == '33' and len(tel) == 13 else ' '.join(tel[i:i + 3] for i in range(4, len(tel), 3)))
    ul = v.get('ulica') or ' '.join(s for s in (t.get('addr:street'), t.get('addr:housenumber')) if s) or None
    m = {'id': v['id'], 'skupina': v['skupina'], 'druh': v['druh'], 'nazov': v.get('nazov') or t['name'], 'lat': round(la, 6), 'lon': round(lo, 6), 'bod': [round(x, 1), round(y, 1)], 'naMape': 0 <= x <= J['w'] and 0 <= y <= J['h'], 'ulica': ul, 'peso': {'km': round(p[0] / 1000, 1), 'min': minuty(p[1])}, 'bicykel': {'km': round(c[0] / 1000, 1), 'min': minuty(c[1])}, 'auto': {'km': round(a[0] / 1000, 1), 'min': max(1, math.ceil(a[1] / 60 + .4))}, 'telefon': tel, 'web': web, 'osm': v['osm'], 'overene': v['overene']}
    if v.get('sezona'): m['sezona'] = True
    if v.get('vkempe'): m['vKempe'] = True; m['peso'] = {'km': 0, 'min': 1}; m['bicykel'] = m['auto'] = None
    von.append(m)
por = {s: i for i, s in enumerate(V['skupiny'])}; von.sort(key=lambda m: (por[m['skupina']], m['peso']['km'], m['nazov']))
json.dump({'verzia': 1, 'datum': V['datum'], 'od': {'peso': 'vychod', 'bicykel': 'vychod', 'auto': 'brana'}, 'skupiny': V['skupiny'], 'miesta': von}, open(os.path.join(WEB, 'data', 'mesto.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print(len(von), 'miest, overenych', sum(m['overene'] for m in von), 'chyba v OSM:', chyby)
for m in von: print('%-9s %-34s %s  peso %s km %s min | bici %s | auto %s | %s %s %s' % (m['skupina'], m['nazov'][:34], '' if m['naMape'] else 'MIMO', m['peso']['km'], m['peso']['min'], m['bicykel'] and '%s km %s min' % tuple(m['bicykel'].values()), m['auto'] and '%s km %s min' % tuple(m['auto'].values()), m['ulica'], m['telefon'], 'overene' if m['overene'] else 'NEOVERENE'))
