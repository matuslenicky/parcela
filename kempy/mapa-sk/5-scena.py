# Scéna 3D mapy v Blenderi (Cycles): model Slovenska na bielom stole, svetlo zo severozápadu.
#   blender -b --factory-startup -P kempy/mapa-sk/5-scena.py -- <uloha.json>      (spúšťa render.py)
# Úloha: {"rezim": "priamo" | "pec-sk" | "pec-ok" | "snimky", "zabery": [{"von": "….npy", "kam": {…}, "w", "h", "okno": [x0, y0, x1, y1]?, "detail": 0–1?}], "vzorky": 32, "vzhlad": {…}}
#   pec-*  = pohľad kolmo zhora na skutočné svetlo a povrch: z neho pec.py poskladá textúry so svetlom (sk-pec.png, ok-pec.png)
#   snimky = terén len ukazuje zapečené textúry (rýchle, bez šumu a bez blikania), stena a tieň na stole sa počítajú naživo; robí obrazy, dlaždice aj let
#   priamo = všetko naživo (na ladenie vzhľadu)
# Jednotka scény = 10 km. Obraz sa uloží ako lineárne RGBA + podiel modelu v pixeli (float16; tieň na stole = alfa mínus podiel modelu), farby robí farby.py.
import bpy, json, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from mapa import DATA, N, rozsah_ok, rozsah_sk
U = 10000.0; SC = os.path.join(DATA, 'scena'); T0 = time.time(); A = json.load(open(sys.argv[sys.argv.index('--') + 1], encoding='utf-8'))
REZIM = A.get('rezim', 'priamo'); V = {'ex': 4.0, 'hrubka': 1.15, 'slnko': [315, 40, 5.0, 4.0], 'slnko_rgb': [1, .93, .82], 'obloha': .55, 'obloha_rgb': [.90, .95, 1.0], 'stena': 'omietka', 'les': 1.0, 'koruna_km': .55, 'koruny': {'zhluk_km': .15, 'zhluk': .85, 'koruna_km': .045, 'koruna': 1.05, 'vlna': .25, 'skara': [.12, .26], 'odtien': [.16, .16]}, 'detail': 0.0, 'hlbka': 0, 'voda_drsnost': .28, 'ok': True, **N['vzhlad'], **A.get('vzhlad', {})}
def pis(*a): print('[mapa %4.0f s]' % (time.time() - T0), *a, flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

# ---------- sieť ----------
def siet(v):
    d = np.load(os.path.join(SC, v + '-siet.npz')); co = d['v'] / U; me = bpy.data.meshes.new(v); r, z = d['rohy'], d['zac']
    me.vertices.add(len(co)); me.vertices.foreach_set('co', co.ravel()); me.loops.add(len(r)); me.loops.foreach_set('vertex_index', r); me.polygons.add(len(z)); me.polygons.foreach_set('loop_start', z)
    me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(z), bool)); ob = bpy.data.objects.new(v, me); sc.collection.objects.link(ob); ob.scale = (1, 1, V['ex'])
    # bočná stena: horná hrana na teréne, dolná na stole
    s = d['stena']; u, inv = np.unique(s, return_inverse=True); inv = inv.reshape(-1, 2); top = co[u]; dno = top.copy(); dno[:, 2] = -V['hrubka'] / V['ex']; w = bpy.data.meshes.new(v + '-stena'); n = len(u)
    w.vertices.add(2 * n); w.vertices.foreach_set('co', np.concatenate([top, dno]).ravel()); q = np.stack([inv[:, 0], inv[:, 1], inv[:, 1] + n, inv[:, 0] + n], 1).astype(np.int32)
    w.loops.add(q.size); w.loops.foreach_set('vertex_index', q.ravel()); w.polygons.add(len(q)); w.polygons.foreach_set('loop_start', np.arange(0, q.size, 4, dtype=np.int32)); w.update(calc_edges=True); w.polygons.foreach_set('use_smooth', np.ones(len(q), bool))
    wo = bpy.data.objects.new(v + '-stena', w); sc.collection.objects.link(wo); wo.scale = (1, 1, V['ex']); return ob, wo

