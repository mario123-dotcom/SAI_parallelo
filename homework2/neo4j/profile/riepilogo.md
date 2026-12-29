Tempi in ms. Mediana di 100 esecuzioni consecutive, dopo 100 a vuoto.

## Effetto del singolo indice (tutti gli altri presenti)

| Indice | OP | Usato | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- | --- | --- |
| `partita_id` | OP1 | si' | NodeByLabelScan → NodeUniqueIndexSeek | 1905 → 386 | 2 | 1.4 → 1.3 |
| `nazionale_qid` | OP3 | si' | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 15835 → 15432 | 8 | 5.7 → 6.4 |
| `nazionale_qid` | OP9 | si' | NodeByLabelScan → NodeUniqueIndexSeek | 25655 → 24966 | 19 | 8.7 → 8.3 |
| `giocatore_nome` | OP8 | si' | NodeByLabelScan → NodeIndexSeek | 5510 → 172 | 1 | 1.5 → 0.6 |
| `giocatore_nome` | OP10 | si' | NodeByLabelScan → NodeIndexSeek | 2759 → 92 | 10 | 1.0 → 0.8 |
| `giocatore_nome` | OP11 | si' | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek, NodeIndexSeek | 197368 → 8148 | 2 | 40.6 → 2.7 |
| `presenza_naz_eta` | OP3 | si' | NodeByLabelScan, NodeUniqueIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 84019 → 15432 | 8 | 22.6 → 6.4 |
| `presenza_naz_eta` | OP7 | si' | NodeByLabelScan → DirectedRelationshipIndexSeek | 109138 → 37722 | 2 | 27.0 → 10.7 |
| `presenza_naz_eta` | OP11 | si' | NodeByLabelScan, NodeIndexSeek → DirectedRelationshipIndexSeek, NodeIndexSeek | 48454 → 8148 | 2 | 11.8 → 2.7 |
| `giocatore_id` | IMPORT_giocatore | si' | NodeByLabelScan → NodeUniqueIndexSeek | 2672 → 3 | 1 | 1.4 → 0.7 |
| `allenatore_id` | IMPORT_allenatore | si' | NodeByLabelScan → NodeUniqueIndexSeek | 130 → 3 | 1 | 0.5 → 0.8 |
| `club_qid` | IMPORT_club | si' | NodeByLabelScan → NodeUniqueIndexSeek | 2952 → 3 | 1 | 0.7 → 0.5 |
| `tiro_id` | IMPORT_tiro | si' | NodeByLabelScan → NodeUniqueIndexSeek | 39388 → 3 | 1 | 8.2 → 0.5 |
| `passaggio_id` | IMPORT_passaggio | si' | NodeByLabelScan → NodeUniqueIndexSeek | 118375 → 2 | 1 | 23.0 → 0.4 |
| `zona_nome` | IMPORT_zona | si' | NodeByLabelScan → NodeUniqueIndexSeek | 11 → 2 | 1 | 0.7 → 0.5 |

## Solo indici LOOKUP predefiniti → tutti i vincoli e gli indici

| OP | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- |
| OP1 | NodeByLabelScan → NodeUniqueIndexSeek | 1905 → 386 | 2 | 1.5 → 1.3 |
| OP3 | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 84422 → 15432 | 8 | 22.1 → 6.4 |
| OP7 | NodeByLabelScan → DirectedRelationshipIndexSeek | 109138 → 37722 | 2 | 27.0 → 10.7 |
| OP8 | NodeByLabelScan → NodeIndexSeek | 5510 → 172 | 1 | 1.3 → 0.6 |
| OP9 | NodeByLabelScan → NodeUniqueIndexSeek | 25655 → 24966 | 19 | 8.2 → 8.3 |
| OP10 | NodeByLabelScan → NodeIndexSeek | 2759 → 92 | 10 | 1.0 → 0.8 |
| OP11 | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeIndexSeek | 237674 → 8148 | 2 | 48.6 → 2.7 |

## Indice scartato

OP9, senza → con `giocatore_nazionalita` (usato: no):

| Operatore | db hits | righe | ms |
| --- | --- | --- | --- |
| NodeUniqueIndexSeek → NodeUniqueIndexSeek | 24966 → 24966 | 19 | 8.7 → 8.2 |

## Supernodi

| Label | Nodi | Grado medio | Grado massimo | Nodo |
| --- | --- | --- | --- | --- |
| Zona | 5 | 936.4 | 1002 | Costruzione |
| Giocatore | 1335 | 98.3 | 570 | Marek Hamšík |
| Club | 1475 | 8.5 | 228 | Genoa |
| Nazionale | 345 | 9.8 | 164 | Nazionale Under-21 di calcio dell'Italia |
| Allenatore | 64 | 47.0 | 108 | José Mario Felix dos Santos Mourinho |
| Partita | 760 | 42.0 | 49 | 3879537 |
| Passaggio | 59187 | 2.8 | 5 | 23d5f015-80fc-47d9-9a5d-f94705ba8eb0 |
| Tiro | 19693 | 1.8 | 2 | 00019fe2-3293-4936-9af6-ee6809f64abf |

Allenatori con piu' giocatori (`ALLENATO_DA`):

| Allenatore | Giocatori |
| --- | --- |
| José Mario Felix dos Santos Mourinho | 107 |
| Claudio Ranieri | 103 |
| Rafael Benítez Maudes | 97 |
| Stefano Pioli | 97 |
| Maurizio Sarri | 96 |
