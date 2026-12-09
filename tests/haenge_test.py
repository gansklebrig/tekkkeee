#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Hänger-Test: die echte Hauptschleife läuft, während von außen alles schiefgeht, was die Oberfläche einfrieren könnte –
  • der Tasten-Helfer liest seine LED-Meldungen nicht mehr (Socket läuft voll)
  • ein klemmender Regler / eine Taste schickt eine Flut von Meldungen
  • die Ton-Maschine bleibt stehen (kurz: weiterlaufen · lang: neu starten)
  • die Oberfläche hängt wirklich → der Wächter schreibt haenger.log
Gemessen wird die längste Pause zwischen zwei Bildern. Dazu: Bildzeit je Ansicht (Rechenlast der Oberfläche)."""
import os
import signal
import socket
import sys
import tempfile
import threading
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-haenger-")
os.environ["TM_KEIN_JACK_SUCHEN"] = "1"
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand", TM_TON_PID=TMP + "/ton.pid",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_WAECHTER_NUR_MELDEN="1")

import ansichten  # noqa: E402
import modell as M  # noqa: E402
os.environ["TM_KEINE_BERICHTE"] = "1"
import tekk  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


# ein „Tasten-Helfer“, der nie liest: sein Socket läuft voll
stumm = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
stumm.bind(TMP + "/tasten.sock")
app = tekk.App()
pausen = []


def messen(stop):
    letzte, vorher = app.bilder, time.monotonic()
    while not stop.is_set():
        time.sleep(0.02)
        if app.bilder != letzte:
            letzte, vorher = app.bilder, time.monotonic()
        pausen.append(time.monotonic() - vorher)


def laengste():
    p = max(pausen) if pausen else 0.0
    del pausen[:]
    return p


def ablauf():
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        s.setblocking(False)
        t0 = time.time()
        while not (app.ton.bereit and app.werk[0] >= 1.0) and time.time() - t0 < 90:
            time.sleep(0.1)
        pruef(app.ton.bereit, "Ton-Maschine läuft")
        time.sleep(0.5)
        app.play(True)
        time.sleep(1.0)
        laengste()

        print("LED-Socket voll (Helfer liest nicht)")
        for i in range(1500):                              # viel mehr LED-Wechsel, als je in einen Socket passen
            app.led_alt.clear()
            app.leds()
        time.sleep(1.0)
        pruef(laengste() < 0.5, "Oberfläche läuft weiter, obwohl niemand die LED-Meldungen abholt")

        print("Flut von Tasten- und Regler-Meldungen")
        ende, gesendet = time.time() + 4.0, 0
        namen = [x for reihe in tekk.ST.RASTER for x in reihe]
        while time.time() < ende:
            for i in range(300):
                try:
                    s.sendto((f"D {i % 4} {1 if i % 2 else -1}" if i % 3 else f"T {namen[i % 20]} {i // 20 % 2} 0").encode(), TMP + "/ui.sock")
                    gesendet += 1
                except OSError:
                    break
            time.sleep(0.002)
        time.sleep(1.5)
        app.liste, app.hilfe, app.halt = None, False, None
        pause = laengste()
        pruef(pause < 1.0 and gesendet > 800, f"{gesendet} Meldungen in 4 s geflutet: längste Bild-Pause {pause:.2f} s")

        print("Ton-Maschine bleibt stehen")
        pid = app.ton.proc.pid
        os.kill(pid, signal.SIGSTOP)
        t_stopp = time.monotonic()
        for i in range(400):                               # währenddessen kräftig bedienen: nichts darf blockieren
            app.spur_aendern(i % 8, "cut", wert=(i % 100) / 100)
        # „kurz“ heißt: deutlich unter der Neustart-Grenze der Oberfläche (4 s ohne Lebenszeichen). Fest 2 s schlafen
        # plus 400 Befehle reichte auf einem langsamen CI-Rechner manchmal bis an die Grenze (Zeit-Wettlauf).
        time.sleep(max(0.0, 1.5 - (time.monotonic() - t_stopp)))
        wartend = len(app.ton.wartend)
        os.kill(pid, signal.SIGCONT)
        print(f"   (Maschine stand {time.monotonic() - t_stopp:.2f} s)")
        time.sleep(1.5)
        pruef(laengste() < 0.5, "Oberfläche läuft weiter, während die Maschine steht")
        pruef(app.ton.proc.pid == pid and not app.ton.wartend, f"kurzer Stillstand: {wartend} Befehle haben gewartet und sind danach angekommen")
        os.kill(pid, signal.SIGSTOP)
        t0 = time.time()

        def jetzige_pid():
            p_ = app.ton.proc                              # einmal lesen: der Oberflächen-Faden tauscht proc gerade aus
            return p_.pid if p_ is not None else None
        # Zwischen beenden_hart() (proc = None) und starten() (neuer proc) ist proc kurz None. Die alte Schleife brach
        # genau dann ab und meldete „langer Stillstand: nicht neu gestartet“ (wackelig in der CI). Jetzt: warten, bis es
        # einen NEUEN Prozess gibt.
        while jetzige_pid() in (None, pid) and time.time() - t0 < 12:
            time.sleep(0.1)
        neu_pid = jetzige_pid()
        pruef(neu_pid not in (None, pid), f"langer Stillstand: Maschine nach {time.time() - t0:.1f} s neu gestartet")
        t0 = time.time()
        while not app.ton.bereit and time.time() - t0 < 30:
            time.sleep(0.1)
        time.sleep(1.0)
        app.play(True)
        time.sleep(1.5)
        pruef(app.ton.bereit and app.spielt(), "… das Projekt ist wieder drin und sie spielt")
        pruef(laengste() < 1.5, "Oberfläche lief dabei durch")

        print("Laufende Maschine übernehmen (wie nach einem Neustart der Oberfläche)")
        zweite = tekk.Ton()
        pruef(zweite.fremd_pid == neu_pid and zweite.proc is None, "eine zweite Oberfläche übernimmt die laufende Maschine statt eine neue zu starten")
        zweite.zu()

        print("Bildzeit je Ansicht (bei laufender Musik)")
        for a, name, _ in M.ANSICHTEN:
            app.ansicht = a
            time.sleep(0.3)
            n0, t0 = app.bilder, time.time()
            time.sleep(1.5)
            z = app.zeichen_ms
            pruef(z < 20, f"{name}: {z:.1f} ms je Bild ({(app.bilder - n0) / (time.time() - t0):.0f} Bilder/s)")
        app.ansicht = "raster"
        app.taste("STOP", True)
        app.eingabe_zeit = 0
        time.sleep(1.0)
        n0, t0 = app.bilder, time.time()
        time.sleep(2.0)
        pruef((app.bilder - n0) / (time.time() - t0) < 12, f"in Ruhe nur {(app.bilder - n0) / (time.time() - t0):.0f} Bilder/s")

        print("Echter Hänger → Wächter")
        echt = ansichten.zeichnen

        def haengt(a):
            ansichten.zeichnen = echt
            time.sleep(8.5)
        ansichten.zeichnen = haengt
        time.sleep(10.5)
        log = open(tekk.HAENGER, encoding="utf-8").read() if os.path.exists(tekk.HAENGER) else ""
        pruef(app.haenger == 1 and "haengt" in log and "Oberfläche hing" in log, "Wächter bemerkt den Hänger und schreibt die Stelle nach haenger.log")
    except Exception as e:
        import traceback
        traceback.print_exc()
        fehler.append(repr(e))
    finally:
        app.laeuft = False


# Zeichenzeit mitmessen
_echt = ansichten.zeichnen
app.zeichen_ms = 0.0


def gemessen(a):
    t0 = time.perf_counter()
    ansichten.zeichnen.__wrapped__(a) if hasattr(ansichten.zeichnen, "__wrapped__") else _echt(a)
    a.zeichen_ms = a.zeichen_ms * 0.9 + 0.1 * (time.perf_counter() - t0) * 1000


stop = threading.Event()
threading.Thread(target=messen, args=(stop,), daemon=True).start()
threading.Thread(target=ablauf, daemon=True).start()
_bild = app.bild


def bild(mod):
    t0 = time.perf_counter()
    _bild(mod)
    app.zeichen_ms = app.zeichen_ms * 0.9 + 0.1 * (time.perf_counter() - t0) * 1000


app.bild = bild
app.lauf()
stop.set()
print()
if fehler:
    print(f"{len(fehler)} Fehler:", *fehler, sep="\n  ")
    sys.exit(1)
print("Hänger-Test: alles in Ordnung")
