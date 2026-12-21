# Skutočné modely do katalógu izby parcely: stiahnutý GLB (CC BY / CC0, zoznam v real.json) -> <out>/<id>.glb v tvare, aký čaká prehliadka.
#   blender -b --factory-startup -P kempy/models/real.py -- <zadanie.json> <out dir> [--only id,id] [--info]
# zadanie.json: [{id, src (cesta ku GLB), L, W, H (mm, rozmery výrobcu z cars/campers/gear.json), front: "+x"|"-x"|"+y"|"-y" (kam po importe
#   do Blenderu mieri predok), drop (regex: diely navyše na zmazanie podľa mena dielu alebo jeho materiálu), dropmat (regex: plochy s týmto materiálom),
#   keep (regex, čo nemazať), paint (regex materiálu laku), cover ([{at: front|rear, y, z, w, h, fill, cap, rad (najviac px okolo bodu, predvolene 12)}]),
#   faces (najviac trojuholníkov, predvolene 90 000), fitH (výšku dorovnať zvlášť, ak sa líši najviac o 8 %), fitW (šírku dorovnať zvlášť: model s bruchom širším než skutočné vozidlo),
#   wband ([z0, z1, x]: šírku dorovnať na W podľa tela v páse výšky z0–z1 (zlomok výšky) a |x| < x · L/2, bez zrkadiel; stred tela do osi),
#   pad (px: farby dielov textúry rozšíriť do prázdneho pozadia, inak sken na švoch svieti svetlými čiarami), up ("z" | "y" ak je model naležato)}]
# Výsledok: metre, predok +X, stred pôdorysu v počiatku, spodok na zemi (z = 0); bez lôg, znakov, ŠPZ, nápisov a podložiek;
#   textúry najviac 1024 px (WebP), sklo ako polopriehľadný materiál (nie „transmission“, to je v prehliadke drahé), lak premenovaný na „lak …“.
# --info len vypíše objekty, materiály, trojuholníky a rozmery (podklad na doplnenie drop/front).
import bpy, bmesh, json, math, os, re, sys
from mathutils import Vector, Matrix

# značky a nápisy: ako samostatné malé diely (do 0,8 m) alebo materiály; podložky a scéna: ploché a veľké
BRAND = r'skoda|škoda|volkswagen|\bvw\b|bmw|tesla|dacia|renault|kia\b|hyundai|toyota|ford|mercedes|benz|jeep|\bram\b|dodge|volvo|mazda|fiat|suzuki|opel|peugeot|citroen|cupra|audi|nissan|honda|porsche|' \
        r'hymer|knaus|hobby|eriba|carado|sunlight|p[oö]ssl|adria|dethleffs|weinsberg|fiamma|dometic|thule|coleman|quechua|decathlon|husky|weber|intex|ikamper|tepui'
SIGN = r'logo|badge|emblem|emblema|insignia|lettering|letters|decal|sticker|kennzeichen|nummernschild|numberplate|number_plate|licen[cs]e|plate|plaque|\bspz\b|brand|wordmark|nameplate'
SCENE = r'ground|floor|shadow|backdrop|studio|plane\b|plane[._]|turntable|podium|pedestal|environment|sky|dome'
GLASS = r'glass|window|windshield|windscreen|scheibe|sklo|okno|okn|vidrio|vetro|verre'

argv = sys.argv[sys.argv.index('--') + 1:]
SPEC = json.load(open(argv[0], encoding='utf-8')); OUT = os.path.abspath(argv[1]); os.makedirs(OUT, exist_ok=True)
ONLY = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
INFO = '--info' in argv

def tris(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)
def wbox(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))), Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
def vbox(objs):                                       # presný obrys z vrcholov (bound_box je pri otočených dieloch väčší)
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for o in objs:
        M = o.matrix_world
        for v in o.data.vertices:
            p = M @ v.co; lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
    return lo, hi

