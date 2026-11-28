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
            _stand = {"gut": {str(k): int(v) for k, v in dict(d.get("gut", {})).items()}, "raus": [str(k) for k in d.get("raus", [])]}
        except (OSError, ValueError, TypeError, AttributeError):
            _stand = {"gut": {}, "raus": []}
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


def filtern(liste):
    """Für den Würfel: Verbanntes raus (außer es bliebe nichts übrig), Gutes mehrfach – so wird es öfter gezogen."""
    s = laden()
    if not s["raus"] and not s["gut"]:
        return list(liste)
    raus_ = set(s["raus"])
    bleibt = [k for k in liste if k not in raus_]
    if not bleibt:
        return list(liste)
    aus = []
    for k in bleibt:
        aus += [k] * (1 + 2 * min(3, s["gut"].get(k, 0)))
    return aus
