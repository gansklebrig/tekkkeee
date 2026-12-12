#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gegenprobe der Tonhöhen (ab 1.39): misst jeden mitgelieferten Klang noch einmal – mit der unabhängigen Messung aus stimmen.py
(YIN über den stabilen Teil + Autokorrelation) – und vergleicht mit samples/merkmale.json (werkzeug/klang_messen.py).

Schreibt samples/stimmung.json: je tonalem Klang  [Note, Cent-Abweichung von dieser Note, Sicherheit, Urteil]
  "ok"        beide Messungen nennen dieselbe Tonklasse (höchstens 35 Cent auseinander) → wird auf den Cent gestimmt.
              Ist die zweite Messung sehr sicher (≥ 0,85), gilt IHR Cent-Wert und wird nach merkmale.json übernommen (--fein):
              sie misst den stabilen Teil des Klangs, die erste die ersten 120 ms nach dem Anschlag – dort liegen gezupfte und
              geschlagene Töne oft ein paar Cent zu hoch, der Klang wurde dann zu tief gestimmt.
  "bekannt"   der Ton steht fest (Dateiname der Quelle oder berechneter Klang) → wird gestimmt
  "allein"    nur die erste Messung fand einen Ton (kurze Klänge, Trommeln) → wird wie bisher gestimmt
  "unsicher"  die zweite Messung ist sich sicher und nennt eine ANDERE Tonklasse → der Klang wird nicht mehr gestimmt
              (lieber unberührt als falsch gestimmt)

  python3 werkzeug/stimmung_pruefen.py [--nur gruppe] [--zeigen]"""
import json
import os
import sys

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HIER)
sys.path.insert(0, os.path.join(HIER, "werkzeug"))
import tempfile  # noqa: E402

import numpy as np  # noqa: E402

import klang  # noqa: E402
import stimmen  # noqa: E402

SR = 48000


def klasse(a, b):
    return (a - b + 6) % 12 - 6


def fest():
    """Klänge, deren Ton feststeht (wie in klang_messen.py)"""
    import klang_messen as km
    soll = km.vcsl_noten(os.path.join(HIER, "werkzeug", "vcsl_plan.json"))
    soll.update(km.BEKANNT)
    return {"frei/" + k for k in soll}


def pruefen(nur=None, fein=None):
    """fein: dict – dort hinein kommen die verfeinerten Töne (Kennung → neue MIDI-Zahl)"""
    tmp = tempfile.mkdtemp()
    klang.werk_bauen(tmp, SR)
    bekannt = fest()
    raus, zahl = {}, {"ok": 0, "bekannt": 0, "allein": 0, "unsicher": 0}
    abw = []
    namen = [(n, klang.pfad(tmp, i)) for i, n in enumerate(klang.NAMEN)] + [("frei/" + n, klang.frei_pfad(n)) for n in klang.frei_liste()]
    for kennung, pfad in namen:
        gruppe = kennung[5:].split(" ")[0] if kennung.startswith("frei/") else kennung.split("/")[0]
        if nur and gruppe != nur:
            continue
        m = klang.merkmal(kennung)
        if not m or m.get("ton") is None or m.get("sicher", 0) < 0.55:
            continue
        x = klang.wav_lesen(pfad, SR)
        ton2, sicher2 = stimmen.tonhoehe(x[:-1] if len(x) > 1 else x, SR)
        if kennung in bekannt:
            urteil = "bekannt"
        elif ton2 is None or sicher2 < 0.5:
            urteil = "allein"
        elif abs(klasse(ton2, m["ton"])) <= 0.35:
            urteil = "ok"
            abw.append(abs(klasse(ton2, m["ton"])) * 100)
            if fein is not None and sicher2 >= 0.85 and abs(klasse(ton2, m["ton"])) >= 0.015:
                fein[kennung] = round(m["ton"] + klasse(ton2, m["ton"]), 2)        # die Oktave der Tabelle bleibt
                m = dict(m, ton=fein[kennung])
        elif sicher2 >= 0.75:
            urteil = "unsicher"
        else:
            urteil = "allein"
        zahl[urteil] += 1
        note, cent = stimmen.beschreiben(m["ton"])
        raus[kennung] = [note, cent, m["sicher"], urteil] + ([round(ton2, 2), sicher2] if urteil == "unsicher" else [])
    return raus, zahl, abw


if __name__ == "__main__":
    nur = sys.argv[sys.argv.index("--nur") + 1] if "--nur" in sys.argv else None
    fein = {} if "--fein" in sys.argv else None
    raus, zahl, abw = pruefen(nur, fein)
    if fein and not nur:
        pf = os.path.join(HIER, "samples", "merkmale.json")
        with open(pf, encoding="utf-8") as f:
            alle = json.load(f)
        for k, v in fein.items():
            alle[k]["ton"] = v
        with open(pf, "w", encoding="utf-8") as f:
            json.dump(alle, f, ensure_ascii=False, indent=0, sort_keys=True, allow_nan=False)
        gross = sum(1 for k, v in fein.items() if abs(v - (klang.merkmal(k) or {}).get("ton", v)) >= 0.1)
        print(f"{len(fein)} Klänge verfeinert (davon {gross} um 10 Cent und mehr)")
    print(f"{len(raus)} tonale Klänge: {zahl} · wo beide messen: Abweichung im Mittel {np.mean(abw):.1f} Cent, 95 % unter {np.percentile(abw, 95):.1f} Cent")
    if "--zeigen" in sys.argv:
        for k, v in raus.items():
            if v[3] == "unsicher":
                print(f"  unsicher: {k}  Tabelle {v[0]} {v[1]:+d} ct ({v[2]}) – zweite Messung {v[4]} ({v[5]})")
    if not nur:
        with open(os.path.join(HIER, "samples", "stimmung.json"), "w", encoding="utf-8") as f:
            json.dump({"hinweis": "Gegenprobe der Tonhöhen – gebaut von werkzeug/stimmung_pruefen.py: Kennung → [Note, Cent, Sicherheit, Urteil]",
                       "zahl": zahl, "klaenge": raus}, f, ensure_ascii=False, indent=0, sort_keys=True)
