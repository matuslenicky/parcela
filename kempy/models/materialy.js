// Dokončenie materiálov skutočných modelov: niektoré zdroje (CC BY) prišli s prázdnymi materiálmi, takže mali biele kolesá, sivé sklá
// alebo zelené sedačky. materialy.json hovorí, čo je guma, disk, sklo a svetlo; tu sa to zapíše do kempy/models/out/<id>.glb.
//   { "<id>": { "mat": { "<meno materiálu>": ["#farba", kov, drsnosť, krytie] }, "tex": { "<meno>": [["#z", "#na", tolerancia], …] },
//               "kolesa": { "z": "<id modelu>", "mat": [materiály kolesa v ňom], "namiesto": "<materiál pôvodných kolies>" },
//               "zmaz": [["<materiál>", x0, x1, y0, y1, z0, z1], …]   samostatné kúsky celé vnútri kvádra (znaky značiek); x dopredu, y hore, z doprava
//               "farba": "#lak", "lak": [["<materiál>", "#lak v textúre" alebo null], …]   lak sa oddelí do jedného materiálu „lak auto“,
//                         takže si ho prehliadka vie prefarbiť (v Recepcii má každý hosť iné auto); pri textúre sa trojuholníky na hrane laku rozdelia
//               "premaluj": [["<materiál>", x0, x1, y0, y1, z0, z1, "#farba"], …]   znak namaľovaný v textúre: zaleje všetko, čo leží v kvádri
//               "spz": { "p": [výška, šírka, posun do strany], "z": [výška, šírka, posun do strany] } } }   prázdna európska tabuľka s nepoužiteľným číslom, sadne na povrch
// "tex" vie aj: ["lak", "#z", "#na"] prefarbí lak v textúre aj s tieňmi, ["nasob", "#farba", [[x0,y0,x1,y1], …]] zafarbí sivé a biele plochy
// v častiach obrázka (0 – 1), ["vypln", "#farba", [[x0,y0,x1,y1], …]] zaleje časť obrázka. Štvrtý údaj pri obyčajnej zámene farby je časť obrázka.
// Farby sú bežné (sRGB) hex kódy, do modelu idú lineárne. Pôvodný súbor z Blendera ostáva v out/<id>.raw.glb, takže úprava sa dá opakovať.
'use strict';
const fs = require('fs'), path = require('path');
const lin = (v) => (v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4));
const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));

async function dolad(OUT, id, def) {
  const file = path.join(OUT, id + '.glb'), raw = path.join(OUT, id + '.raw.glb'), stamp = path.join(OUT, id + '.mat'), sig = JSON.stringify(def) + ' ' + fs.statSync(__filename).mtimeMs;
  const old = fs.existsSync(stamp) ? JSON.parse(fs.readFileSync(stamp, 'utf8')) : null, now = fs.statSync(file).mtimeMs;
  if (old && old.t === now && old.sig === sig) return false;
  if (!old || old.t !== now) fs.copyFileSync(file, raw);               // nový súbor z Blendera (nie náš výstup): odlož ho ako základ
  const { NodeIO } = require('@gltf-transform/core'), { ALL_EXTENSIONS } = require('@gltf-transform/extensions'), sharp = require('sharp');
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS), doc = await io.read(raw), left = new Set(Object.keys(def.mat || {}));
  for (const m of doc.getRoot().listMaterials()) {
    const n = m.getName(), d = (def.mat || {})[n], t = (def.tex || {})[n];
    if (d) {
      left.delete(n); const c = rgb(d[0]).map((v) => lin(v / 255)), a = d[3] == null ? 1 : d[3];
      m.setBaseColorFactor([c[0], c[1], c[2], a]).setMetallicFactor(d[1]).setRoughnessFactor(d[2]).setAlphaMode(a < 1 ? 'BLEND' : 'OPAQUE').setEmissiveFactor([0, 0, 0]);
      m.listExtensions().forEach((x) => m.setExtension(x.extensionName, null));
    }
    if (t && m.getBaseColorTexture()) {                                // prefarbenie plochy v textúre (napr. bledomodré okná na tmavé sklo)
      const tx = m.getBaseColorTexture(), { data, info } = await sharp(Buffer.from(tx.getImage())).removeAlpha().raw().toBuffer({ resolveWithObject: true });
      for (const u of t) prefarbi(data, info.width, info.height, u);
      tx.setImage(await sharp(data, { raw: { width: info.width, height: info.height, channels: 3 } }).png().toBuffer()).setMimeType('image/png');
    }
  }
  if (def.zmaz) def.zmaz.forEach((z) => zmaz(doc, z, id));
  if (def.premaluj) await premaluj(doc, def.premaluj, sharp);
  if (left.size) throw new Error(id + ': v modeli nie je materiál ' + [...left].join(', '));
  if (def.kolesa) await kolesa(doc, io, OUT, def.kolesa);
  if (def.lak) await lakuj(doc, def, sharp);
  if (def.spz) spz(doc, def.spz);
  await io.write(file, doc); fs.writeFileSync(stamp, JSON.stringify({ sig, t: fs.statSync(file).mtimeMs }));
  return true;
}

