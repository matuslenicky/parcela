// Postaví stránky webu kempu z textov (texty/<jazyk>.json) a obsahu (data/obsah.json).
//   node kempy/pullmann/web/_dielna/postav.mjs
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
import { h, zn, datum, novinka, novinkaCela, vylet, cennik, hodiny, program, cenaZ, preloz } from '../bloky.js';
const TU = path.dirname(fileURLToPath(import.meta.url)), WEB = path.join(TU, '..'), cit = (p) => JSON.parse(fs.readFileSync(p, 'utf8'));
const Z = cit(path.join(TU, 'znaky.json')), O = cit(path.join(WEB, 'data/obsah.json')), ROZ = cit(path.join(TU, 'fotky-rozmery.json')), OK = cit(path.join(WEB, 'data/okolie.json')), VER = Date.now().toString(36);
const JAZYKY = { sk: 'Slovensky', cs: 'Česky', en: 'English', de: 'Deutsch', pl: 'Polski' }, HOTOVE = Object.keys(JAZYKY).filter((j) => fs.existsSync(path.join(TU, 'texty', j + '.json')));
const ADRESA = 'https://ukazka.kempnote.sk/kempy/pullmann/web/', nbsp = (s) => String(s).replace(/(^|[\s(„])([aikosuvzAIKOSUVZ]|do|na|za|po|od|zo|vo|so|ku) (?=\S)/g, '$1$2\u{a0}').replace(/(\d) (?=(m²|m|km|h|min|kWh|€|hodín|minút|Uhr|godz)(\b|$|[\s,.)]))/g, '$1\u{a0}');
const ciel = (t) => (typeof t === 'string' ? nbsp(t) : Array.isArray(t) ? t.map(ciel) : t && typeof t === 'object' ? Object.fromEntries(Object.entries(t).map(([k, v]) => [k, ciel(v)])) : t);

/* miesta v kempe: poloha na pláne (podiel šírky a výšky obrázka plan-*.webp), znak a fotky */
const KEMP = [
  ['restauracia', .1411, .2144, 'jedlo', ['restauracia', 'terasa', 'vecer-okna']], ['cyklo', .0513, .2838, 'bicykel', ['cyklisti', 'cyklocesta']], ['bazen', .2661, .1135, 'bazen', ['bazen', 'bazen-detsky', 'lehatka']],
  ['kuchyna', .362, .14, 'hrniec', ['kuchyna']], ['ubytovna', .43, .233, 'postel', ['ubytovna', 'izba4', 'izba2']], ['trampoliny', .452, .326, 'skok', ['trampoliny', 'jahody']], ['ohnisko', .4384, .0755, 'ohen', ['ohnisko']], ['sport', .5343, .0607, 'sport', ['tenis', 'petang', 'workout']],
  ['kuchynka', .518, .402, 'riad', ['kuchynka-vonku']], ['sprchy', .553, .512, 'sprcha', ['sprchy', 'sprchy-von']], ['chatka', .6706, .5105, 'dom', ['chatka-von', 'chatka-dnu', 'chatka-vyhlad']], ['potok', .652, .617, 'vlny', ['potok', 'labute', 'jar']],
  ['zahrada', .563, .603, 'bylinky', ['zahrada', 'posedenie']], ['ihrisko', .4717, .6121, 'ihrisko', ['ihrisko', 'ihrisko-piesok']], ['servis', .6041, .6825, 'voda', ['servis', 'voda']], ['vtaky', .54, .7673, 'vtak', ['andulky']], ['recepcia', .6594, .8625, 'info', ['recepcia']], ['vjazd', .5856, .952, 'vjazd', []],
];
const SCENY = [['uvod', null, '50% 62%'], ['stany', null, '50% 78%'], ['bazen', 'bazen', '50% 70%'], ['vecer', 'restauracia', '50% 58%'], ['kino', 'bazen', '60% 45%'], ['cyklo', 'cyklo', '50% 45%'], ['potok', 'potok', '50% 60%'], ['chatka', 'chatka', '55% 60%'], ['zhora', null, '50% 50%']];

