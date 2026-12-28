// Správanie webu kempu: hlavička, prechádzka v úvode, mapa kempu s ikonami, prezeranie fotiek. Mapu okolia nahrá až keď sa k nej hosť blíži.
import { zn } from './bloky.js';
const D = document, H = D.documentElement, $ = (q, r = D) => r.querySelector(q), $$ = (q, r = D) => [...r.querySelectorAll(q)], C = H.dataset.c, L = H.dataset.l || './';
const KLUD = matchMedia('(prefers-reduced-motion: reduce)');

/* ---- hlavička, menu, jazyk ---- */
const pos = () => H.classList.toggle('dole', scrollY > 40); addEventListener('scroll', pos, { passive: true }); pos();
/* Späť v telefóne zavrie, čo je otvorené nad stránkou (fotka, výlet, menu), a neodíde preč: kým je to otvorené, má v histórii vlastný krok */
let zavriNad = null, potom = null; if (history.state?.nad) { const y = history.state.y; history.replaceState(null, ''); history.scrollRestoration = 'auto'; if (y) addEventListener('load', () => setTimeout(() => scrollTo({ top: y, behavior: 'instant' }))); }   /* obnovená stránka s otvorenou kartou: karta sa zavrie, hosť ostane na svojom mieste */ const po = () => { const f = potom; potom = null; f?.(); };
const nad = {
  otvorene(zavri) { if (!zavriNad) { history.scrollRestoration = 'manual'; history.pushState({ nad: 1, y: Math.round(scrollY) }, ''); } zavriNad = zavri; },
  zavrete(dalej) { const bolo = zavriNad && history.state?.nad; zavriNad = null; potom = dalej || null; if (!bolo) { po(); return; } history.back(); if (dalej) setTimeout(po, 500); },
};
addEventListener('popstate', () => {
  if (history.state?.nad) return; const f = zavriNad; zavriNad = null; f?.();
  setTimeout(() => { history.scrollRestoration = 'auto'; po(); });   // prehliadač vracia stránku na staré miesto až po tejto udalosti; na vybranú časť sa preto skáče až potom
});
const men = $('.men'), otvor = (ano, dalej) => { if (ano === H.classList.contains('otv')) return; H.classList.toggle('otv', ano); men?.setAttribute('aria-expanded', String(ano)); if (ano) nad.otvorene(() => otvor(false)); else nad.zavrete(dalej); };
men?.addEventListener('click', () => otvor(!H.classList.contains('otv'))); addEventListener('keydown', (e) => { if (e.key === 'Escape' && H.classList.contains('otv')) { otvor(false); men.focus(); } });
$('#menu')?.addEventListener('click', (e) => { const a = e.target.closest('a'); if (!a || !H.classList.contains('otv') || e.ctrlKey || e.metaKey || e.shiftKey) return; e.preventDefault(); otvor(false, () => { location.href = a.href; }); });
/* zmena jazyka: hosť ostane na tom istom mieste stránky (všetky jazyky majú rovnaké poradie častí, líši sa len dĺžka textov) */
const jaz = $('[data-jazyk]'), KOTVY = 'main section, main h1, main h2, main table, main li, main article:not(.vk):not(.pc)', kotvy = () => $$(KOTVY).filter((q) => !q.closest('aside'));
jaz?.addEventListener('change', () => {
  const j = jaz.value, K = kotvy(), e = scrollY > 60 && K.filter((q) => q.getClientRects().length && q.getBoundingClientRect().top < 130).pop(); try { localStorage.setItem('parcela-jazyk', j); if (e) sessionStorage.setItem('pullmann-miesto', JSON.stringify([K.indexOf(e), Math.round(e.getBoundingClientRect().top)])); } catch { /* bez úložiska */ }
  const zv = location.pathname.replace(/index\.html$/, ''), koren = new URL(C || './', location.href).pathname, zvysok = zv.slice(koren.length).replace(/^(cs|en|de|pl)\//, ''); location.href = koren + (j === 'sk' ? '' : j + '/') + zvysok + (e ? '' : location.hash);
});
function naMiesto() { let m = null; try { m = JSON.parse(sessionStorage.getItem('pullmann-miesto')); sessionStorage.removeItem('pullmann-miesto'); } catch { /* bez úložiska */ } const e = m && kotvy()[m[0]]; if (e?.getClientRects().length) scrollTo({ top: e.getBoundingClientRect().top + scrollY - m[1], behavior: 'instant' }); }
addEventListener('pageshow', () => { if (jaz) jaz.value = H.lang; });   // po tlačidle Späť si prehliadač pamätá naposledy zvolený jazyk, stránka je však v inom

/* ---- prechádzka kempom v úvode ---- */
const uvod = $('.uvod');
if (uvod) {
  const sceny = $$('.sc-f', uvod), za = $$('.za', uvod), txt = $$('.sct', uvod); let teraz = 'uvod', poradie = za.map((b) => b.dataset.sc);
  const napln = (p) => { if (!p || p.firstChild) return Promise.resolve(); const k = p.dataset.sc; p.style.setProperty('--p', p.dataset.poz); p.innerHTML = `<source media="(max-width: 899px)" type="image/avif" srcset="${C}fotky/s/${k}-tel.avif"><source media="(max-width: 899px)" srcset="${C}fotky/s/${k}-tel.webp"><source type="image/avif" srcset="${C}fotky/s/${k}.avif"><img src="${C}fotky/s/${k}.webp" alt="">`; return $('img', p).decode().catch(() => {}); };
  const el = (k) => sceny.find((p) => p.dataset.sc === k); let krok = 0;
  async function chod(k) {
    if (k === teraz) return; teraz = k; const ja = ++krok; za.forEach((b) => { const j = b.dataset.sc === k; b.classList.toggle('je', j); b.setAttribute('aria-pressed', String(j)); });
    const b = za.find((q) => q.dataset.sc === k), pas = b.parentElement; if (pas.scrollWidth > pas.clientWidth) pas.scrollTo({ left: b.offsetLeft - pas.clientWidth / 2 + b.offsetWidth / 2, behavior: KLUD.matches ? 'auto' : 'smooth' });
    await Promise.race([napln(el(k)), new Promise((r) => setTimeout(r, 1200))]); if (ja !== krok) return; sceny.forEach((p) => p.classList.toggle('je', p.dataset.sc === k)); txt.forEach((q) => { q.hidden = q.dataset.sc !== k; });
    napln(el(poradie[(poradie.indexOf(k) + 1) % poradie.length]));
  }
  uvod.addEventListener('click', (e) => { const b = e.target.closest('.za'); if (b) chod(b.dataset.sc); }); uvod.addEventListener('pointerover', (e) => { const b = e.target.closest('.za'); if (b) napln(el(b.dataset.sc)); });
  const vedla = (o) => chod(poradie[(poradie.indexOf(teraz) + o + poradie.length) % poradie.length]); $('.pas', uvod).addEventListener('keydown', (e) => { const o = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!o) return; e.preventDefault(); vedla(o); za[poradie.indexOf(teraz)].focus(); });
  let sx = null; uvod.addEventListener('touchstart', (e) => { sx = e.target.closest('.pas') || e.touches.length > 1 ? null : [e.touches[0].clientX, e.touches[0].clientY]; }, { passive: true }); uvod.addEventListener('touchend', (e) => { if (!sx) return; const dx = e.changedTouches[0].clientX - sx[0], dy = e.changedTouches[0].clientY - sx[1]; if (Math.abs(dx) > 46 && Math.abs(dx) > Math.abs(dy) * 1.6) vedla(dx < 0 ? 1 : -1); sx = null; }, { passive: true });
  addEventListener('load', () => setTimeout(() => napln(el(poradie[1])), 900)); uvod.scena = chod;
}

