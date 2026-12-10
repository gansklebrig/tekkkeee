#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Misst jeden Klang aus und schreibt samples/merkmale.json – danach wählt und stimmt der Würfel.

  ton     Tonhöhe als MIDI-Zahl mit Nachkomma (69 = A 440 Hz) – oder null, wenn der Klang keinen klaren Ton hat
  sicher  wie eindeutig der Ton ist (0–1)
  laut    Lautheit in dB (lauteste 50 ms, Höhen stärker gewichtet – so empfindet es das Ohr)
  hell    Schwerpunkt des Spektrums in Hz
  lang    wirksame Länge in Sekunden (bis der Klang 30 dB unter seiner Spitze bleibt)
  flach   0 = einzelner Pfeifton … 1 = reines Rauschen

  python3 werkzeug/klang_messen.py       (nach frei_bauen.py und psy_bauen.py)
"""
import json
import os
import sys
import tempfile

import numpy as np
import warnings
warnings.simplefilter('ignore', RuntimeWarning)   # leere Fenster/Stille: Ergebnis wird ohnehin als „kein Ton“ gewertet

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import klang  # noqa: E402

SR = 48000


def tonhoehe(x):
    """Grundton über Autokorrelation, in drei Fenstern nach dem Anschlag; → (midi, sicherheit)"""
    funde = []
    n = 4096 * 2
    for start in (int(0.02 * SR), int(0.06 * SR), int(0.12 * SR)):
        if start + n > len(x):
            teil = x[max(0, len(x) - n):]
        else:
            teil = x[start:start + n]
        if len(teil) < 2048 or np.abs(teil).max() < 0.02 * (np.abs(x).max() + 1e-9):
            continue
        teil = (teil - teil.mean()) * np.hanning(len(teil))
        spek = np.fft.rfft(teil, 2 * len(teil))
        ak = np.fft.irfft(np.abs(spek) ** 2)[:len(teil)]
        if ak[0] <= 0:
            continue
        ak = ak / ak[0]
        lo, hi = int(SR / 1800), min(len(ak) - 2, int(SR / 28))
        # erst nach dem ersten Tal suchen
        tal = lo + int(np.argmax(ak[lo:hi] < 0.3)) if np.any(ak[lo:hi] < 0.3) else lo
        if tal >= hi - 2:
            continue
        i = tal + int(np.argmax(ak[tal:hi]))
        gut = float(ak[i])
        # kleinste Verzögerung nehmen, die fast so gut ist (gegen Oktavfehler nach unten)
        for teiler in (4, 3, 2):
            j = int(round(i / teiler))
            if j > tal and ak[j] > 0.9 * gut:
                i, gut = j, float(ak[j])
                break
        if 1 <= i < len(ak) - 1:
            a, b, c = ak[i - 1], ak[i], ak[i + 1]
            d = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
            f = SR / (i + d)
            funde.append((69 + 12 * np.log2(f / 440.0), gut))
    if not funde:
        return None, 0.0
    funde.sort(key=lambda t: -t[1])
    midi, gut = funde[0]
    nah = [m for m, g in funde if abs(m - midi) < 0.7]
    return float(np.median(nah)), float(gut * (0.6 + 0.4 * len(nah) / len(funde)))


def _yin(x, fmin=28, fmax=1800):
    """Zweite Meinung: YIN über die ganze tragende Länge (Median vieler Fenster) → (midi, güte) oder (None, 0)"""
    n = 2048
    lo, hi = int(SR / fmax), int(SR / fmin)
    spitze = np.abs(x).max() + 1e-9
    werte, guete = [], []
    taus = np.arange(1, hi + 1)
    for start in range(int(0.03 * SR), max(int(0.03 * SR) + 1, len(x) - n - hi), int(0.02 * SR)):
        teil = x[start:start + n + hi]
        if len(teil) < n + hi or np.sqrt(np.mean(teil[:n] ** 2)) < 0.03 * spitze:
            if werte and start > 0.5 * SR:
                break
            continue
        a = teil[:n]
        kum = np.concatenate([[0.0], np.cumsum(teil ** 2)])
        m = 1 << int(np.ceil(np.log2(2 * len(teil))))
        kor = np.fft.irfft(np.fft.rfft(teil, m) * np.conj(np.fft.rfft(a, m)), m)[:hi + 1]
        d = np.empty(hi + 1)
        d[0] = 0.0
        d[1:] = np.sum(a ** 2) + (kum[taus + n] - kum[taus]) - 2 * kor[1:]
        cm = np.ones(hi + 1)
        cm[1:] = d[1:] * taus / np.maximum(np.cumsum(d[1:]), 1e-12)
        unter = np.nonzero(cm[lo:] < 0.15)[0]
        if len(unter):
            t_ = lo + unter[0]
            while t_ + 1 <= hi and cm[t_ + 1] < cm[t_]:
                t_ += 1
        else:
            t_ = lo + int(np.argmin(cm[lo:]))
            if cm[t_] > 0.4:
                continue
        tt = float(t_)
        if 1 <= t_ < hi:
            a_, b_, c_ = cm[t_ - 1], cm[t_], cm[t_ + 1]
            dd = a_ - 2 * b_ + c_
            tt += 0.5 * (a_ - c_) / dd if dd else 0.0
        werte.append(69 + 12 * np.log2(SR / tt / 440))
        guete.append(1 - cm[t_])
        if len(werte) >= 25:
            break
    if len(werte) < 3:
        return None, 0.0
    w = np.array(werte)
    med = np.median(w)
    nah = np.abs(w - med) < 0.5
    return float(np.median(w[nah])), float(np.mean(nah) * np.mean(np.array(guete)[nah]))


def _harmonik(x):
    """Dritte Meinung: welcher Grundton erklärt die Teiltöne im Spektrum am besten (Harmonik-Summe) → midi oder None"""
    n = min(len(x), int(0.6 * SR))
    st = int(0.03 * SR)
    teil = x[st:st + n]
    if len(teil) < 4096:
        teil = x[:n]
    if len(teil) < 1024:
        return None
    S = np.log(1e-9 + np.abs(np.fft.rfft(teil * np.hanning(len(teil)), 8 * len(teil))))
    df = SR / (8 * len(teil))
    kand = 440.0 * 2 ** ((np.arange(28 * 4, 96 * 4) / 4 - 69) / 12)
    summe = np.zeros(len(kand))
    for h in range(1, 7):
        idx = np.round(h * kand / df).astype(int)
        gueltig = idx + 2 < len(S)
        breit = np.full(len(kand), -1e9)
        for o in range(-2, 3):
            breit[gueltig] = np.maximum(breit[gueltig], S[np.clip(idx[gueltig] + o, 0, len(S) - 1)])
        summe += np.where(gueltig, breit, 0.0) / h
    return float(69 + 12 * np.log2(kand[int(np.argmax(summe))] / 440))


def _klasse(a, b):
    """Abstand zweier Töne als Tonklasse (−6 … +6 Halbtöne): Oktaven zählen nicht"""
    return (a - b + 6) % 12 - 6


def ton_entscheiden(x, ton, sicher, tonal=True):
    """Drei Messungen (Autokorrelation, YIN, Harmonik-Summe) – es gilt die Tonklasse, auf die sich mindestens zwei einigen.
    Bei Glocken, Kalimbas, Glockenspielen (unharmonische Teiltöne) lag die erste Messung oft eine Quarte oder Terz daneben –
    gestimmt klang die Melodie dann schief. Einigen sich keine zwei, gilt der Klang als „ohne klaren Ton“ (sicher < 0,55)."""
    y, yg = _yin(x)
    h = _harmonik(x)
    meinungen = [(ton, sicher), (y, yg), (h, 0.6)]
    meinungen = [(m, g) for m, g in meinungen if m is not None and np.isfinite(m)]
    if ton is not None and any(m is not None for m, _ in meinungen[1:]):
        if any(abs(_klasse(m, ton)) < 0.5 for m, _ in meinungen[1:]):
            return ton, sicher                                   # die erste Messung hat eine Bestätigung: bleibt (auf den Cent gleich)
    for i in range(len(meinungen)):
        for j in range(i + 1, len(meinungen)):
            a, b = meinungen[i][0], meinungen[j][0]
            if abs(_klasse(a, b)) < 0.5:
                gewaehlt = b if j == 1 else a                    # (YIN ist bei Glocken die feinere: wenn sie dabei ist, ihr Wert)
                return float(gewaehlt), float(max(0.6, min(0.9, max(meinungen[i][1], meinungen[j][1]))))
    # Trommeln (Kick, Tom, Tabla …) gleiten oft im Ton: ihr Anschlag und ihr Ausklang liegen verschieden hoch. Ohne Einigung bleibt
    # bei ihnen die erste Messung – sie werden ohnehin nur in der Nähe gestimmt. Melodie-Klänge ohne Einigung werden nicht gestimmt.
    return (ton, sicher) if not tonal else (ton, min(sicher, 0.5))


TROMMELN = ("kick", "snare", "hat", "perc", "clap", "rim", "tom")
# selbst berechnete Klänge, deren Ton feststeht (die FM-Glocken und die Akkorde täuschen die Messung um eine Oktave)
BEKANNT = {**{f"ton Glocke weich {i + 1}": 60 + 12 * i for i in range(3)},
           **{f"ton Lofi Akkord {n}": 60 for n in ("Dur7", "Moll11", "Moll7", "Moll9", "Sus")},
           # der Sänger der vocobox-Aufnahmen singt gut einen Halbton höher als der Dateiname sagt
           **{f"stimme Gesang {i + 1}": m + 1 for i, m in enumerate((38, 40, 42, 44, 48, 50, 52, 54, 56))},
           # Welt-Klänge (werkzeug/welt_bauen.py): berechnete Töne und gemischte Skank-Akkorde stehen fest, die Sitar laut ihrer .sfz
           **{f"ton Skank {n}": 60 for n in ("Orgel 1", "Orgel 2", "Klavier 1", "Klavier 2", "Gitarre 1", "Gitarre 2", "Klavier Orgel 1")},
           **{f"ton Klangschale {i + 1}": m for i, m in enumerate((60, 67, 72))}, **{f"ton Zungentrommel {i + 1}": m for i, m in enumerate((50, 57, 62))},
           "saite Tanpura 1": 48, "saite Tanpura 2": 48, "bass Dub rund 1": 36, "bass Dub rund 2": 36,
           **{f"saite Sitar Raga {i + 1}": m for i, m in enumerate((48, 55, 60, 67))}}
OHNE_TON = {f"fx Scratch {i}" for i in (1, 2, 3)} | {f"blas Didgeridoo Phrase {i}" for i in range(1, 6)} | {"saite Sitar Gleiten 1", "fx Gong Kratzen 1"}
OHNE_TON_ANFANG = ("stimme Ruf ", "stimme Ausruf ", "stimme Growl ")   # gesprochen und geschrien: nicht in die Tonart ziehen
TON_FEST_ANFANG = ("ton Skank ", "ton Klangschale ", "saite Tanpura ")   # Akkorde und Teilton-Klänge: Ton und Oktave stehen fest (BEKANNT)


def ist_tonal(name):
    """Ist der Klang (nach seinem Namen) ein Melodie-, Bass- oder Flächenklang – keine Trommel?"""
    n = name.split("/")[-1].lower() if "/" in name and not name.startswith("frei/") else name.lower()
    gruppe = name.split("/")[0].lower() if "/" in name and not name.startswith("frei/") else n.replace("frei/", "").split(" ")[0]
    return gruppe not in TROMMELN


def messen(x, soll=None, tonal=True):
    """soll: Tonhöhe laut Dateiname der Quelle (MIDI-Zahl), wenn bekannt – sie entscheidet die Tonklasse.
    tonal: False bei Trommeln (siehe ton_entscheiden)"""
    x = np.asarray(x, dtype=np.float64)
    spitze = np.abs(x).max() + 1e-9
    huell = np.abs(x)
    ueber = np.nonzero(huell > spitze * 10 ** (-30 / 20))[0]
    lang = (ueber[-1] + 1) / SR if len(ueber) else 0.0
    spek = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    f = np.fft.rfftfreq(len(x), 1 / SR)
    kraft = spek ** 2
    hell = float((f * kraft).sum() / (kraft.sum() + 1e-12))
    band = kraft[(f > 100) & (f < 16000)] + 1e-12
    flach = float(np.exp(np.mean(np.log(band))) / np.mean(band))
    # Lautheit: lauteste 50 ms, grob gehörrichtig gewichtet (Bässe leiser, 2–5 kHz lauter)
    gew = np.sqrt((f ** 2 / (f ** 2 + 150.0 ** 2)) * (1 + 2.0 * np.exp(-((np.log2((f + 1) / 3200.0)) ** 2) / 1.2)))
    gewichtet = np.fft.irfft(np.fft.rfft(x) * gew, len(x))
    w = int(0.05 * SR)
    if len(gewichtet) > w:
        e = np.convolve(gewichtet ** 2, np.ones(w) / w, mode="valid").max()
    else:
        e = np.mean(gewichtet ** 2)
    ton, sicher = tonhoehe(x)
    if ton is not None and not np.isfinite(ton):
        ton, sicher = None, 0.0
    if soll is not None:
        bezug = ton if ton is not None else (_yin(x)[0] or soll)
        if abs(_klasse(soll, bezug)) >= 0.5:                     # der Dateiname sagt eine andere Tonklasse: er hat recht, die Oktave bleibt
            bezug = _yin(x)[0] if _yin(x)[0] is not None and abs(_klasse(soll, _yin(x)[0])) < 0.5 else bezug + _klasse(soll, bezug)
        ton, sicher = float(bezug), max(sicher, 0.9)
    else:
        ton, sicher = ton_entscheiden(x, ton, sicher, tonal)
    if ton is not None and not np.isfinite(ton):                # (NaN stünde sonst in der Datei – das ist kein gültiges JSON)
        ton, sicher = None, 0.0
    if not np.isfinite(sicher):
        sicher = 0.0
    return {"ton": None if ton is None else round(ton, 2), "sicher": round(sicher, 2), "laut": round(10 * np.log10(e + 1e-12), 1),
            "hell": round(hell), "lang": round(lang, 3), "flach": round(flach, 3)}


def vcsl_noten(plan_datei):
    """Aus der VCSL-Auswahl: Klangname → Note aus dem Original-Dateinamen (z. B. glock_loud_C5_01.wav → 72)"""
    import re
    noten = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    raus = {}
    try:
        with open(plan_datei, encoding="utf-8") as f:
            plan = json.load(f)
    except (OSError, ValueError):
        return raus
    for pfad, gruppe, name in plan:
        m = re.search(r"(?<![A-Za-z])([A-G])([#b]?)(-?\d)(?![0-9])", pfad.split("/")[-1])
        if m:
            raus[f"{gruppe} {name}"] = 12 * (int(m.group(3)) + 1) + noten[m.group(1)] + {"#": 1, "b": -1}.get(m.group(2), 0)
    return raus


if __name__ == "__main__":
    hier = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    raus = {}
    tmp = tempfile.mkdtemp()
    klang.werk_bauen(tmp, SR)
    for i, name in enumerate(klang.NAMEN):
        raus[name] = messen(klang.wav_lesen(klang.pfad(tmp, i), SR), tonal=ist_tonal(name))
    soll = vcsl_noten(os.path.join(hier, "werkzeug", "vcsl_plan.json"))
    soll.update(BEKANNT)
    for name in klang.frei_liste():
        raus["frei/" + name] = messen(klang.wav_lesen(klang.frei_pfad(name), SR), soll.get(name), ist_tonal("frei/" + name))
        if name in OHNE_TON or name.startswith(OHNE_TON_ANFANG):
            raus["frei/" + name].update(ton=None, sicher=0.0)
        if name.startswith(TON_FEST_ANFANG) and name in BEKANNT:
            raus["frei/" + name].update(ton=float(BEKANNT[name]), sicher=0.9)
    with open(os.path.join(hier, "samples", "merkmale.json"), "w", encoding="utf-8") as f:
        json.dump(raus, f, ensure_ascii=False, indent=0, sort_keys=True, allow_nan=False)
    print(len(raus), "Klänge vermessen")
