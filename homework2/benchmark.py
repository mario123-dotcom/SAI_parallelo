#!/usr/bin/env python3
"""
Tempi di MongoDB e Neo4j misurati nello stesso modo: stesso computer, stesso client (Python),MongoDB con gli indici
'homework 1 e Neo4j si alternano; MongoDB con indici dedicati si misura subito dopo

Le pipeline MongoDB si leggono dai file mongodb/OP*.js e le query da neo4j/queries/. OP1, OP7 e OP8 hanno anche una
parte svolta dall'applicazione: qui e' riscritta in Python ed e' compresa nel tempo. Prima di misurare, ogni risultato
e' confrontato con il riferimento indipendente di test_equivalenza.py: se non coincide lo script si ferma.
MongoDB si misura con i soli indici dell'homework 1 e, per OP7-OP10, anche con indici dedicati al nuovo workload:
temporanei, creati e tolti qui, cosi' il database dell'homework 1 resta invariato. Neo4j ha gli indici del progetto.

Scrive benchmark_risultati.md e .json. Uso: python homework2/benchmark.py [--ripetizioni 30] [--solo-mongo]
"""
import argparse
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

from bson import json_util

from test_equivalenza import FALSE_NAZIONALI, ORDINE, QUI, controlla, riferimenti
from connessione import MongoClient, apri_neo4j, istruzioni, opzioni

BERARDI, KANE = "Domenico Berardi", "Harry Kane"
# indici dedicati alle nuove operazioni
NOME, CARRIERA = ("players", "name", "hw2_nome"), ("players", "career.club_qid", "hw2_career_club")
DEDICATI = {"OP7": [NOME], "OP8": [NOME, CARRIERA], "OP9": [("appearances", "player_id", "op9_player")], "OP10": [CARRIERA]}
CON_INDICI = "MongoDB con indici dedicati"


def leggi_pipeline(op, uri):
    """Collezione e pipeline del file .js, cosi' com'e'."""
    p = subprocess.run(["mongosh", uri, "--quiet", str(QUI / "mongodb" / f"{op}.js")], env={**os.environ, "HW2_MODO": "pipeline"},
                       capture_output=True, encoding="utf-8", timeout=180, check=True)
    riga = next(r for r in p.stdout.splitlines() if r.startswith("HW2_RESULT:"))
    d = json_util.loads(riga.removeprefix("HW2_RESULT:"), json_options=json_util.JSONOptions(tz_aware=False))
    return d["collezione"], d["pipeline"]


def mongo_op1(db):
    campi = {"match_date": 1, "home": 1, "away": 1, **{f"lineups.{c}": 1 for c in ("team_id", "player_id", "name", "started", "minutes")}}

    def esegui():
        m = db.matches.find_one({"_id": 3754078}, campi)
        return [dict(data=m["match_date"].date().isoformat(), squadra=m[lato]["name"], team_id=m[lato]["team_id"],
                     casa=lato == "home", gol=m[lato]["score"],
                     allenatori=[dict(id=a["coach_id"], nome=a["name"]) for a in m[lato]["managers"]],
                     formazione=[dict(id=p["player_id"], nome=p["name"], titolare=p["started"], minuti=p["minutes"])
                                 for p in m["lineups"] if p["team_id"] == m[lato]["team_id"]]) for lato in ("home", "away")]
    return esegui


def mongo_op7(db, pipeline):
    """$graphLookup restituisce la rete raggiunta: il cammino si ricostruisce a ritroso."""
    def esegui():
        a = db.players.find_one({"name": BERARDI}, {"_id": 1})["_id"]
        b = db.players.find_one({"name": KANE}, {"_id": 1})["_id"]
        rete = next(db.players.aggregate([{"$match": {"_id": a}}, *pipeline[1:]], allowDiskUse=True))["rete"]
        arrivi = {}
        for r in rete:
            if r["to"] not in arrivi or r["passo"] < arrivi[r["to"]][1]:
                arrivi[r["to"]] = r["from"], r["passo"]
        ids = [b]
        while ids[0] != a and len(ids) <= 15 and ids[0] in arrivi:
            precedente = arrivi[ids[0]][0]
            if precedente in ids:
                break
            ids.insert(0, precedente)
        if ids[0] != a or len(ids) > 16:   # arrivo non raggiunto entro 15 passaggi
            return {"passaggi": None, "ids": [], "catena": []}
        nomi = {p["_id"]: p["name"] for p in db.players.find({"_id": {"$in": ids}}, {"name": 1})}
        return {"passaggi": len(ids) - 1, "ids": ids, "catena": [nomi[i] for i in ids]}
    return esegui


