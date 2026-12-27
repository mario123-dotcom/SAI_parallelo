Mediane di 20 esecuzioni.

## Effetto del singolo indice (tutti gli altri presenti)

| Indice | OP | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- | --- |
| `partita_id` | OP1 | NodeByLabelScan → NodeUniqueIndexSeek | 1905 → 386 | 2 | 1.6 → 1.4 |
| `nazionale_qid` | OP3 | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 15759 → 15374 | 8 | 5.8 → 7.3 |
| `club_qid` | OP10 | NodeByLabelScan → NodeUniqueIndexSeek | 11649 → 1933 | 10 | 2.5 → 1.4 |
| `giocatore_nome` | OP7 | NodeByLabelScan → NodeIndexSeek | 8504 → 3166 | 1 | 1.6 → 1.0 |
| `giocatore_nome` | OP8 | NodeByLabelScan → NodeIndexSeek | 5524 → 186 | 1 | 1.7 → 1.0 |
| `presenza_naz_eta` | OP3 | NodeByLabelScan, NodeUniqueIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 83961 → 15374 | 8 | 21.7 → 7.3 |
| `presenza_naz_eta` | OP9 | NodeByLabelScan → DirectedRelationshipIndexSeek | 189909 → 149387 | 5 | 27.5 → 16.9 |
| `giocatore_id` | IMPORT_giocatore | NodeByLabelScan → NodeUniqueIndexSeek | 2672 → 3 | 1 | 2.1 → 0.8 |
| `allenatore_id` | IMPORT_allenatore | NodeByLabelScan → NodeUniqueIndexSeek | 130 → 3 | 1 | 1.4 → 0.8 |

## Solo indici LOOKUP predefiniti → tutti i vincoli e gli indici

| OP | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- |
| OP1 | NodeByLabelScan → NodeUniqueIndexSeek | 1905 → 386 | 2 | 1.9 → 1.4 |
| OP3 | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 84346 → 15374 | 8 | 21.9 → 7.3 |
| OP7 | NodeByLabelScan → NodeIndexSeek | 8504 → 3166 | 1 | 1.7 → 1.0 |
| OP8 | NodeByLabelScan → NodeIndexSeek | 5524 → 186 | 1 | 1.6 → 1.0 |
| OP9 | NodeByLabelScan → DirectedRelationshipIndexSeek | 189909 → 149387 | 5 | 26.3 → 16.9 |
| OP10 | NodeByLabelScan → NodeUniqueIndexSeek | 11649 → 1933 | 10 | 2.5 → 1.4 |
| OP11 | NodeByLabelScan → NodeByLabelScan | 21218 → 21218 | 2 | 4.3 → 4.7 |

## Indice scartato

OP10 con QID e nome del club, senza → con `club_nome`:

| Operatore | db hits | righe | ms |
| --- | --- | --- | --- |
| NodeUniqueIndexSeek → NodeUniqueIndexSeek | 1934 → 1934 | 10 | 1.4 → 2.6 |

## Supernodi

| Label | Nodi | Grado medio | Grado massimo | Nodo |
| --- | --- | --- | --- | --- |
| Club | 1483 | 8.5 | 228 | Genoa |
| Nazionale | 337 | 9.9 | 164 | Nazionale Under-21 di calcio dell'Italia |
| Giocatore | 1335 | 66.5 | 142 | Marco Borriello |
| Partita | 760 | 42.0 | 49 | 3879537 |
| Allenatore | 64 | 1.1 | 3 | Francesco Guidolin |
