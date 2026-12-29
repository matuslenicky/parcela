// Builds the sales demo page for one camp: node kempy/build-demo.js <slug>
// Reads kempy/<slug>/camp.json and render_3d.jpg, writes kempy/<slug>/index.html (system font; the 3D viewer and the optional
// hero.webp / hero-m.webp next to it are separate files).
const fs = require('fs');
const path = require('path');

const slug = process.argv[2];
if (!slug) { console.error('usage: node kempy/build-demo.js <slug>'); process.exit(1); }
const dir = path.join(__dirname, slug);
const camp = JSON.parse(fs.readFileSync(path.join(dir, 'camp.json'), 'utf8'));
// 3D prehliadka: ak je pri kempe camp3d.js (node kempy/build-viewer.js <slug>), stránka dostane tlačidlo a dialóg
const HAS3D = fs.existsSync(path.join(dir, 'camp3d.js'));
// flow: '3d' = parcela sa vyberá priamo v 3D prehliadke (najprv veľkosť, potom pohľad zhora); ostatné kempy majú zoznam a plán
// flow: 'app' = jedna obrazovka, 3D kemp a panel rezervácie vedľa neho (na telefóne spodný list), aj chatka a ubytovňa (camp.lodges)
const FLOWAPP = camp.flow === 'app' && HAS3D, FLOW3D = (camp.flow === '3d' || FLOWAPP) && HAS3D;
const tpl = fs.readFileSync(path.join(__dirname, FLOWAPP ? 'demo-template-app.html' : FLOW3D ? 'demo-template-3d.html' : 'demo-template.html'), 'utf8');
const SITE = 'https://kempnote.sk/';   // od 8. 12. 2026 ponúka kempy Kempnote

// only what the page needs goes into the page
const keep = ['name', 'place', 'pxPerM', 'extent', 'types', 'boundary', 'water', 'lakes', 'pools', 'roads', 'roundabouts', 'areas', 'buildings', 'parcels', 'trees', 'conifers', 'dates', 'taken', 'focusX', 'startV', 'person', 'elec', 'tax', 'hit',
  'from', 'to', 'child', 'childLabel', 'pet', 'high', 'personLow', 'childLow', 'longStay', 'minWeekend', 'payNote', 'admin', 'rule', 'zoneOcc', 'zoneFull', 'links', 'lodges', 'lodging', 'parking', 'notice', 'payStep', 'season', 'seasonYear', 'solo', 'hours', 'storno', 'desk'];
