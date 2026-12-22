// Správanie webu kempu: hlavička, prechádzka v úvode, mapa kempu s ikonami, prezeranie fotiek. Mapu okolia nahrá až keď sa k nej hosť blíži.
import { zn } from './bloky.js';
const D = document, H = D.documentElement, $ = (q, r = D) => r.querySelector(q), $$ = (q, r = D) => [...r.querySelectorAll(q)], C = H.dataset.c, L = H.dataset.l || './';
const TEL = matchMedia('(max-width: 899px)'), KLUD = matchMedia('(prefers-reduced-motion: reduce)');

/* ---- hlavička, menu, jazyk ---- */
const pos = () => H.classList.toggle('dole', scrollY > 40); addEventListener('scroll', pos, { passive: true }); pos();
const men = $('.men'); const otvor = (ano) => { H.classList.toggle('otv', ano); men?.setAttribute('aria-expanded', String(ano)); };
men?.addEventListener('click', () => otvor(!H.classList.contains('otv'))); $('#menu')?.addEventListener('click', (e) => { if (e.target.closest('a')) otvor(false); }); addEventListener('keydown', (e) => { if (e.key === 'Escape' && H.classList.contains('otv')) { otvor(false); men.focus(); } });
$('[data-jazyk]')?.addEventListener('change', (e) => { const j = e.target.value; try { localStorage.setItem('parcela-jazyk', j); } catch { /* bez úložiska */ } const zv = location.pathname.replace(/index\.html$/, ''), koren = new URL(C || './', location.href).pathname, zvysok = zv.slice(koren.length).replace(/^(cs|en|de|pl)\//, ''); location.href = koren + (j === 'sk' ? '' : j + '/') + zvysok + location.hash; });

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
  function umiestni(k, p) {
    if (TEL.matches) { k.style.left = k.style.top = ''; return; } const r = plan.getBoundingClientRect(), q = p.getBoundingClientRect(), o = planO.getBoundingClientRect(), x = q.left + q.width / 2 - r.left, y = q.top + q.height / 2 - r.top, w = k.offsetWidth, v = k.offsetHeight;
    const vpravo = x + 40 + w < r.width - 12; k.style.left = (r.left - o.left) + (vpravo ? x + 38 : Math.max(12, x - 38 - w)) + 'px'; k.style.top = (r.top - o.top) + Math.max(12, Math.min(r.height - v - 12, y - v * .42)) + 'px';
  }
  function ukaz(m, { fokus = true, posun } = {}) {
    otv = m; ik.forEach((b) => { const j = b.dataset.m === m; b.classList.toggle('je', j); b.setAttribute('aria-expanded', String(j)); }); let k = null;
    kar.forEach((q) => { q.hidden = q.dataset.m !== m; if (!q.hidden) { k = q; $$('img[data-src]', q).forEach((i) => { i.src = i.dataset.src; i.removeAttribute('data-src'); }); const f = $('.pc-f', q); if (f) f.scrollLeft = 0; } });
    if (!k) return; umiestni(k, ik.find((b) => b.dataset.m === m)); if (fokus) $('h3', k).focus({ preventScroll: true }); if (posun) plan.scrollIntoView({ block: 'center', behavior: KLUD.matches ? 'auto' : 'smooth' });
  }
  const zavri = () => { const b = ik.find((q) => q.dataset.m === otv); otv = null; ik.forEach((q) => { q.classList.remove('je'); q.setAttribute('aria-expanded', 'false'); }); kar.forEach((q) => { q.hidden = true; }); b?.focus({ preventScroll: true }); };
  planO.addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) { if (otv && !TEL.matches && !e.target.closest('.pc')) zavri(); return; } if (b.classList.contains('ik')) b.dataset.m === otv && !TEL.matches ? zavri() : ukaz(b.dataset.m); else if (b.dataset.krok) ukaz(poradie[(poradie.indexOf(otv) + +b.dataset.krok + poradie.length) % poradie.length], { fokus: false }); else if ('zavri' in b.dataset) zavri(); });
  planO.addEventListener('keydown', (e) => { if (e.key === 'Escape' && otv) zavri(); });
  $$('.pc-f', planO).forEach((f) => f.addEventListener('scroll', () => { const i = Math.round(f.scrollLeft / f.clientWidth); $$('.pc-b i', f).forEach((b, j) => b.classList.toggle('je', j === i)); }, { passive: true }));
  D.addEventListener('click', (e) => { const b = e.target.closest('[data-ukaz]'); if (b) ukaz(b.dataset.ukaz, { posun: true }); }); addEventListener('resize', () => { const k = kar.find((q) => !q.hidden); if (k) umiestni(k, ik.find((b) => b.dataset.m === otv)); });
  /* na telefóne je pod mapou vždy jedna karta, aby bolo jasné, čo ikony robia */
  new IntersectionObserver((z, o) => { if (z.some((q) => q.isIntersecting)) { o.disconnect(); if (!otv && TEL.matches) ukaz('bazen', { fokus: false }); } }, { rootMargin: '200px' }).observe(plan);
}

