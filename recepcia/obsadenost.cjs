// Obsadenosť pre web pre hostí z čerstvých vzorových údajov Recepcie (seed v index.html):
//   node recepcia/obsadenost.cjs [cieľový súbor]
// Web číta tento súbor, kým Recepcia v prehliadači ešte nebola otvorená; potom berie obsadenosť z úložiska prehliadača
// (kľúč mlt-obsadenost-v1, zapisuje ho Recepcia po každom uložení, funkcia occupancy). Po zmene vzorových údajov skript treba pustiť znova.
const fs = require('fs'), path = require('path');
const out = process.argv[2] || path.join(__dirname, '../kempy/pullmann/obsadenost.json');
const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8').replace(/\r/g, '');
const from = html.indexOf("'use strict';"), to = html.lastIndexOf('/*', html.indexOf('\n   Rozhranie\n'));   // údaje a pravidlá, bez rozhrania
if (from < 0 || to < from) throw new Error('index.html má iný tvar, časť s údajmi sa nenašla');
const none = { addEventListener() {}, getItem: () => null, setItem() {}, removeItem() {}, search: '' };
const o = new Function('window', 'location', 'localStorage', 'document', html.slice(from, to) + '\nDB = seed(); return { occ: occupancy(), parcels: PARCELS.map(u => u.id) };')(none, none, none, none);
fs.writeFileSync(out, JSON.stringify(o.occ));
const free = (a, b) => o.parcels.filter(id => !(o.occ.miesta[id] || []).concat(o.occ.zatvorene[id] || []).some(x => x[0] < b && a < x[1]));
console.log(out, Math.round(JSON.stringify(o.occ).length / 1024) + ' kB');
for (const [a, b] of [['2027-07-14', '2027-07-15'], ['2027-07-16', '2027-07-19']]) { const f = free(a, b); console.log(a + ' – ' + b + ': voľných parciel ' + f.length + ' z ' + o.parcels.length + ' (' + f.join(', ') + ')'); }
