// xG medio dei tiri di Kane e Berardi e dei tiri dei compagni, nelle partite che hanno giocato (rigori esclusi).
// Sola lettura. La squadra di chi tira si ricava da appearances, con partita e giocatore.
// Uso: mongosh dms_giovani --quiet homework2/mongodb/verifica_xg_medio.js
for (const nome of ["Harry Kane", "Domenico Berardi"]) {
  const id = db.players.findOne({ name: nome }, { _id: 1 })._id;
  const giocate = db.appearances.find({ player_id: id, minutes: { $gt: 0 } }, { match_id: 1, team_id: 1 }).toArray();
  const partite = { $in: giocate.map(p => p.match_id) };
  const squadra = new Map(giocate.map(p => [p.match_id, p.team_id]));
  const compagni = new Set(db.appearances.find({ match_id: partite }, { match_id: 1, team_id: 1, player_id: 1 }).toArray()
    .filter(p => p.player_id !== id && p.team_id === squadra.get(p.match_id)).map(p => `${p.match_id}-${p.player_id}`));
  const tiri = db.tiri.find({ match_id: partite }, { match_id: 1, player_id: 1, xg: 1 }).toArray();
  const media = t => `${(t.reduce((s, x) => s + x.xg, 0) / t.length).toFixed(3)} su ${t.length} tiri`;
  print(`${nome}, ${giocate.length} partite: ${media(tiri.filter(t => t.player_id === id))}; ` +
        `compagni ${media(tiri.filter(t => compagni.has(`${t.match_id}-${t.player_id}`)))}`);
}
