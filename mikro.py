#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mikro-Aufnahmen für die Pads: jede Aufnahme wird zugeschnitten, laut gemacht und auf eine eigene Pad-Bank gelegt.

Drei Arten (Einstellung „Aufnahme auf die Pads“):
  zerteilt – jede Aufnahme bekommt eine neue Bank: Pad 1 = die ganze Aufnahme, Pad 2–8 = sieben Stücke, geschnitten an den
             Pausen (zu wenige Pausen: an den leisesten Stellen, also meist zwischen Silben)
  sammeln  – jede Aufnahme landet ganz auf dem nächsten freien Pad der Sammel-Bank; sind alle acht voll, beginnt eine neue
  schneiden – (ab 1.08) nach der Aufnahme geht der Schnitt auf: Anfang und Ende wählen, vorhören, auf ein Pad einer eigenen Bank legen

Ablage: <daten>/samples/mikro/<Nr> <Name>/  mit  1.wav … 8.wav  und  info.json  (Namen, Messwerte). Gelöschte Bänke wandern
nach <daten>/papierkorb. Nichts hier braucht den Ton-Faden; das Zerteilen dauert auch bei 60 s Aufnahme nur Sekundenbruchteile.
"""
import json
import os
import random
import shutil
import time

import numpy as np

import klang

RATE = klang.RATE
MIKRO_AB = klang.EIGENE_AB + klang.EIGENE_PLAETZE          # Sample-Plätze 4416–4671 (32 Bänke zu je 8 gleichzeitig im Speicher)
BANK_PLAETZE = 32
VORSILBE = "● "                                            # so erkennt man die eigenen Bänke in der Bank-Liste
MAX_SEK = 60.0
ARTEN = ("zerteilt", "sammeln", "schneiden")
VORHOER_PLATZ = MIKRO_AB + BANK_PLAETZE * 8                # 4672: eigener Platz zum Vorhören im Schnitt (engine.c: NSAMP 4680)
_ADJ = ["Rauchige", "Helle", "Flüsternde", "Rufende", "Tiefe", "Wilde", "Leise", "Freche", "Warme", "Raue", "Weise", "Wache"]
_NOMEN = ["Stimme", "Lunge", "Kehle", "Echo", "Silbe", "Zunge", "Rede", "Flüster", "Botschaft", "Formel", "Predigt", "Losung"]
_ADJ2 = ["Rostige", "Gläserne", "Hölzerne", "Wilde", "Krumme", "Dampfende", "Brummende", "Leise", "Wache", "Glühende", "Raue", "Lose"]
_NOMEN2 = ["Säge", "Glocke", "Trommel", "Kiste", "Pfeife", "Kanne", "Feder", "Schelle", "Kurbel", "Dose", "Leiter", "Mühle"]


def ordner(daten):
    return os.path.join(daten, "samples", "mikro")


def _info_lesen(pfad):
    try:
        with open(os.path.join(pfad, "info.json"), encoding="utf-8") as f:
            i = json.load(f)
        return i if isinstance(i, dict) and isinstance(i.get("pads"), list) else None
    except (OSError, ValueError):
        return None


def _info_schreiben(pfad, info):
    with open(os.path.join(pfad, "info.json.neu"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    os.replace(os.path.join(pfad, "info.json.neu"), os.path.join(pfad, "info.json"))


def baenke(daten):
    """[(Bank-Name „● Rauchige Stimme“, Ordner)] – älteste zuerst, neue hinten angehängt"""
    o = ordner(daten)
    try:
        namen = sorted(n for n in os.listdir(o) if os.path.isdir(os.path.join(o, n)) and n[:4].isdigit())
    except OSError:
        return []
    raus = []
    for n in namen:
        info = _info_lesen(os.path.join(o, n))
        if info is not None:
            raus.append((VORSILBE + info.get("name", n[5:]), os.path.join(o, n)))
    return raus


def bank_ordner(daten, bank):
    for name, pfad in baenke(daten):
        if name == bank:
            return pfad
    return None


def wuerfel_name(vorhanden, nr=0, r=None):
    """Bank-Name, den die App selbst vergibt („Rauchige Stimme“, „Rostige Säge“) – nie einer, den es schon gibt"""
    r = r or random.Random()

    def eins():
        return f"{r.choice(_ADJ)} {r.choice(_NOMEN)}" if r.random() < 0.5 else f"{r.choice(_ADJ2)} {r.choice(_NOMEN2)}"
    for _ in range(200):
        name = eins()
        if VORSILBE + name not in vorhanden:
            return name
    return f"Aufnahme {nr}"


def _neue_bank(daten, art):
    o = ordner(daten)
    os.makedirs(o, exist_ok=True)
    da = baenke(daten)
    namen = {n for n, _ in da}
    nr = 1 + max([int(os.path.basename(p)[:4]) for _, p in da] or [0])
    name = wuerfel_name(namen, nr)
    pfad = os.path.join(o, f"{nr:04d} {name}")
    os.makedirs(pfad, exist_ok=True)
    info = {"name": name, "art": art, "erstellt": time.strftime("%Y-%m-%d %H:%M"), "pads": [None] * 8}
    _info_schreiben(pfad, info)
    return pfad, info


# ---- Schneiden ----
def _huelle(x, fenster):
    n = len(x) // fenster
    if n == 0:
        return np.zeros(0)
    return np.sqrt(np.mean(x[:n * fenster].reshape(n, fenster).astype(np.float64) ** 2, axis=1) + 1e-12)


def _gleitend(x, n):
    c = np.cumsum(np.concatenate([np.zeros(1), x]))
    m = (c[n:] - c[:-n]) / n
    vorn = n // 2
    return np.concatenate([np.full(vorn, m[0]), m, np.full(len(x) - len(m) - vorn, m[-1])])


def zuschneiden(x):
    """Stille vorn und hinten weg, Brumm und Trittschall (unter etwa 70 Hz) weg, laut machen.
    → (Signal, Hülle in 10-ms-Stücken, Schwelle für „hier wird gesprochen“) oder None, wenn nichts zu hören war"""
    x = np.asarray(x, dtype=np.float64)
    if len(x) < RATE * 0.15:
        return None
    n = max(2, int(RATE / 70.0))
    x = x - _gleitend(_gleitend(x, n), n)                   # zweimal gleitender Mittelwert = sanfter Tiefpass; abgezogen = Hochpass
    f = RATE // 100
    h = _huelle(x, f)
    if not len(h) or h.max() < 1e-4:
        return None
    schwelle = max(h.max() * 10 ** (-38 / 20), np.percentile(h, 10) * 2.5)
    an = np.nonzero(h > schwelle)[0]
    if not len(an):
        return None
    von = max(0, (an[0] - 3) * f)                           # 30 ms Vorlauf
    bis = min(len(x), (an[-1] + 12) * f)                    # 120 ms Ausklang
    x = x[von:bis]
    g = 0.89 / (np.abs(x).max() + 1e-12)
    x = x * g
    k = min(len(x) // 4, int(0.004 * RATE))
    if k > 1:
        x[:k] *= np.linspace(0, 1, k)
        x[-k:] *= np.linspace(1, 0, k)
    return x, _huelle(x, f), schwelle * g


def zerteilen(x, h, schwelle, stuecke=7):
    """→ Liste von (von, bis) in Abtastwerten: an Pausen geschnitten, zu viele zusammengelegt, zu wenige an leisen Stellen geteilt."""
    f = RATE // 100
    aktiv = h > schwelle
    bereiche, i = [], 0
    while i < len(aktiv):
        if aktiv[i]:
            j = i
            while j < len(aktiv) and aktiv[j]:
                j += 1
            bereiche.append([i, j])
            i = j
        else:
            i += 1
    # kleine Löcher (< 120 ms) sind keine Pausen, nur Konsonanten
    zus = []
    for b in bereiche:
        if zus and b[0] - zus[-1][1] < 12:
            zus[-1][1] = b[1]
        else:
            zus.append(b)
    zus = [b for b in zus if b[1] - b[0] >= 8] or zus      # Knackser unter 80 ms weg
    if not zus:
        return []
    while len(zus) > stuecke:                               # zu viele: die mit der kürzesten Pause dazwischen zusammenlegen
        k = min(range(len(zus) - 1), key=lambda i: zus[i + 1][0] - zus[i][1])
        zus[k][1] = zus[k + 1][1]
        del zus[k + 1]
    while len(zus) < stuecke:                               # zu wenige: das längste an seiner leisesten Stelle (mittlere 60 %) teilen
        k = max(range(len(zus)), key=lambda i: zus[i][1] - zus[i][0])
        a, b = zus[k]
        if b - a < 30:                                      # unter 0,3 s wird nicht mehr geteilt
            break
        lo, hi = a + int((b - a) * 0.2), a + int((b - a) * 0.8)
        m = lo + int(np.argmin(h[lo:hi]))
        zus[k:k + 1] = [[a, m], [m, b]]
    raus = []
    for a, b in zus:
        von = max(0, (a - 1) * f)
        bis = min(len(x), (b + 4) * f)
        raus.append((von, bis))
    return raus


def _stueck(x, von, bis):
    s = np.array(x[von:bis], dtype=np.float64)
    n = min(len(s) // 4, int(0.006 * RATE))
    if n > 1:
        s[:n] *= np.linspace(0, 1, n)
        s[-n:] *= np.linspace(1, 0, n) ** 2
    return s


def _messen(s):
    """Lautheit und Tonhöhe wie bei den mitgelieferten Klängen (für Pegel und Stimmen der Pads)"""
    try:
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "werkzeug"))
        import klang_messen
        m = klang_messen.messen(s)
        return {k: m[k] for k in ("ton", "sicher", "laut", "lang")}
    except Exception:
        spitze = float(np.abs(s).max()) + 1e-12
        return {"ton": None, "sicher": 0.0, "laut": round(20 * np.log10(spitze) - 6, 1), "lang": round(len(s) / RATE, 3)}


def ablegen(daten, x, art="zerteilt"):
    """Aufnahme (mono, RATE) → in eine Bank legen. → (Bank-Name, Zahl der Pads, die neu belegt sind) oder (None, 0)"""
    r = zuschneiden(x)
    if r is None:
        return None, 0
    x, h, schwelle = r
    x = x[:int(MAX_SEK * RATE)]
    if art == "sammeln":
        letzte = [(n, p) for n, p in baenke(daten) if (_info_lesen(p) or {}).get("art") == "sammeln"]
        pfad, info = None, None
        if letzte:
            p = letzte[-1][1]
            i = _info_lesen(p)
            if i and None in i["pads"]:
                pfad, info = p, i
        if pfad is None:
            pfad, info = _neue_bank(daten, "sammeln")
        nr = info["pads"].index(None)
        datei = f"{nr + 1}.wav"
        klang.wav_schreiben(os.path.join(pfad, datei), x, RATE)
        info["pads"][nr] = dict(_messen(x), datei=datei, name=f"Aufnahme {nr + 1}")
        _info_schreiben(pfad, info)
        return VORSILBE + info["name"], 1
    pfad, info = _neue_bank(daten, "zerteilt")
    klang.wav_schreiben(os.path.join(pfad, "1.wav"), x, RATE)
    info["pads"][0] = dict(_messen(x), datei="1.wav", name="Ganz")
    for k, (von, bis) in enumerate(zerteilen(x, h, schwelle)[:7]):
        s = _stueck(x, von, bis)
        datei = f"{k + 2}.wav"
        klang.wav_schreiben(os.path.join(pfad, datei), s, RATE)
        info["pads"][k + 1] = dict(_messen(s), datei=datei, name=f"Teil {k + 1}")
    _info_schreiben(pfad, info)
    return VORSILBE + info["name"], sum(1 for p in info["pads"] if p)


def belegung(daten, bank, grundton=0, skala=None, stimmen=True, sprache_weit=1.0, kick_bezug=None, pad_db=-2.0):
    """Wie pads.belegung, für eine eigene Bank: acht Einträge mit Pfad, Platz, Geschwindigkeit (gestimmt) und Pegel"""
    alle = baenke(daten)
    nr = next((i for i, (n, _) in enumerate(alle) if n == bank), None)
    raus = []
    info = _info_lesen(alle[nr][1]) if nr is not None else None
    for i in range(8):
        p = (info or {}).get("pads", [None] * 8)[i] if info and i < len(info["pads"]) else None
        e = {"name": "–", "farbe": i, "kennung": None, "slot": -1, "rate": 1.0, "gain": 0.8, "st": 0.0, "pfad": None}
        if p and os.path.isfile(os.path.join(alle[nr][1], p["datei"])):
            e.update(name=p.get("name", f"Pad {i + 1}"), kennung=f"mikro/{os.path.basename(alle[nr][1])}/{p['datei']}",
                     slot=MIKRO_AB + (nr % BANK_PLAETZE) * 8 + i, pfad=os.path.join(alle[nr][1], p["datei"]))
            if stimmen and p.get("ton") is not None and p.get("sicher", 0) >= 0.55:
                import modell
                ziele = tuple(modell.SKALEN.get(skala) or modell.SKALEN["Moll"])
                d = min((((grundton + z) - p["ton"] + 6) % 12 - 6 for z in ziele), key=abs)
                if abs(d) <= sprache_weit:
                    e["st"], e["rate"] = round(d, 2), round(2.0 ** (d / 12.0), 5)
            bezug = klang.KICK_BEZUG if kick_bezug is None else kick_bezug
            e["gain"] = round(max(0.3, min(2.5, 10 ** ((bezug + pad_db - float(p.get("laut", -6))) / 20.0))), 3)
        raus.append(e)
    return raus


def loeschen(daten, bank):
    """Bank in den Papierkorb legen. → Pfad im Papierkorb (für „Rückgängig“) oder None"""
    pfad = bank_ordner(daten, bank)
    if not pfad:
        return None
    korb = os.path.join(daten, "papierkorb")
    os.makedirs(korb, exist_ok=True)
    ziel = os.path.join(korb, "mikro " + time.strftime("%Y%m%d-%H%M%S ") + os.path.basename(pfad))
    shutil.move(pfad, ziel)
    return ziel


def zurueckholen(daten, korb_pfad):
    if not korb_pfad or not os.path.isdir(korb_pfad):
        return False
    name = os.path.basename(korb_pfad).split(" ", 2)[-1]
    ziel = os.path.join(ordner(daten), name)
    if os.path.exists(ziel):
        return False
    shutil.move(korb_pfad, ziel)
    return True


# ---- ab 1.08: eigene Bänke anlegen und umbenennen, Aufnahmen selbst schneiden ----
def neue_bank(daten):
    """leere eigene Bank (acht freie Pads) → Bank-Name „● …“"""
    _, info = _neue_bank(daten, "eigen")
    return VORSILBE + info["name"]


def umbenennen(daten, bank):
    """neuer Würfel-Name; die Nummer vorn bleibt (so bleiben Reihenfolge und Speicherplätze gleich). → neuer Bank-Name oder None"""
    pfad = bank_ordner(daten, bank)
    info = _info_lesen(pfad) if pfad else None
    if not info:
        return None
    nr = os.path.basename(pfad)[:4]
    name = wuerfel_name({n for n, _ in baenke(daten)}, int(nr))
    ziel = os.path.join(os.path.dirname(pfad), f"{nr} {name}")
    if os.path.exists(ziel):
        return None
    os.rename(pfad, ziel)
    info["name"] = name
    _info_schreiben(ziel, info)
    return VORSILBE + name


def pads_der_bank(daten, bank):
    """[Name oder None] × 8 – was auf den Pads einer eigenen Bank liegt"""
    pfad = bank_ordner(daten, bank)
    info = _info_lesen(pfad) if pfad else None
    raus = [None] * 8
    for i, p in enumerate((info or {}).get("pads", [])[:8]):
        if p:
            raus[i] = p.get("name") or f"Pad {i + 1}"
    return raus


def letzte_pfad(daten):
    """die letzte rohe Aufnahme – bleibt liegen, damit man sie später noch schneiden kann"""
    return os.path.join(ordner(daten), "roh", "letzte.wav")


def stille_grenzen(x, schwelle_db=-38.0):
    """(von, bis) in Abtastwerten: Stille (auch Rauschen, Brummen) vorn und hinten weg, 30 ms Vorlauf, 120 ms Ausklang.
    Nichts zu hören → (0, len)"""
    x = np.asarray(x, dtype=np.float64)
    n = max(2, int(RATE / 70.0))
    if len(x) > 4 * n:
        x = x - _gleitend(_gleitend(x, n), n)               # Brumm und Trittschall zählen nicht als „hier ist etwas“
    f = RATE // 100
    h = _huelle(x, f)
    if not len(h) or h.max() < 1e-4:
        return 0, len(x)
    an = np.nonzero(h > max(h.max() * 10 ** (schwelle_db / 20), np.percentile(h, 10) * 2.5))[0]
    if not len(an):                                         # gleichmäßig laut (Dauerton, Rauschen): nichts abschneiden
        return 0, len(x)
    return max(0, (int(an[0]) - 3) * f), min(len(x), (int(an[-1]) + 12) * f)


def schnitt_signal(x, von, bis):
    """Brumm/Trittschall weg, ausschneiden, weich ein- und ausblenden, auf −1 dBFS Spitze. → Signal oder None (zu kurz/still)"""
    x = np.asarray(x, dtype=np.float64)
    von, bis = max(0, int(von)), min(len(x), int(bis))
    if bis - von < int(RATE * 0.03):
        return None
    rand = int(RATE / 35.0)                                 # etwas Umgebung mitnehmen, damit das Filter am Rand nicht schwingt
    a, b = max(0, von - rand), min(len(x), bis + rand)
    s = x[a:b]
    n = max(2, int(RATE / 70.0))
    if len(s) > 4 * n:
        s = s - _gleitend(_gleitend(s, n), n)
    s = s[von - a:von - a + (bis - von)].copy()
    spitze = float(np.abs(s).max())
    if spitze < 1e-4:
        return None
    s *= 0.89 / spitze
    k = min(len(s) // 4, int(0.005 * RATE))
    if k > 1:
        s[:k] *= np.linspace(0, 1, k)
        s[-k:] *= np.linspace(1, 0, k) ** 2
    return s


def schnitt_ablegen(daten, x, von, bis, bank=None, pad=None):
    """Den Schnitt als WAV auf ein Pad legen. bank None (oder unbekannt) = neue Bank; pad None = nächstes freies (sonst 1).
    Was auf dem Pad lag, wandert in den Papierkorb. Gleich laut wie die anderen Pads: gemessen (Lautheit, Tonhöhe) wie diese,
    den Pegel stellt die Belegung danach ein. → (Bank-Name, Pad 0–7) oder (None, None)"""
    s = schnitt_signal(x, von, bis)
    if s is None:
        return None, None
    s = s[:int(MAX_SEK * RATE)]
    pfad = bank_ordner(daten, bank) if bank else None
    info = _info_lesen(pfad) if pfad else None
    if info is None:
        pfad, info = _neue_bank(daten, "eigen")
    while len(info["pads"]) < 8:
        info["pads"].append(None)
    if pad is None or not 0 <= int(pad) < 8:
        pad = info["pads"].index(None) if None in info["pads"][:8] else 0
    pad = int(pad)
    alt = info["pads"][pad]
    datei = f"{pad + 1}.wav"
    if alt and os.path.isfile(os.path.join(pfad, alt.get("datei", datei))):
        korb = os.path.join(daten, "papierkorb")
        os.makedirs(korb, exist_ok=True)
        shutil.move(os.path.join(pfad, alt.get("datei", datei)),
                    os.path.join(korb, "pad " + time.strftime("%Y%m%d-%H%M%S ") + os.path.basename(pfad) + f" {pad + 1}.wav"))
    klang.wav_schreiben(os.path.join(pfad, datei), s, RATE)
    info["pads"][pad] = dict(_messen(s), datei=datei, name=f"Schnitt {pad + 1}")
    _info_schreiben(pfad, info)
    return VORSILBE + info["name"], pad


def huelle_bild(x, spalten):
    """für das Wellenbild: je Spalte die größte Auslenkung (0–1)"""
    x = np.abs(np.asarray(x, dtype=np.float32))
    spalten = max(1, int(spalten))
    if len(x) < spalten:
        return np.pad(x, (0, spalten - len(x)))
    n = len(x) // spalten
    h = x[:n * spalten].reshape(spalten, n).max(axis=1)
    m = float(h.max()) or 1.0
    return h / m
