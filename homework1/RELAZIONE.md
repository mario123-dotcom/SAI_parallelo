# Relazione - SAI - Giovani promesse
Componenti: Annunziata Armando, 0622702607 – Iannone Ursula Giovanna, IE22700126 – Stanco Mario, IE22700225

## 1. Dominio e applicazione

Il progetto studia la crisi dei calciatori italiani, tornata d'attualità dopo il terzo Mondiale consecutivo mancato dall'Italia. Confronta la Serie A e la Premier League inglese nella stagione 2015/16 e segue le carriere dei giocatori fino ad oggi. L'idea è di confrontare, rispetto ad una nazione che attualmente fornisce molti giocatori talentuosi, l'utilizzo passato dei calciatori giovani nei campionati federali, per analizzare le possibili cause della mancata crescita dei giocatori nella nostra nazionale attuale.

L'applicazione immaginata è un **osservatorio per analisti federali, scout e giornalisti**: consulta partite e profili, misura i minuti concessi ai giovani, confronta il loro utilizzo in campo con quello dei veterani e ricostruisce il percorso successivo.

Attraverso le fonti **StatsBomb Open Data** e **Wikidata** otteniamo informazioni rispettivamente su 760 partite complete, circa 2,3 GB di JSON con eventi, formazioni e allenatori, oltre che date di nascita, carriere e presenze.

<img src="statsbomb-logo.png" alt="StatsBomb" width="160">


## 2. Operazioni e workload

| ID  | Operazione | Tipo (R/W) | Frequenza stimata (A/M/B) | Campi di filtro/ordinamento | Motivazione della stima (1-2 righe) |
|-----|------------|------------|---------------------------|-----------------------------|-------------------------------------|
| OP1 | Scheda partita: dati, allenatori e formazioni con minuti (`matches`) | R | A | `_id` (match_id) | È la pagina d'ingresso di ogni analisi: un solo documento che contiene formazioni e proiezioni dei campi utili. |
| OP2 | Profilo giocatore e squadra: anagrafica e carriera del giocatore (`players`); eventi del giocatore di un tipo (passaggio, tiro...) in ordine cronologico, con gli eventi collegati; tiri di una squadra in un periodo (`events`) | R | A | `players._id`; `player.id` (=), `type` (=), ordinamento `match_date`, `index`; `_id` (`$in` sui `related_events`); `team.id` (=), `type: "Shot"`, `match_date` (range) | È la vista più usata da scout e analisti, ripetuta su molti giocatori. |
| OP3 | Cruscotto giovani: quota di minuti per età e nazionalità (`appearances`); per squadra e periodo in panchina (`teams` → `appearances`); classifica per minuti e per area di nascita (`players`) | R | M | `competition`, `nationality` (=), `age_at_match` (range); `team_id` (=), `match_date` (range); `nationality` (=), ordinamento `season_totals.minutes`, `wikidata.dob` (range); `wikidata.birth_location` (`$geoWithin`) | Report settimanali e confronti prima/dopo un cambio di allenatore, non consultati a ogni accesso. |
| OP4 | Mappa del campo: azioni eseguite in una zona o entro un raggio da un punto (`events`) | R | M | `location` (`$geoWithin` / `$geoNear`), `player.u23` (=), `type` (=) | Analisi tattica su richiesta (es. tocchi in area degli attaccanti U23). |
| OP5 | Caricamento (o ricaricamento) di una partita in un'unica transazione: partita, formazioni ed eventi, sincronizzazione dei giocatori (OP6), poi ricalcolo delle presenze, dei periodi in panchina e delle squadre degli allenatori (tutte le collezioni) | W | B | `_id` / `match_id` (=), ordinamento `index` | Avviene una volta per partita a fine gara, ma inserisce circa 3.500 eventi in blocco. |
| OP6 | Sincronizzazione dei giocatori di una partita (upsert): aggiorna i campi Wikidata diversi dalla data di nascita, la carriera, le squadre e i minuti stagionali; crea il giocatore alla sua prima partita (`players`). Fa parte di OP5, ma si può eseguire anche da sola | W | B | `_id` (player_id); `matches.lineups.player_id` (`$in`) | Dopo ogni caricamento di partita, i minuti stagionali dei giocatori cambiano, i dati Wikidata quasi mai. La data di nascita si scrive solo quando il giocatore viene creato. |

OP3 è un cruscotto di aggregazioni: le sue varianti sono le query e le pipeline della sezione 7 (Q1, Q2, Q4, A1–A3, A5).

## 3. Modellazione

Collezioni: `events` (2.667.508), `matches` (760), `appearances` (30.428), `players` (1.335), `teams` (40), `coaches` (64 dopo la correzione applicata in trasformazione). Dati 1,87 GB, 0,46 GB su disco (compressione WiredTiger).

Il criterio seguito è: si **incorpora** (embedding) ciò che si legge sempre insieme al documento padre e ha una dimensione limitata. Si **referenzia** (referencing) ciò che cresce molto o viene cercato da solo. Quando un'operazione frequente avrebbe bisogno di entrambe le forme, teniamo un modello **ibrido** e accettiamo un dato duplicato, a patto di sapere come riallinearlo.

**Relazione 1: Partita – Evento**
- **Cardinalità:** 1:N. Una partita genera da 2.670 a 4.597 eventi: il caso "uno a moltissimi" (*one-to-squillions*).
- **Scelta:** referencing. Ogni evento è un documento a sé e indica la sua partita con `match_id`. Nell'evento copiamo anche data, stagione e campionato della partita (*extended reference*): non cambiano mai, quindi la copia non va riallineata e chi cerca eventi non deve consultare `matches`.
- **Alternativa scartata:** incorporare gli eventi nella partita. Ogni partita peserebbe troppo. Soprattutto, OP2 e OP4 cercano gli eventi di un giocatore o di una zona in tutte le partite: a ogni lettura servirebbe un `$unwind` di 760 array enormi.
- **Operazioni che motivano la scelta:** OP2, OP4, OP5.
- **Rischio al crescere dei dati:** nessun array cresce: una partita in più aggiunge documenti, non ingrandisce quelli esistenti.
- **Esempio:** `events`, `matches`.

-------------------------------------------

