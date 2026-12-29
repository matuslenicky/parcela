# Opravy podkladov len pre fotorealistické zábery, podľa fotiek používateľa (A = 2026-11-21, B = 2026-11-21b) a dronu dron2.
# Vstup D (obsah camp.json) sa mení na mieste. Po overení na mieste treba to isté preniesť do make-camp.js, aby sedela aj webová prehliadka.
import json as _j, os as _o, math as _m
_b = {b['id']: b for b in D['buildings']}
# budovy
_b['b8'].update(eave=2.75, height=4.0); _b['b8']['style'].update(type='gable', roof='#c3cacd', wall='#4a6266', over=.45)      # sedlová strecha (12-46, 12-34, B/55)
_b['b8p']['style']['roof'] = '#4b4e50'
_b['b2r']['style']['win'] = {'every': 1.7, 'w': .9, 'h': .5, 'sill': 1.98, 'frame': '#6b6f73'}                                      # rad malých okien pod strechou (A/10, A/12)
_b['b3']['style'].update(wall='#7d6a5a', roof='#5d5650', win={'every': 99, 'w': 1, 'h': 1, 'sill': 1, 'frame': '#3a3d40'})                             # veľké okná sú v detaily.py
_b['b2']['style'].pop('clad', None); _b['b2']['style']['wall'] = '#e6e2d8'                                                          # svetlá omietka, drevo je len na verande (A/15, 12-34, 12-58)
_b['b1']['style']['wall'] = '#efeee9'                                                                                               # biele steny (B/41, B/57)
_b['b1']['style']['win']['bez'] = [[2260, 1600]]; _b['b4']['style']['win'] = {'every': 99}; _b['b4']['style']['door'] = '#1f2022'
# stromy: koruny nad potokom sú spojené, pri bufete veľký olivový strom, pri ubytovni dva (12-58)
for i in (9, 10, 11, 12, 13): D['trees'][i][2] = 78
D['trees'][17] = [2300, 1728, 50, 11, 'oliva']
D['trees'][12] = [2513, 2248, 34, 10, None, 10]                                                                                     # strom stojí vľavo od mostíka, pri kontajneroch žiadny nie je (laserový sken, ortofoto, B/50)
D['trees'] += [[2367, 1818, 36, 9], [2256, 1423, 32, 8], [2191, 1401, 26, 6]]
# komíny ubytovne sú dva
D['things'][160]['at'] = [2114, 1585]; D['things'][158]['at'] = [2072, 1495]; _zrus = [D['things'][157], D['things'][159]]
# kríky pri severnom oblúku: červená fotínia, tri krátke žlté rady naprieč, štyri červené pri workoute; za petangom štíhle tuje
D['shrubs'] = [s for s in D['shrubs'] if not (len(s) > 3 and s[3] == 'y') and not (2203 < s[0] < 2236 and 1225 < s[1] < 1312)]
D['shrubs'] += [[2429 + 63 * k / 8, 1492 - 7 * k / 8, 6, 'r'] for k in range(9)] + [[x, y, 5, 'r'] for x, y in ((2442, 1282), (2437, 1267), (2432, 1249), (2427, 1233))]
for (x0, y0), (x1, y1) in (((2416, 1494), (2391, 1424)), ((2476, 1454), (2467, 1394)), ((2543, 1440), (2538, 1390))): D['shrubs'] += [[x0 + (x1 - x0) * k / 7, y0 + (y1 - y0) * k / 7, 2.8, 'y'] for k in range(8)]
D.setdefault('columns', []).extend([x, y, 3.0] for x, y in ((2224, 1297), (2222, 1285), (2220, 1273), (2218, 1261), (2215, 1250), (2210, 1238)))
D['trees'][8] = [2395, 1985, 26, 9, 'breza']                                                                                        # v záhrade nie je červený strom, len brezy (A/12, B/49)
_b['b2r']['style']['roof'] = '#b5705c'                                                                                              # hnedočervená plechová škridla (B/43), z dronu lososová
D['things'][189]['ang'] = -18                                                                                                       # šmykľavka smeruje na sever (ortofoto, 12-58)
# pásy okruhliakov na lúke sú v lete prerastené trávou: užšie a prerušované (12-58)
_r = __import__('random').Random(6); _p = [s for s in D['strips'] if s.get('color')]
for s in (s for s in D['strips'] if not s.get('color')):
    (x0, y0), (x1, y1) = s['pts'][0], s['pts'][-1]; l = _m.hypot(x1 - x0, y1 - y0); t = 0
    while t < l - 6: e = min(l, t + _r.uniform(8, 34)); f = lambda k: [x0 + (x1 - x0) * k / l, y0 + (y1 - y0) * k / l + _r.uniform(-.5, .5)]; _p.append({'color': 'okruhliaky', 'w': _r.uniform(1.6, 2.8), 'pts': [f(t), f(e)]}); t = e + _r.uniform(2, 12)
