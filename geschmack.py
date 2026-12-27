# -*- coding: utf-8 -*-
"""Daumen hoch / Daumen runter für Klänge: was du „raus“ schickst, nimmt der Würfel nie wieder; was du „gut“ nennst,
kommt öfter. Liegt in <daten>/geschmack.json und überlebt jedes Update."""
import collections
import json
import os
import re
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
                      "track": {t: {str(k): float(v) for k, v in dict(dict(d.get("track", {})).get(t, {})).items()} for t in ("melodie", "struktur", "klang")},
                      "charakter": {str(k): float(v) for k, v in dict(d.get("charakter", {})).items()}}
        except (OSError, ValueError, TypeError, AttributeError):
            _stand = {"gut": {}, "raus": [], "punkte": {}, "arten": {}, "einst": {}, "wuerfe": {"gut": 0, "schlecht": 0},
                      "track": {"melodie": {}, "struktur": {}, "klang": {}}, "charakter": {}}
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


# ---- Unterfamilien (ab 1.37): „frei/psy Alien 3“ gehört zu „frei/psy Alien“ – derselbe Name ohne die Nummer am Ende ----
# Sind aus einer Unterfamilie mindestens drei Klänge verbannt, mag man offenbar die ganze Sorte nicht: ihre übrigen Klänge
# werden deutlich seltener gewürfelt (ein Viertel so oft – nicht verboten). Gilt nur mit „Bewertungen beeinflussen den Würfel“.
FAMILIE_AB = 3
FAMILIE_FAKTOR = 0.25
_RX_NUMMER = re.compile(r"\s+\d+$")


def unterfamilie(kennung):
    """„frei/psy Alien 3“ → „frei/psy Alien“ · ohne Nummer am Ende: „“ (gehört zu keiner Unterfamilie)"""
    k = str(kennung)
    return _RX_NUMMER.sub("", k) if _RX_NUMMER.search(k) else ""


def gemiedene_familien():
    """Unterfamilien, aus denen mindestens FAMILIE_AB Klänge verbannt sind → {Name: Anzahl}; leer, wenn der Einfluss aus ist."""
    if not EINFLUSS:
        return {}
    n = collections.Counter(f for f in (unterfamilie(k) for k in laden()["raus"]) if f)
    return {f: c for f, c in n.items() if c >= FAMILIE_AB}


def filtern(liste):
    """Für den Würfel: Verbanntes raus (außer es bliebe nichts übrig), Gutes mehrfach – so wird es öfter gezogen.
    Punkte aus bewerteten Würfen verschieben die Chancen sanft (¼- bis 3-fach). Unterfamilien mit mindestens drei verbannten
    Klängen kommen als Ganzes nur noch ein Viertel so oft (ausdrücklich gute Klänge daraus bleiben, wie sie sind)."""
    s = laden()
    punkte_ = s["punkte"] if EINFLUSS else {}
    if not s["raus"] and not s["gut"] and not punkte_:
        return list(liste)
    raus_ = set(s["raus"])
    bleibt = [k for k in liste if k not in raus_]
    if not bleibt:
        return list(liste)
    gemieden = gemiedene_familien()
    aus = []
    for k in bleibt:
        p = punkte_.get(k, 0.0)
        faktor = (1.0 + 0.5 * p) if p >= 0 else 1.0 / (1.0 - 0.75 * p)          # +4 → ×3 · −4 → ×¼
        if gemieden and not s["gut"].get(k) and unterfamilie(k) in gemieden:
            faktor *= FAMILIE_FAKTOR
        aus += [k] * max(1, int(round(4 * faktor * (1 + 2 * min(3, s["gut"].get(k, 0))))))
    return aus


# ---- Synth-Klänge mit Kennung (ab 1.37) ----
# Ein Synth-Klang ist kein Sample mit Namen, sondern eine Einstellung. Damit man ihn trotzdem „gut“ nennen oder verbannen kann,
# bekommt er eine Kennung aus dem, was man hört: Aufgabe der Spur (Acid, Bass, Stab, Fläche …) · Welle · Klangfarbe (wie weit
# das Filter offen ist) · Biss (Resonanz). Beispiel: „synth/Acid Säge hell scharf“. Die Stufen sind grob – so trifft ein Bann die
# ganze nervige Sorte und nicht nur eine Zufallszahl; der Würfel weicht dann auf die nächstgelegene Sorte aus (generator.py).
SYNTH_WELLEN = ("Säge", "Rechteck", "Sinus", "Dreieck")       # (Dreieck ab 1.46)
SYNTH_TON = ("dunkel", "warm", "hell")              # Filter: unter 36 % · unter 52 % · darüber
SYNTH_BISS = ("weich", "kernig", "scharf")          # Resonanz: unter 30 % · unter 60 % · darüber
SYNTH_TON_GRENZEN, SYNTH_BISS_GRENZEN = (0.36, 0.52), (0.30, 0.60)
SYNTH_TON_MITTE, SYNTH_BISS_MITTE = (0.30, 0.44, 0.60), (0.18, 0.45, 0.72)
SYNTH_REGLER = ("wave", "cut", "res", "envmod", "fdecay", "decay", "rel", "glide", "fat", "sub", "drive", "accent", "rev", "dly")


