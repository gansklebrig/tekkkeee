#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Der Ton-Server (JACK) verschwindet mitten im Lauf und kommt wieder: die Ton-Maschine muss das merken, sich beenden
(die Oberfläche startet sie neu), ohne JACK stumm weiterlaufen und – sobald JACK wieder da ist – von selbst zum Ton zurückkehren.
Braucht jackd (Treiber „dummy“). Der Test spielt die Rolle der Oberfläche: er startet die Maschine neu, wenn sie endet."""
import os
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
sys.path.insert(0, WURZEL)
TMP = tempfile.mkdtemp(prefix="tekk-jackweg-")
os.environ.update(TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock", TM_TON_SOCK=TMP + "/ton.sock", TM_TON_SHM=TMP + "/zustand", TM_TON_PID=TMP + "/ton.pid",
                  TM_GERAETE=TMP + "/geraete.json", TM_DIN="/dev/null/nichts")
import maschine  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


def jackd():
    return subprocess.Popen(["jackd", "-d", "dummy", "-r", "48000", "-p", "256"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def ton():
    return subprocess.Popen([sys.executable, os.path.join(WURZEL, "maschine.py")], stderr=subprocess.DEVNULL)


def backend(warten=20, soll=None):
    t0 = time.time()
    b = 0
    while time.time() - t0 < warten:
        try:
            with open(TMP + "/zustand", "rb") as f:
                z = maschine.ZUSTAND.unpack(f.read(maschine.ZUSTAND.size))
            b = z[68] if z[64] > 3 else 0
            if b and (soll is None or b == soll):
                return b
        except Exception:
            pass
        time.sleep(0.1)
    return b


subprocess.call(["pkill", "-x", "jackd"])
time.sleep(0.5)
j = jackd()
time.sleep(1.5)
p = ton()
pruef(backend(soll=1) == 1, "mit JACK: Ton läuft")
j.kill()
j.wait()
try:
    p.wait(timeout=12)
    pruef(True, "JACK verschwindet: die Ton-Maschine merkt es und beendet sich von selbst")
except subprocess.TimeoutExpired:
    pruef(False, "JACK verschwindet: die Ton-Maschine merkt es und beendet sich von selbst")
    p.kill()
os.remove(TMP + "/zustand")
p = ton()                                            # so startet die Oberfläche sie neu – JACK fehlt noch
pruef(backend(soll=2) == 2, "ohne JACK: läuft stumm weiter (Anzeige „kein Ton“)")
j = jackd()
try:
    p.wait(timeout=15)
    pruef(True, "JACK ist wieder da: die stumme Maschine beendet sich, damit sie mit Ton neu startet")
except subprocess.TimeoutExpired:
    pruef(False, "JACK ist wieder da: die stumme Maschine beendet sich, damit sie mit Ton neu startet")
    p.kill()
os.remove(TMP + "/zustand")
p = ton()
pruef(backend(soll=1) == 1, "… und der Ton ist zurück")
log = open(TMP + "/ton.log", encoding="utf-8").read() if os.path.exists(TMP + "/ton.log") else ""
pruef("JACK geht nicht" in log and "wieder da" in log and "läuft über JACK" in log, "ton.log hält fest, was passiert ist")
p.kill()
j.kill()
print()
if fehler:
    print(f"{len(fehler)} Fehler:", *fehler, sep="\n  ")
    sys.exit(1)
print("JACK-weg-Test: alles in Ordnung")
