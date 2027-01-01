// OP8 - Quanti allenatori separano Berardi e Kane, due Under 23 del 2015/16.
// Due giocatori sono vicini se lo stesso allenatore li ha guidati entrambi: in una partita del 2015/16 o nello stesso club nello stesso periodo.
// Le coppie sono in allenatori_giocatore, creata da 00_allenatori.js.
// Ricerca per nome: nel dataset non ci sono omonimi; se ce ne fossero, servirebbe l'id.
load(__dirname + "/comune.js");
const NOME = "OP8", COLLEZIONE = "allenatori_giocatore";
const DA = "Domenico Berardi", A = "Harry Kane";
const MASSIMO = 5;   // allenatori al massimo, come ALLENATO_DA*..10

// Una sola query, come in Neo4j. $graphLookup parte da un lato solo e non si ferma all'arrivo: visita tutta la rete
const pipeline = [
  { $match: { nome: DA } },
  { $graphLookup: { from: COLLEZIONE, startWith: "$allenatori", connectFromField: "allenatori", connectToField: "allenatori",
                    as: "rete", maxDepth: MASSIMO - 1, depthField: "passo" } },
  { $set: { arrivo: { $first: { $filter: { input: "$rete", cond: { $eq: ["$$this.nome", A] } } } } } },
  { $match: { arrivo: { $exists: true } } },
  // dall'arrivo si torna indietro: a ogni passo un giocatore piu' vicino alla partenza, con un allenatore in comune
  { $project: { giocatori: { $concatArrays: [[{ _id: "$_id", nome: "$nome", allenatori: "$allenatori" }],
      { $reduce: { input: { $reverseArray: { $range: [0, "$arrivo.passo"] } }, initialValue: ["$arrivo"],
        in: { $concatArrays: [[{ $first: { $filter: { input: "$rete", as: "g", cond: { $and: [{ $eq: ["$$g.passo", "$$this"] },
          { $ne: [{ $setIntersection: ["$$g.allenatori", { $first: "$$value.allenatori" }] }, []] }] } } } }], "$$value"] } } }] } } },
  { $set: { guide: { $map: { input: { $range: [1, { $size: "$giocatori" }] }, as: "i", in: { $min: { $setIntersection: [
      { $getField: { field: "allenatori", input: { $arrayElemAt: ["$giocatori", { $subtract: ["$$i", 1] }] } } },
      { $getField: { field: "allenatori", input: { $arrayElemAt: ["$giocatori", "$$i"] } } }] } } } } } },
  { $lookup: { from: "coaches", localField: "guide", foreignField: "_id", as: "nomi", pipeline: [{ $project: { name: 1 } }] } },
  // giocatori e allenatori alternati, come nel cammino di Neo4j
  { $set: { passi: { $reduce: { input: { $range: [0, { $size: "$guide" }] }, initialValue: [{ $first: "$giocatori" }],
      in: { $concatArrays: ["$$value", { $map: { input: { $filter: { input: "$nomi", as: "c", cond: { $eq: ["$$c._id", { $arrayElemAt: ["$guide", "$$this"] }] } } },
                                                in: { _id: "$$this._id", nome: "$$this.name" } } },
                            [{ $arrayElemAt: ["$giocatori", { $add: ["$$this", 1] }] }]] } } } } },
  { $project: { _id: 0, allenatori: { $size: "$guide" }, catena: "$passi.nome", ids: "$passi._id" } }
];

const esegui = () => db[COLLEZIONE].aggregate(pipeline).toArray();
const spiega = () => db[COLLEZIONE].explain("executionStats").aggregate(pipeline);

avvia({ nome: NOME, collezione: COLLEZIONE, pipeline, esegui, spiega, mostra: r =>
  print(r.length ? `${r[0].allenatori} allenatori: ${r[0].catena.join(" -> ")}` : `nessun cammino entro ${MASSIMO} allenatori`) });
