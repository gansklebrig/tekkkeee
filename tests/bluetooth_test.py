#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bluetooth am Gerät (bluetoothwahl.py) mit einer nachgestellten bluetooth.py von ZynSimple (tests/bluetooth_attrappe.py):
Menü-Zeile (unter dem WLAN), Seite, Suchen, Verbinden, Koppeln geht nicht, Trennen, wieder an, Vergessen nur mit
„Nochmal tippen“, Einrichten (nicht im Auftritts-Modus), Zeitgrenze, kaputte Antwort, Dauertest sperrt, ZynSimple zu alt –
und die Oberfläche wartet nie. Tastenlicht über karte().   python3 tests/bluetooth_test.py"""
import json
import os
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-bt-")
ZUSTAND = TMP + "/bt.json"
os.environ["TM_KEIN_JACK_SUCHEN"] = "1"
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1", TM_KEINE_BERICHTE="1",
                  ZG_NMCLI=os.path.join(HIER, "nmcli_attrappe.py"), NMCLI_ZUSTAND=TMP + "/nmcli.json", TM_NETZ_ZEIT="2", ZS_WLAN_ZEIT="2",
                  TM_BLUETOOTH=os.path.join(HIER, "bluetooth_attrappe.py"), BT_ZUSTAND=ZUSTAND,
                  ZS_AUFTRITT=TMP + "/auftritt", ZS_DT_MARKE=TMP + "/dt.laeuft", ZS_DT_STOPP=TMP + "/dt.stopp")

BOX = {"mac": "AA:BB:CC:00:11:22", "name": "Party-Box", "gekoppelt": True, "verbunden": False, "audio": True}
NEU = {"mac": "AA:BB:CC:33:44:55", "name": "Anlage Wohnzimmer", "gekoppelt": False, "verbunden": False, "audio": True}
STUR = {"mac": "AA:BB:CC:66:77:88", "name": "Sturer Kopfhörer", "gekoppelt": False, "verbunden": False, "audio": True, "koppelbar": False}


def zustand(**mehr):
    z = {"eingerichtet": False, "an": False, "ziel": "", "name": "", "geraete": [dict(BOX)], "gefunden": [dict(NEU), dict(STUR)]}
    z.update(mehr)
    with open(ZUSTAND, "w", encoding="utf-8") as f:
        json.dump(z, f)


def lesen():
    with open(ZUSTAND, encoding="utf-8") as f:
        return json.load(f)


def aendern(**mehr):
    z = lesen()
    z.update(mehr)
    with open(ZUSTAND, "w", encoding="utf-8") as f:
        json.dump(z, f)


fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


zustand()
import pygame  # noqa: E402

import ansichten  # noqa: E402
import bluetoothwahl  # noqa: E402
import steuerung as ST  # noqa: E402
import tekk  # noqa: E402

print("bluetoothwahl.aufruf – direkt")
d = bluetoothwahl.aufruf(["stand"], 10)
pruef(d.get("da") and d["geraete"][0]["name"] == "Party-Box", f"stand: eine Zeile JSON gelesen ({d.get('geraete')})")
aendern(schlaf={"stand": 5})
t = time.monotonic()
d = bluetoothwahl.aufruf(["stand"], 1)
pruef("fehler" in d and "zu lange" in d["fehler"] and time.monotonic() - t < 3, f"Zeitgrenze: nach 1 s abgebrochen ({d})")
aendern(schlaf={}, kaputt=True)
d = bluetoothwahl.aufruf(["stand"], 5)
pruef("fehler" in d and "verständlich" in d["fehler"], "kaputte Antwort → Fehlertext statt Absturz")
aendern(kaputt=False)

print("Oberfläche")
app = tekk.App()
langsam = []


def runde(n=1):
    for _ in range(n):
        t = time.monotonic()
        app.meldungen()
        app.ereignisse()
        app.schritt_zeit()
        ansichten.zeichnen(app)
        pygame.display.flip()
        d = time.monotonic() - t
        if d > 0.25:
            langsam.append(d)


def tt(name):
    t = time.monotonic()
    app.taste(name, True)
    app.taste(name, False)
    d = time.monotonic() - t
    if d > 0.1:
        langsam.append(d)


def warten(bed, sek=15):
    t0 = time.monotonic()
    while not bed() and time.monotonic() - t0 < sek:
        runde()
        time.sleep(0.03)
    return bed()


def licht(t):
    return ST.karte(app)[1][t]


def zeile(kennung):
    return next((i for i, z in enumerate(app.liste.zeilen) if z.get("kennung") == kennung), None)


def waehle(kennung):
    i = zeile(kennung)
    app.liste.wahl = i
    return i is not None


def kennungen():
    return [z.get("kennung") for z in app.liste.zeilen]


app.menue_alles()
i = zeile("bluetooth")
w = zeile("wlan")
pruef(i is not None and w is not None and i == w + 1, "Menü → Gerät: „🎧 Bluetooth“ direkt unter dem WLAN")
pruef(app.liste.zeilen[i]["text"] == "🎧 Bluetooth", "die Zeile heißt „🎧 Bluetooth“")
pruef(warten(lambda: not app.bt.beschaeftigt() and app.bt.stand), "der Stand kommt im Hintergrund")
pruef("aus" in bluetoothwahl.kurz_text(app), f"Wert im Menü: {bluetoothwahl.kurz_text(app)}")
runde()
app.liste.wahl = i
tt("SEL")
pruef(isinstance(app.liste, bluetoothwahl.BluetoothListe), "antippen öffnet die Bluetooth-Seite (eine Ebene tief)")
runde()
pruef(licht("UP")[1] != ST.AUS and licht("DOWN")[1] != ST.AUS and licht("SEL")[1] == ST.GRUEN and licht("BACK")[1] == ST.ROT,
      "Licht: ▲ ▼ SEL BACK leuchten")
pruef(licht("LEFT")[1] == ST.AUS and licht("RIGHT")[1] == ST.AUS, "Licht: ← → aus")
pruef(licht("PLAY")[0] == "Start/Stop" and licht("STOP")[0] == "Stop", "PLAY und STOP bleiben in der Hand")
pruef(ST.karte(app)[0].startswith("Bluetooth"), "Tastenkarte: Titel „Bluetooth“")
warten(lambda: not app.bt.beschaeftigt())
runde()
k = kennungen()
pruef(k[:2] == ["stand", "musik_stand"] and k.index("suchen") < k.index("schalten") < k.index("einrichten") < k.index("hinweis")
      < k.index("geraet:" + BOX["mac"]), f"Aufbau: Stand, Musik, 🔍 suchen, ▶, ⚙ einrichten, Hinweis, Geräte ({k})")
pruef(app.liste.zeilen[zeile("suchen")]["text"] == "🔍 Geräte suchen", "Eintrag „🔍 Geräte suchen“")
pruef(app.liste.zeilen[zeile("schalten")]["text"] == "▶ Musik auch über Bluetooth", "Eintrag „▶ Musik auch über Bluetooth“")
pruef("0,2 s" in app.liste.zeilen[zeile("hinweis")]["text"] and "Kabelausgang" in app.liste.zeilen[zeile("hinweis")]["text"], "Hinweis auf die Verzögerung")
pruef("vergessen:" + BOX["mac"] in k, "gekoppeltes Gerät hat eine „vergessen“-Zeile")
foto = os.environ.get("TM_FOTOS")
if foto:
    os.makedirs(foto, exist_ok=True)
    pygame.image.save(app.s, os.path.join(foto, "bluetooth-seite.png"))

bluetoothwahl.NEU_SCHAUEN = 9999.0                 # kein leises Auffrischen dazwischen (die Attrappe schreibt sonst gleichzeitig)

# ▶ ohne Ziel: sucht
waehle("schalten")
tt("SEL")
pruef(app.bt.arbeit == "sucht", "▶ ohne gewähltes Gerät: sucht statt etwas zu tun")
warten(lambda: not app.bt.beschaeftigt())

# suchen, langsam: die Oberfläche wartet nie
aendern(schlaf={"suchen": 1.5}, gefunden=[dict(NEU), dict(STUR)])
waehle("suchen")
t = time.monotonic()
tt("SEL")
pruef(time.monotonic() - t < 0.2 and app.bt.arbeit == "sucht", "🔍 suchen läuft im Hintergrund (Taste kehrt sofort zurück)")
runde()
pruef(any("sucht" in (z.get("text") or "") for z in app.liste.zeilen), "die Seite zeigt „sucht …“")
tt("SEL")
pruef("Moment" in (app.toast or ("",))[0], "zweimal suchen: „Moment – sucht …“ statt zweitem Aufruf")
pruef(warten(lambda: zeile("geraet:" + NEU["mac"]) is not None and not app.bt.beschaeftigt()), "gefundene Geräte erscheinen")
pruef(sum(1 for a in lesen()["aufrufe"] if a.startswith("suchen")) == 2, "nur ein Suchen-Aufruf je Druck")

# verbinden mit einem neuen Gerät
aendern(schlaf={"verbinden": 1.0})
waehle("geraet:" + NEU["mac"])
tt("SEL")
runde()
pruef(app.bt.arbeit == "verbindet" and any("verbindet mit „Anlage Wohnzimmer“" in (z.get("text") or "") for z in app.liste.zeilen),
      "antippen = verbinden, die Seite zeigt „verbindet mit …“")
pruef(licht("SEL")[1] != ST.GRUEN, "SEL matt, solange verbunden wird")
pruef(warten(lambda: not app.bt.beschaeftigt()), "Verbinden fertig")
runde()
st = app.bt.stand
pruef(st["an"] and st["verbunden"] and st["ziel"] == NEU["mac"], "verbunden, Musik an, Ziel gemerkt")
pruef(app.liste.zeilen[zeile("schalten")]["text"] == "■ Trennen", "jetzt steht „■ Trennen“ da")
pruef("✓ Verbunden" in app.liste.zeilen[zeile("ergebnis")]["text"], "Ergebnis oben: ✓ Verbunden")
pruef("an" in bluetoothwahl.kurz_text(app) and "Anlage" in bluetoothwahl.kurz_text(app), f"Menü-Wert: {bluetoothwahl.kurz_text(app)}")

# Koppeln geht nicht
aendern(schlaf={})
waehle("geraet:" + STUR["mac"])
tt("SEL")
warten(lambda: not app.bt.beschaeftigt())
runde()
pruef(app.bt.ergebnis and not app.bt.ergebnis["ok"] and "Kopplungs-Modus" in app.bt.ergebnis["text"], "Koppeln geht nicht: Grund in Rot")
pruef(app.bt.stand["ziel"] == NEU["mac"], "das bisherige Ziel bleibt")

# trennen und wieder an
waehle("schalten")
tt("SEL")
warten(lambda: not app.bt.beschaeftigt())
runde()
pruef(not app.bt.stand["an"] and lesen()["aufrufe"][-2] == "trennen", "■ Trennen ruft „trennen“")
pruef(app.liste.zeilen[zeile("schalten")]["text"] == "▶ Musik auch über Bluetooth", "danach wieder ▶")
waehle("schalten")
tt("SEL")
warten(lambda: not app.bt.beschaeftigt())
pruef(app.bt.stand["an"] and f"verbinden {NEU['mac']}" in lesen()["aufrufe"], "▶ mit gemerktem Gerät verbindet es wieder")

# vergessen nur mit „Nochmal tippen“
runde()
waehle("vergessen:" + BOX["mac"])
vorher = len(lesen()["aufrufe"])
tt("SEL")
runde()
pruef(not app.bt.beschaeftigt() and len(lesen()["aufrufe"]) == vorher, "einmal tippen vergisst noch nichts")
pruef("Nochmal tippen" in app.liste.zeilen[zeile("vergessen:" + BOX["mac"])]["wert"](), "die Zeile sagt „Nochmal tippen = vergessen“")
tt("SEL")
warten(lambda: not app.bt.beschaeftigt())
runde()
pruef(zeile("geraet:" + BOX["mac"]) is None and f"vergessen {BOX['mac']}" in lesen()["aufrufe"], "zweimal tippen: Gerät vergessen")

# einrichten (nur wenn nicht eingerichtet, nicht im Auftritts-Modus)
open(TMP + "/auftritt", "w").close()
app.bt.nr += 1
runde()
pruef(zeile("einrichten") is None, "Auftritts-Modus: kein „⚙ einrichten“")
os.remove(TMP + "/auftritt")
app.bt.nr += 1
runde()
pruef(waehle("einrichten"), "ohne Auftritts-Modus: „⚙ Bluetooth-Ton einrichten“ da")
tt("SEL")
pruef(app.bt.arbeit == "richtet ein", "einrichten läuft im Hintergrund")
warten(lambda: not app.bt.beschaeftigt())
runde()
pruef(app.bt.stand.get("eingerichtet") and zeile("einrichten") is None, "eingerichtet: der Eintrag verschwindet")
pruef(bluetoothwahl.FRIST["einrichten"] >= 600 and bluetoothwahl.FRIST["verbinden"] >= 60 and bluetoothwahl.FRIST["suchen"] <= 25,
      "Zeitgrenzen: suchen kurz, verbinden ~70 s, einrichten bis 20 min")

# Zeitgrenze im Betrieb: die Seite meldet „dauerte zu lange“
alt_frist = dict(bluetoothwahl.FRIST)
bluetoothwahl.FRIST["trennen"] = 1
aendern(schlaf={"trennen": 4})
waehle("schalten")
tt("SEL")
pruef(warten(lambda: not app.bt.beschaeftigt(), 8), "hängendes Werkzeug: nach der Zeitgrenze wieder frei")
pruef("zu lange" in app.bt.ergebnis["text"], f"… mit Meldung ({app.bt.ergebnis['text']})")
bluetoothwahl.FRIST.update(alt_frist)
aendern(schlaf={})

# Dauertest sperrt
open(TMP + "/dt.laeuft", "w").close()
tekk._dt[0] = 0.0
vorher = len(lesen()["aufrufe"])
waehle("suchen")
tt("SEL")
waehle("schalten")
tt("SEL")
bluetoothwahl.liste_oeffnen(app)
time.sleep(0.3)
pruef(len(lesen()["aufrufe"]) == vorher and not app.bt.beschaeftigt(), "Dauertest: nichts wird ausgelöst")
os.remove(TMP + "/dt.laeuft")
tekk._dt[0] = 0.0

# BACK: zurück ins Menü auf die Bluetooth-Zeile
tt("BACK")
pruef(app.liste is not None and app.liste.zeilen[app.liste.wahl].get("kennung") == "bluetooth", "BACK: zurück ins Menü, auf der Bluetooth-Zeile")

# ZynSimple zu alt: die Datei fehlt
alt_pfad = bluetoothwahl.PFAD
bluetoothwahl.PFAD = TMP + "/gibtsnicht.py"
app.liste = None
app.menue_alles()
z = app.liste.zeilen[zeile("bluetooth")]
pruef(z["text"] == "Bluetooth: braucht ZynSimple 10.0", f"ohne ZynSimple 10.0: „{z['text']}“")
runde()
app.liste.wahl = zeile("bluetooth")
tt("SEL")
pruef(not isinstance(app.liste, bluetoothwahl.BluetoothListe) and not app.bt.starten("stand"), "… und tut nichts")
bluetoothwahl.PFAD = alt_pfad

# läuft gerade nur ein leises Auffrischen, wird ein Befehl vorgemerkt statt verworfen
app.liste = None
aendern(schlaf={"stand": 1.0})
app.bt.starten("stand")
pruef(app.bt.starten("trennen") and app.bt.arbeit == "trennt", "Befehl während „schaut“: vorgemerkt, zeigt gleich „trennt …“")
pruef(warten(lambda: not app.bt.beschaeftigt(), 10) and lesen()["aufrufe"][-3:-1] == ["stand", "trennen"], "… und läuft gleich danach")
aendern(schlaf={})

pruef(not langsam, f"die Oberfläche wartet nie (langsame Bilder/Tasten: {[round(x, 2) for x in langsam]})")
print()
if fehler:
    print(f"✗ {len(fehler)} Fehler")
    sys.exit(1)
print("✓ Bluetooth: alles gut")
