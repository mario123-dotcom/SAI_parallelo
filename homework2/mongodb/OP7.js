// OP7 - Dai e vai: il giovane avvia l'azione e va a concluderla
load(__dirname + "/comune.js");
const NOME = "OP7";
const pipeline = [
  { $match: { season: "2015/2016", age_at_match: { $lt: 23 }, minutes: { $gt: 0 },
              $or: [{ competition: "Serie A", nationality: "Italy" }, { competition: "Premier League", nationality: "England" }] } },
  { $group: { _id: { giocatore: "$player_id", campionato: "$competition" } } },
  // dai e vai: chi tira compare nella catena, ma non come autore dell'ultimo passaggio (il primo elemento)
  { $lookup: { from: "tiri", localField: "_id.giocatore", foreignField: "player_id", as: "tiri",
               pipeline: [{ $project: { _id: 0, dai_e_vai: { $in: ["$player_id",
                 { $slice: ["$catena.player_id", 1, { $max: [1, { $size: "$catena" }] }] }] } } }] } },
  { $match: { "tiri.0": { $exists: true } } },
  { $lookup: { from: "players", localField: "_id.giocatore", foreignField: "_id", as: "g",
               pipeline: [{ $project: { name: 1, mostrato: { $ifNull: ["$nickname", "$name"] } } }] } },
  { $unwind: "$g" },
  { $set: { tiri: { $size: "$tiri" }, volte: { $size: { $filter: { input: "$tiri", cond: "$$this.dai_e_vai" } } } } },
  { $group: { _id: "$_id.campionato", tiri: { $sum: "$tiri" }, dai_e_vai: { $sum: "$volte" },
              primi: { $topN: { n: 3, sortBy: { volte: -1, "g.name": 1 }, output: { nome: "$g.mostrato", volte: "$volte" } } } } },
  { $sort: { _id: -1 } },
  { $project: { _id: 0, campionato: "$_id", tiri: 1, dai_e_vai: 1,
                quota: { $round: [{ $multiply: [100, { $divide: ["$dai_e_vai", "$tiri"] }] }, 1] }, primi: 1 } }
];
const esegui = () => db.appearances.aggregate(pipeline).toArray();
const spiega = () => db.appearances.explain("executionStats").aggregate(pipeline);

avvia({ nome: NOME, collezione: "appearances", pipeline, esegui, spiega, mostra: r => r.forEach(d => print(JSON.stringify(d))) });
