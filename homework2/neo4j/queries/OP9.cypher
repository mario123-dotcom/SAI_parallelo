// OP9 - Ricongiungimenti: coppie non orientate, identificate dagli ID.
// Compagni distinti: ciascun ex compagno ritrovato, anche quando entrambi sono giovani.
MATCH (g:Giocatore)-[h:HA_GIOCATO]->(:Partita {campionato: 'Serie A', stagione: '2015/2016'})
WHERE h.nazionalita = 'Italy' AND h.eta >= 18 AND h.eta < 23 AND h.minuti > 0
WITH DISTINCT g
MATCH (g)-[s1:GIOCA_PER]->(vecchio:Club {campionato: 'Serie A'})<-[s2:GIOCA_PER]-(compagno:Giocatore)
WHERE s1.minuti > 0 AND s2.minuti > 0 AND g <> compagno
MATCH (compagno)-[c2:CARRIERA]->(nuovo:Club)<-[c1:CARRIERA]-(g)
WHERE nuovo <> vecchio AND NOT c1.giovanile AND NOT c2.giovanile AND c1.presenze > 0 AND c2.presenze > 0
  AND c1.inizio >= date('2016-07-01') AND c2.inizio >= date('2016-07-01')
  AND c1.inizio < coalesce(c2.fine, date('9999-12-31'))
  AND c2.inizio < coalesce(c1.fine, date('9999-12-31'))
WITH vecchio, nuovo, count(DISTINCT compagno) AS compagni,
     collect(DISTINCT CASE WHEN g.id < compagno.id
       THEN {ids: [g.id, compagno.id], nomi: [g.nome, compagno.nome]}
       ELSE {ids: [compagno.id, g.id], nomi: [compagno.nome, g.nome]} END) AS coppie
RETURN vecchio.nome AS da, vecchio.qid AS da_qid, nuovo.nome AS a, nuovo.qid AS a_qid,
       compagni, coppie, size(coppie) AS numero
ORDER BY numero DESC, da_qid, a_qid
LIMIT 10;
