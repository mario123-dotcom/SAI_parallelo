# Lavoro e tempi di MongoDB e Neo4j

data: 2027-01-01 22:48, sistema: Linux-7.0.0-56-generic-x86_64-with-glibc2.43, processore: AMD Ryzen 7 8840HS w/ Radeon 780M Graphics, cpu: 16, python: 3.14.4, mongodb: 8.0.38, neo4j: 2026.11.0 community

Mediana di 100 esecuzioni consecutive, dopo 100 a vuoto, misurata dal client Python. Tempi in ms, tra parentesi minimo e massimo.

| OP | Documenti letti, indici HW1 | ms MongoDB, indici HW1 | Documenti letti, indici dedicati | ms MongoDB, indici dedicati | db hits Neo4j | ms Neo4j | Piu' veloce, con gli indici migliori |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| OP1 | 1 | 0.15 (0.15–0.16) | – | – | 379 | 0.88 (0.74–6.91) | MongoDB, 5.9x |
| OP2 | 4.072 | 18.12 (15.38–30.46) | – | – | 211.010 | 59.67 (56.38–79.58) | MongoDB, 3.3x |
| OP3 | 2.628 | 7.47 (7.37–12.63) | – | – | 15.030 | 4.78 (4.38–9.84) | Neo4j, 1.6x |
| OP4 | 23.463 | 82.17 (81.14–107.92) | – | – | 1.212.534 | 199.22 (194.84–221.03) | MongoDB, 2.4x |
| OP5 | 30.432 | 8.69 (7.78–11.57) | 33 | 1.94 (1.70–3.11) | 499 | 1.41 (1.10–3.62) | Neo4j, 1.4x |
| OP7 | 3.864 | 9.72 (9.56–14.05) | – | – | 194.355 | 31.64 (30.35–36.54) | MongoDB, 3.3x |
| OP8 | non riportati | 4.43 (4.37–4.52) | – | – | 158 | 0.48 (0.43–7.16) | Neo4j, 9.2x |
| OP9 | 7.138 | 12.46 (12.19–15.88) | 2.683 | 12.18 (11.95–15.91) | 8.515 | 2.36 (2.24–3.67) | Neo4j, 5.2x |
| OP10 | 3.062 | 7.43 (7.13–10.01) | 1.729 | 7.25 (7.14–10.10) | 8.086 | 2.13 (2.02–3.60) | Neo4j, 3.4x |

Documenti letti e db hits sono unita' diverse e non si confrontano tra loro: dicono quanto lavora ogni database, non chi lavora meno.
I documenti letti comprendono quelli dei `$lookup` e, se un'operazione usa piu' query, sono la somma di tutte.

explain non riporta i documenti letti da `$graphLookup`.
Risultati verificati prima delle misure, nei due database: 9 operazioni su 9.

Indici dedicati, temporanei: OP5 `appearances.player_id`; OP9 `teams.wikidata_qid`; OP10 `players.name`.
Le collezioni create per l'homework 2 (`tiri`, `tocchi_zone`, `allenatori_giocatore`, `minuti_squadra`) hanno sempre i loro indici.
