# -*- coding: utf-8 -*-
"""
Tekk-Maschine – Tasten, Halte-Ebenen und Licht.

Ein Gedanke für alles: **Taste antippen = das, was draufsteht. Taste halten = ihre Ebene** – solange sie gehalten wird,
bekommen die anderen Tasten eine zweite Bedeutung, leuchten in den passenden Farben und das Bild zeigt die Tastenkarte.

  ALT   halten   Schnellgriffe: Regler 1–4 = Tempo · Swing · Filter · Lautstärke, dazu Speichern, Rückgängig, Mitschnitt …
  MIXER halten   Stumm-Ebene: die acht Nummern-Tasten schalten die Spuren stumm (leuchten in Spurfarbe)
  CTRL  halten   Spur-Ebene: Nummern-Taste = Spur wählen und anspielen
  ZS3   halten   Muster-Ebene: Nummern-Taste = Muster wechseln (im Takt)
  PAD   halten   Bau-Ebene: Nummern-Taste = nächste Figur für diese Spur
  REC   halten   Pad-Ebene: Nummern-Taste = Pad 1–8 abfeuern (Ansagen, Sätze, Weisheiten, Hupen, Effekte – auf die nächste Achtel); F1 = nächste Bank, F2 = vorige Bank, PLAY = Mikro aufnehmen

Die acht Nummern-Tasten sind NUMMERN (zwei Reihen à vier). karte() beschreibt für jeden Zustand – jede Ansicht, jede
Liste, das Klang-Regal, die Hilfe, jede Ebene – was jede Taste gerade tut und wie sie leuchtet; daraus entstehen
sowohl die LEDs als auch die Tastenkarte im Bild. Beides kann darum nie auseinanderlaufen.
"""
import time

import bild as B
import eingang
import gemeinsam as GM
import generator
import mitspiel
import modell as M
import zg

NUMMERN = ["BACK", "UP", "SEL", "F3", "LEFT", "DOWN", "RIGHT", "F4"]
EBENEN = {"ALT": "Schnellgriffe", "MIXER": "Stumm-Ebene", "CTRL": "Spur-Ebene", "ZS3": "Muster-Ebene", "PAD": "Bau-Ebene", "TEMPO": "Szenen-Ebene", "REC": "Pad-Ebene"}
# so liegen die 20 Tasten in der Tastenkarte (Reihenfolge der Tasten-Nummern des Zynthian V5)
RASTER = [["MENU", "MIXER", "CTRL", "ZS3"], ["ALT", "TEMPO", "PAD", "F1"], ["REC", "STOP", "PLAY", "F2"],
          ["BACK", "UP", "SEL", "F3"], ["LEFT", "DOWN", "RIGHT", "F4"]]
ALLE = [t for reihe in RASTER for t in reihe]
ANSICHT_TASTE = {t: a for a, _, t in M.ANSICHTEN}
TIPP_SEK = 0.45                    # kürzer gehalten = angetippt
KARTE_NACH = 0.22                  # so lange gehalten, dann erscheint die Tastenkarte
# ▲/▼ in Listen gedrückt halten = immer schneller rollen: (ab so vielen Sekunden gehalten, Einträge je Sekunde)
ROLL_STUFEN = ((0.4, 9.0), (1.5, 18.0), (3.0, 55.0), (5.0, 180.0))
ROLL_HOECHSTENS = 40               # nie mehr Schritte in einem Takt (falls das Bild einmal stockte)

AUS = (0, 0, 0)
MATT = (10, 6, 2)
GOLD, GRUEN, ROT, ORANGE, VIOLETT, ROSA, GELB, WEISS = (150, 100, 20), (0, 140, 40), (160, 10, 10), (160, 60, 0), (110, 20, 140), (160, 30, 70), (140, 120, 0), (120, 110, 90)
SPUR_LED = [(170, 20, 20), (170, 70, 0), (150, 130, 0), (150, 110, 50), (0, 150, 60), (70, 150, 10), (120, 30, 150), (170, 40, 80)]


def dunkler(rgb, f=0.12):
    return tuple(int(c * f) for c in rgb)


def ebene(app):
    """Die gehaltene Ebenen-Taste – oder None. Gilt auch, während ein Menü, eine Liste oder die Hilfe offen ist (ab 1.20)."""
    return app.halt or None


# ---------------------------------------------------------------------------------------------------------
# Menü offen: die Hotkeys der zuletzt benutzten Seite gelten weiter (ab 1.20)
# ---------------------------------------------------------------------------------------------------------
# Dem Menü (jeder Liste, dem Klang-Regal, der Hilfe, jeder Einstellungsseite) gehören nur diese Tasten – und nur, solange
# keine Ebenen-Taste gehalten wird. Alles andere (F1–F4, ALT + …, PLAY, STOP, TEMPO, REC 5 s, Ebene + Nummer, die übrigen
# Regler) wirkt wie auf der Seite, die zuletzt offen war: ansicht, mseite, kseite, mixseite bleiben ja stehen.
MENUE_TASTEN = ("UP", "DOWN", "LEFT", "RIGHT", "SEL", "BACK", "MENU")
FENSTER_TASTEN = ("PAD", "CTRL", "MIXER", "ZS3", "ALT")     # antippen wechselt sonst Fenster/Seite – im Menü tut Antippen nichts
DREH_EBENEN = ("ALT", "REC")                                # geben dem Drehen eigene Bedeutung: dann gehört auch Regler 1 der Ebene
DRUCK_EBENEN = ("ALT", "REC", "ZS3")                        # geben dem Drücken von Regler 1 eigene Bedeutung


def menue_offen(app):
    return app.liste is not None or bool(app.hilfe)


def menue_regler(app):
    """Nummern (0–3) der Drehregler, die gerade dem Menü gehören. Grundsatz: nur Regler 1 (blättert, ändert den Wert der
    Zeile, drücken = auswählen). Ausnahmen mit festen Reglern stehen an der Liste (menue_regler): Klang-Regal 1 + 2,
    Passwort-Tastatur 1 + 2, Schnitt alle vier. Die Hilfe braucht keinen."""
    if app.liste is None:
        return ()
    return tuple(getattr(app.liste, "menue_regler", (0,)))


def menue_gehoert(app, name, drehen=False):
    """True: diese Taste (dieser Regler) bedient gerade das offene Menü. False: sie wirkt wie auf der letzten Seite."""
    if not menue_offen(app):
        return False
    if name.startswith("DREH") and name[4:].isdigit():
        i = int(name[4:]) - 1
        return i in menue_regler(app) and app.halt not in (DREH_EBENEN if drehen else DRUCK_EBENEN)
    if app.halt:                                                # Ebene gehalten: Pfeile, SEL, BACK, MENU gehören der Ebene
        return False
    return name in MENUE_TASTEN


