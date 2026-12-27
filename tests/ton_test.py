#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Suche nach Ton-Fehlern am echten Klang-Kern (ohne Soundkarte gerechnet): Jeder Stil in jeder wichtigen Variation –
kommt Ton, übersteuert nichts, sind die Stile ähnlich laut? Bleibt nach Stop etwas hängen? Was passiert nach gehaltenen
Effekten (Aufbau, Stotter, Break, Echo- und Hall-Wurf, Tauchen), nach wildem Variations-Wechsel, nach einem weichen
Übergang mit Lautstärke-Rampen?   python3 tests/ton_test.py"""
import os
import sys
import tempfile
import time

import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-ton-")
os.environ.update(TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock", TM_TON_SOCK=TMP + "/ton.sock", TM_TON_SHM=TMP + "/zustand", TM_GERAETE=TMP + "/g.json")

if os.environ.get("TM_TEST_PACK"):                              # zu Hause: mit dem eigenen Klang-Pack prüfen (Ordner mit den fertigen Klängen)
    os.makedirs(os.path.join(TMP, "samples"), exist_ok=True)
    os.symlink(os.environ["TM_TEST_PACK"], os.path.join(TMP, "samples", "pack"))

import generator  # noqa: E402
import klang  # noqa: E402
import maschine  # noqa: E402
import modell as M  # noqa: E402

RATE, BLOCK = 48000, 256
fehler = []
VORRAT = {}


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


def neue_maschine():
    m = maschine.Maschine()
    m.rate, m.block = RATE, BLOCK
    m.kern = maschine.Kern(RATE)
    if not VORRAT:
        for i in range(len(klang.NAMEN)):
            VORRAT[i] = klang.wav_lesen(klang.pfad(maschine.DATEN, i), RATE)
        for name in klang.frei_liste():
            VORRAT[klang.frei_slot(name)] = klang.wav_lesen(klang.frei_pfad(name), RATE)
    for slot, daten in VORRAT.items():
        m.kern.sample_setzen(slot, daten)
    return m


def rechnen(m, sek):
    n = int(sek * RATE / BLOCK)
    aus = np.zeros((n * BLOCK, 2), np.float32)
    a, b = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)
    for i in range(n):
        m.kern.block(BLOCK, None, None, a, b, [])
        aus[i * BLOCK:(i + 1) * BLOCK, 0] = a
        aus[i * BLOCK:(i + 1) * BLOCK, 1] = b
    return aus


def laden(m, p, muster=2):
    for b in M.befehle(p):
        m.befehl(b)
    for i in range(M.NPAT):
        mu = p["muster"][i]
        m.befehl({"c": "len", "m": i, "v": int(mu["len"])})
        for t in range(M.NT):
            m.befehl({"c": "tlen", "m": i, "t": t, "v": int(mu["tlen"][t])})
            m.befehl({"c": "schritte", "m": i, "t": t, "d": M.muster_bytes(mu, t).hex()})
    m.befehl({"c": "muster", "m": muster})
    rechnen(m, 0.4)                                             # die Befehle kommen portionsweise an


def rms(x):
    return float(np.sqrt(np.mean(np.asarray(x, dtype=np.float64) ** 2)))


def g(m, k, v):
    m.befehl({"c": "g", "k": k, "v": v})


klang.werk_bauen(maschine.DATEN, RATE)
m = neue_maschine()

print("1. Jeder Stil: es kommt Ton, nichts übersteuert, die Stile sind ähnlich laut")
laut = {}
for stil in generator.STIL_NAMEN:
    werte = []
    for saat in (1, 2, 3):
        p = generator.erzeugen(stil, saat=saat)
        for mu, name in ((2, "Voll"), (1, "Haupt"), (8, "Gipfel"), (3, "Break")):
            laden(m, p, mu)
            m.befehl({"c": "play", "an": 1})
            x = rechnen(m, 5.0)
            m.befehl({"c": "play", "an": 0})
            for t in range(M.NT):
                m.befehl({"c": "los", "t": t})
            rechnen(m, 0.3)
            r_, spitze = rms(x[RATE:]), float(np.abs(x).max())
            if not np.isfinite(x).all():
                pruef(False, f"{stil} {saat} {name}: kein gültiges Signal (NaN)")
            if spitze > 1.0001:
                pruef(False, f"{stil} {saat} {name}: übersteuert (Spitze {spitze:.2f})")
            if name != "Break" and r_ < 0.02:
                pruef(False, f"{stil} {saat} {name}: zu leise oder stumm (RMS {r_:.3f})")
            if abs(float(x.mean())) > 0.02:
                pruef(False, f"{stil} {saat} {name}: Gleichanteil {float(x.mean()):.3f}")
            if name == "Voll":
                werte.append(r_)
                if rms(x[RATE:, 0]) < 0.3 * rms(x[RATE:, 1]) or rms(x[RATE:, 1]) < 0.3 * rms(x[RATE:, 0]):
                    pruef(False, f"{stil} {saat}: eine Seite fehlt fast (links {rms(x[:, 0]):.3f}, rechts {rms(x[:, 1]):.3f})")
    laut[stil] = sum(werte) / len(werte)
leise, lautest = min(laut, key=laut.get), max(laut, key=laut.get)
print("   Lautheit „Voll“ je Stil:", " · ".join(f"{k} {20 * np.log10(v):.0f} dB" for k, v in laut.items()))
pruef(laut[lautest] / laut[leise] < 2.6, f"zwischen dem leisesten ({leise}) und dem lautesten Stil ({lautest}) liegen {20 * np.log10(laut[lautest] / laut[leise]):.1f} dB (höchstens 8)")
pruef(not fehler, "45 Würfe × 4 Variationen ohne Befund")

print("2. Nach Stop bleibt nichts hängen")
for stil in ("Psycore", "Dub", "Synthwave", "Ambient-Techno", "Tekk"):
    p = generator.erzeugen(stil, saat=5)
    laden(m, p, 2)
    m.befehl({"c": "play", "an": 1})
    rechnen(m, 3.0)
    m.befehl({"c": "play", "an": 0})
    for t in range(M.NT):
        m.befehl({"c": "los", "t": t})
    x = rechnen(m, 14.0)
    pruef(rms(x[-RATE:]) < 0.002, f"{stil}: 13 s nach Stop ist es still (RMS {rms(x[-RATE:]):.5f})")

print("3. Gehaltene Effekte: währenddessen kein Unfug, danach klingt es wieder wie vorher")
p = generator.erzeugen("Tekk", saat=7)
laden(m, p, 2)
m.befehl({"c": "play", "an": 1})
rechnen(m, 2.0)
vorher = rms(rechnen(m, 4.0))


def effekt(name, an, aus_, grenze=(0.6, 1.6)):
    for k, v in an:
        m.befehl(k) if isinstance(k, dict) else g(m, k, v)
    x = rechnen(m, 4.0)
    for k, v in aus_:
        m.befehl(k) if isinstance(k, dict) else g(m, k, v)
    rechnen(m, 6.0)                                             # Fahnen ausklingen lassen
    danach = rms(rechnen(m, 4.0))
    pruef(np.isfinite(x).all() and float(np.abs(x).max()) <= 1.0001, f"{name}: währenddessen sauber (Spitze {float(np.abs(x).max()):.2f})")
    pruef(grenze[0] < danach / vorher < grenze[1], f"{name}: danach wieder wie vorher ({danach / vorher * 100:.0f} %)")


def sends(key, plus):
    return [({"c": "p", "t": t, "k": M.PI[key], "v": min(1.0, float(p["spuren"][t]["p"].get(key, 0)) + plus)}, None) for t in (1, 2, 3, 5, 6, 7)]


effekt("Aufbau", [("build", 1)], [("build", 0)])
effekt("Stotter 1/16", [("stutter", 1.0)], [("stutter", 0)])
effekt("Stotter 1/32", [("stutter", 0.5)], [("stutter", 0)])
effekt("Break", [("breakmask", M.MASKEN["break"])], [("breakmask", 0)])
effekt("Drums weg", [("breakmask", M.MASKEN["drums"])], [("breakmask", 0)])
effekt("Fill", [("fill", 1)], [("fill", 0)])
effekt("Echo-Wurf", sends("dly", 0.65) + [("dly_fb", 0.86)], sends("dly", 0.0) + [("dly_fb", float(p["g"]["dly_fb"]))])
effekt("Hall-Wurf", sends("rev", 0.7) + [("rev_size", 0.96), ("rev_mix", 1.3)], sends("rev", 0.0) + [("rev_size", float(p["g"]["rev_size"])), ("rev_mix", float(p["g"]["rev_mix"]))])
effekt("Tauchen", [("filter", 0.14), ("fres", 0.55)], [("filter", float(p["g"]["filter"])), ("fres", float(p["g"]["fres"]))])
effekt("Ausdünnen bis zur Kick", [("breakmask", 0b11111110)], [("breakmask", 0)])
effekt("Transponieren +12/−12", [("transpose", 12)], [("transpose", 0)])

print("4. Echo und Hall am Anschlag laufen nicht davon")
for t in range(M.NT):
    m.befehl({"c": "p", "t": t, "k": M.PI["dly"], "v": 1.0})
    m.befehl({"c": "p", "t": t, "k": M.PI["rev"], "v": 1.0})
g(m, "dly_fb", 0.92)
g(m, "dly_mix", 1.5)
g(m, "rev_mix", 1.5)
g(m, "rev_size", 1.0)
x = rechnen(m, 25.0)
pruef(np.isfinite(x).all() and float(np.abs(x).max()) <= 1.0001, f"25 s alles voll aufgedreht: begrenzt (Spitze {float(np.abs(x).max()):.2f})")
pruef(rms(x[-2 * RATE:]) < 3.0 * max(1e-6, rms(x[2 * RATE:4 * RATE])), "die Lautstärke schaukelt sich nicht auf")
laden(m, p, 2)
rechnen(m, 6.0)
pruef(0.6 < rms(rechnen(m, 4.0)) / vorher < 1.6, "zurückgestellt: klingt wieder wie vorher")

print("5. Wilder Wechsel der Variationen und des Tempos")
r = np.random.default_rng(3)
x = []
for i in range(120):
    m.befehl({"c": "muster", "m": int(r.integers(0, 13))})
    if i % 7 == 0:
        g(m, "bpm", float(r.integers(60, 240)))
    x.append(rechnen(m, 0.08))
x = np.concatenate(x)
pruef(np.isfinite(x).all() and float(np.abs(x).max()) <= 1.0001 and rms(x) > 0.02, f"120 Wechsel in 10 s: sauber (Spitze {float(np.abs(x).max()):.2f}, RMS {rms(x):.2f})")

print("6. Tausch im Leisen (wie beim weichen Übergang): kein Knacks, wenn eine Spur bei Lautstärke null ausgetauscht wird")
alt, neu = generator.erzeugen("Techno", saat=11), generator.erzeugen("Dub", saat=12)
laden(m, alt, 2)
g(m, "bpm", float(alt["g"]["bpm"]))
rechnen(m, 3.0)
schritte = 40
teile = []
for t in (4, 5, 6):                                             # tonale Spuren leiser fahren …
    v0 = float(alt["spuren"][t]["p"]["vol"])
    for i in range(schritte):
        m.befehl({"c": "p", "t": t, "k": M.PI["vol"], "v": v0 * (1 - (i + 1) / schritte)})
        teile.append(rechnen(m, 0.01))
for t in (4, 5, 6):                                             # … im Leisen tauschen …
    for b in M.befehle_spur(neu, t):
        m.befehl(dict(b, v=0.0) if b["k"] == M.PI["vol"] else b)
vor_tausch = rechnen(m, 0.05)
nach_tausch = rechnen(m, 0.3)
sprung = float(np.abs(np.diff(np.concatenate([vor_tausch, nach_tausch])[:, 0])).max())
normal = float(np.abs(np.diff(np.concatenate(teile)[:, 0])).max())
pruef(sprung < max(0.25, 2.5 * normal), f"am Tausch-Punkt kein Sprung im Signal (größter Schritt {sprung:.3f}, sonst {normal:.3f})")
for t in (4, 5, 6):                                             # … und wieder heraufholen
    v1 = float(neu["spuren"][t]["p"]["vol"])
    for i in range(schritte):
        m.befehl({"c": "p", "t": t, "k": M.PI["vol"], "v": v1 * (i + 1) / schritte})
        rechnen(m, 0.01)
x = rechnen(m, 3.0)
pruef(np.isfinite(x).all() and rms(x) > 0.02 and float(np.abs(x).max()) <= 1.0001, "danach spielt es sauber weiter")

print("7. Weiche Übergänge am Klang gemessen: kein Loch, kein Knall, keine Stille – auch aus leeren Variationen")
import wechsel  # noqa: E402


class Ton_:
    def __init__(self, m_):
        self.m = m_

    def cmd(self, **k):
        if k.get("c") == "sample":
            return
        self.m.befehl(k)


class App_:
    """Gerade so viel von der Oberfläche, wie der Übergang braucht – der Ton kommt vom echten Kern."""
    def __init__(self, m_, projekt):
        self.ton, self.projekt, self.e = Ton_(m_), projekt, {"clock": "intern", "stotter": 0}
        self.live = {k: False for k in M.LIVE}
        self.geladen, self.wue, self.z, self.text = set(range(4096)), None, None, ""

    def _maske(self):
        return 0

    def eigen_laden(self, t, anspielen=False):
        pass

    def zusatz_klaenge_laden(self):
        pass

    def zweit_klang_laden(self):
        for b in list(M.befehle_zweit(self.projekt)) + list(M.befehle_extra(self.projekt)):
            self.ton.cmd(**b)

    def melde(self, text, sek=0):
        self.text = text

    def alles_senden(self):
        laden(self.ton.m, self.projekt, int(self.z[2]) if self.z else 2)


def db(x):
    return 20 * np.log10(max(1e-6, x))


def uebergang_messen(von, nach, art, muster=2, saat=0, bild=0.016):
    alt = generator.erzeugen(von, saat=20 + saat)
    neu = generator.erzeugen(nach, projekt=alt, saat=40 + saat)
    laden(m, alt, muster)
    g(m, "bpm", float(alt["g"]["bpm"]))
    m.befehl({"c": "play", "an": 1})
    davor = rechnen(m, 60.0 / alt["g"]["bpm"] * 16)            # vier Takte alter Track
    app_ = App_(m, neu)
    app_.z = [float(v_) for v_ in m.kern.zustand()]
    wechsel.starten(app_, alt, art)
    kind = app_.wue["art"]
    stuecke, t0_ = [], 0.0
    while app_.wue is not None and t0_ < 120:
        stuecke.append(rechnen(m, bild))                        # ein Bild der Oberfläche
        t0_ += bild
        app_.z = [float(v_) for v_ in m.kern.zustand()]
        wechsel.schritt(app_)
    waehrend = np.concatenate(stuecke)
    danach = rechnen(m, 60.0 / neu["g"]["bpm"] * 16)
    m.befehl({"c": "play", "an": 0})
    for t_ in range(M.NT):
        m.befehl({"c": "los", "t": t_})
    rechnen(m, 0.5)
    # Lautheit in Fenstern von einem Viertel-Takt des langsameren Tempos
    fenster = int(RATE * 60.0 / min(alt["g"]["bpm"], neu["g"]["bpm"]))
    alles = np.concatenate([davor[-fenster * 2:], waehrend, danach])
    lauf = [rms(alles[i:i + fenster]) for i in range(0, len(alles) - fenster, fenster // 2)]
    bezug = min(rms(davor[len(davor) // 2:]), rms(danach[len(danach) // 2:]))
    tiefste = min(lauf) / max(1e-6, bezug)
    # längste Strecke, die fast still ist (unter −30 dB vom Bezug)
    still, laengste = 0, 0
    for v in lauf:
        still = still + 1 if v < bezug * 0.03 else 0
        laengste = max(laengste, still)
    still_sek = laengste * fenster / 2 / RATE
    knall = float(np.abs(np.diff(waehrend[:, 0])).max())
    # manche Tracks haben von sich aus steile Einsätze (harte Kicks): die zählen nicht als Knacks des Übergangs
    uebergang_messen.eigen = max(float(np.abs(np.diff(davor[:, 0])).max()), float(np.abs(np.diff(danach[:, 0])).max()))
    spitze = float(np.abs(waehrend).max())
    return kind, len(waehrend) / RATE, db(tiefste), still_sek, knall, spitze, db(rms(danach) / max(1e-6, rms(davor))), np.isfinite(alles).all()


# Lebendigkeit: über 16–32 Takte wandern Echo, Hall und Lage. Messung an einer Hat allein, in geraden Achteln: mit 0 steht ihre
# Stereo-Lage Takt für Takt still, mit 1,0 wandert sie
p_l = generator.erzeugen("Tekk", saat=5)
for mu in p_l["muster"]:
    mu["spuren"] = [[None] * len(sp_) for sp_ in mu["spuren"]]
    for i in range(0, 32, 2):
        mu["spuren"][2][i] = M.schritt(vel=100)
p_l["spuren"][2]["p"].update(pan=0.0, dly=0.0, rev=0.0, var=0.0)
m = neue_maschine()                                             # (frisch: kein Nachklang der Teile davor verfälscht die Messung der Lage)
laden(m, p_l, 2)
g(m, "bpm", 140.0)
ergebnis_l = {}
takt_ = int(RATE * 60.0 / 140 * 4)
for lb in (0.0, 1.0):
    g(m, "leben", lb)
    m.befehl({"c": "play", "an": 0})
    rechnen(m, 0.3)
    m.befehl({"c": "play", "an": 1})
    x = rechnen(m, 60.0 / 140 * 4 * 12)
    lage = []
    for k_ in range(11):
        st_ = x[k_ * takt_:(k_ + 1) * takt_]
        lage.append(float(np.sqrt((st_[:, 1] ** 2).mean()) / max(1e-9, np.sqrt((st_[:, 0] ** 2).mean()))))
    ergebnis_l[lb] = (max(lage) - min(lage), np.isfinite(x).all() and float(np.abs(x).max()) <= 1.0)
m.befehl({"c": "play", "an": 0})
g(m, "leben", 0.0)
pruef(ergebnis_l[0.0][1] and ergebnis_l[1.0][1] and ergebnis_l[0.0][0] < 0.02 and ergebnis_l[1.0][0] > 0.04,
      f"Lebendigkeit: die Lage der Hat wandert über die Takte nur mit Lebendigkeit ({ergebnis_l[0.0][0]:.3f} → {ergebnis_l[1.0][0]:.3f}), sauber")

# Pads: ein Klang neben den Spuren – sofort, wenn nichts läuft; nach „still“ bricht er ab (nur Echo und Hall klingen aus)
slot_ = klang.nummer("fx/Crash")                               # ein Klang, der sofort da ist (kein Riser, der erst anschwillt)
m.befehl({"c": "play", "an": 0})
energie_ = {}
for still_ in (False, True):
    rechnen(m, 1.5)
    m.befehl({"c": "pad", "slot": slot_, "rate": 0.5, "gain": 1.0, "q": 0})      # (halbe Geschwindigkeit: der Klang dauert länger)
    x_ = rechnen(m, 0.05)
    if still_:
        m.befehl({"c": "pad_stop"})
    y_ = rechnen(m, 0.25)
    energie_[still_] = (float(np.abs(x_).max()), float(np.sqrt((y_ ** 2).mean())), np.isfinite(y_).all())
pruef(energie_[False][0] > 0.02 and energie_[False][2] and energie_[True][1] < 0.6 * energie_[False][1],
      f"Pad: spielt seinen Klang (Spitze {energie_[False][0]:.2f}) und bricht nach „still“ ab ({energie_[False][1]:.3f} → {energie_[True][1]:.3f})")

faelle = [("Tekk", "Tekk", "fluss", 2), ("Tekk", "Hardtekk", "fluss", 0), ("Techno", "Acid", "wurzel", 2), ("Dark Psy", "Dark Psy", "fluss", 10),
          ("Dub", "Dub", "dub", 2), ("Downtempo", "Dub", "fluss", 0), ("Dub", "Psycore", "nebel", 2), ("Psycore", "Downtempo", "nebel", 1),
          ("Synthwave", "Hi-Tech", "fluss", 2), ("Darkwave", "Ambient-Techno", "nebel", 3), ("Hardtekk", "Dub-Techno", "dub", 2),
          ("Psytrance", "Psytrance", "wurzel", 10), ("Tekk", "Tekk", "morph", 2), ("Dark Psy", "Psycore", "morph", 2), ("Downtempo", "Dub", "morph", 0),
          ("Techno", "Hardtekk", "staffel", 2), ("Hi-Tech", "Hi-Tech", "morph", 10), ("Synthwave", "Synthwave", "staffel", 1), ("Acid", "Synthwave", None, 2),
          ("Psytrance", "Psytrance", "vorbote", 2), ("Synthwave", "Darkwave", "vorbote", 1), ("Tekk", "Acid", "uebergabe", 2), ("Downtempo", "Dub", "uebergabe", 1),
          ("Acid", "Techno", "wechselspiel", 2), ("Dark Psy", "Psycore", "wechselspiel", 2), ("Hi-Tech", "Psytrance", "vorbote", 2),
          ("Tekk", "Tekk", "puzzle", 2), ("Synthwave", "Techno", "puzzle", 1), ("Dark Psy", "Psytrance", "puzzle", 2), ("Downtempo", "Dub", "puzzle", 1),
          ("Hardtekk", "Techno", "aufbau", 2), ("Psycore", "Dub", "abbau", 2), ("Synthwave", "Psytrance", "wirbel", 1), ("Dub", "Psycore", "aufbau", 1),
          ("Hi-Tech", "Psycore", "wirbel", 2), ("Tekk", "Tekk", "wirbel", 2), ("Tekk", "Tekk", "morph", 1), ("Techno", "Techno", "morph", 2),
          ("Tekk", "Hardtekk", "aufbau", 2), ("Psytrance", "Dark Psy", "bassdrop", 2), ("Techno", "Acid", "tunnel", 2), ("Techno", "Downtempo", "abbau", 2),
          ("Dub-Techno", "Dub", "kaskade", 0), ("Downtempo", "Tekk", "aufbau", 1), ("Hi-Tech", "Dub-Techno", "abbau", 2), ("Acid", "Acid", "tunnel", 10), ("Hi-Tech", "Psycore", None, 1), ("Dub-Techno", "Tekk", None, 0)]
for i, (von, nach, art, mu) in enumerate(faelle):
    wechsel._r.seed(7000 + i)                                   # fester Würfel je Fall: ein Fehler lässt sich nachstellen, statt mal da, mal weg zu sein
    kind, dauer, tief, still_sek, knall, spitze, pegel, sauber = uebergang_messen(von, nach, art, mu, i)
    # 1.3 × eigen: beim Musteranfang dürfen Kick und FX-Schlag zusammenfallen (einmal je 2 Takte, Spitze bleibt unter 1) – ein echter Knacks liegt weit darüber
    erlaubt_still = 2.5 if kind in ("nebel", "dub") else 0.8      # in den Brücken darf es kurz nur nachklingen – aber nie lange still sein
    ok = sauber and spitze <= 1.0001 and still_sek <= erlaubt_still and (knall < 0.9 or knall <= 1.3 * uebergang_messen.eigen)
    pruef(ok, f"{von} → {nach} aus „{generator.MUSTER_TITEL[mu]}“ ({kind}, {dauer:.0f} s): leiseste Stelle {tief:.0f} dB, längste Stille {still_sek:.1f} s, "
              f"größter Sprung {knall:.2f}, Spitze {spitze:.2f}, danach {pegel:+.0f} dB")

print("7b. Hoch gestimmte Klänge falten ihre Höhen nicht zurück (sonst kratzt ein Saxofon eine Oktave höher)")
_rng = np.random.default_rng(1)
_w = _rng.standard_normal(RATE * 2)
_S = np.fft.rfft(_w)
_f = np.fft.rfftfreq(len(_w), 1 / RATE)
_S[(_f > 6000) & (_f < 12000)] = 0                              # eine Lücke: eine Oktave höher darf dort (12–24 kHz) nichts landen
_x = np.fft.irfft(_S, len(_w))
_x = (_x / np.abs(_x).max() * 0.5).astype(np.float32)
_p = generator.erzeugen("Tekk", saat=1)
laden(m, _p, 2)
m.kern.sample_setzen(900, np.concatenate([_x, np.zeros(1, np.float32)]))
rechnen(m, 0.05)
for k_, v_ in (("typ", 0.0), ("sample", 900.0), ("cut", 1.0), ("decay", 1.0), ("vol", 0.8), ("tune", 0.0), ("drive", 0.0), ("dly", 0.0), ("rev", 0.0)):
    m.befehl({"c": "p", "t": 5, "k": M.PI[k_], "v": v_})
g(m, "filter", 0.5)
for halb_, grenze_ in ((7, -18), (12, -18)):
    m.befehl({"c": "trig", "t": 5, "n": halb_, "v": 110})
    _y = rechnen(m, 0.6)[:, 0]
    m.befehl({"c": "los", "t": 5})
    rechnen(m, 0.4)
    _Y = np.abs(np.fft.rfft(_y * np.hanning(len(_y)))) ** 2
    _fy = np.fft.rfftfreq(len(_y), 1 / RATE)
    _r = 2 ** (halb_ / 12)
    _db = 10 * np.log10(_Y[(_fy > 6000 * _r) & (_fy < min(12000 * _r, 23000))].sum() / _Y[_fy < 22000].sum())
    pruef(_db < grenze_, f"+{halb_} Halbtöne: zurückgefaltete Höhen {_db:.1f} dB (vorher rund {-9 if halb_ == 7 else -5} dB)")

print("8. Stockende Oberfläche (ein Bild alle 0,3 s): der Übergang kommt trotzdem sauber an")
for i, (von, nach, art, mu) in enumerate([("Psycore", "Psycore", "fluss", 2), ("Tekk", "Dub", "nebel", 2), ("Techno", "Techno", "wurzel", 2), ("Hi-Tech", "Dark Psy", None, 1)]):
    kind, dauer, tief, still_sek, knall, spitze, pegel, sauber = uebergang_messen(von, nach, art, mu, 50 + i, bild=0.3)
    pruef(sauber and spitze <= 1.0001 and still_sek <= 3.0 and dauer < 60, f"{von} → {nach} ({kind}, {dauer:.0f} s): längste Stille {still_sek:.1f} s, Spitze {spitze:.2f}")

print()
print("9. Stimm-Effekte auf den Pads: jeder verändert hörbar, auch mitten im Satz, und klingt nach seinem Namen")
m = neue_maschine()
m.befehl({"c": "play", "an": 0})
satz = next(n for n in klang.frei_liste() if n.startswith("pad Lesung Hume"))
slot_s = klang.frei_slot(satz)


def pad_lauf(fx, wann):
    """Satz anspielen; Effekt fx vorher (wann=0) oder nach 0,4 s (wann=1) einschalten → 1,2 s Ton ab dem Umschalten"""
    m.befehl({"c": "pad_fx", "art": 0, "st": 0.6})
    m.befehl({"c": "pad_stop"})
    rechnen(m, 0.3)
    if wann == 0:
        m.befehl({"c": "pad_fx", "art": fx, "st": 0.6})
    m.befehl({"c": "pad", "slot": slot_s, "rate": 1.0, "gain": 0.3, "q": 0})
    rechnen(m, 0.4) if wann else None
    if wann:
        m.befehl({"c": "pad_fx", "art": fx, "st": 0.6})
    return rechnen(m, 1.2).mean(axis=1)


def band(x, lo, hi):
    S_ = np.abs(np.fft.rfft(x)) ** 2
    f_ = np.fft.rfftfreq(len(x), 1 / RATE)
    return float(S_[(f_ >= lo) & (f_ < hi)].sum()) + 1e-12


def schwerpunkt(x):
    S_ = np.abs(np.fft.rfft(x)) ** 2                          # nach Leistung gewichtet: die Stimme zählt, nicht das Rauschen
    f_ = np.fft.rfftfreq(len(x), 1 / RATE)
    return float((S_ * f_).sum() / (S_.sum() + 1e-12))


roh = {w: pad_lauf(0, w) for w in (0, 1)}
namen_ = ["aus", "Radio", "Rückwärts", "Tief", "Hoch", "Stotter", "Einfrieren", "Chor", "Wortsalat"]
for fx in range(1, 9):
    for w in (0, 1):
        x_ = pad_lauf(fx, w)
        anders = rms(x_ - roh[w]) / max(1e-6, rms(roh[w]))
        pruef(np.isfinite(x_).all() and float(np.abs(x_).max()) <= 1.0001 and anders > 0.25,
              f"{namen_[fx]} {'von Anfang an' if w == 0 else 'mitten im Satz eingeschaltet'}: hörbar anders ({anders:.2f})")
x_ = pad_lauf(1, 0)
pruef(10 * np.log10(band(x_, 40, 250) / band(roh[0], 40, 250)) < -12 and 10 * np.log10(band(x_, 5000, 16000) / band(roh[0], 5000, 16000)) < -12,
      "Radio: Tiefen und Höhen sind weg (nur das schmale Band bleibt)")
pruef(schwerpunkt(pad_lauf(3, 0)[:int(0.5 * RATE)]) < 0.85 * schwerpunkt(roh[0][:int(0.5 * RATE)]) and schwerpunkt(pad_lauf(4, 0)[:int(0.5 * RATE)]) > 1.15 * schwerpunkt(roh[0][:int(0.5 * RATE)]), "Tief klingt tiefer, Hoch höher")
x_ = pad_lauf(7, 1)
pruef(0.7 < rms(x_) / max(1e-6, rms(roh[1])) < 1.35 and rms(x_ - roh[1]) > 0.3 * rms(roh[1]),
      f"Chor mitten im Satz: Stimmen kommen dazu – voller, nicht lauter ({rms(x_) / max(1e-6, rms(roh[1])):.2f}×)")
m.befehl({"c": "pad_fx", "art": 0, "st": 0.5})
# alle Pads gleich laut: gemessene Lautheit (werkzeug/lautheit_messen.py) statt lautester Stelle
sys.path.insert(0, os.path.join(os.path.dirname(HIER), "werkzeug"))
from lautheit_messen import lufs  # noqa: E402
import pads  # noqa: E402
m.befehl({"c": "pad_send", "echo": 0, "hall": 0})
_l = []
for e in [e for b in ("Hume", "Nietzsche 2", "Ansagen", "Trash 3", "Sätze") for e in pads.belegung(b) if e["kennung"]][:20]:
    m.befehl({"c": "pad_stop"})
    rechnen(m, 0.3)
    m.befehl({"c": "pad", "slot": e["slot"], "rate": e["rate"], "gain": e["gain"] * 0.5, "q": 0})
    _l.append(lufs(rechnen(m, 2.5).mean(axis=1)))
pruef(np.std(_l) < 1.5 and max(_l) - min(_l) < 5.0, f"Pads gleich laut: 20 Sätze, Ansagen, Rufe streuen {np.std(_l):.1f} dB (größter Abstand {max(_l) - min(_l):.1f} dB)")
m.befehl({"c": "pad_send", "echo": 0.3, "hall": 0.25})

if fehler:
    print(f"{len(fehler)} Fehler:", *fehler, sep="\n  ")
    sys.exit(1)
print(f"Ton-Test: alles in Ordnung ({time.strftime('%H:%M:%S')})")
