// Údaje o miestach pre odporúčanie na stránke pre hostí: chôdza k sprchám, ihrisku, reštaurácii a recepcii, vzdialenosť od hlavnej cesty, tieň po hodinách.
// Všetko je zmerané z modelu kempu (camp.json) a z máp tieňov (fotky/fotky.json), nič sa neodhaduje ručne. Používa build-demo.js.
const fs = require('fs'), path = require('path');
module.exports = function (camp, dir) {
  const S = camp.pxPerM, d = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]) / S;
  const mid = (q) => [q.reduce((s, p) => s + p[0], 0) / q.length, q.reduce((s, p) => s + p[1], 0) / q.length];
  const seg = (p, a, b) => { const x = b[0] - a[0], y = b[1] - a[1], t = Math.max(0, Math.min(1, ((p[0] - a[0]) * x + (p[1] - a[1]) * y) / (x * x + y * y || 1))); return d(p, [a[0] + x * t, a[1] + y * t]); };
  const line = (p, pts) => Math.min(...pts.slice(1).map((q, i) => seg(p, pts[i], q)));
  const W = camp.walkTo; if (!W) return null;
  /* potok delí kemp: medzi brehmi sa ide len cez lávku (camp.json boxes mostík / lávka); 15 % navyše za zákruty chodníkov, zaokrúhlené na 10 m */
  const creek = camp.water[0].pts, bridges = camp.boxes.filter((b) => /most|lávka/i.test(b.name)).map((b) => b.c);
  const side = (p) => { let y = p[1], i = 0; while (i < creek.length - 2 && creek[i + 1][1] < y) i++; const a = creek[i], b = creek[i + 1], t = (y - a[1]) / (b[1] - a[1] || 1); return p[0] > a[0] + (b[0] - a[0]) * t; };
  const walk = (a, b) => Math.max(10, Math.round((side(a) === side(b) ? d(a, b) : Math.min(...bridges.map((m) => d(a, m) + d(m, b)))) * 1.15 / 10) * 10);
  const fj = path.join(dir, 'fotky', 'fotky.json'), T = fs.existsSync(fj) ? (JSON.parse(fs.readFileSync(fj, 'utf8')).tiene || null) : null;
  const road = camp.hedges.filter((h) => /plot pri ceste/.test(h.name)).map((h) => h.pts), out = {};
  for (const p of [...camp.parcels, ...(camp.lodges || [])]) {
    const c = p.pts ? mid(p.pts) : p.c, o = {};
    for (const [k, to] of Object.entries(W)) o[k] = walk(c, to);
    o.road = Math.round(Math.min(...road.map((q) => line(c, q))));
    const s = T && T.podiel && T.podiel[p.id]; if (s) o.sun = T.hodiny.map((h, i) => [h, s[i]]).filter((x) => x[0] % 100 === 0).map((x) => x[1]);   // tieň v % každú celú hodinu 6–20
    out[p.id] = o;
  }
  return out;
};
