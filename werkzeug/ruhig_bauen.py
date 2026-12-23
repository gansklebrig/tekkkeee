#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Berechnet die ruhige Klang-Bank der Tekk-Maschine: Dub, Downtempo, Gemütliches. Tiefe weiche Kicks, Rimshots,
staubige Snares und Hats, Sub- und Dub-Bässe, E-Pianos, Orgeln, Dub-Akkorde, Zupfer, warme Flächen, Chöre, Dub-Sirenen,
Knistern, Bandstopp, Regen, Vögel. Reine Rechnung (Sinus, Säge, Rauschen, Filter, Hall) – keine fremden Aufnahmen,
die Ergebnisse sind gemeinfrei (CC0). Alles Tonale ist auf C gestimmt.

  python3 werkzeug/ruhig_bauen.py      (hängt seinen Abschnitt an samples/frei/LIZENZ.md an)"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import klang  # noqa: E402
from psy_bauen import R, SR, T, TAU, ZIEL, blende, env, fein, hall, ph, saege, sat, svf  # noqa: E402

K = []


def neu(name, x, pegel=0.9):
    x = np.asarray(x, dtype=np.float64)
    K.append((name, x / max(1e-9, np.abs(x).max()) * pegel))


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12.0)


def lp1(x, f):
    """einfacher Tiefpass (ein Pol) – weich, ohne Resonanz"""
    a = 1 - np.exp(-TAU * f / SR)
    y = np.empty_like(x)
    s = 0.0
    for i in range(len(x)):
        s += a * (x[i] - s)
        y[i] = s
    return y


def zupf(midi, sek, hell=0.5, seed=1):
    """gezupfte Saite (Karplus-Strong)"""
    n = int(SR / hz(midi))
    buf = R(seed).uniform(-1, 1, n)
    buf = lp1(buf, 800 + 9000 * hell)
    raus = np.empty(int(SR * sek))
    d = 0.996 - 0.004 * (1 - hell)
    for i in range(0, len(raus), n):
        raus[i:i + n] = buf[:len(raus[i:i + n])]
        buf = d * 0.5 * (buf + np.roll(buf, 1))
    return raus


def epiano(midi, sek, biss=1.0, zinke=0.25):
    """FM-E-Piano: Träger + Modulator im Verhältnis 1, dazu eine kurze helle „Zinke“"""
    t = T(sek)
    f = hz(midi)
    idx = biss * 2.2 * np.exp(-t / 0.35) + 0.25
    x = np.sin(TAU * f * t + idx * np.sin(TAU * f * t)) * np.exp(-t / (1.1 * sek / 2.5))
    x += zinke * np.sin(TAU * f * 14 * t + 0.5 * np.sin(TAU * f * t)) * np.exp(-t / 0.05)
    return x * np.minimum(1, t / 0.002)


def orgel(midi, sek, zuege=(1, 0.8, 0.5, 0.0, 0.3), klick=0.2):
    t = T(sek)
    f = hz(midi)
    x = sum(a * np.sin(TAU * f * v * t) for a, v in zip(zuege, (0.5, 1, 2, 3, 4)))
    x += klick * np.sin(TAU * f * 6 * t) * np.exp(-t / 0.006)
    return x * np.minimum(1, t / 0.004)


def flaeche(noten, sek, hell=1200, breite=0.006, seed=1, ein=1.2):
    t = T(sek)
    r = R(seed)
    x = np.zeros(len(t))
    for n in noten:
        for k in range(5):
            f = hz(n) * (1 + r.uniform(-breite, breite))
            x += saege(np.full(len(t), f) * (1 + 0.002 * np.sin(TAU * r.uniform(0.1, 0.5) * t + r.uniform(0, 6))))
    x = svf(x, hell * (0.6 + 0.4 * np.minimum(1, t / (ein * 1.5))), 0.8)
    return x * np.minimum(1, t / ein)


