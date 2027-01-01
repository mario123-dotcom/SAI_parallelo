#!/usr/bin/env python3
"""
PROFILE delle query di neo4j/queries/, con e senza vincoli e indici.

  profile/<OP>_before.txt          nessun vincolo o indice sulle proprieta'; restano gli indici LOOKUP predefiniti di Neo4j
  profile/<OP>_after.txt           tutti i vincoli e gli indici
  profile/<OP>_senza_<indice>.txt  tutti tranne quello: isola l'effetto del singolo indice
  profile/scartato_giocatore_nazionalita_*.txt  indice scartato: stessa query, senza e con
  profile/controlli.txt            controlli di qualita' di schema/03_controlli.cypher
  profile/supernodi.txt            nodi con piu' relazioni
  profile/riepilogo.md             tabelle riassuntive

I tempi sono misurati senza PROFILE, con la regola di connessione.py: la stessa di benchmark.py.
Vengono tolti e ricreati solo i vincoli e gli indici del progetto. Se il database ne contiene altri lo script si
ferma senza toccare nulla. OP5 e' una scrittura: ogni esecuzione, PROFILE compreso, alterna due valori e alla fine
si rimette quello originale. Alla fine quelli del progetto vengono sempre ricreati, anche dopo un errore.

Uso: python homework2/neo4j/profile/misura_indici.py [--solo-risultati]
"""
import argparse
import re
import sys
from itertools import cycle
from pathlib import Path

QUI = Path(__file__).resolve().parent
NEO4J = QUI.parent
sys.path.insert(0, str(NEO4J))
from connessione import ESECUZIONI, MINUTI_OP5, REGOLA, apri_neo4j, cronometra, istruzioni, opzioni, query_di  # noqa: E402

ORDINE = ["OP1", "OP2", "OP3", "OP4", "OP5", "OP7", "OP8", "OP9", "OP10"]
# operazioni che motivano ogni indice. I vincoli che servono solo all'import, che cerca i nodi per ID prima di creare
# le relazioni, si misurano con la stessa ricerca
RICERCHE = {"IMPORT_giocatore": "MATCH (n:Giocatore {id: 7131}) RETURN n.nome AS nome",
            "IMPORT_allenatore": "MATCH (n:Allenatore {id: 383}) RETURN n.nome AS nome",
            "IMPORT_club": "MATCH (n:Club {qid: 'Q8603'}) RETURN n.nome AS nome",
            "IMPORT_evento": "MATCH (n:Evento {id: '018abfd4-ee98-402b-85d8-97a49c43b08e'}) RETURN n.xg AS xg",
            "IMPORT_zona": "MATCH (n:Zona {nome: 'Area'}) RETURN n.nome AS nome"}
INDICI = {"partita_id": ["OP1", "OP5"], "nazionale_qid": ["OP3", "OP9"],
          "giocatore_nome": ["OP8", "OP10"], "presenza_naz_eta": ["OP3", "OP7", "OP10"], "evento_posizione": ["OP4"],
          "giocatore_id": ["OP2", "OP5", "IMPORT_giocatore"], "allenatore_id": ["IMPORT_allenatore"], "club_qid": ["OP2", "IMPORT_club"],
          "evento_id": ["IMPORT_evento"], "zona_nome": ["IMPORT_zona"]}
SCARTATO = "giocatore_nazionalita"  # provato su OP9, non fa parte dello schema
CREA_SCARTATO = f"CREATE INDEX {SCARTATO} IF NOT EXISTS FOR (n:Giocatore) ON (n.nazionalita)"
PROFILE = QUI


def albero(piano, livello=0):
    """Operatori del piano: dal risultato (in alto) all'accesso ai dati (in basso)."""
    a = piano.get("args", {})
    yield {"operatore": piano["operatorType"].split("@")[0], "livello": livello, "righe": piano.get("rows", 0),
           "db_hits": piano.get("dbHits", 0), "dettagli": str(a.get("Details", ""))}
    for figlio in piano.get("children", []):
        yield from albero(figlio, livello + 1)