# ---------------------------------------------------------------------------------------------------------
# Was tut jede Taste gerade – und wie leuchtet sie?
# ---------------------------------------------------------------------------------------------------------
def _nummern(app, e, k):
    """Die acht Nummern-Tasten, solange die Ebenen-Taste e gehalten wird."""
    p, z = app.projekt, app.z
    for i, t in enumerate(NUMMERN):
        sp = p["spuren"][i]
        if e == "MIXER":
            k[t] = (sp["name"] + (" stumm" if sp["p"]["mute"] else ""), dunkler(SPUR_LED[i], 0.1) if sp["p"]["mute"] else SPUR_LED[i])
        elif e == "CTRL":
            k[t] = (sp["name"], SPUR_LED[i] if i == app.spur else dunkler(SPUR_LED[i], 0.3))
        elif e == "PAD":
            k[t] = (sp["name"] + ": Figur", SPUR_LED[i] if any(app.muster["spuren"][i]) else dunkler(SPUR_LED[i], 0.25))
        elif e == "REC":
            pd = app.pad_belegung()[i]
            blitz = time.monotonic() - app.pad_blitz.get(i, -9) < 0.25
            k[t] = (pd["name"] if pd["kennung"] else "–", WEISS if blitz else (SPUR_LED[pd["farbe"]] if pd["kennung"] else AUS))
        elif e == "TEMPO":
            sz = p["szenen"][i]
            k[t] = (f"Szene {i + 1}" + (" leer" if sz is None else ""), ROT if app.sz_speichern else (GRUEN if sz == app.stumm_maske() and sz is not None else (dunkler(GOLD, 0.06) if sz is None else GOLD)))
        else:
            m = app.bank * 8 + i
            leer = M.muster_leer(p["muster"][m])
            laeuft = bool(z and z[0] > 0.5 and int(z[2]) == m)
            k[t] = (M.MUSTER_NAMEN[m] + (" leer" if leer else ""), GRUEN if laeuft else (GOLD if m == p["akt"] else (dunkler(GOLD, 0.08) if leer else dunkler(GOLD, 0.45))))


FENSTER = {"PAD": "Raster", "CTRL": "Klang", "MIXER": "Mischer", "ZS3": "Spielen"}      # die vier Fenster (Grund-Karte)
REC_HELL = (230, 20, 20)


def karte(app):
    """→ (titel, {taste: (beschriftung, (r, g, b))}, [vier Regler-Beschriftungen])
    Läuft ein Würfel-Übergang, blinkt ZS3 (damit wird gewürfelt) orange, bis er fertig ist.
    Die Belegung erbt die gemeinsame Grund-Karte (zyngemeinsam.tasten.karte_erben): wo die Tekk-Maschine eine feste Taste
    anders belegt (Ebenen, Listen, Bühnen-Check), steht das als Ausnahme mit Grund. Dazu REC 5 s halten (füllt sich von matt
    nach hellrot) und das Pulsieren von REC, solange eine Aufnahme läuft."""
    titel, k, regler = _karte(app)
    if getattr(app, "wue", None) and app.halt != "ZS3" and "ZS3" in k:
        an = int(time.monotonic() * 3) % 2
        k["ZS3"] = (k["ZS3"][0] + " · Übergang läuft", ORANGE if an else dunkler(ORANGE, 0.2))
    ruhe = getattr(app, "ruhe_an", False) and getattr(app, "ruhebild", None) is not None
    rh = getattr(app, "rec_halt", None)
    if rh is not None and not ruhe:
        f = rh["k"].fortschritt()
        farbe = tuple(int(a + (b - a) * f) for a, b in zip(dunkler(ROT, 0.15), REC_HELL))
        text = f"weiter halten → {rh['text']}"
        if rh["taste"]:                                         # Touch-Knopf: keine Taste gehalten – nur REC füllt sich mit
            k[rh["taste"]] = (text, farbe)
        k["REC"] = (text if rh["taste"] in ("REC", None) else k.get("REC", ("", farbe))[0], farbe)
    elif not ruhe and aufnahme_laeuft(app) and "REC" in k and ebene(app) in (None, "REC"):
        import math
        puls = 0.3 + 0.7 * (0.5 + 0.5 * math.sin(time.monotonic() * 2 * math.pi * 1.2))
        k["REC"] = (k["REC"][0], tuple(int(c * puls) for c in REC_HELL))
    if zg.da and not ruhe:
        k = _grund_erben(app, k)
    return titel, k, regler


def aufnahme_laeuft(app):
    return bool(app.rec or app.mitschnitt or getattr(app, "mikro_an", False) or getattr(app, "mitschreiben", False))


def _grund_erben(app, k):
    """karte() über die Grund-Karte aller Apps: was die Tekk-Maschine an festen Tasten anders macht, geht als Ausnahme durch."""
    t = zg.tasten
    try:
        aktiv = {a: tt for a, _, tt in M.ANSICHTEN}.get(app.ansicht)
        zustand = {"spielt": app.spielt(), "aufnahme": app.rec, "alt": app.halt == "ALT"}
        grund = t.grund_karte(FENSTER, aktiv, zustand)
        fest = set(t.grund_laden().get("fest", {}))
        ausnahmen = {x: "Tekk: " + str(k[x][0]) for x in fest if x in k and k[x] != grund.get(x)}
        return t.karte_erben(k, fenster=FENSTER, aktiv=aktiv, zustand=zustand, ausnahmen=ausnahmen)
    except Exception:
        return k


# ---------------------------------------------------------------------------------------------------------
# Aufnahme nur nach 5 s Halten (gilt für REC, ALT + REC = Mitschnitt, REC-Ebene + PLAY = Mikro auf die Pads)
# ---------------------------------------------------------------------------------------------------------
def _rec_was(app, was):
    if was == "aufnahme":                                       # Touch-Knopf „Aufn.“: immer die Spur-Aufnahme
        return ("Aufnahme stoppen" if app.rec else "Aufnahme starten"), lambda: app.rec_setzen(not app.rec)
    if was == "mitschreiben":                                   # Touch-Knopf „mitschreiben“ (Kette)
        return ("Kette mitschreiben stoppen" if app.mitschreiben else "Kette mitschreiben starten"), app.mitschreiben_schalten
    if was == "mitschnitt":
        return ("Mitschnitt stoppen" if app.mitschnitt else "Mitschnitt starten"), lambda: app.mitschnitt_setzen(not app.mitschnitt)
    if was == "mikro":
        return ("Mikro-Aufnahme stoppen" if app.mikro_an else "Mikro-Aufnahme starten"), app.mikro_umschalten
    if app.ansicht == "muster" and app.mseite == 1:
        return ("Kette mitschreiben stoppen" if app.mitschreiben else "Kette mitschreiben starten"), app.mitschreiben_schalten
    return ("Aufnahme stoppen" if app.rec else "Aufnahme starten"), lambda: app.rec_setzen(not app.rec)


def rec_halten_start(app, taste, was, jetzt=None, nachher=None, liste=None):
    """taste: die gehaltene Taste (REC, PLAY, SEL, DREH1 …) oder None für einen Touch-Knopf (dann bricht Loslassen oder
    Wegziehen des Fingers ab, siehe halte_zone). liste: im Menü gehalten – schließt sich die Liste, ist das Halten vorbei.
    nachher: läuft nach dem Auslösen (z. B. das Menü schließen)."""
    text, tun = _rec_was(app, was)

    def fertig():
        app.halt_benutzt = True                                 # Loslassen danach ist kein Antippen mehr
        tun()
        if nachher is not None:
            nachher()
    k = GM.halte_klasse()(taste or "TOUCH", GM.rec_halten_s(), fertig)
    k.druck(time.monotonic() if jetzt is None else jetzt)
    app.rec_halt = {"k": k, "taste": taste, "was": was, "text": text, "ebene": app.halt if taste else None, "liste": liste}
    app.eingabe_zeit = time.monotonic()


def rec_halten_ab(app):
    rh = getattr(app, "rec_halt", None)
    if rh is not None:
        try:
            GM.abbrechen(rh["k"])
        except Exception:
            pass
    app.rec_halt = None


def rec_halten_takt(app, jetzt=None):
    """Im Bildtakt: ist die Zeit um, auslösen (einmal). Ohne Faden – fällt ein Bild aus, kommt es im nächsten."""
    rh = getattr(app, "rec_halt", None)
    if rh is None:
        return False
    if rh.get("liste") is not None and app.liste is not rh["liste"]:   # Menü zu (BACK, MENU, anderes Fenster): vorbei
        rec_halten_ab(app)
        return False
    jetzt = time.monotonic() if jetzt is None else jetzt
    app.eingabe_zeit = jetzt                                    # volle Bildrate, damit der Fortschritt flüssig läuft
    if GM.ausloesen(rh["k"], jetzt):
        app.rec_halt = None
        return True
    return False