def cover(body, covers):
    """Logá, nápisy a ŠPZ namaľované v textúre: obdĺžnik na čele alebo zadku (y, z stred, w × h v metroch) sa premietne lúčmi na povrch
    a v textúre sa zaleje farbou okolia (medián prstenca okolo obdĺžnika). Zakrytý je aj diel za odstráneným znakom."""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    from mathutils.geometry import barycentric_transform
    bm = bmesh.new(); bm.from_mesh(body.data); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.faces.ensure_lookup_table()
    uvl = bm.loops.layers.uv.active; tree = BVHTree.FromBMesh(bm); lo, hi = vbox([body]); imgs = {}; done = []; caps = []
    def tex_of(f):
        mat = body.material_slots[f.material_index].material if f.material_index < len(body.material_slots) else None
        bs = mat and mat.use_nodes and next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not bs or not bs.inputs['Base Color'].is_linked: return None
        t = next((l.from_node for l in bs.inputs['Base Color'].links if l.from_node.type == 'TEX_IMAGE' and l.from_node.image), None)
        return t.image if t else None
    depth = []; last = []
    def hit(q, y, z):
        d = Vector((-1, 0, 0)) if q['at'] == 'front' else Vector((1, 0, 0)); o = Vector((hi.x + 1 if q['at'] == 'front' else lo.x - 1, y, z))
        loc, nor, i, dist = tree.ray_cast(o, d, 5.0)
        if i is None: return None
        f = bm.faces[i]; img = tex_of(f); depth.append(loc.x if q['at'] == 'front' else -loc.x)
        uv0 = None
        if uvl is not None:
            A, B, C = [l.vert.co for l in f.loops]; uv0 = barycentric_transform(loc, A, B, C, *[Vector((l[uvl].uv.x, l[uvl].uv.y, 0)) for l in f.loops])
        last.append((f.material_index, uv0))
        if img is None or uvl is None: return None
        A, B, C = [l.vert.co for l in f.loops]; ua, ub, uc = [Vector((l[uvl].uv.x, l[uvl].uv.y, 0)) for l in f.loops]
        uv = barycentric_transform(loc, A, B, C, ua, ub, uc)
        if img.name not in imgs:
            w, h = img.size; a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); imgs[img.name] = (img, a.reshape(h, w, 4), np.zeros((h, w), bool), [])
        _, px, _, _ = imgs[img.name]; h, w = px.shape[:2]
        return img.name, int((uv.x % 1.0) * w) % w, int((uv.y % 1.0) * h) % h
    for q in covers:
        st = 0.004; ny, nz = max(2, int(q['w'] / st)), max(2, int(q['h'] / st)); grid = {}; depth.clear()
        for i in range(ny + 1):
            for j in range(nz + 1):
                grid[i, j] = hit(q, q['y'] - q['w'] / 2 + q['w'] * i / ny, q['z'] - q['h'] / 2 + q['h'] * j / nz)
        inner = list(depth); depth.clear(); last.clear(); side = []
        m = q.get('m', max(0.02, 0.3 * min(q['w'], q['h']))); ring = {}
        for k in range(48):                                   # prstenec okolo obdĺžnika: farba, ktorou sa logo zaleje
            t = k / 48
            for (y, z) in ((q['y'] - q['w'] / 2 - m + (q['w'] + 2 * m) * t, q['z'] - q['h'] / 2 - m), (q['y'] - q['w'] / 2 - m + (q['w'] + 2 * m) * t, q['z'] + q['h'] / 2 + m),
                           (q['y'] - q['w'] / 2 - m, q['z'] - q['h'] / 2 - m + (q['h'] + 2 * m) * t), (q['y'] + q['w'] / 2 + m, q['z'] - q['h'] / 2 - m + (q['h'] + 2 * m) * t)):
                n0_ = len(last); r = hit(q, y, z)
                if len(last) > n0_ and abs(z - q['z']) <= q['h'] / 2: side.append(last[-1])   # vedľa znaku v tej istej výške (maska, veko): materiál štítka
                if r: ring.setdefault(r[0], []).append(imgs[r[0]][1][r[2], r[1], :3].copy())
        n = 0; masks = {}
        for (i, j), r in grid.items():
            if not r or (r[0] not in ring and not q.get('fill')): continue   # bez okolia na tom istom obrázku nie je čím zaliať
            name, x, y = r; px = imgs[name][1]; mask = masks.setdefault(name, np.zeros(px.shape[:2], bool))
            nb = [grid.get((i + 1, j)), grid.get((i, j + 1))]
            rad = max([1] + [min(q.get('rad', 12), int(max(abs(b[1] - x), abs(b[2] - y)) * 0.75) + 1) for b in nb if b and b[0] == name])   # rad: pri skene (atlas drobných dielov) menej, inak zasiahne susedné diely
            mask[max(0, y - rad):y + rad + 1, max(0, x - rad):x + rad + 1] = True; n += 1
        for name, mask in masks.items():                      # fill: vlastná farba (napr. prázdna biela ŠPZ), inak farba okolia
            imgs[name][1][mask, :3] = q['fill'] if q.get('fill') else np.median(np.array(ring[name]), axis=0); imgs[name][2][:] |= mask
        # znak z geometrie (vystupuje pred masku či veko): prekryť ho hladkým oválnym štítkom bez znaku, ako kryt radaru
        out_ = inner and depth and max(inner) > sorted(depth)[len(depth) // 2] + 0.004
        if q.get('cap', True) is not False and inner and (q.get('cap') == 'force' or n < 0.5 * len(grid)):   # štítok aj nad plochým znakom bez textúry (je v laku okolia, skoro ho nevidno)
            sgn = 1 if q['at'] == 'front' else -1; s0 = max(inner) + (0.002 if out_ else 0.004); k = 40; rw, rh = q['w'] / 2, q['h'] / 2
            ring_v = [(math.cos(2 * math.pi * t / k) * rw, math.sin(2 * math.pi * t / k) * rh) for t in range(k)]
            pool = side or last; mis = [t[0] for t in pool]; mi_ = max(set(mis), key=mis.count) if mis else None; uv_ = next((t[1] for t in pool if t[0] == mi_), None)
            caps.append(([(sgn * (s0 - 0.008 + 0.008 * e), q['y'] + yy, q['z'] + zz) for e in (0, 1) for yy, zz in ring_v], mi_, uv_))
            done.append('%s %.2f m: štítok %.0f × %.0f mm' % (q['at'], q['z'], q['w'] * 1000, q['h'] * 1000))
        else: done.append('%s %.2f m: %d bodov' % (q['at'], q['z'], n))
    for name, (img, px, mask, _) in imgs.items():
        if mask.any(): img.pixels.foreach_set(px.ravel()); img.update()
    bm.free()
    if caps:                                                  # štítok v rovnakom materiáli ako okolie (lak, maska): hladký výstupok bez znaku
        bm = bmesh.new(); bm.from_mesh(body.data); uvl2 = bm.loops.layers.uv.active; new = []
        for vs, mi_, uv_ in caps:
            k = len(vs) // 2; V = [bm.verts.new(v) for v in vs]
            back, front = V[:k], V[k:]
            fs = [bm.faces.new(front), bm.faces.new(list(reversed(back)))] + [bm.faces.new((back[t], back[(t + 1) % k], front[(t + 1) % k], front[t])) for t in range(k)]
            for f in fs:
                f.material_index = mi_ or 0; f.smooth = False; new.append(f)
                if uvl2 is not None and uv_ is not None:
                    for l in f.loops: l[uvl2].uv = (uv_.x, uv_.y)
        bmesh.ops.recalc_face_normals(bm, faces=new)
        bm.to_mesh(body.data); bm.free()
    return 'v textúre zamaľované: ' + ', '.join(done)

def pad(body, n):
    """Textúra skenu je atlas malých dielov na svetlom pozadí; filtrovanie v prehliadke (a mipmapy) ho na švoch primieša ako svetlé čiary.
    Diely sa vykreslia z UV trojuholníkov a ich farba sa n-krát rozšíri o pixel do pozadia."""
    import numpy as np
    me = body.data; uvl = me.uv_layers.active
    if uvl is None: return 'pad: bez UV'
    me.calc_loop_triangles(); nt = len(me.loop_triangles)
    tl = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('loops', tl); tl = tl.reshape(-1, 3)
    tm = np.empty(nt, np.int32); me.loop_triangles.foreach_get('material_index', tm)
    uv = np.empty(len(me.loops) * 2, np.float32); uvl.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    imgs = {}                                                           # obrázok -> všetky sloty, ktoré ho používajú (zdieľaný atlas: inak by pad prepísal diely ďalších slotov ako pozadie)
    for mi, sl in enumerate(body.material_slots):
        mat = sl.material
        if not mat or not mat.use_nodes: continue
        for nd in mat.node_tree.nodes:
            if nd.type == 'TEX_IMAGE' and nd.image and nd.image.size[0]: imgs.setdefault(nd.image.name, (nd.image, []))[1].append(mi)
    done = []
    for img, mis in imgs.values():
        w, h = img.size
        T = uv[tl[np.isin(tm, mis)]]; T = (T - np.floor(T.min(axis=1, keepdims=True))) * np.array([w, h], np.float32)   # (k, 3, 2) v pixeloch; posun celého trojuholníka, nie vrcholov (u = 1,0 by inak skočilo na 0)
        if not len(T): continue
        cover_ = np.zeros((h, w), bool)
        e = np.max(np.linalg.norm(T - np.roll(T, 1, axis=1), axis=2), axis=1)
        S = np.clip(np.ceil(e).astype(int) + 1, 1, 96)
        for s_ in np.unique(S):                                    # vzorky v trojuholníku hustejšie než pixel
            G = T[S == s_]; a, b = np.meshgrid(np.arange(s_ + 1), np.arange(s_ + 1)); k = (a + b) <= s_
            a = a[k] / s_; b = b[k] / s_
            P = G[:, None, 0] * (1 - a - b)[None, :, None] + G[:, None, 1] * a[None, :, None] + G[:, None, 2] * b[None, :, None]
            x = P[..., 0].astype(int) % w; y = P[..., 1].astype(int) % h; cover_[y, x] = True   # cez okraj atlasu ďalej z druhej strany (REPEAT)
        px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
        have = cover_.copy(); col = px.copy()
        for _ in range(n):                                         # o pixel ďalej: priemer už vyplnených susedov
            acc = np.zeros_like(col); cnt = np.zeros((h, w), np.float32)
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                hv = np.roll(np.roll(have, dy, 0), dx, 1); acc += np.roll(np.roll(col, dy, 0), dx, 1) * hv[..., None]; cnt += hv
            new = (~have) & (cnt > 0)
            if not new.any(): break
            col[new] = acc[new] / cnt[new][:, None]; have |= new
        img.pixels.foreach_set(col.ravel()); img.update()
        done.append('%s %d %% plochy' % (img.name, round(100 * cover_.mean())))
    return 'pad: ' + ', '.join(done)

def one(c):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=c['src'])
    for o in list(bpy.data.objects):                      # svetlá, kamery, kostry: preč (kostru najprv zapečieme do siete)
        o.animation_data_clear()
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.convert(target='MESH')                 # použije modifikátory (aj kostru) v aktuálnej póze
    for o in list(bpy.data.objects):
        if o.type != 'MESH':
            for ch in o.children: m = ch.matrix_world.copy(); ch.parent = None; ch.matrix_world = m
            bpy.data.objects.remove(o)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    for o in meshes:                                       # bez rodičov a bez zdieľaných sietí (kolesá bývajú inštancie)
        m = o.matrix_world.copy(); o.parent = None; o.matrix_world = m
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes: o.select_set(True)
    bpy.ops.object.make_single_user(object=True, obdata=True)
    if c.get('up') == 'y':                                # model uložený naležato
        for o in meshes: o.matrix_world = Matrix.Rotation(math.pi / 2, 4, 'X') @ o.matrix_world
    lo, hi = vbox(meshes); size = hi - lo
    if INFO:
        print('INFO %s  %d objektov, %d trojuholníkov, rozmer %.2f x %.2f x %.2f (x y z)' % (c['id'], len(meshes), sum(map(tris, meshes)), *size))
        for o in sorted(meshes, key=lambda o: -tris(o))[:60]:
            a, b = wbox([o]); d = b - a
            print('   %-40s %7d  %.2f x %.2f x %.2f  mat: %s' % (o.name[:40], tris(o), d.x, d.y, d.z, ', '.join(s.material.name for s in o.material_slots if s.material)[:110]))
        print('   obrázky:', ', '.join('%s %dx%d' % (i.name[:30], i.size[0], i.size[1]) for i in bpy.data.images)[:900])
        return
    # 1. otočiť: predok na +X
    fr = c.get('front', 'auto')
    if fr == 'auto': fr = '+x' if size.x >= size.y else '+y'        # dlhšia vodorovná os = dĺžka; či predok nie je opačne, ukáže náhľad (flip)
    rot = {'+x': 0, '-x': math.pi, '+y': -math.pi / 2, '-y': math.pi / 2}[fr] + (math.pi if c.get('flip') else 0)
    R = Matrix.Rotation(rot, 4, 'Z')
    for o in meshes: o.matrix_world = R @ o.matrix_world
    lo, hi = vbox(meshes); size = hi - lo
    L = c['L'] / 1000; s = L / size.x
    S = Matrix.Diagonal((s, s, s, 1))
    for o in meshes: o.matrix_world = S @ o.matrix_world
    # 2. zmazať značky, nápisy, ŠPZ a podložky (diely aj materiály)
    sign = re.compile(SIGN, re.I); brand = re.compile(BRAND, re.I)
    keep = re.compile(c['keep'], re.I) if c.get('keep') else None
    scene = re.compile(SCENE, re.I); gone = []
    lo, hi = vbox(meshes); size = hi - lo
    if not c.get('brand', True) or sum(bool(brand.search(o.name)) for o in meshes) > 0.2 * len(meshes): brand = re.compile(r'(?!)')   # značka v mene skoro každého dielu nič nehovorí
    for o in list(meshes):
        a, b = wbox([o]); d = b - a; mats = ' '.join(s.material.name for s in o.material_slots if s.material)
        flat_big = d.z < 0.03 and d.x > size.x * 0.9 and d.y > size.y * 0.9 and a.z <= lo.z + 0.05
        named = (sign.search(o.name) and max(d) < 0.8) or (brand.search(o.name) and max(d) < 0.3 and min(d) < 0.03) or (c.get('drop') and re.search(c['drop'], o.name + ' ' + mats, re.I))
        if (keep and keep.search(o.name)): named = False
        if flat_big or (scene.search(o.name) and d.z < 0.05 and max(d.x, d.y) > 1.0) or named:
            gone.append(o.name); meshes.remove(o); bpy.data.objects.remove(o)
    for o in meshes:                                       # materiály značiek vnútri väčších dielov: zmazať ich plochy
        bad = [i for i, sl in enumerate(o.material_slots) if sl.material and (sign.search(sl.material.name) or (c.get('dropmat') and re.search(c['dropmat'], sl.material.name, re.I)))
               and not (keep and keep.search(sl.material.name))]
        if not bad: continue
        bm = bmesh.new(); bm.from_mesh(o.data)
        kill = [f for f in bm.faces if f.material_index in bad]
        if kill: gone.append('%s: %d plôch (%s)' % (o.name, len(kill), ', '.join(o.material_slots[i].material.name for i in bad)))
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free()
    # 3. spojiť do jedného objektu, stred pôdorysu do počiatku, spodok na zem
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join(); body = bpy.context.view_layer.objects.active; body.name = c['id']
    lo, hi = vbox([body]); size = hi - lo
    sz = 1.0
    if c.get('fitH') and c.get('H') and abs(c['H'] / 1000 / size.z - 1) < 0.08: sz = c['H'] / 1000 / size.z
    off = Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
    sy = c['W'] / 1000 / size.y if c.get('fitW') and c.get('W') else 1.0
    if c.get('wband') and c.get('W'):                    # sken: obrys rozširujú zrkadlá, telo je užšie a mimo osi (markíza by odstávala od boku)
        z0, z1, xf = c['wband']; cx = (lo.x + hi.x) / 2
        ys = sorted(v.co.y for v in body.data.vertices if lo.z + z0 * size.z <= v.co.z <= lo.z + z1 * size.z and abs(v.co.x - cx) < xf * size.x / 2)
        a_, b_ = ys[int(len(ys) * 0.02)], ys[int(len(ys) * 0.98)]
        off.y = -(a_ + b_) / 2; sy = c['W'] / 1000 / (b_ - a_)
        gone.append('telo %.3f m široké, stred %+.3f m: šírka × %.3f' % (b_ - a_, (a_ + b_) / 2, sy))
    for v in body.data.vertices: v.co = Vector(((v.co.x + off.x), (v.co.y + off.y) * sy, (v.co.z + off.z) * sz))
    body.data.update()
    # 4. zjednodušiť na rozumný počet trojuholníkov (zachová UV a hrany materiálov)
    n0 = tris(body); target = c.get('faces', 90000)
    if n0 > target:
        m = body.modifiers.new('dec', 'DECIMATE'); m.ratio = target / n0; m.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier='dec')
    # 4b. znaky a nápisy priamo na karosérii (bývajú súčasťou chrómového dielu): samostatné malé ploché kúsky na čele a na zadku vozidla
    covers = [dict(q) for q in c.get('cover', [])]
    if c.get('sweep', True) and c.get('kind', 'car') == 'car':
        lo, hi = vbox([body]); L_, W_, H_ = hi - lo
        bm = bmesh.new(); bm.from_mesh(body.data); bm.faces.ensure_lookup_table(); seen = set(); best = {}
        for f in bm.faces:
            if f.index in seen: continue
            st = [f]; comp = []; seen.add(f.index)
            while st:
                g = st.pop(); comp.append(g)
                for e in g.edges:
                    for h in e.link_faces:
                        if h.index not in seen: seen.add(h.index); st.append(h)
            if len(comp) > 3000: continue
            vs = {v for g in comp for v in g.verts}
            xs = [v.co.x for v in vs]; ys = [v.co.y for v in vs]; zs = [v.co.z for v in vs]
            dx, dy, dz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs); cx, cy, cz = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, (max(zs) + min(zs)) / 2
            if abs(cx) > 0.40 * L_ and 0.2 * H_ < cz < 0.85 * H_ and abs(cy) < 0.06 and 0.05 < max(dy, dz) < 0.34 and dx < (0.10 if cx > 0 else 0.06) and abs(dy - dz) < 0.7 * max(dy, dz):
                k = 'predok' if cx > 0 else 'zadok'                  # na každom konci najviac jeden znak: najväčší kúsok v strede masky / veka
                if k not in best or dy * dz > best[k][0]: best[k] = (dy * dz, comp, (cy, cz, dy, dz))
        kill = [g for _, comp, _ in best.values() for g in comp]
        for k, (_, _, (cy, cz, dy, dz)) in best.items():
            if any(q['at'] == ('front' if k == 'predok' else 'rear') for q in c.get('cover', [])): continue   # ručne zadané miesta majú prednosť
            covers.append({'at': 'front' if k == 'predok' else 'rear', 'y': cy, 'z': cz, 'w': dy * 1.25 + 0.02, 'h': dz * 1.25 + 0.02})
        if kill: bmesh.ops.delete(bm, geom=list(set(kill)), context='FACES'); bm.to_mesh(body.data); gone.append('znak na karosérii: ' + ', '.join(best))
        bm.free()
    # 5. materiály: sklo polopriehľadné, lak pomenovaný, textúry najviac 1024 px
    paint = re.compile(c['paint'], re.I) if c.get('paint') else None; glass = re.compile(GLASS, re.I)
    for sl in body.material_slots:
        mat = sl.material
        if not mat or not mat.use_nodes: continue
        bs = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not bs: continue
        tr = bs.inputs.get('Transmission Weight') or bs.inputs.get('Transmission')
        if (tr and not tr.is_linked and tr.default_value > 0.3) or glass.search(mat.name):
            if tr and not tr.is_linked: tr.default_value = 0.0
            a = bs.inputs['Alpha']
            if not a.is_linked: a.default_value = min(a.default_value, 0.38)
            bs.inputs['Base Color'].default_value = (0.03, 0.035, 0.04, 1) if not bs.inputs['Base Color'].is_linked else bs.inputs['Base Color'].default_value
            bs.inputs['Roughness'].default_value = 0.05 if not bs.inputs['Roughness'].is_linked else 0.05
            if hasattr(mat, 'surface_render_method'): mat.surface_render_method = 'BLENDED'
            if hasattr(mat, 'blend_method'): mat.blend_method = 'BLEND'
            mat.name = 'sklo ' + mat.name
        elif paint and paint.search(mat.name):
            mat.name = 'lak ' + mat.name
    for mat in bpy.data.materials:                         # obrázky bez dát (chýbajúci súbor v pôvodnom modeli) by sa vyexportovali ako textúra bez zdroja
        if not mat.use_nodes: continue
        for n in list(mat.node_tree.nodes):
            if n.type == 'TEX_IMAGE' and (n.image is None or n.image.size[0] == 0 or not n.image.has_data): mat.node_tree.nodes.remove(n)
    # priemerná farba textúrovaných materiálov (glTF extras „avg“): ľahký model pre pohľad na celý kemp (build-catalog-lod.js) nemá textúry
    for sl in body.material_slots:
        mat = sl.material; bs = mat and mat.use_nodes and next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not bs or not bs.inputs['Base Color'].is_linked: continue
        tex = next((l.from_node for l in bs.inputs['Base Color'].links if l.from_node.type == 'TEX_IMAGE' and l.from_node.image), None)
        if tex is None: continue
        import numpy as np
        px = np.empty(len(tex.image.pixels), np.float32); tex.image.pixels.foreach_get(px); px = px.reshape(-1, 4)[::7, :3]
        if tex.image.colorspace_settings.name == 'sRGB': px = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)
        mat['avg'] = [round(float(v), 4) for v in px.mean(axis=0)]
    for img in bpy.data.images:
        if img.size[0] > 1024 or img.size[1] > 1024:
            k = 1024 / max(img.size); img.scale(max(1, round(img.size[0] * k)), max(1, round(img.size[1] * k)))
    if c.get('pad'):
        gone.append(pad(body, int(c['pad'])))
        for sl in body.material_slots:                     # ľahký model (build-catalog-lod.js) vezme farbu z textúry do vrcholov, nie jeden priemer
            if sl.material: sl.material['vtex'] = 1
    if covers: gone.append(cover(body, covers))
    lo, hi = vbox([body]); size = hi - lo
    print('MODEL %s  %.3f x %.3f x %.3f m (zadané %.3f x %.3f x %.3f), trojuholníky %d -> %d, zmazané: %s' % (
        c['id'], size.x, size.y, size.z, c['L'] / 1000, c.get('W', 0) / 1000, c.get('H', 0) / 1000, n0, tris(body), '; '.join(gone)[:1500] or '-'))
    bpy.ops.object.select_all(action='DESELECT'); body.select_set(True)
    kw = dict(filepath=os.path.join(OUT, c['id'] + '.glb'), export_format='GLB', use_selection=True, export_apply=True, export_animations=False, export_image_format='WEBP', export_extras=True)
    try: bpy.ops.export_scene.gltf(**kw, export_image_quality=82)
    except TypeError: bpy.ops.export_scene.gltf(**kw)
    # niektoré textúry (spájané kanály) Blender ako WebP nezapíše a v GLB ostane textúra bez obrázka: znova ako PNG/JPEG, WebP z nich spraví build-catalog.js
    raw = open(kw['filepath'], 'rb').read(); n = int.from_bytes(raw[12:16], 'little'); js = json.loads(raw[20:20 + n])
    if any(t.get('source') is None and not t.get('extensions', {}).get('EXT_texture_webp') for t in js.get('textures', [])):
        kw['export_image_format'] = 'AUTO'; bpy.ops.export_scene.gltf(**kw); print('[real] %s: textúry ako PNG/JPEG (WebP zlyhal)' % c['id'])

for c in SPEC:
    if ONLY and c['id'] not in ONLY: continue
    one(c)
print('DONE')
