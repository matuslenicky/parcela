# Obytné vozidlá na skutočnej dodávke (katalóg izby parcely). Základ je prevedený skutočný model z real.py (models/out/<zaklad>.glb):
#   obytná dodávka = tá istá dodávka predĺžená v ráme (rázvor a zadný previs výrobcu), so zvýšenou strechou, obytnými oknami,
#                    markízou, strešným oknom a solárom (ako obytné dodávky na Ducate L3H2 / L4H3),
#   obytné auto    = kabína dodávky + nadstavba (polointegrované s čiapkou nad kabínou, alebo s alkovňou), zadná náprava v rázvore výrobcu.
#   blender -b --factory-startup -P kempy/models/obytne.py -- <zadanie.json> <out dir> [--only id,id]
# zadanie.json: [{id, cat: campervan|motorhome, src: GLB základu, zaklad: "ducato", L, W, H, wb, strecha (mm; strecha = výška plechovej strechy
#   dodávky), layout: semi|alcove, color, metal, okP / okL (okná vpravo / vľavo ako pomery dĺžky nadstavby), dvere, garaz}]
# Výstup ako real.py: metre, predok +X, stred pôdorysu v počiatku, kolesá na zemi. Bez značiek (tie zmazal už real.py).
import bpy, bmesh, json, math, os, re, sys
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shell import *
from car import NC, NS, lin
from camper import window, box_ctrl, stations, plate

MATDEF.update({
    'nadstavba': ('#f2f2ef', .26, 0.0, .55, 0),      # sklolaminát nadstavby
    'sklo tmave': ('#0b0e11', .05, 0.0, 1.0, 0),     # tónované okná nákladného priestoru (vnútri nie je nič, čo by malo byť vidno)
    'okno ram': ('#16181a', .38, 0.0, 0, 0),
    'heki kupola': ('#59636a', .12, 0.0, 1.0, 0),    # dymové akrylové strešné okno
    'solar': ('#111b2a', .08, .3, 1.0, 0),
    'mriezka': ('#121314', .6, 0.0, 0, 0),
    'markiza': ('#c9ccce', .3, .85, 0, 0),           # hliníková kazeta markízy
})

# miesta na skutočných modeloch (d = m od predku pri dĺžke z real.json), zmerané na vrcholoch: rez nesmie prejsť dverami ani podbehom
BASE = {
    'ducato': dict(c1=3.4355,       # zadná hrana posuvných dverí 3.419, lišta 3.430, začiatok zadného podbehu 3.438: tu sa predlžuje rázvor
                   c2=4.47,         # koniec zadného podbehu 4.412, zadný nárazník od 4.536: tu sa predlžuje zadný previs
                   kab=2.245,       # posledné vrcholy kabíny (B-stĺpik, predná hrana posuvných dverí) 2.228, ďalšie 2.265
                   za=2.03, zb=2.10,  # bočnica nad pásom 2.03 m (y 0.935) až po hranu strechy: tento pás sa pri vyššej streche natiahne
                   da=1.70, db=2.30),  # strecha kabíny stúpa za čelným sklom (ako pri vysokej streche výrobcu)
    'vito': dict(),                 # bez predĺženia: model je už dlhý Vito (5,14 m, rázvor 3,20 m), ktorý zodpovedá obytnej verzii
}
PAINT = re.compile(r'varnish|paint|lak\b|body|karos', re.I)
KOLESA = .80                                                 # m: nad touto výškou sa pri menšom modeli dorovná výška (kolesá ostanú okrúhle)


def mierka(body, c):
    """Menší alebo nižší brat dodávky (MPV z Vita): rovnomerne na dĺžku zo zadania, výška sa dorovná len nad kolesami."""
    me = body.data; xs = [v.co.x for v in me.vertices]; s = c['L'] / 1000 / (max(xs) - min(xs)); me.transform(Matrix.Scale(s, 4))
    H1 = max(v.co.z for v in me.vertices); z0 = KOLESA * s; k = (c['H'] / 1000 - z0) / (H1 - z0)
    for v in me.vertices:
        if v.co.z > z0: v.co.z = z0 + (v.co.z - z0) * k
    me.update(); c['_d'] = lambda d: d * s; c['_z'] = lambda z: z * s if z * s <= z0 else z0 + (z * s - z0) * k
    print('[obytne] %s: mierka %.3f, výška nad kolesami × %.3f' % (c['id'], s, k))
RUBBER = re.compile(r'rubber|tyre|tire|pneu|guma', re.I)
GLASS = re.compile(r'sklo|glass|window', re.I)


def load(src):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    for o in obs:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    for o in list(bpy.context.scene.objects):
        if o.type != 'MESH': bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(obs) > 1: bpy.ops.object.join()
    return bpy.context.view_layer.objects.active


