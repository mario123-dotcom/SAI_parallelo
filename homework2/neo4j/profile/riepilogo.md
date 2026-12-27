Mediane di 20 esecuzioni.

## Effetto del singolo indice (tutti gli altri presenti)

| Indice | OP | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- | --- |
| `partita_id` | OP1 | NodeByLabelScan → NodeUniqueIndexSeek | 1972 → 453 | 2 | 8.8 → 12.3 |
| `nazionale_qid` | OP3 | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 21474 → 20016 | 8 | 41.4 → 62.7 |
| `club_qid` | OP10 | NodeByLabelScan → NodeUniqueIndexSeek | 6285 → 3328 | 10 | 11.7 → 11.5 |
| `giocatore_nome` | OP7 | NodeByLabelScan → MultiNodeIndexSeek | 7943 → 2601 | 1 | 9.8 → 7.6 |
| `giocatore_nome` | OP8 | NodeByLabelScan → MultiNodeIndexSeek | 5926 → 588 | 1 | 9.3 → 5.5 |
| `presenza_naz_eta` | OP3 | NodeByLabelScan, NodeUniqueIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 81114 → 20016 | 8 | 47.8 → 62.7 |
| `presenza_naz_eta` | OP9 | NodeByLabelScan → DirectedRelationshipIndexSeek | 112898 → 77971 | 5 | 82.4 → 82.1 |
| `giocatore_id` | IMPORT_giocatore | NodeByLabelScan → NodeUniqueIndexSeek | 2672 → 3 | 1 | 6.5 → 5.7 |
| `allenatore_id` | IMPORT_allenatore | NodeByLabelScan → NodeUniqueIndexSeek | 130 → 3 | 1 | 7.0 → 6.3 |

## Solo indici LOOKUP predefiniti → tutti i vincoli e gli indici

| OP | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- |
| OP1 | NodeByLabelScan → NodeUniqueIndexSeek | 1972 → 453 | 2 | 10.9 → 12.3 |
| OP3 | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 82572 → 20016 | 8 | 73.6 → 62.7 |
| OP7 | NodeByLabelScan → MultiNodeIndexSeek | 7943 → 2601 | 1 | 12.4 → 7.6 |
| OP8 | NodeByLabelScan → MultiNodeIndexSeek | 5926 → 588 | 1 | 9.9 → 5.5 |
| OP9 | NodeByLabelScan → DirectedRelationshipIndexSeek | 112956 → 77971 | 5 | 67.1 → 82.1 |
| OP10 | NodeByLabelScan → NodeUniqueIndexSeek | 6285 → 3328 | 10 | 10.4 → 11.5 |

## Indice scartato

OP10 con QID e nome del club, senza → con `club_nome`:

| Operatore | db hits | righe | ms |
| --- | --- | --- | --- |
| NodeUniqueIndexSeek → NodeUniqueIndexSeek | 3332 → 3332 | 10 | 8.9 → 9.5 |

## Supernodi

| Label | Nodi | Grado medio | Grado massimo | Nodo |
| --- | --- | --- | --- | --- |
| Club | 1483 | 8.5 | 228 | Genoa |
| Nazionale | 337 | 9.9 | 164 | Nazionale Under-21 di calcio dell'Italia |
| Giocatore | 1335 | 66.5 | 142 | Marco Borriello |
| Partita | 760 | 42.0 | 49 | 3879537 |
| Allenatore | 64 | 1.1 | 3 | Francesco Guidolin |
