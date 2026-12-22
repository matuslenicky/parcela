// Poskladá web/data/tipy.json z podkladov (mapa-sk/data/trasy.json, atrakcie.json): len to, čo stránka ukazuje, geometria zjednodušená podľa mierky mapy.
// node kempy/pullmann/web/_dielna/tipy.mjs
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const TU = path.dirname(fileURLToPath(import.meta.url)), WEB = path.join(TU, '..'), D = path.join(WEB, '..', '..', 'mapa-sk', 'data');
const citaj = (f) => JSON.parse(fs.readFileSync(f, 'utf8'));
const KX = 73700, KY = 111200;                                    // metre na stupeň pri Piešťanoch
/** Douglas – Peucker v metroch, vráti indexy bodov, ktoré ostávajú; pevné indexy (hranice úsekov) sa nezahodia */
function zjednodus(p, e, pevne = []) {
  const q = p.map(([a, b]) => [a * KX, b * KY]), ok = new Set([0, p.length - 1, ...pevne]), h = [...ok].sort((a, b) => a - b), z = h.slice(1).map((b, i) => [h[i], b]);
  while (z.length) {
    const [a, b] = z.pop(), [x, y] = q[a], dx = q[b][0] - x, dy = q[b][1] - y, L = Math.hypot(dx, dy); let m = 0, k = 0;
    for (let i = a + 1; i < b; i++) { const d = L ? Math.abs((q[i][0] - x) * dy - (q[i][1] - y) * dx) / L : Math.hypot(q[i][0] - x, q[i][1] - y); if (d > m) { m = d; k = i; } }
    if (m > e) { ok.add(k); z.push([a, k], [k, b]); }
  }
  return [...ok].sort((a, b) => a - b);
}
/** zápis bodov ako rozdiely, 5 miest za bodkou (tvar Google polyline) */
function zapis(p) {
  let s = '', a = 0, o = 0;
  for (const [lon, lat] of p) { const A = Math.round(lat * 1e5), B = Math.round(lon * 1e5); for (let v of [A - a, B - o]) { v = v < 0 ? ~(v << 1) : v << 1; while (v >= 32) { s += String.fromCharCode((32 | (v & 31)) + 63); v >>= 5; } s += String.fromCharCode(v + 63); } a = A; o = B; }
  return s;
}
const T = citaj(path.join(D, 'trasy.json')), tipy = [], FOTO = new Set(fs.readdirSync(path.join(WEB, 'obr', 'tip')).filter((f) => /(?<!-s)\.webp$/.test(f)).map((f) => f.slice(0, -5)));
// fotka patrí k trase len vtedy, keď je na nej naozaj to miesto
const FOTO_TRASY = { 'kupelny-ostrov': 'kupelny-ostrov', 'okolo-slnavy': 'slnava', kostolec: 'kostolec', 'zelena-cesta': 'vrbove', 'zelena-voda': 'zelena-voda', beckov: 'beckov', hlohovec: 'hlohovsky-zamok', bradlo: 'bradlo', 'havran-certova-pec': 'certova-pec', 'kostolec-skalka': 'kostolec', 'marhat-jurko': 'rotunda-jurko', 'tematin-bezovec': 'tematin', 'topolciansky-hrad': 'topolciansky-hrad', 'beckov-skalice': 'beckov', 'bradlo-pesi': 'bradlo', katarinka: 'katarinka', 'smolenice-driny': 'smolenice', 'haluzicka-tiesnava': 'haluzice', 'batorickin-okruh': 'park-miniatur' };
// prvý pohľad na mapu: dvanásť najlepších, rozložených na všetky strany a pre rôznych hostí
const NAJ = ['bicykel-okolo-slnavy', 'kupelny-ostrov', 'bicykel-zelena-cesta', 'bicykel-beckov', 'pesi-tematin-bezovec', 'certova-pec', 'park-miniatur', 'vojenske-muzeum', 'smolenice', 'bradlo', 'pesi-topolciansky-hrad', 'trencin'];
const NAR = { 'ľahká': 1, 'stredná': 2, 'ťažká': 3 };
for (const t of T.trasy) {
  const us = t.useky || [], ix = zjednodus(t.geometria, Math.min(22, Math.max(6, t.dlzkaKm * .8)), us.flatMap((u) => [u.od, u.do])), kde = (i) => ix.indexOf(i), f = FOTO_TRASY[t.id];
  tipy.push({
    id: (t.druh === 'pesi' ? 'pesi-' : 'bicykel-') + t.id.replace(/-pesi$/, ''), typ: t.druh, farba: t.znacka?.farba || null, km: t.dlzkaKm, tam: t.dlzkaTamKm || undefined, min: t.casMin, emin: t.casElektrobicykelMin || undefined, hore: t.stupanieM, nar: NAR[t.narocnost], tvar: t.typ === 'okruh' ? 'okruh' : 'tam', filtre: t.filtre, znacky: [...new Map((t.znacky || []).map((z) => [z.farba + z.cislo, [z.farba, z.cislo || undefined]])).values()], pre: t.prekoho, bic: t.bicykel || undefined, povrch: t.povrch,
    auto: t.zaciatok.kemp ? undefined : [t.zaciatok.zKempu.autoKm, t.zaciatok.zKempu.autoMin], start: [t.zaciatok.lat, t.zaciatok.lon], profil: t.profil, pkm: t.profilKm, vrch: t.najvyssiBod, geo: zapis(ix.map((i) => t.geometria[i])),
    useky: us.map((u) => [kde(u.od), kde(u.do), u.farba]), cestou: t.cestou.map((c) => [c.typ, c.nazov, +c.lat.toFixed(5), +c.lon.toFixed(5), c.km]), oznamy: t.oznamy.length ? t.oznamy : undefined, foto: f && FOTO.has(f) ? f : undefined,
    sk: { nazov: t.nazov, skratka: t.skratka, preco: t.preco, pozor: t.upozornenia, inak: t.alternativa || undefined, parkovanie: t.zaciatok.parkovanie || undefined, start: t.zaciatok.nazov },
  });
}
// oznam, ktorý trasa hovorí aj vlastnou vetou, sa nesmie ukázať dvakrát: ostáva veta trasy (je k nej presnejšia), z oznamu sa k nej pridá len tabuľka hodín
const VETA = { 'kolonadovy-most': /^Kolonádový most sa opravuje/, 'hat-drahovce': /prechod cez hať/, 'cachticky-hrad': /^Čachtický hrad je .*zavretý/, marhat: /^Rozhľadňa na Marháte sa opravuje/, 'lesne-cesty': /^V lese sa ťaží/, 'topolciansky-hrad': /^Hrad je otvorený od apríla do septembra/ };
for (const q of tipy) {
  const p = q.sk.pozor || [], ma = (q.oznamy || []).map((id) => [id, VETA[id] ? p.findIndex((s) => VETA[id].test(s)) : -1]), hore = ma.filter(([, i]) => i >= 0).map(([, i]) => i); for (const [id] of ma) if (!VETA[id]) console.log('oznam bez pravidla, skontrolovať dvojitý text:', id, q.id);
  q.sk.pozor = [...hore.map((i) => p[i]), ...p.filter((_, i) => !hore.includes(i))]; if (q.oznamy) { let n = 0; q.oznamy = ma.map(([id, i]) => (i >= 0 ? [id, n++] : [id])); }       // [oznam, poradie jeho vety medzi upozorneniami trasy]
  const kl = q.sk.pozor.map((s) => s.slice(0, 24)); if (new Set(kl).size !== kl.length) console.log('dve podobné upozornenia:', q.id);
}
let miest = 0;
const oznamy = Object.fromEntries(T.oznamy.map((o) => [o.id, { stav: o.stav, text: o.text, hodiny: o.hodiny?.map((h) => [h.mesiace, h.pracovneDni, h.vikend]) }]));
// miesta: skupiny z rešerše → prepínače webu, znak na mape podľa toho, čo tam naozaj je
const A = citaj(path.join(D, 'atrakcie.json')), idTrasy = new Map(T.trasy.map((t, i) => [t.id, tipy[i].id]));
const DRUH = { slnava: 'voda', 'lod-trajan': 'lod', 'kupalisko-eva': 'voda', 'kupalisko-hlohovec': 'voda', 'kupelny-ostrov': 'kupele', 'kolonadovy-most': 'mesto', 'balneologicke-muzeum': 'muzeum', 'vojenske-muzeum': 'muzeum', ekopark: 'park', 'dom-umenia': 'muzeum', welialand: 'kupele', 'wellness-esplanade': 'kupele', 'golf-footgolf': 'park', 'pivovar-ziwell': 'jedlo', 'piestansky-expres': 'mesto', 'splav-vahu': 'lod', kostolec: 'pamiatka', 'certova-pec': 'jaskyna', 'chateau-krakovany': 'jedlo', vrbove: 'kostol', 'pivnica-radosina': 'jedlo', 'rotunda-jurko': 'kostol', 'park-miniatur': 'park', tematin: 'hrad', lancar: 'kostol', chtelnica: 'zamok', 'hlohovsky-zamok': 'zamok', 'bojna-valy': 'pamiatka', 'ranc-pod-babicou': 'park', 'draskovicov-kastiel': 'muzeum', klenova: 'vyhlad', 'zelena-voda': 'voda', kosariska: 'muzeum', bradlo: 'pamiatka', madonan: 'park', beckov: 'hrad', katarinka: 'hrad', haluzice: 'priroda', trnava: 'mesto', 'aquapark-trnava': 'voda', 'topolciansky-hrad': 'hrad', smolenice: 'zamok', driny: 'jaskyna', trencin: 'hrad', nitra: 'hrad' };
const FILT = (s) => [...new Set(s.map((x) => ({ voda: 'voda', kupele: 'voda', deti: 'deti', dazd: 'dazd', hrady: 'hrady' })[x]).filter(Boolean))];
for (const m of A.miesta) {
  const d = m.dojazd, f = m.foto, n = f && path.basename(f.subor, '.jpg'); miest++; if (!DRUH[m.id]) console.log('chýba znak:', m.id);
  tipy.push({
    id: m.id, typ: 'miesto', druh: DRUH[m.id] || 'vyhlad', bod: [+m.sirka.toFixed(5), +m.dlzka.toFixed(5)], filtre: FILT(m.skupiny), top: m.top || undefined, pobyt: Math.round((m.pobyt.odHod + m.pobyt.doHod) * 30), auto: [d.autoKm, d.autoMin], bici: d.biciKm == null ? undefined : [d.biciKm, d.biciMin], web: m.web || undefined, trasy: m.trasy?.length ? m.trasy.map((x) => idTrasy.get(x)).filter(Boolean) : undefined,
    foto: n && FOTO.has(n) ? n : undefined, autor: n && FOTO.has(n) ? [f.autor, f.licencia, f.strana, f.licenciaUrl] : undefined,
    sk: { nazov: m.nazov, preco: m.popis, pre: m.preKoho || undefined, pobyt: m.pobyt.text, sezona: m.sezona || undefined, pozor: m.upozornenie ? [m.upozornenie] : [], dojazd: d.poznamka || undefined, alt: f?.alt },
  });
}
// trasa s fotkou preberá autora od miesta, ktoré je na nej
const autor = new Map(tipy.filter((t) => t.autor).map((t) => [t.foto, t])); for (const t of tipy) if (t.foto && !t.autor) { const q = autor.get(t.foto); if (q) { t.autor = q.autor; t.sk.alt = q.sk.alt; } else delete t.foto; }
for (const id of NAJ) { const t = tipy.find((q) => q.id === id); if (t) t.naj = NAJ.indexOf(id) + 1; else console.log('najlepší chýba:', id); }
// texty zvlášť pre každý jazyk (txt/vylety-xx.json); preklady sú v _dielna/vylety-preklady.json podľa slovenského znenia, nová veta sa ohlási
const PR = citaj(path.join(TU, 'vylety-preklady.json')), J = ['en', 'de', 'pl', 'cs'], chyba = new Set(), NB = '\xa0';
const medzery = (s, l) => { s = s.replace(/(\d) (?=(?:km|m|kWh|€|%|°C|min|h)(?![\p{L}]))/gu, '$1' + NB).replace(/(\d) – (?=\d)/g, '$1' + NB + '–' + NB); return l === 'en' || l === 'de' ? s : s.replace(/(^|[\s(„])([kKsSvVzZoOuUaAiI]) (?=\S)/g, '$1$2' + NB); };
const daj = (s, l) => { if (!s) return undefined; if (l === 'sk') return medzery(s, l); const p = PR[s]; if (!p) { if (/\p{L}{3}/u.test(s)) chyba.add(s); return medzery(s, l); } return medzery(p[J.indexOf(l)], l); };
for (const l of ['sk', ...J]) {
  const t = {}; for (const q of tipy) { const s = q.sk, d = (x) => daj(x, l); t[q.id] = { n: d(s.nazov), k: s.skratka && s.skratka !== s.nazov ? d(s.skratka) : undefined, p: d(s.preco), u: s.pozor?.length ? s.pozor.map(d) : undefined, i: d(s.inak), s: q.typ !== 'miesto' && q.auto ? d(s.start) : undefined, w: q.typ === 'miesto' ? d(s.pre) : undefined, c: d(s.pobyt), o: d(s.sezona), a: q.foto ? d(s.alt) : undefined, z: q.cestou?.length ? q.cestou.map((c) => d(c[1])) : undefined }; }
  const o = Object.fromEntries(Object.entries(oznamy).map(([k, v]) => [k, { t: daj(v.text, l), h: v.hodiny?.map((r) => r.map((x) => daj(x, l))) }])); fs.writeFileSync(path.join(WEB, 'txt', 'vylety-' + l + '.json'), JSON.stringify({ vylety: t, oznamy: o }));
}
if (chyba.size) { console.log('bez prekladu', chyba.size); for (const s of chyba) console.log('  ', s); }
// zoznam pre prehliadač bez skriptov priamo v stránke okolie/
const x = (s) => medzery(String(s), 'sk').replace(/&/g, '&amp;').replace(/</g, '&lt;'), cis = (n) => String(n).replace('.', ','), hod = (m) => [Math.floor(m / 60) && Math.floor(m / 60) + NB + 'h', Math.round(m % 60) && Math.round(m % 60) + NB + 'min'].filter(Boolean).join(NB), zoz = (n, l) => `<h2>${n}</h2>\n<ul>\n${l.map((q) => `<li><b>${x(q.sk.nazov)}</b> (${q.typ === 'miesto' ? cis(q.auto[0]) + NB + 'km z kempu' : cis(q.km) + NB + 'km, ' + hod(q.min) + (q.auto ? ', začiatok ' + cis(q.auto[0]) + NB + 'km od kempu' : '')}): ${x(q.sk.preco)}</li>`).join('\n')}\n</ul>`;
const st = path.join(WEB, 'okolie', 'index.html'), pred = fs.readFileSync(st, 'utf8'), po = pred.replace(/(<noscript data-zoznam>)[\s\S]*?(<\/noscript>)/, (_, a, b) => `${a}<div class="bez-js">\n${zoz('Na bicykli', tipy.filter((q) => q.typ === 'bicykel'))}\n${zoz('Pešo', tipy.filter((q) => q.typ === 'pesi'))}\n${zoz('Miesta v okolí', tipy.filter((q) => q.typ === 'miesto'))}\n</div>${b}`); fs.writeFileSync(st, po.replace(/(data-tv="ok\.veta\.vsetko" data-n=")\d+"/, '$1' + tipy.length + '"'));
for (const q of tipy) { delete q.sk; if (q.cestou) q.cestou = q.cestou.map(([a, , b, c, k]) => [a, b, c, k]); }
fs.writeFileSync(path.join(WEB, 'data', 'tipy.json'), JSON.stringify({ datum: T.datum, tipy }));
console.log(T.trasy.length, 'trás,', miest, 'miest,', fs.statSync(path.join(WEB, 'data', 'tipy.json')).size, 'B');
