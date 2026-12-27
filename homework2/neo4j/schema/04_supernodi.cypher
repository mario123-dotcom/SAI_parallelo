// Nodi con piu' relazioni, per label: grado medio, grado massimo e nodo che lo raggiunge
MATCH (n)
WITH labels(n)[0] AS label, coalesce(n.nome, toString(n.id)) AS nodo, COUNT { (n)--() } AS grado
ORDER BY grado DESC, nodo
WITH label, count(*) AS nodi, round(avg(grado), 1) AS grado_medio, max(grado) AS grado_massimo, collect(nodo)[0] AS nodo_massimo
RETURN label, nodi, grado_medio, grado_massimo, nodo_massimo ORDER BY grado_massimo DESC;
