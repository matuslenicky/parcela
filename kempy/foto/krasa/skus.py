# Skúšobný záber scény Pullmann so zámkom (naraz jeden Blender, druhý len keď je voľná pamäť) a porovnaním s doterajším rendrom a skutočnosťou.
#   python kempy/foto/krasa/skus.py <meno pohľadu, napr. m4-1 alebo kemp> --von <priečinok> [--strana 900] [--vz 8] [--vyrez x0,y0,x1,y1 (0..1, zľava zhora)] [--trava 0.0]
#   python kempy/foto/krasa/skus.py --dron 12-58 --von <priečinok> [--strana 1100]          pohľad skutočného dronu (vedľa sa prilepí snímka z _src)
#   python kempy/foto/krasa/skus.py --skript <subor.py> [-- argumenty]                       vlastný skript v Blenderi (skúška jedného predmetu na holej zemi)
#   --bez zem,stromy / --len svetlo,zem   ktoré časti krasa/*.py sa vynechajú alebo jediné použijú (KRASA_BEZ, KRASA_LEN); --bez vsetko = pôvodná scéna
# Výstup: <von>/<meno>.jpg a <von>/<meno>-vedla.jpg (doterajší | nový [| dron]); záznam <von>/<meno>.log
import ctypes, glob, json, os, subprocess, sys, time
TU = os.path.dirname(os.path.abspath(__file__)); FOTO = os.path.dirname(TU); KEMPY = os.path.dirname(FOTO); ROOT = os.path.dirname(KEMPY); EXE = r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'; ZAM = os.path.join(FOTO, 'out', 'krasa', 'zamok')
class MEM(ctypes.Structure): _fields_ = [('len', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in ('tp', 'ap', 'tpf', 'apf', 'tv', 'av', 'ex')]
def volne(): m = MEM(); m.len = ctypes.sizeof(m); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.ap / 2**30, m.apf / 2**30
def zije(pid):
    h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
    if not h: return False
    c = ctypes.c_ulong(); ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(c)); ctypes.windll.kernel32.CloseHandle(h); return c.value == 259
def vezmi(i):
    p = os.path.join(ZAM, 'z%d' % i)
    for _ in range(2):
        try: f = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(f, str(os.getpid()).encode()); os.close(f); return p
        except FileExistsError:
            try: pid = int(open(p).read() or 0)
            except Exception: return None
            if pid and zije(pid): return None
            try: os.remove(p)
            except OSError: return None
def zamok(lim=540):
    os.makedirs(ZAM, exist_ok=True); t0 = time.time()
    while True:
        z = vezmi(0) or (vezmi(1) if volne()[0] > 6.5 else None)
        if z: return z, time.time() - t0
        if time.time() - t0 > lim: print('ZAMOK: %d s obsadené, skús znova' % lim); sys.exit(75)
        time.sleep(2)
def spusti(cmd, log, env, min_gb=1.2):
    z, cak = zamok(); t = time.time(); low = 99; stop = False
    try:
        with open(log, 'w', encoding='utf-8') as f:
            p = subprocess.Popen(cmd, cwd=ROOT, env={**os.environ, 'PYTHONUNBUFFERED': '1', 'PYTHONWARNINGS': 'ignore', 'PYTHONIOENCODING': 'utf-8', **env}, stdout=f, stderr=subprocess.STDOUT, creationflags=0x4000); s0 = volne()[1]
            while p.poll() is None:
                time.sleep(.5); v = volne(); low = min(low, v[1])
                if v[1] < min_gb: stop = True; p.kill(); p.wait(); break
    finally:
        try: os.remove(z)
        except OSError: pass
    for l in open(log, encoding='utf-8', errors='replace'):
        if any(k in l for k in ('krasa', 'ZABER', 'Error', 'Traceback', 'File "', 'Exception', '[moje]', '[stat]')): sys.stdout.buffer.write((l.rstrip()[:400] + '\n').encode('utf-8', 'replace'))
    print('koniec: kod %s, %.0f s (zamok %.0f s), pamat %.1f GB%s' % (p.returncode, time.time() - t, cak, s0 - low, ', ZASTAVENE poistkou (malo pamate)' if stop else '')); return p.returncode
