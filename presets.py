# -*- coding: utf-8 -*-
"""
Tekk-Maschine – Presets.

  Werk-Presets     fertige Tracks mit solidem Tekk-Klang (von Hand gesetzt, nicht gewürfelt)
  Synth-Klänge     fertige Einstellungen für Bass, Acid, Stabs, Flächen
  Eigenes          Klänge (eine Spur) und Stimmungen (alle 8 Klänge + Effekte + Tempo + Tonart) speichern, laden, löschen
                   – liegt in <daten>/klaenge und <daten>/stimmungen; Gelöschtes wandert in <daten>/papierkorb

Schreibweise der Werk-Presets:  Schlagzeug  "X...x...o..."  (X Akzent · x normal · o leise · . Pause), ein Takt = 16 Zeichen
                                Töne        "0 . 7! 12~ 0_3"  (Halbtöne über dem Grundton · ! Akzent · ~ Slide · _n Länge)
"""
import json
import os
import random
import shutil
import time

import klang
from modell import G_STANDARD, NT, P_STANDARD, leeres_muster, neues_projekt, schritt

SYNTH_KLAENGE = {
    "Hüpf-Bass": dict(wave=1, okt=0, cut=0.4, res=0.3, envmod=0.45, fdecay=0.28, decay=0.4, rel=0.08, sub=0.6, drive=0.35, sc=0.35, vol=0.85),
    "Roll-Bass": dict(wave=0, okt=0, cut=0.36, res=0.25, envmod=0.4, fdecay=0.18, decay=0.22, rel=0.05, sub=0.4, drive=0.25, sc=0.55, vol=0.8),
    "Sub tief": dict(wave=2, okt=0, cut=0.5, envmod=0.1, decay=0.8, rel=0.3, sub=0.5, sc=0.7, drive=0.1, vol=0.85),
    "Zerr-Bass": dict(wave=0, okt=0, cut=0.45, res=0.4, envmod=0.5, fdecay=0.2, decay=0.35, rel=0.06, drive=0.8, sub=0.3, fat=0.4, sc=0.4, vol=0.7),
    "Acid 303": dict(wave=0, okt=1, cut=0.34, res=0.82, envmod=0.6, fdecay=0.3, decay=0.5, rel=0.06, glide=0.25, accent=0.85, drive=0.4, dly=0.3, rev=0.12, sc=0.25, vol=0.55),
    "Acid Rechteck": dict(wave=1, okt=1, cut=0.3, res=0.78, envmod=0.62, fdecay=0.26, decay=0.5, rel=0.06, glide=0.3, accent=0.9, drive=0.45, dly=0.25, sc=0.25, vol=0.5),
    "Kreischer": dict(wave=0, okt=2, cut=0.45, res=0.9, envmod=0.7, fdecay=0.15, decay=0.3, rel=0.05, glide=0.15, accent=1.0, drive=0.7, dly=0.4, rev=0.2, sc=0.2, vol=0.42),
    "Stab Moll": dict(wave=0, okt=2, chord=1, fat=0.75, cut=0.56, res=0.3, envmod=0.35, fdecay=0.25, decay=0.28, rel=0.2, rev=0.45, dly=0.4, sc=0.4, vol=0.5),
    "Stab Moll 7": dict(wave=0, okt=2, chord=3, fat=0.8, cut=0.52, res=0.25, envmod=0.4, fdecay=0.3, decay=0.3, rel=0.25, rev=0.5, dly=0.45, sc=0.4, vol=0.48),
    "Rave-Stab": dict(wave=0, okt=2, chord=5, fat=1.0, cut=0.7, res=0.2, envmod=0.3, fdecay=0.2, decay=0.22, rel=0.12, drive=0.4, rev=0.3, dly=0.2, sc=0.35, vol=0.5),
    "Fläche": dict(wave=0, okt=2, chord=7, fat=0.9, cut=0.5, res=0.15, envmod=0.15, fdecay=0.9, decay=1.0, rel=0.75, rev=0.8, dly=0.4, sc=0.5, vol=0.42),
    "Orgel": dict(wave=1, okt=1, chord=6, cut=0.6, res=0.1, envmod=0.1, decay=1.0, rel=0.1, rev=0.3, sc=0.4, vol=0.45),
    "Psy-Bass": dict(wave=0, okt=0, cut=0.3, res=0.35, envmod=0.5, fdecay=0.12, decay=0.16, rel=0.03, sub=0.2, drive=0.3, sc=0.6, vol=0.85),
    "Dunkel-Lead": dict(wave=1, okt=1, cut=0.38, res=0.7, envmod=0.5, fdecay=0.2, decay=0.3, rel=0.08, glide=0.4, accent=0.8, drive=0.6, fat=0.3, dly=0.45, rev=0.3, sc=0.2, vol=0.42),
    "Zupfer": dict(wave=2, okt=2, cut=0.8, envmod=0.2, fdecay=0.15, decay=0.15, rel=0.25, dly=0.5, rev=0.4, vol=0.6),
    "Glocke": dict(wave=2, okt=3, chord=5, cut=0.9, decay=0.3, rel=0.5, rev=0.6, dly=0.35, vol=0.45),
}

