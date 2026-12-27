# Relazione – SAI - Giovani promesse
Componenti: Annunziata Armando, 0622702607 – Iannone Ursula Giovanna, IE22700126 – Stanco Mario, IE22700225

## Dominio e applicazione (max 150 parole)

Il progetto studia la crisi dei calciatori italiani, tornata d'attualità dopo il terzo Mondiale consecutivo mancato dall'Italia. Confronta la Serie A e la Premier League inglese nella stagione 2015/16 e segue le carriere dei giocatori fino ad oggi. L'idea è di confrontare, rispetto ad una nazione che attualmente fornisce molti giocatori talentuosi, l'utilizzo passato dei calciatori giovani nei campionati federali, per descrivere differenze che possano aiutare a leggere la situazione attuale, senza pretendere di dimostrarne le cause.

L'applicazione immaginata è un **osservatorio per analisti federali, scout e giornalisti**: consulta partite e profili, misura i minuti concessi ai giovani, confronta il loro utilizzo in campo con quello dei veterani e ricostruisce il percorso successivo.

Attraverso le fonti **StatsBomb Open Data** e **Wikidata** otteniamo informazioni rispettivamente su 760 partite complete, circa 2,3 GB di JSON con eventi, formazioni e allenatori, oltre che date di nascita, carriere e presenze.

<img src="statsbomb-logo.png" alt="StatsBomb" width="160">


## 1. Operazioni e workload

| ID  | Operazione | Tipo (R/W) | Frequenza stimata (A/M/B) | Campi di filtro/ordinamento | Motivazione della stima (1-2 righe) |
|-----|------------|------------|---------------------------|-----------------------------|-------------------------------------|
| OP1 | Scheda partita: dati, allenatori e formazioni con minuti (`matches`) | R | A | `_id` (match_id) | È la pagina d'ingresso di ogni analisi: un solo documento che contiene formazioni e proiezioni dei campi utili. |
| OP2 | Profilo giocatore e squadra: anagrafica e carriera del giocatore (`players`); eventi del giocatore di un tipo (passaggio, tiro...) in ordine cronologico, con gli eventi collegati; tiri di una squadra in un periodo (`events`) | R | A | `players._id`; `player.id` (=), `type` (=), ordinamento `match_date`, `index`; `_id` (`$in` sui `related_events`); `team.id` (=), `type: "Shot"`, `match_date` (range) | È la vista più usata da scout e analisti, ripetuta su molti giocatori. |
| OP3 | Cruscotto giovani: quota di minuti per età e nazionalità (`appearances`); per squadra e periodo in panchina (`teams` → `appearances`); classifica per minuti e per area di nascita (`players`) | R | M | `competition`, `nationality` (=), `age_at_match` (range); `team_id` (=), `match_date` (range); `nationality` (=), ordinamento `season_totals.minutes`, `wikidata.dob` (range); `wikidata.birth_location` (`$geoWithin`) | Report settimanali e confronti prima/dopo un cambio di allenatore, non consultati a ogni accesso. |
| OP4 | Mappa del campo: azioni eseguite in una zona o entro un raggio da un punto (`events`) | R | M | `location` (`$geoWithin` / `$geoNear`), `player.u23` (=), `type` (=) | Analisi tattica su richiesta (es. tocchi in area degli attaccanti U23). |
| OP5 | Caricamento (o ricaricamento) di una partita in un'unica transazione: partita e formazioni, sincronizzazione dei giocatori (OP6), presenze, eventi, periodi in panchina e allenatori (tutte le collezioni) | W | B | `_id` / `match_id` (=), ordinamento `index` | Avviene una volta per partita a fine gara, ma inserisce circa 3.500 eventi in blocco. |
| OP6 | Sincronizzazione dei giocatori coinvolti (upsert): aggiorna i campi Wikidata diversi dalla data di nascita, la carriera, le squadre e i minuti stagionali; crea il giocatore alla sua prima partita (`players`). Richiamata da OP5 nella stessa transazione; eseguibile anche autonomamente. | W | B | `_id` (player_id), `matches.lineups.player_id` (= / `$in`) | Dopo ogni caricamento di partita, i minuti stagionali dei giocatori cambiano, i dati Wikidata quasi mai. La data di nascita si scrive solo quando il giocatore viene creato. |

OP3 è un cruscotto di aggregazioni: le sue varianti sono le query e le pipeline della sezione 6 (Q1, Q2, Q4, A1–A3, A5).

## 2. Modellazione (max 120 parole per relazione)

Collezioni: `events` (2.667.508), `matches` (760), `appearances` (30.428), `players` (1.335), `teams` (40), `coaches` (64 dopo la correzione applicata in trasformazione). Dati 1,87 GB, 0,46 GB su disco (compressione WiredTiger).

Il criterio seguito è: si **incorpora** (embedding) ciò che si legge sempre insieme al documento padre e ha una dimensione limitata. Si **referenzia** (referencing) ciò che cresce molto o viene cercato da solo. Quando un'operazione frequente avrebbe bisogno di entrambe le forme, teniamo un modello **ibrido** e accettiamo un dato duplicato, a patto di sapere come riallinearlo.

**Relazione 1: Partita – Evento**
- **Cardinalità:** 1:N. Una partita genera da 2.670 a 4.597 eventi (*one-to-squillions*).
- **Scelta:** referencing: ogni evento è un documento con `match_id`. Copiamo anche data, stagione e campionato (*extended reference*): non cambiano mai, quindi la copia non va riallineata ed evita di consultare `matches`.
- **Alternativa scartata:** incorporare gli eventi nella partita. OP2 e OP4 cercano gli eventi di un giocatore o di una zona in tutte le partite: servirebbe ogni volta un `$unwind` di 760 array enormi, ciascuno esposto al limite dei 16 MB.
- **Operazioni che motivano la scelta:** OP2, OP4, OP5.
- **Rischio al crescere dei dati:** nessun array cresce: una partita in più aggiunge solo documenti nuovi.
- **Esempio:** `events`, `matches`.

