#!/usr/bin/env python3
"""
Costruisce il grafo Neo4j leggendo il database MongoDB dell'homework 1.

Prerequisiti: MongoDB con dms_giovani, le collezioni tiri, tocchi_zone e allenatori_giocatore (mongodb/00_*.js), Neo4j acceso.
Ordine: vincoli, nodi, relazioni, confronto dei conteggi con MongoDB.
Se il database Neo4j contiene gia' dei dati lo script si ferma: --ricrea li CANCELLA e riparte.

Uso: python homework2/neo4j/import/01_mongodb_to_neo4j.py [--ricrea]
"""
import argparse
import json
import sys
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI.parent))
from connessione import MongoClient, apri_neo4j, istruzioni, nazionale, opzioni  # noqa: E402

BLOCCO = 5000

NODI = {
    "Giocatore": "UNWIND $righe AS r CREATE (n:Giocatore) SET n = r",
    "Partita": "UNWIND $righe AS r CREATE (n:Partita) SET n = r",
    "Club": "UNWIND $righe AS r CREATE (n:Club) SET n = r",
    "Nazionale": "UNWIND $righe AS r CREATE (n:Nazionale) SET n = r",
    "Allenatore": "UNWIND $righe AS r CREATE (n:Allenatore) SET n = r",
    "Tiro": "UNWIND $righe AS r CREATE (n:Tiro) SET n = r",
    "Passaggio": "UNWIND $righe AS r CREATE (n:Passaggio) SET n = r",
    "Zona": "UNWIND $righe AS r CREATE (n:Zona) SET n = r",
}
# PORTA_A arriva a un altro passaggio o al tiro: due righe, cosi' ogni ricerca usa l'indice della sua label
RELAZIONI = {
    "HA_GIOCATO": "MATCH (a:Giocatore {id: r.da}) MATCH (b:Partita {id: r.a}) CREATE (a)-[x:HA_GIOCATO]->(b)",
    "GIOCA_PER": "MATCH (a:Giocatore {id: r.da}) MATCH (b:Club {qid: r.a}) CREATE (a)-[x:GIOCA_PER]->(b)",
    "CARRIERA": "MATCH (a:Giocatore {id: r.da}) MATCH (b:Club {qid: r.a}) CREATE (a)-[x:CARRIERA]->(b)",
    "CONVOCATO": "MATCH (a:Giocatore {id: r.da}) MATCH (b:Nazionale {qid: r.a}) CREATE (a)-[x:CONVOCATO]->(b)",
    "DISPUTA": "MATCH (a:Club {qid: r.da}) MATCH (b:Partita {id: r.a}) CREATE (a)-[x:DISPUTA]->(b)",
    "HA_ALLENATO": "MATCH (a:Allenatore {id: r.da}) MATCH (b:Club {qid: r.a}) CREATE (a)-[x:HA_ALLENATO]->(b)",
    "ALLENATO_DA": "MATCH (a:Giocatore {id: r.da}) MATCH (b:Allenatore {id: r.a}) CREATE (a)-[x:ALLENATO_DA]->(b)",
    "TIRA": "MATCH (a:Giocatore {id: r.da}) MATCH (b:Tiro {id: r.a}) CREATE (a)-[x:TIRA]->(b)",
    "ESEGUE": "MATCH (a:Giocatore {id: r.da}) MATCH (b:Passaggio {id: r.a}) CREATE (a)-[x:ESEGUE]->(b)",
    "PORTA_A:Passaggio": "MATCH (a:Passaggio {id: r.da}) MATCH (b:Passaggio {id: r.a}) CREATE (a)-[x:PORTA_A]->(b)",
    "PORTA_A:Tiro": "MATCH (a:Passaggio {id: r.da}) MATCH (b:Tiro {id: r.a}) CREATE (a)-[x:PORTA_A]->(b)",
    "TOCCA": "MATCH (a:Giocatore {id: r.da}) MATCH (b:Zona {nome: r.a}) CREATE (a)-[x:TOCCA]->(b)",
}


def giorno(v):
    return v.date() if v else None


def pieni(d):
    """In Neo4j una proprieta' null non esiste: la si omette."""
    return {k: v for k, v in d.items() if v is not None}


