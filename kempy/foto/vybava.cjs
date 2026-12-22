// Čo z lišty „Zariaďte si parcelu“ sa k vzorovej zostave na dané miesto už nezmestí: stránka to potom neponúkne.
// Skúša to tá istá izba parcely ako na webe (room.add v camp3d.js), nie odhad.
// node kempy/foto/vybava.cjs <slug>   ->   kempy/<slug>/fotky/z/vybava.json { zostava: { vec: [miesta, kam sa nezmestí] } }
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require(path.join(process.env.APPDATA, 'npm', 'node_modules', 'playwright'));
const slug = process.argv[2] || 'pullmann', ROOT = path.join(__dirname, '..', '..'), Z = path.join(ROOT, 'kempy', slug, 'fotky', 'z');
const KITS = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'zostavy.json'), 'utf8')), FITS = JSON.parse(fs.readFileSync(path.join(Z, 'zostavy.json'), 'utf8'));
const VECI = (k) => (/^karavan/.test(k) ? ['rally330', 'rally260', 'f45s260'] : /^obytne/.test(k) ? ['f45s350', 'f45s260'] : ['eventm']).concat(/-2$/.test(k) ? ['set2'] : /-4$/.test(k) ? ['set4', 'set6'] : ['set2', 'set4', 'set6'], ['mastertouch', 'bike29', 'loungers2']);
const TYP = { '.js': 'text/javascript', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png', '.glb': 'model/gltf-binary', '.hdr': 'application/octet-stream' };
const PAGE = '<!doctype html><meta charset="utf-8"><div id="h" style="position:fixed;inset:0"></div><script src="camp3d.js"></script>';
const srv = http.createServer((q, r) => { const p = decodeURIComponent(q.url.split('?')[0]), f = path.join(ROOT, p);
  if (p.endsWith('/_skuska.html')) { r.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' }); r.end(PAGE); return; }
  if (p.includes('..') || /katalog\/[ms]\//.test(p) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); r.end(); return; }   // modely netreba, stačia rozmery
  r.writeHead(200, { 'Content-Type': TYP[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
srv.listen(0, '127.0.0.1', async () => {
  const b = await chromium.launch({ channel: 'chrome', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 900, height: 700 } });
  p.on('pageerror', (e) => console.log('CHYBA', e.message)); await p.goto('http://127.0.0.1:' + srv.address().port + '/kempy/' + slug + '/_skuska.html');
  await p.evaluate(() => { window.S = { it: [] }; window.V = Camp3D.mount(document.getElementById('h'), { card: false, photos: true, lodge: true, catalogBase: '../katalog/', select() {}, book() {}, kit() {}, cats: () => [], cat: () => null, setCat() {}, legend: [], units: () => [], kits: () => [], info: () => null,
    layout: (id) => ({ parcel: null, def: true, items: S.it.map((x) => ({ id: x, host: -1 })) }), saveLayout() {} }); V.resume(); });
  await p.waitForFunction(() => V.state().ready, null, { timeout: 60000 });
  const out = {}, t0 = Date.now(); let n = 0;
  for (const k of Object.keys(FITS)) for (const id of FITS[k]) {
    const zle = await p.evaluate(([id, it, veci]) => { S.it = it; const r = []; for (const x of veci) { V.enterRoom(id); V.room.add(x); if (V.room.badCount()) r.push(x); V.leaveRoom(false); } return r; }, [id, KITS[k], VECI(k)]);
    n += VECI(k).length; zle.forEach((x) => { out[k] = out[k] || {}; (out[k][x] = out[k][x] || []).push(id); });
  }
  fs.writeFileSync(path.join(Z, 'vybava.json'), JSON.stringify(out)); console.log('skúšok', n, 'za', Math.round((Date.now() - t0) / 1000), 's'); console.log(Object.entries(out).map(([k, v]) => k + ': ' + Object.entries(v).map(([x, m]) => x + ' ' + m.join(' ')).join('; ')).join('\n') || 'všetko sa zmestí');
  await b.close(); srv.close();
});
