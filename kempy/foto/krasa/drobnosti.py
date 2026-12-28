# Drobnosti kempu v detaile: skrinky, stojany na vodu, tabuľky parciel, lampy, stoly, ležadlá, kvetináče, ihrisko, športoviská, tabule, prístrešky, mostíky, zábradlia a ploty.
# Nahrádza objekty 'veci podla fotiek', 'vybavenie foto', 'plosina …' a 'text …'. Polohy, rozmery a výšky ostávajú z dát (D) a z detaily.py, mení sa len prevedenie. Rastliny v nádobách kreslí kriky.py.
# Opakované kusy sa postavia raz (predloha so zaoblenými hranami) a ďalej sú to len odkazy na tú istú sieť. Všetko beží vo funkcii, aby neprepísalo premenné scény.
def _drobnosti():
    import re, random, stavby as T, kniznica as K
    from stavby import bx, tram, rur, kv
    t0 = time.time(); pi, rad = math.pi, math.radians; TR, RZ, RX, RY, DG = K.TR, K.RZ, K.RX, K.RY, K.DG; R_ = random.Random(612); E4 = Matrix.Identity(4); JE = lambda m: m not in KRASA_BEZ and (not KRASA_LEN or m in KRASA_LEN)
    for o in list(bpy.data.objects):
        if o.name in ('veci podla fotiek', 'vybavenie foto') or o.name.startswith(('text ', 'plosina ')): bpy.data.objects.remove(o, do_unlink=True)
    KD = coll('12 Krasa drobnosti', C_PHOTO); PR, PIS, DOLE = {}, {}, lambda p: min(0.0, z_at(p[0], p[1]))
    # ---------------------------------------------------------------- materiály
    ANTR, BIELA, CIER, NER, MOS, BET = K.LAK('#3f474e', .4), K.LAK('#efeee9', .32), K.LAK('#22262a', .42), T.NEREZ(), K.KOV('#c09a52', .28), T.BETON('#cbc8be'); DUB, SMR, TMA = T.DREVO('#b08457'), T.DREVO('#a5774b'), T.DREVO('#6b4630'); PISMO, TPIS = K.plain('pismo biele', '#f6f5f0', .5), K.plain('pismo tmave', '#24282b', .5)
    TER, ZLT, SED, ZEM_ = T.KUSY('#bd6a48', .05, .06, .7, .3, 9), K.LAK('#ecbc2c', .35), T.KUSY('#d6d3ca', .04, .05, .6, .35, 6), K.plain('zemina', '#3a2c22', .95); KAM = [T.KUSY(c, .1, .1, .62, .35, 11) for c in ('#b3a999', '#9d968a', '#c4baa8', '#8f897f', '#aa9c84')]; SKL = K.plain('svetlo lampa kempu', '#f1ead6', .3, emit=.12); SKL['vecer'] = 5.0; RET = K.KOV('#a8adaf', .35)
    def SLZA():                                  # slzičkový plech lávok: striedavo pootočené kvapky
        def f():
            m, nt, b = K.novy('slzickovy plech'); op = lambda *q: K.mat_op(nt, *q); tc = nt.nodes.new('ShaderNodeTexCoord'); s = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], s.inputs[0]); x, y = s.outputs[0], s.outputs[1]; u, v = op('MULTIPLY', op('ADD', x, y), 17.0), op('MULTIPLY', op('SUBTRACT', x, y), 17.0)
            fu, fv = op('SUBTRACT', op('FRACT', u), .5), op('SUBTRACT', op('FRACT', v), .5); par = op('GREATER_THAN', op('FRACT', op('MULTIPLY', op('ADD', op('FLOOR', u), op('FLOOR', v)), .5)), .25); el = lambda a, c: op('ADD', op('POWER', op('MULTIPLY', a, 2.5), 2.0), op('POWER', op('MULTIPLY', c, 7.5), 2.0)); d = op('ADD', op('MULTIPLY', el(fu, fv), par), op('MULTIPLY', el(fv, fu), op('SUBTRACT', 1.0, par)))
            bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .9; bp.inputs['Distance'].default_value = .004; nt.links.new(K.rozsah(nt, d, .55, 1.0, 1, 0, True), bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal']); b.inputs['Base Color'].default_value = (*K.lin('#a9afb1'), 1); b.inputs['Metallic'].default_value = .75; b.inputs['Roughness'].default_value = .42; return m
        return T._cache(('slza',), f)
    # ---------------------------------------------------------------- pomôcky
    def daj(kl, stavaj, B=E4, skos=.004, uhol=35, kusy=2):       # predloha podľa kľúča + kópia na mieste B
        if kl not in PR: g = T.GBK(); stavaj(g); PR[kl] = T.predloha(g, 'vec ' + str(kl), skos, uhol, kusy)
        o = bpy.data.objects.new('vec ' + str(kl), PR[kl]); KD.objects.link(o); o.matrix_world = B; return o
    def vedla(B):                                # vec, ktorá by po zaoblení cesty stála na asfalte, sa posunie tesne za obrubník
        if 'ZEM' not in globals(): return B
        A = ZEM['m'][1]; x, y = B.translation.x, B.translation.y; f = lambda x, y: float(ZMA.vzorka(A, x, y))
        if f(x, y) > .2 or f(x, y) < -1.9: return B
        for _ in range(60):
            gx, gy = f(x + .1, y) - f(x - .1, y), f(x, y + .1) - f(x, y - .1); d = math.hypot(gx, gy)
            if f(x, y) > .42 or d < 1e-6: break
            x += gx / d * .06; y += gy / d * .06
        print('[moje] drobnosti: vec z asfaltu (%.1f, %.1f) na okraj (%.1f, %.1f)' % (*B.translation.xy, x, y)); return Matrix.Translation((x - B.translation.x, y - B.translation.y, 0)) @ B
    def pis(g, txt, v, M, m, font='segoeuib.ttf', roz=1.0):      # nápis z pamäte: v = výška veľkých písmen, čelo −Y
        k = (txt, font, roz, m.name)
        if k not in PIS: q = K.GB(); T.napis(q, txt, 1.0, E4, m, .02, font, roz); PIS[k] = q
        g.pripoj(PIS[k], M @ DG(v, v, v))
    def rr(w, d, r, z, n=4, cx=0.0, cy=0.0): return [(cx + sx * (w / 2 - r) + r * math.cos(a0 + pi / 2 * i / n), cy + sy * (d / 2 - r) + r * math.sin(a0 + pi / 2 * i / n), z) for sx, sy, a0 in ((1, 1, 0), (-1, 1, pi / 2), (-1, -1, pi), (1, -1, 1.5 * pi)) for i in range(n + 1)]      # zaoblený obdĺžnik
    def disk(g, M, r, h, m, n=40): T.prstence(g, M, [(.001, 0), (r - h * .35, 0), (r, h * .35), (r, h * .65), (r - h * .35, h), (.001, h)], m, n)
    def tabula(g, w, h, m, ram=None, hr=.03, r=.03): T.loft(g, [[(x, y, z) for x, z, _ in rr(w, h, r, 0)] for y in (-hr / 2, hr / 2)], m); ram and T.loft(g, [[(x, y, z) for x, z, _ in rr(w + .03, h + .03, r + .015, 0)] for y in (-hr / 2 + .006, hr / 2 - .006)], ram)
    P3 = lambda p, z=0.0: Vector((*P(p), z)); smer = lambda a, b: math.atan2(b[1] - a[1], b[0] - a[0])
    def kamen(seed):                             # hladký riečny kameň s polomerom 1
        def f(g):
            q = random.Random(seed); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0); fz = [q.uniform(0, 6) for _ in range(6)]; V = []
            for v in bm.verts: p = v.co; n = 1 + .13 * math.sin(2.1 * p.x + fz[0]) * math.cos(1.7 * p.y + fz[1]) + .1 * math.sin(2.6 * p.z + 1.9 * p.x + fz[2]) + .05 * math.sin(5 * p.y + fz[3]) * math.sin(4.4 * p.x + fz[4]); V.append((p.x * n, p.y * n, p.z * n * .72))
            g.siet(V, [[v.index for v in f_.verts] for f_ in bm.faces], KAM[seed % 5]); bm.free()
        return f
    # ---------------------------------------------------------------- energia a voda
    def skrinka(g):                              # rozvodná skrinka na nohách, dvierka z oboch strán (B/08)
        g.mat_box(TR((0, 0, .028)) @ DG(.62, .4, .055), BET); [g.mat_box(TR((x, 0, .24)) @ DG(.05, .05, .38), ANTR) for x in (-.17, .17)]; g.mat_box(TR((0, 0, .76)) @ DG(.5, .2, .72), ANTR); g.mat_box(TR((-.31, 0, 1.0)) @ DG(.13, .17, .22), ANTR); g.mat_box(TR((0, 0, 1.146)) @ RY(.06) @ DG(.62, .3, .022), K.LAK('#2f363c', .35))
        for s in (-1, 1):
            for x, z, w, h in ((-.121, .945, .222, .31), (.121, .945, .222, .31), (-.121, .59, .222, .33), (.121, .59, .222, .33)): g.mat_box(TR((x, s * .104, z)) @ DG(w, .016, h), K.LAK('#4a535a', .38)); g.cyl(TR((x + .075, s * .115, z)) @ RX(pi / 2), .012, .012, .012, 12, NER)
            for x in (-.121, .121): g.mat_box(TR((x, s * .114, 1.03)) @ DG(.1, .008, .03), K.LAK('#e9c338', .4))
    def vodny_stojan(g):                         # biely stojan s mosadzným kohútikom a mriežkou (B/11)
        g.mat_box(TR((0, 0, .025)) @ DG(.34, .34, .05), BET); g.mat_box(TR((0, 0, .48)) @ DG(.1, .1, .88), BIELA); g.mat_box(TR((0, 0, .945)) @ DG(.12, .12, .025), ANTR); [g.mat_box(TR((-.1 + i * .025, -.115, .054)) @ DG(.012, .09, .008), ANTR) for i in range(9)]
        g.cyl(TR((0, -.052, .8)) @ RX(pi / 2), .026, .026, .008, 18, MOS); rur(g, T.oblucik([(0, -.05, .8), (0, -.15, .8), (0, -.155, .71)], .04, 6), .013, MOS, 10); g.cyl(TR((0, -.1, .826)), .009, .009, .04, 10, MOS); g.mat_box(TR((0, -.1, .85)) @ DG(.075, .016, .009), K.LAK('#2f6fb5', .35))
    def blizka(x, y):                            # najbližšia parcela
        naj = None
        for p in D['parcels']:
            if p['t'] not in ('M', 'L', 'XL'): continue
            c = P(p['c']); a = rad(p['ang']); dx, dy = x - c[0], y - c[1]; u = abs(dx * math.cos(a) - dy * math.sin(a)) - p['w'] / S / 2; v = abs(dx * math.sin(a) + dy * math.cos(a)) - p['h'] / S / 2; d = math.hypot(max(0, u), max(0, v)) + max(min(u, 0), min(v, 0)) * -.02
            if naj is None or d < naj[0]: naj = (d, p['id'])
        return naj[1]
    def crepnik(m, seed):
        def f(g):
            q = random.Random(seed); T.kvetinac(g, E4, .118, .163, .31, m, False); g.cyl(TR((0, 0, .27)), .145, .145, .02, 20, ZEM_); g.mat_box(TR((0, 0, .53)) @ DG(.036, .022, .52), T.DREVO('#b0906a'))
            for i in range(26): a, r = q.uniform(0, 6.283), .125 * math.sqrt(q.random()); g.ball(TR((math.cos(a) * r, math.sin(a) * r, .285)) @ RZ(q.uniform(0, 3)) @ DG(q.uniform(.9, 1.3), 1, .65), q.uniform(.018, .028), T.KUSY('#e4dfd2', .1, .05, .6, .35, 20), 2)
        return f
    TAB, TABR = K.LAK('#54688a', .4), K.LAK('#4a9fd2', .35)
    def cislo(kod):                              # modrá tabuľka s číslom parcely z oboch strán (A/14)
        def f(g):
            tabula(g, .245, .335, TAB, TABR, .02, .018); t = re.match(r'([A-Z]+)(\d+)', kod)
            for r in (0, pi): F = RZ(r) @ TR((0, -.0105, 0)); pis(g, t.group(1), .088, F @ TR((0, 0, .083)), PISMO); pis(g, t.group(2), .088, F @ TR((0, 0, -.037)), PISMO); pis(g, 'Pullmann', .021, F @ TR((0, 0, -.133)), PISMO)
        return f
    # ---------------------------------------------------------------- sedenie, tienenie, kvetináče
    def lezadlo(ut): return lambda g: T.lehatko(g, g, RZ(pi / 2), None, None, ut)
    def dracena(pot, seed):                      # nádoba s bordovou dracénou a petúniami pri okraji (A/12)
        def f(g):
            q = random.Random(seed); T.kvetinac(g, E4, .172, .25, .52, pot); BO, ZE_ = T.LIST('#7a2f3a'), T.LIST('#6f9a49')
            for k in range(46):
                a, el, ln = q.uniform(0, 6.28), q.uniform(.5, 1.5), q.uniform(.5, .8); u = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-u.y, u.x, 0)); V = []
                for i in range(7): t = i / 6; w = .019 * (1 - t ** 2.2) + .002; p = u * (ln * t * math.cos(el) * (1 + .3 * t)) + Vector((0, 0, .48 + ln * t * math.sin(el) - .26 * ln * t * t * math.cos(el))); V += [p - s * w + Vector((0, 0, w * .5)), p, p + s * w + Vector((0, 0, w * .5))]
                g.siet(np.array([tuple(p) for p in V]), [[i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3] for i in range(6) for j in (0, 1)], BO if q.random() < .85 else ZE_)
            for i in range(7): a = i * 2 * pi / 7; T.trs(g, TR((math.cos(a) * .19, math.sin(a) * .19, .47)), .12, .13, 26, ZE_, seed * 9 + i, False, K.plain('kvet ' + ('#e58fa8', '#f4efe6')[i % 2], ('#e58fa8', '#f4efe6')[i % 2], .6), 1.0, .026)
        return f
    def nadoba(m, r0, r1, h, kmen=None):         # nádoba s kmienkom, korunu kreslí kriky.py
        def f(g): T.kvetinac(g, E4, r0, r1, h, m); kmen and rur(g, [(0, 0, h - .06), (.006, .004, h + kmen * .5), (0, 0, h + kmen)], [.02, .016, .013], T.DREVO('#7d6048'), 9)
        return f
    def oblaciky(w, h, d, seed):                 # múrik z riečnych okruhliakov
        def f(g):
            q = random.Random(seed); g.mat_box(TR((0, 0, h / 2)) @ DG(w - .05, d - .05, h), T.KUSY('#a69e90', .02, .08, .95, .15, 9))
            for st in range(4):
                l = w if st < 2 else d; n, m = max(2, int(l / .115)), max(2, int(h / .1))
                for i in range(n):
                    for j in range(m): u = -l / 2 + (i + .5 + (j % 2) * .4 - .2) * l / n; z = (j + .5) * h / m; o = (d if st < 2 else w) / 2 - .028; p = (u, o * (1 if st == 0 else -1), z) if st < 2 else (o * (1 if st == 2 else -1), u, z); g.ball(TR(p) @ RX(q.uniform(-.3, .3)) @ DG(q.uniform(.95, 1.3), q.uniform(.85, 1.1), q.uniform(.85, 1.1)), q.uniform(.047, .058), q.choice(KAM), 2)
        return f
    def kam_lavica(g): oblaciky(1.15, .42, .5, 5)(g); [g.mat_box(TR((0, -.24 + i * .12, .447)) @ DG(1.24, .112, .042), T.DREVO('#b8764a')) for i in range(5)]
    def kam_pult(g): oblaciky(1.8, .92, .9, 6)(g); g.mat_box(TR((0, 0, .95)) @ DG(2.0, 1.05, .055), T.KUSY('#ece9e1', .0, .06, .25, .5, 2.2, 0))
    def zahon(w, h, d):                          # vyvýšený záhon z dosiek
        def f(g):
            n = max(2, round(h / .16)); hh = h / n; m = T.DREVO('#7a3f2e')
            for k in range(n): z = (k + .5) * hh; [g.mat_box(TR((0, s * d / 2, z)) @ DG(w + .035, .035, hh - .007), m) for s in (-1, 1)]; [g.mat_box(TR((s * w / 2, 0, z)) @ DG(.035, d - .035, hh - .007), m) for s in (-1, 1)]
            [g.mat_box(TR((0, s * d / 2, h + .012)) @ DG(w + .1, .085, .026), m) for s in (-1, 1)]; [g.mat_box(TR((s * w / 2, 0, h + .012)) @ DG(.085, d - .085, .026), m) for s in (-1, 1)]; g.mat_box(TR((0, 0, h - .06)) @ DG(w - .035, d - .035, .04), ZEM_)
        return f
    # ---------------------------------------------------------------- lampy
    def lampa_k(g):                              # biela kužeľová pätka, svetlý stĺp, tmavá hlava s tanierom (A/10, B/03)
        HL, BI = K.LAK('#3d4549', .4), T.KUSY('#ecebe5', .0, .05, .7, .3, 5); T.prstence(g, E4, [(.001, 0), (.29, 0), (.3, .02), (.285, .06), (.235, .07), (.232, .1), (.155, 1.28), (.15, 1.34), (.08, 1.4), (.066, 1.42), (.06, 2.4), (.052, 3.84)], BI, 28)
        T.prstence(g, E4, [(.052, 3.8), (.07, 3.83), (.076, 3.9), (.05, 3.97), (.022, 4.0), (.02, 4.3)], HL, 20); T.prstence(g, E4, [(.001, 4.3), (.2, 4.3), (.235, 4.315), (.24, 4.35), (.2, 4.385), (.11, 4.41), (.001, 4.42)], HL, 36); T.prstence(g, E4, [(.001, 4.285), (.185, 4.285), (.19, 4.302)], SKL, 32)
        for k in range(4): a = k * pi / 2 + .4; c, s = math.cos(a), math.sin(a); rur(g, T.oblucik([(c * .05, s * .05, 3.92), (c * .15, s * .15, 4.05), (c * .222, s * .222, 4.31)], .1, 5), .011, HL, 8)
    def lampa_t(patka):                          # štíhly hliníkový stĺp s plochým tanierom (B/41, B/50, B/51)
        def f(g):
            ST, TA = K.LAK('#a3aaac', .38), K.LAK('#c4c8c6', .35); patka and T.prstence(g, E4, [(.001, 0), (.2, 0), (.205, .03), (.12, .97), (.1, 1.0), (.04, 1.0)], T.KUSY('#d3d0c7', .0, .05, .8, .3, 5), 28)
            T.prstence(g, E4, [(.09, 0), (.09, .012), (.046, .02), (.044, 2.2), (.036, 4.16)], ST, 18); T.prstence(g, E4, [(.036, 4.12), (.11, 4.16), (.2, 4.26), (.2, 4.28)], SKL, 32); T.prstence(g, E4, [(.2, 4.27), (.295, 4.285), (.305, 4.31), (.29, 4.345), (.12, 4.385), (.001, 4.39)], TA, 40)
        return f
    # ---------------------------------------------------------------- ihrisko (A/11)
    def veza(g):                                 # veža so strieškou, lezeckou stenou a žltou šmykľavkou
        q = .66; m, ms = T.DREVO('#5d4030'), T.DREVO('#7a553c'); zl = K.LAK('#f0cd2f', .28); TK = K.KOV('#8f9698', .4)
        for sx in (-1, 1):
            for sy in (-1, 1): g.mat_box(TR((sx * q, sy * q, 1.29)) @ DG(.105, .105, 2.54), m); g.mat_box(TR((sx * q, sy * q, .02)) @ DG(.14, .14, .04), TK)
            for a, b in ((-1, 1), (1, -1)): tram(g, (sx * (q + a * .012), a * q, .16), (sx * (q + a * .012), b * q, 1.12), .035, .08, m)
            g.mat_box(TR((sx * q, 0, 1.2)) @ DG(.05, 1.4, .14), m); g.mat_box(TR((sx * q, 0, 1.93)) @ DG(.075, 1.42, .06), ms); [g.mat_box(TR((sx * (q + .03), -.57 + k * .1425, 1.56)) @ DG(.022, .125, .7), ms) for k in range(9)]; g.mat_box(TR((0, sx * q, 2.5)) @ DG(1.52, .07, .12), m)
            F = TR((0, sx * .44, 2.82)) @ RX(-sx * .62)
            for k in range(7): g.mat_box(F @ TR((0, sx * (-.47 + k * .157), .012 + .006 * (k % 2))) @ RX(sx * .05) @ DG(1.78, .176, .02), T.DREVO('#7d4a36'))
            [tram(g, (s * .7, 0, 3.09), (s * .7, sx * .86, 2.475), .05, .08, m) for s in (-1, 1)]
            g.siet([(sx * .7, -.72, 2.55), (sx * .7, .72, 2.55), (sx * .7, 0, 3.07)], [[0, 1, 2]], ms)
        g.mat_box(TR((0, 0, 3.145)) @ DG(1.8, .16, .025), T.DREVO('#7d4a36')); [g.mat_box(TR((-.576 + k * .144, 0, 1.262)) @ DG(.137, 1.38, .034), ms) for k in range(9)]; tram(g, (-q, q, 1.93), (-.1, q, 1.93), .06, .06, ms); [g.mat_box(TR((-.57 + k * .14, q + .03, 1.56)) @ DG(.125, .022, .7), ms) for k in range(4)]
        L_ = TR((0, -1.0, .62)) @ RX(-.47); g.mat_box(L_ @ DG(.86, .036, 1.44), K.LAK('#3a4148', .5)); [tram(g, (s * .4, -.72, 1.22), (s * .4, -1.27, .02), .05, .06, m) for s in (-1, 1)]
        for i, (x, z) in enumerate(((-.25, -.5), (.2, -.34), (-.08, -.14), (.26, .04), (-.24, .16), (.08, .34), (-.2, .5), (.28, .55))): c = ('#e8735a', '#f0cd2f', '#58a7c4', '#7fb85a')[i % 4]; g.ball(L_ @ TR((x, -.035, z)) @ RY(i * .8) @ DG(1.25, .65, .85), .05, K.LAK(c, .45), 2)
        C = T.oblucik([(.2, .6, 1.285), (.2, 1.0, 1.2), (.2, 2.3, .34), (.2, 2.92, .24)], .5, 9); C = [Vector(p) for p in C]; S_ = []
        for i, p in enumerate(C): t = (C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]).normalized(); n = Vector((0, -t.z, t.y)); S_.append([p + Vector((x, 0, 0)) + n * z for x, z in ((-.27, .17), (-.25, .185), (-.23, .17), (-.215, .05), (-.16, .012), (0, 0), (.16, .012), (.215, .05), (.23, .17), (.25, .185), (.27, .17), (.245, .02), (.17, -.022), (0, -.034), (-.17, -.022), (-.245, .02))])
        T.loft(g, S_, zl); [rur(g, [(.2 + s * .17, 2.62, .26), (.2 + s * .19, 2.62, 0)], .02, TK, 10) for s in (-1, 1)]; [rur(g, T.oblucik([(.2 + s * .3, .68, 1.28), (.2 + s * .3, .74, 1.95), (.2 + s * .3, 1.02, 1.55), (.2 + s * .3, 1.06, 1.22)], .16, 6), .018, zl, 10) for s in (-1, 1)]
    def hojdacka(g):                             # modrá hojdačka so zelenými sedákmi
        MH, SE = K.LAK('#3a73c4', .32), K.plain('sedak zeleny', '#3f8f7f', .5); rur(g, [(-1.72, 0, 2.25), (1.72, 0, 2.25)], .05, MH, 16)
        for sx in (-1, 1):
            [rur(g, [(sx * 1.74, sy * .64, 0), (sx * 1.62, sy * .03, 2.26)], .042, MH, 14) for sy in (-1, 1)]; rur(g, [(sx * 1.7, -.42, .82), (sx * 1.7, .42, .82)], .024, MH, 10); [g.cyl(TR((sx * 1.74, sy * .64, .012)), .075, .075, .024, 18, NER) for sy in (-1, 1)]
        for x in (-.72, .72):
            for q in (-.23, .23): rur(g, [(x + q, 0, 2.21), (x + q, .03, .5)], .0075, RET, 6); T.prstenec(g, TR((x + q, 0, 2.25)) @ RY(pi / 2), .06, .009, RET, 16, 6)
            T.loft(g, [[(x + sx, .03 + dy, .5 - .075 * math.sin(pi * (sx + .24) / .48) + dz) for dy, dz in ((-.085, 0), (.085, 0), (.085, .022), (-.085, .022))] for sx in np.linspace(-.24, .24, 9)], SE)
    def hupacka(g):                              # hojdačka na pružinovom podstavci
        F = TR((0, 0, .52)) @ RY(-.13); m, r = K.LAK('#3f9cc4', .35), K.LAK('#3a73c4', .32); g.mat_box(F @ DG(2.7, .22, .07), m); T.loft(g, [rr(.34, .34, .06, 0), rr(.32, .32, .06, .06), rr(.16, .2, .05, .46)], r); g.cyl(TR((0, 0, .47)) @ RX(pi / 2), .05, .05, .27, 18, NER)
        for s in (-1, 1): g.mat_box(F @ TR((s * 1.13, 0, .055)) @ DG(.34, .26, .04), K.LAK('#f0cd2f', .35)); rur(g, [F @ Vector(p) for p in T.oblucik([(s * .88, -.14, .03), (s * .86, -.14, .3), (s * .86, .14, .3), (s * .88, .14, .03)], .1, 6)], .015, r, 10)
    def panel_h(g):                              # tyrkysový herný panel v oranžovom ráme
        OR, TY = K.LAK('#e8693f', .35), K.LAK('#36a3a0', .35); [g.mat_box(TR((s * .48, 0, .74)) @ DG(.08, .08, 1.48), OR) for s in (-1, 1)]; g.mat_box(TR((0, 0, 1.42)) @ DG(.92, .075, .08), OR); g.mat_box(TR((0, 0, .14)) @ DG(.92, .06, .06), OR); g.mat_box(TR((0, 0, .78)) @ DG(.9, .028, 1.18), TY); [T.prstence(g, TR((s * .48, 0, 1.48)), [(.05, 0), (.045, .025), (.001, .04)], OR, 14) for s in (-1, 1)]
    def pruzina(g):                              # limetkové hojdadlo na pružine
        LI = K.LAK('#a9d235', .35); g.cyl(TR((0, 0, .015)), .16, .16, .03, 24, NER); rur(g, [(.075 * math.cos(t), .075 * math.sin(t), .04 + .31 * t / (12 * pi)) for t in np.linspace(0, 12 * pi, 97)], .013, K.LAK('#ecebe6', .35), 7); g.mat_box(TR((0, 0, .395)) @ DG(.86, .2, .04), LI)
        for s in (-1, 1): T.loft(g, [[(s * .25 + dx, y, .62 + z) for y, z, _ in rr(.46, .42, .13, 0, 5)] for dx in (-.014, .014)], LI)
        g.mat_box(TR((0, 0, .5)) @ DG(.48, .24, .035), K.LAK('#f3f1ea', .35)); rur(g, [(-.25, -.12, .74), (.25, -.12, .74)], .014, ANTR, 10); rur(g, [(-.4, -.06, .43), (-.4, .06, .43)], .012, ANTR, 8)
    def murik(l, h):                             # betónový múrik pieskoviska s dreveným sedením
        def f(g): T.loft(g, [rr(l, .25, .012, 0, 1), rr(l, .25, .012, h, 1)], T.KUSY('#cdcac1', .0, .05, .8, .3, 1.6, .15)); n = max(1, round(l / 1.8)); [g.mat_box(TR((-l / 2 + (i + .5) * l / n, s * .105, h + .026)) @ DG(l / n - .008, .2, .044), T.DREVO('#b07f52')) for i in range(n) for s in (-1, 1)]
        return f
    def pnik(g): T.prstence(g, E4, [(.001, 0), (.31, 0), (.32, .015), (.32, .15), (.001, .15)], K.LAK('#f1efe8', .45), 32); T.prstence(g, E4, [(.31, .15), (.33, .16), (.33, .235), (.315, .25), (.001, .25)], T.DREVO('#b5794c'), 32)
    # ---------------------------------------------------------------- odpad, servis, drobný mobiliár
    def kos(g):                                  # okrúhly kôš: plechový valec s lamelami a strieškou
        GR = K.LAK('#42564a', .42); T.prstence(g, E4, [(.001, .02), (.13, .02), (.14, .04), (.05, .055), (.045, .09), (.185, .1), (.19, .12), (.2, .7), (.001, .7)], GR, 28); [g.mat_box(RZ(i * 2 * pi / 18) @ TR((.207, 0, .42)) @ RY(.016) @ DG(.014, .058, .54), T.DREVO('#9a6e47')) for i in range(18)]; T.prstence(g, E4, [(.2, .7), (.235, .7), (.24, .715), (.236, .735), (.19, .745)], GR, 28); [rur(g, [(math.cos(a) * .19, math.sin(a) * .19, .72), (math.cos(a) * .19, math.sin(a) * .19, .86)], .008, GR, 7) for a in (0, pi / 2, pi, 1.5 * pi)]; T.prstence(g, E4, [(.225, .845), (.24, .855), (.2, .89), (.1, .915), (.001, .92)], GR, 28)
    def popolnica(telo, veko):                   # 240 l nádoba na kolieskach
        def f(g):
            m, v = K.LAK(telo, .45), K.LAK(veko, .4); T.loft(g, [rr(.44, .5, .05, .07, 3, 0, .02), rr(.5, .58, .05, .35, 3, 0, .01), rr(.56, .68, .05, .94, 3)], m); T.loft(g, [rr(.6, .74, .06, .93, 3), rr(.6, .74, .06, .975, 3)], m); T.loft(g, [rr(.61, .77, .07, .98, 3), rr(.61, .77, .07, 1.0, 3), rr(.5, .62, .07, 1.05, 3)], v); rur(g, [(-.24, .4, .965), (.24, .4, .965)], .017, m, 10)
            for s in (-1, 1): g.cyl(TR((s * .26, .27, .1)) @ RY(pi / 2), .1, .1, .055, 24, T.GUMA_C()); g.cyl(TR((s * .29, .27, .1)) @ RY(pi / 2), .055, .055, .01, 18, m); g.mat_box(TR((s * .2, .37, .965)) @ DG(.03, .08, .03), m)
        return f
    def kontajner(c):                            # 1100 l kontajner so skoseným telom a oblým vekom
        def f(g):
            m = K.LAK(c, .4); tm = K.LAK('#2b3033', .45); T.loft(g, [rr(.98, .74, .07, .17, 4), rr(1.04, .8, .07, .45, 4), rr(1.14, .9, .07, 1.17, 4)], m); T.loft(g, [rr(1.2, .96, .06, 1.16, 4), rr(1.2, .96, .06, 1.2, 4)], m); [g.mat_box(TR((-.42 + i * .21, -.43, .74)) @ RX(-.065) @ DG(.045, .03, .8), m) for i in range(5)]
            T.loft(g, [[(x, .49 * math.cos(a), 1.2 + .13 * math.sin(a) + .008 * (abs(x) < .59)) for a in np.linspace(0, pi, 13)] for x in (-.605, -.59, -.2, .2, .59, .605)], m if c in ('#c2353c', '#2f6cb0', '#3f8a50') else tm)
            for x in (-.42, .42):
                for y in (-.3, .3): g.cyl(TR((x, y, .085)) @ RY(pi / 2), .085, .085, .045, 22, T.GUMA_C()); g.mat_box(TR((x, y, .15)) @ DG(.09, .12, .05), NER)
            [rur(g, T.oblucik([(s * .58, -.18, 1.08), (s * .65, -.18, 1.08), (s * .65, .18, 1.08), (s * .58, .18, 1.08)], .05, 4), .014, tm, 8) for s in (-1, 1)]
        return f
    def pult_knihy(g):                           # drevená skrinka na nohách
        [g.mat_box(TR((s * .28, 0, .31)) @ DG(.07, .07, .62), BIELA) for s in (-1, 1)]; g.mat_box(TR((0, 0, .93)) @ DG(.78, .43, .62), T.DREVO('#b9793f')); [g.mat_box(TR((s * .195, -.222, .93)) @ DG(.372, .02, .575), T.DREVO('#c78a4e')) for s in (-1, 1)]; [g.cyl(TR((s * .04, -.24, .95)) @ RX(pi / 2), .012, .015, .025, 12, NER) for s in (-1, 1)]; g.mat_box(TR((0, 0, 1.26)) @ DG(.86, .51, .036), T.DREVO('#8f5a30'))
    def stlpik_sv(g): T.prstence(g, E4, [(.001, 0), (.085, 0), (.085, .01), (.052, .014), (.052, .42)], ANTR, 22); T.prstence(g, E4, [(.05, .42), (.05, .48)], SKL, 22); T.prstence(g, E4, [(.066, .48), (.068, .49), (.06, .505), (.001, .51)], ANTR, 22)
    def rost(g): [g.mat_box(TR((x, y, .05)) @ DG(sx, sy, .055), BET) for x, y, sx, sy in ((0, -.47, 1.5, .16), (0, .47, 1.5, .16), (-.675, 0, .15, .78), (.675, 0, .15, .78))]; g.mat_box(TR((0, 0, .03)) @ DG(1.2, .8, .02), CIER); [g.mat_box(TR((-.585 + i * .039, 0, .066)) @ DG(.007, .78, .024), NER) for i in range(31)]; [g.mat_box(TR((0, y, .062)) @ DG(1.18, .008, .02), NER) for y in (-.26, 0, .26)]
    def vylevka(g):                              # vyprázdňovacie miesto chemického WC
        T.loft(g, [rr(.62, .52, .04, 0, 3), rr(.62, .52, .04, .06, 3)], ANTR); T.loft(g, [rr(.7, .6, .05, .06, 4), rr(.7, .6, .05, .9, 4)], BIELA); T.loft(g, [rr(.74, .64, .06, .895, 4), rr(.74, .64, .06, .94, 4), rr(.66, .56, .06, .955, 4)], K.LAK('#9aa0a3', .35)); g.mat_box(TR((0, -.302, .62)) @ DG(.32, .012, .24), K.LAK('#1766b8', .35)); pis(g, 'WC', .09, TR((0, -.309, .65)), PISMO); pis(g, 'CHEMICKÉ', .028, TR((0, -.309, .55)), PISMO); rur(g, [(-.2, -.33, .9), (.2, -.33, .9)], .011, NER, 10); g.cyl(TR((.24, -.305, .8)) @ RX(pi / 2), .03, .03, .02, 18, K.LAK('#3f8a50', .35))
    def serv_stojan(g): g.mat_box(TR((0, 0, .045)) @ DG(.5, .5, .09), T.BETON('#bcb9af')); mo = K.LAK('#3a7cc4', .35); T.prstence(g, E4, [(.08, .09), (.08, .1), (.047, .105), (.045, 1.08), (.03, 1.11), (.001, 1.115)], mo, 22); rur(g, T.oblucik([(.03, 0, 1.0), (.17, 0, 1.0), (.175, 0, .9)], .04, 6), .015, NER, 10); g.cyl(TR((.1, 0, 1.03)), .01, .01, .05, 10, NER); g.mat_box(TR((.1, 0, 1.06)) @ DG(.016, .08, .01), K.LAK('#d8483a', .4)); T.prstenec(g, TR((-.02, -.09, .72)) @ RX(pi / 2), .13, .012, K.LAK('#3f8a50', .4), 26, 7); T.prstenec(g, TR((-.02, -.112, .71)) @ RX(pi / 2), .125, .012, K.LAK('#3f8a50', .4), 26, 7)
    def gril(g):                                 # vonkajší grilovací pult
        n = 5; g.mat_box(TR((0, 0, .04)) @ DG(5.1, .7, .08), CIER); g.mat_box(TR((0, 0, .49)) @ DG(5.2, .78, .82), K.LAK('#4d5357', .42)); [g.mat_box(TR((-2.08 + i * 1.04, -.4, .48)) @ DG(1.0, .025, .74), K.LAK('#5b6267', .38)) for i in range(n)]; [rur(g, T.oblucik([(-2.08 + i * 1.04 - .16, -.41, .76), (-2.08 + i * 1.04 - .16, -.45, .76), (-2.08 + i * 1.04 + .16, -.45, .76), (-2.08 + i * 1.04 + .16, -.41, .76)], .02, 4), .007, NER, 8) for i in range(n)]; g.mat_box(TR((0, 0, .93)) @ DG(5.4, .95, .055), T.KUSY('#a9adad', .0, .05, .35, .5, 7, .1))
        F = TR((1.4, 0, .96)); T.loft(g, [rr(1.38, .68, .04, .96, 3, 1.4), rr(1.38, .68, .04, 1.1, 3, 1.4)], K.LAK('#2a2d30', .38)); T.loft(g, [[(1.4 + x, .33 * math.cos(a), 1.1 + .24 * math.sin(a)) for a in np.linspace(0, pi, 13)] for x in (-.68, .68)], K.LAK('#33373b', .32)); rur(g, T.oblucik([(1.0, -.33, 1.18), (1.0, -.4, 1.2), (1.8, -.4, 1.2), (1.8, -.33, 1.18)], .03, 4), .012, NER, 9); T.prstence(g, TR((1.9, 0, 0)), [(.09, 1.26), (.09, 2.38), (.1, 2.385), (.1, 2.4)], T.POZINK(), 24); T.prstence(g, TR((1.9, 0, 0)), [(.16, 2.46), (.165, 2.47), (.02, 2.56), (.001, 2.56)], T.POZINK(), 24); [rur(g, [(1.9 + .09 * math.cos(a), .09 * math.sin(a), 2.38), (1.9 + .12 * math.cos(a), .12 * math.sin(a), 2.48)], .005, T.POZINK(), 6) for a in (0, 2.09, 4.19)]
    def vlajka(g):                               # stožiar so zvislou zástavou
        ST = K.LAK('#d9dcda', .3); g.cyl(TR((0, 0, .06)), .22, .2, .12, 28, BET); T.prstence(g, E4, [(.1, .12), (.1, .135), (.06, .15), (.046, 7.45), (.02, 7.47)], ST, 20); g.ball(TR((0, 0, 7.52)), .06, K.KOV('#d2ab55', .25), 3); rur(g, [(0, 0, 7.36), (.98, 0, 7.36)], .012, ST, 9)
        nx, nz = 14, 30; vl = lambda x, z: .05 * math.sin(x * 6.2 + z * 1.4) * (.3 + x) + .03 * math.sin(z * 2.6 + x * 2)
        for z0, z1, c in ((5.77, 7.35, '#3f7a54'), (5.42, 5.77, '#dcb154')): V = [(.05 + .9 * i / nx, vl(i / nx, z0 + (z1 - z0) * j / nz), z0 + (z1 - z0) * j / nz) for j in range(nz + 1) for i in range(nx + 1)]; g.siet(np.array(V), [[j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i] for j in range(nz) for i in range(nx)], K.latka('zastava ' + c, c, .3, .75))
        rur(g, [(.062, 0, 7.3), (.062, 0, 1.4)], .003, BIELA, 5)
    def vybeh(g): g.mat_box(TR((0, 0, .08)) @ DG(10.8, 4.7, .16), T.BETON('#c4c1b7')); g.quad([(x, y, .182) for x, y in ((-5.3, -2.25), (5.3, -2.25), (5.3, 2.25), (-5.3, 2.25))], K.pbr('trava vybeh', 'trava', 2.2, color='#6f9a3f', keep=.3, vary=.18, spec=.12)); [g.mat_box(TR((0, s * 2.3, .172)) @ DG(10.8, .1, .03), T.BETON('#d5d2c9')) for s in (-1, 1)]; [g.mat_box(TR((s * 5.35, 0, .172)) @ DG(.1, 4.5, .03), T.BETON('#d5d2c9')) for s in (-1, 1)]
    def stlp_lana(g): T.prstence(g, E4, [(.1, 0), (.1, .015), (.03, .025), (.027, .68), (.032, .69), (.032, .72), (.02, .74), (.034, .765), (.02, .79), (.001, .8)], CIER, 18)
    def lano(l): return lambda g: rur(g, [(x, 0, .685 - .13 * (1 - (2 * x / l) ** 2)) for x in np.linspace(-l / 2, l / 2, 13)], .016, T.KUSY('#cdb88c', .0, .12, .9, .15, 60, .6), 9)
    def stojan_panel(g): g.mat_box(TR((0, 0, .02)) @ DG(.34, .34, .04), BET); T.loft(g, [rr(.16, .16, .02, .04, 3), rr(.16, .16, .02, 1.04, 3), rr(.13, .13, .02, 1.06, 3)], K.LAK('#c6cbcc', .35)); rur(g, T.oblucik([(0, -.08, .9), (0, -.17, .9), (0, -.175, .83)], .03, 5), .014, NER, 10); g.cyl(TR((0, -.12, .925)), .008, .008, .035, 8, NER); g.mat_box(TR((.16, 0, 1.0)) @ DG(.18, .03, .03), NER); g.mat_box(TR((.45, 0, 1.0)) @ DG(.42, .02, .42), K.LAK('#f4f3ee', .35)); g.mat_box(TR((.45, 0, 1.0)) @ DG(.44, .012, .44), ANTR); g.mat_box(TR((.45, -.012, 1.14)) @ DG(.36, .004, .07), K.LAK('#1766b8', .35)); pis(g, 'PITNÁ VODA', .03, TR((.45, -.016, 1.14)), PISMO)
    def sprchy_v(t):                             # vonkajšie sprchy a umývadlá zo svetlých tvaroviek (B/39, B/46)
        def f(g):
            tv = T.TEHLA('#ded7c6', '#cfc7b4', '#b5ad9c', .4, .2, .008); hn = T.DREVO('#5d4030'); n1, n2 = 13, 5; [g.mat_box(TR((-3.2 + (i + .5) * 6.4 / n1, -1.3 + (j + .5) * 2.6 / n2, .03)) @ DG(6.4 / n1 - .008, 2.6 / n2 - .008, .06), T.KUSY('#cbc7bc', .06, .05, .75, .3, 5)) for i in range(n1) for j in range(n2)]
            for p in t['parts']:
                x, y, z = p.get('x', 0), -p.get('z', 0), p.get('y', 0); c = p.get('c')
                if c == '#d8d0bc': g.mat_box(TR((x, y, z)) @ DG(p['w'], p['d'], p['h']), tv); g.mat_box(TR((x, y, 2.215)) @ DG(p['w'] + .05, p['d'] + .05, .035), T.BETON('#c4c0b5'))
                elif c == '#e4e1d8': g.mat_box(TR((x, y, z)) @ DG(p['w'], p['d'], .06), T.KUSY('#e6e3da', .0, .05, .3, .5, 3, 0))
                elif c == '#5a3a28': g.mat_box(TR((x, y, z)) @ DG(p['w'], p['d'], p['h']), hn)
                elif c == '#f4f4f1': K_ = TR((x, y, .9)); T.prstence(g, K_, [(.001, 0), (.15, 0), (.17, .02), (.22, .13), (.222, .142), (.205, .142), (.15, .035), (.001, .025)], K.LAK('#fbfaf6', .12), 32); rur(g, [K_ @ Vector(q) for q in T.oblucik([(0, .24, 0), (0, .24, .3), (0, .08, .3), (0, .075, .24)], .06, 6)], .012, NER, 10); g.cyl(K_ @ TR((.05, .24, .08)), .012, .012, .1, 10, NER)
                elif c == '#cfd8dc': F = TR((x, y - .012, z)) @ RX(pi / 2); g.cyl(F, .355, .355, .02, 48, hn); g.cyl(F @ TR((0, 0, .008)), .325, .325, .02, 48, K.KOV('#dfe6e8', .04))
                elif c == '#9aa3a6': g.mat_box(TR((x, y, z)) @ DG(p['w'] - .02, .035, p['h'] - .1), K.DOSKY('#a77a50', 'zvislo', .11, .005, .1, .1, 0, .5)); g.mat_box(TR((x + .36, y - .03, 1.05)) @ DG(.02, .03, .16), NER); [g.mat_box(TR((x - .44, y - .02, h)) @ DG(.06, .02, .1), NER) for h in (.4, 1.7)]
            for x in (.95, 2.25): W_ = TR((x, .75, 0)); rur(g, [W_ @ Vector(q) for q in T.oblucik([(0, 0, 1.0), (0, 0, 2.05), (0, -.22, 2.05)], .08, 6)], .012, NER, 10); g.cyl(W_ @ TR((0, -.22, 2.03)), .09, .03, .04, 24, NER); g.cyl(W_ @ TR((0, -.02, 1.05)) @ RX(pi / 2), .035, .035, .05, 18, NER)
            for y in (-1.45, 1.45): g.mat_box(TR((0, y, 2.66)) @ DG(7, .14, .18), hn)
            for x in (-2.8, 0, 2.8): g.mat_box(TR((x, 0, 2.62)) @ DG(.12, 3.4, .16), hn); g.mat_box(TR((x, 1.1, 2.42)) @ DG(.1, .1, .4), NER); g.mat_box(TR((x, -.9, 2.42)) @ DG(.1, .1, .4), NER)
            T.falcovana(g, [(-3.5, -1.65), (3.5, -1.65), (3.5, 1.65), (-3.5, 1.65)], (0, .02, 2.86), '#6a645c', .07, .5, K.LAK('#4a4440', .4), K.DOSKY('#a57b52', 'x', .12, .005, .1, .1), 5)
            for x, y in ((0, -1.35), (3.3, -1.2)): T.kvetinac(g, TR((x, y, 0)), .19, .25, .4, T.KUSY('#7f9f80', .0, .05, .55, .35, 6)); T.trs(g, TR((x, y, .36)), .34, .85, 150, T.LIST('#8fa455'), int(x * 9) + 40, True)
            stojan('#5f7f70', (('SPRCHY', .06, .82), ('WC · RIAD', .035, .7)))(None, g, TR((-.8, -1.35, 0)))
        return f
    # ---------------------------------------------------------------- tabule a stojany
    def stojan(farba, riadky, v=1.05, w=.6):     # dvojstranný stojan v drevenom ráme; riadky = (text, výška písma, z)
        def f(g, h=None, B=E4):
            g = h or g; m = T.DREVO('#a5774b')
            for s in (0, pi):
                F = B @ RZ(s) @ TR((0, -.2, 0)) @ RX(-.17); g.mat_box(F @ TR((0, 0, .1 + v / 2)) @ DG(w - .05, .014, v - .12), K.plain('stojan ' + farba, farba, .6)); [g.mat_box(F @ TR((q * (w / 2 - .02), 0, .02 + v / 2)) @ DG(.045, .032, v + .04), m) for q in (-1, 1)]; [g.mat_box(F @ TR((0, 0, z)) @ DG(w - .08, .03, .045), m) for z in (.16, v)]
                for t, b, z in riadky: pis(g, t, b, F @ TR((0, -.0085, z)), PISMO)
        return f
    def stojan10(w, h):                          # spomaľovací stojan 10 km/h (A/10)
        def f(g):
            GRN, ZLN = K.LAK('#2f5546', .4), K.LAK('#d3dc42', .4)
            for s in (0, pi):
                F = RZ(s) @ TR((0, -.17, .5)) @ RX(-.17); g.mat_box(F @ DG(.6, .022, 1.0), GRN); g.mat_box(F @ TR((0, -.003, -.4)) @ DG(.602, .022, .2), ZLN); Q = RX(pi / 2)
                for r, y, m in ((.232, -.0125, K.LAK('#c23540', .35)), (.19, -.0145, K.LAK('#f7f6f1', .35))): g.cyl(F @ TR((0, y, .02)) @ Q, r, r, .006, 48, m)
                pis(g, '10', .15, F @ TR((0, -.0185, .045)), TPIS); pis(g, 'km/h', .045, F @ TR((0, -.0185, -.085)), TPIS); pis(g, 'CAMPING', .052, F @ TR((0, -.012, .42)), PISMO); pis(g, 'PULLMANN', .052, F @ TR((0, -.012, .32)), PISMO); pis(g, 'POZOR DETI!', .046, F @ TR((0, -.0155, -.4)), TPIS)
        return f
    def logo(g, F, r): g.cyl(F @ RX(pi / 2), r, r, .018, 64, K.plain('logo sklo', '#f3f5f2', .12, 0, .6, .3)); T.prstenec(g, F @ RX(pi / 2), r, .012, NER, 64, 8); [g.cyl(F @ TR((math.cos(a) * r * .86, -.012, math.sin(a) * r * .86)) @ RX(pi / 2), .014, .014, .012, 14, NER) for a in (.8, 2.34, 3.94, 5.48)]; pis(g, 'Pullmann', r * .27, F @ TR((0, -.0105, r * .06)), TPIS, 'georgiab.ttf'); pis(g, 'CAMPING · PIEŠŤANY', r * .085, F @ TR((0, -.0105, -r * .3)), TPIS); pis(g, '★ ★ ★ ★', r * .08, F @ TR((0, -.0105, r * .5)), K.plain('pismo zlate', '#c39a3f', .35, .6), 'seguisym.ttf')
    def stena_t(s):                              # murovaná stena s logom (rovná alebo s oblúkom)
        w, h = s['w'], s['h']; te = T.TEHLA('#dccdb2', '#c2a98b', '#e6e0d2', .25, .075, .008)
        def f(g):
            if s.get('round', True):
                r = w / 2; g.mat_box(TR((0, 0, .06)) @ DG(w + .12, .52, .12), BET); L = [(-r, .0), (r, .0)] + [(r * math.cos(a), h - r + r * math.sin(a)) for a in np.linspace(0, pi, 33)]; n = len(L)
                for y, sm in ((-.2, 1), (.2, -1)): g.quad([(x, y, z) for x, z in L][::sm], te)
                obl = T.KUSY('#b98d6c', .1, .05, .8, .3, 9); [g.mat_box(TR(((r - .05) * math.cos(a), 0, h - r + (r - .05) * math.sin(a))) @ RY(-a) @ DG(.13, .44, .066), obl) for a in np.linspace(.02, pi - .02, 37)]; [g.quad([(x, -.2, 0), (x, .2, 0), (x, .2, h - r), (x, -.2, h - r)][::int(x / r)], te) for x in (-r, r)]
            else: g.mat_box(TR((0, 0, .06)) @ DG(w + .12, .56, .12), BET); g.mat_box(TR((0, 0, h / 2)) @ DG(w, .4, h), te); g.mat_box(TR((0, .215, h / 2)) @ DG(w, .03, h), T.OMIETKA('#efece4')); n = 6; [g.mat_box(TR((-w / 2 - .04 + (i + .5) * (w + .08) / n, .01, h + .032)) @ DG((w + .08) / n - .006, .52, .064), BET) for i in range(n)]
            for ro in ((0, pi) if s.get('round', True) else (0,)): logo(g, RZ(ro) @ TR((0, -.225, h * .58)), min(.62, w * .34))
        return f
    def panvica(s):                              # okrúhla tabuľa reštaurácie
        def f(g):
            h, y0 = s['h'], s['y']; r = h / 2
            for ro in (0, pi):
                F = RZ(ro) @ TR((0, -.05, y0 + r)); g.cyl(F @ RX(pi / 2), r - .02, r - .02, .04, 64, K.LAK('#23272a', .4)); T.prstenec(g, F @ RX(pi / 2), r - .015, .022, T.DREVO('#a5774b'), 64, 8); pis(g, 'NA PANVICI', .15, F @ TR((0, -.0215, -.16)), PISMO); pis(g, 'pivo & grill', .075, F @ TR((0, -.0215, -.36)), PISMO, 'georgia.ttf')
                T.prstenec(g, F @ TR((-.08, -.026, .22)) @ RX(pi / 2) @ DG(1, 1, .4), .19, .02, PISMO, 40, 6); g.mat_box(F @ TR((.27, -.026, .22)) @ DG(.36, .008, .045), PISMO); [rur(g, [F @ Vector((-.08 + q + .018 * math.sin(k * 1.3), -.026, .15 + k * .02)) for k in range(8)], .008, PISMO, 6) for q in (-.075, 0, .075)]
        return f
    def mapa_t(g, F, w, h):                      # plán kempu z dát: cesty, voda, parcely, budovy
        pp = [P(p['c']) for p in D['parcels']]; x0, x1, y0, y1 = min(p[0] for p in pp) - 6, max(p[0] for p in pp) + 6, min(p[1] for p in pp) - 6, max(p[1] for p in pp) + 6; k = min(w / (x1 - x0), h / (y1 - y0)); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; b = lambda p, y: F @ Vector(((min(x1, max(x0, p[0])) - cx) * k, y, (min(y1, max(y0, p[1])) - cy) * k)); mt = lambda c: K.plain('plan ' + c, c, .5)
        g.mat_box(F @ DG((x1 - x0) * k + .02, .004, (y1 - y0) * k + .02), mt('#a9c67c'))
        def pas(pts, sir, c, y):
            for a, d in zip(pts, pts[1:]):
                a, d = Vector(a), Vector(d); u = (d - a)
                if u.length < .1: continue
                n = Vector((-u.y, u.x)).normalized() * sir / 2; g.quad([b(q, y) for q in (a - n, d - n, d + n, a + n)], mt(c))
        for r in D.get('roads', []): pas([P(p) for p in r['pts']], max(1.2, r['w'] / S), '#efe9dc', -.0028)
        for r in D.get('water', []): pas([P(p) for p in r['pts']], 4.0, '#6fb3cf', -.0032)
        for q in D['parcels']: c = P(q['c']); a = -rad(q['ang']); u, v = q['w'] / S / 2 * .9, q['h'] / S / 2 * .9; g.quad([b((c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a)), -.0036) for x, y in ((-u, -v), (u, -v), (u, v), (-u, v))], mt('#f4f8ea'))
        for q in D['buildings']:
            if q.get('poly'): continue
            c, u, v, a = footprint(q); g.quad([b((c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a)), -.004) for x, y in ((-u / 2, -v / 2), (u / 2, -v / 2), (u / 2, v / 2), (-u / 2, v / 2))], mt('#c2694a'))
        for q in D.get('pools', []): c = P(q['c']) if q.get('c') else [sum(P(p)[i] for p in q['pts']) / len(q['pts']) for i in (0, 1)]; g.cyl(F @ TR(((c[0] - cx) * k, -.0045, (c[1] - cy) * k)) @ RX(pi / 2), 3.5 * k, 3.5 * k, .001, 20, mt('#49a8d6'))
    def tabula_t(s):                             # smerovky a uvítacie tabule v kovovom ráme
        def f(g):
            w, h, y0 = s['w'], s['h'], s.get('y', 1.6); m = K.LAK({'#24402f': '#2f5a42', '#1b1b1b': '#2a2e31', '#0a5bab': '#1766b8', '#1f3a2c': '#2f5a42'}.get(s.get('bg'), s.get('bg', '#2f5a42')), .4); F0 = TR((0, 0, y0 + h / 2)); G = T.GBK(); tabula(G, w, h, m, K.LAK('#c9cdcc', .35), .034); g.pripoj(G, F0)
            if s['kind'] == 'board': [T.prstence(g, TR((q * (w / 2 - .06), .045, 0)), [(.075, 0), (.075, .012), (.03, .018), (.028, y0 + h - .02), (.022, y0 + h), (.001, y0 + h + .006)], ANTR, 18) for q in (-1, 1)]
            elif y0 < 1.2: [g.mat_box(TR((q * (w / 2 - .22), .04, (y0 + h * .8) / 2)) @ DG(.05, .04, y0 + h * .8), ANTR) for q in (-1, 1)]
            mp = 'mapa' in s.get('sub', '')
            for ro in (0, pi):
                F = RZ(ro) @ TR((0, -.0185, y0 + h / 2)); t = s['title']; v = min(h * .3, w / max(3, len(t)) * 1.12)
                if mp and ro == 0: mapa_t(g, F @ TR((w / 2 - .62, 0, 0)), 1.1, h - .1); F = F @ TR((-w * .22, 0, 0)); v = .095; pis(g, 'MAPA KEMPU', .05, F @ TR((0, 0, .0)), PISMO); pis(g, '10 km/h  ·  pozor deti!', .036, F @ TR((0, 0, -.13)), PISMO); pis(g, t, v, F @ TR((0, 0, .19)), PISMO); continue
                pis(g, t, v, F @ TR((0, 0, h * .13 if s.get('sub') else 0)), PISMO)
                if s.get('sub'): pis(g, s['sub'], min(h * .11, w / len(s['sub']) * 1.25), F @ TR((0, 0, -h * .22)), PISMO, 'segoeui.ttf')
        return f
    def plachta(s):                              # veľký obraz lesa v rannej hmle na zadnej stene spŕch (B/43, B/47)
        w, h = s['w'], s['h']; W_, H_ = 1480, 380; rg = np.random.default_rng(81); yy = np.linspace(1, 0, H_)[:, None]; lin3 = lambda c: np.array(K.lin(c)); A = lin3('#f4d9a0') * (1 - yy[..., None] ** .8) + lin3('#dfeaf0') * yy[..., None] ** .8; A = np.repeat(A, W_, 1); X = np.arange(W_)
        for k in range(6):                       # od vzdialených hrebeňov po blízke smreky
            t = k / 5; zem = .62 - .5 * t + .05 * np.sin(X / (170 - 14 * k) + k * 1.9) + .025 * np.sin(X / 47 + k); top = zem.copy(); n = int(150 - 95 * t)
            for _ in range(n): c, vy, si = rg.uniform(0, W_), rg.uniform(.10, .17) * (1 + 2.6 * t), 0; si = vy * H_ * rg.uniform(.17, .23); d = np.abs(X - c) / si; q = np.clip(1 - d, 0, 1); top = np.maximum(top, np.where(d < 1, zem - .02 + vy * (q - .10 * ((q * 9) % 1)), 0))
            farba = lin3('#c9d3c6') * (1 - t) + lin3('#2f5236') * t; mask = (yy < top[None, :]); hm = np.clip((yy - (zem[None, :] - .22)) / .3, 0, 1) * .75 + .25; A = np.where(mask[..., None], farba * hm[..., None] + (lin3('#eadfc3') * (1 - hm[..., None])) * (1 - .35 * t), A)
        im = bpy.data.images.new('plachta les', W_, H_); im.colorspace_settings.name = 'sRGB'; sR = np.where(A <= .0031308, A * 12.92, 1.055 * np.clip(A, 1e-6, 1) ** (1 / 2.4) - .055); im.pixels.foreach_set(np.dstack([sR[::-1], np.ones((H_, W_))]).astype(np.float32).ravel()); im.update(); im.pack()
        m, nt, b = K.novy('plachta les'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, 0); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); cb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(tc.outputs['Object'], sp.inputs[0]); nt.links.new(K.rozsah(nt, sp.outputs[0], -w / 2, w / 2, 0, 1), cb.inputs[0]); nt.links.new(K.rozsah(nt, sp.outputs[2], s['y'], s['y'] + h, 0, 1), cb.inputs[1]); it = nt.nodes.new('ShaderNodeTexImage'); it.image = im; it.extension = 'EXTEND'; nt.links.new(cb.outputs[0], it.inputs['Vector']); nt.links.new(it.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .55
        def f(g): g.mat_box(TR((0, 0, s['y'] + h / 2)) @ DG(w - .06, .035, h - .06), m); [g.mat_box(TR((0, 0, z)) @ DG(w, .055, .045), K.LAK('#d9dcda', .35)) for z in (s['y'] + .02, s['y'] + h - .02)]; [g.mat_box(TR((q * (w / 2 - .02), 0, s['y'] + h / 2)) @ DG(.045, .055, h), K.LAK('#d9dcda', .35)) for q in (-1, 1)]
        return f
    # ---------------------------------------------------------------- športoviská (B/14, B/15)
    def pingpong(g):
        MO, ST, BI = K.LAK('#3a73c4', .35), K.LAK('#2f66b4', .35), K.plain('ciara stola', '#f7f7f3', .4); g.mat_box(TR((0, 0, .745)) @ DG(2.74, 1.525, .03), ST); g.mat_box(TR((0, 0, .715)) @ DG(2.6, 1.4, .03), K.LAK('#24282c', .4))
        for x, y, sx, sy in ((-1.36, 0, .02, 1.525), (1.36, 0, .02, 1.525), (0, -.752, 2.74, .02), (0, .752, 2.74, .02), (0, 0, 2.74, .004)): g.mat_box(TR((x, y, .7612)) @ DG(sx, sy, .0016), BI)
        for q in (-1, 1): [rur(g, T.oblucik([(q * 1.0, s * .6, .03), (q * .6, s * .56, .38), (q * .72, s * .5, .71)], .16, 7), .028, MO, 12) for s in (-1, 1)]; rur(g, [(q * .62, -.56, .39), (q * .62, .56, .39)], .022, MO, 10); rur(g, [(q * 1.0, -.7, .03), (q * 1.0, .7, .03)], .028, MO, 12)
        rur(g, [(-.62, 0, .39), (.62, 0, .39)], .022, MO, 10); T.siet_nit(g, (0, -.88, .765), (0, .88, .765), (0, .88, .91), (0, -.88, .91), .025, .0014, K.plain('siet stola', '#5c6e80', .5)); g.mat_box(TR((0, 0, .912)) @ DG(.008, 1.78, .018), BI); [g.mat_box(TR((0, s * .885, .8)) @ DG(.02, .02, .24), ANTR) for s in (-1, 1)]
    def workout(g):                              # limetková a čierna zostava na cvičenie
        LI, HR = K.LAK('#bdd63a', .35), K.LAK('#2a2e31', .38); SP = lambda x, y, z: T.prstence(g, TR((x, y, z)), [(.056, -.05), (.066, -.045), (.066, .045), (.056, .05)], HR, 16)
        for q in (-.75, .75): rur(g, T.oblucik([(q, -3.1, 0), (q, -3.1, 3.2), (q, -2.7, 3.9), (q, -1.7, 4.05)], .7, 8), .055, LI, 16); T.prstence(g, TR((q, -3.1, 0)), [(.11, 0), (.11, .012), (.056, .02)], HR, 20)
        rur(g, [(-1.0, -1.7, 4.05), (1.0, -1.7, 4.05)], .05, HR, 16); rur(g, [(0, -1.7, 4.0), (.03, -1.72, 2.2), (0, -1.7, .5)], .019, T.KUSY('#c9b58a', 0, .1, .9, .2, 50, .6), 10); g.ball(TR((0, -1.7, .5)), .045, HR, 2)
        for x, y, h, m in ((-2.1, .4, 1.35, LI), (-2.1, 2.2, 1.35, LI), (-.6, .6, 2.5, LI), (.6, .6, 2.5, HR), (-.6, 3.6, 2.5, HR), (.6, 3.6, 2.5, LI), (2.1, 1.0, 2.4, HR), (2.1, 2.6, 2.4, HR)): T.prstence(g, TR((x, y, 0)), [(.11, 0), (.11, .012), (.052, .02), (.05, .03), (.05, h), (.044, h + .02), (.001, h + .03)], m, 20); h > 2 and SP(x, y, h - .06)
        rur(g, [(-2.1, .4, 1.3), (-2.1, 2.2, 1.3)], .021, LI, 12); [rur(g, [(x, .6, 2.45), (x, 3.6, 2.45)], .03, LI, 12) for x in (-.6, .6)]; [rur(g, [(-.6, .75 + k * .34, 2.45), (.6, .75 + k * .34, 2.45)], .016, HR, 9) for k in range(9)]; [rur(g, [(2.1, 1.0, .3 + k * .33), (2.1, 2.6, .3 + k * .33)], .017, HR, 9) for k in range(7)]
    def trampolina(g):                           # trampolína s ochrannou sieťou (B/02, B/42)
        R = 1.75; n = 48; kr = lambda r, z: [(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, 2 * pi, n, endpoint=False)]; OC, TY = K.LAK('#5b646a', .35), K.LAK('#3aa39a', .4); g.cyl(TR((0, 0, .79)), R - .3, R - .3, .008, 48, K.plain('skakacia plocha', '#23272a', .75)); T.prstenec(g, TR((0, 0, .78)), R, .028, OC, 48, 9)
        T.loft(g, [kr(r, z) for r, z in ((R + .035, .775), (R + .045, .8), (R + .02, .83), (R - .15, .842), (R - .3, .83), (R - .33, .805))], TY, E4, False)
        for i in range(n): a, b = i * 2 * pi / n, (i + 1) * 2 * pi / n; r = R * .86; T.siet_nit(g, (r * math.cos(a), r * math.sin(a), .84), (r * math.cos(b), r * math.sin(b), .84), (r * math.cos(b), r * math.sin(b), 2.52), (r * math.cos(a), r * math.sin(a), 2.52), .066, .0011, K.plain('siet trampoliny', '#2b3134', .7))
        for z in (.85, 2.53): T.prstenec(g, TR((0, 0, z)), R * .86, .013, OC if z > 1 else TY, 48, 8)
        for k in range(8): a = k * pi / 4; c, s = math.cos(a), math.sin(a); rur(g, T.oblucik([(c * (R + .03), s * (R + .03), .03), (c * (R + .1), s * (R + .1), 1.3), (c * (R + .06), s * (R + .06), 2.3), (c * R * .86, s * R * .86, 2.56)], .4, 6), .019, OC, 10); rur(g, [(c * (R + .035), s * (R + .035), .9), (c * (R + .055), s * (R + .055), 1.9)], .034, K.plain('penova vypln', '#3aa39a', .7), 10)
        for k in range(4): a = k * pi / 2 + pi / 4 - pi / 8; b = a + pi / 4; rur(g, [(math.cos(a) * R, math.sin(a) * R, .04), (math.cos(b) * R, math.sin(b) * R, .04)], .022, OC, 10)
    def susiak(g):                               # sušiak na bielizeň: štyri ramená a šnúry
        AL = K.KOV('#c3cacd', .32); g.cyl(TR((0, 0, .02)), .06, .05, .04, 18, BET); rur(g, [(0, 0, 0), (0, 0, 1.92)], .024, AL, 14); E_ = [Vector((math.cos(a), math.sin(a), 0)) for a in (.3, .3 + pi / 2, .3 + pi, .3 + 1.5 * pi)]
        for e in E_: rur(g, [(0, 0, 1.55), e * 1.05 + Vector((0, 0, 1.88))], .011, AL, 8)
        for t in (.35, .55, .75, .95): q = [e * 1.05 * t + Vector((0, 0, 1.55 + .33 * t)) for e in E_]; g.rura(q + q[:1], .0022, K.plain('snura', '#e9ebe6', .6), 5)
    def misa(g):                                 # ohnisková misa na betónovej pätke, dnu pripravené polienka
        T.prstence(g, E4, [(.001, 0), (.33, 0), (.34, .02), (.24, .24), (.001, .24)], BET, 36); T.prstence(g, E4, [(.2, .235), (.34, .25), (.5, .33), (.585, .435), (.6, .45), (.59, .462), (.56, .44), (.45, .36), (.3, .3), (.001, .285)], K.KOV('#6d655d', .5), 48); q = random.Random(3)
        for i in range(24): a, r = q.uniform(0, 6.28), .36 * math.sqrt(q.random()); g.ball(TR((r * math.cos(a), r * math.sin(a), .3 + r * r * .35)) @ RZ(a) @ DG(1.2, 1, .7), q.uniform(.03, .055), KAM[i % 5], 2)
        for i in range(5): a = i * 2 * pi / 5; rur(g, [(math.cos(a) * .24, math.sin(a) * .24, .37), (math.cos(a) * .02, math.sin(a) * .02, .62)], [.032, .028], T.DREVO('#a37c56'), 9)
    def prevet(q0, q1, q2):                      # trám na troch stĺpoch nad ohniskom, pod ním svetelná reťaz
        def f(g):
            for q in (q0, q1, q2): g.mat_box(TR((q.x, q.y, 1.3)) @ DG(.14, .14, 2.56), TMA); g.mat_box(TR((q.x, q.y, .03)) @ DG(.2, .2, .06), ANTR)
            for a, b in ((q0, q1), (q1, q2)):
                u = (b - a).normalized(); v = Vector((0, 0, 2.66)); tram(g, a + v - u * .12, b + v + u * .12, .12, .16, TMA); [tram(g, (a if s > 0 else b) + Vector((0, 0, 2.1)), (a if s > 0 else b) + u * s * .48 + Vector((0, 0, 2.6)), .07, .08, TMA) for s in (1, -1)]; T.retaz(g, a + u * .1 + Vector((0, 0, 2.56)), b - u * .1 + Vector((0, 0, 2.56)), .16, .5)
        return f
    def zlab_priepust(g):                        # klenutý priepust: čelo s otvorom, rímsa, tmavý oblúk (B/45); voda tečie smerom −Y
        m = T.BETON('#c6c3b9'); r, zc = .95, -1.45; [g.mat_box(TR((s * (2.2 + r) / 2, 0, -1.05)) @ DG(2.2 - r, .4, 2.0), m) for s in (-1, 1)]; n = 20; an = np.linspace(0, pi, n + 1)
        for a, b in zip(an, an[1:]):
            p, q = (r * math.cos(a), zc + r * math.sin(a)), (r * math.cos(b), zc + r * math.sin(b)); [g.quad([(p[0], y, p[1]), (p[0], y, -.05), (q[0], y, -.05), (q[0], y, q[1])], m) for y in (-.2, .2)]; g.quad([(p[0], -.2, p[1]), (q[0], -.2, q[1]), (q[0], 2.6, q[1]), (p[0], 2.6, p[1])], K.plain('klenba priepustu', '#77756d', .9))
            rs = r + .11; g.quad([(p[0], -.215, p[1]), (q[0], -.215, q[1]), (rs * math.cos(b), -.215, zc + rs * math.sin(b)), (rs * math.cos(a), -.215, zc + rs * math.sin(a))], T.BETON('#dad7cd'))
        g.quad([(-1.0, 2.6, -2.4), (1.0, 2.6, -2.4), (1.0, 2.6, -.4), (-1.0, 2.6, -.4)], K.plain('priepust tma', '#0d1010', .95)); g.mat_box(TR((0, 0, -.02)) @ DG(4.7, .55, .16), T.BETON('#d5d2c8'))
    def pristresok_odpad(L, farby):              # prístrešok na odpad (B/50, B/52)
        def f(g):
            n = max(2, round(L / 1.0)); [g.mat_box(TR((-L / 2 + (i + .5) * L / n, s * .6, .03)) @ DG(L / n - .008, 1.192, .06), T.KUSY('#cbc8be', .05, .05, .8, .3, 4)) for i in range(n) for s in (-1, 1)]
            for i in range(4):
                x = -L / 2 + .1 + i * (L - .2) / 3
                for y in (-1.1, 1.1): g.mat_box(TR((x, y, 1.12)) @ DG(.12, .12, 2.2), SMR); g.mat_box(TR((x, y, .09)) @ DG(.15, .15, .07), ANTR); i < 3 and tram(g, (x, y, 1.72), (x + .42, y, 2.14), .07, .07, SMR); i > 0 and tram(g, (x, y, 1.72), (x - .42, y, 2.14), .07, .07, SMR)
                tram(g, (x, -1.38, 2.245), (x, 1.38, 2.41), .08, .12, SMR)
            for y in (-1.1, 1.1): tram(g, (-L / 2 - .1, y, 2.2 if y < 0 else 2.27), (L / 2 + .1, y, 2.2 if y < 0 else 2.27), .1, .16, SMR)
            [g.mat_box(TR((0, 1.02, .26 + i * .15)) @ DG(L - .12, .024, .12), T.DREVO('#b28a62')) for i in range(9)]
            T.falcovana(g, [(-L / 2 - .25, -1.45), (L / 2 + .25, -1.45), (L / 2 + .25, 1.45), (-L / 2 - .25, 1.45)], (0, .06, 2.42), '#54585b', .07, .5, ANTR, K.DOSKY('#b8936a', 'x', .12, .005, .1, .1), 6)
        return f
    # ---------------------------------------------------------------- mostíky, zábradlia a ploty
    def plosina(w, d, z0, z1):                   # pozinkovaný rošt lávky so slzičkovým plechom
        def f(g):
            n = max(2, round(w / 1.25)); [g.mat_box(TR((-w / 2 + (i + .5) * w / n, 0, z1 - .008)) @ DG(w / n - .006, d - .02, .016), SLZA()) for i in range(n)]; [g.mat_box(TR((0, s * (d / 2 - .04), (z0 + z1) / 2 - .07)) @ DG(w, .08, .2), K.LAK('#4a5359', .42)) for s in (-1, 1)]; [g.mat_box(TR((-w / 2 + i * w / (2 * n), 0, z0 - .03)) @ DG(.06, d - .1, .1), K.LAK('#4a5359', .42)) for i in range(2 * n + 1)]
            [g.mat_box(TR((s * (w / 2 - .12), 0, (z0 - .6) / 2 - .05)) @ DG(.36, d + .35, z0 + .55), BET) for s in (-1, 1)]
        return f
    def usek(L, h, druh, prvy, posl, zf):        # jeden rovný úsek plota pozdĺž +X, zf(x) = výška terénu
        def f(g):
            n = max(1, round(L / 2.4)); X = [L * k / n for k in range(0 if prvy else 1, n + 1)]
            if druh in ('dosky', 'dosky2'):      # zvislé dosky so zrezanou hranou na dvoch priečkach
                c = {'dosky': '#8a6244', 'dosky2': '#b08457'}[druh]; m = T.DREVO(c, .1); [(g.mat_box(TR((x, .055, (h + .02) / 2 - .02)) @ DG(.085, .085, h + .04), m), T.loft(g, [rr(.11, .11, .01, h + .035, 1, x, .055), rr(.11, .11, .01, h + .05, 1, x, .055), rr(.02, .02, .005, h + .08, 1, x, .055)], m)) for x in X]; nb = max(1, int(L / .115)); [g.mat_box(TR((L * .5, .014, z)) @ DG(L, .03, .08), m) for z in (.27, h - .27)]
                for i in range(nb): x = (i + .5) * L / nb; T.loft(g, [[(x + sx * .047, -.012 + sy * .011, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z in (.055, h - .035)] + [[(x + sx * .026, -.012 + sy * .011, h - .008) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], m)
            elif druh == 'lamely':               # zástena pergoly zo zvislých hranolov
                m = T.DREVO('#b17c4e', .1); [g.mat_box(TR((x, 0, h / 2)) @ DG(.09, .09, h), m) for x in X]; [g.mat_box(TR((L / 2, 0, z)) @ DG(L, .05, .09), m) for z in (.12, h - .045)]; nb = max(1, int(L / .1)); [g.mat_box(TR(((i + .5) * L / nb, -.032, h / 2 + .02)) @ DG(.045, .03, h - .2), m) for i in range(nb)]
            elif druh == 'vodorovne':            # súkromie pri recepcii: vodorovné hobľované dosky
                m = T.DREVO('#b8875a', .08); [g.mat_box(TR((x, .03, h / 2 + .01)) @ DG(.09, .09, h + .02), ANTR) for x in X]; nb = int((h - .06) / .125); [g.mat_box(TR((L / 2, -.028, .06 + (i + .5) * (h - .06) / nb)) @ DG(L, .024, (h - .06) / nb - .012), m) for i in range(nb)]
            elif druh == 'kov':                  # kovový plot zo zvislých prútov
                m = K.LAK('#363c41', .38); [(g.mat_box(TR((x, 0, h / 2 + .02)) @ DG(.06, .06, h + .04), m), g.mat_box(TR((x, 0, h + .05)) @ DG(.076, .076, .016), m), g.cyl(TR((x, 0, .01)), .1, .09, .05, 16, BET)) for x in X]; [g.mat_box(TR((L / 2, 0, z)) @ DG(L, .04, .04), m) for z in (.12, h - .1)]; nb = max(1, int(L / .11)); [g.mat_box(TR(((i + .5) * L / nb, 0, h / 2 + .03)) @ DG(.018, .018, h - .08), m) for i in range(nb)]
            elif druh in ('zab', 'zab2'):        # zábradlie lávky: guľaté držadlo a tyče, alebo ploché držadlo so strednou priečkou (B/50, B/55)
                m = K.LAK('#46505a', .38); n2 = max(2, round(L / 1.6))
                for i in range(n2 + 1): x = min(L - .02, max(.02, L * i / n2)); g.mat_box(TR((x, 0, (h + .0) / 2 + .03)) @ DG(.045, .045, h - .05), m)
                if druh == 'zab2': g.mat_box(TR((L / 2, 0, h + .012)) @ DG(L + .06, .085, .03), m); [g.mat_box(TR((L / 2, 0, z)) @ DG(L, .03, .04), m) for z in (.32, .62)]
                else: rur(g, T.oblucik([(.0, 0, h - .16), (.0, 0, h + .02), (L, 0, h + .02), (L, 0, h - .16)], .1, 6), .023, m, 14); g.mat_box(TR((L / 2, 0, .19)) @ DG(L, .035, .035), m); nb = max(1, int(L / .12)); [g.cyl(TR(((i + .5) * L / nb, 0, .19 + (h - .19) / 2)), .0075, .0075, h - .19, 8, m) for i in range(nb)]
            else:                                # zváraný panel na betónovej podhrabovej doske, guľaté stĺpiky (B/43, B/54)
                ZN, SP = K.LAK('#59646a', .4), K.LAK('#4b555c', .4); n = max(1, round(L / 2.5)); zs = [zf(L * i / n) for i in range(n + 1)]
                for i in range(n + 1): x = L * i / n; (i or prvy) and T.prstence(g, TR((x, 0, zs[i])), [(.024, -.4), (.024, h + .03), (.03, h + .032), (.028, h + .05), (.001, h + .058)], SP, 12)
                for i in range(n):
                    a, b, za, zb = L * i / n + .024, L * (i + 1) / n - .024, zs[i], zs[i + 1]; T.loft(g, [[(x, y, z + dz) for y, dz in ((-.025, -.3), (.025, -.3), (.025, .165), (-.025, .165))] for x, z in ((a, za), (b, zb))], BET); mr = lambda x, z: Vector((x, 0, z + za + (zb - za) * (x - a) / (b - a)))
                    [g.rura([mr(a, z), mr(b, z)], .0026, ZN, 4) for z in np.linspace(.2, h - .02, 6)]; k = max(1, round((b - a) / .06)); [g.rura([mr(a + (b - a) * j / k, .165), mr(a + (b - a) * j / k, h)], .0021, ZN, 3) for j in range(k + 1)]
        return f
    def trapez(L, h):                            # severný plot z trapézového plechu
        def f(g):
            m = T.PLECH('#5b646d', .42); p, d = .2, .032; X = []; n = int(L / p)
            for i in range(n): X += [(i * p + p * t, y) for t, y in ((0, 0), (.3, 0), (.4, -d), (.8, -d), (.9, 0))]
            X += [(L, 0)]; T.loft(g, [[(x, y, z) for x, y in X] for z in (.05, h)], m, E4, False, False); g.mat_box(TR((L / 2, -d / 2, h + .005)) @ DG(L, .06, .025), ANTR); [g.mat_box(TR((L * i / max(1, round(L / 2.6)), .035, h / 2)) @ DG(.06, .06, h), ANTR) for i in range(max(1, round(L / 2.6)) + 1)]; [g.mat_box(TR((L / 2, .02, z)) @ DG(L, .035, .05), ANTR) for z in (.4, h - .35)]
        return f
    # ================================================================ rozmiestnenie podľa dát
    SIG = lambda p: ('r', round(p['r'], 2), round(p['h'], 2)) if p.get('r') else ('b', round(p['ball'], 2)) if p.get('ball') else (round(p['w'], 2), round(p['h'], 2), round(p['d'], 2)); poc = {}
    def ine(t):                                  # neznámy predmet: diely z dát so zaoblenými hranami
        def f(g):
            for p in t['parts']:
                if p.get('ball'): continue
                M = TR((p.get('x', 0), -p.get('z', 0), p.get('y', 0))) @ Euler((p.get('rx', 0), -p.get('rz', 0), p.get('ry', 0)), 'XYZ').to_matrix().to_4x4(); c = p.get('c', '#888888'); m = T.DREVO(c) if is_wood(c) else K.LAK(c, .45)
                if p.get('r'): g.cyl(M, p['r'], p.get('r2', p['r']), p['h'], 24, m)
                else: g.mat_box(M @ DG(p['w'], p['d'], p['h']), m)
        return f
    for i, t in enumerate(D.get('things', [])):
        at = P(t['at']); B = TR((at[0], at[1], 0)) @ RZ(-rad(t.get('ang', 0))); p0 = t['parts'][0]; s = SIG(p0); c = p0.get('c'); j = lambda a: R_.uniform(-a, a); poc[s] = poc.get(s, 0) + 1
        if s in ((.45, .9, .45), (2.2, .3, 1.1), ('r', .03, 1.0)) or (s[0] == 'b' and s[1] < .1): continue              # komíny, vchody, rebríky bazéna a reťaze kreslí budovy.py
        elif s == (.5, .1, .34): daj('skrinka', skrinka, B, .005)
        elif s == (.3, .04, .3): daj('voda', vodny_stojan, B, .004)
        elif s == ('r', .13, .26): k = i % 3; daj('crepnik %d' % k, crepnik(T.KUSY('#7fa2ba', .04, .05, .6, .35, 9) if k == 2 else TER, 20 + k), B, .003); kod = blizka(*at); daj('cislo ' + kod, cislo(kod), B @ TR((0, 0, .83)), 0)
        elif s == (1.2, .05, .75):
            daj('stol %d' % (i % 3), lambda g: T.stol(g, E4, 1.25, .8, DUB, None if i % 3 == 0 else i), B)
            for x in (-.31, .31):
                for q in (1, -1): daj('stolicka', lambda g: T.stolicka(g, E4, T.DREVO('#8f6644'), CIER), B @ TR((x + j(.03), q * R_.uniform(.56, .66), 0)) @ RZ((0 if q > 0 else pi) + j(.12)))
        elif s == (1.2, .05, .7): daj('piknik', lambda g: T.piknik(g, E4, 1.7, T.DREVO('#8f6243')), TR((0, 0, .14)) @ B, .006)
        elif s == (1.25, .07, .62): k = i % 5; daj('lezadlo %d' % (k % 3), lezadlo((None, '#7fb7c4', None)[k % 3]), B, .006)
        elif s == ('r', .3, .08): daj('slnecnik', lambda g: T.slnecnik(g, g, E4, 1.7, 2.93, '#efe5cd'), B, 0)
        elif s == ('r', .24, .5): k = c == '#e3c229'; daj('dracena %d' % k, dracena(ZLT if k else SED, 3 + k), B @ RZ(j(3)), 0, 60)
        elif s in (('r', .24, .55), ('r', .26, .45)): k = c == '#e3c229'; daj('nadoba stromcek %d' % k, nadoba(ZLT if k else TER, .18, .26, .54, .55), B @ RZ(j(3)), 0)
        elif s == ('r', .2, .5): daj('nadoba zlta', nadoba(ZLT, .2, .29, .5), B, 0)
        elif s == ('r', .32, .7): continue       # ten istý črepník je nižšie medzi nádobami pri servise
        elif s == (1.15, .42, .5): daj('kamenna lavica', kam_lavica, TR((0, 0, (poc[s] % 3) * .003)) @ B @ RZ(pi * (i % 2)), .005, 50)      # susedné dosky sa prekrývajú, preto rozdiel 3 mm
        elif s == (1.8, .95, .9): daj('kamenny pult', kam_pult, B, .01, 50)
        elif s in ((2.4, .4, .7), (2.0, .4, .7), (1.4, .55, .9)): daj('zahon %s' % (s,), zahon(s[0], s[1], s[2]), B, .005)
        elif s == (.11, 2.7, .11): daj('veza', veza, B, .005)
        elif s == (2.7, .09, .09): daj('hojdacka', hojdacka, B, 0)
        elif s == (2.7, .08, .24): daj('hupacka', hupacka, B, .01)
        elif s == (.9, 1.3, .06): daj('herny panel', panel_h, B, .01)
        elif s == ('r', .09, .35): daj('pruzina', pruzina, B, .006)
        elif s == ('r', .32, .15): daj('pnik', pnik, B @ RZ(j(3)), 0)
        elif s[1:] == (.55, .25) or s[1:] == (.95, .25): daj('murik %.2f' % p0['w'], murik(p0['w'], s[1]), TR((0, 0, (s[0] * 100 % 4) * .0025)) @ B, .008)
        elif s == ('r', .2, .7): daj('kos', kos, vedla(B), 0)
        elif s == (.6, .9, .72): k = '#3f7a50' if len(t['parts']) > 1 and t['parts'][1].get('c') == '#2f7d3a' else {'#c9b02a': '#e0c234'}.get(t['parts'][1].get('c'), t['parts'][1].get('c', '#3f7a50')); daj('nadoba 240 ' + k, popolnica('#46524c', k), B @ RZ(pi), .003)
        elif s == (.08, .62, .08): daj('skrinka knihy', pult_knihy, B, .006)
        elif s == ('r', .06, .5): daj('stlpik svetlo', stlpik_sv, B, 0)
        elif s == (1.2, .04, .8): daj('rost', rost, B, .003)
        elif s == (.7, .85, .6): daj('vylevka', vylevka, B, .004)
        elif s == ('r', .04, 1.1): daj('servisny stojan', serv_stojan, B, .006)
        elif s == (5.2, .9, .8): daj('gril', gril, B, .005)
        elif s == (1.6, .05, .42): daj('lavicka dub', lambda g: T.lavicka(g, E4, 1.6, SMR), B, .005)
        elif s == ('r', .06, 7.5): daj('stoziar', vlajka, B, 0)
        elif s == (10.8, .16, 4.7): daj('vybeh', vybeh, B, .012)
        elif s == (.05, .75, .05): daj('stlpik lana', stlp_lana, B, 0)
        elif s == (1.5, .04, .04): daj('lano %.2f' % p0['w'], lano(p0['w']), B, 0)
        elif s == (.16, 1.05, .16): daj('pitna voda', stojan_panel, B, .004)
        elif s == (6.4, .06, 2.6): daj('vonkajsie sprchy', sprchy_v(t), B, .006)
        elif s[0] == 'b': continue               # väčšie gule sú kríky
        else: daj('ine %d' % i, ine(t), B, .008); print('[moje] drobnosti: bez predlohy', s)
    # lampy: biele kužeľové pri ceste, štíhle pri lávkach, s pätkou na lúke
    KUZ, TEN = ((1976, 1494), (2091, 1670), (2200, 1898), (2284, 2084), (2358, 2286)), ((2283.7, 1537.2), (2450.5, 1921.6), (2604.6, 2187.5)); bl = lambda l, Q: any(math.dist(l, q) < 8 for q in Q)
    for l in D.get('lamps', []): k = 'k' if bl(l, KUZ) else 't' if bl(l, TEN) else 'p'; daj('lampa ' + k, {'k': lampa_k, 't': lampa_t(False), 'p': lampa_t(True)}[k], TR(P3(l)) @ (DG(.95, .95, .9) if k == 'k' else E4), 0)
    # ohnisko
    daj('misa', misa, TR(P3((2126, 1268))), 0); q0 = P3((2076, 1308)); daj('tram ohnisko', prevet(*(P3(q) - q0 for q in ((2076, 1308), (2124, 1324), (2174, 1310)))), TR(q0), .008)
    # obrubníky popri asfalte (nie cez križovatky a spevnené plochy)
    HP = [[P(p) for p in a['pts']] for a in D.get('areas', []) if a.get('pts')]; CE = [([Vector(P(p)) for p in r['pts']], r['w'] / S / 2, r) for r in D.get('roads', [])]; OB = []
    def odc(p, pts): return min(((p - a - (b - a) * max(0, min(1, (p - a).dot(b - a) / max(1e-6, (b - a).length_squared)))).length for a, b in zip(pts, pts[1:])), default=99)
    for pts, hw, r in CE:
        if r['kind'] != 'asphalt' or 'ZEM' in globals(): continue      # súvislý obrubník robí zem.py
        for a, b in zip(pts, pts[1:]):
            d = b - a; n = max(1, round(d.length / 1.0)); u = d.normalized(); nr = Vector((-u.y, u.x))
            for k in range(n):
                for s in (-1, 1):
                    q = a + d * ((k + .5) / n) + nr * s * (hw + .05)
                    if any(in_poly(q, h) for h in HP) or any(odc(q, p2) < w2 for p2, w2, r2 in CE if r2 is not r): continue
                    OB.append((q.x, q.y, math.atan2(u.y, u.x), d.length / n))
    def obrubniky(g): [g.box((x, y), l - .008, .1, -.06, .12, a, T.KUSY('#d2cfc5', .035, .05, .8, .3, 5)) for x, y, a, l in OB]
    if OB: daj('obrubniky', obrubniky, E4, .014, 35, 2)
    # balvany pri potoku
    for k in range(22): q = P((R_.uniform(2184, 2248), R_.uniform(1384, 1392))); r = R_.uniform(.15, .28); daj('kamen %d' % (k % 5), kamen(60 + k % 5), TR((*q, r * .35)) @ RZ(R_.uniform(0, 6.28)) @ DG(r * R_.uniform(1, 1.45), r, r * R_.uniform(.85, 1.1)), 0, 180)
    # stojany a tabule
    daj('stojan sprchy', stojan('#5f7f70', (('VONKAJŠIE', .055, .8), ('SPRCHY', .055, .68))), TR(P3((2214, 1712))) @ RZ(rad(-32)), .004); daj('stojan menu', stojan('#2b2e30', (('menu', .085, .88), ('grilované dobroty', .032, .72), ('čapované pivo', .032, .62), ('domáce limonády', .032, .52), ('zmrzlina', .032, .42))), TR(P3((1688, 1540))) @ RZ(rad(60)), .004)
    for k, s in enumerate(D.get('signs', [])):
        B = TR(P3(s['c'])) @ RZ(-rad(s.get('ang', 0))); f = stena_t(s) if s['kind'] == 'wall' else panvica(s) if s['title'] == 'NA PANVICI' and s['h'] > 1.5 or s['title'] == 'NA PANVICI' and s['w'] == s['h'] else stojan10(s['w'], s['h']) if s['title'] == '10' else plachta(s) if s.get('style') == 'mural' else tabula_t(s); daj('tabula %d' % k, f, B, .0)
    def karavany(g): F = TR((0, -.085, 2.1)); G = T.GBK(); tabula(G, .5, .85, K.LAK('#5f7690', .4), K.LAK('#d5d9d8', .35), .02); g.pripoj(G, F); pis(g, 'PREJAZD', .062, F @ TR((0, -.0115, .27)), PISMO); pis(g, 'KARAVANOV', .046, F @ TR((0, -.0115, .16)), PISMO); g.mat_box(F @ TR((0, -.0115, -.1)) @ DG(.26, .004, .13), PISMO); [g.cyl(F @ TR((x, -.012, -.18)) @ RX(pi / 2), .03, .03, .004, 18, PISMO) for x in (-.06, .06)]; g.mat_box(F @ TR((.17, -.0115, -.155)) @ DG(.09, .004, .012), PISMO); [T.prstenec(g, TR((0, 0, z)), .075, .012, ANTR, 20, 6) for z in (1.85, 2.35)]
    daj('tabula karavany', karavany, TR(P3((1976, 1494))) @ RZ(rad(35)), 0)
    def kanal(g): [g.mat_box(TR((s * .22, .03, .5)) @ DG(.045, .045, 1.0), SMR) for s in (-1, 1)]; G = T.GBK(); tabula(G, .6, .2, T.DREVO('#6b4630'), None, .03, .02); g.pripoj(G, TR((0, 0, .8))); pis(g, 'RUMPLOVSKÝ KANÁL', .034, TR((0, -.0165, .8)), PISMO)
    daj('tabula kanal', kanal, TR(P3((2232, 1398))) @ RZ(.05), .004)
    # športoviská: obruby, šľapáky, stôl, zostava, lavica
    def plocha(n): return [Vector(P(p)) for p in next(a for a in D['areas'] if a['name'] == n)['pts']]
    def stred(n): q = plocha(n); return sum((v.x for v in q)) / len(q), sum((v.y for v in q)) / len(q)
    def lem(n, m, w, h): q = plocha(n); return lambda g: [g.box((a + b) / 2, (b - a).length + w, w, -.05, h, smer(a, b), m) for a, b in zip(q, q[1:] + q[:1])]
    daj('lem petang', lem('Petang', T.DREVO('#8a6244'), .09, .1), E4, .012); daj('lem workout', lem('Workoutové ihrisko', K.LAK('#4a5157', .7), .06, .08), E4, .01)
    daj('slapaky', lambda g: [g.box(P((2228 + (k + .5) * 37 / 9, 1309 + q * 4.2)), .39, .39, -.02, .05, 0, T.KUSY('#8f887d', .06, .06, .8, .3, 6)) for k in range(9) for q in range(2)], E4, .01)
    daj('pingpong', pingpong, TR((*stred('Ping-pong'), 0)) @ RZ(rad(8)), 0); daj('workout', workout, TR((*stred('Workoutové ihrisko'), 0)), 0)
    a, b = P3((2112, 2016)), P3((2175, 2157)); l = (b - a).length; daj('lavica dlha', lambda g: ([g.mat_box(TR((-l / 2 + (i + .5) * l / 8, 0, .2)) @ DG(l / 8 - .006, .22, .4), T.KUSY('#cdcac1', .02, .05, .8, .3, 2.5)) for i in range(8)], [g.mat_box(TR((-l / 2 + (i + .5) * l / 8, y, .426)) @ DG(l / 8 - .01, .16, .045), T.DREVO('#8f6243')) for i in range(8) for y in (-.085, .085)]), TR((a + b) / 2) @ RZ(smer(a, b)), .008)
    # záhony pri reštaurácii, odpad, trampolína, sušiak, priepust
    for k, (a, b) in enumerate((((1657, 1652), (1683.5, 1709.8)), ((1688, 1711.4), (1637.8, 1725.7)), ((1702, 1553), (1714, 1563)))): a, b = P3(a), P3(b); daj('zahon rest %d' % k, zahon((b - a).length, .5, .5), TR((a + b) / 2) @ RZ(smer(a, b)), .005)
    a, b = P3((2432, 2165)), P3((2462, 2235)); l = (b - a).length; B = TR((a + b) / 2) @ RZ(smer(a, b)); daj('pristresok odpad', pristresok_odpad(l, 0), B, .005)
    for k, c in enumerate(('#c2353c', '#2f6cb0', '#4a5054', '#4a5054', '#3f8a50')): daj('kontajner ' + c, kontajner(c), B @ TR((-l / 2 + .85 + k * 1.35, 0, .06)), .004)
    daj('trampolina', trampolina, TR(P3((2136, 1662))), 0); daj('susiak', susiak, TR(P3((2112, 1676))), 0)
    if D.get('water'): a, b = Vector(P(D['water'][0]['pts'][0])), Vector(P(D['water'][0]['pts'][1])); u = (b - a).normalized(); q = a + u * .35; daj('priepust', zlab_priepust, TR((q.x, q.y, 0)) @ RZ(math.atan2(u.y, u.x) + pi / 2), 0)
    # lavička a nádoby pri servise
    daj('lavicka siva', lambda g: T.lavicka(g, E4, 1.7, T.DREVO('#b7c3c4', .05), CIER), TR(P3((2428, 2060))) @ RZ(rad(27)), .005)
    for q in ((2383, 2082), (2393, 2070), (2374, 2092)): daj('kad cierna', nadoba(K.LAK('#33393d', .5), .24, .32, .6), TR(P3(q)), 0)
    daj('nadoba velka zlta', nadoba(ZLT, .3, .4, .6, .6), TR(P3((2350, 2098))), 0); daj('nadoba velka cervena', nadoba(K.LAK('#c9403a', .35), .3, .4, .6, .6), TR(P3((2336, 2072))), 0)
    # opory mladých stromov
    def opory(g):
        K3 = [(math.cos(k * 2.094) * .38, math.sin(k * 2.094) * .38) for k in range(3)]; m = T.DREVO('#b89a72'); [T.prstence(g, TR((x, y, 0)), [(.03, -.05), (.03, 1.66), (.022, 1.695), (.001, 1.7)], m, 12) for x, y in K3]; [tram(g, (*a, 1.58), (*b, 1.58), .022, .065, m) for a, b in zip(K3, K3[1:] + K3[:1])]; [rur(g, [(x, y, 1.42), (x * .1, y * .1, 1.44)], .009, T.KUSY('#4c5a45', 0, .05, .8, .2, 20), 6) for x, y in K3]
    for t in D.get('saplings', []): daj('opory', opory, TR(P3(t[:2])) @ RZ(R_.uniform(0, 2)), 0)
    # mostíky, ploty a zábradlia
    for k, b in enumerate(D.get('boxes', [])):
        if b.get('mat') == 'tramp': continue
        z1, z0 = max(b['z'], b['height']), min(b['z'], b['height']); daj('plosina krasa %d' % k, plosina(b['w'] / S, b['d'] / S, z0 - .04, z1), TR(P3(b['c'])) @ RZ(-rad(b.get('ang', 0))), .003)
    for k, f in enumerate(D.get('fences', [])):
        h, kd, nm = f.get('h', 1.6), f.get('kind', 'metal'), f['name']; dr = ('zab2' if nm.endswith(': mostík') else 'zab') if nm.startswith('zábradlie') else 'lamely' if 'lamel' in nm else 'vodorovne' if 'recepcii' in nm else 'dosky' if kd == 'wood' and 'bazén' in nm else 'dosky2' if kd == 'wood' else 'kov' if kd in ('metal', 'panel') else 'siet'; pts = [Vector(P(p)) for p in f['pts']]
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            L = (b - a).length
            if L > .05: u = (b - a) / L; daj('plot %d.%d' % (k, i), usek(L, h, dr, i == 0, i == len(pts) - 2, lambda x, a=a, u=u: DOLE(a + u * x)), TR((a.x, a.y, 0)) @ RZ(smer(a, b)), 0 if dr in ('siet', 'zab') else .003)
    for hg in D.get('hedges', []):
        if hg['name'] != 'severný plot' and hg.get('mat') in (None, 'hedge'): continue
        pts = [Vector(P(p)) for p in hg['pts']]; [daj('plech %s %d' % (hg['name'], i), trapez((b - a).length, hg.get('h', 1.9)), TR((a.x, a.y, 0)) @ RZ(smer(a, b)), 0) for i, (a, b) in enumerate(zip(pts, pts[1:]))]
    # pásy: šľapáky, rady bielych okruhliakov a priechody (výšky ako v scena.py)
    PA = {}
    for q in D.get('strips', []):
        c = q.get('color'); pts = [Vector(P(p)) for p in q['pts']]; w = q.get('w', 5) / S; pr = c == '#ecece6'; ok = not c or c == 'okruhliaky'; zt = (.034 if 'ZEM' in globals() else road_top((pts[0] + pts[-1]) / 2) + .004) if pr else .055
        for a, b in zip(pts, pts[1:]): (b - a).length > .05 and PA.setdefault('priechod' if pr else 'okruhliaky' if ok else 'slapaky', []).append(((a + b) / 2, (b - a).length, w, zt, smer(a, b), c))
    if 'okruhliaky' in PA and 'ZEM' in globals():                # rady bielych okruhliakov: skutočné kamene, husto v strede, sem-tam jeden vedľa; súvislý rad bez medzier medzi úsekmi
        rk = np.random.default_rng(61); rady = {}; Pk = []
        for m, l, w, z, a, c in PA.pop('okruhliaky'): u = Vector((math.cos(a), math.sin(a))); rady.setdefault(round(m.y / 1.5), []).extend([m - u * l / 2, m + u * l / 2])
        for q in rady.values(): x0, x1 = min(p.x for p in q), max(p.x for p in q); ys = sorted((p.x, p.y) for p in q); n = int((x1 - x0) * 17); x = rk.uniform(x0, x1, n); Pk.append(np.stack([x, np.interp(x, [p[0] for p in ys], [p[1] for p in ys]) + rk.normal(0, .062, n), np.full(n, .03)], 1))
        Pk = np.concatenate(Pk); n = len(Pk); zd = []
        for i in range(5): g = T.GBK(); kamen(80 + i)(g); me = T.predloha(g, 'okruhliak %d' % i, 0, 180, 0); me.materials.clear(); me.materials.append(K.plain('okruhliak %d' % i, ('#dcd8cc', '#cfcabc', '#e4e0d6', '#c6c0b2', '#d6cfbf')[i], .75, 0, .3)); zd.append(bpy.data.objects.new('okruhliak %d' % i, me))
        r_ = rk.uniform(.045, .085, n); kon = 1 - np.clip(rk.random(n) - .93, 0, 1) * 4; K.body('okruhliaky rady', zd, Pk, KD, rot=rk.uniform(0, 6.283, n), idx=rk.integers(0, 5, n), mierka3=np.stack([r_ * rk.uniform(1, 1.35, n), r_, r_ * .8], 1) * kon[:, None]); [bpy.data.objects.remove(o) for o in zd]
    for d, V in PA.items(): daj('pasy ' + d, lambda g: [g.box(m, l, w, 0.0, z, a, OKRUHLIAKY if d == 'okruhliaky' else K.plain('biela farba na ceste', '#eceae2', .7) if d == 'priechod' else T.KUSY(c, .05, .06, .8, .3, 5)) for m, l, w, z, a, c in V], E4, .012 if d == 'slapaky' else 0)
    n = sum(len(me.polygons) for me in PR.values()); print('[moje] drobnosti: %d predlôh, %d tis. stien, %d kusov' % (len(PR), n // 1000, len(KD.objects))); VE = sorted(((len(me.polygons), k) for k, me in PR.items()), key=lambda q: -q[0])[:12]; print('[moje] najväčšie:', ', '.join('%s %d' % (k, v) for v, k in VE)); print('[foto] krasa drobnosti hotove %.0f s' % (time.time() - t0))
_sd = rd.getstate(); _drobnosti(); rd.setstate(_sd)
