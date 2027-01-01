#!/usr/bin/env python3
"""
Costruisce il grafo Neo4j leggendo il database MongoDB dell'homework 1.

Prerequisiti: MongoDB con dms_giovani, le collezioni tiri, tocchi_zone e allenatori_giocatore (mongodb/00_*.js), Neo4j acceso.
Ordine: vincoli, nodi, eventi (una partita alla volta), relazioni, confronto dei conteggi con MongoDB.
Se il database Neo4j contiene gia' dei dati lo script si ferma: --ricrea li CANCELLA e riparte.

Uso: python homework2/neo4j/import/01_mongodb_to_neo4j.py [--ricrea]
"""
import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from neo4j.spatial import CartesianPoint, WGS84Point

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
    "Zona": "UNWIND $righe AS r CREATE (n:Zona) SET n = r",
}
# un evento e' sempre :Evento; tiri e passaggi hanno anche una seconda label. Si creano insieme il nodo e i legami con
# la partita e con chi lo compie (che manca, per esempio, a inizio e fine tempo)
ETICHETTE = {"Shot": ":Tiro", "Pass": ":Passaggio"}
EVENTI = """MATCH (p:Partita {id: $partita})
UNWIND $righe AS r
CREATE (e:Evento%s)-[:IN_PARTITA]->(p) SET e = r.p
WITH e, r WHERE r.da IS NOT NULL
MATCH (g:Giocatore {id: r.da}) CREATE (g)-[:ESEGUE]->(e)"""
COLLEGATI = """UNWIND $righe AS r
MATCH (a:Evento {id: r.da}) MATCH (b:Evento {id: r.a}) CREATE (a)-[:COLLEGATO_A]->(b)"""
RELAZIONI = {
    "IN_LISTA": "MATCH (a:Giocatore {id: r.da}) MATCH (b:Partita {id: r.a}) CREATE (a)-[x:IN_LISTA]->(b)",
    "GIOCA_PER": "MATCH (a:Giocatore {id: r.da}) MATCH (b:Club {qid: r.a}) CREATE (a)-[x:GIOCA_PER]->(b)",
    "CARRIERA": "MATCH (a:Giocatore {id: r.da}) MATCH (b:Club {qid: r.a}) CREATE (a)-[x:CARRIERA]->(b)",
    "CONVOCATO": "MATCH (a:Giocatore {id: r.da}) MATCH (b:Nazionale {qid: r.a}) CREATE (a)-[x:CONVOCATO]->(b)",
    "DISPUTA": "MATCH (a:Club {qid: r.da}) MATCH (b:Partita {id: r.a}) CREATE (a)-[x:DISPUTA]->(b)",
    "GUIDA": "MATCH (a:Allenatore {id: r.da}) MATCH (b:Partita {id: r.a}) CREATE (a)-[x:GUIDA]->(b)",
    "HA_ALLENATO:Club": "MATCH (a:Allenatore {id: r.da}) MATCH (b:Club {qid: r.a}) CREATE (a)-[x:HA_ALLENATO]->(b)",
    "HA_ALLENATO:Nazionale": "MATCH (a:Allenatore {id: r.da}) MATCH (b:Nazionale {qid: r.a}) CREATE (a)-[x:HA_ALLENATO]->(b)",
    "CARRIERA_DA_CALCIATORE:Club":
        "MATCH (a:Allenatore {id: r.da}) MATCH (b:Club {qid: r.a}) CREATE (a)-[x:CARRIERA_DA_CALCIATORE]->(b)",
    "CARRIERA_DA_CALCIATORE:Nazionale":
        "MATCH (a:Allenatore {id: r.da}) MATCH (b:Nazionale {qid: r.a}) CREATE (a)-[x:CARRIERA_DA_CALCIATORE]->(b)",
    "ALLENATO_DA": "MATCH (a:Giocatore {id: r.da}) MATCH (b:Allenatore {id: r.a}) CREATE (a)-[x:ALLENATO_DA]->(b)",
    "PORTA_A": "MATCH (a:Evento {id: r.da}) MATCH (b:Evento {id: r.a}) CREATE (a)-[x:PORTA_A]->(b)",
    "TOCCA": "MATCH (a:Giocatore {id: r.da}) MATCH (b:Zona {nome: r.a}) CREATE (a)-[x:TOCCA]->(b)",
}


def giorno(v):
    return v.date() if v else None


def pieni(d):
    """In Neo4j una proprieta' null non esiste: la si omette."""
    return {k: v for k, v in d.items() if v is not None}


