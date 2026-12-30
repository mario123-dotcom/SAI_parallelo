// OP1 - Scheda partita: allenatori effettivi della gara, non inferiti dai periodi.
// Squadra, giocatori e allenatori dello stesso lato hanno lo stesso valore di casa.
MATCH (p:Partita {id: 3754078})<-[d:DISPUTA]-(c:Club)
MATCH (g:Giocatore)-[r:IN_LISTA]->(p) WHERE r.casa = d.casa
WITH p, d, c, g, r ORDER BY g.id
WITH p, d, c, collect({id: g.id, nome: g.nome, titolare: r.titolare, minuti: r.minuti}) AS formazione
RETURN toString(p.data) AS data, c.nome AS squadra, c.team_id AS team_id,
       d.casa AS casa, d.gol AS gol,
       [(a:Allenatore)-[x:GUIDA]->(p) WHERE x.casa = d.casa | {id: a.id, nome: a.nome}] AS allenatori, formazione
ORDER BY casa DESC;
