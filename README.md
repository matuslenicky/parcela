# Ukážky Kempnote

Kemp v 3D, rezervácia pre hostí, aplikácia Recepcia a nový web kempu. Adresa https://ukazka.kempnote.sk/ (GitHub Pages, súbor `CNAME`; staré odkazy matuslenicky.github.io/parcela/… presmerujú samy).

- `kempy/pullmann/` – rezervácia pre hostí, `kempy/pullmann/web/` – nový web kempu, `recepcia/` – Recepcia. Web pre hostí a Recepcia musia byť na jednej adrese, žiadosti a obsadenosť si odovzdávajú cez `localStorage`.
- Koreň stránky vedie na https://kempnote.sk/. Predajná stránka „Parcela“, ktorá tu bola predtým, je v histórii gitu (commit 40d1b3e).

## Recepcia (`recepcia/`)

- `recepcia/` – aplikácia pre recepciu na údajoch Camping Pullmann (cenník je skutočný, hostia a obsadenosť vymyslení). **Platí rozloženie z videa (commit 2204f1d), používateľ si ho 22. 12. 2026 vybral** po tom, čo skúsil druhú verziu (81a46f3) aj zjednodušenú (a80c567, 089f4a3). Rozdelenie a vzhľad nemeniť bez jeho pokynu. Prvá verzia je v `ukazky/recepcia/v1/`.
  - Jeden súbor, stav v `localStorage` (kľúč `KEY` v kóde), „dnes“ je pevne 14. 7. 2027. Tri časti: Dnes, Kalendár (tabuľka a 3D), Rezervácie; dole v menu šablóny odpovedí, web pre hostí a obnovenie ukážky.
  - 3D kalendár používa `../kempy/pullmann/camp3d.js` a katalóg vecí z `../kempy/katalog/`.
  - Obsadenosť pre web hostí zapisuje Recepcia pri každom uložení do `localStorage` (`mlt-obsadenost-v1`). Kým nebola otvorená, web berie súbor, ktorý vyrobí `node recepcia/obsadenost.cjs` do `kempy/pullmann/obsadenost.json`; po zmene ukážkových rezervácií ho treba spustiť znova.
  - Platba `faktura` = faktúra na recepcii, platí sa v hotovosti (pri karte sa číslo faktúry nedá uviesť). Žiadosti z webu pre hostí číta z `localStorage` kľúča `mlt-kemp-dopyty-v2` (rovnaká adresa).

## 3D mapy a ukážky pre kempy (`kempy/`)

- `kempy/build_camp.py` postaví v Blenderi 3D kemp z `kempy/<kemp>/camp.json` a vyrenderuje ho:
  `blender -b --factory-startup -P kempy/build_camp.py -- kempy/<kemp>`
- `kempy/build-demo.js <kemp>` z tých istých dát vyrobí ukážku rezervácie pre konkrétny kemp (`kempy/<kemp>/index.html`) zo šablóny `kempy/demo-template.html`.
- Údaje a plány konkrétnych kempov (`kempy/*/`) sa do repozitára nedávajú.
- Jazyky stránky pre hostí (šablóna `kempy/demo-template-app.html`, Pullmann): SK, CS, EN, DE, PL. Prepínač v hlavičke, odkaz `?lang=cs|en|de|pl`, voľba sa pamätá v prehliadači.
- Rozloženie stránky pre hostí (`kempy/demo-template-app.html`) je schválené 22. 12. 2026, bez výslovného pokynu sa neprerába. Mapa nad kartou ukazuje vždy celý kemp: `viewer/fotky.js` (`wholeWin`) ho sám prispôsobí voľnej časti plátna, čísla miest a značky budov kreslí stránka (`marksTick`, údaje `popisy` v `camp.json`), na telefóne v plnom rozlíšení displeja.
- Slovník jazyka nesie číslo verzie (`PARCELA_V`) a mapa odtlačok v adrese; keď prehliadač spojí starú stránku s novým slovníkom, stránka sa raz načíta znova.
  - Zdrojom je slovenský text; preklady sú v `kempy/i18n/*.json` (stránka, 3D prehliadka, katalóg vecí) a texty konkrétneho kempu v `kempy/<kemp>/i18n*.json`, formát `"slovenský text": ["en", "de", "pl", "cs"]`.
  - `build-demo.js` slovníky spojí do stránky a zastaví sa, ak chýba preklad, nesedia `{premenné}` alebo počet tvarov pri kľúčoch s `|` (EN a DE 2, PL a CS 3).
  - Text, ktorý v slovníku chýba, ostane po slovensky a stránka ho zapíše do `window.PARCELA_MISS`.
  - Do Recepcie idú údaje vždy po slovensky; mení sa len `lang` žiadosti, podľa ktorého Recepcia predvolí jazyk odpovede.
  - 3D prehliadka (`kempy/viewer/t.js`) berie preklady zo stránky; bez nich, napríklad v Recepcii, ostáva po slovensky.
- Autá, karavany a ostatné veci do „izby parcely“ stavia `kempy/build-catalog.js` (zoznam v `kempy/models/*.json`). Skutočné modely (`real.json`, CC BY) majú často nedokončené materiály: čo je guma, disk, sklo, svetlo a lak, dopĺňa `kempy/models/materialy.js` podľa `materialy.json`. Po zmene spustiť aj `kempy/build-catalog-lod.js` (ľahké modely na mapu a do Recepcie), `build-viewer.js`, `kempy/foto/zostavy.cjs` + `zostavy-webp.py` (fotky miest), `vybava.cjs`, `zariadene.cjs` a `build-demo.js`.
- `assets/kemp-3d.jpg` je render vymysleného ukážkového kempu z webu.
