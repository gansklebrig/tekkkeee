# -*- coding: utf-8 -*-
"""
Tekk-Maschine – Feinschliff (ab 1.39): das letzte bisschen, damit ein gewürfelter Track wie fertig produziert klingt.

Der Kern rechnet (engine.c): ein gemeinsamer Raum (Hochpass und Vorverzögerung vor dem Hall, Diffusion, Ducking durch die Kick),
Breite je Rolle (dekorrelierte Seite, mono-fest) und „Leben in den Drums“ (kein Schlag klingt wie der andere – fester Zufall je
Saat). Hier steht, was dazu gehört, aber nicht in den Kern (der bleibt frei von Stilen):

  • RAUM – je Stil: Vorverzögerung, Hochpass im Rückweg, Ducking, Dämpfung, Hall auf den Hats, Breite je Rolle, Timing-Verzug.
    Begründet aus der Ästhetik des Stils (GENRES.md, je Stil der Absatz „Mischung · Raum · Breite · Timing“).
  • fertig() – der letzte Schritt des Würfels: Mischregeln, die aus dem Mess-Abgleich kommen (werkzeug/abgleich.py). Sie greifen
    an der Ursache an (Pegel, Länge, Filter je Spur), nicht am Summen-EQ:
      – eine Kick mit viel Tiefbass-Energie (lange 808, verzerrter Wumms) wird gekürzt und so gepegelt, dass sie nicht 90 % der
        Mischung ist (sonst zog das Mastering alles andere um 15 dB herunter: „nur Wumms, darüber dünn“)
      – ein Sample-Bass mit viel Energie ebenso
      – Pegel je Rolle und Stil: Melodie, Akkorde und Trommeln stehen im Verhältnis zur Kick dort, wo der Stil sie braucht
      – Platz im Spektrum: liegen Melodie und Fläche im selben Bereich, tritt die Fläche zurück und macht unten/oben Platz
      – Akzente auf durchlaufenden Hats (kein Maschinengewehr)

Alles hier ist rein rechnerisch (kein Gerät, kein Ton) und läuft unverändert in der Handy-Fassung.
"""
import math
import os

import klang

# ---------------------------------------------------------------------------------------------------------
# Der Raum je Stil
#   vor     Vorverzögerung in ms (der Anschlag bleibt vorn, der Raum kommt danach – größer = größerer Raum)
#   hp      Hochpass im Hall-Rückweg in Hz (kein Mulm; höher = trockener unten)
#   duck    wie weit der Hall-Rückweg der Kick ausweicht (0 … 1)
#   daempf  Dämpfung der Höhen im Hall (0 hell … 1 dunkel) – None: wie gewürfelt
#   hat     Hall-Anteil der Hats (sie standen bisher ganz trocken neben dem Raum der anderen)
#   breite  (Hats/Percussion, Fläche/Akkorde, Effekte) – dekorrelierte Seite, mono-fest; Kick, Bass nie, Snare und Melodie kaum
#   zeit    größter Timing-Verzug von Snare, Hats, Percussion in ms (Maschinen-Stile fast 0, die zurückgelehnten mehr)
# ---------------------------------------------------------------------------------------------------------
RAUM = {
    "Tekk":           dict(vor=10, hp=260, duck=0.50, daempf=0.45, hat=0.05, breite=(0.30, 0.40, 0.50), zeit=0.6),
    "Hardtekk":       dict(vor=8,  hp=300, duck=0.60, daempf=0.45, hat=0.04, breite=(0.25, 0.35, 0.50), zeit=0.3),
    "Techno":         dict(vor=16, hp=230, duck=0.50, daempf=0.50, hat=0.07, breite=(0.35, 0.45, 0.55), zeit=1.0),
    "Acid":           dict(vor=12, hp=250, duck=0.45, daempf=0.40, hat=0.06, breite=(0.30, 0.35, 0.50), zeit=1.0),
    "Psy-Bounce":     dict(vor=14, hp=300, duck=0.55, daempf=0.35, hat=0.05, breite=(0.35, 0.50, 0.60), zeit=0.3),
    "Ambient-Techno": dict(vor=32, hp=170, duck=0.25, daempf=0.50, hat=0.12, breite=(0.30, 0.30, 0.40), zeit=2.0),
    "Psytrance":      dict(vor=20, hp=320, duck=0.60, daempf=0.30, hat=0.05, breite=(0.35, 0.50, 0.60), zeit=0.0),
    "Dark Psy":       dict(vor=26, hp=300, duck=0.55, daempf=0.40, hat=0.06, breite=(0.35, 0.50, 0.60), zeit=0.0),
    "Hi-Tech":        dict(vor=8,  hp=360, duck=0.60, daempf=0.30, hat=0.04, breite=(0.30, 0.45, 0.60), zeit=0.0),
    "Psycore":        dict(vor=18, hp=330, duck=0.60, daempf=0.40, hat=0.04, breite=(0.30, 0.50, 0.60), zeit=0.0),
    "Downtempo":      dict(vor=22, hp=170, duck=0.25, daempf=0.55, hat=0.10, breite=(0.40, 0.55, 0.55), zeit=4.0),
    "Dub":            dict(vor=34, hp=200, duck=0.20, daempf=None, hat=0.08, breite=(0.30, 0.40, 0.50), zeit=5.0),
    # (ab 1.56) Dub-Techno: der Hall-Rückweg war mit 0,60 so gedämpft, dass die Fahne des Akkords nur noch Mulm war – der Stil lebt
    # vom gefilterten Akkord MIT Echo- und Hall-Fahne. 0,48 lässt der Fahne Obertöne, der Raum bleibt groß und weit.
    "Dub-Techno":     dict(vor=28, hp=180, duck=0.35, daempf=0.48, hat=0.10, breite=(0.35, 0.50, 0.55), zeit=2.0),
    "Synthwave":      dict(vor=24, hp=200, duck=0.30, daempf=0.40, hat=0.08, breite=(0.30, 0.30, 0.40), zeit=0.5),
    "Darkwave":       dict(vor=28, hp=200, duck=0.30, daempf=0.50, hat=0.08, breite=(0.30, 0.30, 0.40), zeit=0.5),
    "Hip-Hop":        dict(vor=10, hp=220, duck=0.30, daempf=0.55, hat=0.06, breite=(0.30, 0.40, 0.45), zeit=5.0),
    "Dubstep":        dict(vor=18, hp=250, duck=0.50, daempf=0.45, hat=0.06, breite=(0.35, 0.50, 0.60), zeit=1.0),
    "Glitch-Hop":     dict(vor=10, hp=280, duck=0.45, daempf=0.40, hat=0.05, breite=(0.35, 0.50, 0.60), zeit=2.0),
}
RAUM_SONST = dict(vor=12, hp=180, duck=0.30, daempf=None, hat=0.05, breite=(0.30, 0.45, 0.50), zeit=1.0)


def raum_fuer(stil, projekt=None):
    """Der Raum eines Stils (für mastering.werte). Hip-Hop: Trap sitzt genau im Raster, Boom Bap und Lo-Fi lehnen sich zurück."""
    r = dict(RAUM.get(stil) or RAUM_SONST)
    art = (projekt or {}).get("hiphop_art")
    if art == "Trap":
        r["zeit"] = 1.0
    return r


# ---------------------------------------------------------------------------------------------------------
# Mischregeln (aus dem Mess-Abgleich)
# ---------------------------------------------------------------------------------------------------------
def _kennung(sp):
    if sp["p"].get("typ", 0) >= 0.5:
        return ""
    if sp.get("eigen"):
        return sp["eigen"]
    try:
        return klang.NAMEN[int(sp["p"].get("sample", 0))]
    except (IndexError, ValueError, TypeError):
        return ""


def _db(x):
    return 20.0 * math.log10(max(1e-6, x))


def _mal(q, key, db, grenzen=(0.05, 1.3)):
    q[key] = round(max(grenzen[0], min(grenzen[1], float(q.get(key, 0.8)) * 10 ** (db / 20.0))), 3)


