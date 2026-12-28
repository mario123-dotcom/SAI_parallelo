# Relazione HW2 – SAI - Giovani promesse

Componenti: Annunziata Armando, 0622702607 – Iannone Ursula Giovanna, IE22700126 – Stanco Mario, IE22700225

## 1. Workload esteso

| ID | Operazione | Tipo (R/W) | Frequenza stimata | Campi di filtro/ordinamento | Motivazione della stima |
|----|------------|------------|-------------------|-----------------------------|----------------------------------|
| OP1 | Scheda partita: squadre, gol, allenatori di quella gara e formazione completa con minuti. (Esempio: Chelsea–Swansea 2-2, partita 3754078) | R | Alta | `Partita.id` (=) | È la pagina d'ingresso di ogni analisi, come nell'homework 1. |
| OP3 | Cruscotto giovani: giocatori Under 23 impiegati nel campionato del proprio paese, per fascia di minuti (meno di 500, 500-1.500, 1.500-2.500, da 2.500) ed esito in nazionale maggiore: entrato dopo il 2015/16, c'era già, dato incerto, nessuna voce | R | Media | `HA_GIOCATO.nazionalita` (=), `eta` (range), `minuti` > 0; ordinamento per nazionalità e fascia | È un report periodico, non si consulta a ogni accesso. Riprende la pipeline A3, contando solo chi ha giocato.|
| OP7 | Dai e vai: tiri dei giovani Under 23 nati da un'azione in cui il giovane ha già passato il pallone, che poi gli torna dopo almeno un compagno. Confronto tra italiani in Serie A e inglesi in Premier. (lunghezza variabile) | R | Bassa | `HA_GIOCATO.nazionalita` (=), `eta` (range), `minuti` > 0; ordinamento per numero di dai e vai | È un'analisi tattica che uno scout chiede ogni tanto. Dice quali giovani fanno partire l'azione oltre a concluderla. |
| OP8 | Catena di carriera più corta tra Domenico Berardi e Harry Kane, passando dai club (lunghezza variabile, massimo 6 club). Conta tutta la carriera, club giovanili compresi, nazionali escluse | R | Bassa | `Giocatore.nome` (=), `CARRIERA.presenze` > 0 | È una domanda occasionale su due nomi, una curiosità giornalistica. Unisce l'inglese e l'italiano Under 23 con più azioni decisive in Q3 dell'homework 1. |
| OP9 | Da quali club si arriva in nazionale: per ogni club di Serie A, quanti italiani ci hanno giocato prima dell'esordio in nazionale maggiore (entro giugno 2016), e quali giovani non ancora convocati ci giocano nel 2015/16. (3 livelli) | R | Bassa | `Nazionale.qid` (=), `CONVOCATO.inizio` (range), `CARRIERA.inizio` (range), `CARRIERA.presenze` > 0; ordinamento per numero di arrivati | È uno studio sulle carriere, che si rifà solo quando cambiano i dati Wikidata. |
| OP10 | Dove toccano palla e da dove creano pericolo: Kane e Berardi a confronto in 5 zone della metà campo offensiva | R | Media | `Giocatore.nome` (=); ordinamento per xG + xA | È la scheda tattica di un giocatore, che uno scout ripete per ogni nome che segue. |
| OP11 | Quali giovani italiani giocano nelle stesse zone di Berardi e Kane: i 5 più simili a ciascuno, tra chi ha almeno 900 minuti (raccomandazione) | R | Media | `HA_GIOCATO.nazionalita` (=), `eta` (range), `Giocatore.nome` (=); ordinamento per somiglianza | Si apre dalla scheda di OP10, quindi ha la stessa frequenza. |

## 2. Modellazione a grafo


Diagramma: ![Modello a grafo](figure/modello_grafo.png)

Il criterio seguito è: diventa **nodo** ciò da cui parte o passa un attraversamento, diventa **relazione** ciò che collega due entità, con i suoi attributi come proprietà. Quello che serve solo a filtrare resta una proprietà.