def halte_zone(app, rect, was, nachher=None, liste=None, vorher_down=None, vorher_drag=None):
    """Touch-Knopf, der eine Aufnahme startet/stoppt: 5 s gedrückt halten (wie REC). → dict(down, drag, up) für zonen.neu.
    Loslassen vorher oder den Finger aus dem Knopf ziehen bricht ab – ohne dass etwas passiert."""
    import pygame
    r = pygame.Rect(rect)

    def down(p):
        if vorher_down:
            vorher_down(p)
        if getattr(app, "ruhe_an", False):
            return
        rec_halten_start(app, None, was, nachher=nachher, liste=liste)
        app.rec_halt["zone"] = r

    def drag(p):
        if vorher_drag:
            vorher_drag(p)
        rh = getattr(app, "rec_halt", None)
        if rh is not None and rh["taste"] is None and rh.get("zone") == r and not r.collidepoint(p):
            rec_halten_ab(app)                                  # weggezogen

    def up(p):
        rh = getattr(app, "rec_halt", None)
        if rh is not None and rh["taste"] is None:
            rec_halten_ab(app)                                  # zu früh losgelassen (nach dem Auslösen ist rec_halt schon leer)
    return {"down": down, "drag": drag, "up": up}


def halte_fortschritt(app, rect):
    """0…1, wenn gerade dieser Touch-Knopf gehalten wird (für den Balken im Knopf), sonst None."""
    rh = getattr(app, "rec_halt", None)
    if rh is None or rh["taste"] is not None or rh.get("zone") is None:
        return None
    import pygame
    if rh["zone"] != pygame.Rect(rect):
        return None
    try:
        return max(0.0, min(1.0, float(rh["k"].fortschritt())))
    except Exception:
        return None


def rec_halten_text(app, jetzt=None):
    """„weiter halten → Aufnahme starten (3 s)“ – für das Bild; None, wenn nichts gehalten wird"""
    rh = getattr(app, "rec_halt", None)
    if rh is None:
        return None
    import math
    f = rh["k"].fortschritt(jetzt)
    rest = max(0, math.ceil((1.0 - f) * GM.rec_halten_s() - 1e-6))
    return f"weiter halten → {rh['text']} ({rest} s)", f


def _rec_halten_eingabe(app, name, an):
    """Jede andere Taste bricht ab; Loslassen der gehaltenen Taste (oder ihrer Ebene) auch – ohne dass etwas passiert."""
    rh = getattr(app, "rec_halt", None)
    if rh is None:
        return
    if an and name != rh["taste"]:
        rec_halten_ab(app)
    elif not an and (name == rh["taste"] or name == rh.get("ebene") or name == rh.get("partner")):
        rec_halten_ab(app)                                      # (ADMIN vor dem Auslösen losgelassen: auch vorbei)


def _menue_tasten(app):
    """Nur die Tasten, die dem offenen Menü gehören → ({taste: (text, farbe)}, Name, [vier Regler-Beschriftungen])"""
    z = app.liste
    if z is None:                                               # Hilfe: Pfeile, SEL, BACK, MENU schließen sie
        k = {t: ("Hilfe schließen", dunkler(GOLD, 0.3)) for t in MENUE_TASTEN}
        k["BACK"] = ("Hilfe schließen", ROT)
        return k, "Kurzanleitung", ["", "", "", ""]
    art = getattr(z, "karten_art", None)
    if art == "zeichen":                                        # Passwort-Tastatur (WLAN)
        bereit = z.bereit()
        k = dict(UP=("Reihe hoch", GOLD), DOWN=("Reihe runter", GOLD), SEL=("Taste tippen", GOLD),
                 LEFT=("löschen", ORANGE if z.laenge else dunkler(ORANGE, 0.25)), RIGHT=("Verbinden", GRUEN if bereit else dunkler(GRUEN, 0.15)),
                 BACK=("zurück zur WLAN-Liste", ROT), MENU=("schließen", dunkler(GOLD, 0.4)))
        return k, "Passwort", ["Taste wählen · drücken: tippen", "Reihe · drücken: Auge", "", ""]
    if art == "kacheln":                                        # die Kachelseite des Menüs (ab 1.74)
        k = dict(UP=("Kachel hoch", GOLD), DOWN=("Kachel runter", GOLD), LEFT=("Kachel links", GOLD), RIGHT=("Kachel rechts", GOLD),
                 SEL=("öffnen", GRUEN), BACK=("Menü schließen", ROT), MENU=("alles in einer Liste", GOLD))
        return k, "Menü", ["Kachel wählen · drücken: öffnen", "", "", ""]
    regal = isinstance(z, B.Regal)
    zweisp = getattr(z, "spalten", 1) > 1
    k = dict(UP=("hoch", GOLD), DOWN=("runter", GOLD), LEFT=("links" if regal or zweisp else "Wert −", GOLD), RIGHT=("rechts" if regal or zweisp else "Wert +", GOLD),
             SEL=("anhören + nehmen" if regal else "auswählen", GRUEN), BACK=("zurück", ROT), MENU=("schließen", dunkler(GOLD, 0.4)))
    if art == "wlan":                                           # WLAN-Liste: nur ▲ ▼ SEL BACK (nichts zum Drehen)
        k.update(LEFT=("", AUS), RIGHT=("", AUS), SEL=("verbinden / suchen", GRUEN))
        return k, "WLAN", ["blättern", "", "", ""]
    if art == "bluetooth":                                      # Bluetooth-Seite: SEL wird matt, solange etwas läuft
        bt = getattr(app, "bt", None)
        k.update(LEFT=("", AUS), RIGHT=("", AUS),
                 SEL=("verbinden / suchen", dunkler(GRUEN, 0.3) if bt is not None and bt.beschaeftigt() and bt.arbeit != "schaut" else GRUEN))
        return k, "Bluetooth", ["blättern", "", "", ""]
    if art == "schnitt":
        return k, "Schnitt", ["Anfang", "Ende", "Pad", "Bank"]
    if regal:
        return k, "Klang-Regal", ["Fach", "Klang für Klang", "", ""]
    return k, "Liste", ["Wert / blättern", "", "", ""]


def _menue_karte(app):
    """Menü offen: die Karte der zuletzt benutzten Seite, darüber nur die Menü-Tasten (zg.menue_durchreichen).
    Wird eine Ebenen-Taste gehalten, gilt ihre Karte ganz – wie auf der Seite."""
    titel_s, k_s, regler_s = _seiten_karte(app)
    mk, name, mreg = _menue_tasten(app)
    mr = menue_regler(app)
    if app.halt:
        regler = [mreg[i] if (i in mr and app.halt not in DREH_EBENEN) else regler_s[i] for i in range(4)]
        return f"{name} offen · {titel_s}", k_s, regler
    seite = dict(k_s)
    for t in FENSTER_TASTEN:                                    # antippen wechselt im Menü nichts – halten = Ebene wie immer
        if t in seite and t in EBENEN:
            seite[t] = ("halten: " + EBENEN[t], seite[t][1])
    k = zg.menue_durchreichen(seite, mk)
    regler = [mreg[i] if i in mr else regler_s[i] for i in range(4)]
    return f"{name} · sonst wie {titel_s}", k, regler


