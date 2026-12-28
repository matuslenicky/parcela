# Stavebnica kempov: kroviny k zelen.py. Tuje, voľne rastúce živé ploty (vavrínovec, fotínia), vtáčí zob, kvitnúce kríky, korunky v črepníkoch,
# okrasná a pampová tráva, byliny na breh potoka. Každá funkcia vráti sieť (predlohu) v metroch pri počiatku, na miesto ju nesie K.body.
# Listy sú plôšky bez obrázkov (ako v zelen.py), vrchol nesie 'ton' (odtieň) a 'vys' (0 päta, 1 špička). Náhoda má pevné semeno.
import math
import numpy as np
import kniznica as K
from zelen import Siet, jedn, nah, listy, steblo, prut, gula, vlnenie, laloky, chumace, vrsok, listovy, kvet, KORA, TAU
HORE = np.array([0, 0, 1.])
M_ = {'tuja': ('#3a6a28', '#62993f', '#a4ca69'), 'vavrin': ('#2a4a1b', '#4c7c2b', '#89ae4a'), 'fotinia': ('#2c4a1e', '#4b742c', '#84a348'), 'fotinia vyhonok': ('#54191f', '#872a32', '#b0564f'),
      'zob': ('#85951f', '#c3c02a', '#e6df4e'), 'tavolnik': ('#3f6426', '#66913a', '#a0c25c'), 'slivka': ('#33131c', '#5a2330', '#8c4450'), 'breh0': ('#3a6122', '#5f8c33', '#9fc258'), 'breh1': ('#2c5220', '#477a2e', '#7fa94a'),
      'breh2': ('#4b7327', '#7ba33d', '#b7cf6a'), 'krusp': ('#2c5020', '#477c2c', '#86b04a'), 'travina': ('#456d27', '#73a03d', '#b2cd6b'), 'bylina': ('#3a6625', '#5f9336', '#99c257'), 'pampa': ('#54762f', '#80a44a', '#b9cc80')}
def LIST(k, presvit=.3, rough=.5, spec=.3, kolis=.12): return listovy('list ' + k, *M_[k], presvit, rough, spec, kolis, .62)
def VNUTRO(): return K.plain('vnutro kroviny', '#1a2a10', .95, 0, .05)
KVETY = {'biela': ('#d3d2c0', '#f1efe4', '#ffffff'), 'ruzova': ('#b8607f', '#dd93aa', '#f5cfd9'), 'cervena': ('#8c1f28', '#c23a3c', '#e5746a'), 'fialova': ('#5e4a92', '#8b78bb', '#beb0dc'), 'zlta': ('#c79a22', '#ecc63e', '#f8e487'), 'vrbica': ('#8a3f86', '#b766ab', '#dda3d0')}
def KV(k): return kvet('krovina ' + k, *KVETY[k])

def vreteno(s, f, H, m, seg=9, k=9, z0=.04):
    """Rotačné teleso s polomerom f(t), t = 0..1 po výške: tmavé vnútro, cez ktoré nepresvitá zem."""
    t = np.linspace(0, 1, k); a = np.arange(seg) * TAU / seg; r = np.maximum(f(t), .004); V = np.stack([np.cos(a)[None] * r[:, None], np.sin(a)[None] * r[:, None], np.repeat((z0 + t * (H - z0))[:, None], seg, 1)], 2).reshape(-1, 3)
    F = [q for i in range(k - 1) for j in range(seg) for q in ((i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg), (i * seg + j, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j))]; s.pridaj(V, F, m, .3, .5)

