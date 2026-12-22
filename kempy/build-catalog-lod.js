// Ľahké modely vozidiel pre pohľad na celý kemp: node kempy/build-catalog-lod.js [id …] [--ratio=0.16] [--error=0.006]
//   kempy/models/out/<id>.glb (plný model z Blendera, build-catalog.js) -> kempy/katalog/s/<id>.js
// V izbe parcely stojí jedna zostava a model má plný detail (katalog/m). Keď prehliadka ukazuje zostavy na všetkých obsadených
// parcelách naraz (kalendár v aplikácii Recepcia, api.kits), stoja v kempe desiatky vozidiel: každé má v plnom detaile okolo
// 30 000 trojuholníkov a vyše 20 materiálov. Ľahký model má zlomok trojuholníkov a len dve siete: lak karosérie (dá sa prefarbiť)
// a všetko ostatné s farbou zapísanou vo vrcholoch. Drobné veci (stany, stoly, bicykle) ostávajú plné, sú malé.
const fs = require('fs'), path = require('path');
const here = __dirname, OUT = path.join(here, 'models', 'out'), DST = path.join(here, 'katalog', 's');
const argv = process.argv.slice(2), opt = (k, d) => { const a = argv.find((x) => x.startsWith('--' + k + '=')); return a ? +a.split('=')[1] : d; };
const RATIO = opt('ratio', 0.16), ERROR = opt('error', 0.006), only = argv.filter((a) => !a.startsWith('--'));
const cat = JSON.parse(fs.readFileSync(path.join(here, 'viewer', 'catalog.json'), 'utf8'));
const ids = cat.filter((e) => e.tab === 'auto' || e.tab === 'obytne').map((e) => e.id).filter((id) => !only.length || only.includes(id));   // rovnaké pravidlo má prehliadka (crowd.js: LIGHT)
fs.mkdirSync(DST, { recursive: true });