def _karte(app):
    """→ (titel, {taste: (beschriftung, (r, g, b))}, [vier Regler-Beschriftungen])"""
    if getattr(app, "ruhe_an", False) and getattr(app, "ruhebild", None) is not None:
        # Ruhebild: ein weiches Licht wandert über die Tasten, bei Musik pulsiert es dezent im Takt; jede Taste weckt nur
        import ruhebild
        rb = app.ruhebild
        puls = rb.puls_jetzt() if hasattr(rb, "puls_jetzt") else 0.0
        if getattr(rb, "party_f", 0.0) > 0.3:                     # Party: kräftiges Lauflicht genau im Takt
            licht = ruhebild.tasten_licht_party(RASTER, rb.viertel, max(0.5, rb.pegel))
            return "Party-Ruhebild · jede Taste holt das Pult zurück", {t: ("zurück zum Pult", licht.get(t, MATT)) for t in ALLE}, ["", "", "", ""]
        licht = ruhebild.tasten_licht(RASTER, time.monotonic() - rb.t0, puls, rb.pegel)
        return "Ruhebild · jede Taste holt das Pult zurück", {t: ("zurück zum Pult", licht.get(t, MATT)) for t in ALLE}, ["", "", "", ""]
    if menue_offen(app):
        return _menue_karte(app)
    return _seiten_karte(app)


