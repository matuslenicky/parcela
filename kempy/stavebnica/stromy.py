# Camping Lekno: stromy. Vlastný generátor: obal koruny podľa druhu -> trsy (konáre s lístím) -> kostra kolonizáciou priestoru -> hrúbky -> vetvičky -> listy ako plôšky.
# Časť "tvar" je čisté numpy (vyrob), časť "blender" z toho robí siete. prototyp(K, druh, v, uroven), postav(K, R, O), les(K, P, kolekcia, seed).
import hashlib, math, os
import numpy as np
try: import bpy
except ImportError: bpy = None

TU = os.path.dirname(os.path.abspath(__file__)); SKLAD = os.path.join(TU, '..', 'foto', 'out', 'krasa', 'stromy-sklad')
# výška a polomer prototypu v metroch, počet variantov
ROZMER = {'lipa': (10.5, 3.3), 'javor': (11.5, 3.7), 'breza': (11.0, 2.3), 'buk': (12.0, 3.7), 'jelsa': (10.0, 2.5), 'vrba': (9.0, 3.9), 'borovica': (16.0, 2.9), 'smrek': (14.0, 2.5), 'mlady': (5.2, 1.7)}
VARIANTY = {'lipa': 3, 'javor': 3, 'breza': 3, 'buk': 3, 'jelsa': 2, 'vrba': 2, 'borovica': 3, 'smrek': 3, 'mlady': 4}

# ---------------------------------------------------------------- tvar (numpy)
def jed(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
HORE = np.array([0, 0, 1.0])
# obal(u): polomer koruny (0..1) v pomernej výške koruny u; spod = kde začína koruna (podiel výšky); trsy = počet, ro = veľkosť trsu voči R, plo = sploštenie
# kmen = polomer kmeňa, vodca = pokiaľ siaha priebežný kmeň, stup = strmosť konárov; list = (dĺžka, šírka), n = počet listov, vet = dĺžka vetvičky, m = listov na vetvičke, prev = previs vetvičky, tah = sklon rastu nahor
D_ = {
 'lipa':  dict(obal=lambda u: np.sin(np.pi * u ** .56) ** .55, spod=.20, trsy=34, ro=(.27, .43), plo=.80, kmen=.17, vodca=.72, stup=.95, list=(.076, .071), n=77000, vet=.24, m=8, prev=.42, tah=.10, sklon=(.55, .7, .36)),
 'javor': dict(obal=lambda u: np.sin(np.pi * u ** .68) ** .48, spod=.20, trsy=36, ro=(.27, .43), plo=.70, kmen=.20, vodca=.45, stup=.9, list=(.100, .100), n=72000, vet=.30, m=8, prev=.30, tah=.08, sklon=(.65, .6, .34)),
 'buk':   dict(obal=lambda u: np.sin(np.pi * u ** .62) ** .5, spod=.15, trsy=44, ro=(.25, .38), plo=.60, kmen=.20, vodca=.7, stup=.8, list=(.083, .059), n=77000, vet=.34, m=10, prev=.22, tah=.06, sklon=(.8, .45, .30)),
 'jelsa': dict(obal=lambda u: np.sin(np.pi * u ** .60) ** .8, spod=.13, trsy=44, ro=(.24, .36), plo=.72, kmen=.13, vodca=.92, stup=.7, list=(.072, .066), n=62000, vet=.26, m=8, prev=.2, tah=.06, sklon=(.55, .6, .38)),
 'breza': dict(obal=lambda u: np.sin(np.pi * u ** .62) ** .85, spod=.22, trsy=30, ro=(.28, .46), plo=.95, kmen=.11, vodca=.95, stup=1.5, list=(.066, .052), n=60000, vet=.85, m=20, prev=.93, tah=.22, sklon=(.15, .5, .8)),
 'vrba':  dict(obal=lambda u: np.sin(np.pi * u ** .78) ** .5, spod=.16, trsy=30, ro=(.28, .44), plo=.80, kmen=.26, vodca=.35, stup=1.1, list=(.126, .036), n=76000, vet=.80, m=18, prev=.82, tah=.16, sklon=(.3, .5, .7)),
 'borovica': dict(obal=lambda u: np.sin(np.pi * np.clip(u * .93 + .06, 0, 1) ** .95) ** .6, spod=.52, trsy=24, ro=(.27, .42), plo=.36, kmen=.17, vodca=.93, stup=.45, list=(.095, .014), n=13200, vet=.15, m=2, prev=0, tah=.10, sklon=(.6, .4, .4)),
 'mlady': dict(obal=lambda u: np.sin(np.pi * u ** .70) ** .75, spod=.30, trsy=22, ro=(.27, .42), plo=.85, kmen=.035, vodca=.9, stup=1.2, list=(.078, .056), n=19000, vet=.26, m=8, prev=.25, tah=.14, sklon=(.5, .5, .55)),
}
def sup(a, p=2.3, q=2.3): return lambda u: np.maximum(0, 1 - np.abs(2 * np.clip(u, 0, 1) ** a - 1) ** p) ** (1 / q)      # zaoblený obal (vajce, najširšie v u = .5 ** (1 / a))
D_['lipa'].update(obal=sup(.80), trsy=42, ro=(.24, .40), vet=.32, m=7, n=70000, vypln=.10); D_['javor'].update(obal=sup(.92, 2.5, 2.2), trsy=42, ro=(.24, .40), vet=.36, m=7, n=68000, vypln=.08); D_['buk'].update(obal=sup(.84, 2.2, 2.0), trsy=50, vet=.40, n=69000, vypln=.10, vodca=.55)
D_['javor']['dlan'] = 1; D_['jelsa'].update(obal=sup(.66, 2.0, 1.55), n=58000, vypln=.09); D_['mlady'].update(obal=sup(.80, 2.1, 1.9), trsy=26, vypln=.10); D_['vrba'].update(obal=sup(.95, 2.3, 2.1), vypln=.17, n=80000, list=(.126, .044), trsy=38, vet=.70)
# varianty s iným obrysom, nie len inou náhodou: dva stromy vedľa seba nesmú mať tú istú siluetu
TVAR = {('mlady', 1): dict(obal=sup(.95, 2.3, 2.1), spod=.33), ('mlady', 2): dict(obal=sup(.60, 2.0, 1.55), spod=.22, trsy=30), ('mlady', 3): dict(obal=sup(1.25, 2.3, 2.0), spod=.36, stup=1.5),
        ('lipa', 1): dict(obal=sup(.66, 2.1, 1.75), spod=.17), ('lipa', 2): dict(obal=sup(.98, 2.4, 2.2), spod=.25), ('javor', 1): dict(obal=sup(.74, 2.1, 1.8)), ('javor', 2): dict(obal=sup(1.12, 2.5, 2.3), spod=.24), ('buk', 1): dict(obal=sup(.68, 2.1, 1.8)), ('buk', 2): dict(obal=sup(1.0, 2.3, 2.1), spod=.2), ('breza', 1): dict(obal=sup(.62, 1.9, 1.5), spod=.18), ('breza', 2): dict(obal=sup(.92, 2.1, 1.9), spod=.3)}
def rozmiestni(rng, n, vyrob_bod, dmin):
    """n bodov s odstupom (hádzanie šípok, odstup sa postupne zmenšuje)."""
    B = [vyrob_bod()]; z = 0
    while len(B) < n:
        p = vyrob_bod(); z += 1
        if min(np.linalg.norm(p - q) for q in B) > dmin: B.append(p)
        elif z % 60 == 0: dmin *= .93
    return np.array(B)
def kostra(A, kmen, krok, dk, rng, stup, tah, zmin, zotrv=.45, it=240):
    """Kolonizácia priestoru: A = body, ku ktorým konáre rastú. Vzdialenosť trestá body pod uhlom konára, aby konáre z kmeňa stúpali."""
    N = 60000; P = np.zeros((N, 3)); par = np.full(N, -1); sm = np.zeros((N, 3)); det = np.zeros(N, int); n = len(kmen); P[:n] = kmen; par[1:n] = np.arange(n - 1); sm[:n] = jed(np.gradient(kmen, axis=0)); det[:n - 1] = 1
    def vzd(a, p):
        d = a[:, None] - p[None]; h = np.hypot(d[..., 0], d[..., 1]); return np.sqrt((d ** 2).sum(-1)) + .8 * np.maximum(0, stup * h - d[..., 2])
    D = vzd(A, P[:n]) + 99 * (P[:n, 2] < zmin)[None];                    # z holého kmeňa konáre nerastú
    bl = D.argmin(1); bd = D.min(1)
    for _ in range(it):
        if not len(A) or n > N - 3000: break
        u, inv = np.unique(bl, return_inverse=True); S = np.zeros((len(u), 3)); np.add.at(S, inv, jed(A - P[bl])); S = jed(jed(S) + zotrv * sm[u] * (det[u] == 0)[:, None] + np.array([0, 0, tah]) + rng.normal(0, .16, (len(u), 3)))
        k = len(u); P[n:n + k] = P[u] + S * krok; par[n:n + k] = u; sm[n:n + k] = S; det[u] += 1; Q = vzd(A, P[n:n + k]); j = Q.argmin(1); q = Q.min(1); lep = q < bd; bl = np.where(lep, n + j, bl); bd = np.where(lep, q, bd); n += k
        ok = (np.sqrt(((A - P[bl]) ** 2).sum(1)) > dk) & (det[bl] < 5); A, bl, bd = A[ok], bl[ok], bd[ok]
    return P[:n].copy(), par[:n].copy()
def hrubky(P, par, r0, rk, e=2.25):
    n = len(P); q = np.zeros(n); hl = np.full(n, -1); naj = np.zeros(n)
    for i in range(n - 1, -1, -1):
        if q[i] == 0: q[i] = 1
        p = par[i]
        if p >= 0:
            q[p] += q[i]
            if q[i] > naj[p]: naj[p] = q[i]; hl[p] = i
    r = r0 * q ** (1 / e); k = (rk - r0) / max(1e-6, r[0] - r0); f = np.clip((r - r0) / max(1e-6, r[0] - r0), 0, 1); return r0 + (r - r0) * (1 + (k - 1) * f ** .35), hl, q
def rurky(P, par, r, hl, rmin, seg_k, rmax=9.0):
    """Konáre ako rúrky pozdĺž hlavných vetiev; vráti V, F (trojuholníky)."""
    VV, FF, RR, n0 = [], [], [], 0
    for s in np.flatnonzero((par < 0) | (hl[np.maximum(par, 0)] != np.arange(len(P)))):
        ix = [s]
        while hl[ix[-1]] >= 0: ix.append(hl[ix[-1]])
        ix = np.array(ix); rr = r[ix].copy(); B = P[ix]
        if par[s] >= 0: B = np.vstack([P[par[s]], B]); rr = np.concatenate([[min(rr[0] * 1.25, r[par[s]] * .9)], rr])
        ok = (rr >= rmin) & (rr <= rmax); 
        if ok.sum() < 2: continue
        a = ok.argmax(); b = len(ok) - ok[::-1].argmax(); B, rr = B[a:b], rr[a:b]; m = len(B); rm = rr.max(); sg = max(3, int(round((12 if rm > .07 else 8 if rm > .035 else 5 if rm > .012 else 3) * seg_k)))
        T = jed(np.gradient(B, axis=0)); U = np.zeros((m, 3)); u = np.cross(T[0], [0, 0, 1.0] if abs(T[0][2]) < .9 else [1.0, 0, 0])
        for i in range(m): u = u - T[i] * (u @ T[i]); u = u / max(1e-9, np.linalg.norm(u)); U[i] = u
        W = np.cross(T, U); fi = np.arange(sg) * 2 * np.pi / sg; R_ = np.repeat(rr[:, None], sg, 1)
        if par[s] < 0 and rm > .05: z = B[:, 2:3]; R_ = R_ * (1 + np.exp(-np.maximum(z, 0) / .28) * (.42 + .30 * np.cos(fi * 5 + 1) * (sg >= 10))) * (1 + .05 * np.sin(fi * 3 + z * 1.7))      # koreňové nábehy
        VV.append((B[:, None] + (U[:, None] * np.cos(fi)[None, :, None] + W[:, None] * np.sin(fi)[None, :, None]) * R_[..., None]).reshape(-1, 3))
        i = np.arange(m - 1)[:, None] * sg; k = np.arange(sg)[None]; k2 = (k + 1) % sg; a_, b_, c_, d_ = i + k, i + k2, i + sg + k2, i + sg + k
        FF.append(np.concatenate([np.stack([a_, b_, c_], -1).reshape(-1, 3), np.stack([a_, c_, d_], -1).reshape(-1, 3)]) + n0); n0 += m * sg; RR.append(np.tile(np.repeat(rr[:-1], sg), 2))
    return (np.concatenate(VV), np.concatenate(FF), np.concatenate(RR)) if VV else (np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros(0))
def listy(B, d, nn, dl, si, zlom=.16, bok=.42, visi=.12, detail=False):
    """Zlomený kosoštvorec: 2 trojuholníky na list (stredná žila je hrana). B päta, d smer listu, nn líc. detail: srdcový obrys zo 4 trojuholníkov."""
    w = jed(np.cross(nn, d)); nn = np.cross(d, w); dl = np.broadcast_to(dl, len(B))[:, None]; si = np.broadcast_to(si, len(B))[:, None]; n = len(B)
    if detail:
        a, c, t = B + d * dl * .20 + nn * si * zlom * .8, B + d * dl * .58 + nn * si * zlom * .7 - nn * dl * visi * .3, B + d * dl - nn * dl * visi; V = np.stack([B, a - w * si * .47, c - w * si * .40, t, c + w * si * .40, a + w * si * .47], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 6
        return V, np.stack([i + [0, 1, 2], i + [0, 2, 3], i + [0, 3, 4], i + [0, 4, 5]], 1).reshape(-1, 3)
    c = B + d * dl * bok + nn * si * zlom; V = np.stack([B, c - w * si / 2, B + d * dl - nn * dl * visi, c + w * si / 2], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 4
    return V, np.stack([i + [0, 1, 2], i + [0, 2, 3]], 1).reshape(-1, 3)
def dlane(rng, B, d, nn, dl):
    """Javor zblízka: päť cípov z päty listu (5 trojuholníkov)."""
    w = jed(np.cross(nn, d)); nn = np.cross(d, w); dl = np.broadcast_to(dl, len(B))[:, None]; c = B + d * dl * .30; V = []
    for u, k, q in ((-1.95, .42, .13), (-.92, .62, .17), (0, .74, .19), (.92, .62, .17), (1.95, .42, .13)): e = d * math.cos(u) + w * math.sin(u); p = w * math.cos(u) - d * math.sin(u); V += [c - p * dl * q - e * dl * .08, c + p * dl * q - e * dl * .08, c + e * dl * k * rng.uniform(.85, 1.12, (len(B), 1)) - nn * dl * (.10 + .10 * abs(u))]
    return np.stack(V, 1).reshape(-1, 3), np.arange(len(B) * 15).reshape(-1, 3)
def trsky(rng, B, d, nn, dl):
    """Úroveň les: dva rozbiehavé trojuholníky namiesto listu, z diaľky chumáč lístia bez čitateľného tvaru."""
    w = jed(np.cross(nn, d)); nn = np.cross(d, w); n = len(B); q = rng.uniform(.65, 1.2, (4, n, 1)); dl = np.broadcast_to(dl, n)[:, None]; e = lambda a, b, c, k: B + jed(d * a + w * b + nn * c) * dl * k
    V = np.stack([B, e(.95, .22, .1, q[0]), e(.45, .9, -.25, q[1] * .75), B - d * dl * .1, e(.95, -.30, -.2, q[2]), e(.4, -.9, .2, q[3] * .75)], 1).reshape(-1, 3); return V, np.arange(n * 6).reshape(-1, 3)
IKO = (lambda t: jed(np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)])))((1 + 5 ** .5) / 2); IKF = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
def jadra(rng, C, ro, plo, k=.60):
    """Úroveň les: tmavé hrbolaté jadro v každom trse, aby cez korunu nepresvital kmeň ani zem."""
    V = C[:, None] + IKO[None] * ro[:, None, None] * k * rng.uniform(.6, 1.15, (len(C), 12, 1)) * np.array([1, 1, plo]); return V.reshape(-1, 3), (IKF[None] + np.arange(len(C))[:, None, None] * 12).reshape(-1, 3)
