# Mapy tieňov na zemi pre nastavenie času v prehliadke (spúšťa scena.py cez --tiene <priečinok>, po postavení scény):
#   python kempy/foto/render.py kempy/foto/out/tiene.log kempy/pullmann --cam <stred kempu v px> --h 180 --grass 0 --bl 1.0 --tex 1024 --tiene kempy/foto/out/tiene [--hodiny 8,13,19]
# Pamäť: do výpočtu idú len stromy, ktorých tieň do mapy naozaj dopadne, a materiály bez priehľadnosti bez obrázkov (špička 3,3 GB → pozri záznam).
# Zábery majú v sebe jeden tieň (slnko z HDRI, --sun). Prehliadka ho podľa mapy „zaklad“ zo zeme odstráni a položí tieň zvolenej hodiny.
# Mapa = pôdorys kempu kolmo zhora: biela rovina 16 cm nad trávnikom (nad cestami a obrubníkmi, inak by vyšli čierne), ktorú jedinú vidí kamera; všetko ostatné (stromy, túje, ploty, budovy)
# na ňu len tieni. Svetlo je len slnko, bez oblohy a odrazov: 1 = slnko, 0 = tieň, medzi tým polotieň. Stromy sú tie isté ako na záberoch
# (rovnaké semeno náhody), preto tieň na zábere a v mape sedí. Jeden obrázok na hodinu pre celý kemp, nie pre každý záber.
# „obloha“ = koľko z oblohy vidí miesto na zemi (tieň pod korunou je tmavší než tieň plota); bez nej by po odstránení tieňa ostali škvrny.
# Výstup: <priečinok>/zaklad.png, obloha.png, <priečinok>/h0800.png …, tiene.json (stred, strana v metroch, hodiny). Hotové sa preskočia.
# hodiny, slnko, výrez mapy a výber stromov: slnko.py (spustil ho detaily.py)
print('[foto] TIEN hodiny', HOD)
STROMY = {}                                                   # objekt -> (polohy, výšky, polomery, mierky); číta sa zo siete, lebo krasa/okolie.py časť stromov z PLANT vyradí
for (kd_, far_), A_ in PLANT.items():
    o_ = bpy.data.objects.get('stromy ' + kd_ + (' d' if far_ else ''))
    if not A_ or o_ is None or not len(o_.data.vertices): continue
    n_ = len(o_.data.vertices); c_, m_ = np.zeros(n_ * 3, np.float32), np.zeros(n_ * 3, np.float32); o_.data.vertices.foreach_get('co', c_); o_.data.attributes['mierka'].data.foreach_get('vector', m_); c_, m_ = c_.reshape(-1, 3).astype(float), m_.reshape(-1, 3).astype(float); STROMY[o_.name] = (c_[:, :2], m_[:, 2] * KINDS[kd_][0], m_[:, 0] * KINDS[kd_][1], m_)
