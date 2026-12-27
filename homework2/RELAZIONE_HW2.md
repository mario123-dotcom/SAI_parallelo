# Relazione HW2 – SAI - Giovani promesse

Componenti: Annunziata Armando, 0622702607 – Iannone Ursula Giovanna, IE22700126 – Stanco Mario, IE22700225

## 1. Workload esteso

| ID | Operazione | Tipo (R/W) | Frequenza stimata | Campi di filtro/ordinamento | Motivazione della stima (1 riga) |
|----|------------|------------|-------------------|-----------------------------|----------------------------------|
| OP1 | Scheda partita (homework 1): squadre, gol, allenatori di quella gara e formazione completa con minuti. Esempio: Chelsea–Swansea 2-2, partita 3754078 | R | A | `Partita.id` (=) | È la pagina d'ingresso di ogni analisi, come nell'homework 1. |
| OP3 | Cruscotto giovani (homework 1, pipeline A3): giocatori di 18-22 anni impiegati nel campionato del proprio paese, per fascia di minuti (meno di 500, 500-1.500, 1.500-2.500, da 2.500) ed esito in nazionale maggiore: entrato dopo il 2015/16, c'era già, dato incerto, nessuna voce | R | M | `HA_GIOCATO.nazionalita` (=), `eta` (range), `minuti` > 0; ordinamento per nazionalità e fascia | È un report periodico, non si consulta a ogni accesso. |
| OP7 | Catena di passaggi riusciti più corta da Berardi a Kane, il primo italiano e il primo assoluto in Q3 dell'homework 1 (cammino minimo, massimo 15 passaggi) | R | B | `Giocatore.nome` (=) | È una curiosità da giornalista, su una coppia di giocatori alla volta. |
| OP8 | Catena di carriera più corta tra gli stessi due giovani, passando dai club (lunghezza variabile, massimo 6 club). Conta tutta la carriera, club giovanili compresi, nazionali escluse | R | B | `Giocatore.nome` (=), `CARRIERA.presenze` > 0 | Come OP7: una domanda occasionale su due nomi. |
| OP9 | Giovani italiani della Serie A che, dopo il 2015/16, ritrovano un compagno in un altro club, con periodi sovrapposti (4 livelli). «Compagni»: almeno un minuto nella stessa squadra, non per forza insieme. Solo club non giovanili | R | B | `nazionalita` (=), `eta` (range), `CARRIERA.inizio` (range), `CARRIERA.presenze` > 0; ordinamento per numero di coppie | È uno studio sulle carriere, che si rifà solo quando cambiano i dati Wikidata. |
| OP10 | «Chi è passato da X è passato anche da Y» (raccomandazione): altri club degli italiani passati dall'Atalanta, prima o dopo. Solo club non giovanili; ogni giocatore conta una volta per club | R | M | `Club.qid` (=), `Giocatore.nazionalita` (=), `CARRIERA.presenze` > 0; ordinamento per numero di giocatori | Uno scout la ripete per ogni club che segue. |
| OP11 | Chi gioca più dei giovani: compagni di squadra con più minuti di almeno un giovane del paese (nato dal 1993), e quanti sono stranieri o veterani (nati prima del 1987). Basta superare un solo giovane, quindi comprende gran parte della rosa | R | M | `Giocatore.nascita` (range), `GIOCA_PER.minuti` (range) | Accompagna il cruscotto di OP3, quindi ha la stessa frequenza. |

## 2. Modellazione a grafo (max 120 parole per elemento)

Diagramma: `modello_grafo.png`

![Modello a grafo](modello_grafo.png)

Il criterio seguito è: diventa **nodo** ciò da cui parte o passa un attraversamento, diventa **relazione** ciò che collega due entità, con i suoi attributi come proprietà. Quello che serve solo a filtrare resta una proprietà.

**Elemento del dominio 1: Giocatore – Partita (presenze)**

