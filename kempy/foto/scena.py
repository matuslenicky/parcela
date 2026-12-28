# Fotorealistický záber kempu (Cycles): rovnaké súradnice ako 3D prehliadka, ale skutočné materiály, tráva po trsoch,
# stromy a tuje z naskenovaných listov (CC0, Poly Haven) a svetlo z fotky oblohy.
#   blender -b --factory-startup -P kempy/foto/scena.py -- kempy/pullmann --at M2 --toward b3 [--look 315] [--h 1.6]
#           [--pano] [--res 1500x1000] [--samples 96] [--lens 24] [--sun 225] [--zostava kempy/foto/zostava-pullmann.json]
#           [--out kempy/foto/out/m2.png] [--save kempy/foto/out/m2.blend] [--no-render]
# Podklady: kempy/foto/assets (python kempy/foto/stiahni.py …), textúry povrchov kempy/textury-zdroj.
import bpy, bmesh, json, math, os, random, sys, glob, time
import numpy as np
from mathutils import Vector, Matrix, Euler

T0 = time.time()
import builtins, ctypes
class PMC(ctypes.Structure): _fields_ = [('cb', ctypes.c_ulong), ('pf', ctypes.c_ulong)] + [(n, ctypes.c_size_t) for n in ('pw', 'ws', 'a', 'b', 'c', 'd', 'page', 'ppage', 'priv')]
def mem():                                                  # pamäť procesu v MB
    c = PMC(); c.cb = ctypes.sizeof(c); k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = ctypes.c_void_p
    ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(k.GetCurrentProcess()), ctypes.byref(c), c.cb); return c.priv / 2**20
def print(*a, **k): builtins.print(*a, '| %.0f MB' % mem(), flush=True, **k)      # priebeh do logu hneď, aj s pamäťou
argv = sys.argv[sys.argv.index('--') + 1:]
HERE = os.path.dirname(os.path.abspath(__file__)); KEMPY = os.path.dirname(HERE); ASSETS = os.path.join(HERE, 'assets')
CAMPDIR = os.path.abspath(argv[0])
O = {'at': None, 'cam': None, 'toward': None, 'look': None, 'h': 1.6, 'pano': False, 'res': '1500x1000', 'samples': 96, 'lens': 24.0,
     'sun': 225.0, 'zostava': None, 'out': None, 'save': None, 'render': True, 'radius': 36.0, 'expo': 0.25, 'grass': 1.0, 'pitch': 0.0, 'stat': False, 'tex': 0, 'lite': False, 'probe': None, 'zabery': None, 'gpu': False, 'bl': 0.0, 'tiene': None, 'hodiny': None, 'tres': None}
k = 1
while k < len(argv):
    a = argv[k].lstrip('-').replace('-', '_')
    if a == 'cycles_print_stats': pass
    elif a in ('pano', 'stat', 'lite', 'gpu'): O[a] = True
    elif a == 'no_render': O['render'] = False
    else: O[a] = argv[k + 1]; k += 1
    k += 1
for f in ('h', 'lens', 'sun', 'radius', 'expo', 'grass', 'pitch', 'bl'): O[f] = float(O[f])
O['samples'] = int(O['samples']); O['tex'] = int(O['tex'])
if O['lite']: O['tex'] = O['tex'] or 1024; O['grass'] *= 0.3; O['radius'] = min(O['radius'], 24.0)      # skúška rozmiestnenia popri inej práci: málo pamäte
slug = os.path.basename(CAMPDIR.rstrip('/\\'))
sys.path.insert(0, os.path.join(KEMPY, 'stavebnica')); KRASA_BEZ = set(filter(None, os.environ.get('KRASA_BEZ', '').split(','))); KRASA_LEN = set(filter(None, os.environ.get('KRASA_LEN', '').split(',')))
def krasa(meno):                                             # podrobná verzia časti scény (krasa/<meno>.py) v tom istom priestore mien; True = spustená. KRASA_BEZ=vsetko vráti pôvodnú scénu
    f = os.path.join(HERE, 'krasa', meno + '.py')
    if slug != 'pullmann' or KRASA_BEZ & {meno, 'vsetko'} or (KRASA_LEN and meno not in KRASA_LEN) or not os.path.exists(f): return False
    t = time.time(); exec(compile(open(f, encoding='utf-8').read(), f, 'exec'), globals()); print('[foto] krasa %s %.0f s' % (meno, time.time() - t)); return True
random.seed(11)

# ---------------------------------------------------------------- 1. základ z build_camp.py (terén, cesty, plochy, vozidlá)
PODKLAD = os.path.join(CAMPDIR, 'podklad-foto.json')       # zmrazený camp.json z 15. 12. 2026: opravy-pullmann.py naň siaha poradím prvkov a tie isté opravy sú od 16. 12. už aj v make-camp.js
D0 = json.load(open(PODKLAD if os.path.exists(PODKLAD) else os.path.join(CAMPDIR, 'camp.json'), encoding='utf-8'))
OPRAVY = os.path.join(HERE, 'opravy-%s.py' % slug)
if os.path.exists(OPRAVY): exec(compile(open(OPRAVY, encoding='utf-8').read(), OPRAVY, 'exec'), {'D': D0, 'HERE': HERE})
PARC = {p['id']: p for p in D0['parcels']}
S0 = D0['pxPerM']
def parcel_px(pid, x, y):
    p = PARC[pid]; a = -math.radians(p['ang']); dx, dy = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
    return [p['c'][0] + dx * S0, p['c'][1] - dy * S0]
props = []
if O['zostava']:
    for z in json.load(open(O['zostava'], encoding='utf-8')):
        p = PARC[z['parcel']]
        props.append({k_: v for k_, v in z.items() if k_ not in ('parcel', 'x', 'y', 'rot')} | {'c': parcel_px(z['parcel'], z.get('x', 0), z.get('y', 0)), 'ang': p['ang'] + z.get('rot', 0)})
D0['props'] = props
WORK = os.path.join(HERE, 'out', 'work-' + slug); os.makedirs(WORK, exist_ok=True)
json.dump(D0, open(os.path.join(WORK, 'camp.json'), 'w', encoding='utf-8'), ensure_ascii=False)

BC = os.path.join(KEMPY, 'build_camp.py')
src = open(BC, encoding='utf-8').read()
cut = src.index('# ---------------------------------------------------------------- world, light, cameras')
sys.argv = [sys.argv[0], '--', WORK, '--no-render', '--q', '1']
G = {'__file__': BC, '__name__': '__build_camp__'}
exec(compile(src[:cut], BC, 'exec'), G)
D, P, S, rect, ribbon = G['D'], G['P'], G['S'], G['rect'], G['ribbon']
sc = bpy.context.scene
print('[foto] základ hotový %.0f s' % (time.time() - T0))

def coll(name, parent=None, hidden=False):
    c = bpy.data.collections.new(name); (parent or sc.collection).children.link(c)
    if hidden:
        def find(lc):
            if lc.collection == c: return lc
            for ch in lc.children:
                r = find(ch)
                if r: return r
        find(bpy.context.view_layer.layer_collection).exclude = True
    return c
C_PHOTO = coll('10 Foto'); C_SRC = coll('99 Zdroje', hidden=True); C_HARD = coll('98 Tvrde povrchy', hidden=True)

# kreslené časti, ktoré sa nahradia
for o in list(bpy.data.objects):
    if o.name.startswith(('stitok ', 'stromy ', 'kriky', 'ziva ploty', 'parcela ', 'budova ', 'chatka ')):
        bpy.data.objects.remove(o, do_unlink=True)

# ---------------------------------------------------------------- 2. materiály
def node(ng, t, **kw):
    n = ng.nodes.new(t)
    for k_, v in kw.items(): setattr(n, k_, v)
    return n
def sock(n, name, kind=None, out=False):
    for s in (n.outputs if out else n.inputs):
        if s.name == name and (kind is None or s.type == kind) and getattr(s, 'enabled', True): return s
    raise KeyError((n.bl_idname, name, kind))
def new_group(name):
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    try: ng.is_modifier = True
    except Exception: pass
    gi = ng.nodes.new('NodeGroupInput'); go = ng.nodes.new('NodeGroupOutput'); return ng, gi, go
def rand(ng, kind, lo, hi, seed=0):
    r = node(ng, 'FunctionNodeRandomValue', data_type=kind); t = {'FLOAT': 'VALUE', 'INT': 'INT', 'FLOAT_VECTOR': 'VECTOR'}[kind]
    sock(r, 'Min', t).default_value = lo; sock(r, 'Max', t).default_value = hi; sock(r, 'Seed').default_value = seed
    return sock(r, 'Value', t, out=True)

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]

