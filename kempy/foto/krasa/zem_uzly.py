# Materiály zeme kempu Pullmann (uzly pre Cycles): asfalt, štrk, dlažba, piesok, okruhliaky, bazén, rieka, potok, trávnik a steblá. Vzor je kemp Lekno (stavebnica/teren.py).
# Načítava sa ako modul cez zm_modul() v materialy.py; nič nekreslí samo.
import math
import bpy
import kniznica as K
import zem_masky as ZMA
O_, L = K.mat_op, K.lin
C_ = {'strk': '#b9ae91', 'asfalt': '#7d7c78', 'dlazba': '#a5a097', 'obruba': '#b3afa5', 'piesok': '#cdbb92'}
OBR = {}                                                      # obrázky masiek: kemp, okolie, ton (naplní zem.py)

# ---------------------------------------------------------------- skratky
def obr(nt, im, uv, cs='Non-Color', ext='EXTEND'):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = K.load_img(im, cs) if isinstance(im, str) else im; t.extension = ext; nt.links.new(uv, t.inputs['Vector']); return t
def mapuj(nt, v, sc, loc=(0, 0, 0), rot=0.0):
    m = nt.nodes.new('ShaderNodeMapping'); m.inputs['Scale'].default_value = (sc,) * 3 if not hasattr(sc, '__len__') else sc; m.inputs['Location'].default_value = loc; m.inputs['Rotation'].default_value = (0, 0, rot); nt.links.new(v, m.inputs['Vector']); return m.outputs[0]
def rgb(nt, c): s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(c, s.inputs[0]); return s.outputs[0], s.outputs[1], s.outputs[2]
def xyz(nt, v): s = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(v, s.inputs[0]); return s.outputs[0], s.outputs[1], s.outputs[2]
def vek(nt, x=0.0, y=0.0, z=0.0):
    c = nt.nodes.new('ShaderNodeCombineXYZ')
    for i, v in enumerate((x, y, z)):
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, c.inputs[i])
        else: c.inputs[i].default_value = v
    return c.outputs[0]
def vm(nt, op, a, b=None, mier=None, hodnota=False):
    n = nt.nodes.new('ShaderNodeVectorMath'); n.operation = op
    for i, v in ((0, a), (1, b), (3, mier)):
        if v is None: continue
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, n.inputs[i])
        else: n.inputs[i].default_value = v
    return n.outputs[1 if hodnota else 0]
def hrb(nt, h, dist, sila=1.0, nrm=None):
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Distance'].default_value = dist; b.inputs['Strength'].default_value = sila; nt.links.new(h, b.inputs['Height'])
    if nrm is not None: nt.links.new(nrm, b.inputs['Normal'])
    return b.outputs[0]
def norm(nt, t, sila): n = nt.nodes.new('ShaderNodeNormalMap'); n.space = 'WORLD'; n.inputs['Strength'].default_value = sila; nt.links.new(t.outputs['Color'], n.inputs['Color']); return n.outputs[0]      # vodorovná zem: normály priamo vo svete
def priemer(folder, farba, keep): f = K.tex_set(folder)[0]; mean = K.img_mean(K.load_img(f)); t = L(farba); return [(1 - keep) * t[i] / max(1e-4, mean[i]) + keep for i in range(3)]
def mixs(nt, f, a, b): m = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(f, m.inputs[0]); nt.links.new(a, m.inputs[1]); nt.links.new(b, m.inputs[2]); return m.outputs[0]
def dif(nt, c, n=None):
    d = nt.nodes.new('ShaderNodeBsdfDiffuse'); nt.links.new(c, d.inputs['Color'])
    if n is not None: nt.links.new(n, d.inputs['Normal'])
    return d.outputs[0]
def prin(nt, c, r, n=None, spec=.35, ior=None):
    p = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(c, p.inputs['Base Color']); p.inputs['Specular IOR Level'].default_value = spec
    if ior: p.inputs['IOR'].default_value = ior
    if isinstance(r, bpy.types.NodeSocket): nt.links.new(r, p.inputs['Roughness'])
    else: p.inputs['Roughness'].default_value = r
    if n is not None: nt.links.new(n, p.inputs['Normal'])
    return p.outputs[0]