-------------------------------------------

**Relazione 2: Partita – Giocatore (formazioni)**
- **Cardinalità:** N:M con attributi propri: minuti, ruoli con orari, cartellini.
- **Scelta:** ibrida. In `matches` la formazione è incorporata, perché OP1 la legge insieme alla gara. `appearances` ha una riga per ogni coppia partita–giocatore, con età e nazionalità, per OP3.
- **Alternativa scartata:** solo la formazione in `matches`. OP3 richiederebbe ogni volta `$unwind` di tutte le partite e `$lookup` delle date di nascita.
- **Operazioni che motivano la scelta:** OP1, OP3, OP5.
- **Rischio al crescere dei dati:** l'array delle formazioni è limitato dal regolamento (massimo osservato 47 giocatori, 60 ammessi dal validatore). Il prezzo è la duplicazione: `appearances` ripete `matches.lineups`, quindi OP5 la rigenera a ogni modifica.
- **Esempio:** `matches`, `appearances`.

-------------------------------------------

**Relazione 3: Giocatore – Club e nazionale (carriera Wikidata)**
- **Cardinalità:** N:M nel dominio (un giocatore ha più club e viceversa), con attributi (date, prestito, presenze). Nel documento diventa 1:N fra il giocatore e le sue voci di carriera (*one-to-few*).
- **Scelta:** embedding: array `career` dentro il giocatore, letti e aggiornati sempre insieme.
- **Alternativa scartata:** una collezione `careers`. OP2 farebbe due letture (o un `$lookup`); OP6 non riscriverebbe la carriera con un solo `$set`.
- **Operazioni che motivano la scelta:** OP2, OP6.
- **Rischio al crescere dei dati:** cresce con la vita sportiva: massimo osservato 27 voci, 100 ammesse dal validatore, lontano dai 16 MB. Il nome del club, ripetuto, è riscritto da OP6.
- **Esempio:** `players`.

-------------------------------------------

**Relazione 4: Squadra – Allenatore e Partita – Allenatore**
- **Cardinalità:** N:M nel tempo. Una squadra cambia allenatore, un allenatore può guidare più squadre.
- **Scelta:** ibrida. `matches` contiene gli allenatori della gara; `teams.manager_spells` riassume i periodi in panchina, ricavati dalle partite; `coaches` ha anagrafica e carriera, perché un allenatore esiste anche senza squadra.
- **Alternativa scartata:** solo l'allenatore di ogni partita. OP3 dovrebbe ricostruire i periodi a ogni richiesta.
- **Operazioni che motivano la scelta:** OP1, OP3.
- **Rischio al crescere dei dati:** massimo osservato 9 periodi (Palermo), 20 ammessi dal validatore. Con più stagioni l'array crescerebbe: servirebbe un documento per squadra e stagione. `manager_spells` è derivato: OP5 lo ricalcola dalle partite.
- **Esempio:** `teams`, `coaches`.

-------------------------------------------

**Relazione 5: Evento – Evento (`related_events`)**
- **Cardinalità:** N:M nella stessa collezione. Un passaggio è collegato alla ricezione, un tiro alla parata.
- **Scelta:** referencing. Ogni evento ha l'array `related_events` con gli `_id` degli eventi collegati, come nella fonte.
- **Alternativa scartata:** incorporare gli eventi collegati. I collegamenti vanno nei due sensi: ogni evento sarebbe copiato più volte.
- **Operazioni che motivano la scelta:** OP2: gli eventi collegati si leggono con una seconda query `$in` sugli `_id`, servita dall'indice predefinito.
- **Rischio al crescere dei dati:** array piccolo (da 0 a 25 elementi osservati), legato alla singola azione e non al numero di partite. Seguire lunghe catene non è però il punto forte dei documenti.
- **Esempio:** `events` (campo `related_events`).

-------------------------------------------

**Relazione 6: Giocatore – Evento e Squadra – Evento**
- **Cardinalità:** 1:N con il protagonista (fino a 11.399 eventi in una stagione). Altri giocatori (destinatario, sostituto, freeze frame) sono riferimenti secondari.
- **Scelta:** referencing con *extended reference*: l'evento contiene `player {id, name, age, u23}` e `team {id, name}`.
- **Alternativa scartata:** solo gli ID. OP4 filtra gli Under 23: senza `player.u23` servirebbe un `$lookup` per evento e l'indice geospaziale non potrebbe contenerlo. Incorporarli darebbe un array senza limite.
- **Operazioni che motivano la scelta:** OP2, OP4.
- **Rischio al crescere dei dati:** crescono i documenti, non gli array. Età e `u23` valgono alla data della partita; i nomi sono copie, riallineate da OP5, OP6 e `crud/05`.
- **Esempio:** `events`.

-------------------------------------------

**Relazione 7: Squadra – Partita**
- **Cardinalità:** N:M nel dominio; ogni partita ha esattamente due squadre, ogni squadra 38 partite.
- **Scelta:** ibrida: `home` e `away` contengono `team_id`, nome, gol e allenatori; il resto della squadra è in `teams`.
- **Alternativa scartata:** solo `team_id`. OP1, la lettura più frequente, avrebbe bisogno di un `$lookup` per mostrare due nomi. Un array di partite in `teams` crescerebbe a ogni stagione.
- **Operazioni che motivano la scelta:** OP1, OP5.
- **Rischio al crescere dei dati:** due sottodocumenti fissi. Il nome della squadra è una copia: nella stagione non cambia, quindi nessuno script lo riallinea. OP5 scorre `matches` per ricalcolare i periodi: con molte stagioni servirebbe un indice.
- **Esempio:** `matches`.

-------------------------------------------