function prefarbi(d, W, H, u) {
  const casti = Array.isArray(u[u.length - 1]) ? (Array.isArray(u[u.length - 1][0]) ? u[u.length - 1] : [u[u.length - 1]]) : [[0, 0, 1, 1]], op = u[0][0] === '#' ? '' : u[0], A = rgb(u[op ? 1 : 0]), B = op === 'nasob' || op === 'vypln' ? A : rgb(u[op ? 2 : 1]), AA = A[0] * A[0] + A[1] * A[1] + A[2] * A[2];
  for (const [x0, y0, x1, y1] of casti) for (let y = Math.round(y0 * H); y < Math.round(y1 * H); y++) for (let x = Math.round(x0 * W); x < Math.round(x1 * W); x++) {
    const i = (y * W + x) * 3, r = d[i], g = d[i + 1], b = d[i + 2];
    if (op === 'vypln') { d[i] = B[0]; d[i + 1] = B[1]; d[i + 2] = B[2]; continue; }
    if (op === 'nasob') { const mx = Math.max(r, g, b); if (mx - Math.min(r, g, b) > 26 || mx < 70) continue; for (let k = 0; k < 3; k++) d[i + k] = Math.round(d[i + k] * B[k] / 255); continue; }
    if (op === 'lak') { const k = (r * A[0] + g * A[1] + b * A[2]) / AA, e = Math.hypot(r - k * A[0], g - k * A[1], b - k * A[2]); if (k < .35 || k > 2.6 || e > .3 * Math.hypot(r, g, b) + 3) continue; for (let c = 0; c < 3; c++) d[i + c] = Math.min(255, Math.round(B[c] * Math.pow(k, .8))); continue; }
    if (Math.abs(r - A[0]) + Math.abs(g - A[1]) + Math.abs(b - A[2]) < u[2]) { d[i] = B[0]; d[i + 1] = B[1]; d[i + 2] = B[2]; }
  }
}
const kazda = (doc, f) => doc.getRoot().listNodes().forEach((n) => { const m = n.getMesh(); if (m) { const M = n.getWorldMatrix(); m.listPrimitives().forEach((p) => f(p, M, m)); } });
const bod = (M, P, i) => { const v = P.getElement(i, [0, 0, 0]); return [0, 1, 2].map((c) => M[c] * v[0] + M[4 + c] * v[1] + M[8 + c] * v[2] + M[12 + c]); };

