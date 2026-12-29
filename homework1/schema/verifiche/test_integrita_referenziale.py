#!/usr/bin/env python3
"""Audit di integrita' referenziale e coerenza dei dati derivati, in sola lettura.

Da eseguire su un database completo e senza scritture concorrenti. Gli ID delle
collezioni sono caricati in insiemi, poi gli eventi sono letti in streaming con
una proiezione dei soli campi utili. I riferimenti a eventi rifiutati all'import
sono distinti dagli orfani inattesi. Nessun dato MongoDB viene modificato.

Uso: python3 schema/verifiche/test_integrita_referenziale.py [--uri ...] [--db dms_giovani]
Exit code: 0 = controlli superati (anche con scarti noti); 1 = anomalie inattese;
           2 = database incompleto o audit non conclusivo.
"""

import argparse
import json
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from bson import json_util
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parent
COLLECTIONS = ("matches", "events", "appearances", "players", "teams", "coaches")
OUTPUT = ROOT / "test_integrita_referenziale_output.json"
REJECTED = ROOT.parent / "rifiutati_import.json"


class Audit:
    def __init__(self, examples):
        self.limit = examples
        self.checks = {}

    def check(self, name, ok, source, target, *, documented=False, kind="riferimento"):
        row = self.checks.setdefault(name, {"tipo": kind, "controllati": 0,
                                           "anomalie_inattese": 0, "anomalie_documentate": 0,
                                           "esempi_inattesi": [], "esempi_documentati": []})
        row["controllati"] += 1
        if not ok:
            key = "documentate" if documented else "inattese"
            row["anomalie_" + key] += 1
            sample = row["esempi_documentati" if documented else "esempi_inattesi"]
            if len(sample) < self.limit:
                sample.append({"documento": source, "atteso_o_riferimento": target})

    def ref(self, name, source, target, ids, known=()):
        self.check(name, target in ids, source, target, documented=target in known)

    def consistency(self, name, ok, source, expected):
        self.check(name, ok, source, expected, kind="coerenza")


def all_ids(db, name):
    """La proiezione su _id e l'indice predefinito evitano di leggere i documenti interi."""
    return {row["_id"] for row in db[name].find({}, {"_id": 1}).hint("_id_").batch_size(10000)}


def known_rejections():
    if not REJECTED.exists():
        return set()
    return {r["document"]["_id"] for r in json_util.loads(REJECTED.read_text(encoding="utf-8"))
            if r.get("collection") == "events" and r.get("code") == 121}