def mongo_op8(db):
    """Ricerca in ampiezza: una query $elemMatch per ogni livello di club."""
    campi = {"name": 1, "career.club_qid": 1, "career.club": 1, "career.apps": 1, "career.national_team": 1}

    def giocate(p):
        return [v for v in p["career"] if (v["apps"] or 0) > 0 and (not v["national_team"] or v["club_qid"] in FALSE_NAZIONALI)]

    def esegui():
        a, b = (db.players.find_one({"name": n}, campi) for n in (BERARDI, KANE))
        visti, club_visti, livello, club = {a["_id"]: None}, set(), [a], 0
        while livello and club < 6 and b["_id"] not in visti:
            nuovi = {}
            for p in livello:
                for v in giocate(p):
                    if v["club_qid"] not in club_visti:
                        club_visti.add(v["club_qid"])
                        nuovi[v["club_qid"]] = p["_id"], p["name"], v["club"], v["club_qid"]
            if not nuovi:
                break
            club += 1
            trovati = list(db.players.find({"career": {"$elemMatch": {"club_qid": {"$in": list(nuovi)}, "apps": {"$gt": 0}}}}, campi))
            livello = []
            for p in trovati:
                v = next((x for x in giocate(p) if x["club_qid"] in nuovi), None)
                if p["_id"] not in visti and v:
                    visti[p["_id"]] = nuovi[v["club_qid"]]
                    livello.append(p)
        if b["_id"] not in visti:
            return None
        ids, catena, x = [b["_id"]], [b["name"]], visti[b["_id"]]
        while x:
            ids[:0], catena[:0] = [x[0], x[3]], [x[1], x[2]]
            x = visti[x[0]]
        return {"club_intermedi": club, "ids": ids, "catena": catena}
    return esegui


