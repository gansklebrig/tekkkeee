#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Baut samples/frei aus freien Quellen (alle CC0 / gemeinfrei) und schreibt samples/frei/LIZENZ.md.

  python3 werkzeug/frei_bauen.py <sonic-pi>/etc/samples <VCSL> <vcsl_plan.json> <meadowlark-factory-library>
  python3 werkzeug/psy_bauen.py          (danach: die selbst berechneten Psy-/Dunkel-Klänge)

  Sonic Pi    https://github.com/sonic-pi-net/sonic-pi   (etc/samples)
  VCSL        https://github.com/sgossner/VCSL           (Versilian Community Sample Library; Auswahl in vcsl_plan.json)
  Meadowlark  https://github.com/BillyDM/meadowlark-factory-library

Jeder Klang wird mono, 44,1 kHz, 16 Bit; Stille vorn weg, auf eine sinnvolle Länge gekürzt, ausgeblendet, ausgesteuert.
Braucht ffmpeg (nur hier beim Bauen – auf dem Zynthian nicht)."""
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import klang  # noqa: E402

RATE = 44100
MAX = {"kick": 0.9, "snare": 1.0, "hat": 1.2, "perc": 1.3, "bass": 2.0, "ton": 2.5, "fx": 3.0, "atmo": 4.0, "psy": 2.0, "stimme": 1.5}
WEG = {"misc_burp", "vinyl_hiss", "tbd_fxbed_loop", "drum_roll"}
NAMEN = {"bd": "kick", "sn": "snare", "hat": "hat", "ride": "hat", "tabla": "perc", "bass": "bass", "ambi": "atmo", "misc": "fx",
         "vinyl": "fx", "mehackit": "stimme", "guit": "ton"}
EINZELN = {"drum_bass_hard": "kick", "drum_bass_soft": "kick", "drum_heavy_kick": "kick", "elec_soft_kick": "kick",
           "elec_hollow_kick": "kick", "drum_snare_hard": "snare", "drum_snare_soft": "snare", "elec_snare": "snare",
           "elec_lo_snare": "snare", "elec_hi_snare": "snare", "elec_mid_snare": "snare", "elec_filt_snare": "snare",
           "perc_snap": "snare", "perc_snap2": "snare", "drum_cymbal_closed": "hat", "drum_cymbal_pedal": "hat",
           "drum_cymbal_open": "hat", "drum_cymbal_hard": "hat", "drum_cymbal_soft": "hat", "drum_splash_hard": "hat",
           "drum_splash_soft": "hat", "elec_cymbal": "hat", "elec_tick": "hat", "tbd_perc_hat": "hat",
           "elec_bell": "ton", "elec_chime": "ton", "elec_ping": "ton", "elec_twang": "ton", "elec_beep": "ton",
           "elec_triangle": "ton", "perc_bell": "ton", "perc_bell2": "ton", "ambi_piano": "ton", "ambi_choir": "ton",
           "ambi_glass_hum": "atmo", "tbd_highkey_c4": "ton", "tbd_pad_1": "ton", "tbd_pad_2": "ton", "tbd_pad_3": "ton",
           "tbd_pad_4": "ton", "tbd_voctone": "ton", "glitch_bass_g": "bass", "glitch_robot1": "fx", "glitch_robot2": "fx",
           "perc_swash": "fx", "perc_swoosh": "fx", "perc_door": "fx", "perc_impact1": "fx", "perc_impact2": "fx"}


def gruppe(stamm):
    if stamm in EINZELN:
        return EINZELN[stamm]
    return NAMEN.get(stamm.split("_")[0], "perc")


def titel(stamm, g):
    t = stamm.split("_")
    if t[0] in ("bd", "sn", "hat", "bass", "drum", "elec", "perc", "tbd", "ambi", "misc", "guit", "ride") and len(t) > 1:
        t = t[1:]
    name = " ".join(x.capitalize() for x in t)
    return {"elec_bell": "E-Bell", "ambi_swoosh": "Swoosh Lang"}.get(stamm, name)


def lesen(pfad):
    roh = subprocess.run(["ffmpeg", "-v", "error", "-i", pfad, "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(roh, dtype="<i2").astype(np.float64) / 32768


def schreiben(ziel, name, x, g):
    spitze = np.abs(x).max()
    if spitze < 0.01:
        return False
    an = np.nonzero(np.abs(x) > spitze * 0.02)[0]
    x = x[max(0, an[0] - 20):][:int(MAX[g] * RATE)].copy()
    aus = min(len(x), int((0.25 if MAX[g] >= 2 else 0.04) * RATE))
    x[-aus:] *= np.linspace(1, 0, aus)
    if os.path.exists(os.path.join(ziel, name + ".wav")):
        raise SystemExit(f"Name doppelt: {name}")
    klang.wav_schreiben(os.path.join(ziel, name + ".wav"), x, RATE)
    return True


def main(sonic, vcsl, plan, meadow, ziel):
    import json
    import re
    os.makedirs(ziel, exist_ok=True)
    for f in os.listdir(ziel):
        if f.endswith(".wav"):
            os.remove(os.path.join(ziel, f))
    txt = """# Freie Klänge (samples/frei)

