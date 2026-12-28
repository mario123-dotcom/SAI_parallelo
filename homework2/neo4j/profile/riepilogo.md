Tempi: mediane. 100 esecuzioni a vuoto, poi 5 giri: in ogni giro 10 esecuzioni a vuoto e 20 misurate, consecutive (100 misure in tutto).

## Effetto del singolo indice (tutti gli altri presenti)

| Indice | OP | Usato | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- | --- | --- |
| `partita_id` | OP1 | si' | NodeByLabelScan → NodeUniqueIndexSeek | 1905 → 386 | 2 | 1.4 → 1.3 |
| `nazionale_qid` | OP3 | si' | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 15778 → 15375 | 8 | 4.9 → 6.0 |
| `nazionale_qid` | OP9 | si' | NodeByLabelScan → NodeUniqueIndexSeek | 25650 → 24961 | 19 | 7.2 → 7.1 |
| `giocatore_nome` | OP8 | si' | NodeByLabelScan → NodeIndexSeek | 5673 → 335 | 1 | 1.4 → 0.5 |
| `giocatore_nome` | OP10 | si' | NodeByLabelScan → NodeIndexSeek | 2757 → 90 | 10 | 2.0 → 0.8 |
| `giocatore_nome` | OP11 | si' | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek, NodeIndexSeek | 197345 → 8082 | 2 | 37.5 → 2.3 |
| `presenza_naz_eta` | OP3 | si' | NodeByLabelScan, NodeUniqueIndexSeek → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 83962 → 15375 | 8 | 18.0 → 6.0 |
| `presenza_naz_eta` | OP7 | si' | NodeByLabelScan → DirectedRelationshipIndexSeek | 109056 → 37644 | 2 | 22.8 → 9.8 |
| `presenza_naz_eta` | OP11 | si' | NodeByLabelScan, NodeIndexSeek → DirectedRelationshipIndexSeek, NodeIndexSeek | 48388 → 8082 | 2 | 9.3 → 2.3 |
| `giocatore_id` | IMPORT_giocatore | si' | NodeByLabelScan → NodeUniqueIndexSeek | 2672 → 3 | 1 | 1.7 → 0.5 |
| `allenatore_id` | IMPORT_allenatore | si' | NodeByLabelScan → NodeUniqueIndexSeek | 130 → 3 | 1 | 0.5 → 0.4 |
| `club_qid` | IMPORT_club | si' | NodeByLabelScan → NodeUniqueIndexSeek | 2952 → 3 | 1 | 1.9 → 0.4 |
| `tiro_id` | IMPORT_tiro | si' | NodeByLabelScan → NodeUniqueIndexSeek | 39388 → 3 | 1 | 7.2 → 0.4 |
| `passaggio_id` | IMPORT_passaggio | si' | NodeByLabelScan → NodeUniqueIndexSeek | 118375 → 2 | 1 | 21.2 → 0.4 |
| `zona_nome` | IMPORT_zona | si' | NodeByLabelScan → NodeUniqueIndexSeek | 11 → 2 | 1 | 0.5 → 0.4 |

## Solo indici LOOKUP predefiniti → tutti i vincoli e gli indici

| OP | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |
| --- | --- | --- | --- | --- |
| OP1 | NodeByLabelScan → NodeUniqueIndexSeek | 1905 → 386 | 2 | 1.4 → 1.3 |
| OP3 | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeUniqueIndexSeek | 84365 → 15375 | 8 | 17.7 → 6.0 |
| OP7 | NodeByLabelScan → DirectedRelationshipIndexSeek | 109056 → 37644 | 2 | 22.5 → 9.8 |
| OP8 | NodeByLabelScan → NodeIndexSeek | 5673 → 335 | 1 | 1.4 → 0.5 |
| OP9 | NodeByLabelScan → NodeUniqueIndexSeek | 25650 → 24961 | 19 | 7.1 → 7.1 |
| OP10 | NodeByLabelScan → NodeIndexSeek | 2757 → 90 | 10 | 2.0 → 0.8 |
| OP11 | NodeByLabelScan → DirectedRelationshipIndexSeek, NodeIndexSeek | 237651 → 8082 | 2 | 42.9 → 2.3 |

## Indice scartato

OP9, senza → con `giocatore_nazionalita` (usato: no):

| Operatore | db hits | righe | ms |
| --- | --- | --- | --- |
| NodeUniqueIndexSeek → NodeUniqueIndexSeek | 24961 → 24961 | 19 | 7.1 → 7.2 |

## Supernodi

| Label | Nodi | Grado medio | Grado massimo | Nodo |
| --- | --- | --- | --- | --- |
| Zona | 5 | 936.4 | 1002 | Costruzione |
| Giocatore | 1335 | 96.1 | 566 | Marek Hamšík |
| Club | 1475 | 8.5 | 228 | Genoa |
| Nazionale | 345 | 9.8 | 164 | Nazionale Under-21 di calcio dell'Italia |
| Partita | 760 | 42.0 | 49 | 3879537 |
| Passaggio | 59187 | 2.8 | 5 | 23d5f015-80fc-47d9-9a5d-f94705ba8eb0 |
| Allenatore | 64 | 1.1 | 3 | Francesco Guidolin |
| Tiro | 19693 | 1.8 | 2 | 00019fe2-3293-4936-9af6-ee6809f64abf |