# name, stil, bpm, grundton, skala, swing, g-Extras, 8 Spuren: (name, klang-kennung oder Synth-Klang, p-Extras, [takt1, takt2])
WERK = [
    ("Hüpfburg", "Tekk", 172, 2, "Moll", 0.0, dict(dly_time=3, rev_size=0.6, drive=0.06), [
        ("Kick", "kick/Bounce", dict(vol=1.0, drive=0.12, decay=0.5), ["X...x...x...x...", "X...x...x...x.x."]),
        ("Clap", "snare/Clap", dict(vol=0.7, rev=0.3), ["....X.......X...", "....X.......X..o"]),
        ("Hat", "hat/Zu Hell", dict(vol=0.42, pan=-0.15, sc=0.2, var=0.25), ["xoxoxoxoxoxoxoxo", "xoxoxoxoxoxoxoxx"]),
        ("Offen", "hat/Offen", dict(vol=0.42, pan=0.2, sc=0.3, decay=0.4), ["..x...x...x...x.", "..x...x...x...x."]),
        ("Bass", "Hüpf-Bass", {}, [". . 0! . . . 0 12 . . 0! . . . 0 .", ". . 0! . . . 0 12 . . 3! . . . 3 15"]),
        ("Acid", "Acid 303", dict(vol=0.5), ["0! . . 0 . 3 . 0~ 7! . . 5 . 3 . .", "0! . . 0 . 3 . 0~ 10! . 12~ . 7 . 5 3~"]),
        ("Stab", "Stab Moll", {}, [". . . 0 . . . . . . . 0 . . . .", ". . . 0 . . . . . . . 3 . . 3 ."]),
        ("FX", "fx/Crash", dict(vol=0.45, rev=0.5), ["X...............", "................"]),
    ]),
    ("Sägewerk", "Hardtekk", 186, 4, "Phrygisch", 0.0, dict(dly_time=2, rev_size=0.5, drive=0.18), [
        ("Kick", "kick/Säge", dict(vol=1.0, drive=0.3, decay=0.55), ["X...x...x...x...", "X...x...x..xx..."]),
        ("Snare", "snare/Snare Hart", dict(vol=0.68, rev=0.2), ["..x...X...x...X.", "..x...X...x...Xx"]),
        ("Hat", "hat/Zu", dict(vol=0.45, pan=-0.15, sc=0.25, var=0.3), ["XoxoXoxoXoxoXoxo", "XoxoXoxoXoxoXoxo"]),
        ("Ride", "hat/Ride", dict(vol=0.3, pan=0.2, sc=0.3), ["x...x...x...x...", "x...x...x...x.x."]),
        ("Bass", "Zerr-Bass", {}, [". . 0! . . . 0! . . . 0! . . . 0! .", ". . 0! . . . 0! . . . 1! . . . 1! 13"]),
        ("Acid", "Kreischer", {}, ["0! . . . . . 12~ . . . 0! . . 1 . .", "0! . . . . . 12~ . 13! . 12~ . 8 . 7 ."]),
        ("Stab", "Rave-Stab", {}, ["0 . . 0 . . 0 . . . . . . . . .", "0 . . 0 . . 1 . . . . . . . . ."]),
        ("FX", "fx/Sirene", dict(vol=0.35, rev=0.4, dly=0.4), ["................", "............x..."]),
    ]),
    ("Kellerrave", "Tekk", 165, 9, "Moll", 0.03, dict(dly_time=3, rev_size=0.75, drive=0.08), [
        ("Kick", "kick/Rumpel", dict(vol=1.0, drive=0.15, decay=0.6), ["X...x...x...x...", "X...x...x...x..x"]),
        ("Clap", "snare/Clap Lang", dict(vol=0.66, rev=0.4), ["....X.......X...", "....X..o....X..."]),
        ("Hat", "hat/Shaker", dict(vol=0.5, pan=-0.2, sc=0.2, var=0.3), ["..x...x...x...x.", "..x...x...x..ox."]),
        ("Perc", "perc/Conga", dict(vol=0.5, pan=0.25, rev=0.3, dly=0.2, var=0.2), ["x..x..x...x.x...", "x..x..x...x..x.x"]),
        ("Bass", "Roll-Bass", {}, [". 0 0! 0 . 0 0! 0 . 0 0! 0 . 0 0! 0", ". 0 0! 0 . 0 0! 0 . 3 3! 3 . 3 3! 12"]),
        ("Acid", "Acid Rechteck", dict(vol=0.42), [". . 7 . . 7~ 10 . . . 7 . . 5~ 3 .", ". . 7 . . 7~ 10 . 12! . . 10 . 7 . ."]),
        ("Stab", "Stab Moll 7", {}, ["0 . . 0 . . 0 . . . . . . . . .", "0 . . 0 . . 0 . . . 3 . . 3 . ."]),
        ("FX", "fx/Wumms", dict(vol=0.5, rev=0.5), ["X...............", "................"]),
    ]),
    ("Säurebad", "Acid", 168, 7, "Moll", 0.05, dict(dly_time=3, dly_fb=0.5, rev_size=0.55, drive=0.1), [
        ("Kick", "frei/kick Tek", dict(vol=1.0, drive=0.2), ["X...x...x...x...", "X...x...x...x.x."]),
        ("Clap", "snare/Clap", dict(vol=0.66, rev=0.25), ["....X.......X...", "....X.......X.o."]),
        ("Hat", "hat/Zu", dict(vol=0.45, pan=-0.15, sc=0.2, var=0.2), ["..x...x...x...x.", "..x...x...x...xx"]),
        ("Offen", "hat/Offen Hell", dict(vol=0.36, pan=0.2, sc=0.3, decay=0.35), ["......x.......x.", "......x.......x."]),
        ("Bass", "Hüpf-Bass", dict(wave=0), [". . 0! . . . 0 . . . 0! . . . 0 .", ". . 0! . . . 0 . . . 0! . . 0 12 ."]),
        ("Acid", "Acid 303", dict(vol=0.6, res=0.86), ["0! 0 12~ 0 . 3 0! 7~ 0 . 10! 0 3~ . 0 12", "0! 0 12~ 0 . 3 0! 7~ 12! 10~ 7 . 5~ 3 0! ."]),
        ("Stab", "Stab Moll", dict(vol=0.4), [". . . . . . 0 . . . . . . . 0 .", ". . . . . . 0 . . . . . . . 3 ."]),
        ("FX", "fx/Laser", dict(vol=0.3, rev=0.4, dly=0.5), ["................", "..............x."]),
    ]),
    ("Finsterwald", "Dark Psy", 160, 4, "Phrygisch", 0.0, dict(dly_time=3, dly_fb=0.55, rev_size=0.8, drive=0.1), [
        ("Kick", "frei/kick Psy 5", dict(vol=1.0, drive=0.1), ["X...x...x...x...", "X...x...x...x..."]),
        ("Snare", "frei/snare Psy 1", dict(vol=0.5, rev=0.35, dly=0.2), ["............x...", "............x..o"]),
        ("Hat", "frei/hat Psy 1", dict(vol=0.5, pan=-0.15, sc=0.2, var=0.2), ["..x...x...x...x.", "..x...x...x...xo"]),
        ("Perc", "frei/perc Tribal 2", dict(vol=0.5, pan=0.2, rev=0.3, dly=0.25, var=0.3), ["...x..x...x..x..", "...x..x..x...x.x"]),
        ("Bass", "Psy-Bass", {}, [". 0 0 0 . 0 0 0 . 0 0 0 . 0 0 0", ". 0 0 0 . 0 0 0 . 1 1 1 . 0 0 12"]),
        ("Lead", "Dunkel-Lead", {}, [". . 12 . 13~ . 12 . . . 8 . 7~ . 5 .", ". . 12 . 13~ . 12 . 17! . 16~ . 13 . 12~ 8"]),
        ("Dunkel", "frei/atmo Dröhnen 2", dict(vol=0.4, rev=0.5, sc=0.3), ["X...............", "................"]),
        ("Psy", "frei/psy Alien 3", dict(vol=0.42, rev=0.4, dly=0.5, pan=0.3, var=0.2), ["......x.........", "...x.........x.."]),
    ]),
    ("Zappelwald", "Psytrance", 146, 7, "Phrygisch", 0.0, dict(dly_time=3, dly_fb=0.5, rev_size=0.65, drive=0.06), [
        ("Kick", "frei/kick Psy 2", dict(vol=1.0), ["X...x...x...x...", "X...x...x...x..."]),
        ("Snare", "frei/snare Psy 2", dict(vol=0.5, rev=0.3), ["....x.......x...", "....x.......x..."]),
        ("Hat", "frei/hat Psy 2", dict(vol=0.5, pan=-0.15, sc=0.2, var=0.2), ["..x...x...x...x.", "..x...x...x...x."]),
        ("Perc", "frei/perc FM Tom 2", dict(vol=0.45, pan=0.2, rev=0.25, dly=0.3, var=0.25), ["......x..x......", "......x..x...x.x"]),
        ("Bass", "Psy-Bass", {}, [". 0 0 0 . 0 0 0 . 0 0 0 . 0 0 0", ". 0 0 0 . 0 0 0 . 0 0 0 . 3 3 1"]),
        ("Acid", "Acid 303", dict(vol=0.48, dly=0.4), ["0! 12 0 7 0 12~ 0 8 0! 12 0 7 0 13~ 12 0", "0! 12 0 7 0 12~ 0 8 15! 13 12~ 8 7 5~ 3 1"]),
        ("Stab", "Stab Moll", dict(vol=0.36), [". . . . . . 0 . . . . . . . . .", ". . . . . . 0 . . . . . . . 1 ."]),
        ("Psy", "frei/psy Zap 4", dict(vol=0.4, rev=0.35, dly=0.5, pan=-0.3, var=0.2), ["...........x....", "...x...........x"]),
    ]),
    ("Nebeltanz", "Ambient-Techno", 120, 2, "Moll", 0.08, dict(dly_time=3, dly_fb=0.55, rev_size=0.95, rev_damp=0.3), [
        ("Kick", "kick/Weich", dict(vol=0.95), ["X...x...x...x...", "X...x...x...x..."]),
        ("Rim", "snare/Rim", dict(vol=0.5, rev=0.5, dly=0.35), ["....x.......x...", "....x..o....x.o."]),
        ("Shaker", "hat/Shaker", dict(vol=0.4, pan=-0.2, sc=0.3, var=0.35), ["..x...x...x...x.", "..xo..x...xo..x."]),
        ("Handpan", "perc/Handpan", dict(vol=0.55, pan=0.15, rev=0.6, dly=0.4), ["0 . . 7 . . 3 . . . 10 . . 7 . .", "0 . . 7 . . 3 . . 12 . . 10 . 7 ."]),
        ("Bass", "Sub tief", {}, ["0_6 . . . . . 0~_2 . 0_6 . . . . . . .", "0_6 . . . . . 0~_2 . -2_6 . . . . . 3_2 ."]),
        ("Zupfer", "Zupfer", dict(vol=0.45), [". . 12 . . . 7 . . 10 . . . . 7 .", ". . 12 . . . 7 . . 15 . . 14 . 10 ."]),
        ("Fläche", "Fläche", {}, ["0_14 . . . . . . . . . . . . . . .", "-2_14 . . . . . . . . . . . . . . ."]),
        ("FX", "frei/fx Swoosh Lang", dict(vol=0.3, rev=0.7), ["x...............", "................"]),
    ]),
]
WERK_NAMEN = [w[0] for w in WERK]
# welche Spuren in welchem der vier Muster spielen (Intro · Haupt · Voll · Break)
PLAN = [[2, 3, 4, 6], [0, 1, 2, 3, 4, 6, 7], [0, 1, 2, 3, 4, 5, 6, 7], [1, 3, 5, 6, 7]]


