# Okolie za plotom kempu Pullmann podľa ortofota, laserového skenu a dronu (dron2/12-58, 12-34, 12-46, dk/012; fotky B/13, B/14, B/33).
# Spúšťa ho detaily.py na konci: exec(compile(open(os.path.join(HERE, 'susedia.py'), encoding='utf-8').read(), 'susedia.py', 'exec'))
# Budovy zo SUSEDIA_ID si kreslí sám, v sekcii „hotel a okolité domy“ ich treba preskočiť. Plán v px ortofota (10 px = 1 m), výšky v metroch.
# Trávnik pri ceste je v skutočnosti o 0,6 m vyššie než pri recepcii, scéna ho má na nule; cesta je preto pri kempe znížená o 0,6 m, aby sedel rozdiel medzi trávnikom a chodníkom.
SUSEDIA_ID = {'osm' + i for i in ('54511036', '54511058', '54511062', '54511042', '54511039', '54511041', '54511045', '54511059', '54511061', '1127843676', '54510932', '781360736', '781360742',
              '781360740', '54510966', '54510969', '54510967', '1125422493', '1127843687', '54510964', '54510975', '333237084', '781360733', '781360734', '781360738', '781360743', '1332592637')}

def susedia():
    global g
    ip = lambda y, t: float(np.interp(y, [a for a, _ in t], [b for _, b in t]))
    # ------------------------------------------------ cesta: chodník, obrubník, tri pruhy, čiary, krajnica, múrik
    PLOT = [(1000, 2700), (1060, 2707), (1158, 2724), (1230, 2735), (1300, 2743.5), (1380, 2754), (1480, 2767.5), (1600, 2782), (1790, 2809), (1930, 2826), (2180, 2859), (2260, 2869), (2287, 2871)]
    L1 = [(1000, 2732), (1150, 2755), (1230, 2765), (1380, 2784), (1480, 2796), (1630, 2817), (1790, 2837), (1940, 2859), (2180, 2890), (2240, 2899), (2290, 2905)]       # ľavá biela čiara
    CHOD = [(1000, 1.9), (1200, 1.85), (1500, 1.85), (1800, 1.82), (1950, 1.77), (2100, 1.59), (2250, 1.28), (2290, 1.15)]                                              # výšky zo skenu: chodník,
    PR0 = [(1000, 1.78), (1200, 1.68), (1500, 1.66), (1800, 1.62), (1950, 1.59), (2100, 1.44), (2250, 1.2), (2290, 1.12)]                                              # ľavý a pravý okraj vozovky
    PR9 = [(1000, 1.6), (1200, 1.49), (1500, 1.47), (1800, 1.42), (1950, 1.39), (2100, 1.33), (2250, 1.24), (2290, 1.2)]
    NIZ = [(1000, 0), (1160, .6), (2080, .6), (2290, 0)]
    xf = lambda y: ip(y, PLOT); x1 = lambda y: ip(y, L1); zc = lambda y: ip(y, CHOD) - ip(y, NIZ)
    def zr(y, d):                                              # výška vozovky d px od ľavej čiary
        a_, b_ = ip(y, PR0), ip(y, PR9); return a_ + (b_ - a_) * d / 90 - ip(y, NIZ)
    OKRAJ, MUR = 98, 134                                       # pravý okraj asfaltu a betónový múrik, px od ľavej čiary
    ASFC = pbr('foto asfalt cesta', 'asfalt', 3.0, color='#8d8c8a', keep=.25, vary=.14); ASFCH = pbr('foto asfalt chodnik', 'asfalt', 2.2, color='#a09b94', keep=.25, vary=.2)
    KRAJ = pbr('foto krajnica', 'strk', 1.2, color='#b3aa98', keep=.2, vary=.2); CIARA = plain('foto ciara cesta', '#deded8', .7)
    g = GB(); ys = [1000 + 10 * k for k in range(130)]
    def pas(y0, y1, f0, f1, m):                                # priečny pás medzi dvoma priebehmi (x, z)
        p = [f0(y0), f1(y0), f1(y1), f0(y1)]; q = [(*P((x, y)), z) for (x, z), y in zip(p, (y0, y0, y1, y1))]; g.quad(q[::-1], m)
    def ciara(d, y0, y1, w=2.4, dz=.012): pas(y0, y1, lambda y: (x1(y) + d - w / 2, zr(y, d) + dz), lambda y: (x1(y) + d + w / 2, zr(y, d) + dz), CIARA)
    for y0, y1 in zip(ys, ys[1:]):
        pas(y0, y1, lambda y: (xf(y) - 1, zc(y)), lambda y: (x1(y) - 7.5, zc(y) - .05), ASFCH)                    # chodník
        pas(y0, y1, lambda y: (x1(y) - 7.5, zc(y) - .03), lambda y: (x1(y) - 6, zc(y) - .03), BETON)              # obrubník: vrch a čelo
        pas(y0, y1, lambda y: (x1(y) - 6, zc(y) - .03), lambda y: (x1(y) - 5.8, zr(y, -6) - .02), BETON)
        for a_, b_ in ((-6, 45), (45, OKRAJ)): pas(y0, y1, lambda y: (x1(y) + a_, zr(y, a_)), lambda y: (x1(y) + b_, zr(y, b_)), ASFC)
        pas(y0, y1, lambda y: (x1(y) + OKRAJ, zr(y, OKRAJ) - .005), lambda y: (x1(y) + MUR, zr(y, OKRAJ) + .06), KRAJ)
        if y0 < 2230: ciara(0, y0, y1)
        if 1380 <= y0 < 2230: ciara(26, y0, y1, 1.6)
        if 1400 <= y0 < 2230: ciara(88.5, y0, y1, 1.6)
        if 1950 <= y0 < 2230: ciara(58, y0, y1, 1.4)
    for k in range(7): ciara(26, 1005 + k * 53, 1050 + k * 53, 1.6)                                                # prerušované čiary odbočovacieho pruhu
    for k in range(18): ciara(88.5, 1005 + k * 22, 1020 + k * 22, 1.6)
    for k in range(10): ciara(60, 985 + k * 100 + (15 if k == 0 else 0), 1018 + k * 100, 1.4)
    for k in range(10): ciara(8 + k * 10, 2236, 2277, 5)                                                          # priechod pri vjazde
    for yc, d in ((1403, 44), (1718, 14)):                                                                        # šípky v pruhoch
        ciara(d, yc - 24, yc + 14, 2.0)
        for sg in (-1, 1): q = [(x1(yc + 14) + d, yc + 34), (x1(yc + 14) + d + sg * 4.5, yc + 12), (x1(yc + 14) + d, yc + 12)]; g.quad([(*P(p), zr(p[1], d) + .012) for p in (q if sg < 0 else q[::-1])], CIARA)
    for y0, y1 in zip(ys[::3], ys[3::3]):                                                                         # betónový múrik s doskami a stĺpikmi za krajnicou
        a_, b_ = Vector(P((x1(y0) + MUR, y0))), Vector(P((x1(y1) + MUR, y1))); d_ = b_ - a_; an = math.atan2(d_.y, d_.x); zd = zr(y0, OKRAJ) - .2; zh = max(zr(y0, OKRAJ) + 1.35, z_at(*a_) + .7)
        brana = y0 in (1330, 1990)                                                                                # brány sú odhad, z dronu ich vidno len čiastočne
        g.box((a_ + b_) / 2, d_.length, .12, zd, zh - (.1 if brana else 0), an, plain('foto brana susedia', '#59605f', .5, .3) if brana else MURIK); g.box(a_, .3, .3, zd, zh + .12, an, MURIK)
        if not brana: g.box((a_ + b_) / 2, d_.length, .2, zh, zh + .06, an, BETON)
    g.obj('cesta za plotom', C_PHOTO)
    # terén pod cestou a medzi trávnikom a plotom nesmie presvitať
    for o in bpy.data.objects:
        if o.name != 'teren foto': continue
        n = len(o.data.vertices); V = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); px = V[:, 0] * S + OX; py = OY - V[:, 1] * S
        for i in np.where((py > 1000) & (py < 2290) & (px > 2640) & (px < 3050))[0]:
            y, x = float(py[i]), float(px[i]); d = x - x1(y)
            if x < xf(y) + 2:
                if x > xf(y) - 34 and y > 1160: V[i, 2] = min(V[i, 2], .03)
            elif d < MUR + 8: V[i, 2] = min(V[i, 2], zr(y, max(0, min(d, OKRAJ))) - .22)
        o.data.vertices.foreach_set('co', V.ravel()); o.data.update()

    # ------------------------------------------------ plot pri ceste: zvonka vlnitý plech, zvnútra trstina; nad trávnikom asi 3,5 m, nad chodníkom 2,3 m (dron a B/33)
    g = GB(); VLNA = plain('foto vlnity plech plota', '#75868c', .5, .1)
    PS = [(y, xf(y)) for y in range(1060, 2281, 24)]
    for (y0, xa), (y1, xb) in zip(PS, PS[1:]):
        a_, b_ = Vector(P((xa, y0))), Vector(P((xb, y1))); d_ = b_ - a_; u = d_.normalized(); an = math.atan2(u.y, u.x); n = Vector((-u.y, u.x)); n = n if n.x > 0 else -n; z0 = min(zc(y0), zc(y1)); zh = z0 + 2.3
        g.box((a_ + b_) / 2, d_.length, .016, z0 - .12, zh, an, VLNA); g.box((a_ + b_) / 2 - n * .14, d_.length, .2, -.2, z0 - .02, an, BETON)
        for k in range(int(d_.length / .19)): g.box(a_ + u * ((k + .5) * .19) + n * .025, .09, .05, z0 + .03, zh, an, VLNA)
        g.box(a_ - n * .08, .08, .08, -.1, zh - .03, an, ANTR)
        if y0 >= 1250: zt = zh + rd.uniform(-.03, .02); g.box((a_ + b_) / 2 - n * .3, d_.length, .03, .02, zt, an, TRST); g.box((a_ + b_) / 2 - n * .325, d_.length, .012, zt - .32, zt - .3, an, ANTR)
    # biely pútač na plote pri severnom rohu, modrá tabuľa a tabuľa na červenom stĺpe (B/33), bez skutočných nápisov
    def na_plot(y, w, h, zs, m, von=.09, hr=.03):
        u = (Vector(P((xf(y + 10), y + 10))) - Vector(P((xf(y - 10), y - 10)))).normalized(); n = Vector((-u.y, u.x)); n = n if n.x > 0 else -n; c = Vector(P((xf(y), y))) + n * von
        g.box(c, w, hr, zs, zs + h, math.atan2(u.y, u.x), m); return c, u, n
    z0 = zc(1176); c, u, n = na_plot(1176, 3.7, 1.35, z0 + .75, PAINT)
    for s_ in (-.95, .95): g.box(c + u * s_ + n * .02, 1.15, .02, z0 + 1.2, z0 + 1.6, math.atan2(u.y, u.x), CIERNA)
    na_plot(1397, 1.7, .55, zc(1397) + 2.05, plain('foto tabula modra', '#4f8fb4', .4))
    c = Vector(P((xf(1600) - 9, 1600))); g.cyl(TR((c.x, c.y, 2.3)), .05, .05, 4.6, 10, plain('foto stlp cerveny', '#9c3f2c', .5)); ZT = plain('foto zlta tabula', '#e3cf3a', .5)
    for s_ in (-.48, .48): g.box((c.x + s_ * .35, c.y + s_), .9, .05, 4.0, 4.95, math.radians(62), ZT)
    # pouličné lampy: betónový stĺp, výložník nad cestu
    LB = pbr('foto stlp beton', 'beton', 1.0, color='#b5b1a6', keep=.2, box=True, vary=.1)
    for x, y in ((2721, 895), (2759, 1252), (2804, 1598), (2848, 1937), (2887, 2226)):
        q = Vector(P((x, y))); z0 = zc(y) if y >= 1000 else z_at(*q); t = q + Vector((2.0, -.15)); g.cyl(TR((q.x, q.y, z0 + 4.3)), .14, .085, 8.7, 12, LB)
        tube([(q.x, q.y, z0 + 8.5), (q.x + .5, q.y - .03, z0 + 8.95), (t.x, t.y, z0 + 9.1)], .035, BIELA, 8); g.mat_box(TR((t.x + .25, t.y, z0 + 9.08)) @ RZ(-.07) @ BX(.62, .22, .1), LAMPA)
    g.obj('plot pri ceste', C_PHOTO)

    # ------------------------------------------------ domy: obdĺžnik zo štyroch rohov (px), hrebeň po dlhšej strane
    OKNO = {'every': 3.2, 'w': 1.15, 'h': 1.3, 'sill': .95, 'frame': '#ecece8'}; BEZ = {'every': 99}
    def dom(name, q, eave, top, wall, roof, typ='gable', win=OKNO, over=.35, **st):
        c = [sum(p[k] for p in q) / 4 for k in (0, 1)]; e = [(q[1][k] - q[0][k] + q[2][k] - q[3][k]) / 2 for k in (0, 1)]; f = [(q[3][k] - q[0][k] + q[2][k] - q[1][k]) / 2 for k in (0, 1)]
        ang = math.degrees(math.atan2(e[1], e[0])); pred = set(bpy.data.objects)
        house({'id': name, 'name': name, 'c': c, 'w': math.hypot(*e), 'd': math.hypot(*f), 'ang': ang, 'height': top, 'eave': eave, 'style': {'type': typ, 'wall': wall, 'roof': roof, 'win': win, 'over': over, **st}})
        z = min(z_at(*P(p)) for p in (*q, c)) - .05
        for o in set(bpy.data.objects) - pred: o.location.z = z
        return z
    def okna(a_, b_, zs, n, w=1.2, h=1.3, ram='#ecece8', zem=0):                                                  # rad okien na stene a→b (px), von = vľavo od smeru v metroch
        a_, b_ = Vector(P(a_)), Vector(P(b_)); d_ = b_ - a_; u = d_.normalized(); nn = Vector((-u.y, u.x)); an = math.atan2(u.y, u.x); fm = plain('foto ram', ram, .45)
        for k in range(n): q = a_ + d_ * ((k + .5) / n) + nn * .02; g.box(q, w + .16, .06, zem + zs - .08, zem + zs + h + .08, an, fm); g.box(q + nn * .02, w, .06, zem + zs, zem + zs + h, an, GLASS)
    def hranol(q, z0, zs, wall, roof, hore=True):                                                                 # steny po obvode, zs = výška pre každý roh, strecha z rohov
        pts = [P(p) for p in q]; zs = zs if isinstance(zs, (list, tuple)) else [zs] * len(pts)
        for i in range(len(pts)): j = (i + 1) % len(pts); g.quad([(*pts[i], z0 - .6), (*pts[j], z0 - .6), (*pts[j], z0 + zs[j]), (*pts[i], z0 + zs[i])], wall)
        if hore: g.quad([(*p, z0 + z + .03) for p, z in zip(pts, zs)], roof)
    def posun(q, k): c = [sum(p[i] for p in q) / len(q) for i in (0, 1)]; return [[c[i] + (p[i] - c[i]) * k for i in (0, 1)] for p in q]
    def poly(id_, h, wall, roof):                                                                                 # členitý pôdorys: steny, rímsa a nízka valba smerom dovnútra
        b = next(b for b in CTX if b['id'] == 'osm' + id_); q = b['pts']; z0 = min(z_at(*P(p)) for p in q); W, R = WALL(wall), ROOF(roof); hranol(q, z0, h, W, R, False); o = [(*P(p), z0 + h) for p in posun(q, 1.05)]; v = [(*P(p), z0 + h + 1.5) for p in posun(q, .55)]
        for i in range(len(q)): j = (i + 1) % len(q); g.quad([o[i], o[j], v[j], v[i]], R)
        fc = g.bm.faces.new([g.bm.verts.new(p) for p in v]); fc.material_index = g.mi(R)
        for i in range(len(q)):
            a_, c_ = q[i], q[(i + 1) % len(q)]; l = math.hypot(c_[0] - a_[0], c_[1] - a_[1]) / S
            pl = sum(q[k][0] * q[(k + 1) % len(q)][1] - q[(k + 1) % len(q)][0] * q[k][1] for k in range(len(q)))
            if l > 4: okna(*((c_, a_) if pl < 0 else (a_, c_)), .95, int(l / 3.4), zem=z0)
    # východne od cesty
    z = dom('susedia vila', [(3170, 1819), (3231, 1945), (3145, 1985), (3080, 1862)], 5.6, 9.6, '#ecebe6', '#b5482f', win={**OKNO, 'every': 3.6}); g = GB()
    u = Vector(P((3231, 1945))) - Vector(P((3170, 1819))); u.normalize(); n = Vector((u.y, -u.x)); n = n if n.x < 0 else -n; c = Vector(P((3156, 1903))); an = math.atan2(u.y, u.x); STR = ROOF('#b5482f'); BS = WALL('#ecebe6')
    for s_ in (-3.2, 3.2):                                                                                        # dva vikiere k ceste
        q = c + u * s_ + n * 2.7; g.box(q, 1.9, 2.6, z + 6.3, z + 8.0, an, BS); g.box(q + n * 1.31, 1.2, .06, z + 6.75, z + 7.75, an, GLASS)
        for sg in (-1, 1): e0, e1 = q + u * sg * 1.2 + n * 1.6, q + u * sg * 1.2 - n * 1.5; r0, r1 = q + n * 1.6, q - n * 1.5; g.quad([(*e0, z + 7.9), (*e1, z + 7.9), (*r1, z + 8.75), (*r0, z + 8.75)], STR)
        g.quad([(*(q + u * .95 + n * 1.3), z + 8), (*(q - u * .95 + n * 1.3), z + 8), (*(q + n * 1.3), z + 8.7)], BS)
    BIELY_D = WALL('#f0efeb')
    for q, h in (([(3233, 2050), (3343, 2047), (3347, 2147), (3240, 2151)], 5.8), ([(3345, 2005), (3405, 2005), (3405, 2066), (3345, 2066)], 7.4)):      # biely dom s plochou strechou
        z = min(z_at(*P(p)) for p in q) - .1; hranol(q, z, h, BIELY_D, ROOF('#c9c9c4')); hranol(posun(q, 1.04), z + h + .4, .05, BIELY_D, ROOF('#c9c9c4'))
        for zs in (.9, 3.7): okna(q[0], q[3], zs, 3 if h < 6 else 2, 2.0, 1.5, '#50565a', z); okna(q[3], q[2], zs, 3 if h < 6 else 2, 1.8, 1.5, '#50565a', z)
    q = [(3120, 1273), (3170, 1272), (3170, 1325), (3120, 1325)]; z = z_at(*P(q[3])) - .1; hranol(q, z, 3.1, BIELY_D, ROOF('#cfcfca')); okna(q[0], q[3], 1, 2, zem=z)
    g.obj('susedia vychod', C_PHOTO)
    dom('susedia tmavy dom', [(3077, 1225), (3181, 1230), (3180, 1273), (3077, 1278)], 3.3, 5.0, '#e6e1d4', '#5d5f61')
    dom('susedia modra strecha', [(2933, 722), (3055, 720), (3061, 844), (2939, 844)], 2.9, 4.2, '#e6e1d4', '#7f97ab'); dom('susedia tmava strecha', [(2922, 542), (3037, 542), (3039, 650), (2924, 650)], 5, 8.2, '#e9e4d8', '#55585b')
    dom('susedia garaz', [(3022, 2081), (3040, 2080), (3059, 2197), (3038, 2200)], 2.5, 3.1, '#e3d9c6', '#b9523f', win=BEZ, over=.2); dom('susedia zeleny', [(3047, 2270), (3093, 2253), (3127, 2320), (3070, 2347)], 4.2, 4.8, '#a9cfc4', '#c8cac6', 'flat')
    # južne od kempu
    dom('susedia hnedy dom', [(2100, 2387), (2267, 2385), (2272, 2517), (2106, 2512)], 3.0, 5.8, '#efece4', '#6b4f44', over=.7); dom('susedia kridlo 1', [(2445, 2695), (2655, 2680), (2660, 2755), (2455, 2775)], 3.4, 5.6, '#efeeea', '#33373b', over=.15)
    dom('susedia kridlo 2', [(2465, 2890), (2655, 2860), (2662, 2930), (2475, 2962)], 3.4, 5.6, '#efeeea', '#33373b', over=.15); dom('susedia spojka', [(2450, 2776), (2542, 2770), (2550, 2880), (2468, 2890)], 2.9, 3.0, '#efeeea', '#b9b3a3', 'flat', over=.1)
    dom('susedia svetla hala', [(2015, 2898), (2262, 2882), (2268, 2965), (2020, 2985)], 4.2, 4.5, '#e8dc9c', '#e2e2dd', 'flat', over=.5); dom('susedia dielna', [(1967, 2785), (2115, 2772), (2122, 2878), (1975, 2885)], 3.0, 4.1, '#e8e4d8', '#55595d')
    dom('susedia zlty dom', [(2065, 2985), (2262, 2970), (2264, 3062), (2070, 3078)], 5.4, 9.0, '#e8dc9c', '#3f4145'); dom('susedia pristresok', [(1920, 2992), (2022, 2990), (2022, 3102), (1928, 3102)], 3.9, 4.2, '#ecebe6', '#e8e8e4', 'flat', win=BEZ)
    dom('susedia cerveny dom', [(2570, 3095), (2662, 3095), (2672, 3250), (2578, 3255)], 4.6, 8.4, '#ede6d6', '#a9402f', over=.5); g = GB()
    for id_, h, w_, r_ in (('54510964', 4.2, '#e9e4d8', '#a5583f'), ('54510975', 6, '#e9e4d8', '#6f6a66'), ('333237084', 5.4, '#e9e4d8', '#a5503c'), ('781360733', 5.6, '#e9e4d8', '#7d7f84'), ('781360734', 4.2, '#ecebe6', '#a5503c'), ('781360738', 4.2, '#e6d9b8', '#a5583f'),
                           ('781360743', 5, '#e9e4d8', '#6f6a66'), ('1332592637', 16, '#e4ded0', '#7d7f84')): poly(id_, h, w_, r_)
    # ------------------------------------------------ haly a dvor severne od kempu
    PLST = ROOF('#a9bccb'); ETER = ROOF('#9a9389'); ETERT = ROOF('#7a6f62'); BEZ_ST = WALL('#cdbb92'); SVST = WALL('#dcd8cb'); BIST = WALL('#eeece6'); TYRK = plain('foto tyrkys vrata', '#5aa3a8', .5, .1)
    W = lambda p, z: (*P(p), z)
    def stred(a_, b_, t=.5): return (a_[0] + (b_[0] - a_[0]) * t, a_[1] + (b_[1] - a_[1]) * t)
    A0, A1, B1, B0 = (1836, 1083), (2009, 628), (2126, 658), (1939, 1131); z = .75                                # západná hala: modrosivá plechová sedlová strecha
    H0, H1 = stred(A0, B0), stred(A1, B1); hranol([A0, B0, B1, A1], z, 5.5, SVST, PLST, False)
    for a_, b_ in ((A0, B0), (A1, B1)): g.quad([W(a_, z + 5.5), W(b_, z + 5.5), W(stred(a_, b_), z + 6.85)], SVST)
    for a_, b_ in ((A0, A1), (B0, B1)): v = .5 if a_ == B0 else -.5; g.quad([W((a_[0] + v * 6, a_[1] + 4), z + 5.5), W((b_[0] + v * 6, b_[1] - 4), z + 5.5), W((H1[0], H1[1] - 4), z + 6.95), W((H0[0], H0[1] + 4), z + 6.95)], PLST)
    q = [B0, (1994, 1150), (2178, 678), B1]; hranol(q, z, [5.0, 4.1, 4.1, 5.0], BEZ_ST, ETERT)                    # nižšia prístavba s béžovou stenou a tyrkysovými vrátami
    g.quad([W(p, z + h) for p, h in zip(posun(q, 1.03), (5.12, 4.18, 4.18, 5.12))], ETERT); E0, E1 = (1994, 1150), (2178, 678)
    for t, w_, h in ((.1, 3.4, 3.2), (.27, 3.4, 3.2), (.45, 3.4, 3.2), (.63, 3.4, 3.2)): p = P(stred(E0, E1, t)); an = math.atan2(P(E1)[1] - P(E0)[1], P(E1)[0] - P(E0)[0]); g.box(p, w_, .14, z - .1, z + h, an, TYRK); g.box(p, .06, .18, z, z + h, an, ANTR)
    b = next(b for b in CTX if b['id'] == 'osm54511058'); hranol(b['pts'], .9, 4.9, SVST, PLST, False); fc = g.bm.faces.new([g.bm.verts.new(W(p, 5.85)) for p in b['pts']]); fc.material_index = g.mi(ROOF('#a3b0b9'))
    S0, SK, SH, S1 = (2386, 907), (2469, 897), (2475, 925), (2605, 912); N0, NK, NH, N1 = (2302, 234), (2384, 224), (2384, 222), (2504, 205); z = .6      # východná hala: na západe nižšia hnedá strecha, pri schode hrebeň a svetlosivý spád k ceste
    hranol([SH, S1, N1, NH], z, [6.4, 4.2, 4.2, 6.4], BIST, ETER, False); hranol([S0, SK, NK, N0], z, [2.7, 4.1, 4.1, 2.7], BIST, ETER, False); W2 = lambda a_, b_, t: stred(a_, b_, t)
    for q, hh, m in (((S0, SK, NK, N0), (2.7, 4.1, 4.1, 2.7), ETERT), ((SH, W2(SH, S1, .46), W2(NH, N1, .46), NH), (6.4, 5.39, 5.39, 6.4), ROOF('#8f8a82')), ((W2(SH, S1, .46), S1, N1, W2(NH, N1, .46)), (5.39, 4.2, 4.2, 5.39), ROOF('#b4b3ae'))):
        g.quad([W((p[0], p[1] + (3 if k < 2 else -3)), z + h + .08) for k, (p, h) in enumerate(zip(q, hh))], m)
    okna((2596, 913), (2530, 919), 1.4, 2, 2.0, 1.4, '#8b9297', z); okna(N1, S1, 1.3, 14, 2.2, 1.3, '#8b9297', z)
    p = Vector(P((2545, 918))); g.cyl(TR((p.x, p.y - .04, z + 4.0)) @ Matrix.Rotation(math.radians(90), 4, 'X'), .32, .32, .08, 20, ANTR)                              # okrúhly vetrák v štíte
    hranol([(2380, 911), (2467, 901), (2471, 940), (2386, 951)], .6, 3.5, BIST, ROOF('#a9bac4')); hranol([(2475, 926), (2521, 922), (2525, 957), (2475, 961)], .6, 2.7, BIST, ROOF('#b4c6d0'))
    # dvor: modré plechové búdy s hrdzavou strechou, biela búda, maringotka, karavan, prístrešky
    MP = ROOF('#2f5f9c'); HRDZ = ROOF('#86634a'); HRDZ2 = ROOF('#6a5648'); SIVA_S = ROOF('#62625f'); BPL = ROOF('#e4e4de'); CERV = plain('foto cervene vrata', '#8d2a28', .5, .2); MODRE = plain('foto modre vrata', '#2c5da0', .5, .2)
    def buda(q, zz, st, r):                                                                                       # zz = výšky rohov
        z = min(z_at(*P(p)) for p in q) - .05; hranol(q, z, zz, st, r); g.quad([W(p, z + h + .07) for p, h in zip(posun(q, 1.07), zz)], r); return z
    buda([(2388, 1081), (2431, 1081), (2431, 1164), (2388, 1164)], [3.35, 2.9, 2.9, 3.35], MP, HRDZ); buda([(2352, 1079), (2387, 1080), (2387, 1166), (2352, 1166)], [2.9, 3.3, 3.3, 2.9], MP, SIVA_S); buda([(2433, 1092), (2460, 1088), (2454, 1142), (2433, 1146)], [2.1, 1.8, 1.8, 2.1], MP, SIVA_S)
    buda([(2590, 1090), (2630, 1088), (2637, 1142), (2605, 1150)], [2.35, 2.2, 2.2, 2.35], MP, HRDZ); buda([(2656, 1091), (2711, 1086), (2715, 1130), (2661, 1138)], [2.15, 2.15, 2.15, 2.15], MP, BPL); buda([(2638, 1152), (2675, 1140), (2684, 1176), (2640, 1184)], [2.3, 1.9, 1.9, 2.3], HRDZ2, ROOF('#5a3a34'))
    for k in (-1, 1): g.quad([W((2656, 1091), 3.35), W((2711, 1086), 3.35), W((2713, 1108), 3.75), W((2658, 1115), 3.75)] if k < 0 else [W((2661, 1138), 3.35), W((2715, 1130), 3.35), W((2713, 1108), 3.75), W((2658, 1115), 3.75)], BPL)
    for q, h in (([(2636, 950), (2689, 948), (2689, 1011), (2639, 1014)], 2.15), ([(2633, 717), (2672, 713), (2689, 939), (2661, 941)], 2.2)):
        z = z_at(*P(stred(q[0], q[2]))) - .05; g.quad([W(p, z + h) for p in q], ROOF('#a3b4bf') if h < 2.18 else ROOF('#8a8780')); g.quad([W(p, z + h + .08) for p in q], ROOF('#a3b4bf') if h < 2.18 else ROOF('#8a8780'))
        for p in (*q, stred(q[0], q[3]), stred(q[1], q[2])): g.box(P(p), .1, .1, z, z + h, 0, HRDZ2)
    ZELM = pbr('foto maringotka', 'plech-strecha', 1.2, color='#3d6a47', keep=.15, box=True, vary=.1); c = P((2541, 1041)); an = math.radians(6); z = z_at(*c); B = TR((c[0], c[1], z)) @ RZ(an)       # zelená maringotka
    g.mat_box(B @ TR((0, 0, 1.75)) @ BX(6.3, 2.5, 2.1), ZELM); g.cyl(B @ TR((0, 0, 2.72)) @ Matrix.Rotation(math.radians(90), 4, 'Y') @ BX(.3, 1.02, 1), 1.27, 1.27, 6.5, 24, HRDZ)
    for x_ in (-1.9, -.1, 1.7): g.mat_box(B @ TR((x_, 0, 3.05)) @ BX(.9, .8, .12), BPL)
    for x_ in (-2.2, 2.2):
        for y_ in (-1.05, 1.05): g.cyl(B @ TR((x_, y_, .42)) @ Matrix.Rotation(math.radians(90), 4, 'X'), .42, .42, .2, 18, CIERNA)
    c = P((2636, 1230)); an = math.atan2(*reversed([a_ - b_ for a_, b_ in zip(P((2661, 1221)), P((2611, 1238)))])); B = TR((c[0], c[1], 0)) @ RZ(an)                                                   # odstavený biely karavan v rohu za dreveným plotom
    g.mat_box(B @ TR((0, 0, 1.5)) @ BX(5.3, 2.2, 1.95), PLAST); g.mat_box(B @ TR((2.67, 0, 1.75)) @ BX(.04, 1.6, .55), GLASS); g.mat_box(B @ TR((.3, -1.11, 1.75)) @ BX(1.1, .04, .55), GLASS); g.mat_box(B @ TR((-1.2, 0, 2.52)) @ BX(.5, .5, .1), SEDA)
    for y_ in (-1, 1): g.cyl(B @ TR((0, y_, .33)) @ Matrix.Rotation(math.radians(90), 4, 'X'), .33, .33, .18, 18, CIERNA)
    PLD = [WOOD('#8c7a60'), WOOD('#7b6a52')]                                                                      # zvislé dosky medzi lúkou a dvorom karavanu, drôtený plot a zelená plachta
    for a_, b_ in (((2707, 1253), (2592, 1262)),):
        a_, b_ = Vector(P(a_)), Vector(P(b_)); d_ = b_ - a_; an = math.atan2(d_.y, d_.x)
        for k in range(int(d_.length / .13)): g.box(a_ + d_ * ((k + .5) * .13 / d_.length), .115, .025, .02, 1.85 + rd.uniform(-.09, .06), an, PLD[k % 2])
    a_, b_ = Vector(P((2592, 1262))), Vector(P((2584, 1200))); d_ = b_ - a_; an = math.atan2(d_.y, d_.x)
    for k in range(4): g.box(a_ + d_ * k / 3, .07, .07, 0, 2.0, an, HRDZ2)
    for zz in (.3, 1.1, 1.9): g.box((a_ + b_) / 2, d_.length, .01, zz, zz + .012, an, BIELA)
    g.box(a_ + d_ * .84, d_.length * .32, .02, .1, 1.85, an, plain('foto zelena plachta', '#1f5a45', .6))
    # konštrukcia fóliovníka: hrdzavočervené oblúky bez plachty (B/13, B/14)
    OBL = plain('foto hrdzave obluky', '#8b4034', .6, .3); F0, F1, F2, F3 = (2122, 1074), (2256, 1067), (2270, 1167), (2133, 1194); z = z_at(*P((2195, 1125))); lem = {}
    for k in range(8):
        a_, b_ = Vector(P(stred(F0, F1, k / 7))), Vector(P(stred(F3, F2, k / 7))); bod = [(*(a_ + (b_ - a_) * t), z + h) for t, h in ((0, 0), (.0, 2.2), (.08, 3.1), (.25, 3.95), (.5, 4.4), (.75, 3.95), (.92, 3.1), (1, 2.2), (1, 0))]; tube(bod, .035, OBL, 8)
        for i in (1, 3, 4, 5, 7): lem.setdefault(i, []).append(bod[i])
    for v in lem.values(): tube([v[0], v[-1]], .025, OBL, 8)
    for p, w_, h, an, m in (((2118, 1111), 2.4, 2.0, 1.2, CERV), ((2134, 1107), 2.8, .8, .6, MODRE), ((2200, 1057), 1.9, 2.3, 1.25, CERV), ((2232, 1054), 2.2, 2.2, .2, MODRE)): g.box(P(p), w_, .12, z, z + h, an, m)
    g.obj('susedia sever', C_PHOTO)
    # vjazd do kempu od ulice Odborárska: lievik asfaltu podľa mapy používateľa (žltá čiara, 14. 12. 2026) a ortofota, ulica po hlavnú cestu. Do 22. 12. 2026 cesta
    # v kempe končila pri bráne trávnikom (prechod medzi trávou kempu a ortofotom ulicu na okraji rozmazal).
    g = GB(); ASFU = pbr('foto asfalt ulica', 'strk', 1.0, color='#8c8a86', keep=.05, vary=.14, vary_scale=.12)
    v = [g.bm.verts.new((*P(p), .11)) for p in ((1900, 2690), (2080, 2666), (2200, 2636), (2280, 2606), (2345, 2592), (2380, 2578), (2394, 2555), (2393, 2520), (2378, 2490), (2350, 2448), (2416, 2440), (2431, 2466), (2447, 2490), (2475, 2517), (2500, 2527), (2560, 2517), (2612, 2497), (2720, 2452),
                                                 (2800, 2424), (2905, 2392), (2905, 2432), (2800, 2466), (2740, 2490), (2640, 2534), (2560, 2568), (2500, 2608), (2440, 2632), (2400, 2655), (2340, 2678), (2280, 2692), (2200, 2712), (2080, 2734), (1900, 2745))]
    f = g.bm.faces.new(v); f.normal_update(); (f.normal.z < 0 and f.normal_flip()); f.material_index = g.mi(ASFU)
    OB = [Vector(P(p)) for p in ((2416, 2440), (2431, 2466), (2447, 2490), (2475, 2517), (2500, 2527), (2560, 2517))]                    # obrubník trávnika s múrikom (A/01)
    for a_, b_ in zip(OB, OB[1:]): d_ = b_ - a_; g.box((a_ + b_) / 2, d_.length + .08, .14, -.1, .22, math.atan2(d_.y, d_.x), BETON)
    g.obj('vjazd od ulice', C_PHOTO)
    # múr pozdĺž cesty severne od dvora (dk/012)
    g = GB(); R_ = [(1060, 2707), (1000, 2700), (900, 2687), (750, 2666), (600, 2645), (450, 2624), (300, 2604)]
    for (y0, xa), (y1, xb) in zip(R_, R_[1:]):
        n = max(1, round(abs(y1 - y0) / 25))
        for k in range(n):
            a_, b_ = (Vector(P((xa + (xb - xa) * t, y0 + (y1 - y0) * t))) for t in (k / n, (k + 1) / n)); d_ = b_ - a_; an = math.atan2(d_.y, d_.x); z = z_at(a_.x + 2, a_.y); g.box((a_ + b_) / 2, d_.length, .1, z - 1.6, z + 1.9, an, MURIK); g.box(a_, .22, .22, z - 1.6, z + 2.0, an, MURIK)
    g.obj('mur pri ceste sever', C_PHOTO)

MURIK = pbr('foto murik', 'beton', 2.0, color='#cdc7b8', keep=.25, box=True, vary=.12)
def trstina():                                                 # stena z trstiny: jemné zvislé steblá, sivobéžová (B/33)
    m = plain('foto trstina', '#b9b4a8', .85); N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']; tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (55, 55, .7)
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Detail'].default_value = 3; cr = N.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position = .3; e[0].color = (*lin('#8f887a'), 1); e[1].position = .68; e[1].color = (*lin('#d2ccbe'), 1)
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .01
    L.new(tc.outputs['Object'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], nz.inputs['Vector']); L.new(nz.outputs['Fac'], cr.inputs['Fac']); L.new(cr.outputs['Color'], b.inputs['Base Color']); L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal']); return m
TRST = trstina()
susedia()
print('[foto] susedia a cesta %.0f s' % (time.time() - T0))
