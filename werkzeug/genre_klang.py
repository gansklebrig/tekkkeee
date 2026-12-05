#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bass-Fülle je Stil, gerechnet am echten Klang-Kern (ohne Soundkarte): je Stil ein paar Würfe, das Muster „Voll“ acht Viertel lang.
  Sub      Anteil der Summe zwischen 40 und 120 Hz (trägt der Track unten?)
  Obertöne Anteil des Basses allein zwischen 120 Hz und 2 kHz (hört man ihn auf kleinen Boxen?)
  Bass     Pegel des Basses allein gegen die Summe (dB)
  python3 werkzeug/genre_klang.py [würfe je Stil] [Stil,Stil,…]"""
import os
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-klang-")
os.environ.setdefault("TM_DATEN", TMP)
os.environ.update(TM_TON_SHM=TMP + "/zustand", TM_UI_SOCK=TMP + "/ui", TM_TON_SOCK=TMP + "/ton")

import numpy as np  # noqa: E402

import generator  # noqa: E402
import klang  # noqa: E402
import maschine  # noqa: E402
import modell as M  # noqa: E402

RATE, BLOCK = 48000, 256
VORRAT = {}


def maschine_neu():
    m = maschine.Maschine()
    m.rate, m.block = RATE, BLOCK
    m.kern = maschine.Kern(RATE)
    if not VORRAT:
        klang.werk_bauen(maschine.DATEN, RATE)
        for i in range(len(klang.NAMEN)):
            VORRAT[i] = klang.wav_lesen(klang.pfad(maschine.DATEN, i), RATE)
        for name in klang.frei_liste():
            VORRAT[klang.frei_slot(name)] = klang.wav_lesen(klang.frei_pfad(name), RATE)
    for s, d in VORRAT.items():
        m.kern.sample_setzen(s, d)
    return m


def rechnen(p, solo=None, muster=2):
    m = maschine_neu()
    for b in M.befehle(p):
        m.befehl(b)
    for t in range(M.NT):
        m.befehl({"c": "p", "t": t, "k": M.PI["mute"], "v": 0.0 if (solo is None or t == solo) else 1.0})
    m.befehl({"c": "muster", "m": muster})
    a, b_ = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)
    for _ in range(80):
        m.kern.block(BLOCK, None, None, a, b_, [])
    m.befehl({"c": "play", "an": 1})
    n = int(60.0 / p["g"]["bpm"] * 8 * RATE / BLOCK)
    x = np.zeros(n * BLOCK)
    for i in range(n):
        m.kern.block(BLOCK, None, None, a, b_, [])
        m._auto(m.kern.zustand())
        x[i * BLOCK:(i + 1) * BLOCK] = (a + b_) / 2
    return x


def band(x, lo, hi):
    S = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    return float(S[(f >= lo) & (f < hi)].sum() / (S.sum() + 1e-12))


def messen(stil, saaten):
    sub, ober, pegel = [], [], []
    for s in saaten:
        p = generator.erzeugen(stil, saat=s)
        ges, bass = rechnen(p), rechnen(p, 4)
        sub.append(band(ges, 40, 120))
        ober.append(band(bass, 120, 2000))
        pegel.append(10 * np.log10((bass ** 2).mean() / max(1e-12, (ges ** 2).mean())))
    return float(np.mean(sub)), float(np.mean(ober)), float(np.mean(pegel))


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    stile = sys.argv[2].split(",") if len(sys.argv) > 2 else generator.STIL_NAMEN
    print(f"{'Stil':16s} {'Sub 40–120':>10s} {'Obertöne':>9s} {'Bass/Summe':>10s}")
    for stil in stile:
        a, b, c = messen(stil, range(1, n + 1))
        print(f"{stil:16s} {a:10.0%} {b:9.1%} {c:8.1f} dB", flush=True)
