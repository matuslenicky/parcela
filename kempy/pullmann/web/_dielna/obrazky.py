# Obrázky webu z podkladov. python kempy/pullmann/web/_dielna/obrazky.py [tipy|uvod|kemp|miesta|ostatne …]
#   tipy      náhľady k výletom z web/foto (originály do gitu nejdú)
#   uvod      Slovensko a okolie pre úvodný let z web/mapa; pustiť po každej zmene mapy, upraví aj riadok .ob-sk v index.html
#   kemp, miesta, ostatne   z veľkých PNG záberov kempu, priečinok je v premennej KEMP_ZDROJ
import json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageOps
TU = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(TU); OBR = os.path.join(WEB, 'obr'); MAPA = os.path.join(WEB, 'mapa'); KEMPY = os.path.normpath(os.path.join(WEB, '..', '..')); ZDROJ = os.environ.get('KEMP_ZDROJ', '')
ROB = sys.argv[1:] or ['tipy', 'uvod']
def uloz(im, meno, q=76, avif=None):
    p = os.path.join(OBR, meno); os.makedirs(os.path.dirname(p), exist_ok=True); im = im.convert('RGB'); im.save(p + '.webp', quality=q, method=6); s = f'{meno} {im.width}x{im.height} webp {os.path.getsize(p + ".webp") // 1024} kB'
    if avif: im.save(p + '.avif', quality=avif, speed=4); s += f', avif {os.path.getsize(p + ".avif") // 1024} kB'
    print(s)
def vyrez(im, w, h, stred=(.5, .5)): return ImageOps.fit(im, (w, h), Image.LANCZOS, centering=stred)
def cast(im, x0, y0, x1, y1): return im.crop((round(x0 * im.width), round(y0 * im.height), round(x1 * im.width), round(y1 * im.height)))    # výrez v podieloch šírky a výšky
def sirky(im, meno, ws, q=74, avif=None):
    for w in ws: uloz(im.resize((w, round(w * im.height / im.width)), Image.LANCZOS), f'{meno}-{w}', q, avif)
def zdroj(m): return Image.open(os.path.join(ZDROJ, m)).convert('RGB')

STRED = {'vrbove': (.5, .32), 'beckov': (.5, .4), 'lod-trajan': (.55, .6)}                      # kam sa pozerať pri orezaní
if 'tipy' in ROB:
    d = os.path.join(WEB, 'foto')
    for f in sorted(os.listdir(d)):
        if not f.endswith('.jpg'): continue
        n = f[:-4]; im = ImageOps.exif_transpose(Image.open(os.path.join(d, f))); c = STRED.get(n, (.5, .5)); uloz(vyrez(im, 900, 600, c), 'tip/' + n, 72); uloz(vyrez(im, 152, 152, c), 'tip/' + n + '-s', 74)

if 'uvod' in ROB:
    J = json.load(open(os.path.join(MAPA, 'projekcia.json'), encoding='utf-8')); ok = Image.open(os.path.join(MAPA, 'okolie.webp')).convert('RGB'); V = J['okolie']['vyrezy']
    for s, w, q in (('pc', 1600, 66), ('tel', 900, 64)): v = V[s]; uloz(ok.crop((v['x'], v['y'], v['x'] + v['w'], v['y'] + v['h'])).resize((w, round(w * v['h'] / v['w'])), Image.LANCZOS), 'okolie-' + s, q)
    # náhľad odkazu na výlety (Messenger, WhatsApp): výrez mapy s trasami prvého výberu
    v = (330, 318, 1590, 980); m = 2; im = ok.crop(v).resize(((v[2] - v[0]) * m, (v[3] - v[1]) * m), Image.LANCZOS); d = ImageDraw.Draw(im); P = json.load(open(os.path.join(MAPA, 'premietnute.json'), encoding='utf-8')); X = lambda x, y: ((x - v[0]) * m, (y - v[1]) * m)
    for sirka, biela in ((11, True), (6, False)):
        for id, f in (('okolo-slnavy', '#7a28cf'), ('zelena-cesta', '#7a28cf'), ('beckov', '#7a28cf'), ('tematin-bezovec', '#1f63b5'), ('topolciansky-hrad', '#1f63b5')):
            for u in P['trasy'][id]: b = [X(*q) for q in zip(u[1::2], u[2::2])]; d.line(b, fill='#ffffff' if biela else f, width=sirka, joint='curve')
    x, y = X(*J['kemp']['okolie']); d.ellipse((x - 30, y - 30, x + 30, y + 30), fill='#17694a', outline='#ffffff', width=7); im.resize((1200, 630), Image.LANCZOS).save(os.path.join(OBR, 'nahlad-okolie.jpg'), quality=84, optimize=True)
    def najdi(s): return next((p for p in (os.path.join(MAPA, f'slovensko-{s}{k}.webp') for k in ('-2x', '')) if os.path.exists(p)), None)
    def model(im): a = np.asarray(im.resize((800, round(800 * im.height / im.width))).convert('RGB')).astype(int); r = np.flatnonzero(((a.max(2) - a.min(2)) > 26).sum(1) > 6); return r[0] / 800, r[-1] / 800 + .03                    # horný a dolný okraj modelu v násobkoch šírky, .03 je bočná stena
    def poloha(s):                                                                              # kemp v zábere: podiel šírky a výšky a koľko kilometrov má pri ňom šírka obrázka
        sys.path.insert(0, os.path.join(KEMPY, 'mapa-sk')); from mapa import proj
        S, (px, py), (x, y) = J['slovensko'][s], J['kemp']['slovensko_' + s], (float(v) for v in proj(J['kemp']['lat'], J['kemp']['lon'])); P = S['P']; w = P[8] * x + P[9] * y + P[10] * 160 + P[11]; return px / S['w'], py / S['h'], S['w'] * w / (P[0] - px * P[8]) / 1000
    a, b = najdi('pc'), najdi('tel')
    if a and b: im, it, kde, kdt = Image.open(a).convert('RGB'), Image.open(b).convert('RGB'), poloha('pc'), poloha('tel'); sirky(it, 'slovensko-tel', (720, 1120), 78, 58); tel = 'slovensko-tel-%d', (720, 1120)
    elif ZDROJ: im = it = zdroj('slovensko.png'); kde = kdt = (.2015, .604, 492); tel = 'slovensko-%d', (800, 1600)             # skúšobný obrázok, kým nie je hotový konečný
    else: sys.exit('Slovensko ešte nie je hotové: chýba web/mapa/slovensko-pc.webp a slovensko-tel.webp')
    ws = (800, 1600) + ((im.width,) if im.width > 1600 else ()); sirky(im, 'slovensko', ws, 78, 58); h0, h1 = model(im); t0, t1 = model(it); L = J.get('let') or {}
    f = lambda q: ' '.join(('%.4f' % v).lstrip('0') if v < 1 else '%.1f' % v for v in q); se = lambda m, w, e: ', '.join(f'obr/{m % x}.{e} {x}w' for x in w); video = ' data-film' if all(k in L and os.path.exists(os.path.join(MAPA, L[k]['subor'])) for k in ('pc', 'tel')) else ''
    r = f'<div class="ob ob-sk" data-pc="{f(kde)}" data-tel="{f(kdt)}"{video} style="--h0:{h0:.3f};--hv:{h1 - h0:.3f};--at:{it.width / it.height:.4f};--st:{(t0 + t1) / 2 + .015:.3f}"><picture>' + ''.join(f'<source media="(max-width: 899px)" type="image/{e}" srcset="{se(*tel, e)}" sizes="100vw">' for e in ('avif', 'webp')) + f'<source type="image/avif" srcset="{se("slovensko-%d", ws, "avif")}" sizes="86vw"><img src="obr/slovensko-1600.webp" srcset="{se("slovensko-%d", ws, "webp")}" sizes="86vw" width="1600" height="900" '
    p = os.path.join(WEB, 'index.html'); s = open(p, encoding='utf-8', newline='').read(); n, k = re.subn(r'<div class="ob ob-sk".*?(?=alt=")', lambda m: r, s, count=1, flags=re.S); assert k == 1, 'v index.html chýba riadok .ob-sk'
    n = re.sub(r'(<div class="ob ob-sk"[^\n]*?fetchpriority="high">)(</picture>)?</div>', r'\1</picture></div>', n, count=1); open(p, 'w', encoding='utf-8', newline='').write(n); print('index.html:', r[:r.index('<picture>')], 'zdroj', a or 'skúšobný')

