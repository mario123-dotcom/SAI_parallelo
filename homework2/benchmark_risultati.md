# Tempi MongoDB e Neo4j

data: 2026-12-27 13:31, sistema: Windows-10-10.0.19045-SP0, processore: Intel64 Family 6 Model 78 Stepping 3, GenuineIntel, cpu: 4, python: 3.13.3, mongodb: 9.0.8, ripetizioni: 30, neo4j: 2026.11.0 enterprise

Mediana in ms (minimo–massimo), misurata dal client Python con esecuzioni alternate.

| OP | MongoDB (indici HW1) | MongoDB (indici dedicati) | Neo4j | Piu' veloce, con gli indici migliori |
| --- | ---: | ---: | ---: | --- |
| OP1 | 1.8 (1.6–2.6) | – | 9.2 (8.0–56.4) | MongoDB, 5.2x |
| OP3 | 46.5 (27.9–128.0) | – | 62.0 (41.0–138.1) | MongoDB, 1.3x |
| OP7 | 324.5 (298.8–470.1) | 322.2 (304.2–412.8) | 6.3 (5.4–37.5) | Neo4j, 50.9x |
| OP8 | 56.5 (39.9–109.2) | 56.2 (39.5–101.9) | 6.6 (5.1–26.5) | Neo4j, 8.6x |
| OP9 | 2359.3 (1739.2–2692.0) | 503.5 (425.5–794.0) | 91.3 (53.5–233.6) | Neo4j, 5.5x |
| OP10 | 12.5 (9.3–22.5) | 13.6 (9.5–17.0) | 9.4 (7.8–30.4) | Neo4j, 1.3x |
| OP11 | 525.1 (451.5–813.0) | – | 21.5 (14.9–72.8) | Neo4j, 24.4x |

Indici dedicati, temporanei: OP7 `players.name`; OP8 `players.name`, `players.career.club_qid`; OP9 `appearances.player_id`; OP10 `players.career.club_qid`.
