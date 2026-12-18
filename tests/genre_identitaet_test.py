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

print("3. Dub (neu in 1.35): Riddim-Sammlung, Spielarten, Mischpult")
import dub as dub_  # noqa: E402
import modell  # noqa: E402
dub = [generator.erzeugen("Dub", saat=7000 + s, art=a) for s in range(20) for a in ("Klassisch", "Instrumente")]
pruef({p["spielart"] for p in dub} == set(dub_.SPIELART_NAMEN) and len(dub_.SPIELART_NAMEN) == 4, "vier Spielarten: Roots, Steppers, Ethno-Dub, Digital")
pruef(len(dub_.RIDDIMS) >= 16 and len(set(dub_.RIDDIM_NAMEN)) == len(dub_.RIDDIMS) and all(sum(sa in rd["arten"] for rd in dub_.RIDDIMS) >= 4 for sa in dub_.SPIELART_NAMEN),
      f"die Riddim-Sammlung: {len(dub_.RIDDIMS)} ausgeschriebene Riddims, je Spielart mindestens vier")


def _luft(rd):
    b = dub_.bass(rd, "Moll")
    return 1 - len({j for k, s_ in b.items() for j in range(k, min(32, k + s_[2]))}) / 32.0


pruef(all(_luft(rd) >= 0.25 for rd in dub_.RIDDIMS), "jeder Riddim atmet: mindestens ein Viertel des Basses ist Pause")
pruef(all(any(k % 16 == 0 or k % 16 == 2 for k in dub_.bass(rd, "Moll")) and all(0 < s_[2] <= 8 for s_ in dub_.bass(rd, "Moll").values()) for rd in dub_.RIDDIMS),
      "jeder Riddim setzt am Taktanfang an; kein Ton länger als eine halbe Note")
pruef(all(p["riddim"] in dub_.RIDDIM_NAMEN and p["spielart"] in next(rd for rd in dub_.RIDDIMS if rd["name"] == p["riddim"])["arten"] for p in dub),
      "jeder Wurf spielt einen Riddim der Sammlung, der zu seiner Spielart gehört")
pruef(len({p["riddim"] for p in dub}) >= 10, f"die Würfe nutzen die Sammlung breit ({len({p['riddim'] for p in dub})} verschiedene Riddims in 40 Würfen)")


def _bass_gleich(p):
    rd = next(x for x in dub_.RIDDIMS if x["name"] == p["riddim"])
    soll = dub_.bass(rd, p["skala"])
    ist = {k: s_ for k, s_ in enumerate(p["muster"][1]["spuren"][4][:32]) if s_}
    return set(ist) == set(soll) and all(ist[k][1] == soll[k][1] and ist[k][2] == soll[k][2] for k in soll)


pruef(all(_bass_gleich(p) for p in dub if "Langer Atem" not in p["bau"] and "Luftloch" not in p["bau"]),
      "der Bass im Riddim ist Ton für Ton die Figur aus der Sammlung (nichts würfelt daran herum)")
pruef(all(122 <= p["g"]["bpm"] <= 152 and dub_.TEMPO[p["spielart"]][0] <= p["g"]["bpm"] <= dub_.TEMPO[p["spielart"]][1] for p in dub),
      "Tempo 124–150 (in Vierteln gezählt), je Spielart ihr Bereich")
od = [p for p in dub if next(rd for rd in dub_.RIDDIMS if rd["name"] == p["riddim"])["kick"] == "onedrop" and "Luftloch" not in p["bau"]]
pruef(od and all(not p["muster"][1]["spuren"][0][0] and p["muster"][1]["spuren"][0][8] for p in od), "One Drop: die Eins bleibt leer, die Kick fällt auf die Drei")
stp = [p for p in dub if next(rd for rd in dub_.RIDDIMS if rd["name"] == p["riddim"])["kick"] == "steppers" and "Luftloch" not in p["bau"]]
pruef(stp and all(all(p["muster"][1]["spuren"][0][k] for k in range(0, 32, 4)) for p in stp), "Steppers: die Kick auf jeder Viertel")


