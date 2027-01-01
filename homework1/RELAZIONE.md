# Relazione - SAI - Giovani promesse
Componenti: Annunziata Armando, 0622702607 – Iannone Ursula Giovanna, IE22700126 – Stanco Mario, IE22700225

## Dominio e applicazione

Il progetto studia la crisi dei calciatori italiani, tornata d'attualità dopo il terzo Mondiale consecutivo mancato dall'Italia. Confronta la Serie A e la Premier League inglese nella stagione 2015/16 e segue le carriere dei giocatori fino ad oggi. Il termine di paragone è una nazione che oggi produce molti giocatori di talento: vogliamo vedere quanto spazio i due campionati davano allora ai giovani di casa e che strada hanno fatto dopo.

L'applicazione immaginata è un **osservatorio per analisti federali, scout e giornalisti**: consulta partite e profili, misura i minuti concessi ai giovani, confronta il loro utilizzo in campo con quello dei veterani e ricostruisce il percorso successivo.

Attraverso le fonti **StatsBomb Open Data** e **Wikidata** otteniamo informazioni rispettivamente su 760 partite complete, circa 2,3 GB di JSON con eventi, formazioni e allenatori, oltre che date di nascita, carriere e presenze.

<img src="statsbomb-logo.png" alt="StatsBomb" width="160">


## 1. Operazioni e workload

| ID  | Operazione | Tipo (R/W) | Frequenza stimata (A/M/B) | Campi di filtro/ordinamento | Motivazione della stima |
|-----|------------|------------|---------------------------|-----------------------------|-------------------------------------|
| OP1 | Scheda partita: dati, allenatori e formazioni con minuti (`matches`) | R | A | `_id` (match_id) | È la pagina d'ingresso di ogni analisi: un solo documento che contiene formazioni e proiezioni dei campi utili. |
| OP2 | Profilo giocatore e squadra: anagrafica e carriera del giocatore (`players`); eventi del giocatore di un tipo (passaggio, tiro...) in ordine cronologico, con gli eventi collegati; tiri di una squadra in un periodo (`events`) | R | A | `players._id`; `player.id` (=), `type` (=), ordinamento `match_date`, `index`; `_id` (`$in` sui `related_events`); `team.id` (=), `type: "Shot"`, `match_date` (range) | È la vista più usata da scout e analisti, ripetuta su molti giocatori. |
| OP3 | Cruscotto giovani: quota di minuti per età e nazionalità (`appearances`); per squadra e periodo in panchina (`teams` → `appearances`); classifica per minuti e per area di nascita (`players`) | R | M | `competition`, `nationality` (=), `age_at_match` (range); `team_id` (=), `match_date` (range); `nationality` (=), ordinamento `season_totals.minutes`, `wikidata.dob` (range); `wikidata.birth_location` (`$geoWithin`) | Report settimanali e confronti prima/dopo un cambio di allenatore, non consultati a ogni accesso. |
| OP4 | Mappa del campo: azioni eseguite in una zona o entro un raggio da un punto, distanza dei tiri dalla porta (`events`) | R | M | `location` (`$geoWithin` / `$geoNear`), `player.u23` (=), `type` (=) | Analisi tattica su richiesta (es. tocchi in area degli attaccanti U23). |
| OP5 | Caricamento (o ricaricamento) di una partita in un'unica transazione: partita, formazioni ed eventi, sincronizzazione dei giocatori (OP6), poi ricalcolo delle presenze, dei periodi in panchina e delle squadre degli allenatori (tutte le collezioni) | W | B | `_id` / `match_id` (=), ordinamento `index` | Avviene una volta per partita a fine gara, ma inserisce circa 3.500 eventi in blocco. |
| OP6 | Sincronizzazione dei giocatori di una partita (upsert): aggiorna i campi Wikidata diversi dalla data di nascita, la carriera, le squadre e i minuti stagionali; crea il giocatore alla sua prima partita (`players`). Fa parte di OP5, ma si può eseguire anche da sola | W | B | `_id` (player_id); `matches.lineups.player_id` (`$in`) | Dopo ogni caricamento di partita, i minuti stagionali dei giocatori cambiano, i dati Wikidata quasi mai. La data di nascita si scrive solo quando il giocatore viene creato. |

