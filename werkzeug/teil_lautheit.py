#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lautheit je Liedteil (ab 1.49): rechnet einen Track am echten Klang-Kern und misst Intro, Aufbau, Drop, Breakdown, Groove und
Outro einzeln – kurzzeitig (3 s, wie die Anzeige) und über den ganzen Teil.

Dafür gebaut: „kein Liedteil vor dem ersten Drop ist lauter als der Drop“. Bis 1.47 war genau das in der Psy-Familie kaputt
(das Intro wurde in einzelnen Würfen 6–8 dB lauter als der Drop); die Ursache lag in der Lautheits-Regelung des Masterings,
nicht in der Melodie – siehe ANLEITUNG.md „Neu in 1.49“.

  python3 werkzeug/teil_lautheit.py [--stile Psycore,Dark Psy] [--saaten 3] [--ab 21] [--art Klassisch] [--sek 90]
                                    [--aus messung.json] [--verlauf]

Ohne Soundkarte, ohne Zynthian. teile_messen() benutzt auch der Test tests/liedteil_test.py."""
import json
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
sys.path.insert(0, HIER)

import numpy as np  # noqa: E402

import abgleich as A  # noqa: E402
import generator  # noqa: E402
import lied_hoerprobe as LH  # noqa: E402

RATE, BLOCK = A.RATE, A.BLOCK


def _lautheit(x):
    """Lautheit eines Ausschnitts in LUFS (K-Gewichtung, ohne Tor – ein Liedteil ist zu kurz für ein Tor)"""
    if len(x) < BLOCK:
        return -70.0
    k = A._k_gewichtung(np.asarray(x, np.float64))
    return float(-0.691 + 10 * np.log10((k ** 2).sum(axis=1).mean() + 1e-12))


def _kurz(x, fenster=3.0, schritt=0.5):
    """Kurzzeit-Lautheit (3 s, alle 0,5 s) eines Ausschnitts → Array (leer, wenn er zu kurz ist)"""
    if len(x) < int(0.4 * RATE):
        return np.array([])
    k = A._k_gewichtung(np.asarray(x, np.float64))
    q = np.concatenate([[0.0], np.cumsum((k ** 2).sum(axis=1))])
    n = min(int(fenster * RATE), len(k))
    h = max(1, int(schritt * RATE))
    anf = np.arange(0, max(1, len(k) - n + 1), h)
    return -0.691 + 10 * np.log10((q[anf + n] - q[anf]) / n + 1e-12)


def teile_messen(stil, saat, sek=90.0, art="Klassisch", einst=None, methode=None, zweit=None, projekt=None, verlauf=False):
    """Einen Track rechnen und je Liedteil messen → (Liste der Teile, Projekt).

    Je Teil: {nr, name, rolle, von, bis, lufs, kurz_max, spitze}. Mit verlauf=True zusätzlich je 100 ms
    (sek, Lautheit am Ausgang, Begrenzer, Verstärkung der Lautheits-Regelung) unter dem Schlüssel „verlauf“."""
    p = projekt or generator.erzeugen(stil, saat=saat, art=art)
    p.setdefault("extras", "voll")                          # (ab 1.101) gemessen wird, was man hört: mit den Extra-Spuren
    if methode:
        p["spielmethode"] = methode
    if zweit:
        p["zweitstimme"] = zweit
    LH.stauchen(p, sek)
    m, lg = A.maschine_fuer(p)
    lauf = LH.Lauf(p, None, m=m)
    for b in lg:
        m.befehl(b)
    A.einstellungen_senden(m, p, einst)
    n = int(sek * RATE / BLOCK)
    aus = np.zeros((n * BLOCK, 2), np.float32)
    a, b_ = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)
    marken, spur = [], []
    for i in range(n):
        z = lauf.schritt(a, b_)
        aus[i * BLOCK:(i + 1) * BLOCK, 0] = a
        aus[i * BLOCK:(i + 1) * BLOCK, 1] = b_
        l = lauf.regie.lag
        marken.append((l["nr"], l["teil"]["name"], l["teil"]["rolle"]) if l else None)
        if verlauf:
            spur.append((round(i * BLOCK / RATE, 2), round(float(z[42]), 2), round(float(z[44]), 2), round(float(z[48]), 2)))
    teile, letzt = [], None
    for i, mk in enumerate(marken):                      # gleiche Teil-Nummer in Folge = ein Teil
        if mk is None:
            continue
        if letzt is None or mk[0] != letzt:
            teile.append({"nr": mk[0], "name": mk[1], "rolle": mk[2], "i0": i, "i1": i + 1})
            letzt = mk[0]
        else:
            teile[-1]["i1"] = i + 1
    for t in teile:
        seg = aus[t["i0"] * BLOCK:t["i1"] * BLOCK]
        kl = _kurz(seg)
        t["von"], t["bis"] = round(t["i0"] * BLOCK / RATE, 2), round(t["i1"] * BLOCK / RATE, 2)
        t["lufs"] = round(_lautheit(seg), 2)
        t["kurz_max"] = round(float(kl.max()), 2) if len(kl) else None
        t["spitze"] = round(float(20 * np.log10(np.abs(seg).max() + 1e-12)), 2)
        del t["i0"], t["i1"]
    if verlauf and teile:
        teile[0]["verlauf"] = spur
    return teile, p


def vor_dem_drop(teile):
    """→ (Abstand in LU, Abstand der Kurzzeit-Lautheit, Name des lautesten Teils) – positiv heißt: vor dem ersten Drop war ein
    Teil lauter als der Drop. Ohne Drop oder ohne Teil davor: (None, None, None)."""
    drops = [t for t in teile if t["rolle"] == "drop"]
    if not drops:
        return None, None, None
    d0 = drops[0]
    vor = teile[:teile.index(d0)]
    if not vor:
        return None, None, None
    s1 = max(vor, key=lambda t: t["lufs"])
    s2 = max(vor, key=lambda t: t["kurz_max"] if t["kurz_max"] is not None else -70.0)
    return (round(s1["lufs"] - d0["lufs"], 2),
            round((s2["kurz_max"] or -70.0) - (d0["kurz_max"] or -70.0), 2), s1["name"])


def text(stil, saat, art, teile):
    z = [f"--- {stil} · Saat {saat} · Art {art}"]
    for t in teile:
        z.append(f"   {t['name']:<13} {t['rolle']:<10} {t['von']:6.1f}–{t['bis']:6.1f} s   {t['lufs']:7.2f} LUFS   "
                 f"kurz {t['kurz_max']}   Spitze {t['spitze']:6.2f} dB")
    d, dk, name = vor_dem_drop(teile)
    if d is not None:
        z.append(f"   vor dem ersten Drop am lautesten: {name} – {d:+.2f} LU (kurz {dk:+.2f})")
    return "\n".join(z)


def main():
    import argparse
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("--stile", default="Psytrance,Dark Psy,Psycore,Hi-Tech")
    ap.add_argument("--saaten", type=int, default=3)
    ap.add_argument("--ab", type=int, default=21)
    ap.add_argument("--art", default="Klassisch")
    ap.add_argument("--sek", type=float, default=90.0)
    ap.add_argument("--aus", default="")
    ap.add_argument("--verlauf", action="store_true")
    ns = ap.parse_args()
    alles = []
    for stil in ns.stile.split(","):
        for saat in range(ns.ab, ns.ab + ns.saaten):
            teile, p = teile_messen(stil, saat, ns.sek, ns.art, verlauf=ns.verlauf)
            print(text(stil, saat, ns.art, teile), flush=True)
            d, dk, name = vor_dem_drop(teile)
            alles.append({"stil": stil, "saat": saat, "art": ns.art, "form": p.get("form"), "d_lufs": d, "d_kurz": dk,
                          "teil": name, "teile": teile})
            if ns.aus:
                with open(ns.aus, "w", encoding="utf-8") as f:
                    json.dump(alles, f, ensure_ascii=False, indent=1)
    schlimm = [d for d in alles if (d["d_lufs"] or -99) > 0]
    print(f"\n{len(schlimm)} von {len(alles)} Würfen: ein Teil vor dem ersten Drop ist lauter als der Drop")
    for d in sorted(schlimm, key=lambda d: -d["d_lufs"]):
        print(f"   {d['stil']:<16} {d['saat']:4}  +{d['d_lufs']:.2f} LU  (kurz {d['d_kurz']:+.2f})  {d['teil']}  {d['form']}")


if __name__ == "__main__":
    main()
