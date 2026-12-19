#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Auftritts-Modus und Dauertest – der gemeinsame Vertrag aller Zynthian-Programme.
Auftritts-Modus (Datei da): keine Update-Suche, kein Update, nichts von selbst ins Netz; im Menü steht ganz oben der Eintrag
zum Ausschalten. Dauertest (Marke jünger als 90 s): es wird wahllos gedrückt – kein Menü, kein Speichern, kein Programm-
wechsel, kein Update, keine Bewertung; BACK lange halten beendet ihn.   python3 tests/auftritt_test.py"""
import os
import random
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-auftritt-")
AUFTRITT, MARKE, STOPP = TMP + "/auftritt-modus", TMP + "/dauertest.laeuft", TMP + "/dauertest.stopp"
os.environ["TM_KEIN_JACK_SUCHEN"] = "1"
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1", TM_KEINE_BERICHTE="1",
                  ZS_AUFTRITT=AUFTRITT, ZS_DT_MARKE=MARKE, ZS_DT_STOPP=STOPP)

import aktualisieren  # noqa: E402
import bericht  # noqa: E402
import geschmack  # noqa: E402
import tekk  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


def frisch():
    tekk._dt[0] = 0.0                                    # die Marke sofort neu lesen (sonst höchstens zweimal je Sekunde)


gestartet, gesucht, updates = [], [], []
tekk.losgeloest = lambda cmd: gestartet.append(cmd) or True
aktualisieren.pruefen = lambda timeout=10: gesucht.append(1) or {"installiert": "0.1", "neueste": "9.9", "verfuegbar": True, "fehler": None, "zweig": "stabil", "zeit": 0}
aktualisieren.Updater.starten = lambda self, *a, **k: updates.append(a)
app = tekk.App()
texte = lambda: [z.get("text", "") for z in app.liste.zeilen] if app.liste is not None else []      # noqa: E731

# ---- ohne beides: alles wie immer
app.menue_alles()
pruef(app.liste is not None and not any("Auftritts-Modus" in t for t in texte()), "ohne Auftritts-Modus: Menü ohne den Eintrag")
app.liste = None

# ---- Auftritts-Modus
open(AUFTRITT, "w").close()
app.menue_alles()
pruef(texte() and "Auftritts-Modus ist an" in texte()[0], "Auftritts-Modus: der Eintrag zum Ausschalten steht ganz oben im Menü")
app.update_suchen()
time.sleep(0.3)
pruef(not gesucht and app.update["stand"] != "sucht", "Auftritts-Modus: keine Update-Suche")
pruef("Auftritts-Modus" in app.update_text(), "Auftritts-Modus: die Update-Zeile sagt, warum")
app.update = {"stand": {"verfuegbar": True, "neueste": "9.9", "installiert": "0.1", "fehler": None, "bereit": []}, "zeit": 0}
pruef(app.update_ok() is False and not updates, "Auftritts-Modus: ein gefundenes Update wird nicht installiert")
pruef(bericht.AUFTRITT_DATEI == AUFTRITT, "Auftritts-Modus: das Hochladen der Berichte kennt dieselbe Datei")
app.liste.zeilen[0]["ok"]()
_ende = time.time() + 3                                # (die gemeinsame Bibliothek schreibt im Hintergrund-Faden)
while os.path.exists(AUFTRITT) and time.time() < _ende:
    time.sleep(0.02)
pruef(not os.path.exists(AUFTRITT), "Auftritts-Modus: antippen schaltet ihn aus")
pruef(texte() and not any("Auftritts-Modus" in t for t in texte()), "… und der Eintrag ist danach weg")
pruef(app.update_ok() is True and len(updates) == 1, "ohne Auftritts-Modus geht das Update wieder")
app.liste = None
app.update = {"stand": None, "zeit": 0}

# ---- Dauertest
open(MARKE, "w").close()
frisch()
pruef(tekk.dauertest_laeuft(), "Dauertest: die Marke wird erkannt")
app.taste("MENU", True)
app.taste("MENU", False)
app.menue()
pruef(app.liste is None, "Dauertest: das Menü geht nicht auf")
projekte = set(os.listdir(tekk.PROJEKTE)) if os.path.isdir(tekk.PROJEKTE) else set()
app.speichern(True)
pruef((set(os.listdir(tekk.PROJEKTE)) if os.path.isdir(tekk.PROJEKTE) else set()) == projekte, "Dauertest: Speichern legt kein Projekt an")
app.programm([tekk.BEFEHL, "aus"], "Ausschalten")
app.programm(["/bin/true"], "Anderes Programm")
pruef(not gestartet, "Dauertest: kein Ausschalten, kein Programmwechsel")
app.update_suchen()
pruef(not gesucht and app.update_ok() is False, "Dauertest: keine Update-Suche, kein Update")
app.mitschnitt_setzen(True)
pruef(not app.mitschnitt, "Dauertest: kein Mitschnitt")
vorher = repr(geschmack.laden()) if hasattr(geschmack, "laden") else None
app.wurf_bewerten(True)
app.daumen_hoch()
app.daumen_runter()
pruef(vorher is None or repr(geschmack.laden()) == vorher, "Dauertest: wahllose Tasten bewerten nichts")
# wahllos drücken wie der Dauertest (ohne REC, nie BACK_LANG): nichts verlässt das Programm, das Menü bleibt zu
r = random.Random(3)
TASTEN = ["MENU", "MIXER", "CTRL", "ZS3", "ALT", "TEMPO", "PAD", "F1", "STOP", "PLAY", "F2", "BACK", "UP", "SEL", "F3", "LEFT", "DOWN",
          "RIGHT", "F4", "DREH1", "DREH2", "DREH3", "DREH4"]
menue_offen = 0
for i in range(1500):
    if i % 50 == 0:
        os.utime(MARKE)
    if r.random() < 0.75:
        t = r.choice(TASTEN)
        app.taste(t, True)
        if r.random() < 0.3:
            app.taste(r.choice(TASTEN), True)
        app.taste(t, False)
    else:
        app.dreh(r.randrange(4), r.choice([-5, -1, 1, 1, 3, 12]))
    menue_offen += app.liste is not None and getattr(app.liste, "titel", "") == "Tekk-Maschine"
for t in TASTEN:
    app.taste(t, False)
pruef(not gestartet and not updates[1:] and menue_offen == 0, "Dauertest: 1500 wahllose Eingaben – nichts gestartet, kein Update, System-Menü blieb zu")
app.liste = None
frisch()
app.taste("BACK_LANG", True)
app.taste("BACK_LANG", False)
pruef(os.path.exists(STOPP) and app.liste is None, "Dauertest: BACK lange halten beendet ihn (und öffnet nicht das Menü)")
os.remove(MARKE)
os.remove(STOPP)
frisch()
app.taste("BACK_LANG", True)
app.taste("BACK_LANG", False)
pruef(app.liste is not None and not os.path.exists(STOPP), "ohne Dauertest öffnet BACK lange wieder das Menü")
# eine alte Marke (Test abgestürzt) sperrt nichts
open(MARKE, "w").close()
os.utime(MARKE, (time.time() - 200, time.time() - 200))
frisch()
pruef(not tekk.dauertest_laeuft(), "eine liegen gebliebene, alte Marke sperrt nichts")
# alte oder kaputte einstellungen.json: fehlende Schlüssel und falsche Typen bekommen die Voreinstellung
_ep = os.path.join(tempfile.mkdtemp(), "e.json")
for inhalt, erwart in (("5", 45), ('{"ruhebild": [1]}', 45), ('{"ruhebild": null}', 45), ('{"ruhebild": 90}', 90), ("{kaputt", 45)):
    with open(_ep, "w") as f:
        f.write(inhalt)
    _e = tekk.json_laden(_ep, tekk.STANDARD)
    pruef(_e["ruhebild"] == erwart and _e["gans_joint"] is True, f"einstellungen.json {inhalt[:20]!r} → Ruhebild {erwart}")
print("Auftritts-Test:", "alles in Ordnung" if not fehler else f"{len(fehler)} FEHLER")
os._exit(1 if fehler else 0)