if 'kemp' in ROB and ZDROJ:
    k = zdroj('kemp-uvod.png'); sirky(cast(k, .072, 0, .914, .8), 'kemp', (1200, 1800, 2560)); sirky(cast(k, .50, .0, .914, .736), 'kemp-tel', (720, 1100))        # posledný obraz letu: bazény, lúka a parcely, bez hotela a cesty
    vyrez(cast(k, .072, 0, .914, .8), 1200, 630, (.5, .3)).save(os.path.join(OBR, 'nahlad.jpg'), quality=82, optimize=True)                                       # náhľad odkazu na domovskú stránku
    sirky(cast(zdroj('plan-a.png'), .045, .05, 1, .905), 'plan', (1200, 2000, 2880), 72); sirky(cast(zdroj('plan-b.png'), .035, .215, .975, .86), 'plan-tel', (800, 1500), 72)      # kemp zhora pre body a deň v kempe
if 'miesta' in ROB and ZDROJ:                                                                  # parcely so zostavou hosťa (kempy/foto/zostavy.cjs, 1440 x 960)
    d = os.path.join(ZDROJ, 'zostavy'); Z = {'m': ('m18', {'stan': 'stan-2', 'autostan': 'autostan-4', 'karavan': 'karavan-7.5', 'obytne': 'obytne-7.5'}), 'l': ('l2', {'stan': 'stan-4', 'autostan': 'autostan-4', 'karavan': 'karavan-9.5', 'obytne': 'obytne-7.5'}), 'xl': ('xl2', {'stan': 'stan-4', 'autostan': 'autostan-4', 'karavan': 'karavan-9.5', 'obytne': 'obytne-7.5'}), 'v': ('a', {'stan': 'stan-2', 'autostan': 'autostan-4', 'karavan': 'karavan-6', 'obytne': 'obytne-6'})}
    for m, (id, z) in Z.items():
        for s, f in z.items():
            im = Image.open(os.path.join(d, f'{id}-{f}.png')).convert('RGB'); sirky(im, f'miesta/{m}-{s}', (720, 1280), 74)
            if m == 'm': uloz(vyrez(cast(im, .33, .2, .81, .68), 360, 240), f'miesta/s-{s}', 78)
if 'ostatne' in ROB and ZDROJ:
    uloz(Image.open(os.path.join(KEMPY, 'pullmann', 'fotky', 'e-7.webp')).convert('RGB').crop((470, 120, 1010, 480)), 'chatka', 80)
    k = zdroj('kemp-uvod.png'); x, y, w = round(k.width * .345), round(k.height * .06), round(k.width * .27); uloz(k.crop((x, y, x + w, y + round(w * 2 / 3))).resize((900, 600), Image.LANCZOS), 'ubytovna', 78)
    sirky(cast(Image.open(os.path.join(KEMPY, 'foto', 'out', 'leto-restauracia.png')).convert('RGB'), 0, .13, .72, .778), 'restauracia', (800, 1080), 76)
