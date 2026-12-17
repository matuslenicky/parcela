# Okolie kempu z laserového skenu ÚGKK (DMR = teren, DMP = povrch) pre fotorealistickú scénu.
#   python kempy/foto/okolie.py kempy/pullmann kempy/_src/pullmann  ->  kempy/foto/out/okolie-<kemp>.npz
# z      výška terenu v metroch voči trávniku kempu (v kempe 0, koryto potoka podľa skenu)
# von    0 v kempe, 1 mimo neho (prechod materiálu tráva -> ortofoto), rieka = maska Váhu
# stromy [x px, y px, výška m, polomer koruny m] za plotom; kemp = opravené výšky stromov v kempe
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

camp, src = sys.argv[1], sys.argv[2]
slug = os.path.basename(camp.rstrip('/\\'))
D = json.load(open(next(p for p in (os.path.join(camp, f) for f in ('podklad-foto.json', 'camp.json')) if os.path.exists(p)), encoding='utf-8'))      # rovnaký podklad ako scena.py
CTX = json.load(open(os.path.join(camp, 'context-buildings.json'), encoding='utf-8'))
dmr = np.load(os.path.join(src, 'dmr.npy')); dmp = np.load(os.path.join(src, 'dmp.npy'))
N = dmr.shape[0]; K = 5.0                      # 1 bunka = 0,5 m = 5 px ortofota
dmr = np.where(np.isfinite(dmr), dmr, np.nanmedian(dmr)); nd = np.where(np.isfinite(dmp), dmp, dmr) - dmr
Z0 = 157.45

def mask(polys=(), lines=(), width=0):
    im = Image.new('L', (N, N)); d = ImageDraw.Draw(im)
    for p in polys: d.polygon([(x / K, y / K) for x, y in p], fill=255)
    for l in lines: d.line([(x / K, y / K) for x, y in l], fill=255, width=int(round(width / 0.5)), joint='curve')
    return im
def rect(b):
    if b.get('pts'): return b['pts']
    a = np.radians(b.get('ang', 0)); c, s = np.cos(a), np.sin(a); w, h = b['w'] / 2, b['d'] / 2
    return [[b['c'][0] + x * c - y * s, b['c'][1] + x * s + y * c] for x, y in ((-w, -h), (w, -h), (w, h), (-w, h))]

ins = mask([D['boundary']])
blur = lambda im, r: np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
w_in = np.clip(blur(ins.filter(ImageFilter.MaxFilter(9)), 5) * 1.6 - 0.3, 0, 1)
rel = dmr - Z0
z = rel * (1 - w_in)
# potok: v páse okolo osi platí skutočné koryto
st = mask([l['pts'] for l in D.get('lakes', [])], [w['pts'] for w in D.get('water', [])], 8.0)
w_st = np.clip(blur(st, 3) * 1.8 - 0.2, 0, 1)
z = z * (1 - w_st) + np.minimum(0, rel) * w_st
# rieka: rovná hladina 158,0 na západ od hrádze
riv = np.zeros((N, N), bool)
for i in range(N):
    over = np.where(dmr[i] > 158.35)[0]; e = over[0] if len(over) else N
    riv[i, :max(0, e - 1)] = np.abs(dmr[i, :max(0, e - 1)] - 158.0) < 0.12
z[riv] = 0.5

# stromy za plotom: lokálne maximá výšky nad terenom mimo budov a mimo hotela (v roku 2023 tam stál žeriav)
bld = mask([rect(b) for b in CTX] + [rect(b) for b in D['buildings']]).filter(ImageFilter.MaxFilter(7))
hot = mask([rect(b) for b in CTX if b['id'] in ('osm1307322833', 'osm1307980582')]).filter(ImageFilter.MaxFilter(61))
bad = (np.asarray(bld) > 0) | (np.asarray(ins.filter(ImageFilter.MaxFilter(5))) > 0) | riv
n = np.asarray(Image.fromarray(nd.astype(np.float32)).filter(ImageFilter.BoxBlur(1)) if False else nd, np.float32).copy()
pad = np.pad(n, 1, mode='edge'); sm = sum(pad[1 + a:N + 1 + a, 1 + b:N + 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)) / 9
sm[bad] = 0; sm[(np.asarray(hot) > 0) & (n > 18)] = 0; sm[n > 34] = 0
P = np.pad(sm, 2); mx = np.max([P[2 + a:N + 2 + a, 2 + b:N + 2 + b] for a in range(-2, 3) for b in range(-2, 3)], axis=0)
ij = np.argwhere((sm >= mx) & (sm > 3.2)); ij = ij[np.argsort(-sm[ij[:, 0], ij[:, 1]])]
used = np.zeros((N, N), bool); trees = []
for i, j in ij:
    if used[i, j]: continue
    h = float(n[max(0, i - 1):i + 2, max(0, j - 1):j + 2].max()); r = float(np.clip(h * 0.27, 1.6, 5.2)); k = int(r * 0.85 / 0.5)
    used[max(0, i - k):i + k + 1, max(0, j - k):j + k + 1] = True
    trees.append([j * K + 2.5, i * K + 2.5, h, r])
# výšky stromov v kempe: kde sken ukazuje viac než údaj v camp.json, platí sken
kemp = []
for t in D['trees']:
    i, j, k = int(t[1] / K), int(t[0] / K), max(2, int(t[2] / K * 0.8)); h = float(nd[i - k:i + k + 1, j - k:j + k + 1].max()); kemp.append(max(h, t[3] if len(t) > 3 and t[3] else 0))
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'okolie-%s.npz' % slug); os.makedirs(os.path.dirname(out), exist_ok=True)
np.savez_compressed(out, z=z.astype(np.float32), von=(1 - w_in).astype(np.float32), rieka=riv, stromy=np.array(trees, np.float32), kemp=np.array(kemp, np.float32))
print('teren', z.min().round(1), z.max().round(1), '| stromov za plotom', len(trees), '| rieka %.0f m2' % (riv.sum() / 4), '| v kempe', [round(x, 1) for x in kemp])
