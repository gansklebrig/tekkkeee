#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Genre-Identität (ohne Ton, nur aus den gewürfelten Mustern und Klängen):
  1. Unterscheidbar: aus den Merkmalen gewürfelter Tracks erkennt ein einfacher Klassifikator (nächster Schwerpunkt) den Stil
     zu mindestens 90 % – gelernt an der einen Hälfte der Würfe, geprüft an der anderen, mit gemischten Würfel-Arten.
  2. Jeder Stil erfüllt seine Pflicht-Merkmale in mindestens 95 % der Würfe, seine Verbote in 100 %.
  3. Dub (neu in 1.12): Spielarten, Versionen, Mischpult-Bewegungen.
  4. Jeder Stil hat ein Profil, ein Mastering-Profil und steht in GENRES.md.
python3 tests/genre_identitaet_test.py [würfe je Stil]"""
import collections
import os
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
os.environ.setdefault("TM_DATEN", tempfile.mkdtemp(prefix="tekk-genre-"))

import generator  # noqa: E402
import genres  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


t0 = time.time()
print(f"Würfeln: je Stil {N} Tracks mit gemischten Würfel-Arten")
merk = {stil: [genres.merkmale(p) for p in genres.wuerfe(stil, range(5000, 5000 + N), generator.ART_GEWICHT)] for stil in generator.STIL_NAMEN}
print(f"  ({time.time() - t0:.1f} s)")

print("1. Unterscheidbar")
lern = [(s, genres.vektor(f)) for s, fs in merk.items() for f in fs[0::2]]
probe = [(s, genres.vektor(f)) for s, fs in merk.items() for f in fs[1::2]]
modell_ = genres.schwerpunkte(lern)
treffer = collections.Counter()
verw = collections.Counter()
for s, v in probe:
    e = genres.erkennen(v, modell_)
    treffer[s] += e == s
    if e != s:
        verw[(s, e)] += 1
quote = sum(treffer.values()) / float(len(probe))
pruef(quote >= 0.9, f"der Klassifikator erkennt {quote:.1%} der Würfe richtig (mindestens 90 %)" +
      (" – verwechselt: " + ", ".join(f"{a}→{b} {k}" for (a, b), k in verw.most_common(5)) if verw else ""))
schwach = [s for s in generator.STIL_NAMEN if treffer[s] < 0.7 * len(merk[s][1::2])]
pruef(not schwach, f"kein Stil wird öfter als in 30 % der Fälle verwechselt {schwach}")
d0, a0, b0 = genres.abstaende(modell_)[0]
pruef(d0 >= 2.0, f"die ähnlichsten zwei Stile liegen noch deutlich auseinander ({a0} – {b0}: {d0:.2f})")

print("2. Pflicht (≥ 95 %) und Verbote (nie)")
for stil in generator.STIL_NAMEN:
    fehl, verb = collections.Counter(), collections.Counter()
    for f in merk[stil]:
        a_, b_ = genres.pruefen(stil, f)
        fehl.update(a_)
        verb.update(b_)
    zu_oft = {t: k for t, k in fehl.items() if k > 0.05 * N}
    pruef(not zu_oft and not verb, f"{stil}: {len(genres.PROFILE[stil]['pflicht'])} Pflichten, {len(genres.PROFILE[stil]['verbote'])} Verbote"
          + (f" – Pflicht verfehlt: {zu_oft}" if zu_oft else "") + (f" – Verbot gebrochen: {dict(verb)}" if verb else ""))

print("3. Dub: Riddim, Versionen, Mischpult")
dub = [generator.erzeugen("Dub", saat=7000 + s, art=a) for s in range(20) for a in ("Klassisch", "Instrumente")]
pruef({p["spielart"] for p in dub} == {"One Drop", "Rockers", "Steppers"}, "drei Spielarten: One Drop, Rockers, Steppers")
od = [p for p in dub if p["spielart"] == "One Drop"]
pruef(od and all(not p["muster"][1]["spuren"][0][0] and p["muster"][1]["spuren"][0][8] for p in od), "One Drop: die Eins bleibt leer, die Kick fällt auf die Drei")
pruef(all(p["titel"][1] == "Riddim" and p["titel"][3] == "Echo-Loch" and p["titel"][10] == "Drum & Bass" and p["titel"][4] == "Version" for p in dub),
      "die Variationen heißen wie Dub-Versionen (Riddim, Version, Echo-Loch, Drum & Bass …)")
pruef(all(not any(p["muster"][5]["spuren"][0][:32]) and any(p["muster"][5]["spuren"][4][:32]) for p in dub), "„Version 2“: die Kick fällt heraus, der Bass bleibt")
pruef(all(not any(p["muster"][3]["spuren"][0][:32]) and not any(p["muster"][3]["spuren"][4][:16]) for p in dub), "Echo-Loch: alles bricht weg, der Bass kommt erst im zweiten Takt")
pruef(all("g:dly_fb" in p["muster"][3]["auto"] and "p:6:dly" in p["muster"][3]["auto"] for p in dub), "Echo-Loch: Echo-Fahne (Rückkopplung hoch) und Echo-Wurf auf dem Skank")
pruef(all("g:filter" in p["muster"][12]["auto"] and min(p["muster"][12]["auto"]["g:filter"].values()) < 0.3 for p in dub), "Filter-Fahrt: der Tiefpass geht über zwei Takte auf")
pruef(all(p["spuren"][4]["p"]["dly"] == 0 and p["spuren"][4]["p"]["rev"] <= 0.05 for p in dub), "der Sub-Bass bleibt trocken – die Echos gehören Skank, Rim und Melodica")
pruef(all(not any(s_ and s_[0] >= 80 and k % 16 in (4, 12) for mu in p["muster"][:13] for k, s_ in enumerate(mu["spuren"][1][:32])) for p in dub),
      "die Rim schlägt nie laut auf Zwei und Vier (das wäre Downtempo oder Hip-Hop)")
pruef(all(any(w in (p["spuren"][7].get("eigen") or "").lower() for w in ("sirene", "federhall", "echo tropfen", "bandstopp", "sog")) for p in dub
          if p["spuren"][7]["name"] == "Dub-FX" and "Dub-FX" not in p["ausreisser"]),
      "Effekte des Dub-Mischers: Sirene, Federhall, Echo-Tropfen, Bandstopp")
pruef(all(p["form"] in [n for n, _ in generator.FORM_VORRAT["dub"]] for p in dub) and sum(p["form"] == "Platte und Version" for p in dub) >= 6,
      "eigene Ketten-Folgen, am häufigsten „Platte und Version“")
pruef(all(generator.erzeugen("Dub", saat=7000 + s)["muster"] == generator.erzeugen("Dub", saat=7000 + s, form="Sitzung")["muster"] for s in range(5)),
      "der Mischer hängt nur an der Saat – nicht an der Liedform")

print("4. Profile, Mastering, GENRES.md")
md = open(os.path.join(os.path.dirname(HIER), "GENRES.md"), encoding="utf-8").read()
pruef(all(s in genres.PROFILE for s in generator.STIL_NAMEN), "jeder Stil hat ein Profil mit Pflicht und Verboten")
pruef(all(generator.STILE[s].get("mastering") and generator.erzeugen(s, saat=1)["mastering"] == generator.STILE[s]["mastering"] for s in generator.STIL_NAMEN),
      "jeder Stil nennt ein Mastering-Profil (STILE[…][\"mastering\"], im Projekt p[\"mastering\"])")
pruef(all(f"## {s}" in md for s in generator.STIL_NAMEN), "GENRES.md beschreibt jeden Stil")

print(f"({time.time() - t0:.1f} s)")
if fehler:
    print(f"Genre-Identität: {len(fehler)} Fehler")
    sys.exit(1)
print("Genre-Identität: alles in Ordnung")
