#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Berechnet die Klänge für Dubstep und Glitch-Hop und eine satte Bank für Downtempo:

  Dubstep    harte Kicks, große Snares und Claps, Hats, Riser, Impacts, Sub-Drops, Growl- und Reese-Bässe, dunkle Flächen, „Yoi“
  Glitch-Hop knackige, zerbröselte Kicks und Snares, Bit-Hats, Blips, Stotter-Effekte, ein sprechender FM-Bass, Chip-Töne
  Satt       runde Kicks mit Sub-Schwanz, dicke Schicht-Snares, warmer Bass, breite Flächen (Grundton + Quinte + Oktave:
             passt zu Dur und Moll) – für Downtempo, aber auch für die anderen ruhigen Stile

Reine Rechnung (Sinus, Sägezahn, FM, Rauschen, Filter, Hall) – keine fremden Aufnahmen, gemeinfrei (CC0).

  python3 werkzeug/bass_bauen.py      (danach klang_messen.py)
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import klang  # noqa: E402
import psy_bauen as P  # noqa: E402
from psy_bauen import R, SR, T, TAU, blende, env, hall, ph, sat, svf  # noqa: E402

KLAENGE = []
KOPF = "\n## Selbst berechnet: Dubstep, Glitch-Hop und die satte Bank"


def neu(name, x):
    x = np.asarray(x, dtype=np.float64)
    KLAENGE.append((name, x / max(1e-9, np.abs(x).max()) * 0.9))


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12.0)


def krumel(x, bits=8, teiler=3):
    """Bit- und Raten-Reduktion: der „Glitch“-Klang"""
    y = np.repeat(x[::teiler], teiler)[:len(x)]
    stufen = 2 ** (bits - 1)
    return np.round(y * stufen) / stufen


def superseg(f, t, stimmen=7, breite=0.18, seed=1):
    """Mehrere leicht verstimmte Sägezähne (Hz-Abstand in Halbtönen: breite)"""
    r = R(seed)
    x = np.zeros(len(t))
    for k in range(stimmen):
        d = (k - (stimmen - 1) / 2) / max(1, (stimmen - 1) / 2) * breite
        fk = f * 2 ** (d / 12)
        x += 2 * ((fk * t + r.uniform(0, 1)) % 1.0) - 1
    return x / stimmen


