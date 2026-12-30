# Lavoro e tempi di MongoDB e Neo4j

data: 2026-12-30 02:14, sistema: Linux-7.0.0-56-generic-x86_64-with-glibc2.43, processore: , cpu: 16, python: 3.14.4, mongodb: 8.0.38, neo4j: 2026.11.0 community

Mediana di 100 esecuzioni consecutive, dopo 100 a vuoto, misurata dal client Python. Tempi in ms, tra parentesi minimo e massimo.

| OP | Documenti letti, indici HW1 | ms MongoDB, indici HW1 | Documenti letti, indici dedicati | ms MongoDB, indici dedicati | db hits Neo4j | ms Neo4j | Piu' veloce, con gli indici migliori |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| OP1 | 1 | 0.16 (0.15–0.36) | – | – | 386 | 0.86 (0.78–2.21) | MongoDB, 5.4x |
| OP3 | 2.628 | 7.37 (7.30–8.31) | – | – | 15.432 | 4.00 (3.89–6.28) | Neo4j, 1.8x |
| OP5 | 30.432 | 8.53 (7.87–9.91) | 33 | 1.91 (1.77–2.75) | 241 | 1.49 (1.13–8.43) | Neo4j, 1.3x |
| OP7 | 3.864 | 16.78 (16.64–18.51) | – | – | 37.780 | 8.11 (7.42–11.05) | Neo4j, 2.1x |
| OP8, una query (`$graphLookup`) | non riportati | 4.48 (4.41–4.71) | – | – | 151 | 0.43 (0.39–0.73) | Neo4j, 10.4x |
| OP8, ricerca nell'applicazione | 105 | 0.72 (0.69–1.46) | – | – | 151 | 0.43 (0.39–0.73) | Neo4j, 1.7x |
| OP9 | 7.138 | 12.40 (12.33–12.95) | 2.683 | 12.26 (12.18–13.04) | 24.970 | 4.78 (4.25–17.72) | Neo4j, 2.6x |
| OP10 | 1.345 | 0.61 (0.57–0.66) | 12 | 0.34 (0.33–0.36) | 92 | 0.64 (0.59–0.75) | MongoDB, 1.9x |
| OP11 | 3.062 | 7.40 (7.34–8.07) | 1.729 | 7.20 (7.12–8.08) | 8.148 | 1.84 (1.79–1.98) | Neo4j, 3.9x |

Documenti letti e db hits sono unita' diverse e non si confrontano tra loro: dicono quanto lavora ogni database, non chi lavora meno.
I documenti letti comprendono quelli dei `$lookup` e, se un'operazione usa piu' query, sono la somma di tutte.

explain non riporta i documenti letti da `$graphLookup`.
Risultati verificati prima delle misure, nei due database: 8 operazioni su 8.

Indici dedicati, temporanei: OP5 `appearances.player_id`; OP9 `teams.wikidata_qid`; OP10 `players.name`; OP11 `players.name`.
Le collezioni create per l'homework 2 (`tiri`, `tocchi_zone`, `allenatori_giocatore`, `minuti_squadra`) hanno sempre i loro indici.
