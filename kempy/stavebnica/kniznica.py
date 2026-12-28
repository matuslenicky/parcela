# Stavebnica kempov: spoločná knižnica scény (Blender 5.2, Cycles na procesore), prenesená z kempu Lekno. Moduly ju berú ako "import kniznica as K".
# Sústava: metre, x východ, y sever, z hore, počiatok v strede kempu. Kemp je rovina z = 0, hladina jazera K.HLADINA.
# Uhly v rozlozenie.json: "ang" je proti smeru hodín (matematický), objekt sa teda otáča rotation_euler.z = radians(ang).
import bpy, bmesh, math, random, os, json, glob, time, sys
import numpy as np
from mathutils import Matrix, Vector, Euler
TU = os.path.dirname(os.path.abspath(__file__)); KEMPY = os.path.dirname(TU); LEKNO = os.path.join(KEMPY, 'lekno')
OUT = os.path.join(KEMPY, 'foto', 'out', 'krasa'); ASSETS = os.path.join(KEMPY, 'foto', 'assets'); TEXTURY = os.path.join(KEMPY, 'textury-zdroj'); MODELY = os.path.join(KEMPY, 'models', 'out')
HLADINA = -0.45                                  # výška hladiny jazera
SLNKO_AZ, SLNKO_EL = 215.0, 47.9                 # azimut slnka od severu v smere hodín a výška (dané oblohou); živé veci hosťa v rezervácii majú podľa neho svetlo
T0 = time.time()
# paleta areálu: všetky budovy sú od jedného architekta
FARBY = {'smrekovec': '#a58462', 'smrekovec-tmavy': '#6a5038', 'sive-drevo': '#9c948a', 'antracit': '#30363a', 'strecha': '#3d4347', 'biela': '#f1efe8', 'kamen': '#a59e92', 'latka': '#efe5d0', 'petrolej': '#0e4a47', 'ruzova': '#d94f7d', 'zlta': '#f4b942', 'betonova': '#c2c0b9'}

def start():
    """Prázdna scéna; vráti rozloženie kempu (rozlozenie.json)."""
    bpy.ops.wm.read_factory_settings(use_empty=True); MATC.clear(); TPL.clear(); KOL.clear()
    return rozlozenie()
def rozlozenie(): return json.load(open(os.path.join(LEKNO, 'rozlozenie.json'), encoding='utf-8'))
def osadenie(): return json.load(open(os.path.join(LEKNO, 'osadenie.json'), encoding='utf-8'))
def cas(txt): print('[foto] %s (%.0f s)' % (txt, time.time() - T0), flush=True)

KOL = {}
def kol(meno, skryta=False):
    """Kolekcia podľa mena (založí ju). skryta=True: zdroje inštancií, samy sa nerenderujú."""
    if meno in KOL: return KOL[meno]
    c = bpy.data.collections.new(meno); bpy.context.scene.collection.children.link(c); KOL[meno] = c
    if skryta:
        def najdi(lc):
            if lc.collection == c: return lc
            for ch in lc.children:
                r = najdi(ch)
                if r: return r
        najdi(bpy.context.view_layer.layer_collection).exclude = True
    return c

# ---------------------------------------------------------------- uzly
def node(ng, t, **kw):
    n = ng.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n
def sock(n, name, kind=None, out=False):          # zásuvka podľa mena a typu (uzol Mix má A, B, Result pre každý typ zvlášť)
    for s in (n.outputs if out else n.inputs):
        if s.name == name and (kind is None or s.type == kind) and getattr(s, 'enabled', True): return s
    raise KeyError((n.bl_idname, name, kind))
def new_group(name):
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    try: ng.is_modifier = True
    except Exception: pass
    return ng, ng.nodes.new('NodeGroupInput'), ng.nodes.new('NodeGroupOutput')
def rand(ng, kind, lo, hi, seed=0):
    r = node(ng, 'FunctionNodeRandomValue', data_type=kind); t = {'FLOAT': 'VALUE', 'INT': 'INT', 'FLOAT_VECTOR': 'VECTOR'}[kind]
    sock(r, 'Min', t).default_value = lo; sock(r, 'Max', t).default_value = hi; sock(r, 'Seed').default_value = seed; return sock(r, 'Value', t, out=True)
def mix(nt, typ, fac, a, b, clamp=False):
    """Uzol Mix pre farby; fac, a, b = číslo, farba (r,g,b) alebo výstupná zásuvka. Vráti výstup."""
    m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = typ; m.clamp_result = clamp
    for nm, kd, v in (('Factor', 'VALUE', fac), ('A', 'RGBA', a), ('B', 'RGBA', b)):
        s = sock(m, nm, kd)
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, s)
        else: s.default_value = (*v[:3], 1) if hasattr(v, '__len__') else v
    return sock(m, 'Result', 'RGBA', out=True)
def mat_op(nt, op, a, b=None, c=None, clamp=False):
    m = nt.nodes.new('ShaderNodeMath'); m.operation = op; m.use_clamp = clamp
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, m.inputs[i])
        else: m.inputs[i].default_value = v
    return m.outputs[0]
