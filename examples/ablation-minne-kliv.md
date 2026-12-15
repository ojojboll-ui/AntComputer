# Ablation `ablation-minne-kliv`: används minnet?

Sista generationens bästa drottning, 4 kolonieliv per läge, 12000 tick, läge baldwin. Fruset minne = cellerna förblir 0 hela livet. Samma problem och frön i båda lägena.

| körning | n | lösta, minne på | lösta, fruset minne | mat, på | mat, fruset |
|---|---|---|---|---|---|
| evo-baldwin-mem4-kliv-s2 | 44 | 2 | 1 | 41416 | 46168 |
| evo-baldwin-mem4-kliv-s3 | 42 | 4 | 0 | 51877 | 16373 |
| evo-baldwin-mem4-kliv-s5 | 32 | 2 | 0 | 44547 | 30678 |
| evo-baldwin-mem4-cauchy-s3 | 42 | 2 | 0 | 61604 | 3 |

Minnet på löser fler i 4 körningar, färre i 0, lika i 0. Löser drottningarna lika mycket med fruset minne används minnet inte till något.
