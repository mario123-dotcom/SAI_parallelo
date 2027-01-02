# Relazione HW2 – SAI - Giovani promesse

Componenti: Annunziata Armando, 0622702607 – Iannone Ursula Giovanna, IE22700126 – Stanco Mario, IE22700225

## 1. Workload esteso

| ID   | Operazione                                                                                                                                                                                                                                                                                                   | Tipo (R/W) | Frequenza stimata | Campi di filtro/ordinamento                                                                                                             | Motivazione della stima                                                                                                                                                                            |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------- | ----------------- | --------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| OP1  | Scheda partita: squadre, gol, allenatori di quella gara e formazione completa con minuti. (Esempio: Chelsea–Swansea 2-2, partita 3754078)                                                                                                                                                                    | R          | Alta              | `Partita.id` (=)                                                                                                                        | È la pagina d'ingresso di ogni analisi, come nell'homework 1.                                                                                                                                      |
| OP2  | Profilo di giocatore e squadra: anagrafica e carriera del giocatore; i suoi passaggi in ordine cronologico, con gli eventi collegati; i tiri di una squadra in un periodo. (Esempi: Romagnoli; Juventus nel girone di ritorno)                                                                               | R          | Alta              | `Giocatore.id` (=), `Club.qid` (=), `Partita.data` (range); ordinamento per data e `Evento.indice`                                      | È la vista più usata da scout e analisti, come nell'homework 1.                                                                                                                                    |
| OP3  | Cruscotto giovani: giocatori Under 23 impiegati nel campionato del proprio paese, per fascia di minuti (meno di 500, 500-1.500, 1.500-2.500, da 2.500) ed esito in nazionale maggiore: entrato dopo il 2015/16, c'era già, dato incerto, nessuna voce                                                        | R          | Media             | `IN_LISTA.nazionalita` (=), `eta` (range), `minuti` > 0; ordinamento per nazionalità e fascia                                           | È un report periodico, non si consulta a ogni accesso. Riprende la pipeline A3, contando solo chi ha giocato.                                                                                      |
| OP4  | Mappa del campo: i 5 Under 23 che ricevono più palloni in area di rigore                                                                                                                                                                                                                                     | R          | Media             | `Evento.posizione` (range), `Evento.tipo` (=), `IN_LISTA.eta` (range); ordinamento per palloni ricevuti                                 | È un'analisi tattica su richiesta, come nell'homework 1.                                                                                                                                           |
| OP5  | Correzione dei minuti di una presenza e ricalcolo dei totali del giocatore: è OP5 dell'homework 1, ridotta a un solo dato. (Esempio: Berardi in Sassuolo–Napoli, da 61,4 a 62,4)                                                                                                                             | W          | Bassa             | `Giocatore.id` (=), `Partita.id` (=)                                                                                                    | Si fa solo quando la fonte corregge un dato, poche volte a stagione.                                                                                                                               |
| OP7  | Dai e vai: tiri dei giovani Under 23 nati da un'azione in cui il giovane ha già passato il pallone, che poi gli torna dopo almeno un compagno. Confronto tra italiani in Serie A e inglesi in Premier, su tutti i tiri stagionali, rigori esclusi, di chi ha giocato almeno una gara prima dei 23 anni. (lunghezza variabile) | R          | Bassa             | `IN_LISTA.nazionalita` (=), `eta` (range), `minuti` > 0; ordinamento per numero di dai e vai                                            | È un'analisi tattica che uno scout chiede ogni tanto. Dice quali giovani fanno partire l'azione oltre a concluderla.                                                                               |
| OP8  | Quanti allenatori separano Domenico Berardi e Harry Kane: due giocatori sono vicini se lo stesso allenatore li ha guidati entrambi (cammino minimo, lunghezza variabile, massimo 5 allenatori)                                                                                                               | R          | Bassa             | `Giocatore.nome` (=)                                                                                                                    | È una domanda occasionale: chi vuole informazioni su un giovane cerca le persone che hanno lavorato con lui. Unisce l'inglese e l'italiano Under 23 con più azioni decisive in Q3 dell'homework 1. |
| OP9  | Da quali club si arriva in nazionale: per ogni club di Serie A, quanti italiani ci hanno giocato prima dell'esordio in nazionale maggiore (entro giugno 2016), e quali giovani non ancora convocati ci giocano nel 2015/16. (3 livelli)                                                                      | R          | Bassa             | `Nazionale.qid` (=), `CONVOCATO.inizio` (range), `CARRIERA.inizio` (range), `CARRIERA.presenze` > 0; ordinamento per numero di arrivati | È uno studio sulle carriere, che si rifà solo quando cambiano i dati Wikidata.                                                                                                                     |
| OP10 | Quali giovani italiani giocano nelle stesse zone di Berardi e Kane: i 5 più simili a ciascuno, tra chi ha almeno 900 minuti (raccomandazione)                                                                                                                                                                | R          | Media             | `IN_LISTA.nazionalita` (=), `eta` (range), `Giocatore.nome` (=); ordinamento per somiglianza                                            | Uno scout la ripete per ogni giocatore che segue.                                                                                                                                                  |

