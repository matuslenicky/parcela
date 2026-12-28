# Dávka záberov z jednej postavenej scény (spúšťa scena.py cez --zabery zoznam.json).
# Položka: {"meno", "oko": [x, y, z] v metroch scény, "ciel": [x, y, z], "fov": zvislý uhol v stupňoch, "res": [w, h], "samples",
#           "volne": [[x, y], …] obrys miesta, na ktoré musí byť vidieť: koruny stromov medzi ním a kamerou sa kamere skryjú (tieň ostane),
#           "skry": [mená objektov], "vyrez": [x0, x1, y0, y1] podiel obrazu zľava a zdola (len táto časť, v plnom rozlíšení)}
# Výstup do priečinka "out" zo zoznamu: <meno>.png alebo .jpg (farba, podľa "typ" zoznamu) a <meno>.v.png (mapa výšok: 8 bitov, výška nad
# trávnikom = 40 m × (hodnota / 255)²; v prehliadke z nej vznikne priestor, v ktorom stoja živé veci hosťa).
# Hotové zábery sa preskočia, takže prerušená dávka pokračuje tam, kde skončila.
import OpenImageIO as oiio
Z_ = json.load(open(O['zabery'], encoding='utf-8')); OUT_ = os.path.abspath(Z_['out']); os.makedirs(OUT_, exist_ok=True); TYP_ = Z_.get('typ', 'png')
VMAX = 40.0
sc.view_layers[0].use_pass_z = True; cam.data.sensor_fit = 'VERTICAL'; cam.data.type = 'PERSP'; cam.data.clip_start = .05
# Odložené odšumenie (predvolené): Cycles renderuje bez odšumovača, uloží šum s pomocnými vrstvami (albedo, normály) a scénu z pamäte pustí;
# ten istý OIDN s nastaveniami scény potom odšumí uložený obrázok. Špička pamäte záberu miesta 6,3 -> 5,1 GB, medzi zábermi ~2,5 GB namiesto ~5 GB.
ODLOZ_ = bool(Z_.get('odlozit', True))
r.use_persistent_data = os.environ.get('DRZ') == '1' or bool(Z_.get('drz', not ODLOZ_))         # držať scénu medzi zábermi len pri odšumovaní počas renderu (pri odloženom by s ním sedela v pamäti)
DENOISE_ = cy.use_denoising
if ODLOZ_ and DENOISE_: sc.view_layers[0].cycles.denoising_store_passes = True; sc.view_layers[0].use_pass_vector = True    # samostatný odšumovač Cycles vyžaduje aj vrstvu pohybu (statická scéna: nulová)
# Orezanie mimo kamery (predvolené): vetvičky túj, lístie kríkov a trsy trávy mimo záberu a ďalej než 8 m od kamery sa do Cycles nenačítajú
# (pri zábere miesta ~3/4 z 500 tis. inštancií). Stromy sa neorežú (dlhé tiene). Skúška m9-0: špička −0,5 GB, obraz PSNR 50 dB, mapa výšok zhodná.
if Z_.get('orez', True):
    r.use_simplify = True; cy.use_camera_cull = True; cy.camera_cull_margin = 0.1; cy.use_distance_cull = True; cy.distance_cull_margin = 8.0
    for o in bpy.data.objects:
        if o.name.startswith(('tuje', 'kriky ', 'travnik foto', 'vejar tuje', 'listy kriku', 'grass_medium')): o.cycles.use_camera_cull = True; o.cycles.use_distance_cull = True
def odsum(exr_, cesta, typ):                                    # odšumí uložený záber a zapíše ho s farebnou úpravou scény (AgX, vzhľad, expozícia)
    exd = exr_ + '.d.exr'; cy.use_denoising = True
    try: res_ = bpy.ops.cycles.denoise_animation(input_filepath=exr_, output_filepath=exd)
    finally: cy.use_denoising = False
    if 'FINISHED' not in res_ or not os.path.exists(exd): raise RuntimeError('odšumenie zlyhalo: %s' % exr_)
    inp = oiio.ImageInput.open(exd); P_ = None; si = 0
    while inp.seek_subimage(si, 0):
        sp = inp.spec(); ch = {n: i_ for i_, n in enumerate(sp.channelnames)}
        k_ = [next((i_ for n, i_ in ch.items() if n.endswith('Combined.' + c_)), None) for c_ in 'RGBA']
        if None not in k_: A_ = inp.read_image(si, 0, 0, sp.nchannels, 'float').reshape(sp.height, sp.width, sp.nchannels); P_ = np.ascontiguousarray(A_[::-1, :, k_]); break
        si += 1
    inp.close(); os.remove(exd)
    if P_ is None: raise RuntimeError('v odšumenom zábere chýba Combined: %s' % exr_)
    im = bpy.data.images.new('odsum', P_.shape[1], P_.shape[0], alpha=True, float_buffer=True)      # plávajúci obraz je v lineárnom priestore scény, ako výsledok renderu
    im.pixels.foreach_set(P_.ravel()); r.image_settings.media_type = 'IMAGE'; r.image_settings.file_format = 'JPEG' if typ == 'jpg' else 'PNG'; r.image_settings.color_mode = 'RGB'; r.image_settings.quality = 96
    im.save_render(cesta, scene=sc); bpy.data.images.remove(im)
