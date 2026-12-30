# Olja och naturgas dag för dag: facit

Bestämt i förväg, innan facit öppnades:
* Huvudfrågan, en per marknad: de fem frönas bästa regler på riktiga priser röstar (majoritet). Slår de
  "gissa alltid den riktning som var vanligast i träningen"? Exakt ensidigt teckentest på de dagar där
  gissningarna skiljer sig. Två marknader testas, så gränsen är p < 0,025.
* Blandade priser visar hur mycket som går att lära in utan att det finns något mönster.
* Planterat mönster (följs 55 % av dagarna) visar om metoden kan hitta ett svagt mönster. Missas det i de
  flesta frön säger ett nollresultat på riktiga priser ingenting.
* Ett ja betyder att spotpriset gick att förutsäga lite, inte att det går att tjäna pengar på det.

Över = procentenheter bättre än att alltid gissa samma riktning.

| marknad | priser | frö | träning, över | facit rätt | facit, alltid samma | facit, över | p |
|---|---|---|---|---|---|---|---|
| olja | riktig | 1 | +1.8 | 52.0 % | 52.6 % | -0.7 | 0.7957 |
| olja | riktig | 2 | +1.5 | 51.4 % | 52.6 % | -1.3 | 0.9284 |
| olja | riktig | 3 | +1.8 | 52.4 % | 52.6 % | -0.3 | 0.6214 |
| olja | riktig | 4 | +1.6 | 50.3 % | 52.6 % | -2.3 | 0.9941 |
| olja | riktig | 5 | +1.6 | 52.3 % | 52.6 % | -0.3 | 0.6441 |
| olja | blandad | 1 | +1.4 | 50.1 % | 52.6 % | -2.5 | 0.9811 |
| olja | blandad | 2 | +0.7 | 50.9 % | 52.6 % | -1.7 | 0.9704 |
| olja | blandad | 3 | +1.3 | 52.6 % | 52.6 % | -0.0 | 0.5250 |
| olja | blandad | 4 | +1.0 | 51.9 % | 52.6 % | -0.7 | 0.8004 |
| olja | blandad | 5 | +0.8 | 51.8 % | 52.6 % | -0.8 | 0.8012 |
| olja | planterad | 1 | +4.3 | 54.5 % | 50.8 % | +3.7 | 0.0023 |
| olja | planterad | 2 | +4.5 | 57.0 % | 49.6 % | +7.4 | 0.0000 |
| olja | planterad | 3 | +5.6 | 55.2 % | 51.0 % | +4.2 | 0.0009 |
| olja | planterad | 4 | +4.1 | 57.9 % | 50.1 % | +7.8 | 0.0000 |
| olja | planterad | 5 | +4.9 | 55.1 % | 49.4 % | +5.7 | 0.0000 |
| gas | riktig | 1 | +5.3 | 53.3 % | 50.3 % | +3.0 | 0.0179 |
| gas | riktig | 2 | +5.7 | 53.0 % | 50.3 % | +2.7 | 0.0210 |
| gas | riktig | 3 | +6.6 | 55.6 % | 50.3 % | +5.3 | 0.0000 |
| gas | riktig | 4 | +5.3 | 53.3 % | 50.3 % | +3.0 | 0.0189 |
| gas | riktig | 5 | +5.9 | 53.1 % | 50.3 % | +2.8 | 0.0168 |
| gas | blandad | 1 | +2.3 | 49.0 % | 49.7 % | -0.6 | 0.7245 |
| gas | blandad | 2 | +2.6 | 49.2 % | 50.3 % | -1.1 | 0.8020 |
| gas | blandad | 3 | +3.0 | 49.8 % | 49.7 % | +0.1 | 0.4781 |
| gas | blandad | 4 | +2.9 | 51.7 % | 49.7 % | +2.0 | 0.0435 |
| gas | blandad | 5 | +2.5 | 49.9 % | 49.7 % | +0.2 | 0.4347 |
| gas | planterad | 1 | +3.5 | 52.3 % | 51.0 % | +1.2 | 0.1973 |
| gas | planterad | 2 | +2.7 | 54.6 % | 50.0 % | +4.6 | 0.0004 |
| gas | planterad | 3 | +4.3 | 55.3 % | 50.4 % | +4.9 | 0.0002 |
| gas | planterad | 4 | +4.0 | 52.2 % | 51.2 % | +1.0 | 0.2505 |
| gas | planterad | 5 | +4.1 | 53.7 % | 49.6 % | +4.0 | 0.0019 |

## Huvudfrågan: riktiga priser, fem frön röstar

| marknad | dagar | rätt | alltid samma | alltid upp | rätt där de skiljer sig | p | slår jämförelsen? |
|---|---|---|---|---|---|---|---|
| olja | 2979 (2015-01-02 till 2026-12-22) | 51.5 % | 52.6 % | 52.6 % | 294 av 621 | 0.9138 | nej |
| gas | 2641 (2015-01-02 till 2026-12-22) | 54.3 % | 50.3 % | 49.7 % | 669 av 1234 | 0.0017 | JA |