def _stufe(v, grenzen):
    try:
        v = float(v)
    except (TypeError, ValueError):
        v = 0.0
    return 0 if v < grenzen[0] else (1 if v < grenzen[1] else 2)


def synth_stufen(p):
    """Parameter einer Synth-Spur → (Welle, Klangfarbe, Biss), je 0–2"""
    try:
        w = int(float(p.get("wave", 0)))
    except (TypeError, ValueError):
        w = 0
    return max(0, min(len(SYNTH_WELLEN) - 1, w)), _stufe(p.get("cut", 1.0), SYNTH_TON_GRENZEN), _stufe(p.get("res", 0.1), SYNTH_BISS_GRENZEN)


def synth_bauen(rolle, stufen):
    w, t, b = stufen
    return f"synth/{rolle} {SYNTH_WELLEN[w]} {SYNTH_TON[t]} {SYNTH_BISS[b]}"


def synth_kennung(spur):
    """Spur (dict mit name, p) → „synth/Acid Säge hell scharf“ – oder None, wenn die Spur kein Synth ist."""
    try:
        p = spur["p"]
        if float(p.get("typ", 0)) < 0.5:
            return None
        rolle = " ".join(str(spur.get("name") or "Synth").replace("/", " ").split()) or "Synth"
        return synth_bauen(rolle, synth_stufen(p))
    except (KeyError, TypeError, ValueError):
        return None


def synth_teile(kennung):
    """„synth/Acid Säge hell scharf“ → („Acid“, (0, 2, 2)) – oder None (auch für das alte, nackte „synth“)"""
    k = str(kennung)
    if not k.startswith("synth/"):
        return None
    t = k[6:].rsplit(" ", 3)
    if len(t) != 4 or t[1] not in SYNTH_WELLEN or t[2] not in SYNTH_TON or t[3] not in SYNTH_BISS or not t[0]:
        return None
    return t[0], (SYNTH_WELLEN.index(t[1]), SYNTH_TON.index(t[2]), SYNTH_BISS.index(t[3]))


# ---- Der Bann gilt am Endzustand (ab 1.46) ----
# Bis 1.45 sah der Würfel nur einmal nach (direkt nach der Klangwahl) und nur auf die genaue Kennung. Dadurch kam Verbanntes
# wieder: (1) waren alle 27 Sorten einer Aufgabe verbannt, blieb still die gewürfelte – also eine verbannte; (2) Filterfahrten,
# Regie und zweite Stimme fuhren eine erlaubte Sorte hörbar in eine verbannte; (3) ein Klang knapp unter einer Schwelle
# (Filter 51 % „warm“) klang wie die verbannte Sorte darüber („hell“), hieß aber anders.
# Dazu die Richtung (wie die Unterfamilien der Samples): wer mehrere schrille Sorten verbannt, will die ganze Ecke nicht.
SYNTH_BASS_ROLLEN = ("Bass", "Wobble", "Sub")       # tragende Stimmen: für sie gelten nur ihre eigenen Urteile
RICHTUNG_AB = 3                                     # so viele verbannte Sorten „Welle + hell“ bzw. „scharf“ → die Richtung wird gemieden
WELLE_AB = 6                                        # so viele verbannte Sorten einer Welle in EINER Aufgabe (von neun) → die Welle dort ganz
AUFGEGEBEN_AB = 18                                  # so viele Sorten EINER Aufgabe ausdrücklich verbannt (die Hälfte): die Aufgabe gilt als
                                                    # ganz verbannt – wer eine Sorte nach der anderen hinauswirft, will dort keinen Synth
SYNTH_ABSTAND_TON, SYNTH_ABSTAND_BISS = 0.035, 0.05  # so weit bleibt ein Klang unter einer Schwelle, hinter der Verbanntes liegt


