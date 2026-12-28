# Zem kempu Pullmann v detaile kempu Lekno: jeden materiál podľa máp vzdialeností (zem_masky.py) kreslí svieži trávnik, štrk s roztrhaným okrajom, dve koľaje so zeleným pásom,
# asfalt a dlažbu; okolo kempu lúka, hrádza, ulice a dvor. K tomu dlažby s obrubou, bazény s priezračnou vodou, potok, Váh a vzdialené polia.
# Beží po terrain() v detaily.py. Výšky terénu, polohy a rozmery ciest a plôch sa nemenia. Pre travnik.py necháva ZEM (mapy) a zm_z(x, y) (výška zeme).
if 'ZU' not in globals():
    import importlib.util as zm_iu
    def zm_modul(m):
        if m not in sys.modules: s = zm_iu.spec_from_file_location(m, os.path.join(HERE, 'krasa', m + '.py')); q = zm_iu.module_from_spec(s); sys.modules[m] = q; s.loader.exec_module(q)
        return sys.modules[m]
    ZMA = zm_modul('zem_masky'); ZU = zm_modul('zem_uzly')
import kniznica as K
def zm_z(x, y, nad=True):                                     # výška zeme presne ako sieť 'teren foto' (uzly po 1 m); nad = s 2,8 cm trávnika v kempe
    q = ZG[::2, ::2]; w = VON[::2, ::2]; q = q + (.028 * (w < .5) * (q > -.1) if nad else 0); n = q.shape[0]; u = np.clip((np.asarray(x, float) * S + OX - 2.5) / 10, 0, n - 1.001); v = np.clip((OY - np.asarray(y, float) * S - 2.5) / 10, 0, n - 1.001); j, i = u.astype(int), v.astype(int); a, b = u - j, v - i
    return (q[i, j] * (1 - a) + q[i, j + 1] * a) * (1 - b) + (q[i + 1, j] * (1 - a) + q[i + 1, j + 1] * a) * b
def zm_obraz(meno, A):                                        # pole uint8 (riadok 0 = sever) -> obrázok
    h, w = A.shape[:2]; im = bpy.data.images.new(meno, w, h, alpha=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set((A[::-1].astype(np.float32) / 255).ravel()); im.update(); im.pack(); return im
def zm_siet(meno, V, F, mats, kol, mi=None, atr=None, hladko=False):      # sieť z polí; atr = {meno: (n,) alebo (n, 3)}
    me = bpy.data.meshes.new(meno); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F])
    for m in mats: me.materials.append(m)
    if mi is not None: me.polygons.foreach_set('material_index', np.asarray(mi, np.int32))
    for k, v in (atr or {}).items(): v = np.asarray(v, np.float32); me.attributes.new(k, 'FLOAT_VECTOR' if v.ndim == 2 else 'FLOAT', 'POINT').data.foreach_set('vector' if v.ndim == 2 else 'value', v.ravel())
    me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), hladko)); me.update(); o = bpy.data.objects.new(meno, me); kol.objects.link(o); return o
def zm_zmaz(meno):                                            # odstráni objekt, vráti výšku jeho vrchu
    o = bpy.data.objects.get(meno)
    if not o: return None
    z = max((v.co.z for v in o.data.vertices), default=0.0); bpy.data.objects.remove(o, do_unlink=True); return z
def zm_vnutri(k, x, y): q = ZMA.vzorka(ZEM['m'][k], x, y); return q                                      # vzdialenosť v metroch od okraja povrchu k (0 štrk, 1 asfalt, 2 dlažba, 3 os koľají)

