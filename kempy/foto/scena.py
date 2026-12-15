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
argv = sys.argv[sys.argv.index('--') + 1:]
HERE = os.path.dirname(os.path.abspath(__file__)); KEMPY = os.path.dirname(HERE); ASSETS = os.path.join(HERE, 'assets')
CAMPDIR = os.path.abspath(argv[0])
O = {'at': None, 'cam': None, 'toward': None, 'look': None, 'h': 1.6, 'pano': False, 'res': '1500x1000', 'samples': 96, 'lens': 24.0,
     'sun': 225.0, 'zostava': None, 'out': None, 'save': None, 'render': True, 'radius': 36.0, 'expo': 0.0, 'grass': 1.0, 'pitch': 0.0}
k = 1
while k < len(argv):
    a = argv[k].lstrip('-').replace('-', '_')
    if a in ('pano',): O['pano'] = True
    elif a == 'no_render': O['render'] = False
    else: O[a] = argv[k + 1]; k += 1
    k += 1
for f in ('h', 'lens', 'sun', 'radius', 'expo', 'grass', 'pitch'): O[f] = float(O[f])
O['samples'] = int(O['samples'])
slug = os.path.basename(CAMPDIR.rstrip('/\\'))
random.seed(11)

# ---------------------------------------------------------------- 1. základ z build_camp.py (terén, cesty, plochy, vozidlá)
D0 = json.load(open(os.path.join(CAMPDIR, 'camp.json'), encoding='utf-8'))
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
        IMG_MEAN[im.name] = a.mean(axis=0)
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

GRASS_GROUND = pbr('foto trava', 'trava', 2.5, color='#7b9842', keep=0.3, vary=0.22, vary_scale=0.05, rough_add=0.1)
ASF = pbr('foto asfalt', 'asfalt', 3.0, color='#6a6c6c', keep=0.3, vary=0.12)
STRK = pbr('foto strk', 'strk', 1.5, color='#b9ab8f', keep=0.3, vary=0.1)
DLAZBA = pbr('foto dlazba', 'dlazba', 2.0, color='#bdb8ad', keep=0.4, vary=0.08)
BETON = pbr('foto beton', 'beton', 2.0, color='#c9c8c2', keep=0.3, vary=0.06)
PIESOK = pbr('foto piesok', 'strk', 0.8, color='#d8c8a2', keep=0.0, normal=0.4, vary=0.06)
HRISKO = pbr('foto hrisko', 'strk', 1.0, color='#b48a5a', keep=0.0, normal=0.6, vary=0.08)
def WALL(c): return pbr('foto omietka', 'omietka', 2.0, color=c, keep=0.15, box=True, vary=0.05, normal=0.6)
def WOOD(c): return pbr('foto drevo', 'drevo', 1.0, color=c, keep=0.1, box=True, vary=0.06, ao_f=0.3)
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

REMAP = {'m_outside': GRASS_GROUND, 'm_inside': GRASS_GROUND, 'm_meadow': GRASS_GROUND, 'm_bank': GRASS_GROUND, 'm_pitch': GRASS_GROUND,
         'm_asphalt': ASF, 'm_gravel': STRK, 'm_paved': DLAZBA, 'm_sand': PIESOK, 'm_play': HRISKO, 'm_poolrim': BETON,
         'm_poolwater': POOL, 'm_water': STREAM, 'm_line': PAINT, 'm_white': PAINT, 'm_stone': pbr('foto kamen', 'beton', 0.8, color='#9a978f', keep=0.5),
         'm_wood': WOOD('#9c7550'), 'm_plate': plain('foto plech dosky', '#7d7f80', 0.45, 0.8)}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name.startswith('vozidlo'): continue
    for s in o.material_slots:
        if s.material and s.material.name in REMAP: s.material = REMAP[s.material.name]
# tvrdé povrchy pre trávu (kde je cesta alebo plocha, tráva nerastie)
for o in list(bpy.data.collections['02 Cesty a plochy'].objects) + [o for o in bpy.data.collections['01 Teren'].objects if o.name != 'teren']:
    C_HARD.objects.link(o)