def islands(bm):
    par = list(range(len(bm.verts)))
    def f(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for e in bm.edges:
        a, b = f(e.verts[0].index), f(e.verts[1].index)
        if a != b: par[a] = b
    g = {}
    for v in bm.verts: g.setdefault(f(v.index), []).append(v)
    return list(g.values())


def wheels(bm, mats, XF, L0):
    """Kolesá = ostrovy s gumou (stred, polomer, šírka); ku kolesu patria aj ostrovy vnútri jeho valca (disk, brzda, matice)."""
    bm.verts.ensure_lookup_table(); isl = islands(bm)
    rub = {i for i, m in enumerate(mats) if m and RUBBER.search(m.name)}
    box = {}
    for vs in isl:
        if not any(f.material_index in rub for v in vs for f in v.link_faces): continue
        k = (XF - sum(v.co.x for v in vs) / len(vs) < L0 / 2, sum(v.co.y for v in vs) > 0)
        b = box.setdefault(k, [1e9, -1e9, 1e9, -1e9, 1e9, -1e9])
        for v in vs:
            b[0] = min(b[0], v.co.x); b[1] = max(b[1], v.co.x); b[2] = min(b[2], v.co.y); b[3] = max(b[3], v.co.y); b[4] = min(b[4], v.co.z); b[5] = max(b[5], v.co.z)
    out = []
    for (front, left), b in box.items():
        w = dict(front=front, s=1 if left else -1, d=XF - (b[0] + b[1]) / 2, y=(b[2] + b[3]) / 2, z=(b[4] + b[5]) / 2, R=(b[5] - b[4]) / 2, hw=(b[3] - b[2]) / 2, verts=[])
        X = XF - w['d']
        for vs in isl:
            if all((v.co.x - X) ** 2 + (v.co.z - w['z']) ** 2 <= (w['R'] + .02) ** 2 and abs(v.co.y - w['y']) <= w['hw'] + .08 for v in vs): w['verts'] += vs
        out.append(w)
    return out


class RealSurf:
    """Povrch skutočného modelu pre Detail (okná a lišty premietnuté na karosériu): lúče na sieť namiesto funkcií Shell."""
    def __init__(self, ob, L):
        self.L = L; self.side = 1
        self.bvh = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
    def hit(self, o, d):
        return self.bvh.ray_cast(Vector(o), Vector(d))[0]
    def side_y(self, d, z):
        h = self.hit((self.L / 2 - d, self.side * 4.0, z), (0, -self.side, 0)); return abs(h.y) if h else 0.0
    def top_z(self, d, y):
        h = self.hit((self.L / 2 - d, y, 6.0), (0, 0, -1)); return h.z if h else 0.0
    def front_d(self, y, z):
        h = self.hit((self.L / 2 + 3, y, z), (-1, 0, 0)); return self.L / 2 - h.x if h else 0.0
    def rear_d(self, y, z):
        h = self.hit((-self.L / 2 - 3, y, z), (1, 0, 0)); return self.L / 2 - h.x if h else self.L


def paint_body(body, c):
    """Farba karosérie podľa zadania (kabína obytného auta biela ako nadstavba)."""
    if not c.get('color'): return
    for sl in body.material_slots:
        m = sl.material
        if not m or not PAINT.search(m.name) or not m.use_nodes: continue
        b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not b: continue
        if b.inputs['Base Color'].is_linked:                            # farba vo farbe vrcholov (Ducato): zrušiť, textúru nechať
            if any(n.type == 'TEX_IMAGE' for n in m.node_tree.nodes): continue
            for l in list(b.inputs['Base Color'].links): m.node_tree.links.remove(l)
        b.inputs['Base Color'].default_value = srgb(c['color']); b.inputs['Metallic'].default_value = c.get('metal', 0.0)
        b.inputs['Roughness'].default_value = .32 if c.get('metal') else .28
        m.diffuse_color = srgb(c['color'])


def dark_glass(body, XF, d_from):
    """Sklá za kabínou (zadné dvere) nepriehľadné tmavé: nákladný priestor je prázdny."""
    me = body.data; mi = None
    for i, sl in enumerate(body.material_slots):
        if sl.material and GLASS.search(sl.material.name):
            if mi is None: me.materials.append(M('sklo tmave')); mi = len(me.materials) - 1
            for p in me.polygons:
                if p.material_index == i and XF - p.center.x > d_from: p.material_index = mi


def roof_profile(bm, XF, d0, d1, step=.05):
    """Výška strechy kabíny pri osi (|y| < 0.55) po krokoch od d0 po d1 → funkcia z(d)."""
    bins = {}
    for v in bm.verts:
        d = XF - v.co.x
        if d0 - step <= d <= d1 + step and abs(v.co.y) < .55:
            k = round((d - d0) / step); bins[k] = max(bins.get(k, 0), v.co.z)
    ks = sorted(bins); ds = [d0 + k * step for k in ks]; zs = [bins[k] for k in ks]
    zs = [max(zs[max(0, i - 1):i + 2]) for i in range(len(zs))]          # vyhladiť zárezy (tesnenia, anténa)
    def z(d):
        if d <= ds[0]: return zs[0]
        for i in range(len(ds) - 1):
            if ds[i] <= d <= ds[i + 1]: return lerp(zs[i], zs[i + 1], (d - ds[i]) / (ds[i + 1] - ds[i]))
        return zs[-1]
    return z


def place(ob, dx):
    """Shell stavia v strede (X = L/2 - x): posun na miesto v súradniciach základu."""
    ob.data.transform(Matrix.Translation((dx, 0, 0)))


# ---------------------------------------------------------------- obytná dodávka
def campervan(c, body, P):
    if c.get('mensi'): mierka(body, c)
    me = body.data; bm = bmesh.new(); bm.from_mesh(me)
    XF = max(v.co.x for v in bm.verts); L0 = XF - min(v.co.x for v in bm.verts); H0 = max(v.co.z for v in bm.verts)
    Lt = c['L'] / 1000; info = 'bez predĺženia'
    if 'c1' in P:                                            # predĺžiť rám a zvýšiť strechu
        W4 = wheels(bm, [s.material for s in body.material_slots], XF, L0)
        fo = sum(w['d'] for w in W4 if w['front']) / 2; wb0 = sum(w['d'] for w in W4 if not w['front']) / 2 - fo
        dWB = c['wb'] / 1000 - wb0; dRO = Lt - L0 - dWB; dH = c.get('strecha', 0) / 1000 - H0
        near = [round(XF - v.co.x, 4) for v in bm.verts if min(abs(XF - v.co.x - P['c1']), abs(XF - v.co.x - P['c2'])) < .0015]
        if near: print('[obytne] POZOR: vrcholy tesne pri reze', near[:8])
        for v in bm.verts:
            d = XF - v.co.x
            if dH > 0: v.co.z += dH * sstep(P['za'], P['zb'], v.co.z) * sstep(P['da'], P['db'], d)
            v.co.x -= (dWB if d > P['c1'] else 0.0) + (dRO if d > P['c2'] else 0.0)
        info = 'rázvor %.3f -> %.3f, previs %+.3f, strecha %.3f -> %.3f m' % (wb0, wb0 + dWB, dRO, H0, H0 + max(dH, 0))
    else: Lt = L0
    bm.to_mesh(me); bm.free()
    paint_body(body, c)
    if 'kab' in P: dark_glass(body, XF, P['kab'])
    me.transform(Matrix.Translation((Lt / 2 - XF, 0, 0))); me.update()          # predok na +Lt/2
    rs = RealSurf(body, Lt); D = Detail(rs); Hr = max(v.co.z for v in me.vertices)
    KIT[c.get('kit', c['zaklad'])](D, rs, c, Lt, Hr)
    det = D.finish(c['id'] + ' detaily')
    print('[obytne] %s: %s' % (c['id'], info))
    return [body, det]


def awning(D, rs, Lt, a0, a1, zc, dy=.05):
    """Markíza v hliníkovej kazete na pravom boku (strana posuvných dverí)."""
    rs.side = -1; am = (a0 + a1) / 2; yw = max(rs.side_y(d, zc) for d in lin(a0, a1, 9))
    D.box((Lt / 2 - am, -(yw + dy), zc), (a1 - a0, .09, .12), 'markiza', bevel=.03)
    for a in (a0, a1): D.box((Lt / 2 - a, -(yw + dy), zc), (.03, .095, .125), 'plast', bevel=.01)


def kit_ducato(D, rs, c, Lt, Hr):
    """Ducato L3H2 / L4H3: okná vľavo dve a vpravo v posuvných dverách, mriežky chladničky, markíza, strešné okná, solár, schodík."""
    zw0, zw1 = c.get('okz', (1.20, 1.68))
    rs.side = 1
    for a, b in c.get('okL', [(2.42, 3.30), (Lt - 1.62, Lt - .80)]): window(D, 'side', a, zw0, b, zw1, s=1, r=.07, frame='okno ram', glass='sklo tmave')
    rs.side = -1
    for a, b in c.get('okP', [(2.40, 3.25)]): window(D, 'side', a, zw0, b, zw1, s=-1, r=.07, frame='okno ram', glass='sklo tmave')
    rs.side = 1                                              # vetracie mriežky chladničky vľavo za prvým oknom, plniace hrdlo vody
    for z0 in (.70, 1.48):
        D.patch('side', rect(3.42, z0, 3.86, z0 + .15, .02), .006, 'mriezka', s=1, skirt=.006, step=.06)
        for k in range(1, 6): D.strip('side', [(3.45, z0 + k * .025), (3.83, z0 + k * .025)], .008, .009, 'plast svetly', s=1)
    D.patch('side', circle(Lt - 1.9, .95, .045, 16), .008, 'plast biely', s=1, skirt=.008, step=.03)
    awning(D, rs, Lt, 2.35, min(Lt - .55, 2.35 + 4.0), Hr - .19)
    for dd, (sx, sy) in ((2.55, (.96, .66)), (Lt - 1.25, (.52, .52))):   # strešné okno nad sedením, malé vzadu, solár
        z = max(rs.top_z(dd + q, y) for q in (-sx / 2, 0, sx / 2) for y in (-sy / 2, 0, sy / 2))
        D.box((Lt / 2 - dd, 0, z + .02), (sx, sy, .07), 'plast biely', bevel=.025)
        D.box((Lt / 2 - dd, 0, z + .05), (sx - .14, sy - .14, .04), 'heki kupola', bevel=.015)
    ds = (2.55 + Lt - 1.25) / 2; z = max(rs.top_z(ds + q, y) for q in (-.6, 0, .6) for y in (-.3, 0, .3))
    D.box((Lt / 2 - ds, 0, z + .03), (1.20, .56, .03), 'solar', bevel=.006)
    D.box((Lt / 2 - ds, 0, z + .012), (1.24, .60, .02), 'markiza', bevel=.004)
    D.box((Lt / 2 - 2.82, -1.0, .33), (.62, .20, .035), 'lesk cierny', bevel=.008)       # výsuvný schodík pod posuvnými dverami


def kit_vito(D, rs, c, Lt, Hr):
    """Vito dlhý (rázvor 3,20 m) ako malá obytná dodávka so zdvíhacou strechou: tónované okná po celej dĺžke, výklopná strecha, markíza."""
    zw0, zw1 = 1.10, 1.64
    rs.side = 1
    for a, b in ((2.42, 3.62), (3.80, 4.78)): window(D, 'side', a, zw0, b, zw1, s=1, r=.05, frame='lesk cierny', glass='sklo tmave', fw=.02)
    rs.side = -1
    for a, b in ((2.48, 3.58), (3.82, 4.78)): window(D, 'side', a, zw0 + .02, b, zw1, s=-1, r=.05, frame='lesk cierny', glass='sklo tmave', fw=.02)
    a0, a1 = 1.95, 4.88; zt = c['H'] / 1000                  # zdvíhacia strecha: nízky oblý kryt, jeho vrch je celková výška
    zr = max(rs.top_z(d, 0) for d in lin(a0 + .3, a1 - .3, 7))
    D.blob((Lt / 2 - (a0 + a1) / 2, 0, zr - .04), ((a1 - a0) / 2, .74, zt - zr + .04), 'nadstavba', e=4.2, seg=32, rings=12)
    awning(D, rs, Lt, 2.30, 4.75, 1.70, dy=.045)


def kit_mpv(D, rs, c, Lt, Hr):
    """Osobné MPV: tónované okná po bokoch, okno v zadných dverách, strešné lyžiny. Miesta sú v mierke základu (Vito), prepočíta ich mierka()."""
    d, z = c['_d'], c['_z']; o = dict(r=.05, frame='lesk cierny', glass='sklo tmave', fw=.02)
    for s, ok in ((1, ((2.42, 3.62), (3.80, 4.80))), (-1, ((2.48, 3.58), (3.82, 4.80)))):
        rs.side = s
        for a, b in ok: window(D, 'side', d(a), z(1.09), d(b), z(1.66), s=s, **o)
    window(D, 'rear', -d(.66), z(1.13), d(.66), z(1.66), **o)
    for s in (1, -1):                                        # lyžiny kopírujú strechu
        rs.side = s; y = s * d(.70); a0, a1 = d(1.95), d(4.70); q = [lerp(a0, a1, i / 7) for i in range(8)]
        for a, b in zip(q, q[1:]):
            za, zb = rs.top_z(a, y), rs.top_z(b, y); D.box((Lt / 2 - (a + b) / 2, y, (za + zb) / 2 + .035), (b - a + .02, .036, .030), 'markiza', bevel=.008, rot=Matrix.Rotation(math.atan2(zb - za, b - a), 4, 'Y'))
        for a in (a0 + .05, (a0 + a1) / 2, a1 - .05): D.box((Lt / 2 - a, y, rs.top_z(a, y) + .014), (.10, .030, .034), 'markiza', bevel=.006)


def kit_minibus(D, rs, c, Lt, Hr):
    """Minibus na predĺženej dodávke: rad okien po oboch stranách a okná v zadných dverách."""
    n = c.get('okien', 4); a0, a1, g = 2.36, Lt - .34, .09; w = (a1 - a0 - g * (n - 1)) / n; o = dict(r=.06, frame='lesk cierny', glass='sklo tmave', fw=.02)
    for s in (1, -1):
        rs.side = s
        for i in range(n): window(D, 'side', a0 + i * (w + g), 1.24, a0 + i * (w + g) + w, 1.98, s=s, **o)
    for s in (1, -1): window(D, 'rear', min(s * .07, s * .82), 1.24, max(s * .07, s * .82), 1.96, **o)


KIT = {'ducato': kit_ducato, 'vito': kit_vito, 'mpv': kit_mpv, 'minibus': kit_minibus}


# ---------------------------------------------------------------- obytné auto: kabína + nadstavba
def motorhome(c, body, P):
    me = body.data; bm = bmesh.new(); bm.from_mesh(me)
    XF = max(v.co.x for v in bm.verts); L0 = XF - min(v.co.x for v in bm.verts)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=(XF - P['kab'], 0, 0), plane_no=(1, 0, 0), clear_inner=True)
    mats = [s.material for s in body.material_slots]
    W2 = [w for w in wheels(bm, mats, XF, L0) if w['front']]
    fo = sum(w['d'] for w in W2) / len(W2); R = sum(w['R'] for w in W2) / len(W2); tw = 2 * max(w['hw'] for w in W2)
    Lt, W, H = c['L'] / 1000, c['W'] / 1000, c['H'] / 1000; c2 = W / 2; wb = c['wb'] / 1000; dR = fo + wb
    dy = c.get('rozchod', 1980) / 2000 - abs(W2[0]['y'])                          # podvozok pre obytné autá má širší zadný rozchod
    for w in W2:                                                               # zadné kolesá = kópia predných v rázvore výrobcu
        fs = list({f for v in w['verts'] for f in v.link_faces})
        r = bmesh.ops.duplicate(bm, geom=list(set(w['verts'])) + list({e for f in fs for e in f.edges}) + fs)
        bmesh.ops.translate(bm, verts=[g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)], vec=(-wb, w['s'] * dy, 0))
    zr = roof_profile(bm, XF, 1.2, P['kab'])
    bm.to_mesh(me); bm.free(); c.setdefault('color', '#f1f1ee'); paint_body(body, c)
    d0 = P['kab'] - .01; zf = c.get('podlaha', .62); Hb = H - .06; Lb = Lt - d0 - .03      # zadný nárazník 3 cm za stenou
    alc = c.get('layout') == 'alcove'
    # nadstavba: rovné čelo za kabínou, zaoblené hrany, mierne zaoblený zadok
    wf = lambda x: c2 * sup(x / .02, 3.2) * sup((Lb - x) / .09, 3.4)
    top = lambda x: zf + (Hb - zf) * sup((Lb - x) / .14, 3.0)
    bot = lambda x: zf
    sh = Shell(Lb, box_ctrl(wf, top, bot, lambda x: 0.0, lambda x: Hb), NC, NS)
    box = sh.build(c['id'] + ' nadstavba', stations(Lb, [(.02, True), (.14, False), (.09, False)]), [M('nadstavba')], lambda h, x: 0)
    xr = dR - d0                                                              # zadná náprava v súradniciach nadstavby
    cut_cylinders(box, [(Lb / 2 - xr, s * (c2 + .06 - (tw + .16) / 2), R, R + .07, tw + .16) for s in (-1, 1)], M('podbeh'))
    shade(box.data, 40)
    D = Detail(sh); nadstavba(D, c, Lb, c2, zf, Hb, xr, R, alc)
    det = D.finish(c['id'] + ' nadstavba detaily')
    for o in (box, det): place(o, XF - d0 - Lb / 2)
    # čiapka nad kabínou (polointegrované) alebo alkovňa: od jej špičky po čelo nadstavby
    if alc:
        dt = c.get('alk', .78); Lc = d0 + .02 - dt; zb0 = max(zr(1.45) + .03, 2.10)
        zm = Hb - .42; base = lambda x: max(zb0, zr(dt + x) + .015)
        zbot = lambda x: base(x) + (zm - base(x)) * (1 - sup(x / .32, 2.2))
        ztop = lambda x: zm + (Hb - .004 - zm) * sup(x / .42, 2.0)
        wfc = lambda x: (c2 - .004) * sup(x / .30, 3.0)
    else:
        dt = c.get('cap', 1.40); Lc = d0 + .02 - dt; zb0 = zr(dt) + .012
        zbot = lambda x: zr(dt + x) + .012
        ztop = lambda x: zb0 + (Hb - .004 - zb0) * sup(x / (Lc * .92), 2.1)
        wfc = lambda x: lerp(.80, c2 - .004, sstep(0, Lc, x)) * sup(x / .22, 2.6)
    shc = Shell(Lc, box_ctrl(wfc, ztop, zbot, lambda x: 0.0, lambda x: Hb), NC, NS)
    cap = shc.build(c['id'] + ' ciapka', stations(Lc, [(.42, True), (.32, True)], step=.05), [M('nadstavba')], lambda h, x: 0)
    shade(cap.data, 40)
    Dc = Detail(shc)
    if alc:                                                                   # okienka alkovne: bočné a predné
        for s in (-1, 1): window(Dc, 'side', .55, Hb - .40, 1.05, Hb - .18, s=s, r=.05)
        window(Dc, 'front', -.42, Hb - .34, .42, Hb - .16, r=.05)
    else:                                                                     # panoramatické okno v čiapke
        window(Dc, 'top', .16, -.50, .52, .50, r=.07, frame='okno ram', glass='heki kupola')
    capd = Dc.finish(c['id'] + ' ciapka detaily')
    for o in (cap, capd): place(o, XF - dt - Lc / 2)
    parts = [body, box, det, cap, capd]
    for o in parts: o.data.transform(Matrix.Translation((Lt / 2 - XF, 0, 0)))
    print('[obytne] %s: kabína po %.3f m, nadstavba %.3f m, rázvor %.3f, predný previs %.3f' % (c['id'], P['kab'], Lb, wb, fo))
    return parts