OP1–OP5 sono quelle dell'homework 1, OP7–OP10 sono nuove; l'OP6 dell'homework 1 qui non è ripresa.

## 2. Modellazione a grafo

Diagramma: ![Modello a grafo](figure/modello_grafo.png)

Il criterio seguito è: diventa **nodo** ciò da cui parte o passa un attraversamento, diventa **relazione** ciò che collega due entità, con i suoi attributi come proprietà. Quello che serve solo a filtrare resta una proprietà. Il grafo rappresenta tutte le relazioni dell'homework 1, anche le poche che nessuna operazione usa.

**Elemento del dominio 1: Giocatore – Partita (presenze)**

- **Scelta (nodo / relazione / proprietà / label):** due nodi, `:Giocatore` e `:Partita`, uniti da `(:Giocatore)-[:IN_LISTA]->(:Partita)`. Minuti, titolarità, età, nazionalità, maglia, ruoli e cartellini sono proprietà della relazione: valgono per quella partita. `IN_LISTA` comprende anche chi resta in panchina, con 0 minuti.
- **Alternativa scartata:** un nodo `:Presenza` in mezzo, come la collezione `appearances`. Un salto in più, solo per arrivare alla squadra, che si trova già: in `DISPUTA` ha lo stesso valore di `casa`.
- **Operazioni che motivano la scelta:** OP1, OP2, OP3, OP4, OP5, OP7, OP9, OP10.
- **Rischio al crescere dei dati (supernodi):** basso. Una partita ha al massimo 47 presenze; un giocatore ne aggiunge una per ogni partita in cui è in lista.

---

**Elemento del dominio 2: Giocatore – Club nella stagione**

- **Scelta (nodo / relazione / proprietà / label):** relazione derivata `(:Giocatore)-[:GIOCA_PER]->(:Club)`, con minuti e presenze del 2015/16 già sommati durante l'import. Resta separata da `CARRIERA`: viene dalle partite StatsBomb, l'altra dalle carriere Wikidata.
- **Alternativa scartata:** mettere i minuti in `CARRIERA`: su 1.403 coppie giocatore-club, in 55 la carriera non ha quel club in prima squadra, in altre lo ha più volte. Ricavarli dalle presenze: OP9 dovrebbe attraversare fino a 38 partite per giocatore a ogni richiesta.
- **Operazioni che motivano la scelta:** OP5, OP9.
- **Rischio al crescere dei dati (supernodi):** con più stagioni servirebbe una relazione per stagione. È un dato derivato: quando cambiano i minuti di una partita OP5 lo ricalcola.

---

**Elemento del dominio 3: Giocatore – Club e Nazionale (carriera)**

- **Scelta (nodo / relazione / proprietà / label):** ogni voce dell'array `career` diventa una relazione con date, presenze, gol e prestito: `CARRIERA` verso `:Club`, `CONVOCATO` verso `:Nazionale`.
- **Alternativa scartata:** una sola label per club e nazionali. OP9 parte dalla nazionale e cerca i club: con una label sola ogni query dovrebbe distinguerli con un filtro. Tra le `:Nazionale` ci sono anche 8 rappresentative, come B Italia, che Wikidata indica come club.
- **Operazioni che motivano la scelta:** OP2, OP3, OP9.
- **Rischio al crescere dei dati (supernodi):** il Genoa ha 232 relazioni (media dei club 8,5) e l'Under 21 italiana 171 (media delle nazionali 9,9; `neo4j/profile/supernodi.txt`). Con molte stagioni i grandi club diventerebbero supernodi.

---

**Elemento del dominio 4: Evento – Giocatore e Partita**

- **Scelta (nodo / relazione / proprietà / label):** ogni evento è un nodo `:Evento`; tiri e passaggi hanno anche la label `:Tiro` o `:Passaggio`, perché OP2 e OP7 cercano quelli. `(:Giocatore)-[:ESEGUE]->(:Evento)-[:IN_PARTITA]->(:Partita)`.
- **Alternativa scartata:** una relazione `TIRA` per i soli tiri: ripeterebbe quello che dicono già `ESEGUE` e la label. Scartato anche un legame tra evento e squadra: si ricava dalla presenza, e ogni club avrebbe circa 66.000 eventi.
- **Operazioni che motivano la scelta:** OP2, OP4, OP7.
- **Rischio al crescere dei dati (supernodi):** alto per i giocatori: si arriva a 11.451 relazioni, e crescono ogni stagione. Una partita arriva a 4.647, ma poi si ferma. Per questo OP7 parte dai tiri e non dai giocatori.

---

**Elemento del dominio 5: Evento – Evento**

- **Scelta (nodo / relazione / proprietà / label):** due relazioni. `COLLEGATO_A` viene dalla fonte (`related_events`) e unisce ciò che fa parte dello stesso momento, come un passaggio e la sua ricezione: si percorre senza freccia, il verso non ha significato. `PORTA_A`, calcolata da noi, dà l'ordine: dal passaggio al gesto successivo di chi lo riceve, fino al tiro. Nessuna coppia è in entrambe.
- **Alternativa scartata:** una relazione `PASSA_A` tra giocatori con il numero di passaggi. Unirebbe passaggi di partite diverse e perderebbe l'ordine dell'azione.
- **Operazioni che motivano la scelta:** OP2 (`COLLEGATO_A`), OP7 (`PORTA_A`).
- **Rischio al crescere dei dati (supernodi):** nessuno: un evento ha al massimo 27 relazioni.