def atr(nt, meno, co='Fac'): a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = meno; return a.outputs[co]
def ocisti(m):                                                # prázdny strom uzlov existujúceho materiálu: (strom, poloha vo svete, vstup povrchu)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); g = nt.nodes.new('ShaderNodeNewGeometry'); return nt, g.outputs['Position'], o.inputs['Surface']
def novy(meno, stavba, *a, **k):                              # materiál, ktorý má Principled 'Principled BSDF' (časť scény ho podľa mena hľadá)
    m = bpy.data.materials.new(meno); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; g = nt.nodes.new('ShaderNodeNewGeometry'); c, r, n, sp = stavba(nt, g.outputs['Position'], *a, **k); nt.links.new(c, b.inputs['Base Color']); b.inputs['Specular IOR Level'].default_value = sp
    if isinstance(r, bpy.types.NodeSocket): nt.links.new(r, b.inputs['Roughness'])
    else: b.inputs['Roughness'].default_value = r
    if n is not None: nt.links.new(n, b.inputs['Normal'])
    return m
def nas(nt, c, f): return K.mix(nt, 'MULTIPLY', 1.0, c, f)

# ---------------------------------------------------------------- povrchy: (farba, drsnosť, normála, lesk)
def asfalt(nt, V, farba=C_['asfalt'], zrno=1.0):
    """Čistý asfalt bez prasklín a záplat: jemné kamienky, sotva viditeľné veľké škvrny."""
    ro = lambda s, *q: K.rozsah(nt, s, *q); v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 95; v.inputs['Randomness'].default_value = 1; nt.links.new(V, v.inputs['Vector']); z, _, _ = rgb(nt, v.outputs['Color'])
    c = nas(nt, L(farba), ro(z, 0, 1, 1 - .26 * zrno, 1 + .24 * zrno)); c = nas(nt, c, ro(K.sum_(nt, V, .13, 3, .6), .3, .7, .93, 1.06)); c = nas(nt, c, ro(K.sum_(nt, V, 2.1, 4, .62), .3, .7, .95, 1.045))
    return c, .86, hrb(nt, v.outputs['Distance'], .0035, .55 * zrno), .3
def strk(nt, V, farba=C_['strk'], jemny=1.0):
    """Svetlý vápencový štrk z fotografie: dve rôzne natočené dlaždice, aby sa neopakoval."""
    ro = lambda s, *q: K.rozsah(nt, s, *q); ff, fn, _, fa = K.tex_set('strk'); u, u2 = mapuj(nt, V, 1 / (1.5 * jemny), rot=.3), mapuj(nt, V, 1 / (2.3 * jemny), (.31, .17, 0), 1.9); f = ro(K.sum_(nt, V, .8, 2), .44, .56, 0, 1); dve = lambda q, cs: K.mix(nt, 'MIX', f, obr(nt, q, u, cs, 'REPEAT').outputs['Color'], obr(nt, q, u2, cs, 'REPEAT').outputs['Color'])
    c = nas(nt, dve(ff, 'sRGB'), priemer('strk', farba, .04)); c = K.mix(nt, 'MULTIPLY', .7, c, dve(fa, 'Non-Color')); c = nas(nt, c, ro(K.sum_(nt, V, .3, 5, .6), .3, .7, .88, 1.08)); c = nas(nt, c, ro(K.sum_(nt, V, 11, 3, .65), .3, .7, .92, 1.07))
    return c, .92, norm(nt, obr(nt, fn, u, 'Non-Color', 'REPEAT'), .9), .2
def kamienky(nt, V, farba='#d6d1c4', velkost=.022, rozptyl=.2):
    """Triedené okruhliaky alebo drť: každý kameň má svoj odtieň a oblý vrch."""
    ro = lambda s, *q: K.rozsah(nt, s, *q); v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 1 / velkost; nt.links.new(V, v.inputs['Vector']); z, z2, _ = rgb(nt, v.outputs['Color']); d = v.outputs['Distance']
    c = nas(nt, L(farba), ro(z, 0, 1, 1 - rozptyl, 1 + rozptyl * .5)); c = K.mix(nt, 'MIX', ro(z2, .72, 1, 0, .5), c, L('#a99f8c')); c = nas(nt, c, ro(d, .3, .85, 1.04, .5)); c = nas(nt, c, ro(K.sum_(nt, V, .5, 4, .6), .3, .7, .92, 1.05))
    return c, .8, hrb(nt, O_(nt, 'MULTIPLY', d, -1.0), velkost * .55, .8), .3
