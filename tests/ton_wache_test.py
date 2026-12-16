#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Die Ton-Wache (ab 1.51): der Ton reißt nie ab – auch nicht, wenn JACK munter weiterläuft.

Der alte Wächter merkt nur, dass der Ton-Server weg ist. Nicht gemerkt hat er bisher:
  • einen kaputten inneren Zustand im Klang-Kern (ein NaN in Filter, Hall oder Begrenzer bleibt NaN, und NaN mal
    irgendetwas ist Stille) – die Maschine spielte weiter und war still, bis jemand neu startete,
  • einen Ton-Rückruf, der nicht mehr drankommt, obwohl der Ton-Server läuft.
Geprüft wird hier beides am echten Kern und an der echten Maschine (ohne Soundkarte gerechnet):
  1. tm_heilen setzt die inneren Zustände zurück, ohne die Musik abreißen zu lassen (der Zähler „geheilt“ geht hoch).
  2. Der Kern erkennt einen kaputten inneren Zustand von selbst und heilt – auch wenn er nur eine Spur betrifft.
  3. Die Wache entscheidet richtig: still obwohl etwas klingen müsste → heilen · alles stumm, Summe zu, gestoppt →
     nichts tun · Ton-Rückruf steht → Ton-Maschine endet (die Oberfläche startet sie frisch).
  4. Regler-Werte: NaN, Unendlich, leerer Text und Komma-Zahlen landen nie im Projekt und nie im Kern.

    python3 tests/ton_wache_test.py"""
import os
import sys
import tempfile
import time

import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-tonwache-")
os.environ.update(TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock", TM_TON_SOCK=TMP + "/ton.sock", TM_TON_SHM=TMP + "/zustand", TM_GERAETE=TMP + "/g.json")

import generator  # noqa: E402
import klang  # noqa: E402
import maschine  # noqa: E402
import modell as M  # noqa: E402

RATE, BLOCK = 48000, 256
fehler = []


geprueft = [0]


def pruef(ok, text):
    """text beschreibt, was schiefgegangen WÄRE – gedruckt wird er nur dann (wie in tests/ton_test.py)"""
    geprueft[0] += 1
    if not ok:
        print("  ✗ " + text, flush=True)
        fehler.append(text)


def rechnen(m, sek):
    n = max(1, int(sek * RATE / BLOCK))
    aus = np.zeros((n * BLOCK, 2), np.float32)
    a, b = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)
    for i in range(n):
        m.kern.block(BLOCK, None, None, a, b, [])
        aus[i * BLOCK:(i + 1) * BLOCK, 0] = a
        aus[i * BLOCK:(i + 1) * BLOCK, 1] = b
    return aus


def rms(x):
    return float(np.sqrt(np.mean(np.asarray(x, dtype=np.float64) ** 2)))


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
    rechnen(m, 0.4)


klang.werk_bauen(maschine.DATEN, RATE)
m = maschine.Maschine()
m.rate, m.block = RATE, BLOCK
m.kern = maschine.Kern(RATE)
for i in range(len(klang.NAMEN)):
    m.kern.sample_setzen(i, klang.wav_lesen(klang.pfad(maschine.DATEN, i), RATE))
for name in klang.frei_liste():
    m.kern.sample_setzen(klang.frei_slot(name), klang.wav_lesen(klang.frei_pfad(name), RATE))

p = generator.erzeugen("Tekk", saat=11)
laden(m, p, 2)
m.befehl({"c": "play", "an": 1})
vorher = rms(rechnen(m, 3.0)[RATE:])
pruef(vorher > 0.02, f"es kommt Ton, bevor etwas geprüft wird (RMS {vorher:.3f})")

print("1. tm_heilen reißt die Musik nicht ab")
pruef(hasattr(m.kern.lib, "tm_heilen"), "der Kern kennt tm_heilen nicht (dann kann die Wache nichts tun)")
geheilt_vor = int(m.kern.zustand()[40])
m.kern.lib.tm_heilen()
nach = rms(rechnen(m, 2.0)[RATE // 2:])
pruef(int(m.kern.zustand()[40]) > geheilt_vor, "tm_heilen zählt nicht mit (Zustand 40)")
pruef(nach > 0.02, f"nach dem Heilen kommt kein Ton mehr (RMS {nach:.3f})")
pruef(nach > vorher * 0.4, f"nach dem Heilen ist es viel leiser (RMS {vorher:.3f} → {nach:.3f})")

print("2. Der Kern merkt einen kaputten inneren Zustand selbst")
# Ein NaN im gleitenden Pegel EINER Spur stellt bisher nur diese Spur still – am Ausgang kommt (fast) nichts Auffälliges
# an. Nachgestellt wird es über den Weg, den es auch im Betrieb nähme: ein Pegel-Wert, der den Kern erreicht hätte.
geheilt_vor = int(m.kern.zustand()[40])
for _ in range(3):
    m.kern.lib.tm_set_p(4, M.PI["vol"], float("nan"))           # der Kern muss das selbst abweisen
    m.kern.lib.tm_set_g(M.GI["vol"], float("inf"))
    rechnen(m, 0.3)
x = rechnen(m, 2.0)
pruef(np.isfinite(x).all(), "krumme Regler-Werte kommen bis in den Ton (nicht endliche Werte am Ausgang)")
pruef(rms(x[RATE // 2:]) > 0.02, f"nach krummen Regler-Werten ist der Ton weg (RMS {rms(x[RATE // 2:]):.3f})")
pruef(float(m.kern.lib.tm_get_g(M.GI["vol"])) > 0, "die Summen-Lautstärke steht nach einem Unendlich-Wert auf null")

print("3. Die Wache entscheidet richtig")
m.still_seit = 0.0


def lage(spielt=1.0, pegel=0.0, stumm=0, vol=0.8, solo=0):
    z = np.zeros(64, np.float32)
    z[0] = spielt
    z[13] = z[14] = pegel
    z[37] = stumm
    m.kern.lib.tm_set_g(M.GI["vol"], vol)
    m.kern.lib.tm_set_g(M.GI["solomask"], solo)
    rechnen(m, 0.05)                                            # die Befehle gehen über die Schlange in den Rückruf
    m.still_seit = 0.0
    m._still_zaehlen(z)
    return m.still_seit


pruef(lage(spielt=1.0, pegel=0.0) > 0, "still, obwohl etwas klingen müsste: die Wache merkt es nicht")
pruef(lage(spielt=1.0, pegel=0.3) == 0, "es kommt Pegel – die Wache schlägt trotzdem an")
pruef(lage(spielt=0.0, pegel=0.0) == 0, "gestoppt: die Wache schlägt an, obwohl Stille richtig ist")
pruef(lage(spielt=1.0, pegel=0.0, stumm=255) == 0, "alles stumm: die Wache schlägt an, obwohl Stille gewollt ist")
pruef(lage(spielt=1.0, pegel=0.0, vol=0.0) == 0, "Summe zugedreht: die Wache schlägt an, obwohl Stille gewollt ist")
pruef(lage(spielt=1.0, pegel=0.0, stumm=0b11111110, solo=0b00000001) > 0, "Solo auf einer hörbaren Spur und trotzdem still: nicht gemerkt")
pruef(lage(spielt=1.0, pegel=0.0, stumm=0b00000001, solo=0b00000001) == 0, "Solo genau auf der stummen Spur: Stille ist dort richtig")

meldungen = []
m.melden = lambda t: meldungen.append(t)
m.still_seit = time.monotonic() - 3.0
m.still_geheilt = 0
m.still_zeit = 0.0
m.zaehler, m.wache_zaehler, m.wache_zeit, m.backend = 5, 5, time.monotonic(), 2
m.ton_wache()
rechnen(m, 0.2)
pruef(any("Ton neu gestartet" in t for t in meldungen), "beim Heilen sagt die Wache nichts im Bild")
pruef(m.laeuft, "die Wache beendet die Ton-Maschine schon beim ersten Mal (erst heilen, dann neu starten)")
pruef(m.still_seit == 0.0, "die Wache setzt ihre Uhr nicht zurück (sie schlüge gleich wieder an)")

m.still_geheilt = 5                                             # Heilen hat nicht geholfen: jetzt muss die Maschine enden
m.still_seit = time.monotonic() - 3.0
m.still_zeit = time.monotonic()
m.ton_wache()
pruef(not m.laeuft, "bleibt es still, endet die Ton-Maschine nicht (die Oberfläche startet sie sonst nie neu)")

m.laeuft = True                                                 # Ton-Rückruf steht, Ton-Server läuft
m.backend = 1
m.zaehler = m.wache_zaehler = 99
m.wache_zeit = time.monotonic() - 3.0
m.still_seit = 0.0
m.ton_wache()
pruef(not m.laeuft, "ein stehender Ton-Rückruf wird nicht gemerkt")
m.laeuft = True
m.zaehler += 1                                                  # der Rückruf läuft wieder
m.wache_zeit = time.monotonic() - 3.0
m.ton_wache()
pruef(m.laeuft, "die Wache beendet die Maschine, obwohl der Ton-Rückruf läuft")

print("4. Regler-Werte an der Grenze")
for roh, erwartet in ((float("nan"), 0.8), (float("inf"), 0.8), ("", 0.8), (None, 0.8), ("0,5", 0.8), (0.5, 0.5), (99.0, 1.5), (-99.0, 0.0)):
    v = M.regler_wert(roh, 0, 1.5, 0.02, 0.8)
    pruef(abs(v - erwartet) < 0.03, f"Regler-Wert {roh!r} ergibt {v} statt {erwartet}")
pruef(all(isinstance(M.regler_wert(x, -1, 1, 0.05, 0), float) for x in (float("nan"), "x", None, [])), "regler_wert gibt nicht immer eine Zahl zurück")

print()
print(f"{len(fehler)} von {geprueft[0]} Prüfungen schiefgegangen" if fehler else f"Ton-Wache: {geprueft[0]} Prüfungen in Ordnung")
sys.exit(1 if fehler else 0)
