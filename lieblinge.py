# -*- coding: utf-8 -*-
"""Pad-Bewertungen: wie oft jedes Pad gespielt wurde, Pluspunkte (0–3), „eher nicht“ und ausgeblendet.
Liegt in <daten>/pad_bewertung.json, überlebt jedes Update und geht mit den Bewertungen ins private Diagnose-Repository –
daran lässt sich ablesen, welche Art von Samples gefällt. Ausgeblendetes wird nie gelöscht, nur nicht mehr gezeigt."""
import json
import math
import os
import time

DATEI = "pad_bewertung.json"


def _pfad(daten):
    return os.path.join(daten, DATEI)


def laden(daten):
    try:
        with open(_pfad(daten), encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict) and isinstance(d.get("pads"), dict):
            return d
    except (OSError, ValueError):
        pass
    return {"pads": {}}


def speichern(daten, d):
    try:
        tmp = _pfad(daten) + ".neu"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, sort_keys=True)
        os.replace(tmp, _pfad(daten))
        return True
    except OSError:
        return False


def _e(d, k, name=""):
    e = d["pads"].setdefault(k, {"n": 0})
    if name:
        e["name"] = name
    return e


def gespielt(d, k, name=""):
    e = _e(d, k, name)
    e["n"] = int(e.get("n", 0)) + 1
    e["zuletzt"] = time.strftime("%Y-%m-%d")


def plus(d, k, name=""):
    """+1 Pluspunkt (bis 3); hebt „eher nicht“ auf"""
    e = _e(d, k, name)
    e["plus"] = min(3, int(e.get("plus", 0)) + 1)
    e.pop("minus", None)
    return e["plus"]


def minus(d, k, name=""):
    e = _e(d, k, name)
    e["minus"] = True
    e.pop("plus", None)


def weg(d, k, name=""):
    _e(d, k, name)["weg"] = True


def zurueck(d, k):
    """ausgeblendet → wieder da; Plus/Minus bleiben"""
    if k in d["pads"]:
        d["pads"][k].pop("weg", None)


def neutral(d, k):
    """Bewertung zurücksetzen (gespielt-Zähler bleibt)"""
    if k in d["pads"]:
        for x in ("plus", "minus", "weg"):
            d["pads"][k].pop(x, None)


def info(d, k):
    return d["pads"].get(k) or {}


def kurz(k):
    """„frei/pad Lesung Hume Gewohnheit“ → „Hume Gewohnheit“ (fürs Anzeigen)"""
    n = k.split("/")[-1]
    for vor in ("pad Lesung ", "pad "):
        if n.startswith(vor):
            return n[len(vor):]
    return n


def weg_menge(d):
    return frozenset(k for k, e in d["pads"].items() if e.get("weg"))


def punkte(e):
    """Wie sehr ein Pad gemocht wird: Pluspunkte zählen viel, oft Gespieltes etwas; „eher nicht“ und Ausgeblendetes nie"""
    if e.get("weg") or e.get("minus"):
        return -1.0
    return 10.0 * int(e.get("plus", 0)) + 3.0 * math.log2(1 + int(e.get("n", 0)))


def lieblinge(d, n=8):
    """die besten Kennungen: mindestens ein Pluspunkt oder fünfmal gespielt"""
    gut = [(punkte(e), k) for k, e in d["pads"].items() if (int(e.get("plus", 0)) > 0 or int(e.get("n", 0)) >= 5) and punkte(e) > 0]
    return tuple(k for _, k in sorted(gut, reverse=True)[:n])


def summe(d):
    return sum(int(e.get("n", 0)) for e in d["pads"].values())


def bericht_text(d):
    """Für das Diagnose-Repository: alle Pads mit Zähler und Bewertung, die meistgespielten zuerst"""
    zeilen = sorted(d["pads"].items(), key=lambda ke: (-punkte(ke[1]), -int(ke[1].get("n", 0)), ke[0]))
    aus = [f"--- Pads: {len(zeilen)} bewertet oder gespielt, {summe(d)} Anschläge insgesamt ---"]
    for k, e in zeilen:
        marke = ("+" * int(e.get("plus", 0))) + (" eher nicht" if e.get("minus") else "") + (" AUSGEBLENDET" if e.get("weg") else "")
        aus.append(f"{int(e.get('n', 0)):5d}×  {k}  ({e.get('name', '')}){'  ' + marke if marke else ''}  zuletzt {e.get('zuletzt', '–')}")
    return "\n".join(aus)
