// Novinky: zoznam, písanie po krokoch (fotky, text, nadpis), živý náhľad a potvrdenie po zverejnení.
import { novinka as karta, novinkaCela } from '../bloky.js';
import { $, $$, S, R, WEB, TEL, DOTYK, h, zn, datum, vloz, src, preWeb, kopia, rovnake, dnes, zapis, odloz, hlas, povedz, ponuka, nahlad, novaFotka, preskup, tahanie, pustanie, obrazovka, pocet } from './zaklad.js';

/** v poradí, v akom sú na webe; pri rovnakom dátume je novšia hore */
export const zoradene = () => S.novinky.slice().sort((a, b) => b.datum.localeCompare(a.datum));
export const prazdna = () => ({ datum: dnes(), nadpis: '', text: '', fotky: [] });
/** každý nový riadok je na webe samostatný odsek, tak ako to človek napísal v telefóne */
const odseky = (t) => t.split(/\n+/).map((r) => r.trim()).filter(Boolean).join('\n\n');
const textPre = (n) => [n.nadpis, n.text].filter(Boolean).join('\n\n');
const odkazNaWeb = (n) => `${WEB}novinky/#${encodeURIComponent(n.id)}`;

/* ---- zoznam ---- */
export function riadokNovinky(n) {
  const a = n.fotky?.length ? src(n.fotky[0]) : '', st = R.novinky[n.id] ? '<i class="neul">Neuložené zmeny</i>' : n.skryta ? '<i>Skrytá</i>' : '';
  return `<li class="nr${n.skryta ? ' skr' : ''}"><a href="#/novinka/${encodeURIComponent(n.id)}"><span class="nr-f">${a ? `<img src="${h(a)}" alt="" loading="lazy" decoding="async">` : zn('noviny')}</span><span class="nr-t"><small>${h(datum(n.datum))}${st}</small><b>${h(n.nadpis)}</b><span class="nr-p">${h(n.text.split('\n')[0])}</span></span></a><button type="button" class="kr" data-viac="${h(n.id)}" aria-label="${h(n.nadpis)}, možnosti">${zn('viac')}</button></li>`;
}
export function moznostiNovinky(b) {
  const n = S.novinky.find((q) => q.id === b.dataset.viac); if (!n) return; const tu = location.hash.startsWith('#/novinka/');
  ponuka(b, n.nadpis, [
    ...(tu ? [] : [{ znak: 'ceruzka', text: 'Upraviť', urob: () => obrazovka.chod('#/novinka/' + encodeURIComponent(n.id)) }]), ...(n.skryta ? [] : [{ znak: 'web', text: 'Pozrieť na webe', kam: odkazNaWeb(n) }]),
    { znak: 'kopiruj', text: 'Skopírovať text', hned: true, urob: () => kopiruj(n) }, { znak: n.skryta ? 'oko' : 'okozavrete', text: n.skryta ? 'Ukázať na webe' : 'Skryť z webu', urob: () => skry(n) }, { znak: 'kos', text: 'Zmazať', zmaz: true, urob: () => zmaz(n) },
  ]);
}
async function skry(n) {
  const { skryta, ...q } = n; if (!skryta) q.skryta = true;
  if (await zapis('novinky', S.novinky.map((o) => (o.id === n.id ? q : o)), skryta ? 'Novinka je znova na webe.' : 'Novinka je skrytá, hostia ju neuvidia.')) { const r = R.novinky[n.id]; if (r) { delete r.skryta; if (q.skryta) r.skryta = true; odloz(true); } obrazovka.prekresli(`[data-viac="${CSS.escape(n.id)}"]`); }
}
async function zmaz(n) {
  if (!await zapis('novinky', S.novinky.filter((o) => o.id !== n.id), 'Novinka je zmazaná.')) return; delete R.novinky[n.id]; odloz(true); if (location.hash.startsWith('#/novinka/')) obrazovka.chod('#/novinky', true); else obrazovka.prekresli('h1');
}
export function zoznam(el) {
  const Z = zoradene(); vloz(el, `<header class="vh"><a class="kr spat" href="#/" aria-label="Späť na úvod">${zn('vlavo')}</a><h1 tabindex="-1">Novinky</h1></header>
<div class="telo">${Z.length ? `<ul class="nr-z nr-v">${Z.map(riadokNovinky).join('')}</ul>` : '<p class="prazdno">Zatiaľ tu nie je žiadna novinka. Napíšte prvú, stačí fotka a pár slov.</p>'}</div>
<div class="akcie"><a class="tl tl-p" href="#/nova">${zn('fotak')}${R.novinky.nova ? 'Dokončiť novinku' : 'Napísať novinku'}</a></div>`);
  el.addEventListener('click', (e) => { const v = e.target.closest('[data-viac]'); if (v) moznostiNovinky(v); });
}

