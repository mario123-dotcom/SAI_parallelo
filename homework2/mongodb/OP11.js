// OP11 - Chi gioca piu' dei giovani: compagni di squadra con piu' minuti
load(__dirname + "/comune.js");
const NOME = "OP11";
const pipeline = [
  // minuti di ogni giocatore in ogni squadra (in Neo4j sono gia' pronti in GIOCA_PER)
  { $match: { season: "2015/2016", minutes: { $gt: 0 } } },
  { $group: { _id: { giocatore: "$player_id", squadra: "$team_id" },
              campionato: { $first: "$competition" }, minuti: { $sum: "$minutes" } } },
  // nazionalita' e data di nascita
  { $lookup: { from: "players", localField: "_id.giocatore", foreignField: "_id", as: "p",
               pipeline: [{ $project: { nationality: 1, "wikidata.dob": 1 } }] } },
  { $unwind: "$p" },
  { $set: { minuti: { $round: ["$minuti", 1] }, nascita: "$p.wikidata.dob",
            del_paese: { $eq: ["$p.nationality", { $cond: [{ $eq: ["$campionato", "Serie A"] }, "Italy", "England"] }] } } },
  // rosa di ogni squadra e minuti del giovane del paese che ha giocato meno
  { $group: { _id: "$_id.squadra", campionato: { $first: "$campionato" },
      rosa: { $push: { id: "$_id.giocatore", minuti: "$minuti", del_paese: "$del_paese",
        // una data assente e' "minore" di ogni data: va esclusa a mano
        veterano: { $and: ["$del_paese", { $gt: ["$nascita", null] }, { $lt: ["$nascita", ISODate("1987-01-01")] }] } } },
      soglia: { $min: { $cond: [{ $and: ["$del_paese", { $gte: ["$nascita", ISODate("1993-01-01")] }] }, "$minuti", null] } } } },
  { $match: { soglia: { $ne: null } } },
  // compagni che hanno giocato di piu' di almeno un giovane
  { $unwind: "$rosa" },
  { $match: { $expr: { $gt: ["$rosa.minuti", "$soglia"] } } },
  // ogni compagno conta una volta sola per campionato
  { $group: { _id: { campionato: "$campionato", giocatore: "$rosa.id" },
              del_paese: { $first: "$rosa.del_paese" }, veterano: { $first: "$rosa.veterano" } } },
  { $group: { _id: "$_id.campionato", davanti: { $sum: 1 },
              stranieri: { $sum: { $cond: ["$del_paese", 0, 1] } }, veterani: { $sum: { $cond: ["$veterano", 1, 0] } } } },
  { $sort: { _id: -1 } },
  { $project: { _id: 0, campionato: "$_id", davanti: 1,
      stranieri: { $round: [{ $multiply: [100, { $divide: ["$stranieri", "$davanti"] }] }, 1] },
      veterani_del_paese: { $round: [{ $multiply: [100, { $divide: ["$veterani", "$davanti"] }] }, 1] } } }
];
const esegui = () => db.appearances.aggregate(pipeline).toArray();
const spiega = () => db.appearances.explain("executionStats").aggregate(pipeline);
avvia({ nome: NOME, collezione: "appearances", pipeline, esegui, spiega, mostra: r => r.forEach(d => print(JSON.stringify(d))) });
