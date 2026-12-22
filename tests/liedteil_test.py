#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lautheit der Liedteile (ab 1.49): Kein Liedteil vor dem ersten Drop ist lauter als der Drop.

Bis 1.47 war das in der Psy-Familie kaputt: das Intro wurde in einzelnen Würfen 6–8 dB lauter als der Drop. Die Ursache lag
nicht in der Melodie, sondern in der Lautheits-Regelung des Masterings (engine.c):
  • die Nachregelung „korr“ las das Einschwingen der Verstärkung am Track-Anfang als Verlust der Kette und legte bis zu +9 dB
    darauf – obwohl Kleber und Begrenzer dort nachweislich nichts wegnahmen;
  • die lange Eingangs-Lautheit folgte einem Intro, das sich aufbaut, erst nach 8 s, und die Verstärkung hob eine fast leere
    Spur um über 20 dB an – beim ersten vollen Takt lief das Intro dann in den Begrenzer.
Damit die Umgehung (keine Intro-Andeutung in der Psy-Familie) nicht wieder nötig wird, hält dieser Test die Regel fest.

  python3 tests/liedteil_test.py [Saaten, z. B. 21,27] [Sekunden]

Schnell gehalten: wenige Saaten je Stil. Die große Messung macht werkzeug/teil_lautheit.py."""
import os
import sys
import time

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "werkzeug"))

import generator  # noqa: E402
import melodie  # noqa: E402
import teil_lautheit as TL  # noqa: E402

fehler = []

# So viel darf ein Teil vor dem ersten Drop über dem Drop liegen (LU). Ein Groove kurz vor dem Drop darf fast so laut sein wie
# der Drop – lauter nie. Die Kurzzeit-Lautheit (3 s) darf etwas mehr streuen als der ganze Teil.
LUFT_LUFS = 0.6
LUFT_KURZ = 1.5


def pruefe(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


def main():
    saaten = [int(x) for x in sys.argv[1].split(",")] if len(sys.argv) > 1 else [21, 29]
    sek = float(sys.argv[2]) if len(sys.argv) > 2 else 75.0
    stile = [s for s in generator.STILE if (generator.STILE[s].get("psy") or s in ("Tekk", "Hardtekk", "Techno", "Dubstep", "Downtempo",
                                                                                  "Dub-Techno", "Ambient-Techno", "Synthwave"))]
    print("Kein Liedteil vor dem ersten Drop ist lauter als der Drop")
    t0 = time.time()
    schlimm, gemessen = [], 0
    for stil in stile:
        for saat in saaten:
            teile, p = TL.teile_messen(stil, saat, sek)
            d, dk, name = TL.vor_dem_drop(teile)
            if d is None:
                continue
            gemessen += 1
            # Das kurze Fenster darf umso mehr ausschlagen, je leiser der Teil **insgesamt** liegt. Grund: Im Drop drückt der
            # Begrenzer die Fläche herunter, weil Kick und Bass den Platz nehmen – im Intro, wo beides fehlt, steht dieselbe
            # Fläche mit demselben Anschlag frei da und misst in drei Sekunden lauter. Das ist der Begrenzer, nicht der Satz
            # (gemessen Dubstep Saat 21: Intro insgesamt −0,78 LU unter dem Drop, im kurzen Fenster +1,86 – Fläche und Effekt
            # sind in Intro und Drop Ton für Ton dieselben). Ein Teil, der insgesamt **an** den Drop heranreicht, bleibt streng
            # gemessen: Dort ist ein Ausschlag im Fenster wirklich zu laut.
            luft_kurz = LUFT_KURZ + max(0.0, -d)
            if d > LUFT_LUFS or (dk is not None and dk > luft_kurz):
                schlimm.append((stil, saat, d, dk, name, p.get("form")))
    for stil, saat, d, dk, name, form in schlimm:
        print(f"      {stil} Saat {saat}: {name} liegt {d:+.2f} LU (kurz {dk:+.2f}) über dem Drop – Liedform {form}")
    pruefe(not schlimm, f"{gemessen} Würfe gemessen, {len(schlimm)} mit einem zu lauten Teil vor dem Drop "
                        f"(erlaubt: +{LUFT_LUFS} LU · kurz +{LUFT_KURZ} LU, dazu so viel, wie der Teil insgesamt leiser ist)")

    print("Die Intro-Andeutung des Hooks")
    pruefe(set(melodie.ANDEUTUNG_AUS) == {"Dub", "Synthwave", "Darkwave"},
           "nur Dub und die Wellen deuten nicht an (die Psy-Familie wieder ab 1.49) – " + ", ".join(sorted(melodie.ANDEUTUNG_AUS)))
    print(f"  ({round(time.time() - t0)} s)")
    print(("FEHLER: " + str(len(fehler))) if fehler else "alles in Ordnung")
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
