# Celá mapa od začiatku do konca: reliéf, let a plochá mapa mesta. Iný kemp = nastavenia.json (kemp: poloha a slug, okolie: rozsah a kamera, mesto: výrez, východ, brána, popisky)
# a výber miest v data/mesto-vyber.json; skripty sa nemenia.
#   python kempy/mapa-sk/vsetko.py [od kroku]        napr. „pec“ pokračuje od pečenia; hotové dlaždice a snímky sa preskočia
# Potrebuje _data/slovakia-latest.osm.pbf (Geofabrik) a balíky numpy, pillow, osmium, requests, imageio-ffmpeg. Časy sú z notebooku i5-9300H.
import os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
KROKY = [('stiahni', ['1-stiahni.py']), ('osm', ['2-osm.py']), ('vrstvy', ['3-vrstvy.py']), ('siete', ['4-siete.py']), ('projekcia', ['6-projekcia.py']), ('pec', ['pec.py', 'ok', 'sk', 'stol']), ('okolie', ['7-obrazy.py', 'okolie']),
         ('dlazdice', ['7-obrazy.py', 'dlazdice']), ('slovensko', ['7-obrazy.py', 'slovensko']), ('let', ['7-obrazy.py', 'let', 'tel']), ('video', ['7-obrazy.py', 'video', 'tel']), ('premietni', ['8-premietni.mjs']),                 # let je len na výšku, stránka ho používa aj na počítači
         ('mesto-osm', ['9-mesto-osm.py']), ('mesto-mapa', ['10-mesto-mapa.py']), ('mesto-miesta', ['11-mesto-miesta.py'])]
od = sys.argv[1] if len(sys.argv) > 1 else KROKY[0][0]; i = [k for k, _ in KROKY].index(od)
for k, p in KROKY[i:]:
    t = time.time(); print('---', k, flush=True); r = subprocess.run([('node' if p[0].endswith('.mjs') else sys.executable), os.path.join(HERE, p[0]), *p[1:]], env={**os.environ, 'PYTHONUNBUFFERED': '1'})
    if r.returncode: sys.exit('krok %s zlyhal' % k)
    print('--- %s hotovo za %.0f min' % (k, (time.time() - t) / 60), flush=True)