- **Scelta (nodo / relazione / proprietà / label):** due nodi, `:Giocatore` e `:Partita`, uniti da `(:Giocatore)-[:HA_GIOCATO]->(:Partita)`. Minuti, titolarità, ruoli, cartellini, età e nazionalità sono proprietà della relazione, perché valgono per quella partita. Chi resta in panchina ha 0 minuti: la relazione indica la presenza in lista.
- **Alternativa scartata:** un nodo `:Presenza` in mezzo, come la collezione `appearances`. Ogni attraversamento farebbe un salto in più, e nessuna operazione collega la presenza a una terza entità.
- **Operazioni che motivano la scelta:** OP1, OP3, OP9.
- **Rischio al crescere dei dati (supernodi):** basso. Una partita ha al massimo 49 relazioni e il numero non cresce nel tempo; un giocatore ne aggiunge una per ogni partita in cui è in lista.

-------------------------------------------

**Elemento del dominio 2: Giocatore – Club nella stagione**

- **Scelta (nodo / relazione / proprietà / label):** relazione derivata `(:Giocatore)-[:GIOCA_PER]->(:Club)`, con minuti e presenze del 2015/16 già sommati durante l'import.
- **Alternativa scartata:** ricavare la squadra dalle presenze, passando per la partita. OP9 e OP11 cercano i compagni di squadra: dovrebbero attraversare fino a 38 partite per ogni giocatore e sommare i minuti a ogni richiesta.
- **Operazioni che motivano la scelta:** OP9, OP11.
- **Rischio al crescere dei dati (supernodi):** con più stagioni servirebbe una relazione per stagione, con la stagione come proprietà. È un dato duplicato: se una partita viene ricaricata va ricalcolato, altrimenti non coincide più con `HA_GIOCATO`.

-------------------------------------------

**Elemento del dominio 3: Giocatore – Club e Nazionale (carriera)**

- **Scelta (nodo / relazione / proprietà / label):** ogni voce dell'array `career` diventa una relazione con date, presenze, gol e prestito: `CARRIERA` verso `:Club`, `CONVOCATO` verso `:Nazionale`.
- **Alternativa scartata:** una sola label per club e nazionali. OP8 passerebbe anche dalle nazionali e unirebbe giocatori che non hanno mai avuto un club in comune; ogni query dovrebbe escluderle con un filtro.
- **Operazioni che motivano la scelta:** OP3, OP8, OP9, OP10.
- **Rischio al crescere dei dati (supernodi):** è il punto più delicato. Il Genoa ha 228 relazioni e l'Under 21 italiana 164, contro una media di 8,5 per i club. Con molte stagioni i grandi club diventerebbero supernodi: OP10 parte proprio da un club e ne attraversa tutte le relazioni.

-------------------------------------------

**Elemento del dominio 4: Passaggi tra giocatori (eventi)**

- **Scelta (nodo / relazione / proprietà / label):** relazione `(:Giocatore)-[:PASSA_A]->(:Giocatore)`, orientata da chi passa a chi riceve, una per coppia e squadra, con il numero di passaggi come proprietà.
- **Alternativa scartata:** un nodo per ognuno dei 2.667.508 eventi. Nessuna operazione del workload legge il singolo evento, e ogni giocatore avrebbe migliaia di relazioni. Le analisi che usano gli eventi o le coordinate (OP4, Q3, Q4, A4, A6) restano in MongoDB.
- **Operazioni che motivano la scelta:** OP7.
- **Rischio al crescere dei dati (supernodi):** contenuto, perché nuove partite aumentano soprattutto il contatore. Il prezzo è che si perdono ordine e data dei passaggi: la catena di OP7 non è un'azione di gioco.

-------------------------------------------

**Elemento del dominio 5: Club – Partita**