D['strips'] = _p
# tabule
for s in D['signs']:
    if s.get('style') == 'mural': s.update(c=[2352.6, 1899.3], ang=66.4, w=7.4)                                                     # plachta s lesom je na stene k potoku (B/43, B/47)
    if s['title'] == 'NA PANVICI' and s['h'] > 1.5: s.update(c=[1632.6, 1606.3], w=1.45, h=1.45, y=1.375)                           # logo vedľa verandy (B/08, B/57)
    if s['title'] == '10' and s['w'] == .6: s.update(c=[2234, 2113])                                                               # pri ihrisku (A/10, A/11)
# ihrisko, priechody, nášľapné kolieska, pieskovisko
next(a for a in D['areas'] if a['kind'] == 'play')['pts'] = [[2106, 2001], [2158, 1979], [2180, 1976], [2202, 2012], [2194, 2047], [2207, 2082], [2240, 2100], [2251, 2126], [2175, 2157]]
_z = [s for s in D['strips'] if s.get('color') == '#ecece6']; D['strips'] = [s for s in D['strips'] if s.get('color') != '#ecece6']
for grp, od in ((_z[:5], 0), (_z[5:], 1)):                                                                                          # 4 krátke ošúchané pásy (A/10, 12-34)
    mid = [[sum(p[k] for p in s['pts']) / 2 for k in (0, 1)] for s in grp][od:]; c = [sum(m[k] for m in mid) / len(mid) for k in (0, 1)]
    u = [mid[-1][k] - mid[0][k] for k in (0, 1)]; l = _m.hypot(*u); u = [v / l for v in u]; v = [-u[1], u[0]]
    for i in range(4): q = [c[k] + u[k] * (i - 1.5) * 12.5 for k in (0, 1)]; D['strips'].append({'color': '#ecece6', 'w': 6.5, 'pts': [[q[k] - v[k] * 5.5 for k in (0, 1)], [q[k] + v[k] * 5.5 for k in (0, 1)]]})
for i in range(198, 204): D['things'][i]['parts'][0].update(r=.32, h=.15, y=.075); D['things'][i]['parts'][1].update(r=.33, h=.10, y=.2)
for p in D['things'][195]['parts']: p['y'] = p['y'] + .4 if p['h'] < .2 else .475; p['h'] = p['h'] if p['h'] < .2 else .95                 # zadná stena pieskoviska (A/14)
# reštaurácia: na novembrových fotkách sú stoly z trávnika odložené, v lete tam patria
for i, q in ((67, [1645.9, 1667.1]), (68, [1653.9, 1685.5]), (69, [1662.5, 1703.5])): D['things'][i].update(at=q, ang=65.3)      # stoly z nákresov 8. a 11. 12. a z mapy 14. 12., posunuté do dvorčeka pri záhone
D['things'] = [t for t in D['things'] if not any(t is z for z in _zrus)]
# východný plot: trstina 2,3 m, rad platanov s oporami a tuje (B/33, dron)
D['fences'] = [f for f in D['fences'] if not f['name'].startswith('trstinov')]; D['hedges'] = [h for h in D['hedges'] if not h['name'].startswith('plot pri ceste')]      # plot pri ceste kreslí susedia.py
_d = _j.load(open(_o.path.join(HERE, 'doplnky-plot.json'), encoding='utf-8'))
D.setdefault('saplings', []).extend([x, y, 7.5] for x, y in _d['stromy']); D.setdefault('columns', []).extend([x, y, 1.6] for x, y in _d['tuje'])
# krajné stĺpiky plotov pri potoku stáli na mostíkoch: koniec plota ustúpi k zábradliu (B/50, B/55)
for f in (f for f in D['fences'] if 'pri brehu' in f['name']):
    for e, s in ((0, 1), (-1, -2)):
        for bx in (b for b in D['boxes'] if b['name'].startswith(('mostík', 'lávka'))):
            a = _m.radians(bx['ang']); na = lambda p: abs(_m.cos(a) * (p[0] - bx['c'][0]) + _m.sin(a) * (p[1] - bx['c'][1])) < bx['w'] / 2 and abs(_m.cos(a) * (p[1] - bx['c'][1]) - _m.sin(a) * (p[0] - bx['c'][0])) < bx['d'] / 2 + 1.5
            for _ in range(12):
                p, q = f['pts'][e], f['pts'][s]; l = _m.hypot(q[0] - p[0], q[1] - p[1])
                if not na(p) or l < 2: break
                f['pts'][e] = [p[0] + (q[0] - p[0]) / l, p[1] + (q[1] - p[1]) / l]