IMG_MEAN = {}
def load_img(path, cs):
    im = bpy.data.images.load(path, check_existing=True); im.colorspace_settings.name = cs; return im
def img_mean(im):
    if im.name not in IMG_MEAN:
        w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(-1, 4)[::7, :3]
        if im.colorspace_settings.name == 'sRGB' and not im.is_float: a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)      # body sú zakódované v sRGB, farby v materiáli lineárne
        IMG_MEAN[im.name] = a.mean(axis=0); im.buffers_free()
    return IMG_MEAN[im.name]

def tex_set(folder):
    d = os.path.join(KEMPY, 'textury-zdroj', folder)
    f = lambda k_: (glob.glob(os.path.join(d, '*_' + k_ + '_*')) or [None])[0]
    return f('farba'), f('normala'), f('drsnost'), f('ao')

MATC = {}
def pbr(name, folder, tile, color=None, keep=0.0, rough_mul=1.0, rough_add=0.0, normal=1.0, box=False, vary=0.1, vary_scale=0.07, rot=0.0, spec=0.5, ao_f=0.6):
    """Fotografická textúra v metroch (súradnice objektu = svet). color = cieľová priemerná farba (textúra dáva len detail),
       keep = koľko z pôvodnej farby textúry ostane, vary = veľkoplošné kolísanie jasu proti opakovaniu dlaždíc."""
    key = (name, color)
    if key in MATC: return MATC[key]
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links
    b = N['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = spec
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / tile,) * 3
    mp.inputs['Rotation'].default_value = (0, 0, rot)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    fc, fn, fr, fa = tex_set(folder)
    def T(path, cs):
        t = N.new('ShaderNodeTexImage'); t.image = load_img(path, cs); t.interpolation = 'Cubic' if cs != 'sRGB' else 'Linear'
        if box: t.projection = 'BOX'; t.projection_blend = 0.3
        L.new(mp.outputs['Vector'], t.inputs['Vector']); return t
    tcol = T(fc, 'sRGB'); col = tcol.outputs['Color']
    if color:
        mean = img_mean(tcol.image); tgt = lin(color)
        ratio = [(1 - keep) * tgt[i] / max(1e-4, mean[i]) + keep for i in range(3)]
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.clamp_result = False; mx.inputs['Factor'].default_value = 1
        L.new(col, sock(mx, 'A', 'RGBA')); sock(mx, 'B', 'RGBA').default_value = (*ratio, 1); col = sock(mx, 'Result', 'RGBA', out=True)
    if fa:
        ao = T(fa, 'Non-Color'); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = ao_f
        L.new(col, sock(mx, 'A', 'RGBA')); L.new(ao.outputs['Color'], sock(mx, 'B', 'RGBA')); col = sock(mx, 'Result', 'RGBA', out=True)
    if vary:
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = vary_scale * tile; nz.inputs['Detail'].default_value = 3
        L.new(mp.outputs['Vector'], nz.inputs['Vector'])
        mr = N.new('ShaderNodeMapRange'); sock(mr, 'From Min', 'VALUE').default_value = 0.3; sock(mr, 'From Max', 'VALUE').default_value = 0.7
        sock(mr, 'To Min', 'VALUE').default_value = 1 - vary; sock(mr, 'To Max', 'VALUE').default_value = 1 + vary * 0.6
        L.new(nz.outputs['Fac'], sock(mr, 'Value', 'VALUE'))
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1; mx.clamp_result = False
        L.new(col, sock(mx, 'A', 'RGBA')); L.new(sock(mr, 'Result', 'VALUE', out=True), sock(mx, 'B', 'RGBA')); col = sock(mx, 'Result', 'RGBA', out=True)
    L.new(col, b.inputs['Base Color'])
    if fr:
        r = T(fr, 'Non-Color'); mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY_ADD'; mm.inputs[1].default_value = rough_mul; mm.inputs[2].default_value = rough_add
        mm.use_clamp = True; L.new(r.outputs['Color'], mm.inputs[0]); L.new(mm.outputs['Value'], b.inputs['Roughness'])
    if fn and normal:
        n = T(fn, 'Non-Color'); nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = normal
        L.new(n.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], b.inputs['Normal'])
    MATC[key] = m; return m

def plain(name, color, rough=0.5, metal=0.0, spec=0.5, coat=0.0, emit=0.0):
    key = (name, color, rough, metal)
    if key in MATC: return MATC[key]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(color), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Specular IOR Level'].default_value = spec; b.inputs['Coat Weight'].default_value = coat
    if emit: b.inputs['Emission Color'].default_value = (*lin(color), 1); b.inputs['Emission Strength'].default_value = emit
    MATC[key] = m; return m

GRASS_GROUND = pbr('foto trava', 'trava', 2.5, color='#728a40', keep=0.35, vary=0.26, vary_scale=0.05, rough_add=0.25); GRASS_GROUND.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .12     # v protisvetle nesmie svietiť dobiela
ASF = pbr('foto asfalt', 'asfalt', 3.0, color='#98938a', keep=0.25, vary=0.16)
STRK = pbr('foto strk', 'strk', 1.5, color='#c9b89c', keep=0.3, box=True, vary=0.12)
OKRUHLIAKY = pbr('foto biele okruhliaky', 'strk', 0.9, color='#ddd8cb', keep=0.15, box=True, vary=0.08)
DLAZBA = pbr('foto dlazba', 'dlazba', 2.0, color='#bdb8ad', keep=0.4, vary=0.08)
BETON = pbr('foto beton', 'beton', 2.0, color='#c9c8c2', keep=0.3, box=True, vary=0.06)
PIESOK = pbr('foto piesok', 'strk', 0.8, color='#d8c8a2', keep=0.0, normal=0.4, vary=0.06)
HRISKO = pbr('foto hrisko', 'strk', 0.7, color='#cbc4b4', keep=0.15, normal=0.8, vary=0.1)      # svetlý štrkopiesok (A/10, A/11)
def WALL(c): return pbr('foto omietka', 'omietka', 2.0, color=c, keep=0.15, box=True, vary=0.05, normal=0.6)
def WOOD(c): return pbr('foto drevo', 'drevo', 1.0, color=c, keep=0.1, box=True, vary=0.06, ao_f=0.3)
def LARCH(c):                                # vodorovný drevený obklad: dosky 14 cm so špárou
    m = pbr('foto obklad', 'drevo', 1.3, color=c, keep=0.0, box=True, vary=0.08, ao_f=0.2); N = m.node_tree.nodes; L = m.node_tree.links
    if 'spara' in N: return m
    b = N['Principled BSDF']; col = b.inputs['Base Color'].links[0].from_socket; tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0])
    mu = N.new('ShaderNodeMath'); mu.operation = 'DIVIDE'; mu.inputs[1].default_value = 0.14; L.new(sp.outputs[2], mu.inputs[0]); fr = N.new('ShaderNodeMath'); fr.operation = 'FRACT'; L.new(mu.outputs[0], fr.inputs[0])
    gt = N.new('ShaderNodeMath'); gt.name = 'spara'; gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.09; L.new(fr.outputs[0], gt.inputs[0])
    mr = N.new('ShaderNodeMapRange'); L.new(gt.outputs[0], sock(mr, 'Value', 'VALUE')); sock(mr, 'To Min', 'VALUE').default_value = 0.16
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1; L.new(col, sock(mx, 'A', 'RGBA')); L.new(sock(mr, 'Result', 'VALUE', out=True), sock(mx, 'B', 'RGBA')); L.new(sock(mx, 'Result', 'RGBA', out=True), b.inputs['Base Color']); return m
def ROOF(c): return pbr('foto plech', 'plech-strecha', 2.0, color=c, keep=0.2, box=True, vary=0.04, rough_mul=0.8)
def PLINTH(c): return pbr('foto sokel', 'beton', 1.5, color=c, keep=0.2, box=True, vary=0.05)

def water(name, color, ripple):
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(color), 1); b.inputs['Roughness'].default_value = 0.03; b.inputs['Specular IOR Level'].default_value = 0.7
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 4
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = ripple; bp.inputs['Distance'].default_value = 0.02
    L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal']); return m
POOL = water('foto bazen', '#5cc4e4', 0.08); STREAM = water('foto potok', '#2c3f33', 0.15)
GLASS = plain('foto sklo', '#1b2226', rough=0.04, spec=0.9)
PAINT = plain('foto biela', '#efefea', 0.55)

