# Cesta autom z kempu ku každému miestu a na začiatok peších trás: najrýchlejšia po cestách OpenStreetMap (vrstvy z kempy/mapa-sk/2-osm.py).
# python kempy/pullmann/web/_dielna/cesty-autom.py  ->  data/cesty.json {id výletu: zakódovaná čiara}
import heapq, json, math, os, sys
import numpy as np
TU = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(TU); MSK = os.path.normpath(os.path.join(WEB, '..', '..', 'mapa-sk')); sys.path.insert(0, MSK)
from mapa import DATA, proj, unproj
RYCH = {0: 118, 1: 55, 2: 90, 3: 50, 4: 72, 5: 45, 6: 66, 7: 45, 8: 56, 9: 40, 10: 42, 11: 28, 12: 12, 13: 14}      # km/h podľa triedy cesty
KEMP = (48.57560, 17.83560)
Z = np.load(os.path.join(DATA, 'osm-ciary.npz')); xy, zac, tr = Z['xy'], Z['zac'], Z['trieda']; ok = np.flatnonzero((tr >= 0) & (tr <= 13)); P0 = xy[zac[ok]]
ok = ok[(P0[:, 0] > -192000) & (P0[:, 0] < -82000) & (P0[:, 1] > -62000) & (P0[:, 1] < 46000)]; idx = np.concatenate([np.arange(zac[i], zac[i + 1]) for i in ok]); body = xy[idx]
U, inv = np.unique(np.ascontiguousarray(body).view([('x', 'f4'), ('y', 'f4')]).ravel(), return_inverse=True); X, Y = U['x'].astype(float), U['y'].astype(float); print('uzlov', len(U), 'ciest', len(ok), flush=True)
adj = [[] for _ in range(len(U))]; o = 0
for i in ok:
    n = int(zac[i + 1] - zac[i]); q = inv[o:o + n]; o += n; v = RYCH[int(tr[i])] / 3.6
    for a, b in zip(q[:-1].tolist(), q[1:].tolist()): t = math.hypot(X[a] - X[b], Y[a] - Y[b]) / v; adj[a].append((b, t)); adj[b].append((a, t))
def blizko(la, lo, len_dostupne=None):
    x, y = (float(v) for v in proj(la, lo)); d = np.hypot(X - x, Y - y)
    if len_dostupne is not None: d = np.where(np.isfinite(len_dostupne), d, np.inf)
    i = int(d.argmin()); return i, float(d[i])
s, _ = blizko(*KEMP); D = np.full(len(U), np.inf); D[s] = 0; pred = np.full(len(U), -1); h = [(0.0, s)]
while h:
    c, n = heapq.heappop(h)
    if c > D[n]: continue
    for m, w in adj[n]:
        if c + w < D[m]: D[m] = c + w; pred[m] = n; heapq.heappush(h, (c + w, m))
def dp(p, e):
    good = {0, len(p) - 1}; st = [(0, len(p) - 1)]
    while st:
        i, j = st.pop(); (x0, y0), (x1, y1) = p[i], p[j]; dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy); m = b = 0
        for t in range(i + 1, j):
            d = abs((p[t][0] - x0) * dy - (p[t][1] - y0) * dx) / L if L else math.hypot(p[t][0] - x0, p[t][1] - y0)
            if d > m: m, b = d, t
        if m > e: good.add(b); st += [(i, b), (b, j)]
    return [p[i] for i in sorted(good)]
def zapis(p):
    out, a0, b0 = '', 0, 0
    for x, y in p:
        la, lo = unproj(x, y); a, b = round(float(la) * 1e5), round(float(lo) * 1e5)
        for v in (a - a0, b - b0):
            v = ~(v << 1) if v < 0 else v << 1
            while v >= 32: out += chr((32 | (v & 31)) + 63); v >>= 5
            out += chr(v + 63)
        a0, b0 = a, b
    return out
A = json.load(open(os.path.join(MSK, 'data', 'atrakcie.json'), encoding='utf-8'))['miesta']; T = json.load(open(os.path.join(MSK, 'data', 'trasy.json'), encoding='utf-8'))['trasy']; C = []
for m in A:
    if m['dojazd']['autoKm'] >= 3: c = m['dojazd'].get('ciel') or m; C.append((m['id'], c['sirka'], c['dlzka'], m['dojazd']['autoKm']))
for t in T:
    if not t['zaciatok']['kemp']: C.append((('pesi-' if t['druh'] == 'pesi' else 'bicykel-') + t['id'].removesuffix('-pesi'), t['zaciatok']['lat'], t['zaciatok']['lon'], t['zaciatok']['zKempu']['autoKm']))
von = {}
for id, la, lo, km in C:
    n, d = blizko(la, lo, D); c = [n]
    while c[-1] != s and pred[c[-1]] >= 0: c.append(int(pred[c[-1]]))
    c.reverse(); p = [(X[i], Y[i]) for i in c]; L = sum(math.dist(a, b) for a, b in zip(p[:-1], p[1:])) / 1000; zle = c[0] != s or d > 700 or abs(L - km) > max(2.5, km * .22)
    print(f'{id:28s} {L:6.1f} km (udaj {km}) od cesty {d:4.0f} m', 'VYNECHANE' if zle else '')
    if not zle: von[id] = zapis(dp(p, 28))
json.dump(von, open(os.path.join(WEB, 'data', 'cesty.json'), 'w')); print(len(von), 'ciest', os.path.getsize(os.path.join(WEB, 'data', 'cesty.json')) // 1024, 'kB')