/* znak alebo nápis = samostatný kúsok siete, ktorý sa celý zmestí do zadaného kvádra */
function zmaz(doc, [mat, ...k], id) {
  let n = 0;
  kazda(doc, (p, M) => { if (mat !== '*' && p.getMaterial().getName() !== mat) return; const P = p.getAttribute('POSITION'), I = p.getIndices().getArray(), par = new Map(), kl = [], f = (a) => { while (par.get(a) !== a) { par.set(a, par.get(par.get(a))); a = par.get(a); } return a; };
    for (let i = 0; i < P.getCount(); i++) { const w = bod(M, P, i); kl.push([w.map((v) => Math.round(v * 5000)).join(), w]); if (!par.has(kl[i][0])) par.set(kl[i][0], kl[i][0]); }
    for (let t = 0; t < I.length; t += 3) for (const j of [1, 2]) { const a = f(kl[I[t]][0]), b = f(kl[I[t + j]][0]); if (a !== b) par.set(a, b); }
    const box = new Map(); kl.forEach(([key, w]) => { const r = f(key), b = box.get(r) || box.set(r, [9, -9, 9, -9, 9, -9]).get(r); for (let c = 0; c < 3; c++) { b[c * 2] = Math.min(b[c * 2], w[c]); b[c * 2 + 1] = Math.max(b[c * 2 + 1], w[c]); } });
    const von = new Set([...box].filter(([, b]) => [0, 1, 2].every((c) => b[c * 2] >= k[c * 2] && b[c * 2 + 1] <= k[c * 2 + 1])).map(([r]) => r)), nove = [];
    for (let t = 0; t < I.length; t += 3) { if (von.has(f(kl[I[t]][0]))) n++; else nove.push(I[t], I[t + 1], I[t + 2]); }
    if (nove.length < I.length) p.setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint32Array(nove)).setBuffer(doc.getRoot().listBuffers()[0])); });
  if (!n) console.warn('POZOR ' + id + ': zmaz nenašiel nič v ' + mat + ' ' + k.join(' '));
}