def bauen():
    # ---- Kicks: tief, rund, wenig Klick ----
    for i, (f0, f1, fall, ab, klick, g) in enumerate([(120, 46, 0.05, 0.32, 0.1, 1.2), (95, 41, 0.07, 0.42, 0.05, 1.0),
                                                      (140, 50, 0.035, 0.26, 0.2, 1.5), (80, 38, 0.09, 0.5, 0.02, 1.0)]):
        t = T(0.8)
        x = np.sin(ph(f1 + (f0 - f1) * np.exp(-t / fall))) * env(t, ab, 0.002)
        x += klick * svf(R(10 + i).standard_normal(len(t)), 1800, 1, "bp") * np.exp(-t / 0.004)
        neu(f"kick Dub {i + 1}", blende(sat(x, g), 0, 0.05))
    for i, (f0, f1, ab) in enumerate([(160, 55, 0.2), (130, 60, 0.16), (110, 48, 0.24)]):
        t = T(0.5)
        x = np.sin(ph(f1 + (f0 - f1) * np.exp(-t / 0.03))) * env(t, ab, 0.001) + 0.12 * lp1(R(20 + i).standard_normal(len(t)), 900) * np.exp(-t / 0.02)
        neu(f"kick Samt {i + 1}", blende(sat(x, 1.3), 0, 0.04))
    for i in range(2):                                             # staubig: gröber aufgelöst, etwas Rauschen
        t = T(0.45)
        x = np.sin(ph(52 + 90 * np.exp(-t / 0.035))) * env(t, 0.2 + 0.05 * i, 0.001)
        x = np.round(sat(x, 1.8) * 24) / 24 + 0.02 * R(30 + i).standard_normal(len(t)) * np.exp(-t / 0.2)
        neu(f"kick Staub {i + 1}", blende(lp1(x, 3500), 0, 0.04))
    # ---- Snares, Rims, Schnipser ----
    for i, (f, ab) in enumerate([(820, 0.02), (1150, 0.016), (640, 0.028), (1700, 0.012)]):
        t = T(0.18)
        x = np.sin(TAU * f * t) * np.exp(-t / ab) + 0.6 * np.sin(TAU * f * 2.31 * t) * np.exp(-t / (ab * 0.6))
        x += 0.5 * svf(R(40 + i).standard_normal(len(t)), 3200, 1.5, "bp") * np.exp(-t / 0.006)
        neu(f"snare Dub Rim {i + 1}", blende(x, 0, 0.02), 0.85)
    for i, (ton_, ab_r, hell) in enumerate([(185, 0.11, 4200), (210, 0.14, 3400), (165, 0.09, 5000), (230, 0.18, 2800)]):
        t = T(0.4)
        x = 0.6 * np.sin(ph(ton_ * (1 + 0.3 * np.exp(-t / 0.01)))) * np.exp(-t / 0.06)
        x += lp1(svf(R(50 + i).standard_normal(len(t)), 1800, 0.7, "hp"), hell) * np.exp(-t / ab_r)
        neu(f"snare Staub {i + 1}", blende(sat(x, 1.2), 0.0005, 0.04), 0.85)
    for i, f in enumerate([2100, 2700]):
        t = T(0.12)
        x = svf(R(60 + i).standard_normal(len(t)), f, 3, "bp") * (np.exp(-t / 0.008) + 0.5 * np.exp(-np.abs(t - 0.012) / 0.004))
        neu(f"snare Schnipser {i + 1}", blende(x, 0, 0.02), 0.8)
    # ---- Hats: weich, nicht spitz ----
    for i, (f, ab, tp) in enumerate([(6500, 0.022, 9000), (7500, 0.03, 10000), (5500, 0.018, 8000), (8500, 0.04, 11000), (7000, 0.012, 9500)]):
        t = T(0.15)
        x = lp1(svf(R(70 + i).standard_normal(len(t)), f, 1.2, "hp"), tp) * env(t, ab, 0.0008)
        neu(f"hat Staub {i + 1}", blende(x, 0, 0.02), 0.7)
    for i, (ab, f) in enumerate([(0.16, 6000), (0.24, 7000), (0.34, 6500)]):
        t = T(0.7)
        r = R(80 + i)
        x = sum(np.sign(np.sin(TAU * fr * t + r.uniform(0, 6))) for fr in (3170, 4210, 5330, 6480, 7810, 9050))
        x = lp1(svf(x + 2 * r.standard_normal(len(t)), f, 1, "hp"), 10500) * env(t, ab, 0.002)
        neu(f"hat Staub offen {i + 1}", blende(x, 0, 0.05), 0.7)
    for i, (ein, ab) in enumerate([(0.02, 0.05), (0.035, 0.07), (0.012, 0.035)]):
        t = T(0.25)
        x = lp1(svf(R(90 + i).standard_normal(len(t)), 5200, 1.5, "bp"), 9000) * np.minimum(1, t / ein) * np.exp(-np.maximum(0, t - ein) / ab)
        neu(f"hat Rassel weich {i + 1}", blende(x, 0.002, 0.03), 0.7)
    # ---- Bässe ----
    for i, (ober, ab, sek) in enumerate([(0.0, 0.9, 1.6), (0.15, 0.6, 1.2), (0.3, 1.2, 2.0)]):
        t = T(sek)
        f = hz(36)
        x = (np.sin(TAU * f * t) + ober * np.sin(TAU * 2 * f * t) + 0.5 * ober * np.sin(TAU * 3 * f * t)) * np.minimum(1, t / 0.006) * np.exp(-t / ab)
        neu(f"bass Sub {i + 1}", blende(x, 0, 0.08))
    for i, (cut, ab, g) in enumerate([(320, 0.5, 1.5), (500, 0.35, 2.0), (220, 0.8, 1.2), (700, 0.25, 2.5)]):
        t = T(1.4)
        f = hz(36) * (1 + 0.02 * np.exp(-t / 0.02))
        x = 2 * np.abs(saege(f)) - 1 + 0.6 * np.sin(ph(f))                       # Dreieck + Sinus
        x = svf(x + 0.3 * saege(f), cut * (1 + 2 * np.exp(-t / 0.08)), 1.2) * np.minimum(1, t / 0.004) * np.exp(-t / ab)
        neu(f"bass Dub {i + 1}", blende(sat(x, g), 0, 0.06))
    for i, (v, cut) in enumerate([(0.008, 260), (0.014, 380)]):
        t = T(2.0)
        f = np.full(len(t), hz(36))
        x = svf(saege(f * (1 - v)) + saege(f * (1 + v)) + 0.5 * saege(f * 0.5), cut, 1.0) * np.minimum(1, t / 0.01) * np.exp(-t / 1.4)
        neu(f"bass Reese weich {i + 1}", blende(sat(x, 1.5), 0, 0.1))
    for i, (cut, hub, ab) in enumerate([(180, 6, 0.5), (240, 10, 0.3)]):
        t = T(1.2)
        f = np.full(len(t), hz(36))
        x = svf(saege(f) + 0.4 * np.sign(saege(f * 0.5)), cut * (1 + hub * np.exp(-t / 0.09)), 2.2) * np.minimum(1, t / 0.003) * np.exp(-t / ab)
        neu(f"bass Warm {i + 1}", blende(sat(x, 1.6), 0, 0.06))
    # ---- Tasten ----
    for i, (m, biss, sek) in enumerate([(48, 0.8, 2.6), (60, 1.0, 2.4), (67, 1.0, 2.2), (72, 1.2, 2.0), (60, 0.35, 2.6)]):
        neu(f"taste Rhodes {i + 1}", blende(epiano(m, sek, biss), 0, 0.15), 0.85)
    for i, (m, biss) in enumerate([(48, 2.2), (60, 2.0)]):
        t = T(2.0)
        x = epiano(m, 2.0, biss, zinke=0.1) * (1 + 0.25 * np.sin(TAU * 5.5 * t))
        neu(f"taste Wurli {i + 1}", blende(sat(x, 1.4), 0, 0.12), 0.85)
    for i, (m, zuege, sek) in enumerate([(48, (1, 0.8, 0.5, 0.0, 0.3), 1.6), (60, (0.8, 1, 0.2, 0.4, 0.0), 1.4), (60, (1, 1, 1, 0.6, 0.6), 1.2), (36, (1, 0.6, 0.0, 0.0, 0.0), 1.6)]):
        x = orgel(m, sek, zuege) * np.exp(-T(sek) / (sek * 0.9))
        neu(f"taste Dub Orgel {i + 1}", blende(x, 0, 0.08), 0.8)
    # ---- Dub-Akkorde: kurze Schläge, bewusst offen gebaut (Grundton + Quinte + None / Septime), passen über Dur wie Moll ----
    for i, (noten, art, ab) in enumerate([((60, 67, 74), "orgel", 0.22), ((60, 67, 70, 74), "orgel", 0.3), ((60, 67, 72), "saege", 0.18),
                                          ((60, 65, 67, 72), "saege", 0.25), ((60, 67, 74), "epiano", 0.5), ((48, 60, 67), "saege", 0.35)]):
        sek = 0.9
        t = T(sek)
        if art == "orgel":
            x = sum(orgel(n, sek, (0.6, 1, 0.5, 0.2, 0.3), 0.3) for n in noten)
        elif art == "epiano":
            x = sum(epiano(n, sek, 1.3) for n in noten)
        else:
            x = svf(sum(saege(np.full(len(t), hz(n) * d)) for n in noten for d in (0.996, 1.004)), 900 * (1 + 3 * np.exp(-t / 0.06)), 1.4)
        neu(f"ton Dub Akkord {i + 1}", blende(x * np.minimum(1, t / 0.003) * np.exp(-t / ab), 0, 0.05), 0.8)
    # ---- Zupfer, Glöckchen ----
    for i, (m, hell, sek) in enumerate([(48, 0.35, 2.2), (60, 0.5, 2.0), (67, 0.6, 1.8), (72, 0.8, 1.5), (36, 0.3, 2.4)]):
        neu(f"saite Zupfer {i + 1}", blende(zupf(m, sek, hell, 100 + i), 0, 0.15), 0.85)
    for i, (m, ab) in enumerate([(72, 0.8), (79, 0.6), (84, 0.5), (67, 1.1)]):
        t = T(2.0)
        f = hz(m)
        x = np.sin(TAU * f * t) * np.exp(-t / ab) + 0.3 * np.sin(TAU * f * 2.76 * t) * np.exp(-t / (ab * 0.3)) + 0.12 * np.sin(TAU * f * 5.4 * t) * np.exp(-t / (ab * 0.12))
        neu(f"ton Glöckchen weich {i + 1}", blende(x * np.minimum(1, t / 0.002), 0, 0.2), 0.75)
    for i, (m, tiefe) in enumerate([(60, 3.0), (72, 2.0), (55, 4.0)]):
        t = T(1.2)
        f = hz(m)
        x = np.sin(TAU * f * t + tiefe * np.exp(-t / 0.08) * np.sin(TAU * f * 3.5 * t)) * np.exp(-t / 0.4)
        neu(f"ton Kalimba weich {i + 1}", blende(x * np.minimum(1, t / 0.001), 0, 0.1), 0.8)
    # ---- Flächen, Streicher, Chor (Grundton + Quinte: passt zu jeder Tonart) ----
    for i, (noten, hell, br) in enumerate([((48, 55, 60), 900, 0.006), ((48, 55), 1400, 0.009), ((36, 48, 55), 600, 0.005), ((60, 67, 72), 1800, 0.007)]):
        neu(f"atmo Fläche warm {i + 1}", blende(flaeche(noten, 4.0, hell, br, 200 + i), 0.02, 0.6), 0.75)
    for i, (noten, hell) in enumerate([((48, 60), 2600), ((60, 67), 3200)]):
        t = T(4.0)
        x = flaeche(noten, 4.0, hell, 0.004, 210 + i, ein=0.5) * (1 + 0.08 * np.sin(TAU * 5.2 * t))
        neu(f"atmo Streicher weich {i + 1}", blende(x, 0.02, 0.5), 0.75)
    for i, (m, vokal) in enumerate([(48, (700, 1150)), (60, (600, 1000)), (55, (350, 800))]):
        t = T(4.0)
        roh = flaeche((m,), 4.0, 6000, 0.005, 220 + i, ein=0.8)
        x = svf(roh, vokal[0], 5, "bp") + 0.6 * svf(roh, vokal[1], 6, "bp") + 0.15 * svf(roh, 2700, 6, "bp")
        neu(f"atmo Chor {i + 1}", blende(x, 0.05, 0.6), 0.75)
    for i, m in enumerate([60, 72]):
        t = T(4.0)
        r = R(230 + i)
        x = sum(np.sin(TAU * hz(m) * v * t * (1 + r.uniform(-0.002, 0.002)) + r.uniform(0, 6)) * (0.5 + 0.5 * np.sin(TAU * r.uniform(0.1, 0.4) * t + r.uniform(0, 6))) / v
                for v in (1, 1.5, 2, 3, 4))
        neu(f"atmo Fläche Glas {i + 1}", blende(hall(x * np.minimum(1, t / 1.0), 2.0, 0.5, 0.4, 5 + i)[:len(t)], 0.02, 0.6), 0.7)
    # ---- Effekte ----
    for i, (f, hub, lfo, form) in enumerate([(700, 0.5, 6, "sinus"), (900, 0.7, 3, "saege"), (500, 0.8, 9, "eck"), (1100, 0.4, 1.2, "sinus")]):
        def sirene(f=f, hub=hub, lfo=lfo, form=form):
            t = T(2.5)
            l = {"sinus": np.sin(TAU * lfo * t), "saege": 2 * ((lfo * t) % 1) - 1, "eck": np.sign(np.sin(TAU * lfo * t))}[form]
            # rundes Rechteck statt hartem (ab 1.100): dieselbe Sirene, ohne die scharfen Kanten, die gekratzt haben
            return np.tanh(3.0 * np.sin(ph(f * (1 + hub * l)))) * np.exp(-t / 2.5)
        neu(f"fx Dub Sirene {i + 1}", blende(lp1(fein(sirene), 4500), 0.005, 0.3), 0.6)
    t = T(3.0)
    r = R(300)
    x = np.zeros(len(t))
    for p in r.integers(0, len(t) - 50, 260):
        x[p:p + 30] += r.uniform(0.2, 1) * r.choice([-1, 1]) * np.exp(-np.arange(30) / r.uniform(1.5, 6))
    neu("fx Vinyl Knistern", blende(lp1(x, 6000) + 0.03 * lp1(r.standard_normal(len(t)), 2500), 0.05, 0.3), 0.5)
    for i, sek in enumerate([1.2, 2.0]):
        t = T(sek)
        f = 440 * (1 - t / sek) ** 2 + 20
        x = (saege(f) + 0.5 * np.sin(ph(f * 1.5))) * (1 - t / sek) ** 0.5
        neu(f"fx Bandstopp {i + 1}", blende(lp1(x, 3000), 0.002, 0.05), 0.7)
    t = T(3.0)
    r = R(310)
    x = svf(r.standard_normal(len(t)), 5000, 0.6, "hp") * 0.25
    for p in r.integers(0, len(t) - 400, 90):
        n = np.arange(400)
        x[p:p + 400] += r.uniform(0.2, 0.8) * np.sin(TAU * r.uniform(1500, 5000) * n / SR) * np.exp(-n / r.uniform(20, 70))
    neu("fx Regen", blende(lp1(x, 9000), 0.3, 0.5), 0.5)
    t = T(3.0)
    x = svf(R(320).standard_normal(len(t)), 500 + 900 * np.sin(np.pi * t / 3.0) ** 2, 0.7) * np.sin(np.pi * t / 3.0) ** 2
    neu("fx Meer", blende(x, 0.1, 0.3), 0.6)
    for i, (f0, f1, n_) in enumerate([(2800, 4200, 5), (3600, 2600, 3), (4500, 5200, 8)]):
        t = T(0.9)
        x = np.zeros(len(t))
        for k in range(n_):
            a = int((0.05 + k * 0.1) * SR)
            tt = T(0.07)
            x[a:a + len(tt)] += np.sin(ph(f0 + (f1 - f0) * tt / 0.07 + 300 * np.sin(TAU * 40 * tt))) * np.sin(np.pi * tt / 0.07) ** 2
        neu(f"fx Vogel {i + 1}", blende(x, 0, 0.05), 0.55)
    for i, (m, zeit, rueck) in enumerate([(72, 0.19, 0.6), (79, 0.14, 0.7), (60, 0.25, 0.55)]):
        t = T(2.5)
        x = np.zeros(len(t))
        tt = T(0.12)
        blip = np.sin(TAU * hz(m) * tt) * np.exp(-tt / 0.03)
        a, g = 0, 1.0
        while a + len(blip) < len(x) and g > 0.02:
            x[a:a + len(blip)] += g * blip
            a += int(zeit * SR)
            g *= rueck
            blip = lp1(blip, 2500)
        neu(f"fx Echo Tropfen {i + 1}", blende(x, 0, 0.1), 0.7)
    # ---- Percussion ----
    for i, (f, ab) in enumerate([(98, 0.25), (131, 0.2), (165, 0.16)]):
        t = T(0.6)
        x = np.sin(ph(f * (1 + 0.5 * np.exp(-t / 0.03)))) * env(t, ab, 0.002) + 0.08 * lp1(R(400 + i).standard_normal(len(t)), 1500) * np.exp(-t / 0.02)
        neu(f"perc Dub Tom {i + 1}", blende(x, 0, 0.05), 0.85)
    for i, (f, hub) in enumerate([(900, 1.6), (1400, 1.3), (600, 2.0)]):
        t = T(0.2)
        x = np.sin(ph(f * (1 + (hub - 1) * np.minimum(1, t / 0.03)))) * np.exp(-t / 0.035)
        neu(f"perc Tropfen {i + 1}", blende(x, 0.001, 0.03), 0.75)
    for i, (f, ab) in enumerate([(420, 0.03), (620, 0.022), (310, 0.04)]):
        t = T(0.2)
        x = np.sin(TAU * f * t) * np.exp(-t / ab) + 0.4 * np.sin(TAU * f * 2.7 * t) * np.exp(-t / (ab * 0.4)) + 0.2 * R(410 + i).standard_normal(len(t)) * np.exp(-t / 0.002)
        neu(f"perc Holz weich {i + 1}", blende(lp1(x, 5000), 0, 0.03), 0.8)


