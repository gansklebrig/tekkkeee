#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Melodien und Variationen messen (ohne Ton): jeder Stil wird mehrfach gewürfelt und geprüft, ob die Melodie singt
(nicht nur Tonwiederholungen, sinnvoller Tonumfang, meist Schritte statt wilder Sprünge), ob die Phrasen wiederkehren
und sich abwandeln, ob die Variationen verschieden dicht sind und ob jeder Stil mehrere Ketten-Folgen kennt."""
import os
import random
import statistics
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
os.environ.setdefault("TM_DATEN", tempfile.mkdtemp(prefix="tekk-melodie-"))

import generator as g  # noqa: E402
from modell import SKALEN  # noqa: E402

fehler = []
N = 12


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


def toene(mu, spur=5):
    return {k: v for k, v in enumerate(mu["spuren"][spur][:mu["len"]]) if v}


def kennzahlen(t):
    ks = sorted(t)
    no = [t[k][1] for k in ks]
    iv = [abs(b - a) for a, b in zip(no, no[1:])]
    return dict(wdh=sum(x == 0 for x in iv) / len(iv), schritt=sum(1 <= x <= 2 for x in iv) / len(iv),
                sprung=sum(x > 7 and x != 12 for x in iv) / len(iv), umfang=max(no) - min(no), verschieden=len(set(no)))


# 1. die Melodie-Bausteine selbst (echte Instrumente, tragende Melodie über schnellem Beat)
for name, fn in (("melodie", lambda r, sk: g.melodie(r, sk, r.choice([0.3, 0.5, 0.8]))), ("tragend", lambda r, sk: g.tragend(r, sk, ruhe=r.random()))):
    werte, gleich_rh, gleich_ton = [], 0, 0
    for i in range(300):
        r = random.Random(i)
        sk = r.choice([s for s in SKALEN if s != "Chromatisch"])
        t = fn(r, sk)
        if len(t) >= 3:
            werte.append(kennzahlen(t))
        t1 = {k: v[1] for k, v in t.items() if k < 16}
        t2 = {k - 16: v[1] for k, v in t.items() if k >= 16}
        gleich_rh += len(set(t1) & set(t2)) / max(1, len(set(t1) | set(t2))) >= 0.5
        gleich_ton += t1 == t2
    m = {k: statistics.mean(w[k] for w in werte) for k in werte[0]}
    pruef(m["schritt"] >= 0.3, f"{name}: läuft meist in Schritten ({m['schritt']:.0%} Schritte)")
    pruef(m["sprung"] <= 0.12, f"{name}: kaum wilde Sprünge ({m['sprung']:.0%} über eine Quinte, ohne Oktaven)")
    pruef(m["wdh"] <= 0.25, f"{name}: nicht nur Tonwiederholungen ({m['wdh']:.0%})")
    pruef(4 <= m["umfang"] <= 14, f"{name}: singbarer Tonumfang (im Mittel {m['umfang']:.1f} Halbtöne)")
    pruef(gleich_rh >= 200, f"{name}: der Rhythmus des ersten Takts kehrt im zweiten wieder ({gleich_rh} von 300)")
    pruef(gleich_ton <= 60, f"{name}: … aber der zweite Takt antwortet anders ({300 - gleich_ton} von 300)")

# 2. ganze Würfe je Stil
for stil in g.STIL_NAMEN:
    ketten, stufen, umf, versch, dicht_core = set(), [], [], [], []
    for s in range(1, N + 1):
        p = g.erzeugen(stil, saat=s * 101)
        ketten.add(tuple(p["kette"]))
        dichte = [sum(len(toene(p["muster"][nr], sp)) for sp in range(8)) for nr in range(13)]
        stufen.append(len(set(dichte)))
        for nr in (2, 6, 7):
            t = toene(p["muster"][nr])
            if len(t) >= 3:
                k = kennzahlen(t)
                umf.append(k["umfang"])
                versch.append(k["verschieden"])
        if stil == "Psycore":
            je_takt = [g._je_takt(toene(p["muster"][nr]), 32) for nr in range(13)]
            dicht_core.append(sum(x > 8 for x in je_takt))
    pruef(len(ketten) >= 3, f"{stil}: {len(ketten)} verschiedene Ketten-Folgen in {N} Würfen")
    pruef(statistics.mean(stufen) >= 4, f"{stil}: Variationen verschieden dicht (im Mittel {statistics.mean(stufen):.1f} Dichte-Stufen)")
    if versch:
        mind = 2.5 if stil == "Dubstep" else 3                # (Dubstep: die Wobble-Linie lebt vom Rhythmus, nicht von vielen Tönen)
        pruef(statistics.mean(versch) >= mind, f"{stil}: Melodie hat mehrere Töne (im Mittel {statistics.mean(versch):.1f})")
        pruef(statistics.mean(umf) <= 20, f"{stil}: Tonumfang der Melodie sinnvoll (im Mittel {statistics.mean(umf):.1f} Halbtöne)")
    if dicht_core:
        pruef(max(dicht_core) <= 1, f"Psycore: höchstens eine Variation mit dichter Melodie (höchstens {max(dicht_core)})")

if fehler:
    print(f"Melodien: {len(fehler)} Fehler")
    sys.exit(1)
print("Melodien: alles in Ordnung")
