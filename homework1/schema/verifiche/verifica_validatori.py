#!/usr/bin/env python3
"""Verifica i $jsonSchema di validators.json su tutti i documenti, senza applicare collMod.

La query $nor/$jsonSchema restituisce i documenti che sarebbero rifiutati.
Il report e' separato dal log degli scarti all'import; il database non viene modificato.
Eseguire senza scritture concorrenti.

Uso: python3 schema/verifiche/verifica_validatori.py [--uri ...] [--db dms_giovani]
"""

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from bson import json_util
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parent
VALIDATORS = ROOT.parent / "validators.json"
OUTPUT = ROOT / "verifica_validatori_output.json"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--uri", default="mongodb://localhost:27017")
    ap.add_argument("--db", default="dms_giovani")
    args = ap.parse_args()
    validators = json.loads(VALIDATORS.read_text(encoding="utf-8"))
    schemas = {name: schema for name, schema in validators.items() if not name.startswith("_")}
    report = {"database": args.db, "eseguito_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "collezioni": {}, "nota": "Query in sola lettura; nessun collMod eseguito. Richiede assenza di scritture concorrenti."}
    t0 = time.perf_counter()
    with MongoClient(args.uri, serverSelectionTimeoutMS=5000) as client:
        db = client[args.db]
        if missing := set(schemas) - set(db.list_collection_names()):
            print(f"Collezioni mancanti: {sorted(missing)}")
            return 2
        for name, schema in schemas.items():
            coll = db[name]
            n = coll.count_documents({})
            if not n:
                print(f"Collezione vuota: {name}")
                return 2
            query = {"$nor": [{"$jsonSchema": schema}]}
            invalid = coll.count_documents(query)
            example_ids = ([d["_id"] for d in coll.find(query, {"_id": 1}).limit(20)]
                           if invalid else [])
            report["collezioni"][name] = {"documenti": n, "non_conformi": invalid,
                                           "esempi_id_non_conformi": example_ids}
            print(f"{name}: {n:,} documenti, {invalid:,} non conformi", flush=True)
    report["documenti_totali"] = sum(v["documenti"] for v in report["collezioni"].values())
    report["non_conformi"] = sum(v["non_conformi"] for v in report["collezioni"].values())
    report["secondi"] = round(time.perf_counter() - t0, 1)
    OUTPUT.write_text(json_util.dumps(report, indent=2, ensure_ascii=False,
                                     json_options=json_util.RELAXED_JSON_OPTIONS) + "\n", encoding="utf-8")
    return int(report["non_conformi"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
