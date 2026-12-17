/* Rezervácia v 3D z hotových záberov (kempy/foto: pohlady.py určí kamery, zabery.py ich vyrenderuje v Blenderi, publikuj.py ich pripraví pre web).
   Kemp je prehľad z juhu (jeden záber + podrobné diely pre priblíženie), každé miesto má až 8 záberov dookola. Ku každému záberu patrí mapa výšok
   (výška bodu nad trávnikom), z ktorej sa pre každý pixel dá spočítať, kde v priestore leží. Kamera prehliadky preto stojí vždy presne tam, kde stála
   kamera záberu: posun a priblíženie len vyberajú časť obrazu (setViewOffset), takže živé vrstvy (farebné plochy parciel, čísla, veci hosťa v izbe
   parcely) sedia na obraze na pixel. Obraz zapisuje aj hĺbku, takže živú vec za živým plotom alebo pod korunou zakryje to, čo je pred ňou.
   Medzi zábermi (otočenie okolo parcely, prelet z prehľadu k parcele) sa kreslia oba zábery ako reliéf (mriežka posunutá podľa mapy výšok)
   z pohybujúcej sa kamery a prelínajú sa; pod nimi leží reliéf prehľadu, aby na okrajoch nebolo prázdne miesto.
   Súradnice: metre, x východ, y hore, z juh (ako main.js). Zábery sú štvorcové; u ide zľava, v zdola (textúry s flipY). */
import * as THREE from 'three';

