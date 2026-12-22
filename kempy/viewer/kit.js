/* Spoločné jadro zostavy na parcele: modely z katalógu a geometria rozloženia.
   Používa ho izba parcely (room.js: jedna zostava, ktorú si hosť skladá) aj zostavy v celom kempe (crowd.js: Recepcia vidí, s čím
   kto v zvolený deň stojí). Obe preto ukladajú veci rovnako a rovnako hodnotia, či sa zostava na parcelu zmestí.
   Parcela má vlastnú sústavu: počiatok v strede, x pozdĺž šírky, z pozdĺž dĺžky, jednotky metre.
   Vec = { e: položka katalógu, x, z, rot, host, slide, side, color }; pripojené veci (markíza a predstan na boku karavanu,
   strešný stan na aute) majú host = vozidlo a posúvajú sa len pozdĺž neho. */
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import RAW from './catalog.json';
import { L } from './t.js';

/* jednoduché ovládanie izby: štyri druhy vecí (prístrešky a výbava sú spolu „Doplnky“) */
export const CAT = RAW.map((e) => (e.tab === 'pristresok' || e.tab === 'vybava' ? Object.assign({}, e, { tab: 'doplnky' }) : e));
export const byCat = Object.fromEntries(CAT.map((e) => [e.id, e]));
/* staršie označenia áut (uložené zostavy, vymyslení hostia v Recepcii) -> najbližšie auto rovnakého druhu a veľkosti v dnešnom katalógu */
const ALIAS = { a4: 'passatb5', amarok: 'gladiator', arteon: 'bmw3gt', bclass: 'touran', berlingo: 'caddylife', bmw2at: 'touran', bmw3: 'passatb5', bmw3touring: 'a4avant', caddy: 'caddylife',
  california: 'marcopolo', camry: 'bmw3gt', captur: 'duster', cclass: 'model3', ceed: 'focus', ceedsw: 'octaviacombi', clio: 'p208', corollahb: 'focus', corollasedan: 'model3', corollats: 'a4avant',
  corsa: 'p208', dmax: 'hilux', f150: 'ram1500', focusestate: 'octaviacombi', golf: 'focus', golfvariant: 'octaviacombi', grandscenic: 'jogger', i20: 'fabia', i30: 'focus', kamiq: 'duster',
  kodiaq: 'tiguan', l200: 'hilux', leon: 'mazda3', mazda6: 'bmw3gt', megane: 'mazda3', musso: 'gladiator', navara: 'gladiator', octavia: 'octaviacombi', p308: 'mazda3', p308sw: 'octaviacombi',
  polo: 'fabia', qashqai: 'tucson', ranger: 'gladiator', rav4: 'tiguan', sandero: 'p208', scala: 'mazda3', smax: 'sharan', sorento: 'q7', sportage: 'tucson', sprintercity: 'transitbus',
  sprintertransfer: 'transitbus', superb: 'bmw3gt', superbcombi: 'passat', tourneoconnect: 'touran', transporter: 'vito', troc: 'duster', v60: 'passat', x5: 'q7', yaris: 'swift' };
for (const [a, b] of Object.entries(ALIAS)) if (!byCat[a] && byCat[b]) byCat[a] = byCat[b];
export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const LIGHT = (e) => e.tab === 'auto' || e.tab === 'obytne';   // vozidlá majú aj ľahký model (kempy/build-catalog-lod.js -> katalog/s)

