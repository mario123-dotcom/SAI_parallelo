#!/usr/bin/env python3
"""Verifica delle copie dei nomi rispetto a players.name, in sola lettura e senza dati grezzi.

Gli eventi sono letti in streaming. Eseguire senza scritture concorrenti.
Salva l'esito in schema/verifiche/verifica_nomi_output.json. Exit code: 0 senza differenze, 1 se ce ne sono.

Uso: python3 schema/verifiche/verifica_nomi.py [--uri ...] [--db dms_giovani]
"""
import argparse
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from bson import json_util
from pymongo import MongoClient
ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "schema" / "verifiche" / "verifica_nomi_output.json"
MAX_ESEMPI = 20  # i conteggi sono completi
sys.path.insert(0, str(ROOT / "crud"))
from nomi import canonical_names, changes, references

PROJECTIONS = {
    "matches": {"lineups.player_id": 1, "lineups.name": 1},
    "appearances": {"player_id": 1, "player_name": 1},
    "events": {"player.id": 1, "player.name": 1, "pass.recipient.id": 1, "pass.recipient.name": 1,
               "substitution.replacement.id": 1, "substitution.replacement.name": 1,
               "tactics.lineup.player.id": 1, "tactics.lineup.player.name": 1,
               "shot.freeze_frame.player.id": 1, "shot.freeze_frame.player.name": 1},
}


def inspect(db):
    names = canonical_names(db)
    corrections, checked, counts, players, unknown = [], {}, Counter(), Counter(), Counter()
    for collection, projection in PROJECTIONS.items():
        n = 0
        for doc in db[collection].find({}, projection, batch_size=5000):
            n += 1
            for _, ref, id_key, _ in references(collection, doc):
                pid = ref.get(id_key)
                if pid not in names:
                    unknown[collection] += 1
            diff = changes(collection, doc, names)
            if diff:
                corrections.append({"collection": collection, "_id": doc["_id"], "campi": diff})
                counts[collection] += len(diff)
                players.update(d["player_id"] for d in diff)
            if collection == "events" and n % 500000 == 0:
                print(f"  {n:,} eventi verificati, {counts[collection]} copie discordanti", flush=True)
        checked[collection] = n
    return corrections, checked, dict(counts), dict(players), dict(unknown)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--uri", default="mongodb://localhost:27017")
    p.add_argument("--db", default="dms_giovani")
    args = p.parse_args()
    db = MongoClient(args.uri, serverSelectionTimeoutMS=5000)[args.db]
    rows, checked, fields, players, unknown = inspect(db)
    counts = dict(Counter(r["collection"] for r in rows))
    print(f"Documenti controllati: {checked}; documenti discordanti: {counts}; campi: {fields}; giocatori: {players}; ID senza profilo: {unknown}", flush=True)
    ok = not rows and not unknown
    report = {"database": db.name, "utc": datetime.now(timezone.utc), "documenti_controllati": checked,
              "documenti_discordanti": counts, "campi_discordanti": fields,
              "giocatori_coinvolti": {str(k): v for k, v in players.items()}, "riferimenti_senza_profilo": unknown,
              "esempi": rows[:MAX_ESEMPI], "esito": "ok" if ok else "differenze trovate"}
    OUTPUT.write_text(json_util.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    return int(not ok)


if __name__ == "__main__":
    sys.exit(main())