**Relazione 8: Giocatore – Squadra nella stagione**
- **Cardinalità:** N:M: 68 giocatori su 1.335 hanno giocato o sono stati convocati in due squadre.
- **Scelta:** embedding di dati derivati: `players.teams_2015_16` (ID e nome) e `season_totals`.
- **Alternativa scartata:** calcolarli da `appearances` a ogni richiesta. La classifica di OP3 (Q1) ordina per minuti: senza il totale salvato servirebbe un `$group` e nessun indice potrebbe fornire l'ordine.
- **Operazioni che motivano la scelta:** OP2, OP3, OP6.
- **Rischio al crescere dei dati:** il dato è duplicato, ma OP6 lo ricalcola dalle formazioni, non lo incrementa. Il campo vale per una stagione: con più stagioni diventerebbe un array con una voce per stagione.
- **Esempio:** `players`.

-------------------------------------------

**Relazione 9: Allenatore – Club (carriera da Wikidata)**
- **Cardinalità:** N:M nel dominio, 1:N fra l'allenatore e le sue voci.
- **Scelta:** embedding, come nella relazione 3, in due array: `coaching_career` e `playing_career`.
- **Alternativa scartata:** un solo array con un campo "ruolo". Le voci hanno fonti diverse e una correzione le sposta da un array all'altro con `$pull` e `$push` (`crud/03`).
- **Operazioni che motivano la scelta:** OP5, che crea il profilo se manca; letture del profilo, rare.
- **Rischio al crescere dei dati:** massimo osservato 28 voci; crescita lenta, come per i giocatori.
- **Esempio:** `coaches`.

-------------------------------------------

### Documenti di esempio

L’età decimale è arrotondata a due cifre senza attraversare una soglia di compleanno: la parte intera coincide con gli anni compiuti. Preprocessing, OP5 e OP6 applicano la stessa regola.

Documenti reali presi dal database (`…` indica campi o elementi omessi; date in notazione mongosh).

`events` (passaggio della partita 3879608):
```js
{ _id: "cfe51bd7-bf03-428f-b566-e415bf6274e4", match_id: 3879608,
  match_date: ISODate("2015-11-07"), competition: "Serie A", season: "2015/2016",
  index: 5, period: 1, minute: 0, second: 0, type: "Pass", possession: 2,
  team: { id: 226, name: "Hellas Verona" },
  player: { id: 386651, name: "Juan Ignacio Gómez Taleb", age: 30.47, u23: false },
  position: "Left Wing", location: [60.0, 40.0],
  related_events: ["479b4217-64f0-453c-82ed-3fca0b452e44"],
  pass: { recipient: { id: 32119, name: "Leandro Greco" }, length: 13.1,
          height: "Ground Pass", end_location: [47.3, 36.8], body_part: "Right Foot", type: "Kick Off" }, … }
```

`matches` (stessa partita, formazioni ridotte a un giocatore):
```js
{ _id: 3879608, competition: "Serie A", season: "2015/2016", match_date: ISODate("2015-11-07"),
  match_week: 12, stadium: { id: 4488, name: "Stadio Marc'Antonio Bentegodi", country: "Italy" },
  home: { team_id: 226, name: "Hellas Verona", score: 0, managers: [ { coach_id: 4071, name: "Andrea Mandorlini" } ] },
  away: { team_id: 240, name: "Bologna", score: 2, managers: [ { coach_id: 136, name: "Roberto Donadoni" } ] },
  periods: 2,
  lineups: [ { team_id: 226, team: "Hellas Verona", player_id: 5512, name: "Emil Hallfreðsson",
               jersey: 10, country: "Iceland", started: true, minutes: 97.1,
               positions: [ { position: "Left Center Midfield", from: "00:00", to: "59:44",
                              start_reason: "Starting XI", end_reason: "Tactical Shift" }, … ],
               cards: [] }, … ] }
```

`appearances` (la riga derivata dalla formazione qui sopra):
```js
{ _id: "3879608-5512", match_id: 3879608, match_date: ISODate("2015-11-07"),
  competition: "Serie A", season: "2015/2016", team_id: 226, team: "Hellas Verona",
  opponent_id: 240, player_id: 5512, player_name: "Emil Hallfreðsson", nationality: "Iceland",
  started: true, minutes: 97.1, positions: ["Left Back", "Left Center Midfield", "Left Defensive Midfield"],
  age_at_match: 31.36 }
```

`players`:
```js
{ _id: 7036, name: "Gianluigi Donnarumma", nationality: "Italy",
  teams_2015_16: [ { team_id: 243, team: "AC Milan" } ],
  season_totals: { minutes: 2784.8, appearances: 30, starts: 30 },
  wikidata: { status: "abbinato", qid: "Q20830808", dob: ISODate("1999-02-25"),
              birthplace: "Castellammare di Stabia",
              birth_location: { type: "Point", coordinates: [14.48, 40.69] }, … },
  career: [ { club_qid: "Q1543", club: "AC Milan", start: ISODate("2015-01-01"), end: ISODate("2021-01-01"),
              loan: false, apps: 215, national_team: false, youth_team: false, … },
            { club_qid: "Q676899", club: "nazionale di calcio dell'Italia", start: ISODate("2016-09-01"),
              end: null, loan: false, apps: 72, national_team: true, youth_team: false, … }, … ] }
```

`teams`:
```js
{ _id: 229, name: "AS Roma", competition: "Serie A", season: "2015/2016", wikidata_qid: "Q2739",
  manager_spells: [
    { coach_ids: [265], names: ["Rudi Garcia"], from: ISODate("2015-08-22"), to: ISODate("2016-01-09"), matches: 19 },
    { coach_ids: [399], names: ["Luciano Spalletti"], from: ISODate("2016-01-17"), to: ISODate("2016-05-14"), matches: 19 } ] }
```

