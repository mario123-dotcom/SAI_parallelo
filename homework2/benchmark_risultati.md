# Tempi MongoDB e Neo4j

data: 2026-12-28 17:33, sistema: Linux-7.0.0-44-generic-x86_64-with-glibc2.43, processore: , cpu: 16, python: 3.14.4, mongodb: 8.0.38, neo4j: 2026.11.0 community

Mediana in ms (minimo–massimo), misurata dal client Python. Le due tabelle usano gli stessi indici.

## Query ripetute

100 esecuzioni a vuoto, poi 5 giri: in ogni giro 10 esecuzioni a vuoto e 20 misurate, consecutive (100 misure in tutto).

| OP | MongoDB (indici HW1) | MongoDB (indici dedicati) | Neo4j | Piu' veloce, con gli indici migliori |
| --- | ---: | ---: | ---: | --- |
| OP1 | 0.2 (0.2–0.4) | – | 1.1 (1.1–1.2) | MongoDB, 4.5x |
| OP3 | 7.5 (7.4–13.0) | – | 6.1 (4.8–11.6) | Neo4j, 1.2x |
| OP7 | 15.6 (15.0–17.7) | – | 9.7 (8.9–11.9) | Neo4j, 1.6x |
| OP8 | 33.1 (30.7–43.0) | 16.7 (10.6–37.8) | 1.4 (1.3–2.3) | Neo4j, 11.9x |
| OP9 | 56.8 (56.1–58.7) | 57.7 (56.9–63.5) | 7.2 (6.5–14.5) | Neo4j, 7.9x |
| OP10 | 2.3 (1.5–2.5) | 0.9 (0.4–2.9) | 1.7 (0.7–1.8) | MongoDB, 1.8x |
| OP11 | 7.6 (7.4–8.6) | 7.3 (7.1–8.0) | 5.1 (4.9–7.6) | Neo4j, 1.4x |

## Dopo una pausa di 20 ms

30 esecuzioni, ognuna preceduta da 20 ms di attesa, che non si contano nel tempo.

| OP | MongoDB (indici HW1) | MongoDB (indici dedicati) | Neo4j | Piu' veloce, con gli indici migliori |
| --- | ---: | ---: | ---: | --- |
| OP1 | 1.7 (1.5–2.2) | – | 5.3 (5.0–6.3) | MongoDB, 3.2x |
| OP3 | 10.8 (10.2–12.2) | – | 16.8 (8.4–18.8) | MongoDB, 1.6x |
| OP7 | 19.1 (18.0–21.7) | – | 26.8 (13.1–28.5) | MongoDB, 1.4x |
| OP8 | 36.5 (34.8–48.0) | 33.9 (16.7–42.6) | 4.2 (3.7–5.1) | Neo4j, 8.0x |
| OP9 | 58.3 (57.5–60.3) | 58.9 (58.1–59.8) | 18.2 (8.9–20.3) | Neo4j, 3.2x |
| OP10 | 3.8 (3.2–4.0) | 2.7 (2.0–3.3) | 4.5 (4.2–5.3) | MongoDB, 1.7x |
| OP11 | 10.7 (9.7–12.9) | 9.9 (9.5–11.4) | 9.4 (8.7–46.0) | Neo4j, 1.1x |

## Vincitore diverso tra le due tabelle

- OP3: Neo4j con le query ripetute, MongoDB dopo la pausa
- OP7: Neo4j con le query ripetute, MongoDB dopo la pausa

Indici dedicati, temporanei: OP8 `players.name`, `players.career.club_qid`; OP9 `players.career.club_qid`; OP10 `players.name`; OP11 `players.name`.
`tiri` e `tocchi_zone`, create per l'homework 2, hanno il loro indice su `player_id` in entrambe le colonne MongoDB.
