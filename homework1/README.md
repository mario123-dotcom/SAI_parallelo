# SAI_Giovani_promesse – I giovani italiani dieci anni dopo

Guida per configurare l'ambiente ed eseguire tutti gli script, da zero e nell'ordine giusto. I comandi si lanciano da questa cartella, quella che contiene `import/`, `schema/`, `indexes/`, `crud/` e `queries/`.

## 1. Requisiti

- Python 3.10 o successivo. I comandi sono per Linux; per Windows vedere la sezione 2.1.
- MongoDB con supporto alle funzionalita' 8.0 (misure consegnate: 9.0.9) e `mongosh`.
- Circa 6 GB liberi: 2,3 GB di dati grezzi, 1,8 GB di dati trasformati, il resto per il database.

## 2. Configurazione (una volta sola)

**Ambiente Python.** Gli script 01–04 usano solo la libreria standard; dal 05 in poi serve `pymongo`.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pymongo
```

**MongoDB come replica set.** OP5 (`crud/01_carica_partita.py`) ricarica una partita e richiama OP6 nella stessa transazione; anche OP6 autonomo usa una transazione. MongoDB ammette queste transazioni su un replica set. Basta un replica set con un solo nodo: in `/etc/mongod.conf` sostituire `#replication:` con

```yaml
replication:
  replSetName: dmsLocal
```

poi avviare il server e inizializzare il replica set:

```bash
sudo systemctl restart mongod
mongosh --quiet --eval 'rs.initiate({_id: "dmsLocal", members: [{_id: 0, host: "localhost:27017"}]})'
mongosh --quiet --eval 'db.hello().isWritablePrimary'    # deve stampare true
```

Tutti gli script si collegano a `mongodb://localhost:27017` e al database `dms_giovani`; si possono cambiare con `--uri` e `--db`.

