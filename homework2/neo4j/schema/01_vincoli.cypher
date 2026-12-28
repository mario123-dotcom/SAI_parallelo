// Unicita' delle chiavi. Ogni vincolo crea anche l'indice usato per trovare il nodo.
CREATE CONSTRAINT giocatore_id IF NOT EXISTS FOR (n:Giocatore) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT partita_id IF NOT EXISTS FOR (n:Partita) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT club_qid IF NOT EXISTS FOR (n:Club) REQUIRE n.qid IS UNIQUE;
CREATE CONSTRAINT nazionale_qid IF NOT EXISTS FOR (n:Nazionale) REQUIRE n.qid IS UNIQUE;
CREATE CONSTRAINT allenatore_id IF NOT EXISTS FOR (n:Allenatore) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT tiro_id IF NOT EXISTS FOR (n:Tiro) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT passaggio_id IF NOT EXISTS FOR (n:Passaggio) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT zona_nome IF NOT EXISTS FOR (n:Zona) REQUIRE n.nome IS UNIQUE;
