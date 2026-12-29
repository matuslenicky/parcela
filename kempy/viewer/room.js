/* „Izba parcely“ v 3D prehliadke: hosť si na vybranej parcele vec po veci poskladá, s čím príde (auto, karavan, stan, markíza, stôl…).
   Stránka pre hostí (api.simple) má jednoduchý panel: veľké obrázky vecí, ťuknutie vec postaví, druhé ju odoberie; Recepcia katalóg so záložkami.
   Veci sú modely v skutočných rozmeroch z kempy/katalog (kempy/build-catalog.js); každý sa načíta až po výbere.
   Parcela má vlastnú sústavu: počiatok v strede, x pozdĺž šírky, z pozdĺž dĺžky, jednotky metre. Vec = { e: položka katalógu, x, z, rot, host, slide, side, color }.
   Pripojené veci (markíza a predstan na boku karavanu, strešný stan na aute) sú deti hostiteľa a posúvajú sa len pozdĺž neho. */
import * as THREE from 'three';
import { CAT, byCat, fetchModel, corners, seat, polyOf as poly, cls, clash, validate as check, autoPlace as placeOne, placeNear, arrange, trunksOf } from './kit.js';
export { registerModel } from './kit.js';
import { L, P as nP, dec } from './t.js';

const TABS = [['auto', 'Autá'], ['obytne', 'Obytné'], ['stan', 'Stany'], ['doplnky', 'Doplnky'], ['kit', 'Na parcele']];
const num = (n) => dec((Math.round(n * 100) / 100).toFixed(2).replace(/0$/, '').replace(/\.0$/, '').replace('.', ','));
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const ICON = {
  back: '<path d="M15 5l-7 7 7 7"/>', rotl: '<path d="M4 5v5h5"/><path d="M4.6 10A8 8 0 1 1 6 17.3"/>', rotr: '<path d="M20 5v5h-5"/><path d="M19.4 10A8 8 0 1 0 18 17.3"/>',
  flip: '<path d="M12 3v18M8 7 4 12l4 5M16 7l4 5-4 5"/>', paint: '<path d="M12 3s6 6.2 6 10.5a6 6 0 0 1-12 0C6 9.200 12 3 12 3z"/>', bin: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6"/>',
  plus: '<path d="M12 5v14M5 12h14"/>', check: '<path d="M5 12.5 10 17.5 19.5 7"/>', undo: '<path d="M9 14 4 9l5-5"/><path d="M4 9h10a6 6 0 0 1 0 12h-3"/>',
};
const ico = (n) => '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + ICON[n] + '</svg>';

/* ---------------- geometria */
function stripGeo(pts, w) {           // obrys vo forme pásu na zemi
  const n = pts.length, pos = [], idx = [];
  for (let i = 0; i <= n; i++) {
    const p = pts[i % n], a = pts[(i - 1 + n) % n], b = pts[(i + 1) % n];
    let dx = b[0] - a[0], dz = b[1] - a[1]; const l = Math.hypot(dx, dz) || 1; dx /= l; dz /= l;
    pos.push(p[0] - dz * w, 0, p[1] + dx * w, p[0] + dz * w, 0, p[1] - dx * w);
    if (i > 0) { const k = (i - 1) * 2; idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); return g;
}
function frameGeo(b, m, w) {           // rámik rovnakej hrúbky okolo pôdorysu veci (m = odstup, w = hrúbka v metroch)
  const q = (d) => [[b[0] - d, b[1] - d], [b[2] + d, b[1] - d], [b[2] + d, b[3] + d], [b[0] - d, b[3] + d]], g = new THREE.BufferGeometry(), idx = [];
  for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; idx.push(i, j, i + 4, j, j + 4, i + 4); }
  g.setAttribute('position', new THREE.Float32BufferAttribute([...q(m + w), ...q(m)].flatMap((p) => [p[0], 0, p[1]]), 3)); g.setIndex(idx); return g;
}
let aoTex = null;
function contactShadow(e) {           // mäkký tieň pod vecou (kontakt so zemou): zaoblený obdĺžnik, tmavší pod stredom, za obrysom sa stratí
  if (!aoTex) {
    const n = 128, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d'), im = g.createImageData(n, n);
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const u = Math.abs((x + 0.5) / n * 2 - 1), v = Math.abs((y + 0.5) / n * 2 - 1), d = Math.pow(Math.pow(u, 4) + Math.pow(v, 4), 0.25);
      const t = Math.min(1, Math.max(0, (d - 0.55) / 0.45)), a = (1 - t * t * (3 - 2 * t)) * (0.75 + 0.25 * (1 - d));
      im.data[(y * n + x) * 4 + 3] = Math.round(255 * a);
    }
    g.putImageData(im, 0, 0); aoTex = new THREE.CanvasTexture(c);
  }
  const b = e.box, k = e.cls || 'solid', m = 0.35, op = k === 'cover' ? 0.16 : k === 'low' ? 0.3 : 0.45;
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(b[2] - b[0] + m, b[3] - b[1] + m), new THREE.MeshBasicMaterial({ map: aoTex, color: 0x000000, transparent: true, opacity: op, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 }));
  mesh.rotation.x = -Math.PI / 2; mesh.position.set((b[0] + b[2]) / 2, 0.012, (b[1] + b[3]) / 2); mesh.renderOrder = 5; mesh.raycast = () => {}; return mesh;
}
function textPlane(txt) {             // kóta na zemi
  const c = document.createElement('canvas'); c.width = 256; c.height = 64; const g = c.getContext('2d');
  g.fillStyle = 'rgba(16,28,22,.82)'; g.beginPath(); g.roundRect(4, 4, 248, 56, 28); g.fill();
  g.fillStyle = '#fff'; g.font = '700 34px system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, 128, 34);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 0.6), new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, depthTest: false }));
  m.rotation.x = -Math.PI / 2; m.renderOrder = 6; m.raycast = () => {}; return m;
}

