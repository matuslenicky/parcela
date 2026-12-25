// Mapa okolia: obrázok reliéfu alebo mesta, ktorý sa dá posúvať a približovať, nad ním čiary trás a ikony. Vedľa karty výletov. Bez knižníc a bez WebGL.
import { h, zn, vylet, miesto, ZN_DRUH, udaj, navig, km, cas } from './bloky.js';
const TEL = matchMedia('(max-width: 899px)'), KLUD = matchMedia('(prefers-reduced-motion: reduce)'), medzi = (a, b, x) => Math.max(a, Math.min(b, x)), hladko = (t) => 1 - Math.pow(1 - t, 3);
async function json(u) { for (let i = 0; ; i++) { try { const r = await fetch(u); if (!r.ok) throw new Error(r.status); return await r.json(); } catch (e) { if (i > 2) throw e; await new Promise((q) => setTimeout(q, 400 * (i + 1))); } } }

export async function zapni(koren, { c, l, jazyk, vsetko, nad }) {
  const $ = (q) => koren.querySelector(q), okno = $('.om-o'), zoznam = $('.vy'), let_ = $('.om-let');
  const [O, X, M] = await Promise.all([json(c + 'data/okolie.json'), json(c + 'data/okolie-' + jazyk + '.json').catch(() => json(c + 'data/okolie-sk.json')), 'mesto' in koren.dataset ? Promise.all([json(c + 'mapa/mesto.json'), json(c + 'data/mesto.json')]).catch(() => null) : null]), T = X.t;
  const f5 = (v) => v.toFixed(5), KEMP = '48.57639,17.83500', google = (q, s) => `https://www.google.com/maps/dir/?api=1&origin=${KEMP}&destination=${f5(q.lat)},${f5(q.lon)}&travelmode=${s}`;
  const tipy = O.tipy.map((q) => ({ ...q, ...X.texty[q.id] })), mesto = M && M[1].miesta ? M[1].miesta.filter((q) => q.naMape !== false && q.overene).map((q) => ({ ...q, typ: 'mesto', n: q.nazov, p2: q.bod, pesokm: q.peso?.km, pesomin: q.peso?.min, auto: null, nav: { auto: q.auto && q.auto.km >= .8 ? google(q, 'driving') : null, bicykel: q.bicykel && q.bicykel.km >= .8 ? `https://mapy.com/fnc/v1/route?mapset=outdoor&start=17.83500,48.57639&end=${f5(q.lon)},${f5(q.lat)}&routeType=bike_road` : null, peso: google(q, 'walking') } })) : [], tip = new Map(tipy.map((q) => [q.id, q])),
    /* Kúpalisko Eva a Welialand sú medzi výletmi aj medzi miestami v meste: platí to, čo je práve v zozname */
    najdi = (id) => [...aktualne(), ...vMeste()].find((q) => q.id === id) || tip.get(id) || mesto.find((q) => q.id === id);
  /* ---- vrstvy: okolie (reliéf) a mesto ---- */
  const vrstvy = {}; let akt = 'okolie', W = 0, V = 0, vyber = null, filter = 'naj', bezi = 0;
  function vrstva(k, { w, h: vy, img, kemp, popisy, x0, y0 }) {
    const el = document.createElement('div'); el.className = 'om-l' + (k === akt ? ' je' : ''); el.innerHTML = `<div class="om-v" style="width:${w}px;height:${vy}px"><img ${k === akt ? 'fetchpriority="high" src' : 'data-src'}="${img}" width="${w}" height="${vy}" alt="" draggable="false" decoding="async"><svg width="${w}" height="${vy}" viewBox="0 0 ${w} ${vy}" fill="none" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"></svg></div><div class="om-b"></div>`;
    okno.insertBefore(el, let_); const o = { k, el, img: el.querySelector('img'), v: el.querySelector('.om-v'), svg: el.querySelector('svg'), b: el.querySelector('.om-b'), w, h: vy, kemp, x: x0, y: y0, s: 0, body: [] }; vrstvy[k] = o;
    for (const q of popisy) { const e = document.createElement('div'); e.className = 'nz nz-' + q.d; e.innerHTML = '<span>' + h(q.n) + '</span>'; o.b.append(e); o.body.push({ e, x: q.x, y: q.y, popis: q }); }
    const e = document.createElement('div'); e.className = 'bd bd-k'; e.innerHTML = `<i>${zn('stan')}</i><b>Camping Pullmann</b>`; o.b.append(e); o.body.push({ e, x: kemp[0], y: kemp[1], kemp: 1 }); return o;
  }
  const dolezite = ['Piešťany', 'Trenčín', 'Trnava', 'Hlohovec', 'Nové Mesto nad Váhom', 'Topoľčany', 'Vrbové'];
  vrstva('okolie', { w: O.w, h: O.h, img: c + 'mapa/okolie.webp', kemp: O.kemp, popisy: O.popisy.filter((q) => q.d === 'pohorie' || dolezite.includes(q.n)), x0: 960, y0: 704 });
  if (M) vrstva('mesto', { w: M[0].w, h: M[0].h, img: c + 'mapa/mesto.webp', kemp: M[0].kemp.stred, popisy: M[0].popisky.filter((q) => q.d !== 'ulica' && q.d !== 'cesta').map((q) => ({ n: q.n, d: q.d, x: q.bod[0], y: q.bod[1] })), x0: 1287, y0: 1380 });
  /* mapa mesta sa sťahuje, až keď je hotové okolie, alebo hneď, ako ju niekto otvorí: na pomalom pripojení by sa inak delili o linku */
  function obrazok(q) { const im = q?.img, u = im?.dataset.src; if (!u) return; delete im.dataset.src; im.src = u; }
  { const im = vrstvy.okolie.img, dalej = () => obrazok(vrstvy.mesto); if (im.complete) dalej(); else for (const u of ['load', 'error']) im.addEventListener(u, dalej, { once: true }); }
  /* výpadok signálu: sťahovanie sa čoraz redšie opakuje, inak by mapa ostala prázdna, kým hosť neobnoví stránku */
  for (const { img: im } of Object.values(vrstvy)) { const u = im.dataset.src || im.getAttribute('src'); let n = 0; im.addEventListener('error', () => { if (n < 8) setTimeout(() => { im.src = u; }, Math.min(30, 2 ** n++) * 1000); }); }
  okno.insertAdjacentHTML('beforeend', `<div class="om-t"><button type="button" data-z="1.5" aria-label="${h(T.priblizit)}">${zn('plus')}</button><button type="button" data-z=".667" aria-label="${h(T.oddialit)}">${zn('minus')}</button><button type="button" data-celok aria-label="${h(T.celok)}">${zn('celok')}</button></div>`);
  const o = () => vrstvy[akt], minS = (q) => Math.max(W / q.w, V / q.h), maxS = (q) => q.k === 'mesto' ? 1.1 : 2.4;
  /* ostré dlaždice reliéfu, keď je obrázok roztiahnutý; sťahujú sa len viditeľné */
  const DL = O.dlazdice, uz = new Set(); let cakaDl = 0;
  function dlazdice(q) {
    clearTimeout(cakaDl); if (q.k !== 'okolie' || !DL || q.k !== akt || q.s * Math.min(devicePixelRatio || 1, 2.5) < 1.3) return; cakaDl = setTimeout(() => {
      const chce = q.s * Math.min(devicePixelRatio || 1, 2.5), z = chce > 2.6 && DL[2] ? 2 : 1, n = DL[z].w / q.w, k = 512 / n, x0 = Math.max(0, Math.floor((q.x - W / 2 / q.s) / k)), x1 = Math.min(DL[z].nx - 1, Math.floor((q.x + W / 2 / q.s) / k)), y0 = Math.max(0, Math.floor((q.y - V / 2 / q.s) / k)), y1 = Math.min(DL[z].ny - 1, Math.floor((q.y + V / 2 / q.s) / k));
      for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const id = z + '/' + x + '-' + y; if (uz.has(id)) continue; uz.add(id); const im = new Image(); im.alt = ''; im.draggable = false; im.style.cssText = `left:${x * k}px;top:${y * k}px;z-index:${z};opacity:0;transition:opacity .25s`; im.onload = () => { im.style.width = im.naturalWidth / n + .4 + 'px'; im.style.height = im.naturalHeight / n + .4 + 'px'; im.style.opacity = 1; }; im.onerror = () => im.remove(); im.src = c + 'mapa/dlazdice/' + id + '.webp'; q.v.insertBefore(im, q.svg); }
    }, 160);
  }
  function drz(q) { q.s = medzi(minS(q), maxS(q), q.s || minS(q)); q.x = medzi(W / 2 / q.s, q.w - W / 2 / q.s, q.x); q.y = medzi(V / 2 / q.s, q.h - V / 2 / q.s, q.y); }
  function kresli(q = o()) {
    if (q.k === akt) obrazok(q); drz(q); const tx = W / 2 - q.x * q.s, ty = V / 2 - q.y * q.s; q.v.style.transform = `translate(${tx}px,${ty}px) scale(${q.s})`; q.svg.style.setProperty('--h', 1 / q.s); const box = [[W - 62, 0, W, 152]], na = (a, moj) => box.some((b) => b !== moj && a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1]);
    const zoz = [...q.body].sort((a, b) => vaha(b) - vaha(a)); for (const p of zoz) { p.X = p.x * q.s + tx; p.Y = p.y * q.s + ty; p.von = p.X < -30 || p.Y < -30 || p.X > W + 30 || p.Y > V + 30; p.e.style.transform = `translate(${p.X}px,${p.Y}px)`; if (p.popis || p.von) continue; const r = p.kemp ? 19 : 15; p.box = [p.X - r, p.Y - r, p.X + r, p.Y + r]; box.push(p.box); }      // najprv miesto pre všetky ikony, potom menovky
    for (const p of zoz) {
      const x = p.X, y = p.Y; if (p.popis) { const w = p.popis.n.length * 3.9 + 4, b = [x - w, y - 9, x + w, y + 9], ok = !p.von && !na(b); p.e.style.visibility = ok ? '' : 'hidden'; if (ok) box.push(b); continue; }
      p.e.style.visibility = p.von ? 'hidden' : ''; if (p.von) continue; const r = p.kemp ? 22 : 17, n = p.kemp ? 'Camping Pullmann' : p.q.k || p.q.n, w = n.length * 7.3 + 20, vp = [x + r, y - 13, x + r + w, y + 13], vl = [x - r - w, y - 13, x - r, y + 13], silny = p.kemp || p.q === vyber, dobre = (b) => b[0] > 0 && b[2] < W && !na(b, p.box), vlavo = !dobre(vp) && (dobre(vl) || vp[2] > W), b = vlavo ? vl : vp, ok = silny || dobre(b);
      p.e.classList.toggle('vl', vlavo); p.e.classList.toggle('bez', !ok); if (ok) box.push(b);
    }
    dlazdice(q);
  }
  const vaha = (p) => p.kemp ? 100 : p.popis ? (p.popis.d === 'mesto' ? 1 : 0) : p.q === vyber ? 90 : p.q.naj ? 30 - p.q.naj : 5;
  function let2(q, kam, ms = 700) { cancelAnimationFrame(bezi); const a = { x: q.x, y: q.y, s: q.s }, b = { ...q, ...kam }; drz(b); if (KLUD.matches || !ms) { Object.assign(q, { x: b.x, y: b.y, s: b.s }); return kresli(q); } const t0 = performance.now(), f = (t) => { const k = hladko(Math.min(1, (t - t0) / ms)); q.s = a.s * Math.pow(b.s / a.s, k); const m = Math.abs(b.s - a.s) < 1e-4 ? k : (1 / a.s - 1 / q.s) / (1 / a.s - 1 / b.s); q.x = a.x + (b.x - a.x) * m; q.y = a.y + (b.y - a.y) * m; kresli(q); if (k < 1) bezi = requestAnimationFrame(f); }; bezi = requestAnimationFrame(f); }
  function naBox(q, body, okraj = 46, max = 1.7) { const X = body.map((p) => p[0]), Y = body.map((p) => p[1]), a = Math.min(...X), b = Math.max(...X), d = Math.min(...Y), e = Math.max(...Y); return { x: (a + b) / 2, y: (d + e) / 2, s: Math.min(max, (W - 2 * okraj) / Math.max(1, b - a), (V - 2 * okraj) / Math.max(1, e - d)) }; }
  const FARBA = { bicykel: '#0d7f73', pesi: '#b4471f' }, bodQ = (q) => q.typ === 'mesto' ? q.p2 : q.b;
  function ciary(q) { const S = vrstvy.okolie.svg, T2 = filter === 'vsetko' ? [] : aktualne().filter((p) => p.d && p.d.length); S.innerHTML = [...T2.filter((p) => p !== q), ...(q?.d?.length ? [q] : [])].map((p) => p.d.map(([vid, d]) => { const j = p === q, o1 = vid ? 1 : .45; return `<path d="${d}" stroke="#fff" stroke-opacity="${j ? .95 : .7 * o1}" style="stroke-width:calc(var(--h)*${j ? 8 : 4.8}px)"/><path d="${d}" stroke="${FARBA[p.typ]}" stroke-opacity="${o1 * (q && !j ? .45 : 1)}" style="stroke-width:calc(var(--h)*${j ? 4.6 : 2.6}px)"/>`; }).join('')).join(''); }

  /* ---- filtre, zoznam, výber ---- */
  const SK = ['potraviny', 'lekaren', 'bankomat', 'pumpa', 'lekar', 'doprava', 'pozicovna', 'ine'];
  function aktualne() { if (filter === 'naj') return tipy.filter((q) => q.naj).sort((a, b) => a.naj - b.naj); if (filter === 'jedlo') return mesto.filter((q) => q.skupina === 'jedlo'); if (filter === 'sluzby') return mesto.filter((q) => SK.includes(q.skupina)); return tipy.filter((q) => q.filtre.includes(filter)).sort((a, b) => (a.naj || 99) - (b.naj || 99) || daleko(a) - daleko(b)); }
  const daleko = (q) => (q.auto ? q.auto[1] : 0) + (q.min ? q.min / 12 : 0);
  function body(q) { q.body.filter((p) => p.q).forEach((p) => p.e.remove()); q.body = q.body.filter((p) => !p.q); for (const t of [...aktualne(), ...vMeste()]) { const b = bodQ(t); if (!b || (t.typ === 'mesto') !== (q.k === 'mesto')) continue; const e = document.createElement('button'); e.type = 'button'; e.className = 'bd'; e.tabIndex = -1; e.dataset.bod = t.id; e.innerHTML = `<i>${zn(t.typ === 'mesto' ? ZN_DRUH[t.druh] || ZN_DRUH[t.skupina] || 'bod' : ZN_DRUH[t.druh] || 'bod')}</i><b>${h(t.k || t.n)}</b>`; e.setAttribute('aria-label', t.n); q.b.append(e); q.body.push({ e, q: t, x: b[0], y: b[1] }); } }
  /* kúpanie v meste, ktoré medzi výletmi nie je: riadky pod kartami skupiny Voda */
  const vMeste = () => filter === 'voda' ? mesto.filter((q) => q.skupina === 'kupanie' && !tipy.some((t) => t.n.toLowerCase().includes(q.n.toLowerCase().split(' ').pop()))) : [];
  let kolko = 6, podKarty = null;
  function karty() {
    const a = aktualne(), mesta = filter === 'jedlo' || filter === 'sluzby'; zoznam.classList.toggle('riadky', mesta); clearTimeout(cak); ticho = performance.now() + 600; zoznam.scrollLeft = 0; if (podKarty) podKarty.hidden = true;
    if (mesta) { const sk = filter === 'jedlo' ? ['jedlo'] : SK; zoznam.innerHTML = '<div class="ms">' + sk.map((s) => { const m = a.filter((q) => q.skupina === s); return m.length ? (sk.length > 1 ? `<h3 class="ms-h">${h(T.sk?.[s] || s)}</h3>${s === 'lekar' && T.tiesen ? `<p class="ms-t">${h(T.tiesen).replace(/\b(112|155)\b/g, '<a href="tel:$1">$1</a>')}</p>` : ''}` : '') + m.map((q) => miesto(q, T)).join('') : ''; }).join('') + '</div>'; return; }
    const n = vsetko ? a.length : TEL.matches ? kolko + 6 : kolko, vm = vMeste(), kup = vm.length ? `<div class="ms"><h3 class="ms-h">${h(T.vmeste)}</h3>${vm.map((q) => miesto(q, T)).join('')}</div>` : '', pod = kup && TEL.matches && !vsetko; zoznam.innerHTML = a.slice(0, n).map((q) => vylet(q, T, c)).join('') + (a.length > n ? `<div class="vy-k"><button type="button" class="tl" data-dalsie>${h(T.dalsie)} (${a.length - n})</button></div>` : '') + (pod ? '' : kup);
    /* na telefóne sú karty v rade do strany, zoznam kúpalísk preto patrí pod rad, nie na jeho koniec */
    if (pod) { podKarty ||= zoznam.insertAdjacentElement('afterend', document.createElement('div')); podKarty.innerHTML = kup; podKarty.hidden = false; }
  }
  function nastav(f, { stoj } = {}) {
    filter = f; vyber = null; kolko = 6; koren.querySelectorAll('.cip').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.f === f))); const nova = (f === 'jedlo' || f === 'sluzby') && vrstvy.mesto ? 'mesto' : 'okolie';
    akt = nova; for (const q of Object.values(vrstvy)) q.el.classList.toggle('je', q.k === akt); body(o()); ciary(null); karty(); const a = aktualne().map(bodQ).filter(Boolean); if (a.length) let2(o(), naBox(o(), [...a, o().kemp], TEL.matches ? 34 : 52, akt === 'mesto' ? .9 : 1.5), stoj ? 0 : 800); else kresli();
    if (!stoj && koren.querySelector('.ok2').getBoundingClientRect().top < 0) { const c1 = koren.querySelector('.cipy'), r = koren.getBoundingClientRect().top + scrollY; scrollTo({ top: r - (TEL.matches ? 58 : 64), behavior: KLUD.matches ? 'auto' : 'smooth' }); c1.scrollLeft = c1.scrollLeft; }
  }
  function vyberQ(id, { posun = true, zoZoznamu } = {}) {
    const q = najdi(id); if (!q) return; vyber = q;
    /* ikona v mape, ktorej karta ešte nie je v zozname: zoznam sa rozšíri, inak by klik nič neukázal */
    if (posun && !koren.querySelector(`.vk[data-id="${CSS.escape(id)}"], .mr[data-id="${CSS.escape(id)}"]`)) { const i = aktualne().indexOf(q); if (i >= 0) { kolko = Math.max(kolko, 6 * Math.ceil((i + 1) / 6)); karty(); } }
    const kde = q.typ === 'mesto' && vrstvy.mesto ? 'mesto' : 'okolie'; if (kde !== akt) { akt = kde; for (const v of Object.values(vrstvy)) v.el.classList.toggle('je', v.k === akt); body(o()); } koren.querySelectorAll('.vk, .mr').forEach((e) => e.classList.toggle('je', e.dataset.id === id)); o().body.forEach((p) => p.e.classList.toggle('je', p.q === q)); if (akt === 'okolie') ciary(q);
    const b = q.d?.length ? q.d.flatMap(([, d]) => (d.match(/-?[\d.]+ -?[\d.]+/g) || []).map((s) => s.split(' ').map(Number))) : [bodQ(q)]; let2(o(), naBox(o(), [...b, ...(q.auto && q.auto[0] > 30 && !q.d ? [] : [o().kemp])], TEL.matches ? 40 : 70, akt === 'mesto' ? .95 : 1.9));
    if (posun) { const e = koren.querySelector(`.vk[data-id="${CSS.escape(id)}"], .mr[data-id="${CSS.escape(id)}"]`); if (!e) return; const behavior = KLUD.matches ? 'auto' : 'smooth', dolava = !!(getComputedStyle(zoznam).overflowX === 'auto' && e.classList.contains('vk')), om = okno.closest('.om'), st = getComputedStyle(om), drzi = st.position === 'sticky';
      if (dolava) zoznam.scrollTo({ left: e.offsetLeft - zoznam.offsetLeft - 16, behavior }); else if (!TEL.matches) e.scrollIntoView({ block: 'nearest', behavior });
      else if (zoZoznamu) { if (!drzi) scrollTo({ top: okno.getBoundingClientRect().top + scrollY - 70, behavior }); }   // ťuknutie na názov v zozname: treba vidieť mapu
      else { const vedla = om.getBoundingClientRect().right <= zoznam.getBoundingClientRect().left + 1; scrollTo({ top: e.getBoundingClientRect().top + scrollY - (drzi ? parseFloat(st.top) + (vedla ? 0 : om.offsetHeight) : 58) - 12, behavior }); }   // ťuknutie na ikonu: karta sa ukáže hneď pod mapou
    }
  }
  koren.addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; const d = b.dataset; if (d.f) { zrusLet(); nastav(d.f); } else if (d.bod) { zrusLet(); vyberQ(d.bod, { zoZoznamu: !!b.closest('.mr') }); } else if (d.viac) detail(tip.get(d.viac)); else if (d.z) { zrusLet(); const q = o(); let2(q, { s: q.s * +d.z }, 260); } else if ('celok' in d) { zrusLet(); let2(o(), { x: o().w / 2, y: o().h / 2, s: minS(o()) }, 500); } else if ('dalsie' in d) { const x = zoznam.scrollLeft, uz2 = zoznam.querySelectorAll('.vk').length; kolko += 6; karty(); zoznam.scrollLeft = x; zoznam.querySelectorAll('.vk h3 button')[uz2]?.focus({ preventScroll: true }); } });
  koren.addEventListener('mouseover', (e) => { const k = e.target.closest('.vk, .mr'); if (!k || TEL.matches) return; o().body.forEach((p) => p.e.classList.toggle('je', p.q && (p.q.id === k.dataset.id || p.q === vyber))); });
  /* na telefóne mapa sleduje kartu, ktorá je práve v strede */
  let cak = 0, ticho = 0; zoznam.addEventListener('scroll', () => { if (!TEL.matches || zoznam.classList.contains('riadky') || performance.now() < ticho) return;   // nová skupina vráti rad na začiatok sama, to nie je výber hosťa
    clearTimeout(cak); cak = setTimeout(() => { const z = zoznam.getBoundingClientRect(), k = [...zoznam.querySelectorAll('.vk')].sort((a, b) => Math.abs(a.getBoundingClientRect().left - z.left - 16) - Math.abs(b.getBoundingClientRect().left - z.left - 16))[0]; if (k && k.dataset.id !== vyber?.id) vyberQ(k.dataset.id, { posun: false }); }, 140); }, { passive: true });

  /* ---- posun a priblíženie ---- */
  const prsty = new Map(); let tah = null; okno.addEventListener('pointerdown', (e) => { if (e.target.closest('.om-t')) { if (!prsty.size) tah = null; return; } prsty.set(e.pointerId, [e.clientX, e.clientY]); tah = { x: e.clientX, y: e.clientY, hyb: false }; cancelAnimationFrame(bezi); });
  addEventListener('pointermove', (e) => { if (!prsty.has(e.pointerId)) return; const pred = [...prsty.values()].map((p) => [...p]); prsty.set(e.pointerId, [e.clientX, e.clientY]); const po = [...prsty.values()], q = o(); if (!tah.hyb && po.length < 2 && Math.hypot(e.clientX - tah.x, e.clientY - tah.y) < 6) return; if (!tah.hyb) { tah.hyb = true; okno.classList.add('tah'); zrusLet(); }
    if (po.length > 1) { const r = okno.getBoundingClientRect(), d = (a) => Math.hypot(a[0][0] - a[1][0], a[0][1] - a[1][1]), m = (a) => [(a[0][0] + a[1][0]) / 2 - r.left - W / 2, (a[0][1] + a[1][1]) / 2 - r.top - V / 2], a = m(pred), b = m(po), s = medzi(minS(q), maxS(q), q.s * d(po) / Math.max(1, d(pred))); q.x += a[0] / q.s - b[0] / s; q.y += a[1] / q.s - b[1] / s; q.s = s; } else { q.x -= (po[0][0] - pred[0][0]) / q.s; q.y -= (po[0][1] - pred[0][1]) / q.s; } kresli(q); });
  const pusti = (e) => { if (prsty.delete(e.pointerId) && !prsty.size) okno.classList.remove('tah'); }; addEventListener('pointerup', pusti); addEventListener('pointercancel', pusti); okno.addEventListener('click', (e) => { if (tah?.hyb && e.detail) { e.stopPropagation(); e.preventDefault(); } }, true); okno.addEventListener('touchmove', (e) => { if (e.touches.length > 1) e.preventDefault(); }, { passive: false });
  okno.addEventListener('wheel', (e) => { if (!e.ctrlKey && !e.metaKey) return; e.preventDefault(); const q = o(), r = okno.getBoundingClientRect(), mx = e.clientX - r.left - W / 2, my = e.clientY - r.top - V / 2, s = medzi(minS(q), maxS(q), q.s * Math.exp(-e.deltaY * .01)); q.x += mx / q.s - mx / s; q.y += my / q.s - my / s; q.s = s; kresli(q); }, { passive: false });

  /* ---- detail výletu ---- */
  let dlg = null; function detail(q) {
    if (!q) return; vyberQ(q.id, { posun: false }); if (!dlg) { dlg = document.createElement('dialog'); dlg.className = 'dt'; document.body.append(dlg); dlg.addEventListener('close', () => nad?.zavrete()); dlg.addEventListener('click', (e) => { if (e.target === dlg || e.target.closest('[data-zavri]')) dlg.close(); }); }
    const f = []; if (q.typ !== 'miesto') f.push(km(q.km, T) + (q.tvar === 'tam' ? ', ' + T.tamspat : ''), cas(q.min, T), '↑\u{a0}' + q.hore + '\u{a0}m'); else if (udaj(q, T)) f.push(udaj(q, T)); if (q.c) f.push(q.c);
    dlg.innerHTML = `<div class="dt-in"><button type="button" class="kr dt-x" data-zavri aria-label="${h(T.zavriet || 'Zavrieť')}">${zn('krizik')}</button>${q.foto ? `<img src="${c}obr/tip/${h(q.foto)}.webp" alt="${h(q.a || '')}" width="900" height="600">` : ''}<div class="dt-t"><h2 tabindex="-1">${h(q.n)}</h2><p class="vk-m">${f.map(h).join(' · ')}</p><p>${h(q.p)}</p>${navig(q, T)}${(q.u || []).length ? `<ul>${q.u.map((u) => `<li>${h(u)}</li>`).join('')}</ul>` : ''}${q.i ? `<p>${h(q.i)}</p>` : ''}${q.web ? `<p><a class="sip" href="${h(q.web)}" target="_blank" rel="noopener">${h(T.web || 'Web')}${zn('web')}</a></p>` : ''}${q.foto && q.autor ? `<p class="dt-a">Foto: <a href="${h(q.autor[2])}" target="_blank" rel="noopener">${h(q.autor[0])}</a>, <a href="${h(q.autor[3])}" target="_blank" rel="license noopener">${h(q.autor[1])}</a></p>` : ''}</div></div>`; const a = document.activeElement; if (a?.closest('[aria-hidden="true"]')) a.closest('.vk')?.querySelector('h3 button')?.focus({ preventScroll: true });   // fotka je pre čítačku skrytá: po zavretí sa fokus vráti na názov
    dlg.showModal(); nad?.otvorene(() => dlg.close()); dlg.querySelector('h2').focus({ preventScroll: true });
  }

  /* ---- prvý pohľad: let zo Slovenska ku kempu, potom okolie ---- */
  let let3 = false; function zrusLet() { if (let3) return; let3 = true; let_.classList.add('prec'); setTimeout(() => let_.remove(), 500); }
  const rozmer = () => { const r = okno.getBoundingClientRect(); if (!r.width) return; W = r.width; V = r.height; Object.values(vrstvy).forEach((q) => kresli(q)); }; new ResizeObserver(rozmer).observe(okno); rozmer(); if (vrstvy.mesto) { vrstvy.mesto.s = .4; } nastav('naj', { stoj: true });
  const video = () => { if (let3) return; const v = document.createElement('video'); v.muted = true; v.playsInline = true; v.poster = c + 'mapa/slovensko-tel.webp'; v.src = c + 'mapa/let-tel.mp4'; v.style.cssText = 'position:absolute;inset:0'; let_.append(v); v.addEventListener('ended', () => setTimeout(zrusLet, 350)); v.addEventListener('error', zrusLet); v.play().catch(zrusLet); setTimeout(zrusLet, 9000); };
  if (KLUD.matches || navigator.connection?.saveData || vsetko) { const im = vrstvy.okolie.el.querySelector('img'); Promise.race([im.decode().catch(() => {}), new Promise((r) => setTimeout(r, 5000))]).then(zrusLet); } else new IntersectionObserver((z, i) => { if (z.some((q) => q.isIntersecting)) { i.disconnect(); video(); } }, { threshold: .55 }).observe(okno);
  return { nastav, vyber: vyberQ, stav: () => ({ akt, filter, vyber: vyber?.id, W, V, s: o().s }) };
}
