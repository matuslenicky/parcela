# Stromy zo stavebnice (kempy/stavebnica/stromy.py): konáre a listy ako plôšky v skutočnej veľkosti. Prepíše KINDS, plant() a flush(); polohy, výšky a polomery korún v kempe ostávajú presne tie, s ktorými rátajú mapy tieňa.
# Leto: svieži list a na časti stromov drobné kvety (lipy krémové, agáty biele strapce, pár mladých stromov biele alebo ružové). Les na svahu, háje pri rieke a protiľahlý breh sú súvislý porast (objekty 'les …').
import kniznica as K, stromy as ST
ROZ0 = {k_: v_[:2] for k_, v_ in KINDS.items()}                                   # rozmery pôvodných predlôh: z nich vyplýva skutočný polomer koruny, ktorý sa nesmie zmeniť
_flush0 = flush; CIT = [0]; LES_B = []; N_KEMP = len(D['trees']) + 4 + len(D.get('saplings', [])) + len(D.get('dosadba', []))      # prvé volania plant() sú stromy v kempe, potom nasledujú stromy zo skenu
HRAN = [P(p) for p in D['boundary']]
def predloha(druh, v, uroven, kvet, meno):
    """Zdroj inštancie: kmeň, koruna a prípadne kvety zvlášť; skrytý strom v zabery.py si z kolekcie vynechá objekt s príponou ' kmen'."""
    c = bpy.data.collections.new('st ' + meno); C_SRC.children.link(c)
    for me, q in zip(ST.casti(K, druh, v, uroven), (' kmen', ' koruna', ' kvet')):
        if me is None or q == ' kvet' and not kvet: continue
        o = bpy.data.objects.new('st ' + meno + q, me); c.objects.link(o)
        if q == ' kvet': o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = ST.KVET(K, kvet)
    return c
def druh_(druh, v, uroven='blizko', kvet=''):
    v = v % ST.VARIANTY[druh]; meno = '%s%d%s%s' % (druh, v, {'blizko': '', 'okraj': ' okraj', 'les': ' les'}[uroven], ' ' + kvet if kvet else '')
    if meno not in KINDS: KINDS[meno] = (*ST.ROZMER[druh], lambda: predloha(druh, v, uroven, kvet, meno), None)
    return meno
def nah(x, y, k=0): return abs(math.sin(x * 12.9898 + y * 78.233 + k * 37.719) * 43758.5453) % 1      # číslo 0..1 z polohy: nezávisí od poradia ani od kamery
VELKE = [('lipa_v', 0, 'krem'), ('javor_v', 0, ''), ('lipa_v', 1, 'krem'), ('lipa_v', 0, '')]; PORAD = {}
def dalsi(k): PORAD[k] = PORAD.get(k, -1) + 1; return PORAD[k]
def v_kempe(kind, x, y, h, r):
    """Druh, variant a kvety stromu v kempe podľa fotiek a dronu."""
    if kind.startswith('lipa'):
        if r > 6: return VELKE[dalsi('velka') % 4]                               # staré lipy a javory pri recepcii
        if h > 9.5: return [('lipa_v', 1, ''), ('javor_v', 0, ''), ('lipa_v', 0, '')][dalsi('lipa') % 3]
        return [('maly', 1, 'krem'), ('maly', 0, ''), ('maly', 2, 'biela')][dalsi('nizka') % 3]
    if kind == 'maly': i = dalsi('maly'); return 'maly', i % 3, {1: 'biela', 4: 'ruzova'}.get(i, '')
    if kind == 'mlady':
        if h > 8: return 'breza', 0, ''
        if r / h > .32: return 'maly', 1, ''
        i = dalsi('mlady'); return 'stromcek', i % 3, ('ruzova', '', 'biela', '')[i % 4]
    if kind == 'agat': i = dalsi('agat'); return 'agat', i % 2, 'biela' if i in (1, 3) else ''
    if kind == 'topol': return 'topol', 0, ''
    if kind == 'oliva': return 'oliva', 0, 'koral'
    if kind == 'cerveny': return 'cerveny', 0, 'ruzova'
    if kind == 'smrek': return 'smrek_m', dalsi('smrek') % 2, ''
    return {'borovica': 'borovica_v'}.get(kind, kind), dalsi(kind), ''            # platan, hlava, borovica, ihlic, cypris, zlata
