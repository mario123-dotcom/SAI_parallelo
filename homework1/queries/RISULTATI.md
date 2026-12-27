# Risultati di query e pipeline

Commento esteso e tabelle della sezione 6 di `RELAZIONE.md`. I dati riguardano una sola stagione: descrivono associazioni, non cause.

## Q1 – I 10 nati dal 1995 con più minuti nel proprio campionato

*Risultato.* I 10 italiani sommano 12.349 minuti, gli inglesi 9.360. In Italia giocano soprattutto Romagnoli (3.184), Donnarumma (2.785) e Gollini (2.458), due dei quali portieri; dal settimo in poi nessuno supera i 410 minuti. In Inghilterra solo Alli supera i 2.000 minuti, ma il decimo (Ojo) arriva a 426. Nella top 10 italiana il minutaggio è più concentrato: la classifica da sola non dimostra quanti giovani complessivamente esordiscano nei due campionati.

## Q2 – Giovani con ingresso in nazionale maggiore documentato dopo il 2015/16

*Risultato.* L'ingresso successivo alla stagione è documentato per 8 italiani su 51 (15,7%) e 9 inglesi su 57 (15,8%). Tra gli italiani figurano Belotti, Berardi e Pellegrini; tra gli inglesi Redmond, Ward-Prowse e Grealish. Le percentuali sono pressoché uguali, e non dimostrano un vantaggio inglese nel percorso verso la nazionale. Le voci incomplete o già anteriori alla soglia sono analizzate separatamente in A3.

## Q3 – Azioni decisive degli Under 23 nella trequarti

*Risultato.* 6.333 azioni: 3.286 tiri, 1.718 passaggi decisivi e 1.329 dribbling riusciti. I più attivi sono Harry Kane (225), Paulo Dybala (203) e Ross Barkley (201); il primo italiano è Domenico Berardi (142), settimo. Il giovane che incide negli ultimi metri c'è anche in Serie A, ma in testa ci sono un argentino e due inglesi.

## Q4 – Italiani che hanno giocato, per area di nascita

*Risultato.* Fra gli italiani con minuti effettivi in Serie A, 111 sono nati al Nord, 62 al Centro e 57 al Sud e nelle isole (230 in totale); i 12 nati all'estero sono esclusi dalle macroaree. Il Nord dà circa metà dei giocatori, mentre il Sud e le isole ne danno circa un quarto. Senza un confronto con la popolazione residente, che non è nel dataset, queste quote non misurano uno squilibrio; i dati riguardano tutti gli italiani in campo, non solo i giovani, e non ne indicano le cause. I nomi più noti del Sud sono Donnarumma (Castellammare di Stabia) e Berardi (Cariati).

## Pipeline A1 – quota di minuti U23 per squadra

*Risultato.* In Serie A le squadre che danno più minuti agli U23 italiani sono Torino (13,1%), Sassuolo (12,9%) e Milan (12,7%); in Premier Tottenham arriva al 26,7% ed Everton al 18,6%. Il dato più eloquente sono le squadre che danno spazio ai giovani ma non a quelli del paese: la Roma dà agli U23 il 23,2% dei minuti, ma solo lo 0,7% agli italiani; Udinese e Inter danno il 17,9% e il 12,8% agli U23 e lo 0,0% agli U23 italiani.

| Campionato | Posizione (per minuti agli U23 del paese) | Squadra | Minuti agli U23 | Minuti agli U23 del paese |
|---|---|---|---|---|
| Serie A | 1ª | Torino | 18,5% | 13,1% |
| Serie A | 2ª | Sassuolo | 17,6% | 12,9% |
| Serie A | 3ª | AC Milan | 16,8% | 12,7% |
| Serie A | ultime (a pari quota) | Inter Milan | 12,8% | 0,0% |
| Serie A | ultime (a pari quota) | Napoli | 9,7% | 0,0% |
| Serie A | ultime (a pari quota) | Udinese | 17,9% | 0,0% |
| Premier League | 1ª | Tottenham Hotspur | 31,3% | 26,7% |
| Premier League | 2ª | Everton | 36,1% | 18,6% |
| Premier League | 3ª | Norwich City | 10,0% | 10,0% |
| Premier League | ultime (a pari quota) | AFC Bournemouth | 1,2% | 0,0% |
| Premier League | ultime (a pari quota) | Stoke City | 1,6% | 0,0% |
| Premier League | ultime (a pari quota) | Watford | 5,6% | 0,0% |