def instrumente():
    """Berechnete Instrumente – als Ergänzung zu den echten Aufnahmen; alle auf sauberen Tönen (C, G, D, A)."""
    def vib(t, rate=5.2, tiefe=0.004, ab=0.25):
        return 1 + tiefe * np.minimum(1, t / ab) * np.sin(TAU * rate * t)

    # ---- Bläser ----
    for i, (m, hauch, sek) in enumerate([(60, 0.25, 2.0), (67, 0.2, 1.8), (72, 0.18, 1.6), (79, 0.15, 1.4)]):
        t = T(sek)
        f = hz(m) * vib(t)
        x = np.sin(ph(f)) + 0.25 * np.sin(ph(2 * f)) + 0.08 * np.sin(ph(3 * f))
        x += hauch * svf(R(500 + i).standard_normal(len(t)), hz(m) * 2, 2.0, "bp") * (0.6 + 0.4 * np.exp(-t / 0.08))
        neu(f"blas Flöte weich {i + 1}", blende(x * np.minimum(1, t / 0.05) * np.exp(-np.maximum(0, t - sek * 0.6) / 0.3), 0, 0.12), 0.75)
    for i, m in enumerate([60, 67, 74]):
        t = T(1.2)
        r = svf(R(510 + i).standard_normal(len(t)), hz(m), 14, "bp") + 0.5 * svf(R(520 + i).standard_normal(len(t)), hz(m) * 3, 10, "bp")
        x = 0.7 * np.sin(TAU * hz(m) * t) + 2.5 * r / max(1e-9, np.abs(r).max())
        neu(f"blas Panflöte {i + 1}", blende(x * np.minimum(1, t / 0.02) * np.exp(-t / 0.5), 0, 0.1), 0.75)
    for i, (m, sek) in enumerate([(48, 1.4), (55, 1.3), (60, 1.2), (67, 1.0)]):
        t = T(sek)
        f = np.full(len(t), hz(m)) * vib(t, 5.5, 0.003, 0.4)
        x = svf(saege(f) + saege(f * 1.004) + saege(f * 0.996), 700 + 2600 * np.minimum(1, t / 0.07) * np.exp(-t / 0.9), 1.1)
        neu(f"blas Bläsersatz {i + 1}", blende(x * np.minimum(1, t / 0.03) * np.exp(-np.maximum(0, t - sek * 0.55) / 0.25), 0, 0.1), 0.8)
    for i, m in enumerate([55, 62, 67]):
        t = T(1.6)
        f = hz(m) * vib(t, 5.0, 0.003, 0.5)
        x = sum(np.sin(ph(f * k)) / k for k in (1, 3, 5, 7, 9))
        neu(f"blas Klarinette {i + 1}", blende(svf(x, 2400, 0.8) * np.minimum(1, t / 0.04) * np.exp(-np.maximum(0, t - 1.0) / 0.25), 0, 0.1), 0.75)
    # ---- Saiten ----
    for i, (m, hell) in enumerate([(60, 0.95), (67, 0.95), (72, 1.0), (55, 0.9)]):
        neu(f"saite Koto {i + 1}", blende(zupf(m, 1.4, hell, 530 + i) * np.exp(-T(1.4) / 0.55), 0, 0.1), 0.85)
    for i, m in enumerate([48, 55, 60, 64]):
        neu(f"saite Nylon {i + 1}", blende(lp1(zupf(m, 2.0, 0.3, 540 + i), 3200), 0, 0.15), 0.85)
    for i, m in enumerate([50, 57, 62]):                           # Sitar: Zupfer mit Schnarren und mitschwingender Quinte
        z = zupf(m, 2.4, 0.9, 550 + i)
        x = np.tanh(3.0 * z) * 0.6 + 0.5 * z + 0.15 * zupf(m + 7, 2.4, 0.7, 560 + i) + 0.1 * zupf(m + 12, 2.4, 0.8, 570 + i)
        neu(f"saite Sitar {i + 1}", blende(x, 0, 0.2), 0.8)
    for i, m in enumerate([48, 55, 60, 67]):                       # kurze Streicher (Spiccato)
        t = T(0.6)
        f = np.full(len(t), hz(m))
        x = svf(sum(saege(f * d) for d in (0.994, 0.998, 1.0, 1.003, 1.007)), 2600, 0.8) * np.minimum(1, t / 0.012) * np.exp(-t / 0.16)
        neu(f"saite Streicher kurz {i + 1}", blende(x, 0, 0.05), 0.8)
    for i, (m, name) in enumerate([(36, "Cello"), (43, "Cello"), (48, "Cello"), (60, "Geige"), (67, "Geige"), (72, "Geige")]):
        t = T(2.4)
        f = np.full(len(t), hz(m)) * vib(t, 5.6, 0.005, 0.5)
        roh = saege(f) + 0.5 * saege(f * 1.002)
        x = svf(roh, 1800 if name == "Cello" else 3200, 0.8) + 0.5 * svf(roh, 480 if name == "Cello" else 1100, 4, "bp")
        neu(f"saite {name} {i % 3 + 1}", blende(x * np.minimum(1, t / 0.09) * np.exp(-np.maximum(0, t - 1.6) / 0.35), 0, 0.15), 0.75)
    # ---- Tasten und Schlägel ----
    for i, m in enumerate([48, 60, 67]):
        t = T(1.8)
        f = np.full(len(t), hz(m))
        x = sum(np.sign(np.sin(ph(f * d))) * 0.5 + saege(f * d * 2) * 0.2 for d in (0.993, 1.0, 1.008))
        x = svf(x, 3000, 0.7) * (1 + 0.06 * np.sin(TAU * 5.8 * t))
        neu(f"taste Akkordeon {i + 1}", blende(x * np.minimum(1, t / 0.05) * np.exp(-np.maximum(0, t - 1.2) / 0.25), 0, 0.1), 0.75)
    for i, m in enumerate([72, 79, 84]):
        t = T(1.6)
        f = hz(m)
        x = np.sin(TAU * f * t + 1.2 * np.exp(-t / 0.15) * np.sin(TAU * f * 4 * t)) * np.exp(-t / 0.5)
        neu(f"taste Celesta {i + 1}", blende(x * np.minimum(1, t / 0.001), 0, 0.15), 0.75)
    for i, m in enumerate([60, 67, 72]):
        t = T(2.6)
        f = hz(m)
        x = (np.sin(TAU * f * t) * np.exp(-t / 1.1) + 0.35 * np.sin(TAU * f * 4 * t) * np.exp(-t / 0.25) + 0.1 * np.sin(TAU * f * 10 * t) * np.exp(-t / 0.05)) * (1 + 0.25 * np.sin(TAU * 4.5 * t))
        neu(f"taste Vibraphon weich {i + 1}", blende(x * np.minimum(1, t / 0.002), 0, 0.2), 0.75)
    for i, m in enumerate([48, 55, 60, 67]):
        t = T(0.9)
        f = hz(m)
        x = np.sin(TAU * f * t) * np.exp(-t / 0.22) + 0.4 * np.sin(TAU * f * 4 * t) * np.exp(-t / 0.05) + 0.15 * np.sin(TAU * f * 9.2 * t) * np.exp(-t / 0.02)
        neu(f"taste Marimba weich {i + 1}", blende(x * np.minimum(1, t / 0.001), 0, 0.08), 0.8)
    for i, m in enumerate([60, 67, 72]):
        t = T(1.4)
        f = hz(m) * (1 + 0.012 * np.exp(-t / 0.03))
        x = np.sin(ph(f) + 1.6 * np.exp(-t / 0.3) * np.sin(ph(f * 2))) * np.exp(-t / 0.45) + 0.3 * np.sin(ph(f * 3)) * np.exp(-t / 0.12)
        neu(f"taste Steeldrum {i + 1}", blende(x * np.minimum(1, t / 0.002), 0, 0.12), 0.8)
    for i, m in enumerate([72, 79, 84, 91]):
        t = T(1.5)
        f = hz(m)
        x = np.sin(TAU * f * t) * np.exp(-t / 0.5) + 0.3 * np.sin(TAU * f * 3.93 * t) * np.exp(-t / 0.12) + 0.2 * R(580 + i).standard_normal(len(t)) * np.exp(-t / 0.002)
        neu(f"taste Spieluhr {i + 1}", blende(x * np.minimum(1, t / 0.0005), 0, 0.15), 0.7)
    for i, m in enumerate([50, 57, 62, 65]):                       # Handpan: Grundton, Oktave, Duodezime
        t = T(2.6)
        f = hz(m)
        x = np.sin(TAU * f * t) * np.exp(-t / 0.9) + 0.55 * np.sin(TAU * 2 * f * t) * np.exp(-t / 0.6) + 0.3 * np.sin(TAU * 3 * f * t) * np.exp(-t / 0.35)
        x += 0.25 * svf(R(590 + i).standard_normal(len(t)), 2500, 1.5, "bp") * np.exp(-t / 0.006)
        neu(f"ton Handpan weich {i + 1}", blende(x * np.minimum(1, t / 0.0015), 0, 0.25), 0.8)


