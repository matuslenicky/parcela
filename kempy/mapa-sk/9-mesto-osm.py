# Mesto okolo kempu z OpenStreetMap: ulice (aj ako sieť na výpočet cesty), plochy, budovy, cyklotrasy a miesta (obchody, lekárne, pumpy…).
#   python kempy/mapa-sk/9-mesto-osm.py          -> _data/mesto-osm.pkl
import os, pickle, time
import osmium
from mapa import DATA, N
M = N['mesto']; B = M['vyber']; T0 = time.time()                                  # [západ, juh, východ, sever]
v = lambda lo, la: B[0] <= lo <= B[2] and B[1] <= la <= B[3]
KL = ('highway', 'railway', 'waterway', 'landuse', 'natural', 'leisure', 'amenity', 'shop', 'tourism', 'healthcare', 'office', 'craft', 'building', 'man_made', 'public_transport', 'historic', 'sport', 'route', 'place', 'barrier', 'bridge', 'aeroway', 'waterway', 'power', 'atm', 'emergency')
cesty, plochy, body, trasy = [], [], [], []; i = 0
for o in osmium.FileProcessor(os.path.join(DATA, 'slovakia-latest.osm.pbf')).with_areas(osmium.filter.KeyFilter(*KL)).with_filter(osmium.filter.KeyFilter(*KL)):
    i += 1
    if o.is_node():
        if v(o.location.lon, o.location.lat): body.append({'id': 'n%d' % o.id, 'lon': o.location.lon, 'lat': o.location.lat, 't': dict(o.tags)})
    elif o.is_way():
        if not len(o.nodes) or not o.nodes[0].location.valid(): continue
        a, b = o.nodes[0].location, o.nodes[len(o.nodes) // 2].location
        if not (v(a.lon, a.lat) or b.valid() and v(b.lon, b.lat)): continue
        t = dict(o.tags)
        if any(k in t for k in ('highway', 'railway', 'waterway', 'barrier', 'man_made', 'power', 'natural', 'aeroway')) : cesty.append({'id': o.id, 'n': [(q.ref, q.location.lon, q.location.lat) for q in o.nodes if q.location.valid()], 't': t})
    elif o.is_area():
        r = [[(q.lon, q.lat) for q in k] for k in o.outer_rings()]
        if not r or not v(*r[0][0]) and not v(*r[0][len(r[0]) // 2]): continue
        plochy.append({'id': ('w' if o.from_way() else 'r') + str(o.orig_id()), 'von': r, 'dnu': [[(q.lon, q.lat) for q in d] for k in o.outer_rings() for d in o.inner_rings(k)], 't': dict(o.tags)})
    elif o.is_relation() and o.tags.get('route') in ('bicycle', 'mtb', 'hiking', 'foot'): trasy.append({'id': o.id, 't': dict(o.tags), 'c': [m.ref for m in o.members if m.type == 'w']})
w = {c['id'] for c in cesty}; trasy = [t for t in trasy if any(m in w for m in t['c'])]
pickle.dump({'cesty': cesty, 'plochy': plochy, 'body': body, 'trasy': trasy}, open(os.path.join(DATA, 'mesto-osm.pkl'), 'wb')); print('%.0f s: cesty %d, plochy %d, body %d, znacene trasy %d' % (time.time() - T0, len(cesty), len(plochy), len(body), len(trasy)))
