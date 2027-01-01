Tempi in ms. Mediana di 100 esecuzioni consecutive, dopo 100 a vuoto.

## Effetto del singolo indice (tutti gli altri presenti)

| Indice | OP | Usato | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- | --- | --- |
| `partita_id` | OP1 | si' | NodeByLabelScan → NodeUniqueIndexSeek | 1898 → 379 | 2 | 1.2 → 2.4 |
| `partita_id` | OP5 | si' | NodeUniqueIndexSeek(Locking) → NodeUniqueIndexSeek(Locking) | 527 → 499 | 1 | 1.4 → 1.8 |
| `nazionale_qid` | OP3 | si' | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 15433 → 15030 | 8 | 4.4 → 5.7 |
| `nazionale_qid` | OP9 | si' | NodeByLabelScan → NodeUniqueIndexSeek | 9216 → 8515 | 19 | 2.5 → 2.6 |
| `giocatore_nome` | OP8 | si' | NodeByLabelScan → NodeIndexSeek | 5496 → 158 | 1 | 1.6 → 0.7 |
| `giocatore_nome` | OP10 | si' | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek, NodeIndexSeek | 197205 → 8086 | 2 | 42.2 → 2.7 |
| `presenza_naz_eta` | OP3 | si' | NodeByLabelScan, NodeUniqueIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 84377 → 15030 | 8 | 17.9 → 5.7 |
| `presenza_naz_eta` | OP7 | si' | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeByLabelScan | 266529 → 194355 | 2 | 46.4 → 33.2 |
| `presenza_naz_eta` | OP10 | si' | NodeByLabelScan, NodeIndexSeek → DirectedRelationshipIndexSeek, NodeIndexSeek | 48772 → 8086 | 2 | 7.9 → 2.7 |
| `evento_posizione` | OP4 | si' | NodeByLabelScan → NodeIndexSeekByRange | 6367558 → 1212534 | 5 | 1970.9 → 197.6 |
| `giocatore_id` | OP2 | si' | NodeByLabelScan, NodeUniqueIndexSeek → NodeUniqueIndexSeek | 216348 → 211010 | 1911 | 59.3 → 61.5 |
| `giocatore_id` | OP5 | si' | NodeUniqueIndexSeek(Locking) → NodeUniqueIndexSeek(Locking) | 557 → 499 | 1 | 1.4 → 1.8 |
| `giocatore_id` | IMPORT_giocatore | si' | NodeByLabelScan → NodeUniqueIndexSeek | 2672 → 3 | 1 | 0.6 → 0.6 |
| `allenatore_id` | IMPORT_allenatore | si' | NodeByLabelScan → NodeUniqueIndexSeek | 130 → 3 | 1 | 0.3 → 0.6 |
| `club_qid` | OP2 | si' | NodeByLabelScan, NodeUniqueIndexSeek → NodeUniqueIndexSeek | 216057 → 211010 | 1911 | 58.8 → 61.5 |
| `club_qid` | IMPORT_club | si' | NodeByLabelScan → NodeUniqueIndexSeek | 3116 → 3 | 1 | 0.6 → 0.5 |
| `evento_id` | IMPORT_evento | si' | NodeByLabelScan → NodeUniqueIndexSeek | 5335018 → 3 | 1 | 883.6 → 0.5 |
| `zona_nome` | IMPORT_zona | si' | NodeByLabelScan → NodeUniqueIndexSeek | 11 → 2 | 1 | 0.3 → 0.6 |

## Solo indici LOOKUP predefiniti → tutti i vincoli e gli indici

| OP | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- |
| OP1 | NodeByLabelScan → NodeUniqueIndexSeek | 1898 → 379 | 2 | 2.5 → 2.4 |
| OP2 | NodeByLabelScan → NodeUniqueIndexSeek | 221395 → 211010 | 1911 | 63.5 → 61.5 |
| OP3 | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 84780 → 15030 | 8 | 19.2 → 5.7 |
| OP4 | NodeByLabelScan → NodeIndexSeekByRange | 6367558 → 1212534 | 5 | 1939.0 → 197.6 |
| OP5 | NodeByLabelScan → NodeUniqueIndexSeek(Locking) | 2077 → 499 | 1 | 2.8 → 1.8 |
| OP7 | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeByLabelScan | 266529 → 194355 | 2 | 48.0 → 33.2 |
| OP8 | NodeByLabelScan → NodeIndexSeek | 5496 → 158 | 1 | 1.7 → 0.7 |
| OP9 | NodeByLabelScan → NodeUniqueIndexSeek | 9216 → 8515 | 19 | 3.0 → 2.6 |
| OP10 | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeIndexSeek | 237891 → 8086 | 2 | 51.1 → 2.7 |

## Indice scartato

OP9, senza → con `giocatore_nazionalita` (usato: no):

| Operatore | db hits | righe | ms |
| --- | --- | --- | --- |
| NodeUniqueIndexSeek → NodeUniqueIndexSeek | 8515 → 8515 | 19 | 2.4 → 2.4 |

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