# ---------- materiály ----------
class Uzly:
    def __init__(s, m): s.t = m.node_tree; s.t.nodes.clear(); s.l = s.t.links
    def n(s, typ, **k):
        q = s.t.nodes.new(typ)
        for a, b in k.items(): setattr(q, a, b)
        return q
    def spoj(s, a, b): s.l.new(a, b)
    def vst(s, q, i, v):
        if hasattr(v, 'is_output'): s.l.new(v, q.inputs[i])
        else: q.inputs[i].default_value = v
    def m(s, op, *a, clamp=False):
        q = s.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate(a): s.vst(q, i, v)
        return q.outputs[0]
    def vm(s, op, *a):
        q = s.n('ShaderNodeVectorMath', operation=op)
        for i, v in enumerate(a): s.vst(q, i, v)
        return q.outputs['Value'] if op in ('LENGTH', 'DOT_PRODUCT', 'DISTANCE') else q.outputs[0]
    def mix(s, f, a, b, typ='RGBA', rezim='MIX'):
        q = s.n('ShaderNodeMix', data_type=typ); 
        if typ == 'RGBA': q.blend_type = rezim
        i = {'RGBA': (0, 6, 7, 2), 'FLOAT': (0, 2, 3, 0), 'VECTOR': (0, 4, 5, 1)}[typ]; s.vst(q, i[0], f); s.vst(q, i[1], a); s.vst(q, i[2], b); return q.outputs[i[3]]
    def xyz(s, x, y, z=0.0): q = s.n('ShaderNodeCombineXYZ'); s.vst(q, 0, x); s.vst(q, 1, y); s.vst(q, 2, z); return q.outputs[0]
    def roz(s, v): q = s.n('ShaderNodeSeparateXYZ'); s.vst(q, 0, v); return q.outputs
    def hladko(s, a, b, v): q = s.n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); s.vst(q, 0, v); s.vst(q, 1, a); s.vst(q, 2, b); return q.outputs[0]

OBR = {}
def obrazok(meno, farba):
    if meno not in OBR:
        im = bpy.data.images.load(os.path.join(SC, meno + '.png')); im.colorspace_settings.name = 'sRGB' if farba else 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; OBR[meno] = im
    return OBR[meno]
def bsdf(u, maska=True, **k):
    b = u.n('ShaderNodeBsdfPrincipled'); 
    for a, v in k.items(): u.vst(b, a.replace('_', ' '), v)
    o = u.n('ShaderNodeOutputMaterial'); u.spoj(b.outputs[0], o.inputs[0])
    if maska: q = u.n('ShaderNodeOutputAOV', aov_name='model'); q.inputs['Value'].default_value = 1.0
    return b
