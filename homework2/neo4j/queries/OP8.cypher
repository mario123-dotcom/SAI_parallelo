// OP8 - Quanti allenatori separano Berardi e Kane, due Under 23 del 2015/16.
// Due giocatori sono vicini se lo stesso allenatore li ha guidati entrambi: nel 2015/16 in campo, negli altri anni in rosa.
// Prima istruzione: una catena piu' corta. E' quella che si misura.
MATCH (a:Giocatore {nome: 'Domenico Berardi'}), (b:Giocatore {nome: 'Harry Kane'})
MATCH cammino = shortestPath((a)-[:ALLENATO_DA*..10]-(b))
RETURN length(cammino) / 2 AS allenatori, [n IN nodes(cammino) | n.nome] AS catena, [n IN nodes(cammino) | n.id] AS ids;
// Seconda istruzione: tutte le catene piu' corte
MATCH (a:Giocatore {nome: 'Domenico Berardi'}), (b:Giocatore {nome: 'Harry Kane'})
MATCH cammino = allShortestPaths((a)-[:ALLENATO_DA*..10]-(b))
RETURN length(cammino) / 2 AS allenatori, [n IN nodes(cammino) | n.nome] AS catena, [n IN nodes(cammino) | n.id] AS ids
ORDER BY catena;
