Tempi in ms. Mediana di 100 esecuzioni consecutive, dopo 100 a vuoto.

## Effetto del singolo indice (tutti gli altri presenti)

| Indice | OP | Usato | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- | --- | --- |
| `partita_id` | OP1 | si' | NodeByLabelScan → NodeUniqueIndexSeek | 1905 → 386 | 2 | 1.6 → 2.2 |
| `nazionale_qid` | OP3 | si' | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 15777 → 15374 | 8 | 6.5 → 6.7 |
| `nazionale_qid` | OP9 | si' | NodeByLabelScan → NodeUniqueIndexSeek | 26688 → 25999 | 19 | 8.0 → 8.1 |
| `giocatore_nome` | OP8 | si' | NodeByLabelScan → NodeIndexSeek | 5488 → 150 | 1 | 1.7 → 1.0 |
| `giocatore_nome` | OP10 | si' | NodeByLabelScan → NodeIndexSeek | 2757 → 90 | 10 | 1.5 → 1.2 |
| `giocatore_nome` | OP11 | si' | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek, NodeIndexSeek | 197345 → 8082 | 2 | 46.7 → 3.7 |
| `presenza_naz_eta` | OP3 | si' | NodeByLabelScan, NodeUniqueIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 83961 → 15374 | 8 | 22.7 → 6.7 |
| `presenza_naz_eta` | OP7 | si' | NodeByLabelScan → DirectedRelationshipIndexSeek | 109069 → 37660 | 2 | 28.1 → 11.2 |
| `presenza_naz_eta` | OP11 | si' | NodeByLabelScan, NodeIndexSeek → DirectedRelationshipIndexSeek, NodeIndexSeek | 48388 → 8082 | 2 | 10.3 → 3.7 |
| `giocatore_id` | IMPORT_giocatore | si' | NodeByLabelScan → NodeUniqueIndexSeek | 2672 → 3 | 1 | 0.9 → 0.8 |
| `allenatore_id` | IMPORT_allenatore | si' | NodeByLabelScan → NodeUniqueIndexSeek | 130 → 3 | 1 | 0.7 → 0.8 |
| `club_qid` | IMPORT_club | si' | NodeByLabelScan → NodeUniqueIndexSeek | 2952 → 3 | 1 | 1.1 → 0.7 |
| `tiro_id` | IMPORT_tiro | si' | NodeByLabelScan → NodeUniqueIndexSeek | 39388 → 3 | 1 | 8.5 → 0.8 |
| `passaggio_id` | IMPORT_passaggio | si' | NodeByLabelScan → NodeUniqueIndexSeek | 118375 → 2 | 1 | 25.0 → 0.7 |
| `zona_nome` | IMPORT_zona | si' | NodeByLabelScan → NodeUniqueIndexSeek | 11 → 2 | 1 | 0.5 → 0.6 |

## Solo indici LOOKUP predefiniti → tutti i vincoli e gli indici

| OP | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- |
| OP1 | NodeByLabelScan → NodeUniqueIndexSeek | 1905 → 386 | 2 | 3.6 → 2.2 |
| OP3 | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 84364 → 15374 | 8 | 24.4 → 6.7 |
| OP7 | NodeByLabelScan → DirectedRelationshipIndexSeek | 109069 → 37660 | 2 | 29.6 → 11.2 |
| OP8 | NodeByLabelScan → NodeIndexSeek | 5488 → 150 | 1 | 2.4 → 1.0 |
| OP9 | NodeByLabelScan → NodeUniqueIndexSeek | 26688 → 25999 | 19 | 8.7 → 8.1 |
| OP10 | NodeByLabelScan → NodeIndexSeek | 2757 → 90 | 10 | 2.0 → 1.2 |
| OP11 | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeIndexSeek | 237651 → 8082 | 2 | 55.3 → 3.7 |

## Indice scartato

OP9, senza → con `giocatore_nazionalita` (usato: no):

| Operatore | db hits | righe | ms |
| --- | --- | --- | --- |
| NodeUniqueIndexSeek → NodeUniqueIndexSeek | 25999 → 25999 | 19 | 7.2 → 7.3 |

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
