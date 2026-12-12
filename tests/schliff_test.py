#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Feinschliff (ab 1.39) am Klang-Kern und im Würfel: ein gemeinsamer Raum (Vorverzögerung, Hochpass, Ducking, Anteil), Breite je
Rolle (mono-fest, Mono-Wächter), Leben in den Drums (fester Zufall je Saat), die Einstellungen im Menü, die Mischregeln des
Würfels – und dass das alles den Kern kaum mehr Rechenzeit kostet.

  python3 tests/schliff_test.py"""
import json
import os
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
sys.path.insert(0, WURZEL)
TMP = tempfile.mkdtemp(prefix="tm-schliff-")
os.environ["TM_DATEN"] = TMP
os.environ.update(TM_TON_SHM=TMP + "/zustand", TM_UI_SOCK=TMP + "/ui", TM_TON_SOCK=TMP + "/ton")

import numpy as np  # noqa: E402

import generator  # noqa: E402
import klang  # noqa: E402
import maschine  # noqa: E402
import mastering as MA  # noqa: E402
import modell as M  # noqa: E402
import schliff  # noqa: E402

SR, BLOCK = 48000, 256
fehler = []


def pruefe(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


klang.werk_bauen(TMP, SR)
WERK = {n: klang.wav_lesen(klang.pfad(TMP, i), SR) for i, n in enumerate(klang.NAMEN)}


def kern(master=None, an=0.0):
    k = maschine.Kern(SR)
    k.lib.tm_master.restype = None
    k.lib.tm_master_get.argtypes = [__import__("ctypes").c_int]
    k.lib.tm_master_get.restype = __import__("ctypes").c_float
    k.lib.tm_hall_energie.restype = __import__("ctypes").c_double
    for i, n in enumerate(klang.NAMEN):
        k.sample_setzen(i, WERK[n])
    werte = {MA.RAUM: 1.0, MA.RVOR: 0.0, MA.RHP: 0.0, MA.RDUCK: 0.0, MA.BR_DRUMS: 0.0, MA.BR_MUSIK: 0.0, MA.BR_FX: 0.0, MA.DLEBEN: 0.0, MA.DZEIT: 0.0,
             MA.SAAT: 1.0, MA.BREITE: 0.5}
    werte.update(master or {})
    for nr, v in werte.items():
        k.befehl(k.lib.tm_master, int(nr), float(v))
    k.befehl(k.lib.tm_master, MA.AN, float(an))
    return k


def spur(k, t, name, **p):
    werte = dict(typ=0, sample=klang.NAMEN.index(name), vol=0.8, rev=0.0, dly=0.0, pan=0.0, decay=1.0, cut=1.0)
    werte.update(p)
    for key, v in werte.items():
        k.befehl(k.lib.tm_set_p, t, M.PI[key], float(v))


def muster(k, schritte, laenge=16):
    """schritte: {Spur: {Schritt: Anschlagstärke}}"""
    k.befehl(k.lib.tm_set_len, 0, laenge)
    for t in range(8):
        d = bytearray(7 * M.NSTEP)
        for pos, vel in (schritte.get(t) or {}).items():
            d[7 * pos:7 * pos + 7] = bytes([1, vel, 0, 1, 100, 1, 0])
        k.befehl(k.lib.tm_set_steps, 0, t, bytes(d))


def laufen(k, sek, play=True, vorlauf=0.0):
    a, b = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)
    for _ in range(int(vorlauf * SR / BLOCK)):
        k.block(BLOCK, None, None, a, b, [])
    if play:
        k.befehl(k.lib.tm_play, 1)
    n = int(sek * SR / BLOCK)
    aus = np.zeros((n * BLOCK, 2), np.float32)
    zeit = []
    for i in range(n):
        t0 = time.perf_counter()
        k.block(BLOCK, None, None, a, b, [])
        zeit.append(time.perf_counter() - t0)
        aus[i * BLOCK:(i + 1) * BLOCK, 0], aus[i * BLOCK:(i + 1) * BLOCK, 1] = a, b
    return aus, np.array(zeit)


def band(x, lo, hi):
    S = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return float(S[(f >= lo) & (f < hi)].sum())


# ---------------------------------------------------------------------------------------------------------
print("Kern: die neuen Werte (Grundwerte, Grenzen, alte Projekte laufen ohne sie)")
k = maschine.Kern(SR)
k.lib.tm_master_get.argtypes = [__import__("ctypes").c_int]
k.lib.tm_master_get.restype = __import__("ctypes").c_float
grund = [round(k.lib.tm_master_get(i), 3) for i in range(MA.RAUM, MA.SAAT + 1)]
pruefe(grund[0] == 1.0 and 5 <= grund[1] <= 30 and 100 <= grund[2] <= 300 and grund[7] == 0.5, f"Grundwerte ohne jeden Befehl: {grund}")
k.lib.tm_master(MA.RAUM, 99.0)
k.lib.tm_master(MA.RVOR, 9999.0)
k.lib.tm_master(MA.BR_FX, float("nan"))
pruefe(k.lib.tm_master_get(MA.RVOR) == 120.0, "vor dem ersten Einschalten gelten Werte sofort (kein Morphen vom Grundwert)")
a_, b_ = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)
k.lib.tm_master(MA.AN, 1.0)
k.lib.tm_master(MA.RVOR, 40.0)
for _ in range(40):
    k.block(BLOCK, None, None, a_, b_, [])
mitte = k.lib.tm_master_get(MA.RVOR)
for _ in range(1200):
    k.block(BLOCK, None, None, a_, b_, [])
pruefe(40.0 < mitte < 120.0 and abs(k.lib.tm_master_get(MA.RVOR) - 40.0) < 0.5, f"danach gleiten sie (nach 0,2 s bei {mitte:.0f} ms, am Ende bei 40 ms) – kein Sprung, kein Knacks")
pruefe(k.lib.tm_master_get(MA.RAUM) <= 2.0 and k.lib.tm_master_get(MA.RVOR) <= 120.0 and k.lib.tm_master_get(MA.BR_FX) == k.lib.tm_master_get(MA.BR_FX),
       "unsinnige Werte werden begrenzt, NaN bleibt draußen")

# ---------------------------------------------------------------------------------------------------------
print("Raum: Vorverzögerung, Hochpass im Rückweg, Ducking durch die Kick, Anteil")


def hall_probe(master, kick=False, klangname="snare/Snare", sek=1.5):
    """Ein Schlag mit viel Hall, von Hand angeschlagen (die Maschine steht – so schweigt auch die Lückenfahne); mit kick: vier
    Kicks dazu. → (Ton, Energie des Hall-Rückwegs)"""
    k = kern(master)
    spur(k, 1, klangname, rev=0.8, vol=0.8)
    spur(k, 0, "kick/Tekk Hart", vol=0.9)
    a, b = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)
    n = int(sek * SR / BLOCK)
    aus = np.zeros((n * BLOCK, 2), np.float32)
    k.befehl(k.lib.tm_trigger, 1, 0, 120)
    for i in range(n):
        if kick and i % int(0.25 * SR / BLOCK) == 0:
            k.befehl(k.lib.tm_trigger, 0, 0, 120)
        k.block(BLOCK, None, None, a, b, [])
        aus[i * BLOCK:(i + 1) * BLOCK, 0], aus[i * BLOCK:(i + 1) * BLOCK, 1] = a, b
    return aus, k.lib.tm_hall_energie()


def trocken(klangname="snare/Snare", sek=1.5):
    return hall_probe({MA.RAUM: 0.0}, klangname=klangname, sek=sek)[0]


tr = trocken()
x0, _ = hall_probe({MA.RVOR: 0.0})
x60, _ = hall_probe({MA.RVOR: 60.0})
h0, h60 = (x0 - tr)[:, 0], (x60 - tr)[:, 0]


def einsatz(h):
    huell = np.abs(h)
    return int(np.argmax(huell > 0.02 * huell.max())) / SR * 1000


pruefe(np.abs(tr[int(0.6 * SR):]).max() < 1e-4 and hall_probe({MA.RAUM: 0.0})[1] == 0.0, "Raum 0: kein Hall (der Klang endet trocken)")
pruefe(np.abs(h0).max() > 0.01, "Raum 1: der Hall ist da")
d_ms = einsatz(h60) - einsatz(h0)
pruefe(55 <= d_ms <= 65, f"Vorverzögerung 60 ms: der Hall setzt {d_ms:.1f} ms später ein")
t_ = np.arange(int(0.25 * SR)) / SR
tief = (np.sin(2 * np.pi * 90 * t_) * np.exp(-t_ / 0.08) * 0.8).astype(np.float32)
WERK["perc/Tom"] = WERK.get("perc/Tom", tief)
tom = next((n for n in klang.NAMEN if n.startswith("perc/")), "snare/Snare")
alt_tom = WERK[tom]
WERK[tom] = np.concatenate([tief, np.zeros(2, np.float32)])
tr_t = trocken(tom)
ohne = (hall_probe({MA.RHP: 0.0}, klangname=tom)[0] - tr_t)[:, 0]
mit = (hall_probe({MA.RHP: 300.0}, klangname=tom)[0] - tr_t)[:, 0]
WERK[tom] = alt_tom
db = 10 * np.log10(band(mit, 40, 140) / band(ohne, 40, 140))
pruefe(db < -12, f"Hochpass 300 Hz im Rückweg: ein tiefer Ton (90 Hz) kommt {db:.1f} dB leiser aus dem Hall – kein Mulm")
_, e_ohne = hall_probe({MA.RDUCK: 0.0}, kick=True)
_, e_mit = hall_probe({MA.RDUCK: 0.8}, kick=True)
pruefe(e_mit < 0.85 * e_ohne, f"Ducking: unter der Kick weicht der Hall-Rückweg aus ({10 * np.log10(e_mit / e_ohne):.1f} dB)")
_, e2_ = hall_probe({MA.RAUM: 2.0})
_, e1_ = hall_probe({MA.RAUM: 1.0})
v = 10 * np.log10(e2_ / e1_)
pruefe(5.5 < v < 6.5, f"Anteil 2 = +6 dB ({v:.1f})")
xa = hall_probe({MA.RVOR: 20.0, MA.RHP: 200.0, MA.RDUCK: 0.5}, kick=True)[0]
pruefe(np.isfinite(xa).all() and np.abs(xa).max() <= 1.0, "alles endlich und in den Grenzen")

# ---------------------------------------------------------------------------------------------------------
print("Breite: Hats, Flächen, Effekte breit – in Mono ändert sich nichts, Kick und Bass bleiben mittig")


def breit_probe(master, an=0.0, spuren=None):
    k = kern(master, an)
    spur(k, 0, "kick/Tekk Hart", vol=0.9)
    spur(k, 2, "hat/Zu", vol=0.7)
    spur(k, 1, "snare/Snare", vol=0.7)
    muster(k, spuren or {0: {0: 120, 4: 120, 8: 120, 12: 120}, 2: {i: 100 for i in range(0, 16, 2)}, 1: {4: 110, 12: 110}})
    k.befehl(k.lib.tm_set_g, M.GI["bpm"], 130.0)
    return laufen(k, 2.0)[0]


schmal = breit_probe({MA.BR_DRUMS: 0.0})
breit = breit_probe({MA.BR_DRUMS: 0.6})
mono_d = np.abs((schmal[:, 0] + schmal[:, 1]) - (breit[:, 0] + breit[:, 1])).max()
seite_s = float(((schmal[:, 0] - schmal[:, 1]) ** 2).sum())
seite_b = float(((breit[:, 0] - breit[:, 1]) ** 2).sum())
pruefe(mono_d < 1e-5, f"die Mono-Summe ist mit und ohne Breite dieselbe (größter Unterschied {mono_d:.1e})")
pruefe(seite_b > 20 * (seite_s + 1e-12) and seite_b > 1e-3, f"mit Breite gibt es eine Seite (Energie links − rechts: {seite_s:.1e} → {seite_b:.1e})")
nur_kick = breit_probe({MA.BR_DRUMS: 0.9, MA.BR_MUSIK: 0.9, MA.BR_FX: 0.9}, spuren={0: {0: 120, 4: 120, 8: 120, 12: 120}})
pruefe(np.abs(nur_kick[:, 0] - nur_kick[:, 1]).max() < 1e-6, "die Kick allein bleibt genau in der Mitte – egal wie breit")
nur_hat = breit_probe({MA.BR_DRUMS: 0.6}, spuren={2: {i: 100 for i in range(0, 16, 2)}})
kor = float((nur_hat[:, 0] * nur_hat[:, 1]).sum() / np.sqrt((nur_hat[:, 0] ** 2).sum() * (nur_hat[:, 1] ** 2).sum()))
pruefe(0.3 < kor < 0.95, f"die Hats allein: breit, aber nicht gegenphasig (Korrelation {kor:.2f})")
tiefs = float(band(breit[:, 0] - breit[:, 1], 20, 120)) / (float(band(breit[:, 0] + breit[:, 1], 20, 120)) + 1e-12)
pruefe(tiefs < 0.01, f"unter 120 Hz bleibt alles mono (Seite {10 * np.log10(tiefs + 1e-12):.0f} dB unter der Mitte)")
# Mono-Wächter: alles auf Anschlag (Breite doppelt, Profil-Breite 1,6, viel Hall) – die Korrelation bleibt im Plus
k = kern({MA.BR_DRUMS: 0.9, MA.BR_MUSIK: 0.9, MA.BR_FX: 0.9, MA.BREITE: 1.0, MA.PBREITE: 1.6, MA.RAUM: 2.0}, an=1.0)
spur(k, 2, "hat/Zu", vol=0.9, rev=0.9)
spur(k, 3, "hat/Offen", vol=0.9, rev=0.9)
spur(k, 1, "snare/Snare", vol=0.6, rev=0.9)
muster(k, {2: {i: 100 for i in range(16)}, 3: {i: 100 for i in range(2, 16, 4)}, 1: {4: 110, 12: 110}})
x, _ = laufen(k, 6.0)
y = x[int(3.0 * SR):]
kor = float((y[:, 0] * y[:, 1]).sum() / np.sqrt((y[:, 0] ** 2).sum() * (y[:, 1] ** 2).sum()))
pruefe(kor >= 0.2, f"Mono-Wächter: selbst mit allem auf Anschlag bleibt die Korrelation bei {kor:.2f} (nie unter 0,2)")

# ---------------------------------------------------------------------------------------------------------
print("Leben in den Drums: kein Schlag wie der andere – und doch bei gleicher Saat immer gleich")


t_ = np.arange(9 * SR) / SR
BETT = np.concatenate([0.12 * np.sin(2 * np.pi * 220 * t_), np.zeros(2)]).astype(np.float32)   # ein leiser Dauerton: die Maschine ist nie still


def drum_probe(leben, saat=7, zeit=0.0, sek=4.0, mit_kick=True):
    """Achtel-Hats bei 120 BPM über einem leisen Dauerton (so bleibt die Lückenfahne aus) → nur die Höhen (über 3 kHz: die Hats)"""
    k = kern({MA.DLEBEN: leben, MA.SAAT: saat, MA.DZEIT: zeit})
    k.sample_setzen(900, BETT)
    spur(k, 2, "hat/Zu", vol=0.8)
    spur(k, 0, "kick/Tekk Hart", vol=0.9 if mit_kick else 0.0)
    spur(k, 6, "hat/Zu", vol=0.8, sample=900)
    muster(k, {2: {i: 100 for i in range(0, 64, 2)}, 0: {i: 120 for i in range(0, 64, 8)}, 6: {0: 100}}, 64)
    k.befehl(k.lib.tm_set_g, M.GI["bpm"], 120.0)
    x = laufen(k, sek)[0][:, 0].astype(np.float64)
    S = np.fft.rfft(x)
    S[np.fft.rfftfreq(len(x), 1 / SR) < 3000] = 0
    return np.fft.irfft(S, len(x))


def schlaege(x, raster=0.25, n=14):
    """Spitze, Einsatz (ms nach dem Raster) und Helligkeit je Schlag"""
    sp, ein, hell = [], [], []
    for i in range(1, n):
        a = int(i * raster * SR)
        teil = x[a - 240:a + int(0.1 * SR)]
        sp.append(float(np.abs(teil).max()))
        ein.append((int(np.argmax(np.abs(teil) > 0.25 * np.abs(teil).max())) - 240) / SR * 1000)
        hell.append(band(teil, 9000, 20000) / (band(teil, 3000, 20000) + 1e-12))
    return np.array(sp), np.array(ein), np.array(hell)


starr = drum_probe(0.0, mit_kick=False)
leb = drum_probe(0.5, mit_kick=False)
leb2 = drum_probe(0.5, mit_kick=False)
anders = drum_probe(0.5, saat=8, mit_kick=False)
s0, e0, h0_ = schlaege(starr)
s1, e1, h1_ = schlaege(leb)
pruefe(np.std(20 * np.log10(s0)) < 0.05, f"Leben aus: jeder Hat-Schlag gleich (Streuung {np.std(20 * np.log10(s0)):.3f} dB)")
st = float(np.std(20 * np.log10(s1)))
pruefe(0.1 < st < 1.5, f"Leben an: die Schläge streuen leicht ({st:.2f} dB) – kein Maschinengewehr, aber auch kein Wackeln")
pruefe(np.std(h1_) > 3 * np.std(h0_) + 1e-6, "… auch in der Klangfarbe (Höhen-Anteil wechselt)")
pruefe(np.array_equal(leb, leb2), "gleiche Saat = Wert für Wert derselbe Ton")
pruefe(np.array_equal(starr, drum_probe(0.0, mit_kick=False)), "… auch ohne Leben (ein frischer Kern beginnt immer gleich)")
pruefe(not np.array_equal(leb, anders), "andere Saat = anderer Verlauf")
def kick_probe(leben):
    k = kern({MA.DLEBEN: leben, MA.SAAT: 7, MA.DZEIT: 6.0})
    spur(k, 0, "kick/Tekk Hart", vol=0.9)
    spur(k, 4, "kick/Rund", vol=0.5, folgt=0)
    muster(k, {0: {i: 120 for i in range(0, 16, 4)}, 4: {i: 100 for i in range(2, 16, 4)}})
    k.befehl(k.lib.tm_set_g, M.GI["bpm"], 140.0)
    return laufen(k, 2.0)[0]


pruefe(np.array_equal(kick_probe(1.0), kick_probe(0.0)), "Kick und Bass bleiben dabei genau, wie sie sind (kein Zufall, kein Verzug)")
spaet = drum_probe(0.5, zeit=6.0, mit_kick=False)
_, e2, _ = schlaege(spaet)
d = e2 - e0
pruefe(d.min() >= -0.25 and 0.3 < d.max() <= 6.6 and np.std(d) > 0.2, f"Timing-Verzug 6 ms: jeder Schlag 0 … 6 ms später (hier {d.min():.1f} … {d.max():.1f} ms), nie früher")
pruefe(np.isfinite(spaet).all(), "alles endlich")

# ---------------------------------------------------------------------------------------------------------
print("Rechenlast: der Feinschliff kostet den Kern höchstens rund 15 % (hier grob, mit Reserve für die CI)")


def last(master, wiederholungen=3):
    p = generator.erzeugen("Psytrance", saat=21)
    beste = 1e9
    for _ in range(wiederholungen):
        m = maschine.Maschine()
        m.rate, m.block = SR, BLOCK
        m.kern = kern(master, an=1.0)
        m.kern.je_block = 1 << 30
        for b in M.befehle(p):
            m.befehl(b)
        m.befehl({"c": "muster", "m": 2})
        _, zeit = laufen(m.kern, 6.0)
        beste = min(beste, float(np.median(zeit)))
    return beste


aus_ = last({MA.RAUM: 0.0})
an_ = last({MA.RAUM: 1.0, MA.RVOR: 20.0, MA.RHP: 300.0, MA.RDUCK: 0.6, MA.BR_DRUMS: 0.35, MA.BR_MUSIK: 0.5, MA.BR_FX: 0.6, MA.DLEBEN: 0.5, MA.DZEIT: 2.0})
mehr = (an_ / aus_ - 1) * 100
pruefe(mehr < 25, f"Raum + Breite + Leben: {mehr:+.1f} % (Block im Median {an_ * 1e6:.0f} µs von {BLOCK / SR * 1e6:.0f} µs)")

# ---------------------------------------------------------------------------------------------------------
print("Einstellungen: Menüzeilen, Grundwerte, was an den Kern geht")


class Ton:
    def __init__(self):
        self.b = []

    def cmd(self, **b):
        self.b.append(b)


class App:
    def __init__(self):
        self.e, self.ton, self.z = {}, Ton(), None
        self.projekt = generator.erzeugen("Dub", saat=5)
        self.meldung = ""

    def melde(self, t, *a):
        self.meldung = t


app = App()
zeilen = MA.menue_zeilen(app)
texte = [z["text"] for z in zeilen]
pruefe(any("Klang" in z["text"] and z.get("kopf") for z in zeilen), "eigene Überschrift „Klang“ im Menü")
for wort in ("Klänge stimmen", "Raum", "Breite", "Leben in den Drums"):
    z = next((z for z in zeilen if z["text"].startswith(wort)), None)
    pruefe(z is not None and callable(z.get("dreh")) and callable(z.get("ok")) and isinstance(z["wert"](), str), f"Zeile „{wort}“: Wert, drehen, drücken")
pruefe(sum(1 for t in texte if t.startswith("Breite")) == 1, "die Breite steht nur einmal im Menü")
w = dict((int(a), b) for a, b in MA.werte(app.e, "Dub", 1, app.projekt))
r = schliff.raum_fuer("Dub", app.projekt)
pruefe(w[MA.RAUM] == 1.0 and w[MA.DLEBEN] == 0.5 and w[MA.RVOR] == r["vor"] and w[MA.RHP] == r["hp"] and w[MA.SAAT] == 5.0, "Grundwerte: Raum wie gemischt, Leben 50 %, Raum des Stils, Saat des Tracks")
zeile = {z["text"].split(" ")[0]: z for z in zeilen if not z.get("kopf")}
zeile["Raum"]["dreh"](1)
pruefe(app.e["raum"] == 0.55 and any(b.get("c") == "master" for b in app.ton.b), "Raum drehen: gespeichert und an den Kern geschickt")
for _ in range(20):
    zeile["Raum"]["dreh"](-1)
pruefe(app.e["raum"] == 0.0 and zeile["Raum"]["wert"]() == "aus" and dict((int(a), b) for a, b in MA.werte(app.e, "Dub", 1, app.projekt))[MA.RAUM] == 0.0, "Raum ganz zurück = aus")
zeile["Raum"]["ok"]()
pruefe(app.e["raum"] == 0.5, "Raum drücken = Grundwert")
zeile["Leben"]["dreh"](1)
zeile["Leben"]["ok"]()
pruefe(app.e["drum_leben"] == 0.5, "Leben in den Drums drücken = Grundwert")
zeile["Breite"]["dreh"](1)
zeile["Breite"]["ok"]()
pruefe(app.e["master_breite"] == 0.5, "Breite drücken = Grundwert")
app.ton.b.clear()
zeile["Klänge"]["ok"]()
pruefe(app.e["klaenge_stimmen"] is False and klang.STIMMEN is False and any(b.get("c") == "p" and b.get("k") == M.PI["tune"] for b in app.ton.b),
       "Klänge stimmen aus: gilt sofort für den laufenden Track (Stimmung neu an den Kern) und für den nächsten Wurf")
zeile["Klänge"]["ok"]()
pruefe(app.e["klaenge_stimmen"] is True and klang.STIMMEN is True, "… und wieder an")
st = MA.fern_stand(app)
pruefe(all(k_ in st for k_ in ("raum", "drum_leben", "klaenge_stimmen", "breite")), "die Fernbedienung kennt die neuen Einstellungen")
MA.vom_handy(app, {"v": "raum", "x": 0.8})
MA.vom_handy(app, {"v": "drum_leben", "x": 0.2})
pruefe(app.e["raum"] == 0.8 and app.e["drum_leben"] == 0.2, "… und kann sie stellen")
pruefe(set(schliff.RAUM) == set(generator.STIL_NAMEN), "jeder Stil hat seinen Raum")
pruefe(all(0 <= r_["vor"] <= 60 and 120 <= r_["hp"] <= 400 and all(0 <= b_ <= 0.7 for b_ in r_["breite"]) and 0 <= r_["zeit"] <= 8 for r_ in schliff.RAUM.values()),
       "alle Raum-Werte in sinnvollen Grenzen")
masch = [schliff.RAUM[s_]["zeit"] for s_ in ("Psytrance", "Dark Psy", "Hi-Tech", "Psycore", "Hardtekk")]
locker = [schliff.RAUM[s_]["zeit"] for s_ in ("Dub", "Downtempo", "Hip-Hop")]
pruefe(max(masch) <= 0.5 and min(locker) >= 3.0, "Timing: Psy und Hardtekk maschinell straff, Dub, Downtempo und Hip-Hop zurückgelehnt")

# ---------------------------------------------------------------------------------------------------------
print("Würfel: Mischregeln (gleiche Saat = gleicher Track, Kick-Maß, mittig, Raum)")
klang.STIMMEN = True
zu_viel, daneben, n = [], [], 0
for stil in generator.STIL_NAMEN:
    for saat in (21, 24, 27, 31):
        p = generator.erzeugen(stil, saat=saat)
        n += 1
        if saat == 21:
            pruefe(json.dumps(p, sort_keys=True) == json.dumps(generator.erzeugen(stil, saat=saat), sort_keys=True), f"{stil}: gleiche Saat = gleicher Track") if stil in ("Tekk", "Dub", "Hip-Hop") else None
        sp = p["spuren"]
        fam = schliff.familie(stil)
        m0 = klang.merkmal(schliff._kennung(sp[0])) if schliff._kennung(sp[0]) else None
        if m0 and m0.get("et") is not None and float(sp[0]["p"].get("decay", 1)) >= 0.99:
            grenze = schliff.KICK_ET.get(fam, schliff.KICK_ET_SONST) + (2.0 if p.get("hiphop_art") == "Trap" else 0.0)
            if m0["et"] + 20 * np.log10(sp[0]["p"]["vol"]) > grenze + 6.0:
                zu_viel.append((stil, saat, schliff._kennung(sp[0])))
        if abs(sp[0]["p"]["pan"]) > 0.001 or abs(sp[4]["p"]["pan"]) > 0.001 or abs(sp[1]["p"]["pan"]) > 0.061 or abs(sp[5]["p"]["pan"]) > 0.101:
            daneben.append((stil, saat))
        if max(float(s_["p"]["vol"]) for s_ in sp) > schliff.VMAX + 0.001 or p.get("schliff") != 1:
            daneben.append((stil, saat, "Pegel"))
        if float(sp[0]["p"].get("rev", 0)) > 0.061 or float(sp[4]["p"].get("rev", 0)) > 0.041:
            daneben.append((stil, saat, "Hall auf Kick/Bass"))
pruefe(not zu_viel, f"keine Kick bringt mehr Tiefbass-Energie mit, als die Mischung trägt ({n} Würfe) {zu_viel[:3]}")
pruefe(not daneben, f"Kick und Bass mittig und trocken, Snare und Melodie mittig, kein Pegel über {schliff.VMAX} {daneben[:3]}")
alt = generator.erzeugen("Tekk", saat=3)
alt.pop("schliff", None)
pruefe(M.befehle(alt) is not None and len(list(M.befehle(alt))) > 100, "ein Projekt ohne Feinschliff-Marke (älter) lädt wie bisher")

print()
if fehler:
    print(f"{len(fehler)} Fehler:")
    for f_ in fehler:
        print("  –", f_)
    sys.exit(1)
print("Alles in Ordnung.")
