#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pads: jede Bank hat acht vorhandene Klänge, die Bank lässt sich vor und zurück schalten, und vor dem Drop wird (außer bei Core und
Dark Psy) gesprochen statt geschrien."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import generator  # noqa: E402
import klang  # noqa: E402
import modell  # noqa: E402
import pads  # noqa: E402

assert len(pads.BANK_NAMEN) >= 10 and pads.BANK_NAMEN[0] == "Stimmen", pads.BANK_NAMEN
for bank in pads.BANK_NAMEN:
    bel = pads.belegung(bank, 2)
    assert len(bel) == 8, bank
    for e in bel:
        assert e["kennung"] and e["slot"] >= klang.FREI_AB, (bank, e["name"])
        assert os.path.exists(klang.frei_pfad(e["kennung"][5:])), e["kennung"]
        assert klang.merkmal(e["kennung"]), ("nicht vermessen", e["kennung"])
        assert len(e["name"]) <= 26, e["name"]
        assert 0.15 <= e["gain"] <= 4.0, (e["name"], e["gain"])
        m_ = klang.merkmal(e["kennung"])                    # gleich laut: gemessene Lautheit + Pad-Pegel liegt überall auf dem Ziel
        if m_.get("lufs") is not None and 0.15 < e["gain"] < 4.0:
            assert abs(m_["lufs"] + 20 * math.log10(e["gain"]) - pads.PAD_LUFS) < 0.1, ("nicht gleich laut", bank, e["name"])
# zur Tonart stimmen: Gesprochenes höchstens einen Halbton, Hupen auf Grundton oder Quinte, abschaltbar
for grund in range(12):
    for skala in modell.SKALEN:
        for bank in pads.BANK_NAMEN:
            for e in pads.belegung(bank, grund, skala):
                if pads._sprache(e["kennung"]):
                    assert abs(e["st"]) <= pads.SPRACHE_WEIT and 0.94 < e["rate"] < 1.06, (bank, e["name"], e["st"])
                assert abs(e["st"]) <= 6 and abs(e["rate"] - 2 ** (e["st"] / 12)) < 1e-3, (bank, e["name"], e["st"])
        hupen = pads.belegung("Hupen", grund, skala)
        assert sum(1 for e in hupen if e["st"] or klang.stimmung(e["kennung"], grund, (0, 7)) == 0) >= 5, ("Hupen folgen der Tonart nicht", grund)
        for e in hupen:
            st0 = klang.stimmung(e["kennung"], grund, (0, 7))
            if st0 is not None:                             # nach dem Stimmen liegt der Ton auf Grundton oder Quinte
                ton = (klang.merkmal(e["kennung"])["ton"] + e["st"] - grund) % 12
                assert min(abs(ton - z) for z in (0, 7, 12)) < 0.05, (e["name"], ton)
assert any(e["st"] for b in ("Sätze", "Weisheiten") for e in pads.belegung(b, 2, "Moll")), "Gesprochenes wird gar nicht gestimmt"
assert not any(e["st"] for b in pads.BANK_NAMEN if b != "Chops" for e in pads.belegung(b, 2, "Moll", False)), "abgeschaltet wird trotzdem gestimmt"
assert any(e["st"] for e in pads.belegung("Chops", 2, "Moll", False)), "Chops folgen der Tonart immer"
# die Bank, mit der man anfängt, schreit nicht
assert not any(" Ruf " in e["kennung"] or " Growl " in e["kennung"] for e in pads.belegung("Stimmen"))
# jeder Klang des neuen Fachs ist vermessen
assert len(klang.auswahl("pad")) >= 100 and all(klang.merkmal(k) for k in klang.auswahl("pad"))

# Würfel: seit 0.88 kein Ruf vor dem Drop mehr – Pads nur von Hand
for stil in generator.STILE:
    for saat in range(20):
        p = modell.neues_projekt()
        generator._stimmen_klaenge(p, stil, random.Random(f"{stil}/{saat}"))
        assert not p["_ruf"] and not p["_chop"], stil
print(f"Pads: {len(pads.BANK_NAMEN)} Bänke vollständig, Würfe ohne Rufe und Chops (nur von Hand)")

