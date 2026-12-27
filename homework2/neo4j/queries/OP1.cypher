// OP1 - Scheda partita: allenatori effettivi della gara, non inferiti dai periodi.
MATCH (p:Partita {id: 3754078})<-[d:DISPUTA]-(c:Club)
MATCH (g:Giocatore)-[r:HA_GIOCATO {team_id: d.team_id}]->(p)
WITH p, d, g, r ORDER BY g.id
RETURN toString(p.data) AS data, d.squadra AS squadra, d.team_id AS team_id,
       d.casa AS casa, d.gol AS gol,
       [i IN range(0, size(d.allenatori_id) - 1) |
        {id: d.allenatori_id[i], nome: d.allenatori_nomi[i]}] AS allenatori,
       collect({id: g.id, nome: r.nome, titolare: r.titolare, minuti: r.minuti}) AS formazione
ORDER BY casa DESC;
