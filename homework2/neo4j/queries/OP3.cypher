// OP3 - Pipeline A3 dell'homework 1: minuti dei giovani (18-22 anni) e ingresso in nazionale dopo il 2015/16
MATCH (g:Giocatore)-[h:HA_GIOCATO]->(p:Partita)
WHERE h.nazionalita IN ['Italy', 'England'] AND p.stagione = "2015/2016" AND h.eta >= 18 AND h.eta < 23 AND h.minuti > 0
  AND ((h.nazionalita = 'Italy' AND p.campionato = 'Serie A')
    OR (h.nazionalita = 'England' AND p.campionato = 'Premier League'))
WITH g, h.nazionalita AS nazionalita, sum(h.minuti) AS minuti
OPTIONAL MATCH (g)-[v:CONVOCATO]->(n:Nazionale)
WHERE n.qid = CASE nazionalita WHEN 'Italy' THEN 'Q676899' ELSE 'Q47762' END
WITH g, nazionalita, minuti, collect(v) AS voci
WITH g, nazionalita, minuti, voci,
     [v IN voci WHERE v.presenze > 0 AND v.inizio >= date('2016-07-01')] AS dopo,
     [v IN voci WHERE v.presenze > 0 AND v.inizio < date('2016-07-01') AND v.inizio <> date('2016-01-01')] AS prima,
     [v IN voci WHERE v.inizio IS NULL OR v.inizio < date('2016-07-01')] AS dubbie
WITH nazionalita,
     CASE WHEN minuti < 500 THEN '1) meno di 500' WHEN minuti < 1500 THEN '2) 500-1500'
          WHEN minuti < 2500 THEN '3) 1500-2500' ELSE '4) da 2500' END AS fascia,
     CASE WHEN size(prima) > 0 THEN 'gia_prima'
          WHEN size(dopo) > 0 AND size(dubbie) = 0 THEN 'dopo'
          WHEN size(voci) > 0 THEN 'incerto'
          WHEN NOT EXISTS { (g)-[:CARRIERA|CONVOCATO]->() } THEN 'carriera_assente'
          ELSE 'nessuna_evidenza' END AS esito
RETURN nazionalita, fascia, count(*) AS giocatori,
       sum(CASE esito WHEN 'dopo' THEN 1 ELSE 0 END) AS dopo,
       sum(CASE esito WHEN 'gia_prima' THEN 1 ELSE 0 END) AS gia_prima,
       sum(CASE esito WHEN 'incerto' THEN 1 ELSE 0 END) AS incerto,
       sum(CASE esito WHEN 'carriera_assente' THEN 1 ELSE 0 END) AS carriera_assente,
       sum(CASE esito WHEN 'nessuna_evidenza' THEN 1 ELSE 0 END) AS nessuna_evidenza
ORDER BY nazionalita, fascia;