Alle Klänge in diesem Ordner sind **gemeinfrei (Creative Commons 0, CC0 1.0)** –
https://creativecommons.org/publicdomain/zero/1.0/ – und dürfen ohne Auflagen benutzt werden, auch auf der Bühne
und in veröffentlichter Musik. Für die Tekk-Maschine wurden sie mit `werkzeug/frei_bauen.py` auf mono/44,1 kHz
gebracht, gekürzt, ausgeblendet und ausgesteuert.

## Aus Sonic Pi

https://github.com/sonic-pi-net/sonic-pi, Ordner `etc/samples` – CC0-Aufnahmen von freesound.org und gespendete
Klänge von The Black Dog.

| Klang | Name bei Sonic Pi | Ursprung |
|---|---|---|
"""
    readme = open(os.path.join(sonic, "README.md"), encoding="utf-8").read()
    q = {n.replace("_", ""): u.strip() for n, u in re.findall(r"`:?(\w+)`\s*-\s*(.+)", readme)}
    for datei in sorted(os.listdir(sonic)):
        stamm, endung = os.path.splitext(datei)
        if endung != ".flac" or stamm.startswith(("loop_", "arovane_")) or stamm in WEG:
            continue
        g = gruppe(stamm)
        name = f"{g} {titel(stamm, g)}"
        if schreiben(ziel, name, lesen(os.path.join(sonic, datei)), g):
            txt += f"| {name} | `{stamm}` | {q[stamm.replace('_', '')]} |\n"
    txt += """
## Aus der Versilian Community Sample Library (VCSL)

https://github.com/sgossner/VCSL – „This collection is under a Creative Commons 0 license“ (Versilian Studios).
Echte Schlaginstrumente, Metall, Glocken, Trommeln.

| Klang | Datei in VCSL |
|---|---|
"""
    for pfad, g, name in json.load(open(plan, encoding="utf-8")):
        name = f"{g} {name}"
        if schreiben(ziel, name, lesen(os.path.join(vcsl, pfad)), g):
            txt += f"| {name} | `{pfad}` |\n"
    txt += """
## Aus der Meadowlark Factory Library

https://github.com/BillyDM/meadowlark-factory-library – „All samples and presets found in this repo are licensed
under the Creative Commons Zero (CC0) license.“

| Klang | Datei |
|---|---|
"""
    for w, _, fs in sorted(os.walk(os.path.join(meadow, "Drums - One Shot"))):
        for f in sorted(fs):
            if f.lower().endswith(".wav"):
                name = "kick " + f[:-4].replace("Kickmess ", "Mess ")
                if schreiben(ziel, name, lesen(os.path.join(w, f)), "kick"):
                    txt += f"| {name} | `{os.path.relpath(os.path.join(w, f), meadow)}` |\n"
    with open(os.path.join(ziel, "LIZENZ.md"), "w", encoding="utf-8") as f:
        f.write(txt)


if __name__ == "__main__":
    hier = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], os.path.join(hier, "samples", "frei"))