def estrai(db):
    """Trasforma i documenti in righe per nodi e relazioni."""
    squadre = {t["_id"]: t for t in db.teams.find()}
    qid_di = {i: t["wikidata_qid"] for i, t in squadre.items()}
    giocatori = list(db.players.find())
    nodi, rel = {k: [] for k in NODI}, {k: [] for k in RELAZIONI}

    club = {t["wikidata_qid"]: {"qid": t["wikidata_qid"], "nome": t["name"], "team_id": t["_id"],
                                "campionato": t["competition"], "giovanile": False} for t in squadre.values()}
    nazionali = {}
    for g in giocatori:
        w = g.get("wikidata") or {}
        nodi["Giocatore"].append(pieni({
            "id": g["_id"], "nome": g["name"], "soprannome": g.get("nickname"), "nazionalita": g["nationality"],
            "nascita": giorno(w.get("dob")), "minuti": g["season_totals"]["minutes"]}))
        for v in g["career"]:
            qid, in_nazionale = v["club_qid"], nazionale(v)
            (nazionali if in_nazionale else club).setdefault(
                qid, {"qid": qid, "nome": v["club"], "giovanile": bool(v["youth_team"])})
            rel["CONVOCATO" if in_nazionale else "CARRIERA"].append({"da": g["_id"], "a": qid, "p": pieni({
                "inizio": giorno(v["start"]), "fine": giorno(v["end"]), "prestito": bool(v["loan"]),
                "presenze": v["apps"], "gol": v["goals"], "giovanile": bool(v["youth_team"])})})
    nodi["Club"], nodi["Nazionale"] = list(club.values()), list(nazionali.values())

    per_squadra = {}
    for m in db.matches.find():
        nodi["Partita"].append({"id": m["_id"], "data": giorno(m["match_date"]), "campionato": m["competition"],
                                "stagione": m["season"]})
        for lato in ("home", "away"):
            rel["DISPUTA"].append({"da": qid_di[m[lato]["team_id"]], "a": m["_id"],
                                   "p": {"casa": lato == "home", "gol": m[lato]["score"],
                                         "team_id": m[lato]["team_id"], "squadra": m[lato]["name"],
                                         "allenatori_id": [a["coach_id"] for a in m[lato]["managers"]],
                                         "allenatori_nomi": [a["name"] for a in m[lato]["managers"]]}})
    for a in db.appearances.find():
        rel["HA_GIOCATO"].append({"da": a["player_id"], "a": a["match_id"], "p": pieni({
            "minuti": a["minutes"], "titolare": a["started"], "eta": a["age_at_match"],
            "team_id": a["team_id"], "nazionalita": a["nationality"], "nome": a["player_name"]})})
        if a["season"] != "2015/2016":
            continue
        s = per_squadra.setdefault((a["player_id"], a["team_id"]), {"presenze": 0, "minuti": 0.0})
        s["minuti"] = round(s["minuti"] + a["minutes"], 1)
        s["presenze"] += a["minutes"] > 0
    rel["GIOCA_PER"] = [{"da": g, "a": qid_di[t], "p": s} for (g, t), s in per_squadra.items()]

    # un passaggio puo' stare nella catena di piu' tiri (per esempio dopo una respinta): nodo e archi si creano una volta
    autori, archi = {}, {"Passaggio": set(), "Tiro": set()}
    for t in db.tiri.find():
        nodi["Tiro"].append({"id": t["_id"], "xg": t["xg"], "gol": t["gol"]})
        rel["TIRA"].append({"da": t["player_id"], "a": t["_id"], "p": {}})
        arrivo, etichetta = t["_id"], "Tiro"
        for c in t["catena"]:
            autori[c["id"]] = c["player_id"]
            archi[etichetta].add((c["id"], arrivo))
            arrivo, etichetta = c["id"], "Passaggio"
    nodi["Passaggio"] = [{"id": i} for i in autori]
    rel["ESEGUE"] = [{"da": g, "a": i, "p": {}} for i, g in autori.items()]
    for etichetta, coppie in archi.items():
        rel[f"PORTA_A:{etichetta}"] = [{"da": da, "a": a, "p": {}} for da, a in coppie]

    for z in db.tocchi_zone.find():
        rel["TOCCA"].append({"da": z["player_id"], "a": z["zona"],
                             "p": {"azioni": z["azioni"], "quota": float(z["quota"]),
                                   "xg_tiri": float(z["xg_tiri"]), "xg_creato": float(z["xg_creato"])}})
    nodi["Zona"] = [{"nome": z} for z in sorted({r["a"] for r in rel["TOCCA"]})]

    for c in db.coaches.find():
        nodi["Allenatore"].append(pieni({"id": c["_id"], "nome": c["name"], "nascita": giorno(c.get("dob"))}))
    for t in squadre.values():
        for s in t["manager_spells"]:
            for c in s["coach_ids"]:
                rel["HA_ALLENATO"].append({"da": c, "a": t["wikidata_qid"], "p": {
                    "dal": giorno(s["from"]), "al": giorno(s["to"]), "partite": s["matches"]}})
    rel["ALLENATO_DA"] = [{"da": g["_id"], "a": c, "p": {}} for g in db.allenatori_giocatore.find() for c in g["allenatori"]]
    return nodi, rel


