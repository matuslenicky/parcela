# Camping Lekno: zem, cesty, jazero, pláž a okolie. postav(K, R, O) = objekty 'teren zem', 'teren hladina', 'teren ciary', 'teren les …' v kolekcii 'teren'.
# Zem je jedna sieť (Delaunay, hustá len pri brehu), všetko ostatné robí materiál z máp out/masky (masky.py). vyska(x, y) = výška terénu.
# trava_farba(K, nt, vektor) = farba trávnika v danom bode sveta: použi ju aj na steblá, aby prechod do trávy nebol vidno.
import math, os, subprocess, shutil, sys, time
import numpy as np
import bpy
import masky as MA
from masky import vyska, od_brehu, od_plaze, od_pevnych, ss
from mathutils import Vector
C_ = {'svieza': '#4d6830', 'sucha': '#8f8653', 'datelina': '#3e5d30', 'hlina': '#77674a', 'hrabanka': '#5d4b34', 'piesok': '#b79d6e', 'mokry': '#7d6b49', 'strk': '#9c906a', 'asfalt': '#5b594f', 'dlazba': '#958d80', 'obrubnik': '#a5a096', 'guma': '#94503a', 'kurt': '#2f5a7a', 'beton': '#9c998f'}

def masky_hotove():
    """Mapy vyrába obyčajný Python (Blender nemá Pillow); ak sú staré, zavolá ho."""
    if MA.hotove(): return
    ex = shutil.which('python') or 'python'; r = subprocess.run([ex, os.path.join(MA.TU, 'masky.py')], capture_output=True, text=True, encoding='utf-8', errors='replace', env={k: v for k, v in os.environ.items() if not k.startswith('PYTHON')})
    if r.returncode: raise RuntimeError('masky.py: ' + r.stderr[-1500:])

# ---------------------------------------------------------------- uzly
def _obr(K, nt, meno, uv, cs='Non-Color', ext='EXTEND', alfa=False):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = K.load_img(meno if os.path.isabs(meno) else os.path.join(MA.CIEL, meno), cs); t.extension = ext; nt.links.new(uv, t.inputs['Vector'])
    if alfa: t.image.alpha_mode = 'CHANNEL_PACKED'
    return t
def _mapuj(nt, v, sc, loc=(0, 0, 0), rot=0.0):
    m = nt.nodes.new('ShaderNodeMapping'); m.inputs['Scale'].default_value = (sc,) * 3 if not hasattr(sc, '__len__') else sc; m.inputs['Location'].default_value = loc; m.inputs['Rotation'].default_value = (0, 0, rot); nt.links.new(v, m.inputs['Vector']); return m.outputs[0]
def _rgb(nt, c): s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(c, s.inputs[0]); return s.outputs[0], s.outputs[1], s.outputs[2]
def _uvk(nt, v): return _mapuj(nt, v, (1 / MA.ROZ, 1 / MA.ROZ, 0), (-MA.X0 / MA.ROZ, (MA.ROZ - MA.Y1) / MA.ROZ, 0))
def _uvo(nt, v): return _mapuj(nt, v, (1 / MA.FROZ, 1 / MA.FROZ, 0), (-MA.FX0 / MA.FROZ, (MA.FROZ - MA.FY1) / MA.FROZ, 0))
def _vzd(K, nt, s, rs=MA.RS): return K.mat_op(nt, 'MULTIPLY_ADD', s, 2 * rs, -rs)            # hodnota mapy -> metre
def _norm(K, nt, t, sila):                                                                     # normálová mapa na vodorovnej zemi: priamo v súradniciach sveta (sieť nemá UV, dotyčnicová by nerobila nič)
    n = nt.nodes.new('ShaderNodeNormalMap'); n.space = 'WORLD'; n.inputs['Strength'].default_value = sila; nt.links.new(t.outputs['Color'], n.inputs['Color']); return n.outputs[0]
def _hrb(nt, h, dist, sila=1.0, nrm=None):
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Distance'].default_value = dist; b.inputs['Strength'].default_value = sila; nt.links.new(h, b.inputs['Height'])
    if nrm is not None: nt.links.new(nrm, b.inputs['Normal'])
    return b.outputs[0]
def _priemer(K, folder, farba, keep):                                                          # násobok, ktorý posunie priemer textúry na danú farbu
    f = K.tex_set(folder)[0]; mean = K.img_mean(K.load_img(f)); t = K.lin(farba); return [(1 - keep) * t[i] / max(1e-4, mean[i]) + keep for i in range(3)]
def trava_farba(K, nt, v, okolie=None, blizko=True):
    """Farba trávnika v bode sveta v (zásuvka vektora). Vráti (farba, hlina 0..1, hrabanka 0..1)."""
    L = K.lin; o = okolie or _obr(K, nt, 'okolie.png', _uvo(nt, v), alfa=True); t2 = K.mix(nt, 'MULTIPLY', 1.0, o.outputs['Color'], (2, 2, 2))
    if not blizko: return K.mix(nt, 'MULTIPLY', 1.0, K.mix(nt, 'MIX', .22, L(C_['svieza']), L(C_['sucha'])), t2), None, None
    uv = _uvk(nt, v); t = _obr(K, nt, 'trava.png', uv, alfa=True); su, da, hl = _rgb(nt, t.outputs['Color']); j = _obr(K, nt, 'jas.png', uv)
    c = K.mix(nt, 'MIX', K.mat_op(nt, 'MULTIPLY', su, .78), L(C_['svieza']), L(C_['sucha'])); c = K.mix(nt, 'MIX', K.mat_op(nt, 'MULTIPLY', da, .6), c, L(C_['datelina']))
    jj = K.rozsah(nt, j.outputs['Color'], .2, .8, .42, 1.58); c = K.mix(nt, 'MULTIPLY', 1.0, c, jj); return K.mix(nt, 'MULTIPLY', 1.0, c, t2), hl, t.outputs['Alpha']

def _mixs(nt, f, a, b): m = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(f, m.inputs[0]); nt.links.new(a, m.inputs[1]); nt.links.new(b, m.inputs[2]); return m.outputs[0]
def _dif(nt, c, n=None):
    d = nt.nodes.new('ShaderNodeBsdfDiffuse'); nt.links.new(c, d.inputs['Color'])
    if n is not None: nt.links.new(n, d.inputs['Normal'])
    return d.outputs[0]
def _prin(nt, c, r, n=None, spec=.35):
    p = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(c, p.inputs['Base Color']); p.inputs['Specular IOR Level'].default_value = spec
    if isinstance(r, bpy.types.NodeSocket): nt.links.new(r, p.inputs['Roughness'])
    else: p.inputs['Roughness'].default_value = r
    if n is not None: nt.links.new(n, p.inputs['Normal'])
    return p.outputs[0]