**Relazione 2: Partita – Giocatore (formazioni)**
- **Cardinalità:** N:M con attributi propri: minuti, ruoli con orari, cartellini.
- **Scelta:** ibrida. In `matches` la formazione è incorporata: l'operazione OP1 la legge insieme alla gara. La collezione `appearances` ha invece una riga per ogni coppia partita–giocatore, con età e nazionalità già calcolate, su cui lavora OP3.
- **Alternativa scartata:** tenere la formazione solo dentro matches, senza la collezione appearances. A ogni richiesta OP3 dovrebbe srotolare le formazioni di tutte le partite ($unwind) e cercare in players la data di nascita di ogni giocatore ($lookup) per calcolarne l'età: un join ripetuto in OP3.
- **Operazioni che motivano la scelta:** OP1, OP3, OP5.
- **Rischio al crescere dei dati:** l'array delle formazioni ha un limite naturale (al massimo 47 giocatori nei nostri dati). Il prezzo è la duplicazione: `appearances` ripete `matches.lineups`. Non la correggiamo a mano: la rigeneriamo dalla formazione ogni volta che una partita cambia (OP5).
- **Esempio:** `matches`, `appearances`.

-------------------------------------------

**Relazione 3: Giocatore – Club (carriera da Wikidata)**
- **Cardinalità:** N:M nella realtà, perché un club ha molti giocatori; nel documento diventa 1:N tra il giocatore e le sue voci di carriera, con attributi (date, prestito, presenze). Ogni giocatore ha poche voci: è il caso *one-to-few*.
- **Scelta:** embedding. La carriera è l'array `career` dentro il documento del giocatore, perché giocatore e carriera si leggono e si aggiornano sempre insieme.
- **Alternativa scartata:** una collezione `careers` separata. OP2 farebbe due letture (o un `$lookup`) invece di una sola per `_id`; OP6 non potrebbe più riscrivere la carriera con un solo `$set`, atomico perché tocca un solo documento.
- **Operazioni che motivano la scelta:** OP2, OP6.
- **Rischio al crescere dei dati:** array limitato (al massimo 27 voci), lontanissimo dai 16 MB. Il nome del club si ripete in ogni voce, ma è una copia della fonte che OP6 riscrive a ogni sincronizzazione.
- **Esempio:** `players`.

-------------------------------------------

**Relazione 4: Squadra – Allenatore (periodi in panchina)**
- **Cardinalità:** N:M nel tempo. Una squadra può cambiare allenatore durante la stagione e un allenatore può guidare più squadre in una stagione.
- **Scelta:** ibrida. In `matches` gli allenatori della singola gara, come nella fonte. In `teams` l'array `manager_spells` riassume i periodi in panchina degli allenatori in una squadra, ricavato dalle partite. In `coaches` anagrafica e carriera: un allenatore esiste anche senza squadra, quindi ha una collezione propria.
- **Alternativa scartata:** solo l'allenatore di ogni partita. Per confrontare i minuti dei giovani prima e dopo un cambio in panchina (OP3) bisognerebbe ricostruire i periodi scorrendo tutte le partite della squadra a ogni richiesta.
- **Operazioni che motivano la scelta:** OP1, OP3.
- **Rischio al crescere dei dati:** array limitato (al massimo 9 periodi, il Palermo). `manager_spells` è un dato derivato: non si modifica a mano, si ricalcola dalle partite (OP5).
- **Esempio:** `teams`, `coaches`.

-------------------------------------------

**Relazione 5: Evento – Evento (`related_events`)**
- **Cardinalità:** N:M tra documenti della stessa collezione. Un passaggio è collegato alla sua ricezione, un tiro alla parata, e viceversa: gli eventi formano una rete.
- **Scelta:** referencing. Ogni evento ha l'array `related_events` con gli `_id` degli eventi collegati, come nella fonte.
- **Alternativa scartata:** incorporare gli eventi collegati. I collegamenti vanno nei due sensi (A rimanda a B e B ad A), quindi ogni evento sarebbe copiato più volte, con duplicati da tenere allineati.
- **Operazioni che motivano la scelta:** OP2: gli eventi collegati si leggono con una seconda query `$in` sugli `_id`, servita dall'indice predefinito.
- **Rischio al crescere dei dati:** array piccolo (da 0 a 25 elementi). Seguire lunghe catene di collegamenti non è il punto forte di un database a documenti.
- **Esempio:** `events` (campo `related_events`).

-------------------------------------------

**Relazione 6: Giocatore – Evento e Squadra – Evento**
- **Cardinalità:** 1:N. Ogni evento ha una squadra e, quasi sempre, un giocatore protagonista, che in una stagione arriva fino a 11.399 eventi.
- **Scelta:** referencing con *extended reference*. L'evento contiene l'identificativo e il nome della squadra e del giocatore, più l'età alla partita e l'indicazione Under 23 (`player.u23`).
- **Alternativa scartata:** tenere nell'evento solo gli identificativi. OP4 cerca le azioni degli Under 23: senza `player.u23` servirebbe un `$lookup` per ogni evento, e l'indice geospaziale non potrebbe contenere quel campo.
- **Operazioni che motivano la scelta:** OP2, OP4.
- **Rischio al crescere dei dati:** crescono i documenti, non gli array. L'età vale alla data della partita e la sua parte intera coincide sempre con gli anni compiuti; i nomi sono copie, che riallineiamo da `players` (OP5, OP6).
- **Esempio:** `events`.

-------------------------------------------

**Relazione 7: Squadra – Partita**
- **Cardinalità:** N:M. Ogni partita ha esattamente due squadre e ogni squadra gioca 38 partite.
- **Scelta:** ibrida. In `matches` i campi `home` e `away` contengono identificativo, nome, gol e allenatori delle due squadre; il resto della squadra è in `teams`.
- **Alternativa scartata:** tenere in `matches` solo `team_id`. OP1, che è la lettura più frequente, avrebbe bisogno di un `$lookup` solo per mostrare due nomi.
- **Operazioni che motivano la scelta:** OP1, OP5.
- **Rischio al crescere dei dati:** i sottodocumenti sono sempre due. Il nome della squadra è una copia, ma nella stagione non cambia, quindi non va riallineato.
- **Esempio:** `matches`.

-------------------------------------------

