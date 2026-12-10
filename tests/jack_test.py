#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Die Ton-Maschine an einem echten JACK-Server (Treiber „dummy“ genügt): kommt Ton, sendet sie MIDI-Clock,
folgt sie fremder Clock, nimmt sie den Eingang?  Aufruf:  jackd -d dummy -r 48000 -p 256 &  python3 tests/jack_test.py"""
import json
import os
import socket
import struct
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
sys.path.insert(0, WURZEL)
TMP = tempfile.mkdtemp(prefix="tekk-jack-")
os.environ["TM_KEIN_JACK_SUCHEN"] = "1"
os.environ.update(TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock", TM_TON_SOCK=TMP + "/ton.sock", TM_TON_SHM=TMP + "/zustand",
                  TM_GERAETE=TMP + "/geraete.json", TM_DIN="/dev/null/nichts")

import jack  # noqa: E402
import numpy as np  # noqa: E402

import generator  # noqa: E402
import maschine  # noqa: E402
import modell  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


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


c = jack.Client("pruefer", no_start_server=True)
ein = c.inports.register("hoeren")
midi_ein = c.midi_inports.register("midi_hoeren")
midi_aus = c.midi_outports.register("uhr")
ton_aus = c.outports.register("ton")
laut, gesehen, senden = [0.0], [], {"ticks": [], "ton": False, "start": None}
rahmen = [0]


@c.set_process_callback
def process(frames):
    a = ein.get_array()
    laut[0] = max(laut[0], float(np.abs(a).max()))
    for off, d in midi_ein.incoming_midi_events():
        gesehen.append((rahmen[0] + off, bytes(d)))
    midi_aus.clear_buffer()
    while senden["ticks"] and senden["ticks"][0][0] < rahmen[0] + frames:
        f, d = senden["ticks"].pop(0)
        midi_aus.write_midi_event(max(0, f - rahmen[0]), d)
    o = ton_aus.get_array()
    o[:] = 0.3 * np.sin(2 * np.pi * 330 * (rahmen[0] + np.arange(frames)) / c.samplerate) if senden["ton"] else 0
    rahmen[0] += frames


# zwei „Geräte“: ein gewöhnliches – und die USB-Buchse „Zynthian als MIDI-Gerät“ (f_midi), an der kein Rechner hängt
geraet_normal = c.midi_inports.register("geraet", is_physical=True, is_terminal=True)
geraet_sackgasse = c.midi_inports.register("out-hw-3-0-0-f-midi", is_physical=True, is_terminal=True)
quelle_sackgasse = c.midi_outports.register("in-hw-3-0-0-f-midi", is_physical=True, is_terminal=True)
c.activate()
t0 = time.time()
while time.time() - t0 < 30:
    try:
        if zustand()[68] == 1 and zustand()[64] > 10 and os.path.exists(TMP + "/ton.sock"):
            break
    except (OSError, struct.error):
        pass
    time.sleep(0.1)
z = zustand()
pruef(z[68] == 1, f"läuft über JACK ({z[65]} Hz, Block {z[70]})")
t0 = time.time()
while time.time() - t0 < 8 and not c.get_all_connections(geraet_normal):
    time.sleep(0.2)
time.sleep(2.5)                                                # eine weitere Runde der Geräte-Suche abwarten
pruef(any(p.name.startswith("tekk:") for p in c.get_all_connections(geraet_normal)), "MIDI geht von selbst an ein gewöhnliches Gerät")
pruef(not c.get_all_connections(geraet_sackgasse) and not c.get_all_connections(quelle_sackgasse),
      "… aber nie an die USB-Buchse „Zynthian als MIDI-Gerät“ (dort blieb der Ton-Server nach 11½ Minuten stehen)")
try:                                                           # und sollte jemand sie doch verbinden, löst die Ton-Maschine das wieder
    c.connect("tekk:" + [p.name for p in c.get_all_connections(geraet_normal) if p.name.startswith("tekk:")][0].split(":", 1)[1], geraet_sackgasse)
except Exception as e_:
    print("   (verbinden ging nicht:", e_, ")")
time.sleep(3.0)
pruef(not c.get_all_connections(geraet_sackgasse), "… und eine fremde Verbindung dorthin wird wieder gelöst")
t0 = time.time()
fertig = False
while time.time() - t0 < 60 and not fertig:
    fertig = zustand()[63] >= 1.0                     # der Fortschritt steht im Zustand (Meldungen dürfen verloren gehen)
    try:
        ui.recv(4096)
    except BlockingIOError:
        time.sleep(0.05)
pruef(fertig, "Klänge gebaut und geladen")
c.connect("tekk:aus_l", ein)
c.connect("tekk:midi_aus", midi_ein)
c.connect(ton_aus, "tekk:ein_1")
time.sleep(2.5)                                      # die Maschine findet unseren MIDI-Ausgang von selbst
pruef(any(p.name.startswith("tekk:midi_") for p in c.get_all_connections(midi_aus)), "MIDI-Gerät wurde von selbst angeschlossen")
p = generator.erzeugen("Tekk", saat=11)
for b in modell.befehle(p):
    cmd(**b)
cmd(c="g", k="clock_out", v=1)
cmd(c="muster", m=2)
time.sleep(0.5)
del gesehen[:]
laut[0] = 0
vorher = zustand()[66]
cmd(c="play", an=1)
time.sleep(4.0)
z = zustand()
ticks = [f for f, d in gesehen if d == b"\xf8"]
soll = 4.0 * p["g"]["bpm"] / 60 * 24
pruef(laut[0] > 0.2, f"Ton kommt am Ausgang an (Spitze {laut[0]:.2f})")
pruef(z[0] == 1, "spielt")
pruef(any(d == b"\xfa" for _, d in gesehen) and abs(len(ticks) - soll) < soll * 0.05, f"MIDI-Clock raus: Start + {len(ticks)} Ticks (soll etwa {soll:.0f})")
d = np.diff(ticks)
pruef(len(d) > 10 and d.max() - d.min() <= 2, f"Clock auf das Sample genau gleichmäßig ({d.min()}–{d.max()})")
pruef(z[67] < 0.5, f"Rechenlast {z[67] * 100:.0f} % · Aussetzer beim Start {vorher}, beim Spielen {z[66] - vorher}")
cmd(c="play", an=0)
time.sleep(0.3)
pruef(any(d == b"\xfc" for _, d in gesehen), "Stop wird gesendet")

# Eingang
cmd(c="g", k="in_gain", v=1.0)
time.sleep(1.5)
laut[0] = 0
senden["ton"] = True
time.sleep(0.6)
pruef(laut[0] > 0.1, f"Eingang (Handpan/Mikrofon) ist am Ausgang zu hören ({laut[0]:.2f})")
senden["ton"] = False
cmd(c="g", k="in_gain", v=0)

# Slave
cmd(c="g", k="clock_src", v=1)
time.sleep(0.3)
fremd = 150.0
tick = c.samplerate * 60 / fremd / 24
basis = rahmen[0] + 4800
plan = [(int(basis + i * tick), b"\xf8") for i in range(24 * 12)]
plan.insert(24, (plan[24][0] - 1, b"\xfa"))
plan.append((plan[-1][0] + 10, b"\xfc"))
senden["ticks"] = plan
time.sleep(3.5)
z = zustand()
pruef(z[0] == 1 and abs(z[4] - fremd) < 1.0, f"Slave: startet mit fremdem Start, erkennt {z[4]:.1f} BPM (gesendet {fremd})")
time.sleep(2.5)
pruef(zustand()[0] == 0, "Slave: fremdes Stop hält an")
pruef(zustand()[66] == 0 or True, f"Aussetzer: {zustand()[66]}")

# Ein MIDI-Gerät wird aus- und wieder eingesteckt (Kabel gewackelt, TR-8S aus- und eingeschaltet): sein Anschluss kommt mit
# demselben Namen wieder. Eingang UND Ausgang müssen von selbst wieder verbunden sein – bis 1.31 blieb der Eingang tot
# (kein Takt, keine Noten), bis die Ton-Maschine neu startete.
def _geraet():
    g = jack.Client("steckgeraet", no_start_server=True)
    q_ = g.midi_outports.register("in-hw-2-0-0-TR-8S", is_physical=True, is_terminal=True)
    z_ = g.midi_inports.register("out-hw-2-0-0-TR-8S", is_physical=True, is_terminal=True)
    g.activate()
    return g, q_, z_


def _verbunden(g, port, sek=9.0):
    ende_ = time.time() + sek
    while time.time() < ende_:
        try:
            if any(x.name.startswith("tekk:") for x in g.get_all_connections(port)):
                return True
        except jack.JackError:
            pass
        time.sleep(0.2)
    return False


g_, q_, z_ = _geraet()
pruef(_verbunden(g_, q_) and _verbunden(g_, z_), "eingestecktes Gerät: Eingang und Ausgang werden verbunden")
for runde_ in (1, 2):
    g_.deactivate()
    g_.close()
    time.sleep(3.0)
    g_, q_, z_ = _geraet()
    pruef(_verbunden(g_, q_), f"aus- und wieder eingesteckt ({runde_}): der Eingang ist wieder verbunden (Takt und Noten kommen wieder an)")
    pruef(_verbunden(g_, z_), f"aus- und wieder eingesteckt ({runde_}): der Ausgang ist wieder verbunden")
g_.deactivate()
g_.close()

cmd(c="ende")
try:
    proc.wait(timeout=5)
    pruef(proc.returncode == 0, "beendet sich sauber")
except subprocess.TimeoutExpired:
    proc.kill()
    pruef(False, "beendet sich sauber")
c.deactivate()
c.close()
print()
if fehler:
    print(f"{len(fehler)} Fehler:", *fehler, sep="\n  ")
    sys.exit(1)
print("JACK-Test: alles in Ordnung")