def _skank_stimmt(p):
    st = set(modell.SKALEN[p["skala"]])
    return all({(s_[1]) % 12, (s_[1] + 3) % 12, (s_[1] + 7) % 12} <= st for mu in p["muster"][:13] for s_ in mu["spuren"][6][:32] if s_)


pruef(all(_skank_stimmt(p) for p in dub), "der Skank (Moll-Dreiklang als ein Klang) bleibt mit allen drei Tönen in der Tonleiter – auch über Dur-Akkorden")
pruef(all(p["akkorde"].get("fest") and p["akkorde"]["n"] * p["akkorde"]["schritte"] == 32 for p in dub), "die Akkordfolge des Riddims ist genau ein Muster lang (ein oder zwei Akkorde je zwei Takte)")
pruef(all(not p["muster"][1]["auto"] and not p["muster"][2]["auto"] for p in dub), "Riddim und Vokal bleiben trocken – kein gestreuter Wurf")
pruef(all("p:6:dly" in p["muster"][4]["auto"] and min(int(k) for k, v in p["muster"][4]["auto"]["p:6:dly"].items() if v > 0.9) >= 24 for p in dub
          if any(p["muster"][4]["spuren"][6][:32]) and "Luftloch" not in p["bau"]),
      "Version: der Echo-Wurf sitzt am Phrasenende (letzter Skank), nicht irgendwo")
pruef(all(any(v_[0] == 1 and v_[1] == 4 for v_ in zip(p["kette"], p["kette"][1:])) for p in dub),
      "Liedformen: auf den Riddim folgt die Version mit dem Wurf (Phrasenende)")
pruef(all(8 <= len(p["kette"]) <= 16 for p in dub), "höchstens 16 Ketten-Einträge je Lied")
rt = [p for p in dub if p["spielart"] == "Roots" and "Langer Atem" not in p["bau"]]
pruef(rt and all(max((s_[6] for s_ in p["muster"][1]["spuren"][1][:32] if s_ and s_[0] >= 100), default=0) >= 8
                 and all(not s_ or s_[6] == 0 for s_ in p["muster"][1]["spuren"][0][:32]) for p in rt),
      "Roots: die Kick sitzt, die Rim auf der Drei liegt hörbar dahinter (Mikro-Versatz)")
eth = [p for p in dub if p["spielart"] == "Ethno-Dub"]
WELT = ("tabla", "darbuka", "djembe", "udu", "conga", "rahmentrommel", "bobobo", "maultrommel", "shehnai", "sitar", "panflöte", "altflöte", "flöte", "okarina", "kalimba",
        "mbira", "balafon", "handpan", "zungentrommel", "dan tranh", "koto", "didgeridoo", "tanpura", "gong", "klangschale", "nepal", "ozeantrommel", "shaker", "cabasa")
pruef(eth and all(sum(any(w in (p["spuren"][t_].get("eigen") or "").lower() for w in WELT) for t_ in (1, 2, 3, 5, 7)) >= 2 for p in eth),
      "Ethno-Dub: mindestens zwei Stimmen sind Klänge der Familie „Welt“ (Handtrommel, Shaker, Flöte, Sitar, Bordun …)")
pruef(all(p["g"].get("dly_art") == 1 for p in dub), "Dub spielt über das Bandecho")
pruef(all(p["titel"][1] == "Riddim" and p["titel"][3] == "Echo-Loch" and p["titel"][10] == "Drum & Bass" and p["titel"][4] == "Version" for p in dub),
      "die Variationen heißen wie Dub-Versionen (Riddim, Version, Echo-Loch, Drum & Bass …)")
