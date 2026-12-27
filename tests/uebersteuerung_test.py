#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Übersteuerungs-Prüfung (ab 1.100) – vom einzelnen Klang bis zum Ausgang:
  1. Klänge: kein Effekt- oder Psy-Klang mit platt abgeschnittenen Kuppen und harten Kanten (so klangen Dub-Sirene und
     Quetscher bis 1.99 – gemeldet als „kratzig“)
  2. Mischung: alle Stile, gerechnet mit −12 LUFS (Zynthian) und −10 LUFS (Handy, 2 dB lauter): Spitze zwischen den Werten
     unter −0,5 dBTP, und der Begrenzer hält nur einzelne Spitzen fest (95 % der Zeit unter 3 dB)
  3. der schlimmste Fall: Pads, Fill, Aufbau und Stotter gleichzeitig bei der lautesten Handy-Stufe"""
import os
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.dirname(HIER), "werkzeug"), os.path.dirname(HIER)]
os.environ.setdefault("TM_DATEN", tempfile.mkdtemp(prefix="tm-ueber-"))
import numpy as np  # noqa: E402
from scipy import signal  # noqa: E402

import generator  # noqa: E402
import klang  # noqa: E402
import lied_hoerprobe as LH  # noqa: E402
import mastering  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


def kanten(x):
    """Harte Kanten je Sekunde: Sprung über die halbe Spitze, und davor oder danach steht die Welle platt an ihrer Grenze."""
    s = np.abs(x).max() + 1e-9
    d = np.abs(np.diff(x)) / s
    platt = (np.abs(x[1:-1]) > 0.97 * s) & (d[:-1] < 0.0015) & (d[1:] < 0.0015)
    nah = np.convolve(platt, np.ones(41), "same") > 0
    return float(np.sum((d[1:] > 0.4) & nah)) / (len(x) / 48000)


print("1. Klänge")
schlimm = []
for n in klang.frei_liste():
    if n.startswith(("fx ", "psy ", "atmo ", "ton ", "taste ", "bass ")):
        k = kanten(klang.wav_lesen(klang.frei_pfad(n), 48000))
        if k > 20:
            schlimm.append(f"{n} ({k:.0f}/s)")
pruef(not schlimm, "keine abgeschnittenen Kuppen mit harten Kanten" + (": " + ", ".join(schlimm) if schlimm else ""))
t = np.arange(48000) / 48000
pruef(kanten(np.sign(np.sin(2 * np.pi * 900 * t))) > 20
      and kanten(np.sin(2 * np.pi * 60 * t)) == 0, "Gegenprobe: ein hartes Rechteck fällt auf, ein tiefer Sinus nicht")


def spitze(x):
    return 20 * np.log10(max(np.abs(signal.resample_poly(x[:, c], 4, 1)).max() for c in (0, 1)) + 1e-9)


def lauf(p, ziel, sek, m, dazu=None):
    alt = mastering.LAUT_WERT["auftritt"]
    mastering.LAUT_WERT["auftritt"] = ziel
    try:
        L = LH.Lauf(p, m=m)
    finally:
        mastering.LAUT_WERT["auftritt"] = alt
    a, b = np.zeros(LH.BLOCK, np.float32), np.zeros(LH.BLOCK, np.float32)
    x, gr = [], []
    for i in range(int(sek * LH.RATE / LH.BLOCK)):
        if dazu:
            dazu(L, i)
        z = L.schritt(a, b)
        x.append(np.stack([a, b], 1).copy())
        if i * LH.BLOCK > 8 * LH.RATE and i % 10 == 0:
            gr.append(abs(float(z[44])))
    return spitze(np.concatenate(x)), float(np.percentile(gr, 95)), max(gr)


print("2. Mischung")
m = LH.maschine_neu()
for ziel in (-12.0, -10.0):
    w = {s: lauf(dict(generator.erzeugen(s, saat=14), extras="voll"), ziel, 30, m) for s in generator.STIL_NAMEN}
    laut, druck = max(w, key=lambda s: w[s][0]), max(w, key=lambda s: w[s][1])
    pruef(all(v[0] < -0.5 for v in w.values()), f"{ziel:.0f} LUFS: alle {len(w)} Stile unter −0,5 dBTP (höchste Spitze {w[laut][0]:.2f} in {laut})")
    pruef(all(v[1] < 3.0 for v in w.values()), f"{ziel:.0f} LUFS: der Begrenzer greift nur bei Spitzen (95 % der Zeit unter {w[druck][1]:.1f} dB, am meisten in {druck})")

print("3. Alles auf einmal")
slots = [klang.frei_slot(n) for n in klang.frei_liste() if n.startswith("pad Lesung")][:8]


def wild(L, i):
    if i % 90 == 0 and i > 200:
        L.m.befehl({"c": "pad", "slot": slots[(i // 90) % 8], "gain": 1.0})
    if i % 400 == 300:
        for k in ("fill", "build", "stutter"):
            L.m.befehl({"c": "g", "k": k, "v": 1.0})
    if i % 400 == 0:
        for k in ("fill", "build", "stutter"):
            L.m.befehl({"c": "g", "k": k, "v": 0.0})


for s in ("Tekk", "Dark Psy", "Psycore"):
    sp, p95, mx = lauf(dict(generator.erzeugen(s, saat=3), extras="voll"), -8.0, 30, m, wild)
    pruef(sp < -0.3, f"{s}, −8 LUFS mit Pads, Fill, Aufbau und Stotter: Spitze {sp:.2f} dBTP (Begrenzer bis {mx:.1f} dB)")

print("\n" + (f"{len(fehler)} Fehler:\n  - " + "\n  - ".join(fehler) if fehler else "Alles in Ordnung."))
sys.exit(1 if fehler else 0)
