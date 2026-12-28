# Stavebnica kempov: domy a vybavenie. Funkcie prenesené z kempu Lekno (budovy.py, vybava.py), bez stôp počasia: všetko umyté, ako nové.
# Každá stavba sa skladá pri počiatku (čelo −Y) do siete g = GB(); polohu a otočenie dostane až hotový objekt (K.poloz), inak kresba dosiek nesedí na stenách.
# Steny: steny(x0, x1, y0, y1) dá sústavy 'p' (−Y), 'v' (+X), 'z' (+Y), 'l' (−X): x beží po stene zľava doprava pri pohľade zvonku, y dnu, z hore.
import math, random, bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
import kniznica as K
from kniznica import GB, TR, RZ, RX, RY, DG
pi = math.pi; rad = math.radians; E4 = Matrix()

# ---------------------------------------------------------------- materiály
def _cache(key, fn):
    key = ('stavby',) + key
    if key not in K.MATC: K.MATC[key] = fn()
    return K.MATC[key]
def _vystup(nt): return next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Surface']
def _bez_vzoriek(m):                             # drobné svietiace plochy nesmú pridávať šum
    try: m.cycles.emission_sampling = 'NONE'
    except Exception: pass
    return m
def KUSY(c, rozptyl=.1, sum=.06, rough=.62, spec=.32, scale=7.0, hrbol=.25):
    """Každý samostatný kus (hranol, doska, dlaždica) má trochu iný odtieň, na povrchu jemné zrno."""
    def f():
        m, nt, b = K.novy('kusy ' + c); ge = nt.nodes.new('ShaderNodeNewGeometry'); tc = nt.nodes.new('ShaderNodeTexCoord'); n = K.sum_(nt, tc.outputs['Object'], scale, 4, .62)
        col = K.mix(nt, 'MULTIPLY', 1.0, K.lin(c), K.rozsah(nt, ge.outputs['Random Per Island'], 0, 1, 1 - rozptyl, 1 + rozptyl)); nt.links.new(K.mix(nt, 'MULTIPLY', 1.0, col, K.rozsah(nt, n, .3, .7, 1 - sum, 1 + sum)), b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec
        if hrbol: bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = hrbol; bp.inputs['Distance'].default_value = .003; nt.links.new(n, bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
        return m
    return _cache(('kusy', c, rozptyl, sum, rough), f)
def DREVO(c='#a27a52', rozptyl=.12, rough=.55):
    """Natretý hranol alebo doska: letá po dĺžke kusa (atribút kres = dĺžka, šírka, náhoda), každý kus iný odtieň. Sieť treba skladať triedou GBK."""
    def f():
        m, nt, b = K.novy('drevo kusove ' + c); N, L = nt.nodes, nt.links; at = N.new('ShaderNodeAttribute'); at.attribute_name = 'kres'; sp = N.new('ShaderNodeSeparateXYZ'); L.new(at.outputs['Vector'], sp.inputs[0]); u, v, r = sp.outputs; op = lambda *q: K.mat_op(nt, *q)
        def vek(ku, kv, kr): c_ = N.new('ShaderNodeCombineXYZ'); L.new(op('MULTIPLY_ADD', u, ku, op('MULTIPLY', r, 60.0)), c_.inputs[0]); L.new(op('MULTIPLY', v, kv), c_.inputs[1]); L.new(op('MULTIPLY', r, kr), c_.inputs[2]); return c_.outputs[0]
        z1, z2 = K.sum_(nt, vek(1.3, 34.0, 91.0), 1.0, 4, .6), K.sum_(nt, vek(5.0, 170.0, 37.0), 1.0, 2, .5); ge = N.new('ShaderNodeNewGeometry')
        col = K.mix(nt, 'MULTIPLY', 1.0, K.lin(c), K.rozsah(nt, z1, .3, .72, .74, 1.14)); col = K.mix(nt, 'MULTIPLY', 1.0, col, K.rozsah(nt, z2, .35, .65, .92, 1.05)); col = K.mix(nt, 'MULTIPLY', 1.0, col, K.rozsah(nt, ge.outputs['Random Per Island'], 0, 1, 1 - rozptyl, 1 + rozptyl)); L.new(col, b.inputs['Base Color'])
        L.new(K.rozsah(nt, z1, .3, .7, min(1, rough + .1), rough - .06), b.inputs['Roughness']); b.inputs['Specular IOR Level'].default_value = .35; bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .4; bp.inputs['Distance'].default_value = .002; L.new(z1, bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal']); return m
    return _cache(('drevo', c, rozptyl, rough), f)
def FALC(i=0, c='#6b6660'):
    """Lakovaný falcovaný plech; štyri takmer rovnaké odtiene, aby sa pásy medzi falcami jemne líšili, a mierne zvlnenie tabúľ."""
    def f():
        m, nt, b = K.novy('falc %s %d' % (c, i)); tc = nt.nodes.new('ShaderNodeTexCoord'); o = tc.outputs['Object']; k = (.96, 1.0, 1.04, .98)[i]
        nt.links.new(K.mix(nt, 'MULTIPLY', 1.0, [x * k for x in K.lin(c)], K.rozsah(nt, K.sum_(nt, o, .5, 3, .5), .3, .7, .95, 1.05)), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .4 + .02 * i; b.inputs['Metallic'].default_value = .0; b.inputs['Coat Weight'].default_value = .1; b.inputs['Coat Roughness'].default_value = .25
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .22; bp.inputs['Distance'].default_value = .02; nt.links.new(K.sum_(nt, o, 1.3 + .2 * i, 2), bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal']); return m
    return _cache(('falc', i, c), f)
def PLECH(c, rough=.38, kov=0.0):                # lakovaný vlnitý alebo trapézový plech
    def f():
        m, nt, b = K.novy('plech lak ' + c); tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(K.mix(nt, 'MULTIPLY', 1.0, K.lin(c), K.rozsah(nt, K.sum_(nt, tc.outputs['Object'], .6, 3, .5), .3, .7, .95, 1.04)), b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = kov; b.inputs['Coat Weight'].default_value = .15; b.inputs['Coat Roughness'].default_value = .2; return m
    return _cache(('plech', c, rough, kov), f)
def OMIETKA(c, zrno=1.0):                        # čistá škrabaná fasádna omietka: zrno 1,5 mm, takmer jednoliata farba, bez obrázka
    def f():
        m, nt, b = K.novy('omietka skrabana ' + c); tc = nt.nodes.new('ShaderNodeTexCoord'); v = tc.outputs['Object']; z = K.sum_(nt, v, 150, 2, .6); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .55 * zrno; bp.inputs['Distance'].default_value = .0035; nt.links.new(z, bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
        col = K.mix(nt, 'MULTIPLY', 1.0, K.lin(c), K.rozsah(nt, K.sum_(nt, v, .45, 3, .5), .3, .7, .975, 1.02)); nt.links.new(K.mix(nt, 'MULTIPLY', 1.0, col, K.rozsah(nt, z, .3, .7, .95, 1.04)), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .88; b.inputs['Specular IOR Level'].default_value = .25; return m
    return _cache(('omietka', c, zrno), f)
def TEHLA(c1='#a5553a', c2='#8f4933', malta='#c9c2b6', w=.25, h=.075, skara=.009):
    def f():
        m, nt, b = K.novy('tehla ' + c1); N, L = nt.nodes, nt.links; tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0]); nn = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Normal'], nn.inputs[0]); op = lambda *q: K.mat_op(nt, *q)
        kx = op('GREATER_THAN', op('ABSOLUTE', nn.outputs[0]), op('ABSOLUTE', nn.outputs[1])); u = op('ADD', op('MULTIPLY', sp.outputs[1], kx), op('MULTIPLY', sp.outputs[0], op('SUBTRACT', 1.0, kx))); cb = N.new('ShaderNodeCombineXYZ'); L.new(u, cb.inputs[0]); L.new(sp.outputs[2], cb.inputs[1])
        bt = N.new('ShaderNodeTexBrick'); [setattr(bt.inputs[k], 'default_value', v) for k, v in (('Color1', (*K.lin(c1), 1)), ('Color2', (*K.lin(c2), 1)), ('Mortar', (*K.lin(malta), 1)), ('Scale', 1), ('Brick Width', w), ('Row Height', h), ('Mortar Size', skara), ('Mortar Smooth', .2))]; L.new(cb.outputs[0], bt.inputs['Vector'])
        L.new(K.mix(nt, 'MULTIPLY', 1.0, bt.outputs['Color'], K.rozsah(nt, K.sum_(nt, tc.outputs['Object'], 9, 4, .65), .3, .7, .86, 1.1)), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .85; b.inputs['Specular IOR Level'].default_value = .25
        bp = N.new('ShaderNodeBump'); bp.invert = True; bp.inputs['Strength'].default_value = .7; bp.inputs['Distance'].default_value = .006; L.new(bt.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal']); return m
    return _cache(('tehla', c1, c2, malta, w, h), f)
def SKLO(): return K.sklo('sklo okien', '#dfe9e6', .0, .16)
def SKLO_T():                                    # okno z diaľky: sýty odraz oblohy, za ním tušiť izbu
    def f():
        m, nt, b = K.novy('sklo okien tmave'); tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(K.mix(nt, 'MIX', K.rozsah(nt, K.sum_(nt, tc.outputs['Object'], 1.6, 2, .5), .42, .62, 0, 1, True), K.lin('#1b2428'), K.lin('#36434a')), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .03; b.inputs['Specular IOR Level'].default_value = .9; return m
    return _cache(('sklo t',), f)
def SKLO_M(): return K.plain('sklo mliecne', '#c6d6d4', .22, 0, .7, .2)
def IZBA(c='#6f6557', sila=.12):
    """Vnútro za sklom: teplé šero s náznakom nábytku; trochu svieti samo, aby okná neboli čierne diery."""
    def f():
        m, nt, b = K.novy('svetlo izba ' + c); m['vecer'] = round(sila * 14, 2); tc = nt.nodes.new('ShaderNodeTexCoord'); col = K.mix(nt, 'MULTIPLY', 1.0, K.lin(c), K.rozsah(nt, K.sum_(nt, tc.outputs['Object'], 1.1, 3, .6), .35, .65, .35, 1.2, True))
        nt.links.new(col, b.inputs['Base Color']); nt.links.new(col, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = sila; b.inputs['Roughness'].default_value = .9; return _bez_vzoriek(m)
    return _cache(('izba', c, sila), f)
def ZAVES(c='#efe9dc', sila=.16):
    def f():
        m = K.latka('zaves ' + c, c, .35).copy(); m.name = 'svetlo zaves ' + c; m['vecer'] = round(sila * 10, 2); b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Emission Color'].default_value = (*K.lin(c), 1); b.inputs['Emission Strength'].default_value = sila; return _bez_vzoriek(m)
    return _cache(('zaves', c, sila), f)
def ZIAROVKA():
    def f(): m = K.plain('svetlo ziarovka', '#ecd9ae', .15, emit=.35); m['vecer'] = 6.0; return _bez_vzoriek(m)
    return _cache(('ziarovka',), f)
def PLATNO(c='#ded4bd', presvit=.32):            # slnečníkové plátno: jemná väzba, presvitá cezeň slnko
    def f():
        m, nt, b = K.novy('platno ' + c); tc = nt.nodes.new('ShaderNodeTexCoord'); col = K.mix(nt, 'MULTIPLY', 1.0, K.lin(c), K.rozsah(nt, K.sum_(nt, tc.outputs['Object'], .9, 3, .5), .3, .7, .95, 1.04)); nt.links.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .9; b.inputs['Specular IOR Level'].default_value = .15
        t = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(col, t.inputs[0]); ms = nt.nodes.new('ShaderNodeMixShader'); ms.inputs[0].default_value = presvit; nt.links.new(b.outputs[0], ms.inputs[1]); nt.links.new(t.outputs[0], ms.inputs[2]); nt.links.new(ms.outputs[0], _vystup(nt)); return m
    return _cache(('platno', c, presvit), f)
def LIST(c):
    def f():
        m, nt, b = K.novy('list nadob ' + c); oi = nt.nodes.new('ShaderNodeObjectInfo'); g = nt.nodes.new('ShaderNodeNewGeometry'); r = K.mat_op(nt, 'FRACT', K.mat_op(nt, 'ADD', oi.outputs['Random'], g.outputs['Random Per Island'])); col = K.mix(nt, 'MULTIPLY', 1.0, K.lin(c), K.rozsah(nt, r, 0, 1, .65, 1.35)); nt.links.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .55; b.inputs['Specular IOR Level'].default_value = .3
        t = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(col, t.inputs[0]); ms = nt.nodes.new('ShaderNodeMixShader'); ms.inputs[0].default_value = .3; nt.links.new(b.outputs[0], ms.inputs[1]); nt.links.new(t.outputs[0], ms.inputs[2]); nt.links.new(ms.outputs[0], _vystup(nt)); return m
    return _cache(('list', c), f)
def STRK(c='#cfc8ba'): return K.pbr('strk pri dome ' + c, 'strk', 1.1, color=c, keep=.3, box=True, vary=.08, spec=.25)
def PODHLAD(c='#e9e6de', smer='x'): return K.DOSKY(c, smer, .14, .005, .05, .04, 0.0, .55)
def POZINK(): return K.KOV('#b3b9bc', .42)
def NEREZ(): return K.KOV('#c3c7c9', .26)
def ANT(): return K.LAK('#34393d', .4)
def BETON(c='#bdbab1'): return KUSY(c, .04, .07, .85, .25, 3.0)
def GUMA_C(): return K.plain('guma cierna', '#1d1f21', .7)

# ---------------------------------------------------------------- siete
class GBK(GB):
    """GB, ktorá každému samostatnému kusu zapíše smer vlákien (atribút kres): materiál DREVO má potom letá po dĺžke dosky."""
    def mesh(s, name, smooth=False):
        V = list(s.V); me = super().mesh(name, smooth); A = []; rng = np.random.default_rng(len(V) + 17)
        for v in V:
            q = np.zeros((len(v), 3)); q[:, 2] = rng.random()
            if len(v) > 3: c = v - v.mean(0); U = np.linalg.eigh(c.T @ c)[1]; q[:, 0] = c @ U[:, 2]; q[:, 1] = c @ (U[:, 1] + U[:, 0])
            A.append(q)
        A = np.concatenate(A) if A else np.zeros((0, 3))
        if len(A) == len(me.vertices) and len(A): me.attributes.new('kres', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', A.astype(np.float32).ravel())
        return me
def predloha(g, meno, skos=.0, uhol=35, kusy=2):
    """Hotová sieť z g so skosenými hranami (skos v metroch) a hladkým tieňovaním; na opakované veci: raz postaviť, potom K.kopia alebo K.body."""
    me = g.mesh(meno, True)
    if skos:
        bm = bmesh.new(); bm.from_mesh(me); bm.normal_update(); e = [q for q in bm.edges if len(q.link_faces) == 2 and q.calc_face_angle(0) > rad(uhol) and q.calc_length() > skos * 4]; bmesh.ops.bevel(bm, geom=e, offset=skos, segments=kusy, profile=.6, affect='EDGES', clamp_overlap=True); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.set_sharp_from_angle(angle=rad(uhol)); return me
def objekt(g, meno, kolekcia, uhol=35, hladko=True):
    o = g.obj(meno, kolekcia, hladko)
    if hladko: o.data.set_sharp_from_angle(angle=rad(uhol))
    return o

# ---------------------------------------------------------------- základné tvary
def bx(g, M, x0, x1, y0, y1, z0, z1, m): g.mat_box(M @ TR(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ DG(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), m)
def kv(g, M, sx, sy, sz, c, m): g.mat_box(M @ TR(c) @ DG(sx, sy, sz), m)                 # kváder so stredom c
def tram(g, p0, p1, w, h, m, up=(0, 0, 1), dz=0.0, M=None):
    """Hranol medzi dvoma bodmi, w = šírka, h = výška, dz = posun kolmo hore."""
    a, b = Vector(p0), Vector(p1)
    if M is not None: a, b = M @ a, M @ b
    d = b - a; L = d.length
    if L < 1e-4: return
    X = d / L; Y = Vector(up).cross(X)
    if Y.length < 1e-3: Y = Vector((0, 1, 0)).cross(X)
    Y.normalize(); Z = X.cross(Y); T = Matrix((X, Y, Z)).transposed().to_4x4(); T.translation = (a + b) / 2 + Z * dz; g.mat_box(T @ DG(L, w, h), m)
def rur(g, B, r, m, seg=8, M=E4, cap=True):
    B = [M @ Vector(p) for p in B]; g.rura(B, r, m, seg)
    if cap:
        for p, q in ((B[0], B[1]), (B[-1], B[-2])): d = (p - q).normalized(); T = d.to_track_quat('Z', 'Y').to_matrix().to_4x4(); T.translation = p; rr = r if not hasattr(r, '__len__') else (r[0] if p is B[0] else r[-1]); g.cyl(T, rr, rr * .7, rr * .3, seg, m)
def oblucik(B, r=.1, n=5):                       # zaoblí rohy lomenej čiary (ohýbaná rúrka)
    B = [Vector(p) for p in B]; O = [B[0]]
    for a, b, c in zip(B, B[1:], B[2:]):
        u, v = (a - b), (c - b); k = min(r, u.length * .45, v.length * .45); p, q = b + u.normalized() * k, b + v.normalized() * k; O += [p.lerp(b, t).lerp(b.lerp(q, t), t) for t in np.linspace(0, 1, n)]
    return O + [B[-1]]
def ob(v, e): return math.copysign(abs(v) ** e, v)
def loft(g, S, m, M=E4, zavri=True, okruh=True): # S = (n rezov, k bodov, 3)
    S = np.asarray(S, float); n, k = S.shape[:2]; kk = k if okruh else k - 1; F = [[i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j] for i in range(n - 1) for j in range(kk)]
    if zavri and okruh: F += [list(range(k))[::-1], [(n - 1) * k + j for j in range(k)]]
    A = np.array(M); g.siet(S.reshape(-1, 3) @ A[:3, :3].T + A[:3, 3], F, m)
def vankus(g, M, sx, sy, sz, m, e=.35, nu=16, nv=7):                                     # mäkký kváder
    loft(g, [[(sx / 2 * ob(math.cos(v), .5) * ob(math.cos(u), e), sy / 2 * ob(math.cos(v), .5) * ob(math.sin(u), e), sz / 2 * ob(math.sin(v), .8)) for u in np.linspace(0, 2 * pi, nu, endpoint=False)] for v in np.linspace(-pi / 2 * .98, pi / 2 * .98, nv)], m, M)
def prstenec(g, M, R_, r, m, n=28, seg=8): loft(g, [[((R_ + r * math.cos(b)) * math.cos(a), (R_ + r * math.cos(b)) * math.sin(a), r * math.sin(b)) for b in np.linspace(0, 2 * pi, seg, endpoint=False)] for a in np.linspace(0, 2 * pi, n + 1)], m, M, False)
def prstence(g, M, prof, m, n=24, zavri=False): loft(g, [[(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, 2 * pi, n, endpoint=False)] for r, z in prof], m, M, zavri)      # rotačné teleso z profilu (polomer, výška)
def siet_nit(g, A, B, C, D, krok, r, m):         # sieť v rovine štvoruholníka z tenkých pásikov (dva zvislé na seba)
    A, B, C, D = map(Vector, (A, B, C, D)); n1, n2 = max(1, round((B - A).length / krok)), max(1, round((D - A).length / krok)); nn = (B - A).cross(D - A).normalized()
    for a, b, c, d, n in ((A, B, D, C, n1), (A, D, B, C, n2)):
        for i in range(n + 1):
            p, q = a.lerp(b, i / n), c.lerp(d, i / n); s = (b - a).normalized() * r; g.quad([p - s, p + s, q + s, q - s], m); g.quad([p - nn * r, p + nn * r, q + nn * r, q - nn * r], m)
def napis(g, txt, v, M, m, hl=.004, font='segoeuib.ttf', roz=1.0):
    """Písmo v rovine XZ, čelo −Y, stred v počiatku matice; v = výška veľkých písmen."""
    cu = bpy.data.curves.new('p', 'FONT'); cu.body = txt; cu.size = v * 1.4; cu.space_character = roz; cu.extrude = hl / 2; cu.resolution_u = 2; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    try: cu.font = bpy.data.fonts.load('C:/Windows/Fonts/' + font, check_existing=True)
    except Exception: pass
    o = bpy.data.objects.new('p', cu); bpy.context.scene.collection.objects.link(o); me = o.to_mesh(); V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V)
    A = np.array(M @ RX(pi / 2)); g.siet(V.reshape(-1, 3) @ A[:3, :3].T + A[:3, 3], [list(p.vertices) for p in me.polygons], m); o.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.curves.remove(cu)

# ---------------------------------------------------------------- strechy
def orez(poly, e, s):                            # časť mnohouholníka, kde p·e >= s
    o = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]; a, b = p[0] * e[0] + p[1] * e[1] - s, q[0] * e[0] + q[1] * e[1] - s
        if a >= 0: o.append(p)
        if (a > 0) != (b > 0) and abs(a - b) > 1e-9: t = a / (a - b); o.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return o
def skrupina(g, poly, rov, hr, bok, spodok):     # čelá a podhľad strešnej dosky; rov = (a, b, c): vrch z = ax + by + c
    a, b, c0 = rov; z = lambda p: a * p[0] + b * p[1] + c0
    for p, q in zip(poly, poly[1:] + poly[:1]): g.quad([(*p, z(p) - hr), (*q, z(q) - hr), (*q, z(q)), (*p, z(p))], bok)
    g.quad([(*p, z(p) - hr) for p in reversed(poly)], spodok)
def falcovana(g, poly, rov, c='#6b6660', hr=.16, sirka=.48, bok=None, podhlad=None, seed=1):
    """Falcovaná strešná plocha nad mnohouholníkom xy (proti smeru hodín): pásy, stojaté falce, čelo a podhľad."""
    a, b, c0 = rov; z = lambda p: a * p[0] + b * p[1] + c0; R = random.Random(seed); L = math.hypot(a, b); d = (a / L, b / L) if L > 1e-6 else (0, 1); e = (-d[1], d[0]); s = [p[0] * e[0] + p[1] * e[1] for p in poly]; s0, s1 = min(s), max(s); k = max(1, round((s1 - s0) / sirka)); st = (s1 - s0) / k; nn = Vector((-a, -b, 1)).normalized()
    for i in range(k):
        q = orez(orez(poly, e, s0 + i * st), (-e[0], -e[1]), -(s0 + (i + 1) * st))
        if len(q) > 2: g.quad([(*p, z(p)) for p in q], FALC(R.randrange(4), c))
    for i in range(k + 1):
        v = min(max(s0 + i * st, s0 + .012), s1 - .012); t = []
        for p, q in zip(poly, poly[1:] + poly[:1]):
            u, w = p[0] * e[0] + p[1] * e[1] - v, q[0] * e[0] + q[1] * e[1] - v
            if (u > 0) != (w > 0): f = u / (u - w); x = (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f); t.append(x[0] * d[0] + x[1] * d[1])
        t.sort()
        for t0, t1 in zip(t[::2], t[1::2]):
            if t1 - t0 > .05: A, B = [(e[0] * v + d[0] * q, e[1] * v + d[1] * q) for q in (t0, t1)]; tram(g, (*A, z(A)), (*B, z(B)), .022, .036, FALC(0, c), nn, .018)
    skrupina(g, poly, rov, hr, bok or ANT(), podhlad or PODHLAD())
PROFIL = {'vlna': (.15, .034, [(i / 8, .5 - .5 * math.cos(2 * pi * i / 8)) for i in range(8)]), 'trapez': (.2, .035, [(0, 0), (.3, 0), (.4, 1), (.8, 1), (.9, 0)]), 'taska': (.21, .042, [(i / 8, (.5 - .5 * math.cos(2 * pi * i / 8)) ** 1.5) for i in range(8)])}
def krytina(g, A, u, v, lu, lv, m, druh='vlna', krok=0.0, schod=.02):
    """Profilovaný plech: A = roh pri odkvape, u = smer po odkvape, v = smer po spáde nahor. krok = dĺžka radu škridly (schod medzi radmi) alebo tabule plechu."""
    A, u, v = Vector(A), Vector(u).normalized(), Vector(v).normalized(); n = u.cross(v); n = n if n.z > 0 else -n; per, vys, prof = PROFIL[druh]; k = max(1, round(lu / per)); p_ = lu / k; S = np.array([(i + s) * p_ for i in range(k) for s, _ in prof] + [lu]); H = np.array([h * vys for _ in range(k) for _, h in prof] + [prof[0][1] * vys]); R = []
    if krok:
        t = 0.0; j = 0
        while t < lv - 1e-6: t1 = min(lv, t + krok); R += [(t, schod), (t1, schod * (1 - (t1 - t) / krok))]; t = t1; j += 1
    else: R = [(0, 0), (lv, 0)]
    nk = len(S); P = np.array(A[:]) + S[None, :, None] * np.array(u[:]) + np.array([r[0] for r in R])[:, None, None] * np.array(v[:]) + (H[None, :] + np.array([r[1] for r in R])[:, None])[..., None] * np.array(n[:]); q = np.arange(nk - 1); F = np.concatenate([np.stack([i * nk + q, i * nk + q + 1, (i + 1) * nk + q + 1, (i + 1) * nk + q], 1) for i in range(len(R) - 1)])
    if u.cross(v).z < 0: F = F[:, ::-1]
    g.siet(P.reshape(-1, 3), F, m)
def zlab(g, p0, p1, von, r=.065, zvody=(), stena_o=.45, m=None, dole=.05):
    """Polkruhový odkvap popri hrane p0–p1 (von = smer od domu xy) na hákoch; zvody = podiely dĺžky, kde klesá rúra s kolenami, stena_o = vzdialenosť steny."""
    a, b = Vector(p0), Vector(p1); v = Vector((*von, 0)).normalized(); m = m or POZINK(); o = [(v * (r + .005 + math.cos(pi + pi * k / 8) * r), math.sin(pi + pi * k / 8) * r) for k in range(9)]; P = [a + q + Vector((0, 0, w)) for q, w in o]; Q = [b + q + Vector((0, 0, w)) for q, w in o]
    for k in range(8): g.quad([P[k], P[k + 1], Q[k + 1], Q[k]], m)
    g.quad(P, m); g.quad(Q[::-1], m); g.rura([P[8], Q[8]], .009, m, 6); n = max(1, round((b - a).length / .9))
    for i in range(n + 1): c = a.lerp(b, (i + .3) / (n + .6)); g.rura([c + q * 1.08 + Vector((0, 0, w * 1.08)) for q, w in o], .006, m, 4)
    for f in zvody:
        c = a.lerp(b, f) + v * (r + .005); w = c - v * (stena_o + r - .055); z = c.z; rur(g, oblucik([c + Vector((0, 0, -r + .01)), c + Vector((0, 0, -.17)), Vector((w.x, w.y, z - .5)), Vector((w.x, w.y, dole + .16)), Vector((w.x, w.y, dole + .06)) + v * .09], .09), .04, m, 10); g.cyl(TR(c + Vector((0, 0, -r - .03))), .043, .06, .08, 12, m)
        for q in (z - .8, (z + dole) / 2, dole + .5):
            if q > dole + .3: T = TR((w.x, w.y, q)); g.cyl(T, .046, .046, .03, 12, m)
def komin(g, x, y, z0, z1, sx=.5, sy=.5, m=None, diery=1):
    m = m or TEHLA(); b = BETON('#c9c6bd'); g.box((x, y), sx, sy, z0, z1, 0, m); g.box((x, y), sx + .05, sy + .05, z1 - .16, z1 - .085, 0, m); g.box((x, y), sx + .14, sy + .14, z1, z1 + .06, 0, b); g.box((x, y), sx + .1, sy + .1, z0, z0 + .28, 0, POZINK())
    for i in range(diery): q = x + (i - (diery - 1) / 2) * .28; g.cyl(TR((q, y, z1 + .13)), .085, .085, .16, 16, K.plain('kominova vlozka', '#b46a49', .7)); g.cyl(TR((q, y, z1 + .212)), .07, .07, .004, 16, K.plain('komin vnutro', '#141414', .9))
    for s in (-1, 1): [tram(g, (x + s * (sx / 2 - .02), y + t * (sy / 2 - .02), z1 + .06), (x + s * (sx / 2 - .02), y + t * (sy / 2 - .02), z1 + .36), .018, .018, POZINK()) for t in (-1, 1)]
    g.box((x, y), sx + .12, sy + .12, z1 + .36, z1 + .375, 0, POZINK())
def rurka_komin(g, x, y, z0, z1, r=.09):
    m = NEREZ(); g.cyl(TR((x, y, (z0 + z1) / 2)), r, r, z1 - z0, 20, m); g.cyl(TR((x, y, z0 + .05)), r * 1.8, r * 1.05, .1, 20, m); g.cyl(TR((x, y, z1 + .16)), r * 1.9, .01, .11, 20, m); [tram(g, (x + r * .8 * c, y + r * .8 * s, z1 - .02), (x + r * .8 * c, y + r * .8 * s, z1 + .11), .012, .012, m) for c, s in ((1, 0), (-1, 0), (0, 1), (0, -1))]; [g.cyl(TR((x, y, z0 + (z1 - z0) * f)), r * 1.05, r * 1.05, .03, 20, m) for f in (.4, .75)]
def vetrak(g, x, y, z, r=.07, h=.4, m=None):     # odvetranie: rúrka s golierom a hríbikom
    m = m or K.LAK('#5d6266', .4); g.cyl(TR((x, y, z + .03)), r * 2.0, r * 1.15, .1, 16, m); g.cyl(TR((x, y, z + h / 2)), r, r, h, 16, m); g.cyl(TR((x, y, z + h + .03)), r * 1.55, r * .5, .09, 16, m); g.cyl(TR((x, y, z + h - .03)), r * 1.45, r * 1.55, .04, 16, m)

# ---------------------------------------------------------------- steny, okná, dvere
def steny(x0, x1, y0, y1): return {'p': (TR((x0, y0, 0)), x1 - x0), 'v': (TR((x1, y0, 0)) @ RZ(pi / 2), y1 - y0), 'z': (TR((x1, y1, 0)) @ RZ(pi), x1 - x0), 'l': (TR((x0, y1, 0)) @ RZ(-pi / 2), y1 - y0)}
def otvor(x, z, w, h, typ='okno', n=1, **k): return dict(x=x, z=z, w=w, h=h, typ=typ, n=n, **k)      # x, z = ľavý dolný roh na stene
def stena(g, ML, H, otvory=(), m=None, t=.24, stit=None, sokel=.38, sokel_m=None, liSta=None, z0=0.0, izba=None):
    """Stena s otvormi (škrupina hrúbky t). stit = body [(x, z)…] nad výškou H; sokel = výška sokla s okapnicou; izba = materiál plochy za oknami."""
    M, L = ML; P = lambda x, y, z: M @ Vector((x, y, z)); xs = sorted({0, L, *[q for o in otvory for q in (o['x'], o['x'] + o['w'])]}); zs = sorted({z0, H, *[q for o in otvory for q in (o['z'], o['z'] + o['h']) if z0 < q < H]}); plna = lambda x, z: not any(o['x'] < x < o['x'] + o['w'] and o['z'] < z < o['z'] + o['h'] for o in otvory)
    for a, b in zip(xs, xs[1:]):
        if b - a < 1e-6: continue
        for c, d in zip(zs, zs[1:]):
            if plna((a + b) / 2, (c + d) / 2): g.quad([P(a, 0, c), P(b, 0, c), P(b, 0, d), P(a, 0, d)], m)
        if sokel and plna((a + b) / 2, z0 + .1):
            v = min([sokel] + [o['z'] - z0 for o in otvory if o['x'] < (a + b) / 2 < o['x'] + o['w']]); bx(g, M, a - (.022 if a == 0 else 0), b + (.022 if b == L else 0), -.022, .05, z0, z0 + v, sokel_m or BETON('#5c6063'))
            if v == sokel: bx(g, M, a - (.034 if a == 0 else 0), b + (.034 if b == L else 0), -.036, .0, z0 + sokel, z0 + sokel + .014, liSta or K.LAK('#59636c', .4))
    if stit: g.quad([P(x, 0, z) for x, z in stit], m)
    if izba and any(o['typ'] in ('okno', 'sklo') and not o.get('sklo') for o in otvory): g.quad([P(.3, 1.0, z0), P(L - .3, 1.0, z0), P(L - .3, 1.0, H), P(.3, 1.0, H)], izba)
    for i, o in enumerate(otvory): vypln(g, M, o, t, i)
def zaves(g, M, xa, s, W, y, z0, z1, m, n=12): q = [(xa + s * W * i / n, y + (.035 if i % 2 else -.035)) for i in range(n + 1)]; [g.quad([M @ Vector((*a, z0)), M @ Vector((*b, z0)), M @ Vector((*b, z1)), M @ Vector((*a, z1))], m) for a, b in zip(q, q[1:])]
def vypln(g, M, o, t=.24, poradie=0):
    """Výplň otvoru: zapustený rám s krídlami, sklo, parapet, záves; dvere s kľučkou. Voľby: ram (materiál rámu), oram (vonkajšie orámovanie), oram_w, n (krídla), prah (výška priečky), hl (zapustenie), sklo, zaves 0–3, parapet, kvety, krid (krídlo dverí), okienko."""
    x0, z0, x1, z1 = o['x'], o['z'], o['x'] + o['w'], o['z'] + o['h']; r = o.get('ram') or K.LAK('#6b6f73', .4); P = lambda x, y, z: M @ Vector((x, y, z)); typ = o['typ']; f = o.get('f', .065); oram = o.get('oram'); li = o.get('ostenie') or oram or r
    for q in ([(x0, z0), (x0, z1)], [(x0, z1), (x1, z1)], [(x1, z1), (x1, z0)], [(x1, z0), (x0, z0)]): (a, b), (c, d) = q; g.quad([P(a, 0, b), P(c, 0, d), P(c, t, d), P(a, t, b)], li)
    if oram:
        w, e = o.get('oram_w', .1), .022; bx(g, M, x0 - w, x0, -e, .0, z0 - (w if typ == 'okno' else 0), z1 + w, oram); bx(g, M, x1, x1 + w, -e, .0, z0 - (w if typ == 'okno' else 0), z1 + w, oram); bx(g, M, x0, x1, -e, .0, z1, z1 + w, oram)
        if typ == 'okno': bx(g, M, x0, x1, -e, .0, z0 - w, z0, oram)
    if typ == 'diera': return
    y0 = o.get('hl', .08); y1 = y0 + .07; bx(g, M, x0, x0 + f, y0, y1, z0, z1, r); bx(g, M, x1 - f, x1, y0, y1, z0, z1, r); bx(g, M, x0 + f, x1 - f, y0, y1, z1 - f, z1, r); bx(g, M, x0 + f, x1 - f, y0, y1, z0, z0 + f * (.5 if typ == 'dvere' else 1), r)
    if typ in ('okno', 'sklo'):
        n = o['n']; k = o.get('kridlo') or r; e = .045
        for i in range(n):                       # krídla s vlastným rámom, medzi nimi stĺpik
            a, b = x0 + f + (x1 - x0 - 2 * f) * i / n, x0 + f + (x1 - x0 - 2 * f) * (i + 1) / n
            if i: bx(g, M, a - .028, a + .028, y0 - .004, y1, z0 + f, z1 - f, k)
            for u0, u1, w0, w1 in ((a, a + e, z0 + f, z1 - f), (b - e, b, z0 + f, z1 - f), (a, b, z0 + f, z0 + f + e), (a, b, z1 - f - e, z1 - f)): bx(g, M, u0, u1, y0 + .012, y1 + .008, w0, w1, k)
            if o.get('klucka', 1) and i == n - 1 and typ == 'okno': bx(g, M, a + .012, a + .03, y0 + .002, y0 + .012, (z0 + z1) / 2 - .05, (z0 + z1) / 2 + .05, NEREZ())
        if o.get('prah'): z = z0 + o['prah']; bx(g, M, x0 + f, x1 - f, y0 + .004, y1, z - .03, z + .03, k)
        g.quad([P(x0 + f, y0 + .045, z0 + f), P(x1 - f, y0 + .045, z0 + f), P(x1 - f, y0 + .045, z1 - f), P(x0 + f, y0 + .045, z1 - f)], o.get('sklo') or SKLO())
        if typ == 'okno' and o.get('parapet', 1): pm = o.get('parapet_m') or K.LAK('#d9dcdc', .35); W = o.get('oram_w', .03) if oram else .03; bx(g, M, x0 - W - .02, x1 + W + .02, -.06, y0 + .01, z0 - .018, z0 + .004, pm); bx(g, M, x0 - W - .02, x1 + W + .02, -.064, -.056, z0 - .045, z0 + .004, pm)
        za = o.get('zaves', 0); zm = o.get('zaves_m') or ZAVES(); W = (x1 - x0) * (.0, .2, .3, .47)[za]
        if za: zaves(g, M, x0 + .04, 1, W, .27, z0 - .02, z1, zm); zaves(g, M, x1 - .04, -1, W, .27, z0 - .02, z1, zm)
        if o.get('roleta'): bx(g, M, x0 + f, x1 - f, y1 + .015, y1 + .02, z1 - (z1 - z0) * o['roleta'], z1 - f, ZAVES('#f1ede3', .2))
        if o.get('kvety'): truhlik(g, M @ TR(((x0 + x1) / 2, -.13, z0 - .2)), x1 - x0 - .1, o['kvety'], poradie)
    elif typ == 'dvere':
        km = o.get('krid') or K.LAK('#4a4d50', .4); bx(g, M, x0 + f, x1 - f, y0 + .02, y1 - .005, z0 + .012, z1 - f, km); ks = o.get('klucka', 1); X = x1 - f - .08 if ks > 0 else x0 + f + .08; s = -1 if ks > 0 else 1; ne = NEREZ(); bx(g, M, X - .022, X + .022, y0 + .01, y0 + .022, z0 + .92, z0 + 1.16, ne); tram(g, (X, y0 + .02, z0 + 1.07), (X, y0 - .035, z0 + 1.07), .018, .018, ne, M=M); tram(g, (X - s * .008, y0 - .035, z0 + 1.07), (X + s * .12, y0 - .035, z0 + 1.07), .016, .022, ne, M=M)
        if o.get('kazety', 1) and not o.get('okienko'):
            for za_, zb_ in ((.16, .92), (1.06, z1 - z0 - .24)): [bx(g, M, x0 + f + .11 + d, x1 - f - .11 - d, y0 + .014 - d * .1, y0 + .021, z0 + za_ + d, z0 + zb_ - d, km) for d in (0.0, .05)]
        if o.get('okienko'): bx(g, M, x0 + f + .13, x1 - f - .13, y0 + .012, y0 + .021, z0 + 1.15, z1 - .24, r); bx(g, M, x0 + f + .17, x1 - f - .17, y0 + .008, y0 + .021, z0 + 1.19, z1 - .28, SKLO_M() if o['okienko'] == 2 else SKLO_T())
        bx(g, M, x0 - .02, x1 + .02, -.1, y0, z0 - .02, z0 + .012, BETON('#c5c2ba')); bx(g, M, x0 + .1, x1 - .1, -.62, -.14, z0 - .02, z0 + .016, K.plain('rohozka', '#3b3f41', .95)) if o.get('rohoz') else None
    elif typ == 'vrata':
        n = max(2, round((z1 - z0) / .5)); mv = o.get('krid') or K.LAK('#596066', .5)
        for i in range(n): a = z0 + (z1 - f - z0) * i / n; bx(g, M, x0 + f, x1 - f, y0 + .02, y0 + .06, a + .012, a + (z1 - f - z0) / n - .004, mv)
        bx(g, M, x0 + f, x1 - f, y0 + .05, y0 + .055, z0, z1 - f, K.plain('skara vrat', '#15181a', .8))
def lampa_st(g, M, r=.045, h=.19, m=None):       # nástenná valcová lampa, svieti hore a dolu
    m = m or ANT(); g.cyl(M @ TR((0, -.085, 0)), r, r, h, 14, m); [g.cyl(M @ TR((0, -.085, s * (h / 2 + .001))), r * .8, r * .8, .004, 14, ZIAROVKA()) for s in (-1, 1)]; bx(g, M, -.03, .03, -.05, .0, -.05, .05, m)
def lampa_ov(g, M, m=None): g.cyl(M @ TR((0, -.035, 0)) @ RX(pi / 2), .11, .11, .07, 20, m or ANT()); g.ball(M @ TR((0, -.07, 0)) @ DG(1, .45, 1), .088, K.SVETLO('#ffeccb', 4), 2)      # okrúhle svietidlo pri dverách
def strieska(g, M, w, hl=1.0, z=2.45, m=None, ram=None, spad=.16):   # strieška nad dverami: rám so vzperami a tabuľa, dážď steká od steny
    ram = ram or ANT(); m = m or FALC(1, '#8d9296'); t = lambda x, y, zz: Vector((x, y, zz)); g.siet([M @ t(x, y, zz + d) for d in (0, .03) for x, y, zz in ((-w / 2, -hl, z), (w / 2, -hl, z), (w / 2, 0, z + spad), (-w / 2, 0, z + spad))], [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], m)
    for x in (-w / 2 + .12, w / 2 - .12): tram(g, (x, 0, z + spad - .03), (x, -hl + .04, z - .025), .035, .045, ram, M=M); tram(g, (x, -.01, z - .42), (x, -hl * .72, z + .0), .028, .028, ram, M=M); bx(g, M, x - .03, x + .03, -.012, .0, z - .5, z + spad, ram)
    tram(g, (-w / 2, -hl + .02, z - .02), (w / 2, -hl + .02, z - .02), .03, .05, ram, M=M)
def platne(g, x0, x1, y0, y1, z=.05, sx=.6, sy=.4, seed=3, c='#c6c2b7', dole=-.05, skara=.006):   # dlaždice so škárou, každá trochu iná
    nx, ny = max(1, round((x1 - x0) / sx)), max(1, round((y1 - y0) / sy)); dx, dy = (x1 - x0) / nx, (y1 - y0) / ny; m = KUSY(c, .07, .05, .8, .28, 4.0); g.box(((x0 + x1) / 2, (y0 + y1) / 2), x1 - x0, y1 - y0, dole, z - .008, 0, K.plain('skara dlazby', '#8d887d', .95))
    for i in range(nx):
        for j in range(ny): g.box((x0 + (i + .5) * dx, y0 + (j + .5) * dy), dx - skara * 2, dy - skara * 2, dole, z, 0, m)
def paluba(g, x0, x1, y0, y1, z, smer='x', m=None, sir=.14, skara=.007, hr=.03, lem=True):   # drevená paluba z jednotlivých dosiek; g má byť GBK
    m = m or DREVO('#a5835f'); a0, a1 = (y0, y1) if smer == 'x' else (x0, x1); n = max(1, round((a1 - a0) / (sir + skara))); d = (a1 - a0) / n
    for i in range(n): c = a0 + (i + .5) * d; g.box(((x0 + x1) / 2, c) if smer == 'x' else (c, (y0 + y1) / 2), *((x1 - x0, d - skara) if smer == 'x' else (d - skara, y1 - y0)), z - hr, z, 0, m)
    g.box(((x0 + x1) / 2, (y0 + y1) / 2), x1 - x0 - .06, y1 - y0 - .06, -.04, z - hr - .012, 0, K.plain('pod palubou', '#2b2620', .95))
    if lem: [tram(g, (*a, z - .075), (*b, z - .075), .028, .15, m) for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0)))]
def zabradlie(g, a, b, z, vys=1.0, krok=1.5, vypl='lana', m=None, drevo=None, sklon=None):
    """Zábradlie medzi bodmi a, b (xy): stĺpiky, držadlo a výplň 'lana' | 'tyce' | 'priecky' | 'kriz' (drevená mriežka)."""
    a, b = Vector((*a, z)), Vector((*b, z)); L = (b - a).length; n = max(1, round(L / krok)); m = m or ANT(); d = drevo or m; U = Vector((0, 0, 1)); u = (b - a) / L
    for i in range(n + 1): p = a.lerp(b, i / n); tram(g, p - U * .05, p + U * (vys - .02), .06, .06, m)
    tram(g, a - u * .05 + U * vys, b + u * .05 + U * vys, .1, .04, d)
    if vypl == 'lana': [g.rura([a + U * h, b + U * h], .006, NEREZ(), 5) for h in np.linspace(.12, vys - .12, 5)]
    elif vypl == 'priecky': [tram(g, a + U * h, b + U * h, .026, .09, d) for h in np.linspace(.2, vys - .16, 4)]
    elif vypl == 'tyce':
        [tram(g, a + U * h, b + U * h, .03, .03, m) for h in (.1, vys - .1)]; k = int(L / .11); [g.box((a.lerp(b, (i + .5) / k))[:2], .014, .014, z + .1, z + vys - .1, math.atan2(u.y, u.x), m) for i in range(k)]
    elif vypl == 'kriz':
        z0, z1 = .14, vys - .14; [tram(g, a + U * h, b + U * h, .045, .055, d) for h in (z0, z1)]; h = z1 - z0
        for i in range(n):
            p, q = a.lerp(b, i / n) + u * .03, a.lerp(b, (i + 1) / n) - u * .03; l = (q - p).length; st = .15; k = int((l + h) / st)
            for j in range(k + 1):
                for s, o in ((1, .008), (-1, -.008)):
                    x0 = j * st - h; x1 = x0 + h; za, zb = z0, z1
                    if x0 < 0: za -= x0; x0 = 0
                    if x1 > l: zb -= x1 - l; x1 = l
                    if x1 - x0 < .02: continue
                    if s < 0: x0, x1 = l - x0, l - x1
                    nn = Vector((-u.y, u.x, 0)) * o; tram(g, p + u * x0 + U * za + nn, p + u * x1 + U * zb + nn, .009, .028, d, nn)
def retaz(g, p0, p1, previs=.35, krok=.55):      # svetelná reťaz s guľatými žiarovkami
    a, b = Vector(p0), Vector(p1); n = max(4, round((b - a).length / krok)); q = [a.lerp(b, i / n) - Vector((0, 0, previs * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]; ca = K.plain('kabel', '#1c1c1c', .6); g.rura(q, .007, ca, 5)
    for p in q[1:-1]: g.cyl(TR(p - Vector((0, 0, .03))), .016, .02, .05, 8, ca); g.ball(TR(p - Vector((0, 0, .08))), .032, ZIAROVKA(), 2)

# ---------------------------------------------------------------- zeleň v nádobách
def trs(g, M, r, h, n, m, seed=0, uzke=False, kvet=None, vel=1.0, kv_r=.03):
    """Kôpka listov alebo trávy z plôšok; kvet = materiál drobných kvetov na vrchu."""
    R_ = np.random.default_rng(seed + 7); V, F_, Kv, Kf = [], [], [], []
    for i in range(n):
        a, q = R_.uniform(0, 2 * pi), math.sqrt(R_.uniform(0, 1)); x, y = math.cos(a) * q * r * .55, math.sin(a) * q * r * .55; hh = h * R_.uniform(.55, 1.05) * (1.1 - .45 * q); n_ = len(V)
        if uzke: l = R_.uniform(.25, .7) * r; w = .008 * vel; k = Vector((x + math.cos(a) * l, y + math.sin(a) * l, hh)); s = Vector((-math.sin(a) * w, math.cos(a) * w, 0)); p = Vector((x, y, 0)); mid = p.lerp(k, .55) + Vector((0, 0, hh * .18)); V += [p - s, p + s, mid + s, mid - s, k]; F_ += [[n_, n_ + 1, n_ + 2, n_ + 3], [n_ + 3, n_ + 2, n_ + 4]]
        else:
            w = r * R_.uniform(.1, .2) * vel; t = R_.uniform(.2, 1.1); b = R_.uniform(0, 2 * pi); u = Vector((math.cos(b) * math.cos(t), math.sin(b) * math.cos(t), math.sin(t))); s = Vector((-math.sin(b), math.cos(b), R_.uniform(-.4, .4))).normalized(); p = Vector((x * 1.5, y * 1.5, hh * R_.uniform(.25, 1))); k = p; V += [p - u * w, p + s * w * .6, p + u * w * 1.1, p - s * w * .6]; F_ += [[n_, n_ + 1, n_ + 2, n_ + 3]]
        if kvet and i % 2 == 0:
            c = k + Vector((0, 0, .02)); z = kv_r; j = len(Kv); f0 = R_.uniform(0, 2); Kv += [c] + [c + Vector((z * math.cos(f0 + e * pi / 5) * (1 if e % 2 else .55), z * math.sin(f0 + e * pi / 5) * (1 if e % 2 else .55), .008 * (e % 2))) for e in range(10)]; Kf += [[j, j + 1 + e, j + 1 + (e + 1) % 10] for e in range(10)]
    A = np.array(M); f = lambda q: np.array([v[:] for v in q]) @ A[:3, :3].T + A[:3, 3]; g.siet(f(V), F_, m)
    if Kv: g.siet(f(Kv), Kf, kvet)
def truhlik(g, M, w, c='#c94f5f', seed=0, m=None):   # okenný truhlík s muškátmi; počiatok = stred dna
    m = m or K.LAK('#4b3a2e', .5); h = .17; [bx(g, M, *a, 0, h, m) for a in ((-w / 2, w / 2, -.09, -.075), (-w / 2, w / 2, .075, .09), (-w / 2, -w / 2 + .015, -.075, .075), (w / 2 - .015, w / 2, -.075, .075))]; bx(g, M, -w / 2 + .015, w / 2 - .015, -.075, .075, 0, h - .03, K.plain('zemina', '#3a2c22', .95)); n = max(2, round(w / .22))
    for i in range(n): T_ = M @ TR((-w / 2 + (i + .5) * w / n, -.02, h - .04)); trs(g, T_, .22, .3, 60, LIST('#5c8b3e'), seed * 31 + i, False, K.plain('kvet ' + c, c, .6)); trs(g, T_, .24, .33, 34, LIST('#6d9a49'), seed * 31 + i + 500, False, K.plain('kvet ' + c, c, .6), 1.0, .052)

# ---------------------------------------------------------------- nábytok
def stolicka(g, M, m=None, c=None):              # kovový rám, sedák a operadlo z latiek
    m = m or DREVO('#a5774b'); r = c or ANT()
    for x in (-.2, .2): rur(g, oblucik([(x * 1.08, -.22, 0), (x, -.2, .44), (x, .2, .45), (x, .27, .86)], .05), .011, r, 7, M); rur(g, [(x * 1.06, .25, 0), (x, .19, .45)], .011, r, 7, M)
    [bx(g, M, -.21, .21, -.215 + i * .085, -.215 + i * .085 + .076, .452, .472, m) for i in range(5)]
    for z in (.6, .7, .8): kv(g, M @ TR((0, .215 + (z - .45) * .17, z)) @ RX(-.17), .42, .016, .075, (0, 0, 0), m)
def stol(g, M, w=1.25, d=.8, m=None, prestri=None, okruhly=False, noha=None):
    m = m or DREVO('#a5774b'); r = noha or ANT()
    if okruhly: g.cyl(M @ TR((0, 0, .735)), w / 2, w / 2, .035, 32, m); g.cyl(M @ TR((0, 0, .37)), .035, .035, .7, 12, r); g.cyl(M @ TR((0, 0, .012)), .24, .22, .024, 20, r)
    else:
        n = max(3, round(d / .13)); [bx(g, M, -w / 2, w / 2, -d / 2 + i * d / n + .003, -d / 2 + (i + 1) * d / n - .003, .72, .752, m) for i in range(n)]
        for x in (-w / 2 + .1, w / 2 - .1): [bx(g, M, x - .024, x + .024, y - .024, y + .024, 0, .72, r) for y in (-d / 2 + .08, d / 2 - .08)]; bx(g, M, x - .02, x + .02, -d / 2 + .08, d / 2 - .08, .67, .72, r)
        [bx(g, M, -w / 2 + .1, w / 2 - .1, y - .015, y + .015, .67, .72, r) for y in (-d / 2 + .08, d / 2 - .08)]
    if prestri is not None:                      # prestreté: kvet vo váze, poháre, obrúsky
        R_ = random.Random(prestri); g.cyl(M @ TR((.02, .0, .805)), .042, .034, .1, 14, K.LAK('#f2efe7', .3)); trs(g, M @ TR((.02, .0, .84)), .09, .17, 30, LIST('#6f9150'), prestri, False, K.plain('kvet biely', '#f6f2ea', .7)); la = K.latka('obrusok', '#efe7d6', .1); sk = K.plain('pohar', '#c5d5d6', .05, 0, .8)
        for x in (-w * .27, w * .27):
            for s in (-1, 1): q = M @ TR((x, s * (d / 2 - .16), .752)); bx(g, q, -.15, .15, -.11, .11, 0, .003, la); g.cyl(q @ TR((s * .17, -s * .1, .055)), .028, .034, .11, 12, sk); bx(g, q, -.16 - .004, -.16 + .012, -.09, .09, .003, .007, NEREZ())
def slnecnik(g, h, M, a=1.6, vys=2.5, farba='#e4d9c0', seed=0, pata='beton'):
    """Štvorcový slnečník s ôsmimi rebrami: plátno medzi nimi jemne prevísa, volán, hore vetrací klobúk. g = hranaté, h = hladké časti."""
    R_ = random.Random(seed + 40); dr = DREVO('#b08a5e'); m = PLATNO(farba); fz = R_.uniform(0, 6); A = np.array(M); f = lambda V: np.array(V) @ A[:3, :3].T + A[:3, 3]; g.cyl(M @ TR((0, 0, vys / 2 + .03)), .028, .028, vys, 14, dr); g.cyl(M @ TR((0, 0, vys + .1)), .03, .012, .12, 12, dr)
    if pata == 'beton': [bx(g, M, sx * .27 - .245, sx * .27 + .245, sy * .27 - .245, sy * .27 + .245, 0, .06, BETON('#a9a69d')) for sx in (-1, 1) for sy in (-1, 1)]
    g.cyl(M @ TR((0, 0, .2)), .042, .042, .3, 14, ANT())
    def plachta(a, vys, pad, nr, volan, cely):
        V = []; np_ = 7; radov = nr + (2 if volan else 1); n = 8 * np_                # každé pole medzi rebrami má vlastné body: na rebrách ostane ostrý šev
        for j in range(radov):
            u = min(max(j / nr, .02), 1)
            for i in range(n):
                t = pi / 4 * (i // np_ + (i % np_) / (np_ - 1)); r = a / max(abs(math.cos(t)), abs(math.sin(t))) * u; r *= 1 - .04 * abs(math.sin(4 * t)) * u; z = vys - pad * u ** 1.12 * (r / u / a) ** .6 - cely * u * abs(math.sin(4 * t)) * (1 + .4 * math.sin(t + fz))
                if j == nr + 1: z -= volan * (1 + .06 * math.sin(9 * t + fz)); r *= 1.004 + .008 * math.sin(11 * t + fz)
                V.append((r * math.cos(t), r * math.sin(t), z))
        h.siet(f(V), [[j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1] for j in range(radov - 1) for i in range(n) if i % np_ < np_ - 1], m)
    plachta(a, vys, .52, 6, .17, .055); plachta(a * .27, vys + .075, .17, 2, 0, .012)
    for i in range(8): t = pi / 4 * i; r = a / max(abs(math.cos(t)), abs(math.sin(t))) * .96; k = Vector((r * math.cos(t), r * math.sin(t), vys - .59 * (r / .96 / a) ** .6 - .02)); tram(g, M @ Vector((0, 0, vys - .06)), M @ k, .016, .022, dr); tram(g, M @ Vector((0, 0, vys - .85)), M @ (k * .5 + Vector((0, 0, (vys - .06) * .5))), .012, .016, dr)
def lehatko(g, h, M, ram=None, latky=None, uterak=None, zdvih=32):   # ležadlo s polohovateľným operadlom; hlava +Y, dĺžka 1,95 m
    r = ram or K.LAK('#f3f2ee', .3); l = latky or K.LAK('#d9cdb8', .55); B = TR((0, .22, .335)) @ RX(rad(zdvih))
    for x in (-.3, .3): bx(g, M, x - .025, x + .025, -1.0, .85, .27, .33, r); bx(g, M @ B, x * .93 - .02, x * .93 + .02, 0, .76, -.02, .022, r); [bx(g, M, x - .028, x + .028, y - .03, y + .03, 0, .27, r) for y in (-.82, .62)]
    [bx(g, M, -.275, .275, -.985 + i * .1005, -.985 + i * .1005 + .086, .325, .345, l) for i in range(12)]; [bx(g, M @ B, -.255, .255, .02 + i * .1, .02 + i * .1 + .086, .02, .038, l) for i in range(7)]; bx(g, M @ B, -.3, .3, .72, .77, -.02, .03, r)
    if uterak:
        u = K.latka('uterak ' + uterak, uterak, .05, .95); b = K.latka('uterak biely', '#f0ebdf', .05, .95); C = [(-.7, .35), (-.3, .35), (.1, .35), (.215, .352)] + [((B @ Vector((0, t, .042))).y, (B @ Vector((0, t, .042))).z) for t in (.05, .3, .55, .775)]; S = [[(x + .008 * math.sin(i * 2.1), y, z + .008 + .004 * math.sin(3 * x + i)) for x in np.linspace(-.24, .24, 7)] for i, (y, z) in enumerate(C)]; loft(h, S, u, M, False, False)
        for t in (.25, .6): p, q = np.array(S[0]), np.array(S[1]); loft(h, [p * (1 - t) + q * t + [0, 0, .003], p * (1 - t - .14) + q * (t + .14) + [0, 0, .003]], b, M, False, False)
        vankus(h, M @ B @ TR((0, .62, .085)), .42, .2, .08, b)
def lavicka(g, M, l=1.7, m=None, c=None):        # parková lavička s operadlom a opierkami, čelo −Y
    d = m or DREVO('#a5774b'); r = c or ANT()
    for x in (-l / 2 + .17, l / 2 - .17): tram(g, (x, -.24, 0), (x, -.22, .42), .045, .05, r, M=M); tram(g, (x, .2, 0), (x, .3, .86), .045, .05, r, M=M); tram(g, (x, -.26, .42), (x, .24, .4), .045, .05, r, M=M); tram(g, (x, -.26, .62), (x, .24, .64), .05, .03, d, M=M); tram(g, (x, -.24, .42), (x, -.24, .62), .03, .03, r, M=M)
    [kv(g, M @ TR((0, -.225 + i * .118, .447 - i * .006)), l, .1, .034, (0, 0, 0), d) for i in range(4)]; [kv(g, M @ TR((0, .212 + i * .03, .56 + i * .12)) @ RX(rad(-14)), l, .03, .1, (0, 0, 0), d) for i in range(3)]
def lavica(g, M, l=1.6, d=.42, m=None):
    m = m or DREVO('#a5774b'); [bx(g, M, -l / 2, l / 2, -d / 2 + i * d / 3 + .004, -d / 2 + (i + 1) * d / 3 - .004, .42, .46, m) for i in range(3)]
    for x in (-l / 2 + .2, l / 2 - .2): bx(g, M, x - .025, x + .025, -d / 2 + .03, -d / 2 + .08, 0, .42, ANT()); bx(g, M, x - .025, x + .025, d / 2 - .08, d / 2 - .03, 0, .42, ANT()); bx(g, M, x - .025, x + .025, -d / 2 + .03, d / 2 - .03, .38, .42, ANT())
def piknik(g, M, w=1.7, m=None):                 # stôl s pevnými lavicami
    d = m or DREVO('#8a5f3e'); [bx(g, M, -w / 2, w / 2, -.385 + i * .155, -.385 + i * .155 + .145, .725, .765, d) for i in range(5)]
    for s in (-1, 1):
        [bx(g, M, -w / 2, w / 2, s * (.66 + i * .15) - .07, s * (.66 + i * .15) + .07, .425, .465, d) for i in range(2)]; x = s * (w / 2 - .25); tram(g, (x, -.33, .72), (x, -.7, .0), .045, .1, d, M=M); tram(g, (x, .33, .72), (x, .7, .0), .045, .1, d, M=M); bx(g, M, x + .025, x + .07, -.85, .85, .33, .425, d); bx(g, M, x + .025, x + .07, -.37, .37, .63, .725, d); tram(g, (x + .03, 0, .38), (s * .12, 0, .7), .045, .08, d, M=M)
def kvetinac(g, M, r0, r1, h, m, zem=True, lem=True):   # okrúhly kvetináč so zosilneným okrajom
    prstence(g, M, [(.001, 0), (r0, 0), (r0 + (r1 - r0) * .5, h * .5), (r1, h - .06)] + ([(r1 + .018, h - .06), (r1 + .022, h - .05), (r1 + .022, h - .008)] if lem else []) + [(r1 + (.016 if lem else -.004), h), (r1 - .022, h), (r1 - .028, h - .05)], m, 28); g.cyl(M @ TR((0, 0, h - .06)), r1 - .026, r1 - .026, .02, 24, K.plain('zemina', '#3a2c22', .95)) if zem else None
