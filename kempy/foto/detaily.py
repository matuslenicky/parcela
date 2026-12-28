# Veci z fotiek kempu Pullmann v skutočných tvaroch a farbách + presné okolie (laserový sken, ortofoto).
# Spúšťa ho scena.py vo vlastnom mennom priestore (exec) po načítaní podkladov z Poly Haven; polohy sú z camp.json.
# Predlohy (pokyn 15. 12. 2026: len aktuálne): fotky používateľa foto-2026-11-21 (A) a foto-2026-11-21b (B) a dron video/dk, video/dron2. Fotky zo stránky kempu nie.
rd = random.Random(4)
def in_poly(pt, poly):
    x, y = pt; c = False; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c
TR, RZ = Matrix.Translation, lambda a: Matrix.Rotation(a, 4, 'Z')
def BX(sx, sy, sz): return Matrix.Diagonal((sx, sy, sz, 1))

# ================================================================ terén: tráva v kempe, ortofoto okolo, rieka
def terrain():
    for o in list(bpy.data.objects):
        if o.name.startswith(('teren', 'voda', 'jazero')): bpy.data.objects.remove(o, do_unlink=True)
    zg, von, rie = ZG[::2, ::2], VON[::2, ::2], RIEKA[::2, ::2]; M_ = zg.shape[0]; jj, ii = np.meshgrid(np.arange(M_), np.arange(M_))
    V = np.stack([((jj * 10 + 2.5) - OX) / S, -((ii * 10 + 2.5) - OY) / S, zg + .028 * (von < .5) * (zg > -.1)], -1).reshape(-1, 3)
    a = (ii[:-1, :-1] * M_ + jj[:-1, :-1]).ravel(); F = np.stack([a, a + M_, a + M_ + 1, a + 1], -1)
    me = bpy.data.meshes.new('teren'); me.from_pydata(V.tolist(), [], F.tolist())
    me.attributes.new('von', 'FLOAT', 'POINT').data.foreach_set('value', von.ravel().astype(np.float32))
    me.materials.append(GRASS_GROUND); me.materials.append(RIVER)
    dd = np.full(len(V), 99.0); XY = V[:, :2]
    for r_ in D.get('roads', []):
        q_ = [np.array(P(p)) for p in r_['pts']]
        for a_, b_ in zip(q_, q_[1:]): d_ = b_ - a_; t_ = np.clip(((XY - a_) @ d_) / max(1e-6, float(d_ @ d_)), 0, 1); dd = np.minimum(dd, np.hypot(*(XY - a_ - t_[:, None] * d_).T) - r_['w'] / S / 2)
    me.attributes.new('sucho', 'FLOAT', 'POINT').data.foreach_set('value', (np.clip(1 - dd / 3.2, 0, 1) * (von.ravel() < .5)).astype(np.float32))
    me.polygons.foreach_set('material_index', rie[:-1, :-1].ravel().astype(np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.update()
    C_PHOTO.objects.link(bpy.data.objects.new('teren foto', me))
    # potok: hladina 1,72 m pod trávnikom, koryto ju oreže
    g = GB()
    for w in D.get('water', []):
        pts = [P(p) for p in w['pts']]; d0 = (Vector(pts[0]) - Vector(pts[1])).normalized(); d1 = (Vector(pts[-1]) - Vector(pts[-2])).normalized()
        pts = [tuple(Vector(pts[0]) + d0 * 6)] + pts + [tuple(Vector(pts[-1]) + d1 * 12)]
        for q in ribbon(pts, 7.0): g.quad([(v.x, v.y, -1.70) for v in q], STREAM)
    g.obj('potok', C_PHOTO)
    # vzdialený terén: rieka a mesto na západe, zalesnený svah na východe, hory na obzore
    st = 30.0; n = 190; xs = (np.arange(n) - n // 2) * st; g = GB(); hid = {}
    shore = lambda y: -16 + (y - 180) * (0.436 if y < 180 else 0.12)
    def zf(x, y):
        ex, ey = min(221, max(-214, x)), min(177, max(-257, y)); dist = math.hypot(x - ex, y - ey); s = shore(y)
        t = min(1, max(0, (x - 70 - 0.1 * y) / 430)); t = t * t * (3 - 2 * t); tgt = 95 * t + 0.6
        if x < s: tgt = 0.44 if x > s - 260 else 2.0       # o 6 cm nižšie než hladina podrobného terénu (0,5): v rovnakej výške by sa siete prekryli a Cycles by tam nakreslil čierne škvrny
        k_ = min(1, dist / 130); return z_at(ex, ey) * (1 - k_) + tgt * k_ - (0.6 if dist < 1 else 0)
    vid = {}
    def vt(i, j):
        if (i, j) not in vid: vid[(i, j)] = g.bm.verts.new((xs[i], xs[j], zf(xs[i], xs[j])))
        return vid[(i, j)]
    for i in range(n - 1):
        for j in range(n - 1):
            mx_, my_ = xs[i] + st / 2, xs[j] + st / 2
            if -190 < mx_ < 200 and -236 < my_ < 156: continue
            f = g.bm.faces.new((vt(i, j), vt(i + 1, j), vt(i + 1, j + 1), vt(i, j + 1))); f.material_index = g.mi(DALEKO); f.smooth = True      # rieka a pole v jednom materiáli, inak bola brehová čiara zubatá po 30 m
    # hlavná cesta pokračuje za okrajom podrobného terénu (mapa OSM); v ňom ju kreslí orto.py
    osm_ = os.path.join(KEMPY, '_src', slug, 'osm_local.json')
    if os.path.exists(osm_):
        hl_ = next((w['xy'] for w in json.load(open(osm_, encoding='utf-8'))['ways'] if w['tags'].get('highway') == 'secondary'), [])
        hl_ = [((p[0] - D['geo']['x0']) * S - OX, (p[1] - D['geo']['y0']) * S + OY) for p in hl_]; hl_ = [(x / S, y / S) for x, y in hl_]
        def zi(x, y):                                       # výška vzdialenej siete v bode
            u, v = x / st + n // 2, y / st + n // 2; i, j = int(math.floor(u)), int(math.floor(v)); u -= i; v -= j; h = lambda a_, b_: zf(xs[max(0, min(n - 1, a_))], xs[max(0, min(n - 1, b_))])
            return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v
        for a_, b_ in zip(hl_, hl_[1:]):
            a_, b_ = Vector(a_), Vector(b_); d_ = b_ - a_; L_ = d_.length
            if L_ < .1: continue
            nn = Vector((-d_.y, d_.x)) / L_; q_ = max(1, int(L_ / 6)); pr = None
            for kk in range(q_ + 1):
                c_ = a_ + d_ * kk / q_
                if -257 < c_.y < 176: pr = None; continue
                CESTY_D.append(c_[:]); r_ = [(*(c_ + nn * o_), zi(*(c_ + nn * o_)) + .35) for o_ in (-6.5, -4.8, 4.8, 6.5)]
                if pr:
                    for m_, i_ in ((KRAJNICA, 0), (ASF_D, 1), (KRAJNICA, 2)): g.quad([pr[i_], r_[i_], r_[i_ + 1], pr[i_ + 1]], m_)
                pr = r_
    prev = None                                             # hory: nízka silueta 7 km ďaleko
    for k_ in range(0, 181, 3):
        an = math.radians(95 + k_); h = 190 + 90 * math.sin(k_ * 0.11) + 60 * math.sin(k_ * 0.31 + 1) + rd.uniform(-18, 18); p_ = (7000 * math.cos(an), 7000 * math.sin(an))
        if prev: g.quad([(prev[0], prev[1], -20), (p_[0], p_[1], -20), (p_[0], p_[1], h), (prev[0], prev[1], prev[2])], HAZE)
        prev = (p_[0], p_[1], h)
    for k_ in range(240):                                   # Piešťany za riekou
        y = rd.uniform(-1400, 1600); x = shore(y) - rd.uniform(330, 1500); h = rd.choice([6, 7, 9, 12, 18, 24, 28]); g.box((x, y), rd.uniform(12, 55 if h > 10 else 18), rd.uniform(10, 15), 1, 2 + h, rd.uniform(-.3, .3), rd.choice(TOWN))
    g.obj('okolie daleko', C_PHOTO)

ORTO = None
def ground_material():
    N = GRASS_GROUND.node_tree.nodes; L = GRASS_GROUND.node_tree.links; b = N['Principled BSDF']; col = b.inputs['Base Color'].links[0].from_socket
    def mix(a_, b_, fac, blend='MIX'):
        m = N.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = blend
        L.new(a_, sock(m, 'A', 'RGBA'))
        if isinstance(b_, tuple): sock(m, 'B', 'RGBA').default_value = b_
        else: L.new(b_, sock(m, 'B', 'RGBA'))
        L.new(fac, m.inputs['Factor']); return sock(m, 'Result', 'RGBA', out=True)
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.22; nz.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], nz.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange'); L.new(nz.outputs['Fac'], sock(mr, 'Value', 'VALUE')); sock(mr, 'From Min', 'VALUE').default_value = 0.52; sock(mr, 'From Max', 'VALUE').default_value = 0.72; sock(mr, 'To Max', 'VALUE').default_value = 0.3
    col = mix(col, (*lin('#b3a56a'), 1), sock(mr, 'Result', 'VALUE', out=True))        # vysušené miesta ako na letných fotkách
    su = N.new('ShaderNodeAttribute'); su.attribute_name = 'sucho'; n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = .9; n2.inputs['Detail'].default_value = 7; n2.inputs['Roughness'].default_value = .7; L.new(tc.outputs['Object'], n2.inputs['Vector'])
    ma = N.new('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = .55; L.new(su.outputs['Fac'], ma.inputs[0]); L.new(n2.outputs['Fac'], ma.inputs[2])
    m3 = N.new('ShaderNodeMapRange'); L.new(ma.outputs[0], sock(m3, 'Value', 'VALUE')); sock(m3, 'From Min', 'VALUE').default_value = .62; sock(m3, 'From Max', 'VALUE').default_value = 1.0; sock(m3, 'To Max', 'VALUE').default_value = .5
    col = mix(col, (*lin('#b7a578'), 1), sock(m3, 'Result', 'VALUE', out=True))       # vychodená suchá tráva pri cestách (dron)
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (S / 4400, S / 4400, 1); mp.inputs['Location'].default_value = (OX / 4400, 1 - OY / 4400, 0); L.new(tc.outputs['Object'], mp.inputs['Vector'])
    ti = N.new('ShaderNodeTexImage'); ti.image = load_img(next(f for f in (os.path.join(HERE, 'out', 'orto-%s.jpg' % slug), os.path.join(KEMPY, '_src', slug, 'orto.jpg')) if os.path.exists(f)), 'sRGB'); ti.extension = 'EXTEND'; L.new(mp.outputs['Vector'], ti.inputs['Vector'])
    hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 1.15; hs.inputs['Value'].default_value = 1.05; hs.inputs['Hue'].default_value = 0.485; L.new(ti.outputs['Color'], hs.inputs['Color'])
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'von'
    L.new(mix(col, hs.outputs['Color'], at.outputs['Fac']), b.inputs['Base Color'])
RIVER = water('foto rieka', '#5d7478', 0.25); ASF_D = plain('foto cesta daleko', '#858481', .9, spec=.2); KRAJNICA = plain('foto krajnica daleko', '#8d8a66', .95, spec=.1); CESTY_D = []
def daleko():                                                # pole a rieka: rovnaká tráva ako v orto.py, brehová čiara presne podľa shore()
    m = plain('foto daleko', '#6f8f48', .95, spec=.1); N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']; tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .03; nz.inputs['Detail'].default_value = 8; nz.inputs['Roughness'].default_value = .62; L.new(tc.outputs['Object'], nz.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position = .36; e[0].color = (*lin('#566538'), 1); e[1].position = .62; e[1].color = (*lin('#7a884a'), 1); L.new(nz.outputs['Fac'], cr.inputs['Fac'])
    hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Hue'].default_value = .485; hs.inputs['Saturation'].default_value = 1.15; hs.inputs['Value'].default_value = 1.05; L.new(cr.outputs['Color'], hs.inputs['Color']); L.new(hs.outputs['Color'], b.inputs['Base Color'])
    def M(op, a_, b_=None, c_=None):
        q = N.new('ShaderNodeMath'); q.operation = op
        for i, v in enumerate((a_, b_, c_)):
            if v is None: continue
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: L.new(v, q.inputs[i])
        return q.outputs[0]
    dy = M('SUBTRACT', sp.outputs['Y'], 180.0); br = M('ADD', M('ADD', M('MULTIPLY', M('MINIMUM', dy, 0.0), .436), M('MULTIPLY', M('MAXIMUM', dy, 0.0), .12)), -16.0); od = M('ADD', M('SUBTRACT', sp.outputs['X'], br), M('MULTIPLY', M('SUBTRACT', nz.outputs['Fac'], .5), 14.0))      # vzdialenosť od brehu, breh mierne zvlnený
    voda = M('MULTIPLY', M('LESS_THAN', od, 0.0), M('GREATER_THAN', od, -262.0)); mx = N.new('ShaderNodeMixShader'); L.new(voda, mx.inputs[0]); L.new(b.outputs[0], mx.inputs[1])
    w = N.new('ShaderNodeBsdfPrincipled'); w.inputs['Base Color'].default_value = (*lin('#5d7478'), 1); w.inputs['Roughness'].default_value = .03; w.inputs['Specular IOR Level'].default_value = .7; nv = N.new('ShaderNodeTexNoise'); nv.inputs['Scale'].default_value = 1.6; nv.inputs['Detail'].default_value = 4; bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25; bp.inputs['Distance'].default_value = .02
    hore = N.new('ShaderNodeCombineXYZ'); hore.inputs[2].default_value = 1.0; L.new(hore.outputs[0], bp.inputs['Normal']); L.new(nv.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], w.inputs['Normal'])      # hladina je vodorovná aj tam, kde sieť klesá k okraju podrobného terénu
    L.new(w.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], next(n for n in N if n.type == 'OUTPUT_MATERIAL').inputs['Surface']); return m
DALEKO = daleko()
HAZE = plain('foto hory', '#8ea6bd', 1.0, spec=0.0); TOWN = [plain('foto mesto %d' % i, c, 0.8) for i, c in enumerate(('#ece8de', '#d9d3c5', '#e6d2bd', '#c98f74', '#f1f0ec', '#cfd5d8'))]
ground_material(); terrain()
KOLAJE = {'cesta ' + r['name'] for r in D.get('roads', []) if r.get('tracks')}
for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(('cesta ', 'plocha ')) and o.name not in KOLAJE]:      # okraje ciest a plôch až po zem, inak pod nimi ostáva tmavá škára
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.001); ed = [e for e in bm.edges if e.is_boundary]
    for v in {v for v in (x for x in bmesh.ops.extrude_edge_only(bm, edges=ed)['geom'] if isinstance(x, bmesh.types.BMVert))}: v.co.z = 0
    bm.to_mesh(o.data); bm.free()
krasa('zem')
print('[foto] terén a okolie %.0f s' % (time.time() - T0))