def stimmung_neu(projekt):
    """„Klänge stimmen“ umgeschaltet: die Stimmung der Sample-Spuren des laufenden Tracks neu setzen → [(Spur, Halbtöne)].
    Ganze Halbtöne bleiben (die Melodie muss in der Tonart liegen), nur die Cent-Korrektur kommt dazu oder geht; Kicks, Toms und
    Percussion werden gestimmt bzw. zurück auf ihre Aufnahme gesetzt."""
    raus = []
    grundton = int(projekt.get("grundton", 0)) % 12
    for t, sp in enumerate(projekt["spuren"]):
        q = sp["p"]
        k = _kennung(sp)
        if not k or not q.get("folgt"):
            continue
        m = klang.merkmal(k)
        if not m or m.get("ton") is None:
            continue
        bezug = int(q.get("keyref", grundton)) % 12
        alt = float(q.get("tune", 0))
        if t in (0, 1, 2, 3, 7) and int(q.get("folgt", 0)) == 2:        # Trommeln und Effekte: gestimmt oder wie aufgenommen
            if klang.STIMMEN:
                neu = klang.stimmung(k, bezug, (0, 7), weit=3.0, sicher=0.6) if t == 0 else klang.stimmung(k, bezug, (0,))
                neu = alt if neu is None else neu
            else:
                neu = 0.0
        else:                                                           # Melodie, Bass, Fläche: Halbtöne bleiben, Cent je nach Schalter
            ziel = round(m["ton"] + alt)                                # der Ton, auf dem die Spur jetzt (gerundet) liegt
            neu = (ziel - m["ton"]) if klang.STIMMEN else float(round(alt))
        if abs(neu - alt) > 0.004:
            q["tune"] = round(neu, 2)
            raus.append((t, q["tune"]))
    return raus


# ---------------------------------------------------------------------------------------------------------
# Pegel je Rolle
#   Gemessen wird der Pegel einer Spur, WENN sie spielt (Σx⁴/Σx², werkzeug/abgleich.py „p_…“), gegen die Kick.
#   ZIEL: Rolle → dB gegen die Kick (None = wie gewürfelt). Jede Spur bekommt je Stil und Rolle einen festen Ausgleich (Ziel minus
#   dem, was vor dem Feinschliff gemessen wurde) – getrennt für Synths (TRIMM) und Samples (TRIMM_S). Die Kick selbst wird auf den
#   Nenn-Pegel ihres Stils gebracht (aus samples/merkmale.json vorhergesagt: „ew“ + Pegel), damit dieser Bezug stimmt.
# ---------------------------------------------------------------------------------------------------------
ROLLEN = ("kick", "snare", "hat", "perc", "bass", "lead", "stab", "fx")
# Ziel je Stil: (Snare, Hat, Percussion/Offen, Bass, Melodie, Akkorde/Fläche, Effekte) in dB gegen die Kick. Begründung je Stil in
# GENRES.md („Mischung“); die Zahlen kommen aus dem Abgleich: die Stile, die schon stimmten (Psytrance, Hi-Tech, Techno, Tekk), blieben
# fast, wie sie waren – bei den anderen lag vor allem die Melodie 6–10 dB zu tief und die Hats 2–4 dB.
_Z = {
    "Tekk":           (-6.5, -13.0, -16.5, -3.0, -4.5, -8.5, -13.5),
    "Hardtekk":       (-5.0, -12.0, -16.5, -2.0, -4.5, -7.5, -12.5),
    "Techno":         (-6.5, -11.0, -14.0, -4.3, -3.0, -6.5, -16.5),     # (ab 1.41: Bass 1 dB zurück, Hats/Percussion 1 dB vor – weniger basslastig)
    "Acid":           (-7.5, -13.5, -18.0, -4.5, -4.0, -10.5, -16.0),
    "Psy-Bounce":     (-7.5, -13.5, -17.5, -3.2, -5.0, -10.0, -15.0),
    "Ambient-Techno": (-9.5, -15.5, -18.0, -7.0, -9.0, -11.0, -18.0),
    "Psytrance":      (-7.7, -10.5, -13.5, -2.4, -4.8, -7.5, -12.5),
    "Dark Psy":       (-8.5, -12.5, -12.0, -2.5, -3.7, -13.0, -13.5),
    "Hi-Tech":        (-6.0, -10.5, -12.0, -2.0, -3.9, -11.5, -11.5),
    "Psycore":        (-7.5, -12.5, -14.5, -3.0, -5.0, -10.5, -13.0),
    "Downtempo":      (-6.5, -14.0, -15.0, -3.5, -7.5, -13.0, -19.0),
    "Dub":            (None, None, None, -4.8, None, None, None),
    # (ab 1.41: Hats/Percussion 1–1,5 dB und der Akkord 1 dB vor – weniger dumpf; ab 1.57 die Hats noch 0,8 dB vor: das
    #  Luft-Band lag in mehreren Würfen genau an der unteren Kante des Korridors – der Stil darf dunkel sein, aber oben
    #  nicht zu sein. Saat 23: Luft -36,0 bei einem Korridor ab -36,0.)
    "Dub-Techno":     (-10.0, -12.2, -15.0, -4.0, -10.5, -7.5, -19.0),
    "Synthwave":      (-6.0, -11.5, -9.5, -2.5, -6.0, -9.5, -13.5),
    "Darkwave":       (-6.2, -12.5, -9.5, -2.6, -5.5, -10.5, -14.0),
    "Hip-Hop":        (-3.5, -14.0, -16.0, -2.7, -8.0, -11.5, -19.0),
    "Dubstep":        (-5.5, -15.0, -18.0, -4.0, -10.0, -13.0, -21.0),
    # (ab 1.94: die Melodie 2 dB vor. Glitch-Hops Bass steht sehr weit vorn – gemessen liegt sein Anteil an der Mischung bei
    #  −3,4 dB, so laut wie die Kick –, und darunter rutschte die Melodie in einzelnen Würfen unter den Korridor des Genres
    #  (werkzeug/abgleich.py, Saat 21: a_lead −22,3 bei −18,0 gefordert; Saat 33 lag schon vorher bei −18,1). Mit zwei dB mehr
    #  bleibt sie über dem Bass hörbar, ohne ihn zu verdrängen.)
    "Glitch-Hop":     (-5.5, -14.5, -15.5, -3.4, -6.5, -11.0, -19.0),
}
ZIEL = {stil: dict(zip(ROLLEN[1:], w)) for stil, w in _Z.items()}
# Synth-Spuren: wo sie vor dem Feinschliff im Mittel lagen (Bass, Melodie, Akkorde – gemessen, 12 Saaten je Stil) – der Ausgleich
# ist Ziel minus dieser Wert
_SYNTH_WAR = {
    "Tekk": (-3.4, -4.9, -8.5), "Hardtekk": (-2.0, -4.8, -6.6), "Techno": (-2.3, -4.5, -8.7), "Acid": (-5.3, -7.2, -10.7),
    "Psy-Bounce": (-4.6, -6.7, -10.0), "Ambient-Techno": (-7.8, None, -15.8), "Psytrance": (-2.4, -5.1, -7.5), "Dark Psy": (-2.5, -3.7, None),
    "Hi-Tech": (-2.0, -3.9, None), "Psycore": (-4.3, -7.2, None), "Downtempo": (-2.7, None, None), "Dub": (-1.6, None, None),
    "Dub-Techno": (-1.7, None, None), "Synthwave": (-2.5, -9.3, -9.5), "Darkwave": (-2.6, -6.8, -12.0), "Hip-Hop": (None, None, -10.5),
    "Dubstep": (-4.0, None, -15.1), "Glitch-Hop": (-3.3, None, -11.6),
}
TRIMM = {stil: {rolle: round(ZIEL[stil][rolle] - war, 1) for rolle, war in zip(("bass", "lead", "stab"), w) if war is not None and ZIEL[stil].get(rolle) is not None}
         for stil, w in _SYNTH_WAR.items()}
