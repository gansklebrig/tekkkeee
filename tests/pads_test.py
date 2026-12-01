#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pads: jede Bank hat acht vorhandene Klänge, die Bank lässt sich vor und zurück schalten, und vor dem Drop wird (außer bei Core und
Dark Psy) gesprochen statt geschrien."""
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
        assert 0.3 <= e["gain"] <= 2.5, (e["name"], e["gain"])
    assert sum(e["gain"] for e in bel) / 8 > 0.4, ("Bank zu leise", bank)
# die Bank, mit der man anfängt, schreit nicht
assert not any(" Ruf " in e["kennung"] or " Growl " in e["kennung"] for e in pads.belegung("Stimmen"))
# jeder Klang des neuen Fachs ist vermessen
assert len(klang.auswahl("pad")) >= 100 and all(klang.merkmal(k) for k in klang.auswahl("pad"))

# Würfel: der Ruf vor dem Drop
gesprochen = geschrien = 0
for stil in generator.STILE:
    fam = generator.bau_familie(stil)
    hart = fam == "core" or generator.STILE[stil].get("psy") == 2
    for saat in range(40):
        p = modell.neues_projekt()
        generator._stimmen_klaenge(p, stil, random.Random(f"{stil}/{saat}"))
        if not p["_ruf"]:
            continue
        k = p["spuren"][7]["eigen"]
        if hart:
            assert k.startswith("frei/stimme "), (stil, k)
            geschrien += 1
        else:
            assert k.startswith("frei/pad "), (stil, k)
            gesprochen += 1
assert gesprochen > 20, gesprochen
print(f"Pads: {len(pads.BANK_NAMEN)} Bänke vollständig, vor dem Drop {gesprochen}-mal gesprochen, {geschrien}-mal geschrien (nur Core/Dark Psy)")
