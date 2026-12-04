#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Misst die gefühlte Lautheit der Pad-Klänge (Sätze, Ansagen, Rufe, Hupen …) und trägt sie als „lufs“ in samples/merkmale.json ein.

„laut“ (aus klang_messen.py) ist die lauteste Stelle von 50 ms – gut für Trommeln, aber ein Satz mit einem einzigen lauten Konsonanten
wirkte damit lauter, als er ist, und ein gleichmäßig lauter Satz zu leise. „lufs“ misst wie ITU-R BS.1770 (Rundfunk-Lautheit):
K-Filter (wie das Ohr: Höhen etwas mehr, tiefes Brummen weniger), Mittel über 400-ms-Blöcke, leise Pausen zählen nicht mit.
Damit stellt pads.py jeden Pad so ein, dass alle gleich laut wirken.

„radio“ (dB): so viel lauter (+) oder leiser (−) klingt der Pad mit dem Stimm-Effekt Radio als ohne – gemessen am echten Klang-Kern.
Eine tiefe Männerstimme verliert im schmalen Radio-Band viel mehr als eine helle; pads.py gleicht das je Pad aus („radio“ im Eintrag).

  python3 werkzeug/lautheit_messen.py          (nach klang_messen.py – oder allein, wenn nur Pads dazukamen)
"""
import json
import os
import sys

import numpy as np
from scipy.signal import lfilter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import klang  # noqa: E402
import pads  # noqa: E402

SR = 48000
DATEI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "samples", "merkmale.json")


def k_filter(x):
    """K-Gewichtung nach BS.1770 (Koeffizienten für 48 kHz): Höhen-Kuhle + Hochpass"""
    b1, a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585]
    b2, a2 = [1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621]
    return lfilter(b2, a2, lfilter(b1, a1, x))


def lufs(x):
    y = k_filter(np.asarray(x, dtype=np.float64))
    blk, hop = int(0.4 * SR), int(0.1 * SR)
    if len(y) < blk:                                               # kurze Klänge: ein Block über alles
        y = np.concatenate([y, np.zeros(blk - len(y))]) if len(y) > SR * 0.05 else y
        ms = [float(np.mean(y ** 2))] if len(y) else [0.0]
        if len(y) <= SR * 0.05:                                    # ganz kurz (Klick, Schlag): auf 100 ms bezogen
            ms = [float(np.sum(y ** 2)) / (0.1 * SR)]
    else:
        ms = [float(np.mean(y[i:i + blk] ** 2)) for i in range(0, len(y) - blk + 1, hop)]
    ms = np.array(ms) + 1e-12
    l_ = -0.691 + 10 * np.log10(ms)
    ms = ms[l_ > -70]                                              # absolute Schwelle
    if not len(ms):
        return -70.0
    rel = -0.691 + 10 * np.log10(ms.mean()) - 10                   # relative Schwelle: leise Pausen zählen nicht
    ms2 = ms[-0.691 + 10 * np.log10(ms) > rel]
    return round(float(-0.691 + 10 * np.log10((ms2 if len(ms2) else ms).mean())), 2)


_KERN = {}


def _spielen(x, art, st=0.6):
    """einen Klang durch den Klang-Kern schicken (ohne Echo/Hall) → Ausgabe"""
    import tempfile
    if not _KERN:
        tmp = tempfile.mkdtemp(prefix="tekk-laut-")
        os.environ.setdefault("TM_DATEN", tmp)
        os.environ.setdefault("TM_TON_SHM", os.path.join(tmp, "zustand"))
        import maschine
        import modell
        _KERN["m"], _KERN["g"] = maschine, modell.GI
    k = _KERN["m"].Kern(SR)
    L, g, BL = k.lib, _KERN["g"], 256
    for key, v in (("vol", 1.0), ("dly_mix", 0.0), ("rev_mix", 0.0), ("bpm", 120.0)):
        L.tm_set_g(g[key], v)
    x = np.asarray(x, np.float32)
    k.sample_setzen(klang.FREI_AB, np.concatenate([x, np.zeros(1, np.float32)]))
    k.befehl(L.tm_pad_fx, art, st)
    k.befehl(L.tm_pad, klang.FREI_AB, 1.0, 1.0, 0)
    n = int((len(x) / SR + 0.5) * SR)
    aus, nul = np.zeros(n, np.float32), np.zeros(BL, np.float32)
    for i in range(0, n - BL + 1, BL):
        a, b = np.zeros(BL, np.float32), np.zeros(BL, np.float32)
        k.block(BL, nul, nul, a, b, [])
        aus[i:i + BL] = a
    return aus


def radio_db(x):
    """wie viel lauter (+) / leiser (−) der Klang mit Radio (mittlere Stärke) ist als ohne"""
    return round(lufs(_spielen(x, 1)) - lufs(_spielen(x, 0)), 2)


def main():
    m = json.load(open(DATEI, encoding="utf-8"))
    namen = set()
    for zeilen in pads.BAENKE.values():
        for z in zeilen:
            k = pads._finden(z[2])
            if k:
                namen.add(k[5:] if k.startswith("frei/") else k)
    namen |= {n for n in klang.frei_liste() if n.startswith(("pad ", "stimme "))}
    werte = {}
    for n in sorted(namen):
        try:
            x = klang.wav_lesen(klang.frei_pfad(n), SR)
        except Exception as e:                                     # fehlt oder kaputt: bleibt ohne Wert
            print("übersprungen:", n, e)
            continue
        werte[n] = lufs(x)
        if "frei/" + n in m:
            m["frei/" + n]["lufs"] = werte[n]
            m["frei/" + n]["radio"] = radio_db(x)
    with open(DATEI, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=0, sort_keys=True, allow_nan=False)
    w = np.array(list(werte.values()))
    print(f"{len(werte)} Pad-Klänge gemessen: {w.min():.1f} … {w.max():.1f} LUFS, Mitte {np.median(w):.1f}")


if __name__ == "__main__":
    main()