def pchip(pts):
    """Hladká monotónna krivka cez body [(x, z)] (bez prekmitov medzi bodmi)."""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]; n = len(pts); h = [xs[i + 1] - xs[i] for i in range(n - 1)]; dl = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [dl[0]] + [0.0 if dl[i - 1] * dl[i] <= 0 else 3 * (h[i - 1] + h[i]) / ((2 * h[i] + h[i - 1]) / dl[i - 1] + (h[i] + 2 * h[i - 1]) / dl[i]) for i in range(1, n - 1)] + [dl[-1]]
    def f(x):
        if x <= xs[0]: return ys[0]
        if x >= xs[-1]: return ys[-1]
        i = max(k for k in range(n - 1) if xs[k] <= x); t = (x - xs[i]) / h[i]
        return (2 * t ** 3 - 3 * t ** 2 + 1) * ys[i] + (t ** 3 - 2 * t ** 2 + t) * h[i] * m[i] + (-2 * t ** 3 + 3 * t ** 2) * ys[i + 1] + (t ** 3 - t ** 2) * h[i] * m[i + 1]
    return f

def integrated(c, body, P):
    """Integrované obytné auto: zo skutočnej dodávky ostanú predné kolesá (zadné sú ich kópie v rázvore výrobcu), celé telo je nadstavba
    s vlastnou maskou: veľké čelné sklo, svetlá v nárazníku, mriežka, zrkadlá na ramenách ako na autobuse."""
    me = body.data; bm = bmesh.new(); bm.from_mesh(me)
    XF = max(v.co.x for v in bm.verts); L0 = XF - min(v.co.x for v in bm.verts); mats = [s.material for s in body.material_slots]
    W2 = [w for w in wheels(bm, mats, XF, L0) if w['front']]; keep = set(v for w in W2 for v in w['verts'])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in keep], context='VERTS')
    fo = sum(w['d'] for w in W2) / len(W2); R = sum(w['R'] for w in W2) / len(W2); tw = 2 * max(w['hw'] for w in W2)
    Lt, W, H = c['L'] / 1000, c['W'] / 1000, c['H'] / 1000; c2 = W / 2; wb = c['wb'] / 1000; dR = fo + wb; tan = c.get('tandem', 0) / 1000
    dy = c.get('rozchod', 1980) / 2000 - abs(W2[0]['y'])
    for w in W2:
        fs = list({f for v in w['verts'] for f in v.link_faces})
        for sh_ in [wb] + ([wb + tan] if tan else []):
            r = bmesh.ops.duplicate(bm, geom=list(set(w['verts'])) + list({e for f in fs for e in f.edges}) + fs)
            bmesh.ops.translate(bm, verts=[g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)], vec=(-sh_, w['s'] * dy, 0))
    bm.to_mesh(me); bm.free()
    zf = c.get('podlaha', .62); Hb = H - .06; Lb = Lt - .05; zb = .30                     # 2 cm vpredu maska a ŠPZ, 3 cm vzadu nárazník
    nose = pchip([(0, .96), (.10, 1.06), (.74, 2.28), (1.05, 2.62), (1.55, Hb - .01), (2.2, Hb)])
    wf = lambda x: c2 * sup(x / .24, 2.6) * sup((Lb - x) / .09, 3.4)
    top = lambda x: nose(x) if x < 2.2 else Hb * sup((Lb - x) / .14, 3.0) + zf * (1 - sup((Lb - x) / .14, 3.0))
    bot = lambda x: lerp(zb, zf, sstep(fo + R + .55, fo + R + 1.1, x))
    sh = Shell(Lb, box_ctrl(wf, top, bot, lambda x: 0.0, lambda x: Hb), NC, NS)
    box = sh.build(c['id'] + ' nadstavba', stations(Lb, [(.24, True), (.14, False), (.09, False)], keys=(.10, .74, 1.05, 1.55), step=.06), [M('nadstavba')], lambda h, x: 0)
    xr = dR
    cut_cylinders(box, [(Lb / 2 - xa, s * (c2 + .06 - (tw + .16) / 2), R, R + .07, tw + .16) for xa in [fo, dR] + ([dR + tan] if tan else []) for s in (-1, 1)], M('podbeh'))
    shade(box.data, 40)
    D = Detail(sh); nadstavba(D, c, Lb, c2, zf, Hb, xr, R, False); X = lambda x: Lb / 2 - x
    # čelné sklo cez celú šírku masky, stierače pod ním
    window(D, 'top', .13, -(c2 - .10), .80, c2 - .10, r=.12, frame='lesk cierny', glass='sklo', fw=.05)
    D.strip('top', [(.16, -.80), (.20, -.05)], .016, .012, 'lesk cierny'); D.strip('top', [(.16, .05), (.20, .80)], .016, .012, 'lesk cierny')
    # kabína: pevné bočné okno nad predným kolesom, dvere vodiča vľavo za kolesom, okno spolujazdca vpravo
    for s_ in (-1, 1): window(D, 'side', .84, 1.22, fo + R + .02, 1.98, s=s_, r=.07, frame='lesk cierny', fw=.035)
    xd0, xd1 = fo + R + .10, fo + R + .74
    D.strip('side', rect(xd0, .52, xd1, 2.05, .05), .009, .003, 'skara', s=1, closed=True)
    window(D, 'side', xd0 + .06, 1.24, xd1 - .06, 1.94, s=1, r=.05, frame='lesk cierny', fw=.03)
    D.patch('side', rect(xd1 - .16, 1.12, xd1 - .05, 1.16, .015), .014, 'lesk cierny', s=1, skirt=.012, step=.04)
    window(D, 'side', xd0 + .02, 1.24, xd1 - .10, 1.94, s=-1, r=.05, frame='lesk cierny', fw=.03)
    # maska: nárazník, mriežka, svetlá s dennými LED, ŠPZ, hmlovky
    D.patch('front', rect(-(c2 - .06), zb + .02, c2 - .06, zb + .16, .06), .02, 'plast', skirt=.02, step=.08)
    D.patch('front', rect(-.62, .50, .62, .76, .05), .012, 'mriezka', skirt=.01, step=.06)
    for k in range(1, 5): D.strip('front', [(-.58, .50 + k * .052), (.58, .50 + k * .052)], .012, .016, 'lesk cierny')
    D.patch('front', rect(.70, .64, c2 - .10, .84, .06), .012, 'sklo svetle', mirror=True, skirt=.01, step=.04)
    D.strip('front', [(.74, .66), (c2 - .14, .70)], .018, .02, 'led biela', mirror=True)
    D.patch('front', rect(.78, zb + .06, .96, zb + .12, .02), .022, 'sklo svetle', mirror=True, step=.03)
    plate(D, 'front', zb + .27)
    # zrkadlá na ramenách z hornej hrany masky
    for s_ in (-1, 1):
        D.box((X(.62), s_ * (c2 + .05), 2.30), (.05, .16, .05), 'lesk cierny', bevel=.012)
        D.box((X(.42), s_ * (c2 + .11), 2.12), (.05, .05, .34), 'lesk cierny', bevel=.012, rot=Matrix.Rotation(s_ * .30, 4, 'X'))
        D.box((X(.34), s_ * (c2 + .16), 1.80), (.07, .15, .36), 'lesk cierny', bevel=.025)
    # pod maskou: predná náprava a podbehy
    D.box((X(fo), 0, R), (.12, 2 * (c2 - .30), .10), 'ram')
    det = D.finish(c['id'] + ' nadstavba detaily')
    for o in (box, det): place(o, XF - Lb / 2)
    parts = [body, box, det]
    for o in parts: o.data.transform(Matrix.Translation((Lt / 2 - XF, 0, 0)))
    print('[obytne] %s: integrované, dĺžka tela %.3f m, rázvor %.3f, tandem %.2f, predný previs %.3f' % (c['id'], Lb, wb, tan, fo))
    return parts


