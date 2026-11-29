#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Welcher Übergang wird für welchen Ziel-Stil gewählt? Ohne Ton, schnell: viele Würfe je Paar.
Geprüft wird: nie zweimal derselbe hintereinander, je Ziel-Stil genug verschiedene, die Arten passen zur Familie des Ziels,
weite Tempo-Wege bekommen keine kurzen Arten.   python3 tests/wahl_test.py"""
import collections
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import generator  # noqa: E402
import wechsel  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


random.seed(7)
wechsel._r.seed(7)
STILE = list(generator.STILE)
tracks = {s: [generator.erzeugen(s, saat=100 + i) for i in range(4)] for s in STILE}
je_ziel, doppelt, alle = collections.defaultdict(collections.Counter), 0, collections.Counter()
weit_kurz = []
for runde in range(40):
    for ziel in STILE:
        von = random.choice(STILE)
        alt, neu = random.choice(tracks[von]), random.choice(tracks[ziel])
        vorige = wechsel.ZULETZT[-1] if wechsel.ZULETZT else None
        art = wechsel.waehlen(alt, neu)
        _, weit, _ = wechsel.abstand(alt, neu)
        doppelt += art == vorige
        je_ziel[ziel][art] += 1
        alle[art] += 1
        if weit > 0.30 and art not in ("nebel", "dub", "abbau", "aufbau", "wirbel"):
            weit_kurz.append((von, ziel, art))
        nebel_weit = locals().get("nebel_weit", [0, 0])
        if weit > 0.30:
            nebel_weit[0] += 1
            nebel_weit[1] += art in ("nebel", "dub")
        if weit > 0.09 and art in ("bassdrop", "wurzel"):
            weit_kurz.append((von, ziel, art))
print("Wahl des Übergangs je Ziel-Stil (aus 40 Würfen von wechselnden Stilen her):")
for ziel in STILE:
    z = je_ziel[ziel]
    print(f"   {ziel:15s} " + " · ".join(f"{wechsel.NAMEN[a].split(' – ')[0]} {n}" for a, n in z.most_common(6)) + (f" · … ({len(z)} Arten)" if len(z) > 6 else f"  ({len(z)} Arten)"))
pruef(doppelt == 0, f"nie zweimal derselbe Übergang hintereinander ({doppelt})")
pruef(all(len(z) >= 6 for z in je_ziel.values()), "jeder Ziel-Stil bekommt mindestens sechs verschiedene Arten: " + ", ".join(f"{s} {len(z)}" for s, z in je_ziel.items() if len(z) < 6))
pruef(not weit_kurz, f"weite Tempo-Wege bekommen keine kurze Art {weit_kurz[:3] if weit_kurz else ''}")
pruef(nebel_weit[1] <= 0.5 * nebel_weit[0], f"auch bei weitem Tempo-Weg ist höchstens jeder zweite Übergang ein Aus- und Einblenden (Nebel/Echo-Brücke {nebel_weit[1]} von {nebel_weit[0]})")
pruef(len(alle) >= 14 and set(alle) <= set(wechsel.WEICH), f"im Ganzen kommen {len(alle)} der {len(wechsel.WEICH)} weichen Arten vor")
hart = sum(je_ziel[s][a] for s in ("Hardtekk", "Hi-Tech", "Psycore") for a in ("aufbau", "bassdrop", "wirbel"))
sanft = sum(je_ziel[s][a] for s in ("Hardtekk", "Hi-Tech", "Psycore") for a in ("abbau", "kaskade"))
ruhig_s = sum(je_ziel[s][a] for s in ("Downtempo", "Dub", "Ambient-Techno") for a in ("abbau", "kaskade", "vorbote", "uebergabe"))
ruhig_h = sum(je_ziel[s][a] for s in ("Downtempo", "Dub", "Ambient-Techno") for a in ("wirbel", "bassdrop"))
schnitt_ = sum(n_ for z_ in je_ziel.values() for a_, n_ in z_.items() if a_ in wechsel.SCHNITT)
gesamt_ = sum(n_ for z_ in je_ziel.values() for n_ in z_.values())
pruef(schnitt_ <= 0.33 * gesamt_, f"Arten mit hörbarem Schnitt (Aufbau, Bass-Tausch, Abbau, Wirbel, Tunnel, Echo-Brücke, Nebel) sind die Ausnahme: {schnitt_} von {gesamt_}")
pruef(hart >= 3 and hart > sum(je_ziel[s][a] for s in ("Downtempo", "Dub", "Ambient-Techno") for a in ("aufbau", "bassdrop", "wirbel")),
      f"… und kommen, wenn, dann bei den zupackenden Zielen ({hart}; Abbau und Kaskade dort {sanft})")
pruef(ruhig_s > 5 * max(1, ruhig_h), f"ruhige Ziele: Abbau, Kaskade und die Melodie-Übergänge ({ruhig_s}) statt Wirbel und Bass-Tausch ({ruhig_h})")
pruef(all(a in wechsel.NAMEN for a in wechsel.WEICH + wechsel.HART), "jede Art hat einen Namen für die Liste")
print()
if fehler:
    print(f"Wahl-Test: {len(fehler)} FEHLER")
    sys.exit(1)
print("Wahl-Test: alles in Ordnung")
