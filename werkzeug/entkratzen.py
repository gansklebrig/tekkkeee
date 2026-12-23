#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Abgeschnittene Kuppen in einer Aufnahme wieder rund machen (ab 1.100) – für einzelne Aufnahmen, die schon übersteuert ankamen.
Jede platte Stelle (drei und mehr Werte an der Grenze) wird aus ihren Nachbarn neu gezogen, der Anfang kommt in 1,5 ms.
  python3 werkzeug/entkratzen.py "bass E-Bass kurz 2"        (danach Pegel und Energie in samples/merkmale.json nachmessen)"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import klang  # noqa: E402

SR = 44100


def runden(x):
    from scipy.interpolate import CubicSpline
    x = np.asarray(x, dtype=np.float64)
    platt = np.abs(x) > 0.965 * np.abs(x).max()
    grenzen = np.flatnonzero(np.diff(np.r_[0, platt.astype(int), 0])).reshape(-1, 2)
    weg = np.zeros(len(x), bool)
    for a, b in grenzen:
        if b - a >= 3:
            weg[a:b] = True
    i = np.arange(len(x))
    y = x.copy()
    y[weg] = CubicSpline(i[~weg], x[~weg])(i[weg])
    y = np.clip(y, -2 * np.abs(x).max(), 2 * np.abs(x).max())
    n = int(0.0015 * SR)
    y[:n] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(n) / n)
    return y


if __name__ == "__main__":
    for name in sys.argv[1:]:
        pfad = klang.frei_pfad(name)
        klang.wav_schreiben(pfad, runden(klang.wav_lesen(pfad, SR)), SR)
        print("rund:", name)