# ================================================================ stromy: lipa, topoľ, borovica (hustá koruna z listov), smrek, agát, mladý strom
KORA = pbr('foto kora', 'kora', 1.0, color='#8a7663', keep=0.4, box=True, vary=0.06)
def realized(ng):
    go = next(n for n in ng.nodes if n.type == 'GROUP_OUTPUT'); lk = go.inputs[0].links[0]; s = lk.from_socket; ng.links.remove(lk)
    rl = ng.nodes.new('GeometryNodeRealizeInstances'); ng.links.new(s, rl.inputs[0]); ng.links.new(rl.outputs[0], go.inputs[0]); return ng
def proto(name, blobs, trunk, leaf, density, smin, smax, core, tilt=1.0, scale=.8, off=(-.45, .3)):
    c = bpy.data.collections.new(name); C_SRC.children.link(c); g = GB(); h0 = trunk[0]
    for (x, y, z, rx, ry, rz) in blobs: g.ball(TR((x, y, z)) @ BX(rx * scale, ry * scale, rz * scale), 1.0, core, sub=2)
    g.jitter(rd, .16 * min(1, h0 / 12)); g.obj(name + ' jadro', c, smooth=True); g = GB()                       # tmavé vnútro koruny
    for (x, y, z, rx, ry, rz) in blobs: g.ball(TR((x, y, z)) @ BX(rx, ry, rz), 1.0, core, sub=2)
    g.jitter(rd, .2 * min(1, h0 / 12)); o = g.obj(name + ' koruna', c, smooth=True); o.modifiers.new('listie', 'NODES').node_group = realized(foliage_group('listie ' + name, leaf, density, smin, smax, tilt=tilt, keep_base=False, off=off))
    g = GB(); h, r1, r2 = trunk; g.cyl(TR((0, 0, h / 2)), r1, r2, h, 12, KORA)
    for (x, y, z, rx, ry, rz) in blobs[:9]:
        a_ = Vector((0, 0, max(h * 0.3, z - 2.2))); b_ = Vector((x, y, z)); d_ = b_ - a_
        if d_.length > 0.4: g.cyl(TR((a_ + b_) / 2) @ d_.to_track_quat('Z', 'Y').to_matrix().to_4x4(), r1 * 0.4, r1 * 0.14, d_.length, 7, KORA)
    g.obj(name + ' kmen', c, smooth=True); return c
def bright(objs, hue, sat, val, copy=False):
    done = {}
    for o in objs:
        for s_ in o.material_slots:
            if not s_.material: continue
            if s_.material.name not in done:
                m = s_.material.copy() if copy else s_.material; tint_mat(m, hue, sat, val); done[s_.material.name] = m; done[m.name] = m
            s_.material = done[s_.material.name]
M_LIPA, M_TOPOL = leaf_mat('foto list lipa', '#88a64b', .6, 1.3, .45), leaf_mat('foto list topol', '#688a3e', .6, 1.3)
C_LIPA, C_LIPAD = bunches('listy lipa', M_LIPA, 14, .135, .3), bunches('listy lipa d', M_LIPA, 10, .27, .5, fold=False)
C_TOPN, C_TOPD = bunches('listy topol', M_TOPOL, 14, .15, .32), bunches('listy topol d', M_TOPOL, 10, .33, .6, fold=False)
NEAR = {'lipa0': 45, 'lipa1': 45, 'topol': 25, 'agat': 30, 'smrek': 40} if O['h'] < 15 and not O['lite'] else {}     # plné detaily len okolo kamery; záber z výšky ich nepotrebuje
def lipa_blobs(h, r, seed):
    q = random.Random(seed); pod = .27 if seed in (3, 4) else 0; out = [(0, 0, h * (.58 if pod else .54), r * 0.72, r * 0.72, h * (.31 if pod else .36))]
    for k_ in range(34):
        an, el = q.uniform(0, 6.28), q.uniform(-1.0, 1.35); rr = q.uniform(0.16, 0.36) * r; R_ = math.cos(el) ** .8 * r * q.uniform(.55, .78)
        out.append((math.cos(an) * R_, math.sin(an) * R_, max(h * pod + rr * .9, h * 0.53 + math.sin(el) * h * 0.38), rr, rr, rr * 0.9))
    return out
def topol_blobs(h, r, seed):
    q = random.Random(seed); out = []
    for k_ in range(26):
        t = k_ / 25; z = h * (0.1 + 0.86 * t); rr = r * (math.sin(math.pi * (0.12 + 0.86 * t) ** 0.85) ** 0.7) * 0.72 + 0.25; an = q.uniform(0, 6.28); of = rr * 0.35; out.append((math.cos(an) * of, math.sin(an) * of, z, rr, rr, h * 0.07))
    return out
def borovica_blobs(h, r, seed):
    q = random.Random(seed); out = []
    for k_ in range(17):
        t = q.uniform(0, 1); z = h * (0.42 + 0.54 * t); R_ = r * (1 - 0.72 * t) * q.uniform(0.35, 0.95); an = q.uniform(0, 6.28); rr = r * q.uniform(0.24, 0.36); out.append((math.cos(an) * R_, math.sin(an) * R_, z, rr, rr, rr * 0.4))
    return out
CORE = core_mat('#385121')
M_IHL = leaf_mat('foto ihlicie', '#5f8048', .55, 1.3, .2, .6); C_IHL = src_coll('ihlicie', [spray('ihlicie %d' % k_, M_IHL, 15, .3, 20 + k_) for k_ in range(3)])
def mlady_blobs(h, r, seed):                                 # mladý strom: riedka vajcovitá korunka na tenkom kmeni
    q = random.Random(seed); out = []
    for k_ in range(15):
        t = q.uniform(0, 1); R_ = r * math.sin(math.pi * (.15 + .8 * t)) * q.uniform(.15, .7); an = q.uniform(0, 6.28); rr = r * q.uniform(.22, .4); out.append((math.cos(an) * R_, math.sin(an) * R_, h * (.42 + .5 * t), rr, rr, rr * 1.1))
    return out
def platan_blobs(h, r, seed):                                # mladý platan v lete: vzdušná vajcovitá koruna na viditeľnom kmeni (dron 12-58)
    q = random.Random(seed); out = []
    for k_ in range(46):
        t = (k_ + q.random()) / 46; w = r * math.sin(math.pi * (.1 + .88 * t) ** .72) ** .8; an = q.uniform(0, 6.28); R_ = w * q.uniform(.3, .86); rr = q.uniform(.24, .46) * (1.15 - .5 * t); out.append((math.cos(an) * R_, math.sin(an) * R_, h * (.2 + .77 * t), rr, rr, rr * .85))
    return out
def agat_blobs(h, r, seed):                                  # agát: vzdušná koruna z chumáčov na konároch
    q = random.Random(seed); out = []
    for k_ in range(40):
        an, t = q.uniform(0, 6.28), q.uniform(0, 1); R_ = r * (.25 + .7 * q.random() ** .7) * math.sin(math.pi * (.2 + .7 * t)); rr = r * q.uniform(.12, .22); out.append((math.cos(an) * R_, math.sin(an) * R_, h * (.36 + .58 * t), rr, rr, rr * .62))
    return out
M_AGAT, M_CERV, M_PLAT = leaf_mat('foto list agat', '#8fae4c', .6, 1.3), leaf_mat('foto list cerveny', '#6b2a2c'), leaf_mat('foto list platan', '#a6c257', .68, 1.25, .5)
C_OLIV = bunches('listy oliva', leaf_mat('foto list oliva', '#80904a', .6, 1.3), 10, .24, .45, fold=False)
C_PLAT = bunches('listy platan', M_PLAT, 11, .12, .2)
C_MLAD, C_AGAT, C_CERV = bunches('listy mlade', M_LIPA, 10, .075, .17), bunches('listy agat', M_AGAT, 18, .075, .26), bunches('listy cerveny', M_CERV, 12, .085, .16)
def asset(blend, name, tint=None):
    o = append(blend, {name})[name]; fix_paths()
    if tint: bright([o], *tint)
    return src_coll(name, [o])
# druh: (výška, polomer, stavba blízkeho, stavba vzdialeného); predloha sa postaví, až keď ju niektorý strom potrebuje
KINDS = {
    'lipa0': (16, 5.4, lambda: proto('lipa 0', lipa_blobs(16, 5.4, 3), (9.5, .34, .16), C_LIPA, 11.0, .8, 1.25, CORE), lambda: proto('lipa 0 d', lipa_blobs(16, 5.4, 3), (9.5, .34, .16), C_LIPAD, 7.0, .8, 1.3, CORE)),
    'lipa1': (16, 5.4, lambda: source('lipa0', False), lambda: proto('lipa 1 d', lipa_blobs(16, 5.4, 4), (9.5, .34, .16), C_LIPAD, 7.0, .8, 1.3, CORE)),
    'oliva': (12, 5.0, lambda: proto('oliva', lipa_blobs(12, 5.0, 8), (7, .3, .14), C_OLIV, 8.0, .8, 1.3, core_mat('#36431f')), None),
    'topol': (32, 4.3, lambda: proto('topol', topol_blobs(32, 4.3, 8), (27, .75, .12), C_TOPN, 5.0, .85, 1.3, CORE), lambda: proto('topol d', topol_blobs(32, 4.3, 8), (27, .75, .12), C_TOPD, 2.6, .85, 1.3, CORE)),
    'borovica': (16, 4.4, lambda: proto('borovica', borovica_blobs(16, 4.4, 5), (15, .36, .1), C_IHL, 26.0, .8, 1.35, core_mat('#1d2c16'), tilt=.8), None),
    'smrek': (8.86, 2.6, lambda: asset('fir_sapling_medium', 'fir_sapling_medium_a_LOD0'), lambda: asset('fir_sapling_medium', 'fir_sapling_medium_a_LOD1')),
    'agat': (19.5, 7.5, lambda: proto('agat', agat_blobs(19.5, 7.5, 6), (14, .4, .14), C_AGAT, 11.0, .85, 1.4, CORE, scale=.55), lambda: proto('agat d', agat_blobs(19.5, 7.5, 6), (14, .4, .14), C_LIPAD, 5.0, .7, 1.1, CORE, scale=.55)),
    'platan': (6.0, 1.55, lambda: proto('platan', platan_blobs(6.0, 1.55, 5), (5.2, .07, .02), C_PLAT, 15.0, .75, 1.3, core_mat('#5b7a30'), scale=.42, off=(-.25, .2)), None),
    'mlady': (4.6, 1.2, lambda: proto('mlady', mlady_blobs(4.6, 1.2, 7), (3.6, .045, .02), C_MLAD, 12.0, .75, 1.2, CORE, scale=.3, off=(-.18, .14)), None),
    'maly': (7.5, 2.7, lambda: proto('maly', [(x, y, z * .74 + 1.75, a_ * 1.5, b_ * 1.5, c_ * 1.35) for x, y, z, a_, b_, c_ in platan_blobs(7.5, 2.7, 21)], (5.6, .13, .04), C_LIPA, 9.0, .75, 1.2, core_mat('#4d6b2a'), scale=.4, off=(-.3, .25)), None),      # mladé stromy na lúkach: holý kmeň do dvoch metrov, vzdušná koruna (B/08)
    'hlava': (8, 2.1, lambda: proto('hlava', [(x, y, z + 2.7, a_, b_, c_) for x, y, z, a_, b_, c_ in platan_blobs(5.5, 2.1, 12)], (4.9, .6, .46), C_PLAT, 15.0, .8, 1.35, core_mat('#4d6b2a'), scale=.5, off=(-.28, .22)), None),
    'cerveny': (4.6, 1.5, lambda: proto('cerveny', mlady_blobs(4.6, 1.5, 9), (3.4, .07, .03), C_CERV, 30.0, .8, 1.3, core_mat('#1d0d0d'), scale=.6, off=(-.18, .14)), None)}
def kuzel_blobs(h, r, n, dole, seed):                        # ihličnan do špičky: poschodia, ktoré sa nahor zužujú
    q = random.Random(seed); out = []
    for k_ in range(n):
        t = k_ / (n - 1); w = r * (1 - t) ** .85 + .05; z = h * (dole + (.97 - dole) * t)
        for j_ in range(1 if w < .16 else 4): an = q.uniform(0, 1.2) + j_ * 1.57; out.append((math.cos(an) * w * .5, math.sin(an) * w * .5, z, w * .55 + .03, w * .55 + .03, h / n * .75))
    return out
C_IHLM = src_coll('ihlicie modre', [spray('ihlicie modre %d' % k_, leaf_mat('foto ihlicie modre', '#6f917c', .6, 1.3, .2, .6), 13, .2, 30 + k_) for k_ in range(3)])
C_STRI = src_coll('ihlicie strieborne', [spray('ihlicie strieborne %d' % k_, leaf_mat('foto ihlicie strieborne', '#9db8ac', .65, 1.3, .2, .6), 13, .15, 40 + k_) for k_ in range(3)])
C_ZLAT = src_coll('ihlicie zlate', [spray('ihlicie zlate %d' % k_, leaf_mat('foto ihlicie zlate', '#b7a83a', .65, 1.3, .2, .6), 13, .13, 50 + k_) for k_ in range(3)])
KINDS.update({'ihlic': (3.6, .9, lambda: proto('ihlic', kuzel_blobs(3.6, .9, 11, .14, 3), (3.3, .05, .015), C_IHLM, 46.0, .75, 1.3, core_mat('#22332a'), tilt=.8, scale=.55, off=(-.12, .1)), None),
              'cypris': (3.6, .62, lambda: proto('cypris', kuzel_blobs(3.6, .62, 14, .06, 4), (3.2, .05, .015), C_STRI, 95.0, .75, 1.25, core_mat('#45574f'), tilt=.7, scale=.7, off=(-.06, .06)), None),
              'zlata': (2.5, .45, lambda: proto('zlata', kuzel_blobs(2.5, .45, 11, .06, 5), (2.2, .04, .012), C_ZLAT, 110.0, .75, 1.25, core_mat('#57501c'), tilt=.7, scale=.7, off=(-.05, .05)), None)})
SRC = {}
def source(kind, far):
    if (kind, far) not in SRC: H0, R0, a_, b_ = KINDS[kind]; SRC[(kind, far)] = (b_ if far and b_ else a_)(); print('[foto]   predloha', kind, 'vzdialena' if far else 'blizka', '%.0f s' % (time.time() - T0))
    return SRC[(kind, far)]
PLANT = {}
def plant(kind, x, y, h, r=None, z=None):
    far = math.hypot(x - CAMXY[0], y - CAMXY[1]) > NEAR.get(kind, 0) * BL; fb = KINDS[kind][3]
    if far and isinstance(fb, str): kind = fb
    far = far and KINDS[kind][3] is not None; H0, R0 = KINDS[kind][:2]; sz = h / H0; sxy = sz if r is None else min(max(r / R0, sz * 0.7), sz * 1.4)
    PLANT.setdefault((kind, far), []).append((x, y, z_at(x, y) - 0.05 if z is None else z, sxy, sz, rd.uniform(0, 6.283)))
