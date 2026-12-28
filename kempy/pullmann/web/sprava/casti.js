// Oznam navrchu webu, fotky v galérii, hodiny, cenník a víkendy s programom.
import { cennik as tabulky, hodiny as zoznamHodin, program as zoznamVikendov } from '../bloky.js';
import { $, $$, S, R, WEB, TEL, DOTYK, KLUD, h, zn, vloz, src, kopia, rovnake, zapis, naWebe, zluc, odloz, hlas, povedz, okno, nahlad, novaFotka, preskup, tahanie, pustanie, obrazovka, pocet, rozober, zloz } from './zaklad.js';

const hlavicka = (nadpis, vpravo = '') => `<header class="vh"><a class="kr spat" href="#/" aria-label="Späť na úvod">${zn('vlavo')}</a><h1 tabindex="-1">${nadpis}</h1>${vpravo}</header>`;
const ulozit = '<div class="akcie"><button type="button" class="tl" data-zahod>Zahodiť</button><button type="button" class="tl tl-p" data-uloz>Uložiť</button></div>';
const hosta = (co) => `<section class="ed-n" aria-labelledby="k-n"><h2 id="k-n">Takto to uvidia hostia</h2><iframe class="ram" title="${co} na webe"></iframe></section>`;
const dva = (n) => String(n).padStart(2, '0'), vyrastie = (t) => { if (CSS.supports('field-sizing', 'content')) return; t.style.height = 'auto'; t.style.height = t.scrollHeight + 4 + 'px'; };
/** rozpísaná časť: kým sa neuloží, drží sa bokom a tlačidlá Zahodiť a Uložiť sú na očiach */
function rozpis(el, cast) {
  /* základ = ako vyzeral web, keď sa začalo písať; podľa neho sa pri uložení spozná, čo medzitým uložilo druhé okno */
  const N = R[cast] || kopia(S[cast]); let zaklad = (R[cast] && R.zaklady?.[cast]) || kopia(S[cast]);
  const stav = () => { const zm = !rovnake(N, S[cast]); el.classList.toggle('bez-zmeny', !zm); $('[data-uloz]', el).disabled = !zm; };
  const zmena = () => { if (rovnake(N, S[cast])) { delete R[cast]; delete R.zaklady?.[cast]; } else { R[cast] = N; (R.zaklady ||= {})[cast] = zaklad; } odloz(); stav(); };
  const uloz = async (veta) => { const web = await naWebe(cast), ine = !rovnake(web, zaklad); S[cast] = web; const ok = await zapis(cast, ine ? zluc(zaklad, kopia(N), web) : kopia(N), veta); if (ok) { delete R[cast]; delete R.zaklady?.[cast]; odloz(true); if (ine) obrazovka.prekresli('h1'); else { zaklad = kopia(S[cast]); stav(); } } return ok; };
  el.addEventListener('click', (e) => { if (!e.target.closest('[data-zahod]')) return; const zal = kopia(N); delete R[cast]; odloz(true); obrazovka.prekresli('h1'); hlas('Zmeny sú zahodené.', { spat: () => { R[cast] = zal; odloz(true); obrazovka.prekresli(); } }); }); stav();
  return { N, zmena, uloz };
}

/* ---- oznam navrchu webu ---- */
const VETY = () => { const d = new Date(); return [['Zimná uzávierka', `Brány kempu sú cez zimu zatvorené, pripravujeme sezónu ${d.getFullYear() + (d.getMonth() > 7 ? 1 : 0)}.`], ['Otvárame', 'Sezóna sa začína, kemp je otvorený. Tešíme sa na vás.'], ['Obsadené na víkend', 'Tento víkend máme kemp plný, voľné miesta sú od nedele.']]; };
/** koľko riadkov zaberie oznam na bežnom telefóne */
function riadkov(t) { const c = document.createElement('canvas').getContext('2d'); c.font = '500 17px Figtree'; let r = 1, w = 0; for (const s of t.trim().split(/\s+/)) { const q = c.measureText(s + ' ').width; if (w && w + q > 329) { r++; w = 0; } w += q; } return r; }
export function oznam(el) {
  el.classList.add('on'); vloz(el, `${hlavicka('Oznam navrchu webu')}<div class="telo"><iframe class="pasik" title="Oznam na webe"></iframe>
<div class="on-p"><b id="on-u">Ukázať na webe</b><button type="button" class="prep" role="switch" aria-labelledby="on-u"></button></div>
<div class="on-2"><div><h2><label for="on-t">Text oznamu</label></h2><textarea id="on-t" class="rastie" rows="2" maxlength="180" aria-describedby="on-z on-c"></textarea><p class="pom" id="on-z"></p><p class="chyba" id="on-c" hidden></p></div>
<section aria-labelledby="on-h"><h2 id="on-h">Hotové vety</h2><ul class="on-v">${VETY().map(([n, t], i) => `<li><button type="button" data-veta="${i}"><b>${n}</b><span>${t}</span></button></li>`).join('')}</ul></section></div></div>${ulozit}`);
  const { N, zmena, uloz } = rozpis(el, 'oznam'), T = $('#on-t', el), prep = $('.prep', el), chyba = $('.chyba', el); T.value = N.text;
  const pas = nahlad($('.pasik', el), { rast: true, styl: `.f{height:${TEL.matches ? 96 : 150}px;background:url(${new URL(WEB, document.baseURI).href}fotky/s/uvod${TEL.matches ? '-tel' : ''}.webp) 50% 62%/cover}.oznam{transition:opacity .2s}.nie .oznam{opacity:.28}` });
  const ukaz = () => {
    const n = N.text.trim().length, r = riadkov(N.text), z = $('#on-z', el); prep.setAttribute('aria-checked', String(N.zobrazit)); vyrastie(T);
    z.textContent = n ? `${pocet(n, 'znak', 'znaky', 'znakov')}, na telefóne ${pocet(r, 'riadok', 'riadky', 'riadkov')}.${r > 3 ? ' Skúste to povedať kratšie.' : ''}` : ''; z.classList.toggle('vela', r > 3);
    pas.kresli(`<div class="${N.zobrazit ? '' : 'nie'}"><div class="f"></div><div class="oznam"><div class="ob"><p>${zn('slnko')}<span>${h(N.text.trim() || 'Tu bude váš oznam.')}</span></p><a>+421 911 201 089</a></div></div></div>`);
  };
  T.addEventListener('input', () => { if (/\n/.test(T.value)) T.value = T.value.replace(/\s*\n\s*/g, ' '); N.text = T.value; chyba.hidden = true; zmena(); ukaz(); }); prep.addEventListener('click', (e) => { if (e.detail > 1) return; N.zobrazit = !N.zobrazit; chyba.hidden = true; zmena(); ukaz(); });
  el.addEventListener('click', async (e) => {
    const v = e.target.closest('[data-veta]'); if (v) { N.text = T.value = VETY()[v.dataset.veta][1]; N.zobrazit = true; chyba.hidden = true; zmena(); ukaz(); povedz('Veta je vložená, ešte ju uložte.'); if (TEL.matches) scrollTo({ top: 0, behavior: KLUD.matches ? 'auto' : 'smooth' }); }
    if (e.target.closest('[data-uloz]')) { N.text = N.text.trim(); if (N.zobrazit && !N.text) { chyba.textContent = 'Oznam je prázdny. Napíšte vetu alebo ho vypnite.'; chyba.hidden = false; T.focus(); return; } await uloz(N.zobrazit ? 'Oznam svieti na webe.' : 'Oznam je uložený, na webe ho nevidno.'); }
  });
  ukaz(); document.fonts?.load('500 17px Figtree').then(ukaz);
}