pruef(all(not any(p["muster"][5]["spuren"][0][:32]) and any(p["muster"][5]["spuren"][4][:32]) for p in dub), "„Version 2“: die Kick fällt heraus, der Bass bleibt")
pruef(all(not any(p["muster"][3]["spuren"][0][:32]) and not any(p["muster"][3]["spuren"][4][:16]) for p in dub), "Echo-Loch: alles bricht weg, der Bass kommt erst im zweiten Takt")
pruef(all("g:dly_fb" in p["muster"][3]["auto"] and "p:6:dly" in p["muster"][3]["auto"] for p in dub), "Echo-Loch: Echo-Fahne (Rückkopplung hoch) und Echo-Wurf auf dem Skank")
pruef(all("g:filter" in p["muster"][12]["auto"] and min(p["muster"][12]["auto"]["g:filter"].values()) < 0.3 for p in dub), "Filter-Fahrt: der Tiefpass geht über zwei Takte auf")
pruef(all(p["spuren"][4]["p"]["dly"] == 0 and p["spuren"][4]["p"]["rev"] <= 0.05 for p in dub), "der Sub-Bass bleibt trocken – die Echos gehören Skank, Rim und Melodica")
pruef(all(not any(s_ and s_[0] >= 80 and k % 16 in (4, 12) for mu in p["muster"][:13] for k, s_ in enumerate(mu["spuren"][1][:32])) for p in dub),
      "die Rim schlägt nie laut auf Zwei und Vier (das wäre Downtempo oder Hip-Hop)")
pruef(all(any(w in (p["spuren"][7].get("eigen") or "").lower() for w in ("sirene", "federhall", "echo tropfen")) for p in dub
          if p["spuren"][7]["name"] == "Dub-FX" and "Dub-FX" not in p["ausreisser"]),
      "Effekte des Dub-Mischers: Sirene, Federhall, Echo-Tropfen")
pruef(all(p["form"] in [n for n, _ in generator.FORM_VORRAT["Dub"]] for p in dub) and sum(p["form"] == "Platte und Version" for p in dub) >= 6,
      "eigene Ketten-Folgen, am häufigsten „Platte und Version“")
pruef(all(generator.erzeugen("Dub", saat=7000 + s)["muster"] == generator.erzeugen("Dub", saat=7000 + s, form="Sitzung")["muster"] for s in range(5)),
      "der Mischer hängt nur an der Saat – nicht an der Liedform")

print("4. Profile, Mastering, GENRES.md")
md = open(os.path.join(os.path.dirname(HIER), "GENRES.md"), encoding="utf-8").read()
pruef(all(s in genres.PROFILE for s in generator.STIL_NAMEN), "jeder Stil hat ein Profil mit Pflicht und Verboten")
pruef(all(generator.STILE[s].get("mastering") and generator.erzeugen(s, saat=1)["mastering"] == generator.STILE[s]["mastering"] for s in generator.STIL_NAMEN),
      "jeder Stil nennt ein Mastering-Profil (STILE[…][\"mastering\"], im Projekt p[\"mastering\"])")
pruef(all(f"## {s}" in md for s in generator.STIL_NAMEN), "GENRES.md beschreibt jeden Stil")

print("5. Geschärft in 1.41: Dub-Techno-Akkord, Klang-Vorräte, Instrumente im Vordergrund")
import schliff  # noqa: E402
dt = [generator.erzeugen("Dub-Techno", saat=8000 + s) for s in range(30)]


def _akkord_je_takt(p):
    sp = p["muster"][2]["spuren"][6][:32]
    return [sum(1 for k in range(16 * t, 16 * t + 16) if sp[k]) for t in (0, 1)], [k % 16 for k in range(32) if sp[k]]


voll = [_akkord_je_takt(p) for p in dt if p["spuren"][6]["name"] == "Akkord"]
dicht = sum(1 for je, _ in voll if sum(je) >= 3)
pruef(len(voll) >= 20 and dicht >= 0.75 * len(voll) and all(sum(je) >= 1 for je, _ in voll),
      f"Dub-Techno: der Akkord ist der Puls – im vollen Teil mindestens drei Schläge in zwei Takten ({dicht} von {len(voll)} Würfen; der Rest: Bauart „Frage und Antwort“/Luftloch)")
