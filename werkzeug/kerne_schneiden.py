#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kürzt die Lesungs-Pads auf ihren Kern: statt des ganzen Satzes nur die zwei bis vier Wörter, die auf dem Pad stehen
(„Above the Clouds“ aus „Sometimes it elevates me above the clouds, at other times …“). Kurz und knackig lassen sie sich
im Takt einwerfen, ohne dass ein langer Satz über den nächsten Teil hinausläuft.

Wie: jeder Satz wird mit seinem Wortlaut (werkzeug/lesungen.json) an die Aufnahme angelegt (erzwungene Ausrichtung mit
PocketSphinx, englisches Modell – pip install pocketsphinx), so ist bekannt, wann jedes Wort beginnt und endet. Dann wird
zwischen den Wörtern geschnitten – an der leisesten Stelle davor und danach, mit kurzen Blenden, ohne Knacks.

Lang bleiben (absichtlich ein paar): Sätze mit höchstens fünf Wörtern, Sätze, in denen die Pad-Aufschrift nicht wörtlich steht,
und Sätze, bei denen die Ausrichtung unsicher ist. Das Ergebnis steht in werkzeug/kerne.json (Satz → Kern, Anfang, Ende im
alten Schnitt) – so lässt es sich nachvollziehen und wiederholen.

  python3 werkzeug/kerne_schneiden.py <ordner für die langen Fassungen (Sicherung)>      (danach klang_messen.py, lautheit_messen.py)