/* ---------------- modely: skript kempy/katalog/m/<id>.js (ľahký: s/<id>.js) zavolá Camp3D.model(id, base64) */
const waiting = {}, raw = {}, full = {}, flat = {};
export function registerModel(id, b64) { if (waiting[id]) { waiting[id](b64); delete waiting[id]; } }
function fetchRaw(key, url) {
  if (!raw[key]) raw[key] = new Promise((res, rej) => {
    waiting[key] = res; const s = document.createElement('script'); s.src = url; s.onerror = () => { delete raw[key]; delete waiting[key]; rej(new Error('model ' + key)); }; document.head.appendChild(s);
  }).then((b64) => { const bin = atob(b64), u8 = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i); return new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(u8.buffer, ''); })
    .then((g) => g.scene);
  return raw[key];
}
const uv2 = (a) => { const f = new Float32Array(a.count * 2); for (let i = 0; i < a.count; i++) { f[i * 2] = a.getX(i); f[i * 2 + 1] = a.getY(i); } return new THREE.BufferAttribute(f, 2); };
const flt = (a) => { const f = new Float32Array(a.count * 3); for (let i = 0; i < a.count; i++) { f[i * 3] = a.getX(i); f[i * 3 + 1] = a.getY(i); f[i * 3 + 2] = a.getZ(i); } return new THREE.BufferAttribute(f, 3); };
const geoOf = (o, m) => {
  const s = o.geometry; if (!s.attributes.normal) s.computeVertexNormals();
  const g = new THREE.BufferGeometry(); g.setAttribute('position', flt(s.attributes.position)); g.setAttribute('normal', flt(s.attributes.normal));
  if (s.attributes.uv) g.setAttribute('uv', uv2(s.attributes.uv));             // skutočné modely (real.py) majú textúry
  if (s.attributes.color) g.setAttribute('color', flt(s.attributes.color));      // farby vrcholov (modely z Ducata ich majú); bez nich by vertexColors kreslil čiernu
  g.setIndex(s.index ? Array.from(s.index.array) : Array.from({ length: s.attributes.position.count }, (_, i) => i)); g.applyMatrix4(m); return g;
};
const matOf = (o) => (Array.isArray(o.material) ? o.material[0] : o.material);
function prepare(root) {              // desiatky malých sietí zlúčiť do jednej na materiál; rebrík strešného stanu ostáva samostatný (predlžuje sa podľa auta)
  root.updateMatrixWorld(true);
  const out = new THREE.Group(), byMat = new Map(), lad = root.getObjectByName('rebrik');
  const under = (o, p) => { for (let q = o; q; q = q.parent) if (q === p) return true; return false; };
  const ladGeo = new Map(), inv = lad ? lad.matrixWorld.clone().invert() : null;
  root.traverse((o) => {
    if (!o.isMesh) return;
    const mat = matOf(o); mat.side = THREE.DoubleSide;
    const tgt = lad && under(o, lad) ? ladGeo : byMat, m = tgt === ladGeo ? inv.clone().multiply(o.matrixWorld) : o.matrixWorld;
    if (!tgt.has(mat)) tgt.set(mat, []);
    tgt.get(mat).push(geoOf(o, m));
  });
  const put = (map, parent) => map.forEach((list, mat) => { if (list.some((x) => x.attributes.uv)) list.forEach((x) => { if (!x.attributes.uv) x.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(x.attributes.position.count * 2), 2)); });
    if (list.some((x) => x.attributes.color)) list.forEach((x) => { if (!x.attributes.color) x.setAttribute('color', new THREE.BufferAttribute(new Float32Array(x.attributes.position.count * 3).fill(1), 3)); }); else mat.vertexColors = false;
    const g = mergeGeometries(list, false); list.forEach((x) => x.dispose()); if (!g) return; const mesh = new THREE.Mesh(g, mat); mesh.castShadow = mesh.receiveShadow = true; parent.add(mesh); });
  put(byMat, out);
  if (lad) { const L = new THREE.Group(); L.name = 'rebrik'; lad.matrixWorld.decompose(L.position, L.quaternion, L.scale); put(ladGeo, L); out.add(L); }
  return out;
}
/* model pre pohľad na celý kemp: jedna sieť s farbami vo vrcholoch a zvlášť lak karosérie (prefarbuje sa); z diaľky sa sklo kreslí ako tmavá plocha */
let BODY = null;
const DARK = [0.012, 0.018, 0.024];
function prepareFlat(root) {
  let tex = false; root.traverse((o) => { if (o.isMesh && matOf(o).map) tex = true; });
  if (root.getObjectByName('rebrik') || tex) return prepare(root);   // ostávajú plné: strešný stan (rebrík sa predlžuje podľa auta, model je malý) a skutočné modely s textúrami
  root.updateMatrixWorld(true);
  const out = new THREE.Group(), body = [], paint = new Map();
  root.traverse((o) => {
    if (!o.isMesh) return;
    const mat = matOf(o), g = geoOf(o, o.matrixWorld);
    if (/^lak /.test(mat.name)) { if (!paint.has(mat.name)) { const pm = mat.clone(); pm.name = mat.name; pm.vertexColors = false; pm.side = THREE.DoubleSide; paint.set(mat.name, { pm, list: [] }); } paint.get(mat.name).list.push(g); return; }
    const n = g.attributes.position.count, c = new Float32Array(n * 3), vc = o.geometry.attributes.color, k = mat.color || { r: 1, g: 1, b: 1 }, op = mat.transparent ? clamp(mat.opacity, 0, 1) : 1;
    const em = mat.emissive ? Math.min(1, mat.emissiveIntensity == null ? 1 : mat.emissiveIntensity) * 0.6 : 0;
    for (let i = 0; i < n; i++) {
      const v = [(vc ? vc.getX(i) : 1) * k.r, (vc ? vc.getY(i) : 1) * k.g, (vc ? vc.getZ(i) : 1) * k.b];
      for (let j = 0; j < 3; j++) c[i * 3 + j] = Math.min(1, v[j] * op + DARK[j] * (1 - op) + (em ? [mat.emissive.r, mat.emissive.g, mat.emissive.b][j] * em : 0));
    }
    g.setAttribute('color', new THREE.BufferAttribute(c, 3)); body.push(g);
  });
  const add = (list, mat) => { const g = mergeGeometries(list, false); list.forEach((x) => x.dispose()); if (!g) return; const mesh = new THREE.Mesh(g, mat); mesh.castShadow = mesh.receiveShadow = true; out.add(mesh); };
  if (body.length) add(body, BODY = BODY || new THREE.MeshStandardMaterial({ name: 'telo', vertexColors: true, roughness: 0.62, metalness: 0.04, side: THREE.DoubleSide }));
  paint.forEach((p) => add(p.list, p.pm));
  return out;
}
export function fetchModel(id, base) {              // plný model (izba parcely)
  if (!full[id]) full[id] = fetchRaw(id, base + 'm/' + id + '.js').then(prepare).catch((e) => { delete full[id]; throw e; });
  return full[id];
}
export function fetchFlat(id, base) {               // model do pohľadu na celý kemp: vozidlá ľahké, ak ľahký model chýba, plný
  if (!flat[id]) {
    const e = byCat[id], whole = () => fetchRaw(id, base + 'm/' + id + '.js');
    flat[id] = (e && LIGHT(e) ? fetchRaw(id + '@s', base + 's/' + id + '.js').catch(whole) : whole()).then(prepareFlat).catch((er) => { delete flat[id]; throw er; });
  }
  return flat[id];
}

