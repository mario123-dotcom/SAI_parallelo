# Relazione HW2 – SAI - Giovani promesse

Componenti: Annunziata Armando, 0622702607 – Iannone Ursula Giovanna, IE22700126 – Stanco Mario, IE22700225

## 1. Workload esteso

| ID | Operazione | Tipo (R/W) | Frequenza stimata | Campi di filtro/ordinamento | Motivazione della stima (1 riga) |
|----|------------|------------|-------------------|-----------------------------|----------------------------------|
| OP1 | Scheda partita: squadre, gol, allenatori di quella gara e formazione completa con minuti. (Esempio: Chelsea–Swansea 2-2, partita 3754078) | R | Alta | `Partita.id` (=) | È la pagina d'ingresso di ogni analisi, come nell'homework 1. |
| OP3 | Cruscotto giovani: giocatori Under 23 impiegati nel campionato del proprio paese, per fascia di minuti (meno di 500, 500-1.500, 1.500-2.500, da 2.500) ed esito in nazionale maggiore: entrato dopo il 2015/16, c'era già, dato incerto, nessuna voce | R | Media | `HA_GIOCATO.nazionalita` (=), `eta` (range), `minuti` > 0; ordinamento per nazionalità e fascia | È un report periodico, non si consulta a ogni accesso. Riprende la pipeline A3, contando solo chi ha giocato.|
| OP7 | Catena di passaggi riusciti più corta da Domenico Berardi a Harry Kane. (cammino minimo, massimo 15 passaggi) | R | Bassa | `Giocatore.nome` (=) | È una curiosità da giornalista, su una coppia di giocatori alla volta. Unisce l'inglese e l'italiano under 23 con più azioni decisive in Q3 dell'homework 1 |
| OP8 | Catena di carriera più corta tra gli stessi due giovani, passando dai club (lunghezza variabile, massimo 6 club). Conta tutta la carriera, club giovanili compresi, nazionali escluse | R | Bassa | `Giocatore.nome` (=), `CARRIERA.presenze` > 0 | È una domanda occasionale su due nomi. Anche questa è una curiosità giornalistica. |
| OP9 | Giovani italiani della Serie A che, dopo il 2015/16, ritrovano un compagno in un altro club, con periodi sovrapposti (4 livelli), esclusi i club giovanili. | R | Bassa | `nazionalita` (=), `eta` (range), `CARRIERA.inizio` (range), `CARRIERA.presenze` > 0; ordinamento per numero di coppie | È uno studio sulle carriere, che si rifà solo quando cambiano i dati Wikidata.  Per compagni si intendono giocatori che hanno giocato almeno un minuto nella stessa squadra. |
| OP10 | «Chi è passato da X è passato anche da Y»: altri club degli italiani passati dall'Atalanta, prima o dopo, esclusi i club giovanili. | R | Media | `Club.qid` (=), `Giocatore.nazionalita` (=), `CARRIERA.presenze` > 0; ordinamento per numero di giocatori | Uno scout la ripete per ogni club che segue nei suoi lavori. Si è scelta l'Atalanta perché è nota per il suo settore giovanile. |
| OP11 | Chi gioca più dei giovani: compagni di squadra con più minuti di almeno un giovane del paese (nato dal 1993), e quanti sono stranieri o veterani (nati prima del 1987). | R | Media | `Giocatore.nascita` (range), `GIOCA_PER.minuti` (range) | Accompagna il cruscotto di OP3, quindi ha la stessa frequenza. Basta superare un solo giovane, quindi comprende gran parte della rosa.  |

## 2. Modellazione a grafo (max 120 parole per elemento)


Diagramma: ![Modello a grafo](modello_grafo.png)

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
- **Rischio al crescere dei dati (supernodi):** è il punto più delicato. Il Genoa ha 228 relazioni (media dei club 8,5) e l'Under 21 italiana 164 (media delle nazionali 9,9), come risulta da `neo4j/profile/supernodi.txt`. Con molte stagioni i grandi club diventerebbero supernodi: OP10 parte da un club e ne attraversa tutte le relazioni. 

-------------------------------------------

**Elemento del dominio 4: Passaggi tra giocatori (eventi)**

- **Scelta (nodo / relazione / proprietà / label):** relazione `(:Giocatore)-[:PASSA_A]->(:Giocatore)`, orientata da chi passa a chi riceve, una per coppia e squadra, con il numero di passaggi come proprietà.
- **Alternativa scartata:** un nodo per ognuno dei 2.667.508 eventi. Nessuna operazione del workload legge il singolo evento, e i giocatori più impiegati avrebbero migliaia di relazioni. Le analisi che usano gli eventi o le coordinate (OP4, Q3, Q4, A4, A6) restano in MongoDB.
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

