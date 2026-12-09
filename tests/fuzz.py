#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Zufallstest gegen Abstürze: tausende zufällige Tipper, Wischer, Tasten, Regler-Drehungen und Meldungen – in jeder
Ansicht, in allen Listen und im Klang-Regal, bei laufender Ton-Maschine. Jede Ausnahme zählt als Fehler.
  python3 tests/fuzz.py [anzahl=6000] [saat=1]"""
import os
import random
import socket
import sys
import tempfile
import traceback

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-fuzz-")
os.environ["TM_KEIN_JACK_SUCHEN"] = "1"
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1", TM_KEINE_BERICHTE="1")
# WLAN mit nachgestellter nmcli (Liste, Passwort-Tastatur, Verbinden – auch mit falschem Passwort)
os.environ.update(TM_NMCLI=os.path.join(HIER, "nmcli_attrappe.py"), NMCLI_ZUSTAND=TMP + "/nmcli.json", TM_NETZ_ZEIT="2", TM_NETZ_PUFFER="1")
with open(TMP + "/nmcli.json", "w", encoding="utf-8") as f:
    f.write('{"geraete": [{"dev": "wlan0", "typ": "wifi", "ip": "192.168.1.9"}], "funk": [{"ssid": "Heim", "signal": 70, "sicherheit": "WPA2", '
            '"passwort": "12345678"}, {"ssid": "Neu", "signal": 50, "sicherheit": "WPA2", "passwort": "abcdefgh"}, {"ssid": "Offen", "signal": 30, '
            '"sicherheit": ""}], "profile": [{"name": "Heim", "uuid": "11111111-1111-1111-1111-111111111111", "ssid": "Heim", "psk": "12345678", '
            '"auto": true, "prio": 1}], "aktiv": "11111111-1111-1111-1111-111111111111"}')
# Bluetooth mit nachgestellter bluetooth.py von ZynSimple (Seite, Suchen, Verbinden, Vergessen)
os.environ.update(TM_BLUETOOTH=os.path.join(HIER, "bluetooth_attrappe.py"), BT_ZUSTAND=TMP + "/bt.json")
with open(TMP + "/bt.json", "w", encoding="utf-8") as f:
    f.write('{"eingerichtet": false, "an": false, "ziel": "", "name": "", "geraete": [{"mac": "AA:BB:CC:00:11:22", "name": "Box", '
            '"gekoppelt": true, "verbunden": false, "audio": true}], "gefunden": [{"mac": "AA:BB:CC:33:44:55", "name": "Anlage", '
            '"gekoppelt": false, "verbunden": false, "audio": true}]}')
ANZAHL = int(sys.argv[1]) if len(sys.argv) > 1 else 6000
SAAT = int(sys.argv[2]) if len(sys.argv) > 2 else 1

import numpy as np  # noqa: E402
import pygame  # noqa: E402

import aktualisieren  # noqa: E402
import ansichten  # noqa: E402
import klang  # noqa: E402
import modell as M  # noqa: E402
import bluetoothwahl  # noqa: E402
import netzwahl  # noqa: E402
import rundlauf_test as rundlauf  # noqa: E402
import stick  # noqa: E402
import tekk  # noqa: E402

# nichts darf das Gerät verlassen oder ausschalten
gestartet = []
tekk.losgeloest = lambda cmd: gestartet.append(cmd) or True
aktualisieren.pruefen = lambda timeout=10: {"installiert": "0.1", "neueste": "9.9", "verfuegbar": True, "fehler": None, "zweig": "stabil", "zeit": 0}
aktualisieren.Updater.starten = lambda self, *a, **k: None
sd = os.path.join(TMP, "stick", "Ordner")
os.makedirs(sd)
for n in ("a.wav", "b.wav"):
    klang.wav_schreiben(os.path.join(sd, n), np.sin(np.arange(3000) * 0.1), 44100)
open(os.path.join(sd, "kaputt.wav"), "w").write("x")
stick.sticks = lambda: [("FUZZ", os.path.dirname(sd))]

r = random.Random(SAAT)
app = tekk.App()
melder = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
TASTEN = ["MENU", "MIXER", "CTRL", "ZS3", "ALT", "TEMPO", "PAD", "F1", "REC", "STOP", "PLAY", "F2", "BACK", "UP", "SEL", "F3", "LEFT",
          "DOWN", "RIGHT", "F4", "DREH1", "DREH2", "DREH3", "DREH4", "BACK_LANG", "GIBTSNICHT"]
MELDUNGEN = ["R 5 3 7 100", "R 0 63 -40 127", "R 9 99 0 0", "R x", "W 0.5 Test", "W", "F Fehlertext", "A /tmp/x.wav", "T PLAY 1", "T", "D 1 3",
             "D 9 1", "D a b", "", "Q", "R 7 0 200 300"]
fehler = {}
verlauf = []


def runde():
    app.meldungen()
    app.ereignisse()
    app.schritt_zeit()
    ansichten.zeichnen(app)
    pygame.display.flip()


def tun(i):
    w = r.random()
    if w < 0.42 and app.zonen.liste:
        z = r.choice(app.zonen.liste[-40:])
        pos = (r.randint(z[0].left, max(z[0].left, z[0].right - 1)), r.randint(z[0].top, max(z[0].top, z[0].bottom - 1)))
        verlauf.append(f"tipp {pos} [{app.ansicht}{' L' if app.liste else ''}]")
        app.zonen.druck(pos)
        if r.random() < 0.35:
            for _ in range(r.randint(1, 4)):
                app.zonen.zieh((pos[0] + r.randint(-200, 200), pos[1] + r.randint(-150, 150)))
        app.zonen.los(pos)
    elif w < 0.47:
        pos = (r.randint(-5, app.b + 5), r.randint(-5, app.h + 5))
        verlauf.append(f"irgendwo {pos}")
        app.zonen.druck(pos)
        app.zonen.zieh((r.randint(0, app.b), r.randint(0, app.h)))
        app.zonen.los(pos)
    elif w < 0.72:
        t = r.choice(TASTEN)
        verlauf.append(f"taste {t}")
        app.taste(t, True)
        if r.random() < 0.8:
            app.taste(t, False)
    elif w < 0.92:
        nr, d = r.randint(0, 3), r.choice([-3, -1, -1, 1, 1, 2, 8, -9])
        verlauf.append(f"dreh {nr} {d}")
        app.dreh(nr, d)
    elif w < 0.96:
        m = r.choice(MELDUNGEN)
        verlauf.append(f"meldung {m!r}")
        melder.sendto(m.encode(), TMP + "/ui.sock")
    else:
        was = r.choice(["wuerfeln", "werk", "leer", "zurueck", "auto", "hilfe", "lang", "kaputt", "wlan", "passwort", "bluetooth", "schnitt", "bank", "schnitt",
                        "handpan", "bewerten"])
        verlauf.append(f"aktion {was}")
        if was == "wuerfeln":
            app.wuerfeln(r.choice(tekk.generator.STIL_NAMEN))
        elif was == "handpan":                          # Tonart folgt der Handpan (1.31): Art umstellen, eine Skala spielen, Hinweis antippen
            app.e["tonart_handpan"] = r.choice(app.HANDPAN_ARTEN)
            app.e["tonart_laufend"] = r.random() < 0.5
            app.ohr.halte_s = r.choice([0.0, 6.0])
            grund_ = r.randint(40, 60)
            for _ in range(r.randint(0, 40)):
                app.handpan_note(grund_ + r.choice([0, 0, 7, 8, 10, 12, 14, 15, 17, 19, r.randint(0, 24)]), r.choice([0, 1, 1, 5]))
            if r.random() < 0.4:
                app.handpan_uebernehmen()
        elif was == "bewerten":                         # Pad-Blatt (Daumen hoch / Favorit / Daumen runter), Wurfkarte mit Track-Bewertung
            [lambda: app.pad_bewerten(r.randint(0, 7)), app.wurfkarte, lambda: app.track_bewerten(r.choice(["klang", "melodie", "struktur"])),
             app.pad_ausgeblendet_liste][r.randint(0, 3)]()
        elif was == "werk":
            app.werk_laden(r.choice(tekk.PR.WERK_NAMEN))
        elif was == "leer":
            app.projekt = M.neues_projekt()
            app.alles_senden()
        elif was == "zurueck":
            app.zurueck()
        elif was == "auto":
            app.e["autofill"] = r.choice([0, 4, 8])
            app.e["lied"] = r.random() < 0.5
            app.rec_setzen(r.random() < 0.5)
        elif was == "hilfe":
            app.hilfe = True
        elif was == "lang":
            app.muster_laenge(r.choice([-1, 1, 1]))
            app.spur_laenge(r.choice([-20, -3, 5, 40]))
        elif was == "wlan":
            netzwahl.liste_oeffnen(app, suchen=r.random() < 0.5)
        elif was == "schnitt":                          # Schnitt-Fenster (1.08) mit einer Aufnahme aus Tönen und Stille; Zufallstasten tippen dort weiter
            n_ = r.randint(200, 48000 * 3)
            x_ = (np.sin(np.arange(n_) * r.uniform(0.01, 0.2)) * r.random()).astype(np.float32)
            x_[: n_ // r.randint(2, 9)] = 0
            app.liste = tekk.schnitt.Schnitt(app, x_, tekk.DATEN)
        elif was == "bank":                             # eigene Bänke: anlegen, umbenennen, löschen (nochmal tippen) – im Hintergrund
            [app.eigene_bank_neu, app.eigene_bank_umbenennen, app.eigene_bank_loeschen_tippen, app.letzte_schneiden,
             app.autotune_schalten, lambda: app.gain_dreh(r.choice([-3, 1, 5]))][r.randint(0, 5)]()
        elif was == "bluetooth":                        # Bluetooth-Seite öffnen; die Zufallstasten tippen dort weiter
            bluetoothwahl.liste_oeffnen(app)
        elif was == "passwort":                         # Passwort-Tastatur: wahllos Tasten (auch ⇧, 123, #+=, ⌫), oft gleich verbinden
            app.liste = netzwahl.Tastatur(app, r.choice(["Neu", "Heim", "Weg"]), "WPA2")
            for _ in range(r.randint(0, 14)):
                reihe = r.choice(app.liste.reihen())
                name = r.choice(reihe)[0]
                if name not in ("Verbinden",):
                    app.liste.taste(name)
            if r.random() < 0.5:
                app.liste.verbinden()
        elif was == "kaputt":                           # verbogene Zustände, wie sie nach einem Absturz in einer Datei stehen könnten
            app.cur, app.seite, app.kseite = r.randint(0, 80), r.randint(0, 9), r.randint(0, 9)
            app.akk_wahl, app.ket_wahl, app.mseite = r.randint(0, 20), r.randint(0, 40), r.randint(0, 3)


import time  # noqa: E402
t0 = time.time()
while not app.ton.bereit and time.time() - t0 < 30:
    runde()
    time.sleep(0.05)
for i in range(ANZAHL):
    try:
        tun(i)
        runde()
        if i % 400 == 399:                              # Projekt muss jederzeit speicher- und ladbar sein
            M.speichern(TMP + "/pruef.json", app.projekt)
            geladen, jetzt = M._packen(M.laden(TMP + "/pruef.json")), M._packen(app.projekt)
            assert geladen == jetzt, "Speichern/Laden verändert das Projekt: " + "; ".join(rundlauf.unterschiede(jetzt, geladen)[:4])
            time.sleep(0.05)
    except Exception:
        tb = traceback.format_exc()
        ort = [z for z in tb.splitlines() if z.strip().startswith("File")][-1].strip() + " · " + tb.strip().splitlines()[-1]
        if ort not in fehler:
            fehler[ort] = (i, list(verlauf[-6:]), tb)
        app.liste = None
        app.zonen.aktiv = None
tot = app.ton.proc.poll() is not None
try:
    app.ende()
except Exception:
    fehler["Beenden"] = (ANZAHL, [], traceback.format_exc())
print(f"{ANZAHL} Aktionen, Saat {SAAT}: {len(fehler)} verschiedene Fehler · gestartete Programme abgefangen: {len(gestartet)}"
      + (" · TON-MASCHINE ABGESTÜRZT" if tot else ""))
for ort, (i, v, tb) in fehler.items():
    print(f"\n--- bei Aktion {i}: {ort}\n    davor: {v}\n{tb}")
sys.exit(1 if fehler or tot else 0)
