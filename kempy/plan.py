"""Pôdorys kempu pre Recepciu a mapku pre hosťa: záber zhora (kemp8 + ostré diely) orezaný na areál, obrysy miest a cesta autom od vjazdu ku každému miestu.
python kempy/plan.py <slug>   ->  kempy/<slug>/plan.webp (1600 px), plan-s.webp (800 px), plan.js (window.PLAN = {w, h, miesta: {id: {o: obrys, c: stred, l: popis, cesta}}, body})
Súradnice v plan.js sú v pixeloch obrázka 1600 px (celé čísla). Obrysy ležia na zemi, prepočet je presná projekcia kamery záberu.
Cesta: najkratšia trasa po asfalte a štrku z modelu (camp.json roads, areas), po tráve len posledné metre; potok sa autom dá prejsť len tam, kde cez neho ide cesta."""
import heapq, json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); DIR = os.path.join(HERE, sys.argv[1]); F = os.path.join(DIR, 'fotky')
C = json.load(open(os.path.join(DIR, 'camp.json'), encoding='utf-8')); M = json.load(open(os.path.join(F, 'fotky.json'), encoding='utf-8'))['prehlad']
S, (OX, OY), top = C['pxPerM'], C['origin'], M['smery'][-1]
E, T = np.array(top['eye'], float), np.array(M['ciel'], float)
f = (T - E) / np.linalg.norm(T - E); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f); tan = M['tan']
D = top['diely']; RES = D['res']

def world(p): return np.array([(p[0] - OX) / S, 0.05, (p[1] - OY) / S])
def pix(p):   # bod modelu (px plánu) -> pixel virtuálneho obrázka RES x RES
    d = world(p) - E; k = d @ f * tan
    return (d @ r / k + 1) / 2 * RES, (1 - d @ u / k) / 2 * RES

# ---------- obrázok: 2 x 2 ostré diely, zvyšok z celého záberu ----------
base = Image.open(os.path.join(F, top['img'] + '.webp')).convert('RGB').resize((RES, RES), Image.LANCZOS)
for i in range(D['n']):
    for j in range(D['n']):
        t = Image.open(os.path.join(F, '%s-%d%d.webp' % (top['img'], i, j))).convert('RGB'); base.paste(t, (D['x0'] + i * D['px'], RES - D['y0'] - (j + 1) * D['px']))   # diely sa číslujú zdola (súradnice výrezu v Blenderi)
xs, ys = [p[0] for p in C['boundary']], [p[1] for p in C['boundary']]
a, b = pix((min(xs) - 40, min(ys) - 40)), pix((max(xs) + 40, max(ys) + 40)); box = [max(0, int(a[0])), max(0, int(a[1])), min(RES, int(b[0])), min(RES, int(b[1]))]
W = 1600; K = W / (box[2] - box[0]); H = round((box[3] - box[1]) * K)
im = base.crop(box).resize((W, H), Image.LANCZOS)
im.save(os.path.join(DIR, 'plan.webp'), quality=80, method=6); im.resize((800, round(H / 2)), Image.LANCZOS).save(os.path.join(DIR, 'plan-s.webp'), quality=76, method=6)
def P(p): q = pix(p); return [round((q[0] - box[0]) * K), round((q[1] - box[1]) * K)]

# ---------- trasa autom: mriežka 0,5 m ----------
CELL = 5; X0, Y0, X1, Y1 = C['extent']; GW, GH = (X1 - X0) // CELL, (Y1 - Y0) // CELL
def mask(draw): m = Image.new('L', (GW, GH), 0); draw(ImageDraw.Draw(m)); return np.array(m) > 0
g = lambda p: ((p[0] - X0) / CELL, (p[1] - Y0) / CELL)
def rect(q, pad=0):
    w, h, an = q['w'] / 2 + pad, q['h' if 'h' in q else 'd'] / 2 + pad, math.radians(q.get('ang', 0)); c = q['c']
    return [(c[0] + x * math.cos(an) - y * math.sin(an), c[1] + x * math.sin(an) + y * math.cos(an)) for x, y in ((-w, -h), (w, -h), (w, h), (-w, h))]
def lines(dr, pts, w):
    q = [g(p) for p in pts]; dr.line(q, fill=255, width=max(1, round(w / CELL)))
    for x, y in q: dr.ellipse([x - w / CELL / 2, y - w / CELL / 2, x + w / CELL / 2, y + w / CELL / 2], fill=255)
drive = mask(lambda d: ([lines(d, q['pts'], q['w']) for q in C['roads'] if q['kind'] in ('asphalt', 'gravel') and not q.get('context')], [d.polygon([g(p) for p in q['pts']], fill=255) for q in C['areas'] if q['kind'] in ('asphalt', 'gravel')]))
water = mask(lambda d: ([lines(d, w['pts'], w['w']) for w in C['water']], [d.polygon([g(p) for p in w['pts']], fill=255) for w in C.get('lakes', [])]))
solid = mask(lambda d: [d.polygon([g(p) for p in rect({**q, 'h': q['d']}, 4)], fill=255) for q in C['buildings']])
fence = mask(lambda d: [lines(d, q['pts'], 8) for q in C['hedges'] + C.get('fences', [])])
units = {}
for p in C['parcels'] + C.get('lodges', []):
    units[p['id']] = {'t': p['t'], 'c': p['c'], 'o': p['pts'] if p.get('pts') else rect(p)}
