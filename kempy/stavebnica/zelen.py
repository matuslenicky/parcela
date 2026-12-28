# Camping Lekno: zeleň mimo stromov. Živé ploty, kríky, trstina, lekná, kamene, záhony, podrast lesa a tráva zo stebiel.
# postav(K, R, O) = celý kemp; travnik(K, stred, polomer, hustota) = tráva v okolí jedného záberu (volá dávka, do postav nepatrí).
# Listy sú skutočné plôšky (2 trojuholníky zlomené po žilke), žiadny obrázok s priehľadnosťou. Vrchol nesie 'ton' (odtieň) a 'vys' (0 päta, 1 špička).
import bpy, math, sys, os
import numpy as np
import kniznica as K
TAU = 2 * math.pi

# ---------------------------------------------------------------- siete z polí
class Siet:
    def __init__(s): s.mats, s.V, s.F, s.M, s.A, s.B, s.n = [], [], [], [], [], [], 0
    def pridaj(s, V, F, m, ton=.5, vys=1.0):
        """V (n, k, 3) = n rovnakých kúskov po k vrcholov, F = trojuholníky jedného kúska; ton (n) alebo (n, k), vys (k) alebo (n, k)."""
        V = np.asarray(V, np.float64); V = V[None] if V.ndim == 2 else V; n, k = V.shape[:2]; F = np.asarray(F, np.int64)
        if m not in s.mats: s.mats.append(m)
        ton = np.asarray(ton, float); ton = ton[:, None] if ton.ndim == 1 else ton
        s.V.append(V.reshape(-1, 3)); s.F.append((F[None] + (np.arange(n) * k)[:, None, None] + s.n).reshape(-1, 3)); s.M.append(np.full(n * len(F), s.mats.index(m)))
        s.A.append(np.broadcast_to(ton, (n, k)).ravel()); s.B.append(np.broadcast_to(np.asarray(vys, float), (n, k)).ravel()); s.n += n * k
    def mesh(s, meno, hladko=False):
        V, F, M, A, B = (np.concatenate(q) for q in (s.V, s.F, s.M, s.A, s.B)); me = bpy.data.meshes.new(meno); t = len(F)
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(3 * t); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel())
        me.polygons.add(t); me.polygons.foreach_set('loop_start', np.arange(0, 3 * t, 3, dtype=np.int32))
        for m in s.mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', M.astype(np.int32)); me.polygons.foreach_set('use_smooth', np.full(t, hladko, bool))
        for nm, q in (('ton', A), ('vys', B)): me.attributes.new(nm, 'FLOAT', 'POINT').data.foreach_set('value', q.astype(np.float32))
        me.update(calc_edges=True); return me

def jedn(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def nah(rg, n): return jedn(rg.normal(size=(n, 3)))
def listy(s, P, N, L, W, m, ton, rg, os_=None, zlom=.22, ohyb=.18, bok=.45, vys=1.0, obly=False):
    """List = kosoštvorec zlomený po žilke, obly = vajcovitý zo 4 trojuholníkov. P päta, N smer líca, os_ = kam list smeruje (inak náhodne v rovine listu)."""
    n = len(P); N = jedn(N); a = nah(rg, n) if os_ is None else os_; a = jedn(a - N * (a * N).sum(1, keepdims=True)); b = np.cross(N, a)
    L = np.broadcast_to(L, n)[:, None]; W = np.broadcast_to(W, n)[:, None] / 2; st = P + a * L * bok
    if obly:
        q = lambda t, w, z: P + a * L * t + b * W * w + N * (W * zlom * 2 * abs(w) - L * ohyb * z); s.pridaj(np.stack([P, q(.24, .86, 0), q(.64, .88, .35), q(1, 0, 1), q(.64, -.88, .35), q(.24, -.86, 0)], 1), [(0, 2, 1), (0, 3, 2), (0, 4, 3), (0, 5, 4)], m, ton, vys); return
    s.pridaj(np.stack([P, st + b * W + N * W * zlom * 2, P + a * L - N * L * ohyb, st - b * W + N * W * zlom * 2], 1), [(0, 2, 1), (0, 3, 2)], m, ton, vys)
def steblo(s, P, smer, H, dosah, W, m, ton, rg, seg=2, padni=0.0, spicka=.7):
    """Steblo alebo dlhý list: pás, čo stúpa do výšky H, vyklonený o dosah v smere (uhol) a na konci klesne o padni * H."""
    n = len(P); H, dosah, W = (np.broadcast_to(q, n) for q in (H, dosah, W)); d = np.stack([np.cos(smer), np.sin(smer), 0 * smer], 1); tw = smer + math.pi / 2 + rg.uniform(-.7, .7, n); b = np.stack([np.cos(tw), np.sin(tw), 0 * tw], 1); V = []; vy = []
    for i in range(seg + 1):
        t = i / seg; q = P + d * (dosah * t ** 1.7)[:, None]; q[:, 2] += H * (t - padni * t ** 3)
        if i == seg: V.append(q); vy.append(1.)
        else: w = (W / 2 * (1 - t ** 2 * spicka) * (.75 if i == 0 else 1))[:, None]; V += [q - b * w, q + b * w]; vy += [t, t]
    F = [f for i in range(seg - 1) for f in ((2 * i, 2 * i + 1, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 2))] + [(2 * seg - 2, 2 * seg - 1, 2 * seg)]
    s.pridaj(np.stack(V, 1), F, m, ton, vy)
def prut(s, A, B, r, m, ton=.5):                 # trojhranné prúty a stonky
    A, B = np.asarray(A, float), np.asarray(B, float); d = jedn(B - A); a = jedn(np.cross(d, np.where(np.abs(d[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]]))); b = np.cross(d, a); r = np.broadcast_to(r, len(A))[:, None]
    k = [a * math.cos(q) + b * math.sin(q) for q in (0, TAU / 3, 2 * TAU / 3)]; s.pridaj(np.stack([A + x * r for x in k] + [B + x * r * .7 for x in k], 1), [f for i in range(3) for f in ((i, (i + 1) % 3, 3 + (i + 1) % 3), (i, 3 + (i + 1) % 3, 3 + i))], m, ton, (0, 0, 0, 1, 1, 1))
def gula(s, C, r, m, sub=1, ton=.5, sploste=(1, 1, 1)): v, l, _ = K.tpl('ball', sub); C = np.asarray(C, float).reshape(-1, 3); r = np.broadcast_to(r, len(C)); s.pridaj(C[:, None] + v[None] * np.array(sploste) * r[:, None, None], l.reshape(-1, 3), m, ton)
def vlnenie(rg, n=5, f=(1.5, 7.0)):              # hladký náhodný priebeh bez textúr: súčet sínusov
    k = nah(rg, n) * rg.uniform(*f, n)[:, None]; p = rg.uniform(0, TAU, n); return lambda P: np.sin(P @ k.T * 1.0 + p).sum(1) / n ** .5
def hodnotovy(x, y, bunka, seed):                # plošný šum 0..1 na rozhodovanie, kde čo rastie
    t = np.random.default_rng(seed).random((64, 64)); u, v = np.asarray(x) / bunka, np.asarray(y) / bunka; i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = u - i, v - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    g = lambda p, q: t[p % 64, q % 64]; return (g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b) + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b

# ---------------------------------------------------------------- materiály
def listovy(meno, tmava, stred, svetla, presvit=.3, rough=.5, spec=.35, kolis=.16, pata=.6, sum_m=.22):
    """List: odtieň z atribútu ton, pri päte tmavší, medzi kusmi a po ploche jemne iný; presvitá doteplenou zelenou."""
    if meno in K.MATC: return K.MATC[meno]
    m, nt, b = K.novy(meno); N, L = nt.nodes, nt.links
    def at(n): a = N.new('ShaderNodeAttribute'); a.attribute_name = n; return a.outputs['Fac']
    t = at('ton'); c = K.mix(nt, 'MIX', K.rozsah(nt, t, 0, .5, 0, 1), K.lin(tmava), K.lin(stred)); c = K.mix(nt, 'MIX', K.rozsah(nt, t, .5, 1, 0, 1), c, K.lin(svetla))
    c = K.mix(nt, 'MULTIPLY', 1.0, c, K.rozsah(nt, at('vys'), 0, 1, pata, 1.06)); r = N.new('ShaderNodeObjectInfo').outputs['Random']; c = K.mix(nt, 'MULTIPLY', 1.0, c, K.rozsah(nt, r, 0, 1, 1 - kolis, 1 + kolis * .8))
    if sum_m:                                     # dve mierky škvŕn vo svete: krík ani plot nie sú po celej dĺžke rovnako zelené
        po = N.new('ShaderNodeNewGeometry').outputs['Position']; c = K.mix(nt, 'MULTIPLY', 1.0, c, K.rozsah(nt, K.sum_(nt, po, sum_m, 2), .32, .68, .84, 1.12)); c = K.mix(nt, 'MULTIPLY', 1.0, c, K.mix(nt, 'MIX', K.rozsah(nt, K.sum_(nt, po, sum_m * 6, 3, .6), .33, .67, 0, 1), (.8, .86, .82), (1.2, 1.11, .96)))
    L.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec
    if presvit:
        tl = N.new('ShaderNodeBsdfTranslucent'); L.new(K.mix(nt, 'MULTIPLY', 1.0, c, (1.25, 1.3, .55)), tl.inputs[0]); ms = N.new('ShaderNodeMixShader'); ms.inputs[0].default_value = presvit
        L.new(b.outputs[0], ms.inputs[1]); L.new(tl.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], next(n for n in N if n.type == 'OUTPUT_MATERIAL').inputs['Surface'])
    K.MATC[meno] = m; return m
