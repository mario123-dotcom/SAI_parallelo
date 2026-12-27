# Tempi MongoDB e Neo4j

data: 2026-12-27 20:00, sistema: Linux-7.0.0-44-generic-x86_64-with-glibc2.43, processore: , cpu: 16, python: 3.14.4, mongodb: 8.0.38, ripetizioni: 30, neo4j: 2026.11.0 community

Mediana in ms (minimo–massimo), misurata dal client Python con esecuzioni alternate.

| OP | MongoDB (indici HW1) | MongoDB (indici dedicati) | Neo4j | Piu' veloce, con gli indici migliori |
| --- | ---: | ---: | ---: | --- |
| OP1 | 0.6 (0.5–1.1) | – | 2.5 (1.9–5.5) | MongoDB, 4.1x |
| OP3 | 10.1 (9.5–10.9) | – | 14.9 (7.8–22.6) | MongoDB, 1.5x |
| OP7 | 176.2 (163.1–209.3) | 177.6 (162.3–185.3) | 4.0 (2.8–8.0) | Neo4j, 43.7x |
| OP8 | 34.7 (29.3–44.1) | 30.8 (21.6–45.1) | 4.2 (3.2–9.1) | Neo4j, 7.4x |
| OP9 | 275.9 (272.3–315.0) | 60.3 (59.0–66.4) | 44.4 (17.5–55.0) | Neo4j, 1.4x |
| OP10 | 4.6 (2.7–6.1) | 2.6 (1.3–3.4) | 4.7 (2.8–8.5) | MongoDB, 1.8x |
| OP11 | 58.1 (57.2–67.2) | – | 13.1 (10.9–20.0) | Neo4j, 4.4x |

Indici dedicati, temporanei: OP7 `players.name`; OP8 `players.name`, `players.career.club_qid`; OP9 `appearances.player_id`; OP10 `players.career.club_qid`.