krasa('materialy')
REMAP = {'m_outside': GRASS_GROUND, 'm_inside': GRASS_GROUND, 'm_meadow': GRASS_GROUND, 'm_bank': GRASS_GROUND, 'm_pitch': GRASS_GROUND,
         'm_asphalt': ASF, 'm_gravel': STRK, 'm_paved': DLAZBA, 'm_sand': PIESOK, 'm_play': HRISKO, 'm_poolrim': BETON,
         'm_poolwater': POOL, 'm_water': STREAM, 'm_line': PAINT, 'm_white': PAINT, 'm_stone': pbr('foto kamen', 'beton', 0.8, color='#9a978f', keep=0.5),
         'm_wood': WOOD('#9c7550'), 'm_plate': plain('foto plech dosky', '#a4a7a5', 0.5, 0.2)}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name.startswith('vozidlo'): continue
    for s in o.material_slots:
        if s.material and s.material.name in REMAP: s.material = REMAP[s.material.name]
SEVER = {'pullmann': 1430}.get(slug); OY0 = D['origin'][1]
for ri, r_ in enumerate(D.get('roads', [])):
    if not r_.get('tracks'): continue
    ob_ = bpy.data.objects.get('cesta ' + r_['name'])
    if ob_: bpy.data.objects.remove(ob_, do_unlink=True)
    mb = G['MB'](); q_ = [Vector(P(p)) for p in r_['pts']]
    for _ in range(3): q_ = [q_[0]] + [v for a_, b_ in zip(q_, q_[1:]) for v in (a_.lerp(b_, .25), a_.lerp(b_, .75))] + [q_[-1]]      # vyhladené oblúky
    os_ = [q_[0]]
    for a_, b_ in zip(q_, q_[1:]): n_ = max(1, round((b_ - a_).length / .3)); os_ += [a_.lerp(b_, (k_ + 1) / n_) for k_ in range(n_)]
    rj = random.Random(ri); KRAJE = globals().setdefault('KRAJE', [])
    def pas_(stred, kraj, z):                                     # jeden súvislý pás s nepravidelným okrajom; prekryté plochy v rovnakej výške by boli čierne
        pr = None; f_ = [rj.uniform(0, 6.28) for _ in range(4)]
        sirka = lambda k, i: (kraj[0] + kraj[1]) / 2 + (kraj[1] - kraj[0]) / 2 * (.6 * math.sin(k * .31 + f_[i]) + .4 * math.sin(k * .83 + f_[i + 2])) + rj.uniform(-.025, .025)
        for k_, c_ in enumerate(os_):
            d_ = (os_[min(len(os_) - 1, k_ + 1)] - os_[max(0, k_ - 1)]).normalized(); n_ = Vector((-d_.y, d_.x)); sev = bool(SEVER) and OY0 - c_.y * S < SEVER
            a1, a2 = sirka(k_, 0), sirka(k_, 1); zk = .004 + ri * .0015; zs = z + ri * .003
            rad_ = [(c_ + n_ * (stred + a1), zk), (c_ + n_ * (stred + a1 - .16), zs), (c_ + n_ * (stred - a2 + .16), zs), (c_ + n_ * (stred - a2), zk)]      # okraj klesá k tráve
            if pr and sev == (stred == 0):
                for i_ in range(3): mb.face([mb.bm.verts.new((v.x, v.y, zz)) for v, zz in (pr[i_ + 1], rad_[i_ + 1], rad_[i_], pr[i_])], 'gravel')
                KRAJE.extend([(rad_[0][0].x, rad_[0][0].y), (rad_[3][0].x, rad_[3][0].y)])
            pr = rad_
    pas_(0, (1.5, 1.85), .0422); pas_(.95, (.26, .52), .0422); pas_(-.95, (.26, .52), .0422)      # severný oblúk je súvislý štrk, dve koľaje sú až medzi parcelami (12-58)
    o_ = mb.obj('cesta ' + r_['name'], bpy.data.collections['02 Cesty a plochy'])
    for s_ in o_.material_slots: s_.material = STRK
# tvrdé povrchy pre trávu (kde je cesta alebo plocha, tráva nerastie)
for o in list(bpy.data.collections['02 Cesty a plochy'].objects) + [o for o in bpy.data.collections['01 Teren'].objects if o.name != 'teren']:
    C_HARD.objects.link(o)

# ---------------------------------------------------------------- 3. pomocník na geometriu
TPL = {}
def tpl(kind, *par):                             # jednotkové tvary: (vrcholy, slučky stien, dĺžky stien)
    if (kind, par) not in TPL:
        bm = bmesh.new()
        if kind == 'cube': bmesh.ops.create_cube(bm, size=1.0)
        elif kind == 'cyl': bmesh.ops.create_cone(bm, cap_ends=True, segments=par[0], radius1=1, radius2=1, depth=1)
        else: bmesh.ops.create_icosphere(bm, subdivisions=par[0], radius=1.0)
        bm.verts.index_update(); TPL[(kind, par)] = (np.array([v.co[:] for v in bm.verts], np.float64), np.array([v.index for f in bm.faces for v in f.verts], np.int64), np.array([len(f.verts) for f in bm.faces], np.int64)); bm.free()
    return TPL[(kind, par)]