/* ---- písanie ---- */
const KROKY = [['fotky', 'Fotky'], ['text', 'Text'], ['nadpis', 'Nadpis'], ['nahlad', 'Náhľad']], PORADIE = KROKY.map(([k]) => k);
export const novaNovinka = (el, [krok]) => { if (krok && !R.novinky.nova) { obrazovka.chod('#/', true); return false; } return pisanie(el, null, krok); };
export function upravNovinku(el, [id, krok]) { const n = S.novinky.find((q) => q.id === id); if (!n) { obrazovka.chod('#/novinky', true); return false; } return pisanie(el, n, krok); }

const prvaVeta = (t) => { const r = t.trim().split('\n')[0], m = r.match(/^.*?[^\d\s][.!?…]+(?=\s|$)/); return m ? m[0] : r; }, bezBodky = (s) => s.trim().replace(/[.…]+$/, '');
/** nadpis z prvej vety, len keď je dosť krátka */
function navrhNadpisu(t) { const v = bezBodky(prvaVeta(t)); return v.length <= 70 ? v : ''; }
/** text tak, ako pôjde na web: veta, ktorá je už v nadpise, sa pod ním neopakuje */
function textNaWeb(n) { const v = prvaVeta(n.text); return odseky(v && bezBodky(v) === bezBodky(n.nadpis) ? n.text.trim().slice(v.length) : n.text); }
function noveId(nadpis) { let z = nadpis.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 48).replace(/-+$/, ''); if (!/^[a-z]/.test(z)) z = 'novinka' + (z && '-' + z); let id = z, i = 2; while (/^(menu|obsah|t-bloky|z-.*)$/.test(id) || S.novinky.some((n) => n.id === id)) id = z + '-' + i++; return id; }
const UKAZ = { c: new URL(WEB, document.baseURI).href, l: '', jazyk: 'sk' };
const STYL_NAHLADU = '.sp{margin:0 0 18px;padding:10px 16px;background:#f3f6f4;color:#51605a;font:600 15px/1.4 var(--txt)}.ob+.sp{margin-top:34px}#x{padding-bottom:34px}.bn h3 a,.bn h2,.bt p{color:#8d9b95!important}.nc-f button{pointer-events:none}';
/** karta na úvode a celá novinka tak, ako ich kreslí web */
function nahladNovinky(n) {
  const q = { ...n, id: n.id || 'nahlad', nadpis: n.nadpis.trim() || 'Tu bude nadpis', text: textNaWeb(n) || (n.text.trim() ? '' : 'Tu bude text novinky.'), fotky: preWeb(n.fotky) }, tr = (n.nadpis.trim() ? '' : ' bn') + (n.text.trim() ? '' : ' bt');
  return `<p class="sp">Na úvode webu</p><div class="ob${tr}"><div class="nov">${karta(q, { ...UKAZ, prva: true })}</div></div><p class="sp">Keď na ňu hosť ťukne</p><div class="ob${tr}">${novinkaCela(q, { ...UKAZ, t: { instagram: 'Pozrieť na Instagrame', zvacsit: 'Fotka' } })}</div>`;
}

