// Spoločný základ správy webu: uložený obsah, rozpísané veci, hlášky dole, okná, náhľad webu a zmena poradia ťahaním.
import * as O from '../obsah.js';
import { h, zn, foto, datum } from '../bloky.js';

export { h, zn, datum };
export const WEB = '../';
const D = document;
export const $ = (q, r = D) => r.querySelector(q);
export const $$ = (q, r = D) => [...r.querySelectorAll(q)];
export const kopia = (o) => JSON.parse(JSON.stringify(o));
export const rovnake = (a, b) => JSON.stringify(a) === JSON.stringify(b);
export const TEL = matchMedia('(max-width: 899px)');
export const DOTYK = matchMedia('(pointer: coarse)');
export const KLUD = matchMedia('(prefers-reduced-motion: reduce)');
/** smerovač v sprava.js sem dá funkciu, ktorá znova nakreslí otvorenú obrazovku */
export const obrazovka = { prekresli() {}, chod() {} };

/* ---- slovenská sadzba: predložka neostane na konci riadku, číslo sa neodtrhne od jednotky ---- */
const NB = '\u{a0}';
function nb(s) {
  for (let i = 0; i < 2; i++) s = s.replace(/(^|[\s(„])([aikosuvzAIKOSUVZ]|do|na|za|po|od|zo|vo|so|ku) (?=\S)/g, `$1$2${NB}`);
  return s.replace(/(\d) (?=€|%|fot|nov[ií]n|víkend|znak)/g, '$1' + NB).replace(/(\d\.) (?=\p{Ll}|\d)/gu, '$1' + NB);
}
function vysadz(koren) {
  const w = D.createTreeWalker(koren, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) { const t = w.currentNode; if (t.data.length < 3 || t.parentElement.closest('textarea, option')) continue; const n = nb(t.data); if (n !== t.data) t.data = n; }
}
/** vloží HTML a vysádza ho */
export function vloz(el, html) { el.innerHTML = html; vysadz(el); return el; }
export const pocet = (n, a, b, c) => `${n} ${n === 1 ? a : n > 1 && n < 5 ? b : c}`;

/* ---- dátumy ---- */
const dva = (n) => String(n).padStart(2, '0');
const naIso = (d) => `${d.getFullYear()}-${dva(d.getMonth() + 1)}-${dva(d.getDate())}`;
export const dnes = () => naIso(new Date());
export function kedy(t) {
  const d = new Date(t), cas = `${d.getHours()}:${dva(d.getMinutes())}`; if (Date.now() - t < 90000) return 'pred chvíľou';
  if (naIso(d) === dnes()) return 'dnes o ' + cas; return naIso(d) === naIso(new Date(Date.now() - 864e5)) ? 'včera o ' + cas : `${d.getDate()}. ${d.getMonth() + 1}. o ${cas}`;
}
/** '2. – 6. 4.' → [[2, 4], [6, 4]], '25. 7.' → [[25, 7], [25, 7]]; iný zápis vráti null */
export function rozober(s) {
  const m = String(s).replace(/\s/g, '').match(/^(\d{1,2})\.(?:(\d{1,2})\.)?(?:[–-](\d{1,2})\.(\d{1,2})\.)?$/); if (!m || (!m[2] && !m[4])) return null;
  const od = [+m[1], +(m[2] || m[4])]; return [od, m[3] ? [+m[3], +m[4]] : od];
}
export const zloz = ([d, m], [d2, m2]) => (m === m2 ? (d === d2 ? `${d}. ${m}.` : `${d}. – ${d2}. ${m}.`) : `${d}. ${m}. – ${d2}. ${m2}.`);

/* ---- rozpísané veci: ukladajú sa samy, na web sa dostanú až tlačidlom ---- */
const KR = 'pullmann-sprava-rozpisane';
export const R = (() => { try { return { novinky: {}, ...JSON.parse(localStorage.getItem(KR) || '{}') }; } catch { return { novinky: {} }; } })();
let casR = 0;
export function odloz(hned) { clearTimeout(casR); const f = () => { try { localStorage.setItem(KR, JSON.stringify(R)); } catch { /* plné úložisko: rozpísané ostane aspoň v pamäti */ } }; if (hned) f(); else casR = setTimeout(f, 200); }
addEventListener('pagehide', () => odloz(true)); D.addEventListener('visibilitychange', () => { if (D.hidden) odloz(true); });
const maRozpisane = () => Object.keys(R).some((k) => (k === 'novinky' ? Object.keys(R.novinky).length : k !== 'minule' && k !== 'zaklady' && R[k]));

/* ---- obsah webu tak, ako je uložený ---- */
export const S = {};
const adresy = new Map();
const najviac = (ms, slub) => Promise.race([slub, new Promise((_, zle) => setTimeout(() => zle(new Error('trvá to pridlho')), ms))]);
/** úložisko fotiek v prehliadači sa vie zaseknúť; stránka sa preto ukáže aj bez nich */
async function pripravFotky(zoz) { await Promise.all(zoz.filter((f) => /^idb:/.test(f) && !adresy.has(f)).map(async (f) => { try { const a = await najviac(5000, O.adresaFotky(f)); if (a) adresy.set(f, a); } catch { /* miesto fotky ostane prázdne */ } })); }
/** adresa fotky pre <img>; '' znamená, že fotka v tomto prehliadači už nie je */
export const src = (f, maly = true) => { const a = /^idb:/.test(f) ? adresy.get(f) : f; return a ? foto(a, WEB, maly) : ''; };
/** to isté pre funkcie z bloky.js, ktoré si adresu z názvu skladajú samy */
export const preWeb = (zoz) => (zoz || []).map((f) => (/^idb:/.test(f) ? adresy.get(f) : f)).filter(Boolean);
export async function nacitajObsah() {
  for (const ms of [500, 1500, 0]) { try { Object.assign(S, await O.nacitaj(WEB, { surovy: true })); break; } catch (e) { if (!ms) throw e; await new Promise((ok) => setTimeout(ok, ms)); } } /* slabý signál v kempe: skúsi to trikrát */
  await pripravFotky([...S.galeria, ...S.novinky.concat(Object.values(R.novinky)).flatMap((n) => n.fotky || [])]);
}
/** zmenší a uloží fotku, vráti jej kľúč */
export async function novaFotka(subor) { const k = await najviac(30000, O.pridajFotku(subor)); await pripravFotky([k]); return k; }
/** čo je na webe práve teraz, aj keď to pred chvíľou uložilo druhé okno */
export const naWebe = async (cast) => { try { return (await O.nacitaj(WEB, { surovy: true }))[cast]; } catch { return S[cast]; } };
/** spojí dve úpravy toho istého obsahu: z = východisko, m = moje, o = druhé okno; čo som nezmenil ja, ostane podľa druhého okna */
export function zluc(z, m, o) {
  if (rovnake(m, z) || rovnake(m, o)) return o; if (rovnake(o, z)) return m;
  const zoz = [z, m, o].every(Array.isArray), sId = (A) => A.every((q) => q && q.id);
  if (zoz && [z, m, o].every(sId)) { const v = (A, id) => A.find((q) => q.id === id); return [...m.filter((q) => v(o, q.id) || !v(z, q.id) || !rovnake(q, v(z, q.id))).map((q) => (v(z, q.id) && v(o, q.id) ? zluc(v(z, q.id), q, v(o, q.id)) : q)), ...o.filter((q) => !v(m, q.id) && !v(z, q.id))]; }
  if (zoz) return z.length === m.length && m.length === o.length ? m.map((q, i) => zluc(z[i], q, o[i])) : m;
  if ([z, m, o].every((q) => q && typeof q === 'object' && !Array.isArray(q))) return Object.fromEntries([...new Set([...Object.keys(m), ...Object.keys(o)])].map((k) => [k, zluc(z[k], m[k], o[k])]).filter(([, v]) => v !== undefined));
  return m;
}
/** uloží časť obsahu na web; veta sa ukáže dole aj s tlačidlom Vrátiť späť */
export async function zapis(cast, hodnota, veta, { spat = true } = {}) {
  const pred = S[cast];
  try { await O.uloz(cast, hodnota); } catch { hlas('Nepodarilo sa to uložiť. Skúste to o chvíľu znova, nič sa vám nestratilo.', { chyba: true }); return false; }
  S[cast] = hodnota;
  if (veta) hlas(veta, spat ? { spat: async () => { await O.uloz(cast, pred); S[cast] = pred; obrazovka.prekresli(); hlas('Je to späť tak, ako predtým.'); } } : {});
  return true;
}
/** ukážka na začiatok; fotky sa zmažú, až keď sa to už nedá vrátiť */
export async function vratUkazku() {
  const zal = localStorage.getItem(O.KLUC), roz = kopia(R); if (!zal && !maRozpisane()) { hlas('Ukážka je v pôvodnom stave, nič ste ešte nezmenili.'); return; }
  const cista = () => { for (const k of Object.keys(R)) delete R[k]; R.novinky = {}; };
  for (const c of new Set([...O.CASTI, ...Object.keys(JSON.parse(zal || '{}'))])) await O.obnov(c); cista(); odloz(true); await nacitajObsah(); obrazovka.chod('#/');
  hlas('Ukážka je znova ako na začiatku.', {
    spat: async () => { for (const [c, v] of Object.entries(JSON.parse(zal || '{}'))) await O.uloz(c, v); cista(); Object.assign(R, roz); odloz(true); await nacitajObsah(); obrazovka.prekresli(); hlas('Vaše zmeny sú späť.'); },
    poCase: () => { if (!O.zmenene() && !maRozpisane()) O.obnov(); },
  });
}

/* ---- krátka správa dole ---- */
let casH = 0, ostava = 0, odkedy = 0, poHlaske = null, lenTuH = false;
const zavriHlasku = () => { clearTimeout(casH); lenTuH = false; const el = $('.hlaska'); el.classList.remove('je'); setTimeout(() => { if (!el.classList.contains('je')) { $('p', el).textContent = ''; $('button', el).hidden = true; } }, 240); const f = poHlaske; poHlaske = null; f?.(); };
const meraj = (ms) => { clearTimeout(casH); ostava = ms; odkedy = Date.now(); casH = setTimeout(zavriHlasku, ms); };
/** hláška, ktorá patrí len k tejto obrazovke, s ňou aj zmizne */
export const zavriTu = () => { if (lenTuH) zavriHlasku(); };
export function hlas(text, { spat, poCase, chyba, lenTu } = {}) {
  const el = $('.hlaska'), p = $('p', el), b = $('button', el); zavriHlasku(); lenTuH = !!lenTu; p.onclick = zavriHlasku;   // ťuknutím na vetu sa hláška zavrie hneď
  poHlaske = poCase || null; p.textContent = ''; el.classList.toggle('zla', !!chyba); b.hidden = !spat;
  b.onclick = () => { poHlaske = null; zavriHlasku(); spat(); }; el.onpointerenter = el.onfocusin = () => { clearTimeout(casH); ostava = Math.max(2500, ostava - (Date.now() - odkedy)); }; el.onpointerleave = el.onfocusout = () => { if (el.classList.contains('je')) meraj(ostava); };
  setTimeout(() => { p.textContent = nb(text); el.classList.add('je'); }, 30); meraj(spat ? 10000 : chyba ? 9000 : 4500);
}
/** povie čítačke, čo sa stalo, bez viditeľnej správy */
export const povedz = (t) => { const e = $('#ticho'); e.textContent = ''; setTimeout(() => { e.textContent = t; }, 60); };

/* ---- okno nad stránkou; na telefóne vyjde zdola ---- */
/* kým je okno otvorené, má v histórii vlastný krok: Späť v telefóne zavrie okno a obrazovka pod ním ostane */
let zavriOkno = null, poSpat = null; if (history.state?.okno) { const z = { ...history.state }; delete z.okno; history.replaceState(z, ''); }   // obnovená stránka: okno už otvorené nie je
addEventListener('popstate', () => { if (history.state?.okno) return; const f = poSpat || zavriOkno; poSpat = zavriOkno = null; f?.(); });
export function okno({ nadpis, telo, dole = '', trieda = '' }) {
  const d = D.createElement('dialog'), navrat = D.activeElement; let stlacene = null, otvorene = 0; d.className = 'ok ' + trieda; d.setAttribute('aria-labelledby', 'ok-n');
  vloz(d, `<form method="dialog" novalidate><div class="ok-h"><h2 id="ok-n" tabindex="-1" autofocus>${nadpis}</h2><button type="button" class="kr" data-zavri aria-label="Zavrieť">${zn('krizik')}</button></div><div class="ok-t">${telo}</div>${dole ? `<div class="ok-d">${dole}</div>` : ''}</form>`);
  const hodnoty = () => JSON.stringify($$('input, textarea', d).map((e) => e.value)), prve = hodnoty();
  const otvor = () => { otvorene = performance.now(); d.classList.remove('von'); D.body.append(d); d.showModal(); history.pushState({ ...history.state, okno: 1 }, ''); zavriOkno = odidi; };
  const zavri = () => new Promise((ok) => { if (d.classList.contains('von')) return; d.classList.add('von'); setTimeout(() => {
    d.close(); d.remove(); if (navrat?.isConnected) navrat.focus({ preventScroll: true }); if (!history.state?.okno) { zavriOkno = null; ok(); return; } poSpat = ok; history.back(); setTimeout(() => { if (poSpat === ok) { poSpat = zavriOkno = null; ok(); } }, 500);
  }, KLUD.matches ? 0 : 170); });
  /* zavreté krížikom, ťuknutím vedľa, klávesom Esc alebo tlačidlom Späť: čo bolo vyplnené, sa dá ešte vrátiť */
  async function odidi() { const vyplnene = hodnoty() !== prve; await zavri(); if (vyplnene) hlas('Okno sa zavrelo, nič sa neuložilo.', { spat: otvor, lenTu: true }); }
  /* druhý klik dvojkliku, ktorým sa okno otvorilo: nesmie ho hneď zavrieť ani trafiť tlačidlo v ňom (klávesnica má detail 0) */
  d.addEventListener('click', (e) => { if (e.detail && e.timeStamp - otvorene < 400) { e.preventDefault(); e.stopImmediatePropagation(); } }, true);
  d.addEventListener('cancel', (e) => { e.preventDefault(); odidi(); }); d.addEventListener('pointerdown', (e) => { stlacene = e.target; }); d.addEventListener('click', (e) => { if ((e.target === d && stlacene === d) || e.target.closest('[data-zavri]')) odidi(); }); otvor();
  return { d, zavri };
}
/** ponuka pri tlačidle s tromi bodkami; položky [{ znak, text, urob, zmaz }] alebo [{ znak, text, kam }] pre odkaz; hned = schránka v telefóne funguje len priamo z ťuknutia */
export function ponuka(kde, nadpis, polozky) {
  const { d, zavri } = okno({ nadpis: h(nadpis), trieda: 'ok-m', telo: polozky.map((q, i) => (q.kam ? `<a class="mp" href="${h(q.kam)}" target="_blank" rel="noopener" data-i="${i}">${zn(q.znak)}${h(q.text)}</a>` : `<button type="button" class="mp${q.zmaz ? ' zm' : ''}" data-i="${i}">${zn(q.znak)}${h(q.text)}</button>`)).join('') });
  if (!TEL.matches) { const r = kde.getBoundingClientRect(), v = d.offsetHeight; d.style.cssText = `margin:0;left:${Math.max(12, r.right - d.offsetWidth)}px;top:${r.bottom + 6 + v > innerHeight - 12 ? Math.max(12, r.top - 6 - v) : r.bottom + 6}px`; }
  d.addEventListener('click', async (e) => { const q = polozky[e.target.closest('.mp')?.dataset.i]; if (!q) return; if (q.hned) q.urob(); await zavri(); if (!q.hned) q.urob?.(); });
}

/* ---- náhľad: skutočný štýl webu v samostatnom rámčeku ---- */
export function nahlad(ram, { rast, styl = '' } = {}) {
  let dok = null, caka = null, posl = null; const css = new URL(WEB + 'styl.css', D.baseURI).href, znaky = ['slnko', 'web'].map((k) => $('#z-' + k).outerHTML).join('');
  const kresli = (html) => {
    if (!dok) { caka = html; return; } if (html === posl) return; posl = html; const x = dok.getElementById('x'), stare = new Map([...x.querySelectorAll('img')].map((i) => [i.getAttribute('src'), i])); x.innerHTML = html;
    for (const i of x.querySelectorAll('img')) { i.loading = 'eager'; const s = stare.get(i.getAttribute('src')); if (s) { stare.delete(i.getAttribute('src')); s.alt = i.alt; i.replaceWith(s); } } /* tá istá fotka neblikne */
    for (const a of x.querySelectorAll('a, button')) a.tabIndex = -1;
  };
  ram.addEventListener('load', () => {
    const d = ram.contentDocument; if (!d?.getElementById('x')) return; dok = d; if (caka !== null) kresli(caka); ram.classList.add('je');
    if (rast) new ram.contentWindow.ResizeObserver(() => { ram.style.height = Math.ceil(d.getElementById('x').getBoundingClientRect().height) + 'px'; }).observe(d.getElementById('x'));
  });
  ram.srcdoc = `<!doctype html><html lang="sk"><head><meta charset="utf-8"><link rel="stylesheet" href="${css}"><style>html{scroll-behavior:auto;scrollbar-width:thin}body{overflow-x:hidden}a,button{pointer-events:none}#x{display:flow-root}${styl}</style></head><body><svg width="0" height="0" style="position:absolute" aria-hidden="true">${znaky}</svg><div id="x"></div></body></html>`;
  return { kresli, dokument: () => dok };
}

/** fotky pretiahnuté na stránku z počítača */
export function pustanie(el, pridaj) {
  let nad = 0; const fotky = (e) => [...(e.dataTransfer?.types || [])].includes('Files'), koniec = () => { nad = 0; el.classList.remove('pusti'); };
  el.addEventListener('dragenter', (e) => { if (fotky(e)) { nad++; el.classList.add('pusti'); } }); el.addEventListener('dragleave', (e) => { if (fotky(e) && --nad <= 0) koniec(); }); el.addEventListener('dragover', (e) => { if (fotky(e)) e.preventDefault(); });
  el.addEventListener('drop', (e) => { if (!fotky(e)) return; e.preventDefault(); koniec(); pridaj([...e.dataTransfer.files]); });
}

/* ---- zmena poradia ---- */
const HRAJ = { duration: 240, easing: 'cubic-bezier(.2,.7,.2,1)' };
/** urobí zmenu v zozname a presunuté položky doplynú na nové miesto */
export function preskup(box, polozka, urob, okrem) {
  const pred = new Map($$(polozka, box).filter((e) => e !== okrem).map((e) => [e, e.getBoundingClientRect()])); urob(); if (KLUD.matches) return;
  for (const [e, a] of pred) { if (!e.isConnected) continue; const b = e.getBoundingClientRect(), x = a.left - b.left, y = a.top - b.top; if (Math.abs(x) + Math.abs(y) > 1) e.animate([{ transform: `translate(${x}px, ${y}px)` }, { transform: 'none' }], HRAJ); }
}
/** ťahanie: myšou hneď, prstom po krátkom podržaní, aby sa dalo aj posúvať stránku */
export function tahanie(box, polozka, { pocas, koniec }) {
  let p = null, v = null, x0 = 0, y0 = 0, x = 0, y = 0, dx = 0, dy = 0, cas = 0, ram = 0, bolo = false, povodne = [];
  const umiestni = () => { const b = box.getBoundingClientRect(); v.style.transform = `translate(${x - dx - b.left - v.offsetLeft}px, ${y - dy - b.top - v.offsetTop}px) scale(1.05)`; };
  function krok() {
    const dno = innerHeight - (TEL.matches ? 120 : 50); if (y < 110) scrollBy(0, (y - 110) / 6); else if (y > dno) scrollBy(0, (y - dno) / 6);
    const b = box.getBoundingClientRect(), sx = x - b.left, sy = y - b.top, zoz = $$(polozka, box), i = zoz.indexOf(v), j = zoz.findIndex((e) => e !== v && sx > e.offsetLeft && sx < e.offsetLeft + e.offsetWidth && sy > e.offsetTop && sy < e.offsetTop + e.offsetHeight);
    if (j > -1) preskup(box, polozka, () => { zoz[j][j > i ? 'after' : 'before'](v); pocas?.(); }, v); umiestni(); ram = requestAnimationFrame(krok);
  }
  function zacni() { v = p; bolo = true; povodne = $$(polozka, box); const r = v.getBoundingClientRect(); dx = x0 - r.left; dy = y0 - r.top; box.classList.add('taha'); v.classList.add('v-ruke'); navigator.vibrate?.(8); ram = requestAnimationFrame(krok); }
  function pohyb(e) { x = e.clientX; y = e.clientY; if (v || !p) return; const kus = Math.hypot(x - x0, y - y0); if (e.pointerType === 'mouse') { if (kus > 6) zacni(); } else if (kus > 9) pusti(); }
  function pusti(e, zrus) {
    clearTimeout(cas); cancelAnimationFrame(ram); removeEventListener('pointermove', pohyb); removeEventListener('pointerup', pusti); removeEventListener('pointercancel', pusti); removeEventListener('keydown', klaves, true); p = null; if (!v) return;
    const q = v, z = q.style.transform; v = null; q.style.transform = ''; q.classList.remove('v-ruke'); box.classList.remove('taha'); if (zrus) { povodne.forEach((o) => box.append(o)); pocas?.(); } if (!KLUD.matches) q.animate([{ transform: z }, { transform: 'none' }], HRAJ);
    if (!zrus && !povodne.every((o, i) => o === $$(polozka, box)[i])) koniec($$(polozka, box), q); setTimeout(() => { bolo = false; }, 60);
  }
  function klaves(e) { if (e.key === 'Escape' && v) { e.preventDefault(); e.stopPropagation(); pusti(e, true); } }
  box.addEventListener('pointerdown', (e) => {
    const q = e.target.closest(polozka); if (!q || e.button || !e.isPrimary || e.target.closest('[data-netahaj]') || $$(polozka, box).length < 2) return; p = q; x = x0 = e.clientX; y = y0 = e.clientY;
    addEventListener('pointermove', pohyb); addEventListener('pointerup', pusti); addEventListener('pointercancel', pusti); addEventListener('keydown', klaves, true); if (e.pointerType !== 'mouse') cas = setTimeout(zacni, 260);
  });
  box.addEventListener('touchmove', (e) => { if (v) e.preventDefault(); }, { passive: false }); box.addEventListener('contextmenu', (e) => { if (v || DOTYK.matches) e.preventDefault(); });
  box.addEventListener('click', (e) => { if (bolo) { e.preventDefault(); e.stopPropagation(); } }, true); box.addEventListener('dragstart', (e) => e.preventDefault());
}