---

**Elemento del dominio 6: Giocatore – Zona del campo**

- **Scelta (nodo / relazione / proprietà / label):** 5 nodi `:Zona` (area, trequarti centrale, due fasce, costruzione) e relazione `(:Giocatore)-[:TOCCA]->(:Zona)`: quante azioni con il pallone fa in quella zona, e che quota sono del suo totale.
- **Alternativa scartata:** collegare ogni azione alla sua zona. Sarebbero 1.052.314 relazioni, di cui 506.823 su una zona sola. Il riepilogo per giocatore le riduce a 4.678.
- **Operazioni che motivano la scelta:** OP10. OP4 usa invece la proprietà `posizione` dell'evento.
- **Rischio al crescere dei dati (supernodi):** ogni zona ha in media 936 relazioni e ne riceve una per ogni nuovo giocatore. Resta un nodo perché OP10 la attraversa per unire due giocatori, mentre campionato e Paese servono solo a filtrare.

---

**Elemento del dominio 7: Club – Partita**

- **Scelta (nodo / relazione / proprietà / label):** relazione `(:Club)-[:DISPUTA]->(:Partita)`, due per partita, con casa o trasferta e gol.
- **Alternativa scartata:** due tipi di relazione, `CASA` e `TRASFERTA`. OP1 vuole sempre entrambe le squadre e dovrebbe nominarli tutti e due.
- **Operazioni che motivano la scelta:** OP1, OP2, OP5.
- **Rischio al crescere dei dati (supernodi):** un club aggiunge 38 relazioni a stagione, una crescita lenta.

---

**Elemento del dominio 8: Allenatore – Partita, Club e Nazionale**

- **Scelta (nodo / relazione / proprietà / label):** nodo `:Allenatore` e tre relazioni. `GUIDA` verso la partita dice chi c'era quel giorno; `HA_ALLENATO` verso club e nazionali unisce i periodi del 2015/16 e la carriera; `CARRIERA_DA_CALCIATORE` dice dove ha giocato.
- **Alternativa scartata:** gli allenatori come proprietà di `DISPUTA`, con id e nomi copiati in ogni partita. `HA_ALLENATO` da sola non basta: qualche squadra in una partita ne ha due o nessuno.
- **Operazioni che motivano la scelta:** OP1 per `GUIDA`. Nessuna per le altre due: completano il dominio dell'homework 1.
- **Rischio al crescere dei dati (supernodi):** basso: al massimo 38 partite a stagione e 26 incarichi.

---

**Elemento del dominio 9: Campionato, stagione e nazionalità**

- **Scelta (nodo / relazione / proprietà / label):** proprietà di `:Partita`, `:Club`, `:Giocatore` e `IN_LISTA`.
- **Alternativa scartata:** tre nodi `:Campionato`, `:Stagione` e `:Paese`. Hanno pochissimi valori: sarebbero supernodi fin dall'inizio, con 380 partite per campionato e 346 giocatori per l'Italia. Le operazioni li usano per filtrare, mai come passaggio tra due entità. Per lo stesso motivo restano proprietà stadio, arbitro e luogo di nascita.
- **Operazioni che motivano la scelta:** OP3, OP7, OP9, OP10.
- **Rischio al crescere dei dati (supernodi):** nessun supernodo. Il valore si ripete su molti nodi e relazioni, ma non cambia mai.

---

**Elemento del dominio 10: Giocatore – Allenatore**

- **Scelta (nodo / relazione / proprietà / label):** relazione derivata `(:Giocatore)-[:ALLENATO_DA]->(:Allenatore)`. Viene dalle partite giocate nel 2015/16 e dalle carriere nei club, solo se i periodi si sovrappongono di sicuro.
- **Alternativa scartata:** passare dai club con `CARRIERA`. Essere passati dallo stesso club non vuol dire esserci stati insieme. Si potrebbero confrontare le date lungo il cammino, ma un filtro sull'intero cammino può costringere `shortestPath` a una ricerca esaustiva.
- **Operazioni che motivano la scelta:** OP8.
- **Rischio al crescere dei dati (supernodi):** crescono gli allenatori con carriere lunghe: Mourinho ha 107 giocatori, la media è 46. È un dato derivato, da ricalcolare se cambiano le carriere. Un giocatore in prestito può risultare allenato anche dal tecnico del club proprietario.

---

Corrispondenza tra i modelli:

| Elemento MongoDB                                                              | Elemento Neo4j                               | Cosa cambia                                                                                                                                           |
| ----------------------------------------------------------------------------- | -------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| Documento di `players`                                                        | Nodo `:Giocatore`                            | Restano anagrafica e minuti totali; la carriera esce dal documento.                                                                                   |
| Array incorporato `players.career`                                            | Relazioni `CARRIERA` e `CONVOCATO`           | Il club diventa un nodo unico, condiviso da tutti i giocatori, invece di un nome ripetuto.                                                            |
| Array `players.teams_2015_16`                                                 | Relazione `GIOCA_PER`                        | Aggiunge i minuti per squadra, che nel documento mancano.                                                                                             |
| Documento di `matches`                                                        | Nodo `:Partita`                              | Restano data, giornata, stagione, campionato, stadio e arbitro.                                                                                       |
| Sotto-documenti `home` e `away`                                               | Relazioni `DISPUTA` e `GUIDA`                | Da campi fissi a relazioni: squadra e allenatori dello stesso lato hanno lo stesso valore di `casa`.                                                  |
| Array `matches.lineups` e collezione `appearances`                            | Relazione `IN_LISTA`                         | La doppia copia dell'homework 1 diventa una sola. Resta sulla relazione la nazionalità di quella presenza, che in 4 casi non coincide con il profilo. |
| Documento di `teams`                                                          | Nodo `:Club`                                 | Le 40 squadre e i club delle carriere sono lo stesso tipo di nodo.                                                                                    |
| Array `teams.manager_spells` e `coaches.coaching_career`                      | Relazione `HA_ALLENATO`                      | I due elenchi diventano uno: se descrivono lo stesso incarico resta una sola relazione.                                                               |
| Documento di `coaches`                                                        | Nodo `:Allenatore`                           | Resta l'anagrafica; le due carriere diventano relazioni.                                                                                              |
| Array `coaches.playing_career`                                                | Relazione `CARRIERA_DA_CALCIATORE`           | Come `players.career`: il club è un nodo condiviso.                                                                                                   |
| Array `players.career` e `coaches.coaching_career`, presenze in `appearances` | Relazione `ALLENATO_DA`                      | Un legame che nei documenti si ricava confrontando club e date diventa una relazione.                                                                 |
| Documento di `events`                                                         | Nodo `:Evento`, anche `:Tiro` o `:Passaggio` | Restano tipo, momento, posizione e, per i tiri, xG, gol e rigore.                                                                                     |
| Riferimenti `events.match_id` e `events.player`                               | Relazioni `IN_PARTITA` e `ESEGUE`            | Gli id e le copie di nome, data, età e campionato diventano collegamenti.                                                                             |
| Riferimento `events.team`                                                     | –                                            | Non importato: la squadra si ricava da `IN_LISTA` e `DISPUTA`. Si perde per 10.046 eventi senza giocatore, quasi tutti di servizio.                   |
| `possession` e `index` dei passaggi che portano al tiro                       | Relazione `PORTA_A`                          | L'ordine dell'azione diventa un cammino.                                                                                                              |
| Documenti di `events` (azioni nella metà campo offensiva)                     | Relazione `TOCCA` verso `:Zona`              | Da un documento per azione a un riepilogo per giocatore e zona.                                                                                       |
| Array di riferimenti `events.related_events`                                  | Relazione `COLLEGATO_A`                      | Una relazione per coppia, anche se nei documenti la coppia è scritta in entrambi gli eventi.                                                          |

## 3. Import

| Nodo/relazione            | Numero di nodi/relazioni                |
| ------------------------- | --------------------------------------- |
| `:Evento`                 | 2.667.508                               |
| di cui anche `:Passaggio` | 742.283                                 |
| di cui anche `:Tiro`      | 19.905                                  |
| `:Club`                   | 1.557                                   |
| `:Giocatore`              | 1.335                                   |
| `:Partita`                | 760                                     |
| `:Nazionale`              | 351                                     |
| `:Allenatore`             | 64                                      |
| `:Zona`                   | 5                                       |
| `IN_PARTITA`              | 2.667.508                               |
| `ESEGUE`                  | 2.657.462                               |
| `COLLEGATO_A`             | 2.515.901                               |
| `PORTA_A`                 | 59.361                                  |
| `IN_LISTA`                | 30.428                                  |
| `CARRIERA`                | 9.502                                   |
| `TOCCA`                   | 4.678                                   |
| `CONVOCATO`               | 3.378                                   |
| `ALLENATO_DA`             | 2.936                                   |
| `GUIDA`                   | 1.521                                   |
| `DISPUTA`                 | 1.520                                   |
| `GIOCA_PER`               | 1.403                                   |
| `HA_ALLENATO`             | 473                                     |
| `CARRIERA_DA_CALCIATORE`  | 462                                     |
| **Totale**                | **2.671.580 nodi, 7.956.533 relazioni** |

Eventuali trasformazioni e dati persi o duplicati:

`neo4j/import/01_mongodb_to_neo4j.py` legge MongoDB con il driver Python, scrive a blocchi con `UNWIND` e confronta i conteggi finali.

