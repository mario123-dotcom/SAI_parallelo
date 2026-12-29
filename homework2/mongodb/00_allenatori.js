// Crea la collezione allenatori_giocatore: un documento per giocatore, con gli allenatori che lo hanno guidato.
//   partite      nel 2015/16 il giocatore e' sceso in campo in una partita in cui l'allenatore guidava la sua squadra
//   carriere     in qualsiasi anno erano nello stesso club nello stesso periodo: il giocatore era in rosa, non per forza in campo
// Serve a OP8 e all'import in Neo4j. Legge matches, appearances, players e coaches; si puo' rilanciare.
// Uso: mongosh dms_giovani --quiet homework2/mongodb/00_allenatori.js
load(__dirname + "/comune.js");
// un incarico senza data di fine e' ancora in corso: anno fisso, cosi' il risultato non cambia con il passare del tempo
const ANNO_FINALE = 2026;
const anni = v => [v.start.getUTCFullYear(), v.end ? v.end.getUTCFullYear() : ANNO_FINALE];

const giocatori = new Map(db.players.find({}, { name: 1, career: 1 }).toArray().map(p => [p._id, { ...p, allenatori: new Set() }]));

const inPanchina = new Map();   // "partita-squadra" -> allenatori
db.matches.find({}, { home: 1, away: 1 }).forEach(m => [m.home, m.away].forEach(s =>
  inPanchina.set(`${m._id}-${s.team_id}`, s.managers.map(a => a.coach_id))));
db.appearances.find({ minutes: { $gt: 0 } }, { match_id: 1, team_id: 1, player_id: 1 }).forEach(a =>
  inPanchina.get(`${a.match_id}-${a.team_id}`).forEach(c => giocatori.get(a.player_id).allenatori.add(c)));

const incarichi = {};   // club -> incarichi degli allenatori
db.coaches.find({}, { coaching_career: 1 }).forEach(c => c.coaching_career.filter(v => v.start).forEach(v =>
  (incarichi[v.club_qid] ??= []).push([c._id, ...anni(v)])));
for (const g of giocatori.values()) for (const v of g.career) {
  if (!(v.apps > 0) || !v.start || nazionale(v)) continue;
  const [inizio, fine] = anni(v);
  // di molte date si conosce solo l'anno: con il minore stretto la sovrapposizione e' certa
  for (const [c, dal, al] of incarichi[v.club_qid] ?? []) if (inizio < al && dal < fine) g.allenatori.add(c);
}

db.allenatori_giocatore.drop();
db.allenatori_giocatore.insertMany([...giocatori.values()].map(g =>
  ({ _id: g._id, nome: g.name, allenatori: [...g.allenatori].sort((a, b) => a - b) })));
db.allenatori_giocatore.createIndex({ nome: 1 }, { name: "allenatori_nome" });
db.allenatori_giocatore.createIndex({ allenatori: 1 }, { name: "allenatori_id" });
const coppie = [...giocatori.values()].reduce((n, g) => n + g.allenatori.size, 0);
print(`allenatori_giocatore: ${db.allenatori_giocatore.countDocuments()} giocatori, ${coppie} coppie giocatore-allenatore`);
