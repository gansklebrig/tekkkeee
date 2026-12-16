# -*- coding: utf-8 -*-
"""Gedächtnis der letzten Würfe (ab 1.59): Was zuletzt gewürfelt wurde, soll nicht gleich wieder kommen.

Der Würfel **liest** dieses Gedächtnis (melodie.satz → ohrwurm.waehlen: unter den guten Hook-Kandidaten gewinnt der, der sich
von den letzten Würfen am meisten unterscheidet). **Geschrieben** wird es nur dort, wo wirklich gewürfelt wird – in der
Oberfläche, nachdem ein Wurf auf dem Tisch liegt (`merken`). Das ist mit Absicht getrennt:

  * Gleiche Saat = gleicher Track bleibt gültig. `generator.erzeugen(stil, saat=7)` zweimal hintereinander gibt denselben Track,
    und ein altes Projekt lädt unverändert – das Gedächtnis ändert sich dabei nicht.
  * Zwei Würfel-Drücke hintereinander geben trotzdem verschiedene Tracks: zwischen ihnen ist der erste Wurf gemerkt worden.

Es liegt als `gedaechtnis.json` im Daten-Ordner, je Stil die letzten `TIEFE` Einträge, und ist bewusst winzig: Hook-Einsätze,
Kontur, Motiv, Lead-Art, Lage, Einsatz, Liedform, Charakter. Geht die Datei verloren, würfelt die Maschine wie bisher weiter."""
import json
import os
import threading

TIEFE = 12                               # so viele Würfe je Stil bleiben im Gedächtnis (8 bis 16, siehe ANLEITUNG.md)
DATEN = os.environ.get("TM_DATEN", "/zynthian/zynthian-my-data/tekkmaschine")
_stand = None
_sperre = threading.Lock()


def _pfad():
    return os.path.join(os.environ.get("TM_DATEN", DATEN), "gedaechtnis.json")


def laden(neu=False):
    """{Stil: [Eintrag, …]} – der jüngste Eintrag steht hinten."""
    global _stand
    if _stand is None or neu:
        try:
            with open(_pfad(), encoding="utf-8") as f:
                d = json.load(f)
            _stand = {str(k): [x for x in v if isinstance(x, dict)][-TIEFE:] for k, v in dict(d).items() if isinstance(v, list)}
        except (OSError, ValueError, TypeError, AttributeError):
            _stand = {}
    return _stand


def nach_abbild():
    """Beim Start aus einem Speicherabbild (Handy-App): frisch von der Platte lesen. Das Gedächtnis gehört zu dem, was je
    Start neu gelesen werden muss – wie der Geschmack."""
    return laden(True)


def _sichern():
    text = json.dumps(laden(), ensure_ascii=False)

    def tun():                                             # nie im Faden der Oberfläche auf die Karte warten
        with _sperre:
            try:
                os.makedirs(os.path.dirname(_pfad()), exist_ok=True)
                with open(_pfad() + ".neu", "w", encoding="utf-8") as f:
                    f.write(text)
                os.replace(_pfad() + ".neu", _pfad())
            except OSError:
                pass
    threading.Thread(target=tun, daemon=True).start()


def eintrag(p):
    """Der Merkzettel eines Wurfs: alles, woran man zwei Würfe desselben Stils auseinanderhält."""
    m = p.get("melodie") or {}
    hook = m.get("hook") or {}
    return {"onsets": list(hook.get("onsets") or []), "kontur": str(hook.get("kontur") or ""), "motiv": str(m.get("motiv") or ""),
            "lead": str(m.get("art") or ""), "lage": int(m.get("lage") or 0), "anfang": str(m.get("anfang") or ""),
            "form": str(p.get("form") or ""), "charakter": str(p.get("charakter") or ""),
            "zweit": str(((p.get("zweit") if isinstance(p.get("zweit"), dict) else {}) or {}).get("art") or ""),
            "ueberraschung": str(p.get("ueberraschung") or "")}


def merken(p):
    """Einen Wurf ins Gedächtnis legen (die Oberfläche ruft das, nachdem gewürfelt wurde – nicht der Würfel selbst)."""
    try:
        stil = str(p.get("stil") or "")
        if not stil:
            return
        s = laden()
        s.setdefault(stil, []).append(eintrag(p))
        s[stil] = s[stil][-TIEFE:]
        _sichern()
    except Exception:                                      # ein Gedächtnis darf nie einen Wurf verhindern
        pass


def hooks(stil):
    """Die Merkzettel der letzten Würfe dieses Stils (für ohrwurm.waehlen) – der jüngste zuletzt."""
    return list(laden().get(str(stil)) or [])


def formen(stil, wie_viele=3):
    """Die Liedformen der letzten Würfe dieses Stils (jüngste zuerst)."""
    return [str(x.get("form") or "") for x in reversed(hooks(stil))][:wie_viele]


def charaktere(stil, wie_viele=2):
    """Die Charaktere der letzten Würfe dieses Stils (jüngste zuerst)."""
    return [str(x.get("charakter") or "") for x in reversed(hooks(stil))][:wie_viele]


def leeren(stil=None):
    """Gedächtnis löschen (Einstellung „Vielfalt · Gedächtnis leeren“, Tests)."""
    s = laden()
    if stil is None:
        s.clear()
    else:
        s.pop(str(stil), None)
    _sichern()
