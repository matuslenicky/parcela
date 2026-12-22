// Kúsky stránky, ktoré kreslí generátor (_dielna/postav.mjs) aj prehliadač: novinky, výlety, riadky obchodov. Bez závislostí, vracajú text HTML.
export const h = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
export const zn = (k, t = '') => `<svg${t && ' class="' + t + '"'} viewBox="0 0 256 256" fill="currentColor" aria-hidden="true"><use href="#z-${k}"/></svg>`;
const NB = '\xa0', cislo = (v, d = 1) => String(Math.round(v * 10 ** d) / 10 ** d).replace('.', ',');
export const datum = (d, jazyk) => new Date(d + 'T12:00:00').toLocaleDateString({ sk: 'sk-SK', cs: 'cs-CZ', en: 'en-GB', de: 'de-DE', pl: 'pl-PL' }[jazyk] || 'sk-SK', { day: 'numeric', month: 'long', year: 'numeric' });
/** adresa fotky: meno z priečinka fotky, alebo vlastná fotka zo správy (data:, blob:) */
export const foto = (f, c, maly) => /^(data|blob|https?):/.test(f) ? f : `${c}fotky/${f}${maly ? '-m' : ''}.webp`;
export const cas = (m, t) => m < 60 ? m + NB + t.min : Math.floor(m / 60) + NB + t.h + (m % 60 ? ' ' + (m % 60) + NB + t.min : '');
export const km = (v, t) => { const s = cislo(v, v < 10 ? 1 : 0); return (t?.bodka ? s.replace(',', '.') : s) + NB + 'km'; };
/** ceny v anglickom zápise: 13,50 € → €13.50 */
export const cenaJ = (s, j) => j === 'en' ? String(s).replace(/(\d+),(\d\d)\s*–\s*(\d+),(\d\d)\s*€/g, '€$1.$2–$3.$4').replace(/(\d+),(\d\d)\s*€/g, '€$1.$2') : s;

/** karta novinky; prvá je veľká */
export function novinka(n, { c, l, jazyk, prva }) {
  const u = `${l}novinky/#${encodeURIComponent(n.id)}`, f = n.fotky?.[0];
  return `<article class="nk">${f ? `<span class="nk-f"><img src="${h(foto(f, c, !prva))}" alt="" loading="lazy" decoding="async"></span>` : '<span class="nk-f"></span>'}<time datetime="${h(n.datum)}">${h(datum(n.datum, jazyk))}</time><h3><a href="${h(u)}">${h(n.nadpis)}</a></h3><p>${h(n.text.split('\n')[0])}</p></article>`;
}
/** tlačidlá Autom, Na bicykli, Pešo; bicykel a túry otvára Mapy.com, ostatné Google Mapy */
export const navig = (q, t) => `<div class="nv">${[['auto', 'auto', t.autom], ['bicykel', 'bicykel', q.typ === 'bicykel' ? t.trasa : t.bicyklom], ['peso', q.typ === 'pesi' ? 'pesi' : 'chodec', q.typ === 'pesi' ? t.trasa : t.peso]].filter(([k]) => q.nav?.[k]).map(([k, z, n]) => `<a href="${h(q.nav[k])}" target="_blank" rel="noopener">${zn(z)}${h(n)}<span class="sr">: ${h(q.n)}</span></a>`).join('')}</div>`;
/** krátky údaj pod názvom: ako ďaleko a ako dlho */
export function udaj(q, t) {
  if (q.typ !== 'miesto') return [km(q.km, t), cas(q.min, t), q.tvar === 'tam' ? t.tamspat : q.tvar === 'okruh' ? t.okruh : ''].filter(Boolean).join(' · ');
  if (q.auto && q.auto[0] < .5) return t.prikempe; return q.auto ? `${km(q.auto[0], t)} · ${cas(q.auto[1], t)} ${t.autom_v}` : '';
}
export function vylet(q, t, c) {
  return `<article class="vk" data-id="${h(q.id)}"><button type="button" class="vk-f" data-viac="${h(q.id)}" tabindex="-1" aria-hidden="true">${q.foto ? `<img src="${c}obr/tip/${h(q.foto)}.webp" alt="" loading="lazy" decoding="async" width="900" height="600">` : zn(ZN_DRUH[q.druh] || 'hory')}</button><h3><button type="button" data-viac="${h(q.id)}">${h(q.n)}</button></h3><p class="vk-m">${h(udaj(q, t))}</p><p class="vk-p">${h(q.p)}</p>${navig(q, t)}</article>`;
}
export const ZN_DRUH = { bicykel: 'bicykel', pesi: 'pesi', hrad: 'hrad', zamok: 'hrad', kupele: 'plavec', voda: 'vlny', muzeum: 'muzeum', jaskyna: 'jaskyna', priroda: 'strom', park: 'balon', mesto: 'mesto', kostol: 'kostol', pamiatka: 'pamiatka', lod: 'lod', jedlo: 'jedlo', vyhlad: 'vyhlad',
  potraviny: 'kosik', obchod: 'kosik', supermarket: 'kosik', pekaren: 'chlieb', trhovisko: 'stanok', drogeria: 'stanok', restauracia: 'jedlo', pizzeria: 'pizza', nemocnica: 'lekar', poliklinika: 'lekar', sauna: 'kupele', wellness: 'kupele', bazen: 'bazen', kupalisko: 'plavec', 'pozicovna-bicyklov': 'bicykel', cykloservis: 'kluc', zastavka: 'autobus', vlak: 'vlak', informacie: 'info', kaviaren: 'kava', cukraren: 'zmrzlina', zmrzlina: 'zmrzlina', pivovar: 'pivo', autobus: 'autobus', posta: 'posta', veterinar: 'labka', cistiaren: 'prat', ihrisko: 'balon', infocentrum: 'info', plaz: 'vlny', lekaren: 'lekaren', bankomat: 'karta', pumpa: 'pumpa', lekar: 'lekar', kupanie: 'plavec', pozicovna: 'bicykel', doprava: 'vlak', ine: 'bod' };