if __name__ == '__main__':
    a = sys.argv[1:]; dalej = a[a.index('--') + 1:] if '--' in a else []; a = a[:a.index('--')] if '--' in a else a
    q = lambda n, d=None: a[a.index(n) + 1] if n in a else d; vl = q('--vlakna', '4'); env = {'KRASA_BEZ': q('--bez', ''), 'KRASA_LEN': q('--len', ''), 'EXPO': q('--expo', os.environ.get('EXPO', '.55'))}
    if '--skript' in a: s = os.path.abspath(q('--skript')); sys.exit(spusti([EXE, '-b', '--factory-startup', '--python-exit-code', '1', '-t', vl, '-P', s, '--', *dalej], os.path.splitext(s)[0] + '.log', env))
    von = os.path.abspath(q('--von') or '.'); os.makedirs(von, exist_ok=True); st = int(q('--strana', '900')); vz = int(q('--vz', '8')); dron = q('--dron'); PO = os.path.join(FOTO, 'out', 'pohlady')
    base = [EXE, '-b', '--factory-startup', '--python-exit-code', '1', '-t', vl, '-P', os.path.join(FOTO, 'scena.py'), '--', os.path.join(KEMPY, 'pullmann')]
    from PIL import Image, ImageDraw
    if dron:
        KAM = {'12-58': ['--cam', '3469,628', '--h', '80.4', '--pitch', '-28.7', '--look', '230.5', '--lens', '41.9']}; meno = 'dron-' + dron; out = os.path.join(von, meno + '.png')
        k = spusti(base + KAM[dron] + ['--res', '%dx%d' % (st, st * 9 // 16), '--samples', str(vz), '--sun', q('--slnko', '215'), '--expo', '0.4', '--grass', '0', '--tex', '1024', '--out', out], os.path.join(von, meno + '.log'), env); vedla = [os.path.join(KEMPY, '_src', 'pullmann', 'video', 'dron2', dron + '-0.jpg'), out]
    else:
        meno = a[0]; Z = None
        for f in sorted(glob.glob(os.path.join(PO, 'rez-[0-4].json'))):
            for z in json.load(open(f, encoding='utf-8'))['zabery']:
                if z['meno'] == meno: Z = z; F = f
        if Z is None: print('nepoznám pohľad', meno); sys.exit(2)
        D = {d['meno']: d for d in json.load(open(os.path.join(PO, 'davky.json'), encoding='utf-8'))}[os.path.basename(F)[:-5]]; pre = meno.startswith('kemp'); vy = Z.get('vyrez'); W, H = Z['res']; k_ = st / (W if not vy else (vy[1] - vy[0]) * W)
        Z = {**Z, 'res': [round(W * k_), round(H * k_)], 'samples': vz}; v = q('--vyrez')
        if v: x0, y0, x1, y1 = (float(t) for t in v.split(',')); Z['vyrez'] = [x0, x1, 1 - y1, 1 - y0]
        jl = os.path.join(von, meno + '.json'); json.dump({'out': von, 'typ': 'jpg', 'zabery': [Z]}, open(jl, 'w', encoding='utf-8')); out = os.path.join(von, meno + '.jpg')
        for e in ('.jpg', '.v.png'):
            if os.path.exists(os.path.join(von, meno + e)): os.remove(os.path.join(von, meno + e))
        k = spusti(base + ['--cam', '%d,%d' % tuple(D['cam']), '--h', '180' if pre else '1.6', '--sun', '215', '--expo', '0.4', '--grass', '0' if pre else q('--trava', '0.08'), '--radius', '60', '--tex', '1024', '--bl', '1.0' if pre else '2.2', '--zabery', jl], os.path.join(von, meno + '.log'), env)
        stary = os.path.join(FOTO, 'out', 'rez', meno + '.jpg'); vedla = [stary, out]
    if k == 0 and os.path.exists(out):
        im = []
        for f in vedla:
            i = Image.open(f).convert('RGB')
            if not dron and f == vedla[0] and q('--vyrez'): i = i.crop((int(x0 * i.width), int(y0 * i.height), int(x1 * i.width), int(y1 * i.height)))
            im.append(i.resize((1000, round(i.height * 1000 / i.width)), Image.LANCZOS))
        S = Image.new('RGB', (2010, max(i.height for i in im)), 'white')
        for n, i in enumerate(im): S.paste(i, (n * 1010, 0))
        S.save(os.path.join(von, meno + '-vedla.jpg'), quality=90); print('obrazok:', os.path.join(von, meno + '-vedla.jpg'))
    sys.exit(k)