Neo4j Community impone solo l'unicità: non controlla campi obbligatori, tipi, valori ammessi (`competition`) e intervalli (minuti 0–130, 22–60 giocatori in formazione). Perciò importiamo documenti già validati da MongoDB ed eseguiamo 13 controlli (`neo4j/schema/03_controlli.cypher`) che contano gli errori (oggi zero) ma non ne bloccano l'inserimento. In compenso, ogni relazione collega sempre due nodi esistenti, mentre in MongoDB un riferimento può indicare un documento inesistente.

| Indice | OP che lo usano | Neo4j Operatore prima → dopo | db hits prima → dopo | ms prima → dopo | File PROFILE |
|--------|-----------------|------------------------------|----------------------|-----------------|--------------|
| `Partita(id)`, da vincolo | OP1 | NodeByLabelScan → NodeUniqueIndexSeek | 1.905 → 386 (2 righe) | 1,6 → 1,4 | `OP1_senza_partita_id`, `OP1_after` |
| `Nazionale(qid)`, da vincolo | OP3 | DirectedRelationshipIndexSeek → DirectedRelationshipIndexSeek + NodeUniqueIndexSeek | 15.759 → 15.374 (8 righe) | 5,8 → 7,3 | `OP3_senza_nazionale_qid`, `OP3_after` |
| `Club(qid)`, da vincolo | OP10 | NodeByLabelScan → NodeUniqueIndexSeek | 11.649 → 1.933 (10 righe) | 2,5 → 1,4 | `OP10_senza_club_qid`, `OP10_after` |
| `Giocatore(nome)` | OP7 | NodeByLabelScan → NodeIndexSeek | 8.504 → 3.166 (1 riga) | 1,6 → 1,0 | `OP7_senza_giocatore_nome`, `OP7_after` |
| `Giocatore(nome)` | OP8 | NodeByLabelScan → NodeIndexSeek | 5.524 → 186 (1 riga) | 1,7 → 1,0 | `OP8_senza_giocatore_nome`, `OP8_after` |
| `HA_GIOCATO(nazionalita, eta)` | OP3 | NodeByLabelScan + NodeUniqueIndexSeek → DirectedRelationshipIndexSeek + NodeUniqueIndexSeek | 83.961 → 15.374 (8 righe) | 21,7 → 7,3 | `OP3_senza_presenza_naz_eta`, `OP3_after` |
| `HA_GIOCATO(nazionalita, eta)` | OP9 | NodeByLabelScan → DirectedRelationshipIndexSeek | 189.909 → 149.387 (5 righe) | 27,5 → 16,9 | `OP9_senza_presenza_naz_eta`, `OP9_after` |
| `Giocatore(id)`, da vincolo | import | NodeByLabelScan → NodeUniqueIndexSeek | 2.672 → 3 (1 riga) | 2,1 → 0,8 | `IMPORT_giocatore_*` |
| `Allenatore(id)`, da vincolo | import | NodeByLabelScan → NodeUniqueIndexSeek | 130 → 3 (1 riga) | 1,4 → 0,8 | `IMPORT_allenatore_*` |

Le misure sono prodotte in `neo4j/02_profile.py`, che toglie e ricrea un indice alla volta, con Neo4j 2026.11.0 Community; i tempi sono mediane di 20 esecuzioni. «Prima» significa senza quel solo indice, con tutti gli altri presenti; il confronto senza alcun indice è nei file `*_before.txt`. I db hits sono la misura più affidabile: i tempi sono di pochi millisecondi e cambiano da una prova all'altra.

**Indici da vincolo (`Partita(id)`, `Nazionale(qid)`, `Club(qid)`, `Giocatore(id)`, `Allenatore(id)`)**
- *A cosa servono:* trovano il nodo di partenza di OP1 e OP10, la nazionale di OP3 e, durante l'import, i due nodi da collegare.
- *Cosa cambia:* senza indice Neo4j legge tutti i nodi della label, tranne in OP3, dove il guadagno è minimo. Sull'import l'indice fa risparmiare al massimo 1,3 ms a ricerca, ma la ricerca si ripete per ognuna delle 68.354 relazioni.

**Indice `Giocatore(nome)`**
- *A cosa serve:* trova i due giocatori agli estremi del cammino in OP7 e OP8.
- *Cosa cambia:* i db hits di OP8 scendono da 5.524 a 186. L'indice accelera solo la partenza: il cammino si percorre poi seguendo le relazioni, senza indici.

