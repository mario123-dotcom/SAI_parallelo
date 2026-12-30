# Relazione HW2 – SAI - Giovani promesse

Componenti: Annunziata Armando, 0622702607 – Iannone Ursula Giovanna, IE22700126 – Stanco Mario, IE22700225

## 1. Workload esteso

| ID   | Operazione                                                                                                                                                                                                                                                                                                   | Tipo (R/W) | Frequenza stimata | Campi di filtro/ordinamento                                                                                                             | Motivazione della stima                                                                                                                                                                            |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------- | ----------------- | --------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| OP1  | Scheda partita: squadre, gol, allenatori di quella gara e formazione completa con minuti. (Esempio: Chelsea–Swansea 2-2, partita 3754078)                                                                                                                                                                    | R          | Alta              | `Partita.id` (=)                                                                                                                        | È la pagina d'ingresso di ogni analisi, come nell'homework 1.                                                                                                                                      |
| OP3  | Cruscotto giovani: giocatori Under 23 impiegati nel campionato del proprio paese, per fascia di minuti (meno di 500, 500-1.500, 1.500-2.500, da 2.500) ed esito in nazionale maggiore: entrato dopo il 2015/16, c'era già, dato incerto, nessuna voce                                                        | R          | Media             | `IN_LISTA.nazionalita` (=), `eta` (range), `minuti` > 0; ordinamento per nazionalità e fascia                                           | È un report periodico, non si consulta a ogni accesso. Riprende la pipeline A3, contando solo chi ha giocato.                                                                                      |
| OP5  | Correzione dei minuti di una presenza e ricalcolo dei totali del giocatore: è OP5 dell'homework 1, ridotta a un solo dato. (Esempio: Berardi in Sassuolo–Napoli, da 61,4 a 62,4)                                                                                                                             | W          | Bassa             | `Giocatore.id` (=), `Partita.id` (=)                                                                                                    | Si fa solo quando la fonte corregge un dato, poche volte a stagione.                                                                                                                               |
| OP7  | Dai e vai: tiri dei giovani Under 23 nati da un'azione in cui il giovane ha già passato il pallone, che poi gli torna dopo almeno un compagno. Confronto tra italiani in Serie A e inglesi in Premier, su tutti i tiri stagionali di chi ha giocato almeno una gara prima dei 23 anni. (lunghezza variabile) | R          | Bassa             | `IN_LISTA.nazionalita` (=), `eta` (range), `minuti` > 0; ordinamento per numero di dai e vai                                            | È un'analisi tattica che uno scout chiede ogni tanto. Dice quali giovani fanno partire l'azione oltre a concluderla.                                                                               |
| OP8  | Quanti allenatori separano Domenico Berardi e Harry Kane: due giocatori sono vicini se lo stesso allenatore li ha guidati entrambi (cammino minimo, lunghezza variabile, massimo 5 allenatori)                                                                                                               | R          | Bassa             | `Giocatore.nome` (=)                                                                                                                    | È una domanda occasionale: chi vuole informazioni su un giovane cerca le persone che hanno lavorato con lui. Unisce l'inglese e l'italiano Under 23 con più azioni decisive in Q3 dell'homework 1. |
| OP9  | Da quali club si arriva in nazionale: per ogni club di Serie A, quanti italiani ci hanno giocato prima dell'esordio in nazionale maggiore (entro giugno 2016), e quali giovani non ancora convocati ci giocano nel 2015/16. (3 livelli)                                                                      | R          | Bassa             | `Nazionale.qid` (=), `CONVOCATO.inizio` (range), `CARRIERA.inizio` (range), `CARRIERA.presenze` > 0; ordinamento per numero di arrivati | È uno studio sulle carriere, che si rifà solo quando cambiano i dati Wikidata.                                                                                                                     |
| OP10 | Dove toccano palla e da dove creano pericolo: Kane e Berardi a confronto in 5 zone della metà campo offensiva                                                                                                                                                                                                | R          | Media             | `Giocatore.nome` (=); ordinamento per xG + xA                                                                                           | È la scheda tattica di un giocatore, che uno scout ripete per ogni nome che segue.                                                                                                                 |
| OP11 | Quali giovani italiani giocano nelle stesse zone di Berardi e Kane: i 5 più simili a ciascuno, tra chi ha almeno 900 minuti (raccomandazione)                                                                                                                                                                | R          | Media             | `IN_LISTA.nazionalita` (=), `eta` (range), `Giocatore.nome` (=); ordinamento per somiglianza                                            | Si apre dalla scheda di OP10, quindi ha la stessa frequenza.                                                                                                                                       |

## 2. Modellazione a grafo

