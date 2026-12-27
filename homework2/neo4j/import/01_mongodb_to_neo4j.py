#!/usr/bin/env python3
"""
Costruisce il grafo Neo4j leggendo il database MongoDB dell'homework 1.

Prerequisiti: MongoDB con dms_giovani, la collezione passes (mongodb/00_passaggi.js), Neo4j acceso.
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
from connessione import MongoClient, apri_neo4j, istruzioni, opzioni  # noqa: E402

BLOCCO = 5000
# club che nell'homework 1 hanno national_team = true solo perche' il nome contiene "National"
FALSE_NAZIONALI = {"Q1051147", "Q6048161"}  # Enyimba International, International Allies

NODI = {
    "Giocatore": "UNWIND $righe AS r CREATE (n:Giocatore) SET n = r",
    "Partita": "UNWIND $righe AS r CREATE (n:Partita) SET n = r",
    "Club": "UNWIND $righe AS r CREATE (n:Club) SET n = r",
    "Nazionale": "UNWIND $righe AS r CREATE (n:Nazionale) SET n = r",
    "Allenatore": "UNWIND $righe AS r CREATE (n:Allenatore) SET n = r",
}
RELAZIONI = {
    "HA_GIOCATO": "MATCH (a:Giocatore {id: r.da}) MATCH (b:Partita {id: r.a}) CREATE (a)-[x:HA_GIOCATO]->(b)",
    "GIOCA_PER": "MATCH (a:Giocatore {id: r.da}) MATCH (b:Club {qid: r.a}) CREATE (a)-[x:GIOCA_PER]->(b)",
    "PASSA_A": "MATCH (a:Giocatore {id: r.da}) MATCH (b:Giocatore {id: r.a}) CREATE (a)-[x:PASSA_A]->(b)",
    "CARRIERA": "MATCH (a:Giocatore {id: r.da}) MATCH (b:Club {qid: r.a}) CREATE (a)-[x:CARRIERA]->(b)",
    "CONVOCATO": "MATCH (a:Giocatore {id: r.da}) MATCH (b:Nazionale {qid: r.a}) CREATE (a)-[x:CONVOCATO]->(b)",
    "DISPUTA": "MATCH (a:Club {qid: r.da}) MATCH (b:Partita {id: r.a}) CREATE (a)-[x:DISPUTA]->(b)",
    "HA_ALLENATO": "MATCH (a:Allenatore {id: r.da}) MATCH (b:Club {qid: r.a}) CREATE (a)-[x:HA_ALLENATO]->(b)",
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
            qid, nazionale = v["club_qid"], v["national_team"] and v["club_qid"] not in FALSE_NAZIONALI
            (nazionali if nazionale else club).setdefault(
                qid, {"qid": qid, "nome": v["club"], "giovanile": bool(v["youth_team"])})
            rel["CONVOCATO" if nazionale else "CARRIERA"].append({"da": g["_id"], "a": qid, "p": pieni({
                "inizio": giorno(v["start"]), "fine": giorno(v["end"]), "prestito": bool(v["loan"]),
                "presenze": v["apps"], "gol": v["goals"], "giovanile": bool(v["youth_team"])})})
    nodi["Club"], nodi["Nazionale"] = list(club.values()), list(nazionali.values())

    per_squadra = {}
    formazioni = {}
    for m in db.matches.find():
        nodi["Partita"].append({"id": m["_id"], "data": giorno(m["match_date"]), "campionato": m["competition"],
                                "giornata": m["match_week"], "stagione": m["season"]})
        for lato in ("home", "away"):
            rel["DISPUTA"].append({"da": qid_di[m[lato]["team_id"]], "a": m["_id"],
                                   "p": {"casa": lato == "home", "gol": m[lato]["score"],
                                         "team_id": m[lato]["team_id"], "squadra": m[lato]["name"],
                                         "allenatori_id": [a["coach_id"] for a in m[lato]["managers"]],
                                         "allenatori_nomi": [a["name"] for a in m[lato]["managers"]]}})
        for r in m["lineups"]:
            formazioni[m["_id"], r["player_id"]] = [c["card_type"] for c in r["cards"]]
    for a in db.appearances.find():
        rel["HA_GIOCATO"].append({"da": a["player_id"], "a": a["match_id"], "p": pieni({
            "minuti": a["minutes"], "titolare": a["started"], "eta": a["age_at_match"], "ruoli": a["positions"],
            "cartellini": formazioni[a["match_id"], a["player_id"]], "team_id": a["team_id"],
            "nazionalita": a["nationality"], "nome": a["player_name"]})})
        if a["season"] != "2015/2016":
            continue
        s = per_squadra.setdefault((a["player_id"], a["team_id"]), {"presenze": 0, "minuti": 0.0})
        s["minuti"] = round(s["minuti"] + a["minutes"], 1)
        s["presenze"] += a["minutes"] > 0
    rel["GIOCA_PER"] = [{"da": g, "a": qid_di[t], "p": s} for (g, t), s in per_squadra.items()]

    for p in db.passes.find():
        rel["PASSA_A"].append({"da": p["from"], "a": p["to"],
                               "p": {"passaggi": int(p["count"]), "team_id": p["team_id"]}})

    for c in db.coaches.find():
        nodi["Allenatore"].append(pieni({"id": c["_id"], "nome": c["name"], "nascita": giorno(c.get("dob"))}))
    for t in squadre.values():
        for s in t["manager_spells"]:
            for c in s["coach_ids"]:
                rel["HA_ALLENATO"].append({"da": c, "a": t["wikidata_qid"], "p": {
                    "dal": giorno(s["from"]), "al": giorno(s["to"]), "partite": s["matches"]}})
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
    return n | {f"[:{t}]": esegui(f"MATCH ()-[r:{t}]->() RETURN count(r) AS n")[0]["n"] for t in RELAZIONI}


def aggiorna_proprieta(driver, database, nodi, rel):
    """Aggiorna il grafo esistente senza cancellare nodi, relazioni o indici.

    Controlli di cardinalita' e aggiornamenti nella stessa transazione: se la
    proiezione esistente non corrisponde allo snapshot, nessuna modifica persiste.
    """
    attesi = {f"(:{e})": len(r) for e, r in nodi.items()} | {f"[:{t}]": len(r) for t, r in rel.items()}
    lavori = [
        (nodi["Partita"], """
          UNWIND $righe AS r OPTIONAL MATCH (x:Partita {id:r.id})
          WITH r, collect(x) AS xs WHERE size(xs)=1
          FOREACH (x IN xs | SET x.stagione=r.stagione)
          RETURN count(*) AS n"""),
        (rel["DISPUTA"], """
          UNWIND $righe AS r
          OPTIONAL MATCH (:Club {qid:r.da})-[x:DISPUTA]->(:Partita {id:r.a})
          WITH r, collect(x) AS xs WHERE size(xs)=1
          FOREACH (x IN xs | SET x.team_id=r.p.team_id, x.squadra=r.p.squadra,
                                x.allenatori_id=r.p.allenatori_id, x.allenatori_nomi=r.p.allenatori_nomi)
          RETURN count(*) AS n"""),
        (rel["HA_GIOCATO"], """
          UNWIND $righe AS r
          OPTIONAL MATCH (:Giocatore {id:r.da})-[x:HA_GIOCATO]->(:Partita {id:r.a})
          WITH r, collect(x) AS xs WHERE size(xs)=1
          FOREACH (x IN xs | SET x.nazionalita=r.p.nazionalita, x.nome=r.p.nome)
          RETURN count(*) AS n"""),
    ]
    for tipo, etichetta in (("CARRIERA", "Club"), ("CONVOCATO", "Nazionale")):
        gruppi = {}
        for r in rel[tipo]:
            k = r["da"], r["a"]
            v = gruppi.setdefault(k, dict(da=k[0], a=k[1], n=0, giovanile=r["p"]["giovanile"]))
            if v["giovanile"] != r["p"]["giovanile"]:
                raise ValueError(f"{tipo} {k}: flag giovanile non uniforme, serve un nuovo import")
            v["n"] += 1
        lavori.append((list(gruppi.values()), f"""
          UNWIND $righe AS r
          OPTIONAL MATCH (:Giocatore {{id:r.da}})-[x:{tipo}]->(:{etichetta} {{qid:r.a}})
          WITH r, collect(x) AS xs WHERE size(xs)=r.n
          FOREACH (x IN xs | SET x.giovanile=r.giovanile)
          RETURN count(*) AS n"""))

    def applica(tx):
        presenti = conta(lambda q: tx.run(q).data())
        if presenti != attesi:
            raise ValueError("Il grafo non ha i conteggi attesi: importare in un database vuoto.")
        for righe, query in lavori:
            for i in range(0, len(righe), BLOCCO):
                blocco = righe[i:i + BLOCCO]
                n = tx.run(query, righe=blocco).single()["n"]
                if n != len(blocco):
                    raise ValueError("Identita' o cardinalita' non coerenti: aggiornamento annullato.")
    with driver.session(database=database) as session:
        session.execute_write(applica)
    print("Proprieta' aggiornate in una sola transazione; nessun nodo o relazione cancellato.")



def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mongo", default="mongodb://localhost:27017")
    ap.add_argument("--db", default="dms_giovani")
    modo = ap.add_mutually_exclusive_group()
    modo.add_argument("--ricrea", action="store_true", help="CANCELLA tutti i dati del database Neo4j e ricarica")
    modo.add_argument("--allinea-proprieta", action="store_true", help="Aggiunge le proprieta' di equivalenza al grafo gia' importato, senza cancellazioni")
    opzioni(ap)
    args = ap.parse_args()

    db = MongoClient(args.mongo, serverSelectionTimeoutMS=5000)[args.db]
    if not db.passes.estimated_document_count():
        print("Manca la collezione passes: eseguire prima mongodb/00_passaggi.js")
        return 2
    print("Lettura da MongoDB...")
    nodi, rel = estrai(db)

    with apri_neo4j(args) as driver:
        if args.allinea_proprieta:
            aggiorna_proprieta(driver, args.database, nodi, rel)
            return 0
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
