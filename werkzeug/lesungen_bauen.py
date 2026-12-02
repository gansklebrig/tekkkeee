#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sechste Ladung freier Klänge: Sätze aus Philosophie-Lesungen von LibriVox (gemeinfrei) für die Pads.

Das Rezept steht in werkzeug/lesungen.json: je Satz die MP3-Datei der Lesung, Anfang und Ende in Sekunden, der Wortlaut und das Werk.
Gefunden wurden die Stellen so: die Lesungen in Sprech-Abschnitte zerlegt (an den Atempausen), jeden Abschnitt mit einer
Spracherkennung (Whisper) abgeschrieben, darin die bekannten Kernsätze gesucht und jede Stelle danach noch einmal fein abgehört.
Geschnitten wird an den Atempausen – so beginnt und endet jeder Satz sauber.

  python3 werkzeug/lesungen_bauen.py <ordner mit den entpackten LibriVox-ZIPs>      (danach klang_messen.py)
"""
import json
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import frei_bauen as FB  # noqa: E402
import psy_bauen as P  # noqa: E402

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIEL = os.path.join(HIER, "samples", "frei")
REZEPT = os.path.join(HIER, "werkzeug", "lesungen.json")
KOPF = "\n## Philosophie-Lesungen (LibriVox)"
SR = FB.RATE
FB.MAX.update(pad=17.0)


def finden(ordner, name):
    for wurzel, _, dateien in os.walk(ordner, followlinks=True):
        if name in dateien:
            return os.path.join(wurzel, name)
    raise FileNotFoundError(name)


def lesen(pfad, von, bis):
    roh = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{von:.3f}", "-t", f"{bis - von:.3f}", "-i", pfad, "-ac", "1", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(roh, dtype=np.float32).astype(np.float64)


def pausen_kuerzen(x, laenger=0.3, auf=0.2):
    """Lange Atempausen mitten im Satz auf 0,2 s kürzen (die Sprecher lesen getragen) – mit kurzer Überblendung, ohne Knacks"""
    f = int(0.01 * SR)
    n = len(x) // f
    h = np.sqrt(np.mean(x[:n * f].reshape(n, f) ** 2, axis=1) + 1e-12)
    still = h < h.max() * 10 ** (-38 / 20)
    teile, i, letzt = [], 0, 0
    while i < n:
        if still[i]:
            j = i
            while j < n and still[j]:
                j += 1
            if j - i >= int(laenger * 100) and i > 0 and j < n:     # nur Pausen mitten im Satz
                rest = int(auf * 100)
                a, b = (i + rest // 2) * f, (j - rest // 2) * f
                teile.append(x[letzt:a])
                letzt = b
            i = j
        else:
            i += 1
    teile.append(x[letzt:])
    raus = teile[0]
    k = int(0.008 * SR)
    for t in teile[1:]:                                     # 8 ms überblenden
        if len(raus) > k and len(t) > k:
            mix = raus[-k:] * np.linspace(1, 0, k) + t[:k] * np.linspace(0, 1, k)
            raus = np.concatenate([raus[:-k], mix, t[k:]])
        else:
            raus = np.concatenate([raus, t])
    return raus


def aufbereiten(x):
    """Lesung für die Bühne: Rumpeln weg, etwas dichter (die Sprecher lesen leise und gleichmäßig), voll ausgesteuert"""
    x = x - P.svf(x, 85.0, 0.7, "lp")
    x = pausen_kuerzen(x)
    x = x / (np.abs(x).max() + 1e-9)
    x = P.sat(x, 2.2)                                       # sanft verdichten: leise Silben kommen nach vorn
    x = x / (np.abs(x).max() + 1e-9) * 0.9
    return P.blende(x, 0.004, 0.06)


def main(ordner):
    rezept = json.load(open(REZEPT, encoding="utf-8"))
    zeilen, werke = [], {}
    for e in rezept:
        x = lesen(finden(ordner, e["quelle"]), max(0.0, e["von"] - 0.05), e["bis"] + 0.25)
        if FB.schreiben(ZIEL, "pad Lesung " + e["name"], aufbereiten(x), "pad"):
            zeilen.append(f"| pad Lesung {e['name']} | {e['text']} | `{e['quelle']}` {e['von']:.2f}–{e['bis']:.2f} s |")
            werke[e["werk"]] = True
    liz = os.path.join(ZIEL, "LIZENZ.md")
    alt = open(liz, encoding="utf-8").read()
    vorn, _, rest = alt.partition(KOPF)
    rest = rest.partition("\n## ")[2]                       # spätere Abschnitte (z. B. Trash) bleiben erhalten
    text = vorn.rstrip("\n")
    text += (KOPF + "\n\nGebaut von `werkzeug/lesungen_bauen.py` nach dem Rezept `werkzeug/lesungen.json`. Alle LibriVox-Aufnahmen sind "
             "gemeinfrei (Public Domain, https://librivox.org), ebenso die Übersetzungen (alle vor 1929 erschienen). Echte Aufnahmen, "
             "nur zugeschnitten und etwas verdichtet.\n\n" + "\n".join(f"- {w}" for w in werke) +
             "\n\n| Klang | Wortlaut | Stelle |\n|---|---|---|\n" + "\n".join(zeilen) + "\n")
    if rest:
        text += "\n## " + rest
    open(liz, "w", encoding="utf-8").write(text)
    print(len(zeilen), "Sätze aus Lesungen")


if __name__ == "__main__":
    main(sys.argv[1])