class GB:
    """Stavanie siete: tvary sa ukladajú do polí (bmesh.ops prechádza pri každom volaní celú sieť, pri tisíckach kusov je to kvadratické).
       s.bm ostáva na ručné vrcholy a steny, obj() oboje spojí."""
    def __init__(s): s.mats = []; s.V = []; s.L = []; s.T = []; s.M = []; s.n = 0; s._bm = None
    @property
    def bm(s):
        if s._bm is None: s._bm = bmesh.new()
        return s._bm
    def empty(s): return not s.V and (s._bm is None or not s._bm.verts)
    def mi(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def _mark(s, verts, m):
        i = s.mi(m)
        for f in {f for v in verts for f in v.link_faces}: f.material_index = i
    def _add(s, v, loops, tot, i): s.V.append(v); s.L.append(loops + s.n); s.T.append(tot); s.M.append(np.full(len(tot), i, np.int64)); s.n += len(v)
    def _put(s, t, mt, m, v=None):
        v0, l, n = t; A = np.array(mt, np.float64); s._add((v0 if v is None else v) @ A[:3, :3].T + A[:3, 3], l, n, s.mi(m))
    def box(s, c, sx, sy, z0, z1, ang_rad, m):      # c = (x, y) metre, ang = rotácia okolo zvislice
        s._put(tpl('cube'), Matrix.Translation((c[0], c[1], (z0 + z1) / 2)) @ Matrix.Rotation(ang_rad, 4, 'Z') @ Matrix.Diagonal((sx, sy, z1 - z0, 1)), m)
    def mat_box(s, mt, m): s._put(tpl('cube'), mt, m)
    def cyl(s, mt, r1, r2, h, seg, m):
        t = tpl('cyl', seg); v = t[0].copy(); r = np.where(v[:, 2] < 0, r1, r2); v[:, 0] *= r; v[:, 1] *= r; v[:, 2] *= h; s._put(t, mt, m, v)
    def ball(s, mt, rad, m, sub=2): s._put(tpl('ball', sub), mt, m, tpl('ball', sub)[0] * rad)
    def quad(s, pts, m):
        s._add(np.array([tuple(p) for p in pts], np.float64), np.arange(len(pts)), np.array([len(pts)]), s.mi(m))
    def jitter(s, rnd, k):                          # rozhádže vrcholy, aby tvar nebol hladký
        s.V = [v + np.array([[rnd.uniform(-k, k) for _ in range(3)] for _ in range(len(v))]) for v in s.V]
    def obj(s, name, coll_, smooth=False):
        if s._bm is not None and s._bm.verts:
            bm = s._bm; bm.verts.index_update(); i0 = s.n
            s.V.append(np.array([v.co[:] for v in bm.verts], np.float64)); s.n += len(bm.verts)
            if bm.faces:
                # stále poradie stien: bmesh.ops (create_uvsphere zlučuje vrcholy cez hash adries v pamäti) dáva pri každom behu iné poradie stien
                # a začiatkov slučiek, a tým aj iné rozmiestnenie lístia (Distribute Points on Faces berie náhodu podľa poradia stien)
                F_ = [[v.index for v in f.verts] for f in bm.faces]; MI_ = [f.material_index for f in bm.faces]
                F_ = [f[f.index(min(f)):] + f[:f.index(min(f))] for f in F_]; po_ = sorted(range(len(F_)), key=F_.__getitem__)
                s.L.append(np.array([v for k in po_ for v in F_[k]], np.int64) + i0); s.T.append(np.array([len(F_[k]) for k in po_], np.int64)); s.M.append(np.array([MI_[k] for k in po_], np.int64))
        if s._bm is not None: s._bm.free()
        me = bpy.data.meshes.new(name); V, L, T, M_ = (np.concatenate(q) if q else np.zeros(0) for q in (s.V, s.L, s.T, s.M))
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(len(L)); me.loops.foreach_set('vertex_index', L.astype(np.int32))
        me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', (np.cumsum(T) - T).astype(np.int32))
        for m in s.mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', M_.astype(np.int32)); me.polygons.foreach_set('use_smooth', np.full(len(T), smooth, bool)); me.update(calc_edges=True); me.validate()
        o = bpy.data.objects.new(name, me); coll_.objects.link(o); return o

# ---------------------------------------------------------------- 4. budovy s oknami a skutočnými materiálmi
def is_wood(h):
    r, g, b = lin(h); return r > g * 1.15 and g > b      # hnedé/okrové = drevo
def footprint(b):
    c = P(b['c']); w = b['w'] / S; d = b['d'] / S; ang = b.get('ang', 0)
    return c, w, d, -math.radians(ang)

def house(b):
    st = b.get('style', {}) or {}; c, w, d, a = footprint(b); H = b['height']; ca, sa = math.cos(a), math.sin(a)
    R = lambda dx, dy: (c[0] + dx * ca - dy * sa, c[1] + dx * sa + dy * ca)
    g = GB(); typ = st.get('type', 'gable'); over = st.get('over', 0.45)
    wallc = st.get('wall', b.get('wallc') if str(b.get('wallc', '')).startswith('#') else '#efe9da')
    roofc = st.get('roof', b.get('roofc') if str(b.get('roofc', '')).startswith('#') else '#8f969a')
    wm = LARCH(wallc) if st.get('clad') else WOOD(wallc) if st.get('open') and is_wood(wallc) else WALL(wallc)
    rm = ROOF(roofc)
    if st.get('open'):                           # prístrešok/pergola: stĺpy a strecha
        postc = st.get('post', wallc); pm = WOOD(postc) if is_wood(postc) else plain('foto stlp', postc, 0.45, 0.6 if not is_wood(postc) else 0)
        nx = max(1, round(w / 3.2)); ny = max(1, round(d / 3.2)); pts = set()
        for i in range(nx + 1): pts |= {(round(-w / 2 + w * i / nx, 3), -d / 2), (round(-w / 2 + w * i / nx, 3), d / 2)}
        for j in range(ny + 1): pts |= {(-w / 2, round(-d / 2 + d * j / ny, 3)), (w / 2, round(-d / 2 + d * j / ny, 3))}
        for dx, dy in pts: g.box(R(dx * 0.96, dy * 0.96), 0.14, 0.14, 0, H - 0.18, a, pm)
        g.box(c, w + 2 * over, d + 2 * over, H - 0.18, H, a, rm)
        g.obj('budova ' + b['name'], C_PHOTO); return
    wall_h = H if typ == 'flat' else (b.get('eave') or (H * 0.62 if typ == 'gable' else H - min(1.0, d * 0.12)))
    # steny ako jeden kváder (bez spodku), sokel
    g.box(c, w, d, 0, wall_h, a, wm)
    g.box(c, w + 0.04, d + 0.04, 0, 0.38, a, PLINTH(st.get('plinth', '#5b5d5f')))
    if typ == 'flat':
        g.box(c, w + 2 * over, d + 2 * over, H - 0.02, H + 0.22, a, plain('foto atika', st.get('fascia', roofc), 0.5))
    elif typ == 'mono':                          # pultová strecha: nižšia strana vpredu (-d/2), štíty doplnené trojuholníkom
        for sx in (-w / 2, w / 2):
            p1, p2 = R(sx, -d / 2), R(sx, d / 2)
            g.quad([(p1[0], p1[1], wall_h), (p2[0], p2[1], wall_h), (p2[0], p2[1], H)], wm)
        hw, hd = w / 2 + over, d / 2 + over; slope = (H - wall_h) / d
        za, zb = wall_h - slope * over, H + slope * over
        q = [R(-hw, -hd), R(hw, -hd), R(hw, hd), R(-hw, hd)]
        for t, m in ((0.0, rm), (0.16, rm)):
            g.quad([(q[0][0], q[0][1], za + t), (q[1][0], q[1][1], za + t), (q[2][0], q[2][1], zb + t), (q[3][0], q[3][1], zb + t)], m)
        p1, p2 = R(-w / 2, d / 2), R(w / 2, d / 2)
        g.quad([(p1[0], p1[1], wall_h), (p2[0], p2[1], wall_h), (p2[0], p2[1], H), (p1[0], p1[1], H)], wm)
        zq = [za, za, zb, zb]
        for i in range(4):
            j = (i + 1) % 4; z1, z2 = zq[i], zq[j]
            g.quad([(q[i][0], q[i][1], z1), (q[j][0], q[j][1], z2), (q[j][0], q[j][1], z2 + 0.16), (q[i][0], q[i][1], z1 + 0.16)], plain('foto atika', st.get('fascia', '#3a3d40'), 0.5))
    else:                                        # sedlová strecha nad dlhšou stranou
        long_x = w >= d; ov = over; hw, hd = w / 2 + ov, d / 2 + ov; zr = H
        rise = (zr - wall_h) / ((d if long_x else w) / 2)
        ze = wall_h - rise * ov
        if long_x:
            sides = [([R(-hw, -hd), R(hw, -hd)], [R(hw, 0), R(-hw, 0)]), ([R(hw, hd), R(-hw, hd)], [R(-hw, 0), R(hw, 0)])]
            for sx in (-w / 2, w / 2):
                p1, p2, p3 = R(sx, -d / 2), R(sx, d / 2), R(sx, 0)
                g.quad([(p1[0], p1[1], wall_h), (p2[0], p2[1], wall_h), (p3[0], p3[1], zr - 0.05)], wm)
        else:
            sides = [([R(-hw, hd), R(-hw, -hd)], [R(0, -hd), R(0, hd)]), ([R(hw, -hd), R(hw, hd)], [R(0, hd), R(0, -hd)])]
            for sy in (-d / 2, d / 2):
                p1, p2, p3 = R(-w / 2, sy), R(w / 2, sy), R(0, sy)
                g.quad([(p1[0], p1[1], wall_h), (p2[0], p2[1], wall_h), (p3[0], p3[1], zr - 0.05)], wm)
        for (e1, e2), (r1, r2) in sides:
            for t in (0.0, 0.14):
                g.quad([(e1[0], e1[1], ze + t), (e2[0], e2[1], ze + t), (r1[0], r1[1], zr + t), (r2[0], r2[1], zr + t)], rm)
    # okná a dvere: na každej stene v rozostupe win.every, dvere na stene smerom k entry.toward alebo na južnej
    win = st.get('win') or {'every': 3.0, 'w': 1.1, 'h': 1.2, 'sill': 0.95, 'frame': '#ececea'}
    fm = plain('foto ram', win.get('frame', '#ececea'), 0.45); dm = plain('foto dvere', st.get('door', '#4a4d50'), 0.45)
    walls = [((-w / 2, -d / 2), (w / 2, -d / 2), (0, -1)), ((w / 2, -d / 2), (w / 2, d / 2), (1, 0)),
             ((w / 2, d / 2), (-w / 2, d / 2), (0, 1)), ((-w / 2, d / 2), (-w / 2, -d / 2), (-1, 0))]
    tow = st.get('entry', {}).get('toward') if isinstance(st.get('entry'), dict) else None
    if tow: tp = Vector(P(tow)); front = min(range(4), key=lambda i: (Vector(R(*[(walls[i][0][k] + walls[i][1][k]) / 2 for k in (0, 1)])) - tp).length)
    else: front = min(range(4), key=lambda i: R(*[(walls[i][0][k] + walls[i][1][k]) / 2 for k in (0, 1)])[1])
    top_lim = wall_h - 0.25
    bez = {min(range(4), key=lambda i: (Vector(R(*[(walls[i][0][k] + walls[i][1][k]) / 2 for k in (0, 1)])) - Vector(P(q))).length) for q in win.get('bez', [])}      # steny, ktorých okná kreslí detaily.py
    for wi, (p0, p1, nrm) in enumerate(walls):
        if wi in bez: continue
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1]); every = win.get('every', 3.0); n = int((L - 0.8) // every)
        if n < 1: continue
        ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L; nx_, ny_ = nrm
        door_k = n // 2 if wi == front else -1
        for kk in range(n):
            t = (kk + 0.5) * L / n; cx, cy = p0[0] + ux * t, p0[1] + uy * t
            if kk == door_k: ww, z0, z1, m = 1.05, 0.02, min(2.15, top_lim), dm
            else: ww, z0 = win.get('w', 1.1), win.get('sill', 0.95); z1 = min(z0 + win.get('h', 1.2), top_lim); m = GLASS
            if z1 - z0 < 0.4: continue
            off = 0.025
            A = R(cx - ux * ww / 2 + nx_ * off, cy - uy * ww / 2 + ny_ * off); B = R(cx + ux * ww / 2 + nx_ * off, cy + uy * ww / 2 + ny_ * off)
            g.quad([(A[0], A[1], z0), (B[0], B[1], z0), (B[0], B[1], z1), (A[0], A[1], z1)], m)
            fw = 0.07; ang_w = a + math.atan2(uy, ux); mid = R(cx + nx_ * 0.035, cy + ny_ * 0.035)
            for (sx_, sz_, zc_) in ((ww + 2 * fw, fw, z1 + fw / 2), (ww + 2 * fw, fw, z0 - fw / 2) if m is GLASS else (0, 0, 0)):
                if sx_: g.mat_box(Matrix.Translation((mid[0], mid[1], zc_)) @ Matrix.Rotation(ang_w, 4, 'Z') @ Matrix.Diagonal((sx_, 0.07, sz_, 1)), fm)
            for sgn in (-1, 1):
                pc = R(cx + ux * sgn * (ww / 2 + fw / 2) + nx_ * 0.035, cy + uy * sgn * (ww / 2 + fw / 2) + ny_ * 0.035)
                g.mat_box(Matrix.Translation((pc[0], pc[1], (z0 + z1) / 2)) @ Matrix.Rotation(ang_w, 4, 'Z') @ Matrix.Diagonal((fw, 0.07, z1 - z0, 1)), fm)
            if m is GLASS and len(win) and ww > 1.4:   # stredný stĺpik veľkého okna
                pc = R(cx + nx_ * 0.035, cy + ny_ * 0.035)
                g.mat_box(Matrix.Translation((pc[0], pc[1], (z0 + z1) / 2)) @ Matrix.Rotation(ang_w, 4, 'Z') @ Matrix.Diagonal((0.05, 0.06, z1 - z0, 1)), fm)
            if m is GLASS:                              # parapet
                pc = R(cx + nx_ * 0.07, cy + ny_ * 0.07)
                g.mat_box(Matrix.Translation((pc[0], pc[1], z0 - fw - 0.02)) @ Matrix.Rotation(ang_w, 4, 'Z') @ Matrix.Diagonal((ww + 0.2, 0.16, 0.04, 1)), plain('foto parapet', '#d8d8d4', 0.4, 0.3))
    g.obj('budova ' + b['name'], C_PHOTO)

for b in D.get('buildings', []):
    if b['id'] == 'b7': b['style'].update(wall='#74503a', win={'every': 99})
    if b['id'] == 'b3': b['style'].update(wall='#b98a5b', win={'every': 3.1, 'w': 2.5, 'h': 1.4, 'sill': .85, 'frame': '#3a3d40'})
    if b.get('poly'):
        g = GB(); pts = [P(p) for p in b['pts']]
        bm = g.bm; lo = [bm.verts.new((x, y, 0)) for x, y in pts]; hi = [bm.verts.new((x, y, b['height'])) for x, y in pts]
        for i in range(len(pts)):
            j = (i + 1) % len(pts); f = bm.faces.new([lo[i], lo[j], hi[j], hi[i]]); f.material_index = g.mi(WALL('#e4e0d6'))
        f = bm.faces.new(hi); f.material_index = g.mi(ROOF('#8a8d8f')); g.obj('okolie ' + b['name'], C_PHOTO)
    else:
        house(b)
print('[foto] budovy %.0f s' % (time.time() - T0))

# ---------------------------------------------------------------- 5. drobné predmety, ploty, betónové pásy
PARTM = {}
def part_mat(c, bulb=False):
    if bulb: return plain('foto svietidlo', '#f2f0e8', 0.3)
    if c not in PARTM:
        PARTM[c] = WOOD(c) if is_wood(c) and sum(lin(c)) > 0.06 else plain('foto predmet', c, 0.55, 0.0)
    return PARTM[c]
def road_top(c):                                             # výška najvyššej cesty v danom bode (build_camp dvíha každú ďalšiu o 3 mm)
    z = .06
    for ri, r_ in enumerate(D.get('roads', [])):
        q = [Vector(P(p)) for p in r_['pts']]
        for a_, b_ in zip(q, q[1:]):
            d_ = b_ - a_; t = max(0, min(1, (c - a_).dot(d_) / max(1e-6, d_.length_squared)))
            if (a_ + d_ * t - c).length < r_['w'] / S / 2 + .5: z = max(z, (.06 if r_['kind'] == 'asphalt' else .05) + ri * .003)
    return z
g = GB()
for st_ in D.get('strips', []):
    pts = [P(p) for p in st_['pts']]; w = st_.get('w', 5) / S
    zt = road_top((Vector(pts[0]) + Vector(pts[-1])) / 2) + .004 if st_.get('color') == '#ecece6' else 0.055       # priechod je farba na asfalte, nie doska
    sm_ = OKRUHLIAKY if not st_.get('color') or st_['color'] == 'okruhliaky' else pbr('foto priechod', 'asfalt', 1.6, color='#d3d1ca', keep=.1, vary=.12) if st_['color'] == '#ecece6' else pbr('foto pas', 'beton', 2.0, color=st_['color'], keep=.2)      # pásy na lúke sú biele okruhliaky (A/06)
    for i in range(1, len(pts)):
        a_, b_ = Vector(pts[i - 1]), Vector(pts[i]); L = (b_ - a_).length
        if L < 0.05: continue
        mid = (a_ + b_) / 2; g.box(mid, L, w, 0.0, zt, math.atan2(b_.y - a_.y, b_.x - a_.x), sm_)
OKO = np.load(os.path.join(HERE, 'out', 'okolie-%s.npz' % slug)); ZG, VON, RIEKA = OKO['z'], OKO['von'], OKO['rieka']
NG = ZG.shape[0]; OX, OY = D['origin']
def z_at(x, y):
    j, i = int((x * S + OX) / 5), int((OY - y * S) / 5); return float(ZG[min(NG - 1, max(0, i)), min(NG - 1, max(0, j))])
FENCE_C = {'wood': '#b08a5e', 'wire': '#8f6a45', 'panel': '#8d9296', 'metal': '#2b2e30'}
for f in D.get('fences', []):
    pts = [P(p) for p in f['pts']]; h = f.get('h', 1.6); kind = f.get('kind', 'metal')
    fc_ = '#b9b1a3' if 'trstin' in f['name'] else '#7d5a3e' if 'bazén' in f['name'] else FENCE_C[kind]      # zástena pri ceste je zošednutá (B/33), plot pri bazéne hnedý (B/03)
    pm = WOOD(fc_) if kind == 'wood' else plain('foto plot', FENCE_C['metal'], 0.4, 0.5)
    for i in range(1, len(pts)):
        a_, b_ = Vector(pts[i - 1]), Vector(pts[i]); L = (b_ - a_).length
        if L < 0.05: continue
        ang = math.atan2(b_.y - a_.y, b_.x - a_.x); n = max(1, round(L / 2.4)); u = (b_ - a_) / L
        for kk in range(0 if i == 1 else 1, n + 1):
            pc = a_ + (b_ - a_) * kk / n; g.box(pc, *((.06, .06) if kind == 'wire' else (.045, .045) if f['name'].startswith('zábradlie') else (.09, .09)), min(0, z_at(pc.x, pc.y)) - .05, h + (0 if f['name'].startswith('zábradlie') else 0.06), ang, pm)
        if f['name'].startswith('zábradlie'):    # tenké tyče a guľaté držadlo (B/50, B/55)
            nb = int(L / .12); ZB = plain('foto zabradlie', '#3b4249', .4, .4)
            for kb in range(nb): pc = a_ + u * (kb + .5) * L / nb; g.box(pc, .014, .014, .16, h, ang, ZB)
            g.box((a_ + b_) / 2, L, .035, .14, .175, ang, ZB); g.cyl(Matrix.Translation((*((a_ + b_) / 2), h + .02)) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'Y'), .024, .024, L, 14, ZB)
        elif kind == 'wood':                     # zvislé dosky s medzerami
            nb = int(L / 0.115)
            for kb in range(nb):
                pc = a_ + u * (kb + 0.5) * L / nb; g.box(pc, 0.095, 0.022, 0.05, h - (0.03 if kb % 2 else 0), ang, pm)
            for zz in (0.25, h - 0.25): g.box((a_ + b_) / 2, L, 0.03, zz - 0.04, zz + 0.04, ang, pm)
        elif kind in ('metal', 'panel'):
            nb = int(L / 0.11)
            for kb in range(nb):
                pc = a_ + u * (kb + 0.5) * L / nb; g.box(pc, 0.022, 0.022, 0.06, h - 0.02, ang, pm)
            for zz in (0.12, h - 0.1): g.box((a_ + b_) / 2, L, 0.05, zz - 0.025, zz + 0.025, ang, pm)
        else:                                    # pletivo na betónovom sokli (B/43, B/50, B/54)
            DR = plain('foto drot', '#3d4447', 0.45, 0.5); zb = min(0, z_at(*((a_ + b_) / 2))); g.box((a_ + b_) / 2, L, .06, zb - .3, zb + .16, ang, BETON)
            for zz in [zb + .25 + k_ * (h - .3) / 5 for k_ in range(6)]: g.box((a_ + b_) / 2, L, .005, zz - .0025, zz + .0025, ang, DR)
            for kb in range(int(L / .1)): pc = a_ + u * (kb + .5) * .1; g.box(pc, .004, .004, zb + .16, zb + h, ang, DR)