**Elemento del dominio 1: Giocatore – Partita (presenze)**

- **Scelta (nodo / relazione / proprietà / label):** due nodi, `:Giocatore` e `:Partita`, uniti da `(:Giocatore)-[:HA_GIOCATO]->(:Partita)`. Minuti, titolarità, età e nazionalità sono proprietà della relazione, perché valgono per quella partita. Chi resta in panchina ha 0 minuti: la relazione indica la presenza in lista.
- **Alternativa scartata:** un nodo `:Presenza` in mezzo, come la collezione `appearances`. Ogni attraversamento farebbe un salto in più, e nessuna operazione collega la presenza a una terza entità.
- **Operazioni che motivano la scelta:** OP1, OP3, OP7, OP9, OP11.
- **Rischio al crescere dei dati (supernodi):** basso. Una partita ha al massimo 49 relazioni e il numero non cresce nel tempo; un giocatore ne aggiunge una per ogni partita in cui è in lista.

-------------------------------------------

**Elemento del dominio 2: Giocatore – Club nella stagione**

- **Scelta (nodo / relazione / proprietà / label):** relazione derivata `(:Giocatore)-[:GIOCA_PER]->(:Club)`, con minuti e presenze del 2015/16 già sommati durante l'import.
- **Alternativa scartata:** ricavare la squadra dalle presenze, passando per la partita. OP9 cerca i giovani di ogni club: dovrebbe attraversare fino a 38 partite per ogni giocatore e sommare i minuti a ogni richiesta.
- **Operazioni che motivano la scelta:** OP9.
- **Rischio al crescere dei dati (supernodi):** con più stagioni servirebbe una relazione per stagione, con la stagione come proprietà. È un dato duplicato: se una partita viene ricaricata va ricalcolato, altrimenti non coincide più con `HA_GIOCATO`.

-------------------------------------------

**Elemento del dominio 3: Giocatore – Club e Nazionale (carriera)**

- **Scelta (nodo / relazione / proprietà / label):** ogni voce dell'array `career` diventa una relazione con date, presenze, gol e prestito: `CARRIERA` verso `:Club`, `CONVOCATO` verso `:Nazionale`.
- **Alternativa scartata:** una sola label per club e nazionali. OP8 passerebbe anche dalle nazionali e unirebbe giocatori che non hanno mai avuto un club in comune; ogni query dovrebbe escluderle con un filtro. Tra le `:Nazionale` ci sono anche 8 rappresentative, come B Italia, che Wikidata indica come club.
- **Operazioni che motivano la scelta:** OP3, OP8, OP9.
- **Rischio al crescere dei dati (supernodi):** è il punto più delicato. Il Genoa ha 228 relazioni (media dei club 8,5) e l'Under 21 italiana 164 (media delle nazionali 9,8), come risulta da `neo4j/profile/supernodi.txt`. Con molte stagioni i grandi club diventerebbero supernodi.

-------------------------------------------

**Elemento del dominio 4: Azioni che portano al tiro (eventi)**

- **Scelta (nodo / relazione / proprietà / label):** nodi `:Tiro` (xG, gol) e `:Passaggio`. L'azione si legge nell'ordine in cui è successa: `(:Giocatore)-[:ESEGUE]->(:Passaggio)-[:PORTA_A]->(:Passaggio)-[:PORTA_A]->(:Tiro)<-[:TIRA]-(:Giocatore)`.
- **Alternativa scartata:** una relazione `PASSA_A` tra giocatori con il numero di passaggi. Era la nostra prima versione, ma perdeva l'ordine: la catena trovata univa passaggi di partite diverse, quindi non era un'azione vera.
- **Operazioni che motivano la scelta:** OP7.
- **Rischio al crescere dei dati (supernodi):** crescono i nodi, non le relazioni di ognuno: un passaggio ne ha al massimo 5. Abbiamo importato solo i 59.187 passaggi che portano a un tiro, non tutti i 2.667.508 eventi, che nessuna operazione legge.

-------------------------------------------

**Elemento del dominio 5: Giocatore – Zona del campo**

