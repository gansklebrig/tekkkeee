#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""✎ Halten – Bearbeiten wie an einem Step-Sequencer (ab 1.27, wie in der Handy-App 1.51). Mit echtem Ton-Prozess.

  1. PAD + PLAY schaltet ✎ Halten ein: die bearbeitete Variation wiederholt sich, die Lied-Kette steht, die Regie schickt keine
     Fills/Übergänge, Auto-Fill ruht, der Takt läuft weiter. Tastenkarte (PAD gehalten) und BACK zeigen es an.
  2. Im Halten: Schritt setzen (SEL) ist sofort beim Klang-Kern; eine andere Variation wählen (Raster-Chip, ZS3 + Nummer)
     = dort bleiben; Stop und Play beginnt bei der bearbeiteten.
  3. Aus (BACK im Raster, Knopf, PAD + PLAY): die Kette läuft ab hier weiter – auch, wenn die Variation nicht in der Kette steht.
  4. Eine festgehaltene Variation (Raster) wird mit ✎ Halten zur gespielten.
  5. Kopieren → Einfügen und Rückgängig im Halten; Speichern und Laden ändern nichts.
  6. Zufall: Halten an/aus, Variationen, Schritte, Play/Stop, Würfeln – keine Ausnahme, Kette bleibt gültig."""
import json
import os
import random
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-bearbeiten-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock", TM_KEIN_JACK_SUCHEN="1",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand", TM_TON_PID=TMP + "/ton.pid",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1", TM_KEINE_BERICHTE="1", TM_DIN="/dev/null/nichts")
import pygame  # noqa: E402

import ansichten  # noqa: E402
import generator  # noqa: E402
import modell as M  # noqa: E402
import steuerung as ST  # noqa: E402
import tekk  # noqa: E402

FOTOS = sys.argv[1] if len(sys.argv) > 1 else None
fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


app = tekk.App()
gesendet = []
_cmd = app.ton.cmd


def cmd_mit(**b):
    gesendet.append(b)
    return _cmd(**b)


app.ton.cmd = cmd_mit
app.regie.senden = lambda **k: app.ton.cmd(**k)


def runden(sek, bis=None):
    t0 = time.monotonic()
    while time.monotonic() - t0 < sek:
        app.meldungen()
        app.ereignisse()
        app.schritt_zeit()
        ansichten.zeichnen(app)
        pygame.display.flip()
        time.sleep(0.01)
        if bis and bis():
            return True
    return bis is None


def foto(name):
    if FOTOS:
        os.makedirs(FOTOS, exist_ok=True)
        ansichten.zeichnen(app)
        pygame.image.save(app.s, os.path.join(FOTOS, f"bearbeiten-{name}.png"))


def taste(name):
    ST.taste(app, name, True)
    ST.taste(app, name, False)


def mit_ebene(ebene, name):
    ST.taste(app, ebene, True)
    runden(0.05)
    ST.taste(app, name, True)
    ST.taste(app, name, False)
    ST.taste(app, ebene, False)


def gespielt(sek):
    """welche Variationen in dieser Zeit liefen (in Reihenfolge) und wie viele Schritte der Takt weiterging"""
    folge, schritte, s0 = [], 0, None
    t0 = time.monotonic()
    while time.monotonic() - t0 < sek:
        runden(0.02)
        z = app.z
        if z and z[0] > 0.5:
            m = int(z[2])
            if not folge or folge[-1] != m:
                folge.append(m)
            if int(z[1]) != s0:
                s0 = int(z[1])
                schritte += 1
    return folge, schritte


def halt():
    app.panik()
    runden(0.4, lambda: not app.spielt())


t0 = time.monotonic()
while time.monotonic() - t0 < 60 and not (app.ton.z and app.ton.z[63] >= 1.0):
    runden(0.3)


def frisch(saat, bpm=240):
    halt()
    if app.bearbeiten:
        app.bearbeiten_schalten(False)
    p = app.projekt = generator.erzeugen("Techno", saat=saat)
    p["g"]["bpm"] = bpm
    gef = [i for i in range(M.NPAT) if not M.muster_leer(p["muster"][i])]
    for i in gef:
        p["muster"][i]["len"] = 16                               # kurze Muster: die Kette zählt schnell weiter
    p["kette"], p["kette_n"] = gef[:4], [1, 1, 1, 1]
    app.e.update(lied=True, autofill=2, fills="oft", uebergaenge="viel", var_tippen="sofort", var_wechsel="sofort")
    app.kette_halt = None
    app.var_start = None
    app.ansicht = "raster"
    app.alles_senden()
    runden(0.3)
    return p


print("1. ✎ Halten einschalten (PAD + PLAY)")
p = frisch(50)
app.play(True)
runden(3, lambda: app.spielt() and app.kette_pos >= 0)
folge, _ = gespielt(2.5)
pruef(len(folge) >= 2, f"ohne Halten läuft die Kette weiter ({[M.MUSTER_NAMEN[m] for m in folge]})")
ST.taste(app, "PAD", True)
runden(0.4)
_, k, _ = ST.karte(app)
pruef("✎ Halten" in k.get("PLAY", ("",))[0], f"Tastenkarte: PAD gehalten zeigt ✎ Halten auf PLAY ({k.get('PLAY')})")
ST.taste(app, "PLAY", True)
ST.taste(app, "PLAY", False)
ST.taste(app, "PAD", False)
pruef(app.bearbeiten, "PAD + PLAY schaltet ✎ Halten ein")
pruef(app.spielt(), "   die Musik läuft weiter (PAD + PLAY ist kein Start/Stop)")
m = app.projekt["akt"]
runden(2.5, lambda: app.laufende() == m)
del gesendet[:]
folge, schritte = gespielt(4.0)
pruef(folge == [m], f"   {M.MUSTER_NAMEN[m]} wiederholt sich ({[M.MUSTER_NAMEN[x] for x in folge]})")
pruef(schritte > 40, f"   der Takt läuft weiter ({schritte} Schritte in 4 s)")
regie_ = [b for b in gesendet if b.get("c") in ("zusatz", "regie_klang", "regie_versatz")]
pruef(not regie_, f"   die Regie schickt nichts ({len(regie_)} Befehle)")
pruef(not app.auto_fill, "   Auto-Fill ruht")
_, k, _ = ST.karte(app)
pruef("Halten aus" in k["BACK"][0], f"   BACK im Raster zeigt „✎ Halten aus“ ({k['BACK'][0]})")
foto("an")

print("2. Im Halten bauen und wechseln")
app.spur, app.cur = 2, 5
vor = bool(app.muster["spuren"][2][5])
del gesendet[:]
taste("SEL")
pruef(bool(app.muster["spuren"][2][5]) != vor, "SEL setzt/löscht den Schritt")
pruef(any(b.get("c") == "schritte" and b.get("m") == m and b.get("t") == 2 and bytes.fromhex(b["d"])[5 * 7] & 1 == (0 if vor else 1) for b in gesendet),
      "   der Klang-Kern bekommt ihn sofort")
ziel = next(i for i in p["kette"] if i != m)
app.variation_tippen(ziel)                                     # Raster-Chip
pruef(app.bearbeiten and app.projekt["akt"] == ziel, f"Raster-Chip {M.MUSTER_NAMEN[ziel]}: Raster wechselt, Halten bleibt an")
runden(2.5, lambda: app.laufende() == ziel)
folge, _ = gespielt(3.0)
pruef(folge == [ziel], f"   jetzt wiederholt sich {M.MUSTER_NAMEN[ziel]} ({[M.MUSTER_NAMEN[x] for x in folge]})")
ausser = next(i for i in range(M.NPAT) if not M.muster_leer(p["muster"][i]) and i not in p["kette"])
app.bank = ausser // 8
mit_ebene("ZS3", ST.NUMMERN[ausser % 8])                      # ZS3 + Nummer: auch eine Variation außerhalb der Kette
runden(2.5, lambda: app.laufende() == ausser)
folge, _ = gespielt(2.5)
pruef(folge == [ausser] and app.projekt["kette"] == p["kette"], f"ZS3 + Nummer ({M.MUSTER_NAMEN[ausser]}, nicht in der Kette): bleibt dort, Kette unverändert")
halt()
pruef(app.bearbeiten, "Stop lässt ✎ Halten an")
app.play(True)
runden(2.0, lambda: app.laufende() >= 0)
pruef(app.laufende() == ausser, f"Play beginnt bei der bearbeiteten Variation ({M.MUSTER_NAMEN[app.laufende()] if app.laufende() >= 0 else '–'})")

print("3. Aus: die Kette läuft ab hier weiter")
app.ansicht = "raster"
taste("BACK")
pruef(not app.bearbeiten, "BACK im Raster schaltet ✎ Halten aus")
pruef(app.kette_einschub == ausser and app.kette_pos >= 0, "   nicht in der Kette: zu Ende spielen, dann der nächste Eintrag")
folge, _ = gespielt(4.0)
pruef(len(folge) >= 2 and all(x in p["kette"] for x in folge[1:]), f"   die Kette läuft weiter ({[M.MUSTER_NAMEN[x] for x in folge]})")
app.bearbeiten_schalten(True)
runden(0.3)
k2 = p["kette"][2]
app.variation_waehlen(k2)
runden(2.5, lambda: app.laufende() == k2)
app.bearbeiten_schalten(False)
pruef(app.kette_pos == 2 and app.kette_einschub is None, f"   in der Kette: ab ihrer Stelle weiter (Stelle {app.kette_pos + 1})")
folge, _ = gespielt(3.5)
pruef(len(folge) >= 2 and folge[1] == p["kette"][3], f"   danach kommt der nächste Eintrag ({[M.MUSTER_NAMEN[x] for x in folge]})")

print("4. Festgehaltene Variation wird mit ✎ Halten zur gespielten")
lf = app.laufende()
fest = next(i for i in p["kette"] if i != lf)
app.festhalten = None
app.variation_tippen(fest)
pruef(app.festhalten == fest, "Raster hält fest (Musik läuft woanders)")
app.bearbeiten_schalten(True)
pruef(app.festhalten is None and app.projekt["akt"] == fest, "✎ Halten: Festhalten ist vorbei, die bearbeitete ist gewählt")
pruef(runden(2.5, lambda: app.laufende() == fest), f"   und wird gespielt ({M.MUSTER_NAMEN[fest]})")
foto("festgehalten-dann-halten")

print("5. Kopieren, Rückgängig, Speichern")
frei = next(i for i in range(M.NPAT) if M.muster_leer(app.projekt["muster"][i]))
app.kopie_start(fest)
app.variation_tippen(frei)                                     # im Kopiermodus: Ziel wählen
app.kopie_einfuegen()
pruef(app.projekt["muster"][frei] == app.projekt["muster"][fest] and app.bearbeiten, "Kopieren → Einfügen im Halten")
app.zurueck()
pruef(M.muster_leer(app.projekt["muster"][frei]), "Rückgängig holt den Platz zurück")
app.sichern()
stand = json.dumps(app.projekt["muster"], sort_keys=True)
roh = M._packen(app.projekt) if hasattr(M, "_packen") else None
if roh is not None:
    zurueck_ = M._entpacken(json.loads(json.dumps(roh)))
    pruef(json.dumps(zurueck_["muster"], sort_keys=True) == stand, "Speichern und Laden ändern nichts")

print("6. Zufall")
rnd = random.Random(7)
ausnahmen = 0
for i in range(220):
    w = rnd.random()
    try:
        if w < 0.12:
            mit_ebene("PAD", "PLAY")
        elif w < 0.3:
            app.variation_tippen(rnd.randrange(M.NPAT))
        elif w < 0.4:
            mit_ebene("ZS3", rnd.choice(ST.NUMMERN))
        elif w < 0.6:
            app.cur = rnd.randrange(16)
            app.spur = rnd.randrange(M.NT)
            taste("SEL")
        elif w < 0.66:
            taste("PLAY")
        elif w < 0.7:
            taste("BACK")
        elif w < 0.73:
            app.zurueck()
        elif w < 0.75:
            app.wuerfeln("Techno")
        elif w < 0.8:
            app.kopie_start(rnd.randrange(M.NPAT)) if app.kopie is None else app.kopie_abbrechen()
        runden(0.03)
    except Exception as e:
        ausnahmen += 1
        print("    Ausnahme:", repr(e))
    kette = app.projekt.get("kette") or []
    if app.kette_pos >= len(kette) or (app.bearbeiten and app.festhalten is not None):
        pruef(False, f"Zufall Schritt {i}: Zustand ungültig (Stelle {app.kette_pos}, Kette {len(kette)}, festgehalten {app.festhalten})")
        break
pruef(ausnahmen == 0, f"Zufall: keine Ausnahme ({ausnahmen})")
halt()

print()
if fehler:
    print(f"{len(fehler)} Fehler:")
    for f in fehler:
        print("  -", f)
    sys.exit(1)
print("Alles in Ordnung.")
pygame.quit()
os._exit(0)
