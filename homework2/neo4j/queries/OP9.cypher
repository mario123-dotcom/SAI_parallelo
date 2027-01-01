// OP9 - Da quali club si arriva in nazionale (esordio prima di luglio 2016), e quali giovani ci giocano
MATCH (n:Nazionale {qid: 'Q676899'})<-[v:CONVOCATO]-(p:Giocatore {nazionalita: 'Italy'})
WITH n, p, min(v.inizio) AS esordio
WHERE esordio < date('2016-07-01')
MATCH (p)-[c:CARRIERA]->(club:Club {campionato: 'Serie A'})
WHERE c.inizio < esordio AND c.presenze > 0 AND NOT c.giovanile
WITH n, club, count(DISTINCT p) AS arrivati
OPTIONAL MATCH (club)<-[io:GIOCA_PER]-(g:Giocatore {nazionalita: 'Italy'})
WHERE io.minuti > 0
  // Chi è nato prima era già Over 23 a inizio stagione (8 agosto 2015)
  AND g.nascita > date('1992-08-08')
  AND EXISTS { (g)-[h:IN_LISTA]->(:Partita) WHERE h.eta < 23 AND h.minuti > 0 }
  AND NOT EXISTS { (g)-[x:CONVOCATO]->(n) WHERE x.inizio < date('2016-07-01') }
WITH club, arrivati, g, io
ORDER BY io.minuti DESC, g.nome
RETURN club.nome AS club, arrivati,
       collect(CASE WHEN g IS NULL THEN null
               ELSE {nome: coalesce(g.soprannome, g.nome), minuti: io.minuti} END) AS giovani
ORDER BY arrivati DESC, club;
