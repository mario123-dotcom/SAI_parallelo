#!/usr/bin/env python3
"""Prove positive e negative dei validatori MongoDB.

Per default crea un database temporaneo con i validatori del repository e lo
elimina alla fine. --db <copia> verifica invece quelli gia' installati in una
copia di prova. Salva errori e risultati in schema/test_rifiutati_output.json.

Uso: python3 schema/test_rifiutati.py [--uri ...] [--db <copia>]
"""

import argparse
import copy
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from bson import json_util
from pymongo import MongoClient
from pymongo.errors import WriteError

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "test_rifiutati_output.json"
D = datetime(2016, 1, 17, tzinfo=timezone.utc)
EV = {"competition": "Serie A", "season": "2015/2016"}
MISSING = object()


def changed(doc, path, value=MISSING):
    out = copy.deepcopy(doc)
    obj = out
    for part in path[:-1]:
        obj = obj[part]
    if value is MISSING:
        del obj[path[-1]]
    else:
        obj[path[-1]] = value
    return out


def fixtures():
    event = {"_id": "test-event", "match_id": 1, "match_date": D, **EV, "index": 1, "period": 1,
             "minute": 10, "second": 0, "type": "Pass", "location": [60, 40],
             "team": {"id": 1, "name": "A"}, "possession_team": {"id": 1, "name": "A"},
             "player": {"id": 1, "name": "Giocatore", "age": None, "u23": None},
             "pass": {"end_location": [70, 40], "recipient": {"id": 2, "name": "Ricevente"}}}
    shot = {**{k: v for k, v in event.items() if k != "pass"}, "type": "Shot",
            "shot": {"statsbomb_xg": 0.2, "end_location": [120, 40, 1]}}
    half = {k: v for k, v in event.items() if k not in ("player", "pass", "location")}
    half["type"] = "Half Start"
    match = {"_id": 1, **EV, "match_date": D,
             "home": {"team_id": 1, "name": "A", "score": 0, "managers": [{"coach_id": 1, "name": "Coach A"}]},
             "away": {"team_id": 2, "name": "B", "score": 0, "managers": []},
             "lineups": [{"team_id": 1 if i < 11 else 2, "team": "A" if i < 11 else "B", "player_id": i + 1,
                           "name": f"Giocatore {i+1}", "country": "Italy", "started": True,
                           "minutes": 90, "positions": [{"position": "Center Forward"}]} for i in range(22)]}
    appearance = {"_id": "1-1", "match_id": 1, "match_date": D, **EV, "team_id": 1, "team": "A",
                  "opponent_id": 2, "player_id": 1, "player_name": "Giocatore", "nationality": None,
                  "age_at_match": None, "started": False, "minutes": 0, "positions": []}
    player = {"_id": 1, "name": "Giocatore di prova", "nationality": "Italy",
              "wikidata": {"status": "abbinato", "qid": "Q1", "dob": None, "birth_location": None},
              "teams_2015_16": [{"team_id": 1, "team": "A"}],
              "season_totals": {"minutes": 90, "appearances": 1, "starts": 1},
              "career": [{"club_qid": "Q2", "club": "Club", "loan": False, "start": None, "end": None,
                          "apps": None, "national_team": False, "youth_team": False}]}
    team = {"_id": 1, "name": "A", **EV,
            "manager_spells": [{"coach_ids": [], "names": [], "from": D, "to": D, "matches": 1}]}
    coach = {"_id": 1, "name": "Coach A", "dob": None, "dob_source": None,
             "wikidata": {"status": "non trovato", "qid": None}, "teams_2015_16": [1],
             "playing_career": [], "coaching_career": [{"club_qid": "Q2", "club": "Club", "start": D,
                                                        "end": None, "source": ["P6087"]}]}
    return event, shot, half, match, appearance, player, team, coach