## Pipeline A2 – minuti per campionato, gruppo e fascia d'età

*Risultato (portieri esclusi).* Gli U23 hanno il 16,0% dei minuti in Serie A e il 12,2% in Premier, ma gli U23 la cui nazionalità è la stessa del paese in cui giocano sono alla pari (4,7% contro 5,3%; in entrambi i campionati 2 squadre su 20 non danno loro minuti). La quota degli U23 stranieri è invece più alta in Serie A (11,3%) che in Premier (7,0%). Tra i minuti giocati dagli italiani vanno ai giocatori di 29 anni o più (45,8%, di cui 18,6% agli Over 32, contro 29,3% e 8,2% degli inglesi), mentre gli U23 sono l'11,4% contro il 17,5%. Tra gli stranieri i due campionati non differiscono così (29 anni o più: 27,6% in Serie A, 30,6% in Premier). In quella stagione, quindi, i minuti degli italiani erano distribuiti su età più alte di quelli degli inglesi. È una fotografia di un solo anno: non dice se la differenza sia stabile né da che cosa dipenda.

Quota dei minuti di ogni gruppo per fascia d'età (ogni riga somma a 100%, minuti a età ignota trascurabili):

| Campionato | Gruppo | Minuti del gruppo sul campionato | <23 | 23-28 | 29-32 | >32 |
|---|---|---|---|---|---|---|
| Serie A | italiani | 41,3% | 11,4% | 42,8% | 27,1% | 18,6% |
| Serie A | stranieri | 58,7% | 19,2% | 53,1% | 22,5% | 5,1% |
| Premier League | inglesi | 30,0% | 17,5% | 53,2% | 21,1% | 8,2% |
| Premier League | stranieri | 70,0% | 9,9% | 59,5% | 26,6% | 4,0% |

## Pipeline A3 – minutaggio e ingresso in nazionale maggiore documentato dopo il 2015/16

*Cosa misura.* È la stessa coorte di Q2, divisa per minuti effettivi nelle partite in cui il giocatore ha fra 18 e meno di 23 anni. La classificazione distingue:

- `dopo`: voce con presenze positive e inizio almeno dal 1° luglio 2016, senza voci precedenti o senza data;
- `gia_prima`: voce con presenze positive e inizio documentato prima della soglia, escluso il 1° gennaio 2016, che può rappresentare una data nota soltanto all'anno;
- `incerto`: esiste una voce di nazionale, ma date o presenze non consentono di confermare l'ingresso successivo (anche una voce con inizio 1° gennaio 2016 è trattata prudentemente come incerta se non vi sono altre prove anteriori);
- `carriera_assente`: nessuna informazione di carriera disponibile;
- `nessuna_evidenza`: carriera disponibile, ma nessuna voce della propria nazionale maggiore (non prova che il giocatore non abbia mai esordito).

*Risultato.* Gli ingressi successivi documentati coincidono con Q2: 8 italiani su 51 (15,7%) e 9 inglesi su 57 (15,8%). Le fasce devono essere interpretate con cautela poiché i campioni sono piccoli e alcuni giocatori avevano già una voce di nazionale precedente. Il risultato non dimostra un nesso causale tra minutaggio e ingresso in nazionale.

| Minuti idonei nel 2015/16 | Italiani: ingresso successivo documentato | Inglesi: ingresso successivo documentato |
|---|---|---|
| meno di 500 | 4 su 26 (15,4%) | 6 su 38 (15,8%) |
| da 500 a meno di 1.500 | 2 su 17 (11,8%) | 1 su 10 (10,0%) |
| da 1.500 a meno di 2.500 | 1 su 6 (16,7%) | 1 su 2 (50,0%) |
| da 2.500 | 1 su 2 (50,0%) | 1 su 7 (14,3%) |
| **totale** | **8 su 51 (15,7%)** | **9 su 57 (15,8%)** |