def _zaklad(meno):
    m = bpy.data.materials.new(meno); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); tc = nt.nodes.new('ShaderNodeNewGeometry'); return m, nt, tc.outputs['Position'], o.inputs['Surface']
def _travnik(K, nt, V, farba, hlina, hrab, breh):
    """Tráva zblízka: dve rôzne natočené dlaždice, aby sa neopakovali, na ňu holá zem, hrabanka a mokrý okraj brehu."""
    O_, L = K.mat_op, K.lin; ft, fn, _, fa = K.tex_set('trava'); u1, u2 = _mapuj(nt, V, 1 / 2.3, rot=.6), _mapuj(nt, V, 1 / 3.7, (.37, .11, 0), 2.2)
    a, b = _obr(K, nt, ft, u1, 'sRGB', 'REPEAT'), _obr(K, nt, ft, u2, 'sRGB', 'REPEAT'); f = K.rozsah(nt, K.sum_(nt, V, .55, 2), .42, .58, 0, 1); mean = K.img_mean(a.image); tx = K.mix(nt, 'MIX', f, a.outputs['Color'], b.outputs['Color']); tx = K.mix(nt, 'MULTIPLY', 1.0, tx, [1 / max(1e-4, q) for q in mean]); bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(tx, bw.inputs[0])
    det = K.mix(nt, 'MIX', .45, bw.outputs[0], tx); c = K.mix(nt, 'MULTIPLY', 1.0, farba, det); jem = K.sum_(nt, V, 9.0, 3, .65)
    if hlina is not None:
        zr = K.mix(nt, 'MULTIPLY', 1.0, L(C_['hlina']), K.rozsah(nt, jem, .3, .7, .72, 1.25)); fh = K.rozsah(nt, O_(nt, 'MULTIPLY_ADD', jem, .6, O_(nt, 'SUBTRACT', hlina, .3)), .3, .75, 0, .85); c = K.mix(nt, 'MIX', fh, c, zr)
        ih = K.sum_(nt, V, 2.1, 4, .62); hr = K.mix(nt, 'MIX', K.rozsah(nt, jem, .34, .66, 0, 1), L('#443c28'), L('#7b6d4c')); fl = K.rozsah(nt, O_(nt, 'MULTIPLY_ADD', ih, 1.5, O_(nt, 'SUBTRACT', hrab, .98)), .18, .56, 0, .66); c = K.mix(nt, 'MIX', O_(nt, 'MULTIPLY', fl, K.rozsah(nt, hrab, .04, .2, 0, 1)), c, hr)
    if breh is not None:                                                                       # d = metre od vody: mokrá hlina len miestami, inde tráva visí až nad vodu (tmavší pás pri vode je v mapách)
        e = O_(nt, 'ADD', O_(nt, 'ADD', breh, O_(nt, 'MULTIPLY_ADD', jem, .9, -.45)), O_(nt, 'MULTIPLY_ADD', K.sum_(nt, V, .3, 2), 2.0, -.85)); e = O_(nt, 'ADD', e, K.rozsah(nt, K.sum_(nt, V, .06, 2), .42, .56, 0, 1.5)); zm = K.mix(nt, 'MULTIPLY', 1.0, L('#4b4132'), K.rozsah(nt, jem, .3, .7, .6, 1.3)); c = K.mix(nt, 'MIX', K.rozsah(nt, e, .25, .75, .95, 0), c, zm)
    return _dif(nt, c, _norm(K, nt, _obr(K, nt, fn, u1, 'Non-Color', 'REPEAT'), .9))
def _tehly(K, nt, u):
    """Dlažba bez opakovania: každá tehla ukáže inú tehlu z fotky. u = súradnice v dlaždiciach; mriežka 10 × 20 je odmeraná z pavement_03. Vráti (súradnice, náhodné číslo tehly)."""
    O_, N = K.mat_op, nt.nodes; s = N.new('ShaderNodeSeparateXYZ'); nt.links.new(u, s.inputs[0]); r = O_(nt, 'FLOOR', O_(nt, 'MULTIPLY_ADD', s.outputs[1], 20.0, -.317)); par = O_(nt, 'FLOORED_MODULO', r, 2.0); c = O_(nt, 'FLOOR', O_(nt, 'ADD', O_(nt, 'MULTIPLY_ADD', s.outputs[0], 10.0, -.853), O_(nt, 'MULTIPLY', par, .548)))
    x = N.new('ShaderNodeCombineXYZ'); nt.links.new(c, x.inputs[0]); nt.links.new(r, x.inputs[1]); w = N.new('ShaderNodeTexWhiteNoise'); w.noise_dimensions = '2D'; nt.links.new(x.outputs[0], w.inputs['Vector']); a, b, d = _rgb(nt, w.outputs['Color']); q = lambda h: O_(nt, 'DIVIDE', O_(nt, 'FLOOR', O_(nt, 'MULTIPLY', h, 9.999)), 10.0)
    y = N.new('ShaderNodeCombineXYZ'); nt.links.new(O_(nt, 'ADD', s.outputs[0], q(a)), y.inputs[0]); nt.links.new(O_(nt, 'ADD', s.outputs[1], q(b)), y.inputs[1]); return y.outputs[0], d
