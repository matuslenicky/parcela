# Vyberie z OpenStreetMap (Geofabrik, slovakia-latest.osm.pbf) vrstvy pre 3D mapu a uloží ich v metroch nášho zobrazenia.
#   python kempy/mapa-sk/2-osm.py
# Výstup: _data/osm-plochy.npz (mnohouholníky s triedou), _data/osm-ciary.npz (rieky, cesty, železnice…), _data/osm-domy.npz (budovy v okolí),
# _data/hranica.npz (štátna hranica), _data/body.json (sídla, vrcholy, hrady na kontrolu premietania)
import json, os, sys, time
import numpy as np, osmium
from mapa import DATA, proj, rozsah_ok
PBF = os.path.join(DATA, 'slovakia-latest.osm.pbf'); T0 = time.time()

# triedy plôch: poradie = poradie kreslenia (neskoršia prekryje skoršiu)
TRIEDY = ['pole', 'luka', 'trava', 'sad', 'vinohrad', 'krovie', 'vresovisko', 'hole', 'mokrad', 'les', 'les_l', 'les_i', 'kosodrevina', 'skala', 'sutina', 'piesok', 'lom',
          'obytne', 'priemysel', 'zahrady', 'park', 'ihrisko', 'letisko', 'voda']
IDX = {n: i for i, n in enumerate(TRIEDY)}
LU = {'farmland': 'pole', 'meadow': 'luka', 'grass': 'trava', 'village_green': 'trava', 'recreation_ground': 'trava', 'orchard': 'sad', 'vineyard': 'vinohrad', 'forest': 'les', 'quarry': 'lom', 'landfill': 'lom',
      'residential': 'obytne', 'commercial': 'priemysel', 'industrial': 'priemysel', 'retail': 'priemysel', 'garages': 'priemysel', 'farmyard': 'priemysel', 'railway': 'priemysel', 'depot': 'priemysel', 'construction': 'priemysel', 'brownfield': 'priemysel',
      'allotments': 'zahrady', 'cemetery': 'park', 'plant_nursery': 'sad', 'greenhouse_horticulture': 'priemysel', 'education': 'obytne', 'institutional': 'obytne', 'religious': 'obytne', 'basin': 'voda', 'reservoir': 'voda', 'salt_pond': 'voda'}
NA = {'wood': 'les', 'grassland': 'hole', 'fell': 'hole', 'heath': 'vresovisko', 'scrub': 'krovie', 'bare_rock': 'skala', 'scree': 'sutina', 'shingle': 'sutina', 'rock': 'skala', 'sand': 'piesok', 'beach': 'piesok', 'wetland': 'mokrad', 'water': 'voda'}
LE = {'park': 'park', 'garden': 'park', 'golf_course': 'trava', 'pitch': 'ihrisko', 'stadium': 'ihrisko', 'sports_centre': 'park', 'swimming_pool': 'voda', 'nature_reserve': None}

def druh(k, t):                                                                # listnatý / ihličnatý les, kde to OSM vie
    if k != 'les': return k
    return {'broadleaved': 'les_l', 'deciduous': 'les_l', 'needleleaved': 'les_i', 'coniferous': 'les_i'}.get(t.get('leaf_type') or t.get('wood'), 'les')

def trieda(t):
    if 'natural' in t:
        k = NA.get(t['natural'])
        if k == 'krovie' and (t.get('scrub:species') or t.get('species') or '').lower().startswith('pinus mugo'): k = 'kosodrevina'
        if k == 'voda' and t.get('intermittent') == 'yes': k = 'mokrad'
        if k: return druh(k, t)
    if t.get('waterway') in ('riverbank', 'dock', 'canal') : return 'voda'
    if 'landuse' in t:
        k = LU.get(t['landuse'])
        if k: return druh(k, t)
    if 'leisure' in t: return LE.get(t['leisure'])
    if t.get('aeroway') in ('aerodrome', 'runway', 'apron'): return 'letisko'
    if t.get('landcover') == 'trees': return 'les'
    return None