/* ---- fotky v galérii ---- */
const NA_UVODE = 10;
export function fotky(el) {
  let vyb = null, caka = 0, cas = 0, pred = null; el.classList.add('fo');
  vloz(el, `${hlavicka('Fotky')}<div class="telo"><p class="uvodnik">${DOTYK.matches ? 'Poradie zmeníte tak, že fotku podržíte a potiahnete. Keď na ňu ťuknete, dá sa popísať alebo odstrániť.' : 'Poradie zmeníte ťahaním. Kliknite na fotku, keď ju chcete posunúť, popísať alebo odstrániť.'}</p><p class="chyba" hidden></p><div class="fg"></div></div>
<div class="akcie"><button type="button" class="tl tl-p" data-vybrat>${zn('plus')}Pridať fotky</button></div>
<div class="fl" role="toolbar" aria-label="Vybraná fotka" hidden><div class="fl-p"><button type="button" data-co="popis">${zn('ceruzka')}<span></span></button><button type="button" class="kr" data-co="koniec" aria-label="Zrušiť výber">${zn('krizik')}</button></div><div class="fl-b">${[['spat', 'vlavo', 'Dopredu'], ['dalej', 'vpravo', 'Dozadu'], ['prva', 'dom', 'Ako prvá'], ['kos', 'kos', 'Odstrániť']].map(([k, z, n]) => `<button type="button" data-co="${k}">${zn(z)}${n}</button>`).join('')}</div></div>
<input type="file" accept="image/*" multiple hidden data-vyber>`);
  const g = $('.fg', el), lista = $('.fl', el), chyba = $('.chyba', el), T = () => $$('.fg-i', g), popisF = (f) => S.popisy?.[f] || '';
  const popisky = () => { const Z = T(); Z.forEach((t, i) => t.setAttribute('aria-label', [`Fotka ${i + 1} z ${Z.length}`, popisF(t.dataset.f), i < NA_UVODE ? 'na úvodnej stránke' : ''].filter(Boolean).join(', '))); };
  function usporiadaj() { const Z = T(), [a, b] = $$('.fg-n', g); if (g.firstElementChild !== a) g.prepend(a); b.hidden = Z.length <= NA_UVODE; if (Z[NA_UVODE - 1] && Z[NA_UVODE - 1].nextElementSibling !== b) Z[NA_UVODE - 1].after(b); popisky(); }
  function kresli() {
    vyber(null); if (!S.galeria.length && !caka) { vloz(g, '<p class="prazdno">Galéria je prázdna. Pridajte prvé fotky z kempu.</p>'); return; }
    vloz(g, `<h2 class="fg-n">Na úvodnej stránke</h2>${'<span class="fg-c"></span>'.repeat(caka)}${S.galeria.map((f, i) => { const a = src(f); return `<button type="button" class="fg-i" data-f="${h(f)}" aria-pressed="false">${a ? `<img src="${h(a)}" alt="" ${i > 14 ? 'loading="lazy" ' : ''}decoding="async" draggable="false">` : ''}</button>`; }).join('')}<h2 class="fg-n">Ďalšie fotky</h2>`); usporiadaj();
  }
  function vyber(t, fokus) {
    const bola = vyb; bola?.setAttribute('aria-pressed', 'false'); vyb = t; lista.hidden = !t; el.classList.toggle('vybrate', !!t); if (!t) { if (lista.contains(document.activeElement)) bola?.focus({ preventScroll: true }); return; }
    t.setAttribute('aria-pressed', 'true'); const p = popisF(t.dataset.f), b = $('[data-co=popis]', lista); $('span', b).textContent = p || 'Pridať popis'; b.classList.toggle('bez', !p); if (fokus) $('.fl-b button', lista).focus({ preventScroll: true });
  }
  /* viac posunov za sebou je jedna zmena s jedným Vrátiť späť */
  const poradie = () => { pred ||= S.galeria; S.galeria = T().map((t) => t.dataset.f); clearTimeout(cas); cas = setTimeout(ulozPoradie, 700); };
  async function ulozPoradie() { clearTimeout(cas); if (!pred) return; const po = S.galeria; S.galeria = pred; pred = null; if (!rovnake(po, S.galeria)) await zapis('galeria', po, 'Nové poradie fotiek je na webe.'); }
  function posun(kam) { const Z = T(), i = Z.indexOf(vyb); if (kam < 0 || kam >= Z.length || kam === i) return; preskup(g, '.fg-i', () => { Z[kam][kam > i ? 'after' : 'before'](vyb); usporiadaj(); }); vyb.scrollIntoView({ block: 'nearest', behavior: KLUD.matches ? 'auto' : 'smooth' }); povedz(`Fotka je na mieste ${kam + 1}${kam < NA_UVODE ? ', na úvodnej stránke' : ''}.`); poradie(); }
  function popisFotky() {
    const t = vyb, f = t.dataset.f, { d, zavri } = okno({ nadpis: 'Popis fotky', telo: `<img class="pf" src="${h(src(f))}" alt="">${poleDlhe('pf-t', 'Čo je na nej?', popisF(f), 'Nemusí byť. Ukáže sa pod fotkou, keď si ju hosť zväčší, a prečíta ho čítačka nevidiacim.')}`, dole: '<button class="tl tl-p">Uložiť</button>' }); if (!TEL.matches) $('#pf-t', d).focus();
    $('form', d).addEventListener('submit', async (e) => { e.preventDefault(); const v = $('#pf-t', d).value.trim().replace(/\s*\n\s*/g, ' '), q = { ...S.popisy }; if (v) q[f] = v; else delete q[f]; await zavri(); if (v !== popisF(f) && await zapis('popisy', q, v ? 'Popis je uložený.' : 'Popis je odstránený.')) { popisky(); if (vyb === t) vyber(t); } });
  }
  lista.addEventListener('click', async (e) => {
    const co = e.target.closest('button')?.dataset.co, i = T().indexOf(vyb); if (!co) return;
    if (co === 'spat') posun(i - 1); else if (co === 'dalej') posun(i + 1); else if (co === 'prva') posun(0); else if (co === 'koniec') vyber(null); else if (co === 'popis') popisFotky();
    else { await ulozPoradie(); const t = vyb, dalsia = T()[i + 1] || T()[i - 1]; if (!await zapis('galeria', S.galeria.filter((_, j) => j !== i), 'Fotka je odstránená z webu.')) return; vyber(null); preskup(g, '.fg-i', () => { t.remove(); usporiadaj(); }); (dalsia || $('[data-vybrat]', el)).focus({ preventScroll: true }); if (!S.galeria.length) kresli(); }
  });
  g.addEventListener('click', (e) => { const t = e.target.closest('.fg-i'); if (t) vyber(t === vyb ? null : t, e.detail === 0); });
  const klav = (e) => { if (!vyb || $('dialog[open]')) return; const o = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (e.key === 'Escape') { const t = vyb; vyber(null); t.focus({ preventScroll: true }); } else if (o && (e.target === vyb || lista.contains(e.target))) { e.preventDefault(); posun(T().indexOf(vyb) + o); } }; document.addEventListener('keydown', klav);
  tahanie(g, '.fg-i', { pocas: usporiadaj, koniec: () => { vyber(null); poradie(); } });
  const vst = $('[data-vyber]', el); $('[data-vybrat]', el).addEventListener('click', () => vst.click()); vst.addEventListener('change', () => { const f = [...vst.files]; vst.value = ''; pridaj(f); }); pustanie(el, pridaj);
  async function pridaj(F) {
    if (!F.length) return; await ulozPoradie(); chyba.hidden = true; caka = F.length; kresli(); scrollTo({ top: 0 }); const nove = [], zle = []; for (const s of F) { try { nove.push(await novaFotka(s)); } catch { zle.push(s.name); } } caka = 0;
    if (nove.length) await zapis('galeria', [...nove, ...S.galeria], nove.length === 1 ? 'Fotka je na webe, na úvode je ako prvá.' : `${pocet(nove.length, '', 'fotky sú', 'fotiek je')} na webe, na úvode sú ako prvé.`); if (el.isConnected) kresli();
    if (zle.length) { chyba.textContent = zle.length === 1 ? `Fotku „${zle[0]}“ sa nepodarilo otvoriť. Skúste vybrať inú.` : `Tieto fotky sa nepodarilo otvoriť: ${zle.join(', ')}. Skúste vybrať iné.`; chyba.hidden = false; povedz(chyba.textContent); }
  }
  kresli(); return { koniec: () => { document.removeEventListener('keydown', klav); ulozPoradie(); } };
}