// texty stránky: kemp s chatkami alebo bez parciel si ich nastaví v camp.json, inak platia tieto
const TEXT = {
  H1: camp.headline || 'Vyberte si miesto, na ktorom budete stáť',
  LEAD: camp.lead || 'Zvoľte termín, pozrite si voľné miesta a pošlite žiadosť o rezerváciu. Kemp vám ju potvrdí e-mailom.',
  NOTE: camp.note || 'Rozloženie parciel je podľa plánu na vašom webe. Obsadenosť a ceny sú len na ukážku, v ostrej verzii by boli vaše.',
  LEAD3D: camp.lead3d || 'Z toho istého plánu som v Blenderi postavil model celého areálu. Hosť si ho môže pozrieť skôr, než príde, a vidí, kde jeho parcela leží.',
  ALT3D: camp.alt3d || `3D model areálu ${camp.name}: farebné parcely podľa veľkosti, cesty, budovy a stromy`,
};
// kemp s chatkami (bez očíslovaných parciel) hovorí o chatkách a miestach, nie o parcelách
const CABINS = Object.values(camp.types || {}).some((t) => t.unit === 'cabin');
Object.assign(TEXT, {
  NOTICE: camp.notice || `Ukážka návrhu pre ${camp.name} od Kempnote. Nie je to oficiálna stránka kempu: obsadenosť je vymyslená a žiadosť sa kempu neodosiela.`,
  PAYSTEP: camp.payStep || 'Pobyt platíte priamo kempu pri príchode. Kto potrebuje, požiada o zálohovú faktúru.',
  MAPOF: CABINS ? 'chatiek a miest' : 'parciel',
  STEP1: CABINS ? 'Mapu doladím podľa skutočného rozloženia chatiek a plôch a vášho cenníka.' : 'Mapu doladím podľa skutočných rozmerov parciel a vášho cenníka.',
  PICK: CABINS ? 'chatku alebo miesto' : 'parcelu',
  CREDIT: camp.credit || 'Zdroj rozloženia: plán areálu zverejnený na webe kempu.',
});
// slovenská typografia: jednopísmenová predložka alebo spojka (v, k, s, z, a, i, o, u) neostane na konci riadku
for (const k of Object.keys(TEXT)) TEXT[k] = String(TEXT[k]).replace(/(^|[\s(„])([vkszaiouVKSZAIOU]) /g, '$1$2 ');
const CUBE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 20 7.500v9L12 21l-8-4.500v-9z"/><path d="M4 7.500 12 12l8-4.500M12 12v9"/></svg>';
const RAW = FLOW3D ? {
  TOUR_BTN: '<button type="button" class="btn btn-glass" id="open3d">' + CUBE + 'Pozrieť kemp v 3D</button>',
  // vedľa plátna je bočný panel, do ktorého sa pri žiadosti presunie formulár (70 % parcela v 3D, 30 % formulár)
  TOUR_DLG: `<dialog class="tour" id="tour" aria-label="Výber miesta v 3D: ${esc0(camp.name)}"><div class="tour-bar"><strong>Vyberte si miesto</strong><button type="button" class="tour-x" id="tourX">Zavrieť</button></div><div class="tour-main"><div id="tourHost"></div><aside class="tour-side" id="tourSide" aria-label="Žiadosť o rezerváciu" hidden></aside></div></dialog>`,
} : {
  TOUR_BTN: HAS3D ? '<button type="button" class="btn btn-hero" id="open3d"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 20 7.500v9L12 21l-8-4.500v-9z"/><path d="M4 7.500 12 12l8-4.500M12 12v9"/></svg>' + (camp.view === 'top' ? 'Otvoriť kemp v 3D' : 'Prejsť sa po kempe v 3D') + '</button>' : '',
  TOUR_DLG: HAS3D ? `<dialog class="tour" id="tour" aria-label="3D prehliadka: ${esc0(camp.name)}"><div class="tour-bar"><strong>${esc0(camp.name)} v&nbsp;3D</strong><button type="button" class="tour-x" id="tourX">Zavrieť</button></div><div id="tourHost"></div></dialog>` : '',
};
// aplikácia pre majiteľa (Recepcia): len kemp, ktorý ju má pripravenú (camp.json: admin)
const ADMIN = camp.admin || '';
RAW.FACTS = (camp.facts || []).length ? '<section class="facts"><h3>Dobré vedieť</h3><dl>' + camp.facts.map((f) => '<div><dt>' + esc0(f[0]) + '</dt><dd>' + esc0(f[1]) + '</dd></div>').join('') + '</dl></section>' : '';   // camp.json facts: pravidlá a cenník kempu v krátkych vetách
RAW.OWNER = ADMIN
  ? `<aside class="owner" aria-labelledby="hown"><div><p class="eyebrow">Pre majiteľa kempu</p><h3 id="hown">Každá žiadosť príde do aplikácie Recepcia</h3><p>Dopyty zoradené a označené, kalendár obsadenosti, platby a odpoveď hosťovi zo šablóny na dve ťuknutia.</p></div><a class="btn" href="${esc0(ADMIN)}">Otvoriť Recepciu</a></aside>`
  : `<aside class="owner" aria-labelledby="hown"><div><p class="eyebrow">Pre majiteľa kempu</p><h3 id="hown">Takto môže vyzerať rezervácia vo vašom kempe</h3><p>3D model areálu, výber miesta a žiadosti, ktoré vám chodia zoradené a označené.</p></div><a class="btn" href="${SITE}">Pozrieť ponuku</a></aside>`;
RAW.DONE_ADMIN = ADMIN ? `<a class="btn btn-sign" href="${esc0(ADMIN)}#dopyty" target="_blank" rel="noopener">Pozrieť ju v aplikácii Recepcia</a>` : '';
RAW.TOUR_BTN2 = HAS3D ? '<button type="button" class="btn btn-line btn-sm" id="open3d2">Otvoriť v 3D</button>' : '';
// farba značky kempu nahradí modrú zo šablóny (camp.json: brand = { light: [farba, tmavšia, odkaz], dark: [farba, tmavšia, odkaz] })
const B = camp.brand;
const brandVars = (c) => `--sign:${c[0]};--sign-deep:${c[1]};--link:${c[2] || c[0]}`;
// stránka s panelom (flow 'app') je vždy biela, tmavý režim nemá: farba značky je len na znaku v hlavičke
// kemp so svojím webom (camp.json: web = { cesta, logo, w, h, ikona }): v hlavičke rezervácie je jeho logo, vedie na web v jazyku hosťa (len jazyky, ktoré web naozaj má) a ikona stránky je tá istá
const WEB = camp.web && fs.existsSync(path.join(dir, camp.web.logo)) ? camp.web : null;
const LOGO = WEB && `<a class="brand logo" id="brand" href="${WEB.cesta}"><img src="${WEB.logo}" width="${WEB.w}" height="${WEB.h}" fetchpriority="low" alt="${esc0(camp.name)}, web kempu"><span class="brand-t"><small>Ukážka, nie oficiálna stránka kempu</small></span></a>`;
// náhľad odkazu vo WhatsApp, Messengeri a e-maile: nahlad.jpg (1200 × 630) vedľa stránky, inak bez obrázka
const OG = fs.existsSync(path.join(dir, 'nahlad.jpg')) ? 'https://ukazka.kempnote.sk/kempy/' + slug + '/' : '';
RAW.OG = OG ? ['og:type|website', 'og:url|' + OG, 'og:title|' + camp.name + ' – rezervácia miesta v 3D (ukážka)', 'og:description|Vyberte si parcelu priamo v 3D kempe a hneď uvidíte cenu. Ukážka návrhu, nie oficiálna stránka kempu.', 'og:image|' + OG + 'nahlad.jpg', 'og:image:width|1200', 'og:image:height|630']
  .map((x) => { const i = x.indexOf('|'); return '<meta property="' + x.slice(0, i) + '" content="' + esc0(x.slice(i + 1)) + '">'; }).concat('<meta name="twitter:card" content="summary_large_image">').join('\n') : '';
RAW.BRAND_CSS = !B ? '' : FLOWAPP ? `:root{${brandVars(B.light)}}` : `:root{${brandVars(B.light)}}@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){${brandVars(B.dark)}}}:root[data-theme="dark"]{${brandVars(B.dark)}}`;
TEXT.CAP3D = HAS3D ? '3D model podľa plánu areálu. Tlačidlom nad obrázkom si ho otvoríte priamo v prehliadači.' : '3D model podľa plánu areálu. V ostrej verzii sa dá otáčať priamo na webe.';
function esc0(x) { return String(x).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;'); }
const data = {};
for (const k of keep) if (camp[k] !== undefined) data[k] = camp[k];
if (FLOWAPP) {   // stránka s ponukou: geometriu kempu má mapa (camp3d.js), stránke stačia zmerané údaje o miestach
  for (const k of ['extent', 'boundary', 'water', 'lakes', 'pools', 'roads', 'roundabouts', 'areas', 'buildings', 'trees', 'conifers', 'hit', 'startV', 'focusX']) delete data[k];
  // budovy na mape (camp.json popisy: [názov, meno budovy, plochy alebo bazéna, alebo bod]): stránke stačí stred obrysu
  const outline = (n) => (Array.isArray(n) ? [n] : ([].concat(camp.buildings, camp.areas, camp.pools || [], camp.boxes || []).find((b) => b.name === n && b.pts) || {}).pts);
  if (camp.popisy) data.popisy = camp.popisy.map(([t, n]) => [t, outline(n)]).filter((x) => x[1]).map(([t, q]) => { const m = (i) => { const v = q.map((p) => p[i]); return Math.round((Math.min(...v) + Math.max(...v)) / 2); }; return [t, m(0), m(1)]; });
  if (camp.prijazd) data.prijazd = camp.prijazd;   // cesta z hlavnej po recepciu, nakreslená na mape celého kempu
  data.origin = camp.origin; data.info = require('./miesta-udaje.js')(camp, dir) || {};
  // zostava hosťa: kity = s čím príde -> modely z katalógu (kempy/zostavy.json), zostavy = pre ktoré miesta je hotový obrázok (fotky/z, kempy/foto/zostavy.cjs)
  const kf = path.join(__dirname, 'zostavy.json'), zf = path.join(dir, 'fotky', 'z', 'zostavy.json');
  if (fs.existsSync(kf)) {
    data.kity = JSON.parse(fs.readFileSync(kf, 'utf8')); delete data.kity['//'];
    // veci z katalógu (názov, záložka, druh, dĺžka): stránka z nich vie, s čím hosť podľa svojej zostavy príde, aj kým sa 3D nenačítalo
    data.veci = Object.fromEntries(JSON.parse(fs.readFileSync(path.join(__dirname, 'viewer', 'catalog.json'), 'utf8')).map((e) => [e.id, [e.n, /^(pristresok|vybava)$/.test(e.tab) ? 'doplnky' : e.tab, e.cat, e.L]]));
  }
  if (fs.existsSync(zf)) data.zostavy = JSON.parse(fs.readFileSync(zf, 'utf8'));
  if (data.lodges) data.lodges = data.lodges.map((q) => (fs.existsSync(path.join(dir, 'fotky', 'n', q.id.toLowerCase() + '.webp')) ? { ...q, foto: true } : q));   // chatka so zábermi zblízka má v zozname fotku
  const vf = path.join(dir, 'fotky', 'z', 'vybava.json'); if (fs.existsSync(vf)) data.vybava = JSON.parse(fs.readFileSync(vf, 'utf8'));   // čo sa k vzorovej zostave na ktoré miesto už nezmestí (kempy/foto/vybava.cjs)
  if (WEB) data.web = { cesta: WEB.cesta, jazyky: ['en', 'de', 'pl', 'cs'].filter((l) => fs.existsSync(path.join(dir, WEB.cesta, l, 'index.html'))) };
  // obsadenosť po nociach zhodná s ukážkou Recepcie (súbor vyrába Recepcia); keď chýba, stránka si vzorovú obsadenosť dopočíta
  const of = path.join(dir, 'obsadenost.json'); if (fs.existsSync(of)) data.obsadenost = JSON.parse(fs.readFileSync(of, 'utf8'));
}

const jpg = path.join(dir, 'render_3d.jpg');
const render = fs.existsSync(jpg) ? 'data:image/jpeg;base64,' + fs.readFileSync(jpg).toString('base64') : '';
// úvodná plocha: záber zo živej 3D prehliadky (hero.webp, na telefón hero-m.webp), inak render z Blenderu
// stránka s panelom (flow 'app') má vlastný záber orezaný presne ako mapa, ktorá ho vystrieda (fotky/uvod.webp, na telefón uvod-m.webp)
const pick1 = (l, or) => l.find((f) => fs.existsSync(path.join(dir, f))) || or;
const hero = pick1(FLOWAPP ? ['fotky/uvod.webp', 'hero.webp'] : ['hero.webp'], render), heroM = pick1(FLOWAPP ? ['fotky/uvod-m.webp', 'hero-m.webp'] : ['hero-m.webp'], hero);

const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
// preklady stránky a 3D prehliadky: kempy/i18n/*.json (spoločné) + kempy/<slug>/i18n*.json (texty kempu)
// formát { "slovenský text": ["English", "Deutsch", "Polski"] }; kľúč s | sú tvary podľa čísla (EN a DE 2, PL 3), {x} sa musí zhodovať
const LANGS = ['en', 'de', 'pl', 'cs'], I18N = { en: {}, de: {}, pl: {}, cs: {} }, i18nBad = [];   // poradie prekladov v slovníku: [en, de, pl, cs]
const i18nFiles = [path.join(__dirname, 'i18n'), dir].flatMap((d) => (fs.existsSync(d) ? fs.readdirSync(d).filter((n) => (d === dir ? /^i18n.*\.json$/ : /\.json$/).test(n)).map((n) => path.join(d, n)) : []));
for (const file of i18nFiles) {
  const t = JSON.parse(fs.readFileSync(file, 'utf8'));
  for (const [k, v] of Object.entries(t)) {
    if (k.startsWith('//')) continue;
    if (!Array.isArray(v) || v.length !== LANGS.length) { i18nBad.push(path.basename(file) + ': ' + k + ' (treba ' + LANGS.length + ' preklady)'); continue; }
    const ph = (x) => [...new Set(String(x).match(/\{\w+\}/g) || [])].sort().join();
    v.forEach((x, i) => {
      const lang = LANGS[i];
      if (ph(x) !== ph(k)) i18nBad.push(lang + ' ' + k + ': nesedí {…}');
      if (k.includes('|') && x.split('|').length !== (lang === 'pl' || lang === 'cs' ? 3 : 2)) i18nBad.push(lang + ' ' + k + ': počet tvarov');
      if (I18N[lang][k] != null && I18N[lang][k] !== x) i18nBad.push(lang + ' ' + k + ': dva rôzne preklady');
      I18N[lang][k] = x;
    });
  }
}
if (i18nBad.length) { console.error('preklady:\n  ' + i18nBad.join('\n  ')); process.exit(1); }
let html = tpl
  .replace('/*CAMP_DATA*/null', JSON.stringify(data).replace(/</g, '\\u003c'))
  .replace('/*I18N_DATA*/null', () => (FLOWAPP ? 'window.PARCELA_I18N || null' : JSON.stringify(I18N).replace(/</g, '\\x3c')))
  .replace(/\{\{NAME\}\}/g, esc(camp.name))
  .replace(/\{\{PLACE\}\}/g, esc(camp.place || ''))
  .replace(/\{\{SITE\}\}/g, SITE)
  .replace(/<source media="[^"]*" srcset="\{\{HERO_M\}\}">/, (m) => (heroM && heroM !== hero ? m.replace('{{HERO_M}}', heroM) : ''))
  .replace(/<picture class="hero-pic">[\s\S]*?<\/picture>/, (m) => (hero ? m.replace('{{HERO}}', () => hero) : ''))
  .replace("fill='%230a5bab'", B ? "fill='%23" + B.light[0].replace('#', '') + "'" : "fill='%230a5bab'")
  .replace(/\{\{(H1|LEAD3D|LEAD|NOTICE|NOTE|ALT3D|CAP3D|MAPOF|STEP1|PICK|CREDIT|PAYSTEP)\}\}/g, (m, k) => esc(TEXT[k]))
  .replace(/\{\{(TOUR_BTN2|TOUR_BTN|TOUR_DLG|FACTS|OWNER|DONE_ADMIN|BRAND_CSS|OG)\}\}/g, (m, k) => RAW[k]);
// úvodný záber je najväčšia vec na prvej obrazovke: začne sa sťahovať skôr než logo a skript
html = html.replace('{{PRELOAD}}\n', () => (hero && !hero.startsWith('data:') ? [[heroM, '(max-width: 700px)'], [hero, '(min-width: 700.02px)']].map(([f, m]) => '<link rel="preload" as="image" href="' + f + '" media="' + m + '" fetchpriority="high">').join('\n') + '\n' : ''));
if (FLOWAPP && WEB) html = html.replace(/<a class="brand"[\s\S]*?<\/a>/, () => LOGO).replace(/<link rel="icon"[^>]*>/, () => '<link rel="icon" type="image/png" href="' + WEB.ikona + '">');
if (FLOWAPP) {   // stránka s ponukou má byť na prvé otvorenie čo najľahšia
  // preklady: každý jazyk má vlastný súbor, stránka si stiahne len ten, ktorý treba (slovenčina žiadny)
  const jd = path.join(dir, 'jazyk'); fs.mkdirSync(jd, { recursive: true });
  // odtlačok verzie: stránka z vyrovnávacej pamäte telefónu si k sebe pýtala novší slovník a polovica textov ostala po slovensky (22. 12. 2026). Slovník preto nesie číslo verzie
  // a keď k stránke nepatrí, stránka sa raz načíta znova; mapa má odtlačok v adrese.
  const print = (s) => require('crypto').createHash('sha1').update(s).digest('hex').slice(0, 8), VER = print(tpl + JSON.stringify(I18N) + JSON.stringify(data));
  for (const l of LANGS) fs.writeFileSync(path.join(jd, l + '.js'), 'window.PARCELA_V="' + VER + '";window.PARCELA_I18N=' + JSON.stringify({ [l]: I18N[l] }).replace(/</g, '\\x3c') + ';\n');
  const v3 = path.join(dir, 'camp3d.js'); html = html.replace("s.src = 'camp3d.js'", () => "s.src = 'camp3d.js?v=" + (fs.existsSync(v3) ? print(fs.readFileSync(v3)) : VER) + "'").replace("'<script src=\"jazyk/' + L + '.js\">", () => "'<script src=\"jazyk/' + L + '.js?v=" + VER + "\">").replace('/*VERZIA*/', () => "if (window.PARCELA_V && PARCELA_V !== '" + VER + "') { var vk = 'parcela-nova-verzia'; try { if (sessionStorage.getItem(vk) !== '" + VER + "') { sessionStorage.setItem(vk, '" + VER + "'); location.reload(); } } catch (e) { /* bez úložiska ostane stránka, ako je */ } }");
  // komentáre a odsadenie zo šablóny do stránky nejdú; názvy ani poradie sa nemenia
  const es = require('esbuild'), min = (s, o) => es.transformSync(s, { minifyWhitespace: true, charset: 'utf8', legalComments: 'none', ...o }).code.trim();
  html = html.replace(/<style>([\s\S]*?)<\/style>/g, (m, s) => '<style>' + min(s, { loader: 'css' }) + '</style>').replace(/<script>([\s\S]*?)<\/script>/g, (m, s) => '<script>' + min(s, { target: 'es2020' }) + '</script>');
}
fs.writeFileSync(path.join(dir, 'index.html'), html);
console.log('wrote', path.join(dir, 'index.html'), Math.round(html.length / 1024) + ' kB');
