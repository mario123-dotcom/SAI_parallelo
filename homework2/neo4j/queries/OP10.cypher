// OP10 - Dove toccano palla Kane e Berardi, e da quali zone creano pericolo
// Ricerca per nome: nel dataset non ci sono omonimi; se ce ne fossero, servirebbe l'id.
MATCH (g:Giocatore)-[t:TOCCA]->(z:Zona)
WHERE g.nome IN ['Domenico Berardi', 'Harry Kane']
RETURN g.nome AS giocatore, z.nome AS zona, t.azioni AS azioni, round(t.quota, 1) AS quota,
       round(t.xg_tiri, 2) AS xg_tiri, round(t.xg_creato, 2) AS xg_creato
ORDER BY giocatore, t.xg_tiri + t.xg_creato DESC;