def kvet(meno, a, b, c): return listovy('kvet ' + meno, a, b, c, .35, .6, .2, .07, .85, 0)
M_ = {'hrab': ('#3c4f26', '#5b7236', '#879b50'), 'nizky': ('#445929', '#667e3d', '#92a55a'), 'zel0': ('#36501f', '#52702e', '#7c9a48'), 'zel1': ('#24401f', '#37562a', '#5c7c40'), 'zel2': ('#5b7430', '#829a42', '#b0c062'), 'zel3': ('#3a1c22', '#552a2c', '#7c463c')}
def LIST(k): return listovy('list ' + k, *M_[k], presvit=.3 if k != 'zel1' else .15, rough=.55 if k != 'zel1' else .33, spec=.24)
def SUCHE(): return listovy('list suchy', '#5a3f22', '#86643a', '#a88a58', .2, .7, .15, .1, .9, 0)
def JADRO(): return K.plain('vnutro krika', '#1b2110', .95, 0, .05)
def KORA(): return K.plain('konarik', '#5a4a38', .9, 0, .1)
def zem_farba(nt):
    """Farba trávnika pod steblom priamo z teren.py (tie isté masky, čítané v polohe stebla vo svete), aby prechod do holej zeme nebol vidno."""
    import teren
    return teren.trava_farba(K, nt, nt.nodes.new('ShaderNodeNewGeometry').outputs['Position'])[0]
JAS = {'travnik': (2.17, 2.13, 2.46), 'luka': (2.45, 2.49, 3.0)}      # steblá si samy tienia, preto svetlejšie než zem: 24. 12. namerané, že záber s trávou má 0,98 jasu holej zeme; po zmene farieb v teréne zmerať znova
def STEBLA(typ='travnik'):
    k = 'steblo ' + typ
    if k in K.MATC: return K.MATC[k]
    m, nt, b = K.novy(k); N, L = nt.nodes, nt.links
    def at(n): a = N.new('ShaderNodeAttribute'); a.attribute_name = n; return a.outputs['Fac']
    j = JAS[typ]; t = at('ton'); c = zem_farba(nt); f = K.mix(nt, 'MIX', t, [a * b for a, b in zip(j, (.72, .8, .7))], [a * b for a, b in zip(j, (1.32, 1.22, 1.3))]); c = K.mix(nt, 'MULTIPLY', 1.0, c, f); c = K.mix(nt, 'MIX', K.rozsah(nt, t, .86, 1, 0, .75), c, K.lin('#b9ad74')); c = K.mix(nt, 'MULTIPLY', 1.0, c, K.rozsah(nt, at('vys'), 0, 1, .72, 1.12))
    L.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .55; b.inputs['Specular IOR Level'].default_value = .2; tl = N.new('ShaderNodeBsdfTranslucent'); L.new(K.mix(nt, 'MULTIPLY', 1.0, c, (1.12, 1.15, .8)), tl.inputs[0]); ms = N.new('ShaderNodeMixShader'); ms.inputs[0].default_value = .35
    L.new(b.outputs[0], ms.inputs[1]); L.new(tl.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], next(n for n in N if n.type == 'OUTPUT_MATERIAL').inputs['Surface']); K.MATC[k] = m; return m
def STEBLA_L(): return STEBLA('luka')

# ---------------------------------------------------------------- živé ploty: úsek 1 m pozdĺž X, stred v počiatku
def plot(typ, v, koniec=False):
    """Strihaný plot. Listy sedia tesne pod rovinou strihu, medzi nimi vidno tmavé vnútro; koniec = len čelo na konci radu (smer +X)."""
    rg = np.random.default_rng(100 + v + (50 if typ == 'nizky' else 0) + (500 if koniec else 0)); s = Siet(); hr = typ == 'hrab'; H, S, n, L0 = (1.3, .7, 3800, .068) if hr else (.7, .5, 3700, .037); m = LIST(typ); f = vlnenie(rg, 6, (4, 13)); R = .09 if hr else .07
    if koniec: n = int(n * S / (2 * H + S) * .95)
    def povrch(q, u):                             # q = poloha po obvode rezu, u = pozdĺž; vráti bod a smer von
        o = 2 * H + S; q = q * o; y = np.where(q < H, -S / 2, np.where(q < H + S, q - H - S / 2, S / 2)); z = np.where(q < H, q, np.where(q < H + S, H, o - q)); N = np.stack([0 * q, np.where(q < H, -1., np.where(q < H + S, 0, 1.)), np.where((q >= H) & (q < H + S), 1., 0)], 1)
        iy, iz = np.clip(y, -S / 2 + R, S / 2 - R), np.minimum(z, H - R); roh = (np.abs(y) > S / 2 - R) & (z > H - R); e = np.stack([0 * q, y - iy, z - iz], 1); N = np.where(roh[:, None], jedn(e), N); P = np.where(roh[:, None], np.stack([u, iy, iz], 1) + N * R, np.stack([u, y, z], 1)); return P, N
    if koniec: y, z = rg.uniform(-S / 2, S / 2, n), H * rg.uniform(.03, 1, n) ** .9; P = np.stack([np.zeros(n), y, z], 1); N = np.tile([1., 0, 0], (n, 1)); hrana = np.minimum(S / 2 - np.abs(y), H - z); P[:, 0] += .085 - np.maximum(0, R - hrana) * .8      # pred čelo tmavého vnútra
    else: P, N = povrch(rg.random(n), rg.uniform(-.53, .53, n))
    okno = 1 if koniec else np.clip((.5 - np.abs(P[:, 0])) / .15, 0, 1); vl = f(P) * .03 * okno; hl = rg.exponential(.045, n).clip(0, .16) - .012; P = P + N * (vl - hl)[:, None]
    dole = P[:, 2] < rg.uniform(.02, .26, n); keep = ~dole; P, N, hl = P[keep], N[keep], hl[keep]; k = len(P)
    if not koniec and v == 4 and hr:              # preriedené miesto: vidno prúty a pár hnedých listov, v rade je len občas
        q = np.hypot((P[:, 0] - .08) / .3, (P[:, 2] - .62) / .34) + rg.normal(0, .16, k); w = (q > 1) | (P[:, 1] > 0) | (rg.random(k) < .2); P, N, hl = P[w], N[w], hl[w]; k = len(P); A = np.column_stack([rg.uniform(-.2, .35, 16), rg.uniform(-.3, -.2, 16), rg.uniform(.1, .5, 16)]); prut(s, A, A + np.column_stack([rg.normal(0, .12, 16), rg.normal(0, .03, 16), rg.uniform(.3, .55, 16)]), .005, KORA()); A[:, 2] += rg.uniform(0, .5, 16); listy(s, np.repeat(A, 3, 0) + rg.normal(0, .05, (48, 3)), nah(rg, 48), .055, .032, SUCHE(), rg.random(48), rg, obly=True)
    ton = (.44 + rg.normal(0, .17, k) - hl * 1.8 + (rg.random(k) < .06) * .35 + np.clip(N[:, 2], 0, 1) * .16).clip(0, 1); L = L0 * rg.uniform(.7, 1.25, k); listy(s, P, N * .75 + nah(rg, k) * .75 + [0, 0, .5], L, L * .58, m, ton, rg, obly=hr)
    nv = 26 if not koniec else 7; Q, NN = povrch(rg.uniform(.25, .75, nv), rg.uniform(-.47, .47, nv)) if not koniec else (np.stack([np.full(nv, .07), rg.uniform(-S / 2, S / 2, nv) * .8, rg.uniform(.4, .95, nv) * H], 1), np.tile([1., 0, .4], (nv, 1)))
    d = jedn(NN * .7 + nah(rg, nv) * .5 + [0, 0, .5]); dl = rg.uniform(.05, .13, nv) * (1 if hr else .6)       # nové výhonky, čo prerástli od posledného strihu
    for j in range(5): t = (j + .5) / 5; listy(s, Q + d * (dl * t)[:, None], nah(rg, nv) + [0, 0, .8], L0 * .7, L0 * .4, m, .7 + rg.random(nv) * .3, rg, obly=hr)
    if not koniec:
        i, jv = S / 2 - .12, JADRO(); g = K.tpl('cube'); q = g[0] * [1.0, 2 * i, H - .22] + [0, 0, (H - .22) / 2 + .1]; F = g[1].reshape(-1, 4); s.pridaj(q, np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]), jv)
        kk = 7 if hr else 5; A = np.stack([np.linspace(-.42, .42, kk) + rg.normal(0, .03, kk), rg.normal(0, .06, kk), np.full(kk, -.02)], 1); prut(s, A, A + np.stack([rg.normal(0, .05, kk), rg.normal(0, .06, kk), np.full(kk, .4)], 1), .014, KORA())
    for q in s.V: q[:, 1] *= 1.09 - .2 * np.clip(q[:, 2] / H, 0, 1)      # strihá sa hore užší, aby spodok nevyschol
    return s.mesh('zelen plot %s %s%d' % (typ, 'koniec ' if koniec else '', v), hr)