def _zeile(text, synth_noten):
    """Ein Takt in Schreibweise → {pos: schritt}"""
    s = {}
    if " " not in text.strip():
        for i, c in enumerate(text):
            if c != ".":
                s[i] = schritt(vel={"X": 120, "x": 100, "o": 58}.get(c, 100))
        return s
    for i, tok in enumerate(text.split()):
        if tok == ".":
            continue
        laenge = 1
        if "_" in tok:
            tok, l_ = tok.split("_")
            laenge = int(l_)
        s[i] = schritt(vel=120 if "!" in tok else 96, note=int(tok.replace("!", "").replace("~", "")), laenge=laenge, slide=1 if "~" in tok else 0)
    return s


def einpassen(spur, kennung, grundton, rolle=None):
    """Ein Sample passend machen: Pegel nach seiner Rolle, und – wenn es einen klaren Ton hat – auf den Grundton gestimmt."""
    gruppe = kennung[5:].split(" ")[0] if kennung.startswith("frei/") else kennung.split("/")[0]
    geaendert = []
    if rolle:
        spur["p"]["vol"] = klang.pegel(kennung, rolle)
    tonal = gruppe in ("bass", "ton", "atmo", "taste", "saite", "streich", "blas") or kennung == "perc/Handpan"
    st = klang.stimmung(kennung, grundton, (0,)) if tonal else (klang.stimmung(kennung, grundton, (0, 7), weit=3.0, sicher=0.6) if gruppe == "kick" else None)
    if st is not None:
        spur["p"].update(tune=st, keyref=int(grundton) % 12, folgt=1 if tonal else 2)
        geaendert.append("tune")
    elif tonal or gruppe == "kick":
        spur["p"].update(tune=0, folgt=0)
    return st


