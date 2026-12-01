#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mikro-Aufnahmen auf die Pads: zuschneiden, zerteilen (Pad 1 ganz, 2–8 Stücke), sammeln (je Aufnahme ein Pad, voll → neue Bank),
Plätze, Stimmen, Pegel, Löschen in den Papierkorb und Zurückholen. Stille ergibt keine Bank."""
import os
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-mikro-")
os.environ.setdefault("TM_DATEN", TMP)

import numpy as np  # noqa: E402

import klang  # noqa: E402
import mikro  # noqa: E402

R = klang.RATE
fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


rng = np.random.default_rng(5)
satz = klang.wav_lesen(klang.frei_pfad("pad Satz Neues Zeitalter"), R)
aufnahme = np.concatenate([np.zeros(R), satz * 0.3, np.zeros(int(0.8 * R)), satz * 0.25, np.zeros(R)])
aufnahme = aufnahme + rng.standard_normal(len(aufnahme)) * 0.002 + 0.01 * np.sin(2 * np.pi * 50 * np.arange(len(aufnahme)) / R)

t0 = time.time()
bank, n = mikro.ablegen(TMP, aufnahme, "zerteilt")
dauer = time.time() - t0
pruef(bank is not None and bank.startswith(mikro.VORSILBE), f"zerteilt: neue Bank „{bank}“")
pruef(n == 8, f"alle acht Pads belegt ({n})")
pruef(dauer < 3, f"schnell genug ({dauer:.2f} s für {len(aufnahme) / R:.1f} s Aufnahme)")
bel = mikro.belegung(TMP, bank, 2, "Moll")
ganz = klang.wav_lesen(bel[0]["pfad"], R)
pruef(bel[0]["name"] == "Ganz" and len(ganz) < len(aufnahme) - 1.5 * R, f"Pad 1 = ganze Aufnahme, Stille abgeschnitten ({len(ganz) / R:.2f} s)")
laengen = [len(klang.wav_lesen(e["pfad"], R)) / R for e in bel[1:]]
pruef(all(0.08 < x < 3.0 for x in laengen), "Stücke zwischen 0,08 und 3 s: " + ", ".join(f"{x:.2f}" for x in laengen))
pruef(sum(laengen) <= len(ganz) / R + 0.5, "die Stücke zusammen sind nicht länger als die Aufnahme")
slots = [e["slot"] for e in bel]
pruef(len(set(slots)) == 8 and all(mikro.MIKRO_AB <= s < mikro.MIKRO_AB + 8 * mikro.BANK_PLAETZE for s in slots), "acht eigene Plätze")
pruef(all(0.3 <= e["gain"] <= 2.5 and abs(e["st"]) <= 1.0 for e in bel), "Pegel im Rahmen, höchstens ein Halbton gestimmt")
pruef(all(e["st"] == 0 for e in mikro.belegung(TMP, bank, 2, "Moll", stimmen=False)), "abgeschaltet: nichts gestimmt")

# kurze Aufnahme mit nur einem Wort: es wird an leisen Stellen geteilt, nicht in Nichts
wort = klang.wav_lesen(klang.frei_pfad("pad Ansage Go M"), R)
bank2, n2 = mikro.ablegen(TMP, np.concatenate([np.zeros(R // 2), wort, np.zeros(R // 2)]), "zerteilt")
pruef(bank2 and bank2 != bank and 2 <= n2 <= 8, f"ein einzelnes Wort: eigene Bank, {n2} Pads")

# sammeln: je Aufnahme ein Pad, nach acht beginnt eine neue Sammel-Bank
sammel = []
for i in range(9):
    b, n = mikro.ablegen(TMP, np.concatenate([np.zeros(R // 4), wort * (0.2 + 0.05 * i), np.zeros(R // 4)]), "sammeln")
    sammel.append(b)
pruef(len(set(sammel[:8])) == 1 and sammel[8] != sammel[0], "sammeln: acht Aufnahmen in eine Bank, die neunte in eine neue")
sb = mikro.belegung(TMP, sammel[0])
pruef([e["name"] for e in sb] == [f"Aufnahme {i}" for i in range(1, 9)], "Sammel-Bank: Aufnahme 1–8")
pruef(sum(1 for e in mikro.belegung(TMP, sammel[8]) if e["kennung"]) == 1, "neue Sammel-Bank: ein Pad belegt, sieben frei")

# Stille, Rauschen, zu kurz: keine Bank
vorher = len(mikro.baenke(TMP))
pruef(mikro.ablegen(TMP, np.zeros(3 * R))[0] is None, "Stille ergibt keine Bank")
pruef(mikro.ablegen(TMP, np.zeros(1000))[0] is None, "zu kurz ergibt keine Bank")
pruef(len(mikro.baenke(TMP)) == vorher, "nichts Leeres angelegt")

# Reihenfolge, Löschen, Zurückholen
namen = [n for n, _ in mikro.baenke(TMP)]
pruef(namen[0] == bank and namen[-1] == sammel[8], "Bänke in der Reihenfolge der Aufnahme")
korb = mikro.loeschen(TMP, bank)
pruef(korb and os.path.isdir(korb) and bank not in [n for n, _ in mikro.baenke(TMP)], "Löschen legt die Bank in den Papierkorb")
pruef(mikro.zurueckholen(TMP, korb) and bank in [n for n, _ in mikro.baenke(TMP)], "Rückgängig holt sie zurück")
pruef(all(e["kennung"] is None for e in mikro.belegung(TMP, "● gibt es nicht")), "unbekannte Bank: acht leere Pads, kein Absturz")

if fehler:
    print(f"Mikro-Test: {len(fehler)} Fehler")
    sys.exit(1)
print("Mikro-Test: alles in Ordnung")
