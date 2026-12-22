# Spustí 5-scena.py v Blenderi: nízka priorita, voľné vlákno pre počítač, poistka na pamäť (zastaví len tento Blender).
#   from render import spusti; spusti(uloha, zaznam)      alebo  python kempy/mapa-sk/render.py <uloha.json> <zaznam.log>
import ctypes, json, os, subprocess, sys, time
from mapa import HERE, volna_pamat
EXE = r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'; MIN_START = float(os.environ.get('MIN_START', 2.5)); MIN_GB = float(os.environ.get('MIN_GB', .7))

def spusti(uloha, zaznam, cakaj=1800, skript='5-scena.py', po=None):
    if isinstance(uloha, dict): p = zaznam[:-4] + '.json'; json.dump(uloha, open(p, 'w', encoding='utf-8')); uloha = p
    t = time.time()
    while volna_pamat() < MIN_START:
        if time.time() - t > cakaj: raise SystemExit('malo volnej pamate (%.1f GB)' % volna_pamat())
        time.sleep(5)
    class PMC(ctypes.Structure): _fields_ = [('cb', ctypes.c_ulong), ('pf', ctypes.c_ulong)] + [(n, ctypes.c_size_t) for n in ('spicka', 'ws', 'a', 'b', 'c', 'd', 'pagefile', 'spicka_pf')]
    pm = PMC(); pm.cb = ctypes.sizeof(pm); info = ctypes.windll.kernel32.K32GetProcessMemoryInfo; info.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]; vlast = 0
    t0, start, low, stop = time.time(), volna_pamat(), 99, False
    with open(zaznam, 'w', encoding='utf-8') as f:
        p = subprocess.Popen([EXE, '-b', '--factory-startup', '--python-exit-code', '1', '-P', os.path.join(HERE, skript), '--', uloha], stdout=f, stderr=subprocess.STDOUT, env={**os.environ, 'PYTHONUNBUFFERED': '1'}, creationflags=0x4000)      # BELOW_NORMAL
        while p.poll() is None:
            time.sleep(1); v = volna_pamat(); low = min(low, v); info(int(p._handle), ctypes.byref(pm), pm.cb); vlast = max(vlast, pm.spicka_pf / 2 ** 30)
            if v < MIN_GB: stop = True; p.kill(); p.wait(); break
            if po: po()                                                              # priebežné dokončenie hotových snímok
    r = [l.rstrip() for l in open(zaznam, encoding='utf-8', errors='replace') if l.startswith('[mapa') or any(k in l for k in ('Error', 'Traceback', 'File "', 'Exception', 'line '))]
    print('\n'.join(r[-40:])); print('kod %s, %.0f s, pamat Blendera %.1f GB (volna v pocitaci na zaciatku %.1f, najmenej %.1f)%s' % (p.returncode, time.time() - t0, vlast, start, low, ', ZASTAVENE poistkou' if stop else ''), flush=True); return p.returncode == 0

if __name__ == '__main__': sys.exit(0 if spusti(sys.argv[1], sys.argv[2]) else 1)
