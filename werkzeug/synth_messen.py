#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Wie hell und wie schrill sind die Synth-Stimmen? (ab 1.46) – Messung am echten Klang-Kern, je Stil und Synth-Aufgabe.

Je Wurf wird jede Synth-Stimme EINZELN gerechnet (alle anderen Spuren stumm, ohne Mastering, mit Regie – so wie sie im Track
klingt) und ihr Spektrum über die lauten Stellen gemessen:
  zentroid   Schwerpunkt des Spektrums in Hz (Leistung, 20 Hz – 20 kHz)
  a_2_5k     Anteil 2–5 kHz an der Stimme in dB (Präsenz: hier sitzt „schrill“)
  a_5_10k    Anteil 5–10 kHz in dB (Schärfe/Zischeln)        a_ab6k   alles über 6 kHz in dB
  spitze     Resonanz-Spitze: das stärkste Terzband zwischen 2,5 und 8 kHz gegen die ganze Oktave darunter (dB, 90. Perzentil
             über die lauten Fenster). Ein Klang, der nach oben abfällt, liegt deutlich unter 0; ein pfeifender Filter darüber
  hoechster  höchster gespielter Ton der Melodie (MIDI)      lufs     Lautheit der Einzelstimme
Dazu der Oszillator-Test (ohne Filter, ein hoher Ton): Anteil der Energie, die NICHT auf Obertönen liegt (Aliasing), in dB.

  python3 werkzeug/synth_messen.py [--stile "Dark Psy,Psycore"] [--saaten 6] [--sek 40] [--aus datei.json] [--nur-oszillator]
                                   [--helligkeit 0.4]   (Einstellung „Synth-Helligkeit“, ab 1.46)

