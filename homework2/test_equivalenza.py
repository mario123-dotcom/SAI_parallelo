#!/usr/bin/env python3
"""Confronto di tutte le query HW2 con risultati di riferimento Python indipendenti.

Non modifica i database, gli indici o i file explain/profile.
Esegue i file mongodb/OP*.js e neo4j/queries/OP*.cypher. Exit code 1 se un'operazione da' un
risultato diverso o va in errore, 2 se il test non puo' iniziare o si interrompe
(per esempio per la connessione) --solo-mongo limita il test a MongoDB.
"""
import argparse
from collections import defaultdict, deque
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI / "neo4j"))
from connessione import MongoClient, apri_neo4j, istruzioni, opzioni

ORDINE = ("OP1", "OP3", "OP7", "OP8", "OP9", "OP10", "OP11")
FINE = datetime(2016, 7, 1)
SEMPRE = datetime(9999, 12, 31)
STAGIONE = "2015/2016"
FALSE_NAZIONALI = {"Q1051147", "Q6048161"}
DA, A = 7131, 10955
ATALANTA = "Q1886"


def club(v):
    return not v["national_team"] or v["club_qid"] in FALSE_NAZIONALI


def senior(v):
    return club(v) and not v["youth_team"] and (v["apps"] or 0) > 0


def distanza(grafo, limite):
    """Ricerca in ampiezza indipendente, per controllare i cammini minimi."""
    coda = deque([(DA, 0)])
    visitati = {DA}
    while coda:
        nodo, d = coda.popleft()
        if nodo == A:
            return d
        if d < limite:
            for n in grafo[nodo] - visitati:
                visitati.add(n)
                coda.append((n, d + 1))
    return None


