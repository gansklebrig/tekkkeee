#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Zufallstest gegen Abstürze: tausende zufällige Tipper, Wischer, Tasten, Regler-Drehungen und Meldungen – in jeder
Ansicht, in allen Listen und im Klang-Regal, bei laufender Ton-Maschine. Jede Ausnahme zählt als Fehler.
Ab 1.32 dazu: Ebenen-Griffe (Taste halten + andere), Zeitsprünge (so wirken 5 s Halten, lange Pausen, ein Hänger),
gezielte Aufrufe von allem seit 1.14 (Variationen und ihre Einstellungen, ✎ Halten, Kette, Regie, Mastering, Pads und
Stimm-Effekte, MIDI-Weg, Bühnen-Check, Aufnahmen, Handy-Befehle mit Unsinn, Clock von außen ohne Takt, Ton-Maschine stirbt)
– und nach jeder Aktion feste Eigenschaften: Tastenkarte vollständig und ohne Blau, regelmäßig „BACK führt immer zurück“
(keine Sackgasse), Speichern → Laden verlustfrei, keine Aktion rechnet im Faden der Oberfläche länger als 2,5 s.
  python3 tests/fuzz.py [anzahl=6000] [saat=1]"""
import os
import random
import signal
import socket
import sys
import tempfile
import time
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

# Die Uhr der Oberfläche lässt sich vorstellen: so vergehen „5 s Halten“, eine lange Pause oder ein Hänger in einem Schritt.
_echte_uhr = time.monotonic
uhr_versatz = [0.0]
time.monotonic = lambda: _echte_uhr() + uhr_versatz[0]

import numpy as np  # noqa: E402
import pygame  # noqa: E402

import aktualisieren  # noqa: E402
import ansichten  # noqa: E402
import klang  # noqa: E402
import modell as M  # noqa: E402
import bluetoothwahl  # noqa: E402
import netzwahl  # noqa: E402
import rundlauf_test as rundlauf  # noqa: E402
import fern  # noqa: E402
import stick  # noqa: E402
import tekk  # noqa: E402

ST, mastering = tekk.ST, tekk.mastering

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
             "D 9 1", "D a b", "", "Q", "R 7 0 200 300", "N 60 100 1", "N 999 0 0", "N", "ND 62 90 3", "ND x", "TT -20.5", "TT x", "TT",
             "M /gibt/es/nicht.wav", "M", "A", "R -1 -1 0 0", "R 3 5 2 90", "D 0 999999", "D 3 -999999", "T PLAY", "W 2 x y", "W x", "F",
             "T BACK_LANG 1", "T DREH1 1 0", "T DREH1 0 0", "N 64 127 10"]
UNSINN = [None, "xyz", "", 0, -1, 3.7, 99, True, [], {}]
ton_getoetet = [0]


def neue_aktion():
    """alles, was seit 1.14 dazukam – gezielt, mit zufälligen (auch unsinnigen) Werten"""
    b_, i8, i16, pm = r.random() < 0.5, r.randint(0, 7), r.randint(0, 15), r.choice([-1, 1])
    wahl = [
        ("✎ halten", lambda: app.bearbeiten_schalten(r.choice([None, True, False]))),
        ("variation tippen", lambda: app.variation_tippen(i16)),
        ("variation wählen", lambda: app.variation_waehlen(i16)),
        ("muster wahl", lambda: app.muster_wahl(i16, kette=b_, sofort=r.random() < 0.3, art=r.choice([None, 0, 1, 2, 3]))),
        ("variation", app.variation),
        ("var-einstellung", lambda: app.e.update({r.choice(["var_tippen", "var_wechsel", "var_ausserhalb"]): r.choice(
            list(app.TIPPEN_TEXT) + list(app.WECHSEL_TEXT) + list(app.AUSSERHALB_TEXT) + UNSINN[:3])})),
        ("regie-einstellung", lambda: app.e.update({r.choice(["fills", "fill_groesse", "uebergaenge", "entwicklung"]): r.choice(
            ["aus", "normal", "wenig", "viel", "gemischt", "klein", "gross", "sanft", "stark", "xyz", ""])})),
        ("kette dazu", lambda: app.kette_dazu(i16, r.choice([1, 2, 4]))),
        ("kette tipp", lambda: app.kette_tipp(r.randint(0, 30))),
        ("kette schieben", lambda: app.kette_schieben(pm)),
        ("kette entfernen", app.kette_entfernen), ("kette wdh", lambda: app.kette_wdh(pm)), ("kette leeren", app.kette_leeren),
        ("kette anhängen", app.kette_anhaengen), ("kette schalten", app.kette_schalten), ("kette halten", app.kette_halten), ("mitschreiben", app.mitschreiben_schalten),
        ("mastering", lambda: [lambda: mastering.umschalten(app), lambda: mastering.laut_dreh(app, pm), lambda: mastering.profil_dreh(app, pm),
                               lambda: mastering.wert_dreh(app, r.choice(["master_waerme", "master_breite"]), pm)][r.randint(0, 3)]()),
        ("mastering handy", lambda: mastering.vom_handy(app, {"v": r.choice(["an", "laut", "waerme", "breite", 5, None]), "an": r.choice([True, False, 3]),
                                                             "laut": r.choice(["leise", "normal", "laut", 7]), "x": r.choice([0.2, 5, -3, "x", float("nan")])})),
        ("pad", lambda: app.pad_spielen(i8)), ("pad bank", lambda: app.pad_bank_weiter(pm)),
        ("stimm-fx", lambda: app.stimm_fx_setzen(r.randint(-2, 12))), ("stimm-fx dreh", lambda: app.stimm_fx_dreh(pm)),
        ("stimm-fx stärke", lambda: app.stimm_fx_st_dreh(pm)),
        ("midi-weg", app.seite_midiweg), ("bühnen-check", app.seite_check), ("bühne", app.buehne_zeigen), ("layout", lambda: app.buehnen_layout_dreh(pm)),
        ("mikro halten", lambda: app.mikro_halten(b_)), ("mikro", app.mikro_umschalten),
        ("mitschnitt", lambda: app.mitschnitt_setzen(b_)), ("rec", lambda: app.rec_setzen(b_)),
        ("übergang", app.uebergang), ("set merken", app.set_merken), ("set gehen", lambda: app.set_gehen(pm)),
        ("daumen hoch", app.daumen_hoch), ("daumen runter", app.daumen_runter), ("wurf bewerten", lambda: app.wurf_bewerten(b_)),
        ("übergang bewerten", lambda: app.uebergang_bewerten(b_)), ("wurf zurück", app.wurf_zurueck),
        ("muster kopieren", app.muster_kopieren), ("muster leeren", app.muster_leeren), ("kopie start", lambda: app.kopie_start(i16)),
        ("kopie ziel", lambda: app.kopie_ziel(i16)), ("kopie art", app.kopie_art), ("kopie einfügen", app.kopie_einfuegen),
        ("kopie abbrechen", app.kopie_abbrechen),
        ("tonart", lambda: app.tonart(grundton=r.randint(0, 11), skala=r.choice(list(M.SKALEN)))),
        ("szene", lambda: (setattr(app, "sz_speichern", b_), app.szene(i8))),
        ("spur würfeln", app.spur_wuerfeln), ("festhalten", lambda: app.fest_schalten(i8)),
        ("echo-wurf", lambda: app.echo_wurf(b_)), ("hall-wurf", lambda: app.hall_wurf(b_)), ("tauchen", lambda: app.tauchen(b_)),
        ("springen", lambda: app.springen(b_)), ("live", lambda: app.live_setzen(r.choice(list(M.LIVE)), b_)),
        ("halte-effekt", lambda: app.effekt_halten(r.choice(list(M.LIVE)), b_)),
        ("filter-feld", lambda: app.filter_feld(r.uniform(-0.3, 1.3), r.uniform(-0.3, 1.3), druck=b_)), ("filter los", app.filter_los),
        ("clock", lambda: (app.e.update(clock=r.choice(["intern", "extern", "extern", "xyz"]), clock_senden=b_), app.einst_senden())),
        ("typ", app.typ_wechsel), ("panik", app.panik), ("stumm", lambda: app.stumm(i8)), ("solo", lambda: app.solo(i8)),
        ("speichern", lambda: app.speichern(neu=b_)), ("stimmung speichern", app.stimmung_speichern), ("klang speichern", app.klang_speichern),
        ("dünn", lambda: app.duenn_dreh(pm)), ("echo", lambda: app.echo_dreh(pm)), ("hall", lambda: app.hall_dreh(pm)),
        ("regler weiter", lambda: app.regler_weiter(r.randint(0, 3), pm)), ("regler liste", lambda: app.regler_liste(r.randint(0, 3))),
        ("wurf-bpm", lambda: app.wurf_bpm_dreh(pm)), ("wurf-bpm um", app.wurf_bpm_umschalten),
        ("schritt", lambda: app.schritt_dreh(r.randint(0, 5), r.choice([-12, -1, 1, 12]))), ("figur", lambda: app.figur_dreh(pm)),
        ("dichte", lambda: app.dichte_dreh(pm)), ("drehen", lambda: app.drehen(pm)), ("spur leeren", app.spur_leeren), ("takt kopieren", app.takt_kopieren),
        ("akkord", lambda: app.akkord_dreh(pm)), ("akkord anzahl", lambda: app.akkord_anzahl(pm)), ("akkord dauer", lambda: app.akkord_dauer(pm)),
        ("menü + hotkeys", lambda: (app.menue(), [app.taste(t_, an_) for t_ in r.sample(TASTEN[:20], 3) for an_ in (True, False)],
                                    [app.dreh(r.randint(0, 3), r.choice([-2, 1])) for _ in range(3)])),
        ("handy", lambda: fern.ausfuehren(app, {"c": r.choice(["play", "stop", "muster", "stumm", "szene", "ueb", "wuerfeln", "stil", "bpm", "filter", "vol", "live",
                                                             "kette", "master", "laut", "gibtsnicht", None]),
                                                "v": r.choice([0, 3, 15, 16, -1, 0.5, 250.0, "Tekk", "fill", "an", None, True]), "an": b_})),
        ("start-variation", lambda: setattr(app, "var_start", r.choice([None, i16, 99, -3]))),
        ("kette verbogen", lambda: (app.projekt.update(kette=[r.randint(0, 15) for _ in range(r.randint(0, 5))]),
                                    app.projekt.update(kette_n=[r.randint(1, 4) for _ in app.projekt["kette"]]),
                                    setattr(app, "kette_pos", r.randint(-1, 9)), setattr(app, "kette_rest", r.randint(0, 5)))),
        ("lange melodie", lambda: (app.projekt["muster"][app.projekt["akt"]].update(len=r.choice([1, 16, 48, 64])), app.alles_senden())),
    ]
    if app.ton.proc is not None and ton_getoetet[0] < 2 and r.random() < 0.03:      # die Ton-Maschine stirbt mitten im Spiel (höchstens zweimal je Lauf)
        ton_getoetet[0] += 1
        verlauf.append("ton-maschine getötet")
        try:
            os.kill(app.ton.proc.pid, signal.SIGKILL)
        except OSError:
            pass
        return
    name, f = r.choice(wahl)
    verlauf.append(f"neu: {name}")
    f()


def karte_pruefen():
    """Tastenkarte (daraus entstehen die LEDs): alle 20 Tasten, vier Regler, nirgends Blau"""
    _, k_, reg_ = ST.karte(app)
    assert set(ST.ALLE) <= set(k_) and len(reg_) == 4, f"Tastenkarte unvollständig: es fehlen {sorted(set(ST.ALLE) - set(k_))} · {len(reg_)} Regler"
    for t_, v_ in k_.items():
        assert len(v_) == 2 and len(v_[1]) == 3, f"Tastenkarte: {t_} hat keine (Beschriftung, Farbe)"
        c_ = v_[1]
        assert not (c_[2] > max(c_[0], c_[1]) and c_[0] < c_[2] * 0.5), f"Tastenkarte: {t_} leuchtet blau {c_}"
        assert all(0 <= x_ <= 255 for x_ in c_), f"Tastenkarte: {t_} hat eine Farbe außerhalb 0–255 {c_}"


def sackgasse_pruefen():
    """alles loslassen, dann BACK: nach höchstens zwölfmal ist jede Liste, jedes Blatt und die Hilfe zu – und MENU öffnet das Menü"""
    for t_ in TASTEN[:24]:
        app.taste(t_, False)
    app.zonen.aktiv = None
    runde()
    for n_ in range(12):
        if app.liste is None and not app.hilfe:
            break
        app.taste("BACK", True)
        app.taste("BACK", False)
        runde()
    assert app.liste is None and not app.hilfe, f"Sackgasse: nach zwölfmal BACK ist noch offen: {type(app.liste).__name__}{' + Hilfe' if app.hilfe else ''}"
    assert not app.halt, f"Ebene {app.halt} hängt, obwohl keine Taste gehalten wird"
    if not tekk.dauertest_laeuft():
        if app.ruhe_an:                                 # Ruhebild (z. B. F-Taste „Ruhebild zeigen“): die erste Taste weckt nur
            app.taste("BACK", True)
            app.taste("BACK", False)
            runde()
        app.taste("MENU", True)
        app.taste("MENU", False)
        runde()
        assert app.liste is not None, "MENU öffnet das Menü nicht"
        app.taste("BACK", True)
        app.taste("BACK", False)
        runde()
        assert app.liste is None, "BACK schließt das Menü nicht"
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
    elif w < 0.66:
        t = r.choice(TASTEN)
        verlauf.append(f"taste {t}")
        app.taste(t, True)
        if r.random() < 0.8:
            app.taste(t, False)
    elif w < 0.71:                                      # Ebenen-Griff: Taste halten, andere drücken/drehen, loslassen
        e_ = r.choice(list(ST.EBENEN))
        was_ = [r.choice(TASTEN[:24]) for _ in range(r.randint(1, 3))]
        verlauf.append(f"griff {e_} + {was_}")
        app.taste(e_, True)
        if r.random() < 0.5:
            uhr_versatz[0] += r.choice([0.3, 0.6])      # (lange genug gehalten: die Tastenkarte erscheint)
            runde()
        for t in was_:
            app.taste(t, True)
            app.taste(t, False)
            if r.random() < 0.4:
                app.dreh(r.randint(0, 3), r.choice([-2, -1, 1, 3]))
        if r.random() < 0.9:
            app.taste(e_, False)
    elif w < 0.87:
        nr, d = r.randint(0, 3), r.choice([-3, -1, -1, 1, 1, 2, 8, -9])
        verlauf.append(f"dreh {nr} {d}")
        app.dreh(nr, d)
    elif w < 0.90:
        m = r.choice(MELDUNGEN)
        verlauf.append(f"meldung {m!r}")
        melder.sendto(m.encode(), TMP + "/ui.sock")
    elif w < 0.925:                                     # Zeit vergeht: 5 s Halten laufen ab, Meldungen verschwinden, ein „Hänger“ von 7 s
        d_ = r.choice([0.3, 0.6, 1.2, 2.5, 5.5, 7.0])
        verlauf.append(f"zeit +{d_}")
        uhr_versatz[0] += d_
        time.sleep(0.06)                                # (die Ton-Maschine schreibt derweil ihren Zustand: sie gilt nicht als stehend)
    elif w < 0.965:
        neue_aktion()
    else:
        was = r.choice(["wuerfeln", "werk", "leer", "zurueck", "auto", "hilfe", "lang", "kaputt", "wlan", "passwort", "bluetooth", "schnitt", "bank", "schnitt",
                        "handpan", "bewerten", "hoertzu", "hoertzu"])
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
        elif was == "hoertzu":                          # „Tekk hört zu“ (1.48): Griffe umstellen und eine MIDI-Flut einspeisen
            app.e["hoert_zu"] = r.random() < 0.7
            app.e["hoert_platz"] = r.choice(list(tekk.mitspiel.PLATZ) + ["Unsinn"])
            app.e["hoert_antwort"] = r.choice(list(tekk.mitspiel.ANTWORT) + [None])
            app.e["hoert_pause"] = r.choice(list(tekk.mitspiel.PAUSE_TAKTE) + ["x", 99])
            app.e["hoert_dynamik"] = r.random() < 0.5
            app.mitspiel.stellen(app.e)
            grund_ = r.randint(36, 72)
            for _ in range(r.randint(0, 400)):          # MIDI-Flut: bis zu 400 Noten in einem Bild
                app.handpan_note(grund_ + r.randint(-24, 36), r.choice([0, 1, 1, 5, 16]), r.choice([1, 40, 100, 127]))
            for _ in range(r.randint(1, 6)):
                app.hoert_takt_lauf(time.monotonic() + r.uniform(0, 4.0), app.z)
                app.hoert_tempo(time.monotonic() + r.uniform(0, 4.0))
            if r.random() < 0.3:
                app.hoert_tempo_uebernehmen()
            if r.random() < 0.3:
                app.hoert_schalten()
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


t0 = time.time()
while not app.ton.bereit and time.time() - t0 < 30:
    runde()
    time.sleep(0.05)
laengste = []                                           # (Rechenzeit im Faden der Oberfläche, Aktion) – die längsten
for i in range(ANZAHL):
    try:
        c0 = time.thread_time()
        tun(i)
        runde()
        dauer = time.thread_time() - c0
        if dauer > 0.25:
            laengste = sorted(laengste + [(round(dauer, 2), verlauf[-1] if verlauf else "?")], reverse=True)[:5]
        assert dauer < 2.5, f"Aktion rechnet {dauer:.1f} s im Faden der Oberfläche (auf dem Zynthian ein Hänger): {verlauf[-1] if verlauf else '?'}"
        karte_pruefen()
        if i % 150 == 149:
            sackgasse_pruefen()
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
tot = app.ton.proc is not None and app.ton.proc.poll() is not None and not ton_getoetet[0]
if laengste:
    print("längste Aktionen (Rechenzeit im Faden der Oberfläche):", ", ".join(f"{d_} s {w_}" for d_, w_ in laengste))
try:
    app.ende()
except Exception:
    fehler["Beenden"] = (ANZAHL, [], traceback.format_exc())
print(f"{ANZAHL} Aktionen, Saat {SAAT}: {len(fehler)} verschiedene Fehler · gestartete Programme abgefangen: {len(gestartet)}"
      + (" · TON-MASCHINE ABGESTÜRZT" if tot else ""))
for ort, (i, v, tb) in fehler.items():
    print(f"\n--- bei Aktion {i}: {ort}\n    davor: {v}\n{tb}")
sys.exit(1 if fehler or tot else 0)
