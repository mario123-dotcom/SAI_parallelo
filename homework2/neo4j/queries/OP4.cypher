// OP4 - Gli Under 23 che ricevono piu' palloni in area di rigore.
// Dai palloni ricevuti in area a chi li riceve, e da li' alla presenza, che dice quanti anni aveva quel giorno.
MATCH (e:Evento {tipo: 'Ball Receipt*'})
WHERE point.withinBBox(e.posizione, point({x: 102, y: 18}), point({x: 120, y: 62}))
MATCH (g:Giocatore)-[:ESEGUE]->(e)-[:IN_PARTITA]->(:Partita)<-[l:IN_LISTA]-(g)
WHERE l.eta < 23
RETURN g.nome AS giocatore, count(e) AS palloni
ORDER BY palloni DESC, giocatore LIMIT 5;