def piesok(nt, V, farba=C_['piesok']):
    """Prehrabaný piesok na hranie: mäkké jamky po nohách, jemné zrno."""
    ro = lambda s, *q: K.rozsah(nt, s, *q); st = nt.nodes.new('ShaderNodeTexVoronoi'); st.feature = 'SMOOTH_F1'; st.inputs['Scale'].default_value = 2.9; st.inputs['Smoothness'].default_value = .5; nt.links.new(K.mix(nt, 'ADD', .22, V, K.sum_(nt, V, 1.7, 2)), st.inputs['Vector']); jam = ro(st.outputs['Distance'], .05, .34, 0, 1); z = K.sum_(nt, V, 60, 2, .6)
    c = nas(nt, L(farba), ro(z, .25, .75, .9, 1.07)); c = nas(nt, c, ro(K.sum_(nt, V, .5, 4, .6), .3, .7, .92, 1.05)); c = nas(nt, c, ro(jam, 0, 1, .86, 1.03)); return c, .95, hrb(nt, O_(nt, 'MULTIPLY_ADD', z, .06, jam), .05, .8), .2
def dlazba(nt, U, farba=C_['dlazba'], vzor='tehla', obruba=None):
    """Zámková dlažba v súradniciach U (metre pozdĺž a naprieč): 'tehla' 24 × 16 cm na väzbu, 'platne' rady 20 cm s kusmi 20, 30 a 40 cm. obruba = podiel betónového lemu."""
    ro = lambda s, *q: K.rozsah(nt, s, *q); x, y, _ = xyz(nt, U); h = .16 if vzor == 'tehla' else .2; v = O_(nt, 'DIVIDE', y, h); r = O_(nt, 'FLOOR', v)
    def biely(a, b=0.0): w = nt.nodes.new('ShaderNodeTexWhiteNoise'); w.noise_dimensions = '2D'; nt.links.new(vek(nt, a, b), w.inputs['Vector']); return rgb(nt, w.outputs['Color'])
    if vzor == 'tehla': dl = .24; u = O_(nt, 'MULTIPLY_ADD', O_(nt, 'FLOORED_MODULO', r, 2.0), .5, O_(nt, 'DIVIDE', x, dl))
    else: q, q2, _ = biely(r, 3.3); dl = O_(nt, 'MULTIPLY_ADD', O_(nt, 'FLOOR', O_(nt, 'MULTIPLY', q, 2.999)), .1, .2); u = O_(nt, 'MULTIPLY_ADD', q2, 7.0, O_(nt, 'DIVIDE', x, dl))
    kraj = lambda f, d: O_(nt, 'MULTIPLY', O_(nt, 'MINIMUM', f, O_(nt, 'SUBTRACT', 1.0, f)), d); e = O_(nt, 'MINIMUM', kraj(O_(nt, 'FRACT', u), dl), kraj(O_(nt, 'FRACT', v), h)); sk = K.rozsah(nt, e, .0015, .0075, 0, 1, True); a, b, _ = biely(O_(nt, 'FLOOR', u), r); z = K.sum_(nt, U, 38, 3, .7)
    c = nas(nt, L(farba), ro(a, 0, 1, .87, 1.08)); c = K.mix(nt, 'MIX', ro(b, .7, 1, 0, .22), c, L('#8f8478')); c = nas(nt, c, ro(z, .3, .7, .93, 1.05)); c = nas(nt, c, ro(K.sum_(nt, U, .45, 4, .6), .3, .7, .93, 1.04)); c = nas(nt, c, ro(sk, 0, 1, .42, 1)); vy = O_(nt, 'MULTIPLY_ADD', z, .1, sk)
    if obruba is not None: lem = nas(nt, L(C_['obruba']), ro(z, .3, .7, .93, 1.05)); c = K.mix(nt, 'MIX', obruba, c, lem); vy = K.mix(nt, 'MIX', obruba, vy, z)
    return c, .8, hrb(nt, vy, .004, .7), .3

def kocky(nt, V, farba='#8b857b', velkost=.105):
    """Pás zo žulových kociek: štvorcové kusy, každý má svoj odtieň a oblý vrch, medzi nimi tmavá škára."""
    ro = lambda s, *q: K.rozsah(nt, s, *q); v = nt.nodes.new('ShaderNodeTexVoronoi'); v.distance = 'CHEBYCHEV'; v.inputs['Scale'].default_value = 1 / velkost; v.inputs['Randomness'].default_value = .28; nt.links.new(V, v.inputs['Vector']); z, z2, _ = rgb(nt, v.outputs['Color']); d = v.outputs['Distance']
    c = nas(nt, L(farba), ro(z, 0, 1, .78, 1.2)); c = K.mix(nt, 'MIX', ro(z2, .75, 1, 0, .45), c, L('#8a7d70')); c = nas(nt, c, ro(d, .36, .5, 1.03, .42)); return c, .8, hrb(nt, O_(nt, 'MULTIPLY', d, -1.0), .02, .7), .3
