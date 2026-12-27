#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mess-Abgleich je Genre (ab 1.39): je Stil wenige Saaten am echten Klang-Kern gegen die Zielkorridore (werkzeug/abgleich_ziele.py)
– und ob das Mess-Werkzeug selbst richtig misst (Lautheit, True Peak, Bänder, Korrelation an bekannten Signalen).

  python3 tests/abgleich_test.py [Saaten, z. B. 21,27] [Sekunden]

Schnell gehalten: zwei Saaten je Stil, zwei Prozesse. Die große Messung (12 Saaten) macht werkzeug/abgleich.py."""
import multiprocessing
import os
import sys
import time

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "werkzeug"))

import numpy as np  # noqa: E402

import abgleich as A  # noqa: E402
import abgleich_ziele as Z  # noqa: E402
import generator  # noqa: E402

fehler = []


def pruefe(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


def main():
    saaten = [int(x) for x in sys.argv[1].split(",")] if len(sys.argv) > 1 else [21, 27]
    # 120 s statt 72 (ab 1.94): Bei 72 Sekunden deckte das Fenster je nach Tempo und Liedform nur die ersten 30 bis 50 Takte
    # ab – und damit oft Intro plus einen einzigen Teil. Die Bänder und die Anteile der Spuren messen Verhältnisse, und die
    # kippen, sobald ein anderer Teil ins Fenster rutscht: Ein nackter Teil aus Kick und Bass hebt den Mulm-Anteil, ein Aufbau
    # ohne Kick den Präsenz-Anteil, ein Teil ohne Melodie senkt a_lead. Gemessen fielen dadurch Würfe durch den Korridor,
    # deren Mischung in Ordnung war (Ambient-Techno Saat 21: mulm −4,5 bei −5,5, weil 16 der 34 Takte im Fenster nur Kick und
    # Bass trugen). Mit 120 Sekunden liegen in jedem Stil Intro, Aufbau und der erste volle Teil im Fenster – gemessen wird
    # also die Mischung des Stücks und nicht der Zuschnitt seiner Form.
    sek = float(sys.argv[2]) if len(sys.argv) > 2 else 120.0
    SR = A.RATE

    print("Das Mess-Werkzeug an bekannten Signalen")
    t = np.arange(10 * SR) / SR
    sinus = 0.5 * np.sin(2 * np.pi * 997 * t)
    w = A.messen(np.stack([sinus, sinus], axis=1))
    pruefe(abs(w["lufs"] - (-6.0)) < 0.3, f"Sinus 997 Hz mit −6 dBFS auf beiden Seiten misst {w['lufs']:.2f} LUFS (ITU-R BS.1770: −6,0)")
    pruefe(abs(w["tp"] - (-6.02)) < 0.15 and abs(w["crest"] - 3.01) < 0.1, f"True Peak {w['tp']:.2f} dBTP, Crest {w['crest']:.2f} dB")
    pruefe(w["korr"] > 0.999 and w["breite"] < -60 and w["mitten"] > -0.1 and w["sub"] < -40, "gleiches Signal links und rechts: Korrelation 1, keine Seite, alles in den Mitten")
    w = A.messen(np.stack([sinus, -sinus], axis=1))
    pruefe(w["korr"] < -0.999, "gegenphasig: Korrelation −1")
    # Zwischenwert-Spitze: ein Sinus bei einem Viertel der Abtastrate mit 45° Versatz liegt zwischen den Werten 3 dB höher
    fs4 = np.sin(2 * np.pi * (SR / 4) * t + np.pi / 4) * 0.5
    w = A.messen(np.stack([fs4, fs4], axis=1))
    pruefe(abs(w["tp"] - (-6.02)) < 0.3 and np.abs(fs4).max() < 0.36, f"True Peak sieht die Spitze zwischen den Werten ({w['tp']:.2f} dBTP bei größtem Wert {20 * np.log10(np.abs(fs4).max()):.1f} dBFS)")
    r = np.random.default_rng(1)
    weiss = r.standard_normal((10 * SR, 2)) * 0.1
    w = A.messen(weiss)
    pruefe(abs(w["korr"]) < 0.05 and abs(w["luft"] - 10 * np.log10(10000 / 19980)) < 0.3 and abs(w["sub"] - 10 * np.log10(40 / 19980)) < 0.6,
           f"weißes Rauschen: unkorreliert, Bänder nach ihrer Breite (Luft {w['luft']:.1f} dB, Sub {w['sub']:.1f} dB)")
    leise = np.concatenate([np.stack([sinus, sinus], axis=1), np.zeros((10 * SR, 2))])
    pruefe(abs(A.messen(leise)["lufs"] - (-6.0)) < 0.3, "Stille zählt nicht mit (Tor wie in EBU R128)")
    clip = np.stack([np.clip(sinus * 4, -1, 1)] * 2, axis=1)
    pruefe(A.messen(clip)["clip"] > 1000 and A.messen(np.stack([sinus + 0.2, sinus + 0.2], axis=1))["dc"] > 0.19, "Clipping und Gleichanteil werden gezählt")
    pruefe(set(Z.STIL) == set(generator.STIL_NAMEN), "jeder Stil hat seinen Zielkorridor")
    pruefe(all(lo is None or hi is None or lo < hi for s_ in Z.STIL for lo, hi in Z.korridor(s_).values()), "jeder Korridor ist eine Spanne (von < bis)")
    pruefe(Z.pruefen({"stil": "Dub", "lufs": -20.0, "tp": -0.2, "korr": 0.9}) and not Z.pruefen({"stil": "Dub", "lufs": -12.0, "tp": -1.4, "korr": 0.8}),
           "die Prüfung meldet Verstöße (zu leise, über −1 dBTP) und lässt Gutes durch")

    print(f"Je Stil {len(saaten)} Saaten ({sek:.0f} s durch die Lied-Kette) gegen die Korridore")
    auftraege = [(stil, s, sek, None, None, "Klassisch", None, None, "voll") for stil in generator.STIL_NAMEN for s in saaten]
    A.maschine.bauen()                                 # (einmal vorab: sonst übersetzen beide Prozesse den Kern zugleich)
    A.klang.werk_bauen(A.maschine.DATEN, SR)
    t0 = time.time()
    with multiprocessing.Pool(min(2, os.cpu_count() or 1)) as pool:
        alle = pool.map(A.ein_track, auftraege)
    print(f"  ({len(alle)} Tracks in {time.time() - t0:.0f} s)")
    for stil in generator.STIL_NAMEN:
        zs = [z for z in alle if z["stil"] == stil]
        verst = [(z["saat"], Z.pruefen(z, nur=Z.PFLICHT, luft=1.0)) for z in zs]
        verst = [(s, v) for s, v in verst if v]
        text = " · ".join(f"Saat {s}: " + ", ".join(f"{n} {w_:.1f} (soll {lo} … {hi})" for n, w_, lo, hi in v) for s, v in verst)
        pruefe(not verst, f"{stil}: {Z.mittel(zs, 'lufs'):.1f} LUFS · Spitze {max(z['tp'] for z in zs):.1f} dBTP · Korrelation {Z.mittel(zs, 'korr'):.2f} · "
               f"Sub {Z.mittel(zs, 'sub'):.1f} · Präsenz {Z.mittel(zs, 'praesenz'):.1f} · Höhen {Z.mittel(zs, 'hoehen'):.1f} dB" + (" – " + text if text else ""))
    pruefe(max(z["tp"] for z in alle) <= -1.0, f"kein Track über −1 dBTP (höchster {max(z['tp'] for z in alle):.2f})")
    pruefe(min(z["korr"] for z in alle) >= 0.3, f"jeder Track mono-fest (kleinste Korrelation im Mittel {min(z['korr'] for z in alle):.2f})")
    print(f"  (Kern im Mittel {Z.mittel(alle, 'last') * 100:.1f} % eines Blocks)")

    print()
    if fehler:
        print(f"{len(fehler)} Fehler:")
        for f_ in fehler:
            print("  –", f_)
        sys.exit(1)
    print("Alles in Ordnung.")


if __name__ == "__main__":
    main()
