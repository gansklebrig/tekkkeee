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


# ---------- 1.08: Testsignal 445 Hz → 440 Hz (A-Leiter), Autotune im Kern ----------
l, _ = lauf(1.0, 445.0, skala=moll)
f_445 = tonhoehe(l[RATE:])
pruef(abs(f_445 - a4) < 2, f"Testsignal 445 Hz in A-Moll, Autotune hart → {f_445:.1f} Hz (≈ 440)")

# ---------- 1.08: Mikro-Gain vor allem anderen ----------
print("Mikro-Gain")
import tekk  # noqa: E402
pruef(tekk.gain_faktor(0) == 1.0 and abs(tekk.gain_faktor(6) - 1.99526) < 1e-4 and abs(tekk.gain_faktor(30) - 31.62278) < 1e-3
      and abs(tekk.gain_faktor(-12) - 0.25119) < 1e-4, "dB → Faktor: 0 dB = 1, +6 dB ≈ 2, +30 dB ≈ 31,6, −12 dB ≈ 0,25")
pruef(tekk.gain_db(99) == 30 and tekk.gain_db(-40) == -12 and tekk.gain_db("x") == 0 and tekk.gain_db(None) == 0 and tekk.gain_db(4.6) == 5,
      "Grenzen −12 … +30 dB, Unsinn → 0 dB")
pruef(tekk.pegel_db(1.0) == 0.0 and abs(tekk.pegel_db(0.5) + 6.02) < 0.01 and tekk.pegel_db(0) == -60.0, "Pegel-Anzeige in dBFS")


def gain_lauf(db, amp, tune=0.0, sek=0.5):
    k = maschine.Kern(RATE)
    L = k.lib
    g = modell.GI
    for key, v in (("in_gain", 1.0), ("in_mon", 1.0), ("in_dly", 0.0), ("in_rev", 0.0), ("vol", 1.0), ("in_tune", tune), ("rev_mix", 0.0), ("dly_mix", 0.0)):
        L.tm_set_g(g[key], v)
    L.tm_set_g(g["in_vor"], tekk.gain_faktor(db))
    n = int(sek * RATE)
    x = (amp * np.sin(2 * np.pi * 220 * np.arange(n) / RATE)).astype(np.float32)
    aus = np.zeros(n, np.float32)
    spitze_vor = 0.0
    for i in range(0, n - BLOCK + 1, BLOCK):
        bl, br = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)
        k.block(BLOCK, x[i:i + BLOCK], x[i:i + BLOCK], bl, br, [])
        aus[i:i + BLOCK] = bl
        spitze_vor = max(spitze_vor, float(k.zustand()[41]))
    return aus, spitze_vor


a0, v0 = gain_lauf(0, 0.05)
a6, v6 = gain_lauf(6, 0.05)
r0, r6 = float(np.abs(a0[RATE // 4:]).max()), float(np.abs(a6[RATE // 4:]).max())
pruef(r0 > 1e-3 and 1.85 < r6 / r0 < 2.15, f"+6 dB verdoppelt den Eingang ({r0:.4f} → {r6:.4f})")
pruef(abs(v0 - 0.05) < 0.005 and abs(v6 - 0.0998) < 0.006, f"Pegel-Anzeige zeigt den Eingang nach dem Gain ({v0:.3f} / {v6:.3f})")
a30, v30 = gain_lauf(30, 0.3)
pruef(np.isfinite(a30).all() and v30 > 5, f"+30 dB auf lautem Eingang: Anzeige meldet Übersteuerung (Spitze {v30:.1f})")
_, v_still = gain_lauf(30, 0.0)
pruef(v_still == 0.0, "Stille bleibt still (kein Rauschen dazugerechnet)")
k_ = maschine.Kern(RATE)
k_.lib.tm_set_g(modell.GI["in_vor"], tekk.gain_faktor(30))
k_.lib.tm_set_g(modell.GI["in_gain"], 0.0)
bl, br = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)
x_ = np.full(BLOCK, 0.5, np.float32)
k_.block(BLOCK, x_, x_, bl, br, [])
pruef(k_.zustand()[41] > 10 and np.abs(bl).max() < 1e-6, "Pegel-Anzeige geht auch bei zugedrehtem Eingang – ohne dass etwas zu hören ist")
# weiche Grenze im Kern: auch bei +30 dB nie über 1,0 vor dem Eingangs-Pegel (hier „Eingang“ = 1, nur Monitor)
a_w, _ = gain_lauf(30, 0.5, sek=0.3)
pruef(float(np.abs(a_w).max()) <= 1.02, f"weiche Grenze: +30 dB auf 0,5 bleibt unter 1,0 ({np.abs(a_w).max():.3f})")
l, _ = lauf(1.0, 445.0, skala=moll)
pruef(np.isfinite(l).all(), "Autotune und Gain zusammen: kein NaN")

if fehler:
    print(f"Stimme-Test: {len(fehler)} Fehler")
    sys.exit(1)
print("Stimme-Test: alles in Ordnung")
