# Masky zeme kempu Pullmann: vzdialenosti od štrku, asfaltu a dlažby a odtieň trávnika (čisté numpy, postup z kempu Lekno). Volá ich zem.py; výsledok sa drží v out/krasa/zem-masky.npz.
#   python kempy/foto/krasa/zem_masky.py <priečinok na náhľady>      kontrola bez Blendera (berie out/work-pullmann/camp.json)
# sdf (kemp aj okolie): R štrk, G asfalt, B dlažba = vzdialenosť od okraja / (2·RS) + 0,5, vnútri záporná; A = vzdialenosť od osi koľají / (2·RS), 1 = ďaleko.
# ton: RGB = násobok farby sviežeho trávnika / 2 (0,5 = 1×), A = podiel lúky (0 kosený trávnik, 1 lúka).
import hashlib, json, math, os, sys
import numpy as np
F4 = np.float32
KX0, KY1, KROZ, KN = -88.0, 76.0, 176.0, 1760                 # mapa kempu, 0,1 m na bod
OX0, OY1, OROZ, ON = -216.0, 180.0, 440.0, 2048               # mapa celého podrobného terénu
RS = 2.0; ROZCHOD = .95; SEVER = 37.0                         # koľaje sú 0,95 m od osi; severne od SEVER je štrkový okruh súvislý
SVIEZA, DATELINA, SVETLA, LUKA, KLASY, BREH = '#556835', '#455e31', '#6d7e40', '#596c37', '#768146', '#495c2f'
m_ = lambda p: ((p[0] - 2160) / 10, -(p[1] - 1800) / 10)      # px podkladu -> metre scény
def lin(h): c = [int(h.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return np.array([x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c], F4)
def ss(x, a, b): t = np.clip((np.asarray(x, F4) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def oblo(pts, n=3):                                           # otvorená čiara: z lomov oblúky, konce ostanú na mieste
    for _ in range(n): pts = [pts[0]] + [q for a, b in zip(pts[:-1], pts[1:]) for q in ((a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25), (a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75))] + [pts[-1]]
    return pts

class Mapa:
    """Pravidelná mriežka stredov buniek; kreslí do nej presné vzdialenosti po oknách okolo úsečiek."""
    def __init__(s, x0, y1, krok, nx, ny): s.x0, s.y1, s.k, s.nx, s.ny = x0, y1, krok, nx, ny; s.X = (x0 + (np.arange(nx) + .5) * krok).astype(F4); s.Y = (y1 - (np.arange(ny) + .5) * krok).astype(F4)
    def prazdna(s, v=2 * RS): return np.full((s.ny, s.nx), v, F4)
    def okno(s, xa, xb, ya, yb):
        j0, j1 = int(max(0, (xa - s.x0) / s.k)), int(min(s.nx, (xb - s.x0) / s.k + 1)); i0, i1 = int(max(0, (s.y1 - yb) / s.k)), int(min(s.ny, (s.y1 - ya) / s.k + 1)); return (slice(i0, i1), slice(j0, j1)) if i1 > i0 and j1 > j0 else None
    def usecka(s, D, a, b, off, M):
        w = s.okno(min(a[0], b[0]) - M, max(a[0], b[0]) + M, min(a[1], b[1]) - M, max(a[1], b[1]) + M)
        if w is None: return
        x = s.X[w[1]][None, :] - F4(a[0]); y = s.Y[w[0]][:, None] - F4(a[1]); dx, dy = b[0] - a[0], b[1] - a[1]; t = np.clip((x * F4(dx) + y * F4(dy)) / F4(max(dx * dx + dy * dy, 1e-9)), 0, 1); d = np.hypot(x - t * F4(dx), y - t * F4(dy)) - F4(off); np.minimum(D[w], d, out=D[w])
    def ciara(s, D, body, w, M=2 * RS):
        for a, b in zip(body[:-1], body[1:]): s.usecka(D, a, b, w / 2, M + w / 2)
    def poly(s, D, pts, M=2 * RS):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]; w = s.okno(min(xs) - M, max(xs) + M, min(ys) - M, max(ys) + M)
        if w is None: return
        m = Mapa(s.x0 + w[1].start * s.k, s.y1 - w[0].start * s.k, s.k, w[1].stop - w[1].start, w[0].stop - w[0].start); E = np.full((m.ny, m.nx), M, F4); I = np.zeros((m.ny, m.nx), bool)
        for a, b in zip(pts, list(pts[1:]) + [pts[0]]):
            m.usecka(E, a, b, 0, M)
            if a[1] != b[1]:
                for i in np.nonzero((a[1] > m.Y) != (b[1] > m.Y))[0]: k = int(np.searchsorted(m.X, (b[0] - a[0]) * (m.Y[i] - a[1]) / (b[1] - a[1]) + a[0])); I[i, :k] ^= True
        np.minimum(D[w], np.where(I, -E, E), out=D[w])
def sum2(n, roz, lam0, lam1, seed, beta=1.0):
    """Šum n × n na ploche roz metrov s vlnovými dĺžkami lam0..lam1 (m), smerodajná odchýlka 1."""
    m = n
    while m > 256 and roz / (m / 2) < lam0 / 3.2: m //= 2
    rg = np.random.default_rng(seed); W = np.fft.rfft2(rg.standard_normal((m, m), F4)); f = np.hypot(np.fft.fftfreq(m, roz / m)[:, None], np.fft.rfftfreq(m, roz / m)[None, :]); f[0, 0] = 1
    H = f ** -beta * ss(f, .55 / lam1, 1.1 / lam1) * (1 - ss(f, .8 / lam0, 1.4 / lam0)); H[0, 0] = 0; S = W * H
    if m < n:                                                 # dopočíta hladko na jemnú mriežku doplnením núl v spektre
        T = np.zeros((n, n // 2 + 1), S.dtype); h = m // 2; T[:h, :h] = S[:h, :h]; T[-h + 1:, :h] = S[-h + 1:, :h]; S = T
    A = np.fft.irfft2(S, (n, n)).astype(F4); return A / A.std()

# ---------------------------------------------------------------- čo kde leží
HOTEL = [m_(p) for p in ((1400, 1861), (1570, 2016), (1611, 2070), (1634, 2127), (1640, 2157), (1660, 2640), (1790, 2650), (1772, 2400), (1732, 2255), (1716, 2165), (1665, 1960), (1560, 1870), (1440, 1800))]
DVOR = [m_(p) for p in ((1995, 1160), (2185, 690), (2150, 610), (2290, 250), (2385, 905), (2470, 895), (2690, 930), (2712, 1080), (2270, 1062), (2120, 1072))]
JUH = [m_(p) for p in ((1090, 2650), (1760, 2640), (1900, 2690), (1900, 2745), (1400, 2765), (1100, 2745))]
VJAZD = [m_(p) for p in ((1900, 2690), (2080, 2666), (2200, 2636), (2280, 2606), (2345, 2592), (2380, 2578), (2394, 2555), (2393, 2520), (2378, 2490), (2350, 2448), (2416, 2440), (2431, 2466), (2447, 2490), (2475, 2517), (2500, 2527), (2560, 2517), (2612, 2497), (2720, 2452), (2800, 2424), (2905, 2392), (2905, 2432), (2800, 2466), (2740, 2490), (2640, 2534), (2560, 2568), (2500, 2608), (2440, 2632), (2400, 2655), (2340, 2678), (2280, 2692), (2200, 2712), (2080, 2734), (1900, 2745))]
SVETLY = [m_(p) for p in ((2300, 2112), (2332, 2100), (2367, 2082), (2387, 2080), (2408, 2118), (2392, 2125), (2347, 2137), (2345, 2147), (2315, 2147))]
TRAVA_HOTEL = [m_(p) for p in ((1330, 1800), (1500, 1770), (1700, 1880), (1830, 2120), (1830, 2700), (1330, 2700))]
def tvary(D, osm):
    """Zoznamy plôch a čiar v metroch: strk, asf, dlaz = [('p', body) | ('c', body, šírka)], kol = osi dvoch koľají, cyklo = os cyklotrasy, hlavna = os hlavnej cesty."""
    ox, oy = D['origin']; P = lambda p: ((p[0] - ox) / 10, -(p[1] - oy) / 10); T = {'strk': [('p', SVETLY), ('p', DVOR)], 'asf': [('p', VJAZD), ('p', JUH)], 'mapa': [], 'dlaz': [('p', HOTEL)], 'kol': [], 'cyklo': [], 'hlavna': [], 'kemp': [P(p) for p in D['boundary']]}
    for a in D.get('areas', []):
        k = {'gravel': 'strk', 'play': 'strk', 'asphalt': 'asf', 'paved': 'dlaz'}.get(a['kind'])
        if k: T[k].append(('p', [P(p) for p in a['pts']]))
    for r in D.get('roads', []):
        q = [P(p) for p in r['pts']]
        if not r.get('tracks'): T['asf' if r['kind'] == 'asphalt' else 'dlaz'].append(('c', q if r['kind'] == 'asphalt' else oblo(q), r['w'] / 10)); continue
        q = oblo(q, 4); s = [p for p in q if p[1] >= SEVER - .6]; j = [p for p in q if p[1] <= SEVER + .6]
        if len(s) > 1: T['strk'].append(('c', s, 3.35))
        if len(j) > 1: T['kol'].append(j)
    if osm:
        W = {w['id']: w for w in osm['ways']}; px = lambda i: [m_(((p[0] - 708808) * 10, (5384466 - p[1]) * 10)) for p in W[i]['xy']]
        T['mapa'] += [('p', px(i)) for i in (840109513, 1393648352, 1451969534)] + [('c', px(i), 1.6) for i in (1466432302, 1466432303, 1466432304, 1532056813, 1532056814)] + [('c', px(i), 5.2) for i in (54510947, 781360700)]
        T['mapa'] += [('c', px(i), 5.6 if W[i]['tags'].get('name') == 'Odborárska' else 3.8) for i in (54510925, 54510934, 54511035, 303196964, 303196984, 333237085, 333237086, 405424350, 405424352, 405424353, 781360698, 1307322832)]
        T['cyklo'] = px(430076969); T['mapa'].append(('c', T['cyklo'], 2.6)); T['kol'] += [px(i) for i in (405424354, 1393648351)]
        # hlavná cesta z mapy, posunutá na stred vozovky modelu (susedia.py ju kreslí medzi y = 80 a −49 m)
        hl = [((p[0] - 708808) * 10, (5384466 - p[1]) * 10) for p in W[4881813]['xy']]
        def na_y(y):
            for p, s in zip(hl, hl[1:]):
                if min(p[1], s[1]) <= y <= max(p[1], s[1]) and p[1] != s[1]: return p[0] + (s[0] - p[0]) * (y - p[1]) / (s[1] - p[1])
        p0, p1 = 2780 - na_y(1000), 2951 - na_y(2290); os_ = [(na_y(y) + p0 + (p1 - p0) * min(1, max(0, (y - 1000) / 1290)), y) for y in range(-20, 4430, 20) if na_y(y)]
        T['hlavna'] = [m_(p) for p in os_]; T['mapa'] += [('c', T['hlavna'], 9.6), ('c', [m_((x - 60, y)) for x, y in os_], 2.5)]; T['strk'].append(('c', [m_((x + 12, y)) for x, y in os_], 11.8))
    return T
def sdf(M, T):
    out = []
    for k in ('strk', 'asf', 'dlaz'):
        D = M.prazdna()
        kresli = lambda E, tt: [M.poly(E, t[1]) if t[0] == 'p' else M.ciara(E, t[1], t[2]) for t in tt]; kresli(D, T[k])
        if k == 'asf': E = M.prazdna(); kresli(E, T['mapa']); h = M.prazdna(); M.poly(h, T['kemp']); D = np.minimum(D, np.maximum(E, -h))      # vnútri kempu platí náš plán, nie mapa ulíc
        out.append(D)
    D = M.prazdna(); [M.ciara(D, q, 0) for q in T['kol']]; return out + [D]
def koduj(S): return np.stack([np.clip(np.round((d / (2 * RS) + (.5 if i < 3 else 0)) * 255), 0, 255).astype(np.uint8) for i, d in enumerate(S)], -1)
def odtien(D, T, breh):
    """Farba trávy v celom okolí: veľké a malé tónové škvrny, ďatelina, len náznak kosenia; mimo kempu lúka. Nikde suchá ani vychodená."""
    M = Mapa(OX0, OY1, OROZ / ON, ON, ON); X, Y = np.meshgrid(M.X, M.Y); n = lambda a, b, s, q=1.0: np.clip(sum2(ON, OROZ, a, b, s, q), -2.2, 2.2); ox, oy = D['origin']; P = lambda p: ((p[0] - ox) / 10, -(p[1] - oy) / 10)
    vel, str_, mal, dat, sve = n(10, 55, 21), n(2.0, 9, 22), n(.7, 2.2, 23), n(1.6, 9, 24), n(3, 16, 25)
    h = M.prazdna(12); M.poly(h, [P(p) for p in D['boundary']], 12); ho = M.prazdna(12); M.poly(ho, TRAVA_HOTEL, 12); cy = M.prazdna(12)
    if T['cyklo']: M.ciara(cy, T['cyklo'], 2.6, 12)
    luka = ss(h, .6, 4.5) * ss(ho, -1, 3) * ss(cy + .5 * mal, 1.0, 2.2)
    a = math.radians(20); u = (X * math.cos(a) + Y * math.sin(a)) / 1.7 + .10 * str_; pas = ss(np.abs(u % 2 - 1), .32, .68) * 2 - 1          # pás po kosačke 1,7 m, sotva viditeľný
    f = 1 + .125 * vel + .11 * str_ + .05 * mal + .024 * pas * (1 - luka) * (.6 + .4 * np.clip(sve, -1, 1)); g = 1 + .10 * vel + .12 * str_ + .065 * mal
    sv, da, sl, lu, kl, br = (lin(q) for q in (SVIEZA, DATELINA, SVETLA, LUKA, KLASY, BREH)); mi = lambda c, d, k: c + (d - c) * k[..., None]
    A = mi(np.broadcast_to(sv, X.shape + (3,)), sl, .55 * ss(sve, -.1, 1.7)); A = mi(A, da, .62 * ss(dat, .55, 1.35)) * f[..., None]
    B = mi(np.broadcast_to(lu, X.shape + (3,)), kl, .55 * ss(sve + .35 * mal, .1, 1.9)); B = mi(B, da, .55 * ss(dat, .3, 1.3)) * g[..., None]
    c = mi(A, B, luka); b = np.interp(Y[:, 0], breh[::-1, 1], breh[::-1, 0])[:, None]; c = mi(c, br * (1 + .2 * mal[..., None]), .75 * (1 - ss((X - b) * .917 + 1.2 * str_, 1.5, 6)))      # vyššia svieža tráva pri vode
    po = M.prazdna(12); [M.ciara(po, [P(p) for p in w['pts']], 0, 12) for w in D.get('water', [])]; c = mi(c, br, .7 * (1 - ss(po + .35 * mal, 2.0, 3.6)))
    return np.concatenate([np.clip(np.round(c / sv / 2 * 255), 0, 255), np.round(luka * 255)[..., None]], -1).astype(np.uint8)
def breh_rieky(rieka):
    """Brehová čiara Váhu (x, y) po pol metre z mapy rieky, vyhladená na 6 m; rieka = mapa 0,5 m, riadok 0 je sever."""
    n = rieka.shape[0]; y = 180 - (np.arange(n) + .5) * .5; k = np.array([np.nonzero(r)[0].max() if r.any() else -1 for r in rieka]); x = -216 + (k + 1) * .5; ok = k >= 0; q = np.polyfit(y[ok], x[ok], 2); x = np.where(ok, x, np.polyval(q, y)); w = np.hanning(15)[1:-1]; w /= w.sum(); return np.stack([np.convolve(np.pad(x, 6, 'edge'), w, 'valid'), y], 1)
def vyrob(D, osm, rieka, cesta=None):
    """Vráti slovník polí; keď je v súbore cesta výsledok pre tie isté vstupy, len ho načíta."""
    kl = hashlib.md5(open(os.path.abspath(__file__), 'rb').read() + json.dumps([D[k] for k in ('areas', 'roads', 'water', 'boundary', 'origin')], sort_keys=True).encode()).hexdigest()
    if cesta and os.path.exists(cesta):
        try:
            with np.load(cesta) as z:
                if str(z['kluc']) == kl: return {k: z[k] for k in z.files}
        except Exception as e: print('[foto] masky zeme sa vyrobia znova:', e)
    T = tvary(D, osm); breh = breh_rieky(rieka); K_ = sdf(Mapa(KX0, KY1, KROZ / KN, KN, KN), T); O_ = sdf(Mapa(OX0, OY1, OROZ / ON, ON, ON), T); V = {'kluc': kl, 'kemp': koduj(K_), 'okolie': koduj(O_), 'ton': odtien(D, T, breh), 'breh': breh.astype(F4), 'hlavna': np.array(T['hlavna'], F4).reshape(-1, 2)}
    if cesta:
        os.makedirs(os.path.dirname(cesta), exist_ok=True); t = '%s.%d.npz' % (cesta, os.getpid()); np.savez_compressed(t, **V)
        try: os.replace(t, cesta)
        except OSError: os.remove(t)                          # iný Blender práve číta starý súbor: nabudúce
    return V
def metre(A, i=None):                                         # kód -> metre
    q = A.astype(F4) / 255; return q[..., 3] * 2 * RS if i == 3 else (q[..., i] - .5) * 2 * RS
def vzorka(S, x, y, x0=KX0, y1=KY1, roz=KROZ):                # hodnota mapy v bodoch (bilineárne)
    h, w = S.shape; u = np.clip((np.asarray(x) - x0) / roz * w - .5, 0, w - 1.001); v = np.clip((y1 - np.asarray(y)) / roz * h - .5, 0, h - 1.001); i, j = v.astype(int), u.astype(int); fu, fv = u - j, v - i
    return (S[i, j] * (1 - fu) + S[i, j + 1] * fu) * (1 - fv) + (S[i + 1, j] * (1 - fu) + S[i + 1, j + 1] * fu) * fv

if __name__ == '__main__':
    import time
    from PIL import Image
    TU = os.path.dirname(os.path.abspath(__file__)); FOTO = os.path.dirname(TU); D = json.load(open(os.path.join(FOTO, 'out', 'work-pullmann', 'camp.json'), encoding='utf-8')); osm = json.load(open(os.path.join(FOTO, '..', '_src', 'pullmann', 'osm_local.json'), encoding='utf-8')); t = time.time()
    V = vyrob(D, osm, np.load(os.path.join(FOTO, 'out', 'okolie-pullmann.npz'))['rieka']); print('masky %.1f s' % (time.time() - t)); von = sys.argv[1]
    def farba(S, x0, y1, roz):
        n = S.shape[0]; s, a, d, k = (metre(S, i) for i in range(4)); M = Mapa(x0, y1, roz / n, n, n); t = V['ton'].astype(F4) / 255; i = np.clip(((OY1 - M.Y) / OROZ * ON).astype(int), 0, ON - 1); j = np.clip(((M.X - OX0) / OROZ * ON).astype(int), 0, ON - 1); c = t[i][:, j, :3] * 2 * lin(SVIEZA)
        for m, f in ((np.minimum(s, np.abs(k - ROZCHOD) - .37), '#b3a88d'), (d, '#a5a198'), (a, '#8b8985')): w = np.clip(.5 - m / (roz / n), 0, 1)[..., None]; c = c * (1 - w) + lin(f) * w
        return Image.fromarray((np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055) * 255).clip(0, 255).astype(np.uint8))
    farba(V['kemp'], KX0, KY1, KROZ).save(os.path.join(von, 'masky-kemp.png')); farba(V['okolie'], OX0, OY1, OROZ).save(os.path.join(von, 'masky-okolie.png'))