def rozsah(nt, v, a0, a1, b0, b1, hladko=False):
    m = nt.nodes.new('ShaderNodeMapRange'); m.clamp = True
    if hladko: m.interpolation_type = 'SMOOTHSTEP'
    nt.links.new(v, sock(m, 'Value', 'VALUE'))
    for nm, x in (('From Min', a0), ('From Max', a1), ('To Min', b0), ('To Max', b1)): sock(m, nm, 'VALUE').default_value = x
    return sock(m, 'Result', 'VALUE', out=True)
def sum_(nt, vektor, scale, detail=3, rough=.5, dim='3D'):
    n = nt.nodes.new('ShaderNodeTexNoise'); n.noise_dimensions = dim; n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough
    if vektor is not None: nt.links.new(vektor, n.inputs['Vector'])
    return n.outputs['Fac']

# ---------------------------------------------------------------- materiály
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
MATC = {}; IMG_MEAN = {}
def load_img(path, cs='sRGB'):
    im = bpy.data.images.load(path, check_existing=True); im.colorspace_settings.name = cs; return im
def img_mean(im):
    if im.name not in IMG_MEAN:
        w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(-1, 4)[::7, :3]
        if im.colorspace_settings.name == 'sRGB' and not im.is_float: a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
        IMG_MEAN[im.name] = a.mean(axis=0); im.buffers_free()
    return IMG_MEAN[im.name]
def tex_set(folder):
    d = os.path.join(TEXTURY, folder); f = lambda k: (glob.glob(os.path.join(d, '*_' + k + '_*')) or [None])[0]
    return f('farba'), f('normala'), f('drsnost'), f('ao')
def novy(meno):
    """Nový materiál: vráti (materiál, strom uzlov, Principled BSDF)."""
    m = bpy.data.materials.new(meno); m.use_nodes = True; nt = m.node_tree
    b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b is None:
        b = nt.nodes.new('ShaderNodeBsdfPrincipled'); o = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None) or nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(b.outputs[0], o.inputs['Surface'])
    return m, nt, b
def pbr(name, folder, tile, color=None, keep=0.0, rough_mul=1.0, rough_add=0.0, normal=1.0, box=False, vary=0.1, vary_scale=0.07, rot=0.0, spec=0.5, ao_f=0.6, dosky=None):
    """Fotografická textúra v metroch na súradniciach objektu (stavať objekt pri počiatku a otočiť ho ako celok).
       folder = priečinok v textury-zdroj (asfalt beton dlazba drevo kora omietka plech-strecha strk trava), tile = metre na dlaždicu.
       color = cieľová priemerná farba (textúra dá len detail), keep = koľko z pôvodnej farby ostane, vary = veľkoplošné kolísanie jasu.
       box = premietanie zo šiestich strán (steny). dosky = ('x'|'y'|'z', šírka v m): škáry medzi doskami kolmo na danú os."""
    key = (name, folder, tile, color, keep, rough_mul, rough_add, normal, box, vary, rot, spec, dosky)
    if key in MATC: return MATC[key]
    m, nt, b = novy(name); N, L = nt.nodes, nt.links; b.inputs['Specular IOR Level'].default_value = spec
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / tile,) * 3; mp.inputs['Rotation'].default_value = (0, 0, rot); L.new(tc.outputs['Object'], mp.inputs['Vector'])
    fc, fn, fr, fa = tex_set(folder)
    def T(path, cs):
        t = N.new('ShaderNodeTexImage'); t.image = load_img(path, cs)
        if box: t.projection = 'BOX'; t.projection_blend = 0.3
        L.new(mp.outputs['Vector'], t.inputs['Vector']); return t
    tcol = T(fc, 'sRGB'); col = tcol.outputs['Color']
    if color:
        mean = img_mean(tcol.image); tgt = lin(color); col = mix(nt, 'MULTIPLY', 1.0, col, [(1 - keep) * tgt[i] / max(1e-4, mean[i]) + keep for i in range(3)])
    if fa: col = mix(nt, 'MULTIPLY', ao_f, col, T(fa, 'Non-Color').outputs['Color'])
    if vary: col = mix(nt, 'MULTIPLY', 1.0, col, rozsah(nt, sum_(nt, mp.outputs['Vector'], vary_scale * tile), .3, .7, 1 - vary, 1 + vary * .6))
    nrm = None
    if fn and normal:
        nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = normal; L.new(T(fn, 'Non-Color').outputs['Color'], nm.inputs['Color']); nrm = nm.outputs['Normal']
    if dosky:
        sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0]); d = mat_op(nt, 'DIVIDE', sp.outputs['xyz'.index(dosky[0])], dosky[1]); fr_ = mat_op(nt, 'FRACT', d)
        okraj = mat_op(nt, 'MINIMUM', fr_, mat_op(nt, 'SUBTRACT', 1.0, fr_)); skara = rozsah(nt, okraj, .0, .035 * .14 / dosky[1] + .012, 0, 1, True)
        cislo = N.new('ShaderNodeTexWhiteNoise'); cislo.noise_dimensions = '1D'; L.new(mat_op(nt, 'FLOOR', d), cislo.inputs['W'])
        col = mix(nt, 'MULTIPLY', 1.0, col, rozsah(nt, cislo.outputs['Value'], 0, 1, .8, 1.12)); col = mix(nt, 'MULTIPLY', 1.0, col, rozsah(nt, skara, 0, 1, .22, 1))
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .8; bp.inputs['Distance'].default_value = .012; L.new(skara, bp.inputs['Height'])
        if nrm: L.new(nrm, bp.inputs['Normal'])
        nrm = bp.outputs['Normal']
    L.new(col, b.inputs['Base Color'])
    if fr: L.new(mat_op(nt, 'MULTIPLY_ADD', T(fr, 'Non-Color').outputs['Color'], rough_mul, rough_add, True), b.inputs['Roughness'])
    if nrm: L.new(nrm, b.inputs['Normal'])
    MATC[key] = m; return m
