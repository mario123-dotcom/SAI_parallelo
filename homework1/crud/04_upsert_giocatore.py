#!/usr/bin/env python3
"""
OP6: upsert dei giocatori di una partita (bulk_write di update_one con upsert=True).

  $set          campi Wikidata (tranne la data di nascita), carriera, teams_2015_16 e
                season_totals ricalcolati da tutte le formazioni in `matches`
  $setOnInsert  name, nickname, nationality e data di nascita

OP5 richiama la sincronizzazione condivisa nella propria transazione. Questo script permette
di eseguire OP6 autonomamente, in una transazione che rigenera le presenze della partita e
allinea l'eta' dei giocatori nei suoi eventi. Richiede un replica set.

--demo lavora su un database temporaneo, creato con le copie necessarie ed eliminato alla fine: il
database principale viene solo letto. Ricrea lo stato di un esordiente (Tremmel, partita 3753972) e di
un giocatore gia' presente, esegue l'upsert due volte e confronta il risultato con l'output di
import/04_transform.py.

Uso:  python3 crud/04_upsert_giocatore.py [--match 3753972]
Demo: python3 crud/04_upsert_giocatore.py --demo [--new-player 49142] [--existing-player ID]
"""

import argparse
import json
import sys
from pathlib import Path
from uuid import uuid4

from bson import json_util
from pymongo.errors import PyMongoError
from pymongo.write_concern import WriteConcern

from comune import connect, rebuild_appearances
from giocatori import align_event_ages, load_snapshot, match_ages, sync_players
from nomi import canonical_names, changes, name_ids

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "import" / "data" / "processed" / "mongo"


def sync_match(db, mid, snapshot):
    """OP6 autonomo: upsert, presenze ed eta' degli eventi in un unico commit."""
    def write(session):
        match = db.matches.find_one({"_id": mid}, {"lineups": 1}, session=session)
        if match is None:
            raise ValueError(f"Partita {mid} non trovata")
        pids = {row["player_id"] for row in match["lineups"]}
        stats = sync_players(db, pids, *snapshot, session=session)
        events = list(db.events.find({"match_id": mid}, {"player": 1, "pass.recipient": 1,
            "substitution.replacement": 1, "tactics.lineup.player": 1, "shot.freeze_frame.player": 1}, session=session))
        names = canonical_names(db, pids | name_ids("events", events), session=session)
        if changes("matches", match, names, apply=True):
            db.matches.update_one({"_id": mid}, {"$set": {"lineups": match["lineups"]}}, session=session)
        for event in events:
            corrections = changes("events", event, names)
            if corrections:
                db.events.update_one({"_id": event["_id"]}, {"$set": {c["path"]: c["dopo"] for c in corrections}}, session=session)
        _, na = rebuild_appearances(db, mid, session=session)
        if na != len(match["lineups"]):
            raise ValueError(f"Numero di presenze inatteso per la partita {mid}: {na}")
        ne = align_event_ages(db, mid, match_ages(db, mid, session=session), session=session)
        return stats, na, ne

    with db.client.start_session() as session:
        return session.with_transaction(write, write_concern=WriteConcern("majority"))


def expected(name, key):
    with open(DATA / name, encoding="utf-8") as f:
        return next(json_util.loads(l) for l in f if l.startswith(key))


def expected_events(mid, pid):
    key_m, key_p = f'"match_id":{mid},', f'"id":{pid},'
    with open(DATA / "events.jsonl", encoding="utf-8") as f:
        docs = (json_util.loads(l) for l in f if key_m in l and key_p in l)
        return {e["_id"]: e["player"] for e in docs if (e.get("player") or {}).get("id") == pid}


def canon(doc):
    return json.loads(json_util.dumps(doc, json_options=json_util.RELAXED_JSON_OPTIONS))


def temporary_copy(source, target, mid):
    """Copia cio' che serve alla demo: tutte le partite e i giocatori, presenze ed eventi di una partita."""
    schemas = json.loads((ROOT / "schema" / "validators.json").read_text(encoding="utf-8"))
    for name, query in (("matches", {}), ("players", {}), ("appearances", {"match_id": mid}), ("events", {"match_id": mid})):
        target.create_collection(name, validator={"$jsonSchema": schemas[name]})
        docs = list(source[name].find(query))
        if docs:
            target[name].insert_many(docs, ordered=False)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--match", type=int, default=3753972)
    ap.add_argument("--demo", action="store_true", help="simula un nuovo giocatore in un database temporaneo")
    ap.add_argument("--new-player", type=int, default=49142, help="giocatore alla sua prima partita")
    ap.add_argument("--existing-player", type=int, help="giocatore gia' presente (default: il primo con minuti)")
    args, _ = ap.parse_known_args()
    db = connect()
    mid, new = args.match, args.new_player

    print("Carico lo snapshot Wikidata (import/data/raw/wikidata)...")
    try:
        snapshot = load_snapshot()
        if not args.demo:
            (modified, unchanged, inserted), na, ne = sync_match(db, mid, snapshot)
            print(f"COMMIT OP6: inseriti {len(inserted)} {inserted}, aggiornati {modified}, invariati {unchanged}")
            print(f"{na} presenze rigenerate, eta' aggiornata in {ne} eventi")
            return 0
    except (PyMongoError, ValueError, OSError) as error:
        print(f"OP6 fallita: {error}", file=sys.stderr)
        return 1

    tmp = db.client[f"dms_demo_upsert_{uuid4().hex}"]
    try:
        print("Creo il database temporaneo della demo...")
        temporary_copy(db, tmp, mid)
        return demo(tmp, mid, new, args.existing_player, snapshot)
    except (PyMongoError, ValueError, OSError) as error:
        print(f"Demo OP6 fallita: {error}", file=sys.stderr)
        return 1
    finally:
        db.client.drop_database(tmp.name)
        print("Database temporaneo eliminato")