- **Scelta (nodo / relazione / proprietà / label):** 5 nodi `:Zona` (area, trequarti centrale, due fasce, costruzione) e relazione `(:Giocatore)-[:TOCCA]->(:Zona)`: quante volte il giocatore ha il pallone in quella zona e quanto pericolo crea, con i suoi tiri (xG) e con i passaggi che mandano al tiro un compagno (xA).
- **Alternativa scartata:** una griglia di 192 celle, come una heatmap. Avrebbe molte più relazioni, e una cella da sola non dice nulla di calcistico.
- **Operazioni che motivano la scelta:** OP10, OP11.
- **Rischio al crescere dei dati (supernodi):** le zone sono supernodi (936 relazioni in media, massimo 1.002) e crescono con i giocatori. OP11 li evita partendo dai giocatori, che hanno al massimo 5 `TOCCA`: ne attraversa 316. Senza l'indice sul nome passa dalle zone e ne attraversa 94.806.

-------------------------------------------

**Elemento del dominio 6: Club – Partita**

- **Scelta (nodo / relazione / proprietà / label):** relazione `(:Club)-[:DISPUTA]->(:Partita)`, due per partita, con casa o trasferta, gol, nome della squadra e allenatori di quella gara.
- **Alternativa scartata:** due tipi di relazione, `CASA` e `TRASFERTA`. OP1 vuole sempre entrambe le squadre e dovrebbe nominarli tutti e due. Scartata anche una relazione tra allenatore e partita: OP1 mostra solo i nomi. Non basta nemmeno `HA_ALLENATO`, perché alcune partite hanno due allenatori o nessuno.
- **Operazioni che motivano la scelta:** OP1.
- **Rischio al crescere dei dati (supernodi):** un club aggiunge 38 relazioni a stagione, una crescita lenta. I nomi degli allenatori sono copie da tenere allineate.

-------------------------------------------

**Elemento del dominio 7: Allenatore – Club (periodi in panchina)**

- **Scelta (nodo / relazione / proprietà / label):** nodo `:Allenatore` e relazione `(:Allenatore)-[:HA_ALLENATO]->(:Club)` con date e numero di partite. Un allenatore richiamato ha due relazioni con lo stesso club.
- **Alternativa scartata:** l'allenatore come proprietà del club, come in `manager_spells`. Non si potrebbe passare da un club all'altro attraverso chi li ha guidati.
- **Operazioni che motivano la scelta:** nessuna delle sette. L'elemento è nel grafo per rappresentare lo stesso dominio dell'homework 1 e per domande future, ad esempio i minuti dei giovani per allenatore (pipeline A5).
- **Rischio al crescere dei dati (supernodi):** nullo, al massimo 3 relazioni per allenatore.

-------------------------------------------

**Elemento del dominio 8: Campionato, stagione e nazionalità**

- **Scelta (nodo / relazione / proprietà / label):** proprietà di `:Partita`, `:Club`, `:Giocatore` e `HA_GIOCATO`.
- **Alternativa scartata:** tre nodi `:Campionato`, `:Stagione` e `:Paese`. Hanno pochissimi valori: sarebbero supernodi fin dall'inizio, con 380 partite per campionato e 346 giocatori per l'Italia. Le operazioni li usano per filtrare, mai come passaggio tra due entità.
- **Operazioni che motivano la scelta:** OP3, OP7, OP9, OP11.
- **Rischio al crescere dei dati (supernodi):** nessun supernodo. Il valore si ripete su molti nodi e relazioni, ma non cambia mai.

-------------------------------------------

Corrispondenza tra i modelli:

| Elemento MongoDB | Elemento Neo4j | Cosa cambia |
|------------------|----------------|-------------|
| Documento di `players` | Nodo `:Giocatore` | Restano anagrafica e minuti totali; la carriera esce dal documento. |
| Array incorporato `players.career` | Relazioni `CARRIERA` e `CONVOCATO` | Il club diventa un nodo unico, condiviso da tutti i giocatori, invece di un nome ripetuto. |
| Array `players.teams_2015_16` | Relazione `GIOCA_PER` | Aggiunge i minuti per squadra, che nel documento mancano. |
| Documento di `matches` | Nodo `:Partita` | Restano data, stagione e campionato. |
| Sotto-documenti `home` e `away` | Relazione `DISPUTA` | Da campi fissi a due relazioni uguali, distinte dalla proprietà `casa`. |
| Array `matches.lineups` e collezione `appearances` | Relazione `HA_GIOCATO` | La doppia copia dell'homework 1 diventa una sola. Restano sulla relazione nome e nazionalità di quella presenza, che in 4 casi non coincide con il profilo. |
| Documento di `teams` | Nodo `:Club` | Le 40 squadre e i club delle carriere sono lo stesso tipo di nodo. |
| Array `teams.manager_spells` | Relazione `HA_ALLENATO` | Una relazione per periodo e allenatore. |
| Documento di `coaches` | Nodo `:Allenatore` | Resta solo l'anagrafica. |
| Documenti di `events` (tiri, rigori esclusi) | Nodo `:Tiro` e relazione `TIRA` | Restano xG e gol; il tiratore diventa un collegamento. |
| Documenti di `events` (passaggi che portano al tiro) | Nodo `:Passaggio`, relazioni `ESEGUE` e `PORTA_A` | L'ordine dell'azione, che prima si ricavava da possesso e `index`, diventa un cammino. |
| Documenti di `events` (azioni nella metà campo offensiva) | Relazione `TOCCA` verso `:Zona` | Da un documento per azione a un riepilogo per giocatore e zona. |
| Riferimenti `events.related_events` | – | Non importati: nessuna operazione li usa. |

## 3. Import

| Nodo/relazione | Numero di nodi/relazioni |
|----------------|--------------------------|
| `:Giocatore` | 1.335 |
| `:Partita` | 760 |
| `:Club` | 1.475 |
| `:Nazionale` | 345 |
| `:Allenatore` | 64 |
| `:Tiro` | 19.693 |
| `:Passaggio` | 59.187 |
| `:Zona` | 5 |
| `HA_GIOCATO` | 30.428 |
| `GIOCA_PER` | 1.403 |
| `CARRIERA` | 9.514 |
| `CONVOCATO` | 3.383 |
| `DISPUTA` | 1.520 |
| `HA_ALLENATO` | 70 |
| `TIRA` | 19.693 |
| `ESEGUE` | 59.187 |
| `PORTA_A` | 59.361 |
| `TOCCA` | 4.682 |

Eventuali trasformazioni e dati persi o duplicati:

`neo4j/import/01_mongodb_to_neo4j.py` legge MongoDB con il driver Python, scrive a blocchi con `UNWIND` e confronta i conteggi finali.

- **Preparati in MongoDB:** due nuove collezioni, `tiri` (ogni tiro con i passaggi che lo precedono, `mongodb/00_tiri.js`) e `tocchi_zone` (azioni per zona, `mongodb/00_tocchi_zone.js`).
- **Accorpati:** `lineups` e `appearances` in `HA_GIOCATO`.
- **Scartati:** gli altri eventi, le coordinate, ruoli, cartellini, stadio, arbitro, luogo di nascita, carriera storica degli allenatori.
- **Duplicati:** minuti per squadra in `GIOCA_PER`; nomi degli allenatori in `DISPUTA`.
- **Corretti:** 23 voci di nazionale mancanti o incomplete in Wikidata, già nell'homework 1; 2 club segnati come nazionali.
- **Valori `null`:** in Neo4j diventano proprietà assenti.

## 4. Vincoli e indici

Vincoli definiti:

Otto vincoli di unicità (`neo4j/schema/01_vincoli.cypher`): `id` per `:Giocatore`, `:Partita`, `:Allenatore`, `:Tiro` e `:Passaggio`, `qid` per `:Club` e `:Nazionale`, `nome` per `:Zona`. Ognuno crea anche l'indice con cui si cerca il nodo.

