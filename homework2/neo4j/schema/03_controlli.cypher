// Controlli che in MongoDB faceva $jsonSchema (campi obbligatori, tipi, intervalli). Neo4j Community garantisce solo
// l'unicita', e un valore assente rende null il confronto: con NOT coalesce(condizione, false) anche i valori
// mancanti o di tipo sbagliato contano come violazioni. Ogni riga deve avere violazioni = 0.
MATCH (g:Giocatore) WHERE NOT coalesce(g.id > 0 AND g.nome <> '' AND g.nazionalita <> '' AND g.minuti >= 0, false)
WITH count(*) AS violazioni RETURN 'Giocatore: id, nome, nazionalita, minuti >= 0' AS controllo, violazioni
UNION ALL
MATCH (p:Partita) WHERE NOT coalesce(p.id > 0 AND p.data >= date('2015-07-01') AND p.data < date('2016-07-01')
  AND p.stagione = '2015/2016' AND p.campionato IN ['Serie A', 'Premier League'], false)
WITH count(*) AS violazioni RETURN 'Partita: id, data nella stagione, campionato ammesso' AS controllo, violazioni
UNION ALL
MATCH (n) WHERE (n:Club OR n:Nazionale) AND NOT coalesce(n.qid STARTS WITH 'Q' AND n.nome <> '', false)
WITH count(*) AS violazioni RETURN 'Club e Nazionale: qid e nome' AS controllo, violazioni
UNION ALL
MATCH (a:Allenatore) WHERE NOT coalesce(a.id > 0 AND a.nome <> '', false)
WITH count(*) AS violazioni RETURN 'Allenatore: id e nome' AS controllo, violazioni
UNION ALL
MATCH ()-[r:IN_LISTA]->() WHERE NOT coalesce(r.minuti >= 0 AND r.minuti <= 130 AND r.titolare IN [true, false]
  AND r.casa IN [true, false] AND r.nazionalita <> '', false)
WITH count(*) AS violazioni RETURN 'IN_LISTA: minuti 0-130, titolare e casa booleani, nazionalita' AS controllo, violazioni
UNION ALL
MATCH ()-[r:IN_LISTA]->() WHERE r.eta IS NOT NULL AND NOT coalesce(r.eta >= 14 AND r.eta <= 50, false)
WITH count(*) AS violazioni RETURN 'IN_LISTA: eta tra 14 e 50, se conosciuta' AS controllo, violazioni
UNION ALL
MATCH (g:Giocatore)-[r:IN_LISTA]->(p:Partita) WITH g, p, count(r) AS n WHERE n > 1
WITH count(*) AS violazioni RETURN 'IN_LISTA: una sola presenza per giocatore e partita' AS controllo, violazioni
UNION ALL
MATCH (p:Partita) WITH COUNT { (p)<-[:IN_LISTA]-() } AS n WHERE n < 22 OR n > 60
WITH count(*) AS violazioni RETURN 'Partita: formazione da 22 a 60 giocatori' AS controllo, violazioni
UNION ALL
MATCH (p:Partita) WHERE COUNT { (p)<-[:DISPUTA {casa: true}]-() } <> 1 OR COUNT { (p)<-[:DISPUTA {casa: false}]-() } <> 1
WITH count(*) AS violazioni RETURN 'Partita: una squadra in casa e una in trasferta' AS controllo, violazioni
UNION ALL
MATCH ()-[r:DISPUTA]->() WHERE NOT coalesce(r.gol >= 0, false)
WITH count(*) AS violazioni RETURN 'DISPUTA: gol non negativi' AS controllo, violazioni
UNION ALL
// Palermo-Udinese (3879700): StatsBomb non indica l'allenatore del Palermo
MATCH (p:Partita) WHERE p.id <> 3879700
  AND (NOT EXISTS { (p)<-[:GUIDA {casa: true}]-() } OR NOT EXISTS { (p)<-[:GUIDA {casa: false}]-() })
