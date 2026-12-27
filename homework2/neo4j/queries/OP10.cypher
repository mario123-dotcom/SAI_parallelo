// OP10 - "Chi e' passato da X e' passato anche da Y": giocatori italiani, a partire dall'Atalanta
MATCH (x:Club {qid: 'Q1886'})<-[c1:CARRIERA]-(g:Giocatore)-[c2:CARRIERA]->(y:Club)
WHERE g.nazionalita = 'Italy'
  AND y <> x AND NOT c1.giovanile AND NOT c2.giovanile AND c1.presenze > 0 AND c2.presenze > 0
WITH y, count(DISTINCT g) AS giocatori
RETURN y.qid AS qid, y.nome AS club, giocatori
ORDER BY giocatori DESC, qid
LIMIT 10;