Cosa garantiva $jsonSchema e ora non è più garantito, e come lo si compensa:

Neo4j Community impone solo l'unicità: non controlla campi obbligatori, tipi, valori ammessi e intervalli. Un esempio: una presenza con −5 minuti. MongoDB la rifiuta, Neo4j la accetta. Perciò importiamo documenti già validati ed eseguiamo 18 controlli (`neo4j/schema/03_controlli.cypher`), che la segnalano ma non la bloccano (oggi zero errori). In compenso, ogni relazione collega sempre due nodi esistenti, mentre in MongoDB un riferimento può indicare un documento inesistente.

| Indice | OP che lo usano | Neo4j Operatore prima → dopo | db hits prima → dopo | ms prima → dopo | File PROFILE |
|--------|-----------------|------------------------------|----------------------|-----------------|--------------|
| `Partita(id)`, da vincolo | OP1 | NodeByLabelScan → NodeUniqueIndexSeek | 1.905 → 386 (2 righe) | 1,4 → 1,3 | `OP1_senza_partita_id`, `OP1_after` |
| `Nazionale(qid)`, da vincolo | OP3 | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek + NodeUniqueIndexSeek | 15.778 → 15.375 (8 righe) | 4,9 → 6,0 | `OP3_senza_nazionale_qid`, `OP3_after` |
| `Nazionale(qid)`, da vincolo | OP9 | NodeByLabelScan → NodeUniqueIndexSeek | 25.650 → 24.961 (19 righe) | 7,2 → 7,1 | `OP9_senza_nazionale_qid`, `OP9_after` |
| `Giocatore(nome)` | OP8 | NodeByLabelScan → NodeIndexSeek | 5.673 → 335 (1 riga) | 1,4 → 0,5 | `OP8_senza_giocatore_nome`, `OP8_after` |
| `Giocatore(nome)` | OP10 | NodeByLabelScan → NodeIndexSeek | 2.757 → 90 (10 righe) | 2,0 → 0,8 | `OP10_senza_giocatore_nome`, `OP10_after` |
| `Giocatore(nome)` | OP11 | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek + NodeIndexSeek | 197.345 → 8.082 (2 righe) | 37,5 → 2,3 | `OP11_senza_giocatore_nome`, `OP11_after` |
| `HA_GIOCATO(nazionalita, eta)` | OP3 | NodeByLabelScan + NodeUniqueIndexSeek → DirectedRelationshipIndexSeek + NodeUniqueIndexSeek | 83.962 → 15.375 (8 righe) | 18,0 → 6,0 | `OP3_senza_presenza_naz_eta`, `OP3_after` |
| `HA_GIOCATO(nazionalita, eta)` | OP7 | NodeByLabelScan → DirectedRelationshipIndexSeek | 109.056 → 37.644 (2 righe) | 22,8 → 9,8 | `OP7_senza_presenza_naz_eta`, `OP7_after` |
| `HA_GIOCATO(nazionalita, eta)` | OP11 | NodeByLabelScan + NodeIndexSeek → DirectedRelationshipIndexSeek + NodeIndexSeek | 48.388 → 8.082 (2 righe) | 9,3 → 2,3 | `OP11_senza_presenza_naz_eta`, `OP11_after` |
| `Giocatore(id)`, da vincolo | import | NodeByLabelScan → NodeUniqueIndexSeek | 2.672 → 3 (1 riga) | 1,7 → 0,5 | `IMPORT_giocatore_*` |
| `Allenatore(id)`, da vincolo | import | NodeByLabelScan → NodeUniqueIndexSeek | 130 → 3 (1 riga) | 0,5 → 0,4 | `IMPORT_allenatore_*` |
| `Club(qid)`, da vincolo | import | NodeByLabelScan → NodeUniqueIndexSeek | 2.952 → 3 (1 riga) | 1,9 → 0,4 | `IMPORT_club_*` |
| `Tiro(id)`, da vincolo | import | NodeByLabelScan → NodeUniqueIndexSeek | 39.388 → 3 (1 riga) | 7,2 → 0,4 | `IMPORT_tiro_*` |
| `Passaggio(id)`, da vincolo | import | NodeByLabelScan → NodeUniqueIndexSeek | 118.375 → 2 (1 riga) | 21,2 → 0,4 | `IMPORT_passaggio_*` |
| `Zona(nome)`, da vincolo | import | NodeByLabelScan → NodeUniqueIndexSeek | 11 → 2 (1 riga) | 0,5 → 0,4 | `IMPORT_zona_*` |