DET = []                                                          # uzly s hodnotou „detail“ (0 = vzhľad z diaľky, 1 = zblízka), menia sa počas letu
def teren(meno):
    m = bpy.data.materials.new(meno); m.use_nodes = True; u = Uzly(m); tc = u.n('ShaderNodeTexCoord').outputs['Object']; x, y, z = u.roz(tc)
    def vrstva(v, roz):
        x0, y0, x1, y1 = (q / U for q in roz); uv = u.xyz(u.m('MULTIPLY', u.m('SUBTRACT', x, x0), 1 / (x1 - x0)), u.m('MULTIPLY', u.m('SUBTRACT', y, y0), 1 / (y1 - y0)))
        a = u.n('ShaderNodeTexImage', image=obrazok(v + '-farba', True), extension='EXTEND', interpolation=A.get('interp', 'Linear')); b = u.n('ShaderNodeTexImage', image=obrazok(v + '-sklon', False), extension='EXTEND', interpolation=A.get('interp', 'Linear')); u.spoj(uv, a.inputs[0]); u.spoj(uv, b.inputs[0]); r, g, w = u.roz(b.outputs[0])
        dek = lambda c: (lambda q: u.m('MULTIPLY', u.m('MULTIPLY', q, u.m('ABSOLUTE', q)), 2.5))(u.m('MULTIPLY_ADD', c, 2.0, -1.0))
        return a.outputs[0], a.outputs[1], u.xyz(dek(r), dek(g)), w, b.outputs[1]
    if REZIM != 'pec-ok': f, les, sk, voda, mesto = vrstva('sk', rozsah_sk())
    det = 0.0
    if meno == 'ok' and REZIM == 'pec-ok': f, les, sk, voda, mesto = vrstva('ok', rozsah_ok()); det = 1.0
    elif meno == 'ok':
        F, L, S, W, M = vrstva('ok', rozsah_ok()); x0, y0, x1, y1 = (q / U for q in rozsah_ok())
        d = u.m('MINIMUM', u.m('MINIMUM', u.m('SUBTRACT', x, x0), u.m('SUBTRACT', x1, x)), u.m('MINIMUM', u.m('SUBTRACT', y, y0), u.m('SUBTRACT', y1, y))); kraj = u.hladko(.05, .75, d)
        dv = u.n('ShaderNodeValue'); dv.outputs[0].default_value = V['detail']; DET.append(dv); k = u.m('MULTIPLY', kraj, dv.outputs[0]); det = k
        f, les, sk, voda, mesto = u.mix(k, f, F), u.mix(k, les, L, 'FLOAT'), u.mix(kraj, sk, S, 'VECTOR'), u.mix(k, voda, W, 'FLOAT'), u.mix(k, mesto, M, 'FLOAT')
    # koruny lesa: kopčeky (Voronoi), normála priamo z polohy v bunke, tmavšie škáry medzi nimi
    def koruny(km, sila):
        q = u.n('ShaderNodeTexVoronoi', voronoi_dimensions='2D', feature='F1'); s_ = 10.0 / km; u.vst(q, 'Vector', tc); u.vst(q, 'Scale', s_); u.vst(q, 'Randomness', 1.0)
        o = u.vm('SCALE', u.vm('SUBTRACT', tc, q.outputs['Position'])); o.node.inputs['Scale'].default_value = s_ * sila; ox, oy, _ = u.roz(o); return u.xyz(ox, oy), q.outputs['Distance'], q.outputs['Color']
    ex = V['ex']; sk_ = u.vm('SCALE', sk); sk_.node.inputs['Scale'].default_value = -ex; K = V['koruny']; o1, d1, c1 = koruny(V['koruna_km'], 1.15 * V['les']); nk = o1
    skar = u.m('MULTIPLY', u.hladko(.25, .85, d1), .38 * V['les']); r1 = u.m('MULTIPLY_ADD', u.roz(c1)[0], .22, -.11)
    if meno == 'ok':                                              # zblízka: veľké zhluky korún a v nich drobné koruny
        o2, d2, c2 = koruny(K['zhluk_km'], K['zhluk'] * V['les']); o3, d3, c3 = koruny(K['koruna_km'], K['koruna'] * V['les']); nk = u.mix(det, o1, u.vm('ADD', u.vm('ADD', o2, o3), u.vm('MULTIPLY', o1, (K['vlna'],) * 2 + (0,))), 'VECTOR')
        s2 = u.m('ADD', u.m('MULTIPLY', u.hladko(.25, .85, d2), K['skara'][0] * V['les']), u.m('MULTIPLY', u.hladko(.25, .85, d3), K['skara'][1] * V['les'])); skar = u.mix(det, skar, s2, 'FLOAT')
        r1 = u.mix(det, r1, u.m('ADD', u.m('MULTIPLY_ADD', u.roz(c2)[0], K['odtien'][0], -K['odtien'][0] / 2), u.m('MULTIPLY_ADD', u.roz(c3)[0], K['odtien'][1], -K['odtien'][1] / 2)), 'FLOAT')
    nn = u.vm('ADD', sk_, u.vm('MULTIPLY', nk, u.xyz(les, les, 0.0))); nx, ny, _ = u.roz(nn); nor = u.vm('NORMALIZE', u.xyz(nx, ny, 1.0))
    f = u.mix(u.m('MULTIPLY', skar, les), f, u.mix(1.0, f, (.42, .50, .42, 1), rezim='MULTIPLY')); jas = u.m('MULTIPLY_ADD', u.m('MULTIPLY', r1, les), 1.5, 1.0); f = u.mix(1.0, f, u.xyz(jas, u.m('MULTIPLY_ADD', u.m('SUBTRACT', jas, 1.0), .9, 1.0), u.m('MULTIPLY_ADD', u.m('SUBTRACT', jas, 1.0), .7, 1.0)), rezim='MULTIPLY')
    b = bsdf(u, Base_Color=f, Normal=nor, Roughness=u.mix(voda, .92, V['voda_drsnost'], 'FLOAT')); b.inputs['Specular IOR Level'].default_value = .25; b.inputs['Sheen Weight'].default_value = 0.0
    u.spoj(u.mix(voda, .10, .5, 'FLOAT'), b.inputs['Specular IOR Level']); return m

