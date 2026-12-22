# Mapka príjazdu z diaľnice ku kempu (obr/cesta.svg) z vrstiev OpenStreetMap, ktoré pripravil kempy/mapa-sk/2-osm.py. Popisky kreslí stránka, aby sa dali preložiť.
# python kempy/pullmann/web/_dielna/cesta.py
import heapq, json, math, os, sys
import numpy as np
TU = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(TU); MSK = os.path.join(WEB, '..', '..', 'mapa-sk'); sys.path.insert(0, MSK)
from mapa import DATA, proj, zbiehanie
STRED, SIR, VYS, W = (48.5846, 17.8205), 6900, 4900, 1080                    # stred výrezu, rozmer v metroch, šírka obrázka
CIEL, ZJAZD, STANICA = (48.57560, 17.83560), (48.5919, 17.7915), (48.5933, 17.8147)
cx, cy = (float(v) for v in proj(*STRED)); a = math.radians(zbiehanie(STRED[1])); ca, sa = math.cos(a), math.sin(a); k = W / SIR; H = round(VYS * k)
def px(x, y): dx, dy = x - cx, y - cy; return (dx * ca - dy * sa) * k + W / 2, H / 2 - (dx * sa + dy * ca) * k      # sever hore
def ll(q): return px(*(float(v) for v in proj(*q)))
def dp(p, e):
    if len(p) < 3: return p
    ok = {0, len(p) - 1}; st = [(0, len(p) - 1)]
    while st:
        i, j = st.pop(); (x0, y0), (x1, y1) = p[i], p[j]; dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy); m = b = 0
        for t in range(i + 1, j):
            d = abs((p[t][0] - x0) * dy - (p[t][1] - y0) * dx) / L if L else math.hypot(p[t][0] - x0, p[t][1] - y0)
            if d > m: m, b = d, t
        if m > e: ok.add(b); st += [(i, b), (b, j)]
    return [p[i] for i in sorted(ok)]
def d(p, z=False, m=1):                                                        # zápis čiary; m = 0 celé body, 1 na desatiny
    return 'M' + 'L'.join(f'{x:.{m}f} {y:.{m}f}' for x, y in p) + ('Z' if z else '')
Z = np.load(os.path.join(DATA, 'osm-ciary.npz')); xy, zac, tr = Z['xy'], Z['zac'], Z['trieda']; R = max(SIR, VYS) * .75
prve = xy[zac[:-1]]; blizko = np.flatnonzero((abs(prve[:, 0] - cx) < R) & (abs(prve[:, 1] - cy) < R)); vrstvy, G = {}, {}
for i in blizko:
    t = int(tr[i]); c = xy[zac[i]:zac[i + 1]].astype(float)
    if t <= 13:
        w = {0: 1.0, 1: 1.0, 4: 1.0, 5: 1.0, 6: 1.05, 7: 1.05, 8: 1.3, 9: 1.3}.get(t, 2.2); q = [tuple(np.round(p, 1)) for p in c]
        for u, v in zip(q[:-1], q[1:]): L = math.dist(u, v) * w; G.setdefault(u, []).append((v, L)); G.setdefault(v, []).append((u, L))
    s = 'dial' if t < 2 else 'hlavna' if t < 8 else 'stred' if t < 10 else 'ulica' if t < 14 else 'zel' if t == 40 else 'rieka' if t == 30 else None
    if s:
        p = [px(*q) for q in c]; X, Y = [q[0] for q in p], [q[1] for q in p]
        if max(X) > -20 and min(X) < W + 20 and max(Y) > -20 and min(Y) < H + 20: vrstvy.setdefault(s, []).append(d(dp(p, .6 if s != 'ulica' else 1.1), m=0 if s == 'ulica' else 1))
