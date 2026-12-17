// Rýchly náhľad modelov (.glb) v three.js s rovnakým svetlom ako 3D prehliadka: hárok pohľadov do PNG za pár sekúnd.
//   node kempy/models/preview.js <out.png> <model.glb> [ďalšie.glb …] [--views=front34,side,rear34,front,rear,top] [--cols=3] [--tile=640x420] [--ground=#8f948c] [--bg=#dfe9ee] [--nolabel] [--json=rozmery.json] [--neutral=#b9bcbe] [--fit] [--sil]
//   --fit = všetky modely v spoločnej mierke a na spoločnej zemi, najväčší vyplní dlaždicu (vidno skutočný rozdiel veľkosti); --neutral = karoséria v jednej farbe; --sil = čierna silueta na bielom
// Jeden model = hárok všetkých pohľadov; viac modelov = riadok na model. Spúšťa si vlastný headless Chromium (softvérové WebGL) a sám ho zatvorí.
'use strict';
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require(path.join(process.env.APPDATA, 'npm', 'node_modules', 'playwright'));
const argv = process.argv.slice(2), pos = argv.filter((a) => !a.startsWith('--'));
const flag = (n, d) => { const a = argv.find((x) => x.startsWith('--' + n + '=')); return a ? a.slice(n.length + 3) : d; };
if (pos.length < 2) { console.error('usage: node preview.js <out.png> <model.glb> […] [--views=…] [--cols=N] [--tile=WxH]'); process.exit(2); }
const out = path.resolve(pos[0]), glbs = pos.slice(1).map((p) => path.resolve(p)), root = path.resolve(__dirname, '..', '..');
const views = flag('views', glbs.length > 1 ? 'front34,side,rear34' : 'front34,side,rear34,front,rear,top').split(',');
const cols = +flag('cols', glbs.length > 1 ? views.length : 3), [tw, th] = flag('tile', '640x420').split('x').map(Number);
const tiles = glbs.length * views.length, rows = Math.ceil(tiles / cols);