def carica(esegui, nodi, rel):
    for etichetta, righe in nodi.items():
        for i in range(0, len(righe), BLOCCO):
            esegui(NODI[etichetta], righe=righe[i:i + BLOCCO])
        print(f"  (:{etichetta}) {len(righe)}")
    for tipo, righe in rel.items():
        query = f"UNWIND $righe AS r {RELAZIONI[tipo]} SET x = r.p"
        for i in range(0, len(righe), BLOCCO):
            esegui(query, righe=righe[i:i + BLOCCO])
        print(f"  [:{tipo}] {len(righe)}")


def conta(esegui):
    n = {f"(:{e})": esegui(f"MATCH (n:{e}) RETURN count(n) AS n")[0]["n"] for e in NODI}
    for t in RELAZIONI:
        tipo, _, arrivo = t.partition(":")
        n[f"[:{t}]"] = esegui(f"MATCH ()-[r:{tipo}]->({':' + arrivo if arrivo else ''}) RETURN count(r) AS n")[0]["n"]
    return n


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mongo", default="mongodb://localhost:27017")
    ap.add_argument("--db", default="dms_giovani")
    ap.add_argument("--ricrea", action="store_true", help="CANCELLA tutti i dati del database Neo4j e ricarica")
    opzioni(ap)
    args = ap.parse_args()

    db = MongoClient(args.mongo, serverSelectionTimeoutMS=5000)[args.db]
    for nome, script in (("tiri", "00_tiri"), ("tocchi_zone", "00_tocchi_zone"), ("allenatori_giocatore", "00_allenatori")):
        if not db[nome].estimated_document_count():
            print(f"Manca la collezione {nome}: eseguire prima mongodb/{script}.js")
            return 2
    print("Lettura da MongoDB...")
    nodi, rel = estrai(db)

    with apri_neo4j(args) as driver:
        def esegui(query, **parametri):
            return driver.execute_query(query, parametri, database_=args.database).records

        if esegui("MATCH (n) RETURN count(n) AS n")[0]["n"]:
            if not args.ricrea:
                print("Il database Neo4j non e' vuoto. Con --ricrea i dati presenti vengono CANCELLATI.")
                return 2
            while esegui("MATCH (n) WITH n LIMIT 5000 DETACH DELETE n RETURN count(*) AS n")[0]["n"]:
                pass
        for s in istruzioni(QUI.parent / "schema" / "01_vincoli.cypher"):
            esegui(s)
        esegui("CALL db.awaitIndexes(300)")
        print("Scrittura in Neo4j...")
        carica(esegui, nodi, rel)

        attesi = {f"(:{e})": len(r) for e, r in nodi.items()} | {f"[:{t}]": len(r) for t, r in rel.items()}
        trovati = conta(esegui)
        for s in istruzioni(QUI.parent / "schema" / "02_indici.cypher"):
            esegui(s)
        esegui("CALL db.awaitIndexes(300)")
    (QUI / "conteggi.json").write_text(json.dumps(trovati, indent=2), encoding="utf-8")
    diversi = {k: (v, trovati[k]) for k, v in attesi.items() if v != trovati[k]}
    print("Conteggi uguali a MongoDB" if not diversi else f"CONTEGGI DIVERSI (attesi, trovati): {diversi}")
    return 1 if diversi else 0


if __name__ == "__main__":
    sys.exit(main())
