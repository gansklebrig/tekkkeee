#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Hörproben für den Direktvergleich der Spielmethoden (ab 1.44): je Stil derselbe Track (gleiche Saat, Grundton D) dreimal –
„Kurz (4 Takte)“, „Bögen“ und „Bögen mit zweiter Stimme“ – am echten Klang-Kern mit Regie und Mastering „Auftritt“.

  python3 werkzeug/bogen_hoerprobe.py ORDNER [--stile Dub,Tekk] [--saat 7] [--sek 84] [--grundton 2]

Damit ein ganzer Bogen zu hören ist, spielt die Probe eine eigene kurze Kette: vier Takte Groove, dann der volle Teil
(Variation 3) über 16 Takte, Breakdown, Gipfel – so viel davon, wie in die Länge passt. Bogen und zweite Stimme werden für
diese Kette gerechnet (ihre Länge richtet sich nach den Liedteilen). Schreibt <stil>-kurz.mp3, <stil>-bogen.mp3,
<stil>-bogen-zweitstimme.mp3 und messwerte.json (Eingängigkeit, Wiederkehr, Pegel Melodie/zweite Stimme, Korridore)."""
import copy
import json
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
sys.path.insert(0, HIER)

import abgleich  # noqa: E402
import abgleich_ziele  # noqa: E402
import generator  # noqa: E402
import ohrwurm  # noqa: E402

VARIANTEN = (("kurz", "kurz", "aus"), ("bogen", "bogen", "aus"), ("bogen-zweitstimme", "bogen", "immer"))


def probe_kette(p, sek):
    """Die Kette der Hörprobe: Groove 4 · Voll 16 · Break 8 · Gipfel 16 · Voll 16 (so weit die Zeit reicht) – mit Liedteilen für die Regie"""
    takte_ziel = sek * p["g"]["bpm"] / 240.0
    hat = lambda m: any(p["muster"][m]["spuren"][5])           # noqa: E731
    groove = next((m for m in (1, 4, 5, 10) if not generator.muster_leer(p["muster"][m])), 1)
    plan = [(groove, 4, "Groove", "groove", 0.6), (2, 16, "Drop", "drop", 1.0), (3 if hat(3) else 10, 8, "Breakdown", "breakdown", 0.3),
            (8 if hat(8) else 6, 16, "Drop 2", "drop", 1.0), (6 if hat(6) else 7, 16, "Drop 3", "drop", 0.9)]
    kette, kn, kt, teile, summe = [], [], [], [], 0
    for m, takte, name, rolle, en in plan:
        if summe >= takte_ziel - 2 and len(kette) >= 2:
            break
        if summe + takte > takte_ziel + 4 and len(kette) >= 2:
            takte = 8 if summe + 8 <= takte_ziel + 4 else 0
        if not takte:
            break
        kette.append(m)
        kn.append(takte // 2)
        kt.append(len(teile))
        teile.append({"name": name, "rolle": rolle, "energie": en, "takte": takte})
        summe += takte
    p["kette"], p["kette_n"], p["kette_teil"], p["teile"], p["kette_teil_zu"] = kette, kn, kt, teile, list(kette)
    return summe


def eine(stil, saat, sek, ordner, grundton=2):
    p0 = generator.erzeugen(stil, saat=saat, grundton=grundton)
    takte = probe_kette(p0, sek)
    generator.spielweisen(p0, stil, saat)                    # Bogen und zweite Stimme für diese Kette
    dauer = takte * 240.0 / p0["g"]["bpm"] + 1.5
    zeile = {"stil": stil, "saat": saat, "tonart": f"D {p0['skala']}", "bpm": p0["g"]["bpm"], "lead": (p0.get("melodie") or {}).get("art"),
             "motiv": (p0.get("melodie") or {}).get("motiv"), "bogen_form": p0["bogen"]["form"], "bogen_takte": (p0["bogen"]["muster"].get("2") or {}).get("n", 0) // 16,
             "zweit_art": p0["zweit"]["art"], "zweit_quelle": p0["zweit"]["quelle"], "kette": list(zip(p0["kette"], p0["kette_n"])), "sekunden": round(dauer, 1)}
    kurz = ohrwurm.messen(p0)
    zeile["kurz_punkte"], zeile["kurz_wiederkehr"] = round(kurz["punkte"], 3), kurz.get("wiederkehr")
    mb = ohrwurm.messen_bogen(p0)
    if mb:
        zeile["bogen_messung"] = {k: round(float(v), 3) for k, v in mb.items()}
    for name, methode, zweit in VARIANTEN:
        p = copy.deepcopy(p0)
        x, energie, p, last_max, last, hall = abgleich.rechnen(stil, saat, dauer, projekt=p, ganz=True, methode=methode, zweit=zweit)
        w = abgleich.messen(x, energie, hall)
        raus = abgleich_ziele.pruefen(w, stil)
        zeile[name] = {"lufs": w["lufs"], "tp": w["tp"], "a_lead": w.get("a_lead"), "p_lead": w.get("p_lead"), "p_zweit": w.get("p_zweit"), "a_zweit": w.get("a_zweit"),
                       "ausreisser": [a[0] for a in raus], "last": round(last, 4), "last_max": round(last_max, 3)}
        abgleich.mp3_schreiben(os.path.join(ordner, f"{abgleich.dateiname(stil)}-{name}.mp3"), x)
    return zeile


def main():
    a = sys.argv[1:]

    def opt(name, std=None):
        return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else std
    ordner = a[0] if a and not a[0].startswith("--") else "bogen-hoerproben"
    os.makedirs(ordner, exist_ok=True)
    stile = opt("--stile").split(",") if opt("--stile") else generator.STIL_NAMEN
    # Stile auch klein und mit Bindestrich erlauben, aber nie still etwas anderes nehmen (siehe generator.stil_finden).
    for _i, _s in enumerate(stile):
        _t = generator.stil_finden(_s)
        if _t is None:
            sys.exit(f"Unbekannter Stil: „{_s}“ – bekannt sind: " + ", ".join(generator.STIL_NAMEN))
        stile[_i] = _t
    saat, sek, grundton = int(opt("--saat", 7)), float(opt("--sek", 84)), int(opt("--grundton", 2))
    pfad = os.path.join(ordner, "messwerte.json")
    alle = {}
    if os.path.exists(pfad) and "--neu" not in a:           # wiederaufsetzbar: was schon gerechnet ist, bleibt
        try:
            with open(pfad, encoding="utf-8") as f:
                alle = {z["stil"]: z for z in json.load(f) if z.get("saat") == saat}
        except (OSError, ValueError):
            alle = {}
    for stil in stile:
        if stil in alle and all(os.path.exists(os.path.join(ordner, f"{abgleich.dateiname(stil)}-{n}.mp3")) for n, _, _ in VARIANTEN):
            continue
        z = eine(stil, saat, sek, ordner, grundton)
        alle[stil] = z
        with open(pfad, "w", encoding="utf-8") as f:
            json.dump([alle[s] for s in generator.STIL_NAMEN if s in alle], f, ensure_ascii=False, indent=1)
        print(f"{stil}: Bogen „{z['bogen_form']}“ ({z['bogen_takte']} T) · zweite Stimme „{z['zweit_art']}“ · Lead {z['bogen-zweitstimme']['p_lead']} dB · "
              f"zweite {z['bogen-zweitstimme']['p_zweit']} dB", flush=True)


if __name__ == "__main__":
    main()
