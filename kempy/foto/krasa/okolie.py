# Okolie kempu v letnej kráse: ulice, hlavná cesta, domy so záhradami, haly, hrádza s cyklotrasou a brehom, vzdialené polia a mesto. Údaje sú v okolie_data.py, farebnú mapu zeme robí okolie_mapa.py.
# Spúšťa scena.py (krasa('okolie')) po susedia.py: staré domy, cestu a plot pri ceste vymení na tých istých miestach, hranice ani polohy sa nemenia. Všetko beží vo funkcii, aby neprepísalo premenné scény.
import hashlib, shutil, subprocess, types
def _okolie():
    import random, kniznica as K, zelen as ZL
    from mathutils.geometry import delaunay_2d_cdt
    from mathutils.bvhtree import BVHTree
    t0 = time.time(); TU = os.path.join(HERE, 'krasa'); OUT = os.path.join(HERE, 'out', 'krasa'); OD = types.SimpleNamespace(); exec(compile(open(os.path.join(TU, 'okolie_data.py'), encoding='utf-8').read(), 'okolie_data.py', 'exec'), OD.__dict__)
    R_ = random.Random(570); RG = np.random.default_rng(571); pi, TAU = math.pi, 2 * math.pi; rad = math.radians; GB, TR, RZ, RX, RY, DG = K.GB, K.TR, K.RZ, K.RX, K.RY, K.DG; MO = K.mat_op
    KOL = bpy.data.collections.new('okolie krasa'); C_PHOTO.children.link(KOL)
    def krok(t): print('[stat] okolie %s %.1f s' % (t, time.time() - t0))
    znak = hashlib.sha1(b''.join(open(os.path.join(TU, f), 'rb').read().replace(b'\r', b'') for f in ('okolie_data.py', 'okolie_mapa.py'))).hexdigest(); FM, DM, SM, ZM = (os.path.join(OUT, f) for f in ('okolie-farba.jpg', 'okolie-druh.png', 'okolie-ulice.json', 'okolie-mapa.txt'))
    if not all(os.path.exists(f) for f in (FM, DM, SM, ZM)) or open(ZM).read().strip() != znak:
        r_ = subprocess.run([shutil.which('python') or 'python', os.path.join(TU, 'okolie_mapa.py')], capture_output=True, text=True, encoding='utf-8', errors='replace', env={k: v for k, v in os.environ.items() if not k.startswith('PYTHON')})
        if r_.returncode: raise RuntimeError('okolie_mapa.py: ' + r_.stderr[-1500:])
        krok('mapa zeme')
    SPOJ = json.load(open(SM))                       # ulice spojené do jednej plochy: asfalt, dlazba, chodnik (mnohouholníky), obrubnik, prah (čiary)
    ip = lambda y, t: float(np.interp(y, [a for a, _ in t], [b for _, b in t]))

    # ---------------------------------------------------------------- materiály
    def cache(key, fn):
        key = ('okolie',) + key
        if key not in K.MATC: K.MATC[key] = fn()
        return K.MATC[key]
    def hrb(nt, h, dist, sila=1.0, n=None):
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Distance'].default_value = dist; b.inputs['Strength'].default_value = sila; nt.links.new(h, b.inputs['Height'])
        if n is not None: nt.links.new(n, b.inputs['Normal'])
        return b.outputs[0]
    def sep(nt, v): s = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(v, s.inputs[0]); return s.outputs
    def vek(nt, x, y, z=0.0):
        c = nt.nodes.new('ShaderNodeCombineXYZ')
        for i, q in enumerate((x, y, z)):
            if isinstance(q, bpy.types.NodeSocket): nt.links.new(q, c.inputs[i])
            else: c.inputs[i].default_value = q
        return c.outputs[0]
    def biely_sum(nt, v): w = nt.nodes.new('ShaderNodeTexWhiteNoise'); w.noise_dimensions = '3D'; nt.links.new(v, w.inputs['Vector']); return w.outputs['Value']
    def svet(nt): return nt.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    def obj_(nt): return nt.nodes.new('ShaderNodeTexCoord').outputs['Object']
    def ASFALT(c='#6d6a62', zrno=1.0):               # hladký asfalt bez trhlín: jemné kamienky, veľmi mierne odtiene
        def f():
            m, nt, b = K.novy('okolie asfalt ' + c); v = svet(nt); j = K.sum_(nt, v, 55, 3, .7); s = K.sum_(nt, v, .16, 3, .5); col = K.mix(nt, 'MULTIPLY', 1.0, K.lin(c), K.rozsah(nt, j, .3, .7, .80, 1.2)); col = K.mix(nt, 'MULTIPLY', 1.0, col, K.rozsah(nt, s, .3, .7, .92, 1.08)); nt.links.new(col, b.inputs['Base Color'])
            b.inputs['Roughness'].default_value = .86; b.inputs['Specular IOR Level'].default_value = .3; nt.links.new(hrb(nt, j, .006, .5 * zrno), b.inputs['Normal']); return m
        return cache(('asfalt', c), f)
    def ASF(): return cache(('asfalt kemp',), lambda: ZU.novy('okolie asfalt', ZU.asfalt)) if 'ZU' in globals() else ASFALT('#7d7c78')      # ulice aj hlavná cesta majú presne ten istý asfalt ako cesty v kempe, na styku nevidno prechod
    def DLAZBA(c, w=.2, h=.1, rot=0.0, skara=.006, rozptyl=.12):   # zámková dlažba kreslená vzorcom: každá kocka trochu iná, tenká škára
        def f():
            m, nt, b = K.novy('okolie dlazba ' + c); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, rot); nt.links.new(svet(nt), mp.inputs['Vector']); t = nt.nodes.new('ShaderNodeTexBrick'); nt.links.new(mp.outputs[0], t.inputs['Vector'])
            for k, q in (('Color1', (1 - rozptyl,) * 3 + (1,)), ('Color2', (1 + rozptyl,) * 3 + (1,)), ('Mortar', (.55, .54, .5, 1)), ('Scale', 1), ('Brick Width', w), ('Row Height', h), ('Mortar Size', skara), ('Mortar Smooth', .3)): t.inputs[k].default_value = q
            s = K.sum_(nt, mp.outputs[0], .35, 3, .55); col = K.mix(nt, 'MULTIPLY', 1.0, K.lin(c), t.outputs['Color']); col = K.mix(nt, 'MULTIPLY', 1.0, col, K.rozsah(nt, s, .3, .7, .93, 1.07)); nt.links.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .82; b.inputs['Specular IOR Level'].default_value = .3
            nt.links.new(hrb(nt, MO(nt, 'SUBTRACT', 1.0, t.outputs['Fac']), .008, .6), b.inputs['Normal']); return m
        return cache(('dlazba', c, w, h, rot), f)
    def BETONP(c='#c9c3b5', dl=4.0):                  # betónová cesta z platní: priečna škára po dl metroch netreba, len jemné plochy
        def f():
            m, nt, b = K.novy('okolie beton ' + c); v = svet(nt); s, j = K.sum_(nt, v, .22, 4, .55), K.sum_(nt, v, 30, 3, .65); col = K.mix(nt, 'MULTIPLY', 1.0, K.lin(c), K.rozsah(nt, s, .3, .7, .92, 1.07)); col = K.mix(nt, 'MULTIPLY', 1.0, col, K.rozsah(nt, j, .3, .7, .94, 1.06)); nt.links.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .85; nt.links.new(hrb(nt, j, .004, .4), b.inputs['Normal']); return m
        return cache(('betonp', c), f)
    def STRK(c='#b9ae97', zrno=.045):                # čistý drobný štrk
        def f():
            m, nt, b = K.novy('okolie strk ' + c); v = svet(nt); t = nt.nodes.new('ShaderNodeTexVoronoi'); t.inputs['Scale'].default_value = 1 / zrno; nt.links.new(v, t.inputs['Vector']); w = biely_sum(nt, t.outputs['Position']); col = K.mix(nt, 'MULTIPLY', 1.0, K.lin(c), K.rozsah(nt, w, 0, 1, .72, 1.22)); col = K.mix(nt, 'MULTIPLY', 1.0, col, K.rozsah(nt, t.outputs['Distance'], 0, .7, 1.12, .7)); col = K.mix(nt, 'MULTIPLY', 1.0, col, K.rozsah(nt, K.sum_(nt, v, .4, 3), .3, .7, .92, 1.08)); nt.links.new(col, b.inputs['Base Color'])
            b.inputs['Roughness'].default_value = .9; b.inputs['Specular IOR Level'].default_value = .25; nt.links.new(hrb(nt, MO(nt, 'SUBTRACT', 1.0, t.outputs['Distance']), zrno * .5, .8), b.inputs['Normal']); return m
        return cache(('strk', c, zrno), f)
    def spad(nt):                                    # súradnice na strešnej rovine z normály: u po vodorovnej, v po spáde (metre)
        ge = nt.nodes.new('ShaderNodeNewGeometry'); vt = nt.nodes.new('ShaderNodeVectorTransform'); vt.vector_type = 'NORMAL'; vt.convert_from = 'WORLD'; vt.convert_to = 'OBJECT'; nt.links.new(ge.outputs['True Normal'], vt.inputs[0]); nx, ny, nz = sep(nt, vt.outputs[0]); x, y, z = sep(nt, obj_(nt))
        h = MO(nt, 'MAXIMUM', MO(nt, 'SQRT', MO(nt, 'ADD', MO(nt, 'MULTIPLY', nx, nx), MO(nt, 'MULTIPLY', ny, ny))), .001); ex, ey = MO(nt, 'DIVIDE', nx, h), MO(nt, 'DIVIDE', ny, h)
        return MO(nt, 'SUBTRACT', MO(nt, 'MULTIPLY', ex, y), MO(nt, 'MULTIPLY', ey, x)), MO(nt, 'DIVIDE', z, h), ex, ey
    def SKRIDLA(c):                                  # pálená škridla: vlny po spáde, schod medzi radmi, každá škridla trochu iný odtieň
        def f():
            m, nt, b = K.novy('okolie skridla ' + c); u, v, ex, ey = spad(nt); cu, cv = MO(nt, 'DIVIDE', u, .30), MO(nt, 'DIVIDE', v, .36); fu, fv = MO(nt, 'FRACT', cu), MO(nt, 'FRACT', cv)
            vl = MO(nt, 'POWER', MO(nt, 'ABSOLUTE', MO(nt, 'SINE', MO(nt, 'MULTIPLY', cu, pi))), .7); w = biely_sum(nt, vek(nt, MO(nt, 'FLOOR', cu), MO(nt, 'FLOOR', cv), MO(nt, 'ROUND', MO(nt, 'MULTIPLY_ADD', ex, 3.0, ey))))
            col = K.mix(nt, 'MULTIPLY', 1.0, K.lin(c), K.rozsah(nt, w, 0, 1, .82, 1.2)); col = K.mix(nt, 'MULTIPLY', 1.0, col, K.rozsah(nt, vl, 0, 1, .62, 1.12)); col = K.mix(nt, 'MULTIPLY', 1.0, col, K.rozsah(nt, fv, .0, .16, .52, 1.04, True)); col = K.mix(nt, 'MULTIPLY', 1.0, col, K.rozsah(nt, K.sum_(nt, obj_(nt), .45, 3), .3, .7, .9, 1.1)); nt.links.new(col, b.inputs['Base Color'])
            b.inputs['Roughness'].default_value = .7; b.inputs['Specular IOR Level'].default_value = .3; nt.links.new(hrb(nt, MO(nt, 'MULTIPLY_ADD', vl, .6, MO(nt, 'MULTIPLY', fv, -.55)), .035, .9), b.inputs['Normal']); return m
        return cache(('skridla', c), f)
    def PLECH(c, krok_=.5, trap=False):              # falcovaný (tenké stojaté falce) alebo trapézový plech
        def f():
            m, nt, b = K.novy('okolie plech %s%s' % ('trapez ' if trap else '', c)); u, v, ex, ey = spad(nt); q = MO(nt, 'FRACT', MO(nt, 'DIVIDE', u, krok_)); lem = MO(nt, 'ABSOLUTE', MO(nt, 'SUBTRACT', q, .5)); w = biely_sum(nt, vek(nt, MO(nt, 'FLOOR', MO(nt, 'DIVIDE', u, krok_ if not trap else 1.0)), ex, ey))
            h = K.rozsah(nt, lem, .18, .32, 0, 1, True) if trap else K.rozsah(nt, lem, .44, .47, 0, 1, True); col = K.mix(nt, 'MULTIPLY', 1.0, K.lin(c), K.rozsah(nt, w, 0, 1, .94, 1.06)); col = K.mix(nt, 'MULTIPLY', 1.0, col, K.rozsah(nt, h, 0, 1, 1.03, .80 if trap else .66)); col = K.mix(nt, 'MULTIPLY', 1.0, col, K.rozsah(nt, K.sum_(nt, obj_(nt), .35, 3), .3, .7, .94, 1.06)); nt.links.new(col, b.inputs['Base Color'])
            b.inputs['Roughness'].default_value = .42; b.inputs['Specular IOR Level'].default_value = .45; b.inputs['Coat Weight'].default_value = .1; nt.links.new(hrb(nt, h, .03, .8), b.inputs['Normal']); return m
        return cache(('plech', c, trap), f)
    def FOLIA(c):                                    # plochá strecha: hladká fólia s nenápadnými pásmi
        def f():
            m, nt, b = K.novy('okolie folia ' + c); x, y, z = sep(nt, obj_(nt)); p = K.rozsah(nt, MO(nt, 'ABSOLUTE', MO(nt, 'SUBTRACT', MO(nt, 'FRACT', MO(nt, 'DIVIDE', x, 1.6)), .5)), .485, .5, 1, .86); col = K.mix(nt, 'MULTIPLY', 1.0, K.lin(c), p); col = K.mix(nt, 'MULTIPLY', 1.0, col, K.rozsah(nt, K.sum_(nt, obj_(nt), .5, 3), .3, .7, .94, 1.05)); nt.links.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .75; return m
        return cache(('folia', c), f)
    def DREVO(c, sirka=.12, smer='x'): return K.DOSKY(c, smer, sirka)
    OMIET = lambda c: K.OMIETKA(c)
    LAK = lambda c, r=.4: K.plain('okolie lak ' + c, c, r, 0.0, .45, .15)
    def SKLO():
        def f():
            m, nt, b = K.novy('okolie sklo okna'); s = K.sum_(nt, obj_(nt), .9, 2, .5); nt.links.new(K.mix(nt, 'MIX', K.rozsah(nt, s, .4, .62, 0, 1, True), K.lin('#1d272c'), K.lin('#46555c')), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .04; b.inputs['Specular IOR Level'].default_value = .85; return m
        return cache(('sklo',), f)
    def VODA_BAZEN():
        def f():
            m, nt, b = K.novy('okolie voda bazen'); v = svet(nt); w = K.sum_(nt, v, 2.2, 2, .5); nt.links.new(K.mix(nt, 'MIX', K.rozsah(nt, w, .35, .65, 0, 1), K.lin('#3fa6c4'), K.lin('#6cc6da')), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .05; b.inputs['IOR'].default_value = 1.33; nt.links.new(hrb(nt, w, .03, .5), b.inputs['Normal']); return m
        return cache(('bazen',), f)
    def PV():
        def f():
            m, nt, b = K.novy('okolie fotovoltika'); x, y, z = sep(nt, obj_(nt)); b.inputs['Base Color'].default_value = (*K.lin('#1b2740'), 1); b.inputs['Roughness'].default_value = .12; b.inputs['Specular IOR Level'].default_value = .7; b.inputs['Coat Weight'].default_value = .4; return m
        return cache(('pv',), f)
    CIARA = K.plain('okolie ciara', '#e7e5dc', .7, 0, .3); OBR = K.plain('okolie obrubnik', '#bcb6a8', .85, 0, .25); MUR = lambda: OMIET('#ddd3bd'); KRYT = K.plain('okolie krycia doska', '#a7a196', .8, 0, .25); PODH = LAK('#e9e4d8', .6)
    MAT = {'asfalt': ASF, 'asfalt park': ASF, 'dlazba': lambda: DLAZBA('#a49d90', .2, .1, .12), 'beton': lambda: BETONP(), 'strk': lambda: STRK(), 'dlazba svetla': lambda: DLAZBA('#c4bba8', .4, .2, .05), 'dlazba siva': lambda: DLAZBA('#aea89c', .2, .1, .3), 'dlazba tehla': lambda: DLAZBA('#a9745c', .2, .1, .1), 'drevo': lambda: K.PALUBA('#a98560')}

    # ---------------------------------------------------------------- výšky: sieť terénu po metri, nad ňou vyrovnané plochy
    T_ = next((o for o in bpy.data.objects if o.name.startswith('teren foto') and o.type == 'MESH' and 'von' in o.data.attributes), None)
    if T_ is None: print('[foto] okolie: terén sa nenašiel, modul preskočený'); return
    ME = T_.data; nv = len(ME.vertices); V = np.empty(nv * 3, np.float32); ME.vertices.foreach_get('co', V); V = V.reshape(-1, 3); PX, PY = V[:, 0] * S + OX, OY - V[:, 1] * S; JX, IY = np.rint((PX - 2.5) / 10).astype(int), np.rint((PY - 2.5) / 10).astype(int)
    G0 = np.array(ZG[::2, ::2], np.float64); MG = G0.shape[0]; VG = np.array(VON[::2, ::2], np.float64); RI = np.array(RIEKA[::2, ::2], bool); ok_ = (JX >= 0) & (JX < MG) & (IY >= 0) & (IY < MG); H = G0.copy(); A_ = G0.copy(); A_[IY[ok_], JX[ok_]] = V[ok_, 2]; H = np.where(VG < .5, A_, H)
    gx, gy = np.meshgrid(np.arange(MG) * 10 + 2.5, np.arange(MG) * 10 + 2.5)
    def bil(A, x, y):
        u, v = np.clip((np.asarray(x, float) - 2.5) / 10, 0, MG - 1.001), np.clip((np.asarray(y, float) - 2.5) / 10, 0, MG - 1.001); i, j = v.astype(int), u.astype(int); a, b = u - j, v - i
        return (A[i, j] * (1 - a) + A[i, j + 1] * a) * (1 - b) + (A[i + 1, j] * (1 - a) + A[i + 1, j + 1] * a) * b
    def rozmaz(A, k, n=2):                           # opakovaný priemer v okne 2k + 1
        for _ in range(n):
            for ax in (0, 1): B = np.concatenate([np.repeat(np.take(A, [0], ax), k + 1, ax), A, np.repeat(np.take(A, [-1], ax), k, ax)], ax).cumsum(ax); w = 2 * k + 1; A = (np.take(B, range(w, B.shape[ax]), ax) - np.take(B, range(0, B.shape[ax] - w), ax)) / w
        return A
    def vnutri(poly, X=None, Y=None):
        X, Y = (gx, gy) if X is None else (np.asarray(X), np.asarray(Y)); vys_ = np.zeros(X.shape, bool); q = np.asarray(poly, float); j = len(q) - 1; w = (X >= q[:, 0].min()) & (X <= q[:, 0].max()) & (Y >= q[:, 1].min()) & (Y <= q[:, 1].max())      # počíta len body v obdĺžniku okolo plochy
        if not w.any(): return vys_
        X, Y = X[w], Y[w]; c = np.zeros(X.shape, bool)
        for i in range(len(q)):
            (xi, yi), (xj, yj) = q[i], q[j]
            if yi != yj: c ^= ((yi > Y) != (yj > Y)) & (X < (xj - xi) * (Y - yi) / (yj - yi) + xi)
            j = i
        vys_[w] = c; return vys_
    # hlavná cesta: ľavá a pravá biela čiara, os (px), výšky zo skenu; medzi y 1000 a 2290 znížená o 0,6 m ako v susedia.py
    LO = OD.CESTA_LO
    LI = [(2290, 2930), (2400, 2943), (2460, 2949), (2700, 2981), (2760, 2990), (2890, 3011)]; RR = OD.CESTA_RR
    STR = [(2290, 2965), (2400, 2974), (2460, 2981), (2700, 3015), (2760, 3024), (3000, 3061), (3060, 3072), (3400, 3154), (3460, 3172), (3528, 3196), (3632, 3240), (3690, 3271), (3800, 3335), (3900, 3395), (3960, 3433), (4320, 3680), (4440, 3762)]
    PLOT = [(300, 2604), (450, 2624), (600, 2645), (750, 2666), (900, 2687), (1000, 2700), (1060, 2707), (1158, 2724), (1230, 2735), (1300, 2743.5), (1380, 2754), (1480, 2767.5), (1600, 2782), (1790, 2809), (1930, 2826), (2180, 2859), (2260, 2869), (2287, 2871)]
    CHOD = [(1000, 1.9), (1200, 1.85), (1500, 1.85), (1800, 1.82), (1950, 1.77), (2100, 1.59), (2250, 1.28), (2290, 1.15)]; PR0 = [(1000, 1.78), (1200, 1.68), (1500, 1.66), (1800, 1.62), (1950, 1.59), (2100, 1.44), (2250, 1.2), (2290, 1.12)]; PR9 = [(1000, 1.6), (1200, 1.49), (1500, 1.47), (1800, 1.42), (1950, 1.39), (2100, 1.33), (2250, 1.24), (2290, 1.2)]; NIZ = [(1000, 0), (1160, .6), (2080, .6), (2290, 0)]
    lo, ro, li, os_ = (lambda y: ip(y, LO)), (lambda y: ip(y, RR)), (lambda y: ip(y, LI) if 2290 <= y <= 2890 else ip(y, LO)), (lambda y: ip(y, STR))
    YR = np.arange(-20, 4441, 10); GR = rozmaz(G0, 1, 1); zl = np.array([bil(GR, lo(y) + 8, y) for y in YR]); zp = np.array([bil(GR, ro(y) - 8, y) for y in YR]); hl = lambda a: np.convolve(np.pad(a, 12, 'edge'), np.hanning(25) / np.hanning(25).sum(), 'valid'); vn = (YR >= 1000) & (YR <= 2290)
    zl[vn] = [ip(y, PR0) - ip(y, NIZ) for y in YR[vn]]; zp[vn] = [ip(y, PR9) - ip(y, NIZ) for y in YR[vn]]; q_ = np.interp(YR, [960, 1010, 2280, 2340], [0, 1, 1, 0]); zl, zp = zl * q_ + hl(zl) * (1 - q_), zp * q_ + hl(zp) * (1 - q_)
    def zr(y, x): a, b = lo(y), ro(y); t = min(1.25, max(-.35, (x - a) / (b - a))); return float(np.interp(y, YR, zl)) * (1 - t) + float(np.interp(y, YR, zp)) * t      # výška vozovky v bode (x, y) px
    def zch(y): return ip(y, CHOD) - ip(y, NIZ) if 1000 <= y <= 2290 else zr(y, lo(y) - 6) + (.12 if y > 960 else .11)
    plot_x = lambda y: ip(y, PLOT) if y >= 300 else lo(y) - 39
    def lavy(y): return plot_x(y) - 1 if y <= 2290 else min(lo(y) - 26, 2870) if 2500 < y < 2860 else lo(y) - 20      # od – po pásu cesty (chodník až krajnica)
    def pravy(y): return lo(y) + 134 if 990 <= y <= 2270 else ro(y) + (40 if 2300 <= y <= 3560 else 26)
    LV, PV_, ZL_, ZP_ = (np.array([f(y) for y in YR]) for f in (lavy, pravy, lambda y: zr(y, lo(y)), lambda y: zr(y, ro(y)))); yy = np.clip((gy + 20) / 10, 0, len(YR) - 1.001); iy_ = yy.astype(int); LX, PX_ = np.interp(gy.ravel(), YR, LV).reshape(gy.shape), np.interp(gy.ravel(), YR, PV_).reshape(gy.shape)
    aa, bb = np.interp(gy.ravel(), YR, [lo(y) for y in YR]).reshape(gy.shape), np.interp(gy.ravel(), YR, [ro(y) for y in YR]).reshape(gy.shape); tt = np.clip((gx - aa) / (bb - aa), -.35, 1.25); ZC_ = np.interp(gy.ravel(), YR, zl).reshape(gy.shape) * (1 - tt) + np.interp(gy.ravel(), YR, zp).reshape(gy.shape) * tt
    CESTA_M = (gx > LX - 2) & (gx < PX_ + 2); H = np.where(CESTA_M & (VG > .02), ZC_, H)

    # ---------------------------------------------------------------- pásy ulíc: stredová čiara zaoblená a prevzorkovaná po 1,5 m
    def hladko(pts, d=15, zaobli=2):
        q = [np.array(p, float) for p in pts]
        for _ in range(zaobli): q = [q[0]] + [w for a, b in zip(q, q[1:]) for w in (a * .75 + b * .25, a * .25 + b * .75)][1:-1] + [q[-1]] if len(q) > 2 else q
        q = np.array(q); s = np.concatenate([[0], np.hypot(*np.diff(q, axis=0).T).cumsum()]); n = max(2, int(s[-1] / d) + 1); t = np.linspace(0, s[-1], n); return np.stack([np.interp(t, s, q[:, k]) for k in (0, 1)], 1)
    def kolmo(C): d = np.gradient(C, axis=0); d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]; return np.stack([-d[:, 1], d[:, 0]], 1)      # vpravo v smere čiary (px, y na juh)
    def pasik(C, a, b): n = kolmo(C); return np.concatenate([C + n * a * 10, (C + n * b * 10)[::-1]])                                    # mnohouholník medzi odsadeniami a, b (m)
    ULICE = [(m, w, hladko(p)) for m, w, p in OD.ULICE]; CY = hladko(OD.CYKLO, 20); OKR = hladko(OD.OKRUH, 40)
    def obdl(cx, cy, w, h, a, r=0.0): c, s = math.cos(rad(a)), math.sin(rad(a)); w, h = w / 2 + r, h / 2 + r; return [(cx + (x * c - y * s) * 10, cy + (x * s + y * c) * 10) for x, y in ((-w, -h), (w, -h), (w, h), (-w, h))]
    # vyrovnanie: pod všetkým spevneným je terén hladký a o 9 cm nižšie
    MASKA = np.zeros((MG, MG), bool); SVAH = CESTA_M.copy(); ROVNE = [p for _, p in OD.PLOCHY] + SPOJ['asfalt'] + SPOJ['dlazba'] + SPOJ['chodnik'] + [pasik(c, -w / 2, w / 2) for m, w, c in ULICE] + [obdl(x, y, w, d, a, .55) for x, y, w, d, a, t in OD.BAZENY]
    for p in ROVNE: MASKA |= vnutri(p)
    MASKA |= vnutri(pasik(CY, -1.6, 1.6)); q = MASKA.copy(); [q.__ior__(np.roll(MASKA, (i, j), (0, 1))) for i in (-1, 0, 1) for j in (-1, 0, 1)]; HS = rozmaz(H, 1, 2); H = np.where(q & ~CESTA_M, HS, H); vys = lambda x, y: bil(H, x, y)
    # oporný múrik na východnej strane cesty: úseky medzi vjazdmi; terén pod cestou ostane nízko až za múrik a zásyp za ním sa kreslí zvlášť, vo vjazdoch zem plynulo stúpa
    LM_ = np.array([lo(q_) + 134 for q_ in YR]); lmur = lambda y: np.interp(y, YR, LM_); MURY = ((1000, 1284), (1336, 1880), (1932, 1984), (2040, 2079), (2202, 2272)); BRANY = ((1284, 1336), (1880, 1932), (1984, 2040)); HN = H.copy(); om = gx - lmur(gy.ravel()).reshape(gy.shape); vb = np.zeros(gx.shape, bool)
    for a, b in BRANY: vb |= (gy > a - 6) & (gy < b + 6)
    k = np.clip(om / 72, 0, 1); k = k * k * (3 - 2 * k); H = np.where(vb & (om >= -2) & (om < 72), ZC_ * (1 - k) + H * k, H); ZAMUR = (gy > 994) & (gy < 2274) & ~vb & (om > -2) & (om < 14)
    Z = np.where(MASKA, H - .09, H); Z = np.where(CESTA_M | ZAMUR, ZC_ - .22, Z); vnt = (gy > 1160) & (gy < 2290) & (gx > 2640) & (gx <= LX) & (gx > LX - 34); w_ = ok_ & (VG[np.clip(IY, 0, MG - 1), np.clip(JX, 0, MG - 1)] > .02); i_, j_ = IY[w_], JX[w_]; stare = V[w_, 2].copy(); V[w_, 2] = np.where(vnt[i_, j_], stare, Z[i_, j_])
    ME.vertices.foreach_set('co', V.ravel()); ME.update(); DZ = np.zeros((MG, MG)); DZ[i_, j_] = V[w_, 2] - stare

    # ---------------------------------------------------------------- spevnené plochy priliehajú na terén, okraj je zvislý
    def pt(x, y, z): return (*P((x, y)), z)
    def plocha(g, poly, m, dz, okraj=.16, m_okraj=None, krok_=2.0, vyska=vys):
        q = []; poly = [tuple(map(float, p)) for p in poly]
        for a, b in zip(poly, poly[1:] + poly[:1]):
            n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 20)); q += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
        x0, y0 = np.min(q, 0); x1, y1 = np.max(q, 0); s = krok_ * 10; X, Y = np.meshgrid(np.arange(x0 + s / 2, x1, s), np.arange(y0 + s / 2, y1, s)); X, Y = X.ravel(), Y.ravel(); w = vnutri(q, X, Y)
        for dx, dy in ((5, 0), (-5, 0), (0, 5), (0, -5)): w &= vnutri(q, X + dx, Y + dy)
        n = len(q); body = [Vector((a / 10, -b / 10)) for a, b in q] + [Vector((a / 10, -b / 10)) for a, b in zip(X[w], Y[w])]; vv, _, ff, *_r = delaunay_2d_cdt(body, [(i, (i + 1) % n) for i in range(n)], [], 1, 1e-4)
        xy = np.array([v[:] for v in vv]) * [10, -10]; z = vyska(xy[:, 0], xy[:, 1]) + dz; W = np.column_stack([(xy[:, 0] - OX) / S, (OY - xy[:, 1]) / S, z]); g.siet(W, [list(f) for f in ff], m)
        if okraj:
            a = np.array(q); zz = vyska(a[:, 0], a[:, 1]) + dz; p = [pt(*c, h) for c, h in zip(a, zz)]; ob = sum(a[i, 0] * a[(i + 1) % n, 1] - a[(i + 1) % n, 0] * a[i, 1] for i in range(n)) > 0
            for i in range(n): u, w2 = (p[i], p[(i + 1) % n]) if not ob else (p[(i + 1) % n], p[i]); g.quad([(u[0], u[1], u[2] - okraj), (w2[0], w2[1], w2[2] - okraj), w2, u], m_okraj or OBR)
    def pas(g, C, a, b, m, dz=0.0, dzb=None, vyska=vys, stl=None, klen=0.0):                                                          # pás medzi odsadeniami a, b od čiary C
        n = kolmo(C); k = stl or max(1, round(abs(b - a) / 1.5)); T = np.linspace(a, b, k + 1); Q = np.stack([C + n * t * 10 for t in T], 1); z = vyska(Q[..., 0], Q[..., 1]) + np.linspace(dz, dz if dzb is None else dzb, k + 1)[None] + klen * (1 - ((T - (a + b) / 2) / ((b - a) / 2)) ** 2)[None]
        W = np.stack([(Q[..., 0] - OX) / S, (OY - Q[..., 1]) / S, z], -1).reshape(-1, 3); r, i = np.meshgrid(np.arange(len(C) - 1), np.arange(k), indexing='ij'); o = (r * (k + 1) + i).ravel(); F = np.stack([o, o + 1, o + k + 2, o + k + 1], 1); F = F if b > a else F[:, ::-1]; g.siet(W, F, m)
    def hrana(g, C, a, sir, hore, m, dole=.18, vys=vys):                                                                                       # obrubník: tri steny pozdĺž čiary
        n = kolmo(C); sg = 1 if sir > 0 else -1; A, B = C + n * a * 10, C + n * (a + sir) * 10; z = np.minimum(vys(A[:, 0], A[:, 1]), vys(B[:, 0], B[:, 1])) + hore; L_ = [np.stack([(q[:, 0] - OX) / S, (OY - q[:, 1]) / S, h], 1) for q, h in ((A, z - dole), (A, z), (B, z), (B, z - dole))]
        W = np.concatenate(L_); N = len(C); o = np.arange(N - 1); F = np.concatenate([np.stack([k * N + o, k * N + o + 1, (k + 1) * N + o + 1, (k + 1) * N + o], 1) for k in range(3)]); g.siet(W, F if sg > 0 else F[:, ::-1], m)
    g = GB()
    for i, (m, p) in enumerate(OD.PLOCHY): plocha(g, p, MAT[m](), .030 + .0006 * i)
    # Odborárska, vjazd do kempu, parkovisko a ústia ulíc sú jedna plocha so zaoblenými nárožiami; pri hlavnej ceste klesne tesne pod jej asfalt
    def zrv(x, y): a, b = (np.interp(y, *np.array(q, float).T) for q in (LO, RR)); t = np.clip((x - a) / (b - a), -.35, 1.25); return np.interp(y, YR, zl) * (1 - t) + np.interp(y, YR, zp) * t
    def od_hranice(x, y):                            # metre od hranice kempu pri bráne, vnútri záporné
        q = np.array(OD.HRANICA + OD.HRANICA[:1], float); d = np.full(np.shape(x), 1e9)
        for a, b in zip(q, q[1:]): u = b - a; t = np.clip(((x - a[0]) * u[0] + (y - a[1]) * u[1]) / (u @ u), 0, 1); d = np.minimum(d, np.hypot(x - a[0] - t * u[0], y - a[1] - t * u[1]) / 10)
        return np.where(vnutri(OD.HRANICA, x, y), -d, d)
    def vys_ul(x, y):                                # výška asfaltu: na hranici kempu v rovine s jeho asfaltom, na ulici 9 cm nad zníženou zemou, pri hlavnej ceste tesne pod jej asfaltom
        x, y = np.asarray(x, float), np.asarray(y, float); k = np.clip((x - np.interp(y, *np.array(LO, float).T) + 60) / 46, 0, 1) * ((y > 2262) & (y < 2560)); k = k * k * (3 - 2 * k); h = np.clip((od_hranice(x, y) + 1.5) / 6, 0, 1); h = h * h * (3 - 2 * h); return (vys(x, y) + .012 + .076 * h) * (1 - k) + (zrv(x, y) - .007) * k
    for q in SPOJ['asfalt']: plocha(g, q, ASF(), .0, vyska=vys_ul)
    for q in SPOJ['dlazba']: plocha(g, q, MAT['dlazba'](), .078)
    for q in SPOJ['chodnik']: plocha(g, q, DLAZBA('#b3ac9f', .2, .1, .1), .105, vyska=lambda x, y: vys_ul(x, y) - .07 * np.clip((2308 - y) / 18, 0, 1))
    for q in SPOJ['obrubnik']: hrana(g, np.array(q), -.07, .14, .047, OBR, .2, vys_ul)
    for q in SPOJ['prah']: hrana(g, np.array(q), -.06, .12, .008, OBR, .2, vys_ul)
    for i, (m, w, C) in enumerate(ULICE):
        if i < 4: continue                           # tieto štyri ulice sú už v spojených plochách
        dz = .078 + .005 * (i % 6)
        if m == 'strk' and w < 2.5: [pas(g, C, s * w / 2, s * (w / 2 - .75), MAT[m](), .022 + .0018 * i, stl=1) for s in (-1, 1)]; continue      # poľná cesta: dve čisté koľaje, medzi nimi tráva
        pas(g, C, -w / 2, w / 2, MAT[m](), dz, klen=.03 if w > 4 else 0)
        if m in ('dlazba', 'asfalt') and w > 4: [hrana(g, C, s * w / 2, s * .14, dz + (.05 if m == 'dlazba' else .02), OBR) for s in (-1, 1)]
    CV = CY[(CY[:, 1] > 6) & (CY[:, 1] < 4392) & (CY[:, 0] > 6)]; pas(g, CV, -1.35, 1.35, ASF(), .055, klen=.02); [pas(g, CV, s * 1.35, s * 1.62, STRK('#b3a98f'), .04, .0, stl=1) for s in (-1, 1)]
    # parkovisko pri ceste a pred hotelom: biele čiary státí
    def ciara2(g, a, b, w=.12, dz=.0, vyska=vys): a, b = np.array(a, float), np.array(b, float); n = max(1, int(np.hypot(*(b - a)) / 20)); pas(g, a + (b - a) * np.linspace(0, 1, n + 1)[:, None], -w / 2, w / 2, CIARA, dz, vyska=vyska, stl=1)
    ph_ = lambda y: float(np.interp(y, (3880, 4056, 4160, 4287, 4350), (3295, 3429, 3475, 3526, 3538)))      # východný okraj parkoviska
    for t in range(3, 16): y = 3968 + 24.8 * t; ciara2(g, (ph_(y) - 50, y + 11), (ph_(y) - 4, y), .1, .075)
    for t in range(14): ciara2(g, (1400 + t * 25, 2642), (1401 + t * 25, 2692), .1, .085)
    g.obj('okolie ulice', KOL, True); krok('ulice')

    # ---------------------------------------------------------------- hlavná cesta v celej dĺžke
    g = GB(); YS = list(range(-20, 4441, 20)); AC = ASF(); ACH = DLAZBA('#b3ac9f', .2, .1, .1); KR = STRK('#b7ac96', .035)
    def pruh(y0, y1, fa, fb, m, st=20):                  # fa, fb: y → (x px, z)
        ys = [y0 + (y1 - y0) * k / max(1, round((y1 - y0) / st)) for k in range(max(1, round((y1 - y0) / st)) + 1)]; A, B = [pt(fa(y)[0], y, fa(y)[1]) for y in ys], [pt(fb(y)[0], y, fb(y)[1]) for y in ys]; n = len(ys); o = np.arange(n - 1); g.siet(np.array(A + B), np.stack([o, o + 1, n + o + 1, n + o], 1), m)
    na = lambda f, dz=0.0: (lambda y: (f(y), zr(y, f(y)) + dz)); zem_ = lambda f, dz=0.0: (lambda y: (f(y), float(vys(f(y), y)) + dz)); od = lambda f, k: (lambda y: f(y) + k)
    for a, b in ((0, .34), (.34, .67), (.67, 1)): pruh(-20, 4440, na(lambda y: lo(y) - 6 + (ro(y) + 15 - lo(y)) * a), na(lambda y: lo(y) - 6 + (ro(y) + 15 - lo(y)) * b), AC)
    pruh(-20, 2290, lambda y: (plot_x(y) - 1, zch(y)), lambda y: (lo(y) - 7.5, zch(y) - .03), ACH); pruh(-20, 2290, lambda y: (lo(y) - 7.5, zch(y) - .015), lambda y: (lo(y) - 6, zch(y) - .015), OBR); pruh(-20, 2290, lambda y: (lo(y) - 6, zch(y) - .015), lambda y: (lo(y) - 5.9, zr(y, lo(y) - 6) - .02), OBR)
    zb = lambda y: zr(y, ro(y) + 9)                       # východná strana: pri kempe krajnica po múrik, južne od vjazdu chodník
    pruh(-20, 1000, lambda y: (ro(y) + 9, zb(y) - .004), zem_(od(ro, 24), .02), KR); pruh(1000, 2272, lambda y: (ro(y) + 9, zb(y) - .004), lambda y: (lo(y) + 134, zb(y) + .05), KR)
    pruh(2300, 3500, lambda y: (ro(y) + 9, zb(y) - .02), lambda y: (ro(y) + 9.2, zb(y) + .1), OBR); pruh(2300, 3500, lambda y: (ro(y) + 9.2, zb(y) + .1), lambda y: (ro(y) + 10.6, zb(y) + .1), OBR); pruh(2300, 3500, lambda y: (ro(y) + 10.6, zb(y) + .09), lambda y: (ro(y) + 34, zb(y) + .10), ACH); pruh(2300, 3500, lambda y: (ro(y) + 34, zb(y) + .10), lambda y: (ro(y) + 35, zb(y) - .1), OBR)
    pruh(2272, 2300, lambda y: (ro(y) + 9, zb(y)), lambda y: (ro(y) + 34, zb(y) + .03), AC); pruh(3500, 4440, lambda y: (ro(y) + 9, zb(y) - .004), zem_(od(ro, 24), .02), KR)
    pruh(2505, 4440, zem_(od(lo, -16), .02), lambda y: (lo(y) - 6, zr(y, lo(y) - 6) - .004), KR); zz = lambda y: lo(y) - 7.6 - 18.4 * float(np.interp(y, *KZ))      # na koncoch sa chodník plynulo zúži
    KZ = (np.linspace(2520, 2860, 35), np.minimum(1, np.minimum(np.linspace(0, 340, 35), np.linspace(340, 0, 35)) / 70)); KZ = (KZ[0], KZ[1] ** 2 * (3 - 2 * KZ[1])); pruh(2520, 2860, lambda y: (zz(y), zr(y, lo(y) - 6) + .11), lambda y: (lo(y) - 7.5, zr(y, lo(y) - 6) + .1), ACH); pruh(2520, 2860, lambda y: (lo(y) - 7.5, zr(y, lo(y) - 6) + .105), lambda y: (lo(y) - 6, zr(y, lo(y) - 6) + .105), OBR); pruh(2520, 2860, lambda y: (lo(y) - 6, zr(y, lo(y) - 6) + .105), lambda y: (lo(y) - 5.9, zr(y, lo(y) - 6) - .02), OBR)
    # čiary
    def cx(f, d, y0, y1, w=1.4): pruh(y0, y1, na(od(f, d - w / 2), .012), na(od(f, d + w / 2), .012), CIARA)
    cx(lo, 0, -20, 2230, 1.6); d1 = lambda y: lo(y) + ip(y, [(0, 31), (1000, 27), (1380, 26)]); cx(d1, 0, 1380, 2230); cx(ro, -.5, 1400, 2230); cx(lambda y: lo(y) + 58, 0, 1950, 2230)
    for y in range(-10, 1370, 53): cx(d1, 0, y, y + 30)
    for y in range(-20, 1390, 22): cx(ro, -.5, y, y + 15)
    for y in range(-10, 1940, 100): cx(lambda y: lo(y) + 61, 0, y, y + 33)
    cx(ro, 0, 2290, 3500, 1.5); cx(ro, 0, 3575, 4440, 1.5); cx(li, 0, 2890, 3500, 1.5); cx(li, 0, 3690, 4440, 1.5); cx(lo, 0, 2480, 2890, 1.5); cx(os_, 0, 2990, 3500, 1.3); cx(os_, 0, 3580, 3900, 1.3)
    for y in range(2300, 2475, 14): cx(lo, 0, y, y + 8)
    for y in range(2480, 2885, 30): cx(li, 0, y, y + 16)
    for y in range(2300, 2980, 60): cx(os_, 0, y, y + 34)
    for y in range(3910, 4430, 60): cx(os_, 0, y, y + 34)
    for y in range(3580, 3690, 14): cx(lo, 0, y, y + 8)
    for k in range(10): cx(lo, 8 + k * 9 - 4 + 4, 2236, 2277, 5)
    for k in range(6): cx(lambda y: lo(3530) + 9 + (y - 3530) * .33, k * 10, 3511 - k * 2, 3549 - k * 2, 5)
    for yc, d in ((1403, 44), (1718, 14), (640, 15), (820, 46)):                                                                       # šípky v pruhoch
        cx(lo, d, yc - 24, yc + 14, 2.0); x = lo(yc + 14) + d; g.quad([pt(a, b, zr(b, a) + .013) for a, b in ((x + 5, yc + 12), (x - 5, yc + 12), (x, yc + 36))][::-1], CIARA)
    for yc, d in ((1560, 74), (930, 76), (2080, 74)): cx(lo, d, yc - 14, yc + 24, 2.0); x = lo(yc - 14) + d; g.quad([pt(a, b, zr(b, a) + .013) for a, b in ((x + 5, yc - 12), (x - 5, yc - 12), (x, yc - 36))], CIARA)
    g.obj('okolie hlavna cesta', KOL, True)
    # múriky pri ceste: hladká omietka, stĺpiky a krycia doska; pri vjazdoch voľný priechod medzi stĺpikmi
    g = GB(); MU = MUR()
    def murik(a, b, z0, z1, hr=.14, m=None, dos=True, stlp=True):
        a, b = Vector(a), Vector(b); d = b - a; an = math.atan2(d.y, d.x); c = (a + b) / 2; g.box(c, d.length, hr, z0, z1, an, m or MU)
        if dos: g.box(c, d.length + .02, hr + .1, z1, z1 + .05, an, KRYT)
        if stlp: g.box(a, .32, .32, z0, z1 + .12, an, m or MU); g.box(a, .4, .4, z1 + .12, z1 + .18, an, KRYT)
    YM = np.arange(1000, 2273, 4.0); zem_m = lambda y: max(float(bil(HN, lmur(y) + q_, y)) for q_ in (15, 25, 38)); VM = np.array([max(zr(y, lo(y) + 98) + 1.0, zem_m(y) + .28) for y in YM]); VM = np.max([np.roll(np.pad(VM, 9, 'edge'), q_)[9:-9] for q_ in range(-8, 9)], 0); vrch = lambda y: math.ceil(np.interp(y, YM, VM) / .16) * .16      # výška múrika sa mení len v malých pravidelných schodoch
    for a, b in MURY:
        ys = np.linspace(a, b, max(1, round((b - a) / 26)) + 1)
        for y0, y1 in zip(ys, ys[1:]): murik(P((float(lmur(y0)), y0)), P((float(lmur(y1)), y1)), zr(y0, lo(y0) + 98) - .3, vrch((y0 + y1) / 2))
    for a, b in BRANY:                               # vo vjazde stĺpik a krátke krídlo, ktoré drží zásyp
        for y, s_ in ((a, -1), (b, 1)):
            x = float(lmur(y)); q = P((x, y)); zd = zr(y, lo(y) + 98); g.box(q, .4, .4, zd - .3, zd + 1.6, 0, MU); g.box(q, .5, .5, zd + 1.6, zd + 1.67, 0, KRYT); zk = max(float(bil(HN, x + q_, y + s_ * 10)) for q_ in (15, 30, 44)) + .2; murik(P((x, y)), P((x + 48, y + s_ * 1.5)), zd - .3, zk, stlp=False)
    for y0, y1 in zip(range(300, 1060, 26), range(326, 1086, 26)): a, b = P((plot_x(y0), y0)), P((plot_x(min(y1, 1060)), min(y1, 1060))); z = zch(y0); murik(a, b, z - 1.4, z + 1.75)
    g.obj('okolie muriky', KOL); krok('cesta')

    # ---------------------------------------------------------------- domy: bloky so strechami, ktoré sa prenikajú; okná, dvere, odkvapy, komíny
    FARBY_DV = ('#5d4433', '#3f4a50', '#6b3b2e', '#e8e4da', '#4d5f4c'); OTV = ('#f1efe8', '#6a4a35', '#4a4f53')
    def tlm(c):                                      # sýte červené škridly stlmí do pálenej hliny, v slnku by svietili
        r, g_, b_ = (int(c[i:i + 2], 16) for i in (1, 3, 5)); k = .32 if r > 1.75 * g_ else .16 if r > 1.35 * g_ else 0; return '#' + ''.join('%02x' % int((v * (1 - k) + w * k) * (1 - k * .3)) for v, w in zip((r, g_, b_), (0x8c, 0x70, 0x60)))
    def krytina(k): t, c = k.split('#'); c = '#' + c; c = tlm(c) if t == 'S' else c; return {'S': SKRIDLA, 'P': PLECH, 'R': FOLIA, 'Z': FOLIA}[t](c) if t in 'SPRZ' else PLECH(c, .25, True) if t == 'T' else K.OBKLAD(c, 'x', .12)
    def tmavsia(c, k=.8): return '#' + ''.join('%02x' % min(255, int(int(c[i:i + 2], 16) * k)) for i in (1, 3, 5))
    def doska(g, q, hr, m, spodok, celo):            # strešná rovina s hrúbkou: q = 3 alebo 4 body vrchu proti smeru hodín
        q = [Vector(p) for p in q]; g.quad(q, m); d = Vector((0, 0, -hr)); g.quad([p + d for p in reversed(q)], spodok)
        for a, b in zip(q, q[1:] + q[:1]): g.quad([a + d, b + d, b, a], celo)
    def strecha(g, b, m, farba, druh, otvor=False):  # b = (x, y, w, d, odkvap, hrebeň, tvar) v osiach domu, y na sever; vráti funkciu výšky
        x, y, w, d, e, r, t = b; hr = .13 if druh == 'S' else .08; dz = .1; o = .5 if druh == 'S' and w * d > 40 else .28 if druh != 'T' else .35; sp = PODH if druh in 'SZ' else LAK('#d8d9d6', .5); ce = LAK(tmavsia(farba, .72) if druh != 'S' else '#e4ddcf', .5); T = TR((x, y, 0)); hreb = LAK(tmavsia(farba, .9), .6) if druh == 'S' else LAK(tmavsia(farba, .85)); M = lambda *p: T @ Vector(p)
        def zlab(a, c, von):                         # odkvapový žľab a dva zvody
            zk = K.plain('okolie zlab', '#8f9698', .4, .4, .5) if druh != 'S' else LAK('#6f6257' if farba not in ('#454a50', '#4a4e54', '#4e535a', '#565a60') else '#5b6064', .45); a, c = Vector(a), Vector(c); v = Vector((*von, 0)); q = v * .06 + Vector((0, 0, -hr - .01)); g.rura([a + q, c + q], .065, zk, 6)
            for p, s in ((a, 1), (c, -1)): n = (c - a).normalized() * s; w_ = p + n * (o + .12) - v * (o - .05); g.rura([p + n * (o + .12) + q, Vector((w_.x, w_.y, p.z - .45)), Vector((w_.x, w_.y, .1))], .04, zk, 5)
        if t in 'xy':
            if t == 'y': T = T @ RZ(pi / 2); w, d = d, w
            s = (r - e) / (d / 2); W, D = w / 2 + (.35 if druh != 'T' else .2), d / 2 + o; ze = e - o * s + dz; zr_ = r + dz
            for k in (-1, 1): q = [M(-W, k * D, ze), M(W, k * D, ze), M(W, 0, zr_), M(-W, 0, zr_)]; doska(g, q if k < 0 else q[::-1], hr, m, sp, ce)
            if not otvor: [zlab(M(-W, k * D, ze), M(W, k * D, ze), (T.to_3x3() @ Vector((0, k, 0)))[:2]) for k in (-1, 1)]
            g.rura([M(-W - .02, 0, zr_ - .02), M(W + .02, 0, zr_ - .02)], .11 if druh == 'S' else .07, hreb, 8); Ti = T.inverted()
            return lambda p: (lambda q: r - abs(q.y) * s + dz if abs(q.x) <= W and abs(q.y) <= D else -9)(Ti @ Vector((p[0], p[1], 0)))
        if t == 'h':
            if d > w: T = T @ RZ(pi / 2); w, d = d, w
            s = (r - e) / (d / 2); W, D = w / 2 + o, d / 2 + o; L = max(0, w / 2 - d / 2); ze = e - o * s + dz; zr_ = r + dz; a, b_, c, d_ = M(-W, -D, ze), M(W, -D, ze), M(W, D, ze), M(-W, D, ze); u, v = M(-L, 0, zr_), M(L, 0, zr_)
            for q in ([a, b_, v, u], [c, d_, u, v]) if L > .05 else ([a, b_, u], [c, d_, u]): doska(g, q, hr, m, sp, ce)
            for q in ([b_, c, v], [d_, a, u]): doska(g, q, hr, m, sp, ce)
            for p, q in ((a, u), (d_, u), (b_, v), (c, v)) + (((u, v),) if L > .05 else ()): g.rura([p + Vector((0, 0, -.01)), q + Vector((0, 0, -.01))], .1, hreb, 7)
            R3 = T.to_3x3(); [zlab(p, q, (R3 @ Vector(n))[:2]) for p, q, n in ((a, b_, (0, -1, 0)), (c, d_, (0, 1, 0)))]; Ti = T.inverted()
            return lambda p: (lambda q: min(r - abs(q.y) * s, r - max(0, abs(q.x) - L) * s) + dz if abs(q.x) <= W and abs(q.y) <= D else -9)(Ti @ Vector((p[0], p[1], 0)))
        if t in 'nsvz':
            n = {'n': (0, 1), 's': (0, -1), 'v': (1, 0), 'z': (-1, 0)}[t]; W, D = w / 2 + o, d / 2 + o; ll = d if n[1] else w; f = lambda a, b_: e + (r - e) * ((a * n[0] + b_ * n[1]) / ll + .5) + dz; doska(g, [M(a, b_, f(a, b_)) for a, b_ in ((-W, -D), (W, -D), (W, D), (-W, D))], hr, m, sp, ce)
            if not otvor: q = {'n': ((-W, -D), (W, -D)), 's': ((-W, D), (W, D)), 'v': ((-W, -D), (-W, D)), 'z': ((W, -D), (W, D))}[t]; zlab(M(*q[0], f(*q[0])), M(*q[1], f(*q[1])), (-n[0], -n[1]))
            return lambda p: f(p[0] - x, p[1] - y) if abs(p[0] - x) <= W and abs(p[1] - y) <= D else -9
        at = 0 if otvor else .32; ov = .3 if otvor else .05; W, D = w / 2 + ov, d / 2 + ov                                         # plochá: atika s oplechovaním, vnútri fólia
        if otvor: g.box((x, y), W * 2, D * 2, e - .02, e + .14, 0, ce); g.quad([M(-W + .05, -D + .05, e + .145), M(W - .05, -D + .05, e + .145), M(W - .05, D - .05, e + .145), M(-W + .05, D - .05, e + .145)], m)
        else:
            g.quad([M(-W, -D, e), M(W, -D, e), M(W, D, e), M(-W, D, e)], m); kr = LAK('#8b9092' if druh != 'Z' else '#6d7274', .4); wm = OMIET('#eeebe2')
            for c, sx, sy in (((x, y - D + .13), 2 * W, .26), ((x, y + D - .13), 2 * W, .26), ((x - W + .13, y), .26, 2 * D - .52), ((x + W - .13, y), .26, 2 * D - .52)): g.box(c, sx, sy, e - .02, e + at, 0, wm); g.box(c, sx + .06, sy + .06, e + at, e + at + .04, 0, kr)
        return lambda p: e + (.145 if otvor else .0) if abs(p[0] - x) <= W and abs(p[1] - y) <= D else -9
    def sikmo(fz, x, y):                             # matica ležiaca na streche v bode (x, y): os Z kolmá na strechu, Y hore po spáde
        z = fz((x, y)); gx_, gy_ = (fz((x + .1, y)) - fz((x - .1, y))) / .2, (fz((x, y + .1)) - fz((x, y - .1))) / .2; n = Vector((-gx_, -gy_, 1)).normalized(); up = Vector((gx_, gy_, gx_ ** 2 + gy_ ** 2)); up = up.normalized() if up.length > .01 else Vector((0, 1, 0)); X = up.cross(n); M = Matrix((X, up, n)).transposed().to_4x4(); M.translation = (x, y, z); return M
    PODORYSY = []
    def dom(d):
        g = GB(); ang = -rad(d['uhol']); c0 = Vector(P(d['bloky'][0][:2])); Ri = RZ(-ang); lok = lambda p: (Ri @ Vector((*(Vector(P(p)) - c0), 0)))[:2]; druh, far = d['krytina'][0], '#' + d['krytina'].split('#')[1]; BL = [(*lok(b[:2]), *b[2:]) for b in d['bloky']]; otvor = d.get('otvor')
        ro_ = [p for b in d['bloky'] for p in obdl(b[0], b[1], b[2], b[3], d['uhol'])]; PODORYSY.extend(obdl(b[0], b[1], b[2], b[3], d['uhol'], .2) for b in d['bloky']); zz = vys(*np.array(ro_).T); z0 = float(zz.mean() + (zz.max() - zz.mean()) * .35) + .06 if not d.get('hala') else float(zz.mean()) + .05; dno = float(zz.min()) - z0 - .4
        m1 = krytina(d['krytina']); m2 = krytina(d['krytina2']) if 'krytina2' in d else m1; vn_ = lambda p, okrem, r=.02: any(i != okrem and abs(p[0] - b[0]) < b[2] / 2 + r and abs(p[1] - b[1]) < b[3] / 2 + r for i, b in enumerate(BL)); fz = []; sk, rm = SKLO(), LAK(OTV[2 if d['stena'] == '#f3f1ea' or far in ('#454a50', '#4a4e54') else R_.choice((0, 0, 1))], .4); BIEL = d['stena'] not in ('#efebe1', '#f3f1ea')
        chata = max(b[2] * b[3] for b in BL) < 60; ws = (K.OBKLAD(d['stena'], 'zvislo', .13) if d['stena'] in ('#8a6f55', '#7d5a48', '#c9b48f', '#cdbfa6', '#cfc7b6') else PLECH(d['stena'], .2, True) if d['stena'] in ('#66806a', '#8b9396', '#6f7d6a', '#5a5f63', '#2f6a58') else OMIET(d['stena'])) if d['stena'] else None
        for i, b in enumerate(BL):
            x, y, w, h, e, r, t = b; sm = m2 if (i and 'krytina2' in d) else m1; sf = '#' + (d['krytina2'] if (i and 'krytina2' in d) else d['krytina']).split('#')[1]; sd = (d['krytina2'] if (i and 'krytina2' in d) else d['krytina'])[0]; fz.append(strecha(g, b, sm, sf, sd, otvor)); X0, X1, Y0, Y1 = x - w / 2, x + w / 2, y - h / 2, y + h / 2
            if otvor:
                pm = LAK('#5b6064') if d['krytina'][0] != 'D' else K.OBKLAD('#8a6a4c', 'zvislo', .1); nx, ny = max(1, round(w / 3.6)), max(1, round(h / 3.6))
                for a in range(nx + 1):
                    for c in range(ny + 1):
                        if a in (0, nx) or c in (0, ny): q = (X0 + .1 + (w - .2) * a / nx, Y0 + .1 + (h - .2) * c / ny); g.box(q, .12, .12, dno, max(e, fz[-1](q)) - .06, 0, pm)
                continue
            hz = {(-1, -1): e, (1, -1): e, (1, 1): e, (-1, 1): e}
            if t in 'nsvz': n = {'n': (0, 1), 's': (0, -1), 'v': (1, 0), 'z': (-1, 0)}[t]; hz = {k: r if k[0] * n[0] + k[1] * n[1] > 0 else e for k in hz}
            Q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; B = [(x + a * w / 2, y + c * h / 2) for a, c in Q]
            for k in range(4):                       # steny, sokel, štíty, okná
                a, c = B[k], B[(k + 1) % 4]; ha, hc = hz[Q[k]], hz[Q[(k + 1) % 4]]; g.quad([(*a, dno), (*c, dno), (*c, hc), (*a, ha)], ws); L = math.dist(a, c); u = Vector(((c[0] - a[0]) / L, (c[1] - a[1]) / L)); nn = Vector((u.y, -u.x)); an = math.atan2(u.y, u.x); stit = (t == 'x' and k in (1, 3)) or (t == 'y' and k in (0, 2))
                g.box((Vector(a) + Vector(c)) / 2, L + .06, .06, dno, .32, an, KRYT if not d.get('hala') else OBR)
                if stit: g.quad([(*a, e), (*c, e), (*((Vector(a) + Vector(c)) / 2), r)], ws)
                if chata and min(w, h) < 4.5 or t in 'nsvz' and e < 2.4: continue
                hala = d.get('hala'); kr = 5.2 if hala else 3.0; ww, wh, zs = (2.6, 1.0, min(ha, hc) - 1.5) if hala else (1.25, 1.35, .95) if not chata else (.95, 1.0, 1.05); n_ = max(1, int((L - 1.2) / kr)); pod = [0] if hala else [f for f in range(3) if zs + f * 2.8 + wh < min(ha, hc) - .1 + (0 if not stit else (r - e) * .5)]
                for f in pod:
                    m_ = n_ if zs + f * 2.8 + wh < min(ha, hc) else max(1, int(L * .4 / 2.6))
                    for j in range(m_):
                        s_ = L * ((j + .5) / m_ if m_ == n_ else .5 + (j - (m_ - 1) / 2) * 2.2 / L); p = Vector(a) + u * s_; q = p + nn * .35; gl = c0 + (RZ(ang) @ Vector((*q, 0))).to_2d(); gp = (gl.x * S + OX, OY - gl.y * S)
                        if any(vn_(p + nn * .3 + u * o_, i) for o_ in (-.75, 0, .75)) or any(abs(lx - p.x) + abs(ly - p.y) < 1.75 for lx, ly in OTVORY) and f == 0: continue
                        if any(vnutri(o_, np.array(gp[0]), np.array(gp[1])) for o_ in CUDZIE if o_ is not None): continue
                        z_ = zs + f * 2.8 + .1; W = ww + (.55 if not hala and not chata and (j + k + f) % 4 == 1 else 0); okno(g, p, nn, u, an, W, wh, z_, sk, rm if not hala else LAK('#e6e8e6'), OMIET('#f6f3ea') if BIEL and not hala and not chata else None, KRYT)
        FZ = lambda p: max(f(p) for f in fz)
        if not otvor:
            for (x, y), k in [(lok(p), 'd') for p in d.get('dvere', [])] + [(lok(p), 'g') for p in d.get('garaz', [])] + [(lok(p), 'v') for p in d.get('vrata', [])]: p, nn, u, an, e = najblizsia(BL, x, y); dvere(g, p, nn, u, an, k, e, R_)
        for p in d.get('kom', []): x, y = lok(p); z = FZ((x, y)); zh = max(z + .9, max(b[5] for b in BL) + .65); cm = OMIET('#e8e0d0') if BIEL else OMIET('#b9674c' if druh == 'S' else '#d9d4c8'); g.box((x, y), .62, .5, z - .6, zh, 0, cm); g.box((x, y), .76, .64, zh, zh + .07, 0, KRYT); [g.cyl(TR((x + o_, y, zh + .16)), .09, .09, .2, 10, LAK('#8c8f90')) for o_ in (-.14, .14)]
        for p in d.get('svetl', []):
            x, y = lok(p); M = sikmo(FZ, x, y)
            if any(b[6] == 'r' and abs(x - b[0]) < b[2] / 2 and abs(y - b[1]) < b[3] / 2 for b in BL): g.mat_box(M @ TR((0, 0, .16)) @ DG(1.5, 1.1, .32), LAK('#e4e5e2')); g.mat_box(M @ TR((0, 0, .335)) @ DG(1.3, .9, .04), sk)
            else: g.mat_box(M @ TR((0, 0, .035)) @ DG(.94, 1.34, .1), LAK('#50565a')); g.mat_box(M @ TR((0, 0, .07)) @ DG(.76, 1.14, .05), sk)
        for x, y, nx, ny in d.get('fv', []): M = sikmo(FZ, *lok((x, y))); panely(g, M @ TR((0, 0, .1 if BL[0][6] != 'r' else .28)) @ (RX(rad(8)) if BL[0][6] == 'r' else Matrix()), nx, ny)
        for p in d.get('vik', []):
            x, y = lok(p); M = sikmo(FZ, x, y); f = -Vector((M[0][1], M[1][1])).normalized(); an = math.atan2(f.y, f.x) - pi / 2 + pi; z = M.translation.z; Q = TR((x, y, z)) @ RZ(math.atan2(f.y, f.x) + pi / 2); g.mat_box(Q @ TR((0, .5, .55)) @ DG(1.9, 2.6, 2.1), ws)
            for s_ in (-1, 1): q = [Q @ Vector(v) for v in ((0, -1.15, 2.35), (0, 2.6, 2.35), (s_ * 1.3, 2.6, 1.45), (s_ * 1.3, -1.15, 1.45))]; doska(g, q if s_ < 0 else q[::-1], .1, m1, PODH, LAK('#e4ddcf', .5))
            g.quad([Q @ Vector(v) for v in ((-.95, -.8, 1.6), (.95, -.8, 1.6), (0, -.8, 2.3))], ws); g.mat_box(Q @ TR((0, -.82, .8)) @ DG(1.24, .08, 1.24), LAK('#f1efe8')); g.mat_box(Q @ TR((0, -.86, .8)) @ DG(1.04, .06, 1.04), sk); g.mat_box(Q @ TR((0, -.9, .8)) @ DG(.05, .04, 1.04), LAK('#f1efe8'))
        o = g.obj('okolie dom ' + d['meno'], KOL); o.location = (*c0, z0); o.rotation_euler = (0, 0, ang); return o
    def okno(g, p, nn, u, an, w, h, z, sk, rm, sam, par):
        bx = lambda dx, dn, sx, sy, a, b, m: g.box(p + u * dx + nn * dn, sx, sy, a, b, an, m)
        if sam: bx(0, .01, w + .3, .05, z - .14, z + h + .14, sam)
        bx(0, .03, w, .07, z, z + h, rm); n = 1 if w < 1.05 else 2 if w < 1.6 else 3; f = .07; W = (w - f * (n + 1)) / n
        for i in range(n): bx(-w / 2 + f + W / 2 + i * (W + f), .045, W, .06, z + f, z + h - f, sk)
        bx(0, .08, w + .12, .18, z - .05, z - .01, par)
    def najblizsia(BL, x, y):                        # najbližšia vonkajšia stena k bodu
        best = None
        for i, (bx, by, w, h, e, *_) in enumerate(BL):
            for n in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ho = (w if n[0] else h) / 2; dl = (h if n[0] else w) / 2; v = ((x - bx) * n[0] + (y - by) * n[1]) - ho; s = (x - bx) * -n[1] + (y - by) * n[0]; ex = max(0, abs(s) - dl + .8); s = max(-dl + .8, min(dl - .8, s)); D_ = abs(v) + ex * 2; p = Vector((bx + n[0] * ho - n[1] * s, by + n[1] * ho + n[0] * s))
                if any(j != i and abs(p.x + n[0] * .2 - b[0]) < b[2] / 2 and abs(p.y + n[1] * .2 - b[1]) < b[3] / 2 for j, b in enumerate(BL)): D_ += 5
                if best is None or D_ < best[0]: best = (D_, p, Vector(n), Vector((-n[1], n[0])), e)
        _, p, n, u, e = best; return p, n, u, math.atan2(u.y, u.x), e
    def dvere(g, p, nn, u, an, k, e, R):
        bx = lambda dx, dn, sx, sy, a, b, m: g.box(p + u * dx + nn * dn, sx, sy, a, b, an, m)
        if k == 'd':
            c = LAK(R.choice(FARBY_DV), .4); bx(0, .02, 1.2, .06, .0, 2.22, LAK('#f1efe8')); bx(0, .045, 1.0, .06, .02, 2.12, c); bx(.0, .07, .5, .04, 1.25, 1.9, SKLO()); bx(0, .5, 1.7, 1.0, -.35, .0, KRYT)
            if e > 2.5: bx(0, .55, 1.9, 1.1, 2.42, 2.5, LAK('#6d7274')); [bx(s * .85, .55, .06, 1.0, 2.36, 2.42, LAK('#6d7274')) for s in (-1, 1)]
        else:
            w, h = (2.7, 2.15) if k == 'g' else (3.2, min(3.0, e - .25)); c = LAK('#dfe0dc' if k == 'g' else '#7d9a8c' if e > 3.6 else '#8b9396', .45); bx(0, .02, w + .2, .06, 0, h + .1, LAK('#5b6064')); n = 5
            for i in range(n): bx(0, .05, w, .05, .03 + (h - .03) * i / n, .03 + (h - .03) * (i + 1) / n - .025, c)
    def panely(g, M, nx, ny):
        for i in range(nx):
            for j in range(ny): q = M @ TR(((i - (nx - 1) / 2) * 1.04, (j - (ny - 1) / 2) * 1.7, 0)); g.mat_box(q @ DG(1.0, 1.66, .035), LAK('#c4c8ca')); [g.mat_box(q @ TR(((a - .5) * .48, (c - 1) * .54, .004)) @ DG(.46, .52, .035), PV()) for a in range(2) for c in range(3)]
    for d in OD.DOMY:
        bl = [obdl(b[0], b[1], b[2], b[3], d['uhol']) for b in d['bloky']]; CUDZIE = [obdl(b[0], b[1], b[2], b[3], e['uhol'], .1) for e in OD.DOMY if e is not d and math.dist(e['bloky'][0][:2], d['bloky'][0][:2]) < 420 for b in e['bloky']]
        c0 = Vector(P(d['bloky'][0][:2])); Ri = RZ(rad(d['uhol'])); lok_ = lambda p: (Ri @ Vector((*(Vector(P(p)) - c0), 0)))[:2]; BL_ = [(*lok_(b[:2]), *b[2:]) for b in d['bloky']]; OTVORY = [tuple(najblizsia(BL_, *lok_(p))[0]) for k in ('dvere', 'garaz', 'vrata') for p in d.get(k, [])]
        dom(d)
    krok('domy')

    # ---------------------------------------------------------------- upratanie: staré domy, cesta, plot a haly z susedia.py a detaily.py
    PREC = ('budova susedia', 'budova okolie', 'susedia vychod', 'susedia sever', 'cesta za plotom', 'plot pri ceste', 'vjazd od ulice', 'mur pri ceste sever'); PONECH = set(o.name for o in KOL.objects)
    for o in [o for o in bpy.data.objects if o.name.startswith(PREC) and o.name not in PONECH]: bpy.data.objects.remove(o, do_unlink=True)
    # stromy zo skenu, ktoré sú v skutočnosti strechy alebo stoja na ceste, zmiznú; ostatné ostávajú na svojom mieste
    KUSY = lambda C, r: [pasik(C[i:i + 13], -r, r) for i in range(0, len(C) - 2, 12)]; TVRDE = PODORYSY + KUSY(CY, 1.4) + KUSY(OKR, 3.6) + [q for m, w, C in ULICE if w > 3.2 for q in KUSY(C, w / 2)] + SPOJ['asfalt'] + [p for m, p in OD.PLOCHY if m in ('asfalt park', 'asfalt')]; prec_ = 0
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('stromy ') and 'mierka' in o.data.attributes]:
        me = o.data; n = len(me.vertices); co = np.zeros(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); x, y = co[:, 0] * S + OX, OY - co[:, 1] * S; zle = np.zeros(n, bool); s = (y > 1000) & (y < 2272) & (x > np.interp(y, YR, [ro(q) + 12 for q in YR])) & (x < lmur(y) + 10); x = np.where(s, lmur(y) + 17, x)      # stromy z päty múrika sa posunú tesne zaň
        if s.any(): co[s, 0] = (x[s] - OX) / S; co[s, 2] = bil(HN, x[s], y[s])
        for a, b in BRANY: zle |= s & (y > a - 8) & (y < b + 8)
        for p in TVRDE: zle |= vnutri(p, x, y)
        xe = x - np.maximum(y - 4440, 0) * .667; zle |= (xe > np.interp(y, YR, LV)) & (xe < np.interp(y, YR, [ro(q) + 14 for q in YR])) & (y > -20) & (y < 4700)
        if not (zle.any() or s.any()): continue
        prec_ += int(zle.sum()); n2 = bpy.data.meshes.new(me.name); n2.from_pydata(co[~zle].tolist(), [], [])
        for a in me.attributes:
            if a.domain != 'POINT' or a.name in n2.attributes or a.data_type not in ('FLOAT_VECTOR', 'FLOAT', 'INT'): continue
            k, kl, ty = (3, 'vector', np.float32) if a.data_type == 'FLOAT_VECTOR' else (1, 'value', np.float32 if a.data_type == 'FLOAT' else np.int32); q = np.zeros(n * k, ty); a.data.foreach_get(kl, q); n2.attributes.new(a.name, a.data_type, 'POINT').data.foreach_set(kl, q.reshape(n, -1)[~zle].ravel())
        o.data = n2
    print('[stat] okolie: stromov na strechách a cestách odstránených', prec_)

    # ---------------------------------------------------------------- záhrady: živé ploty, plôtiky, múriky, bazény, skleníky, záhony, vinica
    vz = lambda L_: [types.SimpleNamespace(data=me) for me in L_]
    def sadenica(v):                                 # listová ružica: šalát, kapusta, mrkva
        rg = np.random.default_rng(880 + v); s = ZL.Siet(); n = 90; a = rg.uniform(0, TAU, n); r = np.sqrt(rg.random(n)) * .17; h = (.2, .3)[v] * (1 - (r / .17) ** 2 * .6) * rg.uniform(.6, 1, n); X = np.stack([np.cos(a) * r, np.sin(a) * r, h], 1); ZL.listy(s, X, np.stack([np.cos(a) * .5, np.sin(a) * .5, np.ones(n)], 1) + ZL.nah(rg, n) * .35, .13, .075, ZL.LIST(('zel2', 'zel0')[v]), rg.random(n), rg); return s.mesh('okolie sadenica %d' % v)
    PRL = [('hrab', v) for v in range(4)] + [('nizky', v) for v in range(4)] + [('trvalka', 0), ('trvalka', 2), ('sadenica', 0), ('sadenica', 1), ('levandula', 0), ('hortenzia', 0), ('hortenzia', 1), ('zelen', 0), ('zelen', 2), ('ruza', 0), ('trava', 0)] + [('kamen', v) for v in range(5)] + [('trstina', v) for v in range(4)]
    def predloha(d, v): return ZL.plot(d, v) if d in ('hrab', 'nizky') else ZL.trvalka(v) if d == 'trvalka' else sadenica(v) if d == 'sadenica' else ZL.kamen(v) if d == 'kamen' else ZL.trstina(v) if d == 'trstina' else ZL.krik(d, v)
    # predlohy zelene sa rátajú dlho, preto sa odložia do knižnice; pri zmene generátora sa vyrobia nanovo
    zk_ = hashlib.sha1(b''.join(open(m_.__file__, 'rb').read() for m_ in (ZL, K)) + repr(PRL).encode()).hexdigest()[:12]; KN = os.path.join(OUT, 'okolie-zelen-%s.blend' % zk_)
    if os.path.exists(KN):
        with bpy.data.libraries.load(KN) as (z_, do_): do_.meshes = ['okolie p %s %d' % p for p in PRL]
        PRE = dict(zip(PRL, do_.meshes))
    else:
        PRE = {p: predloha(*p) for p in PRL}
        for p, me in PRE.items(): me.name = 'okolie p %s %d' % p
        for f in glob.glob(os.path.join(OUT, 'okolie-zelen-*.blend')): os.remove(f)
        bpy.data.libraries.write(KN, set(PRE.values()), compress=True)
    krok('predlohy zelene'); pr = lambda *q: vz([PRE[p] for p in q])
    TP = {t: pr(*[(t, v) for v in range(4)]) for t in ('hrab', 'nizky')}; VYS_P = {'hrab': (1.3, .7), 'nizky': (.7, .5)}
    for t in ('hrab', 'nizky'):
        Q = [];
        for d_, v_, pts in OD.PLOTY:
            if d_ != t: continue
            C = hladko(pts, 10, 1)
            for a, b in zip(C, C[1:]): m_ = (a + b) / 2; Q.append((*P(tuple(m_)), float(vys(*m_)) - .06, math.atan2(a[1] - b[1], b[0] - a[0]), math.dist(a, b) / 10 * 1.06, (.95 if t == 'hrab' else .9) * (1 + .12 * (v_ > 1.65)), v_ / VYS_P[t][0]))
        q = np.array(Q); f = RG.integers(0, 2, len(q)); K.body('kriky okolie ploty ' + t, TP[t], q[:, :3], KOL, rot=q[:, 3] + f * pi, mierka3=np.column_stack([q[:, 4], q[:, 5], q[:, 6] * RG.uniform(.97, 1.04, len(q))]), idx=RG.integers(0, 4, len(q)))
    g = GB(); LAT = [K.OBKLAD(c, 'x', .1) for c in ('#8d6a4a',)]; LATS = LAK('#7a5c42', .6); LATB = LAK('#e6e3da', .5); LATT = LAK('#4b5155', .45)
    for i, (d_, v_, pts) in enumerate(OD.OPLOTENIE):
        C = hladko(pts, 24, 1); lm = (LATS, LATT, LATB)[i % 3]
        for a, b in zip(C, C[1:]):
            A, B = Vector(P(tuple(a))), Vector(P(tuple(b))); dl = (B - A).length; an = math.atan2((B - A).y, (B - A).x); z = float(min(vys(*a), vys(*b))); c = (A + B) / 2
            if d_ == 'mur': murik(A, B, z - .4, z + .55); [g.box(c, dl - .3, .04, z + .68 + k * .17, z + .80 + k * .17, an, lm) for k in range(max(1, int((v_ - .6) / .17)))]
            elif d_ == 'laty': g.box(c, dl, .12, z - .3, z + .12, an, KRYT); g.box(A, .09, .09, z, z + v_ + .05, an, LATT); [g.box(c, dl, .035, z + .2 + k * .18, z + .34 + k * .18, an, lm) for k in range(int((v_ - .2) / .18))]
            else: g.box(A, .06, .06, z, z + v_, an, LATT); [g.box(c, dl, .012, z + .1 + k * .2, z + .115 + k * .2, an, LATT) for k in range(int(v_ / .2))]
    for x, y, w, h, a, t in OD.BAZENY:               # bazén: svetlý lem v rovine dlažby, hladina 8 cm pod ním, schodíky
        z = float(vys(x, y)) + .1; c = P((x, y)); an = -rad(a); LEM = K.plain('okolie lem bazena', '#d9d2c2', .7)
        if t == 'h': [g.box(Vector(c) + (RZ(an) @ Vector((dx, dy, 0))).to_2d(), sx, sy, z - .3, z + .05, an, LEM) for dx, dy, sx, sy in ((0, h / 2 + .18, w + .72, .36), (0, -h / 2 - .18, w + .72, .36), (w / 2 + .18, 0, .36, h), (-w / 2 - .18, 0, .36, h))]; q = [(RZ(an) @ Vector((dx * w / 2, dy * h / 2, 0))).to_2d() + Vector(c) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; g.quad([(*p, z - .04) for p in q], VODA_BAZEN())
        else:
            n = 32; E = lambda k, r: (Vector(c) + (RZ(an) @ Vector(((w / 2 + r) * math.cos(TAU * k / n), (h / 2 + r) * math.sin(TAU * k / n), 0))).to_2d()); g.quad([(*E(k, 0), z - .04) for k in range(n)], VODA_BAZEN())
            for k in range(n): g.quad([(*E(k, 0), z + .05), (*E(k, .35), z + .05), (*E(k + 1, .35), z + .05), (*E(k + 1, 0), z + .05)], LEM); g.quad([(*E(k, .35), z - .3), (*E(k + 1, .35), z - .3), (*E(k + 1, .35), z + .05), (*E(k, .35), z + .05)], LEM); g.quad([(*E(k + 1, 0), z - .3), (*E(k, 0), z - .3), (*E(k, 0), z + .05), (*E(k + 1, 0), z + .05)], VODA_BAZEN())
    SKL = K.sklo('okolie sklo sklenika', '#e6f1ec', .06, .3); AL = LAK('#dfe3e2', .35)
    def sklenik(g, M, w, h, e=1.7, r=2.5, sk=SKL, ram=AL):
        n = max(2, round(h / .8)); L_ = [((-w / 2, 0), (-w / 2, e)), ((-w / 2, e), (0, r)), ((0, r), (w / 2, e)), ((w / 2, e), (w / 2, 0))]
        for (a, b), (c, d) in L_: g.quad([M @ Vector(p) for p in ((a, -h / 2, b), (a, h / 2, b), (c, h / 2, d), (c, -h / 2, d))], sk)
        for s in (-1, 1): g.quad([M @ Vector((x, s * h / 2, z)) for x, z in ((-w / 2, 0), (w / 2, 0), (w / 2, e), (0, r), (-w / 2, e))], sk)
        for k in range(n + 1): y = -h / 2 + h * k / n; g.rura([M @ Vector((x, y, z)) for x, z in ((-w / 2, 0), (-w / 2, e), (0, r), (w / 2, e), (w / 2, 0))], .03, ram, 4)
        for x, z in ((-w / 2, e), (0, r), (w / 2, e), (-w / 2, .05), (w / 2, .05)): g.rura([M @ Vector((x, -h / 2, z)), M @ Vector((x, h / 2, z))], .035, ram, 4)
    for x, y, w, h, a in OD.SKLENIKY: sklenik(g, TR((*P((x, y)), float(vys(x, y)))) @ RZ(-rad(a)), w, h)
    # sedenie na terasách a hojdačky
    TER = [(2172, 2806), (2190, 2850), (2548, 2790), (2652, 2768), (2640, 2948), (2190, 3084), (2686, 3190), (1740, 3676), (3250, 3112), (3592, 170), (3520, 180), (3932, 2500), (3960, 2662), (4120, 4120), (2850, 3340), (3110, 1960)]; SL = [K.latka('okolie slnecnik %d' % i, c, .3, .85) for i, c in enumerate(('#e9e0cc', '#d8cdb2', '#b9c7b4', '#e8e4da'))]; NAB = K.OBKLAD('#9a7650', 'x', .08)
    for i, p in enumerate(TER):
        z = float(vys(*p)) + .09; c = Vector(P(p)); a = R_.uniform(0, 1.5); M = TR((*c, z)) @ RZ(a); g.mat_box(M @ TR((0, 0, .72)) @ DG(1.5, .85, .05), NAB); [g.mat_box(M @ TR((sx * .62, sy * .32, .35)) @ DG(.06, .06, .7), NAB) for sx in (-1, 1) for sy in (-1, 1)]
        for sx, sy, r in ((-.4, .75, 0), (.4, .75, 0), (-.4, -.75, pi), (.4, -.75, pi)): Q = M @ TR((sx, sy, 0)) @ RZ(r); g.mat_box(Q @ TR((0, 0, .44)) @ DG(.45, .45, .05), LATT); g.mat_box(Q @ TR((0, .22, .7)) @ DG(.45, .04, .5), LATT); [g.mat_box(Q @ TR((u * .2, w * .2, .22)) @ DG(.03, .03, .44), LATT) for u in (-1, 1) for w in (-1, 1)]
        if i % 4 != 3: q = c + Vector((math.cos(a + 2.4), math.sin(a + 2.4))) * .9; g.cyl(TR((*q, z + 1.25)), .025, .025, 2.5, 8, AL); g.cyl(TR((*q, z + 2.42)), 1.45, .06, .5, 8, SL[i % 4]); g.cyl(TR((*q, z + .05)), .25, .22, .1, 10, KRYT)
    for x, y, a in OD.HOJDACKY:
        M = TR((*P((x, y)), float(vys(x, y)))) @ RZ(-rad(a)); T_h = LAK('#6f8f7a', .4); [g.rura([M @ Vector((s * 1.3, t * .8, 0)), M @ Vector((s * 1.3, 0, 2.1))], .035, T_h, 6) for s in (-1, 1) for t in (-1, 1)]; g.rura([M @ Vector((-1.35, 0, 2.1)), M @ Vector((1.35, 0, 2.1))], .04, T_h, 6)
        for u in (-.5, .5): [g.rura([M @ Vector((u + s * .2, 0, 2.08)), M @ Vector((u + s * .2, .1, .5))], .01, LATT, 4) for s in (-1, 1)]; g.mat_box(M @ TR((u, .1, .48)) @ DG(.46, .2, .04), NAB)
    # záhony: riadky zeleniny a kvetov, vinica so stĺpikmi
    RAD = []
    for i, (p, a) in enumerate(OD.ZAHONY):
        q = np.array(p, float); c = q.mean(0); u = np.array([math.cos(rad(a)), math.sin(rad(a))]); n = np.array([-u[1], u[0]]); s, t = (q - c) @ u, (q - c) @ n
        for k, b in enumerate(np.arange(t.min() + 5, t.max() - 3, 7.5)):
            kr = R_.choice((4.0, 5.5, 5.5, 7.0)); dr = R_.randrange(6); X = c + u * np.arange(s.min() + 4, s.max() - 3, kr)[:, None] + n * b; X = X[vnutri(p, X[:, 0], X[:, 1])]; RAD += [(*P(tuple(w)), float(vys(*w)) - .02, dr, R_.uniform(0, 6.28), R_.uniform(.75, 1.15) * (.75 if dr < 4 else .55)) for w in X]
    q = np.array(RAD); K.body('kriky okolie zahony', pr(('trvalka', 0), ('trvalka', 2), ('sadenica', 0), ('sadenica', 1), ('sadenica', 0), ('levandula', 0)), q[:, :3], KOL, rot=q[:, 4], sc=q[:, 5], idx=q[:, 3].astype(int))
    VI = []
    for p, a, roz in OD.VINICE:
        q = np.array(p, float); c = q.mean(0); u = np.array([math.cos(rad(a)), math.sin(rad(a))]); n = np.array([-u[1], u[0]]); s, t = (q - c) @ u, (q - c) @ n
        for b in np.arange(t.min() + 12, t.max() - 6, roz * 10):
            X = c + u * np.arange(s.min() + 8, s.max() - 6, 10)[:, None] + n * b; X = X[vnutri(p, X[:, 0], X[:, 1])]; VI += [(*P(tuple(w)), float(vys(*w)) + .35, -rad(a)) for w in X]
            for w in X[::4]: z = float(vys(*w)); g.box(P(tuple(w)), .07, .07, z - .1, z + 1.75, 0, LATS)
    q = np.array(VI); K.body('kriky okolie vinica', TP['hrab'], q[:, :3], KOL, rot=q[:, 3], mierka3=np.tile([1.06, .55, .95], (len(q), 1)), idx=RG.integers(0, 4, len(q)))
    for x, y, nx, ny, a, n in OD.FOTOVOLTIKA:
        for k in range(n): c = P((x + k * 7 - 10, y + (k - (n - 1) / 2) * 30)); z = float(vys(x, y + (k - 1.5) * 30)); M = TR((*c, z + 1.1)) @ RZ(-rad(a)) @ RX(rad(30)); panely(g, M, nx, ny); [g.box(Vector(c) + (RZ(-rad(a)) @ Vector((sx * 1.6, 0, 0))).to_2d(), .08, .08, z - .2, z + 1.05, 0, AL) for sx in (-1, 1)]
    g.obj('okolie zahrady', KOL)
    # kríky pri múroch domov: hortenzie, levanduľa, trávy, ruže; nie pred dverami ani na dlažbe
    KR_ = []; SPEV = [p for _, p in OD.PLOCHY] + [pasik(C, -w / 2 - .4, w / 2 + .4) for m, w, C in ULICE] + PODORYSY
    for d in OD.DOMY:
        if d.get('hala') or d.get('otvor') or max(b[2] * b[3] for b in d['bloky']) < 60: continue
        for b in d['bloky']:
            r = obdl(b[0], b[1], b[2], b[3], d['uhol'], .95)
            for A, B in zip(r, r[1:] + r[:1]):
                l = math.dist(A, B) / 10; k = R_.uniform(.4, 1.4)
                while k < l - .5:
                    p = tuple(A[i] + (B[i] - A[i]) * k / l for i in (0, 1)); k += R_.uniform(1.0, 2.3)
                    if any(math.dist(p, v) < 21 for kk in ('dvere', 'garaz', 'vrata') for v in d.get(kk, [])): continue
                    KR_.append((*p, float(vys(*p)) - .03, R_.choices(range(7), (4, 3, 3, 3, 2, 3, 2))[0], R_.uniform(0, 6.28), R_.uniform(.62, 1.0)))
    q = np.array(KR_); w = np.zeros(len(q), bool)
    for p in SPEV: w |= vnutri(p, q[:, 0], q[:, 1])
    q = q[~w]; q[:, 0], q[:, 1] = (q[:, 0] - OX) / S, (OY - q[:, 1]) / S; K.body('kriky okolie pri domoch', pr(('hortenzia', 0), ('hortenzia', 1), ('levandula', 0), ('zelen', 0), ('zelen', 2), ('ruza', 0), ('trava', 0)), q[:, :3], KOL, rot=q[:, 4], sc=q[:, 5], idx=q[:, 3].astype(int)); krok('zahrady')

    # ---------------------------------------------------------------- plot kempu pri ceste: zvonka trapézový plech, zvnútra trstinová rohož s drevenou lištou
    g = GB(); PL = PLECH('#7f928f', .19, True); KRP = LAK('#5f716e', .4)
    def ROHOZ():
        def f():
            m, nt, b = K.novy('okolie trstinova rohoz'); x, y, z = sep(nt, svet(nt)); u = MO(nt, 'SUBTRACT', y, MO(nt, 'MULTIPLY', x, .14)); st = biely_sum(nt, vek(nt, MO(nt, 'FLOOR', MO(nt, 'MULTIPLY', u, 85.0)), 0.0, 0.0)); vl = K.sum_(nt, vek(nt, MO(nt, 'MULTIPLY', u, 40.0), 0.0, MO(nt, 'MULTIPLY', z, 1.2)), 1.0, 3, .6); col = K.mix(nt, 'MIX', st, K.lin('#a88a56'), K.lin('#d8bf88')); col = K.mix(nt, 'MULTIPLY', 1.0, col, K.rozsah(nt, vl, .3, .7, .78, 1.12)); nt.links.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .8; nt.links.new(hrb(nt, st, .01, .8), b.inputs['Normal']); return m
        return cache(('rohoz',), f)
    PS = [(y, plot_x(y)) for y in range(1060, 2281, 24)]
    for (y0, xa), (y1, xb) in zip(PS, PS[1:]):
        a, b = Vector(P((xa, y0))), Vector(P((xb, y1))); d = b - a; u = d.normalized(); an = math.atan2(u.y, u.x); n = Vector((-u.y, u.x)); n = n if n.x > 0 else -n; z0 = min(zch(y0), zch(y1)); zh = z0 + 2.3; c = (a + b) / 2
        g.box(c, d.length, .035, z0 - .12, zh, an, PL); g.box(c, d.length, .09, zh, zh + .04, an, KRP); g.box(c - n * .14, d.length, .2, -.2, z0 - .02, an, OBR); g.box(a - n * .08, .08, .08, -.1, zh, an, KRP)
        if y0 >= 1250: g.box(c - n * .3, d.length, .03, .02, zh - .02, an, ROHOZ()); [g.box(c - n * .325, d.length, .02, z, z + .045, an, LATS) for z in (.35, zh * .5, zh - .12)]; g.box(a - n * .33, .08, .06, 0, zh, an, LATS)
    def na_plot(y, w, h, zs, m, von=.09, hr=.03):
        u = (Vector(P((plot_x(y + 10), y + 10))) - Vector(P((plot_x(y - 10), y - 10)))).normalized(); n = Vector((-u.y, u.x)); n = n if n.x > 0 else -n; c = Vector(P((plot_x(y), y))) + n * von; g.box(c, w, hr, zs, zs + h, math.atan2(u.y, u.x), m); return c, u, n
    z0 = zch(1176); na_plot(1176, 3.8, 1.45, z0 + .7, KRP, .07); na_plot(1176, 3.64, 1.29, z0 + .78, LAK('#f3f1ea', .4), .1); na_plot(1176, 3.64, .3, z0 + .78, LAK('#5f8a5a', .4), .105); na_plot(1397, 1.7, .55, zch(1397) + 1.6, LAK('#4a86ad', .35), .08)
    c = Vector(P((plot_x(1600) - 9, 1600))); g.cyl(TR((*c, 2.3)), .05, .05, 4.6, 12, LAK('#a23f30', .4)); M = TR((*c, 4.48)) @ RZ(rad(62)); g.mat_box(M @ DG(1.9, .05, 1.0), LAK('#e6c93f', .4))
    for s in (-1, 1): q = [M @ Vector((x, s * .03, z)) for x, z in ((-.42, -.3), (.42, -.3), (0, .32))]; g.quad(q if s < 0 else q[::-1], LATT); q = [M @ Vector((x, s * .034, z)) for x, z in ((-.12, -.3), (.12, -.3), (0, .02))]; g.quad(q if s < 0 else q[::-1], LAK('#e6c93f', .4))
    # lampy: štíhly pozinkovaný stožiar, výložník nad vozovku, ploché svietidlo
    POZ = K.plain('okolie stoziar', '#a9afb0', .4, .5, .5); SVT = LAK('#eceff0', .3)
    LAMPY = [(2721, 895), (2759, 1252), (2804, 1598), (2848, 1937), (2887, 2226), (2632, 215), (2676, 560)] + [(ro(y) + 13, y) for y in (2620, 2990, 3340)]
    for x, y in LAMPY:
        q = Vector(P((x, y))); s = 1 if y < 2300 else -1; z0 = zch(y) if s > 0 else zr(y, ro(y)) + .09; g.cyl(TR((*q, z0 + 4.2)), .095, .055, 8.4, 12, POZ); g.cyl(TR((*q, z0 + .3)), .13, .13, .6, 12, POZ); t = q + Vector((1.9 * s, -.12)); g.rura([(*q, z0 + 8.3), (q.x + .35 * s, q.y - .03, z0 + 8.75), (q.x + 1.0 * s, q.y - .07, z0 + 8.95), (*t, z0 + 9.0)], .035, POZ, 8); g.mat_box(TR((t.x + .3 * s, t.y, z0 + 9.0)) @ DG(.75, .28, .09), LATT); g.mat_box(TR((t.x + .32 * s, t.y, z0 + 8.95)) @ DG(.55, .2, .02), SVT)
    # zastávka na odbočovacom pruhu
    z = zr(2650, lo(2650)) + .11; M = TR((*P((lo(2650) - 19, 2650)), z)) @ RZ(rad(97.5 - 180)); [g.mat_box(M @ TR((x, .55, 1.2)) @ DG(.07, .07, 2.4), LATT) for x in (-1.9, 0, 1.9)]; g.mat_box(M @ TR((0, .1, 2.45)) @ DG(4.2, 1.6, .08), LATT); g.quad([M @ Vector(p) for p in ((-1.85, .55, .2), (1.85, .55, .2), (1.85, .55, 2.2), (-1.85, .55, 2.2))], SKL); g.mat_box(M @ TR((0, .3, .45)) @ DG(2.6, .35, .06), NAB)
    # dvor severne od kempu: skleník na mieste starej konštrukcie, vozová chatka, karavan, plot
    F = [(2122, 1074), (2256, 1067), (2270, 1167), (2133, 1194)]; c = P((2195, 1125)); z = float(vys(2195, 1125)); M = TR((*c, z)) @ RZ(rad(4)); FO = K.sklo('okolie folia sklenika', '#eef5f0', .25, .55); prof = [(-5.5, 0), (-5.5, 2.2), (-4.7, 3.1), (-2.8, 3.95), (0, 4.4), (2.8, 3.95), (4.7, 3.1), (5.5, 2.2), (5.5, 0)]
    for (y0, h0), (y1, h1) in zip(prof, prof[1:]): g.quad([M @ Vector(p) for p in ((-6.8, y0, h0), (6.8, y0, h0), (6.8, y1, h1), (-6.8, y1, h1))][::-1], FO)
    for s in (-1, 1): g.quad([M @ Vector((s * 6.8, y, h)) for y, h in prof], FO)
    for k in range(8): x = -6.8 + 13.6 * k / 7; g.rura([M @ Vector((x, y, h)) for y, h in prof], .04, AL, 6)
    for i in (1, 3, 4, 5, 7): g.rura([M @ Vector((-6.8, *prof[i])), M @ Vector((6.8, *prof[i]))], .03, AL, 6)
    c = P((2541, 1041)); M = TR((*c, float(vys(2541, 1041)))) @ RZ(rad(6)); ZEL = K.OBKLAD('#5d7f63', 'zvislo', .12); g.mat_box(M @ TR((0, 0, 1.75)) @ DG(6.3, 2.5, 2.1), ZEL); g.cyl(M @ TR((0, 0, 2.72)) @ RY(pi / 2) @ DG(.3, 1.02, 1), 1.3, 1.3, 6.6, 24, LAK('#6b7174', .45)); g.mat_box(M @ TR((0, 0, .66)) @ DG(6.36, 2.56, .12), LATB)
    for x in (-2.0, .1, 2.1): g.mat_box(M @ TR((x, -1.27, 1.95)) @ DG(1.0, .06, .9), LATB); g.mat_box(M @ TR((x, -1.3, 1.95)) @ DG(.84, .04, .74), SKLO())
    for x in (-2.2, 2.2): [g.cyl(M @ TR((x, y, .42)) @ RX(pi / 2), .42, .42, .16, 20, LATT) for y in (-1.05, 1.05)]
    a, b = P((2661, 1221)), P((2611, 1238)); M = TR((*P((2636, 1230)), 0.03)) @ RZ(math.atan2(a[1] - b[1], a[0] - b[0])); prof = [(-2.6, .45), (-2.62, 1.6), (-2.3, 2.42), (-1.6, 2.55), (1.7, 2.55), (2.3, 2.25), (2.62, 1.35), (2.6, .45)]; KB = LAK('#f2f1ec', .3)      # biely karavan so zaoblenými čelami
    for (x0, h0), (x1, h1) in zip(prof, prof[1:] + prof[:1]): g.quad([M @ Vector(p) for p in ((x0, -1.1, h0), (x0, 1.1, h0), (x1, 1.1, h1), (x1, -1.1, h1))], KB)
    for s in (-1, 1): g.quad([M @ Vector((x, s * 1.1, h)) for x, h in (prof if s > 0 else prof[::-1])], KB); g.mat_box(M @ TR((.4, s * 1.1, 1.75)) @ DG(1.2, .04, .6), SKLO()); g.mat_box(M @ TR((-1.5, s * 1.1, 1.75)) @ DG(.8, .04, .6), SKLO()); g.mat_box(M @ TR((0, s * 1.105, .95)) @ DG(5.0, .02, .1), LAK('#7fa3a8')); g.cyl(M @ TR((.1, s * .98, .33)) @ RX(pi / 2), .33, .33, .2, 18, LATT)
    g.mat_box(M @ TR((2.45, 0, 1.85)) @ RY(rad(20)) @ DG(.05, 1.7, .6), SKLO()); g.mat_box(M @ TR((.2, 0, 2.6)) @ DG(.6, .6, .1), LAK('#dfe6e6')); g.mat_box(M @ TR((3.2, 0, .5)) @ DG(1.3, .08, .08), LATT); PLD = K.OBKLAD('#a07b54', 'zvislo', .13)
    for p, q in (((2707, 1253), (2592, 1262)), ((2592, 1262), (2584, 1200))):
        a, b = Vector(P(p)), Vector(P(q)); d = b - a; an = math.atan2(d.y, d.x); g.box((a + b) / 2, d.length, .03, .05, 1.82, an, PLD); g.box((a + b) / 2, d.length + .1, .09, 1.82, 1.87, an, LATS); [g.box(a + d * k / 4, .09, .09, 0, 1.9, an, LATS) for k in range(5)]
    g.obj('okolie plot a lampy', KOL); krok('plot')

    # ---------------------------------------------------------------- Váh: jedna súvislá hladina od brehu po obzor, jedna brehová čiara v teréne aj za ním
    yv = np.arange(5, 4395, 10); xv = np.array([(np.flatnonzero(RI[int(y // 10)]).max() + 1) * 10 + 2.5 if RI[int(y // 10)].any() else np.nan for y in yv]); w = ~np.isnan(xv); xv = np.interp(yv, yv[w], xv[w]); ob = np.array([xv[max(0, i - 3):i + 4].min() for i in range(len(xv))]); jd = np.hanning(17); jd /= jd.sum(); br = np.convolve(np.pad(ob, 8, 'edge'), jd, 'valid') - 6 + 5 * np.sin(yv / 61) + 4 * np.sin(yv / 23 + 1); w = br > 20; C = np.stack([br, yv], 1)[w]
    X0, X1, Y0, Y1 = (float(q) for q in (V[:, 0].min(), V[:, 0].max(), V[:, 1].min(), V[:, 1].max())); hl3 = lambda t: t * t * (3 - 2 * t); clip = lambda a: np.clip(a, 0.0, 1.0)
    shore = lambda y: -16 + (y - 180) * np.where(np.asarray(y) < 180, .436, .12)                                                     # priebeh rieky, podľa ktorého detaily.py sadí vzdialené stromy
    yb, xb = ((OY - C[:, 1]) / S)[::-1], ((C[:, 0] - OX) / S)[::-1]; ya, yc = np.arange(-3000, yb[0] - 12, 6.0), np.arange(yb[-1] + 12, 3000, 6.0); YB_ = np.concatenate([ya, yb, yc]); XB_ = np.concatenate([shore(ya) + (xb[0] - shore(yb[0])) * np.exp((ya - yb[0]) / 900) + 2 * np.sin(ya / 41), xb, shore(yc) + (xb[-1] - shore(yb[-1])) * np.exp((yb[-1] - yc) / 150) + 2 * np.sin(yc / 37)])
    YH = np.arange(-2990, 2990, 2.0); jd = np.hanning(21); jd /= jd.sum(); XH = np.interp(YH, YB_, XB_); xh = np.convolve(np.pad(XH, 10, 'edge'), jd, 'valid'); k = hl3(clip(np.minimum(YH - yb[0] - 10, yb[-1] - 10 - YH) / 25)); XH = XH * k + xh * (1 - k)
    Bx = lambda y: np.interp(y, YH, XH); Wx = lambda y: shore(y) - 258 + 4.5 * np.sin(np.asarray(y) / 71) + 2 * np.sin(np.asarray(y) / 29 + 1)      # východný a západný breh
    def ciel(x, y): t = hl3(clip((x - 70 - .1 * y) / 430)); return np.where(x < Wx(y), .7 + 1.4 * clip((Wx(y) - x - 5) / 30), 95 * t + .6)               # výšky v diaľke: rovina, za cestou svah, za riekou mestečko
    def koryto(z, x, y, m): q = np.maximum(x - Bx(y), Wx(y) - x) * .917; k = hl3(clip((q - m) / (.8 * m + 4))); return np.minimum(z, .25) * (1 - k) + z * k      # pod hladinou a do m metrov za brehom je zem nízko, brehovú čiaru kreslí hladina
    # zem za okrajom podrobného terénu: prstenec presne nadväzuje na jeho okrajové body a plynulo prejde do siete po 30 m
    ST = 30.0; XA, XE, YA, YE = -480.0, 480.0, -510.0, 450.0; M_ = int(round(math.sqrt(nv))); ix = np.arange(M_); PER = np.concatenate([ix[:-1], ix[:-1] * M_ + M_ - 1, (M_ - 1) * M_ + ix[:0:-1], ix[:0:-1] * M_]); P0, E0 = V[PER, :2].astype(float), V[PER, 2].astype(float); a = ix[:-1] / (M_ - 1); b = 1 - a
    P1 = np.concatenate([np.stack([XA + (XE - XA) * a, np.full(M_ - 1, YE)], 1), np.stack([np.full(M_ - 1, XE), YE + (YA - YE) * a], 1), np.stack([XE + (XA - XE) * a, np.full(M_ - 1, YA)], 1), np.stack([np.full(M_ - 1, XA), YA + (YE - YA) * a], 1)]); n = len(PER); fr = np.fft.rfftfreq(n); EF = np.fft.rfft(E0)
    zdal = lambda x, y: koryto(ciel(x, y), x, y, 34.0); T_R = (0, .0035, .010, .02, .034, .052, .073, .096, .121, .148, .177, .208, .241, .276, .313, .352, .393, .436, .482, .531, .583, .638, .70, .77, .84, .92, 1); VR = []
    for t in T_R:
        q = P0 + (P1 - P0) * t; x, y = q.T; d = np.hypot(np.maximum(np.maximum(X0 - x, x - X1), 0), np.maximum(np.maximum(Y0 - y, y - Y1), 0))
        if t == 0: z = E0
        elif t < 1: z = np.fft.irfft(EF * np.exp(-2 * (pi * fr * .45 * d.mean()) ** 2), n); k = np.minimum(1, d / 130); z = koryto(z * (1 - k) + ciel(x, y) * k, x, y, np.clip(1 + .13 * d, 1, 18))
        else: x0, y0 = np.floor(x / ST) * ST, np.floor(y / ST) * ST; fx, fy = (x - x0) / ST, (y - y0) / ST; z = (zdal(x0, y0) * (1 - fx) + zdal(x0 + ST, y0) * fx) * (1 - fy) + (zdal(x0, y0 + ST) * (1 - fx) + zdal(x0 + ST, y0 + ST) * fx) * fy
        VR.append(np.column_stack([q, z]))
    VR = np.concatenate(VR); o = np.arange(n); o1 = (o + 1) % n; FR = np.concatenate([np.stack([i * n + o, i * n + o1, (i + 1) * n + o1, (i + 1) * n + o], 1) for i in range(len(T_R) - 1)])
    ng_ = 190; xs = (np.arange(ng_) - ng_ // 2) * ST; gx3, gy3 = np.meshgrid(xs, xs, indexing='ij'); VD = np.column_stack([gx3.ravel(), gy3.ravel(), zdal(gx3, gy3).ravel()]); i, j = (q.ravel() for q in np.meshgrid(np.arange(ng_ - 1), np.arange(ng_ - 1), indexing='ij')); mx_, my_ = xs[i] + ST / 2, xs[j] + ST / 2; w = ~((mx_ > XA) & (mx_ < XE) & (my_ > YA) & (my_ < YE)); i, j = i[w], j[w]; FD = np.stack([i * ng_ + j, (i + 1) * ng_ + j, (i + 1) * ng_ + j + 1, i * ng_ + j + 1], 1)
    VZ = np.concatenate([VR, VD]); FR = np.concatenate([FR[:, [0, 1, 2]], FR[:, [0, 2, 3]]]); BV = BVHTree.FromPolygons(VZ.tolist(), FR.tolist() + (FD + len(VR)).tolist())      # prstenec z trojuholníkov, aby ho lúče aj render delili rovnako
    def zd(x, y): h = BV.ray_cast(Vector((x, y, 900)), Vector((0, 0, -1)))[0]; return h.z if h else 1.0
    def BREH():
        def f():
            m, nt, b = K.novy('okolie breh'); v = svet(nt); t = nt.nodes.new('ShaderNodeTexVoronoi'); t.inputs['Scale'].default_value = 5.5; nt.links.new(v, t.inputs['Vector']); t2 = nt.nodes.new('ShaderNodeTexVoronoi'); t2.inputs['Scale'].default_value = 17; nt.links.new(v, t2.inputs['Vector']); w = biely_sum(nt, t.outputs['Position']); x, y, z = sep(nt, v)
            col = K.mix(nt, 'MIX', w, K.lin('#8c8676'), K.lin('#b8b09c')); col = K.mix(nt, 'MULTIPLY', 1.0, col, K.rozsah(nt, t.outputs['Distance'], .1, .6, 1.12, .55)); col = K.mix(nt, 'MULTIPLY', 1.0, col, K.rozsah(nt, t2.outputs['Distance'], 0, .7, 1.1, .8)); col = K.mix(nt, 'MULTIPLY', K.rozsah(nt, z, .5, .62, 1, 0), col, (.42, .42, .38)); tr = K.rozsah(nt, MO(nt, 'ADD', MO(nt, 'MULTIPLY_ADD', K.sum_(nt, v, .14, 3, .6), .8, MO(nt, 'MULTIPLY', z, 2.0)), MO(nt, 'MULTIPLY', K.sum_(nt, v, .9, 4, .6), .5)), 1.80, 2.05, 0, 1, True); col = K.mix(nt, 'MIX', tr, col, K.lin('#57703a')); nt.links.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .85; nt.links.new(hrb(nt, MO(nt, 'SUBTRACT', 1.0, t.outputs['Distance']), .09, .9), b.inputs['Normal']); return m
        return cache(('breh',), f)
    g = GB(); YS_ = np.concatenate([np.arange(-640, Y0 - 3, 4.0), np.arange(Y0, Y1 + .5, 1.0), np.arange(Y1 + 4, 520, 4.0)]); vn_ = (YS_ >= Y0) & (YS_ <= Y1); prof = [(-1.6, None, .30), (-.5, None, .43), (.15, None, .52), (.9, 0, .60), (1.9, 0, .72), (3.2, .07, .0), (4.8, .06, .0), (6.0, -.08, .0)]; n = len(YS_); o = np.arange(n - 1)
    for BR_, s in ((Bx, 1), (Wx, -1)):               # kamenistý lem pozdĺž oboch brehov
        W = []; ys = YS_
        for k, dz, mn in prof:
            x = BR_(ys) + s * k; z = np.full(n, mn)
            if dz is not None: zt = np.array([zd(a, b) if not (v and a > X0) else -9 for a, b, v in zip(x, ys, vn_)]); zt = np.where(zt < -8, bil(G0, x * S + OX, OY - ys * S), zt); z = np.maximum(np.maximum(zt, .5 if s > 0 else 0) + dz + (.05 if dz >= 0 else 0), mn) if dz >= 0 else np.maximum(zt, 0) + dz
            W.append(np.column_stack([x, ys, z]))
        F = np.concatenate([np.stack([i * n + o, i * n + o + 1, (i + 1) * n + o + 1, (i + 1) * n + o], 1) for i in range(len(W) - 1)]); g.siet(np.concatenate(W), F[:, ::-1] if s > 0 else F, BREH())
    g.obj('okolie breh', KOL, True)
    kam, trs = [], []
    for (x, y) in C:
        for _ in range(2):
            if R_.random() < .75: k = R_.gauss(.3, .55); X = x + k * 10; Y = y + R_.uniform(-5, 5); r = R_.uniform(.12, .42) * (1.35 if R_.random() < .12 else 1); kam.append((*P((X, Y)), max(.42, .5 + k * .1) - r * .15, R_.randrange(5), R_.uniform(0, 6.28), r))
        if ZL.hodnotovy([y / 10], [3.3], 17.0, 91)[0] > .52:
            for _ in range(2): k = R_.uniform(-1.5, .1); trs.append((*P((x + k * 10, y + R_.uniform(-5, 5))), .5, R_.choice((0, 1, 2, 0, 1, 2, 3)), R_.uniform(0, 6.28), R_.uniform(.7, 1.05)))
    q = np.array(kam); K.body('kriky okolie kamene', pr(*[('kamen', v) for v in range(5)]), q[:, :3], KOL, rot=q[:, 4], sc=q[:, 5], idx=q[:, 3].astype(int)); q = np.array(trs); K.body('kriky okolie trstina', pr(*[('trstina', v) for v in range(4)]), q[:, :3], KOL, rot=q[:, 4], sc=q[:, 5], idx=q[:, 3].astype(int)); krok('breh')

    # ---------------------------------------------------------------- autá: dva ľahké modely ako inštancie, bez značiek a tabuliek
    def auto(mid):
        f = next((q for q in (os.path.join(K.MODELY, mid + '.glb'), os.path.join(os.path.dirname(os.path.realpath(K.TEXTURY)), 'models', 'out', mid + '.glb')) if os.path.exists(q)), '')
        if not f: print('[foto] okolie: model auta %s chýba, bez áut' % mid); return None
        pred = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); nove = [o for o in bpy.data.objects if o not in pred]; bpy.context.view_layer.update(); g = GB()
        for o in nove:
            if o.type != 'MESH': continue
            me = o.data; n = len(me.vertices); v = np.empty(n * 3); me.vertices.foreach_get('co', v); A = np.array(o.matrix_world); v = v.reshape(-1, 3) @ A[:3, :3].T + A[:3, 3]; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get('vertices', t); mi = np.empty(len(me.loop_triangles), np.int64); me.loop_triangles.foreach_get('material_index', mi); t = t.reshape(-1, 3)
            for i, m in enumerate(me.materials):
                nm = (m.name if m else '').lower(); w = mi == i
                if not w.any() or 'spz' in nm or 'znak' in nm or 'logo' in nm: continue
                u, inv = np.unique(t[w], return_inverse=True); g.siet(v[u], inv.reshape(-1, 3), LAK('#ffffff', .25) if nm.startswith('lak') else m)
        for o in nove: bpy.data.objects.remove(o, do_unlink=True)
        return g.mesh('okolie auto', True) if not g.empty() else None
    # prevod modelov trvá, preto sa hotové siete odložia do knižnice; pri zmene modelu alebo tohto kódu sa vyrobia nanovo
    ka_ = hashlib.sha1(auto.__code__.co_code + repr([(os.path.basename(q), os.path.getsize(q)) for m_ in ('golf', 'octavia') for q in (os.path.join(K.MODELY, m_ + '.glb'), os.path.join(os.path.dirname(os.path.realpath(K.TEXTURY)), 'models', 'out', m_ + '.glb')) if os.path.exists(q)]).encode()).hexdigest()[:12]; KA = os.path.join(OUT, 'okolie-auta-%s.blend' % ka_)
    if os.path.exists(KA):
        with bpy.data.libraries.load(KA) as (z_, do_): do_.meshes = sorted(m_ for m_ in z_.meshes if m_.startswith('okolie auto'))
        AUTA = list(do_.meshes)
    else:
        AUTA = [m for m in (auto('golf'), auto('octavia')) if m]
        if len(AUTA) == 2:
            for f in glob.glob(os.path.join(OUT, 'okolie-auta-*.blend')): os.remove(f)
            for i, me in enumerate(AUTA): me.name = 'okolie auto %d' % i
            bpy.data.libraries.write(KA, set(AUTA), compress=True)
    AUTO_SMER = -90; FA = ('#d9dbdb', '#8f979c', '#2f4a63', '#7b2b2b', '#3a3f43', '#c9c4b4', '#4f6b5a')
    if AUTA:
        for me in AUTA: me.set_sharp_from_angle(angle=rad(38)); V_ = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V_); V_ = V_.reshape(-1, 3); print('[stat] okolie auto', len(me.polygons), V_.min(0).round(2), V_.max(0).round(2))
        cesty_ = lambda y, d, s: (lo(y) + d, y, math.degrees(math.atan2(-10.0 * s, (lo(y + 5) - lo(y - 5)) * s)), 'c')
        MIESTA = [cesty_(620, 76, -1), cesty_(1545, 43, 1), cesty_(2075, 74, -1), cesty_(150, 46, 1), cesty_(2640, 78, -1)] + [(ph_(3985.9 + 24.8 * t) - 27, 3985.9 + 24.8 * t, a, 't') for t, a in ((5, 194), (6, 14), (10, 194), (11, 14))] + [(1412 + 25 * k, 2668, 92, 't') for k in (1, 3, 6, 7, 9, 11)] + [(2424, 2872, 8, 't'), (1944, 2800, 95, 't'), (3206, 2690, 60, 't'), (3830, 185, 0, 't'), (2010, 3422, 95, 't'), (3096, 1960, 140, 't'), (2322, 560, 85, 't'), (3946, 408, 120, 't')]
        for i, (x, y, a, t) in enumerate(MIESTA):
            if t == 'c': continue                 # 29. 12. 2026: hlavná cesta je bez áut, ostávajú len zaparkované (poradie farieb sa nemení)
            o = bpy.data.objects.new('okolie auto %d' % i, AUTA[i % len(AUTA)]); KOL.objects.link(o); o.location = (*P((x, y)), zr(y, x) + .01 if t == 'c' else float(vys(x, y)) + .085); o.rotation_euler = (0, 0, rad(a + AUTO_SMER))
            for s in o.material_slots:
                if s.material and s.material.name.startswith('okolie lak #ffffff'): s.link = 'OBJECT'; s.material = LAK(FA[(i * 3 + 1) % len(FA)], .22)
    krok('auta')

    # ---------------------------------------------------------------- povrch okolia: farebná mapa + tráva zblízka; do kempu prechádza podľa atribútu 'von', takže sadne na akýkoľvek trávnik kempu
    def mapuj(nt, v, sc_, loc=(0, 0, 0), rot=0.0): m = nt.nodes.new('ShaderNodeMapping'); m.inputs['Scale'].default_value = (sc_,) * 3 if not hasattr(sc_, '__len__') else sc_; m.inputs['Location'].default_value = loc; m.inputs['Rotation'].default_value = (0, 0, rot); nt.links.new(v, m.inputs['Vector']); return m.outputs[0]
    def obr(nt, f, v, cs='Non-Color', ext='REPEAT'): t = nt.nodes.new('ShaderNodeTexImage'); t.image = K.load_img(f, cs); t.extension = ext; nt.links.new(v, t.inputs['Vector']); return t
    def mixs(nt, f, a, b): m = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(f, m.inputs[0]); nt.links.new(a, m.inputs[1]); nt.links.new(b, m.inputs[2]); return m.outputs[0]
    ft, fn, _q, _w = K.tex_set('trava')
    def trava(nt, v, farba, kv=None, vy=None, hl_=None):   # tráva: dve natočené dlaždice okolo priemeru, kvietky, vyššie trsy, hlina záhonov
        u1, u2 = mapuj(nt, v, 1 / 2.3, rot=.6), mapuj(nt, v, 1 / 3.7, (.37, .11, 0), 2.2); a, b = obr(nt, ft, u1, 'sRGB'), obr(nt, ft, u2, 'sRGB'); mean = K.img_mean(a.image); tx = K.mix(nt, 'MIX', K.rozsah(nt, K.sum_(nt, v, .55, 2), .42, .58, 0, 1), a.outputs['Color'], b.outputs['Color']); tx = K.mix(nt, 'MULTIPLY', 1.0, tx, [1 / max(1e-4, q) for q in mean]); bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(tx, bw.inputs[0])
        c = K.mix(nt, 'MULTIPLY', 1.0, farba, K.mix(nt, 'MIX', .3, bw.outputs[0], tx)); nm = nt.nodes.new('ShaderNodeNormalMap'); nm.space = 'WORLD'; nm.inputs['Strength'].default_value = .8; nt.links.new(obr(nt, fn, u1).outputs['Color'], nm.inputs['Color']); n = nm.outputs[0]
        if vy is not None: tr = K.sum_(nt, v, 1.9, 4, .68); c = K.mix(nt, 'MULTIPLY', vy, c, K.rozsah(nt, tr, .3, .7, .66, 1.34)); n = hrb(nt, MO(nt, 'MULTIPLY', tr, vy), .28, .75, n)
        if kv is not None:
            for sk_, pos, f1, f2, pr in ((2.6, (3.1, 7.7, 0), '#f3f1e6', '#e8c93c', .30), (3.4, (9.2, 1.3, 0), '#efe9f0', '#b58fc4', .16)): t = nt.nodes.new('ShaderNodeTexVoronoi'); t.inputs['Scale'].default_value = sk_; nt.links.new(mapuj(nt, v, 1.0, pos), t.inputs['Vector']); w = biely_sum(nt, t.outputs['Position']); maj = MO(nt, 'MULTIPLY', K.rozsah(nt, t.outputs['Distance'], .10, .16, 1, 0), MO(nt, 'LESS_THAN', w, MO(nt, 'MULTIPLY', kv, pr * 2))); c = K.mix(nt, 'MIX', MO(nt, 'MULTIPLY', maj, .85), c, K.mix(nt, 'MIX', MO(nt, 'GREATER_THAN', MO(nt, 'FRACT', MO(nt, 'MULTIPLY', w, 37.0)), .55), K.lin(f1), K.lin(f2)))
        if hl_ is not None: c = K.mix(nt, 'MIX', hl_, c, K.mix(nt, 'MULTIPLY', 1.0, farba, K.rozsah(nt, K.sum_(nt, v, 9, 4, .65), .3, .7, .7, 1.3)))
        d = nt.nodes.new('ShaderNodeBsdfDiffuse'); nt.links.new(c, d.inputs['Color']); nt.links.new(n, d.inputs['Normal']); return d.outputs[0]
    def luka_f(nt, v):                               # farba lúky na okraji mapy a za ním: tá istá funkcia polohy, preto na hranici nevidno prechod; na svahu tmavšia lesná zem
        a, b_ = K.sum_(nt, v, .022, 4, .55), K.sum_(nt, v, .11, 4, .6); c = K.mix(nt, 'MIX', K.rozsah(nt, a, .32, .68, 0, 1, True), K.lin('#566f35'), K.lin('#6b7e40')); c = K.mix(nt, 'MULTIPLY', 1.0, c, K.rozsah(nt, b_, .3, .7, .88, 1.12)); return K.mix(nt, 'MIX', K.rozsah(nt, MO(nt, 'MULTIPLY_ADD', b_, 9.0, sep(nt, v)[2]), 13, 24, 0, .85, True), c, K.mix(nt, 'MULTIPLY', 1.0, K.lin('#47602f'), K.rozsah(nt, b_, .3, .7, .82, 1.18)))
    def vonku(nt):
        v = svet(nt); uv = mapuj(nt, v, (S / 4400, S / 4400, 0), (OX / 4400, 1 - OY / 4400, 0)); f = obr(nt, FM, uv, 'sRGB', 'EXTEND'); q = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(obr(nt, DM, uv, 'Non-Color', 'EXTEND').outputs['Color'], q.inputs[0]); x, y, _z = sep(nt, v)
        d = MO(nt, 'MINIMUM', MO(nt, 'MINIMUM', MO(nt, 'SUBTRACT', x, X0), MO(nt, 'SUBTRACT', X1, x)), MO(nt, 'MINIMUM', MO(nt, 'SUBTRACT', y, Y0), MO(nt, 'SUBTRACT', Y1, y))); k = K.rozsah(nt, MO(nt, 'MULTIPLY_ADD', K.sum_(nt, v, .06, 3), 26.0, d), 16, 58, 1, 0, True); nk = MO(nt, 'SUBTRACT', 1.0, k)      # posledných 40 m mapy prejde do luka_f
        return trava(nt, v, K.mix(nt, 'MIX', k, f.outputs['Color'], luka_f(nt, v)), *(MO(nt, 'MULTIPLY_ADD', o_, nk, MO(nt, 'MULTIPLY', k, c_)) for o_, c_ in zip(q.outputs[:3], (.25, .6, 0.0))))
    def hladina(nt, b):                              # Váh: pokojná modrozelená hladina, široké mierne prúdnice, drobné vlnky, pri brehu presvitá svetlejšie dno; rovnaká zblízka aj v diaľke
        v = svet(nt); vt = mapuj(nt, v, 1.0, rot=rad(-62)); p1 = K.sum_(nt, mapuj(nt, vt, (.009, .028, 1)), 1.0, 3, .5); p2 = K.sum_(nt, mapuj(nt, vt, (.04, .10, 1)), 1.0, 3, .55); v1, v2 = K.sum_(nt, mapuj(nt, vt, (.5, 1.1, 1)), 1.0, 3, .55), K.sum_(nt, mapuj(nt, vt, (2.3, 4.2, 1)), 1.0, 2, .5)
        a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'breh_m'; h = MO(nt, 'MULTIPLY', a.outputs['Fac'], K.rozsah(nt, K.sum_(nt, v, .16, 3, .6), .3, .7, .6, 1.5))
        c = K.mix(nt, 'MIX', K.rozsah(nt, p1, .3, .7, 0, 1, True), K.lin('#304f3d'), K.lin('#3a5c48')); c = K.mix(nt, 'MIX', K.rozsah(nt, h, 2.0, 16, .75, 0, True), c, K.lin('#50704d')); c = K.mix(nt, 'MIX', K.rozsah(nt, h, 0, 3.6, .8, 0, True), c, K.lin('#7d8762')); nt.links.new(c, b.inputs['Base Color']); b.inputs['IOR'].default_value = 1.333; nt.links.new(K.rozsah(nt, p2, .3, .7, .07, .11), b.inputs['Roughness'])
        nt.links.new(hrb(nt, MO(nt, 'MULTIPLY', MO(nt, 'MULTIPLY_ADD', v2, .3, v1), K.rozsah(nt, p2, .3, .7, .75, 1.0)), .10, .75), b.inputs['Normal'])
    def VODA():
        def f(): m, nt, b = K.novy('okolie rieka'); hladina(nt, b); return m
        return cache(('rieka',), f)
    o = bpy.data.objects.get('rieka foto')
    if o: bpy.data.objects.remove(o, do_unlink=True)
    ys = np.concatenate([np.arange(-2840, -700, 20.0), np.arange(-700, 600, 2.0), np.arange(600, 2850, 20.0)]); od_ = (0.0, .8, 1.8, 3.5, 6, 10, 17, 28, 45); xo, xz = Bx(ys) + .8, Wx(ys) - .8; ko = [(xo - q, q) for q in od_] + [(xo + (xz - xo) * f, 60.0) for f in (.32, .5, .68)] + [(xz + q, q) for q in od_[::-1]]
    W = np.concatenate([np.column_stack([x, ys, np.full(len(ys), .56)]) for x, _ in ko]); n = len(ys); o = np.arange(n - 1); me = bpy.data.meshes.new('okolie rieka'); F = np.concatenate([np.stack([i * n + o, i * n + o + 1, (i + 1) * n + o + 1, (i + 1) * n + o], 1) for i in range(len(ko) - 1)]); me.from_pydata(W.tolist(), [], F.tolist()); me.attributes.new('breh_m', 'FLOAT', 'POINT').data.foreach_set('value', np.repeat([q * .917 for _, q in ko], n).astype(np.float32)); me.materials.append(VODA()); me.update(); KOL.objects.link(bpy.data.objects.new('okolie rieka', me))
    RIEKY = {RIVER.name}; von_ok = 0
    for i, m in enumerate(list(ME.materials)):
        if m is None or m.name in RIEKY: ME.materials[i] = VODA(); continue
        nt = m.node_tree; v = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.inputs['Surface'].is_linked), None)
        if v is None: continue
        a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'von'; kv_ = K.rozsah(nt, a.outputs['Fac'], .15, .85, 0, 1, True)
        if 'ZU' in globals() and 'okolie' in ZU.OBR:         # chodník od reštaurácie na cyklotrasu vedie aj po svahu za hranicou kempu: kde je v mape dlažba, farba okolia ju neprekryje
            dl_ = ZU.rgb(nt, ZU.obr(nt, ZU.OBR['okolie'], ZU.uvo(nt, svet(nt))).outputs['Color'])[2]; x_, y_, _z = sep(nt, svet(nt)); tu = MO(nt, 'MULTIPLY', MO(nt, 'MULTIPLY', MO(nt, 'GREATER_THAN', x_, -84.0), MO(nt, 'LESS_THAN', x_, -60.0)), MO(nt, 'MULTIPLY', MO(nt, 'GREATER_THAN', y_, 18.0), MO(nt, 'LESS_THAN', y_, 36.0)))
            kv_ = MO(nt, 'MULTIPLY', kv_, MO(nt, 'SUBTRACT', 1.0, MO(nt, 'MULTIPLY', tu, K.rozsah(nt, MO(nt, 'MULTIPLY_ADD', dl_, 4.0, -2.0), -.02, .02, 1, 0))))
        nt.links.new(mixs(nt, kv_, v.inputs['Surface'].links[0].from_socket, vonku(nt)), v.inputs['Surface']); von_ok += 1
    # päta múrika: chodník, úzky obrubník, pás trávy, múrik; za múrikom zásyp až po pôvodný svah
    def TRAVA_V():
        def f(): m, nt, b = K.novy('okolie trava'); nt.links.new(vonku(nt), next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Surface']); return m
        return cache(('trava von',), f)
    def pas_t(y):                                    # šírka pásu trávy (px), pri vjazdoch sa oblúkom zúži na nulu
        y = np.asarray(y, float); r = np.zeros(y.shape)
        for a, b in MURY: r = np.maximum(r, np.clip(np.minimum(y - a, b - y) / 16, 0, 1) * ((y >= a) & (y <= b)))
        return 7.5 * np.sqrt(np.clip(1 - (1 - r) ** 2, 0, 1))
    g = GB(); hz = lambda y, q_: float(bil(HN, lmur(y) + max(q_, 15.0), y)); pt_ = lambda y: float(lmur(y)) - float(pas_t(y))
    for a, b in MURY:
        pruh(a, b, lambda y: (pt_(y) - .9, zb(y) + .01), lambda y: (pt_(y) - .8, zb(y) + .085), OBR, 4); pruh(a, b, lambda y: (pt_(y) - .8, zb(y) + .085), lambda y: (pt_(y), zb(y) + .085), OBR, 4); pruh(a, b, lambda y: (pt_(y), zb(y) + .075), lambda y: (float(lmur(y)), zb(y) + .13), TRAVA_V(), 4)
        siz = lambda y, a=a, b=b: 27 + 35 * float(np.clip(1 - min(y - a, b - y) / 26, 0, 1)) * (1000 < y < 2060)
        for f0, f1 in zip((0, .12, .3, .5, .75), (.12, .3, .5, .75, 1)): pruh(a, b, lambda y: (float(lmur(y)) + siz(y) * f0, hz(y, siz(y) * f0) + .03), lambda y: (float(lmur(y)) + siz(y) * f1, hz(y, siz(y) * f1) + (.03 if f1 < 1 else -.03)), TRAVA_V(), 6)
    g.obj('okolie pas pri muriku', KOL, True)
    if 'zm_z' in globals():                          # trávnik zo stebiel berie výšku zeme z funkcie zm_z: mimo kempu dostane nové výšky, na ceste, plochách a v domoch nerastie
        zm0_ = globals()['zm_z']; TV_ = [np.array(p, float) for p in [p for _, p in OD.PLOCHY] + SPOJ['asfalt'] + SPOJ['dlazba'] + SPOJ['chodnik'] + [pasik(C_, -w / 2 - .1, w / 2 + .1) for m, w, C_ in ULICE if w > 2.5] + [pasik(CY, -1.7, 1.7)] + PODORYSY]; kr_ = np.array([lo(y) + 134 if 1000 <= y <= 2272 else ro(y) + (36 if 2290 < y <= 3500 else 25) for y in YR])
        def zm_nova(x, y, nad=True):
            z = np.array(zm0_(x, y, nad), float); X, Y = np.asarray(x, float) * S + OX, OY - np.asarray(y, float) * S; von = bil(VG, X, Y) > .05; z = z + np.where(von, bil(DZ, X, Y), 0)
            if not z.ndim or not von.any(): return z
            iv = np.nonzero(von); xs_, ys_, zs = X[iv], Y[iv], z[iv]; tv = np.zeros(len(xs_), bool); m_ = lmur(ys_); pt = pas_t(ys_); mz = np.zeros(len(xs_), bool)
            for p in TV_:
                s = np.flatnonzero((xs_ > p[:, 0].min()) & (xs_ < p[:, 0].max()) & (ys_ > p[:, 1].min()) & (ys_ < p[:, 1].max()))
                if len(s): tv[s] |= vnutri(p, xs_[s], ys_[s])
            for a, b in MURY: mz |= (ys_ > a) & (ys_ < b)
            tv |= (xs_ > np.interp(ys_, YR, LV)) & (xs_ < np.where(mz, m_ - pt + .6, np.interp(ys_, YR, kr_))) & (ys_ > -20) & (ys_ < 4440); tv |= mz & (np.abs(xs_ - m_) < 1.8); s = mz & (xs_ > m_) & (xs_ < m_ + 27); zs = np.where(s, bil(HN, np.maximum(xs_, m_ + 15), ys_) + .03, zs); s = mz & (xs_ <= m_) & (xs_ > m_ - pt); zs = np.where(s, zrv(np.interp(ys_, *np.array(RR, float).T) + 9, ys_) + .10, zs); zs[tv] = -9.0; z[iv] = zs; return z
        globals()['zm_z'] = zm_nova
    print('[stat] okolie: povrch v materiáloch', von_ok); krok('povrch')

    # ---------------------------------------------------------------- diaľka: lúky, políčka s medzami, lesíky, mestečko za riekou a cesta; jemný opar
    DA = bpy.data.objects.get('okolie daleko')
    if DA:
        def POLIA():
            m, nt, b = K.novy('okolie polia'); v = svet(nt); x, y, z = sep(nt, v); L_ = nt.links; vk = K.mix(nt, 'ADD', 1.0, v, K.mix(nt, 'MULTIPLY', 1.0, K.sum_(nt, v, .011, 2), (16, 16, 0))); vv = mapuj(nt, vk, (1 / 110, 1 / 210, 0), rot=.35)
            def bunky(co): t = nt.nodes.new('ShaderNodeTexVoronoi'); t.distance = 'CHEBYCHEV'; t.feature = co; t.inputs['Scale'].default_value = 1; t.inputs['Randomness'].default_value = .55; L_.new(vv, t.inputs['Vector']); return t.outputs
            t1, t2 = bunky('F1'), bunky('F2'); w = biely_sum(nt, t1['Position']); rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.interpolation = 'CONSTANT'; L_.new(w, rp.inputs[0]); cr = rp.color_ramp; F_ = ('#5f7a38', '#6d8240', '#567439', '#85904a', '#66803a', '#768a45', '#51703a', '#969a52')
            while len(cr.elements) < len(F_): cr.elements.new(.5)
            for i, (e, c) in enumerate(zip(cr.elements, F_)): e.position = i / len(F_); e.color = (*K.lin(c), 1)
            luka = luka_f(nt, v); n5 = K.sum_(nt, v, .05, 3); pr = MO(nt, 'SINE', MO(nt, 'MULTIPLY', sep(nt, vv)[0], 260.0)); c = K.mix(nt, 'MULTIPLY', 1.0, rp.outputs[0], K.rozsah(nt, pr, -1, 1, .96, 1.04)); medza = MO(nt, 'MULTIPLY_ADD', n5, .05, MO(nt, 'SUBTRACT', t2['Distance'], t1['Distance'])); c = K.mix(nt, 'MIX', K.rozsah(nt, medza, .045, .10, 1, 0, True), c, luka)      # medzi políčkami je zelená medza, hrany nie sú ostré
            ds = MO(nt, 'MAXIMUM', MO(nt, 'ABSOLUTE', x), MO(nt, 'ABSOLUTE', y)); dn = MO(nt, 'MULTIPLY_ADD', n5, 90.0, ds); c = K.mix(nt, 'MIX', K.rozsah(nt, dn, 440, 640, 0, 1, True), luka, c)
            les = MO(nt, 'MULTIPLY', K.rozsah(nt, MO(nt, 'ADD', K.sum_(nt, v, .0065, 4, .55), K.rozsah(nt, x, 250, 700, -.12, .12)), .50, .56, 0, 1, True), K.rozsah(nt, dn, 340, 480, 0, 1, True)); sl = K.sum_(nt, v, .16, 3, .7)
            d = nt.nodes.new('ShaderNodeBsdfDiffuse'); L_.new(K.mix(nt, 'MULTIPLY', 1.0, K.lin('#3b5228'), K.rozsah(nt, sl, .3, .7, .6, 1.45)), d.inputs['Color']); L_.new(hrb(nt, sl, 7.0, .8), d.inputs['Normal']); o_ = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); L_.new(mixs(nt, les, trava(nt, v, c, .25, .6), d.outputs[0]), o_.inputs['Surface']); return m
        me = DA.data; mn = [m_.name if m_ else '' for m_ in me.materials]; vv = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', vv); vv = vv.reshape(-1, 3); HO = [tuple(p.vertices) for p in me.polygons if mn[p.material_index].startswith('foto hory')]; m = POLIA()
        # hlavná cesta, cyklotrasa a oblúk dlaždených ulíc ďalej za mapou; zem sa pod nimi vyrovná, aby cesta nikde nezmizla ani nevisela
        g = GB(); AS = ASF(); KRJ = STRK('#b7ac96', .035)
        TRASY = []
        def trasa(Q, sir, h0, h1=None, pod=.36):     # Q = stredová čiara (m), h0/h1 = výška na začiatku a konci; vráti (Q, normály vpravo, výšky, dráha)
            d = np.gradient(Q, axis=0); d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]; nn = np.stack([d[:, 1], -d[:, 0]], 1); s = np.concatenate([[0], np.hypot(*np.diff(Q, axis=0).T).cumsum()]); j = np.hanning(15)[1:-1]; j /= j.sum()
            z = np.max([[zd(*p) for p in Q + nn * k * sir] for k in (-1, 0, 1)], 0) + .3; z = np.convolve(np.pad(z, 6, 'edge'), j, 'valid') + .05; L_ = min(70.0, s[-1] / 3); z = h0 + (z - h0) * hl3(clip(s / L_))
            if h1 is not None: z = h1 + (z - h1) * hl3(clip((s[-1] - s) / L_))
            w = (VR[:, 0] > Q[:, 0].min() - 30) & (VR[:, 0] < Q[:, 0].max() + 30) & (VR[:, 1] > Q[:, 1].min() - 30) & (VR[:, 1] < Q[:, 1].max() + 30); w[:n_obv] = False; iv = np.flatnonzero(w)
            for kus in np.array_split(iv, max(1, len(iv) // 2000)):
                if not len(kus): continue
                D_ = VR[kus, None, :2] - Q[None]; r2 = (D_ ** 2).sum(-1); i = r2.argmin(1); bok = np.where((i == 0) | (i == len(Q) - 1), np.sqrt(r2.min(1)), np.abs((D_[np.arange(len(kus)), i] * nn[i]).sum(1))); k = hl3(clip((bok - 1.5 * sir - 1.0) / (2.2 * sir))); poz = (D_[np.arange(len(kus)), i] * d[i]).sum(1) / max(.5, s[-1] / (len(Q) - 1)); VZ[kus, 2] = (np.interp(i + poz, np.arange(len(Q)), z) - pod) * (1 - k) + VZ[kus, 2] * k      # výška cesty presne v mieste kolmého priemetu
            TRASY.append((Q, nn, z, sir)); return Q, nn, z, s
        def pr_(T, a, b, m, dz=0.0, dzb=None):       # pás medzi odsadeniami a, b (čísla alebo polia)
            Q, nn, z, s = T; n = len(Q); a, b = np.broadcast_to(np.asarray(a, float), n)[:, None], np.broadcast_to(np.asarray(b, float), n)[:, None]; A, B = np.column_stack([Q + nn * a, z + dz]), np.column_stack([Q + nn * b, z + (dz if dzb is None else dzb)]); o = np.arange(n - 1); g.siet(np.concatenate([A, B]), np.stack([o, n + o, n + o + 1, o + 1], 1), m)
        n_obv = len(PER); hc = [(p[0], p[1]) for p in CESTY_D]; svx = lambda q: np.stack([(q[:, 0] - OX) / S, (OY - q[:, 1]) / S], 1)
        for y0_, dy, C_ in ((-20, 60, sorted([p for p in hc if p[1] > 170], key=lambda p: p[1])), (4440, -60, sorted([p for p in hc if p[1] < -250], key=lambda p: -p[1]))):
            st_ = lambda y: np.array(P(((lo(y) + ro(y) + 9) / 2, y)), float); z0 = st_(y0_); sm_ = z0 - st_(y0_ + dy); sm_ /= np.hypot(*sm_); C_ = [p for p in C_ if (np.array(p) - z0) @ sm_ > 45]
            if len(C_) < 3: continue
            if y0_ > 0:                              # údaje o ceste na juhu končia za okrajom mapy, ďalej ju oblúk vedie údolím popri rieke
                e_ = np.array(C_[-1], float); u = e_ - np.array(C_[-2]); u /= np.hypot(*u)
                for k in range(45): f = min(1.0, k / 9); v = u * (1 - f) + np.array((-.35, -.937)) * f; e_ = e_ + v / np.hypot(*v) * 30; C_.append(tuple(e_))
            Q = np.array([z0, z0 + sm_ * 14] + C_); s = np.concatenate([[0], np.hypot(*np.diff(Q, axis=0).T).cumsum()]); t = np.arange(0, s[-1], 6.0); Q = np.stack([np.interp(t, s, Q[:, k]) for k in (0, 1)], 1); j = np.hanning(9)[1:-1]; j /= j.sum(); Q[4:-4] = np.stack([np.convolve(Q[:, k], j, 'same')[4:-4] for k in (0, 1)], 1)
            T = trasa(Q, 7.0, zr(y0_, lo(y0_))); e = clip(T[3] / 60); sg = 1 if y0_ < 0 else -1; w0 = (ro(y0_) + 21 - lo(y0_)) / 20 * abs(sm_[1]); w = w0 + (5.0 - w0) * e; vych, zap = 1.5 + (.6 - 1.5) * e, np.full(len(e), .6)      # šírka aj čiary plynulo nadviažu na podrobný úsek
            for a, b in ((-1, -.33), (-.33, .33), (.33, 1)): pr_(T, w * a, w * b, AS)
            kr = w + .9 + .7 * e; pr_(T, kr, kr + .9, KRJ, -.03, -.42); pr_(T, -kr - .9, -kr, KRJ, -.42, -.03)      # krajnica klesne až na zem, cesta nevisí
            for s_ in (-1, 1): pr_(T, *((w, kr) if s_ > 0 else (-kr, -w)), KRJ, -.03); o_ = s_ * (w - (vych if s_ == sg else zap)); pr_(T, o_ - .07, o_ + .07, CIARA, .012)
            Q, nn, z, s = T; d = np.stack([-nn[:, 1], nn[:, 0]], 1)
            for k in range(1, len(Q) - 2, 2): a = Q[k]; b_ = a + d[k] * 3.6; h = nn[k] * .07; zb_ = z[k] + (z[k + 1] - z[k]) * .6 + .014; g.quad([(*(a - h), z[k] + .014), (*(a + h), z[k] + .014), (*(b_ + h), zb_), (*(b_ - h), zb_)], CIARA)
        for w in (CY[CY[:, 1] <= 16][::-1], CY[CY[:, 1] >= 4384]):      # cyklotrasa po hrádzi
            if len(w) > 2: T = trasa(svx(w), 1.7, float(vys(*w[0])) + .06); pr_(T, -1.35, 1.35, AS); [pr_(T, *q, STRK('#b3a98f'), *h) for q, h in (((-1.62, -1.35), (-.03, -.01)), ((1.35, 1.62), (-.01, -.03)), ((-2.5, -1.62), (-.42, -.03)), ((1.62, 2.5), (-.03, -.42)))]
        T = trasa(svx(OKR), 3.4, *(float(vys(*q)) + .078 for q in (OKR[0], OKR[-1]))); pr_(T, -3, 0, MAT['dlazba']()); pr_(T, 0, 3, MAT['dlazba']()); [pr_(T, *q, OBR, *h) for q, h in (((-3.14, -3.0), (.05, .05)), ((3.0, 3.14), (.05, .05)), ((-3.2, -3.14), (-.42, .05)), ((3.14, 3.2), (.05, -.42)))]
        g.obj('okolie cesta v dialke', KOL, True)
        for _ in range(4):                           # kontrola: kde by trojuholníky zeme medzi riadkami siete ešte prečnievali nad cestu, zem sa zníži
            B2 = BVHTree.FromPolygons(VZ[:len(VR)].tolist(), FR.tolist()); dole = np.zeros(len(VZ)); naj = 0.0
            for Q, nn, z, sir in TRASY:
                q = np.arange(0, len(Q) - 1, 1.2 / max(.5, float(np.hypot(*(Q[1] - Q[0]))))); w = np.arange(len(Q)); Qj, nj, zj = (np.stack([np.interp(q, w, a[:, k]) for k in (0, 1)], 1) if a.ndim > 1 else np.interp(q, w, a) for a in (Q, nn, z)); w = (Qj[:, 0] > XA) & (Qj[:, 0] < XE) & (Qj[:, 1] > YA) & (Qj[:, 1] < YE)
                for f in np.linspace(-1, 1, 9):
                    for (x, y), zc in zip((Qj + nj * f * (sir + .3))[w], zj[w]):
                        h = B2.ray_cast(Vector((x, y, 900)), Vector((0, 0, -1)))
                        if h[0] is not None and h[0].z > zc - .12: e = h[0].z - zc + .16; naj = max(naj, e); iv = [v for v in FR[h[2]] if v >= n_obv]; dole[iv] = np.maximum(dole[iv], e)
            print('[stat] okolie: zem nad cestou v diaľke najviac %.2f m' % max(0.0, naj - .16))
            if not naj: break
            VZ[:, 2] -= dole
        g = GB(); g.siet(VZ[:len(VR)], FR, m); g.siet(VZ[len(VR):], FD, m); u, inv = np.unique(np.array(HO), return_inverse=True); g.siet(vv[u], inv.reshape(-1, 4), HAZE); bpy.data.objects.remove(DA, do_unlink=True); g.obj('okolie daleko', KOL, True)
        # domčeky mesta za riekou a na svahu: šesť predlôh ako inštancie
        PRED = []
        for i, (w, d_, e, r, st, kr) in enumerate(((9, 12, 3.4, 7.2, '#efebe1', 'S#a8432f'), (8, 10, 5.6, 9.0, '#ecdca6', 'S#8a4a38'), (11, 9, 3.2, 6.4, '#e6dcc4', 'S#5a5f66'), (10, 13, 3.0, 5.6, '#f3f1ea', 'S#bd7549'), (34, 12, 15, 15, '#ece7da', 'R#b9b8b2'), (24, 12, 11, 11, '#e4d8c6', 'R#b9b8b2'))):
            g = GB(); ws = OMIET(st); g.box((0, 0), w, d_, -2, e, 0, ws); m_ = krytina(kr)
            if r > e: strecha(g, (0, 0, w, d_, e, r, 'y' if d_ > w else 'x'), m_, '#' + kr[2:], 'S'); T = Matrix() if d_ > w else RZ(pi / 2); a, b = (w, d_) if d_ > w else (d_, w); [g.quad([T @ Vector(p) for p in ((-a / 2, s * b / 2, e), (a / 2, s * b / 2, e), (0, s * b / 2, r))], ws) for s in (-1, 1)]
            else: g.box((0, 0), w + .3, d_ + .3, e, e + .5, 0, KRYT); g.box((w * .2, 0), 4, 4, e, e + 2.2, 0, ws)
            for f in range(max(1, int(e / 2.8))):
                for s in (-1, 1): [g.box((-w / 2 + (k + .5) * w / max(2, int(w / 3)), s * d_ / 2), 1.4, .08, .9 + f * 2.8, 2.3 + f * 2.8, 0, SKLO()) for k in range(max(2, int(w / 3)))]
            PRED.append(g.mesh('okolie mesto %d' % i))
        ME_ = []
        for k in range(330): y = R_.uniform(-1300, 1500); ds = R_.uniform(300, 1300); x = float(shore(y)) - ds; t = R_.choices(range(6), (5, 4, 4, 4, 1.2, 1.2) if ds > 480 else (5, 4, 4, 4, 0, 0))[0]; ME_.append((x, y, zd(x, y), t, round(R_.uniform(0, 3)) * pi / 2 + .18 + R_.uniform(-.08, .08)))
        q = np.array(ME_); K.body('okolie mesto', vz(PRED), q[:, :3], KOL, rot=q[:, 4], idx=q[:, 3].astype(int))
        for mm in (m, HAZE, VODA()):                         # opar: za 350 m sa farba jemne mieša so svetlom oblohy, okolie neosvetľuje
            if mm.get('opar') or not mm.node_tree: continue
            nt = mm.node_tree; v = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); s = v.inputs['Surface'].links[0].from_socket; cd = nt.nodes.new('ShaderNodeCameraData'); f = MO(nt, 'SUBTRACT', 1.0, MO(nt, 'EXPONENT', MO(nt, 'MULTIPLY', MO(nt, 'MAXIMUM', MO(nt, 'SUBTRACT', cd.outputs['View Distance'], 350.0), 0.0), -1 / 6000))); e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*K.lin('#9fb6d2'), 1); e.inputs[1].default_value = .62; nt.links.new(mixs(nt, f, s, e.outputs[0]), v.inputs['Surface']); mm['opar'] = 1
            try: mm.cycles.emission_sampling = 'NONE'
            except Exception: pass
    troj = sum(len(o.data.loop_triangles) if (o.data.calc_loop_triangles() or True) else 0 for o in KOL.objects if o.type == 'MESH'); print('[stat] okolie: objektov %d, trojuholníkov %d' % (len(KOL.objects), troj)); krok('hotovo')
_stav = rd.getstate(); _okolie(); rd.setstate(_stav); del _okolie, _stav
