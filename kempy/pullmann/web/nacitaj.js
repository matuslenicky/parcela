// Sťahovanie s opakovaním: prednačítaný súbor sa v prehliadači občas nedočíta („Failed to fetch“ pri čítaní tela) a mapa by ostala prázdna.
// Druhý a ďalší pokus ide mimo prednačítania aj vyrovnávacej pamäte.
export async function nacitaj(url, ako = 'json', moznosti) {
  for (let i = 0; ; i++) {
    try { const o = await fetch(url, i ? { ...moznosti, cache: 'reload' } : moznosti); if (!o.ok) throw new Error(o.status + ' ' + url); return await o[ako](); }
    catch (e) { if (i > 2) throw e; await new Promise((r) => setTimeout(r, 250 * 2 ** i)); }
  }
}