**Relazione 8: Giocatore – Squadra nella stagione**
- **Cardinalità:** N:M. 68 giocatori su 1.335 sono stati in rosa in due squadre nella stessa stagione.
- **Scelta:** embedding di dati derivati. Nel giocatore l'array `teams_2015_16` elenca le sue squadre e `season_totals` contiene minuti, presenze e partite da titolare.
- **Alternativa scartata:** calcolare i totali da `appearances` a ogni richiesta. La classifica di OP3 ordina i giocatori per minuti: senza il totale già salvato servirebbe un `$group`, e nessun indice potrebbe fornire l'ordine.
- **Operazioni che motivano la scelta:** OP2, OP3, OP6.
- **Rischio al crescere dei dati:** il dato è duplicato, ma non lo incrementiamo: OP6 lo ricalcola ogni volta dalle formazioni. Con più stagioni diventerebbe un array con una voce per stagione.
- **Esempio:** `players`.

-------------------------------------------

**Relazione 9: Allenatore – Club (carriera da Wikidata)**
- **Cardinalità:** N:M nella realtà; nel documento 1:N tra l'allenatore e le sue voci di carriera.
- **Scelta:** embedding, come nella relazione 3, ma con due array: `coaching_career` per la carriera da allenatore e `playing_career` per quella da giocatore.
- **Alternativa scartata:** un solo array con un campo "ruolo". Le due carriere hanno fonti diverse, e quando una voce è nell'elenco sbagliato basta spostarla con `$pull` e `$push` (`crud/03_correzioni_array.py`).
- **Operazioni che motivano la scelta:** OP5, che crea l'allenatore se manca.
- **Rischio al crescere dei dati:** array limitato (al massimo 28 voci), che cresce lentamente come per i giocatori.
- **Esempio:** `coaches`.

-------------------------------------------

### Documenti di esempio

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

## 4. Validazione

Ogni regola del validatore (`schema/validators.json`) blocca un errore preciso:
- **tutte le collezioni:** tipi BSON controllati (una data non può arrivare come stringa) e campi necessari alle query obbligatori;
- **`events`, `matches`, `appearances`, `teams`:** `competition` solo "Serie A" o "Premier League";
- **`events`:** `type` tra i 35 tipi StatsBomb; `location` dentro il campo 120×80; con `oneOf`, tiro con xG tra 0 e 1, passaggio deve avere una destinazione;
- **`matches`, `appearances`:** minuti 0–130; in `matches` da 22 a 60 giocatori in formazione;
- **`players`:** `nationality` obbligatoria, minuti stagionali ≥ 0, luogo di nascita GeoJSON con coordinate valide;
- **`teams`, `coaches`:** periodi in panchina e carriere con date e identificativi del tipo giusto.

Esempi di inserimento rifiutato (`schema/test_rifiutati.py`), entrambi con codice 121 `Document failed validation`:

Tiro fuori dal campo, con `location: [130, 40]` (`maximum`):
```
location: items[0] maximum 120, consideredValue 130 ("comparison failed")
```

Tiro senza xG (`oneOf`):
```
oneOf[0] shot: missingProperties ["statsbomb_xg"]
```

Si è deciso di non imporre un vincolo: `wikidata.dob` facoltativa (22 giocatori senza voce Wikidata)

## 5. CRUD

| Script | Operazione | OP |
| --- | --- | --- |
| `crud/01_carica_partita.py` | Ricarica atomica di una partita: delete, insert e sincronizzazione di giocatori e allenatori in un’unica transazione | OP5, OP6 |
| `crud/02_letture.py` | Letture: scheda partita, profilo giocatore, mappa in area | OP1, OP2, OP4 |
| `crud/03_correzioni_array.py` | Update su array annidati (`$pull` e `$push`) e delete dopo il controllo dei riferimenti, in transazione | OP1, OP3 |
| `crud/04_upsert_giocatore.py` | Upsert dei giocatori di una partita (`$set` e `$setOnInsert`), con presenze ed eventi riallineati nella stessa transazione | OP6 |
| `crud/05_coerenza_nomi.py` | Allineamento delle copie di un nome (`updateMany` con `arrayFilters`) | coerenza |

**Coerenza dei dati duplicati.** Alcuni dati sono copiati in più punti per evitare join nelle letture frequenti. Quelli derivati si ricalcolano dalle partite in OP5: minuti stagionali (con OP6), presenze in `appearances`, periodi in panchina e squadre degli allenatori, tutti nella stessa transazione della ricarica, così un errore annulla tutto. Data e stagione copiate negli eventi non cambiano. I nomi si riallineano da `players.name` (caso reale: “Roza” corretto in “Rosa” in 379 copie; in tutto sono stati riallineati 12.017 documenti, quasi sempre per un apostrofo raddoppiato).

## 6. Indici

Misure con MongoDB 9.0.9; i tempi sono mediane di tre prove.

| Indice | OP servite | Stage prima → dopo | docsExamined prima → dopo | keysExamined | nReturned | ms prima → dopo | File explain |
|--------|------------|--------------------|---------------------------|--------------|-----------|-----------------|--------------|
| `events {player.id:1, type:1, match_date:1, index:1}` | OP2 | SORT+COLLSCAN → FETCH+IXSCAN | 2.667.508 → 1.583 | 1.583 | 1.583 | 1.312 → 4 | `op2_*` |
| `events {match_id:1, index:1}` | OP5 | SORT+COLLSCAN → FETCH+IXSCAN | 2.667.508 → 3.683 | 3.683 | 3.683 | 1.076 → 3 | `op5_*` |
| `events {location:"2d", player.u23:1}`, `min:0, max:121` | OP4, Q3, A6 | COLLSCAN → FETCH+IXSCAN | 2.667.508 → 23.463 | 145.768 | 6.357 | 1.356 → 136 | `op4_B_*` |
| `events {team.id:1, match_date:1}` parziale (`type: "Shot"`) | OP2 (tiri di una squadra in un periodo) | COLLSCAN → FETCH+IXSCAN | 2.667.508 → 327 | 327 | 327 | 1.122 → 1 | `tiri_*` |
| `appearances {competition:1, nationality:1, age_at_match:1}` | OP3, Q2, A3 | GROUP+COLLSCAN → GROUP+FETCH+IXSCAN | 30.428 → 1.555 | 1.555 | 20 gruppi | 28 → 16 | `op3_*` |
| `appearances {team_id:1, match_date:1}` | OP3 (per periodo in panchina; A5) | COLLSCAN → FETCH+IXSCAN | 30.428 → 422 | 422 | 422 | 9 → 0 | `a5_periodo_*`, `a5_lookup_*` |
| `players {nationality:1, season_totals.minutes:-1, wikidata.dob:1}` | OP3 (classifica; Q1) | SORT+COLLSCAN → LIMIT+FETCH+IXSCAN | 1.335 → 10 | 214 | 10 | 0 → 0 | `q1_esr_senza_indice.json`, `q1_esr_dopo.json` |
| `players {wikidata.birth_location:"2dsphere"}` | OP3 (area di nascita; Q4) | SORT+COLLSCAN → SORT+FETCH+IXSCAN | 1.335 → 111 | 121 | 57 | 1 → 3 | `q4_2dsphere_*` |

