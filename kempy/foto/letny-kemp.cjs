// Kemp v plnej sezóne: prehľadový záber + zostavy hostí na miestach, nakreslí ich tá istá prehliadka ako na webe.
// node kempy/foto/letny-kemp.cjs <slug> <výstup.png> <šírka> <výška> [zoom] [posun x] [posun y] [smer 0-7] [hodina]
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require(path.join(process.env.APPDATA, 'npm', 'node_modules', 'playwright'));
const [, , slug, OUT, W, H, ZOOM, DX, DY, K, HOD] = process.argv, ROOT = path.join(__dirname, '..', '..');
const camp = JSON.parse(fs.readFileSync(path.join(ROOT, 'kempy', slug, 'camp.json'), 'utf8'));
const TYP = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png', '.glb': 'model/gltf-binary', '.hdr': 'application/octet-stream' };
const PAGE = '<!doctype html><meta charset="utf-8"><style>html,body{margin:0}#h{position:fixed;inset:0;visibility:hidden}#h .c3,#h .c3-stage{position:absolute;inset:0}#h canvas{visibility:visible;display:block;position:absolute;inset:0;width:100%;height:100%}</style><div id="h"></div><script src="camp3d.js"></script>';
/* zostavy: [model, na čom je pripojený, strana]; výber je pevný, obrázok vyjde vždy rovnako */
const Z = { K1: [['hobby495'], ['f45s350', 0], ['octaviacombi'], ['set4']], K2: [['hobby720'], ['rally390', 0], ['tiguan'], ['set2']], K3: [['troll530'], ['f45s260', 0], ['fabia'], ['bike29']], O1: [['caradoa464'], ['f45s450', 0], ['set4'], ['bike29'], ['bike29']], O2: [['hymerbml890'], ['f45s450', 0], ['set4']],
  O3: [['trend6817'], ['f45s350', 0], ['set2']], O4: [['summit600'], ['set2']], O5: [['sunlightt58'], ['f45s260', 0], ['loungers2']], S1: [['vail4'], ['passat'], ['set4']], S2: [['tent6'], ['touran'], ['eventm']], S3: [['bizon3'], ['bike29'], ['bike29']], S4: [['darwin3'], ['fiat500']], S5: [['arpenaz41'], ['jogger'], ['tarp3']], D1: [['marcopolo'], ['set2'], ['hammock']] };
const KDE = { XL1: 'K2', XL2: 'O2', L1: 'K1', L2: 'O1', L3: 'K2', L4: 'O2', L5: 'K1', L6: 'S2', L7: 'O1', L8: 'K3', M1: 'O3', M2: 'K1', M3: 'S1', M4: 'O5', M5: 'K1', M6: 'O1', M7: 'K3', M8: 'D1', M9: 'K1', M10: 'S5', M11: 'O3', M12: 'S1', M13: 'O4', M14: 'K1', M15: 'O1', M16: 'S2', M17: 'O5', M18: 'K1', M19: 'S1', M20: 'O3', M21: 'O1', M22: 'K1', M23: 'S2' };
const PLOCHY = { A: ['O4', 'D1', 'S1'], C: ['O5', 'D1', 'S4', 'O4'], D: ['O3'], B: ['S3', 'S4', 'S5'], G: ['S3', 'S1', 'S4', 'S3'], E: ['S3', 'S4'] };
const lay = (k) => ({ items: Z[k].map((q) => ({ id: q[0], host: q[1] === undefined ? -1 : q[1], side: 1 })) });
const kits = Object.entries(KDE).map(([u, k]) => ({ key: u, unit: u, slot: 0, layout: lay(k) })).concat(Object.entries(PLOCHY).flatMap(([u, l]) => l.map((k, i) => ({ key: u + i, unit: u, slot: i, layout: lay(k) }))));
const srv = http.createServer((q, r) => { const p = decodeURIComponent(q.url.split('?')[0]), f = path.join(ROOT, p);
  if (p.endsWith('/_snimky.html')) { r.writeHead(200, { 'Content-Type': TYP['.html'] }); r.end(PAGE); return; }
  if (p.includes('..') || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); r.end(); return; }
  r.writeHead(200, { 'Content-Type': TYP[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
srv.listen(0, '127.0.0.1', async () => {
  const b = await chromium.launch({ channel: 'chrome', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: +W / 2, height: +H / 2 }, deviceScaleFactor: 2 });
  p.on('pageerror', (e) => console.log('CHYBA', e.message));
  await p.goto('http://127.0.0.1:' + srv.address().port + '/kempy/' + slug + '/_snimky.html');
  await p.evaluate((ks) => { window.V = Camp3D.mount(document.getElementById('h'), { card: false, photos: true, lodge: true, catalogBase: '../katalog/', labels: false, select() {}, book() {}, cats: () => [], cat: () => null, setCat() {}, legend: [], units: () => [], kits: () => ks }); V.resume(); }, kits);
  await p.waitForFunction(() => V.state().ready, null, { timeout: 60000 }); await p.evaluate(() => V.update());
  await p.waitForFunction(() => { const s = V.state().kits; return s.items && s.loaded >= s.items; }, null, { timeout: 90000 }).catch(() => console.log('nie všetko sa načítalo'));
  for (let i = 0; i < (+K || 0); i++) { await p.evaluate(() => document.querySelector('[data-t="r"]').click()); await p.waitForTimeout(2600); }
  if (+HOD) { await p.evaluate((h) => V.setDay(h), +HOD); await p.waitForTimeout(5000); }
  if (+ZOOM > 1) { await p.mouse.move(+W / 4 + (+DX || 0), +H / 4 + (+DY || 0)); for (let i = 0; i < Math.round(Math.log(+ZOOM) / Math.log(1.12)); i++) { await p.mouse.wheel(0, -100); await p.waitForTimeout(120); } }
  await p.waitForTimeout(6000); await p.screenshot({ path: OUT }); console.log(JSON.stringify(await p.evaluate(() => V.state().kits)).slice(0, 300)); await b.close(); srv.close();
});
