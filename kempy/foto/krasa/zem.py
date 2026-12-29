# Zem kempu Pullmann v detaile kempu Lekno: jeden materiál podľa máp vzdialeností (zem_masky.py) kreslí svieži trávnik, štrk s roztrhaným okrajom, dve koľaje so zeleným pásom,
# asfalt a dlažbu; okolo kempu lúka, hrádza, ulice a dvor. K tomu dlažby s obrubou, bazény s priezračnou vodou, potok, Váh a vzdialené polia.
# Beží po terrain() v detaily.py. Výšky terénu sa nemenia; cesty a plochy ležia podľa plánu, ale majú plynulé tvary (zem_masky.tvary): zaoblené napojenia, pás kociek medzi asfaltom a štrkom či dlažbou, súvislý obrubník. Pre travnik.py necháva ZEM (mapy) a zm_z(x, y) (výška zeme).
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

def zm_v(A, x, y): return ZMA.vzorka(A, x, y).astype(float)                                             # hodnota mapy kempu v bodoch
def zm_obrysy(F, krok=2):
    """Obrys F = 0 ako čiary bodov v metroch (pochodujúce štvorce, F < 0 je dnu)."""
    A = F[::krok, ::krok]; X = ZMA.KX0 + (np.arange(A.shape[1]) * krok + .5) * ZMA.KROZ / ZMA.KN; Y = ZMA.KY1 - (np.arange(A.shape[0]) * krok + .5) * ZMA.KROZ / ZMA.KN; S = A < 0; n = S[:-1, :-1].astype(int) + S[1:, :-1] + S[:-1, 1:] + S[1:, 1:]; B, sus = {}, {}
    def bod(k):
        if k not in B: v, i, j = k; p, q = float(A[i, j]), float(A[i + v, j + 1 - v]); t = p / (p - q); B[k] = (float(X[j]) + (0 if v else t * float(X[j + 1] - X[j])), float(Y[i]) + (t * float(Y[i + 1] - Y[i]) if v else 0))
        return k
    for i, j in zip(*np.nonzero((n > 0) & (n < 4))):
        e = [bod(k) for k, a, b in (((0, i, j), S[i, j], S[i, j + 1]), ((1, i, j + 1), S[i, j + 1], S[i + 1, j + 1]), ((0, i + 1, j), S[i + 1, j], S[i + 1, j + 1]), ((1, i, j), S[i, j], S[i + 1, j])) if a != b]
        for p, q in zip(e[::2], e[1::2]): sus.setdefault(p, []).append(q); sus.setdefault(q, []).append(p)
    out, bolo = [], set()
    for z in sorted(sus, key=lambda k: len(sus[k])):          # najprv otvorené konce, potom uzavreté obrysy
        if z in bolo: continue
        c = [z]; bolo.add(z)
        while True:
            d = next((q for q in sus[c[-1]] if q not in bolo), None)
            if d is None: break
            c.append(d); bolo.add(d)
        if len(c) > 2 and z in sus[c[-1]]: c.append(z)
        if len(c) > 2: out.append(np.array([B[k] for k in c]))
    return out