def najblizsi(q): x, y = (float(v) for v in proj(*q)); return min(G, key=lambda n: math.dist(n, (x, y)))
od, do = najblizsi(ZJAZD), najblizsi(CIEL); D, pred, h = {od: 0}, {}, [(0, od)]
while h:
    c, n = heapq.heappop(h)
    if n == do: break
    if c > D[n]: continue
    for m, w in G[n]:
        if c + w < D.get(m, 1e18): D[m] = c + w; pred[m] = n; heapq.heappush(h, (c + w, m))
cesta = [do]
while cesta[-1] != od: cesta.append(pred[cesta[-1]])
cesta.reverse(); km = sum(math.dist(u, v) for u, v in zip(cesta[:-1], cesta[1:])) / 1000; print('cesta', round(km, 2), 'km', len(cesta), 'bodov')
A = np.load(os.path.join(DATA, 'osm-plochy.npz')); PXY = A['xy']; PZ = A['zac']; PT = A['trieda']; TR = [str(x) for x in A['nazvy']]
pl = {}; pr = PXY[PZ[:-1]]
for i in np.flatnonzero((abs(pr[:, 0] - cx) < R * 2.2) & (abs(pr[:, 1] - cy) < R * 2.2)):
    n = TR[int(PT[i])] if 0 <= PT[i] < len(TR) else ''; s = 'voda' if n == 'voda' else 'les' if n.startswith('les') else 'mesto' if n in ('obytne', 'priemysel') else 'park' if n in ('park', 'zahrady') else None
    if not s: continue
    p = [px(*q) for q in PXY[PZ[i]:PZ[i + 1]].astype(float)]; X, Y = [q[0] for q in p], [q[1] for q in p]
    if max(X) < 0 or min(X) > W or max(Y) < 0 or min(Y) > H or (max(X) - min(X)) * (max(Y) - min(Y)) < 90: continue
    pl.setdefault(s, []).append(d(dp(p, 1.0), True, 0 if s != 'voda' else 1))
F = {'mesto': '#f3f1ec', 'les': '#dcead6', 'park': '#e6f0df', 'voda': '#a9d0e4'}; C = {'rieka': ('#a9d0e4', 5), 'ulica': ('#e4e3dd', 1.6), 'stred': ('#d9d8d0', 3.4), 'hlavna': ('#cfcdc3', 5), 'zel': ('#b9bcb8', 1.6), 'dial': ('#e2b45a', 6)}
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><rect width="{W}" height="{H}" fill="#fbfaf6"/>']
for s in ('mesto', 'park', 'les', 'voda'):
    if s in pl: o.append(f'<path fill="{F[s]}" fill-rule="evenodd" d="{"".join(pl[s])}"/>')
for s in ('rieka', 'ulica', 'zel', 'stred', 'hlavna', 'dial'):
    if s in vrstvy: o.append(f'<path fill="none" stroke="{C[s][0]}" stroke-width="{C[s][1]}" stroke-linejoin="round" stroke-linecap="round" d="{"".join(vrstvy[s])}"/>')
c = d(dp([px(*p) for p in cesta], .8)); o.append(f'<path fill="none" stroke="#fff" stroke-width="13" stroke-linejoin="round" stroke-linecap="round" d="{c}"/><path fill="none" stroke="#17694a" stroke-width="7" stroke-linejoin="round" stroke-linecap="round" d="{c}"/></svg>')
open(os.path.join(WEB, 'obr', 'cesta.svg'), 'w', encoding='utf-8').write(''.join(o))
print(os.path.getsize(os.path.join(WEB, 'obr', 'cesta.svg')) // 1024, 'kB', W, H, {n: [round(v / q, 4) for v, q in zip(ll(p), (W, H))] for n, p in {'kemp': CIEL, 'zjazd': ZJAZD, 'stanica': STANICA, 'mesto': (48.5895, 17.8230), 'most': (48.5860, 17.8367), 'slnava': (48.5700, 17.8262), 'vah': (48.6040, 17.8440), 'banka': (48.5800, 17.8480), 'zastavka': (48.5752, 17.8362)}.items()})
