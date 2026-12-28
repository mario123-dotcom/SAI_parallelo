# SAI_Giovani_promesse – Homework 2: Neo4j e confronto con MongoDB

Guida per configurare l'ambiente ed eseguire tutti gli script, da zero e nell'ordine giusto. I comandi si lanciano dalla cartella principale del repository, quella che contiene `homework1/` e `homework2/`. Le scelte di modellazione e il commento ai risultati sono in `RELAZIONE_HW2.md`.

## 1. Requisiti

- Python 3.10 o successivo. I comandi sono per Linux; per Windows vedere la sezione 2.1.
- MongoDB e `mongosh` (nel PATH), con il database `dms_giovani` dell'homework 1 già costruito, **compresi gli indici**: seguire `homework1/README.md`, sezioni 2 e 3. Quei comandi si lanciano dentro `homework1/`; alla fine tornare nella cartella principale.
- Neo4j 5.13 o successivo, Community o Enterprise, con un database **vuoto** e dedicato al progetto.

Le misure consegnate sono state prodotte con MongoDB 8.0.38 e Neo4j 2026.11.0 Community su Linux.

## 2. Configurazione (una volta sola)

**Ambiente Python.** Servono i driver `pymongo` e `neo4j`, e `matplotlib` per la figura di OP10.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r homework2/requirements.txt
```

**Neo4j.** Avviare il server. Gli script chiedono la password; per non riscriverla ogni volta si può impostare nella sessione:

```bash
sudo systemctl start neo4j
read -s -p "Password di Neo4j: " NEO4J_PASSWORD && export NEO4J_PASSWORD
```

Gli script si collegano a `mongodb://localhost:27017`, database `dms_giovani`, e a `neo4j://127.0.0.1:7687`, utente e database `neo4j`. Per Neo4j si possono cambiare con `--neo4j`, `--utente` e `--database`.

### 2.1 Windows (PowerShell)

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r homework2/requirements.txt
```

Avviare l'istanza da Neo4j Desktop. Nei passi successivi scrivere `python -X utf8` al posto di `python3`.

## 3. Esecuzione

### 3.1 Tiri e tocchi per zona

```bash
mongosh dms_giovani --quiet homework2/mongodb/00_tiri.js           # collezione tiri: 19.693 tiri con i passaggi che li precedono
mongosh dms_giovani --quiet homework2/mongodb/00_tocchi_zone.js    # collezione tocchi_zone: 4.682 coppie giocatore-zona
```

I due script leggono solo `events` e creano due collezioni nuove, ognuna con un indice su `player_id`. Le sei collezioni dell'homework 1 non vengono modificate. Se una partita viene ricaricata, vanno ripetuti questo passo e l'import.

### 3.2 Import in Neo4j

```bash
python3 homework2/neo4j/import/01_mongodb_to_neo4j.py    # vincoli, nodi, relazioni, indici
```

Termina con `Conteggi uguali a MongoDB`. Se il database Neo4j non è vuoto si ferma; con `--ricrea` **cancella** i dati presenti e riparte.

### 3.3 Misure

Un solo comando ripete tutto, in ordine, e si ferma al primo errore:

```bash
python3 homework2/misure/misura_tutto.py
```

Oppure un passo alla volta:

```bash
mongosh dms_giovani --quiet homework2/mongodb/OP3.js    # risultato ed explain; uguale per ogni file OP*.js
python3 homework2/misure/test_equivalenza.py            # stessi risultati nei due database (sola lettura)
python3 homework2/neo4j/02_profile.py                   # controlli di qualità, PROFILE prima/dopo ogni indice
python3 homework2/misure/benchmark.py                   # tempi a confronto
```

`02_profile.py` elimina e ricrea vincoli e indici del progetto; se ne trova altri si ferma senza modificare nulla. `benchmark.py` crea alcuni indici temporanei in MongoDB e li toglie alla fine. Ogni operazione si misura in due condizioni: ripetuta di seguito e dopo una pausa di 20 ms. Per tempi confrontabili i due database devono stare sullo stesso computer, senza altri programmi pesanti aperti.

`test_equivalenza.py` esegue gli stessi file `.js` e `.cypher` e li confronta con un riferimento calcolato a parte in Python; per OP8 controlla lunghezza, estremi e ogni collegamento del cammino. Termina con codice 0 se i risultati coincidono, 1 se ci sono differenze o errori in un'operazione, 2 se la prova non può iniziare o si interrompe; con `--solo-mongo` controlla solo MongoDB.

### 3.4 Figura di OP10 e verifica dell'xG medio

```bash
python3 homework2/figure/figura_op10.py                                # scrive homework2/figure/figura_op10.png
mongosh dms_giovani --quiet homework2/mongodb/verifica_xg_medio.js     # numeri citati nella sezione 7 della relazione
```

Entrambi leggono soltanto MongoDB.

Tutti gli script si possono rilanciare; per ripetere l'import serve `--ricrea`.

## 4. Risultato atteso

Dopo l'import il grafo contiene:

| Nodo         | Numero | Relazione     | Numero |
| ------------ | -----: | ------------- | -----: |
| `Giocatore`  |  1.335 | `HA_GIOCATO`  | 30.428 |
| `Partita`    |    760 | `GIOCA_PER`   |  1.403 |
| `Club`       |  1.475 | `CARRIERA`    |  9.514 |
| `Nazionale`  |    345 | `CONVOCATO`   |  3.383 |
| `Allenatore` |     64 | `DISPUTA`     |  1.520 |
| `Tiro`       | 19.693 | `HA_ALLENATO` |     70 |
| `Passaggio`  | 59.187 | `TIRA`        | 19.693 |
| `Zona`       |      5 | `ESEGUE`      | 59.187 |
|              |        | `PORTA_A`     | 59.361 |
|              |        | `TOCCA`       |  4.682 |

Il test di equivalenza stampa `MongoDB + Neo4j: 0 errori`. Per OP8 i due database possono mostrare cammini diversi, ma della stessa lunghezza.

## 5. Dove sono i risultati

| Percorso | Contenuto |
| --- | --- |
| `RELAZIONE_HW2.md` | relazione |
| `figure/` | diagramma del modello e figura di OP10, con lo script che la disegna |
| `mongodb/` | preparazione di `tiri` e `tocchi_zone`, versione MongoDB delle operazioni (`OP*.js`), verifica dell'xG medio; explain completi in `mongodb/explain/` |
| `neo4j/import/` | script di import e `conteggi.json` |
| `neo4j/schema/` | vincoli, indici, controlli di qualità, supernodi |
| `neo4j/queries/` | query Cypher, una per operazione |
| `neo4j/profile/` | output di `PROFILE` prima e dopo, senza ogni singolo indice, controlli e supernodi; tabelle in `riepilogo.md` |
| `misure/` | test di equivalenza, confronto dei tempi e script che ripete tutte le misure; tempi nelle due condizioni in `benchmark_risultati.md` e `.json` |

## 6. Fonti

I dati sono quelli dell'homework 1, StatsBomb Open Data e Wikidata: licenze e citazioni in `homework1/README.md`, sezione 6.