# Ausblenden und Lieblinge
import lieblinge as _lb  # noqa: E402
_b = pads.belegung("Griechen 3")
_w = {_b[1]["kennung"]}
_n = pads.belegung("Griechen 3", weg=_w)
assert _n[1]["kennung"] not in (None, _b[1]["kennung"]) and pads.kategorie(pads.nach_kennung()[_n[1]["kennung"]][0]) == "Griechen", "Ausgeblendetes: Ersatz aus derselben Kategorie"
assert len({e["kennung"] for e in _n}) == 8, "kein Pad doppelt"
_d = {"pads": {}}
for _ in range(6):
    _lb.gespielt(_d, _b[0]["kennung"], "x")
_lb.plus(_d, _b[2]["kennung"])
_lb.minus(_d, _b[3]["kennung"])
for _ in range(9):
    _lb.gespielt(_d, _b[3]["kennung"])
assert _lb.lieblinge(_d) == (_b[2]["kennung"], _b[0]["kennung"]), _lb.lieblinge(_d)
_l = pads.belegung(pads.LIEBLINGE, lieblinge=_lb.lieblinge(_d))
assert [e["kennung"] for e in _l[:2]] == list(_lb.lieblinge(_d)) and _l[2]["kennung"] is None
print("Ausblenden und Lieblinge: in Ordnung")

# „Rausch & Visionen“ (ab 1.28): eigene Kategorie, jeder Satz liegt auf einer Bank, ist kurz, sauber geschnitten und gleich laut
import json as _json  # noqa: E402
import wave as _wave  # noqa: E402
_rz = _json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "werkzeug", "rausch.json"), encoding="utf-8"))
assert 40 <= len(_rz) <= 160, len(_rz)                    # 1.28: 80 Sätze, 1.30: +32 (SF-Sammlungen 065 und 108)
assert "Rausch & Visionen" in dict(pads.KATEGORIEN)
_rb = [b for b in pads.BANK_NAMEN if pads.kategorie(b) == "Rausch & Visionen"]
assert len(_rb) * 8 >= len(_rz) and {pads.gruppe(b) for b in _rb} == {"Rausch", "Visionen", "Opium"}, _rb
_auf = {e["kennung"] for b in _rb for e in pads.belegung(b)}
assert len(_auf) == len(_rb) * 8, "kein Rausch-Pad doppelt"
assert len(_rb) * 8 == len(_rz), ("jede Rausch-Bank voll, kein Satz übrig", len(_rb), len(_rz))
assert {"Rausch 4", "Visionen 6", "Visionen 7", "Visionen 8"} <= set(_rb), _rb   # ab 1.30
for _e in _rz:
    _n = "pad Lesung " + _e["name"]
    assert "frei/" + _n in _auf, ("liegt auf keiner Bank", _n)
    assert _e["text"] and _e["werk"] and _e["sprecher"] and 0.5 < _e["bis"] - _e["von"] <= 8.5, _e
    with _wave.open(klang.frei_pfad(_n)) as _w:
        _d = _w.getnframes() / float(_w.getframerate())
    assert 0.5 < _d <= 8.5, ("zu lang", _n, _d)
    _m = klang.merkmal("frei/" + _n)
    assert _m and abs(_m["lufs"] + 20.0) < 0.6, ("nicht gleich laut", _n, _m)
    assert _n in klang.frei_liste() and "frei/" + _n in klang.auswahl("pad"), ("nicht im Klang-Regal", _n)
# Gesprochenes kommt nie von selbst in einen Wurf: kein Rausch-Satz in einem gewürfelten Projekt
_rk = {"frei/pad Lesung " + _e["name"] for _e in _rz}
_rs = {klang.platz(k)[0] for k in _rk}
for stil in generator.STILE:
    for saat in range(2):
        _p = generator.erzeugen(stil, saat=saat)
        for _sp in _p["spuren"]:
            assert _sp.get("eigen") not in _rk and (_sp.get("p") or {}).get("sample") not in _rs, ("Rausch-Satz im Wurf", stil, _sp.get("name"))
print(f"Rausch & Visionen: {len(_rz)} Sätze auf {len(_rb)} Bänken, alle ≤ 8,5 s und gleich laut")
