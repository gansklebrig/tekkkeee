#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kostet das Party-Ruhebild Ton? Die echte Ton-Maschine spielt an einem JACK-Server (Treiber „dummy“ genügt), daneben
zeichnet dieser Prozess das Party-Ruhebild mit 12 Bildern je Sekunde (wie die Oberfläche) – gezählt werden die
Aussetzer der Ton-Maschine (z[66]) ohne und mit Ruhebild, dazu die Rechenlast des Kerns.

Aufruf:  jackd -d dummy -r 48000 -p 256 &   python3 tests/ruhebild_ton_test.py [Sekunden je Abschnitt] [800x480|1280x720]
(Startet selbst einen JACK-Server mit dem Treiber „dummy“, wenn keiner läuft.)"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
sys.path.insert(0, WURZEL)
TMP = tempfile.mkdtemp(prefix="tekk-ruhe-ton-")
DAUER = float(sys.argv[1]) if len(sys.argv) > 1 else 20.0
GROESSE = sys.argv[2] if len(sys.argv) > 2 else "1280x720"
os.environ["TM_KEIN_JACK_SUCHEN"] = "1"
os.environ.update(TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock", TM_TON_SOCK=TMP + "/ton.sock", TM_TON_SHM=TMP + "/zustand",
                  TM_GERAETE=TMP + "/geraete.json", TM_DIN="/dev/null/nichts", SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


jack_proc = None
if subprocess.run(["jack_lsp"], capture_output=True).returncode != 0:
    if not shutil.which("jackd"):
        print("Kein JACK-Server und kein jackd – Test übersprungen")
        sys.exit(0)
    # mit Echtzeit-Vorrang wie am Zynthian (geht nur mit Rechten dafür – sonst ohne)
    jack_proc = subprocess.Popen(["jackd", "-R", "-P", "70", "-d", "dummy", "-r", "48000", "-p", "256"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    if jack_proc.poll() is not None:
        jack_proc = subprocess.Popen(["jackd", "-d", "dummy", "-r", "48000", "-p", "256"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2.0)

import pygame  # noqa: E402

import bild as B  # noqa: E402
import generator  # noqa: E402
import maschine  # noqa: E402
import modell  # noqa: E402
import ruhebild as RB  # noqa: E402

ui = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
ui.bind(TMP + "/ui.sock")
ui.setblocking(False)
proc = subprocess.Popen([sys.executable, os.path.join(WURZEL, "maschine.py")])
sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)


def cmd(**k):
    sock.sendto(json.dumps(k).encode(), TMP + "/ton.sock")


def zustand():
    with open(TMP + "/zustand", "rb") as f:
        return maschine.ZUSTAND.unpack(f.read(maschine.ZUSTAND.size))


def leeren():
    try:
        while True:
            ui.recv(65536)
    except OSError:
        pass


t0 = time.time()
while not os.path.exists(TMP + "/zustand") and time.time() - t0 < 60:
    time.sleep(0.2)
time.sleep(1.0)
p = generator.erzeugen("Tekk", saat=11)
for b in modell.befehle(p):
    cmd(**b)
cmd(c="muster", m=2)
time.sleep(0.5)
cmd(c="play", an=1)
time.sleep(2.0)
pruef(zustand()[0] == 1, "die Ton-Maschine spielt")


def abschnitt(name, zeichnen):
    leeren()
    vorher = zustand()[66]
    lasten, zeiten = [], []
    ende = time.monotonic() + DAUER
    while time.monotonic() < ende:
        t_ = time.monotonic()
        if zeichnen:
            z = list(zustand())
            a = time.perf_counter()
            rb.zeichnen(s, t_, z)
            pygame.display.flip()
            zeiten.append((time.perf_counter() - a) * 1000)
        lasten.append(zustand()[67])
        leeren()
        time.sleep(max(0.0, 1 / 12 - (time.monotonic() - t_)))
    aus = zustand()[66] - vorher
    last = sum(lasten) / max(1, len(lasten))
    extra = f" · Zeichenzeit {sum(zeiten) / len(zeiten):.1f} ms im Mittel, höchstens {max(zeiten):.1f} ms" if zeiten else ""
    print(f"    {name}: {aus} Aussetzer in {DAUER:.0f} s · Kern-Last {last * 100:.0f} %{extra}", flush=True)
    return aus, last, zeiten


W, H = (int(v) for v in GROESSE.split("x"))
pygame.init()
s = pygame.display.set_mode((W, H))
B.massstab(W, H)
rb = RB.Ruhebild(saat=11)
for i in range(90):                                     # ruhig vorweg: alle Bildchen entstehen
    rb.zeichnen(s, time.monotonic(), list(zustand()))
    time.sleep(0.02)
rb.party_soll = True
print(f"Ton ohne Ruhebild, mit ruhigem und mit Party-Ruhebild ({W}×{H}, je {DAUER:.0f} s, zweimal abwechselnd)")
summe = {"ohne": 0, "ruhig": 0, "party": 0}
lasten = {"ohne": [], "ruhig": [], "party": []}
for runde_ in range(2):
    for art in ("ohne", "ruhig", "party"):
        rb.party_soll = art == "party"
        if art != "ohne":
            for i in range(40):                         # Übergang abwarten (nicht mitgezählt)
                rb.zeichnen(s, time.monotonic(), list(zustand()))
                time.sleep(1 / 12)
        a_, l_, _ = abschnitt({"ohne": "ohne Ruhebild", "ruhig": "ruhiges Ruhebild (Gans sitzt)", "party": "Party-Ruhebild"}[art], art != "ohne")
        summe[art] += a_
        lasten[art].append(l_)
        if art == "party":
            pruef(rb.party_f == 1.0, "die Party lief")
print(f"    zusammen: ohne {summe['ohne']} · ruhig {summe['ruhig']} · Party {summe['party']} Aussetzer")
pruef(summe["party"] <= max(summe["ohne"], summe["ruhig"]) + 2, f"die Party macht nicht mehr Aussetzer als ohne/ruhig ({summe['ohne']} / {summe['ruhig']} → {summe['party']})")
pruef(max(lasten["party"]) < max(lasten["ohne"]) + 0.10, "die Rechenlast des Kerns bleibt gleich")
pygame.image.save(s, os.path.join(TMP, "party-mit-ton.png"))

cmd(c="play", an=0)
cmd(c="ende")
try:
    proc.wait(timeout=5)
except subprocess.TimeoutExpired:
    proc.kill()
if jack_proc:
    jack_proc.terminate()
print()
if fehler:
    print(f"{len(fehler)} Fehler:", *fehler, sep="\n  ")
    sys.exit(1)
print("Ruhebild-Ton-Test: alles in Ordnung")