def cases():
    e, shot, half, m, a, p, t, c = fixtures()
    valid = [
        ("events", "passaggio con eta' ignota", e),
        ("events", "destinazione del passaggio oltre il campo (solo forma e tipo)", changed(e, ["pass", "end_location"], [121, 40])),
        ("events", "tiro con destinazione 3D", shot),
        ("events", "tiro con destinazione 2D", changed(shot, ["shot", "end_location"], [120, 40])),
        ("events", "inizio tempo senza giocatore e location", half),
        ("matches", "partita con allenatore mancante per una squadra", m),
        ("appearances", "riserva senza minuti e dati anagrafici ignoti", a),
        ("players", "carriera con date/presenze sconosciute e luogo di nascita nullo", p),
        ("players", "punto GeoJSON valido", changed(p, ["wikidata", "birth_location"], {"type": "Point", "coordinates": [14.5, 40.7]})),
        ("players", "profilo senza squadre stagionali dopo una rimozione", changed(changed(p, ["teams_2015_16"], []), ["season_totals"], {"minutes": 0, "appearances": 0, "starts": 0})),
        ("teams", "periodo senza allenatore indicato", t),
        ("coaches", "allenatore con fine carriera aperta", c),
    ]
    # Ogni caso negativo parte da un documento positivo e modifica un singolo vincolo.
    mutations = [
        ("events", "tiro senza xG", shot, ["shot", "statsbomb_xg"], MISSING),
        ("events", "coordinata x fuori dal campo", shot, ["location"], [130, 40]),
        ("events", "tipo evento non previsto", e, ["type"], "Passaggio"),
        ("events", "xG fuori da 0-1", shot, ["shot", "statsbomb_xg"], 1.7),
        ("events", "competizione mancante", e, ["competition"], MISSING),
        ("events", "destinazione passaggio stringa", e, ["pass", "end_location"], "testo"),
        ("events", "destinazione passaggio con 3 coordinate", e, ["pass", "end_location"], [60, 40, 1]),
        ("events", "destinazione passaggio non numerica", e, ["pass", "end_location"], [60, "40"]),
        ("events", "destinazione tiro con 4 coordinate", shot, ["shot", "end_location"], [120, 40, 1, 0]),
        ("events", "ID squadra come stringa", e, ["team", "id"], "1"),
        ("events", "squadra in possesso mancante", e, ["possession_team"], MISSING),
        ("events", "giocatore presente senza campo eta'", e, ["player", "age"], MISSING),
        ("events", "flag U23 stringa", e, ["player", "u23"], "true"),
        ("events", "ID destinatario passaggio stringa", e, ["pass", "recipient", "id"], "2"),
        ("matches", "competizione non prevista", m, ["competition"], "Serie B"),
        ("matches", "formazione vuota", m, ["lineups"], []),
        ("matches", "ID squadra casa stringa", m, ["home", "team_id"], "1"),
        ("matches", "allenatore senza ID", m, ["home", "managers", 0, "coach_id"], MISSING),
        ("matches", "ID giocatore formazione stringa", m, ["lineups", 0, "player_id"], "1"),
        ("matches", "posizione in formazione senza nome ruolo", m, ["lineups", 0, "positions"], [{}]),
        ("appearances", "minuti giocati oltre 130", a, ["minutes"], 140),
        ("appearances", "data partita come stringa", a, ["match_date"], "2016-01-17"),
        ("appearances", "nazionalita' assente (null invece ammesso)", a, ["nationality"], MISSING),
        ("appearances", "eta' assente (null invece ammesso)", a, ["age_at_match"], MISSING),
        ("appearances", "ruoli assenti", a, ["positions"], MISSING),
        ("appearances", "ruoli non stringa", a, ["positions"], [123]),
        ("appearances", "ID avversario assente", a, ["opponent_id"], MISSING),
        ("appearances", "stagione formato errato", a, ["season"], "2015-16"),
        ("players", "nazionalita' mancante", p, ["nationality"], MISSING),
        ("players", "minuti stagionali negativi", p, ["season_totals", "minutes"], -82.1),
        ("players", "totali stagionali mancanti", p, ["season_totals"], MISSING),
        ("players", "presenze stagionali negative", p, ["season_totals", "appearances"], -1),
        ("players", "partite da titolare come stringa", p, ["season_totals", "starts"], "1"),
        ("players", "ID squadra non numerico", p, ["teams_2015_16", 0, "team_id"], "1"),
        ("players", "QID club non valido", p, ["career", 0, "club_qid"], "club"),
        ("players", "data carriera stringa", p, ["career", 0, "start"], "2016"),
        ("players", "presenze Wikidata mancanti (null invece ammesso)", p, ["career", 0, "apps"], MISSING),
        ("players", "punto GeoJSON con latitudine non valida", p, ["wikidata", "birth_location"], {"type": "Point", "coordinates": [14.5, 91]}),
        ("teams", "nomi allenatori mancanti", t, ["manager_spells", 0, "names"], MISSING),
        ("teams", "ID allenatore stringa", t, ["manager_spells", 0, "coach_ids"], ["1"]),
        ("teams", "periodo con zero partite", t, ["manager_spells", 0, "matches"], 0),
        ("coaches", "status Wikidata sconosciuto", c, ["wikidata", "status"], "errore"),
        ("coaches", "squadra stagionale stringa", c, ["teams_2015_16"], ["1"]),
        ("coaches", "fonte carriera allenatore non array", c, ["coaching_career", 0, "source"], "P6087"),
    ]
    return [(coll, rule, doc, True) for coll, rule, doc in valid] + [
        (coll, rule, changed(doc, path, value), False) for coll, rule, doc, path, value in mutations]