/* oddelí lak karosérie: materiál bez textúry sa len premenuje, textúrovaný sa rozdelí podľa toho, čo je v textúre naozaj lak */
async function lakuj(doc, def, sharp) {
  const c = rgb(def.farba).map((v) => lin(v / 255)), L = doc.createMaterial('lak auto').setBaseColorFactor([...c, 1]).setMetallicFactor(def.kov == null ? .4 : def.kov).setRoughnessFactor(def.drsnost == null ? .33 : def.drsnost).setDoubleSided(true), buf = doc.getRoot().listBuffers()[0], obr = new Map();
  for (const [meno, z] of def.lak) {
    const mat = doc.getRoot().listMaterials().find((m) => m.getName() === meno); if (!mat) throw new Error('lak: chýba materiál ' + meno);
    const prims = []; doc.getRoot().listMeshes().forEach((m) => m.listPrimitives().forEach((p) => { if (p.getMaterial() === mat) prims.push([m, p]); }));
    if (!z) { prims.forEach(([, p]) => { p.setMaterial(L); ['COLOR_0', 'TEXCOORD_0', 'TEXCOORD_1', 'TANGENT'].forEach((a) => { if (p.getAttribute(a)) p.setAttribute(a, null); }); }); continue; }
    const tx = mat.getBaseColorTexture(); if (!obr.has(tx)) { const r = await sharp(Buffer.from(tx.getImage())).ensureAlpha().raw().toBuffer({ resolveWithObject: true }); obr.set(tx, { ...r, je: new Uint8Array(r.info.width * r.info.height) }); }
    const { data, info, je } = obr.get(tx), W = info.width, H = info.height, A = rgb(z), AA = A[0] * A[0] + A[1] * A[1] + A[2] * A[2];
    for (let i = 0; i < je.length; i++) { const r = data[i * 4], g = data[i * 4 + 1], b = data[i * 4 + 2], k = (r * A[0] + g * A[1] + b * A[2]) / AA; if (k > .35 && k < 2.6 && Math.hypot(r - k * A[0], g - k * A[1], b - k * A[2]) <= .3 * Math.hypot(r, g, b) + 3) je[i] = 1; }
    const podiel = (u) => {                                  // koľko plochy trojuholníka je v textúre lak
      const q = u.map((e) => [e[0] * W, e[1] * H]), det = (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[2][0] - q[0][0]) * (q[1][1] - q[0][1]); let n = 0, l = 0;
      const bod1 = (x, y) => { n++; l += je[(((Math.floor(y) % H) + H) % H) * W + (((Math.floor(x) % W) + W) % W)]; };
      if (Math.abs(det) > 6) for (let y = Math.floor(Math.min(q[0][1], q[1][1], q[2][1])); y <= Math.max(q[0][1], q[1][1], q[2][1]); y++) for (let x = Math.floor(Math.min(q[0][0], q[1][0], q[2][0])); x <= Math.max(q[0][0], q[1][0], q[2][0]); x++) { const qx = x + .5 - q[0][0], qy = y + .5 - q[0][1], b = (qx * (q[2][1] - q[0][1]) - (q[2][0] - q[0][0]) * qy) / det, d = ((q[1][0] - q[0][0]) * qy - qx * (q[1][1] - q[0][1])) / det; if (b >= 0 && d >= 0 && b + d <= 1) bod1(x, y); }
      if (!n) for (const b of [[1 / 3, 1 / 3], [.6, .2], [.2, .6], [.2, .2]]) bod1(q[0][0] + (q[1][0] - q[0][0]) * b[0] + (q[2][0] - q[0][0]) * b[1], q[0][1] + (q[1][1] - q[0][1]) * b[0] + (q[2][1] - q[0][1]) * b[1]);
      return l / n; };
    for (const [mesh, p] of prims) {
      const P = p.getAttribute('POSITION'), N = p.getAttribute('NORMAL'), U = p.getAttribute('TEXCOORD_0'), I = p.getIndices().getArray(), lp = [], ln = [], op = [], on = [], ou = [], mix = (a, b) => a.map((v, i) => (v + b[i]) / 2);
      const del = (a, b, u, h) => { const s = podiel(u), hr = Math.max(...[[0, 1], [1, 2], [2, 0]].map(([i, j]) => Math.hypot(a[i][0] - a[j][0], a[i][1] - a[j][1], a[i][2] - a[j][2])));
        if (s > .02 && s < .98 && hr > .025 && h < 7) { const A2 = [mix(a[0], a[1]), mix(a[1], a[2]), mix(a[2], a[0])], B2 = [mix(b[0], b[1]), mix(b[1], b[2]), mix(b[2], b[0])], U2 = [mix(u[0], u[1]), mix(u[1], u[2]), mix(u[2], u[0])]; del([a[0], A2[0], A2[2]], [b[0], B2[0], B2[2]], [u[0], U2[0], U2[2]], h + 1); del([A2[0], a[1], A2[1]], [B2[0], b[1], B2[1]], [U2[0], u[1], U2[1]], h + 1); del([A2[2], A2[1], a[2]], [B2[2], B2[1], b[2]], [U2[2], U2[1], u[2]], h + 1); del(A2, B2, U2, h + 1); return; }
        if (s >= .5) { lp.push(...a[0], ...a[1], ...a[2]); ln.push(...b[0], ...b[1], ...b[2]); } else { op.push(...a[0], ...a[1], ...a[2]); on.push(...b[0], ...b[1], ...b[2]); ou.push(...u[0], ...u[1], ...u[2]); } };
      for (let t = 0; t < I.length; t += 3) { const i = [I[t], I[t + 1], I[t + 2]]; del(i.map((j) => P.getElement(j, [0, 0, 0])), i.map((j) => N.getElement(j, [0, 0, 0])), i.map((j) => U.getElement(j, [0, 0])), 0); }
      const acc = (t, a) => doc.createAccessor().setType(t).setArray(a).setBuffer(buf), ix = (n) => acc('SCALAR', Uint32Array.from({ length: n }, (_, i) => i));
      if (lp.length) mesh.addPrimitive(doc.createPrimitive().setAttribute('POSITION', acc('VEC3', new Float32Array(lp))).setAttribute('NORMAL', acc('VEC3', new Float32Array(ln))).setIndices(ix(lp.length / 3)).setMaterial(L));
      if (op.length) mesh.addPrimitive(doc.createPrimitive().setAttribute('POSITION', acc('VEC3', new Float32Array(op))).setAttribute('NORMAL', acc('VEC3', new Float32Array(on))).setAttribute('TEXCOORD_0', acc('VEC2', new Float32Array(ou))).setIndices(ix(op.length / 3)).setMaterial(mat));
      mesh.removePrimitive(p); p.dispose();
    }
  }
  for (const [tx, { data, info, je }] of obr) { for (let i = 0; i < je.length; i++) if (je[i]) { data[i * 4] = 28; data[i * 4 + 1] = 30; data[i * 4 + 2] = 32; } tx.setImage(await sharp(data, { raw: { width: info.width, height: info.height, channels: 4 } }).png().toBuffer()).setMimeType('image/png'); }   // zvyšky laku na hranách: tmavá škára, nie pôvodná farba
  const { weld, prune } = require('@gltf-transform/functions'); await doc.transform(weld(), prune({ keepAttributes: true }));
}