def synth_gemieden():
    """Was aus den verbannten Synth-Sorten folgt → {"raus": {Kennung}, "hell": {Welle}, "scharf": bool, "wellen": {(Aufgabe, Welle)}}
      hell    Wellen, von denen mindestens drei Sorten „… hell …“ verbannt sind (über alle Melodie-Aufgaben): diese Welle kommt
              nirgends mehr hell (auch nicht in einer anderen Aufgabe – „Säge hell“ ist überall dieselbe Säge)
      scharf  mindestens drei verbannte Sorten „… scharf“: nichts Scharfes mehr
      wellen  in einer Aufgabe sechs von neun Sorten einer Welle verbannt: dort die ganze Welle
    Richtungen gelten nur mit „Bewertungen beeinflussen den Würfel“ und nie für Bass-Stimmen; ausdrücklich Verbanntes immer."""
    s = laden()
    raus = set(k for k in s["raus"] if k.startswith("synth/"))
    aus = {"raus": raus, "hell": set(), "scharf": False, "wellen": set()}
    if not raus or not EINFLUSS:
        return aus
    hell, welle, scharf = collections.Counter(), collections.Counter(), 0
    for k in raus:
        t = synth_teile(k)
        if not t:
            continue
        rolle, (w, ton, biss) = t
        welle[(rolle, w)] += 1
        if rolle in SYNTH_BASS_ROLLEN:
            continue
        if ton == 2:
            hell[w] += 1
        if biss == 2:
            scharf += 1
    aus["hell"] = set(w for w, n in hell.items() if n >= RICHTUNG_AB)
    aus["scharf"] = scharf >= RICHTUNG_AB
    aus["wellen"] = set(k for k, n in welle.items() if n >= WELLE_AB)
    return aus


def synth_erlaubt(rolle, stufen, gemieden=None):
    """Darf diese Sorte klingen? Nein, wenn sie verbannt ist oder in einer gemiedenen Richtung liegt (ausdrücklich Gutes bleibt)."""
    g = gemieden if gemieden is not None else synth_gemieden()
    k = synth_bauen(rolle, stufen)
    if k in g["raus"]:
        return False
    if laden()["gut"].get(k):
        return True
    w, ton, biss = stufen
    if (rolle, w) in g["wellen"]:
        return False
    if rolle in SYNTH_BASS_ROLLEN:
        return True
    return not ((ton == 2 and w in g["hell"]) or (biss == 2 and g["scharf"]))


def synth_alle_verbannt(rolle, gemieden=None):
    """Ist für diese Aufgabe keine einzige Sorte mehr erlaubt – oder so viele ausdrücklich verbannt, dass sie als aufgegeben gilt?
    Dann nimmt der Würfel, wo der Stil es zulässt, eine Aufnahme statt des Synths – sonst die dunkelste, weichste Fassung."""
    g = gemieden if gemieden is not None else synth_gemieden()
    if not g["raus"]:
        return False
    if sum(1 for k in g["raus"] if k.startswith(f"synth/{rolle} ") and synth_teile(k)) >= AUFGEGEBEN_AB:
        return True
    return not any(synth_erlaubt(rolle, (w, t, b), g) for w in range(len(SYNTH_WELLEN)) for t in range(3) for b in range(3))


def synth_spielraum(spur, gemieden=None):
    """Wie weit dürfen Filter und Resonanz dieser Synth-Stimme nach oben gefahren werden (Filterfahrt, Regie, Bogen), ohne dass
    sie hörbar zu einer verbannten oder gemiedenen Sorte wird? → (Filter, Resonanz) als Abstand nach oben; 1.0 = frei."""
    k = synth_kennung(spur)
    t = synth_teile(k) if k else None
    if not t:
        return 1.0, 1.0
    g = gemieden if gemieden is not None else synth_gemieden()
    if not g["raus"]:
        return 1.0, 1.0
    rolle, (w, ton, biss) = t
    cut, res = float(spur["p"].get("cut", 1.0)), float(spur["p"].get("res", 0.1))
    d_cut = d_res = 1.0
    for t2 in range(ton + 1, 3):                       # die nächste Klangfarbe darüber, die nicht sein darf (mit jeder Resonanz bis hierher)
        if not synth_erlaubt(rolle, (w, t2, biss), g):
            d_cut = max(0.0, SYNTH_TON_GRENZEN[t2 - 1] - SYNTH_ABSTAND_TON - cut)
            break
    erreichbar = [ton] + [t2 for t2 in range(ton + 1, 3) if SYNTH_TON_GRENZEN[t2 - 1] - cut <= d_cut]     # (so hell kann sie beim Fahren werden)
    for b2 in range(biss + 1, 3):
        if any(not synth_erlaubt(rolle, (w, t2, b2), g) for t2 in erreichbar):
            d_res = max(0.0, SYNTH_BISS_GRENZEN[b2 - 1] - SYNTH_ABSTAND_BISS - res)
            break
    return round(d_cut, 4), round(d_res, 4)


def klang_name(kennung):
    """Lesbarer Name für Listen und Meldungen: „Acid · Säge · hell · scharf“ (Synth) oder der Name hinter dem Schrägstrich."""
    t = synth_teile(kennung)
    if t:
        return f"{t[0]} · {SYNTH_WELLEN[t[1][0]]} · {SYNTH_TON[t[1][1]]} · {SYNTH_BISS[t[1][2]]}"
    return str(kennung).split("/", 1)[-1]