class ZmDlazba:
    """Dlaždená plocha s betónovou obrubou 7 cm; súradnice vzoru sú v atribúte 'dl' (metre pozdĺž, naprieč, 1 = obruba)."""
    def __init__(s): s.V, s.F, s.U = [], [], []
    def bod(s, x, y, z, u, v, o=0.0): s.V.append((x, y, z)); s.U.append((u, v, o)); return len(s.V) - 1
    def lem(s, a, b, n, z, sir=.07):                          # úsek okraja a -> b, n = smer von; obruba len tam, kde vonku nie je iný povrch
        q = [(a[0] + b[0]) / 2 + n[0] * .2, (a[1] + b[1]) / 2 + n[1] * .2]; vonku = min(float(zm_vnutri(1, *q)), float(zm_vnutri(2, *q))) > -.03; w = sir if vonku else 0.0; zo = z + (.006 if vonku else 0)
        i = [s.bod(p[0] + n[0] * e, p[1] + n[1] * e, h, 0, 0, 1) for p in (a, b) for e, h in ((0, z), (0, zo), (w, zo), (w, 0))]; s.F += [(i[k], i[k + 4], i[k + 5], i[k + 1]) for k in range(3)]
    def plocha(s, pts, z):
        A = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])); pts = pts if A > 0 else pts[::-1]; e = max(zip(pts, pts[1:] + pts[:1]), key=lambda q: math.dist(*q)); an = math.atan2(e[1][1] - e[0][1], e[1][0] - e[0][0]); c, d = math.cos(an), math.sin(an); s.F.append([s.bod(x, y, z, x * c + y * d, -x * d + y * c) for x, y in pts])
        for a, b in zip(pts, pts[1:] + pts[:1]):
            L_ = math.dist(a, b); n = (b[1] - a[1]) / L_, -(b[0] - a[0]) / L_; k = max(1, round(L_ / .6)); B = [(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k) for i in range(k + 1)]; [s.lem(p, q, n, z) for p, q in zip(B, B[1:])]
    def pas(s, pts, w, z):
        q = ZMA.oblo(pts, 3); C = [q[0]]
        for a, b in zip(q, q[1:]): k = max(1, round(math.dist(a, b) / .5)); C += [(a[0] + (b[0] - a[0]) * (i + 1) / k, a[1] + (b[1] - a[1]) * (i + 1) / k) for i in range(k)]
        l = 0.0; pr = None
        for i, c in enumerate(C):
            a, b = C[max(0, i - 1)], C[min(len(C) - 1, i + 1)]; d = math.dist(a, b); n = (b[1] - a[1]) / d, -(b[0] - a[0]) / d; l += math.dist(C[i - 1], c) if i else 0; r = [(c[0] + n[0] * e, c[1] + n[1] * e) for e in (w / 2, -w / 2)]; t = [s.bod(*r[0], z, l, w / 2), s.bod(*r[1], z, l, -w / 2)]
            if pr: s.F.append((pr[1][1], pr[1][0], t[0], t[1])); s.lem(pr[0][0], r[0], n, z); s.lem(r[1], pr[0][1], (-n[0], -n[1]), z)
            pr = r, t
    def hotovo(s, meno, mat, kol): return zm_siet(meno, s.V, s.F, [mat], kol, atr={'dl': s.U})

def zm_bazen(pl, kol):
    """Bazén: plné teleso, svetlá obruba s presahom a hladina 6 cm pod ňou; dno a steny dopočíta materiál vody."""
    kr = 'pts' not in pl or not pl['pts']; rim = pl.get('rim', .25); zm_zmaz('bazen ' + pl['name'])
    if kr: c, R = P(pl['c']), pl['r'] / S; pts = [(c[0] + math.cos(t) * R, c[1] + math.sin(t) * R) for t in (k * math.pi / 36 for k in range(72))]
    else: pts = [tuple(P(p)) for p in pl['pts']]
    pts = pts if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) > 0 else pts[::-1]; cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts); n = len(pts)
    def posun(o):                                             # obrys posunutý o o metrov von
        E = [((b[1] - a[1]) / math.dist(a, b), -(b[0] - a[0]) / math.dist(a, b)) for a, b in zip(pts, pts[1:] + pts[:1])]; out = []
        for i in range(n): m, k = E[i - 1], E[i]; f = o / max(.3, 1 + m[0] * k[0] + m[1] * k[1]); out.append((pts[i][0] + (m[0] + k[0]) * f, pts[i][1] + (m[1] + k[1]) * f))
        return out
    lem = ZU.novy('bazen lem', lambda nt, V: (ZU.nas(nt, ZU.nas(nt, K.lin('#dedad0'), K.rozsah(nt, K.sum_(nt, V, 1.4, 4, .6), .3, .7, .95, 1.03)), K.rozsah(nt, K.sum_(nt, V, 90, 2), .3, .7, .95, 1.04)), .6, None, .4)); pod = ZU.novy('bazen podesta', lambda nt, V: (ZU.nas(nt, ZU.nas(nt, K.lin('#c4c0b6'), K.rozsah(nt, K.sum_(nt, V, .8, 4, .6), .3, .7, .93, 1.04)), K.rozsah(nt, K.sum_(nt, V, 70, 2), .3, .7, .93, 1.05)), .8, None, .3))
    voda = rim - .06; PR = [([posun(0)[i] + (0.,) for i in range(n)]), [p + (rim - .05,) for p in posun(0)], [p + (rim - .05,) for p in posun(.05)], [p + (rim - .008,) for p in posun(.05)], [p + (rim,) for p in posun(.042)], [p + (rim,) for p in posun(-.292)], [p + (rim - .008,) for p in posun(-.30)], [p + (voda - .02,) for p in posun(-.30)]]
    V = [p for r in PR for p in r]; F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(PR) - 1) for i in range(n)]; zm_siet('bazen ' + pl['name'], V, F, [lem], kol)
    if not kr: A, B = posun(0), posun(.65); zp = .055; V = [p + (zp,) for p in A] + [p + (zp,) for p in B] + [p + (0.,) for p in B]; zm_siet('bazen podesta', V, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)[::-1] for j in range(2) for i in range(n)], [pod], kol)
    I = posun(-.30); hr = [((b[1] - a[1]) / math.dist(a, b), -(b[0] - a[0]) / math.dist(a, b), a) for a, b in zip(I, I[1:] + I[:1])]
    m = ZU.bazen('voda ' + pl['name'], .45, kruh=(cx, cy, R - .30)) if kr else ZU.bazen('voda ' + pl['name'], 1.35, hrany=[(x, y, x * a[0] + y * a[1]) for x, y, a in hr]); zm_siet('bazen %s voda' % pl['name'], [p + (voda,) for p in I], [range(n)], [m], kol)