async function premaluj(doc, def, sharp) {
  const img = new Map(), prace = [];
  kazda(doc, (p, M) => def.forEach((k) => { if ((k[0] === '*' || k[0] === p.getMaterial().getName()) && p.getMaterial().getBaseColorTexture() && p.getAttribute('TEXCOORD_0')) prace.push([p, M, k]); }));
  for (const [p, M, k] of prace) {
    const tx = p.getMaterial().getBaseColorTexture(); if (!img.has(tx)) img.set(tx, await sharp(Buffer.from(tx.getImage())).ensureAlpha().raw().toBuffer({ resolveWithObject: true }));
    const { data, info } = img.get(tx), W = info.width, H = info.height, F = rgb(k[7]), P = p.getAttribute('POSITION'), U = p.getAttribute('TEXCOORD_0'), I = p.getIndices().getArray();
    for (let t = 0; t < I.length; t += 3) {
      const w = [0, 1, 2].map((j) => bod(M, P, I[t + j])); if ([0, 1, 2].some((c) => Math.max(w[0][c], w[1][c], w[2][c]) < k[1 + c * 2] || Math.min(w[0][c], w[1][c], w[2][c]) > k[2 + c * 2])) continue;
      const u = [0, 1, 2].map((j) => { const e = U.getElement(I[t + j], [0, 0]); return [e[0] * W, e[1] * H]; }), det = (u[1][0] - u[0][0]) * (u[2][1] - u[0][1]) - (u[2][0] - u[0][0]) * (u[1][1] - u[0][1]); if (Math.abs(det) < 1e-9) continue;
      for (let y = Math.floor(Math.min(u[0][1], u[1][1], u[2][1])) - 1; y <= Math.max(u[0][1], u[1][1], u[2][1]) + 1; y++) for (let x = Math.floor(Math.min(u[0][0], u[1][0], u[2][0])) - 1; x <= Math.max(u[0][0], u[1][0], u[2][0]) + 1; x++) {
        const qx = x + .5 - u[0][0], qy = y + .5 - u[0][1], b = (qx * (u[2][1] - u[0][1]) - (u[2][0] - u[0][0]) * qy) / det, c = ((u[1][0] - u[0][0]) * qy - qx * (u[1][1] - u[0][1])) / det, m = 1.2 / Math.sqrt(Math.abs(det)); if (b < -m || c < -m || b + c > 1 + m) continue;
        const v = [0, 1, 2].map((q) => w[0][q] + (w[1][q] - w[0][q]) * b + (w[2][q] - w[0][q]) * c); if ([0, 1, 2].some((q) => v[q] < k[1 + q * 2] || v[q] > k[2 + q * 2])) continue;
        const o = (((y % H) + H) % H * W + ((x % W) + W) % W) * 4; data[o] = F[0]; data[o + 1] = F[1]; data[o + 2] = F[2];
      }
    }
  }
  for (const [tx, { data, info }] of img) tx.setImage(await sharp(data, { raw: { width: info.width, height: info.height, channels: 4 } }).png().toBuffer()).setMimeType('image/png');
}

