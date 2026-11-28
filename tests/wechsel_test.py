#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Würfeln mit Übergang: jede Art einmal ganz durchlaufen lassen (und mittendrin abbrechen) – am Ende muss die
Ton-Maschine exakt den neuen Track haben: jeder Regler, jeder Schritt, Tempo, Tonart. Geprüft wird das an allen
Befehlen, die zur Ton-Maschine gegangen sind (der jeweils letzte Wert zählt)."""
import os
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-wechsel-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock", TM_KEIN_JACK_SUCHEN="1",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand", TM_TON_PID=TMP + "/ton.pid",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1", TM_KEINE_BERICHTE="1", TM_DIN="/dev/null/nichts")
import pygame  # noqa: E402

import ansichten  # noqa: E402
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
_cmd = app.ton.cmd


def schluessel(k):
    c = k.get("c")
    if c == "g":
        return ("g", k["k"] if isinstance(k["k"], str) else M.G[int(k["k"])])
    if c == "p":
        return ("p", k["t"], k["k"])
    if c in ("schritte", "tlen"):
        return (c, k["m"], k["t"])
    if c == "len":
        return (c, k["m"])
    return None


def cmd(**k):
    s = schluessel(k)
    if s:
        stand[s] = k.get("v", k.get("d"))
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


def stimmt():
    falsch = []
    for b in M.befehle(app.projekt):
        s = schluessel(b)
        if s is None:
            continue
        soll, ist = b.get("v", b.get("d")), stand.get(s)
        if ist is None or (isinstance(soll, str) and soll != ist) or (not isinstance(soll, str) and abs(float(soll) - float(ist)) > 1e-4):
            falsch.append((s, soll, ist))
    for k in ("stutter", "breakmask", "build", "transpose"):
        if abs(float(stand.get(("g", k), 0))) > 1e-6:
            falsch.append((k, 0, stand.get(("g", k))))
    return falsch


t0 = time.monotonic()
while time.monotonic() - t0 < 60 and not (app.ton.z and app.ton.z[63] >= 1.0):
    runden(0.3)
app.wuerfeln("Tekk")
app.ton.cmd(c="play", an=1)
runden(1.5)
pruef(app.spielt(), "Musik läuft")
STILE = ["Psytrance", "Ambient-Techno", "Hardtekk", "Acid", "Dark Psy", "Techno", "Tekk", "Hi-Tech", "Psycore", "Synthwave", "Darkwave"]
for i, art in enumerate(["schicht", "filter", "break", "duenn", "echo", "schnitt", "schicht", "treppe", "bremse", "trommeln", "melodie", "leiter"]):
    alt = app.projekt
    app.merken()
    import generator
    app.projekt = generator.erzeugen(STILE[i % len(STILE)], projekt=app.projekt, saat=100 + i)
    wechsel.starten(app, alt, art)
    ende = app.wue["ende"]
    mitte = False
    t1 = time.monotonic()
    ok = runden(40, lambda: app.wue is None)
    dauer = time.monotonic() - t1
    runden(0.4)
    f = stimmt()
    pruef(ok and not f and app.spielt() and dauer > 0.3, f"{wechsel.NAMEN[art]}: {ende} Takte, {dauer:.1f} s, danach steht der neue Track vollständig {f[:3] if f else ''}")
    pruef(abs(app.z[4] - app.projekt["g"]["bpm"]) < 0.6, f"   Tempo angekommen: {app.z[4]:.0f} BPM")
# eigene Variation auf D2 spielt – die gibt es im neuen Track nicht: es darf nicht still werden
app.projekt["muster"][13] = __import__("json").loads(__import__("json").dumps(app.projekt["muster"][2]))
app.muster_senden(m=13)
app.muster_wahl(13)
runden(6, lambda: int(app.z[2]) == 13)
pruef(int(app.z[2]) == 13, "spielt die eigene Variation D2")
alt = app.projekt
app.projekt = generator.erzeugen("Techno", projekt=app.projekt, saat=555)
wechsel.starten(app, alt, "schnitt")
runden(30, lambda: app.wue is None)
runden(3.0)
pruef(app.spielt() and not M.muster_leer(app.projekt["muster"][int(app.z[2])]), f"nach dem Würfeln von D2 aus spielt ein gefülltes Muster ({M.MUSTER_NAMEN[int(app.z[2])]})")
# abbrechen: mitten im Übergang nochmal würfeln, anhalten, laden
arten = set()
for i in range(12):
    app.wuerfeln(STILE[i % len(STILE)])
    if app.wue:
        arten.add(app.wue["art"])
    runden(0.4 + 0.3 * (i % 4))
runden(40, lambda: app.wue is None)
pruef(app.wue is None and not stimmt(), f"zwölfmal schnell hintereinander gewürfelt: am Ende steht der letzte Track vollständig ({len(arten)} verschiedene Arten)")
pruef(len(arten) >= 4, "die Art wechselt")
app.wuerfeln("Tekk")
runden(0.5)
app.play(False)
runden(1.0)
pruef(app.wue is None and not stimmt(), f"Stop mitten im Übergang: der neue Track ist sofort vollständig da {app.wue and app.wue['art']} {stimmt()[:3]} spielt={app.z[0]}")
app.play(True)
runden(1.0)
app.wuerfeln("Acid")
runden(0.4)
app.zurueck()
runden(0.5)
pruef(app.wue is None and not stimmt(), "Rückgängig mitten im Übergang: der alte Track ist vollständig zurück")
app.e["wuerfel_ueb"] = False
app.wuerfeln("Techno")
pruef(app.wue is None and not stimmt(), "ausgeschaltet: sofort umschalten wie früher")
app.ton.ende()
pygame.quit()
print("Würfel-Übergang:", "alles in Ordnung" if not fehler else f"{len(fehler)} FEHLER")
os._exit(1 if fehler else 0)
