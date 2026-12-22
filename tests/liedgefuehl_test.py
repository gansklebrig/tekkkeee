#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lied-Gefühl: Kein Maß darf eine Bauform bestrafen (ab 1.90).

Warum es diesen Test gibt: In 1.84 und 1.85 stellte sich heraus, dass **fünf der sechs Maße** in werkzeug/liedgefuehl.py
gemessen hatten, was die Formel hergab, und nicht, was man hört – und jedes einzelne bestrafte dabei eine Liedform, die
musikalisch völlig in Ordnung ist:

  · „Sofort voll“, „Kaltstart“, „Dauerfeuer“, „Flucht“, „Tür ins Haus“, „Sturm“ fangen mit Absicht voll an. Der **bogen**
    gab ihnen zwangsläufig eine Null für den Anstieg, der **gipfel** 0,60 statt 1,00 (ihr lautester Augenblick liegt nicht
    hinten) und der **rahmen** nur die halbe Note (sie haben kein Intro). Drei Strafen für eine Bauart.
  · „Tunnel“, „Später Drop“, „Schleppe“, „Nebelbank“ haben einen einzigen langen Drop. Der **bogen** zog ihnen ein Drittel
    der Note ab, weil zwischen ihren Drops kein Tal liegt – es gibt ja nur einen.
  · „Durchlauf“ hat mit Absicht gar keinen Drop. **bogen** 0,00 und **gipfel** 0,40, beides unerfüllbar.
  · Der **kontrast** bestrafte den weichen Übergang in einen Aufbau – und genau so gehört er sich: Ein Aufbau fängt dort an,
    wo der Breakdown aufgehört hat.
  · Das **thema** zählte die gewollte Stille der „nackten“ Variation und des Outros als fehlendes Thema mit.

Zwei Wellen Arbeit liefen deshalb in die falsche Richtung, und der eine echte Fehler (die Liedform „Durchlauf“ sägte,
statt sich zu füllen) lag unsichtbar daneben. Dieser Test soll das nächste Mal früher klingeln: Fällt **eine Liedform** bei
**einem Maß** systematisch durch, dann stimmt entweder die Form nicht – oder das Maß. Beides muss man sich ansehen.

  python3 tests/liedgefuehl_test.py [Saaten je Stil]
