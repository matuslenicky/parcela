# Zapíše premietanie pre web: projekcia.json (zobrazenie, matice kamier, výrezy) a výškové mriežky ako bezstratové WebP.
#   python kempy/mapa-sk/6-projekcia.py
import json, math, os
import numpy as np
from PIL import Image
import kamery
from mapa import DATA, E, F, HERE, KX, KY, N, NK, A as A_, RHO0, Z
from rastre import vzorka
WEB = os.path.normpath(os.path.join(HERE, '..', N['kemp']['slug'], 'web', 'mapa')); os.makedirs(WEB, exist_ok=True); EX = N['vzhlad']['ex']; U = kamery.U
W, H = 1920, 1408                                                                      # základný obraz okolia; počítač a telefón sú jeho výrezy

def pohlad(k, w, h):
    M = kamery.matica(k, w, h, EX); s, c = math.radians(k['sklon']), math.radians(k['kurz']); f = np.array([math.sin(c) * math.cos(s), math.cos(c) * math.cos(s), -math.sin(s)]); oko = (np.array(k['ciel']) - f * k['vzd']) * U
    q = lambda a: [float('%.10g' % v) for v in np.asarray(a).ravel()]; return {'w': w, 'h': h, 'P': q(M), 'inv': q(np.linalg.inv(M[:, :3]) * U), 'oko': q(oko)}

def uzly(v): d = np.load(os.path.join(DATA, 'scena', v + '-uzly.npz')); z, g = d['z'], float(d['g']); x0, y0 = float(d['x0']), float(d['y0']); return z, x0, y0, g, lambda x, y: vzorka(z[::-1], (x0 - g / 2, 0, 0, y0 + (z.shape[0] - .5) * g), g, x, y)

def vysky(v, krok, r, meno):
    z, x0, y0, g, teren = uzly(v); n = round(krok / g); a = max(0, int((r[0] - x0) // krok)), max(0, int((r[1] - y0) // krok)), int(-((x0 - r[2]) // krok)), int(-((y0 - r[3]) // krok))
    q = z[::n, ::n][a[1]:a[3] + 1, a[0]:a[2] + 1]; mn, mx = float(q.min()), float(q.max()); diel = (mx - mn) / 255; b = np.round((q - mn) / diel).astype(np.uint8)[::-1]
    p = os.path.join(WEB, meno); Image.fromarray(np.repeat(b[..., None], 3, 2)).save(p, lossless=True, quality=100, method=6); assert (np.asarray(Image.open(p).convert('RGB'))[..., 0] == b).all()
    o = {'subor': meno, 'w': b.shape[1], 'h': b.shape[0], 'x0': x0 + a[0] * krok, 'y1': y0 + (a[1] + b.shape[0] - 1) * krok, 'krok': krok, 'min': round(mn, 2), 'diel': round(diel, 5)}
    q = np.random.default_rng(1); X, Y = q.uniform(o['x0'], o['x0'] + (o['w'] - 1) * krok, 200000), q.uniform(o['y1'] - (o['h'] - 1) * krok, o['y1'], 200000)      # chyba oproti skutočnej sieti modelu
    e = np.abs(vzorka(b.astype(np.float32), (o['x0'] - krok / 2, 0, 0, o['y1'] + krok / 2), krok, X, Y) * diel + mn - teren(X, Y)); print(meno, b.shape, os.path.getsize(p) // 1024, 'kB, chyba vysky: stredna %.1f m, 95 %% do %.1f m, najviac %.0f m' % (e.mean(), np.percentile(e, 95), e.max())); return o

def pata(k, w, h):
    """obdĺžnik na zemi, ktorý vidno na obraze (s rezervou)"""
    M = kamery.matica(k, w, h, EX); I = np.linalg.inv(np.c_[M[:, :2], M[:, 3]]); p = np.array([I @ [x, y, 1] for x in (0, w) for y in (0, h)]); p = p[:, :2] / p[:, 2:]; return p[:, 0].min() - 1000, p[:, 1].min() - 5000, p[:, 0].max() + 1000, p[:, 1].max() + 1000

ko, ks, kt = kamery.okolie(), kamery.slovensko(16 / 9), kamery.slovensko(4 / 5); TW, TH = kamery.TEL
J = {'kemp': {'lat': N['kemp']['lat'], 'lon': N['kemp']['lon']}, 'prevysenie': EX, 'zobrazenie': {'popis': Z['popis'], 'n': NK, 'af': A_ * F, 'r0': RHO0, 'lon0': Z['lon0'], 'e': E},
     'okolie': {**pohlad(ko, W, H), 'vyrezy': {'pc': {'x': 0, 'y': (H - 1080) // 2, 'w': W, 'h': 1080}, 'tel': {'x': (W - TW) // 2, 'y': (H - TH) // 2, 'w': TW, 'h': TH}}, 'vysky': vysky('ok', 100, pata(ko, W, H), 'okolie-vysky.webp')},
     'slovensko': {'pc': pohlad(ks, 1920, 1080), 'tel': pohlad(kt, TW, TH), 'vysky': vysky('sk', 1000, (-214000, -108000, 214000, 106000), 'slovensko-vysky.webp')}}
z = float(uzly('ok')[4](KX, KY)); kemp = lambda P: (lambda p: [round(float(p[0] / p[2]), 2), round(float(p[1] / p[2]), 2)])(np.array(P).reshape(3, 4) @ [KX, KY, z, 1])
k = kemp(J['okolie']['P']); v = J['okolie']['vyrezy']; J['kemp'].update({'okolie': k, 'okolie_pc': [round(k[0] - v['pc']['x'], 2), round(k[1] - v['pc']['y'], 2)], 'okolie_tel': [round(k[0] - v['tel']['x'], 2), round(k[1] - v['tel']['y'], 2)], 'slovensko_pc': kemp(J['slovensko']['pc']['P']), 'slovensko_tel': kemp(J['slovensko']['tel']['P'])})
p = os.path.join(WEB, 'projekcia.json')
if os.path.exists(p): S = json.load(open(p, encoding='utf-8')); J.update({q: S[q] for q in ('let', 'dlazdice') if q in S})       # časti, ktoré zapisujú iné skripty, ostanú
json.dump(J, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':')); print('projekcia.json', os.path.getsize(p), 'B'); print('kemp', J['kemp'])