def synth_merken(kennung, spur, p):
    """Zum „gut“ eines Synth-Klangs gehört, wie er gerade eingestellt ist (Filter, Hüllkurve, Fett …) – ohne Tonhöhe und Pegel."""
    s = laden()
    s.setdefault("einst", {})[kennung] = {"spur": int(spur), "p": {k: round(float(p[k]), 4) for k in SYNTH_REGLER if k in p}}


def synth_bewertet():
    """Gibt es überhaupt Bewertungen zu Synth-Klängen? (Sonst rührt der Würfel nichts an.)"""
    s = laden()
    return (any(k.startswith("synth/") for k in s["raus"]) or any(k.startswith("synth/") for k in s["gut"])
            or (EINFLUSS and any(k.startswith("synth/") for k in s["punkte"])))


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


# ---- Track-Charakter (ab 1.66): im Radio bewertet – der Charakter des Wurfs kommt öfter oder seltener ----
# Dieselbe Rechnung wie bei den Würfel-Arten, nur für die Persönlichkeit eines Wurfs (charakter.py). Der Würfel liest sie
# in charakter.waehlen(): „gut“ gewichtet den Charakter hoch, „raus“ herunter – verboten wird nie etwas.
def charakter_punkt(stil, name, d):
    """Ein Punkt (+1 gut, −1 raus) auf den Charakter dieses Wurfs in diesem Stil."""
    if not name:
        return
    s = laden()
    ch = s.setdefault("charakter", {})
    key = f"{stil}/{name}"
    ch[key] = max(-5.0, min(5.0, float(ch.get(key, 0.0)) + d))
    if abs(ch[key]) < 0.01:
        del ch[key]
    _sichern()


def charakter_gewicht(stil, name):
    """Faktor für die Auslosung des Charakters: ab zwei Minuspunkten deutlich seltener (×0,4 … ×0,2), Gutes bis ×1,6."""
    if not EINFLUSS or not name:
        return 1.0
    p = float((laden().get("charakter") or {}).get(f"{stil}/{name}", 0.0))
    if p <= -2.0:
        return max(0.2, 0.4 - 0.1 * (-p - 2.0))
    return min(1.6, 1.0 + 0.15 * p) if p > 0 else 1.0


def kennung_fuer(spur):
    """Kennung des Klangs einer Spur: Sample („frei/kick Dub 1“, „kick/Rund“) oder Synth-Sorte („synth/Acid Säge hell scharf“).
    Dieselbe Rechnung wie in der App – auch das Radio braucht sie, ohne die Oberfläche zu fragen."""
    try:
        if spur["p"].get("typ", 0) >= 0.5:
            return synth_kennung(spur)
        eig = spur.get("eigen", "")
        if eig.startswith("frei/"):
            return eig
        nr = int(spur["p"].get("sample", 0))
        if eig:
            return None
        import klang
        return klang.NAMEN[nr] if nr < len(klang.NAMEN) else None
    except (KeyError, TypeError, ValueError, ImportError, IndexError):
        return None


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
         "eingaengig": (p.get("melodie") or {}).get("punkte"),          # (ab 1.40: Messwert des Hooks – so lässt sich die Messung an seinen Urteilen eichen)
         "bpm": round(float(p["g"].get("bpm", 0))), "grundton": int(p.get("grundton", 0)) % 12, "skala": p.get("skala", ""),
         "muster": (list(p["titel"]) + [""] * 16)[int(p.get("akt", 0)) % 16] if p.get("titel") else int(p.get("akt", 0)),
         # Synth-Spuren ab 1.37 mit Kennung („synth/Acid Säge hell scharf“); ältere Zeilen haben dort nur „synth“.
         # Ab 1.54 steht hinter den acht Spuren ein NEUNTER Eintrag: der eigene Klang der zweiten Stimme („“ = sie leiht sich
         # den der Melodie, wie bis 1.49, oder sie ist aus). Ältere Zeilen haben acht Einträge und bleiben so lesbar.
         "klaenge": [((synth_kennung(sp) or "synth") if sp["p"].get("typ", 0) >= 0.5 else (sp.get("eigen") or f"werk/{int(sp['p'].get('sample', 0))}"))
                     for sp in p["spuren"]] + [str((p.get("zweit") or {}).get("klang") or "")],
         "zweit": (lambda z: {"art": z.get("art", ""), "klang": str(z.get("klang") or ""), "gain": z.get("gain")} if z else None)(
             p.get("zweit") if isinstance(p.get("zweit"), dict) else None),
         "extras": [[str(x.get("rolle", "")), str(x.get("klang", "")), int(x.get("an", 1))] for x in ((p.get("extra") or {}).get("spuren") or [])]
         if isinstance(p.get("extra"), dict) and p.get("extras") in ("wenig", "voll") else []}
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