# ---- stromy sú inštancie na bodoch: každý druh má dvojča, ktoré kamera nevidí; body sa medzi nimi presúvajú podľa záberu
# Dvojča nevidia ani odrazené lúče: tieň slnka ostáva, ale pod skrytou korunou je svetlo oblohy, takže miesto v tieni nie je takmer čierne.
SADY = []; KORUNY_ = {}; OPORY_ = [(o, o.matrix_world.translation.copy()) for o in bpy.data.objects if o.name.startswith('vec opory')]      # kolíky mladých stromov: skryjú sa so svojou korunou
def bez_kmena(ng):
    # dvojča tieni len korunou: kmeň skrytého stromu by uzavrel kus zeme, kam nedopadne nijaké svetlo, a kamera by cez neviditeľný kmeň
    # videla čierny kruh na tráve (miesto e, 17. 12.). Tieň kmeňa skrytého stromu je tenký, chýbať nebude.
    ng2 = ng.copy(); ci = next(n for n in ng2.nodes if n.bl_idname == 'GeometryNodeCollectionInfo'); c = ci.inputs['Collection'].default_value
    if c.name not in KORUNY_ and bpy.data.collections.get(c.name + ' bez kmena'): KORUNY_[c.name] = bpy.data.collections[c.name + ' bez kmena']
    if c.name not in KORUNY_:
        c2 = bpy.data.collections.new(c.name + ' bez kmena'); C_SRC.children.link(c2); c2.instance_offset = c.instance_offset
        for o in c.all_objects:
            if not o.name.endswith(' kmen'): c2.objects.link(o)
        KORUNY_[c.name] = c2
    ci.inputs['Collection'].default_value = KORUNY_[c.name]; return ng2
for o_ in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('stromy ') and 'mierka' in o.data.attributes]:
    n_ = len(o_.data.vertices); co = np.zeros(n_ * 3, np.float32); o_.data.vertices.foreach_get('co', co); mi = np.zeros(n_ * 3, np.float32); o_.data.attributes['mierka'].data.foreach_get('vector', mi); ot = np.zeros(n_ * 3, np.float32); o_.data.attributes['otoc'].data.foreach_get('vector', ot)
    tw = bpy.data.objects.new(o_.name + ' skryte', bpy.data.meshes.new(o_.name + ' skryte')); C_PHOTO.objects.link(tw); tw.visible_camera = tw.visible_diffuse = tw.visible_glossy = False; tw.modifiers.new('sad', 'NODES').node_group = bez_kmena(o_.modifiers[0].node_group)
    kd_ = o_.name[7:]; kd_ = kd_[:-2] if kd_.endswith(' d') else kd_; H0, R0 = KINDS[kd_][:2]
    SADY.append({'o': o_, 'tw': tw, 'co': co.reshape(-1, 3), 'mi': mi.reshape(-1, 3), 'ot': ot.reshape(-1, 3), 'h': H0, 'r': R0, 'm': np.zeros(n_, bool)})
