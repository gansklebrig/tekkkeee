#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Misst, wie gut sich die Stile unterscheiden (ohne Ton): würfelt je Stil N Tracks, berechnet die Merkmale (genres.py),
lernt mit der einen Hälfte die Schwerpunkte und erkennt die andere Hälfte. Gibt Trefferquote, Verwechslungen und die
ähnlichsten Stil-Paare aus.

  python3 werkzeug/genre_messen.py [N] [--klassisch]
"""
import collections
import os
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
os.environ.setdefault("TM_DATEN", tempfile.mkdtemp(prefix="tekk-genre-"))

import generator  # noqa: E402
import genres  # noqa: E402


def messen(n=20, arten=generator.ART_GEWICHT, ausgabe=True):
    lern, pruef = [], []
    merk = {}
    for stil in generator.STIL_NAMEN:
        for i, p in enumerate(genres.wuerfe(stil, range(1, 2 * n + 1), arten)):
            f = genres.merkmale(p)
            merk.setdefault(stil, []).append(f)
            (lern if i % 2 == 0 else pruef).append((stil, genres.vektor(f)))
    modell_ = genres.schwerpunkte(lern)
    verwechselt = collections.Counter()
    treffer = collections.Counter()
    for stil, v in pruef:
        e = genres.erkennen(v, modell_)
        treffer[stil] += e == stil
        if e != stil:
            verwechselt[(stil, e)] += 1
    gesamt = sum(treffer.values()) / float(len(pruef))
    if ausgabe:
        print(f"Trefferquote: {gesamt:.1%} ({sum(treffer.values())} von {len(pruef)})")
        for stil in generator.STIL_NAMEN:
            print(f"  {stil:15s} {treffer[stil]:3d}/{n}")
        print("Verwechslungen (echt → erkannt):")
        for (a, b), k in verwechselt.most_common(20):
            print(f"  {a} → {b}: {k}")
        print("Die ähnlichsten Paare (Abstand der Schwerpunkte):")
        for d, a, b in genres.abstaende(modell_)[:12]:
            print(f"  {d:5.2f}  {a} – {b}")
        print("Pflicht und Verbote:")
        for stil in generator.STIL_NAMEN:
            if stil not in genres.PROFILE:
                continue
            fehl = collections.Counter()
            verb = collections.Counter()
            for f in merk[stil]:
                a_, b_ = genres.pruefen(stil, f)
                fehl.update(a_)
                verb.update(b_)
            print(f"  {stil}: " + ("; ".join(f"Pflicht „{t}“ {k}×" for t, k in fehl.items()) + " " + "; ".join(f"Verbot „{t}“ {k}×" for t, k in verb.items())
                                   if fehl or verb else "alles erfüllt"))
    return gesamt, verwechselt, modell_, merk


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 20
    messen(n, None if "--klassisch" in sys.argv else generator.ART_GEWICHT)