# Sample-Spuren: wo sie vor dem Feinschliff im Mittel lagen (Snare, Hat, Percussion, Bass, Melodie, Akkorde, Effekte – gemessen,
# 12 Saaten je Stil, Würfel-Art „Klassisch“). Ihr Pegel bleibt nach dem Gehör eingepegelt (klang.pegel: jeder Klang wirkt in seiner
# Rolle gleich laut) – dazu kommt je Stil und Rolle derselbe feste Ausgleich: Ziel minus dieser Wert.
_SAMPLE_WAR = {
    "Tekk": (-6.4, -14.0, -18.3, None, None, None, -13.5),
    "Hardtekk": (-4.4, -12.0, -17.8, None, None, None, -12.3),
    "Techno": (-6.8, -13.7, -16.0, None, None, None, -17.7),
    "Acid": (-8.2, -15.4, -22.6, None, None, None, -17.0),
    "Psy-Bounce": (-7.7, -15.6, -19.4, None, None, None, -15.2),
    "Ambient-Techno": (-11.1, -17.9, -21.1, None, -18.0, None, -21.2),
    "Psytrance": (-7.7, -9.9, -13.3, None, None, None, -12.2),
    "Dark Psy": (-8.6, -12.6, -11.2, None, None, -13.6, -13.3),
    "Hi-Tech": (-5.9, -10.1, -11.8, None, None, -11.3, -11.2),
    "Psycore": (-7.5, -12.9, -14.6, None, None, -10.7, -12.5),
    "Downtempo": (-6.5, -15.8, -16.0, -2.8, -14.3, -20.0, -28.3),
    "Dub": (-3.8, -14.4, -13.0, -6.5, -4.9, -8.2, -20.2),
    "Dub-Techno": (-10.9, -15.7, -16.3, -6.4, -16.4, -14.9, -20.8),
    "Synthwave": (-6.0, -11.2, -9.2, None, None, None, -13.4),
    "Darkwave": (-6.2, -13.0, -9.5, None, None, None, -14.2),
    "Hip-Hop": (-3.0, -15.2, -17.2, -2.7, -11.4, -20.6, -20.1),
    "Dubstep": (-7.2, -18.5, -19.6, None, -14.0, -17.9, -23.7),
    "Glitch-Hop": (-7.8, -17.3, -16.2, None, -13.6, None, -20.0),
}
# Instrumente als Melodie und Akkorde (ab 1.41). Die Würfel-Arten Instrumente, Orchester, Verträumt, Dunkel, Minimal und Wild waren
# bis 1.40 nie gemessen: dort spielt in Tekk, Techno, den Psy-Stilen und den Wellen eine Aufnahme, wo „Klassisch“ einen Synth hat –
# und sie bekam dessen Ausgleich. Gemessen (4 Saaten je Stil und Art, werkzeug/abgleich.py --art …) lag die Melodie so 5–11 dB
# und der Akkord/die Fläche 7–13 dB unter dem Ziel des Stils: der Hook war kaum zu hören, die Mischung bestand aus Kick und Bass
# (über die Hälfte der Würfe außerhalb der Korridore, fast immer „Melodie zu leise“ und „zu basslastig“).
# Der Nachtrag je Stil holt die Aufnahme heran – bewusst nicht ganz auf das Synth-Ziel (ein echtes Instrument trägt breiter und
# länger als ein Synth-Lead: Melodie 2,5 dB, Akkorde/Flächen 4 dB darunter) und höchstens +7 bzw. +6 dB.
SAMPLE_NACH = {
    "lead": {"Ambient-Techno": 2.0, "Tekk": 6.5, "Hardtekk": 5.0, "Techno": 5.0, "Psy-Bounce": 4.0, "Psytrance": 4.5, "Dark Psy": 5.0, "Psycore": 2.0},
    "stab": {"Tekk": 6.0, "Hardtekk": 6.0, "Techno": 5.0, "Acid": 3.5, "Psy-Bounce": 3.0, "Psytrance": 3.5, "Ambient-Techno": 6.0,
             "Synthwave": 3.5, "Darkwave": 2.0, "Glitch-Hop": 2.5},
}
TRIMM_S = {}
for _stil, _w in _SAMPLE_WAR.items():
    TRIMM_S[_stil] = {}
    for _rolle, _war in zip(ROLLEN[1:], _w):
        _z = ZIEL[_stil].get(_rolle)
        if _z is None:
            continue
        _nach = SAMPLE_NACH.get(_rolle, {}).get(_stil, 0.0)
        if _war is not None:
            TRIMM_S[_stil][_rolle] = round(_z - _war + _nach, 1)
        elif _rolle in TRIMM[_stil]:                     # (in den 12 Saaten kam die Rolle nur als Synth vor: derselbe Ausgleich + Nachtrag)
            TRIMM_S[_stil][_rolle] = round(TRIMM[_stil][_rolle] + _nach, 1)
        elif _nach:
            TRIMM_S[_stil][_rolle] = _nach
VMAX = 1.3                                              # höchster Spur-Pegel nach dem Abgleich (der Regler geht bis 1,5)
KICK_ET = {"dub": -12.5, "ruhig": -12.5, "hiphop": -12.5}   # so viel Tiefbass-Energie darf eine gepegelte Kick mitbringen (dB, siehe „et“)
KICK_ET_SONST = -15.0
# Nenn-Pegel der Kick je Stil (dBFS, wenn sie klingt – Median über 40 Würfe vor dem Feinschliff). Die Kicks eines Stils lagen bis zu
# 7 dB auseinander (eine reine Sub-Kick wurde nach dem Gehör hochgepegelt und war dann 6 dB heißer als eine knackige) – gegen die
# Synth-Spuren, deren Pegel feststeht, war die Kick mal Riese, mal Zwerg. Jetzt liegt jede höchstens 1,5 dB neben dem Nenn-Pegel.
KICK_NENN = {"Tekk": -6.3, "Hardtekk": -10.7, "Techno": -6.4, "Acid": -4.7, "Psy-Bounce": -6.6, "Ambient-Techno": -4.2, "Psytrance": -9.0,
             "Dark Psy": -10.1, "Hi-Tech": -10.6, "Psycore": -11.4, "Downtempo": -2.8, "Dub": -3.2, "Dub-Techno": -4.4, "Synthwave": -8.1,
             "Darkwave": -8.0, "Hip-Hop": -3.2, "Dubstep": -3.6, "Glitch-Hop": -2.3}
KICK_SPIEL = 1.5
KICK_SCHNITT = 3.0                                      # höchstens so viele dB leiser (das meiste macht der kürzere Ausklang)


def familie(stil):
    try:
        import generator
        return generator.bau_familie(stil)
    except Exception:
        return "tekk"


def pegel_vorhersage(p, t):
    """Pegel einer Sample-Spur bei vollem Anschlag, wenn sie klingt (dBFS, wie p_… im Abgleich) – None für Synths und unvermessene
    Klänge. Hängt nur am Klang und seinen Reglern, nicht am Muster: dieselben Klänge stehen in jeder Bauart gleich."""
    sp = p["spuren"][t]
    k = _kennung(sp)
    m = klang.merkmal(k) if k else None
    if not m or m.get("ew") is None:
        return None
    q = sp["p"]
    db = float(m["ew"])
    dr = float(q.get("drive", 0))
    if dr > 0.01:                                       # Zerre (vor dem Pegel): leise Klänge kommen hoch, laute werden gestaucht
        gn = 1.0 + 9.0 * dr
        x = 1.3 * 10 ** (db / 20.0) * gn
        x = 1.0 if x > 3 else x * (27 + x * x) / (27 + 9 * x * x)
        db = _db(x / math.sqrt(gn) / 1.3)
    return db + _db(float(q.get("vol", 0.8)))


