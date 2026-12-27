// OP8 - Catena di carriera piu' corta tra Berardi e Kane, gli stessi due Under 23 di OP7: li uniscono i club
// in cui hanno giocato, su tutta la carriera e non solo nel 2015/16.
// Contano solo le voci con almeno una presenza. Essere passati dallo stesso club non vuol dire averci giocato insieme.
// $graphLookup non puo' controllare club e presenze sulla STESSA voce dell'array career:
// la ricerca si fa nell'applicazione, con una query $elemMatch per ogni livello.
// Per questo non c'e' un unico explain: si salva quello della query di un livello e si conta il numero di query.
load(__dirname + "/comune.js");
const NOME = "OP8";
const nazionale = v => v.national_team && !["Q1051147", "Q6048161"].includes(v.club_qid);
const giocate = p => p.career.filter(v => v.apps > 0 && !nazionale(v));
const esegui = () => {
  const campi = { name: 1, career: 1 };
  const a = db.players.findOne({ name: "Domenico Berardi" }, campi), b = db.players.findOne({ name: "Harry Kane" }, campi);
  const visti = new Map([[a._id, null]]), clubVisti = new Set();
  let livello = [a], query = 2, club = 0;
  while (livello.length && club < 6 && !visti.has(b._id)) {
    const nuovi = new Map();
    for (const p of livello) for (const v of giocate(p)) if (!clubVisti.has(v.club_qid)) { clubVisti.add(v.club_qid); nuovi.set(v.club_qid, [p, v.club, v.club_qid]); }
    if (!nuovi.size) break;
    club++; query++;
    const trovati = db.players.find({ career: { $elemMatch: { club_qid: { $in: [...nuovi.keys()] }, apps: { $gt: 0 } } } }, campi).toArray();
    livello = trovati.filter(p => !visti.has(p._id));
    for (const p of livello) { const v = giocate(p).find(x => nuovi.has(x.club_qid)); if (v) visti.set(p._id, { nome: p.name, da: nuovi.get(v.club_qid) }); }
    livello = livello.filter(p => visti.has(p._id));
  }
  if (!visti.has(b._id)) return null;
  const catena = [b.name], ids = [b._id];
  for (let x = visti.get(b._id); x; x = visti.get(x.da[0]._id)) {
    catena.unshift(x.da[0].name, x.da[1]);
    ids.unshift(x.da[0]._id, x.da[2]);
  }
  return { club_intermedi: club, query, catena, ids };
};

// explain della query del primo livello: le altre hanno la stessa forma, con piu' club nella lista $in
const spiega = () => {
  const club = giocate(db.players.findOne({ name: "Domenico Berardi" })).map(v => v.club_qid);
  return db.players.find({ career: { $elemMatch: { club_qid: { $in: club }, apps: { $gt: 0 } } } }, { name: 1, career: 1 }).explain("executionStats");
};
avvia({ nome: NOME, collezione: "players", esegui, spiega, mostra: r => {
  print(r ? `${r.club_intermedi} club intermedi: ${r.catena.join(" -> ")}` : "nessun cammino entro 6 club");
  if (r) print(`query eseguite: ${r.query}`);
} });
