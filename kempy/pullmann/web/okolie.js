// Okolie kempu na mape: vyrenderovaný reliéf, trasy položené na terén, atrakcie, zoznam a detail. Všetko sa dá prejsť aj klávesnicou cez zoznam.
import { vytvorMapu } from './mapa/projekcia.js';
import { nacitajObraz, vytvorRelief } from './relief.js';
import { nacitaj } from './nacitaj.js';
import { znak } from './znaky.js';

const KLUD = matchMedia('(prefers-reduced-motion: reduce)'), BIKE = '#7a28cf', NB = '\xa0';
const ZN = { cervena: '#d1332c', modra: '#1f63b5', zelena: '#23873a', zlta: '#f2b705' };
export const FILTRE = ['vsetko', 'bicykel', 'pesi', 'deti', 'dazd', 'voda', 'hrady'];
const h = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const medzi = (a, b, x) => Math.max(a, Math.min(b, x)), hladko = (t) => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;

function rozbal(s) { const o = []; let i = 0, a = 0, b = 0; const n = () => { let v = 0, p = 0, c; do { c = s.charCodeAt(i++) - 63; v |= (c & 31) << p; p += 5; } while (c >= 32); return v & 1 ? ~(v >> 1) : v >> 1; }; while (i < s.length) { a += n(); b += n(); o.push([b / 1e5, a / 1e5]); } return o; }
async function mriezka(url, w, h) { const im = await createImageBitmap(await nacitaj(url, 'blob', { priority: 'low' }), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(im, 0, 0); const d = x.getImageData(0, 0, w, h).data, o = new Uint8Array(w * h); for (let i = 0; i < o.length; i++) o[i] = d[i * 4]; return o; }

/** plynulý prelet: oddiali sa, presunie a priblíži (van Wijk, Nuij 2003); a, b = {x, y, s}, sir = šírka plátna */
function prelet(a, b, sir) {
  const r = 1.3, u = sir / a.s, v = sir / b.s, dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy);
  if (d < .5) { const S = Math.log(v / u) / r; return { S: Math.abs(S), f: (t) => ({ x: a.x + dx * t, y: a.y + dy * t, s: sir / (u * Math.exp(r * t * S)) }) }; }
  const q = r * r * r * r * d * d, A = (v * v - u * u + q) / (2 * u * r * r * d), B = (v * v - u * u - q) / (2 * v * r * r * d), m = Math.log(Math.sqrt(A * A + 1) - A), n = Math.log(Math.sqrt(B * B + 1) - B), S = (n - m) / r, c = Math.cosh(m), k = Math.sinh(m);
  return { S, f: (t) => { const s = r * t * S + m, p = u / (r * r * d) * (c * Math.tanh(s) - k); return { x: a.x + p * dx, y: a.y + p * dy, s: sir / (u * c / Math.cosh(s)) }; } };
}

