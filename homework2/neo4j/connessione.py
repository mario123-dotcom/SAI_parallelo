"""Parti comuni agli script Python: opzioni, connessioni a MongoDB e Neo4j, distinzione tra club e nazionali,
regola con cui si misurano i tempi. La password non va mai scritta nei file."""
import getpass
import os
import statistics
import sys
import time
from functools import lru_cache
from pathlib import Path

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


# regola dei tempi, uguale per i due database e per benchmark.py e misura_indici.py
ESECUZIONI = 100
REGOLA = f"Mediana di {ESECUZIONI} esecuzioni consecutive, dopo {ESECUZIONI} a vuoto"


def cronometra(f):
    """Mediana, minimo e massimo in ms. Le esecuzioni a vuoto portano a regime piani e cache."""
    for _ in range(ESECUZIONI):
        f()
    tempi = []
    for _ in range(ESECUZIONI):
        t = time.perf_counter()
        f()
        tempi.append((time.perf_counter() - t) * 1000)
    return {"mediana": round(statistics.median(tempi), 2), "min": round(min(tempi), 2), "max": round(max(tempi), 2)}


# OP5 corregge i minuti di una presenza: valore corretto e valore originale. Nelle misure si alternano, cosi' ogni
# esecuzione scrive davvero; alla fine si rimette l'originale
MINUTI_OP5 = (62.4, 61.4)


def opzioni(ap):
    ap.add_argument("--neo4j", default="neo4j://127.0.0.1:7687")
    ap.add_argument("--utente", default="neo4j")
    ap.add_argument("--database", default="neo4j")


def apri_neo4j(args):
    password = os.environ.get("NEO4J_PASSWORD") or getpass.getpass("Password di Neo4j: ")
    driver = GraphDatabase.driver(args.neo4j, auth=(args.utente, password))
    driver.verify_connectivity()
    return driver


# OP2 risponde a tre domande, con tre istruzioni; negli altri file la query e' la prima istruzione
PARTI_OP2 = ("profilo", "passaggi", "tiri")


def istruzioni(percorso):
    """Istruzioni Cypher di un file, separate da ';' e senza righe di commento."""
    righe = [r for r in percorso.read_text(encoding="utf-8").splitlines() if not r.strip().startswith("//")]
    return [s.strip() for s in "\n".join(righe).split(";") if s.strip()]


@lru_cache
def query_di(op):
    """Istruzioni da eseguire e misurare per un'operazione: tre per OP2, una per le altre."""
    tutte = istruzioni(Path(__file__).resolve().parent / "queries" / f"{op}.cypher")
    return tutte if op == "OP2" else tutte[:1]


def risultato(op, esegui):
    """Risultato di un'operazione; esegui riceve un'istruzione e restituisce le sue righe."""
    righe = [esegui(q) for q in query_di(op)]
    return dict(zip(PARTI_OP2, righe)) if op == "OP2" else righe[0]