def obrubnik(nt, V, A):
    """Betónový obrubník: kusy po metri s jemnou škárou; A = (metre pozdĺž, metre naprieč, 1)."""
    ro = lambda s, *q: K.rozsah(nt, s, *q); x, _, _ = xyz(nt, A); w = nt.nodes.new('ShaderNodeTexWhiteNoise'); w.noise_dimensions = '1D'; nt.links.new(O_(nt, 'FLOOR', x), w.inputs['W']); f = O_(nt, 'FRACT', x); sk = ro(O_(nt, 'MINIMUM', f, O_(nt, 'SUBTRACT', 1.0, f)), .003, .010, .55, 1); z = K.sum_(nt, V, 40, 3, .7)
    c = nas(nt, L('#b4b0a5'), ro(w.outputs['Value'], 0, 1, .94, 1.05)); c = nas(nt, c, ro(z, .3, .7, .94, 1.05)); return nas(nt, c, sk), .82, hrb(nt, z, .002, .5), .3
# ---------------------------------------------------------------- trávnik
def uvk(nt, v): return mapuj(nt, v, (1 / ZMA.KROZ, 1 / ZMA.KROZ, 0), (-ZMA.KX0 / ZMA.KROZ, (ZMA.KROZ - ZMA.KY1) / ZMA.KROZ, 0))
def uvo(nt, v): return mapuj(nt, v, (1 / ZMA.OROZ, 1 / ZMA.OROZ, 0), (-ZMA.OX0 / ZMA.OROZ, (ZMA.OROZ - ZMA.OY1) / ZMA.OROZ, 0))
def trava_farba(nt, V):
    """Farba trávnika v bode sveta (tá istá pre zem aj pre steblá, preto medzi nimi nevidno hranicu) a podiel lúky."""
    t = obr(nt, OBR['ton'], uvo(nt, V)); return nas(nt, t.outputs['Color'], [2 * q for q in L(ZMA.SVIEZA)]), t.outputs['Alpha']
def travnik(nt, V):
    """Zem pod trávou: fotografia trávnika dáva len kresbu, farba je z mapy odtieňov; na lúke drobné kvety."""
    ro = lambda s, *q: K.rozsah(nt, s, *q); c, lk = trava_farba(nt, V); ft, fn, _, _ = K.tex_set('trava'); u1, u2 = mapuj(nt, V, 1 / 2.3, rot=.6), mapuj(nt, V, 1 / 3.7, (.37, .11, 0), 2.2); a, b = obr(nt, ft, u1, 'sRGB', 'REPEAT'), obr(nt, ft, u2, 'sRGB', 'REPEAT'); mean = K.img_mean(a.image)
    tx = K.mix(nt, 'MIX', ro(K.sum_(nt, V, .55, 2), .42, .58, 0, 1), a.outputs['Color'], b.outputs['Color']); tx = nas(nt, tx, [1 / max(1e-4, q) for q in mean]); bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(tx, bw.inputs[0]); c = nas(nt, c, K.mix(nt, 'MIX', .25, bw.outputs[0], tx)); jem = K.sum_(nt, V, 1.9, 5, .68); c = nas(nt, c, K.mix(nt, 'MIX', lk, ro(jem, .32, .68, .9, 1.1), ro(jem, .32, .68, .76, 1.24)))
    v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 3.6; nt.links.new(V, v.inputs['Vector']); p, q, _ = rgb(nt, v.outputs['Color']); kv = O_(nt, 'MULTIPLY', O_(nt, 'MULTIPLY', O_(nt, 'LESS_THAN', v.outputs['Distance'], .1), ro(O_(nt, 'ADD', p, O_(nt, 'MULTIPLY', K.sum_(nt, V, .11, 2), 1.5)), 1.27, 1.33, 0, 1)), lk)
    c = K.mix(nt, 'MIX', kv, c, K.mix(nt, 'MIX', O_(nt, 'GREATER_THAN', q, .55), L('#e9e7dc'), L('#e2c13a'))); return dif(nt, c, norm(nt, obr(nt, fn, u1, 'Non-Color', 'REPEAT'), .9))
