# Lavoro e tempi di MongoDB e Neo4j

data: 2026-12-29 23:12, sistema: Linux-7.0.0-56-generic-x86_64-with-glibc2.43, processore: , cpu: 16, python: 3.14.4, mongodb: 8.0.38, neo4j: 2026.11.0 community

Mediana di 100 esecuzioni consecutive, dopo 100 a vuoto, misurata dal client Python. Tempi in ms, tra parentesi minimo e massimo.

| OP | Documenti letti, indici HW1 | ms MongoDB, indici HW1 | Documenti letti, indici dedicati | ms MongoDB, indici dedicati | db hits Neo4j | ms Neo4j | Piu' veloce, con gli indici migliori |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| OP1 | 1 | 0.28 (0.21–0.34) | – | – | 386 | 1.27 (1.13–3.53) | MongoDB, 4.5x |
| OP3 | 2.628 | 10.05 (9.67–12.87) | – | – | 15.374 | 6.11 (5.89–10.42) | Neo4j, 1.6x |
| OP7 | 3.864 | 23.48 (22.17–27.26) | – | – | 37.660 | 10.33 (9.91–14.59) | Neo4j, 2.3x |
| OP8, una query (`$graphLookup`) | non riportati | 5.95 (5.87–8.63) | – | – | 150 | 0.68 (0.55–1.11) | Neo4j, 8.8x |
| OP8, ricerca nell'applicazione | 105 | 1.00 (0.96–2.88) | – | – | 150 | 0.68 (0.55–1.11) | Neo4j, 1.5x |
| OP9 | 7.138 | 17.09 (16.58–21.11) | 2.683 | 16.93 (16.43–20.49) | 25.999 | 7.21 (6.65–22.98) | Neo4j, 2.3x |
| OP10 | 1.345 | 1.00 (0.97–2.75) | 12 | 0.65 (0.63–1.57) | 90 | 0.84 (0.72–2.87) | MongoDB, 1.3x |
| OP11 | 3.062 | 10.04 (9.90–13.05) | 1.726 | 9.76 (9.63–12.70) | 8.082 | 3.15 (2.82–15.30) | Neo4j, 3.1x |

Documenti letti e db hits sono unita' diverse e non si confrontano tra loro: dicono quanto lavora ogni database, non chi lavora meno.
I documenti letti comprendono quelli dei `$lookup` e, se un'operazione usa piu' query, sono la somma di tutte.

explain non riporta i documenti letti da `$graphLookup`.
Risultati verificati prima delle misure, nei due database: 7 operazioni su 7.

Indici dedicati, temporanei: OP9 `teams.wikidata_qid`; OP10 `players.name`; OP11 `players.name`.
Le collezioni create per l'homework 2 (`tiri`, `tocchi_zone`, `allenatori_giocatore`, `minuti_squadra`) hanno sempre i loro indici.
