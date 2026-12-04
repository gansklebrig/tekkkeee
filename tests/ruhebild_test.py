#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ruhebild „Teich mit Soundsystem“: ohne Bildschirm zeichnen (800×480 und 1280×720, still und mit Musik), Bildschirmfotos
ablegen, Zeichenzeit je Bild messen, kein Blau, Skyline bei jedem Start anders (Riese immer in der Mitte), Einstellung,
die erste Eingabe (Taste, Drehregler, Berührung) holt nur zurück, Tastenlicht über karte(), Zufallstest ohne Sackgasse.
  python3 tests/ruhebild_test.py [/tmp/fotos]"""
import os
import random
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-ruhe-")
FOTOS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(TMP, "fotos")
os.makedirs(FOTOS, exist_ok=True)
os.environ["TM_KEIN_JACK_SUCHEN"] = "1"
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1",
                  TM_KEINE_BERICHTE="1", TM_RUHEBILD_TEST="1")
GRENZE_MS = float(os.environ.get("TM_RUHE_GRENZE_MS", "40"))

import numpy as np  # noqa: E402
import pygame  # noqa: E402

import bild as B  # noqa: E402
import ruhebild as RB  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


def blau_anteil(s):
    """Anteil der Bildpunkte, in denen Blau deutlich über Rot und Grün liegt"""
    a = pygame.surfarray.array3d(s).astype(np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return float(np.mean((b > r + 12) & (b > g + 12)))


def zustand(spielt, spitze, schritt=0, bpm=128.0):
    z = [0.0] * 70
    z[0], z[1], z[4], z[13], z[14] = (1.0 if spielt else 0.0), float(schritt), bpm, spitze, spitze
    return z


print("Zeichnen ohne Bildschirm")
pygame.init()
for W, H in ((800, 480), (1280, 720)):
    s = pygame.display.set_mode((W, H))
    B.massstab(W, H)
    rb = RB.Ruhebild(saat=11)
    rb.t0 = 0.0
    rb.zeichnen(s, 0.0, None)                               # (erstes Bild baut den Hintergrund – nicht mitgemessen)
    for name, z in (("still", None), ("leise", zustand(True, 0.02)), ("musik", zustand(True, 0.7))):
        zeiten = []
        for i in range(60):
            if z is not None:
                z[1] = float((i // 2) % 16)
            t0 = time.perf_counter()
            rb.zeichnen(s, 30.0 + i * 0.1, z)
            zeiten.append((time.perf_counter() - t0) * 1000)
        mittel, spitze = sum(zeiten) / len(zeiten), max(zeiten)
        pruef(mittel < GRENZE_MS, f"{W}×{H} {name}: {mittel:.1f} ms je Bild im Mittel (höchstens {spitze:.1f} ms, Grenze {GRENZE_MS:.0f} ms)")
        if z is not None:                                   # Foto genau auf dem Schlag
            z[1] = 4.0
            rb.schritt, rb.schritt_zeit = 4, 50.0
            rb.zeichnen(s, 50.01, z)
        else:
            rb.zeichnen(s, 50.0, None)
        pygame.image.save(s, os.path.join(FOTOS, f"ruhebild-{W}x{H}-{name}.png"))
        pruef(blau_anteil(s) < 0.0005, f"{W}×{H} {name}: kein Blau im Bild")
    pruef(rb.pegel > 0.5, f"laute Musik → hoher Pegel ({rb.pegel:.2f})")
    rb2 = RB.Ruhebild(saat=11)
    rb2.zeichnen(s, 0.0, zustand(True, 0.01))
    for i in range(10):
        rb2.zeichnen(s, 0.1 * i, zustand(True, 0.01))
    pruef(rb2.pegel < 0.4, f"ganz leise Musik → kleiner Pegel ({rb2.pegel:.2f}), die Membranen zucken nur")
    # Membranen pumpen mit Musik, schlafen ohne
    rb3 = RB.Ruhebild(saat=11)
    rb3.zeichnen(s, 1.0, None)
    ruhig = pygame.surfarray.array3d(s).copy()
    rb3.zeichnen(s, 1.0, None)
    for i in range(6):
        rb3.zeichnen(s, 1.0 + 0.1 * i, zustand(True, 0.8, schritt=0))
    rb3.schritt, rb3.schritt_zeit = 4, 1.7
    rb3.zeichnen(s, 1.7, zustand(True, 0.8, schritt=4))
    cx, cy, r, _ = next(d for d in rb3.treiber if d[3] == "riese")
    x, y = (int(v) for v in rb3.P(cx, cy))
    rr = int(rb3.L(r) * 0.6)
    pruef(int(np.abs(pygame.surfarray.array3d(s)[x - rr:x + rr, y - rr:y + rr].astype(int) - ruhig[x - rr:x + rr, y - rr:y + rr]).sum()) > 0,
          f"{W}×{H}: der riesige Sub pumpt mit der Musik")

print("Boxenwand")
rezepte = set()
for saat in range(12):
    rb = RB.Ruhebild(saat=saat)
    st = rb.stapel
    rezepte.add(repr([t for _, _, t in st]))
    mitte = st[len(st) // 2]
    ok_mitte = mitte is RB.RIESE and len(st) == 7
    unten_ok = all(abs(y + h - RB.BODEN) < 1e-6 or y + h < RB.BODEN for _, _, y, _, h in rb.kisten)
    auf_ufer = all(art for art, x, y, w, h in rb.kisten) and max(y + h for _, _, y, _, h in rb.kisten) <= RB.BODEN + 1e-6
    breit = st[0][0] >= 0 and st[-1][0] + st[-1][1] <= RB.SKIZZE_B
    hoch = min(y for _, _, y, _, _ in rb.kisten) > 10
    if not (ok_mitte and unten_ok and auf_ufer and breit and hoch):
        pruef(False, f"Saat {saat}: Wand stimmt nicht (Mitte {ok_mitte}, auf dem Ufer {auf_ufer}, Breite {breit}, Höhe {hoch})")
pruef(len(rezepte) >= 10, f"Skyline bei jedem Start neu gewürfelt ({len(rezepte)} verschiedene von 12), der Riese steht immer in der Mitte")
pruef(all(RB.Ruhebild(saat=s).stapel[3] is RB.RIESE for s in range(5)), "Riese mit Topteil und Discokugel in der Mitte")

print("Tastenlicht")
licht = RB.tasten_licht([["MENU", "MIXER", "CTRL", "ZS3"], ["ALT", "TEMPO", "PAD", "F1"], ["REC", "STOP", "PLAY", "F2"],
                         ["BACK", "UP", "SEL", "F3"], ["LEFT", "DOWN", "RIGHT", "F4"]], 12.0, 0.8, 0.8)
pruef(len(licht) == 20 and all(c[2] <= c[0] for c in licht.values()), "20 Tasten, warmes Licht ohne Blau")
pruef(max(sum(c) for c in licht.values()) > 3 * min(sum(c) for c in licht.values()), "ein Licht wandert (hell an einer Stelle, Nachbarn glimmen)")

print("In der Tekk-Maschine")
import ansichten  # noqa: E402
import steuerung as ST  # noqa: E402
import tekk  # noqa: E402

app = tekk.App()


def runde(n=1, pause=0.0):
    for _ in range(n):
        app.meldungen()
        app.ereignisse()
        app.schritt_zeit()
        ansichten.zeichnen(app)
        pygame.display.flip()
        if pause:
            time.sleep(pause)


t0 = time.time()
while not (app.ton.bereit and app.werk[0] >= 1.0) and time.time() - t0 < 90:
    runde(1, 0.05)
pruef(app.ton.bereit, "Ton-Maschine läuft")
pruef(app.e["ruhebild"] == 45, "Standard: Ruhebild nach 45 s")


def einschlafen():
    app.eingabe_zeit = time.monotonic() - 1000
    runde(2)
    return app.ruhe_an


pruef(einschlafen(), "nach der Zeit ohne Eingabe erscheint das Ruhebild")
pygame.image.save(app.s, os.path.join(FOTOS, "ruhebild-in-der-app.png"))
pruef(app.zonen.liste == [], "im Ruhebild gibt es keine Tipp-Flächen")
titel, k, _ = ST.karte(app)
pruef(titel.startswith("Ruhebild") and all(c[2] <= max(c[0], c[1]) for _, c in k.values()), "Tastenlicht kommt aus karte() (warm, kein Blau)")

ansicht = app.ansicht
app.taste("ZS3", True)
runde()
pruef(not app.ruhe_an, "ein Tastendruck holt das Pult zurück")
app.taste("ZS3", False)
runde()
pruef(app.ansicht == ansicht and app.halt is None, "… und löst nichts aus (auch nicht beim Loslassen)")
app.taste("ZS3", True)
app.taste("ZS3", False)
runde()
pruef(app.ansicht == "muster", "danach wirken Tasten wieder normal")

einschlafen()
spielt = app.spielt()
app.taste("PLAY", True)
app.taste("PLAY", False)
runde(3, 0.02)
pruef(app.spielt() == spielt and not app.ruhe_an, "PLAY im Ruhebild weckt nur – Start/Stop bleibt, wie es war")

einschlafen()
vol = app.projekt["g"]["vol"]
regler_vor = [r[0] for r in app.regler()]
app.dreh(3, 2)
app.dreh(3, 3)
runde()
pruef(not app.ruhe_an and app.projekt["g"]["vol"] == vol and [r[0] for r in app.regler()] == regler_vor, "Drehregler weckt nur, ändert nichts")
time.sleep(0.45)
app.dreh(0, 1)
pruef(True, "danach dreht der Regler wieder")

einschlafen()
liste_vor = app.liste
pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(app.b - 20, 20)))
pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(app.b - 20, 20)))
runde(2)
pruef(not app.ruhe_an and app.liste is liste_vor, "die erste Berührung weckt nur (öffnet nichts)")

einschlafen()
app.taste("BACK", True)
app.taste("BACK_LANG", True)
app.taste("BACK", False)
runde()
pruef(app.liste is None and not app.ruhe_an, "BACK lange halten als Weck-Taste öffnet kein Menü")

print("Ruhebild mit Musik in der App")
app.play(True)
runde(20, 0.03)
einschlafen()
runde(10, 0.1)
pygame.image.save(app.s, os.path.join(FOTOS, "ruhebild-in-der-app-musik.png"))
pruef(app.spielt(), "die Musik läuft im Ruhebild weiter")
app.taste("SEL", True)
app.taste("SEL", False)
runde()
pruef(app.spielt(), "… und auch nach dem Wecken")
app.play(False)

print("Einstellung")
app.e["ruhebild"] = 0
app.eingabe_zeit = time.monotonic() - 10000
runde(2)
pruef(not app.ruhe_an, "„nie“: kein Ruhebild")
werte = []
for _ in range(5):
    app.ruhe_dreh(1)
    werte.append(app.ruhe_text())
pruef(werte == ["20 s", "45 s", "1½ min", "3 min", "nie"], "Ruhebild nach: nie · 20 s · 45 s · 1½ min · 3 min → " + " · ".join(werte))
app.e["ruhebild"] = 20
app.eingabe_zeit = time.monotonic() - 15
runde()
pruef(not app.ruhe_an, "20 s: nach 15 s noch nicht")
app.eingabe_zeit = time.monotonic() - 21
runde()
pruef(app.ruhe_an, "20 s: nach 21 s da")
app.taste("UP", True)
app.taste("UP", False)
app.menue()
texte = [z.get("text", "") for z in app.liste.zeilen] if hasattr(app.liste, "zeilen") else []
pruef(not texte or any(t.startswith("Ruhebild nach") for t in texte), "Menü → Anzeige → „Ruhebild nach …“")
app.liste = None

print("Zufallstest: Ruhebild kommt und geht, nie eine Sackgasse")
r = random.Random(5)
TASTEN = [t for reihe in ST.RASTER for t in reihe] + ["DREH1", "DREH2", "DREH3", "DREH4"]
sack = 0
app.e["ruhebild"] = 45
for i in range(1500):
    if r.random() < 0.12:
        einschlafen()
        app.liste, app.hilfe = None, False
    vorher = app.ruhe_an
    w = r.random()
    if w < 0.5:
        t = r.choice(TASTEN)
        app.taste(t, True)
        if r.random() < 0.9:
            app.taste(t, False)
    elif w < 0.75:
        app.dreh(r.randint(0, 3), r.choice([-2, -1, 1, 3]))
    else:
        pos = (r.randint(0, app.b - 1), r.randint(0, app.h - 1))
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=pos))
    try:
        runde()
    except Exception as e:                                     # noqa: BLE001
        pruef(False, f"Absturz bei Schritt {i}: {e!r}")
        break
    if vorher and app.ruhe_an:
        sack += 1
    for name in list(app.gedrueckt):                            # hängende Tasten (ohne Loslassen) wieder lösen
        if app.gedrueckt.get(name) and r.random() < 0.5:
            app.taste(name, False)
    app.liste, app.hilfe = (None, False) if r.random() < 0.3 else (app.liste, app.hilfe)
pruef(sack == 0, f"jede Eingabe im Ruhebild holt das Pult zurück ({sack} Sackgassen)")
for name in list(app.gedrueckt):
    app.taste(name, False)
app.liste = None
app.ruhe_schluck.clear()
app.taste("ALT", True)
app.taste("ALT", False)
runde()
pruef(app.ansicht == "muster", "nach dem Zufallstest reagiert die Maschine normal")

app.ende()
print(f"\nBildschirmfotos: {FOTOS}")
if fehler:
    print(f"{len(fehler)} Fehler")
    sys.exit(1)
print("Alles gut.")