/* ---- riadky, ktoré sa prepisujú na mieste; názov, poradie a odstránenie sú v okne pri ceruzke ---- */
const pole = (id, nazov, hodnota, pom = '', dalsie = '') => `<div class="pl"><label for="${id}">${nazov}</label><input id="${id}" value="${h(hodnota)}" autocomplete="off" ${dalsie}>${pom ? `<p class="pom">${pom}</p>` : ''}</div>`;
function poleDlhe(id, nazov, hodnota, pom = '') { return `<div class="pl"><label for="${id}">${nazov}</label><textarea id="${id}" class="rastie" rows="2">${h(hodnota)}</textarea>${pom ? `<p class="pom">${pom}</p>` : ''}</div>`; }
const presuny = (i, n) => `<div class="pr"><button type="button" class="tl" data-ide="-1"${i ? '' : ' disabled'}>${zn('dole', 'hore')}Vyššie</button><button type="button" class="tl" data-ide="1"${i < n - 1 ? '' : ' disabled'}>${zn('dole')}Nižšie</button><button type="button" class="tl tl-c" data-prec>${zn('kos')}Odstrániť</button></div>`;
const idZ = (nazov, ma) => { const z = nazov.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 30) || 'riadok'; let id = z, i = 2; while (ma.includes(id)) id = z + '-' + i++; return id; };
/** okno na úpravu jedného riadku zoznamu Z; i = -1 pridáva nový; po(kde) prekreslí zoznam */
function oknoRiadku({ Z, i, nadpis, polia, citaj, po, pozor = '' }) {
  const { d, zavri } = okno({ nadpis, telo: `${polia}<p class="chyba" role="alert" hidden></p>${i < 0 ? '' : presuny(i, Z.length) + (pozor && `<p class="pom">${pozor}</p>`)}`, dole: `<button class="tl tl-p">${i < 0 ? 'Pridať' : 'Hotovo'}</button>` }); if (!TEL.matches) $('input, textarea', d).focus();
  const chyba = (t, q) => { const c = $('.chyba', d); c.textContent = t; c.hidden = false; $(q, d).focus(); };
  $('form', d).addEventListener('submit', async (e) => { e.preventDefault(); if (d.classList.contains('von')) return; const v = citaj(d, chyba); if (!v) return; if (i < 0) Z.push(v); else Z[i] = v; await zavri(); po(i < 0 ? Z.length - 1 : i); });
  d.addEventListener('click', async (e) => { const b = e.target.closest('button'); if (!b || d.classList.contains('von')) return; /* okno sa už zatvára: druhý klik dvojkliku by urobil to isté ešte raz */ if (b.dataset.ide) { const j = i + +b.dataset.ide; [Z[i], Z[j]] = [Z[j], Z[i]]; await zavri(); po(j); } else if ('prec' in b.dataset) { const [q] = Z.splice(i, 1); await zavri(); po(-1); hlas(`„${q.n || q}“ je odstránené, ešte to uložte.`, { spat: () => { Z.splice(i, 0, q); po(i); } }); } });
}
const blysk = (e) => { if (!e) return; e.scrollIntoView({ block: 'center' }); e.classList.add('blysk'); $('[data-uprav]', e)?.focus({ preventScroll: true }); setTimeout(() => e.classList.remove('blysk'), 1400); };