const PAGE = `<!doctype html><meta charset="utf-8"><style>html,body{margin:0;background:#fff;overflow:hidden}canvas{display:block}
.l{position:absolute;font:600 13px/1 system-ui,sans-serif;color:#1c2420;background:rgba(255,255,255,.82);padding:5px 8px;border-radius:6px}</style>
<script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js","three/addons/":"/node_modules/three/examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { makeEnv } from '/kempy/viewer/env.js';
const C = ${JSON.stringify({ n: glbs.length, names: glbs.map((g) => path.basename(g, '.glb')), views, cols, rows, tw, th, ground: flag('ground', '#8f948c'), bg: flag('bg', '#dfe9ee'), nolabel: argv.includes('--nolabel'), fit: argv.includes('--fit'), fiteach: argv.includes('--fiteach'), neutral: flag('neutral', ''), sil: argv.includes('--sil') })};
const VIEW = { front34: [38, 13, 30], rear34: [142, 13, 30], side: [90, 3, 22], front: [0, 5, 24], rear: [180, 5, 24], top: [90, 89.5, 24], hi34: [42, 32, 30], low34: [28, 5, 32], back34: [215, 16, 30] };
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(C.cols * C.tw, C.rows * C.th);
renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.toneMapping = THREE.NeutralToneMapping; renderer.toneMappingExposure = 1.1;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(C.bg);
const sunDir = new THREE.Vector3(0.35, 0.8, 0.45).normalize();
scene.environment = makeEnv(renderer, { sun: sunDir }); scene.environmentIntensity = 0.85;
scene.add(new THREE.HemisphereLight(0xe6f2fa, 0x6b7466, 0.55));
const sun = new THREE.DirectionalLight(0xfff4e0, 2.6); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02; sun.shadow.radius = 2.5;
scene.add(sun, sun.target);
const ground = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), new THREE.MeshStandardMaterial({ color: C.ground, roughness: 0.95 }));
ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
const loader = new GLTFLoader(); loader.setMeshoptDecoder(MeshoptDecoder);
const models = await Promise.all(Array.from({ length: C.n }, (_, i) => loader.loadAsync('/__glb/' + i)));
function objBox(root) {                                       // obrys veci bez kotviacich šnúr (diel „snury“ z gear.py): šnúry na parcele zasahujú aj mimo miesta, ktoré vec zaberá
  const b = new THREE.Box3(); root.updateMatrixWorld(true);
  (function walk(o, skip) { skip = skip || /^snury/.test(o.name); if (o.isMesh && !skip) { o.geometry.computeBoundingBox(); b.union(o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld)); } o.children.forEach((k) => walk(k, skip)); })(root, false);
  return b;
}
const stats = [];
models.forEach((g, i) => {
  let tris = 0, meshes = 0;
  g.scene.traverse((o) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; meshes++; tris += (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3; } });
  if (C.neutral) g.scene.traverse((o) => { if (o.isMesh) for (const m of [].concat(o.material)) if (/^(lak |karoseria |strecha )/.test(m.name)) { m.color.set(C.neutral); m.metalness = 0.05; m.roughness = 0.55; } });
  if (C.sil) { const black = new THREE.MeshBasicMaterial({ color: 0x000000, side: THREE.DoubleSide }); g.scene.traverse((o) => { if (o.isMesh) { o.material = black; o.castShadow = false; } }); }
  g.scene.visible = false; scene.add(g.scene);
  const b = objBox(g.scene), s = b.getSize(new THREE.Vector3());
  stats.push({ name: C.names[i], tris: Math.round(tris), meshes, size: [s.x, s.y, s.z].map((v) => +v.toFixed(3)), box: [b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z].map((v) => +v.toFixed(3)) });
});
if (C.sil) { scene.background = new THREE.Color(0xffffff); ground.visible = false; }
renderer.setScissorTest(true);
const viewOf = (v) => (/^-?[0-9.]+:/.test(v) ? v.split(':').map(Number) : (VIEW[v] || VIEW.front34));
const boxes = models.map((m) => objBox(m.scene)), groupH = Math.max(...boxes.map((b) => b.max.y));
function needDist(b, v, cy0) {                                    // vzdialenosť, z ktorej sa celý model zmestí do dlaždice (s okrajom 8 %)
  const [az, el, fov] = viewOf(v), a = az * Math.PI / 180, e = el * Math.PI / 180, f = new THREE.Vector3(Math.cos(a) * Math.cos(e), Math.sin(e), Math.sin(a) * Math.cos(e));
  const r = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), f).normalize(), u = new THREE.Vector3().crossVectors(f, r), ty = Math.tan(fov * Math.PI / 360) * 0.92, tx = ty * C.tw / C.th;
  const cx = (b.min.x + b.max.x) / 2, cz = (b.min.z + b.max.z) / 2; let d = 0;
  for (const x of [b.min.x, b.max.x]) for (const y of [b.min.y, b.max.y]) for (const z of [b.min.z, b.max.z]) { const p = new THREE.Vector3(x - cx, y - (cy0 === undefined ? groupH / 2 : cy0), z - cz); d = Math.max(d, p.dot(f) + Math.abs(p.dot(r)) / tx, p.dot(f) + Math.abs(p.dot(u)) / ty); }
  return d;
}
const fitDist = {}; if (C.fit) for (const v of C.views) fitDist[v] = Math.max(...boxes.map((b) => needDist(b, v)));
let t = 0;
for (let i = 0; i < C.n; i++) {
  const g = models[i].scene; g.visible = true;
  const box = objBox(g), ctr = box.getCenter(new THREE.Vector3()), sph = box.getBoundingSphere(new THREE.Sphere());
  sun.position.copy(ctr).addScaledVector(sunDir, sph.radius * 4); sun.target.position.copy(ctr);
  const sc = sun.shadow.camera, r = sph.radius * 1.6; sc.left = -r; sc.right = r; sc.top = r; sc.bottom = -r; sc.near = 0.1; sc.far = sph.radius * 9; sc.updateProjectionMatrix();
  for (const v of C.views) {
    if (v === 'oside') {                                       // pravouhlý pohľad z pravého boku, mriežka po 10 cm; zvislé čiary = vzdialenosť od predku (m)
      const len = box.max.x - box.min.x, top = box.max.y + 0.08, bot = -0.04;
      let hw = len / 2 + 0.12, hh = hw * C.th / C.tw; if (hh < (top - bot) / 2) { hh = (top - bot) / 2; hw = hh * C.tw / C.th; }
      const cy0 = bot + hh, cam = new THREE.OrthographicCamera(-hw, hw, hh, -hh, 0.05, 100); cam.position.set(ctr.x, cy0, 30); cam.lookAt(ctr.x, cy0, 0);
      const cx = (t % C.cols) * C.tw, cy = (C.rows - 1 - Math.floor(t / C.cols)) * C.th, L = (t % C.cols) * C.tw, T = Math.floor(t / C.cols) * C.th;
      renderer.setViewport(cx, cy, C.tw, C.th); renderer.setScissor(cx, cy, C.tw, C.th); renderer.render(scene, cam);
      const px = (x) => (x - (ctr.x - hw)) / (2 * hw) * C.tw, py = (z) => (cy0 + hh - z) / (2 * hh) * C.th;
      let svg = '<svg xmlns="http://www.w3.org/2000/svg" width="' + C.tw + '" height="' + C.th + '" style="position:absolute;left:' + L + 'px;top:' + T + 'px">';
      for (let z = 0; z <= top + 1e-6; z += 0.1) { const y = py(z), b = Math.round(z * 10) % 5 === 0; svg += '<line x1="0" x2="' + C.tw + '" y1="' + y + '" y2="' + y + '" stroke="#f0f" stroke-opacity="' + (b ? 0.75 : 0.3) + '"/>' + (b ? '<text x="3" y="' + (y - 2) + '" font-size="11" font-family="sans-serif" fill="#a0a">' + z.toFixed(1) + '</text>' : ''); }
      for (let k = 0; k <= Math.ceil(len * 10); k++) { const x = px(box.max.x - k / 10), b = k % 5 === 0; svg += '<line y1="0" y2="' + C.th + '" x1="' + x + '" x2="' + x + '" stroke="' + (k === 0 ? '#08f' : '#f0f') + '" stroke-opacity="' + (b ? 0.75 : 0.3) + '"/>' + (b ? '<text x="' + (x + 2) + '" y="' + (C.th - 4) + '" font-size="11" font-family="sans-serif" fill="#a0a">' + (k / 10).toFixed(1) + '</text>' : ''); }
      document.body.insertAdjacentHTML('beforeend', svg + '</svg>');
      if (!C.nolabel) { const l = document.createElement('div'); l.className = 'l'; l.textContent = C.names[i] + ' · ' + v; l.style.left = L + 8 + 'px'; l.style.top = T + 8 + 'px'; document.body.appendChild(l); }
      t++; continue;
    }
    if (v === 'ofront' || v === 'orear') {                    // pravouhlý pohľad spredu / zozadu s mriežkou po 10 cm (poloha lôg a ŠPZ v metroch, os y ako v Blenderi)
      const top = box.max.y + 0.08, bot = -0.04, hh = (top - bot) / 2, hw = hh * C.tw / C.th, sx = v === 'ofront' ? 1 : -1;
      const cam = new THREE.OrthographicCamera(-hw, hw, hh, -hh, 0.05, 100); cam.position.set(ctr.x + sx * 30, bot + hh, 0); cam.lookAt(ctr.x, bot + hh, 0);
      const cx = (t % C.cols) * C.tw, cy = (C.rows - 1 - Math.floor(t / C.cols)) * C.th, L = (t % C.cols) * C.tw, T = Math.floor(t / C.cols) * C.th;
      renderer.setViewport(cx, cy, C.tw, C.th); renderer.setScissor(cx, cy, C.tw, C.th); renderer.render(scene, cam);
      let svg = '<svg xmlns="http://www.w3.org/2000/svg" width="' + C.tw + '" height="' + C.th + '" style="position:absolute;left:' + L + 'px;top:' + T + 'px">';
      for (let z = 0; z <= top + 1e-6; z += 0.1) { const y = (top - z) / (2 * hh) * C.th, b = Math.round(z * 10) % 5 === 0; svg += '<line x1="0" x2="' + C.tw + '" y1="' + y + '" y2="' + y + '" stroke="' + (b ? '#e0f' : '#f0f') + '" stroke-opacity="' + (b ? 0.75 : 0.35) + '" stroke-width="1"/>' + (b || Math.round(z * 10) % 2 === 0 ? '<text x="3" y="' + (y - 2) + '" font-size="11" font-family="sans-serif" fill="#a0c">' + z.toFixed(1) + '</text>' : ''); }
      for (let k = -Math.floor(hw * 10); k <= Math.floor(hw * 10); k++) { const yB = k / 10, x = (sx * yB + hw) / (2 * hw) * C.tw, b = k % 5 === 0; svg += '<line y1="0" y2="' + C.th + '" x1="' + x + '" x2="' + x + '" stroke="' + (k === 0 ? '#08f' : '#f0f') + '" stroke-opacity="' + (b ? 0.75 : 0.3) + '" stroke-width="1"/>' + (b ? '<text x="' + (x + 2) + '" y="' + (C.th - 4) + '" font-size="11" font-family="sans-serif" fill="#a0c">' + yB.toFixed(1) + '</text>' : ''); }
      document.body.insertAdjacentHTML('beforeend', svg + '</svg>');
      if (!C.nolabel) { const l = document.createElement('div'); l.className = 'l'; l.textContent = C.names[i] + ' · ' + v; l.style.left = L + 8 + 'px'; l.style.top = T + 8 + 'px'; document.body.appendChild(l); }
      t++; continue;
    }
    const [az, el, fov] = /^-?[0-9.]+:/.test(v) ? v.split(":").map(Number) : (VIEW[v] || VIEW.front34), a = az * Math.PI / 180, e = el * Math.PI / 180;
    const cam = new THREE.PerspectiveCamera(fov, C.tw / C.th, 0.05, 500), dist = sph.radius / Math.sin(fov * Math.PI / 360) * (v === "top" ? 0.74 : 0.6);
    const aim = C.fit ? new THREE.Vector3(ctr.x, groupH / 2, ctr.z) : ctr, dd = C.fit ? fitDist[v] : (C.fiteach ? needDist(box, v, ctr.y) : dist);   // --fiteach: každý model orámovaný podľa vlastného obrysu
    cam.position.set(aim.x + Math.cos(a) * Math.cos(e) * dd, aim.y + Math.sin(e) * dd, aim.z + Math.sin(a) * Math.cos(e) * dd); cam.lookAt(aim);
    const cx = (t % C.cols) * C.tw, cy = (C.rows - 1 - Math.floor(t / C.cols)) * C.th;
    renderer.setViewport(cx, cy, C.tw, C.th); renderer.setScissor(cx, cy, C.tw, C.th); renderer.render(scene, cam);
    if (!C.nolabel && (v === C.views[0] || C.n === 1)) { const l = document.createElement('div'); l.className = 'l'; l.textContent = (C.n > 1 || v === C.views[0] ? C.names[i] + ' · ' : '') + v; l.style.left = (t % C.cols) * C.tw + 8 + 'px'; l.style.top = Math.floor(t / C.cols) * C.th + 8 + 'px'; document.body.appendChild(l); }
    t++;
  }
  g.visible = false;
}
window.__stats = stats; window.__done = true;
</script>`;

