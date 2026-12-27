#!/usr/bin/env python3
"""
Update su array annidati e delete: due errori delle fonti.

1. Rafael Marquez: StatsBomb lo indica come allenatore del Verona (22/08/2015), ma in quella
   partita ha giocato 94 minuti. $pull da home/away.managers, ricalcolo di teams.manager_spells,
   delete da `coaches` solo se nessun documento lo cita piu'.
2. Giovanni Bosi: la voce "Palermo 2016" passa da playing_career a coaching_career
   ($pull e $push nello stesso update).

Ogni correzione e' una transazione: richiede un replica set. L'import esclude gia' Marquez, quindi
sul database appena importato la prima correzione non trova nulla da cancellare. --demo la mostra su
un database temporaneo in cui l'errore della fonte e' reintrodotto, eliminato alla fine.

Uso: python3 crud/03_correzioni_array.py [--demo]
"""

import argparse
import json
import sys
from pathlib import Path
from uuid import uuid4

from pymongo.errors import PyMongoError
from pymongo.write_concern import WriteConcern

from comune import connect, rebuild_manager_spells

ROOT = Path(__file__).resolve().parent.parent
MATCH, VERONA, MARQUEZ_COACH, MARQUEZ_PLAYER = 3878541, 226, 1002096, 5558
BOSI = 1002924


def in_transaction(db, work):
    with db.client.start_session() as session:
        return session.with_transaction(work, write_concern=WriteConcern("majority"))


def remove_marquez(db):
    m = db.matches.find_one({"_id": MATCH}, {"home": 1, "away": 1, "lineups": {"$elemMatch": {"player_id": MARQUEZ_PLAYER}}})
    if m is None:
        raise ValueError(f"Partita {MATCH} non trovata")
    print(f"Partita {MATCH}: {m['home']['name']} - {m['away']['name']}")
    print(f"  allenatori casa: {[c['name'] for c in m['home']['managers']]}")
    for played in m.get("lineups") or []:
        print(f"  {played['name']} in formazione: titolare={played['started']}, {played['minutes']} minuti")

    def work(session):
        pulled = db.matches.update_one({"_id": MATCH},
                                       {"$pull": {"home.managers": {"coach_id": MARQUEZ_COACH},
                                                  "away.managers": {"coach_id": MARQUEZ_COACH}}}, session=session)
        spells = rebuild_manager_spells(db, VERONA, session=session)
        refs = (db.matches.count_documents({"$or": [{"home.managers.coach_id": MARQUEZ_COACH},
                                                    {"away.managers.coach_id": MARQUEZ_COACH}]}, session=session)
                + db.teams.count_documents({"manager_spells.coach_ids": MARQUEZ_COACH}, session=session))
        if refs:   # l'eccezione annulla anche il $pull e il ricalcolo
            raise ValueError(f"l'allenatore {MARQUEZ_COACH} e' ancora citato in {refs} documenti")
        return pulled, spells, db.coaches.delete_one({"_id": MARQUEZ_COACH}, session=session).deleted_count

    pulled, spells, deleted = in_transaction(db, work)
    print(f"UPDATE $pull matches.managers: matched {pulled.matched_count}, modified {pulled.modified_count}")
    print("UPDATE teams.manager_spells ricalcolato:",
          [(s["names"], f"{s['from']:%d/%m}-{s['to']:%d/%m}", s["matches"]) for s in spells])
    print(f"DELETE coaches {MARQUEZ_COACH}: {deleted} cancellato (nessun riferimento rimasto)")
    return deleted


def move_bosi(db):
    def work(session):
        c = db.coaches.find_one({"_id": BOSI, "playing_career.club": "Palermo FC"},
                                {"playing_career": {"$elemMatch": {"club": "Palermo FC"}}}, session=session)
        if c is None:
            return None
        wrong = c["playing_career"][0]
        return db.coaches.update_one(
            {"_id": BOSI},
            {"$pull": {"playing_career": {"club_qid": wrong["club_qid"], "start": wrong["start"]}},
             "$push": {"coaching_career": {"$each": [{
                 "club_qid": wrong["club_qid"], "club": wrong["club"], "start": wrong["start"], "end": wrong["end"],
                 "source": ["correzione manuale: Wikidata lo riporta come squadra da giocatore (P54)"]}],
                 "$sort": {"start": 1}}}}, session=session).modified_count

    modified = in_transaction(db, work)
    if modified is None:
        print(f"UPDATE coaches {BOSI}: gia' corretto, nulla da fare")
    else:
        print(f"UPDATE coaches {BOSI} $pull playing_career + $push coaching_career: modified {modified}")
    b = db.coaches.find_one({"_id": BOSI}, {"name": 1, "coaching_career": 1})
    if b:
        print(f"  {b['name']} coaching_career: "
              f"{[(x['club'], x['start'].year if x['start'] else None) for x in b['coaching_career']]}")


def demo(source):
    """Copia le partite del Verona in un database temporaneo, rimette l'errore e lo corregge."""
    matches = list(source.matches.find({"$or": [{"home.team_id": VERONA}, {"away.team_id": VERONA}]}))
    team = source.teams.find_one({"_id": VERONA})
    if not matches or team is None:
        print("Servono le partite e la squadra del Verona: eseguire prima l'import")
        return 2
    for m in matches:
        if m["_id"] == MATCH:
            m["home"]["managers"].append({"coach_id": MARQUEZ_COACH, "name": "Rafael Márquez Álvarez"})
    schemas = json.loads((ROOT / "schema" / "validators.json").read_text(encoding="utf-8"))
    db = source.client[f"dms_demo_delete_{uuid4().hex}"]
    try:
        for name in ("matches", "teams", "coaches"):
            db.create_collection(name, validator={"$jsonSchema": schemas[name]})
        db.matches.insert_many(matches)
        db.teams.insert_one(team)
        db.coaches.insert_one({"_id": MARQUEZ_COACH, "name": "Rafael Márquez Álvarez", "teams_2015_16": [VERONA],
                               "wikidata": {"status": "non trovato", "qid": None},
                               "coaching_career": [], "playing_career": []})
        rebuild_manager_spells(db, VERONA)
        print("DEMO su database temporaneo, con l'errore della fonte reintrodotto")
        return 0 if remove_marquez(db) == 1 else 1
    finally:
        source.client.drop_database(db.name)
        print("Database temporaneo eliminato")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    args, _ = ap.parse_known_args()
    db = connect()
    try:
        if args.demo:
            return demo(db)
        remove_marquez(db)
        move_bosi(db)
    except (PyMongoError, ValueError) as error:
        print(f"Correzione annullata: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