WITH count(*) AS violazioni RETURN 'Partita: almeno un allenatore per squadra' AS controllo, violazioni
UNION ALL
MATCH ()-[r:HA_ALLENATO]->() WHERE NOT coalesce(r.fonte IN ['Wikidata', 'StatsBomb', 'Wikidata e StatsBomb']
  AND (r.partite IS NOT NULL) = (r.fonte <> 'Wikidata'), false) OR r.dal > r.al
WITH count(*) AS violazioni RETURN 'HA_ALLENATO: fonte, partite solo da StatsBomb, date in ordine' AS controllo, violazioni
UNION ALL
MATCH ()-[r:GIOCA_PER]->() WHERE NOT coalesce(r.minuti >= 0 AND r.presenze >= 0, false)
WITH count(*) AS violazioni RETURN 'GIOCA_PER: minuti e presenze non negativi' AS controllo, violazioni
UNION ALL
MATCH (g:Giocatore)-[r:ALLENATO_DA]->(a:Allenatore) WITH g, a, count(r) AS n WHERE n > 1
WITH count(*) AS violazioni RETURN 'ALLENATO_DA: una sola per giocatore e allenatore' AS controllo, violazioni
UNION ALL
MATCH (t:Tiro) WHERE NOT coalesce(t.xg >= 0 AND t.xg <= 1 AND t.gol IN [true, false] AND t.rigore IN [true, false], false)
WITH count(*) AS violazioni RETURN 'Tiro: xG tra 0 e 1, gol e rigore booleani' AS controllo, violazioni
UNION ALL
MATCH (e:Evento) WHERE NOT coalesce(e.id <> '' AND e.tipo <> '' AND e.indice > 0 AND e.minuto >= 0, false)
WITH count(*) AS violazioni RETURN 'Evento: id, tipo, indice, minuto' AS controllo, violazioni
UNION ALL
MATCH (e:Evento) WHERE COUNT { (e)-[:IN_PARTITA]->() } <> 1 OR COUNT { (e)<-[:ESEGUE]-() } > 1
WITH count(*) AS violazioni RETURN 'Evento: una partita e al massimo un autore' AS controllo, violazioni
UNION ALL
MATCH (e:Tiro|Passaggio) WHERE COUNT { (e)<-[:ESEGUE]-() } <> 1
WITH count(*) AS violazioni RETURN 'Tiro e Passaggio: un solo autore' AS controllo, violazioni
UNION ALL
MATCH (a)-[:COLLEGATO_A]->(b) WHERE a = b
WITH count(*) AS violazioni RETURN 'COLLEGATO_A: mai verso se stesso' AS controllo, violazioni
UNION ALL
MATCH (a)-[:PORTA_A]->(b) WHERE NOT a:Passaggio OR NOT b:Tiro|Passaggio
WITH count(*) AS violazioni RETURN 'PORTA_A: da un passaggio a un passaggio o a un tiro' AS controllo, violazioni
UNION ALL
MATCH ()-[r:TOCCA]->() WHERE NOT coalesce(r.azioni >= 0 AND r.quota >= 0 AND r.xg_tiri >= 0 AND r.xg_creato >= 0, false)
WITH count(*) AS violazioni RETURN 'TOCCA: azioni, quota e xG non negativi' AS controllo, violazioni
UNION ALL
MATCH (g:Giocatore)-[r:TOCCA]->() WITH g, sum(r.quota) AS totale WHERE NOT coalesce(abs(totale - 100) <= 0.01, false)
WITH count(*) AS violazioni RETURN 'TOCCA: quote che sommano a 100 per giocatore' AS controllo, violazioni
UNION ALL
MATCH (z:Zona) WITH count(z) AS zone
RETURN 'Zona: esattamente cinque' AS controllo, CASE WHEN zone = 5 THEN 0 ELSE 1 END AS violazioni
UNION ALL
MATCH ()-[r:CARRIERA|CONVOCATO]->() WHERE NOT coalesce(r.giovanile IN [true, false] AND r.prestito IN [true, false]
  AND coalesce(r.presenze, 0) >= 0 AND coalesce(r.gol, 0) >= 0, false)
