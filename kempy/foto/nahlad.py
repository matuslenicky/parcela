# Jeden HTML súbor s 360° pohľadom (obrázok vložený ako data: URL, funguje aj z disku) a fotkami pod ním.
#   python kempy/foto/nahlad.py <pano.png> <vystup.html> "<nadpis>" [fotka.jpg ...]
import base64, io, sys
from PIL import Image

pano, out, title, stills = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]

def data_url(path, maxw, q):
    im = Image.open(path).convert('RGB')
    if im.width > maxw: im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, 'WEBP', quality=q, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()

P = data_url(pano, 4096, 84)
S = ''.join('<figure><img src="%s" alt="Skúšobný fotorender z parcely" loading="lazy"></figure>' % data_url(s, 1600, 82) for s in stills)
html = '''<!doctype html><html lang="sk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(t)s</title>
<style>
:root { --bg: #0f1411; --fg: #f3f4ef; --muted: #b9c0b6; --card: rgba(15, 20, 17, .72); }
* { box-sizing: border-box; }
html, body { margin: 0; background: var(--bg); color: var(--fg); font: 16px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif; }
.stage { position: relative; height: min(78vh, 760px); min-height: 360px; }
canvas { display: block; width: 100%%; height: 100%%; cursor: grab; touch-action: pan-y; }
canvas:active { cursor: grabbing; }
.cap { position: absolute; left: 16px; top: 16px; right: 16px; max-width: 560px; padding: 12px 16px; border-radius: 16px; background: var(--card); backdrop-filter: blur(10px); pointer-events: none; }
.cap h1 { margin: 0; font-size: 1.125rem; font-weight: 700; letter-spacing: -.01em; }
.cap p { margin: 2px 0 0; color: var(--muted); font-size: .875rem; }
.hint { position: absolute; left: 50%%; bottom: 16px; transform: translateX(-50%%); padding: 8px 14px; border-radius: 999px; background: var(--card); font-size: .875rem; color: var(--fg); pointer-events: none; transition: opacity .4s; white-space: nowrap; }
.hint.gone { opacity: 0; }
.stills { display: grid; gap: 12px; padding: 16px; max-width: 1200px; margin: 0 auto; }
@media (min-width: 900px) { .stills { grid-template-columns: 1fr 1fr; } }
figure { margin: 0; } figure img { display: block; width: 100%%; height: auto; border-radius: 14px; }
</style></head><body>
<div class="stage"><canvas id="c" role="img" tabindex="0" aria-label="%(t)s, 360° pohľad. Ťahaním alebo šípkami sa otáčate."></canvas>
<div class="cap"><h1>%(t)s</h1><p>Skúšobný render z Blendera (Cycles), nie fotka. Vozidlá na susedných parcelách sú vzorové.</p></div>
<div class="hint" id="hint">Ťahaním sa otáčate dookola</div></div>
<div class="stills">%(s)s</div>
<script>
(function () {
  var cv = document.getElementById('c'), hint = document.getElementById('hint'), gl = cv.getContext('webgl', { antialias: false, alpha: false });
  if (!gl) { hint.textContent = 'Prehliadač nepodporuje WebGL'; return; }
  function sh(t, s) { var x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); return x; }
  var pr = gl.createProgram();
  gl.attachShader(pr, sh(gl.VERTEX_SHADER, 'attribute vec2 a;varying vec2 p;void main(){p=a;gl_Position=vec4(a,0.,1.);}'));
  gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, 'precision highp float;uniform sampler2D t;uniform float yaw,pitch,th,tv;varying vec2 p;' +
    'void main(){vec3 d=normalize(vec3(p.x*th,p.y*tv,-1.));float cp=cos(pitch),sp=sin(pitch);d=vec3(d.x,d.y*cp-d.z*sp,d.y*sp+d.z*cp);' +
    'float cy=cos(yaw),sy=sin(yaw);d=vec3(d.x*cy-d.z*sy,d.y,d.x*sy+d.z*cy);' +
    'gl_FragColor=texture2D(t,vec2(atan(d.x,-d.z)/6.2831853+.5,.5-asin(clamp(d.y,-1.,1.))/3.1415927));}'));
  gl.linkProgram(pr); gl.useProgram(pr);
  var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  var loc = gl.getAttribLocation(pr, 'a'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  var U = {}; ['yaw', 'pitch', 'th', 'tv'].forEach(function (n) { U[n] = gl.getUniformLocation(pr, n); });
  var tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  var st = { yaw: 0, pitch: -0.05, zoom: 1, v: 0, ready: false };
  // uhol pohľadu na dlhšej strane obrazovky 78° (širší objektív): pri pevnom zvislom uhle mala široká obrazovka ~108° a kraje sa pri otáčaní naťahovali
  var LONG = Math.tan(78 * Math.PI / 360);
  function half(w, h) { var t = LONG / st.zoom; return w >= h ? [t, t * h / w] : [t * w / h, t]; }
  function draw() {
    if (!st.ready) return;
    var dpr = Math.min(2, devicePixelRatio || 1), w = Math.round(cv.clientWidth * dpr), h = Math.round(cv.clientHeight * dpr);
    if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
    gl.viewport(0, 0, w, h); var t = half(w, h);
    gl.uniform1f(U.yaw, st.yaw); gl.uniform1f(U.pitch, st.pitch); gl.uniform1f(U.th, t[0]); gl.uniform1f(U.tv, t[1]);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
  var im = new Image(); im.onload = function () { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, im); st.ready = true; draw(); }; im.src = '%(p)s';
  addEventListener('resize', draw);
  var drag = null, raf = 0;
  function perPx() { return 2 * Math.atan(half(cv.clientWidth, cv.clientHeight)[0]) / cv.clientWidth; }
  cv.addEventListener('pointerdown', function (e) { cancelAnimationFrame(raf); st.v = 0; drag = { x: e.clientX, y: e.clientY, t: performance.now(), id: e.pointerId, touch: e.pointerType !== 'mouse', on: e.pointerType === 'mouse' }; if (drag.on) cv.setPointerCapture(e.pointerId); hint.classList.add('gone'); });
  cv.addEventListener('pointermove', function (e) {
    if (!drag || e.pointerId !== drag.id) return;
    var dx = e.clientX - drag.x, dy = e.clientY - drag.y, k = perPx(), now = performance.now();
    if (!drag.on) { if (Math.abs(dx) < 8 && Math.abs(dy) < 8) return; if (Math.abs(dy) > Math.abs(dx)) { drag = null; return; } drag.on = true; cv.setPointerCapture(e.pointerId); }
    st.yaw -= dx * k; st.pitch = Math.max(-1.2, Math.min(1.2, st.pitch + dy * k * (drag.touch ? 0 : 1)));
    st.v = -dx * k / Math.max(1, now - drag.t) * 1000; drag.x = e.clientX; drag.y = e.clientY; drag.t = now; draw();
  });
  function end() { if (!drag) return; drag = null; var last = performance.now(); raf = requestAnimationFrame(function f(now) { var dt = Math.min(50, now - last); last = now; st.yaw += st.v * dt / 1000; st.v *= Math.pow(0.996, dt); draw(); if (Math.abs(st.v) > 0.02) raf = requestAnimationFrame(f); }); }
  cv.addEventListener('pointerup', end); cv.addEventListener('pointercancel', end);
  cv.addEventListener('wheel', function (e) { e.preventDefault(); st.zoom = Math.max(0.7, Math.min(2.3, st.zoom * Math.exp(-e.deltaY * 0.001))); draw(); }, { passive: false });
  cv.addEventListener('keydown', function (e) { var s = { ArrowLeft: -0.15, ArrowRight: 0.15 }[e.key]; if (s) { st.yaw += s; draw(); e.preventDefault(); } });
})();
</script></body></html>''' % {'t': title, 'p': P, 's': S}
open(out, 'w', encoding='utf-8').write(html)
print('ok', out, round(len(html) / 1e6, 1), 'MB')
