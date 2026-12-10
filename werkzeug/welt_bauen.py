#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Klang-Familie „Welt“ (ab 1.35): Trommeln und Instrumente anderer Kulturen – für den neuen Dub (Spielart Ethno-Dub) und die
ruhigen Stile. Ergänzt samples/frei und hängt die Herkunft an samples/frei/LIZENZ.md an.

  python3 werkzeug/welt_bauen.py <ordner-mit-den-quellen> [--plan]

Quellen (jeweils `git clone --filter=blob:none --no-checkout --depth 1`, die Dateien werden einzeln geholt):
  vcsl                     https://github.com/sgossner/VCSL                          CC0 1.0 (Versilian Community Sample Library)
  Discord-SFZ-GM-Bank      https://github.com/sfzinstruments/Discord-SFZ-GM-Bank     Sitar und Shehnai: CC0, Dr. Narayan Bhagawan Raikar
                                                                                     (Lizenz in den .sfz-Dateien und readme.md der Instrumente)
Dazu drei Arten eigener Klänge (alle gemeinfrei, CC0):
  * „Skank“-Akkorde: aus den schon vorhandenen CC0-Aufnahmen (Orgel, Klavier, E-Gitarre) zu kurzen Moll-Dreiklängen gemischt –
    eine Sample-Spur spielt nur einen Ton zugleich, der volle Dub-Skank braucht den Akkord als einen Klang.
  * berechnete Instrumente, für die es keine frei nutzbare Aufnahme gab: Klangschale, Zungentrommel, Udu, Tanpura, Maultrommel.
  * der runde Dub-Bass (Sinus mit weichem Anschlag und etwas Wärme).