g.obj('vybavenie foto', C_PHOTO, smooth=False)
print('[foto] predmety %.0f s' % (time.time() - T0))

# ---------------------------------------------------------------- 6. podklady z Poly Haven
def append(blend, names):
    path = glob.glob(os.path.join(ASSETS, blend, '*.blend'))[0]
    with bpy.data.libraries.load(path, link=False) as (src_, dst):
        dst.objects = [n for n in src_.objects if n in names]
    out = {}
    for o in dst.objects:
        if o is None: continue
        o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0); o.parent = None; out[o.name] = o
    return out
def fix_paths():
    for im in bpy.data.images:
        fp = im.filepath
        if fp and not os.path.exists(bpy.path.abspath(fp)):
            hits = glob.glob(os.path.join(ASSETS, '*', 'textures', os.path.basename(fp)))
            if hits: im.filepath = hits[0]
def src_coll(name, objs):
    c = bpy.data.collections.new(name); C_SRC.children.link(c)
    for o in objs:
        for u in list(o.users_collection): u.objects.unlink(o)
        c.objects.link(o)
    return c

tufts = append('grass_medium_01', {'grass_medium_01_%s_LOD1' % x for x in ('tiny_a', 'tiny_d', 'tiny_e', 'tiny_f', 'small_a', 'small_b')})
fix_paths()
C_TUFT = src_coll('trsy travy', tufts.values())

