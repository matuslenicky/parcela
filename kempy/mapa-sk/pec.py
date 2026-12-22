# Zapečie svetlo a tiene do textúr: model sa vyrenderuje kolmo zhora po dlaždiciach (Cycles) a poskladá do _data/scena/<v>-pec.png.
#   python kempy/mapa-sk/pec.py [ok] [sk] [stol]   (stol = tieň na stole, až po sk a ok); hotové dlaždice sa preskočia, dá sa kedykoľvek prerušiť a pustiť znova
#   python kempy/mapa-sk/pec.py ok --prefarbi      zmenili sa len farby (3-vrstvy.py --farby): zapečené svetlo ostáva, vymení sa farba povrchu
import glob, hashlib, json, os, sys, time
import numpy as np
from PIL import Image, ImageDraw
from mapa import DATA, N, rozsah_ok, rozsah_sk
from rastre import rozmaz
from render import spusti
SC = os.path.join(DATA, 'scena'); NASOB = 2.2; O = 16; U = 10000.0                          # NASOB: najjasnejšia hodnota, ktorá sa do 8-bitovej textúry zmestí
D = {'sk': (rozsah_sk(), 50, 1070, 1070), 'ok': (rozsah_ok(), N['okolie']['farba_m'], 1200, 1300)}
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-8) ** (1 / 2.4) - .055); lin = lambda s: np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4)

def podpis(subor, udaje, zmaz):
    """keď sa zmenia údaje, z ktorých medzivýsledky vznikli (poloha kempu, svetlo, kamera), staré sa zmažú, aby sa nepomiešali s novými"""
    p, n = os.path.join(DATA, subor), hashlib.md5(json.dumps(udaje, sort_keys=True).encode()).hexdigest(); s = open(p).read() if os.path.exists(p) else None
    if s is not None and s != n:
        q = [f for z in zmaz for f in glob.glob(os.path.join(DATA, z))]; print(subor, 'nove nastavenia, mazem', len(q), 'starych medzivysledkov', flush=True); [os.remove(f) for f in q]
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write(n); return s == n