Diagramma: ![Modello a grafo](figure/modello_grafo.png)

Il criterio seguito è: diventa **nodo** ciò da cui parte o passa un attraversamento, diventa **relazione** ciò che collega due entità, con i suoi attributi come proprietà. Quello che serve solo a filtrare resta una proprietà.

**Elemento del dominio 1: Giocatore – Partita (presenze)**

- **Scelta (nodo / relazione / proprietà / label):** due nodi, `:Giocatore` e `:Partita`, uniti da `(:Giocatore)-[:IN_LISTA]->(:Partita)`. Minuti, titolarità, età e nazionalità sono proprietà della relazione, perché valgono per quella partita. Si chiama `IN_LISTA` e non "ha giocato" perché comprende chi resta in panchina, con 0 minuti.
- **Alternativa scartata:** un nodo `:Presenza` in mezzo, come la collezione `appearances`. Ogni attraversamento farebbe un salto in più, e nessuna operazione collega la presenza a una terza entità.
- **Operazioni che motivano la scelta:** OP1, OP3, OP5, OP7, OP9, OP11.
- **Rischio al crescere dei dati (supernodi):** basso. Una partita ha al massimo 49 relazioni e il numero non cresce nel tempo; un giocatore ne aggiunge una per ogni partita in cui è in lista.

---

**Elemento del dominio 2: Giocatore – Club nella stagione**

- **Scelta (nodo / relazione / proprietà / label):** relazione derivata `(:Giocatore)-[:GIOCA_PER]->(:Club)`, con minuti e presenze del 2015/16 già sommati durante l'import. Resta separata da `CARRIERA`: viene dalle partite StatsBomb, l'altra dalle carriere Wikidata.
- **Alternativa scartata:** mettere i minuti in `CARRIERA`: su 1.403 coppie giocatore-club, in 55 la carriera non ha quel club in prima squadra, in altre lo ha più volte. Ricavarli dalle presenze: OP9 dovrebbe attraversare fino a 38 partite per giocatore a ogni richiesta.
- **Operazioni che motivano la scelta:** OP9.
- **Rischio al crescere dei dati (supernodi):** con più stagioni servirebbe una relazione per stagione. È un dato derivato: quando cambiano i minuti di una partita OP5 lo ricalcola.

---

**Elemento del dominio 3: Giocatore – Club e Nazionale (carriera)**

- **Scelta (nodo / relazione / proprietà / label):** ogni voce dell'array `career` diventa una relazione con date, presenze, gol e prestito: `CARRIERA` verso `:Club`, `CONVOCATO` verso `:Nazionale`.
- **Alternativa scartata:** una sola label per club e nazionali. OP9 parte dalla nazionale e cerca i club: con una label sola ogni query dovrebbe distinguerli con un filtro. Tra le `:Nazionale` ci sono anche 8 rappresentative, come B Italia, che Wikidata indica come club.
- **Operazioni che motivano la scelta:** OP3, OP9.
- **Rischio al crescere dei dati (supernodi):** è il punto più delicato. Il Genoa ha 228 relazioni (media dei club 8,5) e l'Under 21 italiana 164 (media delle nazionali 9,8), come risulta da `neo4j/profile/supernodi.txt`. Con molte stagioni i grandi club diventerebbero supernodi.

---

**Elemento del dominio 4: Azioni che portano al tiro (eventi)**

- **Scelta (nodo / relazione / proprietà / label):** nodi `:Tiro` (xG, gol) e `:Passaggio`. L'azione si legge nell'ordine in cui è successa: `(:Giocatore)-[:ESEGUE]->(:Passaggio)-[:PORTA_A]->(:Passaggio)-[:PORTA_A]->(:Tiro)<-[:TIRA]-(:Giocatore)`.
- **Alternativa scartata:** una relazione `PASSA_A` tra giocatori con il numero di passaggi. Era la nostra prima versione, ma perdeva l'ordine: la catena trovata univa passaggi di partite diverse, quindi non era un'azione vera.
- **Operazioni che motivano la scelta:** OP7.
- **Rischio al crescere dei dati (supernodi):** crescono i nodi, non le relazioni di ognuno: un passaggio ne ha al massimo 5. Abbiamo importato solo i 59.187 passaggi che portano a un tiro, non tutti i 2.667.508 eventi, che nessuna operazione legge.

---

**Elemento del dominio 5: Giocatore – Zona del campo**

