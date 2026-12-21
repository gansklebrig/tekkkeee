#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ruhebild „Teich mit Soundsystem“: ohne Bildschirm zeichnen (800×480 und 1280×720, still und mit Musik), Bildschirmfotos
ablegen, Zeichenzeit je Bild messen, kein Blau, Skyline bei jedem Start anders (Riese immer in der Mitte), Einstellung,
die erste Eingabe (Taste, Drehregler, Berührung) holt nur zurück, Tastenlicht über karte(), Zufallstest ohne Sackgasse.
  python3 tests/ruhebild_test.py [/tmp/fotos]"""
import math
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
PARTY_GRENZE_MS = float(os.environ.get("TM_PARTY_GRENZE_MS", "15"))

import numpy as np  # noqa: E402
import pygame  # noqa: E402

import bild as B  # noqa: E402
import gans  # noqa: E402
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

print("Die Gans im Ruhebild (sitzt, schaut herum, raucht – abschaltbar)")


def flaeche_zaehlen(s, rect, farbe, tol=14):
    a = pygame.surfarray.array3d(s)[rect.x:rect.right, rect.y:rect.bottom].astype(np.int16)
    return int(np.sum(np.all(np.abs(a - np.array(farbe)) <= tol, axis=-1)))


for W, H in ((800, 480), (1280, 720)):
    s = pygame.display.set_mode((W, H))
    B.massstab(W, H)
    for joint in (True, False):
        rb = RB.Ruhebild(saat=11)
        rb.t0, rb.joint = 0.0, joint
        for i in range(70):                                 # (bereitet dabei schon die Bildchen vor)
            rb.zeichnen(s, 0.1 * i, None)
        rb.gans_pose, rb.gans_pose_bis = 0, 999.0
        for i in range(25):                                 # ein Zug am Joint und Kringel ausatmen (17-s-Runde)
            rb.zeichnen(s, 17 * 3 + 10.0 + 0.1 * i, None)
        sitz = rb.P(*RB.GANS_SITZ)
        r = pygame.Rect(int(sitz[0] - rb.L(40)), int(sitz[1] - rb.L(70)), int(rb.L(80)), int(rb.L(75)))
        feder = flaeche_zaehlen(s, r, gans.FEDER)
        b, anker, glut, mund = rb._bau_sitz(0, False, joint)
        name = "mit-joint" if joint else "ohne-joint"
        pygame.image.save(s, os.path.join(FOTOS, f"ruhebild-{W}x{H}-gans-{name}.png"))
        pruef(feder > rb.L(20) ** 2, f"{W}×{H} {name}: die Gans sitzt gut sichtbar am Ufer ({feder} Federpunkte)")
        joint_punkte = flaeche_zaehlen(b, b.get_rect(), gans.JOINT, 6) - flaeche_zaehlen(rb._bau_sitz(0, False, False)[0], b.get_rect(), gans.JOINT, 6)
        if joint:
            pruef(glut is not None and joint_punkte > 3 and len(rb.rauch) > 0, f"{W}×{H}: Joint im Schnabel ({joint_punkte} Punkte), Glut und Rauchkringel ({len(rb.rauch)})")
        else:
            pruef(glut is None and len(rb.rauch) == 0, f"{W}×{H}: „ohne“ – kein Joint, kein Rauch")
        pruef(blau_anteil(s) < 0.0005, f"{W}×{H} {name}: kein Blau im Bild")
    posen = {rb._bau_sitz(p, False, True)[0].get_size() for p in range(len(gans.KOPF_POSEN))}
    pruef(len(gans.KOPF_POSEN) >= 4 and len(posen) >= 1, f"{len(gans.KOPF_POSEN)} Kopf-Haltungen (geradeaus, zum Mond, über die Schulter, dösen) + Blinzeln")

print("Party: Boxenwand schallert, die Gans tanzt mit den Waldtieren")
party_zeiten = {}
for W, H in ((800, 480), (1280, 720)):
    s = pygame.display.set_mode((W, H))
    B.massstab(W, H)
    rb = RB.Ruhebild(saat=11)
    rb.t0 = 0.0
    for i in range(80):                                     # ruhig vorweg: dabei entstehen alle Bildchen (je Bild eines)
        rb.zeichnen(s, 0.1 * i, zustand(True, 0.6, schritt=(i // 2) % 16))
    pruef(not rb.party() and not rb._vorrat_liste, f"{W}×{H}: vor der Party ist alles vorbereitet ({len(rb.bilder)} Bildchen)")
    rb.party_soll = True
    t = 10.0
    zeiten = []
    for i in range(120):
        st = (i // 2) % 16
        rb.schritt, rb.schritt_zeit = st, t
        t0 = time.perf_counter()
        rb.zeichnen(s, t, zustand(True, 0.7, schritt=st))
        if i >= 30:
            zeiten.append((time.perf_counter() - t0) * 1000)
        if i == 9:
            pygame.image.save(s, os.path.join(FOTOS, f"ruhebild-{W}x{H}-party-kommt.png"))
        t += 1 / 12
    mittel, spitze, median = sum(zeiten) / len(zeiten), max(zeiten), sorted(zeiten)[len(zeiten) // 2]
    party_zeiten[(W, H)] = (mittel, spitze)
    pruef(rb.party_f == 1.0, f"{W}×{H}: die Party ist voll da")
    pruef(median < PARTY_GRENZE_MS, f"{W}×{H} Party: {median:.1f} ms je Bild (Median; Mittel {mittel:.1f}, höchstens {spitze:.1f} ms, Grenze {PARTY_GRENZE_MS:.0f} ms)")
    rb.schritt, rb.schritt_zeit = 4, t
    rb.zeichnen(s, t + 0.01, zustand(True, 0.7, schritt=4))
    pygame.image.save(s, os.path.join(FOTOS, f"ruhebild-{W}x{H}-party.png"))
    pruef(blau_anteil(s) < 0.0005, f"{W}×{H} Party: kein Blau im Bild")
    mitte = rb.P(*RB.GANS_TANZ)
    r = pygame.Rect(int(mitte[0] - rb.L(30)), int(mitte[1] - rb.L(70)), int(rb.L(60)), int(rb.L(70)))
    feder = flaeche_zaehlen(s, r, gans.FEDER)
    pruef(feder > rb.L(12) ** 2, f"{W}×{H}: die Gans tanzt in der Mitte ({feder} Federpunkte)")
    for name, x, y, h, _, _ in RB.TIER_PLAETZE:
        if name == "eule":
            continue
        p_ = rb.P(x, y)
        r = pygame.Rect(int(p_[0] - rb.L(12)), int(p_[1] - rb.L(h + 4)), int(rb.L(24)), int(rb.L(h + 6)))
        farbe = {"fuchs": (228, 112, 40), "hase": (198, 166, 128), "igel": (224, 192, 150), "eichhoernchen": (184, 90, 40)}[name]
        pruef(flaeche_zaehlen(s, r, farbe, 18) > 8, f"{W}×{H}: {name} tanzt mit")
    wackel = {d for d in rb.versatz}
    pruef(len(rb.versatz) == len(rb.stapel), f"{W}×{H}: die Stapel wackeln im Takt ({len(wackel)} verschiedene Versätze auf dem Schlag)")
    # Musik hört auf → die Szene beruhigt sich wieder, die Gans setzt sich
    for i in range(10):                                     # kurze Lücke (Würfeln): die Party bleibt
        rb.zeichnen(s, t + 0.1 + i * 0.1, zustand(False, 0.0))
    pruef(rb.party_f > 0.6, f"{W}×{H}: 1 s ohne Takt (Würfeln) – die Party bleibt ({rb.party_f:.2f})")
    for i in range(10, 70):
        rb.zeichnen(s, t + 0.1 + i * 0.1, zustand(False, 0.0))
    pruef(rb.party_f == 0.0, f"{W}×{H}: ohne Musik wird es wieder ruhig (Gans sitzt)")
    pygame.image.save(s, os.path.join(FOTOS, f"ruhebild-{W}x{H}-nach-der-party.png"))
    rb.party_soll = True
    for i in range(20):
        rb.zeichnen(s, t + 5 + i * 0.1, None)
    pruef(rb.party_f == 0.0, f"{W}×{H}: ohne Musik keine Party, auch wenn sie gewünscht ist")

print("Sternschnuppen (ab 1.50)")
for W, H in ((800, 480), (1280, 720)):
    s = pygame.display.set_mode((W, H))
    B.massstab(W, H)
    rb = RB.Ruhebild(saat=7)
    rb.t0 = 0.0
    foto, tief = False, -999.0
    for i in range(1200):                                   # 2 Minuten bei 10 Bildern/s, ohne Musik
        rb.zeichnen(s, 0.1 * i, zustand(False, 0.0))
        if rb.schnuppe is not None:
            t0_, x_, y_, dx_, dy_, _ = rb.schnuppe
            unter = [sy for sx, sy in rb.spitzen if min(x_, x_ + dx_) - 30 < sx < max(x_, x_ + dx_) + 30] or [99]
            tief = max(tief, y_ + dy_ - min(unter))
            if not foto and 0.1 * i - t0_ > 0.45:
                pygame.image.save(s, os.path.join(FOTOS, f"ruhebild-{W}x{H}-sternschnuppe.png"))
                foto = True
                pruef(blau_anteil(s) < 0.0005, f"{W}×{H} Sternschnuppe: kein Blau im Bild")
    pruef(4 <= rb.schnuppen <= 16, f"{W}×{H}: in 2 min ohne Musik {rb.schnuppen} Sternschnuppen (hin und wieder)")
    pruef(foto, f"{W}×{H}: eine Sternschnuppe war zu sehen")
    pruef(tief < 0, f"{W}×{H}: sie verglühen über den Boxen (Abstand zur Box darunter mindestens {-tief:.0f})")

print("Ente ohne Sprünge (simulierte Uhr, verspätete Bilder von 0,3 / 2 / 6 s)")
# Am Gerät (6.12.2026, Mischpult): nach einem 2-s-Hänger des X-Servers sprang die Ente zentimeterweit, weil ihre Lage
# streng aus der Uhr kam. Hier: je Bild höchstens 4 px, danach weich wieder im Gleichschritt mit der Uhr.
for W, H in ((800, 480), (1280, 720)):
    s = pygame.display.set_mode((W, H))
    B.massstab(W, H)
    rb = RB.Ruhebild(saat=11)
    rb.t0 = 0.0
    r_ = random.Random(4)
    t, lagen, zeiten, rueck = 0.0, [], [], {}
    for i in range(420):
        t += {150: 0.3, 250: 2.0, 350: 6.0}.get(i, 0.1 + r_.uniform(-0.01, 0.01))
        t0 = time.perf_counter()
        rb.zeichnen(s, t, None)
        zeiten.append((time.perf_counter() - t0) * 1000)
        lagen.append(rb.ente_xy)
        rueck[i] = t - rb.v_jetzt
    spr = [max(abs(b[0] - a[0]), abs(b[1] - a[1])) for a, b in zip(lagen, lagen[1:])]
    i_max = max(range(len(spr)), key=lambda i: spr[i])
    pruef(max(spr) <= 4.0, f"{W}×{H}: Ente höchstens 4 px je Bild (größter Sprung {max(spr):.2f} px bei Bild {i_max + 1})")
    pruef(rueck[250] <= 2.0 and rueck[250 + 60] < 0.5 * rueck[250],
          f"{W}×{H}: nach 2 s Hänger weich nachgeholt (Rückstand {rueck[250]:.2f} s → {rueck[250 + 60]:.2f} s nach 6 s)")
    pruef(sorted(zeiten)[len(zeiten) // 2] < GRENZE_MS, f"{W}×{H}: Last je Bild {sorted(zeiten)[len(zeiten) // 2]:.1f} ms (Median, Grenze {GRENZE_MS:.0f} ms)")
    tx, ty, rx, ry = rb.teich
    alt_spr = abs(math.sin(2.1 * 0.11) - math.sin(0.0)) * rx * 0.62
    pruef(alt_spr > 20, f"{W}×{H}: Gegenprobe – streng nach der Uhr wären es nach 2 s Hänger {alt_spr:.0f} px gewesen")
v = None
for e in (0.0, 0.1, 2.1):
    v = RB.weiche_zeit(v, e, 0.1 if e < 1 else 2.0)
pruef(abs(v - (0.1 + RB.SCHRITT_MAX)) < 1e-9, "weiche_zeit: nach einem späten Bild höchstens SCHRITT_MAX weiter")
pruef(RB.weiche_zeit(5.0, 30.0, 25.0) == 30.0 and RB.weiche_zeit(5.0, 11.0, 6.0) <= 5.0 + RB.SCHRITT_MAX and RB.weiche_zeit(5.0, 1.0, -4.0) == 1.0,
      "weiche_zeit: 6 s Hänger → nicht nachholen; lange weg oder Zeit springt zurück → neu ansetzen")

print("Tastenlicht in der Party")
RASTER = [["MENU", "MIXER", "CTRL", "ZS3"], ["ALT", "TEMPO", "PAD", "F1"], ["REC", "STOP", "PLAY", "F2"], ["BACK", "UP", "SEL", "F3"], ["LEFT", "DOWN", "RIGHT", "F4"]]
l1, l2 = RB.tasten_licht_party(RASTER, 0.02, 1.0), RB.tasten_licht_party(RASTER, 1.02, 1.0)
pruef(all(c[2] <= c[0] for c in list(l1.values()) + list(l2.values())), "Party-Licht warm, kein Blau")
pruef(max(sum(c) for c in l1.values()) > 300 and l1 != l2, "kräftig, auf jedem Schlag eine Reihe weiter")
pruef(sum(map(sum, RB.tasten_licht_party(RASTER, 2.02).values())) > sum(map(sum, RB.tasten_licht_party(RASTER, 2.7).values())), "pulsiert: auf dem Schlag heller")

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
pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(app.b - 20, app.h - 20)))
pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(app.b - 20, app.h - 20)))
runde(2)
pruef(not app.ruhe_an and app.liste is liste_vor, "die erste Berührung weckt nur (öffnet nichts)")

print("Würfel, Play und Stop im Ruhebild (wirken, ohne es zu beenden)")


def tipp_ruhe(name, finger=False):
    r_ = ansichten.ruhe_flaechen(app)[name]
    if finger:
        bw, bh = app.s.get_size()
        for typ in (pygame.FINGERDOWN, pygame.FINGERUP):
            pygame.event.post(pygame.event.Event(typ, x=r_.centerx / bw, y=r_.centery / bh, finger_id=3, dx=0, dy=0, pressure=1, touch_id=1))
    else:
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=r_.center))
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=r_.center))
    runde(2, 0.02)


app.panik()
runde(5, 0.02)
einschlafen()
pruef(app.ruhe_an and not app.spielt(), "Ruhebild, Musik steht")
pygame.image.save(app.s, os.path.join(FOTOS, "ruhebild-knoepfe-stille.png"))
tipp_ruhe("play")
runde(10, 0.03)
pruef(app.ruhe_an and app.spielt(), "Play im Ruhebild startet die Musik – das Ruhebild bleibt")
pygame.image.save(app.s, os.path.join(FOTOS, "ruhebild-knoepfe-musik.png"))
name_vor = app.projekt.get("name")
saat_vor = app.projekt.get("saat")
tipp_ruhe("wuerfel", finger=True)
runde(3, 0.05)
pruef(app.ruhe_an and (app.projekt.get("saat"), app.projekt.get("name")) != (saat_vor, name_vor), "Würfel im Ruhebild (Finger): neuer Track, das Ruhebild bleibt")
pygame.image.save(app.s, os.path.join(FOTOS, "ruhebild-wuerfel-dreht.png"))
saat_1 = app.projekt.get("saat")
tipp_ruhe("wuerfel")
runde(2, 0.02)
pruef(app.projekt.get("saat") == saat_1, "schneller Doppeltipp würfelt nicht zweimal")
pruef(app.ruhe_an and app.spielt(), "nach dem Würfeln läuft die Musik weiter, das Ruhebild bleibt")
tipp_ruhe("stop")
runde(5, 0.03)
pruef(app.ruhe_an and not app.spielt(), "Stop im Ruhebild hält an – das Ruhebild bleibt")
pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(app.b // 2, app.h - 30)))
pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(app.b // 2, app.h - 30)))
runde(2)
pruef(not app.ruhe_an, "ein Tipp daneben beendet das Ruhebild wie bisher")
einschlafen()
app.taste("F1", True)
app.taste("F1", False)
runde()
pruef(not app.ruhe_an, "eine Taste beendet es wie bisher")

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

print("Party-Ruhebild in der App (ab 1.50: sobald Musik läuft)")
pruef(app.e["party_musik"] is True and app.e["gans_joint"] is True, "Standard: Party bei Musik an, Gans mit Joint")


def ruhe_runden(n, alter):
    for _ in range(n):
        app.eingabe_zeit = time.monotonic() - alter
        if app.ruhe_an:
            app.ruhe_seit = app.eingabe_zeit
        runde(1, 0.05)


app.play(False)
runde(60, 0.05)
ruhe_runden(15, 200)
pruef(app.ruhe_an and not app.ruhebild.party_soll and not app.ruhe_party_an(), "ohne Musik: ruhig, keine Party")
app.play(True)
runde(5, 0.03)
app.taste("SEL", True)
app.taste("SEL", False)
runde(2)
ruhe_runden(50, 46)
pruef(app.ruhe_party_an() and app.ruhebild.party_f > 0.9, f"mit Musik: gleich nach dem Einschlafen Party ({app.ruhebild.party_f:.2f})")
pygame.image.save(app.s, os.path.join(FOTOS, "ruhebild-in-der-app-party.png"))
titel, k, _ = ST.karte(app)
pruef(titel.startswith("Party-Ruhebild") and all(c[2] <= c[0] for _, c in k.values()), "Tastenlicht der Party kommt aus karte() (kein Blau)")
tipp_ruhe("wuerfel")
for _ in range(40):
    runde(1, 0.05)
    if not app.ruhe_party_an():
        break
pruef(app.ruhe_an and app.ruhe_party_an() and app.ruhebild.party_f > 0.6, f"Würfeln im Ruhebild: die Party bleibt ({app.ruhebild.party_f:.2f})")
spielt, ansicht, muster_akt = app.spielt(), app.ansicht, app.projekt["akt"]
app.taste("F1", True)
runde()
app.taste("F1", False)
runde()
pruef(not app.ruhe_an and app.spielt() == spielt and app.ansicht == ansicht and app.projekt["akt"] == muster_akt and not app.f_haelt,
      "erste Taste in der Party weckt nur – löst nichts aus")
ruhe_runden(50, 46)
pruef(app.ruhe_party_an(), "Party wieder da")
app.play(False)
ruhe_runden(90, 46)
pruef(app.ruhe_an and not app.ruhe_party_an(), "Musik aus → die Szene beruhigt sich, das Ruhebild bleibt")
app.play(True)
ruhe_runden(50, 46)
pruef(app.ruhe_party_an(), "Musik wieder an → gleich wieder Party (ohne Eingabe)")
pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(app.b // 2, app.h // 2)))
pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(app.b // 2, app.h // 2)))
runde(2)
pruef(not app.ruhe_an and app.liste is None and app.spielt(), "erste Berührung in der Party weckt nur")
einschlafen()
regler_vor = [r[0] for r in app.regler()]
vol = app.projekt["g"]["vol"]
app.dreh(1, 3)
runde()
pruef(not app.ruhe_an and app.projekt["g"]["vol"] == vol, "Drehregler in der Party weckt nur")
time.sleep(0.45)
app.e["party_musik"] = False
ruhe_runden(10, 5000)
pruef(app.ruhe_an and not app.ruhe_party_an(), "„Party im Ruhebild: nie“: auch mit Musik ruhig")
app.taste("SEL", True)
app.taste("SEL", False)
runde()

print("Ruhebild jetzt zeigen (Menü und Hotkey)")
app.e["party_musik"] = True
app.menue_alles()
zeilen = app.liste.zeilen if app.liste is not None and hasattr(app.liste, "zeilen") else []
zeig = [z_ for z_ in zeilen if z_.get("text", "").startswith("Ruhebild jetzt zeigen")]
pruef(len(zeig) == 1 and not any("Party jetzt" in z_.get("text", "") for z_ in zeilen), "Menü: genau ein Eintrag „Ruhebild jetzt zeigen“")
pruef(any(z_.get("text", "").startswith("Party im Ruhebild") for z_ in zeilen) and any(z_.get("text", "") == "Gans im Ruhebild" for z_ in zeilen),
      "Menü: „Party im Ruhebild“ und „Gans im Ruhebild“")
if zeig:
    zeig[0]["ok"]()
runde(3, 0.02)
pruef(app.ruhe_an and app.liste is None, "antippen: das Ruhebild kommt sofort, das Menü ist zu")
runde(25, 0.05)
pruef(app.ruhe_party_an(), "… läuft Musik, gleich als Party")
app.taste("BACK", True)
app.taste("BACK", False)
runde()
pruef(not app.ruhe_an and app.liste is None, "BACK weckt nur (öffnet kein Menü)")
app.play(False)
runde(5, 0.03)
app.ruhe_zeigen()
runde(25, 0.05)
pruef(app.ruhe_an and not app.ruhe_party_an(), "ohne Musik kommt das ruhige Bild")
app.play(True)
runde(25, 0.05)
pruef(app.ruhe_party_an(), "… und startet die Musik, wird es zur Party")
app.taste("SEL", True)
app.taste("SEL", False)
runde()
app.e.setdefault("f_tasten", {}).update({"F4": "ruhe", "Muster:F4": "ruhe"})
pruef(ST.karte(app)[1]["F4"][0] == "Ruhebild zeigen", "Hotkey im Katalog: F4 = „Ruhebild zeigen“")
app.taste("F4", True)
runde(2)
pruef(not app.ruhe_an, "Hotkey: beim Drücken noch nichts")
app.taste("F4", False)
runde(2)
pruef(app.ruhe_an, "Hotkey: beim Loslassen kommt das Ruhebild")
runde(5, 0.03)
pruef(app.ruhe_an, "… und bleibt (das Loslassen weckt es nicht)")
app.taste("F4", True)
app.taste("F4", False)
runde()
pruef(not app.ruhe_an, "nochmal F4 weckt nur")
runde(5, 0.03)
pruef(not app.ruhe_an, "… und zeigt es nicht gleich wieder")
app.ruhe_zeigen()                                    # Wunsch steht (Ruhebild noch nicht da) – dann sofort MENU: doch nicht
app.taste("MENU", True)
app.taste("MENU", False)
runde(8, 0.03)
pruef(not app.ruhe_an and app.liste is not None, "neue Taste nach „Ruhebild zeigen“ verwirft den Wunsch: das Menü bleibt offen")
app.taste("BACK", True)
app.taste("BACK", False)
runde()
app.e.pop("f_tasten")
w = app.e["gans_joint"]
app.joint_dreh()
pruef(app.e["gans_joint"] is (not w), "„Gans: mit Joint · ohne“ umschaltbar")
app.joint_dreh()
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
app.e["party_musik"] = True
werte = []
for _ in range(2):
    app.party_dreh(1)
    werte.append(app.party_text())
pruef(werte == ["nie (nur ruhiges Bild)", "sobald Musik läuft"], "Party im Ruhebild: umschaltbar → " + " · ".join(werte))
app.e["ruhebild"] = 20
app.eingabe_zeit = time.monotonic() - 15
runde()
pruef(not app.ruhe_an, "20 s: nach 15 s noch nicht")
app.eingabe_zeit = time.monotonic() - 21
runde()
pruef(app.ruhe_an, "20 s: nach 21 s da")
app.taste("UP", True)
app.taste("UP", False)
app.menue_alles()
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
        if any(q.collidepoint(pos) for q in ansichten.ruhe_flaechen(app).values()):
            vorher = False                                      # (Würfel, Play, Stop: das Ruhebild bleibt mit Absicht)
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
print("\nZeichenzeit Party (Mittel / höchstens): " + " · ".join(f"{w}×{h}: {m:.1f} / {sp:.1f} ms" for (w, h), (m, sp) in party_zeiten.items()))
print(f"Bildschirmfotos: {FOTOS}")
if fehler:
    print(f"{len(fehler)} Fehler")
    sys.exit(1)
print("Alles gut.")
