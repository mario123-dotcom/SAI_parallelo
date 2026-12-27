# Homework 2 – Neo4j e confronto con MongoDB

Tutti i comandi si lanciano dalla cartella principale del repository, quella che contiene `homework1/` e `homework2/`. Sono scritti per Windows (PowerShell); su Linux e macOS usare `.venv/bin/python` al posto di `.\.venv\Scripts\python.exe`.

## 1. Cosa serve

- MongoDB con il database `dms_giovani`, costruito seguendo `homework1/README.md` (sezioni 2 e 3) **compresi gli indici**, e `mongosh` nel PATH. I comandi dell'homework 1 si lanciano dentro `homework1/`: alla fine tornare nella cartella principale (`cd ..`).
- Python 3.10 o successivo.
- Neo4j 5.13 o successivo, acceso, con un database **vuoto** (per esempio un'istanza nuova di Neo4j Desktop).

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r homework2/requirements.txt
```

Gli script chiedono la password di Neo4j. Se l'indirizzo non è quello predefinito: `--neo4j neo4j://127.0.0.1:7687`.

## 2. Costruire il grafo

```powershell
mongosh dms_giovani --quiet homework2/mongodb/00_passaggi.js
.\.venv\Scripts\python.exe -X utf8 homework2/neo4j/import/01_mongodb_to_neo4j.py
```

Il primo comando conta i passaggi per coppia nella nuova collezione `passes`: 22.049 coppie, 571.674 passaggi. Le collezioni dell'homework 1 non cambiano.
Il secondo crea vincoli, nodi, relazioni e indici, e termina con `Conteggi uguali a MongoDB`. Se il database Neo4j non è vuoto si ferma; `--ricrea` **cancella** i dati presenti e riparte.

| Nodo | Numero | Relazione | Numero |
| --- | ---: | --- | ---: |
| `Giocatore` | 1.335 | `HA_GIOCATO` | 30.428 |
| `Partita` | 760 | `GIOCA_PER` | 1.403 |
| `Club` | 1.483 | `PASSA_A` | 22.049 |
| `Nazionale` | 337 | `CARRIERA` | 9.554 |
| `Allenatore` | 64 | `CONVOCATO` | 3.330 |
| | | `DISPUTA` | 1.520 |
| | | `HA_ALLENATO` | 70 |

## 3. Eseguire e misurare le operazioni

Un solo comando ripete tutto, in ordine, e si ferma al primo errore:

```powershell
.\.venv\Scripts\python.exe -X utf8 homework2/misura_tutto.py
```

| Passo | Script | Cosa produce |
| --- | --- | --- |
| Explain MongoDB | `mongodb/OP*.js` | risultato e `mongodb/explain/OP*.json` |
| Equivalenza | `test_equivalenza.py` | verifica che i due database diano gli stessi risultati |
| PROFILE Neo4j | `neo4j/02_profile.py` | `neo4j/profile/`: controlli di qualità, prima, dopo e senza ogni singolo indice, supernodi |
| Tempi | `benchmark.py` | `benchmark_risultati.md` e `.json` |

Ogni script si può lanciare anche da solo. MongoDB e Neo4j devono stare **sullo stesso computer**, senza altri programmi pesanti aperti: i tempi si confrontano solo così. Il benchmark usa Python per entrambi, alterna le esecuzioni e riporta mediana, minimo e massimo. MongoDB è misurato con gli indici dell'homework 1 e, per OP7–OP10, anche con indici dedicati, creati e tolti dallo script.

`02_profile.py` toglie e ricrea i vincoli e gli indici del progetto: va usato su un database Neo4j dedicato. Se ne trova altri si ferma senza modificare nulla.

| OP | Operazione | Requisito |
| --- | --- | --- |
| OP1 | Scheda partita | operazione dell'homework 1 |
| OP3 | Variante A3 del cruscotto giovani: minuti e ingresso in nazionale | pipeline A3 dell'homework 1, con coorte corretta; `WITH`, `collect`, `count` |
| OP7 | Collegamento più corto tra due giovani nella rete dei passaggi | nuova operazione; `shortestPath` |
| OP8 | Collegamento più corto tra le carriere di due giovani | nuova operazione; `shortestPath`, lunghezza variabile |
| OP9 | Giovani italiani che ritrovano un compagno in un altro club | 4 livelli |
| OP10 | Altri club in cui hanno giocato gli italiani passati dall'Atalanta | raccomandazione («chi è passato da X è passato anche da Y») |
| OP11 | Chi gioca più dei giovani del paese: compagni di squadra con più minuti | nuova operazione; `WITH DISTINCT`, `CASE`, `count` |

## 4. Struttura

| Percorso | Contenuto |
| --- | --- |
| `mongodb/` | conteggio dei passaggi, versione MongoDB delle operazioni, explain |
| `neo4j/import/` | lettura da MongoDB, trasformazione e scrittura del grafo |
| `neo4j/schema/` | vincoli, indici, controlli di qualità, supernodi |
| `neo4j/queries/` | query Cypher, una per operazione |
| `neo4j/profile/` | output di `PROFILE`, prima e dopo |
| `misura_tutto.py`, `test_equivalenza.py`, `benchmark.py` | esecuzione completa, verifica dei risultati, tempi |

## 5. Scelte di trasformazione

- Gli eventi non diventano nodi: i passaggi riusciti sono accorpati in `PASSA_A`; gli altri eventi restano in MongoDB.
- `career` si divide in `CARRIERA` (club) e `CONVOCATO` (nazionali).
- Enyimba International e International Allies, segnati per errore come nazionali nell'homework 1, sono importati come club.
- Non sono importati: coordinate e cronologia degli eventi, stadio e arbitro delle partite, luogo di nascita dei giocatori, carriera storica degli allenatori. Le query dell'homework 1 che li usano (Q3, Q4, A4, A6) restano in MongoDB.
- Un valore `null` in MongoDB diventa una proprietà assente in Neo4j.

## 6. Equivalenza semantica delle operazioni

Le due versioni usano gli stessi identificatori e gli stessi criteri. Le
misure hanno senso soltanto dopo aver verificato questa equivalenza.

| Operazione | Contratto comune |
| --- | --- |
| OP1 | Stessa partita (3754078), risultato per squadra, allenatori **effettivamente riportati per quella partita**, formazione completa con ID, nome, titolarita' e minuti. Gli allenatori non vengono ricostruiti dai periodi di panchina. |
| OP3 | Stagione 2015/16, eta' 18-22, minuti positivi, nazionalita' della singola presenza (non quella di profilo); stesse fasce e categorie di evidenza. |
| OP7 | Cammino minimo orientato Berardi-Kane, massimo 15 archi di passaggi riusciti. Nessun cammino se la destinazione non e' raggiunta entro il limite. |
| OP8 | Cammino minimo Berardi-Kane alternando giocatori e club con presenze positive, massimo 6 club (12 archi); nazionali escluse, anche se sono ammessi club giovanili per questa specifica analisi di carriera. |
| OP9 | Giovani italiani impiegati in Serie A 2015/16, compagni con minuti positivi nella loro squadra di Serie A, poi entrambi in un altro club non giovanile, con presenze positive, inizio dal 1/7/2016 e periodi sovrapposti (intervalli semiaperti). Coppie non orientate, identificate dagli ID; ogni ricongiungimento conta una sola volta, anche quando entrambi sono giovani. Il campo `compagni` conta invece gli ex compagni distinti ritrovati. Classifica per numero di coppie e, a parita', QID dei club. |
| OP10 | Giocatori di nazionalita' italiana (quella del profilo) con almeno una presenza sia all'Atalanta sia al club raccomandato, club non giovanili; un giocatore contato una sola volta per club. Ordinamento decrescente per conteggio e, a parita', per QID. |
| OP11 | Stagione 2015/16. Giovani: nati dal 1/1/1993, con minuti positivi e nazionalita' di profilo del paese del campionato (Italia per la Serie A, Inghilterra per la Premier League). Si contano i compagni della stessa squadra con piu' minuti, in quella squadra, di almeno un giovane; ognuno una sola volta per campionato. `stranieri`: nazionalita' diversa dal paese; `veterani_del_paese`: stessa nazionalita', nati prima del 1/1/1987 (chi non ha data di nascita non e' contato come veterano). Percentuali sul totale dei compagni, a una cifra decimale. |

OP1 riprende la scheda partita dell'homework 1 con due differenze: usa un'altra partita (Chelsea–Swansea 2-2 invece di Swansea–Bournemouth 2-2) e restituisce la formazione completa, mentre lo script dell'homework 1 stampa solo i 5 giocatori con più minuti. La formazione comprende anche chi è rimasto in panchina, con 0 minuti: `HA_GIOCATO` indica quindi la presenza in lista, non per forza in campo.

Gli allenatori di OP1 sono salvati come proprietà di `DISPUTA`. `HA_ALLENATO` contiene i periodi in panchina e non basta per sapere chi ha guidato una singola gara, perché alcune partite hanno due allenatori o nessuno. L'alternativa era una relazione diretta tra `Allenatore` e `Partita`: l'abbiamo scartata perché OP1 deve solo mostrare i nomi e nessuna operazione parte da un allenatore. Il prezzo è che i nomi sono duplicati; se servissero domande sugli allenatori, quella relazione sarebbe la scelta giusta.

Rispetto alla versione consegnata dell'homework 1, OP3 esclude i giocatori con 0 minuti (da 200 a 108) e distingue chi è entrato in nazionale dopo il 2015/16 da chi c'era già o ha dati incerti.

OP7 è una nuova operazione: collega Berardi e Kane, due Under 23 del 2015/16. In Q3 dell'homework 1 Kane è primo per azioni decisive e Berardi è il primo italiano. Servono 7 passaggi. Una delle catene possibili, che in MongoDB può cambiare da un'esecuzione all'altra, è:

Domenico Berardi → Antonio Floro Flores → Roberto Inglese → Alberto Paloschi → Jack Cork → Jonjo Shelvey → Andros Townsend → Harry Kane

Il collegamento tra i due campionati è Paloschi, passato dal Chievo allo Swansea a stagione in corso. La catena non è un'azione di gioco: unisce passaggi di partite diverse, senza ordine temporale. Per esempio Paloschi e Cork giocano insieme dal 2 febbraio 2016, mentre Cork e Shelvey solo fino al 28 dicembre 2015. Esistono più catene della stessa lunghezza: Neo4j ne restituisce una con Nicola Rigoni e Modou Barrow al posto di Inglese e Cork.

In MongoDB `$graphLookup` restituisce 17.607 dei 22.049 collegamenti e il cammino si ricostruisce nell'applicazione; `shortestPath` restituisce direttamente il cammino. OP7 usa l'indice `op7_from` su `passes`, creato nell'homework 2. Se una partita viene ricaricata con OP5, vanno rigenerati `passes` e il grafo.

OP8 collega gli stessi due giocatori di OP7 attraverso i club della loro carriera, non solo quelli del 2015/16. Bastano 2 club, Sassuolo e Tottenham, uniti da un giocatore passato da entrambi: Vlad Chiricheș oppure Kevin-Prince Boateng. I cammini minimi sono questi due e ogni database ne restituisce uno. Essere passati dallo stesso club non vuol dire averci giocato insieme: secondo le date di Wikidata, Boateng lascia il Tottenham nel 2009, lo stesso anno in cui comincia la voce di Kane. In MongoDB la ricerca si fa nell'applicazione, con una query per ogni livello di club, perché `$graphLookup` non può controllare club e presenze sulla stessa voce di `career`.

OP9 trova 5 coppie di compagni che si ritrovano in un altro club, per esempio De Sciglio e Locatelli, dal Milan alla Juventus. Ogni riga contiene una sola coppia, quindi il risultato è un elenco e non una classifica. È anche un minimo: su 51 giovani, solo 14 hanno in Wikidata una voce di club successiva al 1° luglio 2016 con data di inizio e presenze; gli altri 37 non hanno cambiato club oppure hanno voci incomplete. «Compagni» significa aver giocato almeno un minuto per la stessa squadra nel 2015/16, non necessariamente nello stesso periodo. Molte date in Wikidata indicano solo l'anno (1° gennaio), quindi la sovrapposizione dei periodi è approssimata.

OP10 parte dai 32 giocatori italiani del dataset passati dall'Atalanta e conta in quali altri club hanno giocato. I più frequenti sono Genoa (9), Fiorentina (8) e Milan (7). Senza il filtro sulla nazionalità i giocatori sarebbero 53 e la prima sarebbe la Fiorentina. L'operazione considera tutte le età, perché tra gli italiani di 18–22 anni impiegati in Serie A nel 2015/16 solo 2 hanno presenze registrate con l'Atalanta. Come per OP9, le voci di carriera senza presenze in Wikidata non sono contate. Il risultato non indica se il passaggio sia avvenuto prima o dopo, e il limite di 10 esclude Ascoli e Cesena, a pari merito con gli ultimi club in classifica. Nei tempi non c'è una differenza significativa tra i due database.

OP11 conta i compagni di squadra che hanno giocato più di almeno un giovane del paese: 453 in Serie A (55,4% stranieri, 18,8% veterani italiani) e 468 in Premier League (68,2% stranieri, 7,3% veterani inglesi). Basta superare un solo giovane, quindi il conteggio comprende gran parte dei giocatori impiegati e le percentuali sono molto vicine a quelle generali (56,1% e 18,0% in Serie A, 68,0% e 7,1% in Premier League). Il risultato descrive la composizione delle rose: non dimostra che stranieri o veterani tolgano spazio ai giovani.

Per OP11 Neo4j è circa 24 volte più veloce, ma parte avvantaggiato: i minuti per squadra sono già calcolati in `GIOCA_PER` durante l'import, mentre MongoDB li somma ogni volta da `appearances`. Vincoli e indici non cambiano il piano della query: i db hits sono 20.283 con e senza.

Per OP3 e OP9 il grafo conserva la stagione in `Partita.stagione` e la
nazionalita' in `HA_GIOCATO.nazionalita`; quest'ultima puo' differire da quella
del profilo. OP1 conserva sulla relazione `DISPUTA` gli ID e i nomi degli
allenatori della gara, la squadra e il suo ID; `HA_GIOCATO.nome` conserva il
nome della presenza. Il flag giovanile e' mantenuto a livello della singola
voce di carriera (`CARRIERA.giovanile`), evitando di confondere la
classificazione del club con quella della singola esperienza.

### Test di equivalenza

`test_equivalenza.py` esegue gli stessi file `.js` e `.cypher` in sola lettura (`--solo-mongo` limita la prova a MongoDB). Per OP7 e OP8 possono esistere più cammini minimi: si controllano lunghezza, estremi e ogni arco contro una ricerca in ampiezza indipendente. Per le altre operazioni il riferimento è calcolato in Python dai documenti sorgente. Codice di uscita: 0 superato, 1 differenze, 2 prova non conclusiva.

Se il grafo è stato importato con una versione precedente degli script, `01_mongodb_to_neo4j.py --allinea-proprieta` aggiunge le proprietà mancanti senza cancellare nulla.
