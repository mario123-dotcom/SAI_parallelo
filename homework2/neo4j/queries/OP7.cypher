// OP7 - Catena di passaggi piu' corta tra due giocatori (shortestPath)
MATCH (a:Giocatore {nome: 'Domenico Berardi'}), (b:Giocatore {nome: 'Harry Kane'})
MATCH cammino = shortestPath((a)-[:PASSA_A*..15]->(b))
RETURN length(cammino) AS passaggi, [n IN nodes(cammino) | n.nome] AS catena, [n IN nodes(cammino) | n.id] AS ids;
