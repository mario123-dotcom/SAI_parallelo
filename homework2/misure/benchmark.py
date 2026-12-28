#!/usr/bin/env python3
"""
Tempi di MongoDB e Neo4j misurati nello stesso modo: stesso computer, stesso client (Python). La regola di misura
e' in connessione.py, la stessa di 02_profile.py: MongoDB con gli indici dell'homework 1 e Neo4j si alternano a giri;
MongoDB con indici dedicati si misura subito dopo.
Ogni operazione si misura anche con una pausa prima di ogni esecuzione: dopo un'attesa i tempi cambiano, soprattutto in Neo4j.

Le pipeline MongoDB si leggono dai file mongodb/OP*.js e le query da neo4j/queries/. OP1 e OP8 hanno anche una
parte svolta dall'applicazione: qui e' riscritta in Python ed e' compresa nel tempo. Prima di misurare, ogni risultato
e' confrontato con il riferimento indipendente di test_equivalenza.py: se non coincide lo script si ferma.
MongoDB si misura con i soli indici dell'homework 1 e, per OP8-OP11, anche con indici dedicati al nuovo workload:
temporanei, creati e tolti qui, cosi' le collezioni dell'homework 1 restano invariate. tiri e tocchi_zone hanno
sempre il loro indice. Neo4j ha gli indici del progetto.

Scrive benchmark_risultati.md e .json. Uso: python homework2/misure/benchmark.py [--solo-mongo]
"""
import argparse
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

from bson import json_util

from test_equivalenza import HW2, ORDINE, QUI, controlla, riferimenti
from connessione import REGOLA, MongoClient, apri_neo4j, cronometra, istruzioni, nazionale, opzioni, riassumi

BERARDI, KANE = "Domenico Berardi", "Harry Kane"
# indici dedicati alle nuove operazioni
NOME, CARRIERA = ("players", "name", "hw2_nome"), ("players", "career.club_qid", "hw2_career_club")
DEDICATI = {"OP8": [NOME, CARRIERA], "OP9": [CARRIERA], "OP10": [NOME], "OP11": [NOME]}
CON_INDICI = "MongoDB con indici dedicati"
PAUSA_MS, DOPO_PAUSA = 20, 30
# le due condizioni misurate: titolo della tabella e spiegazione
CONDIZIONI = {"Query ripetute": REGOLA,
              f"Dopo una pausa di {PAUSA_MS} ms": f"{DOPO_PAUSA} esecuzioni, ognuna preceduta da {PAUSA_MS} ms di attesa, che non si contano nel tempo"}
RIPETUTE, IN_PAUSA = CONDIZIONI