- **Scelta (nodo / relazione / proprietà / label):** relazione `(:Club)-[:DISPUTA]->(:Partita)`, due per partita, con casa o trasferta, gol, nome della squadra e allenatori di quella gara.
- **Alternativa scartata:** due tipi di relazione, `CASA` e `TRASFERTA`. OP1 vuole sempre entrambe le squadre e dovrebbe nominarli tutti e due. Scartata anche una relazione tra allenatore e partita: OP1 mostra solo i nomi. Non basta nemmeno `HA_ALLENATO`, perché alcune partite hanno due allenatori o nessuno.
- **Operazioni che motivano la scelta:** OP1.
- **Rischio al crescere dei dati (supernodi):** un club aggiunge 38 relazioni a stagione, una crescita lenta. I nomi degli allenatori sono copie da tenere allineate.

-------------------------------------------

**Elemento del dominio 6: Allenatore – Club (periodi in panchina)**

- **Scelta (nodo / relazione / proprietà / label):** nodo `:Allenatore` e relazione `(:Allenatore)-[:HA_ALLENATO]->(:Club)` con date e numero di partite. Un allenatore richiamato ha due relazioni con lo stesso club.
- **Alternativa scartata:** l'allenatore come proprietà del club, come in `manager_spells`. Non si potrebbe passare da un club all'altro attraverso chi li ha guidati.
- **Operazioni che motivano la scelta:** nessuna delle sette. L'elemento è nel grafo per rappresentare lo stesso dominio dell'homework 1 e per domande future, ad esempio i minuti dei giovani per allenatore (pipeline A5).
- **Rischio al crescere dei dati (supernodi):** nullo, al massimo 3 relazioni per allenatore.

-------------------------------------------

**Elemento del dominio 7: Campionato, stagione e nazionalità**

- **Scelta (nodo / relazione / proprietà / label):** proprietà di `:Partita`, `:Club`, `:Giocatore` e `HA_GIOCATO`.
- **Alternativa scartata:** tre nodi `:Campionato`, `:Stagione` e `:Paese`. Hanno pochissimi valori: sarebbero supernodi fin dall'inizio, con 380 partite per campionato e 346 giocatori per l'Italia. Le operazioni li usano per filtrare, mai come passaggio tra due entità.
- **Operazioni che motivano la scelta:** OP3, OP9, OP10, OP11.
- **Rischio al crescere dei dati (supernodi):** nessun supernodo. Il valore si ripete su molti nodi e relazioni, ma non cambia mai.

-------------------------------------------

Corrispondenza tra i modelli:

| Elemento MongoDB | Elemento Neo4j | Cosa cambia |
|------------------|----------------|-------------|
| Documento di `players` | Nodo `:Giocatore` | Restano anagrafica e minuti totali; la carriera esce dal documento. |
| Array incorporato `players.career` | Relazioni `CARRIERA` e `CONVOCATO` | Il club diventa un nodo unico, condiviso da tutti i giocatori, invece di un nome ripetuto. |
| Array `players.teams_2015_16` | Relazione `GIOCA_PER` | Aggiunge i minuti per squadra, che nel documento mancano. |
| Documento di `matches` | Nodo `:Partita` | Restano data, giornata, stagione e campionato. |
| Sotto-documenti `home` e `away` | Relazione `DISPUTA` | Da campi fissi a due relazioni uguali, distinte dalla proprietà `casa`. |
| Array `matches.lineups` e collezione `appearances` | Relazione `HA_GIOCATO` | La doppia copia dell'homework 1 diventa una sola. Restano sulla relazione nome e nazionalità di quella presenza, che in 4 casi non coincide con il profilo. |
| Documento di `teams` | Nodo `:Club` | Le 40 squadre e i club delle carriere sono lo stesso tipo di nodo. |
| Array `teams.manager_spells` | Relazione `HA_ALLENATO` | Una relazione per periodo e allenatore. |
| Documento di `coaches` | Nodo `:Allenatore` | Resta solo l'anagrafica. |
| Documenti di `events` (passaggi riusciti) | Relazione `PASSA_A` | Da un documento per passaggio a un conteggio per coppia. |
| Riferimenti `events.related_events` | – | Non importati: nessuna operazione li usa. |

