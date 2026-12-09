#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Siebte Ladung freier Klänge: „Rausch & Visionen“ – Sätze über Drogen, Rausch, Euphorie, Bewusstsein und Visionen aus
LibriVox-Lesungen (gemeinfrei) für die Pads.

Das Rezept steht in werkzeug/rausch.json (dieselbe Form wie lesungen.json, dazu der Sprecher): je Satz die MP3-Datei der Lesung,
Anfang und Ende in Sekunden, der Wortlaut, das Werk. Gefunden wurden die Stellen so: die Lesungen an den Atempausen in
Sprech-Abschnitte zerlegt (Silero-VAD), mit Whisper abgeschrieben, die Abschriften gelesen und die stärksten Sätze ausgewählt;
jeder Satz wurde mit seinem Wortlaut an die Aufnahme angelegt (PocketSphinx), in der Atempause davor und danach geschnitten
(ohne Einatmer, ohne Nachgeräusch) und der Schnitt ein zweites Mal mit Whisper abgeschrieben – so ist kein Wort abgeschnitten.
Anders als bei lesungen_bauen.py sind von/bis hier schon die fertigen Schnittstellen (kein Zuschlag davor und danach).

  python3 werkzeug/rausch_bauen.py <ordner mit den entpackten LibriVox-ZIPs>
  python3 werkzeug/pads_angleichen.py --rausch      (nur die neuen Pads auf −20 LUFS), dann klang_messen.py und lautheit_messen.py

Die Sätze werden NICHT von kerne_schneiden.py gekürzt – sie sind schon kurz und für sich verständlich geschnitten.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frei_bauen as FB  # noqa: E402
import lesungen_bauen as LB  # noqa: E402

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIEL = os.path.join(HIER, "samples", "frei")
REZEPT = os.path.join(HIER, "werkzeug", "rausch.json")
KOPF = "\n## Rausch & Visionen (LibriVox)"
MAX_S = 8.5                                                  # kein Rausch-Pad ist länger (Test: tests/pads_test.py)


def namen():
    return ["pad Lesung " + e["name"] for e in json.load(open(REZEPT, encoding="utf-8"))]


def schreiben(name, x):
    """wie frei_bauen.schreiben, aber mit kurzer Ausblende (30 ms): der Schnitt liegt schon in der Atempause,
    eine lange Blende würde das letzte Wort leiser machen"""
    spitze = np.abs(x).max()
    if spitze < 0.01:
        return False
    an = np.nonzero(np.abs(x) > spitze * 0.02)[0]
    x = x[max(0, an[0] - 20):].copy()
    aus = min(len(x), int(0.03 * FB.RATE))
    x[-aus:] *= np.linspace(1, 0, aus)
    pfad = os.path.join(ZIEL, name + ".wav")
    if os.path.exists(pfad):
        raise SystemExit(f"Name doppelt: {name}")
    FB.klang.wav_schreiben(pfad, x, FB.RATE)
    return True


def main(ordner):
    rezept = json.load(open(REZEPT, encoding="utf-8"))
    for e in rezept:                                         # zweiter Lauf: die eigenen Dateien neu schreiben
        p = os.path.join(ZIEL, "pad Lesung " + e["name"] + ".wav")
        if os.path.exists(p):
            os.remove(p)
    zeilen, werke = [], {}
    for e in rezept:
        if e["bis"] - e["von"] > MAX_S:
            raise SystemExit(f"zu lang: {e['name']} ({e['bis'] - e['von']:.2f} s)")
        x = LB.lesen(LB.finden(ordner, e["quelle"]), e["von"], e["bis"])
        if schreiben("pad Lesung " + e["name"], LB.aufbereiten(x)):
            zeilen.append(f"| pad Lesung {e['name']} | {e['text']} | `{e['quelle']}` {e['von']:.2f}–{e['bis']:.2f} s |")
            werke[f"{e['werk']} – gelesen von {e['sprecher']}"] = True
    liz = os.path.join(ZIEL, "LIZENZ.md")
    alt = open(liz, encoding="utf-8").read()
    vorn, _, rest = alt.partition(KOPF)
    rest = rest.partition("\n## ")[2]                        # spätere Abschnitte bleiben erhalten
    text = vorn.rstrip("\n") + "\n"
    text += (KOPF + "\n\nGebaut von `werkzeug/rausch_bauen.py` nach dem Rezept `werkzeug/rausch.json`. Alle LibriVox-Aufnahmen sind "
             "gemeinfrei (Public Domain, https://librivox.org); die Texte sind in den USA gemeinfrei (bis 1930 erschienen, ohne "
             "verlängertes Copyright oder als Veröffentlichung der US-Regierung). Echte Aufnahmen, nur zugeschnitten und etwas "
             "verdichtet.\n\n" + "\n".join(f"- {w}" for w in werke) +
             "\n\n| Klang | Wortlaut | Stelle |\n|---|---|---|\n" + "\n".join(zeilen) + "\n")
    if rest:
        text += "\n## " + rest
    open(liz, "w", encoding="utf-8").write(text)
    d = [len(LB.lesen(LB.finden(ordner, e["quelle"]), e["von"], e["bis"])) / LB.SR for e in rezept]
    print(len(zeilen), f"Sätze für „Rausch & Visionen“, {np.min(d):.1f} … {np.max(d):.1f} s")


if __name__ == "__main__":
    main(sys.argv[1])
