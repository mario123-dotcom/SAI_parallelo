Mediane di 20 esecuzioni.

## Effetto del singolo indice (tutti gli altri presenti)

| Indice | OP | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- | --- |
| `partita_id` | OP1 | NodeByLabelScan → NodeUniqueIndexSeek | 1972 → 453 | 2 | 13.8 → 9.7 |
| `nazionale_qid` | OP3 | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 21474 → 20016 | 8 | 64.7 → 57.3 |
| `club_qid` | OP10 | NodeByLabelScan → NodeUniqueIndexSeek | 11342 → 2196 | 10 | 17.7 → 10.1 |
| `giocatore_nome` | OP7 | NodeByLabelScan → MultiNodeIndexSeek | 7943 → 2601 | 1 | 10.3 → 6.9 |
| `giocatore_nome` | OP8 | NodeByLabelScan → MultiNodeIndexSeek | 5926 → 588 | 1 | 13.3 → 6.9 |
| `presenza_naz_eta` | OP3 | NodeByLabelScan, NodeUniqueIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 81114 → 20016 | 8 | 106.3 → 57.3 |
| `presenza_naz_eta` | OP9 | NodeByLabelScan → DirectedRelationshipIndexSeek | 112898 → 77971 | 5 | 108.7 → 98.5 |
| `giocatore_id` | IMPORT_giocatore | NodeByLabelScan → NodeUniqueIndexSeek | 2672 → 3 | 1 | 7.2 → 7.3 |
| `allenatore_id` | IMPORT_allenatore | NodeByLabelScan → NodeUniqueIndexSeek | 130 → 3 | 1 | 6.2 → 7.0 |

## Solo indici LOOKUP predefiniti → tutti i vincoli e gli indici

| OP | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- |
| OP1 | NodeByLabelScan → NodeUniqueIndexSeek | 1972 → 453 | 2 | 9.8 → 9.7 |
| OP3 | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 82572 → 20016 | 8 | 95.0 → 57.3 |
| OP7 | NodeByLabelScan → MultiNodeIndexSeek | 7943 → 2601 | 1 | 12.1 → 6.9 |
| OP8 | NodeByLabelScan → MultiNodeIndexSeek | 5926 → 588 | 1 | 12.3 → 6.9 |
| OP9 | NodeByLabelScan → DirectedRelationshipIndexSeek | 112956 → 77971 | 5 | 136.2 → 98.5 |
| OP10 | NodeByLabelScan → NodeUniqueIndexSeek | 11342 → 2196 | 10 | 18.5 → 10.1 |
| OP11 | NodeByLabelScan → NodeByLabelScan | 20283 → 20283 | 2 | 32.1 → 49.9 |

## Indice scartato

OP10 con QID e nome del club, senza → con `club_nome`:

| Operatore | db hits | righe | ms |
| --- | --- | --- | --- |
| NodeUniqueIndexSeek → NodeUniqueIndexSeek | 2198 → 2198 | 10 | 9.0 → 12.3 |

## Supernodi

| Label | Nodi | Grado medio | Grado massimo | Nodo |
| --- | --- | --- | --- | --- |
| Club | 1483 | 8.5 | 228 | Genoa |
| Nazionale | 337 | 9.9 | 164 | Nazionale Under-21 di calcio dell'Italia |
| Giocatore | 1335 | 66.5 | 142 | Marco Borriello |
| Partita | 760 | 42.0 | 49 | 3879537 |
| Allenatore | 64 | 1.1 | 3 | Francesco Guidolin |