def nastav(ob, s_, m_):
    me = bpy.data.meshes.new(ob.name); me.from_pydata(s_['co'][m_].tolist(), [], []); old = ob.data
    for nm, k_ in (('mierka', 'mi'), ('otoc', 'ot')): me.attributes.new(nm, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', s_[k_][m_].ravel())
    ob.data = me; bpy.data.meshes.remove(old)
def uvolni(eye, obrys_):                                       # ktoré koruny zakrývajú miesto
    n = 0
    if obrys_:
        pl = np.array(obrys_, float); c_ = pl.mean(0); cl = [c_ + (p - c_) * f for p in np.concatenate([pl, (pl + np.roll(pl, -1, 0)) / 2]) for f in (.35, .7, 1.0)] + [c_]
        T = np.array([[*p, .6] for p in cl]); E = np.array(eye)
    Ee = np.array(eye, float); MM = []
    for s_ in SADY:
        m_ = np.zeros(len(s_['co']), bool)
        if obrys_:
            for i in np.where(np.hypot(s_['co'][:, 0] - c_[0], s_['co'][:, 1] - c_[1]) < 45)[0]:
                x_, y_, z_ = s_['co'][i]; h_ = s_['h'] * s_['mi'][i][2]; r_ = s_['r'] * s_['mi'][i][0]; d_ = T - E; t_ = np.clip(((x_ - E[0]) * d_[:, 0] + (y_ - E[1]) * d_[:, 1]) / (d_[:, 0] ** 2 + d_[:, 1] ** 2), 0, 1)
                q_ = E + d_ * t_[:, None]; hit = (np.hypot(q_[:, 0] - x_, q_[:, 1] - y_) < r_ * .95) & (q_[:, 2] < z_ + h_) & (t_ < .985)
                # nízka koruna tesne pred kamerou: nad jej stredom čiara ešte prejde ponad vrchol, za ním už ide cez lístie (m8-2, 22. 12.: tretina parcely za olivou)
                L_ = np.hypot(d_[:, 0], d_[:, 1]); od_ = np.hypot(q_[:, 0] - x_, q_[:, 1] - y_); t2 = t_ + .6 * np.sqrt(np.maximum((r_ * .95) ** 2 - od_ ** 2, 0)) / L_
                hit |= (od_ < r_ * .95) & (t2 < .985) & (E[2] + d_[:, 2] * t2 < z_ + h_ * .88)
                m_[i] = hit.mean() > .06
        # koruna, v ktorej kamera stojí (do 2 m od okraja a pod vrcholom): zakryla by objektív
        dxy = np.hypot(s_['co'][:, 0] - Ee[0], s_['co'][:, 1] - Ee[1]); hh = s_['h'] * s_['mi'][:, 2]; rr = s_['r'] * s_['mi'][:, 0]
        m_ |= (dxy < rr + 2.0) & (Ee[2] < s_['co'][:, 2] + hh + 1.5); MM.append(m_)
    # háj: skrytý strom ďalej tieni (slnko aj oblohu), takže vysoká koruna tesne za ním, ktorú kamera teraz uvidí z boku, vyjde čierna
    # (miesto e, 17. 12.: lipa 17 m od oka za dvomi skrytými lipami, 10–15 % záberu čierne). Skryje sa aj ona, kým pribúdajú ďalšie.
    for _ in range(4):
        H_ = [(s_['co'][m_][:, :2], s_['r'] * s_['mi'][m_][:, 0]) for s_, m_ in zip(SADY, MM) if m_.any()]
        if not H_: break
        HC = np.concatenate([h_[0] for h_ in H_]); HR = np.concatenate([h_[1] for h_ in H_]); nove = 0
        for s_, m_ in zip(SADY, MM):
            c2 = s_['co'][:, :2]; rr = s_['r'] * s_['mi'][:, 0]; top = s_['co'][:, 2] + s_['h'] * s_['mi'][:, 2]
            d_ = c2 - Ee[:2]; L2 = np.maximum((d_ ** 2).sum(1), 1e-6)                                   # zorná čiara oko -> stred koruny
            t_ = np.clip(((HC[None, :, :] - Ee[:2]) * d_[:, None, :]).sum(2) / L2[:, None], 0, 1)        # najbližší bod čiary ku skrytému stromu
            od = np.hypot(*(Ee[:2] + d_[:, None, :] * t_[..., None] - HC[None, :, :]).transpose(2, 0, 1))
            za = (od < HR[None, :] * .95) & (t_ > .05) & (t_ < .98) & (np.hypot(*(c2[:, None, :] - HC[None, :, :]).transpose(2, 0, 1)) < rr[:, None] + HR[None, :] + 6.0)
            k_ = ~m_ & za.any(1) & (top > Ee[2] - 2.0)
            # koruna z veľkej časti pod skrytou korunou je v jej tieni celá: pri pohľade zhora z nej ostala čierna škvrna (e-8, 22. 12.)
            k_ |= ~m_ & (np.hypot(*(c2[:, None, :] - HC[None, :, :]).transpose(2, 0, 1)) < .8 * np.maximum(rr[:, None], HR[None, :])).any(1) & (rr > 3)
            if k_.any(): m_ |= k_; nove += int(k_.sum())
        if not nove: break
    if os.environ.get('LADENIE'):
        for s_, m_ in zip(SADY, MM):
            for i in np.where(np.hypot(s_['co'][:, 0] - Ee[0], s_['co'][:, 1] - Ee[1]) < 24)[0]: print('[strom]', s_['o'].name, i, 'skryty' if m_[i] else 'vidno', [round(float(q_), 1) for q_ in s_['co'][i]], 'r %.1f h %.1f' % (s_['r'] * s_['mi'][i][0], s_['h'] * s_['mi'][i][2]), 'od oka %.1f' % np.hypot(s_['co'][i, 0] - Ee[0], s_['co'][i, 1] - Ee[1]))
    for s_, m_ in zip(SADY, MM):
        if (m_ != s_['m']).any(): nastav(s_['o'], s_, ~m_); nastav(s_['tw'], s_, m_); s_['m'] = m_
        n += int(m_.sum())
    SK_ = np.concatenate([s_['co'][m_][:, :2] for s_, m_ in zip(SADY, MM)] + [np.zeros((0, 2))])
    for o, p in OPORY_: o.hide_render = bool(len(SK_) and np.hypot(SK_[:, 0] - p.x, SK_[:, 1] - p.y).min() < .6)      # aj s tieňom: tenká čiara na tráve bez kolíka by miatla
    return n
def zapis8(cesta, A, kan):
    oo = oiio.ImageOutput.create(cesta); oo.open(cesta, oiio.ImageSpec(A.shape[1], A.shape[0], kan, 'uint8')); oo.write_image(A); oo.close()
for q in Z_['zabery']:
    png, vys = os.path.join(OUT_, q['meno'] + '.' + TYP_), os.path.join(OUT_, q['meno'] + '.v.png')
    if os.path.exists(png) and os.path.exists(vys): continue
    t1 = time.time(); eye, tgt = Vector(q['oko']), Vector(q['ciel'])
    cam.location = eye; cam.rotation_euler = (tgt - eye).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle_y = math.radians(q['fov'])
    r.resolution_x, r.resolution_y = q['res']; cy.samples = q.get('samples', O['samples']); nsk = uvolni(q['oko'], q.get('volne'))
    vy = q.get('vyrez'); r.use_border = r.use_crop_to_border = bool(vy)
    if vy: r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = vy
    hid = [bpy.data.objects[n] for n in q.get('skry', []) if n in bpy.data.objects]
    for o in hid: o.visible_camera = False
    if ODLOZ_ and DENOISE_: cy.use_denoising = False
    print('[foto] renderujem', q['meno']); bpy.ops.render.render(write_still=False); ri = bpy.data.images['Render Result']; print('[foto] vyrenderovane', q['meno'])
    if not (ODLOZ_ and DENOISE_):
        r.image_settings.media_type = 'IMAGE'; r.image_settings.file_format = 'JPEG' if TYP_ == 'jpg' else 'PNG'; r.image_settings.color_mode = 'RGB'; r.image_settings.quality = 96; ri.save_render(png + '.part.' + TYP_, scene=sc)
    exr = vys + '.exr'; r.image_settings.media_type = 'MULTI_LAYER_IMAGE'; r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; r.image_settings.color_depth = '32'; ri.save_render(exr, scene=sc)
    if ODLOZ_ and DENOISE_: t2 = time.time(); odsum(exr, png + '.part.' + TYP_, TYP_); print('[foto] odsumene %.0f s' % (time.time() - t2))
    for o in hid: o.visible_camera = True
    inp = oiio.ImageInput.open(exr); D_ = None; si = 0
    while inp.seek_subimage(si, 0):
        sp = inp.spec(); k_ = [i_ for i_, n in enumerate(sp.channelnames) if n.split('.')[-2:-1] == ['Depth']]      # presne vrstva Depth (nie Denoising Depth)
        if k_: D_ = inp.read_image(si, 0, k_[0], k_[0] + 1, 'float').reshape(sp.height, sp.width)
        si += 1
    inp.close(); os.remove(exr)
    # hĺbka (pozdĺž osi kamery) -> výška bodu nad trávnikom
    hh_, ww_ = D_.shape; W0, H0_ = q['res']; x0_, y0_ = (round(vy[0] * W0), round((1 - vy[3]) * H0_)) if vy else (0, 0); M3 = cam.rotation_euler.to_matrix(); th = math.tan(math.radians(q['fov']) / 2)
    ny = (1 - (np.arange(hh_) + y0_ + .5) / H0_ * 2) * th; nx = ((np.arange(ww_) + x0_ + .5) / W0 * 2 - 1) * th * W0 / H0_; Hm = eye.z + np.minimum(D_, 5e3) * (M3[2][0] * nx[None, :] + M3[2][1] * ny[:, None] - M3[2][2])
    zapis8(vys, (np.sqrt(np.clip(Hm - GZ, 0, VMAX) / VMAX) * 255 + .5).astype(np.uint8)[..., None].copy(), 1)
    os.replace(png + '.part.' + TYP_, png); print('[foto] ZABER', q['meno'], '%.0f s' % (time.time() - t1), 'skrytych korun %d' % nsk, 'median vysky %.2f m' % float(np.median(Hm - GZ)))
