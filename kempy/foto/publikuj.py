# Pripraví vyrenderované zábery rezervácie pre web: kempy/foto/out/rez -> kempy/pullmann/fotky
#   python kempy/foto/publikuj.py            (spúšťa sa z koreňa repozitára; dá sa púšťať opakovane, prevádza len nové a zmenené zábery)
#   LEN_TIENE=1 … publikuj.py                (len hodinové mapy tieňov a podiely na miestach; zaklad a obloha musia sedieť s tieňom na záberoch, tie ostávajú)
#   CIEL=<priečinok fotky inej pracovnej kópie>, TIENE=<priečinok s mapami>, ZDROJ=<priečinok so zábermi>
# Farba ide do WebP (KVALITA, predvolene 82), mapa výšok ostáva 8-bitové PNG (z nej sa počíta hĺbka a reliéf; vysky.py vyhladí len šum trávy).
# fotky.json = opis kamier z pohlady.py + čo je naozaj hotové (have pri miestach, diely prehľadu); build-viewer.js ho vloží do camp3d.js.
# Zverejňujú sa len moje rendre, nikdy fotky používateľa ani zábery z dronu.
import json, os, sys
from PIL import Image
import vysky as vysky_png
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.environ.get('ZDROJ') or os.path.join(HERE, 'out', 'rez'); DST = os.environ.get('CIEL') or os.path.join(ROOT, 'kempy', 'pullmann', 'fotky'); LEN_T = os.environ.get('LEN_TIENE') == '1'; MAN = os.path.join(HERE, 'out', 'pohlady', 'fotky.json')
Q = int(os.environ.get('KVALITA', 82))
os.makedirs(DST, exist_ok=True)
M = json.load(open(os.path.join(DST, 'fotky.json') if LEN_T else MAN, encoding='utf-8'))

def hotovy(meno): return os.path.exists(os.path.join(SRC, meno + '.jpg')) and os.path.exists(os.path.join(SRC, meno + '.v.png'))
def novsi(a, b): return not os.path.exists(b) or os.path.getmtime(a) > os.path.getmtime(b)
nove = 0
def prevod(meno, vysky=True):
    global nove
    a, b = os.path.join(SRC, meno + '.jpg'), os.path.join(DST, meno + '.webp')
    if novsi(a, b): Image.open(a).convert('RGB').save(b, 'WEBP', quality=Q, method=6); nove += 1
    if vysky:
        a, b = os.path.join(SRC, meno + '.v.png'), os.path.join(DST, meno + '.v.png')
        if novsi(a, b): vysky_png.uloz(a, b)

def zabery():
    global P, SM, miesta, caka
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
if not LEN_T:
    zabery()
    import male; print('malých nových', male.urob(DST, male.mena(M))); M['male'] = male.S   # malé verzie všetkých smerov: otáčanie nečaká na sieť
