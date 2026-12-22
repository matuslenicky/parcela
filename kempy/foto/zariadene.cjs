// Obrázky zariadenej parcely pre kartu „Zariaďte si parcelu“ na stránke pre hostí: stan, auto a stan, karavan a obytné auto so stolom, grilom a bicyklami.
// Kreslí ich tá istá prehliadka ako na webe (camp3d.js: záber miesta + modely z katalógu), bez čísla parcely, nič sa nedomaľúva.
// node kempy/foto/zariadene.cjs <slug>   ->   kempy/<slug>/fotky/z/zariadene-<s čím príde>.webp (720 × 372) a -s.webp (240 × 124)
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require(path.join(process.env.APPDATA, 'npm', 'node_modules', 'playwright'));
const slug = process.argv[2] || 'pullmann', ROOT = path.join(__dirname, '..', '..'), OUT = path.join(ROOT, 'kempy', slug, 'fotky', 'z'), W = 1080, H = 720, Q = Math.PI / 2;
/* miesto, smer záberu, výrez (px pri okne 1080 × 720) a veci: polohy v metroch od stredu parcely, x do strany, z k divákovi */
const SADY = { pullmann: { m: 'M15', k: 0, clip: [226, 118, 660, 341], veci: {
  stan: [['vail4', -1.3, -2.4], ['set4', 1.9, -0.2], ['mastertouch', 3, 1.5], ['loungers2', -0.9, 1.6, Q], ['bike29', -2.9, 1, Q], ['bike20', 2.3, -2.3]],
  autostan: [['vail4', -1.3, -2.4], ['octaviacombi', 2.5, -1.7, Q], ['set4', 0.3, 0.9], ['mastertouch', -1.9, 0.7], ['loungers2', 2.3, 2.4, Q], ['bike29', -2.9, 2, Q]],
  karavan: [['hobby495', 0.1, -3.1], ['rally330', { host: 0, slide: -0.6 }], ['set4', 1.9, 0.5], ['mastertouch', 3.1, -0.7], ['loungers2', -1.5, 1.7, Q], ['bike29', -2.9, 0.4, Q]],
  obytne: [['sunlightt58', 0.2, -3], ['f45s350', { host: 0, slide: 0 }], ['set4', 0.1, -0.4], ['mastertouch', 2.6, -0.6], ['loungers2', 2, 1.8, Q], ['bike29', -2.6, 0.6, 0.3], ['bike29', -2.5, 1.7, 0.2]],
} } };
const TYP = { '.js': 'text/javascript', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png', '.glb': 'model/gltf-binary', '.hdr': 'application/octet-stream' };
const PAGE = '<!doctype html><meta charset="utf-8"><style>html,body{margin:0}#h{position:fixed;inset:0;visibility:hidden}#h .c3,#h .c3-stage{position:absolute;inset:0}#h canvas{visibility:visible;display:block;position:absolute;inset:0;width:100%;height:100%}</style><div id="h"></div><script src="camp3d.js"></script>';
const srv = http.createServer((q, r) => { const p = decodeURIComponent(q.url.split('?')[0]), f = path.join(ROOT, p);
  if (p.endsWith('/_snimky.html')) { r.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' }); r.end(PAGE); return; }
  if (p.includes('..') || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); r.end(); return; }
  r.writeHead(200, { 'Content-Type': TYP[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
srv.listen(0, '127.0.0.1', async () => {
  const S0 = SADY[slug]; if (!S0) { console.error('pre kemp ' + slug + ' nie je zostavená sada'); process.exit(1); }
  const b = await chromium.launch({ channel: 'chrome', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 2 }), cdp = await p.context().newCDPSession(p);
  p.on('pageerror', (e) => console.log('CHYBA', e.message));
  await p.goto('http://127.0.0.1:' + srv.address().port + '/kempy/' + slug + '/_snimky.html');
  await p.evaluate(() => { window.S = { id: null, lay: null };
    window.V = Camp3D.mount(document.getElementById('h'), { card: false, photos: true, lodge: true, labels: false, catalogBase: '../katalog/', select() {}, book() {}, cats: () => [], cat: () => null, setCat() {}, legend: [], units: () => [],
      kits: () => (S.id && S.lay ? [{ key: 'k', unit: S.id, slot: 0, mid: true, layout: S.lay }] : []) }); V.resume(); });
  await p.waitForFunction(() => V.state().ready, null, { timeout: 60000 });
  for (const [kto, veci] of Object.entries(S0.veci)) {
    const items = veci.map(([id, x, z, rot]) => (typeof x === 'object' ? { id, side: 1, ...x } : { id, x, z, rot: rot || 0 }));
    const f = await p.evaluate(([id, k, it]) => { S.id = id; S.lay = { parcel: id, items: it }; if (V.state().solo) V.hideUnit(true); V.update(); V.showUnit(id, { k }); V.update(); return V.fit(id, S.lay); }, [S0.m, S0.k, items]);
    if (!f.ok) console.log(kto + ': nezmestí sa ' + f.bad.map((x) => x.n + ' (' + x.why + ')').join(', '));
    await p.waitForFunction(([id, n]) => { const s = V.state(), q = JSON.stringify([s.photo.id, s.photo.F, s.photo.uc, s.photo.vc]), same = window.lastQ === q; window.lastQ = q; return same && !s.photo.moving && s.photo.id === id && s.kits.loaded >= n; }, [S0.m, items.length], { timeout: 30000, polling: 350 });
    await p.waitForTimeout(500); const [x, y, w, h] = S0.clip;
    for (const [sirka, q, s] of [[720, 74, ''], [240, 70, '-s']]) {   // karta v paneli a malý obrázok na úvode
      const { data } = await cdp.send('Page.captureScreenshot', { format: 'webp', quality: q, clip: { x, y, width: w, height: h, scale: sirka / w } });
      const out = path.join(OUT, 'zariadene-' + kto + s + '.webp'); fs.writeFileSync(out, Buffer.from(data, 'base64')); console.log(path.basename(out), Math.round(fs.statSync(out).size / 1024) + ' kB');
    }
  }
  await b.close(); srv.close();
});
