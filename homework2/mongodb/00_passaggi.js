// Conta i passaggi riusciti per ogni coppia (da, a, squadra) nella nuova collezione passes.
// Serve a OP7 e all'import in Neo4j: cosi' i due sistemi partono dagli stessi dati gia' contati.
// Le sei collezioni dell'homework 1 non vengono modificate.
// Uso: mongosh dms_giovani homework2/mongodb/00_passaggi.js
db.events.aggregate([
  { $match: { type: "Pass", "pass.recipient.id": { $exists: true }, "pass.outcome": null } },
  { $group: { _id: { da: "$player.id", a: "$pass.recipient.id", squadra: "$team.id" }, count: { $sum: 1 } } },
  { $project: { _id: { $concat: [{ $toString: "$_id.da" }, "-", { $toString: "$_id.a" }, "-", { $toString: "$_id.squadra" }] },
                from: "$_id.da", to: "$_id.a", team_id: "$_id.squadra", count: 1 } },
  { $out: "passes" }
], { allowDiskUse: true });
db.passes.createIndex({ from: 1 }, { name: "op7_from" });
print(`passes: ${db.passes.countDocuments()} coppie, ` +
      `${db.passes.aggregate([{ $group: { _id: null, n: { $sum: "$count" } } }]).next().n} passaggi`);
