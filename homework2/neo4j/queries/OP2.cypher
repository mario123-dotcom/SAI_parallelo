// OP2 - Profilo di giocatore e squadra. Tre domande, tre istruzioni; nel confronto dei tempi si sommano.
// 1. Anagrafica e carriera di Alessio Romagnoli
MATCH (g:Giocatore {id: 7458})
OPTIONAL MATCH (g)-[v:CARRIERA|CONVOCATO]->(s)
WITH g, v, s ORDER BY v.inizio, s.qid
RETURN g.nome AS giocatore, g.nazionalita AS nazionalita, toString(g.nascita) AS nascita, g.luogo_nascita AS luogo_nascita,
       g.minuti AS minuti,
       collect({qid: s.qid, squadra: s.nome, inizio: toString(v.inizio), fine: toString(v.fine),
                prestito: v.prestito, presenze: v.presenze, gol: v.gol}) AS carriera;
// 2. I suoi passaggi in ordine cronologico, con gli eventi collegati.
// COLLEGATO_A si percorre senza freccia: il verso non ha significato. Le conduzioni (Carry) si escludono perche' nei dati
// StatsBomb sono loro a indicare il passaggio, non il contrario: cosi' il risultato e' quello dell'homework 1.
MATCH (g:Giocatore {id: 7458})-[:ESEGUE]->(e:Passaggio)-[:IN_PARTITA]->(p:Partita)
OPTIONAL MATCH (e)-[:COLLEGATO_A]-(c:Evento) WHERE c.tipo <> 'Carry'
WITH p, e, collect(c.tipo) AS collegati
ORDER BY p.data, e.indice
RETURN toString(p.data) AS data, e.minuto AS minuto, e.secondo AS secondo, collegati;
// 3. I tiri della Juventus nel girone di ritorno. L'evento non ha la squadra: e' quella di chi tira, in quella partita.
MATCH (:Club {qid: 'Q1422'})-[d:DISPUTA]->(p:Partita) WHERE p.data >= date('2016-01-01')
MATCH (p)<-[l:IN_LISTA]-(g:Giocatore) WHERE l.casa = d.casa
MATCH (g)-[:ESEGUE]->(t:Tiro)-[:IN_PARTITA]->(p)
WITH p, g, t ORDER BY p.data, t.indice
RETURN toString(p.data) AS data, t.minuto AS minuto, g.nome AS giocatore, t.xg AS xg, t.gol AS gol;
