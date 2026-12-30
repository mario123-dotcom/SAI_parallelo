// OP5 - Corregge i minuti di Domenico Berardi (id 7131) in Sassuolo-Napoli del 23/08/2015 (partita 3878546)
// e ricalcola i suoi totali. E' una scrittura: chi la modifica si cerca per id.
// MATCH e SET, non MERGE: con un id sbagliato non si crea nulla.
// Vale per chi e' sceso in campo: finche' i minuti restano maggiori di 0, presenze e allenatori non cambiano.
// Nel Browser, prima di lanciarla: :param minuti => 62.4   (il valore originale e' 61.4)
// La squadra in una partita e' quella con lo stesso valore di casa.
MATCH (g:Giocatore {id: 7131})-[r:IN_LISTA]->(p:Partita {id: 3878546})
MATCH (p)<-[d:DISPUTA]-(squadra:Club) WHERE d.casa = r.casa
SET r.minuti = $minuti
WITH g, r, squadra
MATCH (g)-[t:IN_LISTA]->(:Partita)<-[d:DISPUTA]-(s:Club) WHERE d.casa = t.casa
WITH g, r, squadra, round(sum(t.minuti), 1) AS totale,
     round(sum(CASE WHEN s = squadra THEN t.minuti ELSE 0.0 END), 1) AS in_squadra
MATCH (g)-[c:GIOCA_PER]->(squadra)
SET g.minuti = totale, c.minuti = in_squadra
RETURN g.nome AS giocatore, r.minuti AS minuti, g.minuti AS totale, c.minuti AS in_squadra;