## 3. Import (max 100 parole)

| Nodo/relazione | Numero di nodi/relazioni |
|----------------|--------------------------|
| `:Giocatore` | 1.335 |
| `:Partita` | 760 |
| `:Club` | 1.483 |
| `:Nazionale` | 337 |
| `:Allenatore` | 64 |
| `HA_GIOCATO` | 30.428 |
| `GIOCA_PER` | 1.403 |
| `PASSA_A` | 22.049 |
| `CARRIERA` | 9.554 |
| `CONVOCATO` | 3.330 |
| `DISPUTA` | 1.520 |
| `HA_ALLENATO` | 70 |

Eventuali trasformazioni e dati persi o duplicati:

`neo4j/import/01_mongodb_to_neo4j.py` legge MongoDB con il driver Python, scrive a blocchi con `UNWIND` e confronta i conteggi finali.

- **Accorpati:** 571.674 passaggi riusciti in 22.049 `PASSA_A`, contati prima in MongoDB (`mongodb/00_passaggi.js`); `lineups` e `appearances` in `HA_GIOCATO`.
- **Scartati:** gli altri eventi, le coordinate, lo stadio, l'arbitro, il luogo di nascita e la carriera storica degli allenatori.
- **Duplicati:** minuti per squadra in `GIOCA_PER`; nomi degli allenatori in `DISPUTA`.
- **Corretti:** due club (Enyimba International e International Allies) segnati come nazionali nell'homework 1.
- **Valori `null`:** in Neo4j diventano proprietà assenti.

## 4. Vincoli e indici

Vincoli definiti:

Cinque vincoli di unicità (`neo4j/schema/01_vincoli.cypher`): `id` per `:Giocatore`, `:Partita` e `:Allenatore`, `qid` per `:Club` e `:Nazionale`. Ognuno crea anche l'indice con cui si cerca il nodo.

Cosa garantiva $jsonSchema e ora non è più garantito, e come lo si compensa:

Non sono più garantiti campi obbligatori, tipi, valori ammessi (`competition`) e intervalli (minuti 0–130, da 22 a 60 giocatori in formazione): Neo4j Community impone solo l'unicità. Compensiamo importando documenti già validati e con 13 controlli (`neo4j/schema/03_controlli.cypher`) che contano le violazioni, oggi zero: trovano l'errore, ma non lo impediscono. In cambio una relazione non può puntare a un nodo inesistente, cosa che MongoDB non garantisce.

| Indice | OP che lo usano | Neo4j Operatore prima → dopo | db hits prima → dopo | ms prima → dopo | File PROFILE |
|--------|-----------------|------------------------------|----------------------|-----------------|--------------|
| `Partita(id)`, da vincolo | OP1 | NodeByLabelScan → NodeUniqueIndexSeek | 1.905 → 386 (2 righe) | 1,8 → 1,9 | `OP1_senza_partita_id`, `OP1_after` |
| `Nazionale(qid)`, da vincolo | OP3 | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek + NodeUniqueIndexSeek | 14.794 → 14.434 (8 righe) | 5,2 → 6,8 | `OP3_senza_nazionale_qid`, `OP3_after` |
| `Club(qid)`, da vincolo | OP10 | NodeByLabelScan → NodeUniqueIndexSeek | 11.649 → 1.933 (10 righe) | 3,6 → 1,6 | `OP10_senza_club_qid`, `OP10_after` |
| `Giocatore(nome)` | OP7 | NodeByLabelScan → NodeIndexSeek | 8.315 → 2.977 (1 riga) | 2,7 → 1,4 | `OP7_senza_giocatore_nome`, `OP7_after` |
| `Giocatore(nome)` | OP8 | NodeByLabelScan → NodeIndexSeek | 5.749 → 411 (1 riga) | 1,6 → 1,8 | `OP8_senza_giocatore_nome`, `OP8_after` |
| `HA_GIOCATO(nazionalita, eta)` | OP3 | NodeByLabelScan + NodeUniqueIndexSeek → DirectedRelationshipIndexSeek + NodeUniqueIndexSeek | 84.725 → 14.434 (8 righe) | 20,7 → 6,8 | `OP3_senza_presenza_naz_eta`, `OP3_after` |
| `HA_GIOCATO(nazionalita, eta)` | OP9 | NodeByLabelScan → DirectedRelationshipIndexSeek | 179.051 → 138.420 (5 righe) | 23,6 → 16,6 | `OP9_senza_presenza_naz_eta`, `OP9_after` |
| `Giocatore(id)`, da vincolo | import | NodeByLabelScan → NodeUniqueIndexSeek | 2.672 → 3 (1 riga) | 2,6 → 1,0 | `IMPORT_giocatore_*` |
| `Allenatore(id)`, da vincolo | import | NodeByLabelScan → NodeUniqueIndexSeek | 130 → 3 (1 riga) | 1,4 → 1,0 | `IMPORT_allenatore_*` |

