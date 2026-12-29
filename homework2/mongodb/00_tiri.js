// Crea la collezione tiri: un documento per tiro, esclusi i rigori, con la catena di passaggi che lo precede.
// La catena va dall'ultimo passaggio al primo: ogni passaggio deve arrivare a chi fa il gesto successivo.
// Serve a OP7 e all'import in Neo4j. Legge solo events; si puo' rilanciare.
// Uso: mongosh dms_giovani --quiet homework2/mongodb/00_tiri.js
db.events.aggregate([
  { $match: { $or: [
      { type: "Shot", "shot.type": { $ne: "Penalty" } },
      { type: "Pass", "pass.outcome": null, "pass.recipient.id": { $exists: true } }] } },
  // tiri e passaggi riusciti della stessa squadra nello stesso possesso
  { $group: { _id: { partita: "$match_id", possesso: "$possession", squadra: "$team.id" },
      eventi: { $push: { id: "$_id", tipo: "$type", index: "$index", da: "$player.id", a: "$pass.recipient.id",
                         xg: "$shot.statsbomb_xg", esito: "$shot.outcome" } } } },
  { $match: { "eventi.tipo": "Shot" } },
  { $set: { tiro: { $filter: { input: "$eventi", cond: { $eq: ["$$this.tipo", "Shot"] } } } } },
  { $unwind: "$tiro" },
  { $set: { passaggi: { $sortArray: { sortBy: { index: -1 }, input: { $filter: { input: "$eventi",
      cond: { $and: [{ $eq: ["$$this.tipo", "Pass"] }, { $lt: ["$$this.index", "$tiro.index"] }] } } } } } } },
  // dall'ultimo passaggio al primo: "cerca" e' chi deve averlo ricevuto; al primo che non torna ci si ferma
  { $set: { r: { $reduce: { input: "$passaggi", initialValue: { cerca: "$tiro.da", fine: false, catena: [] },
      in: { $cond: [{ $and: [{ $not: ["$$value.fine"] }, { $eq: ["$$this.a", "$$value.cerca"] }] },
        { cerca: "$$this.da", fine: false, catena: { $concatArrays: ["$$value.catena", [{ id: "$$this.id", player_id: "$$this.da" }]] } },
        { cerca: "$$value.cerca", fine: true, catena: "$$value.catena" }] } } } } },
  { $project: { _id: "$tiro.id", match_id: "$_id.partita", player_id: "$tiro.da", xg: "$tiro.xg",
                gol: { $eq: ["$tiro.esito", "Goal"] }, catena: "$r.catena" } },
  { $out: "tiri" }
], { allowDiskUse: true });
db.tiri.createIndex({ player_id: 1 }, { name: "tiri_player" });
print(`tiri: ${db.tiri.countDocuments()}, di cui ${db.tiri.countDocuments({ "catena.0": { $exists: true } })} preceduti da almeno un passaggio`);
