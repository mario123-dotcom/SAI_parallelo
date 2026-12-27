#!/usr/bin/env python3
"""Test di integrazione OP5/OP6 su MongoDB replica set, senza dati StatsBomb.

Usa i validatori reali e un database temporaneo con nome casuale, eliminato alla fine.
Uso: python3 crud/test_coerenza_op5_op6.py [--uri mongodb://localhost:27017]
"""

import argparse
import importlib.util
import json
from datetime import date, datetime, timezone
from pathlib import Path
from uuid import uuid4

from pymongo import MongoClient
from pymongo.errors import BulkWriteError

ROOT = Path(__file__).resolve().parent.parent


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "crud" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


reload_match = load_script("01_carica_partita").reload_match
sync_match = load_script("04_upsert_giocatore").sync_match

COLLECTIONS = ("matches", "events", "appearances", "players", "teams", "coaches")
D = datetime(2016, 1, 1, tzinfo=timezone.utc)
SEASON = {"competition": "Serie A", "season": "2015/2016"}


def fixture(mid, pids, minutes=60):
    formation = [{"team_id": 1 if i < 11 else 2, "team": "A" if i < 11 else "B",
                  "player_id": pid, "name": f"Giocatore {pid}", "country": "Italy",
                  "started": True, "minutes": minutes, "positions": [{"position": "Center Forward"}]}
                 for i, pid in enumerate(pids)]
    match = {"_id": mid, "match_date": D.replace(day=mid - 1000), **SEASON,
             "home": {"team_id": 1, "name": "A", "score": 0, "managers": [{"coach_id": 1, "name": "Coach A"}]},
             "away": {"team_id": 2, "name": "B", "score": 0, "managers": [{"coach_id": 2, "name": "Coach B"}]},
             "lineups": formation}
    events = [{"_id": f"{mid}-{pid}", "match_id": mid, "match_date": match["match_date"], **SEASON,
               "index": i + 1, "period": 1, "minute": 10, "second": 0, "type": "Ball Recovery",
               "team": {"id": 1 if i < 11 else 2, "name": "A" if i < 11 else "B"},
               "possession_team": {"id": 1, "name": "A"},
               "location": [60, 40], "player": {"id": pid, "name": f"Giocatore {pid}", "age": 42, "u23": False}}
              for i, pid in enumerate(pids)]
    return match, events


def snapshot():
    links, people = {"players": {}}, {}
    for pid in (1, 2, 3, 44):
        qid = f"Q{pid}"
        links["players"][str(pid)] = {"qid": qid, "status": "abbinato", "method": "test"}
        people[qid] = {"label": f"Giocatore {pid}", "dob": date(1996, 1, 1), "citizenship": {"Italy"},
                       "positions": set(), "height": None, "birthplace": None, "birth_coord": None,
                       "transfermarkt": None}
    return links, people, {}


def state(db):
    return {name: list(db[name].find().sort("_id", 1)) for name in COLLECTIONS}


def totals(db, pid):
    return db.players.find_one({"_id": pid})["season_totals"]


