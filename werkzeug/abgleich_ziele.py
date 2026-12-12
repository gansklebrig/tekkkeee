#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Zielkorridore je Genre für den Mess-Abgleich (werkzeug/abgleich.py) – was ein fertig produzierter Track des Stils misst.

Die Korridore kommen aus der Ästhetik des Stils (GENRES.md, je Stil „Mischung · Raum · Breite · Timing“), nicht aus dem, was der
Würfel zufällig liefert: Psytrance straffer Sub und Präsenz · Dub tiefer warmer Bass, gedämpfte Höhen, viel Raum · Ambient breit
und dynamisch · Tekk und Hardtekk laut und dicht · Downtempo warm mit der Melodie vorn. Ein Track außerhalb eines Korridors ist
ein „Ausreißer“ – dann wird die Würfel-Regel gesucht, die ihn erzeugt hat (schliff.py), nicht der Summen-EQ verbogen.

Bänder sind Anteile an der Summe in dB (sub 20–60 Hz · bass 60–200 · mulm 200–400 · mitten 400–2000 · praesenz 2–5 k ·
hoehen 5–10 k · luft 10–20 k · schaerfe 6–10 k · tief = alles unter 200 Hz zusammen – ob der Grundton von Kick und Bass
gerade unter oder über 60 Hz liegt, hängt an der Tonart, nicht an der Mischung; darum zählt für die meisten Stile „tief“, nur
die Psy-Familie hat zusätzlich ein eigenes Maß für den Sub); a_… der Anteil einer Spur an der Mischung; korr die Stereo-Korrelation.
"""
import numpy as np

# für alle Stile: Lautheit „Auftritt“ −12 LUFS (±1), nie über −1 dBTP, kein Gleichanteil, nichts an der Vollaussteuerung,
# Bass mono (Seite unter 120 Hz mindestens 25 dB unter der Mitte), mono-fest (Korrelation im Mittel ≥ 0,35, auch die
# schwächsten Stellen nicht im Minus), die Kick nie mehr als drei Viertel der Mischung, kein Zischeln
ALLE = {"lufs": (-13.0, -11.0), "tp": (None, -1.0), "dc": (None, 0.003), "clip": (None, 0), "breite_tief": (None, -25.0),
        "korr": (0.35, None), "korr_min": (-0.05, None), "a_kick": (-12.0, -1.3), "schaerfe": (None, -16.0), "crest": (8.5, 14.0),
        "sub": (-20.0, -1.0), "bass": (-10.5, -1.0), "mulm": (-18.0, -5.5), "mitten": (-16.0, -3.0)}

# je Stil: (von, bis) – None = offen. Kommentar: warum.
STIL = {
    # laut und dicht: wenig Dynamik, die Kick trägt, Bass und Lead dicht dahinter, klare Hats
    "Tekk":           dict(tief=(-3.0, -0.6), praesenz=(-22.0, -14.5), hoehen=(-26.5, -18.0), luft=(-30.5, -21.0), dyn=(1.5, 6.5), a_lead=(-13.0, None)),
    "Hardtekk":       dict(tief=(-3.0, -0.6), praesenz=(-21.5, -14.5), hoehen=(-26.0, -17.5), luft=(-29.0, -20.0), dyn=(1.5, 6.5), a_lead=(-13.5, None)),
    # dunkel und hypnotisch: voller Bass, zurückgenommene Höhen
    "Techno":         dict(tief=(-3.0, -0.5), praesenz=(-25.0, -15.0), hoehen=(-28.5, -19.5), luft=(-32.0, -22.5), dyn=(1.5, 6.5), a_lead=(-17.0, None)),
    # die 303 vorn in den Mitten
    "Acid":           dict(tief=(-3.0, -0.5), praesenz=(-23.0, -12.5), hoehen=(-27.0, -16.5), luft=(-31.0, -20.0), dyn=(1.5, 6.0), a_lead=(-12.5, None)),
    "Psy-Bounce":     dict(tief=(-3.5, -0.7), praesenz=(-21.0, -14.0), hoehen=(-26.0, -18.0), luft=(-30.5, -21.5), dyn=(2.0, 7.5), a_lead=(-12.5, None)),
    # breit und dynamisch: Flächen und Raum tragen, weiche Kick, kaum Höhen-Schärfe
    "Ambient-Techno": dict(tief=(-4.5, -1.0), praesenz=(-27.0, -17.0), hoehen=(-34.0, -22.0), luft=(-36.0, -25.0), dyn=(1.5, 7.0), korr=(0.35, 0.92), a_lead=(-21.0, None)),
    # straffer Sub (nicht mehr als ein Drittel der Energie), Präsenz für Lead und Hats, Bewegung zwischen den Teilen
    "Psytrance":      dict(tief=(-4.5, -0.9), sub=(-12.0, -4.0), mulm=(-15.0, -8.0), praesenz=(-21.5, -13.0), hoehen=(-25.5, -18.5), luft=(-29.0, -22.0), dyn=(3.5, 9.0), a_lead=(-13.0, None)),
    "Dark Psy":       dict(tief=(-4.5, -0.9), sub=(-12.5, -3.5), praesenz=(-22.5, -15.0), hoehen=(-27.5, -18.5), luft=(-30.5, -22.0), dyn=(2.5, 9.0), a_lead=(-14.0, None)),
    "Hi-Tech":        dict(tief=(-4.5, -1.2), sub=(-13.5, -4.5), praesenz=(-18.5, -11.0), hoehen=(-23.5, -16.0), luft=(-26.5, -19.5), dyn=(2.5, 9.0), a_lead=(-12.5, None)),
    "Psycore":        dict(tief=(-4.0, -0.45), sub=(-14.0, -2.5), praesenz=(-23.0, -14.0), hoehen=(-27.0, -18.5), luft=(-31.0, -21.5), dyn=(2.5, 8.0), a_lead=(-16.0, None)),
    # warm: tiefer Bass, die Melodie deutlich da, weiche Höhen
    "Downtempo":      dict(tief=(-3.5, -0.45), praesenz=(-24.5, -15.5), hoehen=(-31.0, -20.0), luft=(-37.0, -24.5), dyn=(1.0, 6.0), a_lead=(-20.0, None), a_kick=(-13.0, -2.0)),
    # tiefer, warmer Bass, gedämpfte Höhen, viel Raum
    "Dub":            dict(tief=(-4.5, -0.45), praesenz=(-27.0, -14.0), hoehen=(-36.0, -17.0), luft=(-41.0, -24.0), dyn=(0.8, 6.5), a_lead=(-21.0, None), a_kick=(-16.0, -1.3)),
    # tief und dunkel, die Akkorde im großen Raum
    "Dub-Techno":     dict(tief=(-3.0, -0.4), praesenz=(-28.5, -16.0), hoehen=(-33.5, -20.0), luft=(-36.0, -24.0), dyn=(1.0, 5.5), a_lead=(-23.0, None), a_rest=(-21.0, None)),
    # hell und breit, große Gate-Snare, singender Lead
    "Synthwave":      dict(tief=(-4.5, -1.2), mulm=(-11.0, -5.0), praesenz=(-21.0, -14.0), hoehen=(-25.5, -17.0), luft=(-27.5, -20.0), dyn=(1.5, 6.0), a_lead=(-19.0, None)),
    "Darkwave":       dict(tief=(-4.5, -1.2), mulm=(-10.5, -4.5), praesenz=(-25.0, -13.5), hoehen=(-29.5, -19.0), luft=(-31.0, -22.5), dyn=(1.5, 6.0), a_lead=(-16.0, None)),
    # Snare knallt, runder Bass, drei sehr verschiedene Spielarten (Boom Bap, Lo-Fi, Trap) – darum weit
    "Hip-Hop":        dict(tief=(-5.0, -0.4), praesenz=(-28.0, -11.0), hoehen=(-33.0, -14.0), luft=(-39.5, -22.0), dyn=(1.5, 8.5), a_lead=(-21.0, None), a_kick=(-15.0, -1.3)),
    # Wobble-Bass vorn, riesige Snare, halbes Tempo: viel Bewegung
    "Dubstep":        dict(tief=(-3.5, -0.6), praesenz=(-21.5, -15.5), hoehen=(-31.0, -20.5), luft=(-38.0, -24.5), dyn=(2.0, 9.0), a_lead=(-24.0, None), a_kick=(-13.5, -2.0)),
    "Glitch-Hop":     dict(tief=(-3.5, -0.7), praesenz=(-21.0, -9.5), hoehen=(-24.0, -13.5), luft=(-32.5, -19.5), dyn=(2.0, 8.5), a_lead=(-18.0, None), a_kick=(-11.0, -2.0)),
}
# was im Test der CI geprüft wird (wenige Saaten je Stil): das, was ein einzelner kaputter Wurf sofort zeigt
PFLICHT = ("lufs", "tp", "dc", "clip", "breite_tief", "korr", "korr_min", "crest", "a_kick", "tief", "sub", "praesenz", "hoehen", "schaerfe", "mulm", "mitten", "a_lead")


def korridor(stil):
    k = dict(ALLE)
    k.update(STIL.get(stil) or {})
    return k


def pruefen(werte, stil=None, nur=None, luft=0.0):
    """→ Liste der Verstöße [(Messgröße, Wert, von, bis)] eines Tracks. luft: so viel Spielraum je Seite (dB) zusätzlich."""
    stil = stil or werte.get("stil")
    raus = []
    for name, (lo, hi) in korridor(stil).items():
        if nur is not None and name not in nur:
            continue
        v = werte.get(name)
        if v is None and name == "tief" and werte.get("sub") is not None and werte.get("bass") is not None:
            v = float(10 * np.log10(10 ** (werte["sub"] / 10) + 10 ** (werte["bass"] / 10)))
        if v is None:
            continue
        sp = luft * (0.02 if name in ("korr", "korr_min") else 0.0 if name in ("clip", "dc") else 1.0)
        if (lo is not None and v < lo - sp) or (hi is not None and v > hi + sp):
            raus.append((name, v, lo, hi))
    return raus


def ausreisser(alle, luft=0.0):
    """→ {stil: [(saat, [Verstöße])]}"""
    raus = {}
    for z in alle:
        v = pruefen(z, luft=luft)
        raus.setdefault(z["stil"], [])
        if v:
            raus[z["stil"]].append((z.get("saat"), v))
    return raus


def mittel(zeilen, key):
    v = [z[key] for z in zeilen if z.get(key) is not None]
    return float(np.mean(v)) if v else float("nan")


SPALTEN = ("lufs", "crest", "dyn", "tief", "sub", "bass", "mulm", "mitten", "praesenz", "hoehen", "luft", "korr", "a_kick", "a_bass", "a_lead")


def bericht(alle, datei=None):
    """Tabelle je Stil (Mittel über die Saaten) und die Ausreißer mit ihren Verstößen"""
    stile = []
    for z in alle:
        if z["stil"] not in stile:
            stile.append(z["stil"])
    aus = ausreisser(alle)
    zeilen = ["Stil".ljust(15) + " ".join(k[:8].rjust(8) for k in SPALTEN) + "  Ausreißer"]
    for stil in stile:
        zs = [z for z in alle if z["stil"] == stil]
        for z_ in zs:
            if z_.get("tief") is None and z_.get("sub") is not None:
                z_["tief"] = float(10 * np.log10(10 ** (z_["sub"] / 10) + 10 ** (z_["bass"] / 10)))
        zeilen.append(stil.ljust(15) + " ".join(f"{mittel(zs, k):8.2f}" for k in SPALTEN) + f"  {len(aus[stil])}/{len(zs)}")
    for stil in stile:
        for saat, v in aus[stil]:
            zeilen.append(f"  {stil} {saat}: " + " · ".join(f"{n} {w:.1f} (soll {'' if lo is None else lo} … {'' if hi is None else hi})" for n, w, lo, hi in v))
    text = "\n".join(zeilen)
    if datei:
        with open(datei, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    else:
        print(text)
    return text
