// OP7, OP8: giocatori di partenza e di arrivo del cammino
CREATE INDEX giocatore_nome IF NOT EXISTS FOR (n:Giocatore) ON (n.nome);
// OP3, OP9: presenze dei giovani per nazionalita' (uguaglianza) ed eta' (intervallo), senza passare da tutti i giocatori
CREATE INDEX presenza_naz_eta IF NOT EXISTS FOR ()-[r:HA_GIOCATO]-() ON (r.nazionalita, r.eta);
// Scartato: (:Club).nome per OP10. Il club si identifica con il QID, che ha gia' un vincolo di unicita' e quindi un indice:
// la prova e' in profile/scartato_club_nome_before.txt e _after.txt