OP3 è un cruscotto di aggregazioni: le sue varianti sono Q1, Q2, Q4, A1–A3 e A5 della sezione 6. Q3, A4 e A6 sono varianti di OP4.

## 2. Modellazione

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
- **Alternativa scartata:** tenere la formazione solo dentro matches. A ogni richiesta OP3 dovrebbe srotolare le formazioni di tutte le partite ($unwind) e cercare in players la data di nascita di ogni giocatore ($lookup) per calcolarne l'età.
- **Operazioni che motivano la scelta:** OP1, OP3, OP5.
- **Rischio al crescere dei dati:** l'array delle formazioni ha un limite naturale (al massimo 47 giocatori). Il prezzo è la duplicazione: `appearances` ripete `matches.lineups`. Non la correggiamo a mano: la rigeneriamo dalla formazione ogni volta che una partita cambia (OP5).
- **Esempio:** `matches`, `appearances`.

-------------------------------------------

**Relazione 3: Giocatore – Club (carriera da Wikidata)**
- **Cardinalità:** N:M nella realtà, perché un club ha molti giocatori; nel documento diventa 1:N tra il giocatore e le sue voci di carriera, con attributi (date, prestito, presenze). Ogni giocatore ha poche voci (*one-to-few*).
- **Scelta:** embedding. La carriera è l'array `career` dentro il documento del giocatore, perché giocatore e carriera si leggono e si aggiornano sempre insieme.
- **Alternativa scartata:** una collezione `careers` separata. OP2 farebbe due letture (o un `$lookup`) invece di una sola per `_id`; OP6 non potrebbe più riscrivere la carriera con un solo `$set`, atomico perché tocca un solo documento.
- **Operazioni che motivano la scelta:** OP2, OP6.
- **Rischio al crescere dei dati:** array limitato (al massimo 27 voci), lontanissimo dai 16 MB. Il nome del club si ripete in ogni voce, ma OP6 lo riscrive a ogni sincronizzazione.
- **Esempio:** `players`.

-------------------------------------------

**Relazione 4: Squadra – Allenatore (periodi in panchina)**
- **Cardinalità:** N:M nel tempo. Una squadra può cambiare allenatore durante la stagione e un allenatore può guidarne più di una.
- **Scelta:** ibrida. In `matches` gli allenatori della singola gara, come nella fonte. In `teams` l'array `manager_spells` riassume i periodi in panchina degli allenatori, ricavato dalle partite. In `coaches` anagrafica e carriera: un allenatore esiste anche senza squadra, quindi ha una collezione propria.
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
- **Operazioni che motivano la scelta:** OP5, che se manca crea l'allenatore, con le sue carriere, in un solo documento.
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

## 3. Validazione

Regole: `schema/validators.json`.

- **Tutte le collezioni:** tipi BSON e campi obbligatori. Una data salvata come testo falserebbe gli intervalli; senza un campo il documento sparirebbe dalle query.
- **`events`:** `type` e `competition` a elenco chiuso, `location` dentro il campo 120×80, xG nei tiri, destinazione nei passaggi (`oneOf`), o mappe e conteggi sarebbero sbagliati.
- **`matches`, `appearances`:** minuti 0–130, formazioni di 22–60 giocatori: valori impossibili falserebbero le quote.
- **`players`:** luogo di nascita GeoJSON valido, per la ricerca per area.
- **`teams`, `coaches`:** periodi e carriere con date vere, per ordinarli.

Esempi di inserimento rifiutato (`schema/test_rifiutati.py`):

- Tiro fuori dal campo, `location: [130, 40]` → `maximum` →
```
location: items[0] maximum 120, consideredValue 130 ("comparison failed")
```
- Tiro senza xG → `oneOf` →
```
oneOf[0] shot: missingProperties ["statsbomb_xg"]
```

Vincolo NON imposto e motivo: `wikidata.dob`. Manca per 22 giocatori: scartarli lascerebbe presenze senza giocatore.

## 4. CRUD

