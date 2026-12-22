# Povrch okolia kempu: python kempy/foto/orto.py kempy/_src/<kemp> kempy/foto/out/orto-<kemp>.jpg
# Ortofotka má v sebe tiene, koruny, žeriav a stavenisko, na trojrozmernom teréne z nej ostávali biele šmuhy. Preto (22. 12. 2026) z nej ostáva len hrádza
# pri Váhu a mapa lesa; cesty, chodníky a parkoviská sa nakreslia presne z OpenStreetMap (osm_local.json, ODbL). 1 px = 0,1 m, 4400 × 4400.
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
Image.MAX_IMAGE_PIXELS = None
SRC, VON = sys.argv[1], sys.argv[2]; N = 4400; H = N // 2
im = Image.open(os.path.join(SRC, 'orto.jpg')).convert('RGB').resize((H, H), Image.LANCZOS); a = np.asarray(im, np.float32) / 255
r, g, b = a[..., 0], a[..., 1], a[..., 2]; lum = .3 * r + .59 * g + .11 * b; sat = np.max(a, 2) - np.min(a, 2)
zle = (lum < .37) | (b > r * 1.04) & (lum < .75) | (b > r * 1.15)                                      # tieň a voda aj na hrádzi
yy, xx = np.mgrid[0:H, 0:H].astype(np.float32) * 2
breh = 2160 + 10 * (-16 + (np.minimum((1800 - yy) / 10, 180) - 180) * .436)                             # brehová čiara Váhu ako v detaily.py (shore)
zle |= (xx > breh + 235) | (lum > .62) & (sat < .13)                                                                                  # ďalej od rieky než päta hrádze sa z ortofota neberie nič
R = lambda m, s: np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(s)), np.float32)[..., None] / 255
m = np.asarray(Image.fromarray((zle * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(5)), np.float32)[..., None] / 255
q = np.random.default_rng(4); sum_ = lambda vr: sum(np.asarray(Image.fromarray((q.random((s, s)) * 255).astype(np.uint8)).resize((H, H), Image.BICUBIC), np.float32) / 255 * w for s, w in vr)[..., None]
n = sum_(((24, .5), (110, .3), (700, .2))); trava = np.array([.36, .45, .22]) * (1 - n) + np.array([.50, .54, .30]) * n
les = np.clip(R((lum < .36) & (g >= b) & (xx > breh + 235), 9) * 1.7 - .35, 0, 1) * (.75 + .25 * n)       # pod korunami lesa a v záhradách tmavšia zem
trava = trava * (1 - les * .78) + np.array([.21, .25, .13]) * les * .78
out = a * (1 - m) + trava * m
# ---- spevnené plochy v plnom rozlíšení
O = json.load(open(os.path.join(SRC, 'osm_local.json'), encoding='utf-8')); WAY = {w['id']: w for w in O['ways']}; px = lambda p: ((p[0] - 708808) * 10, (5384466 - p[1]) * 10)
out = np.asarray(Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32) / 255
jem = np.asarray(Image.fromarray((q.random((N // 2, N // 2)) * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32)[..., None] / 255; vel = np.asarray(Image.fromarray((q.random((90, 90)) * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32)[..., None] / 255
def vrstva(farba, mek=1.2, kry=1.0, sum_j=.05, polia=(), ciary=(), rozpad=0):                            # polia = mnohouholníky, ciary = (body, šírka px); rozpad = prerastanie trávou
    global out
    M = Image.new('L', (N, N)); d = ImageDraw.Draw(M)
    for p in polia: d.polygon([tuple(v) for v in p], fill=255)
    for p, w in ciary:
        d.line([tuple(v) for v in p], fill=255, width=int(round(w)), joint='curve')
        for v in p: d.ellipse([v[0] - w / 2, v[1] - w / 2, v[0] + w / 2, v[1] + w / 2], fill=255)
    k = np.asarray(M.filter(ImageFilter.GaussianBlur(mek)), np.float32)[..., None] / 255 * kry
    if rozpad: k = k * np.clip(1 - rozpad * (vel * .8 + jem * .5 - .25), 0, 1)
    c = np.array(farba) * (1 + (jem - .5) * 2 * sum_j + (vel - .5) * sum_j * 2); out = out * (1 - k) + c * k
def cesta(i): return [px(p) for p in WAY[i]['xy']]
ASF, ASF2, DL, STRK, CHOD = (.50, .497, .485), (.53, .525, .51), (.60, .585, .55), (.60, .57, .50), (.57, .56, .54)
HL = 4881813; hl = cesta(HL)
def na_y(c, y):                                                                                           # x stredu cesty na danom y
    for p, s in zip(c, c[1:]):
        if min(p[1], s[1]) <= y <= max(p[1], s[1]) and p[1] != s[1]: return p[0] + (s[0] - p[0]) * (y - p[1]) / (s[1] - p[1])
POSUN = {y: s - na_y(hl, y) for y, s in ((1000, 2780), (2290, 2951))}                                      # stred vozovky modelu (susedia.py) mínus stred z mapy
def hlavna(y): y0, y1 = 1000, 2290; k = POSUN[y0] if y < y0 else POSUN[y1] if y > y1 else POSUN[y0] + (POSUN[y1] - POSUN[y0]) * (y - y0) / (y1 - y0); return na_y(hl, y) + k
os_ = [(hlavna(y), y) for y in range(-20, 4430, 10) if na_y(hl, y)]
if __name__ == '__main__':
    print('posun hlavnej cesty', POSUN)
    # dvor hál severne od kempu a okolie hotela
    vrstva(STRK, 9, .85, .06, polia=[[(1995, 1160), (2185, 690), (2150, 610), (2290, 250), (2385, 905), (2470, 895), (2690, 930), (2712, 1080), (2270, 1062), (2120, 1072)]], rozpad=.9)
    vrstva(DL, 3, .95, .05, polia=[[(1400, 1861), (1570, 2016), (1611, 2070), (1634, 2127), (1640, 2157), (1660, 2640), (1790, 2650), (1772, 2400), (1732, 2255), (1716, 2165), (1665, 1960), (1560, 1870), (1440, 1800)]])
    vrstva(ASF2, 3, 1, .05, polia=[[(1090, 2650), (1760, 2640), (1900, 2690), (1900, 2745), (1400, 2765), (1100, 2745)]])
    vrstva(ASF2, 2.5, 1, .05, polia=[cesta(i) for i in (840109513, 1393648352, 1451969534)])
    # cesty podľa mapy: bočné ulice, príjazdy, chodníky
    vrstva(CHOD, 1.5, 1, .04, ciary=[(cesta(i), 16) for i in (1466432302, 1466432303, 1466432304, 1532056813, 1532056814)])
    vrstva((.55, .50, .41), 4, .8, .06, ciary=[(cesta(i), 22) for i in (405424354, 1393648351)], rozpad=.7)
    vrstva(CHOD, 1.5, 1, .04, ciary=[(cesta(430076969), 26)])                                              # cyklotrasa na hrádzi
    vrstva(DL, 2, 1, .05, ciary=[(cesta(i), 52) for i in (54510947, 781360700)])
    vrstva(ASF2, 2, 1, .05, ciary=[(cesta(i), 56 if WAY[i]['tags'].get('name') == 'Odborárska' else 38) for i in (54510925, 54510934, 54511035, 303196964, 303196984, 333237085, 333237086, 405424350, 405424352, 405424353, 781360698, 1307322832)])
    # hlavná cesta: chodník, vozovka, krajnice a čiary; pri kempe (y 1000 – 2290) ju kryje model zo susedia.py
    vrstva(CHOD, 1.5, 1, .04, ciary=[([(x - 60, y) for x, y in os_], 20)]); vrstva(STRK, 5, .8, .06, ciary=[([(x + 12, y) for x, y in os_], 118)], rozpad=.6); vrstva(ASF, 1.5, 1, .04, ciary=[(os_, 96)])
    vrstva((.84, .84, .81), .8, .9, .02, ciary=[([(x + d, y) for x, y in os_], 2) for d in (-43, 43)] + [([(x, y) for x, y in os_[i:i + 4]], 2) for i in range(0, len(os_) - 4, 9)])
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(VON, quality=92); print('ok', VON)
