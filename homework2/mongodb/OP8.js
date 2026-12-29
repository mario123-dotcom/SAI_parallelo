// OP8 - Quanti allenatori separano Berardi e Kane, due Under 23 del 2015/16.
// Due giocatori sono vicini se lo stesso allenatore li ha guidati entrambi: in una partita del 2015/16 o nello stesso club nello stesso periodo.
// Le coppie sono in allenatori_giocatore, creata da 00_allenatori.js.
// Ricerca per nome: nel dataset non ci sono omonimi; se ce ne fossero, servirebbe l'id.
load(__dirname + "/comune.js");
const NOME = "OP8", COLLEZIONE = "allenatori_giocatore";
const DA = "Domenico Berardi", A = "Harry Kane";
const MASSIMO = 5;   // allenatori al massimo, come ALLENATO_DA*..10

// Ricerca per livelli nell'applicazione: parte dai due giocatori e si ferma appena i due lati hanno un allenatore in comune.
// Ogni livello e' una query, e si allarga sempre il lato con meno allenatori da seguire.
let query = [];
const cerca = (collezione, filtro, campi = {}) => { query.push([collezione, filtro]); return db[collezione].find(filtro, campi).toArray(); };
const esegui = () => {
  query = [];
  const estremi = cerca(COLLEZIONE, { nome: { $in: [DA, A] } });
  // giocatori: da quale allenatore ci si arriva; allenatori: da quale giocatore; fronte: allenatori dell'ultimo livello
  const lati = [DA, A].map(nome => {
    const g = estremi.find(x => x.nome === nome);
    return { giocatori: new Map([[g._id, { nome, da: null }]]), allenatori: new Map(g.allenatori.map(c => [c, g._id])), fronte: g.allenatori };
  });
  let allenatori = 1, comune;
  while ((comune = lati[0].fronte.find(c => lati[1].fronte.includes(c))) === undefined) {
    const lato = lati[0].fronte.length <= lati[1].fronte.length ? lati[0] : lati[1];
    if (!lato.fronte.length || ++allenatori > MASSIMO) return null;
    const nuovi = [];
    for (const g of cerca(COLLEZIONE, { allenatori: { $in: lato.fronte } })) {
      if (lato.giocatori.has(g._id)) continue;
      lato.giocatori.set(g._id, { nome: g.nome, da: g.allenatori.find(c => lato.fronte.includes(c)) });
      for (const c of g.allenatori) if (!lato.allenatori.has(c)) { lato.allenatori.set(c, g._id); nuovi.push(c); }
    }
    lato.fronte = nuovi;
  }
  // dall'allenatore in comune si torna indietro verso i due giocatori
  const [inizio, fine] = lati.map(lato => {
    const passi = [];
    for (let c = comune; c !== null;) {
      const id = lato.allenatori.get(c), g = lato.giocatori.get(id);
      passi.push([id, g.nome]);
      if ((c = g.da) !== null) passi.push([c]);
    }
    return passi;
  });
  const passi = [...inizio.reverse(), [comune], ...fine], ids = passi.map(p => p[0]);
  const nomi = new Map(cerca("coaches", { _id: { $in: ids.filter((_, i) => i % 2) } }, { name: 1 }).map(c => [c._id, c.name]));
  return { allenatori, catena: passi.map(([id, nome]) => nome ?? nomi.get(id)), ids };
};

// Alternativa in una sola query: $graphLookup parte da un lato solo e non si ferma all'arrivo, quindi visita tutta la rete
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

// explain di tutte le query della ricerca per livelli e di $graphLookup
const spiega = () => ({ livelli: query.map(([collezione, filtro]) => db[collezione].find(filtro).explain("executionStats")),
                        graphLookup: db[COLLEZIONE].explain("executionStats").aggregate(pipeline) });
const riga = r => r ? `${r.allenatori} allenatori: ${r.catena.join(" -> ")}` : `nessun cammino entro ${MASSIMO} allenatori`;
avvia({ nome: NOME, collezione: COLLEZIONE, pipeline, esegui, spiega, mostra: r => {
  print(`per livelli, ${query.length} query: ${riga(r)}`);
  print(`$graphLookup: ${riga(db[COLLEZIONE].aggregate(pipeline).toArray()[0])}`);
} });
