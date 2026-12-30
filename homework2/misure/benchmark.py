#!/usr/bin/env python3
"""
Lavoro fatto e tempi di MongoDB e Neo4j, misurati nello stesso modo: stesso computer, stesso client (Python), stessa
regola (e' in connessione.py, la stessa di profile/misura_indici.py).

Le pipeline MongoDB si leggono dai file mongodb/OP*.js e le query da neo4j/queries/. OP1, OP2 e OP8 hanno anche una
parte svolta dall'applicazione: qui e' riscritta in Python ed e' compresa nel tempo. OP5 e' una scrittura, riscritta in
Python anche lei: alterna due valori, compreso il commit, e alla fine rimette quello originale. Prima di misurare, ogni risultato
e' confrontato con il riferimento indipendente di test_equivalenza.py: se non coincide lo script si ferma.
MongoDB si misura con i soli indici dell'homework 1 e, per OP5 e OP9-OP11, anche con indici dedicati al nuovo workload:
temporanei, creati e tolti qui, cosi' le collezioni dell'homework 1 restano invariate. Le collezioni create per
l'homework 2 hanno sempre i loro indici. Neo4j ha gli indici del progetto.
Il lavoro si legge da explain in MongoDB (documenti letti) e da PROFILE in Neo4j (db hits).

Scrive benchmark_risultati.md e .json. Uso: python homework2/misure/benchmark.py [--solo-mongo]
"""
import argparse
import json
import os
import platform
import subprocess
import sys
import time
from itertools import cycle
from pathlib import Path

from bson import json_util
from pymongo.monitoring import CommandListener

from test_equivalenza import DA, HW2, JUVENTUS, ORDINE, PARTITA_OP5, QUI, RITORNO, ROMAGNOLI, controlla, riferimenti
from connessione import MINUTI_OP5, REGOLA, MongoClient, apri_neo4j, cronometra, opzioni, query_di, risultato

BERARDI, KANE = "Domenico Berardi", "Harry Kane"
# indici dedicati alle nuove operazioni
NOME, SQUADRA = ("players", "name", "hw2_nome"), ("teams", "wikidata_qid", "hw2_squadra_qid")
PRESENZE = ("appearances", "player_id", "hw2_presenze_giocatore")
DEDICATI = {"OP5": [PRESENZE], "OP9": [SQUADRA], "OP10": [NOME], "OP11": [NOME]}
CON_INDICI = "MongoDB con indici dedicati"
GRAPH_LOOKUP = "OP8 con $graphLookup"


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


def mongo_op2(db):
    """OP2.js in Python: profilo, passaggi con una sola ricerca per tutti gli eventi collegati, tiri della squadra."""
    giorno = lambda d: d.date().isoformat() if d else None

    def esegui():
        profilo = []
        for g in db.players.find({"_id": ROMAGNOLI}, {"name": 1, "nationality": 1, "wikidata.dob": 1, "wikidata.birthplace": 1,
                                                      "season_totals.minutes": 1, "career": 1}):
            w = g.get("wikidata") or {}
            profilo.append(dict(giocatore=g["name"], nazionalita=g["nationality"], nascita=giorno(w.get("dob")),
                                luogo_nascita=w.get("birthplace"), minuti=g["season_totals"]["minutes"],
                                carriera=[dict(qid=v["club_qid"], squadra=v["club"], inizio=giorno(v["start"]), fine=giorno(v["end"]),
                                               prestito=v["loan"], presenze=v["apps"], gol=v["goals"]) for v in g["career"]]))
        passaggi = list(db.events.find({"player.id": ROMAGNOLI, "type": "Pass"}, {"match_date": 1, "minute": 1, "second": 1, "related_events": 1})
                        .sort([("match_date", 1), ("index", 1)]))
        collegati = [i for e in passaggi for i in e.get("related_events") or []]
        tipo = {e["_id"]: e["type"] for e in db.events.find({"_id": {"$in": collegati}}, {"type": 1})}
        tiri = db.events.find({"type": "Shot", "team.id": JUVENTUS, "match_date": {"$gte": RITORNO}},
                              {"match_date": 1, "minute": 1, "player.name": 1, "shot.statsbomb_xg": 1, "shot.outcome": 1})
        return dict(profilo=profilo,
                    passaggi=[dict(data=giorno(e["match_date"]), minuto=e["minute"], secondo=e["second"],
                                   collegati=[tipo[i] for i in e.get("related_events") or [] if i in tipo]) for e in passaggi],
                    tiri=[dict(data=giorno(e["match_date"]), minuto=e["minute"], giocatore=e["player"]["name"],
                               xg=e["shot"]["statsbomb_xg"], gol=e["shot"]["outcome"] == "Goal")
                          for e in tiri.sort([("match_date", 1), ("index", 1)])])
    return esegui


