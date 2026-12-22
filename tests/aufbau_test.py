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
    # Jeder Trommelschlag ist auf die doppelte Stelle gerückt – ausgenommen die Snare in den Stilen, die die Halbtakt-Snare
    # verbieten (generator.HALBZEIT_SNARE_BLEIBT): dort bleibt sie mit Absicht in ihrem Raster.
    for t_ in generator.HALBZEIT_SPUREN:
        if t_ == 1 and stil in generator.HALBZEIT_SNARE_BLEIBT:
            continue
        ok_kick &= all(i % 2 == 0 for i, s in enumerate(mu["spuren"][t_][:n_]) if s)
    ok_tonal &= any(any(mu["spuren"][t][:n_]) for t in (4, 5, 6))   # Bass, Melodie oder Stab laufen weiter
    andere = [m for m in (1, 4, 5) if m != p["halbzeit"]]
    a = sum(1 for t_ in generator.HALBZEIT_SPUREN for s in mu["spuren"][t_][:n_] if s)
    b = max(sum(1 for t_ in generator.HALBZEIT_SPUREN for s in p["muster"][m]["spuren"][t_][:p["muster"][m]["len"]] if s)
            for m in andere) or 1
    dichte.append(a / float(b))
pruef(ok_kick, f"in der Halbzeit liegt jeder Trommelschlag auf einer geraden Stelle ({len(hz_wuerfe)} Würfe)")

# … und in Tekk und Psytrance behält die Snare ihre Schläge, statt halbiert zu werden (Genre-Verbot „Halbtakt-Snare“).
# Belegt durch denselben Wurf mit abgeschalteter Ausnahme: dort hat die Snare weniger Schläge.
_bleibt = generator.HALBZEIT_SNARE_BLEIBT
ok_snare, n_snare = True, 0
try:
    generator.HALBZEIT_SNARE_BLEIBT = ()
    for stil, saat, p in hz_wuerfe:
        if stil not in _bleibt:
            continue
        n_snare += 1
        mu = p["muster"][p["halbzeit"]]
        oh = generator.erzeugen(stil, saat=saat)
        if oh.get("halbzeit") != p["halbzeit"]:
            continue
        mh = oh["muster"][oh["halbzeit"]]
        voll = sum(1 for s in mu["spuren"][1][:mu["len"]] if s)
        halb = sum(1 for s in mh["spuren"][1][:mh["len"]] if s)
        ok_snare &= voll > halb and all(i % 2 == 0 for i, s in enumerate(mh["spuren"][1][:mh["len"]]) if s)
finally:
    generator.HALBZEIT_SNARE_BLEIBT = _bleibt
pruef(ok_snare and n_snare > 0, f"in {', '.join(_bleibt)} behält die Snare in der Halbzeit alle ihre Schläge ({n_snare} Würfe)")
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

print("3. Der Kick-Charakter")
import geschmack                                                       # noqa: E402

geschmack.laden(True)                                                  # mit leerem Geschmack prüfen (sonst halten bewertete Kicks ihre Werte)
arten, fest = {}, True
for stil in generator.STIL_NAMEN:
    namen = set()
    for saat in range(1, 21):
        p = generator.erzeugen(stil, saat=saat)
        namen.add(p.get("kick_art"))
        q = p["spuren"][0]["p"]
        fest &= 0.02 <= float(q["decay"]) <= 1.0 and 0.0 <= float(q["drive"]) <= 0.62 and 0.0 <= float(q["sub"]) <= 0.5
        fest &= 0.0 <= float(q["fat"]) <= 0.4 and 0.0 <= float(q["rel"]) <= 1.0 and 0.0 <= float(q["accent"]) <= 1.0
    arten[stil] = namen
pruef(all(x in generator.KICK_ARTEN for v in arten.values() for x in v), "jeder Wurf trägt einen benannten Kick-Charakter")
pruef(all(len(v) >= 3 for v in arten.values()),
      f"je Stil kommen mehrere vor (am wenigsten {min(len(v) for v in arten.values())} bei 20 Saaten)")
pruef(fest, "alle Kick-Regler bleiben in ihren Grenzen")
pruef(arten["Tekk"] != arten["Downtempo"] and "Spitz" not in arten.get("Dub", set()),
      "die Familien greifen zu verschiedenen Kicks")
