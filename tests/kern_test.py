#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kern-Test ohne JACK: jeden Stil erzeugen, 8 Takte rechnen, auf Stille/Übersteuerung/NaN/Tempo prüfen,
MIDI-Clock als Master (24 Ticks je Viertel) und als Slave (folgt einem fremden Tempo), Speichern/Laden."""
import os
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-test-")
os.environ.setdefault("TM_DATEN", TMP)
os.environ["TM_TON_SHM"] = os.path.join(TMP, "zustand")

import numpy as np  # noqa: E402

import generator  # noqa: E402
import klang  # noqa: E402
import maschine  # noqa: E402
import modell  # noqa: E402

RATE, BLOCK = 48000, 256
VORRAT = {}
fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


def neue_maschine():
    m = maschine.Maschine()
    m.rate, m.block = RATE, BLOCK
    m.kern = maschine.Kern(RATE)
    if not VORRAT:
        for i in range(len(klang.NAMEN)):
            VORRAT[i] = klang.wav_lesen(klang.pfad(maschine.DATEN, i), RATE)
        for name in klang.frei_liste():
            VORRAT[klang.frei_slot(name)] = klang.wav_lesen(klang.frei_pfad(name), RATE)
    for slot, daten in VORRAT.items():
        m.kern.sample_setzen(slot, daten)
    return m


def rechnen(m, sek, midi_fn=None, ein=None):
    n = int(sek * RATE / BLOCK)
    aus = np.zeros((n * BLOCK, 2), np.float32)
    a, b = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)
    raus = []
    for i in range(n):
        midi = midi_fn(i * BLOCK) if midi_fn else []
        e = ein[i * BLOCK:(i + 1) * BLOCK] if ein is not None else None
        for off, d in m.kern.block(BLOCK, e, e, a, b, midi):
            raus.append((i * BLOCK + off, d))
        aus[i * BLOCK:(i + 1) * BLOCK, 0] = a
        aus[i * BLOCK:(i + 1) * BLOCK, 1] = b
    return aus, raus


print("Klänge bauen")
t0 = time.time()
klang.werk_bauen(maschine.DATEN, RATE)
print(f"  {len(klang.NAMEN)} Klänge in {time.time() - t0:.1f} s")
for i, n in enumerate(klang.NAMEN):
    x = klang.wav_lesen(klang.pfad(maschine.DATEN, i), RATE)
    if not (np.isfinite(x).all() and 0.5 < np.max(np.abs(x)) <= 1.0 and len(x) > 1000):
        pruef(False, f"Klang {n} ist kaputt")

print("Freie Klänge (CC0)")
frei = klang.frei_liste()
pruef(len(frei) >= 150 and os.path.isfile(os.path.join(klang.FREI_ORDNER, "LIZENZ.md")), f"{len(frei)} freie Klänge mit Lizenz-Nachweis")
lizenz = open(os.path.join(klang.FREI_ORDNER, "LIZENZ.md"), encoding="utf-8").read()
pruef(all(f"| {n} |" in lizenz for n in frei), "jeder freie Klang steht mit Quelle in LIZENZ.md")
for n in frei:
    x = klang.wav_lesen(klang.frei_pfad(n), RATE)
    if not (np.isfinite(x).all() and 0.3 < np.max(np.abs(x)) <= 1.0 and len(x) > 400):
        pruef(False, f"freier Klang {n} ist kaputt")
for g, _ in klang.GRUPPEN:
    pruef(len(klang.auswahl(g)) >= 8, f"Gruppe {g}: {len(klang.auswahl(g))} Klänge")
alle = {k for g, _ in klang.GRUPPEN for k in klang.auswahl(g)}
gemeint = [k for l in list(generator.KICKS.values()) + list(generator.SNARES.values()) + [generator.HATS_ZU, generator.HATS_OFFEN] for k in l]
pruef(not [k for k in gemeint if k not in alle], f"alle Klänge, die der Würfel kennt, gibt es: {[k for k in gemeint if k not in alle]}")
vielfalt = {(generator.erzeugen("Tekk", saat=s)["spuren"][i]["eigen"], generator.erzeugen("Tekk", saat=s)["spuren"][i]["p"]["sample"]) for s in range(40) for i in (0, 1, 2, 3, 7)}
pruef(len(vielfalt) > 40, f"40 Tekk-Würfe benutzen {len(vielfalt)} verschiedene Klänge")

for stil in generator.STIL_NAMEN:
    print(f"Stil {stil}")
    p = generator.erzeugen(stil, saat=7)
    pruef(generator.erzeugen(stil, saat=7) == p, "gleiche Saat = gleicher Track")
    pruef(all(sp["p"]["typ"] or int(sp["p"]["sample"]) in VORRAT or not VORRAT for sp in p["spuren"]), "alle Sample-Plätze sind belegt")
    m = neue_maschine()
    for b in modell.befehle(p):
        m.befehl(b)
    m.befehl({"c": "muster", "m": 2})
    m.befehl({"c": "g", "k": "clock_out", "v": 1})
    m.befehl({"c": "play", "an": 1})
    bpm = p["g"]["bpm"]
    sek = 8 * 4 * 60 / bpm
    t0 = time.perf_counter()
    aus, midi = rechnen(m, sek)
    dauer = time.perf_counter() - t0
    spitze = float(np.max(np.abs(aus)))
    rms = float(np.sqrt(np.mean(aus ** 2)))
    pruef(np.isfinite(aus).all(), "keine NaN")
    pruef(0.3 < spitze <= 1.0, f"Spitze {spitze:.2f}")
    pruef(0.05 < rms < 0.6, f"Lautheit (RMS) {rms:.3f}")
    pruef(dauer / sek < 0.25, f"Rechenlast {dauer / sek * 100:.1f} % (auf diesem Rechner)")
    ticks = [f for f, d in midi if d == b"\xf8"]
    soll = sek * bpm / 60 * 24
    pruef(abs(len(ticks) - soll) <= 2 and midi[0][1] == b"\xfa", f"MIDI-Clock: {len(ticks)} Ticks (soll {soll:.0f}), Start gesendet")
    abst = np.diff(ticks)
    pruef(abst.max() - abst.min() <= 2, f"Clock-Abstand gleichmäßig ({abst.min()}–{abst.max()} Samples)")
    z = m.kern.zustand()
    pruef(z[0] == 1 and z[2] == 2, "spielt Muster A3")
    print(f"    Limiter greift bis {z[61]:.2f}")
    # Kick auf jeder Viertel? (Tiefton-Energie im Takt)
    if stil == "Tekk":
        klang.wav_schreiben(os.path.join(TMP, "tekk.wav"), aus[:, 0], RATE)
        viertel = int(RATE * 60 / bpm)
        mono = np.abs(aus[:, 0])
        an = [mono[i * viertel:i * viertel + viertel // 8].mean() for i in range(1, 16)]
        zw = [mono[i * viertel + viertel // 2 - 200:i * viertel + viertel // 2 + 200].mean() for i in range(1, 16)]
        pruef(np.mean(an) > 0.12, f"Kick auf den Vierteln hörbar ({np.mean(an):.2f} / dazwischen {np.mean(zw):.2f})")

print("Effekte, Eingang, Live-Noten")
p = generator.erzeugen("Acid", saat=3)
m = neue_maschine()
for b in modell.befehle(p):
    m.befehl(b)
m.befehl({"c": "g", "k": "in_gain", "v": 1.0})
m.befehl({"c": "g", "k": "in_rev", "v": 0.8})
t = np.arange(RATE * 2) / RATE
ein = (0.3 * np.sin(2 * np.pi * 220 * t) * (t < 0.5)).astype(np.float32)
aus, _ = rechnen(m, 2.0, ein=ein)
pruef(np.abs(aus[:RATE // 2]).max() > 0.1, "Eingang ist zu hören")
pruef(np.abs(aus[int(RATE * 0.7):RATE]).max() > 0.003, "Eingang hat Hall-Fahne")
m.befehl({"c": "play", "an": 1})
for k, v in (("stutter", 1.0), ("fill", 1), ("build", 1), ("filter", 0.2), ("breakmask", 1), ("drive", 0.7)):
    m.befehl({"c": "g", "k": k, "v": v})
    aus, _ = rechnen(m, 1.0)
    pruef(np.isfinite(aus).all() and np.abs(aus).max() <= 1.0, f"{k}: sauber")
for k in ("stutter", "fill", "build", "breakmask"):
    m.befehl({"c": "g", "k": k, "v": 0})
m.befehl({"c": "g", "k": "filter", "v": 0.5})
m.befehl({"c": "g", "k": "rec", "v": 1})
m.befehl({"c": "g", "k": "midi_track", "v": 5})
ev = {10 * BLOCK: [(10, bytes([0x90, 50, 100]))], 30 * BLOCK: [(0, bytes([0x80, 50, 0]))]}
rechnen(m, 0.5, midi_fn=lambda f: ev.get(f, []))
z = m.kern.zustand()
pruef(z[19] >= 1 and int(z[20]) == 5, f"Live-Note wird zum Aufnehmen gemeldet (Spur {int(z[20]) + 1}, Schritt {int(z[21]) + 1})")
m.befehl({"c": "play", "an": 0})
aus, _ = rechnen(m, 6.0)
pruef(np.abs(aus[-RATE:]).max() < 0.01, "nach Stop wird es still")

print("MIDI-Clock als Slave")
p = generator.erzeugen("Techno", saat=5)
m = neue_maschine()
for b in modell.befehle(p):
    m.befehl(b)
m.befehl({"c": "g", "k": "clock_src", "v": 1})
fremd = 141.0
tick = RATE * 60 / fremd / 24
zeiten = [int(RATE * 0.2 + i * tick) for i in range(24 * 4 * 6)]
plan = {}
plan.setdefault((zeiten[24] - 1) // BLOCK, []).append(((zeiten[24] - 1) % BLOCK, b"\xfa"))
for f in zeiten:
    plan.setdefault(f // BLOCK, []).append((f % BLOCK, b"\xf8"))
aus, _ = rechnen(m, 9.0, midi_fn=lambda f: plan.get(f // BLOCK, []))
z = m.kern.zustand()
pruef(abs(z[4] - fremd) < 0.5, f"erkennt das fremde Tempo ({z[4]:.1f} statt {fremd})")
pruef(z[0] == 1 and np.abs(aus[RATE * 2:]).max() > 0.2, "startet mit dem fremden Start und spielt")
schritte_soll = (len([f for f in zeiten if f < 9 * RATE - BLOCK]) - 24 - 1) / 6
ist = z[18] * 16 + z[1] % 16
pruef(abs((schritte_soll % 32) - z[1]) <= 1.01, f"Position stimmt (Schritt {z[1]:.0f}, soll {schritte_soll % 32:.1f}) [{ist:.0f}]")

print("Speichern und Laden")
pfad = os.path.join(TMP, "projekte", "x.json")
modell.speichern(pfad, p)
pruef(modell.laden(pfad) == p, "Projekt kommt unverändert zurück")
p2 = generator.spur_wuerfeln(modell.laden(pfad), 1, 5, saat=1)
pruef(p2["muster"][1]["spuren"][5] != p["muster"][1]["spuren"][5] and p2["muster"][1]["spuren"][0] == p["muster"][1]["spuren"][0],
      "eine Spur würfeln lässt die anderen in Ruhe")

print()
if fehler:
    print(f"{len(fehler)} Fehler:", *fehler, sep="\n  ")
    sys.exit(1)
print("Kern-Test: alles in Ordnung")