def check_small_collections(db, ids, audit):
    """Riferimenti tra partite, giocatori, presenze, squadre e allenatori."""
    lineups = {}
    totals = defaultdict(lambda: {"minutes": 0.0, "appearances": 0, "starts": 0, "teams": set()})

    for m in db.matches.find({}, {"home.team_id": 1, "away.team_id": 1, "home.managers.coach_id": 1,
                                  "away.managers.coach_id": 1, "lineups.player_id": 1,
                                  "lineups.team_id": 1, "lineups.minutes": 1, "lineups.started": 1}):
        mid = m["_id"]
        home, away = m["home"]["team_id"], m["away"]["team_id"]
        for side in ("home", "away"):
            audit.ref(f"matches.{side}.team_id", mid, m[side]["team_id"], ids["teams"])
            for coach in m[side]["managers"]:
                audit.ref(f"matches.{side}.managers.coach_id", mid, coach["coach_id"], ids["coaches"])
        for row in m["lineups"]:
            pid, tid = row["player_id"], row["team_id"]
            key = (mid, pid)
            source = f"{mid}-{pid}"
            audit.ref("matches.lineups.player_id", source, pid, ids["players"])
            audit.ref("matches.lineups.team_id", source, tid, ids["teams"])
            audit.consistency("matches.lineups.squadra_della_partita", tid in (home, away), source, [home, away])
            audit.consistency("matches.lineups.coppia_unica", key not in lineups, source, source)
            lineups[key] = (tid, away if tid == home else home, row["minutes"], row["started"])
            total = totals[pid]
            total["minutes"] += row["minutes"]
            total["appearances"] += int(row["minutes"] > 0)
            total["starts"] += int(row["started"])
            total["teams"].add(tid)

    seen = set()
    for a in db.appearances.find({}, {"match_id": 1, "player_id": 1, "team_id": 1,
                                      "opponent_id": 1, "minutes": 1, "started": 1}):
        aid = a["_id"]
        key = (a["match_id"], a["player_id"])
        for field, collection in (("match_id", "matches"), ("player_id", "players"),
                                  ("team_id", "teams"), ("opponent_id", "teams")):
            audit.ref(f"appearances.{field}", aid, a.get(field), ids[collection])
        audit.consistency("appearances.id_composto", aid == f"{key[0]}-{key[1]}", aid, f"{key[0]}-{key[1]}")
        audit.consistency("appearances.coppia_unica", key not in seen, aid, f"{key[0]}-{key[1]}")
        seen.add(key)
        expected = lineups.get(key)
        audit.consistency("appearances.formazione_esistente", expected is not None, aid, f"{key[0]}-{key[1]}")
        if expected is not None:
            observed = (a["team_id"], a.get("opponent_id"), a["minutes"], a["started"])
            audit.consistency("appearances.campi_derivati", observed == expected, aid,
                              {"team_id": expected[0], "opponent_id": expected[1],
                               "minutes": expected[2], "started": expected[3]})
    for mid, pid in lineups:
        aid = f"{mid}-{pid}"
        audit.consistency("matches.lineups.presenza_esistente", (mid, pid) in seen, aid, aid)

    for p in db.players.find({}, {"teams_2015_16.team_id": 1, "season_totals": 1}):
        pid = p["_id"]
        team_ids = set()
        for team in p.get("teams_2015_16", []):
            tid = team["team_id"]
            team_ids.add(tid)
            audit.ref("players.teams_2015_16.team_id", pid, tid, ids["teams"])
        total = totals[pid]
        expected = {"minutes": round(total["minutes"], 1), "appearances": total["appearances"],
                    "starts": total["starts"]}
        observed = p.get("season_totals", {})
        ok = (isinstance(observed.get("minutes"), (int, float)) and
              abs(observed["minutes"] - expected["minutes"]) < 0.051 and
              observed.get("appearances") == expected["appearances"] and observed.get("starts") == expected["starts"])
        audit.consistency("players.season_totals", ok, pid, expected)
        audit.consistency("players.teams_2015_16_derivate", team_ids == total["teams"], pid, sorted(total["teams"]))

    for t in db.teams.find({}, {"manager_spells.coach_ids": 1}):
        for spell in t.get("manager_spells", []):
            for cid in spell["coach_ids"]:
                audit.ref("teams.manager_spells.coach_ids", t["_id"], cid, ids["coaches"])
    for c in db.coaches.find({}, {"teams_2015_16": 1}):
        for tid in c.get("teams_2015_16", []):
            audit.ref("coaches.teams_2015_16", c["_id"], tid, ids["teams"])