function pisanie(el, povod, krok0) {
  const kl = povod?.id || 'nova', cesta = povod ? '#/novinka/' + encodeURIComponent(povod.id) : '#/nova', N = R.novinky[kl] || (povod ? { ...kopia(povod), fotky: kopia(povod.fotky || []) } : prazdna()); if (!povod && !N.rucne) N.datum = dnes();
  let krok = PORADIE.includes(krok0) ? krok0 : povod ? 'nahlad' : N.krok || 'fotky', caka = 0, zapisujem = false, zverejnene = false, nah = null;
  el.classList.add('ed'); el.classList.toggle('upr', !!povod);
  vloz(el, `<header class="vh"><a class="kr spat" href="${povod ? '#/novinky' : '#/'}" aria-label="Zavrieť, rozpísané ostane uložené">${zn('krizik')}</a><h1 tabindex="-1">${povod ? 'Upraviť novinku' : 'Nová novinka'}</h1><p class="ed-u"></p>${povod ? `<button type="button" class="kr" data-viac="${h(povod.id)}" aria-label="Ďalšie možnosti">${zn('viac')}</button>` : ''}</header>
<nav class="kroky" aria-label="Kroky">${KROKY.map(([k, n]) => `<button type="button" data-kam="${k}">${n}</button>`).join('')}</nav>
<div class="telo ed-2"><div class="ed-f">
<section data-krok="fotky" aria-labelledby="k-f"><h2 id="k-f" tabindex="-1"></h2><p class="chyba" hidden></p><div data-ft></div></section>
<section data-krok="text"><h2><label for="n-text">Napíšte, čo je nové</label></h2><p class="chyba" id="n-text-c" hidden></p><textarea id="n-text" class="rastie" rows="6" aria-describedby="n-text-c n-text-p"></textarea><p class="pom" id="n-text-p">Píšte tak ako na Instagram. Nový riadok bude na webe nový odsek.</p></section>
<section data-krok="nadpis"><h2><label for="n-nadpis">Dajte tomu nadpis</label></h2><p class="chyba" id="n-nadpis-c" hidden></p><textarea id="n-nadpis" class="rastie jeden" rows="1" maxlength="110" aria-describedby="n-nadpis-c n-nadpis-p"></textarea><p class="pom" id="n-nadpis-p"></p>
<div class="dat"><label for="n-datum">Dátum</label><input type="date" id="n-datum" aria-describedby="n-datum-p"><p class="pom" id="n-datum-p"></p></div></section>
</div><section class="ed-n" data-krok="nahlad" aria-labelledby="k-n"><h2 id="k-n" tabindex="-1">Takto to uvidia hostia</h2><iframe class="ram" title="Náhľad novinky na webe"></iframe></section></div>
<div class="akcie"><button type="button" class="tl tl-p" data-dalej>Ďalej</button><button type="button" class="tl tl-p" data-zverejni>${povod ? 'Uložiť zmeny' : 'Zverejniť'}</button></div>
<input type="file" accept="image/*" multiple hidden data-vyber><input type="file" accept="image/*" capture="environment" hidden data-odfot>`);
  const T = $('#n-text', el), A = $('#n-nadpis', el), P = $('#n-datum', el), cisto = (n) => ({ datum: n.datum, nadpis: n.nadpis.trim(), text: odseky(n.text), fotky: n.fotky || [] }), zmenene = () => !povod || !rovnake(cisto(N), cisto(povod));
  T.value = N.text; A.value = N.nadpis; P.value = N.datum; const vyrastu = () => { if (!CSS.supports('field-sizing', 'content')) $$('.rastie', el).forEach((t) => { t.style.height = 'auto'; t.style.height = t.scrollHeight + 4 + 'px'; }); };

  function stav() {
    const zm = zmenene(), nic = !N.text.trim() && !N.fotky.length && !N.nadpis.trim(); $('.ed-u', el).textContent = povod ? (zm ? 'Neuložené zmeny' : '') : nic ? '' : 'Ukladá sa samo'; el.classList.toggle('bez-zmeny', !!povod && !zm); $('[data-zverejni]', el).disabled = !!povod && !zm;
    $('[data-dalej]', el).textContent = krok === 'fotky' && !N.fotky.length && !caka ? 'Pokračovať bez fotky' : 'Ďalej'; vysadzPom();
  }
  function vysadzPom() {
    const auto = !povod && !N.vlastny && N.nadpis; $('#n-nadpis-p', el).textContent = auto ? 'Je to vaša prvá veta, pokojne ju prepíšte.' : 'Stačí pár slov, napríklad Langošový víkend.';
    const d = Math.round((new Date(N.datum + 'T12:00') - new Date(dnes() + 'T12:00')) / 864e5); $('#n-datum-p', el).textContent = d === 0 ? 'Dnes' : d === -1 ? 'Včera' : d > 0 ? 'Tento deň ešte len bude. Novinka sa aj tak ukáže hneď.' : datum(N.datum) + (d < -366 ? ', to je viac ako rok dozadu' : '');
  }
  function zmena() { N.cas = Date.now(); if (povod ? zmenene() : N.text.trim() || N.fotky.length || N.vlastny) R.novinky[kl] = N; else delete R.novinky[kl]; odloz(); stav(); ukazNahlad(); }
  const ukazNahlad = () => { if (TEL.matches && krok !== 'nahlad') return; nah ||= nahlad($('.ram', el), { rast: true, styl: STYL_NAHLADU }); nah.kresli(nahladNovinky(N)); };
  function nastav(k, fokus) {
    krok = k; el.dataset.krok = k; const i = PORADIE.indexOf(k); if (!povod) { N.krok = k; if (R.novinky.nova) odloz(); }
    $$('.kroky button', el).forEach((b, j) => { if (b.dataset.kam === k) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current'); b.classList.toggle('za', !povod && j < i); });
    if (k === 'nadpis' && !povod && !N.vlastny) { N.nadpis = navrhNadpisu(N.text); A.value = N.nadpis; } stav(); vyrastu(); ukazNahlad(); if (!TEL.matches) return; if (fokus) { scrollTo(0, 0); (k === 'text' ? T : k === 'nadpis' && !N.nadpis ? A : $(`section[data-krok="${k}"] h2`, el)).focus({ preventScroll: k !== 'text' }); }
  }
  const chodNa = (k) => { nastav(k, true); if (location.hash !== `${cesta}/${k}`) location.hash = `${cesta}/${k}`; };
  function chyba(k, veta) { const s = $(`section[data-krok="${k}"]`, el), c = $('.chyba', s); chodAk(k); c.textContent = veta; c.hidden = false; const p = $('textarea', s); p?.setAttribute('aria-invalid', 'true'); (p || $('h2', s)).focus(); povedz(veta); if (!TEL.matches) s.scrollIntoView({ block: 'center' }); }
  const chodAk = (k) => { if (TEL.matches && krok !== k) chodNa(k); }, bezChyby = () => $$('.chyba', el).forEach((c) => { c.hidden = true; c.closest('section').querySelector('textarea')?.removeAttribute('aria-invalid'); });

  T.addEventListener('input', () => { N.text = T.value; if (!povod && !N.vlastny) { N.nadpis = navrhNadpisu(N.text); A.value = N.nadpis; } bezChyby(); vyrastu(); zmena(); });
  A.addEventListener('input', () => { if (/\n/.test(A.value)) A.value = A.value.replace(/\s*\n\s*/g, ' '); N.nadpis = A.value; N.vlastny = !!A.value.trim(); bezChyby(); vyrastu(); zmena(); }); A.addEventListener('keydown', (e) => { if (e.key !== 'Enter') return; e.preventDefault(); if (TEL.matches) chodNa('nahlad'); });
  P.addEventListener('change', () => { if (!P.value) P.value = dnes(); N.datum = P.value; N.rucne = P.value !== dnes(); bezChyby(); P.removeAttribute('aria-invalid'); zmena(); });

  /* fotky */
  const box = $('[data-ft]', el), vyber = $('[data-vyber]', el), odfot = $('[data-odfot]', el);
  const tlacidla = (dalsie) => `<button type="button" class="odf" data-odfotit>${zn('fotak')}Odfotiť</button><button type="button" data-vybrat>${zn(dalsie ? 'plus' : 'obrazky')}<span class="len-tel">${dalsie ? 'Pridať ďalšie' : 'Vybrať z telefónu'}</span><span class="len-pc">${dalsie ? 'Pridať ďalšie' : 'Vybrať fotky'}</span></button>`;
  const dlazdica = (f) => `<li class="ft-i" data-f="${h(f)}"><span class="ft-o"><img src="${h(src(f))}" alt="" draggable="false"></span><button type="button" class="ft-x" data-prec data-netahaj>${zn('krizik')}</button><span class="ft-d" data-netahaj><button type="button" class="kr" data-krok="-1">${zn('vlavo')}</button><b></b><button type="button" class="kr" data-krok="1">${zn('vpravo')}</button></span></li>`;
  function popisky() { const Z = $$('.ft-i', box); Z.forEach((q, i) => { $('b', q).textContent = i ? i + 1 + '.' : 'Hlavná'; $('img', q).alt = `Fotka ${i + 1}`; $('[data-prec]', q).setAttribute('aria-label', `Odstrániť fotku ${i + 1}`); for (const [o, t] of [[-1, 'dopredu'], [1, 'dozadu']]) { const b = $(`[data-krok="${o}"]`, q); b.setAttribute('aria-label', `Posunúť fotku ${i + 1} ${t}`); b.setAttribute('aria-disabled', String(!Z[i + o])); } }); box.classList.toggle('jedna', Z.length < 2); }
  function kresliFotky() {
    $('#k-f', el).textContent = N.fotky.length || caka ? 'Vaše fotky' : 'Pridajte fotky';
    if (!N.fotky.length && !caka) { vloz(box, `<div class="ft-0">${tlacidla()}</div><p class="pom len-pc">Alebo ich sem potiahnite z počítača. Prvá bude hlavná.</p><p class="pom len-tel">Môže ich byť aj viac naraz. Prvá bude hlavná.</p>`); return; }
    vloz(box, `<ol class="ft-m">${N.fotky.map(dlazdica).join('')}${'<li class="ft-c"><span class="ft-o"></span></li>'.repeat(caka)}</ol><div class="ft-p">${tlacidla(true)}</div>${N.fotky.length > 1 ? `<p class="pom">${DOTYK.matches ? 'Poradie zmeníte šípkami, alebo fotku podržte a potiahnite.' : 'Poradie zmeníte šípkami alebo ťahaním.'}${N.fotky.length > 3 ? ' Na webe hneď vidno prvé tri, ostatné sa otvoria ťuknutím.' : ''}</p>` : ''}`); popisky();
    tahanie($('.ft-m', box), '.ft-i', { pocas: popisky, koniec: poradie });
  }
  const poradie = () => { N.fotky = $$('.ft-i', box).map((q) => q.dataset.f); popisky(); zmena(); };
  async function pridaj(zoz) {
    const F = [...zoz].filter((s) => /^image\//.test(s.type) || /\.(jpe?g|png|webp|hei[cf]|avif)$/i.test(s.name)), zle = []; if (!F.length) { if (zoz.length) chyba('fotky', 'Toto nie je fotka. Vyberte prosím obrázok.'); return; } bezChyby(); caka += F.length; kresliFotky(); stav();
    for (const s of F) { try { N.fotky.push(await novaFotka(s)); } catch { zle.push(s.name); } caka--; kresliFotky(); zmena(); }
    if (zle.length) chyba('fotky', zle.length === 1 ? `Fotku „${zle[0]}“ sa nepodarilo otvoriť. Skúste vybrať inú.` : `Tieto fotky sa nepodarilo otvoriť: ${zle.join(', ')}. Skúste vybrať iné.`); else povedz(pocet(F.length, 'fotka je pridaná', 'fotky sú pridané', 'fotiek je pridaných'));
  }
  for (const i of [vyber, odfot]) i.addEventListener('change', () => { const f = [...i.files]; i.value = ''; pridaj(f); });
  pustanie(el, pridaj);

  async function zverejni() {
    if (zapisujem || zverejnene) return; if (caka) { chyba('fotky', 'Fotky sa ešte pripravujú, chvíľku počkajte.'); return; } if (!N.text.trim() && !N.fotky.length) { chyba('text', 'Napíšte aspoň jednu vetu alebo pridajte fotku.'); return; } if (!N.nadpis.trim()) { chyba('nadpis', 'Chýba nadpis. Stačí pár slov, napríklad Langošový víkend.'); return; }
    const rk = +N.datum.slice(0, 4); if (rk < 2000 || rk > new Date().getFullYear() + 1) { chyba('nadpis', `Skontrolujte dátum, rok ${rk} vyzerá ako preklep.`); A.removeAttribute('aria-invalid'); P.setAttribute('aria-invalid', 'true'); P.focus(); return; }
    zapisujem = true; const z = { ...(povod || {}), id: povod?.id || noveId(N.nadpis), ...cisto(N), text: textNaWeb(N) };
    const ok = povod ? await zapis('novinky', S.novinky.map((q) => (q.id === z.id ? z : q)), z.skryta ? 'Zmeny sú uložené, novinka ostáva skrytá.' : 'Zmeny sú na webe.') : await zapis('novinky', [z, ...S.novinky]); zapisujem = false; if (!ok) return; zverejnene = true;
    delete R.novinky[kl]; odloz(true); obrazovka.chod(povod ? '#/novinky' : '#/hotovo/' + encodeURIComponent(z.id), !povod);
  }
  el.addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return; const q = b.closest('.ft-i');
    if (b.dataset.kam) chodNa(b.dataset.kam); else if ('dalej' in b.dataset) chodNa(PORADIE[PORADIE.indexOf(krok) + 1]); else if ('zverejni' in b.dataset) zverejni(); else if ('vybrat' in b.dataset) vyber.click(); else if ('odfotit' in b.dataset) odfot.click(); else if (b.dataset.viac) moznostiNovinky(b);
    else if (b.dataset.krok && b.getAttribute('aria-disabled') !== 'true') { const Z = $$('.ft-i', box), i = Z.indexOf(q), o = +b.dataset.krok; preskup(box, '.ft-i', () => { Z[i + o][o > 0 ? 'after' : 'before'](q); poradie(); }); b.focus({ preventScroll: true }); povedz(`Fotka je na mieste ${i + o + 1}.`); }
    else if ('prec' in b.dataset) { const i = $$('.ft-i', box).indexOf(q), f = N.fotky[i]; N.fotky.splice(i, 1); kresliFotky(); zmena(); ($$('[data-prec]', box)[Math.min(i, N.fotky.length - 1)] || $('[data-vybrat]', box)).focus({ preventScroll: true }); hlas('Fotka je odstránená.', { spat: () => { N.fotky.splice(i, 0, f); zmena(); if (box.isConnected) kresliFotky(); else obrazovka.prekresli(); } }); }
  });
  const vlozene = (e) => { const f = [...(e.clipboardData?.files || [])].filter((s) => /^image\//.test(s.type)); if (f.length) { e.preventDefault(); pridaj(f); } }, sirka = () => { nah = null; const r = $('.ram', el), n = r.cloneNode(); n.removeAttribute('srcdoc'); n.removeAttribute('style'); n.classList.remove('je'); r.replaceWith(n); ukazNahlad(); }; document.addEventListener('paste', vlozene); TEL.addEventListener('change', sirka);
  kresliFotky(); nastav(krok, false);
  return { zmen: (casti) => { const [id, k] = povod ? casti : [null, casti[0]]; if (povod && id !== povod.id) return false; nastav(PORADIE.includes(k) ? k : povod ? 'nahlad' : 'fotky', krok !== k); return true; }, koniec: () => { document.removeEventListener('paste', vlozene); TEL.removeEventListener('change', sirka); } };
}

/* ---- po zverejnení ---- */
async function doSchranky(t) { try { await navigator.clipboard.writeText(t); return true; } catch { const e = document.createElement('textarea'); e.value = t; e.style.cssText = 'position:fixed;opacity:0'; document.body.append(e); e.select(); const ok = document.execCommand('copy'); e.remove(); return ok; } }
async function kopiruj(n) { hlas(await doSchranky(textPre(n)) ? 'Text je skopírovaný. Na Facebooku alebo Instagrame ho už len vložte.' : 'Text sa nepodarilo skopírovať. Otvorte novinku a označte ho prstom.', {}); }
/** fotky ako obyčajné obrázky JPG, aby ich Instagram a Facebook prijali */
async function suboryNovinky(n) {
  const von = []; for (const [i, f] of (n.fotky || []).slice(0, 10).entries()) { try { const im = await createImageBitmap(await (await fetch(src(f, false))).blob()), p = document.createElement('canvas'); p.width = im.width; p.height = im.height; p.getContext('2d').drawImage(im, 0, 0); const b = await new Promise((ok) => p.toBlob(ok, 'image/jpeg', .9)); von.push(new File([b], `${n.id}-${i + 1}.jpg`, { type: 'image/jpeg' })); } catch { /* fotka v tomto prehliadači už nie je */ } } return von;
}
export function hotovo(el, [id]) {
  const n = S.novinky.find((q) => q.id === id); if (!n) { obrazovka.chod('#/', true); return false; } const prva = zoradene().find((q) => !q.skryta)?.id === id, zdiela = !!navigator.share && DOTYK.matches; let subory = [];
  el.classList.add('ht'); vloz(el, `<div class="telo ht-2"><div class="ht-t"><h1 tabindex="-1">Novinka je na webe</h1><p>${prva ? 'Na úvode webu je teraz ako prvá.' : 'Nájdete ju medzi novinkami podľa dátumu.'}</p>
<div class="ht-a">${zdiela ? `<button type="button" class="tl tl-p" data-zdielaj>${zn('zdielat')}Dať aj na Facebook a Instagram</button>` : ''}<button type="button" class="tl${zdiela ? '' : ' tl-p'}" data-kopiruj>${zn('kopiruj')}${zdiela ? 'Skopírovať len text' : 'Skopírovať text pre Facebook a Instagram'}</button><a class="tl" href="${WEB}${prva ? '#novinky' : 'novinky/#' + encodeURIComponent(id)}" target="_blank" rel="noopener">${zn('web')}Pozrieť na webe</a></div><a class="sip" href="#/">Späť na úvod</a></div>
<div class="ht-n"><iframe class="ram" title="Takto novinka vyzerá na webe"></iframe></div></div>`);
  nahlad($('.ram', el), { rast: true, styl: STYL_NAHLADU }).kresli(nahladNovinky(n)); if (zdiela) suboryNovinky(n).then((s) => { subory = s; });
  el.addEventListener('click', (e) => {
    if (e.target.closest('[data-kopiruj]')) kopiruj(n); if (!e.target.closest('[data-zdielaj]')) return; const text = textPre(n), ako = subory.length && navigator.canShare?.({ files: subory }) ? { files: subory, title: n.nadpis, text } : { title: n.nadpis, text }; doSchranky(text);
    navigator.share(ako).then(() => hlas('Text je aj skopírovaný. Na Instagrame podržte prst v poli a vyberte Prilepiť.')).catch((c) => { if (c.name !== 'AbortError') kopiruj(n); });
  });
}