OP1 e l'upsert di OP6 usano l'indice predefinito su _id (per OP1 EXPRESS_IXSCAN, 1 chiave, 1 documento: op1_scheda_partita.json)

**Indice `{player.id, type, match_date, index}` su `events` (composto)**
- *A cosa serve:* Elenca gli eventi di un certo tipo di un giocatore, già in ordine cronologico. È la pagina profilo di OP2: "tutti i passaggi di Alessio Romagnoli nella stagione, dal primo all'ultimo".
- *Come funziona:* l'indice è un elenco ordinato per giocatore, poi per tipo, poi per data e posizione nella partita. MongoDB salta al blocco "Romagnoli – passaggi" e lo legge dall'inizio alla fine: gli eventi escono già ordinati. Prima le uguaglianze, poi l'ordinamento (ESR).
- *Cosa cambia:* senza indice legge tutti i 2.667.508 eventi e li ordina in memoria (1.312 ms), mentre con l'indice legge solo i 1.583 passaggi richiesti, senza ordinamento (4 ms).

**Indice `{match_id, index}` su `events` (composto)**
- *A cosa serve:* Trova tutti gli eventi di una partita, in ordine. Serve a OP5: per ricaricare una partita bisogna prima trovare e cancellare i suoi eventi (circa 3.500).
- *Come funziona:* Elenco ordinato per partita e, dentro la partita, per numero progressivo dell'evento.
- *Cosa cambia:* La lettura passa da 1.076 a 3 ms; la cancellazione da 1.099 a 78 ms, perché senza indice anche per cancellare bisogna scorrere tutta la collezione. Il prezzo: ogni inserimento aggiorna anche gli indici, e inserire i 3.683 eventi del test passa da 74 a 109 ms, accettabile per un'operazione a bassa frequenza.

**Indice `{location:"2d", player.u23}` su `events` (geospaziale 2d composto, `min:0, max:121`)**
- *A cosa serve:* Trova gli eventi avvenuti in una zona del campo. È la mappa di OP4: "tutti i palloni ricevuti in area di rigore da giocatori Under 23". Lo usano anche Q3 (azioni nella trequarti) e A6 (ricezioni vicino al dischetto).
- *Come funziona:* Le coordinate sono punti su un piano 2d (il campo, 120×80). L'indice divide il campo in celle e legge solo quelle che toccano la zona richiesta. Il secondo campo scarta subito gli eventi dei giocatori non Under 23. `max: 121` perché alcuni eventi hanno x = 120.
- *Cosa cambia:* Da 2.667.508 a 23.463 documenti letti, da 1.356 a 136 ms. L'alternativa con `type` al posto di `player.u23` ne legge 57.107 (338 ms).

**Indice `{team.id, match_date}` su `events`, parziale (solo `type: "Shot"`)**
- *A cosa serve:* Trova i tiri di una squadra in un periodo (OP2), ad esempio "i tiri della Juventus nel girone di ritorno".
- *Come funziona:* Un indice parziale contiene solo i documenti che rispettano un filtro: qui i tiri, circa un evento su cento. La query deve contenere `type: "Shot"`, altrimenti MongoDB non può usarlo.
- *Cosa cambia:* Da 2.667.508 a 327 documenti letti, da 1.122 a 1 ms. Pesa 0,27 MB contro i 23,9 MB dell'indice completo sugli stessi campi, che inoltre legge 41.401 documenti (41 ms) perché non distingue i tiri dagli altri eventi.

**Indice `{competition, nationality, age_at_match}` su `appearances` (composto)**
- *A cosa serve:* Seleziona le presenze di un gruppo di giocatori per campionato, nazionalità ed età. È il cruscotto di OP3: "minuti giocati dagli italiani Under 23 in Serie A, squadra per squadra".
- *Come funziona:* Due uguaglianze (campionato, nazionalità), poi l'intervallo sull'età (ESR). `season` è escluso: c'è una sola stagione, e un campo che vale sempre uguale non seleziona nulla.
- *Cosa cambia:* Da 30.428 a 1.555 documenti letti. La collezione è piccola, quindi i millisecondi contano poco (28 → 16).

**Indice `{team_id, match_date}` su `appearances` (composto)**
- *A cosa serve:* Trova le presenze di una squadra tra due date, cioè durante il periodo di un allenatore (OP3). Esempio: "le presenze della Roma con Spalletti, dal 17 gennaio al 14 maggio 2016".
- *Come funziona:* Uguaglianza sulla squadra, poi l'intervallo di date.
- *Cosa cambia:* Una ricerca passa da 30.428 a 422 documenti letti. L'effetto si vede nel `$lookup` di A5, che la ripete per ogni periodo in panchina: da 46 scansioni complete e 1.399.688 documenti letti (702 ms) a 12.412 chiavi (27 ms).

**Indice `{wikidata.birth_location:"2dsphere"}` su `players` (geospaziale 2dsphere)**
- *A cosa serve:* Trova i giocatori nati in un'area geografica (OP3, Q4): "gli italiani nati al Sud e nelle isole che hanno giocato nel 2015/16".
- *Come funziona:* I luoghi di nascita sono punti GeoJSON sulla Terra e le aree sono poligoni: serve il 2dsphere, che calcola sulla sfera.
- *Cosa cambia:* Documenti letti 1.335 senza indici, 111 con il 2dsphere. Il tempo non migliora (1 → 3 ms): su 1.335 giocatori conta che la geometria sia corretta, non la velocità.

**Indici composti – ordine dei campi (ESR)**

Gli indici composti seguono la regola ESR: prima i campi di uguaglianza, poi quelli di ordinamento, infine gli intervalli. Fa eccezione il 2d, in cui il campo geospaziale deve stare per primo. La controprova è stata fatta sull'indice della classifica.