def riferimenti(db):
    players = {p["_id"]: p for p in db.players.find()}
    teams = {t["_id"]: t for t in db.teams.find()}
    nomi_club = {v["club_qid"]: v["club"] for p in players.values() for v in p["career"]}
    nomi_club.update({t["wikidata_qid"]: t["name"] for t in teams.values()})
    m = db.matches.find_one({"_id": 3754078})
    assert m, "Partita di riferimento assente"
    op1 = []
    for lato in ("home", "away"):
        s = m[lato]
        op1.append(dict(data=m["match_date"].date().isoformat(), squadra=s["name"],
                        team_id=s["team_id"], casa=lato == "home", gol=s["score"],
                        allenatori=[dict(id=a["coach_id"], nome=a["name"]) for a in s["managers"]],
                        formazione=[dict(id=p["player_id"], nome=p["name"], titolare=p["started"], minuti=p["minutes"])
                                    for p in m["lineups"] if p["team_id"] == s["team_id"]]))
    # OP3 (pipeline A3): minuti in decimi per evitare errori di soglia dovuti ai float.
    minuti = defaultdict(int)
    membri, squadre_a = defaultdict(set), defaultdict(set)
    for h in db.appearances.find({"season": STAGIONE, "minutes": {"$gt": 0}}):
        pid, tid, naz = h["player_id"], h["team_id"], h["nationality"]
        membri[tid].add(pid)
        if h["competition"] == "Serie A":
            squadre_a[pid].add(tid)
        eta = h["age_at_match"]
        if eta is not None and 18 <= eta < 23 and (h["competition"], naz) in {("Serie A", "Italy"), ("Premier League", "England")}:
            minuti[pid, naz] += round(h["minutes"] * 10)
    esiti = ("dopo", "gia_prima", "incerto", "carriera_assente", "nessuna_evidenza")
    gruppi = {}
    for (pid, naz), n in minuti.items():
        career = players[pid]["career"]
        qid = "Q676899" if naz == "Italy" else "Q47762"
        voci = [v for v in career if v["club_qid"] == qid]
        if any((v["apps"] or 0) > 0 and v["start"] and v["start"] < FINE and v["start"] != datetime(2016, 1, 1) for v in voci):
            esito = "gia_prima"
        elif any((v["apps"] or 0) > 0 and v["start"] and v["start"] >= FINE for v in voci) and all(v["start"] and v["start"] >= FINE for v in voci):
            esito = "dopo"
        elif voci:
            esito = "incerto"
        else:
            esito = "nessuna_evidenza" if career else "carriera_assente"
        fascia = ("1) meno di 500" if n < 5000 else "2) 500-1500" if n < 15000 else
                  "3) 1500-2500" if n < 25000 else "4) da 2500")
        row = gruppi.setdefault((naz, fascia), dict(nazionalita=naz, fascia=fascia, giocatori=0, **dict.fromkeys(esiti, 0)))
        row["giocatori"] += 1
        row[esito] += 1
    a3 = [gruppi[k] for k in sorted(gruppi)]
    passaggi, carriere = defaultdict(set), defaultdict(set)
    for v in db.passes.find():
        assert v["count"] > 0, "Passaggio aggregato non positivo"
        passaggi[v["from"]].add(v["to"])
    for pid, p in players.items():
        for v in p["career"]:
            if club(v) and (v["apps"] or 0) > 0:
                q = v["club_qid"]
                carriere[pid].add(q)
                carriere[q].add(pid)
    #OP9: ogni coppia conta una volta sola; "compagni" conta gli ex compagni distinti.
    dopo = defaultdict(lambda: defaultdict(list))
    for pid, p in players.items():
        for v in p["career"]:
            if senior(v) and v["start"] and v["start"] >= FINE:
                dopo[pid][v["club_qid"]].append(v)
    ritrovi = defaultdict(lambda: (set(), set()))
    for pid, naz in minuti:
        if naz != "Italy":
            continue
        for tid in squadre_a[pid]:
            vecchio = teams[tid]["wikidata_qid"]
            for altro in membri[tid] - {pid}:
                for nuovo in dopo[pid].keys() & dopo[altro].keys() - {vecchio}:
                    if any(v["start"] < (w["end"] or SEMPRE) and w["start"] < (v["end"] or SEMPRE)
                           for v in dopo[pid][nuovo] for w in dopo[altro][nuovo]):
                        coppie, compagni = ritrovi[vecchio, nuovo]
                        coppie.add(tuple(sorted((pid, altro))))
                        compagni.add(altro)
    op9 = []
    for (da, a), (coppie, compagni) in ritrovi.items():
        op9.append(dict(da=nomi_club[da], da_qid=da, a=nomi_club[a], a_qid=a,
                        compagni=len(compagni), numero=len(coppie),
                        coppie=[dict(ids=list(ids), nomi=[players[i]["name"] for i in ids]) for ids in sorted(coppie)]))
    op9.sort(key=lambda r: (-r["numero"], r["da_qid"], r["a_qid"]))
    # OP10: solo italiani; un giocatore vale una sola volta per club.
    conteggi = defaultdict(int)
    for p in players.values():
        clubs = {v["club_qid"] for v in p["career"] if senior(v)}
        if p["nationality"] == "Italy" and ATALANTA in clubs:
            for q in clubs - {ATALANTA}:
                conteggi[q] += 1
    op10 = [dict(qid=q, club=nomi_club[q], giocatori=n)
            for q, n in sorted(conteggi.items(), key=lambda x: (-x[1], x[0]))[:10]]
    # OP11: ogni giovane del paese e' confrontato con ciascun compagno. Minuti in decimi, come per OP3.
    minuti_in, campionato_di = defaultdict(int), {}
    for h in db.appearances.find({"season": STAGIONE, "minutes": {"$gt": 0}}):
        minuti_in[h["team_id"], h["player_id"]] += round(h["minutes"] * 10)
        campionato_di[h["team_id"]] = h["competition"]
    nascita = {pid: (p.get("wikidata") or {}).get("dob") for pid, p in players.items()}
    op11 = []
    for campionato, paese in (("Serie A", "Italy"), ("Premier League", "England")):
        davanti = set()
        for (tid, giovane), n in minuti_in.items():
            if (campionato_di[tid] == campionato and players[giovane]["nationality"] == paese
                    and nascita[giovane] and nascita[giovane] >= datetime(1993, 1, 1)):
                davanti |= {pid for pid in membri[tid] if minuti_in[tid, pid] > n}
        stranieri = sum(players[pid]["nationality"] != paese for pid in davanti)
        veterani = sum(players[pid]["nationality"] == paese and nascita[pid] is not None
                       and nascita[pid] < datetime(1987, 1, 1) for pid in davanti)
        op11.append(dict(campionato=campionato, davanti=len(davanti),
                         stranieri=round(100 * stranieri / len(davanti), 1),
                         veterani_del_paese=round(100 * veterani / len(davanti), 1)))
    return {"OP1": op1, "OP3": a3, "OP7": passaggi, "OP8": carriere, "OP9": op9[:10], "OP10": op10, "OP11": op11}