/* ---- mapa kempu: ikona otvorí kartu s fotkou ---- */
const planO = $('.plan-o');
if (planO) {
  const plan = $('.plan', planO), ik = $$('.ik', planO), kar = $$('.pc', planO); let otv = null;
  const poradie = ['recepcia', 'vjazd', 'vtaky', 'servis', 'ihrisko', 'zahrada', 'sprchy', 'kuchynka', 'chatka', 'potok', 'trampoliny', 'ubytovna', 'kuchyna', 'sport', 'ohnisko', 'bazen', 'restauracia', 'cyklo'];
  function ukaz(m, { fokus = true, posun, klik } = {}) {
    otv = m; ik.forEach((b) => { const j = b.dataset.m === m; b.classList.toggle('je', j); b.setAttribute('aria-expanded', String(j)); }); let k = null;
    kar.forEach((q) => { q.hidden = q.dataset.m !== m; if (!q.hidden) { k = q; $$('img[data-src]', q).forEach((i) => { i.src = i.dataset.src; i.removeAttribute('data-src'); }); const f = $('.pc-f', q); if (f) f.scrollLeft = 0; } });
    if (!k) return; if (fokus) $('h3', k).focus({ preventScroll: true }); const ako = KLUD.matches ? 'auto' : 'smooth';
    if (posun) (plan.offsetHeight > innerHeight - 90 ? ik.find((b) => b.dataset.m === m) : plan).scrollIntoView({ block: 'center', behavior: ako }); else if (klik) { const r = k.getBoundingClientRect(), dole = r.bottom + 14 - innerHeight; if (dole > 0) scrollBy({ top: Math.min(dole, r.top - 76), behavior: ako }); }   // popis pod mapou musí byť po ťuknutí na ikonu vidieť
  }
  planO.addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; if (b.classList.contains('ik')) ukaz(b.dataset.m, { fokus: false, klik: true }); else if (b.dataset.krok) ukaz(poradie[(poradie.indexOf(otv) + +b.dataset.krok + poradie.length) % poradie.length], { fokus: false }); });
  $$('.pc-f', planO).forEach((f) => f.addEventListener('scroll', () => { const i = Math.round(f.scrollLeft / f.clientWidth); $$('.pc-b i', f).forEach((b, j) => b.classList.toggle('je', j === i)); }, { passive: true }));
  D.addEventListener('click', (e) => { const b = e.target.closest('[data-ukaz]'); if (b) ukaz(b.dataset.ukaz, { posun: true }); });
  /* vedľa mapy (na telefóne pod ňou) je vždy jedna karta, aby bolo jasné, čo ikony robia */
  new IntersectionObserver((z, o) => { if (z.some((q) => q.isIntersecting)) { o.disconnect(); if (!otv) ukaz('bazen', { fokus: false }); } }, { rootMargin: '200px' }).observe(plan);
}