`coaches`:
```js
{ _id: 399, name: "Luciano Spalletti", dob: ISODate("1959-03-07"), dob_source: "statsbomb", country: "Italy",
  teams_2015_16: [229], wikidata: { qid: "Q310813", status: "abbinato", method: "data di nascita + nome" },
  coaching_career: [ { club_qid: "Q6703", club: "Empoli Football Club", start: ISODate("1995-07-01"),
                       end: ISODate("1998-06-30"), source: ["P6087"] }, … ],
  playing_career: [ … ] }
```

## 3. Validazione (max 100 parole)

Vincoli in `schema/validators.json` ed errori che evitano:
- **tutte:** tipi BSON e campi obbligatori (una data testuale falserebbe i filtri);
- **`events`, `matches`, `appearances`, `teams`:** `competition` in un enum, contro campionati estranei;
- **`events`:** 35 `type` ammessi, `location` nel campo, xG 0–1 (`oneOf`), contro coordinate impossibili;
- **`matches`, `appearances`:** minuti 0–130; formazione di 22–60 voci, contro elenchi troncati (titolari e unicità non sono controllati dallo schema);
- **`players`:** totali non negativi e GeoJSON valido, per classifiche e aree;
- **`teams`, `coaches`:** periodi e carriere strutturati.

**Vincolo NON imposto e motivo:** `wikidata.dob` obbligatoria: 22 giocatori non hanno voce Wikidata.

**Esempio di inserimento rifiutato:** `schema/test_rifiutati.py` → `maximum` e `oneOf` → codice 121 `Document failed validation`:
```
location: items[0] maximum 120, consideredValue 130 ("comparison failed")
oneOf[0] shot: missingProperties ["statsbomb_xg"]
```

## 4. CRUD (max 80 parole)

| Script | Operazione | OP |
| --- | --- | --- |
| `crud/01_carica_partita.py` | Ricarica atomica di una partita: delete, insert, sincronizzazione di giocatori e allenatori e ricalcolo dei dati derivati in un’unica transazione | OP5 + OP6 |
| `crud/02_letture.py` | Letture: scheda partita, profilo giocatore, mappa in area | OP1, OP2, OP4 |
| `crud/03_correzioni_array.py` | Update su array annidati (`$pull` e `$push`) e delete dopo il controllo dei riferimenti, in transazione; `--demo` mostra la cancellazione su un database temporaneo | OP1, OP3 |
| `crud/04_upsert_giocatore.py` | Upsert autonomo dei giocatori di una partita (`$set` e `$setOnInsert`), allineamento di presenze ed eventi nella stessa transazione | OP6 |
| `crud/05_coerenza_nomi.py` | Allineamento delle copie di un nome (`updateMany` con `arrayFilters`) | coerenza |

**Coerenza dei dati duplicati.** OP5 richiama OP6 per ricalcolare squadre e totali, allinea i nomi da `players.name`, rigenera presenze ed eventi, ricalcola i periodi in panchina e le squadre degli allenatori: tutto nella stessa transazione. OP6 autonomo allinea anche le copie dei nomi nella partita, inclusi i riferimenti annidati. Il ricalcolo rende la ricarica idempotente. Il preprocessing usa il nome prevalente nelle formazioni. Migrazione: 12.017 documenti riallineati (`schema/correggi_nomi_output.json`).

## 5. Indici (max 100 parole per indice)


| Indice | OP servite | Stage prima → dopo | docsExamined prima → dopo | keysExamined | nReturned | ms prima → dopo | File explain |
|--------|------------|--------------------|---------------------------|--------------|-----------|-----------------|--------------|
| `events {player.id:1, type:1, match_date:1, index:1}` | OP2 | SORT+COLLSCAN → FETCH+IXSCAN | 2.667.508 → 1.583 | 0 → 1.583 | 1.583 | 1.312 → 4 | `op2_*` |
| `events {match_id:1, index:1}` | OP5 | SORT+COLLSCAN → FETCH+IXSCAN | 2.667.508 → 3.683 | 0 → 3.683 | 3.683 | 1.076 → 3 | `op5_*` |
| `events {location:"2d", player.u23:1}`, `min:0, max:121` | OP4, Q3, A6 | COLLSCAN → FETCH+IXSCAN | 2.667.508 → 23.463 | 0 → 145.768 | 6.357 | 1.356 → 136 | `op4_B_*` |
| `events {team.id:1, match_date:1}` parziale (`type: "Shot"`) | OP2 (tiri di una squadra in un periodo) | COLLSCAN → FETCH+IXSCAN | 2.667.508 → 327 | 0 → 327 | 327 | 1.122 → 1 | `tiri_*` |
| `appearances {competition:1, nationality:1, age_at_match:1}` | OP3, Q2, A3 | GROUP+COLLSCAN → GROUP+FETCH+IXSCAN | 30.428 → 1.555 | 0 → 1.555 | 20 gruppi | 28 → 16 | `op3_*` |
| `appearances {team_id:1, match_date:1}` | OP3 (per periodo in panchina; A5) | COLLSCAN → FETCH+IXSCAN | 30.428 → 422 | 0 → 422 | 422 | 9 → 0 | `a5_periodo_*`, `a5_lookup_*` |
| `players {nationality:1, season_totals.minutes:-1, wikidata.dob:1}` | OP3 (classifica; Q1) | SORT+COLLSCAN → LIMIT+FETCH+IXSCAN | 1.335 → 10 | 0 → 214 | 10 | 0 → 0 | `q1_esr_senza_indice.json`, `q1_esr_dopo.json` |
| `players {wikidata.birth_location:"2dsphere"}` | OP3 (area di nascita; Q4) | SORT+COLLSCAN → SORT+FETCH+IXSCAN | 1.335 → 111 | 0 → 121 | 57 | 1 → 3 | `q4_2dsphere_*` |

