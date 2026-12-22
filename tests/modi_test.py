#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tonleitern, Modi und Teile ohne Melodie (ab 1.66) – ohne Ton, nur der Würfel.

  1. Die Leitern: jede liefert gültige Stufen (aufsteigend, im Oktavraum, mit Grundton), jede hat einen Anzeigenamen und einen
     Finsternis-Wert, und Stufen, Akkordtöne und Halbtöne passen zusammen.
  2. Die Melodie-Regeln halten: in jeder Leiter liegen die betonten Töne auf Akkordtönen, und keine Melodie reibt im Halbton
     gegen den Bass – auch nicht in Lokrisch (verminderte Quinte), Doppelharmonisch (zwei übermäßige Sekunden) und Ganzton.
  3. Die Gewichtstabelle: jeder Stil kennt mindestens drei Leitern, hält die Verbote und Pflichten seines Genres ein
     (genres.py) und würfelt in 60 Würfen mehr als eine.
  4. Der Charakter zieht messbar: dunkle, wilde Charaktere bekommen finsterere Leitern als helle, ruhige.
  5. Teile ohne Melodie: sie kommen vor, liegen nie im Drop oder Aufbau, nie zwei hintereinander, und nie bleibt ein Wurf ganz
     ohne Melodie. Die Regie macht daraus Stille (Pegel 0), nicht nur „leiser“.
  6. Tonart und Modus überstehen Speichern und Laden, und der Grundton bleibt vom Umbau unberührt.
