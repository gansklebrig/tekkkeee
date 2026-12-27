#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extra-Spuren (ab 1.101) und die Decke der Synth-Melodie.

  1. Würfel: dieselbe Saat gibt dieselben acht Spuren – mit und ohne Extra-Spuren; jede Saat gibt immer dieselben Extra-Spuren;
     jeder Stil bekommt vier, nur aus dem Klangvorrat, nie Gesang, nichts Verbanntes, kein Instrument doppelt.
  2. Nicht zu voll: nie mehr zugleich als erlaubt (Psycore: höchstens zwei, und das nur im letzten Drop), im Aufbau niemand, der
     letzte Drop hat andere Gäste als der erste, spielt die Extra-Melodie, pausiert die zweite Stimme.
  3. Es passt: keine kleine Sekunde gegen den klingenden Hook, nichts über D6, alles in der Leiter.
  4. Projekt: Speichern → Laden verlustfrei, Beschädigtes fällt weg, ältere Projekte klingen wie immer.
  5. Kern: ohne Extra-Spuren Wert für Wert derselbe Ton; sie kommen und gehen am Taktanfang, schweigen mit ihrer Leitspur.
  6. Die Decke: keine Synth-Melodie über D6 – auch nicht im langen Bogen."""
import copy
import ctypes
import json
import os
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-extra-")
os.environ.update(TM_DATEN=TMP, TM_TON_SHM=TMP + "/zustand", TM_UI_SOCK=TMP + "/ui", TM_TON_SOCK=TMP + "/ton")

import numpy as np  # noqa: E402

import bogen  # noqa: E402
import extra  # noqa: E402
import generator  # noqa: E402
import geschmack  # noqa: E402
import klang  # noqa: E402
import maschine  # noqa: E402
import melodie  # noqa: E402
import modell as M  # noqa: E402
import zweit  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


def ohne(p):
    return json.dumps({k: v for k, v in p.items() if k not in ("extra", "extras", "extra_db")}, sort_keys=True)


print("1. Der Würfel")
wuerfe = {(st, s): generator.erzeugen(st, saat=s) for st in generator.STIL_NAMEN for s in (3, 27, 44, 71)}
echt = extra.setzen
extra.setzen = lambda *a, **k: None
try:
    gleich = all(ohne(generator.erzeugen(st, saat=27)) == ohne(wuerfe[st, 27]) for st in generator.STIL_NAMEN)
finally:
    extra.setzen = echt
pruef(gleich, "ohne die Extra-Spuren kommt aus derselben Saat derselbe Track (sie verschieben keinen Würfel)")
pruef(all(json.dumps(generator.erzeugen(st, saat=3)["extra"]) == json.dumps(wuerfe[st, 3]["extra"]) for st in ("Psycore", "Dub", "Hip-Hop")),
      "gleiche Saat, gleiche Extra-Spuren")
pruef(set(extra.STIL) == set(generator.STIL_NAMEN) and all(set(d) == set(extra.ROLLEN) | {"vier"} for d in extra.STIL.values()), "jeder Stil hat seine Instrumente")
familien = {zweit._familie("frei/" + n) for n in klang.frei_liste()}
fehlt = sorted({f for d in extra.STIL.values() for ro in extra.ROLLEN for f in d[ro]} - familien)
pruef(not fehlt, f"jedes genannte Instrument steht im Klangvorrat {fehlt or ''}")
alle = [(st, sp) for (st, _), p in wuerfe.items() for sp in p["extra"]["spuren"]]
pruef(all(len(p["extra"]["spuren"]) == 4 for p in wuerfe.values()), "jeder Wurf hat vier Extra-Spuren")
pruef(not any(sp["klang"].startswith(("frei/stimme", "frei/pad")) for _, sp in alle), "nie Gesang oder Sprache")
doppelt = [k for k, p in wuerfe.items() if len({zweit._familie(sp["klang"]) for sp in p["extra"]["spuren"]} - {zweit._familie(x.get("eigen") or "") for x in p["spuren"]}) < 4]
pruef(not doppelt, f"kein Instrument spielt in einem Track zweimal {doppelt[:3] or ''}")
mel = {zweit._familie(sp["klang"]) for _, sp in alle if sp["rolle"] == "melodie"}
pruef(len(mel) >= 18, f"Abwechslung: {len(mel)} verschiedene Instrumente als zweite Melodie in {len(wuerfe)} Würfen")

print("2. Nicht zu voll")
zuviel, aufbau, stimme, gleiche, dabei = [], [], [], 0, 0
for (st, s), p in wuerfe.items():
    p["extras"] = "voll"
    sonst, gipfel = extra.HOECHSTENS.get(st, extra.HOECHSTENS_SONST)
    drops = [i for i, t in enumerate(p["teile"]) if t["rolle"] == "drop"]
    mel_bit = next((1 << i for i, sp in enumerate(p["extra"]["spuren"]) if sp["rolle"] == "melodie"), 0)
    for i, (t, stufen) in enumerate(zip(p["teile"], p["extra"]["plan"])):
        for _, mk in stufen:
            n = bin(mk & 15).count("1")
            if n > (gipfel if drops and i == drops[-1] or not drops else sonst):
                zuviel.append((st, s, t["name"], n))
            if t["rolle"] == "aufbau" and n:
                aufbau.append((st, s, t["name"]))
            if bool(mk & mel_bit) != bool(mk & 128):
                stimme.append((st, s, t["name"]))
            if t.get("ohne_melodie") and mk & mel_bit:
                stimme.append((st, s, t["name"], "ohne Melodie"))
    if len(drops) > 1:
        dabei += 1
        gleiche += p["extra"]["plan"][drops[0]] == p["extra"]["plan"][drops[-1]]
pruef(len(wuerfe) and all(len(p["extra"]["plan"]) == len(p["teile"]) for p in wuerfe.values()), "der Plan hat für jeden Liedteil einen Eintrag")
pruef(not zuviel, f"nie mehr Stimmen zugleich als erlaubt {zuviel[:3] or ''}")
pruef(extra.HOECHSTENS["Psycore"] == (1, 2), "Psycore: höchstens eine, nur im letzten Drop zwei („höchstens eine Variation dicht“)")
pruef(not aufbau, f"im Aufbau schweigen alle {aufbau[:3] or ''}")
pruef(not stimme, f"spielt die Extra-Melodie, pausiert die zweite Stimme – und in Teilen ohne Melodie schweigt sie {stimme[:3] or ''}")
pruef(dabei > 30 and gleiche == 0, f"der letzte Drop hat immer andere Gäste als der erste ({dabei} Lieder mit zwei Drops)")
stumm_ = [k for k, p in wuerfe.items() if not any(mk & 1 << next(i for i, sp in enumerate(p["extra"]["spuren"]) if sp["rolle"] == "melodie")
                                                  for st_ in p["extra"]["plan"] for _, mk in st_) and any(t["rolle"] in ("drop", "groove") and not t.get("ohne_melodie") for t in p["teile"])]
pruef(not stumm_, f"in jedem Lied kommt die zweite Melodie mindestens einmal {stumm_[:3] or ''}")
pw = copy.deepcopy(wuerfe["Tekk", 27])
pw["extras"] = "wenig"
pruef(all(bin(extra.maske_fuer(pw, i, ab) & 15).count("1") <= 1 for i, st in enumerate(pw["extra"]["plan"]) for ab, _ in st), "„wenig“: höchstens eine")
pw["extras"] = "aus"
pruef(all(extra.maske_fuer(pw, i, 0) == 0 for i in range(len(pw["teile"]))) and not list(M.befehle_extra(pw)), "„aus“: keine, und der Kern bekommt nichts")

print("3. Es passt zum Track")
reibt, hoch, leiter, dichte = [], [], [], []
for (st, s), p in wuerfe.items():
    skala, gt = p["skala"], p["grundton"] % 12
    erlaubt = {x % 12 for x in M.SKALEN[skala]}
    for sp in p["extra"]["spuren"]:
        if sp["rolle"] not in ("melodie", "figur", "halte"):
            continue
        basis = zweit._klang.merkmal(sp["klang"])["ton"] + sp["p"]["tune"]
        for me in ("kurz", "bogen"):
            for m, d in sp[me].items():
                L, N = bogen.noten_von(p, int(m), "bogen" if me == "bogen" or sp["rolle"] != "melodie" else "kurz")
                if sp["rolle"] == "melodie":
                    dichte.append(len(d["s"]) / (d["n"] / 16))
                for k, v in d["s"].items():
                    if basis + v[1] > extra.OBEN[sp["rolle"]] + 0.6:
                        hoch.append((st, s, sp["rolle"], round(basis + v[1], 1)))
                    if v[1] % 12 not in erlaubt:
                        leiter.append((st, s, sp["rolle"], v[1]))
                    if sp["rolle"] == "melodie":
                        for n in L:
                            if n["p"] <= int(k) < n["p"] + max(1, min(n["d"], 6)) and (bogen.ton(n, skala) - v[1]) % 12 in (1, 11):
                                reibt.append((st, s, m, k))
pruef(not hoch, f"nichts klingt über der Grenze seiner Rolle (Melodie A5, Figur D6, Halteton D5) {hoch[:3] or ''}")
pruef(not leiter, f"jeder Ton liegt in der Leiter {leiter[:3] or ''}")
pruef(not reibt, f"keine kleine Sekunde gegen den klingenden Hook {reibt[:3] or ''}")
wieder, spruenge, wege = [], [], set()
for (st, s), p in wuerfe.items():
    sp = next(x for x in p["extra"]["spuren"] if x["rolle"] == "melodie")
    wege.add(sp.get("weg"))
    for m, d in sp["bogen"].items():
        for k, v in d["s"].items():
            if int(k) >= 64:
                a = d["s"].get(str(int(k) - 64))
                wieder.append(1.0 if a and a[1] == v[1] else 0.0)
        t = [d["s"][k][1] for k in sorted(d["s"], key=int)]
        spruenge += [abs(b - a) > 7 for a, b in zip(t, t[1:])]
pruef(sum(wieder) / len(wieder) >= 0.85, f"die zweite Melodie ist ein Thema: {sum(wieder) / len(wieder):.0%} der Töne kehren nach vier Takten wörtlich wieder (bis 1.102: 30–43 %)")
pruef(sum(spruenge) / len(spruenge) <= 0.08, f"sie singt statt zu springen: {sum(spruenge) / len(spruenge):.0%} Sprünge über eine Quinte (bis 1.102: 15–25 %)")
pruef(wege == set(extra.WEGE), f"auf allen fünf Wegen entstanden: {', '.join(sorted(extra.WEGE.values()))}")
pruef(1.0 <= sum(dichte) / len(dichte) <= 3.2, f"die zweite Melodie lässt Luft: im Mittel {sum(dichte) / len(dichte):.1f} Töne je Takt")

print("4. Projekt")
p = copy.deepcopy(wuerfe["Dark Psy", 27])
q = M._entpacken(json.loads(json.dumps(M._packen(p))))
pruef(q["extra"] == p["extra"] and q["extras"] == "voll", "Speichern → Laden verlustfrei")
for kaputt in (None, 5, [], {"spuren": 3}, {"spuren": [None]}, {"spuren": [{"rolle": "x", "p": {}}]}, {"spuren": [{"rolle": "perc", "p": {"vol": "laut"}, "kurz": {"2": {"n": 9999}}}], "plan": "nein"}):
    r = json.loads(json.dumps(M._packen(p)))
    r["extra"] = kaputt
    r["extras"] = kaputt if not isinstance(kaputt, dict) else "voll"
    e = M._entpacken(r)
    list(M.befehle(e))
    extra.maske_fuer(e, 0, 0)
    if isinstance(e.get("extra"), dict) and any(sp["kurz"] for sp in e["extra"]["spuren"]):
        fehler.append(f"beschädigte Angabe blieb stehen: {kaputt}")
pruef(True, "beschädigte Angaben fallen weg, nichts stürzt ab")
alt = json.loads(json.dumps(M._packen(p)))
alt.pop("extra"), alt.pop("extras")
pruef(M.extra_stufe(M._entpacken(alt)) == "aus", "ein älteres Projekt ohne die Angabe klingt wie immer (aus)")
i_mel = next(i for i, sp in enumerate(p["extra"]["spuren"]) if sp["rolle"] == "melodie")
p["spielmethode"] = "bogen"
hat = M.extra_von(p, i_mel, 2) is not None
p["muster"][2]["spuren"][5][0] = [100, 7, 2, 100, 1, 0, 0] if not p["muster"][2]["spuren"][5][0] else None
pruef(hat and M.extra_von(p, i_mel, 2) is None, "von Hand geänderte Melodie: ihr Gegenüber ruht in dieser Variation")
p = copy.deepcopy(wuerfe["Dark Psy", 27])
vorher = p["extra"]["spuren"][0]["klang"]
geschmack.raus(vorher)
neu = extra.klang_tauschen(p, 0)
pruef(neu and neu != vorher and p["extra"]["spuren"][0]["rolle"] == "melodie", f"„raus“ gibt sofort ein anderes Instrument ({vorher[5:]} → {str(neu)[5:]})")
pruef(all(sp["klang"] != vorher for s in range(12) for sp in generator.erzeugen("Dark Psy", saat=s)["extra"]["spuren"]), "und das Verbannte kommt nicht wieder")
geschmack.neutral(vorher)

print("5. Klang-Kern")
RATE, BL = 48000, 256


def laufen(p, maske=None, takte=6, eingriff=None, bereite=None):
    k = maschine.Kern(RATE)
    m = maschine.Maschine()
    m.rate, m.block, m.kern = RATE, BL, k
    k.je_block = 1 << 30
    plaetze = [(sp.get("eigen") or "") for sp in p["spuren"]] + [str((p.get("zweit") or {}).get("klang") or "")]
    plaetze += [sp["klang"] for sp in (p.get("extra") or {}).get("spuren", [])]
    for n in plaetze:
        if n.startswith("frei/") and klang.frei_slot(n[5:]) is not None:
            k.sample_setzen(klang.frei_slot(n[5:]), klang.wav_lesen(klang.frei_pfad(n[5:]), RATE))
    for b in M.befehle(p):
        m.befehl(b)
    for b in bereite or []:
        m.befehl(b)
    m.befehl({"c": "muster", "m": 2})
    if maske is not None:
        m.befehl({"c": "extra_maske", "maske": maske, "gleich": 1})
    m.befehl({"c": "play", "an": 1})
    takt = 60.0 / p["g"]["bpm"] * 4
    n = int(takte * takt * RATE / BL)
    a, b_ = np.zeros(BL, np.float32), np.zeros(BL, np.float32)
    aus, en = [], []
    e = (ctypes.c_double * 8)()
    z2 = (ctypes.c_double * 2)()
    for i in range(n):
        if eingriff:
            for b in eingriff(i * BL / RATE / takt) or []:
                m.befehl(b)
        while k.q:
            f, args = k.q.popleft()
            f(*args)
        k.lib.tm_process(BL, None, None, a.ctypes.data, b_.ctypes.data, ctypes.addressof(k.mi), 0, ctypes.addressof(k.mo), ctypes.addressof(k.nmo), 256)
        aus.append(a.copy())
        k.lib.tm_extra_energie(e)
        k.lib.tm_zweit_energie(z2)
        en.append([(i * BL / RATE) / takt] + [e[2 * j] for j in range(4)] + [z2[0]])
    return np.concatenate(aus), np.array(en)


maschine.bauen()
p = copy.deepcopy(generator.erzeugen("Tekk", saat=27))
p["spielmethode"], p["zweitstimme"], p["extras"] = "bogen", "immer", "aus"
grund, _ = laufen(p, takte=4)
p["extras"] = "voll"
stumm, _ = laufen(p, maske=0, takte=4)
pruef(np.array_equal(grund, stumm), "Maske 0: Wert für Wert derselbe Ton wie ohne Extra-Spuren")
x, en = laufen(p, maske=15, takte=4)
pruef(not np.array_equal(grund, x) and np.isfinite(x).all() and np.abs(x).max() < 1.3, "mit Maske klingt mehr – und alles bleibt endlich")
pruef(all(en[:, 1 + i].max() > 1e-4 for i in range(4)), "alle vier Extra-Spuren sind zu hören")
gesendet = []


def kommen(t):
    if t > 1.4 and not gesendet:
        gesendet.append(1)
        return [{"c": "extra_maske", "maske": 15}]
    return []


_, en = laufen(p, maske=0, takte=4, eingriff=kommen)
an = en[(en[:, 1:5].sum(axis=1) > 1e-7), 0]
pruef(len(an) and 1.98 <= an[0] <= 3.3, f"in Takt 1,4 angesagt, Einsatz erst ab dem nächsten Taktanfang (Takt {an[0] if len(an) else -1:.2f})")
_, en = laufen(p, maske=15 | 128, takte=4)
_, en2 = laufen(p, maske=15, takte=4)
pruef(en[:, 5].sum() < 1e-9 < en2[:, 5].sum(), "Bit 7: die zweite Stimme pausiert, solange die Extra-Melodie spielt")
leit = {sp["rolle"]: i for i, sp in enumerate(p["extra"]["spuren"])}
_, en = laufen(p, maske=15, takte=4, bereite=[{"c": "p", "t": 5, "k": M.PI["mute"], "v": 1.0}])
pruef(en[:, 1 + leit["melodie"]].sum() < 1e-9 < en[:, 1 + leit["perc"]].sum(), "Melodie stumm: die Extra-Melodie schweigt mit, die Percussion spielt weiter")
_, en = laufen(p, maske=15, takte=4, bereite=[{"c": "g", "k": "breakmask", "v": 15.0}])
pruef(en[:, 1 + leit["perc"]].sum() < 1e-9 < en[:, 1 + leit["melodie"]].sum(), "Drums weg: die Percussion schweigt mit, die Melodie bleibt")
k = maschine.Kern(RATE)
for args in ((-1, 5), (4, 5), (99, 99), (0, 0), (0, 8)):
    k.lib.tm_extra(*args)
k.lib.tm_extra_maske(-1, 1)
k.lib.tm_set_p(8, 0, ctypes.c_float(1.0)), k.lib.tm_set_p(13, 0, ctypes.c_float(1.0))
k.lib.tm_set_lang(0, 6, 16, b"\0" * 112)
pruef(True, "Unsinn wird abgewiesen")

print("6. Die Decke der Synth-Melodie")
drueber, geprueft = [], 0
for st in ("Psycore", "Dark Psy", "Psytrance", "Hi-Tech", "Tekk", "Acid"):
    for s in range(200, 212):
        p = generator.erzeugen(st, saat=s)
        q = p["spuren"][5]["p"]
        if q["typ"] < 0.5:
            continue
        basis = M.grundton_midi(p) + 12 * int(q["okt"]) + q["tune"]
        geprueft += 1
        linien = [d["s"].values() for d in p["bogen"]["muster"].values()] + [[x for x in mu["spuren"][5][:mu["len"]] if x] for mu in p["muster"][:13]]
        top = max((basis + v[1] for li in linien for v in li), default=0)
        if top > melodie.LEAD_HOCH + 2:
            drueber.append((st, s, top))
pruef(geprueft > 40 and not drueber, f"keine Synth-Melodie über D6, auch nicht im langen Bogen ({geprueft} Würfe) {drueber[:4] or ''}")

print("\nFEHLER:\n  " + "\n  ".join(fehler) if fehler else "\nAlles in Ordnung")
sys.exit(1 if fehler else 0)
