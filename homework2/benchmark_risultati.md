# Tempi MongoDB e Neo4j

data: 2026-12-27 16:18, sistema: Linux-7.0.0-44-generic-x86_64-with-glibc2.43, processore: , cpu: 16, python: 3.14.4, mongodb: 8.0.38, ripetizioni: 30, neo4j: 2026.11.0 community

Mediana in ms (minimo–massimo), misurata dal client Python con esecuzioni alternate.

| OP | MongoDB (indici HW1) | MongoDB (indici dedicati) | Neo4j | Piu' veloce, con gli indici migliori |
| --- | ---: | ---: | ---: | --- |
| OP1 | 0.9 (0.6–1.2) | – | 3.8 (2.9–10.6) | MongoDB, 4.3x |
| OP3 | 9.8 (8.9–11.1) | – | 13.1 (7.5–21.6) | MongoDB, 1.3x |
| OP7 | 179.5 (168.2–194.0) | 177.7 (166.2–193.4) | 5.3 (4.1–10.2) | Neo4j, 33.3x |
| OP8 | 32.7 (23.9–42.1) | 29.2 (25.2–39.2) | 4.5 (3.2–10.1) | Neo4j, 6.5x |
| OP9 | 291.5 (283.5–313.3) | 60.3 (59.9–62.0) | 43.6 (17.6–49.8) | Neo4j, 1.4x |
| OP10 | 3.9 (2.5–5.4) | 2.8 (1.3–2.9) | 4.2 (2.9–8.8) | MongoDB, 1.5x |
| OP11 | 58.6 (57.4–61.3) | – | 13.5 (13.0–22.8) | Neo4j, 4.3x |

Indici dedicati, temporanei: OP7 `players.name`; OP8 `players.name`, `players.career.club_qid`; OP9 `appearances.player_id`; OP10 `players.career.club_qid`.