def zem(m, mapa):
    """Celá zem jedným materiálom: trávnik a na ňom podľa mapy vzdialeností štrk s roztrhaným okrajom, dve koľaje so zeleným pásom, dlažba a asfalt. mapa = 'kemp' | 'okolie'."""
    nt, V, von = ocisti(m); ro = lambda s, *q: K.rozsah(nt, s, *q); s = obr(nt, OBR[mapa], (uvk if mapa == 'kemp' else uvo)(nt, V)); r_, g_, b_ = rgb(nt, s.outputs['Color']); d = lambda q: O_(nt, 'MULTIPLY_ADD', q, 4.0, -2.0); dG, dA, dD, dK = d(r_), d(g_), d(b_), O_(nt, 'MULTIPLY', s.outputs['Alpha'], 4.0)
    nA, nB = K.sum_(nt, V, 1.5, 3, .6), K.sum_(nt, V, 11.0, 3, .65); hr = O_(nt, 'ADD', O_(nt, 'SUBTRACT', nA, .5), O_(nt, 'MULTIPLY_ADD', nB, .5, -.25)); okr = lambda q, k, w=.03: ro(O_(nt, 'MULTIPLY_ADD', hr, k, q), -w, w, 1, 0); S = travnik(nt, V)
    sir = O_(nt, 'MULTIPLY_ADD', K.sum_(nt, V, .33, 2), .34, .19); kol = O_(nt, 'SUBTRACT', O_(nt, 'ABSOLUTE', O_(nt, 'SUBTRACT', dK, ZMA.ROZCHOD)), sir)
    if mapa == 'kemp' and ZMA.KON is not None:                # koniec koľají na voľnom státí: zužujú sa a po piatich metroch zmiznú v tráve
        X, Y, _ = xyz(nt, V); kol = O_(nt, 'MULTIPLY_ADD', O_(nt, 'MULTIPLY', ro(Y, ZMA.KON - 5.0, ZMA.KON - .4, 0, .8), O_(nt, 'MULTIPLY', O_(nt, 'LESS_THAN', O_(nt, 'ABSOLUTE', O_(nt, 'ADD', X, 24.4)), 4.0), O_(nt, 'LESS_THAN', Y, 0.0))), 1.0, kol)
    dS = O_(nt, 'MINIMUM', dG, kol)
    gs, rs, ns, ls = strk(nt, V); gs = nas(nt, gs, ro(O_(nt, 'MULTIPLY_ADD', hr, .5, dS), -.34, .02, 1.03, .86)); pre = O_(nt, 'MULTIPLY', ro(O_(nt, 'MULTIPLY_ADD', nB, .6, nA), .84, .94, 0, .7), ro(dS, -.4, -.05, .1, 1))      # pri okraji cez štrk miestami prerastá tráva
    S = mixs(nt, O_(nt, 'MULTIPLY', okr(dS, .5, .045), O_(nt, 'SUBTRACT', 1.0, pre)), S, dif(nt, gs, ns))
    c, r, n, l = dlazba(nt, mapuj(nt, V, 1, rot=math.radians(8)), vzor='tehla'); S = mixs(nt, okr(dD, .08, .012), S, prin(nt, c, r, n, l))
    if mapa == 'kemp':                                        # medzi asfaltom a štrkom či dlažbou leží v rovine pás kociek široký 28 cm
        c, r, n, l = kocky(nt, V); S = mixs(nt, O_(nt, 'MULTIPLY', ro(dA, .275, .29, 1, 0), ro(O_(nt, 'MINIMUM', dS, dD), .10, .2, 1, 0)), S, prin(nt, c, r, n, l))
    c, r, n, l = asfalt(nt, V); S = mixs(nt, okr(dA, .02, .01) if mapa == 'kemp' else okr(dA, .35, .03), S, prin(nt, c, r, n, l)); nt.links.new(S, von); return m