/* tabuľka s číslom, ktoré sa nevydáva (séria 000); lúče nájdu povrch, tabuľka dostane jeho sklon */
const PISMO = { P: '11101001111010001000', N: '10011101101110011001', A: '01101001111110011001', 0: '01101001100110010110' };   // 4 × 5 bodov
function spz(doc, def) {
  const T = []; kazda(doc, (p, M) => { const P = p.getAttribute('POSITION'), I = p.getIndices().getArray(), w = []; for (let i = 0; i < P.getCount(); i++) w.push(bod(M, P, i)); for (let t = 0; t < I.length; t += 3) T.push([w[I[t]], w[I[t + 1]], w[I[t + 2]]]); });
  const luc = (s, y, z) => { let x = -9; for (const [a, b, c] of T) { const d = (b[2] - a[2]) * (c[1] - a[1]) - (c[2] - a[2]) * (b[1] - a[1]); if (Math.abs(d) < 1e-9) continue; const u = ((z - a[2]) * (c[1] - a[1]) - (c[2] - a[2]) * (y - a[1])) / d, v = ((b[2] - a[2]) * (y - a[1]) - (z - a[2]) * (b[1] - a[1])) / d; if (u < 0 || v < 0 || u + v > 1) continue; x = Math.max(x, s * (a[0] + u * (b[0] - a[0]) + v * (c[0] - a[0]))); } return x; };
  const mesh = doc.getRoot().listNodes().find((n) => n.getMesh()).getMesh(), buf = doc.getRoot().listBuffers()[0], D = { 'spz ram': [['#17191b', 0, .6], []], spz: [['#eef0ee', 0, .5], []], 'spz modra': [['#1b3f9c', 0, .5], []], 'spz text': [['#111315', 0, .5], []] };
  for (const [kde, s] of [['p', 1], ['z', -1]]) {
    if (!def[kde]) continue; const [y, w = .52, bok0 = 0] = def[kde], h = .11, r = (yy) => Math.max(...[-.46, -.23, 0, .23, .46].map((q) => luc(s, yy, bok0 + q * w))), hore = r(y + h * .42), stred = r(y), dole = r(y - h * .42);
    let xh = Math.max(hore, -8), xd = Math.max(dole, -8); if (Math.abs(xh - xd) > .06) xh = xd = Math.max(xh, xd); const vyc = Math.max(0, stred - (xh + xd) / 2) + .006, X = (yy) => xd + (xh - xd) * ((yy - (y - h * .42)) / (h * .84)) + vyc;
    const kv = (mat, z0, z1, y0, y1, o) => { const q = [[z0, y0], [z1, y0], [z1, y1], [z0, y1]].map(([z, yy]) => [s * (X(yy) + o), yy, (s > 0 ? -z : z) + bok0]); D[mat][1].push(...q[0], ...q[1], ...q[2], ...q[0], ...q[2], ...q[3]); };   // z zľava doprava pri pohľade na tabuľku
    kv('spz ram', -w / 2 - .008, w / 2 + .008, y - h / 2 - .008, y + h / 2 + .008, 0); kv('spz', -w / 2, w / 2, y - h / 2, y + h / 2, .0025); kv('spz modra', -w / 2, -w / 2 + .042, y - h / 2, y + h / 2, .004);
    const pw = .0112, ph = .0145; let z = -w / 2 + .066; for (const c of 'PN 000AA') { if (c === ' ') { z += .022; continue; } [...PISMO[c]].forEach((b, i) => { if (b === '1') kv('spz text', z + (i % 4) * pw, z + (i % 4 + 1) * pw + .0004, y + (1.5 - Math.floor(i / 4)) * ph, y + (2.5 - Math.floor(i / 4)) * ph + .0004, .005); }); z += 4 * pw + .0125; }
    /* spodok a boky rámu, aby tabuľka na šikmom veku nevisela vo vzduchu */
    const z0 = -w / 2 - .008, z1 = -z0, ya = y - h / 2 - .008, yb = y + h / 2 + .008, bok = (a, b) => { const q = [[a, 0], [b, 0], [b, -.05], [a, -.05]].map(([[zz, yy], o]) => [s * (X(yy) + o), yy, (s > 0 ? -zz : zz) + bok0]); D['spz ram'][1].push(...q[0], ...q[1], ...q[2], ...q[0], ...q[2], ...q[3]); };
    bok([z0, ya], [z1, ya]); bok([z0, yb], [z1, yb]); bok([z0, ya], [z0, yb]); bok([z1, ya], [z1, yb]);
  }
  for (const [n, [d, p]] of Object.entries(D)) { if (!p.length) continue; const c = rgb(d[0]).map((v) => lin(v / 255)), nor = []; for (let i = 0; i < p.length; i += 9) { const e = [0, 1, 2].map((k) => p[i + 3 + k] - p[i + k]), g = [0, 1, 2].map((k) => p[i + 6 + k] - p[i + k]), v = [e[1] * g[2] - e[2] * g[1], e[2] * g[0] - e[0] * g[2], e[0] * g[1] - e[1] * g[0]], l = Math.hypot(...v) || 1; for (let q = 0; q < 3; q++) nor.push(v[0] / l, v[1] / l, v[2] / l); }
    const acc = (a) => doc.createAccessor().setType('VEC3').setArray(new Float32Array(a)).setBuffer(buf); mesh.addPrimitive(doc.createPrimitive().setAttribute('POSITION', acc(p)).setAttribute('NORMAL', acc(nor)).setIndices(doc.createAccessor().setType('SCALAR').setArray(Uint32Array.from({ length: p.length / 3 }, (_, i) => i)).setBuffer(buf)).setMaterial(doc.createMaterial(n).setBaseColorFactor([...c, 1]).setMetallicFactor(d[1]).setRoughnessFactor(d[2]).setDoubleSided(true))); }
}