def check_events(db, ids, audit, rejected):
    """Scansione degli eventi, controllando anche i riferimenti negli array annidati."""
    fields = {"match_id": 1, "team.id": 1, "possession_team.id": 1, "player.id": 1,
              "pass.recipient.id": 1, "substitution.replacement.id": 1,
              "tactics.lineup.player.id": 1, "shot.freeze_frame.player.id": 1, "related_events": 1}
    scalar = (("team", "teams"), ("possession_team", "teams"), ("player", "players"))

    def optional(name, eid, obj, target):
        if isinstance(obj, dict) and "id" in obj:
            audit.ref(name, eid, obj["id"], ids[target])

    n = 0
    with db.events.find({}, fields, batch_size=5000) as cursor:
        for e in cursor:
            eid = e["_id"]
            audit.ref("events.match_id", eid, e.get("match_id"), ids["matches"])
            for field, target in scalar:
                optional(f"events.{field}.id", eid, e.get(field), target)
            optional("events.pass.recipient.id", eid, (e.get("pass") or {}).get("recipient"), "players")
            optional("events.substitution.replacement.id", eid, (e.get("substitution") or {}).get("replacement"), "players")
            for outer, array in (("tactics", "lineup"), ("shot", "freeze_frame")):
                for item in (e.get(outer) or {}).get(array, []) or []:
                    optional(f"events.{outer}.{array}.player.id", eid, item.get("player"), "players")
            for related in e.get("related_events", []):
                audit.ref("events.related_events", eid, related, ids["events"], rejected)
            n += 1
            if n % 250000 == 0:
                print(f"  {n:,} eventi verificati", flush=True)
    return n


def run(db, limit):
    start = time.perf_counter()
    missing = set(COLLECTIONS) - set(db.list_collection_names())
    if missing:
        raise ValueError(f"Collezioni mancanti: {', '.join(sorted(missing))}")
    print("Carico gli ID di riferimento (nessuna scrittura MongoDB)...", flush=True)
    ids = {name: all_ids(db, name) for name in COLLECTIONS}
    counts = {name: len(values) for name, values in ids.items()}
    if not all(counts.values()):
        raise ValueError(f"Database incompleto: {counts}")
    print("Documenti:", counts, flush=True)
    rejected = known_rejections()
    audit = Audit(limit)
    check_small_collections(db, ids, audit)
    print("Partite, presenze, giocatori, squadre e allenatori controllati.", flush=True)
    n = check_events(db, ids, audit, rejected)
    end_counts = {name: db[name].count_documents({}) for name in COLLECTIONS}
    stable = counts == end_counts and n == counts["events"]
    unexpected = sum(r["anomalie_inattese"] for r in audit.checks.values())
    documented = sum(r["anomalie_documentate"] for r in audit.checks.values())
    report = {"database": db.name, "eseguito_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "documenti": counts, "eventi_verificati": n, "conteggi_stabili": stable,
              "eventi_rifiutati_documentati": sorted(rejected),
              "riferimenti_e_controlli": sum(r["controllati"] for r in audit.checks.values()),
              "anomalie_inattese": unexpected, "anomalie_documentate": documented,
              "esito": "non conclusivo" if not stable else "anomalie inattese" if unexpected else "ok",
              "controlli": dict(sorted(audit.checks.items())),
              "note": "Audit in sola lettura; richiede assenza di scritture concorrenti. Le anomalie contano occorrenze, non documenti distinti. I QID Wikidata sono riferimenti esterni, non chiavi di teams.",
              "secondi": round(time.perf_counter() - start, 1)}
    return report, 2 if not stable else int(unexpected > 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--uri", default="mongodb://localhost:27017")
    ap.add_argument("--db", default="dms_giovani")
    ap.add_argument("--max-examples", type=int, default=20, help="esempi per categoria di anomalia")
    ap.add_argument("--output", type=Path, default=OUTPUT)
    args = ap.parse_args()
    try:
        with MongoClient(args.uri, serverSelectionTimeoutMS=5000) as client:
            report, code = run(client[args.db], max(0, args.max_examples))
    except ValueError as error:
        print(f"Audit non conclusivo: {error}", file=sys.stderr)
        return 2
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for name, row in report["controlli"].items():
        if row["anomalie_inattese"] or row["anomalie_documentate"]:
            print(f"{name}: {row['anomalie_inattese']} inattese, {row['anomalie_documentate']} documentate")
    print(f"Esito: {report['esito']}; {report['riferimenti_e_controlli']:,} controlli; "
          f"{report['anomalie_inattese']} anomalie inattese, {report['anomalie_documentate']} documentate "
          f"({report['secondi']} s). Report: {args.output}")
    return code


if __name__ == "__main__":
    sys.exit(main())
