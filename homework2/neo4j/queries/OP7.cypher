// OP7 - Dai e vai: il giovane avvia l'azione e va a concluderla
// Prima l'elenco dei giovani, poi i loro tiri: cosi' Neo4j parte dai 19.905 tiri e non dai circa 150.000 eventi dei giovani.
// Il campionato si ricava dalla nazionalita': il primo filtro prende solo italiani in Serie A e inglesi in Premier League.
MATCH (g:Giocatore)-[h:IN_LISTA]->(p:Partita)
WHERE h.eta < 23 AND h.minuti > 0
  AND ((p.campionato = 'Serie A' AND h.nazionalita = 'Italy')
    OR (p.campionato = 'Premier League' AND h.nazionalita = 'England'))
WITH collect(DISTINCT g) AS giovani
MATCH (t:Tiro)<-[:ESEGUE]-(g:Giocatore)
WHERE g IN giovani AND NOT t.rigore
WITH g, t, EXISTS { (g)-[:ESEGUE]->(:Passaggio)-[:PORTA_A*2..]->(t) } AS dai_e_vai
WITH g, count(t) AS tiri, count(CASE WHEN dai_e_vai THEN 1 END) AS volte
ORDER BY volte DESC, g.nome
RETURN CASE g.nazionalita WHEN 'Italy' THEN 'Serie A' ELSE 'Premier League' END AS campionato,
       sum(tiri) AS tiri, sum(volte) AS dai_e_vai,
       round(100.0 * sum(volte) / sum(tiri), 1) AS quota,
       collect({nome: coalesce(g.soprannome, g.nome), volte: volte})[..3] AS primi
ORDER BY campionato DESC;
