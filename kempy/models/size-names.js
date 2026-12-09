// Všeobecné názvy vecí v „izbe parcely“: hosť nevyberá konkrétny model, len druh a veľkosť (menší hatchback, väčšie SUV, stredný karavan).
// Poradie v rámci druhu určuje pri vozidlách dĺžka, pri stanoch, prístreškoch a vybavení zabratá plocha. Používa ho build-catalog.js;
// spustený priamo prepíše názvy v už hotovom viewer/catalog.json bez Blendera a zoradí ponuku od najmenšieho:
//   node kempy/models/size-names.js   (s --print len vypíše)   potom  node kempy/build-viewer.js <kemp>
'use strict';
// druh veci podľa kategórie: podstatné meno a jeho rod (m, f, n)
const NOUN = {
  small: ['mestské auto', 'n'], hatch: ['hatchback', 'm'], sedan: ['sedan', 'm'], kombi: ['kombi', 'n'], suv: ['SUV', 'n'], mpv: ['MPV', 'n'], pickup: ['pick-up', 'm'],
  van: ['dodávka', 'f'], minibus: ['dodávka', 'f'], campervan: ['obytná dodávka', 'f'], motorhome: ['obytné auto', 'n'], caravan: ['karavan', 'm'],
  tent23: ['stan', 'm'], tentfam: ['rodinný stan', 'm'], rooftent: ['strešný stan', 'm'],
  awning: ['markíza', 'f'], awningtent: ['predstan', 'm'], gazebo: ['altánok', 'm'], grill: ['gril', 'm'], pool: ['bazén', 'm'],
};
// veci, ktoré sa nelíšia len veľkosťou, majú vlastný opisný názov (bez značky)
const FIXED = {
  set2: 'Stôl a 2 stoličky', set4: 'Stôl a 4 stoličky', set6: 'Stôl a 6 stoličiek', bike20: 'Detský bicykel', bike29: 'Bicykel', cargobike: 'Nákladný bicykel',
  lounger: 'Ležadlo', loungers2: 'Dve ležadlá so stolíkom', hammock: 'Hojdacia sieť so stojanom', tarp3: 'Plachta 3 × 3 m', tarp4: 'Plachta 4 × 3 m',
};
const ADJ = { m: ['Malý', 'Menší', 'Stredný', 'Väčší', 'Veľký'], f: ['Malá', 'Menšia', 'Stredná', 'Väčšia', 'Veľká'], n: ['Malé', 'Menšie', 'Stredné', 'Väčšie', 'Veľké'] };
const PICK = { 2: [1, 3], 3: [1, 2, 3], 4: [0, 2, 3, 4], 5: [0, 1, 2, 3, 4] };   // ktoré stupne sa použijú pri danom počte vecí jedného druhu
const VEHICLE = new Set(['small', 'hatch', 'sedan', 'kombi', 'suv', 'mpv', 'pickup', 'van', 'minibus', 'campervan', 'motorhome', 'caravan']);
const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);

/* list = [{ id, cat, L, W }] v metroch; vráti { id: názov } */
function sizeNames(list) {
  const out = {}, groups = {}, rank = {};
  list.forEach((e) => {
    if (FIXED[e.id]) { out[e.id] = FIXED[e.id]; rank[e.id] = list.indexOf(e); return; }
    const n = NOUN[e.cat]; if (!n) throw new Error('size-names: kategória bez názvu: ' + e.cat + ' (' + e.id + ')');
    (groups[n[0]] = groups[n[0]] || { noun: n[0], g: n[1], items: [] }).items.push(e);
  });
  Object.keys(groups).forEach((k) => {
    // vozidlá radí dĺžka (tú hosť pozná a na parcele rozhoduje), stany, prístrešky a vybavenie zabratá plocha
    const g = groups[k], byLen = VEHICLE.has(g.items[0].cat), pick = PICK[g.items.length];
    const it = g.items.slice().sort((a, b) => (byLen ? a.L - b.L || a.W - b.W : a.L * a.W - b.L * b.W || a.L - b.L));
    it.forEach((e, i) => {
      rank[e.id] = i;
      out[e.id] = it.length === 1 ? cap(g.noun) : pick ? ADJ[g.g][pick[i]] + ' ' + g.noun : cap(g.noun) + ' ' + String(e.L).replace('.', ',') + ' m';   // viac než 5 vecí: rozlíši ich dĺžka
    });
  });
  Object.defineProperty(out, 'rank', { value: rank });   // poradie v rámci druhu, od najmenšieho
  return out;
}
/* zoznam katalógu (tab, sub) zoradený v každom druhu od najmenšieho po najväčší; poradie druhov ostáva */
function sortCatalog(cat) {
  const rank = sizeNames(cat).rank, first = {}, key = (e) => e.tab + '/' + e.sub;
  cat.forEach((e, i) => { if (!(key(e) in first)) first[key(e)] = i; });
  return cat.slice().sort((a, b) => first[key(a)] - first[key(b)] || rank[a.id] - rank[b.id]);
}
module.exports = { sizeNames, sortCatalog };

if (require.main === module) {
  const fs = require('fs'), path = require('path'), file = path.join(__dirname, '..', 'viewer', 'catalog.json');
  const cat = sortCatalog(JSON.parse(fs.readFileSync(file, 'utf8'))), names = sizeNames(cat);
  cat.forEach((e) => { console.log((e.tab + ' / ' + e.sub).padEnd(28) + String(e.L + ' × ' + e.W).padEnd(14) + e.id.padEnd(14) + names[e.id]); e.n = names[e.id]; });
  if (!process.argv.includes('--print')) { fs.writeFileSync(file, JSON.stringify(cat)); console.log('catalog.json: ' + cat.length + ' názvov prepísaných'); }
}