def senza_doppioni(carriera):
    """Wikidata a volte ripete la stessa voce (stesso club, stesse date): resta quella con piu' informazioni."""
    voci = {}
    for v in carriera:
        chiave = v["club_qid"], v["start"], v["end"]
        valore = lambda x: (x["apps"] is not None, x["apps"] or 0, bool(x["loan"]))
        if chiave not in voci or valore(v) > valore(voci[chiave]):
            voci[chiave] = v
    return list(voci.values())


def attributi_carriera(v):
    """Proprieta' di una voce di carriera da calciatore, uguali per giocatori e allenatori."""
    return pieni({"inizio": giorno(v["start"]), "fine": giorno(v["end"]), "prestito": bool(v["loan"]),
                  "presenze": v["apps"], "gol": v["goals"], "giovanile": bool(v["youth_team"])})


def voce_valida(v, conosciuti):
    """Tra gli incarichi Wikidata ha anche tornei, stagioni, federazioni e una persona. Si tengono i club e le nazionali gia'
    nel grafo e, tra gli altri, solo le voci con una data d'inizio e un nome vero (non il codice Q...)."""
    return v["club_qid"] in conosciuti or bool(v["start"] and not re.fullmatch(r"Q\d+", v["club"]) and v["club"] != "Lionel Messi")


def incarichi(voci, periodi):
    """Una voce per ogni incarico di un allenatore. voci: carriera da Wikidata; periodi: panchine del 2015/16 da StatsBomb.

    1. Wikidata scrive l'incarico sulla persona (P6087) e a volte anche sul club (P286): se le due voci si sovrappongono,
       o una non ha date, sono lo stesso incarico. Vale P6087; le date che mancano si prendono dall'altra.
    2. Un periodo StatsBomb che cade in un incarico con date ne aggiunge le partite.
    3. Altrimenti resta da solo, e sostituisce la voce Wikidata senza date per lo stesso club.
    Incarichi diversi nello stesso club restano separati."""
    minimo, massimo = datetime.min, datetime.max
    trovati = []
    for v in sorted(voci, key=lambda v: ("P6087" not in v["source"], v["start"] is None, v["start"] or minimo)):
        dal, al = v["start"], v["end"]
        if dal and al and al < dal:   # Zenga all'Al-Nassr: per Wikidata finisce prima di iniziare
            al = None
        for o in trovati:
            senza_date = (dal is None and al is None) or (o["dal"] is None and o["al"] is None)
            if o["qid"] == v["club_qid"] and (senza_date or ((dal or minimo) < (o["al"] or massimo)
                                                             and (o["dal"] or minimo) < (al or massimo))):
                o["dal"], o["al"] = o["dal"] or dal, o["al"] or al
                break
        else:
            trovati.append({"qid": v["club_qid"], "nome": v["club"], "dal": dal, "al": al, "partite": None, "fonte": "Wikidata"})

    def fine(o):   # una fine nota solo come anno e' scritta 1 gennaio: vale fino al 31 dicembre
        al = o["al"]
        return massimo if al is None else datetime(al.year, 12, 31) if (al.month, al.day) == (1, 1) else al

    for p in sorted(periodi, key=lambda p: p["dal"]):
        stesso = [o for o in trovati if o["qid"] == p["qid"] and o["fonte"] != "StatsBomb"]
        incarico = next((o for o in stesso if o["dal"] and o["dal"] <= p["al"] and fine(o) >= p["dal"]), None)
        if incarico:
            incarico["partite"] = (incarico["partite"] or 0) + p["partite"]
            incarico["fonte"] = "Wikidata e StatsBomb"
        else:
            trovati = [o for o in trovati if not (o in stesso and o["dal"] is None and o["al"] is None)]
            trovati.append(p | {"fonte": "StatsBomb"})
    return trovati