# ---------------------------------------------------------------- kríky: každý prototyp má svoj polomer a výšku v ROZMER
ROZMER = {'zelen': (.9, 1.3), 'hortenzia': (.62, .95), 'levandula': (.42, .62), 'trava': (.62, 1.35), 'ruza': (.5, .9)}
def laloky(rg, R, H, n, r):                      # krík nie je guľa: viac chumáčov nerovnako vysoko
    a = np.arange(n) * 2.4 + rg.uniform(-.4, .4, n); q = np.sqrt((np.arange(n) + .5) / n); rr = r * rg.uniform(.62, 1.25, n); R = R * (1 + .16 * np.cos(a - rg.uniform(0, TAU)) + .09 * np.cos(2 * a + rg.uniform(0, TAU))); C = np.stack([np.cos(a) * q * (R - rr * .8), np.sin(a) * q * (R - rr * .8), np.maximum((H - rr) * (1 - .82 * q ** 2.0) * rg.uniform(.62, 1.04, n), rr * .62)], 1); return C, rr
def chumace(s, rg, C, rr, n, L, W, m, spl=.9, von=.8, jadro=True, spodok=.015):
    i = rg.choice(len(C), n, p=rr ** 2 / (rr ** 2).sum()); d = nah(rg, n); d[:, 2] = np.where(d[:, 2] < -.6, -d[:, 2], d[:, 2]); hl = rg.exponential(.13, n).clip(0, .6); P = C[i] + d * (rr[i] * (1.04 - hl))[:, None] * [1, 1, spl]
    D = np.linalg.norm(P[:, None] - C[None], axis=2) / rr[None]; D[np.arange(n), i] = 9; ok = (D.min(1) > .72) & (P[:, 2] > spodok); P, d, hl = P[ok], d[ok], hl[ok]; k = len(P)
    LL = L * rg.uniform(.65, 1.25, k); listy(s, P, d * von + nah(rg, k) * .7 + [0, 0, .5], LL, LL * W / L, m, (.52 + rg.normal(0, .17, k) - hl * .5 + (P[:, 2] / P[:, 2].max() - .6) * .25).clip(0, 1), rg, os_=d + nah(rg, k) * .9 + [0, 0, -.25], obly=L > .07)
    if jadro: gula(s, C, rr * .74, JADRO(), 1, .3, (1, 1, spl))
    return P
def vrsok(rg, C, rr, n, min_z=.3):               # body na povrchu chumáčov hore a po stranách (kvety)
    out = []; 
    while len(out) < n:
        i = rg.integers(len(C)); d = nah(rg, 1)[0]; d[2] = abs(d[2]) * .9 + .1; p = C[i] + jedn(d) * rr[i] * 1.03
        if p[2] < min_z or (np.linalg.norm(p - C, axis=1) < rr * .97).any() or any(np.linalg.norm(p - q[0]) < .11 for q in out) and rg.random() > .06: 
            if rg.random() > .02: continue
        out.append((p, jedn(d)))
    return np.array([o[0] for o in out]), np.array([o[1] for o in out])
def krik(d, v):
    R, H = ROZMER[d]; rg = np.random.default_rng(1000 + 37 * v + 7 * sum(map(ord, d))); s = Siet()
    if d == 'zelen':
        C, rr = laloky(rg, R, H, 15, .36); m = LIST('zel%d' % (v % 4)); chumace(s, rg, C, rr, 6500, (.075, .09, .05, .065)[v % 4], (.042, .04, .028, .045)[v % 4], m)
        k = 40; a = rg.uniform(0, TAU, k); i = rg.integers(len(C), size=k); d0 = jedn(nah(rg, k) * [.8, .8, .3] + [0, 0, .8]); A = C[i] + d0 * (rr[i] * .8)[:, None]; dl = rg.uniform(.12, .3, k); prut(s, A, A + d0 * dl[:, None], .003, KORA())
        for j in range(7): t = .25 + j / 8; listy(s, A + d0 * (dl * t)[:, None], nah(rg, k) * .7 + [0, 0, .8], .055, .03, m, .75 + rg.random(k) * .25, rg)
        if v % 4 == 2:                            # tavoľník: drobné biele okolíky
            P, N = vrsok(rg, C, rr, 45)
            for q in range(9): listy(s, P + nah(rg, 45) * .045, N + nah(rg, 45) * .4, .035, .035, kvet('biely', '#cfcbb6', '#efece0', '#ffffff'), rg.random(45), rg, bok=.5)
        A = np.zeros((9, 3)); A[:, :2] = rg.normal(0, .09, (9, 2)); prut(s, A, C[:9] * [.8, .8, .8], .012, KORA())
    elif d == 'hortenzia':
        C, rr = laloky(rg, R, H, 11, .25); chumace(s, rg, C, rr, 1500, .125, .08, LIST('zel0')); P, N = vrsok(rg, C, rr, 24, .35); P = P + N * .03; mk = kvet(*(('hort biela', '#b9c292', '#eceada', '#fbfaf2'), ('hort ruzova', '#a8758a', '#cb9aaa', '#e6c6cd'), ('hort modra', '#7d80a8', '#a0a3c6', '#c8c8de'))[v % 3])
        rk = rg.uniform(.07, .105, len(P)); gula(s, P, rk * .86, mk, 1, .08, (1, 1, .85)); nk = 85
        i = np.repeat(np.arange(len(P)), nk); dd = nah(rg, len(i)); dd = np.where((dd * N[i]).sum(1, keepdims=True) < -.35, -dd, dd); listy(s, P[i] + dd * rk[i][:, None] * [1, 1, .85] - dd * .004, dd + nah(rg, len(i)) * .35, .032, .032, mk, rg.uniform(.2, 1, len(i)), rg, bok=.5, ohyb=.0, zlom=-.1)
    elif d == 'levandula':
        n = 230; a = rg.uniform(0, TAU, n); q = np.sqrt(rg.random(n)); P = np.stack([np.cos(a) * q * .17, np.sin(a) * q * .17, 0 * a + .05], 1); sp = np.stack([np.cos(a) * q * R * .95, np.sin(a) * q * R * .95, H * (1 - .33 * q ** 2) * rg.uniform(.82, 1, n)], 1); ms = listovy('list levandula', '#5a6b50', '#7f8e70', '#a5ae92', .15, .7); mk = kvet('levandula', '#5f5588', '#877cae', '#aea4cc')
        nl = 1100; b = rg.uniform(0, TAU, nl); w = np.sqrt(rg.random(nl)); Q = np.stack([np.cos(b) * w * R * .7, np.sin(b) * w * R * .7, H * .5 * (1 - .6 * w ** 2) * rg.uniform(.35, 1, nl)], 1); listy(s, Q, nah(rg, nl), .065, .009, ms, rg.random(nl), rg, os_=Q * [1, 1, .4] + nah(rg, nl) * .15 + [0, 0, .16])
        gula(s, [(0, 0, .1)], R * .55, JADRO(), 1, .3, (1, 1, .5)); prut(s, P + (sp - P) * .35, sp, .0022, ms, .6); o = jedn(sp - P)
        for j in range(6): t = j / 6; listy(s, sp + o * (.085 * t - .03), nah(rg, n) + o * .3, .03, .022 * (1.15 - t * .6), mk, rg.random(n), rg, os_=o + nah(rg, n) * .55)
    elif d == 'trava':
        nz = v % 2; n = 520; a = rg.uniform(0, TAU, n); P = np.stack([np.cos(a), np.sin(a), 0 * a], 1) * (rg.random(n) ** .6 * .13)[:, None]; m = listovy('list okrasna trava %d' % nz, *(('#5d7038', '#87965a', '#bcbb86') if nz == 0 else ('#6b7440', '#9a9a5e', '#c9bd8a')), .3, .5, .3, .1, .55)
        steblo(s, P, a + rg.normal(0, .35, n), H * rg.uniform(.45, .92, n), R * rg.uniform(.35, 1.1, n), .011, m, rg.random(n), rg, 5, .55 if nz == 0 else .75); kl = 30 if nz == 0 else 46; a = rg.uniform(0, TAU, kl); vy = H * rg.uniform(.85, 1.05, kl) * (1 if nz == 0 else .72); q = rg.uniform(.1, .5 if nz == 0 else .95, kl) * R
        A = np.stack([np.cos(a) * .06, np.sin(a) * .06, 0 * a + .1], 1); B = np.stack([np.cos(a) * q, np.sin(a) * q, vy], 1); prut(s, A, B, .0025, m, .8); o = jedn(B - A); mk = kvet('metlina', '#a08a68', '#cbb893', '#ece0c4')
        for j in range(16): t = j / 16; listy(s, B - o * (.2 * (1 - t)), nah(rg, kl), .055 * (1.1 - t * .6), .014, mk, rg.random(kl), rg, os_=o + nah(rg, kl) * .5)
    elif d == 'ruza':
        C, rr = laloky(rg, R, H, 9, .22); chumace(s, rg, C, rr, 2300, .055, .035, LIST('zel1')); P, N = vrsok(rg, C, rr, 24, .25); P = P + N * .02; mk = kvet(*(('ruza ruzova', '#a65a75', '#cb8699', '#e8bac4'), ('ruza krem', '#cdb48e', '#e8d9bd', '#f6eedf'), ('ruza cervena', '#74202b', '#98323d', '#bd5a60'))[v % 3])
        for kr, (np_, sk, L) in enumerate(((6, .25, .046), (5, .75, .038), (4, 1.6, .026))):
            for j in range(np_): a = j * TAU / np_ + kr * .5; o = np.cross(N, [1., .1, 0]); o = jedn(o); o2 = np.cross(N, o); q = o * math.cos(a) + o2 * math.sin(a); listy(s, P, N - q * sk, L, L * .95, mk, (rg.random(len(P)) * .4 + .15 + kr * .15 if v % 3 == 1 else .85 - kr * .28 + rg.random(len(P)) * .15), rg, os_=q + N * sk, bok=.6, ohyb=.12)
    return s.mesh('zelen krik %s %d' % (d, v))

