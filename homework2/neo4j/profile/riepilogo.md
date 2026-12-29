Tempi in ms. Mediana di 100 esecuzioni consecutive, dopo 100 a vuoto.

## Effetto del singolo indice (tutti gli altri presenti)

| Indice | OP | Usato | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- | --- | --- |
| `partita_id` | OP1 | si' | NodeByLabelScan → NodeUniqueIndexSeek | 1905 → 386 | 2 | 1.1 → 0.8 |
| `partita_id` | OP5 | si' | NodeUniqueIndexSeek(Locking) → NodeUniqueIndexSeek(Locking) | 265 → 246 | 1 | 1.3 → 1.6 |
| `nazionale_qid` | OP3 | si' | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 15777 → 15374 | 8 | 4.6 → 4.6 |
| `nazionale_qid` | OP9 | si' | NodeByLabelScan → NodeUniqueIndexSeek | 26688 → 25999 | 19 | 5.7 → 5.7 |
| `giocatore_nome` | OP8 | si' | NodeByLabelScan → NodeIndexSeek | 5488 → 150 | 1 | 1.1 → 0.5 |
| `giocatore_nome` | OP10 | si' | NodeByLabelScan → NodeIndexSeek | 2757 → 90 | 10 | 0.9 → 0.6 |
| `giocatore_nome` | OP11 | si' | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek, NodeIndexSeek | 197345 → 8082 | 2 | 34.2 → 2.1 |
| `presenza_naz_eta` | OP3 | si' | NodeByLabelScan, NodeUniqueIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 83961 → 15374 | 8 | 17.4 → 4.6 |
| `presenza_naz_eta` | OP7 | si' | NodeByLabelScan → DirectedRelationshipIndexSeek | 109069 → 37660 | 2 | 22.3 → 8.5 |
| `presenza_naz_eta` | OP11 | si' | NodeByLabelScan, NodeIndexSeek → DirectedRelationshipIndexSeek, NodeIndexSeek | 48388 → 8082 | 2 | 7.7 → 2.1 |
| `giocatore_id` | OP5 | si' | NodeUniqueIndexSeek(Locking) → NodeUniqueIndexSeek(Locking) | 289 → 246 | 1 | 1.3 → 1.6 |
| `giocatore_id` | IMPORT_giocatore | si' | NodeByLabelScan → NodeUniqueIndexSeek | 2672 → 3 | 1 | 0.6 → 0.4 |
| `allenatore_id` | IMPORT_allenatore | si' | NodeByLabelScan → NodeUniqueIndexSeek | 130 → 3 | 1 | 0.4 → 0.4 |
| `club_qid` | IMPORT_club | si' | NodeByLabelScan → NodeUniqueIndexSeek | 2952 → 3 | 1 | 0.7 → 0.3 |
| `tiro_id` | IMPORT_tiro | si' | NodeByLabelScan → NodeUniqueIndexSeek | 39388 → 3 | 1 | 6.6 → 0.3 |
| `passaggio_id` | IMPORT_passaggio | si' | NodeByLabelScan → NodeUniqueIndexSeek | 118375 → 2 | 1 | 19.6 → 0.3 |
| `zona_nome` | IMPORT_zona | si' | NodeByLabelScan → NodeUniqueIndexSeek | 11 → 2 | 1 | 0.3 → 0.4 |

## Solo indici LOOKUP predefiniti → tutti i vincoli e gli indici

| OP | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- |
| OP1 | NodeByLabelScan → NodeUniqueIndexSeek | 1905 → 386 | 2 | 1.0 → 0.8 |
| OP3 | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 84364 → 15374 | 8 | 16.9 → 4.6 |
| OP5 | NodeByLabelScan → NodeUniqueIndexSeek(Locking) | 1809 → 246 | 1 | 1.7 → 1.6 |
| OP7 | NodeByLabelScan → DirectedRelationshipIndexSeek | 109069 → 37660 | 2 | 23.4 → 8.5 |
| OP8 | NodeByLabelScan → NodeIndexSeek | 5488 → 150 | 1 | 1.1 → 0.5 |
| OP9 | NodeByLabelScan → NodeUniqueIndexSeek | 26688 → 25999 | 19 | 5.6 → 5.7 |
| OP10 | NodeByLabelScan → NodeIndexSeek | 2757 → 90 | 10 | 0.9 → 0.6 |
| OP11 | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeIndexSeek | 237651 → 8082 | 2 | 40.9 → 2.1 |

## Indice scartato

OP9, senza → con `giocatore_nazionalita` (usato: no):

| Operatore | db hits | righe | ms |
| --- | --- | --- | --- |
| NodeUniqueIndexSeek → NodeUniqueIndexSeek | 25999 → 25999 | 19 | 5.6 → 5.6 |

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
