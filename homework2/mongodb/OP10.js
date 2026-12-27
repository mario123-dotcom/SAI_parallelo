// OP10 - "Chi e' passato da X e' passato anche da Y": giocatori italiani, a partire dall'Atalanta
load(__dirname + "/comune.js");
const NOME = "OP10";
const qid = "Q1886";  // Atalanta: stesso punto di partenza della versione Cypher
const pipeline = [
  { $match: { nationality: "Italy",
              career: { $elemMatch: { club_qid: qid, apps: { $gt: 0 }, youth_team: false, national_team: false } } } },
  { $unwind: "$career" },
  { $match: { "career.apps": { $gt: 0 }, "career.youth_team": false, "career.club_qid": { $ne: qid },
              $or: [{ "career.national_team": false }, { "career.club_qid": { $in: ["Q1051147", "Q6048161"] } }] } },
  { $group: { _id: { club: "$career.club_qid", giocatore: "$_id" }, nome: { $first: "$career.club" } } },
  { $group: { _id: "$_id.club", nome: { $first: "$nome" }, giocatori: { $sum: 1 } } },
  // $sort e $limit prima del $lookup: i nomi si cercano per 10 club, non per tutti
  { $sort: { giocatori: -1, _id: 1 } }, { $limit: 10 },
  { $lookup: { from: "teams", localField: "_id", foreignField: "wikidata_qid", as: "t" } },
  { $project: { _id: 0, qid: "$_id", club: { $ifNull: [{ $first: "$t.name" }, "$nome"] }, giocatori: 1 } }
];
const esegui = () => db.players.aggregate(pipeline).toArray();
const spiega = () => db.players.explain("executionStats").aggregate(pipeline);

avvia({ nome: NOME, collezione: "players", pipeline, esegui, spiega, mostra: r => r.forEach(d => print(`${d.club}: ${d.giocatori}`)) });
