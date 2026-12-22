# Zdroje 3D mapy a uvedenie autorov

Stav 22. 12. 2026. Týka sa reliéfu Slovenska a okolia kempu, letu, dlaždíc a projekcia.js. Trasy a atrakcie majú vlastný zoznam (zdroje-atrakcie.md, pole zdroje v trasy.json).
Všetky zdroje sa smú použiť na komerčnom webe, ak je pri mape uvedený autor. Satelitné ani letecké snímky v mape nie sú.

## Riadok na stránku (pri mape, s odkazmi)

- SK: Mapové údaje © prispievatelia OpenStreetMap (ODbL). Výšky: Terrain Tiles, vytvorené s použitím údajov a informácií Copernicus financovaných Európskou úniou (vrstvy EU-DEM).
- CS: Mapová data © přispěvatelé OpenStreetMap (ODbL). Výšky: Terrain Tiles, vytvořeno s použitím dat a informací Copernicus financovaných Evropskou unií (vrstvy EU-DEM).
- EN: Map data © OpenStreetMap contributors (ODbL). Elevation: Terrain Tiles, produced using Copernicus data and information funded by the European Union - EU-DEM layers.
- DE: Kartendaten © OpenStreetMap-Mitwirkende (ODbL). Höhen: Terrain Tiles, erstellt mit Copernicus-Daten und -Informationen, finanziert von der Europäischen Union (EU-DEM).
- PL: Dane mapy © autorzy OpenStreetMap (ODbL). Wysokości: Terrain Tiles, opracowano z użyciem danych i informacji Copernicus finansowanych przez Unię Europejską (warstwy EU-DEM).

Odkazy: OpenStreetMap na https://www.openstreetmap.org/copyright, Terrain Tiles na https://github.com/tilezen/joerd/blob/master/docs/attribution.md

## 1. OpenStreetMap

- Na čo: štátna hranica, lesy, polia, voda, zástavba, budovy, rieky, cesty, železnica. Z tých istých údajov je aj mestská mapa (mesto.webp), poloha miest a vzdialenosti v mesto.json.
- Odkiaľ: výber Slovensko z Geofabriku, https://download.geofabrik.de/europe/slovakia.html (súbor slovakia-latest.osm.pbf, stiahnutý 22. 12. 2026).
- Licencia: Open Database License 1.0 (ODbL), https://opendatacommons.org/licenses/odbl/1-0/
- Presný text: „© OpenStreetMap contributors“ (po slovensky „© prispievatelia OpenStreetMap“) s odkazom na https://www.openstreetmap.org/copyright
- Obrázky, let a dlaždice sú vyrobené dielo (Produced Work), stačí uvedenie autora. Keby sa zverejnila samotná databáza vyrobená z OSM (napríklad geometria trás v trasy.json), platí pre ňu ODbL.

## 2. Terrain Tiles (výšky, formát Terrarium)

- Na čo: tvar terénu. Celé Slovensko úroveň 10, okolie kempu úroveň 12.
- Odkiaľ: AWS Open Data, https://registry.opendata.aws/terrain-tiles/, dlaždice https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png
- Podmienky: https://github.com/tilezen/joerd/blob/master/docs/attribution.md (uviesť pôvodné zdroje).
- Pôvod našich dlaždíc podľa ich hlavičiek (preverených všetkých 674): EU-DEM; v 26 dlaždiciach na západnom okraji aj rakúsky model terénu.
- Presný text pre EU-DEM: „Produced using Copernicus data and information funded by the European Union - EU-DEM layers.“
- Presný text pre Rakúsko: „© offene Daten Österreichs – Digitales Geländemodell (DGM) Österreich.“ (na stránku len do podrobného zoznamu zdrojov, na obraze je z neho najviac úzky pás na západnom okraji)

## Čo je na mape upravené

- Výšky sú zväčšené 4×, hranica je kvôli hladkému rezu vyhladená o stovky metrov, hlavné rieky a cesty sú nakreslené širšie, než sú v skutočnosti.
- Druh lesa: kde ho OpenStreetMap uvádza (časť plôch), odtieň podľa neho; inde podľa nadmorskej výšky a sklonu na sever alebo juh. Odtiene polí nemajú význam, len rozlišujú susedné políčka.
- Skaly a sneh v Tatrách sú výtvarné: určuje ich nadmorská výška a sklon, nie údaj o snehu.