export const fetchBest = (id, base) => full[id] || fetchFlat(id, base);   // plný model, ak ho už izba parcely stiahla (rovnaká farba a detail ako v nej), inak ľahký

/* ---------------- geometria */
export function overlap(A, B) {       // dva konvexné štvoruholníky sa prekrývajú (oddeľovacia os)
  for (const P of [A, B]) for (let i = 0; i < P.length; i++) {
    const a = P[i], b = P[(i + 1) % P.length], nx = b[1] - a[1], nz = a[0] - b[0];
    let a0 = Infinity, a1 = -Infinity, b0 = Infinity, b1 = -Infinity;
    for (const p of A) { const d = p[0] * nx + p[1] * nz; a0 = Math.min(a0, d); a1 = Math.max(a1, d); }
    for (const p of B) { const d = p[0] * nx + p[1] * nz; b0 = Math.min(b0, d); b1 = Math.max(b1, d); }
    if (a1 <= b0 + 0.02 || b1 <= a0 + 0.02) return false;   // dotyk a 2 cm sa nepočítajú
  }
  return true;
}
export const corners = (e) => { const b = e.box; return [[b[0], b[1]], [b[2], b[1]], [b[2], b[3]], [b[0], b[3]]]; };
const turn = (a, b, ry) => { const c = Math.cos(ry), s = Math.sin(ry); return [a * c + b * s, -a * s + b * c]; };   // otočenie okolo zvislej osi ako rotation.y v three.js
/* poloha veci voči parcele (alebo voči hostiteľovi): posun, otočenie okolo zvislej osi a zvislá mierka */
export function seatOf(it) {
  const e = it.e;
  if (!it.host) return { x: it.x, y: 0, z: it.z, ry: -it.rot, sy: 1 };
  const he = it.host.e;
  if (e.att === 'side') {                // markíza a predstan: na boku obytnej časti, výška podľa vozidla
    const len = he.Lb || he.L * 0.72, cx = he.Lb ? -(he.L - he.Lb) / 2 : -he.L * 0.1, half = Math.max(0, len / 2 - e.L / 2 - 0.1);
    it.slide = clamp(it.slide || 0, -half, half);
    return { x: cx + it.slide * it.side, y: 0, z: it.side * he.W / 2, ry: it.side > 0 ? 0 : Math.PI, sy: (he.H - (e.cat === 'awning' ? 0.28 : 0.2)) / e.z0 };
  }
  const off = e.fx ? e.L / 4 : (e.cw > 1 ? e.W / 2 - e.cw / 2 : he.W / 2 - 0.3), half = Math.max(0, he.L * 0.18);   // strešný stan: pevná polovica na streche, vyklopená s rebríkom nad bokom auta
  it.slide = clamp(it.slide || 0, -half, half);
  return { x: -he.L * 0.07 + it.slide, y: he.H + 0.04, z: it.side * off, ry: (e.fx ? -Math.PI / 2 : 0) + (it.side > 0 ? 0 : Math.PI), sy: 1 };
}
export function seat(it) {             // to isté na objekte v scéne
  const ob = it.obj; if (!ob) return;
  const s = seatOf(it); ob.position.set(s.x, s.y, s.z); ob.rotation.set(0, s.ry, 0); ob.scale.set(1, s.sy, 1);
  if (it.host && it.e.att !== 'side') { const lad = ob.getObjectByName('rebrik'); if (lad) lad.scale.setScalar((it.host.e.H + 0.11) / 1.82); }
}
export function polyOf(it) {           // pôdorys veci v sústave parcely
  const s = seatOf(it); let pts = corners(it.e).map(([a, b]) => { const p = turn(a, b, s.ry); return [p[0] + s.x, p[1] + s.z]; });
  if (it.host) { const h = seatOf(it.host); pts = pts.map(([a, b]) => { const p = turn(a, b, h.ry); return [p[0] + h.x, p[1] + h.z]; }); }
  return pts;
}
export const cls = (it) => it.e.cls || 'solid';
const mix = (A, B) => (A === 'low' && B === 'cover') || (A === 'cover' && B === 'low');   // stôl pod markízou je v poriadku
export function clash(a, b) {
  if (a === b || a.host === b || b.host === a) return false;
  return !mix(cls(a), cls(b)) && overlap(a.poly, b.poly);
}
const outOf = (P, pl) => { const hw = P.w / 2 + 0.03, hh = P.h / 2 + 0.03; return pl.some((p) => Math.abs(p[0]) > hw || Math.abs(p[1]) > hh); };
/* K = { P: {w, h}, items, trunks }: parcela, veci na nej a kmene stromov, ktoré na nej stoja */
export function validate(K) {
  const { P, items, trunks } = K;
  items.forEach((it) => { it.poly = polyOf(it); });
  items.forEach((it) => {
    const out = outOf(P, it.poly), hit = items.find((b) => clash(it, b)), tree = !out && !hit && it.e.att !== 'roof' && trunks.some((t) => overlap(it.poly, t));
    it.bad = out ? L('Prečnieva cez hranicu parcely.') : hit ? L('Prekrýva sa: {n}.', { n: L(hit.e.n) }) : tree ? L('Na tomto mieste stojí strom.') : '';
  });
  return items.every((it) => !it.bad);
}
export function tryAt(K, it, x, z, rot) {
  it.x = x; it.z = z; it.rot = rot; seat(it); it.poly = polyOf(it);
  return !outOf(K.P, it.poly) && !K.items.some((b) => b !== it && (b.poly = b.poly || polyOf(b)) && clash(it, b)) && !K.trunks.some((t) => overlap(it.poly, t));
}
export function autoPlace(K, it) {     // jedna vec: prvé voľné miesto od rohu parcely; leží pozdĺž dlhšej strany, pravým bokom (dvere, markíza) dovnútra
  const P = K.P, long = P.h > P.w ? Math.PI / 2 : 0, cx = long ? P.w / 2 : -P.w / 2, cz = -P.h / 2; let best = null;
  K.items.forEach((b) => { if (b !== it) b.poly = polyOf(b); });
  for (const r of [long, long + Math.PI / 2]) for (let z = -P.h / 2 + 0.25; z <= P.h / 2 - 0.25; z += 0.25) for (let x = -P.w / 2 + 0.25; x <= P.w / 2 - 0.25; x += 0.25) {
    const d = Math.hypot(x - cx, z - cz) + (r === long ? 0 : 2.5); if (best && d >= best.d) continue;
    if (tryAt(K, it, x, z, r)) best = { x, z, r, d };
  }
  if (best) tryAt(K, it, best.x, best.z, best.r); else tryAt(K, it, 0, 0, long);
  return !!best;
}
/* doplnok (stôl, gril, bicykle, altánok) sa postaví vedľa hlavnej veci smerom do voľného stredu a k divákovi (eye: smer kamery v sústave parcely), nie do rohu:
   tam ho hosť hneď vidí. Okolo neho ostane 40 cm, ak je kde. Dnu do predstanu sa nestavia, nebolo by ho vidieť. */
