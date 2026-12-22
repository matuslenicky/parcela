# Pomocné funkcie pre rastre (len numpy a Pillow): rozmazanie, prevzorkovanie, oblasti, kreslenie mnohouholníkov
import numpy as np
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None

def rozmaz(a, s):
    """Gaussovo rozmazanie poľa (float32), s = smerodajná odchýlka v pixeloch"""
    if s <= 0: return a.astype(np.float32)
    r = int(np.ceil(s * 3)); k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2).astype(np.float32); k /= k.sum(); a = a.astype(np.float32)
    for os in (0, 1):
        p = np.pad(a, [(r, r) if i == os else (0, 0) for i in range(2)], mode='edge'); o = np.zeros(a.shape, np.float32); n = a.shape[os]
        for i, w in enumerate(k): o += w * (p[i:i + n] if os == 0 else p[:, i:i + n])
        a = o
    return a

def vzorka(M, roz, krok, x, y, kub=False):
    """hodnota rastra M (stredy pixelov, riadok 0 = sever) v bodoch x, y; bilineárne alebo bikubicky"""
    px = (np.asarray(x, np.float64) - roz[0]) / krok - .5; py = (roz[3] - np.asarray(y, np.float64)) / krok - .5; H, W = M.shape[:2]
    ix, iy = np.floor(px).astype(np.int64), np.floor(py).astype(np.int64); fx, fy = (px - ix).astype(np.float32), (py - iy).astype(np.float32)
    if kub: w = lambda f: (((-.5 * f + 1) * f - .5) * f, ((1.5 * f - 2.5) * f) * f + 1, ((-1.5 * f + 2) * f + .5) * f, ((.5 * f - .5) * f) * f); o0 = -1
    else: w = lambda f: (1 - f, f); o0 = 0
    s = 0
    for b, wy in enumerate(w(fy)):
        r = 0; jy = np.clip(iy + b + o0, 0, H - 1)
        for a, wx in enumerate(w(fx)): r = r + wx * M[jy, np.clip(ix + a + o0, 0, W - 1)]
        s = s + wy * r
    return s

def zvacsi(M, roz, krok, novy):
    """celý raster v inom kroku (bikubicky, najprv riadky, potom stĺpce)"""
    x0, y0, x1, y1 = roz; w, h = round((x1 - x0) / novy), round((y1 - y0) / novy)
    def os(n, N_):
        p = (np.arange(n) + .5) * novy / krok - .5; i = np.floor(p).astype(np.int64); f = (p - i).astype(np.float32)
        return [np.clip(i + a, 0, N_ - 1) for a in (-1, 0, 1, 2)], (((-.5 * f + 1) * f - .5) * f, ((1.5 * f - 2.5) * f) * f + 1, ((-1.5 * f + 2) * f + .5) * f, ((.5 * f - .5) * f) * f)
    i, k = os(h, M.shape[0]); a = sum(k[j][:, None] * M[i[j]] for j in range(4)).astype(np.float32); i, k = os(w, M.shape[1]); return sum(k[j][None, :] * a[:, i[j]] for j in range(4)).astype(np.float32)

class Sum:
    """hladký náhodný šum 0–1 s veľkosťou škvŕn bunka (metre) v rastri W × H s krokom m; počíta sa po riadkoch"""
    def __init__(s, W, H, m, bunka, seed):
        w, h = int(np.ceil(W * m / bunka)) + 4, int(np.ceil(H * m / bunka)) + 4; g = np.random.default_rng(seed).random((h, w), np.float32); i, k = s._os(np.arange(W), m / bunka); s.g = sum(k[j][None, :] * g[:, i + j] for j in range(4)); s.q = m / bunka
    def _os(s, n, q): p = (n + .5) * q; i = np.floor(p).astype(np.int64); f = (p - i).astype(np.float32); return i, (((-.5 * f + 1) * f - .5) * f, ((1.5 * f - 2.5) * f) * f + 1, ((-1.5 * f + 2) * f + .5) * f, ((.5 * f - .5) * f) * f)
    def r(s, a, b): i, k = s._os(np.arange(a, b), s.q); return np.clip(sum(k[j][:, None] * s.g[i + j] for j in range(4)), 0, 1).astype(np.float32)

def oblasti(m):
    """súvislé oblasti masky (4-susednosť): pole čísel oblastí, 0 = mimo masky"""
    H, W = m.shape; rod = [0]; L = np.zeros((H, W), np.int32); prev = None
    def najdi(a):
        while rod[a] != a: rod[a] = rod[rod[a]]; a = rod[a]
        return a
    for y in range(H):
        d = np.diff(np.concatenate([[0], m[y].astype(np.int8), [0]])); z, k = np.flatnonzero(d == 1), np.flatnonzero(d == -1); n = len(z)
        if n:
            c = np.arange(len(rod), len(rod) + n); rod.extend(c.tolist())
            if prev is not None and len(prev[0]):
                pz, pk, pc = prev; a = np.searchsorted(pk, z, 'right'); b = np.searchsorted(pz, k, 'left')
                for i in np.flatnonzero(b > a):
                    for j in range(a[i], b[i]):
                        u, v = najdi(int(c[i])), najdi(int(pc[j]))
                        if u != v: rod[max(u, v)] = min(u, v)
            L[y] = np.repeat(np.concatenate([[0], np.stack([c, np.zeros(n, int)], 1).ravel()]), np.diff(np.concatenate([[0], np.stack([z, k], 1).ravel(), [W]])))
            prev = (z, k, c)
        else: prev = None
    R = np.array([najdi(i) for i in range(len(rod))], np.int32); return R[L]

class Vrstva:
    """mnohouholníky alebo čiary z osm-*.npz s obdĺžnikmi, aby sa pre každý blok kreslili len tie, ktoré doň zasahujú"""
    def __init__(s, cesta):
        d = np.load(cesta); s.xy, s.zac, s.tr, s.sk = d['xy'], d['zac'], d['trieda'], d['skupina']; s.d = {k: d[k] for k in d.files if k not in ('xy', 'zac', 'trieda', 'skupina')}
        z = s.zac[:-1]; s.min, s.max = np.minimum.reduceat(s.xy, z, axis=0), np.maximum.reduceat(s.xy, z, axis=0)
        x, y = s.xy[:, 0].astype(np.float64), s.xy[:, 1].astype(np.float64); c = np.empty(len(x)); c[:-1] = x[:-1] * y[1:] - x[1:] * y[:-1]; c[s.zac[1:] - 1] = 0; s.pl = np.abs(np.add.reduceat(c, z)) / 2
    def v(s, roz, vyber, okraj=0): return np.flatnonzero(vyber & (s.max[:, 0] >= roz[0] - okraj) & (s.min[:, 0] <= roz[2] + okraj) & (s.max[:, 1] >= roz[1] - okraj) & (s.min[:, 1] <= roz[3] + okraj))
    def px(s, i, roz, k): p = s.xy[s.zac[i]:s.zac[i + 1]]; q = np.empty(len(p) * 2); q[0::2] = (p[:, 0] - roz[0]) / k; q[1::2] = (roz[3] - p[:, 1]) / k; return q.tolist()
