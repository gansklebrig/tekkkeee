#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Eingängigkeit (ab 1.40): die Messung selbst, die Haken der Bibliothek, die Auswahl des besten Kandidaten, der Hook im Lied.

  1. Die Messung unterscheidet: ein Haken mit Gesicht schlägt gleichmäßige Achtel über den Dreiklang, einen einzelnen Ton und
     eine wahllose Linie.
  2. Die neuen Haken: lesbar, eindeutige Namen, Akkordtöne auf den Vierteln, jeder hat einen Rhythmus mit Gesicht.
  3. Auswahl: fest je Saat (gleiche Saat = gleicher Track), besser als ohne Auswahl, und die Vielfalt bleibt.
  4. Je Stil: Eingängigkeit des gewürfelten Hooks über der Schwelle.
  5. Der Hook im Lied: das Intro deutet ihn an (leise, nur der Kopf), der Breakdown hält seine Töne auf seinen Einsätzen,
     der Aufbau teast ihn (ab 1.76).
Ohne Ton, ohne Zynthian."""
import json
import os
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
os.environ.setdefault("TM_DATEN", tempfile.mkdtemp(prefix="tekk-ohrwurm-"))
import generator as g  # noqa: E402
import melodie  # noqa: E402
import ohrwurm  # noqa: E402

fehler = 0
N = int(sys.argv[1]) if len(sys.argv) > 1 else 14


def pruef(ok, text):
    global fehler
    print(("  ✓ " if ok else "  ✗ ") + text)
    fehler += 0 if ok else 1


def noten(text):
    m = melodie.Motiv("probe", text, "hook")
    einer = [{"p": p, "d": d, "s": s, "c": c} for p, d, s, c, *_ in m.noten]
    if m.takte >= 4:
        return einer
    raus = []
    for t in range(0, 4, m.takte):                         # (über vier Takte wiederholt)
        raus += [dict(n, p=n["p"] + 16 * t) for n in einer]
    return raus


print("1. Die Messung unterscheidet")
haken = ohrwurm.werte(noten("3 . 3 5 | 7 . 7 5 | 3 . 3 2 | 1 . . . | 3 . 3 5 | 7 . 7 5 | 3 . . . | . . . ."), 64, "Lead-Hook")
achtel = ohrwurm.werte(noten("1 . 3 . | 5 . 3 . | 1 . 3 . | 5 . 3 ."), 64, "Lead-Hook")
ein_ton = ohrwurm.werte(noten("1 . . . | . . . . | . . . . | . . 1 ."), 64, "Lead-Hook")
wild = ohrwurm.werte(noten("1 . 9 . | . 4 . 13 | 2 . . 11 | . 6 . . | . 12 . 3 | 7 . . . | . 10 2 . | . . 13 . | 4 . . 9 | . . 1 . | 11 . . . | . 6 . 2 | . 9 . . | 13 . 4 . | . . 7 . | . 2 . ."), 64, "Lead-Hook")
pruef(haken["punkte"] > achtel["punkte"] + 0.03, f"Haken mit Gesicht {haken['punkte']:.2f} > gleichmäßige Achtel {achtel['punkte']:.2f}")
pruef(haken["profil"] > achtel["profil"] + 0.15, f"… vor allem im Rhythmus-Profil ({haken['profil']:.2f} gegen {achtel['profil']:.2f})")
pruef(achtel["punkte"] > ein_ton["punkte"] + 0.05, f"Achtel-Dreiklang {achtel['punkte']:.2f} > ein einzelner Ton {ein_ton['punkte']:.2f}")
pruef(haken["punkte"] > wild["punkte"] + 0.25, f"wahllose Linie fällt durch ({wild['punkte']:.2f}): kein Rhythmus kehrt wieder, Sprünge, kein Kopf")
pruef(all(0.0 <= v <= 1.0 for w in (haken, achtel, ein_ton, wild) for v in w.values()), "alle Werte liegen zwischen 0 und 1")

print("2. Die neuen Haken")
alt = {m.name for fam, liste in melodie._B.items() for m in [melodie.Motiv(n, t, typ) for n, typ, t in liste]}
namen, schwach, viertel = [], [], []
for fam, liste in ohrwurm.HAKEN.items():
    for name, typ, text in liste:
        m = melodie.Motiv(name, text, typ)
        namen.append(name)
        if m.laenge not in (16, 32, 64, 128):
            schwach.append(f"{name}: Länge {m.laenge}")
        ab = [b[0] - a[0] for a, b in zip(m.noten, m.noten[1:])]
        if len(set(ab)) < 2:
            schwach.append(f"{name}: gleichmäßig")
        v = [n for n in m.noten if n[0] % 4 == 0]
        if v and sum(1 for n in v if n[3] == 0 and n[2] % 7 in (0, 2, 4)) / len(v) < 0.85:
            viertel.append(name)
pruef(len(namen) >= 50 and len(set(namen)) == len(namen) and not set(namen) & alt, f"{len(namen)} neue Haken, alle Namen eindeutig")
pruef(not schwach, f"jeder Haken ist lesbar und hat einen Rhythmus mit Gesicht {schwach[:3]}")
pruef(not viertel, f"Akkordtöne auf den Vierteln {viertel[:4]}")
pruef(all(any(m.name == n for m in melodie.BIBLIOTHEK[fam]) for fam, liste in ohrwurm.HAKEN.items() for n, _, _ in liste), "die Haken stehen in der Bibliothek der Melodie-Engine")

print("3. Auswahl des besten Kandidaten")
a, b = g.erzeugen("Tekk", saat=4711), g.erzeugen("Tekk", saat=4711)
pruef(json.dumps(a["muster"], sort_keys=True) == json.dumps(b["muster"], sort_keys=True) and a["melodie"] == b["melodie"], "gleiche Saat = gleicher Track")
pruef(isinstance(a["melodie"].get("punkte"), float) and 0.5 < a["melodie"]["punkte"] <= 1.0, f"der Messwert steht im Projekt ({a['melodie'].get('punkte')})")
STILE = g.STIL_NAMEN
mit = {s: [ohrwurm.messen(g.erzeugen(s, saat=k)) for k in range(1, N + 1)] for s in STILE}
motive = {s: [g.erzeugen(s, saat=k)["melodie"]["motiv"] for k in range(1, N + 1)] for s in ("Tekk", "Psytrance", "Dark Psy", "Ambient-Techno")}
vor = ohrwurm.KANDIDATEN
ohrwurm.KANDIDATEN = 1
ohne = {s: [ohrwurm.messen(g.erzeugen(s, saat=k)) for k in range(1, N + 1)] for s in STILE}
ohrwurm.KANDIDATEN = vor


def mittel(d, key="punkte"):
    v = [w[key] for liste in d.values() for w in liste if w.get(key) is not None]
    return sum(v) / len(v)


pruef(mittel(mit) > mittel(ohne) + 0.01, f"mit Auswahl {mittel(mit):.3f} > ein Kandidat {mittel(ohne):.3f}")
pruef(mittel(mit, "profil") > mittel(ohne, "profil"), f"Rhythmus-Profil mit Auswahl {mittel(mit, 'profil'):.3f} > {mittel(ohne, 'profil'):.3f}")
for s, liste in motive.items():
    oft = max(liste.count(x) for x in set(liste))
    pruef(len(set(liste)) >= 5 and oft <= 0.45 * N, f"{s}: die Vielfalt bleibt ({len(set(liste))} verschiedene Motive in {N} Würfen, das häufigste {oft}×)")

print("4. Je Stil")
for s in STILE:
    m_ = sum(w["punkte"] for w in mit[s]) / N
    schlecht = min(w["punkte"] for w in mit[s])
    pruef(m_ >= 0.84 and schlecht >= 0.6, f"{s}: Eingängigkeit im Mittel {m_:.2f} (≥ 0,84), schwächster Wurf {schlecht:.2f} (≥ 0,6)")

print("5. Der Hook im Lied")
angedeutet = leise = nur_kopf = halt = halt_auf = 0
for s in ("Tekk", "Hardtekk", "Ambient-Techno", "Downtempo", "Techno", "Acid"):
    for k in range(1, N + 1):
        p = g.erzeugen(s, saat=k)
        m0, m2, m3 = p["muster"][0], p["muster"][2], p["muster"][3]
        mel0 = {i: x for i, x in enumerate(m0["spuren"][5]) if x}
        hook = {i: x for i, x in enumerate(m2["spuren"][5]) if x}
        if mel0 and hook and (m0.get("tlen") or [0] * 8)[5] == 64 and max(mel0) < 16:
            angedeutet += 1
            leise += max(x[0] for x in mel0.values()) < max(x[0] for x in hook.values())
            nur_kopf += set(mel0) <= {i for i in hook if i < 16} or len(set(mel0) & set(hook)) >= len(mel0) - 1
        mel3 = {i: x for i, x in enumerate(m3["spuren"][5]) if x}
        if mel3 and hook and 3 in (p.get("gehalten") or [3]):
            halt += 1
            halt_auf += len(set(mel3) & set(hook)) >= 0.5 * len(mel3)
pruef(angedeutet >= 2 * N, f"das Intro deutet den Hook an ({angedeutet} von {6 * N} Würfen – nur wo das Intro sonst keine Melodie hätte)")
pruef(leise == angedeutet and nur_kopf >= 0.9 * angedeutet, f"… leise ({leise}) und nur mit dem Kopf des Hooks ({nur_kopf})")
pruef(halt and halt_auf >= 0.7 * halt, f"Breakdown: die gehaltenen Töne sitzen auf den Einsätzen des Hooks ({halt_auf} von {halt})")
# Die Wellen beginnen mit der ganzen Linie oder gar nicht (musikalisch); die Psy-Familie deutet seit 1.49 wieder an – die
# Ursache der lauten Intros lag im Mastering, nicht in der Andeutung (tests/liedteil_test.py hält die Lautheit fest).
ohne_andeutung = [(s, k) for s in ("Synthwave", "Darkwave") for k in range(1, N + 1)
                  if (lambda m0: any(m0["spuren"][5]) and (m0.get("tlen") or [0] * 8)[5] == 64 and max(i for i, x in enumerate(m0["spuren"][5]) if x) < 14)(g.erzeugen(s, saat=k)["muster"][0])]
pruef(not ohne_andeutung, f"die Wellen: keine Andeutung im Intro (sie beginnen mit der ganzen Linie oder gar nicht) {ohne_andeutung[:3]}")
mit_andeutung = sum(1 for s in ("Psytrance", "Dark Psy", "Psycore", "Hi-Tech", "Psy-Bounce") for k in range(1, N + 1)
                    if (lambda m0: any(m0["spuren"][5]) and (m0.get("tlen") or [0] * 8)[5] == 64 and max(i for i, x in enumerate(m0["spuren"][5]) if x) < 14)(g.erzeugen(s, saat=k)["muster"][0]))
pruef(mit_andeutung >= 1, f"Psy-Familie: das Intro deutet wieder an (ab 1.49, {mit_andeutung} von {5 * N} Würfen)")
# 1.75: Der Aufbau teast den Hook. Gemessen (12 Stile x 10 Würfe) war das Thema vorher in 14 % der Aufbau-Variationen zu
# erkennen und im Drop in 91 % – im Aufbau lief also etwas, das sonst nirgends im Lied vorkommt. Jetzt steht im ersten Takt
# des Aufbaus ein Takt des Hooks, im zweiten steigt er durch den Akkord; gemessen sind es 61 %. Geprüft wird mit Abstand zur
# Messung (≥ 40 %), damit der Test nicht an einzelnen Würfen hängt.
auf_da, auf_n = 0, 0
for stil in ("Dark Psy", "Psycore", "Hi-Tech", "Tekk", "Techno", "Synthwave", "Hip-Hop", "Dubstep"):
    for k in range(1, N + 1):
        pr = g.erzeugen(stil, saat=3000 + k)
        m2 = pr["muster"][2]
        hook2 = {i: x for i, x in enumerate(m2["spuren"][5][:(m2.get("tlen") or [0] * 8)[5] or m2["len"]]) if x}
        for platz in (9, 12):
            mu = pr["muster"][platz]
            mel = {i: x for i, x in enumerate(mu["spuren"][5][:(mu.get("tlen") or [0] * 8)[5] or mu["len"]]) if x}
            if len(mel) < 2 or not hook2:
                continue
            auf_n += 1
            auf_da += 1 if melodie._hook_da(mel, hook2) else 0
pruef(auf_n and auf_da >= 0.4 * auf_n, f"der Aufbau teast den Hook ({auf_da} von {auf_n} Aufbau-Variationen, Grenze 40 %)")

# 1.78: Die Haupt-Groove-Plätze tragen den Keim des Hooks. Bis 1.77 standen sie fast immer ganz leer (gemessen 12 von 12
# Würfen in Dark Psy, Techno, Dub und Darkwave), und das Thema lief nur über 57 % der gespielten Takte.
keim_da, keim_n, keim_dicht = 0, 0, []
for stil in ("Dark Psy", "Techno", "Tekk", "Synthwave", "Hip-Hop", "Downtempo"):
    for k in range(1, N + 1):
        pr = g.erzeugen(stil, saat=5000 + k)
        m2 = pr["muster"][2]
        hook2 = {i: x for i, x in enumerate(m2["spuren"][5][:(m2.get("tlen") or [0] * 8)[5] or m2["len"]]) if x}
        for platz in (1, 4):
            mu = pr["muster"][platz]
            mel = {i: x for i, x in enumerate(mu["spuren"][5][:(mu.get("tlen") or [0] * 8)[5] or mu["len"]]) if x}
            keim_n += 1
            if len(mel) >= 2 and hook2:
                keim_da += 1
                keim_dicht.append(len(mel) / max(1.0, ((mu.get("tlen") or [0] * 8)[5] or mu["len"]) / 16.0))
voll_dicht = []
for stil in ("Dark Psy", "Techno", "Tekk", "Synthwave", "Hip-Hop", "Downtempo"):
    for k in range(1, N + 1):
        mu = g.erzeugen(stil, saat=5000 + k)["muster"][2]
        L_ = (mu.get("tlen") or [0] * 8)[5] or mu["len"]
        voll_dicht.append(sum(1 for x in mu["spuren"][5][:L_] if x) / max(1.0, L_ / 16.0))
pruef(keim_n and keim_da >= 0.75 * keim_n, f"die Haupt-Groove-Plätze tragen eine Melodie ({keim_da} von {keim_n})")
pruef(keim_dicht and sum(keim_dicht) / len(keim_dicht) < sum(voll_dicht) / len(voll_dicht),
      f"… und bleiben dünner als der volle Teil ({sum(keim_dicht) / len(keim_dicht):.1f} gegen {sum(voll_dicht) / len(voll_dicht):.1f} Anschläge je Takt)")

d = g.erzeugen("Dub", saat=5)
pruef(not any(d["muster"][0]["spuren"][5]) or (d["muster"][0].get("tlen") or [0] * 8)[5] != 64 or max(i for i, x in enumerate(d["muster"][0]["spuren"][5]) if x) >= 16,
      "Dub: das Intro gehört dem Riddim (keine Andeutung)")

print("Eingängigkeit: " + ("alles in Ordnung" if not fehler else f"{fehler} Fehler"))
sys.exit(1 if fehler else 0)
