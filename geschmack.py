# -*- coding: utf-8 -*-
"""Daumen hoch / Daumen runter für Klänge: was du „raus“ schickst, nimmt der Würfel nie wieder; was du „gut“ nennst,
kommt öfter. Liegt in <daten>/geschmack.json und überlebt jedes Update."""
import collections
import json
import os
import threading
import time

DATEN = os.environ.get("TM_DATEN", "/zynthian/zynthian-my-data/tekkmaschine")
_stand = None
EINFLUSS = True          # Einstellung „Bewertungen beeinflussen den Würfel“: aus = Punkte aus bewerteten Würfen/Tracks zählen nicht
                         # (ausdrücklich Verbanntes bleibt draußen, ausdrücklich gute Klänge kommen weiter öfter)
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
                      "einst": {str(k): dict(v) for k, v in dict(d.get("einst", {})).items() if isinstance(v, dict)},
                      "wuerfe": {str(k): int(v) for k, v in dict(d.get("wuerfe", {"gut": 0, "schlecht": 0})).items()},
                      "track": {t: {str(k): float(v) for k, v in dict(dict(d.get("track", {})).get(t, {})).items()} for t in ("melodie", "struktur", "klang")}}
        except (OSError, ValueError, TypeError, AttributeError):
            _stand = {"gut": {}, "raus": [], "punkte": {}, "arten": {}, "einst": {}, "wuerfe": {"gut": 0, "schlecht": 0},
                      "track": {"melodie": {}, "struktur": {}, "klang": {}}}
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


# Was zu „so wie er jetzt eingestellt ist“ gehört – Tonhöhe und Lautstärke werden als Abweichung vom automatisch Gestimmten /
# Gepegelten gemerkt, damit es in jeder Tonart stimmt
EINST_REGLER = ("decay", "cut", "res", "drive", "rev", "dly", "pan", "accent", "var", "fx2", "sc")


def einstellung_merken(kennung, spur, p, tune_auto=0.0, vol_auto=None):
    """Zum „gut“ gehören die Einstellungen von jetzt: beim nächsten Wurf bekommt der Klang auf dieser Spur genau sie wieder."""
    s = laden()
    e = {k: round(float(p[k]), 4) for k in EINST_REGLER if k in p}
    e["tune_d"] = round(float(p.get("tune", 0.0)) - float(tune_auto or 0.0), 3)
    if vol_auto:
        e["vol_f"] = round(max(0.25, min(4.0, float(p.get("vol", vol_auto)) / float(vol_auto))), 3)
    elif "vol" in p:
        e["vol"] = round(float(p["vol"]), 3)
    s.setdefault("einst", {})[kennung] = {"spur": int(spur), "p": e}


def einstellung(kennung, spur):
    """Die gemerkten Einstellungen dieses Klangs für diese Spur – oder None."""
    e = laden().get("einst", {}).get(kennung)
    return e["p"] if e and e.get("spur") == spur and isinstance(e.get("p"), dict) else None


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
    s.get("einst", {}).pop(kennung, None)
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
    if not EINFLUSS:
        return 1.0
    p = laden()["arten"].get(f"{stil}/{art}", 0.0)
    return max(0.3, min(3.0, 1.0 + 0.4 * p)) if p >= 0 else max(0.3, 1.0 / (1.0 - 0.45 * p))


def filtern(liste):
    """Für den Würfel: Verbanntes raus (außer es bliebe nichts übrig), Gutes mehrfach – so wird es öfter gezogen.
    Punkte aus bewerteten Würfen verschieben die Chancen sanft (¼- bis 3-fach)."""
    s = laden()
    punkte_ = s["punkte"] if EINFLUSS else {}
    if not s["raus"] and not s["gut"] and not punkte_:
        return list(liste)
    raus_ = set(s["raus"])
    bleibt = [k for k in liste if k not in raus_]
    if not bleibt:
        return list(liste)
    aus = []
    for k in bleibt:
        p = punkte_.get(k, 0.0)
        faktor = (1.0 + 0.5 * p) if p >= 0 else 1.0 / (1.0 - 0.75 * p)          # +4 → ×3 · −4 → ×¼
        aus += [k] * max(1, int(round(4 * faktor * (1 + 2 * min(3, s["gut"].get(k, 0))))))
    return aus