STROMY.update({k_: tuple(np.asarray(q_, float) for q_ in v_) for k_, v_ in globals().get('KRIKY_STLPY', {}).items() if k_ in bpy.data.objects})      # vysoké tuje
def priehladny(nt): return any(n.type in ('BSDF_TRANSPARENT', 'BSDF_GLASS', 'BSDF_REFRACTION', 'HOLDOUT') or (n.type == 'BSDF_PRINCIPLED' and (n.inputs['Alpha'].is_linked or n.inputs['Alpha'].default_value < 1 or n.inputs['Transmission Weight'].is_linked or n.inputs['Transmission Weight'].default_value > 0)) or (n.type == 'GROUP' and n.node_tree and priehladny(n.node_tree)) for n in nt.nodes)
for m_ in bpy.data.materials:
    if m_.node_tree and not priehladny(m_.node_tree): t_ = m_.node_tree; t_.nodes.clear(); t_.links.new(t_.nodes.new('ShaderNodeBsdfDiffuse').outputs[0], t_.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
for n_ in [n_ for n_ in world.node_tree.nodes if n_.type in ('TEX_ENVIRONMENT', 'TEX_IMAGE')]: world.node_tree.nodes.remove(n_)   # mapy svetla sú len slnko, „obloha“ je čisto biela
for im_ in [i_ for i_ in bpy.data.images if not i_.users]: bpy.data.images.remove(im_)      # obrázky vymazaných materiálov (1,3 GB)
for g_ in bpy.data.node_groups:                              # kríky: tretina trsov lístia, zato väčších; obrys tieňa ostane, výpočet je štyrikrát rýchlejší
    if g_.name.startswith('listie krikov'):
        for n_ in g_.nodes:
            for s_ in n_.inputs:
                if s_.enabled and n_.type == 'DISTRIBUTE_POINTS_ON_FACES' and s_.name == 'Density': s_.default_value /= 3
                if s_.enabled and n_.type == 'RANDOM_VALUE' and n_.data_type == 'FLOAT' and s_.name in ('Min', 'Max'): s_.default_value *= 1.73
# strop výšky (opravy-<kemp>.py, D['tien_strop']): do danej hodiny sa strom, ktorého tieň by dopadol na vymenované miesta, zníži práve tak, aby sa jeho tieň zastavil pred nimi
STROP = D0.get('tien_strop')
def obvod(pid):                                              # body po obvode miesta po pol metre, v osiach scény
    p = PARC[pid]; a = -math.radians(p['ang']); w, h_ = p['w'] / 20, p['h'] / 20; r_ = [(-w, -h_), (w, -h_), (w, h_), (-w, h_)]; c = P(p['c']); out = []
    for (x0, y0), (x1, y1) in zip(r_, r_[1:] + r_[:1]):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2)); out += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
    return [(c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a)) for x, y in out]
OBV = np.array([q for pid in (STROP or {}).get('miesta', []) for q in obvod(pid)], float).reshape(-1, 2)
STLPY = []
for ob in ([o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('tuje')] if STROP else []):
    co = np.zeros(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); M = []
    for c in D['columns']:
        if c[2] >= 4: x, y = P(c[:2]); m_ = np.hypot(co[:, 0] - x, co[:, 1] - y) < 1.3; m_.any() and M.append((m_, (x, y), c[2] * 1.05))
    if M: STLPY.append((ob, co, M)); print('[foto] TIEN vysoké stĺpy v', ob.name, [(round(q[1][0], 1), round(q[1][1], 1), round(q[2], 1), int(q[0].sum())) for q in M])
def strop(h, el, az):                                        # nastaví výšky stromov pre túto hodinu; mimo stropu ostáva pôvodná
    if not STROP: return
    a = math.radians(az); sx, sy = -math.sin(a), -math.cos(a); tg = math.tan(math.radians(el)); zmien = 0
    for nm, (B, H, R, M0) in STROMY.items():
        M1 = M0.copy()
        if h < STROP['do'] and len(B):
            dx, dy = OBV[None, :, 0] - B[:, 0, None], OBV[None, :, 1] - B[:, 1, None]; al, ac = dx * sx + dy * sy, np.abs(dx * sy - dy * sx)
            al = np.where((ac < R[:, None] + .3) & (al > 0), al, 1e9).min(1) - .5                                                      # koľko metrov má tieň po najbližší okraj
            hm = np.minimum((al - .65 * R - 1) * tg / 1.08, (al - 1.3 * R - 1) * tg / .5); k = np.clip(hm / H, .08, 1); M1[:, 2] = M0[:, 2] * k; zmien += int((k < .999).sum())
        me = bpy.data.objects[nm].data; me.attributes['mierka'].data.foreach_set('vector', M1.astype(np.float32).ravel()); me.update(); bpy.data.objects[nm].update_tag()
    for ob, co, M in STLPY:                                     # vysoké stĺpovité tuje a cyprusy sú časť siete, nie body: znížia sa priamo ich vrcholy
        z = co.copy()
        for m_, B, H in M:
            k = 1.0
            if h < STROP['do']:
                dx, dy = OBV[:, 0] - B[0], OBV[:, 1] - B[1]; al, ac = dx * sx + dy * sy, np.abs(dx * sy - dy * sx); q = al[(ac < 1.4) & (al > 0)]
                if len(q): k = float(np.clip((q.min() - 1.5) * tg / H, .08, 1))
            z[m_, 2] = co[m_, 2] * k; zmien += k < .999
        ob.data.vertices.foreach_set('co', z.ravel()); ob.data.update(); ob.update_tag()
    if zmien: print('[foto] TIEN strop výšky má', zmien, 'stromov')
