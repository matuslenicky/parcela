# Farebná mapa zeme okolo kempu (letná: svieže kosené trávniky, kvitnúce lúky, záhony, podrast pod stromami), pre okolie.py. Spúšťa sa obyčajným Pythonom, Blender nemá Pillow.
#   python kempy/foto/krasa/okolie_mapa.py      výstup kempy/foto/out/krasa/okolie-farba.jpg (odtieň) a okolie-druh.png (R kvety, G vysoká tráva, B hlina bez trávy); 0,2 m na pixel
import hashlib, os, sys
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
TU = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, TU); import okolie_data as D
OUT = os.path.join(os.path.dirname(TU), 'out', 'krasa'); LES = os.path.join(os.path.dirname(TU), 'out', 'okolie-pullmann.npz'); N, K = 2200, 2.0      # K = pixely podkladu na pixel mapy
FARBA, DRUH, ZN = (os.path.join(OUT, f) for f in ('okolie-farba.jpg', 'okolie-druh.png', 'okolie-mapa.txt'))
def znacka(): return hashlib.sha1(b''.join(open(os.path.join(TU, f), 'rb').read().replace(b'\r', b'') for f in ('okolie_data.py', 'okolie_mapa.py'))).hexdigest()
def hotove(): return all(os.path.exists(f) for f in (FARBA, DRUH, ZN)) and open(ZN).read().strip() == znacka()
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
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); X, Y = np.meshgrid((np.arange(N, dtype=np.float32) + .5) * K, (np.arange(N, dtype=np.float32) + .5) * K)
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