def zem_kemp(K, R):
    m, nt, V, von = _zaklad('teren kemp'); O_, L = K.mat_op, K.lin; ro = lambda s, a, b, c, d: K.rozsah(nt, s, a, b, c, d); uv = _uvk(nt, V)
    s1, s2 = _obr(K, nt, 'sdf1.png', uv, alfa=True), _obr(K, nt, 'sdf2.png', uv, alfa=True); q1, q2 = _rgb(nt, s1.outputs['Color']), _rgb(nt, s2.outputs['Color'])
    dS, dA, dD, dP = [_vzd(K, nt, q) for q in (*q1, s1.outputs['Alpha'])]; dN, dT = _vzd(K, nt, q2[1]), _vzd(K, nt, q2[2])
    A = nt.nodes.new('ShaderNodeAttribute'); A.attribute_name = 'breh'; breh = A.outputs['Fac']
    nA, nB = K.sum_(nt, V, 1.5, 3, .6), K.sum_(nt, V, 11.0, 3, .65); hr = lambda k: O_(nt, 'MULTIPLY', O_(nt, 'ADD', O_(nt, 'SUBTRACT', nA, .5), O_(nt, 'MULTIPLY_ADD', nB, .45, -.225)), k)      # roztrhaný okraj, metre
    okr = lambda d, k, w=.03: K.rozsah(nt, O_(nt, 'ADD', d, hr(k)) if k else d, -w, w, 1, 0)
    c, hl, hb = trava_farba(K, nt, V); S = _travnik(K, nt, V, c, hl, hb, breh)
    # piesok: jemné zrno, vlny a stopy, mokrý pás pri vode, tenká čiara naplavenín
    st = nt.nodes.new('ShaderNodeTexVoronoi'); st.feature = 'SMOOTH_F1'; st.inputs['Scale'].default_value = 2.6; st.inputs['Smoothness'].default_value = .5; nt.links.new(K.mix(nt, 'ADD', .22, V, K.sum_(nt, V, 1.7, 2)), st.inputs['Vector']); jam = ro(st.outputs['Distance'], .05, .34, 0, 1); chod = ro(K.sum_(nt, V, .16, 2), .36, .56, .35, 1)
    ps = K.mix(nt, 'MULTIPLY', 1.0, L(C_['piesok']), ro(nB, .25, .75, .84, 1.12)); ps = K.mix(nt, 'MULTIPLY', 1.0, ps, ro(K.sum_(nt, V, .3, 5, .62), .3, .7, .78, 1.14)); ps = K.mix(nt, 'MULTIPLY', O_(nt, 'MULTIPLY', chod, .8), ps, ro(jam, 0, 1, .70, 1.06))
    e = O_(nt, 'ADD', breh, O_(nt, 'MULTIPLY_ADD', K.sum_(nt, V, .35, 3), 2.4, -1.2)); mok = ro(e, .9, 2.0, 1, 0); ps = K.mix(nt, 'MIX', mok, ps, K.mix(nt, 'MULTIPLY', 1.0, L(C_['mokry']), ro(nB, .25, .75, .9, 1.08)))
    nap = O_(nt, 'MULTIPLY', O_(nt, 'MULTIPLY', ro(O_(nt, 'ABSOLUTE', O_(nt, 'SUBTRACT', e, 2.35)), .02, .22, 1, 0), ro(nB, .5, .62, 0, 1)), .75); ps = K.mix(nt, 'MIX', nap, ps, L('#5a4630'))
    vys = O_(nt, 'ADD', O_(nt, 'MULTIPLY', O_(nt, 'MULTIPLY_ADD', jam, chod, O_(nt, 'MULTIPLY', nA, 1.4)), O_(nt, 'SUBTRACT', 1.0, mok)), O_(nt, 'MULTIPLY', nB, .25)); S = _mixs(nt, okr(dP, 1.5), S, _prin(nt, ps, ro(mok, 0, 1, .95, .38), _hrb(nt, vys, .07, .9), .3))
    # štrk: ubité koľaje, tráva v strede a po okraji
    ff, fn, _, fa = K.tex_set('strk'); u, u2 = _mapuj(nt, V, 1 / 1.7, rot=.3), _mapuj(nt, V, 1 / 2.7, (.31, .17, 0), 1.9); fS = ro(K.sum_(nt, V, .8, 2), .44, .56, 0, 1); dve = lambda f, cs: K.mix(nt, 'MIX', fS, _obr(K, nt, f, u, cs, 'REPEAT').outputs['Color'], _obr(K, nt, f, u2, cs, 'REPEAT').outputs['Color']); hb_ = O_(nt, 'MULTIPLY', dS, -1.0); kol = ro(O_(nt, 'ABSOLUTE', O_(nt, 'SUBTRACT', hb_, O_(nt, 'MULTIPLY_ADD', nA, .3, 1.28))), .16, .5, 1, 0)
    gs = K.mix(nt, 'MULTIPLY', 1.0, dve(ff, 'sRGB'), _priemer(K, 'strk', C_['strk'], .06)); gs = K.mix(nt, 'MULTIPLY', .85, gs, dve(fa, 'Non-Color')); gs = K.mix(nt, 'MULTIPLY', 1.0, gs, ro(K.sum_(nt, V, .3, 5, .6), .3, .7, .78, 1.1)); gs = K.mix(nt, 'MULTIPLY', 1.0, gs, ro(nB, .3, .7, .86, 1.1))
    gs = K.mix(nt, 'MIX', O_(nt, 'MULTIPLY', kol, ro(K.sum_(nt, V, .45, 2), .35, .65, .12, .42)), gs, K.mix(nt, 'MULTIPLY', 1.0, L('#aa9d7a'), ro(nB, .3, .7, .9, 1.06))); gs = K.mix(nt, 'MULTIPLY', 1.0, gs, ro(O_(nt, 'MAXIMUM', hb_, O_(nt, 'MULTIPLY', dN, -1.0)), 0, .5, .78, 1))
    stred = O_(nt, 'MULTIPLY', O_(nt, 'MULTIPLY', ro(hb_, 1.86, 2.12, 0, 1), ro(hb_, 2.42, 2.7, 1, 0)), ro(O_(nt, 'MULTIPLY_ADD', nB, .5, nA), .70, .80, 0, .95)); 
    # nájazdy: roztrhaný okraj, vyjazdené koľaje, medzi nimi a po kraji prerastá tráva; každý má iný odtieň
    kN = ro(O_(nt, 'ABSOLUTE', O_(nt, 'SUBTRACT', O_(nt, 'MULTIPLY', dN, -1.0), .6)), .2, .5, 1, 0); pre = ro(O_(nt, 'MULTIPLY_ADD', kN, -.26, O_(nt, 'MULTIPLY_ADD', nB, .55, nA)), .67, .83, 0, .92); gs = K.mix(nt, 'MIX', ro(dS, -.3, .5, 0, 1), gs, K.mix(nt, 'MULTIPLY', 1.0, gs, K.mix(nt, 'MIX', ro(K.sum_(nt, V, .13, 1), .36, .64, 0, 1), (.68, .67, .55), (.98, .98, .86))))
    mS = O_(nt, 'MAXIMUM', O_(nt, 'MULTIPLY', okr(dS, 1.0), O_(nt, 'SUBTRACT', 1.0, stred)), O_(nt, 'MULTIPLY', okr(dN, 1.6, .1), O_(nt, 'SUBTRACT', 1.0, pre))); S = _mixs(nt, mS, S, _dif(nt, gs, _norm(K, nt, _obr(K, nt, fn, u, 'Non-Color', 'REPEAT'), 1.0)))
    # dlažba (natočená podľa aleje) s obrubníkom
    ff, fn, fr, fa = K.tex_set('dlazba'); u, cis = _tehly(K, nt, _mapuj(nt, V, 1 / 2.4, rot=math.radians(-9 + 90))); hD = O_(nt, 'MULTIPLY', dD, -1.0); tD = _obr(K, nt, ff, u, 'sRGB', 'REPEAT')
    gd = K.mix(nt, 'MIX', .5, K.mix(nt, 'MULTIPLY', 1.0, tD.outputs['Color'], _priemer(K, 'dlazba', C_['dlazba'], .1)), L(C_['dlazba'])); gd = K.mix(nt, 'MULTIPLY', .9, gd, _obr(K, nt, fa, u, 'Non-Color', 'REPEAT').outputs['Color']); gd = K.mix(nt, 'MULTIPLY', 1.0, gd, ro(K.sum_(nt, V, .4, 4), .3, .7, .84, 1.08)); gd = K.mix(nt, 'MULTIPLY', 1.0, gd, ro(cis, 0, 1, .9, 1.08))
    ob = ro(hD, .11, .13, 1, 0); gd = K.mix(nt, 'MIX', ob, gd, K.mix(nt, 'MULTIPLY', 1.0, L(C_['obrubnik']), ro(nB, .3, .7, .85, 1.08))); gd = K.mix(nt, 'MULTIPLY', 1.0, gd, ro(O_(nt, 'ABSOLUTE', O_(nt, 'SUBTRACT', hD, .135)), .0, .02, .45, 1)); S = _mixs(nt, okr(dD, .1, .012), S, _prin(nt, gd, .8, _norm(K, nt, _obr(K, nt, fn, u, 'Non-Color', 'REPEAT'), .8), .3))
    # asfalt: svetlejšie koľaje, záplaty, špinavý kraj
    ff, fn, _, _ = K.tex_set('asfalt'); u = _mapuj(nt, V, 1 / 5.0, rot=.9); tA = _obr(K, nt, ff, u, 'sRGB', 'REPEAT'); hA = O_(nt, 'MULTIPLY', dA, -1.0); kA = ro(O_(nt, 'ABSOLUTE', O_(nt, 'SUBTRACT', hA, 1.35)), .15, .6, 1, 0)
    ga = K.mix(nt, 'MIX', ro(K.sum_(nt, V, .11, 2), .44, .60, .88, .1), K.mix(nt, 'MULTIPLY', 1.0, tA.outputs['Color'], _priemer(K, 'asfalt', C_['asfalt'], .1)), L(C_['asfalt'])); ga = K.mix(nt, 'MULTIPLY', 1.0, ga, ro(K.sum_(nt, V, .12, 5, .6), .3, .7, .80, 1.14)); ga = K.mix(nt, 'MULTIPLY', 1.0, ga, ro(kA, 0, 1, 1, 1.14)); ga = K.mix(nt, 'MULTIPLY', 1.0, ga, ro(nB, .3, .7, .92, 1.07))
    ga = K.mix(nt, 'MIX', O_(nt, 'MULTIPLY', ro(hA, .02, .55, 1, 0), ro(nA, .38, .62, .15, .85)), ga, L('#8f846f')); S = _mixs(nt, okr(dA, .55, .015), S, _prin(nt, ga, .82, _norm(K, nt, _obr(K, nt, fn, u, 'Non-Color', 'REPEAT'), .9), .35))
    # guma, kurt, betón: farba podľa polohy (tri obdĺžniky ďaleko od seba)
    sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(V, sp.inputs[0]); X = sp.outputs[0]; pg = K.mix(nt, 'MIX', O_(nt, 'GREATER_THAN', X, -10.0), L(C_['beton']), K.mix(nt, 'MIX', O_(nt, 'GREATER_THAN', X, 29.6), L(C_['guma']), L(C_['kurt'])))
    pg = K.mix(nt, 'MULTIPLY', 1.0, pg, ro(K.sum_(nt, V, .5, 5, .6), .3, .7, .82, 1.1)); pg = K.mix(nt, 'MULTIPLY', 1.0, pg, ro(K.sum_(nt, V, 60, 2), .3, .7, .82, 1.16)); lem = ro(O_(nt, 'MULTIPLY', dT, -1.0), .09, .11, 1, 0); pg = K.mix(nt, 'MIX', lem, pg, L('#a9a59c')); S = _mixs(nt, okr(dT, 0, .012), S, _prin(nt, pg, .85, _hrb(nt, nB, .004), .3))
    nt.links.new(S, von); return m