# ---------------------------------------------------------------- tuje
TUJE = {'mala': (1.1, .30, .10, 3), 'stredna': (1.6, .32, .115, 5), 'velka': (2.5, .345, .13, 5), 'vysoka': (6.0, .72, .21, 2), 'plotova': (2.6, .52, .14, 3)}      # výška, polomer, dĺžka vetvičky, počet predlôh
def profil_tuje(t, pata=.76, br=2.0, sp=.82): t = np.clip(t, 0, 1); return np.minimum(1, pata + 1.5 * t) * (1 - t ** br) ** sp      # pata = zúženie pri zemi, br = ako vysoko drží plnú šírku, sp = tuposť špičky
TVAR_T = ((.76, 2.0, .82), (.68, 2.7, .92), (.84, 1.55, .78), (.72, 2.3, .70), (.80, 1.75, .95))      # každá predloha má iný obrys: štíhlejšia, brušnatá, s tupou špičkou
def vejar(s, P, O, N, L, m, ton, rg, par=3):
    """Plochá vetvička tuje: šupinatá os a páry bočných vetvičiek v jednej rovine (O = kam rastie, N = kolmica na rovinu)."""
    O = jedn(O); B = jedn(np.cross(N, O)); N = np.cross(O, B); L = np.broadcast_to(L, len(P)); listy(s, P, N, L, L * .17, m, ton, rg, os_=O, zlom=.12, ohyb=.12, bok=.6, vys=(.1, .7, 1, .7))
    for j in range(par):
        t = .16 + .25 * j; l = L * (.66 - .15 * j)
        for z in (-1, 1): listy(s, P + O * (L * t)[:, None], N + B * z * .25, l * rg.uniform(.85, 1.15, len(P)), l * .3, m, np.clip(ton + rg.normal(.02, .07, len(P)), 0, 1), rg, os_=O * .78 + B * z * .7, zlom=.1, ohyb=.16, bok=.55, vys=(.15, .7, 1, .7))
def tuja(druh, v):
    """Tuja 'Smaragd': štíhly hustý kužeľ z plochých zvislých vejárikov, na povrchu svetlejšie konce, v škárach tmavé vnútro."""
    H, R, L, _ = TUJE[druh]; rg = np.random.default_rng(7000 + 13 * v + int(H * 100)); r2 = np.random.default_rng(7900 + v); tv = TVAR_T[v % 5]; profil = lambda t: profil_tuje(t, *tv); br = r2.normal(0, .016, 2) * min(H, 2.6); s = Siet(); tt = np.linspace(0, 1, 300); w = np.cumsum(profil(tt) + .04); w /= w[-1]; plocha = TAU * R * profil(tt).mean() * H
    def nakl(P): q = np.clip(P[:, 2] / H, 0, 1)[:, None]; P[:, :2] += br * q ** 1.7 + np.array([br[1], -br[0]]) * .6 * np.sin(q * 4.2); return P      # os nie je dokonale rovná
    n = int(plocha * (3.7 if druh != 'vysoka' else 3.0) / (L * L * .40)); t = np.interp(rg.random(n), w, tt); a = rg.uniform(0, TAU, n); e = np.stack([np.cos(a), np.sin(a), 0 * a], 1); f = vlnenie(rg, 7, (2.2 / R, 5.5 / R)); g = vlnenie(rg, 5, (1.0 / R, 2.0 / R)); r = R * profil(t) * .93; z = .03 + t * (H - L * .9)
    P = e * r[:, None]; P[:, 2] = z; vl, vg = f(P * [1, 1, .45]), g(P); P = nakl(P) if druh != 'vysoka' else P; hl = rg.exponential(.035, n).clip(0, .13) * (R / .32) ** .5; P[:, :2] *= (1 + .055 * vl + .035 * vg - hl / np.maximum(r, .05))[:, None].clip(.25, 1.2)
    k = np.clip((t - .55) / .45, 0, 1)[:, None]; O = e * (.62 - .5 * k) + HORE * .85 + nah(rg, n) * .26; b = rg.normal(0, .8, n)[:, None]; T = np.cross(HORE, e); N = T * np.cos(b) + e * np.sin(b)
    ton = (.47 + rg.normal(0, .13, n) + .10 * vl + .05 * vg - hl * 3.2 + (t - .4) * .12).clip(0, 1); mt = LIST('tuja', .3, .55, .22, .2); vejar(s, P - jedn(O) * L * .3, O, N, L * rg.uniform(.75, 1.25, n), mt, ton, rg)
    q = 9; a = rg.uniform(0, TAU, q); O = np.stack([np.cos(a) * .16, np.sin(a) * .16, 0 * a + 1], 1); X = np.tile([0, 0, H - L * 1.05], (q, 1)) + nah(rg, q) * .012; vejar(s, nakl(X) if druh != 'vysoka' else X, O, nah(rg, q) * [1, 1, .1], L * rg.uniform(.8, 1.15, q), mt, .62 + rg.random(q) * .2, rg)
    vreteno(s, lambda t: R * profil(t) * .72, H * .92, K.plain('vnutro tuje', '#21361a', .95, 0, .05)); s.V[-1] = nakl(s.V[-1]) if druh != 'vysoka' else s.V[-1]; return s.mesh('kriky tuja %s %d' % (druh, v))