export function placeNear(K, it, eye) {
  const P = K.P, e0 = it.e, size = (b) => (b.e.box[2] - b.e.box[0]) * (b.e.box[3] - b.e.box[1]); let main = null;
  K.items.forEach((b) => { if (b === it) return; b.poly = polyOf(b); if (!b.host && (!main || size(b) > size(main))) main = b; });
  const m = main ? [(main.poly[0][0] + main.poly[2][0]) / 2, (main.poly[0][1] + main.poly[2][1]) / 2] : [0, 0], q = eye ? 1.4 / (Math.hypot(eye[0], eye[1]) || 1) : 0;
  const tx = m[0] * 0.4 + (eye ? eye[0] * q : 0), tz = m[1] * 0.4 + (eye ? eye[1] * q : 0), tents = K.items.filter((b) => b !== it && b.e.cat === 'awningtent');
  const wide = e0.box[2] - e0.box[0] >= e0.box[3] - e0.box[1], flat = (!eye || Math.abs(eye[1]) >= Math.abs(eye[0])) === wide;   // flat: bez otočenia leží dlhšou stranou k divákovi (stôl má stoličky po bokoch, bicykel vidno z boku)
  for (const g of [0.4, 0]) {
    let best = null; const b = e0.box; it.e = g ? Object.assign({}, e0, { box: [b[0] - g, b[1] - g, b[2] + g, b[3] + g] }) : e0;
    for (const r of [0, Math.PI / 2]) for (let z = -P.h / 2 + 0.25; z <= P.h / 2 - 0.25; z += 0.25) for (let x = -P.w / 2 + 0.25; x <= P.w / 2 - 0.25; x += 0.25) {
      const d = Math.hypot(x - tx, z - tz) + (!r === flat ? 0 : 0.6); if (best && d >= best.d) continue;
      if (tryAt(K, it, x, z, r) && !tents.some((t) => overlap(it.poly, t.poly))) best = { x, z, r, d };
    }
    it.e = e0; if (best) { tryAt(K, it, best.x, best.z, best.r); return true; }
  }
  return false;
}
/* Celá zostava nanovo: vozidlo sa ukladá spolu s tým, čo je naň pripojené (markíza sa skúsi z oboch strán), od najväčšieho po najmenšie.
   Je to rozumné, nie najlepšie možné rozloženie: keď nevyjde, človek ho v izbe parcely ešte môže poskladať ručne. */