Tutte le misure vengono da un'unica sessione di `indexes/01_indici_con_explain.py` su database appena importato (MongoDB 9.0.9, Linux, 2 CPU); i tempi sono mediane di tre prove e cambiano da un computer all'altro, chiavi e documenti no. I piani "dopo" sono scelti dal planner, tranne quello della classifica (Q1), imposto con `hint` per il confronto ESR. `hint` è usato anche per l'indice completo dei tiri e per il "prima" di Q4.

OP1 e l'upsert di OP6 usano l'indice predefinito su `_id` (per OP1: EXPRESS_IXSCAN, 1 chiave, 1 documento, `op1_scheda_partita.json`). Le misure di scrittura di OP5 riguardano solo delete e insert degli eventi, non l'intera transazione.

**Indice `{player.id, type, match_date, index}` su `events` (composto)**
- *A cosa serve:* Elenca gli eventi di un tipo di un giocatore in ordine cronologico, per la pagina profilo di OP2: "tutti i passaggi di Alessio Romagnoli nella stagione".
- *Come funziona:* L'indice è ordinato per giocatore, tipo, data e posizione nella partita. MongoDB salta al blocco "Romagnoli – passaggi" e lo legge già ordinato: prima le uguaglianze, poi l'ordinamento (ESR).
- *Cosa cambia:* Senza indice legge 2.667.508 eventi e li ordina in memoria (1.312 ms); con l'indice legge solo i 1.583 passaggi richiesti (4 ms).

**Indice `{match_id, index}` su `events` (composto)**
- *A cosa serve:* Trova tutti gli eventi di una partita, in ordine. Serve a OP5: prima di ricaricare una partita ne cancella gli eventi (circa 3.500).
- *Come funziona:* Elenco ordinato per partita e, dentro la partita, per numero dell'evento.
- *Cosa cambia:* La lettura passa da 1.076 a 3 ms, la cancellazione da 1.099 a 78 ms, perché senza indice anche per cancellare si scorre tutta la collezione. Il prezzo: con tutti gli indici, inserire 3.683 eventi passa da 74 a 109 ms, accettabile a bassa frequenza.

**Indice `{location:"2d", player.u23}` su `events` (geospaziale 2d composto, `min:0, max:121`)**
- *A cosa serve:* Trova gli eventi avvenuti in una zona del campo, per la mappa di OP4: "i palloni ricevuti in area da giocatori Under 23". Lo usano anche Q3 e A6.
- *Come funziona:* Le coordinate sono punti su un piano (120×80). L'indice legge solo le celle della zona; il secondo campo scarta i non Under 23. `max: 121` perché alcuni eventi hanno x = 120.
- *Cosa cambia:* Da 2.667.508 a 23.463 documenti letti, da 1.356 a 136 ms. L’alternativa `{location:"2d", type}` legge 57.107 documenti (338 ms).

**Indice `{team.id, match_date}` su `events`, parziale (solo `type: "Shot"`)**
- *A cosa serve:* Trova i tiri di una squadra in un periodo (OP2), ad esempio "i tiri della Juventus nel girone di ritorno".
- *Come funziona:* Contiene solo i tiri, circa un evento su cento. La query deve includere `type: "Shot"`, altrimenti MongoDB non può usarlo.
- *Cosa cambia:* Da 2.667.508 a 327 documenti letti, da 1.122 a 1 ms. L'indice completo sugli stessi campi pesa 23,9 MB invece di 0,27 e legge 41.401 documenti (41 ms), perché non distingue i tiri. Con entrambi presenti il planner sceglie il parziale.

**Indice `{competition, nationality, age_at_match}` su `appearances` (composto)**
- *A cosa serve:* Seleziona le presenze di un gruppo di giocatori per campionato, nazionalità ed età. È il cruscotto di OP3: "minuti giocati dagli italiani Under 23 in Serie A, squadra per squadra".
- *Come funziona:* Due uguaglianze (campionato, nazionalità), poi l'intervallo sull'età (ESR). `season` è escluso: c'è una sola stagione, e un campo che vale sempre uguale non seleziona nulla.
- *Cosa cambia:* Da 30.428 a 1.555 documenti letti (28 → 16 ms).

**Indice `{team_id, match_date}` su `appearances` (composto)**
- *A cosa serve:* Trova le presenze di una squadra tra due date, cioè durante il periodo di un allenatore (OP3). Esempio: "le presenze della Roma con Spalletti, dal 17 gennaio al 14 maggio 2016".
- *Come funziona:* Uguaglianza sulla squadra, poi l'intervallo di date.
- *Cosa cambia:* Una ricerca passa da 30.428 a 422 documenti letti. L'effetto si vede nel `$lookup` di A5, che la ripete per ogni periodo in panchina: da 46 scansioni complete e 1.399.688 documenti letti (702 ms) a 12.412 chiavi (27 ms).

**Indice `{wikidata.birth_location:"2dsphere"}` su `players` (geospaziale 2dsphere)**
- *A cosa serve:* Trova i giocatori nati in un'area geografica (OP3, Q4): "gli italiani nati al Sud e nelle isole che hanno giocato nel 2015/16".
- *Come funziona:* I luoghi di nascita sono punti GeoJSON sulla Terra e le aree sono poligoni. L'indice legge solo le celle dell'area; senza indice il risultato è lo stesso.
- *Cosa cambia:* Da 1.335 a 111 documenti letti, ma il tempo non migliora (1 → 3 ms). Senza 2dsphere il planner userebbe l'indice della classifica (346 documenti, 2 ms). Su 1.335 giocatori leggere meno non basta.