def demo(db, mid, new, existing, snapshot) -> int:
    m = db.matches.find_one({"_id": mid}, {"home.name": 1, "away.name": 1, "lineups": 1})
    if m is None:
        print(f"Partita {mid} non trovata")
        return 2
    lineup = {x["player_id"]: x for x in m["lineups"]}
    old = existing or next(p for p, x in lineup.items() if p != new and x["minutes"] > 0)
    if new not in lineup or old not in lineup or old == new:
        print(f"Giocatori {new} / {old} non validi per la formazione della partita {mid}")
        return 2
    print(f"Partita {mid}: {m['home']['name']} - {m['away']['name']}, {len(lineup)} giocatori in formazione")

    # --- stato artificialmente incoerente, solo per la dimostrazione di OP6 autonomo
    print("\nStato di prova artificialmente incoerente (non prodotto da OP5):")
    r = db.players.delete_one({"_id": new})
    db.events.update_many({"match_id": mid, "player.id": new}, {"$set": {"player.age": None, "player.u23": None}})
    rebuild_appearances(db, mid)
    app = db.appearances.find_one({"_id": f"{mid}-{new}"})
    n_ev = db.events.count_documents({"match_id": mid, "player.id": new})
    print(f"  {lineup[new]['name']} ({new}): cancellato da players ({r.deleted_count}); "
          f"presenza con age_at_match={app['age_at_match']}; {n_ev} eventi con eta' null")
    x = lineup[old]
    db.players.update_one({"_id": old}, {"$inc": {"season_totals.minutes": -x["minutes"],
                                                  "season_totals.appearances": -int(x["minutes"] > 0),
                                                  "season_totals.starts": -int(x["started"])}})
    st = db.players.find_one({"_id": old}, {"season_totals": 1})["season_totals"]
    st["minutes"] = round(st["minutes"], 1)
    print(f"  {x['name']} ({old}): season_totals senza questa partita (-{x['minutes']} min) = {st}")

    # --- OP6
    print()
    for run in (1, 2):
        (modified, unchanged, inserted), na, ne = sync_match(db, mid, snapshot)
        print(f"UPSERT  esecuzione {run}: inseriti {len(inserted)} {inserted}, aggiornati con modifica "
              f"{modified}, invariati {unchanged}")
        print(f"        {na} presenze della partita rigenerate, eta' aggiornata in {ne} eventi")

    # --- verifica contro 04_transform.py
    errors = []
    got, exp = canon(db.players.find_one({"_id": new})), canon(expected("players.jsonl", f'{{"_id":{new},'))
    skipped = [k for k in ("name_raw", "name_variants") if exp.pop(k, None) is not None]
    errors += [f"players.{new}.{k}" for k in sorted(set(got) | set(exp)) if got.get(k) != exp.get(k)]
    a_got = db.appearances.find_one({"_id": f"{mid}-{new}"})
    a_exp = expected("appearances.jsonl", f'{{"_id":"{mid}-{new}",')
    if a_got["age_at_match"] is None or abs(a_got["age_at_match"] - a_exp["age_at_match"]) > 0.011:
        errors.append(f"appearances.{mid}-{new}.age_at_match: {a_got['age_at_match']} != {a_exp['age_at_match']}")
    e_exp = expected_events(mid, new)
    e_got = {e["_id"]: e["player"] for e in db.events.find({"match_id": mid, "player.id": new}, {"player": 1})}
    errors += [f"events.{k}.player" for k in set(e_exp) | set(e_got)
               if (e_got.get(k) or {}).get("age") != (e_exp.get(k) or {}).get("age")
               or (e_got.get(k) or {}).get("u23") != (e_exp.get(k) or {}).get("u23")]
    o_got = canon(db.players.find_one({"_id": old}, {"season_totals": 1, "teams_2015_16": 1}))
    o_exp = canon(expected("players.jsonl", f'{{"_id":{old},'))
    errors += [f"players.{old}.{k}" for k in ("season_totals", "teams_2015_16") if o_got[k] != o_exp[k]]
    if errors:
        print(f"ATTENZIONE: valori diversi da 04_transform.py: {errors}")
        return 1
    print(f"\nVERIFICA  {got['name']}: documento ({got['wikidata']['qid']}, {len(got['career'])} voci di carriera"
          + (f", esclusi {skipped}" if skipped else "") + f"), presenza (age_at_match {a_got['age_at_match']}) "
          f"e {len(e_got)} eventi coincidono con 04_transform.py")
    print(f"VERIFICA  {x['name']}: season_totals {o_got['season_totals']} coincide con 04_transform.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