Misure prodotte da `neo4j/02_profile.py`, che toglie e ricrea un indice alla volta, con Neo4j 2026.11.0 Community; i tempi sono mediane di 20 esecuzioni. «Prima» significa senza quel solo indice, con tutti gli altri presenti; il confronto senza alcun indice è nei file `*_before.txt`. I db hits sono la misura più affidabile: i tempi sono di pochi millisecondi e cambiano da una prova all'altra.

**Indici da vincolo (`Partita(id)`, `Nazionale(qid)`, `Club(qid)`, `Giocatore(id)`, `Allenatore(id)`)**
- *A cosa servono:* trovano il nodo di partenza di OP1 e OP10, la nazionale di OP3 e, durante l'import, i due nodi da collegare.
- *Cosa cambia:* senza indice Neo4j legge tutti i nodi della label, tranne in OP3, dove il guadagno è minimo. Sull'import l'indice fa risparmiare al massimo 1,6 ms a ricerca, ma la ricerca si ripete per ognuna delle 68.354 relazioni.

**Indice `Giocatore(nome)`**
- *A cosa serve:* trova i due giocatori agli estremi del cammino in OP7 e OP8.
- *Cosa cambia:* i db hits di OP8 scendono da 5.749 a 411. L'indice accelera solo la partenza: il cammino si percorre poi seguendo le relazioni, senza indici.

**Indice `HA_GIOCATO(nazionalita, eta)` (composto, su relazione)**
- *A cosa serve:* seleziona subito le presenze dei giovani di un paese, per OP3 e OP9, senza partire da tutti i giocatori.
- *Come funziona:* prima l'uguaglianza (nazionalità), poi l'intervallo (età): è la stessa regola ESR dell'homework 1.
- *Cosa cambia:* in OP3 i db hits si riducono a circa un sesto. In OP9 il guadagno è minore, perché il costo maggiore è attraversare le carriere.

**Indice scartato: `Club(nome)`**
- *A cosa servirebbe:* trovare il club di OP10 per nome.
- *Perché non serve:* il club si identifica con il QID, che ha già un indice. Con nome e QID insieme il piano resta uguale e i db hits pure: 1.934 → 1.934 (`scartato_club_nome_*`).

Il grado dei nodi citato nella sezione 2 viene da `neo4j/schema/04_supernodi.cypher` (`neo4j/profile/supernodi.txt`). OP11 non usa indici: parte da tutti i giocatori e fa 21.218 db hits con e senza.

## 5. Query in Cypher

