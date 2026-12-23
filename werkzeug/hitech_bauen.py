#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Berechnet die Klänge für Hi-Tech (hell, zappelig, schnell), für Psycore (finster, verzerrt, rau)
und die Trommel-Maschine der Achtziger für Synthwave und Darkwave.

Wie psy_bauen.py: reine Rechnung (Sinus, Säge, FM, Rauschen, Filter, Hall) – keine fremden Aufnahmen, gemeinfrei (CC0).

  python3 werkzeug/hitech_bauen.py      (nach psy_bauen.py; danach klang_messen.py)
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import klang  # noqa: E402
import psy_bauen as P  # noqa: E402
from psy_bauen import R, SR, T, TAU, blende, env, fein, hall, kick, ph, saege, sat, svf  # noqa: E402

KLAENGE = []
KOPF = "\n## Selbst berechnet: Hi-Tech, Psycore und die Wellen"


def neu(name, x):
    KLAENGE.append((name, np.asarray(x, dtype=np.float64)))


def fm(f, verh, index, t):
    """Träger f (Kurve), Modulator im Verhältnis verh, Index als Kurve"""
    return np.sin(ph(f) + index * np.sin(ph(f * verh)))


def bauen():
    # =========================== Hi-Tech ===========================
    # Kicks: sehr kurz, viel Klick, etwas höher gestimmt – bei 190 BPM bleibt Platz für den Bass
    for i, (f0, f1, tau, ln, ab, g) in enumerate([(3400, 66, 0.005, 0.12, 0.045, 5), (4200, 70, 0.0045, 0.11, 0.04, 6), (2800, 64, 0.006, 0.13, 0.05, 4),
                                                 (5000, 72, 0.004, 0.10, 0.038, 7), (3800, 68, 0.005, 0.115, 0.042, 9), (3000, 62, 0.0055, 0.125, 0.048, 3.5),
                                                 (4600, 74, 0.0042, 0.105, 0.036, 5.5), (3600, 65, 0.0048, 0.12, 0.044, 8)]):
        neu(f"kick Hitech {i + 1}", kick(f0, f1, tau, ln, ab, g, klick=0.5, seed=300 + i))
    # Hats und Snares: knapp und scharf
    for i, (ln, cut) in enumerate([(0.018, 9000), (0.025, 7500), (0.014, 11000), (0.032, 8200)]):
        t = T(ln + 0.01)
        x = svf(R(320 + i).standard_normal(len(t)), cut, 1.5, "hp") * env(t, ln / 3, 0.0005)
        neu(f"hat Hitech {i + 1}", blende(x, 0, 0.004))
    for i, (f, ab) in enumerate([(240, 0.05), (310, 0.04), (200, 0.06)]):
        t = T(0.14)
        x = 0.6 * np.sin(ph(f * (1 + 1.2 * np.exp(-t / 0.008)))) * env(t, ab * 0.6, 0.0005)
        x += svf(R(330 + i).standard_normal(len(t)), 3500, 1.2, "hp") * env(t, ab, 0.0005)
        neu(f"snare Hitech {i + 1}", blende(sat(x, 3), 0, 0.01))
    # Laser: schneller Tonhöhen-Sturz oder -Sprung mit Resonanz
    for i, (a, b, ln, kr) in enumerate([(6000, 300, 0.09, 0.02), (300, 5000, 0.08, 0.03), (9000, 800, 0.06, 0.012), (4000, 150, 0.14, 0.03),
                                        (700, 7000, 0.11, 0.05), (8000, 2000, 0.05, 0.01), (2500, 250, 0.18, 0.05), (1200, 9000, 0.07, 0.02)]):
        def laser(a=a, b=b, ln=ln, kr=kr):
            t = T(ln + 0.05)
            f = b + (a - b) * np.exp(-t / kr)
            return sat((0.7 * np.sin(ph(f)) + 0.3 * np.sign(np.sin(ph(f * 0.5)))) * env(t, ln / 2, 0.001), 1.4)
        neu(f"psy Laser {i + 1}", blende(fein(laser), 0, 0.02))
    # Zwitscher: FM-Triller, die sich in sich selbst überschlagen
    for i, (f0, f1, verh, idx, ln) in enumerate([(900, 2400, 2.01, 6, 0.16), (1800, 600, 3.5, 9, 0.2), (500, 3200, 1.41, 12, 0.14), (2600, 2600, 0.5, 8, 0.12),
                                                 (1200, 400, 7.0, 5, 0.22), (700, 4200, 2.5, 14, 0.18), (3000, 900, 1.5, 10, 0.1), (400, 1600, 4.02, 7, 0.24)]):
        t = T(ln + 0.04)
        f = f0 * (f1 / f0) ** (t / t[-1])
        x = fm(f, verh, idx * np.exp(-t / (ln * 0.5)) * (1 + 0.5 * np.sin(TAU * 31 * t)), t) * env(t, ln * 0.6, 0.002)
        neu(f"psy Zwitscher {i + 1}", blende(x, 0, 0.02))
    # Morse: drei bis sieben rasche Blips mit Tonsprüngen
    for i in range(6):
        r = R(360 + i)
        n = int(r.integers(3, 8))
        dauer = r.choice([0.022, 0.03, 0.04])
        t1 = T(dauer)
        x = np.zeros(int(SR * (n * dauer * 1.6 + 0.05)))
        f = r.uniform(600, 2400)
        for k in range(n):
            f *= 2 ** (r.choice([-7, -5, -2, 0, 3, 5, 7, 12]) / 12)
            f = min(6000, max(250, f))
            korn = (np.sign(np.sin(TAU * f * t1)) * 0.5 + np.sin(TAU * f * 2 * t1) * 0.5) * np.hanning(len(t1)) ** 0.4
            a = int(SR * k * dauer * 1.6)
            x[a:a + len(t1)] += korn
        neu(f"psy Morse {i + 1}", blende(sat(x, 1.8), 0, 0.02))
    # Gummi: der Ton federt nach
    for i, (f, hub, rate, ln) in enumerate([(300, 1.2, 28, 0.2), (520, 0.9, 40, 0.16), (180, 1.5, 22, 0.25), (760, 0.7, 55, 0.14), (240, 2.0, 34, 0.22), (420, 1.1, 18, 0.28)]):
        t = T(ln + 0.04)
        kurve = f * 2 ** (hub * np.exp(-t / (ln * 0.35)) * np.cos(TAU * rate * t))
        x = (0.6 * np.sin(ph(kurve)) + 0.4 * saege(kurve)) * env(t, ln * 0.55, 0.002)
        neu(f"psy Gummi {i + 1}", blende(sat(svf(x, 2500, 3.0), 3), 0, 0.02))
    # =========================== Psycore ===========================
    # noch kürzere, härtere Kicks für 210 BPM und mehr
    for i, (f0, f1, tau, ln, ab, g) in enumerate([(3500, 68, 0.0045, 0.095, 0.036, 14), (2400, 62, 0.006, 0.11, 0.042, 20), (4500, 72, 0.004, 0.09, 0.034, 10), (2000, 58, 0.007, 0.12, 0.046, 26)]):
        neu(f"kick Psycore {i + 7}", kick(f0, f1, tau, ln, ab, g, klick=0.7, seed=400 + i))
    # Grollen: tiefes, verzerrtes FM-Knurren
    for i, (f, verh, idx, ln) in enumerate([(55, 2.5, 9, 0.3), (73, 1.5, 14, 0.25), (49, 3.5, 7, 0.4), (62, 0.5, 18, 0.28), (82, 2.01, 11, 0.22), (41, 4.0, 8, 0.45)]):
        r = R(420 + i)
        t = T(ln + 0.06)
        kurve = f * (1 + 0.25 * np.exp(-t / 0.03)) * (1 + 0.01 * np.sin(TAU * 7 * t))
        x = fm(kurve, verh, idx * (0.4 + 0.6 * np.exp(-t / (ln * 0.6))), t) + 0.15 * r.standard_normal(len(t))
        x = svf(sat(x, 6), 500 + 2500 * np.exp(-t / (ln * 0.4)), 2.5) * env(t, ln * 0.7, 0.003)
        neu(f"psy Grollen {i + 1}", blende(x, 0, 0.03))
    # Schrei: rauer, steigender FM-Ton im Hall
    for i, (f0, f1, verh, ln) in enumerate([(400, 1500, 1.37, 0.35), (700, 2600, 2.73, 0.3), (250, 900, 3.19, 0.45), (1100, 500, 1.83, 0.4), (500, 3400, 0.71, 0.28), (900, 1300, 5.3, 0.5)]):
        r = R(440 + i)
        t = T(ln)
        f = f0 * (f1 / f0) ** ((t / t[-1]) ** 1.6)
        x = fm(f, verh, 6 + 6 * np.sin(TAU * 11 * t), t) * (0.7 + 0.3 * r.standard_normal(len(t)))
        x = svf(sat(x, 4), 1800, 1.5, "bp") * np.sin(np.pi * t / t[-1]) ** 0.6
        neu(f"psy Schrei {i + 1}", blende(hall(x, 1.2, 0.35, 0.35, 440 + i)[:int(SR * (ln + 0.9))], 0.005, 0.4))
    # Kettensäge: Säge, zerhackt und zerrissen
    for i, (f, hack, ln) in enumerate([(98, 43, 0.3), (130, 57, 0.25), (82, 31, 0.4), (110, 71, 0.22)]):
        t = T(ln + 0.04)
        x = saege(np.full(len(t), f) * (1 + 0.3 * np.exp(-t / 0.05))) * (0.5 + 0.5 * np.sign(np.sin(TAU * hack * t)))
        x = svf(sat(x, 10), 300, 1.2, "hp") * env(t, ln * 0.7, 0.002)
        neu(f"psy Kettensäge {i + 1}", blende(x, 0, 0.03))
    # Abgrund: enge, reibende Töne (kleine Sekunde, Tritonus) unter einer Rausch-Dünung
    for i, (grund, abst) in enumerate([(41.2, [0, 1.0, 6.0]), (36.7, [0, 0.9, 13.05]), (49.0, [0, 6.0, 7.1]), (32.7, [0, 1.05, 11.0])]):
        r = R(460 + i)
        t = T(4.0)
        x = sum(saege(np.full(len(t), grund * 2 ** (a / 12)) * (1 + 0.003 * np.sin(TAU * r.uniform(0.07, 0.3) * t + r.uniform(0, 6)))) for a in abst)
        x = x * 0.35 + 0.5 * r.standard_normal(len(t)) * (0.5 + 0.5 * np.sin(TAU * r.uniform(0.1, 0.25) * t)) ** 2
        x = svf(x, 140 + 380 * (0.5 + 0.5 * np.sin(TAU * r.uniform(0.06, 0.2) * t + r.uniform(0, 6))), 2.5)
        neu(f"atmo Abgrund {i + 1}", blende(hall(sat(x * 0.5, 2.5), 2.0, 0.08, 0.45, 460 + i)[:int(SR * 4.0)], 0.5, 0.9))