Danach: python3 werkzeug/klang_messen.py   (Messwerte – Tonhöhen der neuen Klänge stehen dort unter BEKANNT)"""
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frei_bauen as FB  # noqa: E402
import mehr_bauen as MB  # noqa: E402

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIEL = os.path.join(HIER, "samples", "frei")
R = FB.RATE
LANG = {"ton Klangschale": 4.0, "saite Tanpura": 4.0, "ton Zungentrommel": 3.0, "blas Didgeridoo Phrase": 4.0, "fx Ozeantrommel": 4.0,
        "perc Gong": 4.0, "blas Didgeridoo Bordun": 4.0}

V = "Membranophones/Struck Membranophones/"
I = "Idiophones/Struck Idiophones/"
D = "Aerophones/Lip Aerophones/Didgeridoo/"
GM = "Discord GM/Melodic/"
# (Quelle, Pfad, Gruppe, Name, Tonhöhe als MIDI-Zahl oder None)
PLAN = [
    ("vcsl", D + "Didgeridoo1_Phrase1_Main.wav", "blas", "Didgeridoo Phrase 1", None),
    ("vcsl", D + "Didgeridoo1_Phrase3_Main.wav", "blas", "Didgeridoo Phrase 2", None),
    ("vcsl", D + "Didgeridoo1_Phrase5_Main.wav", "blas", "Didgeridoo Phrase 3", None),
    ("vcsl", D + "Didgeridoo1_Phrase6_Main.wav", "blas", "Didgeridoo Phrase 4", None),
    ("vcsl", D + "Didgeridoo1_Phrase8_Main.wav", "blas", "Didgeridoo Phrase 5", None),
    ("vcsl", D + "Didgeridoo1_Sus8_Main.wav", "blas", "Didgeridoo Bordun 1", None),
    ("vcsl", D + "Didgeridoo1_Tap1_Main_rr16.wav", "perc", "Didgeridoo Klopfen 1", None),
    ("vcsl", V + "Frame Drum/HDrumL_Hand_rr1_Sum.wav", "perc", "Rahmentrommel Hand 1", None),
    ("vcsl", V + "Frame Drum/HDrumS_Hand_v1_rr1_Sum.wav", "perc", "Rahmentrommel Hand 2", None),
    ("vcsl", V + "Frame Drum/HDrumL_HitMuted_v3_rr1_Sum.wav", "perc", "Rahmentrommel gedämpft 1", None),
    ("vcsl", V + "Frame Drum/HDrumS_HitMuted_v3_rr1_Sum.wav", "perc", "Rahmentrommel gedämpft 2", None),
    ("vcsl", V + "Darbuka/Darbuka_3_hit_vl1_rr2.wav", "perc", "Darbuka leise 1", None),
    ("vcsl", I + "Hand Bells, Nepalese/HB_1.wav", "perc", "Nepal-Glocke 1", None),
    ("vcsl", I + "Hand Bells, Nepalese/HB_2.wav", "perc", "Nepal-Glocke 2", None),
    ("vcsl", I + "Hand Bells, Nepalese/HB_3.wav", "perc", "Nepal-Glocke 3", None),
    ("vcsl", I + "Finger Cymbals/Fing_Cymb.wav", "hat", "Fingerzimbel 1", None),
    ("vcsl", I + "Gong 1/gong_mf.wav", "perc", "Gong 1", None),
    ("vcsl", I + "Gong 1/gong_2_mp.wav", "perc", "Gong 2", None),
    ("vcsl", I + "Gong 1/gong_scrape_mf.wav", "fx", "Gong Kratzen 1", None),
    ("vcsl", "Membranophones/Other Membranophones/Ocean Drum/OceanDrum_Sus_1_Mid.wav", "fx", "Ozeantrommel 1", None),
    ("vcsl", "Membranophones/Other Membranophones/Ocean Drum/OceanDrum_Sus_3_Mid.wav", "fx", "Ozeantrommel 2", None),
    ("Discord-SFZ-GM-Bank", GM + "105-Sitar/Str08.flac", "saite", "Sitar Raga 1", 48),
    ("Discord-SFZ-GM-Bank", GM + "105-Sitar/Str12.flac", "saite", "Sitar Raga 2", 55),
    ("Discord-SFZ-GM-Bank", GM + "105-Sitar/Str15.flac", "saite", "Sitar Raga 3", 60),
    ("Discord-SFZ-GM-Bank", GM + "105-Sitar/Str19.flac", "saite", "Sitar Raga 4", 67),
    ("Discord-SFZ-GM-Bank", GM + "105-Sitar/Ssld10.flac", "saite", "Sitar Gleiten 1", None),
    ("Discord-SFZ-GM-Bank", GM + "112-Shanai/Shn12.flac", "blas", "Shehnai 1", None),
    ("Discord-SFZ-GM-Bank", GM + "112-Shanai/Shn15.flac", "blas", "Shehnai 2", None),
    ("Discord-SFZ-GM-Bank", GM + "112-Shanai/Shn19.flac", "blas", "Shehnai 3", None),
    ("Discord-SFZ-GM-Bank", GM + "112-Shanai/Shn22.flac", "blas", "Shehnai 4", None),
]
URL = {"vcsl": "https://github.com/sgossner/VCSL", "Discord-SFZ-GM-Bank": "https://github.com/sfzinstruments/Discord-SFZ-GM-Bank"}


def t_(sek):
    return np.arange(int(sek * R)) / R


def norm(x, spitze=0.9):
    return x * (spitze / (np.abs(x).max() + 1e-12))


def tiefpass(x, f):
    a = 1.0 - np.exp(-2 * np.pi * f / R)
    y = np.empty_like(x)
    z = 0.0
    for i, v in enumerate(x):
        z += (v - z) * a
        y[i] = z
    return y


def umstimmen(x, halbtoene):
    """Aufnahme um wenige Halbtöne verschieben (linear neu abtasten – für Akkord-Töne aus einer Nachbar-Aufnahme)"""
    f = 2.0 ** (halbtoene / 12.0)
    n = int(len(x) / f)
    return np.interp(np.arange(n) * f, np.arange(len(x)), x)


def klangschale(f0, seed):
    r = np.random.default_rng(seed)
    t = t_(4.0)
    x = np.zeros_like(t)
    for k, (v, a, tau) in enumerate([(1.0, 1.0, 2.6), (2.71, 0.55, 1.7), (5.15, 0.3, 1.0), (8.1, 0.16, 0.6), (11.6, 0.08, 0.35)]):
        for dv in (-0.0016, 0.0016):                                   # zwei dicht benachbarte Schwingungen: die Schale „wabert“
            ph = r.uniform(0, 6.28)
            x += a * np.exp(-t / tau) * np.sin(2 * np.pi * f0 * v * (1 + dv * (1 + 0.3 * k)) * t + ph)
    klick = tiefpass(r.standard_normal(len(t)) * np.exp(-t / 0.004), 2500.0) * 0.5         # der Klöppel (Filz auf Metall)
    return norm((x + klick) * np.minimum(1.0, t / 0.003))


def zungentrommel(f0, seed):
    r = np.random.default_rng(seed)
    t = t_(3.0)
    x = np.zeros_like(t)
    for v, a, tau in [(1.0, 1.0, 1.5), (2.0, 0.42, 0.9), (2.98, 0.12, 0.5), (4.07, 0.1, 0.3), (5.4, 0.05, 0.18)]:
        x += a * np.exp(-t / tau) * np.sin(2 * np.pi * f0 * v * t + r.uniform(0, 6.28))
    x *= 1.0 + 0.05 * np.sin(2 * np.pi * 3.1 * t)
    klick = tiefpass(r.standard_normal(len(t)) * np.exp(-t / 0.006), 1800.0) * 0.35
    return norm((x + klick) * np.minimum(1.0, t / 0.002))


def udu(art, seed):
    """Tonkrug: der Bass-Ton ist die Luft im Krug (Helmholtz-Resonanz) – die Hand gibt das Loch frei, der Ton steigt; dazu der Ton
    des Tons (kurzes, helles Klopfen auf die Wand)."""
    r = np.random.default_rng(seed)
    t = t_(0.9)
    if art == "bass":
        f = 62.0 + 46.0 * (1 - np.exp(-t / 0.035))                     # „gung“: steigt in den ersten 50 ms
        x = np.sin(2 * np.pi * np.cumsum(f) / R) * np.exp(-t / 0.22)
        x += 0.25 * np.sin(4 * np.pi * np.cumsum(f) / R) * np.exp(-t / 0.08)
        klick = tiefpass(r.standard_normal(len(t)) * np.exp(-t / 0.003), 900.0) * 0.6
    elif art == "offen":
        f = 128.0 - 34.0 * (1 - np.exp(-t / 0.06))                     # die Hand deckt das Loch wieder zu: der Ton fällt
        x = np.sin(2 * np.pi * np.cumsum(f) / R) * np.exp(-t / 0.3)
        klick = tiefpass(r.standard_normal(len(t)) * np.exp(-t / 0.002), 1500.0) * 0.4
    else:                                                              # „tek“: Finger auf die Wand – Ton, hell und trocken
        x = (np.sin(2 * np.pi * 780.0 * t) * 0.6 + np.sin(2 * np.pi * 1310.0 * t) * 0.35 + np.sin(2 * np.pi * 2140.0 * t) * 0.2) * np.exp(-t / 0.028)
        x += 0.3 * np.sin(2 * np.pi * 112.0 * t) * np.exp(-t / 0.09)
        klick = tiefpass(r.standard_normal(len(t)) * np.exp(-t / 0.0015), 5000.0) * 0.7
    return norm(x + klick)


def tanpura(f0, quinte, seed):
    """Bordun: vier Saiten nacheinander (Pa – Sa' – Sa' – Sa); der flache Steg („Jawari“) lässt die Obertöne in jeder Saite
    von oben nach unten wandern – das Summen, das die Tanpura ausmacht."""
    r = np.random.default_rng(seed)
    dauer = 4.0
    t = t_(dauer)
    x = np.zeros_like(t)
    for j, (v, wann) in enumerate([(quinte, 0.0), (2.0, 0.55), (2.0, 1.1), (1.0, 1.65)]):
        tt = np.maximum(0.0, t - wann)
        an = (t >= wann) * np.minimum(1.0, tt / 0.004)
        f = f0 * v * (1 + r.uniform(-0.0008, 0.0008))
        s = np.zeros_like(t)
        for n in range(1, 32):
            if f * n > 9000:
                break
            mitte = 3.0 + 14.0 * np.exp(-tt / 0.5)                      # der helle Schwerpunkt fällt
            a = (1.0 / n ** 0.6) * np.exp(-((n - mitte) / (2.5 + 0.2 * n)) ** 2 * 0.5) + 0.25 / n
            s += a * np.exp(-tt * (0.45 + 0.05 * n)) * np.sin(2 * np.pi * f * n * tt * (1 + 0.00008 * n * n))
        x += s * an * (1.0 if j < 3 else 1.15)
    return norm(x)


def maultrommel(f0, auf, seed):
    r = np.random.default_rng(seed)
    t = t_(0.9)
    ph = 2 * np.pi * f0 * t
    roh = np.zeros_like(t)
    for n in range(1, 40):                                             # die Zunge: obertonreich wie ein schmaler Impuls
        roh += np.sin(n * ph + r.uniform(0, 0.3)) / n ** 0.35
    roh *= np.exp(-t / 0.33)
    # der Mund als wandernde Resonanz („oi“ bzw. „io“)
    weg = 500.0 + 1700.0 * (np.sin(np.pi * np.minimum(1.0, t / 0.5)) if auf else (1 - np.minimum(1.0, t / 0.45)) ** 1.5)
    y = np.zeros_like(t)
    lo = bp = 0.0
    for i in range(len(t)):
        g = 2 * np.sin(np.pi * weg[i] / R)
        hp = roh[i] - lo - 0.12 * bp
        bp += g * hp
        lo += g * bp
        y[i] = bp
    return norm(y * 0.8 + roh * 0.12)


def dub_bass(f0, seed, warm=0.25):
    """Runder Dub-Bass: Sinus mit weichem Anschlag (kein Klick), etwas zweiter und dritter Oberton für kleine Lautsprecher,
    ein kurzer „Daumen“ am Anfang; hält lang, damit die Notenlänge im Muster den Ton beendet, nicht die Aufnahme."""
    t = t_(2.0)
    huelle = np.minimum(1.0, t / 0.012) * (0.75 + 0.25 * np.exp(-t / 0.18)) * np.exp(-t / 2.6)
    x = np.sin(2 * np.pi * f0 * t) + warm * np.exp(-t / 0.5) * np.sin(4 * np.pi * f0 * t + 0.4) + 0.5 * warm * np.exp(-t / 0.25) * np.sin(6 * np.pi * f0 * t)
    daumen = 0.12 * np.sin(2 * np.pi * f0 * 4 * t) * np.exp(-t / 0.02)
    return norm(np.tanh(1.3 * (x + daumen) * huelle), 0.85)


def skank(toene, teile, ab=0.16, versatz=0.0, hoch=1.0):
    """Moll-Dreiklang aus vorhandenen Aufnahmen: toene = Halbtöne über dem Grundton C; teile = [(Aufnahme, Ton der Aufnahme, Pegel)]"""
    n = int(0.6 * R)
    x = np.zeros(n)
    for k, ht in enumerate(toene):
        for datei, ton, pegel in teile:
            roh = FB.lesen(os.path.join(ZIEL, datei + ".wav"))
            an = np.nonzero(np.abs(roh) > np.abs(roh).max() * 0.03)[0]
            roh = umstimmen(roh[max(0, an[0] - 10):], 60 + ht - ton)[:n]
            o = int(versatz * k * R)                                   # die Gitarre schlägt die Saiten nacheinander an
            x[o:o + len(roh)] += pegel * roh[:n - o] * (hoch if k == len(toene) - 1 else 1.0)
    t = np.arange(n) / R
    x *= np.exp(-np.maximum(0.0, t - 0.06) / ab)                       # kurz: der Skank ist ein Schlag, kein Akkord, der steht
    return norm(x)


def eigene():
    """(Gruppe, Name, Klang, Tonhöhe, Beschreibung)"""
    raus = []
    for i, (ton, hz) in enumerate([(60, 261.63), (67, 392.0), (72, 523.25)]):
        raus.append(("ton", f"Klangschale {i + 1}", klangschale(hz, 10 + i), ton, "Klangschale (berechnet: fünf Teiltöne mit Schwebung, Filzklöppel)"))
    for i, (ton, hz) in enumerate([(50, 146.83), (57, 220.0), (62, 293.66)]):
        raus.append(("ton", f"Zungentrommel {i + 1}", zungentrommel(hz, 20 + i), ton, "Zungentrommel/Steel Tongue (berechnet)"))
    for i, art in enumerate(["bass", "offen", "tek"]):
        raus.append(("perc", f"Udu {i + 1}", udu(art, 30 + i), None, f"Udu, Tonkrug (berechnet: Luft-Resonanz, „{art}“)"))
    raus.append(("saite", "Tanpura 1", tanpura(130.81, 1.5, 40), 48, "Tanpura-Bordun Pa–Sa–Sa–Sa (berechnet: wandernde Obertöne)"))
    raus.append(("saite", "Tanpura 2", tanpura(130.81, 4.0 / 3.0, 41), 48, "Tanpura-Bordun Ma–Sa–Sa–Sa (berechnet)"))
    raus.append(("perc", "Maultrommel 1", maultrommel(98.0, True, 50), 43, "Maultrommel (berechnet: Zunge und wandernde Mund-Resonanz)"))
    raus.append(("perc", "Maultrommel 2", maultrommel(98.0, False, 51), 43, "Maultrommel (berechnet)"))
    raus.append(("bass", "Dub rund 1", dub_bass(65.41, 60, 0.22), 36, "runder Dub-Bass (berechnet: Sinus, weicher Anschlag)"))
    raus.append(("bass", "Dub rund 2", dub_bass(65.41, 61, 0.4), 36, "runder Dub-Bass, etwas wärmer (berechnet)"))
    moll, moll_um = (0, 3, 7), (-5, 0, 3)                              # Grundstellung und zweite Umkehrung (tiefer, voller)
    orgel = [("taste Orgel leise 2", 60.04, 1.0)]
    klavier = [("taste Klavier alt 3", 60.0, 1.0)]
    gitarre = [("saite E-Gitarre kurz 3", 52.09, 1.0)]
    raus.append(("ton", "Skank Orgel 1", skank(moll, orgel, 0.11), 60, "Moll-Dreiklang, gemischt aus „taste Orgel leise 2“"))
    raus.append(("ton", "Skank Orgel 2", skank(moll_um, orgel, 0.14), 60, "Moll-Dreiklang (Umkehrung), gemischt aus „taste Orgel leise 2“"))
    raus.append(("ton", "Skank Klavier 1", skank(moll, klavier, 0.2), 60, "Moll-Dreiklang, gemischt aus „taste Klavier alt 3“"))
    raus.append(("ton", "Skank Klavier 2", skank(moll_um, klavier, 0.22), 60, "Moll-Dreiklang (Umkehrung), gemischt aus „taste Klavier alt 3“"))
    raus.append(("ton", "Skank Gitarre 1", skank(moll, gitarre, 0.12, versatz=0.006, hoch=1.2), 60, "Moll-Dreiklang, gemischt aus „saite E-Gitarre kurz 3“"))
    raus.append(("ton", "Skank Gitarre 2", skank((3, 7, 12), gitarre, 0.1, versatz=0.005, hoch=1.2), 60, "Moll-Dreiklang (hoch), gemischt aus „saite E-Gitarre kurz 3“"))
    raus.append(("ton", "Skank Klavier Orgel 1", skank(moll_um, klavier + [("taste Orgel leise 2", 60.04, 0.7)], 0.18), 60,
                 "Moll-Dreiklang, Klavier und Orgel zusammen – der klassische Roots-Skank"))
    return raus


def schreiben(g, name, x):
    voll = f"{g} {name}"
    pfad = os.path.join(ZIEL, voll + ".wav")
    if os.path.exists(pfad):
        os.remove(pfad)
    alt = FB.MAX.get(g)
    for anfang, sek in LANG.items():
        if voll.startswith(anfang):
            FB.MAX[g] = sek
    try:
        return FB.schreiben(ZIEL, voll, norm(np.asarray(x, dtype=np.float64), 0.9), g)
    finally:
        FB.MAX[g] = alt


def main(quellen, nur_plan=False):
    FB.MAX.update(taste=3.0, saite=2.8, blas=2.5, streich=2.8)
    cache = os.path.join(quellen, "_cache")
    os.makedirs(cache, exist_ok=True)
    zeilen = {"vcsl": [], "Discord-SFZ-GM-Bank": []}
    for repo, pfad, g, name, ton in PLAN:
        if nur_plan:
            print(f"{g} {name}  ←  {repo}: {pfad}")
            continue
        datei = MB.holen(os.path.join(quellen, repo), pfad, cache)
        try:
            x = FB.lesen(datei)
        except subprocess.CalledProcessError:
            print("nicht lesbar:", pfad)
            continue
        if schreiben(g, name, x):
            zeilen[repo].append(f"| {g} {name} | `{pfad}` |")
    selbst = []
    for g, name, x, ton, text in ([] if nur_plan else eigene()):
        if schreiben(g, name, x):
            selbst.append(f"| {g} {name} | {text} |")
    if nur_plan:
        return
    liz = os.path.join(ZIEL, "LIZENZ.md")
    inhalt = open(liz, encoding="utf-8").read()
    marke = "\n## Welt: Trommeln und Instrumente anderer Kulturen"
    if marke in inhalt:
        inhalt = inhalt[:inhalt.index(marke)].rstrip() + "\n"
    teil = [marke, "",
            "Gebaut mit `werkzeug/welt_bauen.py` (Version 1.35). Alle Quellen stehen unter **CC0 1.0** bzw. sind selbst berechnet.", ""]
    teil += ["### VCSL", "", URL["vcsl"] + " – CC0 1.0 (LICENSE im Repo)", "", "| Klang | Datei |", "|---|---|"] + zeilen["vcsl"] + [""]
    teil += ["### Sitar und Shehnai (Dr. Narayan Bhagawan Raikar)", "",
             URL["Discord-SFZ-GM-Bank"] + " – Aufnahmen von Dr. Narayan Bhagawan Raikar, **CC0** (Lizenzzeile in `105-Sitar/Sitar.sfz` und "
             "`112-Shanai/Shanai.sfz`, dazu die `readme.md` der beiden Instrumente). Die übrigen Instrumente dieser Sammlung wurden nicht benutzt.",
             "", "| Klang | Datei |", "|---|---|"] + zeilen["Discord-SFZ-GM-Bank"] + [""]
    teil += ["### Selbst berechnet oder aus vorhandenen CC0-Aufnahmen gemischt", "",
             "Für Klangschale, Zungentrommel, Udu, Tanpura und Maultrommel gab es in den erreichbaren Quellen keine Aufnahme mit klarer freier "
             "Lizenz; sie sind berechnet (gemeinfrei, CC0). Die Skank-Akkorde sind aus Aufnahmen dieses Ordners gemischt.", "",
             "| Klang | Herkunft |", "|---|---|"] + selbst + [""]
    with open(liz, "w", encoding="utf-8") as f:
        f.write(inhalt.rstrip() + "\n" + "\n".join(teil))
    print(sum(len(v) for v in zeilen.values()), "Aufnahmen,", len(selbst), "eigene Klänge")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1], "--plan" in sys.argv)
