# Lavoro e tempi di MongoDB e Neo4j

data: 2026-12-29 23:30, sistema: Linux-7.0.0-56-generic-x86_64-with-glibc2.43, processore: , cpu: 16, python: 3.14.4, mongodb: 8.0.38, neo4j: 2026.11.0 community

Mediana di 100 esecuzioni consecutive, dopo 100 a vuoto, misurata dal client Python. Tempi in ms, tra parentesi minimo e massimo.

| OP | Documenti letti, indici HW1 | ms MongoDB, indici HW1 | Documenti letti, indici dedicati | ms MongoDB, indici dedicati | db hits Neo4j | ms Neo4j | Piu' veloce, con gli indici migliori |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| OP1 | 1 | 0.16 (0.15–0.24) | – | – | 386 | 0.89 (0.80–3.19) | MongoDB, 5.6x |
| OP3 | 2.628 | 7.50 (7.06–10.99) | – | – | 15.374 | 4.62 (4.30–7.87) | Neo4j, 1.6x |
| OP5 | 30.432 | 8.37 (7.52–11.69) | 33 | 2.20 (1.78–4.17) | 246 | 1.37 (1.11–10.21) | Neo4j, 1.6x |
| OP7 | 3.864 | 17.86 (16.45–22.46) | – | – | 37.660 | 8.11 (7.85–14.58) | Neo4j, 2.2x |
| OP8, una query (`$graphLookup`) | non riportati | 4.48 (4.33–7.75) | – | – | 150 | 0.42 (0.39–0.94) | Neo4j, 10.7x |
| OP8, ricerca nell'applicazione | 105 | 0.91 (0.69–2.68) | – | – | 150 | 0.42 (0.39–0.94) | Neo4j, 2.2x |
| OP9 | 7.138 | 12.80 (12.15–15.73) | 2.683 | 12.55 (12.12–16.13) | 25.999 | 5.85 (4.96–18.85) | Neo4j, 2.1x |
| OP10 | 1.345 | 0.62 (0.59–2.34) | 12 | 0.34 (0.33–0.35) | 90 | 0.56 (0.51–0.80) | MongoDB, 1.6x |
| OP11 | 3.061 | 7.62 (7.43–11.01) | 1.729 | 7.35 (7.14–10.31) | 8.082 | 2.00 (1.85–4.21) | Neo4j, 3.7x |

Documenti letti e db hits sono unita' diverse e non si confrontano tra loro: dicono quanto lavora ogni database, non chi lavora meno.
I documenti letti comprendono quelli dei `$lookup` e, se un'operazione usa piu' query, sono la somma di tutte.

explain non riporta i documenti letti da `$graphLookup`.
Risultati verificati prima delle misure, nei due database: 8 operazioni su 8.

Indici dedicati, temporanei: OP5 `appearances.player_id`; OP9 `teams.wikidata_qid`; OP10 `players.name`; OP11 `players.name`.
Le collezioni create per l'homework 2 (`tiri`, `tocchi_zone`, `allenatori_giocatore`, `minuti_squadra`) hanno sempre i loro indici.