def pecene(meno):
    """terén s hotovým svetlom: farba = zapečená textúra, v okolí kempu prechod do podrobnej"""
    m = bpy.data.materials.new(meno); m.use_nodes = True; u = Uzly(m); tc = u.n('ShaderNodeTexCoord').outputs['Object']; x, y, z = u.roz(tc)
    def vrstva(v, roz): x0, y0, x1, y1 = (q / U for q in roz); a = u.n('ShaderNodeTexImage', image=obrazok(v + '-pec', True), extension='EXTEND', interpolation=A.get('interp', 'Cubic')); u.spoj(u.xyz(u.m('MULTIPLY', u.m('SUBTRACT', x, x0), 1 / (x1 - x0)), u.m('MULTIPLY', u.m('SUBTRACT', y, y0), 1 / (y1 - y0))), a.inputs[0]); return a.outputs[0]
    f = vrstva('sk', rozsah_sk()) if not A.get('len_ok') else None
    if meno == 'ok':
        F = vrstva('ok', rozsah_ok()); x0, y0, x1, y1 = (q / U for q in rozsah_ok())
        if f is None: f = F
        else:
            d = u.m('MINIMUM', u.m('MINIMUM', u.m('SUBTRACT', x, x0), u.m('SUBTRACT', x1, x)), u.m('MINIMUM', u.m('SUBTRACT', y, y0), u.m('SUBTRACT', y1, y))); dv = u.n('ShaderNodeValue'); dv.outputs[0].default_value = V['detail']; DET.append(dv); f = u.mix(u.m('MULTIPLY', u.hladko(.03, .36, d), dv.outputs[0]), f, F)
    e = u.n('ShaderNodeEmission'); u.spoj(f, e.inputs[0]); e.inputs[1].default_value = A['pec_nasob']; o = u.n('ShaderNodeOutputMaterial'); u.spoj(e.outputs[0], o.inputs[0])
    for a in ('model', 'teren'): q = u.n('ShaderNodeOutputAOV', aov_name=a); q.inputs['Value'].default_value = 1.0
    m.cycles.emission_sampling = 'NONE'; return m                                                # terén nie je lampa: bez tohto by každý trojuholník bol svetlom (pamäť aj čas navyše)

