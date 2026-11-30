#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dritte Ladung freier Klänge: alte Trommel-Maschinen (gemeinfrei) – LinnDrum LM-2, Roland CR-78, Roland TR-505 und
Maestro Rhythm King MRK-2. Sie geben Synthwave und Darkwave den Klang der Achtziger und Hip-Hop die Maschinen der
Anfangszeit.

Quelle: https://github.com/oramics/sampled, Ordner DM/<Maschine>/samples – laut README der jeweiligen Maschine
„license: Public Domain“.

  python3 werkzeug/maschinen_bauen.py <ordner-mit-oramics-sampled>     (git clone --filter=blob:none --no-checkout)
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frei_bauen as FB  # noqa: E402

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIEL = os.path.join(HIER, "samples", "frei")
KOPF = "\n## Alte Trommel-Maschinen (gemeinfrei)"
FB.MAX.update(hat=1.6)

# Maschine → (Kurzname, {Datei: (Gruppe, Name)})
PLAN = {
    "LM-2": ("Linn", {
        "kick.wav": ("kick", "Linn 1"), "kick-alt.wav": ("kick", "Linn 2"),
        "snare-h.wav": ("snare", "Linn hoch"), "snare-m.wav": ("snare", "Linn"), "snare-l.wav": ("snare", "Linn tief"),
        "clap.wav": ("snare", "Linn Clap"), "stick-h.wav": ("snare", "Linn Rim hoch"), "stick-m.wav": ("snare", "Linn Rim"),
        "stick-l.wav": ("snare", "Linn Rim tief"),
        "hihat-closed.wav": ("hat", "Linn zu"), "hihat-closed-short.wav": ("hat", "Linn zu kurz"), "hihat-closed-long.wav": ("hat", "Linn zu lang"),
        "hihat-open.wav": ("hat", "Linn offen"), "ride.wav": ("hat", "Linn Ride"), "crash.wav": ("fx", "Linn Crash"),
        "cabasa.wav": ("hat", "Linn Cabasa"), "tamb.wav": ("hat", "Linn Tamburin"),
        "conga-hh.wav": ("perc", "Linn Conga sehr hoch"), "conga-h.wav": ("perc", "Linn Conga hoch"), "conga-m.wav": ("perc", "Linn Conga"),
        "conga-l.wav": ("perc", "Linn Conga tief"), "conga-ll.wav": ("perc", "Linn Conga sehr tief"), "cowb.wav": ("perc", "Linn Kuhglocke"),
        "tom-hh.wav": ("perc", "Linn Tom sehr hoch"), "tom-h.wav": ("perc", "Linn Tom hoch"), "tom-m.wav": ("perc", "Linn Tom"),
        "tom-l.wav": ("perc", "Linn Tom tief"), "tom-ll.wav": ("perc", "Linn Tom sehr tief")}),
    "CR-78": ("CR78", {
        "kick.wav": ("kick", "CR78 1"), "kick-accent.wav": ("kick", "CR78 2"), "snare.wav": ("snare", "CR78"), "snare-accent.wav": ("snare", "CR78 hart"),
        "rim.wav": ("snare", "CR78 Rim"), "hihat.wav": ("hat", "CR78 zu"), "hihat-accent.wav": ("hat", "CR78 zu hart"), "hihat-metal.wav": ("hat", "CR78 Metall"),
        "cymbal.wav": ("hat", "CR78 Becken"), "tamb-short.wav": ("hat", "CR78 Tamburin"), "tamb-long.wav": ("hat", "CR78 Tamburin lang"),
        "guiro-short.wav": ("perc", "CR78 Guiro"), "guiro-long.wav": ("perc", "CR78 Guiro lang"), "bongo-h.wav": ("perc", "CR78 Bongo hoch"),
        "bongo-l.wav": ("perc", "CR78 Bongo tief"), "conga-l.wav": ("perc", "CR78 Conga"), "cowbell.wav": ("perc", "CR78 Kuhglocke")}),
    "TR-505": ("505", {
        "tr505-kick.wav": ("kick", "505"), "tr505-snare.wav": ("snare", "505"), "tr505-clap.wav": ("snare", "505 Clap"), "tr505-rim.wav": ("snare", "505 Rim"),
        "tr505-hihat-closed.wav": ("hat", "505 zu"), "tr505-hihat-open.wav": ("hat", "505 offen"), "tr505-ride.wav": ("hat", "505 Ride"),
        "tr505-crash.wav": ("fx", "505 Crash"), "tr505-conga-h.wav": ("perc", "505 Conga hoch"), "tr505-conga-l.wav": ("perc", "505 Conga tief"),
        "tr505-cowb-h.wav": ("perc", "505 Kuhglocke hoch"), "tr505-cowb-l.wav": ("perc", "505 Kuhglocke tief"), "tr505-timbal.wav": ("perc", "505 Timbal"),
        "tr505-tom-h.wav": ("perc", "505 Tom hoch"), "tr505-tom-m.wav": ("perc", "505 Tom"), "tr505-tom-l.wav": ("perc", "505 Tom tief")}),
    "MRK-2": ("Rhythm King", {
        "kick.wav": ("kick", "Rhythm King"), "snare.wav": ("snare", "Rhythm King"), "hihat-closed.wav": ("hat", "Rhythm King zu"),
        "hihat-open.wav": ("hat", "Rhythm King offen"), "cymball-short.wav": ("hat", "Rhythm King Becken"), "cymball-long.wav": ("fx", "Rhythm King Becken lang"),
        "block.wav": ("perc", "Rhythm King Holz"), "bongo.wav": ("perc", "Rhythm King Bongo"), "clave.wav": ("perc", "Rhythm King Claves"),
        "tom.wav": ("perc", "Rhythm King Tom")}),
}
NAMEN_MASCHINE = {"LM-2": "LinnDrum LM-2", "CR-78": "Roland CompuRhythm CR-78", "TR-505": "Roland TR-505", "MRK-2": "Maestro Rhythm King MRK-2"}


def main(quelle):
    pfade = [f"DM/{m}/samples/{d}" for m, (_, dat) in PLAN.items() for d in dat]
    subprocess.run(["git", "-C", quelle, "checkout", "HEAD", "--"] + pfade, check=True)
    zeilen = []
    for m, (_, dat) in PLAN.items():
        for datei, (g, name) in dat.items():
            x = FB.lesen(os.path.join(quelle, "DM", m, "samples", datei))
            voll = f"{g} {name}"
            if FB.schreiben(ZIEL, voll, x / max(1e-6, abs(x).max()) * 0.9, g):
                zeilen.append(f"| {voll} | {NAMEN_MASCHINE[m]} | `{datei}` |")
    liz = os.path.join(ZIEL, "LIZENZ.md")
    text = open(liz, encoding="utf-8").read().split(KOPF)[0].rstrip("\n")
    text += (KOPF + "\n\nhttps://github.com/oramics/sampled, Ordner `DM/…/samples` – laut der Beschreibung jeder Maschine "
             "„license: Public Domain“ (Quellen: boxedear.com, machines.hyperreal.org, progsounds.com, submodern.com).\n\n"
             "| Klang | Maschine | Datei |\n|---|---|---|\n" + "\n".join(zeilen) + "\n")
    open(liz, "w", encoding="utf-8").write(text)
    print(len(zeilen), "Klänge geschrieben")


if __name__ == "__main__":
    main(sys.argv[1])
