// OP9 - I giovani italiani della Serie A ritrovano un compagno del 2015/16 in un altro club, con periodi sovrapposti
load(__dirname + "/comune.js");
const NOME = "OP9";
const DOPO = ISODate("2016-07-01"), SEMPRE = ISODate("9999-12-31");
// voci di carriera utili: club non giovanile, almeno una presenza, inizio dopo la stagione 2015/16
const vociDopo = { $filter: { input: "$career", as: "v", cond: { $and: [
  { $eq: [{ $type: "$$v.start" }, "date"] }, { $gte: ["$$v.start", DOPO] }, { $gt: [{ $ifNull: ["$$v.apps", 0] }, 0] },
  { $eq: ["$$v.youth_team", false] },
  { $or: [{ $eq: ["$$v.national_team", false] }, { $in: ["$$v.club_qid", ["Q1051147", "Q6048161"]] }] }] } } };
const profilo = (campo, come) => ({ $lookup: { from: "players", localField: campo, foreignField: "_id", as: come,
  pipeline: [{ $project: { name: 1, voci: vociDopo } }, { $match: { "voci.0": { $exists: true } } }] } });

const pipeline = [
  { $match: { season: "2015/2016", competition: "Serie A", nationality: "Italy", age_at_match: { $gte: 18, $lt: 23 }, minutes: { $gt: 0 } } },
  { $group: { _id: "$player_id" } },
  // il profilo del giovane si legge subito, una volta sola: chi non ha voci dopo il 2016 esce qui
  profilo("_id", "g"), { $unwind: "$g" },
  // squadre del giovane e compagni con almeno un minuto nella stessa squadra
  { $lookup: { from: "appearances", localField: "_id", foreignField: "player_id", as: "sue",
               pipeline: [{ $match: { season: "2015/2016", competition: "Serie A", minutes: { $gt: 0 } } }, { $group: { _id: "$team_id", squadra: { $first: "$team" } } }] } },
  { $unwind: "$sue" },
  { $lookup: { from: "teams", localField: "sue._id", foreignField: "_id", as: "t" } }, { $set: { t: { $first: "$t.wikidata_qid" } } },
  { $lookup: { from: "appearances", localField: "sue._id", foreignField: "team_id", as: "compagno",
               pipeline: [{ $match: { season: "2015/2016", minutes: { $gt: 0 } } }, { $group: { _id: "$player_id" } }] } },
  { $unwind: "$compagno" },
  { $match: { $expr: { $ne: ["$_id", "$compagno._id"] } } },
  profilo("compagno._id", "c"), { $unwind: "$c" },
  // stesso club nuovo, diverso dal vecchio, con periodi sovrapposti
  { $unwind: "$g.voci" }, { $match: { $expr: { $ne: ["$g.voci.club_qid", "$t"] } } },
  { $unwind: "$c.voci" },
  { $match: { $expr: { $and: [
      { $eq: ["$g.voci.club_qid", "$c.voci.club_qid"] },
      { $lt: ["$g.voci.start", { $ifNull: ["$c.voci.end", SEMPRE] }] },
      { $lt: ["$c.voci.start", { $ifNull: ["$g.voci.end", SEMPRE] }] }] } } },
  { $group: { _id: { da_qid: "$t", qid: "$g.voci.club_qid" }, da: { $first: "$sue.squadra" }, a: { $first: "$g.voci.club" },
              compagni: { $addToSet: "$c._id" },
              coppie: { $addToSet: { $cond: [{ $lt: ["$g._id", "$c._id"] },
                { ids: ["$g._id", "$c._id"], nomi: ["$g.name", "$c.name"] },
                { ids: ["$c._id", "$g._id"], nomi: ["$c.name", "$g.name"] }] } } } },
  { $set: { numero: { $size: "$coppie" } } },
  { $sort: { numero: -1, "_id.da_qid": 1, "_id.qid": 1 } }, { $limit: 10 },
  // nome della squadra StatsBomb, se il club e' uno dei 40 del 2015/16
  { $lookup: { from: "teams", localField: "_id.qid", foreignField: "wikidata_qid", as: "n" } },
  { $project: { _id: 0, da: 1, da_qid: "$_id.da_qid", a_qid: "$_id.qid", a: { $ifNull: [{ $first: "$n.name" }, "$a"] },
                compagni: { $size: "$compagni" }, coppie: 1, numero: 1 } }
];
const esegui = () => db.appearances.aggregate(pipeline, { allowDiskUse: true }).toArray();
const spiega = () => db.appearances.explain("executionStats").aggregate(pipeline, { allowDiskUse: true });

avvia({ nome: NOME, collezione: "appearances", pipeline, esegui,
  mostra: r => r.forEach(d => print(`${d.da} -> ${d.a}: ${d.compagni} compagni | ${d.coppie.map(p => p.nomi.join(" - ")).sort().join("; ")}`)) });

// Explain senza e con un indice su appearances.player_id, che l'homework 1 non ha.
// L'indice si crea qui e si toglie alla fine: il database dell'homework 1 resta invariato.
if (!process.env.HW2_MODO) {
  const INDICE = "op9_player";
  if (db.appearances.getIndexes().some(i => i.name === INDICE)) db.appearances.dropIndex(INDICE);
  salvaExplain("OP9_senza_indice", spiega());
  db.appearances.createIndex({ player_id: 1 }, { name: INDICE });
  try { salvaExplain("OP9_con_indice", spiega()); } finally { db.appearances.dropIndex(INDICE); }
}