def test(db):
    results = []
    for coll, rule, template, expected in cases():
        doc = copy.deepcopy(template)
        suffix = uuid4().hex
        doc["_id"] = (f"test-{suffix}" if coll == "events" else
                      f"1-{int(suffix[:12], 16)}" if coll == "appearances" else int(suffix[:12], 16))
        row = {"collection": coll, "rule": rule, "document": doc,
               "atteso": "accettato" if expected else "rifiutato"}
        try:
            db[coll].insert_one(doc)
            row["result"] = "accettato"
            row["test_superato"] = expected
            db[coll].delete_one({"_id": doc["_id"]})
        except WriteError as error:
            row.update(result="rifiutato", code=error.code, errmsg=error.details.get("errmsg"),
                       errInfo=error.details.get("errInfo"), test_superato=not expected and error.code == 121)
        results.append(row)
        print(f"{'OK' if row['test_superato'] else 'ERRORE'} - {coll}: {rule} -> {row['result']}")
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--uri", default="mongodb://localhost:27017")
    ap.add_argument("--db", help="copia di prova con validatori gia' installati; default: database temporaneo")
    args = ap.parse_args()
    with MongoClient(args.uri, serverSelectionTimeoutMS=5000) as client:
        if args.db:
            results = test(client[args.db])
        else:
            name = f"dms_test_validatori_{uuid4().hex}"
            db = client[name]
            try:
                schemas = json.loads((ROOT / "validators.json").read_text(encoding="utf-8"))
                for coll, schema in schemas.items():
                    if not coll.startswith("_"):
                        db.create_collection(coll, validator={"$jsonSchema": schema},
                                             validationLevel="strict", validationAction="error")
                results = test(db)
            finally:
                client.drop_database(name)
    OUT.write_text(json_util.dumps(results, indent=2, ensure_ascii=False,
                                   json_options=json_util.RELAXED_JSON_OPTIONS) + "\n", encoding="utf-8")
    passed = sum(r["test_superato"] for r in results)
    print(f"{passed}/{len(results)} test superati. Risultati: {OUT}")
    return int(passed != len(results))


if __name__ == "__main__":
    sys.exit(main())