def correggi_op5(db, minuti):
    """OP5.js in Python: corregge i minuti nelle quattro collezioni, in una transazione, e ricalcola i totali."""
    def scrivi(s):
        db.matches.update_one({"_id": PARTITA_OP5, "lineups.player_id": DA}, {"$set": {"lineups.$.minutes": minuti}}, session=s)
        db.appearances.update_one({"_id": f"{PARTITA_OP5}-{DA}"}, {"$set": {"minutes": minuti}}, session=s)
        squadre = {r["_id"]: r["minuti"] for r in db.appearances.aggregate(
            [{"$match": {"player_id": DA}}, {"$group": {"_id": "$team_id", "minuti": {"$sum": "$minutes"}}}], session=s)}
        totale = round(sum(squadre.values()), 1)
        g = db.players.find_one_and_update({"_id": DA}, {"$set": {"season_totals.minutes": totale}}, {"name": 1}, session=s)
        for t, n in squadre.items():
            db.minuti_squadra.update_one({"_id": f"{DA}-{t}"}, {"$set": {"minuti": round(n, 1)}}, session=s)
        # Berardi ha giocato in una sola squadra
        return [{"giocatore": g["name"], "minuti": minuti, "totale": totale, "in_squadra": round(next(iter(squadre.values())), 1)}]
    with db.client.start_session() as sessione:
        return sessione.with_transaction(scrivi)


def mongo_op5(db):
    valori = cycle(MINUTI_OP5)
    return lambda: correggi_op5(db, next(valori))


def mongo_op8(db):
    """La ricerca per livelli di OP8.js: dai due giocatori, finche' i due lati non hanno un allenatore in comune."""
    def esegui():
        estremi = {g["nome"]: g for g in db.allenatori_giocatore.find({"nome": {"$in": [BERARDI, KANE]}})}
        lati = [{"giocatori": {g["_id"]: (g["nome"], None)}, "allenatori": dict.fromkeys(g["allenatori"], g["_id"]),
                 "fronte": g["allenatori"]} for g in (estremi[BERARDI], estremi[KANE])]
        allenatori = 1
        while (comune := next((c for c in lati[0]["fronte"] if c in lati[1]["fronte"]), None)) is None:
            lato, allenatori = min(lati, key=lambda x: len(x["fronte"])), allenatori + 1
            if not lato["fronte"] or allenatori > 5:
                return None
            nuovi = []
            for g in db.allenatori_giocatore.find({"allenatori": {"$in": lato["fronte"]}}):
                if g["_id"] in lato["giocatori"]:
                    continue
                lato["giocatori"][g["_id"]] = g["nome"], next(c for c in g["allenatori"] if c in lato["fronte"])
                for c in g["allenatori"]:
                    if c not in lato["allenatori"]:
                        lato["allenatori"][c] = g["_id"]
                        nuovi.append(c)
            lato["fronte"] = nuovi
        meta = []
        for lato in lati:
            passi, c = [], comune
            while c is not None:
                pid = lato["allenatori"][c]
                nome, c = lato["giocatori"][pid]
                passi += [(pid, nome)] + ([(c, None)] if c is not None else [])
            meta.append(passi)
        passi = [*reversed(meta[0]), (comune, None), *meta[1]]
        ids = [i for i, _ in passi]
        nomi = {c["_id"]: c["name"] for c in db.coaches.find({"_id": {"$in": ids[1::2]}}, {"name": 1})}
        return {"allenatori": allenatori, "catena": [nome or nomi[i] for i, nome in passi], "ids": ids}
    return esegui


def operazioni_mongo(db, pipeline):
    aggrega = lambda op: lambda: list(db[pipeline[op][0]].aggregate(pipeline[op][1], allowDiskUse=True))

    def op3():
        return [{"nazionalita": d["_id"]["naz"], "fascia": d["_id"]["fascia"], **{k: v for k, v in d.items() if k != "_id"}}
                for d in aggrega("OP3")()]

    return {"OP1": mongo_op1(db), "OP2": mongo_op2(db), "OP3": op3, "OP5": mongo_op5(db), "OP7": aggrega("OP7"), "OP8": mongo_op8(db), "OP9": aggrega("OP9"),
            "OP10": aggrega("OP10"), "OP11": aggrega("OP11"), GRAPH_LOOKUP: aggrega("OP8")}


