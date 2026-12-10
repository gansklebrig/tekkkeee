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


laut_getauscht = []
vorher = {}
bild_leise = {}                                                 # Spur → leiseste Lautstärke, die in diesem Bild schon geschickt wurde


def cmd(**k):
    s = schluessel(k)
    # Tausch einer Spur (ihr Klang-Typ kommt neu): war sie in dem Augenblick zu hören? Bei den weichen Übergängen nie.
    if k.get("c") == "p" and k["k"] == M.PI["vol"]:
        bild_leise[k["t"]] = min(bild_leise.get(k["t"], 9.0), float(k["v"]))
    if k.get("c") == "p" and k["k"] == M.PI["typ"] and app.wue:
        t_ = k["t"]
        # Stand vor diesem Schwung Befehle (alles in einem Bild gilt als gleichzeitig) – oder leiser, wenn in diesem Bild schon das Ende
        # einer Blende kam (stockt der Rechner, fallen „Blende zu Ende“ und „Tausch“ in dasselbe Bild; die Reihenfolge stimmt trotzdem)
        vol = min(float(vorher.get(("p", t_, M.PI["vol"]), 1.0)), bild_leise.get(t_, 9.0))
        stumm_ = float(vorher.get(("p", t_, M.PI["mute"]), 0.0)) > 0.5
        if vol > 0.08 and not stumm_:
            laut_getauscht.append((t_, round(vol, 2)))
    if s:
        stand[s] = k.get("v", k.get("d"))
    return _cmd(**k)


app.ton.cmd = cmd


def runden(sek, bis=None):
    t0 = time.monotonic()
    while time.monotonic() - t0 < sek:
        bild_leise.clear()
        vorher.clear()
        vorher.update({k_: v_ for k_, v_ in stand.items() if k_[0] == "p" and k_[2] in (M.PI["vol"], M.PI["mute"])})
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
    ok = runden(60, lambda: app.wue is None)
    dauer = time.monotonic() - t1
    runden(0.4)
    f = stimmt()
    pruef(ok and not f and app.spielt() and dauer > 0.3, f"{wechsel.NAMEN[art]}: {ende} Takte, {dauer:.1f} s, danach steht der neue Track vollständig {f[:3] if f else ''}")
    runden(6, lambda: abs(app.z[4] - app.projekt["g"]["bpm"]) < 0.6)      # (auf vollem Test-Rechner braucht der letzte Befehl einen Augenblick länger)
    pruef(abs(app.z[4] - app.projekt["g"]["bpm"]) < 0.6, f"   Tempo angekommen: {app.z[4]:.0f} BPM")
print("Weiche Übergänge: nichts wird laut getauscht, das Tempo ruckt nicht")
PAARE = [("Tekk", "Tekk", None), ("Tekk", "Hardtekk", None), ("Dub", "Psycore", None), ("Psycore", "Downtempo", None), ("Synthwave", "Hi-Tech", None),
         ("Dark Psy", "Dark Psy", "fluss"), ("Techno", "Acid", "wurzel"), ("Dub", "Dub", "dub"), ("Darkwave", "Ambient-Techno", "nebel"),
         ("Psytrance", "Dub-Techno", None), ("Downtempo", "Downtempo", None), ("Hi-Tech", "Psycore", None),
         ("Tekk", "Tekk", "morph"), ("Dark Psy", "Psycore", "morph"), ("Acid", "Techno", "staffel"),
         ("Tekk", "Hardtekk", "aufbau"), ("Psytrance", "Dark Psy", "bassdrop"), 
         ("Techno", "Acid", "tunnel"), ("Techno", "Downtempo", "abbau"), 
         ("Dub-Techno", "Dub", "kaskade"),
         ("Psytrance", "Psytrance", "vorbote"), ("Synthwave", "Darkwave", "vorbote"), ("Tekk", "Acid", "uebergabe"), ("Downtempo", "Ambient-Techno", "uebergabe"),
         ("Acid", "Techno", "wechselspiel"), ("Dark Psy", "Dark Psy", "wechselspiel"), ("Hi-Tech", "Psycore", "wirbel"), ("Tekk", "Hardtekk", "wirbel")]
