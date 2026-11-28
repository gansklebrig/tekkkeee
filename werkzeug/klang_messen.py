#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Misst jeden Klang aus und schreibt samples/merkmale.json – danach wählt und stimmt der Würfel.

  ton     Tonhöhe als MIDI-Zahl mit Nachkomma (69 = A 440 Hz) – oder null, wenn der Klang keinen klaren Ton hat
  sicher  wie eindeutig der Ton ist (0–1)
  laut    Lautheit in dB (lauteste 50 ms, Höhen stärker gewichtet – so empfindet es das Ohr)
  hell    Schwerpunkt des Spektrums in Hz
  lang    wirksame Länge in Sekunden (bis der Klang 30 dB unter seiner Spitze bleibt)
  flach   0 = einzelner Pfeifton … 1 = reines Rauschen

  python3 werkzeug/klang_messen.py       (nach frei_bauen.py und psy_bauen.py)
"""
import json
import os
import sys
import tempfile

import numpy as np
import warnings
warnings.simplefilter('ignore', RuntimeWarning)   # leere Fenster/Stille: Ergebnis wird ohnehin als „kein Ton“ gewertet

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import klang  # noqa: E402

SR = 48000


def tonhoehe(x):
    """Grundton über Autokorrelation, in drei Fenstern nach dem Anschlag; → (midi, sicherheit)"""
    funde = []
    n = 4096 * 2
    for start in (int(0.02 * SR), int(0.06 * SR), int(0.12 * SR)):
        if start + n > len(x):
            teil = x[max(0, len(x) - n):]
        else:
            teil = x[start:start + n]
        if len(teil) < 2048 or np.abs(teil).max() < 0.02 * (np.abs(x).max() + 1e-9):
            continue
        teil = (teil - teil.mean()) * np.hanning(len(teil))
        spek = np.fft.rfft(teil, 2 * len(teil))
        ak = np.fft.irfft(np.abs(spek) ** 2)[:len(teil)]
        if ak[0] <= 0:
            continue
        ak = ak / ak[0]
        lo, hi = int(SR / 1800), min(len(ak) - 2, int(SR / 28))
        # erst nach dem ersten Tal suchen
        tal = lo + int(np.argmax(ak[lo:hi] < 0.3)) if np.any(ak[lo:hi] < 0.3) else lo
        if tal >= hi - 2:
            continue
        i = tal + int(np.argmax(ak[tal:hi]))
        gut = float(ak[i])
        # kleinste Verzögerung nehmen, die fast so gut ist (gegen Oktavfehler nach unten)
        for teiler in (4, 3, 2):
            j = int(round(i / teiler))
            if j > tal and ak[j] > 0.9 * gut:
                i, gut = j, float(ak[j])
                break
        if 1 <= i < len(ak) - 1:
            a, b, c = ak[i - 1], ak[i], ak[i + 1]
            d = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
            f = SR / (i + d)
            funde.append((69 + 12 * np.log2(f / 440.0), gut))
    if not funde:
        return None, 0.0
    funde.sort(key=lambda t: -t[1])
    midi, gut = funde[0]
    nah = [m for m, g in funde if abs(m - midi) < 0.7]
    return float(np.median(nah)), float(gut * (0.6 + 0.4 * len(nah) / len(funde)))


def messen(x):
    x = np.asarray(x, dtype=np.float64)
    spitze = np.abs(x).max() + 1e-9
    huell = np.abs(x)
    ueber = np.nonzero(huell > spitze * 10 ** (-30 / 20))[0]
    lang = (ueber[-1] + 1) / SR if len(ueber) else 0.0
    spek = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    f = np.fft.rfftfreq(len(x), 1 / SR)
    kraft = spek ** 2
    hell = float((f * kraft).sum() / (kraft.sum() + 1e-12))
    band = kraft[(f > 100) & (f < 16000)] + 1e-12
    flach = float(np.exp(np.mean(np.log(band))) / np.mean(band))
    # Lautheit: lauteste 50 ms, grob gehörrichtig gewichtet (Bässe leiser, 2–5 kHz lauter)
    gew = np.sqrt((f ** 2 / (f ** 2 + 150.0 ** 2)) * (1 + 2.0 * np.exp(-((np.log2((f + 1) / 3200.0)) ** 2) / 1.2)))
    gewichtet = np.fft.irfft(np.fft.rfft(x) * gew, len(x))
    w = int(0.05 * SR)
    if len(gewichtet) > w:
        e = np.convolve(gewichtet ** 2, np.ones(w) / w, mode="valid").max()
    else:
        e = np.mean(gewichtet ** 2)
    ton, sicher = tonhoehe(x)
    if ton is not None and not np.isfinite(ton):                # (NaN stünde sonst in der Datei – das ist kein gültiges JSON)
        ton, sicher = None, 0.0
    if not np.isfinite(sicher):
        sicher = 0.0
    return {"ton": None if ton is None else round(ton, 2), "sicher": round(sicher, 2), "laut": round(10 * np.log10(e + 1e-12), 1),
            "hell": round(hell), "lang": round(lang, 3), "flach": round(flach, 3)}


if __name__ == "__main__":
    hier = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    raus = {}
    tmp = tempfile.mkdtemp()
    klang.werk_bauen(tmp, SR)
    for i, name in enumerate(klang.NAMEN):
        raus[name] = messen(klang.wav_lesen(klang.pfad(tmp, i), SR))
    for name in klang.frei_liste():
        raus["frei/" + name] = messen(klang.wav_lesen(klang.frei_pfad(name), SR))
    with open(os.path.join(hier, "samples", "merkmale.json"), "w", encoding="utf-8") as f:
        json.dump(raus, f, ensure_ascii=False, indent=0, sort_keys=True, allow_nan=False)
    print(len(raus), "Klänge vermessen")