def obsyp(rng, s, P, smer_, os_, tony, vaha, N, k_list, m, detail=False, les=False):
    """Vetvičky s listami na uzloch P (smer_ = smer konára, os_ = smer von z trsu). Vráti V, F, odtieň na trojuholník."""
    nt = max(1, N // m); i = rng.choice(len(P), nt, p=vaha); L = s['vet'] * rng.uniform(.55, 1.25, nt); t = jed(smer_[i] * .55 + os_[i] * .55 + rng.normal(0, .55, (nt, 3)) + [0, 0, .12]); q = np.linspace(0, 1, m + 1)[1:] ** 1.1; pv = s['prev'] * rng.uniform(.6, 1.15, nt)
    D = jed(t[:, None] * (1 - np.minimum(1, q[None] * 1.5)[..., None] * pv[:, None, None]) + np.array([0, 0, -1.0]) * (np.minimum(1, q[None] * 1.5) * pv[:, None])[..., None]); Q = P[i][:, None] + np.cumsum(D * (L / m)[:, None, None], 1)
    a, b, c = s['sklon']; out = os_[i][:, None]; nn = jed(np.array([0, 0, a]) + out * b + rng.normal(0, c, (nt, m, 3))); bok = jed(np.cross(D, nn)) * np.where((np.arange(m) + rng.integers(0, 2, nt)[:, None]) % 2, 1, -1)[..., None]
    d = jed(D * .55 + bok * .75 + rng.normal(0, .25, (nt, m, 3)) + [0, 0, -.22]); nn = nn - d * (nn * d).sum(-1, keepdims=True); ve = rng.uniform(.72, 1.18, (nt, m)) * (1 - .25 * q[None] ** 3) * k_list
    od = tony[i][:, None] + rng.normal(0, .10, (nt, m)) + rng.normal(0, .07, (nt, 1)) + .16 * (q[None] - .5); V, F = listy(Q.reshape(-1, 3), d.reshape(-1, 3), jed(nn).reshape(-1, 3), s['list'][0] * ve.ravel(), s['list'][1] * ve.ravel() * rng.uniform(.85, 1.1, nt * m), detail=detail) if not (les or detail and 'dlan' in s) else dlane(rng, Q.reshape(-1, 3), d.reshape(-1, 3), jed(nn).reshape(-1, 3), s['list'][0] * 1.12 * ve.ravel()) if detail else trsky(rng, Q.reshape(-1, 3), d.reshape(-1, 3), jed(nn).reshape(-1, 3), s['list'][0] ** .5 * s['list'][1] ** .5 * 1.05 * ve.ravel()); od = np.repeat(od.ravel(), len(F) // od.size)
    if detail:                                                               # z výšky očí vidno aj samé vetvičky: tenké pásiky (odtieň -1 = kôra)
        X = np.concatenate([P[i][:, None], Q[:, 1::2]], 1); g = X.shape[1]; w = jed(rng.normal(0, 1, (nt, 1, 3))) * .0022; n0 = len(V); V = np.concatenate([V, np.stack([X - w, X + w], 2).reshape(-1, 3)]); e = (np.arange(nt)[:, None] * g + np.arange(g - 1)[None]).ravel()[:, None] * 2 + n0
        F = np.concatenate([F, np.stack([e + [0, 1, 3], e + [0, 3, 2]], 1).reshape(-1, 3)]); od = np.concatenate([od, np.full(nt * (g - 1) * 2, -1.0)])
    return V, F, od
def ihlice(rng, s, P, smer_, os_, tony, vaha, N, k_list, na):
    """Borovica: na konci výhonku štetka tenkých trojuholníkov (jeden = zväzok ihlíc)."""
    i = rng.choice(len(P), N, p=vaha); a = jed(smer_[i] * .4 + os_[i] * .5 + rng.normal(0, .45, (N, 3)) + [0, 0, .55]); B0 = P[i] + a * rng.uniform(.0, 1.0, (N, 1)) * s['vet'] + rng.normal(0, .05, (N, 3)); q = np.tile(np.arange(na) / na, (N, 1)) + rng.uniform(0, 1 / na, (N, na))
    r = jed(np.cross(a, rng.normal(0, 1, (N, 3))))[:, None]; r2 = np.cross(a[:, None], r); fi = rng.uniform(0, 2 * np.pi, (N, na, 1)); sir = 1.25 - .75 * q[..., None]; d = jed(a[:, None] * (1.15 - sir * .55) + (r * np.cos(fi) + r2 * np.sin(fi)) * sir)
    B = B0[:, None] + a[:, None] * (q[..., None] * .11 * k_list); dl = s['list'][0] * k_list * rng.uniform(.75, 1.2, (N, na, 1)); w = jed(np.cross(d, rng.normal(0, 1, (N, na, 3)))) * s['list'][1] * k_list * .5
    V = np.stack([B - w, B + w, B + d * dl], 2).reshape(-1, 3); od = (tony[i][:, None] + .28 * (q - .5) + rng.normal(0, .08, (N, na))).ravel(); return V, np.arange(len(V)).reshape(-1, 3), od
def smrek(rng, H, R, uroven, hust=1.0, kmen=.165, list=(.125, .040)):
    """Smrek: praslene konárov, z každého do strán previsnuté vetvičky, na nich krátke výhonky s ihličím (úzky zlomený kosoštvorec)."""
    les = uroven in ('les', 'okraj'); okr = uroven == 'okraj'; z = H * .05; pr = []
    while z < H * .985: pr.append(z); z += (.52 - .26 * z / H) * rng.uniform(.8, 1.2) * (1.15 if okr else 1.5 if les else 1) * hust
    bz, bl, ba = [], [], []; fi0 = 0; nerov = rng.normal(0, .12, 24).clip(-.2, .14); ko_ = []
    for z in pr:
        u = z / H; prof = 1.24 * R * ((1 - u) ** .84) * (1 - .30 * max(0, .12 - u) / .12); n = int(rng.integers(5, 8)) if not les else 5; fi0 += 2.4
        for k in range(n):
            if rng.uniform() < .07 and u < .8: continue                       # vylomený konár
            az = fi0 + 2 * np.pi * k / n + rng.normal(0, .16); f = 1 + nerov[int(az / (2 * np.pi) * 8) % 8 + 8 * min(2, int(u * 3))]; bz.append(z + rng.normal(0, .05)); bl.append(max(.12, prof * f * rng.uniform(.66, 1.10))); ba.append(az)
        if les: ko_.append((z, prof))
        else:
            for k in range(2): bz.append(z + .24 * rng.uniform(.6, 1.2)); bl.append(max(.1, prof * rng.uniform(.35, .62))); ba.append(rng.uniform(0, 7))
    bz, bl, ba = map(np.array, (bz, bl, ba)); ok = bz < H * .99; bz, bl, ba = bz[ok], bl[ok], ba[ok]; u = bz / H; n = len(bz); h = np.stack([np.cos(ba), np.sin(ba), 0 * ba], 1); bk = np.stack([-np.sin(ba), np.cos(ba), 0 * ba], 1)
    sk = -.38 + 1.05 * u ** 1.6 + rng.normal(0, .06, n); ob = .26 * (1 - u) + rng.normal(0, .03, n)                        # dolné konáre visia, konce sa dvíhajú; vrchné stúpajú
    poz = lambda j, s: h[j] * (s * bl[j])[..., None] + np.array([0, 0, 1.0]) * (bz[j] + bl[j] * (sk[j] * s + ob[j] * s ** 2.6))[..., None]
    st = .062 if not les else .088 if okr else .135; J, S = [], []
    for j in range(n): q = np.arange(st * .6, bl[j], st); J.append(np.full(len(q) * 2, j)); S.append(np.repeat(q / bl[j], 2))
    J, S = np.concatenate(J), np.concatenate(S); ns = len(J); str_ = np.tile([1, -1], ns // 2); S = np.clip(S + rng.normal(0, .012, ns), .02, 1); l2 = np.minimum(.75, (.09 + .46 * bl[J] * (1 - S) ** .75 * np.minimum(1, S * 5 + .25))) * rng.uniform(.6, 1.15, ns)
    Z = poz(J, S); t2 = jed(h[J] * .62 + bk[J] * (str_ * .85)[:, None] + rng.normal(0, .14, (ns, 3))); prv = (.30 + .55 * (1 - u[J])) * rng.uniform(.6, 1.2, ns); ks = .058 if not les else .085 if okr else .15
    J2 = np.repeat(np.arange(ns), np.maximum(1, (l2 / ks).astype(int))); poc = np.bincount(J2, minlength=ns); zac = np.cumsum(poc) - poc; q = (np.arange(len(J2)) - zac[J2] + rng.uniform(.2, .9, len(J2))) / poc[J2]; x = q * l2[J2]
    B = Z[J2] + t2[J2] * x[:, None] + np.array([0, 0, -1.0]) * (prv[J2] * x ** 1.5 * .95)[:, None]; m = len(B); d = jed(t2[J2] * .8 + h[J[J2]] * .35 + rng.normal(0, .38, (m, 3)) + np.array([0, 0, -1.0]) * (.15 + prv[J2] * q)[:, None]); nn = jed(np.array([0, 0, .9]) + rng.normal(0, .5, (m, 3))); nn = jed(nn - d * (nn * d).sum(1, keepdims=True)); vk = 1 if not les else 1.45 if okr else 2.4
    ko = S[J2] * .5 + q * .5; od = .22 + .66 * ko ** 1.9 + rng.normal(0, .09, m) + rng.normal(0, .07, n)[J[J2]]; V, F = listy(B, d, nn, list[0] * vk * rng.uniform(.7, 1.25, m), list[1] * vk * rng.uniform(.8, 1.2, m) * (1.3 if les else 1), .25, .4, .15); od = np.repeat(od, 2)
    if les:                                                                # tmavé hviezdicové sukne medzi praslenmi
        for z, p in ko_:
            q = np.arange(10) * .6283 + rng.uniform(0, 6); r_ = p * np.where(np.arange(10) % 2, .42, .74) * rng.uniform(.8, 1.15, 10); S_ = np.vstack([[[0, 0, z + .55 * p + .1]], np.stack([r_ * np.cos(q), r_ * np.sin(q), z - .30 * r_], 1)]); F = np.concatenate([F, np.stack([np.zeros(10, int), 1 + np.arange(10), 1 + (np.arange(10) + 1) % 10], 1) + len(V)]); V = np.concatenate([V, S_]); od = np.concatenate([od, rng.uniform(.05, .2, 10)])
    elif rng.uniform() < .75:                                              # šišky visia z koncov konárov v hornej štvrtine
        j = rng.choice(np.flatnonzero((u > .70) & (u < .96)), 46); X = poz(j, rng.uniform(.6, 1, 46)) - [0, 0, .03]; a = jed(rng.normal(0, 1, (46, 3)) * [1, 1, 0]); do = np.array([[0, 0, -1.0]]) + rng.normal(0, .12, (46, 3))
        for w_ in (a, np.cross(a, [0, 0, 1.0])): V3, F3 = listy(X, jed(do), jed(w_), .135, .042, 0, .45, 0); F = np.concatenate([F, F3 + len(V)]); V = np.concatenate([V, V3]); od = np.concatenate([od, np.full(len(F3), -1.0)])
    zk = np.linspace(-.15, H, 16); K_ = np.stack([.03 * np.sin(zk * .7), .03 * np.cos(zk * .9), zk], 1); rk = kmen * (1 - np.clip(zk / H, 0, 1)) ** .8 + .008; PP, pp, rr, hh = [*K_], [*range(-1, 15)], [*rk], [*range(1, 16), -1]
    if not les:
        for j in range(n):
            if bl[j] < .5: continue
            a = int(np.clip(np.searchsorted(zk, bz[j]) - 1, 0, 14)); s_ = np.linspace(0, .85, 6); X = poz(np.full(6, j), s_); i0 = len(PP)
            for k in range(6): PP.append(X[k]); pp.append(a if k == 0 else i0 + k - 1); rr.append(.006 + .013 * bl[j] / R * (1 - s_[k])); hh.append(i0 + k + 1 if k < 5 else -1)
    return (np.array(PP), np.array(pp), np.array(rr), np.array(hh)), (V, F, od)
def vyrob(druh, v, uroven):
    """Sieť stromu ako polia: V, F, materiál (0 kôra, 1 list, 2 kôl), odtieň na stenu."""
    H, R = ROZMER[druh]; rng = np.random.default_rng([sum(map(ord, druh)), v, 7]); les = uroven in ('les', 'okraj'); okr = uroven == 'okraj'; NL = 21000 if okr else 6000; kor = uroven == 'koruna'
    if druh == 'smrek': (P, par, r, hl), (V2, F2, od) = smrek(rng, H, R, uroven)
    else:
        s = {**D_[druh], **TVAR.get((druh, v), {})}; z0 = H * s['spod']; hk = H - z0; naklon = rng.normal(0, .03, 2); la = rng.uniform(0, 6.28, 3); lal = .15      # laloky: obrys nie je kruh
        def bod():
            while True:
                u = rng.uniform(.03, .97); ob = float(s['obal'](np.float64(u)))
                if rng.uniform() < ob * (.35 + .65 * ob): break
            q = rng.uniform(.0, 1) ** .42; fi = rng.uniform(0, 2 * np.pi); rr = R * max(0, ob * (1 + lal * (.6 * np.sin(2 * fi + la[0] + 2.2 * u) + .5 * np.sin(3 * fi + la[1] - 3.1 * u) + .4 * np.sin(5 * fi + la[2]))) - .20) * q; return np.array([rr * math.cos(fi), rr * math.sin(fi), z0 + u * hk])
        C = rozmiestni(rng, s['trsy'], bod, R * .66); nc = len(C); ro = R * rng.uniform(*s['ro'], nc); C[:, 2] = np.minimum(C[:, 2], H - ro * s['plo'] * .9); ton = rng.normal(0, .055, nc)
        os_kr = np.array([0, 0, z0 + hk * .35]); vn = jed(C - os_kr); A = []
        for c, q, e in zip(C, ro, vn): k = int(60 * (q / (.3 * R)) ** 2); a = jed(rng.normal(0, 1, (k, 3)) + e * .55 + [0, 0, .45]) * rng.uniform(.3, 1, (k, 1)) ** .4 * q; a[:, 2] *= s['plo']; A.append(c + a)
        zk = np.arange(-.15, H * s['vodca'], .26); f = zk / H; K_ = np.stack([naklon[0] * zk + .05 * np.sin(zk * .8 + v), naklon[1] * zk + .05 * np.cos(zk * .7 + 2 * v) - .05, zk], 1); K_[:, :2] -= K_[0, :2]
        P, par = kostra(np.concatenate(A), K_, .064 * R if druh != 'mlady' else .1, .078 * R, rng, s['stup'], s['tah'], z0 * .92); nk = len(K_)
        for _ in range(2): Q = P.copy(); w = np.ones(len(P)); np.add.at(Q, par[1:], P[1:]); np.add.at(w, par[1:], 1); Q[1:] += P[par[1:]]; w[1:] += 1; Q /= w[:, None]; Q[:nk] = P[:nk]; P = Q
        r, hl, poc = hrubky(P, par, .0042, s['kmen']); smer_ = jed(P - P[np.maximum(par, 0)]); ko = np.flatnonzero((poc < 14) & (np.arange(len(P)) >= nk))
        dc = ((P[ko][:, None] - C[None]) ** 2).sum(-1); kt = (dc / ro ** 2).argmin(1); vz = np.sqrt(dc[np.arange(len(ko)), kt]) / ro[kt]; os_ = jed((P[ko] - C[kt]) / ro[kt][:, None] + vn[kt] * .6 + [0, 0, .15]); von = np.clip(vz, 0, 1.2); tony = .42 + ton[kt] + .16 * (von - .6) + .10 * os_[:, 2]; ok = (vz < 1.35) & (P[ko][:, 2] > z0 - .02 * H); ko, os_, tony = ko[ok], os_[ok], tony[ok]; vaha = .12 + von[ok] ** 2.2 * (.75 + .5 * os_[:, 2].clip(-.5, 1)); vaha /= vaha.sum(); vn_ = np.clip(1.05 - von[ok], .05, 1); vn_ /= vn_.sum()      # listy sú na povrchu trsov, vnútro je holé a tmavé
        if druh == 'borovica': V2, F2, od = ihlice(rng, s, P[ko], smer_[ko], os_, tony, vaha, s['n'] if not les else 3400 if okr else 1000, 1 if not les else 1.6 if okr else 2.6, 12 if not les else 11)
        else: V2, F2, od = obsyp(rng, s, P[ko], smer_[ko], os_, tony, vaha, s['n'] if not les else NL, 1 if not les else (s['n'] / NL) ** .5 * .86, s['m'] if not les else 2, uroven == 'detail', les)
        if les: V3, F3 = jadra(rng, (C - vn * ro[:, None] * .35)[C[:, 2] > z0], ro[C[:, 2] > z0], s['plo'], .46 if druh not in ('borovica', 'breza') else .26); F2 = np.concatenate([F2, F3 + len(V2)]); V2 = np.concatenate([V2, V3]); od = np.concatenate([od, rng.uniform(.02, .2, len(F3))])
        if not les and s.get('vypln', .055):                                 # vnútro trsov: málo veľkých tmavých listov, aby cez korunu nepresvitala zem
            V3, F3, o3 = obsyp(rng, s, P[ko], smer_[ko], os_, tony - .20, vn_, int(s['n'] * s.get('vypln', .055) * (1.3 if uroven != 'detail' else 2.2)), 1.95 if uroven != 'detail' else 1.45, 5); F2 = np.concatenate([F2, F3 + len(V2)]); V2 = np.concatenate([V2, V3]); od = np.concatenate([od, o3])
    if druh in ('vrba', 'breza'): V2[:, 2] = np.maximum(V2[:, 2], .5 + .35 * np.sin(V2[:, 0] * 3) * np.cos(V2[:, 1] * 2.3))
    V1, F1, r1 = rurky(P, par, r, hl, .0045 if not les else .012 if okr else .03, 1 if not les else .5, .03 if kor else 9)
    if druh == 'mlady' and not (les or kor):                                  # oporné koly s priečkou
        a = .30; KP = np.array([[a, 0, -.2], [a, 0, 1.55], [-a, 0, -.2], [-a, 0, 1.55], [a + .05, .04, 1.42], [-a - .05, .04, 1.42]]); V3, F3, r3 = rurky(KP, np.array([-1, 0, -1, 2, -1, 4]), np.array([.034, .034, .034, .034, .024, .024]), np.array([1, -1, 3, -1, 5, -1]), 0, 1.4)
        V2 = np.concatenate([V2, V3]); F2 = np.concatenate([F2, F3 + len(V2) - len(V3)]); od = np.concatenate([od, np.full(len(F3), -2.0)])
    q = np.array([1, 1, 0]) * R / np.quantile(np.hypot(V2[:, 0], V2[:, 1]), .98) + [0, 0, H / max(H * .8, V2[:, 2].max())]; V1, V2 = V1 * q, V2 * q                  # koruna presne podľa ROZMER, osadenie s ňou ráta
    V, F, M, O_ = [V1, V2], [F1, F2 + len(V1)], [np.zeros(len(F1), int), np.where(od >= 0, 1, np.where(od < -1.5, 2, 0))], [np.clip(r1 / .1, 0, 1), od]                       # kôra: odtieň = hrúbka (tenké konáre brezy sú tmavé)
    return np.concatenate(V).astype(np.float32), np.concatenate(F).astype(np.int32), np.concatenate(M).astype(np.int32), np.concatenate(O_).astype(np.float32)

# ================================================================ letné druhy v skutočnej veľkosti (Pullmann): staré stromy, topoľ, platany, ihličnany do záhonu, kvety
# Pôvodné druhy vyššie ostávajú bez zmeny; nové majú vlastnú funkciu vyrob_l a vlastný kľúč skladu. Sieť sa delí na kmeň, korunu a kvety (casti), takže strom v kvete ani skrytý strom nepotrebuje ďalšiu kópiu lístia.
ROZMER.update({'topol': (33.0, 4.6), 'lipa_v': (18.5, 7.6), 'javor_v': (17.5, 7.2), 'agat': (14.5, 5.2), 'platan': (7.2, 1.85), 'maly': (7.0, 2.4), 'stromcek': (4.4, 1.15), 'borovica_v': (16.0, 4.2), 'smrek_m': (6.2, 1.6), 'ihlic': (3.6, .9),
               'cypris': (3.6, .62), 'zlata': (2.5, .45), 'oliva': (11.3, 5.0), 'cerveny': (4.2, 1.4), 'hlava': (8.0, 2.1)})
VARIANTY.update({'topol': 2, 'lipa_v': 2, 'javor_v': 1, 'agat': 2, 'platan': 4, 'maly': 3, 'stromcek': 3, 'borovica_v': 2, 'smrek_m': 2, 'ihlic': 2, 'cypris': 2, 'zlata': 2, 'oliva': 1, 'cerveny': 1, 'hlava': 2})
# navyše oproti D_: krok = dĺžka článku konára v m, body = hustota bodov v trse, odst = odstup trsov, typ listu (kos | lalok), hore = ťah vetvičiek nahor, kvet = druh kvetov, kvetov = počet chumáčov, rmin = najtenší kreslený konár
D_L = {
 'topol':   dict(obal=sup(.76, 2.0, 1.6), spod=.055, trsy=190, ro=(.20, .34), plo=2.0, kmen=.46, vodca=.90, stup=3.2, list=(.158, .142), n=76000, vet=.42, m=7, prev=.05, tah=.55, sklon=(.25, .8, .42), krok=.42, body=34, odst=.40, hore=.75, vypln=.20, rmin=.022, lal=.07, dno=.35),
 'lipa_v':  dict(obal=sup(.80, 2.4, 2.1), spod=.11, trsy=96, ro=(.15, .27), plo=.80, kmen=.40, vodca=.62, stup=.85, list=(.156, .148), n=86000, vet=.46, m=7, prev=.50, tah=.10, sklon=(.55, .7, .34), krok=.34, body=74, odst=.40, vypln=.19, rmin=.018, kvet='lipa', kvetov=1700),
 'javor_v': dict(obal=sup(.92, 2.5, 2.2), spod=.15, trsy=84, ro=(.16, .28), plo=.70, kmen=.42, vodca=.42, stup=.85, list=(.200, .195), n=52000, vet=.50, m=6, prev=.30, tah=.08, sklon=(.7, .6, .32), krok=.34, body=74, odst=.42, typ='lalok', vypln=.19, rmin=.018),
 'agat':    dict(obal=sup(.88, 2.2, 1.85), spod=.20, trsy=84, ro=(.13, .23), plo=.60, kmen=.24, vodca=.60, stup=.95, list=(.134, .070), n=80000, vet=.40, m=13, prev=.36, tah=.12, sklon=(.75, .4, .30), krok=.28, body=60, odst=.46, vypln=.13, rmin=.012, kvet='strapec', kvetov=420),
 'platan':  dict(obal=sup(.62, 1.9, 1.25), spod=.20, trsy=46, ro=(.20, .36), plo=1.05, kmen=.062, vodca=.94, stup=1.25, list=(.150, .150), n=12500, vet=.27, m=6, prev=.18, tah=.18, sklon=(.55, .55, .45), krok=.12, body=46, odst=.50, typ='lalok', hore=.25, vypln=.09, rmin=.0035),
 'maly':    dict(obal=sup(.80, 2.05, 1.6), spod=.25, trsy=42, ro=(.20, .36), plo=.80, kmen=.095, vodca=.70, stup=1.05, list=(.098, .086), n=30000, vet=.27, m=7, prev=.28, tah=.12, sklon=(.55, .6, .40), krok=.14, body=54, odst=.52, vypln=.12, rmin=.004, kvet='sulok', kvetov=420),
 'stromcek': dict(obal=sup(.80, 2.0, 1.7), spod=.34, trsy=24, ro=(.20, .36), plo=.9, kmen=.032, vodca=.90, stup=1.35, list=(.085, .062), n=7200, vet=.22, m=7, prev=.22, tah=.18, sklon=(.5, .5, .5), krok=.10, body=40, odst=.62, vypln=.06, rmin=.003, kvet='sulok', kvetov=130),
 'borovica_v': dict(obal=sup(.56, 2.3, 1.7), spod=.31, trsy=74, ro=(.17, .33), plo=.38, kmen=.23, vodca=.93, stup=.38, list=(.155, .034), n=15500, vet=.24, m=2, prev=0, tah=.10, sklon=(.6, .4, .4), krok=.20, body=44, odst=.50, rmin=.008, kmene=3),
 'oliva':   dict(obal=sup(.92, 2.3, 2.0), spod=.15, trsy=78, ro=(.15, .25), plo=.72, kmen=.24, vodca=.45, stup=.9, list=(.142, .066), n=60000, vet=.38, m=9, prev=.45, tah=.08, sklon=(.6, .6, .34), krok=.26, body=64, odst=.42, vypln=.08, rmin=.009, kvet='koral', kvetov=210),
 'cerveny': dict(obal=sup(.78, 2.0, 1.55), spod=.26, lal=.24, trsy=34, ro=(.22, .38), plo=.85, kmen=.05, vodca=.6, stup=1.1, list=(.075, .050), n=19000, vet=.22, m=8, prev=.2, tah=.12, sklon=(.5, .6, .4), krok=.09, body=48, odst=.5, vypln=.10, rmin=.003, kvet='sulok', kvetov=160),
 'hlava':   dict(obal=sup(1.05, 2.2, 1.7), spod=.36, trsy=44, ro=(.20, .36), plo=1.05, kmen=.42, vodca=.58, stup=.9, list=(.115, .100), n=20000, vet=.34, m=7, prev=.10, tah=.25, sklon=(.5, .6, .42), krok=.14, body=44, odst=.46, hore=.4, vypln=.10, rmin=.004, hlava=1),
}
TVAR_L = {('topol', 1): dict(obal=sup(.80, 2.2, 1.9), spod=.05), ('lipa_v', 1): dict(obal=sup(.95, 2.4, 2.2), spod=.16, trsy=84), ('agat', 1): dict(obal=sup(1.05, 2.2, 2.0), spod=.24, trsy=78),
          ('platan', 1): dict(obal=sup(.70, 2.0, 1.4), spod=.23), ('platan', 2): dict(obal=sup(.55, 1.8, 1.15), spod=.17, trsy=50), ('platan', 3): dict(obal=sup(.80, 2.0, 1.55), spod=.25, trsy=42),
          ('maly', 1): dict(obal=sup(.72, 2.1, 1.75), spod=.22), ('maly', 2): dict(obal=sup(1.0, 2.1, 1.8), spod=.28), ('stromcek', 1): dict(obal=sup(.95, 2.1, 1.8), spod=.38), ('stromcek', 2): dict(obal=sup(.66, 1.9, 1.5), spod=.28, trsy=28), ('borovica_v', 1): dict(kmene=2, spod=.37, obal=sup(.70, 2.3, 1.8), trsy=56), ('hlava', 1): dict(obal=sup(.9, 2.1, 1.6), spod=.40, trsy=38)}
IHL_L = {'smrek_m': dict(hust=.70, kmen=.10, list=(.125, .036)), 'ihlic': dict(hust=.95, kmen=.10, list=(.125, .040))}; IHL_M = {'smrek_m': .80, 'ihlic': .48}           # malé ihličnany: tá istá stavba ako smrek, počítaná vo väčšom a zmenšená (IHL_M)
def laloky(rng, B, d, nn, dl):
    """Dlaňovitý list platana a javora: tri cípy (3 trojuholníky), bočné mierne sklopené."""
    w = jed(np.cross(nn, d)); nn = np.cross(d, w); dl = np.broadcast_to(dl, len(B))[:, None]; c = B + d * dl * .22; V = []
    for u, k, q in ((-1.05, .62, .235), (0, .80, .27), (1.05, .62, .235)): e = d * math.cos(u) + w * math.sin(u); p = w * math.cos(u) - d * math.sin(u); V += [c - p * dl * q - e * dl * .16, c + p * dl * q - e * dl * .16, c + e * dl * k * rng.uniform(.86, 1.12, (len(B), 1)) - nn * dl * (.10 + .14 * abs(u))]
    return np.stack(V, 1).reshape(-1, 3), np.arange(len(B) * 9).reshape(-1, 3)
def olist(rng, s, P, sm, os_, tony, vaha, N, k_list, m, les=False):
    """Vetvičky s listami ako obsyp, navyše ťah nahor (topoľ, zrezaný strom) a laločnatý list. Vráti V, F, odtieň."""
    nt = max(1, N // m); i = rng.choice(len(P), nt, p=vaha); L = s['vet'] * rng.uniform(.55, 1.25, nt); t = jed(sm[i] * .5 + os_[i] * .6 + rng.normal(0, .5, (nt, 3)) + [0, 0, s.get('hore', .12)]); q = np.linspace(0, 1, m + 1)[1:] ** 1.1; pv = s['prev'] * rng.uniform(.6, 1.15, nt)
    oh = np.minimum(1, q[None] * 1.5); D = jed(t[:, None] * (1 - oh[..., None] * pv[:, None, None]) + np.array([0, 0, -1.0]) * (oh * pv[:, None])[..., None]); Q = P[i][:, None] + np.cumsum(D * (L / m)[:, None, None], 1)
    a, b, c = s['sklon']; nn = jed(np.array([0, 0, a]) + os_[i][:, None] * b + rng.normal(0, c, (nt, m, 3))); bok = jed(np.cross(D, nn)) * np.where((np.arange(m) + rng.integers(0, 2, nt)[:, None]) % 2, 1, -1)[..., None]
    d = jed(D * .55 + bok * .75 + rng.normal(0, .25, (nt, m, 3)) + [0, 0, -.22 + .3 * s.get('hore', 0)]); ve = (rng.uniform(.72, 1.18, (nt, m)) * (1 - .25 * q[None] ** 3) * k_list).ravel(); od = (tony[i][:, None] + rng.normal(0, .10, (nt, m)) + rng.normal(0, .07, (nt, 1)) + .16 * (q[None] - .5)).ravel()
    B, d, nn = Q.reshape(-1, 3), d.reshape(-1, 3), jed(nn).reshape(-1, 3); l0, l1 = s['list']
    if les: V, F = trsky(rng, B, d, nn, (l0 * l1) ** .5 * 1.05 * ve)
    elif s.get('typ') == 'lalok': V, F = laloky(rng, B, d, nn, l0 * ve)
    else: V, F = listy(B, d, nn, l0 * ve, l1 * ve * rng.uniform(.85, 1.1, len(ve)))
    return V, F, np.repeat(od, len(F) // len(od))
def kvitky(rng, B, nn, r):
    """Drobný kvet: päťcípa miska z 5 trojuholníkov."""
    w = jed(np.cross(nn, rng.normal(0, 1, nn.shape))); u = np.cross(nn, w); r = np.broadcast_to(r, len(B))[:, None]; V = []
    for k in range(5): f = k * 1.2566; e0, e1 = w * math.cos(f - .56) + u * math.sin(f - .56), w * math.cos(f + .56) + u * math.sin(f + .56); V += [B, B + (e0 + nn * .35) * r, B + (e1 + nn * .35) * r]
    return np.stack(V, 1).reshape(-1, 3), np.arange(len(B) * 15).reshape(-1, 3)
def kvety(rng, s, P, os_, vaha, k=1.0, zv=1.0):
    """Chumáče kvetov na koncoch vetvičiek. lipa = krémové drobné vidlice s listencom, sulok = guľky kvietkov, strapec = visiaci strapec agáta, koral = vzpriamená metlina. Vráti V, F, odtieň."""
    n = int(s['kvetov'] * k); i = rng.choice(len(P), n, p=vaha); o = os_[i]; t = s['kvet']; P = P + os_ * s['vet'] * .62      # zv = zväčšenie kvetov pri vzdialenom strome
    if t == 'sulok':
        c = P[i] + jed(o + [0, 0, .5] + rng.normal(0, .4, (n, 3))) * rng.uniform(.02, .10, (n, 1)); m = rng.integers(5, 10, n); j = np.repeat(np.arange(n), m); e = jed(rng.normal(0, 1, (len(j), 3)) + o[j] * .9 + [0, 0, .5]); V, F = kvitky(rng, c[j] + e * rng.uniform(.025, .065, (len(j), 1)) * zv, e, rng.uniform(.022, .033, len(j)) * zv); return V, F, np.repeat(np.clip(.5 + rng.normal(0, .16, n)[j] + rng.normal(0, .12, len(j)), 0, 1), 5)
    if t == 'lipa': m, dl, sm, L, de, si = 6, .072, np.array([0, 0, -1.0]) + o * .45, .13, .9, .034
    elif t == 'strapec': m, dl, sm, L, de, si = 15, .050, np.array([0, 0, -1.0]) + o * .22, .24, .75, .034
    else: m, dl, sm, L, de, si = 14, .070, np.array([0, 0, 1.0]) + o * .55, .30, .7, .030
    dl, L, si = dl * zv, L * zv, si * zv; sm = jed(sm + rng.normal(0, .14, (n, 3))); j = np.repeat(np.arange(n), m); q = np.tile((np.arange(m) + .5) / m, n); B = P[i][j] + o[j] * .05 + sm[j] * (q * L * rng.uniform(.75, 1.2, n)[j])[:, None]; d = jed(rng.normal(0, 1, (len(j), 3)) * de + sm[j] * .5 + o[j] * .3); nn = jed(o[j] + rng.normal(0, .6, (len(j), 3)) + [0, 0, .4])
    V, F = listy(B, d, nn, dl * (1.15 - .55 * q) * rng.uniform(.8, 1.2, len(j)), si * rng.uniform(.8, 1.2, len(j)) * (1.1 - .4 * q)); od = np.repeat(np.clip(.5 + rng.normal(0, .15, n)[j] + rng.normal(0, .14, len(j)), 0, 1), 2)
    if t == 'lipa': c = P[i] + o * .04; w = jed(sm + rng.normal(0, .35, (n, 3))); V2, F2 = listy(c, w, jed(o + rng.normal(0, .4, (n, 3))), .13 * zv, .034 * zv); F = np.concatenate([F, F2 + len(V)]); V = np.concatenate([V, V2]); od = np.concatenate([od, np.full(len(F2), .05)])      # listenec
    return V, F, od
def stlp(rng, druh, H, R):
    """Stĺpovitý cyprus a zlatá ihlica: vejáriky šupinatých vetvičiek na úzkom kuželi, vnútri tmavé jadro."""
    zl = druh == 'zlata'; n = 2300 if zl else 4300; u = rng.uniform(0, 1, n) ** (1.15 if zl else 1.05); prof = lambda u: (np.clip(1 - u, 0, 1) ** (.80 if zl else .62)) * np.minimum(1, .62 + 3.4 * u) + .02; fi = rng.uniform(0, 6.283, n); la = rng.uniform(0, 6.28, 3)
    vl = 1 + .10 * np.sin(3 * fi + 7 * u + la[0]) + .08 * np.sin(5 * fi - 13 * u + la[1]); h = np.stack([np.cos(fi), np.sin(fi), 0 * fi], 1); r = R * .86 * prof(u) * vl * rng.uniform(.55, 1.0, n) ** .5; z = H * (.03 + .93 * u); P = h * r[:, None] + np.stack([0 * z, 0 * z, z], 1)
    t = jed(h * (.62 if zl else .34) + [0, 0, 1.0] + rng.normal(0, .22, (n, 3))); bk = jed(np.cross(t, h + rng.normal(0, .5, (n, 3)))); L = (.24 if zl else .19) * rng.uniform(.7, 1.25, n) * (1.1 - .4 * u); V, F, O = [], [], []; k0 = 0; nn = jed(np.cross(bk, t))
    for a, k, po in ((-.95, .55, .15), (-.5, .78, .08), (0, 1, 0), (.5, .78, .08), (.95, .55, .15), (-.72, .50, .5), (.72, .50, .5)):
        d = jed(t * math.cos(a) + bk * math.sin(a) + rng.normal(0, .08, (n, 3))); v, f = listy(P + t * (L * po)[:, None], d, nn, L * k, L * (.17 if zl else .20), .1, .5, .10); V.append(v); F.append(f + k0); k0 += len(v); O.append(np.repeat(.44 + .30 * (r / np.maximum(R * .86 * prof(u) * vl, 1e-6) - .75) * 2 + .16 * po + rng.normal(0, .08, n), 2))
    m = 14; zz = np.linspace(.04, .93, 12); q = np.arange(m) * 2 * np.pi / m; J = np.concatenate([np.stack([R * .60 * prof(a) * np.cos(q), R * .60 * prof(a) * np.sin(q), np.full(m, H * a)], 1) for a in zz]); i = (np.arange(11)[:, None] * m + np.arange(m)[None]).ravel(); i2 = (np.arange(11)[:, None] * m + (np.arange(m)[None] + 1) % m).ravel(); FJ = np.concatenate([np.stack([i, i2, i2 + m], 1), np.stack([i, i2 + m, i + m], 1)])
    V.append(J); F.append(FJ + k0); O.append(np.full(len(FJ), .12)); K_ = np.stack([np.zeros(6), np.zeros(6), np.linspace(-.12, H * .6, 6)], 1); return (K_, np.arange(-1, 5), np.linspace(.05, .02, 6) * H / 3.6, np.array([1, 2, 3, 4, 5, -1])), (np.concatenate(V), np.concatenate(F), np.concatenate(O))
def kostra_l(A, P0, par0, krok, dk, rng, stup, tah, zmin, zotrv=.45, it=260):
    """Ako kostra, ale začína z ľubovoľného stromu uzlov (viac kmeňov) a počíta po častiach, aby veľké koruny nezabrali pamäť."""
    N = 90000; P = np.zeros((N, 3)); par = np.full(N, -1); sm = np.zeros((N, 3)); det = np.zeros(N, int); n = len(P0); P[:n] = P0; par[:n] = par0; sm[:n] = jed(P0 - P0[np.maximum(par0, 0)] + [0, 0, 1e-6]); np.add.at(det, par0[par0 >= 0], 1)
    def naj(a, p, trest=None):
        J, D = np.zeros(len(a), int), np.zeros(len(a))
        for s in range(0, len(a), 1500): d = a[s:s + 1500, None] - p[None]; h = np.hypot(d[..., 0], d[..., 1]); q = np.sqrt((d ** 2).sum(-1)) + .8 * np.maximum(0, stup * h - d[..., 2]) + (0 if trest is None else trest[None]); J[s:s + 1500] = q.argmin(1); D[s:s + 1500] = q.min(1)
        return J, D
    bl, bd = naj(A, P[:n], 99.0 * (P[:n, 2] < zmin))
    for _ in range(it):
        if not len(A) or n > N - 6000: break
        u, inv = np.unique(bl, return_inverse=True); S = np.zeros((len(u), 3)); np.add.at(S, inv, jed(A - P[bl])); S = jed(jed(S) + zotrv * sm[u] * (det[u] == 0)[:, None] + np.array([0, 0, tah]) + rng.normal(0, .16, (len(u), 3)))
        k = len(u); P[n:n + k] = P[u] + S * krok; par[n:n + k] = u; sm[n:n + k] = S; det[u] += 1; j, q = naj(A, P[n:n + k]); lep = q < bd; bl = np.where(lep, n + j, bl); bd = np.where(lep, q, bd); n += k
        ok = (np.sqrt(((A - P[bl]) ** 2).sum(1)) > dk) & (det[bl] < 5); A, bl, bd = A[ok], bl[ok], bd[ok]
    return P[:n].copy(), par[:n].copy()
def vyrob_l(druh, v, uroven):
    """Sieť letného druhu: V, F, materiál (0 kôra, 1 list, 3 kvet), odtieň na stenu. uroven 'blizko' alebo 'les' (z diaľky)."""
    H, R = ROZMER[druh]; rng = np.random.default_rng([sum(map(ord, druh)), v, 23]); les = uroven != 'blizko'; okr = uroven == 'okraj'; VK, FK, OK_ = np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros(0); GV, GF, GR = [], [], []
    if druh in IHL_L: k_ = IHL_M[druh]; (P, par, r, hl), (V2, F2, od) = smrek(rng, H / k_, R / k_, uroven, **IHL_L[druh]); P, r, V2 = P * k_, r * k_, V2 * k_; rmin = .004
    elif druh in ('cypris', 'zlata'): (P, par, r, hl), (V2, F2, od) = stlp(rng, druh, H, R); rmin = .004
    else:
        s = {**D_L[druh], **TVAR_L.get((druh, v), {})}; z0 = H * s['spod']; hk = H - z0; nak = rng.normal(0, .018, 2); la = rng.uniform(0, 6.28, 3); lal = s.get('lal', .15); plo = s['plo']; rmin = s['rmin']; dno = s.get('dno', 0)
        ob_ = lambda u, fi: np.maximum(0, s['obal'](u) * (1 + lal * (.6 * np.sin(2 * fi + la[0] + 2.2 * u) + .5 * np.sin(3 * fi + la[1] - 3.1 * u) + .4 * np.sin(5 * fi + la[2]))))
        ro_ = np.sort(R * rng.uniform(*s['ro'], s['trsy']))[::-1]; C, ro = [], []                                             # trsy od najväčšieho: veľké nesú tvar, menšie vyplnia medzery
        for q in ro_:
            naj_, bod_ = -1e9, None
            for _ in range(26):                                                                                               # z 26 pokusov ten, ktorý je najďalej od ostatných trsov
                while True:
                    u = rng.uniform(.02, .98); o = float(s['obal'](np.float64(u)))
                    if rng.uniform() < o * (.35 + .65 * o): break
                fi = rng.uniform(0, 6.283); qm = q * (.50 + .50 * o); rr = max(0, R * float(ob_(np.float64(u), fi)) - qm * .80) * rng.uniform(0, 1) ** .36; p = np.array([rr * math.cos(fi), rr * math.sin(fi), min(z0 + u * hk, H - qm * max(plo, .5) * .85), qm])
                d = min((math.sqrt(((p[:3] - c) ** 2 / [1, 1, max(1, plo) ** 2]).sum()) / (qm + e) for c, e in zip(C, ro)), default=9); d = min(d, 1.4) + .02 * rng.uniform()
                if d > naj_: naj_, bod_ = d, p
            C.append(bod_[:3]); ro.append(bod_[3])
        C, ro = np.array(C), np.array(ro); ton = rng.normal(0, .06, len(C)); vn = jed(C - np.array([0, 0, z0 + hk * .35])); A = []
        for c, q, e in zip(C, ro, vn): k = int(s['body'] * (q / (.27 * R)) ** 2) + 6; a = jed(rng.normal(0, 1, (k, 3)) + e * .5 + [0, 0, .4]) * rng.uniform(.25, 1, (k, 1)) ** .4 * q; a[:, 2] *= plo; A.append(c + a)
        A = np.concatenate(A); top = H * s['vodca']; zk = np.arange(-.15, top, .26 if H > 6 else .16); f = zk / H; osk = lambda z, k_: np.stack([nak[0] * z + .02 * R * np.sin(z * 9 / H + v + k_), nak[1] * z + .02 * R * np.cos(z * 8 / H + 2 * v + k_), z], 1); K_ = osk(zk, 0); K_[:, :2] -= K_[0, :2]; p0 = np.arange(-1, len(zk) - 1)
        kk = s.get('kmene', 1); fk = rng.uniform(0, 6.28)
        if kk > 1:                                                                                                            # viac kmeňov z jednej päty, hore sa rozchádzajú
            K2, p2 = [], []
            for j in range(kk): x = osk(zk * (1 - .06 * j), 3 * j); x[:, :2] -= x[0, :2]; w = .20 + .075 * np.maximum(zk, 0) ** 1.05 * (1 + .12 * j); x[:, 0] += np.cos(fk + j * 6.283 / kk) * w; x[:, 1] += np.sin(fk + j * 6.283 / kk) * w; p2.append(np.where(p0 < 0, -1, p0 + len(zk) * j)); K2.append(x)
            K_, p0 = np.concatenate(K2), np.concatenate(p2)
        P, par = kostra_l(A, K_, p0, s['krok'], s['krok'] * 1.2, rng, s['stup'], s['tah'], z0 * .92 if not s.get('hlava') else top * .84); nk = len(K_)
        for _ in range(2): Q = P.copy(); w = np.ones(len(P)); m_ = par >= 0; np.add.at(Q, par[m_], P[m_]); np.add.at(w, par[m_], 1); Q[m_] += P[par[m_]]; w[m_] += 1; Q /= w[:, None]; Q[:nk] = P[:nk]; P = Q
        r, hl, poc = hrubky(P, par, rmin * .9, s['kmen'] / kk ** .4); sm = jed(P - P[np.maximum(par, 0)] + [0, 0, 1e-9]); ko = np.flatnonzero((poc < 14) & (np.arange(len(P)) >= nk))
        if s.get('hlava'):                                                                                                    # zrezaný strom: hrubý kmeň do výšky hlavy, hore hrče, z ktorých rastú prúty
            r[:nk] = s['kmen'] * (1.04 - .20 * np.clip(P[:nk, 2] / top, 0, 1)); hl[nk - 1] = -1; ce = P[nk - 1]
            for j in range(9): a = j * .698 + rng.uniform(-.2, .2); q = s['kmen'] * rng.uniform(.42, .72) if j else s['kmen'] * .95; c = ce + (np.array([math.cos(a), math.sin(a), 0]) * s['kmen'] * .72 + [0, 0, rng.uniform(-.55, .10)] if j else np.array([0, 0, -.12])); GV.append(c + IKO * q * rng.uniform(.8, 1.2, (12, 1)) * [1, 1, .8]); GF.append(IKF + 12 * j); GR.append(np.full(20, .1))
        dv = P[ko][:, None] - C[None]; dv[..., 2] /= max(1, plo); dc = (dv ** 2).sum(-1); kt = (dc / ro ** 2).argmin(1); vz = np.sqrt(dc[np.arange(len(ko)), kt]) / ro[kt]; os_ = jed((P[ko] - C[kt]) / ro[kt][:, None] + vn[kt] * .6 + [0, 0, .15]); von = np.clip(vz, 0, 1.2)
        tony = .44 + ton[kt] + .16 * (von - .6) + .10 * os_[:, 2]; ok = (vz < 1.35) & (P[ko][:, 2] > z0 - (.02 + dno * .1) * H); ko, os_, tony, von = ko[ok], os_[ok], tony[ok], von[ok]; vaha = .12 + von ** 2.2 * (.75 + .5 * os_[:, 2].clip(-.5, 1)); vaha /= vaha.sum(); vn_ = np.clip(1.05 - von, .05, 1); vn_ /= vn_.sum()
        if druh == 'borovica_v': V2, F2, od = ihlice(rng, s, P[ko], sm[ko], os_, tony, vaha, s['n'] if not les else 3600 if okr else 1400, 1 if not les else 1.7 if okr else 2.6, 9)
        else: NL = 24000 if okr else 7000; V2, F2, od = olist(rng, s, P[ko], sm[ko], os_, tony, vaha, s['n'] if not les else NL, 1 if not les else (s['n'] / NL) ** .5 * .86, s['m'] if not les else 2, les)
        if les: jm = C[:, 2] > z0; V3, F3 = jadra(rng, (C - vn * ro[:, None] * .3)[jm], ro[jm], plo, (.36 if okr else .46) if druh != 'borovica_v' else .24); F2 = np.concatenate([F2, F3 + len(V2)]); V2 = np.concatenate([V2, V3]); od = np.concatenate([od, rng.uniform(.10, .30, len(F3))])
        elif s.get('vypln'): V3, F3, o3 = olist(rng, {**s, 'typ': 'kos', 'list': (s['list'][0], s['list'][1] * .8)}, P[ko], sm[ko], os_, tony - .17, vn_, int(s['n'] * s['vypln']), 1.9, 5); F2 = np.concatenate([F2, F3 + len(V2)]); V2 = np.concatenate([V2, V3]); od = np.concatenate([od, o3])      # vnútro trsov: väčšie tmavšie listy
        if s.get('kvet'): w = von ** 3 * np.clip(.55 + .6 * os_[:, 2], .1, 1.2) * (.35 + (np.sin(P[ko][:, 0] * 2.1 + 1) * np.sin(P[ko][:, 1] * 2.3 + 2) * np.sin(P[ko][:, 2] * 1.7) > -.15)); VK, FK, OK_ = kvety(np.random.default_rng([v, 91]), s, P[ko], os_, w / w.sum(), 1.0 if not les else .7 if okr else .35, 1.0 if not les else 1.5 if okr else 2.6)
    V1, F1, r1 = rurky(P, par, r, hl, rmin if not les else max(.012, rmin * (1.5 if okr else 2.5)), 1 if not les else .5)
    if GV: F1 = np.concatenate([F1, np.concatenate(GF) + len(V1)]); V1 = np.concatenate([V1, *GV]); r1 = np.concatenate([r1, *GR])
    q = np.array([1, 1, 0]) * R / np.quantile(np.hypot(V2[:, 0], V2[:, 1]), .975) + [0, 0, H / max(H * .8, V2[:, 2].max())]; VV = [V1 * q, V2 * q, VK * q]
    for a in VV: rr = np.hypot(a[:, 0], a[:, 1]); f = np.where(rr > R, (R + (rr - R) * .35) / np.maximum(rr, 1e-6), 1); f = np.minimum(f, 1.06 * R / np.maximum(rr, 1e-6)); a[:, :2] *= f[:, None]; a[:, 2] = np.minimum(a[:, 2], H * 1.01)      # koruna ani kvety neprečnievajú cez zadaný polomer
    V1, V2, VK = VV; V = np.concatenate([V1, V2, VK]); F = np.concatenate([F1, F2 + len(V1), FK + len(V1) + len(V2)]); M = np.concatenate([np.zeros(len(F1), int), np.where(od >= 0, 1, 0), np.full(len(FK), 3)]); O_ = np.concatenate([np.clip(r1 / .1, 0, 1), np.where(od >= 0, od, .1), OK_])
    return V.astype(np.float32), F.astype(np.int32), M.astype(np.int32), O_.astype(np.float32)

# ---------------------------------------------------------------- materiály
# tmavý, stredný, svetlý odtieň líca; rub; presvit; lesk
LIST_F = {'lipa': ('#31481a', '#50702c', '#84a045', '#8a9d68', .42, .48), 'javor': ('#2b411c', '#456029', '#6f8b3d', '#7a9062', .38, .48), 'buk': ('#2a4119', '#466226', '#74903a', '#6f8a48', .40, .5), 'jelsa': ('#223818', '#375126', '#587437', '#5f7a47', .32, .55),
 'breza': ('#3a4f24', '#5a7236', '#879b55', '#8a9a68', .38, .5), 'vrba': ('#3e532f', '#617949', '#8b9e6c', '#9dab8a', .30, .52), 'borovica': ('#2b3d20', '#4b6239', '#8a985a', '#66793f', .22, .6), 'smrek': ('#1f2f18', '#3c5529', '#87994c', '#506632', .20, .6), 'mlady': ('#364e22', '#557135', '#829852', '#7f9364', .38, .45)}
JAS = {'breza': 1.15, 'vrba': 1.10, 'borovica': 1.25, 'smrek': 1.40, 'mlady': 1.15}                    # koruny oproti trávniku nesmú vyjsť čierne
# letné druhy a letná paleta pôvodných druhov (paleta='leto'): sýte, presvetlené listy
LIST_F.update({'platan': ('#3b641c', '#659a33', '#9fcb58', '#8db45c', .42, .45), 'lipa_v': ('#365a1f', '#5a8936', '#92bd59', '#98b174', .42, .48), 'javor_v': ('#2c501d', '#4a7b33', '#7bab50', '#84a068', .40, .48), 'agat': ('#40642a', '#6b9843', '#a3c868', '#a2b97e', .46, .5), 'maly': ('#355f1c', '#589233', '#8fc252', '#88ae5c', .41, .46),
               'stromcek': ('#3e6720', '#679d38', '#a0cd5c', '#92b562', .42, .46), 'topol': ('#2f5120', '#4d783a', '#80a95b', '#8ea481', .36, .42), 'borovica_v': ('#374d21', '#607f3f', '#a0b863', '#809853', .26, .55), 'smrek_m': ('#2c4728', '#4d733f', '#94b567', '#638556', .26, .58), 'ihlic': ('#3e5f4e', '#6b9079', '#adc9ae', '#86a592', .24, .6),
               'cypris': ('#4e6f5b', '#7fa288', '#bfd6bd', '#93b09b', .24, .6), 'zlata': ('#7f8420', '#bdbb36', '#ece66c', '#d0cc5a', .36, .55), 'oliva': ('#4a6324', '#77943c', '#abc45e', '#a4b87a', .46, .48), 'cerveny': ('#38161f', '#5f2a35', '#94505a', '#7f4b54', .30, .42), 'hlava': ('#3e6622', '#669a3a', '#9fca60', '#a0ba79', .44, .46)})
LETO = {'lipa': LIST_F['lipa_v'], 'javor': LIST_F['javor_v'], 'buk': ('#2f5420', '#4f7f34', '#84b152', '#85a561', .41, .48), 'jelsa': ('#305423', '#4e7d39', '#82ad58', '#77985d', .39, .5), 'breza': ('#476a2e', '#70994c', '#a5c670', '#9fb380', .44, .48), 'smrek': ('#284021', '#486e36', '#98b25c', '#5e7d4a', .26, .58), 'borovica': LIST_F['borovica_v'], 'mlady': LIST_F['stromcek'], 'vrba': LIST_F['vrba']}
KORA_L = {'topol': '#7d7262', 'lipa_v': '#6b6459', 'javor_v': '#6f685d', 'agat': '#6e6353', 'platan': '#a0977f', 'maly': '#7d7465', 'stromcek': '#8a8070', 'smrek_m': '#6a5546', 'ihlic': '#6a5546', 'cypris': '#75604c', 'zlata': '#75604c', 'oliva': '#8a8272', 'cerveny': '#5a4a44', 'hlava': '#7c7263'}
KVET_F = {'krem': ('#d9c986', '#fbf1c0'), 'biela': ('#f1ead9', '#fffdf6'), 'ruzova': ('#e58aa8', '#fbd3de'), 'koral': ('#c9553a', '#f29a72')}
def KVET(K, farba):
    key = ('kvet', farba)
    if key in K.MATC: return K.MATC[key]
    a_, b_ = KVET_F[farba]; m, nt, b = K.novy('kvet ' + farba); N, L = nt.nodes, nt.links; at = N.new('ShaderNodeAttribute'); at.attribute_name = 'odtien'; col = K.mix(nt, 'MIX', K.rozsah(nt, at.outputs['Fac'], .15, .75, 0, 1), K.lin(a_), K.lin(b_)); L.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .6; b.inputs['Specular IOR Level'].default_value = .2
    tl = N.new('ShaderNodeBsdfTranslucent'); L.new(col, tl.inputs[0]); ms = N.new('ShaderNodeMixShader'); ms.inputs[0].default_value = .38; L.new(b.outputs[0], ms.inputs[1]); L.new(tl.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], next(n for n in N if n.type == 'OUTPUT_MATERIAL').inputs['Surface']); K.MATC[key] = m; return m
def LIST(K, druh, paleta=None):
    key = ('list', druh, paleta) if paleta else ('list', druh)
    if key in K.MATC: return K.MATC[key]
    tm, st, sv, rub, pre, lesk = LETO.get(druh, LIST_F[druh]) if paleta else LIST_F[druh]; j = JAS.get(druh, 1.30) if not paleta else 1.14; m, nt, b = K.novy('list ' + druh + (' ' + paleta if paleta else '')); N, L = nt.nodes, nt.links; a = N.new('ShaderNodeAttribute'); a.attribute_name = 'odtien'; oi = N.new('ShaderNodeObjectInfo')
    rp = N.new('ShaderNodeValToRGB'); e = rp.color_ramp.elements; e[0].position = .12; e[0].color = (*[q * j * .9 for q in K.lin(tm)], 1); e[1].position = .85; e[1].color = (*[min(.8, q * j) for q in K.lin(sv)], 1); x = e.new(.45); x.color = (*[q * j for q in K.lin(st)], 1); L.new(a.outputs['Fac'], rp.inputs[0]); col = rp.outputs[0]
    if paleta:                                                               # odtieň stromu z jeho polohy, nie z poradia: strom má tú istú farbu vo všetkých smeroch pohľadu, aj keď sa iné koruny pred kamerou skryjú
        wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'; L.new(oi.outputs['Location'], wn.inputs['Vector']); nahoda = wn.outputs['Value']
    else: nahoda = oi.outputs['Random']
    hs = N.new('ShaderNodeHueSaturation'); h0, h1 = ((.470, .506) if not paleta else (.494, .506) if druh in ('zlata', 'cerveny', 'cypris', 'ihlic', 'oliva') else (.486, .522)); L.new(K.rozsah(nt, nahoda, 0, 1, h0, h1), hs.inputs['Hue']); r2 = K.mat_op(nt, 'FRACT', K.mat_op(nt, 'MULTIPLY', nahoda, 7.31)); L.new(K.rozsah(nt, r2, 0, 1, .82 if not paleta else .80, 1.20 if not paleta else 1.16), hs.inputs['Value']); L.new(K.rozsah(nt, r2, 0, 1, 1.05, .9), hs.inputs['Saturation']); L.new(col, hs.inputs['Color']); col = hs.outputs[0]
    ge = N.new('ShaderNodeNewGeometry'); lic = K.mix(nt, 'MIX', K.mat_op(nt, 'MULTIPLY', ge.outputs['Backfacing'], .55), col, K.lin(rub)); L.new(lic, b.inputs['Base Color']); b.inputs['Roughness'].default_value = lesk; b.inputs['Specular IOR Level'].default_value = .30 if druh not in ('smrek', 'borovica', 'borovica_v', 'smrek_m', 'ihlic', 'cypris', 'zlata') else .16
    tl = N.new('ShaderNodeBsdfTranslucent'); L.new(K.mix(nt, 'MULTIPLY', 1.0, col, (1.46, 1.45, .66) if not paleta else (1.26, 1.38, .72)), tl.inputs[0]); ms = N.new('ShaderNodeMixShader'); ms.inputs[0].default_value = pre; L.new(b.outputs[0], ms.inputs[1]); L.new(tl.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], next(n for n in N if n.type == 'OUTPUT_MATERIAL').inputs['Surface']); K.MATC[key] = m; return m
def KORA(K, druh):
    druh = 'borovica' if druh == 'borovica_v' else druh
    key = ('kora', druh)
    if key in K.MATC: return K.MATC[key]
    if druh in KORA_L: m = K.pbr('kora ' + druh, 'kora', 1.1 if ROZMER[druh][0] > 6.5 else .7, color=KORA_L[druh], keep=.1, box=True, vary=.2, spec=.2)
    elif druh in ('lipa', 'javor', 'jelsa', 'vrba', 'mlady', 'smrek'): m = K.pbr('kora ' + druh, 'kora', 1.1, color={'lipa': '#6b6459', 'javor': '#6f685d', 'jelsa': '#4f4940', 'vrba': '#776b5a', 'mlady': '#7a7264', 'smrek': '#6a5546'}[druh], keep=.1, box=True, vary=.2, spec=.2)
    else:
        m, nt, b = K.novy('kora ' + druh); N, L = nt.nodes, nt.links; tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0]); z = sp.outputs[2]
        def sm(k, sc, det=3): mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = k; L.new(tc.outputs['Object'], mp.inputs['Vector']); return K.sum_(nt, mp.outputs[0], sc, det)
        if druh == 'breza':
            pas = sm((1, 1, 9), 3.2); flak = sm((1, 1, 2.2), 2.1); col = K.mix(nt, 'MIX', K.rozsah(nt, pas, .57, .63, 0, .85, True), K.lin('#dcd8cd'), K.lin('#2b2723')); col = K.mix(nt, 'MIX', K.rozsah(nt, flak, .60, .66, 0, .95, True), col, K.lin('#1f1b18')); tk = N.new('ShaderNodeAttribute'); tk.attribute_name = 'odtien'; col = K.mix(nt, 'MIX', K.rozsah(nt, tk.outputs['Fac'], .18, .42, 1, 0), col, K.lin('#4a3a33')); dole = K.mat_op(nt, 'MULTIPLY', K.rozsah(nt, z, .2, 1.9, 1, 0), K.rozsah(nt, flak, .35, .6, .3, 1)); col = K.mix(nt, 'MIX', dole, col, K.lin('#3b342d')); r = .7; h = pas
        elif druh == 'buk':
            q = sm((1, 1, .5), 1.6, 5); h = sm((1, 1, 6), 4); col = K.mix(nt, 'MIX', K.rozsah(nt, q, .35, .68, 0, 1), K.lin('#5c5b53'), K.lin('#88867a')); r = .8; tk = N.new('ShaderNodeAttribute'); tk.attribute_name = 'odtien'; col = K.mix(nt, 'MIX', K.rozsah(nt, tk.outputs['Fac'], .15, .5, .85, 0), col, K.lin('#46403a'))
        else:
            h = sm((1, 1, .28), 7, 5); hr = K.rozsah(nt, h, .40, .58, 0, 1, True); a = K.mix(nt, 'MIX', hr, K.lin('#38302a'), K.lin('#786b5a')); c = K.mix(nt, 'MIX', hr, K.lin('#6e4a36'), K.lin('#a37a58')); col = K.mix(nt, 'MIX', K.rozsah(nt, K.mat_op(nt, 'ADD', z, K.mat_op(nt, 'MULTIPLY', h, 3)), 7.0, 11.5, 0, 1, True), a, c); r = .85
        L.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = r; b.inputs['Specular IOR Level'].default_value = .2; bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .02; L.new(h, bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    K.MATC[key] = m; return m

# ---------------------------------------------------------------- blender
def polia(druh, v, uroven):
    """Výsledok generátora sa ukladá (kľúč = tie časti súboru, od ktorých závisí tvar), aby ďalší beh strom nepočítal znova."""
    nov = druh in D_L or druh in IHL_L or druh in ('cypris', 'zlata'); c_ = open(os.path.abspath(__file__), encoding='utf-8').read(); i_ = c_.index('# ' + '=' * 64 + ' letné druhy'); c_ = c_[:c_.index('# ' + '-' * 64 + ' materiály')] if nov else c_[:i_]; kl = hashlib.md5(c_.encode('utf-8')).hexdigest()[:10]; f = os.path.join(SKLAD, '%s-%d-%s-%s.npz' % (druh, v, uroven, kl))
    try: q = np.load(f); return q['V'], q['F'], q['M'], q['O']
    except Exception: pass
    V, F, M, O_ = (vyrob_l if nov else vyrob)(druh, v, uroven); os.makedirs(SKLAD, exist_ok=True); t = f + '.%d.npz' % os.getpid()
    for s in os.listdir(SKLAD):
        if s.startswith('%s-%d-%s-' % (druh, v, uroven)):
            try: os.remove(os.path.join(SKLAD, s))
            except OSError: pass
    np.savez(t, V=V, F=F, M=M, O=O_); os.replace(t, f); return V, F, M, O_
def prototyp(K, druh, v=0, uroven='blizko'):
    """Sieť stromu (raz na druh, variant a úroveň). uroven: 'blizko' | 'koruna' (bez kmeňa a hlavných konárov) | 'les' | 'okraj' (les do 215 m od stredu kempu, do 50 tis.) | 'detail' (listnáče do 15 m od kamery: oblé listy, vetvičky)."""
    v = int(v) % VARIANTY[druh]; meno = 'strom %s v%d %s' % (druh, v, uroven); me = bpy.data.meshes.get(meno)
    if me: return me
    V, F, M, O_ = polia(druh, v, uroven); me = bpy.data.meshes.new(meno); n = len(F); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(n * 3); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
    for m in (KORA(K, druh), LIST(K, druh)) + ((K.DREVO('#a98f6c'),) if druh == 'mlady' else ()): me.materials.append(m)
    me.polygons.foreach_set('material_index', M); me.polygons.foreach_set('use_smooth', M == 0); me.attributes.new('odtien', 'FLOAT', 'FACE').data.foreach_set('value', O_); me.update(calc_edges=True); return me
def casti(K, druh, v=0, uroven='blizko', paleta='leto'):
    """Strom rozdelený na (kmeň, koruna, kvety | None); siete sa zdieľajú, takže strom v kvete aj strom skrytý pred kamerou (bez kmeňa) nestoja ďalšiu pamäť. Farba kvetov ide na objekt (KVET)."""
    v = int(v) % VARIANTY[druh]; meno = 'strom %s v%d %s%s' % (druh, v, uroven, ' ' + paleta if paleta else ''); C_ = [bpy.data.meshes.get(meno + q) for q in (' kmen', ' koruna', ' kvet')]
    if C_[1]: return tuple(C_)
    V, F, M, O_ = polia(druh, v, uroven); hr = ((M == 2) | (M == 0) & ((O_ >= .3) | (V[F][:, :, 2].max(1) < .7))) & (uroven == 'blizko'); mat = (KORA(K, druh), LIST(K, druh, paleta), K.DREVO('#a98f6c') if (M == 2).any() else None, KVET(K, 'biela') if (M == 3).any() else None)
    def siet(nm, w):
        if not w.any(): return None
        f = F[w]; u, inv = np.unique(f, return_inverse=True); n = len(f); me = bpy.data.meshes.new(nm); me.vertices.add(len(u)); me.vertices.foreach_set('co', V[u].ravel()); me.loops.add(n * 3); me.loops.foreach_set('vertex_index', inv.ravel().astype(np.int32)); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
        mu, mi = np.unique(M[w], return_inverse=True); [me.materials.append(mat[q]) for q in mu]; me.polygons.foreach_set('material_index', mi.ravel().astype(np.int32)); me.polygons.foreach_set('use_smooth', M[w] == 0); me.attributes.new('odtien', 'FLOAT', 'FACE').data.foreach_set('value', O_[w]); me.update(calc_edges=True); return me
    return siet(meno + ' kmen', hr), siet(meno + ' koruna', ~hr & (M != 3)), siet(meno + ' kvet', M == 3)
def postav(K, R, O, oko=None):
    """oko = (x, y) kamery pri fotkách z výšky očí: listnáče do 15 m dostanú podrobnú úroveň."""
    c = K.kol('stromy')
    for i, s in enumerate(O['stromy']):
        d = s['d']; H, R0 = ROZMER[d]; k = s['r'] / R0; bl = oko is not None and d not in ('smrek', 'borovica') and math.hypot(s['x'] - oko[0], s['y'] - oko[1]) < 15; g = np.random.default_rng([int(abs(s['x']) * 10), int(abs(s['y']) * 10), 5]); e = g.uniform(.94, 1.06); zr = -1 if g.uniform() < .5 else 1
        o = K.kopia(prototyp(K, d, s.get('v', 0), 'detail' if bl else 'blizko'), 'strom %s %d' % (d, i), c, s['x'], s['y'], s.get('z', 0), s.get('ot', 0), (zr * k * e, k / e, s['h'] / H)); na = .010 if d in ('smrek', 'mlady') else .022; o.rotation_euler[0], o.rotation_euler[1] = g.normal(0, na), g.normal(0, na)      # zrkadlenie, sploštenie a náklon: z jedného variantu nevidno opakovanie
        o['druh'] = d; o['v'] = int(s.get('v', 0)) % VARIANTY[d]; o['h'] = s['h']; o['r'] = s['r']
# lesná zmes: (druh, variant, podiel ihličnatý kút, podiel listnatý kút, mierka výšky, mierka šírky)
ZMES = [('smrek', 0, .26, .05, 1.45, 1.35), ('smrek', 1, .24, .05, 1.55, 1.35), ('smrek', 2, .20, .03, 1.35, 1.40), ('borovica', 0, .10, .07, 1.20, 1.25), ('borovica', 1, .08, .06, 1.15, 1.25), ('buk', 0, .04, .24, 1.45, 1.30), ('buk', 1, .03, .20, 1.35, 1.35), ('javor', 0, .02, .12, 1.35, 1.25), ('lipa', 1, .01, .08, 1.45, 1.30), ('breza', 0, .02, .10, 1.35, 1.25)]
def _haj(P):
    fz = np.random.default_rng(77).uniform(0, 6.28, (5, 1)); sm_ = np.random.default_rng(78).normal(0, 1 / 34, (5, 2)); return np.sin(np.asarray(P, float)[:, :2] @ sm_.T + fz.T).sum(1) / 2.2
def lesny(x, y, rnd):
    """(druh, výška, polomer) jedného lesného stromu: tá istá zmes a vzrast ako les(), aby osadený lem nadviazal na hromadný les bez švu."""
    f = min(1, max(0, .5 + (float(_haj([[x, y]])[0]) + rnd.gauss(0, .35)) * .55)); q = rnd.choices(ZMES, [f * w[2] + (1 - f) * w[3] for w in ZMES])[0]; H, R = ROZMER[q[0]]; k = min(1.25, max(.68, rnd.gauss(.96, .13))); return q[0], H * q[4] * k, R * q[5] * k * rnd.uniform(.9, 1.1)
def okraj_lesa(P, S, rng, dosah=11.0, kruh=415):
    """Krajné stromy hromadného lesa (susedia len z jednej strany) a nálet pred ne, aby les neskončil stenou. S = osadené lesné stromy (kde les pokračuje nimi, okraj nie je).
       Vráti (index krajných, násobok ich výšky, body náletu (n, 2), poradie v ZMES, (polomer, výška) v metroch)."""
    A = np.concatenate([P[:, :2], np.asarray(S, float).reshape(-1, 2)]); w = np.flatnonzero(np.hypot(*A.T) < kruh + 30); A = A[w]; bu = np.floor(A / dosah).astype(int); po = {}
    for i, b in enumerate(map(tuple, bu)): po.setdefault(b, []).append(i)
    v = np.zeros((len(A), 2))
    for (a, b), I in po.items():
        J = np.array([j for da in (-1, 0, 1) for db in (-1, 0, 1) for j in po.get((a + da, b + db), ())]); D = A[J][None] - A[I][:, None]; m = (D ** 2).sum(2) < dosah ** 2; v[I] = (D * m[..., None]).sum(1) / np.maximum(m.sum(1), 1)[:, None] / dosah
    d = np.hypot(*v.T); e = np.flatnonzero((d > .21) & (w < len(P)) & (np.hypot(*A.T) < kruh)); von = -v[e] / d[e][:, None]; k = rng.integers(3, 6, len(e)); i = np.repeat(np.arange(len(e)), k); n = len(i); vl = np.sin(A[e][:, 0] * .16 + 1) * np.sin(A[e][:, 1] * .13 + 2) + .6 * np.sin((A[e] * [.05, .06]).sum(1)); s = rng.uniform(1.8, 7.6, n) * np.clip(.85 + .5 * vl[i], .45, 1.5); t = rng.uniform(-3.4, 3.4, n)
    B = A[e][i] + von[i] * s[:, None] + np.stack([-von[i, 1], von[i, 0]], 1) * t[:, None]; dr = rng.choice([5, 6, 9, 0, 1, 7], n, p=(.28, .2, .2, .13, .09, .10)); h = rng.uniform(1.9, 6.6, n) * np.clip(1.15 - .085 * s, .35, 1); ih = np.array([ZMES[j][0] in ('smrek', 'borovica') for j in dr]); r = h * np.where(ih, .27, np.where(dr == 9, .26, .43)) * rng.uniform(.85, 1.2, n)
    return w[e], rng.uniform(.52, .85, len(e)), B, dr, np.stack([r, h], 1)
def les(K, P, kolekcia, seed=0, meno='les', ihlicnany=.5):
    """Lesné stromy ako inštancie jedného objektu. P = (n, 3) päty; druhy sa miešajú v hájoch asi 60 m; ihlicnany 0..1 posúva zmes. Rozostup bodov 4 až 6 m dá zapojený les."""
    P = np.asarray(P, np.float64).reshape(-1, 3); n = len(P); rng = np.random.default_rng(1000 + seed); haj = _haj(P)
    f = np.clip(.5 + (haj + rng.normal(0, .35, n)) * .55 + (ihlicnany - .5) * 1.6, 0, 1)[:, None]; w = f * np.array([z[2] for z in ZMES]) + (1 - f) * np.array([z[3] for z in ZMES]); w = np.cumsum(w / w.sum(1, keepdims=True), 1); idx = np.minimum((rng.uniform(0, 1, (n, 1)) > w).sum(1), len(ZMES) - 1)
    vy = np.clip(rng.normal(1, .13, n), .62, 1.32); si = vy * rng.uniform(.88, 1.12, n); m3 = np.stack([si * np.array([z[5] for z in ZMES])[idx], si * np.array([z[5] for z in ZMES])[idx], vy * np.array([z[4] for z in ZMES])[idx]], 1)
    rot = np.stack([rng.normal(0, .025, n), rng.normal(0, .025, n), rng.uniform(0, 6.283, n)], 1)
    try:                                                                                       # okraj: krajné stromy nižšie, pred nimi nálet
        import masky, plan
        S = [(t['x'], t['y']) for t in K.osadenie().get('stromy', []) if plan.les(t['x'], t['y'])]; e, ve, B, db, rh = okraj_lesa(P, S, np.random.default_rng(2000 + seed)); m3[e, 2] *= ve; q = np.load(os.path.join(masky.CIEL, 'vysky.npz')); ce = masky.bilin(q['CE'], (B[:, 0] - masky.FX0) / masky.G4, (masky.FY1 - B[:, 1]) / masky.G4)
        ok = (ce > 3.2) & (plan.od_ciest(B[:, 0], B[:, 1]) > 3) & np.isin(plan.povrch(B[:, 0], B[:, 1]), (plan.TRAVNIK, plan.LES)) & ~plan.voda(B[:, 0], B[:, 1]) & (plan.od_brehu(B[:, 0], B[:, 1]) > 1.2); B, db, rh = B[ok], db[ok], rh[ok]; k = len(B); D = [ROZMER[ZMES[j][0]] for j in db]
        P = np.concatenate([P, np.column_stack([B, masky.vyska(B[:, 0], B[:, 1])])]); idx = np.concatenate([idx, db]); a = rh / np.array([(q_[1], q_[0]) for q_ in D]); m3 = np.concatenate([m3, np.stack([a[:, 0], a[:, 0], a[:, 1]], 1)]); r2 = np.random.default_rng(3000 + seed); rot = np.concatenate([rot, np.stack([r2.normal(0, .04, k), r2.normal(0, .04, k), r2.uniform(0, 6.283, k)], 1)]); print('[foto] okraj lesa: %d krajných stromov, nálet %d' % (len(e), k), flush=True)
    except Exception as x: print('[foto] okraj lesa vynechaný: %s' % x, flush=True)
    zdroj = K.kol('stromy zdroj', True); Z = []
    bl = np.hypot(P[:, 0] + 10, P[:, 1]) < 215; idx = idx + len(ZMES) * bl                       # okraj lesa vidno zo záberov blokov na 40 až 90 m
    for d, v, ur in [(z[0], z[1], u) for u in (('les', 'okraj') if bl.any() else ('les',)) for z in ZMES]:
        me = prototyp(K, d, v, ur); o = bpy.data.objects.get('zdroj ' + me.name)
        if o is None: o = bpy.data.objects.new('zdroj ' + me.name, me); zdroj.objects.link(o)
        Z.append(o)
    return K.body(meno, Z, P, kolekcia, rot=rot, idx=idx, mierka3=m3)