def nadstavba(D, c, Lb, c2, zf, Hb, xr, R, alc):
    """Okná, dvere, servisné dvierka, grafika, markíza, strecha, zadné svetlá a podvozok nadstavby (x od čela nadstavby)."""
    X = lambda x: Lb / 2 - x
    zw0, zw1 = c.get('okz', (1.24, 1.80)); sp = Lb - .30
    for s, key, dflt in ((-1, 'okP', [(.03, .20), (.58, .76)]), (1, 'okL', [(.03, .30), (.40, .56), (.80, .96)])):
        for a, b in c.get(key, dflt): window(D, 'side', .10 + sp * a, zw0, .10 + sp * b, zw1, s=s, r=.06)
    # dvere vpravo
    dx0 = Lb * c.get('dvere', .27); dx1 = dx0 + .62; dz0 = zf + .10; dz1 = min(dz0 + 1.95, Hb - .22)
    D.strip('side', rect(dx0, dz0, dx1, dz1, .06), .009, .003, 'skara', s=-1, closed=True)
    window(D, 'side', dx0 + .13, zw0 + .02, dx1 - .13, zw1 - .06, s=-1, r=.05)
    D.patch('side', rect(dx0 + .05, dz0 + .98, dx0 + .085, dz0 + 1.12, .012), .02, 'lesk cierny', s=-1, skirt=.018, step=.05)
    D.box((X((dx0 + dx1) / 2), -(c2 + .02), zf - .13), (.56, .16, .035), 'lesk cierny', bevel=.008)    # schodík
    # servisné dvierka: plynová skrinka vľavo vpredu, kazeta WC vľavo, garáž vzadu na oboch stranách
    xp = c.get('plyn', .22); D.strip('side', rect(xp, zf + .10, xp + .50, zf + .78, .04), .008, .003, 'skara', s=1, closed=True)
    D.strip('side', rect(Lb * c.get('wc', .63), zf + .55, Lb * c.get('wc', .63) + .42, zf + .87, .03), .008, .003, 'skara', s=1, closed=True)
    if c.get('garaz'):
        for s in (-1, 1):
            D.strip('side', rect(Lb - 1.25, zf + .08, Lb - .18, zf + 1.02, .05), .009, .003, 'skara', s=s, closed=True)
            for xx in (Lb - 1.15, Lb - .32): D.patch('side', rect(xx, zf + .52, xx + .06, zf + .58, .01), .014, 'lesk cierny', s=s, skirt=.012, step=.04)
    # vetracie mriežky chladničky vľavo (dole a nad oknami), v medzere medzi oknami
    xg = .10 + sp * c.get('chl', .58) + .08
    for z0 in (zf + .18, zw1 + .10):
        D.patch('side', rect(xg, z0, xg + .46, z0 + .15, .02), .006, 'mriezka', s=1, skirt=.006, step=.06)
        for k in range(1, 6): D.strip('side', [(xg + .03, z0 + k * .025), (xg + .43, z0 + k * .025)], .008, .009, 'plast svetly', s=1)
    # spodný lem a grafika (pás stúpajúci dozadu), bočné odrazky
    D.patch('side', rect(.03, zf + .015, Lb - .05, zf + .16, .02), .004, 'sokel', mirror=True, step=.2)
    zg = zf + .26
    D.strip('side', [(x, zg + .40 * sstep(Lb * .25, Lb * .85, x)) for x in lin(.06, Lb - .1, 30)], .07, .004, 'grafika', mirror=True)
    D.strip('side', [(x, zg + .10 + .40 * sstep(Lb * .25, Lb * .85, x)) for x in lin(.5, Lb - .1, 30)], .018, .004, 'grafika 2', mirror=True)
    for x in lin(.4, Lb - .4, max(2, int(Lb / 1.8) + 1)): D.patch('side', rect(x, zf + .06, x + .07, zf + .11, .01), .008, 'led oranzova', mirror=True, step=.03)
    # markíza vpravo pod hranou strechy
    a0 = c.get('mk0', .15); a1 = min(Lb - .35, a0 + c.get('mkL', 4.0))
    D.box((X((a0 + a1) / 2), -(c2 + .05), Hb - .17), (a1 - a0, .10, .12), 'markiza', bevel=.03)
    for a in (a0, a1): D.box((X(a), -(c2 + .05), Hb - .17), (.03, .105, .125), 'plast', bevel=.01)
    # strecha: veľké strešné okno nad sedením, malé vzadu, solár, vetrák
    for x, (sx, sy) in ((Lb * .22, (.96, .66)), (Lb * .78, (.70, .50))):
        D.box((X(x), 0, Hb + .005), (sx, sy, .10), 'plast biely', bevel=.03); D.box((X(x), 0, Hb + .04), (sx - .14, sy - .14, .03), 'heki kupola', bevel=.01)
    for sy in (-.40, .40): D.box((X(Lb * .50), sy, Hb + .016), (1.36, .66, .03), 'solar', bevel=.006)
    D.box((X(Lb * .92), .5, Hb + .03), (.40, .40, .06), 'plast biely', bevel=.02)
    # zadná stena: svetlá, nárazník, tretie brzdové svetlo, obrysové svetlá
    D.patch('rear', rect(c2 - .26, zf + .30, c2 - .09, zf + .92, .04), .008, 'svetlo zadne', mirror=True, skirt=.008, step=.06)
    D.strip('rear', [(c2 - .175, zf + .86), (c2 - .175, zf + .62)], .05, .0115, 'led cervena', mirror=True)
    D.strip('rear', [(c2 - .175, zf + .54), (c2 - .175, zf + .46)], .05, .0115, 'led oranzova', mirror=True)
    D.strip('rear', [(c2 - .175, zf + .40), (c2 - .175, zf + .35)], .05, .0115, 'led biela', mirror=True)
    D.patch('rear', rect(-(c2 - .04), zf + .02, c2 - .04, zf + .24, .05), .03, 'plast', skirt=.03, step=.1)
    D.strip('rear', [(-.22, Hb - .14), (.22, Hb - .14)], .03, .008, 'led cervena')
    for s in (-1, 1): D.patch('rear', rect(s * (c2 - .14) - .04, Hb - .2, s * (c2 - .14) + .04, Hb - .12, .01), .008, 'odrazka', step=.04)
    if not alc and not c.get('garaz'): window(D, 'rear', -.55, zw0 + .05, .55, zw1 - .05, r=.06)
    # podvozok pod nadstavbou: rám, nádrže, výfuk (aby pod autom nebolo prázdno)
    for s in (-1, 1): D.box((X(Lb / 2 - .1), s * .50, zf - .10), (Lb - .25, .07, .17), 'ram')
    D.box((X(Lb * .35), -.62, zf - .17), (1.0, .42, .28), 'podbeh', bevel=.03)
    D.box((X(Lb * .35), .55, zf - .15), (.9, .5, .24), 'podbeh', bevel=.03)
    for xa in [xr] + ([xr + c['tandem'] / 1000] if c.get('tandem') else []): D.box((X(xa), 0, R), (.12, 2 * (c2 - .30), .10), 'ram')   # zadná náprava (tandem)