- **Scelta (nodo / relazione / proprietà / label):** 5 nodi `:Zona` (area, trequarti centrale, due fasce, costruzione) e relazione `(:Giocatore)-[:TOCCA]->(:Zona)`: quante volte il giocatore ha il pallone in quella zona e quanto pericolo crea, con i suoi tiri (xG) e con i passaggi che mandano al tiro un compagno (xA).
- **Alternativa scartata:** una griglia di 192 celle, come una heatmap. Avrebbe molte più relazioni, e una cella da sola non dice nulla di calcistico.
- **Operazioni che motivano la scelta:** OP10, OP11.
- **Rischio al crescere dei dati (supernodi):** le zone sono supernodi (936 relazioni in media, massimo 1.002). Restano nodi perché OP11 le attraversa per unire due giocatori, mentre campionato e Paese servono solo a filtrare. Partendo dai giocatori OP11 attraversa 316 `TOCCA`; senza l'indice sul nome, 94.907.

---

**Elemento del dominio 6: Club – Partita**

- **Scelta (nodo / relazione / proprietà / label):** relazione `(:Club)-[:DISPUTA]->(:Partita)`, due per partita, con casa o trasferta, gol, nome della squadra e allenatori di quella gara.
- **Alternativa scartata:** due tipi di relazione, `CASA` e `TRASFERTA`. OP1 vuole sempre entrambe le squadre e dovrebbe nominarli tutti e due. Scartata anche una relazione tra allenatore e partita: a OP1 bastano id e nome. Non basta nemmeno `HA_ALLENATO`, perché alcune partite hanno due allenatori o nessuno.
- **Operazioni che motivano la scelta:** OP1.
- **Rischio al crescere dei dati (supernodi):** un club aggiunge 38 relazioni a stagione, una crescita lenta. I nomi degli allenatori sono copie da tenere allineate.

---

**Elemento del dominio 7: Allenatore – Club (periodi in panchina)**

- **Scelta (nodo / relazione / proprietà / label):** nodo `:Allenatore` e relazione `(:Allenatore)-[:HA_ALLENATO]->(:Club)` con date e numero di partite. Un allenatore richiamato ha due relazioni con lo stesso club.
- **Alternativa scartata:** l'allenatore come proprietà del club, come in `manager_spells`. Non si potrebbe passare da un club all'altro attraverso chi li ha guidati.
- **Operazioni che motivano la scelta:** nessuna delle otto. L'elemento è nel grafo per rappresentare lo stesso dominio dell'homework 1 e per domande future, ad esempio i minuti dei giovani per allenatore (pipeline A5).
- **Rischio al crescere dei dati (supernodi):** nullo per `HA_ALLENATO`, al massimo 3 relazioni per allenatore.

---

**Elemento del dominio 8: Campionato, stagione e nazionalità**

- **Scelta (nodo / relazione / proprietà / label):** proprietà di `:Partita`, `:Club`, `:Giocatore` e `IN_LISTA`.
- **Alternativa scartata:** tre nodi `:Campionato`, `:Stagione` e `:Paese`. Hanno pochissimi valori: sarebbero supernodi fin dall'inizio, con 380 partite per campionato e 346 giocatori per l'Italia. Le operazioni li usano per filtrare, mai come passaggio tra due entità.
- **Operazioni che motivano la scelta:** OP3, OP7, OP9, OP11.
- **Rischio al crescere dei dati (supernodi):** nessun supernodo. Il valore si ripete su molti nodi e relazioni, ma non cambia mai.

---

**Elemento del dominio 9: Giocatore – Allenatore**

- **Scelta (nodo / relazione / proprietà / label):** relazione derivata `(:Giocatore)-[:ALLENATO_DA]->(:Allenatore)`. Viene dalle partite giocate nel 2015/16 e dalle carriere nei club, solo se i periodi si sovrappongono di sicuro.
- **Alternativa scartata:** passare dai club con `CARRIERA`. Essere passati dallo stesso club non vuol dire esserci stati insieme. Si potrebbero confrontare le date lungo il cammino, ma un filtro sull'intero cammino può costringere `shortestPath` a una ricerca esaustiva.
- **Operazioni che motivano la scelta:** OP8.
- **Rischio al crescere dei dati (supernodi):** crescono gli allenatori con carriere lunghe: Mourinho ha 107 giocatori, la media è 46. È un dato derivato, da ricalcolare se cambiano le carriere. Un giocatore in prestito può risultare allenato anche dal tecnico del club proprietario.

---

Corrispondenza tra i modelli:

| Elemento MongoDB                                                              | Elemento Neo4j                                    | Cosa cambia                                                                                                                                                 |
| ----------------------------------------------------------------------------- | ------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Documento di `players`                                                        | Nodo `:Giocatore`                                 | Restano anagrafica e minuti totali; la carriera esce dal documento.                                                                                         |
| Array incorporato `players.career`                                            | Relazioni `CARRIERA` e `CONVOCATO`                | Il club diventa un nodo unico, condiviso da tutti i giocatori, invece di un nome ripetuto.                                                                  |
| Array `players.teams_2015_16`                                                 | Relazione `GIOCA_PER`                             | Aggiunge i minuti per squadra, che nel documento mancano.                                                                                                   |
| Documento di `matches`                                                        | Nodo `:Partita`                                   | Restano data, stagione e campionato.                                                                                                                        |
| Sotto-documenti `home` e `away`                                               | Relazione `DISPUTA`                               | Da campi fissi a due relazioni uguali, distinte dalla proprietà `casa`.                                                                                     |
| Array `matches.lineups` e collezione `appearances`                            | Relazione `IN_LISTA`                              | La doppia copia dell'homework 1 diventa una sola. Restano sulla relazione nome e nazionalità di quella presenza, che in 4 casi non coincide con il profilo. |
| Documento di `teams`                                                          | Nodo `:Club`                                      | Le 40 squadre e i club delle carriere sono lo stesso tipo di nodo.                                                                                          |
| Array `teams.manager_spells`                                                  | Relazione `HA_ALLENATO`                           | Una relazione per periodo e allenatore.                                                                                                                     |
| Documento di `coaches`                                                        | Nodo `:Allenatore`                                | Resta solo l'anagrafica; la carriera serve a ricavare `ALLENATO_DA`.                                                                                        |
| Array `players.career` e `coaches.coaching_career`, presenze in `appearances` | Relazione `ALLENATO_DA`                           | Un legame che nei documenti si ricava confrontando club e date diventa una relazione.                                                                       |
| Documenti di `events` (tiri, rigori esclusi)                                  | Nodo `:Tiro` e relazione `TIRA`                   | Restano xG e gol; il tiratore diventa un collegamento.                                                                                                      |
| Documenti di `events` (passaggi che portano al tiro)                          | Nodo `:Passaggio`, relazioni `ESEGUE` e `PORTA_A` | L'ordine dell'azione, che prima si ricavava da possesso e `index`, diventa un cammino.                                                                      |
| Documenti di `events` (azioni nella metà campo offensiva)                     | Relazione `TOCCA` verso `:Zona`                   | Da un documento per azione a un riepilogo per giocatore e zona.                                                                                             |
| Riferimenti `events.related_events`                                           | –                                                 | Non importati: nessuna operazione li usa.                                                                                                                   |

## 3. Import

| Nodo/relazione | Numero di nodi/relazioni |
| -------------- | ------------------------ |
| `:Giocatore`   | 1.335                    |
| `:Partita`     | 760                      |
| `:Club`        | 1.475                    |
| `:Nazionale`   | 345                      |
| `:Allenatore`  | 64                       |
| `:Tiro`        | 19.693                   |
| `:Passaggio`   | 59.187                   |
| `:Zona`        | 5                        |
| `IN_LISTA`     | 30.428                   |
| `GIOCA_PER`    | 1.403                    |
| `CARRIERA`     | 9.514                    |
| `CONVOCATO`    | 3.383                    |
| `DISPUTA`      | 1.520                    |
| `HA_ALLENATO`  | 70                       |
| `TIRA`         | 19.693                   |
| `ESEGUE`       | 59.187                   |
| `PORTA_A`      | 59.361                   |
| `TOCCA`        | 4.682                    |
| `ALLENATO_DA`  | 2.936                    |

Eventuali trasformazioni e dati persi o duplicati:

`neo4j/import/01_mongodb_to_neo4j.py` legge MongoDB con il driver Python, scrive a blocchi con `UNWIND` e confronta i conteggi finali.

- **Preparati in MongoDB** (`mongodb/00_*.js`): `tiri` (con i passaggi che li precedono), `tocchi_zone` (azioni per zona), `allenatori_giocatore` e, solo per il confronto, `minuti_squadra`.
- **Accorpati:** `lineups` e `appearances` in `IN_LISTA`.
- **Scartati:** gli altri eventi, le coordinate, ruoli, cartellini, stadio, arbitro, luogo di nascita.
- **Derivati o duplicati:** `ALLENATO_DA`; minuti per squadra in `GIOCA_PER`; nomi degli allenatori in `DISPUTA`.
- **Corretti:** 23 voci di nazionale, già nell'homework 1; 2 club segnati come nazionali.
- **Valori `null`:** in Neo4j diventano proprietà assenti.

## 4. Vincoli e indici

Vincoli definiti:

