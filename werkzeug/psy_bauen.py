#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Berechnet die Psy-/Dunkel-Klänge der Tekk-Maschine und legt sie zu den freien Klängen (samples/frei).

Alles hier ist reine Rechnung (Sinus, Säge, Rauschen, Filter, Hall) – keine fremden Aufnahmen. Die Ergebnisse sind
gemeinfrei (CC0). Gebaut für schnelle Tempi: kurze, harte Kicks, knappe Hats, dazu Zaps, Quetscher, Alien-Töne,
dunkle Flächen, Aufbauten und Einschläge.

  python3 werkzeug/psy_bauen.py        (nach frei_bauen.py; hängt seinen Abschnitt an LIZENZ.md an)
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import klang  # noqa: E402

SR = 44100
ZIEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "samples", "frei")
TAU = 2 * np.pi


def T(sek):
    return np.arange(int(SR * sek)) / SR


def R(seed):
    return np.random.default_rng(seed)


def ph(f):
    """Phase aus einer Frequenzkurve"""
    return TAU * np.cumsum(f) / SR


def saege(f):
    return 2 * ((np.cumsum(f) / SR) % 1.0) - 1


def env(t, ab, an=0.001):
    return np.minimum(1.0, t / an) * np.exp(-t / ab)


def sat(x, g):
    return np.tanh(x * g) / np.tanh(min(g, 3.0))


def svf(x, cut, q=1.0, art="lp"):
    """Zustandsvariablen-Filter; cut darf eine Kurve sein (Hz)"""
    cut = np.broadcast_to(np.asarray(cut, dtype=float), x.shape)
    g = np.tan(np.pi * np.clip(cut, 20, SR * 0.45) / SR)
    k = 1.0 / q
    y = np.empty_like(x)
    ic1 = ic2 = 0.0
    idx = {"lp": 0, "bp": 1, "hp": 2}[art]
    for i in range(len(x)):
        gi = g[i]
        a1 = 1.0 / (1.0 + gi * (gi + k))
        v3 = x[i] - ic2
        v1 = a1 * ic1 + gi * a1 * v3
        v2 = ic2 + gi * a1 * ic1 + gi * gi * a1 * v3
        ic1 = 2 * v1 - ic1
        ic2 = 2 * v2 - ic2
        y[i] = (v2, v1, x[i] - k * v1 - v2)[idx]
    return y


def hall(x, sek=1.5, hell=0.3, nass=0.5, seed=1):
    """Faltungshall mit abklingendem Rauschen"""
    n = int(SR * sek)
    t = np.arange(n) / SR
    ir = R(seed).standard_normal(n) * np.exp(-t / (sek / 5))
    spek = np.fft.rfft(ir)
    f = np.fft.rfftfreq(n, 1 / SR)
    ir = np.fft.irfft(spek / (1 + (f / (800 + 9000 * hell)) ** 2), n)
    laenge = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, laenge) * np.fft.rfft(ir, laenge), laenge)
    y /= np.abs(y).max() + 1e-9
    trocken = np.concatenate([x, np.zeros(n)])
    return trocken * (1 - nass) + y * nass * (np.abs(x).max() + 1e-9)


def blende(x, ein=0.0, aus=0.05):
    x = x.copy()
    a, b = int(SR * ein), int(SR * aus)
    if a:
        x[:a] *= np.linspace(0, 1, a)
    if b:
        x[-b:] *= np.linspace(1, 0, b)
    return x


KLAENGE = []


def fein(bau, faktor=8):
    """Einen Klang in achtfacher Auflösung rechnen und sauber herunterrechnen (ab 1.100).

    Rechteck, Säge, FM und Zerre erzeugen Obertöne weit über 22 kHz. Bei einfacher Abtastrate klappen sie als schräge
    Spiegelfrequenzen zurück ins Hörbare – das hört man als Kratzen. T, ph, saege, svf und env rechnen alle mit SR."""
    global SR
    from scipy import signal
    alt = SR
    SR = alt * faktor
    try:
        x = np.asarray(bau(), dtype=np.float64)
    finally:
        SR = alt
    return signal.resample_poly(x, 1, faktor)


