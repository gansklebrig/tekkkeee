# -*- coding: utf-8 -*-
"""
Tekk-Maschine – Mastering: die Summe klingt wie fertig produziert und gemastert.

Die Kette selbst rechnet der Klang-Kern (engine.c, Abschnitt „Mastering“): Bus-Gruppen mit Kick-Ducking und Mono-Bass,
EQ, Kleber, drei Bänder mit Bass-Obertönen, Band/Röhre, Stereo-Breite, Begrenzer mit Vorschau (−1 dBTP) und eine langsame
Lautheits-Regelung (LUFS).  Hier steht, was dazu gehört, aber nicht in den Kern gehört (der Kern bleibt frei von Stilen und
Einstellungen, damit er auch in der Handy-Fassung unverändert läuft):

  • Profile je Stil – aus dem Feld „mastering“ des Stil-Profils (generator.STILE), sonst nach dem Namen des Stils
  • Lautheit: Zuhause −14 · Club −9 · Auftritt −12 LUFS (Auftritt: Reserve zum Band-Mischer)
  • Menüzeilen, Anzeige, Fernbedienung, automatische einfache Stufe bei hoher Last
Die Werte gehen als {"c": "master", "w": [[nummer, wert], …]} an die Ton-Maschine; der Kern lässt sie weich gleiten.
"""
import random
import json
import sys
import time

try:
    import schliff
except ImportError:                                    # (eine Fassung ohne schliff.py: der Kern nimmt seine Grundwerte)
    schliff = None
try:
    import klang
except ImportError:
    klang = None

# Nummern wie im Kern (enum MA_…)
AN, ZIEL, WAERME, BREITE, TIEF, MITTE, LUFT, KLEBER, MEHRBAND, SAETT, OBERTON, DUCK, MONO, PBREITE, STUFE = range(15)
# ab 1.39 – Feinschliff: ein gemeinsamer Raum, Breite je Rolle, Leben in den Drums (die Werte je Stil stehen in schliff.py)
RAUM, RVOR, RHP, RDUCK, BR_DRUMS, BR_MUSIK, BR_FX, DLEBEN, DZEIT, SAAT = range(15, 25)
# ab 1.46 – Synth-Helligkeit: ein Regler für alle Synth-Stimmen (0 dunkler … 1 heller, Grundwert 0,4)
SHELL = 25
SYNTH_HELL_GRUND = 0.4

LAUTHEIT = [("auftritt", "Auftritt", -12.0), ("zuhause", "Zuhause", -14.0), ("club", "Club", -9.0)]
LAUT_WERT = {k: v for k, _, v in LAUTHEIT}
LAUT_NAME = {k: n for k, n, _ in LAUTHEIT}

# Profile: tief/mitte/luft = EQ in dB (Low-Shelf 90 Hz, Kerbe 300 Hz gegen Matsch, Luft 10 kHz) · kleber, mehrband, saett, oberton = 0 … 1 ·
# duck = wie weit der Bass der Kick ausweicht (dB, 0 = gar nicht; die Musik weicht 40 % davon) · breite = Stereo-Breite über 200 Hz (1 = wie gemischt)
PROFILE = {
    "Ausgewogen": dict(tief=1.5, mitte=-1.0, luft=2.0, kleber=0.5, mehrband=0.5, saett=0.35, oberton=0.4, duck=2.0, breite=1.10),
    "Druck": dict(tief=1.5, mitte=-1.0, luft=2.0, kleber=0.6, mehrband=0.6, saett=0.4, oberton=0.5, duck=3.0, breite=1.10),
    "Dub": dict(tief=2.5, mitte=-0.5, luft=0.5, kleber=0.25, mehrband=0.3, saett=0.7, oberton=0.6, duck=0.5, breite=1.25),
    "Straff": dict(tief=1.0, mitte=-1.5, luft=3.0, kleber=0.6, mehrband=0.7, saett=0.3, oberton=0.5, duck=4.5, breite=1.10),
    "Satt": dict(tief=2.0, mitte=-1.0, luft=1.0, kleber=0.4, mehrband=0.4, saett=0.5, oberton=0.5, duck=1.5, breite=1.15),
    "Hart": dict(tief=1.0, mitte=-1.5, luft=2.5, kleber=0.8, mehrband=0.8, saett=0.45, oberton=0.5, duck=3.5, breite=1.05),
    "Weit": dict(tief=1.5, mitte=-0.5, luft=2.0, kleber=0.3, mehrband=0.35, saett=0.35, oberton=0.3, duck=0.0, breite=1.30),
    "Welle": dict(tief=1.5, mitte=-0.5, luft=2.5, kleber=0.5, mehrband=0.4, saett=0.4, oberton=0.4, duck=2.0, breite=1.20),
    "Beat": dict(tief=2.0, mitte=-1.0, luft=1.5, kleber=0.6, mehrband=0.6, saett=0.5, oberton=0.6, duck=2.0, breite=1.05),
}
PROFIL_TEXT = {"Ausgewogen": "ausgewogen", "Druck": "Druck, Kick vorn", "Dub": "warm, viel Band, weiter Raum", "Straff": "straff, starkes Ducking, helle Höhen",
               "Satt": "satt und weich", "Hart": "hart und laut", "Weit": "weit, ohne Ducking", "Welle": "breit, glänzend", "Beat": "fetter Bass, Punch"}