# ---------------------------------------------------------------- voľne strihaný živý plot: úsek 1 m pozdĺž X, zaoblené čelo a samostatný krík z toho istého lístia
# dĺžka a šírka listu, krytie, listov na výhonku, podiel červených výhonkov, výška vĺn
DRUH = {'vavrin': (.088, .040, 3.0, 6, 0, .036), 'fotinia': (.072, .034, 2.7, 6, .74, .036), 'krusp': (.03, .02, 2.6, 6, 0, .012), 'slivka': (.062, .038, 2.5, 6, 0, .08)}
def rez(W, H, p=2.7):
    """Polovica rezu plotom od päty po vrch: polomer, výška, dĺžka oblúka, smer von. Najširší je v dvoch pätinách výšky, vrch je oblý."""
    zm = H * .42; th = np.linspace(0, math.pi / 2, 60)[1:]; z = np.concatenate([np.linspace(.03, zm, 24), zm + (H - zm) * np.sin(th) ** (2 / p)]); r = np.concatenate([W / 2 * (1 - .15 * ((zm - z[:24]) / zm) ** 2), W / 2 * np.cos(th).clip(0) ** (2 / p)])
    d = np.stack([np.gradient(r), np.gradient(z)], 1); n = jedn(np.stack([d[:, 1], -d[:, 0]], 1)); l = np.append(0, np.cumsum(np.hypot(np.diff(r), np.diff(z)))); return r, z, l, n
def povrch(rg, W, H, tvar, vlna, kryt, plocha_listu, p=2.7):
    """Body na povrchu plotu a smer von. tvar: 'usek' (1 m), 'celo' (polkruh na konci, smer +X), 'solo' (krík dookola)."""
    r, z, l, n = rez(W, H, p); w = np.ones(len(l)) if tvar == 'usek' else r + .02; w = np.append(0, np.cumsum((w[1:] + w[:-1]) / 2 * np.diff(l))); A = 2 * w[-1] if tvar == 'usek' else w[-1] * (math.pi if tvar == 'celo' else TAU); k = int(A * kryt / plocha_listu)
    q = np.interp(rg.random(k) * w[-1], w, l); rr, zz, nr, nz = (np.interp(q, l, e) for e in (r, z, n[:, 0], n[:, 1]))
    if tvar == 'usek': sg = rg.choice([-1., 1.], k); x = rg.uniform(-.5, .5, k); P = np.stack([x, sg * rr, zz], 1); N = np.stack([0 * x, sg * nr, nz], 1); kr = 1 - (2 * np.abs(x)) ** 4
    else: a = rg.uniform(-math.pi / 2, math.pi / 2, k) if tvar == 'celo' else rg.uniform(0, TAU, k); P = np.stack([np.cos(a) * rr, np.sin(a) * rr, zz], 1); N = np.stack([np.cos(a) * nr, np.sin(a) * nr, nz], 1); kr = np.ones(k) if tvar == 'solo' else 1 - np.clip(1 - np.abs(P[:, 0]) / .15, 0, 1)
    f, g = vlnenie(rg, 6, (3.0, 7.0)), vlnenie(rg, 6, (9, 17)); vl = f(P) + .35 * g(P)
    if tvar != 'solo': sp = vlnenie(np.random.default_rng(41), 6, (3.0, 7.0)); vl = vl * kr + sp(np.abs(P) * [0, 1, 1]) * (1 - kr)      # na spoji majú všetky kusy ten istý obrys (súmerný podľa osi), plot je preto súvislý
    return P + N * (vlna * vl)[:, None], N, vl
