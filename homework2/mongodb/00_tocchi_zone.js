// Crea la collezione tocchi_zone: per ogni giocatore e zona della meta' campo offensiva (x >= 60),
// quante azioni fa e quanto pericolo crea. Serve a OP10, OP11 e all'import in Neo4j.
// Legge solo events; si puo' rilanciare.
// Uso: mongosh dms_giovani --quiet homework2/mongodb/00_tocchi_zone.js
const PIAZZATI = ["Corner", "Throw-in", "Free Kick", "Goal Kick", "Kick Off", "Penalty"];
const x = { $arrayElemAt: ["$location", 0] }, y = { $arrayElemAt: ["$location", 1] };
const zona = { $switch: { branches: [
  { case: { $lt: [x, 80] }, then: "Costruzione" },
  { case: { $lt: [y, 18] }, then: "Fascia sinistra" },
  { case: { $gte: [y, 62] }, then: "Fascia destra" },
  { case: { $gte: [x, 102] }, then: "Area" }], default: "Trequarti centrale" } };
const somma = (condizione, valore) => ({ $sum: { $cond: [condizione, valore, 0] } });
db.events.aggregate([
  { $match: { type: { $in: ["Pass", "Ball Receipt*", "Carry", "Shot", "Dribble"] }, "location.0": { $gte: 60 } } },
  { $project: { player_id: "$player.id", type: 1, zona, tiro: "$pass.assisted_shot_id", xg: "$shot.statsbomb_xg",
                rigore: { $eq: ["$shot.type", "Penalty"] },
                piazzato: { $in: [{ $ifNull: ["$pass.type", "$shot.type", ""] }, PIAZZATI] } } },
  // xG del tiro nato dal passaggio, segnato o no
  { $lookup: { from: "events", localField: "tiro", foreignField: "_id", as: "assistito",
               pipeline: [{ $project: { _id: 0, xg: "$shot.statsbomb_xg" } }] } },
  { $group: { _id: { giocatore: "$player_id", zona: "$zona" },
      azioni: somma({ $not: ["$piazzato"] }, 1),
      xg_tiri: somma({ $and: [{ $eq: ["$type", "Shot"] }, { $not: ["$rigore"] }] }, "$xg"),
      xg_creato: somma({ $not: ["$piazzato"] }, { $ifNull: [{ $first: "$assistito.xg" }, 0] }) } },
  { $match: { $or: [{ azioni: { $gt: 0 } }, { xg_tiri: { $gt: 0 } }, { xg_creato: { $gt: 0 } }] } },
  { $setWindowFields: { partitionBy: "$_id.giocatore", output: { totale: { $sum: "$azioni" } } } },
  { $project: { _id: { $concat: [{ $toString: "$_id.giocatore" }, "-", "$_id.zona"] },
                player_id: "$_id.giocatore", zona: "$_id.zona", azioni: 1,
                quota: { $cond: ["$totale", { $multiply: [100, { $divide: ["$azioni", "$totale"] }] }, 0] },
                xg_tiri: 1, xg_creato: 1 } },
  { $out: "tocchi_zone" }
], { allowDiskUse: true });
db.tocchi_zone.createIndex({ player_id: 1 }, { name: "tocchi_player" });
print(`tocchi_zone: ${db.tocchi_zone.countDocuments()} coppie giocatore-zona`);
