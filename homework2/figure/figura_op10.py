#!/usr/bin/env python3
"""Figura di OP10: dove toccano palla Berardi e Kane, e da quali zone creano pericolo.

Legge da MongoDB la collezione tocchi_zone (mongodb/00_tocchi_zone.js) e i minuti in players. Sola lettura.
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
NOMI = ["Harry Kane", "Domenico Berardi"]
# x, y, larghezza, altezza: attacco verso l'alto, quindi in orizzontale c'e' la y di StatsBomb e in verticale la x
ZONE = {"Area": (18, 102, 44, 18), "Trequarti centrale": (18, 80, 44, 22), "Fascia sinistra": (0, 80, 18, 40),
        "Fascia destra": (62, 80, 18, 40), "Costruzione": (0, 60, 80, 20)}
LINEE = [(0, 60, 80, 60), (18, 102, 44, 18), (30, 114, 20, 6), (36, 120, 8, 1.6)]
SFONDO, TESTO, GRIGIO = "#fcfcfb", "#1f1f1e", "#6b6a66"
AZZURRI = ["#f3f7fc", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
ARANCI = ["#fdf6f1", "#fbdcc8", "#f7b58f", "#f08c56", "#e8590c", "#c04a0a", "#933807"]


def leggi(db):
    """Per ogni giocatore: % delle azioni e % del pericolo in ogni zona, pericolo totale ogni 90 minuti."""
    dati = {}
    for nome in NOMI:
        g = db.players.find_one({"name": nome}, {"season_totals.minutes": 1})
        righe = {r["zona"]: r for r in db.tocchi_zone.find({"player_id": g["_id"]})}
        pericolo = {z: righe[z]["xg_tiri"] + righe[z]["xg_creato"] if z in righe else 0 for z in ZONE}
        totale = sum(pericolo.values())
        dati[nome] = {"azioni": {z: righe[z]["quota"] if z in righe else 0 for z in ZONE},
                      "pericolo": {z: 100 * p / totale for z, p in pericolo.items()},
                      "ogni90": totale * 90 / g["season_totals"]["minutes"]}
    return dati


def disegna(dati, file):
    plt.rcParams["font.family"] = "Inter" if "Inter" in font_manager.get_font_names() else "DejaVu Sans"
    fig, assi = plt.subplots(2, 2, figsize=(10, 9.4), facecolor=SFONDO)
    fig.subplots_adjust(left=.03, right=.97, top=.85, bottom=.11, hspace=.22, wspace=.06)
    for riga, (misura, colori) in enumerate((("azioni", AZZURRI), ("pericolo", ARANCI))):
        scala = LinearSegmentedColormap.from_list(misura, colori)
        massimo = max(v for nome in NOMI for v in dati[nome][misura].values())
        for colonna, nome in enumerate(NOMI):
            a = assi[riga, colonna]
            for zona, (x, y, l, h) in ZONE.items():
                v = dati[nome][misura][zona]
                colore = "white" if v / massimo > .55 else TESTO
                a.add_patch(Rectangle((x, y), l, h, fc=scala(v / massimo), ec=SFONDO, lw=2.5))
                cy = 107.5 if zona == "Area" else y + h / 2  # nell'area si lascia libero lo spazio dell'area piccola
                a.text(x + l / 2, cy + 1.3, f"{v:.0f}%", ha="center", va="center", fontsize=16, weight="bold", color=colore, zorder=5)
                a.text(x + l / 2, cy - 2.2, zona.replace("Fascia ", "Fascia\n"), ha="center", va="top", fontsize=9, color=colore, zorder=5)
            for x, y, l, h in LINEE:
                a.add_patch(Rectangle((x, y), l, h, fill=False, ec="#55544f", lw=1.1, zorder=3))
            a.set(xlim=(-1, 81), ylim=(59, 122.5), aspect="equal")
            a.axis("off")
            titolo = ("Dove tocca palla (% delle azioni con palla)" if misura == "azioni" else
                      f"Da dove nasce il pericolo (% di xG + xA; {dati[nome]['ogni90']:.2f} ogni 90 minuti)".replace("0.", "0,"))
            a.text(40, 123.4, titolo, ha="center", fontsize=10, color=GRIGIO)
            if riga == 0:
                a.set_title(nome + "\n", fontsize=13, weight="bold", color=TESTO)
    fig.suptitle("Dove toccano palla e dove diventano pericolosi", fontsize=15, weight="bold", color=TESTO, y=.965)
    fig.text(.03, .025, "Attacco verso l'alto, metà campo offensiva, stagione 2015/16. Azioni senza calci piazzati.\n"
             "xG: probabilità di gol dei propri tiri, rigori esclusi. xA: xG dei tiri nati dai propri passaggi, piazzati esclusi.",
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
        dati = leggi(client.get_default_database())
    disegna(dati, QUI / "figura_op10.png")
    for nome, d in dati.items():
        print(nome, {z: f"{d['azioni'][z]:.1f}% / {d['pericolo'][z]:.1f}%" for z in ZONE}, f"{d['ogni90']:.2f} ogni 90 minuti")
    print("Salvato homework2/figure/figura_op10.png")


if __name__ == "__main__":
    main()
