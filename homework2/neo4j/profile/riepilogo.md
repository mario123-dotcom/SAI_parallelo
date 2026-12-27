Mediane di 20 esecuzioni.

## Effetto del singolo indice (tutti gli altri presenti)

| Indice | OP | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- | --- |
| `partita_id` | OP1 | NodeByLabelScan → NodeUniqueIndexSeek | 1905 → 386 | 2 | 1.8 → 1.9 |
| `nazionale_qid` | OP3 | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 14794 → 14434 | 8 | 5.2 → 6.8 |
| `club_qid` | OP10 | NodeByLabelScan → NodeUniqueIndexSeek | 11649 → 1933 | 10 | 3.6 → 1.6 |
| `giocatore_nome` | OP7 | NodeByLabelScan → NodeIndexSeek | 8315 → 2977 | 1 | 2.7 → 1.4 |
| `giocatore_nome` | OP8 | NodeByLabelScan → NodeIndexSeek | 5749 → 411 | 1 | 1.6 → 1.8 |
| `presenza_naz_eta` | OP3 | NodeByLabelScan, NodeUniqueIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 84725 → 14434 | 8 | 20.7 → 6.8 |
| `presenza_naz_eta` | OP9 | NodeByLabelScan → DirectedRelationshipIndexSeek | 179051 → 138420 | 5 | 23.6 → 16.6 |
| `giocatore_id` | IMPORT_giocatore | NodeByLabelScan → NodeUniqueIndexSeek | 2672 → 3 | 1 | 2.6 → 1.0 |
| `allenatore_id` | IMPORT_allenatore | NodeByLabelScan → NodeUniqueIndexSeek | 130 → 3 | 1 | 1.4 → 1.0 |

## Solo indici LOOKUP predefiniti → tutti i vincoli e gli indici

| OP | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- |
| OP1 | NodeByLabelScan → NodeUniqueIndexSeek | 1905 → 386 | 2 | 2.1 → 1.9 |
| OP3 | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 85085 → 14434 | 8 | 21.7 → 6.8 |
| OP7 | NodeByLabelScan → NodeIndexSeek | 8315 → 2977 | 1 | 2.2 → 1.4 |
| OP8 | NodeByLabelScan → NodeIndexSeek | 5749 → 411 | 1 | 2.2 → 1.8 |
| OP9 | NodeByLabelScan → DirectedRelationshipIndexSeek | 178930 → 138420 | 5 | 24.1 → 16.6 |
| OP10 | NodeByLabelScan → NodeUniqueIndexSeek | 11649 → 1933 | 10 | 2.7 → 1.6 |
| OP11 | NodeByLabelScan → NodeByLabelScan | 21218 → 21218 | 2 | 6.2 → 4.9 |

## Indice scartato

OP10 con QID e nome del club, senza → con `club_nome`:

| Operatore | db hits | righe | ms |
| --- | --- | --- | --- |
| NodeUniqueIndexSeek → NodeUniqueIndexSeek | 1934 → 1934 | 10 | 1.6 → 1.6 |

## Supernodi

| Label | Nodi | Grado medio | Grado massimo | Nodo |
| --- | --- | --- | --- | --- |
| Club | 1483 | 8.5 | 228 | Genoa |
| Nazionale | 337 | 9.9 | 164 | Nazionale Under-21 di calcio dell'Italia |
| Giocatore | 1335 | 66.5 | 142 | Marco Borriello |
| Partita | 760 | 42.0 | 49 | 3879537 |
| Allenatore | 64 | 1.1 | 3 | Francesco Guidolin |