_k1 = generator.erzeugen("Tekk", saat=7)["spuren"][0]["p"]
_k2 = generator.erzeugen("Tekk", saat=7)["spuren"][0]["p"]
pruef(_k1 == _k2, "gleiche Saat = gleiche Kick")

# Eine Kick, die der Nutzer mit ihren Einstellungen gut bewertet hat, rührt der Charakter nicht an – „gut“ heißt, dass genau
# diese Werte wiederkommen.
_w0 = generator.erzeugen("Downtempo", saat=21)
_kk = _w0["spuren"][0]["eigen"]
_eing = dict(_w0["spuren"][0]["p"], decay=0.33, drive=0.4)
geschmack.einstellung_merken(_kk, 0, _eing, tune_auto=_w0["spuren"][0]["p"]["tune"], vol_auto=_w0["spuren"][0]["p"]["vol"])
geschmack.gut(_kk)
_tr = [w["spuren"][0] for w in (generator.erzeugen("Downtempo", saat=s_) for s_ in range(1, 40)) if w["spuren"][0]["eigen"] == _kk]
pruef(len(_tr) >= 3 and all(abs(float(q["p"]["decay"]) - 0.33) < 1e-6 and abs(float(q["p"]["drive"]) - 0.4) < 1e-6 for q in _tr),
      f"eine mit Einstellungen gut bewertete Kick bleibt unangetastet ({len(_tr)} Würfe)")
geschmack.neutral(_kk)
geschmack.laden(True)

print("4. Speichern, Laden und „Kette ab hier neu“")
p = hz_wuerfe[0][2]
with tempfile.TemporaryDirectory() as ordner:
    pfad = os.path.join(ordner, "probe.json")
    M.speichern(pfad, p)
    q = M.laden(pfad)
pruef(q.get("halbzeit") == p["halbzeit"], "die Halbzeit übersteht Speichern und Laden")
pruef(q.get("kick_art") == p.get("kick_art"), "der Kick-Charakter übersteht Speichern und Laden")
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

# ------------------------------------------------------------------------------------------------------
print("5. Der Aufbau bleibt unter dem Drop")

# Läuft die Linie im Aufbau deutlich dichter als die in den vollen Variationen, spielt sie leiser (generator.aufbau_zaehmen).
# Sonst ist der Aufbau der lauteste Augenblick des Liedes – lauter als der Drop, auf den er zuläuft. Hörbar geprüft wird das
# in tests/liedteil_test.py; hier geht es um das Muster selbst.
_leiser = generator.AUFBAU_LINIE_LEISER
n_gezaehmt, ok_noten, ok_leiser, ok_sonst = 0, True, True, True
try:
    for stil in ("Psytrance", "Dark Psy", "Hi-Tech", "Psycore", "Tekk", "Hardtekk", "Techno", "Synthwave"):
        for saat in (3, 21, 27):
            generator.AUFBAU_LINIE_LEISER = 1.0                      # neutral: nichts wird leiser gemacht
            roh = generator.erzeugen(stil, saat=saat)
            generator.AUFBAU_LINIE_LEISER = _leiser
            p_ = generator.erzeugen(stil, saat=saat)
            for nr in generator.AUFBAU_PLAETZE:
                for t_ in (5, 6):
                    a = roh["muster"][nr]["spuren"][t_][:roh["muster"][nr]["len"]]
                    b = p_["muster"][nr]["spuren"][t_][:p_["muster"][nr]["len"]]
                    # Noten, Lagen und Zeiten bleiben gleich – nur die Anschlagstärke darf anders sein
                    ok_noten &= [None if x is None else list(x)[1:] for x in a] == [None if x is None else list(x)[1:] for x in b]
                    for x, y in zip(a, b):
                        if x and y:
                            ok_leiser &= list(y)[0] <= list(x)[0]
                            if list(y)[0] < list(x)[0]:
                                n_gezaehmt += 1
            # außerhalb der Aufbau-Plätze rührt die Regel nichts an
            for nr in range(13):
                if nr in generator.AUFBAU_PLAETZE:
                    continue
                ok_sonst &= roh["muster"][nr]["spuren"] == p_["muster"][nr]["spuren"]
