# Farebná mapa zeme okolo kempu (letná: svieže kosené trávniky, kvitnúce lúky, záhony, podrast pod stromami), pre okolie.py. Spúšťa sa obyčajným Pythonom, Blender nemá Pillow.
#   python kempy/foto/krasa/okolie_mapa.py      výstup kempy/foto/out/krasa/okolie-farba.jpg (odtieň) a okolie-druh.png (R kvety, G vysoká tráva, B hlina bez trávy); 0,2 m na pixel
#   a okolie-ulice.json: obrysy ulíc spojených do jednej plochy so zaoblenými nárožiami a čiary obrubníkov (len prepínač --ulice = iba tieto obrysy)
import hashlib, json, os, sys
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
TU = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, TU); import okolie_data as D
OUT = os.path.join(os.path.dirname(TU), 'out', 'krasa'); LES = os.path.join(os.path.dirname(TU), 'out', 'okolie-pullmann.npz'); N, K = 2200, 2.0      # K = pixely podkladu na pixel mapy
FARBA, DRUH, SPOJE, ZN = (os.path.join(OUT, f) for f in ('okolie-farba.jpg', 'okolie-druh.png', 'okolie-ulice.json', 'okolie-mapa.txt'))
def znacka(): return hashlib.sha1(b''.join(open(os.path.join(TU, f), 'rb').read().replace(b'\r', b'') for f in ('okolie_data.py', 'okolie_mapa.py'))).hexdigest()
def hotove(): return all(os.path.exists(f) for f in (FARBA, DRUH, SPOJE, ZN)) and open(ZN).read().strip() == znacka()
def lin(h): c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def srgb(a): a = np.clip(a, 0, 1); return np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
def sum_(bunka, seed, okt=3):                    # hladký šum 0..1; bunka = veľkosť najväčších škvŕn v metroch
    o = np.zeros((N, N), np.float32); v = 0
    for i in range(okt):
        n = max(3, int(440 / (bunka / 2 ** i)) + 3); r = np.random.default_rng(seed * 100 + i).random((n, n)).astype(np.float32); m = .55 ** i; o += m * np.asarray(Image.fromarray(r).resize((N, N), Image.BICUBIC)); v += m
    return np.clip(o / v, 0, 1)
def maska(polia=(), ciary=(), kruhy=(), mek=1.0):
    M = Image.new('L', (N, N)); d = ImageDraw.Draw(M)
    for p in polia: d.polygon([(x / K, y / K) for x, y in p], fill=255)
    for p, w in ciary: d.line([(x / K, y / K) for x, y in p], fill=255, width=max(1, round(w * 10 / K)), joint='curve')
    for x, y, r in kruhy: r = r * 10 / K; d.ellipse([x / K - r, y / K - r, x / K + r, y / K + r], fill=255)
    return np.asarray(M.filter(ImageFilter.GaussianBlur(mek)), np.float32) / 255
def pasy(uhol, sirka, mek=.35):                  # striedavé pruhy po kosačke, -1..1; uhol = smer jazdy, šírka v metroch
    a = np.radians(uhol); t = (-np.sin(a) * X + np.cos(a) * Y) / 10 / sirka; return np.clip(np.sin(np.pi * t) / mek, -1, 1)
def od_ciary(pts):                               # znamienková vzdialenosť od lomenej čiary v metroch
    b = np.full((N, N), 1e9, np.float32); zn = np.zeros((N, N), np.float32)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy
        if L2 < 1 or max(y0, y1) < -900 or min(y0, y1) > 5000: continue
        t = np.clip(((X - x0) * dx + (Y - y0) * dy) / L2, 0, 1); q = np.hypot(X - x0 - t * dx, Y - y0 - t * dy) / 10; m = q < b; b = np.where(m, q, b); zn = np.where(m, np.sign(dx * (Y - y0) - dy * (X - x0)), zn)
    return b * zn