def zm_potok(kol):
    zm_zmaz('potok'); V, F, T = [], [], []; O_ = (-3.5, -2.4, -1.7, -1.1, -.5, 0., .5, 1.1, 1.7, 2.4, 3.5); k = len(O_)
    for w in D.get('water', []):
        p = [Vector(P(q)) for q in w['pts']]; p = [p[0] + (p[0] - p[1]).normalized() * 6] + p + [p[-1] + (p[-1] - p[-2]).normalized() * 12]; q = [Vector(c) for c in ZMA.oblo([tuple(c) for c in p], 2)]; C = [q[0]]
        for a, b in zip(q, q[1:]): m = max(1, round((b - a).length / .8)); C += [a.lerp(b, (i + 1) / m) for i in range(m)]
        l = 0.0; n0 = len(V)
        for i, c in enumerate(C):
            d = (C[min(len(C) - 1, i + 1)] - C[max(0, i - 1)]).normalized(); l += (c - C[i - 1]).length if i else 0; V += [(c.x + d.y * o, c.y - d.x * o, -1.70) for o in O_]; T += [(o, l, 0) for o in O_]
        F += [(n0 + i * k + j + 1, n0 + i * k + j, n0 + (i + 1) * k + j, n0 + (i + 1) * k + j + 1)[::-1] for i in range(len(C) - 1) for j in range(k - 1)]
    ZU.potok(STREAM); zm_siet('potok', V, F, [STREAM], kol, atr={'tok': T}, hladko=True)
def zm_rieka(breh, kol):
    """Hladina Váhu 6 cm nad plochým dnom terénu: brehová čiara je tam, kde ju pretne svah, preto nie je zubatá."""
    nt, V_, von = ZU.ocisti(RIVER); nt.links.new(ZU.rieka(nt, V_, ZU.atr(nt, 'breh_m')), von); b = breh[::4]; O_ = (3., 1.4, .5, 0., -.6, -1.4, -2.6, -4.5, -7., -11., -18., -30., -50., -80., -120., -170., -230.); V, A = [], []
    for x, y in b: V += [(max(-215.75, x + o), y, .56) for o in O_]; A += [(x - max(-215.75, x + o)) * .917 for o in O_]
    k = len(O_); F = [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(len(b) - 1) for j in range(k - 1) if b[i][0] + O_[j + 1] > -218]
    F = [f for f in F if V[f[0]][0] - V[f[1]][0] > .01 or V[f[3]][0] - V[f[2]][0] > .01]; zm_siet('rieka foto', V, F, [RIVER], kol, atr={'breh_m': A}, hladko=True)
