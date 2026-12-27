// OP7 - Catena di passaggi piu' corta tra Berardi e Kane, due Under 23 del 2015/16: nella Q3 dell'homework 1
// Kane e' il primo per azioni decisive, Berardi il primo italiano.
// Non hanno mai giocato insieme: ogni passaggio e' tra compagni e chi cambia squadra fa da ponte.
// I passaggi sono di partite diverse, senza ordine temporale: non e' un'azione di gioco.
MATCH (a:Giocatore {nome: 'Domenico Berardi'}), (b:Giocatore {nome: 'Harry Kane'})
MATCH cammino = shortestPath((a)-[:PASSA_A*..15]->(b))
RETURN length(cammino) AS passaggi, [n IN nodes(cammino) | n.nome] AS catena, [n IN nodes(cammino) | n.id] AS ids;