/** koren = prvok .okolie; t = prekladač, cesta = predpona adries, naRezervaciu(odkaz) doplní adresu rezervácie, adresa(id) zapíše výber do adresy */
export async function otvorOkolie(koren, { t, jazyk, cesta = '', stala = false, naRezervaciu, adresa }) {
  const $ = (q) => koren.querySelector(q), mapaEl = $('.ok-mapa'), pr = $('.ok-relief'), pc = $('.ok-ciary'), vrstva = $('.ok-body'), panel = $('.ok-panel'), list = $('.ok-list'), obsah = $('.ok-obsah');
  const t0 = performance.now(), json = (u) => nacitaj(cesta + u), obraz = nacitajObraz(cesta + 'mapa/okolie.webp'), hotove = json('mapa/premietnute.json').catch(() => null), [udaje, data, nazvy, texty, cesty] = await Promise.all([json('mapa/projekcia.json'), json('data/tipy.json'), json('data/nazvy.json'), json('txt/vylety-' + jazyk + '.json'), json('data/cesty.json')]);
  const O = udaje.okolie, V = O.vysky, P = O.P, Z0 = 160, KB = { x: udaje.kemp.okolie[0], y: udaje.kemp.okolie[1] }, vyskyS = mriezka(cesta + 'mapa/' + V.subor, V.w, V.h);
  const urovne = Object.entries(udaje.dlazdice?.urovne || {}).map(([z, u]) => ({ n: u.w / O.w, url: (x, y) => cesta + 'mapa/' + udaje.dlazdice.adresa.replace('{z}', z).replace('{x}', x).replace('{y}', y) }));
  const farba = (q) => q.typ === 'bicykel' ? BIKE : ZN[q.farba] || '#17694a';

  /* ---- údaje ---- */
  const T = data.tipy.map((q) => { const s = texty.vylety[q.id]; return { ...q, nazov: s.n, skratka: s.k || s.n, preco: s.p, pozor: s.u || [], inak: s.i, startMeno: s.s, alt: s.a || '', preKoho: s.w, pobytText: s.c, sezona: s.o, zastavky: s.z || [], trasa: q.typ !== 'miesto' }; }), podla = new Map(T.map((q) => [q.id, q]));
  /* ---- stav ---- */
  let W = 0, H = 0, D = 1, v = { x: 960, y: 700, s: 1 }, nak = [0, 0], cielNak = [0, 0], cestou = null, filter = 'vsetko', vyber = null, program = null, nad = null, nadKto = null, kresba = 1, animK = null, kresbaA = 1, animA = null, krokVyberu = 0, setrv = null, bezec = null, nasadene = false, zije = false, viditelna = true, plna = stala, zmena = true, chod = null;
  const prsty = new Map(), jeTel = () => matchMedia('(max-width: 899px)').matches, minS = () => plna ? Math.max(W / O.w, H / O.h) : W / O.w, maxS = urovne.length ? 4.2 : 2.6;
  const ciel = () => vyber || nad, tipVidno = (q) => program ? program.tipy.includes(q) : filter === 'vsetko' ? !!q.naj : q.filtre.includes(filter);
  /** časť mapy, ktorú neprekrýva zoznam ani okraj okna: [vľavo, hore, vpravo, dole] */
  function volne() {
    const r = mapaEl.getBoundingClientRect(); let b = Math.max(0, (plna ? 60 : 76) - r.top), c = W, d = Math.min(H, innerHeight - r.top);
    const f = koren.querySelector('.ok-filtre').getBoundingClientRect(); if (f.top > r.top - 40 || plna) b = Math.max(b, f.bottom - r.top + 6);                  // prepínače ležia cez mapu
    if (!jeTel()) c = Math.min(W, panel.getBoundingClientRect().left - r.left); else if (plna) d = Math.max(b + 140, list.getBoundingClientRect().top - r.top);
    if (!jeTel()) d = Math.min(d, H - 84);                          // dole sú tlačidlá a zdroj mapy
    if (d - b < 220) { b = 0; d = H; } return [0, b, c, d];
  }
  /** zvislý pás mapy, ktorý hosť naozaj vidí: okno prehliadača, na telefóne bez zoznamu; len preň sa sťahujú ostré dlaždice */
  function pas() { const r = mapaEl.getBoundingClientRect(), d = plna && jeTel() ? list.getBoundingClientRect().top : innerHeight; return [medzi(0, H, -r.top - 60), medzi(H * .3, H, d - r.top + 60)]; }
  function drz(q) {                                               // pohľad nesmie ukázať koniec obrazu
    const s = medzi(minS(), maxS, q.s), x = W / 2 / s, y = H / 2 / s, dole = plna && jeTel() ? (H - volne()[3]) / s : 0, m = (a, b, z) => a > b ? (a + b) / 2 : medzi(a, b, z);
    return { s, x: m(x, O.w - x, q.x), y: m(y, O.h - y + dole, q.y) };
  }
  function rozmer() { const r = mapaEl.getBoundingClientRect(); if (!r.width) return; W = Math.round(r.width); H = Math.round(r.height); D = Math.min(devicePixelRatio || 1, 2.5); for (const c of [pr, pc]) { c.width = Math.round(W * D); c.height = Math.round(H * D); } v = drz(v); zmena = true; prekresli(); }
  function naBod(p) {                                             // bod v teréne → bod na obrazovke, aj s náklonom
    if (!nak[0] && !nak[1]) return [(p.x - v.x) * v.s + W / 2, (p.y - v.y) * v.s + H / 2];
    const X = p.X + (p.Z - Z0) * nak[0], Y = p.Y + (p.Z - Z0) * nak[1], w = P[8] * X + P[9] * Y + P[10] * p.Z + P[11];
    return [((P[0] * X + P[1] * Y + P[2] * p.Z + P[3]) / w - v.x) * v.s + W / 2, ((P[4] * X + P[5] * Y + P[6] * p.Z + P[7]) / w - v.y) * v.s + H / 2];
  }
  function chodNa(kam, { cas, hned } = {}) {
    const b = drz(kam); setrv = null; if (KLUD.matches || hned) { cestou = null; v = b; zmena = true; return prekresli(); }
    const p = prelet(v, b, W), dx = b.x - v.x, dy = b.y - v.y, d = Math.hypot(dx, dy) || 1; cestou = { p, b, od: performance.now(), ms: cas || medzi(520, 2100, p.S * 640), smer: [dx / d, dy / d], sila: Math.min(.7, d / 420) }; prekresli();
  }
  function ukaz(box, { sKempom = false, max = urovne.length ? 3 : 2.3, hned } = {}) {  // priblíži na obdĺžnik do voľnej časti mapy
    const [fa, fb, fc, fd] = volne(), okx = jeTel() ? 40 : 90, oky = jeTel() ? 34 : 70; let [a, b, c, d] = box; if (sKempom) { a = Math.min(a, kemp.x); b = Math.min(b, kemp.y); c = Math.max(c, kemp.x); d = Math.max(d, kemp.y); }
    const s = medzi(minS(), maxS, Math.min((fc - fa - 2 * okx) / Math.max(c - a, 1), (fd - fb - 2 * oky) / Math.max(d - b, 1), max)); chodNa({ s, x: (a + c) / 2 - ((fa + fc) / 2 - W / 2) / s, y: (b + d) / 2 - ((fb + fd) / 2 - H / 2) / s }, { hned });
  }
  function celok(moz) { if (!jeTel()) return chodNa({ s: minS(), x: O.w / 2, y: 0 }, moz); const [, b, , d] = volne(), s = Math.max(minS(), W / 1120); chodNa({ s, x: KB.x, y: KB.y - 40 - ((b + d) / 2 - H / 2) / s }, moz); }

  /* ---- zoznam a detail ---- */
  const cislo = (n, d = 0) => new Intl.NumberFormat(jazyk, { maximumFractionDigits: d }).format(n), km = (n) => cislo(n, n < 20 ? 1 : 0) + NB + 'km';
  const cas = (m) => { const a = Math.floor(m / 60), b = Math.round(m % 60); return [a && a + NB + 'h', b && b + NB + 'min'].filter(Boolean).join(NB); };
  const spolu = (q) => (q.trasa ? q.min : q.pobyt) + (q.auto ? q.auto[1] * 2 : 0), skupina = (q) => spolu(q) <= 180 ? 'hodiny' : spolu(q) <= 330 ? 'poldna' : 'den';
  const znacka = (q) => q.typ === 'bicykel' ? '<i class="zn zn-b"></i>' : `<i class="zn zn-p" style="--z:${farba(q)}"></i>`;
  const kamAutom = (q) => t('ok.autom', { km: km(q.auto[0]) }), blizko = (q) => q.auto[0] < .5 ? t('ok.prikempe') : t('ok.zkempu', { km: km(q.auto[0]) }), meta = (q) => q.trasa ? `${znacka(q)}${km(q.km)} · ${cas(q.min)}${q.auto ? ' · ' + kamAutom(q) : ''}` : q.auto[0] < 3 ? blizko(q) : kamAutom(q) + ' · ' + cas(q.auto[1]);
  const riadok = (q, vPrograme) => `<li><button type="button" class="tip" data-id="${q.id}">${q.trasa ? '<canvas class="tip-o" width="136" height="136"></canvas>' : q.foto ? `<img class="tip-o" src="${cesta}obr/tip/${q.foto}-s.webp" width="68" height="68" alt="" loading="lazy" decoding="async">` : `<i class="tip-o tip-z">${znak(q.druh)}</i>`}<span class="tip-n">${h(q.nazov)}</span><span class="tip-u">${vPrograme && !q.trasa ? h(t('ok.namieste', { cas: q.pobytText })) : meta(q)}</span></button></li>`;
  function zoznam() {
    const L = T.filter(tipVidno), sk = ['hodiny', 'poldna', 'den'].map((k) => [k, L.filter((q) => skupina(q) === k).sort((a, b) => spolu(a) - spolu(b))]).filter(([, l]) => l.length);
    const veta = t('ok.veta.' + filter, { n: T.length }), prva = obsah.firstElementChild, zvysok = `<div class="ok-cas"><h3 id="ok-cas-h">${h(t('ok.kolko'))}</h3><div class="segment" role="group" aria-labelledby="ok-cas-h">${['hodiny', 'den', 'vikend'].map((c) => `<button type="button" data-cas="${c}">${h(t('ok.c.' + c))}</button>`).join('')}</div></div>` + sk.map(([k, l]) => `<h3 class="ok-sk">${h(t('ok.sk.' + k))}</h3><ul class="tipy">${l.map((q) => riadok(q)).join('')}</ul>`).join('') + `<p class="ok-zdroj-l">${t('ok.zdroj')}</p>`;
    if (obsah.children.length === 1 && prva.className === 'ok-veta' && prva.textContent === veta) prva.insertAdjacentHTML('afterend', zvysok); else obsah.innerHTML = `<p class="ok-veta">${h(veta)}</p>` + zvysok; minimapy();      // prvá veta je už v stránke, aby sa zobrazila hneď
  }
  /* ---- program podľa času: hlavný výlet, zastávka na ňom alebo neďaleko a na záver niečo pri kempe ---- */
  const VOLNO = { hodiny: 210, den: 510 }, daleko = (a, b) => Math.hypot(a.ciel.X - b.ciel.X, a.ciel.Y - b.ciel.Y) / 1000, sedi = (q) => filter === 'vsetko' || q.filtre.includes(filter), body2 = (q) => (q.naj ? 8 - q.naj * .3 : q.top ? 4 : 1.5) + (q.trasa ? .4 : 0);
  function denny(volno, bez, poradie) {                           // jeden deň: [[kedy, výlet], …]
    const kratko = volno < 300, hl = T.filter((q) => sedi(q) && !bez.has(q.id) && spolu(q) <= (kratko ? 185 : 350) && spolu(q) >= (kratko ? 45 : 110)).sort((a, b) => body2(b) - body2(a)); if (!hl.length) return []; const m = hl[poradie % hl.length], von = [[kratko ? 'hlavne' : 'rano', m]]; let cas = spolu(m) + (kratko ? 0 : 60); const vzaty = new Set([...bez, m.id]);
    const daj = (kedy, l) => { const q = l.filter((q) => !vzaty.has(q.id) && !q.trasa && !(m.foto && q.foto === m.foto && !m.trasa) && (filter !== 'dazd' || q.filtre.includes('dazd')) && cas + q.pobyt <= volno).sort((a, b) => (sedi(b) - sedi(a)) * 3 + body2(b) - body2(a))[0]; if (q) { von.push([kedy, q]); vzaty.add(q.id); cas += q.pobyt; } };
    daj('cestou', T.filter((q) => m.trasa ? q.trasy?.includes(m.id) : daleko(q, m) < 9 && m.auto[0] > 4)); if (!kratko || von.length < 2) daj(kratko ? 'potom' : 'podvecer', T.filter((q) => q.auto && q.auto[0] <= 3.2)); return von;
  }
  function zostav(cas, seria) { T.forEach(zaloz); const a = denny(VOLNO[cas] || VOLNO.den, new Set(), seria), b = cas === 'vikend' ? denny(VOLNO.den, new Set(a.map(([, q]) => q.id)), seria + 2) : null; nastavProgram(cas, b ? [a, b] : [a], seria); }
  function nastavProgram(cas, dni, seria = 0) { program = { cas, dni, seria, tipy: dni.flat().map(([, q]) => q) }; program.tipy.forEach(zaloz); vyber = nad = null; koren.classList.remove('ma-vyber'); koren.classList.add('ma-program'); ukazProgram(); }
  function ukazProgram() {
    const { cas, dni, tipy } = program, min = dni.map((d) => d.reduce((s, [, q]) => s + (q.trasa ? q.min : q.pobyt), 0) + Math.max(0, ...d.map(([, q]) => q.auto && q.auto[0] > 3 ? q.auto[1] * 2 : 0))); let n = 0;
    obsah.innerHTML = `<div class="prog"><button type="button" class="det-spat"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M12.5 4 6.5 10l6 6"/></svg>${h(t('ok.spat'))}</button><h3 tabindex="-1">${h(t('ok.p.' + cas))}</h3>${dni.map((d, i) => `${dni.length > 1 ? `<h4>${h(t('ok.d' + (i + 1)))}</h4>` : ''}<ol class="tipy prog-l">${d.map(([k, q]) => `<li data-n="${++n}"><small>${h(t('ok.k.' + k))}</small>${riadok(q, true).replace(/^<li>|<\/li>$/g, '')}</li>`).join('')}</ol><p class="prog-s">${h(t('ok.spolu', { cas: cas_(min[i]) }))}</p>`).join('')}<div class="det-tl"><a class="tl tl-plne" data-rez href="#">${h(t('ok.rezervovat'))}</a><button type="button" class="tl" data-iny>${h(t('ok.iny'))}</button><button type="button" class="tl" data-poslat>${h(t('ok.poslatp'))}</button></div></div>`;
    naRezervaciu?.(obsah.querySelector('[data-rez]')); minimapy(); obsah.scrollTop = 0; for (const z of znacky) if (z.druh === 'tip') z.el.firstElementChild.dataset.n = tipy.indexOf(z.tip) + 1 || ''; kresba = 1; animK = null; zmena = true;
    ukaz(tipy.reduce((a, q) => [Math.min(a[0], q.box[0]), Math.min(a[1], q.box[1]), Math.max(a[2], q.box[2]), Math.max(a[3], q.box[3])], [1e9, 1e9, -1e9, -1e9]), { sKempom: true, max: 2 }); adresa?.(zapisProgram()); prekresli();
  }
  const cas_ = (m) => cas(Math.round(m / 10) * 10), zapisProgram = () => `program.${program.cas}.${program.dni.map((d) => d.map(([k, q]) => k + ':' + q.id).join('+')).join('~')}`;
  function citajProgram(s) { const m = /^program\.(hodiny|den|vikend)\.(.+)$/.exec(s); if (!m) return false; const dni = m[2].split('~').map((d) => d.split('+').map((x) => x.split(':')).filter(([k, id]) => podla.has(id) && /^(hlavne|rano|cestou|potom|podvecer)$/.test(k)).map(([k, id]) => [k, podla.get(id)])).filter((d) => d.length); if (!dni.length) return false; nastavProgram(m[1], dni); return true; }
  function zrusProgram() { if (!program) return; program = null; koren.classList.remove('ma-program'); for (const z of znacky) if (z.druh === 'tip') z.el.firstElementChild.dataset.n = ''; }
  const pixely = (q, hot) => { const id = q.id.replace(/^\w+-/, ''); return hot.trasy[q.typ === 'pesi' ? id + '-pesi' : id] || hot.trasy[id] || []; };      // [vidno, x, y, x, y, …] pre každý úsek
  const kresliPixely = (x, u, X, Y) => { x.beginPath(); for (let i = 1; i < u.length; i += 2) x[i > 1 ? 'lineTo' : 'moveTo'](X(u[i]), Y(u[i + 1])); x.stroke(); };
  async function minimapy() {                                     // trasa v zozname: malý výrez mapy s čiarou
    const [im, hot] = await Promise.all([obraz, hotove]); if (hot) for (const c of obsah.querySelectorAll('canvas.tip-o:not([data-ok])')) { c.dataset.ok = '';
      const q = podla.get(c.closest('.tip').dataset.id), u = pixely(q, hot), x = c.getContext('2d'), n = c.width, B = [1e9, 1e9, -1e9, -1e9]; for (const s of u) for (let i = 1; i < s.length; i += 2) { B[0] = Math.min(B[0], s[i]); B[1] = Math.min(B[1], s[i + 1]); B[2] = Math.max(B[2], s[i]); B[3] = Math.max(B[3], s[i + 1]); } if (!u.length) continue;
      const r = Math.max(B[2] - B[0], B[3] - B[1], 34) * .66, mx = (B[0] + B[2]) / 2, my = (B[1] + B[3]) / 2, k = n / 2 / r; x.fillStyle = '#fff'; x.fillRect(0, 0, n, n); x.imageSmoothingQuality = 'high'; x.drawImage(im, mx - r, my - r, 2 * r, 2 * r, 0, 0, n, n); x.lineJoin = x.lineCap = 'round';
      for (const [w, f] of [[10, '#fff'], [5.5, farba(q)]]) { x.lineWidth = w; x.strokeStyle = f; for (const s of u) kresliPixely(x, s, (a) => (a - mx) * k + n / 2, (b) => (b - my) * k + n / 2); }
    }
  }
  function profil(q) {
    const p = q.profil, a = Math.min(...p), b = Math.max(...p), r = Math.max(60, b - a), d = p.map((z, i) => (i ? 'L' : 'M') + (i / (p.length - 1) * 320).toFixed(1) + ' ' + (74 - (z - a) / r * 58).toFixed(1)).join('');
    return `<figure class="profil"><svg viewBox="0 0 320 92" preserveAspectRatio="none" aria-hidden="true"><path class="pf-p" d="${d}L320 92L0 92Z"/><path class="pf-c" d="${d}" style="stroke:${farba(q)}"/></svg><i class="pf-z" hidden></i><figcaption><span>0${NB}km</span><output>${h(t('ok.vysky', { a, b }))}</output><span>${km(q.pkm)}</span></figcaption></figure>`;
  }
  const znacky2 = (q) => q.znacky.map(([f, c]) => (q.typ === 'bicykel' ? `<i class="zn zn-c" style="--z:${ZN[f] || '#3f4d45'}">C</i>` : `<i class="zn zn-p" style="--z:${ZN[f] || '#3f4d45'}"></i>`) + h(t('ok.zn.' + f)) + (c ? NB + h(c) : '')).join('<br>');
  function hodiny(o) { return `<table class="det-hodiny"><thead><tr><th></th><th>${h(t('ok.prac'))}</th><th>${h(t('ok.vikend'))}</th></tr></thead><tbody>${o.map(([m, a, b]) => `<tr><th>${h(m)}</th><td>${h(a)}</td><td>${h(b)}</td></tr>`).join('')}</tbody></table>`; }
  function detail(q) {
    const f = q.trasa ? [[t('ok.dlzka'), h(km(q.km) + (q.tvar === 'tam' ? ', ' + t('ok.tamspat') : ''))], [t('ok.cas'), h(cas(q.min))], [t('ok.hore'), cislo(q.hore) + NB + 'm'], [t('ok.narocnost'), h(t('ok.nar.' + q.nar))]] : [[t('ok.pobyt'), h(q.pobytText)], q.auto[0] < 3 ? [t('ok.dojazd'), h(q.auto[0] < .5 ? t('ok.prikempe') : km(q.auto[0]))] : [t('ce.auto'), h(km(q.auto[0]) + ', ' + cas(q.auto[1]))], ...(q.bici && q.bici[0] >= 1 && q.bici[1] <= 240 ? [[t('ok.f.bicykel'), h(km(q.bici[0]) + ', ' + cas(q.bici[1]))]] : [])];
    const g = q.trasa ? [[t('ok.start'), h(q.auto ? q.startMeno + ', ' + kamAutom(q) + ', ' + cas(q.auto[1]) : t('ok.odkempu'))], [t('ok.znacka'), znacky2(q)]] : []; if (q.emin) g.push([t('ok.ebike'), h(cas(q.emin))]); if (q.bic) g.push([t('ok.bicykel'), h(q.bic.map((b) => t('ok.bic.' + b)).join(', '))]); if (q.preKoho) g.push([t('ok.pre'), h(q.preKoho)]); if (q.sezona) g.push([t('ok.sezona'), h(q.sezona)]);
    const poz = q.pozor.map((s) => [s]); for (const [id, i] of q.oznamy || []) { const o = texty.oznamy[id]; if (i === undefined) poz.unshift([o.t, o.h]); else poz[i][1] = o.h; } const dl = (l, c = '') => l.length ? `<dl class="det-f${c}">${l.map(([a, b]) => `<div><dt>${h(a)}</dt><dd>${b}</dd></div>`).join('')}</dl>` : '', sus = (q.trasy || []).map((i) => podla.get(i)).filter(Boolean), naTrase = q.trasa ? T.filter((p) => p.trasy?.includes(q.id)) : [];
    obsah.innerHTML = `<article class="det"><button type="button" class="det-spat"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M12.5 4 6.5 10l6 6"/></svg>${h(t(program ? 'ok.spatprogram' : 'ok.spat'))}</button>${q.foto ? `<figure class="det-foto"><img src="${cesta}obr/tip/${q.foto}.webp" width="900" height="600" alt="${h(q.alt)}">${q.autor ? `<figcaption>${h(t('ok.foto'))}: <a href="${h(q.autor[2])}" target="_blank" rel="noopener">${h(q.autor[0])}</a>, <a href="${h(q.autor[3])}" target="_blank" rel="license noopener">${h(q.autor[1])}</a></figcaption>` : ''}</figure>` : ''}<h3 tabindex="-1">${h(q.nazov)}</h3><p class="det-preco">${h(q.preco)}</p>
${dl(f)}${q.profil ? profil(q) : ''}<div class="det-tl"><a class="tl tl-plne" data-rez href="#">${h(t('ok.rezervovat'))}</a><a class="tl" target="_blank" rel="noopener" href="${navig(q)}">${h(t('ok.navigovat'))}</a>${q.trasa ? `<button type="button" class="tl" data-gpx>${h(t('ok.gpx'))}</button>` : ''}<button type="button" class="tl" data-poslat>${h(t('ok.poslat'))}</button>${q.web ? `<a class="tl" target="_blank" rel="noopener" href="${h(q.web)}">${h(t('ok.web'))}</a>` : ''}</div>
${dl(g, ' siroke')}${poz.length ? `<div class="det-pozor"><h4>${h(t('ok.pozor'))}</h4>${poz.map(([s, o]) => `<p>${h(s)}</p>${o ? hodiny(o) : ''}`).join('')}</div>` : ''}${q.cestou?.length ? `<h4>${h(t('ok.cestou'))}</h4><ul class="det-cestou">${q.cestou.map((c, i) => `<li><span>${h(q.zastavky[i])}</span><span>${c[3] ? km(c[3]) : ''}</span></li>`).join('')}</ul>` : ''}${q.inak ? `<p class="det-inak">${h(q.inak)}</p>` : ''}${sus.length || naTrase.length ? `<h4>${h(t(q.trasa ? 'ok.natrase' : 'ok.trasy'))}</h4><ul class="tipy">${(q.trasa ? naTrase : sus).map((q) => riadok(q)).join('')}</ul>` : ''}</article>`;
    naRezervaciu?.(obsah.querySelector('[data-rez]')); minimapy(); const p = obsah.querySelector('.profil'); if (p) zapniProfil(p, q);
  }
  function zapniProfil(fig, q) {                                  // prst po profile ukazuje to isté miesto na mape
    const s = fig.querySelector('svg'), z = fig.querySelector('.pf-z'), o = fig.querySelector('output'), zaklad = o.textContent;
    const nad_ = (e) => { const r = s.getBoundingClientRect(), k = medzi(0, 1, (e.clientX - r.left) / r.width); bezec = k * q.pkm; z.hidden = false; z.style.left = k * 100 + '%'; o.textContent = km(bezec) + ' · ' + t('ok.nm', { m: q.profil[Math.round(k * (q.profil.length - 1))] }); prekresli(); }, prec = () => { bezec = null; z.hidden = true; o.textContent = zaklad; prekresli(); };
    fig.addEventListener('pointerdown', nad_); fig.addEventListener('pointermove', nad_); fig.addEventListener('pointerleave', prec); fig.addEventListener('pointercancel', prec);
  }
  function navig(q) { const [a, b] = q.trasa ? (q.auto ? q.start : [q.ciel.lat, q.ciel.lon]) : q.bod; return `https://www.google.com/maps/dir/?api=1&destination=${(+a).toFixed(5)},${(+b).toFixed(5)}&travelmode=${q.trasa && !q.auto ? (q.typ === 'bicykel' ? 'bicycling' : 'walking') : 'driving'}`; }
  function gpx(q) {
    const b = q.c.map((p) => `<trkpt lat="${p.lat.toFixed(6)}" lon="${p.lon.toFixed(6)}"><ele>${p.Z}</ele></trkpt>`).join(''), a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([`<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="Camping Pullmann" xmlns="http://www.topografix.com/GPX/1/1"><metadata><name>${h(q.nazov)}</name><copyright author="OpenStreetMap contributors"><license>https://www.openstreetmap.org/copyright</license></copyright></metadata><trk><name>${h(q.nazov)}</name><trkseg>${b}</trkseg></trk></gpx>`], { type: 'application/gpx+xml' })); a.download = q.id + '.gpx'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  }
  async function poslat(b, u, nazov) { try { if (navigator.share && matchMedia('(pointer: coarse)').matches) return await navigator.share({ title: nazov, url: u }); await navigator.clipboard.writeText(u); const s = b.textContent; b.textContent = t('ok.skopirovane'); setTimeout(() => (b.textContent = s), 1800); } catch { /* zdieľanie sa dá zrušiť */ } }
  const odkaz = (hash) => new URL(cesta + 'okolie/' + (jazyk === 'sk' ? '' : '?lang=' + jazyk) + '#' + hash, location.href).href;

  /* ---- prvé vykreslenie: obraz a čiary s hotovými pixelmi (premietnute.json) v pohľade, ktorý potom prevezme reliéf; výšky a náklon sa zatiaľ pripravia ---- */
  function skica(im, hot) {
    const c = document.createElement('canvas'), x = c.getContext('2d'), X = (a) => (a - v.x) * v.s + W / 2, Y = (a) => (a - v.y) * v.s + H / 2; c.className = 'ok-skica'; c.width = Math.round(W * D); c.height = Math.round(H * D); x.setTransform(D, 0, 0, D, 0, 0); x.imageSmoothingQuality = 'high'; x.drawImage(im, X(0), Y(0), O.w * v.s, O.h * v.s);
    x.lineJoin = x.lineCap = 'round'; const zv = medzi(.8, 1.25, .55 + v.s * .42); for (const farbou of [false, true]) for (const q of T) if (q.trasa && tipVidno(q)) for (const u of pixely(q, hot)) { x.globalAlpha = u[0] ? 1 : .42; x.lineWidth = ((u[0] ? 2.3 : 1.6) + (farbou ? 0 : 2.1)) * zv; x.strokeStyle = farbou ? farba(q) : '#fff'; kresliPixely(x, u, X, Y); }
    x.globalAlpha = 1; x.beginPath(); x.arc(X(KB.x), Y(KB.y), 18.5, 0, 7); x.fillStyle = '#17694a'; x.fill(); x.lineWidth = 3; x.strokeStyle = '#fff'; x.stroke(); mapaEl.prepend(c); return c;
  }
  let caka = null; const skory = (e) => { const b = e.target.closest('button'); if (b) caka = b; }; koren.addEventListener('click', skory);      // ťuknutie počas prípravy sa vykoná hneď po nej
  zoznam(); rozmer(); celok({ hned: true }); const kresbicka = Promise.all([obraz, hotove]).then(([im, hot]) => (hot && !nasadene ? skica(im, hot) : null)).catch(() => null);

  const vysky = await vyskyS, M = vytvorMapu(udaje, { okolie: vysky, slovensko: new Uint8Array(4) }), pauza = () => new Promise((r) => setTimeout(r));      // pauza = stránka medzitým stihne reagovať
  /* ---- údaje: poloha na obraze aj v rovine, aby sa dali nakloniť s terénom ---- */
  const vyska = (x, y) => { const u = medzi(0, V.w - 1.001, (x - V.x0) / V.krok), v = medzi(0, V.h - 1.001, (V.y1 - y) / V.krok), i = u | 0, j = v | 0, p = u - i, q = v - j, k = j * V.w + i; return V.min + V.diel * ((vysky[k] * (1 - p) + vysky[k + 1] * p) * (1 - q) + (vysky[k + V.w] * (1 - p) + vysky[k + V.w + 1] * p) * q); };
  const rovina = (lat, lon) => { const [X, Y] = M.doRoviny(lat, lon), Z = vyska(X, Y), w = P[8] * X + P[9] * Y + P[10] * Z + P[11]; return { X, Y, Z, x: (P[0] * X + P[1] * Y + P[2] * Z + P[3]) / w, y: (P[4] * X + P[5] * Y + P[6] * Z + P[7]) / w, vidno: true, lat, lon }; };
  function naTeren(geo, krok, farbaUseku) {                       // čiara položená na terén, bod asi každých krok metrov
    const g = rozbal(geo), c = []; let L = 0; const daj = (lon, lat, f) => { const b = rovina(lat, lon), p = c[c.length - 1]; if (p) L += Math.hypot(b.X - p.X, b.Y - p.Y); b.L = L; b.f = f; c.push(b); };
    daj(g[0][0], g[0][1], farbaUseku?.(0)); for (let i = 1; i < g.length; i++) { const [a, b] = g[i - 1], [m, n] = g[i], k = Math.max(1, Math.round(Math.hypot((m - a) * 73700, (n - b) * 111200) / krok)), f = farbaUseku?.(i - 1); for (let j = 1; j <= k; j++) daj(a + (m - a) * j / k, b + (n - b) * j / k, f); }
    for (let i = 0; i < c.length; i += 3) { const v = M.okolie.bod(c[i].lat, c[i].lon).vidno; for (let j = i; j < i + 3 && j < c.length; j++) c[j].vidno = v; }      // zakrytie kopcom stačí zisťovať na každom treťom bode
    c.dl = L; return c;
  }
  const obal = (c, z = [1e9, 1e9, -1e9, -1e9]) => { for (const p of c) { z[0] = Math.min(z[0], p.x); z[1] = Math.min(z[1], p.y); z[2] = Math.max(z[2], p.x); z[3] = Math.max(z[3], p.y); } return z; };
  function priprav(q) { const c = q.c = naTeren(q.geo, 110, (i) => q.useky.find(([a, b]) => i >= a && i < b)?.[2] ?? null); q.dl = c.dl; q.box = obal(c); q.ciel = q.tvar === 'tam' ? c[c.length - 1] : c.reduce((a, p) => Math.hypot(p.X - c[0].X, p.Y - c[0].Y) > Math.hypot(a.X - c[0].X, a.Y - c[0].Y) ? p : a, c[0]); }
  const cestaAutom = (q) => cesty[q.id] && (q.ca ||= naTeren(cesty[q.id], 220));
  const kemp = rovina(udaje.kemp.lat, udaje.kemp.lon);

  const relief = vytvorRelief(pr, udaje, vysky, { obraz, urovne, naZmenu: () => prekresli() });

  /* ---- čiary ---- */
  const cx = pc.getContext('2d');
  const vCeste = (c, L) => { let a = 0, b = c.length - 1; while (b - a > 1) { const m = (a + b) >> 1; if (c[m].L <= L) a = m; else b = m; } const p = c[a], q = c[b], k = medzi(0, 1, (L - p.L) / Math.max(1e-6, q.L - p.L)), I = (n) => p[n] + (q[n] - p[n]) * k; return { x: I('x'), y: I('y'), X: I('X'), Y: I('Y'), Z: I('Z') }; };
  function draha(c, po, vid, f) {                                 // vid = len viditeľné alebo len zakryté úseky, f = len úseky tejto značky; zákruty zaoblené
    cx.beginPath(); let a = null; for (let i = 0; i < c.length; i++) {
      const p = c[i], von = p.L > po, q = naBod(von ? vCeste(c, po) : p), dalej = !von && p.vidno === vid && (f === undefined || (c[i + 1] || p).f === f);
      if (a) { if (dalej && i < c.length - 1) { const n = naBod(c[i + 1]); cx.quadraticCurveTo(q[0], q[1], (q[0] + n[0]) / 2, (q[1] + n[1]) / 2); } else cx.lineTo(q[0], q[1]); } else if (dalej) cx.moveTo(q[0], q[1]);
      if (von) break; a = dalej ? q : null;
    }
  }
  function ciary() {
    cx.setTransform(D, 0, 0, D, 0, 0); cx.clearRect(0, 0, W, H); cx.lineJoin = cx.lineCap = 'round'; const a = ciel(), akt = a?.trasa ? a : null, zv = medzi(.8, 1.25, .55 + v.s * .42), ost = T.filter((q) => q.trasa && q !== akt && tipVidno(q)), al = vyber ? 0 : akt ? .3 : 1, hr = program ? 1.7 : 1;
    if (al) for (const farbou of [false, true]) for (const vid of [false, true]) { cx.globalAlpha = al * (vid ? 1 : .42); cx.lineWidth = (farbou ? (vid ? 2.3 : 1.6) * hr : (vid ? 2.3 : 1.6) * hr + 2.1) * zv; for (const q of ost) { cx.strokeStyle = farbou ? farba(q) : '#fff'; draha(q.c, 1e9, vid); cx.stroke(); } }
    if (vyber?.ca) {                                              // cesta autom z kempu: tenšia, atramentová
      const c = vyber.ca, po = c.dl * kresbaA, w = 3 * zv; for (const vid of [false, true]) { cx.globalAlpha = vid ? .95 : .5; cx.strokeStyle = '#fff'; cx.lineWidth = w + 3.6; draha(c, po, vid); cx.stroke(); } for (const vid of [false, true]) { cx.globalAlpha = vid ? 1 : .4; cx.strokeStyle = '#16211b'; cx.lineWidth = w; draha(c, po, vid); cx.stroke(); }
      if (kresbaA < 1) { const q = naBod(vCeste(c, po)); cx.globalAlpha = 1; cx.beginPath(); cx.arc(q[0], q[1], 5.5, 0, 7); cx.fillStyle = '#fff'; cx.fill(); cx.lineWidth = 3; cx.strokeStyle = '#16211b'; cx.stroke(); }
    }
    if (akt) {
      const c = akt.c, po = akt.dl * kresba, w = 4.6 * zv, F = akt.typ === 'bicykel' ? [[undefined, BIKE]] : [...new Set(c.map((p) => p.f))].map((f) => [f, ZN[f] || '#3f4d45']);
      for (const vid of [false, true]) { cx.globalAlpha = vid ? 1 : .5; cx.strokeStyle = '#fff'; cx.lineWidth = w + 4.6; draha(c, po, vid); cx.stroke(); }
      for (const vid of [false, true]) for (const [f, b] of F) { cx.globalAlpha = vid ? 1 : .4; cx.strokeStyle = b; cx.lineWidth = vid ? w : w * .7; draha(c, po, vid, f); cx.stroke(); }
      cx.globalAlpha = 1; const koliesko = (p, r, vnutri, okraj) => { const q = naBod(p); cx.beginPath(); cx.arc(q[0], q[1], r, 0, 7); cx.fillStyle = vnutri; cx.fill(); cx.lineWidth = 3; cx.strokeStyle = okraj; cx.stroke(); };
      if (kresba < 1) koliesko(vCeste(c, po), 6, '#fff', farba(akt)); else if (akt.auto) koliesko(c[0], 6, '#fff', '#16211b'); if (bezec !== null) koliesko(vCeste(c, bezec / akt.pkm * akt.dl), 8, '#16211b', '#fff');
    }
    cx.globalAlpha = 1;
  }

  /* ---- body a názvy ---- */
  const znacky = [], E = (tag, trieda, html) => { const e = document.createElement(tag); e.className = trieda; e.innerHTML = html; return e; }, pridaj = (el, p, vlast) => { el.hidden = true; vrstva.append(el); znacky.push({ el, p, vid: false, ...vlast }); };
  for (const [n, a, b, r] of nazvy.mesta) pridaj(E('span', 'nz nz-' + r, h(n)), rovina(a, b), { druh: 'nazov', r, text: n });
  for (const [n, a, b] of nazvy.hory) pridaj(E('span', 'nz nz-hory', h(n)), rovina(a, b), { druh: 'nazov', r: 1, text: n });
  for (const [n, a, b, m] of nazvy.vrcholy) pridaj(E('span', 'nz nz-vrch', `<i></i>${h(n)} <small>${cislo(m)}${NB}m</small>`), rovina(a, b), { druh: 'nazov', r: 3, text: n + ' 1000 m' });
  for (const [n, a, b] of nazvy.vody) pridaj(E('span', 'nz nz-voda', h(n)), rovina(a, b), { druh: 'nazov', r: 2, text: n });
  function zaloz(q) {                                             // výlet na mape: poloha, čiara a značka; prvých dvanásť hneď, ostatné keď je čas alebo keď si ich hosť vyžiada
    if (q.box) return; if (q.trasa) priprav(q); else { q.ciel = rovina(q.bod[0], q.bod[1]); q.box = [q.ciel.x, q.ciel.y, q.ciel.x, q.ciel.y]; }
    const e = E('button', 'bod' + (q.trasa ? ' bod-trasa' : ''), `<i>${znak(q.trasa ? q.typ : q.druh)}</i><b>${h(q.skratka)}</b>`); e.type = 'button'; e.tabIndex = -1; e.dataset.id = q.id; if (q.trasa) e.style.setProperty('--f', farba(q)); pridaj(e, q.ciel, { druh: 'tip', tip: q, text: q.skratka }); if (meradlo) znacky.at(-1).w = meradlo.measureText(q.skratka).width + 8;
  }
  let meradlo = null; await pauza(); for (const q of T) if (q.naj) { zaloz(q); await pauza(); }
  pridaj(E('div', 'bod-kemp', `<i>${znak('kemp')}</i><b>Camping Pullmann</b>`), kemp, { druh: 'kemp', text: 'Camping Pullmann' });
  meradlo = document.createElement('canvas').getContext('2d'); meradlo.font = '600 14px "National Park", sans-serif'; for (const z of znacky) z.w = meradlo.measureText(z.text).width + 8;
  function body() {
    const a = ciel(), mm = jeTel() ? 1.25 : 1; for (const z of znacky) {
      const m = z.m = naBod(z.p); let vid = m[0] > -60 && m[0] < W + 60 && m[1] > -30 && m[1] < H + 30;
      if (z.druh === 'tip') { vid = vid && (tipVidno(z.tip) || z.tip === a); z.vaha = z.tip === a ? 99 : (z.tip.naj ? 20 - z.tip.naj * .5 : z.tip.top ? 8 : 5) - (z.tip.trasa ? .5 : 0); z.el.classList.toggle('ticho', !!vyber && z.tip !== vyber); z.el.classList.toggle('je', z.tip === a); } else if (z.druh === 'kemp') z.vaha = 100; else { vid = vid && v.s * mm >= [0, 0, .7, 1.05, 1.9][z.r]; z.vaha = 3 - z.r * .5; }
      if (vid !== z.vid) { z.vid = vid; z.el.hidden = !vid; } if (vid) z.el.style.transform = `translate(${m[0].toFixed(1)}px,${m[1].toFixed(1)}px)`;
    }
  }
  function rozloz() {                                             // kto má prednosť, má menovku; čo by sa prekrylo, zmenší sa na bodku alebo ustúpi
    const box = [], pada = (a, r = 0) => box.some((b) => a[0] < b[2] - r && a[2] > b[0] + r && a[1] < b[3] - r && a[3] > b[1] + r), a = ciel(), kraj = volne()[2];
    for (const z of znacky.filter((z) => z.vid).sort((p, q) => q.vaha - p.vaha)) {
      const [x, y] = z.m, c = z.el.classList; if (z.druh === 'nazov') { const b = [x - z.w / 2, y - 9, x + z.w / 2, y + 9], ok = !pada(b); c.toggle('skry', !ok); if (ok) box.push(b); continue; }
      const jeKemp = z.druh === 'kemp', r = jeKemp ? 20 : 15, kruh = [x - r, y - r, x + r, y + r], hlavny = jeKemp || z.tip === a, sirka = z.w + (hlavny ? 24 : 4), vp = [x + r, y - 13, x + r + sirka, y + 13], vl = [x - r - sirka, y - 13, x - r, y + 13];
      if (!hlavny) { const plno = pada(kruh, 5); c.toggle('maly', plno); if (plno) { const m = [x - 5, y - 5, x + 5, y + 5]; c.toggle('skry', pada(m, 3)); c.remove('s-menom'); box.push(m); continue; } c.remove('skry'); } else c.remove('maly', 'skry');
      const vlavo = (vp[2] > kraj || (!hlavny && pada(vp))) && vl[0] > 0 && !(!hlavny && pada(vl)), b = vlavo ? vl : vp, ok = hlavny || (!pada(b) && b[2] < kraj + 10); c.toggle('vlavo', vlavo); c.toggle('s-menom', ok); box.push(kruh); if (ok) box.push(b);
    }
  }
  function snimka(cas) {
    zije = false; let dalej = false;
    if (cestou) { const k = medzi(0, 1, (cas - cestou.od) / cestou.ms), vlna = Math.sin(Math.PI * k) * cestou.sila; v = k < 1 ? cestou.p.f(hladko(k)) : cestou.b; cielNak = k < 1 ? [-cestou.smer[0] * vlna, cestou.smer[1] * vlna] : [0, 0]; if (k >= 1) cestou = null; dalej = zmena = true; }
    if (setrv) { v = drz({ s: v.s, x: v.x - setrv[0] / v.s, y: v.y - setrv[1] / v.s }); setrv = setrv.map((q) => q * .93); if (Math.hypot(...setrv) < .15) setrv = null; dalej = zmena = true; }
    for (let i = 0; i < 2; i++) { const d = cielNak[i] - nak[i]; if (Math.abs(d) > .002) { nak[i] += d * .12; dalej = zmena = true; } else if (nak[i] !== cielNak[i]) { nak[i] = cielNak[i]; zmena = true; } }
    if (animA) { const k = medzi(0, 1, (cas - animA.od) / animA.ms); kresbaA = hladko(k); if (k >= 1) animA = null; dalej = true; }
    if (animK) { const k = medzi(0, 1, (cas - animK.od) / animK.ms); kresba = hladko(k); if (k >= 1) animK = null; dalej = true; }
    relief.kresli(v, nak, W, H, D, pas(), cestou?.b); ciary(); body(); if (zmena) rozloz(); zmena = false; if (dalej) prekresli();
  }
  function prekresli() { if (nasadene && !zije && viditelna && W) { zije = true; requestAnimationFrame(snimka); } }

  /* ---- prsty, myš, koliesko ---- */
  function okolo([mx, my], k, [px, py] = [0, 0]) { const s = medzi(minS(), maxS, v.s * k), bx = v.x + (mx - W / 2) / v.s, by = v.y + (my - H / 2) / v.s; return drz({ s, x: bx - (mx + px - W / 2) / s, y: by - (my + py - H / 2) / s }); }
  function pri(x, y) { let naj = null, nd = 14; for (const q of T) if (q.trasa && (vyber ? q === vyber : tipVidno(q))) for (const p of q.c) { const m = naBod(p), d = Math.hypot(m[0] - x, m[1] - y); if (d < nd) { nd = d; naj = q; } } return naj; }
  const podPrstom = (e) => { const r = mapaEl.getBoundingClientRect(), b = e.target.closest?.('.bod'); return b ? podla.get(b.dataset.id) : pri(e.clientX - r.left, e.clientY - r.top); };
  mapaEl.addEventListener('pointerdown', (e) => { if (e.button || e.target.closest('.ok-panel, .ok-ovl')) return; prsty.set(e.pointerId, [e.clientX, e.clientY]); if (plna || !jeTel()) { cestou = null; setrv = null; if (kresba === 0 && !animK) { krokVyberu++; kresba = 1; } } chod = { x: e.clientX, y: e.clientY, tah: false, vx: 0, vy: 0, cas: performance.now() }; });
  addEventListener('pointermove', (e) => {
    if (!prsty.has(e.pointerId) || !chod) return; const pred = [...prsty.values()]; prsty.set(e.pointerId, [e.clientX, e.clientY]); const po = [...prsty.values()];
    if (!chod.tah && po.length < 2 && Math.hypot(e.clientX - chod.x, e.clientY - chod.y) < 6) return; if (!chod.tah) { chod.tah = true; mapaEl.classList.add('tahanie'); } const r = mapaEl.getBoundingClientRect();
    if (po.length > 1) { const [a, b] = pred, [c, d] = po, stred = (p, q) => [(p[0] + q[0]) / 2 - r.left, (p[1] + q[1]) / 2 - r.top], m = stred(a, b), n = stred(c, d); v = okolo(m, Math.hypot(c[0] - d[0], c[1] - d[1]) / Math.max(1, Math.hypot(a[0] - b[0], a[1] - b[1])), [n[0] - m[0], n[1] - m[1]]); }
    else { const dx = po[0][0] - pred[0][0], dy = po[0][1] - pred[0][1], n = performance.now(), k = 6.4 / Math.max(1, n - chod.cas); chod.vx = chod.vx * .6 + dx * k; chod.vy = chod.vy * .6 + dy * k; chod.cas = n; v = drz({ s: v.s, x: v.x - dx / v.s, y: v.y - dy / v.s }); if (!KLUD.matches) cielNak = [medzi(-.5, .5, -chod.vx * .02), medzi(-.5, .5, chod.vy * .02)]; }
    zmena = true; prekresli();
  });
  const pusti = (e) => { if (!prsty.delete(e.pointerId) || prsty.size) return; const c = chod; chod = null; mapaEl.classList.remove('tahanie'); cielNak = [0, 0]; if (c && !c.tah && e.type === 'pointerup') { const q = podPrstom(e); if (q) vyberTip(q); else if (!plna && jeTel()) naplno(true); else if (vyber) vyberTip(null); } else if (c && performance.now() - c.cas < 60 && !KLUD.matches) setrv = [c.vx, c.vy]; prekresli(); };
  addEventListener('pointerup', pusti); addEventListener('pointercancel', pusti);
  mapaEl.addEventListener('wheel', (e) => { if ((!plna && !e.ctrlKey && !e.metaKey) || e.target.closest('.ok-panel')) return; e.preventDefault(); cestou = null; const r = mapaEl.getBoundingClientRect(); v = okolo([e.clientX - r.left, e.clientY - r.top], Math.exp(-e.deltaY * (e.ctrlKey ? .01 : .0022))); zmena = true; prekresli(); }, { passive: false });
  mapaEl.addEventListener('mousemove', (e) => {
    if (prsty.size || jeTel()) return; const mimo = e.target.closest('.ok-panel, .ok-ovl'), r = mapaEl.getBoundingClientRect(), q = mimo ? null : podPrstom(e); mapaEl.classList.toggle('na-tipe', !!q); if (!mimo) nadTip(q, 'mapa');
    if (!KLUD.matches && !cestou) { cielNak = mimo ? [0, 0] : [((e.clientX - r.left) / W - .5) * -.5, ((e.clientY - r.top) / H - .5) * .35]; prekresli(); }
  });
  mapaEl.addEventListener('mouseleave', () => { if (!cestou) cielNak = [0, 0]; nadTip(null, 'mapa'); prekresli(); });
  function nadTip(q, kto) { if (q === nad || vyber || (!q && nadKto !== kto)) return; nad = q; nadKto = q ? kto : null; kresba = 1; animK = null; obsah.querySelectorAll('.tip.nad').forEach((e) => e.classList.remove('nad')); if (q) obsah.querySelector(`.tip[data-id="${q.id}"]`)?.classList.add('nad'); zmena = true; prekresli(); }

  /* ---- výber, prepínače, celá obrazovka ---- */
  function vyberTip(q, { bezAdresy, bezFokusu, stoj } = {}) {
    if (q) zaloz(q); if (q && !plna && jeTel()) naplno(true); const bol = vyber; vyber = q; nad = null; bezec = null; koren.classList.toggle('ma-vyber', !!q); zmena = true;
    if (q) {
      detail(q); obsah.scrollTop = 0; if (plna && jeTel()) panel.scrollTop = 0; const ca = cestaAutom(q), T0 = performance.now(), ja = ++krokVyberu, trasa = (od) => { if (!q.trasa || KLUD.matches) { kresba = 1; animK = null; } else { kresba = 0; animK = { od, ms: medzi(900, 2800, 600 + q.km * 60) }; } };
      // najprv cesta z kempu, pri pešej trase sa potom mapa priblíži na chodník a dokreslí ho
      if (ca && !KLUD.matches) { kresbaA = 0; animA = { od: T0 + 420, ms: medzi(700, 1700, 500 + q.auto[0] * 26) }; } else { kresbaA = 1; animA = null; }
      if (ca && !(q.trasa && KLUD.matches)) ukaz(obal(ca, [...q.box]), { sKempom: true }); else ukaz(q.box, { sKempom: !q.auto || (!q.trasa && q.auto[0] < 14) });
      if (ca && q.trasa && !KLUD.matches) { kresba = 0; animK = null; setTimeout(() => { if (ja !== krokVyberu || vyber !== q) return; ukaz(q.box); trasa(performance.now() + 500); prekresli(); }, animA.ms + 1100); } else trasa(T0 + 380);
      if (!bezFokusu) obsah.querySelector('h3').focus({ preventScroll: true });
    } else if (program && bol) return ukazProgram(); else { zrusProgram(); zoznam(); if (!stoj) celok(); }
    if (!bezAdresy) adresa?.(q ? q.id : null); prekresli();
  }
  function nastavFilter(f, { stoj } = {}) {
    zrusProgram(); filter = f; vyber = nad = null; T.filter(tipVidno).forEach(zaloz); koren.classList.remove('ma-vyber'); koren.querySelectorAll('[data-filter]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.filter === f))); zoznam(); obsah.scrollTop = 0; zmena = true;
    if (!stoj) { if (f === 'vsetko') celok(); else ukaz(T.filter(tipVidno).reduce((a, q) => [Math.min(a[0], q.box[0]), Math.min(a[1], q.box[1]), Math.max(a[2], q.box[2]), Math.max(a[3], q.box[3])], [1e9, 1e9, -1e9, -1e9]), { sKempom: true, max: 1.6 }); } adresa?.(null); prekresli();
  }
  function naplno(ano) { if (plna === ano || stala) return; plna = ano; koren.classList.toggle('plna', ano); document.documentElement.classList.toggle('bez-posunu', ano); koren.dispatchEvent(new CustomEvent('naplno', { detail: ano })); if (!ano && (vyber || program)) { vyber = null; zrusProgram(); koren.classList.remove('ma-vyber'); zoznam(); adresa?.(null); } panel.scrollTop = 0; rozmer(); celok({ hned: true }); }
  koren.addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return; const d = b.dataset;
    if (d.filter) nastavFilter(d.filter); else if (b.classList.contains('tip')) vyberTip(podla.get(d.id)); else if (d.cas) { if (!plna && jeTel()) naplno(true); zostav(d.cas, 0); obsah.querySelector('h3')?.focus({ preventScroll: true }); } else if ('iny' in d) zostav(program.cas, program.seria + 1); else if (b.classList.contains('det-spat')) { const id = vyber?.id; if (!vyber) zrusProgram(); vyberTip(null); obsah.querySelector(`.tip[data-id="${id}"]`)?.focus({ preventScroll: true }); }
    else if ('gpx' in d) gpx(vyber); else if ('poslat' in d) vyber ? poslat(b, odkaz(vyber.id), vyber.nazov) : poslat(b, odkaz(zapisProgram()), t('ok.p.' + program.cas)); else if ('celok' in d) { if (vyber) vyberTip(null); else celok(); } else if ('plna' in d) naplno(!plna);
    else if (d.zoom) { const [a, p, c, q] = volne(), kde = v; cestou = null; v = okolo([(a + c) / 2, (p + q) / 2], +d.zoom); const kam = v; v = kde; chodNa(kam, { cas: 380 }); }
  });
  obsah.addEventListener('mouseover', (e) => { const b = e.target.closest('.tip'); if (b) nadTip(podla.get(b.dataset.id), 'zoznam'); }); obsah.addEventListener('mouseleave', () => nadTip(null, 'zoznam'));
  obsah.addEventListener('focusin', (e) => { const b = e.target.closest('.tip'); if (b?.matches(':focus-visible')) nadTip(podla.get(b.dataset.id), 'zoznam'); });
  koren.addEventListener('keydown', (e) => { if (e.key !== 'Escape') return; if (vyber || program) { e.stopPropagation(); obsah.querySelector('.det-spat')?.click(); } else if (plna) naplno(false); });

  nasadene = true; rozmer(); celok({ hned: true }); new ResizeObserver(rozmer).observe(mapaEl);
  addEventListener('scroll', () => { if (urovne.length && v.s * D > 1.25) prekresli(); }, { passive: true });
  new IntersectionObserver((z) => { viditelna = z.at(-1).isIntersecting; prekresli(); }, { rootMargin: '200px' }).observe(mapaEl);
  const t1 = performance.now(); await relief.pripraveny; koren.classList.add('hotovo'); koren.dataset.ms = Math.round(t1 - t0) + '/' + Math.round(performance.now() - t0); zmena = true; prekresli(); koren.removeEventListener('click', skory); if (caka?.isConnected) caka.click(); kresbicka.then((c) => setTimeout(() => c?.remove(), 700));
  const dalsie = T.filter((q) => !q.box), potom = window.requestIdleCallback || ((f) => setTimeout(f, 60)); (function vDalsom() { const q = dalsie.shift(); if (!q) return; zaloz(q); potom(vDalsom); })();
  return { tipy: T, vyber: (id, moz) => { if (id && citajProgram(decodeURIComponent(id))) { if (jeTel()) naplno(true); return true; } const q = id && podla.get(id); if (q || !id) vyberTip(q || null, moz); return !!q; }, filter: nastavFilter, naplno, jePlna: () => plna, stav: () => ({ ...v, vyber: vyber?.id, filter, plna, plochy: relief.plochy }) };
}