def _gemerkt(sp, t):
    """Die Einstellungen, mit denen der Nutzer diesen Klang als „gut“ gemerkt hat (geschmack.py) – oder None.
    Sein Pegel ist dort als Abweichung vom gewürfelten Pegel gemerkt („vol_f“): die Mischregeln rechnen mit dem gewürfelten Pegel
    und legen die Abweichung danach wieder darauf – halb so laut bleibt halb so laut. Ausklang, Zerre und Filter, die er gemerkt
    hat, fasst keine Regel an."""
    try:
        import geschmack
        k = _kennung(sp)
        return geschmack.einstellung(k, t) if k else None
    except Exception:
        return None


def _kick_nenn(p, stil):
    """Die Kick auf den Nenn-Pegel ihres Stils (± KICK_SPIEL) – danach ist sie der Bezug für alle anderen Spuren."""
    nenn, ist = KICK_NENN.get(stil), pegel_vorhersage(p, 0)
    if nenn is None or ist is None:
        return ist
    d = max(nenn - KICK_SPIEL, min(nenn + KICK_SPIEL, ist)) - ist
    if abs(d) > 0.05:
        _mal(p["spuren"][0]["p"], "vol", d, (0.2, VMAX))
    return pegel_vorhersage(p, 0)


def _unten_frei(p, stil, fam):
    """Unten gehört der Platz Kick und Bass: Fläche, Akkorde und Effekte (Spur 6 und 7) bekommen einen Hochpass – ein Dröhnen, ein
    Grollen oder ein tiefer Chor legte sonst einen dritten Sub unter die Mischung (gemessen: bis zu einem Viertel der Sub-Energie)."""
    if stil == "Dub":
        return
    grenze = 110.0 if fam in ("psy", "core", "tekk", "techno") else 85.0
    for t in (6, 7):
        q = p["spuren"][t]["p"]
        if q.get("typ", 0) < 0.5 and float(q.get("tief", 0)) < grenze:
            q["tief"] = grenze


# ---------------------------------------------------------------------------------------------------------
# Die Textur-Schicht (ab 1.67, textur.py): Lautheit und Platz im Spektrum
# ---------------------------------------------------------------------------------------------------------
# Unten (Kick, Bass) und in den Präsenzen (Melodie) darf die Schicht nichts wegnehmen. Sie bekommt darum einen Hochpass
# wie Fläche und Effekte – nur höher, weil sie dauernd klingt und nicht nur auf Schlägen – und einen Pegel-Nachlass je
# Stil-Familie: wo der Korridor oben eng ist (Dub-Techno, Downtempo: das Luft-Band lag schon ohne sie an der Kante),
# bleibt weniger von ihr übrig. Angehoben wird sie nie – eine Hintergrund-Schicht wird nicht lauter gerechnet.
TEXTUR_HOCH = {"psy": 240.0, "core": 260.0, "tekk": 220.0, "techno": 200.0, "ruhig": 170.0, "dub": 170.0,
               "welle": 190.0, "hiphop": 200.0}
TEXTUR_NACH = {"psy": 1.0, "core": 1.0, "tekk": 0.85, "techno": 0.8, "ruhig": 0.75, "dub": 0.6, "welle": 0.75, "hiphop": 0.7}


def _textur(p, stil, fam):
    t = p.get("textur") if isinstance(p.get("textur"), dict) else None
    if not t:
        return
    t["tief"] = float(TEXTUR_HOCH.get(fam, 220.0))
    t["vol"] = round(float(t.get("vol", 0.0)) * float(TEXTUR_NACH.get(fam, 0.8)), 6)
    # Eine helle Melodie oder eine helle Fläche bekommt den Platz oben: dann wandert die Schicht eine Lage tiefer.
    hell = max(float(p["spuren"][t_]["p"].get("cut", 0.5)) for t_ in (5, 6))
    if hell >= 0.62:
        t["lagen"] = [round(max(0.05, float(x) - 0.08), 3) for x in (t.get("lagen") or [0.3, 0.5, 0.7])]


def _kick_mass(p, stil, fam):
    """Die Kick: nicht länger als ihr Platz im Takt, und nicht mehr Tiefbass-Energie, als die Mischung trägt."""
    sp = p["spuren"][0]
    q = sp["p"]
    k = _kennung(sp)
    m = klang.merkmal(k) if k else None
    if not m or m.get("et") is None:
        return
    bpm = float(p["g"].get("bpm", 140))
    schlag = 60.0 / max(40.0, bpm)
    trap = p.get("hiphop_art") == "Trap"
    lang = float(m.get("lang", 0.3))
    kuerzer = 0.0
    fest = _gemerkt(sp, 0) is not None                 # (gemerkter Klang: Ausklang und Zerre bleiben, wie der Nutzer sie wollte)
    ruhig = fam == "ruhig"                             # (Downtempo, Ambient-, Dub-Techno: die lange, satte Kick gehört zum Klang – nur was weit übersteht)
    if not trap and fam not in ("hiphop", "dub") and lang > (1.3 if ruhig else 0.85) * schlag and (fest or float(q.get("decay", 1.0)) >= 0.99):
        # die Kick klingt länger als ein Schlag: ihr Ausklang läge unter dem nächsten Schlag (Dauer-Sub). Ausklang so, dass sie
        # nach einem Schlag gut 20 dB leiser ist (in den ruhigen Stilen gut 14 dB)
        tau = (0.6 if ruhig else 0.42) * schlag
        if not fest:
            q["decay"] = round(max(0.15, min(0.95, math.sqrt(max(0.0, tau - 0.012) / 1.2))), 2)
        kuerzer = min(6.0, 10.0 * math.log10(max(1.0, lang / (1.6 * tau))))       # so viel Energie nimmt das etwa weg
    tief_fam = fam in ("dub", "ruhig", "hiphop")
    if not fest and not tief_fam and float(m.get("hell", 999)) < 58.0 and float(q.get("drive", 0)) < 0.2:
        # eine reine Sub-Kick (fast nur ein Sinus um 50 Hz): etwas Sättigung gibt ihr Obertöne – sie ist dann auch auf kleinen
        # Boxen da und schiebt nicht nur Luft. In Dub, Downtempo und Hip-Hop bleibt die tiefe Kick, wie sie ist.
        q["drive"] = 0.2
    ziel = KICK_ET.get(fam, KICK_ET_SONST) + (2.0 if trap else 0.0)
    ueber = float(m["et"]) - kuerzer + _db(float(q.get("vol", 1.0))) - ziel
    if ueber > 0.5:
        vorher = float(q.get("vol", 1.0))
        sub_kick = float(m.get("hell", 999)) < 58.0 and fam not in ("dub", "hiphop")      # fast nur Sinus: darf weiter zurück
        _mal(q, "vol", -min(KICK_SCHNITT + (2.0 if sub_kick else 0.0), ueber), (0.3, VMAX))
        p["schliff_kick"] = round(_db(float(q["vol"]) / vorher), 1)      # (so viel leiser steht die Kick wegen ihres Tiefbasses)
    # eine dünne Kick (kaum Tiefbass in der Aufnahme) bekommt die Sub-Schicht des Kerns – außer der Stil will sie flach
    if float(m["et"]) + _db(float(q.get("vol", 1.0))) < (-17.0 if tief_fam else -22.0) and not trap and stil not in ("Hi-Tech",):
        p["g"]["kicksub"] = round(max(float(p["g"].get("kicksub", 0)), 0.45 if fam in ("dub", "ruhig", "hiphop") else 0.35), 2)


def _bass_unten(p, stil, fam):
    """Ein Sample-Bass, der unten dünn ist (E-Bass, Kontrabass: die Energie liegt über 150 Hz), bekommt die Sub-Schicht."""
    sp = p["spuren"][4]
    q = sp["p"]
    k = _kennung(sp)
    m = klang.merkmal(k) if k else None
    if not m or m.get("et") is None or not q.get("grund"):
        return
    if float(m["et"]) - float(m["e"]) < -6.0:
        q["sub"] = round(max(float(q.get("sub", 0)), 0.45 if fam in ("dub", "ruhig", "hiphop") else 0.3), 2)


