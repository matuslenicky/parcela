# Budovy kempu v detaile: vlnité a falcované strechy s odkvapmi, omietky a obklady, zapustené okná so sklom a závesmi, dvere, verandy, prístrešky, bazény, hotel.
# Pôdorysy, výšky a rozmiestnenie okien ostávajú z dát (D['buildings']) a z detaily.py; mení sa len prevedenie. Každý dom stojí pri počiatku a otočí sa ako celok (kresba dosiek).
import stavby as T
from stavby import bx, tram, rur, kv, otvor
import kniznica as K
_st = rd.getstate(); _t0 = time.time()
for o_ in list(bpy.data.objects):                # staré verzie: hranoly z house(), opravy budov, hotel a kreslené mostíky a bazény zo základu
    if o_.name in {'budova ' + b['name'] for b in D['buildings']} | {'opravy budov', 'hotel'}: bpy.data.objects.remove(o_, do_unlink=True)
KB = coll('11 Krasa budovy', C_PHOTO)
BIELA_ = lambda: T.OMIETKA('#f2efe8')
def obrysy_tvrde():                              # spevnené plochy, cesty a miesta v metroch: kam nepatrí štrkový pás okolo domu
    pl = [[P(p) for p in a['pts']] for a in D.get('areas', []) if a.get('pts')]
    for p in D['parcels']:
        c = P(p['c']); a = -math.radians(p['ang']); w, h = p['w'] / S / 2, p['h'] / S / 2; pl.append([(c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a)) for x, y in ((-w, -h), (w, -h), (w, h), (-w, h))])
    return pl, [([P(p) for p in r['pts']], r['w'] / S / 2) for r in D.get('roads', [])]
