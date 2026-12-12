# -*- coding: utf-8 -*-
"""
Tekk-Maschine – der Audio-Eingang (Handpan, Mikrofon, Instrument über die Klinke der Soundkarte). Ab 1.37.

Warum es das gibt: Bis 1.35 stand der Pegel „Eingang“ in jedem Projekt ab Werk auf 0 und war nur als eine Zeile weit unten
im Menü zu finden – die Handpan kam per MIDI an, war aber nicht zu hören. Dazu kann der Eingang der Soundkarte selbst zu
sein (Zynthian V5: „ADC Left/Right Input“ = „No Select“ – dann kommt in keinem Programm etwas an).

Jetzt gehört der Eingang dem Gerät, nicht dem Projekt: an/aus und Lautstärke stehen in den Einstellungen
(„eingang_an“, „eingang_laut“) und gelten für jedes Projekt und jeden Wurf. Ab Werk aus (kein Rauschen, keine
Rückkopplung ungefragt). Beim Einschalten wird im Hintergrund die Soundkarte geprüft und geöffnet
(zyngemeinsam.soundkarte – das Einschalten ist der Tipp dafür); kommt danach kein Signal, sagt es eine Meldung im Klartext.

Bedienung: MENU → ganz oben „Eingang (Handpan)“ · ALT + Regler 2 (drehen = Lautstärke, drücken = an/aus) · als Belegung
für jeden Drehregler („Eingang (Handpan)“, „Eingang→Hall“, „Eingang→Delay“).

Nichts hier wartet im Oberflächen-Faden: amixer läuft in einem eigenen Faden, das Ergebnis holt takt() je Bild ab.
"""
import threading
import time

import zg

GRUND = 1.0                 # Grundwert der Lautstärke (100 % = unverändert)
MAX = 2.0                   # mehr gibt der Regler nicht her – der Kern begrenzt den Eingang zusätzlich weich vor der Summe
SCHRITT = 0.05
STILL = 0.003               # Spitze darunter (≈ −50 dBFS) zählt als „kein Signal“
WARTEN = 6.0                # so lange nach dem Einschalten auf ein Signal warten, dann die Meldung
ORT = "MENU → Eingang (Handpan)"


def _st(app):
    st = app.__dict__.get("eingang_st")
    if st is None:
        st = app.__dict__["eingang_st"] = {"karte": "", "karte_art": "", "neu": None, "faden": None, "seit": None, "max": 0.0,
                                           "signal": ""}
    return st


def an(app):
    return bool(app.e.get("eingang_an"))


def laut(app):
    try:
        v = float(app.e.get("eingang_laut", GRUND))
    except (TypeError, ValueError):
        v = GRUND
    return max(SCHRITT, min(MAX, v)) if v == v else GRUND


def anwenden(app):
    """Einstellung → Projekt und Kern. Läuft bei jedem einst_senden (also nach jedem Laden und Würfeln): der Eingang bleibt,
    wie er am Gerät steht. Beim ersten Mal (ältere Einstellungen) gilt, was im offenen Projekt stand."""
    e, g = app.e, app.projekt["g"]
    if e.get("eingang_an") is None:
        try:
            alt = float(g.get("in_gain", 0) or 0)
        except (TypeError, ValueError):
            alt = 0.0
        e["eingang_an"] = alt > 0.001
        e["eingang_laut"] = max(SCHRITT, min(MAX, alt)) if alt > 0.001 else GRUND
        app.einst_speichern()
    v = round(laut(app), 3) if an(app) else 0.0
    g["in_gain"] = v
    app.ton.cmd(c="g", k="in_gain", v=v)


def schalten(app, neu=None, grundwert=False, pruefen=True, melden=True):
    """an/aus (neu=None: umschalten). grundwert: beim Einschalten zurück auf 100 %. Beim Einschalten: „direkt hören“ an,
    Soundkarte im Hintergrund prüfen und öffnen."""
    e = app.e
    war = an(app)
    neu = (not war) if neu is None else bool(neu)
    e["eingang_an"] = neu
    if neu and grundwert:
        e["eingang_laut"] = GRUND
    if neu and not e.get("ein_monitor", True):                  # sonst wäre nur der Hall-/Echo-Anteil zu hören
        e["ein_monitor"] = True
        app.ton.cmd(c="g", k="in_mon", v=1)
    app.einst_speichern()
    anwenden(app)
    st = _st(app)
    if neu and not war:
        st.update(seit=time.monotonic(), max=0.0, signal="")
        if pruefen:
            karte_pruefen(app, oeffnen=True)
    elif not neu:
        st.update(seit=None, signal="")
    if melden:
        app.melde(f"Eingang (Handpan): {text(app)}", 2.0)
    app.dirty()


def dreh(app, d=0, wert=None):
    """Lautstärke; aus 0 herausdrehen schaltet ein, auf 0 drehen schaltet aus (die gemerkte Lautstärke bleibt dann beim Grundwert)."""
    e = app.e
    v = (laut(app) if an(app) else 0.0) + d * SCHRITT if wert is None else float(wert)
    v = max(0.0, min(MAX, round(v / SCHRITT) * SCHRITT))
    if v < SCHRITT * 0.5:
        if an(app):
            e["eingang_laut"] = GRUND
            schalten(app, False, melden=False)
        return
    e["eingang_laut"] = v
    if not an(app):
        return schalten(app, True, melden=False)
    app.einst_speichern()
    anwenden(app)
    app.dirty()