# ---- Track bewerten (Wurfkarte): Instrumente/Klang · Melodie · Struktur/Aufbau ----
# Gemerkt wird je Stil, was bewertet wurde: die Lead-Art (Melodie), die Liedform (Struktur), das Mastering-Profil und die Klänge
# (Klang). Der Würfel meidet, was mehrfach schlecht war (ab zwei Minuspunkten), und zieht Gutes etwas öfter – dezent.
TRACK_TEILE = (("klang", "Instrumente / Klang"), ("melodie", "Melodie"), ("struktur", "Struktur / Aufbau"))


def track_merkmale(p, mastering_profil=""):
    """Was zu einer Track-Bewertung gehört: Genre, Lead-Art, Motiv/Zitat, Liedform, Mastering-Profil, Saat (und Art, Bauart)."""
    m = p.get("melodie") or {}
    return {"stil": p.get("stil", ""), "art": p.get("art", ""), "bau": p.get("bau", ""), "lead": m.get("art", ""), "motiv": m.get("motiv", ""),
            "zitat": m.get("zitat") or "", "quelle": m.get("quelle", "") if m.get("zitat") else "", "form": p.get("form", ""),
            "mastering": mastering_profil or "", "saat": p.get("saat")}


def _track_schluessel(teil, m):
    wert = {"melodie": m.get("lead"), "struktur": m.get("form"), "klang": m.get("mastering")}.get(teil)
    return f"{m.get('stil', '')}/{wert}" if wert else None


def track(teil, merkmale, d, klaenge=()):
    """Eine Track-Bewertung zählen (d = +1 gut, −1 schlecht; die Gegenrichtung nimmt sie zurück). „Klang“ gibt zusätzlich jedem
    Klang des Wurfs einen halben Punkt – wie beim ganzen Wurf, nur sanfter."""
    s = laden()
    if teil not in ("melodie", "struktur", "klang"):
        return
    s.setdefault("track", {}).setdefault(teil, {})
    key = _track_schluessel(teil, merkmale)
    if key:
        s["track"][teil][key] = max(-5.0, min(5.0, s["track"][teil].get(key, 0.0) + d))
        if abs(s["track"][teil][key]) < 0.01:
            del s["track"][teil][key]
    if teil == "klang":
        for k in set(klaenge):
            s["punkte"][k] = max(-4.0, min(4.0, s["punkte"].get(k, 0.0) + 0.5 * d))
            if abs(s["punkte"][k]) < 0.01:
                del s["punkte"][k]
    _sichern()


def track_gewicht(teil, stil, wert):
    """Faktor für den Würfel: Lead-Art (teil „melodie“) oder Liedform („struktur“) in diesem Stil. Einmal schlecht ändert
    nichts; ab zwei Minuspunkten wird gemieden (×0,35 … ×0,15), Gutes kommt leicht öfter (bis ×1,5). Aus = immer 1."""
    if not EINFLUSS or not wert:
        return 1.0
    p = (laden().get("track") or {}).get(teil, {}).get(f"{stil}/{wert}", 0.0)
    if p <= -2.0:
        return max(0.15, 0.35 - 0.1 * (-p - 2.0))
    return min(1.5, 1.0 + 0.125 * p) if p > 0 else 1.0


# ---- Tagebuch der Bewertungen: was wurde wann wie bewertet – mit allem Drumherum (Stil, Art, Tempo, Tonart, Klänge) ----
# Es liegt neben geschmack.json und geht (wenn eingeschaltet) als Bericht ins private Diagnose-Repository: daran lässt sich
# ablesen, welche Mischungen gefallen – und der Würfel je Stil danach ausrichten.
def tagebuch_datei():
    return os.path.join(os.environ.get("TM_DATEN", DATEN), "geschmack_tagebuch.jsonl")


