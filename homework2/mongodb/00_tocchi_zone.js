// Crea la collezione tocchi_zone: per ogni giocatore e zona della meta' campo offensiva (x >= 60),
// quante azioni con palla fa, piazzati esclusi. Serve a OP10 e all'import in Neo4j.
// Legge solo events; si puo' rilanciare.
// Uso: mongosh dms_giovani --quiet homework2/mongodb/00_tocchi_zone.js
const PIAZZATI = ["Corner", "Throw-in", "Free Kick", "Goal Kick", "Kick Off", "Penalty"];
const x = { $arrayElemAt: ["$location", 0] }, y = { $arrayElemAt: ["$location", 1] };
const zona = { $switch: { branches: [
  { case: { $lt: [x, 80] }, then: "Costruzione" },
  { case: { $lt: [y, 18] }, then: "Fascia sinistra" },
  { case: { $gte: [y, 62] }, then: "Fascia destra" },
  { case: { $gte: [x, 102] }, then: "Area" }], default: "Trequarti centrale" } };
db.events.aggregate([
  { $match: { type: { $in: ["Pass", "Ball Receipt*", "Carry", "Shot", "Dribble"] }, "location.0": { $gte: 60 },
              "pass.type": { $nin: PIAZZATI }, "shot.type": { $nin: PIAZZATI } } },
  { $group: { _id: { giocatore: "$player.id", zona }, azioni: { $sum: 1 } } },
  { $setWindowFields: { partitionBy: "$_id.giocatore", output: { totale: { $sum: "$azioni" } } } },
  { $project: { _id: { $concat: [{ $toString: "$_id.giocatore" }, "-", "$_id.zona"] },
                player_id: "$_id.giocatore", zona: "$_id.zona", azioni: 1,
                quota: { $multiply: [100, { $divide: ["$azioni", "$totale"] }] } } },
  { $out: "tocchi_zone" }
], { allowDiskUse: true });
db.tocchi_zone.createIndex({ player_id: 1 }, { name: "tocchi_player" });
print(`tocchi_zone: ${db.tocchi_zone.countDocuments()} coppie giocatore-zona`);