def text(app):
    if not an(app):
        return "aus"
    st = _st(app)
    return f"an · {laut(app) * 100:.0f} %" + (f" · {st['signal']}" if st["signal"] else "")


def laut_text(app):
    return f"{laut(app) * 100:.0f} %" + ("" if an(app) else " (Eingang ist aus)")


def karte_text(app):
    st = _st(app)
    if st["faden"] is not None and st["faden"].is_alive():
        return "wird geprüft …"
    return st["karte"] or "antippen = prüfen und öffnen"


def karte_pruefen(app, oeffnen=True):
    """Soundkarte lesen und – wenn der Eingang zu ist – öffnen. Im eigenen Faden (amixer kann Sekunden brauchen); das Ergebnis
    liegt danach in st["neu"] und wird von takt() gemeldet. Im Dauertest und ohne Bibliothek wird nichts verstellt."""
    st = _st(app)
    sk = getattr(zg, "soundkarte", None) if zg.da else None
    if sk is None:
        st.update(karte="nicht prüfbar (braucht das Mischpult ZynSimple ab 11.08)", karte_art="fehlt")
        return False
    if st["faden"] is not None and st["faden"].is_alive():
        return False
    darf = bool(oeffnen) and not app.dauertest_laeuft()

    def lauf():
        try:
            stand = sk.eingang_stand()
            if not stand:
                erg = ("keine", "kein Eingangsregler gefunden – hat diese Soundkarte einen Eingang?")
            else:
                p = sk.pruefen(stand)
                if p["zu"] and darf:
                    geaendert = sk.oeffnen(stand)
                    p2 = sk.pruefen(sk.eingang_stand())
                    if p2["zu"]:
                        erg = ("zu", p2["satz"] + " – ließ sich nicht öffnen")
                    else:
                        erg = ("geoeffnet", "war zu – jetzt geöffnet (" + ", ".join(geaendert[:2]) + ")")
                elif p["zu"]:
                    erg = ("zu", p["satz"])
                else:
                    erg = ("offen", "offen")
        except Exception as ex:                                 # nie den Faden mit einem Fehler verlieren
            erg = ("fehler", f"Prüfung ging nicht: {ex}")
        st["neu"] = erg
    st["faden"] = threading.Thread(target=lauf, name="eingang-soundkarte", daemon=True)
    st["faden"].start()
    return True


def takt(app, jetzt):
    """Je Bild (billig): Ergebnis der Soundkarten-Prüfung abholen und melden; nach dem Einschalten einmal sagen, wenn kein
    Signal ankommt."""
    st = app.__dict__.get("eingang_st")
    if st is None:
        return
    neu = st["neu"]
    if neu is not None:
        st["neu"] = None
        st["karte_art"], st["karte"] = neu
        if neu[0] in ("zu", "keine", "fehler"):
            app.melde(f"Soundkarten-Eingang: {neu[1]} ({ORT})", 6)
        elif neu[0] == "geoeffnet":
            app.melde(f"Soundkarten-Eingang {neu[1]}", 4)
            if st["seit"] is not None:
                st.update(seit=jetzt, max=0.0)                  # ab jetzt kann erst ein Signal kommen
    if st["seit"] is not None and an(app):
        st["max"] = max(st["max"], app.pegel_spitze)
        if st["max"] >= STILL:
            st.update(seit=None, signal="")
        elif jetzt - st["seit"] > WARTEN and not (st["faden"] is not None and st["faden"].is_alive()):
            st.update(seit=None, signal="kein Signal")
            app.melde("Eingang ist an, aber es kommt kein Signal an – Kabel in der Eingangs-Klinke? Handpan laut genug? "
                      f"({ORT} zeigt den Pegel)", 7)
    elif st["signal"] and app.pegel_spitze >= STILL:
        st["signal"] = ""


def regler(app):
    """Belegung für einen Drehregler: drehen = Lautstärke (0 = aus), drücken = an/aus (an kommt mit dem Grundwert 100 %)"""
    return ("Eingang (Handpan)", text(app), (laut(app) / MAX) if an(app) else 0.0, lambda d: dreh(app, d),
            lambda: schalten(app, grundwert=True))


def menue_zeilen(app, glob_zeile, pegel_malen):
    """Der Abschnitt ganz oben im Menü. glob_zeile(key) baut die übliche Zeile für einen Projekt-Regler (Hall-/Echo-Anteil)."""
    import bild as B
    return [{"kopf": True, "text": "Eingang (Handpan) – Klinke der Soundkarte · auch ALT + Regler 2"},
            {"text": "Eingang (Handpan) hören", "wert": lambda: text(app), "farbe": B.GOLD2,
             "ok": lambda: schalten(app), "dreh": lambda d=0: schalten(app, d > 0 if d else None)},
            {"text": "Lautstärke Eingang", "wert": lambda: laut_text(app), "dreh": lambda d: dreh(app, d * 2)},
            {"text": "Pegel am Eingang", "malen": pegel_malen},
            glob_zeile("in_rev"), glob_zeile("in_dly"),
            {"text": "Soundkarten-Eingang", "wert": lambda: karte_text(app), "ok": lambda: karte_pruefen(app, True)}]
