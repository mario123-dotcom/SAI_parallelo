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
MATCH ()-[r:HA_GIOCATO]->() WHERE NOT coalesce(r.minuti >= 0 AND r.minuti <= 130 AND r.titolare IN [true, false]
  AND r.team_id > 0 AND r.nazionalita <> '', false)
WITH count(*) AS violazioni RETURN 'HA_GIOCATO: minuti 0-130, titolare booleano, squadra, nazionalita' AS controllo, violazioni
UNION ALL
MATCH ()-[r:HA_GIOCATO]->() WHERE r.eta IS NOT NULL AND NOT coalesce(r.eta >= 14 AND r.eta <= 50, false)
WITH count(*) AS violazioni RETURN 'HA_GIOCATO: eta tra 14 e 50, se conosciuta' AS controllo, violazioni
UNION ALL
MATCH (g:Giocatore)-[r:HA_GIOCATO]->(p:Partita) WITH g, p, count(r) AS n WHERE n > 1
WITH count(*) AS violazioni RETURN 'HA_GIOCATO: una sola presenza per giocatore e partita' AS controllo, violazioni
UNION ALL
MATCH (p:Partita) WITH COUNT { (p)<-[:HA_GIOCATO]-() } AS n WHERE n < 22 OR n > 60
WITH count(*) AS violazioni RETURN 'Partita: formazione da 22 a 60 giocatori' AS controllo, violazioni
UNION ALL
MATCH (p:Partita) WHERE COUNT { (p)<-[:DISPUTA {casa: true}]-() } <> 1 OR COUNT { (p)<-[:DISPUTA {casa: false}]-() } <> 1
WITH count(*) AS violazioni RETURN 'Partita: una squadra in casa e una in trasferta' AS controllo, violazioni
UNION ALL
MATCH ()-[r:DISPUTA]->() WHERE NOT coalesce(r.gol >= 0 AND r.team_id > 0 AND r.squadra <> ''
  AND size(r.allenatori_id) = size(r.allenatori_nomi), false)
WITH count(*) AS violazioni RETURN 'DISPUTA: gol, squadra, allenatori' AS controllo, violazioni
UNION ALL
MATCH ()-[r:GIOCA_PER]->() WHERE NOT coalesce(r.minuti >= 0 AND r.presenze >= 0, false)
WITH count(*) AS violazioni RETURN 'GIOCA_PER: minuti e presenze non negativi' AS controllo, violazioni
UNION ALL
MATCH (g:Giocatore)-[r:ALLENATO_DA]->(a:Allenatore) WITH g, a, count(r) AS n WHERE n > 1
WITH count(*) AS violazioni RETURN 'ALLENATO_DA: una sola per giocatore e allenatore' AS controllo, violazioni
UNION ALL
MATCH (t:Tiro) WHERE NOT coalesce(t.id <> '' AND t.xg >= 0 AND t.xg <= 1 AND t.gol IN [true, false], false)
WITH count(*) AS violazioni RETURN 'Tiro: id, xG tra 0 e 1, gol booleano' AS controllo, violazioni
UNION ALL
MATCH (t:Tiro) WHERE COUNT { (t)<-[:TIRA]-() } <> 1
WITH count(*) AS violazioni RETURN 'Tiro: un solo tiratore' AS controllo, violazioni
UNION ALL
MATCH (p:Passaggio) WHERE COUNT { (p)<-[:ESEGUE]-() } <> 1 OR NOT EXISTS { (p)-[:PORTA_A]->() }
WITH count(*) AS violazioni RETURN 'Passaggio: un solo autore e almeno un PORTA_A in uscita' AS controllo, violazioni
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
WITH count(*) AS violazioni RETURN 'CARRIERA e CONVOCATO: flag booleani, presenze e gol non negativi' AS controllo, violazioni;