def eventi_di(db, partita):
    """Eventi di una partita, divisi per label, e coppie di eventi collegati. related_events spesso ripete la coppia
    nei due versi: nel grafo resta una relazione sola, dal primo evento al secondo."""
    righe, coppie, posto = {"": [], ":Tiro": [], ":Passaggio": []}, set(), {}
    campi = {"index": 1, "type": 1, "period": 1, "minute": 1, "second": 1, "location": 1, "player.id": 1,
             "related_events": 1, "shot.statsbomb_xg": 1, "shot.outcome": 1, "shot.type": 1}
    eventi = list(db.events.find({"match_id": partita}, campi))
    for e in eventi:
        posto[e["_id"]] = e["index"]
        p = {"id": e["_id"], "tipo": e["type"], "indice": e["index"], "tempo": e["period"], "minuto": e["minute"],
             "secondo": e["second"], "posizione": CartesianPoint(map(float, e["location"][:2])) if e.get("location") else None}
        if e["type"] == "Shot":
            t = e["shot"]
            p |= {"xg": t["statsbomb_xg"], "gol": t["outcome"] == "Goal", "rigore": t["type"] == "Penalty"}
        righe[ETICHETTE.get(e["type"], "")].append({"da": (e.get("player") or {}).get("id"), "p": pieni(p)})
    mancanti = 0
    for e in eventi:
        for altro in e.get("related_events") or []:
            if altro in posto:
                coppie.add(tuple(sorted((e["_id"], altro), key=lambda i: (posto[i], i))))
            else:
                mancanti += 1
    return righe, [{"da": a, "a": b} for a, b in coppie if a != b], mancanti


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
            "nascita": giorno(w.get("dob")), "minuti": g["season_totals"]["minutes"],
            "luogo_nascita": w.get("birthplace"),
            "coordinate_nascita": WGS84Point(w["birth_location"]["coordinates"]) if w.get("birth_location") else None}))
        for v in senza_doppioni(g["career"]):
            qid, in_nazionale = v["club_qid"], nazionale(v)
            (nazionali if in_nazionale else club).setdefault(
                qid, {"qid": qid, "nome": v["club"], "giovanile": bool(v["youth_team"])})
            rel["CONVOCATO" if in_nazionale else "CARRIERA"].append({"da": g["_id"], "a": qid, "p": attributi_carriera(v)})

    per_squadra, maglie, cartellini, in_casa = {}, {}, {}, {}
    for m in db.matches.find():
        for f in m["lineups"]:
            maglie[m["_id"], f["player_id"]] = f.get("jersey")
            if f.get("cards"):
                cartellini[m["_id"], f["player_id"]] = [c["card_type"] for c in f["cards"]]
        nodi["Partita"].append(pieni({
            "id": m["_id"], "data": giorno(m["match_date"]), "campionato": m["competition"], "stagione": m["season"],
            "giornata": m.get("match_week"),
            "stadio": (m.get("stadium") or {}).get("name"), "arbitro": (m.get("referee") or {}).get("name")}))
        in_casa[m["_id"]] = m["home"]["team_id"]
        for lato in ("home", "away"):
            # la squadra di un giocatore o di un allenatore in una partita e' quella con lo stesso valore di casa
            rel["GUIDA"] += [{"da": a["coach_id"], "a": m["_id"], "p": {"casa": lato == "home"}} for a in m[lato]["managers"]]
            rel["DISPUTA"].append({"da": qid_di[m[lato]["team_id"]], "a": m["_id"],
                                   "p": {"casa": lato == "home", "gol": m[lato]["score"]}})
    for a in db.appearances.find():
        rel["IN_LISTA"].append({"da": a["player_id"], "a": a["match_id"], "p": pieni({
            "minuti": a["minutes"], "titolare": a["started"], "eta": a["age_at_match"],
            "casa": a["team_id"] == in_casa[a["match_id"]], "nazionalita": a["nationality"],
            "maglia": maglie.get((a["match_id"], a["player_id"])), "ruoli": a.get("positions") or None,
            "cartellini": cartellini.get((a["match_id"], a["player_id"]))})})
        if a["season"] != "2015/2016":
            continue
        s = per_squadra.setdefault((a["player_id"], a["team_id"]), {"presenze": 0, "minuti": 0.0})
        s["minuti"] = round(s["minuti"] + a["minutes"], 1)
        s["presenze"] += a["minutes"] > 0
    rel["GIOCA_PER"] = [{"da": g, "a": qid_di[t], "p": s} for (g, t), s in per_squadra.items()]

    # un passaggio puo' stare nella catena di piu' tiri (per esempio dopo una respinta): l'arco si crea una volta
    archi = set()
    for t in db.tiri.find():
        arrivo = t["_id"]
        for c in t["catena"]:
            archi.add((c["id"], arrivo))
            arrivo = c["id"]
    rel["PORTA_A"] = [{"da": da, "a": a, "p": {}} for da, a in archi]

    for z in db.tocchi_zone.find():
        rel["TOCCA"].append({"da": z["player_id"], "a": z["zona"],
                             "p": {"azioni": z["azioni"], "quota": float(z["quota"])}})
    nodi["Zona"] = [{"nome": z} for z in sorted({r["a"] for r in rel["TOCCA"]})]

    periodi, conosciuti, escluse = {}, club.keys() | nazionali.keys(), 0
    for t in squadre.values():
        for s in t["manager_spells"]:
            for c in s["coach_ids"]:
                periodi.setdefault(c, []).append({"qid": t["wikidata_qid"], "nome": t["name"], "dal": s["from"], "al": s["to"],
                                                  "partite": s["matches"]})
    for c in db.coaches.find():
        nodi["Allenatore"].append(pieni({"id": c["_id"], "nome": c["name"], "nascita": giorno(c.get("dob")), "paese": c.get("country")}))
        for v in senza_doppioni(c.get("playing_career") or []):
            qid = v["club_qid"]
            in_nazionale = qid in nazionali or (qid not in club and nazionale(v))
            (nazionali if in_nazionale else club).setdefault(qid, {"qid": qid, "nome": v["club"], "giovanile": bool(v["youth_team"])})
            rel[f"CARRIERA_DA_CALCIATORE:{'Nazionale' if in_nazionale else 'Club'}"].append(
                {"da": c["_id"], "a": qid, "p": attributi_carriera(v)})
        voci = c.get("coaching_career") or []
        valide = [v for v in voci if voce_valida(v, conosciuti)]
        escluse += len(voci) - len(valide)
        for o in incarichi(valide, periodi.get(c["_id"], [])):
            in_nazionale = o["qid"] in nazionali or (o["qid"] not in club and o["nome"].lower().startswith("nazionale"))
            (nazionali if in_nazionale else club).setdefault(o["qid"], {"qid": o["qid"], "nome": o["nome"], "giovanile": False})
            rel["HA_ALLENATO:Nazionale" if in_nazionale else "HA_ALLENATO:Club"].append({"da": c["_id"], "a": o["qid"], "p": pieni({
                "dal": giorno(o["dal"]), "al": giorno(o["al"]), "partite": o["partite"], "fonte": o["fonte"]})})
    print(f"  voci di carriera degli allenatori escluse: {escluse}")
    nodi["Club"], nodi["Nazionale"] = list(club.values()), list(nazionali.values())
    rel["ALLENATO_DA"] = [{"da": g["_id"], "a": c, "p": {}} for g in db.allenatori_giocatore.find() for c in g["allenatori"]]
    return nodi, rel