function stranka({ j, t, c, subor, titul, popis, trieda = '', telo, znaky, uvodna }) {
  const l = c + (j === 'sk' ? '' : j + '/'), d = uvodna ? '' : l || './', tel = '+421 911 201 089';
  const jaz = HOTOVE.map((k) => `<option value="${k}" lang="${k}"${k === j ? ' selected' : ''}>${JAZYKY[k]}</option>`).join('');
  const html = `<!doctype html>
<html lang="${j}" data-c="${c}" data-l="${l}" class="${trieda}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>${h(titul)}</title>
<meta name="description" content="${h(popis)}">
<meta name="robots" content="noindex">
<meta property="og:type" content="website"><meta property="og:title" content="${h(titul)}"><meta property="og:description" content="${h(popis)}"><meta property="og:image" content="${ADRESA}obr/nahlad.jpg"><meta property="og:url" content="${ADRESA}${j === 'sk' ? '' : j + '/'}${subor.replace('index.html', '')}">
<meta name="theme-color" content="#16211d">
<link rel="icon" href="${c}obr/ikona.png"><link rel="apple-touch-icon" href="${c}obr/ikona.png">
<link rel="preload" href="${c}pismo/aleo.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="${c}pismo/figtree.woff2" as="font" type="font/woff2" crossorigin>
${uvodna ? `<link rel="preload" as="image" type="image/avif" media="(max-width: 899px)" href="${c}fotky/s/uvod-tel.avif" fetchpriority="high"><link rel="preload" as="image" type="image/avif" media="(min-width: 900px)" href="${c}fotky/s/uvod.avif" fetchpriority="high">
` : ''}<link rel="stylesheet" href="${c}styl.css?${VER}">
<script type="module" src="${c}stranka.js?${VER}"></script>
</head>
<body>
<a class="skok" href="#obsah">${t.skok}</a>
<div class="ukazka">${t.ukazka.replace('{k}', '<a href="https://kempnote.sk/">Kempnote</a>')}</div>
<header class="hlava"><div class="hlava-in ob">
<a class="logo" href="${uvodna ? '#obsah' : l || './'}" aria-label="Camping Pullmann, ${h(t.menu.domov)}"><img src="${c}obr/logo-svetle.webp" alt="" width="560" height="254"><img src="${c}obr/logo-tmave.webp" alt="" width="560" height="254"></a>
<nav id="menu" aria-label="${h(t.menu.menu)}">${['kemp', 'okolie', 'ubytovanie', 'restauracia', 'novinky', 'kontakt'].map((k) => `<a href="${d}#${k}">${t.menu[k]}</a>`).join('')}<a class="rez" href="${c}../?lang=${j}">${t.menu.rezervacia}</a></nav>
<label class="jaz"><span class="sr">${t.menu.jazyk}</span><span aria-hidden="true">${j.toUpperCase()}</span>${zn('dole')}<select data-jazyk>${jaz}</select></label>
<button type="button" class="men" aria-expanded="false" aria-controls="menu" aria-label="${h(t.menu.menu)}">${zn('menu')}${zn('krizik')}</button>
</div></header>
<main id="obsah">
${telo}
</main>
<footer class="pata"><div class="ob"><img src="${c}obr/logo-svetle.webp" alt="Camping Pullmann Piešťany" width="560" height="254" loading="lazy"><nav aria-label="${h(t.pata.od)}"><a href="${l || './'}okolie/">${t.menu.okolie}</a><a href="${l || './'}novinky/">${t.menu.novinky}</a><a href="${l || './'}ceny/">${t.menu.ceny}</a><a href="${c}../?lang=${j}">${t.menu.rezervacia}</a><a href="https://www.facebook.com/profile.php?id=100063673112153" target="_blank" rel="noopener">Facebook</a><a href="https://www.instagram.com/campingpullmannpiestany/" target="_blank" rel="noopener">Instagram</a>${fs.existsSync(path.join(WEB, 'sprava/index.html')) && !process.argv.includes('--bez-spravy') ? `<a href="${c}sprava/">${t.pata.sprava}</a>` : ''}</nav><p><span>${t.pata.od}</span><a href="${l || './'}okolie/#zdroje">${t.pata.zdroje}</a></p></div></footer>
<script type="application/json" id="t-bloky">${JSON.stringify({ novinky: { instagram: t.novinky.instagram, zvacsit: t.novinky.zvacsit }, galeria: { nazov: t.galeria.nadpis, predosla: t.galeria.predosla, dalsia: t.galeria.dalsia, zavriet: t.menu.zavriet, popisy: uvodna ? Object.fromEntries(Object.keys(O.popisy).map((n) => [n, nbsp(popisFoto(j, n))])) : {} }, okolie: { chyba: t.okolie.chyba, znova: t.okolie.znova }, ceny: { polozka: t.ceny.polozka, cena: t.ceny.cena, mimo: t.ceny.mimo, text: t.ceny.text } })}</script>
@@ZNAKY@@
</body>
</html>`;
  const pouzite = new Set([...html.matchAll(/#z-([\w-]+)/g)].map((m) => m[1]).concat(znaky || []));
  return html.replace('@@ZNAKY@@', `<svg width="0" height="0" style="position:absolute" aria-hidden="true">${[...pouzite].filter((k) => Z[k]).map((k) => `<symbol id="z-${k}" viewBox="0 0 256 256">${Z[k][1] ? `<path d="${Z[k][1]}" opacity=".22"/>` : ''}<path d="${Z[k][0]}"/></symbol>`).join('')}</svg>`);
}

function domov(j, t, c) {
  const l = c + (j === 'sk' ? '' : j + '/'), T = t.okolie, m = t.kemp.miesta, r = (n) => ROZ[n]?.[0] || [1500, 1000], im = (n, alt = '', x = '') => `<img src="${c}fotky/${n}-m.webp" srcset="${c}fotky/${n}-m.webp 640w, ${c}fotky/${n}.webp ${r(n)[0]}w" sizes="${x || '(max-width: 899px) 100vw, 33vw'}" width="${r(n)[0]}" height="${r(n)[1]}" alt="${h(alt)}" loading="lazy" decoding="async">`;
  const sceny = SCENY.map(([k, kam, poz], i) => ({ k, kam, poz, i, n: t.sceny[k] }));
  const naj = OK.tipy.filter((q) => q.naj).sort((a, b) => a.naj - b.naj).slice(0, 6).map((q) => ({ ...q, ...vyletText(j, q.id) }));
  const uby = [['m', 'parcela', 'm'], ['l', 'voda', 'l'], ['v', 'stany', 'v'], ['ch', 'chatka-von', 'ch'], ['u', 'izba4', 'u']];
  return `<section class="uvod" aria-label="${h(t.sceny.pas)}">
${sceny.map((s) => s.i ? `<picture class="sc-f" data-sc="${s.k}" data-poz="${s.poz}"></picture>` : `<picture class="sc-f je" data-sc="uvod" style="--p:${s.poz}"><source media="(max-width: 899px)" type="image/avif" srcset="${c}fotky/s/uvod-tel.avif"><source media="(max-width: 899px)" srcset="${c}fotky/s/uvod-tel.webp"><source type="image/avif" srcset="${c}fotky/s/uvod.avif"><img src="${c}fotky/s/uvod.webp" alt="" width="2048" height="1275" fetchpriority="high"></picture>`).join('')}
<div class="uvod-in ob"><div aria-live="polite">${sceny.map((s) => `<div class="sct" data-sc="${s.k}"${s.i ? ' hidden' : ''}>${s.i ? `<h2 class="h1">${s.n[0]}</h2>` : `<h1>${s.n[0]}</h1>`}<p>${s.n[1]}</p>${s.kam ? `<button type="button" class="kde" data-ukaz="${s.kam}">${zn('bod')}${t.sceny.kde}</button>` : ''}</div>`).join('')}</div>
<div class="pas" role="group" aria-label="${h(t.sceny.pas)}">${sceny.map((s) => `<button type="button" class="za${s.i ? '' : ' je'}" data-sc="${s.k}" aria-pressed="${!s.i}"><span><img src="${c}fotky/s/${s.k}-m.webp" alt="" width="300" height="200"></span><b>${s.n[2]}</b></button>`).join('')}</div></div>
</section>
<div class="oznam" data-blok="oznam"${O.oznam.zobrazit ? '' : ' hidden'}><div class="ob"><p>${zn('slnko')}<span>${h(vJazyku(j, 'oznam', O.oznam.text))}</span></p><a href="tel:+421911201089">+421 911 201 089</a></div></div>
<div class="ob rezv"><a class="tl tl-p" href="${c}../?lang=${j}">${t.menu.rezervovat}</a></div>

<section class="sek" id="novinky"><div class="ob"><div class="hl"><h2>${t.novinky.nadpis}</h2><a class="sip" href="${l || './'}novinky/">${t.novinky.vsetky}${zn('sipka')}</a></div><div class="nov" data-blok="novinky">${O.novinky.slice(0, 3).map((n, i) => novinka({ ...n, ...novText(j, n) }, { c, l: l || './', jazyk: j, prva: !i })).join('')}</div></div></section>

<section class="sek" id="kemp"><div class="ob"><div class="hl"><div><h2>${t.kemp.nadpis}</h2><p>${t.kemp.text}</p></div></div>
<div class="plan-o"><div class="plan"><div class="plan-in"><img src="${c}obr/plan-1200.webp" srcset="${c}obr/plan-1200.webp 1200w, ${c}obr/plan-2000.webp 2000w, ${c}obr/plan-2880.webp 2880w" sizes="(max-width: 899px) 128vw, 900px" width="2880" height="1934" alt="" loading="lazy" decoding="async"><svg viewBox="0 0 2880 1934" aria-hidden="true"><path d="M300 566C250 556 200 556 148 549 100 541 50 527 -20 503" fill="none" stroke="#fff" stroke-width="11" stroke-dasharray="3 25" stroke-linecap="round"/></svg>
${KEMP.map(([k, x, y, z]) => `<button type="button" class="ik${x < .1 ? ' vl' : ''}${y < .1 ? ' ho' : ''}" style="--x:${x};--y:${y}" data-m="${k}" data-n="${h(m[k][0])}" aria-label="${h(m[k][0])}" aria-expanded="false">${zn(z)}</button>`).join('')}</div></div>
<div class="pcs" aria-live="polite">${KEMP.map(([k, , , , f]) => `<article class="pc" data-m="${k}" hidden>${f.length ? `<div class="pc-f"${f.length > 1 ? ` tabindex="0" role="group" aria-label="${h(m[k][0])}"` : ''}>${f.map((n) => `<img data-src="${c}fotky/${n}-m.webp" alt="" width="640" height="400">`).join('')}${f.length > 1 ? `<span class="pc-b">${f.map((_, i) => `<i${i ? '' : ' class="je"'}></i>`).join('')}</span>` : ''}</div>` : ''}<div class="pc-t"><h3 tabindex="-1">${m[k][0]}</h3><p>${m[k][1]}</p></div><div class="pc-d"><button type="button" class="kr" data-krok="-1" aria-label="${h(t.kemp.predosle)}">${zn('vlavo')}</button><button type="button" class="kr" data-krok="1" aria-label="${h(t.kemp.dalsie)}">${zn('vpravo')}</button></div></article>`).join('')}</div></div></div></section>

<section class="sek" id="okolie"><div class="ob"><div class="hl"><div><h2>${T.nadpis}</h2><p>${T.text}</p></div><a class="sip" href="${l || './'}okolie/">${T.vsetky}${zn('sipka')}</a></div>
${okolieBlok(t, c, naj)}</div></section>

<section class="sek" id="ubytovanie"><div class="ob"><div class="hl"><h2>${t.uby.nadpis}</h2></div><div class="uby">${uby.map(([k, f, p]) => `<article class="ub"><span class="ub-f">${im(f, t.uby[k][0], '(max-width: 899px) 100vw, 50vw')}</span><div class="ub-h"><h3><a href="${c}../?lang=${j}${k === 'ch' ? '&amp;s=chatka' : k === 'u' ? '&amp;s=ubytovna' : ''}">${t.uby[k][0]}</a></h3><b>${'l ch u'.includes(k) ? `<small>${t.uby.od}</small> ` : ''}<span data-cena="${p}">${cenaZ(O.cennik, p, j).replace(' ', '\u{a0}')}</span> <small>${k === 'u' ? t.uby.lozko : t.uby.noc}</small></b></div><p>${t.uby[k][1]}</p></article>`).join('')}</div><div class="uby-p"><p>${t.uby.pod}</p><a class="tl" href="${l || './'}ceny/">${t.uby.cennik}</a><a class="tl tl-p" href="${c}../?lang=${j}">${t.uby.volne}</a></div></div></section>

<section class="rest" id="restauracia">${im('vecer-okna', '', '100vw')}<div class="ob"><div class="rest-t"><h2>${t.rest.nadpis}</h2><p>${t.rest.text}</p><div><a class="tl" href="https://napanvici.sk/" target="_blank" rel="noopener">${t.rest.listok}</a><a class="tl" href="tel:+421944884228">${zn('telefon')}${j === 'sk' ? '0944 884 228' : '+421 944 884 228'}</a></div></div></div></section>
<div class="ob"><div class="jedla" tabindex="0" role="group" aria-label="${h(t.rest.nadpis)}">${['kacka', 'cestoviny', 'koleno', 'arancini', 'langose'].map((n) => `<img src="${c}fotky/${n}-m.webp" alt="" width="640" height="640" loading="lazy" decoding="async">`).join('')}</div></div>

<section class="sek"><div class="ob prib"><div class="prib-f"><figure>${im('historia', t.pribeh.f1, '(max-width: 899px) 100vw, 50vw')}<figcaption>${t.pribeh.f1}</figcaption></figure><figure>${im('tim', t.pribeh.f2, '(max-width: 899px) 50vw, 25vw')}<figcaption>${t.pribeh.f2}</figcaption></figure></div><div><h2>${t.pribeh.nadpis}</h2>${t.pribeh.text.map((p) => `<p>${p}</p>`).join('')}</div></div></section>

<section class="sek" id="galeria"><div class="ob"><div class="hl"><h2>${t.galeria.nadpis}</h2><button type="button" class="sip" data-galeria="0" style="border:0;background:none;padding:0"><span>${t.galeria.vsetky} (<span data-pocet>${O.galeria.length}</span>)</span>${zn('sipka')}</button></div><div class="gal" data-blok="galeria">${O.galeria.slice(0, 10).map((n, i) => `<a href="${c}fotky/${n}.webp" data-galeria="${i}" class="${['s', '', '', '', '', 'v', '', '', '', ''][i]}"><img src="${c}fotky/${n}-m.webp" alt="${h(popisFoto(j, n) || t.galeria.nadpis)}" loading="lazy" decoding="async"></a>`).join('')}</div></div></section>

<section class="sek" id="kontakt"><div class="ob dv"><div class="kt"><h2>${t.kontakt.nadpis}</h2><a class="kt-m" href="https://www.google.com/maps/dir/?api=1&amp;destination=48.57639,17.83500&amp;travelmode=driving" target="_blank" rel="noopener" aria-label="${h(t.kontakt.navigovat)}"><img src="${c}obr/cesta.svg" alt="" width="1080" height="767" loading="lazy">${[['Piešťany', 50, 17, 'm'], ['Váh', 78.5, 12, 'w'], ['Sĺňava', 47, 93, 'w'], ['D1', 13.5, 40, 'd']].map(([n, x, y, k]) => `<span class="km-${k}" style="left:${x}%;top:${y}%">${n}</span>`).join('')}<span class="km-k" style="left:64.8%;top:71.5%">${zn('stan')}<b>Camping Pullmann</b></span></a><div class="kt-2"><div><a class="v" href="tel:+421911201089">+421 911 201 089</a><small data-hod="recepcia">${((q) => q.n + ', ' + q.h)(obsah(j).hodiny.find((q) => q.id === 'recepcia'))}</small></div><div><a class="v v2" href="mailto:info@campingpiestany.sk">info@campingpiestany.sk</a><small>Cesta Janka Alexyho, 921 01 Banka</small></div></div><a class="tl tl-p" href="https://www.google.com/maps/dir/?api=1&amp;destination=48.57639,17.83500&amp;travelmode=driving" target="_blank" rel="noopener">${zn('auto')}${t.kontakt.navigovat}</a><div class="kt-2"><div><h3>${t.kontakt.autom}</h3><p>${t.kontakt.autom_t}</p></div><div><h3>${t.kontakt.vlak}</h3><p>${t.kontakt.vlak_t}</p></div></div></div>
<div class="ot"><h2 style="margin-bottom:18px">${t.otazky.nadpis}</h2>${(t.otazky.zoznam || []).map(([q, a]) => `<details><summary>${q}${zn('dole')}</summary><p>${a}</p></details>`).join('')}<h3 class="hod-h">${t.kontakt.hodiny}</h3><div data-blok="hodiny">${hodiny(obsah(j).hodiny.filter((q) => !/^(prichod|odchod|izby)$/.test(q.id)))}</div><a class="sip" style="margin-top:12px" href="${l || './'}ceny/">${t.otazky.vsetky}${zn('sipka')}</a></div></div></section>`;
}
/** mapa okolia s prepínačmi a kartami; ostatné skupiny dokreslí okolie-mapa.js */
function okolieBlok(t, c, karty, cely) {
  const T = t.okolie; return `<div class="okolie" data-okolie${cely ? '="cele"' : ''}${fs.existsSync(path.join(WEB, 'data/mesto.json')) ? ' data-mesto' : ''}><div class="cipy" role="group" aria-label="${h(T.nadpis)}">${[['naj', 'hviezda'], ['bicykel', 'bicykel'], ['pesi', 'pesi'], ['deti', 'balon'], ['voda', 'plavec'], ['dazd', 'dazdnik'], ['hrady', 'hrad'], ['jedlo', 'kava'], ['sluzby', 'kosik']].map(([k, z], i) => `<button type="button" class="cip" data-f="${k}" aria-pressed="${!i}">${zn(z)}${T.f[k]}</button>`).join('')}</div>
<div class="ok2"><div class="om"><div class="om-o"><div class="om-let"><img src="${c}mapa/slovensko-tel.webp" alt="" width="1120" height="1400" ${cely ? 'fetchpriority="high"' : 'loading="lazy"'} decoding="async"></div></div><p class="om-z">${T.zdroj}</p></div><div class="vy">${karty.map((q) => vylet(q, T, c)).join('')}</div></div></div>`;
}

const hlava = (nadpis, text) => `<div class="ob ph"><h1>${nadpis}</h1>${text ? `<p>${text}</p>` : ''}</div>`;
function novinky(j, t, c) {
  return `${hlava(t.novinky.nadpis, t.novinky.text)}<div class="ob nv2"><div class="nc-z" data-blok="novinky-vsetky">${O.novinky.map((n) => novinkaCela({ ...n, ...novText(j, n) }, { c, jazyk: j, t: t.novinky })).join('')}</div><aside><h2>${t.novinky.program} <span data-rok>${O.program.rok}</span></h2><p data-dalej>${h(vJazyku(j, 'program_dalej', O.program.dalej))}</p><div data-blok="program">${program(obsah(j).program)}</div></aside></div>`;
}
function ceny(j, t, c) {
  const T = t.ceny; return `${hlava(T.nadpis, `<span data-platny>${T.text.replace('{d}', datum(O.cennik.platny, j))}</span>`)}<div class="ob ce2"><div><div data-blok="cennik">${cennik(obsah(j).cennik, T, j)}</div><p class="cen-p">${T.dph}</p></div><aside><a class="tl tl-p" href="${c}../?lang=${j}">${t.uby.volne}</a><h2>${T.vcene}</h2><ul class="vc">${T.vcene_z.map((q) => `<li>${zn('fajka')}${q}</li>`).join('')}</ul><h2>${t.kontakt.hodiny}</h2><div data-blok="hodiny">${hodiny(obsah(j).hodiny)}</div></aside></div>
<div class="ob por" id="pravidla"><h2>${T.poriadok}</h2><ol>${obsah(j).poriadok.map(([n, p]) => `<li><h3>${nbsp(n)}</h3>${p.map((q) => `<p>${nbsp(q).replace(/^([^.:0-9]{3,32}):\s/, '<b>$1:</b> ')}</p>`).join('')}</li>`).join('')}</ol></div>`;
}
function okolie(j, t, c) {
  const naj = OK.tipy.filter((q) => q.naj).sort((a, b) => a.naj - b.naj).map((q) => ({ ...q, ...vyletText(j, q.id) })); const zdr = TIPY.filter((q) => q.autor && q.foto).filter((q, i, a) => a.findIndex((p) => p.foto === q.foto) === i);
  return `${hlava(t.okolie.nadpis, t.okolie.textcely)}<div class="ob spr">${okolieBlok(t, c, naj, true)}</div><div class="ob sek zdr" id="zdroje"><details><summary>${t.pata.zdroje}${zn('dole')}</summary><p>${t.pata.zdroje_mapa}</p><ul>${zdr.map((q) => `<li>${h(vyletText(j, q.id).n)}: <a href="${h(q.autor[2])}" target="_blank" rel="noopener">${h(q.autor[0])}</a>, <a href="${h(q.autor[3])}" target="_blank" rel="license noopener">${h(q.autor[1])}</a></li>`).join('')}</ul></details></div>`;
}

const TIPY = cit(path.join(WEB, 'data/tipy.json')).tipy;
const TX = {}; function vyletText(j, id) { TX[j] ||= cit(path.join(WEB, 'txt', 'vylety-' + (fs.existsSync(path.join(WEB, 'txt', 'vylety-' + j + '.json')) ? j : 'sk') + '.json')); const s = TX[j].vylety[id]; return { n: nbsp(s.n), p: nbsp(s.p), k: s.k }; }
const PREK = {}; const prek = (j) => PREK[j] ||= fs.existsSync(path.join(TU, 'texty', 'obsah-' + j + '.json')) ? cit(path.join(TU, 'texty', 'obsah-' + j + '.json')) : {};
const popisFoto = (j, n) => (j !== 'sk' && prek(j).popisy?.[n]) || O.popisy[n] || '';
const vJazyku = (j, k, sk) => (j !== 'sk' && prek(j)[k]) || sk, novText = (j, n) => (j !== 'sk' && prek(j).novinky?.[n.id]) || {};
/** obsah z data/obsah.json v jazyku stránky; čo preklad nemá, ostane po slovensky. Tie isté preklady dostane aj prehliadač, aby zmena zo správy neprepla celú stránku do slovenčiny. */
const obsah = (j) => (j === 'sk' ? O : preloz(O, O, prek(j), j));
/** [[bazeny| Otvorené sú @.]] = kus vety s hodinami z tabuľky, {c:zviera} = cena z cenníka, {cenrok} = rok cenníka. Keď ich správa zmení, stranka.js ich prepíše aj vo vete. */
const dopln = (t, j) => (Array.isArray(t) ? t.map((q) => dopln(q, j)) : t && typeof t === 'object' ? Object.fromEntries(Object.entries(t).map(([k, v]) => [k, dopln(v, j)])) : typeof t !== 'string' ? t
  : t.replace(/\[\[(\w+)\|(.*?)\]\]/g, (_, id, v) => `<span data-hv="${id}">${v.replace('@', () => `<span data-h="${id}">${nbsp(h(obsah(j).hodiny.find((q) => q.id === id).h))}</span>`)}</span>`)
    .replace(/\{c:(\w+)\}/g, (_, id) => `<span data-cena="${id}">${cenaZ(O.cennik, id, j).replace(' ', '\u{a0}')}</span>`).replace('{cenrok}', () => `<span data-cenrok>${O.cennik.platny.slice(0, 4)}</span>`));
const zapis = (p, s) => { const f = path.join(WEB, p); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, s); console.log(p, Math.round(s.length / 1024) + ' kB'); };
for (const j of HOTOVE) {
  const t = dopln(ciel(cit(path.join(TU, 'texty', j + '.json'))), j), p = j === 'sk' ? '' : j + '/', c0 = j === 'sk' ? '' : '../';
  zapis(p + 'index.html', stranka({ j, t, c: c0, subor: 'index.html', titul: t.meta.titul, popis: t.meta.popis, telo: domov(j, t, c0), uvodna: true, znaky: ['krizik', 'vlavo', 'vpravo', 'plus', 'minus', 'celok', 'auto', 'bicykel', 'chodec', 'pesi', 'stan', 'hrad', 'plavec', 'vlny', 'muzeum', 'jaskyna', 'strom', 'balon', 'mesto', 'kostol', 'pamiatka', 'lod', 'jedlo', 'vyhlad', 'kosik', 'lekaren', 'karta', 'pumpa', 'lekar', 'vlak', 'bod', 'hory', 'sipka', 'zdielat', 'stiahnut', 'web', 'kava', 'zmrzlina', 'pivo', 'autobus', 'posta', 'labka', 'prat', 'info', 'kluc', 'parkovisko', 'chlieb', 'stanok', 'pizza', 'kupele', 'bazen'] }));
  const c1 = c0 + '../', IK = ['krizik', 'vlavo', 'vpravo', 'plus', 'minus', 'celok', 'auto', 'bicykel', 'chodec', 'pesi', 'stan', 'hrad', 'plavec', 'vlny', 'muzeum', 'jaskyna', 'strom', 'balon', 'mesto', 'kostol', 'pamiatka', 'lod', 'jedlo', 'vyhlad', 'kosik', 'lekaren', 'karta', 'pumpa', 'lekar', 'vlak', 'bod', 'hory', 'sipka', 'zdielat', 'stiahnut', 'web', 'kava', 'zmrzlina', 'pivo', 'autobus', 'posta', 'labka', 'prat', 'info', 'kluc', 'parkovisko', 'chlieb', 'stanok', 'pizza', 'kupele', 'bazen'];
  for (const [n, f, zn2] of [['okolie', okolie, IK], ['novinky', novinky, ['web', 'krizik', 'vlavo', 'vpravo']], ['ceny', ceny, []]]) zapis(p + n + '/index.html', stranka({ j, t, c: c1, subor: n + '/index.html', titul: t.meta[n][0], popis: t.meta[n][1], trieda: 'plna', telo: f(j, t, c1), znaky: zn2 }));
  if (j !== 'sk') { const { poriadok, ...P } = prek(j); zapis('data/preklad-' + j + '.json', JSON.stringify(P)); }
  /* údaje pre mapu okolia v tomto jazyku */
  const s = cit(path.join(WEB, 'txt', 'vylety-' + (fs.existsSync(path.join(WEB, 'txt', 'vylety-' + j + '.json')) ? j : 'sk') + '.json'));
  zapis('data/okolie-' + j + '.json', JSON.stringify({ t: { ...t.okolie, zavriet: t.menu.zavriet }, texty: ciel(Object.fromEntries(OK.tipy.map((q) => { const a = s.vylety[q.id]; return [q.id, { n: a.n, k: a.k, p: a.p, u: a.u, a: a.a, i: a.i, w: a.w, s: a.s, c: a.c, o: a.o, z: a.z }]; }))), oznamy: s.oznamy }));
}