/* ---- hodiny ---- */
/** hodiny v jednom tvare, inak sa nový čas nedostane aj do viet v poriadku kempu: 9.00 → 9:00, 10 – 18 h → 10:00 – 18:00, do 22 h → do 22:00 */
export function casNaWeb(s) {
  const H = (n) => +n < 25;
  return s.trim().replace(/(\d)\s*[-–]\s*(?=\d)/g, '$1 – ').replace(/(?<![\d.:])(\d{1,2})\.([0-5]\d)(?![\d.])/g, (q, a, b) => (H(a) ? a + ':' + b : q))
    .replace(/(?<![\d.:])(\d{1,2})(:\d\d)? – (\d{1,2})(:\d\d)?(?![\d:.])(\s*(?:hod\.?|h)(?![\p{L}]))?/gu, (q, a, am, b, bm, j) => (H(a) && H(b) && (am || bm || j || q === s.trim()) ? a + (am || ':00') + ' – ' + b + (bm || ':00') : q))
    .replace(/(?<=(?:^|\s)(?:od|do) )(\d{1,2})\s*(?:hod\.?|h)(?=$|,)/gi, (q, a) => (H(a) ? a + ':00' : q));
}
export function hodiny(el) {
  el.classList.add('dv'); vloz(el, `${hlavicka('Hodiny')}<div class="telo ed-2"><div><p class="uvodnik">Nový čas sa ukáže všade na webe. Rezervácia a odpovede recepcie majú v tejto ukážke pôvodné hodiny.</p><p class="chyba" hidden></p><ul class="po-z"></ul><button type="button" class="tl" data-pridaj>${zn('plus')}Pridať riadok</button></div>${hosta('Hodiny')}</div>${ulozit}`);
  const { N, zmena, uloz } = rozpis(el, 'hodiny'), z = $('.po-z', el), chyba = $('.chyba', el); let nah = null;
  const ukaz = () => { if (TEL.matches) return; nah ||= nahlad($('.ram', el), { rast: true }); nah.kresli(`<div class="ob" style="padding-block:24px 30px"><h3>Hodiny</h3>${zoznamHodin(N)}</div>`); };
  const kresli = () => { vloz(z, N.map((q, i) => `<li class="po" data-i="${i}"><label class="po-n" for="hd-${i}">${h(q.n)}</label><textarea id="hd-${i}" class="rastie" rows="1">${h(q.h)}</textarea><button type="button" class="kr" data-uprav aria-label="Upraviť riadok ${h(q.n)}">${zn('ceruzka')}</button></li>`).join('')); $$('textarea', z).forEach(vyrastie); ukaz(); }, po = (i) => { zmena(); kresli(); blysk(z.children[i]); };
  const okienko = (i) => oknoRiadku({ Z: N, i, nadpis: i < 0 ? 'Nový riadok' : 'Upraviť riadok', po, polia: pole('r-n', 'Názov', N[i]?.n || '', '', 'placeholder="Napríklad Bufet pri bazéne"') + pole('r-h', 'Kedy', N[i]?.h || '', '', 'placeholder="Napríklad denne 10:00 – 18:00"'),
    citaj: (d, ch) => { const n = $('#r-n', d).value.trim(), c = casNaWeb($('#r-h', d).value); if (!n) return ch('Chýba názov, napríklad Recepcia.', '#r-n'); if (!c) return ch('Chýba čas, napríklad denne 8:00 – 20:00.', '#r-h'); return { id: N[i]?.id || idZ(n, N.map((q) => q.id)), n, h: c }; } });
  z.addEventListener('input', (e) => { const t = e.target; if (/\n/.test(t.value)) t.value = t.value.replace(/\s*\n\s*/g, ' '); N[t.closest('.po').dataset.i].h = t.value; vyrastie(t); chyba.hidden = true; zmena(); ukaz(); }); z.addEventListener('keydown', (e) => { if (e.key === 'Enter' && e.target.tagName === 'TEXTAREA') { e.preventDefault(); e.target.blur(); } });
  z.addEventListener('change', (e) => { const t = e.target, v = casNaWeb(t.value); if (v !== t.value) { t.value = v; N[t.closest('.po').dataset.i].h = v; zmena(); ukaz(); } }); /* 8:00-20:00 → 8:00 – 20:00 */
  el.addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return; if ('pridaj' in b.dataset) okienko(-1); else if ('uprav' in b.dataset) okienko(+b.closest('.po').dataset.i); if (!('uloz' in b.dataset)) return;
    const i = N.findIndex((q) => !q.h.trim()); if (i < 0) { uloz('Hodiny sú uložené a už sú na webe.'); return; } chyba.textContent = `Pri riadku „${N[i].n}“ chýba čas. Doplňte ho alebo riadok odstráňte ceruzkou.`; chyba.hidden = false; z.children[i].append(chyba); $('textarea', z.children[i]).focus(); povedz(chyba.textContent);
  });
  kresli();
}

