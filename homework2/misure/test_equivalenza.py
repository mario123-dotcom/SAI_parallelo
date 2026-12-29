#!/usr/bin/env python3
"""Confronto di tutte le query HW2 con risultati di riferimento Python indipendenti.

Non modifica gli indici o i file explain/profile. OP5 e' una scrittura: corregge i minuti di una presenza e poi rimette
il valore originale; le altre operazioni leggono soltanto. I riferimenti si calcolano da events, players,
appearances, matches e coaches, non dalle collezioni derivate create da mongodb/00_*.js.
Esegue i file mongodb/OP*.js e neo4j/queries/OP*.cypher. Exit code 1 se un'operazione da' un
risultato diverso o va in errore, 2 se il test non puo' iniziare o si interrompe
(per esempio per la connessione). --solo-mongo limita il test a MongoDB.
"""
import argparse
from collections import defaultdict
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys

QUI = Path(__file__).resolve().parent
HW2 = QUI.parent
sys.path.insert(0, str(HW2 / "neo4j"))
from connessione import MINUTI_OP5, MongoClient, apri_neo4j, istruzioni, nazionale, opzioni

ORDINE = ("OP1", "OP3", "OP5", "OP7", "OP8", "OP9", "OP10", "OP11")
FINE = datetime(2016, 7, 1)
STAGIONE = "2015/2016"
DA, A = 7131, 10955   # Berardi e Kane
PARTITA_OP5 = 3878546  # Sassuolo-Napoli: OP5 corregge i minuti di Berardi
ITALIA = "Q676899"
ANNO_FINALE = 2026   # fine degli incarichi ancora in corso, come in mongodb/00_allenatori.js
CATENE_OP8 = 8
PIAZZATI = {"Corner", "Throw-in", "Free Kick", "Goal Kick", "Kick Off", "Penalty"}
AZIONI = ["Pass", "Ball Receipt*", "Carry", "Shot", "Dribble"]
# i risultati sono arrotondati, i riferimenti no: scarto massimo ammesso per ogni campo
SCARTI = {"quota": 0.0501, "somiglianza": 0.0501, "minuti": 0.0501, "totale": 0.0501, "in_squadra": 0.0501, "xg_tiri": 0.00501, "xg_creato": 0.00501}


def coppie_allenatori(db, players):
    """Coppie (giocatore, allenatore): in campo nel 2015/16, oppure nello stesso club negli stessi anni."""
    squadre = {(m["_id"], s["team_id"]): [a["coach_id"] for a in s["managers"]] for m in db.matches.find() for s in (m["home"], m["away"])}
    coppie = {(h["player_id"], c) for h in db.appearances.find({"minutes": {"$gt": 0}}) for c in squadre[h["match_id"], h["team_id"]]}

    def periodo(v):
        return v["start"].year, v["end"].year if v["end"] else ANNO_FINALE

    incarichi = [(c["_id"], v["club_qid"], *periodo(v)) for c in db.coaches.find() for v in c["coaching_career"] if v["start"]]
    for pid, p in players.items():
        voci = [(v["club_qid"], *periodo(v)) for v in p["career"] if (v["apps"] or 0) > 0 and v["start"] and not nazionale(v)]
        coppie |= {(pid, c) for c, club, dal, al in incarichi for q, inizio, fine in voci if q == club and inizio < al and dal < fine}
    return coppie


def catene_minime(coppie):
    """Tutte le catene piu' corte da Berardi a Kane: ID di giocatori e allenatori alternati."""
    guide, allievi = defaultdict(set), defaultdict(set)
    for g, a in coppie:
        guide[g].add(a)
        allievi[a].add(g)
    catene, visti = [(DA,)], {DA}
    while catene and not any(c[-1] == A for c in catene):
        catene = [(*c, a, g) for c in catene for a in guide[c[-1]] for g in allievi[a] - visti]
        visti |= {c[-1] for c in catene}
    return {c for c in catene if c[-1] == A}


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


