# Zoznamy kamier pre rezerváciu v 3D: python kempy/foto/pohlady.py  ->  kempy/foto/out/pohlady/<skupina>.json (číta ich zabery.py)
#   rezervacia.json = všetko v poradí, v akom to prehliadka potrebuje: prehľad kempu, prvý pohľad na každé miesto, podrobné diely prehľadu,
#                     protiľahlé pohľady, bočné pohľady a nakoniec uhlopriečky (prerušená dávka pokračuje tam, kde skončila)
# a opis pre prehliadku kempy/foto/out/pohlady/fotky.json (polohy kamier v sústave prehliadky: x východ, y hore, z juh).
# Súradnice scény: metre, x východ, y sever, z hore. Výšky v mape výšok sú nad trávnikom (GZ = 1,2 cm, v prehliadke zanedbané).
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__)); KEMP = os.path.join(os.path.dirname(HERE), 'pullmann'); OUT = os.path.join(HERE, 'out', 'pohlady'); os.makedirs(OUT, exist_ok=True)
D = json.load(open(os.path.join(KEMP, 'camp.json'), encoding='utf-8')); S, O = D['pxPerM'], D['origin']
P = lambda p: ((p[0] - O[0]) / S, -(p[1] - O[1]) / S)
SLNKO = {'az': 215.0, 'el': 47.9}                # render.py --sun 215; výška slnka v HDRI podľa logu scena.py
VYSTUP = 'kempy/foto/out/rez'
def oko(c, az, sklon, dist, z=0.0):            # az = odkiaľ sa kamera pozerá (azimut od severu), sklon = výška nad obzorom v stupňoch
    a, e = math.radians(az), math.radians(sklon); return [round(c[0] + math.sin(a) * math.cos(e) * dist, 3), round(c[1] + math.cos(a) * math.cos(e) * dist, 3), round(z + math.sin(e) * dist, 3)]
def zapis(meno, zabery, **k):
    json.dump({'out': VYSTUP, 'zabery': zabery, **k}, open(os.path.join(OUT, meno + '.json'), 'w', encoding='utf-8'), indent=1)
def premietni(eye, ciel, tan, p):              # bod scény -> (u zľava, v zdola) v zábere so štvorcovým obrazom
    f = [ciel[i] - eye[i] for i in range(3)]; n = math.sqrt(sum(x * x for x in f)); f = [x / n for x in f]
    r = [f[1], -f[0], 0.0]; n = math.hypot(r[0], r[1]); r = [x / n for x in r]; u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    d = [p[i] - eye[i] for i in range(3)]; z = sum(d[i] * f[i] for i in range(3))
    return ((sum(d[i] * r[i] for i in range(3)) / z / tan + 1) / 2, (sum(d[i] * u[i] for i in range(3)) / z / tan + 1) / 2)
# ---- celý kemp: z juhu, zo 250 m pod uhlom 56°; záber 320 m na šírku, aby sa kemp zmestil aj na úzky telefón na výšku
xs = [p[0] for p in D['boundary']]; ys = [p[1] for p in D['boundary']]
STRED, PSKLON, PDIST, PTAN, PRES = P(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)), 56, 250, .64, 2048
POKO = oko(STRED, 180, PSKLON, PDIST); PCIEL = [*STRED, 0]
def prehlad(meno, res, samples, **k): return {'meno': meno, 'oko': POKO, 'ciel': PCIEL, 'fov': round(2 * math.degrees(math.atan(PTAN)), 4), 'res': res, 'samples': samples, 'near': 30, 'far': 2500, **k}
# podrobné diely: mriežka n × n nad obrysom kempu (s okrajom), každý diel 2048 px; hranice dielov sú celé pixely plného obrazu
uv = [premietni(POKO, PCIEL, PTAN, (*P(p), 0)) for p in D['boundary']]
U0, U1, V0, V1 = min(q[0] for q in uv) - .03, max(q[0] for q in uv) + .03, min(q[1] for q in uv) - .03, max(q[1] for q in uv) + .03
DN, DPX = 2, 2048
DRES = int(round(DN * DPX / max(U1 - U0, V1 - V0)))
DX0, DY0 = int(round((U0 + U1) / 2 * DRES - DN * DPX / 2)), int(round((V0 + V1) / 2 * DRES - DN * DPX / 2))      # ľavý dolný roh mriežky v px
def diely(samples):
    out = []
    for j in range(DN):
        for i in range(DN):
            x0, y0 = DX0 + i * DPX, DY0 + j * DPX
            out.append(prehlad('kemp-%d%d' % (i, j), [DRES, DRES], samples, vyrez=[x0 / DRES, (x0 + DPX) / DRES, y0 / DRES, (y0 + DPX) / DRES]))
    return out
