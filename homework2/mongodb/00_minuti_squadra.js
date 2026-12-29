// Crea la collezione minuti_squadra: minuti e presenze di ogni giocatore in ogni squadra nel 2015/16.
// Sono gli stessi valori di GIOCA_PER in Neo4j: cosi' in OP9 i due database partono dai minuti gia' sommati.
// Legge solo appearances; si puo' rilanciare.
// Uso: mongosh dms_giovani --quiet homework2/mongodb/00_minuti_squadra.js
db.appearances.aggregate([
  { $match: { season: "2015/2016" } },
  { $group: { _id: { giocatore: "$player_id", squadra: "$team_id" }, minuti: { $sum: "$minutes" },
              presenze: { $sum: { $cond: [{ $gt: ["$minutes", 0] }, 1, 0] } } } },
  { $project: { _id: { $concat: [{ $toString: "$_id.giocatore" }, "-", { $toString: "$_id.squadra" }] },
                player_id: "$_id.giocatore", team_id: "$_id.squadra", minuti: { $round: ["$minuti", 1] }, presenze: 1 } },
  { $out: "minuti_squadra" }
]);
db.minuti_squadra.createIndex({ team_id: 1 }, { name: "minuti_team" });
print(`minuti_squadra: ${db.minuti_squadra.countDocuments()} coppie giocatore-squadra`);