def neu(name, x):
    KLAENGE.append((name, np.asarray(x, dtype=np.float64)))


def kick(f0, f1, tau, laenge, ab, g, klick=0.3, seed=1):
    t = T(laenge)
    x = np.sin(ph(f1 + (f0 - f1) * np.exp(-t / tau))) * env(t, ab, 0.0003)
    x += klick * R(seed).standard_normal(len(t)) * np.exp(-t / 0.002)
    return blende(sat(x, g) * (0.2 + 0.8 * np.exp(-t / ab)), 0, 0.01)


def bauen():
    # ---------------- Kicks ----------------
    for i, (f0, f1, tau, ln, ab, g) in enumerate([(900, 52, 0.012, 0.22, 0.09, 2.5), (1400, 55, 0.009, 0.20, 0.08, 3.0), (700, 48, 0.016, 0.26, 0.11, 2.0),
                                                 (2000, 58, 0.007, 0.18, 0.07, 3.5), (1100, 50, 0.011, 0.24, 0.10, 4.5), (600, 45, 0.02, 0.28, 0.12, 1.6),
                                                 (1600, 62, 0.008, 0.16, 0.06, 2.8), (1000, 54, 0.014, 0.22, 0.09, 6.0), (800, 47, 0.018, 0.30, 0.13, 3.0),
                                                 (2400, 56, 0.006, 0.19, 0.075, 2.2)]):
        neu(f"kick Psy {i + 1}", kick(f0, f1, tau, ln, ab, g, seed=i))
    for i, (f0, f1, tau, ln, ab, g) in enumerate([(2600, 64, 0.006, 0.13, 0.05, 6), (3200, 70, 0.005, 0.12, 0.045, 9), (1800, 60, 0.008, 0.14, 0.055, 12),
                                                 (4000, 66, 0.004, 0.11, 0.04, 7), (2200, 58, 0.007, 0.15, 0.06, 16), (3000, 75, 0.005, 0.10, 0.04, 5)]):
        neu(f"kick Psycore {i + 1}", kick(f0, f1, tau, ln, ab, g, klick=0.6, seed=20 + i))
    for i, (f1, ab, g) in enumerate([(40, 0.22, 3), (36, 0.3, 5), (44, 0.18, 8), (38, 0.26, 2)]):
        x = kick(500, f1, 0.03, 0.55, ab, g, seed=40 + i)
        neu(f"kick Dunkel {i + 1}", blende(hall(x, 0.5, 0.05, 0.25, 40 + i)[:int(SR * 0.7)], 0, 0.1))
    # ---------------- Bässe (Grundton A) ----------------
    for i, (zu, q, ab) in enumerate([(900, 2, 0.05), (1500, 4, 0.04), (600, 1.5, 0.07), (2200, 6, 0.03)]):
        t = T(0.2)
        x = svf(saege(np.full(len(t), 55.0)), 80 + zu * np.exp(-t / ab), q) * env(t, 0.09, 0.002)
        neu(f"bass Psy Kurz {i + 1}", blende(sat(x, 2), 0, 0.01))
    for i, (verst, zu) in enumerate([(0.4, 300), (0.9, 500), (1.6, 220)]):
        t = T(1.6)
        x = saege(np.full(len(t), 55.0 + verst)) + saege(np.full(len(t), 55.0 - verst)) + 0.5 * np.sin(TAU * 27.5 * t)
        neu(f"bass Reese {i + 1}", blende(sat(svf(x, zu * (1 + 0.3 * np.sin(TAU * 0.7 * t)), 1.2) * 0.8, 2.5), 0.005, 0.2))
    for i, (verh, tiefe) in enumerate([(1, 6), (2, 9), (3, 5), (0.5, 12)]):
        t = T(0.7)
        x = np.sin(TAU * 55 * t + tiefe * np.exp(-t / 0.15) * np.sin(TAU * 55 * verh * t)) * env(t, 0.3, 0.002)
        neu(f"bass FM Knurr {i + 1}", blende(sat(x, 1.8), 0, 0.03))
    for i, f in enumerate([41.2, 55.0]):
        t = T(0.9)
        neu(f"bass Sub Schlag {i + 1}", blende(sat(np.sin(ph(f * (1 + 2 * np.exp(-t / 0.01)))) * env(t, 0.4, 0.002), 1.5), 0, 0.05))
    # ---------------- Psy: Zaps, Quetscher, Aliens ----------------
    for i in range(10):
        r = R(100 + i)

        def zap(r=r, i=i):
            ln = r.uniform(0.08, 0.3)
            t = T(ln)
            oben, unten = r.uniform(3000, 9000), r.uniform(90, 500)
            f = unten + (oben - unten) * np.exp(-t / (ln / r.uniform(4, 9)))
            if i % 4 == 3:
                f = f[::-1]                                         # jeder vierte fährt hoch statt runter
            x = np.sin(ph(f)) + 0.3 * np.sign(np.sin(ph(f * 0.5)))
            return sat(x * env(t, ln / 2.5, 0.001), 2.0)
        neu(f"psy Zap {i + 1}", blende(fein(zap), 0, 0.01))
    for i in range(8):
        r = R(200 + i)

        def quetscher(r=r):
            t = T(r.uniform(0.5, 0.9))
            rate = r.uniform(5, 14) * (1 + r.uniform(0, 2) * t / t[-1])
            lfo = 0.5 + 0.5 * np.sin(ph(rate))
            x = svf(saege(np.full(len(t), r.choice([55.0, 82.4, 110.0]))), 200 + r.uniform(1500, 4000) * lfo ** 2, r.uniform(6, 14))
            # Die Resonanz trieb das Signal bis zum Zehnfachen in die Zerre: Jede Kuppe war platt abgeschnitten und kratzte.
            # Jetzt bestimmt die eigene Spitze, wie weit es hineingeht – warm angezerrt, die Kuppen bleiben rund.
            return np.tanh(x / np.abs(x).max() * 1.3)
        neu(f"psy Quetscher {i + 1}", blende(fein(quetscher), 0.003, 0.05))
    for i in range(8):
        r = R(300 + i)

        def alien(r=r):
            t = T(r.uniform(0.5, 1.0))
            stufen = r.uniform(150, 2400, int(len(t) / (SR / r.uniform(18, 45))) + 2)
            f = np.repeat(stufen, int(len(t) / (len(stufen) - 1)) + 1)[:len(t)]
            x = np.sin(ph(f) + r.uniform(1, 6) * np.sin(ph(f * r.choice([0.5, 1.5, 2.01, 3.0]))))
            return x * env(t, t[-1] / 1.5, 0.002)
        neu(f"psy Alien {i + 1}", blende(fein(alien), 0.002, 0.04))
    for i in range(6):
        r = R(400 + i)
        t = T(r.uniform(0.4, 0.8))
        rate = r.uniform(25, 60) * np.exp(-t * r.uniform(1, 4))
        f = r.uniform(200, 700) * (1 + 0.8 * np.abs(np.sin(ph(rate) / 2)))
        neu(f"psy Blubber {i + 1}", blende(np.sin(ph(f)) * env(t, t[-1] / 2, 0.002), 0, 0.03))
    for i in range(4):
        r = R(500 + i)

        def kreisch(r=r):
            t = T(r.uniform(0.3, 0.6))
            f = r.uniform(1800, 3500) * (1 + 0.3 * np.sin(TAU * r.uniform(20, 70) * t))
            x = np.sin(ph(f) + (2 + 8 * t / t[-1]) * np.sin(ph(f * 1.41)))
            return svf(x, 1200, 0.8, "hp") * env(t, t[-1] / 1.2, 0.003)
        neu(f"psy Kreisch {i + 1}", blende(fein(kreisch), 0, 0.04))
    for i in range(8):
        r = R(600 + i)
        x = np.zeros(int(SR * 0.45))
        pos = 0
        while pos < len(x) - 2000:
            n = int(SR * r.uniform(0.004, 0.035))
            tt = np.arange(n) / SR
            art = r.integers(0, 3)
            f = r.uniform(120, 5000)
            korn = (np.sin(TAU * f * tt), np.sign(np.sin(TAU * f * tt)) * 0.6, r.standard_normal(n) * 0.7)[art]
            x[pos:pos + n] = korn * np.hanning(n) ** 0.3
            pos += n + int(SR * r.choice([0, 0, 0.005, 0.02, 0.04]))
        neu(f"psy Glitch {i + 1}", blende(x, 0, 0.01))
    for i, (f, ab) in enumerate([(700, 0.03), (1200, 0.025), (450, 0.05), (1900, 0.02)]):
        t = T(0.12)
        x = np.sin(ph(f * (1 + 1.5 * t / t[-1]))) * env(t, ab, 0.002)
        neu(f"psy Tropfen {i + 1}", blende(hall(x, 0.8, 0.6, 0.35, 700 + i), 0, 0.2))
    # ---------------- Flächen und Atmosphäre (dunkel) ----------------
    for i, (grund, abst) in enumerate([(55, [0, 0.07, 7.02]), (41.2, [0, 0.1, 1.0]), (49, [0, 6.0, 12.05]), (36.7, [0, 0.05, 13.0]),
                                       (55, [0, 3.0, 6.0]), (61.7, [0, 0.12, 5.0]), (43.6, [0, 1.0, 7.0]), (32.7, [0, 12.1, 18.0])]):
        r = R(800 + i)
        t = T(4.0)
        x = sum(saege(np.full(len(t), grund * 2 ** (a / 12)) * (1 + 0.002 * np.sin(TAU * r.uniform(0.1, 0.5) * t))) for a in abst)
        x = svf(x + 0.4 * r.standard_normal(len(t)), 180 + 500 * (0.5 + 0.5 * np.sin(TAU * r.uniform(0.08, 0.3) * t + r.uniform(0, 6))), 2.0)
        neu(f"atmo Dröhnen {i + 1}", blende(hall(sat(x * 0.4, 1.5), 1.5, 0.1, 0.4, 800 + i)[:int(SR * 4.0)], 0.4, 0.8))
    for i, (tief, hoch, q) in enumerate([(200, 1800, 3), (400, 4000, 6), (120, 700, 2)]):
        t = T(4.0)
        x = svf(R(900 + i).standard_normal(len(t)), tief + (hoch - tief) * (0.5 + 0.5 * np.sin(TAU * 0.3 * t - 1.5)) ** 2, q, "bp")
        neu(f"atmo Wind {i + 1}", blende(x, 0.8, 1.0))
    for i in range(3):
        r = R(950 + i)
        x = np.zeros(int(SR * 1.5))
        for p in r.integers(0, len(x) - 400, 5 + 3 * i):
            x[p:p + 300] += r.standard_normal(300) * np.hanning(300) * r.uniform(0.3, 1)
        neu(f"atmo Höhle {i + 1}", blende(hall(svf(x, 900, 1.5, "bp"), 3.0, 0.15, 0.8, 950 + i)[:int(SR * 4.0)], 0.01, 0.8))
    for i, (grund, form) in enumerate([(110, (600, 1000, 2400)), (98, (350, 800, 2300)), (130.8, (300, 2200, 2900))]):
        t = T(3.5)
        vib = 1 + 0.006 * np.sin(TAU * 5 * t)
        x = sum(saege(np.full(len(t), grund * 2 ** (a / 12)) * vib) for a in (0, 0.15, 1.0, 12.1))
        x = sum(svf(x, f, 9, "bp") for f in form)
        neu(f"atmo Geisterchor {i + 1}", blende(hall(x * 0.3, 2.0, 0.25, 0.6, 970 + i)[:int(SR * 4.0)], 0.5, 0.8))
    for i, grund in enumerate([180, 240, 133]):
        r = R(980 + i)
        t = T(4.0)
        x = sum(np.sin(TAU * grund * v * t + r.uniform(0, 6)) * np.exp(-t / r.uniform(0.8, 2.5)) / (j + 1)
                for j, v in enumerate([1, 2.76, 5.4, 8.93, 11.34, 13.2]))
        neu(f"atmo Metall {i + 1}", blende(hall(x, 1.5, 0.5, 0.4, 980 + i)[:int(SR * 4.0)], 0.002, 0.6))
    # ---------------- Effekte ----------------
    for i, (ln, art) in enumerate([(2.0, 0), (3.0, 0), (2.0, 1), (3.0, 1), (1.5, 2)]):
        t = T(ln)
        u = t / ln
        if art == 0:
            x = svf(R(1000 + i).standard_normal(len(t)), 200 + 9000 * u ** 2, 4, "bp") * u ** 1.5
        elif art == 1:
            x = (np.sin(ph(110 * 2 ** (3 * u))) + 0.5 * saege(110 * 2 ** (3 * u) * 1.01)) * u
        else:
            x = np.sin(ph(60 + 2500 * u ** 3)) * np.sign(np.sin(TAU * (4 + 28 * u) * t)).clip(0, 1) * u
        neu(f"fx Aufbau {i + 1}", blende(x, 0, 0.01))
    for i, (ln, art) in enumerate([(1.5, 0), (2.5, 0), (1.5, 1), (2.5, 1)]):
        t = T(ln)
        u = t / ln
        x = svf(R(1100 + i).standard_normal(len(t)), 9000 * (1 - u) ** 2 + 80, 3, "bp") * (1 - u) if art == 0 \
            else np.sin(ph(1200 * 2 ** (-5 * u))) * (1 - u) ** 0.5
        neu(f"fx Abfall {i + 1}", blende(x, 0.002, 0.1))
    for i, (f, g, nass) in enumerate([(45, 3, 0.5), (38, 6, 0.6), (60, 2, 0.4), (33, 10, 0.5), (50, 4, 0.8)]):
        t = T(0.5)
        x = sat(np.sin(ph(f * (1 + 4 * np.exp(-t / 0.02)))) * env(t, 0.25), g) + 0.6 * R(1200 + i).standard_normal(len(t)) * np.exp(-t / 0.04)
        einschlag = blende(hall(x, 2.5, 0.2, nass, 1200 + i)[:int(SR * 3.0)], 0, 0.6)
        neu(f"fx Einschlag {i + 1}", einschlag)
        if i < 3:
            neu(f"fx Sog {i + 1}", blende(einschlag[::-1][int(SR * 0.6):], 0.3, 0.005))
    for i, (rate, ln) in enumerate([(16, 0.8), (24, 0.8), (32, 0.6)]):
        t = T(ln)
        x = svf(R(1300 + i).standard_normal(len(t)), 500 + 5000 * t / ln, 5, "bp") * (np.sin(TAU * rate * t) > 0)
        neu(f"fx Stotter {i + 1}", blende(x, 0, 0.02))
    # ---------------- Stimmen (künstlich) ----------------
    for name, form in (("Ah", (700, 1100, 2500)), ("Oh", (450, 800, 2600)), ("Uh", (320, 700, 2400)), ("Ih", (280, 2300, 3000))):
        t = T(0.6)
        quelle = saege(np.full(len(t), 98.0) * (1 + 0.01 * np.sin(TAU * 5.5 * t)))
        neu(f"stimme {name} dunkel", blende(sum(svf(quelle, f, 10, "bp") for f in form) * env(t, 0.35, 0.03), 0, 0.08))
    for i, (traeger, form) in enumerate([(140, (500, 1500)), (60, (800, 1200)), (220, (400, 2000))]):
        t = T(0.7)
        f = 110 * (1 + 0.3 * np.sign(np.sin(TAU * (3 + i * 2) * t)))
        x = sum(svf(saege(f), fo, 8, "bp") for fo in form) * np.sin(TAU * traeger * t)
        neu(f"stimme Roboter {i + 1}", blende(sat(x, 2) * env(t, 0.5, 0.01), 0, 0.05))
    # ---------------- Hats, Snares, Percussion ----------------
    for i, (ab, hoch, metall) in enumerate([(0.012, 7000, 0), (0.02, 9000, 0), (0.008, 6000, 0.6), (0.03, 8000, 0.3), (0.05, 5000, 0.8), (0.1, 7000, 0.5)]):
        t = T(0.05 + ab * 5)
        x = R(1400 + i).standard_normal(len(t)) + metall * sum(np.sign(np.sin(TAU * f * t)) for f in (3113, 4129, 5381, 6547, 8011))
        neu(f"hat Psy {i + 1}", blende(svf(x, hoch, 1.2, "hp") * env(t, ab, 0.0003), 0, 0.005))
    for i, (ton, ab, farbe) in enumerate([(210, 0.035, 2500), (260, 0.03, 4000), (180, 0.05, 1800), (320, 0.025, 5000)]):
        t = T(0.16)
        x = svf(R(1500 + i).standard_normal(len(t)), farbe, 1.0, "bp") * env(t, ab) + 0.7 * np.sin(ph(ton * (1 + np.exp(-t / 0.008)))) * env(t, ab * 0.8)
        neu(f"snare Psy {i + 1}", blende(sat(x, 2.2), 0, 0.01))
    t = T(0.22)
    x = svf(R(1550).standard_normal(len(t)), 1500, 1.5, "bp") * np.maximum.reduce([np.where(t >= d, np.exp(-(t - d) / 0.012), 0) for d in (0, 0.008, 0.017, 0.027)])
    neu("snare Psycore Clap", blende(sat(x, 4), 0, 0.02))
    for i, (f, fall, ind) in enumerate([(140, 0.5, 2), (200, 0.3, 4), (95, 0.7, 1), (260, 0.2, 6)]):
        t = T(0.3)
        fr = f * (1 + fall * np.exp(-t / 0.03))
        neu(f"perc FM Tom {i + 1}", blende(np.sin(ph(fr) + ind * np.exp(-t / 0.05) * np.sin(ph(fr * 1.5))) * env(t, 0.1), 0, 0.02))
    for i, grund in enumerate([420, 610, 880, 1250]):
        t = T(0.35)
        x = sum(np.sin(TAU * grund * v * t) * np.exp(-t / (0.12 / (j + 1))) for j, v in enumerate([1, 2.4, 3.9, 5.75, 7.1]))
        neu(f"perc Metall {i + 1}", blende(x, 0.0005, 0.03))
    for i, (f, ab) in enumerate([(2500, 0.004), (5000, 0.003), (1200, 0.008), (8000, 0.002)]):
        t = T(0.05)
        neu(f"perc Klick {i + 1}", blende(np.sin(TAU * f * t) * env(t, ab, 0.0002) + 0.3 * R(1700 + i).standard_normal(len(t)) * np.exp(-t / 0.001), 0, 0.005))
    for i, (f, ab) in enumerate([(70, 0.12), (95, 0.09), (120, 0.08), (55, 0.16)]):
        t = T(0.4)
        x = np.sin(ph(f * (1 + 0.8 * np.exp(-t / 0.015)))) * env(t, ab) + 0.25 * svf(R(1800 + i).standard_normal(len(t)), 400, 1, "bp") * np.exp(-t / 0.02)
        neu(f"perc Tribal {i + 1}", blende(sat(x, 1.6), 0, 0.03))


if __name__ == "__main__":
    bauen()
    for name, x in KLAENGE:
        pfad = os.path.join(ZIEL, name + ".wav")
        if not np.isfinite(x).all() or np.abs(x).max() < 1e-4:
            raise SystemExit(f"{name}: kaputt")
        klang.wav_schreiben(pfad, x, SR)
    liz = os.path.join(ZIEL, "LIZENZ.md")
    text = open(liz, encoding="utf-8").read().split("\n## Selbst berechnet")[0].rstrip("\n")
    text += ("\n\n## Selbst berechnet\n\nDiese Klänge hat `werkzeug/psy_bauen.py` aus Sinus, Säge, Rauschen, Filtern und Hall errechnet – keine fremden "
             "Aufnahmen. Sie werden hiermit ebenfalls unter CC0 gestellt.\n\n" + ", ".join(n for n, _ in KLAENGE) + "\n")
    open(liz, "w", encoding="utf-8").write(text)
    print(len(KLAENGE), "Klänge berechnet")
