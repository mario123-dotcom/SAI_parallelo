"""Sincronizzazione OP6, riutilizzata dal caricamento atomico OP5.

Le funzioni che accedono al database accettano la sessione del chiamante:
non aprono o confermano una propria transazione.
"""

import importlib.util
import json
from collections import Counter, defaultdict
from pathlib import Path

from bson import json_util
from pymongo import UpdateOne

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("transform", ROOT / "import" / "04_transform.py")
transform = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(transform)


def load_snapshot():
    """Carica le fonti una volta, prima dell'apertura della transazione."""
    links = json.loads((ROOT / "import" / "data" / "processed" / "wikidata_links.json").read_text(encoding="utf-8"))
    persons, careers, _ = transform.load_wikidata()
    return links, persons, careers


def to_bson(obj):
    return json_util.loads(json.dumps(obj))


def collect_lineups(db, pids, *, session=None):
    """Tutte le formazioni dei giocatori coinvolti, in una sola aggregation."""
    rows = defaultdict(list)
    for row in db.matches.aggregate([
        {"$match": {"lineups.player_id": {"$in": pids}}},
        {"$sort": {"match_date": 1, "_id": 1}},
        {"$unwind": "$lineups"},
        {"$match": {"lineups.player_id": {"$in": pids}}},
        {"$replaceWith": "$lineups"},
    ], session=session):
        rows[row["player_id"]].append(row)
    return rows


def player_fields(rows):
    teams = {r["team_id"]: r["team"] for r in rows}
    derived = {"teams_2015_16": [{"team_id": t, "team": n} for t, n in sorted(teams.items())],
               "season_totals": {"minutes": round(sum(r["minutes"] for r in rows), 1),
                                 "appearances": sum(1 for r in rows if r["minutes"] > 0),
                                 "starts": sum(1 for r in rows if r["started"])}}
    if not rows:
        return {}, derived
    names = Counter(r["name"] for r in rows)
    nicks = Counter(r["nickname"] for r in rows if r.get("nickname"))
    base = {"name": names.most_common(1)[0][0],
            "nickname": nicks.most_common(1)[0][0] if nicks else None,
            "nationality": Counter(r["country"] for r in rows).most_common(1)[0][0]}
    return base, derived


def sync_players(db, pids, links, persons, careers, *, session=None):
    """Upsert e totali derivati da matches; ricalcola anche i giocatori rimossi.

    Se non rimane alcuna formazione, azzera i totali e svuota le squadre senza
    cancellare l'anagrafica o creare un giocatore fittizio. Se manca un link
    Wikidata, non sovrascrive i dati esistenti e inizializza solo i nuovi profili.
    """
    pids = sorted(set(pids))
    if not pids:
        return 0, 0, []
    lineups = collect_lineups(db, pids, session=session)
    ops = []
    for pid in pids:
        base, derived = player_fields(lineups.get(pid, []))
        if not base:
            ops.append(UpdateOne({"_id": pid}, {"$set": derived}, upsert=False))
            continue
        link = links["players"].get(str(pid))
        if link:
            wd, career = transform.player_wikidata(link, persons, careers)
            wikidata_fields = {f"wikidata.{key}": value for key, value in to_bson(wd).items()}
            if "wikidata.dob" in wikidata_fields:
                base["wikidata.dob"] = wikidata_fields.pop("wikidata.dob")
            derived.update(wikidata_fields, career=to_bson(career))
        else:
            base.update(wikidata={"status": "non trovato", "qid": None}, career=[])
        ops.append(UpdateOne({"_id": pid}, {"$set": derived, "$setOnInsert": base}, upsert=True))
    r = db.players.bulk_write(ops, ordered=False, session=session)
    return r.modified_count, r.matched_count - r.modified_count, sorted(r.upserted_ids.values())


def match_ages(db, mid, *, session=None):
    """Usa l'eta' appena rigenerata in appearances anche per gli eventi."""
    return {row["player_id"]: row.get("age_at_match") for row in db.appearances.find(
        {"match_id": mid}, {"player_id": 1, "age_at_match": 1}, session=session)}


def events_with_ages(events, ages):
    """Allinea le eta' prima della insert_many, senza alterare l'input (retry)."""
    out = []
    for event in events:
        if event.get("player"):
            age = ages.get(event["player"]["id"])
            event = {**event, "player": {**event["player"], "age": age,
                                         "u23": age < 23 if age is not None else None}}
        out.append(event)
    return out


def align_event_ages(db, mid, ages, *, session=None):
    """OP6 autonomo: allinea gli eventi esistenti alle presenze della partita."""
    modified = 0
    for pid, age in ages.items():
        modified += db.events.update_many(
            {"match_id": mid, "player.id": pid},
            {"$set": {"player.age": age, "player.u23": age < 23 if age is not None else None}},
            session=session).modified_count
    modified += db.events.update_many(
        {"match_id": mid, "player.id": {"$exists": True, "$nin": list(ages)}},
        {"$set": {"player.age": None, "player.u23": None}}, session=session).modified_count
    return modified
