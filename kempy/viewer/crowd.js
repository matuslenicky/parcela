/* Zostavy v celom kempe: na každom obsadenom mieste stojí to, s čím hosť príde (auto, karavan, stan, markíza, stôl…).
   Stránka dá zoznam api.kits() -> [{ key, unit, slot, layout, mid }] pre zvolený deň (kalendár v aplikácii Recepcia); layout má rovnaký
   tvar ako zostava z izby parcely. Parcela = jedna zostava. Na voľnej ploche (unit: zone) stoja posádky vedľa seba: každá zostava
   sa poukladá do najmenšieho obdĺžnika, do ktorého sa zmestí (najviac 7 × 7 m, plocha je „max. 50 m²“ na posádku), zmeria sa jej pôdorys a pôdorysy sa s odstupom ukladajú
   do obrysu plochy po riadkoch, v poradí slot. Keď sa všetky nezmestia, odstup sa zmenší (plná plocha vyzerá natlačene, ako naozaj);
   čo sa nezmestí ani tak, sa nekreslí (state().out).
   Zostava uložená pre inú parcelu alebo bez polôh sa poukladá sama (kit.js: arrange), rovnako ako v izbe parcely.
   fit(unit, layout) vráti, či sa zostava na miesto zmestí: Recepcia tak vie hosťovi vopred napísať, alebo ponúknuť vhodnejšie miesto. */
import * as THREE from 'three';
import { byCat, fetchFlat, fetchBest, seat, arrange, validate, trunksOf, itemsOf, cls, placeNear } from './kit.js';

const CELL = 7, PADS = [1, 0.6, 0.3, 0.1], STEP = 0.5;     // štvorec posádky na voľnej ploche, odstup okolo zostavy (od voľného po tesný) a krok hľadania miesta (m)
const inPoly = (x, z, poly) => { let c = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const [xi, zi] = poly[i], [xj, zj] = poly[j]; if ((zi > z) !== (zj > z) && x < (xj - xi) * (z - zi) / (zj - zi) + xi) c = !c; } return c; };