def carica_eventi(sessione, db):
    """Una transazione per partita: gli eventi non stanno tutti in memoria."""
    n = {k: 0 for k in ("(:Evento)", "(:Tiro)", "(:Passaggio)", "[:ESEGUE]", "[:IN_PARTITA]", "[:COLLEGATO_A]")}
    persi = 0

    def scrivi(tx, partita, righe, coppie):
        for etichetta, r in righe.items():
            if r:
                tx.run(EVENTI % etichetta, partita=partita, righe=r).consume()
        tx.run(COLLEGATI, righe=coppie).consume()

    partite = sorted(db.matches.distinct("_id"))
    for i, partita in enumerate(partite, 1):
        righe, coppie, mancanti = eventi_di(db, partita)
        sessione.execute_write(scrivi, partita, righe, coppie)
        tutti = [r for gruppo in righe.values() for r in gruppo]
        n["(:Evento)"] += len(tutti)
        n["(:Tiro)"] += len(righe[":Tiro"])
        n["(:Passaggio)"] += len(righe[":Passaggio"])
        n["[:ESEGUE]"] += sum(r["da"] is not None for r in tutti)
        n["[:IN_PARTITA]"] += len(tutti)
        n["[:COLLEGATO_A]"] += len(coppie)
        persi += mancanti
        if i % 100 == 0 or i == len(partite):
            print(f"  eventi: {i} partite su {len(partite)}", flush=True)
    print(f"  riferimenti a eventi che non esistono: {persi}")
    return n


def carica(esegui, nodi, rel, eventi):
    for etichetta, righe in nodi.items():
        for i in range(0, len(righe), BLOCCO):
            esegui(NODI[etichetta], righe=righe[i:i + BLOCCO])
        print(f"  (:{etichetta}) {len(righe)}")
    conteggi = eventi()
    for tipo, righe in rel.items():
        query = f"UNWIND $righe AS r {RELAZIONI[tipo]} SET x = r.p"
        for i in range(0, len(righe), BLOCCO):
            esegui(query, righe=righe[i:i + BLOCCO])
        print(f"  [:{tipo}] {len(righe)}")
    return conteggi


def conta(esegui):
    n = {f"(:{e})": esegui(f"MATCH (n:{e}) RETURN count(n) AS n")[0]["n"] for e in [*NODI, "Evento", "Tiro", "Passaggio"]}
    for t in [*RELAZIONI, "ESEGUE", "IN_PARTITA", "COLLEGATO_A"]:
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
        with driver.session(database=args.database) as sessione:
            eventi = carica(esegui, nodi, rel, lambda: carica_eventi(sessione, db))

        attesi = {f"(:{e})": len(r) for e, r in nodi.items()} | {f"[:{t}]": len(r) for t, r in rel.items()} | eventi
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