def _seiten_karte(app):
    """Die Karte der Seite (Ansicht + Seite + gehaltene Ebene) – auch, wenn gerade ein Menü darüber liegt."""
    z = app.z
    schlag = bool(z and z[0] > 0.5 and int(z[1]) % 4 == 0)
    spielt = app.spielt()
    p = app.projekt
    k = {t: ("", AUS) for t in ALLE}
    regler = [r[0] for r in app.regler()]
    e = ebene(app)
    if e == "ALT":
        k.update(ALT=("Schnellgriffe", VIOLETT), MENU=("Speichern", GOLD), TEMPO=("Metronom", GELB if app.e["metronom"] else dunkler(GELB, 0.3)),
                 PAD=("Bauen-Regler", GRUEN if app.rmodus == "spur" else dunkler(GRUEN, 0.3)), CTRL=("Klang-Regal", GOLD), MIXER=("alle Spuren laut", GOLD),
                 ZS3=("Variation davon", GOLD), REC=("Mitschnitt", ROT if app.mitschnitt else dunkler(ROT, 0.35)), PLAY=("von vorn", GRUEN),
                 STOP=("alles still", ROT), BACK=("Rückgängig", ORANGE), UP=("Spur hoch", SPUR_LED[app.spur]), DOWN=("Spur runter", SPUR_LED[app.spur]),
                 LEFT=("Muster zurück", GOLD), RIGHT=("Muster weiter", GOLD),
                 SEL=("Spur stumm", ROT if p["spuren"][app.spur]["p"]["mute"] else dunkler(ROT, 0.35)),
                 )
        for f_ in ("F1", "F2", "F3", "F4"):                      # der zweite Satz Halte-Effekte (frei belegbar)
            k[f_] = _f_karte(app, "ALT+" + f_)
        return "ALT gehalten · Schnellgriffe", k, ["Tempo", "Eingang (Handpan): " + eingang.text(app), "Filter", "Lautstärke"]
    if e:
        k[e] = (EBENEN[e], WEISS)
        if e != "TEMPO":
            k["TEMPO"] = ("", AUS)
        _nummern(app, e, k)
        if e == "MIXER":
            hz = app.hoert_zu()
            k.update(F1=("alle laut", GOLD), F2=("Solo " + p["spuren"][app.spur]["name"], GELB),
                     REC=("Tekk hört zu" + (" · " + mitspiel.wert(app.e, "hoert_platz") if hz else " (aus)"), GRUEN if hz else dunkler(GRUEN, 0.22)))
        elif e == "CTRL":
            fest_ = app.spur in p.get("fest", [])
            k.update(F1=("Klang-Regal", GOLD), F2=("Spur würfeln", ORANGE), REC=("fest beim Würfeln", GOLD if fest_ else dunkler(GOLD, 0.25)))
            if app.e.get("daumen", True) and app.spur_kennung():
                k.update(PLAY=("Klang gut", GRUEN), MENU=("Klang raus", ROT))
        elif e == "PAD":
            k.update(F1=("Regler: " + {"schritt": "Schritt", "spur": "Bauen", "fein": "Fein"}[app.rmodus], GRUEN if app.rmodus != "schritt" else dunkler(GRUEN, 0.3)), F2=("Takt 1 → alle", ORANGE),
                     PLAY=("✎ Halten aus" if getattr(app, "bearbeiten", False) else "✎ Halten: Variation wiederholen", GOLD if getattr(app, "bearbeiten", False) else dunkler(GOLD, 0.3)))
        elif e == "REC":
            k.update(F1=("Bank ▸ " + app.pad_bank_text(), GOLD), F2=("Bank ◂ zurück", GOLD), PLAY=("■ Aufnahme fertig" if app.mikro_an else "● Mikro aufnehmen", ROT), STOP=("alles still", ROT))
            regler = [f"Stimm-Effekt: {app.stimm_fx_name(True)}", f"Stärke {app.stimm_fx_st() * 100:.0f} %", "Bank ◂ ▸", "Pad-Pegel"]
        elif e == "TEMPO":
            k.update(F1=("Speichern: dann Szene drücken", ROT if app.sz_speichern else dunkler(ROT, 0.3)), F2=("alle laut", GOLD))
        else:
            regler = ["Wurf gut · nochmal: mehr davon", "Wurf schlecht → neu (drücken)",
                      (regler[2] + " · " if len(regler) > 2 and regler[2] else "") + "drücken: Melodie " + ("Kurz" if M.spielmethode(p) == "bogen" else "Bögen"),
                      (regler[3] + " · " if len(regler) > 3 and regler[3] else "") + "drücken: 2. Stimme " + M.ZWEITSTIMME_TEXT[M.zweitstimme(p)]]
            k.update(REC=("Würfeln", ORANGE), MENU=("Würfel-Art: " + app.art(), GOLD), MIXER=("in die Set-Liste", GOLD),
                     CTRL=("Set-Liste: nächster", GRUEN), PAD=("Set-Liste: voriger", dunkler(GRUEN, 0.5)),
                     ALT=("zurück zum letzten Wurf", ORANGE if app.wurf_davor else MATT))
            k.update(F1=("Bank " + ("C/D" if app.bank == 0 else "A/B"), GOLD), F2=("Variation davon", ORANGE),
                     PLAY=(("Kette an" if not app.e["lied"] else "Kette hält · weiter" if app.kette_haelt else "Kette halten"),
                           GELB if (app.e["lied"] and app.kette_haelt) else GRUEN if app.e["lied"] else dunkler(GRUEN, 0.3)),
                     TEMPO=("Übergang (4 Takte)", ORANGE if app.ueb else dunkler(ORANGE, 0.4)))
        return f"{e} gehalten · {EBENEN[e]}", k, regler
    # ---- Grundbelegung der Ansicht ----
    a = app.ansicht
    for an, name, t in M.ANSICHTEN:
        k[t] = (name + " · halten: " + EBENEN[t].split("-")[0], GOLD if an == a else MATT)
    k["ALT"] = ("Spielen · halten: Schnellgriffe", dunkler(VIOLETT, 0.25))
    if a == "raster" and app.rmodus == "spur":
        k["PAD"] = ("Raster · Bauen an", GRUEN)
    if a == "raster" and app.rmodus == "fein":
        k["PAD"] = ("Raster · Fein an", VIOLETT)
    if a == "mischer" and zg.da:
        k["MIXER"] = (("Mischer", "Bühnen-Check · MIXER: Mischer", "MIDI-Weg · MIXER: Mischer")[app.mixseite % 3], GOLD)
    if a == "muster":
        k["ZS3"] = (("Spielen · nochmal: Lied", "Lied · nochmal: Radio", "Mehr · nochmal: Lied", "Effekt-Pult · nochmal: Mehr",
                     "Bühne · nochmal: Spielen", "Radio · nochmal: Spielen")[app.mseite], GOLD)
        k["ALT"] = (("Effekt-Pult · halten: Schnellgriffe" if app.mseite == 0 else "Spielen · halten: Schnellgriffe"), VIOLETT if app.mseite == 3 else dunkler(VIOLETT, 0.25))
    k.update(MENU=("Menü", dunkler(GOLD, 0.3)), TEMPO=("Tempo tippen · halten: Szenen", GELB if schlag else MATT),
             PLAY=("Start/Stop", (0, 120 if schlag else 40, 20) if spielt else (0, 14, 4)), STOP=("Stop", dunkler(ROT, 0.2)),
             REC=("Aufnahme · halten: Pads", ROT if app.rec else ((120, 30, 0) if app.mitschnitt else dunkler(ROT, 0.12))))
    for f_ in ("F1", "F2", "F3", "F4"):                          # Halte-Effekte (im Spielen-Fenster ein eigener Satz; frei belegbar)
        k[f_] = _f_karte(app, ("Muster:" if a == "muster" else "") + f_)
    pfeil = dunkler(GOLD, 0.25)
    if a == "raster":
        hat = bool(app.schritt())
        k.update(LEFT=("Schritt ←", pfeil), RIGHT=("Schritt →", pfeil), UP=("Spur ↑", dunkler(SPUR_LED[app.spur], 0.35)), DOWN=("Spur ↓", dunkler(SPUR_LED[app.spur], 0.35)),
                 SEL=("Schritt löschen" if hat else "Schritt setzen", SPUR_LED[app.spur] if hat else dunkler(SPUR_LED[app.spur], 0.3)), BACK=("–", AUS))
        if app.kopie is not None:
            n = len(app.kopie["ziele"])
            k.update(SEL=(f"Einfügen ({n})", GRUEN if n else dunkler(GRUEN, 0.3)), BACK=("Kopieren abbrechen", ROT))
        elif getattr(app, "bearbeiten", False):
            k.update(BACK=("✎ Halten aus – Kette läuft weiter", GOLD))
        elif app.festhalten is not None:
            k.update(BACK=("wieder dem Takt folgen", GOLD))
    elif a == "klang":
        k.update(LEFT=("Seite ←", pfeil), RIGHT=("Seite →", pfeil), UP=("Spur ↑", dunkler(SPUR_LED[app.spur], 0.35)), DOWN=("Spur ↓", dunkler(SPUR_LED[app.spur], 0.35)),
                 SEL=("Spur würfeln", ORANGE), BACK=("zum Raster", MATT))
    elif a == "mischer" and app.mixseite == 1 and zg.da:
        c = app.gm.check
        w = bool(c and c.wartet_auf_antwort())
        takt_rot = bool(c and any(p_["id"] == "takt" and p_["stufe"] == "rot" for p_ in c.punkte()))
        k.update(PLAY=("Bühnen-Check: nochmal prüfen", GRUEN), F1=("Testnote klingt", GRUEN if w else dunkler(GRUEN, 0.2)),
                 F2=("Testnote klingt nicht", ROT if w else dunkler(ROT, 0.2)),
                 SEL=("Takt: die Tekk-Maschine führt", GOLD if takt_rot else MATT), BACK=("zurück zum Mischer", MATT),
                 LEFT=("", AUS), RIGHT=("", AUS), UP=("", AUS), DOWN=("", AUS))
    elif a == "mischer" and app.mixseite == 2 and zg.da:
        k.update(UP=("Gerät ↑", GOLD), DOWN=("Gerät ↓", GOLD), LEFT=("Kanal −", pfeil), RIGHT=("Kanal +", pfeil),
                 SEL=("Thru an/aus", GRUEN), BACK=("zurück zum Mischer", MATT))
    elif a == "mischer":
        k.update(LEFT=("Spur ←", dunkler(SPUR_LED[app.spur], 0.35)), RIGHT=("Spur →", dunkler(SPUR_LED[app.spur], 0.35)),
                 SEL=("stumm", ROT if p["spuren"][app.spur]["p"]["mute"] else dunkler(ROT, 0.3)), BACK=("zum Raster", MATT))
    elif a == "muster" and app.mseite == 1:
        k.update(LEFT=("Akkord ←", pfeil), RIGHT=("Akkord →", pfeil), UP=("Akkord höher", GOLD), DOWN=("Akkord tiefer", GOLD),
                 SEL=(M.MUSTER_NAMEN[p["akt"]] + " in die Kette", GRUEN), BACK=("zum Raster", MATT), REC=("Kette mitschreiben", ROT if app.mitschreiben else dunkler(ROT, 0.3)))
    elif a == "muster" and app.mseite == 3:
        k.update(SEL=("Effekt-Art wechseln", VIOLETT), BACK=("zurück zu Mehr", MATT))
    elif a == "muster" and app.mseite == 2:
        k.update(BACK=("zurück zum Lied", MATT))
    elif a == "muster" and app.mseite == 4:
        k.update(BACK=("zurück zum Spielen", MATT), REC=("Aufnahme · halten: Pads", WEISS if app.rec else GOLD))
    elif a == "muster" and app.mseite == 5:
        import radio as RA                                  # Radio: bewerten, weiterschalten, festhalten, behalten – alles auf Tasten
        laeuft = RA.an(app)
        fest_ = bool(RA.zustand(app).get("fest"))
        k.update(UP=("Wurf gut", GRUEN if laeuft else dunkler(GRUEN, 0.3)),
                 DOWN=("Wurf raus → nächster", ROT if laeuft else dunkler(ROT, 0.3)),
                 LEFT=(("Wurf freigeben" if fest_ else "Wurf festhalten"), GELB if fest_ else dunkler(GELB, 0.35)),
                 RIGHT=("Wurf behalten (Set-Liste)", GOLD),
                 SEL=(("nächster Wurf" if laeuft else "Radio an"), ORANGE if laeuft else GRUEN),
                 BACK=("zurück zum Spielen", MATT))
    elif a == "muster":
        k.update(LEFT=("Muster ←", pfeil), RIGHT=("Muster →", pfeil), UP=("Reihe ↑", pfeil), DOWN=("Reihe ↓", pfeil), SEL=("Track würfeln", ORANGE), BACK=("zum Raster", MATT))
    titel = dict((x[0], x[1]) for x in M.ANSICHTEN)[a]
    if a == "mischer" and zg.da and app.mixseite:
        titel = ("Mischer", "Bühnen-Check", "MIDI-Weg")[app.mixseite % 3]
    if a == "muster":
        titel = ("Spielen", "Lied", "Mehr", "Effekt-Pult", "Bühne", "Radio")[app.mseite]
    elif a == "raster":
        titel = "Raster · Regler: " + {"schritt": "Schritt", "spur": "Bauen", "fein": "Fein"}[app.rmodus]
    return titel, k, regler


def leds(app):
    h = app.e.get("led_hell", 1.0)
    jetzt = time.monotonic()
    if jetzt - app.led_voll > 3.0:                              # alle 3 s alles neu senden (Helfer später gestartet, Meldung verloren)
        app.led_voll = jetzt
        app.led_alt.clear()
    _, k, _ = karte(app)
    for name, (_, rgb) in k.items():
        rgb = tuple(max(0, min(255, int(c * h))) for c in rgb)
        if app.led_alt.get(name) != rgb:
            try:
                app.led_sock.sendto(f"L {name} {rgb[0]} {rgb[1]} {rgb[2]}".encode(), app.tasten_sock)
                app.led_alt[name] = rgb                         # nur merken, was wirklich rausging
            except OSError:
                pass