def bauen():
    # ================================================================ Dubstep
    for i, (f0, f1, ab, g, kl) in enumerate([(230, 52, 0.30, 2.6, 0.45), (260, 48, 0.26, 3.4, 0.5), (200, 55, 0.36, 2.0, 0.35), (280, 50, 0.22, 4.2, 0.6)]):
        r = R(900 + i)
        t = T(ab * 2.2)
        x = np.sin(ph(f1 + (f0 - f1) * np.exp(-t / 0.028))) * env(t, ab, 0.0004)
        x += kl * svf(r.standard_normal(len(t)), 5000, 0.9) * env(t, 0.004, 0.0001)              # Klick
        x += 0.25 * np.sin(ph(np.full(len(t), f1 * 2))) * env(t, 0.06, 0.0005)                    # Bauch
        neu(f"kick Dubstep {i + 1}", blende(sat(x, g), 0, 0.04))
    for i, (f, cut, ab, raum) in enumerate([(185, 3200, 0.22, 0.35), (210, 4200, 0.18, 0.45), (170, 2600, 0.28, 0.3), (230, 5200, 0.16, 0.55)]):
        r = R(910 + i)
        t = T(0.9)
        koerper = np.sin(ph(f * (1 + 0.8 * np.exp(-t / 0.012)))) * env(t, 0.09, 0.0003)
        rausch = svf(r.standard_normal(len(t)), cut, 0.7, "bp") * env(t, ab, 0.0003)
        h = np.zeros(len(t))                                                                      # Clap-Schicht: vier Stöße
        n = r.standard_normal(len(t))
        for k, ab_ in enumerate((0.0, 0.009, 0.019, 0.028)):
            s = int(ab_ * SR)
            h[s:] += np.exp(-(t[: len(t) - s]) / (0.005 if k < 3 else 0.12))
        clap = svf(n, 1600, 1.2, "bp") * h
        x = sat(0.9 * koerper + 1.1 * rausch + 0.7 * clap, 2.4)
        x = hall(x, 1.1, 0.45, raum, 910 + i)[:len(t)]
        neu(f"snare Dubstep {i + 1}", blende(x, 0, 0.15))
    for i, (cut, ab) in enumerate([(1400, 0.2), (1800, 0.15)]):
        r = R(920 + i)
        t = T(0.7)
        n = r.standard_normal(len(t))
        h = np.zeros(len(t))
        for k, ab_ in enumerate((0.0, 0.01, 0.021, 0.031, 0.04)):
            s = int(ab_ * SR)
            h[s:] += np.exp(-(t[: len(t) - s]) / (0.005 if k < 4 else ab))
        neu(f"snare Dubstep Clap {i + 1}", blende(hall(svf(n, cut, 1.4, "bp") * h, 1.2, 0.5, 0.4, 920 + i)[:len(t)], 0, 0.1))
    for i, (ab, cut) in enumerate([(0.035, 9000), (0.05, 7500), (0.025, 10500)]):
        r = R(930 + i)
        t = T(0.15)
        x = svf(r.standard_normal(len(t)), cut, 0.8, "hp") * env(t, ab, 0.0002)
        x += 0.3 * sum(np.sign(np.sin(TAU * f * t)) for f in (3200, 4870, 6210)) / 3 * env(t, ab * 0.6, 0.0002)
        neu(f"hat Dubstep zu {i + 1}", blende(x, 0, 0.01))
    for i, ab in enumerate([0.35, 0.6]):
        r = R(935 + i)
        t = T(ab * 2.5)
        x = svf(r.standard_normal(len(t)), 7000, 0.7, "hp") * env(t, ab, 0.001)
        x += 0.35 * sum(np.sign(np.sin(TAU * f * t)) for f in (3200, 4870, 6210, 7300)) / 4 * env(t, ab * 0.7, 0.001)
        neu(f"hat Dubstep offen {i + 1}", blende(x, 0, 0.05))
    for i, sek in enumerate([4.0, 6.0, 8.0]):                                                     # Riser: Rauschen öffnet, Ton steigt
        r = R(940 + i)
        t = T(sek)
        a = (t / sek) ** 2
        cut = 300 + 9000 * a
        x = svf(r.standard_normal(len(t)), cut, 1.2 + 2.0 * a.mean(), "bp") * (0.2 + 0.8 * a)
        x += 0.3 * np.sin(ph(hz(48) * 2 ** (2 * a))) * a
        neu(f"fx Riser {i + 1}", blende(hall(x, 1.5, 0.6, 0.25, 940 + i)[:len(t)], 0.05, 0.02))
    for i, (f0, ab) in enumerate([(120, 1.8), (90, 2.6), (150, 1.2)]):                           # Impact: Schlag, Sub, Hallfahne
        r = R(950 + i)
        t = T(ab * 1.6)
        x = np.sin(ph(32 + f0 * np.exp(-t / 0.08))) * env(t, ab * 0.6, 0.0005)
        x += 0.8 * svf(r.standard_normal(len(t)), 1800, 0.6) * env(t, 0.12, 0.0005)
        x = hall(sat(x, 2.0), 2.5, 0.4, 0.45, 950 + i)[:len(t)]
        neu(f"fx Impact {i + 1}", blende(x, 0, 0.3))
    for i, (f0, sek) in enumerate([(hz(43), 1.6), (hz(40), 2.4)]):                                # Sub-Drop: fällt eine Oktave
        t = T(sek)
        f = f0 * 2 ** (-1.5 * t / sek)
        neu(f"fx Sub Drop {i + 1}", blende(sat(np.sin(ph(f)) * env(t, sek * 0.6, 0.005), 1.5), 0, 0.2))
    # Growl: FM-Bass, dessen Formant wandert (wie ein Mund: „wau-ou“) – auf C2 (36), damit er sich nach unten stimmen lässt
    for i, (idx, form, sek) in enumerate([(3.0, (500, 1100), 1.4), (4.5, (350, 900), 1.2), (2.2, (700, 1500), 1.6), (5.5, (420, 1300), 1.0)]):
        r = R(960 + i)
        t = T(sek)
        f = hz(36)
        lfo = 0.5 - 0.5 * np.cos(TAU * (1.5 + i * 0.7) * t)
        mod = (idx * (0.4 + 0.6 * lfo)) * np.sin(TAU * f * 2 * t)
        x = np.sin(TAU * f * t + mod) + 0.6 * superseg(f, t, 3, 0.12, 960 + i)
        x = sat(x, 3.0)
        fo = form[0] + (form[1] - form[0]) * lfo
        x = 0.6 * svf(x, fo, 4.0, "bp") + 0.5 * svf(x, fo * 2.3, 5.0, "bp") + 0.35 * np.sin(TAU * f / 2 * t)
        neu(f"bass Growl {i + 1}", blende(sat(x, 2.0) * env(t, sek * 3, 0.005), 0.003, 0.08))
    for i, (breite, cut) in enumerate([(0.25, 700), (0.4, 1100)]):                                # Reese: zwei Sägezähne, die gegeneinander schweben
        t = T(2.0)
        f = hz(36)
        x = superseg(f, t, 2, breite, 970 + i) + 0.6 * superseg(f * 2, t, 2, breite * 1.3, 975 + i)
        x = svf(sat(x, 1.8), cut, 0.9) + 0.5 * np.sin(TAU * f / 2 * t)
        neu(f"bass Reese {i + 1}", blende(x * env(t, 6.0, 0.01), 0.005, 0.1))
    for i, (breite, cut) in enumerate([(0.22, 1400), (0.35, 900)]):                               # dunkle Fläche: Grundton, Quinte, kleine Sekund-Reibung
        t = T(5.0)
        f = hz(48)
        x = superseg(f, t, 7, breite, 980 + i) + 0.7 * superseg(f * 1.5, t, 5, breite, 985 + i) + 0.4 * superseg(f / 2, t, 3, 0.1, 988 + i)
        x = svf(x, cut * (1 + 0.3 * np.sin(TAU * 0.15 * t)), 0.8)
        neu(f"atmo Dubstep Fläche {i + 1}", blende(hall(x, 2.0, 0.4, 0.35, 980 + i)[:len(t)], 0.4, 0.8))
    for i, (f1, f2) in enumerate([(320, 2200), (420, 1800)]):                                     # „Yoi“: Formant gleitet von „o“ nach „i“
        r = R(990 + i)
        t = T(0.5)
        f = hz(50 + i * 2)
        x = superseg(f, t, 3, 0.1, 990 + i)
        fo = f1 + (f2 - f1) * np.clip(t / 0.25, 0, 1)
        x = svf(x, fo, 6.0, "bp") + 0.6 * svf(x, fo * 1.7, 6.0, "bp")
        neu(f"fx Yoi {i + 1}", blende(sat(x, 2.5) * env(t, 0.3, 0.01), 0.002, 0.08))
    # ================================================================ Glitch-Hop
    for i, (f0, f1, ab, bits) in enumerate([(220, 56, 0.2, 9), (260, 60, 0.16, 7), (190, 52, 0.25, 10)]):
        r = R(1000 + i)
        t = T(ab * 2.0)
        x = np.sin(ph(f1 + (f0 - f1) * np.exp(-t / 0.02))) * env(t, ab, 0.0003)
        x += 0.5 * svf(r.standard_normal(len(t)), 6000, 0.9) * env(t, 0.003, 0.0001)
        neu(f"kick Glitch {i + 1}", blende(krumel(sat(x, 3.2), bits, 2), 0, 0.03))
    for i, (f, cut, ab, bits, fall) in enumerate([(240, 5000, 0.12, 8, 0.0), (200, 3800, 0.15, 6, 0.0), (260, 6200, 0.09, 7, 0.6), (210, 4400, 0.13, 9, 0.35)]):
        r = R(1010 + i)
        t = T(0.4)
        tief = 1 - fall * np.clip(t / 0.3, 0, 1)                                                  # manche fallen nach unten (wie ein Band-Stopp)
        x = 0.8 * np.sin(ph(f * tief * (1 + 0.6 * np.exp(-t / 0.01)))) * env(t, 0.06, 0.0003)
        x += 1.2 * svf(r.standard_normal(len(t)), cut, 0.8, "bp") * env(t, ab, 0.0003)
        neu(f"snare Glitch {i + 1}", blende(krumel(sat(x, 3.0), bits, 2 + i % 2), 0, 0.04))
    for i, (ab, teiler) in enumerate([(0.03, 2), (0.045, 4), (0.02, 3)]):
        r = R(1020 + i)
        t = T(0.12)
        x = svf(r.standard_normal(len(t)), 8000, 0.8, "hp") * env(t, ab, 0.0002)
        neu(f"hat Glitch zu {i + 1}", blende(krumel(x, 6, teiler), 0, 0.01))
    for i, (midi, art, ab) in enumerate([(84, "sin", 0.05), (79, "quad", 0.04), (91, "sin", 0.03), (72, "quad", 0.08), (88, "fm", 0.05), (76, "fm", 0.07)]):
        t = T(0.2)
        f = hz(midi)
        if art == "sin":
            x = np.sin(TAU * f * t)
        elif art == "quad":
            x = np.sign(np.sin(TAU * f * t))
        else:
            x = np.sin(TAU * f * t + 3 * np.exp(-t / 0.02) * np.sin(TAU * f * 3.5 * t))
        neu(f"perc Glitch Blip {i + 1}", blende(krumel(x * env(t, ab, 0.0005), 7, 2), 0, 0.01))
    for i, (wdh, sek) in enumerate([(8, 0.5), (12, 0.6), (6, 0.45)]):                             # Stotter: ein Schnipsel, immer schneller wiederholt
        r = R(1030 + i)
        stueck = svf(r.standard_normal(int(SR * 0.04)), 2500 + 900 * i, 1.5, "bp") + 0.5 * np.sin(TAU * hz(60 + 3 * i) * np.arange(int(SR * 0.04)) / SR)
        x = np.zeros(int(SR * sek))
        pos = 0
        for k in range(wdh):
            schritt_ = int(SR * sek / wdh * (1 - 0.5 * k / wdh))
            seg = stueck[:min(len(stueck), schritt_)] * (1 - 0.6 * k / wdh)
            if pos + len(seg) > len(x):
                break
            x[pos:pos + len(seg)] += seg
            pos += schritt_
        neu(f"fx Glitch Stotter {i + 1}", blende(krumel(x, 8, 2), 0, 0.02))
    for i, (wah, sek) in enumerate([((300, 1400), 0.6), ((450, 2000), 0.45)]):                    # sprechender FM-Bass (C2)
        t = T(sek)
        f = hz(36)
        x = np.sin(TAU * f * t + 2.5 * np.exp(-t / 0.15) * np.sin(TAU * f * t)) + 0.5 * np.sign(np.sin(TAU * f * t))
        fo = wah[0] + (wah[1] - wah[0]) * np.sin(np.pi * np.clip(t / (sek * 0.7), 0, 1))
        x = 0.7 * svf(x, fo, 3.5, "bp") + 0.5 * svf(x, 180, 0.7)
        neu(f"bass Glitch Talk {i + 1}", blende(sat(x, 2.2) * env(t, sek * 2, 0.003), 0.002, 0.05))
    for i, (duty, ab) in enumerate([(0.5, 0.25), (0.25, 0.18)]):                                  # Chip-Ton (C5)
        t = T(ab * 3)
        f = hz(72)
        x = np.where((f * t) % 1.0 < duty, 1.0, -1.0) * env(t, ab, 0.001)
        neu(f"ton Chip {i + 1}", blende(krumel(x, 6, 2), 0, 0.03))
    # ================================================================ Satt (Downtempo und die anderen Ruhigen)
    for i, (f0, f1, ab, g) in enumerate([(150, 47, 0.45, 1.6), (170, 50, 0.38, 2.0), (135, 44, 0.55, 1.4), (190, 52, 0.32, 2.4)]):
        r = R(1100 + i)
        t = T(ab * 2.2)
        x = np.sin(ph(f1 + (f0 - f1) * np.exp(-t / 0.035))) * env(t, ab, 0.0008)
        x += 0.2 * svf(r.standard_normal(len(t)), 2500, 0.8) * env(t, 0.004, 0.0002)             # weicher Schlegel
        x = sat(x, g)
        x = svf(x, 6000, 0.7)
        neu(f"kick Satt {i + 1}", blende(x, 0, 0.06))
    for i, (f, cut, ab, raum) in enumerate([(180, 2600, 0.2, 0.25), (200, 3200, 0.16, 0.2), (165, 2200, 0.24, 0.3), (215, 3600, 0.14, 0.18)]):
        r = R(1110 + i)
        t = T(0.6)
        koerper = np.sin(ph(f * (1 + 0.5 * np.exp(-t / 0.015)))) * env(t, 0.11, 0.0004)
        rausch = svf(r.standard_normal(len(t)), cut, 0.7, "bp") * env(t, ab, 0.0004)
        rand = 0.4 * np.sin(TAU * f * 2.3 * t) * env(t, 0.02, 0.0002)                             # Rand: der Stock trifft den Reifen
        x = sat(1.1 * koerper + rausch + rand, 1.8)
        x = svf(hall(x, 0.7, 0.3, raum, 1110 + i)[:len(t)], 7000, 0.7)
        neu(f"snare Satt {i + 1}", blende(x, 0, 0.08))
    for i, (cut, sub) in enumerate([(500, 0.8), (800, 0.6)]):                                     # warmer Bass (C2): Säge gefiltert + Sinus-Sub
        t = T(1.6)
        f = hz(36)
        x = svf(superseg(f, t, 3, 0.08, 1120 + i), cut * (1 + 1.2 * np.exp(-t / 0.08)), 0.9) + sub * np.sin(TAU * f * t)
        neu(f"bass Satt {i + 1}", blende(sat(x, 1.6) * env(t, 3.0, 0.004), 0.002, 0.15))
    for i, (cut, breite, oben) in enumerate([(1800, 0.15, 0.5), (1200, 0.22, 0.3), (2600, 0.12, 0.6)]):   # breite Fläche: C3 + G3 + C4
        t = T(6.0)
        f = hz(48)
        x = superseg(f, t, 7, breite, 1130 + i) + 0.75 * superseg(f * 1.5, t, 5, breite, 1135 + i) + oben * superseg(f * 2, t, 5, breite, 1138 + i)
        x = svf(x, cut * (1 + 0.25 * np.sin(TAU * 0.11 * t + i)), 0.75)
        neu(f"atmo Satt Fläche {i + 1}", blende(hall(x, 2.2, 0.35, 0.3, 1130 + i)[:len(t)], 0.6, 1.0))


if __name__ == "__main__":
    bauen()
    for name, x in KLAENGE:
        if not np.isfinite(x).all() or np.abs(x).max() < 1e-4:
            raise SystemExit(f"{name}: kaputt")
        pfad = os.path.join(P.ZIEL, name + ".wav")
        klang.wav_schreiben(pfad, x, SR)
    liz = os.path.join(P.ZIEL, "LIZENZ.md")
    text = open(liz, encoding="utf-8").read()
    teile = text.split(KOPF)
    rest = teile[1].split("\n## ", 1)[1] if len(teile) > 1 and "\n## " in teile[1] else ""
    text = teile[0].rstrip("\n") + (KOPF + "\n\nDiese Klänge hat `werkzeug/bass_bauen.py` errechnet (Sinus, Sägezahn, FM, Rauschen, Filter, Hall, "
                                    "Bit-Reduktion) – keine fremden Aufnahmen. Sie stehen ebenfalls unter CC0.\n\n" + ", ".join(n for n, _ in KLAENGE) + "\n")
    if rest:
        text += "\n## " + rest
    open(liz, "w", encoding="utf-8").write(text)
    print(len(KLAENGE), "Klänge berechnet")