def zem_okolie(K):
    """Lúky a zem pod lesom: na kosených lúkach pásy 2,8 m v smere poľa (mapa polia), na nekosených trsy; všade drobná štruktúra 0,3 až 3 m."""
    m, nt, V, von = _zaklad('teren okolie'); O_, L = K.mat_op, K.lin; ro = lambda s, a, b, c, d: K.rozsah(nt, s, a, b, c, d); uv = _uvo(nt, V); o, p = _obr(K, nt, 'okolie.png', uv, alfa=True), _obr(K, nt, 'polia.png', uv, alfa=True); c, _, _ = trava_farba(K, nt, V, o, False); A = nt.nodes.new('ShaderNodeAttribute'); A.attribute_name = 'breh'
    cs, sn, sila = _rgb(nt, p.outputs['Color']); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(V, sp.inputs[0]); os_ = lambda q: O_(nt, 'MULTIPLY_ADD', q, 2.0, -1.0); u = O_(nt, 'MULTIPLY_ADD', sp.outputs[0], os_(cs), O_(nt, 'MULTIPLY', sp.outputs[1], os_(sn))); jem, str_ = K.sum_(nt, V, 1.7, 5, .68), K.sum_(nt, V, .36, 3, .6)
    uu = O_(nt, 'ADD', O_(nt, 'DIVIDE', u, 2.8), O_(nt, 'ADD', O_(nt, 'MULTIPLY_ADD', K.sum_(nt, V, .045, 2), .7, -.35), O_(nt, 'MULTIPLY_ADD', jem, .5, -.25))); pas = ro(O_(nt, 'PINGPONG', uu, 1.0), .34, .66, 0, 1); w = nt.nodes.new('ShaderNodeTexWhiteNoise'); w.noise_dimensions = '1D'; nt.links.new(O_(nt, 'FLOOR', O_(nt, 'ADD', uu, .5)), w.inputs['W'])
    kos = K.mix(nt, 'MULTIPLY', 1.0, c, K.mix(nt, 'MIX', pas, (.84, .87, .82), (1.15, 1.12, 1.16))); kos = K.mix(nt, 'MULTIPLY', 1.0, kos, ro(w.outputs['Value'], 0, 1, .93, 1.07)); riad = O_(nt, 'MULTIPLY', ro(O_(nt, 'ABSOLUTE', O_(nt, 'SUBTRACT', O_(nt, 'FRACT', uu), .5)), .1, .02, 0, .5), ro(str_, .45, .62, 0, 1)); kos = K.mix(nt, 'MIX', riad, kos, K.mix(nt, 'MULTIPLY', 1.0, L('#8f8a55'), (1.0, 1.0, 1.0)))
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = .95; nt.links.new(K.mix(nt, 'ADD', .6, V, K.sum_(nt, V, .8, 2)), vo.inputs['Vector']); nek = K.mix(nt, 'MULTIPLY', 1.0, c, ro(vo.outputs['Distance'], .08, .75, 1.16, .74)); nek = K.mix(nt, 'MULTIPLY', 1.0, nek, ro(str_, .32, .68, .80, 1.18)); nek = K.mix(nt, 'MIX', ro(K.sum_(nt, V, .75, 4, .66), .54, .72, 0, .38), nek, K.mix(nt, 'MULTIPLY', 1.0, L(C_['sucha']), ro(jem, .3, .7, .6, 1.0)))
    stred = nt.nodes.new('ShaderNodeVectorMath'); stred.operation = 'ABSOLUTE'; nt.links.new(_mapuj(nt, V, 1, (-MA.X0 - MA.ROZ / 2, MA.ROZ / 2 - MA.Y1, 0)), stred.inputs[0]); q = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(stred.outputs[0], q.inputs[0]); von_ = ro(O_(nt, 'MAXIMUM', q.outputs[0], q.outputs[1]), MA.ROZ / 2, MA.ROZ / 2 + 40, 0, 1)      # pri mape kempu ešte len čistý trávnik
    c = K.mix(nt, 'MIX', von_, c, K.mix(nt, 'MIX', sila, nek, kos)); c = K.mix(nt, 'MULTIPLY', 1.0, c, ro(jem, .32, .68, .70, 1.28)); S = _travnik(K, nt, V, c, None, None, A.outputs['Fac'])
    # cesty: asfaltka a poľná cesta s dvomi koľajami, medzi nimi tráva
    d, da = _vzd(K, nt, o.outputs['Alpha'], MA.RS2), _vzd(K, nt, p.outputs['Alpha'], MA.RS2); n = K.sum_(nt, V, 1.5, 3, .6); asf = ro(da, .1, .5, 1, 0); kr = K.mix(nt, 'MIX', asf, L(C_['strk']), L(C_['asfalt'])); kr = K.mix(nt, 'MULTIPLY', 1.0, kr, ro(K.sum_(nt, V, .3, 5, .65), .3, .7, .8, 1.12)); kr = K.mix(nt, 'MULTIPLY', 1.0, kr, ro(jem, .3, .7, .88, 1.1))
    okr = O_(nt, 'ADD', d, O_(nt, 'MULTIPLY', O_(nt, 'SUBTRACT', n, .5), K.mix(nt, 'MIX', asf, (1.5, 1.5, 1.5), (.35, .35, .35)))); mk = O_(nt, 'MULTIPLY', ro(okr, -.08, .08, 1, 0), O_(nt, 'SUBTRACT', 1.0, O_(nt, 'MULTIPLY', O_(nt, 'MULTIPLY', ro(d, -1.12, -.82, 1, 0), O_(nt, 'SUBTRACT', 1.0, asf)), ro(n, .34, .56, .2, .92))))
    nt.links.new(_mixs(nt, mk, S, _dif(nt, kr)), von); return m