def flush():                                                 # jeden objekt na druh: body s mierkou a otočením, strom ako inštancia
    if O['tiene']:                                           # mapy tieňov: stačia stromy, ktorých tieň do kempu dopadne
        exec(compile(open(os.path.join(HERE, 'slnko.py'), encoding='utf-8').read(), 'slnko.py', 'exec'), globals()); n_ = sum(len(v) for v in PLANT.values())
        for k_ in list(PLANT): PLANT[k_] = v_dosahu(k_[0], PLANT[k_])
        print('[foto] TIEN stromy s tieňom v mape', sum(len(v) for v in PLANT.values()), 'z', n_)
    for (kd, far), pts in PLANT.items():
        if not pts: continue
        kind = kd + (' d' if far else ''); me = bpy.data.meshes.new('stromy ' + kind); me.from_pydata([p[:3] for p in pts], [], [])
        me.attributes.new('mierka', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.array([(p[3], p[3], p[4]) for p in pts], np.float32).ravel())
        me.attributes.new('otoc', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.array([(0, 0, p[5]) for p in pts], np.float32).ravel())
        ob = bpy.data.objects.new('stromy ' + kind, me); C_PHOTO.objects.link(ob); ng, gi, go = new_group('sad ' + kind); L = ng.links
        ci = node(ng, 'GeometryNodeCollectionInfo'); sock(ci, 'Collection').default_value = source(kd, far); iop = node(ng, 'GeometryNodeInstanceOnPoints')
        L.new(gi.outputs[0], sock(iop, 'Points')); L.new(sock(ci, 'Instances', out=True), sock(iop, 'Instance'))
        for nm, so in (('mierka', 'Scale'), ('otoc', 'Rotation')):
            na = node(ng, 'GeometryNodeInputNamedAttribute', data_type='FLOAT_VECTOR'); sock(na, 'Name').default_value = nm; L.new(sock(na, 'Attribute', 'VECTOR', out=True), sock(iop, so))
        L.new(sock(iop, 'Instances', out=True), go.inputs[0]); ob.modifiers.new('sad', 'NODES').node_group = ng
krasa('stromy')                                                                   # nové predlohy stromov: prepíše KINDS, source() a plant()
# v kempe: druh podľa fotiek, výška podľa skenu
for i, t in enumerate(D['trees']):
    x, y = P(t[:2]); r = max(1.2, t[2] / S); h = float(OKO['kemp'][i]) if i < len(OKO['kemp']) else float(t[3]); kd = t[4] if len(t) > 4 else None; h = t[5] if len(t) > 5 else h
    if h > 28: plant('topol', x, y, 33, 4.6)                                     # pyramídový topoľ na ploche G
    elif kd == 'spruce': plant('smrek', x, y, h)
    elif kd == 'pine': plant('borovica', x, y, h, r)
    elif kd == 'red': plant('cerveny', x, y, h * 0.8, r * 0.7)
    elif kd == 'breza': plant('mlady', x, y, h, r)
    elif t[0] < 1570 and h > 9: plant('agat', x, y, h, r * 1.15)                   # agáty za reštauráciou
    elif kd == 'oliva': plant('oliva', x, y, h, r)
    elif 5 <= h < 9.5 and i < 25: plant('maly', x, y, h, r * .95)
    elif h >= 5: plant('lipa%d' % (i % 2), x, y, h, r)
    else: plant('mlady', x, y, max(h, 3.5), r)
plant('hlava', *P((2118, 2060)), 8, 2.1); plant('hlava', *P((2063, 2070)), 7.4, 2.0)      # druhý má polohu odhadnutú na 1,5 m (A/08, 12-58)
plant('borovica', *P((1712, 1294)), 8, 2.4); plant('topol', *P((1790, 2300)), 33, 4.8)                                         # druhý topoľ pri hoteli (fotky 06, 14, 16)
for t in D.get('saplings', []): plant('mlady' if 2270 < t[0] < 2420 and 1940 < t[1] < 2130 else 'platan', *P(t[:2]), (t[2] if len(t) > 2 else 4.6) * (hp := rd.uniform(.85, 1.15)), 1.55 * hp * (1.2 if len(t) > 2 and t[2] > 7 else .85))      # v parčíku riedke stromčeky, na lúkach platany
for kd_, x_, y_, h_, r_ in D.get('dosadba', []): plant(kd_, *P((x_, y_)), h_, r_)                  # stromy z dronu, ktoré v camp.json nie sú
FASADA = ((1400, 1861), (1570, 2016), (1592, 2040), (1611, 2070), (1623, 2098), (1634, 2127), (1638, 2157), (1655, 2570))
def seg_d(p, a, b):
    a, b, p = Vector(a), Vector(b), Vector(p); d = b - a; t = max(0, min(1, (p - a).dot(d) / d.length_squared)); return (a + d * t - p).length
LAMPY_SKEN = ((2777.5, 1247.5), (2822.5, 1597.5), (2872.5, 1942.5), (2912.5, 2292.5), (2922.5, 2542.5), (2967.5, 2787.5), (2737.5, 902.5), (2682.5, 572.5), (3032.5, 3167.5), (3052.5, 3207.5), (3072.5, 3262.5), (2637.5, 552.5), (2632.5, 477.5))
for (px_, py_, h, r) in OKO['stromy']:                                            # za plotom: každý strom zo skenu
    x, y = P((px_, py_)); q = rd.random()
    if any(abs(px_ - a_) < 3 and abs(py_ - b_) < 3 for a_, b_ in LAMPY_SKEN): continue
    if any(seg_d((px_, py_), a_, b_) < 150 for a_, b_ in zip(FASADA, FASADA[1:])) or (1300 < px_ < 1650 and 1850 < py_ < 2600): continue     # sken je starší než hotel, tieto stromy tam už nestoja
    kind = 'mlady' if h < 5 else ('smrek' if q < 0.1 and h < 18 else 'topol' if h > 23 and q < 0.5 else 'agat' if q < 0.3 else 'lipa%d' % rd.randint(0, 1))
    plant(kind, x, y, float(h), float(r))
for k_ in range(3600):                                                            # les na svahu nad cestou a stromy za riekou
    x, y = rd.uniform(205, 820), rd.uniform(-950, 950); t = min(1, max(0, (x - 70 - 0.1 * y) / 430)); t = t * t * (3 - 2 * t); kz = min(1, max(0, x - 221, abs(y + 40) - 217) / 130)
    ex, ey = min(221, x), min(177, max(-257, y)); plant(rd.choice(('lipa0', 'lipa1', 'lipa0', 'agat', 'smrek')), x, y, rd.uniform(9, 19), None, z_at(ex, ey) * (1 - kz) + (95 * t + 0.6) * kz - 1.2)
for k_ in range(420):
    y = rd.uniform(-900, 1100); x = (-16 + (y - 180) * (0.436 if y < 180 else 0.12)) - rd.uniform(268, 330); plant(rd.choice(('lipa0', 'lipa1', 'topol')), x, y, rd.uniform(9, 17), None, 1.5)
_st = rd.getstate()                                                              # ďalej pribudlo až 22. 12. 2026: náhodné čísla sa potom vrátia, aby sa v ostatných záberoch nič nepohlo
if slug == 'pullmann': plant('platan', *P((2480, 1804.5)), 4.6, 1.3); plant('platan', *P((2602, 1676)), 5.2, 1.6)              # platany na konci radu medzi M9 a M10 a pri ceste pod M16 (dron2/13-02)
for k_ in range(1500):                                                            # medzi riekou a svahom za okrajom skenu (sever a juh), mimo cesty; breh hustejšie
    s_ = rd.random() < .55; y = rd.choice((rd.uniform(182, 640), rd.uniform(-720, -262))) if s_ else rd.choice((rd.uniform(186, 560), rd.uniform(-660, -266))); br_ = -16 + (y - 180) * (0.436 if y < 180 else 0.12)
    x = br_ + rd.uniform(4, 15) if k_ % 6 == 0 else rd.uniform(br_ + 48, 215)
    if any((x - c_[0]) ** 2 + (y - c_[1]) ** 2 < 150 for c_ in CESTY_D) or (k_ % 6 and math.sin(x * .031 + 2) * math.sin(y * .027) + rd.uniform(-.5, .5) < .12): continue
    kz = min(1, max(0, x - 221, abs(y + 40) - 217) / 130); plant(rd.choice(('lipa0', 'lipa1', 'lipa0', 'agat', 'mlady', 'smrek')), x, y, rd.uniform(5, 15), None, z_at(min(221, max(-214, x)), min(177, max(-257, y))) * (1 - kz) + .6 * kz - .4)
rd.setstate(_st)
flush(); print('[foto] stromy %d, %.0f s' % (sum(len(v) for v in PLANT.values()), time.time() - T0))

# ================================================================ drobné veci podľa fotiek
ANTR = plain('foto antracit', '#4b535c', 0.42, 0.35); BIELA = plain('foto biely kov', '#e8e9e7', 0.35, 0.2); MOSADZ = plain('foto mosadz', '#b08d4c', 0.3, 0.9)
CIERNA = plain('foto cierny plast', '#1c1e20', 0.48); DUB = WOOD('#b98c58'); TERAK = plain('foto terakota', '#b4552f', 0.75); OKRUH = plain('foto okruhliaky', '#d8d4c9', 0.7)
KOLIK = WOOD('#a98c68'); TAB = plain('foto tabulka', '#5f7089', 0.45); TABR = plain('foto tabulka ram', '#3f9ad0', 0.4); PISMO = plain('foto pismo', '#f3f4f2', 0.5)
ZLTA = plain('foto zlta', '#eab51a', 0.4); SEDA = plain('foto sedy kvetinac', '#cfcdc5', 0.6); BORD = plain('foto dracena', '#5e2229', 0.5); ZELEN = plain('foto dracena zelena', '#587a3c', 0.5); ZEMINA = plain('foto zemina', '#3b2c20', 0.95)
PLAST = plain('foto biely plast', '#f1f1ee', 0.35); LATKA = plain('foto lehadlo', '#a59a8a', 0.8); PIKNIK = WOOD('#6f4a33'); HRIADKA = WOOD('#6e3526'); MRAMOR = plain('foto mramor', '#e7e5df', 0.25)
KAMENE = [plain('foto kamen %d' % i, c, 0.65) for i, c in enumerate(('#a59b8b', '#8b8478', '#b9ae9b', '#7d766c', '#9a8469'))]; LAVICA = WOOD('#b8683a')
def canvas_mat(name, c):
    m = plain(name, c, 0.85, spec=0.1); N = m.node_tree.nodes; L = m.node_tree.links; t = N.new('ShaderNodeBsdfTranslucent'); t.inputs['Color'].default_value = (*lin(c), 1); mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.4
    L.new(N['Principled BSDF'].outputs[0], mx.inputs[1]); L.new(t.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], next(n for n in N if n.type == 'OUTPUT_MATERIAL').inputs['Surface']); return m
PLATNO = canvas_mat('foto platno', '#ece2c8')
def brick_mat(name, c1, c2, mortar):
    m = plain(name, c1, 0.85); N = m.node_tree.nodes; L = m.node_tree.links; tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); cb = N.new('ShaderNodeCombineXYZ'); ad = N.new('ShaderNodeMath')
    L.new(tc.outputs['Object'], sp.inputs[0]); L.new(sp.outputs[0], ad.inputs[0]); L.new(sp.outputs[1], ad.inputs[1]); L.new(ad.outputs[0], cb.inputs[0]); L.new(sp.outputs[2], cb.inputs[1])
    bt = N.new('ShaderNodeTexBrick'); bt.inputs['Color1'].default_value = (*lin(c1), 1); bt.inputs['Color2'].default_value = (*lin(c2), 1); bt.inputs['Mortar'].default_value = (*lin(mortar), 1); bt.inputs['Scale'].default_value = 1; bt.inputs['Brick Width'].default_value = 0.25; bt.inputs['Row Height'].default_value = 0.075; bt.inputs['Mortar Size'].default_value = 0.008
    L.new(cb.outputs[0], bt.inputs['Vector']); L.new(bt.outputs['Color'], N['Principled BSDF'].inputs['Base Color']); return m
TEHLA = brick_mat('foto tehla svetla', '#d9c9ad', '#b99f82', '#e2dccd'); KOMIN = brick_mat('foto tehla komin', '#a5553a', '#8a4430', '#b8ada0')
FONT = bpy.data.fonts.load('C:/Windows/Fonts/arialbd.ttf', check_existing=True); FONT2 = bpy.data.fonts.load('C:/Windows/Fonts/arial.ttf', check_existing=True)
def text(txt, size, mt, m, font=None):                       # text čitateľný zo strany -Y miestnej sústavy
    cu = bpy.data.curves.new('text', 'FONT'); cu.body = txt; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.font = font or FONT; cu.extrude = 0.0015; cu.materials.append(m)
    o = bpy.data.objects.new('text ' + txt, cu); o.matrix_world = mt @ Matrix.Rotation(math.radians(90), 4, 'X'); C_PHOTO.objects.link(o)
g = GB(); KRIKY = []; TRSY = []
def cabinet(B):                                              # rozvodná skrinka na troch nohách (fotka B/08)
    g.mat_box(B @ TR((0, 0, .03)) @ BX(.62, .4, .06), BETON)
    for x in (-.17, 0, .17): g.mat_box(B @ TR((x, 0, .22)) @ BX(.07, .07, .4), ANTR)
    g.mat_box(B @ TR((0, 0, .76)) @ BX(.5, .2, .72), ANTR); g.mat_box(B @ TR((-.3, 0, 1.0)) @ BX(.14, .17, .2), ANTR); g.mat_box(B @ TR((0, 0, 1.15)) @ Matrix.Rotation(.06, 4, 'Y') @ BX(.6, .28, .035), ANTR)
    for s_ in (-1, 1):
        for x, z, w, h in ((-.12, .94, .2, .3), (.12, .94, .2, .3), (-.12, .58, .2, .26), (.12, .58, .2, .26)): g.mat_box(B @ TR((x, s_ * .11, z)) @ BX(w, .03, h), ANTR)
def water_post(B):
    g.mat_box(B @ TR((0, 0, .02)) @ BX(.34, .34, .05), BETON); g.mat_box(B @ TR((0, 0, .48)) @ BX(.1, .1, .92), BIELA); g.mat_box(B @ TR((0, 0, .95)) @ BX(.115, .115, .02), ANTR)
    g.cyl(B @ TR((0, -.1, .8)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), .014, .014, .12, 10, MOSADZ); g.cyl(B @ TR((0, -.155, .77)), .012, .012, .07, 10, MOSADZ); g.mat_box(B @ TR((0, -.12, .83)) @ BX(.07, .015, .01), MOSADZ)
def parcel_near(x, y):
    best = None
    for p in D['parcels']:
        if p['t'] not in ('M', 'L', 'XL'): continue
        c = P(p['c']); a_ = math.radians(p['ang']); dx, dy = x - c[0], y - c[1]; u = abs(dx * math.cos(a_) - dy * math.sin(a_)) - p['w'] / S / 2; v = abs(dx * math.sin(a_) + dy * math.cos(a_)) - p['h'] / S / 2; d_ = math.hypot(max(0, u), max(0, v)) + max(min(u, 0), min(v, 0)) * -.02
        if best is None or d_ < best[0]: best = (d_, p['id'])
    return best[1]
