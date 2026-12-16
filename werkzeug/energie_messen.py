#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ergänzt samples/merkmale.json um die Energie jedes Klangs (ab 1.39) – die anderen Messwerte bleiben unberührt:

  e    Energie des ganzen Klangs in dB (10·log10 der Summe der Quadrate, auf eine Sekunde bezogen)
  et   Energie unter 150 Hz in dB (wie viel Tiefbass der Klang in die Mischung trägt)
  ew   Pegel des Klangs, WENN er klingt, in dBFS: Σx⁴ / Σx² (Leistung, gewichtet mit der Leistung – Stille und Ausklang zählen
       kaum). Denselben Wert misst der Kern je Spur (tm_spur_aktiv) – so lässt sich der Pegel einer Spur vorhersagen.
  ea   derselbe Pegel, aber nur über die ersten 0,3 Sekunden (ab 1.54): so laut ist der Klang, wenn nur ein kurzer Ton davon
       gespielt wird. Ein gestrichenes Cello schwingt langsam ein und liegt dort 8–17 dB unter „ew“, ein E-Piano 2–3 dB darüber.
       Wer kurze Töne pegelt (die zweite Stimme, zweit.py), muss mit „ea“ rechnen – sonst streut der Pegel um 20 dB.

Danach pegelt der Würfel Kicks und Bässe nicht nur nach der gehörten Lautheit des Anschlags („laut“), sondern auch nach dem,
was sie unten an Energie mitbringen: eine lange 808 oder eine verzerrte Kick mit viel Sub wurde sonst so laut gepegelt, dass sie
90 % der Mischung war und das Mastering alles andere um 15 dB herunterzog (werkzeug/abgleich.py: „nur Wumms, darüber dünn“).

  python3 werkzeug/energie_messen.py"""
import json
import os
import sys
import tempfile

import numpy as np

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HIER)
import klang  # noqa: E402

SR = 48000


ANFANG = 0.3                                            # so lang ist „der Anfang“ eines Klangs (Sekunden)


def energie(x):
    x = np.asarray(x, np.float64)
    e = float((x * x).sum() / SR)
    S = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    S[f >= 150] = 0
    t = np.fft.irfft(S, len(x))
    et = float((t * t).sum() / SR)
    q = x * x
    ew = float((q * q).sum() / (q.sum() + 1e-20))
    qa = q[:int(ANFANG * SR)]
    ea = float((qa * qa).sum() / (qa.sum() + 1e-20)) if qa.sum() > 0 else ew
    return (round(10 * np.log10(e + 1e-12), 1), round(10 * np.log10(et + 1e-12), 1), round(10 * np.log10(ew + 1e-12), 1),
            round(10 * np.log10(ea + 1e-12), 1))


if __name__ == "__main__":
    pf = os.path.join(HIER, "samples", "merkmale.json")
    with open(pf, encoding="utf-8") as f:
        m = json.load(f)
    tmp = tempfile.mkdtemp()
    klang.werk_bauen(tmp, SR)
    n = 0
    for kennung, pfad in [(k, klang.pfad(tmp, i)) for i, k in enumerate(klang.NAMEN)] + [("frei/" + k, klang.frei_pfad(k)) for k in klang.frei_liste()]:
        if kennung in m:
            m[kennung]["e"], m[kennung]["et"], m[kennung]["ew"], m[kennung]["ea"] = energie(klang.wav_lesen(pfad, SR)[:-1])
            n += 1
    with open(pf, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=0, sort_keys=True, allow_nan=False)
    print(n, "Klänge ergänzt")