/** riadok obchodu alebo služby */
export function miesto(q, t) {
  const u = [q.ulica, q.pesokm ? `${km(q.pesokm, t)}, ${cas(q.pesomin, t)} ${t.peso_v}` : '', q.sezona ? t.vlete : ''].filter(Boolean).join(' · ');
  return `<div class="mr" data-id="${h(q.id)}"><span class="mr-i">${zn(ZN_DRUH[q.druh] || ZN_DRUH[q.skupina] || 'bod')}</span><div><h3><button type="button" data-bod="${h(q.id)}">${h(q.n)}</button></h3><p>${h(u)}</p></div>${navig(q, t)}</div>`;
}

/** čas novinky v zozname všetkých noviniek */
export function novinkaCela(n, { c, jazyk, t }) {
  const f = n.fotky || []; return `<article class="nc" id="${h(n.id)}"><div class="nc-t"><time datetime="${h(n.datum)}">${h(datum(n.datum, jazyk))}</time><h2>${h(n.nadpis)}</h2>${n.text.split(/\n\s*\n/).map((p) => `<p>${h(p)}</p>`).join('')}${n.odkaz ? `<a class="sip" href="${h(n.odkaz)}" target="_blank" rel="noopener">${h(t.instagram)}${zn('web')}</a>` : ''}</div>${f.length ? `<div class="nc-f n${Math.min(3, f.length)}" data-vsetky="${h(JSON.stringify(f))}">${f.slice(0, 3).map((q, i) => `<button type="button" data-fotky="${i}" aria-label="${h(t.zvacsit || '')} ${i + 1}"><img src="${h(foto(q, c, i))}" alt="" loading="lazy" decoding="async">${i === 2 && f.length > 3 ? `<b>+${f.length - 3}</b>` : ''}</button>`).join('')}</div>` : ''}</article>`;
}
/** cenník ako tabuľky; položka bez letnej ceny má jednu cenu na celý rok */
export function cennik(C, t, j) {
  return C.skupiny.map((s) => { const leto = s.polozky.some((p) => p.l); return `<table class="cen"><caption>${h(s.nazov)}</caption><thead><tr><th scope="col"><span class="sr">${h(t.polozka)}</span></th><th scope="col">${leto ? h(t.mimo) : `<span class="sr">${h(t.cena)}</span>`}</th>${leto ? `<th scope="col">${h(C.leto)}</th>` : ''}</tr></thead><tbody>${s.polozky.map((p) => `<tr><th scope="row">${h(p.n)}</th><td>${h(cenaJ(p.c, j))}</td>${leto ? `<td>${h(cenaJ(p.l || p.c, j))}</td>` : ''}</tr>`).join('')}</tbody></table>${(s.pozn || []).map((p) => `<p class="cen-p">${h(p)}</p>`).join('')}`; }).join('');
}
export const hodiny = (H) => `<dl class="hod">${H.map((q) => `<div><dt>${h(q.n)}</dt><dd>${h(q.h)}</dd></div>`).join('')}</dl>`;
export const program = (P) => `<ul class="prog">${P.akcie.map(([d, n]) => `<li><b>${h(d)}</b><span>${h(n)}</span></li>`).join('')}</ul>`;
/** cena na karte ubytovania: prvá suma z položky cenníka */
export const cenaZ = (C, id, j) => { for (const s of C.skupiny) for (const p of s.polozky) if (p.id === id) return (p.c.match(/[\d,.]+\s*€/) || [p.c]).map((s) => cenaJ(s, j).replace(/[,.]00/, ''))[0]; return ''; };