def marker(B, x, y):                                         # črepník s kolíkom a modrou tabuľkou (fotky 14, 44)
    pot = rd.choice((TERAK, TERAK, plain('foto modry kvetinac', '#6d93ad', .6))); g.cyl(B @ TR((0, 0, .15)), .12, .165, .3, 20, pot); g.cyl(B @ TR((0, 0, .285)), .178, .178, .05, 20, pot)
    for k_ in range(16): g.ball(B @ TR((rd.uniform(-.1, .1), rd.uniform(-.1, .1), .3)) @ BX(1, 1, .6), rd.uniform(.018, .03), OKRUH, sub=1)
    g.mat_box(B @ TR((0, 0, .52)) @ BX(.035, .02, .5), KOLIK); g.mat_box(B @ TR((0, 0, .83)) @ BX(.27, .012, .36), TABR); g.mat_box(B @ TR((0, 0, .83)) @ BX(.245, .018, .335), TAB)
    t = re.match(r'([A-Z]+)(\d+)', parcel_near(x, y))
    for rot in (0, math.pi):
        F = B @ TR((0, 0, .83)) @ RZ(rot) @ TR((0, -.0105, 0)); text(t.group(1), .13, F @ TR((0, 0, .075)), PISMO); text(t.group(2), .13, F @ TR((0, 0, -.045)), PISMO); text('Pullmann', .03, F @ TR((0, 0, -.135)), PISMO)
def chair(B):
    g.mat_box(B @ TR((0, 0, .45)) @ BX(.46, .44, .03), CIERNA)
    for k_ in range(5): g.mat_box(B @ TR((-.16 + k_ * .08, .235 + .012 * (2 - abs(k_ - 2)), .66)) @ Matrix.Rotation(-.16, 4, 'X') @ BX(.055, .02, .36), CIERNA)
    g.mat_box(B @ TR((0, .272, .85)) @ Matrix.Rotation(-.16, 4, 'X') @ BX(.46, .03, .07), CIERNA)
    for sx in (-1, 1):
        g.mat_box(B @ TR((sx * .24, .03, .65)) @ BX(.04, .42, .025), CIERNA)
        for sy in (-.19, .2): g.cyl(B @ TR((sx * .22, sy, .32)), .013, .018, .64, 8, CIERNA)
def table_set(B):
    for k_ in range(5): g.mat_box(B @ TR((0, -.3 + k_ * .15, .745)) @ BX(1.25, .145, .035), DUB)
    for sx in (-.56, .56):
        for sy in (-.31, .31): g.mat_box(B @ TR((sx, sy, .36)) @ BX(.05, .05, .72), CIERNA)
    g.mat_box(B @ TR((0, 0, .7)) @ BX(1.12, .62, .04), CIERNA)
    for x in (-.31, .31):
        for s_ in (1, -1): chair(B @ TR((x + rd.uniform(-.03, .03), s_ * rd.uniform(.58, .7), 0)) @ RZ((0 if s_ > 0 else math.pi) + rd.uniform(-.14, .14)))
def picnic(B):
    for k_ in range(5): g.mat_box(B @ TR((0, -.3 + k_ * .15, .76)) @ BX(1.7, .14, .04), PIKNIK)
    for s_ in (-1, 1):
        for q in (0, .15): g.mat_box(B @ TR((0, s_ * (.68 + q), .45)) @ BX(1.7, .14, .04), PIKNIK)
    for sx in (-.6, .6):
        g.mat_box(B @ TR((sx, 0, .42)) @ BX(.05, 1.6, .09), PIKNIK)
        for s_ in (-1, 1): g.mat_box(B @ TR((sx, s_ * .42, .38)) @ Matrix.Rotation(s_ * .42, 4, 'X') @ BX(.05, .09, .84), PIKNIK)
def lounger(B):                                              # biele plastové lehátko s béžovými lamelami (fotka 41)
    for s_ in (-1, 1):
        g.mat_box(B @ TR((.3, s_ * .3, .3)) @ BX(1.3, .05, .07), PLAST); g.mat_box(B @ TR((-.6, s_ * .3, .5)) @ Matrix.Rotation(.62, 4, 'Y') @ BX(.72, .05, .07), PLAST)
        for x in (-.2, .8): g.mat_box(B @ TR((x, s_ * .3, .15)) @ BX(.07, .05, .3), PLAST)
        g.mat_box(B @ TR((-.25, s_ * .31, .5)) @ BX(.4, .05, .03), PLAST)
    for k_ in range(11): g.mat_box(B @ TR((-.26 + k_ * .112, 0, .33)) @ BX(.095, .56, .02), LATKA)
    for k_ in range(6): t = k_ * .11 + .08; g.mat_box(B @ TR((-.33 - t * math.cos(.62), 0, .345 + t * math.sin(.62))) @ Matrix.Rotation(.62, 4, 'Y') @ BX(.095, .56, .02), LATKA)
def parasol(B, w=3.4, zc=2.35):
    for sx in (-.26, .26):
        for sy in (-.26, .26): g.mat_box(B @ TR((sx, sy, .04)) @ BX(.5, .5, .07), BETON)
    g.cyl(B @ TR((0, 0, 1.45)), .035, .035, 2.9, 14, DUB); e = w / 2; top = B @ Vector((0, 0, zc + .62)); cr = [B @ Vector(v) for v in ((-e, -e, zc), (e, -e, zc), (e, e, zc), (-e, e, zc))]
    for k_ in range(4):
        a_, b_ = cr[k_], cr[(k_ + 1) % 4]; g.quad([a_, b_, top], PLATNO); dn = Vector((0, 0, -.2)); g.quad([a_, b_, b_ + dn, a_ + dn], PLATNO)
        for tgt in (a_, (a_ + b_) / 2): d_ = tgt - top; g.cyl(TR((tgt + top) / 2 - Vector((0, 0, .03))) @ d_.to_track_quat('Z', 'Y').to_matrix().to_4x4(), .011, .011, d_.length, 6, DUB)
def spiky(B, pot):                                           # žltý črepník s bordovou dracénou (fotky 12, 41)
    g.cyl(B @ TR((0, 0, .26)), .17, .26, .52, 24, pot); g.cyl(B @ TR((0, 0, .5)), .275, .275, .05, 24, pot); g.cyl(B @ TR((0, 0, .515)), .24, .24, .03, 16, ZEMINA)
    for k_ in range(34):
        an, el, ln = rd.uniform(0, 6.28), rd.uniform(.45, 1.45), rd.uniform(.5, .78); m = BORD if rd.random() < .85 else ZELEN; pv = None
        for q in range(5):
            t = q / 4; rr = ln * t * math.cos(el) * (1 + .25 * t); z = .52 + ln * t * math.sin(el) - .22 * ln * t * t * math.cos(el); wd = .02 * (1 - t) + .003; c_ = Vector((math.cos(an) * rr, math.sin(an) * rr, z)); s_ = Vector((-math.sin(an), math.cos(an), 0)) * wd
            if pv: g.quad([B @ pv[0], B @ pv[1], B @ (c_ + s_), B @ (c_ - s_)], m)
            pv = (c_ - s_, c_ + s_)
def pot_tree(B, pot, w=.26):
    g.cyl(B @ TR((0, 0, .27)), w * .68, w, .54, 24, pot); g.cyl(B @ TR((0, 0, .52)), w * 1.06, w * 1.06, .05, 24, pot); g.cyl(B @ TR((0, 0, .95)), .022, .014, .9, 8, KORA); KRIKY.append((B @ TR((0, 0, 1.45)), .3, 1.1, 'g'))
def cobbles(B, w, h, d_):                                    # múrik z okruhliakov (fotka 20)
    g.mat_box(B @ TR((0, 0, h / 2)) @ BX(w - .04, d_ - .04, h), plain('foto malta', '#8f877a', .95))
    for face in (0, 1, 2, 3):
        ln = w if face < 2 else d_; n_ = max(2, int(ln / .105)); m_ = int(h / .095)
        for a_ in range(n_):
            for b_ in range(m_):
                u = -ln / 2 + (a_ + .5 + (b_ % 2) * .4 - .2) * ln / n_; z = (b_ + .5) * h / m_; rr = rd.uniform(.045, .062); o_ = (d_ if face < 2 else w) / 2 - .02; pos = (u, o_ * (1 if face == 0 else -1), z) if face < 2 else (o_ * (1 if face == 2 else -1), u, z)
                g.ball(B @ TR(pos) @ BX(*(rd.uniform(.8, 1.25) for _ in range(3))), rr, rd.choice(KAMENE), sub=2)
def stone_bench(B):
    cobbles(B, 1.15, .42, .5)
    for k_ in range(9): g.mat_box(B @ TR((-.52 + k_ * .13, 0, .45)) @ BX(.115, .56, .04), LAVICA)
def planter(B, w, h, d_):
    n_ = max(3, round(h / .14)); hh = h / n_
    for k_ in range(n_):
        for s_ in (-1, 1): g.mat_box(B @ TR((0, s_ * d_ / 2, (k_ + .5) * hh)) @ BX(w, .03, hh - .008), HRIADKA); g.mat_box(B @ TR((s_ * w / 2, 0, (k_ + .5) * hh)) @ BX(.03, d_, hh - .008), HRIADKA)
    g.mat_box(B @ TR((0, 0, h - .05)) @ BX(w - .03, d_ - .03, .04), ZEMINA)
    for k_ in range(int(w * 3.2)): q = B @ TR((rd.uniform(-w / 2 + .15, w / 2 - .15), rd.uniform(-.2, .2) * d_, h)); KRIKY.append((q @ TR((0, 0, .14)), rd.uniform(.13, .24), 1.1, 'g')) if rd.random() < .5 else TRSY.append((q, .3, rd.uniform(.45, .75), rd.choice('gs')))
LAMPA = plain('foto lampa sklo', '#f3f1e6', .25)
def tube(pts, r, m, seg=12):                                  # rúrka po bodoch
    for a_, b_ in zip(pts, pts[1:]):
        a_, b_ = Vector(a_), Vector(b_); d_ = b_ - a_; g.cyl(TR((a_ + b_) / 2) @ d_.to_track_quat('Z', 'Y').to_matrix().to_4x4(), r, r, d_.length + r * .5, seg, m)
BIELY = pbr('foto pätka lampy', 'beton', 1.2, color='#e4e5e2', keep=.1, box=True, vary=.05)
def lamp(B):                                                 # biela kužeľová pätka, betónový stĺp, tmavá lampášová hlava (A/10, B/03)
    HL = plain('foto hlava lampy', '#3d4346', .45, .4); W_ = lambda x, y, z: B @ Vector((x, y, z))
    g.cyl(B @ TR((0, 0, .03)), .3, .28, .06, 24, BETON); g.cyl(B @ TR((0, 0, .68)), .235, .155, 1.25, 24, BIELY); g.cyl(B @ TR((0, 0, 1.35)), .155, .075, .1, 24, BIELY); g.cyl(B @ TR((0, 0, 2.6)), .066, .052, 2.5, 18, BETON)
    g.cyl(B @ TR((0, 0, 3.9)), .05, .075, .12, 18, HL); g.cyl(B @ TR((0, 0, 4.34)), .235, .24, .05, 32, HL); g.cyl(B @ TR((0, 0, 4.38)), .24, .12, .04, 32, HL); g.cyl(B @ TR((0, 0, 4.305)), .19, .19, .02, 32, LAMPA)
    for k_ in range(4): a_ = k_ * math.pi / 2 + .4; tube([W_(math.cos(a_) * .05, math.sin(a_) * .05, 3.92), W_(math.cos(a_) * .14, math.sin(a_) * .14, 4.1), W_(math.cos(a_) * .22, math.sin(a_) * .22, 4.33)], .014, HL, 8)
