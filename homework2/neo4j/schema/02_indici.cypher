// OP8, OP10: Berardi e Kane, cercati per nome
CREATE INDEX giocatore_nome IF NOT EXISTS FOR (n:Giocatore) ON (n.nome);
// OP3, OP7, OP10: presenze dei giovani per nazionalita' (uguaglianza) ed eta' (intervallo), senza passare da tutti i giocatori
CREATE INDEX presenza_naz_eta IF NOT EXISTS FOR ()-[r:IN_LISTA]-() ON (r.nazionalita, r.eta);
// OP4: eventi in una zona del campo; e' il corrispondente dell'indice 2d dell'homework 1
CREATE POINT INDEX evento_posizione IF NOT EXISTS FOR (n:Evento) ON (n.posizione);
