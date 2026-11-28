#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Baut samples/frei aus den Samples von Sonic Pi (alle CC0 / gemeinfrei, siehe samples/frei/LIZENZ.md).

  git clone --depth 1 --filter=blob:none --sparse https://github.com/sonic-pi-net/sonic-pi.git && cd sonic-pi && git sparse-checkout set etc/samples
  python3 werkzeug/frei_bauen.py <sonic-pi>/etc/samples

Jeder Klang wird mono, 44,1 kHz, 16 Bit; Stille vorn weg, auf eine sinnvolle Länge gekürzt, ausgeblendet, ausgesteuert.
Braucht ffmpeg (nur hier beim Bauen – auf dem Zynthian nicht)."""
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import klang  # noqa: E402

RATE = 44100
MAX = {"kick": 1.2, "snare": 1.2, "hat": 1.5, "perc": 1.6, "bass": 2.5, "ton": 3.0, "fx": 4.0}
WEG = {"misc_burp", "vinyl_hiss", "tbd_fxbed_loop", "drum_roll"}
NAMEN = {"bd": "kick", "sn": "snare", "hat": "hat", "ride": "hat", "tabla": "perc", "bass": "bass", "ambi": "fx", "misc": "fx",
         "vinyl": "fx", "mehackit": "fx", "guit": "ton"}
EINZELN = {"drum_bass_hard": "kick", "drum_bass_soft": "kick", "drum_heavy_kick": "kick", "elec_soft_kick": "kick",
           "elec_hollow_kick": "kick", "drum_snare_hard": "snare", "drum_snare_soft": "snare", "elec_snare": "snare",
           "elec_lo_snare": "snare", "elec_hi_snare": "snare", "elec_mid_snare": "snare", "elec_filt_snare": "snare",
           "perc_snap": "snare", "perc_snap2": "snare", "drum_cymbal_closed": "hat", "drum_cymbal_pedal": "hat",
           "drum_cymbal_open": "hat", "drum_cymbal_hard": "hat", "drum_cymbal_soft": "hat", "drum_splash_hard": "hat",
           "drum_splash_soft": "hat", "elec_cymbal": "hat", "elec_tick": "hat", "tbd_perc_hat": "hat",
           "elec_bell": "ton", "elec_chime": "ton", "elec_ping": "ton", "elec_twang": "ton", "elec_beep": "ton",
           "elec_triangle": "ton", "perc_bell": "ton", "perc_bell2": "ton", "ambi_piano": "ton", "ambi_choir": "ton",
           "ambi_glass_hum": "ton", "tbd_highkey_c4": "ton", "tbd_pad_1": "ton", "tbd_pad_2": "ton", "tbd_pad_3": "ton",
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


def main(quelle, ziel):
    os.makedirs(ziel, exist_ok=True)
    for f in os.listdir(ziel):
        if f.endswith(".wav"):
            os.remove(os.path.join(ziel, f))
    zeilen = []
    for datei in sorted(os.listdir(quelle)):
        stamm, endung = os.path.splitext(datei)
        if endung != ".flac" or stamm.startswith(("loop_", "arovane_")) or stamm in WEG:
            continue
        roh = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(quelle, datei), "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"],
                             capture_output=True, check=True).stdout
        x = np.frombuffer(roh, dtype="<i2").astype(np.float64) / 32768
        spitze = np.abs(x).max()
        if spitze < 0.01:
            continue
        an = np.nonzero(np.abs(x) > spitze * 0.02)[0]
        x = x[max(0, an[0] - 20):]
        g = gruppe(stamm)
        n = int(MAX[g] * RATE)
        if len(x) > n:
            x = x[:n]
        aus = min(len(x), int(0.04 * RATE))
        x[-aus:] *= np.linspace(1, 0, aus)
        name = f"{g} {titel(stamm, g)}"
        if os.path.exists(os.path.join(ziel, name + ".wav")):
            raise SystemExit(f"Name doppelt: {name} ({stamm})")
        klang.wav_schreiben(os.path.join(ziel, name + ".wav"), x, RATE)
        zeilen.append((name, stamm))
    return zeilen


if __name__ == "__main__":
    hier = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for name, stamm in main(sys.argv[1], os.path.join(hier, "samples", "frei")):
        print(f"{name}\t{stamm}")