**Indice `{nationality, season_totals.minutes, wikidata.dob}` su `players` (composto)**
- *A cosa serve:* Costruisce la classifica di OP3 (Q1): "i 10 italiani di Serie A nati dal 1995 con più minuti".
- *Come funziona:* Uguaglianza (nazionalità), poi ordinamento (minuti), poi intervallo (data di nascita). L'indice restituisce gli italiani già in ordine di minuti e MongoDB si ferma al decimo che rispetta l'intervallo.
- *Cosa cambia:* Senza indice legge 1.335 giocatori e li ordina in memoria. Con l'indice esamina 214 chiavi e legge 10 documenti.
- *Controprova:* Lo abbiamo confrontato con un indice E-R-S (`nationality`, `wikidata.dob`, minuti), eliminato dopo la misura, su due intervalli di date:

| Intervallo su `wikidata.dob` | E-R-S | E-S-R | Scelta del planner |
|---|---|---|---|
| nati dal 1995 (molto selettivo) | 91 chiavi + SORT in memoria | 214 chiavi, nessun SORT | E-R-S |
| nati dal 1985 (poco selettivo) | 248 chiavi + SORT in memoria | 16 chiavi, nessun SORT | E-S-R |


**Indice scartato: `{type}` su `events`**
- *A cosa servirebbe:* Trova tutti gli eventi di un tipo, ad esempio tutti i passaggi.
- *Perché non funziona:* `type` ha solo 33 valori nei nostri dati e pochi tipi coprono quasi tutti gli eventi, quindi l'indice seleziona poco.
- *Cosa mostra la misura:* Sui passaggi si passa da 1.179 a 902 ms leggendo gli stessi documenti. Sui quattro tipi più comuni è dannoso: 1.082 ms con COLLSCAN, 2.091 con l'indice (e il planner lo usa comunque senza valutare piani alternativi).
- *Costo:* rallenterebbe ogni inserimento di OP5.

## 7. Query e aggregation

Script: `queries/01_query_e_aggregation.py`; risultati in `queries/risultati/`, explain in `explain/queries/`.

### Query

**Q1 – I 10 Under 21 con più minuti, italiani e inglesi** (confronto, proiezione, ordinamento, limit)

```js
// squadre: _id delle squadre di Serie A (o Premier League), letti da teams
db.players.find({ nationality: "Italy" /* oppure "England" */, "wikidata.dob": { $gte: ISODate("1995-01-01") },
                  "teams_2015_16.team_id": { $in: squadre }, "season_totals.minutes": { $gt: 0 } },
                { _id: 0, name: 1, "wikidata.dob": 1, "season_totals.minutes": 1, "teams_2015_16.team": 1 })
          .sort({ "season_totals.minutes": -1 }).limit(10)
```

*A cosa serve.* È la classifica del cruscotto (OP3): chi sono i ragazzi nati dal 1995 a cui gli allenatori hanno dato più spazio nel 2015/16. Mettere fianco a fianco le due liste mostra subito se un campionato punta su pochi giovani o su molti. Il filtro sulle squadre tiene solo gli italiani di Serie A e gli inglesi di Premier League.

*Esecuzione.* Indice ESR su `players`: 214 e 120 chiavi esaminate, 10 documenti letti, meno di 1 ms (`Q1_italia`, `Q1_inghilterra`).

*Risultato.* I 10 italiani sommano 12.349 minuti, gli inglesi 9.360, ma con una distribuzione molto diversa. In Italia superano i 2.000 minuti solo in tre: Romagnoli (3.184), Donnarumma (2.785) e Gollini (2.458), due dei quali portieri; dal settimo in poi nessuno supera i 410 minuti. In Inghilterra solo Alli supera i 2.000 minuti, ma i minuti sono distribuiti meglio: anche il decimo (Ojo) arriva a 426, e compaiono Rashford, Grealish, Gomez e Loftus-Cheek. Tra i primi 10, quindi, il minutaggio italiano è più concentrato su pochi giocatori. La classifica da sola non dice quanti giovani siano stati impiegati in tutto nei due campionati.

**Q2 – Under 23 arrivati in nazionale maggiore** (operatori su array, proiezione posizionale)

```js
// coorte: giocatori del paese da 18 a 22 anni con minuti nel proprio campionato, letti da appearances
// nazionale: "Q676899" per l'Italia, "Q47762" per l'Inghilterra
db.players.find({ _id: { $in: coorte },
                  career: { $elemMatch: { club_qid: nazionale, apps: { $gt: 0 }, start: { $gte: ISODate("2016-07-01") } },
                            $not: { $elemMatch: { club_qid: nazionale,
                                                  $or: [ { start: { $lt: ISODate("2016-07-01") } }, { start: null } ] } } } },
                { name: 1, "wikidata.dob": 1, "career.$": 1 })
```

*A cosa serve.* Collega il presente al futuro: tra i giovani che giocavano nel 2015/16, chi è poi arrivato nella nazionale maggiore del proprio paese? Consideriamo chi aveva da 18 a 22 anni e ha giocato almeno un minuto nel proprio campionato, la stessa coorte di A3. `$elemMatch` cerca nella carriera una voce che sia la nazionale, abbia almeno una presenza *e* cominci dopo la fine della stagione; `$not` esclude chi in nazionale c'era già o ha una voce senza data; `career.$` restituisce solo quella voce, con le presenze, invece dell'intera carriera.

*Esecuzione.* La coorte si legge con l'indice di OP3: 2.358 chiavi, 108 giocatori, 17 ms (`Q2_coorte`). Le due ricerche usano l'indice predefinito su `_id`: 99 e 111 chiavi, 51 e 57 documenti letti, meno di 1 ms (`Q2_italia`, `Q2_inghilterra`).

*Risultato.* Ci sono arrivati 8 italiani su 51 (15,7%) e 9 inglesi su 57 (15,8%): le due quote sono praticamente uguali. Tra gli italiani i più impiegati erano Belotti, Berardi e Pellegrini, tra gli inglesi Redmond, Ward-Prowse e Grealish. Il dato va però letto insieme ad A3, perché qui non compare chi in nazionale c'era già, e in Inghilterra sono molti: Kane, Dier, Barkley, Stones e Alli. Restano fuori anche Donnarumma, che non aveva ancora 18 anni, e Romagnoli, la cui data in Wikidata (1° gennaio 2016) può indicare soltanto l'anno. Il significato pratico è che, dopo quella stagione, i due paesi hanno portato in nazionale la stessa quota di giovani, ma l'Inghilterra partiva da un gruppo che ne aveva già di più.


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

*Risultato.* 6.333 azioni: 3.286 tiri, 1.718 passaggi decisivi e 1.329 dribbling riusciti. I più attivi sono Harry Kane (225), Paulo Dybala (203) e Ross Barkley (201); il primo italiano è Domenico Berardi (142), settimo. Il giovane che incide negli ultimi metri c'è anche in Serie A, ma in testa ci sono un argentino e due inglesi.

