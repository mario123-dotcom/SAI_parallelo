// OP11 - Quali giovani italiani giocano nelle zone di Berardi e di Kane
// Ricerca per nome: nel dataset non ci sono omonimi; se ce ne fossero, servirebbe l'id.
MATCH (g:Giocatore)-[h:HA_GIOCATO]->(:Partita {campionato: 'Serie A'})
WHERE h.nazionalita = 'Italy' AND h.eta < 23 AND h.minuti > 0 AND g.minuti >= 900
WITH DISTINCT g
MATCH (g)-[t2:TOCCA]->(:Zona)<-[t1:TOCCA]-(x:Giocatore)
WHERE x.nome IN ['Domenico Berardi', 'Harry Kane'] AND x <> g
WITH x, g, sum(t2.azioni) AS azioni,
     sum(CASE WHEN t1.quota < t2.quota THEN t1.quota ELSE t2.quota END) AS somiglianza
WHERE azioni >= 100   // esclude i portieri: in attacco toccano pochissimi palloni
WITH x, g, somiglianza ORDER BY somiglianza DESC, g.nome
RETURN x.nome AS giocatore,
       collect({nome: coalesce(g.soprannome, g.nome), somiglianza: round(somiglianza, 1)})[..5] AS simili
ORDER BY giocatore;
