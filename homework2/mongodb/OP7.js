// OP7 - Catena di passaggi piu' corta tra Berardi e Kane, due Under 23 del 2015/16: nella Q3 dell'homework 1
// Kane e' il primo per azioni decisive, Berardi il primo italiano.
// Non hanno mai giocato insieme: ogni passaggio e' tra compagni e chi cambia squadra fa da ponte.
// I passaggi sono di partite diverse, senza ordine temporale: non e' un'azione di gioco.
// $graphLookup restituisce TUTTI i collegamenti raggiunti con la loro profondita', non il cammino:
// il cammino va ricostruito nell'applicazione, andando a ritroso dal giocatore di arrivo.
load(__dirname + "/comune.js");
const NOME = "OP7";
const id = nome => {
  const trovati = db.players.find({name: nome}, {_id: 1}).limit(2).toArray();
  if (trovati.length !== 1) throw new Error("Giocatore non identificato univocamente: " + nome);
  return trovati[0]._id;
};
const DA = id("Domenico Berardi"), A = id("Harry Kane");
const pipeline = [
  { $match: { _id: DA } },
  { $graphLookup: { from: "passes", startWith: "$_id", connectFromField: "to", connectToField: "from",
                    as: "rete", maxDepth: 14, depthField: "passo" } },
  { $project: { "rete.from": 1, "rete.to": 1, "rete.passo": 1 } }
];
const esegui = () => {
  const rete = db.players.aggregate(pipeline, { allowDiskUse: true }).next().rete;
  const arrivi = new Map();
  for (const r of rete) if (!arrivi.has(r.to) || Number(r.passo) < arrivi.get(r.to).passo) arrivi.set(r.to, { da: r.from, passo: Number(r.passo) });
  const cammino = [A];
  while (cammino[0] !== DA && cammino.length <= 15 && arrivi.has(cammino[0])) {
    const precedente = arrivi.get(cammino[0]).da;
    if (cammino.includes(precedente)) break;
    cammino.unshift(precedente);
  }
  if (cammino[0] !== DA || cammino.length > 16) return { passaggi: null, ids: [], catena: [], letti: rete.length };
  const nomi = new Map(db.players.find({ _id: { $in: cammino } }, { name: 1 }).toArray().map(p => [p._id, p.name]));
  return { passaggi: cammino.length - 1, ids: cammino, catena: cammino.map(i => nomi.get(i)), letti: rete.length };
};
const spiega = () => db.players.explain("executionStats").aggregate(pipeline);

avvia({ nome: NOME, collezione: "players", pipeline, esegui, spiega, mostra: r => {
  print(r.passaggi === null ? "nessun cammino entro 15 passaggi" : `${r.passaggi} passaggi: ${r.catena.join(" -> ")}`);
  print(`collegamenti restituiti da $graphLookup: ${r.letti}`);
} });
