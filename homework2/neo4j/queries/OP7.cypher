// OP7 - Dai e vai: il giovane avvia l'azione e va a concluderla
MATCH (g:Giocatore)-[h:HA_GIOCATO]->(p:Partita)
WHERE h.eta < 23 AND h.minuti > 0
  AND ((p.campionato = 'Serie A' AND h.nazionalita = 'Italy')
    OR (p.campionato = 'Premier League' AND h.nazionalita = 'England'))
WITH DISTINCT g, p.campionato AS campionato
MATCH (g)-[:TIRA]->(t:Tiro)
WITH campionato, g, t,
     EXISTS { (g)-[:ESEGUE]->(:Passaggio)-[:PORTA_A*2..]->(t) } AS dai_e_vai
WITH campionato, g, count(t) AS tiri,
     sum(CASE WHEN dai_e_vai THEN 1 ELSE 0 END) AS volte
ORDER BY volte DESC, g.nome
RETURN campionato, sum(tiri) AS tiri, sum(volte) AS dai_e_vai,
       round(100.0 * sum(volte) / sum(tiri), 1) AS quota,
       collect({nome: coalesce(g.soprannome, g.nome), volte: volte})[..3] AS primi
ORDER BY campionato DESC;