| Script | Operazione | OP |
| --- | --- | --- |
| `crud/01_carica_partita.py` | Ricarica atomica di una partita: delete, insert e sincronizzazione di giocatori e allenatori in un’unica transazione | OP5, OP6 |
| `crud/02_letture.py` | Letture: scheda partita, profilo giocatore, mappa in area | OP1, OP2, OP4 |
| `crud/03_correzioni_array.py` | Update su array annidati (`$pull` e `$push`) e delete dopo il controllo dei riferimenti, in transazione | OP1, OP3 |
| `crud/04_upsert_giocatore.py` | Upsert dei giocatori di una partita (`$set` e `$setOnInsert`), con presenze ed eventi riallineati nella stessa transazione | OP6 |
| `crud/05_coerenza_nomi.py` | Allineamento delle copie di un nome (`updateMany` con `arrayFilters`) | coerenza |

**Coerenza dei dati duplicati.** Alcuni dati sono copiati in più punti per evitare join nelle letture frequenti. Quelli derivati si ricalcolano dalle partite in OP5: minuti stagionali (con OP6), presenze in `appearances`, periodi in panchina e squadre degli allenatori, tutti nella stessa transazione della ricarica, così un errore annulla tutto. Data e stagione copiate negli eventi non cambiano. I nomi si riallineano da `players.name` (caso reale: “Roza” corretto in “Rosa” in 379 copie; in tutto 12.017 documenti, quasi sempre per un apostrofo raddoppiato).

## 5. Indici

Misure con MongoDB 8.0.38; i tempi sono mediane di tre prove. Sotto i 10 ms contano i documenti letti, non il tempo.

| Indice | OP servite | Stage prima → dopo | docsExamined prima → dopo | keysExamined | nReturned | ms prima → dopo | File explain |
|--------|------------|--------------------|---------------------------|--------------|-----------|-----------------|--------------|
| `events {player.id:1, type:1, match_date:1, index:1}` | OP2 | SORT+COLLSCAN → FETCH+IXSCAN | 2.667.508 → 1.583 | 1.583 | 1.583 | 826 → 2 | `op2_*` |
| `events {match_id:1, index:1}` | OP5 | SORT+COLLSCAN → FETCH+IXSCAN | 2.667.508 → 3.683 | 3.683 | 3.683 | 913 → 1 | `op5_*` |
| `events {location:"2d", player.u23:1}`, `min:0, max:121` | OP4, Q3, A6 | COLLSCAN → FETCH+IXSCAN | 2.667.508 → 23.463 | 145.768 | 6.357 | 846 → 90 | `op4_B_*` |
| `events {type:1, team.id:1, match_date:1}` parziale (`type: "Shot"`) | OP2 (tiri di una squadra in un periodo) | COLLSCAN → FETCH+IXSCAN | 2.667.508 → 327 | 327 | 327 | 778 → 0 | `tiri_*` |
| lo stesso | OP4 (tutti i tiri, A4) | COLLSCAN → FETCH+IXSCAN | 2.667.508 → 19.905 | 19.905 | 19.693 | 739 → 44 | `a4_tiri_*` |
| `appearances {match_id:1}` | OP5 | COLLSCAN → FETCH+IXSCAN | 30.428 → 36 | 36 | 36 | 6 → 0 | `op5_presenze_*` |
| `appearances {competition:1, nationality:1, age_at_match:1}` | OP3, Q2, A3 | GROUP+COLLSCAN → GROUP+FETCH+IXSCAN | 30.428 → 1.555 | 1.555 | 20 gruppi | 8 → 1 | `op3_*` |
| `appearances {team_id:1, match_date:1}` | OP3 (per periodo in panchina; A5) | COLLSCAN → FETCH+IXSCAN | 30.428 → 422 | 422 | 422 | 6 → 0 | `a5_periodo_*`, `a5_lookup_*` |
| `players {nationality:1, season_totals.minutes:-1, wikidata.dob:1}` | OP3 (classifica; Q1) | SORT+COLLSCAN → LIMIT+FETCH+IXSCAN | 1.335 → 10 | 214 | 10 | 0 → 0 | `q1_esr_senza_indice.json`, `q1_esr_dopo.json` |
| `players {wikidata.birth_location:"2dsphere"}` | OP3 (area di nascita; Q4) | SORT+COLLSCAN → SORT+FETCH+IXSCAN | 1.335 → 111 | 121 | 57 | 1 → 1 | `q4_2dsphere_*` |