CESTY = {'motorway': 0, 'motorway_link': 1, 'trunk': 2, 'trunk_link': 3, 'primary': 4, 'primary_link': 5, 'secondary': 6, 'secondary_link': 7, 'tertiary': 8, 'tertiary_link': 9, 'unclassified': 10, 'residential': 11, 'living_street': 12, 'service': 13,
         'track': 14, 'pedestrian': 15, 'cycleway': 16, 'footway': 17, 'path': 18, 'bridleway': 19}
VODY = {'river': 30, 'canal': 31, 'stream': 32, 'ditch': 33, 'drain': 34}
KOLAJE = {'rail': 40, 'narrow_gauge': 41, 'light_rail': 42, 'tram': 43}
INE = {'tree_row': 50, 'hedge': 51, 'cliff': 52, 'ridge': 53}
wkb = osmium.geom.WKBFactory()

class Sklad:                                                                 # súradnice do súvislých polí, aby sa ich do pamäte zmestili milióny
    def __init__(s): s.xy, s.dlz, s.tr, s.sk, s.id = [], [], [], [], []
    def pridaj(s, c, tr, sk, oid): s.xy.append(c.astype(np.float32)); s.dlz.append(len(c)); s.tr.append(tr); s.sk.append(sk); s.id.append(oid)
    def uloz(s, p, **k):
        ll = np.concatenate(s.xy); x, y = proj(ll[:, 1].astype(np.float64), ll[:, 0].astype(np.float64))
        np.savez(p, xy=np.stack([x, y], 1).astype(np.float32), zac=np.concatenate([[0], np.cumsum(s.dlz)]).astype(np.int64), trieda=np.array(s.tr, np.int16), skupina=np.array(s.sk, np.int64), id=np.array(s.id, np.int64), **k)
        print(os.path.basename(p), len(s.dlz), 'casti', len(ll), 'bodov', os.path.getsize(p) // 2 ** 20, 'MB', flush=True)

def kruhy(h):
    """WKB multipolygon -> zoznam (kruh, je_diera)"""
    b = bytes.fromhex(h); o = 5; n = int.from_bytes(b[o:o + 4], 'little'); o += 4; out = []
    for _ in range(n):
        o += 5; m = int.from_bytes(b[o:o + 4], 'little'); o += 4
        for j in range(m):
            k = int.from_bytes(b[o:o + 4], 'little'); o += 4; out.append((np.frombuffer(b, np.float64, k * 2, o).reshape(k, 2), j > 0)); o += k * 16
    return out
def ciara(h): b = bytes.fromhex(h); k = int.from_bytes(b[5:9], 'little'); return np.frombuffer(b, np.float64, k * 2, 9).reshape(k, 2)

x0, y0, x1, y1 = rozsah_ok(); from mapa import unproj
la, lo = unproj(np.array([x0, x1, x0, x1]), np.array([y0, y0, y1, y1])); B = lo.min() - .02, la.min() - .02, lo.max() + .02, la.max() + .02
vnutri = lambda c: B[0] <= c[0, 0] <= B[2] and B[1] <= c[0, 1] <= B[3]

P, C, D = Sklad(), Sklad(), Sklad(); hranica = None; body = []; sk = 0; vysky = []
KF = osmium.filter.KeyFilter('landuse', 'natural', 'waterway', 'leisure', 'aeroway', 'building', 'highway', 'railway', 'boundary', 'place', 'historic', 'landcover', 'barrier', 'tourism', 'man_made')
fp = osmium.FileProcessor(PBF).with_areas(KF).with_filter(KF)
i = 0
for o in fp:
    i += 1
    if i % 1000000 == 0: print('%d mil. prvkov, %.0f s' % (i // 1000000, time.time() - T0), flush=True)
    t = o.tags
    if o.is_node():
        k = 'place' if t.get('place') in ('city', 'town', 'village', 'suburb') else 'vrchol' if t.get('natural') == 'peak' else 'hrad' if t.get('historic') in ('castle', 'ruins', 'monument', 'memorial') and t.get('name') else None
        if k and t.get('name'): body.append({'k': k, 't': t.get('place') or t.get('historic') or 'peak', 'm': t['name'], 'lat': round(o.location.lat, 6), 'lon': round(o.location.lon, 6), 'ele': t.get('ele'), 'n': t.get('population')})
        continue
    if o.is_way():
        k = CESTY.get(t.get('highway'), VODY.get(t.get('waterway'), KOLAJE.get(t.get('railway'), INE.get(t.get('natural'), INE.get(t.get('barrier'))))))
        if k is None or len(o.nodes) < 2: continue
        if t.get('tunnel') in ('yes', 'culvert', 'building_passage', 'covered') and k < 50: continue
        if k >= 40 and k < 50 and t.get('service') in ('yard', 'siding', 'spur'): continue
        try: c = ciara(wkb.create_linestring(o))
        except Exception: continue
        if (k >= 10 and k < 30 or k in (32, 33, 34) or k >= 50) and not (vnutri(c) or vnutri(c[::-1])): continue
        sk += 1; C.pridaj(c, k, sk, o.id); continue
    if o.is_area():
        if t.get('boundary') == 'administrative' and t.get('admin_level') == '2' and (t.get('ISO3166-1') == 'SK' or t.get('ISO3166-1:alpha2') == 'SK' or t.get('name') == 'Slovensko'):
            hranica = kruhy(wkb.create_multipolygon(o)); print('hranica', [(len(c), d) for c, d in hranica][:5], flush=True); continue
        je_dom = 'building' in t and t['building'] != 'no'
        if je_dom:
            try: k = kruhy(wkb.create_multipolygon(o))
            except Exception: continue
            if not vnutri(k[0][0]): continue
            sk += 1; u = t.get('building:levels'); 
            try: hv = float(t.get('height', '').replace('m', '').strip()) if t.get('height') else float(u) * 3 + 2 if u else 0
            except ValueError: hv = 0
            for c, di in k: D.pridaj(c, 1 if di else 0, sk, o.orig_id()); vysky.append(hv)
            if t.get('historic') in ('castle', 'ruins') and t.get('name'): c = k[0][0].mean(0); body.append({'k': 'hrad', 't': t['historic'], 'm': t['name'], 'lat': round(float(c[1]), 6), 'lon': round(float(c[0]), 6), 'ele': None, 'n': None})
            continue
        tr = trieda(t)
        if t.get('historic') in ('castle', 'ruins') and t.get('name'):
            c = kruhy(wkb.create_multipolygon(o))[0][0].mean(0); body.append({'k': 'hrad', 't': t['historic'], 'm': t['name'], 'lat': round(float(c[1]), 6), 'lon': round(float(c[0]), 6), 'ele': None, 'n': None})
        if tr is None: continue
        try: k = kruhy(wkb.create_multipolygon(o))
        except Exception: continue
        sk += 1
        for c, di in k: P.pridaj(c, IDX[tr] + (100 if di else 0), sk, o.orig_id())
print('koniec citania %.0f s, prvkov %d' % (time.time() - T0, i), flush=True)
P.uloz(os.path.join(DATA, 'osm-plochy.npz'), nazvy=np.array(TRIEDY)); C.uloz(os.path.join(DATA, 'osm-ciary.npz')); D.uloz(os.path.join(DATA, 'osm-domy.npz'), vyska=np.array(vysky, np.float32))
h = max((c for c, d in hranica if not d), key=len); x, y = proj(h[:, 1], h[:, 0]); np.savez(os.path.join(DATA, 'hranica.npz'), xy=np.stack([x, y], 1))
json.dump(body, open(os.path.join(DATA, 'body.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print('hotovo %.0f s, bodov %d' % (time.time() - T0, len(body)), flush=True)