# ---------------------------------------------------------------- voda: trstina a lekná (z = 0 je hladina)
def trstina(v):
    """Trs steblí Ø asi 0,8 m, výška 2,1 m; každé piate steblo je suché, hore hnedá metlina. Variant 3 a 4 je pálka."""
    rg = np.random.default_rng(2000 + v); s = Siet(); palka = v >= 3; n = 26 if not palka else 22; H = rg.uniform(1.35, 2.15, n) * (.88 if palka else 1); m = listovy('list trstina', '#46602f', '#658344', '#90a562', .35, .55, .3, .14, .5); su = listovy('list trstina sucha', '#8a7a55', '#a99a70', '#c6bb95', .2, .7, .2, .1, .7)
    a = rg.uniform(0, TAU, n); q = np.sqrt(rg.random(n)) * .56; A = np.stack([np.cos(a) * q, np.sin(a) * q, np.full(n, -.45)], 1); nk = rg.normal(0, .07, (n, 2)) + [.06, .03]; B = A + np.stack([nk[:, 0] * H, nk[:, 1] * H, H + .45], 1); such = rg.random(n) < .045
    for mm, w in ((m, ~such), (su, such)):
        if not w.any(): continue
        Aw, Bw, Hw = A[w], B[w], H[w]; k = len(Aw); prut(s, Aw, Bw, .0065 if not palka else .008, mm, .45)
        if palka: b = rg.uniform(0, TAU, k * 5); i = np.repeat(np.arange(k), 5); Z = Aw[i] + [0, 0, .3]; steblo(s, Z, b, Hw[i] * rg.uniform(.7, 1.08, k * 5) + .1, rg.uniform(.1, .42, k * 5), .02, mm, rg.random(k * 5), rg, 4, .18)
        else:
            sm = rg.uniform(0, TAU, k)
            for j in range(8): t = .32 + j * .085; Z = Aw + (Bw - Aw) * t; steblo(s, Z, sm + j * math.pi + rg.normal(0, .5, k), rg.uniform(.16, .34, k), rg.uniform(.22, .42, k), .03, mm, (rg.random(k) * .6 + j * .05), rg, 3, .7)
            for j in range(5): t = .78 + j * .05; Z = Aw + (Bw - Aw) * t; steblo(s, Z, sm + j * 2.4 + rg.normal(0, .5, k), rg.uniform(.16, .32, k), rg.uniform(.16, .36, k), .03, mm, .45 + rg.random(k) * .5, rg, 3, .5)      # zelené vrcholové listy: z drona vidno hlavne ich
    if palka:
        i = rg.permutation(n)[:8]; prut(s, B[i] - [0, 0, .16], B[i] + [0, 0, .02], .0145, K.plain('palka', '#4a2f1c', .95, 0, .05)); prut(s, B[i], B[i] + [0, 0, .12], .003, su)
    else:
        i = np.nonzero(rg.random(n) < .15)[0]; i = i if len(i) else np.arange(1); k = len(i); mk = kvet('trstina', '#5b4a40', '#7d6a5a', '#a08f78'); o = jedn(B[i] - A[i])
        for j in range(17): t = j / 17; b = nah(rg, k); listy(s, B[i] + o * (.26 * t - .06), nah(rg, k), .085 * (1.15 - t * .75), .013, mk, rg.random(k), rg, os_=o * .9 + b * .6 + [.35, .15, 0], ohyb=.4)
    return s.mesh('zelen trstina %d' % v)
def lekno_list(v):
    """Jeden okrúhly list s výrezom, Ø 27 cm (mierka v postav dá 20–34 cm). Okraj miestami zdvihnutý, žilky ako lúče odtieňa."""
    rg = np.random.default_rng(3000 + v); s = Siet(); m = LEKNO(); ks = 22; a = np.linspace(.13, TAU - .13, ks); q = .135; rr = q * (1 + .02 * np.sin(a * 5 + v) + rg.normal(0, .006, ks)); X, Y = np.cos(a) * rr, np.sin(a) * rr
    zd = np.abs(np.sin(a * rg.integers(1, 4) / 2 + rg.uniform(0, 3))) ** 8 * rg.uniform(0, .022) * (v % 3 == 0); st = .95 if v % 8 == 7 else .7 if v % 8 == 3 else rg.uniform(.25, .55); V = [(0, 0, .002)]; T = [st + .2]
    for w, dz, tt in ((.55, .1, .03), (1, 1, -.05)): V += list(np.stack([X * w, Y * w, zd * dz], 1)); T += list(st + tt + .08 * (-1) ** np.arange(ks))
    F = [(0, 1 + j, 2 + j) for j in range(ks - 1)] + [f for j in range(ks - 1) for f in ((1 + j, 1 + ks + j, 2 + ks + j), (1 + j, 2 + ks + j, 2 + j))]; s.pridaj(np.array(V), F, m, np.clip(T, 0, 1)[None]); return s.mesh('zelen lekno %d' % v, True)
def LEKNO(): return listovy('list lekno', '#345029', '#52733a', '#7c9150', .0, .68, .06, .18, .9, .35)
def lekno_kvety(v): s = Siet(); lekno_kvet(s, np.random.default_rng(3100 + v), (0, 0, .012), .066, 'biely' if v < 2 else 'ruzovy'); return s.mesh('zelen lekno kvet %d' % v)
def lekno_kvet(s, rg, p, r, farba):
    mk = kvet('lekno ' + farba, *(('#dcdcc8', '#f4f2ea', '#ffffff') if farba == 'biely' else ('#cf6f94', '#e8a3b9', '#f8dbe2')))
    for kr, (k, sk) in enumerate(((9, .28), (8, .75), (7, 1.5))):
        a = np.arange(k) * TAU / k + kr * .35; o = np.stack([np.cos(a), np.sin(a), 0 * a], 1); listy(s, np.tile(p, (k, 1)) + o * .006, np.array([0, 0, 1.]) - o * sk, r * (1.05 - kr * .1), r * .42, mk, rg.uniform(.4, 1, k) - (kr == 0) * .3, rg, os_=o + [0, 0, sk], ohyb=-.1, bok=.55)
    gula(s, [(p[0], p[1], p[2] + .014)], .014, K.plain('lekno stred', '#e8a81c', .7, 0, .2), 1)