def klang_setzen(spur, kennung, extra=None, grundton=None, rolle=None):
    """Einen Werk-Klang (Sample-Kennung oder Synth-Klang) in eine Spur schreiben; MIDI-Kanal bleibt."""
    kanal, folgt, ref = spur["p"].get("midich", 0), spur["p"].get("folgt", 0), spur["p"].get("keyref", 0)
    spur["p"] = dict(P_STANDARD)
    spur["p"].update(folgt=folgt, keyref=ref)
    spur["eigen"] = ""
    if kennung in SYNTH_KLAENGE:
        spur["p"].update(typ=1)
        spur["p"].update(SYNTH_KLAENGE[kennung])
    else:
        spur["p"]["typ"] = 0
        spur["p"]["sample"], spur["eigen"] = klang.platz(kennung)
    spur["p"].update(extra or {})
    if kennung not in SYNTH_KLAENGE and grundton is not None:
        einpassen(spur, kennung, grundton, rolle)
    spur["p"]["midich"] = kanal


def werk(name):
    """Werk-Preset als Projekt"""
    w = next(x for x in WERK if x[0] == name)
    _, stil, bpm, grundton, skala, swing, g, spuren = w
    p = neues_projekt()
    p.update(name=name, stil=stil, saat=0, grundton=grundton, skala=skala, folge=[0, 0, 0, 0, 0, 0, 3, 3])
    p["g"] = dict(G_STANDARD)
    p["g"].update(bpm=bpm, swing=swing)
    p["g"].update(g)
    zeilen = []
    for i, (sname, kennung, extra, takte) in enumerate(spuren):
        p["spuren"][i]["name"] = sname
        gruppe = kennung[5:].split(" ")[0] if kennung.startswith("frei/") else kennung.split("/")[0]
        rolle = {1: "snare", 2: "hat"}.get(i) or ({"hat": "offen", "perc": "perc"}.get(gruppe) if i == 3 else None)
        klang_setzen(p["spuren"][i], kennung, extra, grundton, rolle)
        s = {}
        for t, text in enumerate(takte):
            for pos, st in _zeile(text, True).items():
                s[t * 16 + pos] = st
        zeilen.append(s)
    for nr, dabei in enumerate(PLAN):
        m = leeres_muster(32)
        for t in dabei:
            quelle = zeilen[t]
            if nr == 3 and t == 1:                      # im Break nur die halbe Snare
                quelle = {k: v for k, v in quelle.items() if k % 8 == 4}
            if nr == 1 and t == 0:                      # im Haupt-Muster die Kick ohne Schlenker am Ende
                quelle = {k: v for k, v in quelle.items() if k % 4 == 0}
            for pos, st in quelle.items():
                m["spuren"][t][pos] = list(st)
        p["muster"][nr] = m
    # Reihe B: vier Variationen von Haupt und Voll (fest gewürfelt, damit das Preset immer gleich ist)
    import generator
    for nr, (quelle, staerke) in enumerate([(1, 1), (1, 2), (2, 1), (2, 3)]):
        p["muster"][4 + nr] = generator.variation(p, quelle, staerke, saat=f"{name}/{nr}")
    p["titel"] = ["Intro", "Haupt", "Voll", "Break", "Haupt 2", "Haupt 3", "Voll 2", "Voll 3"]
    p["muster"][0]["auto"] = {"g:filter": {str(i): round(0.22 + 0.28 * i / 31, 3) for i in range(32)}}
    p["kette"] = [0, 1, 4, 2, 6, 3, 2, 7, 5]
    p["kette_n"] = [2, 2, 2, 2, 2, 1, 2, 2, 2]
    for i in range(NT):                                # Synth-Spuren folgen einer Akkordfolge, sobald man eine einstellt
        if p["spuren"][i]["p"]["typ"] >= 0.5:
            p["spuren"][i]["p"]["folgt"] = 1
    p["akt"] = 1
    return p