taken = mask(lambda d: [d.polygon([g(p) for p in q['o']], fill=255) for k, q in units.items()])
# stred cesty je lacnejší než okraj, trasa preto nejde po krajnici
midw, e = np.zeros((GH, GW)), drive.copy()
for _ in range(5):
    midw += e; q = np.pad(e, 1); e = q[1:-1, 1:-1] & q[:-2, 1:-1] & q[2:, 1:-1] & q[1:-1, :-2] & q[1:-1, 2:]
cost = np.where(drive, 1.9 - 0.18 * midw, 7.0); cost[taken & ~drive] = 30; cost[(water | fence) & ~drive] = 1e6; cost[solid] = 1e6
gate = next(q for q in C['roads'] if q['name'] == 'vjazd')['pts'][-2]
def search(src):
    dist = np.full((GH, GW), np.inf); prev = {}; x, y = map(int, g(src)); dist[y, x] = 0; Q = [(0, x, y)]
    while Q:
        d0, x, y = heapq.heappop(Q)
        if d0 > dist[y, x]: continue
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                nx, ny = x + dx, y + dy
                if (dx or dy) and 0 <= nx < GW and 0 <= ny < GH:
                    n = d0 + cost[ny, nx] * math.hypot(dx, dy)
                    if n < dist[ny, nx]: dist[ny, nx] = n; prev[nx, ny] = (x, y); heapq.heappush(Q, (n, nx, ny))
    return dist, prev
dist, prev = search(gate)
def rdp(p, eps):
    if len(p) < 3: return p
    (x0, y0), (x1, y1) = p[0], p[-1]; L = math.hypot(x1 - x0, y1 - y0) or 1
    ds = [abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / L for x, y in p]; i = max(range(len(p)), key=ds.__getitem__)
    return rdp(p[:i + 1], eps)[:-1] + rdp(p[i:], eps) if ds[i] > eps else [p[0], p[-1]]
def inside(p, q):
    c = False
    for i in range(len(q)):
        (ax, ay), (bx, by) = q[i], q[i - 1]
        if (ay > p[1]) != (by > p[1]) and p[0] < (bx - ax) * (p[1] - ay) / (by - ay) + ax: c = not c
    return c
out = {}
for k, q in units.items():
    # cieľ: bod miesta najbližšie k ceste (vjazd na parcelu), cesta končí na jeho hranici
    cells = [(int(x), int(y)) for y in range(GH) for x in range(GW) if inside((X0 + (x + .5) * CELL, Y0 + (y + .5) * CELL), q['o'])]
    if q['t'] in ('CH', 'U'):
        ring = [(x + dx, y + dy) for x, y in cells for dx in range(-4, 5) for dy in range(-4, 5)]; cells = [c for c in set(ring) if 0 <= c[0] < GW and 0 <= c[1] < GH and cost[c[1], c[0]] < 100]
    e = min(cells, key=lambda c: dist[c[1], c[0]]); path = [e]
    while path[-1] in prev: path.append(prev[path[-1]])
    path = [(X0 + (x + .5) * CELL, Y0 + (y + .5) * CELL) for x, y in reversed(path)]; m = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(path, path[1:])) / S
    out[k] = {'t': q['t'], 'o': [P(p) for p in q['o']], 'c': P(q['c']), 'cesta': [P(p) for p in rdp(path, 5)], 'm': round(m / 10) * 10}
WT = C.get('walkTo', {}); body = {k: P(v) for k, v in WT.items()}; body['vjazd'] = P(gate)
js = '/* pôdorys kempu, vyrobené: python kempy/plan.py %s */\nwindow.PLAN = %s;\n' % (sys.argv[1], json.dumps({'w': W, 'h': H, 'miesta': out, 'body': body}, ensure_ascii=False, separators=(',', ':')))
open(os.path.join(DIR, 'plan.js'), 'w', encoding='utf-8', newline='\n').write(js)
print('plan', W, H, os.path.getsize(os.path.join(DIR, 'plan.webp')) // 1024, 'kB,', os.path.getsize(os.path.join(DIR, 'plan-s.webp')) // 1024, 'kB, plan.js', len(js) // 1024, 'kB')
if len(sys.argv) > 2:   # kontrolný obrázok: obrysy a trasy
    d = ImageDraw.Draw(im)
    for k, q in out.items(): d.polygon([tuple(p) for p in q['o']], outline=(255, 255, 255)); d.line([tuple(p) for p in q['cesta']], fill=(255, 60, 0) if q['t'] in ('XL', 'L') else (0, 90, 255) if q['t'] == 'M' else (255, 0, 200), width=4); d.text(tuple(q['c']), k, fill=(255, 255, 0))
    for k, q in body.items(): d.ellipse([q[0] - 8, q[1] - 8, q[0] + 8, q[1] + 8], fill=(255, 0, 0)); d.text((q[0] + 10, q[1]), k, fill=(255, 0, 0))
    im.save(sys.argv[2], quality=85)
