# Malé fotky miest do zoznamu na stránke pre hostí: výrez zo záberu miesta s bielym obrysom parcely.
#   python kempy/foto/nahlady.py      -> kempy/pullmann/fotky/n/<id>.webp (480 × 360)
# Zo smerov 0–7 sa vezme ten, v ktorom je z plochy miesta vidieť najviac (mapa výšok pod 0,5 m) a slnko je za kamerou alebo zboku.
import json, os, numpy as np
from PIL import Image, ImageDraw
import pohlady as p
HERE = os.path.dirname(os.path.abspath(__file__)); DST = os.path.join(os.path.dirname(HERE), 'pullmann', 'fotky'); OUT = os.path.join(DST, 'n'); REZ = os.environ.get('ZDROJ') or os.path.join(HERE, 'out', 'rez')
F = json.load(open(os.path.join(DST, 'fotky.json'), encoding='utf-8')); os.makedirs(OUT, exist_ok=True)
C = json.load(open(os.path.join(os.path.dirname(HERE), 'pullmann', 'camp.json'), encoding='utf-8')); O, S = C['origin'], C['pxPerM']                     # rohy parciel ako na mape (camp.json)
def rohy(q):
    a = np.radians(q.get('ang', 0)); u, v = np.array([np.cos(a), np.sin(a)]) * q['w'] / 2, np.array([-np.sin(a), np.cos(a)]) * q['h'] / 2; c = np.array(q['c'])
    return [((x - O[0]) / S, -(y - O[1]) / S) for x, y in (c - u - v, c + u - v, c + u + v, c - u + v)]
OBR = {q['id']: rohy(q) for q in C['parcels']}
W, H, K = 480, 360, 3
for mid, m in F['miesta'].items():
    q = OBR.get(mid); chata = mid in p.CHATKY; m['c'] = [m['c'][0], -m['c'][1]]; m['eye'] = [[e[0], -e[2], e[1]] for e in m['eye']]; c = [*m['c'], 0]; best = None   # fotky.json má osi prehliadky (x, výška, juh)
    if len(mid) == 1: q = None                                                                                   # plocha bez čísla: miesto určí recepcia, preto bez obrysu
    for k in m['have'][:1 if chata else 8]:                                                                      # chatka: záber spredu na terasu
        v = np.asarray(Image.open(os.path.join(REZ, '%s-%d.v.png' % (mid.lower(), k))).convert('L'), np.float32); n = v.shape[0]
        uv = [p.premietni(m['eye'][k], c, F['tan'], (*a, 0)) for a in (q or [(m['c'][0] + dx, m['c'][1] + dy) for dx, dy in ((-5, -5), (5, -5), (5, 5), (-5, 5))])]
        maska = Image.new('L', (n, n)); ImageDraw.Draw(maska).polygon([(u * n, (1 - w) * n) for u, w in uv], fill=1); M = np.asarray(maska, bool)
        vid = float((v[M] < 29).mean()); xs = [u for u, w in uv]; sir = max(xs) - min(xs); s = vid + .12 * min(sir, .6)            # širšia strana k hosťovi
        if best is None or s > best[0]: best = (s, k, uv, vid)
    s, k, uv, vid = best; im = Image.open(os.path.join(REZ, '%s-%d.jpg' % (mid.lower(), k))).convert('RGB'); n = im.width
    P = [(u * n, (1 - w) * n) for u, w in uv]; x0, x1, y0, y1 = min(a[0] for a in P), max(a[0] for a in P), min(a[1] for a in P), max(a[1] for a in P)
    if q: w = max((x1 - x0) * 1.35, (y1 - y0) * 1.5 * W / H)
    else: w = n * (.72 if chata else .98)
    w = min(w, n); h = w * H / W; cx, cy = min(max((x0 + x1) / 2, w / 2), n - w / 2), min(max((y0 + y1) / 2 - h * .04, h / 2), n - h / 2)
    b = im.crop((int(cx - w / 2), int(cy - h / 2), int(cx + w / 2), int(cy + h / 2))).resize((W * K, H * K), Image.LANCZOS)
    if q:
        z = W * K / w; pts = [((a[0] - cx + w / 2) * z, (a[1] - cy + h / 2) * z) for a in P]; o = Image.new('RGBA', b.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
        d.polygon(pts, fill=(255, 255, 255, 34)); d.line(pts + pts[:2], fill=(255, 255, 255, 245), width=4 * K, joint='curve'); b = Image.alpha_composite(b.convert('RGBA'), o).convert('RGB')
    b.resize((W, H), Image.LANCZOS).save(os.path.join(OUT, mid.lower() + '.webp'), 'WEBP', quality=74, method=6)
    print(mid, k, '%.2f' % vid, end='  ')
print('\nspolu %.0f kB' % (sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)) / 1000))