# campi di sessione e transazione, che explain non accetta
SESSIONE = {"lsid", "txnNumber", "startTransaction", "autocommit", "readConcern", "writeConcern"}


class Registro(CommandListener):
    """Annota le query inviate a MongoDB, per poterle ripetere con explain."""
    def __init__(self):
        self.query = []

    def started(self, event):
        if event.command_name in ("find", "aggregate", "update", "findAndModify"):
            self.query.append({k: v for k, v in event.command.items() if k not in SESSIONE and not k.startswith("$")})

    def succeeded(self, event):
        pass

    def failed(self, event):
        pass


def documenti_letti(db, registro, f):
    """Somma, da explain, dei documenti letti da tutte le query di f, compresi i $lookup. None se explain non li riporta."""
    registro.query.clear()
    f()
    totale = 0
    for q in list(registro.query):
        e = db.command("explain", q, verbosity="executionStats")
        # una pipeline divisa in stadi ha il piano iniziale in $cursor e i totali di ogni $lookup nel suo stadio
        stadi = e.get("stages", [])
        totale += (stadi[0]["$cursor"] if stadi else e)["executionStats"]["totalDocsExamined"]
        for s in stadi[1:]:
            if "$graphLookup" in s:
                return None
            totale += s.get("totalDocsExamined", 0)
    return totale


def db_hits(piano):
    return piano.get("dbHits", 0) + sum(db_hits(p) for p in piano.get("children", []))


def confronto(m):
    """Database piu' veloce, con gli indici migliori, e di quante volte."""
    a, b = min(m[k]["ms"]["mediana"] for k in ("MongoDB", CON_INDICI) if k in m), m["Neo4j"]["ms"]["mediana"]
    return f"{'MongoDB' if a < b else 'Neo4j'}, {max(a, b) / min(a, b):.1f}x"


