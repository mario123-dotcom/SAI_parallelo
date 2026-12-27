#!/usr/bin/env python3
"""Audit e migrazione delle copie dei nomi da players.name, senza dati grezzi.
Default: non modifica il database e salva l'esito in schema/verifica_nomi_output.json.
--applica salva un backup delle differenze e aggiorna in transazione solo i campi discordanti; eseguire senza scritture concorrenti.
"""
import argparse
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from bson import json_util
from pymongo import MongoClient, UpdateOne
from pymongo.write_concern import WriteConcern
ROOT = Path(__file__).resolve().parents[1]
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


def apply_corrections(db, corrections):
    """Commit unico, fallisce se i valori letti sono stati modificati."""
    def write(session):
        modified = 0
        for collection in PROJECTIONS:
            ops = []
            for row in corrections:
                if row["collection"] != collection:
                    continue
                old = {c["path"]: c["prima"] for c in row["campi"]}
                new = {c["path"]: c["dopo"] for c in row["campi"]}
                ops.append(UpdateOne({"_id": row["_id"], **old}, {"$set": new}))
            if ops:
                r = db[collection].bulk_write(ops, ordered=True, session=session)
                if r.matched_count != len(ops) or r.modified_count != len(ops):
                    raise RuntimeError(f"Valori cambiati durante l'audit: {collection}")
                modified += r.modified_count
        return modified
    with db.client.start_session() as session:
        return session.with_transaction(write, write_concern=WriteConcern("majority"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--uri", default="mongodb://localhost:27017")
    p.add_argument("--db", default="dms_giovani")
    p.add_argument("--applica", action="store_true")
    args = p.parse_args()
    db = MongoClient(args.uri, serverSelectionTimeoutMS=5000)[args.db]
    rows, checked, fields, players, unknown = inspect(db)
    counts = dict(Counter(r["collection"] for r in rows))
    print(f"Documenti controllati: {checked}; documenti discordanti: {counts}; campi: {fields}; giocatori: {players}; ID senza profilo: {unknown}", flush=True)
    if unknown:
        raise RuntimeError("Riferimenti a giocatori sconosciuti: non applico modifiche")
    if not args.applica or not rows:
        audit = {"database": db.name, "utc": datetime.now(timezone.utc), "documenti_controllati": checked,
                 "documenti_discordanti": counts, "campi_discordanti": fields,
                 "giocatori_coinvolti": {str(k): v for k,v in players.items()}, "riferimenti_senza_profilo": unknown,
                 "esito": "ok" if not rows else "copie discordanti"}
        (ROOT / "schema" / "verifica_nomi_output.json").write_text(json_util.dumps(audit, indent=1), encoding="utf-8")
        return 0 if not rows else 1
    report = {"database": db.name, "utc": datetime.now(timezone.utc), "stato": "backup prima del commit",
              "documenti_controllati": checked, "documenti_discordanti": counts, "campi_discordanti": fields,
              "giocatori_coinvolti": {str(k): v for k,v in players.items()}, "modifiche": rows}
    path = ROOT / "schema" / "correggi_nomi_output.json"
    path.write_text(json_util.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    n = apply_corrections(db, rows)
    report.update(stato="commit completato", documenti_modificati=n)
    # Controllo puntuale dopo il commit; copertura globale garantita dalla scansione iniziale e dalle scritture condizionali.
    names = canonical_names(db)
    remaining = 0
    for row in rows:
        doc = db[row["collection"]].find_one({"_id": row["_id"]}, PROJECTIONS[row["collection"]])
        if doc is None:
            raise RuntimeError("Documento rimosso dopo il commit")
        remaining += len(changes(row["collection"], doc, names))
    report["copie_residue_sui_documenti_modificati"] = remaining
    path.write_text(json_util.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Commit completato: {n} documenti, copie residue sui documenti modificati: {remaining}", flush=True)
    return int(remaining != 0)


if __name__ == "__main__":
    sys.exit(main())