"""
import json
import os
import re
import shutil
import subprocess
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import klang  # noqa: E402
import pads  # noqa: E402

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FREI = os.path.join(HIER, "samples", "frei")
REZEPT = os.path.join(HIER, "werkzeug", "lesungen.json")
KERNE = os.path.join(HIER, "werkzeug", "kerne.json")


BEGLEITER = {"the", "a", "an", "my", "our", "your", "his", "her", "their", "its", "this", "that", "no", "all"}


def woerter(text):
    return [w for w in re.sub(r"[^a-z' ]", " ", text.lower().replace("—", " ").replace("-", " ").replace("&", " and ")).split() if w.strip("'")]


def ausrichten(dec, roh, w):
    dec.set_align_text(" ".join(w))
    dec.start_utt()
    dec.process_raw(roh, full_utt=True)
    dec.end_utt()
    dec.set_alignment()
    dec.start_utt()
    dec.process_raw(roh, full_utt=True)
    dec.end_utt()
    return [(re.sub(r"\(\d+\)$", "", s.name), s.start / 100.0, (s.start + s.duration) / 100.0) for s in dec.get_alignment()
            if s.name not in ("<sil>", "<s>", "</s>", "[NOISE]")]


def leiseste(x, sr, von, bis):
    """Stelle mit der wenigsten Energie zwischen von und bis (Sekunden) – dort wird geschnitten"""
    a, b = max(0, int(von * sr)), min(len(x), int(bis * sr))
    if b - a < int(0.012 * sr):
        return (von + bis) / 2
    f = int(0.006 * sr)
    e = np.convolve(x[a:b] ** 2, np.ones(f) / f, mode="same")
    return (a + int(np.argmin(e))) / sr


def main(sicherung):
    from pocketsphinx import Decoder
    dec = Decoder(samprate=16000, bestpath=False, loglevel="FATAL")
    rezept = {e["name"]: e for e in json.load(open(REZEPT, encoding="utf-8"))}
    aufschrift = {}
    for zeilen in pads.BAENKE.values():
        for z in zeilen:
            k = pads._finden(z[2])
            if k and k.startswith("frei/pad Lesung "):
                aufschrift.setdefault(k[16:], z[0])
    os.makedirs(sicherung, exist_ok=True)
    kerne, lang = {}, []
    for name, label in sorted(aufschrift.items()):
        e = rezept.get(name)
        pfad = os.path.join(FREI, f"pad Lesung {name}.wav")
        alt = os.path.join(sicherung, f"pad Lesung {name}.wav")
        if not os.path.exists(alt):
            shutil.copy2(pfad, alt)                                # immer vom langen Satz ausgehen (auch beim zweiten Lauf)
        tw, lw = woerter(e["text"]) if e else [], woerter(label.replace("…", ""))
        if not e or len(tw) <= 5 or not lw:
            lang.append((name, "kurz genug" if e else "kein Wortlaut"))
            continue
        stellen = [i for i in range(len(tw) - len(lw) + 1) if tw[i:i + len(lw)] == lw]
        if not stellen:
            lang.append((name, "Aufschrift steht nicht wörtlich im Satz"))
            continue
        roh = subprocess.run(["ffmpeg", "-v", "error", "-i", alt, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
        try:
            ws = ausrichten(dec, roh, tw)
        except Exception as x:                                     # unbekanntes Wort o. Ä.
            lang.append((name, f"Ausrichtung ging nicht ({x})"))
            continue
        if [w for w, _, _ in ws] != tw:
            lang.append((name, "Ausrichtung unsicher"))
            continue
        i0 = stellen[0]
        i1 = i0 + len(lw) - 1
        with wave.open(alt) as w_:
            sr = w_.getframerate()
        x = klang.wav_lesen(alt, sr)
        dauer_ = len(x) / sr

        def luecke(k):                                             # Pause zwischen Wort k und k+1 (Sekunden)
            return ws[k + 1][1] - ws[k][2] if 0 <= k < len(ws) - 1 else 1.0
        # nur ein Begleiter davor darf mit (the, a, my …): „the clouds“ statt „clouds“ – sonst keine Wörter dazu, aber mehr Luft
        if i0 > 0 and ws[i0 - 1][0] in BEGLEITER and luecke(i0 - 1) < 0.09:
            i0 -= 1
        # Schnitt: in der Pause (mit etwas Luft vor dem Einsatz) – sonst an der leisesten Stelle um die Wortgrenze
        if i0 == 0:
            a = max(0.0, ws[0][1] - 0.08)
        elif luecke(i0 - 1) >= 0.06:
            a = max(ws[i0 - 1][2] + 0.2 * luecke(i0 - 1), ws[i0][1] - 0.12)
        else:
            a = leiseste(x, sr, ws[i0][1] - 0.07, ws[i0][1] + 0.01)
        if i1 == len(ws) - 1:
            b = dauer_
        elif luecke(i1) >= 0.06:
            b = min(ws[i1 + 1][1] - 0.15 * luecke(i1), ws[i1][2] + 0.3)
        else:
            b = leiseste(x, sr, ws[i1][2] - 0.01, ws[i1][2] + 0.07)
        if b - a < 0.35 or b - a > 3.2:
            lang.append((name, f"Kern unpassend lang ({b - a:.2f} s)"))
            continue
        y = x[int(a * sr):int(b * sr)].copy()
        ein, aus = int(0.015 * sr), int(0.07 * sr)                # sanfter: kein Knack beim Einsatz, kein abgehackter Schluss
        y[:ein] *= np.sin(np.linspace(0, np.pi / 2, ein)) ** 2
        y[-aus:] *= np.cos(np.linspace(0, np.pi / 2, aus)) ** 2
        klang.wav_schreiben(pfad, y / max(1e-9, np.abs(y).max()) * 0.9, sr)
        kerne[name] = {"kern": " ".join(w for w, _, _ in ws[i0:i1 + 1]), "aufschrift": label, "von": round(a, 3), "bis": round(b, 3), "satz": e["text"]}
    with open(KERNE, "w", encoding="utf-8") as f:
        json.dump(kerne, f, ensure_ascii=False, indent=1)
    print(f"{len(kerne)} Sätze auf den Kern gekürzt, {len(lang)} bleiben lang:")
    for n, g in lang:
        print("  ", n, "–", g)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "/tmp/tekk-lange-saetze")
