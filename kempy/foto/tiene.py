# Mapy tieňov na zemi pre nastavenie času v prehliadke (spúšťa scena.py cez --tiene <priečinok>, po postavení scény):
#   python kempy/foto/render.py kempy/foto/out/tiene.log kempy/pullmann --cam <stred kempu v px> --h 180 --grass 0 --bl 1.0 --tex 1024 --tiene kempy/foto/out/tiene [--hodiny 8,13,19]
# Zábery majú v sebe jeden tieň (slnko z HDRI, --sun). Prehliadka ho podľa mapy „zaklad“ zo zeme odstráni a položí tieň zvolenej hodiny.
# Mapa = pôdorys kempu kolmo zhora: biela rovina 16 cm nad trávnikom (nad cestami a obrubníkmi, inak by vyšli čierne), ktorú jedinú vidí kamera; všetko ostatné (stromy, túje, ploty, budovy)
# na ňu len tieni. Svetlo je len slnko, bez oblohy a odrazov: 1 = slnko, 0 = tieň, medzi tým polotieň. Stromy sú tie isté ako na záberoch
# (rovnaké semeno náhody), preto tieň na zábere a v mape sedí. Jeden obrázok na hodinu pre celý kemp, nie pre každý záber.
# „obloha“ = koľko z oblohy vidí miesto na zemi (tieň pod korunou je tmavší než tieň plota); bez nej by po odstránení tieňa ostali škvrny.
# Výstup: <priečinok>/zaklad.png, obloha.png, <priečinok>/h0800.png …, tiene.json (stred, strana v metroch, hodiny). Hotové sa preskočia.
OUTT = os.path.abspath(O['tiene']); os.makedirs(OUTT, exist_ok=True)
DT = json.load(open(os.path.join(CAMPDIR, 'camp.json'), encoding='utf-8')); SUNC, ST, OT = DT['sun'], DT['pxPerM'], DT['origin']
bx, by = [(p[0] - OT[0]) / ST for p in DT['boundary']], [-(p[1] - OT[1]) / ST for p in DT['boundary']]
CT = ((min(bx) + max(bx)) / 2, (min(by) + max(by)) / 2); STRANA = math.ceil(max(max(bx) - min(bx), max(by) - min(by)) + 24); REST = int(O.get('tres') or 2048)
def slnko_h(h):                                               # ten istý výpočet ako sunAt() v prehliadke: výška a azimut (v osiach scény, vrátane pootočenia plánu) v stupňoch
    g = 2 * math.pi / 365 * (SUNC['doy'] - 1 + (h - 12) / 24); la = math.radians(SUNC['lat'])
    de = .006918 - .399912 * math.cos(g) + .070257 * math.sin(g) - .006758 * math.cos(2 * g) + .000907 * math.sin(2 * g) - .002697 * math.cos(3 * g) + .00148 * math.sin(3 * g)
    eq = 229.18 * (.000075 + .001868 * math.cos(g) - .032077 * math.sin(g) - .014615 * math.cos(2 * g) - .040849 * math.sin(2 * g))
    ha = math.radians((h * 60 + eq + 4 * SUNC['lon'] - 60 * SUNC['tz']) / 4 - 180); el = math.asin(math.sin(la) * math.sin(de) + math.cos(la) * math.cos(de) * math.cos(ha))
    return math.degrees(el), math.degrees(math.atan2(math.sin(ha), math.cos(ha) * math.sin(la) - math.tan(de) * math.cos(la)) + math.pi) + SUNC['north']
HOD = [float(x) for x in O['hodiny'].split(',')] if O.get('hodiny') else [8, 13, 19, 10, 16] + [h / 2 for h in range(12, 41) if h not in (16, 26, 38, 20, 32)]          # 6:00 až 20:00 po polhodinách, najprv tie, na ktorých sa dá skúšať prehliadka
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
for h in HOD: mapa('h%02d%02d' % (int(h), round(h % 1 * 60)), *slnko_h(h), REST * 3 // 4, 8)
json.dump({'c': [round(CT[0], 3), round(-CT[1], 3)], 's': STRANA, 'res': REST, 'hodiny': sorted(int(f[1:5]) for f in os.listdir(OUTT) if f.startswith('h') and len(f) == 9)}, open(os.path.join(OUTT, 'tiene.json'), 'w'))   # c: stred v sústave prehliadky (x východ, z juh)
