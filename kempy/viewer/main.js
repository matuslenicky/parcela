/* 3D prehliadka kempu pre ukážkové stránky (kempy/<slug>/index.html).
   kempy/build-viewer.js ju zbalí s three.js, modelom z Blendera (camp.glb) a camp.json do kempy/<slug>/camp3d.js.
   Stránka ju načíta až po kliknutí na „Prejsť sa po kempe v 3D“ a volá window.Camp3D.mount(host, api):
     api.units()  -> [{id, taken, fit, sel}]     stav jednotiek pre zvolený termín a voľbu hosťa
     api.info(id) -> {title, chip, tone?, go?, ok, facts: [], total}   texty pre kartu (rovnaké ako v paneli stránky)
     api.select(id)   vyberie jednotku na stránke          api.book(id)   zavrie prehliadku a ukáže panel s cenou
     api.kit(names)   (nepovinné) zostava, ktorú si hosť poskladal v izbe parcely (room.js)
   Nepovinné pre stránku s vlastným panelom miesta (kalendár v aplikácii Recepcia):
     api.card === false          karta miesta sa v prehliadke neukazuje
     units(): color, alpha, ring vlastná farba výplne a obrysu miesta (ring === false = bez obrysu)
     api.layout(id) / api.saveLayout(id, d, zmenene)   zostavu vecí na parcele drží stránka (pri rezervácii), nie úložisko prehliadača; zmenene = v tejto izbe sa už niečo zmenilo
     api.catalogBase, api.roomText            cesta ku katalógu vecí a texty izby parcely; api.labels === false = bez čísel parciel (obrázky na web)
     api.legend = [[text, farba, svetlá?]]    vlastná legenda stavov namiesto „Voľná, Obsadená, Váš výber“
     api.lodge === true          aj CAMP.lodges (chatka, ubytovňa: obrys budovy) sú jednotky, vyberú sa ťuknutím na budovu; bez neho ich prehliadka vynechá (Recepcia)
     api.cover() -> {left, top, right, bottom, width, height, soft} | null   časť plátna, ktorú zakrýva panel stránky (karta api.card === false), soft = len nízka lišta na počítači:
                                 vybrané miesto sa posunie do voľnej časti obrazu
     api.kits() -> [{ key, unit, slot, layout }]   zostavy, ktoré v kempe práve stoja: prehliadka ich postaví na miesta (crowd.js)
   view.prepare() dopredu pripraví svetlo pre veci hosťa (obloha 580 kB), keď stránka čaká, že si hosť otvorí miesto
   view.reach(id) vybrané miesto: keď ho nie je celé vidieť, mapa sa k nemu posunie, nepriblíži; view.quad(id) jeho rohy na obrazovke
   api.simple === true         stránka pre hostí: na mape len plus, mínus a Otočiť, zariaďovanie bez záložiek (api.common = najbežnejšie veci, api.kind = názov veci v 4. páde)
   view.fit(unit, layout, slot) -> { ok, auto, used, area, w, h, trees, bad: [{ id, n, why }] }   zmestí sa zostava na miesto?
   Stránka s formulárom žiadosti vedľa plátna: view.showUnit(id) podrží šikmý pohľad na jednu parcelu (bez výberu iných miest),
   view.hideUnit() vráti výber parciel.
   view.frame(all) náhľad zhora na všetky miesta zvolenej kategórie (all = celý kemp), napr. po zrušení výberu na stránke.
   Jednotky: metre, x východ, z juh, y hore (Blender exportuje glTF s osou Y nahor). */
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MapControls } from 'three/examples/jsm/controls/MapControls.js';
import { touchMap } from './touchmap.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { HDRLoader } from 'three/examples/jsm/loaders/HDRLoader.js';

// Farby záberov z Blendera: AgX, vzhľad „Medium High Contrast“. three.js má len základný AgX (o 4,2 % iný), kontrast okolo stredu, sýtosť
// a expozíciu dopočítalo kempy/foto/agx-krivka.py (krivka zmeraná priamo v Blenderi), zvyšná odchýlka 1,4 %. Používa ho len režim fotiek.
THREE.ShaderChunk.tonemapping_pars_fragment = THREE.ShaderChunk.tonemapping_pars_fragment.replace('vec3 CustomToneMapping( vec3 color ) { return color; }', `vec3 CustomToneMapping( vec3 color ) {
	const mat3 Ins = mat3( vec3( 0.856627153315983, 0.137318972929847, 0.11189821299995 ), vec3( 0.0951212405381588, 0.761241990602591, 0.0767994186031903 ), vec3( 0.0482516061458583, 0.101439036467562, 0.811302368396859 ) );
	const mat3 Outs = mat3( vec3( 1.1271005818144368, - 0.1413297634984383, - 0.14132976349843826 ), vec3( - 0.11060664309660323, 1.157823702216272, - 0.11060664309660294 ), vec3( - 0.016493938717834573, - 0.016493938717834257, 1.2519364065950405 ) );
	color = Ins * ( LINEAR_SRGB_TO_LINEAR_REC2020 * ( color * toneMappingExposure * 0.652 ) );
	color = clamp( ( log2( max( color, 1e-10 ) ) + 12.47393 ) / 16.499999, 0.0, 1.0 );
	color = agxDefaultContrastApprox( clamp( ( color - 0.484 ) * 1.218 + 0.484, 0.0, 1.0 ) );
	color = mix( vec3( dot( color, vec3( 0.2126, 0.7152, 0.0722 ) ) ), color, 1.092 );
	color = pow( max( vec3( 0.0 ), Outs * color ), vec3( 2.2 ) );
	return clamp( LINEAR_REC2020_TO_LINEAR_SRGB * color, 0.0, 1.0 );
}`);
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { makeEnv } from './env.js';
import { createRoom, registerModel } from './room.js';
import { createCrowd } from './crowd.js';
import { L, P } from './t.js';
import { texturize, buildTrees, buildBuildings, waterize, hedgeize, waterTick, fadeTrees, trunkRadius } from './look.js';
import { makeSky, makeGrass, makeGovernor } from './detail.js';
import { buildContext } from './town.js';
import { makeHolo } from './holo.js';
import { makeProps } from './props.js';
import { photoSetup, photoOff } from './photo.js';
import { buildStreams, streamTick, clearChannel } from './stream.js';
import { createPhotos, dayTone } from './fotky.js';
import CAMP from 'camp-json';
import GLB from 'camp-glb';

