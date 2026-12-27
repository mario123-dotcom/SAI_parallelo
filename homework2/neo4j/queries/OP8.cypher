// OP8 - Catena di carriera piu' corta tra Berardi e Kane, gli stessi due Under 23 di OP7: li uniscono i club
// in cui hanno giocato, su tutta la carriera e non solo nel 2015/16.
// Contano solo le voci con almeno una presenza. Essere passati dallo stesso club non vuol dire averci giocato insieme.
MATCH (a:Giocatore {nome: 'Domenico Berardi'}), (b:Giocatore {nome: 'Harry Kane'})
MATCH cammino = shortestPath((a)-[:CARRIERA*..12]-(b))
WHERE all(r IN relationships(cammino) WHERE r.presenze > 0)
RETURN length(cammino) / 2 AS club_intermedi, [n IN nodes(cammino) | n.nome] AS catena, [n IN nodes(cammino) | CASE WHEN n:Giocatore THEN n.id ELSE n.qid END] AS ids;
