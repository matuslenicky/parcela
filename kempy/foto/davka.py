# Spustí za sebou dávky záberov pre rezerváciu v 3D (kempy/foto/out/pohlady/davky.json z pohlady.py), každú cez render.py.
#   python kempy/foto/davka.py [rez-0 rez-3 …]      (bez mien = všetky, inak v zadanom poradí; hotové zábery sa preskočia, takže sa dá kedykoľvek prerušiť a spustiť znova)
# Spúšťa sa z koreňa repozitára. Výstup: kempy/foto/out/rez/<meno>.jpg + <meno>.v.png, záznamy kempy/foto/out/<dávka>.log
import json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); PO = os.path.join(HERE, 'out', 'pohlady')
os.chdir(ROOT)
if os.name == 'nt':                                             # kým dávka beží, počítač nezaspí (len pre tento proces, nastavenie napájania sa nemení)
    import ctypes; ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
D = json.load(open(os.path.join(PO, 'davky.json'), encoding='utf-8'))
PODLA = {d['meno']: d for d in D}; LEN = os.environ.get('LEN', '').split()      # VYSTUP=<iný priečinok>, LEN='m8-4 kemp' = len vybrané zábery
for d in [PODLA[m] for m in sys.argv[1:]] or D:                 # poradie podľa príkazového riadku
    L = json.load(open(os.path.join(PO, d['meno'] + '.json'), encoding='utf-8')); L['out'] = os.environ.get('VYSTUP') or L['out']; L['zabery'] = [z for z in L['zabery'] if not LEN or z['meno'] in LEN]; out = os.path.join(ROOT, L['out'])
    zost = [z['meno'] for z in L['zabery'] if not (os.path.exists(os.path.join(out, z['meno'] + '.jpg')) and os.path.exists(os.path.join(out, z['meno'] + '.v.png')))]
    if not zost: print(d['meno'], 'hotové'); continue
    # miesta: textúry najviac 1024 px (pri 1440 px zábere z 15–20 m je to stále ~5 px textúry na pixel obrazu, Blender však zaberie menej pamäte)
    prehlad = d['meno'] == 'rez-0'   # prehľad z 250 m: tráva len textúrou, stromy a detaily ako z výšky 180 m (s plnými detailmi celého kempu Blender nevyšiel s pamäťou: 8,2 GB)
    args = [sys.executable, 'kempy/foto/render.py', 'kempy/foto/out/%s.log' % d['meno'], 'kempy/pullmann', '--cam', '%d,%d' % tuple(d['cam']), '--h', '180' if prehlad else '1.6', '--sun', '215', '--expo', '0.4',
            '--grass', '0' if prehlad else '0.08', '--radius', '60', '--tex', '2048' if prehlad else '1024', '--bl', '1.0' if prehlad else '2.2', '--zabery', 'kempy/foto/out/pohlady/%s.json' % d['meno']]
    t = time.time(); print(d['meno'], 'zostáva', len(zost), 'z', len(L['zabery']), flush=True)
    # prehľad: každý záber vo vlastnom Blenderi (pamäť po prvom zábere ostáva obsadená a diely v jednom behu zastavila poistka)
    # miesta: po 2 záberoch na jeden Blender (17. 12.: odložené odšumenie a orezanie mimo kamery, špička ~5,3 GB, no po každom zábere
    # ostane v procese o ~0,5 GB viac; pri 4 záberoch by posledný narazil na poistku). NA_BEH mení počet.
    VF = os.path.join(os.environ.get('VYSTUP') or '.', 'vzorky.txt'); VZ = open(VF).read().strip() if os.path.exists(VF) else os.environ.get('VZORKY')      # súbor vzorky.txt vo výstupe mení počet aj počas série, pri najbližšej dávke
    if not prehlad and VZ: L['zabery'] = [{**z, 'samples': int(VZ)} for z in L['zabery']]      # VZORKY=10: menej vzoriek pri miestach (čas záberu im je takmer úmerný)
    zz = [z for z in L['zabery'] if z['meno'] in zost]; n = int(os.environ.get('NA_PREHLAD', '1')) if prehlad else int(os.environ.get('NA_BEH', '2')); behy = []
    for i in range(0, len(zz), n):
        kus = zz[i:i + n]; tag = '%s-%s' % (d['meno'], kus[0]['meno'])
        jl = os.path.join(PO, tag + '.json'); os.makedirs(out, exist_ok=True); json.dump({**L, 'zabery': kus}, open(jl, 'w', encoding='utf-8'), indent=1)
        a = list(args); a[2] = 'kempy/foto/out/%s.log' % tag; a[-1] = os.path.relpath(jl, ROOT).replace(os.sep, '/'); behy.append((a, kus[0]['meno']))
    for a, m in behy:
        r = subprocess.run(a, capture_output=True, text=True, encoding='utf-8', errors='replace', env={**os.environ, 'VLAKNA': os.environ.get('VLAKNA', '7'), 'MIN_GB': os.environ.get('MIN_GB', '1.0')})
        riadky = [l for l in r.stdout.splitlines() if 'ZABER' in l or 'koniec' in l or 'Error' in l or 'Traceback' in l]
        print('\n'.join(riadky[-6:]), flush=True)
    print(d['meno'], 'za %.0f min' % ((time.time() - t) / 60), flush=True)
