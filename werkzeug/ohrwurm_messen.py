#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Eingängigkeit der gewürfelten Hooks messen (ab 1.40) – je Stil das Mittel über mehrere Saaten.

  python3 werkzeug/ohrwurm_messen.py [Würfe je Stil] [--stile Tekk,Dub] [--art Instrumente] [--repo ORDNER] [--json datei]

--repo misst den Würfel eines anderen Standes (z. B. eine ausgecheckte ältere Fassung) mit der Messung von hier – so entsteht
der Vergleich vorher/nachher. Spalten: siehe ohrwurm.py (rhythmus, profil, akkord, kontur, gipfel, atem, form, kopf → punkte;
wiederkehr = Hook in den Teilen der Liedform; lied = beides zusammen). Ohne Ton, ohne Zynthian."""
import json
import os
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
a = sys.argv[1:]


def opt(name, std=None):
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else std


REPO = opt("--repo") or os.path.dirname(HIER)
TMP = tempfile.mkdtemp(prefix="tekk-ohrwurm-")
os.environ.setdefault("TM_DATEN", TMP)
sys.path.insert(0, REPO)
import generator  # noqa: E402
if REPO != os.path.dirname(HIER):
    sys.path.append(os.path.dirname(HIER))             # (die Messung von hier, der Würfel von dort)
import ohrwurm  # noqa: E402

SPALTEN = ("rhythmus", "profil", "akkord", "kontur", "gipfel", "atem", "form", "kopf", "punkte", "wiederkehr", "lied")


def stil_messen(stil, wuerfe, art="Klassisch", ab=1):
    summe, n, motive = {k: 0.0 for k in SPALTEN}, {k: 0 for k in SPALTEN}, {}
    for saat in range(ab, ab + wuerfe):
        p = generator.erzeugen(stil, saat=saat, art=art)
        w = ohrwurm.messen(p)
        name = (p.get("melodie") or {}).get("motiv") or "?"
        motive[name] = motive.get(name, 0) + 1
        for k in SPALTEN:
            if w.get(k) is not None:
                summe[k] += w[k]
                n[k] += 1
    return {k: (summe[k] / n[k] if n[k] else None) for k in SPALTEN}, motive


def main():
    zahlen = [x for x in a if x.isdigit()]
    wuerfe = int(zahlen[0]) if zahlen else 30
    stile = opt("--stile").split(",") if opt("--stile") else generator.STIL_NAMEN
    art = opt("--art", "Klassisch")
    print(f"{'Stil':<15}" + "".join(f"{k[:8]:>9}" for k in SPALTEN) + "   Motive (verschiedene · häufigstes)")
    alle = {}
    for stil in stile:
        w, motive = stil_messen(stil, wuerfe, art)
        alle[stil] = dict(w, motive=len(motive), haeufigstes=max(motive.values()) / wuerfe)
        oft = max(motive, key=motive.get)
        print(f"{stil:<15}" + "".join(f"{(w[k] if w[k] is not None else float('nan')):9.2f}" for k in SPALTEN)
              + f"   {len(motive)} · {oft} {motive[oft]}×", flush=True)
    if opt("--json"):
        with open(opt("--json"), "w", encoding="utf-8") as f:
            json.dump(alle, f, ensure_ascii=False, indent=1)
    return alle


if __name__ == "__main__":
    main()
