// OP3 - Pipeline A3 dell'homework 1: minuti dei giovani (18-22 anni) e ingresso in nazionale dopo il 2015/16
load(__dirname + "/comune.js");
const NOME = "OP3";
const FINE = ISODate("2016-07-01"), ANNO_2016 = ISODate("2016-01-01");
const datata = { $eq: [{ $type: "$$this.start" }, "date"] };
const presente = { $and: [{ $isNumber: "$$this.apps" }, { $gt: ["$$this.apps", 0] }] };
const esiste = cond => ({ $gt: [{ $size: { $filter: { input: "$senior", cond } } }, 0] });
const conta = s => ({ $sum: { $cond: [{ $eq: ["$esito", s] }, 1, 0] } });
const pipeline = [
  { $match: { season: "2015/2016", age_at_match: { $gte: 18, $lt: 23 }, minutes: { $gt: 0 },
              $or: [{ competition: "Serie A", nationality: "Italy" }, { competition: "Premier League", nationality: "England" }] } },
  { $group: { _id: { player: "$player_id", naz: "$nationality" }, minuti: { $sum: "$minutes" } } },
  { $lookup: { from: "players", localField: "_id.player", foreignField: "_id",
               pipeline: [{ $project: { _id: 0, career: 1 } }], as: "p" } },
  { $set: { career: { $ifNull: [{ $first: "$p.career" }, []] } } },
  { $set: { senior: { $filter: { input: "$career", cond: { $eq: ["$$this.club_qid",
      { $cond: [{ $eq: ["$_id.naz", "Italy"] }, "Q676899", "Q47762"] }] } } } } },
  { $set: { esito: { $switch: { branches: [
      { case: esiste({ $and: [datata, presente, { $lt: ["$$this.start", FINE] }, { $ne: ["$$this.start", ANNO_2016] }] }), then: "gia_prima" },
      { case: { $and: [esiste({ $and: [datata, presente, { $gte: ["$$this.start", FINE] }] }),
                       { $not: [esiste({ $or: [{ $not: [datata] }, { $lt: ["$$this.start", FINE] }] })] }] }, then: "dopo" },
      { case: { $gt: [{ $size: "$senior" }, 0] }, then: "incerto" },
      { case: { $eq: [{ $size: "$career" }, 0] }, then: "carriera_assente" }], default: "nessuna_evidenza" } } } },
  { $group: { _id: { naz: "$_id.naz", fascia: { $switch: { branches: [
      { case: { $lt: ["$minuti", 500] }, then: "1) meno di 500" }, { case: { $lt: ["$minuti", 1500] }, then: "2) 500-1500" },
      { case: { $lt: ["$minuti", 2500] }, then: "3) 1500-2500" }], default: "4) da 2500" } } },
      giocatori: { $sum: 1 }, dopo: conta("dopo"), gia_prima: conta("gia_prima"), incerto: conta("incerto"),
      carriera_assente: conta("carriera_assente"), nessuna_evidenza: conta("nessuna_evidenza") } },
  { $sort: { "_id.naz": 1, "_id.fascia": 1 } }
];
const esegui = () => db.appearances.aggregate(pipeline).toArray().map(({_id, ...n}) => ({nazionalita: _id.naz, fascia: _id.fascia, ...n}));
const spiega = () => db.appearances.explain("executionStats").aggregate(pipeline);

avvia({ nome: NOME, collezione: "appearances", pipeline, esegui, spiega, mostra: r => r.forEach(d => print(JSON.stringify(d))) });
