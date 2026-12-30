// OP2 - Profilo di giocatore e squadra. Tre domande, come nell'homework 1: anagrafica e carriera di Alessio Romagnoli (7458);
// i suoi passaggi in ordine cronologico, con gli eventi collegati; i tiri della Juventus (224) nel girone di ritorno.
load(__dirname + "/comune.js");
const NOME = "OP2", GIOCATORE = 7458, SQUADRA = 224;
const giorno = d => d ? d.toISOString().slice(0, 10) : null;
const cercaGiocatore = () => db.players.find({ _id: GIOCATORE }, { name: 1, nationality: 1, "wikidata.dob": 1, "wikidata.birthplace": 1, "season_totals.minutes": 1, career: 1 });
const cercaPassaggi = () => db.events.find({ "player.id": GIOCATORE, type: "Pass" }, { match_date: 1, minute: 1, second: 1, related_events: 1 })
  .sort({ match_date: 1, index: 1 });
// una sola ricerca per i collegati di tutti i passaggi
const cercaCollegati = passaggi => db.events.find({ _id: { $in: passaggi.flatMap(e => e.related_events ?? []) } }, { type: 1 });
const cercaTiri = () => db.events.find({ type: "Shot", "team.id": SQUADRA, match_date: { $gte: ISODate("2016-01-01") } },
  { match_date: 1, minute: 1, "player.name": 1, "shot.statsbomb_xg": 1, "shot.outcome": 1 }).sort({ match_date: 1, index: 1 });

const esegui = () => {
  const passaggi = cercaPassaggi().toArray();
  const tipo = new Map(cercaCollegati(passaggi).toArray().map(e => [e._id, e.type]));
  return {
    profilo: cercaGiocatore().toArray().map(g => ({
      giocatore: g.name, nazionalita: g.nationality, nascita: giorno(g.wikidata?.dob), luogo_nascita: g.wikidata?.birthplace ?? null,
      minuti: g.season_totals.minutes,
      carriera: g.career.map(v => ({ qid: v.club_qid, squadra: v.club, inizio: giorno(v.start), fine: giorno(v.end),
        prestito: v.loan, presenze: v.apps, gol: v.goals })) })),
    passaggi: passaggi.map(e => ({ data: giorno(e.match_date), minuto: e.minute, secondo: e.second,
      collegati: (e.related_events ?? []).filter(i => tipo.has(i)).map(i => tipo.get(i)) })),
    tiri: cercaTiri().toArray().map(e => ({ data: giorno(e.match_date), minuto: e.minute, giocatore: e.player.name,
      xg: e.shot.statsbomb_xg, gol: e.shot.outcome === "Goal" }))
  };
};
const spiega = () => ({
  profilo: cercaGiocatore().explain("executionStats"), passaggi: cercaPassaggi().explain("executionStats"),
  collegati: cercaCollegati(cercaPassaggi().toArray()).explain("executionStats"), tiri: cercaTiri().explain("executionStats")
});
const mostra = r => {
  r.profilo.forEach(g => print(JSON.stringify(g)));
  for (const parte of ["passaggi", "tiri"]) {
    print(`${parte}: ${r[parte].length}, i primi 5`);
    r[parte].slice(0, 5).forEach(d => print("  " + JSON.stringify(d)));
  }
};

avvia({ nome: NOME, collezione: "events", esegui, spiega, mostra });