NACH_STIL = {"Dub": "Dub", "Psycore": "Straff", "Dark Psy": "Straff", "Psytrance": "Straff", "Downtempo": "Satt", "Hi-Tech": "Hart",
             "Hardtekk": "Hart", "Ambient-Techno": "Weit", "Dub-Techno": "Weit", "Synthwave": "Welle", "Darkwave": "Welle",
             "Hip-Hop": "Beat", "Dubstep": "Beat", "Glitch-Hop": "Beat", "Techno": "Druck", "Tekk": "Druck", "Acid": "Druck", "Psy-Bounce": "Druck"}
# andere Wörter, die im Feld „mastering“ eines Stil-Profils stehen können
WOERTER = {"warm": "Dub", "dub": "Dub", "straff": "Straff", "psy": "Straff", "dark": "Straff", "satt": "Satt", "weich": "Satt", "downtempo": "Satt",
           "hart": "Hart", "laut": "Hart", "hitech": "Hart", "hi-tech": "Hart", "weit": "Weit", "ambient": "Weit", "ruhig": "Weit", "welle": "Welle",
           "wave": "Welle", "beat": "Beat", "hiphop": "Beat", "hip-hop": "Beat", "bass": "Beat", "druck": "Druck", "techno": "Druck", "tekk": "Druck",
           "ausgewogen": "Ausgewogen", "neutral": "Ausgewogen"}


def profil_name(text):
    """Ein Profilname (auch klein geschrieben oder als Beschreibung wie „warm“) → Name in PROFILE oder None"""
    if not isinstance(text, str) or not text.strip():
        return None
    t = text.strip()
    for n in PROFILE:
        if n.lower() == t.lower():
            return n
    return WOERTER.get(t.lower())


def profil_fuer(stil):
    """Welches Profil zu einem Stil gehört: das Feld „mastering“ im Stil-Profil, sonst nach dem Namen"""
    try:
        import generator
        d = generator.STILE.get(stil) or {}
    except Exception:
        d = {}
    return profil_name(d.get("mastering")) or NACH_STIL.get(stil) or "Ausgewogen"


def raum_faktor(raum):
    """Regler „Raum“ 0 … 1 → Anteil des Hall-Rückwegs: 0 = aus, 0,5 = wie gemischt, 1 = viel (+4 dB)"""
    return 2.0 * raum if raum <= 0.5 else 1.0 + 1.2 * (raum - 0.5)


def schliff_einstellung(e):
    """(Klänge stimmen, Raum 0…1, Leben in den Drums 0…1) – Grundwerte: an, 50 %, 50 %"""
    return (bool(e.get("klaenge_stimmen", True)), _zahl(e.get("raum"), 0.5), _zahl(e.get("drum_leben"), 0.5))


def synth_hell(e):
    """Einstellung „Synth-Helligkeit“ 0 … 1 (Grundwert 0,4): versetzt Filter und Höhen-Abfall aller Synth-Stimmen im Kern"""
    return _zahl(e.get("synth_hell"), SYNTH_HELL_GRUND)


def synth_hell_text(v):
    return f"{v * 100:.0f} %" + (" · Grundwert" if abs(v - SYNTH_HELL_GRUND) < 0.005 else (" · dunkler" if v < SYNTH_HELL_GRUND else " · heller"))