# Eine Aufnahme als Melodie oder Akkord steht bewusst etwas unter dem Ziel des Stils: ein echtes Instrument trägt breiter und
# länger als ein Synth-Lead (so schon seit 1.41, dort als Teil von SAMPLE_NACH).
AUFNAHME_UNTER = {"lead": -2.5, "stab": -4.0}
MELODIE_BODEN = -11.5                                   # so tief darf die Melodie höchstens unter der Kick stehen (ab 1.56)


NENN_SCHRITTE, NENN_VEL = 4, 100                        # ein Viertel bei vollem, nicht übertriebenem Anschlag


def _spur_pegel(p, t):
    """Wo eine Sample-Spur nach dem Feinschliff liegen wird (dBFS, wie p_… misst): gemessene Klang-Energie über ihre Tondauer,
    ihr Regler und ihre Anschlagstärke. None für Synths und unvermessene Klänge.

    Gerechnet wird mit einer NENN-Tondauer (ein Viertel beim Tempo des Stils) und einem Nenn-Anschlag, nicht mit den Tönen, die
    gerade dastehen: der Pegel einer Spur darf nur am Klang und an seinen Reglern hängen, nicht am Muster – sonst klänge
    dieselbe Saat in jeder Bauart anders (tests/kern_test.py hält das fest)."""
    sp = p["spuren"][t]
    if float(sp["p"].get("typ", 0)) >= 0.5 or klang is None:
        return None
    pg = klang_pegel_bei(klang.merkmal(_kennung(sp)) or {}, schritt_sek(p) * NENN_SCHRITTE)
    return None if pg is None else pg + _db(float(sp["p"].get("vol", 0.8))) + 40.0 * math.log10(NENN_VEL / 127.0)


# Wie weit eine Aufnahme über dem Ziel ihres Stils stehen darf, bevor sie zurücktritt (ab 1.82).
LEAD_UEBER_ZIEL = 3.0


def _pegel(p, stil):
    """Jede Spur auf ihren Platz gegen die Kick: ein fester Ausgleich je Stil und Rolle (TRIMM für Synths, TRIMM_S für Samples) auf den
    Pegel, den der Würfel nach dem Gehör gesetzt hat. Danach alle gemeinsam so, dass kein Pegel über VMAX liegt – es zählen nur die
    Verhältnisse, die Lautheit macht das Mastering."""
    aend = {}
    for t, rolle in enumerate(ROLLEN):
        if t == 0:
            continue
        sp = p["spuren"][t]
        q = sp["p"]
        synth = q.get("typ", 0) >= 0.5
        d = (TRIMM if synth else TRIMM_S).get(stil, {}).get(rolle)
        if rolle == "lead":
            # Nach der Spielweise der Lead-Art: Wer seltener spielt, steht lauter (siehe LEAD_KLASSE_NACH). Das gilt auch in
            # den Stilen ohne gemessenen Ausgleich für die Melodie (Downtempo, Dub, Dub-Techno): Dort ist der Nachtrag dann
            # die einzige Korrektur – ein Ruf mit Echo braucht sie dort genauso.
            nach_kl = lead_klasse_nach(p)
            if nach_kl:
                d = (0.0 if d is None else d) + nach_kl
        if d is None:
            continue
        oben = 8.0
        if synth:
            d += welle_nach(q)                             # je Schwingungsform (siehe WELLE_NACH)
        if rolle == "bass" and not synth:
            # ein Bass, der lange steht (808, Sub), trägt bei gleichem Pegel viel mehr Energie in die Mischung als ein gezupfter
            # (Kontrabass, E-Bass): der eine tritt zurück, der andere kommt vor. „e − ew“ ist die wirksame Dauer des Klangs.
            m = klang.merkmal(_kennung(sp)) or {}
            if m.get("e") is not None and m.get("ew") is not None:
                d += max(-6.0, min(2.5, -0.75 * (float(m["e"]) - float(m["ew"]) + 4.0)))
        if rolle in ("lead", "stab") and not synth:
            # (ab 1.55) Der feste Ausgleich je Stil rechnet mit einer DURCHSCHNITTLICHEN Aufnahme. Aufnahmen streuen aber stark:
            # ein Balafon, eine Kalimba oder eine Querflöte tragen viel weniger Energie in die Mischung als eine Fläche, und sie
            # schwingen zum Teil langsam ein. Gemessen stand die Melodie in 23 von 504 Tracks mehr als 1,5 dB und bis zu 9,7 dB
            # zu leise – fast immer ein kurzer, leiser Klang (ton Balafon, ton Kalimba, saite Nylon, blas Querflöte).
            # Darum zusätzlich der Weg über die gemessene Lautheit DIESES Klangs: wo er sagt, die Spur liege unter dem Ziel des
            # Stils, wird sie dorthin gehoben. Leiser wird dadurch nie etwas – was heute stimmt, bleibt, wie es ist.
            ist, kick_p = _spur_pegel(p, t), _spur_pegel(p, 0)
            z_ = ZIEL.get(stil, {}).get(rolle)
            if ist is not None and kick_p is not None and z_ is not None:
                # Boden (ab 1.56): mehr als MELODIE_BODEN dB unter der Kick ist eine Melodie keine Melodie mehr. In Dub-Techno
                # liegt das Ziel des Stils bei −10,5 dB; mit dem Abschlag für Aufnahmen käme die Melodie auf −13 (gemessen:
                # Saat 26 und 27 genau dort) und ist kaum noch zu hören.
                soll = kick_p + z_ + AUFNAHME_UNTER.get(rolle, 0.0)
                if rolle == "lead":
                    soll = max(soll, kick_p + MELODIE_BODEN)
                d = max(d, min(12.0, soll - ist))
                oben = 12.0
                # … und ab 1.82 ein **Deckel**: Der feste Ausgleich je Stil (TRIMM_S) rechnet mit einer durchschnittlichen
                # Aufnahme und hebt in Ambient-Techno um 11 dB. Trägt der Klang mehr als der Durchschnitt, landet die Melodie
                # damit weit über dem Ziel des Stils. Gemessen an Ambient-Techno Saat 27: Das Vibraphon stand am Ende 6,6 dB
                # über dem Ziel (−14,7 statt −21,3 dB) und trug allein 9,5 dB des Präsenzbands; der Wurf lag mit praesenz
                # −15,0 dB außerhalb seines Korridors (−27,75 … −16,25) – der Mess-Abgleich war deswegen rot, und nichts kam
                # mehr auf „stabil“. Drei dB Spielraum bleiben: Eine Melodie darf vorn stehen, sie soll nur nicht über dem
                # Genre liegen. Gehoben wird weiter so weit wie nötig – der Deckel wirkt nur nach oben.
                d = min(d, soll - ist + LEAD_UEBER_ZIEL)
        if rolle == "fx" and sp.get("name") != "Schicht":
            d = min(d, 0.0)                             # Effekte werden nie hochgezogen (Rauschen bleibt Hintergrund) – nur die zweite Flächen-Schicht
        if sp.get("name") in (p.get("ausreisser") or ()):
            d = min(d, 0.0)                             # (ein verspielter Ausreißer bleibt, was er ist – nur nicht lauter)
        elif rolle == "lead" and synth:
            d += lead_ausgleich(q) + lead_dichte_ausgleich(p)
        if stil == "Dub" and t == 3 and sp.get("name") == "Bubble":
            continue
        aend[t] = max(-9.0, min(oben, d))
    if not aend:
        return
    # gemeinsam verschieben: was über VMAX käme, holt alle anderen (auch die Kick) entsprechend herunter
    hoch = max((_db(float(p["spuren"][t]["p"].get("vol", 0.8))) + d for t, d in aend.items()), default=-99.0)
    runter = max(0.0, hoch - _db(VMAX))
    for t in range(8):
        d = aend.get(t, 0.0) - runter
        if abs(d) > 0.05:
            _mal(p["spuren"][t]["p"], "vol", d, (0.03, VMAX))


LEAD_DICHTE_REF = 6.0                                   # Anschläge je Takt, auf die der feste Ausgleich je Stil gerechnet ist
LEAD_DICHTE_MAX = 1.5                                   # so viel darf eine sparsame Melodie höchstens dazubekommen (dB)