def stena(typ):
    m = bpy.data.materials.new('stena'); m.use_nodes = True; u = Uzly(m); tc = u.n('ShaderNodeTexCoord').outputs['Object']; x, y, z = u.roz(tc); zz = u.m('MULTIPLY', z, V['ex'])
    if typ == 'drevo':                                            # vrstvená breza: svetlé a tmavšie dýhy, jemné vlákno pozdĺž steny
        n = u.n('ShaderNodeTexNoise', noise_dimensions='3D'); u.vst(n, 'Vector', u.xyz(u.m('MULTIPLY', x, 1.6), u.m('MULTIPLY', y, 1.6), u.m('MULTIPLY', zz, 60.0))); u.vst(n, 'Scale', 1.0); u.vst(n, 'Detail', 3.0)
        l = u.m('FRACT', u.m('MULTIPLY', zz, 1 / .30)); p = u.m('MULTIPLY', u.hladko(.46, .50, l), u.m('SUBTRACT', 1.0, u.hladko(.96, 1.0, l)))
        f = u.mix(p, (.78, .62, .42, 1), (.60, .43, .26, 1)); f = u.mix(u.m('MULTIPLY', n.outputs[0], .5), f, u.mix(1.0, f, (.72, .66, .58, 1), rezim='MULTIPLY')); bsdf(u, Base_Color=f, Roughness=.6)
    else:                                                         # svetlá sadra s jemným zrnom a tenkými vrstvami
        n = u.n('ShaderNodeTexNoise', noise_dimensions='3D'); u.vst(n, 'Vector', u.xyz(x, y, zz)); u.vst(n, 'Scale', 14.0); u.vst(n, 'Detail', 5.0)
        l = u.m('FRACT', u.m('MULTIPLY', zz, 1 / .23)); p = u.m('MULTIPLY', u.m('SUBTRACT', 1.0, u.hladko(.0, .10, l)), .20); f = u.mix(u.m('MULTIPLY', n.outputs[0], .35), (.86, .83, .77, 1), (.72, .68, .61, 1)); f = u.mix(p, f, (.55, .50, .43, 1)); bsdf(u, Base_Color=f, Roughness=.85)
    return m