Le misure sono prodotte in `neo4j/02_profile.py`, che toglie e ricrea un indice alla volta, con Neo4j 2026.11.0 Community; i tempi sono mediane di 100 esecuzioni, dopo 100 a vuoto. «Prima» significa senza quel solo indice, con tutti gli altri presenti; il confronto senza alcun indice è nei file `*_before.txt`. I db hits sono la misura più affidabile: i tempi sono di pochi millisecondi e cambiano da una prova all'altra.

**Indici da vincolo (`id`, `qid` e `nome` della zona)**
- *A cosa servono:* trovano il nodo di partenza di OP1, la nazionale di OP3 e OP9 e, durante l'import, i due nodi da collegare.
- *Cosa cambia:* senza indice Neo4j legge tutti i nodi della label. Il guadagno maggiore è nell'import: cercare un passaggio scende da 21,2 a 0,4 ms, e la ricerca si ripete per ognuna delle 189.241 relazioni. Su `Nazionale(qid)` il risparmio è solo del 3% e i tempi non migliorano: il vincolo resta perché impedisce nazionali doppie.

**Indice `Giocatore(nome)`**
- *A cosa serve:* trova Berardi e Kane in OP8, OP10 e OP11.
- *Cosa cambia:* in OP8 accelera solo la partenza, poi il cammino si percorre seguendo le relazioni, senza indici. In OP11 cambia tutto il percorso: con l'indice Neo4j parte dai due giocatori e legge solo le loro zone, senza passa dalle zone e attraversa tutti quelli che ci giocano (316 `TOCCA` contro 94.806).

**Indice `HA_GIOCATO(nazionalita, eta)` (composto, su relazione)**
- *A cosa serve:* seleziona subito le presenze dei giovani di un paese, per OP3, OP7 e OP11, senza partire da tutti i giocatori.
- *Come funziona:* prima l'uguaglianza (nazionalità), poi l'intervallo (età): è la stessa regola ESR dell'homework 1.
- *Cosa cambia:* in OP3 i db hits si riducono a meno di un quinto, in OP7 a circa un terzo, in OP11 a un sesto.

**Indice scartato: `Giocatore(nazionalita)`**
- *A cosa servirebbe:* trovare gli italiani in OP9.
- *Perché non serve:* Neo4j parte dalla nazionale e segue le convocazioni: quando controlla la nazionalità ha già trovato il giocatore. Il piano resta uguale e i db hits pure: 24.961 → 24.961 (`scartato_giocatore_nazionalita_*`).

## 5. Query in Cypher