def olistenie(s, rg, druh, P, N, vl, H):
    """Výhonky s listami dookola a medzi nimi husté listy; líce von a hore. Fotínia má mladé výhonky červené, najviac hore a na slnku."""
    L, W, _, nl, cerv, _ = DRUH[druh]; n = len(P); nv = int(n * .48 / nl); i = rg.permutation(n); a, b = i[:nv], i[nv:nv + int(n * .52)]; m = LIST(druh, .2, .48 if druh == 'vavrin' else .5, .3); mc = LIST('fotinia vyhonok', .10, .45, .3) if cerv else None
    hh = P[:, 2] / H; ton = .42 + .10 * vl + (hh - .5) * .14 + rg.normal(0, .07, n); D = jedn(N[a] * .7 + HORE * .45 + nah(rg, nv) * .55); l = L * rg.uniform(.5, 1.05, nv); e1 = jedn(np.cross(D, nah(rg, nv))); e2 = np.cross(D, e1); f0 = rg.uniform(0, TAU, nv); c = rg.random(nv) < cerv * (.55 + .75 * hh[a]) + .1 * vl[a] if cerv else np.zeros(nv, bool); mlady = (rg.random(nv) < .16) * .3
    for j in range(nl):
        t = j / (nl - 1); u = f0 + j * 2.4; rad = e1 * np.cos(u)[:, None] + e2 * np.sin(u)[:, None]; Q = P[a] - N[a] * L * .45 + D * (l * t)[:, None]; O = D * (.15 + .75 * t) + rad * (1.05 - .3 * t) - HORE * .12; NN = D * .9 - rad * .3 + nah(rg, nv) * .22 + HORE * .25; ll = L * (1.08 - .38 * t) * rg.uniform(.8, 1.15, nv); tn = (ton[a] + t * .18 + mlady + rg.normal(0, .06, nv)).clip(0, 1)
        for w, mm in ((~c, m), (c, mc)):
            if w.any(): listy(s, Q[w], NN[w], ll[w], ll[w] * W / L, mm, tn[w], rg, os_=O[w], zlom=.16, ohyb=.16, obly=L > .05)
    k = len(b); hl = rg.exponential(L * .5, k).clip(0, L * 1.6); ll = L * rg.uniform(.75, 1.2, k); c = rg.random(k) < cerv * (.45 + .6 * hh[b]) if cerv else np.zeros(k, bool)      # vrch a slnečná strana sú červené, dolu ostáva zelený základ (zhora by rovnaká zmes vyšla hnedá)
    for w, mm in ((~c, m), (c, mc)):
        if w.any(): listy(s, (P[b] - N[b] * hl[:, None])[w], (N[b] * .85 + nah(rg, k) * .65 + HORE * .35)[w], ll[w], ll[w] * W / L, mm, (ton[b] - hl / L * .16)[w].clip(0, 1), rg, zlom=.16, ohyb=.16, obly=L > .05)
def zivy_plot(druh, tvar, v, W=1.14, H=1.43):
    rg = np.random.default_rng(8000 + 17 * v + {'usek': 0, 'celo': 300, 'solo': 600}[tvar] + 1000 * sorted(DRUH).index(druh) + int(H * 10)); s = Siet(); L, WL, kryt, _, _, vlna = DRUH[druh]; P, N, vl = povrch(rg, W, H, tvar, vlna * (1.5 if tvar == 'solo' else 1), kryt, L * WL * .68, 2.7 if tvar != 'solo' else 2.25); w = P[:, 2] > .02; olistenie(s, rg, druh, P[w], N[w], vl[w], H); i = min(.2, W * .2); jm = VNUTRO()
    if tvar == 'usek':
        r, z, _, _ = rez(W - 2 * i, H - i); r, z = r[::9], z[::9]; k = len(r); Y = np.concatenate([-r, r[::-1]]); Z = np.concatenate([z, z[::-1]]); V = np.concatenate([np.stack([0 * Y + x, Y, Z], 1) for x in (-.505, .505)]); q = 2 * k; s.pridaj(V, [f for j in range(q - 1) for f in ((j, j + 1, q + j + 1), (j, q + j + 1, q + j))], jm, .3)
        kk = 6; A = np.stack([np.linspace(-.42, .42, kk) + rg.normal(0, .04, kk), rg.normal(0, W * .12, kk), np.full(kk, -.03)], 1); prut(s, A, A + np.stack([rg.normal(0, .06, kk), rg.normal(0, .07, kk), np.full(kk, .4)], 1), .013, KORA())
    else: r, z, _, _ = rez(W - 2 * i, H - i); vreteno(s, lambda t: np.interp(t * H, z, r, right=0) * (1.0 if tvar == 'solo' else .96), H - i, jm)
    return s.mesh('kriky %s %s %d' % (druh, tvar, v))