def lead_dichte_ausgleich(p):
    """(ab 1.60) Ein Haken mit Pausen trägt bei gleichem Pegel weniger Energie in die Mischung als einer, der durchläuft. Seit
    1.59 würfelt der Track-Charakter sparsame Melodien mit Absicht – gemessen stand der Energie-Anteil der Melodie („a_lead“,
    werkzeug/abgleich.py) dann bis zu 1,6 dB unter dem Korridor des Stils, obwohl ihr Pegel gegen die Kick stimmte. Das ist
    dasselbe Argument, das seit 1.56 für Aufnahmen gilt (GENRES.md: „der Energie-Anteil der Melodie ist für eine Aufnahme kein
    brauchbares Maß – er hängt auch daran, wie dicht und wie lang sie spielt“). Der Ausgleich hebt nur an, nie ab, und
    höchstens um LEAD_DICHTE_MAX dB."""
    try:
        mu = p["muster"][2]
        ln = (mu.get("tlen") or [0] * 8)[5] or mu["len"]
        n = sum(1 for s_ in mu["spuren"][5][:ln] if s_)
        je_takt = n / max(1.0, ln / 16.0)
    except (KeyError, IndexError, TypeError, ZeroDivisionError):
        return 0.0
    if je_takt >= LEAD_DICHTE_REF:
        return 0.0
    return round(min(LEAD_DICHTE_MAX, LEAD_DICHTE_MAX * (LEAD_DICHTE_REF - je_takt) / LEAD_DICHTE_REF), 2)


def lead_ausgleich(q):
    """(ab 1.46) Die Synth-Melodien sind dunkler eingestellt (Filter tiefer, Dreieck statt Säge) – bei gleichem Regler tragen sie
    weniger in die Mischung: gemessen stand die Melodie bis zu 4 dB tiefer (Psytrance, Saat 21: Filter 0,54 → 0,40). Der Pegel
    gleicht das aus, nicht die Helligkeit: je dunkler das Filter unter 0,46 steht, desto mehr (bis 2 dB), das Dreieck 0,8 dB dazu."""
    try:
        cut, welle = float(q.get("cut", 0.5)), int(float(q.get("wave", 0)))
    except (TypeError, ValueError):
        return 0.0
    return round(min(2.0, max(0.0, (0.46 - cut) * 20.0)) + (0.8 if welle == 3 else 0.0), 2)


def _platz(p, stil, fam):
    """Platz im Spektrum: liegt die Fläche (Spur 6, Sample) im selben Bereich wie die Melodie, wird sie etwas dunkler – die Melodie
    steht davor statt darin. Wellen-Stile behalten ihre hellen Flächen (sie sind der Klang des Stils)."""
    if fam == "welle" or stil == "Dub":
        return
    sp5, sp6 = p["spuren"][5], p["spuren"][6]
    k6 = _kennung(sp6)
    m6 = klang.merkmal(k6) if k6 else None
    if not m6 or m6.get("lang", 0) < 0.8:               # nur liegende Flächen, keine kurzen Akkorde
        return
    spielt5 = any(s for mu in p["muster"][:13] for s in mu["spuren"][5][:mu["len"]])
    if not spielt5:
        return
    hell6 = float(m6.get("hell", 0)) * 2 ** (float(sp6["p"].get("tune", 0)) / 12.0)
    if hell6 > 1100.0 and _gemerkt(sp6, 6) is None:
        q = sp6["p"]
        q["cut"] = round(min(float(q.get("cut", 1.0)), 0.84 if hell6 < 2500 else 0.8), 2)
    k5 = _kennung(sp5)
    m5 = klang.merkmal(k5) if k5 else None
    if m5 and m5.get("hell") and hell6 > 0:
        hell5 = float(m5["hell"]) * 2 ** (float(sp5["p"].get("tune", 0)) / 12.0)
        if 0.6 < hell5 / hell6 < 1.6:                   # gleicher Bereich: die Fläche tritt zwei dB zurück
            _mal(sp6["p"], "vol", -2.0)


# Das Mulm-Band (200–400 Hz) ist eng: Dort stehen die Obertöne von Kick und Bass. Eine Synth-Melodie, deren Grundton **in**
# diesem Band liegt (Mitte unter Gis4), trägt dort so viel Energie, dass der ganze Wurf mulmt – gemessen an Psy-Bounce Saat 27
# trug die Lead-Spur allein 9,2 dB des Bandes, und der Mess-Abgleich war rot (mulm −4,4 dB, erlaubt bis −5,5). Eine Oktave höher
# wäre der sauberste Weg, aber dort ist nicht immer Platz (melodie._lage_deckeln hebt nur, solange die Linie oben Luft hat).
# Bleibt sie unten, tritt sie drei dB zurück: Gemessen bringt das denselben Wurf auf mulm −5,8 dB, und ihr Abstand zur Kick
# (a_lead −6,1 dB) bleibt weit über der Grenze des Stils (−12,5).
LEAD_MULM_DB = -3.0