def voda(K):
    """Nepriehľadná hladina: farba podľa hĺbky (pri pláži a v zátoke široký prechod piesok, tyrkysová, modrozelená), dve mierky vĺn v smere vetra, tíšina pri brehu, čeriny viditeľné zhora ako jemné pásy."""
    m, nt, V, von = _zaklad('teren voda'); O_, L = K.mat_op, K.lin; ro = lambda s, a, b, c, d: K.rozsah(nt, s, a, b, c, d); at = lambda n: (lambda a: (setattr(a, 'attribute_name', n), a.outputs['Fac'])[1])(nt.nodes.new('ShaderNodeAttribute')); h, pl = at('hlbka'), at('plaz')
    dno = K.sum_(nt, V, .45, 5, .62); hh = O_(nt, 'MULTIPLY_ADD', O_(nt, 'SUBTRACT', dno, .5), O_(nt, 'MINIMUM', O_(nt, 'MULTIPLY', h, 1.3), 1.5), h); hh = O_(nt, 'MULTIPLY', hh, ro(K.sum_(nt, V, .035, 3, .55), .32, .68, .72, 1.32)); x = O_(nt, 'POWER', O_(nt, 'DIVIDE', O_(nt, 'MAXIMUM', hh, 0.0), 12.0), .5)
    def rampa(st):
        r = nt.nodes.new('ShaderNodeValToRGB'); cr = r.color_ramp; nt.links.new(x, r.inputs[0])
        while len(cr.elements) < len(st): cr.elements.new(.5)
        for el, (d, f) in zip(cr.elements, st): el.position = math.sqrt(d / 12); el.color = (*L(f), 1)
        return r.outputs[0]
    c = K.mix(nt, 'MIX', pl, rampa(VODA['breh']), rampa(VODA['plaz'])); vie = _mapuj(nt, V, (1, 1, 1), rot=math.radians(-28)); tis = ro(h, .05, 1.6, .25, 1); cer = ro(K.sum_(nt, _mapuj(nt, vie, (.010, .034, 1)), 1.0, 2, .6), .38, .62, .3, 1.15); pru = K.sum_(nt, _mapuj(nt, vie, (.022, .075, 1)), 1.0, 3, .55)
    v1 = K.sum_(nt, _mapuj(nt, vie, (.55, 1.25, 1)), 1.0, 3, .55); v2 = K.sum_(nt, _mapuj(nt, vie, (2.4, 4.6, 1)), 1.0, 2, .5); vl = O_(nt, 'MULTIPLY', O_(nt, 'ADD', v1, O_(nt, 'MULTIPLY', v2, .3)), O_(nt, 'MULTIPLY', tis, cer))
    c = K.mix(nt, 'MULTIPLY', 1.0, c, ro(O_(nt, 'MULTIPLY_ADD', cer, .12, pru), .42, .78, .92, 1.09)); c = K.mix(nt, 'MULTIPLY', tis, c, ro(v1, .3, .7, .86, 1.14))      # čerenie: pásy a vlnky ako jemný rozdiel jasu, nie biele fľaky
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5; c = K.mix(nt, 'MULTIPLY', 1.0, c, ro(lw.outputs['Facing'], .46, .76, 1, .42))      # z výšky očí nevidno na dno: menej farby plytčiny, viac odrazu
    p = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(c, p.inputs['Base Color']); p.inputs['IOR'].default_value = 1.333; nt.links.new(ro(cer, .3, 1.15, .03, .09), p.inputs['Roughness']); nt.links.new(_hrb(nt, vl, .16, 1.0), p.inputs['Normal']); nt.links.new(p.outputs[0], von); return m
