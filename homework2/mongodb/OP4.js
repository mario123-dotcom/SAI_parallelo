// OP4 - Gli Under 23 che ricevono piu' palloni in area di rigore. E' la stessa dell'homework 1 (crud/02_letture.py).
load(__dirname + "/comune.js");
const NOME = "OP4";
const pipeline = [
  { $match: { location: { $geoWithin: { $box: [[102, 18], [120, 62]] } }, type: "Ball Receipt*", "player.u23": true } },
  { $group: { _id: "$player.name", palloni: { $sum: 1 } } },
  { $sort: { palloni: -1, _id: 1 } },
  { $limit: 5 },
  { $project: { _id: 0, giocatore: "$_id", palloni: 1 } }
];
const esegui = () => db.events.aggregate(pipeline).toArray();
const spiega = () => db.events.explain("executionStats").aggregate(pipeline);

avvia({ nome: NOME, collezione: "events", pipeline, esegui, spiega, mostra: r => r.forEach(d => print(JSON.stringify(d))) });
