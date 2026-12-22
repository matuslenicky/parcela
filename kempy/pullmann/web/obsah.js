// Obsah, ktorý mení správa webu: oznam, novinky, hodiny, cenník, galéria a program. V ukážke nie je server, zmeny ostávajú len v tomto prehliadači
// (texty v localStorage, fotky v IndexedDB). Na ostro stačí vymeniť funkcie nacitaj, uloz a pridajFotku za volania servera.
export const KLUC = 'pullmann-web-obsah', CASTI = ['oznam', 'novinky', 'hodiny', 'cennik', 'galeria', 'program'];
const vlastne = () => { try { return JSON.parse(localStorage.getItem(KLUC)) || {}; } catch { return {}; } };
const db = () => new Promise((ok, zle) => { const r = indexedDB.open('pullmann-web', 1); r.onupgradeneeded = () => r.result.createObjectStore('fotky'); r.onsuccess = () => ok(r.result); r.onerror = () => zle(r.error); });
const sklad = async (rezim, f) => { const d = await db(); return new Promise((ok, zle) => { const t = d.transaction('fotky', rezim), q = f(t.objectStore('fotky')); t.oncomplete = () => ok(q?.result); t.onerror = () => zle(t.error); }); };
export const zmenene = () => Object.keys(vlastne()).length > 0;
const adresy = new Map();
/** 'idb:abc' → adresa, ktorú vie ukázať <img>; ostatné názvy vráti bez zmeny */
export async function adresaFotky(f) { if (!/^idb:/.test(f)) return f; if (!adresy.has(f)) { const b = await sklad('readonly', (s) => s.get(f)).catch(() => null); adresy.set(f, b ? URL.createObjectURL(b) : ''); } return adresy.get(f); }
/** zmenší fotku na najviac 1600 bodov a uloží ju; vráti jej kľúč 'idb:…' */
export async function pridajFotku(subor) {
  const im = await createImageBitmap(subor, { imageOrientation: 'from-image' }), k = Math.min(1, 1600 / Math.max(im.width, im.height)), p = document.createElement('canvas'); p.width = Math.round(im.width * k); p.height = Math.round(im.height * k); p.getContext('2d').drawImage(im, 0, 0, p.width, p.height);
  const b = await new Promise((ok) => p.toBlob(ok, 'image/jpeg', .84)), id = 'idb:' + Date.now().toString(36) + Math.random().toString(36).slice(2, 7); await sklad('readwrite', (s) => s.put(b, id)); return id;
}
/** celý obsah: základ zo súboru, cezeň zmeny zo správy; surovy = názvy fotiek nechať tak, ako sú uložené (pre správu) */
export async function nacitaj(c, { surovy } = {}) {
  const z = await (await fetch(c + 'data/obsah.json')).json(), o = { ...z, ...vlastne() }; if (surovy) return o;
  o.novinky = (await Promise.all(o.novinky.filter((n) => !n.skryta).map(async (n) => ({ ...n, fotky: (await Promise.all((n.fotky || []).map(adresaFotky))).filter(Boolean) })))).sort((a, b) => b.datum.localeCompare(a.datum)); o.galeria = (await Promise.all(o.galeria.map(adresaFotky))).filter(Boolean); return o;
}
export function uloz(cast, hodnota) { const v = vlastne(); v[cast] = hodnota; localStorage.setItem(KLUC, JSON.stringify(v)); }
/** vráti pôvodný obsah; bez názvu časti celý */
export async function obnov(cast) { const v = vlastne(); if (cast) delete v[cast]; if (!cast || !Object.keys(v).length) { localStorage.removeItem(KLUC); if (!cast) await sklad('readwrite', (s) => s.clear()).catch(() => {}); } else localStorage.setItem(KLUC, JSON.stringify(v)); }