# ---------------------------------------------------------------------------------------------------------
# Eigenes: Klänge und Stimmungen
# ---------------------------------------------------------------------------------------------------------
ARTEN = {"klang": "klaenge", "stimmung": "stimmungen"}
_ADJ = ["Rostige", "Wilde", "Dunkle", "Goldene", "Schräge", "Fette", "Heiße", "Tanzende", "Glühende", "Wackelnde", "Tiefe", "Freche"]
_NOMEN = ["Säge", "Wumme", "Glut", "Hummel", "Lawine", "Nacht", "Walze", "Welle", "Kralle", "Trommel", "Höhle", "Sirene"]


def _ordner(daten, art):
    return os.path.join(daten, ARTEN[art])


def liste(daten, art):
    """[(name, pfad)] – neueste zuerst"""
    o = _ordner(daten, art)
    try:
        dateien = [f for f in os.listdir(o) if f.endswith(".json")]
    except OSError:
        return []
    dateien.sort(key=lambda f: -os.path.getmtime(os.path.join(o, f)))
    return [(f[:-5], os.path.join(o, f)) for f in dateien]


def neuer_name(daten, art, vorsilbe=""):
    """Ein Name ohne Tastatur: „Rostige Säge“ – eindeutig im Ordner."""
    da = {n for n, _ in liste(daten, art)}
    r = random.Random()
    for _ in range(200):
        n = (vorsilbe + " · " if vorsilbe else "") + f"{r.choice(_ADJ)} {r.choice(_NOMEN)}"
        if n not in da:
            return n
    return f"{vorsilbe} {int(time.time())}".strip()