# ---- 16. 12. 2026 (druhé kolo): porovnanie 20 pohľadov s fotkami a dronom 12-58; polohy stromov sú premietnuté z dronu (presnosť asi 1 – 1,5 m)
_b['b7']['style']['roof'] = '#c4c3bd'; _b['b3']['style']['roof'] = '#857a70'; _b['b11']['style']['roof'] = '#62534a'; _b['b2']['style']['win']['frame'] = '#f1f0ec'      # svetlá strecha chatky, vyšednutá reštaurácia (12-58), voliéra (A/07), biele rámy bufetu (B/42)
for c in D['columns']:
    if 1940 < c[0] < 2170 and 2200 < c[1] < 2300: c[2] = round(c[2] * .64, 2)                                                       # na M21 – M23 sú len drobné sadenice (A/06, A/08)
D['columns'] = [c for c in D['columns'] if not (2205 < c[0] < 2230 and 1230 < c[1] < 1300)]                                        # za petangom sú strieborné kužeľové cypruštky, nie tuje (B/11, 12-58)
D['columns'] += [[2262 + 21 * k / 5, 1453 + 55 * k / 5, 1.0] for k in range(6)]                                                    # nízke tujky pozdĺž M6 pri potoku (12-58)
D['shrubs'] += [[2290, 1387, 6, 'r'], [2299, 1384, 7, 'r'], [2308, 1382, 5, 'r']]
_pl = [(1683, 1940), (1739, 2162), (1753, 2255), (1790, 2330)]; _r2 = __import__('random').Random(9)                              # rad ihličnanov pred plotom pri hoteli (B/01, 12-58)
for (x0, y0), (x1, y1) in zip(_pl, _pl[1:]):
    l = _m.hypot(x1 - x0, y1 - y0); t = 12
    while t < l - 8: D['columns'].append([x0 + (x1 - x0) * t / l + 6, y0 + (y1 - y0) * t / l, round(_r2.uniform(2.0, 3.0), 2)]); t += _r2.choice((15, 17, 20, 44))
# druh, x, y, výška, polomer: ihličnany pri štrkovej ceste, žltá tuja, smreky pri hlavnej ceste, mladé stromy na ostrove
D['dosadba'] = [['cypris', 2223 - 35 * k / 5, 1299 - 51 * k / 5, 3.5 + .3 * (k % 3), .62] for k in range(6)] + [
    ['ihlic', 2614, 1737, 3.6, .9], ['ihlic', 2517, 1782, 3.4, .95], ['ihlic', 2599, 1383, 3.4, .75], ['ihlic', 2588, 1284, 3.6, .6], ['zlata', 2503, 1674, 2.5, .45],
    ['mlady', 2490, 1717, 3.6, .8], ['platan', 2449, 1583, 4.2, .85], ['platan', 2564, 1470, 4.8, 1.0], ['platan', 2403, 1453, 4.4, .9], ['platan', 2512, 1903, 5.2, 1.2], ['mlady', 2249, 1513, 3.2, .55], ['mlady', 2246, 1480, 3.2, .55],
    ['platan', 2246, 1320, 3.8, .85], ['smrek', 2080, 1812, 6.2, 1.5], ['smrek', 2002, 1727, 5.2, 1.0], ['smrek', 1955, 1618, 8.2, 2.0]]
D['trees'][16] = [2256, 1423, 22, 8] if D['trees'][16][:2] == [2256, 1423] else D['trees'][16]
for t in D['trees']:
    if t[:2] == [2256, 1423]: t[2] = 22                                                                                           # koruna nad M6 najviac tak, ako na drone
for i in range(108, 117): D['things'][i]['parts'][1]['c'] = '#4b372b'                                                              # lavice pri ohnisku majú tmavé dosky (B/13)
# ---- 22. 12. 2026: rady tují pod M7, M8 a M9 sú o 2 m južnejšie (zmerané z dronu dron2/13-02 a 13-16, v make-camp.js to isté); M7 je obdĺžnik, M10 skoro štvorec, ako hovorí recepcia
_al = lambda p: .34202 * p[0] + .93969 * p[1]; _be = lambda p: .93969 * p[0] - .34202 * p[1]; _xy = lambda a, b: [round(.34202 * a + .93969 * b, 1), round(.93969 * a - .34202 * b, 1)]
for c in D['columns']:
    for a0, a1 in ((2317.5, 2337), (2417, 2438.5), (2517, 2538.5)):
        if 1630 < _be(c) < 1730 and abs(_al(c) - a0) < 3: c[0], c[1] = _xy(_al(c) + a1 - a0, _be(c)); break