Otto vincoli di unicità (`neo4j/schema/01_vincoli.cypher`): `id` per `:Giocatore`, `:Partita`, `:Allenatore`, `:Tiro` e `:Passaggio`, `qid` per `:Club` e `:Nazionale`, `nome` per `:Zona`. Ognuno crea anche l'indice con cui si cerca il nodo.

Cosa garantiva $jsonSchema e ora non è più garantito, e come lo si compensa:

Neo4j Community impone solo l'unicità: non controlla campi obbligatori, tipi, valori ammessi e intervalli. Un esempio: una presenza con −5 minuti. MongoDB la rifiuta, Neo4j la accetta. Perciò importiamo documenti già validati ed eseguiamo 19 controlli (`neo4j/schema/03_controlli.cypher`), che la segnalano ma non la bloccano (oggi zero errori). In compenso, ogni relazione collega sempre due nodi esistenti, mentre in MongoDB un riferimento può indicare un documento inesistente.

| Indice                       | OP che lo usano | Neo4j Operatore prima → dopo                                                                | db hits prima → dopo       | ms prima → dopo | File PROFILE                                |
| ---------------------------- | --------------- | ------------------------------------------------------------------------------------------- | -------------------------- | --------------- | ------------------------------------------- |
| `Partita(id)`, da vincolo    | OP1             | NodeByLabelScan → NodeUniqueIndexSeek                                                       | 1.905 → 386 (2 righe)      | 1,1 → 0,9       | `OP1_senza_partita_id`, `OP1_after`         |
| `Partita(id)`, da vincolo    | OP5             | NodeUniqueIndexSeek(Locking) sul giocatore → lo stesso, su giocatore e partita              | 254 → 241 (1 riga)         | 1,2 → 1,4       | `OP5_senza_partita_id`, `OP5_after`         |
| `Giocatore(id)`, da vincolo  | OP5             | NodeUniqueIndexSeek(Locking) sulla partita → lo stesso, su giocatore e partita              | 284 → 241 (1 riga)         | 1,3 → 1,4       | `OP5_senza_giocatore_id`, `OP5_after`       |
| `Nazionale(qid)`, da vincolo | OP3             | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek + NodeUniqueIndexSeek         | 15.835 → 15.432 (8 righe)  | 4,5 → 4,3       | `OP3_senza_nazionale_qid`, `OP3_after`      |
| `Nazionale(qid)`, da vincolo | OP9             | NodeByLabelScan → NodeUniqueIndexSeek                                                       | 25.659 → 24.970 (19 righe) | 5,2 → 4,9       | `OP9_senza_nazionale_qid`, `OP9_after`      |
| `Giocatore(nome)`            | OP8             | NodeByLabelScan → NodeIndexSeek                                                             | 5.489 → 151 (1 riga)       | 1,2 → 0,4       | `OP8_senza_giocatore_nome`, `OP8_after`     |
| `Giocatore(nome)`            | OP10            | NodeByLabelScan → NodeIndexSeek                                                             | 2.759 → 92 (10 righe)      | 1,0 → 0,6       | `OP10_senza_giocatore_nome`, `OP10_after`   |
| `Giocatore(nome)`            | OP11            | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek + NodeIndexSeek               | 197.368 → 8.148 (2 righe)  | 37,8 → 1,9      | `OP11_senza_giocatore_nome`, `OP11_after`   |
| `IN_LISTA(nazionalita, eta)` | OP3             | NodeByLabelScan + NodeUniqueIndexSeek → DirectedRelationshipIndexSeek + NodeUniqueIndexSeek | 84.019 → 15.432 (8 righe)  | 16,9 → 4,3      | `OP3_senza_presenza_naz_eta`, `OP3_after`   |
| `IN_LISTA(nazionalita, eta)` | OP7             | NodeByLabelScan → DirectedRelationshipIndexSeek                                             | 109.191 → 37.780 (2 righe) | 21,4 → 7,7      | `OP7_senza_presenza_naz_eta`, `OP7_after`   |
| `IN_LISTA(nazionalita, eta)` | OP11            | NodeByLabelScan + NodeIndexSeek → DirectedRelationshipIndexSeek + NodeIndexSeek             | 48.454 → 8.148 (2 righe)   | 7,6 → 1,9       | `OP11_senza_presenza_naz_eta`, `OP11_after` |
| `Giocatore(id)`, da vincolo  | import          | NodeByLabelScan → NodeUniqueIndexSeek                                                       | 2.672 → 3 (1 riga)         | 0,6 → 0,3       | `IMPORT_giocatore_*`                        |
| `Allenatore(id)`, da vincolo | import          | NodeByLabelScan → NodeUniqueIndexSeek                                                       | 130 → 3 (1 riga)           | 0,3 → 0,3       | `IMPORT_allenatore_*`                       |
| `Club(qid)`, da vincolo      | import          | NodeByLabelScan → NodeUniqueIndexSeek                                                       | 2.952 → 3 (1 riga)         | 0,6 → 0,3       | `IMPORT_club_*`                             |
| `Tiro(id)`, da vincolo       | import          | NodeByLabelScan → NodeUniqueIndexSeek                                                       | 39.388 → 3 (1 riga)        | 7,1 → 0,3       | `IMPORT_tiro_*`                             |
| `Passaggio(id)`, da vincolo  | import          | NodeByLabelScan → NodeUniqueIndexSeek                                                       | 118.375 → 2 (1 riga)       | 18,8 → 0,3      | `IMPORT_passaggio_*`                        |
| `Zona(nome)`, da vincolo     | import          | NodeByLabelScan → NodeUniqueIndexSeek                                                       | 11 → 2 (1 riga)            | 0,3 → 0,3       | `IMPORT_zona_*`                             |

