"""Opzioni comuni e connessioni a MongoDB e Neo4j. La password non va mai scritta nei file."""
import getpass
import os
import sys

try:
    from neo4j import GraphDatabase
    from pymongo import MongoClient
except ImportError:
    sys.exit("Mancano le librerie: python -m pip install -r homework2/requirements.txt")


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