finally:
    generator.AUFBAU_LINIE_LEISER = _leiser
pruef(n_gezaehmt > 0, f"dichte Linien im Aufbau spielen leiser ({n_gezaehmt} Töne in 24 Würfen)")
pruef(ok_noten, "dabei bleiben Noten, Lagen und Zeiten unberührt – nur die Anschlagstärke geht zurück")
pruef(ok_leiser, "kein Ton im Aufbau wird dadurch lauter")
pruef(ok_sonst, "die übrigen elf Variationen bleiben Schritt für Schritt gleich")

# und die Regel greift nur, wenn die Linie wirklich dichter läuft als im Drop
p_ = generator.erzeugen("Psytrance", saat=21)
def _dichte(pp, nr, t_):
    n_ = max(1, int(pp["muster"][nr]["len"] or 0))
    return sum(1 for x in pp["muster"][nr]["spuren"][t_][:n_] if x) / (n_ / 16.0)
d_drop = sum(_dichte(p_, nr, 5) for nr in generator.DROP_PLAETZE) / len(generator.DROP_PLAETZE)
pruef(_dichte(p_, 12, 5) > d_drop, "im geprüften Wurf läuft die Linie im zweiten Aufbau dichter als im Schnitt der vollen Variationen")

print()
print("6. Das Aufbau-Muster ist vier Takte lang (ab 1.93)")
# Vier Takte, damit das Muster in einem Aufbau-Teil nicht mehrmals hintereinander durchläuft – genau das war die Meldung
# („zweimal nacheinander den gleichen Aufbaumoment"). Ausgenommen sind die Stile in modell.AUFBAU_VIER_AUS: Dubsteps Aufbau
# ist fast leer, vier Takte davon verschieben die Klangbalance über den Genre-Korridor (tests/abgleich_test.py).
import modell as _M                                        # noqa: E402

for _stil in generator.STIL_NAMEN:
    _p = generator.erzeugen(_stil, saat=27)
    _soll = 32 if _stil in _M.AUFBAU_VIER_AUS else 64
    _ist = [int(_p["muster"][_n]["len"]) for _n in generator.AUFBAU_PLAETZE]
    pruef(all(x == _soll for x in _ist), f"{_stil}: Aufbau-Muster {_ist} Schritte (soll {_soll})")
    if _soll == 64:
        # Die Melodie trägt über alle vier Takte, nicht nur über die ersten zwei: Sonst stünde die zweite Hälfte leer da.
        _mel = [_n for _n in generator.AUFBAU_PLAETZE
                if any(_p["muster"][_n]["spuren"][5][_i] for _i in range(32, 64))
                or not any(_p["muster"][_n]["spuren"][5][_i] for _i in range(32))]
        pruef(len(_mel) == len(generator.AUFBAU_PLAETZE),
              f"{_stil}: in der zweiten Hälfte des Aufbaus steht Melodie (Plätze ohne: "
              f"{[n for n in generator.AUFBAU_PLAETZE if n not in _mel]})")

print()
print("7. Nie zwei Aufbauten hintereinander (ab 1.99)")
# Auch zwei verschiedene nicht: Man hört zweimal „jetzt kommt's". Dub ist ausgenommen – dort heißen die Plätze 9 und 12
# „Hall-Fahne" und „Filter-Fahrt" und sind Mischpult-Zustände, keine Aufbauten.
for _stil in generator.STIL_NAMEN:
    if _stil == "Dub":
        continue
    _zwei = []
    for _saat in range(1, 41 if _stil == "Dubstep" else 13):
        _k = generator.erzeugen(_stil, saat=_saat)["kette"]
        if any(a in generator.AUFBAU_PLAETZE and b in generator.AUFBAU_PLAETZE for a, b in zip(_k, _k[1:])):
            _zwei.append(_saat)
    pruef(not _zwei, f"{_stil}: kein Wurf mit zwei Aufbauten hintereinander {_zwei or ''}")

if fehler:
    print(f"{len(fehler)} Fehler:")
    for f in fehler:
        print("  - " + f)
    sys.exit(1)
print("Alles in Ordnung.")