Le misure sono prodotte in `neo4j/profile/misura_indici.py`, che toglie e ricrea un indice alla volta, con Neo4j 2026.11.0 Community; i tempi sono mediane di 100 esecuzioni, dopo 100 a vuoto. «Prima» significa senza quel solo indice, con tutti gli altri presenti; il confronto senza alcun indice è nei file `*_before.txt`. I db hits sono la misura più affidabile: i tempi sono di pochi millisecondi e cambiano da una prova all'altra.

**Indici da vincolo (`id`, `qid` e `nome` della zona)**

- _A cosa servono:_ trovano il nodo di partenza di OP1, i due nodi di OP5, la nazionale di OP3 e OP9 e, durante l'import, i due nodi da collegare.
- _Cosa cambia:_ senza indice Neo4j legge tutti i nodi della label. Il guadagno maggiore è nell'import: cercare un passaggio scende da 18,8 a 0,3 ms, e la ricerca si ripete per ognuna delle 192.177 relazioni. In OP5 e su `Nazionale(qid)` i db hits calano poco e il tempo quasi non cambia: lì il vincolo serve soprattutto a impedire doppioni.

**Indice `Giocatore(nome)`**

- _A cosa serve:_ trova Berardi e Kane in OP8, OP10 e OP11.
- _Cosa cambia:_ in OP8 accelera solo la partenza, poi il cammino si percorre seguendo le relazioni, senza indici. In OP11 cambia tutto il percorso: con l'indice Neo4j parte dai due giocatori e legge solo le loro zone, senza, passa dalle zone e attraversa tutti quelli che ci giocano (316 `TOCCA` contro 94.907).

**Indice `IN_LISTA(nazionalita, eta)` (composto, su relazione)**

- _A cosa serve:_ seleziona subito le presenze dei giovani di un paese, per OP3, OP7 e OP11, senza partire da tutti i giocatori.
- _Come funziona:_ prima l'uguaglianza (nazionalità), poi l'intervallo (età): è la stessa regola ESR dell'homework 1.
- _Cosa cambia:_ in OP3 i db hits si riducono a meno di un quinto, in OP7 a circa un terzo, in OP11 a un sesto.

**Indice scartato: `Giocatore(nazionalita)`**

- _A cosa servirebbe:_ trovare gli italiani in OP9.
- _Perché non serve:_ Neo4j parte dalla nazionale e segue le convocazioni: quando controlla la nazionalità ha già trovato il giocatore. Il piano resta uguale e i db hits pure: 24.970 → 24.970 (`scartato_giocatore_nazionalita_*`).

## 5. Query in Cypher