VODA = {'breh': [(0, '#403d29'), (.3, '#37422b'), (.9, '#294736'), (2.0, '#235045'), (4.0, '#1c4b48'), (9.0, '#174142')], 'plaz': [(0, '#8c7c56'), (.22, '#808463'), (.6, '#608672'), (1.4, '#3c7a70'), (3.4, '#25625f'), (9.0, '#174648')]}
def opar(K, materialy, od=350.0, dosah=9000.0, farba='#9fb6d2', sila=.62):
    """Vzdušný opar: za 350 m od kamery sa povrch s diaľkou mieša so svetlom oblohy. Svietivosť sa nevzorkuje, okolie teda neosvetľuje."""
    for m in materialy:
        if m is None or m.get('opar') or not m.node_tree: continue
        nt = m.node_tree; v = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.inputs['Surface'].is_linked), None)
        if v is None: continue
        s = v.inputs['Surface'].links[0].from_socket; cd = nt.nodes.new('ShaderNodeCameraData'); f = K.mat_op(nt, 'SUBTRACT', 1.0, K.mat_op(nt, 'EXPONENT', K.mat_op(nt, 'MULTIPLY', K.mat_op(nt, 'MAXIMUM', K.mat_op(nt, 'SUBTRACT', cd.outputs['View Distance'], od), 0.0), -1 / dosah)))
        e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*K.lin(farba), 1); e.inputs[1].default_value = sila; nt.links.new(_mixs(nt, f, s, e.outputs[0]), v.inputs['Surface']); m['opar'] = 1
        try: m.cycles.emission_sampling = 'NONE'
        except Exception as x: print('[foto] opar', m.name, x)

# ---------------------------------------------------------------- sieť
def body_siete(K, R):
    """Body Delaunayovej siete: rozstup rastie so vzdialenosťou od brehu a od kempu."""
    q = np.load(os.path.join(MA.CIEL, 'vysky.npz'))['DB']; rng = np.random.default_rng(11); P = []; db = lambda x, y: MA.bilin(q, (x - MA.FX0) / MA.G4, (MA.FY1 - y) / MA.G4); ox, oy = np.array(R['ostrov']).mean(0)
    for s in (.42, .84, 1.7, 3.4, 6.8, 13.6, 27.2):
        bx = (-205, 195, -165, 45) if s < 1 else (-240, 230, -200, 60) if s < 2 else (MA.FX0, MA.FX0 + MA.FROZ, MA.FY1 - MA.FROZ, MA.FY1); nx, ny = int((bx[1] - bx[0]) / s), int((bx[3] - bx[2]) / (s * .866)); i, j = np.meshgrid(np.arange(nx), np.arange(ny)); x = (bx[0] + (i + .5 * (j % 2) + .25) * s).ravel(); y = (bx[2] + (j + .5) * s * .866).ravel(); x = x + rng.uniform(-.22, .22, len(x)) * s; y = y + rng.uniform(-.22, .22, len(x)) * s
        d = np.minimum(np.abs(db(x, y)), np.abs(np.hypot((x - ox) / 1.05, y - oy) - 8.7)); mimo = np.maximum(np.maximum(-205 - x, x - 195), np.maximum(np.maximum(-165 - y, y - 45), 0)); h = np.clip(.42 + .13 * np.maximum(d - 3.4, 0) + .035 * mimo, .42, 27.2)
        if s > 1: h = np.where(mimo > 0, np.maximum(h, 1.7 + .02 * mimo), h)
        ok = (h >= s) & (h < 2 * s) if s < 27 else h >= s; P.append(np.stack([x[ok], y[ok]], 1))
    return np.concatenate(P)
def siet(K, R):
    from mathutils.geometry import delaunay_2d_cdt
    P = body_siete(K, R); x0, y1, r = MA.X0, MA.Y1, MA.ROZ; vnutri = lambda p, e: (p[:, 0] > x0 - e) & (p[:, 0] < x0 + r + e) & (p[:, 1] < y1 + e) & (p[:, 1] > y1 - r - e); hr = np.minimum(np.minimum(np.abs(P[:, 0] - x0), np.abs(P[:, 0] - x0 - r)), np.minimum(np.abs(P[:, 1] - y1), np.abs(P[:, 1] - y1 + r))); P = P[~((hr < 1.2) & vnutri(P, 1.3))]
    E = []; X = [P]; n = len(P)                                                                 # povinné hrany: okraj mapy kempu (dva materiály) a bazény (diery v zemi)
    def okruh(pts):
        nonlocal n
        k = len(pts); E.extend((n + i, n + (i + 1) % k) for i in range(k)); X.append(np.array(pts, float)); n += k
    u = np.linspace(0, r, 121)[:-1]; okruh([(x0 + a, y1 - r) for a in u] + [(x0 + r, y1 - r + a) for a in u] + [(x0 + r - a, y1) for a in u] + [(x0, y1 - a) for a in u])
    for v in R['bazen'].values(): okruh(v)
    P = np.concatenate(X); V, _, F, *_ = delaunay_2d_cdt([Vector(p) for p in P], E, [], 0, 1e-5, False); V = np.array([v[:] for v in V]); F = np.array(F, np.int64); S = V[F].mean(1); a, b = V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]; F = np.where((a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0] < 0)[:, None], F[:, ::-1], F); ok = np.ones(len(F), bool)
    for v in R['bazen'].values(): ok &= MA.od_obrysu(S[:, 0], S[:, 1], [[tuple(p) for p in v]]) > 0
    F, S = F[ok], S[ok]; d = od_brehu(V[:, 0], V[:, 1]); p = od_plaze(V[:, 0], V[:, 1]); z = vyska(V[:, 0], V[:, 1], d, p)
    Q = np.c_[V, z][F]; nn = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]); ok = (np.abs(nn[:, 2]) >= .3 * np.linalg.norm(nn, axis=1)) | (np.hypot(S[:, 0], S[:, 1] + 154) < 1080); F, S = F[ok], S[ok]      # na kraji mapy výšky padajú do prázdna: bez zvislých trojuholníkov
    return V, F, S, d, p, z, vnutri(S, 0)