def einstellung(e):
    """(an, lautheit, wärme, breite, profil-wahl) aus den Einstellungen – mit Standardwerten (an, Auftritt)"""
    laut = e.get("master_laut", "auftritt")
    return (bool(e.get("master_an", True)), laut if laut in LAUT_WERT else "auftritt", _zahl(e.get("master_waerme"), 0.5),
            _zahl(e.get("master_breite"), 0.5), e.get("master_profil") if e.get("master_profil") in PROFILE else "auto")


def _zahl(x, std):
    try:
        x = float(x)
        return min(1.0, max(0.0, x)) if x == x else std
    except (TypeError, ValueError):
        return std


def aktuelles_profil(app):
    _, _, _, _, wahl = einstellung(app.e)
    return profil_fuer(app.projekt.get("stil")) if wahl == "auto" else wahl


FEIN = ("tief", "luft", "kleber", "saett", "breite")      # woran die Handschrift je Wurf dreht (ab 1.86)
FEIN_WEITE = {"tief": 0.45, "luft": 0.5, "kleber": 0.12, "saett": 0.08, "breite": 0.06}
FEIN_GRENZE = {"tief": (0.4, 3.0), "luft": (0.3, 3.4), "kleber": (0.2, 0.9), "saett": (0.25, 0.75), "breite": (1.0, 1.35)}


def fein_fuer(projekt):
    """Die Mastering-Handschrift **dieses Wurfs** – kleine Abweichungen auf dem Profil des Stils (ab 1.86).

    Jeder Stil hat genau ein Mastering-Profil, und bis 1.85 bekam jeder Wurf desselben Stils damit exakt dieselben neun Werte
    (werkzeug/vielfalt.py: Merkmal „mastering“ 0 % Unterschied in allen 18 Stilen, Spektrum nur 9–17 %). Ein Mastering-Ingenieur
    wechselt zwar nicht je Stück die Philosophie, aber seine Einstellungen sind nie zweimal dieselben. Darum dreht jeder Wurf
    fest nach seiner Saat an fünf Werten – Tiefe, Luft, Kleber, Sättigung, Breite –, jeweils in Grenzen, die das Profil des
    Stils nicht verlassen. Das Profil (und sein Name) bleibt, der Klang bekommt eine eigene Handschrift."""
    try:
        saat = int((projekt or {}).get("saat") or 0)
        stil_ = str((projekt or {}).get("stil") or "")
    except (TypeError, ValueError, AttributeError):
        return {}
    if not saat and not stil_:
        return {}
    r = random.Random(f"{stil_}/{saat}/mastering-fein")
    return {k: r.uniform(-1.0, 1.0) * FEIN_WEITE[k] for k in FEIN}


def werte(e, stil, stufe=1, projekt=None):
    """alle Werte für den Kern → [[nummer, wert], …]. projekt: für die Saat (fester Zufall im „Leben in den Drums“) und
    den Raum des Tracks (Dub: die Spielart)."""
    an, laut, waerme, breite, wahl = einstellung(e)
    p = PROFILE[profil_fuer(stil) if wahl == "auto" else wahl]
    fein = fein_fuer(projekt) if wahl == "auto" else {}
    if fein:
        p = dict(p)
        for k, d in fein.items():
            lo, hi = FEIN_GRENZE[k]
            p[k] = round(max(lo, min(hi, float(p[k]) + d)), 3)
    w = [[ZIEL, LAUT_WERT[laut]], [WAERME, waerme], [BREITE, breite], [TIEF, p["tief"]], [MITTE, p["mitte"]], [LUFT, p["luft"]],
         [KLEBER, p["kleber"]], [MEHRBAND, p["mehrband"]], [SAETT, p["saett"]], [OBERTON, p["oberton"]], [DUCK, p["duck"]],
         [MONO, 1.0], [PBREITE, p["breite"]], [STUFE, stufe]]
    if schliff is not None:
        _, raum, leben = schliff_einstellung(e)
        r = schliff.raum_fuer(stil, projekt)
        try:
            saat = float(int((projekt or {}).get("saat") or 0) % 16777216)
        except (TypeError, ValueError):
            saat = 0.0
        w += [[RAUM, raum_faktor(raum)], [RVOR, r["vor"]], [RHP, r["hp"]], [RDUCK, r["duck"]], [BR_DRUMS, r["breite"][0]], [BR_MUSIK, r["breite"][1]],
              [BR_FX, r["breite"][2]], [DLEBEN, leben], [DZEIT, r["zeit"]], [SAAT, saat]]
    w.append([SHELL, synth_hell(e)])
    return w + [[AN, 1.0 if an else 0.0]]