**Indice `{nationality, season_totals.minutes, wikidata.dob}` su `players` (composto)**
- *A cosa serve:* Costruisce la classifica di OP3 (Q1): "i 10 italiani di Serie A nati dal 1995 con più minuti".
- *Come funziona:* Uguaglianza (nazionalità), ordinamento (minuti), intervallo (data di nascita). Gli italiani escono già in ordine di minuti e MongoDB si ferma al decimo valido.
- *Cosa cambia:* Senza indice legge 1.335 giocatori e li ordina in memoria; con l'indice 214 chiavi e 10 documenti.

**Indici composti – ordine dei campi (se ESR):** tutti seguono la regola ESR: prima le uguaglianze, poi l'ordinamento, infine gli intervalli. Il 2d fa eccezione perché MongoDB vuole il campo geospaziale per primo. Controprova su Q1 contro un indice E-R-S, eliminato dopo la misura: con un intervallo ampio vince E-S-R, con uno molto selettivo il planner preferisce E-R-S. Teniamo E-S-R perché fornisce già l'ordine per minuti, evita il SORT e con `limit 10` si ferma presto quando l'intervallo è poco selettivo. Non è sempre la scelta migliore: dipende dalla selettività.

| Intervallo su `wikidata.dob` | E-R-S | E-S-R | Scelta del planner |
|---|---|---|---|
| dal 1995 | 91 chiavi, 30 documenti, SORT | 214 chiavi, 10 documenti | E-R-S |
| dal 1985 | 248 chiavi, 174 documenti, SORT | 16 chiavi, 10 documenti | E-S-R |

**Indice scartato: `{type}` su `events`**
- *A cosa servirebbe:* Trova tutti gli eventi di un tipo, ad esempio tutti i passaggi.
- *Perché non funziona:* `type` ha solo 33 valori nel database e pochi tipi coprono quasi tutti gli eventi, quindi l'indice seleziona poco.
- *Cosa mostra la misura:* Sui passaggi si passa da 1.179 a 902 ms, restituendo 742.283 documenti. Sui quattro tipi più comuni è dannoso: 1.082 ms con COLLSCAN, 2.091 con l'indice (e il planner lo usa comunque senza valutare piani alternativi).
- *Costo:* rallenterebbe ogni inserimento di OP5.

## 6. Query e aggregation

Script: `queries/01_query_e_aggregation.py`; risultati in `queries/risultati/`, explain in `explain/queries/`; commento completo e tabelle in `queries/RISULTATI.md`.

### Query

**Q1 – I 10 nati dal 1995 con più minuti nel proprio campionato** (confronto, proiezione, ordinamento, limit)

```js
// teamIds: _id delle squadre di Serie A (oppure Premier League), ottenuti da teams
 db.players.find({ nationality: "Italy", "wikidata.dob": { $gte: ISODate("1995-01-01") },
                   "teams_2015_16.team_id": { $in: teamIds }, "season_totals.minutes": { $gt: 0 } },
                 { _id: 0, name: 1, "wikidata.dob": 1, "season_totals.minutes": 1, "teams_2015_16.team": 1 })
           .sort({ "season_totals.minutes": -1 }).limit(10)
```

*A cosa serve.* È la classifica del cruscotto (OP3): quali italiani in Serie A e inglesi in Premier League, nati dal 1995, hanno ricevuto più minuti nel 2015/16. La soglia anagrafica è per anno di nascita, non l'età a ogni partita. Il filtro sulle squadre evita di mescolare i giovani dei due campionati. Abbiamo verificato che nel dataset non ci sono candidati Q1 con squadre in entrambi i campionati: se accadesse, lo script interromperebbe Q1 per evitare di usare un totale stagionale che include minuti di entrambi i campionati (andrebbero ricalcolati da `appearances`).

*Esecuzione.* Indice ESR su `players`: 214 e 120 chiavi esaminate, 10 documenti letti, meno di 1 ms (`Q1_italia`, `Q1_inghilterra`).

*Risultato.* I 10 italiani sommano 12.349 minuti, i 10 inglesi 9.360, ma in Italia sono più concentrati su pochi nomi.

**Q2 – Giovani con ingresso in nazionale maggiore documentato dopo il 2015/16** (operatori su array, proiezione posizionale)

```js
// ids: coorte del paese ottenuta da appearances (Q2_coorte.json)
// nazionale: Q676899 per Italia, Q47762 per Inghilterra
const fine = ISODate("2016-07-01")
 db.players.find({ _id: { $in: ids },
                   career: {
                     $elemMatch: { club_qid: nazionale, apps: { $gt: 0 }, start: { $gte: fine } },
                     $not: { $elemMatch: { club_qid: nazionale,
                                         $or: [{ start: { $lt: fine } }, { start: null }] } }
                   } },
                 { name: 1, "wikidata.dob": 1, "career.$": 1 })
```

*A cosa serve.* Q2 e A3 condividono la stessa coorte: almeno un contributo positivo di minuti fra i 18 anni compiuti e prima dei 23, nel proprio campionato (italiani in Serie A, inglesi in Premier League). I minuti sono sommati solo nelle presenze idonee. `$elemMatch` richiede una voce della nazionale maggiore con presenze positive e inizio dal 1° luglio 2016; `$not` esclude voci della stessa nazionale anteriori o senza data, per non confondere un ritorno o un ingresso non databile con un primo ingresso successivo. `career.$` restituisce la voce corrispondente; il risultato viene arricchito con `minuti_coorte` e ordinato per questi minuti in Python. Il filtro è una definizione documentale prudenziale, non una verifica della data esatta del primo esordio.

*Esecuzione.* La selezione della coorte (`Q2_coorte`) usa l'indice composto di OP3 e produce 108 giocatori (2.358 chiavi e documenti esaminati, 17 ms). Le due find usano `_id_`: 99 e 111 chiavi, 51 e 57 documenti esaminati, meno di 1 ms. L'ordinamento sui minuti idonei non usa il totale dell'intera stagione di `players`.

*Risultato.* 8 italiani su 51 (15,7%) e 9 inglesi su 57 (15,8%): quote praticamente uguali.