# ---------------------------------------------------------------- kamene, podrast
def kamen(v):
    rg = np.random.default_rng(4000 + v); s = Siet(); w, l, _ = K.tpl('ball', 4); P = jedn(w)
    for _ in range(17): d = nah(rg, 1)[0]; h = rg.uniform(.52, .9); q = P @ d; P = P - np.maximum(0, q - h)[:, None] * d * .95      # odštiepené plochy
    f, g = vlnenie(rg, 6, (2, 5)), vlnenie(rg, 9, (9, 24)); z_ = vlnenie(rg, 12, (20, 60)); P = P * (1 + f(P) * .06 + g(P) * .02 - np.abs(z_(P)) * .014)[:, None] * [1, rg.uniform(.7, .95), rg.uniform(.5, .72)]; s.pridaj(P, l.reshape(-1, 3), KAMEN()); return s.mesh('zelen kamen %d' % v, True)
def KAMEN():
    if 'kamen breh' in K.MATC: return K.MATC['kamen breh']
    m, nt, b = K.novy('kamen breh'); N, L = nt.nodes, nt.links; g = N.new('ShaderNodeNewGeometry'); po = g.outputs['Position']; r = N.new('ShaderNodeObjectInfo').outputs['Random']; c = K.mix(nt, 'MIX', r, K.lin('#77736a'), K.lin('#9c9484')); z1, z2 = K.sum_(nt, po, 3.5, 6, .62), K.sum_(nt, po, 38, 4, .7)
    c = K.mix(nt, 'MULTIPLY', 1.0, c, K.rozsah(nt, z1, .3, .7, .62, 1.2)); c = K.mix(nt, 'MULTIPLY', 1.0, c, K.rozsah(nt, z2, .3, .7, .72, 1.18)); xn = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Normal'], xn.inputs[0]); xp = N.new('ShaderNodeSeparateXYZ'); L.new(po, xp.inputs[0])
    mach = K.mat_op(nt, 'MULTIPLY', K.rozsah(nt, xn.outputs[2], .45, .9, 0, 1), K.rozsah(nt, K.sum_(nt, po, 5, 5, .7), .52, .64, 0, .8)); c = K.mix(nt, 'MIX', mach, c, K.lin('#64703a')); mok = K.rozsah(nt, xp.outputs[2], K.HLADINA + .03, K.HLADINA + .11, 1, 0); c = K.mix(nt, 'MULTIPLY', mok, c, (.42, .43, .4)); L.new(c, b.inputs['Base Color'])
    L.new(K.rozsah(nt, mok, 0, 1, .88, .3), b.inputs['Roughness']); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .85; bp.inputs['Distance'].default_value = .035; L.new(K.mat_op(nt, 'ADD', z1, K.mat_op(nt, 'MULTIPLY', z2, .4)), bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal']); K.MATC['kamen breh'] = m; return m
def paprad(v):
    rg = np.random.default_rng(5000 + v); s = Siet(); m = listovy('list paprad', '#385222', '#567334', '#82994c', .4, .55, .25, .14, .8); k = 12
    for i in range(k):
        a = i * TAU / k * 1.0 + rg.normal(0, .2); L = rg.uniform(.45, .72); t = np.linspace(.12, 1, 19); H = L * rg.uniform(.55, .95); X = L * .95 * t ** 1.3; Z = H * (t - .55 * t ** 2.6); d = np.array([math.cos(a), math.sin(a), 0]); b = np.array([-d[1], d[0], 0]); P = d * X[:, None] + [0, 0, 1] * Z[:, None]; w = .135 * np.sin(np.clip(t * 1.05, 0, 1) ** .7 * math.pi) ** .8 + .01; ton = np.full(19, rg.random() * .6 + .2)
        for z in (-1, 1): listy(s, P, np.tile([0, 0, 1.], (19, 1)) + nah(rg, 19) * .15 + d * .3, w * 1.1, .036, m, (ton + rg.normal(0, .08, 19)).clip(0, 1), rg, os_=b * z + d * .45 + nah(rg, 19) * .05)
        prut(s, P[:-1], P[1:], .0025, m, .2)
    return s.mesh('zelen paprad %d' % v)
def cucoriedie(v):
    """Kríčky Ø asi 1 m: viac drobných kopčekov vedľa seba, okraj roztrhaný."""
    rg = np.random.default_rng(5100 + v); s = Siet(); kp = 13; a = np.arange(kp) * 2.4; q = np.sqrt((np.arange(kp) + .3) / kp) * .43; C = np.stack([np.cos(a) * q, np.sin(a) * q, 0 * a], 1) + rg.normal(0, .05, (kp, 3)) * [1, 1, 0]; h = rg.uniform(.16, .36, kp); rr = rg.uniform(.09, .17, kp); n = 1500; i = rg.integers(kp, size=n); d = nah(rg, n); d[:, 2] = np.abs(d[:, 2]); P = C[i] + d * np.stack([rr[i], rr[i], h[i]], 1) * rg.uniform(.7, 1.08, n)[:, None]; L = .036 * rg.uniform(.7, 1.3, n)
    listy(s, P, d * .5 + nah(rg, n) * .7 + [0, 0, .7], L, L * .58, listovy('list cucoriedie', '#33481f', '#506a2e', '#7d9145', .35, .5, .3, .2), (.35 + P[:, 2] * 1.2 + rg.normal(0, .18, n)).clip(0, 1), rg); k = 60; j = rg.integers(n, size=k); prut(s, C[i[j]], P[j], .002, KORA()); return s.mesh('zelen cucoriedie %d' % v)
def trvalka(v):                                  # záhonové trvalky: nízky trs listov a kvety na stonkách
    rg = np.random.default_rng(5200 + v); s = Siet(); n = 520; a = rg.uniform(0, TAU, n); q = np.sqrt(rg.random(n)) * .23; P = np.stack([np.cos(a) * q, np.sin(a) * q, (.24 - 2 * q ** 2) * rg.uniform(.3, 1, n)], 1); listy(s, P, nah(rg, n) * .7 + [0, 0, .8], .085, .03, LIST('zel0'), rg.random(n), rg); k = 26; a = rg.uniform(0, TAU, k); q = np.sqrt(rg.random(k)) * .24; B = np.stack([np.cos(a) * q, np.sin(a) * q, rg.uniform(.34, .5, k)], 1); prut(s, B * [.5, .5, .1], B, .0025, LIST('zel0'))
    mk = kvet(*(('trvalka zlta', '#b8954a', '#d8bd74', '#ecdcaa'), ('trvalka biela', '#cfccbf', '#e9e6da', '#f7f5ee'), ('trvalka fialova', '#5f5280', '#8375a2', '#aca0c4'), ('trvalka ruzova', '#a2657c', '#c48a9c', '#dfbac4'))[v % 4]); nk = nah(rg, k) * .35 + [0, 0, 1.]
    for j in range(9): b = j * TAU / 9; o = np.tile([math.cos(b), math.sin(b), .1], (k, 1)); listy(s, B, nk, .038, .018, mk, rg.random(k), rg, os_=o, bok=.6)
    gula(s, B + [0, 0, .003], .0095, K.plain('trvalka stred', '#6b431c' if v % 4 != 1 else '#dca427', .9, 0, .1), 1, .5, (1, 1, .7)); return s.mesh('zelen trvalka %d' % v)

# ---------------------------------------------------------------- tráva: koberce zo stebiel
def koberec(typ, v, a=1.0):
    """Dlaždica a × a m. travnik = kosený (4–7 cm), luka = 12–25 cm s klasmi a kvietkami, okraj = redší vyšší chumáč, les = riedke trsy."""
    rg = np.random.default_rng(6000 + v + {'travnik': 0, 'luka': 100, 'okraj': 200, 'les': 300, 'plot': 400}[typ]); s = Siet(); m = STEBLA() if typ in ('travnik', 'okraj') else STEBLA_L(); f = vlnenie(rg, 5, (9, 30)); h = a / 2
    n = int({'travnik': 3300, 'luka': 1900, 'okraj': 2900, 'les': 700, 'plot': 1700}[typ] * a * a); P = np.zeros((n, 3)); mk_ = lambda q: rg.uniform(-h, h, (q, 2)) + rg.uniform(-.2, .2, (q, 2)) if typ in ('travnik', 'luka') else rg.normal(0, .33 * a, (q, 2)).clip(-.8 * a, .8 * a); P[:, :2] = mk_(n); w = f(P); P = P[w > rg.normal(-1.0 if typ != 'les' else .4, .5, n)]      # dlaždice sa prelínajú o 20 cm (súčet hustoty ostáva rovnaký), inak vidno štvorce; chumáče sú okrúhle
    n = len(P); w = f(P); sm = rg.uniform(0, TAU, n)
    if typ in ('travnik', 'okraj'):
        H = rg.uniform(.028, .06, n) * (1 + .16 * w) * (1.25 if typ == 'okraj' else 1); steblo(s, P, sm, H, H * rg.uniform(.3, 1.5, n), .0062, m, (.5 + rg.normal(0, .2, n) + (rg.random(n) < .05) * .5).clip(0, 1), rg, 2, .35)
        if v % 3 == 1 or typ == 'okraj':          # ďatelina a skorocel
            k = int(170 * a * a); c = mk_(max(1, int(5 * a))); i = rg.integers(len(c), size=k); Q = np.concatenate([c[i] + rg.normal(0, .07, (k, 2)), rg.uniform(.025, .05, (k, 1))], 1); b0 = rg.uniform(0, TAU, k)
            for j in range(3): b = b0 + j * TAU / 3; listy(s, Q, nah(rg, k) * .25 + [0, 0, 1.], .017, .016, listovy('list datelina', '#42602c', '#5d7d3c', '#7f9a55', .3, .55, .25, .06, .9, 0), rg.random(k), rg, os_=np.stack([np.cos(b), np.sin(b), 0 * b], 1), bok=.6)
        if v % 6 == 4: k = 7; Q = np.concatenate([rg.uniform(-h, h, (k, 2)), rg.uniform(.045, .07, (k, 1))], 1); sedmokrasky(s, rg, Q)
    else:
        H = {'luka': rg.uniform(.1, .24, n), 'les': rg.uniform(.08, .24, n), 'plot': rg.uniform(.07, .2, n)}[typ] * (1 + .2 * w); steblo(s, P, sm, H, H * rg.uniform(.2, 1.0, n), .0062, m, (.45 + rg.normal(0, .22, n) + (rg.random(n) < .08) * .5).clip(0, 1), rg, 3, .3)
        if typ == 'luka':
            k = 90; A = np.concatenate([rg.uniform(-h, h, (k, 2)), np.zeros((k, 1))], 1); B = A + np.concatenate([rg.normal(0, .05, (k, 2)), rg.uniform(.24, .4, (k, 1))], 1); prut(s, A, B, .001, m, .9); mk = kvet('klasy', '#a08c5e', '#c2ae7c', '#ddcfa4')
            for j in range(5): listy(s, B - [0, 0, .012 * j], nah(rg, k), .03, .007, mk, rg.random(k), rg, os_=nah(rg, k) * .4 + [0, 0, 1.])
            if v % 2: k = 9; Q = np.concatenate([rg.uniform(-h, h, (k, 2)), rg.uniform(.18, .32, (k, 1))], 1); prut(s, Q * [1, 1, 0], Q, .001, m, .5); sedmokrasky(s, rg, Q, .017, v % 4 == 3)
    return s.mesh('trava %s %d' % (typ, v))
def sedmokrasky(s, rg, Q, r=.012, zlte=False):
    mk = kvet('iskernik', '#d9b51e', '#f0d034', '#f8e468') if zlte else kvet('sedmokraska', '#d9d8d0', '#f4f3ee', '#ffffff'); k = len(Q); nk = nah(rg, k) * .3 + [0, 0, 1.]
    for j in range(8): b = j * TAU / 8; listy(s, Q, nk, r, r * .6, mk, rg.random(k), rg, os_=np.tile([math.cos(b), math.sin(b), 0.], (k, 1)), bok=.65)
    gula(s, Q + [0, 0, .002], r * .3, K.plain('sedmokraska stred', '#e3b022', .8, 0, .1), 1)

# ---------------------------------------------------------------- záhony: mulčovacia kôra pod kvetmi pri budovách
def zahony(O):
    """Úsečky medzi susedmi v záhone: osadenie ich zapisuje za sebou, samostatné kríky ostanú v tráve."""
    q = O.get('kriky', []); return np.array([(a['x'], a['y'], b['x'], b['y'], (a['r'] + b['r']) / 2) for a, b in zip(q, q[1:]) if math.hypot(a['x'] - b['x'], a['y'] - b['y']) < 1.45 and not a['d'] == b['d'] == 'zelen']).reshape(-1, 5)
def kruhy(O):
    """Mulčové kruhy okolo kmeňov v udržiavanej časti kempu (úsečky nulovej dĺžky). Ostanú aj vtedy, keď strom v zábere bloku zmizne: tieň má potom pri päte upravené miesto, nie dieru."""
    import plan
    out = []; sl = [b['c'] for b in plan.R['budovy'] if b['druh'] not in ('chatka', 'kupola', 'sauna')]
    for t in O.get('stromy', []):
        r, a = plan.polar(t['x'], t['y'])
        if t['d'] in ('smrek', 'borovica') or plan.les(t['x'], t['y']) or not (86 < r < 178.5 and -64 < a < 33 or min(math.hypot(t['x'] - c[0], t['y'] - c[1]) for c in sl) < 17): continue
        e = .26 + .05 * math.sin(t['x'] * 3.1 + t['y']) + (.1 if t['d'] != 'mlady' and t['h'] > 8.5 else 0)
        if np.isin(plan.povrch(t['x'] + np.cos(np.arange(8) * TAU / 8) * (e + .2), t['y'] + np.sin(np.arange(8) * TAU / 8) * (e + .2)), (plan.TRAVNIK, plan.PARCELA, plan.LUKA)).all(): out.append((t['x'], t['y'], t['x'], t['y'], e))
    return np.array(out, float).reshape(-1, 5)
def od_zahonov(Z, X, Y):
    """Vzdialenosť od okraja záhonov, vnútri záporná."""
    X, Y = np.asarray(X, float), np.asarray(Y, float); D = np.full(X.shape, 9.0)
    for x0, y0, x1, y1, r in Z:
        w = (np.abs(X - (x0 + x1) / 2) < 4) & (np.abs(Y - (y0 + y1) / 2) < 4)
        if w.any(): px, py = X[w] - x0, Y[w] - y0; dx, dy = x1 - x0, y1 - y0; t = np.clip((px * dx + py * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1); D[w] = np.minimum(D[w], np.hypot(px - t * dx, py - t * dy) - r - .16)
    return D
def MULC():
    if 'mulc' in K.MATC: return K.MATC['mulc']
    m, nt, b = K.novy('mulc'); N, L = nt.nodes, nt.links; po = N.new('ShaderNodeNewGeometry').outputs['Position']; v = N.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 34; mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, .55, 1); L.new(po, mp.inputs[0]); L.new(mp.outputs[0], v.inputs['Vector'])
    sp = N.new('ShaderNodeSeparateColor'); L.new(v.outputs['Color'], sp.inputs[0]); c = K.mix(nt, 'MIX', sp.outputs[0], K.lin('#6f5640'), K.lin('#b29673')); c = K.mix(nt, 'MULTIPLY', 1.0, c, K.rozsah(nt, K.sum_(nt, po, 2.2, 4), .3, .7, .82, 1.12)); c = K.mix(nt, 'MULTIPLY', 1.0, c, K.rozsah(nt, v.outputs['Distance'], .1, .7, 1.08, .62)); L.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .95; b.inputs['Specular IOR Level'].default_value = .1
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .8; bp.inputs['Distance'].default_value = .02; L.new(K.mat_op(nt, 'MULTIPLY', v.outputs['Distance'], -1.0), bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal']); K.MATC['mulc'] = m; return m
def zahon_siet(Z, g=.14):
    """Pôda záhonov: mriežka, ktorej krajné vrcholy sa pritiahnu presne na obrys."""
    if not len(Z): return None
    B = {(i, j) for x0, y0, x1, y1, r in Z for i in range(int((min(x0, x1) - r) / g) - 3, int((max(x0, x1) + r) / g) + 4) for j in range(int((min(y0, y1) - r) / g) - 3, int((max(y0, y1) + r) / g) + 4)}; I = np.array(sorted(B)); d = od_zahonov(Z, (I[:, 0] + .5) * g, (I[:, 1] + .5) * g); I = I[d < g * .3]
    u, inv = np.unique(np.concatenate([I, I + [1, 0], I + [1, 1], I + [0, 1]]), axis=0, return_inverse=True); inv = inv.reshape(4, -1); P = u * g * 1.0; e = .01; f = lambda P: od_zahonov(Z, P[:, 0], P[:, 1])
    for _ in range(2): d0 = f(P); G = np.stack([f(P + [e, 0]) - d0, f(P + [0, e]) - d0], 1) / e; kr = d0 > -g * .55; P = np.where(kr[:, None], P - jedn(G) * d0[:, None], P)
    z = np.where(f(P) > -.02, -.004, .022 + .012 * np.sin(P[:, 0] * 5) * np.sin(P[:, 1] * 6)); s = Siet(); s.pridaj(np.column_stack([P, z]), np.concatenate([inv[[0, 1, 2]].T, inv[[0, 2, 3]].T]), MULC()); return s.mesh('zelen zahon', True)

# ---------------------------------------------------------------- skladanie
def vzory(stavba, n): return [bpy.data.objects.new(me.name, me) for me in (stavba(i) for i in range(n))]
def uprac(zdroje):                               # K.body berie len siete, pomocné objekty netreba
    for o in zdroje: bpy.data.objects.remove(o)
def pole(L, *k): return [np.array([q[x] for q in L], float) for x in k]
def vyska(x, y):
    """Výška zeme pri brehu: z masky.py, v kempe 0."""
    try: import masky; return masky.vyska(x, y)
    except Exception: return np.zeros(np.shape(x))
def ploty(K, Q, c):
    X, Y, A, V, S_ = pole(Q, 'x', 'y', 'ang', 'vys', 'sir'); T = np.array([q['typ'] for q in Q]); A = np.radians(A); d = np.stack([np.cos(A), np.sin(A)], 1); P = np.stack([X, Y], 1); rg = np.random.default_rng(11)
    for typ, H, S in (('hrab', 1.3, .7), ('nizky', .7, .5)):
        w = np.nonzero(T == typ)[0]
        if not len(w): continue
        zd = vzory(lambda v: plot(typ, v), 5); n = len(w); P3 = np.column_stack([P[w], np.zeros(n)]); ob = rg.integers(0, 2, n) * math.pi
        vl = lambda i, s1, s2: 1 + (hodnotovy(X[i], Y[i], 3.1, s1) - .5) * s2          # ruka so strihačom ide po dlhých vlnách, nie po metroch
        m3 = np.stack([np.full(n, 1.015), S_[w] / S * vl(w, 61, .22), V[w] / H * vl(w, 62, .11)], 1); K.body('zelen plot ' + typ, zd, P3, c, rot=A[w] + ob, idx=rg.choice(5, n, p=(.24, .24, .23, .23, .06) if typ == 'hrab' else (.2,) * 5), mierka3=m3); uprac(zd)
        kp, kr, km = [], [], []                   # voľné konce radov dostanú olistené čelo
        for i in w:
            for sg in (1, -1):
                k = P[i] + d[i] * sg; blizko = (np.hypot(*(P[w] - k).T) < .55) & (np.abs((d[w] * d[i]).sum(1)) > .8)
                if not blizko.any(): kp.append((*(P[i] + d[i] * sg * .5), 0)); kr.append(A[i] + (0 if sg > 0 else math.pi)); km.append((1, S_[i] / S * float(vl(i, 61, .22)), V[i] / H * float(vl(i, 62, .11))))
        if kp: zd = vzory(lambda v: plot(typ, v, True), 2); K.body('zelen plot %s konce' % typ, zd, kp, c, rot=kr, idx=np.arange(len(kp)) % 2, mierka3=km); uprac(zd)
def kriky(K, Q, c):
    for d in ROZMER:
        L = [q for q in Q if q['d'] == d]
        if not L: continue
        n = {'trava': 2}.get(d, 4 if d == 'zelen' else 3); zd = vzory(lambda v: krik(d, v), n); X, Y, r, h, v = pole(L, 'x', 'y', 'r', 'h', 'v'); rg = np.random.default_rng(21 + len(d)); idx = v.astype(int) % n; R0, H0 = ROZMER[d]
        if d == 'zelen': idx = idx % 3; idx[rg.random(len(L)) < .07] = 3      # tmavočervený krík len občas
        K.body('zelen krik ' + d, zd, np.column_stack([X, Y, vyska(X, Y)]), c, rot=rg.uniform(0, TAU, len(L)), idx=idx, mierka3=np.stack([r / R0 * rg.uniform(.86, 1.12, len(L)), r / R0 * rg.uniform(.86, 1.12, len(L)), h / H0], 1)); uprac(zd)
def voda(K, O, c):
    rg = np.random.default_rng(31); Q = O.get('trstina', [])
    if Q: zd = vzory(trstina, 5); X, Y, h, v = pole(Q, 'x', 'y', 'h', 'v'); n = len(Q); pal = hodnotovy(X, Y, 7.0, 5) > .7; idx = np.where(pal, 3 + v.astype(int) % 2, v.astype(int) % 3); k = h / 2.1; K.body('zelen trstina', zd, np.column_stack([X, Y, np.full(n, K.HLADINA)]), c, rot=rg.normal(0, .5, n) + rg.integers(0, 2, n) * .8, idx=idx, mierka3=np.stack([.9 + k * .15, .9 + k * .15, k], 1)); uprac(zd)
    Q = O.get('lekna', [])
    if Q:
        zd = vzory(lekno_list, 8); X, Y, ot = pole(Q, 'x', 'y', 'ot'); husto = hodnotovy(X, Y, 1.9, 6) * .6 + hodnotovy(X, Y, .8, 7) * .4; X0, Y0 = [X], [Y]      # skutočný koberec sa prekrýva: v hustých miestach pridá každému listu susedov
        for k in range(3): w = husto > .42 + .07 * k; a = rg.uniform(0, TAU, len(X)); q = rg.uniform(.13, .27, len(X)); X0.append((X + np.cos(a) * q)[w]); Y0.append((Y + np.sin(a) * q)[w])
        X, Y = np.concatenate(X0), np.concatenate(Y0); n = len(X); ot = rg.uniform(0, TAU, n); K.body('zelen lekna', zd, np.column_stack([X, Y, K.HLADINA + .002 + rg.permutation(n) % 14 * .0006]), c, rot=np.stack([rg.normal(0, .01, n), rg.normal(0, .01, n), ot], 1), sc=rg.uniform(.74, 1.26, n), idx=rg.choice(8, n, p=[.18, .18, .18, .07, .18, .1, .09, .02])); uprac(zd)
        L = [q for q in Q if q.get('kvet')]
        if L: zd = vzory(lekno_kvety, 4); X, Y, kv = pole(L, 'x', 'y', 'kvet'); n = len(L); K.body('zelen lekna kvety', zd, np.column_stack([X + .06, Y + .05, np.full(n, K.HLADINA + .012)]), c, rot=rg.uniform(0, TAU, n), sc=rg.uniform(.8, 1.2, n), idx=np.where(kv == 2, 2, 0) + np.arange(n) % 2); uprac(zd)
    Q = O.get('kamene', [])
    if Q: zd = vzory(kamen, 7); X, Y, r = pole(Q, 'x', 'y', 'r'); n = len(Q); K.body('zelen kamene', zd, np.column_stack([X, Y, np.maximum(vyska(X, Y), K.HLADINA - .3) + r * .12]), c, rot=np.stack([rg.normal(0, .15, n), rg.normal(0, .15, n), rg.uniform(0, TAU, n)], 1), sc=r, idx=np.arange(n) % 7); uprac(zd)
def podrast(K, O, c):
    """Papraď a čučoriedie medzi borovicami F a v leme lesa: v chumáčoch, nie rovnomerne; parcely a cesty ostanú voľné."""
    try: import plan
    except Exception: return
    rg = np.random.default_rng(41); n = 52000; X, Y = rg.uniform(-205, 200, n), rg.uniform(-70, 150, n); w = (plan.povrch(X, Y) == plan.LES) & (plan.od_ciest(X, Y) > .7) & (np.hypot(X, Y + 20) < 215); X, Y = X[w], Y[w]; s1, s2, u = hodnotovy(X, Y, 6, 1), hodnotovy(X, Y, 4.5, 2), rg.random(len(X)); o = np.array([plan.od_ciest(X, Y)]).ravel()
    for S, e in ((plan.budova_pts(b, 1.0), 0) for b in plan.R['budovy']): z = ~plan.v_poly(X, Y, S); X, Y, s1, s2, u, o = X[z], Y[z], s1[z], s2[z], u[z], o[z]
    for meno, f, nv, w, sc in (('paprad', paprad, 4, (s1 > .52) & (u < (s1 - .46) * 2.4), (.8, 1.6)), ('cucoriedie', cucoriedie, 3, (s2 > .42) & (s1 <= .56) & (u < (s2 - .34) * 3), (.8, 1.8))):
        k = int(w.sum())
        if k: zd = vzory(f, nv); K.body('zelen ' + meno, zd, np.column_stack([X[w], Y[w], vyska(X[w], Y[w])]), c, rot=rg.uniform(0, TAU, k), sc=rg.uniform(*sc, k), idx=rg.integers(0, nv, k)); uprac(zd); print('[foto] podrast %s %d' % (meno, k), flush=True)
def postav(K, R, O):
    c = K.kol('zelen')
    if O.get('zive_ploty'): ploty(K, O['zive_ploty'], c)
    if O.get('kriky'): kriky(K, O['kriky'], c)
    voda(K, O, c); podrast(K, O, c); Z = zahony(O); me = zahon_siet(np.concatenate([Z, kruhy(O)]))
    if me: K.kopia(me, 'zelen zahony', c, 0, 0)
    if len(Z):                                    # medzery v záhonoch vyplnia nízke trvalky: jeden záhon má jednu farbu, občas biela
        rg = np.random.default_rng(51); t = rg.random((len(Z), 2)); zid = np.cumsum(np.append(0, (Z[1:, :2] != Z[:-1, 2:4]).any(1))); fa = rg.choice(4, zid[-1] + 1, p=(.12, .34, .36, .18))[np.tile(zid, 2)]; fa = np.where(rg.random(len(fa)) < .22, 1, fa); P = np.concatenate([np.column_stack([Z[:, 0] + (Z[:, 2] - Z[:, 0]) * t[:, i], Z[:, 1] + (Z[:, 3] - Z[:, 1]) * t[:, i]]) for i in (0, 1)]); a = np.tile(np.arctan2(Z[:, 3] - Z[:, 1], Z[:, 2] - Z[:, 0]), 2) + math.pi / 2 * np.repeat([1, -1], len(Z)); P += np.stack([np.cos(a), np.sin(a)], 1) * (np.tile(Z[:, 4], 2) - .1)[:, None]
        zd = vzory(trvalka, 4); n = len(P); K.body('zelen trvalky', zd, np.column_stack([P, np.full(n, .01)]), c, rot=rg.uniform(0, TAU, n), sc=rg.uniform(.75, 1.1, n), idx=fa); uprac(zd)

# ---------------------------------------------------------------- trávnik okolo záberu
_MASKY = {}
def maska(f, k):
    """Kanál obrázka z out/masky ako pole uint8 (len raz za beh)."""
    if (f, k) not in _MASKY:
        p = os.path.join(K.OUT, 'masky', f)
        if not os.path.exists(p): return None
        im = K.load_img(p, 'Non-Color'); w, h = im.size; a = np.empty(w * h * im.channels, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, -1)[::-1]
        for i in range(a.shape[2]): _MASKY[(f, i)] = (a[..., i] * 255).astype(np.uint8)
        im.buffers_free()
    return _MASKY[(f, k)]
def z_masky(f, k, X, Y, ak=0.0):
    a = maska(f, k)
    if a is None: return np.full(np.shape(X), ak)
    import masky; j, i = ((X - masky.X0) / masky.KROK).astype(int), ((masky.Y1 - Y) / masky.KROK).astype(int); ok = (i >= 0) & (j >= 0) & (i < a.shape[0]) & (j < a.shape[1]); return np.where(ok, a[i.clip(0, a.shape[0] - 1), j.clip(0, a.shape[1] - 1)] / 255., ak)
def travnik(K, stred, polomer, hustota=1.0, O=None, kolekcia='travnik', meno='travnik'):
    """Skutočná tráva v kruhu okolo bodu stred (x, y). Vnútro plôch kryjú dlaždice 1 m, okraje pri cestách, záhonoch a nájazdoch štvrtinové chumáče; ku kraju kruhu redne."""
    import plan
    if O is None:
        try: O = K.osadenie()
        except Exception: O = {}
    c = K.kol(kolekcia); rg = np.random.default_rng(int(abs(stred[0]) * 13 + abs(stred[1]) * 7) + 3); x0, y0 = stred[0], stred[1]; r = int(polomer) + 1; I, J = np.meshgrid(np.arange(math.floor(x0) - r, math.floor(x0) + r + 1), np.arange(math.floor(y0) - r, math.floor(y0) + r + 1)); X, Y = I.ravel() + .5, J.ravel() + .5
    d = np.hypot(X - x0, Y - y0); w = d < polomer; X, Y, d = X[w], Y[w], d[w]; kraj = np.clip((polomer - d) / (polomer * .2), 0, 1); Z = np.concatenate([zahony(O), kruhy(O)]); Z = Z[np.hypot(Z[:, 0] - x0, Z[:, 1] - y0) < polomer + 3]
    def stav(U, V):
        """0..1: ako veľmi tu má rásť tráva; -1 = pevný povrch."""
        k = plan.povrch(U, V); ok = np.isin(k, (plan.TRAVNIK, plan.PARCELA, plan.LUKA, plan.LES)) & (z_masky('sdf2.png', 1, U, V, 1.) > .5); q = 1 - 1.5 * np.maximum(0, z_masky('trava.png', 2, U, V) - .22)
        if len(Z): ok &= od_zahonov(Z, U, V) > .02
        return np.where(ok, np.clip(q, 0, 1), -1), k
    o = (np.arange(5) - 2) * .22; OX, OY = (q.ravel() for q in np.meshgrid(o, o)); s, k = stav(X[:, None] + OX, Y[:, None] + OY); vz = vyska(X, Y); plna = (s.min(1) > .55) & (np.abs(vz) < .004) & (np.abs(vyska(X + .5, Y + .5)) < .004) & (kraj >= 1); nic = s.max(1) <= 0
    lesna = z_masky('trava.png', 3, X, Y) > .1; typ = np.where(lesna, 3, np.where(k[:, 12] == plan.LUKA, 1, 0)); n_ = 0
    def poloz(typn, menom, P, a, var, sc=None, ot=None):
        nonlocal n_
        if not len(P): return
        zd = vzory(lambda v: koberec(typn, v, a), var); n = len(P); K.body('%s %s' % (meno, menom), zd, P, c, rot=rg.integers(0, 4, n) * math.pi / 2 if ot is None else ot, idx=rg.integers(0, var, n), sc=sc); uprac(zd); n_ += n
    dz = rg.uniform(-.002, .002, len(X))
    for t, nm, var in ((0, 'travnik', 6), (1, 'luka', 5)):
        w = plna & (typ == t) & (rg.random(len(X)) < min(1, hustota * 1.0)); poloz(nm, nm, np.column_stack([X, Y, dz])[w], 1.0, var)
        if hustota > 1: w &= rg.random(len(X)) < hustota - 1; poloz(nm, nm + ' druha', np.column_stack([X, Y, dz - .004])[w], 1.0, var)
    # okraje: štvrtiny metra; aj svahy brehu, tam každý chumáč sadne na svoju výšku
    w = ~plna & ~nic & (typ != 3); q = (np.arange(4) - 1.5) * .25; QX, QY = (e.ravel() for e in np.meshgrid(q, q)); U, V = (X[w][:, None] + QX).ravel(), (Y[w][:, None] + QY).ravel(); b = np.array([-.085, .085]); s = np.stack([stav(U + e, V + f)[0] for e in b for f in b], 1); ok = (s.min(1) >= 0) & (rg.random(len(U)) < s.mean(1) * min(1, hustota + .1) * np.repeat(kraj[w], 16)); U, V = U[ok], V[ok]; h = vyska(U, V); ok = h > K.HLADINA + .05; U, V, h = U[ok], V[ok], h[ok]; svah = h < -.03
    poloz('okraj', 'okraj', np.column_stack([U, V, h])[~svah], .25, 6, rg.uniform(.85, 1.15, (~svah).sum()), rg.uniform(0, TAU, (~svah).sum())); poloz('plot', 'breh', np.column_stack([U, V, h - .01])[svah], .25, 6, rg.uniform(.9, 1.7, svah.sum()), rg.uniform(0, TAU, svah.sum()))
    # hrabanka v lese a sektore F: riedke trsy, viac tam, kde šum dovolí
    w = (typ == 3) & ~nic; U, V = (np.repeat(e[w], 8) + rg.uniform(-.5, .5, 8 * w.sum()) for e in (X, Y)); s, k = stav(U, V); w = (s >= 0) & (rg.random(len(U)) < np.clip(1.25 - 1.5 * z_masky('trava.png', 3, U, V), .06, 1) * np.clip(hodnotovy(U, V, 2.6, 3) * 1.6 - .2, 0, 1) * np.repeat(kraj[w], 8) * min(1, hustota)); poloz('les', 'les', np.column_stack([U, V, vyska(U, V)])[w], .45, 6, rg.uniform(.7, 1.3, w.sum()), rg.uniform(0, TAU, w.sum()))
    # pod plotmi a okolo kmeňov kosačka nedôjde: vyššia tráva
    H = [(q['x'] + math.cos(math.radians(q['ang'])) * e - math.sin(math.radians(q['ang'])) * sg * (q['sir'] / 2 + .05), q['y'] + math.sin(math.radians(q['ang'])) * e + math.cos(math.radians(q['ang'])) * sg * (q['sir'] / 2 + .05)) for q in O.get('zive_ploty', []) if math.hypot(q['x'] - x0, q['y'] - y0) < polomer for sg in (-1, 1) for e in (-.37, -.12, .12, .37)] + [(q['x'] + math.cos(a) * .24, q['y'] + math.sin(a) * .24) for q in O.get('stromy', []) if math.hypot(q['x'] - x0, q['y'] - y0) < polomer for a in np.arange(6) * TAU / 6]
    if H: H = np.array(H) + rg.normal(0, .035, (len(H), 2)); s = stav(H[:, 0], H[:, 1])[0]; w = (s >= 0) & (rg.random(len(H)) < .62); poloz('plot', 'pri plote', np.column_stack([H, vyska(H[:, 0], H[:, 1])])[w], .25, 6, rg.uniform(.7, 1.15, w.sum()), rg.uniform(0, TAU, w.sum()))
    print('[foto] travnik r = %.0f m: %d kobercov a chumacov' % (polomer, n_), flush=True)
