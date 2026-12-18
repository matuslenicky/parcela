/* Jazyk 3D prehliadky: stránka pre hostí (demo-template-app.html) dá window.PARCELA_T a PARCELA_P zo svojho slovníka
   (kempy/i18n/*.json). Bez nich (Recepcia, ostatné kempy) ostáva slovenčina. Kľúč je slovenský text, {x} sa doplní,
   časť za § len odlišuje rovnaký slovenský text v inom význame. Dáta pre stránku (zostava, čísla miest) ostávajú po slovensky. */
const W = typeof window !== 'undefined' ? window : {};
export function L(s, v) {
  if (!s) return '';
  if (W.PARCELA_T) return W.PARCELA_T(s, v);
  const r = String(s).split('§')[0];
  return v ? r.replace(/\{(\w+)\}/g, (m, k) => (v[k] != null ? v[k] : m)) : r;
}
/* tvar podľa čísla: P(3, 'noc|noci|nocí') */
export function P(n, forms) {
  if (W.PARCELA_P) return W.PARCELA_P(n, forms);
  const f = forms.split('|'); return f[n === 1 ? 0 : n > 1 && n < 5 ? 1 : f.length - 1];
}
/* desatinná čiarka, v angličtine bodka */
export const dec = (s) => (W.PARCELA_LANG === 'en' ? String(s).replace(',', '.') : String(s));
