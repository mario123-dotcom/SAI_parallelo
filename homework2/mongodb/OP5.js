// OP5 - Corregge i minuti di Domenico Berardi (id 7131) in Sassuolo-Napoli del 23/08/2015 (partita 3878546)
// e ricalcola i suoi totali. E' una scrittura: chi la modifica si cerca per id.
// I minuti sono copiati in quattro collezioni: si aggiornano in un'unica transazione (richiede un replica set).
// Vale per chi e' sceso in campo: finche' i minuti restano maggiori di 0, presenze e allenatori non cambiano.
// Il file prova la correzione e poi rimette il valore originale: alla fine i dati sono quelli di prima.
load(__dirname + "/comune.js");
const NOME = "OP5";
const PARTITA = 3878546, GIOCATORE = 7131, CORRETTI = 62.4, ORIGINALI = 61.4;

const totali = [
  { $match: { player_id: GIOCATORE } },
  { $group: { _id: "$team_id", minuti: { $sum: "$minutes" } } }
];
const arrotonda = n => Math.round(n * 10) / 10;

const correggi = minuti => {
  const sessione = db.getMongo().startSession();
  try {
    sessione.withTransaction(() => {
      const d = sessione.getDatabase(db.getName());
      d.matches.updateOne({ _id: PARTITA, "lineups.player_id": GIOCATORE }, { $set: { "lineups.$.minutes": minuti } });
      d.appearances.updateOne({ _id: `${PARTITA}-${GIOCATORE}` }, { $set: { minutes: minuti } });
      const squadre = d.appearances.aggregate(totali).toArray();
      d.players.updateOne({ _id: GIOCATORE }, { $set: { "season_totals.minutes": arrotonda(squadre.reduce((n, s) => n + s.minuti, 0)) } });
      for (const s of squadre)
        d.minuti_squadra.updateOne({ _id: `${GIOCATORE}-${s._id}` }, { $set: { minuti: arrotonda(s.minuti) } });
    });
  } finally { sessione.endSession(); }
};
// valori salvati nelle quattro collezioni
const stato = () => {
  const riga = db.matches.findOne({ _id: PARTITA }, { lineups: { $elemMatch: { player_id: GIOCATORE } } }).lineups[0];
  const presenza = db.appearances.findOne({ _id: `${PARTITA}-${GIOCATORE}` });
  if (riga.minutes !== presenza.minutes) throw new Error("matches e appearances non coincidono");
  const g = db.players.findOne({ _id: GIOCATORE });
  return [{ giocatore: g.name, minuti: riga.minutes, totale: g.season_totals.minutes,
            in_squadra: db.minuti_squadra.findOne({ _id: `${GIOCATORE}-${presenza.team_id}` }).minuti }];
};
const esegui = () => {
  try {
    correggi(CORRETTI);
    return stato();
  } finally { correggi(ORIGINALI); }
};
// explain non esegue le scritture: mostra solo come si trovano i documenti
const cerca = (collezione, q, u) => db.runCommand({ explain: { update: collezione, updates: [{ q, u }] }, verbosity: "executionStats" });
const spiega = () => ({
  matches: cerca("matches", { _id: PARTITA, "lineups.player_id": GIOCATORE }, { $set: { "lineups.$.minutes": ORIGINALI } }),
  appearances: cerca("appearances", { _id: `${PARTITA}-${GIOCATORE}` }, { $set: { minutes: ORIGINALI } }),
  totali: db.appearances.explain("executionStats").aggregate(totali),
  players: cerca("players", { _id: GIOCATORE }, { $set: { "season_totals.minutes": 0 } }),
  minuti_squadra: cerca("minuti_squadra", { _id: `${GIOCATORE}-${db.appearances.findOne({ _id: `${PARTITA}-${GIOCATORE}` }).team_id}` }, { $set: { minuti: 0 } })
});

avvia({ nome: NOME, collezione: "matches", esegui, spiega, mostra: r => {
  print(`corretto:   ${JSON.stringify(r[0])}`);
  print(`ripristino: ${JSON.stringify(stato()[0])}`);
} });