- **Preparati in MongoDB** (`mongodb/00_*.js`): `tiri` (con i passaggi), `tocchi_zone`, `allenatori_giocatore` e, solo per il confronto, `minuti_squadra`.
- **Accorpati:** `lineups` e `appearances`; `manager_spells` e `coaching_career`; copie di nomi, età e date.
- **Scartati:** dettagli tecnici degli eventi, posizione degli altri giocatori nei tiri, sostituti; 27 voci degli allenatori che non sono squadre.
- **Derivati:** `PORTA_A`, `TOCCA`, `GIOCA_PER`, `ALLENATO_DA`.
- **Corretti:** 18 voci di carriera doppie; 2 club segnati come nazionali.

## 4. Vincoli e indici

Vincoli definiti:

Sette vincoli di unicità (`neo4j/schema/01_vincoli.cypher`): `id` per `:Giocatore`, `:Partita`, `:Allenatore` ed `:Evento`, `qid` per `:Club` e `:Nazionale`, `nome` per `:Zona`. Ognuno crea anche l'indice con cui si cerca il nodo.

Cosa garantiva $jsonSchema e ora non è più garantito, e come lo si compensa:

Neo4j Community impone solo l'unicità: non controlla campi obbligatori, tipi, valori ammessi e intervalli. Un esempio: una presenza con −5 minuti. MongoDB la rifiuta, Neo4j la accetta. Perciò importiamo documenti già validati ed eseguiamo 29 controlli (`neo4j/schema/03_controlli.cypher`), che la segnalano ma non la bloccano (oggi zero errori). In compenso, ogni relazione collega sempre due nodi esistenti, mentre in MongoDB un riferimento può indicare un documento inesistente.

| Indice                       | OP che lo usano | Neo4j Operatore prima → dopo                                                                | db hits prima → dopo            | ms prima → dopo | File PROFILE                                |
| ---------------------------- | --------------- | ------------------------------------------------------------------------------------------- | ------------------------------- | --------------- | ------------------------------------------- |
| `Partita(id)`, da vincolo    | OP1             | NodeByLabelScan → NodeUniqueIndexSeek                                                       | 1.898 → 379 (2 righe)           | 1,2 → 0,9       | `OP1_senza_partita_id`, `OP1_after`         |
| `Partita(id)`, da vincolo    | OP5             | NodeUniqueIndexSeek(Locking) sul giocatore → lo stesso, su giocatore e partita              | 527 → 499 (1 riga)              | 2,6 → 1,9       | `OP5_senza_partita_id`, `OP5_after`         |
| `Giocatore(id)`, da vincolo  | OP2             | NodeByLabelScan + NodeUniqueIndexSeek → NodeUniqueIndexSeek                                 | 216.348 → 211.010 (1.911 righe) | 59,0 → 58,7     | `OP2_senza_giocatore_id`, `OP2_after`       |
| `Club(qid)`, da vincolo      | OP2             | NodeByLabelScan + NodeUniqueIndexSeek → NodeUniqueIndexSeek                                 | 216.057 → 211.010 (1.911 righe) | 59,9 → 58,7     | `OP2_senza_club_qid`, `OP2_after`           |
| `Giocatore(id)`, da vincolo  | OP5             | NodeUniqueIndexSeek(Locking) sulla partita → lo stesso, su giocatore e partita              | 557 → 499 (1 riga)              | 1,5 → 1,9       | `OP5_senza_giocatore_id`, `OP5_after`       |
| `Nazionale(qid)`, da vincolo | OP3             | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek + NodeUniqueIndexSeek         | 15.433 → 15.030 (8 righe)       | 4,6 → 5,0       | `OP3_senza_nazionale_qid`, `OP3_after`      |
| `Nazionale(qid)`, da vincolo | OP9             | NodeByLabelScan → NodeUniqueIndexSeek                                                       | 9.216 → 8.515 (19 righe)        | 2,6 → 2,5       | `OP9_senza_nazionale_qid`, `OP9_after`      |
| `Giocatore(nome)`            | OP8             | NodeByLabelScan → NodeIndexSeek                                                             | 5.496 → 158 (1 riga)            | 1,4 → 0,5       | `OP8_senza_giocatore_nome`, `OP8_after`     |
| `Giocatore(nome)`            | OP10            | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek + NodeIndexSeek               | 197.205 → 8.086 (2 righe)       | 43,8 → 2,1      | `OP10_senza_giocatore_nome`, `OP10_after`   |
| `IN_LISTA(nazionalita, eta)` | OP3             | NodeByLabelScan + NodeUniqueIndexSeek → DirectedRelationshipIndexSeek + NodeUniqueIndexSeek | 84.377 → 15.030 (8 righe)       | 18,2 → 5,0      | `OP3_senza_presenza_naz_eta`, `OP3_after`   |
| `IN_LISTA(nazionalita, eta)` | OP7             | NodeByLabelScan → DirectedRelationshipIndexSeek + NodeByLabelScan                           | 266.529 → 194.355 (2 righe)     | 46,7 → 31,9     | `OP7_senza_presenza_naz_eta`, `OP7_after`   |
| `IN_LISTA(nazionalita, eta)` | OP10            | NodeByLabelScan + NodeIndexSeek → DirectedRelationshipIndexSeek + NodeIndexSeek             | 48.772 → 8.086 (2 righe)        | 8,0 → 2,1       | `OP10_senza_presenza_naz_eta`, `OP10_after` |
| `Evento(posizione)`          | OP4             | NodeByLabelScan → NodeIndexSeekByRange                                                      | 6.367.558 → 1.212.534 (5 righe) | 1949,1 → 199,5  | `OP4_senza_evento_posizione`, `OP4_after`   |
| `Giocatore(id)`, da vincolo  | import          | NodeByLabelScan → NodeUniqueIndexSeek                                                       | 2.672 → 3 (1 riga)              | 0,5 → 0,3       | `IMPORT_giocatore_*`                        |
| `Allenatore(id)`, da vincolo | import          | NodeByLabelScan → NodeUniqueIndexSeek                                                       | 130 → 3 (1 riga)                | 0,3 → 0,4       | `IMPORT_allenatore_*`                       |
| `Club(qid)`, da vincolo      | import          | NodeByLabelScan → NodeUniqueIndexSeek                                                       | 3.116 → 3 (1 riga)              | 0,6 → 0,3       | `IMPORT_club_*`                             |
| `Evento(id)`, da vincolo     | import          | NodeByLabelScan → NodeUniqueIndexSeek                                                       | 5.335.018 → 3 (1 riga)          | 832,6 → 0,3     | `IMPORT_evento_*`                           |
| `Zona(nome)`, da vincolo     | import          | NodeByLabelScan → NodeUniqueIndexSeek                                                       | 11 → 2 (1 riga)                 | 0,3 → 0,3       | `IMPORT_zona_*`                             |

