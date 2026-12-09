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


def tokens(text):
    """Wörter wie woerter(), dazu je Wort: steht danach ein Satzzeichen? (2 = Satzende . ! ?, 1 = , ; : —, 0 = nichts)"""
    raus = []
    for roh in text.replace("—", " — ").replace("&", " and ").split():
        if roh in ("—", "–", "-"):
            if raus:
                raus[-1][1] = max(raus[-1][1], 1)
            continue
        for i, teil in enumerate(roh.split("-")):
            w = woerter(teil)
            for j, w_ in enumerate(w):
                raus.append([w_, 0])
        ende = roh.rstrip("\"'”“’)]")
        if raus and ende:
            if ende[-1] in ".!?":
                raus[-1][1] = 2
            elif ende[-1] in ",;:":
                raus[-1][1] = max(raus[-1][1], 1)
    return raus


LAUT = {"ph": "F", "th": "TH", "sh": "SH", "ch": "CH", "ck": "K", "ng": "NG", "ee": "IY", "oo": "UW", "ou": "AW", "ai": "EY", "ea": "IY",
        "oa": "OW", "ie": "IY", "au": "AO", "ei": "EY", "oi": "OY", "wh": "W", "gh": "G"}
EIN = {"a": "AE", "e": "EH", "i": "IH", "o": "AA", "u": "AH", "b": "B", "d": "D", "f": "F", "g": "G", "h": "HH", "j": "JH", "k": "K", "l": "L",
       "m": "M", "n": "N", "p": "P", "q": "K", "r": "R", "s": "S", "t": "T", "v": "V", "w": "W", "z": "Z"}


