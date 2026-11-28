#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dauerlauf: so wie man wirklich damit spielt – Musik läuft, immer wieder würfeln, Muster und Variationen
durchschalten, an Reglern drehen. Dabei wird gemessen, ob sich etwas aufstaut: Speicher, Fäden, offene Dateien,
Rechenzeit der Ton-Maschine, Aussetzer – und ob die Ton-Maschine je neu gestartet werden musste.
Braucht jackd (Treiber „dummy“).   python3 tests/dauer_test.py [würfe=150] [saat=1]"""
import os
import random
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-dauer-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand", TM_TON_PID=TMP + "/ton.pid",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1", TM_KEINE_BERICHTE="1", TM_DIN="/dev/null/nichts")
WUERFE = int(sys.argv[1]) if len(sys.argv) > 1 else 150
r = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
BLOCK = os.environ.get("TM_TEST_BLOCK", "256")

subprocess.call(["pkill", "-x", "jackd"])
time.sleep(0.4)
jackd = subprocess.Popen(["jackd", "-d", "dummy", "-r", "48000", "-p", BLOCK], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)

import pygame  # noqa: E402

import ansichten  # noqa: E402
import generator  # noqa: E402
import modell as M  # noqa: E402
import tekk  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


def stand(pid):
    try:
        with open(f"/proc/{pid}/status") as f:
            s = dict(z.split(":", 1) for z in f.read().splitlines() if ":" in z)
        return int(s["VmRSS"].split()[0]) / 1024.0, int(s["Threads"]), len(os.listdir(f"/proc/{pid}/fd"))
    except (OSError, KeyError, ValueError):
        return 0.0, 0, 0


app = tekk.App()
starts = [0]
_alt = tekk.Ton.starten


def zaehl(self):
    starts[0] += 1
    return _alt(self)


tekk.Ton.starten = zaehl


def runden(sek):
    t0 = time.monotonic()
    while time.monotonic() - t0 < sek:
        app.meldungen()
        app.ereignisse()
        app.schritt_zeit()
        ansichten.zeichnen(app)
        pygame.display.flip()
        time.sleep(0.02)


runden(1.0)
t0 = time.monotonic()
while time.monotonic() - t0 < 60 and not (app.ton.z and app.ton.z[63] >= 1.0):
    runden(0.3)
pruef(bool(app.ton.z) and app.ton.z[68] == 1, "Ton läuft über JACK, Klänge gebaut")
app.wuerfeln()
app.ton.cmd(c="play", an=1)
runden(2.0)
ton_pid = app.ton.proc.pid
mess = []
last_max = 0.0
for i in range(WUERFE):
    app.wuerfeln(r.choice(generator.STIL_NAMEN))
    runden(0.25)
    for _ in range(r.randint(2, 6)):                            # Muster/Variationen durchschalten, drehen
        w = r.random()
        if w < 0.6:
            app.muster_wahl(r.randrange(12))
        elif w < 0.8:
            app.ton.cmd(c="g", k="filter", v=r.random())
        else:
            app.ton.cmd(c="p", t=r.randrange(8), k=M.PI["cut"], v=r.random())
        runden(0.12)
    z = app.ton.z
    last_max = max(last_max, z[67] if z else 0)
    if i % 10 == 0 or i == WUERFE - 1:
        m = stand(app.ton.proc.pid if app.ton.proc else 0) + stand(os.getpid()) + stand(jackd.pid)
        mess.append(m)
        print(f"  Wurf {i:4d}: Ton {m[0]:6.1f} MB {m[1]:3d} Fäden {m[2]:3d} Dateien · Oberfläche {m[3]:6.1f} MB {m[4]:2d} F {m[5]:3d} D · "
              f"JACK {m[6]:5.1f} MB · Last {z[67] * 100 if z else -1:.0f} % · Aussetzer {z[66] if z else -1} · Neustarts {starts[0]}", flush=True)
    if app.ton.proc is None or app.ton.proc.pid != ton_pid:
        break
z = app.ton.z
pruef(starts[0] == 0 and app.ton.proc is not None and app.ton.proc.pid == ton_pid, f"Ton-Maschine lief durch ({starts[0]} Neustarts)")
pruef(jackd.poll() is None, "JACK lebt noch")
a, e = mess[1 if len(mess) > 2 else 0], mess[-1]
pruef(e[1] <= a[1] + 3 and e[2] <= a[2] + 4, f"Ton-Maschine: Fäden {a[1]} → {e[1]}, offene Dateien {a[2]} → {e[2]}")
pruef(e[4] <= a[4] + 2 and e[5] <= a[5] + 4, f"Oberfläche: Fäden {a[4]} → {e[4]}, offene Dateien {a[5]} → {e[5]}")
pruef(e[0] < 420 and e[3] < a[3] + 80, f"Speicher: Ton {a[0]:.0f} → {e[0]:.0f} MB · Oberfläche {a[3]:.0f} → {e[3]:.0f} MB")
pruef(bool(z) and z[68] == 1, "am Ende immer noch Ton über JACK")
try:
    print("  ton.log:", open(os.path.join(TMP, "ton.log")).read().strip().replace("\n", " ¦ ")[-500:])
except OSError:
    pass
app.ton.ende()
jackd.kill()
pygame.quit()
print("Dauerlauf:", "alles in Ordnung" if not fehler else f"{len(fehler)} FEHLER")
os._exit(1 if fehler else 0)