if __name__ == "__main__":
    bauen()
    instrumente()
    try:
        eigen = open(os.path.join(ZIEL, "LIZENZ.md"), encoding="utf-8").read().split("## Selbst berechnet: die ruhige Bank")[1]
    except (OSError, IndexError):
        eigen = ""
    for name, x in K:
        if os.path.exists(os.path.join(ZIEL, name + ".wav")) and name not in eigen:
            raise SystemExit(f"Name schon vergeben: {name}")
        if not np.isfinite(x).all() or np.abs(x).max() < 1e-4:
            raise SystemExit(f"{name}: kaputt")
        klang.wav_schreiben(os.path.join(ZIEL, name + ".wav"), x, SR)
    liz = os.path.join(ZIEL, "LIZENZ.md")
    marke = "\n## Selbst berechnet: die ruhige Bank"
    text = open(liz, encoding="utf-8").read().split(marke)[0].rstrip("\n")
    text += ("\n" + marke + "\n\nDiese Klänge hat `werkzeug/ruhig_bauen.py` errechnet (Dub, Downtempo, Gemütliches) – keine fremden Aufnahmen. "
             "Sie werden hiermit ebenfalls unter CC0 gestellt.\n\n" + ", ".join(n for n, _ in K) + "\n")
    open(liz, "w", encoding="utf-8").write(text)
    print(len(K), "Klänge berechnet")
