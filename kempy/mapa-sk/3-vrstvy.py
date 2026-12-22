# Poskladá textúry 3D mapy z výšok a vrstiev OpenStreetMap.
#   python kempy/mapa-sk/3-vrstvy.py [sk] [ok] [--farby]        (--farby = len znova zafarbiť, triedy sa nečítajú odznova)
# 1. krok (triedy, pomalý): _data/scena/<v>-kod.npy = kód povrchu v dvojnásobnom rozlíšení + pomocné masky v <v>-masky.npz
# 2. krok (farby, rýchly): <v>-farba.png (RGB = farba, A = les), <v>-sklon.png (R, G = sklon terénu, B = voda, A = zástavba)
import json, os, sys, time
import numpy as np
from PIL import Image, ImageDraw
from mapa import DATA, HERE, N, rozsah_ok, rozsah_sk, unproj
from rastre import Sum, Vrstva, oblasti, rozmaz, zvacsi
VON = os.path.join(DATA, 'scena'); os.makedirs(VON, exist_ok=True); T0 = time.time(); SKLON_MAX = 2.5; SS = 2
FARBY = json.load(open(os.path.join(HERE, 'farby.json'), encoding='utf-8'))
def pis(*a): print('[%4.0f s]' % (time.time() - T0), *a, flush=True)
hx = lambda s: np.array([int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
S = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
TR = ['pole', 'luka', 'trava', 'sad', 'vinohrad', 'krovie', 'vresovisko', 'hole', 'mokrad', 'les', 'les_l', 'les_i', 'kosodrevina', 'skala', 'sutina', 'piesok', 'lom', 'obytne', 'priemysel', 'zahrady', 'park', 'ihrisko', 'letisko', 'voda']; IDX = {n: i for i, n in enumerate(TR)}
# kód povrchu: triedy bez výšky 0–31; s výškou (po 50 m, 40 stupňov): lúka, holé plochy, krovie, nezaradené; pole = 16 odtieňov × 8 výšok; les 40 – 42 (neurčený, listnatý, ihličnatý)
KL, KU, KH, KK, KP, KN, KOD = 40, 64, 128, 192, 256, 384, 512

def povodie(C):
    """veľkosť riek: dĺžka siete proti prúdu (km); línie v OSM idú po prúde a spájajú sa v spoločnom bode"""
    r = np.flatnonzero((C.tr == 30) | (C.tr == 32) | (C.tr == 31)); key = lambda p: (round(float(p[0]) * 2), round(float(p[1]) * 2)); dl, z, k, na = {}, {}, {}, {}
    for i in r:
        p = C.xy[C.zac[i]:C.zac[i + 1]]; dl[i] = float(np.hypot(*np.diff(p.astype(np.float64), axis=0).T).sum()) / 1000 * (1 if C.tr[i] == 30 else .25); z[i] = key(p[0]); k[i] = key(p[-1])
        if C.tr[i] == 30:
            for q in p: na.setdefault(key(q), i)                                                          # prítok môže ústiť aj do vnútorného bodu väčšej rieky
    for i in r: na[z[i]] = i
    dalej = {i: na.get(k[i]) for i in r}; dalej = {i: (None if j == i else j) for i, j in dalej.items()}; st = {i: 0 for i in r}
    for j in dalej.values():
        if j is not None: st[j] += 1
    L = dict(dl); q = [i for i in r if st[i] == 0]
    while q:
        i = q.pop(); j = dalej[i]
        if j is not None:
            L[j] += L[i]; st[j] -= 1
            if st[j] == 0: q.append(j)
    out = np.zeros(len(C.tr), np.float32)
    for i, v in L.items(): out[i] = v
    return out

def rozmery(v):
    sk = v == 'sk'; roz = rozsah_sk() if sk else rozsah_ok(); K = N['slovensko' if sk else 'okolie']; m = K['farba_m']; return sk, roz, K, m, round((roz[2] - roz[0]) / m), round((roz[3] - roz[1]) / m)

def vyska(v):
    sk, roz, K, m, W, H = rozmery(v); D = np.load(os.path.join(DATA, 'dem-%s.npy' % v)); return zvacsi(rozmaz(D, .6 if sk else 1.1), roz, K['dem_m'], m)      # rozmazanie: pásikovanie výškového modelu na svahoch preč

def ciary(L, ktore, roz, m, W, H, sirka, gule=False, kry=lambda i: 1.0):
    """maska čiar 0–255 v základnom rozlíšení (kreslí sa v dvojnásobnom)"""
    M = Image.new('L', (W * 2, H * 2), 0); d = ImageDraw.Draw(M)
    for i in ktore:
        w = sirka(i) / m * 2; c = L.px(i, roz, m / 2); q = round(255 * kry(i)); d.line(c, fill=q, width=max(1, round(w)), joint='curve')
        if gule and w > 3:
            for x, y in ((c[0], c[1]), (c[-2], c[-1])): d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=q)
    return np.asarray(M.resize((W, H), Image.BOX))

def triedy(v):
    sk, roz, K, m, W, H = rozmery(v); pis(v, 'triedy', W, 'x', H); P = Vrstva(os.path.join(DATA, 'osm-plochy.npz')); C = Vrstva(os.path.join(DATA, 'osm-ciary.npz')); POV = povodie(C); Z = vyska(v); pis('vysky, povodie')
    # políčka polí: súvislé kusy medzi cestami, potokmi a hranami plôch
    M = Image.new('L', (W, H), 0); d = ImageDraw.Draw(M); pole = P.v(roz, np.isin(P.tr % 100, [IDX[k] for k in ('pole', 'luka', 'vinohrad', 'sad')])); pole = pole[np.argsort(-P.pl[pole], kind='stable')]
    for i in pole: d.polygon(P.px(i, roz, m), fill=255 if P.tr[i] < 100 else 0)
    for i in pole: d.line(P.px(i, roz, m), fill=0, width=1)
    for i in C.v(roz, (C.tr <= (9 if sk else 14)) | (C.tr >= 30) & (C.tr < 52)): d.line(C.px(i, roz, m), fill=0, width=1)
    O = oblasti(np.asarray(M) > 0); n = int(O.max()) + 1; ton = np.random.default_rng(7).integers(0, 16, n).astype(np.uint8); T = ton[O]; pis('policka', len(np.unique(O)))
    kod = np.lib.format.open_memmap(os.path.join(VON, v + '-kod.npy'), mode='w+', dtype=np.uint16, shape=(H * SS, W * SS)); B = 1024; k = m / SS
    for by in range(0, H, B):
        for bx in range(0, W, B):
            h, w = min(B, H - by), min(B, W - bx); r = (roz[0] + bx * m, roz[3] - (by + h) * m, roz[0] + (bx + w) * m, roz[3] - by * m); I = np.full((h * SS, w * SS), 255, np.uint8)
            for t in range(len(TR)):
                e = P.v(r, P.tr % 100 == t)
                if not len(e): continue
                e = e[np.lexsort((P.tr[e] < 100, -P.pl[e]))]; q = Image.new('1', (w * SS, h * SS)); d = ImageDraw.Draw(q)
                for i in e:
                    if P.pl[i] > k * k * .5: d.polygon(P.px(i, r, k), fill=1 if P.tr[i] < 100 else 0)
                I[np.asarray(q)] = t
            up = lambda a: np.repeat(np.repeat(a, SS, 0), SS, 1); hs = up(np.clip(Z[by:by + h, bx:bx + w] / 50, 0, 39).astype(np.uint16)); tn = up(T[by:by + h, bx:bx + w]); c = I.astype(np.uint16)
            for t, z in (('luka', KU), ('hole', KH), ('vresovisko', KH), ('krovie', KK)): q = I == IDX[t]; c[q] = z + hs[q]
            for j, t in enumerate(('les', 'les_l', 'les_i')): c[I == IDX[t]] = KL + j
            q = I == IDX['pole']; c[q] = KP + np.minimum(hs[q] // 3, 7) * 16 + tn[q]; q = I == 255; c[q] = KN + hs[q]; kod[by * SS:(by + h) * SS, bx * SS:(bx + w) * SS] = c
        pis('riadok', by // B + 1, 'z', -(-H // B))
    kod.flush(); r = C.v(roz, (C.tr == 30) | (C.tr == 31) | (C.tr == 32) & (not sk)); r = r[np.argsort(POV[r])]; ms = {}
    if sk: ms['rieky'] = ciary(C, [i for i in r if POV[i] >= 25], roz, m, W, H, lambda i: float(np.clip(60 + 21 * np.sqrt(POV[i]), 150, 680)), True)
    else:
        ms['rieky'] = ciary(C, r, roz, m, W, H, lambda i: float(np.clip(12 + 5.2 * np.sqrt(POV[i]), 15, 150)), True, lambda i: 1.0 if C.tr[i] != 32 else float(np.clip(.12 + POV[i] / 22, .12, .8)))      # drobné potoky len naznačené, aby sa neplietli s modrými trasami
        for n, tr, w in (('c3', (8, 9), 26), ('c2', (6, 7), 34), ('kolaj', (40,), 22), ('c1', (4, 5), 48), ('dialnica', (0, 1, 2, 3), 84)): ms[n] = ciary(C, C.v(roz, np.isin(C.tr, tr)), roz, m, W, H, lambda i: w * (.6 if C.tr[i] in (1, 3, 5) else 1))
        D = Vrstva(os.path.join(DATA, 'osm-domy.npz')); M = Image.new('L', (W * 2, H * 2), 0); d = ImageDraw.Draw(M)
        for i in D.v(roz, D.pl > 25): d.polygon(D.px(i, roz, m / 2), fill=255 if D.tr[i] == 0 else 0)
        ms['domy'] = np.asarray(M.resize((W, H), Image.BOX))
    np.savez(os.path.join(VON, v + '-masky.npz'), **ms); pis('triedy ulozene')

def paleta(f, sk):
    L = np.zeros((KOD, 3), np.float32); hh = np.arange(40) * 50 + 25.
    for i, n in enumerate(TR): L[i] = hx(f[n]) if isinstance(f.get(n), str) else hx(f['luka'][0][1])
    ram = lambda st: np.stack([np.interp(hh, [s[0] for s in st], [hx(s[1])[c] for s in st]) for c in range(3)], -1)
    for z, n in ((KU, 'luka'), (KH, 'hole'), (KK, 'krovie'), (KN, 'luka')): L[z:z + 40] = ram(f[n])
    pl = np.stack([hx(c) for c in f['pole']]); st = pl.mean(0); pl = st + (pl - st) * f['pole_rozdiel'][0 if sk else 1]
    for j in range(8): a = float(S(350, 950, j * 150 + 75)); L[KP + j * 16:KP + j * 16 + 16] = pl[np.arange(16) % len(pl)] * (1 - .6 * a) + ram(f['luka'])[min(39, j * 3 + 1)] * .6 * a
    return L

def farby(v):
    """zafarbí model po vodorovných pásoch (viac vlákien, málo pamäte); pásy sa počítajú s presahom, aby na seba nadväzovali"""
    sk, roz, K, m, W, H = rozmery(v); f = FARBY; L = paleta(f, sk); kod = np.load(os.path.join(VON, v + '-kod.npy'), mmap_mode='r'); ms = dict(np.load(os.path.join(VON, v + '-masky.npz'))); Z0 = vyska(v); j = 0 if sk else 1; O = 72
    T = np.zeros((KOD, 6), np.float32); T[KL:KL + 3, 0] = 1; T[IDX['kosodrevina'], 0] = .6; T[IDX['voda'], 1] = 1; T[[IDX['obytne'], IDX['priemysel']], 2] = 1; T[KL + 1, 3] = 1; T[KL + 2, 4] = 1; T[[IDX['skala'], IDX['sutina']], 5] = 1; NL = L * (1 - T[:, :1])
    s1, s2, s3 = Sum(W, H, m, 2600, 5), Sum(W, H, m, 700, 6), Sum(W, H, m, 600, 8); far = np.empty((H, W, 4), np.uint8); skl = np.empty((H, W, 4), np.uint8); kor = np.empty((H, W), np.float16); ram = lambda st, h: np.stack([np.interp(h, [q[0] for q in st], [hx(q[1])[c] for q in st]).astype(np.float32) for c in range(3)], -1)
    prikry = lambda F, a, c, k=1.0: (lambda a: F * (1 - a) + hx(c) * a)(a[..., None] * k); b = lambda q: np.clip(q * 255 + .5, 0, 255).astype(np.uint8); t = f['tatry']
    def pas(y0):
        a0, a1 = max(0, y0 - O), min(H, y0 + 512 + O); h = a1 - a0; c = np.asarray(kod[a0 * SS:a1 * SS]); pr = lambda q: q.reshape(h, SS, W, SS, -1).mean((1, 3)); F = pr(NL[c]); M = pr(T[c]); del c; Z = Z0[a0:a1]; mk = lambda n: ms[n][a0:a1] * np.float32(1 / 255)
        les, voda, mesto = M[..., 0], M[..., 1], M[..., 2]; gy, gx = np.gradient(Z, m)
        # les: listnatý v nižších polohách a na juhu teplejší, ihličnatý vyššie a na severných svahoch chladnejší; kde OSM druh vie, platí OSM
        he = Z + (s1.r(a0, a1) - .5) * 260 + (s2.r(a0, a1) - .5) * 160 + np.clip(rozmaz(-gy, 2) * 900, -170, 170); he = np.where(M[..., 3] > .3, np.minimum(he, 330 + .15 * he), np.where(M[..., 4] > .3, np.maximum(he, 980), he)); fl = ram(f['les'], he)
        # zjednodušenie lesa: hladké súvislé okraje bez drobných škvŕn (ako keď sa model maľuje ručne)
        s = f['les_hladko'][j] / m; l2 = S(.40, .60, rozmaz(les, s)); w1 = 1 - les; w = rozmaz(w1, s * 1.6 + 1) + 1e-4; ne = np.stack([rozmaz(F[..., c], s * 1.6 + 1) / w for c in range(3)], -1)
        F = F + ne * (1 - np.clip(w1, 0, 1)[..., None]); F = F * (1 - l2[..., None]) + fl * l2[..., None]; les = l2
        if sk:                                                                                          # skala a sneh len v Tatrách (obdĺžnik vo farby.json), inde nad lesom svetlé horské lúky
            X, Y = np.meshgrid(roz[0] + (np.arange(0, W, 16) + .5) * m, roz[3] - (np.arange(a0, a1) + .5) * m); la, lo = unproj(X, Y); tm = S(0, .02, np.minimum.reduce([lo - t[0], t[2] - lo, la - t[1], t[3] - la])).astype(np.float32); tm = np.repeat(tm, 16, 1)[:, :W]
            n = s3.r(a0, a1) - .5; sv = np.hypot(gx, gy); hol = 1 - les; a = np.clip(S(1650, 1950, Z + n * 200) * S(.25, .55, sv) + S(1850, 2050, Z + n * 200) * .9 + M[..., 5] * .8, 0, 1) * tm * hol; F = prikry(F, rozmaz(a, .8), f['skala'])
            F = prikry(F, rozmaz(S(t[4], t[5], Z + n * 260) * tm, .8), f['sneh']); a = (M[..., 5] * (1 - tm) * hol)[..., None]; F = F * (1 - a) + ram(f['hole'], Z) * a
        vr = np.maximum(voda, mk('rieky'))
        if not sk: vr = np.maximum(vr, np.clip(rozmaz(voda, 1.2) * 2.4, 0, 1) * (rozmaz(voda, 6) > .02))   # Váh a kanály o kúsok širšie, aby sa na obraze nestratili
        F = prikry(F, vr, f['voda']); les = les * (1 - vr)
        if not sk:
            lem = np.clip(rozmaz(np.maximum(mk('c1'), mk('dialnica')), f['cesta_lem'][1]) * 1.9, 0, 1); F = prikry(F, lem, f['cesta_lem'][0], f['cesta_lem'][2])     # tmavší lem, aby svetlé hlavné cesty nezanikli na poliach
            for n in ('c3', 'c2', 'kolaj', 'c1', 'dialnica'): q = mk(n); F = prikry(F, q, *f[n]); les = les * (1 - q * f[n][1]); vr = vr * (1 - q * f[n][1])
            dom = mk('domy'); F = prikry(F, np.clip(dom * 1.5, 0, 1), *f['domy'])
        kr = rozmaz(les, 1.0) * f['les_vyska'][j]
        if not sk: kr = kr + rozmaz(dom, .6) * f['domy_vyska'] * (1 - les)
        gy, gx = np.gradient(Z + kr, m); vm = 1 - rozmaz(vr, .7); rn = np.random.default_rng(y0); e = lambda g: np.clip((.5 + .5 * np.sign(g) * np.sqrt(np.abs(g) / SKLON_MAX)) * 255 + rn.random(g.shape, np.float32), 0, 255).astype(np.uint8)
        r = slice(y0 - a0, y0 - a0 + min(512, H - y0)); z = slice(y0, min(H, y0 + 512)); far[z] = np.dstack([b(F), b(les)])[r]; skl[z] = np.stack([e(gx * vm), e(-gy * vm), b(vr), b(mesto)], -1)[r]; kor[z] = kr[r]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex: list(ex.map(pas, range(0, H, 512)))
    pis(v, 'zafarbene'); Image.fromarray(far, 'RGBA').save(os.path.join(VON, v + '-farba.png'), compress_level=1); Image.fromarray(skl, 'RGBA').save(os.path.join(VON, v + '-sklon.png'), compress_level=1); np.save(os.path.join(VON, v + '-koruny.npy'), kor); pis(v, 'textury ulozene')

if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')] or ['sk', 'ok']
    for v in a:
        if '--farby' not in sys.argv: triedy(v)
        farby(v)
