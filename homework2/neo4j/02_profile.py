#!/usr/bin/env python3
"""
PROFILE delle query di queries/, con e senza vincoli e indici.

  profile/<OP>_before.txt          nessun vincolo o indice sulle proprieta'; restano gli indici LOOKUP predefiniti di Neo4j
  profile/<OP>_after.txt           tutti i vincoli e gli indici
  profile/<OP>_senza_<indice>.txt  tutti tranne quello: isola l'effetto del singolo indice
  profile/scartato_club_nome_*.txt controprova dell'indice scartato: stessa query, senza e con
  profile/controlli.txt            controlli di qualita' di schema/03_controlli.cypher
  profile/supernodi.txt            nodi con piu' relazioni
  profile/riepilogo.md             tabelle riassuntive

I tempi sono mediane di RIPETIZIONI esecuzioni senza PROFILE, dopo tre a vuoto.
Vengono tolti e ricreati solo i vincoli e gli indici del progetto. Se il database ne contiene altri lo script si
ferma senza toccare nulla. Alla fine quelli del progetto vengono sempre ricreati, anche dopo un errore.

Uso: python homework2/neo4j/02_profile.py [--solo-risultati]
"""
import argparse
import re
import statistics
import sys
import time
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))
from connessione import apri_neo4j, istruzioni, opzioni  # noqa: E402

ORDINE = ["OP1", "OP3", "OP7", "OP8", "OP9", "OP10", "OP11"]
# operazioni che motivano ogni indice. I vincoli giocatore_id e allenatore_id servono all'import, che cerca i nodi
# per ID prima di creare le relazioni: si misurano con la stessa ricerca
RICERCHE = {"IMPORT_giocatore": "MATCH (n:Giocatore {id: 7131}) RETURN n.nome AS nome",
            "IMPORT_allenatore": "MATCH (n:Allenatore {id: 383}) RETURN n.nome AS nome"}
INDICI = {"partita_id": ["OP1"], "nazionale_qid": ["OP3"], "club_qid": ["OP10"],
          "giocatore_nome": ["OP7", "OP8"], "presenza_naz_eta": ["OP3", "OP9"],
          "giocatore_id": ["IMPORT_giocatore"], "allenatore_id": ["IMPORT_allenatore"]}
SCARTATO = "club_nome"  # creato anche dalle prime versioni dell'import
RIPETIZIONI = 20
PROFILE = QUI / "profile"


def albero(piano, livello=0):
    """Operatori del piano: dal risultato (in alto) all'accesso ai dati (in basso)."""
    a = piano.get("args", {})
    yield {"operatore": piano["operatorType"].split("@")[0], "livello": livello, "righe": piano.get("rows", 0),
           "db_hits": piano.get("dbHits", 0), "dettagli": str(a.get("Details", ""))}
    for figlio in piano.get("children", []):
        yield from albero(figlio, livello + 1)