WITH count(*) AS violazioni RETURN 'CARRIERA e CONVOCATO: flag booleani, presenze e gol non negativi' AS controllo, violazioni
// Da qui le relazioni calcolate e i totali: si ricalcolano dal resto del grafo e devono coincidere.
UNION ALL
MATCH (g:Giocatore) OPTIONAL MATCH (g)-[r:IN_LISTA]->() WITH g, sum(r.minuti) AS minuti
WHERE NOT coalesce(abs(g.minuti - minuti) <= 0.06, false)
WITH count(*) AS violazioni RETURN 'Giocatore: minuti uguali alla somma delle presenze' AS controllo, violazioni
UNION ALL
MATCH (g:Giocatore)-[r:IN_LISTA]->(:Partita)<-[d:DISPUTA]-(c:Club) WHERE d.casa = r.casa
WITH g, c, sum(r.minuti) AS minuti, sum(CASE WHEN r.minuti > 0 THEN 1 ELSE 0 END) AS presenze
OPTIONAL MATCH (g)-[x:GIOCA_PER]->(c)
WITH x, minuti, presenze WHERE NOT coalesce(abs(x.minuti - minuti) <= 0.06 AND x.presenze = presenze, false)
WITH count(*) AS violazioni RETURN 'GIOCA_PER: minuti e presenze uguali alla somma delle partite' AS controllo, violazioni
UNION ALL
MATCH (a:Allenatore)-[x:GUIDA]->(:Partita)<-[d:DISPUTA]-(c:Club) WHERE d.casa = x.casa
WITH a, c, count(*) AS guidate
OPTIONAL MATCH (a)-[h:HA_ALLENATO]->(c)
WITH a, c, guidate, sum(h.partite) AS partite WHERE partite <> guidate
WITH count(*) AS violazioni RETURN 'HA_ALLENATO: partite uguali a quelle guidate' AS controllo, violazioni
UNION ALL
MATCH (g:Giocatore)-[r:IN_LISTA]->(:Partita)<-[x:GUIDA]-(a:Allenatore) WHERE r.casa = x.casa AND r.minuti > 0
WITH DISTINCT g, a WHERE NOT EXISTS { (g)-[:ALLENATO_DA]->(a) }
WITH count(*) AS violazioni RETURN 'ALLENATO_DA: presente per chi ha giocato con quell allenatore' AS controllo, violazioni
UNION ALL
MATCH (g:Giocatore) OPTIONAL MATCH (g)-[r:TOCCA]->(:Zona) WITH g, sum(r.xg_tiri) AS xg
OPTIONAL MATCH (g)-[:ESEGUE]->(t:Tiro) WHERE NOT t.rigore AND t.posizione.x >= 60
WITH g, xg, sum(t.xg) AS dai_tiri WHERE NOT coalesce(abs(xg - dai_tiri) <= 0.001, false)
WITH count(*) AS violazioni RETURN 'TOCCA: xG uguale alla somma dei tiri del giocatore' AS controllo, violazioni
UNION ALL
// Bournemouth-Manchester United (3754162): il gol di Stanislas e' tra gli eventi rifiutati dal validatore dell'homework 1
MATCH (c:Club)-[d:DISPUTA]->(p:Partita) WHERE p.id <> 3754162
WITH d, p, COUNT { (p)<-[l:IN_LISTA]-(g:Giocatore)-[:ESEGUE]->(t:Tiro)-[:IN_PARTITA]->(p) WHERE l.casa = d.casa AND t.gol } AS gol,
     COUNT { (p)<-[l:IN_LISTA]-(g:Giocatore)-[:ESEGUE]->(a:Evento {tipo: 'Own Goal Against'})-[:IN_PARTITA]->(p) WHERE l.casa <> d.casa } AS autogol
WHERE d.gol <> gol + autogol
WITH count(*) AS violazioni RETURN 'DISPUTA: gol uguali a tiri segnati piu autogol avversari' AS controllo, violazioni;