def zm_lem(F, volne, profil, meno, mat, kol, sir=.3, skos=.6, dl0=0.0):
    """Lem pozdĺž obrysu F tam, kde platí volne(x, y): súvislé teleso s prierezom profil = [(metre von, výška)], na koncoch plynulo klesne do zeme. Atribút dl = (metre pozdĺž, metre von, 1)."""
    gy, gx = np.gradient(rozm := F.astype(np.float32)); V, Q, U = [], [], []; m = len(profil); zem_ = min(z for _, z in profil)
    for c in zm_obrysy(F):
        c, s = ZMA.prevzorkuj(c, sir); nx, ny = zm_v(gx, c[:, 0], c[:, 1]), -zm_v(gy, c[:, 0], c[:, 1]); d = np.maximum(np.hypot(nx, ny), 1e-9); nx, ny = nx / d, ny / d; ok = volne(c[:, 0] + nx * .22, c[:, 1] + ny * .22)
        hr = np.nonzero(np.diff(np.r_[0, ok.astype(int), 0]))[0]
        for a, b in zip(hr[::2], hr[1::2]):
            if b - a < 4: continue
            cely = b - a == len(ok); t = np.minimum(s[a:b] - s[a], s[b - 1] - s[a:b]); h = np.ones(b - a) if cely else ZMA.ss(t, 0, skos); i0 = len(V)
            for k in range(a, b): V += [(c[k, 0] + nx[k] * o, c[k, 1] + ny[k] * o, zem_ + (z - zem_) * h[k - a]) for o, z in profil]; U += [(s[k] + dl0, o, 1) for o, _ in profil]
            Q += [(i0 + k * m + j, i0 + k * m + j + 1, i0 + (k + 1) * m + j + 1, i0 + (k + 1) * m + j) for k in range(b - a - 1) for j in range(m - 1)]
    if not Q: return
    p, q, r = (np.array(V[i]) for i in Q[len(Q) // 2][:3]); Q = [f[::-1] for f in Q] if np.cross(q - p, r - p)[2] < 0 else Q; o_ = zm_siet(meno, V, Q, [mat], kol, atr={'dl': U}); bm = bmesh.new(); bm.from_mesh(o_.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); up = sum(f.normal.z * f.calc_area() for f in bm.faces)
    if up < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(o_.data); bm.free(); return o_
def zm_dlazby(PR, T, mats, lemy, kol, z=.045):
    """Všetka dlažba kempu ako jedna plocha s oblými kútmi: vzor beží pozdĺž chodníka alebo najdlhšej strany plochy, pri asfalte ustúpi pásu z kociek, inde má betónovú obrubu."""
    F = np.maximum(PR[2], .28 - PR[1]).astype(np.float32); k = 2; A = F[::k, ::k]; m = ZMA.KROZ / ZMA.KN; X = ZMA.KX0 + (np.arange(A.shape[1]) * k + .5) * m; Y = ZMA.KY1 - (np.arange(A.shape[0]) * k + .5) * m; S = A < 0; n = S[:-1, :-1].astype(int) + S[1:, :-1] + S[:-1, 1:] + S[1:, 1:]; POL = []
    for i, j in zip(*np.nonzero(n)):
        r = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; p = []
        for a, b in zip(r, r[1:] + r[:1]):
            fa, fb = float(A[a]), float(A[b])
            if fa < 0: p.append((X[a[1]], Y[a[0]]))
            if (fa < 0) != (fb < 0): t = fa / (fa - fb); p.append((X[a[1]] + t * (X[b[1]] - X[a[1]]), Y[a[0]] + t * (Y[b[0]] - Y[a[0]])))
        if len(p) > 2: POL.append(p)
    C = np.array([np.mean(p, 0) for p in POL]); w = zm_z(C[:, 0], C[:, 1], False) > -.08; POL = [p for p, a in zip(POL, w) if a]; C = C[w]      # v priehlbine pred hrádzou by rovná dlažba visela nad svahom, tam chodník maľuje zem
    vlast = np.full(len(POL), -1); naj = np.full(len(POL), 9e9); pl = []
    for ip, pts in enumerate(T['plochy']):
        P_ = np.array(pts); q = np.roll(P_, -1, 0); e = int(np.argmax(np.hypot(*(q - P_).T))); an = math.atan2(*(q[e] - P_[e])[::-1]); pl.append((math.cos(an), math.sin(an))); vn = np.zeros(len(C), bool); od = np.full(len(C), 9e9)
        for a, b in zip(P_, q):
            d = b - a; t = np.clip(((C - a) @ d) / max(1e-9, d @ d), 0, 1); od = np.minimum(od, np.hypot(*(C - a - t[:, None] * d).T))
            if a[1] != b[1]: vn ^= ((a[1] > C[:, 1]) != (b[1] > C[:, 1])) & (C[:, 0] < (b[0] - a[0]) * (C[:, 1] - a[1]) / (b[1] - a[1]) + a[0])
        od = np.where(vn, -od - 1, od); w = od < naj; vlast[w] = ip; naj[w] = od[w]
    def na_osi(q, B):                                         # poloha bodov voči osi chodníka: (metre pozdĺž, metre naprieč, vzdialenosť)
        a, d = q[:-1], np.diff(q, axis=0); L_ = np.hypot(*d.T); s = np.r_[0, np.cumsum(L_)]; r = B[:, None] - a[None]; t = np.clip((r * d).sum(2) / (L_ ** 2), 0, 1); v = np.hypot(*(r - t[..., None] * d).transpose(2, 0, 1)); i = v.argmin(1); o = np.arange(len(B)); return s[i] + t[o, i] * L_[i], (d[i, 0] * r[o, i, 1] - d[i, 1] * r[o, i, 0]) / L_[i], v[o, i]
    for ic, (q, w_) in enumerate(T['cesty']): _, _, v = na_osi(q, C); od = v - float(np.min(w_)) / 2; w = od < naj; vlast[w] = len(pl) + ic; naj[w] = od[w]
    V = [(x, y, z) for p in POL for x, y in p]; W = np.repeat(vlast, [len(p) for p in POL]); B = np.array(V)[:, :2]; U = np.zeros((len(V), 3)); Q, i = [], 0
    for p in POL: Q.append(tuple(range(i, i + len(p)))); i += len(p)
    for ip, (c, s) in enumerate(pl): w = W == ip; U[w, 0], U[w, 1] = B[w, 0] * c + B[w, 1] * s, -B[w, 0] * s + B[w, 1] * c
    for ic, (q, _) in enumerate(T['cesty']):
        w = W == len(pl) + ic
        if w.any(): U[w, 0], U[w, 1], _ = na_osi(q, B[w])
    zm_siet('dlazby', V, Q, mats, kol, mi=(vlast >= len(pl)).astype(int), atr={'dl': U}); asf = PR[1].astype(np.float32)
    zm_lem(F, lambda x, y: (zm_v(asf, x, y) > .55) & (zm_z(x, y, False) > -.08), [(0, z), (0, z + .006), (.06, z + .006), (.07, z), (.07, .0)], 'dlazby obruba', lemy, kol, skos=.01); zm_lem(F, lambda x, y: (zm_v(asf, x, y) <= .55) & (zm_z(x, y, False) > -.08), [(0, z), (.004, .0)], 'dlazby hrana', lemy, kol, skos=.01)
def zm_obrubniky(PR, T, mat, kol):
    """Nízky nájazdový obrubník pozdĺž asfaltu, len kde za ním je tráva; pri štrku a dlažbe je pás kociek v rovine (maľuje ho zem)."""
    asf, ost = PR[1].astype(np.float32), np.minimum(np.minimum(PR[0], PR[2]), PR[3] - 1.35).astype(np.float32); MK = ZMA.Mapa(ZMA.KX0, ZMA.KY1, ZMA.KROZ / ZMA.KN, ZMA.KN, ZMA.KN); h = MK.prazdna(); MK.poly(h, T['kemp'])
    zm_lem(np.maximum(asf, h + .3), lambda x, y: (zm_v(ost, x, y) > .3) & (zm_v(h, x, y) < -.75), [(-.004, .02), (.0, .066), (.014, .078), (.10, .078), (.112, .068), (.115, .02)], 'obrubniky', mat, kol)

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
    k = len(O_); F = [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(len(b) - 1) for j in range(k - 1)]      # stĺpce za okrajom mapy sú pritlačené na jej hranu; vynechať ich nemožno, ostala by v hladine diera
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
    T = ZMA.tvary(D, osm); ZMA.KON = ZMA.koniec(T); ZU.zem(GRASS_GROUND, 'kemp'); okol = bpy.data.materials.new('foto trava okolie'); ZU.zem(okol, 'okolie'); me = bpy.data.objects['teren foto'].data; me.materials[1] = okol; c = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get('center', c); c = c.reshape(-1, 3)
    me.polygons.foreach_set('material_index', (~((c[:, 0] > ZMA.KX0) & (c[:, 0] < ZMA.KX0 + ZMA.KROZ) & (c[:, 1] < ZMA.KY1) & (c[:, 1] > ZMA.KY1 - ZMA.KROZ))).astype(np.int32)); me.update()
    PR = [M['presne'][..., i] for i in range(4)]
    for a in D.get('areas', []):                              # asfalt, štrk a ihrisko maľuje zem podľa plynulých máp, dlažby sú jedna spoločná sieť so vzorom a obrubou
        if a['kind'] in ('gravel', 'play', 'asphalt', 'paved'): zm_zmaz('plocha ' + a['name'])
    for r_ in D.get('roads', []): zm_zmaz('cesta ' + r_['name'])
    dl = {q: ZU.novy('dlazba ' + q, lambda nt, V, q=q: (lambda A: ZU.dlazba(nt, A, vzor=q, obruba=ZU.xyz(nt, A)[2]))(ZU.atr(nt, 'dl', 'Vector'))) for q in ('tehla', 'platne')}
    lem = ZU.novy('obrubnik', lambda nt, V: ZU.obrubnik(nt, V, ZU.atr(nt, 'dl', 'Vector'))); zm_dlazby(PR, T, [dl['tehla'], dl['platne']], lem, kol); zm_obrubniky(PR, T, lem, kol)
    for pl in D.get('pools', []): zm_bazen(pl, kol)
    zm_potok(C_PHOTO); zm_rieka(M['breh'], C_PHOTO); zm_ciary(M['hlavna'], C_PHOTO)
    def shore(nt, Y): d = K.mat_op(nt, 'SUBTRACT', Y, 180.0); return K.mat_op(nt, 'ADD', K.mat_op(nt, 'MULTIPLY_ADD', K.mat_op(nt, 'MINIMUM', d, 0.0), .436, -16.0), K.mat_op(nt, 'MULTIPLY', K.mat_op(nt, 'MAXIMUM', d, 0.0), .12))      # ako shore() v detaily.py
    ZU.daleko(DALEKO, shore, (4.0, -40.0, 220.0)); K.MATC['steblo travnik'] = ZU.stebla(); K.MATC['steblo luka'] = ZU.stebla('steblo luka', (2.40, 2.42, 2.8), .45)
zm_postav()