JAS = (2.12, 2.10, 2.40)                                      # steblá si samy tienia, preto svetlejšie než zem pod nimi
def stebla(meno='steblo travnik', jas=JAS, sucho=.25):
    m, nt, b = K.novy(meno); V = nt.nodes.new('ShaderNodeNewGeometry').outputs['Position']; t = atr(nt, 'ton'); c, _ = trava_farba(nt, V); c = nas(nt, c, K.mix(nt, 'MIX', t, [a * q for a, q in zip(jas, (.72, .8, .7))], [a * q for a, q in zip(jas, (1.32, 1.22, 1.3))])); c = K.mix(nt, 'MIX', K.rozsah(nt, t, .86, 1, 0, sucho), c, L('#a9ad66')); c = nas(nt, c, K.rozsah(nt, atr(nt, 'vys'), 0, 1, .72, 1.12))
    nt.links.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .55; b.inputs['Specular IOR Level'].default_value = .2; tl = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(nas(nt, c, (1.12, 1.15, .8)), tl.inputs[0]); ms = nt.nodes.new('ShaderNodeMixShader'); ms.inputs[0].default_value = .35; nt.links.new(b.outputs[0], ms.inputs[1]); nt.links.new(tl.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Surface']); return m

# ---------------------------------------------------------------- voda
def bazen(meno, hlbka, hrany=None, kruh=None, dno='#bfe3e8'):
    """Priezračná bazénová voda bez diery v zemi: lúč sa v materiáli zlomí na hladine a dopočíta sa, kam na dno alebo stenu dopadne. hrany = [(nx, ny, c)] vypuklého bazéna (n·p <= c), kruh = (x, y, r)."""
    m, nt, b = K.novy(meno); V = nt.nodes.new('ShaderNodeNewGeometry'); P, dnu = V.outputs['Position'], V.outputs['Incoming']; X, Y, _ = xyz(nt, P); M = lambda op, a, q=None, c=None: O_(nt, op, a, q, c)
    def nz(sc, det): t = nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = sc; t.inputs['Detail'].default_value = det; nt.links.new(P, t.inputs['Vector']); return vm(nt, 'SUBTRACT', t.outputs['Color'], (.5, .5, .5))
    wx, wy, _ = xyz(nt, vm(nt, 'ADD', vm(nt, 'SCALE', nz(1.1, 2), mier=.17), vm(nt, 'SCALE', nz(5.5, 2), mier=.11))); nor = vm(nt, 'NORMALIZE', vek(nt, wx, wy, 1.0)); tx, ty, tz = xyz(nt, vm(nt, 'REFRACT', vm(nt, 'SCALE', dnu, mier=-1.0), nor, 1 / 1.33)); tz = M('MAXIMUM', M('MULTIPLY', tz, -1.0), .3); sx, sy = M('DIVIDE', tx, tz), M('DIVIDE', ty, tz); k = None
    if kruh:
        cx, cy, R = kruh; px, py = M('SUBTRACT', X, cx), M('SUBTRACT', Y, cy); a = M('MAXIMUM', M('MULTIPLY_ADD', sx, sx, M('MULTIPLY', sy, sy)), 1e-4); q = M('MULTIPLY_ADD', px, sx, M('MULTIPLY', py, sy)); z = M('SUBTRACT', R * R, M('MULTIPLY_ADD', px, px, M('MULTIPLY', py, py))); k = M('DIVIDE', M('SUBTRACT', M('SQRT', M('MAXIMUM', M('MULTIPLY_ADD', q, q, M('MULTIPLY', a, z)), 0.0)), q), a)
    for nx, ny, c in hrany or []:
        t = M('DIVIDE', M('MAXIMUM', M('SUBTRACT', c, M('MULTIPLY_ADD', X, nx, M('MULTIPLY', Y, ny))), 0.0), M('MAXIMUM', M('MULTIPLY_ADD', sx, nx, M('MULTIPLY', sy, ny)), 1e-4)); k = t if k is None else M('MINIMUM', k, t)
    k = M('MINIMUM', k, hlbka); stena = M('LESS_THAN', k, hlbka - .004); HX, HY = M('MULTIPLY_ADD', sx, k, X), M('MULTIPLY_ADD', sy, k, Y); H = vek(nt, HX, HY, M('MULTIPLY', k, -1.0)); drah = M('MULTIPLY', k, M('SQRT', M('ADD', 1.0, M('MULTIPLY_ADD', sx, sx, M('MULTIPLY', sy, sy)))))
    lin_ = lambda q, a: K.rozsah(nt, M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('DIVIDE', q, a)), .5)), .47, .49, 0, 1); wn = nt.nodes.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'; nt.links.new(vm(nt, 'FLOOR', vm(nt, 'ADD', vm(nt, 'SCALE', H, mier=1 / .25), (.31, .37, .43))), wn.inputs['Vector']); col = K.mix(nt, 'MIX', wn.outputs['Value'], L(dno), L('#aed8e0'))
    skary = K.mix(nt, 'MIX', stena, M('MAXIMUM', lin_(HX, .25), lin_(HY, .25)), M('MAXIMUM', lin_(k, .25), lin_(M('ADD', HX, HY), .3))); col = K.mix(nt, 'MIX', M('MULTIPLY', skary, .5), col, L('#e6f3f3')); col = K.mix(nt, 'MIX', M('MULTIPLY', M('MULTIPLY', stena, M('LESS_THAN', k, .2)), .75), col, L('#3f93b4'))
    def tex(v, sc): t = nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = sc; nt.links.new(v, t.inputs['Vector']); return t.outputs['Color']
    HH = vm(nt, 'ADD', vm(nt, 'ADD', H, vm(nt, 'SCALE', tex(H, 1.4), mier=.55)), vm(nt, 'SCALE', tex(H, 4.5), mier=.16)); zos = K.rozsah(nt, K.sum_(nt, H, .42, 3, .6), .34, .66, .3, 1.25)
    for sc_, sil, hr_ in ((2.1, 1.0, .13), (4.3, .7, .2)):    # svetelná sieť zo zlomených vĺn
        vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = sc_; nt.links.new(HH, vo.inputs['Vector']); h = K.rozsah(nt, vo.outputs['Distance'], 0, hr_, 1, 0, True); col = nas(nt, col, M('MULTIPLY_ADD', M('MULTIPLY', M('MULTIPLY', h, h), zos), .42 * sil, .95))
    e = lambda q: M('EXPONENT', M('MULTIPLY', drah, -q)); col = nas(nt, col, vek(nt, e(.95), e(.22), e(.15))); col = K.mix(nt, 'MULTIPLY', M('MULTIPLY', stena, .35), col, (.55, .62, .66))
    nt.links.new(K.mix(nt, 'DARKEN', 1.0, col, (.93, .95, .95)), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .045; b.inputs['IOR'].default_value = 1.33; nt.links.new(nor, b.inputs['Normal']); return m
def rampa(nt, x, st):                                         # farba podľa vzdialenosti od brehu; st = [(metre, farba)], x = odmocnina z metrov / 60
    r = nt.nodes.new('ShaderNodeValToRGB'); cr = r.color_ramp; nt.links.new(x, r.inputs[0])
    while len(cr.elements) < len(st): cr.elements.new(.5)
    for el, (d, f) in zip(cr.elements, st): el.position = math.sqrt(d / 60); el.color = (*L(f), 1)
    return r.outputs[0]
RIEKA = [(0, '#6d6c49'), (.9, '#5d6a4a'), (2.6, '#456450'), (7, '#34605a'), (20, '#2b5a5e'), (60, '#28545d')]
def rieka(nt, V, d):
    """Váh: d = metre od brehu do vody. Pri brehu presvitá svetlé dno, ďalej modrozelená hĺbka; dve mierky vĺn, tíšiny a pásy vetra. Vráti shader."""
    ro = lambda s, *q: K.rozsah(nt, s, *q); tok = mapuj(nt, V, (1, 1, 1), rot=math.radians(-24)); dn = K.sum_(nt, V, .22, 4, .6); h = O_(nt, 'MULTIPLY', d, ro(dn, .3, .7, .55, 1.5)); x = O_(nt, 'POWER', O_(nt, 'DIVIDE', O_(nt, 'MAXIMUM', h, 0.0), 60.0), .5); c = rampa(nt, x, RIEKA); tis = ro(d, .3, 5, .2, 1)
    cer = ro(K.sum_(nt, mapuj(nt, tok, (.034, .009, 1)), 1.0, 3, .6), .36, .64, .22, 1.1); pru = K.sum_(nt, mapuj(nt, tok, (.06, .012, 1)), 1.0, 3, .55); v1 = K.sum_(nt, mapuj(nt, tok, (.75, .42, 1)), 1.0, 3, .55); v2 = K.sum_(nt, mapuj(nt, tok, (3.4, 2.0, 1)), 1.0, 2, .5); vl = O_(nt, 'MULTIPLY', O_(nt, 'MULTIPLY_ADD', v2, .3, v1), O_(nt, 'MULTIPLY', tis, cer))
    c = nas(nt, c, ro(O_(nt, 'MULTIPLY_ADD', cer, .12, pru), .42, .78, .88, 1.12)); c = K.mix(nt, 'MULTIPLY', tis, c, ro(v1, .3, .7, .88, 1.12)); lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5; c = nas(nt, c, ro(lw.outputs['Facing'], .5, .85, 1, .6)); hore = vek(nt, 0.0, 0.0, 1.0)
    return prin(nt, c, ro(cer, .3, 1.1, .04, .11), hrb(nt, vl, .15, .8, hore), .5, 1.333)
def potok(m):
    """Čistý potok: v strede zelenomodrá hĺbka, ku krajom presvitá kamienkové dno; vlnky v smere toku. Atribút 'tok' = (metre od osi, metre po prúde, 0)."""
    nt, V, von = ocisti(m); ro = lambda s, *q: K.rozsah(nt, s, *q); T = atr(nt, 'tok', 'Vector'); o, p, _ = xyz(nt, T); n = K.sum_(nt, V, .9, 3, .6); h = O_(nt, 'MULTIPLY_ADD', n, 1.1, O_(nt, 'SUBTRACT', O_(nt, 'ABSOLUTE', o), .55))
    v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 7.5; nt.links.new(V, v.inputs['Vector']); z, _, _ = rgb(nt, v.outputs['Color']); dno = nas(nt, K.mix(nt, 'MIX', z, L('#6f6a4c'), L('#99917a')), ro(v.outputs['Distance'], .2, .8, 1.08, .55)); c = K.mix(nt, 'MIX', ro(h, .55, 1.75, 0, .85), K.mix(nt, 'MIX', ro(n, .3, .7, 0, 1), L('#1f4440'), L('#2f5a4c')), nas(nt, dno, (.72, .9, .76)))
    vl = K.sum_(nt, vek(nt, O_(nt, 'MULTIPLY', o, 3.2), O_(nt, 'MULTIPLY', p, 1.1), 0.0), 1.0, 4, .6); nt.links.new(prin(nt, c, .05, hrb(nt, vl, .03, .7), .5, 1.333), von); return m
def daleko(m, shore, oblast):
    """Zem za okrajom podrobného terénu: polia a lúky v rovnakej zeleni ako pri kempe, na svahu tmavšia, a rieka s presnou brehovou čiarou shore(nt, y)."""
    nt, V, von = ocisti(m); ro = lambda s, *q: K.rozsah(nt, s, *q); X, Y, Z = xyz(nt, V); n1, n2, n3 = K.sum_(nt, V, .012, 5, .6), K.sum_(nt, V, .09, 5, .66), K.sum_(nt, V, .5, 4, .65); luk = K.mix(nt, 'MIX', ro(n1, .36, .64, 0, 1), L('#4b6430'), L('#687c3c')); luk = nas(nt, luk, ro(n2, .3, .7, .8, 1.2))
    v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = .0052; nt.links.new(K.mix(nt, 'ADD', 1.0, V, nas(nt, K.sum_(nt, V, .004, 2), (30, 30, 30))), v.inputs['Vector']); p, q, w = rgb(nt, v.outputs['Color']); u = O_(nt, 'MULTIPLY_ADD', X, O_(nt, 'COSINE', O_(nt, 'MULTIPLY', p, 6.283)), O_(nt, 'MULTIPLY', Y, O_(nt, 'SINE', O_(nt, 'MULTIPLY', p, 6.283)))); riad = ro(O_(nt, 'PINGPONG', O_(nt, 'DIVIDE', u, 9.0), 1.0), .3, .7, .93, 1.06)
    pole = K.mix(nt, 'MIX', ro(q, .35, .65, 0, 1), K.mix(nt, 'MIX', w, L('#577034'), L('#748443')), K.mix(nt, 'MIX', w, L('#8b9350'), L('#4a6632'))); pole = nas(nt, nas(nt, pole, riad), ro(n2, .3, .7, .9, 1.1)); ox, oy, oe = oblast; dl = O_(nt, 'MAXIMUM', O_(nt, 'ABSOLUTE', O_(nt, 'SUBTRACT', X, ox)), O_(nt, 'ABSOLUTE', O_(nt, 'SUBTRACT', Y, oy))); c = K.mix(nt, 'MIX', ro(O_(nt, 'MULTIPLY_ADD', n1, 260, dl), oe + 190, oe + 260, 0, 1), luk, pole)
    c = K.mix(nt, 'MIX', ro(Z, 6, 26, 0, .8), c, nas(nt, L('#40562c'), ro(n2, .3, .7, .75, 1.25))); c = nas(nt, c, ro(n3, .3, .7, .9, 1.1)); d = O_(nt, 'MULTIPLY', O_(nt, 'SUBTRACT', shore(nt, Y), O_(nt, 'MULTIPLY_ADD', K.sum_(nt, V, .03, 3, .6), 10.0, O_(nt, 'SUBTRACT', X, 5.0))), .917); sir = 262 * .917; dd = O_(nt, 'MINIMUM', d, O_(nt, 'SUBTRACT', sir, d))
    c = K.mix(nt, 'MIX', ro(dd, -9, 0, 0, .7), c, L(ZMA.BREH)); nt.links.new(mixs(nt, O_(nt, 'GREATER_THAN', dd, 0.0), dif(nt, c), rieka(nt, V, dd)), von); return m