# nastavenie času: mapy tieňov na zemi (tiene.py) -> fotky/tiene/*.webp; v opise ich poloha, hodiny a podiel tieňa na každom mieste (v %)
TS, TD = os.environ.get('TIENE') or os.path.join(HERE, 'out', 'tiene'), os.path.join(DST, 'tiene')
if all(os.path.exists(os.path.join(TS, f)) for f in ('tiene.json', 'zaklad.png', 'obloha.png')):
    from PIL import ImageChops, ImageDraw, ImageFilter
    import pohlady
    T = json.load(open(os.path.join(TS, 'tiene.json'), encoding='utf-8')); os.makedirs(TD, exist_ok=True)
    mena = ['h%04d' % h for h in T['hodiny']]; podiel = {}
    obrysy = {m[0]: m[4] for m in pohlady.miesta()}                                        # obrys miesta v metroch scény (x východ, y sever)
    mapy = [Image.open(os.path.join(TS, f + '.png')).convert('L') for f in mena]; svetlo = mapy[0]
    for im in mapy[1:]: svetlo = ImageChops.lighter(svetlo, im)
    svetlo = svetlo.point(lambda q: 255 if q > 60 else 0)                                  # pod kríkom a stenou slnko nie je nikdy: to nie je plocha pre hosťa, do podielu sa neráta
    # za plotom sa terén dvíha nad rovinu mapy (cesta, svah): tam mapa neplatí a na rozhraní by ostala čierna čiara. Veľké plochy bez slnka (nad 2,5 m) sa rozšíria
    # o 25 cm a obloha sa v nich vynuluje, prehliadka tam nechá záber bez prepočtu; úzke živé ploty ostávajú
    ob = Image.open(os.path.join(TS, 'obloha.png')).convert('L'); tma = svetlo.resize(ob.size, Image.BOX).point(lambda q: 255 if q > 90 else 0).filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.MinFilter(21))
    # za hranicou kempu prechádza prepočet do záberu postupne (asi 3 m), ostrý okraj tam vyzeral ako kaluž s čiernym lemom; v kempe ostáva presný (steny budov)
    KJ = json.load(open(os.path.join(ROOT, 'kempy', 'pullmann', 'camp.json'), encoding='utf-8')); hr = Image.new('L', ob.size)
    ImageDraw.Draw(hr).polygon([(((x - KJ['origin'][0]) / KJ['pxPerM'] - T['c'][0]) / T['s'] * ob.size[0] + ob.size[0] / 2, ((z - KJ['origin'][1]) / KJ['pxPerM'] - T['c'][1]) / T['s'] * ob.size[0] + ob.size[0] / 2) for x, z in KJ['boundary']], fill=255)
    tma = Image.composite(tma, tma.filter(ImageFilter.MinFilter(17)).filter(ImageFilter.GaussianBlur(9)), hr.filter(ImageFilter.MaxFilter(5)))
    ImageChops.multiply(ob, tma).filter(ImageFilter.GaussianBlur(1.2)).save(os.path.join(TD, 'obloha.webp'), 'WEBP', quality=78, method=6)
    for f in ('zaklad', *mena):
        a, b = os.path.join(TS, f + '.png'), os.path.join(TD, f + '.webp')
        if novsi(a, b): im = Image.open(a).convert('L'); (im if f == 'zaklad' else im.filter(ImageFilter.GaussianBlur(.6))).save(b, 'WEBP', quality=90 if f == 'zaklad' else 78, method=6)
    for im in mapy:
        R = im.size[0]
        for mid, ob in obrysy.items():
            px = [((x - T['c'][0]) / T['s'] * R + R / 2, (-y - T['c'][1]) / T['s'] * R + R / 2) for x, y in ob]; box = [int(min(q[0] for q in px)), int(min(q[1] for q in px)), int(max(q[0] for q in px)) + 1, int(max(q[1] for q in px)) + 1]
            mk = Image.new('L', (box[2] - box[0], box[3] - box[1])); ImageDraw.Draw(mk).polygon([(q[0] - box[0], q[1] - box[1]) for q in px], fill=255); mk = ImageChops.multiply(mk, svetlo.crop(box)); k = im.crop(box)
            hist = k.histogram(mk); podiel.setdefault(mid, []).append(round(100 - sum(i * n for i, n in enumerate(hist)) / 2.55 / max(1, sum(hist))))
    M['tiene'] = {'dir': 'tiene/', 'c': T['c'], 's': T['s'], 'hodiny': T['hodiny'], 'podiel': podiel}
json.dump(M, open(os.path.join(DST, 'fotky.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
if LEN_T: print('mapy tieňov:', len(M['tiene']['hodiny']), 'hodín,', len(M['tiene']['podiel']), 'miest'); sys.exit()
# z webu preč všetko, na čo fotky.json neodkazuje (neúplné miesta, prerobené zábery); zdroje ostávajú v out/rez
ref = {'uvod.webp', 'uvod-m.webp'} | {SM[k]['img'] + e for k in P['have'] for e in ('.webp', '.v.png')} | {d + '.webp' for d in M['diely']} | {'%s-%d%s' % (mid.lower(), k, e) for mid, m in miesta.items() for k in m['have'] for e in ('.webp', '.v.png')}
zmaz = [f for f in os.listdir(DST) if f.endswith(('.webp', '.v.png')) and f not in ref]
for f in zmaz: os.remove(os.path.join(DST, f))
if caka: print('neúplné, ostávajú živé 3D:', ', '.join(caka))
if zmaz: print('odstránené z webu (bez odkazu vo fotky.json):', len(zmaz))
vel = sum(os.path.getsize(os.path.join(DST, f)) for f in os.listdir(DST))
print('nových %d, smerov prehľadu %s, miest %d (záberov %d), dielov %d, spolu %.1f MB' % (nove, P['have'], len(miesta), sum(len(m['have']) for m in miesta.values()), len(M['diely']), vel / 1e6))