# ---------------------------------------------------------------- Oberfläche
def senden(app, erzwingen=False):
    """Werte an die Ton-Maschine – nur wenn sich etwas geändert hat (oder erzwungen)"""
    w = werte(app.e, app.projekt.get("stil"), getattr(app, "_ms_stufe", 1), app.projekt)
    if klang is not None:                              # „Klänge stimmen“ gilt für den Würfel und das Klang-Regal
        klang.STIMMEN = schliff_einstellung(app.e)[0]
    sig = json.dumps(w)
    if erzwingen or sig != getattr(app, "_ms_gesendet", None):
        app._ms_gesendet = sig
        app.ton.cmd(c="master", w=w)


def pruefen(app):
    """aus der Bild-Schleife: höchstens zweimal je Sekunde – Stil gewechselt? Last zu hoch? (nie blockierend)"""
    jetzt = time.monotonic()
    if jetzt - getattr(app, "_ms_zeit", 0.0) < 0.5:
        return
    app._ms_zeit = jetzt
    if not getattr(app, "_stimmen_faden", False):       # einmal: Klänge, die nur am Gerät liegen, im Hintergrund vermessen
        app._stimmen_faden = True
        stimmen_starten(app)
    z = getattr(app, "z", None)
    try:
        last = float(z[67]) if z is not None and len(z) > 67 else 0.0
    except (TypeError, ValueError, IndexError):
        last = 0.0
    stufe = getattr(app, "_ms_stufe", 1)
    if stufe == 1 and last > 0.65:                     # eng: ohne Überabtastung und ohne drei Bänder (blendet über)
        app._ms_stufe, app._ms_eng_seit = 0, jetzt
    elif stufe == 0 and last < 0.45 and jetzt - getattr(app, "_ms_eng_seit", 0.0) > 30.0:
        app._ms_stufe = 1
    elif stufe == 0 and last >= 0.45:
        app._ms_eng_seit = jetzt
    senden(app)


def umschalten(app, d=0):
    app.e["master_an"] = not einstellung(app.e)[0]
    _speichern(app)


def laut_dreh(app, d=1):
    k = [x[0] for x in LAUTHEIT]
    app.e["master_laut"] = k[(k.index(einstellung(app.e)[1]) + (1 if (d or 1) > 0 else -1)) % len(k)]
    _speichern(app)


def wert_dreh(app, key, d):
    i = 2 if key == "master_waerme" else 3
    app.e[key] = round(min(1.0, max(0.0, einstellung(app.e)[i] + 0.05 * (d or 1))), 2)
    _speichern(app)


GRUNDWERTE = {"master_waerme": 0.5, "master_breite": 0.5, "raum": 0.5, "drum_leben": 0.5, "synth_hell": SYNTH_HELL_GRUND}


def schliff_dreh(app, key, d):
    """Raum und Leben in den Drums: 0 … 100 % in Schritten von 5 %"""
    app.e[key] = round(min(1.0, max(0.0, _zahl(app.e.get(key), GRUNDWERTE.get(key, 0.5)) + 0.05 * (d or 1))), 2)
    _speichern(app)


def grundwert(app, key):
    """Regler drücken = zurück auf den Grundwert"""
    app.e[key] = GRUNDWERTE[key]
    _speichern(app)


def stimmen_schalten(app, d=0):
    """„Klänge stimmen“ an/aus – wirkt sofort auf den laufenden Track (die Stimmung der Sample-Spuren wird neu gesetzt)"""
    app.e["klaenge_stimmen"] = not schliff_einstellung(app.e)[0]
    if klang is not None:
        klang.STIMMEN = app.e["klaenge_stimmen"]
    if schliff is not None:
        try:
            import modell
            for t, v in schliff.stimmung_neu(app.projekt):
                app.ton.cmd(c="p", t=t, k=modell.PI["tune"], v=v)
        except Exception:
            pass
    _speichern(app)


def _daten_ordner():
    for name in ("tekk", "__main__"):
        m = sys.modules.get(name)
        if m is not None and hasattr(m, "DATEN"):
            return m.DATEN
    return None


