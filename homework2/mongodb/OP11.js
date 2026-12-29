// OP11 - Quali giovani italiani giocano nelle zone di Berardi e di Kane
// Ricerca per nome: nel dataset non ci sono omonimi; se ce ne fossero, servirebbe l'id.
load(__dirname + "/comune.js");
const NOME = "OP11";
const tocchi = { $lookup: { from: "tocchi_zone", localField: "_id", foreignField: "player_id", as: "t" } };
const pipeline = [
  { $match: { season: "2015/2016", competition: "Serie A", nationality: "Italy", age_at_match: { $lt: 23 }, minutes: { $gt: 0 } } },
  { $group: { _id: "$player_id" } },
  { $lookup: { from: "players", localField: "_id", foreignField: "_id", as: "g",
               pipeline: [{ $match: { "season_totals.minutes": { $gte: 900 } } }, { $project: { name: 1, nickname: 1 } }] } },
  { $unwind: "$g" },
  tocchi, { $unwind: "$t" },
  // le zone di Berardi e Kane: sotto-pipeline uguale per tutti i giovani, eseguita una volta sola
  { $lookup: { from: "players", as: "x", pipeline: [
      { $match: { name: { $in: ["Domenico Berardi", "Harry Kane"] } } },
      tocchi, { $unwind: "$t" }, { $project: { name: 1, zona: "$t.zona", quota: "$t.quota" } }] } },
  { $unwind: "$x" },
  { $match: { $expr: { $and: [{ $eq: ["$t.zona", "$x.zona"] }, { $ne: ["$_id", "$x._id"] }] } } },
  // somiglianza: per ogni zona la quota piu' piccola delle due, poi la somma
  { $group: { _id: { x: "$x.name", g: "$_id" }, g: { $first: "$g" }, azioni: { $sum: "$t.azioni" },
              somiglianza: { $sum: { $min: ["$t.quota", "$x.quota"] } } } },
  { $match: { azioni: { $gte: 100 } } },  // esclude i portieri: in attacco toccano pochissimi palloni
  { $group: { _id: "$_id.x", simili: { $topN: { n: 5, sortBy: { somiglianza: -1, "g.name": 1 },
      output: { nome: { $ifNull: ["$g.nickname", "$g.name"] }, somiglianza: { $round: ["$somiglianza", 1] } } } } } },
  { $sort: { _id: 1 } },
  { $project: { _id: 0, giocatore: "$_id", simili: 1 } }
];
const esegui = () => db.appearances.aggregate(pipeline).toArray();
const spiega = () => db.appearances.explain("executionStats").aggregate(pipeline);

avvia({ nome: NOME, collezione: "appearances", pipeline, esegui, spiega, mostra: r => r.forEach(d => print(JSON.stringify(d))) });