VEZA = pbr('foto drevo veza', 'drevo', 1.2, color='#4a342a', keep=.2, box=True, vary=.1)
def tower(B):                                                # drevená veža so strieškou, lezeckou stenou a šmykľavkou (A/11)
    q = .66; W_ = lambda x, y, z: B @ Vector((x, y, z))
    for sx in (-1, 1):
        for sy in (-1, 1): g.mat_box(B @ TR((sx * q, sy * q, 1.28)) @ BX(.11, .11, 2.56), VEZA)
        for a_, b_ in ((-1, 1), (1, -1)): tube([W_(sx * q, a_ * q, .12), W_(sx * q, b_ * q, 1.1)], .038, VEZA, 6)      # zavetrenie do kríža
        g.mat_box(B @ TR((sx * q, 0, 1.2)) @ BX(.05, 1.4, .14), VEZA); g.mat_box(B @ TR((sx * q, 0, 1.92)) @ BX(.05, 1.4, .09), VEZA)
        for k_ in range(9): g.mat_box(B @ TR((sx * (q + .03), -.56 + k_ * .14, 1.57)) @ BX(.022, .12, .72), VEZA)
        g.mat_box(B @ TR((0, sx * q, 2.5)) @ BX(1.5, .07, .12), VEZA)
        g.mat_box(B @ TR((0, sx * .44, 2.82)) @ Matrix.Rotation(-sx * .62, 4, 'X') @ BX(1.75, 1.1, .03), VEZA)          # strieška dolu od hrebeňa
        for k_ in range(6): g.mat_box(B @ TR((0, sx * .44, 2.82)) @ Matrix.Rotation(-sx * .62, 4, 'X') @ TR((0, -.46 + k_ * .184, .022)) @ BX(1.77, .17, .016), VEZA)
    for k_ in range(9): g.mat_box(B @ TR((-.56 + k_ * .14, 0, 1.26)) @ BX(.13, 1.36, .035), VEZA)
    L_ = B @ TR((0, -1.0, .62)) @ Matrix.Rotation(-.47, 4, 'X'); g.mat_box(L_ @ BX(.8, .04, 1.42), plain('foto lezecka stena', '#2d2f33', .6))
    for x, z, c_ in ((-.25, -.45, '#c9705a'), (.2, -.2, '#b9b6ad'), (-.1, .08, '#c9705a'), (.24, .3, '#8aa0a8'), (-.24, .45, '#b9b6ad')): g.ball(L_ @ TR((x, -.04, z)) @ BX(1, .6, 1), .055, plain('foto chyt ' + c_, c_, .6), sub=2)
    SM = plain('foto smyklavka', '#e8d02e', .3); sl = [(.66, 1.27), (1.0, 1.14), (2.35, .34), (2.9, .22)]
    for (y0, z0), (y1, z1) in zip(sl, sl[1:]):
        an = math.atan2(z1 - z0, y1 - y0); ln = math.hypot(y1 - y0, z1 - z0) + .02; M = B @ TR((.2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Rotation(an, 4, 'X'); g.mat_box(M @ BX(.46, ln, .025), SM)
        for sx in (-1, 1): g.mat_box(M @ TR((sx * .24, 0, .07)) @ BX(.03, ln, .16), SM)
def swing(B):                                                # modrá hojdačka: dve áčka a nosník (A/11)
    MH = plain('foto hojdacka', '#2f66b8', .4, .1); W_ = lambda x, y, z: B @ Vector((x, y, z)); RET = plain('foto retaz', '#8f9496', .4, .8); tube([W_(-1.65, 0, 2.25), W_(1.65, 0, 2.25)], .05, MH)
    for sx in (-1, 1):
        for sy in (-1, 1): tube([W_(sx * 1.72, sy * .62, 0), W_(sx * 1.62, 0, 2.27)], .045, MH)
    for x0 in (-.72, .72):
        for q in (-.23, .23): tube([W_(x0 + q, 0, 2.22), W_(x0 + q, .03, .5)], .009, RET, 6)
        tube([W_(x0 - .23, .03, .5), W_(x0 - .1, .03, .42), W_(x0 + .1, .03, .42), W_(x0 + .23, .03, .5)], .02, plain('foto sedak', '#2c6f74', .6), 8); g.mat_box(B @ TR((x0, .03, .425)) @ BX(.3, .16, .02), plain('foto sedak', '#2c6f74', .6))

import re
SIG = lambda p: ('r', round(p['r'], 2), round(p['h'], 2)) if p.get('r') else ('b', round(p['ball'], 2)) if p.get('ball') else (round(p['w'], 2), round(p['h'], 2), round(p['d'], 2))
for t in D.get('things', []):
    at = P(t['at']); B = TR((at[0], at[1], 0)) @ RZ(-math.radians(t.get('ang', 0))); p0 = t['parts'][0]; s0 = SIG(p0)
    if s0 == (.11, 2.7, .11): tower(B)
    elif s0 == (2.7, .09, .09): swing(B)
    elif s0 == (.5, .1, .34): cabinet(B)
    elif s0 == (.3, .04, .3): water_post(B)
    elif s0 == ('r', .13, .26): marker(B, *at)
    elif s0 == (1.2, .05, .75): table_set(B)
    elif s0 == (1.2, .05, .7): picnic(B)
    elif s0 == (1.25, .07, .62): lounger(B)
    elif s0 == ('r', .3, .08): parasol(B)
    elif s0 == ('r', .24, .5): spiky(B, ZLTA if p0['c'] == '#e3c229' else SEDA)
    elif s0 in (('r', .24, .55), ('r', .26, .45)): pot_tree(B, ZLTA if p0['c'] == '#e3c229' else TERAK)
    elif s0 == (1.15, .42, .5): stone_bench(B)
    elif s0 == (1.8, .95, .9): cobbles(B, 1.8, .92, .9); g.mat_box(B @ TR((0, 0, .95)) @ BX(2.0, 1.05, .06), MRAMOR)
    elif s0 in ((2.4, .4, .7), (2.0, .4, .7), (1.4, .55, .9)): planter(B, *s0)
    elif s0 == (.45, .9, .45):
        for p in t['parts']: g.mat_box(B @ TR((0, 0, p['y'] + (.15 if p is p0 else .55))) @ BX(p['w'] * 1.35, p['d'] * 1.35, p['h'] * (1.6 if p is p0 else 1)), KOMIN if p is p0 else BETON)
    else:
        for p in t['parts']:
            L_ = B @ TR((p.get('x', 0), -p.get('z', 0), p.get('y', 0))); r3 = Euler((p.get('rx', 0), -p.get('rz', 0), p.get('ry', 0)), 'XYZ').to_matrix().to_4x4()
            if p.get('ball'):
                if p['ball'] < .1: g.ball(L_, p['ball'], LAMPA, sub=2)
                else: KRIKY.append((L_, p['ball'], p.get('sy', 1), 'g'))
                continue
            m = part_mat(p.get('c', '#888888'), p.get('bulb'))
            if p.get('r'): g.cyl(L_ @ r3, p['r'], p.get('r2', p['r']), p['h'], max(14, p.get('seg', 8) * 2), m)
            else: g.mat_box(L_ @ r3 @ BX(p['w'], p['d'], p['h']), m)
def lamp2(B, base):                                          # plochý tanier: na lúke s betónovou pätkou (B/51), pri lávkach len tenký stĺp (B/41, B/50)
    KS = plain('foto stlp lampy', '#8d9496', .45, .5); TA = plain('foto tanier lampy', '#a4a7a3', .5, .3)      # svetlý hliník (B/22, B/25); tmavší tanier vyšiel v tieni líp zhora ako čierna diera (e-0)
    if base: g.cyl(B @ TR((0, 0, .5)), .2, .12, 1.0, 20, BETON)
    g.cyl(B @ TR((0, 0, 2.1)), .045, .035, 4.2, 14, KS); g.cyl(B @ TR((0, 0, 4.22)), .12, .22, .12, 28, LAMPA); g.cyl(B @ TR((0, 0, 4.33)), .3, .27, .1, 32, TA)
KUZEL = [(1976, 1494), (2091, 1670), (2200, 1898), (2284, 2084), (2358, 2286)]; TENKE = [(2283.7, 1537.2), (2450.5, 1921.6), (2604.6, 2187.5)]
near_ = lambda l, Q: any(math.hypot(l[0] - q[0], l[1] - q[1]) < 8 for q in Q)
for l in D.get('lamps', []):
    if near_(l, KUZEL): lamp(TR((*P(l), 0)) @ BX(.95, .95, .9))
    else: lamp2(TR((*P(l), 0)), not near_(l, TENKE))
for kx_, ky_ in KRAJE if O['h'] < 15 else ():                # roztrúsené kamienky na okraji štrku, len blízko kamery
    if math.hypot(kx_ - CAMXY[0], ky_ - CAMXY[1]) > 16: continue
    for _ in range(16): r_ = rd.uniform(.007, .019); g.ball(TR((kx_ + rd.gauss(0, .1), ky_ + rd.gauss(0, .1), r_ * .5)) @ RZ(rd.uniform(0, 3)) @ BX(rd.uniform(1, 1.6), 1, .7), r_, STRK, sub=1)
# ohnisko: misa a trám so žiarovkami (fotky 20, 74)
fx, fy = P((2126, 1268)); g.cyl(TR((fx, fy, .12)), .34, .22, .24, 24, BETON); g.cyl(TR((fx, fy, .34)), .34, .58, .2, 32, plain('foto misa', '#6f6d68', .7)); g.cyl(TR((fx, fy, .43)), .5, .5, .03, 24, plain('foto popol', '#2a2826', .95))
PT = [Vector((*P(q), 0)) for q in ((2076, 1308), (2124, 1324), (2174, 1310))]; TRAM = WOOD('#6b4128')
for q in PT: g.mat_box(TR(q + Vector((0, 0, 1.3))) @ BX(.14, .14, 2.6), TRAM)
for a_, b_ in zip(PT, PT[1:]):
    d_ = b_ - a_; g.mat_box(TR((a_ + b_) / 2 + Vector((0, 0, 2.66))) @ RZ(math.atan2(d_.y, d_.x)) @ BX(d_.length + .2, .12, .16), TRAM)
    for k_ in range(9): g.ball(TR(a_ + d_ * ((k_ + .5) / 9) + Vector((0, 0, 2.48 - .06 * math.sin(k_ * 2.1)))), .04, LAMPA, sub=2)
# obrubníky pozdĺž asfaltu (nie cez križovatky) a priechod pri sprchách (fotky 55, 58)
HARDP = [[P(p) for p in a['pts']] for a in D.get('areas', [])]; RD = [([P(p) for p in r['pts']], r['w'] / S / 2, r) for r in D.get('roads', [])]
def near_line(pt, pts):
    return min(((Vector(pt) - (Vector(a_) + (Vector(b_) - Vector(a_)) * min(1, max(0, (Vector(pt) - Vector(a_)).dot(Vector(b_) - Vector(a_)) / max(1e-6, (Vector(b_) - Vector(a_)).length_squared))))).length for a_, b_ in zip(pts, pts[1:])), default=99)
for pts, hw, r in RD:
    if r['kind'] != 'asphalt': continue
    for a_, b_ in zip(pts, pts[1:]):
        a_, b_ = Vector(a_), Vector(b_); d_ = b_ - a_; n_ = max(1, int(d_.length / .5)); u = d_.normalized(); nr = Vector((-u.y, u.x))
        for k_ in range(n_):
            for s_ in (-1, 1):
                q = a_ + d_ * ((k_ + .5) / n_) + nr * s_ * (hw + .05)
                if any(in_poly(q, h_) for h_ in HARDP) or any(near_line(q, p2) < w2 for p2, w2, r2 in RD if r2 is not r): continue
                g.box(q, d_.length / n_ * .985, .1, 0, .13, math.atan2(u.y, u.x), BETON)
# parčík: šľapáky, priechody a záhony sú v camp.json podľa A/12, B/49; lavičky a piknikové stoly z júnového dronu tam už nie sú (rozhodnutie 15. 12. 2026)
for w_ in D.get('water', []):
    q_ = [Vector(P(p)) for p in w_['pts']]
    for a_, b_ in zip(q_, q_[1:]):
        d_ = b_ - a_; u_ = d_.normalized(); n_ = Vector((-u_.y, u_.x))
        for k_ in range(int(d_.length / .8)):
            for sg in (-1, 1):
                if rd.random() < .22: continue
                c_ = a_ + u_ * (k_ + rd.random()) * .8 + n_ * sg * rd.uniform(2.3, 4.2); z_ = z_at(c_.x, c_.y)
                if z_ > -.12 or any(((c_ - Vector(P(bx['c']))).length < max(4.2, bx['w'] / S / 2 + 1.2) and abs((c_ - Vector(P(bx['c']))).dot(Vector((-math.sin(qa_ := -math.radians(bx['ang'])), math.cos(qa_))))) < bx['d'] / S / 2 + 1.3) for bx in D.get('boxes', [])): continue
                (KRIKY.append((TR((c_.x, c_.y, rd.uniform(.1, .45))), rd.uniform(.45, 1.0), rd.uniform(.8, 1.3), 'g')) if rd.random() < .5 else TRSY.append((TR((c_.x, c_.y, z_)), rd.uniform(.5, .8), rd.uniform(.7, 1.2), 'g')))
# kríky trávy a balvany pri potoku (B/11, B/12), zrezané kmene pri ihrisku (A/08, B/06), borovica pri bazéne (B/04, B/61)
for q in ((2176, 1392), (2168, 1388), (2256, 1394), (2266, 1390), (2300, 1400), (2312, 1397)): TRSY.append((TR((*P(q), 0)), .9, 1.7, 'p'))
for k_ in range(22): q = P((rd.uniform(2184, 2248), rd.uniform(1384, 1392))); g.ball(TR((*q, .08)) @ RZ(rd.uniform(0, 3)) @ BX(rd.uniform(.8, 1.5), 1, .7), rd.uniform(.14, .28), rd.choice(KAMENE), sub=2)
# stojany: 10 km/h, sprchy, krieda pri reštaurácii (A/10, B/40, B/57)
def aboard(x, y, rot, lines, bg):
    B = TR((x, y, 0)) @ RZ(rot); g.mat_box(B @ TR((0, 0, .68)) @ Matrix.Rotation(.08, 4, 'X') @ BX(.62, .03, 1.0), plain('foto stojan ' + bg, bg, .5))
    for q in (-.26, .26): g.mat_box(B @ TR((q, 0, .1)) @ BX(.04, .4, .04), CIERNA)
    for (t, sz, z) in lines: text(t, sz, B @ TR((0, -.03 + (z - .68) * -.08, z)), PISMO)
aboard(*P((2214, 1712)), math.radians(-32), (('VONKAJŠIE', .075, .78), ('SPRCHY', .075, .68)), '#5f7f70'); aboard(*P((1688, 1540)), math.radians(60), (('menu', .12, .9),), '#1c1c1c')
def mural_mat():                                             # plachta s lesom v hmle na zadnej stene spŕch (B/43, B/47)
    m = plain('foto plachta', '#b59a6c', .7); N = m.node_tree.nodes; L = m.node_tree.links; tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.3; nz.inputs['Detail'].default_value = 8; L.new(tc.outputs['Object'], nz.inputs['Vector'])
    mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY_ADD'; mu.inputs[1].default_value = .42; mu.inputs[2].default_value = -.35; L.new(sp.outputs[2], mu.inputs[0]); ad = N.new('ShaderNodeMath'); ad.operation = 'ADD'; L.new(mu.outputs[0], ad.inputs[0]); L.new(nz.outputs['Fac'], ad.inputs[1])
    cr = N.new('ShaderNodeValToRGB'); L.new(ad.outputs[0], cr.inputs[0]); e = cr.color_ramp.elements; e[0].position = .3; e[0].color = (*lin('#4a3524'), 1); e[1].position = 1.0; e[1].color = (*lin('#c9d2cf'), 1); q = e.new(.5); q.color = (*lin('#9a6a33'), 1); q = e.new(.72); q.color = (*lin('#cdb486'), 1)
    L.new(cr.outputs[0], N['Principled BSDF'].inputs['Base Color']); return m
MURAL = mural_mat()
# tabule: okrúhle logo reštaurácie, tehlové steny s nápisom, smerovky (fotky 18, 21, 46)
for s_ in D.get('signs', []):
    c = P(s_['c']); B = TR((*c, 0)) @ RZ(-math.radians(s_.get('ang', 0))); w, h, y0 = s_['w'], s_['h'], s_.get('y', 0 if s_['kind'] == 'wall' else 1.6); bg = plain('foto tabula', s_.get('bg', '#24402f'), .5)
    if s_['kind'] == 'wall':
        if s_.get('round', True): g.mat_box(B @ TR((0, 0, (h - w / 2) / 2)) @ BX(w, .4, h - w / 2), TEHLA); g.cyl(B @ TR((0, 0, h - w / 2)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), w / 2, w / 2, .4, 40, TEHLA)
        else: g.mat_box(B @ TR((0, 0, h / 2)) @ BX(w, .4, h), TEHLA); g.mat_box(B @ TR((0, 0, h + .03)) @ BX(w + .06, .46, .06), BETON); g.mat_box(B @ TR((0, .03, h / 2 - .01)) @ BX(w + .03, .4, h), WALL('#e6e3dc'))
        for rot in ((0, math.pi) if s_.get('round', True) else (0,)):
            F = B @ RZ(rot) @ TR((0, -.225, h * .58)); R_ = min(.62, w * .34); g.cyl(F @ Matrix.Rotation(math.pi / 2, 4, 'X'), R_, R_, .02, 48, plain('foto sklo logo', '#dfe6e4', .12)); text('Pullmann', R_ * .4, F @ TR((0, -.013, .03)), CIERNA); text('CAMPING · PIEŠŤANY', R_ * .13, F @ TR((0, -.013, -R_ * .32)), CIERNA)
    elif s_['title'] == 'NA PANVICI' and h > 1.5:
        for rot in (0, math.pi):
            F = B @ RZ(rot) @ TR((0, -.05, y0 + h / 2)); g.cyl(F @ Matrix.Rotation(math.pi / 2, 4, 'X'), h / 2, h / 2, .04, 64, bg); text('NA PANVICI', .25, F @ TR((0, -.024, -.22)), PISMO); text('pivo & grill', .13, F @ TR((0, -.024, -.48)), PISMO, FONT2)
            g.mat_box(F @ TR((-.02, -.024, .1)) @ BX(.62, .006, .05), PISMO); g.mat_box(F @ TR((.42, -.024, .18)) @ Matrix.Rotation(-.35, 4, 'Y') @ BX(.4, .006, .035), PISMO)
            for q in (-.17, -.02, .13): text('S', .24, F @ TR((q, -.024, .34)), PISMO, FONT2)
    elif s_['title'] == '10':
        for sg in (-1, 1):
            F = B @ RZ(0 if sg < 0 else math.pi) @ TR((0, -.17, .5)) @ Matrix.Rotation(-.17, 4, 'X'); g.mat_box(F @ BX(.6, .025, 1.0), plain('foto stojan zeleny', '#2c4a40', .5)); g.mat_box(F @ TR((0, -.004, -.4)) @ BX(.6, .025, .2), plain('foto stojan zlty', '#c9d632', .5))
            R9 = Matrix.Rotation(math.pi / 2, 4, 'X')
            for r_, dy, m_ in ((.235, -.016, CIERNA), (.228, -.019, PAINT), (.205, -.022, plain('foto kruh cerveny', '#b5303a', .5)), (.192, -.025, PAINT)): g.cyl(F @ TR((0, dy, .0)) @ R9, r_, r_, .008, 48, m_)
            text('10', .25, F @ TR((0, -.031, .045)), CIERNA); text('km/h', .085, F @ TR((0, -.031, -.11)), CIERNA); text('CAMPING', .085, F @ TR((0, -.016, .41)), PISMO); text('PULLMANN', .085, F @ TR((0, -.016, .31)), PISMO); text('POZOR DETI !', .075, F @ TR((0, -.019, -.4)), CIERNA)
    elif s_.get('style') == 'mural': g.mat_box(B @ TR((0, 0, y0 + h / 2)) @ BX(w, .05, h), MURAL)
    else:
        g.mat_box(B @ TR((0, 0, y0 + h / 2)) @ BX(w, .04, h), bg)
        if s_['kind'] == 'board':
            for q in (-1, 1): g.mat_box(B @ TR((q * (w / 2 - .06), .04, (y0 + h) / 2)) @ BX(.06, .05, y0 + h), ANTR)
        for rot in (0, math.pi):
            F = B @ RZ(rot) @ TR((0, -.022, y0 + h / 2)); sz = min(h * .42, w / max(3, len(s_['title'])) * 1.5); text(s_['title'], sz, F @ TR((0, 0, h * .14 if s_.get('sub') else 0)), PISMO)
            if s_.get('sub'): text(s_['sub'], min(h * .16, w / len(s_['sub']) * 1.6), F @ TR((0, 0, -h * .24)), PISMO, FONT2)
# ---- športoviská (B/14, B/15)
def ar(n): return next(a for a in D['areas'] if a['name'] == n)
def mid_of(n): q = [P(p) for p in ar(n)['pts']]; return sum(v[0] for v in q) / len(q), sum(v[1] for v in q) / len(q)
def edge_of(n, m, w=.08, h=.07):
    q = [Vector(P(p)) for p in ar(n)['pts']]
    for a_, b_ in zip(q, q[1:] + q[:1]): d_ = b_ - a_; g.box((a_ + b_) / 2, d_.length + w, w, 0, h, math.atan2(d_.y, d_.x), m)
for n_, m_ in (('Petang', pbr('foto petang', 'strk', .5, color='#d6d3ca', keep=.1, normal=.5, vary=.06)), ('Workoutové ihrisko', OKRUHLIAKY)):
    o_ = bpy.data.objects.get('plocha ' + n_)
    if o_:
        for sl in o_.material_slots: sl.material = m_
edge_of('Petang', BETON); edge_of('Workoutové ihrisko', plain('foto obruba guma', '#2c2d2e', .8), .05, .08)
for k_ in range(9):
    for j_ in range(2): x, y = P((2228 + (k_ + .5) * 37 / 9, 1309 + j_ * 4.2)); g.box((x, y), .39, .39, 0, .05, 0, plain('foto tmava dlazdica', '#6d675f', .85))
MODRA = plain('foto modra rurka', '#1f4f9e', .4, .2); STOL = plain('foto stol pingpong', '#2a5db0', .45); cx_, cy_ = mid_of('Ping-pong'); B = TR((cx_, cy_, 0)) @ RZ(math.radians(8))
g.mat_box(B @ TR((0, 0, .745)) @ BX(2.74, 1.525, .03), STOL)
for q in (-1, 1):
    g.mat_box(B @ TR((q * 1.36, 0, .762)) @ BX(.02, 1.525, .002), PAINT); g.mat_box(B @ TR((0, q * .752, .762)) @ BX(2.74, .02, .002), PAINT); g.mat_box(B @ TR((0, 0, .762)) @ BX(2.74, .004, .002), PAINT)
    W_ = lambda x, y, z: B @ Vector((x, y, z)); tube([W_(q * 1.0, -.6, .02), W_(q * .62, -.55, .4), W_(q * .7, -.5, .72)], .03, MODRA); tube([W_(q * 1.0, .6, .02), W_(q * .62, .55, .4), W_(q * .7, .5, .72)], .03, MODRA); tube([W_(q * .62, -.55, .4), W_(q * .62, .55, .4)], .025, MODRA)
tube([B @ Vector((-.62, 0, .4)), B @ Vector((0, 0, .5)), B @ Vector((.62, 0, .4))], .025, MODRA); g.mat_box(B @ TR((0, 0, .84)) @ BX(.012, 1.75, .15), plain('foto siet stol', '#9aa7b5', .5, .5))
LIMET = plain('foto limetkova', '#b9d32f', .4); HRAZ = plain('foto cierna rurka', '#1e2022', .45, .3); wx, wy = mid_of('Workoutové ihrisko')
for q in (-.75, .75): tube([(wx + q, wy - 3.1 + .0, 0), (wx + q, wy - 3.1, 2.9), (wx + q, wy - 2.95, 3.45), (wx + q, wy - 2.6, 3.85), (wx + q, wy - 2.1, 4.02), (wx + q, wy - 1.7, 4.05)], .055, LIMET)
tube([(wx - 1.0, wy - 1.7, 4.05), (wx + 1.0, wy - 1.7, 4.05)], .05, HRAZ); tube([(wx, wy - 1.7, 4.0), (wx + .03, wy - 1.72, 2.2), (wx, wy - 1.7, .5)], .02, HRAZ)
for x, y, h_, m_ in ((-2.1, .4, 1.35, LIMET), (-2.1, 2.2, 1.35, LIMET), (-.6, .6, 2.5, LIMET), (.6, .6, 2.5, HRAZ), (-.6, 3.6, 2.5, HRAZ), (.6, 3.6, 2.5, LIMET), (2.1, 1.0, 2.4, HRAZ), (2.1, 2.6, 2.4, HRAZ)): tube([(wx + x, wy + y, 0), (wx + x, wy + y, h_)], .05, m_)
tube([(wx - 2.1, wy + .4, 1.3), (wx - 2.1, wy + 2.2, 1.3)], .022, LIMET)
for x in (-.6, .6): tube([(wx + x, wy + .6, 2.45), (wx + x, wy + 3.6, 2.45)], .03, LIMET)
for k_ in range(9): tube([(wx - .6, wy + .75 + k_ * .34, 2.45), (wx + .6, wy + .75 + k_ * .34, 2.45)], .016, HRAZ, 8)
for k_ in range(7): tube([(wx + 2.1, wy + 1.0, .3 + k_ * .33), (wx + 2.1, wy + 2.6, .3 + k_ * .33)], .018, HRAZ, 8)
a_, b_ = Vector(P((2112, 2016))), Vector(P((2175, 2157))); d_ = b_ - a_; an_ = math.atan2(d_.y, d_.x); g.box((a_ + b_) / 2, d_.length, .22, 0, .4, an_, BETON); g.box((a_ + b_) / 2, d_.length + .05, .34, .4, .45, an_, WOOD('#6b5140'))
# svetlý štrk medzi cestou a parčíkom (A/10, B/52)
g.quad([(*P(q), .068) for q in reversed(((2300, 2112), (2332, 2100), (2367, 2082), (2387, 2080), (2408, 2118), (2392, 2125), (2347, 2137), (2345, 2147), (2315, 2147)))], pbr('foto svetly strk', 'strk', .8, color='#dad4c6', keep=.15, normal=.9, vary=.08))
# dlhý nízky záhon pred verandou reštaurácie: rad kríkov je v doske z tmavočervených dosiek (B/08, B/57, B/58)
for a_, b_, von_ in (((1657, 1652), (1683.5, 1709.8), 0), ((1688, 1711.4), (1637.8, 1725.7), 0), ((1702, 1553), (1714, 1563), 0)):
    a_, b_ = Vector(P(a_)), Vector(P(b_)); d_ = b_ - a_; n_ = Vector((d_.y, -d_.x)).normalized(); n_ = n_ if (Vector(P((1640, 1680))) - a_).dot(n_) < 0 else -n_; planter(TR((*((a_ + b_) / 2 + n_ * .25 * von_), 0)) @ RZ(math.atan2(d_.y, d_.x)), d_.length, .5, .5)
# prístrešok na odpad medzi servisom a mostíkom (B/50, B/52, 12-46)
a_, b_ = Vector(P((2432, 2165))), Vector(P((2462, 2235))); d_ = b_ - a_; L_ = d_.length; B = TR((*((a_ + b_) / 2), 0)) @ RZ(math.atan2(d_.y, d_.x)); TR_ = WOOD('#8a6a4a')
for k_ in range(4):
    for sy in (-1.1, 1.1): g.mat_box(B @ TR((-L_ / 2 + .1 + k_ * (L_ - .2) / 3, sy, 1.12)) @ BX(.12, .12, 2.24), TR_)
for sy in (-1.1, 1.1): g.mat_box(B @ TR((0, sy, 2.2)) @ BX(L_, .1, .16), TR_)
g.mat_box(B @ TR((0, 0, 2.36)) @ Matrix.Rotation(.06, 4, 'X') @ BX(L_ + .5, 2.9, .07), plain('foto strecha odpad', '#3c3f41', .5, .3)); g.mat_box(B @ TR((0, 0, .03)) @ BX(L_, 2.4, .06), BETON)
for k_, c_ in enumerate(('#b3262a', '#1f55a0', '#2a2c2e', '#2a2c2e', '#2f6b3c')): q = B @ TR((-L_ / 2 + .85 + k_ * 1.35, 0, 0)); m_ = plain('foto kontajner ' + c_, c_, .45); g.mat_box(q @ TR((0, 0, .68)) @ BX(1.15, .9, 1.05), m_); g.mat_box(q @ TR((0, 0, 1.25)) @ Matrix.Rotation(.1, 4, 'X') @ BX(1.22, .98, .08), m_)
# ---- trampolína so sieťou pri ubytovni (B/02, B/42) a sušiak
for o_ in list(bpy.data.objects):
    if o_.type == 'MESH' and any(sl.material and sl.material.name == 'm_tramp' for sl in o_.material_slots): bpy.data.objects.remove(o_, do_unlink=True)
tx, ty = P((2136, 1662)); Rt = 1.75; CI = [(tx + math.cos(a_) * Rt, ty + math.sin(a_) * Rt) for a_ in [k_ * math.pi / 18 for k_ in range(37)]]
g.cyl(TR((tx, ty, .78)), Rt - .28, Rt - .28, .02, 36, plain('foto trampolina', '#17191b', .7)); tube([(x, y, .78) for x, y in CI], .03, ANTR, 8)
for k_ in range(36): a_, b_ = CI[k_], CI[k_ + 1]; f_ = (Rt - .3) / Rt; g.quad([(a_[0], a_[1], .84), (b_[0], b_[1], .84), (tx + (b_[0] - tx) * f_, ty + (b_[1] - ty) * f_, .83), (tx + (a_[0] - tx) * f_, ty + (a_[1] - ty) * f_, .83)], plain('foto okraj trampolina', '#2d7a6d', .6))
SIETK = plain('foto siet', '#1c1f22', .9); Ns = SIETK.node_tree.nodes
if 'sito' not in Ns:
    tr_ = Ns.new('ShaderNodeBsdfTransparent'); mx_ = Ns.new('ShaderNodeMixShader'); mx_.name = 'sito'; mx_.inputs[0].default_value = .34; SIETK.node_tree.links.new(tr_.outputs[0], mx_.inputs[1]); SIETK.node_tree.links.new(Ns['Principled BSDF'].outputs[0], mx_.inputs[2]); SIETK.node_tree.links.new(mx_.outputs[0], next(n for n in Ns if n.type == 'OUTPUT_MATERIAL').inputs['Surface'])
for k_ in range(36): a_, b_ = CI[k_], CI[k_ + 1]; f_ = .84; g.quad([(tx + (a_[0] - tx) * f_, ty + (a_[1] - ty) * f_, .84), (tx + (b_[0] - tx) * f_, ty + (b_[1] - ty) * f_, .84), (tx + (b_[0] - tx) * f_, ty + (b_[1] - ty) * f_, 2.55), (tx + (a_[0] - tx) * f_, ty + (a_[1] - ty) * f_, 2.55)], SIETK)
for k_ in range(8):
    a_ = k_ * math.pi / 4; ux, uy = math.cos(a_), math.sin(a_); tube([(tx + ux * (Rt + .02), ty + uy * (Rt + .02), 0), (tx + ux * (Rt + .12), ty + uy * (Rt + .12), 1.2), (tx + ux * (Rt + .02), ty + uy * (Rt + .02), 2.1), (tx + ux * (Rt * .85), ty + uy * (Rt * .85), 2.6)], .022, HRAZ, 8)
tube([(tx + math.cos(a_) * Rt * .84, ty + math.sin(a_) * Rt * .84, 2.57) for a_ in [k_ * math.pi / 18 for k_ in range(37)]], .015, HRAZ, 6)
sx_, sy_ = P((2112, 1676)); tube([(sx_, sy_, 0), (sx_, sy_, 1.75)], .03, plain('foto susiak', '#8fa0ac', .4, .5))
for a_ in (0, 2.1, 4.2): tube([(sx_, sy_, 1.7), (sx_ + math.cos(a_) * .6, sy_ + math.sin(a_) * .6, 1.9)], .015, plain('foto susiak', '#8fa0ac', .4, .5), 8)
# ---- klenutý priepust na severnom konci potoka (B/45) a tabuľka kanála (B/12)
w0, w1 = Vector(P(D['water'][0]['pts'][0])), Vector(P(D['water'][0]['pts'][1])); ud = (w1 - w0).normalized(); an_ = math.atan2(ud.y, ud.x) + math.pi / 2; B = TR((*(w0 + ud * .35), 0)) @ RZ(an_)
g.mat_box(B @ TR((0, 0, -1.05)) @ BX(4.4, .4, 2.0), BETON); g.mat_box(B @ TR((0, 0, -.02)) @ BX(4.7, .55, .16), BETON)
for sg in (-1, 1): g.cyl(B @ TR((0, sg * .2, -1.45)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), .95, .95, .02, 40, plain('foto priepust tma', '#070808', .95))
x, y = P((2232, 1398)); g.box((x, y), .6, .03, .5, .95, .05, plain('foto tabulka kanal', '#3a3633', .6)); text('RUMPLOVSKÝ KANÁL', .045, TR((x, y - .017, .8)), PISMO)
# ---- zarastené brehy potoka (B/44, B/53, 12-58): vysoká tráva a burina na svahu, voda ostáva viditeľná
MOSTY = [(Vector(P(bx['c'])), -math.radians(bx['ang']), max(bx['w'], bx['d']) / S / 2 + .6, min(bx['w'], bx['d']) / S / 2 + .5, bx['w'] >= bx['d']) for bx in D.get('boxes', []) if bx['name'].startswith(('most', 'lávk'))]
def na_moste(c_):
    for m_, a_, l_, s_, w_ in MOSTY:
        q = c_ - m_; X, Y = q.x * math.cos(a_) + q.y * math.sin(a_), -q.x * math.sin(a_) + q.y * math.cos(a_)
        if abs(X) < (l_ if w_ else s_) and abs(Y) < (s_ if w_ else l_): return True
    return False
for w_ in D.get('water', []):
    q_ = [Vector(P(p)) for p in w_['pts']]
    for a_, b_ in zip(q_, q_[1:]):
        d_ = b_ - a_; u_ = d_.normalized(); n_ = Vector((-u_.y, u_.x))
        for k_ in range(int(d_.length / .55)):
            for sg in (-1, 1):
                for od, do in ((1.9, 2.9), (2.9, 4.4)):
                    c_ = a_ + u_ * (k_ + rd.random()) * .55 + n_ * sg * rd.uniform(od, do)
                    if rd.random() < .25 or na_moste(c_): continue
                    z_ = z_at(c_.x, c_.y)
                    if z_ < -1.75 or z_ > .12: continue
                    TRSY.append((TR((c_.x, c_.y, z_ - .03)), rd.uniform(.35, .7), rd.uniform(.45, .95), 'b' if rd.random() < .8 else 's'))
# ---- levanduľa pri vjazde (A/01), záhon medzi terasou a pergolou reštaurácie (B/56, B/59), vavrínovce pred recepciou (A/03)
LEV_X, LEV_Y = (2428, 2443, 2459, 2484, 2506), (2447, 2471, 2490, 2508, 2517)                 # levandule pozdĺž obrubníka pri vjazde (A/01)
for k_ in range(13): TRSY.append((TR((*P((float(np.interp(k_ / 3, range(5), LEV_X)) + rd.uniform(-1, 1), float(np.interp(k_ / 3, range(5), LEV_Y)))), 0)), .28, .42, 'l'))
def obrys(b):
    c, w, d_, a = footprint(b); return [(c[0] + sx * w / 2 * math.cos(a) - sy * d_ / 2 * math.sin(a), c[1] + sx * w / 2 * math.sin(a) + sy * d_ / 2 * math.cos(a)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
HARDQ = [[P(p) for p in a['pts']] for a in D.get('areas', []) if a.get('pts')] + [obrys(b) for b in D['buildings']]
nz_ = 0
for _ in range(900):
    q = P((rd.uniform(1566, 1626), rd.uniform(1690, 1762)))
    if nz_ >= 26 or any(in_poly(q, h_) for h_ in HARDQ) or any(near_line(q, p2) < w2 + .25 for p2, w2, r2 in RD): continue
    nz_ += 1; TRSY.append((TR((*q, 0)), rd.uniform(.25, .4), rd.uniform(.4, .85), rd.choice('lsgl')))
for q, r_ in (((2349, 2352), .62), ((2355, 2366), .68), ((2362, 2381), .66), ((2369, 2396), .6)): KRIKY.append((TR((*P(q), r_ * .85)), r_, 1.05, 'g'))
# ---- vonkajšie sprchy zo štiepaných tvaroviek (B/39, B/46)
TVAR = brick_mat('foto tvarovky', '#d9d3c4', '#c9c2b1', '#a9a294')
for t_ in D['things']:
    if not any(p.get('c') == '#4d6a5c' for p in t_['parts']): continue
    B = TR((*P(t_['at']), 0)) @ RZ(-math.radians(t_.get('ang', 0)))
    for p in t_['parts']:
        if p.get('c') == '#d8d0bc': g.mat_box(B @ TR((p.get('x', 0), -p.get('z', 0), p['y'])) @ BX(p['w'] + .02, p['d'] + .02, p['h'] + .01), TVAR)
# ---- lavička a čierne kade s trávou pri servise (B/52), červené kríky pri ohnisku (B/13)
LAVS = plain('foto lavicka siva', '#b9c6c8', .5); B = TR((*P((2428, 2060)), 0)) @ RZ(math.radians(-63) + math.pi / 2)
for k_ in range(5): g.mat_box(B @ TR((0, -.2 + k_ * .1, .44)) @ BX(1.7, .08, .03), LAVS)
for k_ in range(5): g.mat_box(B @ TR((0, .27 + k_ * .035, .52 + k_ * .1)) @ Matrix.Rotation(-.33, 4, 'X') @ BX(1.7, .025, .08), LAVS)
for x in (-.65, .65): tube([B @ Vector((x, -.2, 0)), B @ Vector((x, -.18, .42)), B @ Vector((x, .24, .42)), B @ Vector((x, .44, .98))], .02, CIERNA, 8); tube([B @ Vector((x, .24, .42)), B @ Vector((x, .34, 0))], .02, CIERNA, 8)
for q in ((2383, 2082), (2393, 2070), (2374, 2092)): x, y = P(q); g.cyl(TR((x, y, .3)), .24, .33, .6, 26, CIERNA); g.cyl(TR((x, y, .59)), .3, .3, .02, 20, ZEMINA); TRSY.append((TR((x, y, .58)), .32, 1.0, 's'))
for q, col in (((2350, 2098), ZLTA), ((2336, 2072), plain('foto cerveny kvetinac', '#c22f2b', .45))): x, y = P(q); g.cyl(TR((x, y, .3)), .3, .42, .6, 28, col); g.cyl(TR((x, y, .85)), .02, .015, .6, 8, KORA); KRIKY.append((TR((x, y, 1.45)), .5, 1.0, 'r'))
for q, r_ in (((2066, 1276), .9), (((2064, 1296)), .8), ((2070, 1256), .7)): KRIKY.append((TR((*P(q), r_ * .9)), r_, 1.15, 'r'))
# ---- tabuľa Prejazd karavanov na lampe (B/03)
x, y = P((1976, 1494)); B = TR((x, y, 0)) @ RZ(math.radians(35)); g.mat_box(B @ TR((0, -.07, 2.1)) @ BX(.5, .02, .85), plain('foto tabula prejazd', '#5f7384', .5)); text('PREJAZD', .1, B @ TR((0, -.083, 2.36)), PISMO); text('KARAVANOV', .07, B @ TR((0, -.083, 2.24)), PISMO)
# ---- opory mladých stromov: tri kolíky s priečkami (A/08, B/14, B/33)
for t in D.get('saplings', []):
    x, y = P(t[:2]); a0 = rd.uniform(0, 2); K3 = [(x + math.cos(a0 + k_ * 2.094) * .38, y + math.sin(a0 + k_ * 2.094) * .38) for k_ in range(3)]
    for q in K3: g.cyl(TR((*q, .85)), .032, .032, 1.7, 8, KOLIK)
    for a_, b_ in zip(K3, K3[1:] + K3[:1]): tube([(*a_, 1.58), (*b_, 1.58)], .022, KOLIK, 6)
# ---- trsy okrasnej trávy zo stebiel (B/04, B/11, B/39, B/52); s = slama, g = zelená, p = pampová s metlinami
TRAVA = {'b': plain('foto steblo breh', '#5f7f38', .7), 'l': plain('foto steblo levandula', '#7f74a0', .8), 'g': plain('foto steblo zelene', '#6f9040', .6), 's': plain('foto steblo slama', '#b9a468', .7), 'p': plain('foto steblo pampa', '#86a052', .6)}; METLA = plain('foto metlina', '#e8dcc2', .9)
KRASA_KRIKY = not (KRASA_BEZ & {'kriky', 'vsetko'}) and (not KRASA_LEN or 'kriky' in KRASA_LEN) and slug == 'pullmann' and os.path.exists(os.path.join(HERE, 'krasa', 'kriky.py'))
if not KRASA_KRIKY:
    for (mt, rad, hh, kd) in TRSY:
        for k_ in range({'p': 170, 'b': 34, 'l': 60}.get(kd, 70)):
            an, ln = rd.uniform(0, 6.283), hh * rd.uniform(.7, 1.05); r0 = rad * .35 * math.sqrt(rd.random()); sp = rad * rd.uniform(.3, 1.25); pv = None; m_ = TRAVA[kd]
            for q in range(5):
                t = q / 4; rr = r0 + sp * t ** 1.8; z = ln * (t - .28 * t ** 3); wd = {'p': .007, 'b': .011, 'l': .006}.get(kd, .0045) * (1 - t * .85); c_ = Vector((math.cos(an) * rr, math.sin(an) * rr, z)); sv = Vector((-math.sin(an), math.cos(an), 0)) * wd
                if pv: g.quad([mt @ pv[0], mt @ pv[1], mt @ (c_ + sv), mt @ (c_ - sv)], m_)
                pv = (c_ - sv, c_ + sv)
        if kd == 'p':
            for k_ in range(9): an = rd.uniform(0, 6.283); q = Vector((math.cos(an) * rad * .45, math.sin(an) * rad * .45, hh * rd.uniform(1.1, 1.3))); tube([mt @ Vector((0, 0, .2)), mt @ q], .006, TRAVA['s'], 5); g.ball(mt @ TR(q) @ BX(.07, .07, .26), 1.0, METLA, sub=2)
PLECH = plain('foto trapezovy plech', '#4b5158', .45, .4); PANEL = plain('foto panel cesta', '#8b949a', .7)
for hg in D.get('hedges', []):
    if hg['name'] != 'severný plot' and hg.get('mat') in (None, 'hedge'): continue
    m = PLECH if hg['name'] == 'severný plot' else PANEL; pts = [Vector(P(p)) for p in hg['pts']]; h = hg.get('h', 1.9)
    for a_, b_ in zip(pts, pts[1:]):
        d_ = b_ - a_; an = math.atan2(d_.y, d_.x); g.box((a_ + b_) / 2, d_.length, .02, .05, h, an, m)
        if m is PLECH:
            for k_ in range(int(d_.length / .2)): g.box(a_ + d_ * ((k_ + .5) * .2 / d_.length), .1, .07, .05, h, an, m)
veci = g.obj('veci podla fotiek', C_PHOTO); bv = veci.modifiers.new('hrany', 'BEVEL'); bv.width = .004; bv.segments = 1; bv.limit_method = 'ANGLE'
print('[foto] veci podľa fotiek %.0f s' % (time.time() - T0))

# ================================================================ kríky: vavrínovec medzi parcelami, červená fotínia, žltý vtáčí zob (fotky 36, 45, 72)
def is_far(x, y, lim=30.0): return O['h'] >= 15 or math.hypot(x - CAMXY[0], y - CAMXY[1]) > lim * BL
if not krasa('kriky'):                                           # krasa/kriky.py kreslí KRIKY, D['shrubs'], D['hedges'] a TRSY namiesto tohto bloku
    LISTY = {k_: (bunches('listy kriku ' + k_, leaf_mat('foto list krik ' + k_, c_), 12, .05, .085), bunches('listy kriku d ' + k_, leaf_mat('foto list krik ' + k_, c_), 9, .11, .17, fold=False)) for k_, c_ in (('g', '#4f7d30'), ('r', '#8f4630'), ('y', '#c6c440'))}
    for s_ in D.get('shrubs', []): x, y = P(s_[:2]); r = s_[2] / S; KRIKY.append((TR((x, y, r * .95)), r, 1.3, s_[3] if len(s_) > 3 else 'g'))
    JADRO = {'g': '#14240e', 'r': '#28100e', 'y': '#3a3d18'}
    GK = {(k_, f_): GB() for k_ in 'gry' for f_ in (False, True)}
    for (mt, rad, sy, cc) in KRIKY: cc = cc if cc in LISTY else 'g'; q = mt.to_translation(); mt = TR((0, 0, min(0, z_at(q.x, q.y)))) @ mt; GK[(cc, is_far(q.x, q.y))].ball(mt @ BX(rad * .82, rad * .82, rad * sy * .9), 1.0, core_mat(JADRO[cc]), sub=2)
    for hg in D.get('hedges', []):
        if hg.get('mat') not in (None, 'hedge') or hg['name'] == 'severný plot': continue
        pts = [P(p) for p in hg['pts']]; w = hg['w'] / S; h = hg.get('h') or 1.2
        for a_, b_ in zip(pts, pts[1:]):
            a_, b_ = Vector(a_), Vector(b_); L_ = (b_ - a_).length; q_ = max(1, int(L_))
            for kk in range(q_): pc = a_ + (b_ - a_) * (kk + .5) / q_; GK[('g', is_far(pc.x, pc.y))].ball(TR((pc.x, pc.y, h * .5)) @ RZ(math.atan2(b_.y - a_.y, b_.x - a_.x)) @ BX(L_ / q_ * .75, w * .5, h * .52), 1.0, core_mat(JADRO['g']), sub=2)
    for (key, far), g in GK.items():
        if not g.empty(): g.obj('kriky ' + key + (' d' if far else ''), C_PHOTO, smooth=True).modifiers.new('listie', 'NODES').node_group = foliage_group('listie krikov %s %d' % (key, far), LISTY[key][int(far)], 60.0 if far else 230.0, .8, 1.3, tilt=.9, off=(-.03, .09))

# ================================================================ hotel s oblou fasádou a domy v okolí
CTX = json.load(open(os.path.join(CAMPDIR, 'context-buildings.json'), encoding='utf-8'))
for b in CTX:
    if b['id'] == 'osm54511037': b.update(wallc='#2b2320', roofc='#33363a', roof='flat', height=6.6)      # čierny drevený dom vedľa reštaurácie (B/08, B/59)
LAMELY = plain('foto lamely hotela', '#a7c6c2', .18, spec=.8); N_ = LAMELY.node_tree.nodes; wv = N_.new('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value = 5.0; bp_ = N_.new('ShaderNodeBump'); bp_.inputs['Strength'].default_value = .25; tc_ = N_.new('ShaderNodeTexCoord'); mp_ = N_.new('ShaderNodeMapping'); mp_.inputs['Scale'].default_value = (1, 1, .02)
LAMELY.node_tree.links.new(tc_.outputs['Object'], mp_.inputs['Vector']); LAMELY.node_tree.links.new(mp_.outputs['Vector'], wv.inputs['Vector']); LAMELY.node_tree.links.new(wv.outputs['Fac'], bp_.inputs['Height']); LAMELY.node_tree.links.new(bp_.outputs['Normal'], N_['Principled BSDF'].inputs['Normal'])
HSTENA = plain('foto hotel stena', '#e9e5dc', .8); HPAS = plain('foto hotel pas', '#cfc8ba', .75); HTMA = plain('foto hotel prizemie', '#3a2d27', .5)
# Laserový sken (dmp − dmr) aj ortofoto: 21 m vysoká je len oblá lamela pri kempe (osm1307980582), za ňou k Váhu je podnož 4 m a na juhu 8 m. Do 22. 12. 2026 tu bol jeden plný blok s prázdnou strechou.
g = GB(); HTERASA = pbr('foto hotel terasa', 'strk', 3.5, color='#aca699', keep=.1, vary=.22, vary_scale=.1); HSTR2 = pbr('foto hotel strecha strk', 'strk', 3.5, color='#a3a097', keep=.12, vary=.22, vary_scale=.1); HTECH = plain('foto hotel nadstavba', '#d8d5cd', .7)
def blok(q, h, stena, vrch, atika=.45):                       # hranol s atikou po obvode
    pts = [P(p) for p in q]; lo = [g.bm.verts.new((x, y, -.8)) for x, y in pts]; hi = [g.bm.verts.new((x, y, h)) for x, y in pts]
    for i in range(len(pts)): j = (i + 1) % len(pts); f = g.bm.faces.new((lo[i], lo[j], hi[j], hi[i])); f.material_index = g.mi(stena)
    f = g.bm.faces.new([g.bm.verts.new((x, y, h)) for x, y in pts]); f.normal_update(); (f.normal.z < 0 and f.normal_flip()); f.material_index = g.mi(vrch)
    for a_, b_ in zip(pts, pts[1:] + pts[:1]): a_, b_ = Vector(a_), Vector(b_); d_ = b_ - a_; (d_.length > .3) and g.box((a_ + b_) / 2, d_.length + .3, .32, h - .05, h + atika, math.atan2(d_.y, d_.x), stena)
HB = {b['id']: b['pts'] for b in CTX if b['id'] in ('osm1307322833', 'osm1307980582')}
if len(HB) == 2:
    blok(HB['osm1307322833'], 4.1, HSTENA, HTERASA, .9); blok([(1149, 2496), (1509, 2482), (1514, 2622), (1121, 2635), (1118, 2551), (1148, 2549)], 8.1, HSTENA, HSTR2)
    blok(HB['osm1307980582'], 21.25, HSTENA, HSTR2, .4)
    for x_, y_, w_, d2, an_, h_ in ((1392, 1999, 6.4, 5.7, -48, 2.6), (1516, 2133, 4.2, 3.4, -78, 2.2), (1512, 2280, 3.2, 7.7, -3, 2.4), (1532, 2544, 5.0, 7.7, -3, 2.6)): g.box(P((x_, y_)), w_, d2, 21.2, 21.2 + h_, math.radians(-an_), HTECH); g.box(P((x_, y_)), w_ + .3, d2 + .3, 21.2 + h_, 21.35 + h_, math.radians(-an_), HPAS)      # schodiská a výťahy: otvory v streche z ortofota
    FZ = [Vector(P(p)) for p in ((1330, 1939), (1482, 2113), (1496, 2135), (1498, 2159), (1503, 2200), (1508, 2474))]                                 # strana k Váhu: z fotiek ju nevidno, len jednoduché rady okien
    for a_, b_ in zip(FZ, FZ[1:]):
        d_ = b_ - a_; u = d_.normalized(); n2 = Vector((-u.y, u.x)); n2 = n2 if (Vector(P((1100, 2300))) - a_).dot(n2) > 0 else -n2; an = math.atan2(u.y, u.x); mid = (a_ + b_) / 2
        for fl in range(6):
            z0 = 3.4 + fl * 2.95
            if z0 < 4: continue
            g.box(mid + n2 * .3, d_.length + .2, .7, z0, z0 + .3, an, HPAS)
            for k_ in range(int(d_.length / 3.6)): q = a_ + u * ((k_ + .5) * 3.6) + n2 * .03; g.box(q, 2.3, .08, z0 + .35, z0 + 2.6, an, GLASS)
FC = [Vector(P(p)) for p in ((1400, 1861), (1570, 2016), (1592, 2040), (1611, 2070), (1623, 2098), (1634, 2127), (1638, 2157), (1655, 2570))]
for a_, b_ in zip(FC, FC[1:]):
    d_ = b_ - a_; u = d_.normalized(); n2 = Vector((-u.y, u.x)); n2 = n2 if (Vector(P((1900, 2000))) - a_).dot(n2) > 0 else -n2; an = math.atan2(u.y, u.x); mid = (a_ + b_) / 2
    g.box(mid + n2 * .12, d_.length + .1, .3, 0, 3.4, an, HTMA)
    for fl in range(6):
        z0 = 3.4 + fl * 2.95; g.box(mid + n2 * .45, d_.length + .35, 1.0, z0, z0 + .42, an, HPAS); g.box(mid + n2 * .2, d_.length + .15, .4, z0 + .42, z0 + 2.95, an, LAMELY)
        for k_ in range(int(d_.length / 5.2)): q = a_ + u * ((k_ + .5) * 5.2 + rd.uniform(-1.2, 1.2)) + n2 * .42; g.box(q, .95, .08, z0 + .45, z0 + 2.75, an, rd.choice((GLASS, PAINT, GLASS, plain('foto zaves', '#c9b78f', .8)))); g.box(q - n2 * .02, 1.08, .07, z0 + .42, z0 + 2.85, an, PAINT)
    g.box(mid + n2 * .45, d_.length + .35, 1.0, 21.1, 21.7, an, HPAS)
g.obj('hotel', C_PHOTO)
SUS_F = os.path.join(HERE, 'susedia.py'); SUS_T = open(SUS_F, encoding='utf-8').read() if slug == 'pullmann' and os.path.exists(SUS_F) else ''
SUSEDIA = {'osm' + i for i in re.findall(r"'(\d{8,10})'", SUS_T[SUS_T.index('SUSEDIA_ID'):SUS_T.index('def susedia')])} if SUS_T else set()      # tieto domy kreslí susedia.py
for b in CTX:
    if b['id'] in ('osm1307322833', 'osm1307980582') or b['id'] in SUSEDIA: continue
    before = set(bpy.data.objects)
    house({**b, 'style': {'type': 'flat' if b.get('poly') or b.get('roof') == 'flat' else 'gable', 'wall': b.get('wallc', '#e9e4d8'), 'roof': b.get('roofc', '#8f8f8c'), 'over': .3, 'win': {'every': 3.4, 'w': 1.1, 'h': 1.25, 'sill': .95, 'frame': '#ecece8'}}})
    zz = z_at(*P(b['c']))
    for o in set(bpy.data.objects) - before: o.location.z = zz - .1
print('[foto] hotel a okolité domy %.0f s' % (time.time() - T0))

# ================================================================ opravy budov podľa fotiek: verandy, chatka, biely obklad ubytovne, servis, čierny dom
BID = {b['id']: b for b in D['buildings']}; g = GB()
def wall_of(b, tow):                                          # stena obrátená k bodu: stred, smer, normála, dĺžka
    c, w, d_, a = footprint(b); R = lambda dx, dy: Vector((c[0] + dx * math.cos(a) - dy * math.sin(a), c[1] + dx * math.sin(a) + dy * math.cos(a))); tp = Vector(P(tow))
    W4 = [(R(0, -d_ / 2), R(1, -d_ / 2) - R(0, -d_ / 2), w), (R(w / 2, 0), R(w / 2, 1) - R(w / 2, 0), d_), (R(0, d_ / 2), R(1, d_ / 2) - R(0, d_ / 2), w), (R(-w / 2, 0), R(-w / 2, 1) - R(-w / 2, 0), d_)]
    m, u, L_ = min(W4, key=lambda q: (q[0] - tp).length); n = (m - Vector(c)).normalized(); return m, u, n, L_
def porch(b, tow, depth, hz, wood, roof, every=2.7, lattice=False, floor=None):
    m, u, n, L_ = wall_of(b, tow); an = math.atan2(u.y, u.x); k = max(2, round(L_ / every) + 1); wd = WOOD(wood) if is_wood(wood) else plain('foto stlpik', wood, .45, .3)
    if floor: g.box(m + n * depth / 2, L_, depth, 0, floor, an, DLAZBA)
    rows = [m - u * (L_ / 2 - .12) + u * (L_ - .24) * i / (k - 1) + n * (depth - .12) for i in range(k)]
    for q in rows: g.box(q, .17, .17, 0, hz - .3, an, wd)
    g.box(m + n * (depth - .12), L_, .14, hz - .32, hz - .14, an, wd)
    for i in range(int(L_ / .9) + 1): g.mat_box(TR((*(m - u * L_ / 2 + u * (i * .9 + .1) + n * depth / 2), hz - .02)) @ RZ(an) @ Matrix.Rotation(.0, 4, 'X') @ BX(.08, depth, .14), wd)
    g.mat_box(TR((*(m + n * (depth / 2 + .1)), hz + .08)) @ RZ(an) @ BX(L_ + .3, depth + .35, .06), roof)
    if lattice:
        for a_, b_ in zip(rows, rows[1:]):
            c_ = (a_ + b_) / 2; ln = (b_ - a_).length - .17
            for z in (.18, .92): g.box(c_, ln, .05, z, z + .06, an, wd)
            for i in range(int(ln / .17)):
                for s_ in (-1, 1): g.mat_box(TR((*(c_ - u * ln / 2 + u * (i + .5) * .17), .56)) @ RZ(an) @ Matrix.Rotation(s_ * .6, 4, 'Y') @ BX(.028, .02, .78), wd)
    return m, u, n, L_, an
# reštaurácia: otvorená veranda s barom (B/56, B/59), zasklenie na celú výšku
m, u, n, L_, an = porch(BID['b3'], (1537, 1646), 3.7, 3.3, '#7a5d47', plain('foto strecha tmava', '#3b3d40', .5, .4), every=3.4)
g.box(m + n * .06, L_ - .6, .06, .05, 2.5, an, GLASS)
for i in range(7): g.box(m + n * .1 + u * (-L_ / 2 + .4 + (L_ - .8) * i / 6), .1, .08, 0, 2.55, an, plain('foto ram tmavy', '#2d3033', .4))
g.box(m + n * 1.0 - u * L_ * .22, 3.4, .6, 0, 1.08, an, plain('foto bar', '#34404a', .45)); g.box(m + n * 1.0 - u * L_ * .22, 3.6, .72, 1.08, 1.13, an, DUB)
porch(BID['b2'], (2135, 1840), 2.0, 3.0, '#a8713f', plain('foto strecha verandy', '#4b4e50', .45, .4), lattice=True)
# reštaurácia: tri veľké zostavy okien v tmavých rámoch na stene k lúke (B/08)
a_, b_ = Vector(P((1621, 1624))), Vector(P((1690, 1502))); d_ = (b_ - a_); L3 = d_.length; u3 = d_.normalized(); m3, _, n3, _ = wall_of(BID['b3'], (1690, 1580)); an3 = math.atan2(u3.y, u3.x); RAM = plain('foto ram tmavy', '#2d3033', .4)
base3 = m3 - u3 * (m3 - a_).dot(u3)                          # začiatok steny premietnutý na fasádu
for q0, q1, kn in ((.28, .51, 3), (.54, .75, 3), (.79, .99, 3)):
    c3 = base3 + u3 * L3 * (q0 + q1) / 2; w3 = L3 * (q1 - q0); g.box(c3 + n3 * .02, w3, .05, .95, 2.65, an3, GLASS)
    for z0, z1 in ((.9, .98), (2.62, 2.7)): g.box(c3 + n3 * .04, w3 + .1, .08, z0, z1, an3, RAM)
    for k_ in range(kn + 1): g.box(c3 + u3 * w3 * (k_ / kn - .5) + n3 * .04, .07, .08, .92, 2.68, an3, RAM)
# recepcia: stena k potoku z oranžového dreva (B/50)
m, u, n, L_ = wall_of(BID['b8'], (2560, 2310)); an = math.atan2(u.y, u.x); g.box(m, L_, .04, .3, 2.7, an, LARCH('#b0703c'))      # tenší než zasklenie, aby okná ostali vidno
# recepcia od cesty (A/03): biely parapet s dreveným pultom a pásom okienok, vedľa zvislé smrekovcové lamely
m, u, n, L_ = wall_of(BID['b8'], (2386, 2379)); an = math.atan2(u.y, u.x); c_ = Vector(P((2386, 2379))); c0 = m + u * max(-L_ / 2 + 3.6, min(L_ / 2 - 3.6, (c_ - m).dot(u))); s_ = 1 if (Vector(P((2370, 2320))) - c0).dot(u) > 0 else -1
g.box(c0 + u * s_ * 1.5 + n * .05, 3.7, .1, .02, 1.06, an, WALL('#eceae2')); g.box(c0 + u * s_ * 1.5 + n * .2, 3.8, .42, 1.06, 1.12, an, DUB); g.box(c0 + u * s_ * 1.5 + n * .04, 3.7, .07, 1.12, 2.15, an, GLASS)
for k_ in range(7): g.box(c0 + u * (s_ * 1.5 - 1.85 + 3.7 * k_ / 6) + n * .07, .06, .07, 1.1, 2.2, an, plain('foto ram recepcia', '#3b2c22', .6))
for k_ in range(23): g.box(c0 - u * s_ * (.5 + k_ * .14) + n * .07, .1, .05, .1, 2.45, an, WOOD('#a8673a'))
# chatka pod lipami: hnedé vodorovné dosky, francúzske okno, antracitová pergola so sivou strechou, dláždená terasa (B/24, B/51)
m, u, n, L_, an = porch(BID['b7'], (2580, 1930), 1.7, 2.9, '#4b535c', plain('foto polykarbonat', '#aab1b4', .25), every=3.6, floor=.14)
g.box(m + n * .05 - u * .1, 3.2, .06, .14, 2.35, an, GLASS)
for q in (-1.7, -.1, .55, 1.5): g.box(m + n * .09 + u * q, .08, .07, .14, 2.4, an, ANTR)
# ubytovňa: od potoka zvislé biele dosky (B/10, B/18, B/41)
m, u, n, L_ = wall_of(BID['b1'], (2260, 1600)); an = math.atan2(u.y, u.x)
for i in range(int(L_ / .24)): g.box(m + n * .012 + u * (-L_ / 2 + (i + .5) * .24), .05, .03, .38, 3.9, an, plain('foto biele dosky', '#eeefec', .6))
def okno(b, tow, q, w_, h_, sill, ram, m_=None):
    m, u, n, L_ = wall_of(b, tow); c_ = m + u * (Vector(P(q)) - m).dot(u); an = math.atan2(u.y, u.x); g.box(c_ + n * .03, w_ + .14, .06, sill - .07, sill + h_ + .07, an, plain('foto ram', ram, .45)); g.box(c_ + n * .045, w_, .06, sill, sill + h_, an, m_ or GLASS)
for q in ((2181, 1590), (2166, 1572), (2151, 1553), (2136, 1534), (2121, 1515), (2105, 1495), (2051, 1427)): okno(BID['b1'], (2260, 1600), q, 1.15, 1.2, 1.0, '#6b6f73')
okno(BID['b3'], (1660, 1440), (1640, 1470), .9, .9, 1.4, '#3a3d40')
okno(BID['b4'], (1890, 1320), (1880, 1294), .95, 2.05, .03, '#e6e6e2', plain('foto dvere biele', '#f1f1ee', .45))
# servisné miesto: biele steny, otvorené od cesty (A/07, B/52)
c, w, d_, a = footprint(BID['b9']); Rr = lambda x, y: (c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a))
for x, y, sx, sy in ((-w / 2 + .1, 0, .2, d_), (w / 2 - .1, 0, .2, d_), (0, d_ / 2 - .1, w, .2)): g.box(Rr(x, y), sx, sy, 0, 2.7, a, WALL('#eff0ec'))
g.obj('opravy budov', C_PHOTO)
print('[foto] budovy podľa fotiek %.0f s' % (time.time() - T0))
if SUS_T: exec(compile(SUS_T, SUS_F, 'exec')); print('[foto] susedia a cesta %.0f s' % (time.time() - T0))
for m_ in ('budovy', 'okolie', 'drobnosti'): krasa(m_)