const SCRIPT = typeof document !== 'undefined' && document.currentScript && document.currentScript.src;
const UP = new THREE.Vector3(0, 1, 0);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const ease = (t) => (t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const smooth = (a, b, t) => { const x = clamp((t - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
const lerp = (a, b, t) => a + (b - a) * t;
const D2R = Math.PI / 180;
const wrap = (a) => ((a % 360) + 540) % 360 - 180;           // uhol do [-180, 180)
const fwd = (a) => ((a % 360) + 360) % 360;                  // uhol do [0, 360)

function capture(eye, target, tan) {   // kamera záberu: poloha, smer, os doprava a nahor, otočenie pre three.js
  const E = new THREE.Vector3().fromArray(eye), T = new THREE.Vector3().fromArray(target);
  const f = T.clone().sub(E).normalize(), r = new THREE.Vector3().crossVectors(f, UP).normalize(), u = new THREE.Vector3().crossVectors(r, f);
  const Q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(r, u, f.clone().negate()));
  return { E, T, f, r, u, Q, tan };
}
function uvOf(c, p) {                  // bod v priestore -> [u, v, hĺbka] v zábere
  const dx = p.x - c.E.x, dy = p.y - c.E.y, dz = p.z - c.E.z, z = dx * c.f.x + dy * c.f.y + dz * c.f.z;
  return [((dx * c.r.x + dy * c.r.y + dz * c.r.z) / z / c.tan + 1) / 2, ((dx * c.u.x + dy * c.u.y + dz * c.u.z) / z / c.tan + 1) / 2, z];
}

/* ---------------- shadery */
const BACK_VS = `
uniform mat4 uInvProj, uCamWorld;
varying vec3 vRay;
void main() {
  vec4 p = uInvProj * vec4(position.xy, 1.0, 1.0);
  vRay = mat3(uCamWorld) * (p.xyz / p.w);
  gl_Position = vec4(position.xy, 0.0, 1.0);
}`;
/* uMode 0: jeden záber presne z jeho kamery (farba + hĺbka z mapy výšok); 1: zloženie dvoch prechodových obrazov (uA, uB) aj s ich hĺbkou */
const BACK_FS = `
uniform sampler2D uCol, uHgt, uT0, uT1, uT2, uT3, uA, uB, uDA, uDB;
uniform vec4 uTR0, uTR1, uTR2, uTR3;
uniform vec3 uE, uR, uU, uF;
uniform float uTan, uVmax, uDrop, uMix, uMode, uTiles;
uniform vec2 uRes;
uniform mat4 uViewProj;
varying vec3 vRay;
vec4 tile(sampler2D t, vec4 r, vec2 uv) {
  vec2 s = (uv - r.xy) / max(r.zw - r.xy, vec2(1e-6));
  vec3 c = texture2D(t, clamp(s, 0.0, 1.0)).rgb;
  float ok = (r.x >= 0.0 && s.x >= 0.0 && s.y >= 0.0 && s.x <= 1.0 && s.y <= 1.0) ? 1.0 : 0.0;
  return vec4(c, ok);
}
void main() {
  if (uMode > 0.5) {
    vec2 s = gl_FragCoord.xy / uRes;
    vec4 a = texture2D(uA, s), b = texture2D(uB, s);
    float wb = b.a * uMix, wa = a.a * (1.0 - uMix), w = wa + wb;
    vec3 col = w > 0.0001 ? (a.rgb * wa + b.rgb * wb) / w : vec3(0.62, 0.66, 0.58);
    float da = texture2D(uDA, s).r, db = texture2D(uDB, s).r;
    gl_FragDepth = ((uMix < 0.5 && a.a > 0.5) || b.a < 0.5) ? da : db;
    gl_FragColor = vec4(col, 1.0);
    return;
  }
  vec3 d = normalize(vRay);
  float z = dot(d, uF);
  vec2 uv = vec2(dot(d, uR), dot(d, uU)) / (max(z, 1e-4) * uTan) * 0.5 + 0.5;
  vec2 uc = clamp(uv, 0.0, 1.0);
  float outside = max(max(-uv.x, uv.x - 1.0), max(-uv.y, uv.y - 1.0));
  vec3 col = texture2D(uCol, uc).rgb;
  if (uTiles > 0.5) {
    vec4 q0 = tile(uT0, uTR0, uv), q1 = tile(uT1, uTR1, uv), q2 = tile(uT2, uTR2, uv), q3 = tile(uT3, uTR3, uv);
    col = mix(col, q0.rgb, q0.a); col = mix(col, q1.rgb, q1.a); col = mix(col, q2.rgb, q2.a); col = mix(col, q3.rgb, q3.a);
  }
  if (outside > 0.0) col = mix(col, textureLod(uCol, uc, 6.0).rgb * 0.94, smoothstep(0.0, 0.015, outside));   // mimo záberu: rozmazané pokračovanie okraja
  float hs = texture2D(uHgt, uc).r, h = uVmax * hs * hs - uDrop;
  float dep = 1.0;
  if (outside <= 0.0 && d.y < -0.004) {
    float t = (h - uE.y) / d.y;
    vec4 c = uViewProj * vec4(uE + d * t, 1.0);
    dep = clamp(c.z / c.w * 0.5 + 0.5, 0.0, 1.0);
  }
  gl_FragDepth = dep;
  gl_FragColor = vec4(col, 1.0);
}`;
/* reliéf záberu: mriežka v súradniciach obrazu, každý vrchol tam, kde bod zachytila kamera záberu (mapa výšok);
   trojuholníky cez skok v hĺbke (okraj koruny, strecha pred trávnikom) sa vynechajú, aby sa obraz neťahal ako záves */
const RELIEF_VS = `
uniform sampler2D uHgt;
uniform vec3 uE, uR, uU, uF;
uniform float uTan, uVmax, uStep;
varying vec2 vUv;
varying float vJump;
vec3 rec(vec2 q) {
  float s = textureLod(uHgt, q, 0.0).r, h = uVmax * s * s;
  vec3 d = normalize(uF + (q.x * 2.0 - 1.0) * uTan * uR + (q.y * 2.0 - 1.0) * uTan * uU);
  float t = d.y < -0.003 ? (h - uE.y) / d.y : 4000.0;
  return uE + d * min(t, 4000.0);
}
void main() {
  vUv = uv;
  vec3 p = rec(uv);
  vec3 a = rec(uv + vec2(uStep, 0.0)), b = rec(uv - vec2(uStep, 0.0)), c = rec(uv + vec2(0.0, uStep)), e = rec(uv - vec2(0.0, uStep));
  vJump = max(max(distance(a, p), distance(b, p)), max(distance(c, p), distance(e, p))) / max(distance(p, uE), 0.1);
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}`;
const RELIEF_FS = `
uniform sampler2D uCol;
uniform float uCut, uAlpha;
varying vec2 vUv;
varying float vJump;
void main() {
  if (vJump > uCut) discard;
  gl_FragColor = vec4(texture2D(uCol, vUv).rgb, uAlpha);   // alfa = dôvera: podklad z prehľadu (0,15) pri zložení ustúpi skutočným pixelom druhého záberu
}`;

/* o: { renderer, camera, man (camp.json fotky), free() -> {x0, y0, x1, y1} voľná časť plátna v css px (nezakrytá panelmi) } */
export function createPhotos(o) {
  const { renderer, camera, man } = o, canvas = renderer.domElement;
  const BASE = new URL(man.dir || 'fotky/', SCRIPT || location.href).href, EXT = man.ext || 'webp', VMAX = man.vmax || 40, TAN = man.tan || 0.75;
  const coarse = matchMedia('(pointer: coarse)').matches, calm = matchMedia('(prefers-reduced-motion: reduce)');
  /* ---------- zábery */
  const PO = man.prehlad, OV = capture(PO.eye, PO.ciel, PO.tan);
  OV.name = PO.img || 'kemp'; OV.res = PO.res || 2048; OV.near = 20; OV.far = 4000;
  const TILES = [];
  if (PO.diely) {
    const g = PO.diely;
    for (let j = 0; j < g.n; j++) for (let i = 0; i < g.n; i++) {
      const name = 'kemp-' + i + j; if (!(man.diely || []).includes(name)) continue;
      const x0 = g.x0 + i * g.px, y0 = g.y0 + j * g.px; TILES.push({ name, rect: [x0 / g.res, y0 / g.res, (x0 + g.px) / g.res, (y0 + g.px) / g.res] });
    }
  }
  const TRES = TILES.length ? PO.diely.res : OV.res;
  const PL = {};
  Object.keys(man.miesta || {}).forEach((id) => {
    const m = man.miesta[id]; if (!m.have || !m.have.length) return;
    const c = new THREE.Vector3(m.c[0], 0, m.c[1]), e0 = m.eye[0];
    const a0 = Math.atan2(e0[0] - c.x, -(e0[2] - c.z)) / D2R, dh = Math.hypot(e0[0] - c.x, e0[2] - c.z);
    const P = PL[id] = { id, c, a0, dh, h: e0[1], have: m.have.slice().sort((a, b) => a - b), caps: m.eye.map((e) => capture(e, [c.x, 0, c.z], TAN)) };
    P.caps.forEach((cp, k) => { cp.name = id.toLowerCase() + '-' + k; cp.near = Math.max(0.3, dh * 0.03); cp.far = dh * 40; });
  });
  const angOf = (P, k) => P.a0 + 45 * k;
  const eyeAt = (P, a) => new THREE.Vector3(P.c.x + Math.sin(a * D2R) * P.dh, P.h, P.c.z - Math.cos(a * D2R) * P.dh);

  /* ---------- textúry: farba s mipmapami (rozmazaný okraj, zmenšenie), mapa výšok bez nich */
  const loader = new THREE.TextureLoader(); loader.setCrossOrigin('anonymous');
  const aniso = Math.min(4, renderer.capabilities.getMaxAnisotropy());
  function texLoad(url, color) {
    return new Promise((ok, no) => loader.load(url, (t) => {
      try {
        t.colorSpace = THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.magFilter = THREE.LinearFilter;
        t.generateMipmaps = color; t.minFilter = color ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; t.anisotropy = color ? aniso : 1;
        t.needsUpdate = true; renderer.initTexture(t); ok(t);
      } catch (e) { no(e); }
    }, undefined, no));
  }
  const store = new Map(); let tick = 0;
  const KEEP = coarse ? 6 : 12;          // koľko záberov miest drží grafická karta (každý asi 11 MB)
  function get(name, height = true) {
    let s = store.get(name);
    if (!s) {
      s = { name, used: ++tick };
      s.p = Promise.all([texLoad(BASE + name + '.' + EXT, true), height ? texLoad(BASE + name + '.v.png', false) : null]).then(([col, hgt]) => { s.col = col; s.hgt = hgt; s.ok = true; return s; });
      s.p.catch(() => { if (store.get(name) === s) store.delete(name); });
      store.set(name, s);
      const old = [...store.values()].filter((x) => x.ok && /-\d$/.test(x.name)).sort((a, b) => a.used - b.used);
      while (old.length > KEEP) { const x = old.shift(); if (inUse(x.name)) continue; x.col.dispose(); if (x.hgt) x.hgt.dispose(); store.delete(x.name); }
    }
    s.used = ++tick; return s.p;
  }
  const have = (name) => { const s = store.get(name); return s && s.ok ? s : null; };

  /* výšky prehľadu aj v pamäti procesora: ťuk trafí to, čo je na obraze (strecha chatky, nie trávnik pod ňou).
     Ak sa obraz nedá prečítať (stránka otvorená z disku), nedá sa ani nahrať do WebGL: prehliadka ostane živá. */
  let hgtCpu = null;
  function cpuHeights(img) {
    const w = img.width, h = img.height, c = document.createElement('canvas'); c.width = w; c.height = h;
    const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0); const d = g.getImageData(0, 0, w, h).data, a = new Uint8Array(w * h);
    for (let i = 0; i < a.length; i++) a[i] = d[i * 4];
    hgtCpu = { a, w, h };
  }

  /* ---------- obraz na pozadí (celé plátno) */
  const U = {
    uCol: { value: null }, uHgt: { value: null }, uT0: { value: null }, uT1: { value: null }, uT2: { value: null }, uT3: { value: null },
    uTR0: { value: new THREE.Vector4(-1, 0, 0, 0) }, uTR1: { value: new THREE.Vector4(-1, 0, 0, 0) }, uTR2: { value: new THREE.Vector4(-1, 0, 0, 0) }, uTR3: { value: new THREE.Vector4(-1, 0, 0, 0) },
    uA: { value: null }, uB: { value: null }, uDA: { value: null }, uDB: { value: null },
    uE: { value: new THREE.Vector3() }, uR: { value: new THREE.Vector3() }, uU: { value: new THREE.Vector3() }, uF: { value: new THREE.Vector3() },
    uTan: { value: 1 }, uVmax: { value: VMAX }, uDrop: { value: 0.05 }, uMix: { value: 0 }, uMode: { value: 0 }, uTiles: { value: 0 },
    uRes: { value: new THREE.Vector2(1, 1) }, uViewProj: { value: new THREE.Matrix4() }, uInvProj: { value: new THREE.Matrix4() }, uCamWorld: { value: new THREE.Matrix4() },
  };
  const back = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: U, vertexShader: BACK_VS, fragmentShader: BACK_FS, depthTest: true, depthFunc: THREE.AlwaysDepth, depthWrite: true, toneMapped: false }));
  back.frustumCulled = false; back.renderOrder = -1e6; back.raycast = () => {}; back.name = 'fotka'; back.visible = false;

  /* ---------- reliéf pre prechody */
  const N = coarse ? 192 : 288, grid = new THREE.PlaneGeometry(1, 1, N, N);
  function reliefMat(cut, under) {
    const u = { uHgt: { value: null }, uCol: { value: null }, uE: { value: new THREE.Vector3() }, uR: { value: new THREE.Vector3() }, uU: { value: new THREE.Vector3() }, uF: { value: new THREE.Vector3() },
      uTan: { value: 1 }, uVmax: { value: VMAX }, uStep: { value: 1 / N }, uCut: { value: cut }, uAlpha: { value: under ? 0.15 : 1 } };
    return new THREE.ShaderMaterial({ uniforms: u, vertexShader: RELIEF_VS, fragmentShader: RELIEF_FS, side: THREE.DoubleSide, depthTest: !under, depthWrite: !under, toneMapped: false });
  }
  function setCap(u, cap, s) { u.uE.value.copy(cap.E); u.uR.value.copy(cap.r); u.uU.value.copy(cap.u); u.uF.value.copy(cap.f); u.uTan.value = cap.tan; u.uCol.value = s.col; u.uHgt.value = s.hgt; }
  const relA = new THREE.Mesh(grid, reliefMat(0.09, false)), relB = new THREE.Mesh(grid, reliefMat(0.09, false)), undA = new THREE.Mesh(grid, reliefMat(99, true)), undB = new THREE.Mesh(grid, reliefMat(99, true));
  [relA, relB, undA, undB].forEach((m) => { m.frustumCulled = false; });
  undA.renderOrder = undB.renderOrder = -1;
  const sceneA = new THREE.Scene(), sceneB = new THREE.Scene(); sceneA.add(undA, relA); sceneB.add(undB, relB);
  let rtA = null, rtB = null; const bsz = new THREE.Vector2();
  function targets() {
    renderer.getDrawingBufferSize(bsz); const w = Math.max(1, bsz.x), h = Math.max(1, bsz.y);
    if (rtA && rtA.width === w && rtA.height === h) return;
    [rtA, rtB].forEach((r) => { if (r) { r.depthTexture.dispose(); r.dispose(); } });
    const mk = () => { const r = new THREE.WebGLRenderTarget(w, h, { depthBuffer: true }); r.depthTexture = new THREE.DepthTexture(w, h); return r; };
    rtA = mk(); rtB = mk();
  }

  /* ---------- stav: kde kamera stojí a ktorú časť obrazu ukazuje.
     F = strana celého záberu v css px, (uc, vc) = bod záberu, ktorý leží v strede voľnej časti plátna, a = uhol kamery okolo miesta. */
  const st = { on: false, kind: 'o', id: null, k: 0, a: 0, F: 1000, uc: 0.5, vc: 0.5, fit: 0, fitAll: 0, tr: null, drag: null, last: null, back: null, size: '' };
  const vw = { cw: 1, ch: 1, fr: { x0: 0, y0: 0, x1: 1, y1: 1 } };
  function measure() { vw.cw = canvas.clientWidth || 1; vw.ch = canvas.clientHeight || 1; vw.fr = (o.free && o.free()) || { x0: 0, y0: 0, x1: vw.cw, y1: vw.ch }; }
  const fcx = () => (vw.fr.x0 + vw.fr.x1) / 2, fcy = () => (vw.fr.y0 + vw.fr.y1) / 2;
  const dpr = () => renderer.getPixelRatio();
  const capNow = () => (st.kind === 'o' ? OV : PL[st.id].caps[st.k]);
  function limits() {                   // najmenšia a najväčšia strana záberu na plátne
    if (st.kind === 'o') return [Math.min(Math.max(vw.cw, vw.ch), st.fitAll || 1e9) * 0.98, Math.max(vw.cw, TRES * 1.6 / dpr())];
    const f = st.fit || 1000; return [f * 0.8, Math.max(f * 1.25, Math.min(f * 2.6, 1440 * 2.4 / dpr()))];
  }
  /* výrez: záber pokryje celé plátno, ak je dosť veľký; inak aspoň voľnú časť; inak je v jej strede */
  function windowOf(F, uc, vc) {
    let x = uc * F - fcx(), y = (1 - vc) * F - fcy();
    const { x0, y0, x1, y1 } = vw.fr;
    if (F >= vw.cw) x = clamp(x, 0, F - vw.cw); else if (F >= x1 - x0) x = clamp(x, -x0, F - x1); else x = F / 2 - (x0 + x1) / 2;
    if (F >= vw.ch) y = clamp(y, 0, F - vw.ch); else if (F >= y1 - y0) y = clamp(y, -y0, F - y1); else y = F / 2 - (y0 + y1) / 2;
    return { x, y };
  }
  function settle() {                   // obmedzenia priblíženia a posunu; (uc, vc) podľa skutočného výrezu
    const [lo, hi] = limits(); st.F = clamp(st.F, lo, hi);
    const w = windowOf(st.F, st.uc, st.vc); st.uc = (w.x + fcx()) / st.F; st.vc = 1 - (w.y + fcy()) / st.F; return w;
  }
  /* póza kamery: poloha, otočenie, uhol záberu a výrez (z = F / výška plátna; sx, sy = kde je stred plátna v zábere, od jeho stredu) */
  function poseNow() {
    const w = settle(), ov = st.kind === 'o', P = ov ? null : PL[st.id];
    const E = ov ? OV.E.clone() : eyeAt(P, st.a), Q = ov ? OV.Q.clone() : capture(E.toArray(), P.c.toArray(), TAN).Q;
    return { E, Q, tan: ov ? OV.tan : TAN, z: st.F / vw.ch, sx: (w.x + vw.cw / 2) / st.F - 0.5, sy: (w.y + vw.ch / 2) / st.F - 0.5, near: ov ? OV.near : P.caps[0].near, far: ov ? OV.far : P.caps[0].far };
  }
  function putPose(p) {
    const F = p.z * vw.ch, x = (p.sx + 0.5) * F - vw.cw / 2, y = (p.sy + 0.5) * F - vw.ch / 2;
    camera.position.copy(p.E); camera.quaternion.copy(p.Q); camera.fov = 2 * Math.atan(p.tan) / D2R; camera.aspect = 1; camera.near = p.near; camera.far = p.far;
    camera.setViewOffset(F, F, x, y, vw.cw, vw.ch); camera.updateProjectionMatrix(); camera.updateMatrixWorld(); st.last = p;
  }
  function mixPose(a, b, t, arc) {
    return { E: arc ? arc(t) : a.E.clone().lerp(b.E, t), Q: new THREE.Quaternion().slerpQuaternions(a.Q, b.Q, t), tan: lerp(a.tan, b.tan, t), z: Math.exp(lerp(Math.log(a.z), Math.log(b.z), t)),
      sx: lerp(a.sx, b.sx, t), sy: lerp(a.sy, b.sy, t), near: Math.exp(lerp(Math.log(a.near), Math.log(b.near), t)), far: Math.max(a.far, b.far) };
  }
  /* čo je práve na obraze (aj uprostred prechodu): z toho začína ďalší prechod */
  function current() {
    const T = st.tr;
    if (T) { const t = clamp((performance.now() - T.t0) / T.dur, 0, 1), m = T.flat ? 0 : T.mix(t), cap = m < 0.5 ? T.ca : T.cb; return { pose: st.last || poseNow(), cap: cap || OV, s: have((cap || OV).name) }; }
    measure(); const cap = st.drag ? PL[st.id].caps[near2(PL[st.id], st.a).w < 0.5 ? near2(PL[st.id], st.a).a : near2(PL[st.id], st.a).b] : capNow();
    return { pose: poseNow(), cap, s: have(cap.name) };
  }
  /* prelet medzi prehľadom a miestom: vzdialenosť od miesta sa mení geometricky (miesto rastie rovnomerne, nie až na konci), smer sa otáča po guli */
  function zoomArc(C, A, B) {
    const a = A.clone().sub(C), b = B.clone().sub(C), da = a.length(), db = b.length(); a.normalize(); b.normalize();
    const q = new THREE.Quaternion().setFromUnitVectors(a, b);
    return (t) => a.clone().applyQuaternion(new THREE.Quaternion().slerp(q, t)).multiplyScalar(Math.exp(lerp(Math.log(da), Math.log(db), t))).add(C);
  }
  function run(T) { T.t0 = performance.now(); st.tr = T; }

  /* ---------- vykreslenie (main.js ho volá pred renderer.render) */
  function frame(now) {
    measure();
    if (st.kind === 'p' && st.fit) {                     // iná veľkosť plátna alebo voľnej časti: miesto sa znova zmestí
      const sig = Math.round(vw.fr.x1 - vw.fr.x0) + 'x' + Math.round(vw.fr.y1 - vw.fr.y0);
      if (sig !== st.size) { const f0 = st.fit; st.size = sig; st.fit = placeFit(PL[st.id], st.corners); if (f0) st.F *= st.fit / f0; }
    }
    const T = st.tr;
    if (T) {
      const t = calm.matches ? 1 : clamp((now - T.t0) / T.dur, 0, 1), p = mixPose(T.a, T.b, T.lin ? t : ease(t), T.arc);
      putPose(p);
      if (T.flat) { if (T.sa) single(T.ca, T.sa); else drawPair(T.ca, T.sa, null, null, 0); }
      else drawPair(T.ca, T.sa, T.cb, T.sb, T.mix(t));
      if (t >= 1) { st.tr = null; if (T.done) T.done(); }
      return;
    }
    if (st.drag && st.kind === 'p') {   // otáčanie ťahom: dva najbližšie zábery z pohybujúcej sa kamery
      const P = PL[st.id], n = near2(P, st.a); putPose(poseNow());
      if (n.w === 0 && have(P.caps[n.a].name)) { single(P.caps[n.a], have(P.caps[n.a].name)); return; }   // kým sa kamera nepohla, presný záber
      drawPair(P.caps[n.a], have(P.caps[n.a].name), P.caps[n.b], have(P.caps[n.b].name), n.w); return;
    }
    const cap = capNow(), s = have(cap.name); putPose(poseNow());
    if (s) single(cap, s); else drawPair(OV, have(OV.name), null, null, 0);
  }
  function single(cap, s) {
    U.uMode.value = 0; U.uCol.value = s.col; U.uHgt.value = s.hgt || (have(OV.name) || {}).hgt; U.uE.value.copy(cap.E); U.uR.value.copy(cap.r); U.uU.value.copy(cap.u); U.uF.value.copy(cap.f); U.uTan.value = cap.tan;
    let tiles = 0;
    if (cap === OV && TILES.length && camera.view && camera.view.fullHeight * dpr() > OV.res * 0.9) {   // priblížený prehľad: ostré diely, kde sú už načítané
      const want = visibleTiles();
      TILES.forEach((t, i) => {
        const r = U['uTR' + i].value, ts = have(t.name);
        if (want.includes(t) && !ts) get(t.name, false);
        if (ts) { U['uT' + i].value = ts.col; r.set(t.rect[0], t.rect[1], t.rect[2], t.rect[3]); tiles = 1; } else r.set(-1, 0, 0, 0);
      });
    }
    U.uTiles.value = tiles; sync();
  }
  function visibleTiles() {              // diely, ktoré zasahujú do plátna
    const v = camera.view, F = v.fullHeight, u0 = v.offsetX / F, u1 = (v.offsetX + v.width) / F, v1 = 1 - v.offsetY / F, v0 = 1 - (v.offsetY + v.height) / F;
    return TILES.filter((t) => t.rect[0] < u1 && t.rect[2] > u0 && t.rect[1] < v1 && t.rect[3] > v0);
  }
  function sync() {
    U.uInvProj.value.copy(camera.projectionMatrixInverse); U.uCamWorld.value.copy(camera.matrixWorld);
    U.uViewProj.value.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    renderer.getDrawingBufferSize(bsz); U.uRes.value.copy(bsz);
  }
  function drawPair(ca, sa, cb, sb, w) {   // dva zábery ako reliéf do vlastných obrazov, potom ich zloženie
    targets(); const ov = have(OV.name);
    const one = (rt, cap, s, rel, und) => {
      renderer.setRenderTarget(rt); renderer.setClearColor(0x000000, 0); renderer.clear(true, true, false);
      und.visible = !!ov && cap !== OV; if (und.visible) setCap(und.material.uniforms, OV, ov);
      rel.visible = !!(s && s.hgt); if (rel.visible) setCap(rel.material.uniforms, cap, s);
      renderer.render(rel.parent, camera);
    };
    const cc = renderer.getClearColor(new THREE.Color()), ca0 = renderer.getClearAlpha(), rt0 = renderer.getRenderTarget();
    const A = sa ? [ca, sa] : [OV, ov], B = cb && sb ? [cb, sb] : A;
    one(rtA, A[0], A[1], relA, undA); if (B !== A) one(rtB, B[0], B[1], relB, undB);
    renderer.setRenderTarget(rt0); renderer.setClearColor(cc, ca0);
    U.uMode.value = 1; U.uA.value = rtA.texture; U.uB.value = (B !== A ? rtB : rtA).texture; U.uDA.value = rtA.depthTexture; U.uDB.value = (B !== A ? rtB : rtA).depthTexture; U.uMix.value = B !== A ? w : 0; sync();
  }
  function near2(P, a) {                 // vyrenderované zábery tesne pred a za uhlom a a váha druhého
    const hv = P.have; if (hv.length === 1) return { a: hv[0], b: hv[0], w: 0 };
    let ia = 0, fa = 1e9, ib = 0, fb = 1e9;
    hv.forEach((k, i) => { const f = fwd(a - angOf(P, k)), g = fwd(angOf(P, k) - a); if (f < fa) { fa = f; ia = i; } if (g > 0 && g < fb) { fb = g; ib = i; } });
    if (fa < 1e-6) return { a: hv[ia], b: hv[ia], w: 0 };
    return { a: hv[ia], b: hv[ib], w: fa / (fa + fb) };
  }

  /* ---------- prehľad: výrez, ktorý ukáže dané body vo voľnej časti plátna */
  function fitPoints(cap, pts, pad) {
    let u0 = 1e9, u1 = -1e9, v0 = 1e9, v1 = -1e9; const p = new THREE.Vector3();
    pts.forEach((q) => { p.set(q[0], q[2] || 0, q[1]); const [u, v] = uvOf(cap, p); u0 = Math.min(u0, u); u1 = Math.max(u1, u); v0 = Math.min(v0, v); v1 = Math.max(v1, v); });
    const fw = Math.max(40, vw.fr.x1 - vw.fr.x0 - 2 * pad), fh = Math.max(40, vw.fr.y1 - vw.fr.y0 - 2 * pad);
    return { F: Math.min(fw / Math.max(1e-4, u1 - u0), fh / Math.max(1e-4, v1 - v0)), uc: (u0 + u1) / 2, vc: (v0 + v1) / 2 };
  }
  function winTo(F, uc, vc, jump, dur, done) {   // posun a priblíženie toho istého záberu (kamera stojí, obraz je stále presný)
    if (jump || calm.matches) { st.tr = null; st.F = F; st.uc = uc; st.vc = vc; settle(); if (done) done(); return; }
    const cur = current(), keep = { F: st.F, uc: st.uc, vc: st.vc }; st.F = F; st.uc = uc; st.vc = vc; const b = poseNow(), end = { F: st.F, uc: st.uc, vc: st.vc }; Object.assign(st, keep);
    run({ dur, flat: true, a: cur.pose, b, ca: capNow(), sa: have(capNow().name), done: () => { Object.assign(st, end); if (done) done(); } });
  }
  function corners(P, list) {            // rohy miesta a výška vecí na ňom
    const pts = list || [[P.c.x - 5, P.c.z - 5], [P.c.x + 5, P.c.z - 5], [P.c.x + 5, P.c.z + 5], [P.c.x - 5, P.c.z + 5]];
    return pts.flatMap((q) => [new THREE.Vector3(q[0], 0, q[1]), new THREE.Vector3(q[0], 2.6, q[1])]);
  }
  function extent(cap, pts) {            // šírka a výška miesta v zábere, súmerne okolo stredu záberu (stred miesta ostáva v strede voľnej časti)
    let du = 0, dv = 0; pts.forEach((p) => { const [u, v] = uvOf(cap, p); du = Math.max(du, Math.abs(u - 0.5)); dv = Math.max(dv, Math.abs(v - 0.5)); }); return [du * 2, dv * 2];
  }
  function placeFit(P, list) {           // strana záberu, pri ktorej sa miesto s kótami zmestí do voľnej časti vo všetkých pohľadoch
    const pts = corners(P, list), fw = Math.max(60, vw.fr.x1 - vw.fr.x0 - 24), fh = Math.max(60, vw.fr.y1 - vw.fr.y0 - 24);
    return Math.min(...P.have.map((k) => { const [w, h] = extent(P.caps[k], pts); return Math.min(fw / w, fh / h); }));
  }
  function bestK(P, list) {              // prvý pohľad: miesto čo najväčšie vo voľnej časti, pri podobnom skôr z juhu (odkiaľ je prehľad)
    const pts = corners(P, list), fw = Math.max(60, vw.fr.x1 - vw.fr.x0), fh = Math.max(60, vw.fr.y1 - vw.fr.y0);
    let best = P.have[0], bs = -1;
    P.have.forEach((k) => { const [w, h] = extent(P.caps[k], pts), s = Math.min(fw / w, fh / h) * (1 + 0.12 * Math.cos((angOf(P, k) - 180) * D2R)); if (s > bs) { bs = s; best = k; } });
    return best;
  }
  function nearestK(P, a) { let best = P.have[0], bd = 1e9; P.have.forEach((k) => { const d = Math.abs(wrap(a - angOf(P, k))); if (d < bd) { bd = d; best = k; } }); return best; }
  function preload(P, k) {               // susedné zábery dopredu, aby otáčanie nečakalo
    const i = P.have.indexOf(k), n = P.have.length; (coarse ? [1, -1] : [1, -1, 2, -2]).forEach((d) => { if (n > Math.abs(d)) get(P.caps[P.have[(i + d + n * 4) % n]].name); });
  }
  function inUse(name) { const T = st.tr; return !!((T && ((T.ca && T.ca.name === name) || (T.cb && T.cb.name === name))) || (st.kind === 'p' && PL[st.id] && PL[st.id].caps[st.k].name === name)); }
  function spinTo(P, k, dir) {           // dobeh otáčania na záber k oblúkom okolo miesta
    const a0 = st.a; let a1 = a0 + wrap(angOf(P, k) - a0); if (dir > 0 && a1 <= a0 + 1) a1 += 360; if (dir < 0 && a1 >= a0 - 1) a1 -= 360;
    const n0 = near2(P, a0), ca = P.caps[n0.w < 0.5 ? n0.a : n0.b];
    return get(P.caps[k].name).then(() => {
      if (st.kind !== 'p' || st.id !== P.id) return;
      measure(); const from = poseNow(); st.a = a1; const to = poseNow(); st.k = k;
      run({ dur: clamp(Math.abs(a1 - a0) * 10, 240, 760), a: from, b: to, ca, sa: have(ca.name), cb: P.caps[k], sb: have(P.caps[k].name),
        arc: (t) => eyeAt(P, lerp(a0, a1, t)), mix: (t) => smooth(0.1, 0.9, t), done: () => { st.a = angOf(P, k); preload(P, k); } });
    });
  }

  /* ---------- rozhranie pre main.js */
  const api = {
    base: BASE, get on() { return st.on; }, get kind() { return st.kind; }, get place() { return st.kind === 'p' ? st.id : null; }, get moving() { return !!st.tr || !!st.drag; },
    mesh: back, PL, has: (id) => !!PL[id],
    /* načíta prehľad (výšky aj do pamäte procesora); false = fotky sa nedajú použiť, prehliadka ostane živá */
    start() { return get(OV.name).then((s) => { cpuHeights(s.hgt.image); st.on = true; back.visible = true; return true; }).catch((e) => { console.warn('fotky kempu:', e && e.message); return false; }); },
    show(on) { back.visible = !!on && st.on; if (!on) { st.tr = null; st.drag = null; } },
    frame,
    /* prehľad: body [x, z, (výška)] sa zmestia do voľnej časti plátna; all = body celého kempu (dolná hranica oddialenia) */
    frameOverview(pts, opt = {}) {
      measure(); st.fitAll = fitPoints(OV, opt.all || pts, 12).F;
      const f = fitPoints(OV, pts, opt.pad != null ? opt.pad : 14);
      if (st.kind === 'p') { api.toOverview(pts, opt); return; }
      let F = f.F * (opt.zoom || 1); if (opt.atLeast) F = Math.max(F, st.F);
      winTo(F, f.uc, f.vc, !!opt.jump, opt.dur || 700);
    },
    /* posun prehľadu tak, aby bod (x, z) bol v strede voľnej časti; priblíženie ostáva */
    panOverview(x, z, jump) { if (st.kind !== 'o') return; measure(); const [u, v] = uvOf(OV, new THREE.Vector3(x, 0, z)); winTo(st.F, u, v, jump, 450); },
    /* miesto: prelet k jeho záberu. opt.corners = rohy miesta [[x, z], …], opt.k = konkrétny pohľad */
    toPlace(id, opt = {}) {
      const P = PL[id]; if (!P || !st.on) return Promise.resolve(false);
      measure();
      if (st.back && st.back.id === id && performance.now() - st.back.t < 450) {   // návrat hneď po odchode (izba -> žiadosť): bez preletu tam a späť
        Object.assign(st, st.back.st); st.tr = null; st.back = null; return Promise.resolve(true);
      }
      const want = opt.a != null ? nearestK(P, opt.a) : opt.k != null && P.have.includes(opt.k) ? opt.k : null;
      if (st.kind === 'p' && st.id === id && !st.tr) {
        if (want != null && want !== st.k) { if (opt.jump || calm.matches) { st.k = want; st.a = angOf(P, want); get(P.caps[want].name); preload(P, want); } else spinTo(P, want, 0); }
        return Promise.resolve(true);
      }
      st.corners = opt.corners || null;
      const k = want != null ? want : bestK(P, st.corners);
      const fromKind = st.kind;
      return get(P.caps[k].name).then((s) => {
        measure(); const cur = current();
        st.kind = 'p'; st.id = id; st.k = k; st.a = angOf(P, k); st.fit = placeFit(P, st.corners); st.size = ''; st.F = st.fit; st.uc = 0.5; st.vc = 0.5; st.drag = null; st.tr = null; st.back = null;
        const to = poseNow(); preload(P, k);
        if (opt.jump || calm.matches) return true;
        if (fromKind === 'o') {          // z prehľadu: najprv sa obraz priblíži k miestu (presne), potom prelet
          const keep = { kind: st.kind, id: st.id, k: st.k, a: st.a, F: st.F, uc: st.uc, vc: st.vc };
          st.kind = 'o'; st.id = null; const [u, v] = uvOf(OV, P.c), f = fitPoints(OV, corners(P, st.corners).map((p) => [p.x, p.z]), 14);
          st.F = Math.max(cur.pose.z * vw.ch, Math.min(f.F * 0.45, limits()[1])); st.uc = u; st.vc = v; const mid = poseNow(); Object.assign(st, keep);
          run({ dur: 380, flat: true, a: cur.pose, b: mid, ca: OV, sa: have(OV.name),
            done: () => run({ dur: 1000, a: mid, b: to, ca: OV, sa: have(OV.name), cb: P.caps[k], sb: s, arc: zoomArc(P.c, mid.E, to.E), mix: (t) => smooth(0.2, 0.8, t) }) });
        } else {
          const lift = Math.min(40, cur.pose.E.distanceTo(to.E) * 0.2), A = cur.pose.E.clone(), B = to.E.clone();
          run({ dur: 1100, a: cur.pose, b: to, ca: cur.cap, sa: cur.s, cb: P.caps[k], sb: s, arc: (t) => A.clone().lerp(B, ease(t)).setY(lerp(A.y, B.y, ease(t)) + Math.sin(Math.PI * t) * lift), mix: (t) => smooth(0.25, 0.85, t) });
        }
        return true;
      });
    },
    /* späť na prehľad: prelet nad miesto (presne v obraze prehľadu) a potom výrez s bodmi pts */
    toOverview(pts, opt = {}) {
      measure(); st.fitAll = fitPoints(OV, opt.all || pts, 12).F;
      if (st.kind !== 'p') { api.frameOverview(pts, opt); return; }
      const cur = current(), P = PL[st.id]; st.back = { id: st.id, t: performance.now(), st: { kind: 'p', id: st.id, k: st.k, a: st.a, F: st.F, uc: st.uc, vc: st.vc, fit: st.fit, corners: st.corners } };
      const f = fitPoints(OV, pts, 14), [u, v] = uvOf(OV, P.c), pf = fitPoints(OV, corners(P, st.corners).map((p) => [p.x, p.z]), 14);
      st.kind = 'o'; st.id = null; st.drag = null; st.tr = null;
      st.F = Math.min(pf.F * 0.45, limits()[1]); st.uc = u; st.vc = v; const mid = poseNow(), midS = { F: st.F, uc: st.uc, vc: st.vc };
      st.F = f.F * (opt.zoom || 1); st.uc = f.uc; st.vc = f.vc; poseNow(); const end = { F: st.F, uc: st.uc, vc: st.vc }; Object.assign(st, midS);
      if (opt.jump || calm.matches) { Object.assign(st, end); return; }
      run({ dur: 900, a: cur.pose, b: mid, ca: cur.cap, sa: cur.s, cb: OV, sb: have(OV.name), arc: zoomArc(P.c, cur.pose.E, mid.E), mix: (t) => smooth(0.2, 0.8, t),
        done: () => winTo(end.F, end.uc, end.vc, false, 520) });
    },
    rotate(dir) {                        // otočenie okolo miesta na susedný vyrenderovaný záber (dir > 0: kamera ide doľava, ako „Otočiť pohľad doľava“)
      if (st.kind !== 'p' || st.tr || st.drag) return; const P = PL[st.id], i = P.have.indexOf(st.k); if (P.have.length < 2) return;
      spinTo(P, P.have[(i + (dir > 0 ? 1 : -1) + P.have.length) % P.have.length], dir);
    },
    zoom(f, cx, cy) {                    // priblíženie okolo bodu plátna (css px); bez bodu okolo stredu voľnej časti
      if (!st.on || st.tr) return; measure();
      const px = cx != null ? cx : fcx(), py = cy != null ? cy : fcy(), w = windowOf(st.F, st.uc, st.vc);
      const u = (w.x + px) / st.F, v = 1 - (w.y + py) / st.F, [lo, hi] = limits(), F = clamp(st.F * f, lo, hi);
      st.F = F; st.uc = (u * F - px + fcx()) / F; st.vc = 1 - ((1 - v) * F - py + fcy()) / F; settle();
    },
    pan(dx, dy) { if (!st.on || st.tr || st.kind !== 'o') return; measure(); st.uc -= dx / st.F; st.vc += dy / st.F; settle(); },
    /* ťuk: bod na zemi pod prstom a bod na povrchu (strecha, koruna) podľa mapy výšok prehľadu */
    hit(clientX, clientY) {
      const r = canvas.getBoundingClientRect(), ndc = new THREE.Vector2((clientX - r.left) / r.width * 2 - 1, -((clientY - r.top) / r.height) * 2 + 1);
      const ray = new THREE.Raycaster(); ray.setFromCamera(ndc, camera); const d = ray.ray.direction, E = ray.ray.origin;
      if (d.y > -0.003) return null;
      const ground = E.clone().addScaledVector(d, -E.y / d.y); let surf = null;
      if (st.kind === 'o' && hgtCpu) {
        const [u, v] = uvOf(OV, E.clone().add(d)), x = Math.round(clamp(u, 0, 1) * (hgtCpu.w - 1)), y = Math.round((1 - clamp(v, 0, 1)) * (hgtCpu.h - 1));
        const s = hgtCpu.a[y * hgtCpu.w + x] / 255, h = VMAX * s * s; surf = E.clone().addScaledVector(d, (h - E.y) / d.y);
      }
      return { ground, surf };
    },
    /* ťahanie v pohľade na miesto otáča kamerou okolo neho (ako keby sa miesto chytilo); po pustení dobehne na najbližší záber */
    dragStart() { if (st.kind !== 'p' || st.tr) return false; st.drag = { a0: st.a, v: 0, t: performance.now() }; return true; },
    dragMove(dx) {
      const g = st.drag; if (!g) return; const P = PL[st.id], now = performance.now(), a = g.a0 + dx * 150 / Math.max(420, vw.cw);
      g.v = lerp(g.v, (a - st.a) / Math.max(8, now - g.t) * 1000, 0.5); g.t = now; st.a = a;
      const n = near2(P, a); [n.a, n.b].forEach((k) => { if (!have(P.caps[k].name)) get(P.caps[k].name); });
    },
    dragEnd() {
      const g = st.drag; if (!g) return; const P = PL[st.id]; st.drag = null;
      const a = st.a + (performance.now() - g.t < 120 ? clamp(g.v * 0.22, -50, 50) : 0);   // rýchly ťah dobehne ďalej
      spinTo(P, nearestK(P, a), 0);
    },
    preloadPlace(id, list) { const P = PL[id]; if (P && st.on) { measure(); get(P.caps[bestK(P, list)].name); } },
    state: () => ({ on: st.on, kind: st.kind, id: st.id, k: st.k, a: Math.round(st.a), F: Math.round(st.F), uc: +st.uc.toFixed(3), vc: +st.vc.toFixed(3), moving: !!st.tr || !!st.drag,
      loaded: [...store.values()].filter((s) => s.ok).map((s) => s.name) }),
    dispose() { store.forEach((s) => { if (s.ok) { s.col.dispose(); if (s.hgt) s.hgt.dispose(); } }); store.clear(); [rtA, rtB].forEach((r) => { if (r) { r.depthTexture.dispose(); r.dispose(); } }); grid.dispose(); back.geometry.dispose(); back.material.dispose(); [relA, relB, undA, undB].forEach((m) => m.material.dispose()); },
  };
  return api;
}
