# Letná obsadenosť pre fotozábery: ~2/3 parciel s karavanom, obytným autom alebo stanom a autom (náhodne, ale vždy rovnako).
#   python kempy/foto/zostava-leto.py kempy/pullmann kempy/foto/zostava-pullmann-leto.json M2,L5,M12   (posledné = voľné miesta, kde stojí kamera)
import json, os, random, sys

camp, out = sys.argv[1], sys.argv[2]
free = set((sys.argv[3] if len(sys.argv) > 3 else '').split(','))
D = json.load(open(next(p for p in (os.path.join(camp, f) for f in ('podklad-foto.json', 'camp.json')) if os.path.exists(p)), encoding='utf-8'))      # rovnaký podklad ako scena.py
base = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zostava-pullmann.json'), encoding='utf-8'))
taken = {z['parcel'] for z in base}
rng = random.Random(2027)
CARAVANS = ['hobby495', 'troll530', 'hobby720']
MOTORHOMES = ['sunlightt58', 'caradoa464', 'summit600', 'hymerbml890', 'boxstar630', 'california']
TENTS = ['vail4', 'bizon3', 'arpenaz41', 'darwin3', 'kukenam3', 'tent6']
CARS = ['octaviacombi', 'kodiaq', 'golf', 'duster', 'passat', 'touran', 'fabia', 'superbcombi', 'tucson', 'sportage', 'rav4', 'v60']
res = list(base)
for p in D['parcels']:
    if p['t'] not in ('M', 'L', 'XL') or p['id'] in free or p['id'] in taken: continue
    if rng.random() > 0.68: continue
    long_x = p['w'] >= p['h']; rot = 0 if long_x else 90
    kind = rng.choices(['caravan', 'motorhome', 'tent'], [0.5, 0.35, 0.15])[0]
    def at(along, across):          # posun v metroch po dĺžke a naprieč parcely
        return (along, across) if long_x else (across, along)
    if kind == 'tent':
        x, y = at(-1.2, 0.3); res.append({'parcel': p['id'], 'kind': 'tent', 'model': rng.choice(TENTS), 'x': x, 'y': y, 'rot': rot + 90})
        x, y = at(3.6, 0.6); res.append({'parcel': p['id'], 'kind': 'car', 'model': rng.choice(CARS), 'x': x, 'y': y, 'rot': rot})
        continue
    model = rng.choice(CARAVANS if kind == 'caravan' else MOTORHOMES)
    x, y = at(-0.8, 0.8); res.append({'parcel': p['id'], 'kind': kind, 'model': model, 'x': x, 'y': y, 'rot': rot + (180 if rng.random() < 0.5 else 0), 'awning': rng.random() < 0.6})
    if kind == 'caravan' or rng.random() < 0.3:
        x, y = at(3.9 if p['t'] != 'M' else 3.4, -1.9); res.append({'parcel': p['id'], 'kind': 'car', 'model': rng.choice(CARS), 'x': x, 'y': y, 'rot': rot})
# stany na stanových lúkach (plochy typu S okrem tých s kamerou)
for p in D['parcels']:
    if p['t'] != 'S' or p['id'] in free: continue
    w, h = p['w'] / D['pxPerM'], p['h'] / D['pxPerM']
    for k in range(max(2, int(w * h / 120))):
        res.append({'parcel': p['id'], 'kind': 'tent', 'model': rng.choice(TENTS), 'x': rng.uniform(-w / 2 + 3, w / 2 - 3), 'y': rng.uniform(-h / 2 + 3, h / 2 - 3), 'rot': rng.uniform(0, 360)})
json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(res), 'kusov na', len({z['parcel'] for z in res}), 'miestach')