/* ---- fotky na celú obrazovku ---- */
const fotka = (f) => /^(blob|data|https?):/.test(f) ? f : C + 'fotky/' + f + '.webp'; let galeria = null, zoz = [], fi = 0, dlg = null, popisy = JSON.parse($('#t-bloky')?.textContent || '{}').galeria?.popisy || {};
const nacitajGal = async () => galeria ||= (await (await fetch(C + 'data/obsah.json')).json()).galeria;
const krokF = (o) => { fi = (fi + o + zoz.length) % zoz.length; const im = $('img', dlg); im.src = fotka(zoz[fi]); dlg.classList.toggle('jedna', zoz.length < 2); const po = popisy[zoz[fi]] || ''; im.alt = po; $('output', dlg).textContent = [po, zoz.length > 1 ? (fi + 1) + ' / ' + zoz.length : ''].filter(Boolean).join(' · '); if (zoz.length > 1) for (const p of [1, -1]) new Image().src = fotka(zoz[(fi + p + zoz.length) % zoz.length]); };
function otvorF(z, n) {
  if (!dlg) { const X = JSON.parse($('#t-bloky')?.textContent || '{}').galeria || {}; dlg = D.createElement('dialog'); dlg.className = 'lb'; dlg.innerHTML = `<figure><img alt=""></figure><button type="button" class="kr p">${zn('vlavo')}</button><button type="button" class="kr d">${zn('vpravo')}</button><output></output><button type="button" class="kr x" autofocus>${zn('krizik')}</button>`; for (const [k, t] of [['p', X.predosla], ['d', X.dalsia], ['x', X.zavriet]]) $('.kr.' + k, dlg).setAttribute('aria-label', t || ''); D.body.append(dlg);
    dlg.addEventListener('close', () => nad.zavrete()); dlg.addEventListener('click', (e) => { if (e.target.closest('.p')) krokF(-1); else if (e.target.closest('.d')) krokF(1); else if (e.target.closest('.x') || e.target.tagName === 'FIGURE') dlg.close(); }); dlg.addEventListener('keydown', (e) => { const o = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (o) krokF(o); }); let sx = 0; dlg.addEventListener('touchstart', (e) => { sx = e.touches[0].clientX; }, { passive: true }); dlg.addEventListener('touchend', (e) => { const d = e.changedTouches[0].clientX - sx; if (Math.abs(d) > 46) krokF(d < 0 ? 1 : -1); }, { passive: true }); }
  zoz = z; fi = n; krokF(0); dlg.showModal(); nad.otvorene(() => dlg.close());
}
D.addEventListener('click', async (e) => { const a = e.target.closest('[data-galeria], [data-fotky]'); if (!a) return; e.preventDefault(); if (a.dataset.fotky) otvorF(JSON.parse(a.closest('[data-vsetky]').dataset.vsetky), +a.dataset.fotky); else otvorF(await nacitajGal(), +a.dataset.galeria); });

