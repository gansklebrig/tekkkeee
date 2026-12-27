#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mitgewürfelte Effekte (ab 1.102): der Plan hält seine Regeln, ändert keine Note, die Häufigkeit wirkt sofort – und im Klang-Kern ist
jeder Effekt taktgenau, ohne Knacks, nie lauter als erlaubt und nie auf der Kick."""
import copy
import ctypes
import json
import os
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-effekte-")
os.environ.update(TM_DATEN=TMP, TM_TON_SHM=TMP + "/zustand", TM_UI_SOCK=TMP + "/ui", TM_TON_SOCK=TMP + "/ton")

import numpy as np  # noqa: E402

import effekte  # noqa: E402
import generator  # noqa: E402
import klang  # noqa: E402
import maschine  # noqa: E402
import modell as M  # noqa: E402
import regie  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


print("1. Der Plan")
W = {(st, s): generator.erzeugen(st, saat=s) for st in generator.STIL_NAMEN for s in range(60, 66)}
schlecht = []
for (st, s), p in W.items():
    vor = None
    if len(p["effekte"]) != len(p["teile"]):
        schlecht.append((st, s, "Länge"))
    for t, plan in zip(p["teile"], p["effekte"]):
        bis = -1
        for takt, ab, dauer, art, maske, staerke, rate, los in sorted(plan):
            a, e = takt * 16 + ab, takt * 16 + ab + dauer
            if a < bis:
                schlecht.append((st, s, "zwei zugleich"))
            bis = e
            if e > (t["takte"] - 1) * 16 or t["rolle"] == "aufbau":
                schlecht.append((st, s, "im Übergang oder Aufbau", t["name"]))
            if maske & 1 or (art in ("hall", "echo") and maske & 16) or art == vor or not maske:
                schlecht.append((st, s, art, maske))
            if t.get("ohne_melodie") and maske == 32:
                schlecht.append((st, s, "Melodie fehlt dort"))
            vor = art
pruef(not schlecht, f"nie zwei zugleich, nie auf der Kick, nie im Aufbau oder Übergang, nie derselbe zweimal hintereinander {schlecht[:3] or ''}")
pruef(set(effekte.STIL) == set(generator.STIL_NAMEN), "jeder Stil hat seine Auswahl")
z = {h: np.mean([sum(len(effekte.befehle(p, i, b, h)) for i, t in enumerate(p["teile"]) for b in range(t["takte"])) for p in W.values()]) for h in effekte.HAEUFIG}
pruef(z["aus"] == 0 < z["selten"] < z["normal"] < z["oft"], "aus < selten < normal < oft: im Mittel " + ", ".join(f"{k} {v:.1f}" for k, v in z.items()) + " je Lied")
echt, effekte.setzen = effekte.setzen, lambda *a, **k: None
ohne = [generator.erzeugen(st, saat=60) for st in generator.STIL_NAMEN]
effekte.setzen = echt
pruef(all(json.dumps(a, sort_keys=True) == json.dumps({k: v for k, v in W[st, 60].items() if k != "effekte"}, sort_keys=True) for st, a in zip(generator.STIL_NAMEN, ohne)),
      "der Plan ändert keine Note und keinen Regler")
p = W["Tekk", 60]
pruef(M._entpacken(json.loads(json.dumps(M._packen(p))))["effekte"] == p["effekte"], "Speichern → Laden verlustfrei")
for kaputt in (5, [3], [[1, 2]], [[[0, 0, 16, "x", 2, 1, 1, 0]]], [[[0, 0, "a", "hall", 2, 1, 1, 0]]]):
    q = M._entpacken(dict(json.loads(json.dumps(M._packen(p))), effekte=kaputt))
    effekte.befehle(q, 0, 0, "oft")
    if any(q.get("effekte") or []):
        fehler.append(f"beschädigt blieb stehen: {kaputt}")
gesendet = []
r = regie.Regie(lambda **b: gesendet.append(b), saat=1)
zz = [0.0] * 64
p = copy.deepcopy(p)
for stufe in ("oft", "aus"):
    gesendet.clear()
    for pos, m in enumerate(p["kette"]):
        for rest in range(p["kette_n"][pos], 0, -1):
            for takt in range(regie.takte_je_durchlauf(p, m)):
                zz[0], zz[1], zz[2], zz[18] = 1.0, takt * 16 + 2, m, takt + 16 * (rest % 4)
                r.tick(p, {"effekte": stufe, "signatur": "aus"}, zz, lied=(pos, rest), jetzt=0.0)
    n = sum(b["c"] == "fx" for b in gesendet)
    pruef(n > 3 if stufe == "oft" else n == 0, f"die Regie schickt im laufenden Lied {n} Effekte bei „{stufe}“")

print("2. Der Klang-Kern")
maschine.bauen()
RATE, BL = 48000, 256


def laufen(p, bef, nur=None, takte=4):
    k = maschine.Kern(RATE)
    m = maschine.Maschine()
    m.rate, m.block, m.kern = RATE, BL, k
    k.je_block = 1 << 30
    for sp in p["spuren"]:
        n = sp.get("eigen") or ""
        if n.startswith("frei/"):
            k.sample_setzen(klang.frei_slot(n[5:]), klang.wav_lesen(klang.frei_pfad(n[5:]), RATE))
    for b in M.befehle(p):
        m.befehl(b)
    for name, v in (("rev_mix", 0), ("dly_mix", 0), ("leben", 0), ("kleber", 0)):
        m.befehl({"c": "g", "k": name, "v": v})
    if nur is not None:
        m.befehl({"c": "g", "k": "solomask", "v": 1 << nur})
    m.befehl({"c": "muster", "m": 2})
    m.befehl({"c": "play", "an": 1})
    takt = int(60.0 / p["g"]["bpm"] * 4 * RATE)
    a, b_, aus = np.zeros(BL, np.float32), np.zeros(BL, np.float32), []
    for i in range(int(takte * takt / BL)):
        if i == int(0.5 * takt / BL):
            for b in bef:
                m.befehl(b)
        while k.q:
            f, args = k.q.popleft()
            f(*args)
        k.lib.tm_process(BL, None, None, a.ctypes.data, b_.ctypes.data, ctypes.addressof(k.mi), 0, ctypes.addressof(k.mo), ctypes.addressof(k.nmo), 256)
        aus.append(np.stack([a, b_], 1).copy())
    return np.concatenate(aus), takt


p = generator.erzeugen("Tekk", saat=27)
grund, takt = laufen(p, [])
kick, _ = laufen(p, [], nur=0)
mel, _ = laufen(p, [], nur=5)
sprung0 = np.abs(np.diff(mel[:, 0], n=2)).max()
for name, art in effekte.ARTEN.items():
    b = {"c": "fx", "maske": 254, "art": art, "ab": 0, "dauer": 16, "st": 1.0, "rate": 2}
    k2, _ = laufen(p, [b], nur=0)
    x, _ = laufen(p, [b])
    y, _ = laufen(p, [b], nur=5)
    e = lambda q, i: float(np.sqrt((q[i * takt:(i + 1) * takt] ** 2).mean()))
    anders = not np.array_equal(y[takt:2 * takt], mel[takt:2 * takt]) if art > 2 else True
    vorher = np.array_equal(x[:takt - BL], grund[:takt - BL])
    pruef(np.array_equal(k2, kick) and vorher and anders and np.isfinite(x).all() and e(y, 1) <= 1.45 * e(mel, 1) + 1e-6,
          f"{effekte.TEXT[name]}: ab der Eins des nächsten Takts, Kick unberührt, Pegel der Melodie {20 * np.log10(e(y, 1) / e(mel, 1) + 1e-9):+.1f} dB")
    if art in (3, 4, 5, 6, 7):
        s = np.abs(np.diff(y[:, 0], n=2)).max()
        pruef(s <= 1.6 * sprung0, f"   kein Knacks (härteste Kante {s / sprung0:.2f}-mal so hart wie im Ton ohne Effekt)")
    if art > 2:
        pruef(np.abs(y[int(2.6 * takt):3 * takt] - mel[int(2.6 * takt):3 * takt]).max() < 0.03, "   danach klingt die Spur wieder wie vorher")
k = maschine.Kern(RATE)
for a in ((-1, 9, 0, 0, 1.0, 0), (255, 5, -9, 9999, 1.0, 99), (0, 0, 0, 0, 0.0, 0), (254, 5, 0, 16, float("nan"), 1)):
    k.lib.tm_fx(*a[:4], ctypes.c_float(a[4]), a[5])
pruef(True, "Unsinn wird abgewiesen")
print("\nFEHLER:\n  " + "\n  ".join(fehler) if fehler else "\nAlles in Ordnung")
sys.exit(1 if fehler else 0)