# ---------------------------------------------------------------- voľné kríky
def okoliky(s, rg, P, N, r, m, n=11, L=.03):                      # plochý okolík drobných kvetov
    k = len(P); e1 = jedn(np.cross(N, [.3, 1, .1])); e2 = np.cross(N, e1)
    for q in range(n): a = q * 2.4 + rg.uniform(0, 1, k); t = math.sqrt((q + .4) / n) * r; listy(s, P + e1 * (np.cos(a) * t)[:, None] + e2 * (np.sin(a) * t)[:, None] - N * (t * t * 1.5)[..., None] if np.ndim(t) else P + e1 * (np.cos(a) * t)[:, None] + e2 * (np.sin(a) * t)[:, None] - N * t * t * 1.5, N + nah(rg, k) * .35, L, L, m, .35 + rg.random(k) * .65, rg, bok=.5, ohyb=.05)
def kvietky(s, rg, P, N, L, m, stred=None, lup=5):                # jednoduchý kvet z lupienkov
    k = len(P); N = jedn(N); e1 = jedn(np.cross(N, [.3, 1, .1])); e2 = np.cross(N, e1); f0 = rg.uniform(0, TAU, k)
    for q in range(lup): a = f0 + q * TAU / lup; o = e1 * np.cos(a)[:, None] + e2 * np.sin(a)[:, None]; listy(s, P, N - o * .15, L, L * .85, m, .3 + rg.random(k) * .6, rg, os_=o + N * .22, bok=.62, ohyb=.12)
    if stred: gula(s, P + N * L * .12, L * .22, stred, 1, .5)
def volny(meno, seme, R, H, kop, rk, n, L, W, mat, vyh=30, vd=(.1, .22), kv=None, spodok=.015):
    """Voľný krík z viacerých chumáčov s prerastenými výhonkami. kv = (druh kvetu, počet, veľkosť, farba)."""
    rg = np.random.default_rng(seme); s = Siet(); m = LIST(mat); C, rr = laloky(rg, R, H, kop, rk); chumace(s, rg, C, rr, n, L, W, m, jadro=False, spodok=spodok); gula(s, C, rr * .72, VNUTRO(), 1, .3)
    i = rg.integers(kop, size=vyh); d = jedn(nah(rg, vyh) * [.85, .85, .3] + HORE * .8); A = C[i] + d * (rr[i] * .8)[:, None]; dl = rg.uniform(*vd, vyh); prut(s, A, A + d * dl[:, None], .0028, KORA())
    for j in range(8): t = .2 + j / 9; listy(s, A + d * (dl * t)[:, None], nah(rg, vyh) * .7 + HORE * .7, L * .8, W * .8, m, .62 + rg.random(vyh) * .38, rg)
    if kv:
        dr, nk, vel, far = kv; P, N = vrsok(rg, C, rr, nk, H * .3); P = P + N * L * .35
        if dr == 'okolik': okoliky(s, rg, P, jedn(N + HORE * .5), vel, KV(far), 12, vel * .55)
        else: kvietky(s, rg, P, N + HORE * .3, vel, KV(far), K.plain('stred kvetu', '#e2b431', .8, 0, .1))
    k = min(kop, 8); A = np.zeros((k, 3)); A[:, :2] = rg.normal(0, R * .1, (k, 2)); prut(s, A, C[:k] * .8, .011, KORA()); return s.mesh('kriky %s %d' % (meno, seme))
