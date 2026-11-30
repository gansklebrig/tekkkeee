#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Schneidet aus gekauften Loop-Packs einzelne Schläge heraus – aber nur als REZEPT.

Gekaufte Klänge dürfen nicht weitergegeben werden, also landet hier nichts davon im öffentlichen Repo. Dieses Werkzeug
läuft am Rechner über den entpackten Pack-Ordner (privates Repo des Besitzers) und schreibt samples/pack_rezept.json:
für jeden Klang nur, aus welcher Datei er stammt, welche Bytes gebraucht werden, wie ein- und ausgeblendet wird – und
seine Messwerte (Tonhöhe, Lautheit, Länge …). Das Gerät des Besitzers holt sich mit seinem eigenen Schlüssel genau diese
Bytes aus seinem privaten Repo und baut die Klänge bei sich zusammen (pack.py).

  python3 werkzeug/pack_rezept.py <pack-ordner> <commit-sha des privaten repos>
"""
import json
import os
import re
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import klang_messen  # noqa: E402

ZIEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "samples", "pack_rezept.json")
SR = klang_messen.SR


def wav_kopf(pfad):
    """→ (fmt 1|3, kanäle, rate, bits, daten_ab, daten_bytes)"""
    with open(pfad, "rb") as f:
        d = f.read(1 << 16)
        groesse = os.path.getsize(pfad)
    if d[:4] != b"RIFF" or d[8:12] != b"WAVE":
        raise ValueError("kein WAV")
    pos, fmt = 12, None
    while pos + 8 <= len(d):
        name, ln = d[pos:pos + 4], struct.unpack("<I", d[pos + 4:pos + 8])[0]
        if name == b"fmt ":
            art, kan, rate, _, _, bits = struct.unpack("<HHIIHH", d[pos + 8:pos + 24])
            if art == 0xFFFE:                                   # „extensible“: die wahre Art steht weiter hinten
                art = struct.unpack("<H", d[pos + 32:pos + 34])[0]
            fmt = (art, kan, rate, bits)
        elif name == b"data":
            return fmt + (pos + 8, min(ln, groesse - pos - 8))
        pos += 8 + ln + (ln & 1)
    raise ValueError("keine Daten gefunden")


def roh_zu_mono(roh, art, kan, bits):
    if art == 3 and bits == 32:
        a = np.frombuffer(roh, dtype="<f4").astype(np.float64)
    elif bits == 16:
        a = np.frombuffer(roh, dtype="<i2").astype(np.float64) / 32768
    elif bits == 24:
        b = np.frombuffer(roh, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        a = ((b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)) << 8 >> 8).astype(np.float64) / 8388608
    elif bits == 32:
        a = np.frombuffer(roh, dtype="<i4").astype(np.float64) / 2147483648
    else:
        raise ValueError(f"Format {art}/{bits} kenne ich nicht")
    return a[:len(a) // kan * kan].reshape(-1, kan).mean(axis=1)


def lesen(pfad):
    art, kan, rate, bits, ab, n = wav_kopf(pfad)
    with open(pfad, "rb") as f:
        f.seek(ab)
        roh = f.read(n - n % (kan * bits // 8))
    return roh_zu_mono(roh, art, kan, bits), (art, kan, rate, bits, ab)


def huelle(x, rate, ms=10):
    h = int(rate * ms / 1000)
    n = len(x) // h
    return np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(axis=1) + 1e-12), h


def einsaetze(x, rate):
    """Stellen, an denen etwas Neues beginnt (Energie springt hoch) – in Abtastwerten"""
    e, h = huelle(x, rate)
    db = 20 * np.log10(e / (e.max() + 1e-12) + 1e-9)
    raus, zuletzt = [], -99
    for i in range(1, len(db)):
        vor = db[max(0, i - 6):i].min()
        if db[i] > -32 and db[i] - vor > 7 and i - zuletzt >= 8:
            # zurück bis dorthin, wo der Anstieg beginnt
            j = i
            while j > 0 and db[j - 1] < db[j] - 1.5 and i - j < 4:
                j -= 1
            raus.append(j * h)
            zuletzt = i
    return raus


def stille_weg(x, rate, db=-45):
    e, h = huelle(x, rate, 5)
    laut = np.nonzero(e > e.max() * 10 ** (db / 20))[0]
    if not len(laut):
        return 0, len(x)
    return max(0, laut[0] * h - int(0.003 * rate)), min(len(x), (laut[-1] + 2) * h)


def schwerpunkt(x, rate):
    s = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    f = np.fft.rfftfreq(len(x), 1 / rate)
    return float((f * s).sum() / (s.sum() + 1e-12))


def schnitte(x, rate, hoechstens, kurz, lang):
    """Die besten Stücke eines Loops: laut, klar begrenzt, untereinander verschieden. → [(von, bis)]"""
    on = einsaetze(x, rate)
    if not on:
        return []
    on.append(len(x))
    kand = []
    spitze = np.abs(x).max() + 1e-9
    for a, b in zip(on, on[1:]):
        b = min(b, a + int(lang * rate))
        if b - a < kurz * rate:
            continue
        teil = x[a:b]
        if np.abs(teil).max() < 0.25 * spitze:
            continue
        # hinten abschneiden, was schon verklungen ist
        e, h = huelle(teil, rate, 5)
        da = np.nonzero(e > e.max() * 0.03)[0]
        b = a + min(len(teil), (da[-1] + 3) * h) if len(da) else b
        if b - a < kurz * rate:
            continue
        rms = float(np.sqrt((x[a:b] ** 2).mean()))
        kand.append((rms * (0.5 + min(1.5, (b - a) / rate / 0.3)), a, b, schwerpunkt(x[a:b], rate)))    # lieber ganze Gesten als Splitter
    kand.sort(reverse=True)
    wahl = []
    for _, a, b, sp in kand:
        if any(abs(np.log2((sp + 1) / (s2 + 1))) < 0.12 and abs((b - a) - (b2 - a2)) < 0.2 * (b2 - a2) for a2, b2, s2 in wahl):
            continue
        wahl.append((a, b, sp))
        if len(wahl) >= hoechstens:
            break
    return sorted((a, b) for a, b, _ in wahl)


def hoch(x, rate, ab_hz):
    """alles unter ab_hz wegnehmen (für die Suche nach Hats und Percussion in einem Muster mit Kick)"""
    s = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / rate)
    s[f < ab_hz] = 0
    return np.fft.irfft(s, len(x))


def tief_anteil(x, rate, bis_hz=200):
    s = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / rate)
    return float(s[f < bis_hz].sum() / (s.sum() + 1e-12))


def bestes_fenster(x, rate, sek):
    n = int(sek * rate)
    if len(x) <= n:
        return 0, len(x)
    k = np.cumsum(x ** 2)
    schritt = int(0.25 * rate)
    beste = max(range(0, len(x) - n, schritt), key=lambda i: k[i + n] - k[i])
    return beste, beste + n


# Welche Datei wird was?  (Muster im Dateinamen, Gruppe/Familie, Art des Schnitts, wie viele)
REGELN = [
    (r"stem|bassline|bass fill|bassmaster|master drum|- master|unmaster|the .nd", None, None, 0),
    (r"kickshot", "kick Zen", "ganz", 1),
    (r"bass ?shot", "bass Zen Shot", "ganz", 1),
    (r"voice riser|riser|buildup", "fx Zen Aufbau", "ganz", 1),
    (r"little sweetie|shut up|boom vocal", "psy Zen Stimme", "ganz", 1),
    (r"conga", "perc Zen Conga", "stücke", 4),
    (r"fill", "perc Zen Fill", "stücke", 2),
    (r"top pattern|drum pattern|drum chatter", "TROMMEL", "stücke", 3),
    (r"ambience|choir|harmony peace|witchy|strings|piano|melody|wroow", "atmo Zen", "fenster", 1),
    (r"sequence", "psy Zen Seq", "stücke", 3),
    (r"creepy fx loop", "psy Zen FX", "stücke", 3),
    (r"\bfx\b|tearing|beastscream|moving dead|drop wobbles", "psy Zen FX", "ganz", 1),
    (r"lead|wobble|acidline|blubber|growl|skeleton|\bxv\b|bells|^666 ", "psy Zen Lead", "stücke", 3),
]


def ordnung(pfad):
    """Reihenfolge, in der die Dateien drankommen (nach dem Dateinamen, Zahlen als Zahlen) – sie bestimmt die Nummern der Klänge"""
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", os.path.basename(pfad))]


def regel_fuer(pfad):
    kurzname = os.path.basename(pfad)[:-4].lower()
    return next((r for r in REGELN if re.search(r[0], kurzname)), None)


def gebraucht(pfad):
    """Wird aus dieser Datei überhaupt etwas geschnitten? (für das Vermessen über die Zentrale: nur diese Dateien müssen zum Gerät)"""
    r = regel_fuer(pfad)
    return pfad.lower().endswith(".wav") and r is not None and r[1] is not None


class Rezept:
    """Datei für Datei (in der Reihenfolge von ordnung()) zu einem Rezept: nimm() je Datei, am Ende fertig()."""

    def __init__(self, sha=""):
        self.sha, self.klaenge, self.merkmale, self.zaehler, self.ausgelassen = sha, [], {}, {}, []

    def nimm(self, rel, pfad):
        """rel = Name im Pack (so steht er im Rezept), pfad = wo die Datei gerade liegt. → die neuen Einträge"""
        import zlib
        klaenge, merkmale, zaehler, ausgelassen = self.klaenge, self.merkmale, self.zaehler, self.ausgelassen
        kurzname = os.path.basename(rel)[:-4].lower()
        regel = regel_fuer(rel)
        if regel is None or regel[1] is None:
            ausgelassen.append(os.path.basename(rel))
            return []
        _, familie, art, anzahl = regel
        try:
            x, (wart, kan, rate, bits, ab) = lesen(pfad)
        except (ValueError, OSError) as e:
            ausgelassen.append(f"{os.path.basename(rel)} ({e})")
            return []
        if len(x) < rate * 0.05 or np.abs(x).max() < 1e-4:
            return []
        if familie == "psy Zen Lead" and kurzname.startswith("666 ") and tief_anteil(x[:rate * 8], rate, 150) > 0.1:
            ausgelassen.append(os.path.basename(rel) + " (mit Bass/Kick)")
            return []
        if art == "ganz":
            a, b = stille_weg(x, rate)
            if familie.startswith("fx") and (b - a) / rate > 9.0:      # langer Aufbau: die letzten acht Sekunden bis zum Höhepunkt
                stuecke = [(b - int(8.0 * rate), b)]
            elif (b - a) / rate > 4.5:
                stuecke = schnitte(x, rate, 3, 0.15, 1.5)
            else:
                stuecke = [(a, b)]
        elif art == "fenster":
            stuecke = [bestes_fenster(x, rate, 6.0)]
        elif familie == "TROMMEL":                         # nur was ohne Kick und Bass dasteht
            xh = hoch(x, rate, 900)
            stuecke = [(a, b) for a, b in schnitte(xh, rate, anzahl * 3, 0.03, 0.35) if tief_anteil(x[a:b], rate) < 0.3][:anzahl]
        elif familie.startswith("perc"):
            stuecke = schnitte(x, rate, anzahl, 0.05, 0.6)
        else:
            stuecke = schnitte(x, rate, anzahl, 0.15, 0.9)
        rahmen = kan * bits // 8
        neu = []
        with open(pfad, "rb") as f:
            for a, b in stuecke:
                teil = x[a:b].copy()
                ein = 0.4 if art == "fenster" else (0.3 if (familie.startswith("fx") and (b - a) / rate > 7.9) else 0.002)
                aus = 0.9 if art == "fenster" else min(0.03, (b - a) / rate / 4)
                ne, na = int(ein * rate), int(aus * rate)
                teil[:ne] *= np.linspace(0, 1, ne)
                teil[len(teil) - na:] *= np.linspace(1, 0, na)
                teil = teil / (np.abs(teil).max() + 1e-12) * 0.89          # so laut legt das Gerät ihn ab (pack.SPITZE)
                # in der Rate der Maschine messen
                n48 = int(len(teil) * SR / rate)
                mess = klang_messen.messen(np.interp(np.arange(n48) * (len(teil) - 1) / max(1, n48 - 1), np.arange(len(teil)), teil),
                                           tonal=familie != "TROMMEL" and klang_messen.ist_tonal("frei/" + familie))
                fam = familie
                if familie == "TROMMEL":                           # helle kurze Schläge sind Hats, der Rest Percussion
                    fam = "hat Zen" if (mess["hell"] > 5500 and mess["lang"] < 0.2) else "perc Zen"
                zaehler[fam] = zaehler.get(fam, 0) + 1
                name = f"{fam} {zaehler[fam]}"
                f.seek(int(ab + a * rahmen))
                # „crc“: Prüfzahl der rohen Bytes – so merkt das Gerät, wenn jemand eine andere Fassung der Datei erwischt hat
                eintrag = {"name": name, "quelle": rel.replace(os.sep, "/"), "ab": int(ab + a * rahmen), "bytes": int((b - a) * rahmen),
                           "art": wart, "kan": kan, "rate": rate, "bits": bits, "ein": ein, "aus": round(aus, 4),
                           "crc": zlib.crc32(f.read(int((b - a) * rahmen))) & 0xFFFFFFFF}
                klaenge.append(eintrag)
                neu.append(eintrag)
                merkmale["frei/" + name] = mess
        return neu

    def fertig(self):
        return {"stand": 2, "sha": self.sha, "klaenge": self.klaenge, "merkmale": self.merkmale}


def main():
    ordner, sha = sys.argv[1], sys.argv[2]
    dateien = []
    for wurzel, _, namen in os.walk(ordner):
        if ".git" in wurzel.split(os.sep):
            continue
        dateien += [os.path.join(wurzel, n) for n in namen if n.lower().endswith(".wav")]
    r = Rezept(sha)
    for pfad in sorted(dateien, key=ordnung):
        r.nimm(os.path.relpath(pfad, ordner), pfad)
    with open(ZIEL, "w", encoding="utf-8") as f:
        json.dump(r.fertig(), f, ensure_ascii=False, indent=0, allow_nan=False)
    print(len(r.klaenge), "Klänge im Rezept ·", {k: v for k, v in sorted(r.zaehler.items())})
    print("zu holen:", round(sum(k["bytes"] for k in r.klaenge) / 1e6, 1), "MB · ausgelassen:", len(r.ausgelassen))
    return r.ausgelassen


if __name__ == "__main__":
    for a_ in main()[:60]:
        print("  –", a_)