# ---------------------------------------------------------------------------------------------------------
# Tasten
# ---------------------------------------------------------------------------------------------------------
def _muster_schritt(app, d):
    """zum nächsten/vorigen Muster, das etwas enthält"""
    m = app.projekt["akt"]
    for _ in range(M.NPAT):
        m = (m + d) % M.NPAT
        if not M.muster_leer(app.projekt["muster"][m]):
            break
    app.muster_wahl(m)
    app.melde(f"Muster {M.MUSTER_NAMEN[m]}", 1.5)


F_FARBE = {"fill": ORANGE, "build": GELB, "stutter": ROSA, "break": ROT, "drums": VIOLETT, "melodie": VIOLETT, "wurf": ROSA, "hall": GOLD,
           "sprung": GELB, "tauch": ORANGE, "roll": ROSA, "boden": ROT, "tops": VIOLETT, "bass": VIOLETT, "kick": ROT, "steig": ORANGE,
           "hoch": GELB, "zerre": ROT, "strudel": GRUEN, "bremse": GOLD, "ruhe": GOLD, "autotune": ORANGE, "mikrorec": ROT}


def _f_karte(app, platz):
    key = app.f_belegung(platz)
    if not key:
        return ("", AUS)
    name = app.F_EFFEKTE[key].split(" (")[0]
    if key == "stutter":
        name += " " + M.STOTTER[app.e["stotter"] % len(M.STOTTER)][1]
    if key == "ruhe":
        return (name, dunkler(F_FARBE[key], 0.3))
    return (name + " (halten)", F_FARBE[key] if app.f_aktiv(key) else dunkler(F_FARBE[key], 0.3))


def _f_druck(app, name, key):
    """Halte-Effekt einschalten und merken, welche Taste ihn hält."""
    _f_los(app, name)                                          # (falls von dieser Taste noch etwas hängt)
    app.f_haelt[name] = key
    app.effekt(key, True)


def _alle_laut(app):
    for t in range(M.NT):
        if app.projekt["spuren"][t]["p"]["mute"]:
            app.stumm(t)
    app.solo_maske = 0
    app.ton.cmd(c="g", k="solomask", v=0)
    app.melde("Alle Spuren laut", 1.5)


def _in_ebene(app, e, name, an):
    """Taste, während eine Ebenen-Taste gehalten wird. → True, wenn sie etwas getan hat"""
    if e == "ALT" and name in ("F1", "F2", "F3", "F4"):       # ALT + F-Taste: der zweite Satz Halte-Effekte (frei belegbar)
        key = app.f_belegung("ALT+" + name)
        if not key:
            return False
        if an:
            _f_druck(app, name, key)
            app.alt_fx.add(key)
        return True
    if not an:
        if e == "REC" and name in NUMMERN:                      # REC + Nummer losgelassen: Halten fürs Bewerten vorbei
            app.pad_halten(NUMMERN.index(name), False)
        return False
    nr = NUMMERN.index(name) if name in NUMMERN else -1
    if e == "ALT":
        tun = {"MENU": app.speichern, "TEMPO": app.metronom, "PAD": app.rmodus_wechsel, "CTRL": app.klang_wahl, "MIXER": lambda: _alle_laut(app),
               "ZS3": app.variation, "REC": lambda: rec_halten_start(app, "REC", "mitschnitt"), "PLAY": lambda: (app.ton.cmd(c="play", an=1), app.melde("Von vorn", 1.2)),
               "STOP": app.panik, "BACK": app.zurueck, "UP": lambda: app.spur_wahl((app.spur - 1) % M.NT, True), "DOWN": lambda: app.spur_wahl((app.spur + 1) % M.NT, True),
               "LEFT": lambda: _muster_schritt(app, -1), "RIGHT": lambda: _muster_schritt(app, 1), "SEL": lambda: app.stumm(app.spur),
               "F3": app.stotter_weiter, "F4": lambda: app.glob_aendern("filter", wert=0.5),
               "DREH1": app.tippen, "DREH2": lambda: eingang.schalten(app, grundwert=True), "DREH3": lambda: app.glob_aendern("filter", wert=0.5),
               "DREH4": lambda: app.glob_aendern("vol", wert=0.8)}.get(name)
    elif nr >= 0:
        tun = {"MIXER": lambda: app.stumm(nr), "CTRL": lambda: app.spur_wahl(nr, True), "ZS3": lambda: app.variation_waehlen(app.bank * 8 + nr),
               "PAD": lambda: (app.spur_wahl(nr), app.figur_dreh(1)), "TEMPO": lambda: app.szene(nr), "REC": lambda: (app.pad_spielen(nr), app.pad_halten(nr, True, name))}[e]
    else:
        tun = {("MIXER", "F1"): lambda: _alle_laut(app), ("MIXER", "F2"): lambda: app.solo(app.spur), ("CTRL", "F1"): app.klang_wahl,
               ("MIXER", "REC"): app.hoert_schalten,
               ("CTRL", "F2"): app.spur_wuerfeln, ("PAD", "F1"): app.rmodus_wechsel, ("PAD", "F2"): app.takt_kopieren, ("PAD", "PLAY"): app.bearbeiten_schalten,
               ("ZS3", "F1"): lambda: setattr(app, "bank", 1 - app.bank), ("ZS3", "F2"): app.variation, ("ZS3", "PLAY"): app.kette_halten,
               ("ZS3", "TEMPO"): app.uebergang, ("ZS3", "REC"): lambda: app.wuerfeln(app.stil()), ("ZS3", "MENU"): app.art_weiter,
               ("ZS3", "DREH1"): lambda: app.wurf_bewerten(True), ("ZS3", "DREH2"): lambda: app.wurf_bewerten(False),
               ("ZS3", "DREH3"): app.spielmethode_setzen, ("ZS3", "DREH4"): app.zweitstimme_setzen,
               ("ZS3", "ALT"): app.wurf_zurueck, ("ZS3", "MIXER"): app.set_merken, ("ZS3", "CTRL"): lambda: app.set_gehen(1), ("ZS3", "PAD"): lambda: app.set_gehen(-1),
               ("CTRL", "REC"): app.fest_schalten,
               **({("CTRL", "PLAY"): app.daumen_hoch, ("CTRL", "MENU"): app.daumen_runter} if app.e.get("daumen", True) else {}), ("TEMPO", "F1"): lambda: setattr(app, "sz_speichern", not app.sz_speichern),
               ("TEMPO", "F2"): lambda: _alle_laut(app), ("REC", "F1"): app.pad_bank_weiter, ("REC", "F2"): lambda: app.pad_bank_weiter(-1), ("REC", "PLAY"): lambda: rec_halten_start(app, "PLAY", "mikro"),
               ("REC", "DREH1"): app._stimm_fx_aus, ("REC", "DREH2"): lambda: app.stimm_fx_st_dreh(wert=0.5), ("REC", "DREH3"): app.pad_kategorie_liste}.get((e, name))
    if tun is None:
        return False
    tun()
    return True


