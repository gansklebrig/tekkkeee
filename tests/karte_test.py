#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Die SD-Karte steht (Schreiben dauert Sekunden): Speichern darf die Oberfläche trotzdem keinen Augenblick aufhalten."""
import json
import os
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-karte-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_KEINE_BERICHTE="1")
import tekk  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


echt = os.fsync
tekk.os.fsync = lambda fd: (time.sleep(2.5), echt(fd))          # die Karte braucht 2,5 s je Datei
ziel = os.path.join(TMP, "a", "stand.json")
t0 = time.monotonic()
for i in range(50):                                              # 50-mal „speichern“ kurz hintereinander
    tekk.spaeter_schreiben(ziel, json.dumps({"n": i}), sync=True)
    tekk.json_speichern(os.path.join(TMP, "einst.json"), {"n": i})
d = time.monotonic() - t0
pruef(d < 0.2, f"100 Speicher-Aufträge halten die Oberfläche {d * 1000:.0f} ms auf (die Karte bräuchte 125 s)")
pruef(not tekk.schreiben_abwarten(0.3), "die Karte schreibt derweil im Hintergrund")
pruef(tekk.schreiben_abwarten(12.0), "… und wird fertig")
pruef(json.load(open(ziel))["n"] == 49 and json.load(open(os.path.join(TMP, "einst.json")))["n"] == 49, "auf der Karte liegt jeweils der neueste Stand")
pruef(not os.path.exists(ziel + ".neu"), "keine halben Dateien")
pruef(tekk.schreib_stand["laengste"] >= 2.4, f"die Wartezeit der Karte wird gemessen ({tekk.schreib_stand['laengste']:.1f} s)")
print("Karten-Test:", "alles in Ordnung" if not fehler else f"{len(fehler)} FEHLER")
os._exit(1 if fehler else 0)