**Q3 – Azioni decisive degli Under 23 nella trequarti** (operatori logici, geospaziale)

```js
db.events.find({ $and: [ { location: { $geoWithin: { $box: [[80, 0], [120, 80]] } } },
                         { "player.u23": true },
                         { $or: [ { type: "Shot" },
                                  { type: "Dribble", "dribble.outcome": "Complete" },
                                  { type: "Pass", "pass.shot_assist": true },
                                  { type: "Pass", "pass.goal_assist": true } ] } ] },
               { _id: 0, type: 1, "player.name": 1, "team.name": 1, location: 1 })
```

*A cosa serve.* È la mappa del campo (OP4) usata da uno scout: quali giovani creano pericoli nell'ultimo terzo del campo? Un'azione è "decisiva" se è un tiro, un dribbling riuscito o un passaggio che porta al tiro o al gol; `$or` mette insieme i quattro casi, `$and` li limita alla zona e agli Under 23.

*Esecuzione.* Indice 2d di OP4: 821.316 chiavi, 132.694 documenti letti, 6.333 risultati, 964 ms.

*Risultato.* 6.333 azioni; primi Kane (225), Dybala (203) e Barkley (201), primo italiano Berardi (142).

**Q4 – Italiani che hanno giocato, per area di nascita** (geospaziale su GeoJSON)

```js
// ids: db.appearances.distinct("player_id", { competition: "Serie A",
//       season: "2015/2016", nationality: "Italy", minutes: { $gt: 0 } })
db.players.find({ _id: { $in: ids }, nationality: "Italy",
                  "wikidata.birth_location": { $geoWithin: { $geometry: /* poligono di Nord, Centro o Sud e isole */ } } },
                { _id: 0, name: 1, "wikidata.birthplace": 1, "wikidata.dob": 1, "season_totals.minutes": 1 })
          .sort({ "wikidata.dob": -1 })
```

*A cosa serve.* Risponde a una domanda territoriale del cruscotto (OP3): da quali zone d'Italia vengono i calciatori italiani che giocano in Serie A? Le aree sono poligoni approssimati delle macro-aree ISTAT (`queries/aree_italia.geojson`); l'ordine per data di nascita mette in testa i più giovani. La selezione degli ID da `appearances` richiede minuti positivi in Serie A, non il totale stagionale dei due campionati. I minuti proiettati restano il totale stagionale informativo.

*Esecuzione.* Indice 2dsphere: per il Sud 121 chiavi, 111 documenti letti, 57 giocatori, 3 ms.

*Risultato.* 111 giocatori nati al Nord, 62 al Centro, 57 al Sud e nelle isole.

### Pipeline di aggregation

**Pipeline A1 – quota di minuti U23 per squadra** (4 stage) · COLLSCAN su 30.428 presenze, 268 ms

| Stage | Ruolo (1 riga) |
|-------|----------------|
| `$match` | seleziona la stagione ed esclude le presenze da portiere (`positions: {$ne: "Goalkeeper"}`) |
| `$group` | per squadra: minuti totali, minuti U23, minuti U23 di casa (`$cond`) |
| `$project` | calcola le quote percentuali |
| `$sort` | ordina per campionato e quota |

*Perché l'ordine conta.* Sì: `$match` in testa riduce le presenze da elaborare e può usare un indice; dopo `$group` filtrerebbe dati già letti e sommati.

*Risultato.* Agli U23 italiani il Torino dà il 13,1% dei minuti, l'Inter lo 0,0%; agli U23 inglesi il Tottenham dà il 26,7%.

**Pipeline A2 – minuti per campionato, gruppo e fascia d'età** · COLLSCAN su 30.428 presenze, 223 ms

| Stage | Ruolo (1 riga) |
|-------|----------------|
| `$match` | seleziona la stagione ed esclude le presenze da portiere |
| `$set` | gruppo (del paese / stranieri) e fascia d'età (`$switch`: <23, 23-28, 29-32, >32, età ignota) |
| `$group` | minuti per campionato, gruppo, fascia e squadra |
| `$setWindowFields` | elenco delle squadre di ogni campionato (`$addToSet` sulla finestra) |
| `$group` | per campionato, gruppo e fascia: minuti e squadre che vi danno minuti |
| `$setWindowFields` | totale dei minuti del campionato |
| `$setWindowFields` | totale dei minuti del gruppo nel campionato |
| `$project` | quota sul campionato, quota sul gruppo, squadre senza minuti nella fascia |
| `$sort` | ordina per campionato, gruppo e fascia d'età (`$indexOfArray`) |

*Perché l'ordine conta.* Sì: le finestre dopo i `$group` lavorano su 302 e poi 20 documenti invece che su 30.428 presenze.

*Risultato.* U23 del paese alla pari (4,7% in Serie A, 5,3% in Premier); il 45,8% dei minuti degli italiani va a chi ha almeno 29 anni, contro il 29,3% degli inglesi.

**Pipeline A3 – minutaggio e ingresso in nazionale maggiore documentato dopo il 2015/16** (`$lookup`) · indice OP3: 2.358 chiavi, 108 ricerche nel `$lookup`, 21 ms

| Stage | Ruolo (1 riga) |
|-------|----------------|
| `$match` | stessa coorte di Q2: stagione 2015/16, età alla gara da 18 a meno di 23 anni, minuti > 0, italiani in Serie A e inglesi in Premier |
| `$group` | minuti idonei per giocatore e nazionalità |
| `$lookup` | carriera da `players` tramite `_id` |
| `$set` | estrae la carriera, vuota se mancante |
| `$set` | seleziona le voci relative alla nazionale maggiore del proprio paese |
| `$set` | classifica l'evidenza disponibile tramite `$switch` e `$filter` |
| `$group` | per nazionalità e fascia di minuti: conteggio degli esiti |
| `$sort` | ordina le fasce |