def eintrag(was, projekt, spur=None, kennung=None, mehr=None):
    """Eine Zeile fürs Tagebuch: was bewertet wurde und alles Drumherum (Stil, Art, Bauart, Liedform, Tempo, Tonart, Klänge)."""
    p = projekt
    e = {"zeit": time.strftime("%Y-%m-%d %H:%M:%S"), "was": was, "stil": p.get("stil", ""), "art": p.get("art", ""), "bau": p.get("bau", ""),
         "form": p.get("form", ""), "saat": p.get("saat"), "spielart": p.get("hiphop_art", ""), "ausreisser": list(p.get("ausreisser") or []),
         "lead": (p.get("melodie") or {}).get("art", ""), "motiv": (p.get("melodie") or {}).get("motiv", ""), "zitat": (p.get("melodie") or {}).get("zitat") or "",
         "bpm": round(float(p["g"].get("bpm", 0))), "grundton": int(p.get("grundton", 0)) % 12, "skala": p.get("skala", ""),
         "muster": p.get("titel", [""] * 16)[int(p.get("akt", 0)) % 16] if p.get("titel") else int(p.get("akt", 0)),
         "klaenge": [(sp.get("eigen") or ("synth" if sp["p"].get("typ", 0) >= 0.5 else f"werk/{int(sp['p'].get('sample', 0))}")) for sp in p["spuren"]]}
    if spur is not None:
        sp = p["spuren"][spur]
        e.update(spur=spur, kennung=kennung, einstellung={k: round(float(sp["p"].get(k, 0)), 3) for k in ("vol", "tune", "decay", "cut", "res", "dly", "rev", "drive")})
    if mehr:
        e.update(mehr)
    return e


def notieren(was, projekt, spur=None, kennung=None, mehr=None):
    """was: „wurf gut“, „wurf schlecht“, „klang gut“, „klang raus“, „klang neutral“, „übergang gut“, „übergang schlecht“,
    „track klang|melodie|struktur gut|schlecht|offen“ (mit Lead-Art, Motiv/Zitat, Liedform, Mastering-Profil, Saat)"""
    try:
        _tb_zeilen.append(json.dumps(eintrag(was, projekt, spur, kennung, mehr), ensure_ascii=False) + "\n")
        if _tb_faden[0] is None or not _tb_faden[0].is_alive():
            _tb_faden[0] = threading.Thread(target=_tb_schreiber, daemon=True, name="tm-tagebuch")
            _tb_faden[0].start()
        _tb_da.set()
    except Exception:
        pass


# Das Tagebuch schreibt EIN Faden, Zeile für Zeile in der Reihenfolge der Bewertungen. Bis 1.33 bekam jede Zeile ihren eigenen
# Faden – kamen mehrere kurz hintereinander (gut → schlecht → offen), standen sie manchmal vertauscht in der Datei.
_tb_zeilen = collections.deque()
_tb_da = threading.Event()
_tb_faden = [None]


def _tb_schreiber():
    while True:
        _tb_da.wait()
        _tb_da.clear()
        while _tb_zeilen:
            zeile = _tb_zeilen.popleft()
            try:
                with open(tagebuch_datei(), "a", encoding="utf-8") as f:
                    f.write(zeile)
            except OSError:
                pass


def tagebuch_neu(seit_zeile):
    """→ (Zeilen ab seit_zeile, Gesamtzahl)"""
    try:
        with open(tagebuch_datei(), encoding="utf-8") as f:
            z = f.read().splitlines()
        return z[seit_zeile:], len(z)
    except OSError:
        return [], 0


def bericht_text(seit_zeile=0):
    """Für das Diagnose-Repository: der ganze Stand in Kurzform und die neuen Tagebuch-Zeilen."""
    s = laden()
    neu, gesamt = tagebuch_neu(seit_zeile)
    teile = ["Bewertungen der Tekk-Maschine (gut/raus je Klang, Punkte aus bewerteten Würfen, Stil+Art, Track: Klang/Melodie/Struktur)", "",
             "--- Stand (geschmack.json) ---", json.dumps({k: s.get(k) for k in ("gut", "raus", "punkte", "arten", "wuerfe", "track", "einst")}, ensure_ascii=False, indent=0, sort_keys=True), "",
             f"--- Tagebuch: {len(neu)} neue Einträge (von {gesamt}) ---"] + neu
    return "\n".join(teile), gesamt
