// Nodi con piu' relazioni, per label: grado medio, grado massimo e nodo che lo raggiunge
MATCH (n)
WITH CASE WHEN n:Evento THEN 'Evento' ELSE labels(n)[0] END AS label, coalesce(n.nome, toString(n.id)) AS nodo, COUNT { (n)--() } AS grado
WITH label, count(*) AS nodi, round(avg(grado), 1) AS grado_medio, max([grado, nodo]) AS massimo
RETURN label, nodi, grado_medio, massimo[0] AS grado_massimo, massimo[1] AS nodo_massimo ORDER BY grado_massimo DESC;
// Allenatori con piu' giocatori: ogni cammino di OP8 passa da loro
MATCH (a:Allenatore)
RETURN a.nome AS allenatore, COUNT { (a)<-[:ALLENATO_DA]-() } AS giocatori ORDER BY giocatori DESC, allenatore LIMIT 5;
