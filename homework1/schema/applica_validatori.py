#!/usr/bin/env python3
"""Allinea i validatori installati al repository, senza reimportare i dati.

Eseguire senza scritture concorrenti. Salva i validatori precedenti prima
di ogni modifica; in caso di errore tenta il ripristino delle collezioni
coinvolte. collMod non e' atomico tra collezioni diverse.
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from bson import json_util
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parent


def write_json(path, data):
    path.write_text(json_util.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def snapshot(db, name):
    meta = next(db.list_collections(filter={"name": name}))
    options = meta["options"]
    return {
        "uuid": meta["info"]["uuid"],
        "documenti": db[name].estimated_document_count(),
        "indici": list(db[name].list_indexes()),
        "validazione": {
            "validator": options.get("validator", {}),
            "validationLevel": options.get("validationLevel", "strict"),
            "validationAction": options.get("validationAction", "error"),
        },
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--uri", default="mongodb://localhost:27017")
    ap.add_argument("--db", default="dms_giovani")
    ap.add_argument("--applica", action="store_true", help="Autorizza collMod dopo le verifiche")
    args = ap.parse_args()
    if not args.applica:
        ap.error("Indicare --applica per modificare i validatori installati")
    schemas = {n: s for n, s in json.loads((ROOT / "validators.json").read_text(encoding="utf-8")).items()
               if not n.startswith("_")}
    targets = {n: {"validator": {"$jsonSchema": s}, "validationLevel": "strict",
                   "validationAction": "error"} for n, s in schemas.items()}
    now = datetime.now(timezone.utc)
    backup_path = ROOT / f"validatori_backup_{now:%Y%m%dT%H%M%S%fZ}.json"
    report_path = ROOT / "applica_validatori_output.json"
    report = {"database": args.db, "eseguito_utc": now.isoformat(), "collezioni": {},
              "esito": "in_corso", "nota": "Nessuna scrittura di documenti; collMod modifica solo i metadati."}
    attempted = []
    before = {}
    with MongoClient(args.uri, serverSelectionTimeoutMS=5000) as client:
        db = client[args.db]
        try:
            missing = set(schemas) - set(db.list_collection_names())
            if missing:
                raise RuntimeError(f"Collezioni mancanti: {sorted(missing)}")
            before = {name: snapshot(db, name) for name in schemas}
            for name, schema in schemas.items():
                invalid = db[name].count_documents({"$nor": [{"$jsonSchema": schema}]})
                report["collezioni"][name] = {"documenti_prima": before[name]["documenti"],
                                               "non_conformi_prima": invalid}
                print(f"Preflight {name}: {before[name]['documenti']:,} documenti, {invalid} non conformi", flush=True)
                if invalid or not before[name]["documenti"]:
                    raise RuntimeError(f"Preflight non superato per {name}")
            if any(snapshot(db, name) != old for name, old in before.items()):
                raise RuntimeError("Stato delle collezioni cambiato durante il preflight; interrompo")
            write_json(backup_path, {"database": args.db, "eseguito_utc": now.isoformat(), "collezioni": before})
            report["backup"] = backup_path.name
            print(f"Backup salvato: {backup_path.name}", flush=True)
            for name, target in targets.items():
                if before[name]["validazione"] != target:
                    attempted.append(name)
                    db.command("collMod", name, **target)
                print(f"collMod {name}: OK", flush=True)
            for name, target in targets.items():
                after = snapshot(db, name)
                old = before[name]
                result = report["collezioni"][name]
                result.update(documenti_dopo=after["documenti"], indici=len(after["indici"]),
                              indici_invariati=after["indici"] == old["indici"],
                              uuid_invariato=after["uuid"] == old["uuid"],
                              validatore_allineato=after["validazione"] == target)
                if not (result["validatore_allineato"] and result["indici_invariati"] and
                        result["uuid_invariato"] and result["documenti_dopo"] == result["documenti_prima"]):
                    raise RuntimeError(f"Verifica finale non superata per {name}")
            report["esito"] = "ok"
            report["collMod_eseguiti"] = attempted
            report["documenti_totali"] = sum(v["documenti_dopo"] for v in report["collezioni"].values())
            print(f"Verifica finale: {len(schemas)}/{len(schemas)} collezioni allineate", flush=True)
        except Exception as exc:
            report["esito"] = "errore"
            report["errore"] = str(exc)
            report["ripristino"] = {}
            for name in reversed(attempted):
                try:
                    db.command("collMod", name, **before[name]["validazione"])
                    report["ripristino"][name] = snapshot(db, name)["validazione"] == before[name]["validazione"]
                except Exception as restore_error:
                    report["ripristino"][name] = str(restore_error)
            print(f"ERRORE: {exc}; ripristino: {report['ripristino']}", flush=True)
    write_json(report_path, report)
    return int(report["esito"] != "ok")


if __name__ == "__main__":
    raise SystemExit(main())
