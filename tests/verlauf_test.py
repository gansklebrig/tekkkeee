#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Melodie-Verlauf und Liedlänge (ab 1.105, verlauf.py, generator.lied_verlaengern): Regeln, Speichern, zweite Stimme und zweite Melodie,
und am Klang-Kern Ton für Ton: Spielt er wirklich den Bogen, der an dieser Stelle des Lieds vorgesehen ist?"""
import json
import os
import statistics
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HIER), os.path.join(os.path.dirname(HIER), "werkzeug")]
os.environ.setdefault("TM_DATEN", tempfile.mkdtemp(prefix="tekk-verlauf-"))
import numpy as np  # noqa: E402

import generator as G  # noqa: E402
import melodie  # noqa: E402
import modell as M  # noqa: E402
import regie  # noqa: E402
import verlauf as V  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


def takte(p):
    return [max(1, n) * regie.takte_je_durchlauf(p, m) for m, n in zip(p["kette"], p["kette_n"])]


def minuten(p):
    return sum(takte(p)) * 4.0 / p["g"]["bpm"]


print("1. Liedlänge")
W = {}
for la in G.LIED_LAENGEN:
    G.LIED_LAENGE = la
    for st in G.STIL_NAMEN:
        for s in range(900, 905):
            W[la, st, s] = G.erzeugen(st, saat=s)
G.LIED_LAENGE = "lang"
mi = {la: statistics.mean(minuten(p) for (l_, st, _), p in W.items() if l_ == la and st != "Dub") for la in G.LIED_LAENGEN}
pruef(mi["kurz"] + 0.8 < mi["lang"] < mi["episch"] - 1.0, "kurz < lang < episch: im Mittel " + " · ".join(f"{k} {v:.1f} min" for k, v in mi.items()))
pruef(all(minuten(p) < 10 for p in W.values()), "kein Lied über zehn Minuten")
schlecht = []
for (la, st, s), p in W.items():
    if not p.get("runden"):
        continue
    k, n, kt, te = p["kette"], p["kette_n"], p["kette_teil"], p["teile"]
    grenze = G.LAENGE_ZIEL[la][1]
    if any(a == b for a, b in zip(k, k[1:])):
        schlecht.append((la, st, s, "Variation doppelt"))
    if any(m in (9, 12) and x != 1 for m, x in zip(k, n)) or any(a in (9, 12) and b in (9, 12) for a, b in zip(k, k[1:])):
        schlecht.append((la, st, s, "Aufbau wiederholt"))
    if len(k) > grenze or kt != sorted(kt) or k[-1] != 11 or len({t["name"] for t in te}) != len(te):
        schlecht.append((la, st, s, "Aufbau der Kette"))
    if [sum(t for t, x in zip(takte(p), kt) if x == i) for i in range(len(te))] != [t["takte"] for t in te]:
        schlecht.append((la, st, s, "Takte je Teil"))
    if any(M.muster_leer(p["muster"][m]) for m in k):
        schlecht.append((la, st, s, "leeres Muster"))
pruef(not schlecht, f"{sum(bool(p.get('runden')) for p in W.values())} verlängerte Lieder: nichts doppelt, jeder Aufbau genau einmal, Teile und Takte stimmen {schlecht[:4]}")
pruef(all(not p.get("runden") for (la, st, _), p in W.items() if la == "kurz" or st == "Dub"), "„kurz“ und Dub bleiben, wie sie sind")

print("2. Der Verlauf")
alle = {k: p for k, p in W.items() if k[0] == "lang"}
hat = [p for p in alle.values() if p.get("verlauf")]
pruef(len(hat) >= 0.9 * len(alle), f"fast jeder Track hat einen ({len(hat)} von {len(alle)})")
neu = ges = 0
arten, regel, hoch, leiter = set(), [], [], []
for (la, st, s), p in alle.items():
    v = p.get("verlauf")
    if not v:
        continue
    gesehen = set()
    drops = [i for i, t in enumerate(p["teile"]) if t["rolle"] == "drop"]
    folge = []
    for i, (zeile, T) in enumerate(zip(v["plan"], takte(p))):
        for (ab, nr), bis in zip(zeile, [z[0] for z in zeile[1:]] + [T]):
            n = (v["boegen"][nr]["n"] if nr >= 0 else p["bogen"]["muster"][str(p["kette"][i])]["n"]) // 16
            ges += bis - ab
            neu += 0 if (p["kette"][i], nr) in gesehen else min(n, bis - ab)
            gesehen.add((p["kette"][i], nr))
            if p["kette_teil"][i] in drops:
                folge.append("Vorstellung" if nr < 0 else v["boegen"][nr]["art"])
            if ab % (n if n < 16 else 16):
                regel.append((st, s, "Bogen beginnt nicht auf seinem Raster", ab, n))
    arten |= set(folge)
    if any(a in V.VERARBEITUNG["psy"] and b in V.VERARBEITUNG["psy"] for a, b in zip(folge, folge[1:])):
        regel.append((st, s, "zwei Verarbeitungen hintereinander", folge))
    for b in v["boegen"]:
        t = [x[1] for x in b["s"].values()]
        if any(x % 12 not in M.SKALEN[p["skala"]] for x in t):
            leiter.append(sum(x % 12 not in M.SKALEN[p["skala"]] for x in t) / len(t))
        q = p["spuren"][5]["p"]
        if q["typ"] >= 0.5 and 36 + p["grundton"] % 12 + 12 * int(q["okt"]) + q.get("tune", 0) + max(t) > melodie.LEAD_HOCH + 2:
            hoch.append((st, s, b["art"]))
pruef(neu >= 0.93 * ges, f"die Melodie wiederholt sich kaum noch wörtlich: {100 * neu / ges:.0f} % der Takte sind neu")
pruef(arten >= set(V.ARTEN) - {"Vorstellung"} | {"Vorstellung"}, "alle Arten kommen vor: " + ", ".join(sorted(arten)))
pruef(not regel, f"im Drop kehrt nach jeder Verarbeitung der Hook zurück, jeder Bogen beginnt auf seinem Raster {regel[:3]}")
pruef(len(hoch) <= 2, f"nichts Schrilles: kein Bogen über der Decke {hoch[:4]}")
pruef(not leiter or max(leiter) < 0.35, "die Töne stehen in der Leiter (bis auf die Farbtöne, die der Hook selbst hat)")
p = hat[0]
v = M._entpacken(json.loads(json.dumps(M._packen(p))))
pruef(all(v.get(k) == p.get(k) for k in ("verlauf", "zweit", "extra")), "Speichern und Laden behält alles")
pruef(max(len(json.dumps(M._packen(q), separators=(",", ":"))) for q in W.values()) < 200000, "kein Projekt über 200 kB")
i = len(p["kette"]) // 2
umbau = dict(p, kette=p["kette"][:i] + [13] + p["kette"][i:], kette_n=p["kette_n"][:i] + [1] + p["kette_n"][i:])
pruef(V.bogen_fuer(umbau, i, 0)[0] == -1 and all(V.bogen_fuer(umbau, j + (j >= i), t) == V.bogen_fuer(p, j, t) for j in range(len(p["kette"])) for t in (0, 8, 16)),
      "live eine Variation eingebaut: alle anderen Abschnitte behalten ihre Melodie")
pruef(not V.gueltig(dict(p, kette=[13, 14, 15, 13], kette_n=[1] * 4)), "eine ganz andere Kette: die Bögen der Variationen spielen wieder")
kaputt = M._entpacken(json.loads(json.dumps(dict(M._packen(p), verlauf={"kette": 3, "plan": [None], "boegen": ["x"]}))))
pruef("verlauf" not in kaputt, "Kaputtes fällt beim Laden weg")
stimme = [len((q["zweit"].get("verlauf") or {})) / max(1, len(q["verlauf"]["boegen"])) for q in hat]
pruef(statistics.mean(stimme) > 0.8, f"die zweite Stimme hat zu fast jedem Bogen ihre Linie ({100 * statistics.mean(stimme):.0f} %)")

print("3. Am Klang-Kern, Ton für Ton")
import abgleich as A  # noqa: E402

for (st, s) in (("Tekk", 901), ("Psycore", 902)):
    p = W["lang", st, s]
    p["spielmethode"], p["zweitstimme"], p["extras"] = "bogen", "drop", "voll"
    for t in p["teile"]:
        t.pop("ohne_melodie", None)
    p.pop("ueberraschung", None)
    m, _ = A.maschine_fuer(p)
    L = A.LH.Lauf(p, {"fills": "aus", "uebergaenge": "aus", "entwicklung": "aus", "effekte": "aus", "signatur": "aus"}, m=m)
    a, b_ = np.zeros(A.BLOCK, np.float32), np.zeros(A.BLOCK, np.float32)
    ist, letzter, wo = {}, None, []
    T = takte(p)
    ende = sum(T) - T[-1]
    schritt = -1
    while schritt < 16 * ende:
        z = L.schritt(a, b_)
        if z[0] < 0.5:
            continue
        st_ = (int(z[2]), int(z[18]), int(z[1]) % 16)
        if st_ != letzter:
            letzter = st_
            schritt += 1
        if int(z[16]) & 32:
            ist.setdefault(schritt // 16, set()).add(schritt % 16)
    soll, ab = {}, 0
    for i, (mm, tt) in enumerate(zip(p["kette"], T)):
        for t in range(tt):
            nr, seit = V.bogen_fuer(p, i, t)
            d = p["verlauf"]["boegen"][nr] if nr >= 0 else M.bogen_von(p, mm)
            if d:
                q = (16 * t) % d["n"]
                soll[ab + t] = {int(k) - q for k, x in d["s"].items() if q <= int(k) < q + 16 and x[3] >= 100 and x[6] >= 0}
        ab += tt
    treffer = sum(len(soll[t] & ist.get(t, set())) for t in soll if t < ende)
    ges_ = sum(len(soll[t]) for t in soll if t < ende)
    fremd = sum(len(ist.get(t, set()) - soll[t]) for t in soll if t < ende)
    pruef(ges_ > 200 and treffer >= 0.97 * ges_ and fremd <= 0.05 * ges_, f"{st}: {treffer} von {ges_} Tönen an ihrer Stelle, {fremd} andere ({len(p['verlauf']['boegen'])} Bögen, {len(T)} Abschnitte)")
print("Überraschungen kommen in langen Liedern genauso vor (sie fielen in 1.105 zuerst still aus)")
alt_, je = G.LIED_LAENGE, {}
for la in G.LIED_LAENGEN:
    G.LIED_LAENGE = la
    w_ = [G.erzeugen(st, saat=300 + s) for st in G.STIL_NAMEN for s in range(12)]
    arten = {p["ueberraschung"] for p in w_} - {""}
    je[la] = sum(1 for p in w_ if p["ueberraschung"])
    waisen = sum(1 for p in w_ if M.muster_leer(p["muster"][13]) == (13 in p["kette"]))
    pruef(len(arten) >= 6 and waisen == 0, f"{la}: {je[la]} von {len(w_)} Würfen, {len(arten)} Arten, kein verwaistes Muster ({waisen})")
G.LIED_LAENGE = alt_
pruef(min(je.values()) >= 0.8 * je["kurz"], f"gleich häufig in jeder Länge {je}")
print("Alles in Ordnung" if not fehler else f"{len(fehler)} FEHLER: " + " | ".join(fehler))
sys.exit(1 if fehler else 0)