def _obj(K, meno, V, F, mats, mi, atr):
    pouz = np.unique(F); m = np.full(len(V), -1, np.int64); m[pouz] = np.arange(len(pouz)); me = bpy.data.meshes.new(meno); n = len(pouz); me.vertices.add(n); me.vertices.foreach_set('co', V[pouz].astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', m[F].astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 3, dtype=np.int32))
    for q in mats: me.materials.append(q)
    me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    for k, v in atr.items(): me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', v[pouz].astype(np.float32))
    me.update(calc_edges=True); o = bpy.data.objects.new(meno, me); K.kol('teren').objects.link(o); return o
def ciary(K, R):
    """Vodorovné značenie parkoviska: ošúchané čiary 4 mm nad asfaltom."""
    g = K.GB(); m, nt, b = K.novy('teren ciara'); tc = nt.nodes.new('ShaderNodeNewGeometry'); nt.links.new(K.mix(nt, 'MIX', K.rozsah(nt, K.sum_(nt, tc.outputs['Position'], 5, 4, .7), .38, .52, .75, 0), K.lin('#d9d8d2'), K.lin(C_['asfalt'])), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .8
    p = next(q for q in R['plochy'] if q['id'] == 'parkovisko')['pts']; a, bb, c = [np.array(p[i]) for i in (0, 1, 3)]; ex, ey = bb - a, c - a; L, H = np.hypot(*ex), np.hypot(*ey); ex, ey = ex / L, ey / H
    def pas(u0, u1, v0, v1): g.quad([(*(a + ex * u + ey * v), .004) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))], m)
    for i in range(int((L - 1) / 2.6) + 1): u = .7 + i * 2.6; pas(u - .06, u + .06, .25, 5.0); pas(u - .06, u + .06, H - 5.0, H - .25)
    g.obj('teren ciary', K.kol('teren'))
def les_body(R, O, n_max=52000):
    """Polohy stromov v okolí (n, 3): hustejšie pri kempe, na vzdialených kopcoch redšie a väčšie; nikdy v kempe ani na ceste."""
    q = np.load(os.path.join(MA.CIEL, 'vysky.npz')); rng = np.random.default_rng(17); out = []
    for s, r0, r1 in ((4.6, 0, 420), (7.2, 420, 760), (10.5, 760, 1500)):
        nx = int(MA.FROZ / s); i, j = np.meshgrid(np.arange(nx), np.arange(nx)); x = MA.FX0 + (i.ravel() + rng.uniform(0, 1, nx * nx)) * s; y = MA.FY1 - (j.ravel() + rng.uniform(0, 1, nx * nx)) * s; r = np.hypot(x, y + 40); g = lambda k: MA.bilin(q[k], (x - MA.FX0) / MA.G4, (MA.FY1 - y) / MA.G4)
        ok = (r >= r0) & (r < r1) & (g('LES') + rng.uniform(-.25, .1, len(x)) > 0) & (g('DB') > -2) & (g('CE') > 7) & (od_pevnych(x, y) > 9); i = np.nonzero(ok & (g('DB') < 9))[0]
        if len(i): ok[i] = od_brehu(x[i], y[i]) > rng.uniform(.9, 3.6, len(i))                 # koruny presahujú nad vodu, päta ostáva na suchu
        out.append(np.stack([x[ok], y[ok]], 1))
    P = np.concatenate(out); S = np.array([(t['x'], t['y'], t['r']) for t in O.get('stromy', [])], float).reshape(-1, 3)
    if len(S): bl = np.hypot(P[:, 0], P[:, 1]) < 330; d = np.full(len(P), 99.); d[bl] = (np.hypot(P[bl, 0, None] - S[:, 0], P[bl, 1, None] - S[:, 1]) - S[:, 2]).min(1); P = P[d > 1.6]
    if len(P) > n_max: r = np.hypot(P[:, 0], P[:, 1]); P = P[(r < 420) | (rng.random(len(P)) < n_max / len(P))]
    return np.column_stack([P, vyska(P[:, 0], P[:, 1])])
def _trstina(K, v):
    """Trs trstiny z diaľky: steblá s listami zo štvoruholníkov, z = 0 je hladina."""
    rg = np.random.default_rng(60 + v); g = K.GB(); m, s = K.latka('teren trstina', '#5d7236', .3), K.latka('teren trstina sucha', '#94835a', .25)
    for i in range(18):
        a, q, h, o = rg.uniform(0, 6.283), .62 * math.sqrt(rg.random()), rg.uniform(1.35, 2.3), rg.uniform(0, 3.142); x, y = q * math.cos(a), q * math.sin(a); nx, ny = rg.normal(.05, .1, 2); dx, dy = math.cos(o), math.sin(o); b = lambda t, w: [(x + nx * h * t - dx * w, y + ny * h * t - dy * w, h * t - .3), (x + nx * h * t + dx * w, y + ny * h * t + dy * w, h * t - .3)]; p0, p1, p2 = b(0, .022), b(.62, .03), b(1.12, .008); mm = s if rg.random() < .16 else m
        g.quad([*p0, p1[1], p1[0]], mm); g.quad([*p1, p2[1], p2[0]], mm)
        for k in range(3): t = rg.uniform(.4, .95); u = rg.uniform(0, 6.283); r = rg.uniform(.28, .5); cx, cy, cz = x + nx * h * t, y + ny * h * t, h * t - .3; ex, ey = math.cos(u), math.sin(u); g.quad([(cx - ey * .02, cy + ex * .02, cz), (cx + ex * r * .5 - ey * .035, cy + ey * r * .5 + ex * .035, cz + .16), (cx + ex * r, cy + ey * r, cz + .02), (cx + ex * r * .5 + ey * .035, cy + ey * r * .5 - ex * .035, cz + .13)], mm)
    return g.mesh('teren trstina %d' % v)
def _balvan(K, v):
    w, l, _ = K.tpl('ball', 2); rg = np.random.default_rng(80 + v); P = np.array(w) / np.linalg.norm(w, axis=1, keepdims=True)
    for _ in range(9): d = rg.normal(size=3); d /= np.linalg.norm(d); q = P @ d; P = P - np.maximum(0, q - rg.uniform(.45, .85))[:, None] * d * .95
    P = P * [1, rg.uniform(.7, .95), rg.uniform(.5, .75)]; g = K.GB(); m = K.KAMEN('#8d877b')
    for t in np.array(l).reshape(-1, 3): g.quad([tuple(P[i]) for i in t], m)
    return g.mesh('teren balvan %d' % v)