def export(c, parts):
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); ob = bpy.context.view_layer.objects.active
    me = ob.data; xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    me.transform(Matrix.Translation((-(max(xs) + min(xs)) / 2, 0, -min(zs)))); ob.name = c['id']
    print('MODEL %s  %.3f x %.3f x %.3f m (zadané %.3f x %.3f x %.3f), trojuholníky %d' % (c['id'], max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs),
          c['L'] / 1000, c['W'] / 1000, c['H'] / 1000, sum(len(p.vertices) - 2 for p in me.polygons)))
    kw = dict(filepath=os.path.join(OUT, c['id'] + '.glb'), export_format='GLB', use_selection=True, export_apply=True, export_animations=False, export_image_format='WEBP', export_extras=True)
    try: bpy.ops.export_scene.gltf(**kw, export_image_quality=82)
    except TypeError: bpy.ops.export_scene.gltf(**kw)
    raw = open(kw['filepath'], 'rb').read(); n = int.from_bytes(raw[12:16], 'little'); js = json.loads(raw[20:20 + n])
    if any(t.get('source') is None and not t.get('extensions', {}).get('EXT_texture_webp') for t in js.get('textures', [])):
        kw['export_image_format'] = 'AUTO'; bpy.ops.export_scene.gltf(**kw); print('[obytne] %s: textúry ako PNG/JPEG (WebP zlyhal)' % c['id'])


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:]
    SPEC = json.load(open(argv[0], encoding='utf-8')); OUT = os.path.abspath(argv[1]); os.makedirs(OUT, exist_ok=True)
    ONLY = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
    for c in SPEC:
        if ONLY and c['id'] not in ONLY: continue
        body = load(c['src']); P = BASE[c['zaklad']]
        parts = campervan(c, body, P) if c['cat'] in ('campervan', 'mpv', 'minibus') else (integrated(c, body, P) if c.get('layout') == 'integrated' else motorhome(c, body, P))
        export(c, parts)
    print('DONE')
