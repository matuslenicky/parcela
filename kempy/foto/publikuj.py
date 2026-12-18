# Pripraví vyrenderované zábery rezervácie pre web: kempy/foto/out/rez -> kempy/pullmann/fotky
#   python kempy/foto/publikuj.py            (spúšťa sa z koreňa repozitára; dá sa púšťať opakovane, prevádza len nové a zmenené zábery)
# Farba ide do WebP (KVALITA, predvolene 82), mapa výšok ostáva 8-bitové PNG (bezstratovo, z nej sa počíta hĺbka a reliéf).
# fotky.json = opis kamier z pohlady.py + čo je naozaj hotové (have pri miestach, diely prehľadu); build-viewer.js ho vloží do camp3d.js.
# Zverejňujú sa len moje rendre, nikdy fotky používateľa ani zábery z dronu.
import json, os, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(HERE, 'out', 'rez'); DST = os.path.join(ROOT, 'kempy', 'pullmann', 'fotky'); MAN = os.path.join(HERE, 'out', 'pohlady', 'fotky.json')
Q = int(os.environ.get('KVALITA', 82))
os.makedirs(DST, exist_ok=True)
M = json.load(open(MAN, encoding='utf-8'))

def hotovy(meno): return os.path.exists(os.path.join(SRC, meno + '.jpg')) and os.path.exists(os.path.join(SRC, meno + '.v.png'))
def novsi(a, b): return not os.path.exists(b) or os.path.getmtime(a) > os.path.getmtime(b)
nove = 0
def prevod(meno, vysky=True):
    global nove
    a, b = os.path.join(SRC, meno + '.jpg'), os.path.join(DST, meno + '.webp')
    if novsi(a, b): Image.open(a).convert('RGB').save(b, 'WEBP', quality=Q, method=6); nove += 1
    if vysky:
        a, b = os.path.join(SRC, meno + '.v.png'), os.path.join(DST, meno + '.v.png')
        if novsi(a, b): Image.open(a).convert('L').save(b, 'PNG', optimize=True)

if not hotovy('kemp'): sys.exit('prehľad kempu (kemp.jpg + kemp.v.png) ešte nie je vyrenderovaný')
# prehľad: smery k = 0…7 dookola a 8 zhora (pohlady.py: smery), každý s podrobnými dielmi; na web ide každý hotový smer (prehliadka otáča len medzi nimi)
P = M['prehlad']; P['img'] = 'kemp'
SM = P.get('smery') or [{'img': 'kemp', 'eye': P['eye'], 'diely': P.get('diely')}]
P['have'] = [k for k, s in enumerate(SM) if hotovy(s['img'])]
for k in P['have']: prevod(SM[k]['img'])
diely = [('%s-%d%d' % (SM[k]['img'], i, j)) for k in P['have'] if SM[k].get('diely') for j in range(SM[k]['diely']['n']) for i in range(SM[k]['diely']['n'])]
M['diely'] = [d for d in diely if hotovy(d)]
for d in M['diely']: prevod(d, False)
# miesto ide na web až so všetkými smermi: s jedným záberom sa v izbe nedá otáčať pohľadom (tlačidlá otáčania nič neurobia),
# preto neúplné miesto ostáva živé 3D. LEN_CELE=0 pustí aj neúplné (len na skúšky).
CELE = os.environ.get('LEN_CELE', '1') != '0'
miesta = {}; caka = []
for mid, m in M['miesta'].items():
    have = [k for k in range(len(m['eye'])) if hotovy('%s-%d' % (mid.lower(), k))]
    if not have: continue
    if CELE and len(have) < len(m['eye']): caka.append('%s %d/%d' % (mid, len(have), len(m['eye']))); continue
    for k in have: prevod('%s-%d' % (mid.lower(), k))
    miesta[mid] = {**m, 'have': have}
M['miesta'] = miesta; M['ext'] = 'webp'; M['dir'] = 'fotky/'
# obloha pre veci hosťa (prehliadka): tá istá HDRI ako render, bez slnka a otočená na azimut záberov (obloha.py); ožiarenie slnka do svetla
SKY = os.path.join(HERE, 'assets', 'hdri', 'kloofendal_48d_partly_cloudy_puresky_1k.hdr'); OB = os.path.join(DST, 'obloha.hdr')
if os.path.exists(SKY) and (not os.path.exists(OB) or os.path.getmtime(OB) < os.path.getmtime(SKY)):
    import subprocess; subprocess.run([sys.executable, os.path.join(HERE, 'obloha.py'), SKY, OB, '--az', str(M.get('slnko', {}).get('az', 215)), '--sirka', '1024'], check=True)
if os.path.exists(OB):
    o = json.load(open(os.path.splitext(OB)[0] + '.json', encoding='utf-8'))
    M['obloha'] = {'img': 'obloha.hdr', 'E': o['slnko']['E'], 'rgb': o['slnko']['rgb'], 'ev': 0.4, 'k': 1}
json.dump(M, open(os.path.join(DST, 'fotky.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
# z webu preč všetko, na čo fotky.json neodkazuje (neúplné miesta, prerobené zábery); zdroje ostávajú v out/rez
ref = {SM[k]['img'] + e for k in P['have'] for e in ('.webp', '.v.png')} | {d + '.webp' for d in M['diely']} | {'%s-%d%s' % (mid.lower(), k, e) for mid, m in miesta.items() for k in m['have'] for e in ('.webp', '.v.png')}
zmaz = [f for f in os.listdir(DST) if f.endswith(('.webp', '.v.png')) and f not in ref]
for f in zmaz: os.remove(os.path.join(DST, f))
if caka: print('neúplné, ostávajú živé 3D:', ', '.join(caka))
if zmaz: print('odstránené z webu (bez odkazu vo fotky.json):', len(zmaz))
vel = sum(os.path.getsize(os.path.join(DST, f)) for f in os.listdir(DST))
print('nových %d, smerov prehľadu %s, miest %d (záberov %d), dielov %d, spolu %.1f MB' % (nove, P['have'], len(miesta), sum(len(m['have']) for m in miesta.values()), len(M['diely']), vel / 1e6))
