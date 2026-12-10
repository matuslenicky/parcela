/* Potok v skutočnom koryte: zem z Blendera je rovná doska, preto sa nad korytom nekreslí (šablóna, stencil)
   a pod ňou leží zahĺbené koryto so svahmi, štrkovým dnom a priesvitnou hladinou, ktorá plynie po prúde
   (body potoka v camp.json idú v smere toku). Bez potoka v camp.json sa nič nemení. */
import * as THREE from 'three';
import { apply, REAL } from './photo.js';

const TOP = 0.03, WATER = -0.4, MASK = 0.06, BANK = 0.9;   // okraj koryta = zem, hladina 40 cm pod zemou, šablóna nad všetkými plochami zeme, šírka svahu
let flows = [];

function rng(s) { return () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; }; }
/* vlnky pretiahnuté po prúde (os u): výšková mapa z pretiahnutých škvŕn -> normálová mapa */
function rippleNormal(seed, stretch) {
  const N = 256, c = document.createElement('canvas'); c.width = c.height = N; const g = c.getContext('2d'), r = rng(seed);
  g.fillStyle = '#808080'; g.fillRect(0, 0, N, N);
  for (let i = 0; i < 420; i++) {
    const x = r() * N, y = r() * N, rad = 4 + r() * 10, v = r() > 0.5 ? 255 : 0;
    for (const dx of [-N, 0, N]) for (const dy of [-N, 0, N]) {
      g.save(); g.translate(x + dx, y + dy); g.scale(stretch, 1);
      const gr = g.createRadialGradient(0, 0, 0, 0, 0, rad); gr.addColorStop(0, 'rgba(' + v + ',' + v + ',' + v + ',0.2)'); gr.addColorStop(1, 'rgba(' + v + ',' + v + ',' + v + ',0)');
      g.fillStyle = gr; g.fillRect(-rad, -rad, rad * 2, rad * 2); g.restore();
    }
  }
  const h = g.getImageData(0, 0, N, N), o = g.createImageData(N, N), H = (x, y) => h.data[(((y + N) % N) * N + ((x + N) % N)) * 4] / 255;
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const dx = (H(x + 1, y) - H(x - 1, y)) * 3, dy = (H(x, y + 1) - H(x, y - 1)) * 3, l = Math.hypot(dx, dy, 1), i = (y * N + x) * 4;
    o.data[i] = (-dx / l * 0.5 + 0.5) * 255; o.data[i + 1] = (-dy / l * 0.5 + 0.5) * 255; o.data[i + 2] = (1 / l * 0.5 + 0.5) * 255; o.data[i + 3] = 255;
  }
  g.putImageData(o, 0, 0); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t;
}
/* hladina: v = 0..1 naprieč. Svetlé pásiky prúdu v strede a rozbitá pena pri brehoch, sivá okolo 200: z diaľky je vidno, že voda tečie */
function streakMap() {
  const W = 512, Hh = 128, c = document.createElement('canvas'); c.width = W; c.height = Hh; const g = c.getContext('2d'), r = rng(77);
  g.fillStyle = 'rgb(200,200,200)'; g.fillRect(0, 0, W, Hh);
  const streak = (x, y, l, th, a) => { for (const dx of [-W, 0, W]) { const gr = g.createLinearGradient(x + dx, 0, x + dx + l, 0); gr.addColorStop(0, 'rgba(255,255,255,0)'); gr.addColorStop(0.5, 'rgba(255,255,255,' + a + ')'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(x + dx, y, l, th); } };
  for (let i = 0; i < 90; i++) streak(r() * W, 14 + r() * (Hh - 28), 40 + r() * 150, 1 + r() * 2.5, 0.3 + r() * 0.45);
  for (let i = 0; i < 260; i++) { const top = r() < 0.5, d = Math.pow(r(), 2) * 18; streak(r() * W, top ? d : Hh - 2 - d, 8 + r() * 40, 1 + r() * 2.5, 0.35 + r() * 0.45); }   // pena pri brehoch
  const t = new THREE.CanvasTexture(c); t.wrapS = THREE.RepeatWrapping; t.wrapT = THREE.ClampToEdgeWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}

/* pás pozdĺž osi: profile = [[odsadenie od osi, výška, farba?]], vracia geometriu s u = dĺžka po prúde, v = dĺžka naprieč */
function ribbon(samples, profile, uScale, vScale, colors, vOff = 0) {
  const pos = [], uv = [], col = [], idx = [], n = profile.length;
  const across = [0]; for (let k = 1; k < n; k++) across.push(across[k - 1] + Math.hypot(profile[k][0] - profile[k - 1][0], profile[k][1] - profile[k - 1][1]));
  samples.forEach((s, i) => {
    profile.forEach((p, k) => {
      pos.push(s.x + s.nx * p[0], p[1], s.z + s.nz * p[0]); uv.push(s.len / uScale, (vScale ? (p[0] + vOff) / vScale : across[k] / REAL.strk));
      if (colors) { const c = colors[p[2]]; col.push(c.r, c.g, c.b); }
    });
    if (i) for (let k = 0; k < n - 1; k++) { const a = (i - 1) * n + k, b = i * n + k; idx.push(a, b, a + 1, a + 1, b, b + 1); }
  });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  if (colors) g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setIndex(idx); g.computeVertexNormals(); return g;
}

/* kamienky na dne: sploštené mnohosteny rôznej veľkosti a farby, výška podľa profilu koryta */
function pebbles(samples, profile, half, count, seed) {
  const r = rng(seed || 1), geo = new THREE.IcosahedronGeometry(1, 1), mat = new THREE.MeshStandardMaterial({ roughness: 0.8 });
  const m = new THREE.InstancedMesh(geo, mat, count), o = new THREE.Object3D(), c = new THREE.Color(), cols = ['#6d675a', '#857c69', '#585449', '#7d6f58', '#968b74', '#5e5a4c', '#8a7a5c'];
  const P = profile.slice().sort((a, b) => a[0] - b[0]), yAt = (d) => { for (let k = 1; k < P.length; k++) if (d <= P[k][0]) { const t = (d - P[k - 1][0]) / (P[k][0] - P[k - 1][0]); return P[k - 1][1] + t * (P[k][1] - P[k - 1][1]); } return P[P.length - 1][1]; };
  for (let i = 0; i < count; i++) {
    const s = samples[Math.floor(r() * samples.length)], d = (r() * 2 - 1) * half * 0.66, sz = 0.03 + Math.pow(r(), 2.6) * 0.16;
    o.position.set(s.x + s.nx * d, yAt(d) + sz * 0.25, s.z + s.nz * d); o.rotation.set(0, r() * 6.28, 0); o.scale.set(sz * (1 + r() * 0.6), sz * 0.45, sz); o.updateMatrix();
    m.setMatrixAt(i, o.matrix); m.setColorAt(i, c.set(cols[Math.floor(r() * cols.length)]).multiplyScalar(0.85 + r() * 0.3));
  }
  m.receiveShadow = true; m.name = 'kamene v potoku'; return m;
}

/* CAMP.water -> skupina s korytom; ground = ploché siete zeme (dostanú test šablóny), root = model (skryje rovnú vodu z Blendera) */
export function buildStreams(CAMP, root, ground) {
  const list = (CAMP.water || []).filter((w) => w.pts && w.pts.length > 1 && w.w > 0);
  flows = [];                                // textúry predošlej (zničenej) prehliadky sa už neposúvajú
  if (!list.length) return null;
  const S = CAMP.pxPerM, OX = CAMP.origin[0], OY = CAMP.origin[1], grp = new THREE.Group(); grp.name = 'potoky';
  let grass = new THREE.Color('#6f8f3d'), waterCol = new THREE.Color('#4f7c80');
  ground.forEach((o) => (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => { if (/^m_inside/.test(m.name || '')) grass = m.color.clone(); if (/^m_water/.test(m.name || '')) waterCol = m.color.clone().multiplyScalar(0.6).lerp(new THREE.Color('#2f6866'), 0.6); }));
  const colors = { grass, lush: grass.clone().multiplyScalar(0.72), mud: new THREE.Color('#6e5d45'), bed: new THREE.Color('#6c6748') };
  const bankMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, side: THREE.DoubleSide });
  const n1 = rippleNormal(5, 3.2), n2 = rippleNormal(9, 2.2), streaks = streakMap();
  const waterMat = new THREE.MeshPhysicalMaterial({ color: 0xffffff, vertexColors: true, map: streaks, normalMap: n1, normalScale: new THREE.Vector2(0.8, 0.8), clearcoat: 1, clearcoatRoughness: 0.04,
    clearcoatNormalMap: n2, clearcoatNormalScale: new THREE.Vector2(0.6, 0.6), roughness: 0.12, metalness: 0, envMapIntensity: 1.2, transparent: true, opacity: 0.5, depthWrite: false, side: THREE.DoubleSide });
  const maskMat = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, colorWrite: false, depthWrite: false, depthTest: false, stencilWrite: true, stencilRef: 1, stencilFunc: THREE.AlwaysStencilFunc, stencilZPass: THREE.ReplaceStencilOp, stencilZFail: THREE.ReplaceStencilOp });
  flows = [{ t: streaks, v: 0.45 / 4 }, { t: n1, v: 0.4 / 3 }, { t: n2, v: 0.28 / 2.2 }];   // m/s / dĺžka dlaždice
  list.forEach((w) => {
    const half = w.w / S / 2, B = half + BANK, hw = half * 0.78;
    const curve = new THREE.CatmullRomCurve3(w.pts.map((p) => new THREE.Vector3((p[0] - OX) / S, 0, (p[1] - OY) / S)), false, 'centripetal');
    const L = curve.getLength(), N = Math.max(8, Math.ceil(L / 0.8)), samples = [];
    for (let i = 0; i <= N; i++) { const t = i / N, p = curve.getPointAt(t), d = curve.getTangentAt(t); samples.push({ x: p.x, z: p.z, nx: -d.z, nz: d.x, len: t * L }); }
    /* prvý bod: lem pod zemou za okrajom šablóny. Šablóna leží vyššie než okraj koryta, preto pri šikmom pohľade vyreže zem
       o kúsok ďalej, než siaha svah; bez lemu tam presvitala obloha (svetlá čiara pozdĺž vzdialeného brehu). Mimo šablóny ho zakryje zem. */
    const prof = [[-(B + 0.8), -0.25, 'grass'], [-B, TOP, 'grass'], [-(half + 0.2), -0.12, 'lush'], [-half * 0.85, -0.22, 'mud'], [-half * 0.7, -0.5, 'mud'], [-half * 0.4, -0.68, 'bed'], [0, -0.72, 'bed']];   // trávnatý svah, blatistý breh, štrkové dno
    const full = prof.concat(prof.slice(0, -1).reverse().map((p) => [-p[0], p[1], p[2]]));
    const bank = new THREE.Mesh(ribbon(samples, full, REAL.strk, 0, colors), bankMat); bank.receiveShadow = true; bank.name = 'koryto ' + (w.name || '');
    const tint = { edge: waterCol.clone().lerp(new THREE.Color('#a9cfc0'), 0.35), mid: waterCol.clone().lerp(new THREE.Color('#1f5550'), 0.5) };   // pri brehu plytko a svetlo, v strede hlbšie
    const water = new THREE.Mesh(ribbon(samples, [[-hw, WATER, 'edge'], [-hw * 0.45, WATER, 'mid'], [hw * 0.45, WATER, 'mid'], [hw, WATER, 'edge']], 4, 2 * hw, tint, hw), waterMat); water.receiveShadow = true; water.renderOrder = 2; water.name = 'hladina ' + (w.name || '');
    const mask = new THREE.Mesh(ribbon(samples, [[-B, MASK], [B, MASK]], 1, 0), maskMat); mask.renderOrder = -1000; mask.name = 'otvor ' + (w.name || '');
    const stones = pebbles(samples, full, half, Math.round(L * half * 4.5), (w.pts[0][0] * 7 + w.pts[0][1]) | 0);
    grp.add(bank, water, mask, stones); n1.repeat.set(4 / 3, 2 * hw / 1.5); n2.repeat.set(4 / 2.2, 2 * hw / 2);
  });
  apply(bankMat, 'strk', 1, 1, { normal: 1.2 });
  /* rovná voda z Blendera preč, zem nad korytom sa nekreslí */
  root.traverse((o) => { if (o.isMesh && /^voda/i.test(((o.parent && o.parent !== root && o.parent.name) || o.name || ''))) { o.visible = false; o.castShadow = false; } });
  const seen = new Set();
  ground.forEach((o) => (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => {
    if (seen.has(m) || /^jazero/i.test(((o.parent && o.parent !== root && o.parent.name) || o.name || ''))) return;   // jazierko ostáva celé
    seen.add(m);
    m.stencilWrite = true; m.stencilRef = 1; m.stencilFunc = THREE.NotEqualStencilFunc; m.stencilWriteMask = 0; m.needsUpdate = true;
  }));
  return grp;
}
/* kríky, stromy a tabule z plánu, ktoré stoja v koryte, sa posunú na jeho okraj (volať pred stavbou scény) */
export function clearChannel(CAMP) {
  const S = CAMP.pxPerM, list = (CAMP.water || []).filter((w) => w.pts && w.pts.length > 1 && w.w > 0);
  const push = (p) => {
    for (const w of list) {
      const lim = (w.w / S / 2 + BANK + 0.5) * S; let best = null;
      for (let j = 1; j < w.pts.length; j++) {
        const a = w.pts[j - 1], b = w.pts[j], dx = b[0] - a[0], dy = b[1] - a[1], t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)));
        const qx = a[0] + t * dx, qy = a[1] + t * dy, d = Math.hypot(p[0] - qx, p[1] - qy); if (!best || d < best.d) best = { d, qx, qy, nx: -dy, ny: dx };
      }
      if (best && best.d < lim) {
        let ux = p[0] - best.qx, uy = p[1] - best.qy, l = Math.hypot(ux, uy);
        if (l < 1e-3) { l = Math.hypot(best.nx, best.ny); ux = best.nx; uy = best.ny; }
        p[0] = best.qx + ux / l * lim; p[1] = best.qy + uy / l * lim;
      }
    }
  };
  if (!list.length) return;
  ['trees', 'shrubs', 'conifers', 'saplings', 'columns'].forEach((k) => (CAMP[k] || []).forEach((t) => { if (Array.isArray(t)) push(t); }));
  (CAMP.things || []).forEach((t) => { if (t.at && (t.parts || []).every((p) => p.ball)) push(t.at); });   // len kríky (gule), nie stĺpiky mostíkov
  (CAMP.signs || []).forEach((t) => { if (t.c) push(t.c); });
}
export function streamTick(dt) { for (const f of flows) f.t.offset.x -= dt * f.v; }
