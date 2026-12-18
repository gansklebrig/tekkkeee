#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Der Aufbau eines Wurfs (ab 1.66): gewürfelte Teil-Längen, Halbzeit und Loch – ohne Ton, nur der Würfel.

  1. Teil-Längen: Zwei Würfe derselben Form sind nicht mehr Takt für Takt gleich gebaut. Jeder Teil landet trotzdem auf dem
     Raster der üblichen Längen (4/8/12/16/24/32/48), und ein Lied läuft nicht aus dem Ruder.
  2. Halbzeit: Auf ihrem Platz steht die Kick nur noch halb so oft, alles Tonale bleibt im Raster. Der Platz kommt aus dem
     Haupt-Vorrat – die freien Plätze D3 und D4 und der Platz der Überraschung (D2) bleiben unangetastet.
  3. Loch: Im Break fallen zusätzlich Hats und Percussion weg; eine Kick hatte er ohnehin nie.
  4. Beides nur in den härteren Familien, beides übersteht Speichern und Laden, und „Kette ab hier neu“ baut kein Muster um.
"""
import os
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
import generator                                                   # noqa: E402
import modell as M                                                 # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


print("1. Gewürfelte Teil-Längen")
raster, auf, daneben, gesamt = set(generator.TEIL_LAENGEN), 0, 0, []
muster_je_form, gesehen = {}, {}
for stil in generator.STIL_NAMEN:
    for saat in range(1, 17):
        lf = generator.liedform(stil, saat=saat)
        tk = tuple(t["takte"] for t in lf["teile"])
        muster_je_form.setdefault((stil, lf["form"]), set()).add(tk)
        gesehen[(stil, lf["form"])] = gesehen.get((stil, lf["form"]), 0) + 1
        for t in lf["teile"]:
            if t["rolle"] == "aufbau":                             # Aufbauten sind immer ein Durchlauf, die werden nicht gedehnt
                continue
            if t["takte"] in raster:
                auf += 1
            else:
                daneben += 1
        gesamt.append(sum(tk))
pruef(auf + daneben > 1000 and daneben <= 0.03 * (auf + daneben),
      f"Teile liegen auf dem Raster der üblichen Längen: {auf} von {auf + daneben}")
pruef(min(gesamt) >= 48 and max(gesamt) <= 320, f"kein Lied läuft aus dem Ruder ({min(gesamt)} … {max(gesamt)} Takte)")
# Nur Formen zählen, die oft genug kamen – eine Form, die bei 16 Saaten einmal fällt, kann nicht verschieden lang sein.
gezaehlt = {k: v for k, v in muster_je_form.items() if gesehen.get(k, 0) >= 4}
mehr = [len(v) for v in gezaehlt.values()]
pruef(len(mehr) >= 8 and sum(mehr) / float(len(mehr)) >= 2.0,
      f"dieselbe Form wird verschieden lang gebaut ({len(mehr)} Formen, im Mittel {sum(mehr) / float(max(1, len(mehr))):.1f} Längen-Muster)")
fest = {saat: tuple(t["takte"] for t in generator.liedform("Tekk", saat=saat)["teile"]) for saat in range(1, 9)}
pruef(all(fest[s_] == tuple(t["takte"] for t in generator.liedform("Tekk", saat=s_)["teile"]) for s_ in fest),
      "gleiche Saat = gleiche Längen")

print("2. Halbzeit und Loch")
hz_wuerfe, loch_wuerfe, ruhig_treffer, alle = [], [], 0, {}
# Die wirklich ruhigen Stile. Synthwave und Darkwave stehen bewusst nicht dabei: ein Teil auf halber Zeit und ein Loch
# gehören dort zum Genre, auch wenn die Stile insgesamt ruhig sind.
RUHIG = ("Ambient-Techno", "Downtempo", "Dub", "Dub-Techno")
for stil in generator.STIL_NAMEN:
    for saat in range(1, 41):
        p = generator.erzeugen(stil, saat=saat)
        alle[(stil, saat)] = p
        if p.get("halbzeit") is not None:
            hz_wuerfe.append((stil, saat, p))
            ruhig_treffer += stil in RUHIG
        if p.get("loch"):
            loch_wuerfe.append((stil, saat, p))
            ruhig_treffer += stil in RUHIG
pruef(len(hz_wuerfe) >= 15, f"Halbzeit kommt vor, aber selten ({len(hz_wuerfe)} von {len(alle)} Würfen)")
pruef(len(loch_wuerfe) >= 8, f"das Loch kommt vor, aber selten ({len(loch_wuerfe)} von {len(alle)} Würfen)")
pruef(ruhig_treffer == 0, "in den ruhigen Stilen gibt es weder Halbzeit noch Loch")
pruef(all(p["halbzeit"] in generator.HALBZEIT_PLAETZE for _, _, p in hz_wuerfe),
      "die Halbzeit sitzt auf B1 oder B2 – A2 trägt die Handschrift des Stils, D2, D3 und D4 bleiben frei")

# Die dreizehn Muster dürfen nie an der Liedform hängen: sie sind das Material, die Form ordnet es nur an. Darum werden
# Halbzeit und Loch vor der Form gewürfelt (generator.besonderes_waehlen).
import json as _json                                                  # noqa: E402
unabhaengig = True
for stil in ("Tekk", "Dark Psy", "Psycore", "Synthwave"):
    for saat in (3, 11, 19):
        a_ = _json.dumps(generator.erzeugen(stil, saat=saat, form="Bogen")["muster"][:13], default=str)
        for form_, _ in generator.FORM_VORRAT[stil]:
            unabhaengig &= _json.dumps(generator.erzeugen(stil, saat=saat, form=form_)["muster"][:13], default=str) == a_
pruef(unabhaengig, "die dreizehn Muster hängen nicht an der gewählten Liedform")

ok_kick = ok_tonal = True
dichte = []
for stil, saat, p in hz_wuerfe:
    mu = p["muster"][p["halbzeit"]]
    n_ = mu["len"]
    for t_ in generator.HALBZEIT_SPUREN:                           # jeder Trommelschlag ist auf die doppelte Stelle gerückt
        ok_kick &= all(i % 2 == 0 for i, s in enumerate(mu["spuren"][t_][:n_]) if s)
    ok_tonal &= any(any(mu["spuren"][t][:n_]) for t in (4, 5, 6))   # Bass, Melodie oder Stab laufen weiter
    andere = [m for m in (1, 4, 5) if m != p["halbzeit"]]
    a = sum(1 for t_ in generator.HALBZEIT_SPUREN for s in mu["spuren"][t_][:n_] if s)
    b = max(sum(1 for t_ in generator.HALBZEIT_SPUREN for s in p["muster"][m]["spuren"][t_][:p["muster"][m]["len"]] if s)
            for m in andere) or 1
    dichte.append(a / float(b))
pruef(ok_kick, f"in der Halbzeit liegt jeder Trommelschlag auf einer geraden Stelle ({len(hz_wuerfe)} Würfe)")
# Verglichen wird mit dem dichtesten der anderen Hauptteile. Einzelne Würfe kommen nah an 1 heran – dann war der andere
# Hauptteil selbst schon dünn, nicht die Halbzeit zu dicht. Die harte Zusage ist die Prüfung darüber (jeder Schlag auf einer
# geraden Stelle); hier zählt der Schnitt über alle Würfe.
pruef(sum(dichte) / len(dichte) <= 0.7,
      f"die Trommeln sind halb so dicht wie in einem Hauptteil (im Mittel {sum(dichte) / len(dichte):.2f}, höchstens {max(dichte):.2f})")
pruef(ok_tonal, "in der Halbzeit laufen Bass, Melodie und Stab weiter in ihrem Raster")

ok_loch = True
for stil, saat, p in loch_wuerfe:
    mu = p["muster"][3]
    n_ = mu["len"]
    ok_loch &= not any(any(mu["spuren"][t][:n_]) for t in (0, 1, 2, 3))
pruef(ok_loch, f"im Loch schweigen Kick, Snare, Hats und Percussion ({len(loch_wuerfe)} Würfe)")

print("3. Speichern, Laden und „Kette ab hier neu“")
p = hz_wuerfe[0][2]
with tempfile.TemporaryDirectory() as ordner:
    pfad = os.path.join(ordner, "probe.json")
    M.speichern(pfad, p)
    q = M.laden(pfad)
pruef(q.get("halbzeit") == p["halbzeit"], "die Halbzeit übersteht Speichern und Laden")
p2 = loch_wuerfe[0][2]
with tempfile.TemporaryDirectory() as ordner:
    pfad = os.path.join(ordner, "probe2.json")
    M.speichern(pfad, p2)
    pruef(int(M.laden(pfad).get("loch") or 0) == 1, "das Loch übersteht Speichern und Laden")

q = dict(hz_wuerfe[0][2])
vorher = [[list(s) if s else None for s in sp] for sp in q["muster"][q["halbzeit"]]["spuren"]]
generator.kette_ab_hier(q, 3, 2, saat=4711)
nachher = [[list(s) if s else None for s in sp] for sp in q["muster"][q["halbzeit"]]["spuren"]]
pruef(vorher == nachher, "„Kette ab hier neu“ baut kein Muster um (der vordere Teil der Kette spielt es weiter)")

print()
if fehler:
    print(f"{len(fehler)} Fehler:")
    for f in fehler:
        print("  - " + f)
    sys.exit(1)
print("Alles in Ordnung.")