**Q4 – Italiani che hanno giocato, per area di nascita** (geospaziale su GeoJSON)

```js
// inSerieA: db.appearances.distinct("player_id", { competition: "Serie A", season: "2015/2016",
//                                                  nationality: "Italy", minutes: { $gt: 0 } })
db.players.find({ _id: { $in: inSerieA }, nationality: "Italy",
                  "wikidata.birth_location": { $geoWithin: { $geometry: /* poligono di Nord, Centro o Sud e isole */ } } },
                { _id: 0, name: 1, "wikidata.birthplace": 1, "wikidata.dob": 1, "season_totals.minutes": 1 })
          .sort({ "wikidata.dob": -1 })
```

*A cosa serve.* Risponde a una domanda territoriale del cruscotto (OP3): da quali zone d'Italia vengono i calciatori italiani che giocano in Serie A? Le aree sono poligoni approssimati delle macro-aree ISTAT (`queries/aree_italia.geojson`); l'ordine per data di nascita mette in testa i più giovani. I giocatori si scelgono prima da `appearances`, così restano solo quelli con minuti in Serie A.

*Esecuzione.* Indice 2dsphere: per il Sud 121 chiavi, 111 documenti letti, 57 giocatori, 3 ms.

*Risultato.* Hanno giocato 111 italiani nati al Nord, 62 al Centro e 57 al Sud e nelle isole. Il Nord dà circa metà dei giocatori, il Sud e le isole circa un quarto. Il dataset non contiene la popolazione delle aree, quindi queste quote da sole non misurano uno squilibrio. Inoltre riguardano tutti gli italiani impiegati, non solo i giovani: indicano dove approfondire, non una causa. I nomi più noti del Sud sono Donnarumma (Castellammare di Stabia) e Berardi (Cariati).

### Pipeline di aggregation

**Pipeline A1 – quota di minuti U23 per squadra** (≥3 stage) · COLLSCAN su 30.428 presenze, 268 ms

| Stage | Ruolo (1 riga) |
|-------|----------------|
| `$match` | seleziona la stagione ed esclude le presenze da portiere (`positions: {$ne: "Goalkeeper"}`) |
| `$group` | per squadra: minuti totali, minuti U23, minuti U23 di casa (`$cond`) |
| `$project` | calcola le quote percentuali |
| `$sort` | ordina per campionato e quota |

*Perché l'ordine conta.* `$match` sta in testa perché è l'unico punto in cui un filtro riduce le presenze da elaborare e può usare un indice; spostato dopo `$group` filtrerebbe solo i gruppi già calcolati, dopo aver letto e sommato tutto.

*Risultato.* In Serie A le squadre che danno più minuti agli U23 italiani sono Torino (13,1%), Sassuolo (12,9%) e Milan (12,7%); in Premier Tottenham arriva al 26,7% ed Everton al 18,6%. Il dato più eloquente sono le squadre che danno spazio ai giovani ma non a quelli del paese: la Roma dà agli U23 il 23,2% dei minuti, ma solo lo 0,7% agli italiani; Udinese e Inter danno il 17,9% e il 12,8% agli U23 e lo 0,0% agli U23 italiani.

| Campionato | Posizione (per minuti agli U23 del paese) | Squadra | Minuti agli U23 | Minuti agli U23 del paese |
|---|---|---|---|---|
| Serie A | 1ª | Torino | 18,5% | 13,1% |
| Serie A | 2ª | Sassuolo | 17,6% | 12,9% |
| Serie A | 3ª | AC Milan | 16,8% | 12,7% |
| Serie A | 18ª | Inter Milan | 12,8% | 0,0% |
| Serie A | 19ª | Napoli | 9,7% | 0,0% |
| Serie A | 20ª | Udinese | 17,9% | 0,0% |
| Premier League | 1ª | Tottenham Hotspur | 31,3% | 26,7% |
| Premier League | 2ª | Everton | 36,1% | 18,6% |
| Premier League | 3ª | Norwich City | 10,0% | 10,0% |
| Premier League | 18ª | AFC Bournemouth | 1,2% | 0,0% |
| Premier League | 19ª | Stoke City | 1,6% | 0,0% |
| Premier League | 20ª | Watford | 5,6% | 0,0% |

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

*Perché l'ordine conta.* Le finestre (`$setWindowFields`) vengono dopo i raggruppamenti, così lavorano su poche decine di documenti invece che sulle 30.428 presenze. Il `$group` per squadra precede quello per fascia perché serve a sapere quali squadre danno minuti a ogni fascia: invertiti, le squadre senza minuti sparirebbero e non si potrebbero contare.

*Risultato (portieri esclusi).* Gli U23 hanno il 16,0% dei minuti in Serie A e il 12,2% in Premier, ma gli U23 la cui nazionalità è la stessa del paese in cui giocano sono alla pari (4,7% contro 5,3%; in entrambi i campionati 2 squadre su 20 non danno loro minuti). La differenza viene dagli U23 stranieri, che hanno l'11,3% dei minuti in Serie A e il 7,0% in Premier. Quasi metà dei minuti giocati dagli italiani va a chi ha 29 anni o più (45,8%, di cui 18,6% agli Over 32, contro 29,3% e 8,2% degli inglesi), mentre agli U23 va l'11,4% contro il 17,5%. Tra gli stranieri i due campionati non differiscono così (29 anni o più: 27,6% in Serie A, 30,6% in Premier). In quella stagione, quindi, i minuti degli italiani erano distribuiti su età più alte di quelli degli inglesi. È la fotografia di un solo anno: non dice se la differenza sia stabile né da che cosa dipenda.

Quota dei minuti di ogni gruppo per fascia d'età (ogni riga somma a 100%, minuti a età ignota trascurabili):

| Campionato | Gruppo | Minuti del gruppo sul campionato | <23 | 23-28 | 29-32 | >32 |
|---|---|---|---|---|---|---|
| Serie A | italiani | 41,3% | 11,4% | 42,8% | 27,1% | 18,6% |
| Serie A | stranieri | 58,7% | 19,2% | 53,1% | 22,5% | 5,1% |
| Premier League | inglesi | 30,0% | 17,5% | 53,2% | 21,1% | 8,2% |
| Premier League | stranieri | 70,0% | 9,9% | 59,5% | 26,6% | 4,0% |