"""
import os
import statistics
import time
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
import charakter                                                   # noqa: E402
import generator                                                   # noqa: E402
import genres                                                      # noqa: E402
import melodie                                                     # noqa: E402
import modell as M                                                 # noqa: E402
import regie                                                       # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


NEU = ("Lokrisch", "Doppelharmonisch", "Ganzton", "Mixolydisch")   # die Leitern, die es bis 1.65 nicht gab

print("1. Die Leitern")
for name, st in M.SKALEN.items():
    pruef(st and st[0] == 0 and list(st) == sorted(st) and len(set(st)) == len(st) and all(0 <= x < 12 for x in st),
          f"{name}: {len(st)} gültige Stufen {tuple(st)}")
pruef(all(n in M.SKALEN for n in NEU), f"neu dabei: {', '.join(NEU)}")
pruef(M.SKALEN["Lokrisch"] == [0, 1, 3, 5, 6, 8, 10] and M.SKALEN["Doppelharmonisch"] == [0, 1, 4, 5, 7, 8, 11]
      and M.SKALEN["Ganzton"] == [0, 2, 4, 6, 8, 10] and M.SKALEN["Hijaz"] == [0, 1, 4, 5, 7, 8, 10],
      "Lokrisch, Doppelharmonisch, Ganzton und Phrygisch-Dominant (Hijaz) stehen mit den richtigen Stufen da")
pruef(all(isinstance(M.finsternis(n), float) and 0.0 <= M.finsternis(n) <= 1.0 for n in M.SKALEN), "jede Leiter hat einen Finsternis-Wert 0 … 1")
pruef(M.skala_text("Hijaz") == "Phrygisch-Dominant" and M.skala_text("Harmonisch") == "Harmonisch Moll" and M.skala_text("Moll") == "Moll",
      "die Anzeigenamen: „Hijaz“ heißt im Bild „Phrygisch-Dominant“")
pruef(M.tonart_text({"grundton": 6, "skala": "Hijaz"}) == "Fis Phrygisch-Dominant",
      f"Statusleiste und Wurfkarte nennen den Modus: {M.tonart_text({'grundton': 6, 'skala': 'Hijaz'})}")
# Stufen, Akkordtöne und Halbtöne müssen zusammenpassen: der Dreiklang über dem Grundton sind die Stufen 0, 2 und 4
for name in M.SKALEN:
    if name == "Chromatisch":
        continue
    drei = {melodie.halbton(s, 0, name) % 12 for s in (0, 2, 4)}
    pruef(drei == melodie.akkord_toene(0, name), f"{name}: Stufen 0/2/4 = Akkordtöne {sorted(drei)}")
    pruef(melodie.halbton(7, 0, name) == 12 and melodie.halbton(-7, 0, name) == -12, f"{name}: Stufe 8 ist die Oktave")

print("2. Die Melodie-Regeln halten in jeder Leiter")
werte = {}
for name in M.SKALEN:
    if name == "Chromatisch":
        continue
    m = []
    for i, stil in enumerate(("Dark Psy", "Psycore", "Hi-Tech", "Tekk", "Techno", "Ambient-Techno")):
        for saat in range(1, 5):
            p = generator.erzeugen(stil, saat=900 + saat + 7 * i, skala=name)
            if (p.get("melodie") or {}).get("zitat"):
                continue
            pruef_ = melodie.messen(p)
            if pruef_.get("akkord_betont") is not None:
                m.append(pruef_)
    werte[name] = m
    if not m:
        continue
    betont = statistics.mean(x["akkord_betont"] for x in m)
    reibung = statistics.mean(x["reibung"] for x in m if x.get("reibung") is not None)
    begr = statistics.mean(x["begruendet"] for x in m if x.get("begruendet") is not None)
    pruef(betont >= 0.9, f"{name}: betonte Töne auf Akkordtönen ({betont:.0%})")
    pruef(begr >= 0.95, f"{name}: jede Note hat einen Grund ({begr:.0%})")
    pruef(reibung <= (0.05 if name in genres._DUNKLE else 0.01), f"{name}: kein Halbton gegen den Bass ({reibung:.1%})")
# Töne außerhalb der Leiter gibt es mit Absicht (chromatische Nebennoten, melodie.halbton bezieht „#“/„b“ auf natürliches
# Moll) – aber nicht mehr als in Moll, sonst wäre die Leiter nur eine Ausrede für falsche Töne.


def _fremd(name):
    fremd = n = 0
    for stil in ("Dark Psy", "Psycore", "Tekk"):
        for saat in range(1, 6):
            p = generator.erzeugen(stil, saat=saat, skala=name)
            st = set(M.SKALEN[name])
            for mu in p["muster"][:13]:
                for s_ in mu["spuren"][5][:mu["len"]]:
                    if s_:
                        n += 1
                        fremd += s_[1] % 12 not in st
    return fremd / float(max(1, n))


_moll = _fremd("Moll")
for name in NEU:
    anteil = _fremd(name)
    pruef(anteil <= max(0.02, _moll + 0.002), f"{name}: Töne außerhalb der Leiter {anteil:.1%} (Moll: {_moll:.1%}) – nur die gewollten Nebennoten")

print("3. Die Gewichtstabelle je Stil")
for stil in generator.STIL_NAMEN:
    g_ = generator.leiter_gewichte(stil)
    pruef(len(g_) >= 3 and all(v > 0 for v in g_.values()) and all(k in M.SKALEN for k in g_),
          f"{stil}: {len(g_)} Leitern, schwerste „{max(g_, key=g_.get)}“")
pruef(all("Dur" not in generator.leiter_gewichte(s_) and "Mixolydisch" not in generator.leiter_gewichte(s_)
          for s_ in ("Dark Psy", "Hi-Tech", "Psycore")), "Dark Psy, Hi-Tech und Psycore würfeln nie Dur (Genre-Verbot)")
pruef(all(k in genres._DUNKLE for k in generator.leiter_gewichte("Dark Psy")), "Dark Psy würfelt nur dunkle Leitern (Genre-Pflicht)")
pruef(not [k for k in generator.leiter_gewichte("Synthwave") if k in genres._DUNKLE], "Synthwave würfelt nie dunkel (das wäre Darkwave)")
pruef(all(k in ("Moll",) + genres._DUNKLE for k in generator.leiter_gewichte("Darkwave")), "Darkwave bleibt „Moll oder dunkler“")
pruef(sum(generator.leiter_gewichte(s_).get("Lokrisch", 0) for s_ in generator.STIL_NAMEN) > 0
      and all(generator.leiter_gewichte(s_).get("Lokrisch", 0) <= 0.12 * sum(generator.leiter_gewichte(s_).values()) for s_ in generator.STIL_NAMEN),
      "Lokrisch gibt es, aber nirgends über 12 % – und nur in den harten Stilen")
for stil in ("Dark Psy", "Psycore", "Hi-Tech", "Tekk", "Synthwave", "Dub"):
    da = {generator.erzeugen(stil, saat=s_)["skala"] for s_ in range(1, 61)}
    pruef(len(da) >= 3 and da <= set(generator.leiter_gewichte(stil)),
          f"{stil}: 60 Würfe bringen {len(da)} verschiedene Leitern ({', '.join(sorted(da))})")
pruef(generator.erzeugen("Dark Psy", saat=4)["skala"] == generator.erzeugen("Dark Psy", saat=4)["skala"], "gleiche Saat = gleiche Leiter")

print("4. Der Charakter zieht")
dunkel = statistics.mean(M.finsternis(generator.erzeugen("Dark Psy", saat=s_, charakter="Katakombe")["skala"]) for s_ in range(1, 41))
hell = statistics.mean(M.finsternis(generator.erzeugen("Dark Psy", saat=s_, charakter="Schimmer")["skala"]) for s_ in range(1, 41))
pruef(dunkel - hell >= 0.05, f"Dark Psy: „Katakombe“ {dunkel:.2f} finsterer als „Schimmer“ {hell:.2f}")
d2 = statistics.mean(M.finsternis(generator.erzeugen("Techno", saat=s_, charakter="Gewitter")["skala"]) for s_ in range(1, 41))
h2 = statistics.mean(M.finsternis(generator.erzeugen("Techno", saat=s_, charakter="Weite")["skala"]) for s_ in range(1, 41))
pruef(d2 - h2 >= 0.05, f"Techno: „Gewitter“ {d2:.2f} finsterer als „Weite“ {h2:.2f}")
pruef(charakter.regler(charakter.werte("Katakombe"))["leiter_dunkel"] > 0 > charakter.regler(charakter.werte("Schimmer"))["leiter_dunkel"],
      "der Regler „leiter_dunkel“ zeigt in beide Richtungen")
pruef(charakter.NEUTRAL["leiter_dunkel"] == 0.0 and charakter.NEUTRAL["mel_pause"] == 1.0, "ohne Charakter zieht nichts (alte Projekte)")

print("5. Teile ohne Melodie")
mit_aussetzer, teile_ges, aus_ges, ohne_melodie_wurf, nachbarn, in_drop = 0, 0, 0, 0, 0, 0
for stil in generator.STIL_NAMEN:
    for saat in range(1, 21):
        p = generator.erzeugen(stil, saat=saat)
        tl = p.get("teile") or []
        aus = [i for i, t_ in enumerate(tl) if t_.get("ohne_melodie")]
        teile_ges += len(tl)
        aus_ges += len(aus)
        mit_aussetzer += 1 if aus else 0
        traegt = generator.teile_mit_melodie(p)
        if not any(traegt.get(i) and i not in aus for i in range(len(tl))):
            ohne_melodie_wurf += 1
        nachbarn += sum(1 for a, b in zip(aus, aus[1:]) if b == a + 1)
        in_drop += sum(1 for i in aus if tl[i].get("rolle") not in generator.MEL_AUSSETZER_ROLLEN)
pruef(mit_aussetzer > 0, f"es kommt vor: {mit_aussetzer} von 360 Würfen haben einen Teil ohne Melodie ({aus_ges} von {teile_ges} Teilen)")
pruef(ohne_melodie_wurf == 0, "kein einziger Wurf bleibt ganz ohne Melodie")
pruef(nachbarn == 0, "nie zwei Teile hintereinander")
pruef(in_drop == 0, "nie im Drop, im Aufbau, im Intro oder im Outro – nur Hauptteil und Breakdown")
dp = sum(1 for s_ in range(1, 41) if any(t_.get("ohne_melodie") for t_ in generator.erzeugen("Dark Psy", saat=s_)["teile"]))
sw = sum(1 for s_ in range(1, 41) if any(t_.get("ohne_melodie") for t_ in generator.erzeugen("Synthwave", saat=s_)["teile"]))
pruef(dp > sw, f"der Stil entscheidet mit: Dark Psy {dp}/40, Synthwave {sw}/40")
p_k = [p_ for p_ in (generator.erzeugen("Dark Psy", saat=s_, charakter="Katakombe") for s_ in range(1, 41))]
p_f = [p_ for p_ in (generator.erzeugen("Dark Psy", saat=s_, charakter="Fieber") for s_ in range(1, 41))]
n_k = sum(1 for p_ in p_k if any(t_.get("ohne_melodie") for t_ in p_["teile"]))
n_f = sum(1 for p_ in p_f if any(t_.get("ohne_melodie") for t_ in p_["teile"]))
pruef(n_k > n_f, f"der Charakter entscheidet mit: „Katakombe“ {n_k}/40, „Fieber“ {n_f}/40")
pruef(all(int(t_.get("takte") or 0) >= 8 for p_ in p_k for t_ in p_["teile"] if t_.get("ohne_melodie")), "ein stummer Teil ist mindestens acht Takte lang")

print("Stil-Namen auflösen (ab 1.97)")
# Bis 1.96 nahm `erzeugen` für jeden unbekannten Namen still „Tekk". Die Hörproben-Werkzeuge schreiben ihre Dateinamen klein
# und mit Bindestrich und gaben genau diese Namen wieder herein – damit kamen für „dark-psy" und „psycore" in Wahrheit drei
# Tekk-Würfe heraus. Still falsch ist schlimmer als laut kaputt.
for _roh, _soll in (("tekk", "Tekk"), ("dark-psy", "Dark Psy"), ("psycore", "Psycore"), ("ambient_techno", "Ambient-Techno"),
                    ("HI-TECH", "Hi-Tech"), ("dub techno", "Dub-Techno"), ("Dub", "Dub"), ("quatsch", None), ("", None)):
    pruef(generator.stil_finden(_roh) == _soll, f"„{_roh}“ → {generator.stil_finden(_roh)!r} (soll {_soll!r})")
pruef(all(generator.stil_finden(s_) == s_ for s_ in generator.STIL_NAMEN), "jeder richtige Stil-Name bleibt, wie er ist")
for _roh, _soll in (("Moll", "Moll"), ("moll", "Moll"), ("HARMONISCH", "Harmonisch"), ("quatsch", None)):
    pruef(generator.leiter_finden(_roh) == _soll, f"Leiter „{_roh}“ → {generator.leiter_finden(_roh)!r} (soll {_soll!r})")
# Eine Leiter, die es nicht gibt, warf bis 1.96 mitten im Wurf einen KeyError – jetzt würfelt der Wurf seine eigene.
pruef(generator.erzeugen("Tekk", saat=5, skala="quatsch")["skala"] in generator.SKALEN, "eine unbekannte Leiter stürzt nicht ab")
pruef(generator.erzeugen("Tekk", saat=5, skala="moll")["skala"] == "Moll", "„moll“ ist Moll")
_pw = generator.erzeugen("dark-psy", saat=5)
pruef(_pw["stil"] == "Dark Psy" and _pw["g"]["bpm"] == generator.erzeugen("Dark Psy", saat=5)["g"]["bpm"],
      f"ein Wurf mit „dark-psy“ ist ein Dark-Psy-Wurf (Stil {_pw['stil']!r})")
# gleiche Saat = gleicher Wurf
pruef([t_.get("ohne_melodie") for t_ in generator.erzeugen("Dark Psy", saat=3)["teile"]]
      == [t_.get("ohne_melodie") for t_ in generator.erzeugen("Dark Psy", saat=3)["teile"]], "gleiche Saat = dieselben stummen Teile")

# … und die Regie macht daraus Stille, nicht nur „leiser“
stumm = next((p_ for p_ in p_k if any(t_.get("ohne_melodie") for t_ in p_["teile"])), None)
pruef(stumm is not None, "ein Beispiel-Wurf mit stummem Teil zum Prüfen der Regie")
if stumm is not None:
    tl = regie.teile(stumm)
    pruef(any(t_.get("ohne_melodie") for t_ in tl), "die Regie liest die Marke aus dem Projekt")
    gesendet = []
    R = regie.Regie(lambda **kw: gesendet.append(kw))
    nr = next(i for i, t_ in enumerate(tl) if t_.get("ohne_melodie"))
    R._versatz("Dark Psy", {"teil": tl[nr], "b": 2, "T": tl[nr]["takte"], "nr": nr, "naechstes": None, "alle": tl},
               dict(regie.STANDARD), 0, stumm)
    w = {tuple(x[:2]): x[2] for k in gesendet for x in k.get("w", [])}
    pruef(w.get((5, regie.RV["vol"])) == 0.0, f"Melodie-Spur stumm (Pegel {w.get((5, regie.RV['vol']))}) – nicht nur leiser")
    pruef(w.get((5, regie.RV["dichte"])) == 0.0, "… und es werden gar keine Noten erst angeschlagen")
    gesendet.clear()
    R2 = regie.Regie(lambda **kw: gesendet.append(kw))
    nr2 = next((i for i, t_ in enumerate(tl) if not t_.get("ohne_melodie")), None)
    if nr2 is not None:
        R2._versatz("Dark Psy", {"teil": tl[nr2], "b": 2, "T": tl[nr2]["takte"], "nr": nr2, "naechstes": None, "alle": tl},
                    dict(regie.STANDARD), 0, stumm)
        w2 = {tuple(x[:2]): x[2] for k in gesendet for x in k.get("w", [])}
        pruef(w2.get((5, regie.RV["vol"]), 1.0) > 0.0, "im Teil daneben klingt sie weiter")
    pruef("ohne Melodie" in regie.anzeige_text({"teil": tl[nr], "b": 0, "T": tl[nr]["takte"], "naechstes": None}),
          "die Anzeige sagt es: „… · ohne Melodie“")

print("6. Speichern und Laden")
for name in ("Lokrisch", "Doppelharmonisch", "Ganzton", "Mixolydisch", "Hijaz"):
    p = generator.erzeugen("Psycore", saat=11, grundton=6, skala=name)
    q = M._entpacken(M._packen(p))
    pruef(q["skala"] == name and q["grundton"] == 6, f"{name}: Modus und Grundton überstehen Speichern und Laden")
p = generator.erzeugen("Dark Psy", saat=3)
q = M._entpacken(M._packen(p))
pruef([t_.get("ohne_melodie") for t_ in q.get("teile") or []] == [t_.get("ohne_melodie") for t_ in p["teile"]],
      "die stummen Teile überstehen Speichern und Laden")
kaputt = M._entpacken({"skala": "Gibt-es-nicht", "grundton": 3})
pruef(kaputt["skala"] == "Moll" and kaputt["grundton"] == 3, "ein unbekannter Modus fällt auf Moll zurück, der Grundton bleibt")
# Der Grundton ist heilig: er hängt nur an der Saat, nicht am Modus
gleich = all(generator.erzeugen(s_, saat=k)["grundton"] == generator.erzeugen(s_, saat=k, skala="Lokrisch")["grundton"]
             for s_ in generator.STIL_NAMEN for k in (1, 2, 3))
pruef(gleich, "der Grundton bleibt derselbe, egal welcher Modus darüber steht")

# ------------------------------------------------------------------------------------------------------
print("7. Jede Leiter trägt in jeder Lage")

# melodie.halbton muss für jede Stufe einen Ton liefern, auch weit unter und über dem Grundton. Blieb der Wert in der Tiefe
# stehen (so war es bis 1.72 bei den Leitern mit fünf, sechs und zwölf Tönen), drehte sich zweit._bordun fest, das die
# Grundton-Lage unter der Melodie sucht – die Maschine blieb beim Würfeln stehen. Das darf nie passieren.
ok_steigt, ok_oktav = True, True
for sk in M.SKALEN:
    werte = [melodie.halbton(st, 0, sk) for st in range(-56, 57, 7)]
    ok_steigt &= all(a < b for a, b in zip(werte, werte[1:]))
    ok_oktav &= all(b - a == 12 for a, b in zip(werte, werte[1:]))
pruef(ok_steigt, f"halbton steigt in allen {len(M.SKALEN)} Leitern von Stufe −56 bis +56 durchgehend an")
pruef(ok_oktav, "sieben Stufen sind in jeder Leiter und jeder Lage genau eine Oktave")

# und ein Wurf in jeder Leiter kommt zurück, statt sich festzudrehen
t0 = time.time()
for sk in M.SKALEN:
    generator.erzeugen("Techno", saat=23, art="Orchester", skala=sk)
pruef(time.time() - t0 < 120, f"ein Wurf in jeder Leiter kommt zurück ({len(M.SKALEN)} Würfe in {time.time() - t0:.1f} s)")

wuerfe = [(st_, k_) for st_ in ("Techno", "Hi-Tech", "Acid") for k_ in range(1, 40)]
t0, n_ganz = time.time(), 0
for st_, k_ in wuerfe:
    n_ganz += generator.erzeugen(st_, saat=k_, art="Orchester").get("skala") == "Ganzton"
pruef(n_ganz > 0 and time.time() - t0 < 180,
      f"auch frei gewürfelte Ganzton-Würfe laufen durch ({n_ganz} von {len(wuerfe)}, {time.time() - t0:.1f} s)")

print(("Modi: alles in Ordnung" if not fehler else f"{len(fehler)} Fehler:\n  - " + "\n  - ".join(fehler)))
sys.exit(1 if fehler else 0)