def stati_op5(db, players):
    """Minuti e totali di Berardi attesi con ognuno dei due valori di OP5, ricalcolati dalle formazioni."""
    righe = [(m["_id"], r["team_id"], r["minutes"]) for m in db.matches.find({"lineups.player_id": DA}, {"lineups": 1})
             for r in m["lineups"] if r["player_id"] == DA]
    squadra = next(t for p, t, _ in righe if p == PARTITA_OP5)
    stati = {}
    for minuti in MINUTI_OP5:
        nuovi = [(t, minuti if p == PARTITA_OP5 else n) for p, t, n in righe]
        stati[minuti] = [dict(giocatore=players[DA]["name"], minuti=minuti, totale=sum(n for _, n in nuovi),
                              in_squadra=sum(n for t, n in nuovi if t == squadra))]
    return stati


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
    return {"OP1": op1, "OP3": a3, "OP5": stati_op5(db, players), "OP7": op7, "OP8": catene_minime(coppie_allenatori(db, players)), "OP9": op9, "OP10": op10, "OP11": op11}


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
        # atteso contiene tutte le catene piu' corte: se quella trovata e' tra queste, distanza, estremi e ogni passo sono giusti
        assert len(atteso) == CATENE_OP8, f"Catene piu' corte nel riferimento: {len(atteso)}"
        # Neo4j e $graphLookup restituiscono una lista, la ricerca per livelli un oggetto
        righe = risultato if isinstance(risultato, list) else [risultato]
        assert len(righe) == 1 and righe[0], "Attesa una sola catena"
        ids, lunghezza = tuple(righe[0]["ids"]), len(next(iter(atteso)))
        assert len(ids) == lunghezza and righe[0]["allenatori"] == lunghezza // 2, "Distanza diversa dal riferimento"
        assert (ids[0], ids[-1]) == (DA, A), "Estremi errati"
        assert ids in atteso, "Un passo della catena non e' nei dati sorgente"
        return f"{lunghezza // 2} allenatori (catena piu' corta valida)"
    if op == "OP5":   # il valore scritto deve essere uno dei due previsti, con i totali corrispondenti
        assert len(risultato) == 1 and risultato[0]["minuti"] in atteso, f"Risultato inatteso: {risultato!r}"
        atteso = atteso[risultato[0]["minuti"]]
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
    with MongoClient(args.mongo) as client:
        d = client.get_default_database()
        if not uguali(stati_op5(d, {DA: d.players.find_one({"_id": DA})})[MINUTI_OP5[1]][0]["totale"],
                      d.players.find_one({"_id": DA})["season_totals"]["minutes"], "totale"):
            errori += 1
            print("ERRORE MongoDB OP5: valore originale non ripristinato", flush=True)
    if not args.solo_mongo:
        with apri_neo4j(args) as driver:
            def esegui_neo(op, istruzione=0):
                query = istruzioni(HW2 / "neo4j" / "queries" / f"{op}.cypher")[istruzione]
                return driver.execute_query(query, database_=args.database, routing_="r").records
            def op5_neo():
                """Corregge, rilegge i valori salvati e rimette l'originale."""
                query = istruzioni(HW2 / "neo4j" / "queries" / "OP5.cypher")[0]
                scrivi = lambda minuti: driver.execute_query(query, minuti=minuti, database_=args.database)
                rileggi = lambda: [r.data() for r in driver.execute_query(
                    "MATCH (c:Club)<-[s:GIOCA_PER]-(g:Giocatore {id: $g})-[r:IN_LISTA]->(:Partita {id: $p}) WHERE c.team_id = r.team_id "
                    "RETURN g.nome AS giocatore, r.minuti AS minuti, g.minuti AS totale, s.minuti AS in_squadra",
                    g=DA, p=PARTITA_OP5, database_=args.database, routing_="r").records]
                try:
                    scrivi(MINUTI_OP5[0])
                    corretto = rileggi()
                finally:
                    scrivi(MINUTI_OP5[1])
                assert corretto[0]["minuti"] == MINUTI_OP5[0], "Correzione non salvata"
                assert uguali(rileggi(), attesi["OP5"][MINUTI_OP5[1]]), "Valore originale non ripristinato"
                return corretto
            verifica("Neo4j", lambda op: op5_neo() if op == "OP5" else [r.data() for r in esegui_neo(op)])
            # la seconda istruzione di OP8 elenca tutte le catene piu' corte
            catene = [tuple(r["ids"]) for r in esegui_neo("OP8", 1)]
            giuste = len(catene) == CATENE_OP8 and set(catene) == attesi["OP8"]
            errori += not giuste
            print(f"{'OK' if giuste else 'ERRORE'} Neo4j   OP8 : {len(catene)} catene piu' corte, attese {CATENE_OP8}", flush=True)
    print(f"{'MongoDB' if args.solo_mongo else 'MongoDB + Neo4j'}: {errori} errori")
    return int(errori != 0)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (Exception, KeyboardInterrupt) as e:
        print(f"Test non conclusivo: {e}", file=sys.stderr)
        sys.exit(2)
