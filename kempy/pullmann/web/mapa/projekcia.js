// Premietanie na vyrenderovanú mapu: zemepisná šírka a dĺžka -> pixel obrázka (a späť), s výškou terénu a so zakrytím kopcom.
//   import { nacitajMapu } from './mapa/projekcia.js';
//   const mapa = await nacitajMapu('./mapa/');
//   mapa.okolie.bod(48.79, 17.8973)          -> { x, y, vyska, vidno }          pixely základného obrázka okolie.webp (mapa.okolie.w × h)
//   mapa.okolie.ciara([[lon, lat], …])       -> [{ vidno, body: [[x, y], …] }]  trasa položená na terén, rozdelená na viditeľné a zakryté úseky
//   mapa.okolie.zem(x, y)                    -> { lat, lon, vyska } alebo null  (kam na zemi ukazuje pixel)
//   mapa.slovensko.pc.bod(…), mapa.slovensko.tel.bod(…)                          to isté pre úvodné snímky
// Iné rozlíšenie: vynásobte pixely pomerom šírok. Výrezy pre počítač a telefón sú v mapa.udaje.okolie.vyrezy.
const RAD = Math.PI / 180;

/** udaje = obsah projekcia.json, vysky = { okolie: Uint8Array, slovensko: Uint8Array } (riadok 0 = sever) */
export function vytvorMapu(udaje, vysky) {
  const Z = udaje.zobrazenie, ex = udaje.prevysenie;
  const t = (f) => { const s = Z.e * Math.sin(f); return Math.tan(Math.PI / 4 - f / 2) / Math.pow((1 - s) / (1 + s), Z.e / 2); };
  const doRoviny = (lat, lon) => { const r = Z.af * Math.pow(t(lat * RAD), Z.n), u = Z.n * (lon - Z.lon0) * RAD; return [r * Math.sin(u), Z.r0 - r * Math.cos(u)]; };
  const zRoviny = (x, y) => {
    const d = Z.r0 - y, q = Math.pow(Math.hypot(x, d) / Z.af, 1 / Z.n); let f = Math.PI / 2 - 2 * Math.atan(q);
    for (let i = 0; i < 4; i++) { const s = Z.e * Math.sin(f); f = Math.PI / 2 - 2 * Math.atan(q * Math.pow((1 - s) / (1 + s), Z.e / 2)); }
    return [f / RAD, Math.atan2(x, d) / Z.n / RAD + Z.lon0];
  };
  // výška povrchu modelu v metroch nad morom (bilineárne z mriežky)
  const teren = (g, a) => (x, y) => {
    const u = Math.min(Math.max((x - g.x0) / g.krok, 0), g.w - 1.001), v = Math.min(Math.max((g.y1 - y) / g.krok, 0), g.h - 1.001), i = u | 0, j = v | 0, p = u - i, q = v - j, k = j * g.w + i;
    return g.min + g.diel * ((a[k] * (1 - p) + a[k + 1] * p) * (1 - q) + (a[k + g.w] * (1 - p) + a[k + g.w + 1] * p) * q);
  };
  function pohlad(o, g, a) {
    const P = o.P, h = teren(g, a), [ox, oy, oz] = o.oko, hore = (g.min + g.diel * 255) * ex;
    const px = (x, y, z) => { const w = P[8] * x + P[9] * y + P[10] * z + P[11]; return [(P[0] * x + P[1] * y + P[2] * z + P[3]) / w, (P[4] * x + P[5] * y + P[6] * z + P[7]) / w]; };
    // od bodu smerom k oku: ak je terén vyššie než lúč, bod je za kopcom
    const vidno = (x, y, z) => {
      const dx = ox - x, dy = oy - y, d = Math.hypot(dx, dy), s = (oz - z * ex) / d, k = g.krok * .6; let r = z * ex + 6 * ex;
      for (let i = 1; i < 400; i++) { r += s * k; if (r > hore) return true; if (h(x + dx / d * i * k, y + dy / d * i * k) * ex > r) return false; }
      return true;
    };
    const bod = (lat, lon, nad = 0) => { const [x, y] = doRoviny(lat, lon), z = h(x, y) + nad, p = px(x, y, z); return { x: p[0], y: p[1], vyska: Math.round(z), vidno: vidno(x, y, z) }; };
    const ciara = (body, { nad = 0, krok = 80, presnost = .35 } = {}) => {
      const R = body.map(([lon, lat]) => doRoviny(lat, lon)), von = []; let u = null;
      const daj = (x, y) => { const z = h(x, y) + nad, v = vidno(x, y, z), p = px(x, y, z); if (!u || u.vidno !== v) { if (u) u.body.push(p); u = { vidno: v, body: [] }; von.push(u); } u.body.push(p); };
      R.forEach((b, i) => { if (!i) return daj(b[0], b[1]); const c = R[i - 1], n = Math.max(1, Math.ceil(Math.hypot(b[0] - c[0], b[1] - c[1]) / krok)); for (let j = 1; j <= n; j++) daj(c[0] + (b[0] - c[0]) * j / n, c[1] + (b[1] - c[1]) * j / n); });
      return von.map((q) => ({ vidno: q.vidno, body: zjednodus(q.body, presnost) }));
    };
    const zem = (X, Y) => {                                       // lúč z oka cez pixel, krokom po teréne a spresnením
      const I = o.inv, d = [0, 3, 6].map((i) => I[i] * X + I[i + 1] * Y + I[i + 2]); if (d[2] >= 0) return null;
      const f = (s) => [ox + d[0] * s, oy + d[1] * s, oz / ex + d[2] * s], z0 = (hore - oz) / ex / d[2], z1 = (g.min - oz / ex) / d[2], k = (z1 - z0) / 160;
      for (let s = z0; s <= z1 + k; s += k) { let p = f(s); if (h(p[0], p[1]) < p[2]) continue; let l = s - k, r = s; for (let i = 0; i < 18; i++) { const m = (l + r) / 2; p = f(m); if (h(p[0], p[1]) >= p[2]) r = m; else l = m; } p = f(r); const [lat, lon] = zRoviny(p[0], p[1]); return { lat, lon, vyska: Math.round(p[2]) }; }
      return null;
    };
    return { w: o.w, h: o.h, bod, ciara, zem };
  }
  const S = udaje.slovensko;
  return { udaje, doRoviny, zRoviny, okolie: pohlad(udaje.okolie, udaje.okolie.vysky, vysky.okolie), slovensko: { pc: pohlad(S.pc, S.vysky, vysky.slovensko), tel: pohlad(S.tel, S.vysky, vysky.slovensko) } };
}