**Indice `HA_GIOCATO(nazionalita, eta)` (composto, su relazione)**
- *A cosa serve:* seleziona subito le presenze dei giovani di un paese, per OP3 e OP9, senza partire da tutti i giocatori.
- *Come funziona:* prima l'uguaglianza (nazionalità), poi l'intervallo (età): è la stessa regola ESR dell'homework 1.
- *Cosa cambia:* in OP3 i db hits si riducono a meno di un quinto. In OP9 il guadagno è minore, perché il costo maggiore è attraversare le carriere.

**Indice scartato: `Club(nome)`**
- *A cosa servirebbe:* trovare il club di OP10 per nome.
- *Perché non serve:* il club si identifica con il QID, che ha già un indice. Con nome e QID insieme il piano resta uguale e i db hits pure: 1.934 → 1.934 (`scartato_club_nome_*`).

OP11 non compare nella tabella perché non usa indici: parte da tutti i giocatori, quindi i db hits sono 21.218 sia con sia senza.

## 5. Query in Cypher

| OP | File MongoDB | File Cypher | Più semplice da scrivere e perché (1 riga) |
|----|--------------|-------------|--------------------------------------------|
| OP1 | `mongodb/OP1.js` | `neo4j/queries/OP1.cypher` | MongoDB: la scheda è già un documento, basta un `findOne`; in Cypher va ricomposta con `collect`. |
| OP3 (pipeline A3; `WITH`, `collect`, `count`) | `mongodb/OP3.js` | `neo4j/queries/OP3.cypher` | Cypher: le liste filtrate si leggono meglio di `$filter` e `$switch` annidati. |
| OP7 (`shortestPath`) | `mongodb/OP7.js` | `neo4j/queries/OP7.cypher` | Cypher: `shortestPath` restituisce il cammino; `$graphLookup` solo la rete, e il cammino va ricostruito in JavaScript. |
| OP8 (`shortestPath`, lunghezza variabile) | `mongodb/OP8.js` | `neo4j/queries/OP8.cypher` | Cypher: due `MATCH` e un filtro; in MongoDB una query per livello, scritta a mano, perché `$graphLookup` non controlla club e presenze sulla stessa voce di `career`. |
| OP9 | `mongodb/OP9.js` | `neo4j/queries/OP9.cypher` | Cypher: il percorso si scrive come si disegna; in MongoDB servono sei `$lookup`. |
| OP10 | `mongodb/OP10.js` | `neo4j/queries/OP10.cypher` | Cypher: andata e ritorno dal club in una riga; in MongoDB `$unwind` e due `$group`. |
| OP11 (`WITH DISTINCT`, `CASE`, `count`) | `mongodb/OP11.js` | `neo4j/queries/OP11.cypher` | Cypher: il confronto tra compagni è un solo pattern, anche grazie ai minuti già sommati in `GIOCA_PER`. |

## 6. Analisi comparativa (max 600 parole)

### Somiglianze

In entrambi i modelli si parte dalle operazioni, non dai dati, e si accettano dati derivati per velocizzare le letture: `GIOCA_PER` ha lo stesso ruolo di `season_totals` nell'homework 1. Anche gli indici seguono la stessa logica: trovano il punto di partenza, uguaglianza prima dell'intervallo.

### Differenze

In MongoDB ogni `$lookup` è una nuova ricerca. In Neo4j è una relazione salvata, che si segue senza cercare. MongoDB premia ciò che si legge insieme, Neo4j ciò che si attraversa. Cambia anche il controllo dei dati: MongoDB valida il contenuto ma non i riferimenti, Neo4j Community i collegamenti ma non il contenuto.

### Esempi

- **Scheda partita (OP1).** In MongoDB è un documento; in Neo4j si ricompone da 38 relazioni.
- **Da Berardi a Kane (OP7).** Bastano 7 passaggi, ad esempio `Berardi → Floro Flores → Inglese → Paloschi → Cork → Shelvey → Townsend → Kane`. Neo4j restituisce il cammino, `$graphLookup` 17.607 dei 22.049 collegamenti.
- **Carriere (OP8).** Bastano 2 club, Sassuolo e Tottenham, uniti da Chiricheș (o Boateng, ci sono due cammini equivalenti).
- **Compagni ritrovati (OP9).** Cinque coppie, in cui De Sciglio e Locatelli, dal Milan alla Juventus. È un minimo: solo 16 giovani su 55 hanno una voce successiva completa.
- **Dall'Atalanta (OP10).** Dei 32 italiani passati da lì, 9 hanno giocato nel Genoa, 8 nella Fiorentina, 7 nel Milan.
- **Chi gioca più dei giovani (OP11).** 453 compagni in Serie A e 468 in Premier: stranieri il 55,4% e il 68,2%, veterani il 18,8% e il 7,3%. Tra tutti i giocatori impiegati le quote sono quasi uguali (56,1% e 68,0%; 18,0% e 7,1%).