def rapporto(ambiente, risultati):
    """Testo di benchmark_risultati.md."""
    numero = lambda n: "non riportati" if n is None else f"{n:,}".replace(",", ".")
    ms = lambda t: f"{t['mediana']:.2f} ({t['min']:.2f}–{t['max']:.2f})"
    celle = lambda m: f"{numero(m['lavoro'])} | {ms(m['ms'])}" if m else "– | –"
    righe = ["# Lavoro e tempi di MongoDB e Neo4j", "", ", ".join(f"{k}: {v}" for k, v in ambiente.items()), "",
             f"{REGOLA}, misurata dal client Python. Tempi in ms, tra parentesi minimo e massimo.", "",
             "| OP | Documenti letti, indici HW1 | ms MongoDB, indici HW1 | Documenti letti, indici dedicati | ms MongoDB, indici dedicati "
             "| db hits Neo4j | ms Neo4j | Piu' veloce, con gli indici migliori |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    # OP8 ha due righe: una sola query, come le altre operazioni, e la ricerca scritta nell'applicazione
    voci = []
    for op, m in risultati.items():
        if op == "OP8":
            voci += [("OP8, una query (`$graphLookup`)", {**risultati[GRAPH_LOOKUP], "Neo4j": m["Neo4j"]}),
                     ("OP8, ricerca nell'applicazione", m)]
        elif op != GRAPH_LOOKUP:
            voci.append((op, m))
    righe += [f"| {nome} | {celle(m['MongoDB'])} | {celle(m.get(CON_INDICI))} | {celle(m['Neo4j'])} | {confronto(m)} |"
              for nome, m in voci]
    return "\n".join(righe + [
        "", "Documenti letti e db hits sono unita' diverse e non si confrontano tra loro: dicono quanto lavora ogni database, non chi lavora meno.",
        "I documenti letti comprendono quelli dei `$lookup` e, se un'operazione usa piu' query, sono la somma di tutte.", "",
        "explain non riporta i documenti letti da `$graphLookup`.",
        f"Risultati verificati prima delle misure, nei due database: {len(ORDINE)} operazioni su {len(ORDINE)}.", "",
        "Indici dedicati, temporanei: " + "; ".join(f"{op} " + ", ".join(f"`{c}.{k}`" for c, k, _ in v) for op, v in DEDICATI.items()) + ".",
        "Le collezioni create per l'homework 2 (`tiri`, `tocchi_zone`, `allenatori_giocatore`, `minuti_squadra`) hanno sempre i loro indici."]) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mongo", default="mongodb://localhost:27017/dms_giovani", help="URI completa del database MongoDB")
    ap.add_argument("--solo-mongo", action="store_true", help="prova senza Neo4j: non salva i risultati")
    opzioni(ap)
    args = ap.parse_args()

    client = MongoClient(args.mongo, serverSelectionTimeoutMS=5000)
    db = client.get_default_database()
    pipeline = {op: leggi_pipeline(op, args.mongo) for op in ("OP3", "OP7", "OP8", "OP9", "OP10", "OP11")}
    mongo = operazioni_mongo(db, pipeline)
    # il registro sta su una connessione a parte, per non pesare sui tempi
    registro = Registro()
    osservato = MongoClient(args.mongo, event_listeners=[registro])
    da_contare = operazioni_mongo(osservato.get_default_database(), pipeline)
    driver = None if args.solo_mongo else apri_neo4j(args)

    def misura_mongo(op):
        return {"lavoro": documenti_letti(db, registro, da_contare[op]), "ms": cronometra(mongo[op])}

    minuti = cycle(MINUTI_OP5)

    def corregge_neo4j(prefisso="", valore=None):
        return driver.execute_query(prefisso + query_di("OP5")[0], minuti=valore or next(minuti), database_=args.database)

    def cypher(op):
        if op == "OP5":
            return lambda: [r.data() for r in corregge_neo4j().records]
        return lambda: risultato(op, lambda q: [r.data() for r in driver.execute_query(q, database_=args.database, routing_="r").records])

    def misura_neo4j(op, f):
        profili = [corregge_neo4j("PROFILE ")] if op == "OP5" else [
            driver.execute_query("PROFILE " + q, database_=args.database) for q in query_di(op)]
        return {"lavoro": sum(db_hits(p.summary.profile) for p in profili), "ms": cronometra(f)}

    def togli_dedicati():
        for coll, _, nome in {i for v in DEDICATI.values() for i in v}:
            if nome in db[coll].index_information():
                db[coll].drop_index(nome)

    try:
        attesi = riferimenti(db)
        attesi[GRAPH_LOOKUP] = attesi["OP8"]
        risultati = {}
        togli_dedicati()
        for op in (*ORDINE, GRAPH_LOOKUP):
            funzioni = {"MongoDB": mongo[op]} | ({"Neo4j": cypher(op)} if driver and op in ORDINE else {})
            for nome, f in funzioni.items():
                try:
                    controlla(op.split()[0], f(), attesi[op])
                except AssertionError as e:
                    print(f"{op} {nome}: risultato sbagliato, benchmark interrotto. {e}", file=sys.stderr)
                    return 1
            m = risultati[op] = {"MongoDB": misura_mongo(op)}
            if op in DEDICATI:
                try:
                    for coll, campo, nome in DEDICATI[op]:
                        db[coll].create_index(campo, name=nome)
                    controlla(op, mongo[op](), attesi[op])
                    m[CON_INDICI] = misura_mongo(op)
                finally:
                    togli_dedicati()
            if "Neo4j" in funzioni:
                m["Neo4j"] = misura_neo4j(op, funzioni["Neo4j"])
            print(op, m, flush=True)
        ambiente = {"data": time.strftime("%Y-%m-%d %H:%M"), "sistema": platform.platform(), "processore": platform.processor(),
                    "cpu": os.cpu_count(), "python": platform.python_version(), "mongodb": client.server_info()["version"]}
        if driver is None:
            print("Prova senza Neo4j: risultati non salvati")
            return 0
        r = driver.execute_query("CALL dbms.components() YIELD versions, edition RETURN versions[0] AS v, edition", database_=args.database).records[0]
        ambiente["neo4j"] = f"{r['v']} {r['edition']}"
    finally:
        correggi_op5(db, MINUTI_OP5[1])   # OP5: si rimette il valore originale
        if driver is not None:
            corregge_neo4j(valore=MINUTI_OP5[1])
            driver.close()
        client.close()
        osservato.close()

    dati = {"ambiente": ambiente, "regola": REGOLA, "misure": risultati}
    (QUI / "benchmark_risultati.json").write_text(json.dumps(dati, indent=2, ensure_ascii=False), encoding="utf-8")
    testo = rapporto(ambiente, risultati)
    (QUI / "benchmark_risultati.md").write_text(testo, encoding="utf-8")
    print("\n" + testo + "\nSalvato homework2/misure/benchmark_risultati.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