| OP                                            | File MongoDB      | File Cypher                 | Più semplice da scrivere e perché                                                                                                                                  |
| --------------------------------------------- | ----------------- | --------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| OP1                                           | `mongodb/OP1.js`  | `neo4j/queries/OP1.cypher`  | MongoDB: la scheda è già un documento, basta un `findOne`; in Cypher va ricomposta con `collect`.                                                                  |
| OP3 (pipeline A3; `WITH`, `collect`, `count`) | `mongodb/OP3.js`  | `neo4j/queries/OP3.cypher`  | Cypher: le liste filtrate si leggono meglio di `$filter` e `$switch` annidati.                                                                                     |
| OP5 (scrittura; `SET`, `WITH`)                | `mongodb/OP5.js`  | `neo4j/queries/OP5.cypher`  | Cypher: una sola istruzione corregge la presenza e i totali; in MongoDB gli stessi minuti stanno in quattro collezioni e serve una transazione.                    |
| OP7 (lunghezza variabile)                     | `mongodb/OP7.js`  | `neo4j/queries/OP7.cypher`  | Cypher: `PORTA_A*2..` si legge come l'azione; in MongoDB si cerca il tiratore nell'array dei passaggi, che però va preparato prima.                                |
| OP8 (`shortestPath`, lunghezza variabile)     | `mongodb/OP8.js`  | `neo4j/queries/OP8.cypher`  | Cypher: bastano due `MATCH`; in MongoDB `$graphLookup` esplora tutta la rete, e per fermarsi prima servono più query, lanciate una dopo l'altra dal nostro codice. |
| OP9 (3 livelli; `collect`, `count`)           | `mongodb/OP9.js`  | `neo4j/queries/OP9.cypher`  | Cypher: nazionale, giocatore, club e giovane si seguono come si disegnano; in MongoDB servono quattro `$lookup`.                                                   |
| OP10                                          | `mongodb/OP10.js` | `neo4j/queries/OP10.cypher` | Quasi pari: una relazione in Cypher, un `$lookup` in MongoDB.                                                                                                      |
| OP11 (`WITH DISTINCT`, `CASE`)                | `mongodb/OP11.js` | `neo4j/queries/OP11.cypher` | Cypher: giocatore, zona e giocatore sono un solo pattern; in MongoDB le due liste di zone vanno unite a mano.                                                      |

## 6. Analisi comparativa

### Somiglianze

In entrambi i modelli si parte dalle operazioni e si accettano dati derivati per leggere più in fretta: `GIOCA_PER` fa lo stesso lavoro di `season_totals` nell'homework 1. Anche gli indici si progettano allo stesso modo: servono a trovare il punto di partenza, con l'uguaglianza prima dell'intervallo.

### Differenze

In MongoDB ogni `$lookup` è una nuova ricerca; in Neo4j la relazione è già salvata e si segue (_index-free adjacency_). MongoDB premia ciò che si legge insieme, Neo4j ciò che si attraversa. Cambia anche il controllo dei dati: MongoDB valida il contenuto ma non i riferimenti, Neo4j Community i collegamenti ma non il contenuto.

### Esempi

- **Scheda partita (OP1).** In MongoDB è un documento; in Neo4j si ricompone da 38 relazioni.
- **Correggere un dato (OP5).** In MongoDB si aggiornano quattro collezioni; in Neo4j basta un'istruzione.
- **Dai e vai (OP7).** 85 tiri su 554 per gli italiani (15,3%), 126 su 724 per gli inglesi (17,4%). In testa Berardi (12), Kane e Barkley (21).
- **Allenatori in comune (OP8).** Tra Berardi e Kane ne bastano 2: Di Francesco e Mourinho, uniti da Pellegrini. È una delle 8 catene più corte.
- **Verso la nazionale (OP9).** Dal Sassuolo erano passati solo 3 nazionali, eppure ci giocavano Berardi, Pellegrini e Politano, tutti poi convocati.
- **Zone (OP10).** I due modelli si somigliano: un totale per giocatore e zona. Berardi tocca palla soprattutto sulla fascia destra (30%, Kane 10%), ma il pericolo nasce in area (59%, Kane 78%).

![Dove toccano palla e dove diventano pericolosi](figure/figura_op10.png)

- **Giocatori simili (OP11).** In Neo4j la zona è un nodo condiviso, in MongoDB un valore da confrontare. Il più vicino a Berardi è Politano (95 su 100), a Kane Belotti (88).

### Vantaggi e limiti

- **MongoDB** conviene per schede e letture dirette, e qui è l'archivio completo. Fatica quando una domanda incrocia più collezioni.
- **Neo4j** conviene per cammini, carriere e raccomandazioni. Fatica a ricomporre una scheda, ed è una copia:se i dati sono sparsi su molti nodi.

### Prestazioni delle query

Mediane di 100 esecuzioni dopo 100 a vuoto (`misure/benchmark.py`); i risultati dei due database coincidono (`misure/test_equivalenza.py`). Tra parentesi MongoDB con un indice dedicato, dove serve.