| OP | File MongoDB | File Cypher | Più semplice da scrivere e perché |
|----|--------------|-------------|--------------------------------------------|
| OP1 | `mongodb/OP1.js` | `neo4j/queries/OP1.cypher` | MongoDB: la scheda è già un documento, basta un `findOne`; in Cypher va ricomposta con `collect`. |
| OP3 (pipeline A3; `WITH`, `collect`, `count`) | `mongodb/OP3.js` | `neo4j/queries/OP3.cypher` | Cypher: le liste filtrate si leggono meglio di `$filter` e `$switch` annidati. |
| OP7 (lunghezza variabile) | `mongodb/OP7.js` | `neo4j/queries/OP7.cypher` | Cypher: `PORTA_A*2..` si legge come l'azione; in MongoDB si cerca il tiratore nell'array dei passaggi, che però va preparato prima. |
| OP8 (`shortestPath`, lunghezza variabile) | `mongodb/OP8.js` | `neo4j/queries/OP8.cypher` | Cypher: due `MATCH` e un filtro; in MongoDB una query per livello, scritta a mano, perché `$graphLookup` non controlla club e presenze sulla stessa voce di `career`. |
| OP9 (3 livelli; `collect`, `count`) | `mongodb/OP9.js` | `neo4j/queries/OP9.cypher` | Cypher: nazionale, giocatore, club e giovane si seguono come si disegnano; in MongoDB servono quattro `$lookup`. |
| OP10 | `mongodb/OP10.js` | `neo4j/queries/OP10.cypher` | Quasi pari: una relazione in Cypher, un `$lookup` in MongoDB. |
| OP11 (`WITH DISTINCT`, `CASE`) | `mongodb/OP11.js` | `neo4j/queries/OP11.cypher` | Cypher: giocatore, zona e giocatore sono un solo pattern; in MongoDB le due liste di zone vanno unite a mano. |

## 6. Analisi comparativa

### Somiglianze

In entrambi i modelli si parte dalle operazioni, non dai dati, e si accettano dati derivati per velocizzare le letture: `GIOCA_PER` ha lo stesso ruolo di `season_totals` nell'homework 1. Anche gli indici seguono la stessa logica: trovano il punto di partenza, uguaglianza prima dell'intervallo.

### Differenze

In MongoDB ogni `$lookup` è una nuova ricerca. In Neo4j è una relazione salvata, che si segue senza cercare. MongoDB premia ciò che si legge insieme, Neo4j ciò che si attraversa. Cambia anche il controllo dei dati: MongoDB valida il contenuto ma non i riferimenti, Neo4j Community i collegamenti ma non il contenuto.

### Esempi

- **Scheda partita (OP1).** In MongoDB è un documento; in Neo4j si ricompone da 38 relazioni.
- **Dai e vai (OP7).** Gli italiani lo fanno in 85 tiri su 554 (15,3%), gli inglesi in 126 su 724 (17,4%). In testa Berardi (12), Kane e Barkley (21).
- **Carriere (OP8).** Bastano 2 club, Sassuolo e Tottenham, uniti da Boateng (o Chiricheș, ci sono due cammini equivalenti). Non vuol dire che abbiano giocato insieme.
- **Verso la nazionale (OP9).** Dalla Fiorentina sono passati 13 giocatori poi arrivati in nazionale, ma l'unico giovane non ancora convocato è Lezzerini, con 116 minuti. Dal Sassuolo ne sono passati solo 3, eppure ci giocano Berardi, Pellegrini e Politano, tutti e tre poi convocati.
- **Zone (OP10).** Berardi tocca palla soprattutto sulla fascia destra (30% delle azioni, Kane 10%), ma anche per lui il pericolo nasce in area (59%, Kane 78%).

![Dove toccano palla e dove diventano pericolosi](figure/figura_op10.png)

- **Giocatori simili (OP11).** Per zone occupate, i più vicini a Berardi sono Politano (95 su 100) e Paganini; a Kane, Belotti (88). Conta dove giocano, non quanto sono forti. I portieri sono esclusi, perché in attacco toccano pochissimi palloni.

### Vantaggi e limiti

- **MongoDB** è preferibile per schede, cruscotti e grandi volumi, come i 2.667.508 eventi cercati per zona. Il limite sono le domande a più salti.
- **Neo4j** è preferibile per cammini, carriere e raccomandazioni. Il limite è la preparazione: il grafo va costruito e rigenerato quando i dati cambiano.

### Prestazioni delle query

Mediane in ms di 100 esecuzioni (`misure/benchmark.py`), dopo aver verificato con `misure/test_equivalenza.py` che i risultati coincidano. Tra parentesi MongoDB con indici dedicati, provati solo per OP8-OP11: le altre operazioni ne hanno già uno adatto.

