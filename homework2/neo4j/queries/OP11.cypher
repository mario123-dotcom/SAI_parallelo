// OP11 - Chi gioca piu' dei giovani: compagni di squadra con piu' minuti
MATCH (g:Giocatore)-[io:GIOCA_PER]->(c:Club)<-[lui:GIOCA_PER]-(compagno:Giocatore)
WHERE g.nascita >= date('1993-01-01') AND io.minuti > 0 AND lui.minuti > io.minuti
  AND g.nazionalita = CASE c.campionato WHEN 'Serie A' THEN 'Italy' ELSE 'England' END
WITH DISTINCT c.campionato AS campionato, g.nazionalita AS paese, compagno
RETURN campionato, count(*) AS davanti,
       round(100.0 * sum(CASE WHEN compagno.nazionalita <> paese THEN 1 ELSE 0 END) / count(*), 1) AS stranieri,
       round(100.0 * sum(CASE WHEN compagno.nazionalita = paese AND compagno.nascita < date('1987-01-01')
                         THEN 1 ELSE 0 END) / count(*), 1) AS veterani_del_paese
ORDER BY campionato DESC;