### Vantaggi e limiti

- **MongoDB** è preferibile per schede, cruscotti e grandi volumi, come i 2.667.508 eventi cercati per zona. Il limite sono le domande a più salti.
- **Neo4j** è preferibile per cammini, compagni in comune e raccomandazioni. Il limite è la preparazione: il grafo va costruito e rigenerato quando i dati cambiano.

### Prestazioni delle query

Mediane di 30 esecuzioni alternate (`benchmark.py`), dopo aver verificato con `test_equivalenza.py` che i risultati coincidano. Tra parentesi MongoDB con indici dedicati, provati solo per OP7, OP8, OP9 e OP10: OP1 e OP3 ne hanno già uno adatto, OP11 legge quasi tutte le presenze.

| OP | MongoDB, ms | Neo4j, ms | Più veloce |
|----|-------------|-----------|------------|
| OP1 | 0,8 | 2,5 | MongoDB, 3,4x |
| OP3 | 10,2 | 15,3 | MongoDB, 1,5x |
| OP7 | 191,8 (189,7) | 4,8 | Neo4j, 39,5x |
| OP8 | 34,2 (30,7) | 4,3 | Neo4j, 7,2x |
| OP9 | 349,4 (72,6) | 46,7 | Neo4j, 1,6x |
| OP10 | 1,9 (1,4) | 1,9 | MongoDB, 1,4x |
| OP11 | 61,8 | 13,5 | Neo4j, 4,6x |

- **Scrittura:** i cammini sono molto più corti in Cypher.
- **Esecuzione:** in OP9 l'indice dedicato riduce i documenti di un `$lookup` da 284.750 a 545. In OP11 Neo4j parte avvantaggiato: i minuti sono già sommati.
- **Risorse:** il grafo è un secondo database da occupare e allineare.

### Un'idea diffusa smentita o ridimensionata dai nostri dati

*«Se i dati sono collegati, il grafo è sempre più veloce.»* Nel nostro caso no. OP10 è l'esempio classico per i grafi, eppure i due database sono quasi alla pari: 1,9 ms MongoDB, 1,9 Neo4j. Il motivo è il modello scelto: la carriera è già dentro il documento del giocatore, quindi non serve un join per leggerla. Il grafo fa la differenza quando i salti sono molti: in OP7 è 40 volte più veloce.

## 7. Riflessione critica e uso dell'AI (max 250 parole)

Parti in cui è stata usata l'AI:

Per le parti più tecniche come script di import, test di equivalenza e misure automatiche è stato utile l'utilizzo di strumenti di AI.

Un suggerimento rifiutato e perché:

Un'operazione valida, ma scartata, riguardava gli allenatori: confrontare i minuti dati ai giovani italiani da chi ha guidato anche la nazionale con quelli dati dagli altri. Era adatta al grafo, perché unisce giocatori, partite, club e allenatori. I casi però erano troppo pochi e ogni risultato dipendeva da uno o due giocatori: per Ventura da Belotti e Benassi che facevano salire la quota a circa 13%, mentre con Mancini un solo giovane italiano è sceso in campo, per 11 minuti.

Cosa cambieremmo nel modello MongoDB dell'homework 1:

Salveremmo i minuti per squadra in `players.teams_2015_16`, che OP11 oggi somma ogni volta, e aggiungeremmo un indice su `appearances.player_id`: OP9 passa da 349 a 73 ms. 

Dal punto di vista calcistico, i dati non danno la colpa agli stranieri: davanti ai giovani italiani sono il 55,4%, quasi quanto in tutto il campionato. Dopo il 2015/16 arrivano in nazionale 9 italiani su 55 e 9 inglesi su 62, quote simili. Il ritardo sembra quindi nascere presto, dove i nostri dati non arrivano: Primavera, Serie B, prestiti. Con quei dati (banche dati a pagamento usate dai club), il grafo potrebbe seguire i percorsi dal vivaio alla nazionale e mostrare dove si interrompono.