# ---------------------------------------------------------------- 3. pomocník na geometriu
class GB:
    def __init__(s): s.bm = bmesh.new(); s.mats = []
    def mi(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def _mark(s, verts, m):
        i = s.mi(m)
        for f in {f for v in verts for f in v.link_faces}: f.material_index = i
    def box(s, c, sx, sy, z0, z1, ang_rad, m):      # c = (x, y) metre, ang = rotácia okolo zvislice
        mt = Matrix.Translation((c[0], c[1], (z0 + z1) / 2)) @ Matrix.Rotation(ang_rad, 4, 'Z') @ Matrix.Diagonal((sx, sy, z1 - z0, 1))
        r = bmesh.ops.create_cube(s.bm, size=1.0, matrix=mt); s._mark(r['verts'], m)
    def mat_box(s, mt, m):
        r = bmesh.ops.create_cube(s.bm, size=1.0, matrix=mt); s._mark(r['verts'], m)
    def cyl(s, mt, r1, r2, h, seg, m):
        r = bmesh.ops.create_cone(s.bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=h, matrix=mt); s._mark(r['verts'], m)
    def ball(s, mt, rad, m, sub=2):
        r = bmesh.ops.create_icosphere(s.bm, subdivisions=sub, radius=rad, matrix=mt); s._mark(r['verts'], m)
    def quad(s, pts, m):
        try:
            f = s.bm.faces.new([s.bm.verts.new(p) for p in pts]); f.material_index = s.mi(m); return f
        except ValueError: return None
    def obj(s, name, coll_, smooth=False):
        me = bpy.data.meshes.new(name); s.bm.normal_update(); s.bm.to_mesh(me); s.bm.free()
        for m in s.mats: me.materials.append(m)
        if smooth:
            for p in me.polygons: p.use_smooth = True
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
    wm = WOOD(wallc) if st.get('clad') or (st.get('open') and is_wood(wallc)) else WALL(wallc)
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
    for wi, (p0, p1, nrm) in enumerate(walls):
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
g = GB(); balls = []
for t in D.get('things', []):
    at = P(t['at']); rot = -math.radians(t.get('ang', 0))
    base = Matrix.Translation((at[0], at[1], 0)) @ Matrix.Rotation(rot, 4, 'Z')
    for p in t.get('parts', []):
        loc = Matrix.Translation((p.get('x', 0), -p.get('z', 0), p.get('y', 0)))
        r3 = Euler((p.get('rx', 0), -p.get('rz', 0), p.get('ry', 0)), 'XYZ').to_matrix().to_4x4()
        if p.get('ball'):
            balls.append((base @ loc, p['ball'], p.get('sy', 1), p.get('c', '#3f7f45'))); continue
        m = part_mat(p.get('c', '#888888'), p.get('bulb'))
        if p.get('r'):
            g.cyl(base @ loc @ r3, p['r'], p.get('r2', p['r']), p['h'], max(10, p.get('seg', 8) * 2), m)
        else:
            g.mat_box(base @ loc @ r3 @ Matrix.Diagonal((p['w'], p['d'], p['h'], 1)), m)
for st_ in D.get('strips', []):
    pts = [P(p) for p in st_['pts']]; w = st_.get('w', 5) / S
    for i in range(1, len(pts)):
        a_, b_ = Vector(pts[i - 1]), Vector(pts[i]); L = (b_ - a_).length
        if L < 0.05: continue
        mid = (a_ + b_) / 2; g.box(mid, L, w, 0.0, 0.06, math.atan2(b_.y - a_.y, b_.x - a_.x), BETON)
FENCE_C = {'wood': '#b08a5e', 'wire': '#8f6a45', 'panel': '#8d9296', 'metal': '#2b2e30'}
for f in D.get('fences', []):
    pts = [P(p) for p in f['pts']]; h = f.get('h', 1.6); kind = f.get('kind', 'metal')
    pm = WOOD(FENCE_C[kind]) if kind in ('wood', 'wire') else plain('foto plot', FENCE_C[kind], 0.4, 0.7)
    for i in range(1, len(pts)):
        a_, b_ = Vector(pts[i - 1]), Vector(pts[i]); L = (b_ - a_).length
        if L < 0.05: continue
        ang = math.atan2(b_.y - a_.y, b_.x - a_.x); n = max(1, round(L / 2.4)); u = (b_ - a_) / L
        for kk in range(0 if i == 1 else 1, n + 1):
            pc = a_ + (b_ - a_) * kk / n; g.box(pc, 0.09, 0.09, 0, h + 0.06, ang, pm)
        if kind == 'wood':                       # zvislé dosky s medzerami
            nb = int(L / 0.115)
            for kb in range(nb):
                pc = a_ + u * (kb + 0.5) * L / nb; g.box(pc, 0.095, 0.022, 0.05, h - (0.03 if kb % 2 else 0), ang, pm)
            for zz in (0.25, h - 0.25): g.box((a_ + b_) / 2, L, 0.03, zz - 0.04, zz + 0.04, ang, pm)
        elif kind in ('metal', 'panel'):
            nb = int(L / 0.11)
            for kb in range(nb):
                pc = a_ + u * (kb + 0.5) * L / nb; g.box(pc, 0.022, 0.022, 0.06, h - 0.02, ang, pm)
            for zz in (0.12, h - 0.1): g.box((a_ + b_) / 2, L, 0.05, zz - 0.025, zz + 0.025, ang, pm)
        else:                                    # pletivo: dva drôty
            for zz in (0.3, h - 0.05): g.box((a_ + b_) / 2, L, 0.008, zz - 0.004, zz + 0.004, ang, plain('foto drot', '#6f7673', 0.4, 0.8))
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

TREE_BIG = append('jacaranda_tree', {'jacaranda_tree_LOD1'})['jacaranda_tree_LOD1']
TREE_MID = append('tree_small_02', {'tree_small_02_LOD1'})['tree_small_02_LOD1']
leafs = append('tree_small_02', {'tree_small_02_leaves_%s_LOD0' % x for x in 'abcd'})
twigs = append('jacaranda_tree', {'jacaranda_tree_leaves_%s_LOD0' % x for x in 'cde'})
tufts = append('grass_medium_01', {'grass_medium_01_%s_LOD1' % x for x in ('tiny_a', 'tiny_d', 'tiny_e', 'tiny_f', 'small_a', 'small_b')})
fix_paths()
C_TBIG = src_coll('strom velky', [TREE_BIG]); C_TMID = src_coll('strom stredny', [TREE_MID])
C_LEAF = src_coll('listy', leafs.values()); C_TWIG = src_coll('vetvicky tuje', twigs.values()); C_TUFT = src_coll('trsy travy', tufts.values())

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
for o in twigs.values():
    for m in o.data.materials:
        if m and m.name not in seen: seen.add(m.name); tint_mat(m, 0.51, 1.2, 1.25)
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

# ---------------------------------------------------------------- 7. geometry nodes: lístie na tvare (tuje, živé ploty, kríky)
def foliage_group(name, leaf_coll, density, smin, smax, tilt=0.6, keep_base=True):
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
    j = node(ng, 'GeometryNodeJoinGeometry')
    if keep_base: L.new(gi.outputs[0], j.inputs[0])
    L.new(sock(iop, 'Instances', out=True), j.inputs[0]); L.new(j.outputs[0], go.inputs[0]); return ng

def core_mat(color):
    return plain('foto jadro zelene', color, 0.9, spec=0.2)

# tuje: vretenovité telo, hore do špičky
g = GB()
for x, y, *hh in D.get('columns', []):
    h = hh[0] if hh else 3.0; r = max(0.26, h * 0.11); c = P((x, y))
    res = bmesh.ops.create_uvsphere(g.bm, u_segments=10, v_segments=8, radius=1.0, matrix=Matrix.Translation((c[0], c[1], 0)))
    for v in res['verts']:
        z01 = (v.co.z + 1) / 2; prof = (math.sin(min(1, z01 * 1.15) * math.pi) ** 0.55) if z01 > 0.5 else (0.75 + 0.25 * math.sin(z01 * math.pi))
        v.co.x = c[0] + (v.co.x - c[0]) * r * prof * random.uniform(0.9, 1.08); v.co.y = c[1] + (v.co.y - c[1]) * r * prof * random.uniform(0.9, 1.08)
        v.co.z = 0.15 + z01 * (h - 0.15)
    g._mark(res['verts'], core_mat('#2c5224'))
if D.get('columns'):
    o = g.obj('tuje', C_PHOTO, smooth=True); mo = o.modifiers.new('listie', 'NODES')
    mo.node_group = foliage_group('listie tuje', C_TWIG, 150.0, 0.32, 0.55, tilt=0.55)

# živé ploty: hranol pozdĺž čiary s jemne zaobleným vrchom
g = GB(); hm = core_mat('#2b4a24')
for hg in D.get('hedges', []):
    if hg.get('mat') not in (None, 'hedge'): continue
    pts = [P(p) for p in hg['pts']]; w = hg['w'] / S; h = hg.get('h', 1.2)
    for i in range(1, len(pts)):
        a_, b_ = Vector(pts[i - 1]), Vector(pts[i]); L = (b_ - a_).length
        if L < 0.05: continue
        n = max(1, int(L / 1.0))
        for kk in range(n):
            pc = a_ + (b_ - a_) * (kk + 0.5) / n
            g.ball(Matrix.Translation((pc.x, pc.y, h * 0.52)) @ Matrix.Rotation(math.atan2(b_.y - a_.y, b_.x - a_.x), 4, 'Z') @ Matrix.Diagonal((L / n * 0.75, w * 0.55, h * 0.56, 1)), 1.0, hm, sub=2)
for (mt, rad, sy, cc) in balls:                  # kríky z things (gule)
    g.ball(mt @ Matrix.Diagonal((rad, rad, rad * sy, 1)), 1.0, hm, sub=2)
if g.bm.verts:
    o = g.obj('zive ploty a kriky', C_PHOTO, smooth=True); mo = o.modifiers.new('listie', 'NODES')
    mo.node_group = foliage_group('listie plotov', C_LEAF, 70.0, 0.9, 1.5, tilt=0.8)
else: g.bm.free()
print('[foto] tuje a ploty %.0f s' % (time.time() - T0))

# ---------------------------------------------------------------- 8. stromy (naskenované modely, prispôsobené výške a korune)
def tree_inst(src_c, src_o, x, y, sxy, sz, rot, name):
    e = bpy.data.objects.new(name, None); e.instance_type = 'COLLECTION'; e.instance_collection = src_c
    e.location = (x, y, 0); e.rotation_euler = (0, 0, rot); e.scale = (sxy, sxy, sz); C_PHOTO.objects.link(e); return e
dB = TREE_BIG.dimensions; dM = TREE_MID.dimensions
for i, t in enumerate(D.get('trees', [])):
    x, y = P(t[:2]); r = max(1.2, t[2] / S); h = t[3] if len(t) > 3 and t[3] else r * 2.6
    if h >= 5.0:
        sz = h / dB.z; sxy = min(max((2 * r) / ((dB.x + dB.y) / 2), sz * 0.7), sz * 1.4); tree_inst(C_TBIG, TREE_BIG, x, y, sxy, sz, random.uniform(0, 6.28), 'strom %d' % i)
    else:
        sz = h / dM.z; sxy = min(max((2 * r) / ((dM.x + dM.y) / 2), sz * 0.75), sz * 1.6); tree_inst(C_TMID, TREE_MID, x, y, sxy, sz, random.uniform(0, 6.28), 'strom %d' % i)
for i, t in enumerate(D.get('saplings', [])):
    x, y = P(t[:2]); h = t[2] if len(t) > 2 else 4.4; sz = h / dM.z
    tree_inst(C_TMID, TREE_MID, x, y, sz * 0.7, sz, random.uniform(0, 6.28), 'stromcek %d' % i)

def inside(pt, poly):
    x, y = pt; c = False; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c
bnd = [P(p) for p in D['boundary']]; rng = random.Random(5); placed = []
for i in range(len(bnd)):
    a_, b_ = Vector(bnd[i]), Vector(bnd[(i + 1) % len(bnd)]); L = (b_ - a_).length
    if L < 0.5: continue
    u = (b_ - a_) / L; nrm = Vector((u.y, -u.x))
    for kk in range(int(L / 6.5) + 1):
        for row in range(3):
            q = a_ + u * (kk * 6.5 + rng.uniform(0, 6.5)); off = 5 + row * 11 + rng.uniform(0, 9)
            for sgn in (1, -1):
                pt = q + nrm * off * sgn
                if not inside((pt.x, pt.y), bnd) and all((pt - z).length > 6 for z in placed): break
            else: continue
            placed.append(pt); h = rng.uniform(10, 19)
            if rng.random() < 0.75: sz = h / dB.z; tree_inst(C_TBIG, TREE_BIG, pt.x, pt.y, sz * rng.uniform(0.8, 1.2), sz, rng.uniform(0, 6.28), 'okolie strom')
            else: sz = h / 2 / dM.z; tree_inst(C_TMID, TREE_MID, pt.x, pt.y, sz * 1.3, sz * 1.4, rng.uniform(0, 6.28), 'okolie strom')
print('[foto] stromy okolo kempu:', len(placed))

# ---------------------------------------------------------------- 9. kamera
def compass_to_xy(az): return math.sin(math.radians(az)), math.cos(math.radians(az))
if O['at']:
    p = PARC[O['at']]; cx, cy = P(p['c'])
elif O['cam']:
    cx, cy = P([float(v) for v in O['cam'].split(',')])
else:
    raise SystemExit('chýba --at alebo --cam')
if O['toward']:
    tid = O['toward']
    tb = next((b for b in D['buildings'] if b['id'] == tid), None)
    tp = P(tb['c']) if tb else (P(PARC[tid]['c']) if tid in PARC else P([float(v) for v in tid.split(',')]))
    az = math.degrees(math.atan2(tp[0] - cx, tp[1] - cy))
else:
    az = float(O['look'] or 0)
if O['look'] and O['toward']: az += float(O['look'])
GZ = 0.012
cd = bpy.data.cameras.new('foto kamera'); cd.lens = O['lens']; cd.sensor_width = 36; cd.clip_start = 0.05; cd.clip_end = 3000
cam = bpy.data.objects.new('foto kamera', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (cx, cy, GZ + O['h']); cam.rotation_euler = (math.radians(90 + O['pitch']), 0, -math.radians(az))
if O['pano']:
    cd.type = 'PANO'
    try: cd.panorama_type = 'EQUIRECTANGULAR'
    except Exception: cd.cycles.panorama_type = 'EQUIRECTANGULAR'
print('[foto] kamera', round(cx, 1), round(cy, 1), 'smer', round(az), '°')

# ---------------------------------------------------------------- 10. tráva po trsoch okolo kamery (nie na cestách a plochách)
if O['grass'] > 0:
    Rg = O['radius']; me = bpy.data.meshes.new('travnik'); bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=48, y_segments=48, size=Rg, matrix=Matrix.Translation((cx, cy, GZ))); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('travnik foto', me); C_PHOTO.objects.link(ob)
    ng, gi, go = new_group('trava okolo kamery'); L = ng.links
    pos = node(ng, 'GeometryNodeInputPosition')
    dv = node(ng, 'ShaderNodeVectorMath', operation='DISTANCE'); L.new(pos.outputs[0], dv.inputs[0]); dv.inputs[1].default_value = (cx, cy, GZ)
    fr = node(ng, 'ShaderNodeMapRange'); fr.clamp = True; L.new(sock(dv, 'Value', out=True), sock(fr, 'Value', 'VALUE'))
    sock(fr, 'From Min', 'VALUE').default_value = 3.0; sock(fr, 'From Max', 'VALUE').default_value = Rg
    sock(fr, 'To Min', 'VALUE').default_value = 1.0; sock(fr, 'To Max', 'VALUE').default_value = 0.05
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
hdr = glob.glob(os.path.join(ASSETS, 'hdri', '*.exr'))[0]
world = bpy.data.worlds.new('foto obloha'); sc.world = world; world.use_nodes = True; N = world.node_tree.nodes; L = world.node_tree.links
env = N.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(hdr)
w_, h_ = env.image.size; px = np.empty(w_ * h_ * 4, np.float32); env.image.pixels.foreach_get(px); px = px.reshape(h_, w_, 4)
lum = px[..., 0] * 0.2126 + px[..., 1] * 0.7152 + px[..., 2] * 0.0722; iy, ix = np.unravel_index(np.argmax(lum), lum.shape); del px
u = (ix + 0.5) / w_; v = (iy + 0.5) / h_; alpha0 = (0.5 - u) * 2 * math.pi; elev = (v - 0.5) * 180
alpha_t = math.radians(90 - O['sun'])
tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, alpha0 - alpha_t)
L.new(tc.outputs['Generated'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], env.inputs['Vector'])
L.new(env.outputs['Color'], N['Background'].inputs['Color']); N['Background'].inputs['Strength'].default_value = 1.0
print('[foto] slnko v HDRI: výška %.1f°, otočené na azimut %.0f°' % (elev, O['sun']))

# ---------------------------------------------------------------- 12. render
W_, H_ = [int(x) for x in O['res'].split('x')]
r = sc.render; r.resolution_x, r.resolution_y = W_, H_; r.resolution_percentage = 100; r.engine = 'CYCLES'
cy = sc.cycles; cy.device = 'CPU'; cy.samples = O['samples']; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
cy.use_denoising = True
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
if O['save']: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(O['save']))
print('[foto] scéna hotová %.0f s, renderujem %dx%d, %d vzoriek' % (time.time() - T0, W_, H_, O['samples']))
if O['render']:
    bpy.ops.render.render(write_still=True)
    print('[foto] HOTOVO', out, '%.0f s' % (time.time() - T0))