# listy tují svetlejšie a žltšie (tuja Smaragd), listy živého plota sýtejšie
def tint_mat(m, hue=0.5, sat=1.0, val=1.0):
    N = m.node_tree.nodes; L = m.node_tree.links
    targets = [n.inputs['Base Color'] for n in N if n.type == 'BSDF_PRINCIPLED'] + [i for n in N if n.type == 'GROUP' for i in n.inputs if i.name in ('Diffuse', 'Diffuse Dead', 'Base Color')]
    for inp in targets:                          # Poly Haven tráva má farbu vo vlastnej skupine (vstup Diffuse)
        lk = inp.links
        if not lk: continue
        s = lk[0].from_socket; hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Hue'].default_value = hue; hs.inputs['Saturation'].default_value = sat; hs.inputs['Value'].default_value = val
        L.new(s, hs.inputs['Color']); L.new(hs.outputs['Color'], inp)
seen = set()
def tuft_tint(m):
    N = m.node_tree.nodes; L = m.node_tree.links
    oi = N.new('ShaderNodeObjectInfo')
    hue = N.new('ShaderNodeMapRange'); L.new(oi.outputs['Random'], hue.inputs['Value']); hue.inputs['To Min'].default_value = 0.455; hue.inputs['To Max'].default_value = 0.5
    val = N.new('ShaderNodeMapRange'); L.new(oi.outputs['Random'], val.inputs['Value']); val.inputs['To Min'].default_value = 1.45; val.inputs['To Max'].default_value = 2.0
    for n in [n for n in N if n.type == 'GROUP']:
        for inp in n.inputs:
            if inp.name in ('Diffuse', 'Diffuse Dead') and inp.links:
                s_ = inp.links[0].from_socket; hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.95
                L.new(hue.outputs['Result'], hs.inputs['Hue']); L.new(val.outputs['Result'], hs.inputs['Value'])
                L.new(s_, hs.inputs['Color']); L.new(hs.outputs['Color'], inp)
for o in tufts.values():
    for m in o.data.materials:
        if m and m.name not in seen: seen.add(m.name); tuft_tint(m)