const EYE = 1.7, WALK = 5.5, S = CAMP.pxPerM, OX = CAMP.origin[0], OY = CAMP.origin[1];
/* camp.json view: 'top' = len pohľad zhora: bez prechádzky a preletu, kamera sa nedostane k horizontu, výber miesta naň priblíži */
const TOP = CAMP.view === 'top', POLAR = TOP ? 1.0 : 1.36;
clearChannel(CAMP);                                                     // nič nestojí v koryte potoka
const W = (p) => [(p[0] - OX) / S, (p[1] - OY) / S];                    // px plánu -> metre (x, z)
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const ease = (t) => (t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const ICON = {
  map: '<path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2zM9 4v14M15 6v14"/>',
  walk: '<circle cx="13" cy="4.5" r="1.8"/><path d="M9.5 21l2.2-6.2L14 17v4M11.7 14.8l.8-5.3-3 1.6-1.3 3M12.5 9.5l2.6 2.7 2.9.8"/>',
  plus: '<path d="M12 5v14M5 12h14"/>', minus: '<path d="M5 12h14"/>', close: '<path d="M6 6l12 12M18 6 6 18"/>', sun: '<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6 7 7M17 17l1.4 1.4M18.4 5.6 17 7M7 17l-1.4 1.4"/>',
  up: '<path d="M12 19V5M5 12l7-7 7 7"/>', chev: '<path d="m6 15 6-6 6 6"/>', play: '<path d="M7 5l12 7-12 7z"/>',
  rotl: '<path d="M4 5v5h5"/><path d="M4.6 10A8 8 0 1 1 6 17.3"/>', rotr: '<path d="M20 5v5h-5"/><path d="M19.4 10A8 8 0 1 0 18 17.3"/>',
};
const ROOM_TILT = 0.92, ROOM_LOW = 1.45;   // izba parcely: začiatočný sklon pohľadu od zvislice (asi 53°) a najnižší sklon, takmer pri zemi
/* tlačidlo 2D/3D: nápis hovorí, kam prepne; meno pre čítačku a hlasové ovládanie sa začína tým istým nápisom (WCAG 2.5.3) */
const topLabel = (b, top) => { b.textContent = top ? '3D' : '2D'; b.setAttribute('aria-label', L(top ? '3D, šikmý pohľad' : '2D, pohľad zhora')); };
const ico = (n) => '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + ICON[n] + '</svg>';

function rectPts(c, w, h, ang) {      // rohy obdĺžnika v px plánu (ang v stupňoch, v smere hodinových ručičiek ako na obrázku)
  const a = ang * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a);
  return [[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]].map((d) => [c[0] + d[0] * ca - d[1] * sa, c[1] + d[0] * sa + d[1] * ca]);
}
function inPoly(x, z, poly) { let c = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const [xi, zi] = poly[i], [xj, zj] = poly[j]; if ((zi > z) !== (zj > z) && x < (xj - xi) * (z - zi) / (zj - zi) + xi) c = !c; } return c; }
function segDist(x, z, a, b) { const dx = b[0] - a[0], dz = b[1] - a[1], t = clamp(((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz || 1), 0, 1); return Math.hypot(x - a[0] - dx * t, z - a[1] - dz * t); }
function polyGeo(pts, y) {
  const g = new THREE.ShapeGeometry(new THREE.Shape(pts.map((p) => new THREE.Vector2(p[0], -p[1]))));
  g.rotateX(-Math.PI / 2); g.translate(0, y, 0); return g;
}
function ringGeo(pts, w, y) {          // uzavretý pás okolo mnohouholníka
  const n = pts.length, pos = [], idx = [];
  for (let i = 0; i <= n; i++) {
    const p = pts[i % n], a = pts[(i - 1 + n) % n], b = pts[(i + 1) % n];
    let dx = b[0] - a[0], dz = b[1] - a[1]; const l = Math.hypot(dx, dz) || 1; dx /= l; dz /= l;
    pos.push(p[0] - dz * w, y, p[1] + dx * w, p[0] + dz * w, y, p[1] - dx * w);
    if (i > 0) { const k = (i - 1) * 2; idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); return g;
}

function mount(host, api) {
  const touch = matchMedia('(pointer: coarse)').matches, still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const unitWord = (u) => L(u.unit === 'cabin' ? 'Chatka' : u.unit === 'zone' ? 'Plocha' : 'Parcela');
  /* rezervácia po kategóriách (api.cats): hore prepínač veľkosti parcely, pohľad vždy zhora, zvýraznené sú len miesta zvolenej
     kategórie (voľné žlté, obsadené červené), karta miesta má doplnky a cenu pobytu. Stránka bez api.cats má pôvodné správanie. */
  const CATS = typeof api.cats === 'function', NOCARD = api.card === false, SIMPLE = api.simple === true, WHOLE = SIMPLE || api.whole === true;   // SIMPLE = stránka pre hostí: na mape len plus, mínus a Otočiť, zariaďovanie bez záložiek
  host.classList.add('c3'); host.classList.toggle('c3-book-mode', CATS);
  host.innerHTML =
    '<div class="c3-stage"></div>'
    + '<div class="c3-top">' + (CATS ? '<div class="c3-cats" role="group" aria-label="' + L('Veľkosť parcely') + '"></div>' : '') + '<div class="c3-go"><select aria-label="' + (CATS ? L('Voľné parcely podľa čísla') : L('Prejsť na miesto')) + '"><option value="">' + (CATS ? L('Číslo parcely…') : L('Prejsť na miesto…')) + '</option></select></div></div>'
    + '<div class="c3-ctl">'
    + (TOP ? '<div class="c3-seg"><button type="button" data-home>' + ico('map') + '<span>' + L('Celý kemp') + '</span></button></div>' : '<div class="c3-seg" role="group" aria-label="' + L('Režim pohľadu') + '"><button type="button" data-mode="map" aria-pressed="true">' + ico('map') + '<span>' + L('Prehľad') + '</span></button><button type="button" data-mode="walk" aria-pressed="false">' + ico('walk') + '<span>' + L('Prechádzka') + '</span></button>' + (CAMP.tour ? '<button type="button" data-mode="fly" aria-pressed="false">' + ico('play') + '<span>' + L('Prelet') + '</span></button>' : '') + '</div>')
    + '<div class="c3-stack c3-zoom"><button type="button" class="c3-zin" aria-label="' + L('Priblížiť') + '">' + ico('plus') + '</button><button type="button" class="c3-zout" aria-label="' + L('Oddialiť') + '">' + ico('minus') + '</button></div>'
    /* prehliadka zo záberov: otočenie po 45° a pohľad zhora aj tlačidlami (na dotyku sú aj jediným viditeľným návodom, že sa kemp dá otočiť) */
    + (SIMPLE ? '<div class="c3-stack c3-turn" hidden><button type="button" data-t="r" aria-label="' + L('Otočiť') + '">' + ico('rotr') + '<span>' + L('Otočiť') + '</span></button></div>' : TOP && api.photos === true && CAMP.fotky ? '<div class="c3-stack c3-turn" role="group" aria-label="' + L('Otočenie pohľadu') + '" hidden><button type="button" data-t="l" aria-label="' + L('Otočiť pohľad doľava') + '">' + ico('rotl') + '</button><button type="button" data-t="r" aria-label="' + L('Otočiť pohľad doprava') + '">' + ico('rotr') + '</button><button type="button" data-t="top" aria-label="' + L('2D, pohľad zhora') + '" style="font-weight:700;font-size:.9375rem;letter-spacing:.01em">2D</button></div>' : '')
    + '<button type="button" class="c3-fwd" aria-label="' + L('Ísť dopredu') + '" hidden>' + ico('up') + '</button>'
    + '</div>'
    + '<div class="c3-card" hidden role="group" aria-label="' + L('Vybrané miesto') + '">' + (CATS ? '<button type="button" class="c3-grip" tabindex="-1" aria-hidden="true"><span></span></button>' : '') + '<button type="button" class="c3-x" aria-label="' + L('Zavrieť kartu') + '">' + ico('close') + '</button><div class="c3-tip"></div>' + (CATS ? '<button type="button" class="c3-more" aria-expanded="false"><b>' + L('Doplnky a zostava') + '</b><em></em>' + ico('chev') + '</button><div class="c3-ex" hidden></div><p class="c3-total" hidden></p><button type="button" class="btn btn-sign c3-book">' + L('Pokračovať k žiadosti') + '</button><button type="button" class="btn btn-line c3-fit">' + L('Zariadiť parcelu v 3D') + '</button>' : '<button type="button" class="btn btn-sign c3-fit">' + L('Zariadiť parcelu') + '</button><button type="button" class="btn btn-line c3-book">' + L('Pokračovať k rezervácii') + '</button>') + '</div>'
    + '<div class="c3-sun" role="group" aria-label="' + L('Denná doba a slnko') + '"><button type="button" data-h="8" aria-pressed="false">' + L('Ráno') + '</button><button type="button" data-h="13" aria-pressed="true">' + L('Poludnie') + '</button><button type="button" data-h="19" aria-pressed="false">' + L('Večer') + '</button><input type="range" min="5" max="21" step="0.25" value="13" aria-label="' + L('Hodina dňa') + '" aria-valuetext="13:00"><output>13:00</output></div>'
    + '<p class="c3-hint"></p><p class="sr c3-say" role="status"></p><div class="c3-load" role="status">' + L('Načítavam 3D model kempu…') + '</div>';
  const $ = (s) => host.querySelector(s);
  const stage = $('.c3-stage'), card = $('.c3-card'), hint = $('.c3-hint'), pick = $('.c3-go select'), fwd = $('.c3-fwd');
  let sheetOpen = () => {};             // karta ako spodný list na telefóne (nastaví sa nižšie, ak je výber kategórií)

  let renderer;
  /* zábery sa kreslia v plnom rozlíšení displeja (na iPhone 3 ×, 22. 12. 2026: pri 1,5 × bola priblížená mapa rozmazaná). Pri takom hustom obraze netreba vyhladzovanie hrán
     navyše, pamäť je preto rovnaká ako predtým pri 1,5 × s ním. */
  const SHARP = TOP && api.photos === true && !!CAMP.fotky, DPR = window.devicePixelRatio || 1;
  try { renderer = new THREE.WebGLRenderer({ antialias: !(SHARP && DPR > 2.4), stencil: true, powerPreference: 'high-performance' }); }
  catch (e) {                              // bez WebGL ostane len hláška: ovládanie by bolo pod ňou neviditeľné, ale dosiahnuteľné tabulátorom
    host.innerHTML = '<div class="c3-load" role="alert">' + L('Tento prehliadač nevie zobraziť 3D grafiku (WebGL).') + ' ' + L(CATS ? 'Zavrite prehliadku a parcelu si vyberte podľa čísla pod veľkosťami.' : 'Použite mapu vyššie.') + '</div>';
    return { ok: false, update() {}, pause() {}, resume() {} };
  }
  const fullPR = SHARP ? Math.min(DPR, 3) : Math.min(DPR, touch ? 1.5 : 2); renderer.setPixelRatio(fullPR);
  renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;       // scéna stojí: tiene sa prepočítajú len po načítaní modelu a pri otvorení prehliadky
  renderer.debug.checkShaderErrors = /[?&]shadery\b/.test(location.search);   // kontrola chýb shaderov núti prehliadač čakať na ich preklad (na telefóne sekundy); zapína sa len pri ladení (?shadery)
  photoSetup(renderer);                        // fotky povrchov menia len kresbu a reliéf nepriesvitných materiálov, tiene netreba prepočítať
  renderer.domElement.setAttribute('aria-hidden', 'true'); renderer.domElement.style.touchAction = 'none';
  stage.appendChild(renderer.domElement);
  /* iPhone: na gesto dvoma prstami Safari priblíži celú stránku a nad plátnom sa z nej potom nedá vrátiť (skutočný iPhone, 22. 12. 2026).
     Nad záberom a v celej izbe parcely preto dva prsty patria záberu, texty stránky mimo nich sa priblížiť dajú. Už priblížená stránka
     sa gestám nebráni (c3-zoomed), aby sa z nej dalo vyjsť odkiaľkoľvek. */
  const vv = window.visualViewport, pageZoom = () => !!vv && vv.scale > 1.02;
  const noZoom = (e) => { if (e.cancelable && !pageZoom() && (e.type[0] === 'g' || e.touches.length > 1)) e.preventDefault(); };
  const guard = (el, on) => ['gesturestart', 'gesturechange', 'gestureend', 'touchstart', 'touchmove'].forEach((n) => el[on ? 'addEventListener' : 'removeEventListener'](n, noZoom, { passive: false, capture: true }));
  const relax = () => host.classList.toggle('c3-zoomed', pageZoom()); guard(host, true); if (vv) vv.addEventListener('resize', relax);
  /* kým je otvorená izba, nepriblíži sa stránka nikde; maximum-scale=1 vráti na pôvodnú veľkosť tú, ktorú si hosť priblížil predtým */
  const vpMeta = document.querySelector('meta[name="viewport"]'); let vpWas = null;
  function holdPage(on) {
    guard(document, on); if (!vpMeta || on === (vpWas != null)) return;
    if (on) { vpWas = vpMeta.getAttribute('content') || ''; vpMeta.setAttribute('content', vpWas.replace(/,?\s*maximum-scale=[\d.]+/, '') + ', maximum-scale=1'); }
    else { vpMeta.setAttribute('content', vpWas); vpWas = null; }
  }
  if (api.lost) { renderer.domElement.addEventListener('webglcontextlost', () => api.lost(true)); renderer.domElement.addEventListener('webglcontextrestored', () => setTimeout(() => { renderer.shadowMap.needsUpdate = true; api.lost(false); }, 300)); }   // stránka dovtedy ukáže záber kempu

  /* strih s prelínaním: čo je práve na plátne, sa odloží a cez nový záber sa rozplynie. Medzi dvoma zábermi parcely sa tak nikdy nekreslí obraz s roztiahnutými okrajmi. */
  const cutEl = document.createElement('canvas'); cutEl.setAttribute('aria-hidden', 'true'); cutEl.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;opacity:0;pointer-events:none'; stage.appendChild(cutEl);
  function cut(fn) {
    const c = renderer.domElement; if (still || !c.width || !c.height || document.hidden) { fn(); return; }
    renderer.render(scene, camera); cutEl.width = c.width; cutEl.height = c.height; cutEl.getContext('2d').drawImage(c, 0, 0);
    cutEl.style.transition = 'none'; cutEl.style.opacity = '1'; fn(); wake();
    requestAnimationFrame(() => requestAnimationFrame(() => { cutEl.style.transition = 'opacity .3s ease-out'; cutEl.style.opacity = '0'; }));
  }

  /* rozmery kempu v metroch */
  const ex = CAMP.extent, [x0, z0] = W([ex[0], ex[1]]), [x1, z1] = W([ex[2], ex[3]]);
  const bnd = CAMP.boundary.map(W), bx = bnd.map((p) => p[0]), bz = bnd.map((p) => p[1]);
  const CENTER = new THREE.Vector3((Math.min(...bx) + Math.max(...bx)) / 2, 0, (Math.min(...bz) + Math.max(...bz)) / 2);
  const SPAN = Math.max(Math.max(...bx) - Math.min(...bx), Math.max(...bz) - Math.min(...bz));
  const LIM = { x0: x0 - 10, x1: x1 + 10, z0: z0 - 10, z1: z1 + 10 };

  const scene = new THREE.Scene(), SKY = new THREE.Color(0xcfe6f2);
  const FOG = new THREE.Fog(SKY, SPAN * 1.2, SPAN * 4.5); scene.fog = FOG; scene.background = SKY;   // FOG: pri záberoch je scene.fog null, farba sa nastavuje aj tak
  const sky = makeSky(SPAN * 5); scene.add(sky.mesh);
  const camera = new THREE.PerspectiveCamera(45, 1, 0.3, SPAN * 8);
  const hemi = new THREE.HemisphereLight(0xe6f2fa, 0x4f6f5c, 1.3); scene.add(hemi);
  const sun = new THREE.DirectionalLight(0xfff4e0, 2.4); sun.position.set(CENTER.x + SPAN * .35, SPAN * .8, CENTER.z + SPAN * .45); sun.target.position.copy(CENTER); sun.castShadow = true;
  const sc = sun.shadow.camera, half = SPAN * .75; sc.left = -half; sc.right = half; sc.top = half; sc.bottom = -half; sc.near = 5; sc.far = SPAN * 2.6;
  sun.shadow.mapSize.set(touch ? 2048 : 4096, touch ? 2048 : 4096); sun.shadow.bias = -0.0012; sun.shadow.normalBias = touch ? 2.4 : 1.2; sun.shadow.radius = 2;
  scene.add(sun, sun.target);
  /* slnko podľa skutočnej dráhy: zemepisná poloha kempu, deň pobytu a hodina miestneho letného času (camp.json: sun) */
  const SUNC = Object.assign({ lat: 48.7, lon: 19.5, tz: 2, doy: 194, north: 0 }, CAMP.sun || {}), sunDir = new THREE.Vector3(0.35, 0.8, 0.45);
  let envLive = false, dressed = false;                     // živá scéna (budovy, stromy, cesty, vybavenie) je postavená; pri záberoch sa stavia, až keď ju treba (dress)
  let envKey = '', hour = 13, envT = 0, nightV = 0, gear = null;
  /* rezervácia z hotových záberov (fotky.js): stránka o ňu požiada (api.photos) a kemp ich má (camp.json fotky, kempy/foto/publikuj.py).
     Živá scéna sa vtedy nekreslí (ťuky a izba parcely ju ďalej používajú), kreslí sa záber a nad ním plochy parciel, čísla a veci hosťa.
     phLive: v izbe parcely je zapnutý pohľad kolmo zhora (2D), ten je živý. */
  const PHM = TOP && api.photos === true && CAMP.fotky ? CAMP.fotky : null; if (PHM) photoOff();
  let PH = null, phLive = false, phBusy = 0;
  const phOn = () => !!(PH && PH.on && !phLive);
  function sunAt(h) {                    // výška a azimut slnka (od severu v smere hodinových ručičiek), radiány
    const g = 2 * Math.PI / 365 * (SUNC.doy - 1 + (h - 12) / 24), la = SUNC.lat * Math.PI / 180;
    const decl = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g) - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g);
    const eqt = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
    const ha = ((h * 60 + eqt + 4 * SUNC.lon - 60 * SUNC.tz) / 4 - 180) * Math.PI / 180;
    const el = Math.asin(Math.sin(la) * Math.sin(decl) + Math.cos(la) * Math.cos(decl) * Math.cos(ha));
    return { el, az: Math.atan2(Math.sin(ha), Math.cos(ha) * Math.sin(la) - Math.tan(decl) * Math.cos(la)) + Math.PI + SUNC.north * Math.PI / 180 };
  }
  function applyTheme() {
    const t = document.documentElement.getAttribute('data-theme'), dark = t === 'dark' || (t !== 'light' && matchMedia('(prefers-color-scheme: dark)').matches);
    const s = sunAt(hour), up = Math.max(0, Math.sin(s.el)), k = clamp(up / 0.5, 0, 1), day = clamp(up / 0.12, 0, 1);
    sunDir.set(Math.sin(s.az) * Math.cos(s.el), Math.max(0.04, Math.sin(s.el)), -Math.cos(s.az) * Math.cos(s.el)).normalize();
    sun.position.copy(CENTER).addScaledVector(sunDir, SPAN); sun.intensity = 2.6 * day * (1 + 2.4 * (1 - k)) * (dark ? 0.6 : 1);   // nízke slnko dopadá na zem šikmo: silnejšie svetlo, aby tiene ostali čitateľné
    sun.color.set(0xffa860).lerp(new THREE.Color(0xfff4e0), k);
    const top = new THREE.Color(dark ? 0x1f2b31 : 0x7096c8).lerp(new THREE.Color(dark ? 0x1f2b31 : 0x8fc3e6), k), hor = new THREE.Color(dark ? 0x4a4038 : 0xf5c596).lerp(new THREE.Color(dark ? 0x2f3e44 : 0xcfe6f2), k);
    const dusk = new THREE.Color(0x27303a); top.lerp(dusk, (1 - day) * 0.75); hor.lerp(dusk, (1 - day) * 0.6);
    SKY.copy(hor); FOG.color.copy(SKY);
    sky.set(top, hor, sunDir, sun.color, day, dark);
    nightV = Math.max(dark ? 0.5 : 0, clamp(1 - up / 0.16, 0, 1)); if (gear) gear.night(nightV);          // za šera sa rozsvietia lampy
    renderer.toneMappingExposure = (dark ? 0.72 : 1.18) * (0.5 + 0.5 * day); hemi.intensity = (dark ? 0.62 : 1.0) * (0.4 + 0.6 * day) * (0.6 + 0.4 * k);
    const key = dark + ':' + Math.round(hour * 2);
    if (envKey !== key) {                // obloha ako zdroj odrazov pre lak, sklo a chróm vozidiel (pri ťahaní posuvníka až po zastavení)
      envKey = key; clearTimeout(envT);
      envT = setTimeout(() => { if (PH && !dressed && !envLive) return;   /* pri záberoch svieti veciam hosťa obloha z renderu (photoEnv), kreslená obloha netreba */ if (phOn() && phEnv) return; if (scene.environment && scene.environment !== phEnv) scene.environment.dispose(); scene.environment = makeEnv(renderer, { top: '#' + top.getHexString(), horizon: '#' + hor.getHexString(), ground: dark ? '#1c2622' : '#5d6f55', sunPower: (dark ? 0.15 : 1) * day, sun: sunDir.clone() }); scene.environmentIntensity = dark ? 0.5 : 0.6; }, scene.environment ? 220 : 0);
    }
    renderer.shadowMap.needsUpdate = true;
    if (phOn()) photoLight();
  }
  /* veci hosťa v zábere svieti tá istá obloha ako v Blenderi (fotky/obloha.hdr z kempy/foto/obloha.py: HDRI bez slnka, otočená na azimut záberov,
     pod obzorom odraz trávnika). Slnko z nej je smerové svetlo s tieňom a so zrátaným ožiarením (obloha.slnko.E), farby ako render: AgX, expozícia +0,4 EV. */
  let phEnv = null, phEnvP = null;
  function photoEnv() {
    const ob = PHM && PHM.obloha;
    if (phEnvP || !ob || !PH) return;
    phEnvP = new Promise((res) => new HDRLoader().load(PH.base + ob.img, (t) => {
      t.mapping = THREE.EquirectangularReflectionMapping; const pm = new THREE.PMREMGenerator(renderer);
      phEnv = pm.fromEquirectangular(t).texture; pm.dispose(); t.dispose(); res(phEnv); if (phOn()) photoLight();
    }, undefined, () => { envLive = true; envKey = ''; applyTheme(); res(null); }));   // obloha sa nenačítala: veciam hosťa svieti kreslená
  }
  function photoLight() {
    const q = PHM.slnko || { az: 215, el: 48 }, D = dayH == null ? null : sunAt(dayH), az = D ? D.az : q.az * Math.PI / 180, el = D ? D.el : q.el * Math.PI / 180, u = PH && PH.place ? byId[PH.place] : null;
    const tone = D ? dayTone(D.el) : null, sh = D && u ? PH.shadeOf(PH.place, dayH) : null, lit = tone ? 1 - 0.85 * (sh || 0) / 100 : 1;   // veci na parcele, ktorá je z väčšej časti v tieni, slnko osvetlí menej
    sunDir.set(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el)).normalize();
    const c = u ? new THREE.Vector3(u.c[0], 0, u.c[1]) : CENTER, R = u ? 24 : half;
    if (u || (KITS && crowd.count())) photoEnv();   // obloha (580 kB) svieti len veciam hosťa: v prehľade bez vecí netreba (stránka pre hostí má api.kits stále, zostavu až pri mieste)
    const ob = PHM.obloha;
    sun.target.position.copy(c); sun.position.copy(c).addScaledVector(sunDir, u ? 70 : SPAN);
    if (phEnv && ob) {
      const k = ob.rgb || [1, 1, 1], m = Math.max(k[0], k[1], k[2]) || 1;
      sun.color.setRGB(k[0] / m, k[1] / m, k[2] / m); sun.intensity = m * (ob.k || 1); hemi.intensity = 0;   // farba × sila = ožiarenie slnka z oblohy (W/m², rovnako ako sila slnka v Blenderi)
      if (scene.environment !== phEnv) { if (scene.environment) scene.environment.dispose(); scene.environment = phEnv; }
      if (tone) { sun.color.r *= tone.sun[0]; sun.color.g *= tone.sun[1]; sun.color.b *= tone.sun[2]; sun.intensity *= lit; }
      scene.environmentIntensity = (ob.k || 1) * (tone ? tone.sky[1] : 1); renderer.toneMapping = THREE.CustomToneMapping; renderer.toneMappingExposure = Math.pow(2, ob.ev === undefined ? 0.4 : ob.ev);
    } else { sun.color.set(0xfff6e8); sun.intensity = 2.7; hemi.intensity = 1.0; }
    sc.left = -R; sc.right = R; sc.top = R; sc.bottom = -R; sc.near = 1; sc.far = u ? 200 : SPAN * 2.6; sc.updateProjectionMatrix();
    sun.shadow.normalBias = u ? 0.03 : 0.3; sun.shadow.bias = -0.0004; renderer.shadowMap.needsUpdate = true;   // živý kemp má posun 1,2 m (veľký výrez tieňa); pri parcele by tiene áut a stanov zmizli
  }
  function liveLight() { renderer.toneMapping = THREE.NeutralToneMapping; if (scene.environment === phEnv) scene.environment = null; sun.shadow.normalBias = touch ? 2.4 : 1.2; sun.shadow.bias = -0.0012; sc.left = -half; sc.right = half; sc.top = half; sc.bottom = -half; sc.near = 5; sc.far = SPAN * 2.6; sc.updateProjectionMatrix(); sun.target.position.copy(CENTER); envKey = ''; applyTheme(); }
  applyTheme();

  /* ---------------- jednotky (parcely, chatky, plochy): poloha z camp.json, stav zo stránky */
  const UNITS = CAMP.parcels.concat(api.lodge === true ? CAMP.lodges || [] : []).map((p, i) => {   /* lodges: chatka a ubytovňa (obrys budovy), len pre stránku hosťa */
    const t = CAMP.types[p.t] || {}, pts = (p.pts && p.pts.length > 2 ? p.pts : rectPts(p.c, p.w, p.h, p.ang || 0)).map(W), c = W(p.c);   /* pts = voľný obrys plochy */
    return { id: p.id, unit: t.unit || 'parcel', lodge: !!t.lodge, pts, c, top: (p.top ? p.top + 0.15 : p.flat ? 0.075 : 0.09) + i * 0.001, r:   /* p.top: výška strechy budovy (chatka, ubytovňa), výplň a obrys ležia nad ňou, inak by ich strecha zakryla */ p.pts ? Math.max(...pts.map((q) => Math.hypot(q[0] - c[0], q[1] - c[1]))) : Math.hypot(p.w, p.h) / 2 / S };
  });
  const byId = Object.fromEntries(UNITS.map((u) => [u.id, u]));
  const overlays = new THREE.Group(); scene.add(overlays);
  UNITS.forEach((u) => {
    u.fill = new THREE.Mesh(polyGeo(u.pts, u.top + 0.012), new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }));
    u.ring = new THREE.Mesh(ringGeo(u.pts, 0.14, u.top + 0.05), new THREE.MeshBasicMaterial({ color: 0x0a5bab, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -6 }));
    u.ring.visible = false; u.fill.renderOrder = 2; u.ring.renderOrder = 4; overlays.add(u.fill, u.ring);
    const o = document.createElement('option'); o.value = u.id; o.textContent = unitWord(u) + ' ' + u.id; pick.appendChild(o);
  });
  /* biely obrys vybranej parcely, na ktorej stoja veci hosťa. Leží na zemi, ale výšková mapa záberu má navrchu trávu: hĺbka obrysu sa posunie o 0,6 m
     ku kamere, aby ho tráva neskryla a kríky a vozidlá áno */
  function edgeOf(u) {
    if (u.edge) return u.edge;
    const m = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.95, depthWrite: false, side: THREE.DoubleSide });
    m.onBeforeCompile = (sh) => { sh.vertexShader = sh.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n{ vec4 q = projectionMatrix * vec4( mvPosition.xy, mvPosition.z + 0.6, 1.0 ); gl_Position.z = q.z / q.w * gl_Position.w; }'); };
    u.edge = new THREE.Mesh(ringGeo(u.pts, 0.1, u.top + 0.05), m); u.edge.renderOrder = 4; u.edge.raycast = () => {}; overlays.add(u.edge); return u.edge;
  }
  const labelsG = new THREE.Group(); labelsG.name = 'cisla parciel'; labelsG.visible = api.labels !== false; scene.add(labelsG);   // pri fotkách sem idú štítky z modelu (model sa nekreslí)
  const catcher = new THREE.Mesh(new THREE.PlaneGeometry(70, 70), new THREE.ShadowMaterial({ opacity: 0.42, depthWrite: false }));   // tieň vecí hosťa na zábere
  catcher.rotation.x = -Math.PI / 2; catcher.receiveShadow = true; catcher.renderOrder = 1; catcher.visible = false; catcher.raycast = () => {}; scene.add(catcher);
  let dayH = null;                         // zvolená hodina v zábere (null = záber, ako bol vyrenderovaný)
  function waterX() { const x = [...(CAMP.water || []), ...(CAMP.lakes || [])].flatMap((w) => w.pts.map((q) => (q[0] - CAMP.origin[0]) / S)); return x.length ? new THREE.Vector2(Math.min(...x) - 6, Math.max(...x) + 6) : null; }
  if (PHM) { try { PH = createPhotos({ renderer, camera, man: PHM, free: photoFree, water: waterX(), cut, crop: (CAMP.vyrez || CAMP.boundary).map(W), must: UNITS.filter((u) => !u.lodge).flatMap((u) => u.pts), way: Array.isArray(api.way) ? api.way : null, topPad: api.clearCtl ? 10 : 34 }); scene.add(PH.mesh); const fly0 = PH.toPlace; PH.toPlace = (...a) => { phBusy++; return fly0(...a).finally(() => { phBusy--; }); }; } catch (e) { console.error(e); PH = null; } }
  if (PH && PH.hours.length) catcher.material.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, PH.sunUniforms);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vDayP;').replace('#include <project_vertex>', '#include <project_vertex>\nvDayP = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vDayP;' + PH.sunGLSL).replace('( 1.0 - getShadowMask() )', '( 1.0 - getShadowMask() ) * ( uSun > 0.002 ? mix( 1.0, sunNow( vec3( vDayP.x, 0.0, vDayP.z ) ), uSun ) : 1.0 )');
  };
  const tallStage = () => stage.clientWidth < stage.clientHeight;
  /* spojené parcely (camp.json links): hranica, kde kríky nejdú po celej hĺbke. Na zemi je pás obojstranných šípok medzi susedmi,
     recepcia takú dvojicu odporúča skupine. V izbe parcely je skrytý. */
  const linksG = new THREE.Group(); linksG.name = 'spojene parcely'; scene.add(linksG);
  if ((CAMP.links || []).length) {
    const c = document.createElement('canvas'); c.width = 96; c.height = 160; const g = c.getContext('2d');
    const arrow = (w, col) => { g.strokeStyle = col; g.lineWidth = w; g.lineCap = 'round'; g.lineJoin = 'round'; g.beginPath(); g.moveTo(48, 22); g.lineTo(48, 138); g.moveTo(26, 46); g.lineTo(48, 22); g.lineTo(70, 46); g.moveTo(26, 114); g.lineTo(48, 138); g.lineTo(70, 114); g.stroke(); };
    arrow(22, 'rgba(16, 32, 24, .55)'); arrow(11, '#ffffff');
    CAMP.links.forEach((l) => {
      const a = W(l.pts[0]), b = W(l.pts[1]), len = Math.hypot(b[0] - a[0], b[1] - a[1]); if (len < 1) return;
      const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8; tex.wrapS = THREE.RepeatWrapping; tex.repeat.set(Math.max(1, Math.round(len / 1.7)), 1);
      const m = new THREE.Mesh(new THREE.PlaneGeometry(len, 2.6), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -8, polygonOffsetUnits: -8 }));
      m.rotation.order = 'YXZ'; m.rotation.y = -Math.atan2(b[1] - a[1], b[0] - a[0]); m.rotation.x = -Math.PI / 2; m.position.set((a[0] + b[0]) / 2, 0.17, (a[1] + b[1]) / 2); m.renderOrder = 5; linksG.add(m);
    });
  }
  /* prekážky pre chôdzu: budovy a chatky */
  const PAD = 2.6 * S;   // chodec sa k stene nedostane bližšie než 1,3 m, inak by mu vyplnila celý výhľad
  const solids = (CAMP.buildings || []).filter((b) => !(b.style && b.style.open)).map((b) => rectPts(b.c, b.w + PAD, b.d + PAD, b.ang || 0).map(W));
  CAMP.parcels.forEach((p) => {
    const t = CAMP.types[p.t] || {}; if (t.unit !== 'cabin') return;
    const cb = t.cabin || [4.4, 3.6], a = (p.ang || 0) * Math.PI / 180;      // chatka stojí v zadnej časti pozemku (build_camp.py: off(0, h * 0.17))
    solids.push(rectPts([p.c[0] + p.h * 0.17 * Math.sin(a), p.c[1] - p.h * 0.17 * Math.cos(a)], cb[0] * S + PAD, cb[1] * S + PAD, p.ang || 0).map(W));
  });
  /* karavany, autá, stany a plošiny: dĺžka, šírka a posun stredu dopredu v metroch ako v build_camp.py; odstup 0,8 m */
  const PROP = { caravan: [6.8, 2.4, 0], motorhome: [8.4, 2.35, 0.6], car: [4.5, 1.85, 0], tent: [3.2, 2.6, 0] }, PADP = 1.6 * S;
  (CAMP.props || []).forEach((p) => { const d = p.dims ? [p.dims[0], p.dims[1], 0] : PROP[p.kind]; if (!d) return; const a = (p.ang || 0) * Math.PI / 180; solids.push(rectPts([p.c[0] + Math.cos(a) * d[2] * S, p.c[1] + Math.sin(a) * d[2] * S], d[0] * S + PADP, d[1] * S + PADP, p.ang || 0).map(W)); });
  (CAMP.boxes || []).forEach((b) => { if ((b.height || 0) > 0.4) solids.push(rectPts(b.c, b.w + PADP, b.d + PADP, b.ang || 0).map(W)); });
  const OUTSIDE = 8;     // chodec môže vyjsť najviac 8 m za hranicu areálu (k príjazdovej ceste), ďalej je na pláne len prázdna krajina
  const inArea = (x, z) => inPoly(x, z, bnd) || bnd.some((a, i) => segDist(x, z, a, bnd[(i + 1) % bnd.length]) < OUTSIDE);
  const TRUNKS = (CAMP.trees || []).filter((t) => t.length > 3 && t[3] > 0).map((t) => { const w = W(t), r = trunkRadius(t, S) + 0.45; return [w[0], w[1], r * r]; });   // kmeňom sa neprechádza
  const blocked = (x, z) => x < LIM.x0 || x > LIM.x1 || z < LIM.z0 || z > LIM.z1 || !inArea(x, z) || solids.some((s) => inPoly(x, z, s)) || TRUNKS.some((t) => (x - t[0]) * (x - t[0]) + (z - t[1]) * (z - t[1]) < t[2]);
  /* hologramy: názov a stav parcely vo výške očí, tabule miest v kempe */
  /* pri záberoch sa hologramy ani vybavenie nekreslia: ich textúry a siete sa urobia, až keby bolo treba živú scénu (dress) */
  const NIC = { mesh: Object.assign(new THREE.Group(), { material: {} }), group: new THREE.Group(), glow: null, lamps: 0, update() {}, tick() {}, declutter() {}, count: () => 0, night() {}, dispose() {} };
  const mkHolo = () => makeHolo({ CAMP, units: UNITS, api, still, font: getComputedStyle(host).fontFamily }), mkGear = () => makeProps({ CAMP, units: UNITS, font: getComputedStyle(host).fontFamily });
  let holo = PH ? NIC : mkHolo(); scene.add(holo.mesh);
  /* drobné vybavenie: elektrické stĺpiky, lampy, lavičky, ihrisko */
  gear = PH ? NIC : mkGear(); scene.add(gear.group); gear.night(nightV);
  const roomy = (x, z) => { let n = 0; for (let k = 0; k < 8; k++) if (!blocked(x + Math.cos(k * 0.7854) * 1.5, z + Math.sin(k * 0.7854) * 1.5)) n++; return n >= 6; };
  const treeGap = (x, z) => TRUNKS.reduce((m, t) => Math.min(m, Math.hypot(x - t[0], z - t[1])), 99);
  function freeSpot(x, z) {              // najbližšie miesto, kde sa dá stáť
    let tight = null;                    // voľné, ale stiesnené miesto: lepšie než stáť v prekážke, ak sa priestranné nenájde
    for (let r = 0; r < SPAN * 1.5; r += 2) for (let k = 0; k < (r ? 16 : 1); k++) { const a = k / 16 * Math.PI * 2, nx = x + Math.cos(a) * r, nz = z + Math.sin(a) * r; if (blocked(nx, nz)) continue; if (roomy(nx, nz)) return [nx, nz]; if (!tight) tight = [nx, nz]; }
    return tight || [x, z];
  }

  /* ---------------- model z Blendera */
  let ready = false, ground = [], niceTrees = null, grass = null, grassQ = 2, town = null;
  const world = {}, labelList = []; let dress = () => {};
  const bin = GLB.buffer.slice(GLB.byteOffset, GLB.byteOffset + GLB.byteLength);
  /* Pri záberoch je v balíku len to, čo sa z modelu kreslí: čísla parciel (CAMP.model = súbor s celým modelom vedľa záberov, build-viewer.js).
     Celý model sa stiahne, až keby bolo treba živú scénu (dress). Kempy bez záberov majú v balíku celý model ako doteraz. */
  const load = (data) => new Promise((res, rej) => new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parse(data, '', (g) => res(g.scene), rej));
  const phBase = PH ? PH.base : '';
  function adopt(root, again) {            // roztriedi siete modelu: zem, čísla parciel, vozidlá; again = celý model dosťahovaný neskôr, čísla už v scéne sú
    if (again) root.children.filter((c) => /^stitok/i.test(c.name)).forEach((c) => root.remove(c));
    root.traverse((o) => {
      if (!o.isMesh) return;
      const n = ((o.parent && o.parent !== root && o.parent.name) || o.name || '').toLowerCase();
      (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => { m.side = THREE.DoubleSide; });
      const flat = /^(teren|voda|jazero|plocha|cesta|kruhovy|parcela)/.test(n), label = /^stitok/.test(n);
      o.userData.tree = /^stromy/.test(n); o.userData.noGrass = /^parcela/.test(n) && CAMP.parcelStyle !== 'lawn';   // parcela na trávniku je trávnik: steblá rastú aj na nej
      o.receiveShadow = !label; o.castShadow = !flat && !label;
      if (label && PHM) labelList.push(o);
      if (label) { o.renderOrder = 5; (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => { m.polygonOffset = true; m.polygonOffsetFactor = -4; m.polygonOffsetUnits = -4; m.transparent = true; labelMats.add(m); }); labelsOver = null; }   /* slučka beží už pred načítaním modelu: hĺbkový test štítkov nastaví znova v najbližšej snímke.
         transparent (nepriehľadnosť ostáva 1): štítok sa kreslí až po farebných plochách parciel (renderOrder 2 a 4); bez hĺbkového testu by ho inak prefarbili */
      if (flat) ground.push(o);
    });
    /* vozidlá: desiatky malých sietí (karoséria po materiáloch, kolesá) zlúčiť do jednej siete na materiál */
    root.updateMatrixWorld(true);
    labelList.forEach((o) => { labelsG.attach(o); o.castShadow = false; });   // tieň štítku by pri fotkách padol na zachytávač tieňa vecí
    const flt = (a) => { const f = new Float32Array(a.count * 3); for (let i = 0; i < a.count; i++) { f[i * 3] = a.getX(i); f[i * 3 + 1] = a.getY(i); f[i * 3 + 2] = a.getZ(i); } return new THREE.BufferAttribute(f, 3); };
    const byMat = new Map(), cars = root.children.filter((c) => /^vozidlo/i.test(c.name));
    cars.forEach((v) => v.traverse((o) => {
      if (!o.isMesh || !o.geometry.index || !o.geometry.attributes.normal) return;
      const g = new THREE.BufferGeometry(); g.setAttribute('position', flt(o.geometry.attributes.position)); g.setAttribute('normal', flt(o.geometry.attributes.normal));
      g.setIndex(Array.from(o.geometry.index.array)); g.applyMatrix4(o.matrixWorld);
      if (!byMat.has(o.material)) byMat.set(o.material, []);
      byMat.get(o.material).push(g);
    }));
    byMat.forEach((list, m) => {
      const g = mergeGeometries(list, false); list.forEach((x) => x.dispose()); if (!g) return;
      const mesh = new THREE.Mesh(g, m); mesh.name = 'vozidla'; mesh.castShadow = mesh.receiveShadow = true; root.add(mesh);
    });
    cars.forEach((v) => { v.traverse((o) => { if (o.isMesh) o.geometry.dispose(); }); root.remove(v); });
    const tracks = (CAMP.roads || []).filter((r) => r.tracks).map((r) => THREE.PropertyBinding.sanitizeNodeName('cesta ' + r.name));
    /* štrkové cesty s koľajami: plocha cesty sa nekreslí, pod ňou je trávnik terénu (rastie na ňom tráva), koľaje kreslí props.js */
    if (tracks.length) root.traverse((o) => { if (o.isMesh && (tracks.includes(o.name) || (o.parent && tracks.includes(o.parent.name)))) { o.visible = false; o.castShadow = false; } });
    world.root = root; root.visible = !PH; scene.add(root); scene.updateMatrixWorld(true);
  }
  load(bin).then((embedded) => {
    adopt(embedded, false);
    dress = () => {                      // živá scéna; 22. 12. 2026: pri záberoch sa stavia až na požiadanie, štart na telefóne je o sekundy kratší
      if (dressed) return Promise.resolve(); dressed = true;
      if (!CAMP.model) { build(embedded); return Promise.resolve(); }
      return fetch(phBase + CAMP.model).then((r) => { if (!r.ok) throw new Error('model ' + r.status); return r.arrayBuffer(); }).then(load).then((root) => { scene.remove(embedded); adopt(root, true); build(root); }).catch((e) => { console.error(e); });
    };
    const build = (root) => {
    if (holo === NIC) { scene.remove(NIC.mesh, NIC.group); holo = mkHolo(); gear = mkGear(); scene.add(holo.mesh, gear.group); gear.night(nightV); labelsOver = null; }
    /* vzhľad: kresba povrchov, voda s odrazom oblohy, stromy s plnými korunami (keď má kemp ich výšky) */
    texturize(ground, CAMP.parcelStyle === 'lawn');
    waterize(root);
    const streams = buildStreams(CAMP, root, ground); if (streams) scene.add(streams); world.streams = streams;   // potok v zahĺbenom koryte
    hedgeize(root);
    const nice = niceTrees = buildTrees(CAMP); if (nice) { root.children.filter((c) => /^stromy/i.test(c.name) || (nice.userData.shrubs && /^kriky/i.test(c.name))).forEach((c) => { c.visible = false; c.castShadow = false; }); scene.add(nice); }
    const houses = buildBuildings(CAMP); if (houses) { root.traverse((o) => { if (houses.names.includes(o.name) || (o.parent && houses.names.includes(o.parent.name))) { o.visible = false; o.castShadow = false; } }); scene.add(houses.group); }
    town = buildContext(CAMP); if (town) { root.traverse((o) => { if (town.hide.test(o.name) || (o.parent && town.hide.test(o.parent.name))) { o.visible = false; o.castShadow = false; } }); scene.add(town.group); }
    scene.updateMatrixWorld(true);
    world.nice = nice; world.houses = houses && houses.group; world.town = town && town.group;
    if (!TOP) grass = makeGrass(renderer, scene, [overlays, sky.mesh, holo.mesh].concat(nice ? [nice] : [], gear.glow ? [gear.glow] : []), { x0: Math.min(...bx) - 30, x1: Math.max(...bx) + 30, z0: Math.min(...bz) - 30, z1: Math.max(...bz) + 30 }); if (grass) grass.quality(grassQ);   /* zhora sa steblá nekreslia, trávnik je len kresba povrchu */
    phShown = null; envKey = ''; applyTheme(); if (ready) { if (mode === 'room' || solo) fadeTrees(niceTrees, true); renderer.shadowMap.needsUpdate = true; update(); }
    };
    if (!PH) dress();
    const go = () => { ready = true; renderer.shadowMap.needsUpdate = true; $('.c3-load').remove(); startView(); if (solo) { fadeTrees(niceTrees, true); soloCam(true); } update(); gov.reset(); };   // prvé snímky s modelom (preklad shaderov) sa do plynulosti nepočítajú
    if (PH) {                            // prehliadka sa ukáže až so záberom prehľadu. Pomalá sieť: čaká sa, koľko treba, a po chybe sa skúša znova (živé 3D sa namiesto záberov neukazuje)
      const tell = (t) => { $('.c3-load').textContent = t; if (api.loading) api.loading(t); };
      const from = (n) => PH.start().then((ok) => {
        /* shadery sa preložia vedľa hlavného vlákna, až potom sa kreslí prvá snímka: stránka medzitým reaguje na ťuknutia */
        if (ok) { hold = true; go(); photoWorld(); const off = () => { hold = false; }; renderer.compileAsync(scene, camera).then(off, off); return; }
        if (ok === null) { PH.show(false); scene.remove(PH.mesh); PH.dispose(); PH = null; dress().then(() => { if (world.root) world.root.visible = true; go(); }); return; }
        tell(L('Zábery kempu sa načítavajú pomalšie, skúšam to znova…')); setTimeout(() => from(n + 1), Math.min(8000, 700 * Math.pow(1.7, n)));
      });
      tell(L('Načítavam zábery kempu…')); from(0);
    } else go();
  }).catch((err) => { $('.c3-load').textContent = L('3D model sa nepodarilo načítať.'); console.error(err); });

  /* ---------------- ovládanie: prehľad */
  const controls = new MapControls(camera, renderer.domElement);
  controls.enableDamping = true; controls.dampingFactor = 0.12; controls.screenSpacePanning = false;
  /* ovládanie podľa režimu. Na dotyk dva prsty len približujú (v prehľade aj posúvajú), neotáčajú: pri priblížení sa mapa stáčala a nakláňala
     a ľudia sa v nej strácali (spätná väzba z mobilu 11. 12. 2026). Prehľad: jeden prst posúva. Pri parcele: jeden prst otáča okolo nej. */
  function mapCtl() {
    controls.mouseButtons.LEFT = THREE.MOUSE.PAN; controls.mouseButtons.RIGHT = THREE.MOUSE.ROTATE; controls.touches.ONE = touch ? -1 : THREE.TOUCH.PAN; controls.touches.TWO = touch ? -1 : THREE.TOUCH.DOLLY_PAN; controls.enablePan = true;   // dotyk v prehľade: touchmap.js
    controls.zoomToCursor = true; controls.minDistance = 8; controls.maxDistance = SPAN * 1.7; controls.maxPolarAngle = POLAR; controls.rotateSpeed = 0.6;
  }
  function orbitCtl(min) {                 // izba parcely a žiadosť: posúvať sa nedá (enablePan), parcela ostáva v strede; dva prsty len približujú
    controls.mouseButtons.LEFT = THREE.MOUSE.ROTATE; controls.mouseButtons.RIGHT = THREE.MOUSE.ROTATE; controls.touches.ONE = THREE.TOUCH.ROTATE; controls.touches.TWO = THREE.TOUCH.DOLLY_PAN; controls.enablePan = false;
    controls.zoomToCursor = false; controls.minDistance = min; controls.maxPolarAngle = ROOM_LOW; controls.rotateSpeed = 1;
  }
  mapCtl();
  const labelMats = new Set(); let labelsOver = null;
  const tmap = touchMap({ el: renderer.domElement, camera, controls, active: () => ready && mode === 'map' && !solo && controls.enabled && controls.touches.ONE === -1, onStart: () => { anim = null; } });
  controls.addEventListener('change', () => {
    const t = controls.target; t.y = 0;
    const u = (mode === 'room' && byId[roomId]) || (solo && byId[solo]);   // v izbe parcely a pri žiadosti sa pohľad drží pri parcele
    const cx = u ? clamp(t.x, u.c[0] - 10, u.c[0] + 10) : clamp(t.x, LIM.x0, LIM.x1), cz = u ? clamp(t.z, u.c[1] - 10, u.c[1] + 10) : clamp(t.z, LIM.z0, LIM.z1);
    if (cx !== t.x || cz !== t.z) { camera.position.x += cx - t.x; camera.position.z += cz - t.z; t.x = cx; t.z = cz; }
  });
  function startView() {
    controls.target.copy(CENTER);
    camera.position.copy(homePos()); camera.lookAt(CENTER); controls.update();
  }
  function homePos() { const fit = TOP ? clamp(1.05 / Math.max(0.1, (stage.clientWidth || 1) / (stage.clientHeight || 1)), 1, 1.6) : 1;   /* na výšku (mobil) z väčšej diaľky, aby bol vidieť celý kemp */
    return TOP ? new THREE.Vector3(CENTER.x + SPAN * .1 * fit, SPAN * .9 * fit, CENTER.z + SPAN * .5 * fit) : new THREE.Vector3(CENTER.x + SPAN * .22, SPAN * .62, CENTER.z + SPAN * .78); }
  function goHome() {                      /* späť na celý kemp */
    if (phOn()) { PH.goHome(bnd, { wide: WHOLE }); return; }
    if (CATS) { focusCat(false, true); return; }
    const from = { t: controls.target.clone(), p: camera.position.clone() }, p = homePos(); card.hidden = true; cardId = null;
    if (still) { controls.target.copy(CENTER); camera.position.copy(p); return; }
    anim = { t0: performance.now(), dur: 900, step(k) { controls.target.lerpVectors(from.t, CENTER, k); camera.position.lerpVectors(from.p, p, k); } };
  }

  /* ---------------- stav */
  let hold = false;                        // čaká sa na preklad shaderov, ešte sa nekreslí
  let phShown = false;                     // čo sa práve kreslí: zábery (true) alebo živá scéna; null = nastaviť znova
  let mode = 'map', running = false, anim = null, cardId = null, roomId = null, solo = null;   // solo = parcela, pri ktorej hosť vypĺňa žiadosť vedľa plátna
  const walk = { x: CENTER.x, z: CENTER.z, yaw: 0, pitch: -0.06, keys: {}, go: null };
  function setHint() {
    hint.style.cssText = '';   // legenda nižšie ide do stĺpca: výzva nad farbami, šírka podľa dlhšieho riadku
    if (solo && mode === 'map') { hint.classList.remove('c3-legend'); hint.textContent = L(touch ? 'Ťahaním prsta do strán otočíte pohľad, nahor a nadol ho nakloníte, dvoma prstami priblížite.' : 'Ťahaním do strán otočíte pohľad, nahor a nadol ho nakloníte, kolieskom priblížite.'); return; }
    if (CATS && mode !== 'walk') { hint.classList.add('c3-legend'); hint.style.cssText = 'flex-direction:column;align-items:flex-start'; hint.innerHTML = '<b style="font-weight:700">' + L(touch ? 'Ťuknite na miesto, ktoré chcete.' : 'Kliknite na miesto, ktoré chcete.') + '</b><span style="display:flex;flex-wrap:wrap;align-items:center;gap:4px 14px">' + (Array.isArray(api.legend)
        ? api.legend.map((l) => '<span><i style="background:' + esc(l[1]) + (l[2] ? ';box-shadow:inset 0 0 0 1px rgba(0,0,0,.32)' : '') + '"></i>' + esc(L(l[0])) + '</span>').join('')
        : '<span><i class="free"></i>' + L('Voľná') + '</span><span><i class="taken"></i>' + L('Obsadená') + '</span><span><i class="sel"></i>' + L('Váš výber') + '</span>') + '</span>'; return; }
    hint.classList.remove('c3-legend');
    hint.textContent = mode === 'walk'
      ? L(touch ? 'Ťahaním sa rozhliadnete. Ťuknutím na zem tam prejdete.' : 'Ťahaním sa rozhliadnete, kliknutím na zem tam prejdete. Šípky alebo W A S D: chôdza.')
      : L(touch ? 'Jeden prst posúva, dvoma prstami priblížite a otočíte, potiahnutím dvoch prstov nahor nakloníte. Ťuknite na miesto.' : 'Ťahaním posúvate, kolieskom približujete, pravým tlačidlom otáčate. Kliknite na miesto.');
  }
  function update() {                      // stav jednotiek zo stránky -> farby v 3D
    if (!ready) return; wake();
    const list = api.units() || []; UNITS.forEach((u) => { if (u.edge) u.edge.visible = false; });
    if (KITS) { crowd.sync(api.kits()); if (crowd.count() && phOn()) photoEnv(); }     // pred farbami: vybraná parcela, na ktorej stoja veci hosťa, má len obrys
    linksG.visible = mode !== 'room';
    list.forEach((s) => {
      const u = byId[s.id]; if (!u) return;
      const m = u.fill.material, r = u.ring.material;
      if (CATS) {                          // len zvolená kategória: voľné výrazne žlté, obsadené červené, ostatné miesta bez farby
        if (s.sel) { const kit = solo === s.id && KITS && crowd.has(s.id); m.color.set(0x0a5bab); m.opacity = mode === 'room' ? 0.14 : kit ? 0 : solo ? 0.36 : 0.72; r.color.set(0x0a5bab); u.ring.visible = !kit; if (kit) edgeOf(u).visible = true;
          if (u.lodge && solo === s.id && phOn() && PH.has(s.id)) { m.opacity = 0; u.ring.visible = false; } }   // chatka zblízka: na streche nič neprekáža   // pri žiadosti musí byť parcela hosťa zreteľná aj medzi susednými; keď na nej stoja jeho veci, stačí biely obrys (farebná plocha by presvitala cez ne)
        else if (!s.on || mode === 'room' || solo) { m.opacity = 0; u.ring.visible = false; }
        else if (s.color != null) { m.color.set(s.color); m.opacity = s.alpha != null ? s.alpha : 0.8; u.ring.visible = s.ring !== false; if (u.ring.visible) r.color.set(s.ring != null ? s.ring : 0xffffff); }
        else if (s.taken) { m.color.set(0xd93025); m.opacity = 0.66; r.color.set(0x7d130b); u.ring.visible = true; }
        else { m.color.set(0xffd60a); m.opacity = 0.84; r.color.set(0xffffff); u.ring.visible = true; }
        return;
      }
      if (s.sel) { m.color.set(0x0a5bab); m.opacity = mode === 'room' ? 0.14 : 0.62; }
      else if (s.taken) { m.color.set(0x8d969b); m.opacity = mode === 'walk' ? 0.26 : 0.78; }   // z výšky očí je stav na holograme, výplň len naznačená
      else if (!s.fit) { m.color.set(0xf2f5f3); m.opacity = mode === 'walk' ? 0.16 : 0.6; }
      else m.opacity = 0;
      u.ring.visible = !!s.sel;
    });
    UNITS.forEach((u) => { u.op = u.fill.material.opacity; u.sel = false; u.tk = false; }); fillSel = false;
    list.forEach((s) => { const u = byId[s.id]; if (!u) return; if (s.sel) { u.sel = true; fillSel = true; } if (s.taken) u.tk = true; }); applyFill();
    holo.update();
    if (CATS) { drawCats(list); const c = api.cat(); if (c !== lastCat) { const first = lastCat === undefined; lastCat = c; if (mode === 'map' && !solo) focusCat(first); } }
    if (CATS && cardId && !list.some((s) => s.id === cardId && s.sel)) { card.hidden = true; cardId = null; }
    if (cardId) showCard(cardId);
  }
  /* prepínač veľkosti parcely a roleta voľných čísel (cesta pre klávesnicu a čítačku, plátno je pre ne neviditeľné) */
  const catsEl = $('.c3-cats'); let lastCat, catSig = '', pickSig = '', legSig = '';
  function drawCats(list) {
    const cs = api.cats() || [], cur = api.cat(), sig = cs.map((c) => c.key + '|' + c.label + '|' + c.note).join(';');
    if (sig !== catSig) { catSig = sig; catsEl.innerHTML = cs.map((c) => '<button type="button" data-cat="' + esc(c.key) + '"><b>' + esc(c.label) + '</b><span>' + esc(c.note) + '</span></button>').join(''); }
    catsEl.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', b.dataset.cat === cur ? 'true' : 'false'));
    const lg = Array.isArray(api.legend) ? api.legend.join(';') : ''; if (lg !== legSig) { legSig = lg; setHint(); }   // skupina môže mať vlastnú legendu (plochy bez čísel)
    const free = list.filter((s) => s.on && !s.taken).map((s) => s.id), ps = cur + ':' + free.join(',');
    if (ps !== pickSig) { pickSig = ps; pick.innerHTML = '<option value="">' + L(free.length ? (byId[free[0]] && byId[free[0]].unit === 'zone' ? 'Plocha…' : 'Číslo parcely…') : 'Žiadna voľná parcela') + '</option>' + free.map((id) => '<option value="' + esc(id) + '">' + esc(unitWord(byId[id]) + ' ' + id) + '</option>').join(''); pick.disabled = !free.length; }
  }
  if (CATS) catsEl.addEventListener('click', (e) => { const b = e.target.closest('[data-cat]'); if (!b) return; if (b.dataset.cat === api.cat()) focusCat(false); else api.setCat(b.dataset.cat); });
  /* náhľad zhora na zvolenú kategóriu: všetky jej parcely sa zmestia do obrazu (all = celý kemp) */
  function focusCat(jump, all) {
    if (phOn()) {
      if (WHOLE) { PH.frameOverview(bnd, { jump, all: bnd, wide: true }); return; }   // vždy najširší záber: celý kemp
      let q = all ? bnd : []; if (!all) (api.units() || []).forEach((s) => { if (s.on && byId[s.id]) q = q.concat(byId[s.id].pts); }); if (!q.length) q = bnd;
      PH.frameOverview(q, { jump, all: bnd }); return;
    }
    let pts = all ? bnd : [];
    if (!all) (api.units() || []).forEach((s) => { if (s.on && byId[s.id]) pts = pts.concat(byId[s.id].pts); });
    if (!pts.length) pts = bnd;
    const xs = pts.map((q) => q[0]), zs = pts.map((q) => q[1]), ax = Math.min(...xs), bx2 = Math.max(...xs), az = Math.min(...zs), bz2 = Math.max(...zs);
    const tan = Math.tan(camera.fov * Math.PI / 360), asp = camera.aspect || 1, t = new THREE.Vector3((ax + bx2) / 2, 0, (az + bz2) / 2);
    /* stránka s vlastným panelom (api.cover): miesta sa zmestia do časti plátna, ktorú panel nezakrýva (spodný list na telefóne) */
    const cov = NOCARD && typeof api.cover === 'function' ? api.cover() : null, sr = stage.getBoundingClientRect();
    const fh = cov && sr.height > 50 && cov.width > sr.width * 0.6 ? clamp((cov.top - sr.top - 60) / sr.height, 0.28, 1) : 1;   // 60 px: pás s termínom a hosťami
    const tall = asp < 1, d = clamp(Math.max((bz2 - az) / (2 * tan * fh) * (tall ? 1.6 : 1.45), (bx2 - ax) / (2 * tan * asp) * (tall ? 1.24 : 1.15)) + 6, 40, controls.maxDistance);
    if (tall && !NOCARD) t.z -= 0.05 * 2 * d * tan;   // telefón: hore je prepínač veľkosti a roleta, scéna sa posunie o 5 % výšky nadol
    const p = new THREE.Vector3(t.x, d * 0.985, t.z + d * 0.17);   // takmer kolmo zhora; mierny sklon nechá vidieť výšku stromov a budov
    if (NOCARD) { const sh = freeShift(t, p); if (sh) { t.add(sh); p.add(sh); } }
    if (jump || still) { anim = null; controls.target.copy(t); camera.position.copy(p); controls.update(); return; }
    const from = { t: controls.target.clone(), p: camera.position.clone() };
    anim = { t0: performance.now(), dur: 800, step(k) { controls.target.lerpVectors(from.t, t, k); camera.position.lerpVectors(from.p, p, k); } };
  }
  /* telefón: karta parcely zakryje spodnú polovicu obrazu, vybraná parcela sa preto posunie do voľného pásu nad ňou (priblíženie ostáva) */
  function panTo(u) {
    if (phOn()) { PH.panOverview(u.c[0], u.c[1]); return; }
    if (NOCARD) {                        // panel stránky (spodný list): miesto do stredu voľnej časti obrazu, priblíženie ostáva
      const t0 = new THREE.Vector3(u.c[0], 0, u.c[1]), off = camera.position.clone().sub(controls.target), sh = freeShift(t0, t0.clone().add(off)); if (!sh) return;
      const t = t0.add(sh), p = t.clone().add(off);
      if (still) { anim = null; controls.target.copy(t); camera.position.copy(p); controls.update(); return; }
      const from = { t: controls.target.clone(), p: camera.position.clone() };
      anim = { t0: performance.now(), dur: 450, step(k) { controls.target.lerpVectors(from.t, t, k); camera.position.lerpVectors(from.p, p, k); } }; return;
    }
    const d = camera.position.distanceTo(controls.target), tan = Math.tan(camera.fov * Math.PI / 360);
    const dn = new THREE.Vector3(0, -1, 0).applyQuaternion(camera.quaternion); dn.y = 0;
    if (dn.lengthSq() < 1e-6) dn.set(0, 0, 1); dn.normalize();
    const t = new THREE.Vector3(u.c[0], 0, u.c[1]).addScaledVector(dn, 0.2 * 2 * d * tan), p = t.clone().add(camera.position.clone().sub(controls.target));
    if (still) { anim = null; controls.target.copy(t); camera.position.copy(p); controls.update(); return; }
    const from = { t: controls.target.clone(), p: camera.position.clone() };
    anim = { t0: performance.now(), dur: 450, step(k) { controls.target.lerpVectors(from.t, t, k); camera.position.lerpVectors(from.p, p, k); } };
  }
  /* vybrané miesto na mape: mapa sa nepriblíži, len keď ho nie je celé vidieť (aj s bublinou nad ním), posunie sa k nemu */
  function reach(id, jump) {
    const u = byId[id]; if (!u || !phOn() || mode !== 'map' || solo) return;
    if (PH.turning) { setTimeout(() => { if (u.sel) reach(id, jump); }, 80); return; }   // otáčanie sa najprv dokončí
    PH.reach(u.c, u.pts, jump, api.avoid ? api.avoid() : null);
  }
  function showCard(id) {
    const i = api.info(id); if (!i) { card.hidden = true; cardId = null; return; }
    cardId = id;
    if (NOCARD) { card.hidden = true; return; }
    card.querySelector('.c3-tip').innerHTML = '<div class="c3-h"><strong>' + esc(i.title) + '</strong><span class="chip ' + (i.tone || (i.ok ? 'ok' : 'no')) + '">' + esc(i.chip) + '</span></div>'
      + '<p class="c3-f">' + i.facts.map((f) => '<span>' + esc(f) + '</span>').join('') + '</p>' + (CATS ? (i.note ? '<p class="c3-note">' + esc(i.note) + '</p>' : '') : i.total ? '<p class="c3-sum">' + esc(i.total) + '</p>' : '');
    if (CATS) {                            // doplnky: zaškrtávacie polia ostávajú na mieste (fokus sa pri prepočte ceny nestratí), mení sa len stav a suma
      const ex = card.querySelector('.c3-ex'), tot = card.querySelector('.c3-total'), xs = (i.ok && i.extras) || [], sig = id + ':' + xs.map((x) => x.key).join(',');
      if (ex.dataset.sig !== sig) { ex.dataset.sig = sig; ex.innerHTML = xs.map((x) => '<label class="c3-sw"><input type="checkbox" data-x="' + esc(x.key) + '"><span>' + esc(x.label) + '</span><em>' + esc(x.price) + '</em></label>').join(''); }
      xs.forEach((x) => { const c = ex.querySelector('[data-x="' + x.key + '"]'); if (c) c.checked = !!x.on; });
      ex.hidden = !xs.length; tot.hidden = !(i.ok && i.sum);
      tot.innerHTML = i.ok && i.sum ? '<span>' + esc(i.sumLabel || 'Spolu za pobyt') + '</span><b>' + esc(i.sum) + '</b>' : '';
    }
    { const bk = card.querySelector('.c3-book'); if (bk.dataset.t === undefined) bk.dataset.t = bk.textContent; bk.textContent = i.go || bk.dataset.t; }   // vlastný text tlačidla (plná plocha: otázka na kemp)
    card.querySelector('.c3-book').hidden = !i.ok; card.querySelector('.c3-fit').hidden = !(i.room !== undefined ? i.room : i.ok) || byId[id].unit === 'cabin';
    { const ft = card.querySelector('.c3-fit'); if (ft.dataset.t === undefined) ft.dataset.t = ft.textContent; ft.textContent = i.fit || ft.dataset.t; }   // plocha bez čísla: „Vybrať, s čím prídete“
    if (CATS) {                            // riadok „Doplnky a zostava“ zbalenej karty na telefóne: koľko doplnkov je zapnutých
      const xs = (i.ok && i.extras) || [], on = xs.filter((x) => x.on).length, fit = !card.querySelector('.c3-fit').hidden, more = card.querySelector('.c3-more');
      more.hidden = !xs.length && !fit; more.querySelector('b').textContent = L(xs.length ? (fit ? (byId[id].unit === 'zone' ? 'Doplnky a s čím prídete' : 'Doplnky a zostava') : 'Doplnky') : (byId[id].unit === 'zone' ? 'S čím prídete' : 'Zariadiť parcelu'));
      more.querySelector('em').textContent = xs.length ? (on === 0 ? L('žiadne') : on + ' ' + P(on, 'zapnutý|zapnuté|zapnutých')) : '';
      if (card.dataset.id !== id) { card.dataset.id = id; sheetOpen(false, true); }   // iná parcela: karta začína zbalená
    }
    card.hidden = false;
  }
  if (CATS) card.addEventListener('change', (e) => { const c = e.target.closest ? e.target.closest('[data-x]') : null; if (c && api.extra) api.extra(c.dataset.x, c.checked); });
  function choose(id, fly) {
    api.select(id); showCard(id);
    const i = api.info(id);                // karta sa ukáže naraz s obsahom, čítačka by ju sama neohlásila
    if (i) $('.c3-say').textContent = [i.title, i.chip].concat(i.facts, i.total ? [i.total] : []).join(', ');
    if (fly) flyTo(byId[id]);
  }
  /* posun pohľadu po zemi tak, aby vybrané miesto stálo v strede plochy, ktorú karta nezakrýva: karta cez celú šírku (telefón na výšku) = priestor nad ňou,
     karta pri boku (počítač, telefón na šírku) = priestor vedľa nej. Počíta sa lúčom z kamery v cieľovej polohe, cieľ ostáva na zemi. */
  const rayc = new THREE.Raycaster(), flat0 = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
  function freeShift(t, p) {
    const cr = NOCARD ? (typeof api.cover === 'function' ? api.cover() : null) : card.hidden ? null : card.getBoundingClientRect(); if (!cr) return null;   /* stránka s vlastným panelom: zakrytú časť plátna povie api.cover() */
    const sr = stage.getBoundingClientRect(); if (sr.width < 50 || cr.width < 10) return null;
    let fx = sr.width / 2, fy = sr.height / 2;
    if (cr.width > sr.width * 0.6) { const top = 70, bot = cr.top - sr.top; if (bot - top < 90) return null; fy = (top + bot) / 2; }
    else if (cr.left + cr.width / 2 - sr.left > sr.width / 2) fx = (cr.left - sr.left) / 2; else fx = (cr.right - sr.left + sr.width) / 2;   // karta vpravo = voľno vľavo
    const dx = fx - sr.width / 2, dy = fy - sr.height / 2; if (Math.abs(dx) + Math.abs(dy) < 6) return null;
    const cam = camera.clone(); cam.position.copy(p); cam.lookAt(t); cam.updateMatrixWorld();
    rayc.setFromCamera(new THREE.Vector2(-dx / (sr.width / 2), dy / (sr.height / 2)), cam);
    const g = new THREE.Vector3(); if (!rayc.ray.intersectPlane(flat0, g)) return null;
    return new THREE.Vector3(g.x - t.x, 0, g.z - t.z);
  }
  function flyTo(u) {
    if (phOn()) {
      if (u.lodge) { const [x, z] = u.c; PH.frameOverview([[x - 34, z - 26], [x + 34, z - 26], [x + 34, z + 26], [x - 34, z + 26]], { all: bnd }); return; }   // chatka a ubytovňa aj s okolím, samotná strecha medzi stromami nič nepovie
      PH.frameOverview(u.pts, { zoom: 0.4, atLeast: true, all: bnd }); return;
    }
    if (mode === 'walk') {                 // v prechádzke: postaviť sa pred miesto a pozrieť sa naň
      let best = null;
      for (let k = 0; k < 16; k++) { const a = k / 16 * Math.PI * 2, d = u.r + 6, x = u.c[0] + Math.cos(a) * d, z = u.c[1] + Math.sin(a) * d; if (blocked(x, z)) continue; const s = Math.abs(Math.sin(a) - 1) + (treeGap(x, z) < 4 ? 3 : 0); if (!best || s < best.s) best = { x, z, s }; }
      if (best) { walk.x = best.x; walk.z = best.z; walk.yaw = Math.atan2(u.c[0] - best.x, -(u.c[1] - best.z)); walk.pitch = -0.12; walk.go = null; }
      return;
    }
    const from = { t: controls.target.clone(), p: camera.position.clone() }, t = new THREE.Vector3(u.c[0], 0, u.c[1]), d = TOP ? clamp(u.r * 3.4 + 8, u.lodge ? 58 : 18, 80) * (camera.aspect < 1 ? Math.min(1.8, 0.75 / camera.aspect) : 1) : clamp(u.r * 5 + 22, 30, 90);   /* zhora: miesto vyplní obraz, na výšku z väčšej diaľky */
    const p = TOP ? new THREE.Vector3(t.x + d * .1, d * .86, t.z + d * .5) : new THREE.Vector3(t.x + d * .25, d * .62, t.z + d * .78);
    { const sh = freeShift(t, p); if (sh) { t.add(sh); p.add(sh); } }   // miesto do stredu voľnej časti obrazu, nie pod kartu
    if (still) { controls.target.copy(t); camera.position.copy(p); return; }
    anim = { t0: performance.now(), dur: 900, step(k) { controls.target.lerpVectors(from.t, t, k); camera.position.lerpVectors(from.p, p, k); } };
  }
  function setMode(m) {
    stopFly();
    if (m === mode) return;
    mode = m; anim = null; walk.go = null;
    host.querySelectorAll('.c3-seg button[data-mode]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.mode === m ? 'true' : 'false'));
    host.classList.toggle('walking', m === 'walk');
    controls.enabled = m === 'map'; fwd.hidden = !(m === 'walk' && touch); $('.c3-zoom').hidden = m === 'walk';
    if (m === 'walk') {
      const [x, z] = freeSpot(controls.target.x, controls.target.z), sel = cardId && byId[cardId];
      walk.x = x; walk.z = z; walk.pitch = -0.06;
      walk.yaw = Math.atan2(CENTER.x - x, -(CENTER.z - z));
      if (sel) flyTo(sel);                                    // vybrané miesto: postaviť sa pred neho
      camera.fov = 62;
    } else {
      controls.target.set(walk.x, 0, walk.z);
      camera.position.set(walk.x + 14, 44, walk.z + 50); camera.fov = 45; controls.update();
    }
    camera.updateProjectionMatrix(); setHint(); update();
  }

  /* ---------------- izba parcely (room.js): hosť si na parcele poskladá, s čím príde */
  const room = createRoom({ host, stage, scene, camera, renderer, controls, CAMP, api, touch, shadows: () => { renderer.shadowMap.needsUpdate = true; wake(600); }, exit: (done) => leaveRoom(done) });
  /* zostavy na všetkých miestach naraz (stránka s api.kits: kalendár Recepcie); posúdenie zostavy na parcele vie každá stránka (view.fit) */
  const KITS = typeof api.kits === 'function', crowd = createCrowd({ scene, CAMP, api, byId, shadows: () => { renderer.shadowMap.needsUpdate = true; wake(600); } });
  /* pohľad v izbe parcely sa dá otočiť aj tlačidlami: keď veci zaberú celú parcelu, ťahaním sa nedá chytiť prázdne miesto.
     Vzhľad berú z .c3r-acts (okrúhle tlačidlá vybranej veci), umiestnenie je tu (nižšie v <style>), aby ho netrebalo držať v troch šablónach. */
  const viewCtl = document.createElement('div');
  viewCtl.className = 'c3r-acts c3r-view'; viewCtl.setAttribute('role', 'group'); viewCtl.setAttribute('aria-label', L('Pohľad na parcelu'));
  viewCtl.style.cssText = 'grid-area:tool;justify-self:end;gap:4px;padding:5px;border-radius:999px;background:var(--paper);border:1px solid var(--line);box-shadow:var(--sh-2)';
  /* Poloha ovládača a to, ako mu uhnú susedné vrstvy, závisí od veľkosti okna, preto je v <style> (stále jeden zdroj pre všetky šablóny).
     Bežne stojí zvislo v strede pravého okraja. Nízky telefón na výšku (aj iPhone s lištami Safari): nápoveď mu nechá voľný pravý okraj
     a ovládač sedí nad miestom pre kartu vybranej veci. Veľmi nízke okno v telefónnom rozložení: ovládač leží vodorovne hore.
     Telefón na šírku (rozloženie s panelom vľavo): nápoveď aj karta vybranej veci sa držia vľavo.
     Výber miesta: keď je otvorená karta parcely, výzva „Kliknite na miesto…“ nad legendou sa skryje (miesto je už vybrané) a legenda
     ostane jednoriadková, inak by na širšom okne siahala pod spodok karty (karta stojí 66 px nad spodkom, legenda s výzvou má 62 px + 12 px). */
  if (!document.getElementById('c3r-view-css')) {
    const st = document.createElement('style'); st.id = 'c3r-view-css';
    st.textContent = '.c3,.c3r,.c3r>*{touch-action:none;overscroll-behavior:none}.c3r{-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}.c3r-cards{touch-action:pan-y}.c3r-tabs,.c3r-subs{touch-action:pan-x}'   // prst na katalógu ho len posúva, nikdy nepriblíži stránku
      + '@media (max-width:760px),(orientation:portrait) and (max-width:1024px){.c3r-tabs~.c3r-cards:not(.kit){touch-action:pan-x}}@media (max-height:480px) and (orientation:landscape){.c3r-tabs~.c3r-cards:not(.kit){touch-action:pan-y}}'
      + '.c3.c3-zoomed,.c3.c3-zoomed canvas,.c3-zoomed .c3r,.c3-zoomed .c3r>*{touch-action:auto!important}'
      + '.c3r .c3r-view{align-self:center;flex-direction:column;margin:10px}'
      + '@media (max-width:760px) and (max-height:780px){.c3r .c3r-hint{margin-right:74px}}'
      + '@media (max-width:760px) and (max-height:700px){.c3r .c3r-view{align-self:end;margin-bottom:clamp(10px,calc(56dvh - 246px),93px)}}'
      + '@media (max-width:760px) and (min-height:601px){.c3r:has(>.c3r-tool:not([hidden]))>.c3r-view{align-self:end;margin-bottom:clamp(10px,calc(56dvh - 246px),max(93px,calc(28dvh - 115px),calc(var(--karta,0px) + 16px)))}}'   // nad kartou vybranej veci, akokoľvek je vysoká (--karta z room.js); inak ostáva, kde bol
      + '@media (max-width:340px) and (max-height:600px){.c3r .c3r-view{margin-bottom:96px}.c3r .c3r-view button{height:42px;min-height:42px}}'   // najužší telefón: karta vybranej veci má štyri riadky
      + '@media (max-width:760px) and (max-height:600px){.c3r .c3r-view{flex-direction:row;align-self:start;margin:6px 10px 10px}.c3r .c3r-hint{margin-right:8px}.c3r:has(>.c3-day.on) .c3r-view{margin-top:86px}}'
      + '@media (min-width:761px) and (max-width:940px) and (max-height:600px){.c3r .c3r-hint{justify-self:start;max-width:min(52ch,calc(100% - 94px))}.c3r:has(>.c3-day:not([hidden]))>.c3r-hint{margin-left:calc(var(--den,86px) + 18px);max-width:min(52ch,calc(100% - var(--den,86px) - 100px))}.c3r .c3r-tool{justify-self:start;width:min(380px,calc(100% - 94px))}}'
      + '.c3:has(.c3-card:not([hidden])) .c3-legend>b{display:none}'
      + '.c3-turn button:disabled,.c3 .c3-zoom button[aria-disabled="true"]{opacity:.38;cursor:default}'   // otočenie prehľadu: smer, ktorý ešte nemá záber
      /* nastavenie času: v izbe tlačidlo a riadok s posuvníkom hore nad parcelou, v prehľade okrúhle tlačidlo medzi ovládačmi vpravo */
      + '.c3-day{pointer-events:auto;position:relative}.c3-day[hidden],.c3-day [hidden]{display:none!important}.c3r>.c3-day{grid-area:tool;align-self:start;justify-self:start;margin:10px;z-index:2}.c3r>.c3-day.on{width:min(420px,calc(100% - 20px))}'
      + '.c3-day-b{display:flex;align-items:center;justify-content:center;gap:7px;min-height:44px;padding:0 16px 0 12px;border:0;border-radius:999px;background:var(--paper);color:var(--ink);font:inherit;font-size:.9375rem;font-weight:600;box-shadow:var(--sh-2);cursor:pointer}'
      + '.c3-ctl .c3-day-b{width:48px;height:48px;padding:0;border-radius:16px}.c3-ctl .c3-day-b span{display:none}.c3-ctl .c3-day.on{width:min(340px,calc(100vw - 24px));z-index:3}.c3>.c3-day.on{position:absolute;left:12px;top:var(--day-top,72px);width:min(420px,calc(100% - 24px));z-index:5}.c3:has(>.c3-day.on) .c3-turn{margin-top:calc(var(--day-top,12px) + var(--day-h,70px) - 2px)}.c3-busy{position:absolute;left:50%;top:var(--day-top,72px);translate:-50% 0;z-index:3;margin:0;padding:8px 14px;border-radius:999px;background:var(--paper);color:var(--ink);box-shadow:var(--sh-2);font-size:.875rem;font-weight:600;white-space:nowrap;pointer-events:none}.c3-busy[hidden]{display:none}.c3.rooming:has(.c3-busy:not([hidden])) .c3r-hint:not(.warn),.c3.rooming:has(.c3r-hint.warn) .c3-busy{visibility:hidden}.c3-day.cram{visibility:hidden!important}'
      + '.c3-day-p{display:grid;grid-template-columns:auto minmax(0,1fr) 44px;align-items:center;gap:0 10px;padding:2px 4px 8px 16px;border-radius:20px;background:var(--paper);color:var(--ink);box-shadow:var(--sh-2)}'
      + '.c3-day-p output{min-width:3em;font-size:1.0625rem;font-weight:700;font-variant-numeric:tabular-nums}.c3-day-p input{width:100%;min-width:0;height:44px;margin:0;accent-color:var(--ink);cursor:pointer;touch-action:none}.c3 .c3-day-p input:focus-visible{outline:none}.c3-day-p:has(input:focus-visible){outline:2px solid var(--ink);outline-offset:-4px}'
      + '.c3-day-x{width:44px;height:44px;display:grid;place-items:center;border:0;border-radius:50%;background:transparent;color:var(--ink);cursor:pointer}.c3-day-p p{grid-column:1/-1;margin:-4px 12px 0 0;font-size:.875rem;line-height:1.35;color:var(--muted)}'
      + '.c3r:has(.c3-day.on)>.c3r-hint:not(.warn){display:none}'
      + '@media (max-width:760px){.c3r>.c3-day.on{width:calc(100% - 88px)}}@media (max-width:1100px){.c3r:has(>.c3-day:not([hidden]))>.c3r-hint{margin-left:calc(var(--den,86px) + 18px)}}'   // na telefóne vedľa tlačidiel otáčania, nie cez ne
      + '.c3 .c3-stack button:focus-visible{outline-offset:-3px;border-radius:12px}'   // rámik fokusu dovnútra: .c3-stack má overflow:hidden a vonkajší rámik orezal
      /* náhradný vzhľad prvkov izby, ktoré stránka nemusí poznať (aplikácia Recepcia má vlastnú, staršiu kópiu štýlov izby): úchyt panela skrytý,
         riadok autorov modelov drobným sivým písmom cez celú šírku. :where() = nulová váha, vlastné pravidlá stránky (stránka pre hostí) vždy vyhrajú */
      + ':where(.c3r-grip){display:none}:where(.c3r-src){grid-column:1/-1;margin:2px 4px 0;color:var(--muted,#6b6b6b);font-size:.75rem;line-height:1.4}:where(.c3r-src a){color:inherit}'
      + '@media (max-width:760px){:where(.c3r-src){flex:0 0 150px;align-self:center;margin:0 4px}}';
    document.head.appendChild(st);
  }
  viewCtl.innerHTML = '<button type="button" data-v="l" aria-label="' + L('Otočiť pohľad doľava') + '">' + ico('rotl') + '</button><button type="button" data-v="r" aria-label="' + L('Otočiť pohľad doprava') + '">' + ico('rotr') + '</button>'
    + '<button type="button" data-v="top" aria-label="' + L('2D, pohľad zhora') + '" style="font-weight:700;font-size:.9375rem;letter-spacing:.01em">2D</button>';
  host.querySelector('.c3r').appendChild(viewCtl);
  const topBtn = viewCtl.querySelector('[data-v="top"]');
  function syncView(top) { topLabel(topBtn, top); }
  function orbitBy(dAz, pol) {            // otočenie okolo parcely o uhol, prípadne na daný sklon
    const t = controls.target, sph = new THREE.Spherical().setFromVector3(camera.position.clone().sub(t)), a0 = sph.theta, p0 = sph.phi, p1 = pol == null ? p0 : pol;
    const step = (k) => { sph.theta = a0 + dAz * k; sph.phi = Math.max(0.02, p0 + (p1 - p0) * k); camera.position.setFromSpherical(sph).add(t); };
    if (still) { anim = null; step(1); controls.update(); } else anim = { t0: performance.now(), dur: 380, step };
  }
  /* 2D ťuknuté počas príletu k parcele alebo sťahovania záberu: vykoná sa hneď, ako to pôjde (predtým sa ťuknutie stratilo) */
  let tiltT = 0;
  function tiltSoon(top, n) { clearTimeout(tiltT); if (!PH || mode !== 'room') return; PH.tiltTo(top).then((ok) => { if (!ok && n > 0 && mode === 'room' && PH.top !== top) tiltT = setTimeout(() => tiltSoon(top, n - 1), 200); }); }
  /* podržané tlačidlo otáča plynulo, kým ho človek nepustí, a obraz ostane presne tam; krátky ťuk otočí o kúsok */
  function podrz(el, smie) {
    let tm = 0, raf = 0, ide = false, bol = false;
    const stoj = () => { clearTimeout(tm); if (!ide) return; ide = false; cancelAnimationFrame(raf); PH.rotEnd(true); setTimeout(() => { bol = false; }, 80); };
    el.addEventListener('pointerdown', (e) => {
      const b = e.target.closest('button'), s = b && { l: 1, r: -1 }[b.dataset.v || b.dataset.t]; if (!s || e.button > 0 || !smie()) return; stoj(); PH.warm();
      tm = setTimeout(() => { if (!smie() || !PH.rotStart()) return; ide = bol = true; const t0 = performance.now(), go = () => { if (!ide) return; if (!smie()) { stoj(); return; } PH.rotMove(s * (performance.now() - t0) * 0.055); raf = requestAnimationFrame(go); }; go(); }, 300);
    });
    ['pointerup', 'pointercancel', 'blur'].forEach((n) => window.addEventListener(n, stoj)); el.addEventListener('pointerleave', stoj); el.addEventListener('contextmenu', (e) => { if (ide) e.preventDefault(); });
    el.addEventListener('click', (e) => { if (bol) { bol = false; e.stopImmediatePropagation(); e.preventDefault(); } }, true);
  }
  podrz(viewCtl, () => mode === 'room' && PH && PH.on && PH.place === roomId && !phLive);
  viewCtl.addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b || mode !== 'room') return;
    if (PH && PH.on && PH.place === roomId && !phLive) {   // zábery: otočenie na susedný záber, 2D = záber zhora (17. 12. 2026: žiadne živé 3D)
      if (b.dataset.v === 'top') tiltSoon(!PH.top, 24); else PH.rotate(b.dataset.v === 'l' ? 1 : -1);
      return;
    }
    if (b.dataset.v === 'top') { const top = controls.getPolarAngle() > 0.12; orbitBy(0, top ? 0.02 : ROOM_TILT); syncView(top); }   // podľa skutočného sklonu, nie podľa nápisu
    else orbitBy(b.dataset.v === 'l' ? -Math.PI / 4 : Math.PI / 4);
  });
  controls.addEventListener('change', () => { if (mode === 'room' && !anim) { const top = controls.getPolarAngle() < 0.12; if (top !== (topBtn.textContent === '3D')) syncView(top); } });   // po ručnom naklonení (aj počas dobehu) nápis sedí so skutočným pohľadom
  /* plocha bez čísla (voľné státie, stanová lúka): presné miesto prideľuje recepcia, v izbe si hosť poskladá zostavu na vzorovom mieste. Cenník kempu: voľné státie najviac 50 m²,
     preto 5,5 × 9 m pre vozidlo a 7 × 7 m pre stan
     v strede plochy; stanová lúka (allow bez karavanu a obytného auta) neponúkne záložku Obytné */
  function roomRaw(u, raw) { const al = (CAMP.types[raw.t] || {}).allow || null; return u.unit === 'zone' ? { w: (al ? 7 : 5.5) * S, h: (al ? 7 : 9) * S, ang: 0, allow: al } : raw; }
  let asked = 0;
  function enterRoom(id, got) {
    const u = byId[id], raw0 = CAMP.parcels.find((p) => p.id === id); if (!u || !raw0 || !ready || u.unit === 'cabin') return Promise.resolve(false);
    /* stránka pre hostí: do izby sa vojde, až keď je stiahnutý záber parcely; dovtedy ostane na obraze mapa, nikdy nie kus cudzieho miesta */
    if (SIMPLE && !got && phOn() && PH.has(id)) {
      const my = ++asked, still2 = () => my === asked && mode === 'map'; let n = 0; phBusy++;
      const go = () => PH.front(id).then(() => { phBusy--; if (!still2()) return false; return enterRoom(id, true); }, () => {   // výpadok signálu: stránka to povie a izba sa otvorí, keď sa záber stiahne
        if (!still2()) { phBusy--; return false; }
        shotSay(true); return new Promise((r) => setTimeout(r, Math.min(8000, 1200 * Math.pow(1.6, n++)))).then(() => { if (still2()) return go(); phBusy--; return false; });
      });
      return go();
    }
    const raw = roomRaw(u, raw0);
    tmap.stop();                           // dobeh posunu mapy sa pri vstupe do izby zastaví
    if (mode === 'walk') setMode('map');
    if (solo) hideUnit(true);
    liveFor(id);
    holdPage(true); api.select(id); mode = 'room'; roomId = id; anim = null; card.hidden = true; cardId = null; host.classList.add('rooming');
    if (KITS) crowd.hide(id);              // na tejto parcele teraz kreslí zostavu izba (plné modely, dá sa upravovať)
    /* na parcele: pohľad je šikmý (nie kolmo zhora) a ťahaním mimo vecí sa otáča okolo parcely, od pohľadu zhora až takmer k zemi; kolieskom
       alebo dvoma prstami sa približuje. Posúvať sa nedá, parcela ostáva v strede. Keď veci zaberú celú parcelu, pohľad otočia tlačidlá
       vpravo (viewCtl). Na začiatku leží dlhšia strana parcely pozdĺž dlhšej strany voľného obrazu. */
    controls.enabled = true; orbitCtl(3);
    const P = room.enter(u, raw), f = room.free(), a = (raw.ang || 0) * Math.PI / 180, fromX = (P.h > P.w) === (f.w > f.h), ax = fromX ? [Math.cos(a), Math.sin(a)] : [-Math.sin(a), Math.cos(a)];
    const tan = Math.tan(camera.fov * Math.PI / 360), across = (fromX ? P.h : P.w) + 2.4, along = (fromX ? P.w : P.h) + 2.4;   // +2,4 m na kóty okolo parcely
    /* šikmý pohľad: hĺbka parcely je na obraze skrátená (cos), veci na nej pridajú výšku (3 m × sin) a bližší okraj je ku kamere bližšie o pol hĺbky × sin */
    const sp = Math.sin(ROOM_TILT), cp = Math.cos(ROOM_TILT);
    const d = clamp(Math.max((along * cp + 3 * sp) * 1.12 * f.full / (2 * tan * Math.max(120, f.h)), across * 1.08 * f.full / (2 * tan * Math.max(120, f.w)) + along / 2 * sp), 8, 140); controls.maxDistance = d * 2.4;
    const from = { t: controls.target.clone(), p: camera.position.clone() }, t = new THREE.Vector3(u.c[0], 0, u.c[1]), p = new THREE.Vector3(t.x + ax[0] * d * sp, d * cp, t.z + ax[1] * d * sp);
    syncView(false);
    if (PH && PH.on && PH.has(id)) { phLive = false; anim = null; controls.enabled = false; placeShot(id, { corners: unitCorners(u), ...(SIMPLE ? { k: 0, jump: true } : {}) }); }
    else if (still) { controls.target.copy(t); camera.position.copy(p); } else anim = { t0: performance.now(), dur: 900, step(k) { controls.target.lerpVectors(from.t, t, k); camera.position.lerpVectors(from.p, p, k); } };
    fadeTrees(niceTrees, true); size(); update();
    const bk = host.querySelector('.c3r-back, .c3r-panel h2'); if (bk) bk.focus({ preventScroll: true });   // klávesnica a čítačka pokračujú v izbe, nie na začiatku stránky
    return Promise.resolve(true);
  }
  function leaveRoom(done) {
    const id = roomId; if (mode !== 'room') return; holdPage(false); phTry++; shotSay(false);
    if (api.kit) api.kit(room.summary(), room.badCount());
    room.exit(); fadeTrees(niceTrees, false); mode = 'map'; anim = null; host.classList.remove('rooming');
    if (phLive) { phLive = false; liveLight(); }   // z pohľadu zhora späť na zábery
    if (KITS) { room.clear(); crowd.hide(null); }   // uložená zostava sa vráti medzi ostatné v kempe
    controls.enabled = true; mapCtl();
    size(); update();
    if (done) { api.book(id); if (NOCARD) focusCat(false); } else { showCard(id); if (CATS) focusCat(false); else flyTo(byId[id]); }
  }

  /* ---------------- žiadosť vedľa 3D: stránka ukáže formulár popri plátne a prehliadka drží pohľad pri jednej parcele.
     Pohľad je šikmý ako v izbe parcely, ťahaním sa otáča, kolieskom alebo dvoma prstami približuje; iné miesto sa vybrať nedá
     (karta, prepínač veľkostí a legenda sú skryté cez .c3-solo), veci poskladané v izbe parcely ostávajú na parcele stáť. */
  function liveFor(id) {                   // miesto bez záberov (sada nie je úplná): izba a žiadosť pri ňom sú živé 3D, ovládanie ako bez fotiek
    if (!phOn() || PH.has(id) || !CAMP.parcels.some((p) => p.id === id)) return;   // chatka a ubytovňa: živá kamera by ich nezarámovala, ostáva záber prehľadu
    dress(); phLive = true; liveLight(); camera.clearViewOffset(); camera.fov = 45; camera.far = SPAN * 8; size();
    const u = byId[id]; if (u) { controls.target.set(u.c[0], 0, u.c[1]); controls.update(); }   // prelet začne zo záberu prehľadu s pohľadom na miesto
  }
  /* záber miesta sa nestiahol (výpadok signálu): mapa zatiaľ ostáva na celom kempe, stránka to povie (api.photo) a pokus sa opakuje, kým hosť na mieste ostáva */
  let phTry = 0, shotOut = false;
  function shotSay(out) { if (out === shotOut) return; shotOut = out; if (api.photo) api.photo(!out); }
  function placeShot(id, opt) {
    const my = ++phTry; let n = 0;
    const here = () => my === phTry && phOn() && (mode === 'room' ? roomId === id : solo === id);
    const go = () => PH.toPlace(id, opt).then(() => { if (my === phTry) shotSay(false); if (phOn()) photoLight(); }, () => { if (!here()) return; shotSay(true); setTimeout(() => { if (here()) go(); }, Math.min(8000, 1200 * Math.pow(1.6, n++))); });
    go();
  }
  function unitCorners(u) {                // rohy miesta pre výrez záberu (plocha bez čísla: vzorové miesto 10 × 10 m v strede)
    return u.unit === 'zone' ? [[u.c[0] - 5, u.c[1] - 5], [u.c[0] + 5, u.c[1] - 5], [u.c[0] + 5, u.c[1] + 5], [u.c[0] - 5, u.c[1] + 5]] : u.pts;
  }
  function soloCam(jump) {
    if (phOn() && solo && PH.has(solo)) { placeShot(solo, { corners: unitCorners(byId[solo]), jump, k: soloK }); return; }
    const u = byId[solo], raw = CAMP.parcels.find((p) => p.id === solo); if (!u || !raw || !ready) return;
    size();
    const w = Math.max(120, stage.clientWidth), h = Math.max(120, stage.clientHeight), a = (raw.ang || 0) * Math.PI / 180;
    const pw = raw.w ? raw.w / S : u.r * 1.4, ph = raw.h ? raw.h / S : u.r * 1.4, fromX = (ph > pw) === (w > h), ax = fromX ? [Math.cos(a), Math.sin(a)] : [-Math.sin(a), Math.cos(a)];
    const tan = Math.tan(camera.fov * Math.PI / 360), across = (fromX ? ph : pw) + 2.4, along = (fromX ? pw : ph) + 2.4, sp = Math.sin(ROOM_TILT), cp = Math.cos(ROOM_TILT);
    /* okolo parcely ostane kus kempu (o tretinu väčší odstup než v izbe), aby bolo vidieť, kde leží */
    const d = clamp(Math.max((along * cp + 3 * sp) * 1.12 / (2 * tan), across * 1.08 * h / (2 * tan * w) + along / 2 * sp) * 1.32, 10, 150);
    controls.maxDistance = d * 2.4;
    const t = new THREE.Vector3(u.c[0], 0, u.c[1]), p = new THREE.Vector3(t.x + ax[0] * d * sp, d * cp, t.z + ax[1] * d * sp);
    if (jump || still) { anim = null; controls.target.copy(t); camera.position.copy(p); controls.update(); return; }
    const from = { t: controls.target.clone(), p: camera.position.clone() };
    anim = { t0: performance.now(), dur: 900, step(k) { controls.target.lerpVectors(from.t, t, k); camera.position.lerpVectors(from.p, p, k); } };
  }
  let soloK;                             // smer záberu, ktorý si stránka vyžiada (0 = spredu, číslo parcely sa číta zdola); inak najvhodnejší podľa tvaru plátna
  function showUnit(id, opt) {
    if (!byId[id] || mode === 'room') return false;
    if (mode === 'walk') setMode('map');
    soloK = opt && opt.k != null ? opt.k : undefined; solo = id; card.hidden = true; cardId = null; host.classList.add('c3-solo');
    liveFor(id);
    controls.enabled = !phOn(); orbitCtl(6);
    fadeTrees(niceTrees, true); setHint(); soloCam(false); update();
    return true;
  }
  function hideUnit(quiet) {            // quiet: bez návratu ku karte a prehľadu (nasleduje izba parcely alebo zatvorenie prehliadky)
    asked++; phTry++; shotSay(false); if (PH) PH.drop();   // čo sa ešte sťahuje, sa už neukáže
    const id = solo; if (!id) return;
    solo = null; anim = null; host.classList.remove('c3-solo'); fadeTrees(niceTrees, false);
    if (phLive) { phLive = false; liveLight(); }   // žiadosť pri mieste bez záberov bola živá: späť na zábery
    mapCtl();
    setHint(); update();
    if (quiet || !ready) return;
    if ((api.units() || []).some((s) => s.id === id && s.sel)) showCard(id);
    if (CATS) focusCat(false); else flyTo(byId[id]);
  }

  /* ---------------- ukazovateľ: klik na miesto, v prechádzke rozhliadanie a chôdza */
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(), fingers = new Set(); let down = null;
  function hitGround(e) {
    const r = renderer.domElement.getBoundingClientRect();
    ndc.set((e.clientX - r.left) / r.width * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    const h = ray.intersectObjects(scene.children, true).find((x) => x.object.parent !== overlays && !(mode === 'map' && x.object.userData.tree));   // v prehľade sa vyberá aj cez korunu stromu
    return h ? h.point : null;
  }
  const unitAt = (x, z) => UNITS.find((u) => inPoly(x, z, u.pts)) || null;
  function unitNear(p, e) {              // prst je hrubší než myš: ťuk na zem tesne vedľa miesta vyberie najbližšie do 14 css px
    const u = unitAt(p.x, p.z), prst = e.pointerType === 'touch'; if (u || (!prst && !WHOLE) || p.y > 0.5) return u;
    const r = renderer.domElement.getBoundingClientRect(), v = new THREE.Vector3(); let best = null, bd = prst ? 14 : 8;
    UNITS.forEach((q) => q.pts.forEach((a, i) => {          // najbližší bod každej hrany premietnutý na obrazovku
      const b = q.pts[(i + 1) % q.pts.length], dx = b[0] - a[0], dz = b[1] - a[1], t = clamp(((p.x - a[0]) * dx + (p.z - a[1]) * dz) / (dx * dx + dz * dz || 1), 0, 1);
      v.set(a[0] + dx * t, q.top, a[1] + dz * t).project(camera); if (v.z > 1) return;
      const d = Math.hypot(r.left + (v.x + 1) / 2 * r.width - e.clientX, r.top + (1 - v.y) / 2 * r.height - e.clientY);
      if (d < bd) { bd = d; best = q; }
    }));
    return best;
  }
  renderer.domElement.addEventListener('pointerdown', (e) => {
    if (mode === 'room') { down = null; return; }         // v izbe parcely má ukazovateľ room.js
    if (e.button > 0) { down = null; return; }            // pravé tlačidlo otáča pohľad, miesto nevyberá
    stopFly();
    if (e.isPrimary) fingers.clear();
    fingers.add(e.pointerId);
    if (fingers.size > 1) { down = null; return; }               // druhý prst = priblíženie alebo otáčanie, nie výber
    down = { x: e.clientX, y: e.clientY, yaw: walk.yaw, pitch: walk.pitch, moved: false, id: e.pointerId };
    if (mode === 'walk') renderer.domElement.setPointerCapture(e.pointerId);
  });
  renderer.domElement.addEventListener('pointermove', (e) => {
    if (!down || down.id !== e.pointerId) return;
    const dx = e.clientX - down.x, dy = e.clientY - down.y;
    if (Math.hypot(dx, dy) > 6) down.moved = true;
    if (mode === 'walk' && down.moved) { walk.yaw = down.yaw - dx * 0.0045; walk.pitch = clamp(down.pitch - dy * 0.0035, -0.9, 0.6); }
  });
  renderer.domElement.addEventListener('pointerup', (e) => {
    fingers.delete(e.pointerId);
    const d = down; down = null; if (!d || d.id !== e.pointerId || d.moved || !ready || mode === 'room' || solo) return;
    if (mode === 'map' && api.tap && api.tap(e.clientX, e.clientY)) return;   // značka budovy
    if (api.pickable && !api.pickable()) return;
    let p, u = null;
    if (phOn()) { const q = photoPick(e); if (!q) return; p = q[0]; u = q[1];
    } else { p = hitGround(e); if (!p) return; u = mode === 'map' ? unitNear(p, e) : unitAt(p.x, p.z); }
    if (mode === 'map' && CATS) {          // miesto mimo ponuky (plochy prideľuje recepcia) sa nevyberá; parcela inej veľkosti prepne kategóriu
      const s = u && (api.units() || []).find((q) => q.id === u.id);
      if (!s || s.cat == null) { card.hidden = true; cardId = null; return; }
      if (!s.on) api.setCat(s.cat);
      choose(u.id, false); if (!SIMPLE && (tallStage() || NOCARD)) panTo(u); return;
    }
    if (mode === 'map') { if (u) choose(u.id, false); else { card.hidden = true; cardId = null; } return; }
    if (p.y > 2.5) return;                                   // strecha alebo koruna stromu: tam sa nejde
    walk.go = { x: p.x, z: p.z }; if (u) choose(u.id, false);
  });
  renderer.domElement.addEventListener('pointercancel', (e) => { fingers.delete(e.pointerId); down = null; });
  function photoPick(e) {                // miesto pod ukazovateľom na záberoch: [bod na zemi, miesto alebo null]
    const h = PH.hit(e.clientX, e.clientY); if (!h || PH.kind !== 'o') return null; let u = null;
    if (h.surf && h.surf.y > 1.2) { const q = unitAt(h.surf.x, h.surf.z); if (q && q.lodge) u = q; }
    return [h.ground, u || unitNear(h.ground, e)];
  }
  /* myš nad miestom, ktoré sa dá otvoriť: ruka ako nad tlačidlom */
  let hovAt = 0, hovOn = false; const hov = (on) => { if (on !== hovOn) { hovOn = on; renderer.domElement.style.cursor = on ? 'pointer' : ''; } };
  let hovT = 0; const hovPos = (e) => {   // najviac raz za 50 ms; posledná poloha sa vyhodnotí vždy, aj keď myš zastala hneď po predchádzajúcej
    clearTimeout(hovT); if (e.buttons || !phOn() || mode !== 'map' || solo || PH.moving) { hov(false); return; }
    const t = performance.now(); if (t - hovAt < 50) { const p = { clientX: e.clientX, clientY: e.clientY, pointerType: 'mouse' }; hovT = setTimeout(() => hovPos(p), 55); return; } hovAt = t;
    if (api.tap && api.tap(e.clientX, e.clientY, true)) { hov(true); return; } if (api.pickable && !api.pickable()) { hov(false); return; }
    const q = photoPick(e); hov(!!(q && q[1]));
  };
  renderer.domElement.addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse' && NOCARD) hovPos(e); });
  renderer.domElement.addEventListener('pointerleave', () => { clearTimeout(hovT); hov(false); });
  const KEY = { ArrowUp: 'f', KeyW: 'f', ArrowDown: 'b', KeyS: 'b', KeyA: 'l', KeyD: 'r', ArrowLeft: 'tl', ArrowRight: 'tr' };
  const onKey = (e, v) => {
    if (!KEY[e.code]) return;
    if (!v) { walk.keys[KEY[e.code]] = false; return; }           // pustenie platí vždy, aj keď fokus medzitým prešiel do rolety
    if (mode !== 'walk' || !running || e.ctrlKey || e.metaKey || e.altKey || /^(SELECT|INPUT|TEXTAREA)$/.test((e.target.tagName || ''))) return;   // Ctrl+S, Ctrl+D… patria prehliadaču
    stopFly(); walk.keys[KEY[e.code]] = true; walk.go = null; e.preventDefault();
  };
  const kd = (e) => onKey(e, true), ku = (e) => onKey(e, false), kb = () => { walk.keys = {}; };   // strata fokusu okna: keyup by už neprišiel
  window.addEventListener('keydown', kd); window.addEventListener('keyup', ku); window.addEventListener('blur', kb);
  fwd.addEventListener('pointerdown', () => { walk.keys.f = true; walk.go = null; });
  ['pointerup', 'pointerleave', 'pointercancel'].forEach((n) => fwd.addEventListener(n, () => { walk.keys.f = false; }));

  const homeEl = $('[data-home]'); if (homeEl) { homeEl.addEventListener('click', goHome); if (WHOLE) homeEl.parentNode.hidden = true; }
  host.querySelectorAll('.c3-seg button[data-mode]').forEach((b) => b.addEventListener('click', () => (b.dataset.mode === 'fly' ? startFly() : setMode(b.dataset.mode))));
  /* prelet: plynulý pohyb po trase kempu vo výške očí (camp.json: tour); zastaví ho dotyk, kláves alebo koniec trasy, hosť potom pokračuje pešo */
  let fly = null;
  function startFly() {
    if (!ready || !CAMP.tour) return; setMode('walk');
    const curve = new THREE.CatmullRomCurve3(CAMP.tour.map((p) => { const w = W(p); return new THREE.Vector3(w[0], EYE, w[1]); }), false, 'centripetal');
    fly = { curve, len: curve.getLength(), t: 0 }; walk.go = null; walk.pitch = -0.04;
    const b = host.querySelector('.c3-seg [data-mode="fly"]'); if (b) b.setAttribute('aria-pressed', 'true'); host.querySelector('.c3-seg [data-mode="walk"]').setAttribute('aria-pressed', 'false');
    hint.textContent = L('Prelet kempom. Dotykom alebo klávesom ho zastavíte a pokračujete pešo.');
  }
  function stopFly() { if (!fly) return; fly = null; const b = host.querySelector('.c3-seg [data-mode="fly"]'); if (b) b.setAttribute('aria-pressed', 'false'); if (mode === 'walk') { host.querySelector('.c3-seg [data-mode="walk"]').setAttribute('aria-pressed', 'true'); setHint(); } }
  function flyStep(dt) {
    fly.t += (still ? 6 : 3.2) * dt / fly.len; if (fly.t >= 0.995) { stopFly(); return; }
    const p = fly.curve.getPointAt(fly.t), a = fly.curve.getPointAt(Math.min(1, fly.t + 6 / fly.len)), want = Math.atan2(a.x - p.x, -(a.z - p.z));
    let d = want - walk.yaw; d = Math.atan2(Math.sin(d), Math.cos(d)); walk.yaw += d * Math.min(1, dt * 2.2); walk.x = p.x; walk.z = p.z;
  }
  const zoom = (k) => { const v = camera.position.clone().sub(controls.target); v.setLength(clamp(v.length() * k, controls.minDistance, controls.maxDistance)); camera.position.copy(controls.target).add(v); };
  const selAt = () => (UNITS.find((u) => u.sel) || {}).c;   // plus a mínus držia v strede vybrané miesto
  const zinEl = $('.c3-zin'), zoutEl = $('.c3-zout');
  zinEl.addEventListener('click', () => (phOn() ? PH.zoomTo(1.45, selAt()) : zoom(0.7))); zoutEl.addEventListener('click', () => (phOn() ? PH.zoomTo(0.69, selAt()) : zoom(1.4)));
  /* otočenie prehľadu zo záberov tlačidlami; stav (2D/3D, čo sa dá) sa zosúladí každý snímok, lebo sa mení aj ťahom */
  const turnEl = $('.c3-turn'); let turnSig = '';
  if (turnEl) podrz(turnEl, () => phOn() && mode === 'map');
  if (turnEl) turnEl.addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b || !phOn() || b.disabled) return; PH.warm(); if (b.dataset.t === 'top') PH.tiltTo(!PH.top); else PH.rotate(b.dataset.t === 'l' ? 1 : -1); const u = WHOLE && UNITS.find((q) => q.sel); if (u) reach(u.id); });   // po otočení ostane vybrané miesto na obraze
  function syncTurn() {
    if (mode === 'room' && PH && PH.on && PH.place === roomId && !phLive && (topBtn.textContent === '3D') !== PH.top) syncView(PH.top);   // izba: nápis 2D/3D podľa záberu
    if (WHOLE && homeEl) { const h = !phOn() || mode !== 'map' || PH.home || PH.moving; if (h !== homeEl.parentNode.hidden && !(phOn() && PH.moving)) homeEl.parentNode.hidden = h; }   // „Celý kemp“ len keď je mapa priblížená alebo otočená
    if (phOn() && !PH.moving) { const r = PH.range; [zinEl, zoutEl].forEach((b, i) => { const off = String(!r[i]); if (b.getAttribute('aria-disabled') !== off) b.setAttribute('aria-disabled', off); }); }   // na doraze je plus alebo mínus vypnuté
    if (!turnEl) return;
    const on = phOn() && mode === 'map', sig = on ? +PH.canTurn + ':' + +PH.canTilt + ':' + +PH.top : '-'; if (sig === turnSig) return; turnSig = sig;
    turnEl.hidden = !on || (!PH.canTurn && !PH.canTilt); if (!on) return;
    turnEl.querySelectorAll('[data-t="l"], [data-t="r"]').forEach((b) => { b.disabled = !PH.canTurn; });
    const tb = turnEl.querySelector('[data-t="top"]'); if (tb) { tb.hidden = !PH.canTilt; topLabel(tb, PH.top); }
  }
  /* spodný list stránky (api.cover) prekryje na nízkom okne a malom telefóne ovládače vpravo: prekrytá skupina sa skryje celá, aby z nej
     netrčal odrezaný kus a fokus klávesnice neodchádzal pod list (WCAG 2.4.11). Po zbalení listu sa vráti. */
  const sheetCtl = typeof api.cover === 'function' ? [$('.c3-zoom'), turnEl].filter(Boolean) : [];
  function syncSheet() {
    if (!sheetCtl.length) return; const c = api.cover();
    sheetCtl.forEach((el) => {
      const r = el.getBoundingClientRect(), under = !!c && r.height > 0 && r.bottom > c.top + 1 && r.left < c.right && r.right > c.left;
      if (under !== (el.style.visibility === 'hidden')) el.style.visibility = under ? 'hidden' : '';
    });
  }
  $('.c3-x').addEventListener('click', () => { card.hidden = true; cardId = null; });
  /* karta na telefóne a na nízkom okne je spodný list s úchytom (apple-design): zbalená ukáže parcelu, cenu a hlavné tlačidlo,
     rozbalená aj doplnky a zariadenie parcely. Úchyt sa ťahá 1:1 s prstom, po pustení rozhodne premietnutý koniec pohybu
     (rýchlosť × 0,99 / 0,01), pružina pokračuje z aktuálnej polohy rýchlosťou prsta a dá sa kedykoľvek znova chytiť. */
  if (CATS) {
    const grip = $('.c3-grip'), more = $('.c3-more'), small = matchMedia('(max-width: 760px), (max-height: 480px)'), calm = matchMedia('(prefers-reduced-motion: reduce)');
    let raf = 0, y = 0, v = 0;
    const put = (q) => { y = q; card.style.translate = Math.abs(q) < 0.3 ? '' : '0 ' + q.toFixed(1) + 'px'; };
    const settle = (vel) => {                // pružina k 0: odozva 0,32 s, kritické tlmenie, s rýchlosťou z gesta jemný prekmit (0,85)
      cancelAnimationFrame(raf); v = vel || 0;
      if (calm.matches) { put(0); return; }
      const w = 2 * Math.PI / 0.32, z = Math.abs(v) > 500 ? 0.85 : 1; let last = performance.now();
      const step = (now) => { const dt = Math.min(0.032, (now - last) / 1000); last = now; v += (-w * w * y - 2 * z * w * v) * dt; put(y + v * dt);
        if (Math.abs(y) < 0.4 && Math.abs(v) < 6) { put(0); return; } raf = requestAnimationFrame(step); };
      raf = requestAnimationFrame(step);
    };
    sheetOpen = (open, quiet, vel) => {      // FLIP: výška karty sa zmení naraz, pružina ju dovezie z miesta, kde bola
      const top0 = card.hidden ? 0 : card.getBoundingClientRect().top;
      card.classList.toggle('open', !!open); more.setAttribute('aria-expanded', !!open);
      if (quiet || card.hidden || !small.matches) { cancelAnimationFrame(raf); put(0); return; }
      put(0); const top1 = card.getBoundingClientRect().top; put(top0 - top1); settle(vel);
    };
    more.addEventListener('click', () => sheetOpen(!card.classList.contains('open')));
    let drag = null, gripAt = 0;
    grip.addEventListener('pointerdown', (e) => { if (!small.matches) return; cancelAnimationFrame(raf); drag = { id: e.pointerId, y0: e.clientY - y, hist: [[e.timeStamp, e.clientY]], moved: false }; grip.setPointerCapture(e.pointerId); });
    grip.addEventListener('pointermove', (e) => {
      if (!drag || e.pointerId !== drag.id) return; let d = e.clientY - drag.y0; if (Math.abs(d) > 6) drag.moved = true;
      const h = card.offsetHeight;
      if (d < 0) d = -(-d * h * 0.55) / (h + 0.55 * -d);   // nahor je doraz: odpor rastie (rubber band); rozbalenie rozhodne pustenie
      put(d); drag.hist.push([e.timeStamp, e.clientY]); if (drag.hist.length > 6) drag.hist.shift();
    });
    const end = (e) => {
      if (!drag || e.pointerId !== drag.id) return; const g = drag; drag = null; gripAt = performance.now();
      if (!g.moved) { sheetOpen(!card.classList.contains('open')); return; }   // ťuknutie na úchyt = prepnúť
      const a = g.hist[0], b = g.hist[g.hist.length - 1], vel = b[0] > a[0] ? (b[1] - a[1]) / (b[0] - a[0]) * 1000 : 0, end = y + vel / 1000 * 0.99 / 0.01;
      const open = card.classList.contains('open');
      if (end < -40 && !open) sheetOpen(true, false, vel);
      else if (end > 60 && open) sheetOpen(false, false, vel);
      else if (end > card.offsetHeight * 0.45 && !open) { put(0); card.hidden = true; cardId = null; }   // potiahnutie zbalenej karty dole ju zavrie
      else settle(vel);
    };
    grip.addEventListener('pointerup', end); grip.addEventListener('pointercancel', end);
    grip.addEventListener('click', () => { if (performance.now() - gripAt > 500) sheetOpen(!card.classList.contains('open')); });   // klávesnica (Enter, medzerník) a čítačka obrazovky: ťuknutie a ťah už vybavil pointerup
  }
  const sunUi = $('.c3-sun'), sunRange = sunUi.querySelector('input');
  if (TOP) sunUi.style.display = 'none';                 // jednoduchý 3D náhľad: bez voľby dennej doby
  function setHour(h) { hour = clamp(+h, 5, 21); sunRange.value = hour; const hm = Math.floor(hour) + ':' + String(Math.round(hour % 1 * 60)).padStart(2, '0'); sunUi.querySelector('output').textContent = hm; sunRange.setAttribute('aria-valuetext', hm); sunUi.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', +b.dataset.h === hour ? 'true' : 'false')); applyTheme(); }
  sunUi.addEventListener('click', (e) => { const b = e.target.closest('[data-h]'); if (b) setHour(b.dataset.h); });
  sunRange.addEventListener('input', () => setHour(sunRange.value));
  /* nastavenie času v zábere („zmizla možnosť nastavenia času, aby videli, ako budú mať tieň“, 20. 12. 2026): tlačidlo otvorí posuvník po polhodinách,
     na zemi sa vymení tieň a pri parcele sa vypíše, koľko z nej je v tieni. Zavretie vráti záber. V izbe je nad parcelou, inak medzi ovládačmi vpravo. */
  let dayUi = null, daySig = '', dayLast = 14;
  if (PH && PH.hours.length) {
    const H = PH.hours, hm = (h) => Math.floor(h) + ':' + String(Math.round(h % 1 * 60)).padStart(2, '0'), keyOf = (h) => 'h' + String(Math.floor(h)).padStart(2, '0') + String(Math.round(h % 1 * 60)).padStart(2, '0');
    dayUi = document.createElement('div'); dayUi.className = 'c3-day'; dayUi.hidden = true;
    dayUi.innerHTML = '<button type="button" class="c3-day-b" aria-expanded="false" aria-label="' + L('Tieň podľa hodiny') + '">' + ico('sun') + '<span>' + L('Tieň') + '</span></button>'
      + '<div class="c3-day-p" role="group" aria-label="' + L('Tieň podľa hodiny') + '" hidden><output></output><input type="range" min="0" max="' + (H.length - 1) + '" step="1" aria-label="' + L('Hodina dňa') + '"><button type="button" class="c3-day-x" aria-label="' + L('Zavrieť nastavenie času') + '">' + ico('close') + '</button><p></p></div>';
    if (sheetCtl.length) sheetCtl.push(dayUi);
    const covered = () => { const c = mode !== 'room' && typeof api.cover === 'function' ? api.cover() : null; return !!c && !c.soft; };   // soft: na počítači zakrýva spodok len lišta stránky, posúvač ostáva v stĺpci vpravo
      // telefón so spodným listom: otvorený posúvač ide pod kapsulu termínu, v stĺpci vpravo by ho list zakryl
    const bt = dayUi.querySelector('.c3-day-b'), pn = dayUi.querySelector('.c3-day-p'), rg = pn.querySelector('input'), out = pn.querySelector('output'), tx = pn.querySelector('p');
    const near = (h) => H.reduce((b, q, i) => (Math.abs(q - h) < Math.abs(H[b] - h) ? i : b), 0);
    const dayFor = () => PH.place || (UNITS.find((u) => u.sel) || {}).id || '';   // miesto, o ktorom hovorí veta pod posúvačom: v izbe a žiadosti zobrazené, nad mapou vybrané
    const text = () => { const h = H[+rg.value], id = dayFor(), p = id ? PH.shadeOf(id, h) : null, z = id && byId[id] && byId[id].unit === 'zone', k = p == null ? -1 : p < 5 ? 0 : p < 35 ? 1 : p < 65 ? 2 : p < 95 ? 3 : 4;   // slovami, bez percent
      const s = L(k < 0 ? 'Tieň v polovici júla' : (z ? ['Miesto je celé na slnku', 'V tieni je malá časť miesta', 'V tieni je polovica miesta', 'V tieni je väčšina miesta', 'V tieni je celé miesto'] : ['Parcela je celá na slnku', 'V tieni je malá časť parcely', 'V tieni je polovica parcely', 'V tieni je väčšina parcely', 'V tieni je celá parcela'])[k]);
      out.textContent = hm(h); if (tx.textContent !== s) tx.textContent = s; rg.setAttribute('aria-valuetext', hm(h) + ', ' + s);
      if (dayUi.parentNode === host) host.style.setProperty('--day-h', dayUi.offsetHeight + 'px'); };   // telefón: o toľko nižšie idú tlačidlá otáčania (veta má niekde dva riadky)
    const apply = () => { const h = H[+rg.value], q = sunAt(h); dayLast = h; text(); PH.setDay({ key: keyOf(h), el: q.el, az: q.az }).then((ok) => { if (ok && dayH !== h && !pn.hidden) { dayH = h; if (phOn()) photoLight(); } }, () => { tx.textContent = L('Tieň sa nepodarilo načítať. Skúste to znova.'); }); };
    const den = () => { if (bt.offsetWidth) dayUi.parentNode.style.setProperty('--den', bt.offsetWidth + 'px'); };   // šírka tlačidla (podľa jazyka): o toľko uhne nápoveda
    const open = (on) => { pn.hidden = !on; bt.hidden = on; if (!on) den(); bt.setAttribute('aria-expanded', on ? 'true' : 'false'); dayUi.classList.toggle('on', on); dayUi.sync(); if (on) { rg.value = near(dayLast); apply(); rg.focus({ preventScroll: true }); } else { dayH = null; PH.setDay(null); if (phOn()) photoLight(); bt.focus({ preventScroll: true }); } };
    bt.addEventListener('click', () => open(true)); pn.querySelector('.c3-day-x').addEventListener('click', () => open(false)); rg.addEventListener('input', apply);
    dayUi.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !pn.hidden) { e.stopPropagation(); e.preventDefault(); pn.querySelector('.c3-day-x').click(); } });   // Esc = krížik, stránka naň vráti hosťa k detailu
    dayUi.sync = () => {                   // každú snímku: správne miesto v stránke a text podľa miesta
      if (!PH) { dayUi.hidden = true; return; }   // zábery sa nedajú použiť: nemá čo osvetľovať
      const par = mode === 'room' ? host.querySelector('.c3r') : !pn.hidden && (SIMPLE || covered()) ? host : $('.c3-ctl'); if (dayUi.parentNode !== par) par.appendChild(dayUi);
      // izba bez miesta na záber (Recepcia na telefóne: rám 332 px zaberie list so zostavou): ovládač by ležal cez záložky, tak sa skryje
      const cp = mode === 'room' && par.querySelector('.c3r-panel'), a = cp && dayUi.getBoundingClientRect(), b = cp && cp.getBoundingClientRect();
      dayUi.classList.toggle('cram', !!cp && a.height > 0 && b.height > 0 && a.bottom > b.top + 1 && a.top < b.bottom - 1 && a.right > b.left + 1 && a.left < b.right - 1);
      const sig = +phOn() + mode + dayFor(); if (sig === daySig) return; daySig = sig; dayUi.hidden = !phOn() || mode === 'walk'; den(); if (!pn.hidden) { text(); if (phOn()) photoLight(); }
    };
    dayUi.set = (h) => { if (h == null) open(false); else { if (pn.hidden) open(true); rg.value = near(h); apply(); } };
  }
  $('.c3-book').addEventListener('click', () => { if (cardId) api.book(cardId); });
  $('.c3-fit').addEventListener('click', () => { if (cardId) enterRoom(cardId); });
  pick.addEventListener('change', () => { if (pick.value) { const id = pick.value; choose(id, !CATS); if (CATS && tallStage() && byId[id]) panTo(byId[id]); pick.value = ''; } });

  /* ---------------- slučka */
  let last = 0, raf = 0;
  function size() { const w = stage.clientWidth, h = stage.clientHeight; if (!w || !h) return; drawT = 0; renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); room.layout(); }
  const ro = new ResizeObserver(size); ro.observe(stage);
  const basePR = fullPR;
  /* Zábery sa pri pohybe kreslia v rozlíšení, ktoré zariadenie stíha, v pokoji vždy v plnom (mapa po priblížení a návrate ostávala rozmazaná).
     V pokoji sa kreslí len občas: čo sa zmenilo bez ohlásenia (stiahnutý záber, model), sa ukáže do štvrť sekundy. */
  let rest = false, wakeT = 0, drawT = 0, cost = 16, govPR = 1;
  const wake = (ms) => { wakeT = Math.max(wakeT, performance.now() + (ms || 400)); };
  const setPR = () => { const r = rest ? basePR : Math.max(0.6, basePR * govPR); if (Math.abs(renderer.getPixelRatio() - r) > 0.001) { renderer.setPixelRatio(r); size(); } };
  const gov = makeGovernor(touch ? 1 : 0, (q) => { govPR = q.pr; setPR(); grassQ = q.grass; if (grass) grass.quality(grassQ); });
  ['pointerdown', 'pointermove', 'pointerup', 'wheel', 'click', 'keydown'].forEach((n) => host.addEventListener(n, (e) => { if (n !== 'pointermove' || e.buttons) wake(); }, { capture: true, passive: true }));
  function tryMove(nx, nz) { if (!blocked(nx, nz)) { walk.x = nx; walk.z = nz; return true; } if (!blocked(nx, walk.z)) { walk.x = nx; return true; } if (!blocked(walk.x, nz)) { walk.z = nz; return true; } return false; }
  /* krytie farebných plôch parciel: v prehľade sú parcely malé a plocha musí byť výrazná, v zábere jedného miesta (parcela cez pol obrazu)
     by plná farba zakryla trávu aj kríky a pôsobila ako plastová doska; tam má plocha polovičné krytie a tvar drží obrys */
  let fillK = 1, fillSel = false; const fillN = new THREE.Vector2(0, 0), fillA = new THREE.Vector3(), fillB = new THREE.Vector3();
  function applyFill() { UNITS.forEach((u) => { if (u.op == null) return; const k = u.sel ? 1 : u.tk ? 1 - (1 - fillK) * 0.45 : fillK; u.fill.material.opacity = u.op * k; }); }   // vybraná parcela vždy plná modrá
  function fillTick(dt) {
    let want = 1;
    if (phOn() && mode === 'map' && !solo && fillSel) {   // len pri vybranej parcele (pri výbere veľkosti ostávajú stavy plné); px na meter v strede plátna: prehľad ~2–5 (parcela 20–40 px), priblížená parcela 15+ (cez pol obrazu)
      const cw = renderer.domElement.clientWidth, ch = renderer.domElement.clientHeight;
      rayc.setFromCamera(fillN, camera);
      if (cw && rayc.ray.intersectPlane(flat0, fillA)) { fillB.copy(fillA); fillB.x += 10; fillA.project(camera); fillB.project(camera); const ppm = Math.hypot((fillB.x - fillA.x) * cw, (fillB.y - fillA.y) * ch) / 20; want = 1 - 0.45 * clamp((ppm - 6) / 8, 0, 1); }
    }
    if (Math.abs(fillK - want) < 0.005) { if (fillK !== want) { fillK = want; applyFill(); } return; }
    wake(120); const k = fillK + (want - fillK) * Math.min(1, dt * 6); fillK = Math.abs(k - want) < 0.005 ? want : k; applyFill();
  }
  /* záber sa sťahuje dlhšie než 0,4 s: malý oznam pod kapsulou termínu (otočenie, 2D a prelet k parcele na pomalej sieti vyzerali ako zaseknuté) */
  const busyEl = document.createElement('p'); busyEl.className = 'c3-busy'; busyEl.setAttribute('role', 'status'); busyEl.hidden = true; host.appendChild(busyEl);
  let busyAt = 0;
  function syncBusy(now) {
    if (!PH || !ready || shotOut || !(PH.waiting || phBusy > 0)) { busyAt = 0; if (!busyEl.hidden) busyEl.hidden = true; return; }
    if (!busyAt) busyAt = now; else if (busyEl.hidden && now - busyAt > 400) { busyEl.textContent = L('Načítavam záber…'); busyEl.hidden = false; }
  }
  function frame(now) {
    if (!running) return;
    raf = requestAnimationFrame(frame);
    const dt = Math.min(0.05, (now - last) / 1000 || 0.016), mdt = still ? 0 : dt; if (drawT === last) cost = Math.min(400, now - last);
    { const r = phOn() && ready && !hold && now > wakeT && !PH.busy; if (r !== rest) { rest = r; setPR(); } }
    if (!rest) gov.tick(now - last); last = now; waterTick(mdt); streamTick(mdt);   // mdt: pri obmedzenom pohybe voda, oblaky a tráva stoja
    fillTick(dt);
    if (dayUi) dayUi.sync(); syncTurn(); syncSheet(); syncBusy(now);               // tlačidlá otáčania zo záberov podľa stavu (mení sa aj ťahom a pri prechode do živých režimov), ovládače pod listom stránky skryté
    if (mode === 'walk') {
      if (fly) flyStep(dt);
      const k = walk.keys, fx = Math.sin(walk.yaw), fz = -Math.cos(walk.yaw);
      if (k.tl) walk.yaw += 1.6 * dt; if (k.tr) walk.yaw -= 1.6 * dt;
      let mx = 0, mz = 0;
      if (k.f) { mx += fx; mz += fz; } if (k.b) { mx -= fx; mz -= fz; }
      if (k.l) { mx += fz; mz -= fx; } if (k.r) { mx -= fz; mz += fx; }
      if (walk.go) { const dx = walk.go.x - walk.x, dz = walk.go.z - walk.z, d = Math.hypot(dx, dz); if (d < 0.6) walk.go = null; else { mx = dx / d; mz = dz / d; } }
      const l = Math.hypot(mx, mz);
      if (l > 0.01) { const step = WALK * (walk.go ? 1.5 : 1) * dt; if (!tryMove(walk.x + mx / l * step, walk.z + mz / l * step)) walk.go = null; }
      camera.position.set(walk.x, EYE, walk.z);
      camera.lookAt(walk.x + Math.sin(walk.yaw) * Math.cos(walk.pitch), EYE + Math.sin(walk.pitch), walk.z - Math.cos(walk.yaw) * Math.cos(walk.pitch));
    } else if (phOn()) {
      anim = null; controls.enabled = false; PH.frame(now);
    } else {
      if (anim) { const t = clamp((now - anim.t0) / anim.dur, 0, 1); anim.step(ease(t)); if (t >= 1) anim = null; }
      controls.update();
    }
    photoWorld();
    sky.tick(mdt, camera);
    { const over = mode === 'map' && !solo;   /* čísla parciel a písmená plôch v prehľade navrchu: koruny stromov ich zhora zakrývali (iPhone 15. 12.); v izbe a pri chôdzi normálne */
      if (over !== labelsOver) { labelsOver = over; labelMats.forEach((m) => { m.depthTest = !over; }); holo.mesh.material.depthTest = !over; UNITS.forEach((u) => { if (u.lodge) { u.fill.material.depthTest = !over; u.ring.material.depthTest = !over; } }); } }   /* chatka a ubytovňa stoja pod lipami: v prehľade ich vyznačenie leží nad korunami */   // tabule miest tiež: pri chôdzi by inak svietili cez budovy
    if (!phOn()) { /* blízka rovina orezania podľa vzdialenosti: z diaľky sa zem, plochy a obrysy parciel (pár cm nad sebou) na telefóne trhali (z-fighting) */
      const nr = mode === 'walk' ? 0.3 : clamp(camera.position.distanceTo(controls.target) / 50, 0.3, 4);
      if (Math.abs(nr - camera.near) > camera.near * 0.15) { camera.near = nr; camera.updateProjectionMatrix(); } }
    holo.tick(dt, mode === 'walk' || camera.position.distanceTo(controls.target) < 75 ? 1 : 0, mode !== 'room' && !solo);
    if (phOn()) holo.mesh.visible = false;
    if (holo.mesh.visible) holo.declutter(camera, renderer.domElement.clientWidth, renderer.domElement.clientHeight, dt);
    if (grass) { const w = mode === 'walk'; if (w) grass.update(walk.x, walk.z, 0, mdt); else grass.update(controls.target.x, controls.target.z, mode === 'room' ? 999 : camera.position.distanceTo(controls.target), mdt);   /* v izbe parcely sa steblá nekreslia, aby neprerastali cez mriežku a položené veci */ }
    if (mode === 'room') room.dims();
    if (PH && (!ready || hold)) return;  // pred prvým záberom niet čo kresliť (preklad shaderov živej scény by štart zdržal)
    if (rest && now - drawT < Math.max(250, cost * 4)) return;
    renderer.render(scene, camera); drawT = now;
  }
  function resume() { if (running) return; running = true; gov.reset(); renderer.shadowMap.needsUpdate = true; applyTheme(); size(); update(); if (solo && ready && mode === 'map') soloCam(true); else if (CATS && ready && mode === 'map') { focusCat(true); if (cardId && tallStage() && byId[cardId]) panTo(byId[cardId]); } last = performance.now(); raf = requestAnimationFrame(frame); }
  /* čo sa kreslí: pri fotkách záber, plochy parciel, čísla a veci hosťa; inak živá scéna */
  const fogKeep = scene.fog;
  function photoWorld() {
    if (!PH) return;
    const on = phOn();
    if (on !== phShown) {
      phShown = on; [world.root, world.nice, world.houses, world.town, world.streams, sky.mesh, gear.group].forEach((g) => { if (g) g.visible = !on; });
      scene.fog = on ? null : fogKeep; PH.show(on);
      if (on) photoLight(); renderer.shadowMap.needsUpdate = true;
    }
    const u = on && PH.place && byId[PH.place];
    catcher.visible = !!u && (mode === 'room' || !!solo); if (u) catcher.position.set(u.c[0], u.top + 0.002, u.c[1]);
  }
  /* fotky (17. 12. 2026: kemp otáčateľný do strán aj nahor a nadol, len zo záberov). Prehľad: ťah posúva, pravé tlačidlo myši otáča (do strán)
     a nakláňa (nahor a nadol), koliesko približuje. Pri mieste otáča a nakláňa každý ťah. Dva prsty ako v touchmap.js pri živom prehľade:
     roztiahnutie približuje, posun posúva, pootočenie (od 7°) otáča a spoločný zvislý ťah oboch prstov nakláňa (nadol = viac zhora). */
  if (PH) {
    const el = renderer.domElement, ptr = new Map(); let one = null, two = null, lastDown = 0;
    const pair = () => { const [a, b] = [...ptr.values()]; return { d: Math.hypot(a[0] - b[0], a[1] - b[1]) || 1, x: (a[0] + b[0]) / 2, y: (a[1] + b[1]) / 2, ang: Math.atan2(b[1] - a[1], b[0] - a[0]), p: [a.slice(), b.slice()] }; };
    const tiltPx = () => Math.max(220, el.clientHeight * 0.45);   // ťah o túto výšku = celý náklon od šikmého pohľadu po pohľad zhora
    const endOne = () => { if (one && one.mode === 'rot') PH.rotEnd(); if (one && one.mode === 'tilt') PH.tiltEnd(); one = null; };
    const endTwo = () => { if (two && two.rot) PH.rotEnd(); if (two && two.kind === 'tilt') PH.tiltEnd(); two = null; };
    const startTwo = () => { endOne(); two = Object.assign(pair(), { kind: null, twist: 0, rot: false }); two.s = two.p; two.y0 = two.y; };
    /* druhý prst gesta smie ležať aj na ovládači (karta veci, lišta, okraj katalógu): záber sa približuje rovnako, ako keby bol na ňom */
    const over = new Map(), join = () => { if (ptr.size !== 1 || !over.size) return; const [id, q] = [...over][0]; over.delete(id); ptr.set(id, q); room.dropGrip(); startTwo(); };
    el.addEventListener('contextmenu', (e) => { if (phOn()) e.preventDefault(); });   // pravé tlačidlo otáča, ponuka prehliadača by ťah prerušila
    el.addEventListener('pointerdown', (e) => {
      if (!phOn() || (e.button !== 0 && e.button !== 2)) return;
      PH.warm(); ptr.set(e.pointerId, [e.clientX, e.clientY]); lastDown = e.timeStamp;
      if (ptr.size === 1) { one = { x: e.clientX, y: e.clientY, lx: e.clientX, ly: e.clientY, moved: false, mode: null, turn: e.button === 2 || PH.kind === 'p' }; join(); }
      else if (ptr.size === 2) startTwo();
    });
    host.addEventListener('pointerdown', (e) => {
      if (!phOn() || e.pointerType !== 'touch' || e.target === el || ptr.has(e.pointerId)) return;
      over.set(e.pointerId, [e.clientX, e.clientY]); lastDown = e.timeStamp; if (mode === 'room') room.letGo(e); join();   // letGo: vec, ktorú práve ťahá prvý prst, sa vráti a prst prejde na záber
    });
    /* dva prsty sa spracujú raz za snímku, keď sa už pohli oba: prehliadač posiela pohyb každého prsta zvlášť a pri rýchlom
       ťahu by sa medzi nimi zdalo, že sa prsty pootočili (spoločný ťah nadol by sa zaradil ako otáčanie namiesto náklonu) */
    let twoRaf = 0;
    const twoFlush = () => { if (twoRaf) { cancelAnimationFrame(twoRaf); twoRaf = 0; twoStep(); } };
    function twoStep() {
      twoRaf = 0; if (!two || ptr.size < 2 || !phOn()) return;
      const r = el.getBoundingClientRect(), q = pair();
      if (!two.kind) {                   // rozhodnutie podľa prvých ~12 px: náklon (oba prsty spolu zvislo) alebo mapa (priblíženie, otočenie, posun)
        const m0 = [q.p[0][0] - two.s[0][0], q.p[0][1] - two.s[0][1]], m1 = [q.p[1][0] - two.s[1][0], q.p[1][1] - two.s[1][1]], go = Math.max(Math.hypot(m0[0], m0[1]), Math.hypot(m1[0], m1[1]));
        if (go > 12) {
          const spread = Math.abs(q.d - Math.hypot(two.s[1][0] - two.s[0][0], two.s[1][1] - two.s[0][1]));
          two.kind = m0[1] * m1[1] > 0 && Math.abs(m0[1]) > 2 * Math.abs(m0[0]) && Math.abs(m1[1]) > 2 * Math.abs(m1[0]) && spread < go * 0.5 && PH.tiltStart() ? 'tilt' : 'map';
        }
      }
      if (two.kind === 'tilt') PH.tiltMove((q.y - two.y0) / tiltPx());
      else if (two.kind === 'map') {
        PH.zoom(q.d / two.d, q.x - r.left, q.y - r.top); PH.pan(q.x - two.x, q.y - two.y);
        let da = q.ang - two.ang; if (da > Math.PI) da -= 2 * Math.PI; if (da < -Math.PI) da += 2 * Math.PI; two.twist += da;
        if (!two.rot && Math.abs(two.twist) > 0.12) two.rot = PH.rotStart();   // od zapnutia otočí aj o pootočenie, ktoré sa nazbieralo pred ním
        if (two.rot) PH.rotMove(-two.twist * 180 / Math.PI);                 // prsty v smere hodín = kemp v smere hodín
      }
      Object.assign(two, { d: q.d, x: q.x, y: q.y, ang: q.ang });
    }
    const move = (e) => {
      if (!phOn() || !ptr.has(e.pointerId)) return; ptr.set(e.pointerId, [e.clientX, e.clientY]);
      if (two && ptr.size >= 2) { if (!twoRaf) twoRaf = requestAnimationFrame(twoStep); return; }
      if (!one) return;
      const dx = e.clientX - one.x, dy = e.clientY - one.y;
      if (!one.moved && Math.hypot(dx, dy) > 6) {
        one.moved = true; try { el.setPointerCapture(e.pointerId); } catch (er) { /* starší prehliadač */ }
        if (one.turn) one.mode = Math.abs(dy) > Math.abs(dx) * 1.2 && PH.tiltStart() ? 'tilt' : PH.rotStart() ? 'rot' : PH.kind === 'o' ? 'pan' : null;   // prevažujúci smer: nahor a nadol nakláňa, do strán otáča
        else one.mode = 'pan';
      }
      if (!one.moved) return;
      if (one.mode === 'rot') PH.rotMove(dx * 150 / Math.max(420, el.clientWidth));
      else if (one.mode === 'tilt') PH.tiltMove(dy / tiltPx());
      else if (one.mode === 'pan') PH.pan(e.clientX - one.lx, e.clientY - one.ly);
      one.lx = e.clientX; one.ly = e.clientY;
    };
    el.addEventListener('pointermove', move); host.addEventListener('pointermove', (e) => { if (e.target === el) return; if (over.has(e.pointerId)) over.set(e.pointerId, [e.clientX, e.clientY]); else move(e); });
    const end = (e) => { if (!ptr.has(e.pointerId)) return; if (two) twoFlush(); ptr.delete(e.pointerId); if (!ptr.size) endOne(); if (ptr.size < 2 && two) { endTwo(); one = null; } };
    ['pointerup', 'pointercancel'].forEach((n) => { el.addEventListener(n, end); host.addEventListener(n, (e) => { if (e.target === el) return; over.delete(e.pointerId); end(e); }); });
    /* prst, ktorého zdvihnutie prehliadač neoznámil (prepnutie aplikácie, systémové gesto): bez neho by obraz ostal držaný medzi zábermi */
    const drop = () => { if (!ptr.size && !one && !two) return; ptr.clear(); if (two) endTwo(); else endOne(); one = null; };
    ['touchend', 'touchcancel'].forEach((n) => host.addEventListener(n, (e) => { if (!e.touches.length) setTimeout(() => { if (e.timeStamp < lastDown) return; over.clear(); if (ptr.size) drop(); }, 0); }));
    el.addEventListener('wheel', (e) => { if (!phOn()) return; e.preventDefault(); const r = el.getBoundingClientRect(); PH.zoom(Math.exp(-e.deltaY * (e.deltaMode ? 0.05 : 0.0016)), e.clientX - r.left, e.clientY - r.top); }, { passive: false });
  }
  /* voľná časť plátna (css px od jeho ľavého horného rohu), kam sa má zmestiť kemp alebo miesto */
  function photoFree() {
    const sr = renderer.domElement.getBoundingClientRect(), w = sr.width, h = sr.height; let x0 = 0, y0 = 0, x1 = w, y1 = h, under = false;
    const rel = (el) => { const r = el.getBoundingClientRect(); return { l: r.left - sr.left, t: r.top - sr.top, r: r.right - sr.left, b: r.bottom - sr.top, w: r.width, h: r.height }; };
    if (mode === 'room') {
      const bar = host.querySelector('.c3r-bar'), pn = host.querySelector('.c3r-panel');
      if (bar && bar.offsetParent) y0 = Math.max(y0, rel(bar).b);
      if (pn && pn.offsetParent) { const q = rel(pn); if (q.h < h * 0.7) y1 = Math.min(y1, q.t); else if (q.l > w * 0.4) x1 = Math.min(x1, q.l); else x0 = Math.max(x0, q.r); if (q.h >= h * 0.7 && h > 420 && !SIMPLE) y1 -= 76; }   // pod parcelou ostane pás pre kartu vybranej veci (room.js: under)
    } else {
      if (!solo) { const top = host.querySelector('.c3-top'); if (top && top.offsetParent) y0 = Math.max(y0, rel(top).b); if (NOCARD) y0 = Math.max(y0, 52); }   // 52 px: pás stránky s termínom a hosťami
      const cov = NOCARD && typeof api.cover === 'function' ? api.cover() : null; if (cov && cov.width > w * 0.6 && cov.top - sr.top < y1) { y1 = cov.top - sr.top; under = true; }
      if (!solo && hint.offsetParent) { const q = rel(hint); if (q.t > (y0 + y1) / 2) y1 = Math.min(y1, q.t); }
    }
    /* api.clearCtl (Recepcia): celý kemp sa zmestí vedľa stĺpca tlačidiel, nie pod neho; pri obrázku miesta sa plocha nemení */
    let clear = null;
    if (api.clearCtl && mode !== 'room') { let l = w; host.querySelectorAll('.c3-ctl .c3-stack').forEach((el) => { if (!el.offsetParent) return; const q = rel(el); if (q.t < h) l = Math.min(l, q.l); });   /* na telefóne sú tlačidlá v pásiku pod plátnom */ if (l < w && l > w * 0.5) clear = { x0, y0, x1: l, y1 }; }
    return { x0: x0 + 8, y0: y0 + 8, x1: Math.max(x0 + 80, x1 - 8), y1: Math.max(y0 + 80, y1 - 8), under, clear };   // under: spodok plátna kryje list stránky
  }
  function pause() { running = false; cancelAnimationFrame(raf); walk.keys = {}; }
  setHint();
  const view = { ok: true, hasShot: (id) => phOn() && PH.has(id), prepare() { if (PH && ready) photoEnv(); }, project(x, y, z) { const v = new THREE.Vector3(x, y, z).project(camera), r = renderer.domElement.getBoundingClientRect(); return [r.left + (v.x + 1) / 2 * r.width, r.top + (1 - v.y) / 2 * r.height]; }, setHour, setDay: (h) => dayUi && dayUi.set(h), startFly, flying: () => !!fly, flyAt(t) { startFly(); if (fly) { fly.t = t; const p = fly.curve.getPointAt(t), a = fly.curve.getPointAt(Math.min(1, t + 6 / fly.len)); walk.yaw = Math.atan2(a.x - p.x, -(a.z - p.z)); } }, sun: () => { const q = sunAt(hour); return { hour, el: +(q.el * 180 / Math.PI).toFixed(1), az: +(q.az * 180 / Math.PI).toFixed(1) }; }, update, pause, resume, setMode, look(x, z, d, az = 0.36, up = 0.5) { setMode('map'); anim = null; controls.target.set(x, 0, z); camera.position.set(x + d * 0.85 * Math.sin(az), d * up, z + d * 0.85 * Math.cos(az)); controls.update(); }, enterRoom, leaveRoom, showUnit, hideUnit, room, fit: (unit, layout, slot) => crowd.fit(unit, layout, slot), nameOf: (id) => crowd.nameOf(id), shade: (id) => (PH && PH.hours.length ? PH.hours.map((h) => [h, PH.shadeOf(id, h)]) : null), crop: () => (PH ? PH.crop() : null), numbers(on) { if (labelsG.visible !== !!on) { labelsG.visible = !!on; wake(); } }, spots(list, out) { const r = renderer.domElement, w = r.clientWidth, h = r.clientHeight, v = new THREE.Vector3(); list.forEach((q, i) => { v.set(q[0], q[1], q[2]).project(camera); out[i * 2] = (v.x + 1) / 2 * w; out[i * 2 + 1] = (1 - v.y) / 2 * h; }); return out; }, quad: (id) => byId[id].pts.map((p) => view.project(p[0], 0, p[1])), clearKit() { room.clear(); room.forget(); }, focusUnit(id) { if (byId[id]) { if (PH && ready) photoEnv(); showCard(id); flyTo(byId[id]); } }, reach, near(x, z) { if (!phOn() || mode !== 'map' || solo) return; PH.frameOverview([[x - 30, z - 22], [x + 30, z - 22], [x + 30, z + 22], [x - 30, z + 22]], { all: bnd, atLeast: true }); }, frame(all) { if (CATS && ready && mode === 'map' && !solo) focusCat(false, !!all); },
    state: () => ({ mode, ready: ready && !hold, solo, room: room.state(), kits: crowd.state(), cam: camera.position.toArray().map((v) => Math.round(v * 10) / 10), tgt: controls.target.toArray().map((v) => Math.round(v * 10) / 10), walk: { x: Math.round(walk.x * 10) / 10, z: Math.round(walk.z * 10) / 10 }, card: cardId, calls: renderer.info.render.calls, tris: renderer.info.render.triangles, holo: holo.count(), lamps: gear.lamps, level: gov.level(), pr: +renderer.getPixelRatio().toFixed(2), grass: grass ? grass.count() : 0, photo: PH ? PH.state() : null, phLive }),
    destroy() { pause(); clearTimeout(envT); guard(host, false); holdPage(false); if (vv) vv.removeEventListener('resize', relax);
      scene.traverse((o) => { if (o.isInstancedMesh) o.dispose();   // polohy a farby inštancií (stromy, stromčeky, kríky, tráva) majú vlastné zásobníky
        if (o.geometry) o.geometry.dispose(); (Array.isArray(o.material) ? o.material : o.material ? [o.material] : []).forEach((m) => { Object.keys(m).forEach((k) => { if (m[k] && m[k].isTexture) m[k].dispose(); }); m.dispose(); }); });
      if (window.Camp3D.view === view) window.Camp3D.view = null; if (scene.environment) { scene.environment.dispose(); scene.environment = null; } if (phEnv) phEnv.dispose(); room.destroy(); crowd.dispose(); if (PH) PH.dispose(); sky.dispose(); holo.dispose(); gear.dispose(); if (town) town.dispose(); if (grass) grass.dispose(); ro.disconnect(); window.removeEventListener('keydown', kd); window.removeEventListener('keyup', ku); window.removeEventListener('blur', kb); renderer.dispose(); host.innerHTML = ''; } };
  return window.Camp3D.view = view;
}
window.Camp3D = { mount, model: registerModel };
