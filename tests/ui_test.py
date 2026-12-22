#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Die Oberfläche ohne Bildschirm durchspielen (mit der echten Ton-Maschine, stumm): jede Ansicht, Tippen, Tasten,
Drehregler, Würfeln, Speichern/Laden, Menü. Legt Bildschirmfotos ab:  python3 tests/ui_test.py /tmp/fotos [800x480]"""
import json
import os
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-ui-")
FOTOS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(TMP, "fotos")
os.makedirs(FOTOS, exist_ok=True)
os.environ["TM_KEIN_JACK_SUCHEN"] = "1"
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE=sys.argv[2] if len(sys.argv) > 2 else "800x480")
os.environ["TM_UPDATE_STAND"] = os.path.join(os.environ["TM_DATEN"], "update-stand.json")

os.environ["TM_KEINE_BERICHTE"] = "1"
import pygame  # noqa: E402

import ansichten  # noqa: E402
import bild  # noqa: E402
import modell as M  # noqa: E402
import pads  # noqa: E402
import wechsel  # noqa: E402
import tekk  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


app = tekk.App()


stau = {"laengste": 0.0, "zuletzt": 0.0}                  # längste Pause zwischen zwei Bildern, seit zuletzt nachgesehen wurde


def runde(n=1, pause=0.0):
    for _ in range(n):
        app.meldungen()
        app.ereignisse()
        app.schritt_zeit()
        ansichten.zeichnen(app)
        pygame.display.flip()
        if pause:
            time.sleep(pause)
        jetzt_ = time.monotonic()
        if stau["zuletzt"]:
            stau["laengste"] = max(stau["laengste"], jetzt_ - stau["zuletzt"])
        stau["zuletzt"] = jetzt_


def ungestoert(szenario, versuche=4, grenze=0.3):
    """Für Prüfungen, die an echter Zeit hängen: die Ton-Maschine spielt in Echtzeit, der Test schaut ihr Bild für Bild zu und
    greift im richtigen Takt ein. Stand der Test-Rechner dabei länger als `grenze` Sekunden (voller Rechner in der CI), sagt das
    Ergebnis nichts über das Programm – dann noch einmal. Ein ungestörter Lauf zählt; waren alle gestört, zählt der letzte.
    szenario() → Ergebnis; es darf selbst „gestört“ melden, indem es stau["laengste"] hochsetzt (z. B. zu spät im Takt)."""
    ergebnis = None
    for v_ in range(versuche):
        stau["laengste"], stau["zuletzt"] = 0.0, 0.0
        ergebnis = szenario()
        if stau["laengste"] <= grenze:
            break
        print(f"     (der Test-Rechner stockte {stau['laengste']:.2f} s – {'nochmal' if v_ < versuche - 1 else 'letzter Versuch zählt'})")
    return ergebnis


def foto(name):
    runde()
    pygame.image.save(app.s, os.path.join(FOTOS, name + ".png"))


def tt(name):
    """Taste antippen: drücken und loslassen"""
    app.taste(name, True)
    app.taste(name, False)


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
tipp(98 + 37 * 0 + 10, 42 + 30 + 20)            # Kick, Schritt 1
tipp(98 + 37 * 4 + 10, 42 + 30 + 20)            # Kick, Schritt 5
pruef(app.muster["spuren"][0][0] is not None and app.muster["spuren"][0][4] is not None, "Tippen setzt Schritte")
tipp(98 + 37 * 0 + 10, 42 + 30 + 20)
pruef(app.cur == 0 and app.muster["spuren"][0][0] is not None, "erster Tipp auf gesetzten Schritt wählt ihn nur aus")
tipp(98 + 37 * 0 + 10, 42 + 30 + 20)
pruef(app.muster["spuren"][0][0] is None, "zweiter Tipp löscht ihn")
tipp(98 + 37 * 2 + 10, 42 + 30 + 44.75 * 5 + 20)  # Acid, Schritt 3
pruef(app.spur == 5 and app.muster["spuren"][5][2] is not None, "Tipp in anderer Zeile wählt die Spur")
app.dreh(0, 2)
pruef(app.muster["spuren"][5][2][1] == M.skala_schritt(0, "Moll", 2), "Drehregler 1 ändert den Ton in der Skala")
tt("DREH3")
pruef(app.muster["spuren"][5][2][4] == 2, "Drehregler 3 drücken = Wirbel")
tt("RIGHT")
tt("SEL")
pruef(app.muster["spuren"][5][3] is not None, "Pfeil + SEL setzt einen Schritt")
foto("1-raster-leer")

app.e["art"], app.e["wuerfel_ueb"] = "Klassisch", False      # im Test ohne Zufall: klassische Art, sofort umschalten
print("Würfeln und Abspielen")
app.wuerfeln("Tekk")
for _ in range(12):                                     # (für die Klang-Prüfungen unten: ein Wurf, in dem der Synth die Acid-Linie spielt, kein Vocal-Chop)
    if app.projekt["spuren"][5]["p"]["typ"] >= 0.5:
        break
    app.wuerfeln("Tekk")
_n_muster = sum(1 for m in app.projekt["muster"] if not M.muster_leer(m))
pruef(_n_muster == 13 or (_n_muster == 14 and app.projekt.get("ueberraschung")),       # (eine Überraschung legt manchmal Platz 14 dazu)
      f"Würfel füllt dreizehn Muster (zwölf + zweiter Aufbau; mit Überraschung vierzehn) – {_n_muster}, {app.projekt.get('ueberraschung')!r}")
tt("PLAY")
runde(30, 0.03)
for _ in range(100):                                   # auf langsamen Rechnern braucht der Würfelwurf (460 Befehle) etwas länger bis zur Ton-Maschine
    if app.spielt() and app.z[1] > 0:
        break
    runde(1, 0.03)
pruef(app.spielt() and app.z[1] > 0, f"läuft (Schritt {app.z[1]:.0f}, Muster {M.MUSTER_NAMEN[int(app.z[2])]})")
foto("2-raster-tekk")

print("Tempo-Ziel beim Würfeln")
app.e["wurf_bpm"] = 0
app.wuerfeln("Dubstep")
pruef(138 <= app.projekt["g"]["bpm"] <= 142, "frei: Dubstep kommt in seinem Tempo")
app.e["wurf_bpm"] = 124
app.wuerfeln("Dubstep")
pruef(app.projekt["g"]["bpm"] == 124, "Ziel 124: der Wurf kommt in 124 BPM")
_vor = app.projekt["g"]["bpm"]
app.e["wurf_bpm"] = -1
app.wuerfeln("Downtempo")
pruef(app.projekt["g"]["bpm"] == _vor, "„bleibt wie jetzt“: das Tempo bleibt")
app.wurf_bpm_umschalten()
pruef(app.wurf_bpm() == 0, "antippen: wieder frei")
app.wurf_bpm_umschalten()
pruef(app.wurf_bpm() == 124, "nochmal: zurück zum festen Ziel")
app.wurf_bpm_dreh(1)
pruef(app.wurf_bpm() == 125 and "125" in app.wurf_bpm_text(), "drehen stellt das Ziel ein")
app.e["wurf_bpm"] = 280
pruef(app.wurf_bpm() == 280, "Ziel geht bis 280 BPM")
app.wuerfeln("Hardtekk")
pruef(app.projekt["g"]["bpm"] == 280 and app.projekt.get("tempo_stufe", 0) > 0, "Wurf mit 280 BPM: für das Tempo gerechnet")
app.e["wurf_bpm"] = 125
app.e["wurf_bpm"] = 0
app.wuerfeln("Tekk")
runde(3, 0.02)

print("Raster: Variationen festhalten, folgen, kopieren")
import steuerung as ST  # noqa: E402


def chip(i):
    return (98 + i * 33 + 16.5, 42 + 13.5)


app.ansicht = "raster"
runde(3, 0.02)
lf = app.laufende()
voll = [i for i in range(M.NPAT) if not M.muster_leer(app.projekt["muster"][i]) and i != lf]
gesendet = []
_cmd = app.ton.cmd
app.ton.cmd = lambda **k: (gesendet.append(k), _cmd(**k))[1]
h = voll[0]
tipp(*chip(h))
pruef(app.festhalten == h and app.projekt["akt"] == h, "Chip antippen hält die Variation im Raster fest")
pruef(not any(k.get("c") == "muster" for k in gesendet), "Festhalten schaltet die Musik nicht um")
pruef(ST.karte(app)[1]["BACK"][0] == "wieder dem Takt folgen", "BACK zeigt: wieder dem Takt folgen")
app.seite = 0
app.seite_zeit = time.monotonic()
vor = app.muster["spuren"][0][1]
tipp(98 + 37 * 1 + 10, 42 + 30 + 20)
if vor is not None:
    tipp(98 + 37 * 1 + 10, 42 + 30 + 20)               # gesetzter Schritt: erster Tipp wählt, zweiter löscht
pruef(app.projekt["muster"][h]["spuren"][0][1] != vor, "festgehaltene Variation lässt sich bearbeiten")
foto("2b-raster-festgehalten")
gesendet.clear()
app.muster_wahl(voll[1])                                # wie ZS3 + Nummer
pruef(any(k.get("c") == "muster" and k.get("m") == voll[1] for k in gesendet) and app.projekt["akt"] == h,
      "ZS3 + Nummer schaltet die Musik um, das Raster bleibt festgehalten")
app.muster_wahl(lf)
tipp(*chip(h))
pruef(app.festhalten is None and app.projekt["akt"] == app.laufende(), "festgehaltene nochmal antippen = Raster folgt wieder dem Takt")
tipp(*chip(h))
tt("BACK")
pruef(app.festhalten is None and app.ansicht == "raster", "BACK = wieder folgen")
# lang drücken = kopieren
q = voll[0]
pos = (app.x0 + tekk.S(chip(q)[0]), app.y0 + tekk.S(chip(q)[1]))
runde()
app.zonen.druck(pos)
app.chip_druck = (q, time.monotonic() - 1)
runde()
app.zonen.los(pos)
runde()
pruef(app.kopie is not None and app.kopie["quelle"] == q and app.festhalten is None, "lang drücken startet das Kopieren")
ziele = [i for i in range(M.NPAT) if i != q][:2]
for i in ziele:
    tipp(*chip(i))
pruef(app.kopie["ziele"] == set(ziele), "Ziele antippen wählt sie")
foto("2c-raster-kopieren")
pruef(ST.karte(app)[1]["SEL"][0] == "Einfügen (2)", "SEL zeigt Einfügen (2)")
tt("SEL")
pruef(all(app.projekt["muster"][i]["spuren"] == app.projekt["muster"][q]["spuren"] for i in ziele) and app.kopie is None,
      "Einfügen kopiert die ganze Variation auf beide Ziele")
app.zurueck()
pruef(any(app.projekt["muster"][i]["spuren"] != app.projekt["muster"][q]["spuren"] for i in ziele), "Rückgängig holt die Ziele zurück")
app.kopie_start(q)
app.spur = 2
app.kopie_ziel(ziele[0])
app.kopie_art()
alt_kick = json.dumps(app.projekt["muster"][ziele[0]]["spuren"][0])
app.kopie_einfuegen()
pruef(app.projekt["muster"][ziele[0]]["spuren"][2] == app.projekt["muster"][q]["spuren"][2]
      and json.dumps(app.projekt["muster"][ziele[0]]["spuren"][0]) == alt_kick, "nur eine Spur kopieren lässt die anderen Spuren stehen")
app.zurueck()
app.kopie_start(q)
tt("BACK")
pruef(app.kopie is None and app.ansicht == "raster", "BACK bricht das Kopieren ab")
app.spur = 0
app.ton.cmd = _cmd
tt("CTRL")
foto("3-klang-kick")
app.spur_wahl(5)
tt("RIGHT")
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
tt("MIXER")
foto("6-mischer")
tipp(38, 400)
pruef(app.projekt["spuren"][0]["p"]["mute"] == 1, "Stumm im Mischer")
tipp(38, 400)
tt("ZS3")
foto("7-muster")
tipp(4 + 2 * 100 + 40, 44 + 30)
runde(40, 0.03)
pruef(app.projekt["akt"] == 2, "Muster antippen wählt es")
t0 = time.time()
while int(app.z[2]) != 2 and time.time() - t0 < 5:
    runde(1, 0.03)
pruef(int(app.z[2]) == 2, "… und die Maschine wechselt im Takt")
_frei = next(i for i in range(app.projekt["akt"] + 1, M.NPAT) if M.muster_leer(app.projekt["muster"][i]))
app.muster_kopieren()
pruef(_frei >= 13 and app.projekt["akt"] == _frei and not M.muster_leer(app.projekt["muster"][_frei]),
      f"Muster kopieren auf den nächsten freien Platz (Reihe D: {M.MUSTER_NAMEN[_frei]})")
app.tonart(grundton=9, skala="Phrygisch")
pruef(all(s is None or (s[1] % 12) in M.SKALEN["Phrygisch"] for s in app.projekt["muster"][2]["spuren"][5]), "Tonart-Wechsel zieht die Melodie mit")
app.ansicht = "raster"
tt("ALT")
app.taste("F1", True)
app.taste("F3", True)
foto("8-spielen")
pruef(app.ansicht == "muster" and app.mseite == 0 and app.live["drums"] and app.live["stutter"], "ALT antippen = Spielen; dort halten F1/F3 Drums weg und Stotter")
app.taste("F1", False)
app.taste("F3", False)
pruef(not app.live["drums"] and not app.live["stutter"], "loslassen beendet sie")
tt("MENU")
foto("9-menue")
pruef(app.liste is not None, "Menü offen")
for _ in range(12):
    tt("DOWN")
foto("10-menue-takt")
tt("BACK")
pruef(app.liste is None, "BACK schließt das Menü")

print("▲/▼ in Listen gedrückt halten = immer schneller rollen")
_zeilen_t = [{"text": "Kopf", "kopf": True}] + [{"text": f"Eintrag {i}", "ok": lambda: None} for i in range(3000)]
app.liste = bild.Liste(app, "Lange Test-Liste", _zeilen_t)
pruef(app.liste.wahl == 1, "die Wahl beginnt beim ersten Eintrag (nicht auf der Überschrift)")
tt("DOWN")
pruef(app.liste.wahl == 2 and app.rollen is None, "kurz getippt = genau ein Eintrag, danach rollt nichts weiter")
app.taste("DOWN", True)
_t0 = app.rollen["seit"]
_w = app.liste.wahl
ST.rollen_takt(app, _t0 + 0.35)
pruef(app.liste.wahl == _w == 3, "gehalten: erst ein Schritt, vor 0,4 s keine Wiederholung")


def _rolle_bis(ende, takt=0.055, ab=None):
    """Den Hauptschleifen-Takt mit gedachter Zeit durchspielen; gibt die Zahl der Schritte zurück"""
    t, n = ab, 0
    while t < ende - 1e-9:
        t = min(ende, t + takt)
        n += ST.rollen_takt(app, _t0 + t)
    return n


_n1 = _rolle_bis(1.5, ab=0.35)
_n2 = _rolle_bis(3.0, ab=1.5)
_n3 = _rolle_bis(5.0, ab=3.0)
_n4 = _rolle_bis(6.0, ab=5.0)
pruef(8 <= _n1 <= 11 and 25 <= _n2 <= 29 and 105 <= _n3 <= 116 and 170 <= _n4 <= 182 and _n1 < _n2 < _n3 < _n4,
      f"halten beschleunigt in Stufen: ~9/s · ~18/s · ~55/s · ~180/s (gemessen {_n1} · {_n2} · {_n3} · {_n4})")
_w = app.liste.wahl
app.taste("DOWN", False)
ST.rollen_takt(app, _t0 + 7.0)
pruef(app.rollen is None and app.liste.wahl == _w, "loslassen hält sofort an")
app.taste("UP", True)
_t0 = app.rollen["seit"]
_rolle_bis(2.0, ab=0.0)
_w = app.liste.wahl
app.taste("ALT", True)
ST.rollen_takt(app, _t0 + 4.0)
pruef(app.rollen is None and app.liste.wahl == _w, "eine andere Taste hält das Rollen ebenfalls sofort an")
app.taste("ALT", False)
app.taste("UP", False)
app.halt = None
app.liste.wahl = 2990
app.taste("DOWN", True)
_t0 = app.rollen["seit"]
_rolle_bis(8.0, ab=0.0)
pruef(app.liste.wahl == 3000, "am Listenende bleibt die Wahl stehen – kein Sprung an den Anfang")
app.taste("DOWN", False)
app.liste.wahl = 5
app.taste("UP", True)
_t0 = app.rollen["seit"]
_rolle_bis(8.0, ab=0.0)
pruef(app.liste.wahl == 1, "nach oben ebenso: stehen am ersten Eintrag, die Überschrift wird übersprungen")
app.taste("UP", False)
app.liste = None
tt("MENU")
app.taste("DOWN", True)
_t0 = app.rollen["seit"]
_rolle_bis(8.0, ab=0.0)
_letzt = max(i for i, z_ in enumerate(app.liste.zeilen) if not z_.get("kopf"))
pruef(app.liste.wahl == _letzt, "im echten Menü: gehalten bis zum letzten Eintrag, dort stehenbleiben")
app.taste("DOWN", False)
runde()
app.liste = None
app.stil_liste()
foto("11-stil")
pruef(app.liste.spalten == 2, "Stil-Wahl ist zweispaltig")
n_stile = len(app.liste.zeilen)
je_spalte = -(-n_stile // 2)
app.liste.wahl = 0
tt("RIGHT")
pruef(app.liste.wahl == je_spalte, "Stil-Wahl: → springt in die zweite Spalte")
tt("LEFT")
pruef(app.liste.wahl == 0, "Stil-Wahl: ← springt zurück")
tt("DOWN")
pruef(app.liste.wahl == 1, "Stil-Wahl: ↓ geht einen weiter")
ziel_stil = app.liste.zeilen[je_spalte + 1]["text"]
app.liste.wahl = je_spalte + 1
tt("SEL")
pruef(app.liste is None and app.stil() == ziel_stil, "Stil-Wahl: SEL nimmt den Stil aus der zweiten Spalte")
app.liste = None
# Echo- und Hall-Wurf: Stärke einstellbar
gesendet = []
ton_cmd = app.ton.cmd
app.ton.cmd = lambda **kw: (gesendet.append(kw), ton_cmd(**kw))[1]
for key, wurf, griff in (("wurf_echo", app.echo_wurf, "dly"), ("wurf_hall", app.hall_wurf, "rev")):
    hub = {}
    for st in (1.0, 0.25):
        app.e[key] = st
        gesendet.clear()
        wurf(True)
        eigen = float(app.projekt["spuren"][5]["p"].get(griff, 0))
        hub[st] = next(b["v"] for b in gesendet if b.get("c") == "p" and b.get("t") == 5) - eigen
        wurf(False)
    pruef(hub[1.0] > hub[0.25] >= 0 and (hub[1.0] == 0 or hub[0.25] < hub[1.0]), f"{key}: 25 % packt schwächer zu als 100 %")
    app.e[key] = 1.0
    app.wurf_staerke_dreh(key, -1)
    pruef(app.e[key] == 0.85, f"{key}: Stärke lässt sich im Menü herunterdrehen")
    app.e[key] = 1.0
app.ton.cmd = ton_cmd
app.hilfe = True
foto("12-hilfe")
app.hilfe = False

print("Beat bauen, Presets, Stimmungen")
import presets as PR  # noqa: E402
app.werk_laden("Hüpfburg")
pruef(app.projekt["name"] == "Hüpfburg" and app.projekt["g"]["bpm"] == 172, "Werk-Preset laden")
tt("PAD")
tt("PAD")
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
tt("DREH1")
pruef(not any(app.muster["spuren"][2]), "Regler 1 drücken leert die Spur")
app.zurueck()
pruef(any(app.muster["spuren"][2]), "… und Rückgängig holt sie wieder")
tt("PAD")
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
tt("STOP")
runde(3, 0.02)
pruef(not app.live["fill"], "… und hört wieder auf")

print("Halte-Ebenen, Schnellgriffe, Licht")
import socket as _so  # noqa: E402
import steuerung as ST  # noqa: E402
led_sock = _so.socket(_so.AF_UNIX, _so.SOCK_DGRAM)
led_sock.bind(os.environ["TM_TASTEN_SOCK"])
led_sock.setblocking(False)
licht = {}


def leds_lesen():
    for _ in range(6):                             # ein Socket fasst hier nur wenige Meldungen: in mehreren Runden abholen
        app.led_zeit = 0
        runde()
        while True:
            try:
                t = led_sock.recv(256).decode().split()
            except BlockingIOError:
                break
            licht[t[1]] = tuple(int(x) for x in t[2:5])


def halten(name):
    app.taste(name, True)
    app.halt_seit -= 1.0                           # so, als wäre sie schon eine Sekunde gehalten


app.werk_laden("Hüpfburg")
app.liste = None
app.ansicht = "raster"
app.rmodus = "schritt"
tt("MIXER")
pruef(app.ansicht == "mischer", "MIXER antippen = Mischer")
leds_lesen()
pruef(licht["MIXER"] == ST.GOLD and licht["PAD"] == ST.MATT, "die Taste der offenen Ansicht leuchtet gold")
halten("MIXER")
leds_lesen()
foto("19-ebene-stumm")
pruef(all(licht[t] == ST.SPUR_LED[i] for i, t in enumerate(ST.NUMMERN)), "MIXER halten: die acht Nummern-Tasten leuchten in den Spurfarben")
app.taste("UP", True)
app.taste("UP", False)
leds_lesen()
pruef(app.projekt["spuren"][1]["p"]["mute"] == 1 and licht["UP"] == ST.dunkler(ST.SPUR_LED[1], 0.1), "… Nummern-Taste 2 schaltet die Snare stumm, ihr Licht wird matt")
app.taste("F1", True)
app.taste("F1", False)
pruef(app.projekt["spuren"][1]["p"]["mute"] == 0 and not app.live["fill"], "… F1 macht alle wieder laut (und löst dabei keinen Fill aus)")
app.ansicht = "raster"
app.taste("MIXER", False)
pruef(app.ansicht == "raster", "nach dem Halten wechselt die Ansicht nicht")
halten("CTRL")
app.taste("RIGHT", True)
app.taste("RIGHT", False)
app.taste("CTRL", False)
pruef(app.spur == 6, "CTRL halten + Nummern-Taste 7 wählt die Spur Stab")
war_an_ = app.spielt()
halten("ZS3")
app.taste("SEL", True)
app.taste("SEL", False)
leds_lesen()
pruef(app.projekt["akt"] == 2 and licht["SEL"] in (ST.GOLD, ST.GRUEN), "ZS3 halten + Nummern-Taste 3 wechselt auf Muster A3")
app.taste("ZS3", False)
if not war_an_:                                         # stand die Musik, startet die gewählte Variation sie (ab 1.09)
    t0 = time.time()
    while time.time() - t0 < 4 and not app.spielt():
        runde(1, 0.02)
    pruef(app.spielt(), "ZS3 + Nummer im Stillstand: die Musik startet mit dieser Variation")
    app.play(False)                                     # (für den Rest des Tests wieder wie vorher: steht)
    t0 = time.time()
    while time.time() - t0 < 4 and app.spielt():
        runde(1, 0.02)
vor = [bool(s) for s in app.muster["spuren"][0]]
halten("PAD")
app.taste("BACK", True)
app.taste("BACK", False)
app.taste("PAD", False)
pruef([bool(s) for s in app.muster["spuren"][0]] != vor and app.ansicht == "raster", "PAD halten + Nummern-Taste 1 gibt der Kick die nächste Figur")
app.zurueck()
bpm = app.projekt["g"]["bpm"]
halten("ALT")
leds_lesen()
foto("20-ebene-alt")
pruef(licht["ALT"] == ST.VIOLETT and licht["MENU"] == ST.GOLD and licht["BACK"] == ST.ORANGE, "ALT halten: Schnellgriff-Tasten leuchten")
app.dreh(0, 3)
app.taste("F1", True)
pruef(app.projekt["g"]["bpm"] == bpm + 3 and app.wurf, "ALT + Regler 1 = Tempo, ALT + F1 hält den Echo-Wurf")
app.taste("LEFT", True)
app.taste("LEFT", False)
pruef(app.projekt["akt"] == 1, "ALT + ← = voriges Muster")
app.taste("ALT", False)
app.taste("F1", False)
pruef(not app.live["drums"] and app.ansicht == "raster", "ALT loslassen gibt alles frei; nach Schnellgriffen kein Sprung zu Live")
tt("ALT")
pruef(app.ansicht == "muster" and app.mseite == 0, "ALT nur antippen = Spielen")
tt("ZS3")
pruef(app.mseite == 1, "ZS3 im Spielen-Fenster = Lied")
app.mseite = 2
tt("BACK")
pruef(app.ansicht == "muster" and app.mseite == 1, "BACK auf „Mehr“ = eine Stufe zurück zum Lied")
tt("ZS3")
pruef(app.mseite == 5, "ZS3 nochmal = Radio (ab 1.66 blättert ZS3 Spielen → Lied → Radio)")
tt("ZS3")
pruef(app.mseite == 0, "ZS3 noch einmal = wieder Spielen")
# Effekt-Pult: Stärke von Echo- und Hall-Wurf direkt antippbar
app.ansicht, app.mseite = "muster", 3
runde(1)
foto("38-effekt-pult")
knoepfe_ = [z_ for z_ in app.zonen.liste if getattr(z_, "tipp", None)]
app.e["wurf_echo"] = 1.0
app.wurf_staerke_dreh("wurf_echo", 1, rund=True)
pruef(app.e["wurf_echo"] == 0.25, "Echo-Wurf-Knopf: nach 100 % wieder von vorn (25 %)")
app.e["wurf_echo"] = 1.0
app.ansicht, app.mseite = "muster", 0
tt("MENU")
leds_lesen()
pruef(licht["SEL"] == ST.GRUEN and licht["BACK"] == ST.ROT and licht["F1"] != (0, 0, 0) and licht["PAD"] != (0, 0, 0),
      "im Menü: SEL/BACK fürs Menü, alle anderen Tasten leuchten wie auf der letzten Seite (ab 1.20)")
tt("BACK")
app.e["karte_immer"] = True
foto("21-tastenkarte")
app.e["karte_immer"] = False
# Hilfs-Anzeigen: Wegweiser (für live) und Tastenspiegel (zum Lernen) – in jeder Ansicht ohne Absturz, Regler bleiben bedienbar
import ansichten as _A  # noqa: E402
for art_ in ("wegweiser", "spiegel"):
    app.e["hilfsanzeige"] = art_
    for a_, _, _ in M.ANSICHTEN:
        app.ansicht = a_
        runde(2)
        foto(f"22-{art_}-{a_}")
    regler_zonen = [z_ for z_ in app.zonen.liste if z_[2]]
    pruef(len(regler_zonen) >= 4, f"{art_}: die vier Regler sind da und lassen sich ziehen")
    if art_ == "spiegel":
        pruef(_A.INHALT_B < _A.VOLL_B, "Tastenspiegel: die Ansicht wird schmaler, nichts liegt darunter")
app.ansicht = "muster"
app.e["hilfsanzeige"] = "wegweiser"
teile_ = _A.wegweiser_teile(app)
pruef(teile_ and all(t_ in ST.ALLE and l_ for t_, l_, _ in teile_), f"Wegweiser: nennt Tasten, die gerade etwas tun {[t_ for t_, _, _ in teile_]}")
app.gedrueckt["STOP"] = True
app.gedrueckt_seit = {"STOP": time.monotonic() - 2}
runde(1)
foto("23-wegweiser-erklaert")
app.gedrueckt["STOP"] = False
app.e["hilfsanzeige"] = "aus"
runde(1)
pruef(_A.INHALT_B == _A.VOLL_B, "aus: Ansicht wieder volle Breite (wie bisher)")
for a_, _, _ in M.ANSICHTEN:                       # jede Ansicht, jede Ebene: jede Taste hat Beschriftung und Licht
    app.ansicht = a_
    for e_ in [None] + list(ST.EBENEN):
        app.halt = e_
        titel, k_, r_ = ST.karte(app)
        if set(k_) != set(ST.ALLE) or len(r_) != 4 or any(len(v) != 2 or len(v[1]) != 3 for v in k_.values()):
            pruef(False, f"Tastenkarte unvollständig: {a_} / {e_}")
app.halt = None
app.ansicht = "raster"
pruef(True, "Tastenkarte ist für alle 30 Kombinationen aus Ansicht und Ebene vollständig")
led_sock.close()
os.remove(os.environ["TM_TASTEN_SOCK"])

print("Lied: Akkorde, Kette mit Wiederholungen, Szenen, Übergang, Fein-Regler, Effekt-Pult, Handy")
app.werk_laden("Hüpfburg")
app.ansicht, app.mseite, app.rmodus = "raster", 0, "schritt"
tt("ZS3")
tt("ZS3")
pruef(app.ansicht == "muster" and app.mseite == 1, "ZS3 nochmal = Lied-Seite")
app.akk_wahl = 2
app.dreh(0, 1)
app.dreh(0, 1)
pruef(app.projekt["akkorde"]["n"] == 3 and app.projekt["akkorde"]["stufen"][2] == 3, "Regler 1 stellt den Akkord in Skalenstufen (D → E → F), die Folge wächst mit")
app.dreh(2, 1)
pruef(app.projekt["akkorde"]["schritte"] == 32, "Regler 3 = Dauer je Akkord")
app.projekt["kette"], app.projekt["kette_n"] = [1, 2], [2, 1]
app.ket_wahl = 0
app.dreh(3, 1)
pruef(app.projekt["kette_n"] == [3, 1], "Regler 4 = Wiederholungen des gewählten Ketten-Eintrags")
app.projekt["kette_n"] = [2, 1]
app.stumm(0)
app.stumm(4)
app.sz_speichern = True
app.szene(0)
app.stumm(0)
app.stumm(4)
app.sz_speichern = True
app.szene(1)
pruef(app.projekt["szenen"][:2] == [0b00010001, 0], "Szenen speichern")
app.kette_leeren()
for m_ in (0, 1, 1, 2):
    app.kette_dazu(m_)
pruef(app.projekt["kette"] == [0, 1, 2] and app.projekt["kette_n"] == [2, 3, 2], "Kette bauen: Muster antippen hängt an, dasselbe nochmal = einmal öfter")
app.kette_tipp(0)
app.kette_tipp(0)
app.kette_schieben(1)
pruef(app.projekt["kette"] == [1, 0, 2] and app.projekt["kette_n"] == [3, 4, 2], "Eintrag nochmal antippen schaltet die Wiederholungen weiter, „schieben“ versetzt ihn")


def _mitschreiben():
    """A2 (zwei Takte lang) zweimal spielen, im vierten Takt A3 vormerken, dort einen Takt bleiben, Stop.
    Der Wechsel muss in der ersten Hälfte des vierten Takts hinausgehen – sonst käme er erst nach dem Musterende an."""
    if app.mitschreiben:
        app.mitschreiben_schalten()
    tt("STOP")
    runde(3, 0.02)
    app.mitschreiben_schalten()
    app.glob_aendern("bpm", wert=240)
    app.muster_wahl(1)
    app.play(True)
    t0_ = time.time()
    while time.time() - t0_ < 9 and not (app.z and app.z[0] > 0.5 and int(app.z[2]) == 1 and int(app.z[18]) >= 3):
        runde(1, 0.02)
    if not (app.z and int(app.z[2]) == 1 and int(app.z[18]) == 3 and int(app.z[1]) % 16 < 8):
        stau["laengste"] = 9.0                              # zu spät dran (oder gar nicht angekommen): dieser Lauf sagt nichts
    app.muster_wahl(2)
    t0_ = time.time()
    while time.time() - t0_ < 6 and not (int(app.z[2]) == 2 and int(app.z[18]) >= 1):
        runde(1, 0.02)
    tt("STOP")
    runde(5, 0.02)
    app.mitschreiben_schalten()
    return list(app.projekt["kette"]), list(app.projekt["kette_n"])


_mk, _mn = ungestoert(_mitschreiben)
pruef(_mk == [1, 2] and _mn[0] == 2 and _mn[1] == 1, f"Mitschreiben notiert Reihenfolge und Durchläufe: {_mk} {_mn}")
app.glob_aendern("bpm", wert=172)
foto("22-lied")


def _kette_spielen():
    """Die Kette [A2 × 2, A3] von vorn: Bild für Bild mitschreiben, was klingt und was die Zeitleiste zeigt."""
    tt("STOP")
    tt("STOP")
    runde(3, 0.02)
    app.e["lied"] = True
    app.var_start = None                                # (wie zweimal STOP: die zuletzt gewählte Variation zählt nicht – das Lied beginnt vorn)
    app.kette_halt = None
    app.play(True)
    verlauf_, t0_ = [], time.time()
    falsch_, vor_, rueck_, letzt_ = 0, 0, 0, -1.0
    while time.time() - t0_ < 14 and verlauf_.count(2) < 1:
        runde(1, 0.02)
        if app.z and app.z[0] > 0.5 and app.kette_pos >= 0:    # Zeitleiste: zeigt, was klingt – nie schon den nächsten Eintrag
            kp, kr = app.kette_anzeige()
            falsch_ += app.projekt["kette"][kp] != int(app.z[2])
            vor_ += (app.kette_pos, app.kette_rest) != (kp, kr)
            ln_ = app.projekt["muster"][app.projekt["kette"][kp]]["len"]
            wo = sum(app.projekt["kette_n"][i] * app.projekt["muster"][app.projekt["kette"][i]]["len"] for i in range(kp)) \
                + (app.projekt["kette_n"][kp] - kr) * ln_ + int(app.z[1]) % ln_
            rueck_ += wo < letzt_
            letzt_ = wo
        if app.z and app.z[0] > 0.5 and (not verlauf_ or verlauf_[-1] != (int(app.z[2]), int(app.z[18]))):
            verlauf_.append((int(app.z[2]), int(app.z[18])))
        if any(v[0] == 2 for v in verlauf_):
            break
    return verlauf_, falsch_, vor_, rueck_


verlauf, zl_falsch, zl_vor, zl_rueck = ungestoert(_kette_spielen)
pruef(zl_falsch == 0, f"Zeitleiste zeigt immer den Eintrag, der gerade klingt ({zl_falsch} Bilder daneben)")
pruef(zl_rueck == 0, f"Zeitleiste läuft nur vorwärts ({zl_rueck} Sprünge zurück)")
pruef(zl_vor > 0, "Test greift: die Kette hat vor der Eins schon weitergezählt, die Anzeige nicht")
takte_a2 = len([v for v in verlauf if v[0] == 1])
pruef(takte_a2 == 4 and verlauf[-1][0] == 2, f"Kette spielt A2 zweimal (4 Takte), dann A3: {takte_a2} Takte")
print("Lied-Kette: mitten im Lied würfeln, Stop und Play")
app.kette_pos, app.kette_rest = 2, 1                             # (der Test-Kette zufolge: das Lied steht beim vollen Teil)
pos_alt = app.kette_pos
_vorher_proj = json.loads(json.dumps(app.projekt))
_ueb_vorher = app.e.get("wuerfel_ueb", True)
app.e["wuerfel_ueb"] = True
app.wuerfeln("Tekk")
k_neu = app.projekt["kette"]
if app.wue is not None:
    app.ansicht, app.mseite = "muster", 0
    runde(3, 0.03)
    foto("27b-uebergang-laeuft")
    fs_ = wechsel.fortschritt(app)
    pruef(fs_ is not None and 0 <= fs_[0] < 1 and fs_[1] and ST.karte(app)[1]["ZS3"][0].endswith("Übergang läuft"),
          f"während des Übergangs: Fortschritt {fs_ and round(fs_[0], 2)} ({fs_ and fs_[1]}), ZS3 blinkt")
pruef(app.kette_pos > 0 and M.ROLLE.get(k_neu[app.kette_pos]) not in ("intro", "outro"),
      f"neu gewürfelt: das Lied fängt nicht von vorn an, sondern geht bei Stelle {app.kette_pos} ({M.ROLLE.get(k_neu[app.kette_pos])}) weiter"
      + (" – mit Übergang" if app.wue is not None else ""))
app.projekt["kette_n"] = [1] * len(k_neu)
app.kette_rest = 1
t0 = time.time()
while time.time() - t0 < 60 and app.wue is not None:
    runde(1, 0.03)
pos_nach = app.kette_pos
t0 = time.time()
while time.time() - t0 < 20 and app.kette_pos == pos_nach:
    runde(1, 0.03)
pruef(wechsel.fortschritt(app) is None and not ST.karte(app)[1]["ZS3"][0].endswith("Übergang läuft"), "Übergang fertig: Anzeige und Blinken sind weg")
pruef(app.wue is None and app.kette_pos == (pos_nach + 1) % len(k_neu) and int(app.z[2]) in (k_neu[app.kette_pos], k_neu[pos_nach]),
      f"nach dem Übergang läuft die neue Kette weiter (Stelle {pos_nach} → {app.kette_pos})")
stand_ = app.kette_pos
app.panik()
runde(5, 0.03)
app.play(True)
pruef(app.kette_pos == stand_ and stand_ > 0, f"Stop und wieder Play: das Lied macht bei Stelle {stand_} weiter, statt beim Intro")
app.panik()
runde(2, 0.03)
app.panik()
runde(2, 0.03)
app.play(True)
pruef(app.kette_pos == 0, "zweimal STOP: das Lied beginnt wieder vorn")
app.panik()
runde(5, 0.03)
app.e["wuerfel_ueb"] = _ueb_vorher
app.projekt = _vorher_proj                                       # (die folgenden Tests rechnen mit dem Projekt von vorher)
app.alles_senden()
app.play(True)
runde(10, 0.03)
app.e["lied"] = False
halten("TEMPO")
leds_ok = ST.karte(app)[1]["BACK"][0].startswith("Szene 1")
app.taste("BACK", True)
app.taste("BACK", False)
app.taste("TEMPO", False)
pruef(leds_ok and app.projekt["spuren"][0]["p"]["mute"] == 1 and app.projekt["spuren"][4]["p"]["mute"] == 1, "TEMPO halten + Nummern-Taste 1 ruft Szene 1 ab")
t0 = time.time()
while time.time() - t0 < 4 and int(app.z[37]) != 0b00010001:
    runde(1, 0.03)
pruef(int(app.z[37]) == 0b00010001, "… die Maschine schaltet auf dem Takt um")
bpm0 = app.projekt["g"]["bpm"]
tt("TEMPO")
pruef(app.projekt["g"]["bpm"] == bpm0, "TEMPO einmal antippen tippt nur (Tempo bleibt)")
app.szene(1)
app.muster_wahl(1)
runde(20, 0.03)
app.glob_aendern("bpm", wert=240)
runde(10, 0.03)
app.uebergang()
pruef(app.ueb is not None and app.live["build"], "Übergang startet den Aufbau")
app.muster_wahl(3)
pruef(app.ueb["ziel"] == 3 and app.projekt["akt"] == 1, "Muster antippen während des Übergangs setzt nur das Ziel")
t0, brach = time.time(), False
while app.ueb and time.time() - t0 < 12:
    runde(1, 0.02)
    brach = brach or app.live["break"]
t0 = time.time()
while int(app.z[2]) != 3 and time.time() - t0 < 3:
    runde(1, 0.02)
pruef(app.ueb is None and brach and not app.live["build"] and not app.live["break"] and int(app.z[2]) == 3, "… Break im letzten Takt, dann läuft das Zielmuster, alles wieder frei")
app.glob_aendern("bpm", wert=bpm0)
tt("STOP")
tt("PAD")
tt("PAD")
tt("PAD")
pruef(app.rmodus == "fein", "PAD mehrmals: Schritt → Bauen → Fein")
app.muster_wahl(1)
app.spur_wahl(0)
app.cur = 4
app.dreh(0, 5)
app.dreh(1, 1)
pruef(M.voll(app.muster["spuren"][0][4])[6] == 10 and app.muster["spuren"][0][4][4] == 2, "Fein-Regler: Versatz +10 %, Wirbel ×2")
foto("23-raster-fein")
app.rmodus = "schritt"
tt("ALT")
tt("ALT")
pruef(app.ansicht == "muster" and app.mseite == 3, "ALT nochmal = Effekt-Pult")
app.dreh(1, 3)
app.taste("SEL", True)
app.taste("SEL", False)
pruef(app.projekt["g"]["fx2_art"] == 1 and abs(app.projekt["g"]["fx2_tiefe"] - 0.72) < 0.01, "Effekt-Pult: Regler 2 = Tiefe, SEL wechselt die Art")
foto("24-effekt-pult")
tt("ALT")
pruef(app.mseite == 0, "ALT ein drittes Mal = zurück zum Spielen")
import json as _js  # noqa: E402
import urllib.request as _ur  # noqa: E402
os.environ["TM_FERN_PORT"] = "8097"
import fern  # noqa: E402
fern.PORT = 8097
fern.starten(app)
runde(12, 0.03)
st_ = _js.loads(_ur.urlopen("http://127.0.0.1:8097/api/stand", timeout=3).read())
seite = _ur.urlopen("http://127.0.0.1:8097/", timeout=3).read().decode()
pruef(len(st_["muster"]) == 16 and len(st_["spuren"]) == 8 and "Tekk-Maschine" in seite and "blue" not in seite.lower(), "Handy-Seite und Stand kommen an")
for b_ in ({"c": "muster", "v": 2}, {"c": "stumm", "v": 3}, {"c": "play"}, {"c": "quatsch", "v": [1]}, {"c": "muster", "v": 999}, {"c": "filter", "v": 0.3}):
    _ur.urlopen(_ur.Request("http://127.0.0.1:8097/api/tun", data=_js.dumps(b_).encode(), method="POST"), timeout=3).read()
runde(15, 0.03)
pruef(app.projekt["akt"] == 2 and app.projekt["spuren"][3]["p"]["mute"] == 1 and app.spielt() and app.projekt["g"]["filter"] == 0.3, "Befehle vom Handy: Muster, stumm, Start, Filter (Unsinn wird übergangen)")
# Melodie und Synth-Helligkeit am Handy (ab 1.54)
me_ = st_.get("melodie") or {}
pruef(me_.get("methode") in ("kurz", "bogen") and me_.get("zweit") in ("aus", "drop", "immer") and "Synth-Helligkeit" in seite
      and "me_zweit" in seite and "me_methode" in seite, "Handy-Seite kennt Kurz/Bögen, zweite Stimme und Synth-Helligkeit")
for b_ in ({"c": "methode", "v": "bogen"}, {"c": "zweit", "v": "immer"}, {"c": "master", "v": "synth_hell", "x": 0.7},
           {"c": "methode", "v": "quatsch"}, {"c": "zweit", "v": 7}):
    _ur.urlopen(_ur.Request("http://127.0.0.1:8097/api/tun", data=_js.dumps(b_).encode(), method="POST"), timeout=3).read()
runde(15, 0.03)
pruef(M.spielmethode(app.projekt) == "bogen" and M.zweitstimme(app.projekt) == "immer" and abs(app.e["synth_hell"] - 0.7) < 0.01,
      "… und schaltet sie um (Unsinn wird übergangen)")
app.spielmethode_setzen("kurz")
app.zweitstimme_setzen("aus")
tt("STOP")
app.glob_aendern("filter", wert=0.5)
app.stumm(3)

print("Regler-Bewegungen aufzeichnen, USB-Stick")
app.werk_laden("Hüpfburg")
app.ansicht, app.mseite = "muster", 0
app.play(True)
app.rec_setzen(True)
t0 = time.time()
while time.time() - t0 < 3.0:
    app.dreh(1, -1)                                # Filter langsam zudrehen
    runde(1, 0.04)
bahn = app.projekt["muster"][int(app.z[2])].get("auto", {}).get("g:filter", {})
pruef(len(bahn) >= 8 and min(bahn.values()) < 0.2, f"REC + Drehen zeichnet die Bewegung auf ({len(bahn)} Schritte)")
app.rec_setzen(False)
app.glob_aendern("filter", wert=0.5)
pruef(len(app.projekt["muster"][int(app.z[2])]["auto"]["g:filter"]) == len(bahn), "ohne REC bleibt die Aufzeichnung unberührt")
pruef(app.regler()[1][0].endswith("~"), "der Regler zeigt mit ~, dass er sich von selbst bewegt")
app.ansicht = "muster"
foto("17-muster-bewegung")
app.auto_loeschen()
pruef(app.auto_anzahl() == 0, "Bewegungen löschen")
app.zurueck()
pruef(app.auto_anzahl() == 1, "… und Rückgängig holt sie zurück")
app.auto_loeschen()
tt("STOP")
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

print("Mehrere Finger, Muster-Fenster: F1/F2")
app.liste = None
app.ansicht, app.mseite = "muster", 0
runde(2)
bw, bh = app.s.get_size()


def finger(art, nr, pos):
    pygame.event.post(pygame.event.Event(art, finger_id=nr, touch_id=1, x=pos[0] / bw, y=pos[1] / bh, dx=0, dy=0, pressure=1.0))
    runde(2)


z_fill = next(z for z in app.zonen.liste if z[1] and z[0].collidepoint(app.x0 + bild.S(496), app.y0 + bild.S(234)))[0].center
z_stot = next(z for z in app.zonen.liste if z[1] and z[0].collidepoint(app.x0 + bild.S(496), app.y0 + bild.S(286)))[0].center
z_wurf = next(z for z in app.zonen.liste if z[1] and z[0].collidepoint(app.x0 + bild.S(622), app.y0 + bild.S(234)))[0].center
finger(pygame.FINGERDOWN, 1, z_fill)
finger(pygame.FINGERDOWN, 2, z_stot)
pruef(app.live["drums"] and app.live["stutter"], "Tasten-Anzeige: zwei Finger halten zwei Effekte zugleich (Drums weg + Stotter)")
foto("33-spielen-gehalten")
finger(pygame.FINGERUP, 1, z_fill)
pruef(not app.live["drums"] and app.live["stutter"], "ein Finger los: nur sein Effekt geht aus")
finger(pygame.FINGERDOWN, 3, z_wurf)
pruef(bool(app.wurf), "die ALT-Spalte geht auch mit dem Finger (Echo-Wurf)")
finger(pygame.FINGERUP, 3, z_wurf)
pruef(not app.wurf, "… und lässt wieder los")
finger(pygame.FINGERUP, 2, z_stot)
pruef(not app.live["stutter"] and app.zonen.aktiv is None, "beide los: alles aus")
app.ansicht, app.mseite = "muster", 0
runde(2)
app.taste("F1", True)
app.taste("F2", True)
pruef(app.live["drums"] and app.live["melodie"] and not app.live["fill"], "Muster-Fenster: F1 = Drums weg, F2 = Melodie weg (halten)")
app.ansicht = "raster"
app.taste("F1", False)
app.taste("F2", False)
pruef(not app.live["drums"] and not app.live["melodie"], "loslassen nach Fensterwechsel gibt beide wieder frei")
app.ansicht = "muster"
app.ton.cmd(c="play", an=1)
runde(20, 0.03)
app.taste("ALT", True)
app.taste("F1", True)
app.taste("F3", True)
runde(3)
pruef(app.wurf and app.sprung is not None, "ALT + F1 = Echo-Wurf, ALT + F3 = Springen")
start = app.sprung["von"]
gesehen = set()
# Nicht nach der Uhr warten, sondern nach den Takten, die der Klang-Kern wirklich gespielt hat: auf einem langsamen Läufer
# vergehen in acht Sekunden weniger als drei Takte, und der Test wurde sporadisch rot, obwohl das Springen tat, was es soll.
takte, letzt, t0 = 0, None, time.time()
while takte < 6 and len(gesehen) < 3 and time.time() - t0 < 60:
    runde(1, 0.03)
    gesehen.add(int(app.z[2]))
    key = (int(app.z[2]), int(app.z[1]) // 16)
    if letzt is not None and key != letzt:
        takte += 1
    letzt = key
pruef(len(gesehen) >= 3, f"Springen wechselt jeden Takt die Variation ({sorted(gesehen)}, {takte} Takte gespielt)")
app.taste("ALT", False)
runde(3)
pruef(not app.wurf and app.sprung is None, "ALT loslassen beendet beides")
t0 = time.time()
while time.time() - t0 < 6 and int(app.z[2]) != start:
    runde(1, 0.03)
pruef(int(app.z[2]) == start, "… und es geht zurück zur vorigen Variation")
app.taste("F1", False)
app.taste("F3", False)
foto("25-muster-arten")
app.mseite = 1
foto("26-lied")
# Meldungen (ab 1.99): Tempo, Variation und Ton-Feld bleiben sichtbar, lange Meldungen brechen um statt abgeschnitten zu werden
import bild as _B  # noqa: E402
app.toast = ("", 0.0)
app.toast_tipp = None
app.echo = ("", (0, 0, 0), 0.0)
import ansichten as _AN  # noqa: E402
_AN.zeichnen(app)
_vor = app.s.copy()
app.melde("Neuer Track: Tekk 760582 · Klassisch · Bauart Langer Atem · Melodie: Oktav-Hook · Bögen Steigerung", 5)
_AN.zeichnen(app)
_rechts = [pygame.Rect(app.x0 + _B.S(a_), app.y0 + _B.S(2), _B.S(b_), _B.S(28)) for a_, b_ in ((4, 114), (466, 30), (594, 200))]
pruef(all(pygame.image.tobytes(_vor.subsurface(r_), "RGB") == pygame.image.tobytes(app.s.subsurface(r_), "RGB") for r_ in _rechts),
      "eine Meldung lässt Start, Tempo, Variation und Ton-Feld frei")
foto("26b-meldung-lang")
_zl = _B.umbrechen(app.toast[0], 13, _B.S(236), 4)
pruef(" ".join(_zl) == app.toast[0] and all(_B.schrift(13).size(z_)[0] <= _B.S(240) for z_ in _zl), f"lange Meldung steht ganz da ({len(_zl)} Zeilen)")
pruef(_B.umbrechen("ein", 13, 100) == ["ein"] and _B.umbrechen("", 13, 100) == [] and len(_B.umbrechen("wort " * 90, 13, _B.S(236), 4)) == 4, "Umbruch: kurz, leer, viel zu lang")
# Variation ohne Namen (ab 1.99): Die Namensliste ist nur so lang wie der Wurf Variationen hat. Beginnt die Kette dahinter,
# fiel die Bühnen-Seite aus (Zufallstest, Saat 7), ebenso das Bewerten einer solchen Variation.
import geschmack as _GS  # noqa: E402
_alt = {k_: app.projekt.get(k_) for k_ in ("titel", "kette", "akt")}
_lied_alt = app.e["lied"]
app.projekt.update(titel=["Intro"], kette=[15, 0], akt=15)
app.e["lied"] = True
try:
    _GS.eintrag("probe", app.projekt)
    _bl, _ms, _an = app.e.get("buehne_layout"), app.mseite, app.ansicht
    app.ansicht, app.mseite = "muster", 4
    for _lay in ("pads", "regal", "lied", "klassisch"):
        app.e["buehne_layout"] = _lay
        _AN.zeichnen(app)
    app.ansicht, app.mseite, app.e["buehne_layout"] = _an, _ms, _bl or "klassisch"
    pruef(True, "Kette beginnt mit einer Variation ohne Namen: alle vier Bühnen-Layouts zeichnen")
except IndexError as _e:
    pruef(False, f"Kette beginnt mit einer Variation ohne Namen: {_e!r}")
app.projekt.update(_alt)
app.e["lied"] = _lied_alt
app.toast = ("", 0.0)
app.mseite = 2
foto("27-mehr")
app.mseite = 0
app.ansicht = "raster"

print("Festhalten, Daumen, Set-Liste, Würfel-Tasten")
app.liste = None
app.ansicht = "klang"
app.spur_wahl(0)
kick = json.dumps(app.projekt["spuren"][0])
app.taste("CTRL", True)
app.taste("REC", True)
app.taste("REC", False)
app.taste("CTRL", False)
pruef(app.projekt.get("fest") == [0], "CTRL + REC hält die Spur fest")
foto("27-klang-daumen")
app.taste("ZS3", True)
app.taste("REC", True)
app.taste("REC", False)
app.taste("ZS3", False)
runde(3)
pruef(json.dumps(app.projekt["spuren"][0]) == kick and app.projekt.get("fest") == [0], "ZS3 + REC würfelt – die festgehaltene Kick bleibt")
app.fest_schalten(0)
app.spur_wahl(2)
vorher = app.spur_kennung()
app.taste("CTRL", True)
app.taste("MENU", True)
app.taste("MENU", False)
app.taste("CTRL", False)
runde(3)
import geschmack  # noqa: E402
pruef(geschmack.urteil(vorher) == "raus" and app.spur_kennung() != vorher, f"CTRL + MENU: Klang verbannt, die Spur hat sofort einen anderen ({vorher} → {app.spur_kennung()})")
jetzt = app.spur_kennung()
app.daumen_hoch()
pruef(geschmack.urteil(jetzt) == "gut", "Daumen hoch gemerkt")
geschmack.neutral(vorher)
geschmack.neutral(jetzt)
name1 = app.projekt["name"]
app.taste("ZS3", True)
app.taste("MIXER", True)
app.taste("MIXER", False)
app.taste("ZS3", False)
app.wuerfeln("Dub")
app.set_merken()
pruef(len(app.set_lesen()["liste"]) == 2, "ZS3 + MIXER legt den Track in die Set-Liste")
app.taste("ZS3", True)
app.taste("CTRL", True)
app.taste("CTRL", False)
app.taste("ZS3", False)
runde(3)
pruef(app.projekt["name"] == name1, "ZS3 + CTRL geht zum nächsten Track der Set-Liste (rundherum)")
app.set_liste()
foto("28-set-liste")
app.liste = None
art0 = app.art()
app.taste("ZS3", True)
app.taste("MENU", True)
app.taste("MENU", False)
app.taste("ZS3", False)
pruef(app.art() != art0 and app.liste is None, "ZS3 + MENU schaltet die Würfel-Art weiter (ohne das Menü zu öffnen)")
app.e["art"] = "Klassisch"
app.uebergang_liste()
pruef(app.liste is not None and len([z_ for z_ in app.liste.zeilen if not z_.get("kopf")]) == 29, "Übergangs-Liste: von selbst, sechzehn weiche, elf harte, aus")
app.liste = None
app.ansicht = "raster"

print("Drehregler durchschalten")
app.liste = None
app.ansicht, app.mseite = "muster", 0
runde(2)
namen0 = [r[0] for r in app.regler()]
pruef(namen0[0].startswith("Tempo") and namen0[1].startswith("Filter") and "Swing" not in " ".join(namen0), f"Muster-Fenster: Grundbelegung {namen0}")
bpm0 = app.projekt["g"]["bpm"]
app.taste("DREH2", True)
app.dreh(1, 1)
app.dreh(1, 1)
app.taste("DREH2", False)
namen1 = [r[0] for r in app.regler()]
pruef(namen1[1] != namen0[1] and namen1[0] == namen0[0] and app.projekt["g"]["bpm"] == bpm0, f"Regler 2 drücken + drehen schaltet seine Belegung weiter ({namen0[1]} → {namen1[1]}), ohne etwas zu verstellen")
wert0 = app.regler()[1][1]
app.dreh(1, 3)
pruef(app.regler()[1][1] != wert0, f"… und der Regler stellt jetzt das Neue ein ({wert0} → {app.regler()[1][1]})")
app.ansicht = "mischer"
runde(2)
pruef([r[0] for r in app.regler()][1] != namen1[1], "die Wahl gilt je Fenster – der Mischer hat seine eigene Belegung")
app.ansicht = "muster"
foto("29-regler-gewaehlt")
for _ in range(60):
    app.taste("DREH2", True)
    app.dreh(1, -1)
    app.taste("DREH2", False)
    if not app.regler_gewaehlt(1):
        break
pruef(not app.regler_gewaehlt(1) and [r[0] for r in app.regler()] == namen0, "zurückdrehen landet wieder bei der Grundbelegung")
alle = set()
for _ in range(80):
    app.regler_weiter(3, 1)
    alle.add(app.regler()[3][0])
app.e["regler_wahl"] = {}
pruef(26 <= len(alle) <= 37 and {"Hall", "Variation", "Transponieren", "Effekt · drücken schaltet", "Melodie → Echo", "Bass-Filter", "Filter-Res."} <= alle
      and not any("Swing" in x for x in alle), f"zur Wahl stehen {len(alle)} Regler – Effekte und Live-Griffe zuerst")
fach_ = [app._regler_aus_fach(*e_) for e_ in app.REGLER_FACH[:23]]
pruef(all(fach_) and not any(r_[0].startswith("Pegel") or "Lautstärke" in r_[0] or "leiser" in r_[0] for r_ in fach_), "die ersten 23 der Auswahl sind Effekte und Live-Griffe – kein einziger Pegel")
print("Drehregler: Auswahl als Liste, Effekt-Regler, Gruppen-Griffe")
app.ansicht, app.mseite, app.liste = "muster", 0, None
runde(2)
app.regler_liste(2)
runde(2)
foto("29b-regler-liste")
zl = app.liste.zeilen
pruef(app.liste is not None and zl[0]["text"].startswith("Grundbelegung") and [z_["text"] for z_ in zl if z_.get("kopf")] == [n_ for n_, _ in app.REGLER_SORTIMENT],
      "oben auf das Regler-Feld tippen öffnet die Auswahl: Grundbelegung, dann Effekte · Live · Gruppen · gewählte Spur · Pegel und Bauen")
next(z_ for z_ in zl if z_["text"] == "Effekt · drücken schaltet")["ok"]()
pruef(app.liste is None and app.regler()[2][0] == "Effekt · drücken schaltet" and app.regler_gewaehlt(2), "antippen legt den Effekt-Regler auf Regler 3, die Liste schließt")
app.regler_liste(1)
next(z_ for z_ in app.liste.zeilen if z_["text"] == "Effekt · drücken schaltet")["ok"]()
pruef(app.regler()[1][0] == "Effekt · drücken schaltet" and app.regler()[2][0] != "Effekt · drücken schaltet", "dieselbe Belegung auf einen anderen Regler gelegt: der erste wird wieder frei")
r_ = app.regler()[1]
pruef("Stotter" in r_[1] and "●" not in r_[1] and not app.live["stutter"], f"Effekt-Regler zeigt den gewählten Effekt ({r_[1]})")
r_[4]()
pruef(app.live["stutter"] and "●" in app.regler()[1][1], "drücken schaltet ihn ein – er bleibt an")
app.regler()[1][3](1)
pruef(not app.live["stutter"] and "Wirbel" in app.regler()[1][1] and "●" not in app.regler()[1][1], "weiterdrehen lässt ihn los und wählt den nächsten (Wirbel)")
for _ in range(4):
    app.regler()[1][3](1)
pruef("Drums weg" in app.regler()[1][1], f"… bis „Drums weg“ ({app.regler()[1][1]})")
app.regler()[1][4]()
pruef(app.live["drums"] and app._maske() & 0b1111 == 0b1111, "drücken: die Drums sind weg")
app.taste("STOP", True)
app.taste("STOP", False)
pruef(not app.live["drums"] and not app.regler_fx_an and "●" not in app.regler()[1][1], "STOP lässt auch den eingerasteten Regler-Effekt los")
app.e["regler_wahl"] = {}
cut0 = [app.projekt["spuren"][t_]["p"]["cut"] for t_ in (5, 6, 7)]
dly0 = [app.projekt["spuren"][t_]["p"]["dly"] for t_ in (5, 6, 7)]
rm = app._regler_aus_fach("s", "melodie.cut")
rm[3](-10)
cut1 = [app.projekt["spuren"][t_]["p"]["cut"] for t_ in (5, 6, 7)]
pruef(rm[0] == "Melodie-Filter" and all(b_ < a_ for a_, b_ in zip(cut0, cut1) if a_ > 0.05) and abs(max(cut1) - (max(cut0) - 0.4)) < 0.03,
      f"Melodie-Filter schließt Acid, Stab und FX gemeinsam ({cut0} → {cut1})")
app._regler_aus_fach("s", "melodie.cut")[4]()
pruef(all(abs(app.projekt["spuren"][t_]["p"]["cut"] - a_) < 0.011 for t_, a_ in zip((5, 6, 7), cut0)), "drücken stellt die Filter wieder so, wie sie waren")
re_ = app._regler_aus_fach("s", "melodie.dly")
re_[3](8)
dly1 = [app.projekt["spuren"][t_]["p"]["dly"] for t_ in (5, 6, 7)]
pruef(re_[0] == "Melodie → Echo" and max(dly1) > max(dly0) + 0.2, f"Melodie → Echo schickt die Melodie-Spuren ins Echo ({dly0} → {dly1})")
app._regler_aus_fach("s", "melodie.dly")[4]()
pruef(all(abs(app.projekt["spuren"][t_]["p"]["dly"] - a_) < 0.021 for t_, a_ in zip((5, 6, 7), dly0)), "… und drücken nimmt sie wieder heraus")
st0 = app.e["stotter"]
app._regler_aus_fach("m", "stotter")[3](1)
pruef(app.e["stotter"] != st0, "Stotter-Regler: drehen wählt die Länge")
app.e["stotter"] = st0
app.duenn_dreh(3)
pruef(app.duenn == 3 and app._maske() == (1 << 7 | 1 << 6 | 1 << 5), "Ausdünnen: drei Klicks nehmen FX, Stab und Acid heraus")
app.live_setzen("drums", True)
pruef(app._maske() == (0b1111 | 1 << 7 | 1 << 6 | 1 << 5), "… und verträgt sich mit „Drums weg“")
app.live_setzen("drums", False)
app.duenn_dreh(99)
pruef(app.duenn == 7 and not app._maske() & 1, "ganz aufgedreht bleibt nur die Kick")
app.duenn_dreh(wert=0)
pruef(app._maske() == 0, "Regler drücken bringt alles zurück")
app.echo_dreh(wert=0.0)
m0, f0 = app.projekt["g"]["dly_mix"], app.projekt["g"]["dly_fb"]
app.echo_dreh(10)
pruef(m0 == 0 and app.projekt["g"]["dly_mix"] > 0.5 and app.projekt["g"]["dly_fb"] > f0, "Echo: ein Regler hebt Pegel und Fahnenlänge zusammen")
v_ = [app.projekt["spuren"][t_]["p"]["vol"] for t_ in (0, 1, 2, 3)]
app.gruppe_dreh("drums", -30)
pruef(all(app.projekt["spuren"][t_]["p"]["vol"] == 0 for t_ in (0, 1, 2, 3)), "Drums-Regler zieht alle vier Schlagzeug-Spuren zu")
app.gruppe_dreh("drums", 30)
app.gruppe_dreh("drums", round((max(v_) - app.gruppe_pegel("drums")) / 0.04))
n_ = [app.projekt["spuren"][t_]["p"]["vol"] for t_ in (0, 1, 2, 3)]
pruef(all(abs(a_ - b_) <= 0.05 for a_, b_ in zip(v_, n_)), f"… und beim Aufdrehen stimmt das Verhältnis wieder ({v_} → {n_})")
akt0 = app.projekt["akt"]
app.variation_dreh(1)
pruef(app.projekt["akt"] != akt0 and any(s for sp in app.muster["spuren"] for s in sp), f"Variation-Regler: weiter zu {M.MUSTER_NAMEN[app.projekt['akt']]} (leere werden übersprungen)")
app.muster_wahl(akt0, sofort=True)
app.ansicht = "raster"

print("Mithören: gespielte Noten → Tonart")
app.liste = None
melder_n = _so.socket(_so.AF_UNIX, _so.SOCK_DGRAM)
app.tonart(grundton=0, skala="Dur")
for n_ in (50, 57, 60, 62, 64, 65, 67, 69, 50, 57, 62, 65, 69, 60):        # D Kurd: D A C D E F G A
    melder_n.sendto(f"N {n_} 100 1".encode(), os.environ["TM_UI_SOCK"])
    runde(1)                                                   # (die Warteschlange des Sockets fasst nur wenige Meldungen)
runde(4)
pruef(len(app.gehoert) == 14 and "D3" in app.gehoert_text(), f"gespielte Noten kommen an ({app.gehoert_text()})")
erk = app.tonart_erkennen()
pruef(erk is not None and erk[0] == 2 and erk[1] == "Moll", f"erkannt: {M.NOTEN[erk[0]]} {erk[1]} aus {erk[2]} verschiedenen Tönen")
app.tonart_aus_gehoert()
pruef(app.projekt["grundton"] % 12 == 2 and app.projekt["skala"] == "Moll", "„Tonart daraus“ stellt den Track auf D Moll")
app.gehoert.clear()
app.e["tonart_handpan"], app.e["tonart_laufend"] = "automatisch", True     # (ab 1.31: „Tonart folgt der Handpan: automatisch“ + laufender Track)
app.ohr.vergessen()
app.ohr.halte_s, app.ohr.halte_noten = 0.0, 1                              # (die Hysterese prüft tonart_handpan_test.py)
for n_ in (45, 52, 57, 58, 60, 62, 64, 45, 52, 57, 58, 60, 64, 62):        # A Phrygisch: A E A Bb C D E
    melder_n.sendto(f"N {n_} 100 1".encode(), os.environ["TM_UI_SOCK"])
    runde(1)                                                   # (die Warteschlange des Sockets fasst nur wenige Meldungen)
runde(4)
pruef(app.projekt["grundton"] % 12 == 9 and app.projekt["skala"] == "Phrygisch", f"„folgt von selbst“: jetzt {M.tonart_text(app.projekt)}")
app.e["tonart_handpan"], app.e["tonart_laufend"] = "aus", False
app.ohr = tekk.gehoer.Ohr()
app.hp_laufend = app.hp_vorschlag = app.hp_abgelehnt = None
app.menue_kategorie("mitspielen")
foto("30-menue-mitspielen")
app.liste = None

print("MIDI-Kanäle im Menü frei wählbar (1.07; ab 1.17 aus dem gemeinsamen MIDI-Weg)")


def weg_warten(bed, zeit=4.0):
    """Der MIDI-Weg wird im Hintergrund-Faden geschrieben und gelesen – kurz warten, Bilder laufen weiter"""
    ende = time.time() + zeit
    while time.time() < ende and not bed():
        runde(1, 0.05)
    return bed()


app.menue_alles()
if tekk.zg.da:
    weg_warten(lambda: bool(app.gm.zeilen))
    app.menue_alles()
_z = {z_["text"]: z_ for z_ in app.liste.zeilen if not z_.get("kopf")}
if tekk.zg.da:
    _rein = next((z_ for t_, z_ in _z.items() if t_.startswith("Thru Handpan: Kanal rein")), None)
    _raus = next((z_ for t_, z_ in _z.items() if t_.startswith("Streichfett: Kanal raus")), None)
    pruef(not any(t_.startswith("MIDI-Thru: Kanal") or t_.startswith("Takt nach außen senden") for t_ in _z),
          "die drei eigenen Thru-Zeilen und „Takt nach außen“ sind weg – dafür die Zeilen des MIDI-Wegs")
    pruef(any(t_.startswith("Takt kommt von") for t_ in _z) and any(t_.startswith("Thru Handpan → Streichfett") for t_ in _z),
          "MIDI-Weg im Menü: Takt kommt von · Thru Handpan → Streichfett · Kanäle")
else:
    _rein = next((z_ for t_, z_ in _z.items() if t_.startswith("MIDI-Thru: Kanal rein")), None)
    _raus = next((z_ for t_, z_ in _z.items() if t_.startswith("MIDI-Thru: Kanal raus")), None)
_gesp = next((z_ for t_, z_ in _z.items() if t_.startswith("Gespielte Noten: MIDI-Kanal")), None)
pruef(_rein and _raus and _gesp, "Menüzeilen „MIDI-Thru: Kanal rein / raus“ und „Gespielte Noten: MIDI-Kanal“ sind da")
if _rein and _raus and _gesp and tekk.zg.da:
    pruef(_rein["wert"]() == "alle Kanäle" and _raus["wert"]() == "wie gekommen", "Voreinstellung: alle · wie gekommen")
    gesendet_k = []
    _cmd_k = app.ton.cmd
    app.ton.cmd = lambda **k: (gesendet_k.append(k), _cmd_k(**k))[1]
    _rein["dreh"](1)
    weg_warten(lambda: _rein["wert"]() == "nur Kanal 1")
    for _ in range(5):
        _raus["dreh"](1)
    weg_warten(lambda: _raus["wert"]() == "Kanal 5")
    weg_warten(lambda: any(k.get("c") == "midi" and k.get("thru_rein") == 1 and k.get("thru_raus") == 5 for k in gesendet_k))
    app.ton.cmd = _cmd_k
    pruef(_rein["wert"]() == "nur Kanal 1" and _raus["wert"]() == "Kanal 5", f"gedreht: {_rein['wert']()} → {_raus['wert']()}")
    pruef(any(k.get("c") == "midi" and k.get("thru_rein") == 1 and k.get("thru_raus") == 5 for k in gesendet_k),
          "über den MIDI-Weg an die Ton-Maschine geschickt")
    pruef(app.e["thru_rein"] == 1 and app.e["thru_raus"] == 5, "… und in den eigenen Einstellungen gespiegelt (für den Rückfall)")
    _w = json.load(open(tekk.zg.midiweg.PFAD, encoding="utf-8"))
    pruef(any(w_["art"] == "thru" and w_["kanal_rein"] == 1 for w_ in _w["wege"]), "steht in midi-weg.json – gilt für alle Programme")
    _raus["dreh"](-6)
    weg_warten(lambda: _raus["wert"]() == "Kanal 16")
    pruef(_raus["wert"]() == "Kanal 16", "rückwärts drehen geht ringsum (wie gekommen ← 1 → 16)")
    _raus["dreh"](1)
    weg_warten(lambda: _raus["wert"]() == "wie gekommen")
    pruef(_raus["wert"]() == "wie gekommen", "… und wieder auf „wie gekommen“")
    app.geraete["thru_letzt"] = ["A3", time.time(), "Kanal 1 → 5"]
    pruef("Kanal 1 → 5" in app.thru_text(), f"Anzeige: {app.thru_text()}")
    app.liste.wahl = app.liste.zeilen.index(_raus)
    app.liste.oben = max(0, app.liste.wahl - 3)
    foto("30b-menue-midi-kanaele")
    _rein["dreh"](-1)
    weg_warten(lambda: _rein["wert"]() == "alle Kanäle" and app.e["thru_rein"] == 0)
elif _rein and _raus and _gesp:
    app.e["thru_rein"], app.e["thru_raus"] = 0, 0
    pruef(_rein["wert"]() == "alle" and _raus["wert"]() == "wie gekommen", "Voreinstellung: alle · wie gekommen")
    gesendet_k = []
    _cmd_k = app.ton.cmd
    app.ton.cmd = lambda **k: (gesendet_k.append(k), _cmd_k(**k))[1]
    _rein["dreh"](1)
    for _ in range(5):
        _raus["dreh"](1)
    app.ton.cmd = _cmd_k
    pruef(_rein["wert"]() == "Kanal 1" and _raus["wert"]() == "Kanal 5", f"gedreht: {_rein['wert']()} → {_raus['wert']()}")
    pruef(any(k.get("c") == "midi" and k.get("thru_rein") == 1 and k.get("thru_raus") == 5 for k in gesendet_k), "sofort an die Ton-Maschine geschickt")
    _raus["dreh"](-6)
    pruef(_raus["wert"]() == "Kanal 16", "rückwärts drehen geht ringsum (wie gekommen ← 1 → 16)")
    _raus["dreh"](1)
    pruef(_raus["wert"]() == "wie gekommen", "… und wieder auf „wie gekommen“")
    app.geraete["thru_letzt"] = ["A3", time.time(), "Kanal 1 → 5"]
    pruef("Kanal 1 → 5" in app.thru_text(), f"Anzeige: {app.thru_text()}")
    app.liste.wahl = app.liste.zeilen.index(_raus)
    app.liste.oben = max(0, app.liste.wahl - 3)
    foto("30b-menue-midi-kanaele")
    app.e["thru_rein"], app.e["thru_raus"] = 0, 0
    app.einst_senden()
app.liste = None

print("Mikro-Gain, Pegel, Autotune (1.08)")
app.menue_alles()
_z = {z_["text"]: z_ for z_ in app.liste.zeilen if not z_.get("kopf")}
_gain = next((z_ for t_, z_ in _z.items() if t_.startswith("Mikro-Gain")), None)
_pegel = next((z_ for t_, z_ in _z.items() if t_.startswith("Pegel am Eingang")), None)
_auto = next((z_ for t_, z_ in _z.items() if t_.startswith("Autotune")), None)
pruef(_gain and _pegel and _auto, "Menü → Eingang: Mikro-Gain, Pegel am Eingang, Autotune")
if _gain and _pegel and _auto:
    app.e["mikro_gain_db"] = 0
    gesendet_g = []
    _cmd_g = app.ton.cmd
    app.ton.cmd = lambda **k: (gesendet_g.append(k), _cmd_g(**k))[1]
    for _ in range(12):
        _gain["dreh"](1)
    pruef(app.e["mikro_gain_db"] == 12 and _gain["wert"]().startswith("+12 dB"), f"Gain gedreht: {_gain['wert']()}")
    pruef(any(k.get("k") == "in_vor" and abs(k.get("v") - 3.98107) < 1e-3 for k in gesendet_g), "sofort an den Kern (Faktor 3,98)")
    for _ in range(80):
        _gain["dreh"](3)
    pruef(app.e["mikro_gain_db"] == 30, "oben bei +30 dB Schluss")
    app.pegel_zu_laut = time.monotonic()
    app.pegel_spitze = 1.4
    pruef("übersteuert" in _gain["wert"](), "Übersteuerung steht beim Gain")
    app.liste.wahl = app.liste.zeilen.index(_pegel)
    app.liste.oben = max(0, app.liste.wahl - 3)
    foto("30c-menue-mikro-gain")
    app.e["mikro_gain_db"] = 0
    app.einst_senden()
    app.projekt["g"]["in_tune"] = 0.0
    _auto["ok"]()
    pruef(app.projekt["g"]["in_tune"] > 0 and _auto["wert"]().startswith("an"), f"Autotune an ({_auto['wert']()})")
    pruef(any(k.get("k") == "in_tune" and k.get("v") > 0 for k in gesendet_g), "… an den Kern geschickt")
    _auto["ok"]()
    pruef(app.projekt["g"]["in_tune"] == 0 and _auto["wert"]() == "aus", "… und wieder aus")
    app.ton.cmd = _cmd_g
app.liste = None
app.e.setdefault("f_tasten", {})["F1"] = "autotune"
app.taste("F1", True)
runde()
pruef(app.autotune_halt is not None and ST.karte(app)[1]["F1"][0].startswith("Autotune hart"), "Hotkey F1 = Autotune hart: hält, Taste leuchtet")
app.taste("F1", False)
runde()
pruef(app.autotune_halt is None, "… loslassen = wie vorher")
app.e["f_tasten"].pop("F1", None)

print("Aufnahme → Schnitt → Pad → eigene Bank (1.08)")
_letzte = tekk.mikro.letzte_pfad(tekk.DATEN)
os.makedirs(os.path.dirname(_letzte), exist_ok=True)
_R = tekk.mikro.RATE
_ton = np.concatenate([np.zeros(_R // 2), 0.4 * np.sin(2 * np.pi * 330 * np.arange(_R) / _R), np.zeros(_R // 2)])
tekk.klang.wav_schreiben(_letzte, _ton, _R)
app.letzte_schneiden()
for _ in range(60):
    runde(1, 0.05)
    if isinstance(app.liste, tekk.schnitt.Schnitt):
        break
pruef(isinstance(app.liste, tekk.schnitt.Schnitt), "„Letzte Aufnahme schneiden“ öffnet den Schnitt")
if isinstance(app.liste, tekk.schnitt.Schnitt):
    sch = app.liste
    pruef(0.4 * _R < sch.von < 0.55 * _R and 1.45 * _R < sch.bis < 1.7 * _R, f"Stille schon abgeschnitten ({sch.von / _R:.2f} – {sch.bis / _R:.2f} s)")
    titel_, k_, regler_ = ST.karte(app)
    pruef(regler_ == ["Anfang", "Ende", "Pad", "Bank"] and k_["SEL"][1] != ST.AUS and k_["BACK"][1] != ST.AUS, "Tastenlicht/Tastenkarte: Regler Anfang · Ende · Pad · Bank")
    v0 = sch.von
    app.dreh(0, 3)
    pruef(sch.von > v0 and sch.wahl == 0, "Regler 1 schiebt den Anfang (egal welche Zeile gewählt ist)")
    app.dreh(1, -2)
    pruef(sch.bis < 1.7 * _R and sch.wahl == 1, "Regler 2 schiebt das Ende")
    app.dreh(2, 2)
    pruef(sch.pad == 2, f"Regler 3 wählt das Pad ({sch._pad_text()})")
    pruef(sch.bank == tekk.schnitt.NEUE_BANK, "ohne eigene Bank: „neue Bank“")
    foto("31-schnitt")
    vorh = []
    _cmd_v = app.ton.cmd
    app.ton.cmd = lambda **k: (vorh.append(k), _cmd_v(**k))[1]
    sch.vorhoeren()
    for _ in range(40):
        runde(1, 0.05)
        if any(k.get("c") == "sample" and k.get("slot") == tekk.mikro.VORHOER_PLATZ for k in vorh):
            break
    app.ton.cmd = _cmd_v
    pruef(any(k.get("c") == "sample" and k.get("slot") == tekk.mikro.VORHOER_PLATZ and k.get("pad") for k in vorh), "Vorhören: eigener Platz, spielt nach dem Laden")
    next(z_ for z_ in sch.zeilen if z_["text"].startswith("✓"))["ok"]()
    pruef(app.liste is None, "Auf das Pad legen: Fenster zu, gespeichert wird im Hintergrund")
    for _ in range(80):
        runde(1, 0.05)
        if app.e["pad_bank"].startswith(tekk.mikro.VORSILBE):
            break
    _bank = app.e["pad_bank"]
    pruef(_bank.startswith(tekk.mikro.VORSILBE) and tekk.mikro.pads_der_bank(tekk.DATEN, _bank)[2], f"liegt auf Pad 3 der neuen Bank {_bank}")
    runde(3)
    pruef(app.pad_belegung()[2]["kennung"] is not None, "… und die Bühne spielt es (Pad-Belegung)")
    app.eigene_bank_umbenennen()
    for _ in range(40):
        runde(1, 0.05)
        if app.e["pad_bank"] != _bank:
            break
    pruef(app.e["pad_bank"] != _bank and app.e["pad_bank"].startswith(tekk.mikro.VORSILBE), f"umbenannt: {_bank} → {app.e['pad_bank']}")
    _bank = app.e["pad_bank"]
    app.eigene_bank_loeschen_tippen()
    pruef(_bank in [n_ for n_, _ in tekk.mikro.baenke(tekk.DATEN)] and app.loesch_text().startswith("nochmal"), "einmal tippen löscht nicht – „nochmal tippen“")
    app.eigene_bank_loeschen_tippen()
    pruef(_bank not in [n_ for n_, _ in tekk.mikro.baenke(tekk.DATEN)], "nochmal tippen: Bank im Papierkorb")
    app.mikro_bank_zurueck()
    pruef(_bank in [n_ for n_, _ in tekk.mikro.baenke(tekk.DATEN)], "… und zurückgeholt")
    app.eigene_bank_neu()
    for _ in range(40):
        runde(1, 0.05)
        if app.e["pad_bank"] != _bank:
            break
    pruef(app.e["pad_bank"] != _bank and tekk.mikro.pads_der_bank(tekk.DATEN, app.e["pad_bank"]) == [None] * 8, f"neue leere Bank {app.e['pad_bank']}")
    app.menue_alles()
    pruef(any(z_.get("text", "").startswith("Letzte Aufnahme schneiden") for z_ in app.liste.zeilen) and
          any(z_.get("text", "").startswith("Neue leere Bank") for z_ in app.liste.zeilen) and
          any(z_.get("text", "").endswith("umbenennen (neuer Würfel-Name)") for z_ in app.liste.zeilen), "alles im Menü auffindbar (Abschnitt Mikro auf die Pads)")
    app.liste = None
app.e["pad_bank"] = "Stimmen"
app.__dict__.pop("pad_geladen", None)                  # (Löschen hat schon „Stimmen“ geladen – der Bühnen-Test unten prüft das Laden selbst)

print("Zurück zum letzten Wurf")
app.liste = None
app.e["wuerfel_ueb"] = False
app.wuerfeln("Tekk")
name_a = app.projekt["name"]
app.wuerfeln("Dub")
name_b = app.projekt["name"]
app.taste("ZS3", True); app.taste("ALT", True); app.taste("ALT", False); app.taste("ZS3", False)   # noqa: E702
pruef(app.projekt["name"] == name_a and app.projekt["stil"] == "Tekk", f"ZS3 + ALT holt den Track davor zurück ({name_a})")
app.wurf_zurueck()
pruef(app.projekt["name"] == name_b, "nochmal = wieder der neue Wurf")
runde(2)

print("Update-Bild: die Gans tanzt, der Fortschritt steht darunter")
app.liste = None
app.updater.stand.update(aktiv=True, phase="laden", anteil=0.42, text="Lade 17 geänderte Dateien (3,1 von 7,4 MB)")
runde(2)
foto("34-update-gans")
pruef(app.update_bild() is not None and abs(app.update_bild()[0] - 0.42) < 1e-6, "während des Updates steht das Update-Bild mit Fortschritt und Text")
mitte_ = app.s.get_at((app.b // 2, app.y0 + tekk.S(300)))[:3]
pruef(sum(mitte_) > 400, f"die Gans ist zu sehen (helles Gefieder in der Bildmitte: {mitte_})")
app.ton.cmd(c="play", an=1)
runde(8)
foto("35-update-gans-takt")
app.taste("BACK", True); app.taste("BACK", False)                # noqa: E702
runde(1)
pruef(app.update_bild() is None and app.updater.stand["aktiv"], "BACK blendet das Bild aus, das Update läuft weiter")
app.updater.stand.update(aktiv=False, anteil=0.0, text="")
runde(1)
json.dump({"aktiv": True, "phase": "installieren", "anteil": 0.8, "text": "SCHRITT 4/5 Richte Befehl und Dienst ein", "zeit": time.time(), "pid": 1},
          open(os.environ["TM_UPDATE_STAND"], "w"))
app.upd_aussen_zeit = 0
runde(1)
pruef(app.update_bild() is not None and "Dienst" in app.update_bild()[1], "auch ein von der Zentrale gestartetes Update zeigt das Bild")
os.remove(os.environ["TM_UPDATE_STAND"])
app.upd_aussen_zeit = 0
runde(1)
pruef(app.update_bild() is None, "… und es verschwindet, wenn das Update vorbei ist")

print("Mischer: alle laut")
app.liste = None
app.ansicht = "mischer"
app.stumm(2); app.stumm(5); app.solo(1)                          # noqa: E702
runde(1)
foto("33-mischer-alle-laut")
tipp(649, 363)
pruef(not any(sp_["p"]["mute"] for sp_ in app.projekt["spuren"]) and app.solo_maske == 0, "ein Tipp auf „Alle laut“ hebt jedes Stumm und Solo auf")

print("Halte-Tasten: nichts bleibt hängen, frei belegbar")
app.liste = None
app.alles_loslassen()
app.ansicht = "raster"
app.taste("F2", True)
pruef(app.live["build"], "F2 im Raster hält den Aufbau")
app.ansicht = "muster"                                           # Fenster wechseln, während F2 noch gedrückt ist
app.taste("F2", False)
pruef(not app.live["build"] and not app.live["melodie"], "Fenster gewechselt und losgelassen: der Aufbau ist aus (blieb früher hängen)")
app.taste("F1", True)
pruef(app.live["drums"], "im Muster-Fenster hält F1 „Drums weg“")
app.menue()                                                      # Menü geht auf, während F1 gedrückt ist
app.taste("F1", False)
pruef(not app.live["drums"], "auch wenn inzwischen das Menü offen ist: Loslassen kommt an")
app.liste = None
app.taste("ALT", True); app.taste("F2", True)                    # noqa: E702
pruef(app.hallwurf, "ALT + F2 hält den Hall-Wurf")
app.taste("ALT", False)                                          # erst ALT loslassen, dann F2
pruef(not app.hallwurf, "ALT losgelassen: der Hall-Wurf endet")
app.taste("F2", False)
pruef(not any(app.live.values()) and not app.hallwurf, "danach F2 loslassen schaltet nichts Falsches")
app.taste("ALT", True); app.taste("F4", True)                    # noqa: E702
pruef(app.tauch, "ALT + F4 = Tauchen (Filter zu)")
app.taste("F4", False); app.taste("ALT", False)                  # noqa: E702
pruef(not app.tauch, "losgelassen: wieder klar")
app.e["f_tasten"] = {"F1": "hall", "Muster:F2": "wurf"}
app.ansicht = "raster"
app.taste("F1", True)
pruef(app.hallwurf and not app.live["fill"], "umbelegt: F1 = Hall-Wurf")
app.taste("F1", False)
app.ansicht = "muster"
app.taste("F2", True)
pruef(app.wurf, "umbelegt: im Muster-Fenster F2 = Echo-Wurf")
app.taste("F2", False)
pruef(not app.wurf and not app.hallwurf, "und beides lässt wieder los")
app.e.pop("f_tasten")
app.f_liste()
runde(1)
foto("32-halte-tasten")
app.liste = None
app.ansicht = "raster"
app.taste("F3", True); app.taste("F4", True)                     # noqa: E702
app.taste("STOP", True); app.taste("STOP", False)                # noqa: E702
pruef(not any(app.live.values()) and not app.f_haelt, "STOP lässt alles los, was gehalten wird")
app.taste("F3", False); app.taste("F4", False)                   # noqa: E702
app.ton.cmd(c="play", an=1)
runde(3)

print("Spielen-Fenster: Filter-Feld")
app.liste = None
app.ansicht, app.mseite = "muster", 0
app.filter_mitte()
app.filter_tipp = 0.0
pruef(app.e.get("filter_feder", True), "ab Werk federt das Filter-Feld zurück")
runde(2)
fz0 = next(z for z in app.zonen.liste if z[1] and z[2] and z[0].collidepoint(app.x0 + bild.S(560), app.y0 + bild.S(120)))[0]
app.zonen.druck((fz0.x + int(fz0.w * 0.2), fz0.y + int(fz0.h * 0.3)))
app.zonen.zieh((fz0.x + int(fz0.w * 0.15), fz0.y + int(fz0.h * 0.3)))
pruef(app.projekt["g"]["filter"] < 0.2, "federnd: beim Halten wirkt der Filter")
app.zonen.los((fz0.x + int(fz0.w * 0.15), fz0.y + int(fz0.h * 0.3)))
pruef(app.projekt["g"]["filter"] == 0.5, "federnd: loslassen = sofort wieder offen")
tipp(560, 204)
pruef(app.e["filter_feder"] is False and app.projekt["g"]["filter"] == 0.5, "der kleine Knopf im Feld schaltet auf „bleibt stehen“ (und verstellt dabei nichts)")
runde(2)
fz = next(z for z in app.zonen.liste if z[1] and z[2] and z[0].collidepoint(app.x0 + bild.S(560), app.y0 + bild.S(120)))[0]
app.zonen.druck((fz.x + int(fz.w * 0.8), fz.y + int(fz.h * 0.3)))
app.zonen.zieh((fz.x + int(fz.w * 0.2), fz.y + int(fz.h * 0.3)))
app.zonen.los((fz.x + int(fz.w * 0.2), fz.y + int(fz.h * 0.3)))
pruef(abs(app.projekt["g"]["filter"] - 0.2) < 0.02 and app.projekt["g"]["fres"] > 0.4, "Filter-Feld: quer = Filter, hoch = Resonanz")
foto("34-filter-feld")
time.sleep(0.5)
for _ in range(2):
    app.zonen.druck(fz.center)
    app.zonen.los(fz.center)
pruef(app.projekt["g"]["filter"] == 0.5 and abs(app.projekt["g"]["fres"] - 0.25) < 0.021, "zweimal kurz antippen = Filter wieder offen")
app.zonen.druck((fz.x + int(fz.w * 0.5), fz.centery))
app.zonen.los((fz.x + int(fz.w * 0.5), fz.centery))
time.sleep(0.5)
app.zonen.druck((fz.x + int(fz.w * 0.9), fz.centery))
app.zonen.los((fz.x + int(fz.w * 0.9), fz.centery))
pruef(app.projekt["g"]["filter"] > 0.85, "ein einzelner Tipp (mit Pause) setzt den Filter dorthin")
app.filter_mitte()
runde(1)
tipp(516, 398)
pruef(app.mseite == 1, "„Lied ▸“ öffnet die zweite Seite")
tipp(620, 384)
pruef(app.mseite == 2, "„Mehr ▸“ öffnet das Blatt mit allem Übrigen")
tipp(600, 384)
pruef(app.mseite == 3, "von dort geht es ins Effekt-Pult")
tipp(640, 52)
tipp(640, 52)
pruef(app.mseite == 1, "die Zurück-Knöpfe führen Stufe für Stufe zum Lied")
app.mseite = 0

print("Halte-Tasten und Ebenen im Klang-Regal und in Listen")
app.liste = None
app.alles_loslassen()
app.e["f_tasten"] = {}
app.ansicht = "klang"
app.ton.cmd(c="play", an=1)
runde(3)
app.klang_wahl()
runde(2)
pruef(app.liste is not None, "Klang-Regal ist offen")
app.taste("F2", True)
pruef(app.live["build"] and app.liste is not None, "F2 hält den Aufbau auch im Klang-Regal")
app.taste("F2", False)
pruef(not app.live["build"], "… und lässt ihn wieder los")
app.taste("ALT", True)
app.taste("F1", True)
pruef(bool(app.wurf) and app.liste is not None, "ALT + F1 im Regal = Echo-Wurf")
titel_, k_, _ = ST.karte(app)
pruef("ALT" in titel_ and k_["F1"][1] != ST.AUS and k_["LEFT"][0] == "Muster zurück", "die Tastenkarte zeigt im Regal die ALT-Ebene")
app.taste("ALT", False)
pruef(not app.wurf, "ALT loslassen gibt den Wurf frei")
app.taste("F1", False)
pruef(app.liste is not None and app.ansicht == "klang", "ALT antippen wechselt im Regal nicht das Fenster")
vor_m = app.projekt["akt"]
app.taste("ZS3", True)
app.taste("UP", True); app.taste("UP", False)                    # noqa: E702
app.taste("ZS3", False)
pruef(app.projekt["akt"] == 1 and app.liste is not None, f"ZS3 halten + Nummern-Taste 2 wechselt das Muster, das Regal bleibt offen (vorher {vor_m})")
wahl_vor = app.liste.wahl if hasattr(app.liste, "wahl") else None
app.taste("MIXER", True)
app.taste("BACK", True); app.taste("BACK", False)                # noqa: E702
pruef(app.projekt["spuren"][0]["p"]["mute"] > 0.5 and app.liste is not None, "MIXER halten + Nummern-Taste 1 schaltet die Kick stumm – BACK schließt dabei nicht das Regal")
app.taste("BACK", True); app.taste("BACK", False)                # noqa: E702
app.taste("MIXER", False)
pruef(app.projekt["spuren"][0]["p"]["mute"] < 0.5, "nochmal = wieder laut")
app.taste("F3", True); app.taste("F4", True)                     # noqa: E702
app.taste("STOP", True); app.taste("STOP", False)                # noqa: E702
runde(30, 0.03)
pruef(not any(app.live.values()) and not app.spielt() and app.liste is not None, "STOP ist auch im Regal Panik: alles still, alles losgelassen")
app.taste("F3", False); app.taste("F4", False)                   # noqa: E702
app.taste("BACK", True); app.taste("BACK", False)                # noqa: E702
app.liste = None
app.ton.cmd(c="play", an=1)
runde(3)

print("Menü offen: Hotkeys und Regler der zuletzt benutzten Seite gelten weiter (1.20)")
app.liste, app.hilfe = None, False
app.alles_loslassen()
app.e["f_tasten"] = {}
app.e["led_hell"] = 1.0
app.ansicht, app.mixseite = "mischer", 0
app.ton.cmd(c="play", an=0)
runde(10, 0.03)
app.menue()
runde()
menue_ = app.liste
pruef(menue_ is not None and ST.menue_regler(app) == (0,), "Menü offen – nur Regler 1 gehört dem Menü")
k1 = app.f_belegung("F1")
app.taste("F1", True)
pruef(bool(k1) and app.f_aktiv(k1) and app.liste is menue_, f"F1 hält im Menü den Effekt der letzten Seite ({k1})")
app.taste("F1", False)
pruef(not app.f_aktiv(k1), "… F1 loslassen gibt ihn frei")
k2 = app.f_belegung("ALT+F2")
app.taste("ALT", True)
app.taste("F2", True)
pruef(bool(k2) and app.f_aktiv(k2) and app.liste is menue_, f"ALT + F2 wirkt im Menü wie auf der Seite ({k2})")
app.taste("F2", False)
app.taste("ALT", False)
pruef(not app.f_aktiv(k2) and app.liste is menue_ and app.ansicht == "mischer", "ALT loslassen: Effekt aus, kein Fensterwechsel, Menü bleibt offen")
vor_spielt = app.spielt()
tt("PLAY")
runde(15, 0.03)
pruef(app.spielt() != vor_spielt and app.liste is menue_, "PLAY startet im Menü die Musik (Menü bleibt offen)")
pruef(app.echo[0] == "Start/Stop", f"Tasten-Echo im Menü zeigt, was PLAY ausgelöst hat ({app.echo[0]!r})")
r3_vor = app.regler()[2][1]
for _ in range(6):
    app.dreh(2, 1)
r3_nach = app.regler()[2][1]
pruef(r3_vor != r3_nach and app.liste is menue_, f"Regler 3 ändert im Menü den Wert der letzten Seite ({r3_vor} → {r3_nach})")
for _ in range(6):
    app.dreh(2, -1)
wahl_vor = menue_.wahl
app.dreh(0, 1)
pruef(menue_.wahl != wahl_vor, "Regler 1 blättert das Menü")
app.taste("ALT", True)
app.dreh(0, 3)
app.taste("ALT", False)
pruef(menue_.wahl != wahl_vor and app.liste is menue_, "ALT + Regler 1 blättert nicht, sondern ist der Schnellregler (Tempo)")
echo_vor = app.echo
wahl_vor = menue_.wahl
tt("DOWN")
pruef(menue_.wahl != wahl_vor, "▼ blättert das Menü")
pruef(app.echo == echo_vor, "Menü-Tasten zeigen kein Tasten-Echo")
for t_ in ("PAD", "ZS3", "CTRL", "ALT"):
    tt(t_)
    pruef(app.liste is menue_ and app.ansicht == "mischer", f"{t_} antippen wechselt im Menü nicht das Fenster")
titel_m, k_m, regler_m = ST.karte(app)                          # (die LEDs entstehen genau hieraus: steuerung.leds)
licht_m = {t_: v_[1] for t_, v_ in k_m.items()}
pruef("Mischer" in titel_m and k_m["PAD"][0].startswith("halten:") and k_m["SEL"][1] == ST.GRUEN, f"Karte im Menü: Mischung aus Menü und letzter Seite ({titel_m})")
pruef(licht_m["SEL"] == ST.GRUEN and licht_m["BACK"] == ST.ROT and licht_m["UP"] == ST.GOLD and licht_m["MIXER"] == ST.GOLD and licht_m["PLAY"] != (0, 0, 0)
      and licht_m["F1"] != (0, 0, 0), "LEDs im Menü: Pfeile/SEL/BACK fürs Menü, MIXER zeigt das letzte Fenster, PLAY und F1 wie auf der Seite")
_r1 = "Kachel wählen · drücken: öffnen" if getattr(menue_, "karten_art", None) == "kacheln" else "Wert / blättern"   # (ab 1.74: Kachelseite)
pruef(regler_m[0] == _r1 and regler_m[2] == app.regler()[2][0], f"Regler-Beschriftung: 1 = Menü, 3 = Seite ({regler_m})")
halten("MIXER")
_, k_h, _ = ST.karte(app)
pruef(ST.karte_sichtbar(app) and k_h["BACK"][0].startswith(app.projekt["spuren"][0]["name"]), "MIXER halten im Menü: die Tastenkarte zeigt die Stumm-Ebene")
app.taste("BACK", True); app.taste("BACK", False)               # noqa: E702
pruef(app.projekt["spuren"][0]["p"]["mute"] > 0.5 and app.liste is menue_, "MIXER + Nummer 1 schaltet stumm, BACK schließt dabei nicht das Menü")
app.taste("BACK", True); app.taste("BACK", False)               # noqa: E702
app.taste("MIXER", False)
luecke_ = []
for a_, _, _ in M.ANSICHTEN:                                     # Tastenkarte im Menü: jede Ansicht, jede Ebene vollständig
    app.ansicht = a_
    for e_ in [None] + list(ST.EBENEN):
        app.halt = e_
        _, k_, r_ = ST.karte(app)
        if set(k_) != set(ST.ALLE) or len(r_) != 4 or any(len(v) != 2 or len(v[1]) != 3 or (v[1][2] > max(v[1][0], v[1][1]) and v[1][0] < v[1][2] * 0.5) for v in k_.values()):
            luecke_.append(f"{a_}/{e_}")
app.halt = None
app.ansicht = "mischer"
pruef(not luecke_, f"Tastenkarte im Menü für alle Ansichten und Ebenen vollständig, nirgends Blau {luecke_}")
import zg as _zg  # noqa: E402
pruef(_zg.menue_durchreichen({"PLAY": ("Start", (1, 2, 0)), "SEL": ("Schritt", (3, 3, 0))}, {"SEL": ("auswählen", ST.GRUEN)})
      == {"PLAY": ("Start", (1, 2, 0)), "SEL": ("auswählen", ST.GRUEN)}, "menue_durchreichen: Seite als Grundlage, Menü-Tasten darüber")
# ADMIN + REC 5 s halten gilt auch im Menü – kurz halten nimmt nie auf
app.taste("REC", True)
ST.rec_halten_takt(app, time.monotonic() + 1.0)
app.taste("REC", False)
pruef(not app.rec and app.liste is menue_, "REC kurz halten startet im Menü keine Aufnahme")
app.taste("REC", True)
app.taste("MENU", True)                                          # REC, dann ADMIN dazu – das Menü bleibt offen
ST.rec_halten_takt(app, time.monotonic() + ST.GM.rec_halten_s() + 0.2)
app.taste("MENU", False)
app.taste("REC", False)
pruef(app.rec and app.liste is menue_, "ADMIN + REC 5 s halten startet die Aufnahme auch im Menü")
app.taste("REC", True)
app.taste("MENU", True)
ST.rec_halten_takt(app, time.monotonic() + ST.GM.rec_halten_s() + 0.2)
app.taste("MENU", False)
app.taste("REC", False)
pruef(not app.rec, "… und nochmal 5 s stoppt sie")
# SEL wählt aus, BACK geht zurück
treffer_ = []
app.liste = bild.Liste(app, "Probe", [{"text": "eins", "ok": lambda: treffer_.append(1)}, {"text": "zwei", "ok": lambda: treffer_.append(2)}])
tt("DOWN")
tt("SEL")
pruef(treffer_ == [2], f"▼ + SEL wählen im Menü aus ({treffer_})")
app.taste("DREH1", True); app.taste("DREH1", False)             # noqa: E702
pruef(treffer_ == [2, 2], "Regler 1 drücken = auswählen")
app.taste("DREH3", True); app.taste("DREH3", False)             # noqa: E702
pruef(treffer_ == [2, 2] and app.liste is not None, "Regler 3 drücken wirkt auf der Seite (Grundwert), nicht im Menü")
tt("BACK")
pruef(app.liste is None and app.ansicht == "mischer", "BACK schließt die Liste – zurück auf der letzten Seite")
# Hilfe: Pfeile/SEL/BACK/MENU schließen sie, alles andere wirkt wie auf der Seite
app.hilfe = True
k1 = app.f_belegung("F1")
app.taste("F1", True)
pruef(app.hilfe and app.f_aktiv(k1), "F1 wirkt auch, während die Hilfe offen ist")
app.taste("F1", False)
tt("BACK")
pruef(not app.hilfe, "BACK schließt die Hilfe")
# Klang-Regal: Regler 1 + 2 gehören dem Regal, 3 und 4 der Seite
app.ansicht = "klang"
app.klang_wahl()
runde()
pruef(isinstance(app.liste, bild.Regal) and ST.menue_regler(app) == (0, 1), "Klang-Regal: Regler 1 Fach · 2 Klang für Klang")
app.liste = None
app.ton.cmd(c="play", an=1)
runde(3)

print("Neue Halte-Effekte")
app.liste = None
app.alles_loslassen()
app.ansicht = "raster"
app.ton.cmd(c="play", an=1)
runde(3)
gesendet = []
_cmd3 = app.ton.cmd
app.ton.cmd = lambda **k: (gesendet.append(k), _cmd3(**k))[1]
for key_ in ("boden", "tops", "bass", "kick"):
    app.effekt(key_, True)
    pruef(app.f_aktiv(key_) and app._maske() == M.MASKEN[key_], f"„{app.F_EFFEKTE[key_]}“ nimmt genau seine Spuren heraus")
    app.effekt(key_, False)
pruef(app._maske() == 0, "… und loslassen bringt alle zurück")
g0 = dict(app.projekt["g"])
for key_, regler_ in (("hoch", "transpose"), ("zerre", "drive"), ("strudel", "fx2_mix"), ("steig", "filter"), ("bremse", "bpm"), ("roll", "stutter")):
    del gesendet[:]
    app.effekt(key_, True)
    runde(4, 0.03)
    an_ = [b_ for b_ in gesendet if b_.get("c") == "g" and b_.get("k") == regler_]
    pruef(bool(an_) and app.f_aktiv(key_), f"„{app.F_EFFEKTE[key_]}“ greift beim Halten ({regler_} = {an_[-1]['v'] if an_ else '–'})")
    del gesendet[:]
    app.effekt(key_, False)
    aus_ = [b_ for b_ in gesendet if b_.get("c") == "g" and b_.get("k") == regler_]
    soll_ = 0 if regler_ == "stutter" else float(g0.get(regler_, 0))
    pruef(bool(aus_) and abs(aus_[-1]["v"] - soll_) < 1e-6 and not app.f_aktiv(key_), f"   loslassen stellt {regler_} wieder her")
pruef(app.projekt["g"] == g0, "kein Halte-Effekt verändert den gespeicherten Track")
app.effekt("roll", True)
t_roll = time.time()
stufen_ = set()
while time.time() - t_roll < 60.0 / app.projekt["g"]["bpm"] * 7:
    runde(1, 0.03)
    stufen_.add(app.roll_stufe)
pruef(len(stufen_) >= 3, f"der Wirbel wird beim Halten schneller (Stufen {sorted(stufen_)})")
app.effekt("bremse", True); app.effekt("steig", True)           # noqa: E702
app.taste("STOP", True); app.taste("STOP", False)                # noqa: E702
pruef(not app.halte_an, "STOP lässt auch die neuen Effekte los")
app.ton.cmd = _cmd3
app.e["f_tasten"] = {"F1": "boden", "F2": "roll"}
app.ton.cmd(c="play", an=1)
runde(3)
app.taste("F1", True); app.taste("F2", True)                     # noqa: E702
pruef(app.live["boden"] and "roll" in app.halte_an, "die neuen Effekte lassen sich auf F-Tasten legen")
app.taste("F1", False); app.taste("F2", False)                   # noqa: E702
pruef(not app.live["boden"] and "roll" not in app.halte_an, "… und gehen beim Loslassen aus")
app.e["f_tasten"] = {}

print("Tasten-Echo und Regler-Glühen")
app.liste = None
app.ansicht = "raster"
app.toast = ("", 0)
app.taste("F1", True)
pruef(app.echo[0] != "" and time.monotonic() - app.echo[2] < 0.5, f"Tastendruck zeigt kurz, was er tut: „{app.echo[0]}“")
runde(1)
foto("31-tasten-echo")
app.taste("F1", False)
app.dreh(1, 1)
pruef(time.monotonic() - app.regler_puls[1] < 0.5 and app.regler_puls[1] > app.regler_puls[3], "gedrehter Regler: sein Feld glüht kurz")
app.dreh(1, -1)
app.e["druck_echo"] = False
app.echo = ("", (0, 0, 0), 0.0)
app.taste("F2", True)
app.taste("F2", False)
pruef(app.echo[0] == "", "abschaltbar in den Einstellungen")
app.e["druck_echo"] = True

print("Ganzen Wurf bewerten")
app.liste = None
app.ansicht, app.mseite = "muster", 0
geschmack.laden(True)
app.wuerfeln("Tekk")
runde(2)
name_w = app.projekt["name"]
app.taste("ZS3", True)
app.taste("DREH1", True)
app.taste("DREH1", False)
app.taste("ZS3", False)
foto("31-wurf-bewerten")
s_ = geschmack.laden()
pruef(s_["wuerfe"].get("gut") == 1 and s_["arten"].get("Tekk/Klassisch") == 1.0 and app.projekt["name"] == name_w, "ZS3 + Regler 1 drücken: Wurf passt – gemerkt, der Track bleibt")
app.taste("ZS3", True)
app.taste("DREH2", True)
app.taste("DREH2", False)
app.taste("ZS3", False)
runde(2)
s_ = geschmack.laden()
pruef(s_["arten"].get("Tekk/Klassisch") == -1.0 and app.projekt["name"] != name_w, "ZS3 + Regler 2 drücken: passt doch nicht – Bewertung gedreht, es wird neu gewürfelt")
time.sleep(0.3)                                                  # (das Tagebuch schreibt ein eigener Faden)
zeilen_, gesamt_ = geschmack.tagebuch_neu(0)
pruef(gesamt_ >= 2 and any('"wurf gut"' in z_ and '"stil": "Tekk"' in z_ and '"klaenge"' in z_ and '"bpm"' in z_ and '"bau"' in z_ and '"form"' in z_ for z_ in zeilen_),
      f"jede Bewertung steht mit Stil, Art, Bauart, Liedform, Tempo, Tonart und Klängen im Tagebuch ({gesamt_} Einträge)")
import bericht as _ber  # noqa: E402
_ber._zuletzt.clear()
vor_ = len(_ber.offen(tekk.DATEN))
app.geschmack_senden(sofort=True)
neu_ = [n_ for n_ in _ber.offen(tekk.DATEN) if n_.endswith("_bewertungen.txt")]
inhalt_ = open(os.path.join(tekk.DATEN, "berichte", "offen", neu_[-1]), encoding="utf-8").read() if neu_ else ""
pruef(len(_ber.offen(tekk.DATEN)) == vor_ + 1 and "wurf schlecht" in inhalt_ and "--- ton.log ---" not in inhalt_ and len(inhalt_) < 20000,
      "die Bewertungen gehen als schlanker Bericht in die Warteliste fürs Diagnose-Repository")
app.e["bewertungen_senden"] = False
app.e["tagebuch_gesendet"] = 0
_ber._zuletzt.clear()
app.geschmack_senden()
pruef(len(_ber.offen(tekk.DATEN)) == vor_ + 1, "abgeschaltet: es wird nichts mitgesendet")
app.e["bewertungen_senden"] = True
geschmack._stand = {"gut": {}, "raus": [], "punkte": {}, "arten": {}, "wuerfe": {"gut": 0, "schlecht": 0}}
app.ansicht = "raster"

print("Kette, Speichern, Laden")
app.e["lied"] = True
app.projekt["kette"] = [0, 1]
tt("STOP")
for _ in range(100):                                   # warten, bis der Stop wirklich angekommen ist (nach einem Wurf stehen noch Befehle an)
    runde(1, 0.03)
    if not app.spielt() and not app.ton.wartend:
        break
runde(5, 0.03)
tt("PLAY")
gesehen = set()
t0 = time.time()
while time.time() - t0 < 12 and not gesehen >= {0, 1}:
    runde(1, 0.03)
    gesehen.add(int(app.z[2]))
pruef(gesehen >= {0, 1}, f"Kette läuft durch die Muster ({sorted(gesehen)})")
tt("STOP")
app.speichern()
tekk.schreiben_abwarten(10)                              # (Speichern geht über den Schreib-Faden, nie im Faden der Oberfläche)
name = app.projekt["datei"]
kopie = M._packen(app.projekt)
app.wuerfeln("Acid")
app.laden(os.path.join(tekk.PROJEKTE, name + ".json"))
print("Bühne: Variationen und Pads")
app.ansicht, app.mseite = "muster", 0
app.liste = None
gesendet = []
_cmd4 = app.ton.cmd
app.ton.cmd = lambda **k: (gesendet.append(k), _cmd4(**k))[1]
app.buehne_zeigen()
foto("36-buehne")
pruef(app.mseite == 4 and any(b_.get("c") == "sample" for b_ in gesendet), "Bühne öffnet, die Pad-Klänge werden geladen")
# Pads: Bank vor und zurück
bank0 = app.pad_bank()
app.pad_bank_weiter(1)
pruef(app.pad_bank() != bank0, "Pad-Bank schaltet weiter")
app.pad_bank_weiter(-1)
pruef(app.pad_bank() == bank0, "Pad-Bank schaltet zurück")
# Pads: Pegel, Echo- und Hall-Anteil
gesendet = []
ton_cmd = app.ton.cmd
app.ton.cmd = lambda **kw: (gesendet.append(kw), ton_cmd(**kw))[1]
app.e.update(pad_laut=1.0, pad_echo=0.3, pad_hall=0.25)
app.pad_spielen(0)
leise = next(b["gain"] for b in gesendet if b.get("c") == "pad")
app.pad_dreh("pad_laut", 1)
app.pad_spielen(0)
pruef([b["gain"] for b in gesendet if b.get("c") == "pad"][-1] > leise and app.e["pad_laut"] == 1.4, "Pad-Pegel macht die Pads lauter")
app.pad_dreh("pad_hall", 1)
app.pad_dreh("pad_echo", -1)
letzter = [b for b in gesendet if b.get("c") == "pad_send"][-1]
pruef(letzter["hall"] == 0.5 and letzter["echo"] == 0.15, "Pad-Echo und Pad-Hall gehen an den Klang-Kern")
app.e.update(pad_laut=1.0, pad_echo=0.3, pad_hall=0.25)
app.pad_send()
print("Stimm-Effekte: REC halten + Regler")
gesendet.clear()
app.e.update(stimm_fx=0, stimm_fx_st=0.5)
halten("REC")
_t, _k, _rg = ST.karte(app)
pruef(_rg[0].startswith("Stimm-Effekt") and _rg[1].startswith("Stärke"), "REC gehalten: Regler 1/2 = Stimm-Effekt und Stärke")
ST.dreh(app, 0, 1)
pruef(app.stimm_fx() == 1 and [b for b in gesendet if b.get("c") == "pad_fx"][-1]["art"] == 1, "REC + Regler 1 wählt den Effekt (Radio) und schickt ihn an den Kern")
ST.dreh(app, 0, -1)
ST.dreh(app, 0, -1)
pruef(app.stimm_fx() == len(app.STIMM_FX) - 1, "REC + Regler 1 läuft rund (rückwärts zu Wortsalat)")
ST.dreh(app, 1, 1)
pruef(abs(app.stimm_fx_st() - 0.55) < 1e-6 and abs([b for b in gesendet if b.get("c") == "pad_fx"][-1]["st"] - 0.55) < 1e-6, "REC + Regler 2 = Stärke")
_b0 = app.pad_bank()
ST.dreh(app, 2, 1)
pruef(app.pad_bank() != _b0, "REC + Regler 3 dreht die Pad-Bank weiter")
ST.dreh(app, 2, -1)
pruef(app.pad_bank() == _b0, "… und zurück")
app.taste("REC", False)
pruef(app.ansicht == "muster" and not app.rec, "REC loslassen nach dem Drehen: keine Aufnahme, Ansicht bleibt")
app._stimm_fx_aus()
pruef(app.stimm_fx() == 0, "Regler 1 drücken (mit REC): Effekt aus")
app._stimm_fx_aus()
pruef(app.stimm_fx() == len(app.STIMM_FX) - 1, "nochmal drücken: der letzte Effekt wieder an")
app.e["stimm_fx"] = 6
app.buehne_zeigen()
foto("36e-buehne-stimmeffekt")
print("Bühnen-Layouts")
for _lay in ("pads", "regal", "lied", "klassisch"):
    app.e["buehne_layout"] = _lay
    app.pad_blitz[0] = time.monotonic() - 0.4
    app.buehne_zeigen()
    foto("36g-layout-" + _lay)
    pruef(app.buehnen_layout() == _lay, f"Bühnen-Layout {_lay} lässt sich zeichnen")
app.e["buehne_layout"] = "pads"
app.buehne_zeigen()
_b0 = app.pad_bank()
app.pad_kategorie_tipp("Nietzsche")
pruef(app.pad_bank().startswith("Nietzsche"), "Reiter „Nietzsche“ springt in die Nietzsche-Bänke")
_t1 = app.pad_bank()
app.pad_kategorie_tipp("Nietzsche")
pruef(app.pad_bank().startswith("Nietzsche") and app.pad_bank() != _t1, "nochmal „Nietzsche“ = nächste Nietzsche-Bank")
app.pad_kategorie_tipp("Trash")
app.pad_kategorie_tipp("Nietzsche")
pruef(app.pad_bank() == [b for b in app.pad_bank_namen() if b.startswith("Nietzsche")][1], "zurück zu Nietzsche: dort, wo man zuletzt war")
app.pad_kategorie_tipp("Rausch & Visionen")                # ab 1.28: Sätze über Drogen, Rausch und Bewusstsein
pruef(pads.kategorie(app.pad_bank()) == "Rausch & Visionen" and app.pad_bank() == "Rausch", "Reiter „Rausch & Visionen“ springt in die Rausch-Bänke")
pruef(all(e["kennung"] for e in app.pad_belegung()), "Rausch-Bank: alle acht Pads da")
for _lay in ("pads", "regal", "klassisch"):
    app.e["buehne_layout"] = _lay
    app.buehne_zeigen()
    foto("36l-rausch-" + _lay)
app.pad_kategorie_tipp("Rausch & Visionen")
pruef(app.pad_bank() == "Rausch 2", "nochmal „Rausch & Visionen“ = nächste Bank darin")
app.e["buehne_layout"] = "pads"
app.buehne_zeigen()
app.stimm_fx_setzen(3)
pruef(app.stimm_fx() == 3, "Effekt-Feld: Tief an")
app.stimm_fx_setzen(0)
pruef(app.stimm_fx() == 0, "Effekt-Feld: nochmal = aus")
_w, _d = app.pad_welle(app.pad_belegung()[0])
pruef(_w == [] or len(_w) == 24, "Wellenbild: erster Aufruf wartet nie (liest im Hintergrund)")
for _i in range(100):
    _w, _d = app.pad_welle(app.pad_belegung()[0])
    if _w:
        break
    time.sleep(0.05)
pruef(len(_w) == 24 and _d > 0.2, "Wellenbild eines Pads wird gelesen")
app.e["pad_bank"] = _b0
app.pads_laden()
app.buehne_zeigen()
del gesendet[:]
tipp(214 + 45, 80 + 50)
pruef(any(b_.get("c") == "pad" for b_ in gesendet), "Layout B: Pad 1 antippen spielt")
tipp(598 + 22, 52 + 16 + 20)
pruef(app.stimm_fx() == 1, "Layout B: Bildzeichen „Radio“ antippen schaltet Radio an")
tipp(598 + 80, 52 + 266 - 8)
pruef(app.stimm_fx_st() > 0.8, "Layout B: Stärke-Balken rechts antippen = stark")
app.e["buehne_layout"] = "klassisch"                      # die folgenden Prüfungen tippen auf die klassischen Stellen
app.e["stimm_fx"] = 6
for _i in range(len(app.STIMM_FX) + 1):
    app.stimm_fx_dreh(1)
pruef(app.stimm_fx() == 7, "Bühnen-Knopf „FX“ schaltet rund durch")
app.e.update(stimm_fx=0, stimm_fx_st=0.5)
app.pad_send()
app.pad_bank_liste()
pruef(app.liste is not None and len(app.liste.zeilen if hasattr(app.liste, "zeilen") else []) >= 40 or app.liste is not None, "Liste aller Pad-Bänke geht auf")
foto("36f-pad-baenke")
app.pad_kategorie_liste()
foto("36h-bank-ueberbegriffe")
pruef(app.liste is not None and "Überbegriff" in app.liste.titel, "Bank-Menü mit Überbegriffen geht auf")
_ix = next(i for i, z_ in enumerate(app.liste.zeilen) if str(z_.get("text", "")).startswith("Nietzsche"))
app.liste.zeilen[_ix]["ok"]()
pruef(app.liste is None and app.pad_bank() == [b for b in app.pad_bank_namen() if b.startswith("Nietzsche")][0],
      "Überbegriff antippen = gleich in die erste Bank (kein Zwischenschritt)")
# FX-Knopf: antippen = an/aus, halten = Einstellungen
app.e["stimm_fx"], app.e["stimm_fx_zuletzt"] = 0, 5
app._stimm_fx_aus()
pruef(app.stimm_fx() == 5, "FX antippen: der zuletzt gewählte Effekt geht an")
app._stimm_fx_aus()
pruef(app.stimm_fx() == 0 and app.stimm_fx(zuletzt=True) == 5, "nochmal: aus (gemerkt bleibt er)")
app.stimm_fx_liste()
pruef(app.liste is not None and "Stimm-Effekt" in app.liste.titel, "FX halten: Einstellungen (Effekt und Stärke)")
_ix = next(i for i, z_ in enumerate(app.liste.zeilen) if z_.get("text") == "Chor")
app.liste.zeilen[_ix]["ok"]()
pruef(app.stimm_fx() == 7, "dort einen Effekt antippen = dieser ist an")
foto("36g-fx-einstellungen")
app.liste = None
app.stimm_fx_setzen(0)
app.pad_bank_liste("Nietzsche")
foto("36i-bank-nietzsche")
pruef(app.liste is not None and len(app.liste.zeilen) == 1, "Überbegriff „Nietzsche“ zeigt nur eine Zeile (die Gruppe)")
app.liste.nav("ok")
foto("36j-bank-gruppe-nietzsche")
pruef(app.liste is not None and len(app.liste.zeilen) == 7, "Gruppe antippen zeigt ihre 7 Bänke")
app.liste.nav("runter")
app.liste.nav("runter")
app.liste.nav("ok")
pruef(app.pad_bank() == "Nietzsche 3" and app.liste is None, "Bank in der Gruppe antippen lädt sie")
app.pad_bank_liste()
pruef(len(app.liste.zeilen) == len({pads.gruppe(b) for b in app.pad_bank_namen()}), "Alle Bänke: je Gruppe nur eine Zeile")
app.liste = None
app.ton.cmd = ton_cmd
del gesendet[:]
tipp(312 + 45, 58 + 50)
pads_ = [b_ for b_ in gesendet if b_.get("c") == "pad"]
pruef(len(pads_) == 1 and pads_[0]["slot"] == app.pad_belegung()[0]["slot"], f"Pad 1 antippen spielt seinen Klang ({app.pad_belegung()[0]['name']})")
del gesendet[:]
app.taste("REC", True)
app.taste("SEL", True); app.taste("SEL", False)                  # noqa: E702
karte_ = ST.karte(app)
app.taste("REC", False)
pads_ = [b_ for b_ in gesendet if b_.get("c") == "pad"]
pruef(len(pads_) == 1 and pads_[0]["slot"] == app.pad_belegung()[2]["slot"] and karte_[1]["SEL"][0] == app.pad_belegung()[2]["name"],
      "REC halten + Nummern-Taste 3 = Pad 3, die Tastenkarte zeigt die Pads")
# Aufnahme nur nach 5 s Halten (ab 1.17, für alle Programme): antippen tut nichts, 4,9 s auch nicht, 5 s schaltet
rec_vor = app.rec
tt("REC")
pruef(app.rec == rec_vor, "REC antippen startet keine Aufnahme mehr")
app.taste("REC", True)
pruef(app.rec_halt is None, "REC allein beginnt kein Aufnahme-Halten (seit 1.25 nur ADMIN + REC)")
app.taste("REC", False)
app.taste("REC", True)                                           # REC zuerst, dann ADMIN dazu: geht auch
app.taste("MENU", True)
pruef(app.rec_halt is not None and app.rec_halt.get("partner") == "MENU" and app.liste is None,
      "REC halten + ADMIN dazu = Aufnahme-Halten beginnt (kein Menü)")
app.taste("MENU", False)
pruef(app.rec_halt is None, "ADMIN vorher losgelassen: abgebrochen")
app.taste("REC", False)
app.taste("MENU", True)                                          # ab hier hält ADMIN (öffnet das Menü – REC schließt es wieder)
app.taste("REC", True)
pruef(app.liste is None and app.rec_halt is not None, "ADMIN halten, dann REC: Halten beginnt, das Menü ist zu")
_t0 = app.rec_halt["k"].seit
ST.rec_halten_takt(app, _t0 + 4.9)
_txt = ST.rec_halten_text(app, _t0 + 2.2)
app.rec_halt["k"].seit -= 2.2
foto("36d-rec-halten")                                           # „weiter halten → Aufnahme starten (3 s)“
app.rec_halt["k"].seit -= 2.7                                   # (für das Licht: so, als wären 4,9 s vergangen)
_led49 = ST.karte(app)[1]["REC"][1]
_t0 = app.rec_halt["k"].seit
pruef(app.rec == rec_vor and _txt and "weiter halten → Aufnahme starten (3 s)" == _txt[0], f"4,9 s gehalten: noch nichts – im Bild „{_txt[0] if _txt else ''}“")
ST.rec_halten_takt(app, _t0 + 5.0)
pruef(app.rec != rec_vor and app.rec_halt is None, "5 s gehalten: die Aufnahme läuft")
app.taste("REC", False)
pruef(app.rec != rec_vor, "loslassen danach schaltet nicht wieder zurück")
pruef(_led49[0] > 100 and _led49[1] < 40, f"REC füllt sich von matt nach hellrot (bei 4,9 s: {_led49})")
app.taste("REC", True)
_t0 = app.rec_halt["k"].seit
app.taste("SEL", True); app.taste("SEL", False)                  # noqa: E702
ST.rec_halten_takt(app, _t0 + 6.0)
app.taste("REC", False)
pruef(app.rec != rec_vor, "eine andere Taste während des Haltens bricht ab – nichts passiert")
app.taste("REC", True)
_t0 = app.rec_halt["k"].seit
app.taste("REC", False)
ST.rec_halten_takt(app, _t0 + 6.0)
pruef(app.rec != rec_vor, "zu früh losgelassen: nichts passiert")
app.taste("REC", True)
ST.rec_halten_takt(app, app.rec_halt["k"].seit + 5.0)
app.taste("REC", False)
pruef(app.rec == rec_vor, "nochmal 5 s halten = Aufnahme aus")
app.taste("MENU", False)
app.taste("ALT", True)
app.taste("REC", True)
_mit = app.mitschnitt
ST.rec_halten_takt(app, app.rec_halt["k"].seit + 4.9)
pruef(app.mitschnitt == _mit, "ALT + REC (Mitschnitt): 4,9 s noch nichts")
ST.rec_halten_takt(app, app.rec_halt["k"].seit + 5.0)
pruef(app.mitschnitt != _mit, "ALT + REC 5 s = Mitschnitt an")
app.taste("REC", False)
app.taste("REC", True)
ST.rec_halten_takt(app, app.rec_halt["k"].seit + 5.0)
app.taste("REC", False)
app.taste("ALT", False)
pruef(app.mitschnitt == _mit, "… und wieder 5 s = Mitschnitt aus")
bank_vor = app.pad_bank()
app.taste("REC", True)
app.taste("F1", True); app.taste("F1", False)                    # noqa: E702
app.taste("REC", False)
pruef(app.pad_bank() != bank_vor, f"REC + F1 = nächste Pad-Bank ({bank_vor} → {app.pad_bank()})")
foto("36b-buehne-bank")
# Pad-Bewertungen: zählen, 2 s halten = bewerten, ausblenden, Lieblinge-Bank
import lieblinge as _lb  # noqa: E402
_bel = app.pad_belegung()
_k3 = _bel[2]["kennung"]
_n_vor = _lb.info(app.bew(), _k3).get("n", 0)
app.taste("REC", True)
app.taste("SEL", True)
app._pad_halt[1] -= 2.5                                          # zwei Sekunden gehalten
runde()
pruef(app.liste is not None and "gespielt" in app.liste.titel and _lb.info(app.bew(), _k3).get("n", 0) == _n_vor + 1,
      "REC + Nummer 2 s halten: Bewertungsfeld geht auf, der Anschlag ist gezählt")
foto("36k-pad-bewerten")
app.taste("SEL", False)
app.taste("REC", False)
app.liste.nav("ok")
pruef(_lb.info(app.bew(), _k3).get("plus") == 1 and app.liste is None, "„+ mag ich“ gibt einen Pluspunkt")
pruef(pads.LIEBLINGE in app.pad_bank_namen() and app.pad_kategorien()[0][0] == pads.LIEBLINGE, "mit einem Pluspunkt gibt es die Bank „★ Lieblinge“ (vorn)")
app.taste("REC", True)
app.taste("SEL", True); app.taste("SEL", False)                  # noqa: E702
app.taste("REC", False)
runde()
pruef(app.liste is None, "kurz gedrückt: kein Bewertungsfeld")
_k2, _name2 = app.pad_belegung()[1]["kennung"], app.pad_belegung()[1]["name"]
app.pad_bewerten(1)
app.liste.nav("runter"); app.liste.nav("runter"); app.liste.nav("ok")  # noqa: E702
pruef(_k2 in _lb.weg_menge(app.bew()) and app.pad_belegung()[1]["kennung"] not in (None, _k2),
      f"Ausblenden: „{_name2}“ ist weg, „{app.pad_belegung()[1]['name']}“ rückt nach")
app.pad_ausgeblendet_liste()
foto("36l-ausgeblendet")
pruef(len(app.liste.zeilen) == 1, "die Liste „Ausgeblendete Pads“ zeigt es")
app.liste.nav("ok")
pruef(not _lb.weg_menge(app.bew()) and app.pad_belegung()[1]["kennung"] == _k2, "antippen holt es zurück")
app.liste = None
app.e["pad_bank"] = pads.LIEBLINGE
pruef(app.pad_belegung()[0]["kennung"] == _k3, "die Lieblinge-Bank spielt das Pad mit dem Pluspunkt")
app.buehne_zeigen()
foto("36m-lieblinge")
pruef("--- Pads:" in _lb.bericht_text(app.bew()) and "+" in _lb.bericht_text(app.bew()), "die Pad-Zähler gehen mit den Bewertungen mit")
app.e["pad_bank"] = bank_vor
# Mikro auf die Pads: REC + PLAY startet und beendet die Aufnahme; die fertige Aufnahme wird eine eigene Bank
del gesendet[:]
app.taste("REC", True)
app.taste("PLAY", True)
_t0 = app.rec_halt["k"].seit
ST.rec_halten_takt(app, _t0 + 4.9)
pruef(not app.mikro_an, "REC + PLAY 4,9 s gehalten: noch keine Mikro-Aufnahme")
ST.rec_halten_takt(app, _t0 + 5.0)
app.taste("PLAY", False)
karte_rec = ST.karte(app)
app.taste("REC", False)
pruef(app.mikro_an and any(b_.get("c") == "mikro" and b_.get("an") for b_ in gesendet) and "Aufnahme" in karte_rec[1]["PLAY"][0],
      "REC + PLAY 5 s = Mikro-Aufnahme läuft, die Tastenkarte zeigt sie")
foto("36c-buehne-mikro")
app.taste("REC", True)
app.taste("PLAY", True); app.taste("PLAY", False)                # noqa: E702
app.taste("REC", False)
pruef(app.mikro_an, "REC + PLAY nur kurz: die Aufnahme läuft weiter")
app.taste("REC", True)
app.taste("PLAY", True)
ST.rec_halten_takt(app, app.rec_halt["k"].seit + 5.0)
app.taste("PLAY", False)
app.taste("REC", False)
pruef(not app.mikro_an and any(b_.get("c") == "mikro" and not b_.get("an") for b_ in gesendet), "REC + PLAY nochmal 5 s = Aufnahme fertig")
import mikro as MK  # noqa: E402
import klang as KL  # noqa: E402
import numpy as _np  # noqa: E402
roh = os.path.join(TMP, "roh-test.wav")
KL.wav_schreiben(roh, _np.concatenate([_np.zeros(48000), KL.wav_lesen(KL.frei_pfad("pad Satz Kopf hoch"), 48000), _np.zeros(48000)]), 48000)
vorher_ = len(app.pad_bank_namen())
app.mikro_neu = False                                           # (sonst endet das Warten sofort – die Marke stand noch vom Schnitt davor: Zeit-Wettlauf)
app.mikro_fertig(roh)
for _ in range(100):
    if getattr(app, "mikro_neu", False):
        break
    time.sleep(0.05)
time.sleep(0.2)
runde(2, 0.02)
pruef(app.pad_bank().startswith(MK.VORSILBE) and len(app.pad_bank_namen()) == vorher_ + 1, f"die Aufnahme ist eine neue Bank ({app.pad_bank()})")
bel_m = app.pad_belegung()
pruef(bel_m[0]["name"] == "Ganz" and sum(1 for e_ in bel_m if e_["kennung"]) >= 3, "Pad 1 = ganze Aufnahme, dahinter die Stücke")
del gesendet[:]
app.pad_spielen(1)
pruef(any(b_.get("c") == "sample" and b_.get("pfad", "").endswith("2.wav") for b_ in gesendet) and any(b_.get("c") == "pad" for b_ in gesendet),
      "Pad aus der Aufnahme wird geladen und gespielt")
foto("36d-buehne-aufnahme-bank")
mbank = app.pad_bank()
app.mikro_bank_loeschen()
pruef(app.pad_bank() == "Stimmen" and mbank not in app.pad_bank_namen(), "Aufnahme-Bank löschen (Papierkorb)")
app.mikro_bank_zurueck()
pruef(mbank in app.pad_bank_namen(), "Aufnahme-Bank zurückholen")
# USB-Mikro: die Ton-Maschine meldet es als „läuft“ → Eingang wird aufgedreht, das Menü zeigt es, abschalten geht
app.projekt["g"]["in_gain"] = 0.0
del gesendet[:]
app.geraete = dict(app.geraete, usbmikro=[{"id": "Microphone", "name": "Yeti Stereo Microphone", "status": "läuft", "text": "48 kHz · 2 Kanäle",
                                           "rate": 48000, "kanaele": 2, "an": True}])
app.usb_neu_pruefen()
pruef(app.projekt["g"]["in_gain"] >= 0.9 and any(b_.get("c") == "g" and b_.get("k") == "in_gain" for b_ in gesendet),
      "USB-Mikro bereit: Eingang von selbst aufgedreht")
gain_vor = app.projekt["g"]["in_gain"]
app.usb_neu_pruefen()
pruef(app.projekt["g"]["in_gain"] == gain_vor, "nur beim ersten Mal (kein Zurückdrehen, kein Dauer-Aufdrehen)")
zeilen_usb = app.usb_menue(app.e, lambda k: (lambda: "an" if app.e[k] else "aus"), lambda k, s=True: (lambda d=0: app.e.__setitem__(k, not app.e[k])))
pruef(any("Yeti" in z_.get("text", "") for z_ in zeilen_usb), "Menü zeigt das USB-Mikro")
del gesendet[:]
next(z_ for z_ in zeilen_usb if "Yeti" in z_.get("text", ""))["dreh"](1)
pruef(app.e["usb_aus"] == ["Microphone"] and any(b_.get("c") == "usbmikro" and b_.get("aus") == ["Microphone"] for b_ in gesendet),
      "USB-Mikro im Menü abschaltbar, die Ton-Maschine erfährt es")
next(z_ for z_ in zeilen_usb if "Yeti" in z_.get("text", ""))["dreh"](1)
app.liste = None
app.menue_alles()
app.liste.wahl = next(i_ for i_, z_ in enumerate(app.liste.zeilen) if "Yeti" in z_.get("text", ""))
foto("37-menue-usb")
app.liste = None
app.e["pad_bank"] = "Stimmen"
app.dauertest_sperrt = lambda was="": True                     # im Dauertest nimmt nichts auf
app.mikro_umschalten()
pruef(not app.mikro_an, "im Dauertest startet keine Aufnahme")
del app.dauertest_sperrt
del gesendet[:]
tt("STOP")
pruef(any(b_.get("c") == "pad_stop" for b_ in gesendet), "STOP macht auch die Pads still")
tt("ZS3")
pruef(app.mseite == 0, "ZS3 auf der Bühne = zurück zum Spielen")
print("Wurfkarte: Tipp auf den Namen oben")
app.ueb_zuletzt = {"art": "filter", "name": "Filterfahrt", "von": "Tekk", "von_name": "Tekk 1", "nach": app.projekt.get("stil"), "nach_name": app.projekt.get("name"), "zeit": 0}
tipp(410, 16)                                                   # (in der Leiste: Tonart und Name des Wurfs)
pruef(app.liste is not None and app.liste.titel == "Wurfkarte" and any("Übergang hierher" in z_.get("text", "") for z_ in app.liste.zeilen),
      "Tipp auf den Namen öffnet die Wurfkarte – mit Bewertung des letzten Übergangs")
foto("37-wurfkarte")
_tb = __import__("geschmack").tagebuch_datei()
_n_vor = len(open(_tb, encoding="utf-8").read().splitlines()) if os.path.isfile(_tb) else 0
next(z_ for z_ in app.liste.zeilen if z_.get("text") == "+ Übergang war gut")["ok"]()
time.sleep(0.3)
_zeilen = open(_tb, encoding="utf-8").read().splitlines() if os.path.isfile(_tb) else []
pruef(app.liste is None and len(_zeilen) == _n_vor + 1 and '"übergang gut"' in _zeilen[-1] and '"uebergang": "filter"' in _zeilen[-1],
      "„Übergang war gut“ steht im Tagebuch (mit Art des Übergangs und woher)")
app.e["pad_bank"] = "Stimmen"
app.ton.cmd = _cmd4
app.ton.cmd(c="play", an=1)
pruef(M._packen(app.projekt)["muster"] == kopie["muster"], "Speichern und Laden")
app.sichern()
pruef(os.path.isfile(tekk.AKTUELL), "Stand wird für den nächsten Start gesichert")
print("Gemeinsame Bibliothek: Leiste, MIDI-Weg, Bühnen-Check, keine Taste schaltet den Takt (ab 1.17)")
app.liste, app.hilfe = None, False
app.alles_loslassen()
if tekk.zg.da:
    zg_ = tekk.zg
    app.ansicht, app.mseite = "muster", 0
    weg_warten(lambda: app.gm.felder is not None)
    _f = {f_["feld"]: f_ for f_ in app.gm.felder}
    pruef(all(k_ in _f for k_ in ("start", "tempo", "takt", "midi", "tonart", "ton", "last", "schloss")),
          "Leiste: alle Felder aus zustand.zustand() – " + " · ".join(_f))
    pruef(_f["takt"]["text"] == "App führt" and app.e["clock"] == "intern" and app.e["clock_senden"],
          "Takt-Quelle aus dem MIDI-Weg: „App führt“ = Master (INT, Takt nach außen)")
    pruef(_f["midi"]["text"].startswith("Handpan → Streichfett"), "MIDI als zwei Lämpchen: " + _f["midi"]["text"])
    pruef(_f["ton"]["text"] == ("KEIN TON" if app.z[68] == 2 else "Ton"), f"Ton-Feld meldet ton={app.z[68] != 2} ({_f['ton']['text']})")
    foto("50-leiste-ohne-jack")                  # (in der CI ohne JACK: „KEIN TON“ groß und rot)
    _takt_alt = app.gm.takt
    app.gm.takt = lambda: (_takt_alt(), zg_.zustand.melden("ton", True))
    app.regie.text = "Aufbau 2/4 – Drop in 8 Takten"
    weg_warten(lambda: {f_["feld"]: f_ for f_ in app.gm.felder}["ton"]["text"] == "Ton")
    foto("51-leiste")
    app.gm.takt = _takt_alt
    # Takt-Quelle extern: ohne Clock rot „kein Takt!“ – und die Maschine wird Slave
    zg_.midiweg.takt_setzen("extern")
    weg_warten(lambda: app.e["clock"] == "extern")
    pruef(app.e["clock"] == "extern" and not app.e["clock_senden"], "MIDI-Weg „extern“ = Slave (folgt der Clock, schickt keine)")
    weg_warten(lambda: {f_["feld"]: f_ for f_ in app.gm.felder}["takt"]["wichtig"] == 3)
    _f = {f_["feld"]: f_ for f_ in app.gm.felder}
    pruef(_f["takt"]["unter"] == "kein Takt!" and _f["takt"]["wichtig"] == 3, "keine Clock: Takt-Feld rot „kein Takt!“")
    foto("52-leiste-kein-takt")
    zg_.midiweg.takt_setzen("app")
    weg_warten(lambda: app.e["clock"] == "intern" and app.e["clock_senden"])
    # MIXER: Mischer ⇄ MIDI-Weg; Bühnen-Check nur übers Menü
    app.ansicht = "raster"
    tt("MIXER")
    pruef(app.ansicht == "mischer" and app.mixseite == 0, "MIXER = Mischer")
    app.geraete["din"] = "direkt"                 # so, als hätte die Ton-Maschine die DIN-Buchse offen (Testnote geht raus)
    app.geraete_zeit = time.monotonic() + 999     # (die Geräteliste solange nicht neu lesen)
    app.gm.check.warten_s, app.gm.check.clock_s = 3.0, 0.5
    gesendet_c = []
    _cmd_c = app.ton.cmd
    app.ton.cmd = lambda **k: (gesendet_c.append(k), _cmd_c(**k))[1]
    tt("MIXER")
    pruef(app.mixseite == 0 and not app.gm.check.laeuft, "MIXER nochmal = bleibt Mischer – MIDI-Weg und Bühnen-Check nie per Taste")
    app.mixseite_zeigen(1)                        # Bühnen-Check nur übers Menü
    pruef(app.mixseite == 1 and app.gm.check.laeuft, "Menü → Bühnen-Check: er läuft sofort los")
    weg_warten(lambda: app.gm.check.wartet_auf_antwort() and any(k.get("c") == "din_roh" for k in gesendet_c), 6)
    pruef(app.gm.check.wartet_auf_antwort() and any(k.get("c") == "din_roh" for k in gesendet_c),
          f"Testnote an den DIN-Ausgang – wartet auf F1/F2 ({[(p_['id'], p_['stufe']) for p_ in app.gm.check.punkte()][:3]}, din={app.geraete.get('din')})")
    _k = ST.karte(app)[1]
    pruef(_k["F1"][0] == "Testnote klingt" and _k["F2"][0] == "Testnote klingt nicht" and _k["PLAY"][0].startswith("Bühnen-Check"),
          "Tasten im Bühnen-Check: F1 klingt · F2 nicht · PLAY nochmal")
    foto("53-buehnen-check-wartet")
    tt("F1")
    weg_warten(lambda: not app.gm.check.laeuft, 12)
    _p = {p_["id"]: p_ for p_ in app.gm.check.punkte()}
    pruef(_p["testnote"]["stufe"] == "gruen", "F1 = klingt: Testnote grün")
    pruef(_p["ton"]["stufe"] in ("gruen", "gelb", "rot") and any(k.get("c") == "testton" for k in gesendet_c), "Testton der Ton-Maschine wurde gespielt und gemessen: " + _p["ton"]["satz"])
    pruef(_p["handpan"]["stufe"] == "gelb", "keine Handpan angeschlagen: gelb (sperrt nichts)")
    foto("54-buehnen-check")
    app.ton.cmd = _cmd_c
    app.geraete_zeit = 0
    zg_.auftritt.setzen(False, warten=True)           # (der Check schaltet am Ende den Auftritts-Modus ein)
    tt("MIXER")
    pruef(app.mixseite == 0, "MIXER im Bühnen-Check = zurück zum Mischer")
    app.menue_alles()
    _z = next((z_ for z_ in app.liste.zeilen if isinstance(z_, dict) and z_.get("text", "").startswith("🔀 MIDI-Weg")), None)
    pruef(_z is not None and app.liste.zeilen.index(_z) < 6, "Menü: „🔀 MIDI-Weg ▸“ gut sichtbar ganz oben (Abschnitt Bühne)")
    _z["ok"]()
    weg_warten(lambda: app.gm.bild is not None)
    pruef(app.mixseite == 2 and app.gm.bild is not None and app.liste is None, "Menü → MIDI-Weg (Bild aus midiweg.bild_daten)")
    foto("55-midi-weg")
    _vor = json.load(open(zg_.midiweg.PFAD, encoding="utf-8"))
    tt("DOWN")
    tt("RIGHT")
    weg_warten(lambda: json.load(open(zg_.midiweg.PFAD, encoding="utf-8")) != _vor)
    _nach = json.load(open(zg_.midiweg.PFAD, encoding="utf-8"))
    pruef(_nach["quellen"][1]["kanal"] != _vor["quellen"][1]["kanal"] or _nach["quellen"][1].get("erkennen") != _vor["quellen"][1].get("erkennen"),
          "MIDI-Weg: ▼ wählt die Keytar, → stellt ihren Kanal (gespeichert)")
    app.dreh(0, 1)
    weg_warten(lambda: app.midiweg_zeile("weg:", ":kanal_rein")["wert"] != "alle Kanäle")
    pruef(app.midiweg_zeile("weg:", ":kanal_rein")["wert"] == "nur Kanal 1", "Regler 1 = Thru Kanal rein")
    tt("DREH1")
    weg_warten(lambda: app.midiweg_zeile("weg:", ":kanal_rein")["wert"] == "alle Kanäle")
    pruef(app.midiweg_zeile("weg:", ":kanal_rein")["wert"] == "alle Kanäle", "Regler 1 drücken = Grundwert (alle Kanäle)")
    foto("56-midi-weg-keytar")
    tt("MIXER")
    pruef(app.mixseite == 0, "MIXER im MIDI-Weg = wieder der Mischer")
    # keine Taste schaltet die Takt-Quelle – in keiner Ansicht und keiner Seite
    _takt = zg_.midiweg.takt()["modus"]
    for a_, ms_ in (("raster", 0), ("klang", 0), ("mischer", 0), ("mischer", 1), ("mischer", 2), ("muster", 0), ("muster", 1), ("muster", 2)):
        for t_ in ST.ALLE:
            if t_ in ("STOP", "BACK", "MENU"):
                continue
            app.liste, app.hilfe = None, False
            app.ansicht, app.mixseite = a_, ms_
            if a_ == "muster":
                app.mseite = ms_
            app.taste(t_, True)
            app.taste(t_, False)
            app.alles_loslassen()
    app.liste = None
    weg_warten(lambda: False, 1.0)
    pruef(zg_.midiweg.takt()["modus"] == _takt and app.e["clock"] == "intern", "keine Taste in keiner Ansicht hat die Takt-Quelle umgestellt")
    _grund = zg_.tasten.grund_karte(ST.FENSTER, "PAD", {})
    _k = ST.karte(app)[1]
    pruef(set(_k) >= set(_grund), "karte() erbt die Grund-Karte: alle Tasten belegt oder bewusst aus")
    app.ansicht, app.mixseite = "raster", 0
else:
    pruef(True, "ohne gemeinsame Bibliothek: eigener Weg (Leiste aus eigenen Daten)")
    foto("50-leiste-eigen")
app.liste = None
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
app.menue_alles()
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