Le misure sono prodotte in `neo4j/profile/misura_indici.py`, che toglie e ricrea un indice alla volta, con Neo4j 2026.11.0 Community; i tempi sono mediane di 100 esecuzioni, dopo 100 a vuoto. «Prima» significa senza quel solo indice, con tutti gli altri presenti; il confronto senza alcun indice è nei file `*_before.txt`. I db hits sono la misura più affidabile: sui pochi millisecondi i tempi oscillano, e in qualche riga salgono anche se il lavoro cala.

**Indici da vincolo (`id`, `qid` e `nome` della zona)**

- _A cosa servono:_ trovano i nodi di partenza di OP1, OP2 e OP5, la nazionale di OP3 e OP9 e, durante l'import, i due nodi da collegare.
- _Cosa cambia:_ senza indice Neo4j legge tutti i nodi della label. Il guadagno maggiore è nell'import: trovare un evento costa 3 db hits invece di 5.335.018, e serve due volte per ogni `COLLEGATO_A`. In OP2, OP5 e su `Nazionale(qid)` i db hits calano poco: lì il vincolo serve soprattutto a impedire doppioni.

**Indice `Giocatore(nome)`**

- _A cosa serve:_ trova Berardi e Kane in OP8 e OP10.
- _Cosa cambia:_ in OP8 accelera solo la partenza, poi il cammino si percorre seguendo le relazioni, senza indici. In OP10 cambia tutto il percorso: con l'indice Neo4j parte dai due giocatori e legge solo le loro zone, senza, passa dalle zone e attraversa tutti quelli che ci giocano (316 `TOCCA` contro 94.835).

**Indice `IN_LISTA(nazionalita, eta)` (composto, su relazione)**

- _A cosa serve:_ seleziona subito le presenze dei giovani di un paese, per OP3, OP7 e OP10, senza partire da tutti i giocatori.
- _Come funziona:_ prima l'uguaglianza (nazionalità), poi l'intervallo (età): è la stessa regola ESR dell'homework 1.
- _Cosa cambia:_ in OP3 i db hits si riducono a meno di un quinto, in OP10 a un sesto. In OP7 calano solo del 27%: trova i giovani, ma pesa di più risalire dai tiri a chi li ha fatti.

**Indice `Evento(posizione)` (POINT)**

- _A cosa serve:_ trova gli eventi in area di rigore per OP4. È il corrispondente dell'indice `2d` dell'homework 1.
- _Cosa cambia:_ Neo4j legge solo i 102.285 eventi in area invece di tutti, e i db hits si riducono di 5 volte. Resta l'operazione più pesante: in MongoDB l'evento contiene già `player.u23`, qui per sapere l'età bisogna raggiungere la presenza.

**Indice scartato: `Giocatore(nazionalita)`**

- _A cosa servirebbe:_ trovare gli italiani in OP9.
- _Perché non serve:_ Neo4j parte dalla nazionale e segue le convocazioni: quando controlla la nazionalità ha già trovato il giocatore. L'indice non viene usato e i db hits restano simili, 8.515 e 8.751: la differenza dipende dall'ordine in cui Neo4j controlla due filtri, che può cambiare da una prova all'altra (`scartato_giocatore_nazionalita_*`).

## 5. Query in Cypher

