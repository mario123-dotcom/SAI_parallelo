#!/usr/bin/env python3
"""OP5 + OP6: ricarica una partita in un'unica transazione.

Ricarica la partita, sincronizza i giocatori (anche quelli rimossi), rigenera le presenze,
riallinea gli eventi, ricalcola i periodi in panchina e sincronizza gli allenatori.
Richiede un replica set.

Uso: python3 crud/01_carica_partita.py [--match 3753972] [--db <copia>]
"""

import argparse
from copy import deepcopy
import sys
import time
from pathlib import Path

from bson import json_util
from pymongo.errors import PyMongoError
from pymongo.write_concern import WriteConcern

from comune import connect, match_coaches, rebuild_appearances, rebuild_manager_spells, sync_coaches
from giocatori import events_with_ages, load_snapshot, match_ages, sync_players
from nomi import canonical_names, changes, name_ids

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "import" / "data" / "processed" / "mongo"
REJECTED = ROOT / "schema" / "rifiutati_import.json"


def read_match(mid):
    """Partita ed eventi dai file JSONL di import/04_transform.py."""
    key_m, key_e = f'{{"_id":{mid},', f'"match_id":{mid},'
    with (DATA / "matches.jsonl").open(encoding="utf-8") as source:
        match = next((json_util.loads(line) for line in source if line.startswith(key_m)), None)
    if match is None:
        return None, []
    with (DATA / "events.jsonl").open(encoding="utf-8") as source:
        events = [json_util.loads(line) for line in source if key_e in line]
    return match, events


def read_coaches(ids):
    """Profili degli allenatori della partita da coaches.jsonl (servono solo se vanno creati)."""
    with (DATA / "coaches.jsonl").open(encoding="utf-8") as source:
        return {c["_id"]: c for c in map(json_util.loads, source) if c["_id"] in ids}


def reload_match(db, match, events, snapshot, coaches=None):
    """Scritture della transazione: o vanno a buon fine tutte o nessuna."""
    mid = match["_id"]
    query = {"match_id": mid}

    def write_match(session):
        previous = db.matches.find_one({"_id": mid}, {"home.team_id": 1, "away.team_id": 1,
                                                     "home.managers": 1, "away.managers": 1,
                                                     "lineups.player_id": 1},
                                       session=session)
        team_ids = dict.fromkeys(match[side]["team_id"] for side in ("home", "away"))
        pids = {row["player_id"] for row in match["lineups"]}
        if previous is not None:
            team_ids.update(dict.fromkeys(previous[side]["team_id"] for side in ("home", "away")))
            pids.update(row["player_id"] for row in previous["lineups"])

        db.events.delete_many(query, session=session)
        db.matches.delete_one({"_id": mid}, session=session)
        db.matches.insert_one(match, session=session)
        # OP6 ricalcola i totali DOPO la ricarica e rende disponibili anche i nuovi giocatori.
        player_stats = sync_players(db, pids, *snapshot, session=session)
        # I nuovi profili esistono ora; quelli noti conservano players.name ($setOnInsert).
        # Copie locali: il retry della transazione non deve modificare gli input del chiamante.
        names = canonical_names(db, pids | name_ids("events", events), session=session)
        normalized = deepcopy(match)
        if changes("matches", normalized, names, apply=True):
            db.matches.update_one({"_id": mid}, {"$set": {"lineups": normalized["lineups"]}}, session=session)
        _, appearances = rebuild_appearances(db, mid, session=session)
        if appearances != len(match["lineups"]):
            raise ValueError(f"Numero di presenze inatteso per la partita {mid}: {appearances}")
        ages = match_ages(db, mid, session=session)
        normalized_events = events_with_ages(deepcopy(events), ages)
        for event in normalized_events:
            changes("events", event, names, apply=True)
        db.events.insert_many(normalized_events, session=session)
        for team_id in sorted(team_ids):
            rebuild_manager_spells(db, team_id, session=session)
        # Anche gli allenatori tolti dalla partita: le loro squadre vanno ricalcolate.
        sync_coaches(db, {**match_coaches(previous), **match_coaches(match)}, coaches, session=session)
        return appearances, len(team_ids), player_stats

    with db.client.start_session() as session:
        return session.with_transaction(write_match, write_concern=WriteConcern("majority"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--match", type=int, default=3753972)
    args, _ = ap.parse_known_args()
    db = connect()
    mid = args.match

    t0 = time.perf_counter()
    try:
        match, events = read_match(mid)
    except OSError as error:
        print(f"Dati trasformati non leggibili ({error}): eseguire prima import/04_transform.py", file=sys.stderr)
        return 1
    if match is None:
        print(f"Partita {mid} non trovata in matches.jsonl")
        return 2

    # eventi rifiutati dal validatore all'import: esclusi anche qui
    rejected = {}
    if REJECTED.exists():
        rejected = {row["document"]["_id"]: row["document"]
                    for row in json_util.loads(REJECTED.read_text(encoding="utf-8"))
                    if row["collection"] == "events" and row["code"] == 121
                    and row["document"]["match_id"] == mid}
    valid_events = [event for event in events if rejected.get(event["_id"]) != event]
    if not valid_events:
        print(f"Nessun evento da caricare per la partita {mid}")
        return 2

    try:
        snapshot = load_snapshot()
        appearances, teams, (modified, unchanged, inserted) = reload_match(
            db, match, valid_events, snapshot, read_coaches(match_coaches(match)))
    except (PyMongoError, ValueError, OSError) as error:
        print(f"Caricamento della partita {mid} fallito: {error}", file=sys.stderr)
        return 1

    print(f"COMMIT OP5 + OP6 partita {mid}: {len(valid_events)} eventi, {appearances} presenze, "
          f"{teams} squadre aggiornate, {len(events) - len(valid_events)} scarti già documentati "
          f"({time.perf_counter() - t0:.1f} s)")
    print(f"Giocatori: {len(inserted)} inseriti, {modified} modificati, {unchanged} invariati")
    return 0


if __name__ == "__main__":
    sys.exit(main())
