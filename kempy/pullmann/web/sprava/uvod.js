// Úvod správy: hore je vrch webu taký, ako ho vidí hosť, aj s oznamom na svojom mieste. Pod ním to, čo je teraz na webe, a posledné novinky.
import { $, S, R, WEB, h, zn, datum, vloz, src, pocet, kedy, zapis, rozober, obrazovka, odloz, hlas } from './zaklad.js';
import { zoradene, riadokNovinky, moznostiNovinky } from './novinky.js';

/** jedna veta o tom, čo je s víkendmi práve teraz */
export function vikendyTeraz() {
  const P = S.program, d = new Date(), r = d.getFullYear(), k = (d.getMonth() + 1) * 100 + d.getDate(); if (!P.akcie.length) return `Rok ${P.rok} je zatiaľ prázdny`;
  const q = P.rok > r ? P.akcie[0] : P.rok < r ? null : P.akcie.find(([t]) => { const z = rozober(t); return z && z[1][1] * 100 + z[1][0] >= k; });
  return q ? `Najbližšie ${q[0]} ${q[1]}` : `Rok ${P.rok} je za nami, pripravte ďalší`;
}
const riadok = (kam, znak, nazov, teraz, cast) => `<a class="rd" href="#/${kam}"><span class="rd-i">${zn(znak)}</span><span class="rd-t"><b>${nazov}</b><small>${R[cast] ? '<i class="neul">Neuložené zmeny</i>' : h(teraz)}</small></span>${zn('vpravo', 'rd-s')}</a>`;

export function uvod(el) {
  const N = R.novinky.nova, O = S.oznam, G = S.galeria, rec = S.hodiny.find((q) => q.id === 'recepcia') || S.hodiny[0]; el.classList.add('uv');
  vloz(el, `<div class="okno${O.zobrazit ? ' svieti' : ''}">
<div class="okno-f${N ? ' rozp' : ''}"><picture><source media="(max-width: 899px)" type="image/avif" srcset="${WEB}fotky/s/uvod-tel.avif"><source media="(max-width: 899px)" srcset="${WEB}fotky/s/uvod-tel.webp"><source type="image/avif" srcset="${WEB}fotky/s/uvod.avif"><img src="${WEB}fotky/s/uvod.webp" alt="" width="1920" height="1195"></picture>
<div class="okno-h"><img src="${WEB}obr/logo-svetle.webp" alt="Camping Pullmann" width="560" height="254"><a href="${WEB}" target="_blank" rel="noopener">Pozrieť web${zn('web')}</a></div>
<h1 tabindex="-1">Čo je nové v kempe?</h1>
<div class="okno-a"><a class="tl tl-z" href="#/nova">${zn(N ? 'ceruzka' : 'fotak')}${N ? 'Dokončiť rozpísanú novinku' : 'Napísať novinku'}</a>${N ? `<button type="button" class="tl tl-s" data-odznova>Začať novú</button>` : ''}</div>
${N ? `<p class="okno-r">${h(N.nadpis || N.text.split('\n')[0] || pocet(N.fotky.length, 'fotka', 'fotky', 'fotiek'))}<span>rozpísané ${kedy(N.cas)}</span></p>` : ''}</div>
<div class="okno-o"><a href="#/oznam">${zn('slnko')}<span>${h(O.text)}</span></a></div></div>
<section class="oz" aria-labelledby="oz-n"><div><h2 id="oz-n">Oznam navrchu webu</h2><p data-stav></p></div><a class="tl" href="#/oznam">${zn('ceruzka')}Zmeniť text</a><button type="button" class="prep" role="switch" aria-labelledby="oz-n"></button></section>
<div class="uv-2">
<section class="uv-w" aria-labelledby="uw-n"><h2 id="uw-n">Teraz na webe</h2>
<a class="uv-f" href="#/fotky" tabindex="-1" aria-hidden="true">${G.slice(0, 4).map((f) => `<img src="${h(src(f))}" alt="">`).join('')}</a>
${riadok('fotky', 'obrazky', 'Fotky', `${pocet(G.length, 'fotka', 'fotky', 'fotiek')}, prvých desať je na úvode`)}
${riadok('hodiny', 'hodiny', 'Hodiny', rec ? `${rec.n} ${rec.h}` : '', 'hodiny')}
${riadok('cennik', 'cena', 'Cenník', 'Platí od ' + datum(S.cennik.platny), 'cennik')}
${riadok('vikendy', 'kalendar', 'Víkendy s programom', vikendyTeraz())}</section>
<section class="uv-n" aria-labelledby="un-n"><div class="hl"><h2 id="un-n">Posledné novinky</h2><a class="sip" href="#/novinky">Všetky${zn('sipka')}</a></div><ul class="nr-z">${zoradene().slice(0, 4).map(riadokNovinky).join('')}</ul></section>
</div>
<p class="uv-k"><button type="button" class="tl" data-vrat>${zn('vratit')}Vrátiť ukážku na začiatok</button></p>`);
  const prep = $('.prep', el), stav = () => { const o = S.oznam; prep.setAttribute('aria-checked', String(o.zobrazit)); $('.okno', el).classList.toggle('svieti', o.zobrazit); $('.okno-o a', el).tabIndex = o.zobrazit ? 0 : -1; $('[data-stav]', el).textContent = o.zobrazit ? 'Práve svieti na webe' : 'Na webe teraz nie je'; }; stav();
  prep.addEventListener('click', async (e) => { if (e.detail > 1) return; const o = !S.oznam.zobrazit; if (o && !S.oznam.text.trim()) { obrazovka.chod('#/oznam'); hlas('Oznam je prázdny, najprv napíšte vetu.', { lenTu: false }); return; } if (await zapis('oznam', { ...S.oznam, zobrazit: o }, o ? 'Oznam svieti na webe.' : 'Oznam je skrytý.', { spat: false })) stav(); });
  el.addEventListener('click', (e) => { const v = e.target.closest('[data-viac]'); if (v) moznostiNovinky(v); if (e.target.closest('[data-odznova]')) { const zal = R.novinky.nova; delete R.novinky.nova; odloz(true); obrazovka.chod('#/nova'); hlas('Predošlá rozpísaná novinka je zahodená.', { spat: () => { R.novinky.nova = zal; odloz(true); obrazovka.chod('#/nova'); obrazovka.prekresli(); } }); } });
}
