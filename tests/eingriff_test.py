#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Eingreifen, während ein Würfel-Übergang läuft – und Variationen wählen.

1. Mitten im Übergang Lautstärke, Stumm, Klang, Filter, Tempo und Variation ändern und einen Live-Effekt halten:
   nach dem Ende des Übergangs ist nichts zurückgesprungen (die Ton-Maschine hat genau den Stand des Nutzers).
2. Variation wählen, während die Musik steht: sie startet genau mit dieser Variation.
3. Variation wählen, dann Play: es beginnt dort, die Lied-Kette läuft von dort weiter (auch wenn die Variation nicht in
   der Kette steht). Zweimal STOP: wieder vom Anfang der Kette."""
import json
import os
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-eingriff-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock", TM_KEIN_JACK_SUCHEN="1",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand", TM_TON_PID=TMP + "/ton.pid",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1", TM_KEINE_BERICHTE="1", TM_DIN="/dev/null/nichts")
import pygame  # noqa: E402

import ansichten  # noqa: E402
import fern  # noqa: E402
import generator  # noqa: E402
import modell as M  # noqa: E402
import tekk  # noqa: E402
import wechsel  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


app = tekk.App()
stand = {}
verlauf = []                                                    # (Zeit, Schlüssel, Wert) – alles, was zur Ton-Maschine ging
_cmd = app.ton.cmd


def schluessel(k):
    c = k.get("c")
    if c == "g":
        return ("g", k["k"] if isinstance(k["k"], str) else M.G[int(k["k"])])
    if c == "p":
        return ("p", k["t"], k["k"])
    return None


def cmd(**k):
    s = schluessel(k)
    if s:
        stand[s] = k.get("v")
        verlauf.append((time.monotonic(), s, k.get("v")))
    return _cmd(**k)


app.ton.cmd = cmd


def runden(sek, bis=None):
    t0 = time.monotonic()
    while time.monotonic() - t0 < sek:
        app.meldungen()
        app.ereignisse()
        app.schritt_zeit()
        ansichten.zeichnen(app)
        pygame.display.flip()
        time.sleep(0.01)
        if bis and bis():
            return True
    return bis is None


def p_stand(t, k):
    return stand.get(("p", t, M.PI[k]))


t0 = time.monotonic()
while time.monotonic() - t0 < 60 and not (app.ton.z and app.ton.z[63] >= 1.0):
    runden(0.3)
app.e["lied"] = False

# ---------------------------------------------------------------- 1. Eingriffe während des Übergangs
print("Eingriffe während des Würfel-Übergangs")
for i, art in enumerate(["abbau", "morph", "tunnel", "fluss", "schicht", "break", "aufbau", "kaskade"]):
    app.projekt = generator.erzeugen("Techno", saat=20 + i)
    app.alles_senden()
    app.play(True)
    runden(1.2)
    alt = app.projekt
    app.projekt = generator.erzeugen("Tekk", projekt=alt, saat=40 + i)
    wechsel.starten(app, alt, art)
    pruef(app.wue is not None, f"{art}: Übergang läuft")
    runden(0.8)
    p = app.projekt
    b0 = float(p["spuren"][3]["p"]["vol"])
    ziel_vol = 0.3 if abs(b0 - 0.3) > 0.1 else 0.6
    gb0 = float(p["g"]["vol"])
    seit = time.monotonic()
    app.spur_aendern(3, "vol", wert=ziel_vol)                  # Lautstärke einer Spur
    app.glob_aendern("filter", wert=0.37)                       # Summen-Filter
    app.glob_aendern("vol", wert=0.64)                          # Gesamt-Lautstärke
    app.stumm(6)                                                 # Stumm
    stumm6 = p["spuren"][6]["p"]["mute"]
    app.solo(1)
    app.spur_aendern(4, "cut", wert=0.41)                       # Klang
    app.spur_aendern(5, "tune", wert=float(p["spuren"][5]["p"]["tune"]) + 2)
    app.glob_aendern("bpm", wert=133)                           # Tempo
    if i % 2 == 0:
        app.effekt("zerre", True)                               # ein gehaltener Live-Effekt
    m_wahl = next(m for m in range(M.NPAT) if not M.muster_leer(p["muster"][m]) and m != p["akt"])
    if i % 3 == 1:
        app.variation_waehlen(m_wahl)                           # Variation mitten im Übergang
    ok = runden(90, lambda: app.wue is None)
    runden(0.6)
    pruef(ok, f"   der Übergang ist durch ({wechsel.NAMEN[art].split(' – ')[0]})")
    falsch = []
    for k_, soll in (("vol", ziel_vol),):
        if abs(float(p_stand(3, k_)) - soll) > 1e-4:
            falsch.append((k_, soll, p_stand(3, k_)))
    if abs(float(p_stand(4, "cut")) - 0.41) > 1e-4:
        falsch.append(("cut", 0.41, p_stand(4, "cut")))
    if abs(float(p_stand(5, "tune")) - float(p["spuren"][5]["p"]["tune"])) > 1e-4:
        falsch.append(("tune", p["spuren"][5]["p"]["tune"], p_stand(5, "tune")))
    if int(float(p_stand(6, "mute"))) != int(stumm6):
        falsch.append(("mute", stumm6, p_stand(6, "mute")))
    for k_, soll in (("filter", 0.37), ("vol", 0.64), ("bpm", 133)):
        if abs(float(stand.get(("g", k_))) - soll) > 1e-4:
            falsch.append((k_, soll, stand.get(("g", k_))))
    if int(stand.get(("g", "solomask"), 0)) != app.solo_maske:
        falsch.append(("solo", app.solo_maske, stand.get(("g", "solomask"))))
    if i % 2 == 0 and float(stand.get(("g", "drive"))) < 0.8 - 1e-6:
        falsch.append(("Zerre gehalten", ">= 0.8", stand.get(("g", "drive"))))
    pruef(not falsch, f"   nach dem Ende: Lautstärke, Stumm, Solo, Klang, Filter, Tempo{', gehaltene Zerre' if i % 2 == 0 else ''} unverändert {falsch[:3]}")
    pruef(abs(app.z[4] - 133) < 1.0, f"   das Tempo des Nutzers gilt: {app.z[4]:.0f} BPM")
    # nach dem Eingriff kein Rücksprung auf den alten Zielwert der Lautstärke
    zurueck_ = [v for z_, s_, v in verlauf if z_ > seit and s_ == ("p", 3, M.PI["vol"]) and abs(float(v) - b0) < 1e-6 and abs(b0 - ziel_vol) > 0.05]
    gesamt_ = [v for z_, s_, v in verlauf if z_ > seit and s_ == ("g", "vol") and abs(float(v) - gb0) < 1e-6 and abs(gb0 - 0.64) > 0.05]
    pruef(not zurueck_ and not gesamt_, f"   kein Rücksprung auf die Werte des Würfels unterwegs {zurueck_[:2]} {gesamt_[:2]}")
    if i % 3 == 1:
        runden(6, lambda: int(app.z[2]) == m_wahl)
        pruef(app.projekt["akt"] == m_wahl and int(app.z[2]) == m_wahl, f"   die mitten im Übergang gewählte Variation {M.MUSTER_NAMEN[m_wahl]} bleibt")
    if i % 2 == 0:
        app.effekt("zerre", False)
        runden(0.2)
        pruef(abs(float(stand.get(("g", "drive"))) - float(p["g"]["drive"])) < 1e-4, "   Zerre losgelassen: wieder der eigene Wert des Tracks")
    app.solo(1)
    app.panik()
    runden(0.6)

# ---------------------------------------------------------------- 2. Variation wählen im Stillstand startet sie
print("Variation wählen, während die Musik steht")
app.projekt = generator.erzeugen("Tekk", saat=77)
app.projekt["g"]["bpm"] = 200
app.alles_senden()
app.e["lied"] = False
runden(0.6)
pruef(not app.spielt(), "steht")
gefuellt = [m for m in range(M.NPAT) if not M.muster_leer(app.projekt["muster"][m])]
m1 = gefuellt[min(2, len(gefuellt) - 1)]
app.variation_waehlen(m1)
runden(3, lambda: app.spielt())
runden(0.5)
pruef(app.spielt() and int(app.z[2]) == m1, f"Variation {M.MUSTER_NAMEN[m1]} antippen: spielt sofort genau diese ({M.MUSTER_NAMEN[int(app.z[2])]})")
app.panik()
runden(0.5)
fern.ausfuehren(app, {"c": "muster", "v": gefuellt[0]})
runden(3, lambda: app.spielt())
runden(0.5)
pruef(app.spielt() and int(app.z[2]) == gefuellt[0], "vom Handy: ebenso")
app.panik()
runden(0.5)

# ---------------------------------------------------------------- 3. Play nach Auswahl: dort beginnen, Kette läuft weiter
print("Play nach Auswahl (Lied-Kette an)")
app.e["lied"] = True
p = app.projekt
kette = [m for m in gefuellt[:4]]
while len(kette) < 4:
    kette.append(kette[-1])
p["kette"], p["kette_n"] = kette, [1] * len(kette)
for m in range(M.NPAT):                                         # kurze Muster, damit die Kette im Test schnell weiterzählt
    if not M.muster_leer(p["muster"][m]):
        p["muster"][m]["len"] = 16
app.alles_senden()
runden(0.5)
pos = 2 if kette[2] not in kette[:2] else next(i for i in range(len(kette)) if kette[i] not in kette[:i])
app.muster_wahl(kette[pos])                                     # wählen (Pfeile/Regler: nur vormerken) …
runden(0.3)
pruef(not app.spielt(), "gewählt, ohne zu starten")
app.play()                                                      # … dann Play
runden(2, lambda: app.spielt())
runden(0.4)
pruef(int(app.z[2]) == kette[pos] and app.kette_pos == pos, f"Play beginnt bei der gewählten {M.MUSTER_NAMEN[kette[pos]]} (Ketten-Stelle {pos + 1}), nicht am Anfang")
nach = kette[(pos + 1) % len(kette)]
runden(12, lambda: app.kette_pos == (pos + 1) % len(kette) and int(app.z[2]) == nach)
pruef(app.kette_pos == (pos + 1) % len(kette) and int(app.z[2]) == nach, f"die Kette läuft von dort weiter → {M.MUSTER_NAMEN[nach]}")
app.panik()
runden(0.3)
app.panik()                                                     # zweimal STOP
runden(0.3)
app.play()
runden(2, lambda: app.spielt())
runden(0.4)
pruef(app.kette_pos == 0 and int(app.z[2]) == kette[0], "zweimal STOP, dann Play: wieder vom Anfang der Kette")
app.panik()
runden(0.5)
# eine Variation, die nicht in der Kette steht (eigene auf D2): einmal spielen, dann geht die Kette weiter
frei = 13
p["muster"][frei] = json.loads(json.dumps(p["muster"][kette[0]]))
app.muster_senden(m=frei)
app.variation_waehlen(frei)
runden(2, lambda: app.spielt())
runden(0.4)
pruef(app.spielt() and int(app.z[2]) == frei, "eine Variation außerhalb der Kette antippen: spielt sie")
runden(12, lambda: int(app.z[2]) != frei)
pruef(int(app.z[2]) in kette and app.kette_pos >= 0, f"danach geht die Kette weiter ({M.MUSTER_NAMEN[int(app.z[2])]})")
app.panik()
app.ton.ende()
pygame.quit()
print("Eingriffe und Variationen:", "alles in Ordnung" if not fehler else f"{len(fehler)} FEHLER")
os._exit(1 if fehler else 0)