(async () => {
  const core = require('@gltf-transform/core'), { NodeIO, Accessor, Logger } = core, { ALL_EXTENSIONS } = require('@gltf-transform/extensions');
  const { weld, simplify, prune, dedup, flatten, join, meshopt } = require('@gltf-transform/functions');
  const { MeshoptSimplifier, MeshoptEncoder, MeshoptDecoder } = require('meshoptimizer');
  await MeshoptSimplifier.ready; await MeshoptEncoder.ready; await MeshoptDecoder.ready;
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
  const tris = (doc) => doc.getRoot().listMeshes().reduce((s, m) => s + m.listPrimitives().reduce((t, p) => t + (p.getIndices() ? p.getIndices().getCount() : p.getAttribute('POSITION').getCount()) / 3, 0), 0);
  /* farba materiálu do vrcholov: sklo je z diaľky tmavá plocha, svetlá si nechajú svoju farbu */
  /* sken (real.py s voľbou pad značí materiál extras.vtex): jedna textúra na celé vozidlo, priemer by dal sivú hrčku bez okien;
     farba sa preto vezme z rozmazanej textúry pre každý vrchol (lineárne RGB ako COLOR_0) */
  const lin = (v) => (v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4));
  /* 22. 12. 2026: farba vo vrcholoch robila z ľahkého skenu fľaky (bočné steny majú veľké trojuholníky). Sken sa preto nakreslí do malého atlasu
     z piatich kolmých pohľadov (boky, predok, zadok, strecha) a zjednodušená sieť dostane UV podľa smeru, ktorým je trojuholník obrátený. */
  const PPM = 64, SM = [['+z', 0, 1, 1], ['-z', 0, 1, -1], ['+y', 0, 2, 1], ['+x', 2, 1, 1], ['-x', 2, 1, -1]];   // [smer, os u, os v, strana]
  function vypln(px, w, h, kol) {                        // prázdne pixely okolo obrysu dostanú farbu suseda, aby na hranách nepresvitalo pozadie
    for (let r = 0; r < kol; r++) { const src = px.slice(); let n = 0;
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const o = (y * w + x) * 4; if (src[o + 3]) continue; let c = 0, a = 0, b = 0, d = 0;
        for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const X = x + i, Y = y + j; if (X < 0 || Y < 0 || X >= w || Y >= h) continue; const q = (Y * w + X) * 4; if (src[q + 3]) { a += src[q]; b += src[q + 1]; d += src[q + 2]; c++; } }
        if (c) { px[o] = a / c; px[o + 1] = b / c; px[o + 2] = d / c; px[o + 3] = 255; n++; } }
      if (!n) break; }
  }
  async function atlas(prim, m) {
    const tex = m.getBaseColorTexture(), UV = prim.getAttribute('TEXCOORD_0').getArray(), P = prim.getAttribute('POSITION').getArray(), ix = prim.getIndices(), I = ix ? ix.getArray() : Uint32Array.from({ length: P.length / 3 }, (_, i) => i), sharp = require('sharp');
    const { data, info } = await sharp(Buffer.from(tex.getImage())).ensureAlpha().raw().toBuffer({ resolveWithObject: true }), mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
    for (let i = 0; i < P.length; i += 3) for (let k = 0; k < 3; k++) { mn[k] = Math.min(mn[k], P[i + k]); mx[k] = Math.max(mx[k], P[i + k]); }
    const Q = 2, cells = SM.map(([n, u, v, s]) => { const w = Math.ceil((mx[u] - mn[u]) * PPM) + 4, h = Math.ceil((mx[v] - mn[v]) * PPM) + 4; return { n, u, v, s, os: 3 - u - v, w, h }; });
    let W = 0, H = 0; cells.slice(0, 3).forEach((c) => { c.x = 0; c.y = H; H += c.h; W = Math.max(W, c.w); }); let y2 = 0; cells.slice(3).forEach((c) => { c.x = W; c.y = y2; y2 += c.h; }); W += Math.max(...cells.slice(3).map((c) => c.w)); H = Math.max(H, y2);
    const out = Buffer.alloc(W * H * 4);
    for (const c of cells) {
      const w = c.w * Q, h = c.h * Q, z = new Float32Array(w * h).fill(-1e9), px = Buffer.alloc(w * h * 4), X = (i) => ((P[i * 3 + c.u] - mn[c.u]) * PPM + 2) * Q, Y = (i) => ((mx[c.v] - P[i * 3 + c.v]) * PPM + 2) * Q;
      for (let f = 0; f < I.length; f += 3) {
        const a = I[f], b = I[f + 1], d = I[f + 2], ax = X(a), ay = Y(a), bx = X(b), by = Y(b), dx = X(d), dy = Y(d), det = (bx - ax) * (dy - ay) - (dx - ax) * (by - ay); if (Math.abs(det) < 1e-9) continue;
        const x0 = Math.max(0, Math.floor(Math.min(ax, bx, dx))), x1 = Math.min(w - 1, Math.ceil(Math.max(ax, bx, dx))), y0 = Math.max(0, Math.floor(Math.min(ay, by, dy))), y1 = Math.min(h - 1, Math.ceil(Math.max(ay, by, dy)));
        for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
          const qx = x + 0.5 - ax, qy = y + 0.5 - ay, t = (qx * (dy - ay) - (dx - ax) * qy) / det, s = ((bx - ax) * qy - qx * (by - ay)) / det, r = 1 - t - s; if (t < -1e-6 || s < -1e-6 || r < -1e-6) continue;
          const zz = c.s * (P[a * 3 + c.os] * r + P[b * 3 + c.os] * t + P[d * 3 + c.os] * s), o = y * w + x; if (zz <= z[o]) continue; z[o] = zz;
          const uu = UV[a * 2] * r + UV[b * 2] * t + UV[d * 2] * s, vv = UV[a * 2 + 1] * r + UV[b * 2 + 1] * t + UV[d * 2 + 1] * s, tx = Math.min(info.width - 1, Math.floor((uu - Math.floor(uu)) * info.width)), ty = Math.min(info.height - 1, Math.floor((vv - Math.floor(vv)) * info.height)), q = (ty * info.width + tx) * 4;
          px[o * 4] = data[q]; px[o * 4 + 1] = data[q + 1]; px[o * 4 + 2] = data[q + 2]; px[o * 4 + 3] = 255;
        }
      }
      vypln(px, w, h, 10);
      const sm = await sharp(px, { raw: { width: w, height: h, channels: 4 } }).resize(c.w, c.h, { kernel: 'lanczos3' }).raw().toBuffer(); for (let i = 3; i < sm.length; i += 4) sm[i] = sm[i] > 200 ? 255 : 0; vypln(sm, c.w, c.h, 400);
      for (let y = 0; y < c.h; y++) sm.copy(out, ((c.y + y) * W + c.x) * 4, y * c.w * 4, (y + 1) * c.w * 4);
    }
    return { cells, mn, mx, W, H, img: await sharp(out, { raw: { width: W, height: H, channels: 4 } }).removeAlpha().webp({ quality: 82, effort: 6 }).toBuffer() };
  }
  /* zjednodušená sieť skenu: trojuholník patrí pohľadu, ku ktorému je najviac obrátený; na rozhraní pohľadov sa vrcholy zdvoja */
  function zatlas(doc, A) {
    const buf = doc.getRoot().listBuffers()[0], tx = doc.createTexture('atlas').setImage(A.img).setMimeType('image/webp'); doc.createExtension(ALL_EXTENSIONS.find((e) => e.EXTENSION_NAME === 'EXT_texture_webp')).setRequired(true);
    doc.getRoot().listMeshes().forEach((mesh) => mesh.listPrimitives().forEach((prim) => {
      const P = prim.getAttribute('POSITION').getArray(), I = prim.getIndices().getArray(), n = P.length / 3, N = new Float32Array(n * 3), face = [];
      for (let f = 0; f < I.length; f += 3) {
        const [a, b, d] = [I[f] * 3, I[f + 1] * 3, I[f + 2] * 3], e = [0, 1, 2].map((k) => P[b + k] - P[a + k]), g = [0, 1, 2].map((k) => P[d + k] - P[a + k]), c = [e[1] * g[2] - e[2] * g[1], e[2] * g[0] - e[0] * g[2], e[0] * g[1] - e[1] * g[0]];
        face.push(c); for (const i of [a, b, d]) for (let k = 0; k < 3; k++) N[i + k] += c[k];
      }
      const mapa = new Map(), po = [], no = [], uv = [], ind = [];
      for (let f = 0; f < I.length; f += 3) {
        const c = face[f / 3], l = Math.hypot(...c) || 1; let best = 0, bv = -9;
        A.cells.forEach((q, i) => { const v = c[q.os] / l * q.s + (q.n === '+y' ? -0.12 : 0); if (v > bv) { bv = v; best = i; } });
        const q = A.cells[best];
        for (let k = 0; k < 3; k++) {
          const i = I[f + k], key = i * 8 + best; let j = mapa.get(key);
          if (j === undefined) { j = po.length / 3; mapa.set(key, j); const L = Math.hypot(N[i * 3], N[i * 3 + 1], N[i * 3 + 2]) || 1; po.push(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]); no.push(N[i * 3] / L, N[i * 3 + 1] / L, N[i * 3 + 2] / L);
            uv.push((q.x + (P[i * 3 + q.u] - A.mn[q.u]) * PPM + 2) / A.W, (q.y + (A.mx[q.v] - P[i * 3 + q.v]) * PPM + 2) / A.H); }
          ind.push(j);
        }
      }
      const acc = (t, a) => doc.createAccessor().setType(t).setArray(a).setBuffer(buf);
      prim.setAttribute('POSITION', acc(Accessor.Type.VEC3, new Float32Array(po))).setAttribute('NORMAL', acc(Accessor.Type.VEC3, new Float32Array(no))).setAttribute('TEXCOORD_0', acc(Accessor.Type.VEC2, new Float32Array(uv))).setIndices(acc(Accessor.Type.SCALAR, new Uint32Array(ind)));
      prim.getMaterial().setBaseColorTexture(tx).setRoughnessFactor(0.55);
    }));
  }
  async function texColors(prim, m) {
    const tex = m.getBaseColorTexture(), uv = prim.getAttribute('TEXCOORD_0'); if (!tex || !uv) return null;
    const { data, info } = await require('sharp')(Buffer.from(tex.getImage())).blur(2).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
    const n = uv.getCount(), a = new Float32Array(n * 3), c = m.getBaseColorFactor(), t = [0, 0];
    for (let i = 0; i < n; i++) {
      uv.getElement(i, t); const x = Math.min(info.width - 1, Math.floor((t[0] - Math.floor(t[0])) * info.width)), y = Math.min(info.height - 1, Math.floor((t[1] - Math.floor(t[1])) * info.height)), o = (y * info.width + x) * 4;
      for (let k = 0; k < 3; k++) a[i * 3 + k] = lin(data[o + k] / 255) * c[k];
    }
    return a;
  }
  async function bake(doc, ref) {
    let scan = false;
    const buf = doc.getRoot().listBuffers()[0], body = doc.createMaterial('telo').setBaseColorFactor([1, 1, 1, 1]).setRoughnessFactor(0.6).setMetallicFactor(0.05).setDoubleSided(true);
    const fill = (prim, rgb) => {
      const n = prim.getAttribute('POSITION').getCount(), a = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) { a[i * 3] = rgb[0]; a[i * 3 + 1] = rgb[1]; a[i * 3 + 2] = rgb[2]; }
      prim.setAttribute('COLOR_0', doc.createAccessor().setType(Accessor.Type.VEC3).setArray(a).setBuffer(buf));
    };
    for (const mesh of doc.getRoot().listMeshes()) for (const prim of mesh.listPrimitives()) {
      const m = prim.getMaterial(); if (!m) continue;
      if ((m.getExtras() || {}).vtex && !ref.length && doc.getRoot().listMeshes().length === 1) { ref.atlas = await atlas(prim, m); ['TEXCOORD_0', 'TEXCOORD_1', 'TANGENT', 'NORMAL', 'COLOR_0'].forEach((k) => { if (prim.getAttribute(k)) prim.setAttribute(k, null); }); prim.setMaterial(body); scan = true; continue; }
      const vt = (m.getExtras() || {}).vtex ? await texColors(prim, m) : null;
      if (vt) {                                          // farby a polohy si odložiť; sieť ide do zjednodušenia bez normál, UV a farieb
        ref.push({ pos: prim.getAttribute('POSITION').getArray().slice(), col: vt });
        ['TEXCOORD_0', 'TEXCOORD_1', 'TANGENT', 'NORMAL', 'COLOR_0'].forEach((k) => { if (prim.getAttribute(k)) prim.setAttribute(k, null); });
        prim.setMaterial(body); scan = true; continue;
      }
      ['TEXCOORD_0', 'TEXCOORD_1', 'TANGENT'].forEach((k) => { if (prim.getAttribute(k)) prim.setAttribute(k, null); });
      if (/^lak /.test(m.getName())) { m.listExtensions().forEach((x) => m.setExtension(x.extensionName, null)); m.setRoughnessFactor(Math.min(m.getRoughnessFactor(), 0.34)); fill(prim, [1, 1, 1]); continue; }   // lak: farba ostáva v materiáli, prehliadka ju mení
      const c = m.getBaseColorFactor(), e = m.getEmissiveFactor(), avg = (m.getExtras() || {}).avg; let rgb = avg ? avg.map((v, i) => v * c[i]) : [c[0], c[1], c[2]];   // skutočné modely: priemer textúry (real.py)
      if (c[3] < 0.98 || m.getAlphaMode() === 'BLEND') rgb = rgb.map((v, i) => v * 0.25 + [0.012, 0.018, 0.024][i]);
      rgb = rgb.map((v, i) => Math.min(1, v + e[i] * 0.6));
      fill(prim, rgb); prim.setMaterial(body);
    }
    /* rozšírenia nahradených materiálov (napr. KHR_materials_specular pri hobby495) prune() nezmaže a ich textúry by v ľahkom modeli ostali navyše */
    doc.getRoot().listMaterials().forEach((m) => { if (m !== body && !m.listParents().some((p) => p.propertyType === 'Primitive')) m.listExtensions().forEach((x) => x.dispose()); });
    return scan;
  }
  /* farba vrcholu zjednodušeného skenu = farba najbližšieho pôvodného vrcholu (mriežka 5 cm), potom normály */
  function recolor(doc, ref) {
    const C = 0.05, grid = new Map(), key = (x, y, z) => x + ',' + y + ',' + z;
    ref.forEach((r, ri) => { for (let i = 0; i < r.pos.length / 3; i++) { const k = key(Math.floor(r.pos[i * 3] / C), Math.floor(r.pos[i * 3 + 1] / C), Math.floor(r.pos[i * 3 + 2] / C)); (grid.get(k) || grid.set(k, []).get(k)).push(ri, i); } });
    const buf = doc.getRoot().listBuffers()[0];
    doc.getRoot().listMeshes().forEach((mesh) => mesh.listPrimitives().forEach((prim) => {
      if (prim.getAttribute('COLOR_0')) return;
      const P = prim.getAttribute('POSITION'), n = P.getCount(), a = new Float32Array(n * 3), p = [0, 0, 0];
      for (let i = 0; i < n; i++) {
        P.getElement(i, p); const gx = Math.floor(p[0] / C), gy = Math.floor(p[1] / C), gz = Math.floor(p[2] / C); let best = 1e9, bc = null;
        for (let r = 1; r <= 4 && !bc; r++) for (let dx = -r; dx <= r; dx++) for (let dy = -r; dy <= r; dy++) for (let dz = -r; dz <= r; dz++) {
          const l = grid.get(key(gx + dx, gy + dy, gz + dz)); if (!l) continue;
          for (let j = 0; j < l.length; j += 2) { const q = ref[l[j]].pos, o = l[j + 1] * 3, d = (q[o] - p[0]) ** 2 + (q[o + 1] - p[1]) ** 2 + (q[o + 2] - p[2]) ** 2; if (d < best) { best = d; bc = ref[l[j]].col.subarray(o, o + 3); } }
        }
        a.set(bc || [0.5, 0.5, 0.5], i * 3);
      }
      prim.setAttribute('COLOR_0', doc.createAccessor().setType(Accessor.Type.VEC3).setArray(a).setBuffer(buf));
      /* hladké normály na indexovanej sieti; normals() z gltf-transform robí ploché a sieť rozloží na samostatné trojuholníky
         (trend6817: 34 182 vrcholov namiesto ~6 000, 494 kB namiesto 128 kB). Bez indexov ich dopočíta prehliadka (kit.js geoOf). */
      const ix = prim.getIndices(); if (!ix) return;
      const I = ix.getArray(), Q = P.getArray(), N = new Float32Array(n * 3);
      for (let f = 0; f < I.length; f += 3) {
        const i0 = I[f] * 3, i1 = I[f + 1] * 3, i2 = I[f + 2] * 3, ax = Q[i1] - Q[i0], ay = Q[i1 + 1] - Q[i0 + 1], az = Q[i1 + 2] - Q[i0 + 2], bx = Q[i2] - Q[i0], by = Q[i2 + 1] - Q[i0 + 1], bz = Q[i2 + 2] - Q[i0 + 2];
        const nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx;   // dĺžka = 2 × plocha: väčší trojuholník váži viac
        for (const i of [i0, i1, i2]) { N[i] += nx; N[i + 1] += ny; N[i + 2] += nz; }
      }
      for (let i = 0; i < N.length; i += 3) { const l = Math.hypot(N[i], N[i + 1], N[i + 2]) || 1; N[i] /= l; N[i + 1] /= l; N[i + 2] /= l; }
      prim.setAttribute('NORMAL', doc.createAccessor().setType(Accessor.Type.VEC3).setArray(N).setBuffer(buf));
    }));
  }
  /* 23. 12. 2026: ľahký model zo skutočného auta. Priemer textúry robil zo sivej dodávky hrudu bez okien a z červenej strechy ružovú, hrubé zjednodušenie
     zas nechalo presvitať vnútro cez karosériu. Teraz: 1. každý trojuholník dostane farbu z textúry (veľký s viacerými farbami sa rozdelí), 2. z 65 smerov
     sa zistí, čo je zvonku vidieť, a vnútro sa zahodí, 3. farby sa zlúčia do malej palety, 4. až potom sa sieť zjednoduší (najviac o centimeter). */
  const GLS = [0.012, 0.018, 0.024], srgb = (v) => (v <= 0.0031308 ? v * 12.92 : 1.055 * Math.pow(Math.max(v, 0), 1 / 2.4) - 0.055);
  async function obal(doc) {
    const sharp = require('sharp'), img = new Map(), tri = [], col = [], lak = [], sklo = [], nrm = []; let lakM = null, diel = 0, H = 0;
    const obr = async (t) => { if (!img.has(t)) { const { data, info } = await sharp(Buffer.from(t.getImage())).ensureAlpha().raw().toBuffer({ resolveWithObject: true }); img.set(t, { d: data, w: info.width, h: info.height }); } return img.get(t); };
    for (const node of doc.getRoot().listNodes()) {
      const mesh = node.getMesh(); if (!mesh) continue; const M = node.getWorldMatrix();
      for (const prim of mesh.listPrimitives()) {
        const m = prim.getMaterial(), P = prim.getAttribute('POSITION'), N = prim.getAttribute('NORMAL'), VC = prim.getAttribute('COLOR_0'), I = prim.getIndices() ? prim.getIndices().getArray() : Uint32Array.from({ length: P.getCount() }, (_, i) => i);
        const tx = m.getBaseColorTexture(), inf = m.getBaseColorTextureInfo(), UV = tx && prim.getAttribute('TEXCOORD_' + (inf ? inf.getTexCoord() : 0)), T = UV ? await obr(tx) : null, f = m.getBaseColorFactor().slice(), e = m.getEmissiveFactor(), kov = m.getMetallicRoughnessTexture() ? 0 : m.getMetallicFactor() * Math.min(1, Math.max(...m.getBaseColorFactor().slice(0, 3)) * 1.6), jeLak = /^lak /.test(m.getName()), blend = m.getAlphaMode() === 'BLEND' || f[3] < 0.98;
        if (jeLak) lakM = m; diel++;
        if (!jeLak) for (let k = 0; k < 3; k++) f[k] *= 1 - 0.55 * kov;      // lesklý kov (disky, chróm) je bez odrazov okolia tmavší než jeho farba
        const pos = [], nor = [], v = [0, 0, 0, 0]; for (let i = 0; i < P.getCount(); i++) { P.getElement(i, v); pos.push([0, 1, 2].map((c) => M[c] * v[0] + M[4 + c] * v[1] + M[8 + c] * v[2] + M[12 + c])); H = Math.max(H, pos[i][1]); if (N) { N.getElement(i, v); nor.push([0, 1, 2].map((c) => M[c] * v[0] + M[4 + c] * v[1] + M[8 + c] * v[2])); } }
        const uvs = []; if (UV) for (let i = 0; i < UV.getCount(); i++) { UV.getElement(i, v); uvs.push([v[0], v[1]]); }
        const vzor = (u) => { const x = Math.min(T.w - 1, Math.floor((u[0] - Math.floor(u[0])) * T.w)), y = Math.min(T.h - 1, Math.floor((u[1] - Math.floor(u[1])) * T.h)), o = (y * T.w + x) * 4; return [lin(T.d[o] / 255), lin(T.d[o + 1] / 255), lin(T.d[o + 2] / 255), T.d[o + 3] / 255]; };
        const uloz = (p, n, c, a) => { tri.push(p[0][0], p[0][1], p[0][2], p[1][0], p[1][1], p[1][2], p[2][0], p[2][1], p[2][2]); nrm.push(...n[0], ...n[1], ...n[2]); col.push([c[0] * f[0] + e[0] * 0.6, c[1] * f[1] + e[1] * 0.6, c[2] * f[2] + e[2] * 0.6, blend ? a * f[3] : 1]); lak.push(jeLak ? 1 : 0); sklo.push(blend ? diel : 0); };
        const mix = (a, b) => a.map((q, i) => (q + b[i]) / 2);
        const del = (p, n, u, k, h) => {                    // farba z textúry; trojuholník cez viac farieb sa delí, kým nemá hranu do 5 cm
          const s = [[1 / 3, 1 / 3, 1 / 3], [0.7, 0.15, 0.15], [0.15, 0.7, 0.15], [0.15, 0.15, 0.7], [0.45, 0.45, 0.1], [0.1, 0.45, 0.45], [0.45, 0.1, 0.45]].map((b) => vzor([0, 1].map((q) => u[0][q] * b[0] + u[1][q] * b[1] + u[2][q] * b[2])));
          const av = [0, 1, 2, 3].map((q) => s.reduce((x, y) => x + y[q], 0) / s.length), hr = Math.max(...[[0, 1], [1, 2], [2, 0]].map(([a, b]) => Math.hypot(p[a][0] - p[b][0], p[a][1] - p[b][1], p[a][2] - p[b][2]))), roz = Math.max(...s.map((q) => Math.hypot(...[0, 1, 2].map((c) => srgb(q[c] * f[c]) - srgb(av[c] * f[c])))));
          if (h < 6 && hr > 0.05 && roz > 0.16) { const a = [mix(p[0], p[1]), mix(p[1], p[2]), mix(p[2], p[0])], b = [mix(n[0], n[1]), mix(n[1], n[2]), mix(n[2], n[0])], c = [mix(u[0], u[1]), mix(u[1], u[2]), mix(u[2], u[0])];
            del([p[0], a[0], a[2]], [n[0], b[0], b[2]], [u[0], c[0], c[2]], k, h + 1); del([a[0], p[1], a[1]], [b[0], n[1], b[1]], [c[0], u[1], c[1]], k, h + 1); del([a[2], a[1], p[2]], [b[2], b[1], n[2]], [c[2], c[1], u[2]], k, h + 1); del(a, b, c, k, h + 1); return; }
          uloz(p, n, [av[0] * k[0], av[1] * k[1], av[2] * k[2]], av[3]);
        };
        for (let t = 0; t < I.length; t += 3) {
          const i = [I[t], I[t + 1], I[t + 2]], p = i.map((q) => pos[q]), c = [0, 1, 2].map((k) => (p[1][(k + 1) % 3] - p[0][(k + 1) % 3]) * (p[2][(k + 2) % 3] - p[0][(k + 2) % 3]) - (p[1][(k + 2) % 3] - p[0][(k + 2) % 3]) * (p[2][(k + 1) % 3] - p[0][(k + 1) % 3])), l = Math.hypot(...c); if (l < 1e-10) continue;
          const n = N ? i.map((q) => nor[q]) : [c, c, c], k = [1, 1, 1]; if (VC) { k.fill(0); i.forEach((q) => { VC.getElement(q, v); for (let z = 0; z < 3; z++) k[z] += v[z] / 3; }); }
          if (UV) del(p, n, i.map((q) => uvs[q]), k, 0); else uloz(p, n, k, 1);
        }
      }
    }
    /* sklo: okná sú z diaľky tmavá plocha, farebné kryty svetiel ostanú farebné, číre kryty svetlometov sa vynechajú, aby bolo vidno svetlo pod nimi */
    const n = lak.length, von = new Uint8Array(n);
    for (let i = 0; i < n; i++) if (sklo[i]) { const c = col[i], a = c[3], far = c[0] > 0.08 && c[0] > 2 * c[2] && c[0] > 1.5 * c[1], y = (tri[i * 9 + 1] + tri[i * 9 + 4] + tri[i * 9 + 7]) / 3; if (far) col[i] = [c[0] * 0.9, c[1] * 0.9, c[2] * 0.9]; else if (a < 0.5 && y < 0.53 * H) von[i] = 1; else col[i] = [0, 1, 2].map((k) => GLS[k] + 0.06 * c[k]); }
    /* čo je vidieť zvonku */
    const vid = new Uint8Array(n), PX = 140, sm = []; for (const el of [4, 22, 45, 70]) for (let a = 0; a < 16; a++) { const h = el * Math.PI / 180, b = (a + (el === 22 || el === 70 ? 0.5 : 0)) * Math.PI / 8; sm.push([Math.cos(h) * Math.cos(b), Math.sin(h), Math.cos(h) * Math.sin(b)]); } sm.push([0.001, 1, 0]);
    for (const d of sm) {
      const dl = Math.hypot(...d), D = d.map((x) => x / dl), rl = Math.hypot(D[2], D[0]), R = [D[2] / rl, 0, -D[0] / rl], U = [D[1] * R[2] - D[2] * R[1], D[2] * R[0] - D[0] * R[2], D[0] * R[1] - D[1] * R[0]];
      const q = new Float32Array(n * 9); let u0 = 1e9, u1 = -1e9, v0 = 1e9, v1 = -1e9;
      for (let i = 0; i < n * 3; i++) { const x = tri[i * 3], y = tri[i * 3 + 1], z = tri[i * 3 + 2], u = (x * R[0] + y * R[1] + z * R[2]) * PX, w = (x * U[0] + y * U[1] + z * U[2]) * PX; q[i * 3] = u; q[i * 3 + 1] = w; q[i * 3 + 2] = x * D[0] + y * D[1] + z * D[2]; if (u < u0) u0 = u; if (u > u1) u1 = u; if (w < v0) v0 = w; if (w > v1) v1 = w; }
      const w = Math.ceil(u1 - u0) + 3, h = Math.ceil(v1 - v0) + 3, Z = new Float32Array(w * h).fill(-1e9);
      for (let i = 0; i < n; i++) { if (von[i]) continue; const o = i * 9, ax = q[o] - u0 + 1, ay = q[o + 1] - v0 + 1, az = q[o + 2], bx = q[o + 3] - u0 + 1, by = q[o + 4] - v0 + 1, bz = q[o + 5], cx = q[o + 6] - u0 + 1, cy = q[o + 7] - v0 + 1, cz = q[o + 8], det = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay); if (Math.abs(det) < 1e-7) continue;
        const x0 = Math.max(0, Math.floor(Math.min(ax, bx, cx))), x1 = Math.min(w - 1, Math.ceil(Math.max(ax, bx, cx))), y0 = Math.max(0, Math.floor(Math.min(ay, by, cy))), y1 = Math.min(h - 1, Math.ceil(Math.max(ay, by, cy)));
        for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const qx = x + 0.5 - ax, qy = y + 0.5 - ay, t = (qx * (cy - ay) - (cx - ax) * qy) / det, s = ((bx - ax) * qy - qx * (by - ay)) / det; if (t < -1e-4 || s < -1e-4 || t + s > 1.0001) continue; const zz = az + (bz - az) * t + (cz - az) * s, k = y * w + x; if (zz > Z[k]) Z[k] = zz; } }
      for (let i = 0; i < n; i++) { if (vid[i] || von[i]) continue; const o = i * 9, e1 = [0, 1, 2].map((k) => tri[o + 3 + k] - tri[o + k]), e2 = [0, 1, 2].map((k) => tri[o + 6 + k] - tri[o + k]), c = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]], cs = Math.abs(c[0] * D[0] + c[1] * D[1] + c[2] * D[2]) / (Math.hypot(...c) || 1); if (cs < 0.2) continue; const eps = 0.0015 + 0.75 / PX * Math.sqrt(1 - cs * cs) / cs;
        for (const b of [[1 / 3, 1 / 3], [0.2, 0.2], [0.6, 0.2], [0.2, 0.6]]) { const g = 1 - b[0] - b[1], x = Math.floor(q[o] * g + q[o + 3] * b[0] + q[o + 6] * b[1] - u0 + 1), y = Math.floor(q[o + 1] * g + q[o + 4] * b[0] + q[o + 7] * b[1] - v0 + 1), zz = q[o + 2] * g + q[o + 5] * b[0] + q[o + 8] * b[1]; if (zz >= Z[y * w + x] - eps) { vid[i] = 1; break; } } }
    }
    /* o jeden trojuholník ďalej, aby po zjednodušení nevznikli medzery medzi dielmi */
    const kl = (o) => Math.round(tri[o] * 4000) + ',' + Math.round(tri[o + 1] * 4000) + ',' + Math.round(tri[o + 2] * 4000), blizko = new Set(); for (let i = 0; i < n; i++) if (vid[i]) for (let k = 0; k < 3; k++) blizko.add(kl(i * 9 + k * 3));
    const ber = []; for (let i = 0; i < n; i++) if (!von[i] && (vid[i] || [0, 1, 2].filter((k) => blizko.has(kl(i * 9 + k * 3))).length >= 2)) ber.push(i);
    /* paleta: podobné odtiene do jednej farby, inak by každý švík farby bránil zjednodušeniu */
    const pal = [], pi = new Int32Array(n), pl = (i) => { const o = i * 9, a = [0, 1, 2].map((k) => tri[o + 3 + k] - tri[o + k]), b = [0, 1, 2].map((k) => tri[o + 6 + k] - tri[o + k]); return Math.hypot(a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]) / 2; };
    ber.map((i) => [i, pl(i)]).sort((a, b) => b[1] - a[1]).forEach(([i, S]) => { if (lak[i]) { pi[i] = -1; return; } const c = [0, 1, 2].map((k) => srgb(Math.min(1, col[i][k]))); let best = -1, bd = pal.length >= 28 ? 9 : 0.1; pal.forEach((p, j) => { const d = Math.hypot(c[0] - p.c[0], c[1] - p.c[1], c[2] - p.c[2]); if (d < bd) { bd = d; best = j; } }); if (best < 0) { best = pal.length; pal.push({ c, s: 0, r: [0, 0, 0] }); } const p = pal[best]; p.s += S; for (let k = 0; k < 3; k++) p.r[k] += Math.min(1, col[i][k]) * S; pi[i] = best; });
    const L = core.Document ? new core.Document() : null, buf = L.createBuffer(), scena = L.createScene(), siet = L.createMesh('auto'); scena.addChild(L.createNode('auto').setMesh(siet));
    const body = L.createMaterial('telo').setBaseColorFactor([1, 1, 1, 1]).setRoughnessFactor(0.5).setMetallicFactor(0.05).setDoubleSided(true); let spolu = 0;
    for (const jeL of [0, 1]) {
      const V = new Map(), po = [], no = [], co = [], ix = [];
      for (const i of ber) { if (lak[i] !== jeL) continue; const r = [0, 1, 2].map((k) => { const o = i * 9 + k * 3, key = kl(o) + ',' + pi[i], nn = [nrm[o], nrm[o + 1], nrm[o + 2]], l = Math.hypot(...nn) || 1; for (let c = 0; c < 3; c++) nn[c] /= l; const list = V.get(key) || V.set(key, []).get(key); let j = list.find((q) => { const g = Math.hypot(no[q * 3], no[q * 3 + 1], no[q * 3 + 2]) || 1; return (nn[0] * no[q * 3] + nn[1] * no[q * 3 + 1] + nn[2] * no[q * 3 + 2]) / g > 0.72; });
          if (j === undefined) { j = po.length / 3; list.push(j); po.push(tri[o], tri[o + 1], tri[o + 2]); no.push(0, 0, 0); if (jeL) co.push(1, 1, 1); else { const p = pal[pi[i]]; co.push(p.r[0] / p.s, p.r[1] / p.s, p.r[2] / p.s); } } for (let c = 0; c < 3; c++) no[j * 3 + c] += nn[c]; return j; }); if (r[0] !== r[1] && r[1] !== r[2] && r[0] !== r[2]) ix.push(...r); }
      if (!ix.length) continue; for (let j = 0; j < no.length; j += 3) { const l = Math.hypot(no[j], no[j + 1], no[j + 2]) || 1; no[j] /= l; no[j + 1] /= l; no[j + 2] /= l; }
      const PO = new Float32Array(po), NO = new Float32Array(no), ciel = Math.max(1200, Math.round(CIEL * ix.length / (ber.length * 3))) * 3;
      let [idx] = MeshoptSimplifier.simplifyWithAttributes(new Uint32Array(ix), PO, 3, NO, 3, [0.12, 0.12, 0.12], null, Math.min(ciel, ix.length), CHYBA, ['ErrorAbsolute', 'Prune']);
      if (idx.length > ciel * 1.25) [idx] = MeshoptSimplifier.simplifyWithAttributes(idx, PO, 3, NO, 3, [0.03, 0.03, 0.03], null, ciel, CHYBA * 1.5, ['ErrorAbsolute', 'Prune', 'Permissive']);   // dezén pneumatík a mriežky: druhý prechod smie zlúčiť aj hrany
      const mapa = new Map(), p2 = [], n2 = [], c2 = [], i2 = Uint32Array.from(idx, (j) => { let k = mapa.get(j); if (k === undefined) { k = mapa.size; mapa.set(j, k); p2.push(PO[j * 3], PO[j * 3 + 1], PO[j * 3 + 2]); n2.push(NO[j * 3], NO[j * 3 + 1], NO[j * 3 + 2]); c2.push(co[j * 3], co[j * 3 + 1], co[j * 3 + 2]); } return k; });
      const acc = (t, a) => L.createAccessor().setType(t).setArray(a).setBuffer(buf); let mt = body; if (jeL) mt = L.createMaterial(lakM.getName()).setBaseColorFactor(lakM.getBaseColorFactor()).setMetallicFactor(lakM.getMetallicFactor()).setRoughnessFactor(Math.min(lakM.getRoughnessFactor(), 0.34)).setDoubleSided(true);
      siet.addPrimitive(L.createPrimitive().setAttribute('POSITION', acc('VEC3', new Float32Array(p2))).setAttribute('NORMAL', acc('VEC3', new Float32Array(n2))).setAttribute('COLOR_0', acc('VEC3', new Float32Array(c2))).setIndices(acc('SCALAR', i2)).setMaterial(mt)); spolu += i2.length / 3;
    }
    L.setLogger(new Logger(Logger.Verbosity.ERROR)); return { doc: L, vidno: ber.length, farieb: pal.length, spolu };
  }
  const CIEL = opt('ciel', 9000), CHYBA = opt('chyba', 0.009);          // trojuholníkov na vozidlo, najväčšia odchýlka v metroch
  let bytes = 0, before = 0, after = 0;
  for (const id of ids) {
    const src = path.join(OUT, id + '.glb');
    if (!fs.existsSync(src)) { console.error('chýba ' + src + ' (najprv node kempy/build-catalog.js)'); process.exit(1); }
    const doc = await io.read(src), t0 = tris(doc);
    doc.setLogger(new Logger(Logger.Verbosity.ERROR));
    const textur = doc.getRoot().listMaterials().some((m) => m.getBaseColorTexture()), jeSken = doc.getRoot().listMaterials().some((m) => (m.getExtras() || {}).vtex);
    if (!jeSken) {
      let L, info; if (t0 < 6500 && textur) {                // jednoduchý model (Vito a z neho postavené MPV): kreslí sa celý, len s menšou textúrou
        const { textureCompress } = require('@gltf-transform/functions'); doc.getRoot().listMaterials().forEach((m) => { m.setNormalTexture(null).setMetallicRoughnessTexture(null).setOcclusionTexture(null); }); await doc.transform(dedup(), prune(), textureCompress({ encoder: require('sharp'), targetFormat: 'webp', resize: [512, 512], quality: 82 })); L = doc; info = 'celý, textúra 512 px';
      } else { const r = await obal(doc); L = r.doc; info = 'vidno ' + r.vidno + ', farieb ' + r.farieb; }
      await L.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium' })); const glb = Buffer.from(await io.writeBinary(L)), t1 = tris(L);
      fs.writeFileSync(path.join(DST, id + '.js'), 'Camp3D.model(' + JSON.stringify(id + '@s') + ',"' + glb.toString('base64') + '");\n'); bytes += Math.ceil(glb.length * 4 / 3); before += t0; after += t1;
      console.log(id.padEnd(14) + String(Math.round(t0)).padStart(7) + ' -> ' + String(Math.round(t1)).padStart(6) + ' trojuholníkov, ' + info + ', ' + Math.round(glb.length * 4 / 3 / 1024) + ' kB'); continue;
    }
    const ref = [], scan = await bake(doc, ref), ratio = scan && !argv.some((a) => a.startsWith('--ratio=')) ? (ref.atlas ? 0.035 : 0.05) : RATIO, error = scan && !argv.some((a) => a.startsWith('--error=')) ? (ref.atlas ? 0.035 : 0.02) : ERROR;   // sken má zbytočne hustú a zvlnenú sieť (≈ 90 000 trojuholníkov), pri 0,006 sa zjednodušovanie zastaví skoro
    if (scan) {                                          // sken: zjednodušiť podľa polohy, potom farby a normály
      await doc.transform(dedup(), flatten(), join({ keepNamed: false }), weld(), simplify({ simplifier: MeshoptSimplifier, ratio, error }));
      if (ref.atlas) zatlas(doc, ref.atlas); else recolor(doc, ref);
      await doc.transform(prune(), meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
    } else await doc.transform(dedup(), flatten(), join({ keepNamed: false }), weld(), simplify({ simplifier: MeshoptSimplifier, ratio, error }), prune(), meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
    const glb = Buffer.from(await io.writeBinary(doc)), t1 = tris(doc), prims = doc.getRoot().listMeshes().reduce((s, m) => s + m.listPrimitives().length, 0);
    fs.writeFileSync(path.join(DST, id + '.js'), 'Camp3D.model(' + JSON.stringify(id + '@s') + ',"' + glb.toString('base64') + '");\n');
    bytes += Math.ceil(glb.length * 4 / 3); before += t0; after += t1;
    console.log(id.padEnd(14) + String(Math.round(t0)).padStart(7) + ' -> ' + String(Math.round(t1)).padStart(6) + ' trojuholníkov, ' + prims + ' siete, ' + Math.round(glb.length * 4 / 3 / 1024) + ' kB');
  }
  console.log(ids.length + ' modelov, ' + Math.round(before) + ' -> ' + Math.round(after) + ' trojuholníkov, spolu ' + Math.round(bytes / 1024) + ' kB');
})().catch((e) => { console.error(e); process.exit(1); });
