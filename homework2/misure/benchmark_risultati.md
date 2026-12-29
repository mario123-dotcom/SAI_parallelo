# Lavoro e tempi di MongoDB e Neo4j

data: 2026-12-29 17:50, sistema: Linux-7.0.0-44-generic-x86_64-with-glibc2.43, processore: , cpu: 16, python: 3.14.4, mongodb: 8.0.38, neo4j: 2026.11.0 community

Mediana di 100 esecuzioni consecutive, dopo 100 a vuoto, misurata dal client Python. Tempi in ms, tra parentesi minimo e massimo.

| OP | Documenti letti, indici HW1 | ms MongoDB, indici HW1 | Documenti letti, indici dedicati | ms MongoDB, indici dedicati | db hits Neo4j | ms Neo4j | Piu' veloce, con gli indici migliori |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| OP1 | 1 | 0.17 (0.16–0.49) | – | – | 386 | 1.31 (1.10–2.91) | MongoDB, 7.7x |
| OP3 | 2.628 | 9.53 (7.49–11.72) | – | – | 15.432 | 6.64 (5.47–15.51) | Neo4j, 1.4x |
| OP7 | 3.864 | 18.21 (15.48–20.99) | – | – | 37.722 | 10.85 (8.70–30.63) | Neo4j, 1.7x |
| OP8 | 105 | 0.77 (0.73–2.38) | – | – | 172 | 0.72 (0.46–3.89) | Neo4j, 1.1x |
| OP9 | 36.091 | 26.95 (25.14–30.04) | 31.636 | 26.75 (24.36–31.70) | 24.966 | 8.68 (7.07–33.47) | Neo4j, 3.1x |
| OP10 | 1.345 | 0.74 (0.71–2.05) | 12 | 0.47 (0.43–1.81) | 92 | 0.81 (0.70–1.63) | MongoDB, 1.7x |
| OP11 | 3.061 | 9.01 (7.60–11.38) | 1.729 | 8.59 (7.40–10.53) | 8.148 | 2.49 (2.37–24.51) | Neo4j, 3.4x |

Documenti letti e db hits sono unita' diverse e non si confrontano tra loro: dicono quanto lavora ogni database, non chi lavora meno.
I documenti letti comprendono quelli dei `$lookup` e, se un'operazione usa piu' query, sono la somma di tutte.

Alternativa per OP8 in MongoDB, con `$graphLookup` al posto della ricerca per livelli: 5.01 (4.54–8.25) ms. Documenti letti: non riportati da explain.

Indici dedicati, temporanei: OP9 `teams.wikidata_qid`; OP10 `players.name`; OP11 `players.name`.
Le collezioni create per l'homework 2 (`tiri`, `tocchi_zone`, `allenatori_giocatore`, `minuti_squadra`) hanno sempre i loro indici.