def leggi_pipeline(op, uri):
    """Collezione e pipeline del file .js, cosi' com'e'."""
    p = subprocess.run(["mongosh", uri, "--quiet", str(HW2 / "mongodb" / f"{op}.js")], env={**os.environ, "HW2_MODO": "pipeline"},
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


def mongo_op8(db):
    """Ricerca in ampiezza: una query $elemMatch per ogni livello di club."""
    campi = {"name": 1, "career.club_qid": 1, "career.club": 1, "career.apps": 1, "career.national_team": 1}

    def giocate(p):
        return [v for v in p["career"] if (v["apps"] or 0) > 0 and not nazionale(v)]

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


def cronometra_dopo_pausa(funzioni):
    """Come una richiesta isolata: si attende, poi si misura una sola esecuzione. Va chiamata dopo cronometra, a piani gia' pronti."""
    tempi = {k: [] for k in funzioni}
    for k, f in funzioni.items():
        for _ in range(DOPO_PAUSA):
            time.sleep(PAUSA_MS / 1000)
            t = time.perf_counter()
            f()
            tempi[k].append((time.perf_counter() - t) * 1000)
    return {k: riassumi(v) for k, v in tempi.items()}


def confronto(tempi):
    """Database piu' veloce, con gli indici migliori, e di quante volte."""
    m, n = min(tempi[k]["mediana"] for k in ("MongoDB", CON_INDICI) if k in tempi), tempi["Neo4j"]["mediana"]
    return ("MongoDB" if m < n else "Neo4j"), max(m, n) / max(min(m, n), 0.01)


def rapporto(ambiente, risultati):
    """Testo di benchmark_risultati.md: una tabella per condizione, con le stesse colonne."""
    f = lambda t: f"{t['mediana']:.1f} ({t['min']:.1f}–{t['max']:.1f})" if t else "–"
    righe = ["# Tempi MongoDB e Neo4j", "", ", ".join(f"{k}: {v}" for k, v in ambiente.items()), "",
             "Mediana in ms (minimo–massimo), misurata dal client Python. Le due tabelle usano gli stessi indici.", ""]
    for titolo, spiegazione in CONDIZIONI.items():
        righe += [f"## {titolo}", "", f"{spiegazione}.", "",
                  "| OP | MongoDB (indici HW1) | MongoDB (indici dedicati) | Neo4j | Piu' veloce, con gli indici migliori |",
                  "| --- | ---: | ---: | ---: | --- |"]
        for op, t in risultati[titolo].items():
            primo, volte = confronto(t)
            righe.append(f"| {op} | {f(t['MongoDB'])} | {f(t.get(CON_INDICI))} | {f(t['Neo4j'])} | {primo}, {volte:.1f}x |")
        righe.append("")
    cambi = vincitori_diversi(risultati)
    righe += ["## Vincitore diverso tra le due tabelle", "",
              *([f"- {op}: {a} con le query ripetute, {b} dopo la pausa" for op, (a, b) in cambi.items()] or ["Nessuno."]), "",
              "Indici dedicati, temporanei: " + "; ".join(f"{op} " + ", ".join(f"`{c}.{k}`" for c, k, _ in v) for op, v in DEDICATI.items()) + ".",
              "`tiri` e `tocchi_zone`, create per l'homework 2, hanno il loro indice su `player_id` in entrambe le colonne MongoDB."]
    return "\n".join(righe) + "\n"


def vincitori_diversi(risultati):
    coppie = {op: (confronto(risultati[RIPETUTE][op])[0], confronto(risultati[IN_PAUSA][op])[0]) for op in risultati[RIPETUTE]}
    return {op: c for op, c in coppie.items() if c[0] != c[1]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mongo", default="mongodb://localhost:27017/dms_giovani", help="URI completa del database MongoDB")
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

    mongo = {"OP1": mongo_op1(db), "OP3": op3, "OP7": aggrega("OP7"), "OP8": mongo_op8(db),
             "OP9": aggrega("OP9"), "OP10": aggrega("OP10"), "OP11": aggrega("OP11")}
    driver = None if args.solo_mongo else apri_neo4j(args)

    def cypher(op):
        testo = istruzioni(HW2 / "neo4j" / "queries" / f"{op}.cypher")[0]
        return lambda: [r.data() for r in driver.execute_query(testo, database_=args.database, routing_="r").records]

    def togli_dedicati():
        for coll, _, nome in {i for v in DEDICATI.values() for i in v}:
            if nome in db[coll].index_information():
                db[coll].drop_index(nome)

    try:
        attesi = riferimenti(db)
        risultati = {c: {} for c in CONDIZIONI}

        def misura(op, funzioni):
            risultati[RIPETUTE].setdefault(op, {}).update(cronometra(funzioni))
            risultati[IN_PAUSA].setdefault(op, {}).update(cronometra_dopo_pausa(funzioni))

        togli_dedicati()
        for op in ORDINE:
            funzioni = {"MongoDB": mongo[op]} | ({} if driver is None else {"Neo4j": cypher(op)})
            for nome, f in funzioni.items():
                try:
                    controlla(op, f(), attesi[op])
                except AssertionError as e:
                    print(f"{op} {nome}: risultato sbagliato, benchmark interrotto. {e}", file=sys.stderr)
                    return 1
            misura(op, funzioni)
            if op in DEDICATI:
                try:
                    for coll, campo, nome in DEDICATI[op]:
                        db[coll].create_index(campo, name=nome)
                    controlla(op, mongo[op](), attesi[op])
                    misura(op, {CON_INDICI: mongo[op]})
                finally:
                    togli_dedicati()
            print(op, {c: r[op] for c, r in risultati.items()}, flush=True)
        ambiente = {"data": time.strftime("%Y-%m-%d %H:%M"), "sistema": platform.platform(), "processore": platform.processor(),
                    "cpu": os.cpu_count(), "python": platform.python_version(), "mongodb": client.server_info()["version"]}
        if driver is None:
            print("Prova senza Neo4j: risultati non salvati")
            return 0
        r = driver.execute_query("CALL dbms.components() YIELD versions, edition RETURN versions[0] AS v, edition", database_=args.database).records[0]
        ambiente["neo4j"] = f"{r['v']} {r['edition']}"
    finally:
        if driver is not None:
            driver.close()
        client.close()

    dati = {"ambiente": ambiente, "condizioni": CONDIZIONI, "ms": risultati, "vincitore_diverso": vincitori_diversi(risultati)}
    (QUI / "benchmark_risultati.json").write_text(json.dumps(dati, indent=2, ensure_ascii=False), encoding="utf-8")
    testo = rapporto(ambiente, risultati)
    (QUI / "benchmark_risultati.md").write_text(testo, encoding="utf-8")
    print("\n" + testo + "\nSalvato homework2/misure/benchmark_risultati.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