def zm_ciary(os_, kol):                                       # značenie hlavnej cesty tam, kde ju nekreslí susedia.py
    V, F = [], []; q = [Vector(p) for p in os_]; s = 0.0
    def pas(a, b, o, w):
        d = (b - a).normalized(); n = Vector((-d.y, d.x)); i = len(V); B = [a + n * (o - w), a + n * (o + w), b + n * (o + w), b + n * (o - w)]; V.extend((p.x, p.y, float(zm_z(p.x, p.y)) + .035) for p in B); F.append((i + 3, i + 2, i + 1, i))
    for a, b in zip(q, q[1:]):
        L_ = (b - a).length; vid = lambda p: (p.y > 80.5 or p.y < -49.5) and -258 < p.y < 178
        for i in range(max(1, round(L_))):
            k = max(1, round(L_)); p0, p1 = a.lerp(b, i / k), a.lerp(b, (i + 1) / k)
            if vid(p0) and vid(p1): pas(p0, p1, -4.35, .07); pas(p0, p1, 4.35, .07); (s % 9) < 3 and pas(p0, p1, 0, .06)
            s += L_ / k
    if F: zm_siet('ciary hlavna', V, F, [PAINT], kol)

def zm_postav():
    global ZEM
    kol = bpy.data.collections['02 Cesty a plochy']; osm = os.path.join(KEMPY, '_src', slug, 'osm_local.json'); osm = json.load(open(osm, encoding='utf-8')) if os.path.exists(osm) else None
    M = ZMA.vyrob(D, osm, RIEKA, os.path.join(HERE, 'out', 'krasa', 'zem-masky.npz')); ZEM = {'m': [ZMA.metre(M['kemp'], i) for i in range(4)], 'luka': M['ton'][..., 3]}
    for k in ('kemp', 'okolie', 'ton'): ZU.OBR[k] = zm_obraz('zem ' + k, M[k])
    ZU.zem(GRASS_GROUND, 'kemp'); okol = bpy.data.materials.new('foto trava okolie'); ZU.zem(okol, 'okolie'); me = bpy.data.objects['teren foto'].data; me.materials[1] = okol; c = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get('center', c); c = c.reshape(-1, 3)
    me.polygons.foreach_set('material_index', (~((c[:, 0] > ZMA.KX0) & (c[:, 0] < ZMA.KX0 + ZMA.KROZ) & (c[:, 1] < ZMA.KY1) & (c[:, 1] > ZMA.KY1 - ZMA.KROZ))).astype(np.int32)); me.update()
    for a in D.get('areas', []):                              # štrkové plochy a ihrisko maľuje zem, dlažby dostanú vzor a obrubu
        if a['kind'] in ('gravel', 'play'): zm_zmaz('plocha ' + a['name'])
    dl = {q: ZU.novy('dlazba ' + q, lambda nt, V, q=q: (lambda A: ZU.dlazba(nt, A, vzor=q, obruba=ZU.xyz(nt, A)[2]))(ZU.atr(nt, 'dl', 'Vector'))) for q in ('tehla', 'platne')}
    for a in D.get('areas', []):
        if a['kind'] == 'paved': z = zm_zmaz('plocha ' + a['name']); g_ = ZmDlazba(); g_.plocha([tuple(P(p)) for p in a['pts']], z or .05); g_.hotovo('plocha ' + a['name'], dl['tehla'], kol)
    for r_ in D.get('roads', []):
        if r_.get('tracks'): zm_zmaz('cesta ' + r_['name'])
        elif r_['kind'] == 'paved': z = zm_zmaz('cesta ' + r_['name']); g_ = ZmDlazba(); g_.pas([tuple(P(p)) for p in r_['pts']], r_['w'] / S, z or .05); g_.hotovo('cesta ' + r_['name'], dl['platne'], kol)
    for pl in D.get('pools', []): zm_bazen(pl, kol)
    zm_potok(C_PHOTO); zm_rieka(M['breh'], C_PHOTO); zm_ciary(M['hlavna'], C_PHOTO)
    def shore(nt, Y): d = K.mat_op(nt, 'SUBTRACT', Y, 180.0); return K.mat_op(nt, 'ADD', K.mat_op(nt, 'MULTIPLY_ADD', K.mat_op(nt, 'MINIMUM', d, 0.0), .436, -16.0), K.mat_op(nt, 'MULTIPLY', K.mat_op(nt, 'MAXIMUM', d, 0.0), .12))      # ako shore() v detaily.py
    ZU.daleko(DALEKO, shore, (4.0, -40.0, 220.0)); K.MATC['steblo travnik'] = ZU.stebla(); K.MATC['steblo luka'] = ZU.stebla('steblo luka', (2.40, 2.42, 2.8), .45)
zm_postav()
