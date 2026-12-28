"""Parti comuni agli script Python: opzioni, connessioni a MongoDB e Neo4j, distinzione tra club e nazionali,
regola con cui si misurano i tempi. La password non va mai scritta nei file."""
import getpass
import os
import statistics
import sys
import time

try:
    from neo4j import GraphDatabase
    from pymongo import MongoClient
except ImportError:
    sys.exit("Mancano le librerie: python -m pip install -r homework2/requirements.txt")


# club che nell'homework 1 hanno national_team = true solo perche' il nome contiene "National"
FALSE_NAZIONALI = {"Q1051147", "Q6048161"}  # Enyimba International, International Allies
# rappresentative che nell'homework 1 hanno national_team = false: non sono club
SELEZIONI = {"Q3632340", "Q16848688", "Q17228", "Q1322761",  # B Italia, Lega Pro, Catalogna, Galizia
             "Q738846", "Q1125275", "Q910598", "Q739684"}    # Paesi Baschi, Andalusia, Bretagna, Martinica


def nazionale(v):
    """Vero se la voce di carriera e' di una nazionale o di una rappresentativa, falso se e' di un club."""
    return v["club_qid"] in SELEZIONI or (v["national_team"] and v["club_qid"] not in FALSE_NAZIONALI)


# regola dei tempi, uguale per i due database e per benchmark.py e 02_profile.py
A_VUOTO, GIRI, RIPRESA, MISURE = 100, 5, 10, 20
REGOLA = (f"{A_VUOTO} esecuzioni a vuoto, poi {GIRI} giri: in ogni giro {RIPRESA} esecuzioni a vuoto e {MISURE} misurate, "
          f"consecutive ({GIRI * MISURE} misure in tutto)")


def riassumi(tempi):
    return {"mediana": round(statistics.median(tempi), 2), "min": round(min(tempi), 2), "max": round(max(tempi), 2)}


def cronometra(funzioni):
    """Mediana, minimo e massimo in ms di ogni funzione, con la stessa regola per tutte.

    Le esecuzioni a vuoto iniziali portano a regime piano e cache. Dentro un giro ogni funzione si ripete di seguito: dopo una
    pausa la prima query e' piu' lenta, e RIPRESA la assorbe. I giri distribuiscono su tutte i rallentamenti del computer.
    """
    for f in funzioni.values():
        for _ in range(A_VUOTO):
            f()
    tempi = {k: [] for k in funzioni}
    for _ in range(GIRI):
        for k, f in funzioni.items():
            for _ in range(RIPRESA):
                f()
            for _ in range(MISURE):
                t = time.perf_counter()
                f()
                tempi[k].append((time.perf_counter() - t) * 1000)
    return {k: riassumi(v) for k, v in tempi.items()}


def opzioni(ap):
    ap.add_argument("--neo4j", default="neo4j://127.0.0.1:7687")
    ap.add_argument("--utente", default="neo4j")
    ap.add_argument("--database", default="neo4j")


def apri_neo4j(args):
    password = os.environ.get("NEO4J_PASSWORD") or getpass.getpass("Password di Neo4j: ")
    driver = GraphDatabase.driver(args.neo4j, auth=(args.utente, password))
    driver.verify_connectivity()
    return driver


def istruzioni(percorso):
    """Istruzioni Cypher di un file, separate da ';' e senza righe di commento."""
    righe = [r for r in percorso.read_text(encoding="utf-8").splitlines() if not r.strip().startswith("//")]
    return [s.strip() for s in "\n".join(righe).split(";") if s.strip()]