def normalizza(op, risultato):
    if op == "OP1":
        return sorted([dict(r, allenatori=sorted(r["allenatori"], key=lambda a: a["id"]),
                            formazione=sorted(r["formazione"], key=lambda p: p["id"])) for r in risultato],
                      key=lambda r: not r["casa"])
    if op == "OP9":
        return [dict(r, coppie=sorted(r["coppie"], key=lambda p: p["ids"])) for r in risultato]
    return risultato


def controlla(op, risultato, atteso):
    if op in ("OP7", "OP8"):
        limite = 15 if op == "OP7" else 12
        campo = "passaggi" if op == "OP7" else "club_intermedi"
        d = distanza(atteso, limite)
        # Neo4j restituisce una lista (zero o una riga); Mongo restituisce un oggetto oppure null.
        if isinstance(risultato, list):
            assert len(risultato) <= 1, "Cammino non univoco come risultato"
            risultato = risultato[0] if risultato else None
        if d is None:
            assert risultato is None or risultato.get(campo) is None, "Cammino inesperato"
            return "nessun cammino entro il limite"
        assert risultato is not None and risultato.get(campo) == (d if op == "OP7" else d // 2), "Lunghezza minima diversa dal riferimento"
        ids = risultato["ids"]
        assert len(ids) == d + 1 and ids[0] == DA and ids[-1] == A, "Estremi/lunghezza del cammino errati"
        assert len(set(ids)) == len(ids), "Il cammino contiene un ciclo"
        assert all(b in atteso[a] for a, b in zip(ids, ids[1:])), "Arco assente nei dati sorgente"
        return f"{d if op == 'OP7' else d // 2} {'passaggi' if op == 'OP7' else 'club intermedi'} (cammino minimo valido)"
    a, b = normalizza(op, risultato), normalizza(op, atteso)
    assert a == b, f"Risultati diversi:\n  ottenuto: {a!r}\n  atteso:   {b!r}"
    return f"{len(a)} righe"


def esegui_mongo(op, uri):
    proc = subprocess.run(["mongosh", uri, "--quiet", str(QUI / "mongodb" / f"{op}.js")],
                          env={**os.environ, "HW2_MODO": "risultato"}, capture_output=True,
                          encoding="utf-8", timeout=180, check=True)
    righe = [r.removeprefix("HW2_RESULT:") for r in proc.stdout.splitlines() if r.startswith("HW2_RESULT:")]
    assert len(righe) == 1, f"Output MongoDB non valido: {proc.stdout[-1000:]} {proc.stderr[-1000:]}"
    return json.loads(righe[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mongo", default="mongodb://localhost:27017/dms_giovani", help="URI completa del database MongoDB")
    parser.add_argument("--solo-mongo", action="store_true")
    opzioni(parser)
    args = parser.parse_args()
    with MongoClient(args.mongo, serverSelectionTimeoutMS=5000) as client:
        db = client.get_default_database()
        attesi = riferimenti(db)
    errori = 0

    def verifica(sistema, esegui):
        nonlocal errori
        for op in ORDINE:
            try:
                descrizione = controlla(op, esegui(op), attesi[op])
                print(f"OK {sistema:7} {op:4}: {descrizione}", flush=True)
            except Exception as e:
                errori += 1
                print(f"ERRORE {sistema} {op}: {e}", flush=True)

    verifica("MongoDB", lambda op: esegui_mongo(op, args.mongo))
    if not args.solo_mongo:
        with apri_neo4j(args) as driver:
            def esegui_neo(op):
                query = istruzioni(QUI / "neo4j" / "queries" / f"{op}.cypher")[0]
                return driver.execute_query(query, database_=args.database, routing_="r").records
            verifica("Neo4j", lambda op: [r.data() for r in esegui_neo(op)])
    print(f"{'MongoDB' if args.solo_mongo else 'MongoDB + Neo4j'}: {errori} errori")
    return int(errori != 0)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (Exception, KeyboardInterrupt) as e:
        print(f"Test non conclusivo: {e}", file=sys.stderr)
        sys.exit(2)