def _lead_im_mulm(p, stil):
    sp5 = p["spuren"][5]
    q5 = sp5["p"]
    if float(q5.get("typ", 0)) < 0.5 or _gemerkt(sp5, 5) is not None:
        return                                          # (nur Synth-Leads; einen gemerkten Klang des Nutzers nie nachpegeln)
    toene = sorted(int(s[1]) for mu in p["muster"][:13] for s in mu["spuren"][5][:mu["len"]] if s)
    if len(toene) < 3:
        return
    mitte = toene[len(toene) // 2] + 36 + int(p.get("grundton", 0)) % 12 + 12 * int(float(q5.get("okt", 1))) + float(q5.get("tune", 0))
    if not (55 <= mitte < 68):                          # Grundton außerhalb des Mulm-Bands (etwa 200 … 400 Hz)
        return
    # Nicht jede tief liegende Melodie mulmt. Gemessen an zwei Würfen mit fast derselben Lage:
    #   Psy-Bounce 27 – Pulswelle, verstimmt (wave 1, fat 0,5), wenig Resonanz (0,28) → mulm −4,4 dB, der Wurf fällt durch
    #   Acid 21       – Säge mit viel Resonanz (0,72), Filter weit unten (cut 0,33)   → mulm −12,0 dB, völlig sauber
    # Der Unterschied ist die Resonanz: Sie hebt den Filterpunkt heraus, und der liegt über dem Grundton. Eine verstimmte
    # Pulswelle dagegen trägt ihre Energie im Grundton – also genau im Band. Darum greift die Regel nur dort.
    if int(float(q5.get("wave", 0))) >= 1 and float(q5.get("fat", 0)) > 0.0 and float(q5.get("res", 0)) < 0.45:
        _mal(q5, "vol", LEAD_MULM_DB)


def _raum(p, stil, fam):
    """Alle im selben Raum: die Hats bekommen ihren kleinen Anteil (sie standen ganz trocken daneben), der Hall die Farbe des Stils;
    Snare und Melodie stehen mittig (die Breite kommt von Hats, Flächen, Effekten und dem Raum)."""
    r = RAUM.get(stil) or RAUM_SONST
    sp = p["spuren"]
    if stil != "Dub":
        q = sp[2]["p"]
        if q.get("typ", 0) < 0.5:
            q["rev"] = round(max(float(q.get("rev", 0)), r["hat"]), 2)
        if r.get("daempf") is not None and abs(float(p["g"].get("rev_damp", 0.4)) - 0.4) < 0.001:
            p["g"]["rev_damp"] = r["daempf"]            # (nur wo der Stil nichts Eigenes gesetzt hat)
    sp[1]["p"]["pan"] = round(max(-0.06, min(0.06, float(sp[1]["p"].get("pan", 0)))), 2)
    sp[5]["p"]["pan"] = round(max(-0.1, min(0.1, float(sp[5]["p"].get("pan", 0)))), 2)


# Die zweite Stimme (ab 1.44, zweit.py): so viele dB liegt sie unter der Melodie, wenn beide spielen (gemessen wie p_lead:
# Pegel, wenn sie klingt). Liegende Töne (Bordun, Gegenstimme) tragen mehr Energie als kurze und stehen darum tiefer.
ZWEIT_UNTER = {"Antwort": 6.0, "Parallele": 6.5, "Gegenstimme": 6.0, "Schatten": 6.5, "Bordun": 7.0, "Umspielung": 6.0}
# Ausgleich aus dem Mess-Abgleich (werkzeug/abgleich.py --methode bogen --zweit immer, 5 Saaten je Stil): was der Klang selbst
# ausmacht – tiefere Lage, dunklerer Filter, andere Welle, leisere Anschläge, Einzelton statt Akkord. Je Art für
# (Synth mit dem Klang der Melodie, Sample mit dem Klang der Melodie, Synth mit dem Klang der Akkord-Spur).
# Aufnahmen lagen ohne Ausgleich rund 3,5 dB tiefer als Synths: ihr Pegel hängt am Quadrat der Anschlagstärke.
ZWEIT_AUSGLEICH = {"Antwort": (2.0, 4.6, 2.0), "Parallele": (0.8, 3.0, 0.8), "Gegenstimme": (1.0, 4.8, 1.5), "Schatten": (-0.5, 3.3, -0.5),
                   "Bordun": (0.0, 3.8, 2.1), "Umspielung": (1.5, 2.3, 1.8)}


# Spielt sie den Synth der Melodie mit der anderen Welle (Säge ⇄ Rechteck), trägt das Rechteck bei gleichem Pegel mehr:
# gemessen lag sie mit Rechteck im Mittel 1,5 dB zu hoch, mit Säge 1,3 dB zu tief
ZWEIT_WELLE = {1: -1.5, 0: 1.3}


EA_KURZ, EA_LANG = 0.3, 1.5                             # bis 0,3 s hört man nur den Einschwingvorgang („ea“), ab 1,5 s den ganzen Klang („ew“)


def klang_pegel_bei(m, dauer):
    """Pegel eines Klangs in dBFS (wie p_… im Abgleich misst), wenn davon ein Ton von „dauer“ Sekunden gespielt wird.

    Ein gestrichenes Cello schwingt langsam ein: über die ersten 0,3 s liegt es 8 dB unter dem Wert des ganzen Klangs, Geigen
    sogar 16 dB – ein E-Piano dagegen 2 dB darüber. Wer kurze Töne nach „ew“ pegelt, liegt darum um bis zu 20 dB daneben."""
    if not m or m.get("ew") is None:
        return None
    ew = float(m["ew"])
    ea = float(m["ea"]) if m.get("ea") is not None else ew          # (Pack-Klänge ohne „ea“: wie bisher)
    if dauer and dauer >= EA_LANG:
        return ew
    k = math.log(max(0.03, dauer or 0.03) / EA_KURZ) / math.log(EA_LANG / EA_KURZ)
    return ea + (ew - ea) * max(-1.5, k)               # unter 0,3 s mit derselben Steigung weiter (höchstens anderthalb Stufen)


def _spiel(vs, ds, schritt):
    """Aus Anschlagstärken und Längen (in Schritten) einer Linie: (wirksame Anschlagstärke, mittlere Tondauer in Sekunden).
    Beides energiegewichtet – so, wie Σx⁴/Σx² es gewichtet: die lauten, langen Töne zählen."""
    if not vs:
        return 100.0, 1.0
    g = [float(v) ** 6 for v in vs]
    summe = sum(g) or 1.0
    vel = (sum(float(v) ** 8 for v in vs) / summe) ** 0.5
    dauer = sum(w * max(1, int(d)) for w, d in zip(g, ds)) / summe * schritt
    return vel, dauer


def schritt_sek(p):
    """Wie lang ein Schritt (Sechzehntel) dauert"""
    try:
        return 60.0 / max(40.0, float(p["g"]["bpm"])) / 4.0
    except (KeyError, TypeError, ValueError):
        return 0.1


def _spur_spiel(p, t):
    """(wirksame Anschlagstärke, mittlere Tondauer in Sekunden) einer Spur"""
    schritte = [s for mu in p["muster"][:13] for s in mu["spuren"][t][:mu["len"]] if s]
    return _spiel([s[0] for s in schritte], [s[2] for s in schritte], schritt_sek(p))


def _lead_klang_pegel(p, stil):
    """Der Pegel des Melodie-KLANGS allein (dBFS, ohne ihren Fader und ohne ihre Anschlagstärke) – die Bezugsgröße für den
    eigenen Klang der zweiten Stimme. Spielt die Melodie eine vermessene Aufnahme, kommt er aus der gemessenen Klang-Energie
    über ihre Tondauer; ist sie ein Synth (Acid, Hi-Tech), bleibt nur das Ziel des Stils, aus dem der Fader herausgerechnet wird."""
    sp5 = p["spuren"][5]
    vol = float(sp5["p"].get("vol", 0.8))
    if float(sp5["p"].get("typ", 0)) < 0.5 and klang is not None:
        m = klang.merkmal(_kennung(sp5)) or {}
        pg = klang_pegel_bei(m, _spur_spiel(p, 5)[1])
        if pg is not None:
            return pg
    ziel = lead_pegel(p, stil, wie_zweit=True)
    if ziel is None or vol <= 0:
        return None
    return ziel - _db(vol) - 40.0 * math.log10(max(40.0, _spur_spiel(p, 5)[0]) / 127.0)


# Wie viel dB eine Lead-Art auf das Ziel des Stils bekommt – nach ihrer Spielweise (ohrwurm.KLASSE). Gemessen über 36 Würfe
# aus sechs Stilen lag der Anteil der Melodie an der Mischung je nach Art 14 dB auseinander: „luft" (Echo-Antwort: kurzer Ruf,
# dann Raum fürs Echo) bei −23,6 dB, „lang" (Tragend, Singend, Glocken) zwischen −20,5 und −15,6, „hook" (Hupe, Lead-Hook,
# Oktav-Hook) bei −9,6 bis −16,4. Das ist richtig gespielt, aber falsch gemischt: Wer seltener spielt, muss lauter stehen,
# sonst verschwindet die Melodie – mehrere Stile fielen damit unter den Korridor ihres Genres (werkzeug/abgleich.py, a_lead).
# Seit 1.94 würfelt jeder Stil mehr Lead-Arten, darum fällt das überhaupt auf.
LEAD_KLASSE_NACH = {"luft": 4.0, "lang": 2.0, "hook": 0.0, "dicht": -1.0}
# Ausgleich je Schwingungsform (ab 1.95). Gemessen über alle 36 Synth-Sorten (Welle × Klangfarbe × Biss, je 5 s Acid-Melodie
# allein durch den Kern, Effektivwert): Die Sorten liegen **3,4 dB** auseinander, und das liegt fast ganz an der Welle –
# Rechteck im Mittel −12,41 dB, Sinus −13,31, Dreieck −14,04, Säge −14,45. Die Normierung im Kern (`x *= nrm`) gleicht die
# Obertöne aus, nicht den Effektivwert. Damit war ein Wurf mit Säge-Lead leiser als derselbe Wurf mit Rechteck, ohne dass es
# jemand so gewollt hätte. Der Ausgleich hebt die leisen Wellen und nimmt dem Rechteck etwas – die Summe bleibt gleich.
# (Schalter für den Beleg: TM_WELLE_AUSGLEICH=0 mischt wieder wie bis 1.94.)
WELLE_NACH = ({0: 0.9, 1: -1.1, 2: -0.2, 3: 0.5} if os.environ.get("TM_WELLE_AUSGLEICH", "1") != "0" else {})


def welle_nach(q):
    """Ausgleich für die Schwingungsform dieser Synth-Spur in dB (0, wenn sie kein Synth ist)."""
    try:
        if float(q.get("typ", 0)) < 0.5:
            return 0.0
        return WELLE_NACH.get(int(float(q.get("wave", 0))), 0.0)
    except (TypeError, ValueError):
        return 0.0


def lead_klasse_nach(p):
    """Nachtrag auf das Lead-Ziel nach der Spielweise der Lead-Art (ab 1.94)."""
    try:
        import ohrwurm
        art = ((p.get("melodie") or {}).get("art")) or ""
        return LEAD_KLASSE_NACH.get(ohrwurm.KLASSE.get(art, "hook"), 0.0)
    except Exception:
        return 0.0


def lead_pegel(p, stil, wie_zweit=False):
    """Wo die Melodie nach dem Feinschliff liegt (dBFS, wie p_lead gemessen): aus der Kick und dem Ziel des Stils – so gilt
    dieselbe Rechnung für einen Synth-Lead wie für eine Aufnahme. Ohne Ziel: aus dem Klang selbst. None, wenn beides fehlt.

    wie_zweit=True (ab 1.54, für die zweite Stimme): spielt die Melodie eine vermessene Aufnahme, wird ihr Pegel mit GENAU
    derselben Rechnung vorhergesagt wie der der zweiten Stimme (Klang-Energie + Regler + Anschlag²). Beide Vorhersagen tragen
    dann denselben systematischen Fehler – Filter, Sidechain, Hochpass, Lage –, und der hebt sich im Abstand der beiden auf.
    Nur wenn die Melodie ein Synth ist (Acid, Hi-Tech), bleibt es beim Ziel des Stils."""
    if wie_zweit and klang is not None:
        sp5 = p["spuren"][5]
        if float(sp5["p"].get("typ", 0)) < 0.5:
            m = klang.merkmal(_kennung(sp5)) or {}
            vel, dauer = _spur_spiel(p, 5)
            pg = klang_pegel_bei(m, dauer)
            if pg is not None:
                return pg + _db(float(sp5["p"].get("vol", 0.8))) + 40.0 * math.log10(max(40.0, vel) / 127.0)
    z = (ZIEL.get(stil) or {}).get("lead")
    if z is not None:
        z += lead_klasse_nach(p)
    kick = pegel_vorhersage(p, 0)
    nach = LEAD_SYNTH_NACH if (wie_zweit and float(p["spuren"][5]["p"].get("typ", 0)) >= 0.5) else 0.0
    if z is not None and kick is not None:
        return kick + z + nach
    v = pegel_vorhersage(p, 5)
    return None if v is None else v + nach


# Eigener Klang der zweiten Stimme (ab 1.54): ihr Pegel wird aus der GEMESSENEN Lautheit beider Klänge gerechnet
# (klang.merkmal „ew“: Pegel bei vollem Anschlag, genau wie p_… im Abgleich misst) statt aus festen Werten je Art – darum streut
# er nicht mehr, wenn Aufnahmen gewürfelt werden. Dazu kommt, womit sie wirklich spielt: ihre Anschlagstärke (der Kern rechnet
# den Pegel eines Samples mit (vel/127)², siehe engine.c) und ihr Filter-Versatz. Übrig bleibt je Art ein kleiner Nachtrag für
# die Spielweise der Linie (liegende Töne tragen mehr Energie als kurze), gemessen mit werkzeug/abgleich.py --zweit immer.
ZWEIT_EIGEN = {"Antwort": 3.9, "Parallele": -0.2, "Gegenstimme": -0.9, "Schatten": 2.5, "Bordun": 1.4, "Umspielung": -0.2}
# Ist die Melodie ein Synth, gibt es für sie keine gemessene Klang-Energie: dann bleibt es beim Ziel des Stils (Kick + ZIEL).
# Gemessen liegt ein Synth-Lead im Mittel so viel über diesem Ziel (31 Würfe, beide Würfel-Arten).
LEAD_SYNTH_NACH = 3.5


def zweit_pegel(p, stil, art, quelle=5, welle=-1, eigen=None, vel=None, dauer=None):
    """Pegel-Faktor der zweiten Stimme auf den Pegel ihrer Quell-Spur: sie soll ZWEIT_UNTER dB unter der Melodie stehen.
    Leiht sie sich den Klang der Akkord-Spur, zählt deren Abstand zur Melodie im Stil mit (ZIEL).
    eigen: hat sie einen eigenen Klang (ab 1.54), wird der Faktor aus den gemessenen Lautheiten gerechnet.
    vel/dauer: Anschlagstärke und mittlere Tondauer ihrer Linie (sonst 80 und „kurz“)."""
    if eigen and klang is not None:
        # Mit eigenem Klang hängt sie am Fader der Melodie (engine.c: P_VOL = Melodie × gain). Darum zählt hier nur der
        # UNTERSCHIED der beiden Klänge – alles, was beide gleichermaßen trifft (Kick-Maß, Ziel des Stils, Feinschliff, Filter
        # des Busses), hebt sich dadurch von selbst auf. Genau das machte die geliehene Fassung bis 1.49 so treffsicher.
        mz = klang.merkmal(eigen.get("klang")) or {}
        pz = klang_pegel_bei(mz, dauer)
        pl = _lead_klang_pegel(p, stil)
        if pz is not None and pl is not None:
            v = max(40.0, min(120.0, float(vel or 80.0)))
            vl = max(40.0, min(127.0, _spur_spiel(p, 5)[0]))
            db = (-ZWEIT_UNTER.get(art, 6.0) + ZWEIT_EIGEN.get(art, 0.0) - (pz - pl)
                  - 40.0 * math.log10(v / vl) - _db(float(eigen.get("vol") or 1.0)))
            return round(max(0.05, min(4.0, 10 ** (db / 20.0))), 3)
    q = p["spuren"][quelle]["p"]
    synth = float(q.get("typ", 0)) >= 0.5
    aus = ZWEIT_AUSGLEICH.get(art, (0.0, 3.5, 1.0))
    db = -ZWEIT_UNTER.get(art, 6.0) + (aus[2] if quelle == 6 else (aus[0] if synth else aus[1]))
    if synth and quelle == 5 and welle in ZWEIT_WELLE and int(float(q.get("wave", 0))) != welle:
        db += ZWEIT_WELLE[welle]
    if quelle == 6:
        z = ZIEL.get(stil) or {}
        if z.get("lead") is not None and z.get("stab") is not None:
            db += z["lead"] - z["stab"]
    return round(max(0.1, min(1.6, 10 ** (db / 20.0))), 3)


def fertig(p, stil, saat=None):
    """Der letzte Schritt des Würfels (nach Handschrift und Klang-Geschmack): Mischregeln aus dem Mess-Abgleich."""
    if not p or "spuren" not in p:
        return p
    fam = familie(stil)
    try:
        # gemerkte Klänge: die Regeln rechnen mit dem gewürfelten Pegel, die Abweichung des Nutzers kommt danach wieder darauf
        eigen = {}
        for t, sp in enumerate(p["spuren"]):
            g = _gemerkt(sp, t) if sp["p"].get("typ", 0) < 0.5 else None
            if g is None:
                continue
            f = float(g.get("vol_f") or 0.0)
            if f > 0:
                eigen[t] = ("faktor", f)
                sp["p"]["vol"] = float(sp["p"].get("vol", 0.8)) / f
            elif "vol" in g:
                eigen[t] = ("fest", float(sp["p"].get("vol", 0.8)))
        _kick_nenn(p, stil)
        _kick_mass(p, stil, fam)
        _unten_frei(p, stil, fam)
        _bass_unten(p, stil, fam)
        _pegel(p, stil)
        _platz(p, stil, fam)
        _lead_im_mulm(p, stil)                          # (eigener Schritt: _platz steigt bei Synth-Flächen früh aus)
        _raum(p, stil, fam)
        _textur(p, stil, fam)
        for t, (art, w) in eigen.items():
            q = p["spuren"][t]["p"]
            q["vol"] = round(max(0.0, min(1.5, float(q["vol"]) * w)), 3) if art == "faktor" else w
        p["schliff"] = 1
    except Exception:                                   # eine Mischregel darf nie einen Wurf verhindern
        pass
    return p
