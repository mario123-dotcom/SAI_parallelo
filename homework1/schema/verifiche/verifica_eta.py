#!/usr/bin/env python3
"""Verifica delle eta', in sola lettura e senza dati grezzi.

  - appearances.age_at_match coincide con l'eta' ricalcolata da players.wikidata.dob;
  - events.player.age ed events.player.u23 coincidono con la presenza corrispondente.

Gli eventi sono letti in streaming. Eseguire senza scritture concorrenti.
Salva l'esito in schema/verifiche/verifica_eta_output.json. Exit code: 0 senza differenze, 1 se ce ne sono.

Uso: python3 schema/verifiche/verifica_eta.py [--uri ...] [--db dms_giovani]
"""
import argparse
import importlib.util
import sys
from pathlib import Path
from datetime import datetime, timezone
from bson import json_util
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "schema" / "verifiche" / "verifica_eta_output.json"
MAX_ESEMPI = 20  # per tipo di differenza; i conteggi sono completi
spec = importlib.util.spec_from_file_location("transform", ROOT / "import" / "04_transform.py")
transform = importlib.util.module_from_spec(spec)
spec.loader.exec_module(transform)


def inspect(db):
    """Restituisce documenti controllati, conteggi delle differenze ed esempi."""
    counts = {"presenze_senza_giocatore": 0, "presenze_con_eta_errata": 0,
              "eventi_senza_presenza": 0, "eventi_non_allineati": 0}
    examples = {k: [] for k in counts}

    def add(kind, example):
        counts[kind] += 1
        if len(examples[kind]) < MAX_ESEMPI:
            examples[kind].append(example)

    players = {d["_id"]: d.get("wikidata", {}).get("dob") for d in db.players.find({}, {"wikidata.dob": 1})}
    ages = {}  # (partita, giocatore) -> eta' nella presenza
    for a in db.appearances.find({}, {"match_id": 1, "player_id": 1, "match_date": 1, "age_at_match": 1}):
        ages[a["match_id"], a["player_id"]] = a["age_at_match"]
        if a["player_id"] not in players:
            add("presenze_senza_giocatore", {"_id": a["_id"], "player_id": a["player_id"]})
            continue
        age = transform.age_at(players[a["player_id"]], a["match_date"])
        if a["age_at_match"] != age:
            add("presenze_con_eta_errata", {"_id": a["_id"], "trovata": a["age_at_match"], "attesa": age})

    n = with_player = 0
    for e in db.events.find({}, {"match_id": 1, "player.id": 1, "player.age": 1, "player.u23": 1}, batch_size=5000):
        n += 1
        if n % 500000 == 0:
            print(f"  {n:,} eventi verificati", flush=True)
        p = e.get("player")
        if not p:
            continue
        with_player += 1
        key = (e["match_id"], p["id"])
        if key not in ages:
            add("eventi_senza_presenza", {"_id": e["_id"], "match_id": key[0], "player_id": key[1]})
            continue
        age = ages[key]
        expected = {"age": age, "u23": age < 23 if age is not None else None}
        found = {"age": p.get("age"), "u23": p.get("u23")}
        if found != expected:
            add("eventi_non_allineati", {"_id": e["_id"], "trovati": found, "attesi": expected})
    checked = {"players": len(players), "appearances": len(ages), "events": n, "events_con_giocatore": with_player}
    return checked, counts, examples


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--uri", default="mongodb://localhost:27017")
    p.add_argument("--db", default="dms_giovani")
    args = p.parse_args()
    db = MongoClient(args.uri, serverSelectionTimeoutMS=5000)[args.db]
    checked, counts, examples = inspect(db)
    total = sum(counts.values())
    print(f"Documenti controllati: {checked}; differenze: {total} {counts}", flush=True)
    report = {"database": db.name, "utc": datetime.now(timezone.utc), "documenti_controllati": checked,
              "differenze": counts, "esempi": examples, "esito": "ok" if not total else "differenze trovate"}
    OUTPUT.write_text(json_util.dumps(report, indent=1), encoding="utf-8")
    return int(total > 0)


if __name__ == "__main__":
    sys.exit(main())