/** zjednodušenie čiary (Douglas – Peucker) s presnosťou v pixeloch */
export function zjednodus(p, e) {
  if (p.length < 3) return p; const ok = new Uint8Array(p.length); ok[0] = ok[p.length - 1] = 1; const z = [[0, p.length - 1]];
  while (z.length) {
    const [a, b] = z.pop(), [x0, y0] = p[a], dx = p[b][0] - x0, dy = p[b][1] - y0, L = Math.hypot(dx, dy); let m = 0, k = 0;
    for (let i = a + 1; i < b; i++) { const d = L ? Math.abs((p[i][0] - x0) * dy - (p[i][1] - y0) * dx) / L : Math.hypot(p[i][0] - x0, p[i][1] - y0); if (d > m) { m = d; k = i; } }
    if (m > e) { ok[k] = 1; z.push([a, k], [k, b]); }
  }
  return p.filter((_, i) => ok[i]);
}

async function vyskyZObrazka(url, w, h) {
  const im = await createImageBitmap(await (await fetch(url)).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), c = document.createElement('canvas'); c.width = w; c.height = h;
  const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(im, 0, 0); const d = x.getImageData(0, 0, w, h).data, o = new Uint8Array(w * h); for (let i = 0; i < o.length; i++) o[i] = d[i * 4]; return o;
}

/** zaklad = adresa priečinka s projekcia.json (na konci lomka) */
export async function nacitajMapu(zaklad = './') {
  const udaje = await (await fetch(zaklad + 'projekcia.json')).json(), a = udaje.okolie.vysky, b = udaje.slovensko.vysky;
  const [okolie, slovensko] = await Promise.all([vyskyZObrazka(zaklad + a.subor, a.w, a.h), vyskyZObrazka(zaklad + b.subor, b.w, b.h)]);
  return vytvorMapu(udaje, { okolie, slovensko });
}