### 2.1 Windows (PowerShell)

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install pymongo
```

In `mongod.cfg` (di solito `C:\Program Files\MongoDB\Server\<versione>\bin\`) aggiungere la stessa sezione `replication` indicata sopra, poi da PowerShell come amministratore:

```powershell
Restart-Service MongoDB
mongosh --quiet --eval "rs.initiate({_id: 'dmsLocal', members: [{_id: 0, host: 'localhost:27017'}]})"
mongosh --quiet --eval "db.hello().isWritablePrimary"
```

Nei passi successivi scrivere `python -X utf8` al posto di `python3`, ad esempio `python -X utf8 crud/02_letture.py`.

## 3. Esecuzione

### 3.1 Dati grezzi

I dati StatsBomb (2,3 GB) non sono nel repository, che contiene solo il manifest. Lo script 01 scarica i file mancanti dal commit fissato nel manifest e controlla che ogni file abbia lo SHA-256 registrato:

```bash
python3 import/01_download_statsbomb.py
```

Lo snapshot Wikidata è incluso: `import/02_download_wikidata.py --contact <email>` serve solo per acquisirne uno nuovo, e in quel caso i risultati possono cambiare.

### 3.2 Preprocessing

```bash
python3 import/03_match_wikidata.py    # abbinamento StatsBomb–Wikidata, report in import/data/processed/
python3 import/04_transform.py         # le sei collezioni in import/data/processed/mongo/*.jsonl
```

04 termina con un errore se trova ID duplicati (partite, eventi, coppie partita–giocatore); il dettaglio è in `import/data/processed/mongo/transform_report.json`.

### 3.3 Import, validazione, indici

```bash
python3 import/05_load_mongodb.py           # crea le collezioni con i validatori e importa
python3 schema/test_rifiutati.py            # prove positive/negative dei validatori in database temporaneo
python3 schema/verifica_validatori.py      # compatibilita' dei documenti esistenti con validators.json (sola lettura)
python3 schema/test_integrita_referenziale.py # audit in sola lettura dei riferimenti e dei dati derivati
python3 indexes/01_indici_con_explain.py    # explain prima/dopo ogni indice
```

`indexes/01_indici_con_explain.py` elimina e ricrea gli indici secondari e, per misurare le scritture di OP5, cancella e reinserisce gli eventi di una partita: va eseguito sul database appena importato, non durante una dimostrazione. Se viene interrotto da un errore o da Ctrl+C rimette gli eventi mancanti; dopo un arresto forzato basta reimportare con `import/05_load_mongodb.py`.

05 **cancella e ricrea** le collezioni (tutte, salvo `--only`). Gli indici vanno misurati subito dopo l'import, prima dei CRUD, che modificano i dati.

`schema/test_rifiutati.py` crea per default un database temporaneo con i validatori del repository e lo elimina al termine: verifica sia documenti validi sia documenti da rifiutare con codice 121. L'opzione `--db <copia>` permette di verificare quelli gia' installati in una copia di prova. `schema/verifica_validatori.py` controlla invece tutti i documenti del database esistente con `$nor` e `$jsonSchema`, senza cambiare i suoi validatori; salva `schema/verifica_validatori_output.json`. I nuovi validatori sono applicati alle collezioni all'import con lo script 05 oppure, su una base gia' popolata, con `schema/applica_validatori.py --applica`. Quest'ultimo verifica nuovamente la compatibilita', salva il backup delle configurazioni precedenti e usa `collMod` con `strict`/`error`; verifica UUID delle collezioni, definizioni degli indici e conteggi da metadati prima e dopo. Va eseguito senza scritture concorrenti; in caso di errore tenta il ripristino delle configurazioni gia' toccate. Il report e' in `schema/applica_validatori_output.json`.

L'audit di integrita' referenziale (`schema/test_integrita_referenziale.py`) legge tutte le collezioni senza modificarle. Produce `schema/test_integrita_referenziale_output.json`, distinguendo i riferimenti orfani a eventi rifiutati e gia' documentati da quelli inattesi; verifica anche le presenze e i totali stagionali rispetto alle formazioni. Va eseguito senza scritture concorrenti; gli eventi sono letti in streaming, ma l'insieme dei loro ID richiede memoria aggiuntiva. L'exit code e' 0 se non emergono anomalie inattese, 1 se ne emergono, 2 se l'audit non e' conclusivo. Puo' essere ripetuto dopo i CRUD.

### 3.4 CRUD

```bash
python3 crud/01_carica_partita.py      # OP5 + OP6: ricarica atomica di una partita, allenatori compresi (replica set)
python3 crud/02_letture.py             # OP1, OP2, OP4: solo letture
python3 crud/03_correzioni_array.py    # $pull/$push su array annidati, delete con controllo dei riferimenti (transazioni)
python3 crud/03_correzioni_array.py --demo  # la cancellazione di Marquez, su un database temporaneo
python3 crud/04_upsert_giocatore.py    # OP6 autonomo: verifica/ripete la sincronizzazione (facoltativo dopo OP5)
python3 crud/05_coerenza_nomi.py       # riallinea le copie di un nome
```

OP5 comprende la sincronizzazione dei giocatori presenti nella vecchia e nella nuova formazione. Poi usa `players.name` come nome canonico per formazioni, presenze e riferimenti agli eventi (anche destinatari, sostituzioni, tattiche e freeze frame). OP6 autonomo applica lo stesso criterio prima di rigenerare le presenze. Infine crea gli allenatori mancanti in `coaches` e ricalcola le loro squadre, senza toccare i profili esistenti. Il commit include tutte e sei le collezioni: se una scrittura fallisce, nessuna di queste modifiche viene confermata.

**Stato dei dati.** L'import esclude già Rafael Márquez dagli allenatori: sul database appena importato la prima correzione di `crud/03` trova 0 documenti da modificare, e `--demo` la mostra su un database temporaneo in cui l'errore è reintrodotto. La seconda correzione (Giovanni Bosi, voce Palermo spostata in `coaching_career`) modifica invece il database: dopo i CRUD è l'unica differenza di contenuto rispetto all'import.

Per la simulazione di un giocatore nuovo in OP6: `python3 crud/04_upsert_giocatore.py --demo`. Lo script crea artificialmente uno stato incoerente in un database temporaneo, eliminato alla fine; il database principale viene solo letto.

Il test di integrazione `python3 crud/test_coerenza_op5_op6.py` usa i validatori reali e dati sintetici in un database temporaneo eliminato al termine. Non richiede i dati grezzi. Verifica inserimento, rimozioni dalla formazione, idempotenza, eta' e nomi coerenti, data di nascita immutabile e rollback dopo un errore di validazione, oltre a OP6 autonomo.

### 3.5 Query e aggregation

```bash
python3 -X utf8 queries/01_query_e_aggregation.py    # Q1–Q4 e A1–A6
```

Q4 seleziona prima gli ID da `appearances` con minuti positivi in Serie A, poi filtra la nascita geografica.

Con `--solo-coorte` si rigenerano soltanto Q1, Q2, la selezione della coorte comune (`Q2_coorte`) e A3, con i rispettivi explain. Q1 filtra i giocatori per campionato; Q2 e A3 condividono la stessa coorte di giovani effettivamente impiegati e distinguono gli ingressi in nazionale maggiore documentati dopo la stagione dalle voci anteriori, incomplete o assenti.

### 3.6 Campioni

```bash
python3 import/05_load_mongodb.py --solo-campioni    # sample/ dal database finale, senza reimportare
```

Tutti gli script si possono rilanciare: 05 (senza opzioni) riparte da zero, gli altri sono idempotenti.

## 4. Risultato atteso

Dopo l'esecuzione completa il database `dms_giovani` contiene:

| Collezione | Documenti |
|------------|----------:|
| `events` | 2.667.508 (4 eventi fuori dal campo rifiutati dal validatore) |
| `matches` | 760 |
| `appearances` | 30.428 |
| `players` | 1.335 |
| `teams` | 40 |
| `coaches` | 64 |

Dati 1,87 GB, 0,46 GB su disco.

## 5. Dove sono i risultati

| Cartella | Contenuto |
|----------|-----------|
| `import/` | script di download, abbinamento, trasformazione e import; `data/raw/` dati grezzi (mai modificati), `data/processed/` dati trasformati e report, `data/manual/` correzioni manuali dell'abbinamento con motivazione |
| `schema/` | validatori `$jsonSchema` (`validators.json`), scarti all'import, prove positive e negative, verifica di compatibilita' sui documenti esistenti, aggiornamento con `collMod` e backup, audit di integrita' referenziale e relativi output; dettagli in `schema/VERIFICHE.md` |
| `indexes/` | creazione degli indici con le misure |
| `explain/` | stats() completi dopo l'import e dopo gli indici, explain completi prima/dopo ogni indice, `riepilogo_indici.json` (mediane dei tempi e misure aggiuntive); explain delle query in `explain/queries/` |
| `crud/` | operazioni CRUD |
| `queries/` | query e pipeline, aree geografiche (`aree_italia.geojson`); risultati in `queries/risultati/`, commento e tabelle in `queries/RISULTATI.md` |
| `sample/` | campioni fino a 1000 documenti per collezione |

## 6. Fonti e preparazione dei dati

- **StatsBomb Open Data** (https://github.com/statsbomb/open-data): uso secondo il contratto d'uso StatsBomb, con citazione della fonte e logo (`statsbomb-logo.png`, dal repository ufficiale). Acquisizione del 23/11/2026, commit `4b73468` fissato in `import/data/raw/statsbomb/manifest.json`; 760 partite, 1.523 file, 2,3 GB.
- **Wikidata** (https://www.wikidata.org): CC0. Endpoint SPARQL, acquisizione del 23/11/2026; le risposte sono salvate senza modifiche, con il testo di ogni query nel file `.rq` accanto (`import/data/raw/wikidata/`).

**Dai dati grezzi al dataset finale**

1. **Integrazione** (`import/03_match_wikidata.py`): i giocatori sono abbinati a Wikidata per nome, età, club e nazionalità; gli allenatori per data di nascita e nome. I casi dubbi sono verificati a mano, con motivazione in `import/data/manual/wikidata_overrides.json`. Abbinati 1.313 giocatori su 1.335 e 64 allenatori su 64.
2. **Trasformazione** (`import/04_transform.py`): calcolo dei minuti giocati e dell'età alla partita (arrotondamento a due decimali vincolato agli anni compiuti al compleanno), semplificazione delle enumerazioni `{id, name}`, scelta del nome prevalente nelle formazioni e propagazione alle copie denormalizzate, generazione delle sei collezioni.
3. **Pulizia e controlli**: nessun duplicato fra partite, eventi e presenze; apostrofi raddoppiati corretti nei nomi; 22 giocatori senza voce Wikidata, con età `null`; un allenatore indicato per errore dalla fonte escluso; 4 eventi fuori dal campo rifiutati dal validatore (`schema/rifiutati_import.json`).

**Dati personali.** Sono usati solo dati già pubblici di calciatori e allenatori professionisti: anagrafica e attività sportiva. Non sono anonimizzati perché l'analisi segue le singole carriere.

## Aggiornamento di età e Q4 su database già importato

La parte intera di `age_at_match` e `events.player.age` deve coincidere con gli anni compiuti alla partita: il valore decimale a due cifre è limitato all'intervallo tra il compleanno compiuto e il successivo. Lo stesso criterio è applicato dal preprocessing e dai CRUD OP5/OP6. Per una base esistente, senza scritture concorrenti:

```bash
python3 schema/correggi_eta.py              # audit, nessuna scrittura
python3 schema/correggi_eta.py --applica    # backup dei valori precedenti e commit atomico
python3 -X utf8 queries/01_query_e_aggregation.py
python3 indexes/01_indici_con_explain.py
```

Queste sezioni servono solo a chi ha un database importato con una versione precedente: seguendo i passi 3.1–3.6 i dati nascono già corretti.

Esito sul database esistente: 101 presenze e 8.569 eventi aggiornati (`schema/correggi_eta_output.json`); verifica successiva su tutte le 30.428 presenze e sugli eventi aggiornati, senza errori (`schema/verifica_correzione_eta_output.json`).

## Coerenza dei nomi dei giocatori

`players.name` è la fonte canonica. Il preprocessing determina il nome prevalente nelle formazioni conservando le varianti originali nel profilo e nei dati grezzi. OP5 e OP6 normalizzano tutte le copie della partita nella stessa transazione; non sovrascrivono il nome canonico di un profilo esistente. Il comando CRUD 05 rimane utile per propagare una correzione manuale.

Per controllare e correggere tutte le copie già caricate, senza scritture concorrenti:

```bash
python3 -X utf8 schema/correggi_nomi.py           # audit, sola lettura
python3 -X utf8 schema/correggi_nomi.py --applica  # backup delle differenze, commit atomico
python3 -X utf8 queries/01_query_e_aggregation.py --solo-nomi
```

Il report `schema/correggi_nomi_output.json` contiene i documenti interessati e i campi prima/dopo; `crud/test_coerenza_op5_op6.py` verifica che la ricarica di una partita con i nomi originali non reintroduca le differenze.

Audit completo: 12.017 documenti riallineati (12.513 campi, 15 giocatori); zero discordanze sui documenti modificati. Gli effetti sui campioni sono stati riallineati conservando gli ID campionati. Le statistiche aggiornate sono in `explain/stats_dopo_nomi.json`.
