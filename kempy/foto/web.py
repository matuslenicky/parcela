# Zábery z výšky očí pre web kempu, jeden po druhom: python kempy/foto/web.py [meno ...]; hotové sa preskočia, kým ich nezmažeš.
# Kamery sú z kempy/mapa-sk/data/obsah.md (kapitola 7), zostava hostí = letná + pár stanov na lúke. Výstup kempy/foto/out/web-<meno>.jpg.
import json, os, subprocess, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
Z = 'kempy/foto/out/zostava-web.json'
DOPLN = [{'parcel': 'E', 'kind': 'tent', 'model': 'bizon3', 'x': -3.5, 'y': -2.5, 'rot': 25}, {'parcel': 'E', 'kind': 'tent', 'model': 'vail4', 'x': 2.5, 'y': 1.5, 'rot': 200}, {'parcel': 'E', 'kind': 'tent', 'model': 'darwin3', 'x': 5.5, 'y': -5.0, 'rot': 120},
         {'parcel': 'L6', 'kind': 'motorhome', 'model': 'trend6817', 'x': -0.8, 'y': 0.8, 'rot': 180, 'awning': True}]
ZABERY = {
    'parcela-l': '--cam 2570,1428 --toward 2690,1556 --lens 28 --sun 250 --expo 0.4',
    'chatka': '--cam 2582,1922 --toward 2508,1946 --lens 28 --sun 100 --expo 0.4',
    'restauracia': '--cam 1778,1653 --toward 1648,1579 --lens 32 --sun 130 --expo 0.4',
    'cez-mostik': '--cam 2287,1521 --toward 2440,1595 --lens 26 --sun 230 --expo 0.4',
    'luka-pod-lipami': '--cam 2668,1990 --toward 2558,2112 --lens 26 --sun 110 --expo 0.55',
    'bazen': '--cam 1862,1337 --toward 1690,1383 --lens 26 --sun 140 --expo 0.35',
    'cyklotrasa': '--cam 1322,1492 --toward 1560,1085 --lens 24 --sun 200 --expo 0.35',
    'vjazd': '--cam 2446,2548 --toward 2372,2405 --lens 26 --sun 190 --expo 0.4',
    'ihrisko': '--cam 2222,2150 --toward 2150,2035 --lens 26 --h 1.2 --sun 230 --expo 0.4',
    'terasa': '--cam 1545,1697 --toward 1577,1600 --lens 24 --sun 230 --expo 0.5',
    'ohnisko': '--cam 2140,1345 --toward 2126,1262 --lens 28 --sun 215 --expo 0.35',
    'parcik': '--cam 2330,2160 --toward 2050,1780 --lens 24 --sun 200 --expo 0.35'}
SKUSKA = '--skuska' in sys.argv; mena = [a for a in sys.argv[1:] if not a.startswith('--')]
letna = [z for z in json.load(open('kempy/foto/zostava-pullmann-leto.json', encoding='utf-8')) if z.get('parcel') not in {d['parcel'] for d in DOPLN}]
json.dump(letna + DOPLN, open(Z, 'w', encoding='utf-8'))
for n in mena or ZABERY:
    m = ('skuska-' if SKUSKA else '') + n; png, jpg = 'kempy/foto/out/web-%s.png' % m, 'kempy/foto/out/web-%s.jpg' % m
    if os.path.exists(jpg): print('je hotovy', m); continue
    velkost = ['--res', '640x427', '--samples', '16', '--lite'] if SKUSKA else ['--res', '1800x1200', '--samples', '56']
    for pokus in ([] if SKUSKA else ['--tex', '2048'], ['--lite']):
        subprocess.run([sys.executable, 'kempy/foto/render.py', 'kempy/foto/out/web-%s.log' % m, 'kempy/pullmann', *ZABERY[n].split(), *velkost, *pokus, '--zostava', Z, '--out', png])
        if os.path.exists(png): break
    if os.path.exists(png): subprocess.run([sys.executable, 'kempy/foto/post.py', png, jpg]); print('HOTOVE', m, 'usporne' if pokus else 'plne', flush=True)
    else: print('NEPODARILO SA', m, flush=True)