def bauen_welle():
    """Trommel-Maschine der Achtziger für Synthwave und Darkwave"""
    # Kicks: rund, mit kurzem Klick, länger als die Psy-Kicks
    for i, (f0, f1, tau, ln, ab, g) in enumerate([(260, 52, 0.03, 0.32, 0.14, 1.6), (340, 48, 0.025, 0.36, 0.16, 2.0), (220, 55, 0.035, 0.28, 0.12, 1.4),
                                                 (400, 46, 0.02, 0.4, 0.18, 2.6), (300, 50, 0.028, 0.34, 0.15, 3.2), (180, 44, 0.04, 0.42, 0.2, 1.8)]):
        neu(f"kick Welle {i + 1}", kick(f0, f1, tau, ln, ab, g, klick=0.25, seed=500 + i))
    # Snares mit Gate-Hall: großer Raum, der plötzlich abreißt. 1–4 hell und knallig, 5–8 dunkler und länger
    for i, (f, hell, tor, cut) in enumerate([(190, 0.5, 0.22, 5000), (210, 0.6, 0.18, 6500), (170, 0.45, 0.26, 4200), (230, 0.55, 0.2, 5600),
                                             (160, 0.3, 0.3, 3000), (180, 0.25, 0.34, 2600), (150, 0.2, 0.38, 2200), (200, 0.35, 0.28, 3400)]):
        r = R(520 + i)
        t = T(0.2)
        x = 0.7 * np.sin(ph(f * (1 + 0.8 * np.exp(-t / 0.012)))) * env(t, 0.06, 0.0005)
        x = x + svf(r.standard_normal(len(t)), cut, 0.9, "bp") * env(t, 0.09, 0.0005) * 1.4
        nass = hall(sat(x, 2.5), 1.6, hell, 0.6, 520 + i)
        n = int(SR * tor)
        nass = nass[:n + int(SR * 0.03)]
        nass[n:] *= np.linspace(1, 0, len(nass) - n)                 # das Tor fällt zu
        neu(f"snare Gate {i + 1}", blende(nass, 0, 0.005))
    # Hats: metallisch, aus sechs Rechtecken wie in den alten Maschinen
    for i, (ln, cut) in enumerate([(0.04, 7000), (0.06, 8500), (0.03, 9500), (0.09, 6500)]):
        t = T(ln + 0.02)
        x = sum(np.sign(np.sin(TAU * f * t)) for f in (263, 400, 421, 474, 587, 845)) * (1.0 + 0.2 * i)
        x = svf(x, cut, 1.5, "hp") * env(t, ln / 2.5, 0.0005)
        neu(f"hat Welle {i + 1}", blende(x, 0, 0.006))
    # Toms: Sinus, der fällt, mit etwas Rauschen und Raum
    for i, (f, ab) in enumerate([(220, 0.16), (165, 0.2), (130, 0.24), (98, 0.28), (190, 0.14), (110, 0.3)]):
        r = R(540 + i)
        t = T(ab * 2.2)
        x = np.sin(ph(f * (1 + 0.9 * np.exp(-t / 0.03)))) * env(t, ab, 0.001) + 0.15 * svf(r.standard_normal(len(t)), 2500, 1.0) * env(t, 0.03, 0.0005)
        neu(f"perc Tom Welle {i + 1}", blende(hall(sat(x, 1.8), 0.7, 0.3, 0.25, 540 + i)[:int(SR * (ab * 2.2 + 0.4))], 0, 0.15))


if __name__ == "__main__":
    bauen_welle()
    bauen()
    for name, x in KLAENGE:
        if not np.isfinite(x).all() or np.abs(x).max() < 1e-4:
            raise SystemExit(f"{name}: kaputt")
        pfad = os.path.join(P.ZIEL, name + ".wav")
        klang.wav_schreiben(pfad, x, SR)
    liz = os.path.join(P.ZIEL, "LIZENZ.md")
    text = open(liz, encoding="utf-8").read().split(KOPF)[0].rstrip("\n")
    text += (KOPF + "\n\nDiese Klänge hat `werkzeug/hitech_bauen.py` errechnet (FM, Säge, Rauschen, Filter, Hall) – keine fremden Aufnahmen. "
             "Sie stehen ebenfalls unter CC0.\n\n" + ", ".join(n for n, _ in KLAENGE) + "\n")
    open(liz, "w", encoding="utf-8").write(text)
    print(len(KLAENGE), "Klänge berechnet")