export function createCrowd(o) {
  const { scene, CAMP, api, byId, shadows } = o, S = CAMP.pxPerM;
  const BASE = (api && api.catalogBase) || CAMP.catalogBase || '../katalog/';
  const root = new THREE.Group(); root.name = 'zostavy'; scene.add(root);
  const live = new Map(), plots = {}, memo = new Map(), feet = new Map(), packs = new Map(), cells = new Map();
  const TREES = (CAMP.trees || []).concat((CAMP.shrubs || []).filter((s) => s[2] >= 6)).map((t) => [(t[0] - CAMP.origin[0]) / S, (t[1] - CAMP.origin[1]) / S]);
  const SQUARE = { id: null, key: 'stvorec', zone: true, c: [0, 0], ang: 0, top: 0, w: CELL, h: CELL, trunks: [], shape: 'stvorec' };   // id null: zostava na ploche sa vždy ukladá sama
  let hidden = null, kickT = 0, out = [];
  const kick = () => { clearTimeout(kickT); kickT = setTimeout(shadows, 90); };   // tiene sa prepočítajú až po dávke modelov

  /* miesto pre jednu zostavu: stred, natočenie a rozmery v metroch, kmene stromov v jeho sústave */
  function plotOf(unit) {
    const u = byId[unit]; if (!u || u.unit === 'cabin') return null;
    if (u.unit === 'zone') return SQUARE;
    if (plots[unit]) return plots[unit];
    const raw = CAMP.parcels.find((p) => p.id === unit); if (!raw) return null;   // chatka, ubytovňa (CAMP.lodges): budova, nie parcela
    const ang = (raw.ang || 0) * Math.PI / 180;
    const P = { id: unit, key: unit, zone: false, c: u.c, ang, top: u.top, w: raw.w / S, h: raw.h / S };
    P.trunks = trunksOf(CAMP, u.c, ang, P);
    P.shape = P.w.toFixed(2) + 'x' + P.h.toFixed(2) + ':' + P.trunks.map((t) => t[0][0].toFixed(1) + ',' + t[0][1].toFixed(1)).join(';');   // rovnaké parcely bez stromov dajú rovnaký výsledok
    return plots[unit] = P;
  }
  /* vzorové miesto na ploche bez čísla, na ktorom si hosť v izbe veci poukladal (main.js: roomRaw): na zábere stoja presne tak isto */
  function sample(unit) {
    const u = byId[unit], raw = CAMP.parcels.find((p) => p.id === unit) || {}, al = (CAMP.types[raw.t] || {}).allow, P = { id: unit, key: unit + '@izba', zone: true, c: u.c, ang: 0, top: u.top, w: al ? 7 : 5.5, h: al ? 7 : 9 };
    P.trunks = trunksOf(CAMP, u.c, 0, P); P.shape = P.key; return P;
  }
  const sigOf = (l) => (l.parcel || '') + '|' + (l.items || []).map((s) => [s.id, s.x, s.z, s.rot, s.host, s.slide, s.side, s.color].join(',')).join(';');
  /* rozloženie zostavy na mieste: uložené polohy, ak patria tejto parcele, inak sa poukladá sama */
  function solve(P, layout) {
    const items = itemsOf(layout), K = { P, items, trunks: P.trunks }, auto = !(P.id && layout.parcel === P.id);
    if (auto) arrange(K);
    const ok = validate(K);
    return { ok, auto, items };
  }
  /* miesto posádky na voľnej ploche: najmenší obdĺžnik, do ktorého sa zostava poukladá bez výhrad. Vo štvorci 7 × 7 m by sa veci
     rozložili do celej šírky a posádka by zabrala 50 m², aj keď má len obytné auto a stôl. */
  const SIZES = []; for (let w = 2.5; w <= CELL; w += 0.5) for (let h = 2.5; h <= CELL; h += 0.5) SIZES.push([w, h]);
  SIZES.sort((a, b) => a[0] * a[1] - b[0] * b[1] || Math.abs(a[0] - a[1]) - Math.abs(b[0] - b[1]));
  function cellOf(layout) {
    const key = sigOf(layout); if (cells.has(key)) return cells.get(key);
    let best = SQUARE;
    for (const [w, h] of SIZES) { const P = Object.assign({}, SQUARE, { w, h, shape: 'bunka' + w + 'x' + h }); if (solve(P, layout).ok) { best = P; break; } }
    if (cells.size > 4000) cells.clear();
    cells.set(key, best); return best;
  }
  /* pôdorys zostavy poukladanej na svojom mieste: obdĺžnik okolo všetkých vecí v sústave miesta */
  function footOf(layout) {
    const key = sigOf(layout); if (feet.has(key)) return feet.get(key);
    const r = solve(cellOf(layout), layout); let ax = Infinity, bx = -Infinity, az = Infinity, bz = -Infinity;
    r.items.forEach((it) => it.poly.forEach((p) => { ax = Math.min(ax, p[0]); bx = Math.max(bx, p[0]); az = Math.min(az, p[1]); bz = Math.max(bz, p[1]); }));
    const f = r.items.length ? { ax, bx, az, bz, ok: r.ok } : { ax: -1, bx: 1, az: -1, bz: 1, ok: true };
    if (feet.size > 4000) feet.clear();
    feet.set(key, f); return f;
  }
  function fit(unit, layout) {
    const P = plotOf(unit); if (!P || !layout || !Array.isArray(layout.items)) return null;
    const auto = !(P.id && layout.parcel === P.id), key = (auto ? P.shape : P.key) + '=' + sigOf(layout);
    if (memo.has(key)) return memo.get(key);
    const r = solve(P, layout), used = r.items.filter((it) => !it.host && cls(it) !== 'cover').reduce((s, it) => s + (it.e.box[2] - it.e.box[0]) * (it.e.box[3] - it.e.box[1]), 0);
    const res = { ok: r.ok, auto: r.auto, count: r.items.length, used: Math.round(used * 10) / 10, area: Math.round(P.w * P.h * 10) / 10, w: P.w, h: P.h, trees: P.trunks.length, bad: r.items.filter((it) => it.bad).map((it) => ({ id: it.e.id, n: it.e.n, why: it.bad })) };
    if (P.zone) { const f = footOf(layout); res.foot = Math.round((f.bx - f.ax + 2 * PADS[0]) * (f.bz - f.az + 2 * PADS[0])); }   // koľko miesta posádka na ploche zaberie aj s odstupom
    if (memo.size > 4000) memo.clear();
    memo.set(key, res); return res;
  }
  /* posádky jednej plochy: kam ktorá zostava príde. Vráti { kľúč: miesto }; komu miesto nevyšlo, v ňom chýba. */
  function pack(unit, crews) {
    const u = byId[unit], sig = unit + '>' + crews.map((k) => k.key + (k.mid ? '*' : '') + '=' + sigOf(k.layout)).join('>');
    if (packs.has(sig)) return packs.get(sig);
    let res = {};
    for (const pad of PADS) { res = packWith(u, unit, crews, pad); if (Object.keys(res).length === crews.length) break; }
    if (packs.size > 400) packs.clear();
    packs.set(sig, res); return res;
  }
  function packWith(u, unit, crews, PAD) {
    const xs = u.pts.map((p) => p[0]), zs = u.pts.map((p) => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), z0 = Math.min(...zs), z1 = Math.max(...zs), taken = [], res = {};
    const free = (x, z, w, h) => {
      for (const t of taken) if (x < t[0] + t[2] && t[0] < x + w && z < t[1] + t[3] && t[1] < z + h) return false;
      for (const d of [[0, 0], [1, 0], [1, 1], [0, 1], [0.5, 0], [1, 0.5], [0.5, 1], [0, 0.5], [0.5, 0.5]]) if (!inPoly(x + d[0] * w, z + d[1] * h, u.pts)) return false;
      return !TREES.some((t) => t[0] > x && t[0] < x + w && t[1] > z && t[1] < z + h);
    };
    crews.forEach((k) => {
      const f = footOf(k.layout), w = f.bx - f.ax + 2 * PAD, h = f.bz - f.az + 2 * PAD, wide = x1 - x0 >= z1 - z0;
      let at = null, best = Infinity;
      for (let z = z0; z <= z1 && (!at || k.mid); z += STEP) for (let x = x0; x <= x1 && (!at || k.mid); x += STEP) {
        for (const turned of (w >= h) === wide ? [0, 1] : [1, 0]) {   // dlhšou stranou pozdĺž plochy, až potom naprieč
          const W = turned ? h : w, H = turned ? w : h;
          const far = k.mid ? Math.hypot(x + W / 2 - u.c[0], z + H / 2 - u.c[1]) : 0; if (far >= best) continue;   // mid: jedna posádka na stránke pre hostí stojí v strede plochy, nie v rohu
          if (x + W <= x1 + 0.01 && z + H <= z1 + 0.01 && free(x, z, W, H)) { at = [x, z, W, H, turned]; if (k.mid) best = far; break; }
        }
      }
      if (!at) return;
      taken.push(at);
      const c = at[4] ? [at[0] + PAD + f.bz, at[1] + PAD - f.ax] : [at[0] + PAD - f.ax, at[1] + PAD - f.az], ang = at[4] ? Math.PI / 2 : 0;   // otočenie o štvrť kruhu: x' = -z, z' = x
      res[k.key] = Object.assign({}, cellOf(k.layout), { key: unit + '@' + c[0].toFixed(2) + ',' + c[1].toFixed(2) + ',' + at[4], c, ang, top: u.top });
    });
    return res;
  }

  function make(k, P, sig) {
    const G = new THREE.Group(); G.position.set(P.c[0], P.top + 0.004, P.c[1]); G.rotation.set(0, -P.ang, 0);
    const r = solve(P, k.layout), en = { sig, unit: k.unit, G, items: r.items, ok: r.ok, dead: false, mats: [], loaded: 0 };
    r.items.forEach((it) => { it.obj = new THREE.Group(); });
    r.items.forEach((it) => { (it.host ? it.host.obj : G).add(it.obj); seat(it); });
    r.items.forEach((it) => (k.mid ? fetchBest : fetchFlat)(it.e.id, BASE).then((tpl) => {   // mid: jediná zostava na stránke pre hostí
      if (en.dead) return;
      const m = tpl.clone(true);
      if (it.color) m.traverse((q) => { if (q.isMesh && /^lak /.test(q.material.name)) { q.material = q.material.clone(); q.material.color.set(it.color); en.mats.push(q.material); } });
      it.obj.add(m); seat(it); en.loaded++; kick();
    }).catch(() => { /* model sa nenačítal: vec na parcele chýba, zoznam v karte miesta ostáva úplný */ }));
    G.visible = hidden !== k.unit; root.add(G);
    return en;
  }
  function drop(en) { en.dead = true; root.remove(en.G); en.mats.forEach((m) => m.dispose()); }
  function sync(list) {
    const seen = new Set(), zones = {}, todo = []; let changed = false;
    (list || []).forEach((k) => {
      if (!k || !k.layout || !Array.isArray(k.layout.items) || !k.layout.items.length) return;
      const u = byId[k.unit]; if (!u || u.unit === 'cabin') return;
      const q = { key: String(k.key || k.unit), unit: k.unit, slot: k.slot | 0, layout: k.layout, mid: !!k.mid };
      if (u.unit === 'zone' && !(q.mid && q.layout.parcel === k.unit)) (zones[k.unit] = zones[k.unit] || []).push(q); else todo.push([q, u.unit === 'zone' ? sample(k.unit) : plotOf(k.unit)]);
    });
    out = [];
    Object.keys(zones).forEach((unit) => {
      const crews = zones[unit].sort((a, b) => a.slot - b.slot || (a.key < b.key ? -1 : 1)), at = pack(unit, crews);
      crews.forEach((q) => { if (at[q.key]) todo.push([q, at[q.key]]); else out.push(q.key); });
    });
    todo.forEach(([q, P]) => {
      const sig = P.key + '|' + sigOf(q.layout), cur = live.get(q.key);
      seen.add(q.key);
      if (cur && cur.sig === sig) return;
      if (cur) drop(cur);
      live.set(q.key, make(q, P, sig)); changed = true;
    });
    live.forEach((en, key) => { if (!seen.has(key)) { drop(en); live.delete(key); changed = true; } });
    if (changed) kick();
  }
  /* ukážka pri mieste (stránka pre hostí): vedľa zostavy hosťa sa na chvíľu postaví ďalšia vec, najprv priesvitná, potom naplno; do zostavy nepatrí.
     Vráti Promise: { at: bod nad vecou, foot: jej stred na zemi } alebo null, keď sa vedľa zostavy nezmestí alebo sa model nenačíta. calm = bez prelínania. */
  let demo = null;
  function tease(unit, id, eye, calm) {
    untease(true); const u = byId[unit], e = byCat[id], own = [...live.values()].find((en) => en.unit === unit); if (!u || !e || !own) return Promise.resolve(null);
    const G = new THREE.Group(); G.position.copy(own.G.position); G.rotation.copy(own.G.rotation); G.updateMatrixWorld(true);
    const at = plotOf(unit), w = at === SQUARE ? CELL + 4 : at.w, P = Object.assign({}, at, { w, h: at === SQUARE ? w : at.h });   // plocha bez čísla: voľno okolo posádky
    const trunks = at === SQUARE ? trunksOf(CAMP, [G.position.x, G.position.z], -G.rotation.y, P) : at.trunks, q = G.worldToLocal(eye.clone());
    const it = { e, x: 0, z: 0, rot: 0, host: null, slide: 0, side: 1, color: null, bad: '', obj: new THREE.Group() };
    if (!placeNear({ P, items: own.items.concat(it), trunks }, it, [q.x, q.z])) return Promise.resolve(null);
    const d = demo = { G, mats: [], kill: 0 }; G.add(it.obj); seat(it);
    return fetchBest(id, BASE).then((tpl) => {
      if (demo !== d) return null; const m = tpl.clone(true);
      m.traverse((o2) => { if (o2.isMesh) { o2.material = o2.material.clone(); o2.material.transparent = true; o2.castShadow = false; d.mats.push([o2.material, o2.material.opacity]); } });
      const full = () => { m.traverse((o2) => { if (o2.isMesh) o2.castShadow = true; }); d.mats.forEach(([a, op]) => { a.opacity = op; a.transparent = op < 1; a.needsUpdate = true; }); kick(); };
      it.obj.add(m); root.add(G); const t0 = performance.now(); d.at = 0;
      const run = (now) => {                // 0,45 s nábeh na polovicu, 0,7 s stojí priesvitná, 0,5 s dobehne naplno; pri konci sa za 0,3 s rozplynie
        if (demo !== d) return; const t = now - t0, k = d.end ? d.from * Math.max(0, 1 - (now - d.end) / 300) : t < 450 ? t / 450 * 0.5 : t < 1150 ? 0.5 : t < 1650 ? 0.5 + (t - 1150) / 1000 : 1;
        d.at = k; if (d.end && !k) { untease(true); return; } if (k === 1 && !d.end) { full(); return; }
        d.mats.forEach(([a, op]) => { a.opacity = op * k; }); requestAnimationFrame(run);
      };
      d.run = run; if (calm) { d.at = 1; full(); } else run(t0);
      const b = e.box; const w = (y) => G.localToWorld(new THREE.Vector3(it.x + (b[0] + b[2]) / 2, y, it.z + (b[1] + b[3]) / 2)).toArray(); return { at: w((e.H || 1) + 0.25), foot: w(0) };
    }).catch(() => null);
  }
  function untease(now) {                // koniec ukážky: vec sa rozplynie, now = hneď
    const d = demo; if (!d) return; if (!now && d.at && d.run) { if (d.end) return; d.from = d.at; d.end = performance.now(); d.mats.forEach(([a]) => { a.transparent = true; a.needsUpdate = true; }); d.G.traverse((q) => { q.castShadow = false; }); kick(); d.run(d.end); return; }
    demo = null; root.remove(d.G); d.mats.forEach(([a]) => a.dispose()); kick();
  }
  function hide(unit) {                  // v izbe parcely kreslí zostavu room.js (plné modely, dá sa upravovať)
    hidden = unit || null; live.forEach((en) => { en.G.visible = en.unit !== hidden; }); kick();
  }
  return { sync, hide, fit, tease, untease, count: () => live.size, has: (unit) => { for (const en of live.values()) if (en.unit === unit) return true; return false; },
    state: () => { let items = 0, loaded = 0; const bad = []; live.forEach((en, key) => { items += en.items.length; loaded += en.loaded; if (!en.ok) bad.push(key); }); return { kits: live.size, items, loaded, bad, out: out.slice() }; },
    dispose() { clearTimeout(kickT); untease(true); live.forEach(drop); live.clear(); scene.remove(root); } };
}