def plain(name, color, rough=0.5, metal=0.0, spec=0.5, coat=0.0, emit=0.0):
    key = (name, color, rough, metal, spec, coat, emit)
    if key in MATC: return MATC[key]
    m, nt, b = novy(name); c = lin(color); b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Specular IOR Level'].default_value = spec; b.inputs['Coat Weight'].default_value = coat
    if emit: b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = emit
    MATC[key] = m; return m
def OMIETKA(c=FARBY['biela']): return pbr('omietka ' + c, 'omietka', 2.0, color=c, keep=.12, box=True, vary=.05, normal=.6)
def DREVO(c=FARBY['smrekovec'], tile=1.0): return pbr('drevo ' + c, 'drevo', tile, color=c, keep=.1, box=True, vary=.07, ao_f=.3)
def DOSKY(farba, smer='vodorovne', sirka=.14, skara=.006, kresba=.16, rozptyl=.16, dlzka=0.0, rough=.62):
    """Dosky z kresby, bez fotky. smer: 'vodorovne' (obklad naležato), 'zvislo' (obklad nastojato, os berie podľa natočenia steny),
       'x' / 'y' = podlaha, dosky bežia pozdĺž danej osi. dlzka > 0: čelné spoje po toľkých metroch, v každom rade posunuté."""
    key = ('dosky', farba, smer, sirka, skara, kresba, rozptyl, dlzka, rough)
    if key in MATC: return MATC[key]
    m, nt, b = novy('dosky %s %s' % (farba, smer)); N, L = nt.nodes, nt.links; tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0]); X, Y, Z = sp.outputs[0], sp.outputs[1], sp.outputs[2]
    if smer == 'vodorovne': v, u = Z, mat_op(nt, 'ADD', X, Y)
    elif smer == 'zvislo':
        nn = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Normal'], nn.inputs[0]); kx = mat_op(nt, 'GREATER_THAN', mat_op(nt, 'ABSOLUTE', nn.outputs[0]), mat_op(nt, 'ABSOLUTE', nn.outputs[1]))
        v = mat_op(nt, 'ADD', mat_op(nt, 'MULTIPLY', Y, kx), mat_op(nt, 'MULTIPLY', X, mat_op(nt, 'SUBTRACT', 1.0, kx))); u = Z
    else: v, u = (Y, X) if smer == 'x' else (X, Y)
    d = mat_op(nt, 'DIVIDE', v, sirka); cis = mat_op(nt, 'FLOOR', d); f = mat_op(nt, 'FRACT', d); wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '1D'
    okraj = mat_op(nt, 'MULTIPLY', mat_op(nt, 'MINIMUM', f, mat_op(nt, 'SUBTRACT', 1.0, f)), sirka)
    if dlzka:
        w0 = N.new('ShaderNodeTexWhiteNoise'); w0.noise_dimensions = '1D'; L.new(cis, w0.inputs['W']); uu = mat_op(nt, 'ADD', mat_op(nt, 'DIVIDE', u, dlzka), w0.outputs['Value']); fu = mat_op(nt, 'FRACT', uu)
        okraj = mat_op(nt, 'MINIMUM', okraj, mat_op(nt, 'MULTIPLY', mat_op(nt, 'MINIMUM', fu, mat_op(nt, 'SUBTRACT', 1.0, fu)), dlzka)); cis = mat_op(nt, 'ADD', mat_op(nt, 'MULTIPLY', cis, 17.0), mat_op(nt, 'FLOOR', uu))
    L.new(cis, wn.inputs['W']); r1 = wn.outputs['Value']; cx = N.new('ShaderNodeCombineXYZ'); L.new(mat_op(nt, 'MULTIPLY_ADD', u, 1.3, mat_op(nt, 'MULTIPLY', r1, 60.0)), cx.inputs[0]); L.new(mat_op(nt, 'MULTIPLY', v, 38.0), cx.inputs[1]); L.new(mat_op(nt, 'MULTIPLY', r1, 91.0), cx.inputs[2])
    zrno = sum_(nt, cx.outputs[0], 1.0, 5, .62); velky = sum_(nt, tc.outputs['Object'], .35, 3); c = lin(farba)
    col = mix(nt, 'MULTIPLY', 1.0, c, rozsah(nt, zrno, .3, .72, 1 - kresba * 1.6, 1 + kresba * .8)); col = mix(nt, 'MULTIPLY', 1.0, col, rozsah(nt, r1, 0, 1, 1 - rozptyl, 1 + rozptyl * .7)); col = mix(nt, 'MULTIPLY', 1.0, col, rozsah(nt, velky, .3, .7, .88, 1.08))
    sk = rozsah(nt, okraj, skara * .5, skara * .5 + .004, 0, 1, True); col = mix(nt, 'MULTIPLY', 1.0, col, rozsah(nt, sk, 0, 1, .16, 1)); L.new(col, b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .7; bp.inputs['Distance'].default_value = .006; L.new(mat_op(nt, 'ADD', sk, mat_op(nt, 'MULTIPLY', zrno, .12)), bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    L.new(rozsah(nt, zrno, .3, .7, rough + .1, rough - .08), b.inputs['Roughness']); b.inputs['Specular IOR Level'].default_value = .35; MATC[key] = m; return m
def OBKLAD(c=FARBY['smrekovec'], smer='zvislo', sirka=.14): return DOSKY(c, smer, sirka)                                   # fasádny obklad
def PALUBA(c=FARBY['sive-drevo'], smer='x', sirka=.145): return DOSKY(c, smer, sirka, .007, .14, .14, 3.6, .7)              # terasa, mólo, chodník
def PLECH(c=FARBY['strecha']): return pbr('plech ' + c, 'plech-strecha', 2.0, color=c, keep=.15, box=True, vary=.05, rough_mul=.8)
def BETON(c=FARBY['betonova']): return pbr('beton ' + c, 'beton', 2.0, color=c, keep=.3, box=True, vary=.07)
def DLAZBA(c='#b9b3a7', tile=2.0): return pbr('dlazba ' + c, 'dlazba', tile, color=c, keep=.4, vary=.08)
def KAMEN(c=FARBY['kamen']): return pbr('kamen ' + c, 'beton', .8, color=c, keep=.5, box=True, vary=.15)
def KOV(c='#8d9296', rough=.38): return plain('kov ' + c, c, rough, 1.0)
def LAK(c, rough=.35): return plain('lak ' + c, c, rough, 0.0, .5, .3)
def SKLO_TMAVE():                                # okno z diaľky: odraz oblohy a za ním tušiť tmavú izbu so svetlejším závesom
    key = ('sklo tmave',)
    if key in MATC: return MATC[key]
    m, nt, b = novy('sklo tmave'); tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(mix(nt, 'MIX', rozsah(nt, sum_(nt, tc.outputs['Object'], 2.2, 2, .5), .42, .62, 0, 1, True), lin('#141a1d'), lin('#262a2b')), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .03; b.inputs['Specular IOR Level'].default_value = .9; MATC[key] = m; return m
def sklo_uzly(nt, farba, krytie, drsnost=.01, sila=.9):
    """Tenké sklo z oboch strán rovnaké: priesvitné, k okraju pohľadu čoraz viac odráža oblohu (uzol Fresnel je odzadu úplný odraz a tabuľa sčernie). farba = lineárna."""
    N, L = nt.nodes, nt.links; v = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); [N.remove(n) for n in list(N) if n != v]; lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*farba, 1); gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = max(.01, drsnost); gl.inputs[0].default_value = (.95, .97, .97, 1)
    ms = N.new('ShaderNodeMixShader'); L.new(mat_op(nt, 'MULTIPLY_ADD', mat_op(nt, 'POWER', lw.outputs['Facing'], 4.0), sila, krytie, True), ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(gl.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], v.inputs['Surface'])
def sklo(meno='sklo', farba='#eef4f2', drsnost=0.0, krytie=.18):
    """Okno, cez ktoré vidno dnu: lacné (priesvitné + odraz oblohy), bez lomu svetla."""
    key = ('sklo', meno, farba, drsnost, krytie)
    if key not in MATC: m, nt, b = novy(meno); sklo_uzly(nt, lin(farba), krytie, drsnost); MATC[key] = m
    return MATC[key]
def latka(meno, farba, presvit=.35, rough=.85):
    """Plátno, stanovina, markíza: presvitá cez ňu svetlo."""
    key = ('latka', meno, farba, presvit)
    if key in MATC: return MATC[key]
    m, nt, b = novy(meno); N, L = nt.nodes, nt.links; c = (*lin(farba), 1); b.inputs['Base Color'].default_value = c; b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = .25
    tl = N.new('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value = c; ms = N.new('ShaderNodeMixShader'); ms.inputs[0].default_value = presvit; L.new(b.outputs[0], ms.inputs[1]); L.new(tl.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], next(n for n in N if n.type == 'OUTPUT_MATERIAL').inputs['Surface']); MATC[key] = m; return m
def SVETLO(c='#ffd9a0', sila=6.0):
    """Svietiaca plocha. Cez deň matné sklo s náznakom teplého svetla; večer sa zosilní podľa mena „svetlo …“, pomer síl medzi lampami drží vlastnosť materiálu „vecer“."""
    key = ('svetlo', c, sila)
    if key not in MATC: m, nt, b = novy('svetlo %s %g' % (c, sila)); e = lin(c); b.inputs['Base Color'].default_value = (*[.42 * q + .16 for q in e], 1); b.inputs['Roughness'].default_value = .45; b.inputs['Emission Color'].default_value = (*e, 1); b.inputs['Emission Strength'].default_value = min(.3, .06 * sila); m['vecer'] = float(sila); MATC[key] = m
    return MATC[key]

# ---------------------------------------------------------------- geometria
TPL = {}
def tpl(kind, *par):
    if (kind, par) not in TPL:
        bm = bmesh.new()
        if kind == 'cube': bmesh.ops.create_cube(bm, size=1.0)
        elif kind == 'cyl': bmesh.ops.create_cone(bm, cap_ends=True, segments=par[0], radius1=1, radius2=1, depth=1)
        else: bmesh.ops.create_icosphere(bm, subdivisions=par[0], radius=1.0)
        bm.verts.index_update(); TPL[(kind, par)] = (np.array([v.co[:] for v in bm.verts], np.float64), np.array([v.index for f in bm.faces for v in f.verts], np.int64), np.array([len(f.verts) for f in bm.faces], np.int64)); bm.free()
    return TPL[(kind, par)]
def TR(p): return Matrix.Translation(Vector(p))
def RZ(rad): return Matrix.Rotation(rad, 4, 'Z')
def RX(rad): return Matrix.Rotation(rad, 4, 'X')
def RY(rad): return Matrix.Rotation(rad, 4, 'Y')
def DG(sx, sy, sz): return Matrix.Diagonal((sx, sy, sz, 1))
class GB:
    """Stavba siete po kusoch: g = GB(); g.box(...); g.cyl(...); o = g.obj('meno', kolekcia). s.bm = bmesh na ručné vrcholy a steny."""
    def __init__(s): s.mats = []; s.V = []; s.L = []; s.T = []; s.M = []; s.n = 0; s._bm = None
    @property
    def bm(s):
        if s._bm is None: s._bm = bmesh.new()
        return s._bm
    def empty(s): return not s.V and (s._bm is None or not s._bm.verts)
    def mi(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def _add(s, v, loops, tot, i): s.V.append(v); s.L.append(loops + s.n); s.T.append(tot); s.M.append(np.full(len(tot), i, np.int64)); s.n += len(v)
    def _put(s, t, mt, m, v=None):
        v0, l, n = t; A = np.array(mt, np.float64); s._add((v0 if v is None else v) @ A[:3, :3].T + A[:3, 3], l, n, s.mi(m))
    def box(s, c, sx, sy, z0, z1, ang_rad, m): s._put(tpl('cube'), TR((c[0], c[1], (z0 + z1) / 2)) @ RZ(ang_rad) @ DG(sx, sy, z1 - z0), m)      # c = (x, y) stredu
    def mat_box(s, mt, m): s._put(tpl('cube'), mt, m)                                       # jednotková kocka cez maticu
    def cyl(s, mt, r1, r2, h, seg, m):                                                      # valec/kužeľ výšky h so stredom v počiatku matice, os Z; r1 dole, r2 hore
        t = tpl('cyl', seg); v = t[0].copy(); r = np.where(v[:, 2] < 0, r1, r2); v[:, 0] *= r; v[:, 1] *= r; v[:, 2] *= h; s._put(t, mt, m, v)
    def ball(s, mt, rad, m, sub=2): s._put(tpl('ball', sub), mt, m, tpl('ball', sub)[0] * rad)
    def quad(s, pts, m): s._add(np.array([tuple(p) for p in pts], np.float64), np.arange(len(pts)), np.array([len(pts)]), s.mi(m))
    def hranol(s, pts, z0, z1, m, m_bok=None, dno=False):                                   # zvislý hranol nad mnohouholníkom [(x, y)…] proti smeru hodín
        n = len(pts); s.quad([(*p, z1) for p in pts], m)
        for i in range(n): a, b = pts[i], pts[(i + 1) % n]; s.quad([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], m_bok or m)
        if dno: s.quad([(*p, z0) for p in reversed(pts)], m)
    def rura(s, body, r, m, seg=8):                                                         # rúrka po lomenej čiare; r = číslo alebo zoznam polomerov
        B = [Vector(p) for p in body]; n = len(B); rr = r if hasattr(r, '__len__') else [r] * n; V = []; up = Vector((0, 0, 1))
        for i, p in enumerate(B):
            t = (B[min(i + 1, n - 1)] - B[max(i - 1, 0)]).normalized(); a = t.cross(up if abs(t.z) < .95 else Vector((1, 0, 0))).normalized(); b = t.cross(a)
            V += [p + (a * math.cos(2 * math.pi * k / seg) + b * math.sin(2 * math.pi * k / seg)) * rr[i] for k in range(seg)]
        F = [[i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k] for i in range(n - 1) for k in range(seg)]
        s._add(np.array([v[:] for v in V], np.float64), np.array([x for f in F for x in f], np.int64), np.full(len(F), 4, np.int64), s.mi(m))
    def siet(s, V, F, m):                                                                   # hotové polia: V (n, 3), F zoznam stien alebo pole (k, 3|4)
        V = np.asarray(V, np.float64)
        if isinstance(F, np.ndarray): l, t = F.ravel().astype(np.int64), np.full(len(F), F.shape[1], np.int64)
        else: l, t = np.array([x for f in F for x in f], np.int64), np.array([len(f) for f in F], np.int64)
        s._add(V, l, t, s.mi(m))
    def pripoj(s, g, mt):                                                                   # iný GB cez maticu (opakované diely)
        A = np.array(mt, np.float64); mp = [s.mi(m) for m in g.mats]; k0 = 0
        for v, l, t, mm in zip(g.V, g.L, g.T, g.M): s.V.append(v @ A[:3, :3].T + A[:3, 3]); s.L.append(l - k0 + s.n); s.T.append(t); s.M.append(np.array([mp[i] for i in mm], np.int64)); s.n += len(v); k0 += len(v)
    def mesh(s, name, smooth=False):
        if s._bm is not None and s._bm.verts:
            bm = s._bm; bm.verts.index_update(); i0 = s.n; s.V.append(np.array([v.co[:] for v in bm.verts], np.float64)); s.n += len(bm.verts)
            if bm.faces: s.L.append(np.array([v.index for f in bm.faces for v in f.verts], np.int64) + i0); s.T.append(np.array([len(f.verts) for f in bm.faces], np.int64)); s.M.append(np.array([f.material_index for f in bm.faces], np.int64))
        if s._bm is not None: s._bm.free(); s._bm = None
        me = bpy.data.meshes.new(name); V, L, T, M_ = (np.concatenate(q) if q else np.zeros(0) for q in (s.V, s.L, s.T, s.M))
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(len(L)); me.loops.foreach_set('vertex_index', L.astype(np.int32)); me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', (np.cumsum(T) - T).astype(np.int32))
        for m in s.mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', M_.astype(np.int32)); me.polygons.foreach_set('use_smooth', np.full(len(T), smooth, bool)); me.update(calc_edges=True); me.validate(); return me
    def obj(s, name, coll_, smooth=False): o = bpy.data.objects.new(name, s.mesh(name, smooth)); coll_.objects.link(o); return o
def poloz(o, x, y, z=0.0, ang=0.0, sc=1.0):      # ang v stupňoch proti smeru hodín
    o.location = (x, y, z); o.rotation_euler = (0, 0, math.radians(ang)); o.scale = (sc, sc, sc) if not hasattr(sc, '__len__') else sc; return o
def kopia(me, meno, kolekcia, x, y, z=0.0, ang=0.0, sc=1.0):
    """Ďalší objekt nad tou istou sieťou (Cycles ju drží v pamäti raz)."""
    o = bpy.data.objects.new(meno, me); kolekcia.objects.link(o); return poloz(o, x, y, z, ang, sc)
def body(meno, zdroje, P_, kolekcia, rot=None, sc=None, idx=None, mierka3=None):
    """Tisíce inštancií cez geometry nodes. zdroje = zoznam objektov (jeden mesh = jeden druh), P_ = (n, 3), rot = otočenie okolo Z v radiánoch (n) alebo eulery (n, 3), sc = mierka (n), idx = ktorý zdroj (n)."""
    P_ = np.asarray(P_, np.float32).reshape(-1, 3); n = len(P_); me = bpy.data.meshes.new(meno); me.vertices.add(n); me.vertices.foreach_set('co', P_.ravel())
    rot = np.zeros((n, 3), np.float32) if rot is None else np.asarray(rot, np.float32); rot = np.stack([np.zeros(n), np.zeros(n), rot], 1).astype(np.float32) if rot.ndim == 1 else rot
    s3 = np.asarray(mierka3, np.float32) if mierka3 is not None else np.repeat((np.ones(n) if sc is None else np.asarray(sc)).astype(np.float32)[:, None], 3, 1)
    me.attributes.new('otoc', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', rot.ravel()); me.attributes.new('mierka', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', s3.ravel())
    me.attributes.new('druh', 'INT', 'POINT').data.foreach_set('value', (np.zeros(n, np.int32) if idx is None else np.asarray(idx, np.int32)))
    c = bpy.data.collections.new(meno + ' zdroj')                      # poradie zdrojov drží abecedné meno detí
    for i, z in enumerate(zdroje): o = bpy.data.objects.new('%s z%03d' % (meno, i), z.data); c.objects.link(o)
    ng, gi, go = new_group(meno); L = ng.links; ci = node(ng, 'GeometryNodeCollectionInfo'); ci.transform_space = 'ORIGINAL'; sock(ci, 'Collection').default_value = c; sock(ci, 'Separate Children').default_value = True; sock(ci, 'Reset Children').default_value = True
    iop = node(ng, 'GeometryNodeInstanceOnPoints'); mtp = node(ng, 'GeometryNodeMeshToPoints'); L.new(gi.outputs[0], mtp.inputs[0]); L.new(mtp.outputs[0], sock(iop, 'Points')); L.new(sock(ci, 'Instances', out=True), sock(iop, 'Instance')); sock(iop, 'Pick Instance').default_value = True
    def atr(nm, typ, kd): a = node(ng, 'GeometryNodeInputNamedAttribute', data_type=typ); sock(a, 'Name').default_value = nm; return next(s for s in a.outputs if s.name == 'Attribute' and s.enabled)
    L.new(atr('druh', 'INT', None), sock(iop, 'Instance Index')); L.new(atr('otoc', 'FLOAT_VECTOR', None), sock(iop, 'Rotation')); L.new(atr('mierka', 'FLOAT_VECTOR', None), sock(iop, 'Scale')); L.new(sock(iop, 'Instances', out=True), go.inputs[0])
    o = bpy.data.objects.new(meno, me); kolekcia.objects.link(o); o.modifiers.new('body', 'NODES').node_group = ng; return o
def v_poly(p, poly):
    x, y = p; c = False; j = len(poly) - 1
    for i in range(len(poly)):
        (xi, yi), (xj, yj) = poly[i], poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: c = not c
        j = i
    return c
def od_ciary(p, pts):                            # vzdialenosť bodu od lomenej čiary
    q = np.asarray(pts, float); a, b = q[:-1], q[1:]; d = b - a; t = np.clip(((np.asarray(p, float) - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1); return float(np.hypot(*(a + d * t[:, None] - np.asarray(p, float)).T).min())

# ---------------------------------------------------------------- svetlo, kamera, render
def _obloha_mapy(f, strop, mraky):
    """Z HDRI spraví: oblohu bez slnka (jas orezaný na strop), odrazovú oblohu (čistá modrá po výškach + trocha mrakov), ožiarenie slnkom (RGB) a stĺpec slnka."""
    im = bpy.data.images.load(f); w, h = im.size; px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im); c = px.reshape(h, w, 4)[..., :3].astype(np.float64)
    j = c @ np.array([.2126, .7152, .0722]); iy, ix = np.unravel_index(np.argmax(j), (h, w)); el = ((np.arange(h) + .5) / h - .5) * math.pi; om = (2 * math.pi / w) * (math.pi / h) * np.cos(el)[:, None]
    o = c * np.minimum(1, strop / np.maximum(j, 1e-6))[..., None]; E = ((c - o) * om[..., None]).sum((0, 1)); cista = np.empty((h, 3))
    for y in range(h):                                                              # farba bezoblačnej oblohy v tejto výške = tmavšia polovica bodov
        q = j[y] <= np.median(j[y]); cista[y] = o[y][q].mean(0)
    k = np.exp(-.5 * (np.arange(-24, 25) / 8.0 * 512 / h) ** 2); k /= k.sum(); cista = np.stack([np.convolve(np.pad(cista[:, i], 24, 'edge'), k, 'valid') for i in range(3)], 1); jo = o @ np.array([.2126, .7152, .0722]); jc = cista @ np.array([.2126, .7152, .0722])
    od = cista[:, None] * (1 + mraky * np.clip(jo / np.maximum(jc[:, None], 1e-6) - 1, -.5, 2.5))[..., None]; od[el < math.radians(1.5)] = cista[np.searchsorted(el, math.radians(3))]
    def obraz(meno, a):
        i = bpy.data.images.new(meno, w, h, alpha=False, float_buffer=True); i.colorspace_settings.name = 'Linear Rec.709'; i.pixels.foreach_set(np.concatenate([a, np.ones((h, w, 1))], 2).astype(np.float32).ravel()); i.update(); i.pack(); return i
    return obraz('obloha bez slnka', o), obraz('obloha odraz', od), E, (ix + .5) / w
def svetlo(az=SLNKO_AZ, sila=1.0, hdri='1k', hladina=None, strop=3.0, mraky=.22, uhol=.75):
    """Denná obloha z HDRI (kloofendal), slnko otočené na azimut az. Slnko je z oblohy vybraté a svieti ním lampa (menej šumu);
    lesklé odrazy vidia oblohu takmer bez mrakov. hladina = objekt jazera: dostane vlastné slnko bez odlesku, aby v smere k slnku nebola voda prepálená."""
    sc = bpy.context.scene; f = glob.glob(os.path.join(ASSETS, 'hdri', '*.exr' if hdri == '4k' else '*.hdr'))[0]; zak, odr, E, u = _obloha_mapy(f, strop, mraky)
    for o in [o for o in bpy.data.objects if o.name.startswith('slnko') and o.type == 'LIGHT']: bpy.data.objects.remove(o)
    w = bpy.data.worlds.new('obloha'); sc.world = w; w.use_nodes = True; nt = w.node_tree; N, L = nt.nodes, nt.links; tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); a0 = (.5 - u) * 2 * math.pi
    mp.inputs['Rotation'].default_value = (0, 0, a0 - math.radians(90 - az)); L.new(tc.outputs['Generated'], mp.inputs['Vector']); e = []
    for i in (zak, odr): n = N.new('ShaderNodeTexEnvironment'); n.image = i; L.new(mp.outputs['Vector'], n.inputs['Vector']); e.append(n.outputs['Color'])
    bg = next(n for n in N if n.type == 'BACKGROUND'); lp = N.new('ShaderNodeLightPath'); L.new(mix(nt, 'MIX', lp.outputs['Is Glossy Ray'], e[0], e[1]), bg.inputs['Color']); bg.inputs['Strength'].default_value = sila
    m = float(E.max()); sm = Vector((math.cos(math.radians(90 - az)) * math.cos(math.radians(SLNKO_EL)), math.sin(math.radians(90 - az)) * math.cos(math.radians(SLNKO_EL)), math.sin(math.radians(SLNKO_EL))))
    def lampa(meno):
        l = bpy.data.lights.new(meno, 'SUN'); l.energy = m * sila; l.color = [float(x) / m for x in E]; l.angle = math.radians(uhol); o = bpy.data.objects.new(meno, l); sc.collection.objects.link(o); o.rotation_euler = sm.to_track_quat('Z', 'Y').to_euler(); return o
    a = lampa('slnko'); print('[foto] slnko %.2f W/m2, farba %s' % (m * sila, ' '.join('%.2f' % x for x in a.data.color)), flush=True)
    if hladina:
        b = lampa('slnko voda'); b.visible_glossy = False
        for o, stav in ((a, 'EXCLUDE'), (b, 'INCLUDE')): k = bpy.data.collections.new(o.name + ' komu'); k.objects.link(hladina); o.light_linking.receiver_collection = k; k.collection_objects[0].light_linking.link_state = stav
    return w
def kamera(oko, ciel, fov=40.0, os_y=True):
    """fov = zvislý uhol v stupňoch."""
    sc = bpy.context.scene; cd = bpy.data.cameras.new('kamera'); cd.sensor_fit = 'VERTICAL'; cd.angle_y = math.radians(fov); cd.clip_start = .05; cd.clip_end = 6000; o = bpy.data.objects.new('kamera', cd); sc.collection.objects.link(o)
    o.location = oko; o.rotation_euler = (Vector(ciel) - Vector(oko)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = o; return o
def nastav_render(w, h, vz=24, expo=.6, prah=.03):
    sc = bpy.context.scene; r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; cy = sc.cycles; cy.device = 'CPU'; cy.samples = vz; cy.use_adaptive_sampling = True; cy.adaptive_threshold = prah
    cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 6; cy.diffuse_bounces = 2; cy.glossy_bounces = 3; cy.transmission_bounces = 4; cy.transparent_max_bounces = 24; cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 8
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = expo
    for look in ('AgX - Medium High Contrast', 'Medium High Contrast'):
        try: sc.view_settings.look = look; break
        except Exception: pass
def render(cesta, w=1200, h=800, vz=24, expo=.6):
    """Skúšobný záber do PNG (cesta relatívne k kempy/lekno/out)."""
    p = cesta if os.path.isabs(cesta) else os.path.join(OUT, cesta); os.makedirs(os.path.dirname(p), exist_ok=True); nastav_render(w, h, vz, expo); r = bpy.context.scene.render
    try: r.image_settings.media_type = 'IMAGE'
    except Exception: pass
    r.image_settings.file_format = 'PNG'; r.filepath = p; t = time.time(); bpy.ops.render.render(write_still=True); print('[foto] ZABER %s %d×%d, %d vz., %.0f s' % (p, w, h, vz, time.time() - t), flush=True)
def zem(farba='#7f9450', r=60.0):                # jednoduchá zem do skúšobných záberov (nie do scény)
    g = GB(); g.quad([(-r, -r, 0), (r, -r, 0), (r, r, 0), (-r, r, 0)], pbr('skusobna trava', 'trava', 2.5, color=farba, keep=.35, vary=.25, spec=.12)); return g.obj('skusobna zem', kol('skuska'))
def stat():
    """Počty trojuholníkov na sieť a inštancií, spolu odhad pamäte."""
    q = {}
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.users_collection: q.setdefault(o.data.name, [0, 0]); q[o.data.name][0] = sum(len(p.vertices) - 2 for p in o.data.polygons) if len(o.data.polygons) < 400000 else len(o.data.polygons); q[o.data.name][1] += 1
    for k, (t, n) in sorted(q.items(), key=lambda x: -x[1][0])[:40]: print('[stat] %-34s %8d troj. × %d' % (k[:34], t, n))
    print('[stat] spolu %d sieti, %d trojuholnikov (unikatne)' % (len(q), sum(v[0] for v in q.values())), flush=True)