def rozvrh(v):
    r, m, tw, th = D[v]; W, H = round((r[2] - r[0]) / m), round((r[3] - r[1]) / m); h = np.load(os.path.join(DATA, 'hranica.npz'))['xy']; M = Image.new('1', (W // 10, H // 10)); ImageDraw.Draw(M).polygon([((x - r[0]) / m / 10, (r[3] - y) / m / 10) for x, y in h], fill=1); M = np.asarray(M); os.makedirs(os.path.join(DATA, 'pec'), exist_ok=True)
    for j in range(-(-H // th)):
        for i in range(-(-W // tw)):
            x, y = i * tw, j * th; w, hh = min(tw, W - x), min(th, H - y)
            if not M[max(0, y // 10 - 12):(y + hh) // 10 + 12, max(0, x // 10 - 12):(x + w) // 10 + 12].any(): continue
            yield os.path.join(DATA, 'pec', '%s-%d-%d.npy' % (v, i, j)), x, y, w, hh, W, H

def pec(v, vzorky=18, na_beh=12):
    r, m, _, _ = D[v]; ul = []; rovnake = podpis('pec/%s.podpis' % v, [r, m, N['vzhlad'], N['hranica_hladko_m'], N['okolie']['siet_m'] if v == 'ok' else N['slovensko']['siet_m']], ['pec/%s-*.npy' % v])
    for von, x, y, w, h, W, H in rozvrh(v):
        if not os.path.exists(von): ul.append({'von': von, 'w': w + 2 * O, 'h': h + 2 * O, 'detail': 1 if v == 'ok' else 0, 'kam': {'zhora': [(r[0] + (x - O) * m) / U, (r[3] - (y + h + O) * m) / U, (r[0] + (x + w + O) * m) / U, (r[3] - (y - O) * m) / U]}})
    if rovnake and os.path.exists(os.path.join(SC, v + '-pec.png')) and not glob.glob(os.path.join(DATA, 'pec', v + '-*.npy')): print(v, 'textura je hotova, dlazdice uz netreba', flush=True); return False
    print(v, 'zostava dlazdic', len(ul), flush=True); t = time.time()
    for i in range(0, len(ul), na_beh):
        for pokus in range(3):
            if spusti({'rezim': 'pec-' + v, 'zabery': ul[i:i + na_beh], 'vzorky': vzorky, 'vzhlad': {'les': .8}}, os.path.join(DATA, 'pec', '%s-%d.log' % (v, i))): break
            time.sleep(20)
        print(v, 'hotovo', min(i + na_beh, len(ul)), 'z', len(ul), 'za %.0f min' % ((time.time() - t) / 60), flush=True)

def zloz(v):
    r, m, _, _ = D[v]; L = list(rozvrh(v)); W, H = L[0][5:]; F = np.zeros((H, W, 3), np.float32); A = np.zeros((H, W), np.float32)
    for von, x, y, w, h, _, _ in L:
        p = np.load(von).astype(np.float32)[O:O + h, O:O + w]; a = p[..., 4]; F[y:y + h, x:x + w] = p[..., :3]; A[y:y + h, x:x + w] = a
    # za hranicu sa farba okraja natiahne, aby pri reze nevznikol tmavý lem
    ok = A > .98; F[~ok] = 0; k = ok.astype(np.float32); f = 8
    while f >= 1:                                                                               # od hrubého k jemnému
        h, w = H // f, W // f; q = k[:h * f, :w * f].reshape(h, f, w, f).mean((1, 3)); g = F[:h * f, :w * f].reshape(h, f, w, f, 3).mean((1, 3)); s = 6; wq = rozmaz(q, s) + 1e-5; g = np.stack([rozmaz(g[..., c], s) / wq for c in range(3)], -1); g = np.repeat(np.repeat(g, f, 0), f, 1); n = ~ok; n[h * f:] = False; n[:, w * f:] = False
        a = np.zeros((H, W), np.float32); a[:h * f, :w * f] = np.repeat(np.repeat(np.clip(wq * 40, 0, 1), f, 0), f, 1); t = np.zeros_like(F); t[:h * f, :w * f] = g; F[n] = F[n] * (1 - a[n, None]) + t[n] * a[n, None]; f //= 4
    e = srgb(np.clip(F / NASOB, 0, 1)) * 255 + np.random.default_rng(1).random(F.shape, np.float32); print(v, 'prepalene %.4f %%' % (100 * (F[ok] > NASOB).any(1).mean())); Image.fromarray(np.clip(e, 0, 255).astype(np.uint8)).save(os.path.join(SC, v + '-pec.png'), compress_level=1)
    im = Image.open(os.path.join(SC, v + '-farba.png')).convert('RGB'); im.save(os.path.join(SC, v + '-pec-farba.png'), compress_level=1); print(v, 'textura', W, 'x', H, flush=True)

STOL = (-260000, -170000, 270000, 130000); STOL_M = 200                                        # stôl okolo modelu, kam dosiahne tieň

def stol():
    """tieň modelu na stole ako obrázok (počas letu sa nemení, netreba ho počítať v každej snímke)"""
    r, m = STOL, STOL_M; von = os.path.join(DATA, 'pec', 'stol.npy'); w, h = round((r[2] - r[0]) / m), round((r[3] - r[1]) / m)
    if not os.path.exists(von): spusti({'rezim': 'snimky', 'pec_nasob': NASOB, 'vzorky': 160, 'prah': .008, 'zabery': [{'von': von, 'w': w, 'h': h, 'detail': 0, 'kam': {'zhora': [q / U for q in r]}}]}, os.path.join(DATA, 'pec', 'stol.log'))
    p = np.load(von).astype(np.float32); m_ = p[..., 4]; s = np.clip(p[..., 3] - m_, 0, 1); ok = m_ < .002; k = ok.astype(np.float32); o = np.where(ok, s, 0)
    for f in (1.2, 2.5, 5, 12, 40): w_ = rozmaz(k, f); g = rozmaz(k * s, f) / (w_ + 1e-6); n = ~ok & (w_ > .02); o[n] = g[n]; ok = ok | n                                       # pod model sa tieň natiahne, aby pri päte steny nesvietil pás
    Image.fromarray(np.clip(o * 255 + np.random.default_rng(2).random(o.shape), 0, 255).astype(np.uint8)).save(os.path.join(SC, 'stol-pec.png')); print('stol', w, 'x', h, 'najtmavsi tien %.2f' % o.max(), flush=True)

def prefarbi(v):
    s, n, p = (np.asarray(Image.open(os.path.join(SC, v + q)).convert('RGB')) for q in ('-pec-farba.png', '-farba.png', '-pec.png')); o = np.empty_like(p)
    for y in range(0, len(p), 512): z = slice(y, y + 512); k = lin(n[z] / np.float32(255)) / np.maximum(lin(s[z] / np.float32(255)), .004); o[z] = np.clip(srgb(np.clip(lin(p[z] / np.float32(255)) * k, 0, 1)) * 255 + .5, 0, 255)
    Image.fromarray(o).save(os.path.join(SC, v + '-pec.png'), compress_level=1); Image.fromarray(n).save(os.path.join(SC, v + '-pec-farba.png'), compress_level=1); print(v, 'prefarbene')

if __name__ == '__main__':
    os.environ.setdefault('VLAKNA', '7')
    for v in [a for a in sys.argv[1:] if not a.startswith('--')] or ['ok', 'sk', 'stol']:
        if '--prefarbi' in sys.argv: prefarbi(v)
        elif v == 'stol': stol()
        elif pec(v) is not False: zloz(v)