| Evidenza Wikidata | Italiani | Inglesi |
|---|---:|---:|
| Ingresso successivo documentato | 8 | 9 |
| Già prima | 2 | 9 |
| Incerto | 3 | 5 |
| Carriera assente | 0 | 0 |
| Nessuna evidenza | 38 | 34 |
| **Totale** | **51** | **57** |

## Pipeline A4 – distanza dei tiri dalla porta, per campionato

*Risultato.* In Serie A gli U23 italiani segnano il 6,6% dei tiri contro l'8,9% dei giocatori di 23 anni o più (il gruppo comprende un tiro di un giocatore di età ignota): circa 2,3 punti percentuali. Segnano 6,5 gol in meno di quanto previsto dagli xG. Non abbiamo svolto un test statistico su queste differenze, e i tiri di uno stesso giocatore non sono osservazioni indipendenti: i dati non permettono di dire se siano significative. Gli U23 stranieri in Serie A segnano l'8,1% e superano gli xG. Le differenze non si possono attribuire a una minore preparazione dei giovani italiani: può pesare, ad esempio, un effetto di selezione (stranieri già scelti fra i migliori, giocatori più esperti rimasti ad alto livello). In Premier League gli U23 inglesi (10,3%) sono in linea con gli altri gruppi.

Tiri esclusi i rigori, totali per gruppo:

| Campionato | Gruppo | Tiri | Gol | Gol su tiri | xG | Gol − xG |
|---|---|---|---|---|---|---|
| Serie A | U23 italiani | 512 | 34 | 6,6% | 40,5 | −6,5 |
| Serie A | U23 stranieri | 1.287 | 104 | 8,1% | 97,9 | +6,1 |
| Serie A | 23 anni o più / età ignota | 8.078 | 720 | 8,9% | 687,6 | +32,4 |
| Premier League | U23 inglesi | 697 | 72 | 10,3% | 62,5 | +9,5 |
| Premier League | U23 stranieri | 766 | 81 | 10,6% | 79,5 | +1,5 |
| Premier League | 23 anni o più / età ignota | 8.353 | 760 | 9,1% | 758,1 | +1,9 |

## Pipeline A5 – periodi in panchina

*Risultato.* In 16 squadre con più allenatori il cambio non sposta in modo sistematico i minuti agli U23 del paese: chi dava poco spazio continua a darne poco (Udinese 0,0% con entrambi gli allenatori, Roma e Sampdoria sotto l'1%). Le variazioni maggiori sono poche e vanno nei due sensi (Verona da 5,1% a 11,2% con Delneri, Bologna da 9,7% a 2,1% con Donadoni). Il dato è compatibile con un peso del club maggiore di quello dell'allenatore, ma non lo dimostra: la stagione è una sola, alcuni periodi durano una partita e rosa, infortuni e calendario non sono considerati.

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

## Pipeline A6 – tentativi di ricezione per 90' vicino al dischetto

*Cosa misura.* Tutti gli eventi `Ball Receipt*` che rispettano i filtri, anche quelli `Incomplete`: conta i tentativi di ricezione registrati vicino al dischetto da giocatori in ruoli offensivi, anche quando il pallone poi non arriva. I movimenti senza palla non sono nei dati.

*Risultato.* Gli U23 del paese registrano meno tentativi di ricezione per 90' degli U23 stranieri in entrambi i campionati. Tasso aggregato (mediana dei tassi individuali, calcolata con il metodo `approximate` di `$median`): Serie A 4,48 (2,80) contro 4,77 (4,03), Premier 3,78 (2,03) contro 5,37 (3,23). Campioni piccoli: 5, 19, 12 e 12 giocatori. Approssimazione: se in una partita il giocatore ha più ruoli, i minuti sono divisi in parti uguali (un calciatore che gioca in difesa ha meno probabilità di segnare rispetto a chi gioca in attacco).

| Campionato | Gruppo | Giocatori | Ricezioni per 90' (aggregato) | Ricezioni per 90' (mediana) |
|---|---|---|---|---|
| Serie A | U23 italiani | 5 | 4,48 | 2,80 |
| Serie A | U23 stranieri | 19 | 4,77 | 4,03 |
| Premier League | U23 inglesi | 12 | 3,78 | 2,03 |
| Premier League | U23 stranieri | 12 | 5,37 | 3,23 |
