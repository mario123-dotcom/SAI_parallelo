#!/usr/bin/env python3
"""
Ripete tutte le misure dell'homework 2, in ordine e con una sola richiesta di password:
explain MongoDB, test di equivalenza, PROFILE Neo4j, confronto dei tempi. Si ferma al primo errore.

Prerequisiti: MongoDB con dms_giovani e le collezioni create da mongodb/00_*.js, Neo4j con il grafo gia' importato, mongosh nel PATH.
Uso: python homework2/misure/misura_tutto.py [--neo4j ...] [--utente ...] [--database ...]
"""
import argparse
import getpass
import os
import shutil
import subprocess
import sys
from pathlib import Path

QUI = Path(__file__).resolve().parent
HW2 = QUI.parent
sys.path.insert(0, str(HW2 / "neo4j"))
from connessione import opzioni  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opzioni(ap)
    args = ap.parse_args()
    if not shutil.which("mongosh"):
        print("mongosh non trovato: aggiungerlo al PATH")
        return 2
    ambiente = {k: v for k, v in os.environ.items() if k != "HW2_MODO"} | {"PYTHONUTF8": "1"}
    ambiente.setdefault("NEO4J_PASSWORD", "")
    ambiente["NEO4J_PASSWORD"] = ambiente["NEO4J_PASSWORD"] or getpass.getpass("Password di Neo4j: ")
    neo = ["--neo4j", args.neo4j, "--utente", args.utente, "--database", args.database]
    passi = [(f"explain MongoDB {f.stem}", ["mongosh", "dms_giovani", "--quiet", str(f)]) for f in sorted((HW2 / "mongodb").glob("OP*.js"))]
    passi += [("test di equivalenza", [sys.executable, str(QUI / "test_equivalenza.py"), *neo]),
              ("PROFILE Neo4j", [sys.executable, str(HW2 / "neo4j" / "profile" / "misura_indici.py"), *neo]),
              ("confronto dei tempi", [sys.executable, str(QUI / "benchmark.py"), *neo])]
    for i, (nome, comando) in enumerate(passi, 1):
        print(f"\n===== {i}/{len(passi)} {nome} =====", flush=True)
        codice = subprocess.run(comando, env=ambiente).returncode
        if codice:
            print(f"\nFERMATO: '{nome}' e' terminato con codice {codice}")
            return codice
    print("\nTUTTO FATTO. File aggiornati: mongodb/explain/, neo4j/profile/, misure/benchmark_risultati.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