# ---- jednotlivé miesta: 8 pohľadov dookola pod uhlom 46°, odstup 2,75 × polovica uhlopriečky (najmenej 14 m); širší záber (tan 0,75),
#      aby sa parcela zmestila aj na telefón na výšku; koruny stromov medzi kamerou a miestom kamera nevidí (tieň ostane)
SKLON, MTAN, MRES, MSAMP = 46, .75, 1440, 16
def obrys(p):
    if p.get('pts') and not p.get('w'): return [P(q) for q in p['pts']]
    a = math.radians(p.get('ang') or 0); w, h = p['w'] / 2, p['h'] / 2
    return [P((p['c'][0] + x * math.cos(a) - y * math.sin(a), p['c'][1] + x * math.sin(a) + y * math.cos(a))) for x, y in ((-w, -h), (w, -h), (w, h), (-w, h))]
def miesta():                                  # id, stred, uhol, polomer, obrys (chatka a ubytovňa sa vyberajú v prehľade, pohľady nemajú)
    out = []
    for p in D['parcels']:
        t = D['types'].get(p['t'], {})
        q = {**p, 'w': 10 * S, 'h': 10 * S, 'ang': 0} if t.get('unit') == 'zone' else p        # plocha bez čísla: vzorové miesto 10 × 10 m v strede (ZONE_SPOT v main.js)
        out.append((p['id'], P(q['c']), q.get('ang') or 0, math.hypot(q['w'], q['h']) / 2 / S, obrys(q)))
    return out
def vzdial(m): return max(14.0, m[3] * 2.75)
def kamera(m, k):
    i, c, ang, r, ob = m; d = vzdial(m)
    return {'meno': '%s-%d' % (i.lower(), k), 'oko': oko(c, 180 + ang + 45 * k, SKLON, d), 'ciel': [*c, 0], 'fov': round(2 * math.degrees(math.atan(MTAN)), 4), 'res': [MRES, MRES], 'samples': MSAMP,
            'near': round(d * .25, 2), 'far': round(d * 12, 1), 'volne': [[round(v, 2) for v in q] for q in ob]}
if __name__ == '__main__':
    M = miesta(); V = lambda e: [round(e[0], 3), round(e[2], 3), round(-e[1], 3)]                  # scéna -> prehliadka
    # Blender s plnými detailmi celého kempu naraz potrebuje vyše 9 GB: dávky sú preto po štvrtinách kempu (kamera scény v strede štvrtiny,
    # plné detaily do 2,2 × bežnej vzdialenosti) a prehľad zvlášť. davka.py ich spustí za sebou.
    px = lambda q: (round(q[0] * S + O[0]), round(-q[1] * S + O[1]))
    davky = [{'meno': 'rez-0', 'cam': px(STRED), 'zabery': [prehlad('kemp', [PRES, PRES], 24)] + diely(24)}]
    for qi, (sx, sy) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1))):
        G = [m for m in M if (m[1][0] >= STRED[0]) == (sx > 0) and (m[1][1] >= STRED[1]) == (sy > 0)]
        if not G: continue
        c = (sum(m[1][0] for m in G) / len(G), sum(m[1][1] for m in G) / len(G))
        davky.append({'meno': 'rez-%d' % (qi + 1), 'cam': px(c), 'zabery': [kamera(m, k) for ks in ((0, 4), (2, 6), (1, 3, 5, 7)) for k in ks for m in G], 'miesta': [m[0] for m in G]})
    for d in davky: zapis(d['meno'], d['zabery'], typ='jpg')
    json.dump([{k: d[k] for k in ('meno', 'cam', 'miesta') if k in d} | {'n': len(d['zabery'])} for d in davky], open(os.path.join(OUT, 'davky.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    zoznam = [z for d in davky for z in d['zabery']]
    print([(d['meno'], d['cam'], len(d['zabery'])) for d in davky])
    json.dump({'slnko': SLNKO, 'vmax': 40,
               'prehlad': {'eye': V(POKO), 'ciel': V(PCIEL), 'tan': PTAN, 'res': PRES, 'diely': {'n': DN, 'px': DPX, 'res': DRES, 'x0': DX0, 'y0': DY0}},
               'tan': MTAN, 'res': MRES,
               'miesta': {m[0]: {'c': [round(m[1][0], 3), round(-m[1][1], 3)], 'eye': [V(kamera(m, k)['oko']) for k in range(8)]} for m in M}},
              open(os.path.join(OUT, 'fotky.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print(len(M), 'miest, zaberov', len(zoznam), 'diely', DN, 'x', DN, 'po', DPX, 'px, plny obraz', DRES, 'px, roh', DX0, DY0, 'uv', round(U0, 3), round(U1, 3), round(V0, 3), round(V1, 3))
    print('vzdialenosti', sorted(set(round(vzdial(m), 1) for m in M)))
