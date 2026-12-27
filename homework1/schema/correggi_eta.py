#!/usr/bin/env python3
"""Migrazione incrementale delle eta dalle date di nascita gia presenti nel DB.
Non richiede i dati grezzi. Default: audit; --applica aggiorna atomicamente
le presenze e gli eventi associati. Eseguire senza scritture concorrenti.
"""
import argparse
import importlib.util
import math
from pathlib import Path
from datetime import datetime, timezone
from bson import json_util
from pymongo import MongoClient
from pymongo.write_concern import WriteConcern

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("transform", ROOT / "import" / "04_transform.py")
transform = importlib.util.module_from_spec(spec)
spec.loader.exec_module(transform)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--uri", default="mongodb://localhost:27017")
    p.add_argument("--db", default="dms_giovani")
    p.add_argument("--applica", action="store_true")
    args = p.parse_args()
    db = MongoClient(args.uri, serverSelectionTimeoutMS=5000)[args.db]
    players = {d["_id"]: d.get("wikidata", {}).get("dob") for d in db.players.find({}, {"wikidata.dob": 1})}
    changes = []
    for a in db.appearances.find({}, {"match_id": 1, "player_id": 1, "match_date": 1, "age_at_match": 1}):
        if a["player_id"] not in players:
            raise ValueError(f"Giocatore mancante: {a['player_id']}")
        dob = players[a["player_id"]]
        age = transform.age_at(dob, a["match_date"])
        if a["age_at_match"] != age:
            q = {"match_id": a["match_id"], "player.id": a["player_id"]}
            old = list(db.events.find(q, {"player.age": 1, "player.u23": 1}))
            changes.append({"appearance": a["_id"], "match_id": a["match_id"], "player_id": a["player_id"],
                            "prima": a["age_at_match"], "dopo": age, "eventi_prima": old})
    count_events = sum(len(c["eventi_prima"]) for c in changes)
    print(f"Presenze da correggere: {len(changes)}, eventi associati: {count_events}", flush=True)
    if not args.applica or not changes:
        return
    report = {"database": db.name, "utc": datetime.now(timezone.utc), "presenze_modificate": len(changes),
              "eventi_associati": count_events, "stato": "backup prima del commit", "modifiche": changes}
    out = ROOT / "schema" / "correggi_eta_output.json"
    out.write_text(json_util.dumps(report, indent=1), encoding="utf-8")

    def write(session):
        ne = 0
        for row in changes:
            age = row["dopo"]
            r = db.appearances.update_one({"_id": row["appearance"], "age_at_match": row["prima"]},
                                          {"$set": {"age_at_match": age}}, session=session)
            if r.matched_count != 1:
                raise RuntimeError("Presenza modificata durante l'audit")
            q = {"match_id": row["match_id"], "player.id": row["player_id"]}
            r = db.events.update_many(q, {"$set": {"player.age": age, "player.u23": age < 23 if age is not None else None}},
                                      session=session)
            if r.matched_count != len(row["eventi_prima"]):
                raise RuntimeError("Eventi modificati durante l'audit")
            ne += r.modified_count
        return ne

    with db.client.start_session() as session:
        ne = session.with_transaction(write, write_concern=WriteConcern("majority"))
    report.update(stato="commit completato", eventi_modificati=ne)
    out.write_text(json_util.dumps(report, indent=1), encoding="utf-8")
    print(f"Commit completato: {len(changes)} presenze e {ne} eventi modificati", flush=True)


if __name__ == "__main__":
    main()