for o in bpy.data.objects:
    if o.type != 'LIGHT': o.visible_camera = False
    else: o.hide_render = True
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0
me = bpy.data.meshes.new('tien rovina'); q_ = STRANA / 2 + 2; me.from_pydata([(CT[0] + sx * q_, CT[1] + sy * q_, GZ + .16) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)])
rov = bpy.data.objects.new('tien rovina', me); sc.collection.objects.link(rov); rov.visible_shadow = False
mt = bpy.data.materials.new('tien biela'); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); df = nt.nodes.new('ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (1, 1, 1, 1); mo_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(df.outputs[0], mo_.inputs['Surface']); me.materials.append(mt)
cdt = bpy.data.cameras.new('tien kamera'); cdt.type = 'ORTHO'; cdt.ortho_scale = STRANA; cdt.clip_start = 1; cdt.clip_end = 400; kam = bpy.data.objects.new('tien kamera', cdt); sc.collection.objects.link(kam)
kam.location = (CT[0], CT[1], 200); kam.rotation_euler = (0, 0, 0); sc.camera = kam                            # hore na obraze je sever (os y scény)
ld = bpy.data.lights.new('tien slnko', 'SUN'); ld.angle = math.radians(.6); svt = bpy.data.objects.new('tien slnko', ld); sc.collection.objects.link(svt)
r.resolution_x = r.resolution_y = REST; r.use_border = False; r.use_persistent_data = True
cy.samples = 16; cy.use_adaptive_sampling = False; cy.use_denoising = False; cy.max_bounces = 0; cy.diffuse_bounces = 0; cy.glossy_bounces = 0; cy.transmission_bounces = 0
sc.view_settings.view_transform = 'Raw'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0; sc.view_settings.gamma = 1
r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'BW'; r.image_settings.color_depth = '8'
def mapa(meno, el, az, res, vz):
    cesta = os.path.join(OUTT, meno + '.png')
    if os.path.exists(cesta): return
    r.resolution_x = r.resolution_y = res; cy.samples = vz; t1 = time.time(); a, e = math.radians(az), math.radians(el); d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    svt.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); ld.energy = math.pi / math.sin(e); r.filepath = cesta + '.part.png'; bpy.ops.render.render(write_still=True); os.replace(cesta + '.part.png', cesta); print('[foto] TIEN', meno, 'slnko %.1f° az %.1f°' % (el, az), '%.0f s' % (time.time() - t1))
mapa('zaklad', elev, O['sun'], REST, 16)                      # jediná, ktorá sa kryje s hranami tieňa na zábere: plné rozlíšenie
if not os.path.exists(os.path.join(OUTT, 'obloha.png')):
    bg_ = world.node_tree.nodes['Background']
    for l_ in list(bg_.inputs['Color'].links): world.node_tree.links.remove(l_)
    bg_.inputs['Color'].default_value = (1, 1, 1, 1); bg_.inputs['Strength'].default_value = 1.0; svt.hide_render = True; r.resolution_x = r.resolution_y = REST // 2; cy.samples = 32
    r.filepath = os.path.join(OUTT, 'obloha.part.png'); bpy.ops.render.render(write_still=True); os.replace(r.filepath, os.path.join(OUTT, 'obloha.png')); print('[foto] TIEN obloha')
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0; svt.hide_render = False
for h in HOD: strop(h, *slnko_h(h)); mapa('h%02d%02d' % (int(h), round(h % 1 * 60)), *slnko_h(h), REST * 3 // 4, 8)
json.dump({'c': [round(CT[0], 3), round(-CT[1], 3)], 's': STRANA, 'res': REST, 'hodiny': sorted(int(f[1:5]) for f in os.listdir(OUTT) if f.startswith('h') and len(f) == 9)}, open(os.path.join(OUTT, 'tiene.json'), 'w'))   # c: stred v sústave prehliadky (x východ, z juh)
