// OP1 - Scheda partita: un solo documento letto per _id (Chelsea-Swansea, 8/8/2015)
load(__dirname + "/comune.js");
const NOME = "OP1";
const campi = { match_date: 1, home: 1, away: 1, "lineups.team_id": 1, "lineups.player_id": 1, "lineups.name": 1, "lineups.started": 1, "lineups.minutes": 1 };
const esegui = () => {
  const m = db.matches.findOne({ _id: 3754078 }, campi);
  if (!m) return [];
  return ["home", "away"].map(lato => {
    const s = m[lato];
    return { data: m.match_date.toISOString().slice(0, 10), squadra: s.name, team_id: s.team_id,
      casa: lato === "home", gol: s.score,
      allenatori: s.managers.map(a => ({ id: a.coach_id, nome: a.name })),
      formazione: m.lineups.filter(p => p.team_id === s.team_id)
        .map(p => ({ id: p.player_id, nome: p.name, titolare: p.started, minuti: p.minutes })) };
  });
};
const spiega = () => db.matches.find({ _id: 3754078 }, campi).explain("executionStats");

avvia({ nome: NOME, collezione: "matches", esegui, spiega, mostra: r => print(EJSON.stringify(r)) });