"""
import collections
import os
import statistics
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
sys.path.insert(0, os.path.join(os.path.dirname(HIER), "werkzeug"))
os.environ.setdefault("TM_DATEN", tempfile.mkdtemp(prefix="tekk-liedgefuehl-"))

import generator                      # noqa: E402
import liedgefuehl as lg              # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 14
FEHLER = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        FEHLER.append(text)


# „praesenz“ zählt bewusst nicht mit: Stille an der nackten Stelle und im Outro ist gewollt, kein Mangel (siehe liedgefuehl.py).
MASSE = tuple(k for k in lg.MASSE if k != "praesenz")
FORM_MIN = 0.60          # So tief darf keine Liedform im Mittel eines Maßes fallen.
STIL_MIN = 0.80          # So tief darf kein Stil im Mittel eines Maßes fallen.
GENUG = 4                # Ab so vielen Würfen wird eine Form beurteilt (darunter ist der Mittelwert Zufall).

print(f"Lied-Gefühl über {N} Saaten je Stil ({N * len(generator.STIL_NAMEN)} Würfe)")
je_form = collections.defaultdict(lambda: collections.defaultdict(list))
je_stil = collections.defaultdict(lambda: collections.defaultdict(list))
alle = collections.defaultdict(list)
for stil in generator.STIL_NAMEN:
    for saat in range(1, N + 1):
        b = lg.messen(stil, saat)
        for k in lg.MASSE:
            je_form[b["form"]][k].append(b[k])
            je_stil[stil][k].append(b[k])
            alle[k].append(b[k])

print("1. Jedes Maß liegt im Bereich 0 … 1")
pruef(all(0.0 <= w <= 1.0 for k in lg.MASSE for w in alle[k]), "kein Wert außerhalb von 0 … 1")

print(f"2. Keine Liedform fällt bei einem Maß unter {FORM_MIN:.0%} (ab {GENUG} Würfen)")
schwach = []
for form, d in je_form.items():
    if len(d["bogen"]) < GENUG:
        continue
    for k in MASSE:
        m = statistics.mean(d[k])
        if m < FORM_MIN:
            schwach.append(f"{form}/{k} {m:.0%} ({len(d[k])} Würfe)")
pruef(not schwach, "keine Liedform wird von einem Maß bestraft" + (f" – schwach: {schwach}" if schwach else ""))

print(f"3. Kein Stil fällt bei einem Maß unter {STIL_MIN:.0%}")
schwach_s = []
for stil, d in je_stil.items():
    for k in MASSE:
        m = statistics.mean(d[k])
        if m < STIL_MIN:
            schwach_s.append(f"{stil}/{k} {m:.0%}")
pruef(not schwach_s, "kein Stil ist in einem Maß systematisch schwach" + (f" – schwach: {schwach_s}" if schwach_s else ""))

print("4. Die drei Sonderfälle, an denen die Maße 1.84/1.85 gescheitert sind")
voll, ein_drop, ohne_drop = [], [], []
for stil in generator.STIL_NAMEN:
    for saat in range(1, N + 1):
        p = generator.erzeugen(stil, saat=saat)
        v = lg.verlauf(p, stil)
        ber = lg._drop_bereiche([x[2] for x in v])
        b = (lg._bogen(v), lg._gipfel(v), lg._rahmen(v))
        if not ber:
            ohne_drop.append((stil, saat, b))
        elif len(ber) == 1:
            ein_drop.append((stil, saat, b))
        if ber and ber[0][0] == 0:
            voll.append((stil, saat, b))
pruef(bool(voll) and all(min(b) >= FORM_MIN for _, _, b in voll),
      f"Formen, die sofort voll anfangen ({len(voll)} Würfe): Bogen, Gipfel und Rahmen je mindestens {FORM_MIN:.0%}"
      + ("" if not voll else f" – schlechtester {min(min(b) for _, _, b in voll):.0%}"))
pruef(not ein_drop or all(b[0] >= FORM_MIN for _, _, b in ein_drop),
      f"Formen mit einem einzigen Drop ({len(ein_drop)} Würfe): kein Abzug fürs fehlende Tal"
      + ("" if not ein_drop else f" – schlechtester Bogen {min(b[0] for _, _, b in ein_drop):.0%}"))
pruef(not ohne_drop or all(min(b[0], b[1]) >= FORM_MIN for _, _, b in ohne_drop),
      f"Formen ganz ohne Drop ({len(ohne_drop)} Würfe): an ihrem eigenen Bogen gemessen"
      + ("" if not ohne_drop else f" – schlechtester {min(min(b[0], b[1]) for _, _, b in ohne_drop):.0%}"))

print("4b. Der Maßstab merkt es, wenn der Aufbau nicht taugt")
# Gegenprobe gegen den Fehler von 1.83: Ein Maß, das nur noch gute Noten gibt, misst nichts mehr. Darum wird hier die
# Energiekurve der Regie absichtlich verdorben – einmal flach, einmal mit vollem Einsatz – und geprüft, dass der Kontrast
# dabei deutlich fällt. (Ab 1.94, nachdem der Anstieg am eigenen Pegel des Aufbaus gemessen wird statt an der Stückspanne.)
import regie as _regie                                      # noqa: E402

_echt = _regie.energie
try:
    _normal = [lg.messen(s_, 7)["kontrast"] for s_ in ("Tekk", "Techno", "Psytrance")]
    _regie.energie = lambda st_, ro_, x_, *a_, **k_: _echt(st_, ro_, 0.5 if ro_ == "aufbau" else x_, *a_, **k_)
    _flach = [lg.messen(s_, 7)["kontrast"] for s_ in ("Tekk", "Techno", "Psytrance")]
    _regie.energie = lambda st_, ro_, x_, *a_, **k_: _echt(st_, ro_, x_, *a_, **k_) * (3.0 if ro_ == "aufbau" else 1.0)
    _sprung = [lg.messen(s_, 7)["kontrast"] for s_ in ("Tekk", "Techno", "Psytrance")]
finally:
    _regie.energie = _echt
# Gemessen wird über die drei Stile zusammen: In einem einzelnen Wurf kann der Aufbau-Teil aus einem einzigen Eintrag
# bestehen, dann ändert das Flachmachen an dessen Kurve nichts (gemessen Techno Saat 7: 0,914 vor wie nach). Der Maßstab
# muss es im Mittel merken und in der Mehrzahl der Würfe – nicht zwingend in jedem.
pruef(sum(_flach) <= sum(_normal) - 0.09 and sum(1 for n_, f_ in zip(_normal, _flach) if f_ < n_ - 0.01) >= 2,
      f"ein Aufbau, der nicht steigt, bekommt eine schlechtere Note (normal {[round(x, 3) for x in _normal]} → "
      f"flach {[round(x, 3) for x in _flach]})")
pruef(all(sp_ <= n_ - 0.15 for n_, sp_ in zip(_normal, _sprung)),
      f"ein Aufbau, der gleich voll einsetzt, bekommt eine deutlich schlechtere Note (normal "
      f"{[round(x, 3) for x in _normal]} → Sprung {[round(x, 3) for x in _sprung]})")

print("5. Die Mittel über alle Stile")
for k in lg.MASSE:
    print(f"   {k:<10}{statistics.mean(alle[k]):>7.1%}")

if FEHLER:
    print(f"\n{len(FEHLER)} Fehler:")
    for t in FEHLER:
        print("  - " + t)
    sys.exit(1)
print("\nLied-Gefühl: alles in Ordnung")