OP1 e l'upsert di OP6 usano l'indice predefinito su _id (per OP1 EXPRESS_IXSCAN, 1 chiave, 1 documento: `op1_scheda_partita.json`).

**Indice `{player.id, type, match_date, index}` su `events` (composto)**
- *A cosa serve:* Elenca gli eventi di un certo tipo di un giocatore, già in ordine cronologico. È la pagina profilo di OP2: "tutti i passaggi di Alessio Romagnoli nella stagione, dal primo all'ultimo".
- *Come funziona:* l'indice è un elenco ordinato per giocatore, poi per tipo, poi per data e posizione nella partita. MongoDB salta al blocco "Romagnoli – passaggi" e lo legge dall'inizio alla fine: gli eventi escono già ordinati. Prima le uguaglianze, poi l'ordinamento (ESR).
- *Cosa cambia:* senza indice legge tutti i 2.667.508 eventi e li ordina in memoria (826 ms), mentre con l'indice legge solo i 1.583 passaggi richiesti, senza ordinamento (2 ms).

**Indice `{match_id, index}` su `events` (composto)**
- *A cosa serve:* Trova tutti gli eventi di una partita, in ordine. Serve a OP5: per ricaricare una partita bisogna prima trovare e cancellare i suoi eventi (circa 3.500).
- *Come funziona:* Elenco ordinato per partita e, dentro la partita, per numero progressivo dell'evento.
- *Cosa cambia:* La lettura passa da 913 a 1 ms; la cancellazione da 944 a 52 ms, perché senza indice anche per cancellare bisogna scorrere tutta la collezione. Il prezzo: ogni inserimento aggiorna tutti gli indici, e i 3.683 eventi del test passano da 60 a 83 ms. Per un'operazione rara va bene.

**Indice `{location:"2d", player.u23}` su `events` (geospaziale 2d composto, `min:0, max:121`)**
- *A cosa serve:* Trova gli eventi avvenuti in una zona del campo. È la mappa di OP4: "tutti i palloni ricevuti in area di rigore da giocatori Under 23". Lo usano anche Q3 e A6.
- *Come funziona:* Le coordinate sono punti su un piano 2d (il campo, 120×80). L'indice divide il campo in celle e legge solo quelle che toccano la zona richiesta. Il secondo campo scarta subito gli eventi dei giocatori non Under 23. `max: 121` perché alcuni eventi hanno x = 120.
- *Cosa cambia:* Da 2.667.508 a 23.463 documenti letti, da 846 a 90 ms. L'alternativa con `type` al posto di `player.u23` ne legge 57.107 (206 ms).

**Indice `{type, team.id, match_date}` su `events`, parziale (solo `type: "Shot"`)**
- *A cosa serve:* Trova i tiri di una squadra in un periodo (OP2) e tutti i tiri del dataset (OP4, pipeline A4).
- *Come funziona:* Un indice parziale contiene solo i documenti che rispettano un filtro: qui i tiri, meno di un evento su cento. `type` sta all'inizio perché un indice composto si usa a partire dal primo campo: A4 non filtra per squadra, e con `team.id` in testa non potrebbe sfruttarlo.
- *Cosa cambia:* OP2 legge 327 documenti invece di 2.667.508, A4 19.905. Pesa 0,27 MB contro i 23,9 dell'indice completo su squadra e data, che per OP2 legge 41.401 documenti.

**Indice `{match_id}` su `appearances`**
- *A cosa serve:* Trova le presenze di una partita. Quando OP5 la ricarica le cerca due volte: per cancellarle e per riportare l'età sugli eventi.
- *Come funziona:* `appearances` è la *junction collection* tra partite e giocatori: si indicizza il riferimento con cui viene letta. Su `player_id` non c'è indice, perché nessuna operazione cerca per giocatore.
- *Cosa cambia:* Da 30.428 a 36 documenti letti ogni volta.

**Indice `{competition, nationality, age_at_match}` su `appearances` (composto)**
- *A cosa serve:* Seleziona le presenze di un gruppo di giocatori per campionato, nazionalità ed età. È il cruscotto di OP3: "minuti giocati dagli italiani Under 23 in Serie A, squadra per squadra".
- *Come funziona:* Due uguaglianze (campionato, nazionalità), poi l'intervallo sull'età (ESR). `season` è escluso: c'è una sola stagione, e un campo che vale sempre uguale non seleziona nulla.
- *Cosa cambia:* Da 30.428 a 1.555 documenti letti. La collezione è piccola, quindi i millisecondi contano poco (8 → 1).