| OP | File MongoDB | File Cypher | Più semplice da scrivere e perché (1 riga) |
|----|--------------|-------------|--------------------------------------------|
| OP1 | `mongodb/OP1.js` | `neo4j/queries/OP1.cypher` | MongoDB: la scheda è già un documento, basta un `findOne`; in Cypher va ricomposta con `collect`. |
| OP3 (pipeline A3; `WITH`, `collect`, `count`) | `mongodb/OP3.js` | `neo4j/queries/OP3.cypher` | Cypher, di poco: le liste filtrate si leggono meglio di `$filter` e `$switch` annidati. |
| OP7 (`shortestPath`) | `mongodb/OP7.js` | `neo4j/queries/OP7.cypher` | Cypher: `shortestPath` restituisce il cammino; `$graphLookup` solo la rete, e il cammino va ricostruito in JavaScript. |
| OP8 (`shortestPath`, lunghezza variabile) | `mongodb/OP8.js` | `neo4j/queries/OP8.cypher` | Cypher: due `MATCH` e un filtro; in MongoDB una query per livello, scritta a mano, perché `$graphLookup` non controlla club e presenze sulla stessa voce di `career`. |
| OP9 (4 livelli) | `mongodb/OP9.js` | `neo4j/queries/OP9.cypher` | Cypher: il percorso si scrive come si disegna; in MongoDB servono sei `$lookup`. |
| OP10 (raccomandazione) | `mongodb/OP10.js` | `neo4j/queries/OP10.cypher` | Cypher: andata e ritorno dal club in una riga; in MongoDB `$unwind` e due `$group`. |
| OP11 (`WITH DISTINCT`, `CASE`, `count`) | `mongodb/OP11.js` | `neo4j/queries/OP11.cypher` | Cypher: il confronto tra compagni è un solo pattern, anche grazie ai minuti già sommati in `GIOCA_PER`. |

## 6. Analisi comparativa (max 600 parole)

### Somiglianze

In entrambi i modelli si parte dalle operazioni, non dai dati, e si accettano dati derivati per velocizzare le letture: `GIOCA_PER` ha lo stesso ruolo di `season_totals` nell'homework 1. Anche gli indici seguono la stessa logica: trovano il punto di partenza, uguaglianza prima dell'intervallo.

### Differenze

In MongoDB il collegamento è un valore da cercare: ogni `$lookup` è una nuova ricerca. In Neo4j è una relazione salvata, che si segue senza cercare. MongoDB premia ciò che si legge insieme, Neo4j ciò che si attraversa.

Cambia anche il controllo dei dati: MongoDB valida il contenuto ma non i riferimenti, Neo4j Community i collegamenti ma non il contenuto.

### Esempi

- **Scheda partita (OP1).** In MongoDB è un documento; in Neo4j si ricompone da 38 relazioni.
- **Da Berardi a Kane (OP7).** Bastano 7 passaggi, ad esempio Berardi → Floro Flores → Inglese → Paloschi → Cork → Shelvey → Townsend → Kane. Neo4j restituisce il cammino, `$graphLookup` 17.607 dei 22.049 collegamenti.
- **Carriere (OP8).** Bastano 2 club, Sassuolo e Tottenham, uniti da Chiricheș o Boateng.
- **Compagni ritrovati (OP9).** Cinque coppie, tra cui De Sciglio e Locatelli, dal Milan alla Juventus. È un minimo: solo 14 giovani su 51 hanno una voce successiva completa, e spesso la data indica solo l'anno.
- **Dall'Atalanta (OP10).** Dei 32 italiani passati da lì, 9 hanno giocato nel Genoa, 8 nella Fiorentina, 7 nel Milan.
- **Chi gioca più dei giovani (OP11).** 453 compagni in Serie A e 468 in Premier: stranieri il 55,4% e il 68,2%, veterani il 18,8% e il 7,3%. Tra tutti i giocatori impiegati le quote sono quasi uguali (56,1% e 68,0%; 18,0% e 7,1%): il dato descrive le rose, non dimostra che gli stranieri tolgano spazio.

### Vantaggi e limiti

- **MongoDB** è preferibile per schede, cruscotti e grandi volumi, come i 2.667.508 eventi cercati per zona. Il limite sono le domande a più salti.
- **Neo4j** è preferibile per cammini, compagni in comune e raccomandazioni. Il limite è la preparazione: il grafo va costruito e rigenerato quando i dati cambiano.

