#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stimm-Effekte auf den Pads (Klang-Kern): Radio, Rückwärts, Tief, Hoch, Stotter, Einfrieren, Chor, Wortsalat.
Ein echter Satz wird mit jedem Effekt gespielt; geprüft wird, ob der Effekt das tut, was er soll – und nie Unsinn ausgibt."""
import os
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-stimmfx-")
os.environ.setdefault("TM_DATEN", TMP)
os.environ["TM_TON_SHM"] = os.path.join(TMP, "zustand")

import numpy as np  # noqa: E402

import klang  # noqa: E402
import maschine  # noqa: E402
import modell  # noqa: E402

R, BL = 48000, 256
fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


satz = (klang.wav_lesen(klang.frei_pfad("pad Lesung Heraklit Sun Is New"), R) * 0.3).astype(np.float32)
NAMEN = ["aus", "Radio", "Rückwärts", "Tief", "Hoch", "Stotter", "Einfrieren", "Chor", "Wortsalat"]


def spielen(art, st=0.5, sek=None, laufen=False):
    k = maschine.Kern(R)
    L, g = k.lib, modell.GI
    for key, v in (("vol", 1.0), ("dly_mix", 0.0), ("rev_mix", 0.0), ("bpm", 120.0)):
        L.tm_set_g(g[key], v)
    k.sample_setzen(klang.FREI_AB, np.concatenate([satz, np.zeros(1, np.float32)]))
    k.befehl(L.tm_pad_fx, art, st)
    if laufen:
        k.befehl(L.tm_play, 1)
    k.befehl(L.tm_pad, klang.FREI_AB, 1.0, 1.0, 0)
    n = int((sek or len(satz) / R + 1.0) * R)
    aus = np.zeros(n, np.float32)
    nul = np.zeros(BL, np.float32)
    for i in range(0, n - BL + 1, BL):
        a, b = np.zeros(BL, np.float32), np.zeros(BL, np.float32)
        k.block(BL, nul, nul, a, b, [])
        aus[i:i + BL] = a
    return aus


def laenge(x, schw=0.01):
    an = np.nonzero(np.abs(x) > schw)[0]
    return (an[-1] - an[0]) / R if len(an) else 0.0


def band(x, lo, hi):
    f = np.abs(np.fft.rfft(x)) ** 2
    fr = np.fft.rfftfreq(len(x), 1 / R)
    return f[(fr >= lo) & (fr < hi)].sum() / (f.sum() + 1e-12)


roh = spielen(0)
L0 = laenge(roh)
pruef(L0 > 1.0, f"ohne Effekt: der Satz klingt ({L0:.2f} s)")
alle = {}
for art in range(1, 9):
    x = spielen(art, 0.6, sek=L0 * 2.4 + 1)
    alle[art] = x
    pruef(np.isfinite(x).all() and np.abs(x).max() < 4.0 and np.abs(x).max() > 0.05, f"{NAMEN[art]}: klingt, kein NaN, nicht übersteuert (Spitze {np.abs(x).max():.2f})")

pruef(band(alle[1], 0, 300) < band(roh, 0, 300) * 0.5, "Radio: die Tiefen sind weg")
pruef(np.abs(alle[1]).max() < np.abs(roh).max() * 1.8, f"Radio: nicht viel lauter als ohne ({np.abs(alle[1]).max():.2f} gegen {np.abs(roh).max():.2f})")
r = alle[2][:len(roh)]
korr_rueck = np.max(np.abs(np.correlate(r[::64], roh[::-1][::64], "full")))
korr_vor = np.max(np.abs(np.correlate(r[::64], roh[::64], "full")))
pruef(korr_rueck > korr_vor * 1.3, f"Rückwärts: spielt den Satz rückwärts ({korr_rueck:.1f} gegen {korr_vor:.1f})")
pruef(laenge(alle[3]) > L0 * 1.3, f"Tief: länger und tiefer ({laenge(alle[3]):.2f} s)")
pruef(laenge(alle[4]) < L0 * 0.8, f"Hoch: kürzer und höher ({laenge(alle[4]):.2f} s)")
pruef(laenge(alle[5]) > L0 + 0.2, f"Stotter: die Wiederholungen verlängern ({laenge(alle[5]):.2f} s)")
fz = spielen(6, 0.5, sek=L0 + 3)
pruef(np.sqrt(np.mean(fz[-R:] ** 2)) > 0.01, "Einfrieren: hält den Klang, auch lange nach dem Ende des Satzes")
n0 = int(L0 * R)
e_chor, e_roh = float(np.sqrt(np.mean(alle[7][:n0] ** 2))), float(np.sqrt(np.mean(roh[:n0] ** 2)))
pruef(e_chor > e_roh * 1.2, f"Chor: mehrere Stimmen, voller ({e_chor:.3f} gegen {e_roh:.3f})")
pruef(0.3 < laenge(alle[8]) < L0 * 2.0, f"Wortsalat: springt, hört aber von selbst auf ({laenge(alle[8]):.2f} s)")
st = spielen(8, 1.0, sek=L0 + 1, laufen=True)
pruef(np.isfinite(st).all(), "Wortsalat bei laufender Musik")

if fehler:
    print(f"Stimm-Effekte: {len(fehler)} Fehler")
    sys.exit(1)
print("Stimm-Effekte: alles in Ordnung")
