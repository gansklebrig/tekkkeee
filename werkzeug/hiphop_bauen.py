#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Berechnet die Klänge für Hip-Hop (Boom Bap, Lo-Fi und Trap) und ein paar Ergänzungen für Dub und Ambient-Techno:
808-Kicks und 808-Bass, staubige Boom-Bap-Trommeln, Trap-Hats und -Claps, Fingerschnipsen, ein Lo-Fi-E-Piano in mehreren
Lagen, Lo-Fi-Akkorde, Scratches, eine Melodica und weiche Glocken.

Wie psy_bauen.py und hitech_bauen.py: reine Rechnung (Sinus, FM, Rauschen, Filter, Hall) – keine fremden Aufnahmen,
gemeinfrei (CC0).

  python3 werkzeug/hiphop_bauen.py      (nach hitech_bauen.py und maschinen_bauen.py; danach klang_messen.py)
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
KOPF = "\n## Selbst berechnet: Hip-Hop, Dub und Ambient"


def neu(name, x):
    x = np.asarray(x, dtype=np.float64)
    KLAENGE.append((name, x / max(1e-9, np.abs(x).max()) * 0.9))


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12.0)


def staub(x, cut=6000, bits=10, seed=1):
    """Lo-Fi: Tiefpass, gröbere Auflösung, leises Rauschen – wie von der Platte gesampelt"""
    r = R(seed)
    y = svf(x, cut, 0.7)
    stufen = 2 ** (bits - 1)
    y = np.round(y * stufen) / stufen
    return y + 0.004 * svf(r.standard_normal(len(y)), 3000, 0.7)


def leiern(x, tiefe=0.0015, rate=0.6, seed=1):
    """Band-Leiern: die Abspielgeschwindigkeit schwankt leicht"""
    r = R(seed)
    n = np.arange(len(x), dtype=np.float64)
    weg = n + tiefe * SR * np.sin(TAU * rate * n / SR + r.uniform(0, TAU)) / (TAU * rate)
    return np.interp(np.clip(weg, 0, len(x) - 1), n, x)


def metall(t, fs=(263, 400, 421, 474, 587, 845), mal=1.0):
    return sum(np.sign(np.sin(TAU * f * mal * t)) for f in fs)


def ep_ton(f, t, hart=0.6, seed=1):
    """FM-E-Piano: Zinke (Träger 1:1) plus heller Anschlag (14:1), der schnell verklingt"""
    r = R(seed)
    i1 = 1.8 * hart * np.exp(-t / 0.5) + 0.25
    i2 = 2.5 * hart * np.exp(-t / 0.03)
    mod = i1 * np.sin(TAU * f * t + r.uniform(0, 1)) + i2 * np.sin(TAU * 14 * f * t)
    x = np.sin(TAU * f * t + mod) * np.exp(-t / (2.2 - 0.0025 * f))
    x += 0.15 * np.sin(TAU * f * 1.003 * t) * np.exp(-t / 1.5)           # leichte Schwebung
    return x * (1 - np.exp(-t / 0.002))


