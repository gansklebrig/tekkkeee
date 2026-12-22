#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Hörproben für „Mitspielen: Tekk hört zu“ (ab 1.48): ein künstlicher Handpan-Part über einem Track, je einmal mit
„hört zu“ aus und mit den drei Antwort-Arten – am echten Klang-Kern mit Regie und Mastering „Auftritt“.

  python3 werkzeug/hoert_hoerprobe.py ORDNER [--stile Ambient-Techno,Downtempo] [--saat 7] [--sek 90]

Der Handpan-Part ist ein **Platzhalter**: ein berechneter Glocken-/Sinus-Klang (Grundton + zwei Teiltöne, kurzer Anschlag,
langer Ausklang) – keine Aufnahme einer echten Handpan. Er spielt Phrasen in D-Moll/Kurd mit Pausen dazwischen, genau die
MIDI-Noten, die auch der Zuhörer zu hören bekommt, und wird dem fertigen Ton zugemischt (am Gerät kommt er über die
Klinke der Soundkarte herein).

Geschrieben werden je Stil und Fassung eine MP3 und messwerte.json mit dem Pegelverlauf der Melodie-Spur über die Zeit und
den Zeitpunkten spielt / Pause / Antwort."""
import ctypes
import json
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
sys.path.insert(0, HIER)

import numpy as np  # noqa: E402

import abgleich  # noqa: E402
import generator  # noqa: E402
import lied_hoerprobe as LH  # noqa: E402
import mastering  # noqa: E402
import mitspiel  # noqa: E402
import modell as M  # noqa: E402

RATE, BLOCK = LH.RATE, LH.BLOCK
# Fassungen: (Name, hört zu an?, Platz machen, Antwort)
FASSUNGEN = (("aus", False, "mittel", "Hook"),
             ("an-mittel-hook", True, "mittel", "Hook"),
             ("an-ganz-echo", True, "ganz", "Echo"),
             ("an-mittel-frage-antwort", True, "mittel", "Frage–Antwort"))
# D Kurd (Ding D3 + Tonfelder) – die Skala der Handpan des Nutzers
D_KURD = [50, 57, 58, 60, 62, 64, 65, 67, 69]
PHRASEN = (                                        # (Töne als Platz in D_KURD, Dauer in Sechzehnteln) – vier Phrasen, dazwischen Pausen
    [(0, 2), (4, 2), (6, 2), (4, 2), (2, 2), (0, 4)],
    [(4, 1), (5, 1), (6, 2), (8, 2), (6, 2), (4, 4), (2, 4)],
    [(0, 4), (3, 2), (4, 2), (7, 4)],
    [(6, 1), (7, 1), (8, 1), (7, 1), (6, 2), (4, 2), (2, 2), (0, 6)],
)


def handpan_noten(takt_s, dauer):
    """Der Part: Phrase (2 Takte) – Pause (2 Takte) – nächste Phrase … → [(Zeit, MIDI-Note, Stärke)]"""
    s16 = takt_s / 16.0
    raus, t, i = [], takt_s, 0                     # (nach einem Takt Vorlauf setzt er ein)
    while t < dauer - takt_s:
        ph = PHRASEN[i % len(PHRASEN)]
        z = t
        for j, (k, d) in enumerate(ph):
            raus.append((z, D_KURD[k], 116 if j == 0 else (104 if d >= 2 else 92)))
            z += d * s16
        t = z + 2 * takt_s                         # zwei Takte Pause
        i += 1
    return raus


def handpan_ton(noten, n, takt_s):
    """Der Platzhalter-Klang: Grundton + Oktave + Duodezime, kurzer Anschlag, langer Ausklang → Stereo (n, 2)"""
    x = np.zeros(n, np.float64)
    for zeit, note, vel in noten:
        ab = int(zeit * RATE)
        laenge = int(min(2.6, 2.2 * takt_s) * RATE)
        if ab + laenge > n:
            laenge = n - ab
        if laenge <= 100:
            continue
        f0 = 440.0 * 2.0 ** ((note - 69) / 12.0)
        tt = np.arange(laenge) / RATE
        v = (vel / 127.0) ** 1.5
        klang = np.zeros(laenge)
        for teil, pegel, zerfall in ((1.0, 1.0, 1.6), (2.0, 0.42, 1.1), (3.0, 0.18, 0.8), (4.02, 0.08, 0.55)):
            klang += pegel * np.sin(2 * np.pi * f0 * teil * tt) * np.exp(-tt / zerfall)
        klang *= 1.0 - np.exp(-tt / 0.004)         # weicher Anschlag (kein Knacks)
        x[ab:ab + laenge] += 0.16 * v * klang
    return np.stack([x * 0.92, x * 1.0], axis=1)   # ein Hauch rechts (wie ein Mikrofon neben der Pan)


def probe_kette(p, sek):
    """Eine Kette, in der die Melodie durchgehend spielt: Groove · Drop · Groove · Drop (mit Liedteilen für die Regie)"""
    takte_ziel = sek * p["g"]["bpm"] / 240.0
    hat = lambda m: any(p["muster"][m]["spuren"][5])           # noqa: E731
    groove = next((m for m in (1, 4, 5, 10) if hat(m)), 1)
    plan = [(groove, 8, "Groove", "groove", 0.6), (2, 16, "Drop", "drop", 1.0), (groove, 8, "Groove 2", "groove", 0.7),
            (8 if hat(8) else 2, 16, "Drop 2", "drop", 1.0), (2, 16, "Drop 3", "drop", 1.0)]
    kette, kn, kt, teile, summe = [], [], [], [], 0
    for m, takte, name, rolle, en in plan:
        if summe >= takte_ziel - 2 and len(kette) >= 2:
            break
        kette.append(m)
        kn.append(max(1, takte // 2))
        kt.append(len(teile))
        teile.append({"name": name, "rolle": rolle, "energie": en, "takte": takte})
        summe += takte
    p["kette"], p["kette_n"], p["kette_teil"], p["teile"], p["kette_teil_zu"] = kette, kn, kt, teile, list(kette)
    return summe


def eine(stil, saat, sek, ordner, m_kern=None, grundton=2):
    """→ (Messwerte, Maschine) – alle vier Fassungen desselben Tracks"""
    zeile = {"stil": stil, "saat": saat, "grundton": "D", "fassungen": {}}
    for name, an, platz, antwort in FASSUNGEN:
        p = generator.erzeugen(stil, saat=saat, grundton=grundton)
        generator.spielweisen(p, stil, saat)
        probe_kette(p, sek)
        bpm = float(p["g"]["bpm"])
        takt_s = mitspiel.takt_sekunden(bpm)
        noten = handpan_noten(takt_s, sek)
        lauf = LH.Lauf(p, None, m=m_kern)
        m_kern = lauf.m
        lauf.m.befehl({"c": "master", "w": mastering.werte({"master_laut": "auftritt"}, stil)})
        ms = mitspiel.Mitspiel()
        e = dict(mitspiel.STANDARD, hoert_zu=an, hoert_platz=platz, hoert_antwort=antwort, hoert_dynamik=True)
        energie = (ctypes.c_double * 8)()
        n_bl = int(sek * RATE / BLOCK)
        aus = np.zeros((n_bl * BLOCK, 2), np.float32)
        a_, b_ = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)
        kurve, ereignisse, i_n, zusatz_an, zustand = [], [], 0, False, ""
        for i in range(n_bl):
            t = i * BLOCK / RATE
            while i_n < len(noten) and noten[i_n][0] <= t:
                if an:
                    ms.note(noten[i_n][1], noten[i_n][2], t)
                i_n += 1
            if an:
                z_ = lauf.m.kern.zu
                plan = ms.takt(t, e, p, int(z_[2]), bpm, int(z_[18]), int(z_[1]), bool(z_[0] > 0.5))
                lauf.versatz_dazu = plan["versatz"]
                if plan["antwort_aus"] and zusatz_an:
                    zusatz_an = False
                    lauf.regie.antwort_aus()
                    ereignisse.append((round(t, 2), "Antwort zu Ende"))
                if plan["antwort"] and lauf.regie.antwort_frei():
                    s_, l_, nm = plan["antwort"]
                    if lauf.regie.antwort_senden({5: s_}, l_):
                        zusatz_an = True
                        ereignisse.append((round(t, 2), f"Antwort: {nm} ({l_ // 16} Takt(e), ab dem nächsten Taktanfang)"))
                if plan["zustand"] != zustand:
                    zustand = plan["zustand"]
                    ereignisse.append((round(t, 2), {"spielt": "er spielt", "pause": "Pause", "antwortet": "Antwort läuft", "still": "still"}[zustand]))
            lauf.schritt(a_, b_)
            aus[i * BLOCK:(i + 1) * BLOCK, 0] = a_
            aus[i * BLOCK:(i + 1) * BLOCK, 1] = b_
            lauf.m.kern.lib.tm_spur_energie(energie)
            kurve.append(float(energie[5]))
        # Pegelverlauf der Melodie in halben Sekunden
        je = int(0.5 * RATE / BLOCK)
        pegel = []
        for k in range(0, len(kurve) - je, je):
            s_ = sum(kurve[k:k + je])
            pegel.append([round(k * BLOCK / RATE, 1), round(10.0 * float(np.log10(s_ + 1e-12)), 1)])
        # den Platzhalter-Handpan zumischen und schreiben
        hp = handpan_ton(noten, len(aus), takt_s)
        x = np.asarray(aus, np.float64) + hp
        spitze = float(np.max(np.abs(x)))                      # der Platzhalter kommt zum fertig gemasterten Ton dazu:
        if spitze > 0.89:                                      # die Summe einmal auf −1 dBFS bringen (sonst klippt es)
            x *= 0.89 / spitze
        x = np.clip(x, -1.0, 1.0).astype(np.float32)
        datei = f"{abgleich.dateiname(stil)}-{name}.mp3"
        abgleich.mp3_schreiben(os.path.join(ordner, datei), x)
        w = abgleich.messen(np.asarray(x, np.float64))
        zeile["fassungen"][name] = {"datei": datei, "platz": platz if an else "–", "antwort": antwort if an else "–",
                                    "lufs": w["lufs"], "tp": w["tp"], "bpm": bpm, "takt_s": round(takt_s, 3),
                                    "tonart": M.tonart_text(p), "pegel_melodie": pegel, "ereignisse": ereignisse,
                                    "antworten": sum(1 for _z, tx in ereignisse if tx.startswith("Antwort:"))}
        print(f"  {stil} · {name}: {w['lufs']} LUFS, {w['tp']} dBTP, {len(ereignisse)} Ereignisse", flush=True)
    zeile["handpan"] = {"skala": "D Kurd (Platzhalter-Klang, keine Aufnahme)", "noten": len(handpan_noten(mitspiel.takt_sekunden(bpm), sek))}
    return zeile, m_kern


def main():
    a = sys.argv[1:]

    def opt(name, std=None):
        return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else std
    ordner = a[0] if a and not a[0].startswith("--") else "hoert-zu-hoerproben"
    os.makedirs(ordner, exist_ok=True)
    stile = (opt("--stile") or "Ambient-Techno,Downtempo").split(",")
    # Stile auch klein und mit Bindestrich erlauben, aber nie still etwas anderes nehmen (siehe generator.stil_finden).
    for _i, _s in enumerate(stile):
        _t = generator.stil_finden(_s)
        if _t is None:
            sys.exit(f"Unbekannter Stil: „{_s}“ – bekannt sind: " + ", ".join(generator.STIL_NAMEN))
        stile[_i] = _t
    saat, sek = int(opt("--saat", 7)), float(opt("--sek", 90))
    alle, m_kern = {}, None
    for stil in stile:
        alle[stil], m_kern = eine(stil, saat, sek, ordner, m_kern)
        with open(os.path.join(ordner, "messwerte.json"), "w", encoding="utf-8") as f:
            json.dump(alle, f, ensure_ascii=False, indent=1)
    print("fertig:", ordner)


if __name__ == "__main__":
    main()
