# Spustí scena.py v Blenderi tak, aby nebrzdila počítač: najnižšia priorita, 2 voľné vlákna a poistka na pamäť.
#   python kempy/foto/render.py kempy/foto/out/x.log kempy/pullmann --at M2 --toward b3 --out kempy/foto/out/x.png
# Poistka: keď systému ostane menej než MIN_GB voľnej (aj virtuálnej) pamäte, zastaví sa len tento Blender, nič iné.
import ctypes, os, subprocess, sys, time
EXE = r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
MIN_GB = float(os.environ.get('MIN_GB', 1.2)); VLAKNA = os.environ.get('VLAKNA', '6')
class MEM(ctypes.Structure):
    _fields_ = [('len', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in ('tp', 'ap', 'tpf', 'apf', 'tv', 'av', 'ex')]
def free_gb():
    m = MEM(); m.len = ctypes.sizeof(m); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.ap / 2**30, m.apf / 2**30
log, args = sys.argv[1], sys.argv[2:]
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(os.path.dirname(here))
env = {**os.environ, 'PYTHONUNBUFFERED': '1', 'PYTHONWARNINGS': 'ignore'}
t0 = time.time(); low = 99; stop = False
with open(log, 'w', encoding='utf-8') as f:
    p = subprocess.Popen([EXE, '-b', '--factory-startup', '--python-exit-code', '1', '-t', VLAKNA, '-P', os.path.join(here, 'scena.py'), '--', *args, '--cycles-print-stats'], cwd=root, env=env, stdout=f, stderr=subprocess.STDOUT, creationflags=int(os.environ.get('PRIORITA', '0x40'), 16))   # 0x40 = IDLE_PRIORITY_CLASS; PRIORITA=0x20 bežná, keď počítač zamestnáva niečo iné a výpočet by stál
    start = free_gb()[1]
    while p.poll() is None:
        time.sleep(1); a = free_gb(); low = min(low, a[1])
        if a[1] < MIN_GB: stop = True; p.kill(); p.wait(); break
for l in open(log, encoding='utf-8', errors='replace'):
    if l.startswith('[foto]') or 'Total memory' in l or any(k in l for k in ('Error', 'Traceback', 'File "', 'Exception')): print(l.rstrip().encode('ascii', 'replace').decode())
print('koniec: kod %s, %.0f s, pamat %.1f GB%s' % (p.returncode, time.time() - t0, start - low, ', ZASTAVENE poistkou (malo pamate)' if stop else ''))
