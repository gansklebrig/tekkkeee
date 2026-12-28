#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Variationen wählen und Play-Start (ab 1.14) – alle Einstellungen, stehend und laufend, Takt von innen und von außen.

Kern (ohne Oberfläche):
  1. Wechsel-Arten: sofort (nächster Schritt, Stelle im Takt bleibt), nächster Schlag, nächster Takt, Ende der Phrase.
  2. Clock von außen: Play von Hand, während die fremde Clock läuft → erst am nächsten Taktanfang der Clock, ab Schritt 1;
     kennt der Kern den Start der Clock nicht, setzt er gleich ein. Start von außen (0xFA) beginnt ohne Warten.
Oberfläche (echter Ton-Prozess):
  3. „Variation antippen“: spielt sofort (ohne Vorzähler) / nur wählen (Play startet dort) – Anzeige „▶ startet hier“.
  4. Play beginnt bei der gewählten Variation auf allen Wegen: PLAY-Taste, Touch-Play, Handy, nach Stop, nach Laden, nach Würfeln.
  5. „Wechsel bei laufender Musik“ in der Oberfläche: der Wechsel kommt zur richtigen Zeit.
  6. „Variation außerhalb der Kette“: einbauen (Stelle, Länge, ↶), Kette ab hier neu (Anfang bleibt, ↶), einmal spielen.
  7. Start-Variation wird mit dem Projekt gespeichert und geladen.
  8. Zufallstest: wahllos antippen, Play/Stop, Einstellungen, Rückgängig – keine Ausnahme, Kette bleibt gültig,
     und Play beginnt immer bei der Variation, die die Anzeige verspricht."""
import json
import os
import random
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-variation-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock", TM_KEIN_JACK_SUCHEN="1",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand", TM_TON_PID=TMP + "/ton.pid",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1", TM_KEINE_BERICHTE="1", TM_DIN="/dev/null/nichts")
import numpy as np  # noqa: E402

import generator  # noqa: E402
import maschine  # noqa: E402
import modell as M  # noqa: E402

FOTOS = sys.argv[1] if len(sys.argv) > 1 else None
fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


# ================================================================ Kern
RATE, BLOCK = 48000, 64


def kern_neu(p):
    m = maschine.Maschine()
    m.rate, m.block = RATE, BLOCK
    m.kern = maschine.Kern(RATE)
    for b in M.befehle(p):
        m.befehl(b)
    return m


A, B_ = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)


def bloecke(m, n, midi=None):
    """n Blöcke rechnen; liefert je Block (Muster, Schritt, spielt, wartet)"""
    raus = []
    for i in range(n):
        m.kern.block(BLOCK, None, None, A, B_, midi(i) if midi else [])
        z = m.kern.zustand()
        raus.append((int(z[2]), int(z[1]), z[0] > 0.5, z[62] > 0.5 and z[0] < 0.5))
    return raus


p = generator.erzeugen("Techno", saat=11)
p["g"]["bpm"] = 150
gef = [i for i in range(M.NPAT) if not M.muster_leer(p["muster"][i])]
for i in gef:
    p["muster"][i]["len"] = 32                                  # zwei Takte: „Phrase“ unterscheidet sich von „Takt“
a_, b_ = gef[0], gef[1]

print("1. Wechsel-Arten im Kern")
for art, name in ((0, "sofort"), (1, "nächster Schlag"), (2, "nächster Takt"), (3, "Ende der Phrase")):
    m = kern_neu(p)
    m.befehl({"c": "muster", "m": a_})
    m.befehl({"c": "play", "an": 1})
    verl = bloecke(m, 400)                                      # ein Stück in den ersten Takt
    while verl[-1][1] != 5:                                     # genau auf Schritt 6 (mitten im zweiten Schlag) vormerken
        verl += bloecke(m, 1)
    m.befehl({"c": "muster", "m": b_, "art": art})
    vorher = verl[-1][1]
    danach = bloecke(m, 4000)
    wo = next((i for i, x in enumerate(danach) if x[0] == b_), None)
    if wo is None:
        pruef(False, f"{name}: wechselt überhaupt")
        continue
    alt_schritt = danach[wo - 1][1] if wo > 0 else vorher
    neu_schritt = danach[wo][1]
    soll = {0: lambda: alt_schritt in (5, 6) and neu_schritt == (alt_schritt + 1) % 16,
            1: lambda: alt_schritt == 7 and neu_schritt == 8,
            2: lambda: alt_schritt == 15 and neu_schritt == 0,
            3: lambda: alt_schritt == 31 and neu_schritt == 0}[art]
    pruef(soll(), f"{name}: Wechsel nach Schritt {alt_schritt + 1} → neues Muster bei Schritt {neu_schritt + 1}")
    if art == 0:
        n_bl = wo
        pruef(n_bl * BLOCK / RATE < 60 / 150 / 4 + 0.01, f"sofort heißt sofort: {n_bl * BLOCK / RATE * 1000:.0f} ms bis zum Wechsel")
# im Stand gilt ein vorgemerktes Muster sofort (keine Wartezeit)
m = kern_neu(p)
m.befehl({"c": "muster", "m": b_, "art": 2})
m.befehl({"c": "play", "an": 1})
v = bloecke(m, 3)
pruef(v[0][2] and v[0][0] == b_ and v[0][1] == 0, "im Stand: Play beginnt im ersten Block mit dem gewählten Muster, Schritt 1 (kein Vorzähler)")

print("2. Clock von außen")
tick = RATE * 60 / 120.0 / 24
start_f = int(RATE * 0.1)


def plan_bauen(mit_start):
    plan = {}
    if mit_start:
        plan.setdefault((start_f - 1) // BLOCK, []).append(((start_f - 1) % BLOCK, b"\xfa"))
    for i in range(96 * 8):
        f = start_f + int(i * tick)
        plan.setdefault(f // BLOCK, []).append((f % BLOCK, b"\xf8"))
    return plan


for mit_start in (True, False):
    m = kern_neu(p)
    m.befehl({"c": "g", "k": "clock_src", "v": 1})
    m.befehl({"c": "muster", "m": a_})
    plan = plan_bauen(mit_start)
    zaehler = [0]

    def midi(i, plan=plan):
        zaehler[0] += 1
        return plan.get(zaehler[0] - 1, [])
    verl = bloecke(m, int(RATE * 0.7 / BLOCK), midi)             # die fremde Clock läuft (mit Start: auch die Maschine)
    if mit_start:
        pruef(verl[-1][2], "Start von außen (0xFA): spielt sofort mit")
        m.befehl({"c": "play", "an": 0})                         # von Hand anhalten – die Clock läuft weiter
        bloecke(m, 2, midi)
    m.befehl({"c": "muster", "m": b_})
    druck = zaehler[0]
    m.befehl({"c": "play", "an": 1})                             # Play von Hand mitten im Takt der fremden Clock
    verl = bloecke(m, int(RATE * 2.5 / BLOCK), midi)
    erst = next((i for i, x in enumerate(verl) if x[2]), None)
    if erst is None:
        pruef(False, "setzt überhaupt ein")
        continue
    f_ein = (druck + erst) * BLOCK
    ticks_bis = (f_ein - start_f) / tick
    if mit_start:
        pruef(any(x[3] for x in verl[:erst]), "wartet sichtbar auf den Takt (Zustand „wartet auf Takt“)")
        pruef(abs(ticks_bis - round(ticks_bis / 96) * 96) < 2.5, f"setzt am Taktanfang der fremden Clock ein (Clock-Schritt {ticks_bis:.0f}, Takt = 96)")
    else:
        pruef(erst * BLOCK / RATE < 0.05, f"Start der Clock unbekannt: setzt beim nächsten Clock-Schritt ein ({erst * BLOCK / RATE * 1000:.0f} ms)")
    pruef(verl[erst][0] == b_ and verl[erst][1] == 0, "beginnt mit dem gewählten Muster bei Schritt 1")

# ================================================================ Oberfläche
import pygame  # noqa: E402

import ansichten  # noqa: E402
import fern  # noqa: E402
import steuerung as ST  # noqa: E402
import tekk  # noqa: E402

app = tekk.App()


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


def foto(name):
    """Bildschirmfoto im Fenster „Spielen“ (dort stehen die 16 Variationen) – einmal mit, einmal ohne Hinweis oben"""
    if FOTOS:
        os.makedirs(FOTOS, exist_ok=True)
        vorher = app.ansicht
        app.ansicht = "muster"
        ansichten.zeichnen(app)
        pygame.image.save(app.s, os.path.join(FOTOS, f"variation-{name}.png"))
        t_ = app.toast
        app.toast = ("", 0.0)
        ansichten.zeichnen(app)
        pygame.image.save(app.s, os.path.join(FOTOS, f"variation-{name}-kopf.png"))
        app.toast = t_
        app.ansicht = vorher


def halt():
    app.panik()
    runden(0.4, lambda: not app.spielt())


def laeuft_mit(m, sek=3):
    runden(sek, lambda: app.spielt() and app.z[0] > 0.5 and int(app.z[2]) == m)
    return app.spielt() and int(app.z[2]) == m


t0 = time.monotonic()
while time.monotonic() - t0 < 60 and not (app.ton.z and app.ton.z[63] >= 1.0):
    runden(0.3)


def frisch(saat, lied=True, bpm=240):
    halt()
    app.projekt = generator.erzeugen("Techno", saat=saat)
    app.projekt["g"]["bpm"] = bpm
    for i in range(M.NPAT):
        if not M.muster_leer(app.projekt["muster"][i]):
            app.projekt["muster"][i]["len"] = 16                 # kurze Muster: die Kette zählt im Test schnell weiter
    app.e["lied"] = lied
    app.kette_halt = None
    app.var_start = None
    app.alles_senden()
    runden(0.3)
    return app.projekt


print("3. Variation antippen (im Stand)")
for tippen in ("sofort", "waehlen"):
    for lied in (False, True):
        p = frisch(30, lied)
        app.e["var_tippen"] = tippen
        kette = p["kette"]
        m = next(i for i in range(M.NPAT) if not M.muster_leer(p["muster"][i]) and (not lied or i in kette[2:]) and i != p["akt"])
        t_ = time.monotonic()
        app.variation_waehlen(m)
        if tippen == "sofort":
            ok = laeuft_mit(m)
            pruef(ok, f"{'Kette' if lied else 'ohne Kette'} · spielt sofort: {M.MUSTER_NAMEN[m]} läuft nach {(time.monotonic() - t_) * 1000:.0f} ms")
            if lied:
                pruef(app.kette_pos >= 0 and kette[app.kette_pos] == m, "   die Kette läuft von ihrer Stelle weiter")
        else:
            runden(0.5)
            pruef(not app.spielt(), f"{'Kette' if lied else 'ohne Kette'} · nur wählen: bleibt stehen")
            pruef(app.start_variation() == m, f"   Anzeige „▶ startet hier“ steht auf {M.MUSTER_NAMEN[app.start_variation()]}")
            foto(f"nur-waehlen-{'kette' if lied else 'frei'}")
            app.play()
            pruef(laeuft_mit(m), "   Play beginnt genau dort")
app.e["var_tippen"] = "sofort"
# Clock von außen (hier kommt keine): antippen startet sofort, die Maschine wartet sichtbar auf den Takt
p = frisch(31, True)
app.e["clock"] = "extern"
app.einst_senden()
m = next(i for i in p["kette"][1:] if i != p["kette"][0])
app.variation_waehlen(m)
runden(1.0, lambda: app.wartet_auf_takt())
pruef(app.wartet_auf_takt() and app.start_variation() == m, f"Clock von außen: wartet auf den Takt, „▶“ bleibt auf {M.MUSTER_NAMEN[m]}")
foto("wartet-auf-takt")
halt()
app.e["clock"] = "intern"
app.einst_senden()
runden(0.3)

print("4. Play beginnt bei der gewählten Variation – auf allen Wegen")
app.e["var_tippen"] = "waehlen"


def weg_play(name):
    if name == "PLAY-Taste":
        ST.taste(app, "PLAY", True)
        ST.taste(app, "PLAY", False)
    elif name == "Touch-Play":
        app.play()
    elif name == "Handy":
        fern.ausfuehren(app, {"c": "play"})


for lied in (False, True):
    for weg in ("PLAY-Taste", "Touch-Play", "Handy"):
        p = frisch(40, lied)
        gef = [i for i in range(M.NPAT) if not M.muster_leer(p["muster"][i])]
        m = gef[-2]
        app.variation_waehlen(m)
        runden(0.2)
        soll = app.start_variation()
        weg_play(weg)
        pruef(laeuft_mit(soll) and soll == m, f"{'Kette' if lied else 'ohne Kette'} · {weg}: beginnt bei {M.MUSTER_NAMEN[m]}")
    # nach Stop: weiter, wo das Lied stand (Anzeige stimmt)
    runden(1.0)
    halt()
    soll = app.start_variation()
    app.play()
    pruef(laeuft_mit(soll), f"{'Kette' if lied else 'ohne Kette'} · nach Stop: Anzeige und Start stimmen überein ({M.MUSTER_NAMEN[soll]})")
    halt()
    # nach Würfeln (im Stand)
    app.wuerfeln("Techno")
    runden(0.3)
    soll = app.start_variation()
    app.play()
    pruef(laeuft_mit(soll), f"{'Kette' if lied else 'ohne Kette'} · nach Würfeln: beginnt bei {M.MUSTER_NAMEN[soll]}" + (" (Anfang der Kette)" if lied and soll == (app.projekt["kette"] or [soll])[0] else ""))
    halt()

print("5. Wechsel bei laufender Musik (Oberfläche)")
app.e["var_tippen"] = "sofort"
for art in ("sofort", "schlag", "takt", "phrase"):
    p = frisch(50, False, bpm=120)
    gef = [i for i in range(M.NPAT) if not M.muster_leer(p["muster"][i])]
    p["muster"][gef[0]]["len"] = 32
    app.muster_senden(m=gef[0])
    app.e["var_wechsel"] = art
    app.variation_waehlen(gef[0])
    laeuft_mit(gef[0])
    runden(3, lambda: int(app.z[1]) in (2, 3))                   # früh im ersten Takt
    t_ = time.monotonic()
    pos0 = int(app.z[1])
    app.variation_waehlen(gef[1])
    runden(6, lambda: int(app.z[2]) == gef[1])
    dt = time.monotonic() - t_
    schritt = 60 / 120 / 4
    grenze = {"sofort": (0, 2.5 * schritt), "schlag": (0, 5 * schritt), "takt": (8 * schritt, 15 * schritt), "phrase": (24 * schritt, 31 * schritt)}[art]
    pruef(int(app.z[2]) == gef[1] and grenze[0] <= dt <= grenze[1] + 0.15,
          f"{art}: ab Schritt {pos0 + 1} gewechselt nach {dt * 1000:.0f} ms (erwartet {grenze[0] * 1000:.0f}–{grenze[1] * 1000:.0f} ms)")
    if art == "sofort":
        pruef(int(app.z[1]) % 16 in range(pos0, pos0 + 6), f"   phasenrichtig: die Stelle im Takt läuft weiter (Schritt {int(app.z[1]) + 1})")
app.e["var_wechsel"] = "takt"

print("6. Variation außerhalb der Kette")
for art in ("einbauen", "neu", "einmal"):
    for laufend in (False, True):
        p = frisch(60 + len(art), True)
        app.e["var_ausserhalb"] = art
        app.e["var_tippen"] = "sofort"
        kette0, n0 = list(p["kette"]), list(p["kette_n"])
        frei = next(i for i in range(M.NPAT) if i not in kette0 and not M.muster_leer(p["muster"][i]))
        if laufend:
            app.play()
            laeuft_mit(kette0[0])
            runden(6, lambda: app.kette_pos >= 1)
            pos_jetzt = app.kette_pos
        app.variation_waehlen(frei)
        ok = laeuft_mit(frei, 6)
        k = p["kette"]
        wo = f"{'laufend' if laufend else 'im Stand'}"
        pruef(ok, f"{art} · {wo}: {M.MUSTER_NAMEN[frei]} spielt")
        if art == "einbauen":
            pruef(frei in k and len(k) == len(kette0) + 1, f"   eingebaut an Stelle {k.index(frei) + 1} von {len(k)}")
            if laufend:
                pruef(k.index(frei) == pos_jetzt + 1 and k[:pos_jetzt + 1] == kette0[:pos_jetzt + 1] and k[pos_jetzt + 2:] == kette0[pos_jetzt + 1:],
                      "   direkt hinter der gerade gespielten Stelle, der Rest bleibt")
            else:
                i_ = k.index(frei)
                pruef(0 < i_ < len(k) - 1 or M.ROLLE.get(kette0[0]) != "intro", "   nicht vor dem Intro, nicht hinter dem Outro")
            pruef("eingebaut" in app.toast[0] and app.toast_tipp is not None, f"   Hinweis im Bild: „{app.toast[0]}“")
            foto(f"eingebaut-{'laufend' if laufend else 'stand'}")
            nach = k[k.index(frei) + 1] if k.index(frei) + 1 < len(k) else k[0]
            runden(15, lambda: int(app.z[2]) == nach)
            pruef(int(app.z[2]) == nach, f"   danach geht die Kette weiter ({M.MUSTER_NAMEN[nach]})")
            app.toast_tipp()                                     # ↶
            pruef(p["kette"] == kette0 and p["kette_n"] == n0, "   ↶ antippen: die Kette ist wieder wie vorher")
        elif art == "neu":
            vorn = (pos_jetzt + 1) if laufend else k.index(frei)
            pruef(k[:vorn] == kette0[:vorn] and k[vorn] == frei, f"   der Anfang bis hierher bleibt ({vorn} Einträge), dann {M.MUSTER_NAMEN[frei]}")
            pruef(all(not M.muster_leer(p["muster"][x]) for x in k) and all(k[i] != k[i + 1] for i in range(len(k) - 1)) and len(k) <= 32,
                  f"   der neue Rest folgt den Ketten-Regeln (nichts doppelt hintereinander, nichts Leeres): {k[vorn:]}")
            pruef("neu gewürfelt" in app.toast[0], f"   Hinweis im Bild: „{app.toast[0]}“")
            app.zurueck()                                        # das allgemeine Rückgängig holt die alte Kette auch
            pruef(app.projekt["kette"] == kette0, "   Rückgängig: alte Kette zurück")
        else:
            pruef(app.projekt["kette"] == kette0, "   die Kette bleibt, wie sie ist")
            runden(15, lambda: int(app.z[2]) != frei)
            pruef(int(app.z[2]) in kette0 and app.kette_pos >= 0, f"   danach weiter mit der Kette ({M.MUSTER_NAMEN[int(app.z[2])]})")
        halt()

# Länge im Rahmen: bei einer langen Kette wird ersetzt statt eingefügt
p = frisch(70, True)
p["kette"] = (p["kette"] * 4)[:M.KETTE_GRENZE]
p["kette"] = [x for i, x in enumerate(p["kette"]) if i == 0 or x != p["kette"][i - 1]]
while len(p["kette"]) < M.KETTE_GRENZE:
    p["kette"].append(next(x for x in (1, 2, 4) if x != p["kette"][-1]))
p["kette_n"] = [2] * len(p["kette"])
frei = next((i for i in range(M.NPAT) if i not in p["kette"] and not M.muster_leer(p["muster"][i])), None)
if frei is None:                                         # (ab 1.105 spielt eine lange Kette oft jede Variation: dann eine herausnehmen)
    frei = p["kette"][2]
    for i, x in enumerate(p["kette"]):
        if x == frei:
            nachbarn = (p["kette"][i - 1] if i else -1, p["kette"][i + 1] if i + 1 < len(p["kette"]) else -1)
            p["kette"][i] = next(y for y in (1, 2, 4, 6) if y != frei and y not in nachbarn)
k, n, stelle, ersetzt = M.kette_einbauen(p, frei)
pruef(ersetzt and len(k) == M.KETTE_GRENZE and k[stelle] == frei, f"lange Kette ({M.KETTE_GRENZE}): ein ähnliches Element wird ersetzt statt angehängt")

print("7. Start-Variation im Projekt speichern und laden")
p = frisch(80, True)
app.e["var_tippen"] = "waehlen"
m = [i for i in range(M.NPAT) if not M.muster_leer(p["muster"][i])][3]
app.variation_waehlen(m)
pfad = os.path.join(TMP, "projekte", "start.json")
M.speichern(pfad, app.projekt)
pruef(M.laden(pfad).get("start_var") == m, f"gespeichert: start_var = {M.MUSTER_NAMEN[m]}")
frisch(81, True)
app.laden(pfad)
runden(0.3)
pruef(app.start_variation() == m, "nach dem Laden zeigt die Anzeige wieder „▶ startet hier“ an derselben Variation")
app.play()
pruef(laeuft_mit(m), "nach dem Laden: Play beginnt dort")
halt()
kaputt = dict(M._packen(app.projekt), start_var="Quatsch")
pruef(M._entpacken(json.loads(json.dumps(kaputt)))["start_var"] is None, "ein kaputter Wert wird beim Laden verworfen")

print("8. Zufallstest")
r = random.Random(7)
p = frisch(90, True)
app.e["var_tippen"] = "sofort"
ausnahmen, falsch_start = [], []
for schritt_ in range(260):
    was = r.random()
    try:
        if was < 0.4:
            app.variation_waehlen(r.randrange(M.NPAT))
        elif was < 0.5:
            app.e["var_tippen"] = r.choice(["sofort", "waehlen", "quatsch"])
        elif was < 0.6:
            app.e["var_wechsel"] = r.choice(["sofort", "schlag", "takt", "phrase"])
        elif was < 0.7:
            app.e["var_ausserhalb"] = r.choice(["einbauen", "neu", "einmal"])
        elif was < 0.78:
            if app.spielt():
                app.panik()
            else:
                soll = app.start_variation()
                app.play()
                if not laeuft_mit(soll, 2):
                    falsch_start.append((schritt_, soll, int(app.z[2])))
        elif was < 0.83:
            app.zurueck()
        elif was < 0.87 and getattr(app, "toast_tipp", None):
            app.toast_tipp()
        elif was < 0.9:
            app.e["lied"] = not app.e["lied"]
        elif was < 0.92:
            app.wuerfeln("Techno")
    except Exception as e:                                      # noqa: BLE001
        ausnahmen.append((schritt_, repr(e)))
    runden(r.choice([0.02, 0.1, 0.3]))
    k = app.projekt.get("kette") or []
    if len(k) > 32 or any(not (0 <= x < M.NPAT) for x in k) or app.kette_pos >= max(1, len(k)):
        ausnahmen.append((schritt_, f"Kette ungültig: {k} pos {app.kette_pos}"))
pruef(not ausnahmen, f"260 wahllose Eingriffe ohne Ausnahme und mit gültiger Kette {ausnahmen[:3]}")
pruef(not falsch_start, f"Play begann immer bei der angezeigten Variation {falsch_start[:3]}")
halt()

app.ton.ende()
pygame.quit()
print("Variationen:", "alles in Ordnung" if not fehler else f"{len(fehler)} FEHLER")
os._exit(1 if fehler else 0)