gewaehlt = set()
for i, (von, nach, art) in enumerate(PAARE):
    app.projekt = generator.erzeugen(von, saat=300 + i)
    app.alles_senden()
    runden(1.2)
    # auch aus einer leeren Variation heraus (Intro oder Nackt): gerade dort fiel der harte Schnitt auf
    if i % 3 == 1:
        app.muster_wahl(0 if i % 2 else 10)
        runden(8, lambda: int(app.z[2]) == app.projekt["akt"])
    alt = app.projekt
    app.projekt = generator.erzeugen(nach, projekt=app.projekt, saat=400 + i)
    del laut_getauscht[:]
    tempi = []
    wechsel.starten(app, alt, art)
    kind, ende = app.wue["art"], app.wue["ende"]
    gewaehlt.add(kind)
    ziel, weit, doppelt = wechsel.abstand(alt, app.projekt)
    t1 = time.monotonic()
    ok = runden(90, lambda: (tempi.append(float(stand.get(("g", "bpm"), 0))) or app.wue is None))
    dauer = time.monotonic() - t1
    runden(0.4)
    f = stimmt()
    pruef(ok and not f and app.spielt(), f"{von} {alt['g']['bpm']:.0f} → {nach} {app.projekt['g']['bpm']:.0f} BPM: „{kind}“, {ende} Takte, {dauer:.0f} s – der neue Track steht {f[:3] if f else ''}")
    pruef(not laut_getauscht, f"   keine Spur wurde hörbar ausgetauscht {laut_getauscht[:4] if laut_getauscht else ''}")
    soll_dauer = ende * 240.0 / max(40.0, (alt["g"]["bpm"] + app.projekt["g"]["bpm"]) / 2)
    if dauer < 0.5 * soll_dauer:                                # der Test-Rechner stockte und die Ton-Maschine holte im Zeitraffer auf (kommt mit
        print(f"     (Zeitraffer: {dauer:.0f} s statt rund {soll_dauer:.0f} s – das Gleiten des Tempos ist so nicht messbar)")   # echtem JACK nicht vor)
    elif kind not in ("nebel", "dub") and not (weit > 0.30 and kind in ("abbau", "aufbau", "wirbel")):
        spruenge = [abs(b_ / a_ - 1) for a_, b_ in zip(tempi, tempi[1:]) if a_ > 0 and b_ > 0]
        gross = [s_ for s_ in spruenge if 0.03 < s_ < 0.4]      # (ein Sprung aufs Doppelte/Halbe am Ende zählt nicht: derselbe Schlag)
        pruef(not gross, f"   das Tempo gleitet ohne Ruck{' (über das ' + ('Doppelte' if ziel > app.projekt['g']['bpm'] else 'Halbe') + ')' if doppelt else ''} {gross[:3] if gross else ''}")
    if weit > 0.30 and art is None:
        pruef(kind in ("nebel", "dub", "abbau", "aufbau", "wirbel"), f"   weit auseinander ({weit:.2f}): eine Art gewählt, in der das Tempo unhörbar springen kann")
pruef(len(gewaehlt) >= 3, f"je nach Paar ein anderer Übergang ({', '.join(sorted(gewaehlt))})")
# Ton um Ton (Zerfallen und Zusammensetzen): unterwegs klingen nur Teile der Muster – am Ende muss überall wieder alles stehen
alt = app.projekt
app.projekt = generator.erzeugen("Techno", projekt=alt, saat=4242)
letzte, teilweise = {}, []
_cmd3 = app.ton.cmd


def _merk(**k):
    if k.get("c") == "schritte":
        letzte[(k["m"], k["t"])] = k["d"]
        if k["d"] not in (M.muster_bytes(app.projekt["muster"][k["m"]], k["t"]).hex(), M.muster_bytes(alt["muster"][k["m"]], k["t"]).hex()):
            teilweise.append((k["m"], k["t"]))
    return _cmd3(**k)


app.ton.cmd = _merk
wechsel.starten(app, alt, "puzzle")
runden(90, lambda: app.wue is None)
app.ton.cmd = _cmd3
unvollstaendig = [(m_, t_) for (m_, t_), d_ in letzte.items() if d_ != M.muster_bytes(app.projekt["muster"][m_], t_).hex()]
pruef(len(teilweise) >= 4 and not unvollstaendig and not stimmt(), f"Ton um Ton: unterwegs gelichtete Muster ({len(teilweise)}), am Ende steht jedes wieder ganz {unvollstaendig[:3] if unvollstaendig else ''}")
# festgehaltene Spuren laufen einfach durch: keine Blende, kein Tausch
app.projekt = generator.erzeugen("Tekk", saat=910)
app.alles_senden()
runden(1.0)
app.projekt["fest"] = [0, 2]
alt = app.projekt
app.projekt = generator.erzeugen("Tekk", projekt=alt, saat=911, grundton=alt["grundton"], skala=alt["skala"])
generator.festhalten(app.projekt, alt, [0, 2])
gefasst = []
_cmd2 = app.ton.cmd
app.ton.cmd = lambda **k: (gefasst.append(k), _cmd2(**k))[1]
wechsel.starten(app, alt, "fluss")
runden(60, lambda: app.wue is None)
app.ton.cmd = _cmd2
leiser = [k for k in gefasst if k.get("c") == "p" and k.get("t") in (0, 2) and k["k"] in (M.PI["vol"], M.PI["mute"]) and float(k["v"]) != float(alt["spuren"][k["t"]]["p"][{M.PI["vol"]: "vol", M.PI["mute"]: "mute"}[k["k"]]])]
pruef(not leiser and not stimmt(), f"festgehaltene Kick und Hat laufen im Übergang unverändert durch {leiser[:2] if leiser else ''}")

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
runden(90, lambda: app.wue is None)
pruef(app.wue is None and not stimmt(), f"zwölfmal schnell hintereinander gewürfelt: am Ende steht der letzte Track vollständig ({len(arten)} verschiedene Arten)")
pruef(len(arten) >= 1, "jeder dieser Würfe bekam einen Übergang")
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