Ohne Soundkarte, ohne Zynthian. Läuft auch gegen einen älteren Stand (dann ohne --helligkeit)."""
import collections
import copy
import ctypes
import json
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
sys.path.insert(0, HIER)

import numpy as np  # noqa: E402

import abgleich  # noqa: E402
import generator  # noqa: E402
import geschmack  # noqa: E402
import lied_hoerprobe as LH  # noqa: E402
import maschine  # noqa: E402
import mastering  # noqa: E402
import modell as M  # noqa: E402

RATE = abgleich.RATE
STILE = ["Dark Psy", "Psycore", "Psytrance", "Hi-Tech", "Tekk", "Acid", "Psy-Bounce", "Techno", "Hardtekk", "Synthwave", "Darkwave"]


def spektrum_werte(x):
    """Stereo-Ton einer Einzelstimme → Messwerte (nur die lauten Fenster zählen)"""
    mono = np.asarray(x, np.float64).mean(axis=1)
    n = 4096
    fenster = np.hanning(n)
    rahmen = [mono[a:a + n] for a in range(0, len(mono) - n, n // 2)]
    if not rahmen:
        return None
    eff = np.array([np.sqrt((r_ ** 2).mean()) for r_ in rahmen])
    if eff.max() < 1e-5:
        return None
    laut = eff > eff.max() * 0.2
    f = np.fft.rfftfreq(n, 1.0 / RATE)
    hoerbar = (f >= 20) & (f < 20000)
    band = (f >= 1200) & (f < 9000)
    summe = np.zeros(len(f))
    spitzen = []
    terzen = [(m_ / 2 ** (1 / 6.0), m_ * 2 ** (1 / 6.0)) for m_ in 2500.0 * 2 ** (np.arange(0, 6) / 3.0)]       # Terzbänder 2,5 … 8 kHz
    masken = [((f >= lo) & (f < hi), (f >= lo / 2) & (f < lo)) for lo, hi in terzen]
    for r_, ok in zip(rahmen, laut):
        if not ok:
            continue
        p = np.abs(np.fft.rfft(r_ * fenster)) ** 2
        summe += p
        if p[band].sum() > 1e-7 * p[hoerbar].sum():
            spitzen.append(max(10 * np.log10((p[mb].sum() + 1e-30) / (p[mo].sum() + 1e-30)) for mb, mo in masken))
    ges = summe[hoerbar].sum() + 1e-30

    def anteil(lo, hi):
        return round(float(10 * np.log10(summe[(f >= lo) & (f < hi)].sum() / ges + 1e-12)), 2)

    return {"zentroid": round(float((f[hoerbar] * summe[hoerbar]).sum() / ges)), "a_2_5k": anteil(2000, 5000), "a_5_10k": anteil(5000, 10000),
            "a_ab6k": anteil(6000, 20000), "spitze": round(float(np.percentile(spitzen, 90)), 1) if spitzen else None,
            "lufs": round(float(abgleich.lufs(np.asarray(x, np.float64))[0]), 1)}


def hoechster_ton(p):
    """höchster Ton der Melodie-Spur über die Kette (MIDI), so wie der Kern ihn spielt"""
    q = p["spuren"][5]["p"]
    if float(q.get("typ", 0)) < 0.5:
        return None
    basis = 36 + 12 * int(float(q.get("okt", 0))) + int(p.get("grundton", 0)) % 12 + float(q.get("tune", 0))
    hoch = None
    for m in set(p.get("kette") or []):
        for s in p["muster"][m]["spuren"][5]:
            if s:
                hoch = max(hoch if hoch is not None else -99, int(s[1]))
    return None if hoch is None else int(round(basis + hoch))


def einzelstimme(p0, t, sek, einst=None):
    """Den Track rechnen, in dem nur Spur t klingt (ohne Mastering) → Stereo-Ton"""
    p = copy.deepcopy(p0)
    for i, sp in enumerate(p["spuren"]):
        sp["p"]["mute"] = 0 if i == t else 1
    e = dict({"master_an": False}, **(einst or {}))
    LH.stauchen(p, sek)
    m, lg = abgleich.maschine_fuer(p)
    # die Regie fährt die Entwicklung (Filter, Resonanz, Hall der Stimme) – aber ohne Fills und Übergangs-Klänge: Becken, Einschläge
    # und Rauschfahnen kämen sonst mit in die Messung der Einzelstimme (sie hängen an keiner Spur)
    lauf = LH.Lauf(p, {"fills": "aus", "uebergaenge": "aus"}, m=m)
    for b in lg:
        m.befehl(b)
    abgleich.einstellungen_senden(m, p, e)
    return lauf.rechnen(sek)


def messen(stile, saaten, sek, einst=None, ausgabe=True):
    zeilen = []
    for stil in stile:
        for n in saaten:
            p = generator.erzeugen(stil, saat=n, grundton=2)
            for t in (4, 5, 6):
                sp = p["spuren"][t]
                if float(sp["p"].get("typ", 0)) < 0.5 or not any(any(p["muster"][m]["spuren"][t]) for m in p["kette"]):
                    continue
                w = spektrum_werte(einzelstimme(p, t, sek, einst))
                if not w:
                    continue
                q = sp["p"]
                w.update(stil=stil, saat=n, spur=t, rolle=sp["name"], kennung=geschmack.synth_kennung(sp), lead=(p.get("melodie") or {}).get("art") if t == 5 else "",
                         cut=round(float(q["cut"]), 3), res=round(float(q["res"]), 3), envmod=round(float(q.get("envmod", 0)), 3), drive=round(float(q.get("drive", 0)), 3),
                         okt=int(float(q.get("okt", 0))), hoechster=hoechster_ton(p) if t == 5 else None)
                zeilen.append(w)
                if ausgabe:
                    print(f"  {stil:11s} {n:3d} {sp['name']:7s} {w['kennung'][6:]:28s} Zentroid {w['zentroid']:5d} Hz · 2–5k {w['a_2_5k']:6.1f} · 5–10k {w['a_5_10k']:6.1f} · "
                          f"Spitze {w['spitze']} dB · {w['lufs']} LUFS" + (f" · höchster Ton {w['hoechster']}" if w.get("hoechster") else ""), flush=True)
    return zeilen


def zusammenfassen(zeilen):
    """→ {(Stil, Rolle): Mittelwerte}"""
    gr = collections.defaultdict(list)
    for z in zeilen:
        gr[(z["stil"], z["rolle"])].append(z)
    aus = {}
    for key, zs in gr.items():
        m = {k: round(float(np.mean([z[k] for z in zs if z.get(k) is not None])), 1) for k in ("zentroid", "a_2_5k", "a_5_10k", "a_ab6k", "spitze", "lufs", "cut", "res")}
        m["n"] = len(zs)
        hell = collections.Counter(geschmack.synth_teile(z["kennung"])[1][1] for z in zs if geschmack.synth_teile(z["kennung"]))
        m["klangfarbe"] = {geschmack.SYNTH_TON[k]: v for k, v in sorted(hell.items())}
        hoch = [z["hoechster"] for z in zs if z.get("hoechster") is not None]
        if hoch:
            m["hoechster_max"] = max(hoch)
        aus[f"{key[0]} · {key[1]}"] = m
    return aus


# ---------------------------------------------------------------------------------------------------------
# Oszillator-Test: Aliasing bei hohen Tönen
# ---------------------------------------------------------------------------------------------------------
def ton(welle, midi, sek=1.5, mehr=(), helligkeit=None, anschlag=100):
    """Ein gehaltener Ton auf der Melodie-Spur direkt am Kern (Filter ganz offen, ohne Zerre, Hall und Echo – außer „mehr“ sagt
    es anders: (("cut", 0.5), ("res", 0.8), …)). helligkeit: Einstellung „Synth-Helligkeit“ 0 … 1. → Mono-Ton (float64)"""
    kern = maschine.Kern(RATE)
    kern.je_block = 1 << 30
    lib = kern.lib
    PI = {n: i for i, n in enumerate(M.P)}
    GI = {n: i for i, n in enumerate(M.G)}
    for name, v in (("typ", 1), ("wave", welle), ("cut", 1.0), ("res", 0.0), ("envmod", 0.0), ("drive", 0.0), ("fat", 0.0), ("sub", 0.0), ("chord", 0), ("okt", 0),
                    ("decay", 1.0), ("rel", 0.3), ("vol", 0.8), ("dly", 0.0), ("rev", 0.0), ("glide", 0.0), ("tune", 0.0), ("tief", 0.0), ("mute", 0), ("sc", 0.0), ("pan", 0.0)) + tuple(mehr):
        lib.tm_set_p(5, PI[name], ctypes.c_float(float(v)))
    for name, v in (("root", 36), ("transpose", 0), ("filter", 0.5), ("leben", 0.0)):
        if name in GI:
            lib.tm_set_g(GI[name], ctypes.c_float(float(v)))
    if helligkeit is not None and hasattr(mastering, "SHELL"):
        lib.tm_master(mastering.SHELL, ctypes.c_float(float(helligkeit)))
    lib.tm_trigger(5, int(midi) - 36, int(anschlag))
    bl = 256
    a, b = np.zeros(bl, np.float32), np.zeros(bl, np.float32)
    aus = np.zeros(int(sek * RATE / bl) * bl, np.float32)
    for i in range(len(aus) // bl):
        lib.tm_process(bl, None, None, a.ctypes.data, b.ctypes.data, ctypes.addressof(kern.mi), 0, ctypes.addressof(kern.mo), ctypes.addressof(kern.nmo), 256)
        aus[i * bl:(i + 1) * bl] = 0.5 * (a + b)
    return aus.astype(np.float64)


def spektrum(x, n=32768):
    """Leistungsspektrum der letzten n Werte → (Frequenzen, Leistung)"""
    x = np.asarray(x, np.float64)[-n:]
    return np.fft.rfftfreq(len(x), 1.0 / RATE), np.abs(np.fft.rfft(x * np.blackman(len(x)))) ** 2


def oszillator(welle, midi, sek=1.5, mehr=()):
    """Ein gehaltener Ton der Welle bei ganz offenem Filter, ohne Zerre → Anteil der Energie neben den Obertönen in dB
    mehr: abweichende Regler, z. B. (("cut", 0.5), ("res", 0.8), ("drive", 0.5)) – die Zerre hinter dem Filter"""
    n = 32768
    f, p = spektrum(ton(welle, midi, sek, mehr), n)
    f0 = 440.0 * 2 ** ((midi - 69) / 12.0)
    hoerbar = (f >= 30) & (f < 20000)

    def neben(f0_):
        k = np.round(f / f0_)
        return p[hoerbar & ((np.abs(f - k * f0_) > 6 * RATE / n) | (k < 1))].sum()

    kandidaten = f0 * 2 ** (np.linspace(-0.6, 0.6, 241) / 12.0)        # (der Kern stimmt selbst: die Grundfrequenz genau suchen)
    rest = min(neben(c) for c in kandidaten)
    ges = p[hoerbar].sum() + 1e-30
    return round(float(10 * np.log10(rest / ges + 1e-14)), 1), round(float(10 * np.log10(ges + 1e-30)), 1)


def oszillator_test(ausgabe=True):
    aus = {}
    for welle, name in [(0, "Säge"), (1, "Rechteck"), (2, "Sinus")] + ([(3, "Dreieck")] if len(M.WELLEN) > 3 else []):
        for midi in (60, 72, 84, 96):
            aus[f"{name} {midi}"] = oszillator(welle, midi)[0]
            if ausgabe:
                print(f"  Oszillator {name:8s} MIDI {midi}: neben den Obertönen {aus[f'{name} {midi}']} dB", flush=True)
    for midi in (72, 84, 91):                                # wie eine Acid-Linie klingt: Filter halb offen, viel Resonanz, Zerre dahinter
        aus[f"Säge mit Zerre {midi}"] = oszillator(0, midi, mehr=(("cut", 0.55), ("res", 0.8), ("drive", 0.5)))[0]
        if ausgabe:
            print(f"  Säge, Filter 55 %, Resonanz 80 %, Zerre 50 %, MIDI {midi}: neben den Obertönen {aus[f'Säge mit Zerre {midi}']} dB", flush=True)
    return aus


def main():
    a = sys.argv[1:]

    def opt(name, std=None):
        return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else std

    aus = {"oszillator": oszillator_test()}
    if "--nur-oszillator" not in a:
        stile = [s.strip() for s in (opt("--stile") or ",".join(STILE)).split(",") if s.strip() in generator.STILE]
        einst = {"synth_hell": float(opt("--helligkeit"))} if opt("--helligkeit") else None
        zeilen = messen(stile, range(1, 1 + int(opt("--saaten", 6))), float(opt("--sek", 40)), einst)
        aus["zeilen"], aus["mittel"] = zeilen, zusammenfassen(zeilen)
        print()
        for name, m in aus["mittel"].items():
            print(f"{name:22s} n={m['n']:2d} · Zentroid {m['zentroid']:6.0f} Hz · 2–5k {m['a_2_5k']:6.1f} dB · 5–10k {m['a_5_10k']:6.1f} dB · über 6k {m['a_ab6k']:6.1f} dB · "
                  f"Spitze {m['spitze']:5.1f} dB · {m['lufs']:6.1f} LUFS · Filter {m['cut']:.2f} · Resonanz {m['res']:.2f} · {m['klangfarbe']}"
                  + (f" · höchster Ton {m['hoechster_max']}" if m.get("hoechster_max") else ""))
    if opt("--aus"):
        with open(opt("--aus"), "w", encoding="utf-8") as f:
            json.dump(aus, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
