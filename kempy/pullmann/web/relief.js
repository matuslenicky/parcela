// Reliéf okolia: vyrenderovaný obraz položený späť na sieť terénu. V pokoji je to presne pôvodný obraz bod na bod,
// pri pohybe sa dá jemne nakloniť (kopce sa posunú viac než údolie), preto pôsobí ako model na stole. Bez WebGL ostáva plochý obraz.
const VS = `attribute vec3 p; uniform vec4 A, B, C, vid; uniform vec2 nak, hlb; uniform float z0; varying vec3 q;
void main() { vec4 X = vec4(p, 1.); q = vec3(dot(A, X), dot(B, X), dot(C, X)); vec4 Y = vec4(p.xy + (p.z - z0) * nak, p.z, 1.); vec3 c = vec3(dot(A, Y), dot(B, Y), dot(C, Y));
  gl_Position = vec4(c.x * vid.x + c.z * vid.y, c.y * vid.z + c.z * vid.w, c.z * hlb.x + hlb.y, c.z); }`;
const FS = `precision highp float; varying vec3 q; uniform sampler2D t; uniform vec4 vyr;
void main() { vec2 u = (q.xy / q.z - vyr.xy) / vyr.zw; if (u.x < 0. || u.y < 0. || u.x > 1. || u.y > 1.) discard; gl_FragColor = vec4(texture2D(t, u, -.45).rgb, 1.); }`;

/** obrázok dekódovaný mimo hlavného vlákna, aby pri nahrávaní do karty stránka nezamrzla */
export const nacitajObraz = async (url) => { const o = await fetch(url); if (!o.ok) throw new Error(url); return createImageBitmap(await o.blob(), { colorSpaceConversion: 'none' }); };