# ---------------------------------------------------------------- ulice v jednom kuse: vzdialenostná mapa, zaoblené nárožia, hladký obrys
def hladko(pts, zaobli=2):                       # rovnaké zaoblenie stredovej čiary ako v okolie.py
    q = [np.array(p, float) for p in pts]
    for _ in range(zaobli): q = [q[0]] + [w for a, b in zip(q, q[1:]) for w in (a * .75 + b * .25, a * .25 + b * .75)][1:-1] + [q[-1]]
    return q
def usecky(A, B, X, Y):                          # vzdialenosť bodov od najbližšej úsečky (px)
    d = np.full(X.shape, 1e9)
    for (x0, y0), (x1, y1) in zip(A, B): dx, dy = x1 - x0, y1 - y0; t = np.clip(((X - x0) * dx + (Y - y0) * dy) / max(1e-9, dx * dx + dy * dy), 0, 1); d = np.minimum(d, np.hypot(X - x0 - t * dx, Y - y0 - t * dy))
    return d
def ploch(p, X, Y):                              # znamienková vzdialenosť od mnohouholníka, vnútri záporná
    p = [tuple(map(float, q)) for q in p]; c = np.zeros(X.shape, bool); k = p[1:] + p[:1]
    for (x0, y0), (x1, y1) in zip(p, k):
        if y0 != y1: c ^= ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / (y1 - y0) + x0)
    d = usecky(p, k, X, Y); return np.where(c, -d, d)
def pasu(pts, w, X, Y): q = hladko(pts); return usecky(q[:-1], q[1:], X, Y) - w * 5
def obrysy(u, x, y, hodnota=0.0):                # uzavreté hladké obrysy {u < hodnota}, body po 6 px
    from contourpy import contour_generator
    out = []
    for c in contour_generator(x, y, u).lines(hodnota):
        s = np.concatenate([[0], np.hypot(*np.diff(c, axis=0).T).cumsum()])
        if s[-1] < 60: continue
        n = max(8, int(s[-1] / 6)); t = np.linspace(0, s[-1], n, endpoint=False); q = np.stack([np.interp(t, s, c[:, k]) for k in (0, 1)], 1)
        for _ in range(2): q = (np.roll(q, 1, 0) + 2 * q + np.roll(q, -1, 0)) / 4
        out.append(q)
    return out