| OP                                            | File MongoDB      | File Cypher                 | Più semplice da scrivere e perché                                                                                                                                                                     |
| --------------------------------------------- | ----------------- | --------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| OP1                                           | `mongodb/OP1.js`  | `neo4j/queries/OP1.cypher`  | MongoDB: la scheda è già un documento, basta un `findOne`; in Cypher va ricomposta con `collect`.                                                                                                     |
| OP2                                           | `mongodb/OP2.js`  | `neo4j/queries/OP2.cypher`  | MongoDB: per i tiri di una squadra filtra l'evento, che contiene `team.id`; in Cypher si passa da presenza e partita. Per gli eventi collegati è più semplice Cypher, che non fa una seconda ricerca. |
| OP3 (pipeline A3; `WITH`, `collect`, `count`) | `mongodb/OP3.js`  | `neo4j/queries/OP3.cypher`  | Cypher: le liste filtrate si leggono meglio di `$filter` e `$switch` annidati.                                                                                                                        |
| OP4 (`point.withinBBox`)                      | `mongodb/OP4.js`  | `neo4j/queries/OP4.cypher`  | MongoDB: un solo filtro, perché l'evento contiene già `player.u23`; in Cypher l'età va cercata sulla presenza.                                                                                        |
| OP5 (scrittura; `SET`, `WITH`)                | `mongodb/OP5.js`  | `neo4j/queries/OP5.cypher`  | Cypher: una sola istruzione corregge la presenza e i totali; in MongoDB gli stessi minuti stanno in quattro collezioni e serve una transazione.                                                       |
| OP7 (lunghezza variabile)                     | `mongodb/OP7.js`  | `neo4j/queries/OP7.cypher`  | Cypher: `PORTA_A*2..` si legge come l'azione; in MongoDB si cerca il tiratore nell'array dei passaggi, che però va preparato prima.                                                                   |
| OP8 (`shortestPath`, lunghezza variabile)     | `mongodb/OP8.js`  | `neo4j/queries/OP8.cypher`  | Cypher: bastano due `MATCH`; in MongoDB `$graphLookup` trova chi è raggiungibile, ma la catena va ricostruita a mano.                                                                                 |
| OP9 (3 livelli; `collect`, `count`)           | `mongodb/OP9.js`  | `neo4j/queries/OP9.cypher`  | Cypher: nazionale, giocatore, club e giovane si seguono come si disegnano; in MongoDB servono quattro `$lookup`.                                                                                      |
| OP10 (`WITH DISTINCT`, `CASE`)                | `mongodb/OP10.js` | `neo4j/queries/OP10.cypher` | Cypher: giocatore, zona e giocatore sono un solo pattern; in MongoDB le due liste di zone vanno unite a mano.                                                                                         |

## 6. Analisi comparativa

### Somiglianze

In entrambi i modelli si parte dalle operazioni e si accettano dati derivati per leggere più in fretta: `GIOCA_PER` fa lo stesso lavoro di `season_totals` nell'homework 1. Anche gli indici si progettano allo stesso modo, con l'uguaglianza prima dell'intervallo.

### Differenze

In MongoDB ogni `$lookup` è una nuova ricerca; in Neo4j la relazione è già salvata e si segue (_index-free adjacency_). Perciò in MongoDB la scelta è che cosa tenere nello stesso documento, in Neo4j che cosa collegare. Cambia anche il controllo dei dati: MongoDB valida il contenuto ma non i riferimenti, Neo4j Community i collegamenti ma non il contenuto.

### Esempi

- **Scheda partita (OP1).** In MongoDB è un documento; in Neo4j si ricompone da 40 relazioni.
- **Cruscotto giovani (OP3).** In MongoDB le convocazioni sono un array nel giocatore, da filtrare; in Neo4j relazioni verso la nazionale.
- **Palloni in area (OP4).** In MongoDB l'evento contiene già `player.u23`; in Neo4j l'età va raggiunta sulla presenza. Primi: Lukaku (407) e, tra gli italiani, Belotti (255).
- **Correggere un dato (OP5).** In MongoDB i minuti sono copiati in quattro collezioni; in Neo4j basta un'istruzione.
- **Dai e vai (OP7).** In MongoDB l'azione è un array di passaggi, preparato prima; in Neo4j è un cammino di `PORTA_A`. Italiani 85 su 554 (15,3%, Berardi 12), inglesi 126 su 724 (17,4%, Kane e Barkley 21).
- **Allenatori in comune (OP8).** In MongoDB `$graphLookup` trova i raggiungibili e la catena va ricostruita; in Neo4j il cammino è il risultato: Berardi, Di Francesco, Pellegrini, Mourinho, Kane.
- **Verso la nazionale (OP9).** In MongoDB il club è un codice da unire con `$lookup`; in Neo4j un nodo che collega chi ci ha giocato a chi ci gioca: dal Sassuolo erano passati 3 nazionali, ci giocavano Berardi, Pellegrini e Politano.
- **Giocatori simili (OP10).** In MongoDB la zona è un valore da confrontare; in Neo4j un nodo condiviso.

![Chi gioca nelle stesse zone di Berardi e di Kane](figure/figura_op10.png)

### Vantaggi e limiti

