#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Vierte Ladung freier Klänge: Stimmen.

  1. Gesungene Töne und Vokale eines Sängers – vocobox „Human Voice Dataset“ (MIT-Lizenz, Vermerk in LIZENZ.md)
     https://github.com/vocobox/human-voice-dataset
  2. Rufe vor dem Drop („Are you ready“, „Drop the bass“, „Here we go“ …), Ausrufe und Zahlen – Karoryfer „272 Merry Orks“ (CC0)
     https://github.com/sfzinstruments/karoryfer.272-merry-orks
     (nur allgemeine Rufe – keine Zeilen bekannter Lieder, keine Flüche)
  3. Selbst berechnete Vocal-Chops: Silben (Da, Ya, Na, Ah, Oh, Eh, Uh, Wa) aus Formanten, in drei Lagen – CC0

  python3 werkzeug/stimmen_bauen.py <ordner-mit-human-voice-dataset> <ordner-mit-karoryfer.272-merry-orks>
         (beide mit git clone --filter=blob:none --no-checkout; danach klang_messen.py)
"""
import os
import re
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import frei_bauen as FB  # noqa: E402
import klang  # noqa: E402

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIEL = os.path.join(HIER, "samples", "frei")
KOPF = "\n## Selbst berechnet und aufgenommen: Stimmen (gesungene Töne, Rufe, Vocal-Chops)"
FB.MAX.update(stimme=3.5)
SR = FB.RATE

# eine Aufnahme je Ton, jeder zweite Halbton (für saubere Lagen) – D2 bis G#3; darüber täuscht die Messung (Oktave)
GESANG_MIDI = (38, 40, 42, 44, 48, 50, 52, 54, 56)
NOTEN = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
VOKALE = {"a": "A", "e": "E", "i": "I", "o": "O", "ou": "Ou", "u": "Ü"}
RUFE = {"all_right": "All Right", "are_you_ready": "Are You Ready", "drop_the_bass": "Drop The Bass", "here_we_go": "Here We Go",
        "here_it_comes": "Here It Comes", "lets_go": "Lets Go", "move_it": "Move It", "turn_it_up": "Turn It Up", "turn_up_the_bass": "Turn Up The Bass",
        "go": "Go", "hell_yeah": "Hell Yeah", "yeah": "Yeah", "light_it_up": "Light It Up", "to_the_beat_now": "To The Beat Now",
        "one_two_three_four": "One Two Three Four", "its_only_the_beginning": "Only The Beginning", "conquer_the_floor": "Conquer The Floor",
        "the_humans_are_coming": "Humans Are Coming", "kiss_my_bass": "Kiss My Bass", "exterminieren": "Exterminieren"}
AUSRUFE = {"hey_rr1": "Hey", "oh_rr1": "Oh", "ay_rr1": "Ay", "ugh_rr1": "Ugh", "go_rr1": "Go kurz", "inhale_rr1": "Einatmen",
           "numbers_one": "Eins", "numbers_two": "Zwei", "numbers_three": "Drei", "numbers_four": "Vier"}
GROWL = {"a_from_car_rr1": "A", "o_from_go_rr1": "O", "ee_from_beer_rr1": "I", "ow_from_cow_rr1": "Au"}


def midi(name):
    m = re.match(r"([A-G]#?)(\d)$", name)
    return 12 * (int(m.group(2)) + 1) + NOTEN[m.group(1)] if m else None


def holen(quelle, pfade):
    subprocess.run(["git", "-C", quelle, "checkout", "HEAD", "--"] + pfade, check=True)


def formant_silbe(f0, silbe, sek=0.55, seed=1):
    """Eine gesungene Silbe aus Formanten: Puls-Quelle (Stimmlippen) durch drei Resonanzen, mit Konsonant am Anfang"""
    r = np.random.default_rng(seed)
    t = np.arange(int(SR * sek)) / SR
    form = {"a": (800, 1150, 2900), "o": (450, 800, 2830), "e": (400, 2000, 2550), "u": (325, 700, 2530), "i": (300, 2300, 3000)}
    anfang, vokal = {"Da": ("d", "a"), "Ya": ("y", "a"), "Na": ("n", "a"), "Ah": ("", "a"), "Oh": ("", "o"), "Eh": ("", "e"), "Uh": ("", "u"),
                     "Wa": ("w", "a")}[silbe]
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.3 * t) * np.minimum(1, t / 0.25)
    gleit = 1 + (0.06 if anfang in ("y", "w") else 0.0) * np.exp(-t / 0.05) * (-1)
    ph = np.cumsum(f0 * vib * gleit) / SR
    quelle = sum((1.0 / k) * np.sin(2 * np.pi * k * ph) for k in range(1, 40) if k * f0 < SR / 2.2)
    quelle += 0.02 * r.standard_normal(len(t))
    f1, f2, f3 = form[vokal]
    if anfang == "y":                                  # „Y“: kommt vom I
        fi = form["i"]
        w = np.exp(-t / 0.06)
        f1, f2, f3 = (fi[0] * w + f1 * (1 - w), fi[1] * w + f2 * (1 - w), fi[2] * w + f3 * (1 - w))
    elif anfang == "w":                                # „W“: kommt vom U
        fu = form["u"]
        w = np.exp(-t / 0.06)
        f1, f2, f3 = (fu[0] * w + f1 * (1 - w), fu[1] * w + f2 * (1 - w), fu[2] * w + f3 * (1 - w))
    x = (FB_svf(quelle, f1, 8) + 0.5 * FB_svf(quelle, f2, 10) + 0.25 * FB_svf(quelle, f3, 12))
    if anfang == "d":                                  # kurzer Verschluss-Knack
        x[:int(0.012 * SR)] *= 0.1
        x[int(0.012 * SR):int(0.02 * SR)] += 0.4 * r.standard_normal(int(0.02 * SR) - int(0.012 * SR))
    if anfang == "n":                                  # Nasal: am Anfang dumpf
        x *= 0.4 + 0.6 * np.minimum(1, t / 0.06)
    hk = np.minimum(1, t / 0.012) * np.where(t < sek - 0.12, 1.0, np.maximum(0, (sek - t) / 0.12))
    return x * hk


def FB_svf(x, f, q):
    """Bandpass um f (Hz, auch als Kurve)"""
    import psy_bauen as P
    return P.svf(x, f, q, "bp")


def main(vocobox, orks):
    zeilen = []
    # 1. gesungene Töne (eine Aufnahme je Ton, aufsteigend nummeriert – damit der Würfel sie als Lagen eines Instruments spielt)
    basis = "data/voices/martin/notes/exports/mono"
    alle = subprocess.run(["git", "-C", vocobox, "ls-tree", "-r", "--name-only", "HEAD", basis], capture_output=True, text=True, check=True).stdout.split()
    toene = sorted((midi(os.path.basename(p)[:-4]), p) for p in alle if midi(os.path.basename(p)[:-4]) is not None)
    toene = [(m, p) for m, p in toene if m in GESANG_MIDI and re.match(r"[A-G]#?\d\.wav$", os.path.basename(p))]
    vok = [f"data/voices/martin/voyels/exports/mono/_-{v}-c3.wav" for v in VOKALE]
    holen(vocobox, [p for _, p in toene] + vok)
    for n, (m, p) in enumerate(toene, 1):
        x = FB.lesen(os.path.join(vocobox, p))
        if FB.schreiben(ZIEL, f"stimme Gesang {n}", x / max(1e-6, np.abs(x).max()) * 0.9, "stimme"):
            zeilen.append(f"| stimme Gesang {n} | vocobox | `{os.path.basename(p)}` |")
    for v, name in VOKALE.items():
        p = f"data/voices/martin/voyels/exports/mono/_-{v}-c3.wav"
        x = FB.lesen(os.path.join(vocobox, p))
        if FB.schreiben(ZIEL, f"stimme Vokal {name}", x / max(1e-6, np.abs(x).max()) * 0.9, "stimme"):
            zeilen.append(f"| stimme Vokal {name} | vocobox | `{os.path.basename(p)}` |")
    # 2. Rufe und Ausrufe
    pfade = ([f"samples/predrop/{k}.wav" for k in RUFE] + [f"samples/misc/{k}.wav" for k in AUSRUFE] + [f"samples/vowels/{k}.wav" for k in GROWL]
             + [f"samples/dipthongs/{k}.wav" for k in GROWL])
    vorhanden = set(subprocess.run(["git", "-C", orks, "ls-tree", "-r", "--name-only", "HEAD", "samples"], capture_output=True, text=True, check=True).stdout.split())
    holen(orks, [p for p in pfade if p in vorhanden])
    for gruppe, tabelle, vor in ((("predrop",), RUFE, "Ruf"), (("misc",), AUSRUFE, "Ausruf"), (("vowels", "dipthongs"), GROWL, "Growl")):
        for k, name in tabelle.items():
            p = next((f"samples/{g}/{k}.wav" for g in gruppe if f"samples/{g}/{k}.wav" in vorhanden), None)
            if not p:
                continue
            x = FB.lesen(os.path.join(orks, p))
            if FB.schreiben(ZIEL, f"stimme {vor} {name}", x / max(1e-6, np.abs(x).max()) * 0.9, "stimme"):
                zeilen.append(f"| stimme {vor} {name} | 272 Merry Orks | `{p}` |")
    # 3. berechnete Vocal-Chops: acht Silben in drei Lagen (C3, C4, G4)
    rechen = []
    for j, silbe in enumerate(("Da", "Ya", "Na", "Ah", "Oh", "Eh", "Uh", "Wa")):
        for k, m in enumerate((48, 60, 67)):
            x = formant_silbe(440.0 * 2 ** ((m - 69) / 12), silbe, 0.55, 900 + 10 * j + k)
            name = f"stimme Chop {silbe} {k + 1}"
            klang.wav_schreiben(os.path.join(ZIEL, name + ".wav"), x / max(1e-9, np.abs(x).max()) * 0.9, SR)
            rechen.append(name)
    liz = os.path.join(ZIEL, "LIZENZ.md")
    text = open(liz, encoding="utf-8").read().split(KOPF)[0].rstrip("\n")
    text += (KOPF + "\n\n**Gesungene Töne und Vokale** (`stimme Gesang …`, `stimme Vokal …`): vocobox, Human Voice Dataset, "
             "https://github.com/vocobox/human-voice-dataset – MIT-Lizenz:\n\n> The MIT License (MIT) · Copyright (c) 2014 vocobox · Permission is "
             "hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the \"Software\"), "
             "to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, "
             "sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following "
             "conditions: The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software. "
             "THE SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND.\n\n"
             "**Rufe, Ausrufe, Growls** (`stimme Ruf …`, `stimme Ausruf …`, `stimme Growl …`): Karoryfer Samples, 272 Merry Orks, "
             "https://github.com/sfzinstruments/karoryfer.272-merry-orks – CC0 1.0.\n\n"
             "| Klang | Quelle | Datei |\n|---|---|---|\n" + "\n".join(zeilen) +
             "\n\n**Vocal-Chops** (`stimme Chop …`): von `werkzeug/stimmen_bauen.py` aus Formanten berechnet – CC0.\n\n" + ", ".join(rechen) + "\n")
    open(liz, "w", encoding="utf-8").write(text)
    print(len(zeilen), "Aufnahmen,", len(rechen), "berechnete Silben")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
