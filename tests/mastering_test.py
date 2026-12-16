#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mastering-Test ohne JACK (Offline-Rendern über den echten Kern):
  • Begrenzer: nie über −1 dBFS, auch nicht zwischen den Werten (vierfach überabgetastet geschätzt)
  • Lautheit nach dem Einschwingen ±1 LU am Ziel (Zuhause −14, Auftritt −12, Club −9) – gemessen nach ITU-R BS.1770
  • kein Gleichanteil, unter 120 Hz mono, keine NaN, keine winzigen Zahlen (Denormals)
  • Ein-/Ausschalten knackfrei (kein Sprung größer als im Signal selbst), Stilwechsel morpht (kein Sprung)
  • Profile: Feld „mastering“ im Stil-Profil gewinnt, sonst nach dem Stil-Namen; einfache Stufe bei Last
  • Rechenlast: Kern mit und ohne Mastering (nur der Kern, Blöcke zu 128 Werten wie auf dem Zynthian)
Aufruf: python3 tests/mastering_test.py [ordner-für-hörproben]   (mit Ordner: je Stil 30 s vorher/nachher als WAV)"""
import os
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-master-")
os.environ.setdefault("TM_DATEN", TMP)
os.environ["TM_TON_SHM"] = os.path.join(TMP, "zustand")

import numpy as np  # noqa: E402
from scipy import signal  # noqa: E402

import generator  # noqa: E402
import klang  # noqa: E402
import maschine  # noqa: E402
import mastering  # noqa: E402
import modell  # noqa: E402

RATE, BLOCK = 48000, 128
VORRAT = {}
fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


def neue_maschine():
    m = maschine.Maschine()
    m.rate, m.block = RATE, BLOCK
    m.kern = maschine.Kern(RATE)
    m.kern.je_block = 1 << 30
    if not VORRAT:
        for i in range(len(klang.NAMEN)):
            VORRAT[i] = klang.wav_lesen(klang.pfad(maschine.DATEN, i), RATE)
        for name in klang.frei_liste():
            VORRAT[klang.frei_slot(name)] = klang.wav_lesen(klang.frei_pfad(name), RATE)
    for slot, daten in VORRAT.items():
        m.kern.sample_setzen(slot, daten)
    return m


def track(m, stil, saat=5, muster=2):
    p = generator.erzeugen(stil, saat=saat)
    for b in modell.befehle(p):
        m.befehl(b)
    m.befehl({"c": "muster", "m": muster})
    m.befehl({"c": "play", "an": 1})
    return p


def master(m, e, stil, stufe=1):
    m.befehl({"c": "master", "w": mastering.werte(e, stil, stufe)})


def rechnen(m, sek, zeit=None, jeder=None):
    """sek Sekunden rechnen; zeit: Liste, in die die reine Kern-Zeit kommt; jeder(i, m): vor jedem Block"""
    n = int(sek * RATE / BLOCK)
    aus = np.zeros((n * BLOCK, 2), np.float32)
    a, b = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)
    L, k = m.kern.lib, m.kern
    import ctypes
    mi, mo, nmo = ctypes.addressof(k.mi), ctypes.addressof(k.mo), ctypes.addressof(k.nmo)
    for i in range(n):
        if jeder:
            jeder(i, m)
        while m.kern.q:                                         # Befehle wie im Ton-Rückruf, aber nicht mitgemessen
            f, args = m.kern.q.popleft()
            f(*args)
        t0 = time.perf_counter()
        L.tm_process(BLOCK, None, None, a.ctypes.data, b.ctypes.data, mi, 0, mo, nmo, 256)
        if zeit is not None:
            zeit.append(time.perf_counter() - t0)
        aus[i * BLOCK:(i + 1) * BLOCK, 0] = a
        aus[i * BLOCK:(i + 1) * BLOCK, 1] = b
    return aus


# ---- Messen nach ITU-R BS.1770 (unabhängig vom Kern: eigene Filter aus den Normwerten für 48 kHz) ----
K1 = ([1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585])
K2 = ([1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621])


def lufs_integriert(x):
    y = signal.lfilter(*K2, signal.lfilter(*K1, x, axis=0), axis=0)
    blk, hop = int(0.4 * RATE), int(0.1 * RATE)
    z = np.array([np.mean(np.sum(y[i:i + blk] ** 2, axis=1)) for i in range(0, len(y) - blk + 1, hop)])
    lk = -0.691 + 10 * np.log10(z + 1e-12)
    z = z[lk > -70]
    if not len(z):
        return -70.0
    rel = -0.691 + 10 * np.log10(np.mean(z)) - 10
    z = z[-0.691 + 10 * np.log10(z) > rel]
    return float(-0.691 + 10 * np.log10(np.mean(z)))


def true_peak_db(x):
    o = signal.resample_poly(x, 4, 1, axis=0)
    return float(20 * np.log10(max(np.max(np.abs(o)), np.max(np.abs(x))) + 1e-12))


def db(x):
    return float(20 * np.log10(np.max(np.abs(x)) + 1e-12))


def wav_raus(pfad, x):
    import wave
    with wave.open(pfad, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


print("Klänge bauen", flush=True)
klang.werk_bauen(maschine.DATEN, RATE)
HOERPROBEN = sys.argv[1] if len(sys.argv) > 1 else None
EINST = {"master_an": True, "master_laut": "auftritt", "master_waerme": 0.5, "master_breite": 0.5}

print("Profile")
pruef(mastering.profil_fuer("Dub") == "Dub" and mastering.profil_fuer("Psycore") == "Straff" and mastering.profil_fuer("Hi-Tech") == "Hart"
      and mastering.profil_fuer("Downtempo") == "Satt" and mastering.profil_fuer("Ambient-Techno") == "Weit", "Zuordnung nach dem Stil-Namen")
_alt = generator.STILE["Techno"].get("mastering")
generator.STILE["Techno"]["mastering"] = "warm"
pruef(mastering.profil_fuer("Techno") == "Dub", "Feld „mastering“ im Stil-Profil gewinnt (auch als Beschreibung wie „warm“)")
generator.STILE["Techno"]["mastering"] = "Gibt-es-nicht"
pruef(mastering.profil_fuer("Techno") == "Druck", "unbekannter Profilname → Zuordnung nach dem Stil-Namen")
if _alt is None:
    generator.STILE["Techno"].pop("mastering")
else:
    generator.STILE["Techno"]["mastering"] = _alt
pruef(all(mastering.profil_fuer(s) in mastering.PROFILE for s in generator.STIL_NAMEN), "jeder Stil hat ein Profil")
pruef(all(mastering.PROFILE[mastering.profil_fuer(s)]["duck"] == 0 for s in ("Ambient-Techno", "Dub-Techno")), "ruhige Ambient-Stile: kein Kick-Ducking")
pruef(mastering.einstellung({})[:2] == (True, "auftritt"), "Standard: an, Lautheit „Auftritt“")

STILE = [("Tekk", 5), ("Dub", 3), ("Psycore", 4), ("Downtempo", 2), ("Hi-Tech", 6)]
lasten = {}
for stil, saat in STILE:
    print(f"Stil {stil}", flush=True)
    # vorher (ohne Mastering – so wie bisher) und nachher, gleicher Track, gleiche Saat
    m = neue_maschine()
    track(m, stil, saat)
    t_aus = []
    roh = rechnen(m, 30, t_aus)
    m = neue_maschine()
    track(m, stil, saat)
    master(m, EINST, stil)
    t_an = []
    x = rechnen(m, 30, t_an)
    lasten[stil] = (sum(t_aus) / 30, sum(t_an) / 30)
    pruef(np.isfinite(x).all(), "keine NaN")
    nz = np.abs(x[(x != 0)])
    pruef(not np.any(nz < 1.2e-38), "keine winzigen Zahlen (Denormals)")
    sp = db(x)
    tp = true_peak_db(x)
    pruef(sp <= -1.0 and tp <= -1.0, f"Spitze {sp:.2f} dBFS, zwischen den Werten (4×) {tp:.2f} dBTP – nie über −1")
    L = lufs_integriert(x[RATE * 12:])
    pruef(abs(L - (-12.0)) <= 1.0, f"Lautheit nach dem Einschwingen {L:.2f} LUFS (Ziel −12 ±1)")
    dc = float(np.max(np.abs(np.mean(x[RATE * 5:], axis=0))))
    pruef(dc < 0.002, f"kein Gleichanteil ({dc:.5f})")
    tief = signal.sosfilt(signal.butter(4, 120, "low", fs=RATE, output="sos"), x[RATE * 5:], axis=0)
    mid, side = 0.5 * (tief[:, 0] + tief[:, 1]), 0.5 * (tief[:, 0] - tief[:, 1])
    mono_db = 10 * np.log10((np.mean(side ** 2) + 1e-12) / (np.mean(mid ** 2) + 1e-12))
    pruef(mono_db < -18, f"unter 120 Hz mono: Seite {mono_db:.1f} dB unter der Mitte")
    lr = lufs_integriert(roh[RATE * 12:])
    print(f"    vorher {lr:.1f} LUFS / Spitze {db(roh):.1f} dBFS / TP {true_peak_db(roh):.1f} dBTP  →  nachher {L:.1f} LUFS / {sp:.1f} dBFS / TP {tp:.1f} dBTP · "
          f"Kern-Last {lasten[stil][0] * 100:.2f} % → {lasten[stil][1] * 100:.2f} %", flush=True)
    z = m.kern.zustand()
    print(f"    Anzeige: {mastering.mess_text(list(z) + [0] * 8)}  · Verstärkung {z[48]:.1f} dB · Bänder bis {z[49]:.1f} dB")
    if HOERPROBEN:
        os.makedirs(HOERPROBEN, exist_ok=True)
        n_ = stil.lower().replace(" ", "-")
        wav_raus(os.path.join(HOERPROBEN, f"{n_}-1-vorher.wav"), roh)
        wav_raus(os.path.join(HOERPROBEN, f"{n_}-2-nachher.wav"), x)
        m = neue_maschine()                                     # zum fairen Vergleich: gleich laut wie vorher (Club −9)
        track(m, stil, saat)
        master(m, dict(EINST, master_laut="club"), stil)
        wav_raus(os.path.join(HOERPROBEN, f"{n_}-3-nachher-club.wav"), rechnen(m, 30))

print("Lautheit: Zuhause −14 und Club −9")
# Gemessen wird der Wert NACH dem Einschwingen. Wie lange das dauert, hängt am Material: Die lange Eingangs-Lautheit folgt
# nach oben langsam (ab 1.49, damit ein leiser Teil leise bleibt), und bei einem sparsamen, hypnotischen Track – seit 1.59
# würfelt der Charakter solche absichtlich – braucht sie länger. Gemessen an Techno Saat 8 („Sog“, 130 BPM): ab Sekunde 12
# erst −10,0 LUFS, ab Sekunde 25 schon −9,7 (alle anderen geprüften Tracks liegen von Anfang an auf −9,0 ± 0,15). Darum
# rechnet dieser Test 42 Sekunden und misst ab Sekunde 24 – sonst misst er das Einschwingen statt des Ergebnisses.
for laut, ziel in (("zuhause", -14.0), ("club", -9.0)):
    m = neue_maschine()
    track(m, "Techno", 8)
    master(m, dict(EINST, master_laut=laut), "Techno")
    x = rechnen(m, 42)
    L = lufs_integriert(x[RATE * 24:])
    pruef(abs(L - ziel) <= 1.0 and true_peak_db(x) <= -1.0, f"{laut}: {L:.2f} LUFS (Ziel {ziel:.0f} ±1), {true_peak_db(x):.2f} dBTP")

print("Gesamt-Lautstärke wirkt HINTER dem Mastering (1.23: bei 4 % so laut wie bei 80 % – der Lautheits-Ausgleich hob sie auf)")
_l = {}
for vol in (0.8, 0.04):
    m = neue_maschine()
    track(m, "Techno", 8)
    master(m, dict(EINST, master_laut="club"), "Techno")
    m.befehl({"c": "g", "k": "vol", "v": vol})
    x = rechnen(m, 20)
    _l[vol] = lufs_integriert(x[RATE * 10:])
_soll = 20 * np.log10(0.04 / 0.8)
pruef(abs((_l[0.04] - _l[0.8]) - _soll) <= 1.5,
      f"4 % ist {_l[0.04] - _l[0.8]:.1f} dB leiser als 80 % (soll {_soll:.1f} dB) · {_l[0.8]:.1f} / {_l[0.04]:.1f} LUFS")

print("Club −9 über mehrere Stile und Saaten: nie über −1 dBTP (Reserve: Decke −1,4 dBTP)")
_tp = []
for stil, saat in (("Tekk", 8), ("Techno", 5), ("Glitch-Hop", 11), ("Psy-Bounce", 5), ("Hardtekk", 11), ("Dubstep", 23)):
    m = neue_maschine()
    track(m, stil, saat)
    master(m, dict(EINST, master_laut="club"), stil)
    _tp.append((true_peak_db(rechnen(m, 15)), stil, saat))
pruef(max(_tp)[0] <= -1.0, "höchster True-Peak " + " · ".join(f"{s_} {sa_}: {v_:.2f}" for v_, s_, sa_ in sorted(_tp, reverse=True)[:3]))

print("Ein-/Ausschalten knackfrei, Stilwechsel morpht")


def spruenge(x):
    """größter Sprung von Wert zu Wert, bezogen auf den typischen Sprung im Signal"""
    d = np.max(np.abs(np.diff(x, axis=0)), axis=1)
    return d


m = neue_maschine()
track(m, "Psytrance", 2)
master(m, dict(EINST, master_an=False), "Psytrance")
wechsel_bloecke = {int(8 * RATE / BLOCK): True, int(12 * RATE / BLOCK): False, int(16 * RATE / BLOCK): True, int(17 * RATE / BLOCK): False,
                   int(17.05 * RATE / BLOCK): True}


def schalten(i, m_):
    if i in wechsel_bloecke:
        master(m_, dict(EINST, master_an=wechsel_bloecke[i]), "Psytrance")
    if i == int(20 * RATE / BLOCK):
        master(m_, EINST, "Dub")                           # Profil springt – der Kern lässt es gleiten


x = rechnen(m, 24, jeder=schalten)
d = spruenge(x)
ruhig = float(np.percentile(d[RATE * 2:int(7.5 * RATE)], 99.9))
# (ab 1.15) zum Vergleich derselbe Lauf ohne Umschalten: ein Schlag der Musik, der zufällig in das Fenster fällt, ist kein Knacks –
# geprüft wird, ob das Umschalten einen Sprung ERZEUGT, der ohne Umschalten nicht da wäre
m = neue_maschine()
track(m, "Psytrance", 2)
master(m, dict(EINST, master_an=False), "Psytrance")
d0 = spruenge(rechnen(m, 24))
um, um0 = [], []
for t_ in (8, 12, 16, 17, 17.05, 20):
    a_ = int(t_ * RATE)
    um.append(float(np.max(d[a_:a_ + int(0.15 * RATE)])))
    um0.append(float(np.max(d0[a_:a_ + int(0.15 * RATE)])))
grenze = 1.5 * max(ruhig, float(np.percentile(d[RATE * 2:], 99.9)))
pruef(all(u <= max(grenze, 1.1 * u0) for u, u0 in zip(um, um0)) and np.isfinite(x).all(),
      f"Umschalten: größter Sprung {max(um):.3f} (im Lauf sonst bis {ruhig:.3f}, ohne Umschalten an denselben Stellen bis {max(um0):.3f}) – "
      "auch beim schnellen Hin und Her")

print("Einfache Stufe (bei Last): blendet über, Grenzen halten")
m = neue_maschine()
track(m, "Hi-Tech", 3)
master(m, EINST, "Hi-Tech")


def stufe(i, m_):
    if i == int(10 * RATE / BLOCK):
        master(m_, EINST, "Hi-Tech", stufe=0)


t_e = []
x = rechnen(m, 20, t_e, jeder=stufe)
d = spruenge(x)
a_ = int(10 * RATE)
pruef(float(np.max(d[a_:a_ + int(0.1 * RATE)])) <= 1.5 * float(np.percentile(d[RATE * 2:], 99.95)), "Wechsel auf die einfache Stufe ohne Sprung")
pruef(true_peak_db(x) <= -1.0 and m.kern.zustand()[47] < 0.01, f"einfache Stufe: {true_peak_db(x):.2f} dBTP, Stufe gemeldet")
t_einfach = sum(t_e[int(11 * RATE / BLOCK):]) / 9

print("Stille: keine winzigen Zahlen, kein Rauschen, Rechenzeit klein")
m = neue_maschine()
master(m, EINST, "Tekk")
x = rechnen(m, 5)
pruef(np.max(np.abs(x)) < 1e-6 and not np.any((x != 0) & (np.abs(x) < 1.2e-38)), "Stille bleibt Stille")

print("Rechenlast (nur der Kern, Blöcke zu 128 Werten, auf diesem Rechner)")
mehr = [(a_ - b_) for b_, a_ in lasten.values()]
for stil, (o_, a_) in lasten.items():
    print(f"    {stil:10s} ohne {o_ * 100:5.2f} %  mit {a_ * 100:5.2f} %  (+{(a_ - o_) * 100:.2f} Prozentpunkte)")
mittel = sum(mehr) / len(mehr)
print(f"    Mehrlast im Mittel +{mittel * 100:.2f} Prozentpunkte eines Kerns · einfache Stufe (Hi-Tech) {t_einfach * 100:.2f} %")
pruef(max(a_ for _, a_ in lasten.values()) < 0.25, "Kern mit Mastering unter 25 % eines Kerns (wie im Kern-Test)")
pruef(mittel < 0.06, f"Mehrlast durchs Mastering klein ({mittel * 100:.2f} Prozentpunkte)")

print()
if fehler:
    print(f"{len(fehler)} Fehler:")
    for f_ in fehler:
        print("  -", f_)
    sys.exit(1)
print("Mastering: alles in Ordnung")