def stimmen_starten(app):
    """Der Hintergrund-Faden, der eigene Aufnahmen und Pack-Klänge ohne Messwerte vermisst (stimmen.py). Er wartet, solange Musik
    läuft oder der Auftritts-Modus an ist, und hält die Oberfläche nie auf."""
    daten = _daten_ordner()
    if not daten:
        return

    def beschaeftigt():
        z = getattr(app, "z", None)
        try:
            if z is not None and len(z) > 0 and float(z[0]) > 0.5:
                return True
            m = sys.modules.get("tekk") or sys.modules.get("__main__")
            return bool(m is not None and hasattr(m, "auftritt_an") and m.auftritt_an())
        except Exception:
            return False

    def lauf():                                        # (auch das Laden des Moduls geschieht im Hintergrund – nie im Bild-Faden von der Karte lesen)
        try:
            import stimmen
            stimmen.starten(daten, beschaeftigt)
        except Exception:
            pass
    import threading
    threading.Thread(target=lauf, daemon=True, name="tm-stimmen-start").start()


def eigen_einpassen(app, t, name):
    """Eine eigene Aufnahme wurde von Hand auf Spur t gelegt: hat sie einen klaren Ton (am Gerät gemessen), wird sie in die Tonart
    gestimmt. → Halbtöne oder None (dann bleibt alles, wie es ist)"""
    try:
        import modell
        stimmen = sys.modules.get("stimmen")            # (vom Hintergrund-Faden geladen; fehlt es noch, bleibt die Spur unberührt)
        if stimmen is None:
            return None
        sp = app.projekt["spuren"][t]
        st = stimmen.eigen_einpassen(sp, name, app.projekt.get("grundton", 0), schliff_einstellung(app.e)[0])
        if st is None:
            return None
        for k_ in ("tune", "keyref", "folgt", "grund"):
            app.ton.cmd(c="p", t=t, k=modell.PI[k_], v=float(sp["p"][k_]))
        app.melde(f"auf {modell.NOTEN[int(app.projekt.get('grundton', 0)) % 12]} gestimmt ({st:+.2f} Halbtöne)".replace(".", ","), 1.5)
        return st
    except Exception:
        return None


def stufen_text(x, aus="aus", worte=("wenig", "mittel", "viel")):
    """0…1 → „aus“ · „wenig 25 %“ · „mittel 50 %“ · „viel 100 %“"""
    if x <= 0.001:
        return aus
    return f"{worte[0] if x < 0.38 else worte[1] if x < 0.68 else worte[2]} · {x * 100:.0f} %"


def stimmen_text(e):
    an = schliff_einstellung(e)[0]
    t = ""
    try:
        st = sys.modules.get("stimmen")                # (nur wenn der Hintergrund-Faden es schon geladen hat)
        t = st.text() if st is not None else ""
    except Exception:
        pass
    return ("an" if an else "aus") + (" · " + t if t else "")


def profil_dreh(app, d=1):
    k = ["auto"] + list(PROFILE)
    app.e["master_profil"] = k[(k.index(einstellung(app.e)[4]) + (1 if (d or 1) > 0 else -1)) % len(k)]
    _speichern(app)


def _speichern(app):
    """Einstellungen sichern wie jede andere Menüzeile (json_speichern der Oberfläche schreibt im Hintergrund) und schicken"""
    for name in ("tekk", "__main__"):
        m = sys.modules.get(name)
        if m is not None and hasattr(m, "json_speichern") and hasattr(m, "EINST"):
            try:
                m.json_speichern(m.EINST, app.e)
            except Exception:
                pass
            break
    senden(app)


def laut_text(e):
    k = einstellung(e)[1]
    return f"{LAUT_NAME[k]} {LAUT_WERT[k]:.0f} LUFS".replace("-", "−") + (" · Reserve zum Band-Mischer" if k == "auftritt" else "")


def profil_text(app):
    wahl = einstellung(app.e)[4]
    n = aktuelles_profil(app)
    return (f"automatisch: {n} ({PROFIL_TEXT[n]})" if wahl == "auto" else f"{n} ({PROFIL_TEXT[n]})")


def mess_text(z):
    """kurz, für Menü und Fernbedienung: „−12,1 LUFS · Spitze −1,2 dB · Kleber 1,5 dB“"""
    if z is None or len(z) < 50 or z[46] <= 0.01:
        return "aus"
    t = f"{z[42]:.1f} LUFS · Spitze {z[45]:.1f} dB · Kleber {z[43]:.1f} dB · Begrenzer {z[44]:.1f} dB"
    if z[47] < 0.5:
        t += " · einfache Stufe (Last)"
    return t.replace(".", ",").replace("-", "−")