Per il nostro osservatorio terremmo MongoDB come archivio e Neo4j per le reti.

### Prestazioni delle query

Mediane di 30 esecuzioni alternate (`benchmark.py`), dopo aver verificato con `test_equivalenza.py` che i risultati coincidano. Tra parentesi MongoDB con indici dedicati, provati solo per OP7–OP10: OP1 e OP3 ne hanno già uno adatto, OP11 legge quasi tutte le presenze.

| OP | MongoDB, ms | Neo4j, ms | Più veloce |
|----|-------------|-----------|------------|
| OP1 | 0,9 | 3,8 | MongoDB, 4,3x |
| OP3 | 9,8 | 13,1 | MongoDB, 1,3x |
| OP7 | 179,5 (177,7) | 5,3 | Neo4j, 33,3x |
| OP8 | 32,7 (29,2) | 4,5 | Neo4j, 6,5x |
| OP9 | 291,5 (60,3) | 43,6 | Neo4j, 1,4x |
| OP10 | 3,9 (2,8) | 4,2 | MongoDB, 1,5x |
| OP11 | 58,6 | 13,5 | Neo4j, 4,3x |

- **Scrittura:** i cammini sono molto più corti in Cypher.
- **Esecuzione:** in OP9 l'indice dedicato riduce i documenti di un `$lookup` da 251.250 a 488. In OP11 Neo4j parte avvantaggiato: i minuti sono già sommati.
- **Risorse:** il grafo è un secondo database da occupare e allineare.

Su un secondo computer (`benchmark_risultati_windows.md`) i rapporti cambiano: OP7 50,9x, OP9 5,5x, OP11 24,4x. Il verso è lo stesso in tutte le operazioni tranne OP10, dove i due database sono vicini.

### Un'idea diffusa smentita o ridimensionata dai nostri dati

*«Se ci sono relazioni, il database a grafo è sempre più veloce.»* OP10 è una raccomandazione, l'esempio classico per i grafi, eppure qui il grafo non vince: MongoDB è avanti di 1,5x con un indice dedicato e quasi alla pari senza; sul secondo computer Neo4j è avanti, ma solo di 1,3x. La carriera è incorporata nel giocatore, quindi il primo salto è già nel documento. Il grafo vince quando i salti sono molti o il loro numero non è noto.

## 7. Riflessione critica e uso dell'AI (max 250 parole)

Parti in cui è stata usata l'AI:

L'AI è stata utile nelle parti più tecniche: script di import, traduzione delle pipeline in Cypher, test di equivalenza, misure automatiche e revisione finale di script e relazione.

Un suggerimento rifiutato e perché:

Il primo modello proposto importava tutti i 2.667.508 eventi come nodi, collegati in ordine da una relazione `NEXT`. Lo script conteneva un errore: elaborava venti partite per volta senza raggrupparle, quindi univa l'ultimo evento di una partita al primo di un'altra. Ce ne siamo accorti dai conteggi: 2.667.470 relazioni invece di 2.666.748, cioè una in meno degli eventi per ogni partita. Anche corretto, il modello non era adatto: nessuna operazione legge il singolo evento. Lo abbiamo sostituito con 22.049 relazioni `PASSA_A`.

Cosa cambieremmo nel modello MongoDB dell'homework 1:

- **Minuti per squadra** in `players.teams_2015_16`, oggi solo un elenco: OP11 non dovrebbe sommarli ogni volta dalle presenze.
- **Un indice su `appearances.player_id`**: nell'homework 1 nessuna operazione partiva dalle presenze di un giocatore; con OP9 il tempo scende da 292 a 60 ms.
- **Il tipo di club letto dalla fonte**: `national_team` è ricavato dal nome, e «International» ha fatto passare due club per nazionali.
- **La coorte di A3**: contava anche chi non aveva mai giocato. In OP3 i giocatori passano da 200 a 108.
