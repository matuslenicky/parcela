// Z tipov (data/tipy.json) a z premietnutých pixelov (mapa/premietnute.json) urobí ľahký súbor data/okolie.json pre mapu v okolí:
// bod na obrázku okolie.webp, čiara trasy ako SVG a hotové odkazy na navigáciu.
//   node kempy/pullmann/web/_dielna/okolie.mjs
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const WEB = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), cit = (p) => JSON.parse(fs.readFileSync(path.join(WEB, p), 'utf8'));
const T = cit('data/tipy.json').tipy, P = cit('mapa/premietnute.json'), KEMP = [48.57639, 17.835], K = cit('mapa/projekcia.json').kemp.okolie;
export function rozbal(s) { const o = []; let i = 0, a = 0, b = 0; const n = () => { let v = 0, p = 0, c; do { c = s.charCodeAt(i++) - 63; v |= (c & 31) << p; p += 5; } while (c >= 32); return v & 1 ? ~(v >> 1) : v >> 1; }; while (i < s.length) { a += n(); b += n(); o.push([a / 1e5, b / 1e5]); } return o; }
const f5 = (v) => (+v).toFixed(5), r1 = (v) => Math.round(v * 10) / 10;
const dlzka = (g) => { let L = 0; const o = [0]; for (let i = 1; i < g.length; i++) { L += Math.hypot((g[i][0] - g[i - 1][0]) * 111.2, (g[i][1] - g[i - 1][1]) * 73.7); o.push(L); } return o; };
/** n bodov rovnomerne po trase, bez začiatku a konca */
function poTrase(g, n) { const L = dlzka(g), c = L[L.length - 1], o = []; for (let k = 1; k <= n; k++) { const kde = c * k / (n + 1), i = L.findIndex((v) => v >= kde); o.push(g[Math.max(1, i)]); } return o; }
const google = (ciel, sposob) => 'https://www.google.com/maps/dir/?api=1&destination=' + f5(ciel[0]) + ',' + f5(ciel[1]) + '&travelmode=' + sposob;
const zKempu = (ciel, sposob) => 'https://www.google.com/maps/dir/?api=1&origin=' + f5(KEMP[0]) + ',' + f5(KEMP[1]) + '&destination=' + f5(ciel[0]) + ',' + f5(ciel[1]) + '&travelmode=' + sposob;
const ll = (p) => f5(p[1]) + ',' + f5(p[0]);
/** Google na Slovensku trasu na bicykli nevie (overené 22. 12. 2026), preto bicykel a túry otvára Mapy.com */
const mapy = (od, cez, ciel, druh) => 'https://mapy.com/fnc/v1/route?mapset=outdoor&start=' + ll(od) + '&end=' + ll(ciel) + '&routeType=' + druh + (cez.length ? '&waypoints=' + cez.map(ll).join(';') : '');
const kluc = (id) => { const k = id.replace(/^(bicykel|pesi)-/, ''); return P.trasy[id] ? id : P.trasy[k] ? k : null; };
const von = T.map((t) => {
  const o = { id: t.id, typ: t.typ, druh: t.druh || t.typ, filtre: t.filtre, foto: t.foto || null, autor: t.foto && t.autor ? t.autor : undefined, naj: t.naj || 0, nar: t.nar };
  if (t.typ === 'miesto') {
    const p = P.miesta[t.id]; if (!p) console.log('bez bodu', t.id); o.b = p ? [p[0], p[1]] : null; o.auto = t.auto; if (t.bici && t.bici[0] >= 1 && t.bici[1] <= 200) o.bici = t.bici; o.web = t.web || null;
    o.nav = { auto: t.auto[0] >= .8 ? zKempu(t.bod, 'driving') : null, bicykel: t.auto[0] <= 32 ? mapy(KEMP, [], t.bod, 'bike_road') : null, peso: t.auto[0] <= 5 ? zKempu(t.bod, 'walking') : null };
  } else {
    const g = rozbal(t.geo), k = kluc(t.id), s = k ? P.trasy[k] : null; if (!s) console.log('bez čiary', t.id);
    o.d = (s || []).map((u) => { let d = ''; for (let i = 1; i < u.length; i += 2) d += (i === 1 ? 'M' : i === 3 ? 'L' : ' ') + r1(u[i]) + ' ' + r1(u[i + 1]); return [u[0], d]; });
    const body = (s || []).flatMap((u) => { const q = []; for (let i = 1; i < u.length; i += 2) q.push([u[i], u[i + 1]]); return q; }), z = body[0], naj = t.tvar === 'tam' ? body[body.length - 1] : body.reduce((a, b) => Math.hypot(b[0] - z[0], b[1] - z[1]) > Math.hypot(a[0] - z[0], a[1] - z[1]) ? b : a, z); o.b = naj;
    Object.assign(o, { km: t.km, min: t.min, hore: t.hore, tvar: t.tvar, auto: t.auto || null, profil: t.profil, pkm: t.pkm });
    const druh = t.typ === 'bicykel' ? (t.bic?.includes('cestný') ? 'bike_road' : 'bike_mountain') : 'foot_hiking', start = t.auto ? t.start : KEMP, koniec = t.tvar === 'tam' ? g[g.length - 1] : start;
    o.nav = { auto: t.auto ? zKempu(t.start, 'driving') : null, [t.typ === 'bicykel' ? 'bicykel' : 'peso']: mapy(start, poTrase(g, t.tvar === 'tam' ? 3 : Math.min(9, Math.max(4, Math.round(t.km / 4)))), koniec, druh) };
  }
  return o;
});
const popisy = (P.popisy || []).map((q) => ({ n: q.n, d: q.d, x: q.x, y: q.y, m: q.m, o: q.obyv }));
fs.writeFileSync(path.join(WEB, 'data', 'okolie.json'), JSON.stringify({ w: P.obraz[0], h: P.obraz[1], kemp: K, dlazdice: cit('mapa/projekcia.json').dlazdice.urovne, popisy, tipy: von }));
console.log(von.length, 'tipov', Math.round(fs.statSync(path.join(WEB, 'data', 'okolie.json')).size / 1024), 'kB; popisy', popisy.map((q) => q.n + ' ' + q.d).join(', '));