def run(db):
    schemas = json.loads((ROOT / "schema" / "validators.json").read_text(encoding="utf-8"))
    for name in COLLECTIONS:
        db.create_collection(name, validator={"$jsonSchema": schemas[name]},
                             validationLevel="strict", validationAction="error")
    for tid, label in ((1, "A"), (2, "B")):
        db.teams.insert_one({"_id": tid, "name": label, **SEASON,
                             "manager_spells": [{"coach_ids": [tid], "names": [f"Coach {label}"],
                                                 "from": D, "to": D, "matches": 1}]})

    snap = snapshot()
    # Partita il 1 gennaio 2016, compleanno il 2 gennaio: non ancora 23 anni.
    snap[1]["Q1"]["dob"] = date(1993, 1, 2)
    first, e1 = fixture(1001, list(range(1, 23)))
    second, e2 = fixture(1002, [2, *range(23, 44)])
    reload_match(db, first, e1, snap)
    reload_match(db, second, e2, snap)
    assert totals(db, 2) == {"minutes": 120.0, "appearances": 2, "starts": 2}
    assert totals(db, 1)["minutes"] == 60
    assert db.appearances.find_one({"_id": "1001-1"})["age_at_match"] == 22.99
    assert db.events.find_one({"_id": "1001-1"})["player"]["u23"] is True
    sync_match(db, 1001, snap)
    assert db.appearances.find_one({"_id": "1001-1"})["age_at_match"] == 22.99
    assert db.events.find_one({"_id": "1001-1"})["player"]["u23"] is True
    assert [(c["_id"], c["name"], c["teams_2015_16"]) for c in db.coaches.find().sort("_id", 1)] == [
        (1, "Coach A", [1]), (2, "Coach B", [2])]
    print("OK: inserimento atomico di partite, giocatori e allenatori")

    # Una correzione del nome non deve essere persa al ricaricamento dei dati originali.
    from copy import deepcopy
    from nomi import changes
    canonical = "Giocatore Due - nome corretto"
    db.players.update_one({"_id": 2}, {"$set": {"name": canonical}})
    old_ref = {"id": 2, "name": "Giocatore 2"}
    e2[0]["player"] = {**e2[0]["player"], **old_ref}
    e2[1]["type"] = "Pass"
    e2[1]["pass"] = {"recipient": dict(old_ref), "end_location": [65, 40]}
    e2[2]["type"] = "Substitution"
    e2[2]["substitution"] = {"replacement": dict(old_ref)}
    e2[3]["type"] = "Starting XI"
    e2[3]["tactics"] = {"lineup": [{"player": dict(old_ref)}]}
    e2[4]["type"] = "Shot"
    e2[4]["shot"] = {"statsbomb_xg": 0.1, "end_location": [120, 40], "freeze_frame": [{"player": dict(old_ref)}]}
    original_match, original_events = deepcopy(second), deepcopy(e2)
    reload_match(db, second, e2, snap)
    sync_match(db, 1001, snap)
    assert second == original_match and e2 == original_events  # nessuna mutazione degli input
    assert db.players.find_one({"_id": 2})["name"] == canonical
    for mid in (1001, 1002):
        assert db.appearances.find_one({"_id": f"{mid}-2"})["player_name"] == canonical
        assert not changes("matches", db.matches.find_one({"_id": mid}), {2: canonical})
        assert not any(changes("events", e, {2: canonical}) for e in db.events.find({"match_id": mid}))
    saved = state(db)
    # Anche la propagazione manuale su arrayFilters deve essere coerente e atomica.
    db.events.update_one({"_id": e2[4]["_id"]}, {"$set": {"shot.freeze_frame.0.player.name": "Nome non allineato"}})
    propagate = load_script("05_coerenza_nomi").propagate_player_name
    with db.client.start_session() as session:
        session.with_transaction(lambda tx: propagate(db, 2, session=tx))
    assert state(db) == saved
    reload_match(db, second, e2, snap)
    assert state(db) == saved
    print("OK: nome canonico conservato da OP5/OP6 anche in passaggi, sostituzioni, tattiche e freeze frame; retry idempotente")

    corrected, corrected_events = fixture(1001, [44, 45, *range(3, 23)], minutes=90)
    # Una variazione della data Wikidata non deve riscrivere il DOB gia' inserito.
    snap[1]["Q3"]["dob"] = date(1980, 1, 1)
    reload_match(db, corrected, corrected_events, snap)
    assert totals(db, 1) == {"minutes": 0, "appearances": 0, "starts": 0}
    assert db.players.find_one({"_id": 1})["teams_2015_16"] == []
    assert totals(db, 2) == {"minutes": 60.0, "appearances": 1, "starts": 1}
    assert totals(db, 3)["minutes"] == 90
    assert totals(db, 44)["minutes"] == 90
    assert db.players.find_one({"_id": 45})["wikidata"]["status"] == "non trovato"
    assert db.players.find_one({"_id": 3})["wikidata"]["dob"].year == 1996
    assert db.appearances.count_documents({"match_id": 1001}) == 22
    for pid in (3, 44, 45):
        app = db.appearances.find_one({"_id": f"1001-{pid}"})
        event = db.events.find_one({"_id": f"1001-{pid}"})
        age = app["age_at_match"]
        assert event["player"]["age"] == age
        assert event["player"]["u23"] == (True if pid != 45 else None)
    assert db.events.find_one({"_id": "1001-1"}) is None
    print("OK: ricarica, rimozioni, nuovi profili, DOB immutabile e allineamento eta'")

    committed = state(db)
    reload_match(db, corrected, corrected_events, snap)
    assert state(db) == committed
    print("OK: idempotenza della ricarica")

    # Cambio di allenatore: il nuovo viene creato, il vecchio resta ma perde la squadra;
    # una correzione manuale del profilo sopravvive alla ricarica.
    db.coaches.update_one({"_id": 1}, {"$set": {"name": "Coach A corretto"}})
    changed = deepcopy(corrected)
    changed["home"]["managers"] = [{"coach_id": 7, "name": "Coach nuovo"}]
    changed2 = deepcopy(second)
    changed2["home"]["managers"] = [{"coach_id": 7, "name": "Coach nuovo"}]
    reload_match(db, changed, corrected_events, snap)
    reload_match(db, changed2, e2, snap, {7: {"_id": 7, "name": "Coach nuovo", "country": "Italy"}})
    assert db.coaches.find_one({"_id": 7})["teams_2015_16"] == [1]
    assert db.coaches.find_one({"_id": 1})["teams_2015_16"] == []
    assert db.coaches.find_one({"_id": 1})["name"] == "Coach A corretto"
    committed = state(db)
    corrected = changed
    print("OK: allenatori sincronizzati da OP5, profili corretti conservati")

    invalid, invalid_events = fixture(1001, [46, 45, *range(3, 23)], minutes=100)
    invalid_events[-1]["location"] = [130, 40]  # errore dopo l'upsert e rebuild_appearances
    try:
        reload_match(db, invalid, invalid_events, snap)
    except BulkWriteError as error:
        assert any(e.get("code") == 121 for e in error.details.get("writeErrors", []))
    else:
        raise AssertionError("Il validatore avrebbe dovuto rifiutare l'evento")
    assert state(db) == committed
    print("OK: rollback completo dopo errore del validatore, incluse le modifiche OP6")

    # Errore tardivo: alcune squadre sono gia' state ricalcolate quando manca la terza.
    invalid, invalid_events = fixture(1001, [46, 45, *range(3, 23)], minutes=100)
    invalid["home"]["managers"] = [{"coach_id": 9, "name": "Coach diverso"}]
    invalid["away"]["team_id"] = 99
    for row in invalid["lineups"]:
        if row["team_id"] == 2:
            row["team_id"] = 99
    try:
        reload_match(db, invalid, invalid_events, snap)
    except ValueError as error:
        assert "Squadra 99 assente" in str(error)
    else:
        raise AssertionError("Il controllo dei periodi in panchina avrebbe dovuto fallire")
    assert state(db) == committed
    print("OK: rollback anche dei periodi in panchina dopo un errore tardivo")

    db.players.update_one({"_id": 44}, {"$set": {"season_totals.minutes": 1}})
    db.appearances.update_one({"_id": "1001-44"}, {"$set": {"age_at_match": None}})
    db.events.update_one({"_id": "1001-44"}, {"$set": {"player.age": None, "player.u23": None}})
    sync_match(db, 1001, snap)
    assert state(db) == committed
    print("OK: OP6 autonomo ripara totali ed eta' in una transazione")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--uri", default="mongodb://localhost:27017")
    args = ap.parse_args()
    with MongoClient(args.uri, serverSelectionTimeoutMS=5000) as client:
        hello = client.admin.command("hello")
        if not hello.get("setName") or not hello.get("isWritablePrimary"):
            raise RuntimeError("Serve un replica set con primary scrivibile")
        name = f"dms_test_op5_op6_{uuid4().hex}"
        try:
            run(client[name])
        finally:
            client.drop_database(name)
    print("Tutti i test superati; database temporaneo eliminato.")


if __name__ == "__main__":
    main()