/** udaje = projekcia.json, vysky = Uint8Array mriežky okolia, obraz = sľub obrázka okolia, urovne = [{ n: zväčšenie, url: (x, y) => adresa }] dlaždice 512 px */
export function vytvorRelief(platno, udaje, vysky, { obraz, urovne = [], naZmenu }) {
  const O = udaje.okolie, V = O.vysky, ex = udaje.prevysenie, P = O.P, W = O.w, H = O.h, K = udaje.kemp;
  const kx = V.x0 + V.krok * V.w * .47, ky = V.y1 - V.krok * V.h * .55, z0 = K.vyska || 160;
  const gl = platno.getContext('webgl2', { antialias: true, alpha: true, premultipliedAlpha: true }) || platno.getContext('webgl', { antialias: true, alpha: true, premultipliedAlpha: true });
  const dl = new Map(); let cas = 0, zaklad = null; urovne.sort((a, b) => a.n - b.n);
  /** dlaždice, ktoré pri tomto zväčšení vidno; úroveň n sa pridá, keď by bola menej ostrá roztiahnutá viac než o štvrtinu; pas = [hore, dole] viditeľná časť plátna, len = iba najostrejšia potrebná úroveň (na sťahovanie) */
  function dlazdice(v, w, h, dpr, pas, len) {
    const o = [], U = urovne.filter((u, i) => v.s * dpr > (i ? urovne[i - 1].n : 1) * 1.25); for (const u of len ? U.slice(-1) : U) {
      const k = 512 / u.n, x0 = Math.max(0, Math.floor((v.x - w / 2 / v.s) / k)), x1 = Math.min(Math.ceil(W / k) - 1, Math.floor((v.x + w / 2 / v.s) / k)), y0 = Math.max(0, Math.floor((v.y + (pas[0] - h / 2) / v.s) / k)), y1 = Math.min(Math.ceil(H / k) - 1, Math.floor((v.y + (pas[1] - h / 2) / v.s) / k));
      for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) o.push({ u, x, y, k, id: u.n + '/' + x + '-' + y }); }
    return o;
  }
  function vezmi(d, hotovo) {
    let e = dl.get(d.id); if (!e) { e = { stav: 'caka' }; dl.set(d.id, e); nacitajObraz(d.u.url(d.x, d.y)).then((im) => { e.im = im; e.stav = 'ok'; hotovo?.(e, im); naZmenu?.(); }).catch(() => { e.stav = 'niet'; }); }
    e.naposledy = ++cas;
  }
  const hotove = (v, w, h, dpr) => dlazdice(v, w, h, dpr, [0, h]).map((d) => [d, dl.get(d.id)]).filter(([, e]) => { if (e?.stav !== 'ok') return false; e.naposledy = ++cas; return true; });
  function uprac(zmaz) { if (dl.size < 96) return; const s = [...dl].filter(([, e]) => e.stav === 'ok').sort((a, b) => a[1].naposledy - b[1].naposledy); for (const [id, e] of s.slice(0, dl.size - 76)) { zmaz?.(e); dl.delete(id); } }

  if (!gl) {                                                      // plochý obraz bez náklonu
    const x = platno.getContext('2d');
    return { plochy: true, pripraveny: obraz.then((im) => { zaklad = im; naZmenu?.(); }), zrus() {}, kresli(v, n, w, h, dpr, pas, kam = v) {
      x.setTransform(dpr, 0, 0, dpr, 0, 0); x.clearRect(0, 0, w, h); if (!zaklad) return; x.imageSmoothingQuality = 'high'; const X = (q) => (q - v.x) * v.s + w / 2, Y = (q) => (q - v.y) * v.s + h / 2; x.drawImage(zaklad, X(0), Y(0), W * v.s, H * v.s);
      for (const d of dlazdice(kam, w, h, dpr, pas, true)) vezmi(d); for (const [d, e] of hotove(v, w, h, dpr)) x.drawImage(e.im, X(d.x * d.k), Y(d.y * d.k), e.im.width / d.u.n * v.s + .5, e.im.height / d.u.n * v.s + .5); uprac(); } };
  }

  const G2 = typeof WebGL2RenderingContext !== 'undefined' && gl instanceof WebGL2RenderingContext;
  const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
  const pr = gl.createProgram(); gl.attachShader(pr, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(pr); gl.useProgram(pr);
  const U = Object.fromEntries(['A', 'B', 'C', 'vid', 'nak', 'hlb', 'z0', 't', 'vyr'].map((n) => [n, gl.getUniformLocation(pr, n)]));
  // sieť terénu: každý štvrtý uzol mriežky (400 m), súradnice okolo stredu, aby stačila presnosť grafickej karty
  const kr = 4, nx = Math.ceil((V.w - 1) / kr) + 1, ny = Math.ceil((V.h - 1) / kr) + 1, vr = new Float32Array(nx * ny * 3), px = new Float32Array(nx * ny * 2); let w0 = 1e9, w1 = 0;
  for (let j = 0, o = 0; j < ny; j++) for (let i = 0; i < nx; i++, o++) {
    const c = Math.min(i * kr, V.w - 1), r = Math.min(j * kr, V.h - 1), x = V.x0 + c * V.krok, y = V.y1 - r * V.krok, z = V.min + V.diel * vysky[r * V.w + c], w = P[8] * x + P[9] * y + P[10] * z + P[11];
    vr.set([x - kx, y - ky, z], o * 3); px[o * 2] = (P[0] * x + P[1] * y + P[2] * z + P[3]) / w; px[o * 2 + 1] = (P[4] * x + P[5] * y + P[6] * z + P[7]) / w; if (w < w0) w0 = w; if (w > w1) w1 = w;
  }
  const ix = new Uint16Array((nx - 1) * (ny - 1) * 6); for (let j = 0, o = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++, o += 6) { const a = j * nx + i, b = a + nx; ix.set([a, b, a + 1, a + 1, b, b + 1], o); }
  const vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, vr, gl.STATIC_DRAW); const lp = gl.getAttribLocation(pr, 'p'); gl.enableVertexAttribArray(lp); gl.vertexAttribPointer(lp, 3, gl.FLOAT, false, 0, 0);
  const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, ix, gl.STATIC_DRAW);
  // pre každú úroveň dlaždíc zoznam trojuholníkov, ktoré do dlaždice zasahujú
  const zoznamy = new Map();
  function zoznam(u) {
    if (zoznamy.has(u.n)) return zoznamy.get(u.n); const k = 512 / u.n, C = Math.ceil(W / k), R = Math.ceil(H / k), n = Array.from({ length: C * R }, () => []);
    for (let o = 0; o < ix.length; o += 3) {
      let a = 1e9, b = -1e9, c = 1e9, d = -1e9; for (let q = 0; q < 3; q++) { const X = px[ix[o + q] * 2], Y = px[ix[o + q] * 2 + 1]; if (X < a) a = X; if (X > b) b = X; if (Y < c) c = Y; if (Y > d) d = Y; }
      for (let y = Math.max(0, Math.floor(c / k)); y <= Math.min(R - 1, Math.floor(d / k)); y++) for (let x = Math.max(0, Math.floor(a / k)); x <= Math.min(C - 1, Math.floor(b / k)); x++) n[y * C + x].push(ix[o], ix[o + 1], ix[o + 2]);
    }
    const od = [], len = n.reduce((s, q) => s + q.length, 0), v = new Uint16Array(len); let s = 0; for (const q of n) { od.push([s, q.length]); v.set(q, s); s += q.length; }
    const buf = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, buf); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, v, gl.STATIC_DRAW); const z = { buf, od, C }; zoznamy.set(u.n, z); return z;
  }
  function textura(im) {
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, im);
    for (const e of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, e, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    if (G2) gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, G2 ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); return t;
  }
  const riadok = (i) => [P[i], P[i + 1], P[i + 2], P[i] * kx + P[i + 1] * ky + P[i + 3]], n = w0 * .8, f = w1 * 1.2;
  gl.uniform4fv(U.A, riadok(0)); gl.uniform4fv(U.B, riadok(4)); gl.uniform4fv(U.C, riadok(8)); gl.uniform1f(U.z0, z0); gl.uniform2f(U.hlb, (f + n) / (f - n), -2 * f * n / (f - n)); gl.uniform1i(U.t, 0);
  gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.clearColor(0, 0, 0, 0);
  let stratene = false; platno.addEventListener('webglcontextlost', (e) => { e.preventDefault(); stratene = true; });
  const pripraveny = obraz.then((im) => { zaklad = textura(im); naZmenu?.(); });
  return {
    plochy: false, pripraveny, z0,
    /** v = { x, y, s }: bod obrazu v strede plátna a zväčšenie, nak = [východ, sever], pas = viditeľná časť plátna, kam = cieľ preletu (dlaždice sa sťahujú len preň) */
    kresli(v, nak, w, h, dpr, pas, kam = v) {
      if (stratene || !zaklad) return; gl.viewport(0, 0, platno.width, platno.height); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.uniform4f(U.vid, 2 * v.s / w, -2 * v.x * v.s / w, -2 * v.s / h, 2 * v.y * v.s / h); gl.uniform2f(U.nak, nak[0], nak[1]);
      gl.uniform4f(U.vyr, 0, 0, W, H); gl.bindTexture(gl.TEXTURE_2D, zaklad); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.drawElements(gl.TRIANGLES, ix.length, gl.UNSIGNED_SHORT, 0);
      for (const d of dlazdice(kam, w, h, dpr, pas, true)) vezmi(d, (e, im) => { e.t = textura(im); e.w = im.width; e.h = im.height; im.close(); e.im = null; });
      for (const [d, e] of hotove(v, w, h, dpr)) {                  // sedia na základ bod na bod, položia sa naň bez prechodu
        const z = zoznam(d.u), [od, len] = z.od[d.y * z.C + d.x]; if (!len) continue;
        gl.uniform4f(U.vyr, d.x * d.k, d.y * d.k, e.w / d.u.n, e.h / d.u.n); gl.bindTexture(gl.TEXTURE_2D, e.t); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, z.buf); gl.drawElements(gl.TRIANGLES, len, gl.UNSIGNED_SHORT, od * 2);
      }
      uprac((e) => e.t && gl.deleteTexture(e.t));
    },
    zrus() { gl.getExtension('WEBGL_lose_context')?.loseContext(); },
  };
}