def za_plotom(kind, x, y, h, r):
    """Druh stromu zo skenu za plotom; v okolí pár stromov kvitne."""
    q, q2 = nah(x, y), nah(x, y, 1); s = math.hypot(x + 5, y + 5); ur = 'blizko' if s < 105 else 'okraj' if s < 190 else 'les'; kv = '' if q2 > .07 or s > 185 else 'biela' if q2 < .045 else 'ruzova'
    if kind == 'topol': return 'topol', 0, 'blizko' if ur == 'blizko' else 'les', ''
    if ur == 'blizko':                                                            # pri plote tie isté predlohy ako v kempe: podrobné a bez ďalšej pamäte
        if kind == 'smrek': return 'smrek_m', int(q * 2), ur, ''
        if h < 8.5: return 'maly', int(q * 3), ur, kv
        d, v = [('lipa_v', 0), ('agat', 0), ('javor_v', 0), ('agat', 1), ('lipa_v', 1), ('breza', 0)][min(5, int(q * (5.5 if h < 13 else 5)))]; return d, v, ur, 'biela' if d == 'agat' and q2 < .3 else 'krem' if d == 'lipa_v' and q2 < .45 else ''
    if kind == 'smrek': return 'smrek', int(q * 2), ur, ''
    if h < 5.5 or kv and h < 9: return 'maly', 0, ur, kv
    if h > 13.5: d = ('lipa_v', 'javor_v', 'agat', 'buk')[int(q * 4)]; return d, 0, ur, 'biela' if d == 'agat' and q2 < .3 else 'krem' if d == 'lipa_v' and q2 < .4 and ur != 'les' else ''
    return ('lipa', 'javor', 'buk', 'agat', 'jelsa', 'breza')[min(5, int(q * 5.45))], 0, ur, ''
BUDY = [(2352, 1079, 2460, 1166), (2590, 1086, 2715, 1184), (2633, 713, 2689, 1014), (2380, 901, 2525, 961)]      # búdy a prístrešky vo dvore (susedia.py): sken v nich videl strechu ako nízky strom
def plant(kind, x, y, h, r=None, z=None):
    CIT[0] += 1; ot = rd.uniform(0, 6.283)                                        # náhoda sa míňa rovnako ako v pôvodnej plant()
    if z is not None and r is None: LES_B.append((x, y, z, h)); return            # les, háje a protiľahlý breh: postaví ich porast()
    H0, R0 = ROZ0[kind]; s0 = h / H0; r = R0 * (s0 if r is None else min(max(r / R0, s0 * .7), s0 * 1.4))
    if CIT[0] <= N_KEMP or kind in ('platan', 'hlava', 'oliva'): d_, v_, kv = v_kempe(kind, x, y, h, r); ur = 'blizko'
    else:
        if h < 6 and any(a_ - 4 < x * S + OX < c_ + 4 and b_ - 4 < OY - y * S < e_ + 4 for a_, b_, c_, e_ in BUDY): return
        d_, v_, ur, kv = za_plotom(kind, x, y, h, r)
        if K.od_ciary((x, y), HRAN) > 16 and kind != 'topol': r *= 1.27          # ďalej od kempu sa koruny zapoja (sken ich rozdelil na úzke vrcholy); polohy ostávajú
    kd = druh_(d_, v_, ur, kv); H1, R1 = KINDS[kd][:2]; PLANT.setdefault((kd, False), []).append((x, y, z_at(x, y) - .05 if z is None else z, r / R1, h / H1, ot))