D['columns'] = [c for c in D['columns'] if not (abs(_al(c) - 2538.5) < 3 and 1703 < _be(c) < 1730)]                                       # na konci tohto radu pri ceste stojí platan, nie tuje (13-02; platan pridáva detaily.py)
for s in D['saplings']:
    for (x0, y0), q in (((2411.8, 1589.4), (2417.6, 1607.9)), ((2443.8, 1683.2), (2437, 1705)), ((2523.7, 1859.8), (2527.1, 1859.1))):
        if abs(s[0] - x0) < 1 and abs(s[1] - y0) < 1: s[0], s[1] = q; break
for (x0, y0), q in (((2307, 1552.4), (2308, 1552)), ((2344, 1639), (2347.4, 1648.4)), ((2387, 1735), (2390.4, 1744.4)), ((2425.4, 1821.9), (2428.4, 1831.5)), ((2317.4, 1581), (2322.1, 1589.9)), ((2354.8, 1661.9), (2364, 1680.6)), ((2394.1, 1753.4), (2403.8, 1773.3)), ((2433.1, 1843.1), (2436.4, 1853.4))):
    for h in D['hookups']:
        if abs(h[0] - x0) < 1 and abs(h[1] - y0) < 1: h[0], h[1] = q
    for t in D['things']:
        if abs(t['at'][0] - x0) < 1 and abs(t['at'][1] - y0) < 1: t['at'] = list(q)
for p in D['parcels']:
    if p['id'] in ('M7', 'M8', 'M9', 'M10'): p['c'], p['w'], p['h'] = {'M7': ([2355.9, 1577.6], 72, 95.6), 'M8': ([2396.9, 1668.6], 70, 99.5), 'M9': ([2434.8, 1762], 66, 98), 'M10': ([2470.2, 1841.1], 72, 70.8)}[p['id']]
# ---- 22. 12. 2026: ostrov M11 – M18 podľa dronu 13-02 a 13-08 (premietnuté cez dopočítanú polohu kamery, chyba do ~0,5 m) a ortofota, kde je to isté
D['shrubs'] += [[2500 + 46 * k / 4, 1482 - 17 * k / 4, 6, 'r'] for k in range(5)]                                                   # červený plot medzi prvým a druhým radom ide až po východnú cestu
D['shrubs'] += [[2478 + 94 * k / 9, 1566 - 33 * k / 9, 6, 'g'] for k in range(10)]                                                  # zelený plot M12, M17 | M13, M16
D['shrubs'] += [[2508 + 86 * k / 8, 1674 - 34 * k / 8, 6, 'g'] for k in range(9)]                                                   # zelený plot M13, M16 | M14
D['shrubs'] += [[x, y, 2.8, 'y'] for x, y in ((2509, 1531), (2506, 1520), (2500, 1507), (2498, 1495), (2540, 1634), (2536, 1623), (2532, 1612), (2528, 1602), (2525, 1591), (2521, 1580))]      # žlté kríky po strede ostrova: M12 | M17 a M13 | M16
D['shrubs'] += [[2580, 1729, 3.2, 'y'], [2571, 1732, 2.6, 'y'], [2562, 1735, 2.8, 'y'], [2553, 1737, 3.6, 'y']]                     # krátky žltý rad M14 | M15
D['shrubs'] += [[2616, 1808, 8, 'r'], [2561, 1823, 8, 'r']]                                                                         # dva malé tmavočervené stromčeky pod M15
for i, d in enumerate(D['dosadba']):
    for (x0, y0), (x1, y1) in (((2614, 1737), (2608, 1719)), ((2517, 1782), (2529, 1747)), ((2503, 1674), (2493, 1671)), ((2490, 1717), (2522, 1659)), ((2449, 1583), (2456, 1560))):
        if d[1] == x0 and d[2] == y0: d[1], d[2] = x1, y1; break
for l in D['lamps']:
    if abs(l[0] - 2654.4) < 2 and abs(l[1] - 1865) < 2: l[0], l[1] = 2593, 1846                                                     # hríbiková lampa pod M15 (ortofoto aj 13-02)
for s in D['saplings']:
    if abs(s[0] - 2581.3) < 1 and abs(s[1] - 1555.8) < 1: s[0], s[1] = 2578, 1530