export function createRoom(o) {
  const { host, stage, scene, camera, renderer, controls, CAMP, api, touch } = o;
  const BASE = (api && api.catalogBase) || CAMP.catalogBase || '../katalog/', KEY = 'parcela-zostava:' + CAMP.name;
  const EXT = !!(api && typeof api.layout === 'function');   // zostavu drží stránka (Recepcia: pri rezervácii), nie úložisko prehliadača
  const TX = Object.assign({ pick: L('Vyberte, s čím prídete.'), none: L('Pokračovať bez zostavy'), fits: L('Hotovo, zmestím sa') }, (api && api.roomText) || {});
  const EASY = !!(api && api.simple);
  const ui = document.createElement('div'); ui.className = 'c3r'; ui.hidden = true;
  ui.innerHTML = EASY
    ? '<div class="c3r-panel"><h2 tabindex="-1"></h2><p class="c3r-tip">' + L('Len si vyskúšate, či sa vaše veci zmestia.') + '</p><div class="c3r-cards"></div>'
      + '<div class="c3r-ft"><button type="button" class="btn btn-go c3r-done">' + L('Hotovo') + '</button></div></div>'
      + '<div class="c3r-tool" hidden role="group" aria-label="' + L('Vybraná vec') + '"><button type="button" data-a="rotr">' + ico('rotr') + '<span></span></button><button type="button" data-a="bin">' + ico('bin') + '<span></span></button><button type="button" data-a="undo">' + ico('undo') + '<span>' + L('Vrátiť späť') + '</span></button></div>'
      + '<p class="c3r-hint" role="status"></p><p class="sr c3r-say" role="status"></p>'
    : '<div class="c3r-bar"><button type="button" class="c3r-back">' + ico('back') + '<span>' + L('Späť do kempu') + '</span></button>'
    + '<div class="c3r-title"><strong></strong><span></span></div><button type="button" class="btn btn-sign c3r-done">' + L('Hotovo') + '</button></div>'
    + '<div class="c3r-tool" hidden role="group" aria-label="' + L('Vybraná vec') + '"><div class="c3r-th"><strong></strong><span class="chip"></span></div><p class="c3r-why"></p>'
    + '<div class="c3r-acts"><button type="button" data-a="rotl" aria-label="' + L('Otočiť doľava o 15 stupňov') + '">' + ico('rotl') + '</button><button type="button" data-a="rotr" aria-label="' + L('Otočiť doprava o 15 stupňov') + '">' + ico('rotr') + '</button>'
    + '<button type="button" data-a="flip" aria-label="' + L('Dať na druhú stranu') + '">' + ico('flip') + '</button>'
    + '<button type="button" data-a="bin" aria-label="' + L('Odstrániť z parcely') + '">' + ico('bin') + '</button></div></div>'
    + '<div class="c3r-panel"><button type="button" class="c3r-grip" aria-expanded="true" aria-label="' + L('Katalóg vecí: zbaliť alebo rozbaliť') + '"><span></span></button><div class="c3r-tabs" role="group" aria-label="' + L('Čo chcete pridať') + '"></div><div class="c3r-subs" role="group" aria-label="' + L('Druh') + '"></div><div class="c3r-cards"></div></div>'
    + '<p class="c3r-hint"></p><p class="sr c3r-say" role="status"></p>';
  host.appendChild(ui);
  const $ = (s) => ui.querySelector(s), tool = $('.c3r-tool'), cards = $('.c3r-cards'), tabsEl = $('.c3r-tabs'), subsEl = $('.c3r-subs'), panel = $('.c3r-panel');
  new ResizeObserver(() => ui.style.setProperty('--karta', tool.offsetHeight + 'px')).observe(tool);   // výška karty vybranej veci: o toľko vyššie stojí na telefóne ovládač pohľadu (main.js)
  const say = (t) => { $('.c3r-say').textContent = ''; setTimeout(() => { $('.c3r-say').textContent = t; }, 30); };
  /* čítačka: keď sa vec posunutím alebo otočením prestane (alebo začne) zmestiť, povie to; pri ťahaní až po zastavení */
  let jIt = null, jBad = false, jT = 0;
  const judge = (it, long) => { const b = !!(it && it.bad); clearTimeout(jT); if (!it || it !== jIt) { jIt = it; jBad = b; return; } if (b !== jBad) jT = setTimeout(() => { jBad = b; if (sel === it) say(L(it.e.n) + ': ' + (b ? L('Nezmestí sa') + '. ' + (typeof it.bad === 'string' ? it.bad + ' ' : '') + long : L('Zmestí sa'))); }, 500); };
  const slim = matchMedia('(max-width: 400px)'), narrow = matchMedia('(max-width: 760px), (orientation: portrait) and (max-width: 1024px)'), calm = matchMedia('(prefers-reduced-motion: reduce)');

  /* katalóg na telefóne = spodný list s úchytom (apple-design): ťuknutím alebo ťahom sa zbalí na riadok záložiek a uvoľní pohľad na parcelu.
     Ťah ide 1:1 s prstom, za dorazom pruží, po pustení rozhodne premietnutý koniec pohybu; pružina (odozva 0,3 s) ide z aktuálnej polohy rýchlosťou prsta. */
  const grip = $('.c3r-grip') || document.createElement('button'); let pRaf = 0, py = 0, pv = 0, pg = null, pAt = 0;
  const pput = (q) => { py = q; panel.style.translate = Math.abs(q) < 0.3 ? '' : '0 ' + q.toFixed(1) + 'px'; };
  const psettle = (vel) => {
    cancelAnimationFrame(pRaf); pv = vel || 0; if (calm.matches) { pput(0); return; }
    const w = 2 * Math.PI / 0.3, z = Math.abs(pv) > 500 ? 0.85 : 1; let last = performance.now();
    const step = (now) => { const dt = Math.min(0.032, (now - last) / 1000); last = now; pv += (-w * w * py - 2 * z * w * pv) * dt; pput(py + pv * dt);
      if (Math.abs(py) < 0.4 && Math.abs(pv) < 6) { pput(0); return; } pRaf = requestAnimationFrame(step); };
    pRaf = requestAnimationFrame(step);
  };
  function fold(shut, vel) {
    const t0 = panel.getBoundingClientRect().top; panel.classList.toggle('shut', !!shut); grip.setAttribute('aria-expanded', String(!shut));
    if (!narrow.matches || ui.hidden) { cancelAnimationFrame(pRaf); pput(0); return; }
    pput(0); const t1 = panel.getBoundingClientRect().top; pput(t0 - t1); psettle(vel);
  }
  grip.addEventListener('pointerdown', (e) => { if (!narrow.matches) return; cancelAnimationFrame(pRaf); pg = { id: e.pointerId, y0: e.clientY - py, hist: [[e.timeStamp, e.clientY]], moved: false }; grip.setPointerCapture(e.pointerId); });
  grip.addEventListener('pointermove', (e) => {
    if (!pg || e.pointerId !== pg.id) return; let d = e.clientY - pg.y0; if (Math.abs(d) > 6) pg.moved = true;
    const shut = panel.classList.contains('shut'), lim = shut ? -1 : 1, h = 160;          // zbalený list sa dá ťahať len nahor, rozbalený len nadol; opačne pruží
    if (d * lim < 0) { const m = Math.abs(d); d = Math.sign(d) * (m * h * 0.55) / (h + 0.55 * m); }   // rubber band: čím ďalej za doraz, tým menej list nasleduje prst
    pput(d); pg.hist.push([e.timeStamp, e.clientY]); if (pg.hist.length > 6) pg.hist.shift();
  });
  const pend = (e) => {
    if (!pg || e.pointerId !== pg.id) return; const g = pg; pg = null; pAt = performance.now();
    if (!g.moved) { fold(!panel.classList.contains('shut')); return; }
    const a = g.hist[0], b = g.hist[g.hist.length - 1], vel = b[0] > a[0] ? (b[1] - a[1]) / (b[0] - a[0]) * 1000 : 0, end = py + vel / 1000 * 0.99 / 0.01, shut = panel.classList.contains('shut');
    if (!shut && end > 50) fold(true, vel); else if (shut && end < -40) fold(false, vel); else psettle(vel);
  };
  grip.addEventListener('pointerup', pend); grip.addEventListener('pointercancel', pend);
  grip.addEventListener('click', () => { if (performance.now() - pAt > 500) fold(!panel.classList.contains('shut')); });   // klávesnica a čítačka obrazovky (ťuknutie a ťah vybavil pointerup)

  const G = new THREE.Group(); G.name = 'izba'; scene.add(G);                   // sústava parcely
  const deco = new THREE.Group(); G.add(deco);                                  // mriežka, kóty
  let P = null, items = [], sel = null, active = false, uid = 1, tab = 'auto', sub = '', drag = null, dirty = false, trunks = [];
  const v3 = new THREE.Vector3(), ray = new THREE.Raycaster(), ndc = new THREE.Vector2(), ground = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
  const C_OK = new THREE.Color(0x0a5bab), C_BAD = new THREE.Color(0xd23b25), C_IDLE = new THREE.Color(0xffffff);

  /* ---------------- veci */
  const K = () => ({ P, items, trunks });       // parcela, veci na nej a kmene stromov pre jadro rozloženia (kit.js)
  function make(e, st) {
    const it = Object.assign({ uid: uid++, e, x: 0, z: 0, rot: 0, host: null, slide: 0, side: 1, color: e.paint || null, bad: '' }, st || {});
    it.obj = new THREE.Group(); it.obj.userData.item = it;
    const b = e.box, h = Math.max(0.3, Math.min(e.H || 1, 3.2));                // kým sa model načíta, stojí na mieste priesvitný hranol
    it.ghost = new THREE.Mesh(new THREE.BoxGeometry(b[2] - b[0], h, b[3] - b[1]), new THREE.MeshBasicMaterial({ color: 0x0a5bab, transparent: true, opacity: 0.22, depthWrite: false }));
    it.ghost.position.set((b[0] + b[2]) / 2, h / 2, (b[1] + b[3]) / 2); it.obj.add(it.ghost);
    it.line = new THREE.Mesh(EASY ? frameGeo(b, 0.08, 0.13) : stripGeo(corners(e), 0.06), new THREE.MeshBasicMaterial(EASY ? { color: C_OK.clone(), side: THREE.DoubleSide, depthTest: false, depthWrite: false, toneMapped: false } : { color: C_IDLE.clone(), transparent: true, opacity: 0.9, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -8, polygonOffsetUnits: -8 }));
    it.line.position.y = 0.03; it.line.renderOrder = EASY ? -10 : 7; it.obj.add(it.line);   // EASY: obrys sa nakreslí na záber pred vecami, tráva z výškovej mapy ho neskryje a veci ho prekryjú
    it.fill = new THREE.Mesh(new THREE.PlaneGeometry(b[2] - b[0], b[3] - b[1]), new THREE.MeshBasicMaterial({ color: 0xd23b25, transparent: true, opacity: 0.34, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -6 }));
    it.fill.rotation.x = -Math.PI / 2; it.fill.position.set((b[0] + b[2]) / 2, 0.025, (b[1] + b[3]) / 2); it.fill.renderOrder = 6; it.fill.visible = false; it.obj.add(it.fill);   // červená plocha pod vecou, ktorá sa nezmestí
    (it.host ? it.host.obj : G).add(it.obj); seat(it);
    const got = (tpl) => {
      if (!items.includes(it)) return; if (it.miss) { it.miss = false; hint(); }
      const m = tpl.clone(true); it.model = m;
      if (e.paint) m.traverse((q) => { if (q.isMesh && /^lak /.test(q.material.name)) { q.material = q.material.clone(); it.paintMat = q.material; } });
      it.obj.remove(it.ghost); it.ghost.geometry.dispose(); it.ghost = null; it.obj.add(m);
      if (!it.host) { it.ao = contactShadow(e); it.obj.add(it.ao); }
      if (it.color && it.paintMat) it.paintMat.color.set(it.color);
      if (it.host) { it.line.position.y = -it.obj.position.y + 0.03; it.fill.position.y = -it.obj.position.y + 0.025; }
      seat(it); items.filter((c) => c.host === it).forEach(seat); o.shadows(); refresh();
    };
    /* výpadok signálu: vec ostáva na svojom mieste a model sa skúša znova sám, hneď po návrate siete alebo o 4 s */
    const load = () => fetchModel(e.id, BASE).then(got).catch(() => {
      if (!items.includes(it)) return; const t = L('Model sa nepodarilo načítať. Skontrolujte pripojenie.'); if (!it.miss) say(t); it.miss = true; note(t);
      const go = () => { clearTimeout(tm); removeEventListener('online', go); if (items.includes(it)) load(); }, tm = setTimeout(go, 4000); addEventListener('online', go);
    });
    load();
    if (it.host) { it.line.position.y = -(it.host.e.H + 0.04) * (e.att === 'roof' ? 1 : 0) + 0.03; it.fill.position.y = it.line.position.y - 0.005; }
    items.push(it); return it;
  }
  function removeItem(it) {
    items.filter((c) => c.host === it).forEach(removeItem);
    it.obj.removeFromParent(); it.line.geometry.dispose(); it.fill.geometry.dispose(); if (it.paintMat) it.paintMat.dispose();
    if (it.ao) { it.ao.geometry.dispose(); it.ao.material.dispose(); it.ao = null; }
    if (it.ghost) { it.ghost.geometry.dispose(); it.ghost = null; }   // vec odstránená skôr, než sa načítal model (Recepcia izbu po každom odchode vyprázdni)
    items = items.filter((x) => x !== it); if (sel === it) sel = null;
  }
  const eyeOf = () => { const q = G.worldToLocal(camera.position.clone()); return [q.x, q.z]; };
  const validate = () => check(K()), autoPlace = (it) => (it.e.tab === 'doplnky' && placeNear(K(), it, eyeOf())) || placeOne(K(), it);
  function hostFor(e) {
    const ok = (h) => !h.host && (h.e.host === e.att || h.e.host === 'both') && !items.some((c) => c.host === h && c.e.att === e.att);
    return sel && ok(sel) ? sel : items.find(ok) || null;
  }
  /* nová vec sa vedľa ostatných nezmestí (predstan pri karavane, vedľa ktorého stojí auto): zostava sa skúsi poukladať celá nanovo, a keď nevyjde ani tak, ostane, ako bola */
  function makeRoom() {
    if (validate()) return true;
    const was = items.map((it) => [it, { x: it.x, z: it.z, rot: it.rot, slide: it.slide, side: it.side }]);
    for (const step of [0.25, 0.1, 0.05]) { arrange(K(), step); if (validate()) return true; }
    was.forEach(([it, q]) => Object.assign(it, q)); items.forEach(seat); validate(); return false;
  }
  function add(id) {
    const e = byCat[id]; if (!e || !P) return null; $('.c3r-hint').classList.remove('warn');   // staré upozornenie sa novej veci už netýka
    /* vzorové vozidlo alebo stan, ktoré na miesto postavila stránka (layout def), hosť vymení za svoje: vec toho istého druhu ho nahradí aj s pripojenou markízou */
    const old = !e.att && /^(auto|obytne|stan)$/.test(e.tab) ? items.find((x) => x.def && !x.host && x.e.tab === e.tab) : null;
    if (old && old.e.id === id) { old.def = false; select(old); return old; }
    let it;
    if (old) {
      const kids = items.filter((c) => c.host === old).map((c) => ({ e: c.e, slide: c.slide, side: c.side }));
      it = make(e, { x: old.x, z: old.z, rot: old.rot }); removeItem(old);
      kids.forEach((c) => { if (e.host === c.e.att || e.host === 'both') make(c.e, { host: it, slide: c.slide, side: c.side }); }); makeRoom();
    } else if (e.att) {
      const h = hostFor(e), ma = h ? null : items.find((c) => c.host && c.e.att === e.att && (c.host.e.host === e.att || c.host.e.host === 'both'));
      if (ma) {                            // vozidlo už markízu, predstan alebo strešný stan má: nová ho vymení (napríklad za iný rozmer)
        it = make(e, { host: ma.host, slide: ma.slide, side: ma.side }); removeItem(ma); makeRoom(); select(it); changed(); say(L(P.zone ? 'Pridané na miesto: {n}.' : 'Pridané na parcelu: {n}.', { n: L(e.n) })); return it;
      }
      if (!h) { say(L(e.att === 'roof' ? 'Strešný stan patrí na auto. Najprv pridajte auto.' : 'Markíza a predstan patria ku karavanu alebo obytnému autu. Najprv ho pridajte.')); note(L(e.att === 'roof' ? 'Najprv pridajte auto, strešný stan sa položí naň.' : 'Najprv pridajte karavan alebo obytné auto.')); return null; }
      it = make(e, { host: h });
      const free = (s) => { it.side = s; seat(it); items.forEach((b) => { b.poly = poly(b); }); return !it.poly.some((p) => Math.abs(p[0]) > P.w / 2 + 0.03 || Math.abs(p[1]) > P.h / 2 + 0.03) && !items.some((b) => clash(it, b)); };
      if (!free(1) && !free(-1)) { free(1); makeRoom(); }     // strana, na ktorej je miesto; inak pravá (dvere)
    } else { it = make(e); const ok = autoPlace(it); if (!ok && !makeRoom()) note(L(!placeOne({ P, items: [], trunks }, Object.assign({}, it, { obj: null })) ? (P.zone ? 'Táto vec je na vzorové miesto priveľká. Väčšie miesto dohodnete s recepciou.' : 'Táto vec je na túto parcelu priveľká. Skúste väčšiu parcelu.') : 'Na parcele už nie je voľné miesto. Vec som položil do stredu, posuňte ju alebo niečo odstráňte.')); }
    select(it); changed(); say(L(P.zone ? 'Pridané na miesto: {n}.' : 'Pridané na parcelu: {n}.', { n: nameOf(e) }));
    if (!EASY && !it.bad && bigOf(it)) note(bigOf(it));
    else if (!EASY && !it.bad && tightOf(it)) note(L('{n} sa na parcelu zmestí, ale bez movera sa sem ťažko cúva. Ak mover nemáte, vyberte si radšej inú parcelu.', { n: L(e.n) }));
    return it;
  }
  function changed() { dirty = true; o.shadows(); refresh(); save(); const h = $('.c3r-hint'); if (!EASY && validate()) h.classList.remove('warn'); if (!h.classList.contains('warn')) hint(); }   // keď je po zmene všetko v poriadku, upozornenie zmizne

  /* ---------------- uloženie zostavy (prenáša sa medzi parcelami) */
  const pack = () => ({ parcel: P.id, items: items.map((it) => ({ id: it.e.id, x: +it.x.toFixed(2), z: +it.z.toFixed(2), rot: +it.rot.toFixed(4), host: it.host ? items.indexOf(it.host) : -1, slide: +(it.slide || 0).toFixed(2), side: it.side, color: it.color, ...(it.def ? { def: 1 } : {}) })) });
  function save() {
    const d = pack();
    if (EXT) { if (api.saveLayout) api.saveLayout(P.id, d, dirty); return; }   // dirty = odkedy je izba otvorená, niečo sa na nej naozaj zmenilo (Recepcia samotné pozretie nezapisuje)
    try { localStorage.setItem(KEY, JSON.stringify(d)); } catch (e) { /* súkromný režim */ }
  }
  function load() {
    let d = null;
    if (EXT) d = api.layout(P.id) || null; else try { d = JSON.parse(localStorage.getItem(KEY) || 'null'); } catch (e) { d = null; }
    unpack(d);
  }
  function unpack(d) {
    if (!d || !Array.isArray(d.items)) return;
    const same = d.parcel === P.id, made = [];
    d.items.forEach((s) => { const e = byCat[s.id]; made.push(e && s.host < 0 ? make(e, { x: s.x, z: s.z, rot: s.rot, color: s.color || e.paint || null, def: !!(s.def || d.def) }) : null); });   // def: vzorová vec od stránky, nie od hosťa
    d.items.forEach((s, i) => { const e = byCat[s.id], h = s.host >= 0 ? made[s.host] : null; if (e && h) made[i] = make(e, { host: h, slide: s.slide, side: s.side || 1 }); });
    if (!same) arrange(K());             // iná parcela: zostava sa poukladá nanovo, od najväčšej veci
  }

  /* ---------------- rozhranie */
  let noteT = 0;
  /* jednoduchý panel: ťuknutie vec postaví, druhé ju odoberie. Čo sa na parcelu nezmestí, to sa na ňu nepostaví, takže zostava je vždy v poriadku. */
  const names = {};   // krátke názvy najbežnejších vecí zo stránky (api.common)
  const nameOf = (e) => names[e.id] || L(e.n);
  function renderEasy() {
    const top = api.common(P.id), ids = top.map((q) => q[0]), order = ['doplnky', 'stan', 'obytne', 'auto']; Object.keys(names).forEach((k) => delete names[k]); top.forEach(([id, n]) => { names[id] = n; });
    const rest = CAT.filter((e) => !ids.includes(e.id) && !(P.noRv && e.tab === 'obytne')).sort((a, b) => order.indexOf(a.tab) - order.indexOf(b.tab)), cr = [...new Map(CAT.filter((e) => e.src).map((e) => [e.src.a, e.src])).values()];
    const card = (e) => '<button type="button" class="c3r-card" data-id="' + e.id + '" aria-pressed="false"><img src="' + BASE + 't/' + e.id + '.webp" alt="" loading="lazy" width="320" height="220"><b>' + esc(nameOf(e)) + '</b><span class="c3r-on">' + ico('check') + '</span></button>';
    $('.c3r-panel h2').textContent = P.zone ? L('Zariaďte si miesto') : L('Zariaďte si parcelu {p}', { p: P.id });
    cards.innerHTML = ids.map((id) => card(byCat[id])).join('') + '<h3>' + L('Ďalšie veci') + '</h3>' + rest.map(card).join('')
      + '<details class="c3r-src"><summary>' + L('Autori modelov') + '</summary><p>' + L('3D modely podľa skutočných vozidiel:') + ' ' + cr.map((x) => '<a href="https://sketchfab.com/3d-models/' + x.u + '" target="_blank" rel="noopener">' + esc(x.a) + '</a>').join(', ') + ' (CC BY 4.0, ' + L('upravené') + ')</p></details>';
    cards.scrollTop = 0;
  }
  function toggle(id) {
    const on = items.filter((it) => it.e.id === id).pop(), n = nameOf(byCat[id]);
    if (on) { undo = pack(); removeItem(on); select(null); changed(); say(L('{n} odstránené.', { n })); return; }
    const was = pack(); undo = null; $('.c3r-hint').classList.remove('warn'); const it = add(id);
    if (it && !validate()) { rebuild(was); select(null); changed(); note(L('Toto sa sem už nezmestí.')); }
  }
  let undo = null;   // zostava pred poslednou odobratou vecou („Vrátiť späť“)
  function rebuild(d) { items.slice().forEach((x) => { if (!x.host) removeItem(x); }); unpack(d); }
  function note(t) { const h = $('.c3r-hint'); h.textContent = t; h.classList.remove('quiet'); h.classList.add('warn'); clearTimeout(noteT); noteT = setTimeout(hint, 6000); }
  /* nápoveď na dotyku je jedna krátka veta (otáčanie pohľadu ukazujú tlačidlá vpravo) a po chvíli sa rozplynie, aby neležala cez parcelu;
     upozornenie (warn) ostáva, kým ho nenahradí ďalšia zmena */
  let quietT = 0, precitana = '';   // na PC sa nápoveda po 7 s tiež rozplynie (v nízkom okne zakrývala zadok karavanu) a pri ďalších zmenách na tej istej parcele sa už nevracia
  function hint() { const h = $('.c3r-hint'); h.classList.remove('warn', 'quiet'); if (EASY) { h.textContent = ''; return; } clearTimeout(quietT); h.textContent = items.length ? L(touch ? 'Vec posuniete prstom.' : 'Vec posuniete myšou alebo šípkami, klávesom R ju otočíte. Ťahaním vedľa nej otočíte pohľad.') : TX.pick + (touch ? '' : ' ' + L('Ťahaním myši otočíte pohľad.')); if (touch) quiet(h); else if (items.length) { if (h.textContent === precitana) h.classList.add('quiet'); else quiet(h); } }
  function quiet(h) { quietT = setTimeout(() => { const b = h.closest('.c3') && h.closest('.c3').querySelector('.c3-busy'); if (b && !b.hidden) { quiet(h); return; } if (!h.classList.contains('warn')) { h.classList.add('quiet'); precitana = h.textContent; } }, touch ? 4000 : 7000); }   // kým sa sťahuje záber, nápoveda je skrytá pod oznamom, 4 s sa rátajú až potom
  /* pripomienka z kempu 15. 12. 2026: na niektoré M parcely sa dlhší karavan alebo obytné auto zmestí, ale ťažko sa naň cúva (P.rvMax z camp.json) */
  const tightOf = (it) => !!(P && P.rvMax && it && it.e.tab === 'obytne' && it.e.L > P.rvMax);
  const bigOf = (it) => (P && it && typeof api.roomFits === 'function' ? api.roomFits(P.id, it.e) : '');   // stránka pozná hranicu veľkosti parcely: vozidlo sa zmestí, ale rezervovať sa s ním táto veľkosť nedá
  function select(it) { sel = it || null; refresh(); }
  function refresh() {
    if (!P) return;
    const ok = validate(), bad = items.filter((it) => it.bad).length, used = items.filter((it) => !it.host && cls(it) !== 'cover').reduce((s, it) => s + (it.e.box[2] - it.e.box[0]) * (it.e.box[3] - it.e.box[1]), 0);
    items.forEach((it) => { it.line.material.color.copy(it.bad ? C_BAD : it === sel ? C_OK : C_IDLE); it.line.material.opacity = it.bad || it === sel ? 1 : 0.55; if (EASY) it.line.visible = it.bad ? true : it === sel; it.fill.visible = !!it.bad; });
    tool.hidden = !sel && !undo;
    if (EASY) {                          // tlačidlá hovoria, ktorej veci sa týkajú
      tool.querySelectorAll('button').forEach((b) => { const a = b.dataset.a; b.hidden = a === 'undo' ? !!sel || !undo : !sel; if (sel && a !== 'undo') b.lastChild.textContent = L(a === 'bin' ? 'Odobrať {n}' : 'Otočiť {n}', { n: api.kind(sel.e.id) }); });
      cards.querySelectorAll('.c3r-card').forEach((c) => c.setAttribute('aria-pressed', String(items.some((it) => it.e.id === c.dataset.id)))); return; }
    $('.c3r-title strong').textContent = L(P.word) + ' ' + P.id;
    /* rozmer, ktorý udáva kemp, dodá stránka (api.roomSize); rozmery z modelu sa vtedy neukazujú, aby hosť nevidel dve rôzne čísla */
    const size = typeof api.roomSize === 'function' ? api.roomSize(P.id) : null;
    $('.c3r-title span').textContent = size != null ? size : (P.zone ? L('miesto cca') + ' ' : '') + num(P.w) + ' × ' + num(P.h) + ' m' + (items.length ? ' · ' + L('zabraté {a} z {b} m²', { a: Math.round(used), b: Math.round(P.w * P.h) }) : '');
    const big = ok && items.some(bigOf), done = $('.c3r-done'), long = !items.length ? TX.none : ok ? (big ? L('Hotovo') : TX.fits) : nP(bad, '{n} vec sa nezmestí|{n} veci sa nezmestia|{n} vecí sa nezmestí').replace('{n}', bad);
    done.textContent = slim.matches ? (!items.length ? (TX.noneShort || L('Preskočiť')) : ok ? (TX.fitsShort || L('Hotovo')) : nP(bad, '{n} sa nezmestí|{n} sa nezmestia|{n} sa nezmestí').replace('{n}', bad)) : long;   // úzky telefón: krátky text v jednom riadku, celý ostáva v aria-label
    done.setAttribute('aria-label', long); judge(sel, long);
    done.setAttribute('aria-disabled', ok ? 'false' : 'true'); done.classList.toggle('bad', !ok);
    if (sel) {
      tool.querySelector('strong').textContent = L(sel.e.n);
      const over = !sel.bad && bigOf(sel), tight = !sel.bad && !over && tightOf(sel), chip = tool.querySelector('.chip'); chip.textContent = L(sel.bad ? 'Nezmestí sa' : over ? 'Malá parcela' : tight ? 'Zmestí sa, ťažko sa cúva' : 'Zmestí sa'); chip.className = 'chip ' + (sel.bad ? 'no' : over || tight ? 'wait' : 'ok');
      tool.querySelector('.c3r-why').textContent = sel.bad || over || (tight ? L('Sem s ním zacúvate len s moverom.') : num(sel.e.L) + ' × ' + num(sel.e.W) + ' m' + (sel.host ? ' · ' + L('pripojené: {n}', { n: L(sel.host.e.n) }) : ''));
      tool.querySelector('[data-a="flip"]').hidden = !sel.host;
      tool.querySelectorAll('[data-a="rotl"], [data-a="rotr"]').forEach((b) => { b.hidden = !!sel.host; });
    }
    tabsEl.querySelector('[data-t="kit"]').textContent = onWord() + (items.length ? ' (' + items.length + ')' : '');
    if (tab === 'kit') renderCards();
  }
  const onWord = () => L(P && P.zone ? 'Na mieste' : 'Na parcele');
  /* po prekreslení katalógu ostane klávesnica tam, kde bola: na tej istej záložke alebo veci, a keď zmizla, na susednej alebo na vybranej záložke */
  function kbHold() {
    const a = document.activeElement; if (!a || !panel.contains(a) || a === panel) return () => {};
    const d = a.dataset, cls = '.' + a.classList[0], q = d.t ? '[data-t="' + d.t + '"]' : d.s ? '[data-s="' + CSS.escape(d.s) + '"]' : d.u ? cls + '[data-u="' + d.u + '"]' : null, i = d.u ? [...cards.querySelectorAll(cls)].indexOf(a) : -1;
    return () => { const n = document.activeElement; if (n && n !== document.body && n.isConnected) return; const l = i < 0 ? [] : cards.querySelectorAll(cls), b = (q && panel.querySelector(q)) || l[Math.min(i, l.length - 1)] || tabsEl.querySelector('[aria-pressed="true"]'); if (b) b.focus({ preventScroll: true }); };
  }
  function renderTabs() {
    const back = kbHold();
    if (P && P.noRv && tab === 'obytne') tab = 'auto';   // stanová lúka: karavany a obytné autá tam nesmú, záložka sa neukáže
    tabsEl.innerHTML = TABS.filter(([k]) => !(P && P.noRv && k === 'obytne')).map(([k, n]) => '<button type="button" data-t="' + k + '" aria-pressed="' + (k === tab) + '">' + (k === 'kit' ? onWord() : L(n)) + '</button>').join('');
    const subs = tab === 'kit' ? [] : [...new Set(CAT.filter((e) => e.tab === tab).map((e) => e.sub))];
    if (!subs.includes(sub)) sub = subs[0] || '';
    subsEl.innerHTML = subs.map((s) => '<button type="button" data-s="' + esc(s) + '" aria-pressed="' + (s === sub) + '">' + esc(L(s)) + '</button>').join(''); subsEl.hidden = subs.length < 2;
    renderCards(); refresh(); intoBar(tabsEl); intoBar(subsEl);   // až po refresh: dopĺňa do záložky počet vecí
    back();
  }
  function intoBar(bar) {                // vybraná záložka celá v lište, mimo stmaveného okraja (na telefóne bola „Na parcele“ odrezaná)
    const b = bar.querySelector('[aria-pressed="true"]'); if (!b || bar.scrollWidth <= bar.clientWidth + 1) return;
    const q = b.getBoundingClientRect(), r = bar.getBoundingClientRect(); if (q.left < r.left + 12) bar.scrollLeft += q.left - r.left - 12; else if (q.right > r.right - 28) bar.scrollLeft += q.right - r.right + 28;
  }
  /* koliesko myši posúva aj riadky, ktoré idú do strany (záložky, katalóg v úzkom okne); na konci riadka sa posúva stránka ako inde */
  [tabsEl, subsEl, cards].forEach((b) => b && b.addEventListener('wheel', (e) => {
    const most = b.scrollWidth - b.clientWidth; if (e.ctrlKey || most < 2 || b.scrollHeight > b.clientHeight + 1 || Math.abs(e.deltaY) <= Math.abs(e.deltaX)) return;
    const x = Math.max(0, Math.min(most, b.scrollLeft + e.deltaY * (e.deltaMode ? 30 : 1))); if (Math.abs(x - b.scrollLeft) < 1) return; b.scrollLeft = x; e.preventDefault();
  }, { passive: false }));
  function renderCards() {
    if (tab === 'kit') {
      const back = kbHold(); cards.className = 'c3r-cards kit';
      cards.innerHTML = items.length ? '<ul>' + items.map((it) => '<li class="' + (it.bad ? 'bad' : '') + (it === sel ? ' on' : '') + '"><button type="button" class="c3r-pick" data-u="' + it.uid + '"><img src="' + BASE + 't/' + it.e.id + '.webp" alt="" width="64" height="44"><span><b>' + esc(L(it.e.n)) + '</b><i>' + (it.bad ? esc(it.bad) : num(it.e.L) + ' × ' + num(it.e.W) + ' m') + '</i></span></button><button type="button" class="c3r-rm" data-u="' + it.uid + '" aria-label="' + esc(L('Odstrániť: {n}', { n: L(it.e.n) })) + '">' + ico('bin') + '</button></li>').join('') + '</ul>'
        : '<p class="c3r-empty">' + L(P && P.zone ? (P.noRv ? 'Miesto je zatiaľ prázdne. V záložkách vyššie vyberte, s čím prídete: auto, stan a všetko, čo si beriete.' : 'Miesto je zatiaľ prázdne. V záložkách vyššie vyberte, s čím prídete: auto, karavan, stan a všetko, čo si beriete.') : 'Parcela je zatiaľ prázdna. V záložkách vyššie vyberte auto, karavan, stan a všetko, čo si beriete.') + '</p>';
      back(); return;
    }
    cards.className = 'c3r-cards';
    const shown = CAT.filter((e) => e.tab === tab && (!sub || e.sub === sub)), cr = [...new Map(shown.filter((e) => e.src).map((e) => [e.src.a, e.src])).values()];
    cards.innerHTML = shown.map((e) => '<button type="button" class="c3r-card" data-id="' + e.id + '"><img src="' + BASE + 't/' + e.id + '.webp" alt="" loading="lazy" width="320" height="220"><b>' + esc(L(e.n)) + '</b><i>' + num(e.L) + ' × ' + num(e.W) + ' m</i><span class="c3r-add">' + ico('plus') + '</span></button>').join('')
      + (cr.length ? '<p class="c3r-src">' + L('3D modely podľa skutočných vozidiel:') + ' ' + cr.map((x) => '<a href="https://sketchfab.com/3d-models/' + x.u + '" target="_blank" rel="noopener">' + esc(x.a) + '</a>').join(', ') + ' (CC BY 4.0, ' + L('upravené') + ')</p>' : '');
    cards.scrollTop = 0; cards.scrollLeft = 0;
  }
  if (!EASY) tabsEl.addEventListener('click', (ev) => { const b = ev.target.closest('[data-t]'); if (!b) return; tab = b.dataset.t; renderTabs(); if (panel.classList.contains('shut')) fold(false); });
  if (!EASY) subsEl.addEventListener('click', (ev) => { const b = ev.target.closest('[data-s]'); if (!b) return; sub = b.dataset.s; renderTabs(); });
  let hitT = -1e9, hitK = '';   // dvojité ťuknutie: kôš zmaže len jednu vec (ďalšia sa medzitým posunie pod prst) a karta pridá len jednu; kto ich chce viac, ťuká ďalej
  cards.addEventListener('click', (ev) => {
    const c = ev.target.closest('.c3r-card'), rm = ev.target.closest('.c3r-rm'), pk = ev.target.closest('.c3r-pick');
    const k = rm ? 'kos' : c ? c.dataset.id : ''; if (k && ev.detail && k === hitK && (ev.detail % 2 === 0 || ev.timeStamp - hitT < 350)) return; hitK = k; hitT = ev.timeStamp;
    if (c && EASY) toggle(c.dataset.id);
    else if (c) { add(c.dataset.id); c.classList.remove('pop'); void c.offsetWidth; c.classList.add('pop'); }   // spätná väzba v tej istej snímke ako pridanie na parcelu
    else if (rm) { const it = items.find((x) => x.uid === +rm.dataset.u); if (it) { const n = it.e.n; removeItem(it); changed(); say(L('{n} odstránené.', { n: L(n) })); } }
    else if (pk) select(items.find((x) => x.uid === +pk.dataset.u));
  });
  /* vec sa pri posúvaní a otáčaní zastaví na hranici parcely aj s tým, čo je na ňu pripojené; prečnievať môže len tá, ktorá je väčšia než parcela */
  function keepIn(q) {
    const it = q.host || q, hw = P.w / 2, hh = P.h / 2; let ax = Infinity, bx = -Infinity, az = Infinity, bz = -Infinity; seat(it);
    items.forEach((c) => { if (c === it || c.host === it) poly(c).forEach((p) => { ax = Math.min(ax, p[0]); bx = Math.max(bx, p[0]); az = Math.min(az, p[1]); bz = Math.max(bz, p[1]); }); });
    if (bx - ax <= P.w) it.x += Math.max(0, -hw - ax) - Math.max(0, bx - hw); if (bz - az <= P.h) it.z += Math.max(0, -hh - az) - Math.max(0, bz - hh);
    seat(it); if (q !== it) seat(q);
  }
  function act(a) {
    if (a === 'undo') { if (undo) { rebuild(undo); undo = null; select(null); changed(); } return; }
    if (!sel) return; if (EASY && a === 'rotr' && sel.host) a = 'flip'; const q = { rot: sel.rot, side: sel.side, x: sel.x, z: sel.z, slide: sel.slide, os: sel.os }, it = sel;
    if (a === 'rotl' || a === 'rotr') {
      // otáča sa okolo miesta, kde vec stála pred prvým otočením (os): šikmo ju okraj parcely odsunie, otočená späť stojí presne tam, kde predtým. Posunutím vznikne nová os
      if (sel.host) return; const s = a === 'rotr' ? 1 : -1, KROK = Math.PI / 12, os = sel.os && Math.hypot(sel.x - sel.os.nx, sel.z - sel.os.nz) < 1e-6 ? sel.os : { x: sel.x, z: sel.z };
      const otoc = () => { sel.rot = Math.round((sel.rot + s * KROK) / KROK) * KROK; sel.x = os.x; sel.z = os.z; keepIn(sel); };   // po 15°, vždy v násobkoch voči parcele: rovno sa vec dá vrátiť presne
      otoc(); if (EASY) for (let i = 1; i < 12 && !validate(); i++) otoc();   // Recepcia: šikmo sa vec nezmestí, skúsi sa najbližší uhol, v ktorom áno
      sel.os = { x: os.x, z: os.z, nx: sel.x, nz: sel.z };
    }
    else if (a === 'flip') { sel.side = -sel.side; keepIn(sel); }
    else if (a === 'bin') { const e = sel.e; undo = EASY ? pack() : null; removeItem(sel); say(L('{n} odstránené.', { n: nameOf(e) })); }
    if (a === 'bin' && tool.contains(document.activeElement)) { const b = tabsEl.querySelector('[aria-pressed="true"]') || $('.c3r-done'); if (b) b.focus({ preventScroll: true }); }   // tlačidlá odstránenej veci zmiznú: klávesnica pokračuje v katalógu, nie od začiatku stránky
    if (EASY && a !== 'bin' && !validate()) { Object.assign(it, q); seat(it); items.filter((c) => c.host === it).forEach(seat); note(L('Na otočenie tu nie je miesto.')); }
    changed();
  }
  /* podržané tlačidlo otáčania opakuje kroky, kým ho človek nepustí */
  let drzT = 0, drzal = false; const pusti = () => { clearTimeout(drzT); if (drzal) setTimeout(() => { drzal = false; }, 80); };
  tool.addEventListener('pointerdown', (ev) => { const b = ev.target.closest('[data-a="rotl"], [data-a="rotr"]'); if (!b || ev.button > 0) return; clearTimeout(drzT); drzal = false; const dalej = () => { if (!active || !sel || sel.host) return; drzal = true; act(b.dataset.a); drzT = setTimeout(dalej, 130); }; drzT = setTimeout(dalej, 380); });
  ['pointerup', 'pointercancel', 'blur'].forEach((n) => window.addEventListener(n, pusti)); tool.addEventListener('pointerleave', pusti);
  tool.addEventListener('click', (ev) => { const b = ev.target.closest('[data-a]'); if (!b) return; if (drzal) { drzal = false; return; } act(b.dataset.a); });
  if (!EASY) $('.c3r-back').addEventListener('click', () => o.exit(false));
  $('.c3r-done').addEventListener('click', () => {
    if (!validate()) { const b = items.find((it) => it.bad); select(b); const t = P.zone ? L('Zostava sa na miesto {w} × {h} m celá nezmestí. Posuňte veci alebo niečo odstráňte, väčšie miesto dohodnete s recepciou.', { w: num(P.w), h: num(P.h) }) : L('Zostava sa na túto parcelu celá nezmestí. Posuňte veci, niečo odstráňte, alebo sa vráťte do kempu a skúste väčšiu parcelu.'); note(t); say(t); return; }
    o.exit(true);
  });
  /* gesto dvoma prstami, ktorého druhý prst leží na ovládači (main.js): rozrobené ťahanie veci alebo katalógu jedným prstom sa zruší */
  const letGo = (ev) => { if (drag && drag.it) giveUp(ev); }, dropGrip = () => { if (pg) { pg = null; pAt = performance.now(); psettle(0); } };
  const onKey = (ev) => {
    if (!active || document.querySelector('dialog[open]') || ev.ctrlKey || ev.metaKey || ev.altKey || /^(INPUT|SELECT|TEXTAREA)$/.test(ev.target.tagName || '')) return;
    if (ev.code === 'Escape' && sel) { select(null); ev.preventDefault(); ev.stopPropagation(); return; }
    if (!sel) return;
    const step = { ArrowLeft: [-0.1, 0], ArrowRight: [0.1, 0], ArrowUp: [0, -0.1], ArrowDown: [0, 0.1] }[ev.code];
    // šípky posúvajú vec aj z tlačidiel vybranej veci a z katalógu, z ktorého ju človek práve pridal (ovládanie len klávesnicou), z ostatných tlačidiel nie
    if (step && (!/^BUTTON$/.test(ev.target.tagName || '') || (ev.target.closest && ev.target.closest('.c3r-tool, .c3r-cards')))) { if (sel.host) sel.slide += step[0] || -step[1]; else { sel.x += step[0]; sel.z += step[1]; } keepIn(sel); changed(); ev.preventDefault(); }
    else if (ev.code === 'KeyR') { act(ev.shiftKey ? 'rotl' : 'rotr'); ev.preventDefault(); }
    else if (ev.code === 'Delete' || ev.code === 'Backspace') { act('bin'); ev.preventDefault(); }
  };
  window.addEventListener('keydown', onKey, true);

  /* ---------------- ukazovateľ: vec sa chytí a posúva po zemi; mimo vecí ostáva otáčanie pohľadu */
  function groundAt(ev) {
    const r = renderer.domElement.getBoundingClientRect(); ndc.set((ev.clientX - r.left) / r.width * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, camera); ground.constant = -G.position.y; return ray.ray.intersectPlane(ground, v3) ? v3.clone() : null;
  }
  /* malá vec (gril, bicykel) má na obraze pár milimetrov: chytí sa v okruhu 44 px od svojho stredu, aj keď je hneď vedľa nej stan alebo auto */
  function smallAt(ev) {
    const r = renderer.domElement.getBoundingClientRect(); let best = null, bd = 44;
    items.forEach((it) => {
      const b = it.e.box, h = Math.min(it.e.H || 1, 1.6), scr = (x, y, z) => { v3.set(x, y, z); it.obj.localToWorld(v3); v3.project(camera); return [r.left + (v3.x + 1) / 2 * r.width, r.top + (1 - v3.y) / 2 * r.height]; };
      it.obj.updateWorldMatrix(true, false); const q = [[b[0], b[1]], [b[2], b[1]], [b[2], b[3]], [b[0], b[3]]].flatMap(([x, z]) => [scr(x, 0, z), scr(x, h, z)]), X = q.map((p) => p[0]), Y = q.map((p) => p[1]);
      const x0 = Math.min(...X), x1 = Math.max(...X), y0 = Math.min(...Y), y1 = Math.max(...Y); if (Math.max(x1 - x0, y1 - y0) > 88) return;
      const d = Math.hypot((x0 + x1) / 2 - ev.clientX, (y0 + y1) / 2 - ev.clientY); if (d < bd) { bd = d; best = it; }
    });
    return best && [best, bd];
  }
  function itemAt(ev) {
    const near = (EASY || ev.pointerType === 'touch') && smallAt(ev); groundAt(ev);
    const hit = ray.intersectObjects(items.map((it) => it.model || it.ghost).filter(Boolean), true)[0]; if (near && (!hit || near[1] < 26)) return near[0];
    if (hit) { for (let q = hit.object; q; q = q.parent) if (q.userData.item) return q.userData.item; }
    const p = groundAt(ev); if (!p) return null;
    G.worldToLocal(p); const inQ = (pl) => { let c = false; for (let i = 0, j = pl.length - 1; i < pl.length; j = i++) { if ((pl[i][1] > p.z) !== (pl[j][1] > p.z) && p.x < (pl[j][0] - pl[i][0]) * (p.z - pl[i][1]) / (pl[j][1] - pl[i][1]) + pl[i][0]) c = !c; } return c; };
    return items.slice().reverse().find((it) => inQ(it.poly || poly(it))) || null;
  }
  /* druhý prst počas ťahania veci = priblíženie dvoma prstami, ktoré začalo na veci: vec sa vráti, kde bola, a prvý prst sa
     odovzdá ovládaniu pohľadu (jeho pointerdown zastavilo ťahanie, bez neho by pohľad videl len druhý prst ako ťah jedným prstom) */
  const back = (d) => { const it = d.it; if (!d.moved) return; if (it.host) it.slide = d.s0; else { it.x = d.x0; it.z = d.z0; } seat(it); o.shadows(); refresh(); };
  function giveUp(ev) {
    const d = drag; drag = null; back(d);
    try { stage.releasePointerCapture(d.id); } catch (e) { /* už uvoľnený */ }
    const r = new PointerEvent('pointerdown', { bubbles: true, cancelable: true, composed: true, pointerId: d.id, pointerType: ev.pointerType, isPrimary: true, button: 0, buttons: 1, clientX: d.lx, clientY: d.ly });
    r.c3relay = true; renderer.domElement.dispatchEvent(r);
  }
  stage.addEventListener('pointerdown', (ev) => {
    if (!active || ev.c3relay) return;
    if (!ev.isPrimary) { if (drag && drag.it) giveUp(ev); return; }
    if (ev.button > 0) return;
    const it = itemAt(ev);
    if (!it) { drag = { tap: true, x: ev.clientX, y: ev.clientY }; return; }           // ťuk do prázdna zruší výber, ťahanie otáča pohľad
    ev.stopPropagation(); ev.preventDefault();                                          // ovládanie kamery túto udalosť nedostane
    const p = groundAt(ev); if (!p) return;
    select(it); const frame = it.host ? it.host.obj : G; frame.worldToLocal(p);
    drag = { it, id: ev.pointerId, dx: (it.host ? it.obj.position.x : it.x) - p.x, dz: it.z - p.z, moved: false, x0: it.x, z0: it.z, s0: it.slide, lx: ev.clientX, ly: ev.clientY };
    try { stage.setPointerCapture(ev.pointerId); } catch (e) { /* starší prehliadač */ }
  }, true);
  stage.addEventListener('pointermove', (ev) => {
    if (!drag || !drag.it) { if (drag && Math.hypot(ev.clientX - drag.x, ev.clientY - drag.y) > 6) drag.tap = false; return; }
    if (ev.pointerId !== drag.id) return; if (ev.pointerType === 'mouse' && !ev.buttons) { up(ev); return; }   // pustenie myši sa stratilo (iné okno, vyskakovacie hlásenie): vec už za myšou nejde
    drag.lx = ev.clientX; drag.ly = ev.clientY;
    const p = groundAt(ev); if (!p) return;
    const it = drag.it, frame = it.host ? it.host.obj : G; frame.worldToLocal(p); drag.moved = true;
    if (it.host) { const he = it.host.e, cx = it.e.att === 'side' ? (he.Lb ? -(he.L - he.Lb) / 2 : -he.L * 0.1) : -he.L * 0.07; it.slide = (p.x + drag.dx - cx) * (it.e.att === 'side' ? it.side : 1); }
    else { it.x = Math.round((p.x + drag.dx) * 20) / 20; it.z = Math.round((p.z + drag.dz) * 20) / 20; }
    keepIn(it); o.shadows(); refresh();
  }, true);
  const up = (ev) => {
    if (!drag) return;
    if (drag.it) {                         // zrušený dotyk (gesto prevzal prehliadač alebo systém): vec sa vráti, nezostane tam, kam ju prst odtiahol
      if (ev.pointerId !== drag.id) return; if (ev.type === 'pointercancel') back(drag); else if (drag.moved && EASY && !validate()) { back(drag); note(L('Sem sa to nezmestí.')); } else if (drag.moved) { dirty = true; save(); }
    }
    else if (drag.tap && ev.type === 'pointerup') select(null);
    drag = null;
  };
  stage.addEventListener('pointerup', up, true); stage.addEventListener('pointercancel', up, true);

  /* ---------------- vstup a odchod */
  function decorate() {
    deco.children.forEach((c) => { c.geometry.dispose(); if (c.material.map) c.material.map.dispose(); c.material.dispose(); });   /* clear() mriežku a kóty predošlého vstupu len odpojí: zásobníky, textúry a materiály treba uvoľniť */
    deco.clear();
    const hw = P.w / 2, hh = P.h / 2, pos = [];
    for (let x = Math.ceil(-hw); x <= hw; x++) pos.push(x, 0, -hh, x, 0, hh);
    for (let z = Math.ceil(-hh); z <= hh; z++) pos.push(-hw, 0, z, hw, 0, z);
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    const grid = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.42, depthWrite: false })); grid.position.y = 0.02; grid.renderOrder = 3; deco.add(grid);
    if (EASY || typeof api.roomSize === 'function') { dimW = dimH = null; return; }
    dimW = textPlane(num(P.w) + ' m'); dimH = textPlane(num(P.h) + ' m'); deco.add(dimW, dimH); sideW = sideH = dimK = 0; dims();
  }
  /* kóty ležia pri tých dvoch hranách, ktoré sú bližšie ku kamere, čitateľne od nej a nad živým plotom (dĺžka bola schovaná v kríkoch medzi parcelami, iPhone 20. 12. 2026).
     Strana sa berie z osi „nahor“ kamery, takže platí aj pri pohľade zhora; pri šikmom natočení (do 0,2) ostáva, kde je. */
  let dimW = null, dimH = null, sideW = 0, sideH = 0, dimK = 0; const upv = new THREE.Vector3(), gq = new THREE.Quaternion();
  function dims() {
    if (!dimW || !P) return; const hw = P.w / 2, hh = P.h / 2;
    upv.set(0, 1, 0).applyQuaternion(camera.quaternion).applyQuaternion(G.getWorldQuaternion(gq).invert()); upv.y = 0; if (upv.lengthSq() < 1e-6) return; upv.normalize();
    const w = Math.abs(upv.z) > 0.2 || !sideW ? (upv.z <= 0 ? 1 : -1) : sideW, h = Math.abs(upv.x) > 0.2 || !sideH ? (upv.x >= 0 ? -1 : 1) : sideH;
    /* na telefóne mal štítok 8–14 px na výšku: zväčší sa tak, aby mal na obrazovke aspoň ~20 px (najviac 2,2×), a drží sa pri hrane parcely */
    const v = camera.view, full = v && v.enabled ? v.fullHeight : stage.clientHeight, ppm = full / (2 * Math.tan(camera.fov * Math.PI / 360) * Math.max(1, camera.position.distanceTo(G.position)));
    let k = Math.min(2.2, Math.max(1, 25 / (0.6 * ppm))); if (Math.abs(k - dimK) < 0.06 * k) k = dimK; const ch = k !== dimK, off = 0.25 + 0.3 * k; if (ch) { dimK = k; dimW.scale.setScalar(k); dimH.scale.setScalar(k); }
    if (ch || w !== sideW) { sideW = w; dimW.position.set(0, 0.04, w * (hh + off)); dimW.rotation.z = w > 0 ? 0 : Math.PI; }
    if (ch || h !== sideH) { sideH = h; dimH.position.set(h * (hw + off), 0.04, 0); dimH.rotation.z = h * Math.PI / 2; }
  }
  const under = (h) => (EASY || h < 421 ? 0 : 76);   // pás pre kartu vybranej veci pod parcelou (počítač), aby vec na prednom okraji nebola pod ňou
  function layout() {                    // obraz sa posunie mimo panela, aby parcela ostala v strede voľnej plochy
    if (!active) return;
    const w = stage.clientWidth, h = stage.clientHeight, r = panel.getBoundingClientRect(), wide = r.height > h * 0.7;
    camera.setViewOffset(w, h, wide ? -r.width / 2 : 0, wide ? under(h) / 2 : r.height / 2, w, h);
  }
  function free() {                      // voľná časť obrazu vedľa panela alebo nad ním (v css px) a výška celého obrazu
    const w = stage.clientWidth, h = stage.clientHeight, r = panel.getBoundingClientRect(), bar = EASY ? 0 : $('.c3r-bar').getBoundingClientRect().height, wide = r.height > h * 0.7;
    return { w: wide ? w - r.width : w, h: (wide ? h - under(h) : h - r.height) - bar, full: h };
  }
  function enter(u, raw) {
    panel.classList.remove('shut'); grip.setAttribute('aria-expanded', 'true'); cancelAnimationFrame(pRaf); pput(0);   // katalóg začína rozbalený
    if (P && (P.id !== u.id || EXT)) { items.slice().forEach((it) => { if (!it.host) removeItem(it); }); items = []; }   // EXT: na tej istej parcele môže byť v iný deň iná rezervácia
    const ang = (raw.ang || 0) * Math.PI / 180, fresh = !P || P.id !== u.id || EXT;
    P = { id: u.id, w: raw.w / CAMP.pxPerM, h: raw.h / CAMP.pxPerM, word: u.unit === 'zone' ? 'Plocha' : 'Parcela', r: u.r, zone: u.unit === 'zone',
      noRv: !!(raw.allow && !raw.allow.some((k) => k === 'obytne' || k === 'karavan')), rvMax: raw.rvMax || 0 };   // plocha bez čísla: izba je vzorové miesto na ploche (raw zo main.js)
    G.position.set(u.c[0], u.top + 0.004, u.c[1]); G.rotation.set(0, -ang, 0); G.updateMatrixWorld(true);
    // stromy, ktoré na parcele naozaj stoja (camp.json: trees a mladé stromčeky v shrubs): kmeň je prekážka
    trunks = trunksOf(CAMP, u.c, ang, P);
    active = true; ui.hidden = false; deco.visible = true; precitana = ''; decorate();
    if (fresh) { sel = null; load(); } if (EXT) dirty = false;
    if (EASY) { undo = null; renderEasy(); refresh(); hint(); layout(); o.shadows(); return P; }
    const want = (!items.length && typeof api.roomTab === 'function' && api.roomTab()) || ['auto'];   // prázdna parcela: katalóg začne tým, s čím hosť príde
    tab = items.length ? 'kit' : want[0]; sub = want[1] || ''; renderTabs(); hint(); layout(); o.shadows();
    return P;
  }
  function exit() { active = false; ui.hidden = true; deco.visible = false; sel = null; drag = null; camera.clearViewOffset(); items.forEach((it) => { it.line.material.opacity = 0; it.fill.visible = false; }); if (P) save(); }
  function clear() { items.slice().forEach((it) => { if (!it.host) removeItem(it); }); items = []; P = null; sel = null; }
  return { enter, exit, clear, layout, dims, free, add, act, letGo, dropGrip, select: (i) => select(items[i]), get active() { return active; },
    summary: () => items.map((it) => it.e.n), badCount: () => (P ? (validate(), items.filter((it) => it.bad).length) : 0),
    forget() { dirty = false; try { localStorage.removeItem(KEY); } catch (e) { /* bez úložiska nie je čo mazať */ } },   // nová rezervácia: zostava z predošlej sa neprenáša
    screenOf(i) { const it = items[i]; if (!it) return null; it.obj.updateWorldMatrix(true, false); const b = it.e.box, r = renderer.domElement.getBoundingClientRect();   // stred veci na obrazovke (skúšky)
      v3.set((b[0] + b[2]) / 2, 0.3, (b[1] + b[3]) / 2); it.obj.localToWorld(v3); v3.project(camera); return [r.left + (v3.x + 1) / 2 * r.width, r.top + (1 - v3.y) / 2 * r.height]; },
    state: () => ({ active, parcel: P && P.id, trunks: trunks.length, tab, sel: sel ? sel.e.id : null, items: items.map((it) => ({ id: it.e.id, x: it.x, z: it.z, rot: +it.rot.toFixed(3), bad: it.bad, host: it.host ? it.host.e.id : null, loaded: !!it.model })) }),
    destroy() { window.removeEventListener('keydown', onKey, true); ui.remove(); } };
}