def leggi_schema():
    """{nome: istruzione} di vincoli e indici."""
    testi = [s for f in ("01_vincoli", "02_indici") for s in istruzioni(NEO4J / "schema" / f"{f}.cypher")]
    return {re.match(r"CREATE (?:CONSTRAINT|(?:POINT )?INDEX) (\w+)", s).group(1): s for s in testi}


def bersaglio(istruzione):
    """Come compare l'indice nei piani, per esempio Partita(id) o IN_LISTA(nazionalita, eta)."""
    etichetta = re.search(r"FOR .*?:(\w+)", istruzione).group(1)
    campi = re.findall(r"\w+\.(\w+)", istruzione)
    return f"{etichetta}({', '.join(campi)})"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--solo-risultati", action="store_true", help="mostra solo i risultati, senza misure")
    opzioni(ap)
    args = ap.parse_args()
    query = {op: query_di(op) for op in ORDINE}
    schema = leggi_schema()

    with apri_neo4j(args) as driver:
        minuti = cycle(MINUTI_OP5)

        def esegui(q, lettura=False):
            """OP5 e' l'unica query con un parametro, e l'unica che scrive."""
            if "$minuti" in q:
                return driver.execute_query(q, minuti=next(minuti), database_=args.database)
            return driver.execute_query(q, database_=args.database, routing_="r" if lettura else "w")

        def ripristina():
            driver.execute_query(query["OP5"][0], minuti=MINUTI_OP5[1], database_=args.database)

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

        def misura(titolo, testi, file):
            """OP2 ha tre istruzioni: tempi, righe e db hits si sommano."""
            t = cronometra(lambda: [[r.data() for r in esegui(q, lettura=True).records] for q in testi])
            nodi = [n for q in testi for n in albero(esegui("PROFILE " + q).summary.profile)]
            hits, ms, trovate = sum(n["db_hits"] for n in nodi), t["mediana"], sum(n["righe"] for n in nodi if not n["livello"])
            righe = [f"{titolo}: {hits} db hits, {trovate} righe, mediana {ms:.1f} ms "
                     f"(min {t['min']:.1f}, max {t['max']:.1f})", "",
                     f"{'operatore':48} {'righe':>9} {'db hits':>10}  dettagli"]
            righe += [f"{'  ' * n['livello'] + n['operatore']:48} {n['righe']:>9} {n['db_hits']:>10}  {n['dettagli'][:110]}"
                      for n in nodi]
            (PROFILE / f"{file}.txt").write_text("\n".join(righe) + "\n", encoding="utf-8")
            accesso = ", ".join(sorted({n["operatore"] for n in nodi if n["operatore"].endswith("Scan") or "Seek" in n["operatore"]}))
            print(f"  {file:28} {hits:>8} db hits {ms:>8.1f} ms  {accesso}")
            usati = " ".join(n["dettagli"] for n in nodi if "Index" in n["operatore"])
            return accesso, hits, ms, trovate, usati

        print("Controlli di qualita' (devono essere tutti 0)")
        violazioni, controlli = 0, []
        for r in esegui(istruzioni(NEO4J / "schema" / "03_controlli.cypher")[0]).records:
            violazioni += r["violazioni"]
            controlli.append(f"{r['violazioni']:>3}  {r['controllo']}")
            print("  " + controlli[-1])
        for op in ORDINE:
            print(f"\n[{op}]")
            for q in query[op]:
                righe = esegui(q).records
                for r in righe[:20]:
                    print("  " + " | ".join(f"{k}: {v if not isinstance(v, list) or len(v) < 12 else str(len(v)) + ' elementi'}"
                                            for k, v in r.items()))
                if len(righe) > 20:
                    print(f"  ... {len(righe)} righe in tutto")
        ripristina()
        if args.solo_risultati:
            return int(violazioni > 0)

        if altri := estranei():
            print(f"\nIl database contiene vincoli o indici estranei al progetto: {', '.join(altri)}.\n"
                  "Usare un database dedicato. Nulla e' stato modificato.", file=sys.stderr)
            return 2
        (PROFILE / "controlli.txt").write_text("violazioni  controllo\n" + "\n".join(controlli) + "\n", encoding="utf-8")
        query |= {nome: [q] for nome, q in RICERCHE.items()}
        senza = {}
        try:
            # riscaldamento: dopo l'avvio Neo4j e' piu' lento, e le prime misure sarebbero svantaggiate
            for _ in range(ESECUZIONI):
                for testi in query.values():
                    for q in testi:
                        esegui(q, lettura=True)
            togli_schema()
            print("\nSenza vincoli e indici")
            prima = {op: misura(f"{op} - senza vincoli e indici", query[op], f"{op}_before") for op in ORDINE}
            crea(schema)
            print("\nUn indice alla volta: tutti gli altri restano")
            for nome, operazioni in INDICI.items():
                togli(nome)
                for op in operazioni:
                    senza[nome, op] = misura(f"{op} - senza {nome}", query[op], f"{op}_senza_{nome}")
                crea([nome])
            print("\nCon tutti i vincoli e gli indici")
            dopo = {op: misura(f"{op} - con tutti i vincoli e gli indici", query[op], f"{op}_after") for op in query}
            # OP9 filtra i giocatori per nazionalita': si prova se un indice su quel campo serve, senza cambiare la query
            print("\nIndice scartato: OP9 senza e con giocatore_nazionalita")
            scartato = [misura(f"OP9 - senza {SCARTATO}", query["OP9"], f"scartato_{SCARTATO}_before")]
            esegui(CREA_SCARTATO)
            esegui("CALL db.awaitIndexes(300)")
            scartato.append(misura(f"OP9 - con {SCARTATO}", query["OP9"], f"scartato_{SCARTATO}_after"))
        finally:
            togli_schema()
            crea(schema)
            ripristina()

        gradi, allenatori = ([dict(r) for r in esegui(q).records] for q in istruzioni(NEO4J / "schema" / "04_supernodi.cypher"))

    freccia = lambda a, b: f"{a[0]} → {b[0]} | {a[1]} → {b[1]} | {b[3]} | {a[2]:.1f} → {b[2]:.1f} |"
    usato = lambda istruzione, m: "si'" if bersaglio(istruzione) in m[4] else "no"
    tab = [f"Tempi in ms. {REGOLA}.", "", "## Effetto del singolo indice (tutti gli altri presenti)", "",
           "| Indice | OP | Usato | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |",
           "| --- | --- | --- | --- | --- | --- | --- |"]
    tab += [f"| `{nome}` | {op} | {usato(schema[nome], dopo[op])} | {freccia(v, dopo[op])}" for (nome, op), v in senza.items()]
    tab += ["", "## Solo indici LOOKUP predefiniti → tutti i vincoli e gli indici", "", "| OP | Operatore prima → dopo | db hits prima → dopo | righe | ms prima → dopo |",
            "| --- | --- | --- | --- | --- |"]
    tab += [f"| {op} | {freccia(prima[op], dopo[op])}" for op in ORDINE]
    tab += ["", "## Indice scartato", "", f"OP9, senza → con `{SCARTATO}` (usato: {usato(CREA_SCARTATO, scartato[1])}):", "",
            "| Operatore | db hits | righe | ms |", "| --- | --- | --- | --- |", f"| {freccia(*scartato)}"]
    sup = ["| Label | Nodi | Grado medio | Grado massimo | Nodo |", "| --- | --- | --- | --- | --- |"]
    sup += [f"| {g['label']} | {g['nodi']} | {g['grado_medio']} | {g['grado_massimo']} | {g['nodo_massimo']} |" for g in gradi]
    sup += ["", "Allenatori con piu' giocatori (`ALLENATO_DA`):", "", "| Allenatore | Giocatori |", "| --- | --- |"]
    sup += [f"| {a['allenatore']} | {a['giocatori']} |" for a in allenatori]
    (PROFILE / "supernodi.txt").write_text("\n".join(sup) + "\n", encoding="utf-8")
    (PROFILE / "riepilogo.md").write_text("\n".join(tab + ["", "## Supernodi", ""] + sup) + "\n", encoding="utf-8")
    print("\n" + "\n".join(sup) + "\n\nSalvato profile/riepilogo.md")
    return int(violazioni > 0)


if __name__ == "__main__":
    sys.exit(main())
