# Lavoro e tempi di MongoDB e Neo4j

data: 2027-01-01 17:42, sistema: Linux-7.0.0-56-generic-x86_64-with-glibc2.43, processore: , cpu: 16, python: 3.14.4, mongodb: 8.0.38, neo4j: 2026.11.0 community

Mediana di 100 esecuzioni consecutive, dopo 100 a vuoto, misurata dal client Python. Tempi in ms, tra parentesi minimo e massimo.

| OP | Documenti letti, indici HW1 | ms MongoDB, indici HW1 | Documenti letti, indici dedicati | ms MongoDB, indici dedicati | db hits Neo4j | ms Neo4j | Piu' veloce, con gli indici migliori |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| OP1 | 1 | 0.24 (0.23–0.46) | – | – | 379 | 1.51 (1.19–8.96) | MongoDB, 6.3x |
| OP2 | 4.072 | 27.61 (26.36–37.28) | – | – | 211.010 | 86.47 (82.22–99.37) | MongoDB, 3.1x |
| OP3 | 2.628 | 11.45 (11.27–13.94) | – | – | 15.030 | 8.21 (7.14–12.49) | Neo4j, 1.4x |
| OP4 | 23.463 | 114.15 (112.92–126.52) | – | – | 1.212.534 | 266.13 (261.49–284.73) | MongoDB, 2.3x |
| OP5 | 30.432 | 17.37 (12.61–28.28) | 33 | 7.77 (3.95–11.41) | 499 | 4.80 (4.21–6.18) | Neo4j, 1.6x |
| OP7 | 3.864 | 29.91 (22.54–53.23) | – | – | 194.355 | 43.22 (41.80–47.77) | MongoDB, 1.4x |
| OP8, una query (`$graphLookup`) | non riportati | 15.45 (15.26–18.17) | – | – | 158 | 0.65 (0.60–2.30) | Neo4j, 23.8x |
| OP8, ricerca nell'applicazione | 105 | 1.16 (1.10–2.47) | – | – | 158 | 0.65 (0.60–2.30) | Neo4j, 1.8x |
| OP9 | 7.138 | 18.99 (18.74–21.91) | 2.683 | 18.90 (18.61–20.69) | 8.515 | 5.28 (4.24–6.72) | Neo4j, 3.6x |
| OP10 | 3.062 | 25.96 (19.47–28.21) | 1.729 | 14.37 (12.03–18.03) | 8.086 | 5.43 (4.49–13.60) | Neo4j, 2.6x |

Documenti letti e db hits sono unita' diverse e non si confrontano tra loro: dicono quanto lavora ogni database, non chi lavora meno.
I documenti letti comprendono quelli dei `$lookup` e, se un'operazione usa piu' query, sono la somma di tutte.

explain non riporta i documenti letti da `$graphLookup`.
Risultati verificati prima delle misure, nei due database: 9 operazioni su 9.

Indici dedicati, temporanei: OP5 `appearances.player_id`; OP9 `teams.wikidata_qid`; OP10 `players.name`.
Le collezioni create per l'homework 2 (`tiri`, `tocchi_zone`, `allenatori_giocatore`, `minuti_squadra`) hanno sempre i loro indici.
