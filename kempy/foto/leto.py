# Letné zábery kempu Pullmann jeden po druhom: python kempy/foto/leto.py [meno ...]; hotové sa preskočia, kým ich nezmažeš
import os, subprocess, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
Z = 'kempy/foto/zostava-pullmann-leto.json'
ZABERY = {
    'dron': '--cam 3469,628 --h 80.4 --pitch -28.7 --look 230.5 --lens 41.9 --grass 0 --sun 275 --expo 0.5 --res 1920x1080',      # poloha skutočného dronu v zábere dron2/12-58, dá sa položiť vedľa neho
    'dron-juh': '--cam 2050,2700 --h 80 --pitch -38 --toward 2260,1780 --lens 26 --grass 0 --sun 200 --res 1600x1000',
    'parcik': '--cam 2330,2160 --toward 2050,1780 --sun 200 --lens 24 --expo 0.35 --res 1500x1000',
    'restauracia': '--at M2 --toward b3 --sun 160 --expo 0.4 --res 1500x1000',
    'm12': '--at M12 --toward 2279,1595 --sun 150 --lens 22 --expo 0.4 --res 1500x1000',
    'lavka': '--cam 2603,2171 --toward 2490,2231 --sun 265 --lens 22 --expo 0.6 --res 1500x1000'}
for n in sys.argv[1:] or ZABERY:
    png, jpg = 'kempy/foto/out/leto-%s.png' % n, 'kempy/foto/out/leto-%s.jpg' % n
    if os.path.exists(jpg): print('je hotovy', n); continue
    for pokus in (['--tex', '2048'], ['--lite']):                                  # keď nestačí pamäť, skúsi úsporný režim
        subprocess.run([sys.executable, 'kempy/foto/render.py', 'kempy/foto/out/leto-%s.log' % n, 'kempy/pullmann', *ZABERY[n].split(), '--samples', '40', *pokus, '--zostava', Z, '--out', png])
        if os.path.exists(png): break
    if os.path.exists(png): subprocess.run([sys.executable, 'kempy/foto/post.py', png, jpg]); print('HOTOVE', n, 'usporne' if pokus[0] == '--lite' else 'plne', flush=True)
    else: print('NEPODARILO SA', n, flush=True)
