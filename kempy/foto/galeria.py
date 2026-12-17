# Prehliadač hotových záberov (len lokálne, out/ nie je v gite): python kempy/foto/galeria.py [priečinok]  ->  kempy/foto/out/galeria.html
# Berie leto-<meno>.jpg, 360° zábery <meno>-360.png (cez nahlad.py) a pri „dron“ pridá porovnanie so skutočným záberom z tej istej polohy.
# Kým letné zábery nie sú hotové, ukáže priebežné. Spusti znova po každom novom rendere.
import base64, html, io, os, subprocess, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(HERE, 'out'); KEMPY = os.path.dirname(HERE)
SKUT = os.path.join(KEMPY, '_src', 'pullmann', 'video', 'dron2', '12-58-0.jpg')      # rovnaká kamera: --cam 3469,628 --h 80.4 --pitch -28.7 --look 230.5 --lens 41.9
POPIS = {'dron': ('Celý kemp z výšky', 'Rovnaký pohľad, aký mal dron v júni.'), 'parcik': ('Parčík a ihrisko', 'Pohľad od vjazdu k bielym budovám.'),
         'restauracia': ('Reštaurácia', 'Pohľad z parcely M2.'), 'm12': ('Parcela M12', 'Pohľad k potoku a budovám.'), 'lavka': ('Lávka cez potok', 'Pohľad od parciel k recepcii.')}
N = chr(160)
def viaz(t):                                                   # jednopísmenové predložky neostanú na konci riadka
    for p in 'vszkoua': t = t.replace(' %s ' % p, ' %s%s' % (p, N)).replace(' %s ' % p.upper(), ' %s%s' % (p.upper(), N))
    return html.escape(t)
def thumb(path):
    im = Image.open(path).convert('RGB'); im.thumbnail((320, 320)); b = io.BytesIO(); im.save(b, 'WEBP', quality=72); return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()
def src(path): return '%s?v=%d' % (os.path.basename(path), os.path.getmtime(path))

items = []
for n, (t, p) in POPIS.items():
    f = os.path.join(OUT, 'leto-%s.jpg' % n)
    if not os.path.exists(f): continue
    w, h = Image.open(f).size; items.append(dict(kind='img', t=t, p=p, src=src(f), w=w, h=h, th=thumb(f)))
    if n == 'dron' and os.path.exists(SKUT) and abs(w / h - 16 / 9) < .01:
        c = os.path.join(OUT, 'skutocny-dron.jpg'); Image.open(SKUT).convert('RGB').save(c, quality=90)
        items.append(dict(kind='cmp', t='Render a skutočnosť', p='Posúvaním porovnáš render so záberom z drona.', src=src(f), src2=src(c), w=w, h=h, th=thumb(c)))
hotove = len([i for i in items if i['kind'] == 'img'])
if not hotove:
    for f in sorted(os.listdir(OUT)):
        if f.startswith('priebezne-') and f.endswith('.jpg'): q = os.path.join(OUT, f); w, h = Image.open(q).size; items.append(dict(kind='img', t='Priebežný záber: ' + f[10:-4], p='Skúšobný render, ešte bez posledných opráv.', src=src(q), w=w, h=h, th=thumb(q)))
for f in sorted(os.listdir(OUT)):
    if not f.endswith('-360.png'): continue
    q = os.path.join(OUT, f); n = f[:-8]; h_ = os.path.join(OUT, '360-%s.html' % n)
    if not os.path.exists(h_) or os.path.getmtime(h_) < os.path.getmtime(q): subprocess.run([sys.executable, os.path.join(HERE, 'nahlad.py'), q, h_, 'Parcela %s, pohľad dookola' % n.upper()], check=True)
    items.append(dict(kind='360', t='Dookola z parcely ' + n.upper(), p='Ťahaním sa otáčaš.', src=src(h_), w=16, h=9, th=thumb(q)))
if not items: sys.exit('V priečinku out/ nie je žiadny záber.')

def slide(i, d):
    alt = viaz(d['t'] + '. ' + d['p']); lz = '' if i == 0 else ' loading="lazy"'; im = '<img src="%s" width="%d" height="%d" alt="%s"%s draggable="false">'
    if d['kind'] == 'img': b = '<button class="zoom" aria-label="Zväčšiť: %s">%s</button>' % (viaz(d['t']), im % (d['src'], d['w'], d['h'], alt, lz))
    elif d['kind'] == 'cmp': b = '<div class="cmp" style="--x:50%%">%s<div class="over">%s</div><span class="tag l">Skutočnosť</span><span class="tag r">Render</span><i></i><input type="range" min="0" max="100" value="50" step="0.5" aria-label="Pomer skutočného záberu a renderu"></div>' % (im % (d['src'], d['w'], d['h'], 'Render', lz), im % (d['src2'], d['w'], d['h'], 'Skutočný záber z drona', lz))
    else: b = '<iframe scrolling="no" data-src="%s" title="%s"></iframe>' % (d['src'], viaz(d['t']))
    return '<figure class="slide" data-k="%s" style="--r:%.4f" aria-label="%d z %d"><div class="frame">%s</div><figcaption><h2>%s</h2><p>%s</p></figcaption></figure>' % (d['kind'], d['w'] / d['h'], i + 1, len(items), b, viaz(d['t']), viaz(d['p']))
