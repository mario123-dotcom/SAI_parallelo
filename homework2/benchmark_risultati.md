# Tempi MongoDB e Neo4j

data: 2026-12-27 20:44, sistema: Linux-7.0.0-44-generic-x86_64-with-glibc2.43, processore: , cpu: 16, python: 3.14.4, mongodb: 8.0.38, ripetizioni: 30, neo4j: 2026.11.0 community

Mediana in ms (minimo–massimo), misurata dal client Python con esecuzioni alternate.

| OP | MongoDB (indici HW1) | MongoDB (indici dedicati) | Neo4j | Piu' veloce, con gli indici migliori |
| --- | ---: | ---: | ---: | --- |
| OP1 | 0.8 (0.7–1.6) | – | 2.5 (2.5–9.8) | MongoDB, 3.4x |
| OP3 | 10.2 (9.0–20.0) | – | 15.3 (13.2–26.6) | MongoDB, 1.5x |
| OP7 | 191.8 (174.0–204.0) | 189.7 (184.2–199.1) | 4.8 (3.8–9.2) | Neo4j, 39.5x |
| OP8 | 34.2 (32.0–44.3) | 30.7 (26.7–41.8) | 4.3 (4.0–8.4) | Neo4j, 7.2x |
| OP9 | 349.4 (333.7–367.1) | 72.6 (69.8–75.6) | 46.7 (19.1–55.7) | Neo4j, 1.6x |
| OP10 | 1.9 (1.8–4.0) | 1.4 (1.3–3.7) | 1.9 (1.7–12.0) | MongoDB, 1.4x |
| OP11 | 61.8 (59.0–67.5) | – | 13.5 (13.0–19.0) | Neo4j, 4.6x |

Indici dedicati, temporanei: OP7 `players.name`; OP8 `players.name`, `players.career.club_qid`; OP9 `appearances.player_id`; OP10 `players.career.club_qid`.