const TYPES = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.glb': 'model/gltf-binary' };
const server = http.createServer((req, res) => {
  const u = decodeURIComponent(req.url.split('?')[0]);
  if (u === '/') { res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' }); return res.end(PAGE); }
  const m = /^\/__glb\/(\d+)$/.exec(u), f = m ? glbs[+m[1]] : path.join(root, u);
  if (!f || !f.startsWith(m ? f : root) || !fs.existsSync(f) || !fs.statSync(f).isFile()) { res.writeHead(404); return res.end('not found'); }
  res.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(res);
});
server.listen(0, '127.0.0.1', async () => {
  const port = server.address().port; let browser, code = 0;
  try {
    browser = await chromium.launch({ headless: true, args: ['--enable-unsafe-swiftshader', '--use-angle=swiftshader', '--ignore-gpu-blocklist'] });
    const page = await browser.newPage({ viewport: { width: cols * tw, height: rows * th }, deviceScaleFactor: 1 });
    page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') console.log('[page ' + m.type() + '] ' + m.text()); });
    page.on('pageerror', (e) => console.log('[page exception] ' + e.message));
    await page.goto('http://127.0.0.1:' + port + '/');
    await page.waitForFunction('window.__done === true', null, { timeout: 180000 });
    await page.screenshot({ path: out });
    const stats = await page.evaluate('window.__stats'); if (flag('json', '')) fs.writeFileSync(path.resolve(flag('json', '')), JSON.stringify(stats));
    for (const s of stats) if (stats.length < 20) console.log(`${s.name}: ${s.size[0]} × ${s.size[2]} × ${s.size[1]} m (d × š × v), ${s.tris} trojuholníkov, ${s.meshes} sietí`);
    console.log('náhľad: ' + out);
  } catch (e) { console.error(e.message); code = 1; } finally { if (browser) await browser.close(); server.close(); process.exit(code); }
});
