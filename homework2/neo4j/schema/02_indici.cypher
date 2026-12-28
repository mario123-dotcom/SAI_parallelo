// OP8, OP10, OP11: Berardi e Kane, cercati per nome
CREATE INDEX giocatore_nome IF NOT EXISTS FOR (n:Giocatore) ON (n.nome);
// OP3, OP7, OP11: presenze dei giovani per nazionalita' (uguaglianza) ed eta' (intervallo), senza passare da tutti i giocatori
CREATE INDEX presenza_naz_eta IF NOT EXISTS FOR ()-[r:HA_GIOCATO]-() ON (r.nazionalita, r.eta);
