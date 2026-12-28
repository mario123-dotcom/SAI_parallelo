#!/usr/bin/env python3
"""Confronto di tutte le query HW2 con risultati di riferimento Python indipendenti.

Non modifica i database, gli indici o i file explain/profile. I riferimenti si calcolano da events, players,
appearances e matches, non dalle collezioni derivate tiri e tocchi_zone.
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
HW2 = QUI.parent
sys.path.insert(0, str(HW2 / "neo4j"))
from connessione import MongoClient, apri_neo4j, istruzioni, nazionale, opzioni

ORDINE = ("OP1", "OP3", "OP7", "OP8", "OP9", "OP10", "OP11")
FINE = datetime(2016, 7, 1)
STAGIONE = "2015/2016"
DA, A = 7131, 10955   # Berardi e Kane
ITALIA = "Q676899"
PIAZZATI = {"Corner", "Throw-in", "Free Kick", "Goal Kick", "Kick Off", "Penalty"}
AZIONI = ["Pass", "Ball Receipt*", "Carry", "Shot", "Dribble"]
# i risultati sono arrotondati, i riferimenti no: scarto massimo ammesso per ogni campo
SCARTI = {"quota": 0.0501, "somiglianza": 0.0501, "minuti": 0.0501, "xg_tiri": 0.00501, "xg_creato": 0.00501}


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


def zona(x, y):
    if x < 80:
        return "Costruzione"
    if y < 18:
        return "Fascia sinistra"
    if y >= 62:
        return "Fascia destra"
    return "Area" if x >= 102 else "Trequarti centrale"


def leggi_eventi(db):
    """Tiri e dai e vai di ogni giocatore; azioni, xG dei tiri e xG creato per giocatore e zona. Una partita alla volta."""
    tiri = defaultdict(lambda: [0, 0])
    tocchi = defaultdict(lambda: defaultdict(lambda: [0, 0.0, 0.0]))
    campi = dict.fromkeys(("type", "index", "possession", "team.id", "player.id", "location", "pass.outcome", "pass.recipient.id",
                           "pass.type", "pass.assisted_shot_id", "shot.type", "shot.statsbomb_xg"), 1)
    for partita in db.matches.distinct("_id"):
        eventi = sorted(db.events.find({"match_id": partita, "type": {"$in": AZIONI}}, campi), key=lambda e: e["index"])
        xg = {e["_id"]: e["shot"]["statsbomb_xg"] for e in eventi if e["type"] == "Shot"}
        riusciti = defaultdict(list)   # passaggi gia' visti, per possesso e squadra: (autore, destinatario)
        for e in eventi:
            pid, passaggio, tiro = e["player"]["id"], e.get("pass", {}), e.get("shot", {})
            azione = riusciti[e["possession"], e["team"]["id"]]
            if e["type"] == "Pass" and "outcome" not in passaggio and "recipient" in passaggio:
                azione.append((pid, passaggio["recipient"]["id"]))
            if e["type"] == "Shot" and tiro["type"] != "Penalty":
                autori, cercato = [], pid
                for autore, destinatario in reversed(azione):
                    if destinatario != cercato:
                        break
                    autori.append(autore)
                    cercato = autore
                tiri[pid][0] += 1
                tiri[pid][1] += pid in autori[1:]
            if e["location"][0] < 60:
                continue
            valori = tocchi[pid][zona(*e["location"][:2])]
            if e["type"] == "Shot" and tiro["type"] != "Penalty":
                valori[1] += tiro["statsbomb_xg"]
            if (passaggio.get("type") or tiro.get("type")) not in PIAZZATI:
                valori[0] += 1
                if "assisted_shot_id" in passaggio:
                    valori[2] += xg[passaggio["assisted_shot_id"]]
    # solo le zone con almeno un valore; la quota e' la percentuale delle azioni del giocatore
    zone = {}
    for pid, per_zona in tocchi.items():
        totale = sum(v[0] for v in per_zona.values())
        zone[pid] = {z: dict(azioni=n, quota=100 * n / totale if totale else 0, xg_tiri=a, xg_creato=b)
                     for z, (n, a, b) in per_zona.items() if n or a or b}
    return tiri, zone


def riferimenti(db):
    players = {p["_id"]: p for p in db.players.find()}
    mostrato = {pid: p.get("nickname") or p["name"] for pid, p in players.items()}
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
    under23, minuti_in = set(), defaultdict(float)
    for h in db.appearances.find({"season": STAGIONE, "minutes": {"$gt": 0}}):
        pid, tid, naz = h["player_id"], h["team_id"], h["nationality"]
        minuti_in[tid, pid] += h["minutes"]
        eta = h["age_at_match"]
        if eta is not None and eta < 23:
            under23.add(pid)
        if eta is not None and eta < 23 and (h["competition"], naz) in {("Serie A", "Italy"), ("Premier League", "England")}:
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
    carriere = defaultdict(set)
    for pid, p in players.items():
        for v in p["career"]:
            if not nazionale(v) and (v["apps"] or 0) > 0:
                q = v["club_qid"]
                carriere[pid].add(q)
                carriere[q].add(pid)
    tiri, zone = leggi_eventi(db)
    # OP7: tiri dei giovani del paese e quanti nascono da un dai e vai
    op7 = []
    for campionato, naz in (("Serie A", "Italy"), ("Premier League", "England")):
        suoi = {pid: tiri[pid] for pid, n in minuti if n == naz and tiri[pid][0]}
        totale, volte = (sum(v[i] for v in suoi.values()) for i in (0, 1))
        primi = sorted(suoi, key=lambda pid: (-suoi[pid][1], players[pid]["name"]))[:3]
        op7.append(dict(campionato=campionato, tiri=totale, dai_e_vai=volte, quota=100 * volte / totale,
                        primi=[dict(nome=mostrato[pid], volte=suoi[pid][1]) for pid in primi]))
    # OP9: club di Serie A in cui gli italiani hanno giocato prima dell'esordio in nazionale, e giovani non ancora convocati
    italiani = {pid: p for pid, p in players.items() if p["nationality"] == "Italy"}
    esordi = {}
    for pid, p in italiani.items():
        date = [v["start"] for v in p["career"] if v["club_qid"] == ITALIA and v["start"]]
        if date and min(date) < FINE:
            esordi[pid] = min(date)
    op9 = []
    for t in db.teams.find({"competition": "Serie A"}):
        arrivati = {pid for pid, esordio in esordi.items() for v in players[pid]["career"]
                    if v["club_qid"] == t["wikidata_qid"] and (v["apps"] or 0) > 0 and not v["youth_team"]
                    and v["start"] and v["start"] < esordio}
        giovani = [(n, pid) for (tid, pid), n in minuti_in.items()
                   if tid == t["_id"] and pid in italiani and pid in under23 and pid not in esordi]
        giovani.sort(key=lambda g: (-round(g[0], 1), players[g[1]]["name"]))
        if arrivati:
            op9.append(dict(club=t["name"], arrivati=len(arrivati), giovani=[dict(nome=mostrato[pid], minuti=n) for n, pid in giovani]))
    op9.sort(key=lambda r: (-r["arrivati"], r["club"]))
    # OP10: zone di Berardi e Kane, dalla piu' pericolosa
    op10 = [dict(giocatore=players[pid]["name"], zona=z, **v) for pid in (DA, A)
            for z, v in sorted(zone[pid].items(), key=lambda x: -(x[1]["xg_tiri"] + x[1]["xg_creato"]))]
    # OP11: per ogni zona la quota piu' piccola delle due, poi la somma
    candidati = [pid for pid, naz in minuti if naz == "Italy" and players[pid]["season_totals"]["minutes"] >= 900
                 and sum(v["azioni"] for v in zone.get(pid, {}).values()) >= 100]
    op11 = []
    for x in (DA, A):
        simili = [(sum(min(v["quota"], zone[x][z]["quota"]) for z, v in zone[pid].items() if z in zone[x]), pid)
                  for pid in candidati if pid != x]
        simili.sort(key=lambda s: (-s[0], players[s[1]]["name"]))
        op11.append(dict(giocatore=players[x]["name"], simili=[dict(nome=mostrato[pid], somiglianza=n) for n, pid in simili[:5]]))
    return {"OP1": op1, "OP3": a3, "OP7": op7, "OP8": carriere, "OP9": op9, "OP10": op10, "OP11": op11}


def normalizza(op, risultato):
    if op == "OP1":
        return sorted([dict(r, allenatori=sorted(r["allenatori"], key=lambda a: a["id"]),
                            formazione=sorted(r["formazione"], key=lambda p: p["id"])) for r in risultato],
                      key=lambda r: not r["casa"])
    return risultato


def uguali(a, b, campo=None):
    """Confronto ricorsivo: esatto, tranne i campi arrotondati elencati in SCARTI."""
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(uguali(a[k], b[k], k) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(uguali(x, y) for x, y in zip(a, b))
    return abs(a - b) <= SCARTI[campo] if campo in SCARTI else a == b


def controlla(op, risultato, atteso):
    if op == "OP8":
        d = distanza(atteso, 12)
        # Neo4j restituisce una lista (zero o una riga); Mongo restituisce un oggetto oppure null.
        if isinstance(risultato, list):
            assert len(risultato) <= 1, "Cammino non univoco come risultato"
            risultato = risultato[0] if risultato else None
        if d is None:
            assert risultato is None or risultato.get("club_intermedi") is None, "Cammino inesperato"
            return "nessun cammino entro il limite"
        assert risultato is not None and risultato.get("club_intermedi") == d // 2, "Lunghezza minima diversa dal riferimento"
        ids = risultato["ids"]
        assert len(ids) == d + 1 and ids[0] == DA and ids[-1] == A, "Estremi/lunghezza del cammino errati"
        assert len(set(ids)) == len(ids), "Il cammino contiene un ciclo"
        assert all(b in atteso[a] for a, b in zip(ids, ids[1:])), "Arco assente nei dati sorgente"
        return f"{d // 2} club intermedi (cammino minimo valido)"
    a, b = normalizza(op, risultato), normalizza(op, atteso)
    assert uguali(a, b), f"Risultati diversi:\n  ottenuto: {a!r}\n  atteso:   {b!r}"
    return f"{len(a)} righe"


def esegui_mongo(op, uri):
    proc = subprocess.run(["mongosh", uri, "--quiet", str(HW2 / "mongodb" / f"{op}.js")],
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
                query = istruzioni(HW2 / "neo4j" / "queries" / f"{op}.cypher")[0]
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
