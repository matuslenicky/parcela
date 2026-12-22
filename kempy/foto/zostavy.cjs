// Náhľady miest so zostavou hosťa (stan, auto a stan, karavan, obytné auto): stránka ich ukáže v ponuke skôr, než sa načíta 3D.
// Kreslí ich tá istá prehliadka ako na webe (camp3d.js: záber miesta + modely z katalógu), nič sa nedomaľúva.
// node kempy/foto/zostavy.cjs <slug> <výstup> [filter]   ->  <výstup>/<miesto>-<zostava>.png + zostavy.json {zostava: [miesta, kam sa zmestí]}
// Zostavy sú v kempy/zostavy.json: { kľúč: [id modelov z katalógu] }, rovnaký súbor číta aj stránka (build-demo.js).
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require(path.join(process.env.APPDATA, 'npm', 'node_modules', 'playwright'));
const [, , slug, OUT, FILT] = process.argv, ROOT = path.join(__dirname, '..', '..'), KITS = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'zostavy.json'), 'utf8'));
const camp = JSON.parse(fs.readFileSync(path.join(ROOT, 'kempy', slug, 'camp.json'), 'utf8')), W = 720, H = 480;
const TYP = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png', '.glb': 'model/gltf-binary', '.hdr': 'application/octet-stream' };
const PAGE = '<!doctype html><meta charset="utf-8"><style>html,body{margin:0}#h{position:fixed;inset:0;visibility:hidden}#h .c3,#h .c3-stage{position:absolute;inset:0}#h canvas{visibility:visible;display:block;position:absolute;inset:0;width:100%;height:100%}</style><div id="h"></div><script src="camp3d.js"></script>';
const srv = http.createServer((q, r) => { const p = decodeURIComponent(q.url.split('?')[0]), f = path.join(ROOT, p);
  if (p.endsWith('/_snimky.html')) { r.writeHead(200, { 'Content-Type': TYP['.html'] }); r.end(PAGE); return; }
  if (p.includes('..') || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); r.end(); return; }
  r.writeHead(200, { 'Content-Type': TYP[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
srv.listen(0, '127.0.0.1', async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch({ channel: 'chrome', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 2 });
  p.on('pageerror', (e) => console.log('CHYBA', e.message));
  await p.goto('http://127.0.0.1:' + srv.address().port + '/kempy/' + slug + '/_snimky.html');
  await p.evaluate(() => { window.S = { id: null, items: [] };
    window.V = Camp3D.mount(document.getElementById('h'), { card: false, photos: true, lodge: true, catalogBase: '../katalog/', select() {}, book() {}, cats: () => [], cat: () => null, setCat() {}, legend: [],
      units: () => (S.id ? [{ id: S.id, sel: true, on: true }] : []), kits: () => (S.id && S.items.length ? [{ key: 'k', unit: S.id, slot: 0, mid: true, layout: { items: S.items.map((id) => ({ id })) } }] : []) }); V.resume(); });
  await p.waitForFunction(() => V.state().ready, null, { timeout: 60000 });
  const fits = {}; let n = 0; const t0 = Date.now();
  for (const q of camp.parcels) {
    const zone = (camp.types[q.t] || {}).unit === 'zone', allow = (camp.types[q.t] || {}).allow || null;
    for (const [k, items] of Object.entries(KITS)) {
      if (k.startsWith('//')) continue; const need = k.split('-')[0];
      if (allow && !allow.includes(need)) continue;
      const ok = await p.evaluate(([id, it]) => { const f = V.fit(id, { items: it.map((x) => ({ id: x })) }); return !!(f && f.ok); }, [q.id, items]);
      if (!ok) continue; (fits[k] = fits[k] || []).push(q.id);
      if (FILT && !new RegExp(FILT).test(q.id + '-' + k)) continue;
      await p.evaluate(([id, it]) => { S.id = id; S.items = it; if (V.state().solo) V.hideUnit(true); V.update(); V.showUnit(id, { k: 0 }); V.update(); }, [q.id, items]);
      await p.waitForFunction(([id, m]) => { const s = V.state(); const q = JSON.stringify([s.photo.id, s.photo.F, s.photo.uc, s.photo.vc, s.cam]), same = window.lastQ === q; window.lastQ = q; return same && s.solo === id && s.photo.id === id && s.kits.loaded >= m; }, [q.id, items.length], { timeout: 30000, polling: 350 }).catch(() => console.log('čas', q.id, k));
      await p.waitForTimeout(350);
      await p.screenshot({ path: path.join(OUT, q.id.toLowerCase() + '-' + k + '.png') }); n++;
    }
  }
  fs.writeFileSync(path.join(OUT, 'zostavy.json'), JSON.stringify(fits)); console.log('obrázkov', n, 'za', Math.round((Date.now() - t0) / 1000), 's', Object.entries(fits).map(([k, v]) => k + ' ' + v.length).join(', '));
  await b.close(); srv.close();
});