def vtaci_zob(v):
    """Zlatý vtáčí zob: nízky vzpriamený krík, mladé výhonky citrónové."""
    rg = np.random.default_rng(8800 + v); s = Siet(); m = LIST('zob', .35, .5, .25); R, H = .34, .66; C, rr = laloky(rg, R, H * .86, 9, .14); chumace(s, rg, C, rr, 1500, .04, .023, m, jadro=False); gula(s, C, rr * .66, K.plain('vnutro zlatej', '#4a4c16', .95, 0, .05), 1, .3); k = 46; a = rg.uniform(0, TAU, k); q = np.sqrt(rg.random(k)) * R * .8; A = np.stack([np.cos(a) * q, np.sin(a) * q, H * (.62 - .3 * (q / R) ** 2)], 1); d = jedn(A * [1, 1, 0] * 1.3 + nah(rg, k) * .22 + HORE * .75); dl = rg.uniform(.1, .24, k); prut(s, A, A + d * dl[:, None], .002, m, .3)
    for j in range(9): t = .1 + j / 9; b = nah(rg, k); listy(s, A + d * (dl * t)[:, None], b * .7 + HORE * .6, .038 * (1.1 - .35 * t), .021, m, (.5 + t * .4 + rg.normal(0, .1, k)).clip(0, 1), rg, os_=b + d * .7)
    return s.mesh('kriky vtaci zob %d' % v)
VOLNE = {'tavolnik': lambda v: volny('tavolnik', 8900 + v, .44, .86, 12, .205, 2500, .038, .021, 'tavolnik', 26, (.08, .18), ('okolik', (30, 26, 22)[v % 3], .036, ('biela', 'ruzova', 'biela')[v % 3])),
         'breh': lambda v: volny('breh', 9000 + v, .85, 1.25, 13, .34, (3000, 2700, 3900, 2800)[v % 4], (.085, .1, .075, .095)[v % 4], (.045, .052, .032, .055)[v % 4], ('breh0', 'breh1', 'breh2', 'breh1')[v % 4], 60, (.16, .4), ('okolik', 26, .075, 'biela') if v % 4 == 3 else None)}
def slivka(v):
    """Malý červenolistý stromček: krátky kmeň a riedka oblá koruna, polomer .8, výška 1,7."""
    rg = np.random.default_rng(8950 + v); s = Siet(); C, rr = laloky(rg, .74, 1.2, 12, .3); C = C + [0, 0, .45]; chumace(s, rg, C, rr, 2600, .068, .042, LIST('slivka', .35, .5, .3), jadro=False, spodok=.35); gula(s, C, rr * .6, K.plain('vnutro slivky', '#200d12', .95, 0, .05), 1, .3); prut(s, [(0, 0, -.03)], [(0, 0, .7)], .03, KORA()); prut(s, np.tile([0, 0, .5], (9, 1)), C[:9], .012, KORA()); return s.mesh('kriky slivka %d' % v)
def korunka(v, druh='krusp', kv=None):
    """Guľatá strihaná koruna v črepníku na kmienku, polomer 1 (mierku dá K.body), kv = farba kvietkov."""
    rg = np.random.default_rng(9100 + v); s = Siet(); n = 1500; d = nah(rg, n); f = vlnenie(rg, 6, (2, 5)); P = d * (1 + .05 * f(d) - rg.exponential(.05, n).clip(0, .25))[:, None]; L = .17; listy(s, P, d * .8 + nah(rg, n) * .7 + HORE * .4, L * rg.uniform(.7, 1.2, n), L * .6, LIST(druh), (.45 + .12 * f(d) + rg.normal(0, .12, n) + d[:, 2] * .14).clip(0, 1), rg); gula(s, [(0, 0, 0)], .8, VNUTRO(), 2, .3)
    if kv: k = 34; a = np.arange(k) * 2.4; z = 1 - (np.arange(k) + .5) / k * 1.55; q = np.sqrt(1 - z * z); D = jedn(np.stack([np.cos(a) * q, np.sin(a) * q, z], 1) + nah(rg, k) * .12); kvietky(s, rg, D * 1.05, D, .115, KV(kv)); kvietky(s, rg, D * 1.07, D + nah(rg, k) * .2, .07, KV(kv))
    return s.mesh('kriky korunka %d' % v)