def leggi_schema():
    """{nome: istruzione} di vincoli e indici."""
    testi = [s for f in ("01_vincoli", "02_indici") for s in istruzioni(QUI / "schema" / f"{f}.cypher")]
    return {re.match(r"CREATE (?:CONSTRAINT|INDEX) (\w+)", s).group(1): s for s in testi}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--solo-risultati", action="store_true", help="mostra solo i risultati, senza misure")
    opzioni(ap)
    args = ap.parse_args()
    query = {op: istruzioni(QUI / "queries" / f"{op}.cypher")[0] for op in ORDINE}
    schema = leggi_schema()

    with apri_neo4j(args) as driver:
        def esegui(q):
            return driver.execute_query(q, database_=args.database)

        def crea(nomi):
            for nome in nomi:
                esegui(schema[nome])
            esegui("CALL db.awaitIndexes(300)")

        def estranei():
            """Vincoli e indici che non sono del progetto (esclusi gli indici LOOKUP predefiniti)."""
            nomi = {r["name"] for q in ("SHOW CONSTRAINTS YIELD name RETURN name",
                                        "SHOW INDEXES YIELD name, type WHERE type <> 'LOOKUP' RETURN name")
                    for r in esegui(q).records}
            return sorted(nomi - set(schema) - {SCARTATO})

        def togli(nome):
            tipo = "CONSTRAINT" if schema.get(nome, "").startswith("CREATE CONSTRAINT") else "INDEX"
            esegui(f"DROP {tipo} {nome} IF EXISTS")

        def togli_schema():
            for nome in [*schema, SCARTATO]:
                togli(nome)

        def misura(titolo, testo, file):
            for _ in range(3):  # a vuoto: compila il piano e riempie la cache
                esegui(testo)
            tempi = []
            for _ in range(RIPETIZIONI):
                t = time.perf_counter()
                esegui(testo)
                tempi.append((time.perf_counter() - t) * 1000)
            nodi = list(albero(esegui("PROFILE " + testo).summary.profile))
            hits, ms = sum(n["db_hits"] for n in nodi), statistics.median(tempi)
            righe = [f"{titolo}: {hits} db hits, {nodi[0]['righe']} righe, mediana {ms:.1f} ms su {RIPETIZIONI} esecuzioni "
                     f"(min {min(tempi):.1f}, max {max(tempi):.1f})", "",
                     f"{'operatore':48} {'righe':>9} {'db hits':>10}  dettagli"]
            righe += [f"{'  ' * n['livello'] + n['operatore']:48} {n['righe']:>9} {n['db_hits']:>10}  {n['dettagli'][:110]}"
                      for n in nodi]
            (PROFILE / f"{file}.txt").write_text("\n".join(righe) + "\n", encoding="utf-8")
            accesso = ", ".join(sorted({n["operatore"] for n in nodi if n["operatore"].endswith("Scan") or "Seek" in n["operatore"]}))
            print(f"  {file:28} {hits:>8} db hits {ms:>8.1f} ms  {accesso}")
            return accesso, hits, ms, nodi[0]["righe"]

        print("Controlli di qualita' (devono essere tutti 0)")
        violazioni, controlli = 0, []
        for r in esegui(istruzioni(QUI / "schema" / "03_controlli.cypher")[0]).records:
            violazioni += r["violazioni"]
            controlli.append(f"{r['violazioni']:>3}  {r['controllo']}")
            print("  " + controlli[-1])
        for op in ORDINE:
            print(f"\n[{op}]")
            for r in esegui(query[op]).records:
                print("  " + " | ".join(f"{k}: {v if not isinstance(v, list) or len(v) < 12 else str(len(v)) + ' elementi'}"
                                        for k, v in r.items()))
        if args.solo_risultati:
            return int(violazioni > 0)

        if altri := estranei():
            print(f"\nIl database contiene vincoli o indici estranei al progetto: {', '.join(altri)}.\n"
                  "Usare un database dedicato. Nulla e' stato modificato.", file=sys.stderr)
            return 2
        PROFILE.mkdir(exist_ok=True)
        (PROFILE / "controlli.txt").write_text("violazioni  controllo\n" + "\n".join(controlli) + "\n", encoding="utf-8")
        query |= RICERCHE
        senza = {}
        try:
            togli_schema()
            print("\nSenza vincoli e indici")
            prima = {op: misura(f"{op} - senza vincoli e indici", query[op], f"{op}_before") for op in ORDINE}
            crea(schema)
            print("\nCon tutti i vincoli e gli indici")
            dopo = {op: misura(f"{op} - con tutti i vincoli e gli indici", query[op], f"{op}_after") for op in query}
            print("\nUn indice alla volta: tutti gli altri restano")
            for nome, operazioni in INDICI.items():
                togli(nome)
                for op in operazioni:
                    senza[nome, op] = misura(f"{op} - senza {nome}", query[op], f"{op}_senza_{nome}")
                crea([nome])
            # OP10 cerca il club per QID e non usa il nome. Si prova la variante con entrambi, identica prima e dopo:
            # e' il caso piu' favorevole all'indice sul nome
            print("\nIndice scartato: OP10 con QID e nome, senza e con club_nome")
            variante = query["OP10"].replace("{qid: 'Q1886'}", "{qid: 'Q1886', nome: 'Atalanta'}")
            scartato = [misura("OP10 con QID e nome - senza club_nome", variante, "scartato_club_nome_before")]
            esegui("CREATE INDEX club_nome IF NOT EXISTS FOR (n:Club) ON (n.nome)")
            esegui("CALL db.awaitIndexes(300)")
            scartato.append(misura("OP10 con QID e nome - con club_nome", variante, "scartato_club_nome_after"))
        finally:
            togli_schema()
            crea(schema)

        gradi = [dict(r) for r in esegui(istruzioni(QUI / "schema" / "04_supernodi.cypher")[0]).records]

    freccia = lambda a, b: f"{a[0]} → {b[0]} | {a[1]} → {b[1]} | {b[3]} | {a[2]:.1f} → {b[2]:.1f} |"
    tab = [f"Mediane di {RIPETIZIONI} esecuzioni.", "", "## Effetto del singolo indice (tutti gli altri presenti)", "",
           "| Indice | OP | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |",
           "| --- | --- | --- | --- | --- | --- |"]
    tab += [f"| `{nome}` | {op} | {freccia(v, dopo[op])}" for (nome, op), v in senza.items()]
    tab += ["", "## Solo indici LOOKUP predefiniti → tutti i vincoli e gli indici", "", "| OP | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |",
            "| --- | --- | --- | --- | --- |"]
    tab += [f"| {op} | {freccia(prima[op], dopo[op])}" for op in ORDINE]
    tab += ["", "## Indice scartato", "", "OP10 con QID e nome del club, senza → con `club_nome`:", "",
            "| Operatore | db hits | righe | ms |", "| --- | --- | --- | --- |", f"| {freccia(*scartato)}"]
    sup = ["| Label | Nodi | Grado medio | Grado massimo | Nodo |", "| --- | --- | --- | --- | --- |"]
    sup += [f"| {g['label']} | {g['nodi']} | {g['grado_medio']} | {g['grado_massimo']} | {g['nodo_massimo']} |" for g in gradi]
    (PROFILE / "supernodi.txt").write_text("\n".join(sup) + "\n", encoding="utf-8")
    (PROFILE / "riepilogo.md").write_text("\n".join(tab + ["", "## Supernodi", ""] + sup) + "\n", encoding="utf-8")
    print("\n" + "\n".join(sup) + "\n\nSalvato profile/riepilogo.md")
    return int(violazioni > 0)


if __name__ == "__main__":
    sys.exit(main())