**Indice `{team_id, match_date}` su `appearances` (composto)**
- *A cosa serve:* Trova le presenze di una squadra tra due date, cioè durante il periodo di un allenatore (OP3). Esempio: "le presenze della Roma con Spalletti, dal 17 gennaio al 14 maggio 2016".
- *Come funziona:* Uguaglianza sulla squadra, poi l'intervallo di date.
- *Cosa cambia:* Una ricerca passa da 30.428 a 422 documenti letti. L'effetto si vede nel `$lookup` di A5, che la ripete per ogni periodo in panchina: da 46 scansioni complete e 1.399.688 documenti letti (515 ms) a 12.412 (21 ms).

**Indice `{wikidata.birth_location:"2dsphere"}` su `players` (geospaziale 2dsphere)**
- *A cosa serve:* Trova i giocatori nati in un'area geografica (OP3, Q4): "gli italiani nati al Sud e nelle isole che hanno giocato nel 2015/16".
- *Come funziona:* I luoghi di nascita sono punti GeoJSON e le aree sono poligoni. `$geoWithin` funziona anche senza indice; il 2dsphere gli fa controllare solo i punti vicini all'area.
- *Cosa cambia:* Da 1.335 a 111 documenti letti. Il tempo resta di 1 ms: la collezione è troppo piccola perché si veda la differenza.

**Indici composti – ordine dei campi (ESR)**

Gli indici composti seguono la regola ESR: prima i campi di uguaglianza, poi quelli di ordinamento, infine gli intervalli. Fa eccezione il 2d, in cui il campo geospaziale deve stare per primo. La controprova è stata fatta sull'indice della classifica.

**Indice `{nationality, season_totals.minutes, wikidata.dob}` su `players` (composto)**
- *A cosa serve:* Costruisce la classifica di OP3 (Q1): "i 10 italiani di Serie A nati dal 1995 con più minuti".
- *Come funziona:* Uguaglianza (nazionalità), poi ordinamento (minuti), poi intervallo (data di nascita). Gli italiani escono già in ordine di minuti e MongoDB si ferma al decimo valido.
- *Cosa cambia:* Senza indice legge 1.335 giocatori e li ordina in memoria. Con l'indice esamina 214 chiavi e legge 10 documenti.
- *Controprova:* confronto con un indice E-R-S (`nationality`, `wikidata.dob`, minuti), poi eliminato, su due intervalli di date:

| Intervallo su `wikidata.dob` | E-R-S | E-S-R | Scelta del planner |
|---|---|---|---|
| nati dal 1995 (molto selettivo) | 91 chiavi + SORT in memoria | 214 chiavi, nessun SORT | E-R-S |
| nati dal 1985 (poco selettivo) | 248 chiavi + SORT in memoria | 16 chiavi, nessun SORT | E-S-R |

- *Perché teniamo E-S-R:* sui nati dal 1995 il planner sceglie E-R-S, perché l'intervallo è stretto. E-S-R però non ordina mai in memoria e, con un intervallo più largo, legge molte meno chiavi (16 contro 248).

**Indici scartati**

