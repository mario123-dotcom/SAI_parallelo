# Lavoro e tempi di MongoDB e Neo4j

data: 2027-01-01 21:36, sistema: Linux-7.0.0-56-generic-x86_64-with-glibc2.43, processore: , cpu: 16, python: 3.14.4, mongodb: 8.0.38, neo4j: 2026.11.0 community

Mediana di 100 esecuzioni consecutive, dopo 100 a vuoto, misurata dal client Python. Tempi in ms, tra parentesi minimo e massimo.

| OP | Documenti letti, indici HW1 | ms MongoDB, indici HW1 | Documenti letti, indici dedicati | ms MongoDB, indici dedicati | db hits Neo4j | ms Neo4j | Piu' veloce, con gli indici migliori |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| OP1 | 1 | 0.18 (0.16–1.43) | – | – | 379 | 0.83 (0.79–7.56) | MongoDB, 4.6x |
| OP2 | 4.072 | 18.91 (17.88–29.75) | – | – | 211.010 | 59.48 (57.13–73.30) | MongoDB, 3.1x |
| OP3 | 2.628 | 7.55 (7.40–10.80) | – | – | 15.030 | 4.80 (4.38–10.00) | Neo4j, 1.6x |
| OP4 | 23.463 | 81.08 (80.49–93.72) | – | – | 1.212.534 | 197.98 (193.20–246.33) | MongoDB, 2.4x |
| OP5 | 30.432 | 8.67 (7.98–11.70) | 33 | 1.90 (1.67–4.28) | 499 | 1.24 (1.12–2.30) | Neo4j, 1.5x |
| OP7 | 3.864 | 16.60 (15.73–21.03) | – | – | 194.355 | 31.86 (30.15–39.65) | MongoDB, 1.9x |
| OP8, una query (`$graphLookup`) | non riportati | 4.44 (4.35–4.98) | – | – | 158 | 0.40 (0.37–6.96) | Neo4j, 11.1x |
| OP8, ricerca nell'applicazione | 105 | 0.71 (0.68–1.13) | – | – | 158 | 0.40 (0.37–6.96) | Neo4j, 1.8x |
| OP9 | 7.138 | 12.47 (12.34–17.08) | 2.683 | 12.31 (12.20–15.57) | 8.515 | 2.38 (2.16–3.77) | Neo4j, 5.2x |
| OP10 | 3.061 | 7.44 (7.37–8.61) | 1.729 | 7.26 (7.08–10.07) | 8.086 | 2.17 (2.03–3.48) | Neo4j, 3.3x |

Documenti letti e db hits sono unita' diverse e non si confrontano tra loro: dicono quanto lavora ogni database, non chi lavora meno.
I documenti letti comprendono quelli dei `$lookup` e, se un'operazione usa piu' query, sono la somma di tutte.

explain non riporta i documenti letti da `$graphLookup`.
Risultati verificati prima delle misure, nei due database: 9 operazioni su 9.

Indici dedicati, temporanei: OP5 `appearances.player_id`; OP9 `teams.wikidata_qid`; OP10 `players.name`.
Le collezioni create per l'homework 2 (`tiri`, `tocchi_zone`, `allenatori_giocatore`, `minuti_squadra`) hanno sempre i loro indici.