def misa(v):
    """Letničky do hriadky alebo črepníka: vankúš listov posiaty kvetmi, polomer .24, výška .26."""
    rg = np.random.default_rng(9200 + v); s = Siet(); n = 420; a = rg.uniform(0, TAU, n); q = np.sqrt(rg.random(n)); f = lambda q: .24 * np.sqrt(1 - .8 * q ** 2); P = np.stack([np.cos(a) * q * .23, np.sin(a) * q * .23, f(q) * rg.uniform(.45, 1, n)], 1); listy(s, P, P * 2 + nah(rg, n) * .6 + HORE * .7, .045, .036, LIST('krusp'), rg.random(n), rg); k = 40; a = np.arange(k) * 2.4; q = np.sqrt((np.arange(k) + .5) / k); Q = np.stack([np.cos(a) * q * .24, np.sin(a) * q * .24, f(q) + .02], 1) + nah(rg, k) * .012; far = ('ruzova', 'biela', 'fialova', 'cervena')[v % 4]
    kvietky(s, rg, Q, Q * [2, 2, 1] + nah(rg, k) * .25 + HORE * .3, .027, KV(far), K.plain('stred kvetu', '#e2b431', .8, 0, .1)); return s.mesh('kriky misa %d' % v)

# ---------------------------------------------------------------- trávy a byliny
def travina(v):
    """Vysoká tráva na breh: trs previsnutých stebiel, polomer .4, výška .8; každý štvrtý s klasmi."""
    rg = np.random.default_rng(9300 + v); s = Siet(); n = 150; a = rg.uniform(0, TAU, n); P = np.stack([np.cos(a), np.sin(a), 0 * a - .1], 1) * [1, 1, 0] * (rg.random(n) ** .6 * .15)[:, None] - [0, 0, .04]; m = LIST('travina', .38, .5, .25); steblo(s, P, a + rg.normal(0, .5, n), 1.18 * rg.uniform(.45, 1, n), .46 * rg.uniform(.25, 1.1, n), .012, m, rg.random(n), rg, 4, .42)
    if v % 4 == 3: k = 12; a = rg.uniform(0, TAU, k); A = np.zeros((k, 3)); B = np.stack([np.cos(a) * .2, np.sin(a) * .2, rg.uniform(.8, 1.02, k)], 1); prut(s, A, B, .0018, m, .8); [listy(s, B - jedn(B) * .016 * j, nah(rg, k), .035, .008, kvet('klas zeleny', '#8f9f5a', '#b5bf7e', '#d8dba6'), rg.random(k), rg, os_=nah(rg, k) * .4 + HORE) for j in range(7)]
    return s.mesh('kriky travina %d' % v)
def bylina(v):
    """Nízke širokolisté byliny: vankúš svetlých listov, polomer .36, výška .34."""
    rg = np.random.default_rng(9400 + v); s = Siet(); n = 230; L = (.085, .11, .065)[v % 3]; a = rg.uniform(0, TAU, n); q = np.sqrt(rg.random(n)); P = np.stack([np.cos(a) * q * .32, np.sin(a) * q * .32, (.32 - .2 * q ** 2) * rg.uniform(.3, 1, n)], 1); listy(s, P, nah(rg, n) * .5 + HORE + P * [1, 1, 0], L * rg.uniform(.7, 1.2, n), L * .62, LIST('bylina', .35), (.35 + P[:, 2] + rg.normal(0, .15, n)).clip(0, 1), rg, os_=P * [3, 3, .3] + nah(rg, n) * .5, obly=True); return s.mesh('kriky bylina %d' % v)
def vrbica(v):
    """Vrbica pri vode: ružovofialové klasy nad úzkym lístím, výška 1 m."""
    rg = np.random.default_rng(9500 + v); s = Siet(); k = 13; a = rg.uniform(0, TAU, k); q = np.sqrt(rg.random(k)); A = np.stack([np.cos(a) * q * .1, np.sin(a) * q * .1, 0 * a - .03], 1); B = np.stack([np.cos(a) * q * .3, np.sin(a) * q * .3, rg.uniform(.68, 1.05, k)], 1); m = LIST('bylina', .35); prut(s, A, B, .0035, m, .3); o = jedn(B - A); Lk = rg.uniform(.2, .34, k); mk = KV('vrbica')
    for j in range(13): t = .12 + j * .045; b = rg.uniform(0, TAU, k); [listy(s, A + (B - A) * t, HORE + nah(rg, k) * .3, .085 * (1.2 - t), .017, m, .3 + rg.random(k) * .5, rg, os_=np.stack([np.cos(b + z), np.sin(b + z), 0 * b + .4], 1)) for z in (0, math.pi)]
    for j in range(16): t = j / 16; b = nah(rg, k); listy(s, B - o * (Lk * (1 - t) - .03)[:, None], b, .03 * (1.15 - t * .7), .024 * (1.15 - t * .7), mk, rg.random(k), rg, os_=b + o * .2); b = nah(rg, k); listy(s, B - o * (Lk * (1 - t) - .03)[:, None], b, .028 * (1.15 - t * .7), .022, mk, rg.random(k), rg, os_=b + o * .2)
    return s.mesh('kriky vrbica %d' % v)
