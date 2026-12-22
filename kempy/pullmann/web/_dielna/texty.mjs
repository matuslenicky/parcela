// Skontroluje texty v piatich jazykoch a prepíše slovenské znenie z txt/sk.json do stránok (aby sa dalo čítať aj bez skriptov).
// node kempy/pullmann/web/_dielna/texty.mjs                        kontrola a prepísanie
// node kempy/pullmann/web/_dielna/texty.mjs firma "Meno" "Mena"     najprv vymení meno firmy (kľúč firma): prvý tvar pre EN a DE („by Meno“), druhý pre SK, CS a PL („od Mena“)
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const WEB = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), citaj = (f) => fs.readFileSync(path.join(WEB, f), 'utf8'), T = Object.fromEntries(['sk', 'cs', 'en', 'de', 'pl'].map((l) => [l, JSON.parse(citaj('txt/' + l + '.json'))]));
if (process.argv[2] === 'firma' && process.argv[4]) for (const l in T) { T[l].firma = process.argv[/en|de/.test(l) ? 3 : 4]; fs.writeFileSync(path.join(WEB, 'txt', l + '.json'), JSON.stringify(T[l], null, 1)); }
const h = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); let chyby = 0; const chyba = (...a) => { chyby++; console.log(...a); };
for (const l in T) { for (const k in T.sk) if (!(k in T[l])) chyba(l, 'chýba', k); for (const k in T[l]) if (!(k in T.sk)) chyba(l, 'navyše', k); }
const pouzite = new Set(); for (const f of ['index.html', 'okolie/index.html', 'ceny/index.html']) {
  let s = citaj(f); for (const m of s.matchAll(/data-tv="([^"]+)"/g)) { pouzite.add(m[1]); for (const l in T) if (!/\{(firma|n)\}/.test(JSON.stringify(T[l][m[1]] ?? ''))) chyba(l, m[1], 'nemá premennú'); } if ([T.sk.firma, T.en.firma].some((x) => s.replace(/&amp;/g, '&').includes(x))) chyba(f, 'meno firmy je napísané priamo v stránke');
  s = s.replace(/(data-tv="([^"]+)" data-n="(\d+)"[^>]*>)([^<]*)</g, (_, a, k, n) => { const v = T.sk[k]; return a + h((typeof v === 'string' ? v : v[new Intl.PluralRules('sk').select(+n)] ?? v.other).replace('{n}', n)) + '<'; });
  const text = (k) => { pouzite.add(k); if (typeof T.sk[k] !== 'string') { chyba(f, 'neznámy kľúč', k); return ''; } return T.sk[k]; };
  s = s.replace(/(data-t="([^"]+)"[^>]*>)([^<]*)</g, (_, a, k) => a + h(text(k)) + '<').replace(/(data-th="([^"]+)"[^>]*>)([\s\S]*?)(<\/p>)/g, (_, a, k, x, z) => a + text(k) + z);
  s = s.replace(/<[^>]+data-tl="([^"]+)"[^>]*>/g, (m, k) => m.replace(/aria-label="[^"]*"/, 'aria-label="' + h(text(k)) + '"')).replace(/<[^>]+data-ta="([^"]+)"[^>]*>/g, (m, k) => m.replace(/alt="[^"]*"/, 'alt="' + h(text(k)) + '"')); fs.writeFileSync(path.join(WEB, f), s);
}
const kod = citaj('web.js') + citaj('okolie.js'); for (const k of Object.keys(T.sk)) if (!pouzite.has(k) && !kod.includes("'" + k + "'") && !kod.includes("'" + k.replace(/[^.]+$/, '') + "'") && !kod.includes("'" + k.replace(/\d+$/, '') + "'") && !kod.includes("'" + k.split('.')[0] + ".'")) console.log('nepoužité', k);
console.log(Object.keys(T.sk).length, 'textov, chýb', chyby); process.exit(chyby ? 1 : 0);