obs = [siet(n) for n in {'pec-sk': ('cele',), 'pec-ok': ('ok',)}.get(REZIM, ('ok',) if A.get('len_ok') else ('sk', 'ok') if V['ok'] else ('sk',))]; ms = stena(V['stena'])
for ob, wo in obs: ob.data.materials.append((pecene if REZIM == 'snimky' else teren)('ok' if ob.name == 'ok' else 'sk')); wo.data.materials.append(ms)
pis('siete a materialy')
# stôl: zachytáva len tieň, pozadie ostane presne biele
me = bpy.data.meshes.new('stol'); R = 400; me.from_pydata([(-R, -R, 0), (R, -R, 0), (R, R, 0), (-R, R, 0)], [], [(0, 1, 2, 3)]); st = bpy.data.objects.new('stol', me); st.location.z = -V['hrubka'] - .002; sc.collection.objects.link(st); st.is_shadow_catcher = True
mt = bpy.data.materials.new('stol'); mt.use_nodes = True; bsdf(Uzly(mt), False, Base_Color=(.9, .9, .9, 1), Roughness=.9); me.materials.append(mt)
if A.get('stol'):                                                 # tieň na stole je zapečený (stol-pec.png, počas letu sa nemení): kamera vidí obrázok tieňa, skutočný stôl len odráža svetlo na bočnú stenu
    st.is_shadow_catcher = False; st.visible_camera = False; x0, y0, x1, y1 = (q / U for q in A['stol']); m2 = bpy.data.materials.new('tien'); m2.use_nodes = True; u = Uzly(m2); x, y, _ = u.roz(u.n('ShaderNodeTexCoord').outputs['Object'])
    a = u.n('ShaderNodeTexImage', image=obrazok('stol-pec', False), extension='EXTEND', interpolation='Linear'); u.spoj(u.xyz(u.m('MULTIPLY', u.m('SUBTRACT', x, x0), 1 / (x1 - x0)), u.m('MULTIPLY', u.m('SUBTRACT', y, y0), 1 / (y1 - y0))), a.inputs[0]); s = u.n('ShaderNodeMixShader'); u.spoj(a.outputs[0], s.inputs[0]); u.spoj(u.n('ShaderNodeBsdfTransparent').outputs[0], s.inputs[1])
    e = u.n('ShaderNodeEmission'); e.inputs[0].default_value = (0, 0, 0, 1); u.spoj(e.outputs[0], s.inputs[2]); o = u.n('ShaderNodeOutputMaterial'); u.spoj(s.outputs[0], o.inputs[0]); m2.cycles.emission_sampling = 'NONE'
    p2 = bpy.data.meshes.new('tien'); p2.from_pydata([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [], [(0, 1, 2, 3)]); p2.materials.append(m2); t2 = bpy.data.objects.new('tien', p2); t2.location.z = st.location.z + .001; sc.collection.objects.link(t2); t2.visible_diffuse = t2.visible_glossy = t2.visible_shadow = False
# ---------- svetlo ----------
az, el, sila, uhol = V['slnko']; L = bpy.data.lights.new('slnko', 'SUN'); L.energy = sila; L.angle = math.radians(uhol); L.color = V['slnko_rgb']; lo = bpy.data.objects.new('slnko', L); sc.collection.objects.link(lo); lo.rotation_euler = (math.radians(90 - el), 0, math.radians(180 - az))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = next((n for n in w.node_tree.nodes if n.type == 'BACKGROUND'), None) or w.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value = (*V['obloha_rgb'], 1); bg.inputs[1].default_value = V['obloha']
wo_ = next((n for n in w.node_tree.nodes if n.type == 'OUTPUT_WORLD'), None) or w.node_tree.nodes.new('ShaderNodeOutputWorld'); w.node_tree.links.new(bg.outputs[0], wo_.inputs[0])
# ---------- render ----------
r = sc.render; r.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = A.get('vzorky', 32); c.use_adaptive_sampling = True; c.adaptive_threshold = A.get('prah', .02); c.use_denoising = ODSUM = A.get('odsum', True); c.adaptive_min_samples = A.get('najmenej', 0); c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = A.get('vstupy', 'RGB_ALBEDO_NORMAL'); c.denoising_prefilter = A.get('predfilter', 'ACCURATE')
c.max_bounces = c.diffuse_bounces = A.get('odrazy', 1); c.glossy_bounces = 1; c.transmission_bounces = 0; c.caustics_reflective = c.caustics_refractive = False; r.film_transparent = True; r.use_persistent_data = len(A['zabery']) > 1; r.threads_mode = 'FIXED'; r.threads = int(os.environ.get('VLAKNA', 7)); c.seed = 1
im_ = r.image_settings; im_.media_type = 'MULTI_LAYER_IMAGE'; im_.file_format = 'OPEN_EXR_MULTILAYER'; im_.color_depth = '16'; im_.exr_codec = 'NONE'; r.resolution_percentage = 100
if hasattr(im_, 'use_exr_interleave'): im_.use_exr_interleave = True
for a in ('model', 'teren') if REZIM == 'snimky' else ('model',): ao = sc.view_layers[0].aovs.add(); ao.name = a; ao.type = 'VALUE'
if REZIM == 'snimky': sc.view_layers[0].cycles.denoising_store_passes = ODSUM; c.filter_width = 1.35                 # terén sa berie neodšumený (šum nemá), odšumenie patrí len stene a tieňu na stole
def exr(p):
    """nekomprimovaný EXR s vrstvami -> {kanál: pole}"""
    b = open(p, 'rb').read(); o = 8; h = {}
    while b[o]:
        e = b.index(b'\0', o); n = b[o:e].decode(); f = b.index(b'\0', e + 1); s = int.from_bytes(b[f + 1:f + 5], 'little'); h[n] = b[f + 5:f + 5 + s]; o = f + 5 + s
    x0, y0, x1, y1 = np.frombuffer(h['dataWindow'], np.int32); W, H = x1 - x0 + 1, y1 - y0 + 1; c = h['channels']; i = 0; K = []; o += 1
    while c[i]: e = c.index(b'\0', i); K.append((c[i:e].decode(), int(np.frombuffer(c, np.int32, 1, e + 1)[0]))); i = e + 17
    T = {0: np.uint32, 1: np.float16, 2: np.float32}; dt = np.dtype([('y', np.int32), ('s', np.int32)] + [(k, T[t], (W,)) for k, t in K]); z = np.frombuffer(b, np.uint64, H, o); assert h['compression'][0] == 0 and int(z[-1] - z[0]) == (H - 1) * dt.itemsize
    d = np.frombuffer(b, dt, H, int(z.min())); return {k: d[k] for k, _ in K}
cam = bpy.data.cameras.new('kam'); co = bpy.data.objects.new('kam', cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_start, cam.clip_end = .1, 2000; cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 36
from mathutils import Matrix, Vector
def kamera(k):
    """k: ciel [x, y, z] v jednotkách scény, vzd, sklon (° od vodorovnej), kurz (° od osi y v smere hodín), zorny (vodorovný uhol, °)"""
    if 'zhora' in k: x0, y0, x1, y1 = k['zhora']; cam.type = 'ORTHO'; cam.ortho_scale = x1 - x0; co.matrix_world = Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, 50)); return
    t = Vector(k['ciel']); s, h = math.radians(k['sklon']), math.radians(k['kurz']); f = Vector((math.sin(h) * math.cos(s), math.cos(h) * math.cos(s), -math.sin(s))); vp = Vector((math.cos(h), -math.sin(h), 0)); hore = vp.cross(f)
    co.matrix_world = Matrix.Translation(t - f * k['vzd']) @ Matrix((vp, hore, -f)).transposed().to_4x4(); cam.lens = 18 / math.tan(math.radians(k['zorny']) / 2); cam.shift_x, cam.shift_y = k.get('posun', (0, 0))
    if V['hlbka']: cam.dof.use_dof = True; cam.dof.focus_distance = k['vzd']; cam.dof.aperture_fstop = cam.lens / 1000 / (V['hlbka'] * 2)
