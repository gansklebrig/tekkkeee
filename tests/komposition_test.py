#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Aus einem Guss (ab 1.104): Motiv, Signatur-Moment und B-Teil – im Projekt, in der Regie und am Klang-Kern."""
import copy
import json
import os
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HIER), os.path.join(os.path.dirname(HIER), "werkzeug")]
os.environ.setdefault("TM_DATEN", tempfile.mkdtemp(prefix="tekk-komp-"))
import numpy as np  # noqa: E402

import generator as G  # noqa: E402
import komposition as K  # noqa: E402
import modell as M  # noqa: E402
import regie  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


print("1. Im Projekt")
STILE = [s for s in G.STIL_NAMEN if s != "Dub"]
wuerfe = {(st, s): G.erzeugen(st, saat=s) for st in STILE for s in range(700, 706)}
n = len(wuerfe)
pruef(sum("motiv" in p for p in wuerfe.values()) >= 0.85 * n, "fast jeder Track hat ein Motiv")
mit_drop = [p for p in wuerfe.values() if any(t["rolle"] == "drop" for t in p["teile"][1:])]
pruef(all(p.get("signatur") in K.SIGNATUREN for p in mit_drop), "jeder Track mit einem Drop, auf den etwas zuläuft, hat einen Signatur-Moment")
pruef(len({p["signatur"] for p in mit_drop}) == len(K.SIGNATUREN), "alle Signatur-Arten kommen vor")
b_ = [p for p in wuerfe.values() if "b_teil" in p]
pruef(len(b_) >= 0.55 * n, f"die meisten Tracks haben einen B-Teil ({len(b_)} von {n})")
pruef(all(p["teile"][p["b_teil"]["teil"]]["rolle"] == "drop" and p["b_teil"]["ab"] < p["teile"][p["b_teil"]["teil"]]["takte"] for p in b_), "er liegt immer in einem Drop")
pruef(all(p["b_teil"]["stufen"] != (p["akkorde"]["stufen"][:p["akkorde"]["n"]] * 4)[:4] for p in b_), "seine Akkorde sind andere als die des Tracks")
pruef(all(x % 12 in M.SKALEN[p["skala"]] for p in b_ for x in p["b_teil"]["stufen"]), "und stehen in der Tonleiter")
pruef(all("b_teil" not in G.erzeugen("Dub", saat=s) and "signatur" not in G.erzeugen("Dub", saat=s) for s in (1, 2)), "Dub bleibt, wie er ist")
p = b_[0]
pruef(all(M._entpacken(json.loads(json.dumps(M._packen(p)))).get(k) == p.get(k) for k in ("motiv", "signatur", "b_teil")), "Speichern und Laden behält alles")
kaputt = dict(M._packen(p), motiv={"e": [99], "k": "x"}, signatur="quatsch", b_teil={"teil": -1, "stufen": [None]})
q = M._entpacken(json.loads(json.dumps(kaputt)))
pruef(not any(k in q for k in ("motiv", "signatur", "b_teil")), "Kaputtes fällt beim Laden weg")
gleich = G.erzeugen(p["stil"], saat=p["saat"])
pruef(all(gleich.get(k) == p.get(k) for k in ("motiv", "signatur", "b_teil", "extra")), "gleiche Saat, gleicher Track")
figuren = [(p, x) for p in wuerfe.values() if p.get("motiv") for x in p["extra"]["spuren"] if x["rolle"] == "figur"]
treu = 0
for p, x in figuren:
    d = next(iter(x["kurz"].values()))
    hier = {int(k) % 16 for k in d["s"] if int(k) < 48}
    e = p["motiv"]["e"]
    treu += hier <= {a // 2 + h for a in e for h in (0, 8)} or hier <= {(a + 2) % 16 for a in e}
pruef(treu == len(figuren), f"die Begleitfigur spricht den Rhythmus des Motivs ({treu} von {len(figuren)})")

print("2. In der Regie")


def lauf(p, einst=None, saat=3):
    """Das Lied Takt für Takt durch die Regie → [(Takt, Teil, Takt im Teil, Befehl)]"""
    raus, wo = [], [None]
    R = regie.Regie(lambda **k: raus.append((wo[0], k)), saat=saat)
    e = dict(regie.STANDARD, **(einst or {}))
    t = 0
    for i, (m, nn) in enumerate(zip(p["kette"], p["kette_n"])):
        tpp = regie.takte_je_durchlauf(p, m)
        for d in range(nn):
            for b in range(tpp):
                z = [0.0] * 64
                z[0], z[1], z[2], z[18] = 1.0, float(b * 16 + 2), float(m), float(b + 100 * t)
                l = regie.lage(p, i, nn - d, b)
                wo[0] = (t, l["nr"], l["b"], l["T"], l["teil"]["rolle"])
                R.tick(p, e, z, lied=(i, nn - d), jetzt=t * 1.5)
                t += 1
    return raus, R


gut = alle = 0
b_ok = True
gleich_ok = True
for p in mit_drop:
    raus, R = lauf(p)
    teile = regie.teile(p)
    grenzen = [i for i in range(len(teile)) if teile[i]["rolle"] == "drop"]         # (der erste zählt mit: am Ende beginnt das Lied von vorn)
    da = [v for v in R.verlauf if v[1] == "signatur"]
    alle += len(grenzen)
    gut += len(da)
    b = p.get("b_teil")
    if b:
        soll = teile[b["teil"]]["takte"] - b["ab"]
        an = [w for w, k in raus if k["c"] == "folge_b" and k["n"]]
        b_ok &= len(an) == soll and all((w[1], w[2] + 1) >= (b["teil"], b["ab"]) or w[1] == b["teil"] - 1 for w in an)
pruef(gut == alle, f"vor jedem Drop kommt der Signatur-Moment ({gut} von {alle})")
pruef(b_ok, "die andere Akkordfolge gilt genau im B-Teil")
aus = [k for p in mit_drop[:20] for _, k in lauf(p, {"signatur": "aus", "b_teil": "aus", "motiv_fills": "aus"})[0]]
ohne = [v for p in mit_drop[:20] for v in lauf(p, {"signatur": "aus", "motiv_fills": "aus"})[1].verlauf if v[1] == "signatur" or str(v[2]).startswith("motiv")]
pruef(not any(k["c"] == "folge_b" and k["n"] for k in aus) and not ohne, "alles lässt sich abschalten")
fills = [v[2] for p in mit_drop for v in lauf(p)[1].verlauf if v[1] == "fill"]
mo = sum(str(f).startswith("motiv") for f in fills)
pruef(0.05 < mo / len(fills) < 0.45, f"ein Teil der Fills spricht das Motiv ({mo} von {len(fills)})")
pruef("motiv_bass" in fills and ("motiv" in fills or "motiv_gross" in fills), "auf den Trommeln und im Bass")

print("3. Am Klang-Kern")
import abgleich as A  # noqa: E402

p = next(p for p in b_ if p["b_teil"]["ab"] == 0 and p["spuren"][4]["p"]["folgt"] and p["stil"] in ("Psycore", "Hardtekk", "Tekk", "Dark Psy"))
for art in K.SIGNATUREN:
    q = copy.deepcopy(p)
    q["signatur"], q["extras"], q["spielmethode"] = art, "voll", "bogen"
    if art not in K.OHNE_MOTIV and not q.get("motiv"):
        continue
    i = q["b_teil"]["teil"]
    ab = q["kette_teil"].index(i)                               # nur der Weg in den letzten Drop: der Eintrag davor und der Drop
    for k in ("kette", "kette_n", "kette_teil"):
        q[k] = q[k][ab - 1:ab + 1]
    q["kette_n"] = [1 if q["muster"][q["kette"][0]]["len"] >= 64 else 2, 2]
    q["kette_teil_zu"] = list(q["kette"])
    takt = 240.0 / q["g"]["bpm"]
    vor = q["kette_n"][0] * q["muster"][q["kette"][0]]["len"] // 16
    m, _ = A.maschine_fuer(q)
    L = A.LH.Lauf(q, None, m=m)
    A.einstellungen_senden(m, q, None)
    x = L.rechnen(takt * (vor + 3))
    sek = lambda a, b: x[int(a * A.RATE):int(b * A.RATE)]     # noqa: E731
    kurz = [float(np.sqrt(np.mean(sek(t, t + 0.3) ** 2))) for t in np.arange(takt * (vor - 1), takt * vor - 0.3, 0.05)]
    drop = float(np.sqrt(np.mean(sek(takt * vor, takt * (vor + 1)) ** 2)))
    letzt = float(np.sqrt(np.mean(sek(takt * (vor - 0.5), takt * vor) ** 2)))
    still = 20 * np.log10(min(kurz) + 1e-9)
    pruef(still > -45 and np.isfinite(x).all() and np.abs(x).max() <= 1.0, f"{art}: nie still ({still:.0f} dBFS), nie übersteuert")
    pruef(drop > letzt, f"{art}: der Drop ist lauter als der Augenblick davor (+{20 * np.log10(drop / (letzt + 1e-9)):.1f} dB)")
    if art == "ruf":
        s0 = [k for _, k in L.befehle if k["c"] == "folge_b" and k["n"]]
        pruef(bool(s0), "der B-Teil kommt am Kern an")
print("Alles in Ordnung" if not fehler else f"{len(fehler)} FEHLER: " + " | ".join(fehler))
sys.exit(1 if fehler else 0)
