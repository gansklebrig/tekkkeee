#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Die Oberfläche ohne Bildschirm durchspielen (mit der echten Ton-Maschine, stumm): jede Ansicht, Tippen, Tasten,
Drehregler, Würfeln, Speichern/Laden, Menü. Legt Bildschirmfotos ab:  python3 tests/ui_test.py /tmp/fotos [800x480]"""
import os
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-ui-")
FOTOS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(TMP, "fotos")
os.makedirs(FOTOS, exist_ok=True)
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE=sys.argv[2] if len(sys.argv) > 2 else "800x480")

import pygame  # noqa: E402

import ansichten  # noqa: E402
import modell as M  # noqa: E402
import tekk  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


app = tekk.App()


def runde(n=1, pause=0.0):
    for _ in range(n):
        app.meldungen()
        app.ereignisse()
        app.schritt_zeit()
        ansichten.zeichnen(app)
        pygame.display.flip()
        if pause:
            time.sleep(pause)


def foto(name):
    runde()
    pygame.image.save(app.s, os.path.join(FOTOS, name + ".png"))


def tipp(x, y):
    """Tipp in Entwurfs-Koordinaten (800×480)"""
    pos = (app.x0 + tekk.S(x), app.y0 + tekk.S(y))
    runde()
    app.zonen.druck(pos)
    app.zonen.los(pos)
    runde()


t0 = time.time()
while not (app.ton.bereit and app.werk[0] >= 1.0) and time.time() - t0 < 60:
    runde(1, 0.05)
pruef(app.ton.bereit, "Ton-Maschine läuft")
pruef(app.werk[0] >= 1.0, "Klänge sind gebaut")
pruef(app.z is not None and app.z[68] in (1, 2), "Zustand kommt an (" + ("JACK" if app.z[68] == 1 else "stumm, ohne JACK") + ")")
runde(5, 0.05)

print("Raster")
app.projekt = M.neues_projekt()
app.alles_senden()
tipp(98 + 37 * 0 + 10, 42 + 24 + 20)            # Kick, Schritt 1
tipp(98 + 37 * 4 + 10, 42 + 24 + 20)            # Kick, Schritt 5
pruef(app.muster["spuren"][0][0] is not None and app.muster["spuren"][0][4] is not None, "Tippen setzt Schritte")
tipp(98 + 37 * 0 + 10, 42 + 24 + 20)
pruef(app.cur == 0 and app.muster["spuren"][0][0] is not None, "erster Tipp auf gesetzten Schritt wählt ihn nur aus")
tipp(98 + 37 * 0 + 10, 42 + 24 + 20)
pruef(app.muster["spuren"][0][0] is None, "zweiter Tipp löscht ihn")
tipp(98 + 37 * 2 + 10, 42 + 24 + 45.5 * 5 + 20)  # Acid, Schritt 3
pruef(app.spur == 5 and app.muster["spuren"][5][2] is not None, "Tipp in anderer Zeile wählt die Spur")
app.dreh(0, 2)
pruef(app.muster["spuren"][5][2][1] == M.skala_schritt(0, "Moll", 2), "Drehregler 1 ändert den Ton in der Skala")
app.taste("DREH3", True)
pruef(app.muster["spuren"][5][2][4] == 2, "Drehregler 3 drücken = Wirbel")
app.taste("RIGHT", True)
app.taste("SEL", True)
pruef(app.muster["spuren"][5][3] is not None, "Pfeil + SEL setzt einen Schritt")
foto("1-raster-leer")

print("Würfeln und Abspielen")
app.wuerfeln("Tekk")
pruef(sum(1 for m in app.projekt["muster"] if not M.muster_leer(m)) == 4, "Würfel füllt vier Muster")
app.taste("PLAY", True)
runde(30, 0.03)
pruef(app.spielt() and app.z[1] > 0, f"läuft (Schritt {app.z[1]:.0f}, Muster {M.MUSTER_NAMEN[int(app.z[2])]})")
foto("2-raster-tekk")
app.taste("CTRL", True)
foto("3-klang-kick")
app.spur_wahl(5)
app.taste("RIGHT", True)
foto("4-klang-acid")
vor = app.projekt["spuren"][5]["p"]["cut"]
tipp(400, 120 + 28)
pruef(app.ansicht == "klang", "Klang-Ansicht")
app.kseite = 0
tipp(600, 120 + 28)
pruef(app.projekt["spuren"][5]["p"]["cut"] != vor, "Schieber ziehen ändert den Filter")
alt = [list(s) if s else None for s in app.muster["spuren"][5]]
app.spur_wuerfeln()
pruef(app.muster["spuren"][5] != alt, "Spur würfeln erfindet die Spur neu")
app.zurueck()
pruef(app.muster["spuren"][5] == alt, "Rückgängig holt sie zurück")
app.klang_wahl()
foto("5-klang-waehlen")
app.liste = None
app.taste("MIXER", True)
foto("6-mischer")
tipp(38, 400)
pruef(app.projekt["spuren"][0]["p"]["mute"] == 1, "Stumm im Mischer")
tipp(38, 400)
app.taste("ZS3", True)
foto("7-muster")
tipp(4 + 2 * 100 + 40, 44 + 30)
runde(40, 0.03)
pruef(app.projekt["akt"] == 2, "Muster antippen wählt es")
t0 = time.time()
while int(app.z[2]) != 2 and time.time() - t0 < 5:
    runde(1, 0.03)
pruef(int(app.z[2]) == 2, "… und die Maschine wechselt im Takt")
app.muster_kopieren()
pruef(app.projekt["akt"] == 4 and not M.muster_leer(app.projekt["muster"][4]), "Muster kopieren auf den nächsten freien Platz")
app.tonart(grundton=9, skala="Phrygisch")
pruef(all(s is None or (s[1] % 12) in M.SKALEN["Phrygisch"] for s in app.projekt["muster"][2]["spuren"][5]), "Tonart-Wechsel zieht die Melodie mit")
app.taste("ALT", True)
app.taste("F1", True)
app.taste("F3", True)
foto("8-live")
pruef(app.live["fill"] and app.live["stutter"], "F1/F3 halten Fill und Stotter")
app.taste("F1", False)
app.taste("F3", False)
pruef(not app.live["fill"], "loslassen beendet sie")
app.taste("MENU", True)
foto("9-menue")
pruef(app.liste is not None, "Menü offen")
for _ in range(12):
    app.taste("DOWN", True)
foto("10-menue-takt")
app.taste("BACK", True)
pruef(app.liste is None, "BACK schließt das Menü")
app.stil_liste()
foto("11-stil")
app.liste = None
app.hilfe = True
foto("12-hilfe")
app.hilfe = False

print("Beat bauen, Presets, Stimmungen")
import presets as PR  # noqa: E402
app.werk_laden("Hüpfburg")
pruef(app.projekt["name"] == "Hüpfburg" and app.projekt["g"]["bpm"] == 172, "Werk-Preset laden")
app.taste("PAD", True)
app.taste("PAD", True)
pruef(app.ansicht == "raster" and app.rmodus == "spur", "PAD nochmal = Regler zum Bauen")
app.spur_wahl(0)
app.dreh(0, 1)
app.dreh(0, 1)
pruef(app.figur_name[(app.projekt["akt"], 0)] == "Ende doppelt", "Regler 1 dreht durch die Figuren")
app.spur_wahl(2)
app.dreh(1, -10)
pruef(app.muster["dichte"][2] == 50, "Regler 2 = Dichte")
vor = [bool(s) for s in app.muster["spuren"][3]]
app.dreh(2, 1)
pruef([bool(s) for s in app.muster["spuren"][3]] == vor and [bool(s) for s in app.muster["spuren"][2]][1] == [bool(s) for s in PR.werk("Hüpfburg")["muster"][1]["spuren"][2]][0], "Regler 3 dreht nur die gewählte Spur")
app.dreh(3, 4)
pruef(abs(app.projekt["spuren"][2]["p"]["var"] - 0.45) < 0.01, "Regler 4 = Lebendig")
foto("13-raster-bauen")
app.taste("DREH1", True)
pruef(not any(app.muster["spuren"][2]), "Regler 1 drücken leert die Spur")
app.zurueck()
pruef(any(app.muster["spuren"][2]), "… und Rückgängig holt sie wieder")
app.taste("PAD", True)
akt = app.projekt["akt"]
app.variation()
pruef(app.projekt["akt"] != akt and app.muster["spuren"] != app.projekt["muster"][akt]["spuren"], "„Variation davon“ legt ein verändertes Muster an")
app.spur_wahl(5)
app.klang_speichern()
app.klang_laden(werk="Kreischer")
pruef(app.projekt["spuren"][5]["p"]["res"] == 0.9, "Synth-Klang ab Werk laden")
app.klang_laden(PR.lesen(PR.liste(tekk.DATEN, "klang")[0][1]))
pruef(app.projekt["spuren"][5]["p"]["res"] == 0.82, "eigenen Klang speichern und wieder laden")
app.klang_wahl()
foto("14-klang-liste")
app.stimmung_speichern()
m_vor = M._packen(app.projekt)["muster"]
app.stimmung_laden(dict(PR.werk_stimmung("Sägewerk"), name="Sägewerk"))
pruef(M._packen(app.projekt)["muster"] == m_vor and app.projekt["spuren"][0]["p"]["drive"] == 0.3, "Stimmung laden: neue Klänge, gleiche Muster")
app.stimmung_laden(PR.lesen(PR.liste(tekk.DATEN, "stimmung")[0][1]))
pruef(app.projekt["spuren"][0]["p"]["drive"] == 0.12, "eigene Stimmung speichern und wieder laden")
app.stimmung_liste()
foto("15-stimmungen")
app.laden_liste()
foto("16-laden")
app.loesch_liste()
n = len(app.liste.zeilen)
next(z for z in app.liste.zeilen if z.get("ok"))["ok"]()
pruef(len(app.liste.zeilen) == n - 1, "Eigenes löschen")
app.liste = None
app.e["autofill"] = 4
app.play(True)
t0, gesehen_fill = time.time(), False
while time.time() - t0 < 8 and not gesehen_fill:
    runde(1, 0.02)
    gesehen_fill = app.live["fill"]
pruef(gesehen_fill, "Auto-Fill wirbelt am Ende jedes 4. Takts")
app.e["autofill"] = 0
app.taste("STOP", True)
runde(3, 0.02)
pruef(not app.live["fill"], "… und hört wieder auf")

print("Regler-Bewegungen aufzeichnen, USB-Stick")
app.werk_laden("Hüpfburg")
app.ansicht = "live"
app.play(True)
app.rec_setzen(True)
t0 = time.time()
while time.time() - t0 < 3.0:
    app.dreh(0, -1)                                # Filter langsam zudrehen
    runde(1, 0.04)
bahn = app.projekt["muster"][int(app.z[2])].get("auto", {}).get("g:filter", {})
pruef(len(bahn) >= 8 and min(bahn.values()) < 0.2, f"REC + Drehen zeichnet die Bewegung auf ({len(bahn)} Schritte)")
app.rec_setzen(False)
app.glob_aendern("filter", wert=0.5)
pruef(len(app.projekt["muster"][int(app.z[2])]["auto"]["g:filter"]) == len(bahn), "ohne REC bleibt die Aufzeichnung unberührt")
pruef(app.regler()[0][0].endswith("~"), "der Regler zeigt mit ~, dass er sich von selbst bewegt")
app.ansicht = "muster"
foto("17-muster-bewegung")
app.auto_loeschen()
pruef(app.auto_anzahl() == 0, "Bewegungen löschen")
app.zurueck()
pruef(app.auto_anzahl() == 1, "… und Rückgängig holt sie zurück")
app.auto_loeschen()
app.taste("STOP", True)
import stick  # noqa: E402
import numpy as np  # noqa: E402
import klang as KL  # noqa: E402
sd = os.path.join(TMP, "stick", "Meine Kicks")
os.makedirs(sd)
KL.wav_schreiben(os.path.join(sd, "wumm.wav"), np.sin(np.arange(9000) * 0.05), 44100)
stick.sticks = lambda: [("TESTSTICK", os.path.dirname(sd))]
app.spur_wahl(0)
app.stick_liste()
foto("18-stick")
next(z for z in app.liste.zeilen if z["text"] == "Meine Kicks")["ok"]()
next(z for z in app.liste.zeilen if z["text"] == "wumm.wav")["ok"]()
t0 = time.time()
while app.projekt["spuren"][0].get("eigen") != "wumm.wav" and time.time() - t0 < 5:
    runde(1, 0.05)
pruef(app.projekt["spuren"][0].get("eigen") == "wumm.wav" and app.projekt["spuren"][0]["p"]["sample"] >= 256, "Klang vom Stick holen und auf die Spur legen")
app.liste = None

print("Kette, Speichern, Laden")
app.e["lied"] = True
app.projekt["kette"] = [0, 1]
app.taste("STOP", True)
runde(5, 0.03)
app.taste("PLAY", True)
gesehen = set()
t0 = time.time()
while time.time() - t0 < 12 and not gesehen >= {0, 1}:
    runde(1, 0.03)
    gesehen.add(int(app.z[2]))
pruef(gesehen >= {0, 1}, f"Kette läuft durch die Muster ({sorted(gesehen)})")
app.taste("STOP", True)
app.speichern()
name = app.projekt["datei"]
kopie = M._packen(app.projekt)
app.wuerfeln("Acid")
app.laden(os.path.join(tekk.PROJEKTE, name + ".json"))
pruef(M._packen(app.projekt)["muster"] == kopie["muster"], "Speichern und Laden")
app.sichern()
pruef(os.path.isfile(tekk.AKTUELL), "Stand wird für den nächsten Start gesichert")
for a, _, _ in M.ANSICHTEN:                       # jede Fläche jeder Ansicht einmal antippen – nichts darf abstürzen
    app.ansicht = a
    runde()
    for z in list(app.zonen.liste):
        app.liste = None
        app.hilfe = False
        app.ansicht = a
        app.zonen.druck(z[0].center)
        app.zonen.zieh((z[0].centerx + 3, z[0].centery - 9))
        app.zonen.los(z[0].center)
        runde()
app.liste = None
pruef(True, "alle Flächen aller Ansichten angetippt, kein Absturz")
app.menue()
for i, z in enumerate(app.liste.zeilen):
    if z.get("dreh"):
        z["dreh"](1)
        z["dreh"](-1)
    if z.get("wert"):
        z["wert"]()
pruef(True, "alle Einstellungen einmal hin und her")
app.ende()
print()
if fehler:
    print(f"{len(fehler)} Fehler:", *fehler, sep="\n  ")
    sys.exit(1)
print("Oberflächen-Test: alles in Ordnung · Fotos in", FOTOS)