TVRDE, CESTY_ = obrysy_tvrde()
def v_ploche(q, pl):
    x, y = q; dnu = False
    for (x0, y0), (x1, y1) in zip(pl, pl[1:] + pl[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0: dnu = not dnu
    return dnu
def od_cesty(q):
    o = 99.0
    for pts, hw in CESTY_:
        for a, b in zip(pts, pts[1:]): d = (b[0] - a[0], b[1] - a[1]); t = max(0, min(1, ((q[0] - a[0]) * d[0] + (q[1] - a[1]) * d[1]) / max(1e-9, d[0] ** 2 + d[1] ** 2))); o = min(o, math.hypot(q[0] - a[0] - d[0] * t, q[1] - a[1] - d[1] * t) - hw)
    return o
STRK_PASY = []                                   # štrkové pásy pri stenách (obdĺžniky v metroch scény): trávnik ich môže vynechať
class Dom:
    """Pomôcka domu: miestna sústava pôdorysu, steny 'p' −Y, 'v' +X, 'z' +Y, 'l' −X, prevod bodov plánu, siete g (hrany) a h (hladké)."""
    def __init__(s, b): s.b = b; s.c, s.w, s.d, s.a = footprint(b); s.H = b['height']; s.st = b.get('style') or {}; s.W = T.steny(-s.w / 2, s.w / 2, -s.d / 2, s.d / 2); s.g = T.GBK(); s.h = T.GBK(); s.o = {k: [] for k in 'pvzl'}
    def lok(s, q): x, y = P(q); dx, dy = x - s.c[0], y - s.c[1]; ca, sa = math.cos(s.a), math.sin(s.a); return Vector((dx * ca + dy * sa, -dx * sa + dy * ca, 0))
    def svet(s, x, y): ca, sa = math.cos(s.a), math.sin(s.a); return s.c[0] + x * ca - y * sa, s.c[1] + x * sa + y * ca
    def k(s, q): p = s.lok(q); return min('pvzl', key=lambda k: (s.W[k][0] @ Vector((s.W[k][1] / 2, 0, 0)) - p).length)      # stena obrátená k bodu
    def ks(s, q): p = s.lok(q); return min('pvzl', key=lambda k: abs((s.W[k][0].inverted() @ p).y))                              # stena, na ktorej bod leží
    def na(s, k, q): return (s.W[k][0].inverted() @ s.lok(q)).x                                                            # poloha bodu pozdĺž steny
    def okna(s, k, vyr, w, h, z, lim, dvere=None, **kw):
        """Okná v rovnakých rozostupoch ako v house(); dvere = poradie otvoru, ktorý je dverami."""
        L = s.W[k][1]; n = int((L - .8) // vyr)
        for i in range(max(0, n)):
            t = (i + .5) * L / n
            if i == dvere: s.o[k].append(otvor(t - .525, .03, 1.05, min(2.12, lim) - .03, 'dvere', **kw.get('dv', {})))
            elif min(z + h, lim) - z > .35: s.o[k].append(otvor(t - w / 2, z, w, min(z + h, lim) - z, zaves=(2, 3, 1, 2, 3)[(i * 2 + ord(k)) % 5], **{q: v for q, v in kw.items() if q != 'dv'}))
    def steny(s, H, m, stity=None, izba=None, **kw):
        for k, ML in s.W.items(): T.stena(s.g, ML, H, s.o[k], (m.get(k) or m['*']) if isinstance(m, dict) else m, stit=(stity or {}).get(k), izba=izba or T.IZBA(), **kw)
    def pas(s, sir=.32, m=None):                 # štrkový pás s obrubou popri stenách, len tam, kde je inak tráva
        ob, st = T.BETON('#c9c6bd'), m or T.STRK(); par = Matrix.Identity(4)
        for k, (M, L) in s.W.items():
            n = max(1, round(L / .5)); dl = L / n; ok = []
            for i in range(n): q = M @ Vector(((i + .5) * dl, -sir / 2, 0)); u = s.svet(q.x, q.y); v = M @ Vector(((i + .5) * dl, -sir - .1, 0)); v = s.svet(v.x, v.y); ok.append(not any(v_ploche(u, p) or v_ploche(v, p) for p in TVRDE) and od_cesty(v) > .05)
            i = 0
            while i < n:
                if not ok[i]: i += 1; continue
                j = i
                while j < n and ok[j]: j += 1
                if j - i > 1: x0, x1 = i * dl - (sir if i == 0 else 0), j * dl; bx(s.g, M, x0, x1, -sir, .0, -.05, .04, st); bx(s.g, M, x0, x1, -sir - .05, -sir, -.05, .055, ob); STRK_PASY.append([s.svet(*(M @ Vector((x, y, 0)))[:2]) for x, y in ((x0, -sir - .05), (x1, -sir - .05), (x1, 0), (x0, 0))])
                i = j
    def sedlo(s, eave, over, m, druh, falc=None, hr=.12, cela=None, podhlad=None, krok=0.0, zlab=None, zvody=(.03, .97), hreben=None, odkvap=True):
        """Sedlová strecha nad dlhšou stranou: spodok dosky prechádza výškou odkvapu na stene a výškou H v hrebeni (ako v house())."""
        os_y = s.d > s.w; hx, hy = (s.w / 2, s.d / 2) if os_y else (s.d / 2, s.w / 2); Q = E4_ if os_y else Matrix.Rotation(-math.pi / 2, 4, 'Z'); sk = (s.H - eave) / hx; al = math.atan(sk); ex, ey = hx + over, hy + over; zv = s.H + hr; ce = cela or K.LAK('#3a3431', .45); po = podhlad or T.PODHLAD('#e7e3da', 'y' if os_y else 'x'); g = s.g; hb = hreben or m; V_ = lambda x, y, z: Q @ Vector((x, y, z)); vl = T.PROFIL[druh][1] if druh else .0
        for sg in (-1, 1):
            pl = [V_(0, -ey, 0), V_(sg * ex, -ey, 0), V_(sg * ex, ey, 0), V_(0, ey, 0)]; pl = pl if sg > 0 else pl[::-1]; n = Q.to_3x3() @ Vector((sg * sk, 0, 1)); rov = (-n.x, -n.y, zv); pl = [(p.x, p.y) for p in pl]
            if druh: T.krytina(g if druh == 'trapez' else s.h, V_(sg * (ex + .03), -ey, zv - sk * (ex + .03) + .004), Q.to_3x3() @ Vector((0, 1, 0)), Q.to_3x3() @ Vector((-sg * math.cos(al), 0, math.sin(al))), 2 * ey, (ex + .03) / math.cos(al) - .01, m, druh, krok); T.skrupina(g, pl, rov, hr, ce, po)
            else: T.falcovana(g, pl, rov, falc, hr, .5, ce, po, 3 + sg)
            for yy in (-1, 1):                   # záveterné lišty na štítoch
                a, b = V_(sg * ex, yy * ey, zv - sk * ex), V_(0, yy * ey, zv); u3 = Q.to_3x3() @ Vector((0, yy, 0)); tram(g, a + u3 * .012, b + u3 * .012, .026, hr + .07, ce, dz=-hr / 2 + .02); tram(g, a - u3 * .035, b - u3 * .035, .13, .012, hb, dz=vl + .014)
            tram(g, V_(sg * .105, -ey - .02, zv - sk * .105 + vl + .012), V_(sg * .105, ey + .02, zv - sk * .105 + vl + .012), .23, .012, hb, up=Q.to_3x3() @ Vector((sg * sk, 0, 1)))
            if odkvap: z = zv - sk * ex - .035; a, b = V_(sg * (ex + .006), -ey + .01, z), V_(sg * (ex + .006), ey - .01, z); nn = Q.to_3x3() @ Vector((sg, 0, 0)); T.zlab(s.g, a, b, (nn.x, nn.y), zvody=zvody, stena_o=over, m=zlab)
        s.h.rura([V_(0, -ey - .02, zv + vl + .008), V_(0, ey + .02, zv + vl + .008)], .042, hb, 12); s.zv, s.sk, s.vl, s.Q = zv, sk, vl, Q; return zv
    def na_streche(s, x, y): p = s.Q.inverted() @ Vector((x, y, 0)); return s.zv - s.sk * abs(p.x)
    def hotovo(s, meno=None):
        for g, t in ((s.g, ''), (s.h, ' oble')):
            if not g.empty(): o = T.objekt(g, 'budova ' + (meno or s.b['name']) + t, KB, 40, bool(t)); K.poloz(o, s.c[0], s.c[1], 0, math.degrees(s.a))
E4_ = Matrix.Identity(4); DOMY = {}
def stit_tv(L, eave, H, hr=0): return [(0, eave), (L, eave), (L / 2, H + hr)]      # trojuholník štítu
def pristresok(b, sikmo_=.05, post=None, strecha='#4a4d50', podhlad=None, vzpery=True, lampy=(), sir=.14):
    """Otvorený prístrešok: stĺpy na pätkách presne tam, kde boli, obvodové trámy, krokvy, debnenie, falcovaný plech s čelom a odkvapom."""
    q = Dom(b); g = q.g; w, d, H = q.w, q.d, q.H; ov = q.st.get('over', .45); pc = post or q.st.get('post', '#8f6a45'); dr = T.DREVO(pc) if is_wood(pc) else K.LAK(pc, .42); nx, ny = max(1, round(w / 3.2)), max(1, round(d / 3.2)); pts = set()
    for i in range(nx + 1): pts |= {(round(-w / 2 + w * i / nx, 3), -d / 2), (round(-w / 2 + w * i / nx, 3), d / 2)}
    for j in range(ny + 1): pts |= {(-w / 2, round(-d / 2 + d * j / ny, 3)), (w / 2, round(-d / 2 + d * j / ny, 3))}
    X, Y = w / 2 * .96, d / 2 * .96; zt = H - .16
    for x, y in sorted(pts):
        x, y = x * .96, y * .96; bx(g, E4_, x - sir / 2, x + sir / 2, y - sir / 2, y + sir / 2, .06, zt - .16, dr); bx(g, E4_, x - .06, x + .06, y - .06, y + .06, -.05, .06, T.POZINK()); bx(g, E4_, x - .11, x + .11, y - .11, y + .11, -.05, .02, T.BETON())
        if vzpery and is_wood(pc):
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (dx and abs(abs(y) - Y) < .01 and abs(x + dx * .5) < X) or (dy and abs(abs(x) - X) < .01 and abs(y + dy * .5) < Y): tram(g, (x, y, zt - .62), (x + dx * .46, y + dy * .46, zt - .16), .07, .08, dr)
    for s in (-1, 1): tram(g, (-X - .18, s * Y, zt - .08), (X + .18, s * Y, zt - .08), .1, .16, dr); tram(g, (s * X, -Y - .18, zt - .085), (s * X, Y + .18, zt - .085), .1, .15, dr)
    po_x = w >= d; n = max(2, round((w if po_x else d) / .75))
    for i in range(n + 1): t = -1 + 2 * i / n; tram(g, (t * X, -d / 2 - ov + .05, zt + .035), (t * X, d / 2 + ov - .05, zt + .035), .06, .1, dr) if po_x else tram(g, (-w / 2 - ov + .05, t * Y, zt + .035), (w / 2 + ov - .05, t * Y, zt + .035), .06, .1, dr)
    ex, ey = w / 2 + ov, d / 2 + ov; pl = [(-ex, -ey), (ex, -ey), (ex, ey), (-ex, ey)]; rov = (0, sikmo_ / (2 * ey), H - sikmo_ / 2) if po_x else (sikmo_ / (2 * ex), 0, H - sikmo_ / 2); T.falcovana(g, pl, rov, strecha, .06, .5, K.LAK('#3b3f43', .45), podhlad or K.DOSKY('#b08e66', 'x' if po_x else 'y', .12, .005, .1, .1), 5)
    for s in (-1, 1): tram(g, (-ex - .01, s * (ey + .012), H - .075), (ex + .01, s * (ey + .012), H - .075), .024, .17, K.LAK('#3b3f43', .45)); tram(g, (s * (ex + .012), -ey, H - .075), (s * (ex + .012), ey, H - .075), .024, .17, K.LAK('#3b3f43', .45))
    a, b_, von = ((-ex, -ey - .024, H - sikmo_ / 2 - .05), (ex, -ey - .024, H - sikmo_ / 2 - .05), (0, -1)) if po_x else ((-ex - .024, ey, H - sikmo_ / 2 - .05), (-ex - .024, -ey, H - sikmo_ / 2 - .05), (-1, 0)); T.zlab(g, a, b_, von, zvody=((ov + .02 * w) / (2 * (ex if po_x else ey)),), stena_o=ov + .0, m=K.LAK('#4b5054', .4))
    DOMY[q.b['id']] = q; return q
def veranda(q, k, hl, hz, drevo, strecha, vyr=2.7, podlaha=None, krizom=False, schody=None, dosky=False, podl_m=None):
    """Prístavba pri stene k (ako porch() v detaily.py): stĺpy na vonkajšej hrane, väznica, krokvy, šikmá falcovaná strieška, paluba alebo dlažba."""
    M, L = q.W[k]; g = q.g; dr = T.DREVO(drevo) if is_wood(drevo) else K.LAK(drevo, .42); n = max(2, round(L / vyr) + 1); f = podlaha or 0; V_ = lambda x, y, z: M @ Vector((x, -y, z)); X = [.12 + (L - .24) * i / (n - 1) for i in range(n)]; y1 = hl - .12; zz = hz - .16
    if podlaha:
        if dosky: G2 = T.GBK(); T.paluba(G2, 0, L, -hl, -.03, podlaha, 'x', T.DREVO('#a98159')); g.pripoj(G2, M); q.zoz = getattr(q, 'zoz', []) + [G2]
        else: G2 = T.GBK(); T.platne(G2, 0, L, -hl, -.03, podlaha, .4, .2, 5, podl_m or '#b98a72'); g.pripoj(G2, M); [bx(g, M, a, b, -d_, -c, -.05, podlaha + .004, T.BETON('#d2cfc6')) for a, b, c, d_ in ((-.06, L + .06, hl, hl + .07), (-.06, 0, 0, hl), (L, L + .06, 0, hl))]
    for x in X: bx(g, M, x - .07, x + .07, -y1 - .07, -y1 + .07, f, zz - .16, dr); bx(g, M, x - .085, x + .085, -y1 - .085, -y1 + .085, f - .02, f + .05, T.ANT())
    tram(g, V_(-.1, y1, zz - .08), V_(L + .1, y1, zz - .08), .1, .16, dr); tram(g, V_(0, .04, zz + .1), V_(L, .04, zz + .1), .07, .16, dr)
    for a, b in zip(X, X[1:]): tram(g, V_(a, y1, zz - .6), V_(a + .44, y1, zz - .16), .07, .075, dr); tram(g, V_(b, y1, zz - .6), V_(b - .44, y1, zz - .16), .07, .075, dr)
    m_ = max(2, round(L / .8)); sp = .14
    for i in range(m_ + 1): x = .04 + (L - .08) * i / m_; tram(g, V_(x, hl + .2, hz - .08), V_(x, 0, hz - .08 + sp), .06, .11, dr)
    G2 = T.GBK(); T.falcovana(G2, [(-.18, -hl - .28), (L + .18, -hl - .28), (L + .18, .0), (-.18, .0)], (0, sp / (hl + .28), hz + sp + .035), strecha, .05, .5, K.LAK('#3b3f43', .45), K.DOSKY('#b89468', 'x', .12, .005, .1, .1), 9); g.pripoj(G2, M); w_ = M.to_3x3() @ Vector((0, -1, 0)); T.zlab(g, V_(-.18, hl + .285, hz + .0), V_(L + .18, hl + .285, hz + .0), (w_.x, w_.y), zvody=(.02,), stena_o=.36, m=K.LAK('#4b5054', .4), dole=f)
    if krizom:
        G2 = T.GBK()
        for i, (a, b) in enumerate(zip(X, X[1:])):
            if schody and i in schody: continue
            T.zabradlie(G2, (a + .1, -y1), (b - .1, -y1), f, .95, 9, 'kriz', dr, dr)
        g.pripoj(G2, M)
    return M, L, V_, X
# ---------------------------------------------------------------- jednotlivé domy
def ubytovna(b):
    q = Dom(b); g = q.g; H = q.H; ev = b['eave']; sed, bi, do = K.LAK('#8b9196', .5), K.LAK('#f1f0ea', .3), K.LAK('#2f5490', .38); kw = dict(ram=sed, kridlo=bi, oram=sed, oram_w=.09, n=2, parapet_m=K.LAK('#c3c7c8', .35)); lim = ev - .25; e = 'v'; wn = q.st['win']
    dvp = [(q.ks(t['at']), q.na(q.ks(t['at']), t['at']), t) for t in D['things'] if round(t['parts'][0].get('w') or 0, 2) == 2.2]                                 # dva vchody so schodíkom a strieškou
    for k in 'pzl':
        if k == e: continue
        q.okna(k, wn['every'], wn['w'], wn['h'], wn['sill'], lim, **kw)
        for kk, x, t in dvp:
            if kk == k: q.o[k] = [o for o in q.o[k] if abs(o['x'] + o['w'] / 2 - x) > 1.1] + [otvor(x - .5, .3, 1.0, 2.05, 'dvere', krid=do, ram=bi, oram=sed, oram_w=.08)]
    for p in ((2181, 1590), (2166, 1572), (2151, 1553), (2136, 1534), (2121, 1515), (2105, 1495), (2051, 1427)): x = q.na(e, p); q.o[e].append(otvor(x - .575, 1.0, 1.15, 1.2, zaves=2 + (p[0] // 5) % 2, **kw))
    st = {k: stit_tv(q.W[k][1], ev, H) for k in 'pz'}; q.steny(ev, {'*': T.OMIETKA('#f1eee6'), e: K.LAK('#ecebe6', .55)}, st, sokel_m=T.BETON('#565b5f'), liSta=K.LAK('#4c5a68', .4))
    M, L = q.W[e]; n = int(L / .24)              # od potoka biele panely so zvislými lištami
    for i in range(n):
        x = (i + .5) * L / n; z = .42
        for o in sorted((o for o in q.o[e] if o['x'] - .13 < x < o['x'] + o['w'] + .13), key=lambda o: o['z']): bx(g, M, x - .022, x + .022, -.022, 0, z, o['z'] - .12, K.LAK('#f3f2ee', .5)); z = o['z'] + o['h'] + .12
        bx(g, M, x - .022, x + .022, -.022, 0, z, ev - .02, K.LAK('#f3f2ee', .5))
    q.sedlo(ev, .45, T.PLECH('#dcdfdf', .34), 'vlna', cela=K.LAK('#39332f', .45), podhlad=K.DOSKY('#4a413a', 'y', .14, .005, .08, .08), zvody=(.02, .98), hreben=T.PLECH('#cfd3d4', .34))
    for p in ((2072, 1495), (2114, 1585)):
        v = q.lok(p); T.komin(g, v.x, v.y, q.na_streche(v.x, v.y) - .15, 5.5, .62, .62, diery=2)
    for x, y in ((2.4, -8.6), (-2.7, 3.0), (2.6, 7.8)): T.vetrak(q.h, x, y, q.na_streche(x, y) + .02, .06, .32)
    for k, x, t in dvp:
        M, L = q.W[k]; mo = K.LAK('#2f6fb5', .38); G2 = T.GBK(); T.platne(G2, x - 1.1, x + 1.1, -1.15, -.0, .3, .55, .38, 4, '#cfccc3'); T.platne(G2, x - 1.3, x + 1.3, -1.55, -1.15, .15, .65, .4, 6, '#cfccc3'); g.pripoj(G2, M)      # schodík z dlaždíc
        for s in (-1, 1): bx(g, M, x + s * 1.2 - .03, x + s * 1.2 + .03, -1.48, -1.42, 0, 2.5, mo); tram(g, (x + s * 1.2, -1.45, 2.5), (x + s * 1.2, -.02, 2.62), .05, .06, mo, M=M); tram(g, (x + s * 1.2, -1.45, 2.05), (x + s * .85, -1.45, 2.47), .04, .04, mo, M=M)
        tram(g, (x - 1.28, -1.45, 2.5), (x + 1.28, -1.45, 2.5), .05, .06, mo, M=M); G3 = T.GBK(); T.falcovana(G3, [(x - 1.3, -1.6), (x + 1.3, -1.6), (x + 1.3, -.01), (x - 1.3, -.01)], (0, .075, 2.68), '#8d9296', .05, .43, K.LAK('#4b5054', .4), K.LAK('#e9e7e0', .5), 4); g.pripoj(G3, M); T.lampa_ov(g, M @ TR((x + .85, 0, 2.1)))
    q.pas(); q.hotovo(); DOMY['b1'] = q
FALC_ = lambda c: T.FALC(1, c); mod = lambda c: K.LAK(c, .38)
def bufet(b):
    q = Dom(b); g = q.g; ev = b['eave']; bi, si = K.LAK('#f3f1ea', .35), K.LAK('#7c8a98', .4); k = q.k((2135, 1840)); wn = q.st['win']
    for s in 'pvzl': q.okna(s, wn['every'], wn['w'], wn['h'], wn['sill'], ev - .25, dvere=0 if s == 'p' else None, dv=dict(krid=T.K.LAK('#6a4a34', .45), ram=si, oram=bi, okienko=1), ram=si, kridlo=si, oram=bi, oram_w=.13, n=2, kvety=None)
    fz = .14
    for o in q.o[k]: o['prah'] = .82
    q.steny(ev, T.OMIETKA('#e4dccb'), {s: stit_tv(q.W[s][1], ev, q.H) for s in 'pz'}, sokel_m=T.BETON('#5a5650'), liSta=K.LAK('#8d9094', .4))
    q.sedlo(ev, .45, T.PLECH('#cfd4d4', .36), 'trapez', cela=K.LAK('#7b8287', .45), podhlad=K.DOSKY('#d9d4c8', 'y', .14, .005, .05, .05), hreben=T.PLECH('#c3c8c9', .36))
    M, L, V_, X = veranda(q, k, 2.0, 3.0, '#b0763f', '#4b4e50', 2.7, fz, True, (len(range(9)) // 2,), True)
    s0 = len(X) // 2 - 1 if len(X) > 2 else 0
    x = (X[4] + X[5]) / 2 if len(X) > 5 else L / 2; bx(g, M, x - 1.0, x + 1.0, -2.42, -2.03, -.05, .075, T.DREVO('#a98159'))
    for a, c in zip(X[::2], X[2::2]): T.retaz(g, V_(a, 1.72, 2.62), V_(c, 1.72, 2.62), .22, .5)
    for f in (.2, .5, .8): T.lampa_st(g, M @ TR((L * f, 0, 2.25)))
    o_ = next(o for o in q.o['p'] if o['typ'] == 'dvere'); T.strieska(g, q.W['p'][0] @ TR((o_['x'] + .525, 0, 0)), 1.6, .9, 2.38, FALC_('#4b4e50')); T.lampa_st(g, q.W['p'][0] @ TR((o_['x'] + 1.5, 0, 1.95)))
    for x, y in ((-1.4, -6), (1.5, 4.5)): T.vetrak(q.h, x, y, q.na_streche(x, y) + .02, .07, .35)
    q.pas(.4, T.STRK('#e6e2d8')); q.hotovo(); DOMY['b2'] = q
def sprchy(b):
    q = Dom(b); g = q.g; ev = b['eave']; wn = q.st['win']; bi = K.LAK('#f3f2ec', .3)
    for s in 'pvzl': q.okna(s, wn['every'], wn['w'], wn['h'], wn['sill'], ev - .22, dvere=3 if s == 'p' else None, dv=dict(krid=T.DREVO('#94643a'), ram=T.DREVO('#7d5230'), okienko=2), ram=K.LAK('#6b6f73', .4), sklo=T.SKLO_M(), klucka=0, n=1, f=.05)
    q.steny(ev, T.OMIETKA('#f4efe2'), {s: stit_tv(q.W[s][1], ev, q.H) for s in 'lv'}, sokel_m=T.BETON('#575b5e'))
    q.sedlo(ev, .45, T.PLECH('#ad6a52', .45), 'taska', cela=K.LAK('#4a332a', .45), podhlad=K.DOSKY('#8a6548', 'x', .14, .005, .1, .1), krok=.35, zlab=K.LAK('#6a4a3c', .4), hreben=T.PLECH('#9f5f49', .45))
    o_ = next(o for o in q.o['p'] if o['typ'] == 'dvere'); Mp = q.W['p'][0]; T.lampa_ov(g, Mp @ TR((o_['x'] - .45, 0, 1.9))); bx(g, Mp, o_['x'] - .2, o_['x'] + 1.25, -.7, 0, -.05, .05, T.BETON('#cfccc3'))
    for x, y in ((-3.6, 1.6), (.4, 1.9), (3.9, 1.5), (2.1, -1.8)): T.vetrak(q.h, x, y, q.na_streche(x, y) + .03, .07, .36)
    q.pas(); q.hotovo(); DOMY['b2r'] = q
def restauracia(b):
    q = Dom(b); g = q.g; w, d, H, ev = q.w, q.d, q.H, b['eave']; tm = K.LAK('#34383b', .42); la = K.DOSKY('#b98352', 'vodorovne', .072, .009, .14, .13, 2.6, .55); kv_ = q.k((1537, 1646)); kl = q.k((1690, 1580)); tr = T.DREVO('#a8764a'); wn = dict(every=3.1, w=2.5, h=1.4, sill=.85); lim = ev - .3
    for s in 'pvzl':
        if s == 'z': q.okna(s, wn['every'], wn['w'], wn['h'], wn['sill'], lim, ram=tm, oram=tr, oram_w=.07, ostenie=tr, hl=.12, n=3, parapet_m=tr)
    q.o['v'].append(otvor(q.na('v', (1640, 1470)) - .45, 1.4, .9, .9, ram=tm, oram=tr, oram_w=.07, ostenie=tr, hl=.12, n=1, parapet_m=tr)); a_, b_ = q.na(kl, (1621, 1624)), q.na(kl, (1690, 1502)); L3 = b_ - a_
    for i, (q0, q1) in enumerate(((.28, .51), (.54, .75), (.79, .99))):              # tri zostavy okien k lúke, zapustené v drevených rámoch, pod nimi truhlíky
        x0, x1 = sorted((a_ + L3 * q0, a_ + L3 * q1)); x0, x1 = max(.25, x0), min(q.W[kl][1] - .25, x1); q.o[kl].append(otvor(x0, .95, x1 - x0, 1.7, n=3, ram=tm, oram=tr, oram_w=.09, ostenie=tr, hl=.15, zaves=1, parapet_m=tr, kvety=('#d9536b', '#f0ece2', '#d9536b')[i]))
    Lv = q.W[kv_][1]; q.o[kv_].append(otvor(.4, .05, Lv - .8, 2.5, 'sklo', n=6, ram=tm, ostenie=tr, hl=.1, prah=2.05))
    sk = (H - ev) / d; stz = {'v': [(0, ev), (d, ev), (d, H)], 'l': [(0, ev), (d, ev), (0, H)], 'z': [(0, ev), (w, ev), (w, H), (0, H)]}      # pult: nízka strana −Y, vysoká +Y
    q.steny(ev, la, stz, sokel_m=T.BETON('#5a5e61'), liSta=tm, izba=T.IZBA('#86684a', .16))
    for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)): z = ev + sk * (y + d / 2); bx(g, E4_, x - .055 if x < 0 else x - .025, x + .025 if x < 0 else x + .055, y - .055 if y < 0 else y - .025, y + .025 if y < 0 else y + .055, .38, z, tr)
    ov = .45; ex, ey = w / 2 + ov, d / 2 + ov; hr = .16; c0 = ev + hr + sk * d / 2; pl = [(-ex, -ey), (ex, -ey), (ex, ey), (-ex, ey)]; T.falcovana(g, pl, (0, sk, c0), '#6f665e', hr, .5, tm, K.DOSKY('#a97b50', 'x', .12, .005, .1, .1), 2); zr = lambda y: c0 + sk * y
    for s in (-1, 1): tram(g, (s * (ex + .012), -ey, zr(-ey) - .06), (s * (ex + .012), ey, zr(ey) - .06), .024, .24, tm)
    tram(g, (-ex, ey + .012, zr(ey) - .06), (ex, ey + .012, zr(ey) - .06), .024, .24, tm); T.zlab(g, (-ex, -ey - .006, zr(-ey) - .035), (ex, -ey - .006, zr(-ey) - .035), (0, -1), zvody=(.035, .965) if kv_ != 'p' else (), stena_o=ov, m=tm)
    T.rurka_komin(q.h, w * .22, d * .18, zr(d * .18) - .1, zr(d * .18) + 1.15, .1); T.vetrak(q.h, -w * .12, d * .28, zr(d * .28), .11, .4, tm); kv(g, TR((-w * .3, d * .3, zr(d * .3))), .9, .7, .5, (0, 0, .25), K.LAK('#8f9598', .4)); kv(g, TR((-w * .3, d * .3, zr(d * .3))), .96, .76, .04, (0, 0, .52), T.POZINK())
    M, L, V_, X = veranda(q, kv_, 3.7, 3.3, '#8a6242', '#3f4245', 3.4)
    for a, c in zip(X, X[1:]): T.retaz(g, V_(a, 3.45, 2.95), V_(c, 3.45, 2.95), .28, .5)
    for i in range(3): x = L * (i + .5) / 3; T.retaz(g, V_(x, .3, 3.0), V_(x + .4, 3.4, 2.95), .2, .5)
    s_ = q.na(kv_, (1537, 1646)); u_ = 1                                             # bar s dubovou doskou na verande
    m0, u0, n0, L0 = wall_of(b, (1537, 1646)); ba = Vector(m0) + n0 * 1.0 - u0 * L0 * .22; xb = (M.inverted() @ Vector(((ba.x - q.c[0]) * math.cos(q.a) + (ba.y - q.c[1]) * math.sin(q.a), -(ba.x - q.c[0]) * math.sin(q.a) + (ba.y - q.c[1]) * math.cos(q.a), 0))).x
    bx(g, M, xb - 1.7, xb + 1.7, -1.3, -.7, .02, 1.08, K.DOSKY('#3c4a54', 'zvislo', .11, .006, .06, .05)); du = T.DREVO('#b98a57'); [bx(g, M, xb - 1.8, xb + 1.8, -1.37 + i * .18, -1.37 + i * .18 + .174, 1.08, 1.13, du) for i in range(4)]; rur(g, [M @ Vector((xb - 1.6, -1.36, .22)), M @ Vector((xb + 1.6, -1.36, .22))], .02, T.NEREZ())
    for i in range(4): x = xb - 1.25 + i * .82; T_ = M @ TR((x, -1.72, 0)); q.h.cyl(T_ @ TR((0, 0, .75)), .165, .165, .045, 24, du); q.h.cyl(T_ @ TR((0, 0, .38)), .022, .022, .7, 10, tm); q.h.cyl(T_ @ TR((0, 0, .015)), .19, .18, .03, 24, tm); T.prstenec(q.h, T_ @ TR((0, 0, .28)), .14, .011, tm, 20, 6)
    for f in (.1, .5, .9): T.lampa_st(g, M @ TR((L * f if f != .5 else L * .5, 0, 2.72)))
    q.pas(); q.hotovo(); DOMY['b3'] = q
def zazemie(b):                                  # čierna drevená búdka pri bazéne
    q = Dom(b); g = q.g; H = q.H; k = q.k((1890, 1320)); x = q.na(k, (1880, 1294)); q.o[k].append(otvor(x - .475, .04, .95, 2.05, 'dvere', krid=K.LAK('#f1f0ec', .35), ram=K.LAK('#e6e6e2', .35), oram=K.LAK('#e6e6e2', .35), oram_w=.06)); q.steny(H, K.DOSKY('#34363a', 'zvislo', .12, .008, .12, .1, 0.0, .6), sokel=.2, sokel_m=T.BETON('#4c4f52')); plocha_strecha(q, .25, '#4a4d50', '#2b2d30'); T.lampa_st(g, q.W[k][0] @ TR((x + .85, 0, 2.0)))
    q.pas(); q.hotovo(); DOMY['b4'] = q
def plocha_strecha(q, ov, c, celo, zv=None):     # nízka rovná strecha s čelom 24 cm, mierny spád k odkvapu
    g = q.g; H = q.H; ex, ey = q.w / 2 + ov, q.d / 2 + ov; dl = q.d > q.w; ce = K.LAK(celo, .45); T.falcovana(g, [(-ex, -ey), (ex, -ey), (ex, ey), (-ex, ey)], (.05 / ex if dl else 0, 0 if dl else .05 / ey, H + .17), c, .17, .5, ce, T.PODHLAD('#d8d2c5', 'y' if dl else 'x'), 6)
    for s in (-1, 1): tram(g, (-ex - .02, s * (ey + .012), H + .1), (ex + .02, s * (ey + .012), H + .1), .024, .24, ce); tram(g, (s * (ex + .012), -ey, H + .1), (s * (ex + .012), ey, H + .1), .024, .24, ce)
def chatka(b):
    q = Dom(b); g = q.g; H = q.H; k = q.k((2580, 1930)); M, L = q.W[k]; m0, u0, n0, L0 = wall_of(b, (2580, 1930)); s_ = 1 if (q.W[k][0].to_3x3() @ Vector((1, 0, 0))).dot(Vector((u0.x * math.cos(q.a) + u0.y * math.sin(q.a), -u0.x * math.sin(q.a) + u0.y * math.cos(q.a), 0))) > 0 else -1
    an = K.LAK('#3c4349', .4); q.o[k].append(otvor(L / 2 - s_ * .1 - 1.6, .14, 3.2, 2.21, 'sklo', n=3, ram=an, ostenie=an, hl=.06, zaves=2, zaves_m=T.ZAVES('#f3f0e8', .2))); sv = T.DREVO('#b58a5e'); q.steny(H, K.DOSKY('#7f5637', 'vodorovne', .145, .008, .14, .12, 3.0, .55), sokel=.12, sokel_m=T.BETON('#6a6d6f'), izba=T.IZBA('#8c7355', .18))
    for x in (-q.w / 2, q.w / 2):
        for y in (-q.d / 2, q.d / 2): bx(g, E4_, x - .02 if x > 0 else x - .025, x + .025 if x > 0 else x + .02, y - math.copysign(.11, y), y + math.copysign(.025, y), .1, H, sv); bx(g, E4_, x - math.copysign(.11, x), x + math.copysign(.025, x), y - .02 if y > 0 else y - .025, y + .025 if y > 0 else y + .02, .1, H, sv)
    plocha_strecha(q, .3, '#c9c8c2', '#4a3a30'); T.zlab(g, (q.w / 2 + .3, -q.d / 2 - .28, H + .02), (q.w / 2 + .3, q.d / 2 + .28, H + .02), (1, 0), zvody=(.04,), stena_o=.3, m=K.LAK('#4b535c', .4)) if k != 'v' else T.zlab(g, (-q.w / 2 - .3, q.d / 2 + .28, H + .02), (-q.w / 2 - .3, -q.d / 2 - .28, H + .02), (-1, 0), zvody=(.04,), stena_o=.3, m=K.LAK('#4b535c', .4))
    klima(g, TR((-.35, q.d * .28, H + .2)) @ RZ(math.pi / 2)); veranda(q, k, 1.7, 2.9, '#56606a', '#aab1b4', 3.6, .14, podl_m='#b58a74')
    for x in (.45, L - .45): T.lampa_st(g, M @ TR((x, 0, 1.95)), m=an)
    q.pas(); q.hotovo(); DOMY['b7'] = q
def klima(g, M):                                 # vonkajšia jednotka klimatizácie na konzolách
    sv = K.LAK('#e4e5e1', .35); bx(g, M, -.42, .42, -.16, .16, .1, .7, sv); [bx(g, M, x - .03, x + .03, -.2, .2, 0, .1, T.POZINK()) for x in (-.3, .3)]; g.cyl(M @ TR((-.1, -.165, .4)) @ T.RX(math.pi / 2), .24, .24, .02, 28, T.ANT()); [T.prstenec(g, M @ TR((-.1, -.178, .4)) @ T.RX(math.pi / 2), r, .006, sv, 24, 4) for r in (.06, .12, .18, .235)]; [bx(g, M, .2, .38, -.165, -.16, .2 + i * .06, .23 + i * .06, T.ANT()) for i in range(7)]
def recepcia(b):
    q = Dom(b); g = q.g; H, ev = q.H, b['eave']; bi, tm = K.LAK('#f0efe9', .32), T.DREVO('#4b2f22'); wn = q.st['win']; ko, kc = q.k((2560, 2310)), q.k((2386, 2379)); lim = ev - .25; ne = T.NEREZ()
    for s in 'pvzl': q.okna(s, wn['every'], wn['w'], wn['h'], wn['sill'], lim, dvere=1 if s == 'p' else None, dv=dict(krid=K.LAK('#34393d', .4), ram=K.LAK('#34393d', .4), okienko=1), ram=bi, kridlo=bi, oram=bi, oram_w=.08, n=2)
    M, L = q.W[kc]; m0, u0, n0, L0 = wall_of(b, (2386, 2379)); c_ = Vector(P((2386, 2379))); c0 = m0 + u0 * max(-L0 / 2 + 3.6, min(L0 / 2 - 3.6, (c_ - m0).dot(u0))); sm = 1 if (Vector(P((2370, 2320))) - c0).dot(u0) > 0 else -1; nax = lambda v: (M.inverted() @ Vector(((v.x - q.c[0]) * math.cos(q.a) + (v.y - q.c[1]) * math.sin(q.a), -(v.x - q.c[0]) * math.sin(q.a) + (v.y - q.c[1]) * math.cos(q.a), 0))).x
    x0, x1 = sorted((nax(c0 + u0 * sm * (-.35)), nax(c0 + u0 * sm * 3.35))); l0, l1 = sorted((nax(c0 - u0 * sm * .44), nax(c0 - u0 * sm * 3.64))); q.o[kc] = [o for o in q.o[kc] if o['x'] + o['w'] < min(x0, l0) - .2 or o['x'] > max(x1, l1) + .2] + [otvor(x0 + .03, 1.12, x1 - x0 - .06, 1.03, 'sklo', n=6, ram=tm, ostenie=tm, hl=.05, zav=0)]
    q.steny(ev, {'*': T.OMIETKA('#587377'), ko: K.DOSKY('#b9743f', 'vodorovne', .13, .007, .14, .12, 3.2, .55)}, {s: stit_tv(q.W[s][1], ev, H) for s in 'pz'}, sokel=.32, sokel_m=T.BETON('#3f464a'), izba=T.IZBA('#9a7b57', .2))
    bx(g, M, x0, x1, -.1, 0, .02, 1.06, T.OMIETKA('#f1eee6')); du = T.DREVO('#b98a57'); [bx(g, M, x0 - .05, x1 + .05, -.42 + i * .14, -.42 + i * .14 + .134, 1.06, 1.105, du) for i in range(3)]; [tram(g, (x, -.36, 1.05), (x, -.09, .72), .04, .05, tm, M=M) for x in np.linspace(x0 + .3, x1 - .3, 4)]      # biely parapet s dubovým pultom
    n = int((l1 - l0) / .105); sl = T.DREVO('#a9693b'); [bx(g, M, l0 + (i + .5) * (l1 - l0) / n - .036, l0 + (i + .5) * (l1 - l0) / n + .036, -.055, -.015, .1, 2.45, sl) for i in range(n)]; [bx(g, M, l0, l1, -.016, 0, z, z + .05, tm) for z in (.3, 1.3, 2.2)]
    Mk = q.W[ko][0]; [bx(g, Mk, a, a + .07, -.03, 0, .33, ev, sl) for a in (-.03, q.W[ko][1] - .04)]
    q.sedlo(ev, q.st.get('over', .45), T.PLECH('#c3cbcd', .36), 'trapez', cela=K.LAK('#34393d', .45), podhlad=K.DOSKY('#8d8f8c', 'y', .14, .005, .06, .05), zlab=K.LAK('#5a6064', .4), hreben=T.PLECH('#b7bfc1', .36), zvody=(.02, .98))
    T.komin(g, .5, 2.6, q.na_streche(.5, 2.6) - .15, H + .85, .5, .5, T.TEHLA('#c5c1b6', '#b6b1a5', '#a9a498', .39, .19, .01)); T.vetrak(q.h, 2.4, -3.2, q.na_streche(2.4, -3.2) + .02, .07, .35)
    o_ = next(o for o in q.o['p'] if o['typ'] == 'dvere'); Mp = q.W['p'][0]; T.strieska(g, Mp @ TR((o_['x'] + .525, 0, 0)), 1.7, .95, 2.36, FALC_('#4b4e50')); T.lampa_st(g, Mp @ TR((o_['x'] - .35, 0, 1.9))); bx(g, Mp, o_['x'] - .2, o_['x'] + 1.25, -.8, 0, -.05, .05, T.BETON('#cfccc3')); [T.lampa_st(g, M @ TR((x, 0, 2.32)), .04, .16) for x in (x0 + .5, x1 - .5)]
    q.pas(); q.hotovo(); DOMY['b8'] = q
def voliera(b):
    q = Dom(b); g = q.g; H = q.H; ev = b.get('eave') or H * .62; w, d = q.w, q.d; bi, hn = K.LAK('#f0eee6', .4), T.DREVO('#6f4a32'); dk = K.DOSKY('#6f4a32', 'vodorovne', .14, .007, .14, .12, 0, .55); sm = K.plain('pletivo voliery', '#8b9296', .4, .6)
    for k, (M, L) in q.W.items():                # drevený sokel, biele rámy a pletivo medzi nimi, v štítoch biele panely
        bx(g, M, 0, L, -.02, .03, 0, .78, dk); bx(g, M, -.03, L + .03, -.045, .04, .78, .82, bi); n = max(1, round(L / 1.06)); G2 = T.GBK()
        for i in range(n + 1): x = min(L - .035, max(.035, L * i / n)); bx(g, M, x - .035, x + .035, -.035, .035, .78, ev, bi)
        for i in range(n): T.siet_nit(G2, (L * i / n + .035, 0, .82), (L * (i + 1) / n - .035, 0, .82), (L * (i + 1) / n - .035, 0, ev - .06), (L * i / n + .035, 0, ev - .06), .05, .0016, sm)
        g.pripoj(G2, M); bx(g, M, 0, L, -.035, .035, ev - .07, ev, bi)
        if k in 'pz': g.quad([M @ Vector((x, -.005, z)) for x, z in stit_tv(L, ev, H)], K.DOSKY('#efece4', 'zvislo', .12, .006, .04, .03)); g.quad([M @ Vector((x, .02, z)) for x, z in reversed(stit_tv(L, ev, H))], K.DOSKY('#efece4', 'zvislo', .12, .006, .04, .03))
    bx(g, E4_, -w / 2 + .05, w / 2 - .05, -d / 2 + .05, d / 2 - .05, -.05, .05, T.STRK('#cbb892')); R_ = random.Random(4)
    for i in range(7): y = -d / 2 + .8 + i * 1.15; rur(g, [(-w / 2 + .1, y, 1.05 + .12 * (i % 3)), (-.3 + R_.uniform(-.3, .3), y + R_.uniform(-.2, .2), 1.15 + .1 * (i % 2)), (w / 2 - .1, y + R_.uniform(-.2, .2), 1.1 + .1 * (i % 3))], .022, hn, 7); i % 2 == 0 and bx(g, E4_, w / 2 - .42, w / 2 - .1, y + .3, y + .6, 1.05, 1.4, T.DREVO('#b08a5e'))      # bidlá a búdky
    q.sedlo(ev, .35, T.PLECH('#7a5a45', .42), 'vlna', cela=T.DREVO('#5b3f2b'), podhlad=K.DOSKY('#a98a66', 'y', .12, .005, .1, .1), zlab=K.LAK('#5a4438', .4), hreben=T.PLECH('#6d4f3c', .42), zvody=(.03,)); q.hotovo(); DOMY['b11'] = q
def male(b):                                     # prístrešky a kurín vo výbehu sliepok, záhradný domček
    q = Dom(b); g = q.g; H = q.H; ev = b.get('eave') or H * .62; st = q.st; dreveny = bool(st); k = 'p'; L = q.W[k][1]; dr = T.DREVO('#7d5a3c'); stz = {s: stit_tv(q.W[s][1], ev, H) for s in ('pz' if q.d > q.w else 'lv')}
    if dreveny: q.o[k] = [otvor(L / 2 - .42, .05, .84, min(1.35, ev - .1), 'dvere', krid=dr, ram=dr, kazety=0)]; ste = K.DOSKY('#a37a52', 'zvislo', .13, .008, .14, .14, 0, .6)
    else: q.o[k] = [otvor(L / 2 - .45, .05, .9, min(1.9, ev - .12), 'dvere', krid=T.DREVO('#8a6242'), ram=T.DREVO('#6f4d33'))]; q.o['l' if q.d >= q.w else 'z'] = [otvor(q.d / 2 - .35, 1.0, .7, .6, ram=K.LAK('#f1efe8', .35), n=2, zaves=1)]; ste = T.OMIETKA('#f1ead9')
    q.steny(ev, ste, stz, sokel=.18); q.sedlo(ev, st.get('over', .45) if st else .45, T.PLECH('#7d766c' if dreveny else '#b06a53', .45), 'vlna' if dreveny else 'taska', cela=dr, podhlad=K.DOSKY('#a98a66', 'y' if q.d > q.w else 'x', .12, .005, .1, .1), krok=0 if dreveny else .35, zvody=(.04,), zlab=K.LAK('#5f5a52', .4), odkvap=not dreveny); q.hotovo(); DOMY[b['id']] = q
def servis(b):                                   # servisné miesto: biele steny z troch strán, oblúková priesvitná strecha
    q = Dom(b); q.w, q.d, q.a = q.d, q.w, q.a - math.pi / 2; q.W = T.steny(-q.w / 2, q.w / 2, -q.d / 2, q.d / 2)      # 29. 12. 2026: otvorená strana je k ceste (západ), nie z boku
    g = q.g; w, d, H = q.w, q.d, q.H; bi = K.LAK('#eceae3', .4); ste = T.OMIETKA('#f2f0e9'); ob_ = K.DLAZBA
    for x, y, sx, sy in ((-w / 2 + .1, 0, .2, d), (w / 2 - .1, 0, .2, d), (0, d / 2 - .1, w - .4, .2)): g.box((x, y), sx, sy, 0, 2.7, 0, ste); g.box((x, y), sx + .05, sy + .05, 2.7, 2.74, 0, K.LAK('#8d9296', .4)); g.box((x, y), sx + .03, sy + .03, 0, .25, 0, T.BETON('#a9aca9'))
    kl = T.TEHLA('#eef1f0', '#e6ebea', '#b9bfbe', .2, .2, .004); g.box((0, d / 2 - .205), w - .42, .012, .25, 1.7, 0, kl); [g.box((s * (w / 2 - .205), .1), .012, d - .45, .25, 1.7, 0, kl) for s in (-1, 1)]
    ex, ey = w / 2 + .25, d / 2 + .25; n = 18; pk = _polykarbonat()
    for x in (-w / 2 + .12, 0, w / 2 - .12): rur(q.h, [(x, -ey + .06 + (2 * ey - .12) * i / n, 2.76 + .2 * math.sin(math.pi * i / n)) for i in range(n + 1)], .025, bi, 8)
    for y in (-d / 2 + .06, d / 2 - .1): tram(g, (-ex + .02, y, 2.78), (ex - .02, y, 2.78), .06, .08, bi)
    for s in (-1, 1): bx(g, E4_, s * (w / 2 - .1) - .04, s * (w / 2 - .1) + .04, -d / 2 + .02, -d / 2 + .1, 0, 2.76, bi)
    k = max(1, round(2 * ex / .1)); V = [(-ex + 2 * ex * i / k, -ey + 2 * ey * j / n, 2.79 + .2 * math.sin(math.pi * j / n) + .008 * (i % 2)) for j in range(n + 1) for i in range(k + 1)]; q.h.siet(V, [[j * (k + 1) + i, j * (k + 1) + i + 1, (j + 1) * (k + 1) + i + 1, (j + 1) * (k + 1) + i] for j in range(n) for i in range(k)], pk)
    for s in (-1, 1): [tram(g, (s * ex, -ey + 2 * ey * i / n, 2.795 + .2 * math.sin(math.pi * i / n)), (s * ex, -ey + 2 * ey * (i + 1) / n, 2.795 + .2 * math.sin(math.pi * (i + 1) / n)), .05, .035, K.LAK('#c9cdce', .4)) for i in range(n)]
    q.hotovo(); DOMY['b9'] = q
def _polykarbonat(): m = K.latka('polykarbonat', '#e9efef', .55, .25); return m
# ---------------------------------------------------------------- bazény: obruba, kachličky, voda, rebríky
def KACHLE(c='#8fd0dd'):
    def f():
        m = T.TEHLA(c, c, '#e9f4f4', .15, .15, .006).copy(); m.name = 'kachlicky bazena'; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); s = b.inputs['Base Color'].links[0].from_socket; tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sp.inputs[0])
        bt = next(n for n in nt.nodes if n.type == 'TEX_BRICK'); bt.offset = 0.0; vo = [nt.nodes.new('ShaderNodeTexVoronoi') for _ in (0, 1)]; nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.7; ad = nt.nodes.new('ShaderNodeVectorMath'); ad.operation = 'MULTIPLY_ADD'; nt.links.new(nz.outputs['Color'], ad.inputs[0]); ad.inputs[1].default_value = (.35, .35, .35); nt.links.new(tc.outputs['Object'], ad.inputs[2])
        for v, sc_ in zip(vo, (3.2, 5.1)): v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = sc_; nt.links.new(ad.outputs[0], v.inputs['Vector'])
        svit = K.mat_op(nt, 'ADD', K.rozsah(nt, vo[0].outputs[0], .0, .11, .30, 0, True), K.rozsah(nt, vo[1].outputs[0], .0, .08, .18, 0, True)); nt.links.new(K.mix(nt, 'MIX', svit, s, (.95, 1, 1)), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .2; return m      # siete svetla na dne
    return T._cache(('kachle', c), f)
def VODA():
    def f():
        m, nt, b = K.novy('voda bazena'); K.sklo_uzly(nt, K.lin('#a5e6ee'), .05, .01, .85); gl = next(n for n in nt.nodes if n.type == 'BSDF_GLOSSY'); tc = nt.nodes.new('ShaderNodeTexCoord'); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .22; bp.inputs['Distance'].default_value = .03; nt.links.new(K.sum_(nt, tc.outputs['Object'], 3.4, 3, .55), bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], gl.inputs['Normal']); return m
    return T._cache(('voda bazena',), f)
def drzadla(h, c, rim):                          # držadlá a stupne rebríkov z dát, súradnice voči stredu bazéna c
    for t in D['things']:                        # biele rebríkové držadlá do vody
        if round(t['parts'][0].get('r') or 0, 2) == .03 and (Vector(P(t['at'])) - c).length < 6.5:
            a = -math.radians(t.get('ang', 0)); q = Vector(P(t['at'])) - c; Mm = TR((q.x, q.y, 0)) @ RZ(a); sm = 1 if (Mm.to_3x3() @ Vector((0, 1, 0))).to_2d().dot(-q) > 0 else -1; ne = T.NEREZ()
            for x in (-.26, .26): rur(h, T.oblucik([(x, -sm * .34, rim - .02), (x, -sm * .34, 1.02), (x, sm * .3, 1.02), (x, sm * .42, rim - .2)], .2, 7), .021, ne, 10, Mm)
            rur(h, [(-.26, sm * .36, rim + .12), (.26, sm * .36, rim + .12)], .016, ne, 8, Mm); rur(h, [(-.26, -sm * .34, .72), (.26, -sm * .34, .72)], .016, ne, 8, Mm)
def bazen(pl, i):
    pts = [Vector(P(p)) for p in pl['pts']] if pl.get('pts') else [Vector(P(pl['c'])) + Vector((math.cos(t), math.sin(t))) * pl['r'] / S for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)]; c = sum(pts, Vector((0, 0))) / len(pts); ar = sum(a.x * b.y - b.x * a.y for a, b in zip(pts, pts[1:] + pts[:1])); pts = pts if ar > 0 else pts[::-1]; rim = pl['rim']; L_ = [p - c for p in pts]; n = len(L_)
    if pl.get('pts'):                            # zaoblené rohy
        L2 = []
        for a, b, d in zip(L_[-1:] + L_[:-1], L_, L_[1:] + L_[:1]): u, v = a - b, d - b; r = min(.5, u.length * .4, v.length * .4); p, q = b + u.normalized() * r, b + v.normalized() * r; L2 += [p.lerp(b, t).lerp(b.lerp(q, t), t) for t in np.linspace(0, 1, 6)]
        L_ = L2; n = len(L_)
    def odsad(o):                                # posun obrysu dnu o „o“ metrov
        R = []
        for a, b, d in zip(L_[-1:] + L_[:-1], L_, L_[1:] + L_[:1]): t = ((b - a).normalized() + (d - b).normalized()).normalized(); R.append(b + Vector((-t.y, t.x)) * o)
        return R
    g = T.GBK(); h = T.GBK(); km = T.KUSY('#e9e6de', .03, .04, .7, .3, 5.0); ka = KACHLE(); A0, A1, B0, B1 = odsad(-.03), odsad(-.0), odsad(.3), odsad(.33); pas_ = lambda G, X, zx, Y, zy, m: [G.quad([(*X[j], zx), (*X[(j + 1) % n], zx), (*Y[(j + 1) % n], zy), (*Y[j], zy)], m) for j in range(n)]
    pas_(g, A1, -.05, A1, rim - .05, T.OMIETKA('#ece9e1') if rim > .4 else km); pas_(h, A0, rim - .05, A0, rim - .012, km); pas_(h, A0, rim - .012, odsad(-.018), rim, km); pas_(h, odsad(-.018), rim, odsad(.322), rim, km); pas_(h, odsad(.322), rim, B1, rim - .012, km); pas_(h, B1, rim - .012, B1, rim - .045, km); pas_(h, B1, rim - .045, B0, rim - .045, km); pas_(h, A1, rim - .05, A0, rim - .05, km); pas_(g, B0, rim - .045, B0, .05, ka)
    g.quad([(*p, .075) for p in B0], ka); h.quad([(*p, rim - .1) for p in B0], VODA())
    for j in range(0, n):                        # škáry medzi obrubovými doskami
        a, b = L_[j], L_[(j + 1) % n]; l = (b - a).length
        for q in range(1, int(l / .5) + 1):
            if l < .45: break
            t = q / (int(l / .5) + 1); p = a.lerp(b, t); u = (b - a).normalized(); v = Vector((-u.y, u.x)); tram(g, (*(p - v * .018), rim + .0005), (*(p + v * .32), rim + .0005), .006, .002, K.plain('skara obruby', '#a8a49a', .9))
    drzadla(h, c, rim)
    for G, me_ in ((g, 'bazen %d' % i), (h, 'bazen %d oble' % i)): o = T.objekt(G, me_, KB, 40, G is h); o.location = (c.x, c.y, 0)
def rebriky(pl):                                 # bazén už nakreslila zem.py: pribudnú len antikorové držadlá do vody
    c = Vector(P(pl['c'])) if not pl.get('pts') else sum((Vector(P(p)) for p in pl['pts']), Vector((0, 0))) / len(pl['pts']); h = T.GBK(); drzadla(h, c, pl.get('rim', .25)); o = T.objekt(h, 'rebriky ' + pl['name'], KB, 40); o.location = (c.x, c.y, 0)
for i_, pl_ in enumerate(D.get('pools', [])):
    if bpy.data.objects.get('bazen %s voda' % pl_['name']): rebriky(pl_)
    else: o_ = bpy.data.objects.get('bazen ' + pl_['name']); o_ and bpy.data.objects.remove(o_, do_unlink=True); bazen(pl_, i_)
for b_ in D['buildings']:
    f_ = {'b1': ubytovna, 'b2': bufet, 'b2r': sprchy, 'b3': restauracia, 'b4': zazemie, 'b7': chatka, 'b8': recepcia, 'b11': voliera, 'b9': servis}.get(b_['id'])
    if f_: f_(b_)
    elif b_['id'] in ('b12', 'b10', 'b8p', 'bg'): pristresok(b_, strecha={'b12': '#5a5d60', 'b10': '#4a4d50', 'b8p': '#4b4e50', 'bg': '#4a4d50'}[b_['id']], post={'b10': '#b9895a'}.get(b_['id'])).hotovo()
    elif not b_.get('poly'): male(b_)
# ---------------------------------------------------------------- hotel: oblá lamela so sklenenými profilmi, okná striedavo po poschodiach
def ciara_posun(B, o, zatvorena=False):          # lomená čiara posunutá o „o“ metrov doľava od smeru, rohy na pokos
    n = len(B); R = []
    for i, b in enumerate(B):
        a, c = (B[i - 1] if i or zatvorena else None), (B[(i + 1) % n] if i < n - 1 or zatvorena else None); u = (b - a).normalized() if a is not None else None; v = (c - b).normalized() if c is not None else None; u = v if u is None else u; v = u if v is None else v; t = (u + v).normalized(); nn = Vector((-t.y, t.x)); R.append(b + nn * (o / max(.35, nn.dot(Vector((-u.y, u.x))))))
    return R
def pas_pozdlz(g, A, B, z0, z1, m, zatvorena=False, spodok=True):                        # vodorovný pás medzi čiarami A (dnu) a B (von): vrch, čelo, spodok
    n = len(A); r = range(n if zatvorena else n - 1)
    for i in r:
        j = (i + 1) % n; g.quad([(*A[i], z1), (*A[j], z1), (*B[j], z1), (*B[i], z1)], m); g.quad([(*B[i], z0), (*B[j], z0), (*B[j], z1), (*B[i], z1)], m); g.quad([(*A[j], z0), (*A[i], z0), (*A[i], z1), (*A[j], z1)], m)
        if spodok: g.quad([(*B[i], z0), (*A[i], z0), (*A[j], z0), (*B[j], z0)], m)
    if not zatvorena: [g.quad([(*A[i], z0), (*B[i], z0), (*B[i], z1), (*A[i], z1)], m) for i in (0, n - 1)]
def SKLO_U(c):                                   # profilové sklo: aqua, zvislé profily s jemne iným odtieňom
    def f():
        m, nt, b = K.novy('hotel sklo ' + c); ge = nt.nodes.new('ShaderNodeNewGeometry'); nt.links.new(K.mix(nt, 'MULTIPLY', 1.0, K.lin(c), K.rozsah(nt, ge.outputs['Random Per Island'], 0, 1, .92, 1.08)), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .16; b.inputs['Specular IOR Level'].default_value = .85; b.inputs['Coat Weight'].default_value = .3; return m
    return T._cache(('sklo u', c), f)
def hotel():
    g = T.GBK(); st = T.OMIETKA('#efece5'); pas, biely = K.LAK('#a39a8e', .5), K.LAK('#ece8df', .5); svl = T.PLECH('#c9c5bb', .45); HT = pbr('foto hotel strecha strk', 'strk', 3.5, color='#b3afa5', keep=.1, vary=.08); TE = pbr('foto hotel terasa', 'dlazba', 3.0, color='#c4beb2', keep=.15, vary=.05)
    def blok(q, h, vrch, at):                    # hranol, strecha a atika s plechom na pokos (bez prekrytých rohov)
        pts = [Vector(P(p)) for p in q]; ar = sum(a.x * b.y - b.x * a.y for a, b in zip(pts, pts[1:] + pts[:1])); pts = pts if ar > 0 else pts[::-1]; pts = [p for p, r in zip(pts, pts[1:] + pts[:1]) if (r - p).length > .05]
        for a, b in zip(pts, pts[1:] + pts[:1]): g.quad([(*a, -.8), (*b, -.8), (*b, h), (*a, h)], st)
        g.quad([(*p, h) for p in pts], vrch); A, B = ciara_posun(pts, .3, True), ciara_posun(pts, -.0, True); pas_pozdlz(g, A, ciara_posun(pts, -.012, True), h - .04, h + at, st, True, False); pas_pozdlz(g, ciara_posun(pts, .34, True), ciara_posun(pts, -.05, True), h + at, h + at + .035, svl, True)
    HB = {b['id']: b['pts'] for b in CTX if b['id'] in ('osm1307322833', 'osm1307980582')}
    if len(HB) == 2:
        blok(HB['osm1307322833'], 4.1, TE, .9); blok([(1149, 2496), (1509, 2482), (1514, 2622), (1121, 2635), (1118, 2551), (1148, 2549)], 8.1, HT, .45); blok(HB['osm1307980582'], 21.25, HT, .4)
        for x_, y_, w_, d2, an_, h_ in ((1392, 1999, 6.4, 5.7, -48, 2.6), (1516, 2133, 4.2, 3.4, -78, 2.2), (1512, 2280, 3.2, 7.7, -3, 2.4), (1532, 2544, 5.0, 7.7, -3, 2.6)): g.box(P((x_, y_)), w_, d2, 21.2, 21.2 + h_, math.radians(-an_), K.LAK('#dcd9d1', .6)); g.box(P((x_, y_)), w_ + .24, d2 + .24, 21.2 + h_, 21.33 + h_, math.radians(-an_), svl)
        FZ = [Vector(P(p)) for p in ((1330, 1939), (1482, 2113), (1496, 2135), (1498, 2159), (1503, 2200), (1508, 2474))]; FZ = FZ if (FZ[1] - FZ[0]).cross(Vector(P((1100, 2300))) - FZ[0]) > 0 else FZ[::-1]; n_ = 1
        for fl in range(1, 6): z0 = 3.4 + fl * 2.95; pas_pozdlz(g, ciara_posun(FZ, -.05), ciara_posun(FZ, .62), z0, z0 + .24, biely)
        for a, b in zip(FZ, FZ[1:]):
            u = (b - a).normalized(); n2 = Vector((-u.y, u.x)); an = math.atan2(u.y, u.x)
            for fl in range(1, 6):
                z0 = 3.4 + fl * 2.95
                for k_ in range(int((b - a).length / 3.6)): q = a + u * ((k_ + .5) * 3.6); g.box(q + n2 * .015, 2.42, .07, z0 + .3, z0 + 2.62, an, K.LAK('#7d746b', .45)); [g.box(q + u * s * .575 + n2 * .03, 1.09, .06, z0 + .36, z0 + 2.56, an, T.SKLO_T()) for s in (-1, 1)]
    F = [Vector(P(p)) for p in ((1400, 1861), (1570, 2016), (1592, 2040), (1611, 2070), (1623, 2098), (1634, 2127), (1638, 2157), (1655, 2570))]
    F = F if (F[1] - F[0]).cross(Vector(P((1900, 2000))) - F[0]) > 0 else F[::-1]        # vľavo od smeru je kemp
    for _ in range(3): F = [F[0]] + [q for a, b in zip(F, F[1:]) for q in ((a.lerp(b, .25), a.lerp(b, .75)) if (b - a).length < 9 else (a.lerp(b, min(.25, .9 / (b - a).length)), a.lerp(b, 1 - min(.25, .9 / (b - a).length))))] + [F[-1]]      # hladký oblúk
    F = [p for i, p in enumerate(F) if i == 0 or (p - F[i - 1]).length > .02]; s = np.r_[0, np.cumsum([(b - a).length for a, b in zip(F, F[1:])])]; LF = float(s[-1]); X_, Y_ = [p.x for p in F], [p.y for p in F]
    def bod(t): p = Vector((float(np.interp(t, s, X_)), float(np.interp(t, s, Y_)))); e = .3; q = Vector((float(np.interp(min(LF, t + e), s, X_) - np.interp(max(0, t - e), s, X_)), float(np.interp(min(LF, t + e), s, Y_) - np.interp(max(0, t - e), s, Y_)))).normalized(); return p, q, Vector((-q.y, q.x))
    vo = lambda o: ciara_posun(F, o); per = LF / round(LF / 5.7); okna = lambda fl: [(k + (.25 if fl % 2 else .75)) * per for k in range(round(LF / per))]; gl, gt, gd = SKLO_U('#a3d8d4'), SKLO_U('#77b0b1'), K.plain('hotel drazka', '#6c9896', .4); ra = K.LAK('#6f665f', .4); sk = T.SKLO_T(); zv = K.plain('hotel okno zaves', '#dfe5e2', .08, 0, .8)
    pas_pozdlz(g, vo(-.05), vo(.27), 0, 3.4, K.DOSKY('#54362d', 'zvislo', .62, .012, .05, .06, 0, .4), spodok=False)            # tmavohnedé prízemie
    for k in range(int(LF / 7.6)):
        p, u, nn = bod((k + .5) * 7.6 + 1.2); an = math.atan2(u.y, u.x); g.box(p + nn * .27, 3.0, .05, .35, 2.75, an, ra); [g.box(p + nn * .3 + u * q, .92, .03, .42, 2.68, an, sk) for q in (-.97, 0, .97)]
    for fl in range(6):
        z0 = 3.4 + fl * 2.95; pas_pozdlz(g, vo(-.05), vo(.95), z0, z0 + .26, biely if fl == 0 else pas); pas_pozdlz(g, vo(-.05), vo(.7), z0 + .26, z0 + 2.95, gd, spodok=False); O_ = okna(fl); dv = okna(fl + 1); n = round(LF / .27)
        for i in range(n):
            t = (i + .5) * LF / n
            if any(abs(t - q) < .62 for q in O_): continue
            p, u, nn = bod(t); an = math.atan2(u.y, u.x); c_ = p + nn * .74; dl = LF / n - .016
            if any(abs(t - q) < .52 for q in dv): g.box(c_, dl, .1, z0 + .26, z0 + 2.32, an, gt); g.box(c_, dl, .1, z0 + 2.32, z0 + 2.95, an, gl)
            else: g.box(c_, dl, .1, z0 + .26, z0 + 2.95, an, gl)
        for j, t in enumerate(O_):
            p, u, nn = bod(t); an = math.atan2(u.y, u.x); [g.box(p + nn * .76 + u * q, .1, .16, z0 + .26, z0 + 2.95, an, ra) for q in (-.55, .55)]; [g.box(p + nn * .76, 1.0, .16, a, b, an, ra) for a, b in ((z0 + .26, z0 + .36), (z0 + 2.78, z0 + 2.95))]; g.box(p + nn * .75, 1.0, .1, z0 + .36, z0 + 2.78, an, zv if (j * 7 + fl * 3) % 4 == 0 else sk); g.box(p + nn * .83, 1.0, .03, z0 + 1.2, z0 + 1.235, an, K.LAK('#c6cccb', .3))
    pas_pozdlz(g, vo(-.05), vo(.95), 21.1, 21.7, biely); pas_pozdlz(g, vo(-.1), vo(.98), 21.7, 21.735, svl); T.objekt(g, 'hotel', KB, 40, False)
hotel()
for o_ in KB.objects: print('[moje]', o_.name, len(o_.data.polygons))
rd.setstate(_st); print('[foto] krasa budovy hotove %.0f s' % (time.time() - _t0))
