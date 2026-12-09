#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bringt alle Pad-Klänge (samples/frei/pad …) auf dieselbe gefühlte Lautheit – schon in der Datei, nicht erst am Pad-Regler:
so klingen sie auch im Klang-Regal, in der App und beim Vorhören gleich laut.

Lautheit wie in lautheit_messen.py (BS.1770: K-Filter, 400-ms-Blöcke, Pausen zählen nicht). Ziel −20 LUFS; Spitzen, die dabei über
−0,5 dBFS kämen, fängt ein weicher Begrenzer (5 ms Anlauf, 80 ms Erholung) ab – ohne Knacks.

  python3 werkzeug/pads_angleichen.py      (nach kerne_schneiden.py; danach klang_messen.py und lautheit_messen.py)
  python3 werkzeug/pads_angleichen.py --rausch      nur die Pads aus werkzeug/rausch.json (die anderen Dateien bleiben unberührt)
"""
import os
import sys
import wave

import numpy as np
from scipy.ndimage import minimum_filter1d, uniform_filter1d

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import klang  # noqa: E402
from lautheit_messen import lufs  # noqa: E402

ZIEL_LUFS = -20.0
DECKE = 10 ** (-0.5 / 20)


def begrenzen(x, sr):
    g = np.minimum(1.0, DECKE / np.maximum(np.abs(x), 1e-9))
    g = minimum_filter1d(g, int(0.005 * sr) * 2 + 1)                    # vorausschauend: 5 ms vor der Spitze anfangen
    g = uniform_filter1d(g, int(0.005 * sr))                            # weich hinein …
    erholt = np.empty_like(g)                                           # … und langsam zurück (80 ms)
    a = 1.0 - np.exp(-1.0 / (0.08 * sr))
    v = 1.0
    for i, z in enumerate(g):
        v = z if z < v else v + (z - v) * a
        erholt[i] = v
    return x * erholt


def schreiben(pfad, x, sr):
    """ohne Spitzen-Angleich (klang.wav_schreiben zöge jeden Klang auf volle Aussteuerung)"""
    d = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(pfad + ".neu", "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(d.tobytes())
    os.replace(pfad + ".neu", pfad)


def main(nur=None):
    ordner = klang.FREI_ORDNER
    n = 0
    for f in sorted(os.listdir(ordner)):
        if not (f.startswith("pad ") and f.endswith(".wav")):
            continue
        if nur is not None and f[:-4] not in nur:
            continue
        pfad = os.path.join(ordner, f)
        with wave.open(pfad) as w:
            sr = w.getframerate()
        x = klang.wav_lesen(pfad, sr)
        l48 = lufs(klang.wav_lesen(pfad, 48000))
        if l48 <= -69:
            continue
        y = x * 10 ** ((ZIEL_LUFS - l48) / 20)
        if np.abs(y).max() > DECKE:
            y = begrenzen(y, sr)
        schreiben(pfad, y, sr)
        n += 1
    print(n, "Pad-Klänge auf", ZIEL_LUFS, "LUFS gebracht")


if __name__ == "__main__":
    if "--rausch" in sys.argv:
        import rausch_bauen
        main(set(rausch_bauen.namen()))
    else:
        main()
