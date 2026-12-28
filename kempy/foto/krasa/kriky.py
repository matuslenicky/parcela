# Kríky, živé ploty, tuje, okrasné trávy, záhony a brehy potoka: kreslí KRIKY, D['shrubs'], D['hedges'], TRSY a D['columns'] predlohami zo stavebnice
# (stavebnica/kroviny.py, zelen.py). Polohy, výšky a šírky sú z dát; rad kríkov, ktoré sa dotýkajú, sa kreslí ako súvislý živý plot, osamelé kríky ostávajú osamelé.
# Kvety len tam, kde kemp záhony a črepníky naozaj má, a pri päte plotov mimo miest. Všetko sú inštancie (K.body), náhoda má vlastné semeno, na kameru sa nič neviaže.
import kniznica as KNZ, kroviny as KRV, zelen as ZEL
from mathutils.bvhtree import BVHTree
KRIKY_ZAHONY = []                                                # (x0, y0, x1, y1, polomer) mulčovaných záhonov: kto kreslí trávnik, môže ich vynechať (zelen.od_zahonov)
KRIKY_STLPY = {}                                                 # vysoké tuje pre tiene.py (strop výšky do danej hodiny): meno -> (polohy, výšky, polomery, mierky)
def kriky_postav():
    rg = np.random.default_rng(2812); TAU = 2 * math.pi; poc = {}
    def sad(meno, predlohy, Q, rot=None, m3=None, idx=None):     # Q = (n, 3); predlohy = hotové siete
        n = len(Q)
        if not n: return None
        zd = [bpy.data.objects.new(me.name, me) for me in predlohy]; o = KNZ.body('kriky ' + meno, zd, Q, C_PHOTO, rot=rg.uniform(0, TAU, n) if rot is None else rot, idx=rg.integers(0, len(zd), n) if idx is None else idx, mierka3=np.ones((n, 3)) if m3 is None else m3); ZEL.uprac(zd)
        poc[meno] = n; KRIKY_TROJ.append(sum(len(me.polygons) for me in predlohy)); return o
    # výška zeme priamo zo siete terénu (stĺpce výšok z_at sú po pol metri a na svahu by rastliny lietali)
    ter = bpy.data.objects.get('teren foto'); BV = None
    if ter: b_ = bmesh.new(); b_.from_mesh(ter.data); BV = BVHTree.FromBMesh(b_); b_.free()
    def zem(x, y): h = BV.ray_cast(Vector((x, y, 60)), Vector((0, 0, -1)))[0] if BV else None; return h.z if h else z_at(x, y) + .028
    def naz(X, Y): return np.array([zem(float(x), float(y)) for x, y in zip(X, Y)])
    # kde sa nesmie: miesta hostí, cesty, plochy, budovy
    def obrys_miesta(p): c = P(p['c']); a = -math.radians(p['ang']); w, h = p['w'] / S / 2, p['h'] / S / 2; return [(c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a)) for x, y in ((-w, -h), (w, -h), (w, h), (-w, h))]
    q = bpy.data.objects.get('potok')
    if q and not bpy.data.objects.get('teren hladina'): q.name = 'teren hladina'      # pod týmto menom ju svetlo.py pozná ako vodu: slnko na nej nerobí prepálený biely odlesk
    MIESTA = [obrys_miesta(p) for p in D['parcels']]; VODA = [[Vector(P(p)) for p in w['pts']] for w in D.get('water', [])]
    def pri_vode(x, y): return min((near_line((x, y), [tuple(v) for v in q]) for q in VODA), default=99.0)
    def volno(x, y, r=.2, miesta=True):
        for q in ((x, y), (x + r, y), (x - r, y), (x, y + r), (x, y - r)):
            if miesta and any(in_poly(q, m) for m in MIESTA) or any(in_poly(q, h) for h in HARDQ) or any(near_line(q, p2) < w2 + .12 for p2, w2, r2 in RD): return False
        return True

    # ------------------------------------------------ rozdelenie dát: (x, y, polomer, výška, farba) na zemi, zvlášť breh, črepníky a korunky na kmienku
    NA_ZEMI = [(*P(s[:2]), s[2] / S, 2.12 * s[2] / S + .05, s[3] if len(s) > 3 else 'g') for s in D.get('shrubs', [])]; BREH, MISY, KORUNKY = [], [], []
    for mt, rad, sy, cc in KRIKY:
        p = mt.to_translation(); dno = p.z - rad * sy * .9
        if cc == 'g' and rad >= .45 and pri_vode(p.x, p.y) < 5.2 and z_at(p.x, p.y) < -.1: BREH.append((p.x, p.y, rad, max(.55, p.z + rad * sy * .9 + .05)))
        elif dno > .8: KORUNKY.append((p.x, p.y, p.z, rad, rad * sy, cc))
        elif p.z > .32 and rad < .36: MISY.append((p.x, p.y, p.z, rad))
        else: NA_ZEMI.append((p.x, p.y, rad, p.z + rad * sy * .9 + .05, cc if cc in 'gry' else 'g'))

    # ------------------------------------------------ rady: susedia, čo sa dotýkajú a idú v jednej čiare, sú jeden plot
    def rady(Q):
        n = len(Q); X = np.array([q[:2] for q in Q]); r = np.array([q[2] for q in Q]); d = np.hypot(*(X[:, None] - X[None]).transpose(2, 0, 1)); sus = [[] for _ in Q]; ot = list(range(n))
        def kor(i):
            while ot[i] != i: i = ot[i]
            return i
        for l, i, j in sorted((d[i, j], i, j) for i in range(n) for j in range(i + 1, n) if d[i, j] <= 1.05 * (r[i] + r[j]) + .02):
            if len(sus[i]) > 1 or len(sus[j]) > 1 or kor(i) == kor(j): continue
            if any(np.dot(X[k] - X[a], X[b] - X[a]) / (d[k, a] * l) > -.75 for a, b in ((i, j), (j, i)) for k in sus[a]): continue
            sus[i].append(j); sus[j].append(i); ot[kor(i)] = kor(j)
        out, bol = [], set()
        for i in sorted(range(n), key=lambda i: (len(sus[i]), i)):
            if i in bol: continue
            c = [i]; bol.add(i)
            while True:
                k = [j for j in sus[c[-1]] if j not in bol]
                if not k: break
                c.append(k[0]); bol.add(k[0])
            out.append(c)
        return out
    PREK = [(*P(h[:2]), .36) for h in D.get('hookups', [])] + [(*P(l[:2]), .3) for l in D.get('lamps', [])]      # skrinky, lampy, stojany vody a značky miest stoja v radoch: plot sa pred nimi preruší
    for t in D.get('things', []):
        p0 = t['parts'][0]
        if p0.get('ball'): continue
        v = p0['r'] if p0.get('r') else max(p0['w'], p0['d']) / 2
        if v < .5: PREK.append((*P(t['at']), v + .04))
    KUSY = {}; PATA = []                                         # druh -> tvar -> (x, y, uhol, mierka x, y, z)
    def pata(q, d, koniec):                                      # kvety pri päte plotu len na slnečnej strane (azimut 215°): v tieni plotu by z výšky boli tmavou škvrnou
        if d[0] * math.sin(math.radians(215)) + d[1] * math.cos(math.radians(215)) > .1 * math.hypot(d[0], d[1]): PATA.append((*q, koniec))
    ROZM = {'vavrin': (1.14, 1.43), 'vavrin vysoky': (1.2, 1.9), 'fotinia': (1.06, 1.34)}
    def plot(body, r, W, H, druh):
        W0, H0 = ROZM[druh]; q = np.array(body, float); u0 = q[0] - q[1]; u1 = q[-1] - q[-2]; q = np.concatenate([[q[0] + u0 / np.hypot(*u0) * r], q, [q[-1] + u1 / np.hypot(*u1) * r]]); l = np.append(0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))); f = lambda s: np.array([np.interp(s, l, q[:, 0]), np.interp(s, l, q[:, 1])])
        zat = []
        for x, y, po in PREK:
            sv = np.linspace(0, l[-1], max(2, int(l[-1] / .05))); dd = np.hypot(np.interp(sv, l, q[:, 0]) - x, np.interp(sv, l, q[:, 1]) - y); i = int(dd.argmin())
            if dd[i] < W / 2 + po - .1: zat.append((sv[i] - po - .08, sv[i] + po + .08))
        useky, a = [], 0.0
        for z0, z1 in sorted(zat):
            if z0 > a: useky.append((a, z0))
            a = max(a, z1)
        if a < l[-1]: useky.append((a, l[-1]))
        K_ = KUSY.setdefault(druh, {'usek': [], 'celo': [], 'solo': []}); vl = lambda p, s, k: 1 + (float(ZEL.hodnotovy(p[0], p[1], 2.7, s)) - .5) * k
        def kus(tvar, p, uhol, mx): K_[tvar].append((*p, uhol, mx, W / W0 * vl(p, 61, .10), H / H0 * vl(p, 62, .09)))
        for a, b in useky:
            d = b - a
            if d < .42: continue
            c = min(W * .48, d / 2 - .1); str_ = d - 2 * c; sm = f(b) - f(a); uh = math.atan2(sm[1], sm[0])
            if d < 1.1: kus('solo', f((a + b) / 2), uh, d / W0); continue
            n = max(1, round(str_ / 1.0)); h = str_ / n; X = np.array([f(a + c + i * h) for i in range(n + 1)]); E = np.diff(X, axis=0); lom = np.zeros(n + 1)
            for i in range(1, n): lom[i] = min(.35, W / 2 * math.tan(math.acos(min(1, float(np.dot(E[i - 1], E[i])) / float(np.hypot(*E[i - 1]) * np.hypot(*E[i])))) / 2))      # v ohybe sa kusy predĺžia do seba, aby sa na vonkajšej strane nerozostúpili
            for i in range(n):
                p0, p1 = X[i], X[i + 1]; e = p1 - p0; ln = float(np.hypot(*e)); uh = math.atan2(e[1], e[0]); kus('usek', (p0 + p1) / 2 + e / ln * (lom[i + 1] - lom[i]) / 2, uh + math.pi * int(rg.integers(0, 2)), ln * 1.02 + lom[i] + lom[i + 1]); no = np.array([-e[1], e[0]]) / ln
                if i == 0: kus('celo', p0, uh + math.pi, c / (W0 / 2)); pata(p0 - e / ln * (c + .2), -e, 1)
                if i == n - 1: kus('celo', p1, uh, c / (W0 / 2)); pata(p1 + e / ln * (c + .2), e, 1)
                for sg in (1, -1): pata((p0 + p1) / 2 + no * sg * (W / 2 + .14) + e * float(rg.uniform(-.3, .3)), no * sg, 0)
    SOLO = {'g': [], 'r': [], 'y': []}
    for cc in 'gr':
        Q = [q for q in NA_ZEMI if q[4] == cc]
        for c in rady(Q):
            if len(c) == 1: SOLO[cc].append(Q[c[0]]); continue
            r = float(np.mean([Q[i][2] for i in c])); plot([Q[i][:2] for i in c], r * .85, 1.75 * r, float(np.mean([Q[i][3] for i in c])), 'vavrin' if cc == 'g' else 'fotinia')
    SOLO['y'] = [q for q in NA_ZEMI if q[4] == 'y']
    TUJ_P = []                                                   # tujový plot na juhu: dva prestriedané rady
    for hg in D.get('hedges', []):
        if hg.get('mat') not in (None, 'hedge') or hg['name'] == 'severný plot': continue
        b = [np.array(P(p)) for p in hg['pts']]; w = hg['w'] / S; h = hg.get('h') or 1.2; casti = [[b[0]]]
        for i in range(1, len(b)):
            casti[-1].append(b[i])
            if i < len(b) - 1:
                e, g_ = b[i] - b[i - 1], b[i + 1] - b[i]
                if np.dot(e, g_) / np.hypot(*e) / np.hypot(*g_) < .8: casti.append([b[i]])
        for c in casti:
            if 'tuje' not in hg['name']: plot(c, 0.0 + w * .35, w, h, 'vavrin vysoky'); continue
            for p0, p1 in zip(c, c[1:]):
                e = p1 - p0; ln = np.hypot(*e); n = max(2, int(ln / .52)); no = np.array([-e[1], e[0]]) / ln
                for i in range(n): p = p0 + e * (i + .5) / n + no * (w / 2 - .5) * (1 if i % 2 else -1) * rg.uniform(.7, 1.05); TUJ_P.append((*p, .5 * rg.uniform(.92, 1.1), h * rg.uniform(.93, 1.05)))
    for druh, K_ in KUSY.items():
        W0, H0 = ROZM[druh]; zak = druh.split()[0]
        for tvar, nv in (('usek', 4 if druh == 'vavrin' else 3), ('celo', 2), ('solo', 1)):
            if K_[tvar]: A = np.array(K_[tvar]); sad('plot %s %s' % (druh, tvar), [KRV.zivy_plot(zak, tvar, v, W0, H0) for v in range(nv)], np.column_stack([A[:, :2], naz(A[:, 0], A[:, 1]) - .015]), rot=A[:, 2], m3=A[:, 3:6])

    # ------------------------------------------------ samostatné kríky
    def solo(meno, predlohy, Q, R0, H0, kr=1.0):
        if Q: A = np.array([q[:4] for q in Q], float); n = len(A); m = A[:, 2] * kr / R0; sad(meno, predlohy, np.column_stack([A[:, :2], naz(A[:, 0], A[:, 1]) - .015]), m3=np.stack([m * rg.uniform(.94, 1.06, n), m * rg.uniform(.94, 1.06, n), A[:, 3] / H0 * rg.uniform(.95, 1.05, n)], 1))
    maly = [q for q in SOLO['g'] if q[2] < .5]; velky = [q for q in SOLO['g'] if q[2] >= .5]
    solo('tavolnik', [KRV.VOLNE['tavolnik'](v) for v in range(3)], maly, .44, .9, 1.05)
    solo('vavrin', [KRV.zivy_plot('vavrin', 'solo', v, 1.4, 1.45) for v in range(3)], velky, .7, 1.45, .95)
    solo('fotinia', [KRV.zivy_plot('fotinia', 'solo', v, 1.0, 1.1) for v in range(2)], [q for q in SOLO['r'] if q[2] < .78], .5, 1.1, .92)
    solo('slivka', [KRV.slivka(v) for v in range(2)], [q for q in SOLO['r'] if q[2] >= .78], .8, 1.72, 1.0)
    solo('vtaci zob', [KRV.vtaci_zob(v) for v in range(4)], SOLO['y'], .34, .66, 1.15)

    # ------------------------------------------------ tuje: kužele výšky a šírky z D['columns'], tujový plot
    for o in [o for o in bpy.data.objects if o.name.startswith('tuje')]: bpy.data.objects.remove(o, do_unlink=True)
    T_ = {}
    for x, y, *hh in D.get('columns', []): h = hh[0] if hh else 3.0; T_.setdefault('mala' if h < 1.35 else 'stredna' if h < 2 else 'velka' if h < 4 else 'vysoka', []).append((*P((x, y)), max(.26, h * .11) + .10, h))
    if TUJ_P: T_['plotova'] = TUJ_P
    for d, Q in T_.items():
        H0, R0, _, nv = KRV.TUJE[d]; A = np.array(Q, float); n = len(A); m3 = np.stack([A[:, 2] / R0, A[:, 2] / R0, A[:, 3] / H0], 1) ; u = rg.uniform(-1, 1, (n, 3)); m3 = m3 * (1 + (u * .04 if d == 'vysoka' else np.stack([u[:, 0] * .13 + u[:, 1] * .03, u[:, 0] * .13 - u[:, 1] * .03, u[:, 2] * .07], 1))); zz = naz(A[:, 0], A[:, 1]) - .02      # každý kužeľ je trochu iný; vysoké držia miery, s ktorými rátajú mapy tieňa
        o = sad('tuja ' + d, [KRV.tuja(d, v) for v in range(nv)], np.column_stack([A[:, :2], zz]), rot=np.stack([rg.normal(0, .012, n), rg.normal(0, .012, n), rg.uniform(0, TAU, n)], 1), m3=m3)
        if d == 'vysoka': KRIKY_STLPY[o.name] = (A[:, :2], A[:, 3], A[:, 2], m3)

    # ------------------------------------------------ trávy a záhony: rozdelenie TRSY
    x0, y1 = P((1562, 1686)); x1, y0 = P((1630, 1766)); PAMPA, LEVAN, ZAHON, KADE, HRIAD, BR_TR = [], [], [], [], [], []
    for mt, rad, hh, kd in TRSY:
        p = mt.to_translation(); q = (p.x, p.y, p.z, rad, hh, kd)
        if kd == 'p': PAMPA.append(q)
        elif p.z > .2: (KADE if hh >= 1.0 else HRIAD).append(q)
        elif x0 < p.x < x1 and y0 < p.y < y1: ZAHON.append(q)
        elif kd == 'l': LEVAN.append(q)
        else: BR_TR.append(q)
    if PAMPA: A = np.array([q[:5] for q in PAMPA]); m = A[:, 3] / .95; sad('pampa', [KRV.pampa(v) for v in range(2)], np.column_stack([A[:, :2], naz(A[:, 0], A[:, 1])]), m3=np.stack([m, m, A[:, 4] / 1.7 * rg.uniform(.92, 1.05, len(A))], 1))
    KV_ = {}                                                     # druh -> (x, y, z, mierka, mierka výšky, predloha)
    def daj(d, x, y, z, m, mz=None, v=None): KV_.setdefault(d, []).append((x, y, z, m, m if mz is None else mz, int(rg.integers(0, 12)) if v is None else v))
    for x, y, z, rad, hh, kd in LEVAN: daj('levandula', x, y, zem(x, y), .82 * rg.uniform(.92, 1.08), .84)
    for x, y, z, rad, hh, kd in KADE: daj('okrasna trava', x, y, z - .02, rad / .62 * 1.05, hh / 1.35)
    # drevené hriadky: letničky, levanduľa a zopár tráv; kríčky v nich sú letničky a zelený krušpán
    for i, (x, y, z, rad, hh, kd) in enumerate(HRIAD): daj(*(('levandula', x, y, z - .02, .62, .8) if i % 2 else ('okrasna trava', x, y, z - .02, .42, hh / 1.35)))
    for i, (x, y, z, rad) in enumerate(MISY):
        if rad >= .28: daj('hortenzia', x, y, z - rad * .85, rad / .62 * 1.05, rad * 2.0 / .95, i % 2)
        else: daj('misa', x, y, z - .15, max(.75, rad / .2), None, i)
    for i, (x, y, z, rx, rz, cc) in enumerate(KORUNKY): daj('korunka cervena' if cc == 'r' else 'korunka', x, y, z, rx * .92, rz * .92, i)
    # záhon medzi terasou a pergolou reštaurácie: výšky v skupinách, medzi nimi trvalky, pod nimi mulč
    def mulc(B, r, spoj):
        for i, a in enumerate(B):
            KRIKY_ZAHONY.append((a[0], a[1], a[0], a[1], r))
            for b in B[i + 1:]:
                if math.hypot(a[0] - b[0], a[1] - b[1]) < spoj and all(volno(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, .22, False) for t in (.25, .5, .75)): KRIKY_ZAHONY.append((a[0], a[1], b[0], b[1], r - .04))
    if ZAHON:
        for i, (x, y, z, rad, hh, kd) in enumerate(sorted(ZAHON, key=lambda q: (round(q[1] / 1.6), q[0]))):
            d = ('hortenzia', 'levandula', 'trvalka', 'ruza', 'levandula', 'trvalka', 'hortenzia', 'trvalka', 'okrasna trava', 'levandula', 'ruza', 'trvalka')[i % 12]; daj(d, x, y, zem(x, y), {'hortenzia': .72, 'levandula': .85, 'ruza': .8, 'trvalka': 1.15, 'okrasna trava': .58}[d] * rg.uniform(.92, 1.08), None, i // 3)
        mulc(ZAHON, .36, 1.25); vyp = [q[:2] for q in ZAHON]
        for a in range(260):
            q0, q1 = (ZAHON[int(k)] for k in rg.integers(0, len(ZAHON), 2)); t = rg.random(); x, y = q0[0] + (q1[0] - q0[0]) * t, q0[1] + (q1[1] - q0[1]) * t
            if math.hypot(q0[0] - q1[0], q0[1] - q1[1]) < 1.25 and min(math.hypot(x - u, y - v) for u, v in vyp) > .3 and volno(x, y, .2, False): vyp.append((x, y)); daj('trvalka', x, y, zem(x, y), rg.uniform(.75, 1.0), None, int(ZEL.hodnotovy(x, y, 1.7, 8) * 4))
    if LEVAN: mulc(LEVAN, .3, 1.2)
    RECE = [q for q in velky if q[1] < -40]                      # vavrínovce pred recepciou: upravený kruh a nízke trvalky
    for x, y, r, h, _ in RECE:
        KRIKY_ZAHONY.append((x, y, x, y, r + .2))
        for k in range(7):
            a = k * TAU / 7 + rg.uniform(-.2, .2); u, v = x + math.cos(a) * (r + .1), y + math.sin(a) * (r + .1)
            if volno(u, v, .15, False): daj('misa', u, v, zem(u, v) - .02, .85, .8, 1 + 2 * (k % 2) if k % 3 else 0)
    # päta plotov: miestami skupinka trvaliek alebo levanduľa, len mimo miest hostí a ciest
    for x, y, koniec in PATA:
        if ZEL.hodnotovy(x, y, 5.5, 77) < (.38 if koniec else .56) or not volno(x, y, .3) or pri_vode(x, y) < 5: continue
        d = 'levandula' if ZEL.hodnotovy(x, y, 9.0, 78) > .55 else 'trvalka'; f_ = int(ZEL.hodnotovy(x, y, 7.0, 79) * 4)
        for k in range(3): daj(d, x + rg.normal(0, .16), y + rg.normal(0, .16), zem(x, y) - .01, (.62 if d == 'levandula' else .72) * rg.uniform(.85, 1.15), None, f_)

    # ------------------------------------------------ brehy potoka: kríky z dát, medzi nimi vysoká tráva, papraď, byliny a pri vode vrbica a kosatce; hladina, mostíky a miesta ostanú voľné
    if BREH:
        A = np.array([(x, y, min(r, max(.45, pri_vode(x, y) - 1.45)), h) for x, y, r, h in BREH]); zz = naz(A[:, 0], A[:, 1]); n = len(A); m = A[:, 2] / .85 * 1.02; str_ = ZEL.hodnotovy(A[:, 0], A[:, 1], 9.0, 5); idx = np.where(str_ > .6, 2, np.where(str_ > .42, 0, 1)); idx[rg.random(n) < .22] = 3
        sad('breh', [KRV.VOLNE['breh'](v) for v in range(4)], np.column_stack([A[:, :2], zz - .08]), m3=np.stack([m, m * rg.uniform(.9, 1.1, n), (A[:, 3] - zz).clip(.5, 1.75) / 1.3], 1), idx=idx)
    BYL = {'travina': [], 'bylina': [], 'paprad': [], 'vrbica': [], 'kosatec': []}
    for x, y, z, rad, hh, kd in BR_TR: BYL['travina'].append((x, y, zem(x, y), rad / .42 * .95, hh / .72))
    OPL = [[P(p) for p in f['pts']] for f in D.get('fences', [])]
    for q in VODA:
        for a_, b_ in zip(q, q[1:]):
            d_ = b_ - a_; L_ = d_.length; u_ = d_ / L_; n_ = Vector((-u_.y, u_.x)); G_ = [(s, o) for s in np.arange(.2, L_, .46) for o in np.arange(-6.2, 6.3, .46)]
            for s, o in G_:
                j1, j2, v1, v2, v3 = rg.uniform(-.2, .2), rg.uniform(-.2, .2), rg.random(), rg.random(), rg.uniform(.8, 1.2); c_ = a_ + u_ * (s + j1) + n_ * (o + j2); h = zem(c_.x, c_.y)
                if not -1.66 < h < -.05 or na_moste(c_) or v1 < .12 or not volno(c_.x, c_.y, .12) or any(near_line(c_, f) < .16 for f in OPL): continue
                t = (h + 1.7) / 1.65; sk = float(ZEL.hodnotovy(c_.x, c_.y, 2.4, 31)); tien = .16 if o > 0 else 0       # papraď skôr v skupinách
                if t < .2 and v2 < .30: d = 'vrbica' if ZEL.hodnotovy(c_.x, c_.y, 3.4, 32) > .52 else 'kosatec' if v2 < .16 else 'travina'
                else: d = 'paprad' if sk > .64 and v2 < .55 else 'bylina' if v2 < .34 + tien else 'travina'
                BYL[d].append((c_.x, c_.y, h, *{'travina': (v3, v3 * (.95 - .35 * t)), 'bylina': (v3 * 1.05, v3 * .95), 'paprad': (v3 * .95, v3 * .9), 'vrbica': (v3, v3 * .9), 'kosatec': (v3, v3 * .95)}[d]))
    for d, f, nv in (('travina', KRV.travina, 6), ('bylina', KRV.bylina, 4), ('paprad', ZEL.paprad, 3), ('vrbica', KRV.vrbica, 2), ('kosatec', KRV.kosatec, 2)):
        if BYL[d]: A = np.array(BYL[d]); sad(d, [f(v) for v in range(nv)], np.column_stack([A[:, :2], A[:, 2] - .04]), m3=np.stack([A[:, 3], A[:, 3], A[:, 4]], 1))

    # ------------------------------------------------ kvety a mulč na scénu
    PR = {'levandula': ([ZEL.krik, 'levandula'], 3), 'hortenzia': ([ZEL.krik, 'hortenzia'], 3), 'ruza': ([ZEL.krik, 'ruza'], 3), 'okrasna trava': ([ZEL.krik, 'trava'], 1), 'trvalka': ([ZEL.trvalka], 4), 'misa': ([KRV.misa], 4)}
    for d, Q in KV_.items():
        A = np.array(Q, float); pr = [PR[d][0][0](*PR[d][0][1:], v) for v in range(PR[d][1])] if d in PR else [KRV.korunka(v, 'krusp', (None, 'biela', 'ruzova')[v]) for v in range(3)] if d == 'korunka' else [KRV.korunka(9, 'slivka')]
        sad(d, pr, A[:, :3], m3=A[:, [3, 3, 4]], idx=A[:, 5].astype(int) % len(pr))
    if KRIKY_ZAHONY:
        me = ZEL.zahon_siet(np.array(KRIKY_ZAHONY)); o = bpy.data.objects.new('kriky zahony', me); C_PHOTO.objects.link(o); o.location.z = .032
    print('[moje] kriky: %d predlôh, %d tis. trojuholníkov, inštancie %s' % (len(poc), sum(KRIKY_TROJ) // 1000, ' '.join('%s=%d' % q for q in poc.items())))
KRIKY_TROJ = []; _st = rd.getstate(); kriky_postav(); rd.setstate(_st)
