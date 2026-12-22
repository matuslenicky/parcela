# Stiahne výškové dlaždice Terrarium (Terrain Tiles, AWS Open Data) a zloží z nich výšky v metroch v našom zobrazení.
#   python kempy/mapa-sk/1-stiahni.py
# Výstup: _data/dem-sk.npy (celé Slovensko) a _data/dem-ok.npy (okolie kempu); krok v metroch = dem_m v nastaveniach, float32, riadok 0 = sever
import io, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, requests
from PIL import Image
from mapa import DATA, N, mriezka, rozsah_ok, rozsah_sk, unproj
URL = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png'
S = requests.Session(); S.headers['User-Agent'] = 'Mozilla/5.0 (terrain tiles)'

def merc(lat, lon, z):
    n = 256 * 2 ** z; return (lon + 180) / 360 * n, (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * n

def dlazdica(z, x, y):
    p = os.path.join(DATA, 'terrarium', str(z), str(x), '%d.png' % y)
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        for i in range(5):
            try:
                r = S.get(URL % (z, x, y), timeout=30); r.raise_for_status(); Image.open(io.BytesIO(r.content)).verify(); open(p, 'wb').write(r.content); break
            except Exception as e:
                if i == 4: raise
                time.sleep(1 + i)
    a = np.asarray(Image.open(p).convert('RGB'), np.float32); return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768

def zloz(roz, krok, z, von):
    xs, ys = mriezka(roz, krok); X, Y = np.meshgrid(xs[[0, len(xs) // 2, -1]], ys[[0, len(ys) // 2, -1]]); px, py = merc(*unproj(X, Y), z)
    tx0, tx1, ty0, ty1 = int(px.min() // 256) - 1, int(px.max() // 256) + 1, int(py.min() // 256) - 1, int(py.max() // 256) + 1
    ul = [(x, y) for y in range(ty0, ty1 + 1) for x in range(tx0, tx1 + 1)]; M = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256), np.float32); t = time.time()
    def rob(q): x, y = q; M[(y - ty0) * 256:(y - ty0 + 1) * 256, (x - tx0) * 256:(x - tx0 + 1) * 256] = dlazdica(z, x, y)
    with ThreadPoolExecutor(12) as ex: list(ex.map(rob, ul))
    print('z%d: %d dlazdic za %.0f s, mozaika %s' % (z, len(ul), time.time() - t, M.shape), flush=True)
    out = np.empty((len(ys), len(xs)), np.float32)
    for i in range(0, len(ys), 256):                                   # po pásoch, bikubicky (Catmull-Rom), aby sa svahy nelámali na hranách pixelov
        X, Y = np.meshgrid(xs, ys[i:i + 256]); px, py = merc(*unproj(X, Y), z); px = px - tx0 * 256 - .5; py = py - ty0 * 256 - .5
        ix, iy = np.floor(px).astype(int), np.floor(py).astype(int); fx, fy = (px - ix).astype(np.float32), (py - iy).astype(np.float32)
        w = lambda f: (((-.5 * f + 1) * f - .5) * f, ((1.5 * f - 2.5) * f) * f + 1, ((-1.5 * f + 2) * f + .5) * f, ((.5 * f - .5) * f) * f)
        wx, wy = w(fx), w(fy); s = np.zeros(X.shape, np.float32)
        for b in range(4):
            r = np.zeros(X.shape, np.float32)
            for a in range(4): r += wx[a] * M[iy + b - 1, ix + a - 1]
            s += wy[b] * r
        out[i:i + 256] = s
    np.save(von, out); print(von, out.shape, 'vysky %.0f az %.0f m' % (out.min(), out.max()), flush=True)

if __name__ == '__main__':
    zloz(rozsah_sk(), N['slovensko']['dem_m'], N['slovensko']['dlazdice'], os.path.join(DATA, 'dem-sk.npy'))
    zloz(rozsah_ok(), N['okolie']['dem_m'], N['okolie']['dlazdice'], os.path.join(DATA, 'dem-ok.npy'))
