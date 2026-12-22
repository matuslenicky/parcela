# Parcela

Predajná stránka služby pre kempy, glampingy a chatové osady: mapa areálu s online rezerváciou parcely na webe kempu, bez provízie z rezervácií. Pracovný názov je „Parcela“.

Živý web: https://matuslenicky.github.io/parcela/

## Čo je na stránke

- interaktívna ukážka na **vymyslenom** kempe: výber vozidla, voľné, obsadené a nevyhovujúce parcely, plán parcely v mierke a výpočet ceny pobytu (rezervácia sa nikam neodosiela),
- kalkulačka, koľko kemp platí portálom (Booking, Pitchup) a koľko ušetrí,
- čo kemp dostane, priebeh spolupráce, cenník, časté otázky a kontaktný formulár (otvorí e-mail návštevníka s vyplnenou správou).

Stránka je jeden súbor `index.html` bez buildu. Používa systémové písmo (San Francisco na Apple, Segoe UI na Windows, Roboto na Androide), všetko je v súbore. Kým nie sú doplnené skutočné kontakty, má stránka `noindex`.

## Overenie

```
node ~/.claude/skills/web-audit/scripts/audit.js index.html <výstup>
```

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
