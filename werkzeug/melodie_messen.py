#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Melodie gegen Bass, Akkord und Groove messen (ohne Ton) – je Stil viele Würfe, Mittelwerte als Tabelle.

  python3 werkzeug/melodie_messen.py [Würfe je Stil] [Stil,Stil,…] [--json datei] [--vergleich datei]

Die Kennzahlen erklärt melodie.messen. Mit --json werden die Mittel gespeichert, mit --vergleich daneben gestellt (vorher → nachher)."""
import json
import os
import random
import statistics
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
os.environ.setdefault("TM_DATEN", tempfile.mkdtemp(prefix="tekk-melmess-"))

import generator as g  # noqa: E402
import melodie  # noqa: E402

SPALTEN = ("akkord_13", "akkord_betont", "begruendet", "reibung", "konsonanz", "groove", "kollision", "motiv", "hook", "treue", "schritte", "register", "schluss")


def stil_messen(stil, n, gemischt=True):
    werte = {k: [] for k in SPALTEN}
    for s in range(1, n + 1):
        art = "Klassisch"
        if gemischt:
            art = random.Random(f"art/{stil}/{s}").choices([a for a, _ in g.ART_GEWICHT], [w for _, w in g.ART_GEWICHT])[0]
        p = g.erzeugen(stil, saat=1000 + s * 7, art=art)
        m = melodie.messen(p)
        for k in SPALTEN:
            if m.get(k) is not None:
                werte[k].append(m[k])
    return {k: (statistics.mean(v) if v else None) for k, v in werte.items()}


def main():
    args, a_ = [], sys.argv[1:]
    while a_:
        x = a_.pop(0)
        if x.startswith("--"):
            a_ and a_.pop(0)
            continue
        args.append(x)
    n = int(args[0]) if args else 20
    stile = args[1].split(",") if len(args) > 1 else g.STIL_NAMEN
    ziel = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
    alt = json.load(open(sys.argv[sys.argv.index("--vergleich") + 1])) if "--vergleich" in sys.argv else {}
    erg = {}
    print("Stil".ljust(15) + "".join(k[:9].rjust(10) for k in SPALTEN))
    for stil in stile:
        erg[stil] = stil_messen(stil, n)
        zeile = stil.ljust(15)
        for k in SPALTEN:
            v = erg[stil][k]
            a = (alt.get(stil) or {}).get(k)
            if v is None:
                zeile += "–".rjust(10)
            elif a is not None:
                zeile += f"{a * 100:3.0f}→{v * 100:3.0f}".rjust(10)
            else:
                zeile += f"{v * 100:6.0f} %".rjust(10)
        print(zeile, flush=True)
    if ziel:
        with open(ziel, "w") as f:
            json.dump(erg, f, indent=1)


if __name__ == "__main__":
    main()