`{type}` su `events`, completo:
- *Perché non funziona:* pochi tipi coprono quasi tutti gli eventi. Sui passaggi il tempo cambia poco (851 → 746 ms, stessi documenti letti dall'indice); sui quattro tipi più comuni raddoppia (846 → 1.676 ms), e il planner usa l'indice lo stesso.
- *Quando funzionerebbe:* con i tipi rari. I 66 autogol si trovano leggendo 66 documenti. È la ragione dell'indice parziale: teniamo solo i tiri, senza pagare un aggiornamento dell'indice per ognuno dei 2.667.508 eventi.

`{lineups.player_id}` su `matches`: per OP5 e OP6 porta le partite lette da 760 a 92, ma fa risparmiare 4 ms su una ricarica che dura qualche secondo.

## 6. Query e aggregation

Script: `queries/01_query_e_aggregation.py`; risultati completi in `queries/risultati/`, explain in `explain/queries/`.

### Query

**Q1 – I 10 Under 21 con più minuti, italiani e inglesi** · OP3 · confronto, proiezione, ordinamento, limit

```js
// squadre: _id delle squadre di Serie A (o Premier League), letti da teams
db.players.find({ nationality: "Italy" /* oppure "England" */, "wikidata.dob": { $gte: ISODate("1995-01-01") },
                  "teams_2015_16.team_id": { $in: squadre }, "season_totals.minutes": { $gt: 0 } },
                { _id: 0, name: 1, "wikidata.dob": 1, "season_totals.minutes": 1, "teams_2015_16.team": 1 })
          .sort({ "season_totals.minutes": -1 }).limit(10)
```

- *Esecuzione:* indice ESR su `players`, 214 e 120 chiavi, 10 documenti letti.
- *Risultato:* i dieci italiani sommano 12.349 minuti, gli inglesi 9.360, ma in Italia sono concentrati su pochi: dal settimo in poi nessuno supera i 410.

**Q2 – Under 23 arrivati in nazionale maggiore** · OP3 · operatori su array, proiezione posizionale

```js
// coorte: giocatori del paese con meno di 23 anni con minuti nel proprio campionato, letti da appearances
// nazionale: "Q676899" per l'Italia, "Q47762" per l'Inghilterra
db.players.find({ _id: { $in: coorte },
                  career: { $elemMatch: { club_qid: nazionale, apps: { $gt: 0 }, start: { $gte: ISODate("2016-07-01") } },
                            $not: { $elemMatch: { club_qid: nazionale,
                                                  $or: [ { start: { $lt: ISODate("2016-07-01") } }, { start: null } ] } } } },
                { name: 1, "wikidata.dob": 1, "career.$": 1 })
```

`$elemMatch` chiede che sia la stessa voce di carriera a essere la nazionale, con presenze e dopo la stagione; `$not` esclude chi c'era già; `career.$` restituisce solo quella voce.

- *Esecuzione:* la coorte usa l'indice di OP3 (2.511 chiavi, 117 giocatori); le due ricerche usano `_id`.
- *Risultato:* 15 italiani su 55 e 12 inglesi su 62.

**Q3 – Azioni decisive degli Under 23 nella trequarti** · OP4 · operatori logici, geospaziale

```js
db.events.find({ $and: [ { location: { $geoWithin: { $box: [[80, 0], [120, 80]] } } },
                         { "player.u23": true },
                         { $or: [ { type: "Shot" },
                                  { type: "Dribble", "dribble.outcome": "Complete" },
                                  { type: "Pass", "pass.shot_assist": true },
                                  { type: "Pass", "pass.goal_assist": true } ] } ] },
               { _id: 0, type: 1, "player.name": 1, "team.name": 1, location: 1 })
```

- *Esecuzione:* indice 2d, 821.316 chiavi, 132.694 documenti letti, 534 ms. Senza indice leggerebbe tutti i 2.667.508 eventi. Il guadagno è minore che in OP4, perché la zona è un terzo del campo.
- *Risultato:* 6.333 azioni. I più attivi sono Kane (225), Dybala (203) e Barkley (201); il primo italiano è Berardi (142), settimo.

**Q4 – Italiani che hanno giocato, per area di nascita** · OP3 · geospaziale su GeoJSON

```js
// inSerieA: db.appearances.distinct("player_id", { competition: "Serie A", season: "2015/2016",
//                                                  nationality: "Italy", minutes: { $gt: 0 } })
db.players.find({ _id: { $in: inSerieA }, nationality: "Italy",
                  "wikidata.birth_location": { $geoWithin: { $geometry: /* poligono di Nord, Centro o Sud e isole */ } } },
                { _id: 0, name: 1, "wikidata.birthplace": 1, "wikidata.dob": 1, "season_totals.minutes": 1 })
          .sort({ "wikidata.dob": -1 })
```

- *Esecuzione:* indice 2dsphere; per il Sud 121 chiavi e 111 documenti letti.
- *Risultato:* 111 giocatori nati al Nord, 62 al Centro, 57 al Sud e nelle isole.

### Pipeline di aggregation

**Pipeline A1 – quota di minuti U23 per squadra** (≥3 stage) · COLLSCAN su 30.428 presenze, 16 ms

| Stage | Ruolo |
|-------|----------------|
| `$match` | seleziona la stagione ed esclude le presenze da portiere (`positions: {$ne: "Goalkeeper"}`): ne gioca uno solo per squadra, e un portiere giovane come Donnarumma falserebbe la quota |
| `$group` | per squadra: minuti totali, minuti U23, minuti U23 di casa (`$cond`) |
| `$project` | calcola le quote percentuali |
| `$sort` | ordina per campionato e quota |

*L'ordine conta?* Sì: `$match` in testa riduce le presenze prima di sommarle; dopo `$group` filtrerebbe a lavoro già fatto.

*Risultato:* le squadre che danno più minuti agli U23 del paese sono Torino (13,1%, su 18,5% a tutti gli U23) e Sassuolo (12,9% su 17,6%) in Serie A, Tottenham in Premier (26,7% su 31,3%). Roma, Inter e Udinese i giovani li schierano (23,2%, 12,8% e 17,9%), ma quasi mai italiani (0,7%, 0,0% e 0,0%).

**Pipeline A2 – minuti per campionato, gruppo e fascia d'età** · COLLSCAN su 30.428 presenze, 38 ms

| Stage | Ruolo |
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

*L'ordine conta?* Sì: le finestre vengono dopo i `$group`, così lavorano su poche decine di documenti e non su 30.428 presenze.

*Risultato:* gli U23 del paese hanno quote vicine (4,7% dei minuti in Serie A, 5,3% in Premier); quelli stranieri l'11,3% e il 7,0%. La differenza più forte è tra i giocatori di casa più esperti:

| Minuti per fascia d'età (portieri esclusi) | <23 | 23-28 | 29-32 | >32 |
|---|---|---|---|---|
| Italiani in Serie A | 11,4% | 42,8% | 27,1% | 18,6% |
| Inglesi in Premier League | 17,5% | 53,2% | 21,1% | 8,2% |

A chi ha almeno 29 anni va il 45,8% dei minuti degli italiani e il 29,3% di quelli degli inglesi.

**Pipeline A3 – minutaggio e voci di nazionale maggiore nello snapshot Wikidata** (`$lookup`) · indice OP3: 2.511 chiavi, 117 ricerche nel `$lookup`, 9 ms

| Stage | Ruolo |
|-------|----------------|
| `$match` | presenze con minuti giocati ed età alla gara inferiore a 23 anni: italiani in Serie A, inglesi in Premier (`$or`: due scansioni dell'indice di OP3) |
| `$group` | minuti 2015/16 per giocatore |
| `$lookup` | carriera fino al 2026 da `players` |
| `$set` | estrae la carriera, vuota se il giocatore non ha voce Wikidata |
| `$set` | voci di carriera nella nazionale maggiore del proprio paese |
| `$set` | esito del giocatore (`$switch`): entrato dopo la stagione, già in nazionale, data incerta, nessuna voce |
| `$group` | per nazionalità e fascia di minuti: giocatori per ogni esito |
| `$sort` | ordina le fasce |

*L'ordine conta?* Sì: con `$group` prima di `$lookup` le ricerche in `players` sono una per giocatore (117) e non una per presenza.

*Risultato:* in nazionale maggiore sono arrivati 19 italiani su 55 (35%) e 23 inglesi su 62 (37%). A fine stagione c'erano già 4 italiani e 11 inglesi, tra cui Kane, Dier, Barkley, Stones e Alli. Dopo sono entrati 15 italiani, tra cui Romagnoli, Donnarumma e Belotti, e 12 inglesi, tra cui Redmond, Ward-Prowse e Grealish. 23 voci di nazionale, mancanti o incomplete in Wikidata, sono state corrette a mano con la fonte (`import/data/manual/nazionali_integrazioni.json`).

**Pipeline A4 – distanza dei tiri dalla porta, per campionato** (`$lookup`) · indice parziale sui tiri: 19.905 documenti letti, 863 ms, quasi tutti nel `$lookup`

| Stage | Ruolo |
|-------|----------------|
| `$match` | tiri esclusi i rigori |
| `$set` | distanza dal centro della porta (Pitagora) |
| `$lookup` | nazionalità del tiratore |
| `$set` | fascia di distanza e nazionalità |
| `$set` | gruppo: U23 del paese / U23 stranieri / Over 23, nel campionato del tiro |
| `$group` | tiri, distanza media, xG medio e totale, gol per campionato, gruppo e fascia |
| `$sort` | ordina per campionato, gruppo e fascia |

*L'ordine conta?* Sì: `$match` in testa usa l'indice e porta al `$lookup` solo 19.693 tiri.

*Risultato:* gli U23 italiani segnano il 6,6% dei tiri, gli Over 23 della Serie A l'8,9%, gli U23 inglesi il 10,3%. I gol degli U23 italiani sono pochi. La versione con `$geoNear`, scartata, è discussa nella sezione 7.

**Pipeline A5 – periodi in panchina** (`$unwind`, `$lookup` con pipeline) · 46 ricerche nel `$lookup` (indice `{team_id, match_date}`), 22 ms

| Stage | Ruolo |
|-------|----------------|
| `$match` | squadre con almeno due periodi in panchina |
| `$unwind` | un documento per periodo, con il suo indice |
| `$lookup` | presenze della squadra tra le due date, già sommate |
| `$unwind` | porta il risultato del `$lookup` da array a documento |
| `$group` | ricompone i periodi per squadra con le quote U23 |
| `$set` | ordina i periodi (`$sortArray`) |
| `$sort` | ordina per campionato e squadra |

*L'ordine conta?* Sì: `$match` prima di `$unwind` toglie subito le 24 squadre che non hanno cambiato allenatore.

*Risultato:* in 16 squadre il cambio non sposta in modo regolare i minuti degli U23 del paese: Verona sale da 5,1% a 11,2%, Bologna scende da 9,7% a 2,1%, Udinese resta a 0,0%.

**Pipeline A6 – tentativi di ricezione per 90' vicino al dischetto** (`$geoNear`, `$unionWith`) · 42 anelli, 96.878 chiavi, 25.187 documenti; `$unionWith`: COLLSCAN su 30.428 presenze

| Stage | Ruolo |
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

*L'ordine conta?* Sì: `$geoNear` deve essere il primo stage; il `$match` sui minuti può stare solo dopo averli sommati.

*Risultato:* gli U23 del paese si fanno trovare vicino al dischetto meno degli stranieri: 4,48 tentativi per 90' contro 4,77 in Serie A, 3,78 contro 5,37 in Premier. I gruppi sono piccoli, da 5 a 19 giocatori.

## 7. Riflessione critica e uso dell'AI

**Parti in cui è stata usata l'AI:**

Nelle parti più tecniche e legate all'ottenimento dei dati e a migliorie al formato dell'homework (script di download, import e preprocessing dei dati StatsBomb e Wikidata e salvataggio automatico degli output di explain() e stats()) è stato utile considerare suggerimenti attraverso l'utilizzo dell'AI.

**Un suggerimento rifiutato e perché:**

Un suggerimento rifiutato riguarda la pipeline A4: usare $geoNear sull'indice 2d di OP4. Sembrava la scelta naturale, ma $geoNear serve a trovare i punti più vicini a un riferimento, mentre A4 ha bisogno della distanza di tutti i tiri. L'unico modo per renderlo veloce era fissare un raggio, che però avrebbe escluso quasi un terzo dei tiri, proprio quelli da lontano. Abbiamo quindi scartato questa soluzione: la distanza dalla porta è un attributo di ogni tiro, da calcolare, non qualcosa da cercare.

**La decisione di cui siamo meno convinti:**

L'indice 2dsphere sui luoghi di nascita. Riduce i documenti letti da 1.335 a 111, ma il tempo resta di 1 ms: con così pochi giocatori basta la scansione completa. L'abbiamo tenuto perché è piccolo e servirebbe con molti più campionati, ma oggi se ne può fare a meno.

I giovani di casa hanno quasi lo stesso spazio: 4,7% dei minuti in Serie A, 5,3% in Premier. Cambia chi gioca accanto a loro: a chi ha almeno 29 anni va il 45,8% dei minuti degli italiani, contro il 29,3% degli inglesi. A fine stagione erano già in nazionale 4 giovani italiani su 55 e 11 inglesi su 62. Il giovane italiano, insomma, gioca quanto l'inglese, ma in un gruppo più anziano, e in nazionale arriva dopo.
