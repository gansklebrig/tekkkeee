#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Nie still, solange Musik läuft (ab 1.18): in keinem Stil, keiner Variation, keiner Lied-Kette und keinem Übergang ein
Fenster von 300 ms unter −45 dBFS RMS – außer nach Stop. Gewollte Lücken (Dub: Echo-Loch, Version ohne Kick, Drop-outs;
Pausen und die Stille vor dem Drop) behalten eine Hall-Fahne (Lückenfahne im Klang-Kern).
Auf der Bühne klingt eine echte Lücke wie ein abreißender Ton – das darf nie passieren.

    python3 tests/stille_test.py [Saaten, z. B. 1,2,3] [Sekunden je Lied]"""
import os
import sys
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
sys.path.insert(0, os.path.join(os.path.dirname(HIER), "werkzeug"))

import numpy as np  # noqa: E402

import lied_hoerprobe as LH  # noqa: E402
import generator  # noqa: E402
import modell as M  # noqa: E402

RATE = LH.RATE
GRENZE_DB = -45.0
FENSTER_S = 0.3
SAATEN = [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "1,2,3").split(",")]
LIED_S = float(sys.argv[2]) if len(sys.argv) > 2 else 40.0
fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


def leisestes(x, fen=FENSTER_S):
    """→ (dB, Sekunde) des leisesten Fensters (RMS über beide Kanäle)"""
    q = np.square(x.astype(np.float64)).mean(axis=1)
    n = int(fen * RATE)
    if len(q) <= n:
        return 0.0, 0.0
    c = np.concatenate([[0.0], np.cumsum(q)])
    r = (c[n:] - c[:-n]) / n
    i = int(np.argmin(r))
    return 10 * np.log10(max(r[i], 1e-12)), i / RATE


t0 = time.time()
m = LH.maschine_neu()
schlimmste = (0.0, "")
print(f"Einzelne Variationen (zweimal durch), Saaten {SAATEN}")
for stil in generator.STIL_NAMEN:
    leise = []
    for saat in SAATEN:
        p = generator.erzeugen(stil, saat=saat)
        for mm in range(M.NPAT):
            if M.muster_leer(p["muster"][mm]):
                continue
            q = dict(p)
            q["kette"], q["kette_n"] = [mm], [64]
            lauf = LH.Lauf(q, {}, m=m)
            sek = 2 * p["muster"][mm]["len"] / 16 * 240 / p["g"]["bpm"]
            x = lauf.rechnen(sek + 0.6)[int(RATE * 0.6):]          # (die ersten Schläge nach Play: da kann noch nichts nachklingen)
            db, t = leisestes(x)
            if db < schlimmste[0]:
                schlimmste = (db, f"{stil} Saat {saat} {M.MUSTER_NAMEN[mm]}")
            if db < GRENZE_DB:
                leise.append(f"Saat {saat} {M.MUSTER_NAMEN[mm]}: {db:.1f} dB bei {t:.2f} s")
    pruef(not leise, f"{stil}: keine Variation hat 300 ms unter {GRENZE_DB:.0f} dBFS" + (" – " + "; ".join(leise[:4]) if leise else ""))

print(f"Ganze Lieder mit Kette, Fills und Übergängen zwischen den Teilen ({LIED_S:.0f} s je Stil)")
for stil in generator.STIL_NAMEN:
    for saat in SAATEN[:2]:
        p = generator.erzeugen(stil, saat=saat)
        LH.stauchen(p, LIED_S)
        lauf = LH.Lauf(p, {"fills": "oft", "uebergaenge": "viel"}, m=m)
        x = lauf.rechnen(LIED_S)[int(RATE * 0.6):]
        db, t = leisestes(x)
        if db < schlimmste[0]:
            schlimmste = (db, f"{stil} Saat {saat} Lied")
        pruef(db >= GRENZE_DB, f"{stil} Saat {saat}, Lied „{p.get('form', '')}“: leisestes Fenster {db:.1f} dB bei {t:.1f} s")

print("Nach Stop darf es still werden (die Fahne kommt nur, solange Musik läuft)")
p = generator.erzeugen("Dub", saat=2)
q = dict(p)
q["kette"], q["kette_n"] = [1], [64]
lauf = LH.Lauf(q, {}, m=m)
lauf.rechnen(3.0)
m.befehl({"c": "play", "an": 0})
x = lauf.rechnen(4.0)
db_ende = 10 * np.log10(max(float(np.mean(np.square(x[-int(RATE * 0.5):]))), 1e-12))
pruef(db_ende < -60, f"3,5 s nach Stop ist es still ({db_ende:.0f} dB)")

print(f"leisestes Fenster insgesamt: {schlimmste[0]:.1f} dB ({schlimmste[1]}) · {time.time() - t0:.0f} s")
print("Stille-Test: " + ("alles in Ordnung" if not fehler else f"{len(fehler)} FEHLER"))
sys.exit(1 if fehler else 0)
