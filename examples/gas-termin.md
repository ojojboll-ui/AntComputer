# Gasregeln på terminspriser

Regeln (ingen ny träning): går oljans spotpris upp i dag går gasen upp i morgon, och tvärtom.

Bestämt innan testet kördes:
* Huvudtest: gasterminen, 2015-01-02 till 2024-04-05. Rätt oftare än 50 %? Exakt ensidigt teckentest, gräns p < 0,05.
* Bytesdagar utgår: när närmaste kontrakt förfaller hoppar priset utan att marknaden rört sig.
* Jämförelse: samma regel på gasens spotpris, exakt samma dagar. Finns regeln i spot men inte i terminen
  stöder det att spotmönstret kom av att gasens spotpris sätts tidigare på dagen.
* Därtill parvis: är spot rätt oftare än terminen de dagar då de rör sig åt olika håll? (tvåsidigt)
* Extra: samma sak med oljeterminen som signal, som stänger samma klockslag som gasterminen.

## Facitperioden (huvudtestet)

| signal | gissar på | fördröjning | rätt | dagar | p (ensidigt) |
|---|---|---|---|---|---|
| oljans spotpris | gasterminen | samma dag | 54.6 % | 2173 | 0.0000 |
| oljans spotpris | gasterminen | nästa dag | 50.9 % | 2175 | 0.2076 |
| oljans spotpris | gasens spotpris | samma dag | 51.5 % | 1903 | 0.0996 |
| oljans spotpris | gasens spotpris | nästa dag | 53.5 % | 1905 | 0.0012 |
| oljeterminen | gasterminen | samma dag | 54.7 % | 2174 | 0.0000 |
| oljeterminen | gasterminen | nästa dag | 50.5 % | 2174 | 0.3262 |
| oljeterminen | gasens spotpris | samma dag | 51.0 % | 1902 | 0.1981 |
| oljeterminen | gasens spotpris | nästa dag | 52.8 % | 1903 | 0.0075 |

Dagar då spot och termin gick åt olika håll: spot följde regeln 345 av 639 (p = 0.0478, tvåsidigt).

Kontroll av klockslagen: gasens spotpris rör sig som terminen gjorde dagen före i 64.0 % av fallen, och som terminen samma dag i 66.2 %.

## Träningsperioden (bara som jämförelse)

| signal | gissar på | fördröjning | rätt | dagar | p (ensidigt) |
|---|---|---|---|---|---|
| oljans spotpris | gasterminen | samma dag | 59.3 % | 3854 | 0.0000 |
| oljans spotpris | gasterminen | nästa dag | 48.1 % | 3854 | 0.9918 |
| oljans spotpris | gasens spotpris | samma dag | 52.3 % | 3651 | 0.0030 |
| oljans spotpris | gasens spotpris | nästa dag | 54.4 % | 3654 | 0.0000 |
| oljeterminen | gasterminen | samma dag | 59.7 % | 3869 | 0.0000 |
| oljeterminen | gasterminen | nästa dag | 47.8 % | 3868 | 0.9970 |
| oljeterminen | gasens spotpris | samma dag | 52.9 % | 3667 | 0.0002 |
| oljeterminen | gasens spotpris | nästa dag | 53.8 % | 3665 | 0.0000 |

Dagar då spot och termin gick åt olika håll: spot följde regeln 827 av 1429 (p = 0.0000, tvåsidigt).