/* ---- cenník ---- */
const SUMA = '\\d{1,4}(?: \\d{3})?(?:,\\d{2})?', DOBRA = new RegExp(`^(?:(?:od|do|cca) )?(?:${SUMA}(?: €)?(?: [/–] ))*${SUMA} €(?: / \\p{L}+)?$`, 'u'), PERCENTA = /^[−-]?\d+(?:,\d+)? ?%$/;
/* ceny, ktoré web ukazuje aj na úvode pri ubytovaní */
const NA_KARTE = { m: 'Parcela M', l: 'Parcely L a XL', v: 'Voľné státie a stany', ch: 'Chatka pod lipami', u: 'Izby v ubytovni' };
/** samotné číslo doplní na sumu: 14 → 14,00 €; inak vráti null */
export const naSumu = (s) => { const m = String(s ?? '').trim().match(/^(\d{1,4})(?:[.,](\d{1,2}))?\s*(?:€|eur|euro|eura|e)?$/i); return m ? `${+m[1]},${(m[2] || '').padEnd(2, '0')} €` : null; };
/* slová, ktoré môžu stáť namiesto sumy */
const SLOVA = /^(?:zdarma|zadarmo|bezplatne|v cene|v cene pobytu|dohodou|podľa dohody|na vyžiadanie|podľa cien za osobu)$/i;
const prvaSuma = (s) => { const m = String(s || '').match(/\d+(?:,\d+)?/); return m ? parseFloat(m[0].replace(',', '.')) : 0; };
/** čo sa na cene nezdá: { text, navrh } alebo null, keď je v poriadku; zdarma a podobné slová sú v poriadku */
export function pozriCenu(v, predtym) {
  const s = String(v ?? '').trim().replace(/\s+/g, ' '); if (!s) return { text: 'Chýba cena.' }; if (PERCENTA.test(s) || SLOVA.test(s) || s === String(predtym ?? '').trim()) return null; if (!/\d/.test(s)) return { text: 'Toto nevyzerá ako cena. Napíšte sumu, napríklad 13,50 €, alebo slovo zdarma.' };
  if (/^(?:od )?0+(?:[.,]0+)?\s*(?:€|eur[oa]?)?(?:\s*\/.*)?$/i.test(s)) return { text: 'Cena je nula. Ak je to naozaj bez platenia, napíšte slovo zdarma.', navrh: 'zdarma' };
  if (!DOBRA.test(s)) { const n = s.replace(/([\d.,])o/gi, (_, q) => q + '0').replace(/\s*(?:€|\beur[oa]?\b)/gi, ' €').replace(/(\d)\.(\d)/g, '$1,$2').replace(/(\d,\d)(?!\d)/g, (q) => q + '0').replace(/\s*[-–]\s*/g, ' – ').replace(/\s*\/\s*/g, ' / ').replace(/\s+/g, ' ').trim(); const navrh = [naSumu(n) || '', n, n + ' €'].find((o) => DOBRA.test(o)) || ''; return { text: 'Cena nevyzerá ako suma.' + (navrh ? '' : ' Napíšte ju napríklad takto: 13,50 €.'), navrh }; }
  const a = prvaSuma(s), b = prvaSuma(predtym); return a && b && (a > b * 3 || a < b / 3) ? { text: `Doteraz tu bolo ${predtym}. Je nová cena správna?` } : null;
}
export function cennik(el) {
  let sk = 0, nah = null; el.classList.add('dv', 'cn');
  vloz(el, `${hlavicka('Cenník', `<button type="button" class="tl nh" data-nahlad>${zn('oko')}Náhľad</button>`)}<div class="telo ed-2"><div><p class="uvodnik">Toto sú ceny na webe. Rezervácia v tejto ukážke počíta ďalej s pôvodnými.</p><div class="zal" role="group" aria-label="Časť cenníka"></div><div data-cast></div></div>${hosta('Cenník')}</div>${ulozit}`);
  const { N, zmena, uloz } = rozpis(el, 'cennik'), c = $('[data-cast]', el), teraz = (id) => S.cennik.skupiny.flatMap((s) => s.polozky).find((p) => p.id === id), bezLeta = new Set(),
    /* letná cena, ktorú niekto len vymazal, chýba; keď ju zruší v okne pri ceruzke, platí jedna cena celý rok */
    maLeto = (p) => !!p.l || (!!teraz(p.id)?.l && !bezLeta.has(p.id)), pozriLeto = (p) => (p.l ? pozriCenu(p.l, teraz(p.id)?.l) : maLeto(p) ? { text: `Chýba cena v lete, doteraz to bolo ${teraz(p.id).l}. Bez nej bude aj v lete platiť ${p.c}.` } : null), upozornenie = (p) => pozriCenu(p.c, teraz(p.id)?.c) || pozriLeto(p);
  const html = () => `<div class="ob" style="padding-block:20px 34px">${tabulky(N, { polozka: 'Položka', cena: 'Cena', mimo: 'Mimo leta' })}</div>`;
  const ukaz = (kam) => { if (TEL.matches) return; nah ||= nahlad($('.ram', el), { rast: true }); nah.kresli(html()); if (kam !== undefined) setTimeout(() => { const t = nah.dokument()?.querySelectorAll('.cen')[kam]; if (t) nah.dokument().documentElement.scrollTop = t.offsetTop - 16; }, 80); };
  const okienkoCeny = (kde, menovka, hodnota) => `<label class="cn-c"><span>${menovka}</span><input data-cena="${kde}" value="${h(hodnota)}" autocomplete="off"${naSumu(hodnota) ? ' inputmode="decimal"' : ''}></label>`;
  const riadok = (p, i) => `<li class="po" data-i="${i}"><p class="po-n">${h(p.n)}${NA_KARTE[p.id] ? '<small>Ukazuje sa aj na úvode pri ubytovaní</small>' : ''}</p><div class="cn-d${maLeto(p) && Math.max(p.c.length, (p.l || '').length) < 11 ? ' dve' : ''}">${maLeto(p) ? okienkoCeny('c', 'Mimo leta', p.c) + okienkoCeny('l', 'V lete', p.l || '') : okienkoCeny('c', 'Celý rok', p.c)}</div><button type="button" class="kr" data-uprav aria-label="Upraviť položku ${h(p.n)}">${zn('ceruzka')}</button><div class="upoz" hidden></div></li>`;
  function pozri(q, ticho) {
    const p = N.skupiny[sk].polozky[q.dataset.i], u = $('.upoz', q), T = $$('input', q), zla = T.map((t) => [t, t.dataset.cena === 'l' ? pozriLeto(p) : pozriCenu(t.value, teraz(p.id)?.c)]).find(([, o]) => o); T.forEach((t) => t.removeAttribute('aria-invalid')); u.hidden = !zla; if (!zla) return;
    const [t, o] = zla, k = [t.dataset.cena, o.text, o.navrh].join('|'); if (u.dataset.k !== k) { u.dataset.k = k; vloz(u, `${zn('pozor')}<span>${h(o.text)}</span>${o.navrh ? `<button type="button" data-oprav="${h(o.navrh)}" data-kde="${t.dataset.cena}">Opraviť na ${h(o.navrh)}</button>` : ''}`); } /* tlačidlo, na ktoré práve mieri myš, sa nesmie vymeniť za nové */ t.setAttribute('aria-invalid', 'true'); if (!ticho) povedz(o.text);
  }
  function kresli() {
    vloz($('.zal', el), [...N.skupiny.map((s) => s.nazov), 'Platnosť'].map((n, i) => `<button type="button" data-sk="${i}" aria-pressed="${i === sk}">${h(n)}</button>`).join('')); const s = N.skupiny[sk]; if (!s) { platnost(); return; }
    vloz(c, `<ul class="po-z">${s.polozky.map(riadok).join('')}</ul><button type="button" class="tl" data-pridaj>${zn('plus')}Pridať položku</button><section class="cn-p"><h2>Poznámky pod tabuľkou</h2><ul>${(s.pozn || []).map((t, i) => `<li data-pz="${i}"><p>${h(t)}</p><button type="button" class="kr" data-uprav-pz aria-label="Upraviť poznámku">${zn('ceruzka')}</button></li>`).join('')}</ul><button type="button" class="tl" data-pridaj-pz>${zn('plus')}Pridať poznámku</button></section>`);
    for (const q of $$('.po', c)) { const p = s.polozky[q.dataset.i]; $$('input', q).forEach((t) => t.setAttribute('aria-label', `${p.n}, ${t.dataset.cena === 'l' ? 'cena v lete' : maLeto(p) ? 'cena mimo leta' : 'cena'}`)); pozri(q, true); }
  }
  function platnost() {
    const z = rozober(N.leto), iso = (q) => (q ? `${N.platny.slice(0, 4)}-${dva(q[1])}-${dva(q[0])}` : '');
    vloz(c, `<div class="pt"><div class="pl"><label for="pt-o">Cenník platí od</label><input type="date" id="pt-o" value="${h(N.platny)}"></div><fieldset><legend>Letné ceny platia</legend><div class="pl2"><div class="pl"><label for="pt-a">Od</label><input type="date" id="pt-a" value="${iso(z?.[0])}"></div><div class="pl"><label for="pt-b">Do</label><input type="date" id="pt-b" value="${iso(z?.[1])}"></div></div><p class="pom" data-leto></p></fieldset><p class="chyba" role="alert" hidden></p></div>`); $('[data-leto]', c).textContent = `Nad letnými cenami bude napísané „${N.leto}“.`;
  }
  /** čo je zle na dátumoch v časti Platnosť: [pole, veta] alebo null */
  function zlaPlatnost() {
    const [o, a, b] = ['#pt-o', '#pt-a', '#pt-b'].map((q) => $(q, c)); if (!o) return null; const r = +o.value.slice(0, 4);
    if (!o.value || r < 2020 || r > new Date().getFullYear() + 3) return [o, 'Skontrolujte, od ktorého dňa cenník platí.']; if (!a.value) return [a, 'Vyberte, kedy sa leto začína.']; if (!b.value) return [b, 'Vyberte, kedy sa leto končí.'];
    return b.value.slice(5) < a.value.slice(5) ? [b, 'Koniec leta je skôr ako začiatok, opravte dátum.'] : null;
  }
  function ukazPlatnost(z) { const u = $('.pt .chyba', c); $$('.pt input', c).forEach((q) => q.removeAttribute('aria-invalid')); u.hidden = !z; u.textContent = z ? z[1] : ''; z?.[0].setAttribute('aria-invalid', 'true'); }
  c.addEventListener('change', (e) => {
    if (!/^pt-[oab]$/.test(e.target.id)) return; const z = zlaPlatnost(), v = (q) => $(q, c).value, d = (q) => [+q.slice(8), +q.slice(5, 7)]; ukazPlatnost(z); if (z) return;
    N.platny = v('#pt-o'); N.leto = zloz(d(v('#pt-a')), d(v('#pt-b'))); $('[data-leto]', c).textContent = `Nad letnými cenami bude napísané „${N.leto}“.`; zmena(); ukaz();
  });
  const po = (i) => { zmena(); kresli(); ukaz(sk); blysk($$('.po', c)[i]); };
  function okienko(i) {
    const Z = N.skupiny[sk].polozky, p = Z[i] || { n: '', c: '', l: '' };
    oknoRiadku({ Z, i, nadpis: i < 0 ? 'Nová položka' : 'Upraviť položku', po, pozor: NA_KARTE[p.id] ? `Táto cena je aj na úvode webu pri ubytovaní (${NA_KARTE[p.id]}). Keby ste ju odstránili, ostane tam prázdne miesto.` : '', polia: poleDlhe('c-n', 'Názov', p.n) + `<div class="pl2">${pole('c-c', 'Cena', p.c, '', 'placeholder="13,50 €"')}${pole('c-l', 'Cena v lete', p.l)}</div><p class="pom">Letnú cenu nechajte prázdnu, ak je cena rovnaká celý rok.</p>`,
      citaj: (d, ch) => { const n = $('#c-n', d).value.trim().replace(/\s*\n\s*/g, ' '), a = $('#c-c', d).value.trim(), b = $('#c-l', d).value.trim(); if (!n) return ch('Chýba názov položky.', '#c-n'); if (!a) return ch('Chýba cena, napríklad 13,50 €.', '#c-c'); if (b) bezLeta.delete(p.id); else bezLeta.add(p.id); return { id: p.id || idZ(n, N.skupiny.flatMap((s) => s.polozky.map((q) => q.id))), n, c: naSumu(a) || a, l: b && (naSumu(b) || b) }; } });
  }
  function okienkoPozn(i) { const s = N.skupiny[sk]; s.pozn ||= []; oknoRiadku({ Z: s.pozn, i, nadpis: i < 0 ? 'Nová poznámka' : 'Upraviť poznámku', po: () => { zmena(); kresli(); ukaz(sk); }, polia: poleDlhe('p-t', 'Text poznámky', s.pozn[i] || ''), citaj: (d, ch) => $('#p-t', d).value.trim().replace(/\s*\n\s*/g, ' ') || ch('Napíšte text poznámky.', '#p-t') }); }
  c.addEventListener('focusin', (e) => { if (e.target.dataset.cena) setTimeout(() => e.target.select(), 0); });
  c.addEventListener('input', (e) => { const k = e.target.dataset.cena; if (!k) return; N.skupiny[sk].polozky[e.target.closest('.po').dataset.i][k] = e.target.value; zmena(); ukaz(); });
  c.addEventListener('focusout', (e) => { const t = e.target, k = t.dataset?.cena, q = t.closest('.po'); if (!k || !q?.isConnected) return; const v = naSumu(t.value) || t.value.trim(); if (v !== t.value) { t.value = v; N.skupiny[sk].polozky[q.dataset.i][k] = v; zmena(); ukaz(); } pozri(q); });
  c.addEventListener('keydown', (e) => { if (e.key !== 'Enter' || !e.target.dataset.cena) return; const Z = $$('input', c), d = Z[Z.indexOf(e.target) + 1]; if (d) d.focus(); else e.target.blur(); });
  el.addEventListener('click', (e) => {
    const b = e.target.closest('button'), q = b?.closest('.po'); if (!b) return;
    if (b.dataset.sk) { sk = +b.dataset.sk; kresli(); ukaz(sk < N.skupiny.length ? sk : 0); $(`[data-sk="${sk}"]`, el).focus({ preventScroll: true }); } else if ('pridaj' in b.dataset) okienko(-1); else if ('uprav' in b.dataset) okienko(+q.dataset.i); else if ('pridajPz' in b.dataset) okienkoPozn(-1); else if ('upravPz' in b.dataset) okienkoPozn(+b.closest('li').dataset.pz);
    else if (b.dataset.oprav) { const t = $(`[data-cena="${b.dataset.kde}"]`, q); t.value = N.skupiny[sk].polozky[q.dataset.i][b.dataset.kde] = b.dataset.oprav; zmena(); ukaz(); pozri(q); t.focus(); }
    else if ('nahlad' in b.dataset) { const { d } = okno({ nadpis: 'Takto to uvidia hostia', trieda: 'ok-n', telo: '<iframe class="ram" title="Cenník na webe"></iframe>' }); nahlad($('.ram', d), { rast: true }).kresli(html()); } else if ('uloz' in b.dataset) ulozCennik();
  });
  async function ulozCennik() {
    const zp = zlaPlatnost(); if (zp) { ukazPlatnost(zp); zp[0].focus(); return; }
    const zle = N.skupiny.flatMap((s, i) => s.polozky.map((p, j) => ({ i, j, p, u: upozornenie(p) }))).filter((q) => q.u), hotovo = () => uloz('Cenník je uložený, nové ceny sú na webe.'); if (!zle.length) { await hotovo(); return; }
    const { d, zavri } = okno({ nadpis: 'Pozrite sa na ceny', telo: `<ul class="zl">${zle.map((q) => `<li><b>${h(q.p.n)}</b><span>${h([q.p.c, q.p.l].filter(Boolean).join(', v lete ') || 'bez ceny')}</span><small>${h(q.u.text)}</small></li>`).join('')}</ul>`, dole: '<button type="button" class="tl" data-aj>Uložiť aj tak</button><button type="button" class="tl tl-p" data-naspat>Opraviť</button>' });
    d.addEventListener('click', async (e) => { if (e.target.closest('[data-aj]')) { await zavri(); hotovo(); } if (e.target.closest('[data-naspat]')) { await zavri(); sk = zle[0].i; kresli(); const r = $$('.po', c)[zle[0].j]; r.scrollIntoView({ block: 'center' }); $('[aria-invalid=true]', r)?.focus({ preventScroll: true }); } });
  }
  kresli(); ukaz();
}