*Perché l'ordine conta.* Sì: `$group` prima di `$lookup` riduce il join a 108 ricerche, una per giocatore invece che una per presenza.

*Risultato.* Stessi totali di Q2 (8 su 51, 9 su 57); fasce troppo piccole per trarre conclusioni.

**Pipeline A4 – distanza dei tiri dalla porta, per campionato** · COLLSCAN su 2.667.508 eventi, 19.693 tiri, 2.213 ms

| Stage | Ruolo (1 riga) |
|-------|----------------|
| `$match` | tiri esclusi i rigori |
| `$set` | distanza dal centro della porta (Pitagora) |
| `$lookup` | nazionalità del tiratore |
| `$set` | fascia di distanza e nazionalità |
| `$set` | gruppo: U23 del paese / U23 stranieri / 23 anni o più o età ignota, nel campionato del tiro |
| `$group` | tiri, distanza media, xG medio e totale, gol per campionato, gruppo e fascia |
| `$sort` | ordina per campionato, gruppo e fascia |

*Perché l'ordine conta.* Sì: `$match` in testa riduce 2,67 milioni di eventi a 19.693 tiri prima del `$lookup`.

*Alternativa scartata.* Una versione con `$geoNear`, discussa nella sezione 7.

*Risultato.* Gli U23 italiani segnano il 6,6% dei tiri, i giocatori non U23 di Serie A l'8,9%: 2,3 punti di differenza, di cui non abbiamo verificato la significatività statistica.

**Pipeline A5 – periodi in panchina** (`$unwind`, `$lookup` con pipeline) · 12.550 chiavi nel `$lookup` (indice `{team_id, match_date}`), 37 ms

| Stage | Ruolo (1 riga) |
|-------|----------------|
| `$match` | squadre con almeno due periodi in panchina |
| `$unwind` | un documento per periodo, con il suo indice |
| `$lookup` | presenze della squadra tra le due date, già sommate |
| `$unwind` | porta il risultato del `$lookup` da array a documento |
| `$group` | ricompone i periodi per squadra con le quote U23 |
| `$set` | ordina i periodi (`$sortArray`) |
| `$sort` | ordina per campionato e squadra |

*Perché l'ordine conta.* Sì: `$match` prima di `$unwind` esclude subito le 24 squadre senza cambi in panchina.

*Risultato.* Nelle 16 squadre con più periodi in panchina le quote cambiano senza una direzione comune.

**Pipeline A6 – tentativi di ricezione per 90' vicino al dischetto** (`$geoNear`, `$unionWith`) · 42 anelli, 96.878 chiavi, 25.187 documenti; `$unionWith`: COLLSCAN su 30.428 presenze; 132 ms

| Stage | Ruolo (1 riga) |
|-------|----------------|
| `$geoNear` | tentativi di ricezione degli U23 in ruoli offensivi entro 12 yard dal dischetto (108, 40), indice 2d di OP4 |
| `$group` | tentativi di ricezione e somma delle distanze per giocatore e campionato |
| `$unionWith` | da `appearances`, minuti di ogni U23 nei ruoli offensivi, anche senza tentativi di ricezione nella zona |
| `$group` | unisce tentativi di ricezione e minuti dello stesso giocatore |
| `$match` | almeno 450 minuti in ruoli offensivi |
| `$set` | gruppo (U23 del paese / stranieri) e tentativi di ricezione per 90' del giocatore |
| `$group` | per campionato e gruppo: giocatori, tentativi di ricezione, minuti, mediana dei tassi (`$median`) |
| `$project` | distanza media e tentativi di ricezione per 90' aggregati (tentativi di ricezione / minuti × 90) |
| `$sort` | ordina per campionato e gruppo |

*Perché l'ordine conta.* Sì: `$geoNear` deve essere il primo stage per usare l'indice geospaziale, e il `$group` successivo riduce 3.503 tentativi a un documento per giocatore.

*Risultato.* Ricezioni per 90': 4,48 contro 4,77 in Serie A, 3,78 contro 5,37 in Premier (U23 del paese contro stranieri); campioni piccoli.

## 7. Riflessione critica e uso dell'AI (max 250 parole)

**Parti in cui è stata usata l'AI.** Script di download, import e preprocessing; salvataggio di `explain()` e `stats()`; validatori, sincronizzazione OP5–OP6 e test; revisione finale di script e relazione, compresa la sessione di misura della sezione 5, eseguita dall'AI in un ambiente Linux.

**Un suggerimento rifiutato e perché.** Per A4 l'AI proponeva `$geoNear` sull'indice 2d di OP4. Ma `$geoNear` trova i punti più vicini a un riferimento, mentre A4 ha bisogno della distanza di tutti i tiri. Per renderlo veloce serviva un raggio, che avrebbe escluso quasi un terzo dei tiri, proprio quelli da lontano. La distanza è un attributo da calcolare, non qualcosa da cercare.

**La decisione di cui siamo meno convinti.** L'indice 2dsphere su `players`: riduce i documenti letti da 1.335 a 111, ma non il tempo (1 → 3 ms), perché la collezione è piccola. Avrebbe senso con molti più giocatori.

**Risultati e limiti.** Nel 2015/16 la Serie A dava ai giovani stranieri l'11,3% dei minuti (Premier 7,0%) e il 45,8% dei minuti degli italiani andava a chi aveva almeno 29 anni. L'ingresso successivo in nazionale è quasi pari: 15,7% degli italiani, 15,8% degli inglesi (Q2, A3). Sono associazioni, non cause: una sola stagione, gruppi piccoli e una fonte, Wikidata, a volte incompleta. Non vediamo inoltre i giovani esclusi: Serie B, prestiti, Primavera. Servirebbero dati sulle stagioni successive e sulle serie minori.