**Pipeline A3 – minutaggio e voci di nazionale maggiore nello snapshot Wikidata** (`$lookup`) · indice OP3: 2.358 chiavi, 108 ricerche nel `$lookup`, 21 ms

| Stage | Ruolo (1 riga) |
|-------|----------------|
| `$match` | presenze con minuti giocati ed età alla gara di almeno 18 anni e meno di 23: italiani in Serie A, inglesi in Premier (`$or`: due scansioni dell'indice di OP3) |
| `$group` | minuti 2015/16 per giocatore |
| `$lookup` | carriera fino al 2026 da `players` |
| `$set` | estrae la carriera, vuota se il giocatore non ha voce Wikidata |
| `$set` | voci di carriera nella nazionale maggiore del proprio paese |
| `$set` | esito del giocatore (`$switch`): entrato dopo la stagione, già in nazionale, data incerta, nessuna voce |
| `$group` | per nazionalità e fascia di minuti: giocatori per ogni esito |
| `$sort` | ordina le fasce |

*Perché l'ordine conta.* `$group` sta prima di `$lookup` perché il join si paga una volta per documento: raggruppando prima, le ricerche in `players` scendono da una per presenza a una per giocatore (108).

*Cosa misura.* È la coorte "dieci anni dopo", la stessa di Q2: i giovani da 18 a 22 anni che hanno giocato nel proprio campionato nel 2015/16, divisi per minuti, e quanti di loro hanno nella carriera Wikidata una voce della nazionale maggiore del proprio paese. Distinguiamo chi ci è entrato dopo la stagione da chi ha una voce qualsiasi, anche precedente o con data incerta.

*Risultato.* Hanno una voce di carriera in nazionale maggiore 13 italiani su 51 (25%) e 23 inglesi su 57 (40%). La differenza viene da chi c'era già prima della fine della stagione: 2 italiani contro 9 inglesi, a cui si aggiungono 3 e 5 casi con data incerta. Contando solo chi è entrato dopo, i due paesi sono alla pari (8 su 51 e 9 su 57, come in Q2). In pratica i giovani inglesi arrivavano in nazionale prima, non più spesso negli anni successivi. Le fasce con più minuti contano pochi giocatori, quindi le loro percentuali vanno lette con cautela.

| Minuti idonei nel 2015/16 | Italiani entrati dopo | Inglesi entrati dopo | Italiani in nazionale (tutte le voci) | Inglesi in nazionale (tutte le voci) |
|---|---|---|---|---|
| meno di 500 | 4 su 26 (15%) | 6 su 38 (16%) | 5 su 26 (19%) | 11 su 38 (29%) |
| da 500 a 1.500 | 2 su 17 (12%) | 1 su 10 (10%) | 4 su 17 (24%) | 3 su 10 (30%) |
| da 1.500 a 2.500 | 1 su 6 (17%) | 1 su 2 (50%) | 2 su 6 (33%) | 2 su 2 (100%) |
| oltre 2.500 | 1 su 2 (50%) | 1 su 7 (14%) | 2 su 2 (100%) | 7 su 7 (100%) |
| **totale** | **8 su 51 (16%)** | **9 su 57 (16%)** | **13 su 51 (25%)** | **23 su 57 (40%)** |

I minuti idonei sono quelli giocati tra i 18 e i 22 anni: per chi compie 23 anni durante la stagione il totale è parziale. Escludendo chi era già in nazionale, ma non i casi con data incerta (3 italiani e 5 inglesi), gli ingressi successivi sono 8 su 49 (16%) per l'Italia e 9 su 48 (19%) per l'Inghilterra.

**Pipeline A4 – distanza dei tiri dalla porta, per campionato** · COLLSCAN su 2.667.508 eventi, 19.693 tiri, 2.213 ms

| Stage | Ruolo (1 riga) |
|-------|----------------|
| `$match` | tiri esclusi i rigori |
| `$set` | distanza dal centro della porta (Pitagora) |
| `$lookup` | nazionalità del tiratore |
| `$set` | fascia di distanza e nazionalità |
| `$set` | gruppo: U23 del paese / U23 stranieri / Over 23, nel campionato del tiro |
| `$group` | tiri, distanza media, xG medio e totale, gol per campionato, gruppo e fascia |
| `$sort` | ordina per campionato, gruppo e fascia |

*Perché l'ordine conta.* `$match` per primo porta i documenti da 2,67 milioni a 19.693 tiri prima del `$lookup`, che così cerca la nazionalità solo per i tiri. 

*Alternativa scartata.* Una versione alternativa della pipeline con l'utilizzo di `$geoNear` è stata scartata, e verrà discussa nella sezione 8.

*Risultato.* In Serie A gli U23 italiani segnano il 6,6% dei tiri contro l'8,9% degli Over 23: una differenza di 2,3 punti percentuali, non abbastanza netta da escludere il caso (test sulle due proporzioni: p ≈ 0,08). Segnano 6,5 gol in meno di quanto previsto dagli xG, ma su 512 tiri lo scarto è compatibile con il caso. Gli U23 stranieri in Serie A segnano l'8,1% e superano gli xG: il dato è compatibile con giovani italiani meno pronti, ma anche con un effetto di selezione (i giovani stranieri arrivano già scelti tra i migliori, gli Over 23 sono chi è rimasto ad alto livello). In Premier League gli U23 inglesi (10,3%) sono in linea con gli altri gruppi.

Tiri esclusi i rigori, totali per gruppo:

| Campionato | Gruppo | Tiri | Gol | Gol su tiri | xG | Gol − xG |
|---|---|---|---|---|---|---|
| Serie A | U23 italiani | 512 | 34 | 6,6% | 40,5 | −6,5 |
| Serie A | U23 stranieri | 1.287 | 104 | 8,1% | 97,9 | +6,1 |
| Serie A | Over 23 / età ignota | 8.078 | 720 | 8,9% | 687,6 | +32,4 |
| Premier League | U23 inglesi | 697 | 72 | 10,3% | 62,5 | +9,5 |
| Premier League | U23 stranieri | 766 | 81 | 10,6% | 79,5 | +1,5 |
| Premier League | Over 23 / età ignota | 8.353 | 760 | 9,1% | 758,1 | +1,9 |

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

*Perché l'ordine conta.* `$match` prima di `$unwind` esclude subito le 24 squadre senza cambi in panchina, che non verrebbero mai usate. Il `$group` dentro la pipeline del `$lookup` somma le presenze sul posto e restituisce un documento per periodo invece di tutte le presenze.

*Risultato.* In 16 squadre con più allenatori il cambio non sposta in modo sistematico i minuti agli U23 del paese: chi dava poco spazio continua a darne poco (Udinese 0,0% con entrambi gli allenatori, Roma e Sampdoria sotto l'1%). Le variazioni maggiori sono poche e vanno nei due sensi (Verona da 5,1% a 11,2% con Delneri, Bologna da 9,7% a 2,1% con Donadoni). Il dato è compatibile con un peso del club maggiore di quello dell'allenatore, ma non lo dimostra: la stagione è una sola, alcuni periodi durano una partita, e infortuni, rosa e calendario non sono considerati.

| Campionato | Squadra | Periodi in panchina: allenatore (partite) e minuti agli U23 del paese |
|---|---|---|
| Serie A | AC Milan | Mihajlović (32) 17,2% → Brocchi (6) 25,7% |
| Serie A | AS Roma | Garcia (19) 0,3% → Spalletti (19) 0,9% |
| Serie A | Bologna | Rossi (10) 9,7% → Donadoni (28) 2,1% |
| Serie A | Carpi | Castori (6) 2,8% → Sannino (5) 4,2% → Castori (27) 1,2% |
| Serie A | Hellas Verona | Mandorlini (14) 5,1% → Delneri (24) 11,2% |
| Serie A | Lazio | Pioli (31) 4,1% → Inzaghi (7) 1,1% |
| Serie A | Palermo | Iachini (12) 0,6% → Ballardini (7) 9,6% → Schelotto (1) 16,2% → senza allenatore indicato (1) 9,1% → Tedesco (3) 10,1% → Bosi (1) 6,9% → Iachini (3) 12,1% → Novellino (4) 7,1% → Ballardini (6) 2,7% |
| Serie A | Sampdoria | Zenga (12) 0,5% → Montella (26) 0,2% |
| Serie A | Udinese | Colantuono (29) 0,0% → De Canio (9) 0,0% |
| Premier League | Aston Villa | Sherwood (10) 5,5% → MacDonald (1) 6,3% → Garde (20) 1,1% → Black (7) 1,2% |
| Premier League | Chelsea | Mourinho (16) 0,4% → Holland (1) 0,0% → Hiddink (21) 2,2% |
| Premier League | Everton | Martínez (37) 16,4% → Unsworth (1) 36,4% |
| Premier League | Liverpool | Rodgers (8) 8,4% → Klopp (30) 5,6% |
| Premier League | Newcastle United | McClaren (28) 3,2% → Benítez (10) 7,1% |
| Premier League | Sunderland | Advocaat (8) 0,6% → Allardyce (30) 4,2% |
| Premier League | Swansea City | Monk (15) 0,0% → Curtis (7) 1,3% → Guidolin (6) 0,0% → Curtis / Guidolin (2) 0,0% → Guidolin (8) 0,0% |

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

*Perché l'ordine conta.* `$geoNear` deve essere il primo stage: è l'unico che può usare l'indice geospaziale. Il `$group` subito dopo riduce 3.503 tentativi di ricezione a un documento per giocatore prima dell'unione con `appearances`. Il `$match` sui minuti può stare solo dopo il secondo `$group`, perché i minuti di un giocatore esistono solo dopo averli sommati.

*Cosa misura.* Tutti gli eventi `Ball Receipt*` che rispettano i filtri, anche quelli `Incomplete`: conta quante volte un attaccante si fa trovare vicino al dischetto, anche se il pallone poi non arriva.

*Risultato.* Gli U23 del paese registrano meno tentativi di ricezione per 90' degli U23 stranieri in entrambi i campionati. Tasso aggregato (mediana dei tassi individuali): Serie A 4,48 (2,80) contro 4,77 (4,03), Premier 3,78 (2,03) contro 5,37 (3,23). Campioni piccoli: 5, 19, 12 e 12 giocatori. Approssimazione: se in una partita il giocatore ha più ruoli, i minuti sono divisi in parti uguali (un calciatore che gioca in difesa ha meno probabilità di segnare rispetto a chi gioca in attacco).

| Campionato | Gruppo | Giocatori | Ricezioni per 90' (aggregato) | Ricezioni per 90' (mediana) |
|---|---|---|---|---|
| Serie A | U23 italiani | 5 | 4,48 | 2,80 |
| Serie A | U23 stranieri | 19 | 4,77 | 4,03 |
| Premier League | U23 inglesi | 12 | 3,78 | 2,03 |
| Premier League | U23 stranieri | 12 | 5,37 | 3,23 |

## 8. Riflessione critica e uso dell'AI

Nelle parti più tecniche e legate all'ottenimento dei dati e a migliorie al formato dell'homework (script di download, import e preprocessing dei dati StatsBomb e Wikidata e salvataggio automatico degli output di explain() e stats()) è stato utile considerare suggerimenti attraverso l'utilizzo dell'AI. Lo stesso vale per i validatori, per la sincronizzazione tra OP5 e OP6 con i relativi test, per l'esecuzione delle misure e per la revisione finale di script e relazione.

Un suggerimento rifiutato riguarda la pipeline A4: usare $geoNear sull'indice 2d di OP4. Sembrava la scelta naturale, ma $geoNear serve a trovare i punti più vicini a un riferimento, mentre A4 ha bisogno della distanza di tutti i tiri. L'unico modo per renderlo veloce era fissare un raggio, che però avrebbe escluso quasi un terzo dei tiri, proprio quelli da lontano. Abbiamo quindi scartato questa soluzione: la distanza dalla porta è un attributo di ogni tiro, da calcolare, non qualcosa da cercare.

I dati mostrano che nel 2015/16 la Serie A dava ai giovani stranieri l'11,3% dei minuti (Premier 7,0%) e quasi metà dei minuti degli italiani (45,8%) andava a chi aveva 29 anni o più. Sono associazioni, non cause: una sola stagione, gruppi piccoli e una fonte, Wikidata, incompleta per alcuni giocatori. Soprattutto non vediamo dove giocavano i giovani esclusi: Serie B, prestiti, Primavera. Con i dati commerciali di StatsBomb si potrebbe seguire la stessa coorte stagione per stagione fino a oggi, anche nelle serie minori, sostituendo le carriere di Wikidata con molte altre partite giocate, per avere un quadro più preciso per l'analisi di tutto il movimento calcistico italiano, per avere altri tipi di risposte.
