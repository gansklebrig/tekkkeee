#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kern-Test ohne JACK: jeden Stil erzeugen, 8 Takte rechnen, auf Stille/Übersteuerung/NaN/Tempo prüfen,
MIDI-Clock als Master (24 Ticks je Viertel) und als Slave (folgt einem fremden Tempo), Speichern/Laden."""
import os
import random
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-test-")
os.environ.setdefault("TM_DATEN", TMP)
os.environ["TM_TON_SHM"] = os.path.join(TMP, "zustand")

import numpy as np  # noqa: E402

import generator  # noqa: E402
import klang  # noqa: E402
import maschine  # noqa: E402
import modell  # noqa: E402
import presets  # noqa: E402

RATE, BLOCK = 48000, 256
VORRAT = {}
fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


def neue_maschine():
    m = maschine.Maschine()
    m.rate, m.block = RATE, BLOCK
    m.kern = maschine.Kern(RATE)
    if not VORRAT:
        for i in range(len(klang.NAMEN)):
            VORRAT[i] = klang.wav_lesen(klang.pfad(maschine.DATEN, i), RATE)
        for name in klang.frei_liste():
            VORRAT[klang.frei_slot(name)] = klang.wav_lesen(klang.frei_pfad(name), RATE)
    for slot, daten in VORRAT.items():
        m.kern.sample_setzen(slot, daten)
    return m


def rechnen(m, sek, midi_fn=None, ein=None):
    n = int(sek * RATE / BLOCK)
    aus = np.zeros((n * BLOCK, 2), np.float32)
    a, b = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)
    raus = []
    for i in range(n):
        midi = midi_fn(i * BLOCK) if midi_fn else []
        e = ein[i * BLOCK:(i + 1) * BLOCK] if ein is not None else None
        for off, d in m.kern.block(BLOCK, e, e, a, b, midi):
            raus.append((i * BLOCK + off, d))
        aus[i * BLOCK:(i + 1) * BLOCK, 0] = a
        aus[i * BLOCK:(i + 1) * BLOCK, 1] = b
    return aus, raus


print("Klänge bauen")
t0 = time.time()
klang.werk_bauen(maschine.DATEN, RATE)
print(f"  {len(klang.NAMEN)} Klänge in {time.time() - t0:.1f} s")
for i, n in enumerate(klang.NAMEN):
    x = klang.wav_lesen(klang.pfad(maschine.DATEN, i), RATE)
    if not (np.isfinite(x).all() and 0.5 < np.max(np.abs(x)) <= 1.0 and len(x) > 1000):
        pruef(False, f"Klang {n} ist kaputt")

print("Freie Klänge (CC0)")
frei = klang.frei_liste()
pruef(len(frei) >= 150 and os.path.isfile(os.path.join(klang.FREI_ORDNER, "LIZENZ.md")), f"{len(frei)} freie Klänge mit Lizenz-Nachweis")
lizenz = open(os.path.join(klang.FREI_ORDNER, "LIZENZ.md"), encoding="utf-8").read()
berechnet = {x.strip() for teil in lizenz.split("## Selbst berechnet")[1:] for absatz in teil.split("\n## ")[0].split("\n\n") for x in absatz.split(",")}
pruef(all(f"| {n} |" in lizenz or n in berechnet for n in frei), "jeder freie Klang steht mit Quelle in LIZENZ.md")
for n in frei:
    x = klang.wav_lesen(klang.frei_pfad(n), RATE)
    unten = 0.03 if n.startswith("pad ") else 0.3                 # Pads stehen auf gleicher Lautheit (−20 LUFS), nicht auf voller Spitze
    if not (np.isfinite(x).all() and unten < np.max(np.abs(x)) <= 1.0 and len(x) > 400):
        pruef(False, f"freier Klang {n} ist kaputt")
for g, _ in klang.GRUPPEN:
    pruef(len(klang.auswahl(g)) >= 8, f"Gruppe {g}: {len(klang.auswahl(g))} Klänge")
alle = {k for g, _ in klang.GRUPPEN for k in klang.auswahl(g)}
gemeint = [k for l in list(generator.KICKS.values()) + list(generator.SNARES.values()) + [generator.HATS_ZU, generator.HATS_OFFEN, generator.PSY_HATS, generator.PSY_SNARES] for k in l]
pruef(not [k for k in gemeint if k not in alle], f"alle Klänge, die der Würfel kennt, gibt es: {[k for k in gemeint if k not in alle]}")
vielfalt = {(generator.erzeugen("Tekk", saat=s)["spuren"][i]["eigen"], generator.erzeugen("Tekk", saat=s)["spuren"][i]["p"]["sample"]) for s in range(40) for i in (0, 1, 2, 3, 7)}
pruef(len(vielfalt) > 40, f"40 Tekk-Würfe benutzen {len(vielfalt)} verschiedene Klänge")

print("Bauarten: derselbe Stil, anders gebaut")
import collections as _c  # noqa: E402
import json as _j  # noqa: E402
_gesehen, _fehl, _anders = _c.defaultdict(set), [], _c.Counter()
for stil in generator.STIL_NAMEN:
    fam = generator.bau_familie(stil)
    for i in range(40):
        _gesehen[fam].add(generator.erzeugen(stil, saat=9000 + i)["bau"])
    for bau, _ in generator.bau_vorrat(stil):
        for saat in (1, 2, 3):
            g0 = generator.erzeugen(stil, saat=9100 + saat, bau="Grundform")
            pb = generator.erzeugen(stil, saat=9100 + saat, bau=bau)
            m_ = [_j.dumps(mu["spuren"]) for mu in pb["muster"][:13]]
            ok_ = (pb["bau"] == bau and len(set(m_)) == 13 and not any(modell.muster_leer(mu) for mu in pb["muster"][:13])
                   # („tief“ – der Hochpass unter der Melodie –, ab 1.46 die Oktavlage der Synth-Melodie und ab 1.61 ihr Pegel
                   #  richten sich nach den Tönen, die die Bauart schreibt: liegt die fertige Linie über C6, rückt sie eine
                   #  Oktave tiefer, und eine Melodie mit vielen Pausen bekommt bis zu 1,5 dB dazu, damit ihr Energie-Anteil im
                   #  Korridor des Stils bleibt – alles andere am Klang bleibt, wie es in der Grundform ist)
                   and pb["g"] == g0["g"] and pb["grundton"] == g0["grundton"]
                   and [{k: v for k, v in s_["p"].items() if k != "tief" and not (k in ("okt", "vol") and i_ == 5)} for i_, s_ in enumerate(pb["spuren"])]
                   == [{k: v for k, v in s_["p"].items() if k != "tief" and not (k in ("okt", "vol") and i_ == 5)} for i_, s_ in enumerate(g0["spuren"])]
                   and modell._entpacken(modell._packen(pb)) == pb)
            if not ok_:
                _fehl.append((stil, bau, saat))
            _anders[bau] += sum(a_["spuren"] != b_["spuren"] for a_, b_ in zip(pb["muster"][:13], g0["muster"][:13]))
pruef(not _fehl, f"jede Bauart in jedem Stil: dreizehn verschiedene, gefüllte Muster; Klänge, Tempo und Tonart wie in der Grundform; speicherbar {_fehl[:3] if _fehl else ''}")
pruef(_anders["Grundform"] == 0 and all(v >= 2 for b_, v in _anders.items() if b_ != "Grundform"), "die Grundform ändert nichts, jede andere Bauart ändert Muster")
pruef(all(len(v) >= 5 for v in _gesehen.values()) and all(b_ in generator.BAUARTEN for v in generator.BAU_VORRAT.values() for b_, _ in v),
      "beim Würfeln kommen je Stil-Familie viele Bauarten vor: " + ", ".join(f"{f_} {len(v)}" for f_, v in _gesehen.items()))
pruef(generator.erzeugen("Dub", saat=5, bau="Lauf")["bau"] != "Lauf", "eine Bauart, die nicht zur Familie gehört, wird nicht erzwungen")
_misch, _mfehl, _n = set(), [], 0
for stil in generator.STIL_NAMEN:
    for saat in range(120):
        pm = generator.erzeugen(stil, saat=9300 + saat)
        _n += 1
        if " + " not in pm["bau"]:
            continue
        _misch.add(pm["bau"])
        a_, b_ = pm["bau"].split(" + ")
        m_ = [_j.dumps(mu["spuren"]) for mu in pm["muster"][:13]]
        if (len(set(m_)) != 13 or any(modell.muster_leer(mu) for mu in pm["muster"][:13]) or generator.bau_gruppe(a_) >= generator.bau_gruppe(b_)
                or any(a_ in s_ and b_ in s_ for s_ in generator.BAU_NICHT_ZUSAMMEN) or generator.erzeugen(stil, saat=9300 + saat, bau=pm["bau"])["muster"] != pm["muster"]):
            _mfehl.append((stil, saat, pm["bau"]))
pruef(not _mfehl and len(_misch) >= 40, f"gemischte Bauarten: {len(_misch)} verschiedene Paare in {_n} Würfen, nie aus derselben Gruppe, immer dreizehn verschiedene Muster, wiederholbar {_mfehl[:3] if _mfehl else ''}")
pruef(all(generator.bau_gruppe(b_) >= 0 for b_ in generator.BAUARTEN if b_ != "Grundform"), "jede Bauart gehört zu einer Gruppe")
print("Tonhöhen der Klänge: wo der Dateiname der Quelle die Note nennt, stimmt die gemessene Tonklasse")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "werkzeug"))
import klang_messen as _km  # noqa: E402
_noten = _km.vcsl_noten(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "werkzeug", "vcsl_plan.json"))
_schief = []
for _n, _soll in _noten.items():
    _m = klang.merkmal("frei/" + _n)
    if _m and _m["ton"] is not None and _m["sicher"] >= 0.55 and abs((_m["ton"] - _soll + 6) % 12 - 6) >= 0.5:
        _schief.append((_n, _m["ton"], _soll))
pruef(len(_noten) >= 20 and not _schief, f"{len(_noten)} Klänge mit Note im Dateinamen – alle in der richtigen Tonklasse {_schief}")
for _n, _klasse_soll in (("ton Glockenspiel 2", 8), ("ton Kalimba 1", 9), ("ton Röhrenglocke 1", 10), ("blas Querflöte 4", None)):
    _m = klang.merkmal("frei/" + _n)
    pruef(_m is not None and (_klasse_soll is None or round(_m["ton"]) % 12 == _klasse_soll), f"{_n}: Ton {_m and _m['ton']} (vorher lag er eine Quarte bis Quinte daneben)")

print("Klang-Feinschliff: Kick-Sub, Kleber, Hochpass unter Melodie und Fläche, kräftigerer Bass")
_fs = []
for stil in generator.STIL_NAMEN:
    for saat in range(1, 9):
        pf = generator.erzeugen(stil, saat=9700 + saat)
        q4 = pf["spuren"][4]["p"]
        for t_ in (5, 6, 7):
            q = pf["spuren"][t_]["p"]
            noten_ = [s_[1] for mu in pf["muster"] for s_ in mu["spuren"][t_] if s_]
            if q.get("tief") and noten_ and (q.get("typ", 0) >= 0.5 or q.get("grund")):   # (Effekte ohne Ton: fester Hochpass bei 140 Hz)
                ton_ = (q["grund"] + q.get("tune", 0)) if q.get("typ", 0) < 0.5 else (36 + pf["grundton"] % 12 + 12 * q.get("okt", 0) + q.get("tune", 0))
                # (ab 1.39: unter Fläche und Effekten hält der Feinschliff den Platz von Kick und Bass frei – Hochpass bei 85 bzw. 110 Hz,
                #  auch wenn der Grundton eines Dröhnens tiefer liegt; siehe schliff._unten_frei)
                frei_ = (110.0 if generator.bau_familie(stil) in ("psy", "core", "tekk", "techno") else 85.0) if (t_ in (6, 7) and q.get("typ", 0) < 0.5 and stil != "Dub") else 0.0
                if (q["tief"] > 0.71 * 440 * 2 ** ((ton_ + min(noten_) - 69) / 12) + 0.5 and q["tief"] > frei_ + 0.01) or q["tief"] > 180:
                    _fs.append((stil, saat, t_, q["tief"]))
        if not (0 <= pf["g"]["kicksub"] <= 0.5 and pf["g"]["kleber"] in (0.6, 0.8) and (q4.get("typ", 0) < 0.5 or q4["sub"] >= 0.25)):
            _fs.append((stil, saat, "global", pf["g"]["kicksub"], pf["g"]["kleber"], q4.get("sub")))
pruef(not _fs, f"der Hochpass liegt nie über dem tiefsten Ton einer Spur (höchstens 180 Hz), Kick-Sub und Kleber im Rahmen {_fs[:3]}")
pruef(generator.erzeugen("Psytrance", saat=3)["g"]["kicksub"] > generator.erzeugen("Synthwave", saat=3)["g"]["kicksub"],
      "dünne Psy-Kicks bekommen mehr Sub als die ohnehin tiefen Synthwave-Kicks")

print("Liedformen: die Kette ist nicht jedes Mal gleich gebaut")
_ffehl, _fges, _fart = [], _c.defaultdict(set), _c.Counter()
for stil in generator.STIL_NAMEN:
    fam = generator.bau_familie(stil)
    for form_, _ in generator.FORM_VORRAT[stil]:            # (ab 1.14: jeder Stil hat eigene Formen)
        for saat in range(1, 9):
            pf = generator.erzeugen(stil, saat=9500 + saat, form=form_)
            k_, n_ = pf["kette"], pf["kette_n"]
            # ab 1.59: eine Überraschung darf den Variations-Platz 13 in die Kette legen (ueberraschung.py) – die Muster 0–12
            # bleiben davon unberührt, und die Kette bleibt eine gültige Kette.
            if not (pf["form"] == form_ and all(a_ != b_ for a_, b_ in zip(k_, k_[1:])) and (8 <= len(k_) <= modell.KETTE_GRENZE or form_ == "Bogen") and k_[-1] == 11 and len(k_) == len(n_)
                    and (any(m_ in (9, 12) for m_ in k_) or form_ in generator.FORM_OHNE_AUFBAU) and all(x_ == 1 for m_, x_ in zip(k_, n_) if m_ in (9, 12))
                    and all(not modell.muster_leer(pf["muster"][m_]) for m_ in k_)
                    and all(m_ <= 13 for m_ in k_)
                    and pf["muster"][:13] == generator.erzeugen(stil, saat=9500 + saat, form="Bogen")["muster"][:13]):
                _ffehl.append((stil, form_, saat, k_))
    for saat in range(60):
        _fges[fam].add(generator.erzeugen(stil, saat=9600 + saat)["form"])
        for art_ in ("Minimal", "Wild"):
            f_ = generator.erzeugen(stil, saat=9600 + saat, art=art_)["form"]
            _fart[(art_, "ruhig" if f_ in generator.FORM_RUHIG else "drang" if f_ in generator.FORM_DRANG else "")] += 1
pruef(not _ffehl, f"jede Liedform in jedem Stil: 8–{modell.KETTE_GRENZE} Abschnitte, nichts doppelt hintereinander, Aufbau einmal, endet im Outro, Muster unberührt {_ffehl[:2] if _ffehl else ''}")
# Obere Grenze ab 1.68 von sechzehn auf achtzehn: die härteren Familien haben drei Formen dazubekommen (Einbruch, Das Loch,
# Schleppe – Halbzeit und Loch). Der Sinn dieser Prüfung ist die **untere** Grenze: dass kein Stil mit vier Formen dasteht und
# jede Familie wirklich mehrere davon würfelt. Nach oben ist sie nur ein Riegel gegen eine unübersichtliche Liste.
pruef(all(6 <= len(v) for v in _fges.values()) and all(10 <= len(v) <= 18 for v in generator.FORM_VORRAT.values()),
      "je Stil zehn bis achtzehn eigene Liedformen, je Familie mindestens sechs gewürfelt (ab 1.59): " + ", ".join(f"{f_} {len(v)}" for f_, v in _fges.items()))
pruef(_fart[("Minimal", "ruhig")] > 2 * _fart[("Minimal", "drang")] and _fart[("Wild", "drang")] > 2 * _fart[("Wild", "ruhig")],
      f"die Würfel-Art lenkt die Form: Minimal ruhig {_fart[('Minimal', 'ruhig')]} / drängend {_fart[('Minimal', 'drang')]}, Wild {_fart[('Wild', 'ruhig')]} / {_fart[('Wild', 'drang')]}")

for stil in generator.STIL_NAMEN:
    print(f"Stil {stil}")
    p = generator.erzeugen(stil, saat=7)
    pruef(generator.erzeugen(stil, saat=7) == p, "gleiche Saat = gleicher Track")
    voll = [modell._packen(p)["muster"][i]["spuren"] for i in range(13)]
    # ab 1.59: D2 (Platz 13) kann eine Überraschung tragen (ueberraschung.py) – D3 und D4 bleiben frei für eigene Kopien
    pruef(all(not modell.muster_leer(p["muster"][i]) for i in range(13)) and all(modell.muster_leer(p["muster"][i]) for i in range(14, 16))
          and (modell.muster_leer(p["muster"][13]) or p.get("ueberraschung"))
          and len({str(v) for v in voll}) == 13 and modell._entpacken(modell._packen(p)) == p,
          "dreizehn verschiedene Muster (zwölf + zweiter Aufbau auf D1), D2 frei oder Überraschung, D3–D4 frei, speicherbar")
    pruef(all(a_ != b_ for a_, b_ in zip(p["kette"], p["kette"][1:])) and 8 <= len(p["kette"]) <= 24 and p["kette"][-1] == 11
          and all(not modell.muster_leer(p["muster"][m_]) for m_ in p["kette"]), f"Kette: {len(p['kette'])} Abschnitte, nichts doppelt hintereinander, endet im Outro")
    kn_ = list(zip(p["kette"], p["kette_n"]))
    # ab 1.59: „Spiegel“, „Durchlauf“ und „Insel“ kommen mit Absicht ohne Aufbau aus (Drop ohne Aufbau, durchlaufendes Stück)
    # Ab 1.93 darf ein Aufbau zwei Durchläufe haben: Seine Melodie geht über vier Takte (melodie._vier_takte) und ist nur
    # ganz zu hören, wenn das zwei Takte lange Muster zweimal läuft – wiederholt wird dabei nichts, die Linie steigt durch.
    # Genau so läuft der Hook seit jeher über vier Takte. Mehr als zwei Durchläufe bekommt kein Aufbau.
    pruef(all(n_ in (1, 2) for m_, n_ in kn_ if m_ in (9, 12))
          and (any(m_ in (9, 12) for m_, _ in kn_) or p.get("form") in generator.FORM_OHNE_AUFBAU) and len(p["kette"]) == len(p["kette_n"])
          and p["muster"][9]["spuren"] != p["muster"][12]["spuren"], f"Kette: kein Aufbau wird wiederholt ({[(m_, n_) for m_, n_ in kn_ if m_ in (9, 12)]}), die zwei Aufbauten sind verschieden")
    pruef(all(sp["p"]["typ"] or int(sp["p"]["sample"]) in VORRAT or not VORRAT for sp in p["spuren"]), "alle Sample-Plätze sind belegt")
    m = neue_maschine()
    for b in modell.befehle(p):
        m.befehl(b)
    m.befehl({"c": "muster", "m": 2})
    m.befehl({"c": "g", "k": "clock_out", "v": 1})
    m.befehl({"c": "play", "an": 1})
    bpm = p["g"]["bpm"]
    sek = 8 * 4 * 60 / bpm
    t0 = time.perf_counter()
    aus, midi = rechnen(m, sek)
    dauer = time.perf_counter() - t0
    spitze = float(np.max(np.abs(aus)))
    rms = float(np.sqrt(np.mean(aus ** 2)))
    pruef(np.isfinite(aus).all(), "keine NaN")
    pruef(0.3 < spitze <= 1.0, f"Spitze {spitze:.2f}")
    pruef(0.05 < rms < 0.6, f"Lautheit (RMS) {rms:.3f}")
    pruef(dauer / sek < 0.25, f"Rechenlast {dauer / sek * 100:.1f} % (auf diesem Rechner)")
    ticks = [f for f, d in midi if d == b"\xf8"]
    soll = sek * bpm / 60 * 24
    pruef(abs(len(ticks) - soll) <= 2 and midi[0][1] == b"\xfa", f"MIDI-Clock: {len(ticks)} Ticks (soll {soll:.0f}), Start gesendet")
    abst = np.diff(ticks)
    pruef(abst.max() - abst.min() <= 2, f"Clock-Abstand gleichmäßig ({abst.min()}–{abst.max()} Samples)")
    z = m.kern.zustand()
    pruef(z[0] == 1 and z[2] == 2, "spielt Muster A3")
    print(f"    Limiter greift bis {z[61]:.2f}")
    # Kick auf jeder Viertel? (Tiefton-Energie im Takt)
    if stil == "Tekk":
        klang.wav_schreiben(os.path.join(TMP, "tekk.wav"), aus[:, 0], RATE)
        viertel = int(RATE * 60 / bpm)
        mono = np.abs(aus[:, 0])
        an = [mono[i * viertel:i * viertel + viertel // 8].mean() for i in range(1, 16)]
        zw = [mono[i * viertel + viertel // 2 - 200:i * viertel + viertel // 2 + 200].mean() for i in range(1, 16)]
        pruef(np.mean(an) > 0.12, f"Kick auf den Vierteln hörbar ({np.mean(an):.2f} / dazwischen {np.mean(zw):.2f})")

print("Werk-Presets")
for name in presets.WERK_NAMEN:
    p = presets.werk(name)
    m = neue_maschine()
    for b in modell.befehle(p):
        m.befehl(b)
    m.befehl({"c": "muster", "m": 2})
    m.befehl({"c": "play", "an": 1})
    aus, _ = rechnen(m, 8 * 4 * 60 / p["g"]["bpm"])
    rms, spitze, z = float(np.sqrt(np.mean(aus ** 2))), float(np.abs(aus).max()), m.kern.zustand()
    pruef(np.isfinite(aus).all() and 0.08 < rms < 0.5 and 0.4 < spitze <= 1.0 and z[61] > 0.5,
          f"{name}: Lautheit {rms:.2f}, Spitze {spitze:.2f}, Begrenzer {z[61]:.2f}")
    pruef(all(not modell.muster_leer(p["muster"][i]) for i in range(8)) and modell._entpacken(modell._packen(p)) == p, f"{name}: acht Muster, speicherbar")
    if name == "Hüpfburg":
        viertel = int(RATE * 60 / p["g"]["bpm"])
        mono = np.abs(aus[:, 0])
        an = np.mean([mono[i * viertel:i * viertel + viertel // 6].mean() for i in range(1, 30)])
        zw = np.mean([mono[i * viertel + viertel // 4:i * viertel + viertel // 4 + viertel // 8].mean() for i in range(1, 30)])
        pruef(an > zw * 1.25, f"Hüpfburg: die Kick steht vorn (auf der Viertel {an:.2f}, dazwischen {zw:.2f})")
for n, k in presets.SYNTH_KLAENGE.items():
    if set(k) - set(modell.P_STANDARD):
        pruef(False, f"Synth-Klang {n} hat unbekannte Regler {set(k) - set(modell.P_STANDARD)}")

print("Beat bauen: Figuren, Dichte, Drehen, Variation, Lebendig")
p = presets.werk("Hüpfburg")
anz = 0
for spur in range(modell.NT):
    syn = p["spuren"][spur]["p"]["typ"] >= 0.5
    for nr in range(generator.figuren_anzahl(spur, syn)):
        generator.figur(p, 1, spur, nr)
        anz += 1
        if not any(p["muster"][1]["spuren"][spur]):
            pruef(False, f"Figur {nr} auf Spur {spur} ist leer")
pruef(anz > 60, f"{anz} Figuren, keine leer")
generator.figur(p, 1, 2, 1)                       # Hat: Sechzehntel = 32 Schritte
p["muster"][1]["dichte"][2] = 50
maske = modell.dichte_maske(p["muster"][1], 2)
pruef(len(maske) == 16 and all(i % 2 == 0 for i in maske), "Dichte 50 % lässt von Sechzehnteln genau die Achtel übrig")
p["muster"][1]["dichte"][2] = 25
pruef(sorted(modell.dichte_maske(p["muster"][1], 2)) == [0, 4, 8, 12, 16, 20, 24, 28], "Dichte 25 % lässt die Viertel übrig")
vorher = [list(s) if s else None for s in p["muster"][1]["spuren"][0]]
generator.drehen(p, 1, 0, 1)
generator.drehen(p, 1, 0, -1)
pruef(p["muster"][1]["spuren"][0] == vorher, "Drehen hin und zurück ändert nichts")
p = presets.werk("Hüpfburg")
v1, v3 = generator.variation(p, 2, 1, saat=4), generator.variation(p, 2, 3, saat=4)
def unterschied(a, b):
    return sum(1 for t in range(8) for i in range(64) if a["spuren"][t][i] != b["spuren"][t][i])
pruef(0 < unterschied(v1, p["muster"][2]) < unterschied(v3, p["muster"][2]) < 120,
      f"Variation leicht ändert {unterschied(v1, p['muster'][2])} Schritte, kräftig {unterschied(v3, p['muster'][2])}")
m = neue_maschine()
for b in modell.befehle(p):
    m.befehl(b)
for tt in range(8):
    m.befehl({"c": "p", "t": tt, "k": modell.PI["var"], "v": 1.0})
m.befehl({"c": "play", "an": 1})
aus, _ = rechnen(m, 6.0)
pruef(np.isfinite(aus).all() and 0.05 < float(np.sqrt(np.mean(aus ** 2))) < 0.6, "„Lebendig“ voll aufgedreht: sauber")
inhalt = presets.stimmung_von(presets.werk("Sägewerk"))
presets.stimmung_auf(p, inhalt)
pruef(p["spuren"][0]["p"]["sample"] == klang.nummer("kick/Säge") and p["g"]["bpm"] == 186 and not modell.muster_leer(p["muster"][1]), "Stimmung übernimmt Klänge und Tempo, Muster bleiben")
name = presets.speichern(maschine.DATEN, "klang", presets.klang_von(p["spuren"][5]), "Acid")
pruef(presets.lesen(dict(presets.liste(maschine.DATEN, "klang"))[name])["p"]["res"] == p["spuren"][5]["p"]["res"], f"Klang speichern und lesen („{name}“)")
presets.loeschen(maschine.DATEN, dict(presets.liste(maschine.DATEN, "klang"))[name])
pruef(not presets.liste(maschine.DATEN, "klang") and os.listdir(os.path.join(maschine.DATEN, "papierkorb")), "Löschen legt in den Papierkorb")

print("Regler-Bewegungen")
p = presets.werk("Hüpfburg")
p["muster"][1]["auto"] = {"g:filter": {"0": 0.5, "8": 0.1, "16": 0.5}, "p:5:cut": {"4": 0.9}, "quatsch": {"1": 1}, "g:bpm": {"0": 99}}
p = modell._entpacken(modell._packen(p))
pruef(sorted(p["muster"][1]["auto"]) == ["g:filter", "p:5:cut"], "Bewegungen werden gespeichert, Unsinn und Tempo fliegen raus")
m = neue_maschine()
for b in modell.befehle(p):
    m.befehl(b)
m.befehl({"c": "muster", "m": 1})
m.befehl({"c": "play", "an": 1})
a_, b_ = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)
tief, cut = 1.0, 0.0
for i in range(int(3.0 * RATE / BLOCK)):
    m._lauf(BLOCK, None, None, a_, b_, [])
    tief = min(tief, m.kern.lib.tm_get_g(modell.GI["filter"]))
    cut = max(cut, m.auto_ist.get(("p", 5, modell.PI["cut"]), 0))
pruef(tief < 0.12 and cut > 0.85, f"Bewegung läuft mit: Filter fährt bis {tief:.2f}, Acid-Filter bis {cut:.2f}")
m.befehl({"c": "play", "an": 0})
for i in range(20):
    m._lauf(BLOCK, None, None, a_, b_, [])
pruef(abs(m.kern.lib.tm_get_g(modell.GI["filter"]) - 0.5) < 1e-6, "nach Stop steht der Filter wieder auf der Regler-Stellung")

print("USB-Stick")
import stick  # noqa: E402
quelle = os.path.join(TMP, "stickdaten", "Kicks")
os.makedirs(quelle)
klang.wav_schreiben(os.path.join(quelle, "bumm.wav"), np.sin(np.arange(RATE * 40) * 0.02), RATE)
klang.wav_schreiben(os.path.join(quelle, "klack.wav"), np.sin(np.arange(4000) * 0.3), RATE)
open(os.path.join(quelle, "liesmich.txt"), "w").write("x")
open(os.path.join(quelle, "kaputt.wav"), "w").write("kein wav")
ordner, dateien = stick.inhalt(os.path.dirname(quelle))
pruef(ordner == [("Kicks", quelle, 3)] and len(stick.inhalt(quelle)[1]) == 3, "Stick durchblättern: Ordner mit Klang-Zahl, nur Klang-Dateien")
ok, nein = stick.uebernehmen([p_ for _, p_ in stick.inhalt(quelle)[1]], klang.eigene_ordner(maschine.DATEN))
x = klang.wav_lesen(os.path.join(klang.eigene_ordner(maschine.DATEN), "bumm.wav"), RATE)
pruef(sorted(ok) == ["bumm.wav", "klack.wav"] and len(nein) == 1 and abs(len(x) / RATE - 30) < 0.1, f"Übernehmen: 2 geholt, kaputte Datei übersprungen, lange auf {len(x) / RATE:.0f} s gekürzt")
pruef(stick.uebernehmen([os.path.join(quelle, "klack.wav")], klang.eigene_ordner(maschine.DATEN))[1][0][1] == "gibt es schon", "Vorhandenes wird nicht überschrieben")

print("Akkordfolge, Tonart-Folgen, Mikro-Timing, Szenen, Psy-Effekt")
p = modell.neues_projekt()
p["grundton"], p["skala"] = 2, "Moll"
p["g"]["bpm"] = 120
p["spuren"][4]["p"].update(typ=1, folgt=1, midich=1)
p["spuren"][7]["p"].update(typ=0, sample=0, folgt=1, keyref=0, midich=2)          # gewählt in C, gespielt in D → 2 Halbtöne höher
p["spuren"][0]["p"].update(midich=3)
m0 = p["muster"][0]
for i in (0, 4, 8, 12):
    m0["spuren"][4][i] = modell.schritt(note=0 if i < 8 else 2)
    m0["spuren"][0][i] = modell.schritt(versatz={0: 0, 4: 50, 8: -50, 12: 0}[i])
m0["spuren"][7][0] = modell.schritt()
p["akkorde"] = {"stufen": [0, 2, 0, 0, 0, 0, 0, 0], "n": 2, "schritte": 16}
m = neue_maschine()
for b in modell.befehle(p):
    m.befehl(b)
m.befehl({"c": "play", "an": 1})
aus, midi = rechnen(m, 4.0)                        # zwei Takte bei 120 BPM
an = [(f, d[0] & 15, d[1]) for f, d in midi if d[0] & 0xF0 == 0x90]
schritt_f = RATE * 60 / 120 / 4
bass = [n for f, c, n in an if c == 0]
pruef(bass[:8] == [38, 38, 40, 40, 40, 40, 41, 41], f"Akkordfolge schiebt den Bass im zweiten Takt und bleibt in der Skala (D D E E · E E F F): {bass[:8]}")
smp = [n for f, c, n in an if c == 1]
pruef(smp[:2] == [36 + 7 + 2, 36 + 7 + 4], f"Sample-Spur zieht mit Tonart und Akkord mit: {smp[:2]}")
kick = [f / schritt_f for f, c, n in an if c == 2][:4]
pruef(all(abs(a - b) < 0.03 for a, b in zip(kick, [0, 4.5, 7.5, 12])), f"Mikro-Timing: Schläge bei Schritt {[round(x, 2) for x in kick]} (soll 0 · 4,5 · 7,5 · 12)")
# 1.29: „Akkord in der Leiter“ (folgt = 3) – die Melodie wandert Stufe für Stufe mit dem Akkord (Terz bleibt Terz), Synth und Sample
p3 = modell.neues_projekt()
p3["grundton"], p3["skala"] = 2, "Moll"
p3["g"]["bpm"] = 120
p3["spuren"][5]["p"].update(typ=1, folgt=3, midich=4, okt=0)
p3["spuren"][7]["p"].update(typ=0, sample=0, folgt=3, keyref=0, midich=5)
for i, n_ in ((0, 3), (4, 7), (8, 0), (12, 2)):
    p3["muster"][0]["spuren"][5][i] = modell.schritt(note=n_)
    p3["muster"][0]["spuren"][7][i] = modell.schritt(note=n_)
p3["akkorde"] = {"stufen": [0, -4, 0, 0, 0, 0, 0, 0], "n": 2, "schritte": 16}         # i – VI (D-Moll – B-Dur)
m = neue_maschine()
for b in modell.befehle(p3):
    m.befehl(b)
m.befehl({"c": "play", "an": 1})
aus, midi = rechnen(m, 4.0)
an3 = [(d[0] & 15, d[1]) for f, d in midi if d[0] & 0xF0 == 0x90]
mel3 = [n for c, n in an3 if c == 3][:8]
smp3 = [n for c, n in an3 if c == 4][:8]
# Takt 1 (D-Moll): F A D E · Takt 2 (B-Dur, eine Stufe VI): D F Bb C – Terz, Quinte, Grundton, Sekunde des neuen Akkords, alles in der Leiter
pruef(mel3 == [41, 45, 38, 40, 38, 41, 34, 36], f"Akkord in der Leiter (Synth): Terz bleibt Terz, Quinte bleibt Quinte: {mel3}")
pruef([x - smp3[0] for x in smp3] == [x - mel3[0] for x in mel3], f"Akkord in der Leiter (Sample): dieselben Schritte: {smp3}")
rechnen(m, 0.4)                                     # mitten in den Takt hinein
m.befehl({"c": "szene", "v": 0b00010001})
rechnen(m, 0.05)
vorher = int(m.kern.zustand()[37])
rechnen(m, 2.1)
pruef(vorher == 0 and int(m.kern.zustand()[37]) == 0b00010001, "Stumm-Szene schaltet erst auf dem nächsten Takt um")
m.befehl({"c": "play", "an": 0})
m.befehl({"c": "szene", "v": 0})
rechnen(m, 0.1)
pruef(int(m.kern.zustand()[37]) == 0, "… im Stand sofort")
p = presets.werk("Zappelwald")
klaenge_ = []
for art in (None, 0, 1, 2):
    m = neue_maschine()
    for b in modell.befehle(p):
        m.befehl(b)
    if art is not None:
        m.befehl({"c": "g", "k": "fx2_art", "v": art})
        for t_ in (2, 5):
            m.befehl({"c": "p", "t": t_, "k": modell.PI["fx2"], "v": 1.0})
    m.befehl({"c": "muster", "m": 2})
    m.befehl({"c": "play", "an": 1})
    aus, _ = rechnen(m, 3.0)
    klaenge_.append(aus)
pruef(all(np.isfinite(x).all() and np.abs(x).max() <= 1.0 for x in klaenge_) and all(float(np.abs(klaenge_[i] - klaenge_[0]).mean()) > 0.002 for i in (1, 2, 3))
      and float(np.abs(klaenge_[1] - klaenge_[3]).mean()) > 0.002, "Phaser, Flanger und Bit-Brecher: sauber, hörbar und voneinander verschieden")
p = generator.erzeugen("Tekk", saat=3)
pruef(p["akkorde"]["n"] == 4 and all(p["spuren"][i]["p"]["folgt"] == 1 for i in (4, 6)) and p["spuren"][5]["p"]["folgt"] in (1, 3) and len(p["kette_n"]) == len(p["kette"])
      and all(s is None or s[1] in (0, 12) for mu in p["muster"] for s in mu["spuren"][4]), "Würfel: vier Akkorde, Bass steht auf dem Grundton und folgt")
alt_p = modell._packen(p)
for mu in alt_p["muster"]:
    for sp in mu["spuren"]:
        for kk in sp:
            sp[kk] = sp[kk][:6]                    # so sahen Schritte vor dem Mikro-Timing aus
del alt_p["akkorde"], alt_p["kette_n"], alt_p["szenen"]
neu_p = modell._entpacken(alt_p)
_ohne_versatz = [{**mu, "spuren": [[(s_[:6] + [0]) if s_ else s_ for s_ in sp_] for sp_ in mu["spuren"]]} for mu in p["muster"]]   # (der Groove liegt im Versatz)
pruef(neu_p["muster"] == _ohne_versatz and neu_p["akkorde"]["n"] == 1 and neu_p["szenen"] == [None] * 8 and neu_p["kette_n"] == [1] * len(p["kette"]), "ältere Projekte laden weiterhin")

print("Stimmung und Lautheit")
sys.path.insert(0, os.path.join(os.path.dirname(HIER), "werkzeug"))
import klang_messen  # noqa: E402


def solo_messen(p, spur, muster_nr=2, sek=3.0, note=None):
    m = neue_maschine()
    for b in modell.befehle(p):
        m.befehl(b)
    m.befehl({"c": "g", "k": "solomask", "v": 1 << spur})
    for k_ in ("dly", "rev", "fx2", "sc", "drive", "var"):
        m.befehl({"c": "p", "t": spur, "k": modell.PI[k_], "v": 0})
    m.befehl({"c": "g", "k": "folge_n", "v": 1})
    if note is not None:
        m.befehl({"c": "trig", "t": spur, "n": note, "v": 110})
    else:
        m.befehl({"c": "muster", "m": muster_nr})
        m.befehl({"c": "play", "an": 1})
    aus, _ = rechnen(m, sek)
    return aus[:, 0].astype(np.float64)


# 1. Synths spielen genau die Töne, die dastehen (Bezug: A = 440 Hz)
p = modell.neues_projekt()
p["grundton"] = 2
p["spuren"][4]["p"].update(typ=1, wave=2, cut=1.0, envmod=0, decay=1.0, okt=1, sub=0)
abw = []
for note in (0, 3, 7, 12):
    x = solo_messen(p, 4, note=note, sek=0.5)
    ton, sicher = klang_messen.tonhoehe(x)
    abw.append(abs(ton - (38 + 12 + note)))
pruef(max(abw) < 0.05, f"Synth-Töne stimmen auf {max(abw) * 100:.1f} Cent genau (D, F, A, D)")
# 2. Gewürfelte Tracks: jeder Klang mit eigenem Ton liegt auf einem Ton der Skala
schief, geprueft, hat_db, snare_db, kick_db = [], 0, [], [], []
for stil in generator.STIL_NAMEN:
    for saat in (1, 2, 3):
        p = generator.erzeugen(stil, saat=saat)
        skala = modell.SKALEN[p["skala"]]
        for i, sp in enumerate(p["spuren"]):
            if sp["p"]["typ"] >= 0.5:
                continue
            kennung = sp["eigen"] or klang.NAMEN[int(sp["p"]["sample"])]
            mk = klang.merkmal(kennung)
            if i in (0, 1, 2):
                {0: kick_db, 1: snare_db, 2: hat_db}[i].append(mk["laut"] + 20 * np.log10(sp["p"]["vol"]))
            if sp["p"]["folgt"] >= 0.5 and mk["ton"] is not None:
                geprueft += 1
                klasse = (mk["ton"] + sp["p"]["tune"] - p["grundton"]) % 12
                ziele = [0, 7] if i == 0 else (skala if i == 3 else [0])
                naechster = min(min(abs(klasse - s), 12 - abs(klasse - s)) for s in ziele)
                if naechster > 0.06:
                    schief.append((stil, saat, sp["name"], kennung, round(naechster, 2)))
pruef(geprueft > 25 and not schief, f"{geprueft} tonale Klänge in {3 * len(generator.STIL_NAMEN)} Würfen: alle auf die Tonart gestimmt {schief[:3]}")
# (ab 1.39 hat die Snare je Stil ihren eigenen Platz – Dubstep und Glitch-Hop lauter, Dub-Techno leiser –, und die Kick liegt auf
#  einem Nenn-Pegel mit Tiefbass-Maß: darum etwas mehr Streuung und ein kleinerer Abstand als mit einem Pegel für alle)
pruef(np.std(snare_db) < 2.6 and np.std(hat_db) < 2.8 and np.mean(kick_db) - np.mean(snare_db) > 2.0 and np.mean(snare_db) - np.mean(hat_db) > 4,
      f"Lautheit: Kick {np.mean(kick_db):.1f} dB · Snare {np.mean(snare_db):.1f} ± {np.std(snare_db):.1f} · Hat {np.mean(hat_db):.1f} ± {np.std(hat_db):.1f}")
pruef(len(klang.becken("zu")) >= 12 and len(klang.becken("offen")) >= 8 and len(klang.snares()) >= 12,
      f"zur Auswahl: {len(klang.becken('zu'))} geschlossene Hats, {len(klang.becken('offen'))} offene, {len(klang.snares())} Snares/Claps")
# 3. Hörprobe in Zahlen: ein gestimmter tonaler Klang klingt wirklich auf dem Grundton
p = presets.werk("Nebeltanz")
x = solo_messen(p, 3, note=0, sek=1.0)
ton, sicher = klang_messen.tonhoehe(x)
pruef(abs((ton - 2) % 12) < 0.1 or abs((ton - 2) % 12 - 12) < 0.1, f"Handpan-Klang im Preset Nebeltanz klingt auf D ({ton:.2f})")
pruef(set(klang.merkmal(k) is not None for k in [x_ for g_, _ in klang.GRUPPEN for x_ in klang.auswahl(g_)]) == {True}, "jeder Klang ist vermessen")

# 4. Würfel-Arten: jeder Stil in jeder Art – zwölf Muster, alles Tonale gestimmt, und die Art macht hörbar einen Unterschied
schief, instr, leer = [], 0, []
for stil in generator.STIL_NAMEN:
    for art in generator.ART_NAMEN:
        p = generator.erzeugen(stil, saat=7, art=art)
        # ab 1.59: eine Überraschung füllt zusätzlich den Platz 13 (D2)
        if sum(1 for mu in p["muster"] if not modell.muster_leer(mu)) != (14 if p.get("ueberraschung") else 13) or any(k_.startswith("_") for k_ in p):
            leer.append((stil, art))
        for i, sp in enumerate(p["spuren"]):
            if sp["p"]["typ"] < 0.5 and sp["p"]["folgt"] >= 0.5:
                mk = klang.merkmal(sp["eigen"] or klang.NAMEN[int(sp["p"]["sample"])])
                klasse = (mk["ton"] + sp["p"]["tune"] - p["grundton"]) % 12
                ziele = [0, 7] if i == 0 else (modell.SKALEN[p["skala"]] if i == 3 else [0])
                if min(min(abs(klasse - s), 12 - abs(klasse - s)) for s in ziele) > 0.06:
                    schief.append((stil, art, sp["name"], sp["eigen"]))
        if art in ("Instrumente", "Verträumt") and p["spuren"][5]["p"]["typ"] < 0.5 and stil not in generator.KENNSTIMME_SYNTH:
            instr += 1
pruef(not leer and not schief, f"{len(generator.STIL_NAMEN) * len(generator.ART_NAMEN)} Würfe (Stil × Art): vollständig und gestimmt {leer[:2]} {schief[:2]}")
_n_instr = 2 * (len(generator.STIL_NAMEN) - len(generator.KENNSTIMME_SYNTH))         # (Acid und Hi-Tech behalten ihren Synth-Lead – ihre Kennstimme)
pruef(instr >= _n_instr - 2, f"Instrumente/Verträumt: in {instr} von {_n_instr} Würfen spielt ein Instrument die Melodie")
a_, b_ = generator.erzeugen("Tekk", saat=3, art="Minimal", bau="Grundform"), generator.erzeugen("Tekk", saat=3, art="Wild", bau="Grundform")
zahl = lambda p_: sum(1 for mu in p_["muster"][:13] for sp_ in mu["spuren"] for s_ in sp_ if s_)   # noqa: E731
pruef(zahl(a_) < 0.8 * zahl(b_), f"Minimal hat deutlich weniger Schritte als Wild ({zahl(a_)} gegen {zahl(b_)})")
pruef(generator.erzeugen("Tekk", saat=5) == generator.erzeugen("Tekk", saat=5, art="Klassisch") and generator.erzeugen("Tekk", saat=5)["art"] == "Klassisch",
      "ohne Angabe wird klassisch gewürfelt (alte Saaten ergeben dieselben Tracks)")

# 5. Effekt-Spur: Rauschen bleibt Hintergrund, nichts wird hochgezogen
laut_fx = []
for stil in generator.STIL_NAMEN:
    for saat in range(1, 9):
        p = generator.erzeugen(stil, saat=saat, art=generator.ART_NAMEN[saat % len(generator.ART_NAMEN)] if saat > 3 else "Klassisch")
        sp = p["spuren"][7]
        if sp["p"]["typ"] < 0.5 and sp["name"] not in ("Ruf", "Pauke"):   # (Orchester: die Pauke ist ein Schlagwerk-Part, kein Effekt)
            kn = sp["eigen"] or klang.NAMEN[int(sp["p"]["sample"])]
            mk = klang.merkmal(kn)
            laut_fx.append((mk["laut"] + 20 * np.log10(max(1e-6, sp["p"]["vol"])), klang.rauschig(kn), kn, sp["p"]["vol"]))
rausch = [x for x in laut_fx if x[1]]
pruef(all(x[3] <= 0.61 for x in laut_fx) and all(x[0] <= -23 for x in rausch),
      f"Effekt-Spur in {len(laut_fx)} Würfen: nie über Pegel 0,6; Rauschen ({len(rausch)}-mal) höchstens {max([x[0] for x in rausch] or [-99]):.0f} dB")

# 6. Daumen und Festhalten
import geschmack  # noqa: E402
geschmack.laden(True)
p1 = generator.erzeugen("Downtempo", saat=21)
kick_k = p1["spuren"][0]["eigen"]
geschmack.raus(kick_k)
nie = [generator.erzeugen("Downtempo", saat=s_)["spuren"][0]["eigen"] for s_ in range(1, 60)]
pruef(kick_k not in nie, f"Daumen runter: „{kick_k[5:]}“ kommt in 59 Würfen nicht mehr vor")
geschmack.neutral(kick_k)
for _ in range(3):
    geschmack.gut(kick_k)
oft = [generator.erzeugen("Downtempo", saat=s_)["spuren"][0]["eigen"] for s_ in range(1, 200)].count(kick_k)
geschmack.neutral(kick_k)
normal = [generator.erzeugen("Downtempo", saat=s_)["spuren"][0]["eigen"] for s_ in range(1, 200)].count(kick_k)
pruef(oft > normal * 2, f"Daumen hoch: kommt deutlich öfter ({oft} statt {normal} von 199 Würfen)")
alt = generator.erzeugen("Tekk", saat=31, art="Instrumente")
neu = generator.festhalten(generator.erzeugen("Dub", saat=32, projekt=alt, skala=alt["skala"]), alt, [0, 4])
pruef(neu["spuren"][0] == alt["spuren"][0] and neu["spuren"][4] == alt["spuren"][4] and all(neu["muster"][m]["spuren"][t] == alt["muster"][m]["spuren"][t] for m in range(12) for t in (0, 4))
      and neu["spuren"][2] != alt["spuren"][2] and neu["fest"] == [0, 4], "Festhalten: Kick und Bass bleiben samt Schritten, der Rest ist neu")

# 7. Mehrere Lagen: je Ton spielt die nächstliegende Aufnahme – kaum gedehnt, richtige Tonhöhe
kenn = "frei/streich Violine 3"
lg = klang.lagen(kenn)
pruef(len(lg) >= 4 and all(abs(b_) > 1 for _, b_, _ in lg), f"Violine 3 hat {len(lg)} weitere Lagen ({[round(b_) for _, b_, _ in lg]} Halbtöne)")
m = neue_maschine()
slot = klang.frei_slot(kenn[5:])
basis = klang.merkmal(kenn)["ton"]
for cmd in ({"c": "p", "t": 5, "k": modell.PI["typ"], "v": 0}, {"c": "p", "t": 5, "k": modell.PI["sample"], "v": slot},
            {"c": "p", "t": 5, "k": modell.PI["decay"], "v": 1.0}, {"c": "p", "t": 5, "k": modell.PI["vol"], "v": 1.0}):
    m.befehl(cmd)
m.befehl({"c": "lagen", "t": 5, "s": [klang.frei_slot(k_[5:]) for k_, _, _ in lg], "b": [b_ for _, b_, _ in lg], "g": [g_ for _, _, g_ in lg]})
abw, dehnung = [], []
for note in (-12, -7, 0, 5, 12, 17):
    m.befehl({"c": "trig", "t": 5, "n": note, "v": 110})
    aus, _ = rechnen(m, 0.9)
    ton, sicher = klang_messen.tonhoehe(aus[2000:, 0].astype(np.float64))
    abw.append(abs(((ton - (basis + note)) + 6) % 12 - 6))
    dehnung.append(min(abs(note - b_) for b_ in [0.0] + [b_ for _, b_, _ in lg]))
    m.befehl({"c": "los", "t": 5})
    rechnen(m, 0.3)
pruef(max(abw) < 0.35, f"alle sechs Töne (eine Oktave tiefer bis anderthalb höher) stimmen auf {max(abw):.2f} Halbtöne")
pruef(max(dehnung) < 1.2, f"dafür wird keine Aufnahme mehr als {max(dehnung):.1f} Halbtöne gedehnt (ohne Lagen: bis 17)")
m.befehl({"c": "lagen", "t": 5, "s": [99999, -5, "x"], "b": [1e9, None], "g": []})
m.befehl({"c": "trig", "t": 5, "n": 3, "v": 110})
aus, _ = rechnen(m, 0.3)
pruef(np.isfinite(aus).all() and np.abs(aus).max() > 0.01, "unsinnige Lagen-Befehle stören nicht")
pruef(klang.lagen("frei/kick Dub 1") == [] and klang.lagen("kick/Rund") == [], "Trommeln und Einzelklänge bleiben einlagig")

# 8. Ganzen Wurf bewerten: die Chancen verschieben sich sanft – für die Klänge und für Stil + Art
geschmack.laden(True)
w_ = generator.erzeugen("Techno", saat=41, art="Orchester")
kl_ = [sp["eigen"] for sp in w_["spuren"] if sp["eigen"]]
mel = w_["spuren"][5]["eigen"]
def haeufig(n=150):  # noqa: E306
    return sum(1 for s_ in range(1, n) if generator.erzeugen("Techno", saat=s_, art="Orchester")["spuren"][5]["eigen"] == mel)
normal = haeufig()
for _ in range(3):
    geschmack.wurf(kl_, "Techno", "Orchester", False)
selten = haeufig()
arten_schlecht = [generator.art_waehlen(random.Random(i), "Techno") for i in range(400)].count("Orchester")
for _ in range(7):
    geschmack.wurf(kl_, "Techno", "Orchester", True)
oft = haeufig()
arten_gut = [generator.art_waehlen(random.Random(i), "Techno") for i in range(400)].count("Orchester")
pruef(selten <= normal and oft > max(normal, selten) and mel not in geschmack.laden()["raus"], f"Melodie-Klang des Wurfs: normal {normal}×, nach „passt nicht“ {selten}×, nach „passt“ {oft}× (nie verbannt)")
pruef(arten_gut > arten_schlecht * 1.5, f"„Gemischt“ zieht Orchester im Techno nach schlechten Würfen {arten_schlecht}×, nach guten {arten_gut}× von 400")
geschmack._stand = {"gut": {}, "raus": [], "punkte": {}, "arten": {}, "wuerfe": {"gut": 0, "schlecht": 0}}

# 9. Ketten sind verschieden, Tonarten wandern nur in verwandte
ketten = {tuple(generator.erzeugen("Tekk", saat=s_)["kette"]) for s_ in range(1, 41)}
pruef(len(ketten) >= 25, f"40 Würfe ergeben {len(ketten)} verschiedene Ketten")
def toene_(g_, s_):  # noqa: E306
    return {(g_ + x_) % 12 for x_ in modell.SKALEN[s_]}
rr = random.Random(5)
g_, s_ = 2, "Moll"
weg, schlecht, gleich = [], 0, 0
for i in range(300):
    erlaubt = generator.skalen_fuer(rr.choice(generator.STIL_NAMEN), rr.choice(generator.ART_NAMEN[1:]))
    g2, s2 = generator.naechste_tonart(g_, s_, erlaubt, rr)
    a_, b_ = toene_(g_, s_), toene_(g2, s2)
    gem = len(a_ & b_) / min(len(a_), len(b_))
    if s2 in erlaubt and (g2, s2) != (g_, s_) and (gem < 0.7 or g2 not in a_):
        schlecht += 1
    gleich += (g2, s2) == (g_, s_)
    weg.append(g2)
    g_, s_ = g2, s2
pruef(schlecht <= 12 and len(set(weg)) >= 6 and 5 < gleich < 240, f"300 Würfe: Tonart wandert durch {len(set(weg))} Grundtöne, blieb {gleich}-mal, {schlecht} unverwandte Sprünge (nur wenn der Stil nichts Verwandtes erlaubt)")
pruef(generator.naechste_tonart(2, "Moll", ["Moll"], random.Random(1))[1] == "Moll" and all(generator.naechste_tonart(2, "Moll", ["Moll", "Dur", "Dorisch", "Phrygisch"], random.Random(i_))[0] in (2, 4, 5, 7, 9, 10, 0) for i_ in range(60)),
      "aus D Moll geht es nur zu Grundtönen der D-Moll-Tonleiter")

# 10. „gut“ merkt den Klang mit seinen Einstellungen: der nächste Wurf bringt ihn genau so wieder
geschmack.laden(True)
w0 = generator.erzeugen("Downtempo", saat=21)
kk = w0["spuren"][0]["eigen"]
eing = dict(w0["spuren"][0]["p"], decay=0.33, drive=0.4, tune=w0["spuren"][0]["p"]["tune"] + 2.0, vol=w0["spuren"][0]["p"]["vol"] * 0.5)
geschmack.einstellung_merken(kk, 0, eing, tune_auto=w0["spuren"][0]["p"]["tune"], vol_auto=w0["spuren"][0]["p"]["vol"])
geschmack.gut(kk)
treffer = [generator.erzeugen("Downtempo", saat=s_, grundton=g_) for s_ in range(1, 40) for g_ in (0, 5)]
treffer = [(w_["spuren"][0]["p"], generator.erzeugen("Downtempo", saat=w_["saat"], grundton=w_["grundton"])) for w_ in treffer if w_["spuren"][0]["eigen"] == kk]
geschmack.neutral(kk)
ohne = generator.erzeugen("Downtempo", saat=21)["spuren"][0]["p"]
pruef(len(treffer) >= 3 and all(abs(q_["decay"] - 0.33) < 1e-6 and abs(q_["drive"] - 0.4) < 1e-6 for q_, _ in treffer) and abs(ohne["decay"] - 0.33) > 0.01,
      f"„gut“ mit Einstellungen: in {len(treffer)} späteren Würfen kommt der Klang mit Ausklang 33 und Zerre 40 wieder")
g0 = generator.erzeugen("Downtempo", saat=21, grundton=0)["spuren"][0]["p"]
geschmack.einstellung_merken(kk, 0, eing, tune_auto=w0["spuren"][0]["p"]["tune"], vol_auto=w0["spuren"][0]["p"]["vol"])
g1 = generator.erzeugen("Downtempo", saat=21, grundton=0)["spuren"][0]["p"]
geschmack.neutral(kk)
pruef(abs((g1["tune"] - g0["tune"]) - 2.0) < 0.01 and abs(g1["vol"] / g0["vol"] - 0.5) < 0.02, "Stimmung und Lautstärke bleiben als Abweichung erhalten (+2 Halbtöne, halbe Lautstärke) – auch in anderer Tonart")
geschmack._stand = {"gut": {}, "raus": [], "punkte": {}, "arten": {}, "einst": {}, "wuerfe": {"gut": 0, "schlecht": 0}}

print("Unsinn an die Ton-Maschine")
m = neue_maschine()
for b in modell.befehle(presets.werk("Finsterwald")):
    m.befehl(b)
m.befehl({"c": "play", "an": 1})
boese = [{"c": "p", "t": 0, "k": 0, "v": float("nan")}, {"c": "p", "t": 99, "k": 0, "v": 1}, {"c": "p", "t": 0, "k": 99, "v": 1}, {"c": "g", "k": 2, "v": float("inf")},
         {"c": "trig", "t": 0, "n": 100000, "v": 9999}, {"c": "trig", "t": -3, "n": 0}, {"c": "muster", "m": 77}, {"c": "len", "m": 0, "v": 0},
         {"c": "len", "m": 0, "v": 5000}, {"c": "tlen", "m": 0, "t": 0, "v": -4}, {"c": "schritte", "m": 0, "t": 0, "d": "00"}, {"c": "p", "t": 4, "k": modell.PI["cut"], "v": -50},
         {"c": "p", "t": 4, "k": modell.PI["res"], "v": 50}, {"c": "p", "t": 0, "k": modell.PI["sample"], "v": 99999}, {"c": "p", "t": 0, "k": modell.PI["tune"], "v": 5000},
         {"c": "g", "k": "bpm", "v": 0}, {"c": "g", "k": "bpm", "v": 1e5}, {"c": "g", "k": "dly_time", "v": 1e5}, {"c": "g", "k": "stutter", "v": 1e5}, {"c": "g", "k": "swing", "v": 9},
         {"c": "auto", "m": 2, "z": ["g", 9], "d": [float("nan"), 1e9, 0.3] + [None] * 61}, {"c": "auto", "m": 2, "z": ["p", 4, 5], "d": [0.2] * 64}, {"c": "los", "t": 44}]
schlimm = 0
for b in boese:
    try:
        m.befehl(b)
    except Exception:
        pass
    a_, b_ = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)
    for i in range(40):
        m._lauf(BLOCK, None, None, a_, b_, [(0, bytes([0x90, 127, 127])), (5, bytes([0xF8])), (300, bytes([0x80, 0, 0]))] if i == 3 else [])
        schlimm += int(not np.isfinite(a_).all() or np.abs(a_).max() > 1.0)
pruef(schlimm == 0, f"{len(boese)} unsinnige Befehle: der Ton bleibt sauber und begrenzt")

print("Effekte, Eingang, Live-Noten")
p = generator.erzeugen("Acid", saat=3)
m = neue_maschine()
for b in modell.befehle(p):
    m.befehl(b)
m.befehl({"c": "g", "k": "in_gain", "v": 1.0})
m.befehl({"c": "g", "k": "in_rev", "v": 0.8})
t = np.arange(RATE * 2) / RATE
ein = (0.3 * np.sin(2 * np.pi * 220 * t) * (t < 0.5)).astype(np.float32)
aus, _ = rechnen(m, 2.0, ein=ein)
pruef(np.abs(aus[:RATE // 2]).max() > 0.1, "Eingang ist zu hören")
pruef(np.abs(aus[int(RATE * 0.7):RATE]).max() > 0.003, "Eingang hat Hall-Fahne")
m.befehl({"c": "play", "an": 1})
for k, v in (("stutter", 1.0), ("fill", 1), ("build", 1), ("filter", 0.2), ("breakmask", 1), ("drive", 0.7)):
    m.befehl({"c": "g", "k": k, "v": v})
    aus, _ = rechnen(m, 1.0)
    pruef(np.isfinite(aus).all() and np.abs(aus).max() <= 1.0, f"{k}: sauber")
for k in ("stutter", "fill", "build", "breakmask"):
    m.befehl({"c": "g", "k": k, "v": 0})
m.befehl({"c": "g", "k": "filter", "v": 0.5})
m.befehl({"c": "g", "k": "rec", "v": 1})
m.befehl({"c": "g", "k": "midi_track", "v": 5})
ev = {10 * BLOCK: [(10, bytes([0x90, 50, 100]))], 30 * BLOCK: [(0, bytes([0x80, 50, 0]))]}
rechnen(m, 0.5, midi_fn=lambda f: ev.get(f, []))
z = m.kern.zustand()
pruef(z[19] >= 1 and int(z[20]) == 5, f"Live-Note wird zum Aufnehmen gemeldet (Spur {int(z[20]) + 1}, Schritt {int(z[21]) + 1})")
m.befehl({"c": "play", "an": 0})
aus, _ = rechnen(m, 6.0)
pruef(np.abs(aus[-RATE:]).max() < 0.01, "nach Stop wird es still")

print("MIDI-Clock als Slave")
p = generator.erzeugen("Techno", saat=5)
m = neue_maschine()
for b in modell.befehle(p):
    m.befehl(b)
m.befehl({"c": "g", "k": "clock_src", "v": 1})
fremd = 141.0
tick = RATE * 60 / fremd / 24
zeiten = [int(RATE * 0.2 + i * tick) for i in range(24 * 4 * 6)]
plan = {}
plan.setdefault((zeiten[24] - 1) // BLOCK, []).append(((zeiten[24] - 1) % BLOCK, b"\xfa"))
for f in zeiten:
    plan.setdefault(f // BLOCK, []).append((f % BLOCK, b"\xf8"))
aus, _ = rechnen(m, 9.0, midi_fn=lambda f: plan.get(f // BLOCK, []))
z = m.kern.zustand()
pruef(abs(z[4] - fremd) < 0.5, f"erkennt das fremde Tempo ({z[4]:.1f} statt {fremd})")
pruef(z[0] == 1 and np.abs(aus[RATE * 2:]).max() > 0.2, "startet mit dem fremden Start und spielt")
schritte_soll = (len([f for f in zeiten if f < 9 * RATE - BLOCK]) - 24 - 1) / 6
ist = z[18] * 16 + z[1] % 16
pruef(abs((schritte_soll % 32) - z[1]) <= 1.01, f"Position stimmt (Schritt {z[1]:.0f}, soll {schritte_soll % 32:.1f}) [{ist:.0f}]")

print("Speichern und Laden")
pfad = os.path.join(TMP, "projekte", "x.json")
modell.speichern(pfad, p)
pruef(modell.laden(pfad) == p, "Projekt kommt unverändert zurück")
p2 = generator.spur_wuerfeln(modell.laden(pfad), 1, 5, saat=1)
pruef(p2["muster"][1]["spuren"][5] != p["muster"][1]["spuren"][5] and p2["muster"][1]["spuren"][0] == p["muster"][1]["spuren"][0],
      "eine Spur würfeln lässt die anderen in Ruhe")

print()

print("11. Die USB-Buchse „Zynthian als MIDI-Gerät“ wird erkannt (dorthin darf nie gesendet werden)")


class _P:
    def __init__(self, name, aliases=()):
        self.name, self.aliases = name, list(aliases)


import maschine as _ma  # noqa: E402
_sg = _ma.Maschine._sackgasse
pruef(_sg(_P("system:midi_playback_1", ["alsa_pcm:f_midi/midi_playback_1", "out-hw-3-0-0-f-midi"])), "über den Zweitnamen erkannt")
pruef(_sg(_P("system:out-hw-3-0-0-f-midi")) and _sg(_P("a2j:f_midi [20] (playback): f_midi")), "über den Namen erkannt (beide Schreibweisen)")
pruef(not _sg(_P("system:midi_playback_2", ["out-hw-4-0-0-TR-8S"])) and not _sg(_P("ttymidi:MIDI_out")), "TR-8S und MIDI-Buchse bleiben Ziele")
# 2^18 Blöcke: so lange dauert es, bis die Weck-Leitung des Ton-Servers (16 Seiten zu 16 KiB) voll ist
pruef(abs(262144 * 128 / 48000 - 699.05) < 0.01, "Rechnung zum Fehler: 262144 Blöcke × 128 / 48000 = 699 s – genau der beobachtete Abstand")

print("Stile nachgeschärft (0.60): Hip-Hop, Dub, Ambient-Techno, Synthwave, Hardtekk, Klang-Charakter")
_hh = [generator.erzeugen("Hip-Hop", saat=s, bau="Grundform") for s in range(36)]
_arten = {p_["hiphop_art"] for p_ in _hh}
pruef(_arten == {"Boom Bap", "Lo-Fi", "Trap"}, f"Hip-Hop würfelt drei Spielarten: {sorted(_arten)}")
_ok = True
for p_ in _hh:
    bpm, sw, hart = p_["g"]["bpm"], p_["g"]["swing"], p_["hiphop_art"]
    vers = p_["muster"][1]["spuren"]
    sn = [i for i, s_ in enumerate(vers[1][:32]) if s_ and s_[0] >= 100]
    if hart == "Trap":
        _ok &= 134 <= bpm <= 150 and sw <= 0.03 and sn == [8, 24]
    else:
        _ok &= bpm <= 96 and sw >= 0.13 and (set(sn) <= {4, 12, 20, 28, 29}) and len(sn) >= 2
    _ok &= p_["titel"][1] == "Strophe" and p_["titel"][2] == "Hook" and not any(vers[5][:32])      # die Strophe lässt Platz für die Stimme
_trap = next(p_ for p_ in _hh if p_["hiphop_art"] == "Trap")
pruef(_ok, "Hip-Hop: Boom Bap/Lo-Fi mit Swing und Snare auf Zwei und Vier, Trap im halben Tempo mit Clap auf der Drei; Strophe ohne Melodie")
pruef(any(s_ and s_[4] >= 2 for mu in _trap["muster"][:13] for s_ in mu["spuren"][2]) and "808" in (_trap["spuren"][4].get("eigen") or "808"),
      "Trap: Hat-Wirbel und 808-Bass")
_akk = [p_["spuren"][6] for p_ in _hh]
pruef(all(a_["p"]["typ"] >= 0.5 or "Lofi Akkord" in a_.get("eigen", "") or a_["name"] == "Fläche" for a_ in _akk),
      "Hip-Hop-Akkorde sind echte Akkorde (Lo-Fi-Akkord-Aufnahme oder Synth mit Akkord), nie ein einzelner Instrumententon")
_weich = []
for stil in ("Tekk", "Hardtekk", "Techno", "Acid", "Psy-Bounce"):
    for s in range(25):
        p_ = generator.erzeugen(stil, saat=700 + s)
        for i in (1, 2, 3, 7):
            k_ = p_["spuren"][i].get("eigen") or ""
            if p_["spuren"][i]["name"] in p_["ausreisser"] or any(w in k_ for w in generator.HART_ERLAUBT):
                continue                                           # der seltene Ausreißer darf – und die harten Maschinen-Klänge
            if any(w in k_ for w in generator.WEICHE_WORTE):
                _weich.append((stil, i, k_))
pruef(not _weich, f"harte Stile ziehen keine weichen Rasseln, Besen, Lo-Fi- oder Hip-Hop-Trommeln {_weich[:3]}")
_hk = [generator.erzeugen("Hardtekk", saat=s, bau="Grundform") for s in range(20)]
pruef(all({4, 12, 20} <= {k for k, s_ in enumerate(p_["muster"][2]["spuren"][1][:32]) if s_} and not {2, 6, 10, 14, 18, 22, 26} & {k for k, s_ in enumerate(p_["muster"][2]["spuren"][1][:32]) if s_} for p_ in _hk),
      "Hardtekk: Clap auf Zwei und Vier statt Snare auf jedem Off-Beat")
_dub = [generator.erzeugen("Dub", saat=s) for s in range(20)]
_skank = all(k % 8 != 0 for p_ in _dub for mu in p_["muster"][:13] for k in range(32) if mu["spuren"][6][k])
pruef(_skank, "Dub: der Skank sitzt immer neben dem Schlag (Zwei und Vier oder das „und“), nie auf Eins oder Drei")
_dub_stimmen = ("Melodica", "Posaune", "Trompete", "sax", "Saxello", "Horn", "Bläser", "Mundharmonika", "Chromonika", "Orgel", "Chop", "flöte", "Flöte", "Okarina",
                "Shehnai", "Sitar", "Kalimba", "Mbira", "Balafon", "Handpan", "Zungentrommel", "Dan Tranh", "Koto")
pruef(all(any(w in (p_["spuren"][5].get("eigen") or "") for w in _dub_stimmen) for p_ in _dub
          if p_["spuren"][5].get("eigen") and p_["spuren"][5]["name"] not in p_["ausreisser"]),
      "Dub: Melodica, Bläser, Flöte oder Orgel singen – im Ethno-Dub Shehnai, Sitar, Kalimba, Handpan, Zither")
pruef(sum(any("p:6:dly" in (mu.get("auto") or {}) for mu in p_["muster"]) for p_ in _dub) >= 12, "Dub: Echo-Würfe auf dem Skank")
_amb = [generator.erzeugen("Ambient-Techno", saat=s) for s in range(20)]
pruef(sum(p_["spuren"][5]["p"]["typ"] < 0.5 for p_ in _amb) >= 16, "Ambient-Techno: ein weiches Instrument statt der Acid-Linie")
_sw_intro = []
for s in range(30):
    p_ = generator.erzeugen("Synthwave", saat=s)
    mel = [i for i, s_ in enumerate(p_["muster"][0]["spuren"][5][:32]) if s_]
    if mel and max(mel) < 16 and not any(p_["muster"][0]["spuren"][4]):
        _sw_intro.append(s)
pruef(not _sw_intro, f"Synthwave: kein Intro aus einem halben Arpeggio mehr {_sw_intro[:3]}")
_aus = [generator.erzeugen(st_, saat=s) for st_ in ("Tekk", "Dub", "Hip-Hop", "Psytrance") for s in range(60)]
_anteil = sum(bool(p_["ausreisser"]) for p_ in _aus) / len(_aus)
pruef(0.02 <= _anteil <= 0.2 and all(set(p_["ausreisser"]) <= {s_["name"] for s_ in p_["spuren"]} for p_ in _aus),
      f"Ausreißer: selten ein verspielter Klang, der nicht zum Stil gehört ({100 * _anteil:.0f} % der Würfe)")
_gr = generator.erzeugen("Hip-Hop", saat=4, bau="Grundform")
_gs = [s_[6] for mu in _gr["muster"][:13] for s_ in mu["spuren"][1] if s_ and s_[0] >= 100]
pruef(_gr["g"]["leben"] > 0 and (_gr["hiphop_art"] == "Trap" or (_gs and min(_gs) > 0)),
      f"Groove: im Hip-Hop liegt die Snare hinter dem Schlag ({_gr['hiphop_art']}, Versatz {sorted(set(_gs))[:4]}), Lebendigkeit {_gr['g']['leben']}")
_ps = generator.erzeugen("Psytrance", saat=4)
pruef(not any(s_ and s_[6] for mu in _ps["muster"][:13] for t_ in (1, 2) for s_ in mu["spuren"][t_]), "Groove: Psy bleibt auf dem Raster (nur die Anschlagstärke lebt)")
_st = [generator.erzeugen(st_, saat=s) for st_ in ("Tekk", "Hip-Hop", "Psytrance", "Techno") for s in range(40)]
_chops = [p_ for p_ in _st if p_["spuren"][5]["name"] == "Chop"]
_rufe = [p_ for p_ in _st if p_["spuren"][7]["name"] == "Ruf"]
pruef(not _chops and not _rufe, f"0.88: keine Vocal-Chops und keine Rufe mehr von selbst ({len(_chops)} Chops, {len(_rufe)} Rufe)")
_sprache = [(st_, s, sp_["eigen"]) for st_ in generator.STIL_NAMEN for s in range(12) for a_ in ("Gemischt",)
            for sp_ in generator.erzeugen(st_, saat=s, art=a_)["spuren"]
            if sp_.get("eigen") and any(w in sp_["eigen"] + " " for w in generator.WUERFEL_NIE)]
pruef(not _sprache, f"0.88: kein Sprach- oder Stimmen-Sample kommt von selbst in einen Wurf {_sprache[:3]}")
pruef(len(klang.lagen("frei/stimme Gesang 5")) >= 3 and klang.merkmal("frei/stimme Ruf Are You Ready")["ton"] is None,
      "Stimmen: gesungene Töne als spielbares Instrument (Lagen), Rufe werden nicht in die Tonart gezogen")
import modell as _mo  # noqa: E402
pruef(_mo.akzent_waehlen(9, 2, 0.1) == "fill" and _mo.akzent_waehlen(9, 2, 0.1, "fill") == "luft" and _mo.akzent_waehlen(1, 4, 0.1) is None
      and _mo.akzent_waehlen(2, 3, 0.1) == "echo" and _mo.akzent_waehlen(9, 2, 0.9) is None and _mo.akzent_waehlen(3, 1, 0.5) is None,
      "Übergangs-Akzente: nur an Wendepunkten, nie zweimal dieselbe Art, gleich volle Teile ohne Akzent")
_kn = [2, 3, 1, 6, 9, 8, 11]
pruef(_mo.ROLLE[_mo.kette_anschluss([1, 3, 2], 1, _kn, 3)[1]] != "break" and _mo.ROLLE[_mo.kette_anschluss([1, 9, 2], 1, _kn, 9)[1]] != "aufbau",
      "mitten im Break oder Aufbau gewürfelt: weiter in einem vollen Teil, nicht erst noch einmal Break")
_brk = [n_ for st_ in ("Tekk", "Dub", "Psytrance", "Hip-Hop") for s in range(10) for m_, n_ in zip(generator.erzeugen(st_, saat=s)["kette"], generator.erzeugen(st_, saat=s)["kette_n"]) if m_ == 3]
pruef(_brk and max(_brk) <= 8, f"Breaks in der Lied-Kette: ein Breakdown ist ein Liedteil von 4–16 Takten (ab 1.15, vorher 2–4): {sorted(set(_brk))} Durchläufe")
_neu = ["kick Linn 1", "snare Linn", "hat CR78 zu", "kick 808 Boom 1", "bass 808 sauber 1", "taste Lofi Keys 3", "ton Lofi Akkord Moll9", "blas Melodica 1",
        "snare Boom Bap 1", "hat Trap zu 1", "fx Scratch 1"]
pruef(all(n_ in klang.frei_liste() for n_ in _neu) and all(klang.merkmal("frei/" + n_) for n_ in _neu), "neue Klänge (Trommel-Maschinen, Hip-Hop, Melodica) da und vermessen")

print("Bassmusik (0.81): Dubstep und Glitch-Hop, Wobble-Bass, Downtempo satter")
_ds = [generator.erzeugen("Dubstep", saat=s, bau="Grundform") for s in range(20)]
_gh = [generator.erzeugen("Glitch-Hop", saat=s, bau="Grundform") for s in range(20)]
pruef(all(p_["hiphop_art"] == "Dubstep" and 138 <= p_["g"]["bpm"] <= 142 and p_["g"]["swing"] == 0 for p_ in _ds), "Dubstep: 138–142 BPM, gerade")
pruef(all(p_["hiphop_art"] == "Glitch-Hop" and 100 <= p_["g"]["bpm"] <= 112 for p_ in _gh), "Glitch-Hop: 100–112 BPM")
_voll = [p_["muster"][2]["spuren"] for p_ in _ds]
pruef(all(sp[1][8] and sp[1][24] and not sp[1][4] for sp in _voll), "Dubstep: halbes Tempo – Snare auf der Drei, nicht auf der Zwei")
_wob = [p_ for p_ in _ds if p_["spuren"][4]["p"]["typ"] >= 0.5]
pruef(len(_wob) >= 10 and all("p:4:wob" in p_["muster"][2]["auto"] for p_ in _wob), f"Dubstep: meist Synth-Bass mit Wobble-Automation ({len(_wob)}/20)")
pruef(any(len(set(p_["muster"][2]["auto"]["p:4:wob"].values())) >= 2 for p_ in _wob), "mindestens ein Wurf wechselt die Wobble-Rate innerhalb des Musters")
pruef(all(any(x_ and x_[4] >= 3 for x_ in p_["muster"][2]["spuren"][1]) for p_ in _gh), "Glitch-Hop: Snare-Stotter (Wirbel ≥ 3)")
pruef(modell.auto_ziel("p:4:wob") == ("p", 4, modell.PI["wob"]), "Wobble lässt sich automatisieren (p:4:wob)")
_dt = [generator.erzeugen("Downtempo", saat=s) for s in range(30)]
_satt = sum(1 for p_ in _dt if "Satt" in (p_["spuren"][0]["eigen"] + p_["spuren"][1]["eigen"] + p_["spuren"][4]["eigen"] + p_["spuren"][6]["eigen"]))
pruef(_satt >= 15, f"Downtempo greift zu den satten Klängen ({_satt}/30)")
pruef(all(any(p_["muster"][2]["spuren"][4]) for p_ in _dt), "Downtempo: immer ein Bass")

print("Arrangeur (0.85): Variationen aus einem Motiv, Dichte je Energie, Effekte nur auf der Eins")
_fremd, _dicht, _fx, _n = 0, 0, 0, 0
for st_ in ("Tekk", "Techno", "Acid", "Downtempo", "Hip-Hop", "Synthwave", "Dubstep", "Psytrance", "Ambient-Techno", "Dub"):
    for sd_ in range(6):
        p_ = generator.erzeugen(st_, saat=sd_)
        fam_ = generator.bau_familie(st_)
        mus_ = p_["muster"]

        def _sp(nr, t):
            return {k: v for k, v in enumerate(mus_[nr]["spuren"][t][:mus_[nr]["len"]]) if v}
        ref_ = _sp(2, 5)
        if len(ref_) >= 3:
            for nr in (6, 7):
                x_ = _sp(nr, 5)
                if x_:
                    _n += 1
                    _fremd += generator._aehnlich(x_, ref_) < 0.3
        for nr in range(13):
            e_ = generator.ENERGIE[nr] - 1
            if generator._je_takt(_sp(nr, 5), mus_[nr]["len"]) > generator.ARR[fam_]["lead"][e_]:
                _dicht += 1
            if fam_ not in ("psy", "core", "dub") and p_["spuren"][7]["name"] != "Ruf" and any(k for k in _sp(nr, 7)):   # (Dub: der Mischer setzt Sirene und Feder an die Phrasen-Enden)
                _fx += 1
pruef(_n > 20 and _fremd <= _n * 0.15, f"Voll 2 und Voll 3 spielen dieselbe Melodie wie Voll (abgewandelt) – fremd nur {_fremd} von {_n}")
pruef(_dicht == 0, f"Melodie nie dichter, als die Energie des Platzes erlaubt ({_dicht} zu dicht)")
pruef(_fx == 0, f"Effekt-Spur: nur ein Einschlag auf der Eins ({_fx} Muster mit Schlägen mitten drin)")
_s = {k: [100, 0, 1, 100, 1, 0, 0] for k in range(32)}
pruef(generator._je_takt(generator.ausduennen(_s, 6)) == 6 and 0 in generator.ausduennen(_s, 6) and 16 in generator.ausduennen(_s, 6),
      "Ausdünnen lässt die Eins jedes Takts stehen")

_ges = [(st_, sd_, sp_.get("eigen")) for st_ in generator.STIL_NAMEN for sd_ in range(8) for sp_ in generator.erzeugen(st_, saat=sd_)["spuren"]
        if any(w_ in sp_.get("eigen", "") + " " for w_ in generator.WUERFEL_NIE)]
pruef(not _ges, f"kein Geschrei (Ork-Rufe, Growls, Schreie) von selbst im Track {_ges[:3]}")

print("Tempo-Ziel (0.87): jeder Stil wird für das gewünschte Tempo neu gerechnet")


def _anschlaege(p_, spuren_):
    return sum(1 for mu_ in p_["muster"] for t_ in spuren_ for s_ in mu_["spuren"][t_][:mu_["len"]] if s_)


_kaputt, _voller, _stumm, _wirbel = [], [], [], 0
for st_ in generator.STIL_NAMEN:
    for sd_ in range(2):
        eigen_ = generator.erzeugen(st_, saat=sd_)
        for z_ in (60, 140, 280):
            try:
                p_ = generator.erzeugen(st_, saat=sd_, bpm=z_)
            except Exception as e_:
                _kaputt.append(f"{st_}/{sd_}/{z_}: {e_}")
                continue
            if p_["g"]["bpm"] != z_:
                _kaputt.append(f"{st_}/{sd_}/{z_}: Tempo {p_['g']['bpm']}")
            stufe_ = generator.tempo_stufe(z_, eigen_["g"]["bpm"])
            if stufe_ >= 3 and _anschlaege(p_, (2, 3, 4, 5, 6)) > _anschlaege(eigen_, (2, 3, 4, 5, 6)):
                _voller.append(f"{st_}/{sd_}/{z_}")
            if stufe_ >= 2 and any(s_[4] > 2 for mu_ in p_["muster"] for t_ in range(8) for s_ in mu_["spuren"][t_] if s_):
                _wirbel += 1
            for nr_, mu_ in enumerate(eigen_["muster"]):            # wo eine Melodie war, bleibt eine (mindestens drei Töne)
                for t_ in (5, 6):
                    vor_ = sum(1 for s_ in mu_["spuren"][t_][:mu_["len"]] if s_)
                    nach_ = sum(1 for s_ in p_["muster"][nr_]["spuren"][t_][:mu_["len"]] if s_)
                    if vor_ >= 3 and nach_ < 2:
                        _stumm.append(f"{st_}/{sd_}/{z_}/M{nr_}/S{t_}")
pruef(not _kaputt, f"alle Stile würfeln bei 60–280 BPM {_kaputt[:3]}")
pruef(not _voller, f"deutlich schneller = luftiger, nie voller {_voller[:3]}")
pruef(_wirbel == 0, "bei hohem Tempo keine Dreifach-Wirbel")
pruef(not _stumm, f"die Melodie bleibt eine Melodie (nie ganz ausgedünnt) {_stumm[:3]}")
_a = generator.erzeugen("Techno", saat=4)
_b = generator.erzeugen("Techno", saat=4, bpm=_a["g"]["bpm"] - 40)
pruef(_anschlaege(_b, (2,)) >= _anschlaege(_a, (2,)) and _b["g"]["swing"] > _a["g"]["swing"], "langsamer: mehr leise Hats und etwas Swing")
_c = generator.erzeugen("Hardtekk", saat=2, bpm=280)
pruef(_c["akkorde"]["schritte"] == 32 and _c["spuren"][0]["p"]["decay"] < generator.erzeugen("Hardtekk", saat=2)["spuren"][0]["p"]["decay"],
      "280 BPM: Akkorde halten zwei Takte, die Kick wird kürzer")
pruef(generator.erzeugen("Acid", saat=9, bpm=150) == generator.erzeugen("Acid", saat=9, bpm=150), "derselbe Wurf mit demselben Ziel klingt gleich")


if fehler:
    print(f"{len(fehler)} Fehler:", *fehler, sep="\n  ")
    sys.exit(1)
print("Kern-Test: alles in Ordnung")
