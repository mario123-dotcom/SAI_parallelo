#!/usr/bin/env python3
"""Figura di OP10: il giovane italiano che gioca nelle zone piu' simili a quelle di Berardi e di Kane.

Legge da MongoDB la collezione tocchi_zone (mongodb/00_tocchi_zone.js) e i nomi in players. Sola lettura.
Uso: python3 homework2/figure/figura_op10.py [--mongo mongodb://localhost:27017/dms_giovani]
Scrive homework2/figure/figura_op10.png
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
from pymongo import MongoClient

QUI = Path(__file__).resolve().parent
LOGO = QUI.parent.parent / "homework1" / "statsbomb-logo.png"
# ognuno con il primo della sua lista in OP10
COPPIE = [("Domenico Berardi", "Matteo Politano"), ("Harry Kane", "Andrea Belotti")]
# x, y, larghezza, altezza: attacco verso l'alto, quindi in orizzontale c'e' la y di StatsBomb e in verticale la x
ZONE = {"Area": (18, 102, 44, 18), "Trequarti centrale": (18, 80, 44, 22), "Fascia sinistra": (0, 80, 18, 40),
        "Fascia destra": (62, 80, 18, 40), "Costruzione": (0, 60, 80, 20)}
LINEE = [(0, 60, 80, 60), (18, 102, 44, 18), (30, 114, 20, 6), (36, 120, 8, 1.6)]
SFONDO, TESTO, GRIGIO = "#fcfcfb", "#1f1f1e", "#6b6a66"
AZZURRI = ["#f3f7fc", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]


def leggi(db):
    """Per ogni giocatore la % delle azioni in ogni zona; per ogni coppia la somiglianza di OP10."""
    quote = {}
    for nome in (n for coppia in COPPIE for n in coppia):
        g = db.players.find_one({"name": nome}, {"_id": 1})
        quote[nome] = dict.fromkeys(ZONE, 0) | {r["zona"]: r["quota"] for r in db.tocchi_zone.find({"player_id": g["_id"]})}
    return quote, [sum(min(quote[a][z], quote[b][z]) for z in ZONE) for a, b in COPPIE]


def disegna(quote, somiglianze, file):
    plt.rcParams["font.family"] = "Inter" if "Inter" in font_manager.get_font_names() else "DejaVu Sans"
    fig, assi = plt.subplots(2, 2, figsize=(10, 9.4), facecolor=SFONDO)
    fig.subplots_adjust(left=.03, right=.97, top=.86, bottom=.1, hspace=.2, wspace=.3)
    scala = LinearSegmentedColormap.from_list("azioni", AZZURRI)
    massimo = max(v for q in quote.values() for v in q.values())
    for riga, coppia in enumerate(COPPIE):
        for a, nome in zip(assi[riga], coppia):
            for zona, (x, y, l, h) in ZONE.items():
                v = quote[nome][zona]
                colore = "white" if v / massimo > .55 else TESTO
                a.add_patch(Rectangle((x, y), l, h, fc=scala(v / massimo), ec=SFONDO, lw=2.5))
                cy = 107.5 if zona == "Area" else y + h / 2  # nell'area si lascia libero lo spazio dell'area piccola
                a.text(x + l / 2, cy + 1.3, f"{v:.0f}%", ha="center", va="center", fontsize=16, weight="bold", color=colore, zorder=5)
                a.text(x + l / 2, cy - 2.2, zona.replace("Fascia ", "Fascia\n"), ha="center", va="top", fontsize=9, color=colore, zorder=5)
            for x, y, l, h in LINEE:
                a.add_patch(Rectangle((x, y), l, h, fill=False, ec="#55544f", lw=1.1, zorder=3))
            a.set(xlim=(-1, 81), ylim=(59, 122.5), aspect="equal")
            a.axis("off")
            a.set_title(nome, fontsize=13, weight="bold", color=TESTO)
        centro = sum(assi[riga, 0].get_position().intervaly) / 2
        fig.text(.5, centro + .012, f"{somiglianze[riga]:.0f}", ha="center", va="center", fontsize=28, weight="bold", color=AZZURRI[5])
        fig.text(.5, centro - .022, "su 100", ha="center", va="center", fontsize=10, color=GRIGIO)
    fig.suptitle("Chi gioca nelle stesse zone di Berardi e di Kane", fontsize=15, weight="bold", color=TESTO, y=.965)
    fig.text(.03, .025, "% delle azioni con palla in ogni zona, calci piazzati esclusi. Attacco verso l'alto, metà campo offensiva, stagione 2015/16.\n"
             "Somiglianza: in ogni zona la quota più bassa dei due, sommata sulle cinque zone.",
             fontsize=8.5, color=GRIGIO, va="bottom")
    logo = fig.add_axes([.79, .02, .18, .05])
    logo.imshow(plt.imread(LOGO))
    logo.axis("off")
    fig.savefig(file, dpi=150, facecolor=SFONDO)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mongo", default="mongodb://localhost:27017/dms_giovani")
    args = ap.parse_args()
    with MongoClient(args.mongo, serverSelectionTimeoutMS=5000) as client:
        quote, somiglianze = leggi(client.get_default_database())
    disegna(quote, somiglianze, QUI / "figura_op10.png")
    for (a, b), n in zip(COPPIE, somiglianze):
        print(f"{a} - {b}: {n:.1f} su 100")
    print("Salvato homework2/figure/figura_op10.png")


if __name__ == "__main__":
    main()
