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
  return `<article class="nk"${n.cudzi ? ' lang="sk"' : ''}>${f ? `<span class="nk-f"><img src="${h(foto(f, c, !prva))}" alt="" loading="lazy" decoding="async"></span>` : '<span class="nk-f"></span>'}<time datetime="${h(n.datum)}">${h(datum(n.datum, jazyk))}</time><h3><a href="${h(u)}">${h(n.nadpis)}</a></h3><p>${h(n.text.split('\n')[0])}</p></article>`;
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
  const f = n.fotky || []; return `<article class="nc" id="${h(n.id)}"${n.cudzi ? ' lang="sk"' : ''}><div class="nc-t"><time datetime="${h(n.datum)}">${h(datum(n.datum, jazyk))}</time><h2>${h(n.nadpis)}</h2>${n.text.split(/\n\s*\n/).map((p) => `<p>${h(p)}</p>`).join('')}${n.odkaz ? `<a class="sip" href="${h(n.odkaz)}" target="_blank" rel="noopener">${h(t.instagram)}${zn('web')}</a>` : ''}</div>${f.length ? `<div class="nc-f n${Math.min(3, f.length)}" data-vsetky="${h(JSON.stringify(f))}">${f.slice(0, 3).map((q, i) => `<button type="button" data-fotky="${i}" aria-label="${h(t.zvacsit || '')} ${i + 1}"><img src="${h(foto(q, c, i))}" alt="" loading="lazy" decoding="async">${i === 2 && f.length > 3 ? `<b>+${f.length - 3}</b>` : ''}</button>`).join('')}</div>` : ''}</article>`;
}
/** cenník ako tabuľky; položka bez letnej ceny má jednu cenu na celý rok */
export function cennik(C, t, j) {
  const suma = (s) => h(cenaJ(s, j)).replace(/ €/g, '\u{a0}€');      // € sa nesmie odtrhnúť od čísla na ďalší riadok
  return C.skupiny.map((s) => { const leto = s.polozky.some((p) => p.l); return `<table class="cen"><caption>${h(s.nazov)}</caption><thead><tr><th scope="col"><span class="sr">${h(t.polozka)}</span></th><th scope="col">${leto ? h(t.mimo) : `<span class="sr">${h(t.cena)}</span>`}</th>${leto ? `<th scope="col">${h(C.leto)}</th>` : ''}</tr></thead><tbody>${s.polozky.map((p) => `<tr><th scope="row">${h(p.n)}</th><td>${suma(p.c)}</td>${leto ? `<td>${suma(p.l || p.c)}</td>` : ''}</tr>`).join('')}</tbody></table>${(s.pozn || []).map((p) => `<p class="cen-p">${h(p)}</p>`).join('')}`; }).join('');
}
/* ---- obsah v jazyku stránky ---- */
const CISLO = /\d+(?:[.,:]\d+)*/g, ENM = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], rovno = (a, b) => JSON.stringify(a) === JSON.stringify(b);
/** Text, v ktorom správa zmenila len čísla (hodinu, sumu, rok), dostane pôvodný preklad s novými číslami. Inak zmenený text ostane tak, ako ho kemp napísal. */
export function textV(novy, povodny, preklad) {
  if (preklad === undefined || povodny === undefined) return novy; if (novy === povodny) return preklad;
  const a = String(povodny).match(CISLO) || [], b = String(novy).match(CISLO) || []; if (!a.length || a.length !== b.length || !rovno(a, String(preklad).match(CISLO) || []) || String(povodny).replace(CISLO, '#') !== String(novy).replace(CISLO, '#')) return novy;
  let i = 0; return String(preklad).replace(CISLO, () => b[i++]);
}
/** '22. – 24. 5.' → 22–24 May, 22–24.05, 22.–24. 5.; iný zápis vráti bez zmeny */
export function denV(s, j) {
  const m = String(s).replace(/\s/g, '').match(/^(\d{1,2})\.(?:(\d{1,2})\.)?(?:[–-](\d{1,2})\.(\d{1,2})\.)?$/); if (!m || (!m[2] && !m[4])) return s; const d = m[1], a = +(m[2] || m[4]), e = m[3], b = +(m[4] || a), pm = (x) => String(x).padStart(2, '0');
  if (j === 'en') return !e ? `${d} ${ENM[a - 1]}` : a === b ? `${d}–${e} ${ENM[b - 1]}` : `${d} ${ENM[a - 1]}–${e} ${ENM[b - 1]}`; if (j === 'pl') return !e ? `${d}.${pm(a)}` : a === b ? `${d}–${e}.${pm(b)}` : `${d}.${pm(a)}–${e}.${pm(b)}`;
  return j === 'cs' || j === 'de' ? (!e ? `${d}. ${a}.` : a === b ? `${d}.–${e}. ${b}.` : `${d}. ${a}. – ${e}. ${b}.`) : s;
}
/** Obsah v jazyku stránky. o = obsah aj so zmenami zo správy, z = pôvodný slovenský obsah, P = preklady (data/preklad-<jazyk>.json). Čo správa nezmenila, má preklad. */
export function preloz(o, z, P, j) {
  const najdi = (l, id) => (l || []).find((q) => q.id === id), pole = (q, p, t) => (p && t ? Object.fromEntries(Object.entries(q).map(([k, v]) => [k, textV(v, p[k], t[k])])) : q), c = P.cennik || {}, pZ = z.cennik.skupiny.flatMap((s) => s.polozky), nZ = z.cennik.skupiny.flatMap((s) => s.pozn || []);
  const veta = (s) => { for (const [a, b] of [[z.oznam.text, P.oznam], ...(P.vety || [])]) { const v = textV(s, a, b); if (v !== s) return v; } return s; };
  return { ...o, oznam: { ...o.oznam, text: veta(o.oznam.text) }, novinky: o.novinky.map((n) => { const p = najdi(z.novinky, n.id), t = P.novinky?.[n.id], v = pole(n, p, t); return t && v.text !== n.text ? v : { ...v, cudzi: true }; }), hodiny: o.hodiny.map((q) => pole(q, najdi(z.hodiny, q.id), P.hodiny?.[q.id])), poriadok: rovno(o.poriadok, z.poriadok) && P.poriadok ? P.poriadok : o.poriadok,
    program: { ...o.program, dalej: textV(o.program.dalej, z.program.dalej, P.program_dalej), akcie: o.program.akcie.map(([d, n]) => { const i = z.program.akcie.findIndex((q) => q[1] === n), t = P.program?.[i]; return [t && z.program.akcie[i][0] === d ? t[0] : denV(d, j), t ? t[1] : n]; }) },
    cennik: { ...o.cennik, leto: o.cennik.leto === z.cennik.leto && c.leto ? c.leto : denV(o.cennik.leto, j), skupiny: o.cennik.skupiny.map((s, i) => ({ ...s, nazov: textV(s.nazov, z.cennik.skupiny[i]?.nazov, c.skupiny?.[i]), polozky: s.polozky.map((p) => pole(p, najdi(pZ, p.id), c.polozky?.[p.id])), pozn: (s.pozn || []).map((q) => { for (let k = 0; k < nZ.length; k++) { const v = textV(q, nZ[k], c.pozn?.[k]); if (v !== q) return v; } return q; }) })) },
    popisy: Object.fromEntries(Object.entries(o.popisy || {}).map(([k, v]) => [k, textV(v, z.popisy?.[k], P.popisy?.[k])])) };
}
export const hodiny = (H) => `<dl class="hod">${H.map((q) => `<div><dt>${h(q.n)}</dt><dd>${h(q.h).replace(/(\d) (Uhr|h)(?![a-z])/g, '$1\u{a0}$2')}</dd></div>`).join('')}</dl>`;
export const program = (P) => `<ul class="prog">${P.akcie.map(([d, n]) => `<li><b>${h(d)}</b><span>${h(n)}</span></li>`).join('')}</ul>`;
/** prvá suma v cene, aj keď má € až posledná: „72 / 89 €“ → „72 €“ */
const prvaCena = (c) => { const m = /€/.test(c) && c.match(/\d+(?: \d{3})?(?:[.,]\d+)?(?=\s*(?:€|[/–-]\s*\d))/); return m ? m[0] + ' €' : c; };
/** cena na karte ubytovania: prvá suma z položky cenníka */
export const cenaZ = (C, id, j) => { for (const s of C.skupiny) for (const p of s.polozky) if (p.id === id) return [prvaCena(p.c)].map((s) => cenaJ(s, j).replace(/[,.]00/, ''))[0]; return ''; };