# vjazd (fotka A/01, mapa 14. 12. a satelitná snímka pod ňou): plot stojí pred recepciou, múrik s logom je pred ním v trávniku medzi vjazdom a ulicou
for f in D['fences']:
    if f['name'] == 'plot pri vjazde, východ': f['pts'] = [[2421, 2441], [2433, 2450], [2526, 2414], [2526, 2404]]
for s in D['signs']:
    for c0, c1, a in (([2470, 2524], [2495, 2486], -8), ([2500, 2507.5], [2462, 2440], -21), ([2545, 2502.5], [2502, 2424.5], -21)):
        if s.get('c') == c0: s.update(c=c1, ang=a); break
for r in D['roads']:
    if r['name'] == 'vjazd': r['pts'] = [[2305, 2330], [2340, 2400], [2381, 2453]]                                                # ďalej k ulici ide lievik asfaltu (susedia.py)
# ---- 25. 12. 2026: tuje medzi M2 – M5 a stromy okolo nich sú v skutočnosti asi o pol metra nižšie, ich tieň vychádzal väčší
for c in D['columns']:
    if 1765 < c[0] < 1995 and 1635 < c[1] < 1765 and c[2] == 3.2: c[2] = 2.7
for i, h in ((0, 5.1), (1, 5.7), (2, 7.1), (3, 6.9), (4, 7.4)): t = D['trees'][i]; D['trees'][i] = [t[0], t[1], t[2] - 2.5, h, None, h]      # výška zo skenu − 0,5 m, koruna užšia o pol metra
for d in D['dosadba']:
    if d[:3] in (['smrek', 2002, 1727], ['smrek', 1955, 1618]): d[3] = round(d[3] - .5, 1)
for s in D['saplings']:
    if 1780 < s[0] < 2035 and 1780 < s[1] < 1875: s[2] -= .5                                                                      # rad pri ceste pod M1 – M5
# ranný tieň stromov pri recepcii a pri potoku na M21 – M23 v skutočnosti nedosiahne: na záberoch ostávajú skutočne vysoké (borovice 15 – 16 m, fotky A/01, A/07),
# len mapy tieňov im pre dané hodiny dajú strop, aby sa tieň zastavil pred parcelou (tiene.py). Zo skenu z marca 2023 by na M23 a M22 medzi 7:30 a 9:30 dopadol.
D['tien_strop'] = {'miesta': ['M21', 'M22', 'M23'], 'do': 11.0}
# ---- 29. 12. 2026: úpravy používateľa nad hotovým kempom (rovnaké sú v camp.json)
# štyri červené kríky stoja v jednom rade tesne pri M19, nie na nej; workoutové ihrisko je kvôli nim o 0,9 m západnejšie
_m19 = [[2442, 1282], [2437, 1267], [2432, 1249], [2427, 1233]]
D['shrubs'] = [s for s in D['shrubs'] if list(s[:2]) not in _m19] + [[round(2429.2 + (y - 1233) * .0627 - 6.6, 1), y, 4.6, 'r'] for y in (1282.5, 1266, 1249.5, 1233)]
for a in D['areas']:
    if a['name'] == 'Workoutové ihrisko': a['pts'] = [[x - 9, y] for x, y in a['pts']]
# bazén: v strede plota pri chodníku je vchod široký 2,5 m, dláždený od chodníka po terasu
for f in D['fences']:
    if f['name'] == 'plot okolo bazéna':
        i = next(k for k, p in enumerate(f['pts']) if p == [1785, 1407]); f['pts'], _z = f['pts'][:i + 1] + [[1773.8, 1413.4]], [[1752.2, 1425.8]] + f['pts'][i + 1:]
        D['fences'].append({**f, 'name': 'plot okolo bazéna, západ', 'pts': _z}); break
D['roads'].append({'name': 'vchod k bazénu', 'kind': 'paved', 'w': 25, 'lamps': False, 'pts': [[1753, 1402], [1763, 1419.6], [1773.5, 1437.8]]})
# od terasy reštaurácie ide kolmo na hrádzu chodník k cyklotrase, vedie medzi kmeňmi; koruna nad ním je užšia, aby ho bolo vidieť
D['roads'].append({'name': 'chodník na cyklotrasu', 'kind': 'paved', 'w': 20, 'lamps': False, 'pts': [[1508, 1581.6], [1498, 1576], [1424, 1534.6], [1364, 1501.1]]})
for t in D['trees']:
    if t[:2] == [1468, 1604]: t[2] = 36
