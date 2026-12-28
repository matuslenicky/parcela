// Správa webu kempu: prechádzanie medzi obrazovkami. Každá obrazovka je funkcia (miesto, časti adresy za názvom) a kreslí sa do <main>.
import { KLUC } from '../obsah.js';
import { $, $$, R, nacitajObsah, obrazovka, vloz, vratUkazku, zavriTu } from './zaklad.js';
import { uvod } from './uvod.js';
import { zoznam, novaNovinka, upravNovinku, hotovo } from './novinky.js';
import { oznam, fotky, hodiny, cennik, vikendy } from './casti.js';

/* názov v adrese: [obrazovka, ktorá položka menu svieti] */
const OBRAZOVKY = { '': [uvod, ''], novinky: [zoznam, 'novinky'], nova: [novaNovinka, 'novinky'], novinka: [upravNovinku, 'novinky'], hotovo: [hotovo, 'novinky'], oznam: [oznam, 'oznam'], fotky: [fotky, 'fotky'], hodiny: [hodiny, 'hodiny'], cennik: [cennik, 'cennik'], vikendy: [vikendy, 'vikendy'] };
const main = $('#obsah'), miesta = new Map(); let teraz = null, cislo = 0, prve = true;
const adresa = () => { let z = []; try { z = location.hash.replace(/^#\/?/, '').split('/').map(decodeURIComponent); } catch { /* pokazená adresa vedie na úvod */ } const [k = '', ...zv] = z; return [OBRAZOVKY[k] ? k : '', zv]; };

function nakresli(znova) {
  const [kam, casti] = adresa(); if (!znova && teraz?.kam === kam && teraz.zmen?.(casti)) return false;
  teraz?.koniec?.(); zavriTu(); const el = document.createElement('div'); el.className = 'vw' + (znova || prve ? '' : ' vstup'); main.replaceChildren(el); teraz = { kam }; const v = OBRAZOVKY[kam][0](el, casti); if (v === false) return false; Object.assign(teraz, v || {});
  $$('.bok nav a').forEach((a) => { if (a.dataset.cast === OBRAZOVKY[kam][1]) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
  document.title = ($('h1', el)?.textContent || 'Úvod') + ', Správa webu Pullmann'; return true;
}
function chod() {
  const s = history.state, spat = s?.i !== undefined && s.i !== cislo; if (!spat) history.replaceState({ i: cislo = Date.now() }, ''); else cislo = s.i;
  $$('dialog[open]').forEach((d) => { d.close(); d.remove(); }); if (!nakresli()) return; scrollTo(0, spat ? miesta.get(cislo) || 0 : 0); if (!prve) $('h1', main)?.focus({ preventScroll: true }); prve = false;
}
obrazovka.prekresli = (fokus) => { const y = scrollY; nakresli(true); scrollTo(0, y); if (fokus) $(fokus, main)?.focus({ preventScroll: true }); };
obrazovka.chod = (kam, nahrad) => { if (location.hash === kam || (kam === '#/' && !location.hash)) obrazovka.prekresli(); else if (nahrad) location.replace(kam); else location.hash = kam; };

history.scrollRestoration = 'manual'; addEventListener('scroll', () => miesta.set(cislo, scrollY), { passive: true }); addEventListener('hashchange', chod);
document.addEventListener('click', (e) => { if (e.target.closest('[data-vrat]')) vratUkazku(); else if (e.target.closest('[data-skok]')) main.focus(); });
/* klávesnica na iPhone zakryje spodok stránky, tlačidlá dole sa posunú nad ňu */
const vv = window.visualViewport, klav = () => { const k = innerHeight - vv.height - vv.offsetTop; document.documentElement.style.setProperty('--kb', (vv.scale < 1.02 && k > 120 ? Math.round(k) : 0) + 'px'); }; vv?.addEventListener('resize', klav); vv?.addEventListener('scroll', klav);
/* to isté otvorené v druhom okne: úvod a zoznam sa obnovia samy */
addEventListener('storage', async (e) => { if (e.key !== KLUC && e.key !== null) return; await nacitajObsah(); if (['', 'novinky'].includes(teraz?.kam) || (['oznam', 'hodiny', 'cennik'].includes(teraz?.kam) && !R[teraz.kam] && !document.querySelector('dialog[open]'))) obrazovka.prekresli(); });

async function start() {
  try { await nacitajObsah(); } catch { vloz(main, '<div class="vw"><p class="cakam">Obsah webu sa nepodarilo načítať. Skontrolujte internet a skúste to znova.</p><p class="cakam"><button type="button" class="tl tl-p" onclick="location.reload()">Skúsiť znova</button></p></div>'); return; }
  try { sessionStorage.removeItem('sprava-pokus'); } catch { /* bez úložiska */ } chod();
}
start();
