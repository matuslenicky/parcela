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
  let bytes = 0, before = 0, after = 0;
  for (const id of ids) {
    const src = path.join(OUT, id + '.glb');
    if (!fs.existsSync(src)) { console.error('chýba ' + src + ' (najprv node kempy/build-catalog.js)'); process.exit(1); }
    const doc = await io.read(src), t0 = tris(doc);
    doc.setLogger(new Logger(Logger.Verbosity.ERROR));
    const ref = [], scan = await bake(doc, ref), ratio = scan && !argv.some((a) => a.startsWith('--ratio=')) ? 0.05 : RATIO, error = scan && !argv.some((a) => a.startsWith('--error=')) ? 0.02 : ERROR;   // sken má zbytočne hustú a zvlnenú sieť (≈ 90 000 trojuholníkov), pri 0,006 sa zjednodušovanie zastaví skoro
    if (scan) {                                          // sken: zjednodušiť podľa polohy, potom farby a normály
      await doc.transform(dedup(), flatten(), join({ keepNamed: false }), weld(), simplify({ simplifier: MeshoptSimplifier, ratio, error }));
      recolor(doc, ref);
      await doc.transform(prune(), meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
    } else await doc.transform(dedup(), flatten(), join({ keepNamed: false }), weld(), simplify({ simplifier: MeshoptSimplifier, ratio, error }), prune(), meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
    const glb = Buffer.from(await io.writeBinary(doc)), t1 = tris(doc), prims = doc.getRoot().listMeshes().reduce((s, m) => s + m.listPrimitives().length, 0);
    fs.writeFileSync(path.join(DST, id + '.js'), 'Camp3D.model(' + JSON.stringify(id + '@s') + ',"' + glb.toString('base64') + '");\n');
    bytes += Math.ceil(glb.length * 4 / 3); before += t0; after += t1;
    console.log(id.padEnd(14) + String(Math.round(t0)).padStart(7) + ' -> ' + String(Math.round(t1)).padStart(6) + ' trojuholníkov, ' + prims + ' siete, ' + Math.round(glb.length * 4 / 3 / 1024) + ' kB');
  }
  console.log(ids.length + ' modelov, ' + Math.round(before) + ' -> ' + Math.round(after) + ' trojuholníkov, spolu ' + Math.round(bytes / 1024) + ' kB');
})().catch((e) => { console.error(e); process.exit(1); });