def menue_zeilen(app):
    """flache Menüzeilen (eine Überschrift, keine Unterliste)"""
    e = app.e
    return [{"kopf": True, "text": "Mastering – klingt wie fertig produziert"},
            {"text": "Mastering", "wert": lambda: "an" if einstellung(e)[0] else "aus", "dreh": lambda d=0: umschalten(app, d), "ok": lambda: umschalten(app)},
            {"text": "Lautheit (am Band-Mischer: Auftritt)", "wert": lambda: laut_text(e), "dreh": lambda d=1: laut_dreh(app, d), "ok": lambda: laut_dreh(app, 1)},
            {"text": "Wärme (Band, Bass-Obertöne, weichere Höhen)", "wert": lambda: f"{einstellung(e)[2] * 100:.0f} %", "dreh": lambda d=1: wert_dreh(app, "master_waerme", d),
             "ok": lambda: grundwert(app, "master_waerme")},
            {"text": "Profil", "wert": lambda: profil_text(app), "dreh": lambda d=1: profil_dreh(app, d)},
            {"text": "Jetzt", "wert": lambda: mess_text(getattr(app, "z", None))},
            {"kopf": True, "text": "Klang – der Feinschliff (drücken = Grundwert)"},
            {"text": "Klänge stimmen (auf den Cent in die Tonart, Kick auf Grundton/Quinte)", "wert": lambda: stimmen_text(e),
             "dreh": lambda d=0: stimmen_schalten(app, d), "ok": lambda: stimmen_schalten(app)},
            {"text": "Raum (ein gemeinsamer Hall je Stil)", "wert": lambda: stufen_text(schliff_einstellung(e)[1]),
             "dreh": lambda d=1: schliff_dreh(app, "raum", d), "ok": lambda: grundwert(app, "raum")},
            {"text": "Breite (Hats, Flächen, Effekte breit – Bass, Kick, Melodie mittig)", "wert": lambda: stufen_text(einstellung(e)[3], "schmal"),
             "dreh": lambda d=1: wert_dreh(app, "master_breite", d), "ok": lambda: grundwert(app, "master_breite")},
            {"text": "Leben in den Drums (kein Schlag wie der andere)", "wert": lambda: stufen_text(schliff_einstellung(e)[2]),
             "dreh": lambda d=1: schliff_dreh(app, "drum_leben", d), "ok": lambda: grundwert(app, "drum_leben")},
            {"text": "Synth-Helligkeit (alle Synth-Stimmen: dunkler … heller)", "wert": lambda: synth_hell_text(synth_hell(e)),
             "dreh": lambda d=1: schliff_dreh(app, "synth_hell", d), "ok": lambda: grundwert(app, "synth_hell")}]


# ---------------------------------------------------------------- Fernbedienung (Handy)
def fern_stand(app):
    an, laut, waerme, breite, _ = einstellung(app.e)
    z = getattr(app, "z", None)
    stimmen_an, raum, leben = schliff_einstellung(app.e)
    return {"an": an, "laut": laut, "lauten": [[k, n, v] for k, n, v in LAUTHEIT], "waerme": waerme, "breite": breite,
            "profil": aktuelles_profil(app), "mess": mess_text(z), "raum": raum, "drum_leben": leben, "klaenge_stimmen": stimmen_an,
            "synth_hell": synth_hell(app.e)}


def vom_handy(app, b):
    v = b.get("v")
    if v == "an" and isinstance(b.get("an"), bool):
        app.e["master_an"] = b["an"]
    elif v == "laut" and b.get("laut") in LAUT_WERT:
        app.e["master_laut"] = b["laut"]
    elif v in ("waerme", "breite") and isinstance(b.get("x"), (int, float)):
        app.e["master_" + v] = round(_zahl(b["x"], 0.5), 2)
    elif v in ("raum", "drum_leben", "synth_hell") and isinstance(b.get("x"), (int, float)):
        app.e[v] = round(_zahl(b["x"], GRUNDWERTE[v]), 2)
    elif v == "klaenge_stimmen" and isinstance(b.get("an"), bool):
        if b["an"] != schliff_einstellung(app.e)[0]:
            stimmen_schalten(app)
        return
    else:
        return
    _speichern(app)
