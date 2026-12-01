#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stimme stimmen (Eingang mit Tonhöhenkorrektur): ein leicht verstimmter Ton am Eingang landet auf dem Ton der Tonleiter,
abgeschaltet bleibt er, wie er ist, und Rauschen/Stille richten keinen Schaden an (kein NaN, keine Übersteuerung)."""
import os
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-stimme-")
os.environ.setdefault("TM_DATEN", TMP)
os.environ["TM_TON_SHM"] = os.path.join(TMP, "zustand")

import numpy as np  # noqa: E402

import maschine  # noqa: E402
import modell  # noqa: E402

RATE, BLOCK = 48000, 256
fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


def tonhoehe(x):
    """grob, über die Nulldurchgänge – reicht für einen reinen Ton"""
    s = np.signbit(x)
    n = np.count_nonzero(s[1:] != s[:-1])
    return n / 2 / (len(x) / RATE)


def lauf(tune, f, sek=2.0, rauschen=False, skala=None):
    k = maschine.Kern(RATE)
    L = k.lib
    g = modell.GI
    L.tm_set_g(g["in_gain"], 1.0)
    L.tm_set_g(g["in_mon"], 1.0)
    L.tm_set_g(g["in_dly"], 0.0)
    L.tm_set_g(g["in_rev"], 0.0)
    L.tm_set_g(g["vol"], 1.0)
    L.tm_set_g(g["root"], 33.0)                                  # A
    L.tm_set_g(g["scale"], float(skala if skala is not None else 0))
    L.tm_set_g(g["in_tune"], tune)
    n = int(sek * RATE)
    t = np.arange(n) / RATE
    x = (np.random.default_rng(3).standard_normal(n) * 0.3 if rauschen else 0.4 * np.sin(2 * np.pi * f * t)).astype(np.float32)
    aus_l, aus_r = np.zeros(n, np.float32), np.zeros(n, np.float32)
    for i in range(0, n - BLOCK + 1, BLOCK):
        bl, br = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)
        k.block(BLOCK, x[i:i + BLOCK], x[i:i + BLOCK], bl, br, [])
        aus_l[i:i + BLOCK], aus_r[i:i + BLOCK] = bl, br
    return aus_l, aus_r


a4 = 440.0
schief = a4 * 2 ** (0.4 / 12)                                     # 40 Cent zu hoch
l, _ = lauf(0.0, schief)
f_aus = tonhoehe(l[RATE:])
pruef(abs(f_aus - schief) < 2, f"ohne Stimmen bleibt der Ton, wie er ist ({f_aus:.1f} Hz)")
l, _ = lauf(1.0, schief)
f_an = tonhoehe(l[RATE:])
pruef(abs(f_an - a4) < 3, f"voll gestimmt: 40 Cent zu hoch → auf A 440 ({f_an:.1f} Hz)")
l, _ = lauf(0.5, schief)
f_halb = tonhoehe(l[RATE:])
pruef(a4 + 1 < f_halb < schief - 1, f"halb gestimmt: dazwischen ({f_halb:.1f} Hz)")
d3 = 146.83                                                      # Männerstimme: D, 35 Cent zu hoch → D
l, _ = lauf(1.0, d3 * 2 ** (0.35 / 12))
f_d = tonhoehe(l[RATE:])
pruef(abs(f_d - d3) < 1.5, f"tiefe Stimme: 35 Cent zu hoch → D 146,8 ({f_d:.1f} Hz)")
# Tonleiter: A-Moll ohne Gis – ein Ton knapp unter A rückt hinauf auf A, nicht auf Gis
moll = sum(1 << s for s in modell.SKALEN["Moll"])
tief = a4 * 2 ** (-0.45 / 12)
l, _ = lauf(1.0, tief, skala=moll)
f_sk = tonhoehe(l[RATE:])
pruef(abs(f_sk - a4) < 3, f"knapp unter A in A-Moll → A ({f_sk:.1f} Hz)")
l, r = lauf(1.0, 0, rauschen=True)
pruef(np.isfinite(l).all() and np.abs(l).max() < 1.5, f"Rauschen: kein NaN, keine Übersteuerung (Spitze {np.abs(l).max():.2f})")
pruef(np.allclose(l, r), "gestimmte Stimme liegt auf beiden Seiten gleich")

if fehler:
    print(f"Stimme-Test: {len(fehler)} Fehler")
    sys.exit(1)
print("Stimme-Test: alles in Ordnung")