/* ---- víkendy s programom ---- */
const DEN = (t) => new Date(t + 'T12:00').toLocaleDateString('sk-SK', { weekday: 'long', day: 'numeric', month: 'long' });
export function vikendy(el) {
  const P = S.program, rok = +P.rok, isoZ = (q) => (q ? `${rok}-${dva(q[1])}-${dva(q[0])}` : ''), kluc = ([d]) => { const z = rozober(d); return z ? z[0][1] * 100 + z[0][0] : 9999; }, zoradit = (A) => A.slice().sort((a, b) => kluc(a) - kluc(b));
  const minule = R.minule?.rok < rok ? R.minule.nazvy.filter((n) => !P.akcie.some(([, q]) => q === n)) : []; el.classList.add('dv', 'vi');
  vloz(el, `${hlavicka('Víkendy s programom')}<div class="telo ed-2"><div><div class="vi-h"><p><b>Rok ${rok}</b><span>${P.akcie.length ? pocet(P.akcie.length, 'víkend', 'víkendy', 'víkendov') : 'zatiaľ prázdny'}</span></p>${rovnake(zoradit(P.akcie), P.akcie) ? '' : '<button type="button" class="tl" data-zorad>Zoradiť podľa dátumu</button>'}</div>
<ul class="vi-z">${P.akcie.map(([d, n], i) => `<li><button type="button" data-i="${i}"><b>${h(d)}</b><span>${h(n)}</span>${zn('ceruzka')}</button></li>`).join('')}</ul>
${minule.length ? `<section class="vi-m" aria-labelledby="vi-mn"><h2 id="vi-mn">Čo sa z roku ${R.minule.rok} zopakuje?</h2><p class="pom">Vyberte víkend a dajte mu nový dátum.</p><ul>${minule.map((n) => `<li><button type="button" class="tl" data-minule="${h(n)}">${zn('plus')}${h(n)}</button></li>`).join('')}</ul><button type="button" class="sip" data-bez>Skryť návrhy</button></section>` : ''}
<div class="vi-v"><div><b>Veta nad zoznamom</b><p>${h(P.dalej || 'Žiadna')}</p></div><button type="button" class="kr" data-dalej-veta aria-label="Zmeniť vetu nad zoznamom">${zn('ceruzka')}</button></div>
<button type="button" class="tl" data-rok>${zn('kalendar')}Začať rok ${rok + 1}</button></div>${hosta('Program')}</div>
<div class="akcie"><button type="button" class="tl tl-p" data-pridaj>${zn('plus')}Pridať víkend</button></div>`);
  if (!TEL.matches) nahlad($('.ram', el), { rast: true }).kresli(`<div class="ob nv2" style="display:block;padding-block:20px 30px"><aside style="position:static"><h2>Víkendy s programom ${rok}</h2><p>${h(P.dalej)}</p>${zoznamVikendov(P)}</aside></div>`);
  const uloz = async (co, veta, fokus = 'h1') => { if (await zapis('program', { ...S.program, ...co }, veta)) obrazovka.prekresli(fokus); };
  function okienko(i, nazov = '') {
    const [d0, n0] = P.akcie[i] || ['', nazov], z = rozober(d0), hr = `min="${rok}-01-01" max="${rok}-12-31"`;
    const { d, zavri } = okno({ nadpis: i < 0 ? 'Nový víkend' : 'Upraviť víkend', telo: `<div class="pl2"><div class="pl"><label for="v-a">Od</label><input type="date" id="v-a" ${hr} value="${isoZ(z?.[0])}"></div><div class="pl"><label for="v-b">Do</label><input type="date" id="v-b" ${hr} value="${isoZ(z?.[1])}"></div></div><p class="pom" data-dni></p>${poleDlhe('v-n', 'Názov', n0)}<p class="chyba" role="alert" hidden></p>`, dole: `${i < 0 ? '' : `<button type="button" class="tl tl-c" data-prec>${zn('kos')}Odstrániť</button>`}<button class="tl tl-p">${i < 0 ? 'Pridať' : 'Uložiť'}</button>` });
    const A = $('#v-a', d), B = $('#v-b', d), M = $('#v-n', d), chyba = (t, q) => { const c = $('.chyba', d); c.textContent = t; c.hidden = false; q.focus(); }, dni = () => { $('[data-dni]', d).textContent = A.value ? (B.value && B.value !== A.value ? `${DEN(A.value)} až ${DEN(B.value)}` : DEN(A.value)) : 'Keď vyberiete piatok, nedeľa sa doplní sama.'; }; dni(); if (i < 0 && !TEL.matches) A.focus();
    A.addEventListener('change', () => { if (A.value && (!B.value || B.value < A.value)) { const q = new Date(A.value + 'T12:00'); q.setDate(q.getDate() + ({ 5: 2, 6: 1 }[q.getDay()] || 0)); B.value = `${q.getFullYear()}-${dva(q.getMonth() + 1)}-${dva(q.getDate())}`; } dni(); }); B.addEventListener('change', dni);
    $('form', d).addEventListener('submit', async (e) => {
      e.preventDefault(); const n = M.value.trim().replace(/\s*\n\s*/g, ' '), q = (t) => [+t.slice(8), +t.slice(5, 7)]; if (!A.value) return chyba('Vyberte, kedy sa víkend začína.', A); const rA = +A.value.slice(0, 4), rB = +B.value.slice(0, 4);
      if (rA !== rok || (B.value && rB !== rok && !(rB === rok + 1 && A.value.slice(5, 7) === '12'))) return chyba(rA === rok + 1 ? `Toto je program na rok ${rok}. Víkendy na rok ${rok + 1} pridáte, keď dole pod zoznamom začnete rok ${rok + 1}.` : `Toto je program na rok ${rok}, opravte rok v dátume.`, rA !== rok ? A : B); if (B.value && B.value < A.value) return chyba('Koniec je skôr ako začiatok, opravte dátum.', B); if (!n) return chyba('Chýba názov, napríklad Tatarákový víkend.', M);
      const v = [zloz(q(A.value), q(B.value || A.value)), n], Z = P.akcie.slice(); if (i < 0) Z.push(v); else Z[i] = v; await zavri(); return uloz({ akcie: zoradit(Z) }, i < 0 ? 'Víkend je pridaný na web.' : 'Víkend je upravený aj na webe.', i < 0 ? '[data-pridaj]' : `[data-i="${i}"]`);
    });
    $('[data-prec]', d)?.addEventListener('click', async () => { await zavri(); uloz({ akcie: P.akcie.filter((_, j) => j !== i) }, 'Víkend je odstránený z webu.'); });
  }
  function veta() {
    const { d, zavri } = okno({ nadpis: 'Veta nad zoznamom', telo: `${poleDlhe('v-d', 'Text', P.dalej || '')}<ul class="on-v">${[`Program na rok ${P.akcie.length ? rok + 1 : rok} pripravujeme.`, 'Program ešte dopĺňame.', ''].map((t) => `<li><button type="button" data-t="${t}"><span>${t || 'Bez vety'}</span></button></li>`).join('')}</ul>`, dole: '<button class="tl tl-p">Uložiť</button>' }), T = $('#v-d', d);
    d.addEventListener('click', (e) => { const b = e.target.closest('[data-t]'); if (b) T.value = b.dataset.t; }); $('form', d).addEventListener('submit', async (e) => { e.preventDefault(); await zavri(); uloz({ dalej: T.value.trim() }, 'Veta je uložená.', '[data-dalej-veta]'); });
  }
  function novyRok() {
    const { d, zavri } = okno({ nadpis: `Začať rok ${rok + 1}?`, telo: `<p>${P.akcie.length ? `Víkendy z roku ${rok} zmiznú z webu a zoznam bude prázdny. Ich názvy vám tu ostanú, nebudete ich písať znova.` : `Zoznam bude pripravený na rok ${rok + 1}.`}</p>`, dole: `<button type="button" class="tl" data-zavri>Ešte nie</button><button class="tl tl-p">Začať rok ${rok + 1}</button>` });
    $('form', d).addEventListener('submit', async (e) => { e.preventDefault(); if (P.akcie.length) R.minule = { rok, nazvy: [...new Set(P.akcie.map(([, n]) => n))] }; odloz(true); await zavri(); await uloz({ rok: rok + 1, akcie: [], dalej: `Program na rok ${rok + 1} pripravujeme.` }, `Rok ${rok + 1} je pripravený, môžete pridávať.`); scrollTo(0, 0); });
  }
  el.addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; if (b.dataset.i) okienko(+b.dataset.i); else if ('pridaj' in b.dataset) okienko(-1); else if (b.dataset.minule) okienko(-1, b.dataset.minule); else if ('zorad' in b.dataset) uloz({ akcie: zoradit(P.akcie) }, 'Víkendy sú zoradené podľa dátumu.'); else if ('dalejVeta' in b.dataset) veta(); else if ('rok' in b.dataset) novyRok(); else if ('bez' in b.dataset) { delete R.minule; odloz(true); obrazovka.prekresli('h1'); } });
}