def pohyb(a, b):
    """kamera sa počas uzávierky pohne z polohy a do b: rozmazanie pohybom ako pri skutočnej kamere"""
    co.animation_data_clear(); co.rotation_mode = 'QUATERNION'; q0 = None
    for f, k in ((.5, a), (1.5, b)):
        kamera(k); p, q, _ = co.matrix_world.decompose(); q = -q if q0 and q0.dot(q) < 0 else q; q0 = q; co.location, co.rotation_quaternion = p, q; co.keyframe_insert('location', frame=f); co.keyframe_insert('rotation_quaternion', frame=f)
if any('pohyb' in z for z in A['zabery']):
    r.use_motion_blur = True; r.motion_blur_shutter = 1.0; r.motion_blur_position = 'CENTER'
    for ob in sc.objects:
        if ob.type == 'MESH': ob.cycles.use_motion_blur = ob.cycles.use_deform_motion = False
for z in A['zabery']:
    if os.path.exists(z['von']): continue
    if 'pohyb' in z: pohyb(*z['pohyb']); sc.frame_set(1)
    else: co.animation_data_clear(); kamera(z['kam'])
    r.resolution_x, r.resolution_y = z['w'], z['h']; ok = z.get('okno'); r.use_border = r.use_crop_to_border = bool(ok)
    if ok: r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = ok[0] / z['w'], ok[2] / z['w'], 1 - ok[3] / z['h'], 1 - ok[1] / z['h']
    for dv in DET: dv.outputs[0].default_value = z.get('detail', V['detail'])
    t = time.time(); tmp = z['von'][:-4] + '.exr'; r.filepath = tmp; bpy.ops.render.render(write_still=True); d = exr(tmp); q = lambda *k: next(d[n] for n in d if n.endswith(k)); p = np.stack([q('Combined.' + c) for c in 'RGBA'] + [q('model.X', 'model.V')], -1).astype(np.float32)
    if REZIM == 'snimky' and ODSUM: T = np.clip(q('teren.X', 'teren.V'), 0, 1).astype(np.float32)[..., None]; p[..., :3] = p[..., :3] * (1 - T) + np.stack([q('Noisy Image.' + c) for c in 'RGB'], -1) * T
    p = p.astype(np.float16); del d; os.remove(tmp)
    np.save(z['von'] + '.tmp.npy', p); os.replace(z['von'] + '.tmp.npy', z['von']); pis('ZABER', os.path.basename(z['von']), p.shape[1], 'x', p.shape[0], 'za %.1f s' % (time.time() - t))
