Mediane di 20 esecuzioni.

## Effetto del singolo indice (tutti gli altri presenti)

| Indice | OP | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- | --- |
| `partita_id` | OP1 | NodeByLabelScan → NodeUniqueIndexSeek | 1905 → 386 | 2 | 1.6 → 1.7 |
| `nazionale_qid` | OP3 | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 14794 → 14434 | 8 | 5.7 → 5.5 |
| `club_qid` | OP10 | NodeByLabelScan → NodeUniqueIndexSeek | 11649 → 1933 | 10 | 2.7 → 1.6 |
| `giocatore_nome` | OP7 | NodeByLabelScan → NodeIndexSeek | 8504 → 3166 | 1 | 1.8 → 1.2 |
| `giocatore_nome` | OP8 | NodeByLabelScan → NodeIndexSeek | 5524 → 186 | 1 | 1.5 → 1.2 |
| `presenza_naz_eta` | OP3 | NodeByLabelScan, NodeUniqueIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 84723 → 14434 | 8 | 19.9 → 5.5 |
| `presenza_naz_eta` | OP9 | NodeByLabelScan → DirectedRelationshipIndexSeek | 178983 → 138340 | 5 | 23.3 → 16.1 |
| `giocatore_id` | IMPORT_giocatore | NodeByLabelScan → NodeUniqueIndexSeek | 2672 → 3 | 1 | 2.3 → 0.9 |
| `allenatore_id` | IMPORT_allenatore | NodeByLabelScan → NodeUniqueIndexSeek | 130 → 3 | 1 | 1.5 → 0.8 |

## Solo indici LOOKUP predefiniti → tutti i vincoli e gli indici

| OP | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- |
| OP1 | NodeByLabelScan → NodeUniqueIndexSeek | 1905 → 386 | 2 | 1.9 → 1.7 |
| OP3 | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 85083 → 14434 | 8 | 20.2 → 5.5 |
| OP7 | NodeByLabelScan → NodeIndexSeek | 8504 → 3166 | 1 | 1.7 → 1.2 |
| OP8 | NodeByLabelScan → NodeIndexSeek | 5524 → 186 | 1 | 1.8 → 1.2 |
| OP9 | NodeByLabelScan → DirectedRelationshipIndexSeek | 178862 → 138340 | 5 | 24.0 → 16.1 |
| OP10 | NodeByLabelScan → NodeUniqueIndexSeek | 11649 → 1933 | 10 | 2.7 → 1.6 |
| OP11 | NodeByLabelScan → NodeByLabelScan | 21218 → 21218 | 2 | 4.6 → 4.3 |

## Indice scartato

OP10 con QID e nome del club, senza → con `club_nome`:

| Operatore | db hits | righe | ms |
| --- | --- | --- | --- |
| NodeUniqueIndexSeek → NodeUniqueIndexSeek | 1934 → 1934 | 10 | 1.7 → 2.3 |

## Supernodi

| Label | Nodi | Grado medio | Grado massimo | Nodo |
| --- | --- | --- | --- | --- |
| Club | 1483 | 8.5 | 228 | Genoa |
| Nazionale | 337 | 9.9 | 164 | Nazionale Under-21 di calcio dell'Italia |
| Giocatore | 1335 | 66.5 | 142 | Marco Borriello |
| Partita | 760 | 42.0 | 49 | 3879537 |
| Allenatore | 64 | 1.1 | 3 | Francesco Guidolin |