def _antippen(app, name):
    """Ebenen-Taste kurz gedrückt: ihre normale Aufgabe"""
    if name == "TEMPO":
        return app.tippen()
    if name == "REC":                                          # REC antippen startet nie eine Aufnahme (ab 1.17): 5 s halten
        text, _ = _rec_was(app, "rec")
        return app.melde(f"ADMIN + REC 5 s halten = {text}", 2.5)
    if name == "ALT":                                          # ALT antippen: von überall zum Spielen · dort nochmal = Effekt-Pult und zurück
        hier = app.ansicht == "muster"
        app.mseite = 3 if (hier and app.mseite == 0) else 0
        app.ansicht = "muster"
        return
    a = ANSICHT_TASTE[name]
    if app.ansicht == a == "raster":
        app.rmodus_wechsel()
    elif app.ansicht == a == "klang":
        app.kseite = (app.kseite + 1) % len(app.klang_seiten())
    elif app.ansicht == a == "muster":
        app.mseite = (1, 5, 1, 2, 0, 0)[app.mseite]            # Spielen → Lied → Radio → Spielen; aus „Mehr“ und dem Effekt-Pult eine Stufe zurück; Bühne → Spielen
    elif app.ansicht == a == "mischer" and zg.da:              # MIDI-Weg und Bühnen-Check liegen seit 1.26 nur im Menü
        app.mixseite = 0                                       # (Abschnitt „Bühne“ ganz oben) – MIXER führt immer zum Mischer
    elif a == "mischer":
        app.mixseite = 0
    app.ansicht = a


def _f_los(app, name):
    """Was diese F-Taste beim Drücken eingeschaltet hat, wieder ausschalten – egal, in welchem Fenster oder welcher Ebene
    man inzwischen ist (sonst bliebe z. B. der Aufbau hängen, wenn man mit gehaltener Taste das Fenster wechselt)."""
    key = app.f_haelt.pop(name, None)
    if key is None:
        return False
    app.effekt(key, False)
    app.alt_fx.discard(key)
    app.muster_fx.pop(name, None)
    return True


def roll_tempo(dauer):
    """Wie viele Einträge je Sekunde, wenn ▲/▼ so lange gehalten wird (0 = noch nicht wiederholen)."""
    tempo = 0.0
    for ab, je_s in ROLL_STUFEN:
        if dauer >= ab:
            tempo = je_s
    return tempo


def rollen_takt(app, jetzt=None):
    """Aus dem Hauptschleifen-Takt: solange ▲/▼ in einer Liste gehalten wird, in Stufen immer schneller weiterrollen.
    Nicht blockierend, ohne eigenen Faden; die Zahl der Schritte richtet sich nach der vergangenen Zeit, nicht nach der
    Bildrate. Am Listenende bleibt die Wahl stehen (kein Umbruch beim Schnellrollen)."""
    r = getattr(app, "rollen", None)
    if r is None:
        return 0
    if app.liste is not r["liste"] or not app.gedrueckt.get(r["taste"]) or app.halt or app.hilfe:
        app.rollen = None
        return 0
    jetzt = time.monotonic() if jetzt is None else jetzt
    app.eingabe_zeit = jetzt                                   # volle Bildrate, solange gerollt wird
    vorher, r["zeit"] = r["zeit"], jetzt
    tempo = roll_tempo(jetzt - r["seit"])
    if tempo <= 0:
        return 0
    ab = max(vorher, r["seit"] + ROLL_STUFEN[0][0])
    r["rest"] += tempo * max(0.0, jetzt - ab)
    n = int(r["rest"])
    r["rest"] -= n
    d = -1 if r["taste"] == "UP" else 1
    gemacht = 0
    for _ in range(min(n, ROLL_HOECHSTENS)):
        if not _roll_schritt(app.liste, d):
            r["rest"] = 0.0                                    # am Rand: stehenbleiben
            break
        gemacht += 1
    return gemacht


def _roll_schritt(liste, d):
    """Ein Eintrag weiter, ohne über den Rand zu springen. False = am Ende angekommen."""
    if hasattr(liste, "rollen"):
        return liste.rollen(d)
    vor = getattr(liste, "wahl", None)
    liste.nav("hoch" if d < 0 else "runter")
    return getattr(liste, "wahl", None) != vor


def _listen_zeile(liste):
    """die gewählte Zeile einer Liste (oder None)"""
    try:
        return liste.zeilen[liste.wahl] if isinstance(liste.zeilen[liste.wahl], dict) else None
    except (AttributeError, IndexError, TypeError):
        return None


def taste(app, name, an):
    app.gedrueckt[name] = an
    jetzt = time.monotonic()
    # ADMIN + REC (seit 1.25, globale Regel): Aufnahme nur, wenn ADMIN (Taste oben links, Funktion MENU) und REC zusammen
    # 5 s gehalten werden. REC zuerst, dann ADMIN dazu:
    if name == "MENU" and an and app.halt == "REC" and getattr(app, "rec_halt", None) is None \
            and not getattr(app, "ruhe_an", False):
        app.halt_benutzt = True
        rec_halten_start(app, "REC", "rec", jetzt)
        app.rec_halt["partner"] = "MENU"
        return
    _rec_halten_eingabe(app, name, an)
    r = getattr(app, "rollen", None)                           # Schnellrollen: Loslassen oder jede andere Taste hält sofort an
    if r is not None and (name != r["taste"] or not an):
        app.rollen = None
    if an:                                                     # für die Erklär-Blase des Wegweisers (Taste 1 s gehalten)
        if not hasattr(app, "gedrueckt_seit"):
            app.gedrueckt_seit = {}
        app.gedrueckt_seit[name] = jetzt
    if not an and _f_los(app, name):                           # Loslassen geht immer vor: auch im Menü, in der Hilfe, in jeder Ebene
        return
    if an and name == "BACK" and app.update_bild() is not None:  # Update-Bild ausblenden (das Update läuft weiter)
        app.update_bild_aus = True
        return
    if name == "BACK_LANG":
        if an and app.dauertest_laeuft():                     # BACK lange halten beendet den Dauertest (wie in den anderen Programmen)
            return app.dauertest_beenden()
        return app.menue() if an else None
    if menue_gehoert(app, name):                               # Menü/Liste/Hilfe offen: Pfeile, SEL, BACK, MENU, Menü-Regler
        return _menue_taste(app, name, an, jetzt)
    nav = {"UP": "hoch", "DOWN": "runter", "LEFT": "links", "RIGHT": "rechts", "SEL": "ok", "BACK": "zurueck"}.get(name)
    # alles andere wirkt wie auf der zuletzt benutzten Seite – auch, während ein Menü offen ist (ab 1.20)
    # ---- Drehregler drücken: wirkt beim Loslassen – wurde dazwischen gedreht, hat das die Belegung weitergeschaltet ----
    if name.startswith("DREH") and name[4:].isdigit() and 1 <= int(name[4:]) <= 4 and not app.halt:
        i = int(name[4:]) - 1
        if an:
            app.dreh_gedreht[i] = False
        elif not app.dreh_gedreht[i]:
            r = app.regler()[i]
            if r[4]:
                r[4]()
        return
    # ---- Ebenen-Tasten: antippen oder halten ----
    if name in EBENEN:
        if an:
            if app.halt and app.halt != name:                  # zweite Ebenen-Taste, während eine gehalten wird: gehört zur Ebene
                if _in_ebene(app, app.halt, name, True):
                    app.halt_benutzt = True
                return
            app.halt, app.halt_seit, app.halt_benutzt = name, jetzt, False
            if name == "REC" and not getattr(app, "ruhe_an", False) and app.gedrueckt.get("MENU"):
                app.liste = None                               # ADMIN zuerst: das war kein Menü-Wunsch
                rec_halten_start(app, "REC", "rec", jetzt)     # ADMIN + REC 5 s am Stück halten = Aufnahme an/aus
                app.rec_halt["partner"] = "MENU"
        elif app.halt == name:
            kurz = jetzt - app.halt_seit < TIPP_SEK
            benutzt = app.halt_benutzt
            if name == "REC" and not benutzt and jetzt - app.halt_seit > 1.5:   # REC allein lange gehalten: wie es geht
                app.melde("● Aufnahme: ADMIN + REC zusammen 5 s halten", 3)
            app.halt = None
            for f_ in [f_ for f_, k_ in list(app.f_haelt.items()) if k_ in app.alt_fx]:   # was die Ebene festgehalten hat, loslassen
                _f_los(app, f_)
            app.alt_fx.clear()
            if kurz and not benutzt and not (menue_offen(app) and name in FENSTER_TASTEN):   # im Menü wechselt Antippen kein Fenster
                _antippen(app, name)
        return
    if app.halt:
        if _in_ebene(app, app.halt, name, an):
            app.halt_benutzt = True
            return
        if an and name not in ("F1", "F2", "F3", "F4"):
            app.halt_benutzt = True                             # Taste ohne Bedeutung in dieser Ebene: nichts tun, aber auch kein Tipp
            return
    # ---- MIXER-Fenster, Seiten 2 und 3: Bühnen-Check und MIDI-Weg ----
    if app.ansicht == "mischer" and getattr(app, "mixseite", 0) and zg.da and _seite_taste(app, name, an):
        return
    # ---- Grundbelegung: F1–F4 halten = Effekt, solange gedrückt (im Spielen-Fenster ein eigener Satz; alles frei belegbar) ----
    if name in ("F1", "F2", "F3", "F4"):
        if an:
            key = app.f_belegung(("Muster:" if app.ansicht == "muster" else "") + name)
            if key:
                _f_druck(app, name, key)
        return
    if not an:
        return
    if name == "PLAY":
        app.play()
    elif name == "STOP":
        app.panik()
    elif name == "MENU":
        app.menue()
    elif name.startswith("DREH") and name[4:].isdigit() and 1 <= int(name[4:]) <= 4:
        r = app.regler()[int(name[4]) - 1]
        if r[4]:
            r[4]()
    elif nav:
        app.navigieren(nav)