/* ---- zmeny zo správy webu (ukážka: len v tomto prehliadači) ---- */
/* vety v ubytovacom poriadku, ktoré opakujú hodiny z tabuľky: [časť, odsek] */
const PRAVIDLA = { noc: [0, 2], prichod: [1, 0], odchod: [1, 0], izby: [1, 1], recepcia: [1, 3], bazeny: [3, 1], ihriska: [3, 2] };
async function hodinyVPravidlach(H2) {
  const li = $$('.por ol > li'); if (!li.length) return; const Z = (await (await fetch(C + 'data/obsah.json')).json()).hodiny, casy = (q) => [...String(q?.h || '').matchAll(/(\d{1,2}):(\d\d)/g)].map((m) => [+m[1], m[2]]), M = new Map();
  for (const [id, [i, k]] of Object.entries(PRAVIDLA)) { const a = casy(Z.find((q) => q.id === id)), b = casy(H2.find((q) => q.id === id)), p = li[i] && $$('p', li[i])[k]; if (!p || a.length !== b.length) continue; const m = M.get(p) || new Map(); a.forEach((q, n) => m.set(q.join(':'), b[n])); M.set(p, m); }
  for (const [p, m] of M) { const w = D.createTreeWalker(p, NodeFilter.SHOW_TEXT); while (w.nextNode()) { const t = w.currentNode, n = t.data.replace(/\b(\d{1,2}):(\d\d)\b/g, (s, x, y) => { const c = m.get(+x + ':' + y); return c ? (x[0] === '0' ? String(c[0]).padStart(2, '0') : c[0]) + ':' + c[1] : s; }); if (n !== t.data) t.data = n; } }
}
if (!localStorage.getItem('pullmann-web-obsah')) naMiesto(); else Promise.all([import('./obsah.js'), import('./bloky.js')]).then(async ([o, b]) => {
  const J = H.lang, X = await o.nacitaj(C, { jazyk: J }), T = JSON.parse($('#t-bloky')?.textContent || '{}'), blok = (k, html) => $$(`[data-blok="${k}"]`).forEach((e) => { e.innerHTML = html(e); }), text = (q, s) => $$(q).forEach((e) => { e.textContent = s; });
  $$('[data-blok="oznam"]').forEach((e) => { e.hidden = !X.oznam.zobrazit; $('p span', e).textContent = X.oznam.text; }); blok('novinky', () => X.novinky.slice(0, 3).map((n, i) => b.novinka(n, { c: C, l: L, jazyk: J, prva: !i })).join('')); blok('novinky-vsetky', () => X.novinky.map((n) => b.novinkaCela(n, { c: C, jazyk: J, t: T.novinky || {} })).join(''));
  blok('hodiny', (e) => b.hodiny(e.closest('#kontakt') ? X.hodiny.filter((q) => !/^(prichod|odchod|izby)$/.test(q.id)) : X.hodiny)); const rec = X.hodiny.find((q) => q.id === 'recepcia'); if (rec) text('[data-hod="recepcia"]', rec.n + ', ' + rec.h);
  $$('[data-h]').forEach((e) => { const q = X.hodiny.find((r) => r.id === e.dataset.h); e.closest('[data-hv]').hidden = !q; if (q) e.textContent = q.h; }); text('[data-cenrok]', X.cennik.platny.slice(0, 4)); hodinyVPravidlach(X.hodiny).catch(() => {});   // tie isté hodiny a rok sú aj vo vetách na stránke
  blok('cennik', () => b.cennik(X.cennik, T.ceny || {}, J)); $$('[data-cena]').forEach((e) => { e.textContent = b.cenaZ(X.cennik, e.dataset.cena, J); }); if (T.ceny?.text) text('[data-platny]', T.ceny.text.replace('{d}', b.datum(X.cennik.platny, J)));
  blok('program', () => b.program(X.program)); text('[data-rok]', X.program.rok); text('[data-dalej]', X.program.dalej || ''); galeria = X.galeria; popisy = X.popisy; text('[data-pocet]', X.galeria.length);
  $$('.gal a').forEach((a, i) => { const f = X.galeria[i]; a.hidden = !f; if (f) { const im = $('img', a); im.src = b.foto(f, C, 1); im.alt = popisy[f] || T.galeria?.nazov || ''; } }); if (location.hash.length > 1) D.getElementById(decodeURIComponent(location.hash.slice(1)))?.scrollIntoView(); naMiesto();
});