def speichern(daten, art, inhalt, vorsilbe=""):
    o = _ordner(daten, art)
    os.makedirs(o, exist_ok=True)
    name = neuer_name(daten, art, vorsilbe)
    inhalt = dict(inhalt, name=name)
    with open(os.path.join(o, name + ".json.neu"), "w", encoding="utf-8") as f:
        json.dump(inhalt, f, ensure_ascii=False, indent=1)
    os.replace(os.path.join(o, name + ".json.neu"), os.path.join(o, name + ".json"))
    return name


def lesen(pfad):
    with open(pfad, encoding="utf-8") as f:
        return json.load(f)


def loeschen(daten, pfad):
    """Nicht wirklich weg: in den Papierkorb (falls man sich vertippt hat)."""
    korb = os.path.join(daten, "papierkorb")
    os.makedirs(korb, exist_ok=True)
    shutil.move(pfad, os.path.join(korb, f"{int(time.time())} {os.path.basename(pfad)}"))


def klang_von(spur):
    return {"spurname": spur["name"], "eigen": spur.get("eigen", ""), "p": {k: v for k, v in spur["p"].items() if k not in ("mute", "midich", "folgt", "keyref")}}


def klang_auf(spur, inhalt):
    kanal, stumm, folgt, ref = spur["p"].get("midich", 0), spur["p"].get("mute", 0), spur["p"].get("folgt", 0), spur["p"].get("keyref", 0)
    spur["p"] = dict(P_STANDARD)
    spur["p"].update({k: v for k, v in (inhalt.get("p") or {}).items() if k in P_STANDARD})
    spur["p"].update(midich=kanal, mute=stumm, folgt=folgt, keyref=ref)
    spur["eigen"] = str(inhalt.get("eigen", ""))


def stimmung_von(projekt):
    return {"spuren": [dict(klang_von(sp), name=sp["name"]) for sp in projekt["spuren"]],
            "g": {k: v for k, v in projekt["g"].items() if k not in ("in_gain", "in_dly", "in_rev", "in_tune")},
            "grundton": projekt["grundton"], "skala": projekt["skala"], "stil": projekt.get("stil", "Tekk")}


def stimmung_auf(projekt, inhalt, mit_tempo=True):
    """Alle 8 Klänge und die Effekte übernehmen – die Muster bleiben."""
    for i, sp in enumerate((inhalt.get("spuren") or [])[:NT]):
        klang_auf(projekt["spuren"][i], sp)
        projekt["spuren"][i]["name"] = str(sp.get("name", projekt["spuren"][i]["name"]))[:12]
    for k, v in (inhalt.get("g") or {}).items():
        if k in G_STANDARD and (mit_tempo or k not in ("bpm", "swing")):
            projekt["g"][k] = v


def werk_stimmung(name):
    return stimmung_von(werk(name))