def pobrezie(K, R):
    """Breh mimo osadenia (to siaha 200 m na obe strany kempu): pásy trstiny, kríky, zhluky kameňov, kríky na medziach. Samé inštancie, pár desiatok trojuholníkov na kus."""
    c = K.kol('teren'); rg = np.random.default_rng(23); ob = lambda me: bpy.data.objects.new(me.name, me); J = np.array(MA.jazero(R)); d = np.roll(J, -1, 0) - J; L = np.hypot(*d.T); s = np.concatenate([[0], np.cumsum(L)]); t = np.arange(0, s[-1] - .1, .7); i = np.searchsorted(s, t, 'right') - 1; P = J[i] + d[i] * ((t - s[i]) / L[i])[:, None]; N = np.stack([d[i, 1], -d[i, 0]], 1) / L[i, None]
    if np.median(od_brehu(*(P + N * 2).T)) > 0: N = -N                                          # normála do vody
    von = ~((np.abs(P[:, 0]) < 198) & (P[:, 1] > -200)); P, N, t = P[von], N[von], t[von]; q = np.load(os.path.join(MA.CIEL, 'vysky.npz')); mp = lambda k, X: MA.bilin(q[k], (X[:, 0] - MA.FX0) / MA.G4, (MA.FY1 - X[:, 1]) / MA.G4); les = mp('LES', P - N * 6) > 0
    pas = np.sin(t / 10.3 + 1) + .8 * np.sin(t / 26 + 2.2) + .5 * np.sin(t / 5.1) - .35 * les; sir = np.clip((pas - .15) * 2.1, 0, 4.2); k = np.where(sir > 0, 1 + (sir / .8).astype(int), 0); j = np.repeat(np.arange(len(P)), k); e = rg.uniform(-.6, 1, len(j)) * sir[j]; X = P[j] + N[j] * e[:, None] + rg.normal(0, .3, (len(j), 2)); n1 = len(X)
    K.body('teren trstina', [ob(_trstina(K, v)) for v in range(4)], np.column_stack([X, np.full(n1, MA.HLADINA)]), c, rot=rg.uniform(0, 6.283, n1), sc=rg.uniform(.75, 1.15, n1), idx=rg.integers(0, 4, n1))
    zh = rg.random(len(P)) < .02; j = np.repeat(np.nonzero(zh)[0], rg.integers(3, 10, zh.sum())); X = P[j] + N[j] * rg.uniform(-.7, 1.5, (len(j), 1)) + rg.normal(0, 1.2, (len(j), 2)); n2 = len(X); K.body('teren balvany', [ob(_balvan(K, v)) for v in range(4)], np.column_stack([X, np.full(n2, MA.HLADINA + .02)]), c, rot=rg.uniform(0, 6.283, n2), sc=.16 + .75 * rg.random(n2) ** 2.2, idx=rg.integers(0, 4, n2))
    i = np.nonzero(rg.random(len(P)) < np.where(les, .26, .10))[0]; X = P[i] - N[i] * rg.uniform(-.3, 2.6, (len(i), 1)); r = rg.uniform(1.0, 2.7, len(i)); M = np.load(os.path.join(MA.CIEL, 'medze.npz'))['M'].astype(float); M = M[(mp('LES', M) < -.05) & (mp('DB', M) > 9) & (mp('CE', M) > 8) & (od_pevnych(M[:, 0], M[:, 1]) > 16) & (np.hypot(M[:, 0], M[:, 1]) < 1000)]; X = np.concatenate([X, M]); r = np.concatenate([r, rg.uniform(.7, 2.1, len(M))]); n3 = len(X)
    try: import stromy; dr = [d_ for d_ in ('buk', 'javor', 'lipa', 'breza')]; Z = [ob(stromy.prototyp(K, d_, int(d_ == 'lipa'), 'les')) for d_ in dr]; H0 = np.array([stromy.ROZMER[d_][0] for d_ in dr]); R0 = np.array([stromy.ROZMER[d_][1] for d_ in dr])      # krík = malý lesný strom zapustený do zeme
    except Exception as x: print('[foto] kríky na brehu nie sú:', x); return
    a = rg.integers(0, 4, n3); h = r * rg.uniform(1.3, 1.9, n3); K.body('teren kriky', Z, np.column_stack([X, vyska(X[:, 0], X[:, 1]) - .32 * h]), c, rot=rg.uniform(0, 6.283, n3), idx=a, mierka3=np.stack([r / R0[a], r / R0[a], 1.35 * h / H0[a]], 1)); print('[foto] breh: trstina %d, kamene %d, kríky %d (medze %d)' % (n1, n2, n3, len(M)))
def les_nahrada(K, P, c, seed=0):
    rng = np.random.default_rng(seed); zd = []
    for i, (f, r) in enumerate((('#2c3f26', 2.3), ('#3f5a2c', 3.2), ('#35502a', 2.9))):
        g = K.GB(); m = K.plain('nahradny strom %d' % i, f, .95, 0, .1); b = g.bm; import bmesh
        if i == 0:
            for k in range(4): g.cyl(K.TR((0, 0, 4 + k * 3.6)), r * (1 - k * .22), .15, 5.5, 9, m)
        else:
            for k in range(7): a = k * 2.4; g.ball(K.TR((math.cos(a) * r * .45, math.sin(a) * r * .45, 6 + k * 1.1)), r * .62, m, 1)
        zd.append(g.obj('nahradny strom %d' % i, K.kol('zdroje', True)))
    K.body('teren les nahrada', zd, P, c, rot=rng.uniform(0, 6.28, len(P)), sc=rng.uniform(.75, 1.3, len(P)), idx=rng.choice(3, len(P), p=(.5, .25, .25)))
def postav(K, R, O, les=True):
    masky_hotove(); t = time.time(); V, F, S, d, p, z, kemp = siet(K, R); W = np.column_stack([V, z]); _obj(K, 'teren zem', W, F, [zem_kemp(K, R), zem_okolie(K)], ~kemp, {'breh': d}); print('[foto] siet zeme %d troj., %.0f s' % (len(F), time.time() - t))
    fv = (d[F].min(1) < .9) & ~((d[F].min(1) > 0) & (z[F].min(1) > MA.HLADINA + .3)); H = W.copy(); H[:, 2] = MA.HLADINA; _obj(K, 'teren hladina', H, F[fv], [voda(K)], np.zeros(fv.sum()), {'hlbka': np.maximum(MA.HLADINA - z, 0), 'plaz': np.maximum(1 - ss(p, 6, 48), .8 * (1 - ss(np.hypot((V[:, 0] + 118) / 58, (V[:, 1] + 92) / 44), .55, 1.3)))}); ciary(K, R); S = O.get('stromy', [])
    if S:                                                                                      # okrajové stromy stoja už na svahu; modul stromy číta s['z']
        for s, h in zip(S, vyska(np.array([s['x'] for s in S]), np.array([s['y'] for s in S]))): s.setdefault('z', round(float(h), 3))
    if les:
        P = les_body(R, O); print('[foto] les %d stromov' % len(P))
        try: import stromy; stromy.les(K, P, K.kol('teren'), 5)
        except Exception as e: print('[foto] stromy.les zatiaľ nie je (%s), náhradné stromy' % e); les_nahrada(K, P, K.kol('teren'), 5)
        pobrezie(K, R)
    opar(K, {m.name: m for o in K.kol('teren').objects for z in [o, *(getattr(bpy.data.collections.get(o.name + ' zdroj'), 'objects', None) or ())] if z.type == 'MESH' for m in z.data.materials if m}.values())
    print('[foto] teren %.0f s' % (time.time() - t))