def zaobli(u, x, y, r):                          # vyplní vnútorné rohy oblúkom s polomerom r: rozšíri o r a zase stiahne
    X, Y = np.meshgrid(x, y); c = np.concatenate(obrysy(u, x, y, r)); w = (u > 0) & (u < r); P_ = np.stack([X[w], Y[w]], 1); d = np.concatenate([np.sqrt(((q[:, None] - c[None]) ** 2).sum(2).min(1)) for q in np.array_split(P_, max(1, len(P_) // 1500))]); f = u.copy(); f[w] = r - d; f[u >= r] = np.maximum(u[u >= r], r); return f
def useky(c, von):                               # časti uzavretej čiary, kde neplatí 'von'
    w = ~np.asarray(von)
    if w.all(): return [np.concatenate([c, c[:1]]).round(1).tolist()]
    if not w.any(): return []
    k = int(np.flatnonzero(~w)[0]); c, w = np.roll(c, -k, 0), np.roll(w, -k); z = np.flatnonzero(np.diff(np.concatenate([[0], w.astype(int), [0]]))); return [c[a:b].round(1).tolist() for a, b in zip(z[::2], z[1::2]) if b - a > 4]
def spoje():
    lo, ro = (lambda y, t=t: np.interp(y, [a for a, _ in t], [b for _, b in t]) for t in (D.CESTA_LO, D.CESTA_RR)); yc = np.arange(2000, 2960, 20.0)
    # asfalt: Odborárska, vjazd do kempu, parkovisko pred hotelom a ústie bočnej ulice; hlavná cesta len pomáha zaobliť nárožia
    x, y = np.arange(1100, 2990, 2.5), np.arange(2130, 2860, 2.5); X, Y = np.meshgrid(x, y); odb = [(2000, 2712)] + [p for p in D.ULICE[0][2] if 1300 < p[0] < 1950] + [(1240, 2715)]; vych = [(2560, 2551), (2640, 2520), (2730, 2480), (2800, 2453), (2860, 2432), (2930, 2408)]      # východný koniec má severný okraj presne podľa vjazdu, ktorý maľuje zem.py
    hl = np.concatenate([np.stack([lo(yc) - 6, yc], 1), np.stack([ro(yc) + 15, yc], 1)[::-1]]); u = np.minimum.reduce([pasu(odb, 6.0, X, Y), pasu(vych, 5.4, X, Y), ploch(D.VJAZD, X, Y), ploch([(1300, 2685), (1240, 2687), (1185, 2697), (1140, 2702), (1140, 2724), (1185, 2733), (1240, 2744), (1300, 2746)], X, Y), ploch([(1391, 2640), (1735, 2636), (1735, 2700), (1391, 2704)], X, Y), ploch([(2309, 2640), (2369, 2640), (2372.5, 2728), (2312.5, 2728)], X, Y), ploch(hl, X, Y)])
    f = zaobli(u, x, y, 52.0); h = ploch(D.HRANICA, X, Y); A = obrysy(np.maximum.reduce([f, -h - 15, X - (lo(Y) + 3), np.where(X > lo(Y) - 14, np.maximum(2316 - Y, Y - 2500), -9.0)]), x, y)      # do hlavnej cesty zasahuje len kúsok pod jej asfalt
    chod = obrysy(np.maximum.reduce([1.4 - f, f - 27.0, 2274 - Y, 2808 - X, Y - 2420]), x, y)
    ob, prah = [], []
    for c in A:
        cx, cy = c.T; k = lo(cy); cesta = cx > k - 9; brana = ploch(D.HRANICA, cx, cy) < -7; usti = (cy > 2722) & (cx > 2290) & (cx < 2392); park = (cy < 2708) & (cx > 1384) & (cx < 1742) & (cy < 2684); konc = cx < 1146
        ob += useky(c, cesta | brana | usti | park | konc); prah += useky(c, ~usti)
    # dlaždené ulice južne od kempu
    x, y = np.arange(1810, 2830, 3.0), np.arange(2690, 4450, 3.0); X, Y = np.meshgrid(x, y); f = zaobli(np.minimum.reduce([pasu(p, w, X, Y) for m, w, p in D.ULICE[1:4]]), x, y, 50.0); B = obrysy(np.maximum.reduce([f, 2714 - Y, Y - 4426]), x, y)
    for c in B: ob += useky(c, (c[:, 1] < 2727) | (c[:, 1] > 4418))
    r = lambda L: [np.asarray(c).round(1).tolist() for c in L]; json.dump({'asfalt': r(A), 'dlazba': r(B), 'chodnik': r(chod), 'obrubnik': ob, 'prah': prah}, open(SPOJE, 'w')); return A, B, chod, ob, prah
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); spoje()
    if '--ulice' in sys.argv: sys.exit()
    X, Y = np.meshgrid((np.arange(N, dtype=np.float32) + .5) * K, (np.arange(N, dtype=np.float32) + .5) * K)
    velky, stred, maly, jemny = sum_(45, 1), sum_(14, 2), sum_(4, 3), sum_(1.2, 4, 2); jas = 1 + (velky - .5) * .30 + (stred - .5) * .26 + (maly - .5) * .20 + (jemny - .5) * .12
    out = np.zeros((N, N, 3), np.float32); kvety = np.zeros((N, N), np.float32); vys = np.zeros((N, N), np.float32); hlina = np.zeros((N, N), np.float32)
    def pridaj(m, farba, j=None):                # vrstva farby s krytím m
        global out; k = np.clip(m, 0, 1)[..., None]; c = lin(farba)[None, None] * (1.0 if j is None else j[..., None]); out = out * (1 - k) + c * k
    def nastav(a, m, v): a *= 1 - np.clip(m, 0, 1); a += np.clip(m, 0, 1) * v
    # základ: lúka s farebnými škvrnami (sviežejšie, žltšie, ďatelina)
    pridaj(np.ones((N, N), np.float32), '#61753a', jas); pridaj(np.clip((velky * .6 + stred * .5 - .52) * 5, 0, .38), '#737f40', jas); pridaj(np.clip((sum_(9, 7) - .57) * 6, 0, .32), '#526a37', jas); vys[:] = .7; kvety[:] = np.clip((sum_(12, 8) - .5) * 4, 0, .7)
    # podrast pod stromami zo skenu
    S = np.load(LES)['stromy']; les = maska(kruhy=[(x, y, r * .95) for x, y, h, r in S], mek=5); pridaj(les * .75, '#3d5427', 1 + (maly - .5) * .5 + (jemny - .5) * .25); nastav(kvety, les, .1); nastav(vys, les, .8)
    # hrádza: koryto lúky kosené v pásoch pozdĺž cesty, obe svahy, breh vyššia tráva
    dc = od_ciary(D.CYKLO); a = np.abs(dc); hr = np.clip((26 - a) / 3, 0, 1); pas = np.clip(np.sin(np.pi * dc / 2.6) / .3, -1, 1); pridaj(hr * .92, '#647a3c', jas * (1 + pas * .075)); nastav(kvety, hr, .35); nastav(vys, hr, .25)
    svah = np.clip(1 - np.abs(a - 4.6) / 2.4, 0, 1); pridaj(svah * .35, '#557236', jas); lem = np.clip(1 - np.abs(a - 1.9) / .35, 0, 1); pridaj(lem * .5, '#7d8a48', jas)
    # lúky a trávniky
    for p, u, t in D.LUKY:
        m = maska([p], mek=5 if t == 'kvitnuca' else 1.5)
        if t == 'kosena': pridaj(m, '#657a3b', jas * (1 + pasy(u, 2.6) * .08)); nastav(vys, m, .3); nastav(kvety, m, .15)
        else: pridaj(m * .8, '#6a7c40', jas); nastav(vys, m, 1.0); nastav(kvety, m, 1.0)
    for i, (p, u) in enumerate(D.TRAVNIKY):
        m = maska([p], mek=1.2) * (1 - les * .35); t = 1 + .07 * np.sin(i * 2.4); pridaj(m, '#566f36', (1 + (stred - .5) * .16 + (maly - .5) * .12 + (jemny - .5) * .08) * (1 + pasy(u, 1.1) * .06) * t); nastav(vys, m, 0); nastav(kvety, m, .06)
    # vinica a záhony
    for p, u, r in D.VINICE: m = maska([p], mek=1.5); pridaj(m, '#64783c', jas); nastav(vys, m, .1); nastav(kvety, m, .2)
    m = maska([p for p, u in D.ZAHONY], mek=.8); pridaj(m, '#5f4a35', 1 + (jemny - .5) * .5); nastav(hlina, m, 1); nastav(vys, m, 0); nastav(kvety, m, 0)
    # úzky lem pri domoch a múrikoch: záhon s kôrou
    lemy = []
    for d in D.DOMY:
        if d.get('hala') or d.get('otvor') or max(b[2] * b[3] for b in d['bloky']) < 60: continue
        c, s = np.cos(np.radians(d['uhol'])), np.sin(np.radians(d['uhol']))
        for b in d['bloky']: lemy.append([(b[0] + (x * c - y * s) * 10, b[1] + (x * s + y * c) * 10) for x, y in ((-b[2] / 2 - .9, -b[3] / 2 - .9), (b[2] / 2 + .9, -b[3] / 2 - .9), (b[2] / 2 + .9, b[3] / 2 + .9), (-b[2] / 2 - .9, b[3] / 2 + .9))])
    m = maska(lemy, mek=.8); pridaj(m * .85, '#6b5238', 1 + (jemny - .5) * .5); nastav(hlina, m, .9); nastav(kvety, m, 0)
    Image.fromarray((srgb(out) * 255 + .5).astype(np.uint8)).save(FARBA, quality=93, subsampling=0); Image.fromarray((np.stack([kvety, vys, hlina], -1).clip(0, 1) * 255 + .5).astype(np.uint8)).save(DRUH)
    open(ZN, 'w').write(znacka()); print('ok', FARBA)