# ---------------------------------------------------------------- porast: doplnenie medzier podľa skenu, les na svahu, háje, brehy
def vypln_skenu():
    """Miesta, kde sken ukazuje koruny, ale zoznam stromov ich nepokryl (súvislý les za cestou): x, y, výška, polomer. Výsledok sa ukladá."""
    f = os.path.join(HERE, 'out', 'krasa', 'stromy-vypln-2.npz')
    try: return np.load(f)['a']
    except Exception: pass
    src_ = os.path.join(KEMPY, '_src', slug)
    if not os.path.exists(os.path.join(src_, 'dmp.npy')): print('[foto] stromy: bez skenu, medzery lesa sa nedoplnia'); return np.zeros((0, 4))
    a = np.load(os.path.join(src_, 'dmr.npy')); b = np.load(os.path.join(src_, 'dmp.npy')); n = a.shape[0]; nd = np.nan_to_num(b - a); pd = np.pad(nd, 1, mode='edge'); nd = sum(pd[1 + i:n + 1 + i, 1 + j:n + 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)) / 9
    def maska(pp, roz):
        M_ = np.zeros((n, n), bool); c = np.arange(n) + .5                       # vyplnené mnohouholníky (párne/nepárne), rozšírené o štvorec so stranou roz buniek
        for p in pp:
            q = np.asarray(p, float) / 5; i = np.zeros((n, n), bool)
            for (xa, ya), (xb, yb) in zip(q, np.roll(q, -1, 0)):
                if ya != yb: w = (c > min(ya, yb)) & (c <= max(ya, yb)); i[w] ^= c[None] < (xa + (c[w] - ya) * (xb - xa) / (yb - ya))[:, None]
            M_ |= i
        for os_ in (0, 1): Z = M_.copy(); [np.logical_or(M_, np.roll(Z, s_, os_), out=M_) for s_ in range(-(roz // 2), roz // 2 + 1)]
        return M_
    def roh(b):
        if b.get('pts'): return b['pts']
        t = math.radians(b.get('ang', 0)); w, h = b['w'] / 2, b['d'] / 2; return [[b['c'][0] + x * math.cos(t) - y * math.sin(t), b['c'][1] + x * math.sin(t) + y * math.cos(t)] for x, y in ((-w, -h), (w, -h), (w, h), (-w, h))]
    dom = json.load(open(os.path.join(CAMPDIR, 'context-buildings.json'), encoding='utf-8')); veg = (nd > 3.2) & ~maska([roh(b) for b in dom] + [roh(b) for b in D['buildings']], 9) & ~maska([D['boundary']], 57) & ~RIEKA & (nd < 30)
    kry = np.zeros((n, n), bool); Y, X = np.mgrid[-12:13, -12:13]; R2 = np.hypot(X, Y) * .5
    def kruh(i, j, r): return max(0, i - 12), max(0, j - 12), (R2 < r)[max(0, 12 - i):25 - max(0, i + 13 - n), max(0, 12 - j):25 - max(0, j + 13 - n)]
    def zakry(i, j, r): i0, j0, m = kruh(i, j, r); kry[i0:i0 + m.shape[0], j0:j0 + m.shape[1]] |= m
    for x, y, h, r in OKO['stromy']: zakry(int(y / 5), int(x / 5), min(5.8, float(r) * 1.27) * .92)
    ij = np.argwhere(veg & ~kry); ij = ij[np.argsort(-nd[ij[:, 0], ij[:, 1]], kind='stable')]; V = []
    for i, j in ij:
        if kry[i, j]: continue
        h = float(nd[i, j]); r = min(4.8, max(1.9, h * .31)); i0, j0, m = kruh(i, j, r); okno = veg[i0:i0 + m.shape[0], j0:j0 + m.shape[1]]
        if (okno & m).sum() < .5 * m.sum(): continue
        zakry(i, j, r * .95); V.append((j * 5 + 2.5, i * 5 + 2.5, h * 1.04, r))
    V = np.array(V, np.float32).reshape(-1, 4); os.makedirs(os.path.dirname(f), exist_ok=True); np.savez(f + '.%d.npz' % os.getpid(), a=V); os.replace(f + '.%d.npz' % os.getpid(), f); return V
def vyska_daleko(x, y):
    """Výška vzdialenej siete (30 m mriežka z terrain() v detaily.py), do podrobného terénu výška skenu."""
    x, y = np.asarray(x, float), np.asarray(y, float); zv = lambda x, y: ZG[np.clip(((OY - y * S) / 5).astype(int), 0, NG - 1), np.clip(((x * S + OX) / 5).astype(int), 0, NG - 1)]
    def zf(x, y):
        ex, ey = np.clip(x, -214, 221), np.clip(y, -257, 177); di = np.hypot(x - ex, y - ey); s = -16 + (y - 180) * np.where(y < 180, .436, .12); t = np.clip((x - 70 - .1 * y) / 430, 0, 1); t = t * t * (3 - 2 * t); c = np.where(x < s, np.where(x > s - 260, .44, 2.0), 95 * t + .6); k = np.minimum(1, di / 130); return zv(ex, ey) * (1 - k) + c * k
    u, v = x / 30, y / 30; i, j = np.floor(u), np.floor(v); u, v = u - i, v - j; q = (zf(i * 30, j * 30) * (1 - u) + zf(i * 30 + 30, j * 30) * u) * (1 - v) + (zf(i * 30, j * 30 + 30) * (1 - u) + zf(i * 30 + 30, j * 30 + 30) * u) * v
    return np.where((x > -190) & (x < 215) & (y > -250) & (y < 172), zv(x, y), q)
def siet_bodov(rng, x0, x1, y0, y1, d):
    X, Y = np.meshgrid(np.arange(x0, x1, d), np.arange(y0, y1, d * .87)); X = X + (np.arange(len(X)) % 2)[:, None] * d / 2; return X.ravel() + rng.normal(0, d * .22, X.size), Y.ravel() + rng.normal(0, d * .22, X.size)
# lesná zmes listnatého svahu: (druh, variant, podiel, pomer polomeru k výške, násobok výšky, kvety)
ZMES_P = [('buk', 0, .17, .30, 1.05, ''), ('buk', 1, .13, .29, 1.0, ''), ('javor', 0, .14, .30, 1.0, ''), ('lipa', 1, .13, .30, 1.0, ''), ('jelsa', 0, .10, .27, .92, ''), ('agat', 0, .11, .33, .98, ''), ('agat', 1, .05, .33, .96, 'krem'), ('breza', 0, .05, .22, .95, ''), ('smrek', 0, .05, .19, 1.18, ''), ('smrek', 1, .03, .18, 1.25, ''), ('borovica', 0, .04, .22, 1.1, '')]
def porast():
    if O['tiene']: return                                                         # do kempu z neho tieň nedopadne
    rng = np.random.default_rng(2812); shore = lambda y: -16 + (y - 180) * np.where(y < 180, .436, .12); C = []
    def pridaj(x, y, h, rozp=.17): C.append(np.stack([x, y, np.clip(h * rng.normal(1, rozp, len(x)), 3.2, 25)], 1))
    vlna = lambda x, y: np.sin(x * .021 + 1.3) * np.sin(y * .017 - .4) + .5 * np.sin(x * .043 - y * .031)      # čistinky a výškové vlny porastu
    x, y = siet_bodov(rng, 207, 470, -430, 430, 5.7); w = vlna(x, y); m = w < 1.02 + rng.normal(0, .06, len(x)); pridaj(x[m], y[m], (14.2 + 2.4 * np.sin(x * .05 + y * .03) - 4.5 * np.clip(w - .55, 0, .5) / .5)[m])      # svah, ktorý vidno zo záberov celého kempu
    x, y = siet_bodov(rng, 207, 830, -960, 960, 10.5); m = ((x > 468) | (np.abs(y) > 428)) & (vlna(x, y) < 1.02); pridaj(x[m], y[m], np.full(m.sum(), 21.0), .12)
    for y0, y1 in ((183, 640), (-720, -262)):                                     # háje medzi riekou a svahom a zapojený breh
        x, y = siet_bodov(rng, -300, 206, y0, y1, 5.9); w = np.sin(x * .031 + 2) * np.sin(y * .027) + rng.normal(0, .10, len(x)); m = (x > shore(y) + 46) & (w > .30); pridaj(x[m], y[m], 9.0 + 7.5 * np.clip(w[m] - .28, 0, .6))
        y = np.arange(y0, y1, 3.6) + rng.normal(0, 1.2, len(np.arange(y0, y1, 3.6))); pridaj(shore(y) + rng.uniform(4, 15, len(y)), y, np.full(len(y), 9.5), .28)
    y = rng.uniform(-520, 560, 1500); pridaj(shore(y) - 268 - 60 * rng.uniform(0, 1, len(y)) ** 1.5, y, np.full(len(y), 12.0), .24)                                  # protiľahlý breh
    B = np.array([b[:2] + b[3:] for b in LES_B if not (b[0] >= 205 and abs(b[2] - 1.5) > 1e-6 and b[3] >= 9)], float).reshape(-1, 3); C.append(B)                        # pôvodné osamelé stromy medzi hájmi ostávajú
    A = np.concatenate(C)
    if CESTY_D: q = np.array([(c[0], c[1]) for c in CESTY_D]); A = A[np.array([(np.hypot(q[:, 0] - a[0], q[:, 1] - a[1]) > 11.5).all() for a in A])]
    n = len(A); haj = np.sin(A[:, 0] * .037 + 1) + np.sin(A[:, 1] * .031 + 2) + rng.normal(0, .55, n); vah = np.array([z[2] for z in ZMES_P])[None] * np.where(np.array([z[0] in ('smrek', 'borovica') for z in ZMES_P])[None], np.clip(.35 + 1.1 * (haj[:, None] > 1.15) * 3, .2, 4), 1); vah = np.cumsum(vah / vah.sum(1, keepdims=True), 1); idx = np.minimum((rng.uniform(0, 1, (n, 1)) > vah).sum(1), len(ZMES_P) - 1)
    H = A[:, 2] * np.array([z[4] for z in ZMES_P])[idx]; R = H * np.array([z[3] for z in ZMES_P])[idx] * rng.uniform(.95, 1.25, n); RO = np.array([ST.ROZMER[z[0]] for z in ZMES_P])[idx]; m3 = np.stack([R / RO[:, 1], R / RO[:, 1], H / RO[:, 0]], 1)
    Pz = np.stack([A[:, 0], A[:, 1], vyska_daleko(A[:, 0], A[:, 1]) - .3], 1); rot = np.stack([rng.normal(0, .025, n), rng.normal(0, .025, n), rng.uniform(0, 6.283, n)], 1); zdr = [bpy.data.objects.new('zdroj les %d' % i, ST.casti(K, z[0], z[1], 'les')[1]) for i, z in enumerate(ZMES_P)]
    K.body('les okolo', zdr, Pz, C_PHOTO, rot=rot, idx=idx, mierka3=m3)
    k_ = [i for i, z in enumerate(ZMES_P) if z[5]]; m = np.isin(idx, k_)
    if m.any():                                                                   # kvitnúce agáty v lese
        kv = []
        for i in k_: me = ST.casti(K, ZMES_P[i][0], ZMES_P[i][1], 'les')[2]; o = bpy.data.objects.new('zdroj les kvet %d' % i, me.copy()); o.data.materials[0] = ST.KVET(K, ZMES_P[i][5]); kv.append(o)
        K.body('les kvety', kv, Pz[m], C_PHOTO, rot=rot[m], idx=np.searchsorted(k_, idx[m]), mierka3=m3[m])
    print('[foto] les okolo: %d stromov' % n)
def flush():
    for px_, py_, h, r in vypln_skenu():
        x, y = P((float(px_), float(py_)))
        if any(seg_d((px_, py_), a_, b_) < 150 for a_, b_ in zip(FASADA, FASADA[1:])) or (1300 < px_ < 1650 and 1850 < py_ < 2600): continue
        d_, v_, ur, kv = za_plotom('lipa0', x, y, float(h), float(r)); kd = druh_(d_, v_, ur, kv); H1, R1 = KINDS[kd][:2]; PLANT.setdefault((kd, False), []).append((x, y, z_at(x, y) - .05, float(r) / R1, float(h) / H1, 6.283 * nah(x, y, 3)))
    porast(); _flush0()