def bauen():
    # ---- 808: lange, tiefe Kick, die zugleich Bass ist (gestimmt auf C bzw. F) ----
    for i, (f, ab, g) in enumerate([(hz(29), 1.2, 1.2), (hz(29), 2.0, 1.6), (hz(34), 1.0, 2.6), (hz(31), 1.6, 4.0)]):
        t = T(ab * 1.6)
        fk = f * (1 + 1.8 * np.exp(-t / 0.012))
        x = np.sin(ph(fk)) * env(t, ab, 0.0008) + 0.25 * np.sin(ph(fk * 2)) * env(t, 0.05, 0.0005)
        neu(f"kick 808 Boom {i + 1}", blende(sat(x, g), 0, 0.15))
    for i, (ab, g, name) in enumerate([(1.4, 1.1, "sauber"), (1.4, 3.0, "Zerre"), (0.55, 1.4, "kurz"), (2.2, 1.8, "lang")]):
        t = T(ab * 1.4)
        f = hz(36)                                                          # C2: lässt sich gut nach unten stimmen
        x = np.sin(ph(f * (1 + 0.5 * np.exp(-t / 0.015)))) * env(t, ab, 0.002)
        x += 0.12 * np.sin(ph(np.full(len(t), 2 * f))) * env(t, ab * 0.5, 0.002)
        neu(f"bass 808 {name} 1", blende(sat(x, g), 0, 0.12))
    # ---- Boom Bap: dicke, staubige Kicks und knackige Snares ----
    for i, (f0, f1, ab, g) in enumerate([(160, 55, 0.22, 2.2), (190, 60, 0.18, 3.0), (140, 50, 0.28, 1.8), (210, 65, 0.16, 3.6), (170, 52, 0.25, 2.6), (150, 58, 0.2, 4.5)]):
        r = R(700 + i)
        t = T(ab * 2.2)
        x = np.sin(ph(f1 + (f0 - f1) * np.exp(-t / 0.025))) * env(t, ab, 0.0006)
        x += 0.35 * svf(r.standard_normal(len(t)), 3500, 0.8) * env(t, 0.006, 0.0002)     # Schlegel
        neu(f"kick Boom Bap {i + 1}", blende(staub(sat(x, g), 5000 + 400 * i, 11, 700 + i), 0, 0.05))
    for i, (f, cut, ab, raum) in enumerate([(190, 4500, 0.14, 0.15), (220, 5500, 0.11, 0.1), (170, 3800, 0.18, 0.25), (240, 6500, 0.09, 0.08),
                                            (200, 4200, 0.16, 0.3), (180, 5000, 0.13, 0.2)]):
        r = R(720 + i)
        t = T(0.4)
        x = 0.7 * np.sin(ph(f * (1 + 0.6 * np.exp(-t / 0.01)))) * env(t, 0.05, 0.0004)
        x += 1.2 * svf(r.standard_normal(len(t)), cut, 0.8, "bp") * env(t, ab, 0.0004)
        x = sat(x, 3.0)
        x = hall(x, 0.5, 0.3, raum, 720 + i)[:len(t)]
        neu(f"snare Boom Bap {i + 1}", blende(staub(x, 7000, 10, 720 + i), 0, 0.06))
    for i, f in enumerate([420, 520, 380]):                                 # Rimshot: Holz und ein heller Klick
        r = R(740 + i)
        t = T(0.12)
        x = np.sin(TAU * f * t) * env(t, 0.025, 0.0002) + 0.6 * np.sin(TAU * f * 2.7 * t) * env(t, 0.012, 0.0002)
        x += 0.4 * svf(r.standard_normal(len(t)), 4000, 1.2, "bp") * env(t, 0.008, 0.0002)
        neu(f"snare Rim Boom Bap {i + 1}", blende(staub(x, 8000, 11, 740 + i), 0, 0.02))
    for i in range(3):                                                      # Fingerschnipsen
        r = R(750 + i)
        t = T(0.15)
        x = svf(r.standard_normal(len(t)), 2400 + 500 * i, 3.0, "bp") * env(t, 0.018 + 0.006 * i, 0.0002)
        x += 0.3 * np.sin(TAU * (1100 + 150 * i) * t) * env(t, 0.01, 0.0002)
        neu(f"snare Schnipp {i + 1}", blende(hall(x, 0.4, 0.5, 0.15, 750 + i)[:len(t)], 0, 0.02))
    # ---- Trap: Claps aus mehreren Stößen, eine enge Snare ----
    for i, (cut, ab) in enumerate([(1500, 0.16), (1900, 0.12), (1200, 0.22)]):
        r = R(760 + i)
        t = T(0.45)
        n = r.standard_normal(len(t))
        h = np.zeros(len(t))
        for k, ab_ in enumerate((0.0, 0.011, 0.023, 0.034)):
            s = int(ab_ * SR)
            h[s:] += np.exp(-(t[: len(t) - s]) / (0.006 if k < 3 else ab))
        x = svf(n, cut, 1.3, "bp") * h
        neu(f"snare Trap Clap {i + 1}", blende(hall(x, 0.8, 0.5, 0.2, 760 + i)[:len(t)], 0, 0.08))
    for i, (f, cut) in enumerate([(230, 7000), (260, 8000)]):
        r = R(770 + i)
        t = T(0.25)
        x = 0.5 * np.sin(ph(f * (1 + 0.5 * np.exp(-t / 0.008)))) * env(t, 0.04, 0.0003) + svf(r.standard_normal(len(t)), cut, 0.7, "hp") * env(t, 0.07, 0.0003)
        neu(f"snare Trap {i + 1}", blende(sat(x, 2.0), 0, 0.04))
    # ---- Hats: Trap hell und metallisch, Boom Bap staubig ----
    for i, (ln, cut, mal) in enumerate([(0.035, 8000, 1.0), (0.05, 9000, 1.15), (0.025, 10000, 0.9), (0.06, 7500, 1.3)]):
        t = T(ln + 0.03)
        x = svf(metall(t, mal=mal), cut, 1.4, "hp") * env(t, ln / 2.5, 0.0003)
        neu(f"hat Trap zu {i + 1}", blende(x, 0, 0.008))
    for i, (ln, cut) in enumerate([(0.35, 7000), (0.5, 8000)]):
        t = T(ln + 0.05)
        x = svf(metall(t, mal=1.0 + 0.1 * i), cut, 1.2, "hp") * env(t, ln / 3, 0.0005)
        neu(f"hat Trap offen {i + 1}", blende(x, 0, 0.05))
    for i, (ln, cut) in enumerate([(0.05, 6000), (0.07, 5000), (0.04, 7000), (0.3, 5500)]):
        r = R(780 + i)
        t = T(ln + 0.04)
        x = svf(0.6 * metall(t, mal=0.95 + 0.05 * i) + r.standard_normal(len(t)), cut, 1.0, "hp") * env(t, ln / 2.5, 0.0004)
        neu(f"hat Boom Bap {i + 1}" if i < 3 else "hat Boom Bap offen 1", blende(staub(x, 9000, 10, 780 + i), 0, 0.02))
    # ---- Lo-Fi-E-Piano in fünf Lagen (C2–C6) und Akkorde zum Hinlegen ----
    for i, m in enumerate([36, 48, 60, 72, 84]):
        t = T(2.6)
        x = ep_ton(hz(m), t, 0.55, 800 + i)
        neu(f"taste Lofi Keys {i + 1}", blende(staub(leiern(x, 0.0012, 0.5, 800 + i), 6500, 12, 800 + i), 0, 0.3))
    akkorde = {"Moll9": (0, 3, 7, 10, 14), "Moll7": (0, 3, 7, 10), "Moll11": (0, 3, 7, 10, 17), "Dur7": (0, 4, 7, 11), "Sus": (0, 5, 7, 10, 14)}
    for i, (name, iv) in enumerate(akkorde.items()):
        t = T(2.4)
        x = sum(ep_ton(hz(60 + k), t, 0.45, 820 + i * 7 + j) * (1.0 if j == 0 else 0.8) for j, k in enumerate(iv))
        neu(f"ton Lofi Akkord {name}", blende(staub(leiern(x, 0.0018, 0.45, 820 + i), 5500, 11, 820 + i), 0, 0.3))
    # ---- Scratches: Platte vor und zurück ----
    for i, (rate, n) in enumerate([(6.0, 2), (9.0, 3), (4.0, 1)]):
        r = R(840 + i)
        t = T(n / rate + 0.05)
        tempo = np.sin(TAU * rate / 2 * t) * 1.6                            # Geschwindigkeit der Platte (vor/zurück)
        weg = np.cumsum(tempo) / SR
        quelle = sat(np.sin(TAU * 180 * np.linspace(0, 3, 3 * SR)) + 0.6 * svf(r.standard_normal(3 * SR), 1800, 1.0, "bp"), 2.0)
        idx = np.clip((weg - weg.min()) * SR * 0.4, 0, len(quelle) - 1)
        x = np.interp(idx, np.arange(len(quelle)), quelle) * np.abs(tempo) / 1.6
        neu(f"fx Scratch {i + 1}", blende(svf(x, 5000, 0.8), 0.003, 0.02))
    # ---- Dub: Melodica (Zunge, Atem) in drei Lagen und ein Hall-Stoß („Federhall“) ----
    for i, m in enumerate([60, 67, 72]):
        r = R(860 + i)
        t = T(1.6)
        f = hz(m) * (1 + 0.003 * np.sin(TAU * 5.2 * t))
        x = sum((0.6 / k) * np.sin(k * ph(f)) for k in (1, 2, 3, 4, 5, 7)) + 0.05 * svf(r.standard_normal(len(t)), hz(m) * 4, 1.0, "bp")
        x *= np.minimum(1, t / 0.04) * np.where(t < 1.3, 1, np.maximum(0, 1 - (t - 1.3) / 0.3))
        neu(f"blas Melodica {i + 1}", blende(svf(x, 4500, 0.7), 0, 0.05))
    for i in range(2):
        r = R(870 + i)
        t = T(2.5)
        x = svf(r.standard_normal(len(t)), 1200 + 600 * i, 1.0, "bp") * env(t, 0.01, 0.0005)
        neu(f"fx Federhall {i + 1}", blende(hall(x, 2.2, 0.6, 0.95, 870 + i), 0, 0.4))
    # ---- Ambient: weiche FM-Glocken in drei Lagen ----
    for i, m in enumerate([60, 72, 84]):
        t = T(4.0)
        f = hz(m)
        x = np.sin(TAU * f * t + 1.2 * np.exp(-t / 0.8) * np.sin(TAU * f * 3.5 * t)) * np.exp(-t / 1.6) * (1 - np.exp(-t / 0.004))
        neu(f"ton Glocke weich {i + 1}", blende(hall(x, 2.5, 0.4, 0.35, 880 + i)[:len(t)], 0, 0.5))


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
    text = teile[0].rstrip("\n") + (KOPF + "\n\nDiese Klänge hat `werkzeug/hiphop_bauen.py` errechnet (Sinus, FM, Rauschen, Filter, Hall, "
                                    "Lo-Fi) – keine fremden Aufnahmen. Sie stehen ebenfalls unter CC0.\n\n" + ", ".join(n for n, _ in KLAENGE) + "\n")
    if rest:
        text += "\n## " + rest
    open(liz, "w", encoding="utf-8").write(text)
    print(len(KLAENGE), "Klänge berechnet")
