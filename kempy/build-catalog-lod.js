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
  function bake(doc) {
    const buf = doc.getRoot().listBuffers()[0], body = doc.createMaterial('telo').setBaseColorFactor([1, 1, 1, 1]).setRoughnessFactor(0.6).setMetallicFactor(0.05).setDoubleSided(true);
    const fill = (prim, rgb) => {
      const n = prim.getAttribute('POSITION').getCount(), a = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) { a[i * 3] = rgb[0]; a[i * 3 + 1] = rgb[1]; a[i * 3 + 2] = rgb[2]; }
      prim.setAttribute('COLOR_0', doc.createAccessor().setType(Accessor.Type.VEC3).setArray(a).setBuffer(buf));
    };
    doc.getRoot().listMeshes().forEach((mesh) => mesh.listPrimitives().forEach((prim) => {
      const m = prim.getMaterial(); if (!m) return;
      ['TEXCOORD_0', 'TEXCOORD_1', 'TANGENT'].forEach((k) => { if (prim.getAttribute(k)) prim.setAttribute(k, null); });
      if (/^lak /.test(m.getName())) { m.listExtensions().forEach((x) => m.setExtension(x.extensionName, null)); m.setRoughnessFactor(Math.min(m.getRoughnessFactor(), 0.34)); fill(prim, [1, 1, 1]); return; }   // lak: farba ostáva v materiáli, prehliadka ju mení
      const c = m.getBaseColorFactor(), e = m.getEmissiveFactor(), avg = (m.getExtras() || {}).avg; let rgb = avg ? avg.map((v, i) => v * c[i]) : [c[0], c[1], c[2]];   // skutočné modely: priemer textúry (real.py)
      if (c[3] < 0.98 || m.getAlphaMode() === 'BLEND') rgb = rgb.map((v, i) => v * 0.25 + [0.012, 0.018, 0.024][i]);
      rgb = rgb.map((v, i) => Math.min(1, v + e[i] * 0.6));
      fill(prim, rgb); prim.setMaterial(body);
    }));
  }
  let bytes = 0, before = 0, after = 0;
  for (const id of ids) {
    const src = path.join(OUT, id + '.glb');
    if (!fs.existsSync(src)) { console.error('chýba ' + src + ' (najprv node kempy/build-catalog.js)'); process.exit(1); }
    const doc = await io.read(src), t0 = tris(doc);
    doc.setLogger(new Logger(Logger.Verbosity.ERROR));
    bake(doc);
    await doc.transform(dedup(), flatten(), join({ keepNamed: false }), weld(), simplify({ simplifier: MeshoptSimplifier, ratio: RATIO, error: ERROR }), prune(), meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
    const glb = Buffer.from(await io.writeBinary(doc)), t1 = tris(doc), prims = doc.getRoot().listMeshes().reduce((s, m) => s + m.listPrimitives().length, 0);
    fs.writeFileSync(path.join(DST, id + '.js'), 'Camp3D.model(' + JSON.stringify(id + '@s') + ',"' + glb.toString('base64') + '");\n');
    bytes += Math.ceil(glb.length * 4 / 3); before += t0; after += t1;
    console.log(id.padEnd(14) + String(Math.round(t0)).padStart(7) + ' -> ' + String(Math.round(t1)).padStart(6) + ' trojuholníkov, ' + prims + ' siete, ' + Math.round(glb.length * 4 / 3 / 1024) + ' kB');
  }
  console.log(ids.length + ' modelov, ' + Math.round(before) + ' -> ' + Math.round(after) + ' trojuholníkov, spolu ' + Math.round(bytes / 1024) + ' kB');
})().catch((e) => { console.error(e); process.exit(1); });