| OP                                     | MongoDB, documenti letti | MongoDB, ms   | Neo4j, db hits | Neo4j, ms | Più veloce    |
| -------------------------------------- | ------------------------ | ------------- | -------------- | --------- | ------------- |
| OP1                                    | 1                        | 0,16          | 386            | 0,86      | MongoDB, 5,4x |
| OP3                                    | 2.628                    | 7,37          | 15.432         | 4,00      | Neo4j, 1,8x   |
| OP5                                    | 30.432 (33)              | 8,53 (1,91)   | 241            | 1,49      | Neo4j, 1,3x   |
| OP7                                    | 3.864                    | 16,78         | 37.780         | 8,11      | Neo4j, 2,1x   |
| OP8, 1 query (`$graphLookup`)          | non riportati            | 4,48          | 151            | 0,43      | Neo4j, 10,4x  |
| OP8, 3 query guidate dal nostro codice | 105                      | 0,72          | 151            | 0,43      | Neo4j, 1,7x   |
| OP9                                    | 7.138 (2.683)            | 12,40 (12,26) | 24.970         | 4,78      | Neo4j, 2,6x   |
| OP10                                   | 1.345 (12)               | 0,61 (0,34)   | 92             | 0,64      | MongoDB, 1,9x |
| OP11                                   | 3.062 (1.729)            | 7,40 (7,20)   | 8.148          | 1,84      | Neo4j, 3,9x   |

- **Uso delle risorse:** documenti letti e db hits dicono quanto lavora ogni query, ma sono unità diverse e non si confrontano. Contano gli ordini di grandezza: dati in memoria, un solo computer.
- **Dati preparati:** anche MongoDB parte da collezioni pronte (sez. 3).
- **OP3:** un report su tutti i dati non è il mestiere di un grafo. Qui però l'indice sceglie 2.543 presenze su 30.428.
- **OP8:** abbiamo provato MongoDB in due modi. Con una sola query, `$graphLookup` parte da Berardi, raccoglie tutti i giocatori raggiungibili e solo alla fine cerca Kane: non si ferma quando lo trova. Con tre query, lanciate una dopo l'altra dal nostro codice, la ricerca parte da entrambi e si ferma appena hanno un allenatore in comune. Così MongoDB si avvicina, ma Neo4j resta 1,7 volte più veloce. Inoltre l'algoritmo lo abbiamo dovuto scrivere noi, in decine di righe; in Cypher bastano due `MATCH` e `shortestPath`.

### Un'idea diffusa smentita o ridimensionata dai nostri dati

_«Se i dati formano una rete, il posto giusto è il grafo.»_ Lo pensavamo dei dati di campo, dove i passaggi collegano i giocatori. I risultati la ridimensionano. Le nostre operazioni hanno portato nel grafo solo il 3% degli eventi (78.880 su 2.667.508): le azioni che portano al tiro, dove conta l'ordine dei passaggi e Neo4j è 2,1 volte più veloce (OP7). Per sapere dove un giocatore tocca palla, invece, la rete non serve: Neo4j è alla pari, e con un indice dedicato vince MongoDB (OP10). La scheda partita collega squadre e giocatori, ma è già un documento: MongoDB è 5,4 volte più veloce (OP1). Conta che cosa si chiede, più della forma dei dati.

## 7. Riflessione critica e uso dell'AI

Parti in cui è stata usata l'AI:

Per le parti più tecniche come script di import, test di equivalenza, misure automatiche e figura di OP10 è stato utile l'utilizzo di strumenti di AI. Ci hanno aiutato anche nelle query MongoDB dell'homework 2 e nel cercare le voci di nazionale mancanti in Wikidata.

Un suggerimento rifiutato e perché:

- **La heatmap nel grafo.** Per OP10 era stata proposta una griglia di 192 celle. In Neo4j si può fare, ma non conviene: è un conteggio, che MongoDB fa già con l'indice 2d. Con 5 zone, invece, Neo4j può confrontare i giocatori.
- **Chi pesa di più.** Era stata proposta la quota di xG della squadra passata dal giocatore: metteva Berardi davanti a Kane e spiegava la differenza con le squadre. Non ci ha convinto. I compagni hanno occasioni simili (xG medio 0,082 al Tottenham, 0,085 al Sassuolo), mentre i tiri di Kane valgono quasi il doppio: 0,116 contro 0,062 (`mongodb/verifica_xg_medio.js` calcola l'xG medio dei tiri, rigori esclusi).

Cosa cambieremmo nel modello MongoDB dell'homework 1:

Copieremmo negli eventi anche la nazionalità del giocatore, come _extended reference_, allo stesso modo di età e Under 23. Non cambia mai, e A4 eviterebbe 19.693 ricerche in `players`, che oggi occupano quasi tutto il suo tempo. Affiancheremmo poi a Wikidata una seconda fonte, perché 23 voci di nazionale le abbiamo dovute correggere a mano. Ogni voce di `career` indicherebbe da dove viene, come già in `coaches`.

Arrivano in nazionale 19 giovani italiani su 55 e 23 inglesi su 62, ma a fine 2015/16 c'erano già 4 italiani e 11 inglesi: i nostri sembrano arrivarci più tardi.