def kosatec(v):
    """Žltý kosatec pri vode: mečovité listy a niekoľko kvetov, výška .85."""
    rg = np.random.default_rng(9600 + v); s = Siet(); n = 44; a = rg.uniform(0, TAU, n); P = np.stack([np.cos(a), np.sin(a), 0 * a], 1) * (np.sqrt(rg.random(n)) * .16)[:, None]; m = LIST('breh1', .3); steblo(s, P - [0, 0, .05], a + rg.normal(0, .5, n), rg.uniform(.5, .9, n), rg.uniform(.04, .26, n), .026, m, rg.random(n), rg, 4, .12, .55); k = 6; a = rg.uniform(0, TAU, k); B = np.stack([np.cos(a) * .14, np.sin(a) * .14, rg.uniform(.68, .88, k)], 1); prut(s, B * [.3, .3, 0], B, .004, m, .4); mk = KV('zlta')
    for j in range(3): b = a + j * TAU / 3; o = np.stack([np.cos(b), np.sin(b), 0 * b], 1); listy(s, B, HORE * .8 + o * .5, .07, .05, mk, .4 + rg.random(k) * .5, rg, os_=o - HORE * .35, ohyb=.3, bok=.6); b = b + math.pi / 3; o = np.stack([np.cos(b), np.sin(b), 0 * b], 1); listy(s, B, o, .05, .026, mk, .6 + rg.random(k) * .4, rg, os_=o * .4 + HORE)
    return s.mesh('kriky kosatec %d' % v)
def pampa(v):
    """Pampová tráva: fontána úzkych previsnutých listov a krémové metliny, polomer .95, výška 2,2."""
    rg = np.random.default_rng(9700 + v); s = Siet(); n = 520; a = rg.uniform(0, TAU, n); P = np.stack([np.cos(a), np.sin(a), 0 * a], 1) * (rg.random(n) ** .6 * .2)[:, None] - [0, 0, .04]; m = LIST('pampa', .35, .5, .25); u = rg.random(n); steblo(s, P, a + rg.normal(0, .3, n), 1.9 + .8 * u, 1.02 - .62 * u + rg.normal(0, .1, n), .012, m, rg.random(n), rg, 6, .78 - .3 * u, .8)
    k = 12; a = np.arange(k) * 2.4; q = np.sqrt((np.arange(k) + .5) / k); A = np.stack([np.cos(a) * q * .12, np.sin(a) * q * .12, 0 * a], 1); B = np.stack([np.cos(a) * q * .5, np.sin(a) * q * .5, rg.uniform(1.85, 2.25, k) - .25 * q], 1); prut(s, A, B, .005, m, .7); o = jedn(B - A); mk = kvet('metlina pampa', '#cbb58c', '#eadcc0', '#fbf5e6'); hr = jedn(np.stack([np.cos(a), np.sin(a), 0 * a], 1) + nah(rg, k) * .5)
    for j in range(30):
        t = j / 30; sir = math.sin(min(1, (1 - t) * 1.15 + .06) * math.pi * .62) * .125 + .02; C = B - o * (.62 * (1 - t) - .08)[..., None] if np.ndim(t) else B - o * (.62 * (1 - t) - .08) + hr * .06 * t * t
        for z in range(4): b = nah(rg, k); listy(s, C, b, sir * rg.uniform(.8, 1.2, k), .02, mk, rg.random(k), rg, os_=o * 1.0 + b * .55 + hr * .2, ohyb=.35)
    return s.mesh('kriky pampa %d' % v)