# ---------------------------------------------------------------- 6b. vlastné trsy listov: málo plôch, veľa krytia (zjednodušené listy z knižnice strácali plochu a presvitalo jadro)
def leaf_mat(name, color, dark=.55, light=1.35, trans=.4, rough=.5):
    if name in MATC: return MATC[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = .35
    ge = N.new('ShaderNodeNewGeometry'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.7; nz.inputs['Detail'].default_value = 5; nz.inputs['Roughness'].default_value = .75; L.new(ge.outputs['Position'], nz.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); L.new(nz.outputs['Fac'], cr.inputs[0]); c = lin(color); e = cr.color_ramp.elements
    e[0].position = .3; e[0].color = (c[0] * dark * .8, c[1] * dark, c[2] * dark, 1); e[1].position = .72; e[1].color = (min(1, c[0] * light * 1.12), min(1, c[1] * light), c[2] * light * .8, 1); oi = N.new('ShaderNodeObjectInfo'); hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .92; L.new(cr.outputs[0], hs.inputs['Color'])
    for nm, a_, b_ in (('Hue', .478, .512), ('Value', .78, 1.22)): mr = N.new('ShaderNodeMapRange'); L.new(oi.outputs['Random'], mr.inputs['Value']); mr.inputs['To Min'].default_value = a_; mr.inputs['To Max'].default_value = b_; L.new(mr.outputs['Result'], hs.inputs[nm])
    L.new(hs.outputs['Color'], b.inputs['Base Color'])
    tr = N.new('ShaderNodeBsdfTranslucent'); L.new(hs.outputs['Color'], tr.inputs['Color']); mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = trans; L.new(b.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], next(n for n in N if n.type == 'OUTPUT_MATERIAL').inputs['Surface']); MATC[name] = m; return m
def leaf_bunch(name, mat, n, size, spread, seed, fold=True, wide=.42):          # trs listov okolo bodu, líce von (os Z)
    q = random.Random(seed); V = []; F = []
    for k_ in range(n):
        an = q.uniform(0, 6.283); rr = spread * math.sqrt(q.random()); L_ = size * q.uniform(.7, 1.15); ya = an + q.uniform(-.8, .8)
        M = Matrix.Translation((math.cos(an) * rr, math.sin(an) * rr, q.uniform(-.4, .4) * spread)) @ Matrix.Rotation(ya, 4, 'Z') @ Matrix.Rotation(q.uniform(-.35, .95), 4, 'Y') @ Matrix.Rotation(q.uniform(-.6, .6), 4, 'X'); w = wide * L_; i = len(V)
        if fold: V += [M @ Vector(v) for v in ((0, 0, 0), (.22 * L_, w, .1 * L_), (.62 * L_, w * .86, .1 * L_), (L_, 0, -.06 * L_), (.62 * L_, -w * .86, .1 * L_), (.22 * L_, -w, .1 * L_))]; F += [(i, i + 1, i + 2, i + 3), (i, i + 3, i + 4, i + 5)]
        else: V += [M @ Vector(v) for v in ((0, 0, 0), (.45 * L_, w, .06 * L_), (L_, 0, 0), (.45 * L_, -w, .06 * L_))]; F.append((i, i + 1, i + 2, i + 3))
    me = bpy.data.meshes.new(name); me.from_pydata([v[:] for v in V], [], F); me.materials.append(mat); return bpy.data.objects.new(name, me)
def spray(name, mat, n, size, seed):                                        # vejár tuje: úzke šupinaté vetvičky v jednej rovine, smerom von
    q = random.Random(seed); V = []; F = []
    for k_ in range(n):
        a_ = (k_ / (n - 1) - .5) * 1.9 + q.uniform(-.12, .12); L_ = size * (1 - .35 * abs(a_)) * q.uniform(.8, 1.15); w = size * .09; y = q.uniform(-.06, .06) * size; d = Vector((math.sin(a_), 0, math.cos(a_))); t = Vector((math.cos(a_), .35, -math.sin(a_))) * w; b0 = d * (size * .12) + Vector((0, y, 0)); i = len(V)
        V += [b0, b0 + d * L_ * .55 + t, b0 + d * L_ + Vector((0, y, 0)), b0 + d * L_ * .55 - t]; F.append((i, i + 1, i + 2, i + 3))
    me = bpy.data.meshes.new(name); me.from_pydata([v[:] for v in V], [], F); me.materials.append(mat); return bpy.data.objects.new(name, me)
def bunches(name, mat, n, size, spread, fold=True, wide=.42, kinds=3): return src_coll(name, [leaf_bunch('%s %d' % (name, k_), mat, n, size, spread, 11 + k_, fold, wide) for k_ in range(kinds)])
M_TUJA = leaf_mat('foto list tuja', '#5f8f35', .5, 1.3, .25, .6)
C_TUJA = src_coll('vejare tuje', [spray('vejar tuje %d' % k_, M_TUJA, 11, .17, k_) for k_ in range(3)])

# ---------------------------------------------------------------- 7. geometry nodes: lístie na tvare (tuje, živé ploty, kríky)
def foliage_group(name, leaf_coll, density, smin, smax, tilt=0.6, keep_base=True, off=None):
    ng, gi, go = new_group(name); L = ng.links
    dist = node(ng, 'GeometryNodeDistributePointsOnFaces'); dist.distribute_method = 'RANDOM'
    sock(dist, 'Density').default_value = density; L.new(gi.outputs[0], sock(dist, 'Mesh'))
    ci = node(ng, 'GeometryNodeCollectionInfo'); ci.transform_space = 'ORIGINAL'; sock(ci, 'Collection').default_value = leaf_coll
    sock(ci, 'Separate Children').default_value = True; sock(ci, 'Reset Children').default_value = True
    iop = node(ng, 'GeometryNodeInstanceOnPoints'); L.new(sock(dist, 'Points', out=True), sock(iop, 'Points'))
    L.new(sock(ci, 'Instances', out=True), sock(iop, 'Instance')); sock(iop, 'Pick Instance').default_value = True
    L.new(rand(ng, 'INT', 0, 99, 3), sock(iop, 'Instance Index'))
    rr = node(ng, 'FunctionNodeRotateRotation'); rr.rotation_space = 'LOCAL'
    L.new(sock(dist, 'Rotation', out=True), sock(rr, 'Rotation')); L.new(rand(ng, 'FLOAT_VECTOR', (-tilt, -tilt, 0), (tilt, tilt, 6.283), 5), sock(rr, 'Rotate By'))
    L.new(sock(rr, 'Rotation', out=True), sock(iop, 'Rotation'))
    L.new(rand(ng, 'FLOAT', smin, smax, 7), sock(iop, 'Scale'))
    last = sock(iop, 'Instances', out=True)
    if off:                                                  # listy v rôznej hĺbke, aby koruna nemala ostrú hranu
        ti = node(ng, 'GeometryNodeTranslateInstances'); L.new(last, sock(ti, 'Instances')); L.new(rand(ng, 'FLOAT_VECTOR', (0, 0, off[0]), (0, 0, off[1]), 9), sock(ti, 'Translation')); last = sock(ti, 'Instances', out=True)
    j = node(ng, 'GeometryNodeJoinGeometry')
    if keep_base: L.new(gi.outputs[0], j.inputs[0])
    L.new(last, j.inputs[0]); L.new(j.outputs[0], go.inputs[0]); return ng

def core_mat(color):
    return plain('foto jadro zelene', color, 0.9, spec=0.2)

# miesto kamery treba vedieť už teraz (podrobnosť lístia podľa vzdialenosti)
if O['at']: CAMXY = P(PARC[O['at']]['c'])
elif O['cam']: CAMXY = P([float(v) for v in O['cam'].split(',')])
else: raise SystemExit('chýba --at alebo --cam')
# tuje: vretenovité telo, hore do špičky; ďalej od kamery menej väčších vetvičiek
BL = O['bl'] or (3.2 if O['zabery'] else 1.0)                 # dávka záberov: plné detaily aj ďalej od kamery (--bl násobí vzdialenosti; viac = viac pamäte)
GT = {False: GB(), True: GB()}
for x, y, *hh in D.get('columns', []):
    h = hh[0] if hh else 3.0; r = max(0.26, h * 0.11); c = P((x, y)); g = GT[O['h'] >= 15 or math.hypot(c[0] - CAMXY[0], c[1] - CAMXY[1]) > 30 * BL]
    res = bmesh.ops.create_uvsphere(g.bm, u_segments=10, v_segments=8, radius=1.0, matrix=Matrix.Translation((c[0], c[1], 0)))
    for v in res['verts']:
        z01 = (v.co.z + 1) / 2; prof = (math.sin(min(1, z01 * 1.15) * math.pi) ** 0.55) if z01 > 0.5 else (0.75 + 0.25 * math.sin(z01 * math.pi))
        v.co.x = c[0] + (v.co.x - c[0]) * r * prof * random.uniform(0.9, 1.08); v.co.y = c[1] + (v.co.y - c[1]) * r * prof * random.uniform(0.9, 1.08)
        v.co.z = 0.15 + z01 * (h - 0.15)
    g._mark(res['verts'], core_mat('#1c3312'))
for far, g in GT.items():
    if g.empty(): continue
    o = g.obj('tuje' + (' d' if far else ''), C_PHOTO, smooth=True); mo = o.modifiers.new('listie', 'NODES')
    mo.node_group = foliage_group('listie tuje %d' % far, C_TUJA, 110.0 if far else 420.0, 1.3 if far else .75, 2.1 if far else 1.25, tilt=0.75, off=(-.04, .05))

exec(compile(open(os.path.join(HERE, 'detaily.py'), encoding='utf-8').read(), os.path.join(HERE, 'detaily.py'), 'exec'))

# ---------------------------------------------------------------- 9. kamera
def compass_to_xy(az): return math.sin(math.radians(az)), math.cos(math.radians(az))
cx, cy = CAMXY
if O['toward']:
    tid = O['toward']
    tb = next((b for b in D['buildings'] if b['id'] == tid), None)
    tp = P(tb['c']) if tb else (P(PARC[tid]['c']) if tid in PARC else P([float(v) for v in tid.split(',')]))
    az = math.degrees(math.atan2(tp[0] - cx, tp[1] - cy))
else:
    az = float(O['look'] or 0)
if O['look'] and O['toward']: az += float(O['look'])
GZ = 0.012
cd = bpy.data.cameras.new('foto kamera'); cd.lens = O['lens']; cd.sensor_width = 36; cd.clip_start = 0.05; cd.clip_end = 12000
cam = bpy.data.objects.new('foto kamera', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (cx, cy, GZ + O['h']); cam.rotation_euler = (math.radians(90 + O['pitch']), 0, -math.radians(az))
if O['pano']:
    cd.type = 'PANO'
    try: cd.panorama_type = 'EQUIRECTANGULAR'
    except Exception: cd.cycles.panorama_type = 'EQUIRECTANGULAR'
print('[foto] kamera', round(cx, 1), round(cy, 1), 'smer', round(az), '°')

# ---------------------------------------------------------------- 10. tráva po trsoch okolo kamery (nie na cestách a plochách)
if O['grass'] > 0 and not krasa('travnik'):
    Rg = O['radius']; me = bpy.data.meshes.new('travnik'); bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=48, y_segments=48, size=Rg, matrix=Matrix.Translation((cx, cy, GZ)))
    for v in bm.verts: v.co.z = z_at(v.co.x, v.co.y) + GZ
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('travnik foto', me); C_PHOTO.objects.link(ob)
    ng, gi, go = new_group('trava okolo kamery'); L = ng.links
    pos = node(ng, 'GeometryNodeInputPosition')
    dv = node(ng, 'ShaderNodeVectorMath', operation='DISTANCE'); L.new(pos.outputs[0], dv.inputs[0]); dv.inputs[1].default_value = (cx, cy, GZ)
    fr = node(ng, 'ShaderNodeMapRange'); fr.clamp = True; L.new(sock(dv, 'Value', out=True), sock(fr, 'Value', 'VALUE'))
    sock(fr, 'From Min', 'VALUE').default_value = 3.0; sock(fr, 'From Max', 'VALUE').default_value = Rg
    sock(fr, 'To Min', 'VALUE').default_value = 1.0; sock(fr, 'To Max', 'VALUE').default_value = 1.0 if O['zabery'] else 0.05      # dávka: rovnaká tráva v celom kempe
    pw = node(ng, 'ShaderNodeMath', operation='POWER'); L.new(sock(fr, 'Result', 'VALUE', out=True), pw.inputs[0]); pw.inputs[1].default_value = 1.6
    dn = node(ng, 'ShaderNodeMath', operation='MULTIPLY'); L.new(pw.outputs[0], dn.inputs[0]); dn.inputs[1].default_value = 230.0 * O['grass']
    dist = node(ng, 'GeometryNodeDistributePointsOnFaces'); dist.distribute_method = 'RANDOM'
    L.new(gi.outputs[0], sock(dist, 'Mesh')); L.new(dn.outputs[0], sock(dist, 'Density'))
    # zahodiť body, nad ktorými je cesta, plocha alebo voda (lúč zhora nadol)
    ci = node(ng, 'GeometryNodeCollectionInfo'); ci.transform_space = 'RELATIVE'; sock(ci, 'Collection').default_value = C_HARD
    rl = node(ng, 'GeometryNodeRealizeInstances'); L.new(sock(ci, 'Instances', out=True), rl.inputs[0])
    rc = node(ng, 'GeometryNodeRaycast'); L.new(rl.outputs[0], sock(rc, 'Target Geometry'))
    up = node(ng, 'ShaderNodeVectorMath', operation='ADD'); pos2 = node(ng, 'GeometryNodeInputPosition'); L.new(pos2.outputs[0], up.inputs[0]); up.inputs[1].default_value = (0, 0, 0.8)
    L.new(up.outputs[0], sock(rc, 'Source Position')); sock(rc, 'Ray Direction').default_value = (0, 0, -1); sock(rc, 'Ray Length').default_value = 0.78
    dl = node(ng, 'GeometryNodeDeleteGeometry'); dl.domain = 'POINT'
    L.new(sock(dist, 'Points', out=True), dl.inputs[0]); L.new(sock(rc, 'Is Hit', out=True), sock(dl, 'Selection'))
    ct = node(ng, 'GeometryNodeCollectionInfo'); ct.transform_space = 'ORIGINAL'; sock(ct, 'Collection').default_value = C_TUFT
    sock(ct, 'Separate Children').default_value = True; sock(ct, 'Reset Children').default_value = True
    iop = node(ng, 'GeometryNodeInstanceOnPoints'); L.new(dl.outputs[0], sock(iop, 'Points')); L.new(sock(ct, 'Instances', out=True), sock(iop, 'Instance'))
    sock(iop, 'Pick Instance').default_value = True; L.new(rand(ng, 'INT', 0, 99, 1), sock(iop, 'Instance Index'))
    L.new(rand(ng, 'FLOAT_VECTOR', (-0.12, -0.12, 0), (0.12, 0.12, 6.283), 2), sock(iop, 'Rotation'))
    L.new(rand(ng, 'FLOAT', 0.4, 0.72, 4), sock(iop, 'Scale'))
    L.new(sock(iop, 'Instances', out=True), go.inputs[0])
    ob.modifiers.new('trava', 'NODES').node_group = ng
print('[foto] tráva %.0f s' % (time.time() - T0))

# ---------------------------------------------------------------- 11. obloha a slnko z fotky (HDRI), slnko otočené na zvolený azimut
if O['tiene'] or not krasa('svetlo'):
    hdr = glob.glob(os.path.join(ASSETS, 'hdri', '*.exr'))[0]
    world = bpy.data.worlds.new('foto obloha'); sc.world = world; world.use_nodes = True; N = world.node_tree.nodes; L = world.node_tree.links
    env = N.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(hdr)
    w_, h_ = env.image.size; px = np.empty(w_ * h_ * 4, np.float32); env.image.pixels.foreach_get(px); px = px.reshape(h_, w_, 4)
    lum = px[..., 0] * 0.2126 + px[..., 1] * 0.7152 + px[..., 2] * 0.0722; iy, ix = np.unravel_index(np.argmax(lum), lum.shape); del px, lum; env.image.buffers_free()
    u = (ix + 0.5) / w_; v = (iy + 0.5) / h_; alpha0 = (0.5 - u) * 2 * math.pi; elev = (v - 0.5) * 180
    alpha_t = math.radians(90 - O['sun'])
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, alpha0 - alpha_t)
    L.new(tc.outputs['Generated'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], env.inputs['Vector'])
    L.new(env.outputs['Color'], N['Background'].inputs['Color']); N['Background'].inputs['Strength'].default_value = 1.0
    print('[foto] slnko v HDRI: výška %.1f°, otočené na azimut %.0f°' % (elev, O['sun']))