def aussprache(w):
    """Grobe Aussprache für Wörter, die das Wörterbuch nicht kennt (Euripides, Sappho …) – fürs Anlegen reicht das"""
    w = w.replace("'", "")
    ph, i = [], 0
    while i < len(w):
        if w[i:i + 2] in LAUT:
            ph.append(LAUT[w[i:i + 2]])
            i += 2
            continue
        c = w[i]
        if c == "c":
            ph.append("S" if w[i + 1:i + 2] in ("e", "i", "y") else "K")
        elif c == "x":
            ph += ["K", "S"]
        elif c == "y":
            ph.append("IY" if i == len(w) - 1 or w[i + 1:i + 2] not in "aeiou" else "Y")
        elif c == "e" and i == len(w) - 1 and len(w) > 2:
            pass                                                   # stummes e am Ende
        elif c in EIN:
            ph.append(EIN[c])
        i += 1
    return " ".join(ph) or "AH"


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
    import rausch_bauen                                            # „Rausch & Visionen“ ist schon kurz geschnitten – bleibt, wie es ist
    rausch = set(rausch_bauen.namen())
    for zeilen in pads.BAENKE.values():
        for z in zeilen:
            k = pads._finden(z[2])
            if k and k.startswith("frei/pad Lesung ") and "pad Lesung " + k[16:] not in rausch:
                aufschrift.setdefault(k[16:], z[0])
    os.makedirs(sicherung, exist_ok=True)
    kerne, lang = {}, []
    for name, label in sorted(aufschrift.items()):
        e = rezept.get(name)
        pfad = os.path.join(FREI, f"pad Lesung {name}.wav")
        alt = os.path.join(sicherung, f"pad Lesung {name}.wav")
        if not os.path.exists(alt):
            shutil.copy2(pfad, alt)                                # immer vom langen Satz ausgehen (auch beim zweiten Lauf)
        tk = tokens(e["text"]) if e else []
        tw, lw = [t[0] for t in tk], woerter(label.replace("…", ""))
        if not e or len(tw) <= 6 or not lw:
            lang.append((name, "kurz genug" if e else "kein Wortlaut"))
            continue
        for w_ in set(tw):                                         # unbekannte Wörter: grobe Aussprache ins Wörterbuch
            if dec.lookup_word(w_) is None:
                dec.add_word(w_, aussprache(w_), True)
        roh = subprocess.run(["ffmpeg", "-v", "error", "-i", alt, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
        try:
            ws = ausrichten(dec, roh, tw)
        except Exception as x:
            lang.append((name, f"Ausrichtung ging nicht ({x})"))
            continue
        if [w for w, _, _ in ws] != tw:
            lang.append((name, "Ausrichtung unsicher"))
            continue
        with wave.open(alt) as w_:
            sr = w_.getframerate()
        x = klang.wav_lesen(alt, sr)
        dauer_ = len(x) / sr

        def luecke(k):                                             # Pause zwischen Wort k und k+1 (Sekunden)
            return ws[k + 1][1] - ws[k][2] if 0 <= k < len(ws) - 1 else 1.0
        # Teilsätze: zwischen zwei Satzzeichen – eine kurze Aussage, die für sich steht
        teile_, anf = [], 0
        for k, (_, z_) in enumerate(tk):
            if z_ or k == len(tk) - 1:
                teile_.append((anf, k))
                anf = k + 1
        stellen = [i for i in range(len(tw) - len(lw) + 1) if tw[i:i + len(lw)] == lw]
        if stellen:
            i0, i1 = stellen[0], stellen[0] + len(lw) - 1
        else:                                                      # Aufschrift nicht wörtlich: der Teilsatz mit den meisten ihrer Wörter
            inhalt = [w for w in lw if len(w) > 3] or lw
            treffer = [(sum(1 for w in inhalt if w in tw[a_:b_ + 1]), -a_, a_, b_) for a_, b_ in teile_]
            bestes = max(treffer)
            if bestes[0] == 0:
                lang.append((name, "Aufschrift passt zu keinem Teilsatz"))
                continue
            i0, i1 = bestes[2], bestes[3]

        def dauer(a_, b_):
            return ws[b_][2] - ws[a_][1]
        # den Teilsatz nehmen, in dem der Kern steht (bis 3 s); ist er länger: nur bis zum näheren Satzzeichen, sonst der Kern selbst
        ta = next(a_ for a_, b_ in teile_ if a_ <= i0 <= b_)
        tb = next(b_ for a_, b_ in teile_ if a_ <= i1 <= b_)
        if dauer(ta, tb) <= 3.0:
            i0, i1 = ta, tb
        elif dauer(i0, tb) <= 3.0:
            i1 = tb
        elif dauer(ta, i1) <= 3.0:
            i0 = ta
        elif i0 > 0 and ws[i0 - 1][0] in BEGLEITER and luecke(i0 - 1) < 0.09:
            i0 -= 1
        # zu knapp (unter 1,2 s): den Nachbar-Teilsatz desselben Satzes dazu, wenn es zusammen höchstens 3 s sind
        if dauer(i0, i1) < 1.2:
            nach = next(((a_, b_) for a_, b_ in teile_ if a_ == i1 + 1), None)
            vor = next(((a_, b_) for a_, b_ in teile_ if b_ == i0 - 1), None)
            if nach and tk[i1][1] < 2 and dauer(i0, nach[1]) <= 3.0:
                i1 = nach[1]
            elif vor and tk[vor[1]][1] < 2 and dauer(vor[0], i1) <= 3.0:
                i0 = vor[0]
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
        # kein Einatmen, kein Nachgeräusch: vom ersten bzw. letzten Wort aus nur so weit gehen, bis es still wird
        # (10-ms-Rahmen unter −32 dB der lautesten Stelle) – Atemzüge in der Pause bleiben draußen
        f = int(0.01 * sr)
        n_ = len(x) // f
        h = np.sqrt(np.mean(x[:n_ * f].reshape(n_, f) ** 2, axis=1) + 1e-12)
        still = h < h[int(ws[i0][1] * 100):int(ws[i1][2] * 100) + 1].max() * 10 ** (-32 / 20)
        k_ = min(n_ - 1, int(ws[i1][2] * 100))
        while k_ < n_ - 1 and not still[k_] and k_ < int((ws[i1][2] + 0.15) * 100):
            k_ += 1
        b = min(b, k_ / 100.0 + 0.03)
        k_ = max(0, int(ws[i0][1] * 100) - 1)
        while k_ > 0 and not still[k_] and k_ > int((ws[i0][1] - 0.08) * 100):
            k_ -= 1
        a = max(a, k_ / 100.0 - 0.02)
        if b - a < 0.35 or b - a > 3.4:
            lang.append((name, f"Kern unpassend lang ({b - a:.2f} s)"))
            continue
        y = x[int(a * sr):int(b * sr)].copy()
        ein, aus = int(0.015 * sr), int(0.05 * sr)                # sanfter: kein Knack beim Einsatz, kein abgehackter Schluss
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