/* ---- okolie ---- */
const ok = $('[data-okolie]');
/* slabý signál: keď sa mapa ani na štvrtý raz nenačíta, stránka to povie a dá sa to skúsiť znova */
function nahrajMapu(n = 0) {
  import('./okolie-mapa.js' + (n ? '?znova=' + n : '')).then((m) => m.zapni(ok, { c: C, l: L, jazyk: H.lang, vsetko: ok.dataset.okolie === 'cele', nad })).catch((e) => {
    console.warn('mapa okolia', e); const T = JSON.parse($('#t-bloky')?.textContent || '{}').okolie || {}, om = $('.om-o', ok); $$('.om-l, .om-t, .om-ch', om).forEach((q) => q.remove());
    om.insertAdjacentHTML('beforeend', '<div class="om-ch" role="alert"><p></p><button type="button" class="tl tl-p"></button></div>'); $('.om-ch p', om).textContent = T.chyba || ''; const b = $('.om-ch button', om); b.textContent = T.znova || ''; b.onclick = () => { $('.om-ch', om).remove(); nahrajMapu(n + 1); };
  });
}
if (ok) new IntersectionObserver((z, o) => { if (z.some((q) => q.isIntersecting)) { o.disconnect(); nahrajMapu(); } }, { rootMargin: '600px' }).observe(ok);
