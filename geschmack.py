# -*- coding: utf-8 -*-
"""Daumen hoch / Daumen runter für Klänge: was du „raus“ schickst, nimmt der Würfel nie wieder; was du „gut“ nennst,
kommt öfter. Liegt in <daten>/geschmack.json und überlebt jedes Update."""
import json
import os
import threading

DATEN = os.environ.get("TM_DATEN", "/zynthian/zynthian-my-data/tekkmaschine")
_stand = None
_sperre = threading.Lock()


def _pfad():
    return os.path.join(os.environ.get("TM_DATEN", DATEN), "geschmack.json")


def laden(neu=False):
    global _stand
    if _stand is None or neu:
        try:
            with open(_pfad(), encoding="utf-8") as f:
                d = json.load(f)
            _stand = {"gut": {str(k): int(v) for k, v in dict(d.get("gut", {})).items()}, "raus": [str(k) for k in d.get("raus", [])],
                      "punkte": {str(k): float(v) for k, v in dict(d.get("punkte", {})).items()},
                      "arten": {str(k): float(v) for k, v in dict(d.get("arten", {})).items()},
                      "wuerfe": {str(k): int(v) for k, v in dict(d.get("wuerfe", {"gut": 0, "schlecht": 0})).items()}}
        except (OSError, ValueError, TypeError, AttributeError):
            _stand = {"gut": {}, "raus": [], "punkte": {}, "arten": {}, "wuerfe": {"gut": 0, "schlecht": 0}}
    return _stand


def _sichern():
    text = json.dumps(laden(), ensure_ascii=False, indent=1)

    def tun():                                                  # nie im Faden der Oberfläche auf die Karte warten
        with _sperre:
            try:
                os.makedirs(os.path.dirname(_pfad()), exist_ok=True)
                with open(_pfad() + ".neu", "w", encoding="utf-8") as f:
                    f.write(text)
                os.replace(_pfad() + ".neu", _pfad())
            except OSError:
                pass
    threading.Thread(target=tun, daemon=True).start()


def urteil(kennung):
    """„gut“, „raus“ oder „“"""
    s = laden()
    return "raus" if kennung in s["raus"] else ("gut" if s["gut"].get(kennung) else "")


def gut(kennung):
    s = laden()
    if kennung in s["raus"]:
        s["raus"].remove(kennung)
    s["gut"][kennung] = min(5, s["gut"].get(kennung, 0) + 1)
    _sichern()


def raus(kennung):
    s = laden()
    s["gut"].pop(kennung, None)
    if kennung not in s["raus"]:
        s["raus"].append(kennung)
    _sichern()


def neutral(kennung):
    s = laden()
    s["gut"].pop(kennung, None)
    if kennung in s["raus"]:
        s["raus"].remove(kennung)
    _sichern()


def wurf(klaenge, stil, art, gut_):
    """Ein ganzer Wurf wird bewertet: jeder Klang darin bekommt einen kleinen Plus- oder Minuspunkt (kein Bann – vielleicht
    passte nur die Mischung nicht), und die Verbindung Stil + Würfel-Art ebenso. Viele Bewertungen ergeben ein Bild."""
    s = laden()
    d = 1.0 if gut_ else -1.0
    for k in set(klaenge):
        s["punkte"][k] = max(-4.0, min(4.0, s["punkte"].get(k, 0.0) + d))
        if abs(s["punkte"][k]) < 0.01:
            del s["punkte"][k]
    key = f"{stil}/{art}"
    s["arten"][key] = max(-5.0, min(5.0, s["arten"].get(key, 0.0) + d))
    s["wuerfe"]["gut" if gut_ else "schlecht"] = s["wuerfe"].get("gut" if gut_ else "schlecht", 0) + 1
    _sichern()


def art_gewicht(stil, art):
    """Faktor für die Auslosung der Würfel-Art bei „Gemischt“: 0,3 (oft daneben) … 3 (oft gut)."""
    p = laden()["arten"].get(f"{stil}/{art}", 0.0)
    return max(0.3, min(3.0, 1.0 + 0.4 * p)) if p >= 0 else max(0.3, 1.0 / (1.0 - 0.45 * p))


def filtern(liste):
    """Für den Würfel: Verbanntes raus (außer es bliebe nichts übrig), Gutes mehrfach – so wird es öfter gezogen.
    Punkte aus bewerteten Würfen verschieben die Chancen sanft (¼- bis 3-fach)."""
    s = laden()
    if not s["raus"] and not s["gut"] and not s["punkte"]:
        return list(liste)
    raus_ = set(s["raus"])
    bleibt = [k for k in liste if k not in raus_]
    if not bleibt:
        return list(liste)
    aus = []
    for k in bleibt:
        p = s["punkte"].get(k, 0.0)
        faktor = (1.0 + 0.5 * p) if p >= 0 else 1.0 / (1.0 - 0.75 * p)          # +4 → ×3 · −4 → ×¼
        aus += [k] * max(1, int(round(4 * faktor * (1 + 2 * min(3, s["gut"].get(k, 0))))))
    return aus
