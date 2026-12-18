#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ungerade Phrasen und der Groove des Charakters (ab 1.64) – ohne Ton, nur der Würfel.

  1. Schnitt: Jeder Bogen ist in Phrasen geteilt, die zusammen genau seine Länge ergeben. Ungerade Schnitte kommen vor, aber
     nicht überall gleich oft: hypnotische Charaktere bleiben im Raster, erzählende teilen schief. Gleiche Saat = gleicher
     Schnitt. Keine Note liegt außerhalb des Bogens, und der Schluss jeder Phrase trägt weiter Frage oder Antwort.
  2. Groove: Der Track-Charakter schreibt den Versatz (Feld 7) auf Snare, Hats und Percussion – nie auf die Kick, nie auf eine
     tonale Spur, nie auf die Eins eines Takts, nie weiter als ±20 % eines Sechzehntels. Zwei Charaktere mit verschiedener
     Handschrift liegen messbar verschieden; „Maschinenraum“ bleibt gerade.
  3. Die Angaben überstehen Speichern und Laden.
"""
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
import charakter                                                   # noqa: E402
import generator                                                   # noqa: E402
import modell as M                                                 # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


print("1. Schnitt der Bögen")
alle, schnitte, ok_summe, ok_grenzen, n_bogen = {}, {}, True, True, 0
for stil in generator.STIL_NAMEN:
    for saat in range(1, 9):
        p = generator.erzeugen(stil, saat=saat)
        alle[(stil, saat)] = p
        b = p.get("bogen") or {}
        sch = tuple(b.get("schnitt") or ())
        if sch:
            schnitte[sch] = schnitte.get(sch, 0) + 1
            ok_grenzen &= all(2 <= t <= 6 for t in sch)
        for m, d in (b.get("muster") or {}).items():
            n_bogen += 1
            N = int(d["n"])
            ok_summe &= N in (128, 256) and all(0 <= int(k) < N for k in d["s"])

pruef(n_bogen > 0 and ok_summe, f"jede Linie bleibt in ihrem Bogen ({n_bogen} Linien, Länge 8 oder 16 Takte)")
pruef(ok_grenzen, "jede Phrase ist zwei bis sechs Takte lang")
pruef(all(sum(s) in (8, 16) for s in schnitte), f"die Phrasen ergeben zusammen die Bogenlänge ({sorted(schnitte)[:3]} …)")
ungerade = sum(v for s, v in schnitte.items() if len(set(s)) > 1)
ges = sum(schnitte.values())
pruef(0.2 <= ungerade / max(1, ges) <= 0.7, f"ungerade geteilt wird oft, aber nicht immer: {100.0 * ungerade / max(1, ges):.0f} % von {ges}")
pruef(len(schnitte) >= 6, f"mehrere Schnitte kommen vor ({len(schnitte)} verschiedene)")

# gleiche Saat = gleicher Schnitt
ok_fest = True
for (stil, saat), p in list(alle.items())[:24]:
    q = generator.erzeugen(stil, saat=saat)
    ok_fest &= list((q.get("bogen") or {}).get("schnitt") or []) == list((p.get("bogen") or {}).get("schnitt") or [])
pruef(ok_fest, "gleiche Saat = gleicher Schnitt")

# der Charakter zieht am Schnitt: hypnotisch bleibt eher im Raster, erzählend teilt eher schief
def anteil_schief(name):
    g = s = 0
    for stil in ("Dark Psy", "Tekk", "Psycore", "Hi-Tech", "Glitch-Hop"):
        if name not in dict(charakter.vorrat(stil)):
            continue
        for saat in range(1, 15):
            p = generator.erzeugen(stil, saat=saat, charakter=name)
            sch = tuple((p.get("bogen") or {}).get("schnitt") or ())
            if sch:
                g += 1
                s += len(set(sch)) > 1
    return s / max(1, g), g


a_masch, n_masch = anteil_schief("Maschinenraum")
a_gew, n_gew = anteil_schief("Gewitter")
pruef(n_masch >= 20 and n_gew >= 20 and a_gew > a_masch + 0.1,
      f"der Charakter zieht am Schnitt: „Maschinenraum“ {100 * a_masch:.0f} % schief, „Gewitter“ {100 * a_gew:.0f} %")

# Frage und Antwort bleiben auch in gekürzten und gedehnten Phrasen stehen
schluss_ok = schluss_n = 0
for (stil, saat), p in alle.items():
    b = p.get("bogen") or {}
    sch = list(b.get("schnitt") or ())
    d = (b.get("muster") or {}).get("2")
    if not d or not sch or len(set(sch)) == 1:
        continue
    schritte = {int(k): v for k, v in d["s"].items()}
    ab = 0
    for t_ph in sch:
        im = [k for k in schritte if ab <= k < ab + 16 * t_ph]
        if im:
            schluss_n += 1
            schluss_ok += max(im) >= ab + 16 * t_ph - 24          # der Satz endet auch wirklich am Ende seiner Phrase
        ab += 16 * t_ph
pruef(schluss_n >= 40 and schluss_ok >= 0.9 * schluss_n, f"jede ungerade Phrase endet in ihrem eigenen Schluss: {schluss_ok} von {schluss_n}")

print("2. Groove des Charakters")
ok_kick = ok_eins = ok_grenze = True
for (stil, saat), p in alle.items():
    for mu in p["muster"][:13]:
        for i, s in enumerate(mu["spuren"][0][:mu["len"]]):        # die Kick bleibt genau
            if s:
                ok_kick &= (list(s) + [0] * 7)[6] == 0
        for t_ in (1, 2, 3):
            for i, s in enumerate(mu["spuren"][t_][:mu["len"]]):
                if not s:
                    continue
                v = (list(s) + [0] * 7)[6]
                ok_grenze &= -generator.CH_GROOVE_MAX <= v <= generator.CH_GROOVE_MAX
pruef(ok_kick, "die Kick liegt immer genau auf dem Raster")
pruef(ok_grenze, f"kein Schlag liegt weiter als ±{generator.CH_GROOVE_MAX} % eines Sechzehntels daneben")

# Kein Schritt wandert auf einen anderen Schlag zu (sonst addieren sich zwei Wellen zu einer Kante – siehe ANLEITUNG 1.65)
ok_frei = True
for (stil, saat), p in alle.items():
    for mu in p["muster"][:13]:
        n_ = mu["len"]
        for t_ in (1, 2, 3):
            for i, s in enumerate(mu["spuren"][t_][:n_]):
                if not s:
                    continue
                v = (list(s) + [0] * 7)[6]
                nachbar = any(mu["spuren"][o][(i + (1 if v > 0 else -1)) % n_] for o in (0, 1, 2, 3, 7) if o != t_)
                if v and nachbar:
                    ok_frei &= abs(v) <= generator.CH_GROOVE_MAX * 0.4 + 1
pruef(ok_frei, f"auf einen schon belegten Nachbarschritt zu geht es höchstens {generator.CH_GROOVE_MAX * 0.4:.0f} %")

# tonale Spuren unberührt
# Nicht „Versatz gleich null“: der Bass-Bogen setzt in Hi-Tech mit Absicht ein Triolen-Raster (bassbogen.py, Stufe „triole“,
# ±33 %), und das ist dort die Handschrift des Genres. Geprüft wird, was diese Datei zu prüfen hat: dass der Groove des
# Charakters Bass, Melodie und Stab nicht anfasst. Dazu derselbe Wurf zweimal – einmal mit abgeschaltetem Charakter-Groove.
_eigen = generator._GROOVE_EIGEN
ok_tonal, n_tonal = True, 0
try:
    generator._GROOVE_EIGEN = ()                       # kein Stil bekommt den Charakter-Groove
    for (stil, saat) in alle:
        ohne = generator.erzeugen(stil, saat=saat)
        mit = alle[(stil, saat)]
        for t_ in (4, 5, 6):
            if mit["spuren"][t_]["p"].get("typ", 0) < 0.5:
                continue
            for m1, m2 in zip(mit["muster"][:13], ohne["muster"][:13]):
                a = [list(x) + [0] * 7 if x else None for x in m1["spuren"][t_][:m1["len"]]]
                b = [list(x) + [0] * 7 if x else None for x in m2["spuren"][t_][:m2["len"]]]
                n_tonal += sum(1 for x in a if x)
                if a != b:
                    ok_tonal = False
finally:
    generator._GROOVE_EIGEN = _eigen
pruef(ok_tonal and n_tonal > 1000, f"Bass, Melodie und Stab bleiben genau, wie sie ohne den Charakter-Groove liegen "
      f"({n_tonal} Töne geprüft – nur Snare, Hats und Percussion grooven)")

# Maschine bleibt Maschine: die Psy-Familie, Psycore und die Wellen sitzen auf dem Raster – dort rührt der Charakter das
# Timing nicht an (dasselbe prüft kern_test für Psytrance; hier über alle betroffenen Stile und acht Saaten).
ok_maschine = True
for (stil, saat), p in alle.items():
    if generator.bau_familie(stil) in generator._GROOVE_EIGEN:
        continue
    for mu in p["muster"][:13]:
        for t_ in (1, 2, 3):
            for s in mu["spuren"][t_][:mu["len"]]:
                if s:
                    ok_maschine &= (list(s) + [0] * 7)[6] == 0
pruef(ok_maschine, "Psy, Psycore und die Wellen bleiben auf dem Raster (nur die Anschlagstärke lebt)")


def versatz_mittel(name, stil):
    w = []
    for saat in range(1, 11):
        p = generator.erzeugen(stil, saat=saat, charakter=name)
        for mu in p["muster"][:13]:
            for t_ in (1, 2, 3):
                w += [(list(s) + [0] * 7)[6] for s in mu["spuren"][t_][:mu["len"]] if s]
    return (sum(w) / max(1, len(w))), len(w)


m_masch, n1 = versatz_mittel("Maschinenraum", "Tekk")
m_glut, n2 = versatz_mittel("Glut", "Tekk")
m_fieber, n3 = versatz_mittel("Fieber", "Tekk")
pruef(min(n1, n2, n3) > 200 and abs(m_masch) < 2.0, f"„Maschinenraum“ bleibt gerade (im Mittel {m_masch:+.1f} %)")
pruef(m_glut > m_masch + 1.5 and m_fieber < m_masch - 1.5,
      f"„Glut“ liegt hinter dem Schlag ({m_glut:+.1f} %), „Fieber“ davor ({m_fieber:+.1f} %), „Maschinenraum“ dazwischen ({m_masch:+.1f} %)")
pruef(all(charakter.groove_text(n) for n in charakter.NAMEN) and len({charakter.groove_text(n) for n in charakter.NAMEN}) >= 7,
      f"jeder Charakter hat eine benannte Handschrift ({len({charakter.groove_text(n) for n in charakter.NAMEN})} verschiedene)")

print("3. Speichern und Laden")
import tempfile                                                    # noqa: E402

p = generator.erzeugen("Dark Psy", saat=11)
p["bogen"]["schnitt"] = [5, 3]
p["bogen"]["schnitt_text"] = "hinkender Vordersatz"
with tempfile.TemporaryDirectory() as ordner:
    pfad = os.path.join(ordner, "probe.json")
    M.speichern(pfad, p)
    q = M.laden(pfad)
    pruef(list((q.get("bogen") or {}).get("schnitt") or []) == [5, 3] and (q["bogen"].get("schnitt_text") or "") == "hinkender Vordersatz",
          "Schnitt und seine Beschreibung überstehen Speichern und Laden")
    p["bogen"]["schnitt"] = [99, -4, 0]                            # beschädigt: fällt weg, es bleibt der gerade Bogen
    M.speichern(pfad, p)
    k = M.laden(pfad)
    pruef(not (k.get("bogen") or {}).get("schnitt") and (k.get("bogen") or {}).get("muster"),
          "ein beschädigter Schnitt fällt weg, die Linien bleiben")

print()
if fehler:
    print(f"{len(fehler)} Fehler:")
    for f in fehler:
        print("  - " + f)
    sys.exit(1)
print("Alles in Ordnung.")