- **MongoDB** conviene per aprire una scheda o filtrare molti eventi, come nella mappa dei palloni in area. Fatica quando la domanda incrocia più collezioni: OP9 ha quattro `$lookup`.
- **Neo4j** conviene quando conta il percorso: chi ha allenato chi, da quali club si arriva in nazionale. Fatica a ricomporre una scheda e a filtrare milioni di eventi.

### Prestazioni delle query

Mediane di 100 esecuzioni dopo 100 a vuoto (`misure/benchmark.py`); i risultati dei due database coincidono (`misure/test_equivalenza.py`). Tra parentesi MongoDB con un indice dedicato, dove serve.

| OP                   | MongoDB, documenti letti | MongoDB, ms   | Neo4j, db hits | Neo4j, ms | Più veloce    |
| -------------------- | ------------------------ | ------------- | -------------- | --------- | ------------- |
| OP1                  | 1                        | 0,15          | 379            | 0,88      | MongoDB, 5,9x |
| OP2                  | 4.072                    | 18,12         | 211.010        | 59,67     | MongoDB, 3,3x |
| OP3                  | 2.628                    | 7,47          | 15.030         | 4,78      | Neo4j, 1,6x   |
| OP4                  | 23.463                   | 82,17         | 1.212.534      | 199,22    | MongoDB, 2,4x |
| OP5                  | 30.432 (33)              | 8,69 (1,94)   | 499            | 1,41      | Neo4j, 1,4x   |
| OP7                  | 3.864                    | 9,72          | 194.355        | 31,64     | MongoDB, 3,3x |
| OP8 (`$graphLookup`) | non riportati            | 4,43          | 158            | 0,48      | Neo4j, 9,2x   |
| OP9                  | 7.138 (2.683)            | 12,46 (12,18) | 8.515          | 2,36      | Neo4j, 5,2x   |
| OP10                 | 3.062 (1.729)            | 7,43 (7,25)   | 8.086          | 2,13      | Neo4j, 3,4x   |

- **Scrittura:** Cypher è più semplice in sei operazioni su nove (sez. 5).
- **Risorse:** con gli indici MongoDB occupa 0,9 GB, il grafo 1 GB anche se ha meno dettagli. Documenti letti e db hits sono unità diverse e non si confrontano.
- **Tempi:** dati in memoria e un solo computer, quindi contano gli ordini di grandezza.
- **OP3:** in MongoDB è la pipeline dell'homework 1, con un `$lookup` per ognuno dei 117 giovani; Neo4j segue le relazioni.
- **OP8:** `$graphLookup` raccoglie tutti i giocatori raggiungibili da Berardi e solo alla fine cerca Kane; `shortestPath` si ferma appena lo trova. Per fermarsi prima, in MongoDB servirebbe un algoritmo scritto da noi.

### Un'idea diffusa smentita o ridimensionata dai nostri dati

_«Se i dati formano una rete, il posto giusto è il grafo.»_ Lo pensavamo dei dati di campo, dove gli eventi sono collegati tra loro e ai giocatori. Nel grafo li abbiamo portati tutti, 2.667.508, ma nelle tre domande sul campo è più veloce MongoDB: 3,3 volte in OP2, 2,4 in OP4, 3,3 in OP7. I suoi documenti contengono già ciò che serve, mentre Neo4j deve raggiungerlo seguendo le relazioni di ogni evento. Il grafo vince dove si incrociano entità diverse: allenatori (OP8), carriere (OP9), zone (OP10). Quindi non basta che i dati siano collegati: dipende dalle domande e da quanto si può preparare prima nel documento.

## 7. Riflessione critica e uso dell'AI

Parti in cui è stata usata l'AI:

Per le parti più tecniche come script di import, test di equivalenza, misure automatiche e figura di OP10 è stato utile l'utilizzo di strumenti di AI. Ci hanno aiutato anche nelle query MongoDB dell'homework 2 e nel cercare le voci di nazionale mancanti in Wikidata.

Un suggerimento rifiutato e perché:

- **La heatmap nel grafo.** Per le zone del campo era stata proposta una griglia di 192 celle. In Neo4j non conviene: è un conteggio, che MongoDB fa già con l'indice 2d. Con 5 zone, invece, Neo4j può confrontare i giocatori.
- **Chi pesa di più.** Era stata proposta la quota di xG della squadra passata dal giocatore: metteva Berardi davanti a Kane e spiegava la differenza con le squadre. Non ci ha convinto. I compagni hanno occasioni simili (xG medio 0,082 al Tottenham, 0,085 al Sassuolo), mentre i tiri di Kane valgono quasi il doppio: 0,116 contro 0,062 (`mongodb/verifica_xg_medio.js` calcola l'xG medio dei tiri, rigori esclusi).

Cosa cambieremmo nel modello MongoDB dell'homework 1:

Copieremmo negli eventi anche la nazionalità del giocatore, come _extended reference_, allo stesso modo di età e Under 23. Non cambia mai, e A4 eviterebbe 19.693 ricerche in `players`, che oggi occupano quasi tutto il suo tempo. Affiancheremmo poi a Wikidata una seconda fonte, perché abbiamo corretto a mano 23 voci di nazionale. Ogni voce di `career` indicherebbe da dove viene, come già in `coaches`.