# ---------------------------------------------------------------- 12. render
bpy.ops.outliner.orphans_purge(do_recursive=True)            # nepoužité časti z knižníc preč z pamäte
W_, H_ = [int(x) for x in O['res'].split('x')]
r = sc.render; r.resolution_x, r.resolution_y = W_, H_; r.resolution_percentage = 100; r.engine = 'CYCLES'
cy = sc.cycles; cy.device = 'CPU'; cy.samples = O['samples']; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
cy.use_denoising = True
try: cy.debug_use_compact_bvh = True                         # menej pamäte, o trochu pomalšie
except Exception as e: print('[foto] bez kompaktnej BVH', e)
if O['tex']: r.use_simplify = True; cy.texture_limit_render = str(O['tex'])        # skúšky: --tex 1024 (zmenší aj oblohu)
try: cy.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
cy.max_bounces = 8; cy.diffuse_bounces = 3; cy.glossy_bounces = 3; cy.transmission_bounces = 6; cy.transparent_max_bounces = 64
cy.caustics_reflective = False; cy.caustics_refractive = False; cy.sample_clamp_indirect = 8
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = O['expo']
for look in ('AgX - Medium High Contrast', 'Medium High Contrast', 'AgX - Base Contrast'):
    try: sc.view_settings.look = look; break
    except Exception: pass
r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '8'
out = O['out'] or os.path.join(HERE, 'out', '%s-%s%s.png' % (slug, O['at'] or 'cam', '-360' if O['pano'] else ''))
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); r.filepath = os.path.abspath(out)
if O['probe']:                                  # --probe "0.1,0.5;0.5,0.4" = podiel šírky a výšky obrazu zľava hore
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); co = sc.camera; fr = co.data.view_frame(scene=sc); x0, x1 = min(v.x for v in fr), max(v.x for v in fr); y0, y1 = min(v.y for v in fr), max(v.y for v in fr)
    for q in O['probe'].split(';'):
        u, v = (float(t) for t in q.split(',')); d = co.matrix_world.to_3x3() @ Vector((x0 + (x1 - x0) * u, y1 + (y0 - y1) * v, fr[0].z)).normalized(); hit, loc, nor, idx, ob, _ = sc.ray_cast(dg, co.matrix_world.translation, d)
        ms = ob.evaluated_get(dg).data if hit else None; print('[foto] sonda %s:' % q, (ob.name, ms.materials[ms.polygons[idx].material_index].name if ms.materials else '', [round(t, 1) for t in loc], 'vzdialenost %.0f m' % (loc - co.matrix_world.translation).length) if hit else 'obloha')
if O['stat']:                                  # kde je pamäť: po jednom zapína modifikátory a vypíše plochy, inštancie a pamäť procesu
    mods = [(o, m) for o in bpy.data.objects for m in o.modifiers if m.type == 'NODES']
    for o, m in mods: m.show_viewport = False
    bpy.context.view_layer.update(); print('[foto] bez listia %.0f MB' % mem())
    hid = [o for o in C_SRC.all_objects if any(m.type == 'NODES' for m in o.modifiers)]
    for o, m in mods:
        m0 = mem(); m.show_viewport = True
        if o in hid: sc.collection.objects.link(o)
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); npol = len(ev.data.polygons) if ev.type == 'MESH' else 0
        print('[foto] %-34s plochy %9d  +%5.0f MB  spolu %5.0f MB' % (o.name[:34], npol, mem() - m0, mem()))
        if o in hid: sc.collection.objects.unlink(o)
    print('[foto] inštancií', sum(1 for _ in bpy.context.evaluated_depsgraph_get().object_instances))
if O['gpu']:                                   # skúška: grafická karta spolu s procesorom
    pr_ = bpy.context.preferences.addons['cycles'].preferences
    for typ in ('OPTIX', 'CUDA'):
        try: pr_.compute_device_type = typ; pr_.get_devices()
        except Exception as e: print('[foto] gpu', typ, e); continue
        if any(d_.type == typ for d_ in pr_.devices): break
    for d_ in pr_.devices: d_.use = True; print('[foto] zariadenie', d_.name, d_.type)
    cy.device = 'GPU'
if O['zabery']:                                # dávka pohľadov z jednej scény: exec, aby sa scéna nestavala pre každý záber znova
    exec(compile(open(os.path.join(HERE, 'zabery.py'), encoding='utf-8').read(), os.path.join(HERE, 'zabery.py'), 'exec')); O['render'] = False
if O['tiene']:                                 # mapy tieňov na zemi pre nastavenie času v prehliadke
    exec(compile(open(os.path.join(HERE, 'tiene.py'), encoding='utf-8').read(), os.path.join(HERE, 'tiene.py'), 'exec')); O['render'] = False
if O['save']: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(O['save']))
print('[foto] scéna hotová %.0f s, renderujem %dx%d, %d vzoriek' % (time.time() - T0, W_, H_, O['samples']))
if O['render']:
    bpy.ops.render.render(write_still=True)
    print('[foto] HOTOVO', out, '%.0f s' % (time.time() - T0))
