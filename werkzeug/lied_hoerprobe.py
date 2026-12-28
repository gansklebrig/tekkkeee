#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Hörproben eines ganzen Lieds (ab 1.14): würfelt je Stil einen Track und rechnet ihn am echten Klang-Kern durch – mit Lied-Kette,
Regie (Fills, Übergänge zwischen den Teilen, Entwicklung) und Mastering „Auftritt“. Die Kette wird dabei so gestaucht, dass in
die gewünschte Länge möglichst alle Teile der Form passen (jeder Teil kürzer, die Reihenfolge bleibt).

  python3 werkzeug/lied_hoerprobe.py [Ordner] [Sekunden] [Stil,Stil,…] [--saat N] [--ganz] [--fills oft] [--uebergaenge viel]

Ohne Soundkarte, ohne Zynthian. Schreibt je Stil eine MP3 (128 kbit/s, braucht ffmpeg) bzw. WAV und eine Zeile, was wann kam.
Die Klasse Lauf benutzt auch der Test (tests/lied_test.py)."""
import os
import subprocess
import sys
import tempfile
import time
import wave

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-lied-")
os.environ.setdefault("TM_DATEN", TMP)
os.environ.setdefault("TM_TON_SHM", os.path.join(TMP, "zustand"))
os.environ.setdefault("TM_UI_SOCK", os.path.join(TMP, "ui"))
os.environ.setdefault("TM_TON_SOCK", os.path.join(TMP, "ton"))

import numpy as np  # noqa: E402

import generator  # noqa: E402
import klang  # noqa: E402
import maschine  # noqa: E402
import mastering  # noqa: E402
import modell as M  # noqa: E402
import regie  # noqa: E402

RATE, BLOCK = 48000, 256
VORRAT = {}


def maschine_neu():
    m = maschine.Maschine()
    m.rate, m.block = RATE, BLOCK
    m.kern = maschine.Kern(RATE)
    m.kern.je_block = 1 << 30
    if not VORRAT:
        klang.werk_bauen(maschine.DATEN, RATE)
        for i in range(len(klang.NAMEN)):
            VORRAT[i] = klang.wav_lesen(klang.pfad(maschine.DATEN, i), RATE)
        for name in klang.frei_liste():
            VORRAT[klang.frei_slot(name)] = klang.wav_lesen(klang.frei_pfad(name), RATE)
    for s, d in VORRAT.items():
        m.kern.sample_setzen(s, d)
    return m


def stauchen(p, sekunden):
    """Die Kette so kürzen, dass rund „sekunden“ Musik alle Teile zeigen (jeder Teil kürzer, Aufbauten bleiben ein Durchlauf)."""
    takte_ziel = sekunden * p["g"]["bpm"] / 240.0
    gesamt = sum(n * regie.takte_je_durchlauf(p, m) for m, n in zip(p["kette"], p["kette_n"]))
    f = min(1.0, takte_ziel / max(1.0, gesamt))
    p["kette_n"] = [1 if m in (9, 12) else max(1, int(round(n * f))) for m, n in zip(p["kette"], p["kette_n"])]
    if p.get("verlauf"):                                   # (ab 1.105) der Melodie-Verlauf gehört zur Kette: für die gestauchte neu schreiben
        p["kette_teil_zu"] = list(p["kette"])
        generator._teile_takte_neu(p)
        generator.verlauf_setzen(p)
        generator.extra_setzen(p)
    return p


class Lauf:
    """Kern + Kette wie in der Oberfläche (im letzten halben Takt das nächste Muster vormerken) + Regie."""

    def __init__(self, p, einst=None, mastering_an=True, m=None):
        self.p = p
        self.e = dict(regie.STANDARD, **(einst or {}))
        self.m = m or maschine_neu()
        if m is not None:                                  # (dieselbe Maschine wieder: anhalten, Regie und Muster frisch)
            self.m.befehl({"c": "play", "an": 0})
            self.m.befehl({"c": "regie_aus"})
            for nr in range(M.NPAT):
                self.m.befehl({"c": "auto_leer", "m": nr})
        self.befehle = []
        for b in M.befehle(p):
            self.m.befehl(b)
        if mastering_an:
            self.m.befehl({"c": "master", "w": mastering.werte({"master_laut": "auftritt"}, p.get("stil"))})
        self.regie = regie.Regie(self._senden, saat=7)
        self.pos, self.rest = 0, (p["kette_n"] or [1])[0]
        self.scharf, self.vor = True, None
        self.m.befehl({"c": "muster", "m": p["kette"][0]})
        self.m.befehl({"c": "play", "an": 1})
        self.block = 0
        self.zeit = []
        self.ereignisse = []                   # (Sekunde, Text)
        self.versatz_dazu = {}                 # Versätze von außen (siehe regie.Regie.tick) – „Tekk hört zu“ setzt sie je Block

    def _senden(self, **b):
        self.befehle.append((self.block, b))
        self.m.befehl(b)

    def anzeige(self):
        v = self.vor
        if v and (self.pos, self.rest) == v[2:]:
            return v[0], v[1]
        return self.pos, self.rest

    def schritt(self, a, b_):
        k = self.m.kern
        while k.q:
            f, args = k.q.popleft()
            f(*args)
        t0 = time.perf_counter()
        k.lib.tm_process(BLOCK, None, None, a.ctypes.data, b_.ctypes.data, __import__("ctypes").addressof(k.mi), 0,
                         __import__("ctypes").addressof(k.mo), __import__("ctypes").addressof(k.nmo), 256)
        self.zeit.append(time.perf_counter() - t0)
        z = k.zustand()
        self.m._auto(z)
        p = self.p
        kette, kn = p["kette"], p["kette_n"]
        mm = int(z[2])
        ln = p["muster"][mm]["len"]
        if z[1] < ln - 8:
            self.scharf, self.vor = True, None
        elif self.scharf and mm == kette[self.pos % len(kette)]:
            self.scharf = False
            vor = (self.pos, self.rest)
            self.rest -= 1
            if self.rest <= 0:
                self.pos = (self.pos + 1) % len(kette)
                self.rest = kn[self.pos]
                nxt = kette[self.pos]
                if nxt != mm:
                    self.m.befehl({"c": "muster", "m": nxt})
            self.vor = vor + (self.pos, self.rest)
        text_vorher = self.regie.text
        self.regie.tick(p, self.e, z, lied=self.anzeige(), jetzt=self.block * BLOCK / RATE, versatz_dazu=self.versatz_dazu)
        if self.regie.text and self.regie.text.split(" – ")[0] != text_vorher.split(" – ")[0]:
            self.ereignisse.append((round(self.block * BLOCK / RATE, 1), self.regie.text))
        self.block += 1
        return z

    def rechnen(self, sek):
        n = int(sek * RATE / BLOCK)
        aus = np.zeros((n * BLOCK, 2), np.float32)
        a, b_ = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)
        for i in range(n):
            self.schritt(a, b_)
            aus[i * BLOCK:(i + 1) * BLOCK, 0] = a
            aus[i * BLOCK:(i + 1) * BLOCK, 1] = b_
        return aus


def wav_schreiben(pfad, x):
    y = np.clip(x, -1, 1)
    with wave.open(pfad, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((y * 32767).astype("<i2").tobytes())


def main():
    args, a_ = [], sys.argv[1:]
    while a_:
        x = a_.pop(0)
        if x.startswith("--"):
            if x not in ("--ganz",) and a_:
                a_.pop(0)                                  # (der Wert der Option)
            continue
        args.append(x)
    ordner = args[0] if args else "/home/claude/lied-hoerproben"
    sek = float(args[1]) if len(args) > 1 else 90.0
    stile = args[2].split(",") if len(args) > 2 else ["Dub", "Psytrance", "Ambient-Techno", "Downtempo", "Techno", "Synthwave", "Dubstep", "Psycore"]
    # Die Dateinamen schreibt dieses Werkzeug klein und mit Bindestrich („dark-psy.mp3"). Genau so gibt man die Stile auch
    # wieder herein – also müssen diese Schreibweisen hier aufgelöst werden. Bis 1.96 nahm `generator.erzeugen` für jeden
    # unbekannten Namen still „Tekk": Aus „tekk,dark-psy,psycore" wurden drei Tekk-Würfe mit demselben Wurf, und man hörte es
    # erst, wenn man genau hinsah. Ein unbekannter Name bricht jetzt ab.
    aufgeloest = []
    for s_ in stile:
        t_ = generator.stil_finden(s_)
        if t_ is None:
            sys.exit(f"Unbekannter Stil: „{s_}“ – bekannt sind: " + ", ".join(generator.STIL_NAMEN))
        aufgeloest.append(t_)
    stile = aufgeloest
    saat = int(sys.argv[sys.argv.index("--saat") + 1]) if "--saat" in sys.argv else 21
    os.makedirs(ordner, exist_ok=True)
    m = maschine_neu()                                     # eine Maschine für alle (jede neue lädt alle Klänge noch einmal)
    for stil in stile:
        p = generator.erzeugen(stil, saat=saat)
        if "--ganz" not in sys.argv:
            stauchen(p, sek)
        einst = {k: sys.argv[sys.argv.index("--" + k) + 1] for k in ("fills", "fill_groesse", "uebergaenge", "entwicklung") if "--" + k in sys.argv}
        lauf = Lauf(p, einst, m=m)
        x = lauf.rechnen(sek)
        n_aus = int(2.5 * RATE)
        x[-n_aus:] *= np.linspace(1, 0, n_aus)[:, None]
        name = stil.replace(" ", "-").replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").lower()
        wav = os.path.join(ordner, name + ".wav")
        wav_schreiben(wav, x)
        mp3 = os.path.join(ordner, name + ".mp3")
        try:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-b:a", "128k", mp3], check=True)
            os.remove(wav)
            datei = mp3
        except (OSError, subprocess.CalledProcessError):
            datei = wav
        last = max(lauf.zeit) / (BLOCK / RATE) if lauf.zeit else 0
        spitze = 20 * np.log10(max(1e-9, float(np.max(np.abs(x)))))
        fills = [v for v in lauf.regie.verlauf if v[1] == "fill"]
        ueb = [v for v in lauf.regie.verlauf if v[1] == "übergang"]
        print(f"{stil}: {datei} · Form „{p['form']}“ · {len(fills)} Fills, {len(ueb)} Übergangs-Bausteine · Spitze {spitze:.1f} dBFS · "
              f"Kern höchstens {last * 100:.0f} % eines Blocks")
        print("   Teile: " + " · ".join(f"{t}s {txt}" for t, txt in lauf.ereignisse))
        print("   Fills: " + ", ".join(regie.FILL_NAMEN.get(n, n) for _, _, n in fills))
        print("   Übergänge: " + ", ".join(regie.KLANG_NAMEN.get(n, n) for _, _, n in ueb))


if __name__ == "__main__":
    main()
