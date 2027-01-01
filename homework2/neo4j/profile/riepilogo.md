Tempi in ms. Mediana di 100 esecuzioni consecutive, dopo 100 a vuoto.

## Effetto del singolo indice (tutti gli altri presenti)

| Indice | OP | Usato | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- | --- | --- |
| `partita_id` | OP1 | si' | NodeByLabelScan → NodeUniqueIndexSeek | 1898 → 379 | 2 | 5.0 → 3.8 |
| `partita_id` | OP5 | si' | NodeUniqueIndexSeek(Locking) → NodeUniqueIndexSeek(Locking) | 527 → 499 | 1 | 5.2 → 3.3 |
| `nazionale_qid` | OP3 | si' | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 15433 → 15030 | 8 | 15.1 → 9.2 |
| `nazionale_qid` | OP9 | si' | NodeByLabelScan → NodeUniqueIndexSeek | 9216 → 8515 | 19 | 9.3 → 5.8 |
| `giocatore_nome` | OP8 | si' | NodeByLabelScan → NodeIndexSeek | 5496 → 158 | 1 | 6.5 → 1.2 |
| `giocatore_nome` | OP10 | si' | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek, NodeIndexSeek | 197205 → 8086 | 2 | 61.7 → 5.0 |
| `presenza_naz_eta` | OP3 | si' | NodeByLabelScan, NodeUniqueIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 84377 → 15030 | 8 | 29.3 → 9.2 |
| `presenza_naz_eta` | OP7 | si' | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeByLabelScan | 266529 → 194355 | 2 | 63.1 → 44.8 |
| `presenza_naz_eta` | OP10 | si' | NodeByLabelScan, NodeIndexSeek → DirectedRelationshipIndexSeek, NodeIndexSeek | 48772 → 8086 | 2 | 13.0 → 5.0 |
| `evento_posizione` | OP4 | si' | NodeByLabelScan → NodeIndexSeekByRange | 6367558 → 1212534 | 5 | 2487.9 → 266.6 |
| `giocatore_id` | OP2 | si' | NodeByLabelScan, NodeUniqueIndexSeek → NodeUniqueIndexSeek | 216348 → 211010 | 1911 | 87.0 → 90.9 |
| `giocatore_id` | OP5 | si' | NodeUniqueIndexSeek(Locking) → NodeUniqueIndexSeek(Locking) | 557 → 499 | 1 | 2.0 → 3.3 |
| `giocatore_id` | IMPORT_giocatore | si' | NodeByLabelScan → NodeUniqueIndexSeek | 2672 → 3 | 1 | 1.0 → 1.0 |
| `allenatore_id` | IMPORT_allenatore | si' | NodeByLabelScan → NodeUniqueIndexSeek | 130 → 3 | 1 | 0.7 → 3.0 |
| `club_qid` | OP2 | si' | NodeByLabelScan, NodeUniqueIndexSeek → NodeUniqueIndexSeek | 216057 → 211010 | 1911 | 86.6 → 90.9 |
| `club_qid` | IMPORT_club | si' | NodeByLabelScan → NodeUniqueIndexSeek | 3116 → 3 | 1 | 0.9 → 2.7 |
| `evento_id` | IMPORT_evento | si' | NodeByLabelScan → NodeUniqueIndexSeek | 5335018 → 3 | 1 | 1260.2 → 3.1 |
| `zona_nome` | IMPORT_zona | si' | NodeByLabelScan → NodeUniqueIndexSeek | 11 → 2 | 1 | 0.5 → 1.4 |

## Solo indici LOOKUP predefiniti → tutti i vincoli e gli indici

| OP | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- |
| OP1 | NodeByLabelScan → NodeUniqueIndexSeek | 1898 → 379 | 2 | 4.7 → 3.8 |
| OP2 | NodeByLabelScan → NodeUniqueIndexSeek | 221395 → 211010 | 1911 | 91.2 → 90.9 |
| OP3 | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 84780 → 15030 | 8 | 27.6 → 9.2 |
| OP4 | NodeByLabelScan → NodeIndexSeekByRange | 6367558 → 1212534 | 5 | 2556.1 → 266.6 |
| OP5 | NodeByLabelScan → NodeUniqueIndexSeek(Locking) | 2077 → 499 | 1 | 4.6 → 3.3 |
| OP7 | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeByLabelScan | 266529 → 194355 | 2 | 63.4 → 44.8 |
| OP8 | NodeByLabelScan → NodeIndexSeek | 5496 → 158 | 1 | 3.3 → 1.2 |
| OP9 | NodeByLabelScan → NodeUniqueIndexSeek | 9216 → 8515 | 19 | 6.0 → 5.8 |
| OP10 | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeIndexSeek | 237891 → 8086 | 2 | 76.0 → 5.0 |

## Indice scartato

OP9, senza → con `giocatore_nazionalita` (usato: no):

| Operatore | db hits | righe | ms |
| --- | --- | --- | --- |
| NodeUniqueIndexSeek → NodeUniqueIndexSeek | 8515 → 8515 | 19 | 4.8 → 5.2 |

## Supernodi

| Label | Nodi | Grado medio | Grado massimo | Nodo |
| --- | --- | --- | --- | --- |
| Giocatore | 1335 | 2029.8 | 11451 | Jorge Luiz Frello Filho |
| Partita | 760 | 3553.9 | 4647 | 3879786 |
| Zona | 5 | 935.6 | 1002 | Costruzione |
| Club | 1557 | 8.5 | 232 | Genoa |
| Nazionale | 351 | 9.9 | 171 | Nazionale Under-21 di calcio dell'Italia |
| Allenatore | 64 | 84.2 | 169 | Claudio Ranieri |
| Evento | 2667508 | 3.9 | 27 | 2958666c-adf1-455b-aff7-127f2d9dfe57 |

Allenatori con piu' giocatori (`ALLENATO_DA`):

| Allenatore | Giocatori |
| --- | --- |
| José Mario Felix dos Santos Mourinho | 107 |
| Claudio Ranieri | 103 |
| Rafael Benítez Maudes | 97 |
| Stefano Pioli | 97 |
| Maurizio Sarri | 96 |
