/* Fotografické textúry povrchov (CC0, Poly Haven a ambientCG, zdroje v kempy/textury-zdroj/ZDROJE.md).
   Kreslené textúry ostávajú ako prvé zobrazenie; po načítaní ich nahradí fotografická kresba a normálová mapa.
   Kresba je sivá okolo hodnoty 216 (kempy/build-textures.py): farbu dáva naďalej model, mení sa len detail. */
import * as THREE from 'three';

const SCRIPT = typeof document !== 'undefined' && document.currentScript && document.currentScript.src;
const COARSE = typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches;
const BASE = SCRIPT && !(typeof window !== 'undefined' && window.CAMP3D_PHOTO === false) ? new URL('../textury/' + (COARSE ? 512 : 1024) + '/', SCRIPT).href : null;
/* skutočná veľkosť jednej dlaždice fotky v metroch */
export const REAL = { trava: 2.5, strk: 1.5, asfalt: 3, omietka: 2, drevo: 1.8, kora: 1, beton: 2, plech: 2 };
/* kreslené textúry mali základ okolo 0,85; kde farbu niesla kreslená textúra, farba materiálu sa zosvetlí o rovnaký pomer */
export const LIFT = 255 / 216;

const cache = {}, loader = new THREE.TextureLoader();
let aniso = 8, onChange = () => {}, off = false;
/* kemp zo záberov (fotky): zem, domy ani stromy sa v 3D nekreslia, 5 MB textúr (telefón 1,1 MB) by sa sťahovalo zbytočne */
export function photoOff() { off = true; }
export function photoSetup(renderer, changed) { aniso = Math.min(8, renderer.capabilities.getMaxAnisotropy()); if (changed) onChange = changed; }

function one(url, srgb) {
  return new Promise((ok, bad) => loader.load(url, (t) => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso; if (srgb) t.colorSpace = THREE.SRGBColorSpace; ok(t); }, undefined, bad));
}
/* jeden súbor povrchu (farba = sivá kresba, normala = reliéf) -> Promise<Texture>; každý sa sťahuje raz, kópie zdieľajú jeden obrázok v grafickej karte */
export function photo(name, part) {
  if (!BASE || off) return Promise.reject(new Error('bez fotografických textúr'));
  const k = name + '-' + part; return cache[k] || (cache[k] = one(BASE + k + '.webp', part === 'farba'));
}
export function variant(t, rx, ry, rot) { const c = t.clone(); c.repeat.set(rx, ry); if (rot) { c.center.set(0.5, 0.5); c.rotation = rot; } c.needsUpdate = true; return c; }
/* nasadí fotku na materiál: rx, ry = opakovanie na jednotku súradníc textúry; withMap = false necháva pôvodnú kresbu (fasáda s oknami) */
export function apply(mat, name, rx, ry, { rot = 0, withMap = true, normal = 1, color = null } = {}) {
  Promise.all([withMap ? photo(name, 'farba') : null, photo(name, 'normala')]).then(([map, nm]) => {
    if (withMap) mat.map = variant(map, rx, ry, rot);
    mat.normalMap = variant(nm, rx, ry, rot); mat.normalScale = new THREE.Vector2(normal, normal);
    if (mat.bumpMap) { mat.bumpMap.dispose(); mat.bumpMap = null; }   // kreslený reliéf fasády je vlastná kópia steny (plasterBump), nikto iný ho nepoužíva
    if (color) mat.color.set(color).multiplyScalar(LIFT);
    mat.needsUpdate = true; onChange();
  }).catch(() => {});
}
