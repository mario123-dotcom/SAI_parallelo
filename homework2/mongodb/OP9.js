// OP9 - Da quali club si arriva in nazionale (esordio prima di luglio 2016), e quali giovani ci giocano
load(__dirname + "/comune.js");
const NOME = "OP9";
const ITALIA = "Q676899", LUGLIO = ISODate("2016-07-01");
const giaConvocato = { $elemMatch: { club_qid: ITALIA, start: { $lt: LUGLIO } } };
const pipeline = [
  { $match: { nationality: "Italy", career: giaConvocato } },
  { $set: { esordio: { $min: { $map: { in: "$$this.start",
      input: { $filter: { input: "$career", cond: { $eq: ["$$this.club_qid", ITALIA] } } } } } } } },
  // club in cui ha giocato prima dell'esordio
  { $unwind: "$career" },
  { $match: { "career.apps": { $gt: 0 }, "career.youth_team": false, "career.start": { $type: "date" },
              $expr: { $lt: ["$career.start", "$esordio"] } } },
  { $group: { _id: "$career.club_qid", arrivati: { $addToSet: "$_id" } } },
  { $lookup: { from: "teams", localField: "_id", foreignField: "wikidata_qid", as: "t", pipeline: [{ $match: { competition: "Serie A" } }] } },
  { $unwind: "$t" },
  // chi ha giocato con meno di 23 anni: sotto-pipeline uguale per tutti i club, eseguita una volta sola
  { $lookup: { from: "appearances", as: "under23",
               pipeline: [{ $match: { age_at_match: { $lt: 23 }, minutes: { $gt: 0 } } }, { $group: { _id: "$player_id" } }] } },
  // giovani italiani del club non ancora convocati, con i minuti giocati li'
  { $lookup: { from: "appearances", localField: "t._id", foreignField: "team_id", as: "giovani", let: { under23: "$under23._id" },
      pipeline: [
        { $match: { season: "2015/2016", minutes: { $gt: 0 } } },
        { $group: { _id: "$player_id", minuti: { $sum: "$minutes" } } },
        { $match: { $expr: { $in: ["$_id", "$$under23"] } } },
        { $lookup: { from: "players", localField: "_id", foreignField: "_id", as: "g",
                     pipeline: [{ $match: { nationality: "Italy", career: { $not: giaConvocato } } }] } },
        { $unwind: "$g" },
        { $set: { minuti: { $round: ["$minuti", 1] } } },
        { $sort: { minuti: -1, "g.name": 1 } },
        { $project: { _id: 0, nome: { $ifNull: ["$g.nickname", "$g.name"] }, minuti: 1 } }] } },
  { $project: { _id: 0, club: "$t.name", arrivati: { $size: "$arrivati" }, giovani: 1 } },
  { $sort: { arrivati: -1, club: 1 } }
];
const esegui = () => db.players.aggregate(pipeline).toArray();
const spiega = () => db.players.explain("executionStats").aggregate(pipeline);

avvia({ nome: NOME, collezione: "players", pipeline, esegui, spiega,
  mostra: r => r.forEach(d => print(`${d.club}: ${d.arrivati} | ${d.giovani.map(g => `${g.nome} ${g.minuti}`).join(", ")}`)) });