export function arrange(K, STEP = 0.25) {   // STEP: krok hľadania miesta v metroch; jemnejší nájde aj tesné rozloženie, len trvá dlhšie
  const { P, items, trunks } = K, hw = P.w / 2 + 0.03, hh = P.h / 2 + 0.03;
  const top = items.filter((it) => !it.host), kidsOf = (it) => items.filter((c) => c.host === it);
  const area = (it) => { const b = it.e.box; return (b[2] - b[0]) * (b[3] - b[1]); }, whole = (it) => kidsOf(it).reduce((s, c) => s + area(c), area(it));
  const long = P.h > P.w ? Math.PI / 2 : 0, cx = long ? P.w / 2 : -P.w / 2, cz = -P.h / 2, placed = [];
  let all = true;
  top.forEach((it) => { it.x = 99; it.z = 99; });
  top.slice().sort((a, b) => whole(b) - whole(a)).forEach((it) => {
    const kids = kidsOf(it), sides = kids.filter((c) => c.e.att === 'side'), group = [it].concat(kids); let best = null;
    for (const r of [long, long + Math.PI / 2]) for (const flip of sides.length ? [1, -1] : [1]) {
      it.x = 0; it.z = 0; it.rot = r; sides.forEach((c) => { c.side *= flip; });
      const at0 = group.map((q) => polyOf(q)); sides.forEach((c) => { c.side *= flip; });
      let ax = Infinity, bx = -Infinity, az = Infinity, bz = -Infinity;
      at0.forEach((pl) => pl.forEach((p) => { ax = Math.min(ax, p[0]); bx = Math.max(bx, p[0]); az = Math.min(az, p[1]); bz = Math.max(bz, p[1]); }));
      const pen = (r === long ? 0 : 2.5) + (flip < 0 ? 0.4 : 0), nx = Math.floor(P.w / STEP) - 1, nz = Math.floor(P.h / STEP) - 1;
      for (let j = 0; j < nz; j++) {
        const z = -P.h / 2 + STEP + j * STEP; if (az + z < -hh || bz + z > hh) continue;
        for (let i = 0; i < nx; i++) {
          const x = -P.w / 2 + STEP + i * STEP; if (ax + x < -hw || bx + x > hw) continue;
          const d = Math.hypot(x - cx, z - cz) + pen; if (best && d >= best.d) continue;
          let ok = true;
          for (let g = 0; g < group.length && ok; g++) {
            const q = group[g], pl = at0[g].map((p) => [p[0] + x, p[1] + z]), c = cls(q);
            if (q.e.att !== 'roof' && trunks.some((t) => overlap(pl, t))) ok = false;
            for (let k = 0; k < placed.length && ok; k++) if (!mix(c, cls(placed[k])) && overlap(pl, placed[k].poly)) ok = false;
          }
          if (ok) best = { x, z, r, flip, d };
        }
      }
    }
    if (best) { it.x = best.x; it.z = best.z; it.rot = best.r; sides.forEach((c) => { c.side *= best.flip; }); } else { it.x = 0; it.z = 0; it.rot = long; all = false; }
    group.forEach((q) => { seat(q); q.poly = polyOf(q); placed.push(q); });
  });
  return all;
}
/* kmene stromov, ktoré na parcele naozaj stoja (camp.json: trees a mladé stromčeky v shrubs), v sústave parcely so stredom c a natočením ang (radiány) */
export function trunksOf(CAMP, c, ang, P) {
  const out = [];
  (CAMP.trees || []).concat((CAMP.shrubs || []).filter((s) => s[2] >= 6)).forEach((t) => {
    const p = turn((t[0] - CAMP.origin[0]) / CAMP.pxPerM - c[0], (t[1] - CAMP.origin[1]) / CAMP.pxPerM - c[1], ang), k = t.length > 3 ? 0.3 : 0.2;
    if (Math.abs(p[0]) < P.w / 2 - 0.1 && Math.abs(p[1]) < P.h / 2 - 0.1) out.push([[p[0] - k, p[1] - k], [p[0] + k, p[1] - k], [p[0] + k, p[1] + k], [p[0] - k, p[1] + k]]);
  });
  return out;
}
/* zostava z uloženého tvaru { items: [{ id, x, z, rot, host, slide, side, color }] } na veci jadra (bez objektov v scéne) */
export function itemsOf(layout) {
  const src = (layout && Array.isArray(layout.items) ? layout.items : []).map((s) => s || {});
  const made = src.map((s) => { const e = byCat[s.id]; return e && !(s.host >= 0) ? { e, x: +s.x || 0, z: +s.z || 0, rot: +s.rot || 0, host: null, slide: 0, side: 1, color: s.color || e.paint || null, bad: '' } : null; });
  src.forEach((s, i) => { const e = byCat[s.id], h = s.host >= 0 ? made[s.host] : null; if (e && h && !h.host) made[i] = { e, x: 0, z: 0, rot: 0, host: h, slide: +s.slide || 0, side: s.side === -1 ? -1 : 1, color: null, bad: '' }; });
  return made.filter(Boolean);
}
