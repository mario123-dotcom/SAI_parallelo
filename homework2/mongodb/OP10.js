// OP10 - Dove toccano palla Kane e Berardi, e da quali zone creano pericolo
// Ricerca per nome: nel dataset non ci sono omonimi; se ce ne fossero, servirebbe l'id.
load(__dirname + "/comune.js");
const NOME = "OP10";
const pipeline = [
  { $match: { name: { $in: ["Domenico Berardi", "Harry Kane"] } } },
  { $lookup: { from: "tocchi_zone", localField: "_id", foreignField: "player_id", as: "t" } },
  { $unwind: "$t" },
  { $set: { pericolo: { $add: ["$t.xg_tiri", "$t.xg_creato"] } } },
  { $sort: { name: 1, pericolo: -1 } },
  { $project: { _id: 0, giocatore: "$name", zona: "$t.zona", azioni: "$t.azioni", quota: { $round: ["$t.quota", 1] },
                xg_tiri: { $round: ["$t.xg_tiri", 2] }, xg_creato: { $round: ["$t.xg_creato", 2] } } }
];
const esegui = () => db.players.aggregate(pipeline).toArray();
const spiega = () => db.players.explain("executionStats").aggregate(pipeline);

avvia({ nome: NOME, collezione: "players", pipeline, esegui, spiega, mostra: r => r.forEach(d => print(JSON.stringify(d))) });
