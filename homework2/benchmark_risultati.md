# Tempi MongoDB e Neo4j

data: 2026-12-23 18:14, sistema: Windows-10-10.0.19045-SP0, processore: Intel64 Family 6 Model 78 Stepping 3, GenuineIntel, cpu: 4, python: 3.13.3, mongodb: 9.0.8, ripetizioni: 30, neo4j: 2026.11.0 enterprise

Mediana in ms (minimo–massimo), misurata dal client Python con esecuzioni alternate.

| OP | MongoDB (indici HW1) | MongoDB (indici dedicati) | Neo4j | Piu' veloce, con gli indici migliori |
| --- | ---: | ---: | ---: | --- |
| OP1 | 1.2 (1.1–1.5) | – | 6.9 (6.1–31.2) | MongoDB, 5.6x |
| OP3 | 27.5 (24.7–57.6) | – | 35.4 (27.4–89.2) | MongoDB, 1.3x |
| OP7 | 194.0 (176.1–387.7) | 186.6 (170.7–257.0) | 5.5 (4.9–16.7) | Neo4j, 34.2x |
| OP8 | 48.2 (31.3–77.0) | 32.4 (31.0–63.6) | 6.4 (5.1–31.7) | Neo4j, 5.1x |
| OP9 | 989.9 (853.6–1306.7) | 238.8 (219.5–450.5) | 40.3 (29.5–100.9) | Neo4j, 5.9x |
| OP10 | 16.4 (8.7–40.8) | 6.6 (6.2–9.9) | 8.7 (6.3–31.1) | MongoDB, 1.3x |

Indici dedicati, temporanei: OP7 `players.name`; OP8 `players.name`, `players.career.club_qid`; OP9 `appearances.player_id`; OP10 `players.career.club_qid`.