def _menue_taste(app, name, an, jetzt):
    """Eine Taste, die dem offenen Menü gehört (menue_gehoert): blättern, auswählen, zurück, schließen."""
    if name.startswith("DREH") and name[4:].isdigit() and 1 <= int(name[4:]) <= 4:
        app.dreh_gedreht[int(name[4:]) - 1] = True             # gehörte dem Menü: Loslassen (auch nach dem Schließen) löst auf der Seite nichts aus
    if app.hilfe:
        if an:
            app.hilfe = False
        return
    if not an:
        return
    nav = {"UP": "hoch", "DOWN": "runter", "LEFT": "links", "RIGHT": "rechts", "SEL": "ok", "BACK": "zurueck"}.get(name)
    if nav == "ok" or (name.startswith("DREH") and not getattr(app.liste, "druck", None)):
        z_ = _listen_zeile(app.liste)
        if z_ is not None and z_.get("halten"):                 # Aufnahme im Menü: SEL (oder Regler drücken) 5 s halten
            rec_halten_start(app, name, z_["halten"], jetzt, nachher=z_.get("nachher"), liste=app.liste)
            return
    if nav:
        app.liste.nav(nav)
        if name in ("UP", "DOWN") and app.liste is not None:   # gedrückt halten = immer schneller rollen (rollen_takt)
            app.rollen = {"taste": name, "seit": jetzt, "zeit": jetzt, "rest": 0.0, "liste": app.liste}
    elif name == "MENU":
        if getattr(app.liste, "karten_art", None) == "kacheln":   # Kachelseite: MENU zeigt alles in einer Liste (ab 1.74)
            app.menue_alles()
        else:
            app.liste = None
    elif name.startswith("DREH"):
        druck = getattr(app.liste, "druck", None)              # eigene Belegung je Regler (z. B. Passwort-Tastatur)
        if druck and name[4:].isdigit():
            druck(int(name[4:]) - 1)
        else:
            app.liste.nav("ok")


def _seite_taste(app, name, an):
    """→ True, wenn die Taste auf der Seite Bühnen-Check / MIDI-Weg etwas tut (dann nichts sonst)"""
    gm = app.gm
    if app.mixseite == 1:
        c = gm.check
        if name in ("F1", "F2"):
            if an and c is not None:
                if not c.antwort(name == "F1"):
                    app.melde("F1/F2 zählen, solange die Testnote auf Antwort wartet · PLAY = nochmal prüfen", 2.5)
            return True
        if not an:
            return False
        if name == "PLAY":
            if gm.check_starten():
                app.melde("Bühnen-Check läuft – schlag die Handpan an, hör auf den Streichfett", 3)
            return True
        if name == "SEL":
            if c is not None and any(p_["id"] == "takt" and p_["stufe"] == "rot" for p_ in c.punkte()):
                gm.takt_app_fuehrt()
            return True
        if name == "BACK":
            app.mixseite = 0
            return True
        return name in ("UP", "DOWN", "LEFT", "RIGHT")
    if app.mixseite == 2:
        if not an:
            return False
        g = app.midiweg_geraete()
        if name in ("UP", "DOWN"):
            if g:
                app.midiweg_wahl = (app.midiweg_wahl + (1 if name == "DOWN" else -1)) % len(g)
            return True
        if name in ("LEFT", "RIGHT"):
            ger = app.midiweg_geraet()
            if ger:
                gm.weiter(ger["schluessel"], 1 if name == "RIGHT" else -1, ger["name"] + ": Kanal")
            return True
        if name == "SEL":
            zl = app.midiweg_zeile("weg:", ":an")
            if zl:
                gm.weiter(zl["schluessel"], 1, zl["text"])
            return True
        if name == "BACK":
            app.mixseite = 0
            return True
    return False


def dreh(app, nr, d):
    rec_halten_ab(app)                                          # REC + Regler: kein Aufnahme-Halten mehr
    if 0 <= nr < 4 and menue_gehoert(app, f"DREH{nr + 1}", drehen=True):   # Menü-Regler (meist nur Regler 1) blättert das Menü
        return app.liste.nav(("dreh", d, nr))
    if ebene(app) == "ALT" and 0 <= nr < 4:                     # ALT + Regler: überall dieselben vier Schnellregler
        app.halt_benutzt = True
        if nr == 1:                                             # ab 1.37: Regler 2 = Eingang (Handpan) – Swing steht im Menü
            eingang.dreh(app, d)
            return app.melde(f"Eingang (Handpan): {eingang.text(app)}", 1.2)
        key = ("bpm", "swing", "filter", "vol")[nr]
        app.glob_aendern(key, d * (2 if key in ("filter", "vol") else 1))
        return app.melde(f"{M.GLOBAL_REGLER[key][0]}: {app.glob_text(key)}", 1.2)
    if ebene(app) == "REC" and 0 <= nr < 4:                     # REC + Regler: Stimm-Effekte auf den Pads (welcher · wie stark · Pegel · Hall)
        app.halt_benutzt = True
        return app.stimm_fx_regler()[nr][3](d)
    if 0 <= nr < 4 and app.gedrueckt.get(f"DREH{nr + 1}"):       # gedrückt drehen = Belegung durchschalten
        app.dreh_gedreht[nr] = True
        return app.regler_weiter(nr, d)
    r = app.regler()
    if 0 <= nr < 4:
        r[nr][3](d)


def karte_sichtbar(app):
    return app.e.get("karte_immer") or (ebene(app) and time.monotonic() - app.halt_seit > KARTE_NACH)


def figuren_text(app, t):
    return generator.figuren_anzahl(t, app.ist_synth(t))
