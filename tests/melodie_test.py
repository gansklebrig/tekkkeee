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

# 3. (0.98) Frage und Antwort, satteres Downtempo, Anschlag mit Leben – gemessen gegen denselben Wurf ohne diese Schritte
_echt = (g._antwort, g._satt, g._anschlag)


def ohne(stil, saat):
    g._antwort = g._satt = g._anschlag = lambda *a: None
    try:
        return g.erzeugen(stil, saat=saat)
    finally:
        g._antwort, g._satt, g._anschlag = _echt


for stil in ("Downtempo", "Synthwave", "Tekk", "Hip-Hop", "Dub", "Psycore"):
    dazu, auf_mel, luecken_mit, geist, still_mehr = 0, 0, 0, 0, 0
    for s in range(1, N + 1):
        a, b = ohne(stil, s * 101), g.erzeugen(stil, saat=s * 101)
        for nr in range(13):
            ma, mb = a["muster"][nr], b["muster"][nr]
            for t_ in (4, 6):
                for k in range(mb["len"]):
                    if mb["spuren"][t_][k] and not ma["spuren"][t_][k]:
                        dazu += 1
                        auf_mel += bool(mb["spuren"][5][k])
            geist += sum(1 for k in range(mb["len"]) if mb["spuren"][2][k] and not ma["spuren"][2][k] and mb["spuren"][2][k][0] < 50)
            still_mehr += sum(1 for k in range(mb["len"]) if mb["spuren"][5][k]) - sum(1 for k in range(ma["len"]) if ma["spuren"][5][k])
    pruef(auf_mel == 0, f"{stil}: Antworten fallen nie auf einen Melodie-Anschlag ({dazu} Antwort-Töne)")
    pruef(still_mehr == 0, f"{stil}: die Melodie selbst bleibt unverändert")
    if stil != "Psycore":
        pruef(dazu >= N, f"{stil}: Bass/Arp antworten in den Pausen der Melodie (im Mittel {dazu / N:.1f} Töne je Wurf)")
    if stil in ("Downtempo", "Hip-Hop", "Tekk", "Dub"):
        pruef(geist >= 2 * N, f"{stil}: leise Ghost-Notes zwischen den Hi-Hats (im Mittel {geist / N:.1f} je Wurf)")
    if stil == "Psycore":
        pruef(geist == 0 and dazu <= 3 * N, f"Psycore: bleibt luftig – keine Ghost-Hats, kaum Antworten ({dazu} in {N} Würfen)")

schicht, flaeche_lang, bass_l = 0, [], ([], [])
for s in range(1, N + 1):
    a, b = ohne("Downtempo", s * 101), g.erzeugen("Downtempo", saat=s * 101)
    schicht += b["spuren"][7]["name"] == "Schicht" and abs(b["spuren"][7]["p"]["pan"] + b["spuren"][6]["p"]["pan"]) < 0.2 * abs(b["spuren"][7]["p"]["pan"]) + 0.01
    for x, i in ((a, 0), (b, 1)):
        bass_l[i].extend(st[2] for mu in x["muster"][:13] for st in mu["spuren"][4][:mu["len"]] if st)
pruef(schicht == N, f"Downtempo: zweite Flächen-Schicht auf der anderen Seite ({schicht} von {N})")
pruef(statistics.mean(bass_l[1]) >= statistics.mean(bass_l[0]) + 0.5,
      f"Downtempo: der Bass klingt länger und wärmer (im Mittel {statistics.mean(bass_l[0]):.1f} → {statistics.mean(bass_l[1]):.1f} Schritte)")

if fehler:
    print(f"Melodien: {len(fehler)} Fehler")
    sys.exit(1)
print("Melodien: alles in Ordnung")