def cronometra(funzioni, n):
    """Esecuzioni alternate, cosi' un rallentamento del computer pesa su tutti allo stesso modo."""
    for f in funzioni.values():
        for _ in range(3):
            f()
    tempi = {k: [] for k in funzioni}
    for _ in range(n):
        for k, f in funzioni.items():
            t = time.perf_counter()
            f()
            tempi[k].append((time.perf_counter() - t) * 1000)
    return {k: {"mediana": round(statistics.median(v), 2), "min": round(min(v), 2), "max": round(max(v), 2)} for k, v in tempi.items()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mongo", default="mongodb://localhost:27017/dms_giovani", help="URI completa del database MongoDB")
    ap.add_argument("--ripetizioni", type=int, default=30)
    ap.add_argument("--solo-mongo", action="store_true", help="prova senza Neo4j: non salva i risultati")
    opzioni(ap)
    args = ap.parse_args()

    client = MongoClient(args.mongo, serverSelectionTimeoutMS=5000)
    db = client.get_default_database()
    pipeline = {op: leggi_pipeline(op, args.mongo) for op in ("OP3", "OP7", "OP9", "OP10", "OP11")}
    aggrega = lambda op: lambda: list(
        db[pipeline[op][0]].aggregate(pipeline[op][1], allowDiskUse=True))

    def op3():
        return [{"nazionalita": d["_id"]["naz"], "fascia": d["_id"]["fascia"], **{k: v for k, v in d.items() if k != "_id"}}
                for d in aggrega("OP3")()]

    mongo = {"OP1": mongo_op1(db), "OP3": op3, "OP7": mongo_op7(db, pipeline["OP7"][1]), "OP8": mongo_op8(db),
             "OP9": aggrega("OP9"), "OP10": aggrega("OP10"), "OP11": aggrega("OP11")}
    driver = None if args.solo_mongo else apri_neo4j(args)

    def cypher(op):
        testo = istruzioni(QUI / "neo4j" / "queries" / f"{op}.cypher")[0]
        return lambda: [r.data() for r in driver.execute_query(testo, database_=args.database, routing_="r").records]

    def togli_dedicati():
        for coll, _, nome in {i for v in DEDICATI.values() for i in v}:
            if nome in db[coll].index_information():
                db[coll].drop_index(nome)

    try:
        attesi = riferimenti(db)
        risultati = {}
        togli_dedicati()
        for op in ORDINE:
            funzioni = {"MongoDB": mongo[op]} | ({} if driver is None else {"Neo4j": cypher(op)})
            for nome, f in funzioni.items():
                try:
                    controlla(op, f(), attesi[op])
                except AssertionError as e:
                    print(f"{op} {nome}: risultato sbagliato, benchmark interrotto. {e}", file=sys.stderr)
                    return 1
            risultati[op] = cronometra(funzioni, args.ripetizioni)
            if op in DEDICATI:
                try:
                    for coll, campo, nome in DEDICATI[op]:
                        db[coll].create_index(campo, name=nome)
                    controlla(op, mongo[op](), attesi[op])
                    risultati[op] |= cronometra({CON_INDICI: mongo[op]}, args.ripetizioni)
                finally:
                    togli_dedicati()
            print(op, risultati[op], flush=True)
        ambiente = {"data": time.strftime("%Y-%m-%d %H:%M"), "sistema": platform.platform(), "processore": platform.processor(),
                    "cpu": os.cpu_count(), "python": platform.python_version(), "mongodb": client.server_info()["version"],
                    "ripetizioni": args.ripetizioni}
        if driver is None:
            print("Prova senza Neo4j: risultati non salvati")
            return 0
        r = driver.execute_query("CALL dbms.components() YIELD versions, edition RETURN versions[0] AS v, edition", database_=args.database).records[0]
        ambiente["neo4j"] = f"{r['v']} {r['edition']}"
    finally:
        if driver is not None:
            driver.close()
        client.close()

    (QUI / "benchmark_risultati.json").write_text(json.dumps({"ambiente": ambiente, "ms": risultati}, indent=2, ensure_ascii=False), encoding="utf-8")
    f = lambda t: f"{t['mediana']:.1f} ({t['min']:.1f}–{t['max']:.1f})"
    righe = ["# Tempi MongoDB e Neo4j", "", ", ".join(f"{k}: {v}" for k, v in ambiente.items()), "",
             "Mediana in ms (minimo–massimo), misurata dal client Python con esecuzioni alternate.", "",
             "| OP | MongoDB (indici HW1) | MongoDB (indici dedicati) | Neo4j | Piu' veloce, con gli indici migliori |",
             "| --- | ---: | ---: | ---: | --- |"]
    for op in ORDINE:
        base, dedicato, n = risultati[op]["MongoDB"], risultati[op].get(CON_INDICI), risultati[op]["Neo4j"]
        m = min((t for t in (base, dedicato) if t), key=lambda t: t["mediana"])
        primo, x, y = ("MongoDB", n, m) if m["mediana"] < n["mediana"] else ("Neo4j", m, n)
        righe.append(f"| {op} | {f(base)} | {f(dedicato) if dedicato else '–'} | {f(n)} | {primo}, {x['mediana'] / max(y['mediana'], 0.01):.1f}x |")
    righe += ["", "Indici dedicati, temporanei: " + "; ".join(f"{op} " + ", ".join(f"`{c}.{k}`" for c, k, _ in v) for op, v in DEDICATI.items()) + "."]
    (QUI / "benchmark_risultati.md").write_text("\n".join(righe) + "\n", encoding="utf-8")
    print("\n".join(righe[6:]) + "\n\nSalvato homework2/benchmark_risultati.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