/* ---- fotky na celú obrazovku ---- */
const fotka = (f) => /^(blob|data|https?):/.test(f) ? f : C + 'fotky/' + f + '.webp'; let galeria = null, zoz = [], fi = 0, dlg = null, popisy = JSON.parse($('#t-bloky')?.textContent || '{}').galeria?.popisy || {};
const nacitajGal = async () => galeria ||= (await (await fetch(C + 'data/obsah.json')).json()).galeria;
const krokF = (o) => { fi = (fi + o + zoz.length) % zoz.length; const im = $('img', dlg); im.src = fotka(zoz[fi]); dlg.classList.toggle('jedna', zoz.length < 2); const po = popisy[zoz[fi]] || ''; im.alt = po; $('output', dlg).textContent = [po, zoz.length > 1 ? (fi + 1) + ' / ' + zoz.length : ''].filter(Boolean).join(' · '); if (zoz.length > 1) for (const p of [1, -1]) new Image().src = fotka(zoz[(fi + p + zoz.length) % zoz.length]); };
function otvorF(z, n) {
  if (!dlg) { const X = JSON.parse($('#t-bloky')?.textContent || '{}').galeria || {}; dlg = D.createElement('dialog'); dlg.className = 'lb'; dlg.innerHTML = `<figure><img alt=""></figure><button type="button" class="kr p">${zn('vlavo')}</button><button type="button" class="kr d">${zn('vpravo')}</button><output></output><button type="button" class="kr x" autofocus>${zn('krizik')}</button>`; for (const [k, t] of [['p', X.predosla], ['d', X.dalsia], ['x', X.zavriet]]) $('.kr.' + k, dlg).setAttribute('aria-label', t || ''); D.body.append(dlg);
    dlg.addEventListener('click', (e) => { if (e.target.closest('.p')) krokF(-1); else if (e.target.closest('.d')) krokF(1); else if (e.target.closest('.x') || e.target.tagName === 'FIGURE') dlg.close(); }); dlg.addEventListener('keydown', (e) => { const o = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (o) krokF(o); }); let sx = 0; dlg.addEventListener('touchstart', (e) => { sx = e.touches[0].clientX; }, { passive: true }); dlg.addEventListener('touchend', (e) => { const d = e.changedTouches[0].clientX - sx; if (Math.abs(d) > 46) krokF(d < 0 ? 1 : -1); }, { passive: true }); }
  zoz = z; fi = n; krokF(0); dlg.showModal();
}
D.addEventListener('click', async (e) => { const a = e.target.closest('[data-galeria], [data-fotky]'); if (!a) return; e.preventDefault(); if (a.dataset.fotky) otvorF(JSON.parse(a.closest('[data-vsetky]').dataset.vsetky), +a.dataset.fotky); else otvorF(await nacitajGal(), +a.dataset.galeria); });

/* ---- zmeny zo správy webu (ukážka: len v tomto prehliadači) ---- */
if (localStorage.getItem('pullmann-web-obsah')) Promise.all([import('./obsah.js'), import('./bloky.js')]).then(async ([o, b]) => {
  const J = H.lang, X = await o.nacitaj(C, { jazyk: J }), T = JSON.parse($('#t-bloky')?.textContent || '{}'), blok = (k, html) => $$(`[data-blok="${k}"]`).forEach((e) => { e.innerHTML = html(e); }), text = (q, s) => $$(q).forEach((e) => { e.textContent = s; });
  $$('[data-blok="oznam"]').forEach((e) => { e.hidden = !X.oznam.zobrazit; $('p span', e).textContent = X.oznam.text; }); blok('novinky', () => X.novinky.slice(0, 3).map((n, i) => b.novinka(n, { c: C, l: L, jazyk: J, prva: !i })).join('')); blok('novinky-vsetky', () => X.novinky.map((n) => b.novinkaCela(n, { c: C, jazyk: J, t: T.novinky || {} })).join(''));
  blok('hodiny', (e) => b.hodiny(e.closest('#kontakt') ? X.hodiny.filter((q) => !/^(prichod|odchod|izby)$/.test(q.id)) : X.hodiny)); const rec = X.hodiny.find((q) => q.id === 'recepcia'); if (rec) text('[data-hod="recepcia"]', rec.n + ', ' + rec.h);
  blok('cennik', () => b.cennik(X.cennik, T.ceny || {}, J)); $$('[data-cena]').forEach((e) => { e.textContent = b.cenaZ(X.cennik, e.dataset.cena, J); }); if (T.ceny?.text) text('[data-platny]', T.ceny.text.replace('{d}', b.datum(X.cennik.platny, J)));
  blok('program', () => b.program(X.program)); text('[data-rok]', X.program.rok); text('[data-dalej]', X.program.dalej || ''); galeria = X.galeria; popisy = X.popisy; text('[data-pocet]', X.galeria.length);
  $$('.gal a').forEach((a, i) => { const f = X.galeria[i]; a.hidden = !f; if (f) { const im = $('img', a); im.src = b.foto(f, C, 1); im.alt = popisy[f] || T.galeria?.nazov || ''; } }); if (location.hash.length > 1) D.getElementById(decodeURIComponent(location.hash.slice(1)))?.scrollIntoView();
});

/* ---- okolie ---- */
const ok = $('[data-okolie]'); if (ok) new IntersectionObserver((z, o) => { if (z.some((q) => q.isIntersecting)) { o.disconnect(); import('./okolie-mapa.js').then((m) => m.zapni(ok, { c: C, l: L, jazyk: H.lang, vsetko: ok.dataset.okolie === 'cele' })); } }, { rootMargin: '600px' }).observe(ok);