/* kolesá z iného modelu: každé zo štyroch kolies (strana × náprava) sa zmenší na polomer pôvodného a posadí na jeho miesto, vonkajšou stranou von */
async function kolesa(doc, io, OUT, k) {
  const zdroj = await io.read(path.join(OUT, k.z + '.glb')), quad = (x, z) => (x > 0 ? 'p' : 'z') + (z > 0 ? 'P' : 'L');
  const sber = (d, mats) => { const o = {}; d.getRoot().listNodes().forEach((n) => { const mesh = n.getMesh(); if (!mesh) return; const M = n.getWorldMatrix();
    mesh.listPrimitives().forEach((p) => { if (!mats.includes(p.getMaterial().getName())) return; const P = p.getAttribute('POSITION'), N = p.getAttribute('NORMAL'), I = p.getIndices().getArray(), v = [0, 0, 0], w = [0, 0, 0], pos = [], nor = [];
      for (let i = 0; i < P.getCount(); i++) { P.getElement(i, v); pos.push([0, 1, 2].map((c) => M[c] * v[0] + M[4 + c] * v[1] + M[8 + c] * v[2] + M[12 + c])); if (N) { N.getElement(i, w); nor.push([0, 1, 2].map((c) => M[c] * w[0] + M[4 + c] * w[1] + M[8 + c] * w[2])); } }
      for (let f = 0; f < I.length; f += 3) { const t = [I[f], I[f + 1], I[f + 2]], q = quad((pos[t[0]][0] + pos[t[1]][0] + pos[t[2]][0]) / 3, (pos[t[0]][2] + pos[t[1]][2] + pos[t[2]][2]) / 3), g = o[q] || (o[q] = { lo: [9, 9, 9], hi: [-9, -9, -9], tri: [] });
        t.forEach((i) => { for (let c = 0; c < 3; c++) { g.lo[c] = Math.min(g.lo[c], pos[i][c]); g.hi[c] = Math.max(g.hi[c], pos[i][c]); } }); g.tri.push([p.getMaterial(), t.map((i) => pos[i]), t.map((i) => nor[i])]); } }); }); return o; };
  const S = sber(zdroj, k.mat), T = sber(doc, [k.namiesto]), buf = doc.getRoot().listBuffers()[0], mesh = doc.getRoot().listNodes().find((n) => n.getMesh()).getMesh(), diely = new Map();
  mesh.listPrimitives().forEach((p) => { if (p.getMaterial().getName() === k.namiesto) { mesh.removePrimitive(p); p.dispose(); } });
  for (const q of Object.keys(T)) {
    const s = S[q], t = T[q], rs = (s.hi[1] - s.lo[1]) / 2, rt = (t.hi[1] - t.lo[1]) / 2, f = rt / rs, c = (g, i) => (g.lo[i] + g.hi[i]) / 2, von = q[1] === 'P' ? (g) => g.hi[2] : (g) => g.lo[2];
    const na = (v) => [(v[0] - c(s, 0)) * f + c(t, 0), (v[1] - c(s, 1)) * f + c(t, 1), (v[2] - von(s)) * f + von(t)];
    for (const [m, P, N] of s.tri) { const d = diely.get(m) || diely.set(m, { p: [], n: [] }).get(m); P.forEach((v, i) => { d.p.push(...na(v)); d.n.push(...(N[i] || [0, 1, 0])); }); }
  }
  for (const [m, d] of diely) {
    const mt = doc.createMaterial(m.getName()).setBaseColorFactor(m.getBaseColorFactor()).setMetallicFactor(m.getMetallicFactor()).setRoughnessFactor(m.getRoughnessFactor()).setDoubleSided(m.getDoubleSided());
    const acc = (a) => doc.createAccessor().setType('VEC3').setArray(new Float32Array(a)).setBuffer(buf), n = d.p.length / 3;
    mesh.addPrimitive(doc.createPrimitive().setAttribute('POSITION', acc(d.p)).setAttribute('NORMAL', acc(d.n)).setIndices(doc.createAccessor().setType('SCALAR').setArray(Uint32Array.from({ length: n }, (_, i) => i)).setBuffer(buf)).setMaterial(mt));
  }
  const { prune, dedup, weld } = require('@gltf-transform/functions'); await doc.transform(dedup(), weld(), prune());
}

/* samostatne: node kempy/models/materialy.js [id …]; build-catalog.js to volá sám */
async function vsetko(OUT, ids) {
  const D = JSON.parse(fs.readFileSync(path.join(__dirname, 'materialy.json'), 'utf8')), done = [];
  for (const id of Object.keys(D)) if (id[0] !== '_' && (!ids || ids.includes(id)) && fs.existsSync(path.join(OUT, id + '.glb')) && await dolad(OUT, id, D[id])) done.push(id);
  return done;
}
module.exports = { vsetko };
if (require.main === module) vsetko(path.join(__dirname, 'out'), process.argv.length > 2 ? process.argv.slice(2) : null).then((d) => console.log('materiály: ' + (d.join(', ') || 'bez zmeny'))).catch((e) => { console.error(e.message); process.exit(1); });