pruef(all(k % 4 != 0 for _, wo in voll for k in wo), "… und immer neben dem Schlag (nie auf einem Viertel)")
roh = [generator.stab_ruhig(__import__("random").Random(s), 3) for s in range(60)]
pruef(all(sum(1 for k in x if k < 16) >= 2 and all(k % 4 for k in x) and any(v[0] >= 100 for v in x.values()) and any(v[0] < 100 for v in x.values()) for x in roh),
      "die Figur selbst: je Takt mindestens zwei Schläge, einer betont, die anderen leiser (so schaukelt das Echo)")
fremd_bass = [p["spuren"][4].get("eigen") for p in dt if any(w in (p["spuren"][4].get("eigen") or "") for w in ("Kontrabass", "Jazzbass")) and "Bass" not in p["ausreisser"]]
pruef(not fremd_bass, f"Dub-Techno: kein Kontrabass, kein Jazzbass (tief und rund) {fremd_bass[:2]}")
fremd_mel = [p["spuren"][5].get("eigen") for p in dt if (p["spuren"][5].get("eigen") or "").startswith("frei/blas ") and p["spuren"][5]["name"] not in p["ausreisser"]]
pruef(not fremd_mel, f"Dub-Techno: keine Solo-Bläser als Melodie {fremd_mel[:2]}")
kurz = []
for stil_ in ("Ambient-Techno", "Tekk", "Techno", "Synthwave", "Psytrance"):
    for art_ in ("Orchester", "Instrumente", "Verträumt"):
        for s in range(12):
            p = generator.erzeugen(stil_, saat=8100 + s, art=art_)
            e_ = p["spuren"][6].get("eigen") or ""
            if p["spuren"][6]["name"] == "Fläche" and (" kurz" in e_ or "Pizzicato" in e_):
                kurz.append((stil_, art_, e_))
pruef(not kurz, f"eine Fläche ist nie eine kurz angerissene Aufnahme {kurz[:2]}")
for stil_ in ("Tekk", "Techno", "Psytrance", "Dark Psy", "Psy-Bounce", "Hardtekk"):
    pruef(schliff.TRIMM_S[stil_]["lead"] >= schliff.TRIMM[stil_].get("lead", 0.0) + 4.0,
          f"{stil_}: eine Aufnahme als Melodie steht {schliff.TRIMM_S[stil_]['lead'] - schliff.TRIMM[stil_].get('lead', 0.0):.1f} dB weiter vorn als der Ausgleich des Synths")
lauter = []
for stil_ in ("Tekk", "Psytrance", "Dark Psy"):
    for s in range(8):
        k_, i_ = generator.erzeugen(stil_, saat=8200 + s), generator.erzeugen(stil_, saat=8200 + s, art="Instrumente")
        if i_["spuren"][5]["p"].get("typ", 0) < 0.5:
            lauter.append(i_["spuren"][5]["p"]["vol"] / max(0.01, i_["spuren"][0]["p"]["vol"]))
pruef(lauter and sum(lauter) / len(lauter) >= 0.45, f"Instrumente: die Melodie-Aufnahme steht im Mittel bei {sum(lauter) / max(1, len(lauter)):.2f} des Kick-Pegels (vorher um 0,3)")

# ------------------------------------------------------------------------------------------------------
# Die Liste in generator.HALBZEIT_SNARE_BLEIBT muss zum Verbot in genres.py passen: wo die Halbtakt-Snare
# verboten ist, darf die Halbzeit die Snare nicht mitnehmen (sonst steht sie genau auf der Drei).
verbietet = {stil for stil, pr in genres.PROFILE.items() if any(t == "Halbtakt-Snare" for t, _ in pr.get("verbote", []))}
pruef(verbietet and verbietet == set(generator.HALBZEIT_SNARE_BLEIBT),
      f"die Halbzeit lässt die Snare genau dort stehen, wo das Genre die Halbtakt-Snare verbietet ({', '.join(sorted(verbietet))})")

print(f"({time.time() - t0:.1f} s)")
if fehler:
    print(f"Genre-Identität: {len(fehler)} Fehler")
    sys.exit(1)
print("Genre-Identität: alles in Ordnung")