| OP | MongoDB, ms | Neo4j, ms | Più veloce | Più veloce dopo una pausa |
|----|-------------|-----------|------------|---------------------------|
| OP1 | 0,2 | 1,1 | MongoDB, 4,5x | MongoDB, 3,2x |
| OP3 | 7,5 | 6,1 | Neo4j, 1,2x | **MongoDB, 1,6x** |
| OP7 | 15,6 | 9,7 | Neo4j, 1,6x | **MongoDB, 1,4x** |
| OP8 | 33,1 (16,7) | 1,4 | Neo4j, 11,9x | Neo4j, 8,0x |
| OP9 | 56,8 (57,7) | 7,2 | Neo4j, 7,9x | Neo4j, 3,2x |
| OP10 | 2,3 (0,9) | 1,7 | MongoDB, 1,8x | MongoDB, 1,7x |
| OP11 | 7,6 (7,3) | 5,1 | Neo4j, 1,4x | Neo4j, 1,1x |

- **Perché la pausa:** nella tabella ogni query si ripete subito dopo la precedente. In un'applicazione, però, le richieste arrivano ogni tanto: per questo le abbiamo misurate anche aspettando 20 ms prima di ognuna. Rallentano entrambi, ma Neo4j di più: OP7 passa da 9,7 a 26,8 ms, in MongoDB da 15,6 a 19,1. I tempi completi sono in `misure/benchmark_risultati.md`.
- **Esecuzione:** OP1 è sempre di MongoDB, OP8 e OP9 sempre di Neo4j. In OP10 e OP11 la differenza è di circa 2 ms o meno.
- **Scrittura:** cammini e carriere sono molto più corti in Cypher.
- **Risorse:** il grafo è un secondo database da occupare e allineare.

### Un'idea diffusa smentita o ridimensionata dai nostri dati

*«Se i dati sono collegati, il grafo è sempre più veloce.»* Nel nostro caso no. OP1 collega partita, squadre e giocatori, eppure vince MongoDB, perché è tutto già nello stesso documento. In OP3 e OP7 basta una pausa di 20 ms per cambiare il vincitore. Il grafo fa la differenza quando i salti sono molti, come in OP8 e OP9.

## 7. Riflessione critica e uso dell'AI

Parti in cui è stata usata l'AI:

Per le parti più tecniche come script di import, test di equivalenza, misure automatiche e figura di OP10 è stato utile l'utilizzo di strumenti di AI. Ci hanno aiutato anche nelle query dell'homework 2 e nel cercare le voci di nazionale mancanti in Wikidata.

Un suggerimento rifiutato e perché:

- **La heatmap nel grafo.** Per OP10 era stata proposta una griglia di 192 celle. In Neo4j si può fare, ma non conviene: è un conteggio, che MongoDB fa già con l'indice 2d. Con 5 zone, invece, Neo4j può confrontare i giocatori.
- **Chi pesa di più.** Era stata proposta la quota di xG della squadra passata dal giocatore: metteva Berardi davanti a Kane e spiegava la differenza con le squadre. Non ci ha convinto. I compagni hanno occasioni simili (xG medio 0,082 al Tottenham, 0,085 al Sassuolo), mentre i tiri di Kane valgono quasi il doppio: 0,116 contro 0,062 (`mongodb/verifica_xg_medio.js` calcola l'xG medio dei tiri, rigori esclusi).

Cosa cambieremmo nel modello MongoDB dell'homework 1:

Aggiungeremmo la collezione `tiri`: A4 oggi legge 2.667.508 eventi per trovarne 19.693. Controlleremmo subito le nazionali con una seconda fonte: in Wikidata mancava anche Cristante, che ha 48 presenze in nazionale.

Dal punto di vista calcistico, arrivano in nazionale 19 giovani italiani su 55 e 23 inglesi su 62, quote simili. A fine 2015/16, però, c'erano già 4 italiani e 11 inglesi: i nostri sembrano arrivarci più tardi. Il ritardo potrebbe nascere dove i nostri dati non arrivano: Primavera, Serie B, prestiti. Con dati commerciali il grafo potrebbe seguire i percorsi dal vivaio alla nazionale e mostrare dove si interrompono.