stav = 'Hotové %d z%s%d letných záberov.' % (hotove, N, len(POPIS)) if hotove else 'Letné zábery sa ešte počítajú, zatiaľ sú tu priebežné.'
page = '''<!doctype html><html lang="sk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex"><title>Kemp Pullmann: letné zábery</title>
<style>
:root { --bg: #0f1411; --fg: #f3f4ef; --muted: #b9c0b6; --line: #2a322c; --acc: #d9e8a0; }
* { box-sizing: border-box; } html { color-scheme: dark; }
body { margin: 0; min-height: 100dvh; display: grid; grid-template-rows: auto 1fr auto; background: var(--bg); color: var(--fg); font: 16px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; }
header { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 24px; padding: 16px 24px; }
h1 { margin: 0; font-size: 1.25rem; letter-spacing: -.01em; } header p { margin: 0; color: var(--muted); }
main { min-width: 0; display: grid; }
.rail { display: flex; min-width: 0; overflow-x: auto; scroll-snap-type: x mandatory; scrollbar-width: none; } .rail::-webkit-scrollbar { display: none; }
.slide { flex: 0 0 100%%; min-width: 0; margin: 0; padding: 0 24px; scroll-snap-align: center; scroll-snap-stop: always; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px; }
.frame { width: min(100%%, (100dvh - 280px) * var(--r)); min-width: min(100%%, 320px); aspect-ratio: var(--r); border-radius: 12px; overflow: hidden; background: #1a211c; }
.frame img { display: block; width: 100%%; height: 100%%; object-fit: cover; user-select: none; }
.zoom { display: block; width: 100%%; height: 100%%; padding: 0; border: 0; background: none; cursor: zoom-in; }
iframe { display: block; width: 100%%; height: calc(100%% / .78); border: 0; }      /* plátno v nahlad.py má 78 %% výšky okna */
figcaption { width: min(100%%, (100dvh - 280px) * var(--r)); min-width: min(100%%, 320px); display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 16px; }
h2 { margin: 0; font-size: 1.125rem; } figcaption p { margin: 0; color: var(--muted); }
.cmp { position: relative; height: 100%%; } .cmp .over { position: absolute; inset: 0; clip-path: inset(0 calc(100%% - var(--x)) 0 0); }
.cmp i { position: absolute; top: 0; bottom: 0; left: var(--x); width: 2px; margin-left: -1px; background: #fff; } .cmp i::after { content: ""; position: absolute; top: 50%%; left: 50%%; width: 40px; height: 40px; margin: -20px; border-radius: 50%%; background: #fff; box-shadow: 0 2px 12px rgb(0 0 0 / .4); }
.cmp input { position: absolute; inset: 0; width: 100%%; height: 100%%; margin: 0; opacity: 0; cursor: ew-resize; touch-action: pan-y; } .cmp:has(input:focus-visible) { outline: 3px solid var(--acc); outline-offset: -3px; }
.tag { position: absolute; top: 12px; padding: 2px 10px; border-radius: 6px; background: rgb(15 20 17 / .78); font-size: .875rem; } .tag.l { left: 12px; } .tag.r { right: 12px; }
nav { display: flex; gap: 12px; padding: 16px 24px max(20px, env(safe-area-inset-bottom)); overflow-x: auto; justify-content: safe center; }
nav button { flex: 0 0 auto; width: 120px; height: 72px; padding: 0; border: 2px solid transparent; border-radius: 10px; overflow: hidden; background: #1a211c; cursor: pointer; opacity: .62; transition: opacity .2s, transform .12s; }
nav button img { display: block; width: 100%%; height: 100%%; object-fit: cover; } nav button:hover { opacity: .9; } nav button:active { transform: scale(.97); } nav button[aria-current=true] { opacity: 1; border-color: var(--acc); }
:focus-visible { outline: 3px solid var(--acc); outline-offset: 2px; }
dialog { width: 100vw; height: 100dvh; max-width: none; max-height: none; padding: 0; border: 0; background: #070a08; color: var(--fg); } dialog::backdrop { background: #070a08; }
.pan { width: 100%%; height: 100%%; overflow: auto; display: flex; } .pan img { display: block; margin: auto; max-width: none; height: 100dvh; width: auto; }
@media (min-aspect-ratio: 3/2) { .pan img { height: auto; width: 100vw; } }
.close { position: fixed; top: 12px; right: 12px; min-width: 88px; height: 48px; border: 0; border-radius: 10px; background: rgb(15 20 17 / .82); color: var(--fg); font: inherit; font-weight: 600; cursor: pointer; }
@media (max-width: 640px) { header { padding: 16px; } .slide { padding: 0 16px; justify-content: center; } .slide:not([data-k="img"]) .frame { aspect-ratio: auto; height: 58dvh; width: 100%%; } figcaption { flex-direction: column; } nav { padding-inline: 16px; gap: 8px; justify-content: flex-start; } nav button { width: 96px; height: 64px; } }
@media (prefers-reduced-motion: reduce) { * { transition: none !important; scroll-behavior: auto !important; } }
</style></head><body>
<header><h1>Kemp Pullmann: letné zábery</h1><p>%(stav)s Sú to rendery z%(n)sBlendera, nie fotky.</p></header>
<main><div class="rail" id="rail" tabindex="0" role="group" aria-label="Zábery, listuje sa šípkami alebo potiahnutím">%(slides)s</div></main>
<nav aria-label="Výber záberu">%(thumbs)s</nav>
<dialog id="dlg" aria-label="Zväčšený záber"><div class="pan" tabindex="0" role="group" aria-label="Zväčšený záber, posúva sa potiahnutím"><img alt=""></div><button class="close" autofocus>Zavrieť</button></dialog>
<script>
(function () {
  var rail = document.getElementById('rail'), slides = [].slice.call(rail.children), btns = [].slice.call(document.querySelectorAll('nav button')), dlg = document.getElementById('dlg'), big = dlg.querySelector('img'), pan = dlg.querySelector('.pan'), cur = -1;
  var calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  function mark(i) {
    if (i === cur) return; cur = i;
    btns.forEach(function (b, k) { b.setAttribute('aria-current', k === i); });
    var nav = btns[i].parentNode; nav.scrollTo({ left: btns[i].offsetLeft - nav.clientWidth / 2 + 60, behavior: calm ? 'auto' : 'smooth' });
    slides.forEach(function (s, k) { s.inert = k !== i; });
    var f = slides[i].querySelector('iframe'); if (f && !f.src) f.src = f.dataset.src;
  }
  function go(i) { i = Math.max(0, Math.min(slides.length - 1, i)); rail.scrollTo({ left: i * rail.clientWidth, behavior: calm ? 'auto' : 'smooth' }); }
  rail.addEventListener('scroll', function () { mark(Math.max(0, Math.min(slides.length - 1, Math.round(rail.scrollLeft / rail.clientWidth)))); }, { passive: true });
  addEventListener('resize', function () { rail.scrollTo({ left: cur * rail.clientWidth, behavior: 'auto' }); });
  btns.forEach(function (b, i) { b.addEventListener('click', function () { go(i); }); });
  addEventListener('keydown', function (e) { if (dlg.open || e.target.type === 'range') return; if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { e.preventDefault(); go(cur + (e.key === 'ArrowRight' ? 1 : -1)); } });
  document.querySelectorAll('.cmp input').forEach(function (r) { r.addEventListener('input', function () { r.parentNode.style.setProperty('--x', r.value + '%%'); }); });
  document.querySelectorAll('.zoom').forEach(function (z) { z.addEventListener('click', function () { var m = z.querySelector('img'); big.src = m.src; big.alt = m.alt; dlg.showModal(); requestAnimationFrame(function () { pan.scrollLeft = (pan.scrollWidth - pan.clientWidth) / 2; pan.scrollTop = (pan.scrollHeight - pan.clientHeight) / 2; }); }); });
  dlg.querySelector('.close').addEventListener('click', function () { dlg.close(); });
  mark(0);
})();
</script></body></html>''' % {'stav': stav, 'n': N, 'slides': ''.join(slide(i, d) for i, d in enumerate(items)), 'thumbs': ''.join('<button aria-label="%s"><img src="%s" alt=""></button>' % (viaz(d['t']), d['th']) for d in items)}
f = os.path.join(OUT, 'galeria.html'); open(f, 'w', encoding='utf-8', newline='\n').write(page)
print('ok', f, '| hotových %d z %d, spolu %d položiek' % (hotove, len(POPIS), len(items)))
