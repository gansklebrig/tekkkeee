# -*- coding: utf-8 -*-
"""
Tekk-Maschine – das Projekt (Spuren, Muster, Effekte), Speichern/Laden und die Regler-Tabellen.

Ein Schritt ist None (aus) oder eine Liste [vel, note, laenge, wahrscheinlichkeit, ratchet, slide].
  note: Halbtöne über dem Grundton (Synth) bzw. Tonhöhe des Samples · vel ≥ 110 = Akzent
"""
import json
import os
import struct
import time
import zlib

NT = 8
NSTEP = 64
NPAT = 16
LANG_N = 256                                     # längster Melodie-Bogen in Schritten (16 Takte, ab 1.44)
# Reihenfolge wie in engine.c
P = ["vol", "pan", "mute", "dly", "rev", "cut", "res", "drive", "decay", "tune", "sc", "typ", "wave", "envmod",
     "fdecay", "glide", "okt", "midich", "sample", "fat", "sub", "chord", "rel", "accent", "var", "fx2", "folgt", "keyref", "grund", "tief", "wob", "fan"]
G = ["bpm", "swing", "vol", "dly_time", "dly_fb", "dly_mix", "rev_size", "rev_mix", "rev_damp", "filter", "fres",
     "drive", "sc_time", "in_gain", "in_dly", "in_rev", "clock_src", "clock_out", "stutter", "breakmask", "fill",
     "build", "root", "metro", "in_mon", "midi_track", "midi_ch", "transpose", "rec", "solomask", "notes_out",
     "scale", "folge_n", "folge_steps", "fx2_art", "fx2_rate", "fx2_tiefe", "fx2_mix", "f0", "f1", "f2", "f3", "f4", "f5", "f6", "f7", "kicksub", "kleber", "leben", "in_tune", "in_vor", "dly_art"]
PI = {n: i for i, n in enumerate(P)}
GI = {n: i for i, n in enumerate(G)}
SCHRITT = struct.Struct("<BBbBBBb")
SCHRITT_STD = [100, 0, 1, 100, 1, 0, 0]          # vel, note, länge, chance, wirbel, slide, versatz (% eines Schritts, − früher / + später)
FX2_ARTEN = ["Phaser", "Flanger", "Bit-Brecher"]
ECHO_ARTEN = ["Digital", "Bandecho"]             # Bandecho (ab 1.35): Filter und Sättigung in der Rückkopplung, der Bandlauf schwankt leicht
FOLGE_SCHRITTE = [(8, "½ Takt"), (16, "1 Takt"), (32, "2 Takte"), (64, "4 Takte")]

NOTEN = ["C", "Cis", "D", "Es", "E", "F", "Fis", "G", "As", "A", "B", "H"]
# Die Tonleitern. Der Schlüssel ist der Name, der im Projekt gespeichert wird – er wird nie umbenannt (sonst laden alte
# Projekte ihre Tonart nicht mehr). Wie er im Bild heißt, steht in SKALEN_TEXT.
# Ab 1.66 dazu: Lokrisch (verminderte Quinte – die finsterste), Doppelharmonisch/byzantinisch (zwei übermäßige Sekunden),
# Ganzton (hexatonisch, schwebend ohne Grundton-Zug) und Mixolydisch (stand schon in zwei Stil-Listen, fehlte hier).
# „Hijaz“ ist die Phrygisch-Dominante (Freygish) und „Harmonisch“ das harmonische Moll – beide gab es schon unter diesen Namen.
SKALEN = {
    "Moll": [0, 2, 3, 5, 7, 8, 10], "Phrygisch": [0, 1, 3, 5, 7, 8, 10], "Dorisch": [0, 2, 3, 5, 7, 9, 10],
    "Harmonisch": [0, 2, 3, 5, 7, 8, 11], "Dur": [0, 2, 4, 5, 7, 9, 11], "Mixolydisch": [0, 2, 4, 5, 7, 9, 10],
    "Pentatonik": [0, 3, 5, 7, 10], "Hijaz": [0, 1, 4, 5, 7, 8, 10], "Lokrisch": [0, 1, 3, 5, 6, 8, 10],
    "Doppelharmonisch": [0, 1, 4, 5, 7, 8, 11], "Ganzton": [0, 2, 4, 6, 8, 10], "Chromatisch": list(range(12)),
}
# Wie die Leiter im Bild heißt (Statusleiste, Wurfkarte, Tonart-Knopf) – der gespeicherte Name bleibt der von oben.
SKALEN_TEXT = {"Harmonisch": "Harmonisch Moll", "Hijaz": "Phrygisch-Dominant", "Doppelharmonisch": "Doppelharmonisch",
               "Ganzton": "Ganzton"}
# Wie finster eine Leiter klingt (0 hell … 1 finster). Danach zieht der Track-Charakter die Wahl (charakter.regler
# „leiter_dunkel“): dunkle, wilde Charaktere greifen eher nach unten in diese Liste, helle und ruhige eher nach oben.
SKALEN_FINSTERNIS = {"Dur": 0.0, "Mixolydisch": 0.12, "Pentatonik": 0.2, "Dorisch": 0.26, "Moll": 0.38,
                     "Harmonisch": 0.55, "Phrygisch": 0.62, "Hijaz": 0.7, "Ganzton": 0.78, "Doppelharmonisch": 0.88,
                     "Lokrisch": 1.0, "Chromatisch": 0.8}


def skala_text(name):
    """Der Name der Leiter, wie er im Bild steht („Hijaz“ → „Phrygisch-Dominant“)."""
    return SKALEN_TEXT.get(str(name), str(name))


def finsternis(name):
    return float(SKALEN_FINSTERNIS.get(str(name), 0.4))
WELLEN = ["Säge", "Rechteck", "Sinus", "Dreieck"]        # (Dreieck ab 1.46: die weiche Welle für dunkle Leads)
AKKORDE = ["Einzelton", "Moll", "Dur", "Moll 7", "Sus 4", "Quinte", "Oktave", "Moll 9"]
DLY_ZEITEN = [(1, "1/16"), (1.5, "1/16."), (2, "1/8"), (3, "1/8."), (4, "1/4"), (6, "1/4."), (8, "1/2")]
MUSTER_NAMEN = [f"{'ABCD'[i // 4]}{i % 4 + 1}" for i in range(NPAT)]
SPUR_NAMEN = ["Kick", "Snare", "Hat", "Offen", "Bass", "Acid", "Stab", "FX"]


ANSICHTEN = [("raster", "Raster", "PAD"), ("klang", "Klang", "CTRL"), ("mischer", "Mischer", "MIXER"),
             ("muster", "Spielen", "ZS3")]
STOTTER = [(2.0, "1/8"), (1.0, "1/16"), (0.5, "1/32"), (4.0, "1/4"), (3.0, "3/16")]
LIVE = {"fill": ("Fill", "F1"), "build": ("Aufbau", "F2"), "stutter": ("Stotter", "F3"), "break": ("Break", "F4"),
        "drums": ("Drums weg", ""), "melodie": ("Melodie weg", ""), "boden": ("Nur Kick und Bass", ""), "tops": ("Becken weg", ""),
        "bass": ("Bass weg", ""), "kick": ("Kick weg", "")}
MASKEN = {"break": 0b00010001, "drums": 0b00001111, "melodie": 0b01110000, "boden": 0b11101110, "tops": 0b10001100, "bass": 0b00010000, "kick": 0b00000001}
HILFE = [
    "Raster: Feld antippen = Schritt setzen. Gesetzten Schritt antippen = auswählen, nochmal = löschen.",
    "Die 4 Drehregler ändern den gewählten Schritt: Ton · Anschlag · Länge · Chance. Drücken: Slide · Akzent · Wirbel · Löschen.",
    "Spurname antippen = Spur wählen und vorhören. M = stumm.",
    "Spielen: 16 Variationen, antippen wechselt im Takt. Würfel = kompletter neuer Track im gewählten Stil.",
    "Klang: Würfel erfindet nur diese Spur neu. Jede Spur kann Sample oder Synth sein.",
    "Spielen: Filter-Feld anfassen – quer Filter, hoch Resonanz; loslassen = offen (der kleine Knopf im Feld schaltet auf „bleibt stehen“). Darunter steht, was auf F1–F4 und ALT+F1–F4 liegt.",
    "Eigene Klänge: WAV-Dateien nach „tekkmaschine/samples/eigene“ legen, dann Klang → Klang wählen.",
    "Takt von außen (z. B. TR-8S): Menü → Takt kommt von → außen. Dann startet und stoppt die TR-8S die Maschine.",
    "Tonart passend zu Handpan/Didgeridoo: Spielen → Lied (ZS3 nochmal) → Tonart. Alle Melodien ziehen mit.",
    "MIDI-Noten (Keytar, Handpan) spielen die gewählte Spur; mit REC werden sie ins Muster geschrieben.",
    "Tasten: antippen = was draufsteht, HALTEN = Ebene. MIXER halten: Spuren stumm · CTRL: Spur wählen · ZS3: Muster · PAD: Figuren · ALT: Schnellgriffe. Unten erscheint die Tastenkarte.",
    "Zweite Seiten: ZS3 nochmal = Lied (Kette, Tonart, Akkorde; dort „Mehr“ für Szenen, Schalter, Effekte) · ALT = Spielen, nochmal = Effekt-Pult · PAD nochmal = Bauen, dann Fein (Versatz).",
    "TEMPO halten + Nummern-Taste = Stumm-Szene. ZS3 halten + TEMPO = Übergang zum nächsten Muster. Handy: http://<Zynthian>:8085",
    "Beats bauen ohne Tippen: im Raster PAD nochmal drücken → die Regler heißen Figur · Dichte · Drehen · Lebendig.",
    "„Variation davon“ legt eine veränderte Kopie an; „Auto-Fill“ spielt alle 4 oder 8 Takte einen Wirbel.",
    "Regler-Bewegungen aufzeichnen: REC an, Start, dann drehen oder ziehen – die Bewegung läuft mit dem Muster mit. Löschen: Lied → Mehr → Bewegungen.",
    "Klänge vom USB-Stick: Stick anstecken, Menü → Klänge vom USB-Stick holen.",
    "Menü → Laden: Werk-Presets. Eigene Klänge und Stimmungen (alle 8 Klänge + Effekte) lassen sich speichern.",
]


def _pz(v):
    return f"{int(round(v * 100))}"


# Regler je Spur: (schlüssel, name, min, max, schritt, anzeige)
WOBBLE = ["aus", "½", "¼", "⅛", "⅛ Triole", "⅟₁₆", "⅟₁₆ Triole", "⅟₃₂"]
SPUR_REGLER = {
    "vol": ("Pegel", 0, 1.5, 0.02, _pz), "pan": ("Pan", -1, 1, 0.05, lambda v: "Mitte" if abs(v) < 0.03 else (f"L{int(-v * 100)}" if v < 0 else f"R{int(v * 100)}")),
    "cut": ("Filter", 0, 1, 0.01, _pz), "res": ("Resonanz", 0, 0.97, 0.01, _pz), "drive": ("Zerre", 0, 1, 0.02, _pz),
    "decay": ("Ausklang", 0.02, 1, 0.01, lambda v: "voll" if v >= 0.99 else _pz(v)), "tune": ("Stimmung", -24, 24, 1, lambda v: f"{int(v):+d}" if abs(v - round(v)) < 0.005 else f"{v:+.2f}"),
    "sc": ("Pumpen", 0, 1, 0.02, _pz), "dly": ("Delay", 0, 1, 0.02, _pz), "rev": ("Hall", 0, 1, 0.02, _pz),
    "envmod": ("Filter-Hüllk.", 0, 1, 0.01, _pz), "fdecay": ("Hüllk.-Zeit", 0, 1, 0.01, _pz), "glide": ("Gleiten", 0, 1, 0.02, _pz),
    "okt": ("Oktave", -2, 3, 1, lambda v: f"{int(v):+d}"), "fat": ("Fett", 0, 1, 0.02, _pz), "sub": ("Sub", 0, 1, 0.02, _pz),
    "rel": ("Nachklang", 0, 1, 0.01, _pz), "accent": ("Akzent", 0, 1, 0.02, _pz),
    "wave": ("Welle", 0, 3, 1, lambda v: WELLEN[int(v)]), "chord": ("Akkord", 0, 7, 1, lambda v: AKKORDE[int(v)]),
    "var": ("Lebendig", 0, 1, 0.05, _pz), "fx2": ("Psy-Effekt", 0, 1, 0.02, _pz),
    "folgt": ("Folgt", 0, 3, 1, lambda v: ["nein", "Akkord + Tonart", "nur Tonart", "Akkord in der Leiter"][int(v)]),
    "midich": ("MIDI-Kanal raus", 0, 16, 1, lambda v: "aus" if v < 1 else str(int(v))),
    "wob": ("Wobble", 0, 7, 1, lambda v: WOBBLE[int(v)]),
    "fan": ("Filter-Anstieg", 0, 1, 0.02, lambda v: "sofort" if v < 0.01 else _pz(v)),
}
# Seiten der Klang-Ansicht: je 4 Regler (= die 4 Drehregler)
SEITEN_SAMPLE = [("Klang", ["tune", "decay", "cut", "drive"]), ("Mix", ["vol", "pan", "sc", "res"]),
                 ("Effekte", ["dly", "rev", "fx2", "accent"]), ("Ton", ["folgt", "var", "tune", "midich"])]
SEITEN_SYNTH = [("Filter", ["cut", "res", "envmod", "fdecay"]), ("Klang", ["wave", "fat", "sub", "drive"]),
                ("Verlauf", ["decay", "rel", "glide", "accent"]), ("Ton", ["okt", "tune", "chord", "folgt"]),
                ("Mix", ["vol", "pan", "sc", "midich"]), ("Effekte", ["dly", "rev", "fx2", "var"]),
                ("Wobble", ["wob", "cut", "res", "drive"]), ("Hülle", ["envmod", "fdecay", "fan", "rel"])]
GLOBAL_REGLER = {
    "bpm": ("Tempo", 60, 240, 1, lambda v: f"{v:.0f}"), "swing": ("Swing", 0, 0.34, 0.01, lambda v: f"{50 + v * 50:.0f} %"),
    "vol": ("Lautstärke", 0, 1.2, 0.02, _pz), "filter": ("Filter", 0, 1, 0.01, lambda v: "offen" if abs(v - 0.5) < 0.025 else (f"TP {int((0.5 - v) * 200)}" if v < 0.5 else f"HP {int((v - 0.5) * 200)}")),
    "fres": ("Filter-Res.", 0, 0.9, 0.02, _pz), "drive": ("Master-Zerre", 0, 1, 0.02, _pz),
    "dly_time": ("Delay-Zeit", 0, len(DLY_ZEITEN) - 1, 1, None), "dly_fb": ("Delay-Echos", 0, 0.92, 0.02, _pz), "dly_mix": ("Delay-Pegel", 0, 1.5, 0.02, _pz),
    "rev_size": ("Hall-Größe", 0, 1, 0.02, _pz), "rev_mix": ("Hall-Pegel", 0, 1.5, 0.02, _pz), "rev_damp": ("Hall-Dämpfung", 0, 1, 0.02, _pz),
    "sc_time": ("Pump-Zeit", 0, 1, 0.02, _pz), "in_gain": ("Eingang", 0, 4, 0.05, _pz), "in_tune": ("Stimme stimmen", 0, 1, 0.05, _pz), "in_dly": ("Eingang→Delay", 0, 1, 0.02, _pz),
    "in_rev": ("Eingang→Hall", 0, 1, 0.02, _pz), "transpose": ("Transponieren", -12, 12, 1, lambda v: f"{int(v):+d}"),
    "fx2_art": ("Psy-Effekt", 0, 2, 1, lambda v: FX2_ARTEN[int(v)]), "fx2_rate": ("Effekt-Tempo", 0, 1, 0.02, _pz),
    "fx2_tiefe": ("Effekt-Tiefe", 0, 1, 0.02, _pz), "fx2_mix": ("Effekt-Pegel", 0, 1.5, 0.02, _pz),
    "dly_art": ("Echo-Art", 0, 1, 1, lambda v: ECHO_ARTEN[int(v)]),
    "kicksub": ("Kick-Sub", 0, 1, 0.02, _pz), "kleber": ("Kleber", 0, 1, 0.02, _pz), "leben": ("Lebendigkeit", 0, 1, 0.02, _pz),
}
G_STANDARD = {"bpm": 170, "swing": 0.0, "vol": 0.8, "dly_time": 3, "dly_fb": 0.45, "dly_mix": 1.0, "rev_size": 0.6,
              "rev_mix": 1.0, "rev_damp": 0.4, "filter": 0.5, "fres": 0.25, "drive": 0.0, "sc_time": 0.3,
              "in_gain": 0.0, "in_dly": 0.0, "in_rev": 0.2, "in_tune": 0.0, "transpose": 0, "fx2_art": 0, "fx2_rate": 0.35, "fx2_tiefe": 0.6, "fx2_mix": 1.0,
              "kicksub": 0.0, "kleber": 0.6, "leben": 0.0, "dly_art": 0}
P_STANDARD = {"vol": 0.8, "pan": 0, "mute": 0, "dly": 0, "rev": 0, "cut": 1.0, "res": 0.1, "drive": 0, "decay": 1.0,
              "tune": 0, "sc": 0, "typ": 0, "wave": 0, "envmod": 0.3, "fdecay": 0.3, "glide": 0, "okt": 0, "midich": 0,
              "sample": 0, "fat": 0, "sub": 0, "chord": 0, "rel": 0.1, "accent": 0.6, "var": 0, "fx2": 0, "folgt": 0, "keyref": 0, "grund": 0, "tief": 0, "wob": 0, "fan": 0}


def regler_wert(v, mn, mx, st, std=None):
    """Ein Regler-Wert kommt hier immer als endliche Zahl im erlaubten Bereich heraus (ab 1.51). Krumm heißt: der
    Grundwert, sonst die Mitte des Bereichs. Vorher brach round() bei NaN und Unendlich mit einer Ausnahme ab – und ein
    Wert, der als leerer Text oder mit Komma statt Punkt kam, stand danach im Projekt. Der Klang-Kern wirft so etwas
    selbst weg (tm_set_p/tm_set_g); diese Schranke steht davor, damit es auch nicht gespeichert wird."""
    try:
        v = float(v)
    except (TypeError, ValueError):
        v = float("nan")
    if not (v == v and -1e9 < v < 1e9):
        v = float(std) if isinstance(std, (int, float)) else (mn + mx) / 2.0
    st = st if st and st > 0 else 0.01
    return max(mn, min(mx, round(v / st) * st))


def schritt(vel=100, note=0, laenge=1, prob=100, ratch=1, slide=0, versatz=0):
    return [int(vel), int(note), int(laenge), int(prob), int(ratch), int(slide), int(versatz)]


def voll(s):
    """Schritt auf volle Länge bringen (ältere Projekte kennen den Versatz noch nicht)"""
    return (list(s) + SCHRITT_STD[len(s):])[:7]


def leeres_muster(laenge=16):
    return {"len": laenge, "tlen": [0] * NT, "dichte": [100] * NT, "auto": {}, "spuren": [[None] * NSTEP for _ in range(NT)]}


def neues_projekt():
    spuren = []
    vor = [("Kick", 0, 0), ("Snare", 0, 7), ("Hat", 0, 12), ("Offen", 0, 14), ("Bass", 1, 0), ("Acid", 1, 0),
           ("Stab", 1, 0), ("FX", 0, 25)]
    for name, typ, smp in vor:
        p = dict(P_STANDARD)
        p.update(typ=typ, sample=smp)
        spuren.append({"name": name, "p": p, "eigen": ""})
    return {"name": "Neu", "stil": "Tekk", "saat": 0, "grundton": 2, "skala": "Moll", "g": dict(G_STANDARD),
            "spuren": spuren, "muster": [leeres_muster() for _ in range(NPAT)], "kette": [], "kette_n": [], "akt": 0,
            "akkorde": {"stufen": [0] * 8, "n": 1, "schritte": 16}, "szenen": [None] * 8}


# Wichtigkeit der 16 Plätze eines Takts: die Eins zuerst, dann die Viertel, die Achtel, zuletzt die Sechzehntel dazwischen
_RANG = {p: i for i, p in enumerate([0, 8, 4, 12, 2, 10, 6, 14, 3, 11, 7, 15, 1, 9, 5, 13])}


def dichte_maske(muster, spur):
    """Welche gesetzten Schritte bei der eingestellten Dichte klingen (die wichtigsten bleiben am längsten)."""
    d = (muster.get("dichte") or [100] * NT)[spur]
    gesetzt = [i for i, s in enumerate(muster["spuren"][spur]) if s]
    if d >= 100 or not gesetzt:
        return set(gesetzt)
    gesetzt.sort(key=lambda i: (_RANG[i % 16] - (6 if muster["spuren"][spur][i][0] >= 110 else 0), i))
    return set(gesetzt[:max(1, -(-len(gesetzt) * d // 100))])


def muster_bytes(muster, spur):
    teile = []
    an = dichte_maske(muster, spur)
    for i, s in enumerate(muster["spuren"][spur]):
        if not s or i not in an:
            teile.append(b"\0\0\0\0\0\0\0")
        else:
            vel, note, ln, prob, ratch, slide, versatz = voll(s)
            teile.append(SCHRITT.pack(1 | (2 if slide else 0), max(1, min(127, vel)), max(-64, min(63, note)),
                                      max(1, min(64, ln)), max(0, min(100, prob)), max(1, min(4, ratch)), max(-50, min(50, versatz))))
    return b"".join(teile)


def muster_leer(muster):
    return not any(s for sp in muster["spuren"] for s in sp)


# ---------------------------------------------------------------------------------------------------------
# Lied-Kette: wo es im neuen Track weitergeht, wenn mitten im Lied gewürfelt wird
# ---------------------------------------------------------------------------------------------------------
ROLLE = {0: "intro", 1: "haupt", 4: "haupt", 5: "haupt", 2: "voll", 6: "voll", 7: "voll", 3: "break", 10: "nackt",
         9: "aufbau", 12: "aufbau", 8: "gipfel", 11: "outro"}
# was als Nächstes passt, wenn es die Rolle im neuen Lied nicht gibt (der Reihe nach)
ROLLE_ERSATZ = {"intro": ("haupt", "nackt"), "haupt": ("voll", "nackt"), "voll": ("gipfel", "haupt"), "break": ("nackt", "haupt"),
                "nackt": ("break", "haupt"), "aufbau": ("voll", "gipfel"), "gipfel": ("voll", "haupt"), "outro": ("haupt", "nackt")}


# Übergangs-Akzente in der Lied-Kette: nur an Wendepunkten, die Stärke nach dem Unterschied, nie zweimal dieselbe Art hintereinander,
# höchstens einer in AKZENT_ABSTAND Sekunden. Stufen: wie voll ein Abschnitt ist (Intro/Break/Outro 1 … Gipfel 4)
AKZENT_STUFE = {0: 1, 11: 1, 3: 1, 10: 2, 1: 2, 4: 2, 5: 2, 9: 3, 12: 3, 2: 3, 6: 3, 7: 3, 8: 4}
AKZENT_ABSTAND = 40.0
AKZENT_NAMEN = {"fill": "Trommelwirbel", "luft": "Atemholen", "echo": "Echo-Wurf"}


def akzent_waehlen(von, nach, zufall, zuletzt=None):
    """Kommt beim Wechsel von Variation „von“ nach „nach“ ein Akzent? → "fill" (Trommelwirbel im letzten halben Takt),
    "luft" (die letzte Viertel ohne Kick und Bass), "echo" (Echo-Wurf in den ruhigeren Teil) oder None. zufall: eine Zahl 0–1 (Würfel),
    zuletzt: die Art des letzten Akzents (die kommt nicht gleich wieder)."""
    a, b = AKZENT_STUFE.get(von, 2), AKZENT_STUFE.get(nach, 2)
    if von in (9, 12) and b >= 3:
        chance, arten = 0.7, ["fill", "luft"]
    elif b - a >= 1:
        chance, arten = 0.4, ["fill", "luft", "echo"]
    elif a - b >= 2:
        chance, arten = 0.35, ["echo"]
    else:
        return None
    if zufall >= chance:
        return None
    arten = [x for x in arten if x != zuletzt] or arten
    return arten[int(zufall / chance * len(arten)) % len(arten)]


def kette_anschluss(kette_alt, pos_alt, kette_neu, m_jetzt):
    """Mitten im Lied gewürfelt: an welcher Stelle der neuen Kette geht es weiter? → (Stelle, Muster)
    Es geht mit derselben Art Abschnitt weiter (ein voller Teil bleibt ein voller Teil; aus Break oder Aufbau geht es in einen vollen Teil), an der Stelle, die
    im Lied ähnlich weit hinten liegt. Spielt im neuen Lied dieselbe Variation an so einer Stelle, wird sie genommen (dann muss
    nicht einmal das Muster wechseln). Ein Intro wird nie neu begonnen; lief gerade das Outro, beginnt das neue Lied nach dem Intro."""
    if not kette_neu:
        return -1, m_jetzt
    n_alt = max(1, len(kette_alt) - 1)
    anteil = (pos_alt / n_alt) if (kette_alt and pos_alt >= 0) else 0.0
    rolle = ROLLE.get(m_jetzt, "haupt")
    if rolle in ("break", "aufbau"):                   # nach einem Übergang nicht erst in den Break (dort blieb es zu lange): weiter im vollen Teil
        rolle = "voll"
    if rolle == "outro":
        rolle, anteil = "haupt", 0.0
    elif rolle == "intro":
        rolle = "haupt"
    n_neu = max(1, len(kette_neu) - 1)

    def beste(r):
        kand = [i for i, x in enumerate(kette_neu) if ROLLE.get(x) == r and ROLLE.get(x) != "intro"]
        if not kand:
            return None
        return min(kand, key=lambda i: (abs(i / n_neu - anteil) + (0 if kette_neu[i] == m_jetzt else 0.15), i))
    for r in (rolle,) + ROLLE_ERSATZ.get(rolle, ()):
        i = beste(r)
        if i is not None:
            return i, kette_neu[i]
    i = next((i for i, x in enumerate(kette_neu) if ROLLE.get(x) not in ("intro", "outro")), 0)
    return i, kette_neu[i]


# ---------------------------------------------------------------------------------------------------------
# Variation von Hand gewählt, die nicht in der Lied-Kette steht: in die Kette einbauen (Einstellung „einbauen“)
# ---------------------------------------------------------------------------------------------------------
KETTE_GRENZE = 32                                      # länger wird eine Kette durch Einbauen nicht – dann wird ein ähnliches Element ersetzt
TYPISCH_N = {"intro": 2, "haupt": 4, "voll": 4, "break": 1, "nackt": 2, "aufbau": 1, "gipfel": 4, "outro": 2}


def staerken(projekt):
    """Je Variation 1…4: wie voll sie ist – die bekannten Plätze nach ihrer Rolle (wie die Akzente), eigene (D2 …) gezählt."""
    roh = []
    for mu in projekt["muster"]:
        n = max(1, int(mu.get("len", 16)))
        roh.append(sum(1 for sp in mu["spuren"] for s_ in sp[:n] if s_) / n)
    oben = max(roh) or 1.0
    return [float(AKZENT_STUFE[i]) if (i in AKZENT_STUFE and roh[i] > 0) else 1.0 + 3.0 * roh[i] / oben for i in range(len(roh))]


def ketten_durchlaeufe(m, kette, kette_n):
    """Wie oft eine neu eingebaute Variation laufen soll: so oft wie Teile derselben Rolle in dieser Kette, sonst typisch."""
    rolle = ROLLE.get(m)
    gleich = [int(n) for x, n in zip(kette, kette_n) if rolle and ROLLE.get(x) == rolle]
    if gleich:
        return max(1, min(16, int(round(sum(gleich) / len(gleich)))))
    if rolle in TYPISCH_N:
        return TYPISCH_N[rolle]
    alle = sorted(int(n) for n in kette_n) or [2]
    return max(1, min(16, alle[len(alle) // 2]))


def kette_einbauen(projekt, m, nach=None, halt=None):
    """Variation m in die Lied-Kette einbauen. Wohin:
      nach – die Stelle, die gerade spielt (die Musik läuft): direkt dahinter, danach geht es mit dem alten Rest weiter;
      halt – die Stelle, an der das Lied steht (Play macht dort weiter): davor;
      sonst die Stelle, deren Energie am besten passt (zwischen zwei Teilen, deren Mittel der Stärke von m am nächsten ist;
      nie vor das Intro, nie hinter das Outro).
    Ist die Kette schon KETTE_GRENZE lang, wird statt einzufügen das ähnlichste Element in der Nähe ersetzt (gleiche Rolle,
    ähnliche Stärke; nie das gerade laufende, nie Intro oder Outro). → (kette, kette_n, stelle, ersetzt)"""
    k = list(projekt.get("kette") or [])
    n = ([int(x) for x in (projekt.get("kette_n") or [])] + [1] * len(k))[:len(k)]
    st = staerken(projekt)
    if nach is not None and 0 <= nach < len(k):
        stelle = nach + 1
    elif halt is not None and 0 < halt < len(k):
        stelle = halt
    elif not k:
        stelle = 0
    else:
        def kosten(i):
            links = st[k[i - 1]] if i > 0 else None
            rechts = st[k[i]] if i < len(k) else None
            nachbarn = [x for x in (links, rechts) if x is not None]
            c = abs(st[m] - sum(nachbarn) / len(nachbarn))
            if i == 0 and ROLLE.get(k[0]) == "intro":
                c += 2.0
            if i == len(k) and ROLLE.get(k[-1]) == "outro":
                c += 2.0
            if (i > 0 and k[i - 1] == m) or (i < len(k) and k[i] == m):
                c += 5.0                               # nie zweimal dasselbe hintereinander
            return c + 0.001 * i
        stelle = min(range(len(k) + 1), key=kosten)
    if len(k) >= KETTE_GRENZE:
        def passt(j):
            if (nach is not None and j <= nach) or ROLLE.get(k[j]) in ("intro", "outro"):
                return False
            return not ((j > 0 and k[j - 1] == m) or (j + 1 < len(k) and k[j + 1] == m))
        kand = [j for j in range(len(k)) if passt(j)]
        if kand:
            j = min(kand, key=lambda j: (abs(st[k[j]] - st[m]) + (0 if ROLLE.get(k[j]) == ROLLE.get(m) else 0.5) + 0.3 * abs(j - stelle), j))
            k[j] = m
            return k, n, j, True
    stelle = max(0, min(len(k), stelle))
    k.insert(stelle, m)
    n.insert(stelle, ketten_durchlaeufe(m, projekt.get("kette") or [], projekt.get("kette_n") or []))
    return k[:32], n[:32], min(stelle, 31), False


def grundton_midi(projekt):
    return 36 + int(projekt.get("grundton", 0)) % 12


def tonart_text(projekt):
    """„Fis Phrygisch-Dominant“ – Grundton und Modus. Der Grundton bleibt, was er ist; nur der Modus darüber wechselt."""
    return f"{NOTEN[int(projekt.get('grundton', 0)) % 12]} {skala_text(projekt.get('skala', 'Moll'))}"


def in_skala(note, skala):
    """nächstliegender Ton der Skala (Halbtöne über dem Grundton)"""
    st = SKALEN.get(skala) or SKALEN["Moll"]
    okt, r = divmod(int(note), 12)
    return okt * 12 + min(st, key=lambda s: abs(s - r))


def skala_schritt(note, skala, d):
    """d Stufen in der Skala nach oben/unten"""
    st = SKALEN.get(skala) or SKALEN["Moll"]
    alle = [o * 12 + s for o in range(-3, 5) for s in st]
    n = in_skala(note, skala)
    i = alle.index(n) if n in alle else len(alle) // 2
    return alle[max(0, min(len(alle) - 1, i + d))]


# ---------------------------------------------------------------------------------------------------------
# Speichern und Laden
# ---------------------------------------------------------------------------------------------------------
def _packen(projekt):
    p = json.loads(json.dumps(projekt))
    for m in p["muster"]:
        m["spuren"] = [{str(i): s for i, s in enumerate(sp) if s} for sp in m["spuren"]]
    return p


# Form der Angaben, die außer Mustern, Spuren und Reglern im Projekt stehen (alles, was Würfel und Regie dazulegen).
# str/int/float = so ein Wert · [x] = Liste aus x · {…} = Verzeichnis mit diesen Schlüsseln · None erlaubt, wo es dabeisteht.
_ZAHL = (int, float)
_FORM = {"name": str, "datei": str, "stil": str, "skala": str, "art": str, "bau": str, "form": str, "spielart": str, "hiphop_art": str, "mastering": str,
         "spielmethode": str, "zweitstimme": str, "saat": int, "grundton": int, "titel": [str], "formen_zuletzt": [str], "ausreisser": [str], "folge": [int], "kette_teil": [int], "halbzeit": (int, type(None)), "loch": int, "kick_art": str,
         "kette_teil_zu": [int], "gehalten": [int], "teile": [{"name": str, "rolle": str, "energie": _ZAHL, "takte": int}],
         "melodie": {"art": (str, type(None)), "form": (str, type(None)), "motiv": (str, type(None)), "quelle": (str, type(None)),
                     "text": (str, type(None)), "zitat": (str, type(None)), "anfang": (str, type(None))},
         # ab 1.59: Track-Charakter und Überraschung (charakter.py, ueberraschung.py)
         "charakter": str, "charaktere_zuletzt": [str], "ueberraschung": str, "ueberraschung_text": str,
         # ab 1.67: der Bass-Bogen (bassbogen.py) und die Textur-Schicht (textur.py)
         "bassbogen": {"form": str, "text": str},
         "textur": {"art": str, "staerke": _ZAHL, "vol": _ZAHL, "farbe": _ZAHL, "korn": _ZAHL, "hall": _ZAHL,
                    "breite": _ZAHL, "tief": _ZAHL, "lagen": [_ZAHL], "dauern": [_ZAHL], "phasen": [_ZAHL], "text": str}}


def _form_passt(v, form):
    if isinstance(form, list):
        return isinstance(v, list) and all(_form_passt(x, form[0]) for x in v)
    if isinstance(form, dict):
        return isinstance(v, dict) and all(_form_passt(v[k], f) for k, f in form.items() if k in v)
    if isinstance(v, bool) or (isinstance(v, float) and (v != v or abs(v) > 1e9)):
        return False
    return isinstance(v, form)


def _zahl_oder(v, std):
    """eine brauchbare Zahl – sonst der Grundwert (eine beschädigte Datei darf nie „schnell“ als Tempo liefern)"""
    return v if isinstance(v, _ZAHL) and not isinstance(v, bool) and v == v and abs(v) < 1e9 else std


def _entpacken(p):
    """Gespeichertes Projekt → vollständiges Projekt. Verträgt ältere Dateien (fehlende Angaben = Grundwert) und beschädigte:
    was die falsche Form hat, fällt auf den Grundwert zurück oder wird weggelassen – nie kommt ein Projekt heraus, an dem
    später die Oberfläche abstürzt (bis 1.30 genügte ein falscher Wert in aktuell.json, und das Programm startete nie mehr)."""
    if not isinstance(p, dict):
        raise ValueError("keine Projekt-Datei")
    basis = neues_projekt()
    for k, v in p.items():
        if k not in ("muster", "spuren", "g") and (k not in _FORM or _form_passt(v, _FORM[k])):
            basis[k] = v
    basis["grundton"] = int(basis["grundton"]) % 12
    if basis["skala"] not in SKALEN:
        basis["skala"] = "Moll"
    g_ = p.get("g") if isinstance(p.get("g"), dict) else {}
    basis["g"].update({k: _zahl_oder(v, G_STANDARD[k]) for k, v in g_.items() if k in G_STANDARD})
    spuren_ = p.get("spuren") if isinstance(p.get("spuren"), list) else []
    for i, sp in enumerate(spuren_[:NT]):
        if not isinstance(sp, dict):
            continue
        basis["spuren"][i]["name"] = str(sp.get("name", basis["spuren"][i]["name"]))[:12]
        basis["spuren"][i]["eigen"] = sp.get("eigen", "") if isinstance(sp.get("eigen", ""), str) else ""
        p_ = sp.get("p") if isinstance(sp.get("p"), dict) else {}
        basis["spuren"][i]["p"].update({k: _zahl_oder(v, basis["spuren"][i]["p"][k]) for k, v in p_.items() if k in P_STANDARD})
    muster_ = p.get("muster") if isinstance(p.get("muster"), list) else []
    for i, m in enumerate(muster_[:NPAT]):
        if not isinstance(m, dict):
            continue
        m = dict(m)
        m["len"] = _zahl_oder(m.get("len", 16), 16)
        m["tlen"] = [_zahl_oder(x, 0) for x in m["tlen"]] if isinstance(m.get("tlen"), list) else []
        m["dichte"] = [_zahl_oder(x, 100) for x in m["dichte"]] if isinstance(m.get("dichte"), list) else []
        if not isinstance(m.get("auto"), dict):
            m["auto"] = {}
        if not isinstance(m.get("spuren"), list):
            m["spuren"] = []
        ziel = basis["muster"][i]
        ziel["len"] = max(1, min(NSTEP, int(m.get("len", 16))))
        ziel["tlen"] = ([max(0, min(NSTEP, int(x))) for x in m.get("tlen", [])] + [0] * NT)[:NT]
        ziel["dichte"] = ([max(5, min(100, int(x))) for x in m.get("dichte", [])] + [100] * NT)[:NT]
        for key, werte in (m.get("auto") or {}).items():
            if auto_ziel(key) and isinstance(werte, dict):
                ziel["auto"][key] = {str(int(k)): float(v) for k, v in werte.items()
                                     if str(k).isdigit() and int(k) < NSTEP and _zahl_oder(v, None) is not None}
        for t, sp in enumerate((m.get("spuren") or [])[:NT]):
            for k, s in (sp.items() if isinstance(sp, dict) else []):
                if str(k).isdigit() and int(k) < NSTEP and isinstance(s, list) and s and all(_zahl_oder(x, None) is not None for x in s[:7]):
                    ziel["spuren"][t][int(k)] = [int(x) for x in voll(s)]
    basis["akt"] = max(0, min(NPAT - 1, int(_zahl_oder(basis.get("akt", 0), 0))))
    basis["kette"] = [int(x) for x in basis.get("kette", []) if isinstance(x, int) and 0 <= x < NPAT][:32]
    kn = basis.get("kette_n") if isinstance(basis.get("kette_n"), list) else []
    basis["kette_n"] = ([max(1, min(16, int(x))) if isinstance(x, int) else 1 for x in kn] + [1] * 32)[:len(basis["kette"])]
    ak = basis.get("akkorde") if isinstance(basis.get("akkorde"), dict) else {}
    try:
        basis["akkorde"] = {"stufen": ([max(-24, min(24, int(x))) for x in ak.get("stufen", [])] + [0] * 8)[:8],
                            "n": max(1, min(8, int(ak.get("n", 1)))), "schritte": int(ak.get("schritte", 16)) if int(ak.get("schritte", 16)) in (8, 16, 32, 64) else 16}
    except (TypeError, ValueError):
        basis["akkorde"] = {"stufen": [0] * 8, "n": 1, "schritte": 16}
    if ak.get("fest") is True:                         # (Dub ab 1.35: die Folge gehört zu einem ausgeschriebenen Riddim – die Melodie-Engine lässt sie stehen)
        basis["akkorde"]["fest"] = True
    if "start_var" in basis:                           # wo das nächste Play beginnt (von Hand gewählte Variation) – je Projekt gespeichert
        sv = basis["start_var"]
        basis["start_var"] = sv if (isinstance(sv, int) and not isinstance(sv, bool) and 0 <= sv < NPAT) else None
    _bogen_entpacken(basis)
    sz = basis.get("szenen") if isinstance(basis.get("szenen"), list) else []
    basis["szenen"] = ([int(x) & 255 if isinstance(x, int) else None for x in sz] + [None] * 8)[:8]
    return basis


# ---------------------------------------------------------------------------------------------------------
# Lange Bögen und zweite Stimme (ab 1.44)
#   projekt["spielmethode"]  "kurz" (die Melodie des Musters, vier Takte – wie bis 1.43) · "bogen" (lange Linie über 8/16 Takte)
#   projekt["zweitstimme"]   "aus" · "drop" (nur in den vollen Teilen) · "immer"
#   projekt["bogen"]   {"form", "takte" (Wunsch des Stils), "takte_haupt" (wirklich gebaut), "schnitt", "schnitt_text", "muster": {"2": {"n": 256, "s": {"0": [vel, note, länge,
#                       chance, wirbel, slide, versatz], …}, "zu": Prüfzahl}, …}} – je Variation die lange Linie; sie überlagert
#                       die Melodie-Spur, das Muster bleibt. „schnitt“ (ab 1.64): wie viele Takte jede Phrase des Bogens bekommt
#                       (zusammen immer die volle Länge – siehe bogen.SCHNITTE)
#   projekt["zweit"]   {"art", "quelle", "gain", "pan", "okt", "cut", "hall", "echo", "frei", "welle",
#                       "kurz": {"2": {"n", "s", "zu"}, …}, "bogen": {…}} – die Linie der zweiten Stimme je Spielmethode
# Fehlen die Angaben (ältere Projekte), gilt „kurz“ und „aus“: es klingt, was immer klang. „zu“ ist die Prüfzahl der Melodie-Spur,
# zu der die Linie geschrieben wurde: wer die Melodie von Hand ändert, hört wieder sein Muster (die Linie dieser Variation ruht).
# Ältere Programm-Fassungen lassen die Angaben beim Laden und Speichern stehen und spielen „kurz“.
# ---------------------------------------------------------------------------------------------------------
SPIELMETHODEN = ("kurz", "bogen")
SPIELMETHODE_TEXT = {"kurz": "Kurz (4 Takte)", "bogen": "Bögen"}
ZWEITSTIMME = ("aus", "drop", "immer")
ZWEITSTIMME_TEXT = {"aus": "aus", "drop": "im Drop", "immer": "durchgehend"}
ZWEIT_REGLER = {"quelle": (5, 5, 6), "gain": (0.5, 0.0, 4.0), "pan": (0.0, -1.0, 1.0), "okt": (0, -3, 3), "cut": (0.0, -1.0, 1.0),
                "hall": (0.0, -1.0, 1.0), "echo": (0.0, -1.0, 1.0), "frei": (0, 0, 1), "welle": (-1, -1, 3),
                # eigener Klang (ab 1.54): Stimmung, Ausklang und Pegel des eigenen Instruments
                "klang_nr": (0, 0, 63), "tune": (0.0, -72.0, 72.0), "keyref": (0, 0, 11), "decay": (0.6, 0.0, 4.0),
                "rel": (0.25, 0.0, 4.0), "vol": (0.5, 0.0, 4.0)}                                               # (Grundwert, von, bis)
DROP_MUSTER = (2, 6, 7, 8)                       # die vollen Teile (Voll, Voll 2, Voll 3, Gipfel): dort spielt die zweite Stimme „im Drop“


EXTRA_N = 4                                      # Extra-Spuren (ab 1.101, extra.py) – im Kern die Spuren 9 … 12
EXTRA_AB = NT + 1
EXTRA_STUFEN = ("aus", "wenig", "voll")
EXTRA_TEXT = {"aus": "aus", "wenig": "wenig (höchstens eine)", "voll": "wechselnd (nach Plan)"}
EXTRA_ROLLEN = ("melodie", "figur", "halte", "perc", "akzent")


def melodie_pruefzahl(mu):
    """Prüfzahl der Melodie-Spur eines Musters (Schritte und Länge) – daran hängt, ob Bogen und zweite Stimme noch dazu passen"""
    tl = (list(mu.get("tlen") or []) + [0] * NT)[:NT]
    return zlib.crc32(json.dumps([int(mu.get("len", 16)), int(tl[5]), [list(s) if s else 0 for s in mu["spuren"][5]]], separators=(",", ":")).encode()) & 0x7FFFFFFF


def _lang_sauber(d, grenze=LANG_N):
    """eine gespeicherte Linie {"n", "s", "zu"} → geprüft (oder None)"""
    if not isinstance(d, dict):
        return None
    n = d.get("n")
    if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= grenze or not isinstance(d.get("s"), dict):
        return None
    s = {}
    for k, v in d["s"].items():
        if str(k).isdigit() and int(k) < n and isinstance(v, list) and v and all(_zahl_oder(x, None) is not None for x in v[:7]):
            s[str(int(k))] = [int(x) for x in voll(v)]
    zu = d.get("zu")
    return {"n": n, "s": s, "zu": int(zu) if isinstance(zu, int) and not isinstance(zu, bool) else -1}


def _linien_sauber(d, hoechstens=NPAT):
    raus = {}
    for k, v in (d.items() if isinstance(d, dict) else []):
        if str(k).isdigit() and int(k) < hoechstens:
            x = _lang_sauber(v)
            if x:
                raus[str(int(k))] = x
    return raus


def _bogen_entpacken(basis):
    """Spielmethode, zweite Stimme und ihre Linien prüfen – was die falsche Form hat, fällt weg (dann klingt das Muster)"""
    if basis.get("spielmethode") not in SPIELMETHODEN:
        basis.pop("spielmethode", None)
    if basis.get("zweitstimme") not in ZWEITSTIMME:
        basis.pop("zweitstimme", None)
    b = basis.get("bogen")
    if isinstance(b, dict):
        basis["bogen"] = {"form": str(b.get("form", ""))[:40], "takte": int(_zahl_oder(b.get("takte"), 8)), "muster": _linien_sauber(b.get("muster"))}
        if _zahl_oder(b.get("takte_haupt"), None) is not None:   # ab 1.97: die wirklich gebaute Länge des Hauptbogens
            basis["bogen"]["takte_haupt"] = int(b["takte_haupt"])
        sch = [int(_zahl_oder(t, 4)) for t in (b.get("schnitt") or []) if 2 <= int(_zahl_oder(t, 0)) <= 6][:4]
        if sch:                                                      # ab 1.64: wie viele Takte jede Phrase bekommt (bogen.SCHNITTE)
            basis["bogen"]["schnitt"] = sch
            basis["bogen"]["schnitt_text"] = str(b.get("schnitt_text", ""))[:40]
        if isinstance(b.get("punkte"), dict):
            basis["bogen"]["punkte"] = {str(k)[:20]: float(v) for k, v in b["punkte"].items() if _zahl_oder(v, None) is not None}
    else:
        basis.pop("bogen", None)
    z = basis.get("zweit")
    if isinstance(z, dict):
        neu = {"art": str(z.get("art", ""))[:40], "kurz": _linien_sauber(z.get("kurz")), "bogen": _linien_sauber(z.get("bogen")),
               "klang": str(z.get("klang", ""))[:80], "lagen": _zweit_lagen(z.get("lagen"))}
        for k, (std, von, bis) in ZWEIT_REGLER.items():
            v = _zahl_oder(z.get(k), std)
            neu[k] = max(von, min(bis, int(v) if isinstance(std, int) else float(v)))
        if isinstance(z.get("verlauf"), dict):
            neu["verlauf"] = _linien_sauber(z["verlauf"], 64)
        basis["zweit"] = neu
    else:
        basis.pop("zweit", None)
    _extra_entpacken(basis)
    import effekte
    fx_ = effekte.sauber(basis.pop("effekte", None))                  # der Effekt-Plan (ab 1.102)
    if fx_ is not None:
        basis["effekte"] = fx_
    import komposition
    import verlauf
    verlauf.sauber(basis)                                             # der Melodie-Verlauf (ab 1.105)
    komposition.sauber(basis)                                         # Motiv, Signatur-Moment und B-Teil (ab 1.104)


def _extra_entpacken(basis):
    """Die Extra-Spuren prüfen (ab 1.101) – was die falsche Form hat, fällt weg: dann spielen die acht Spuren wie immer"""
    if basis.get("extras") not in EXTRA_STUFEN:
        basis.pop("extras", None)
    if "extra_db" in basis:
        basis["extra_db"] = max(-9, min(6, int(_zahl_oder(basis["extra_db"], 0))))
    x = basis.pop("extra", None)
    if not isinstance(x, dict) or not isinstance(x.get("spuren"), list):
        return
    spuren = []
    for sp in x["spuren"][:EXTRA_N]:
        if not isinstance(sp, dict) or sp.get("rolle") not in EXTRA_ROLLEN or not isinstance(sp.get("p"), dict):
            return                                                   # (der Plan zählt die Spuren ab: fehlt eine, stimmt er nicht mehr)
        spuren.append({"rolle": sp["rolle"], "klang": str(sp.get("klang", ""))[:80], "klang_nr": max(0, min(63, int(_zahl_oder(sp.get("klang_nr"), 0)))),
                       "leit": max(1, min(NT - 1, int(_zahl_oder(sp.get("leit"), 5)))), "an": 0 if sp.get("an") == 0 else 1,
                       "p": {k: _zahl_oder(v, P_STANDARD[k]) for k, v in sp["p"].items() if k in P_STANDARD},
                       "kurz": _linien_sauber(sp.get("kurz")), "bogen": _linien_sauber(sp.get("bogen")), "lagen": _zweit_lagen(sp.get("lagen"))})
        if isinstance(sp.get("verlauf"), dict):                      # ihre Linie zu jedem Bogen des Melodie-Verlaufs (ab 1.105)
            spuren[-1]["verlauf"] = _linien_sauber(sp["verlauf"], 64)
        if isinstance(sp.get("weg"), str):
            spuren[-1]["weg"] = sp["weg"][:12]                       # wie die zweite Melodie entstand (nur für die Anzeige)
        if _zahl_oder(sp.get("guete"), None) is not None:
            spuren[-1]["guete"] = max(0.0, min(1.0, float(sp["guete"])))
    plan = []
    for stufen in (x.get("plan") if isinstance(x.get("plan"), list) else [])[:64]:
        plan.append([[int(e[0]), int(e[1]) & 143] for e in (stufen if isinstance(stufen, list) else [])[:8]
                     if isinstance(e, list) and len(e) == 2 and all(_zahl_oder(v, None) is not None for v in e)] or [[0, 0]])
    grund = x.get("grund") if isinstance(x.get("grund"), dict) else {}
    basis["extra"] = {"spuren": spuren, "plan": plan, "grund": {str(k)[:10]: int(_zahl_oder(v, 0)) & 143 for k, v in list(grund.items())[:8]}}


def spielmethode(projekt):
    return projekt.get("spielmethode") if projekt.get("spielmethode") in SPIELMETHODEN else "kurz"


def zweitstimme(projekt):
    return projekt.get("zweitstimme") if projekt.get("zweitstimme") in ZWEITSTIMME else "aus"


def extra_stufe(projekt):
    """„aus“ · „wenig“ · „voll“ – ältere Projekte ohne die Angabe: aus (sie klingen, wie sie immer klangen)"""
    return projekt.get("extras") if projekt.get("extras") in EXTRA_STUFEN else "aus"


def extra_faktor(projekt):
    """Lautstärke aller Extra-Spuren zusammen (−9 … +6 dB, Einstellung „Extra-Spuren: Lautstärke“)"""
    return 10 ** (max(-9, min(6, int(_zahl_oder(projekt.get("extra_db"), 0)))) / 20.0)


def extra_spuren(projekt):
    x = projekt.get("extra")
    return x["spuren"] if isinstance(x, dict) and isinstance(x.get("spuren"), list) and extra_stufe(projekt) != "aus" else []


def extra_von(projekt, i, m):
    """die Linie der Extra-Spur i für Variation m – oder None"""
    sp = extra_spuren(projekt)
    if i >= len(sp):
        return None
    d = ((sp[i].get("bogen") or {}).get(str(m)) if bogen_von(projekt, m) else None) or (sp[i].get("kurz") or {}).get(str(m))
    if not d or (d.get("zu", -1) not in (-1, None) and d["zu"] != melodie_pruefzahl(projekt["muster"][m])):
        return None                                                  # (von Hand geänderte Melodie: ihr Gegenüber ruht)
    return d


def extra_plaetze(projekt):
    """Die Sample-Plätze der Extra-Spuren → [(Platz, Kennung, [(Platz, Kennung, Halbtöne, Pegel), …]), …] (Platz −1: Klang fehlt)"""
    raus = []
    import klang
    for sp in extra_spuren(projekt):
        name = str(sp.get("klang") or "")
        slot = klang.frei_slot(name[5:]) if name.startswith("frei/") else None
        lg = []
        for kennung, basis, gain in _zweit_lagen(sp.get("lagen")):
            s_ = klang.frei_slot(kennung[5:]) if kennung.startswith("frei/") else None
            if s_ is not None:
                lg.append((s_, kennung, basis, gain))
        raus.append((-1 if slot is None else slot, name, lg))
    return raus


def befehle_extra(projekt, maske=None):
    """Die Regler der Extra-Spuren an den Kern. maske: gleich mitschicken, wer spielt (0 = erst einmal niemand; None = die Regie sagt es)"""
    plaetze = extra_plaetze(projekt)
    for i, sp in enumerate(extra_spuren(projekt)[:EXTRA_N]):
        slot, _, lg = plaetze[i]
        yield {"c": "extra", "i": i, "leit": int(sp.get("leit", 5))}
        for k, v in {**{k: P_STANDARD[k] for k in P_STANDARD}, **sp["p"], "sample": slot, "midich": 0,
                     "vol": float(sp["p"].get("vol", 0.4)) * extra_faktor(projekt)}.items():
            if k in PI:
                yield {"c": "p", "t": EXTRA_AB + i, "k": PI[k], "v": float(v)}
        yield {"c": "lagen", "t": EXTRA_AB + i, "s": [e[0] for e in lg], "b": [e[2] for e in lg], "g": [e[3] for e in lg]}
    if maske is not None:
        yield {"c": "extra_maske", "maske": int(maske), "gleich": 0}


def bogen_von(projekt, m):
    """die lange Linie der Variation m, wenn „Bögen“ gilt und sie zur Melodie des Musters passt – sonst None"""
    if spielmethode(projekt) != "bogen":
        return None
    d = ((projekt.get("bogen") or {}).get("muster") or {}).get(str(m))
    if not d or d.get("zu") != melodie_pruefzahl(projekt["muster"][m]):
        return None
    return d


def zweit_von(projekt, m):
    """die Linie der zweiten Stimme für Variation m (passend zur Spielmethode) – oder None"""
    art = zweitstimme(projekt)
    z = projekt.get("zweit")
    if art == "aus" or not isinstance(z, dict) or (art == "drop" and m not in DROP_MUSTER):
        return None
    d = (z.get("bogen") or {}).get(str(m)) if bogen_von(projekt, m) else (z.get("kurz") or {}).get(str(m))
    if not d or d.get("zu") != melodie_pruefzahl(projekt["muster"][m]):
        return None
    return d


def lang_bytes(d):
    teile = []
    for i in range(d["n"]):
        s = d["s"].get(str(i))
        if not s:
            teile.append(b"\0\0\0\0\0\0\0")
        else:
            vel, note, ln, prob, ratch, slide, versatz = voll(s)
            teile.append(SCHRITT.pack(1 | (2 if slide else 0), max(1, min(127, vel)), max(-64, min(63, note)),
                                      max(1, min(64, ln)), max(0, min(100, prob)), max(1, min(4, ratch)), max(-50, min(50, versatz))))
    return b"".join(teile)


def lang_duenn(d, prozent):
    """eine Linie, von der nur ein Teil der Töne klingt (die wichtigsten Zählzeiten bleiben am längsten) – für Übergänge"""
    if not d or prozent >= 100:
        return d
    ks = sorted(d["s"], key=lambda k: (_RANG[int(k) % 16], int(k)))
    bleibt = ks[:max(1, -(-len(ks) * int(prozent) // 100))] if ks else []
    return dict(d, s={k: d["s"][k] for k in bleibt})


def befehle_lang(projekt, m, gleich=True, prozent=100):
    """Bogen und zweite Stimme einer Variation an den Kern (n = 0: keine – dann klingt die Melodie des Musters).
    gleich: sofort wie die Schritte eines Musters (neuer Stand, Würfel-Übergang) – sonst übernimmt der Kern am Phrasenende."""
    for st, d in [(0, bogen_von(projekt, m)), (1, zweit_von(projekt, m))] + [(2 + i, extra_von(projekt, i, m)) for i in range(EXTRA_N)]:
        d = lang_duenn(d, prozent)
        if d:
            b = {"c": "lang", "m": m, "st": st, "n": d["n"], "d": lang_bytes(d).hex()}
        else:
            b = {"c": "lang", "m": m, "st": st, "n": 0, "d": ""}
        if gleich:
            b["gleich"] = 1
        yield b


def befehle_verlauf(projekt, m, nr):
    """Ein Bogen des Melodie-Verlaufs (ab 1.105, verlauf.py) samt zweiter Stimme und zweiter Melodie – der Kern übernimmt ihn am Phrasenende.
    nr −1: die Linien der Variation. Die übrigen Extra-Spuren behalten ihre Linie."""
    if nr < 0:
        yield from befehle_lang(projekt, m, gleich=False)
        return
    bg, st2 = projekt["verlauf"]["boegen"][nr], None
    art, z = zweitstimme(projekt), projekt.get("zweit") or {}
    if art != "aus" and not (art == "drop" and m not in DROP_MUSTER):
        st2 = (z.get("verlauf") or {}).get(str(nr))
    linien = [(0, bg), (1, st2)]
    for i, sp in enumerate(extra_spuren(projekt)[:EXTRA_N]):
        linien.append((2 + i, (sp.get("verlauf") or {}).get(str(nr)) if sp.get("rolle") == "melodie" else extra_von(projekt, i, m)))
    for st, d in linien:
        yield {"c": "lang", "m": m, "st": st, "n": d["n"] if d else 0, "d": lang_bytes(d).hex() if d else ""}


def _zweit_lagen(x, hoechstens=8):
    """Die Lagen des eigenen Klangs: [[Kennung, Halbtöne darüber, Pegel-Ausgleich], …] – geprüft"""
    raus = []
    if isinstance(x, (list, tuple)):
        for e in list(x)[:hoechstens]:
            if not isinstance(e, (list, tuple)) or len(e) < 3 or not isinstance(e[0], str):
                continue
            b, g = _zahl_oder(e[1], None), _zahl_oder(e[2], None)
            if b is None or g is None or not -60.0 < b < 60.0 or not 0.25 < g < 4.0:
                continue
            raus.append([e[0][:80], round(float(b), 2), round(float(g), 3)])
    return raus


def zweit_plaetze(projekt):
    """Die Sample-Plätze des eigenen Klangs der zweiten Stimme (ab 1.54) → (Platz, [(Platz, Halbtöne, Pegel), …]).
    (−1, []), wenn sie keinen eigenen Klang hat oder er nicht im Regal steht (dann leiht sie sich wieder den der Melodie)."""
    z = projekt.get("zweit") if isinstance(projekt.get("zweit"), dict) else {}
    name = str(z.get("klang") or "")
    if not name.startswith("frei/"):
        return -1, []
    try:
        import klang
    except ImportError:
        return -1, []
    slot = klang.frei_slot(name[5:])
    if slot is None:
        return -1, []
    lg = []
    for kennung, basis, gain in _zweit_lagen(z.get("lagen")):
        s_ = klang.frei_slot(kennung[5:]) if kennung.startswith("frei/") else None
        if s_ is not None:
            lg.append((s_, basis, gain))
    return slot, lg


def befehle_zweit(projekt):
    """Die Regler der zweiten Stimme an den Kern – samt ihrem eigenen Klang (ab 1.54). Das Sample selbst lädt, wer die Klänge
    lädt (die Oberfläche, die Werkzeuge); hier stehen nur die Plätze."""
    z = projekt.get("zweit") if isinstance(projekt.get("zweit"), dict) else {}
    b = {"c": "zweit", "an": 1 if (zweitstimme(projekt) != "aus" and z) else 0}
    for k, (std, _, _) in ZWEIT_REGLER.items():
        b[k] = z.get(k, std)
    yield b
    slot, lg = zweit_plaetze(projekt)
    yield {"c": "zweit_klang", "slot": slot, "tune": float(z.get("tune", 0.0)), "keyref": int(z.get("keyref", 0)),
           "decay": float(z.get("decay", 0.6)), "rel": float(z.get("rel", 0.25)), "vol": float(z.get("vol", 0.5)) or 0.5,
           "s": [e[0] for e in lg], "b": [e[1] for e in lg], "g": [e[2] for e in lg]}


def befehle_spielweise(projekt):
    """alles, was sich beim Umschalten von Spielmethode oder zweiter Stimme ändert (der Kern übernimmt es am Phrasenende)"""
    yield from befehle_zweit(projekt)
    yield from befehle_extra(projekt)
    for m in range(NPAT):
        yield from befehle_lang(projekt, m, gleich=False)


def speichern(pfad, projekt):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad + ".neu", "w", encoding="utf-8") as f:
        json.dump(_packen(projekt), f, ensure_ascii=False, separators=(",", ":"))
        f.flush()
        os.fsync(f.fileno())
    os.replace(pfad + ".neu", pfad)


def laden(pfad):
    """→ Projekt. Lässt sich die Datei nicht lesen oder ist sie beschädigt: OSError oder ValueError – nie etwas anderes."""
    with open(pfad, encoding="utf-8") as f:
        roh = json.load(f)
    try:
        p = _entpacken(roh)
        for _ in befehle(p):                           # Probe: lässt sich alles an die Ton-Maschine schicken und wieder speichern?
            pass
        _packen(p)
    except ValueError:
        raise
    except Exception as e:                             # (AttributeError, TypeError, struct.error … – alles heißt: beschädigt)
        raise ValueError(f"Projekt-Datei beschädigt ({type(e).__name__}: {e})")
    return p


def projekte(ordner):
    """[(name, pfad, zeit)] – neueste zuerst"""
    raus = []
    try:
        for f in os.listdir(ordner):
            if f.endswith(".json") and not f.startswith("."):
                p = os.path.join(ordner, f)
                raus.append((f[:-5], p, os.path.getmtime(p)))
    except OSError:
        pass
    return sorted(raus, key=lambda x: -x[2])


def freier_name(ordner, basis, ausser=()):
    """ausser: Namen, die schon vergeben, aber vielleicht noch nicht auf der Karte sind (der Schreib-Faden ist unterwegs)"""
    vorhanden = {n for n, _, _ in projekte(ordner)} | set(ausser)
    for i in range(1, 1000):
        n = f"{basis} {i}"
        if n not in vorhanden:
            return n
    return f"{basis} {int(time.time())}"


# ---------------------------------------------------------------------------------------------------------
# Projekt → Befehle für die Ton-Maschine
# ---------------------------------------------------------------------------------------------------------
def befehle_spur(projekt, t):
    for k, v in projekt["spuren"][t]["p"].items():
        if k in PI:
            yield {"c": "p", "t": t, "k": PI[k], "v": float(v)}


# Aufgezeichnete Regler-Bewegungen: muster["auto"] = {"p:5:cut": {"3": 0.42, …}, "g:filter": {…}}  (Schritt → Wert)
AUTO_NICHT = {"bpm", "midich", "typ", "sample", "mute", "folgt", "keyref", "fx2_art", "grund", "tief", "dly_art"}


def auto_ziel(key):
    """„p:5:cut“ → ("p", 5, Regler-Nr) · „g:filter“ → ("g", Regler-Nr) · sonst None"""
    t = str(key).split(":")
    if t[0] == "p" and len(t) == 3 and t[1].isdigit() and int(t[1]) < NT and t[2] in PI and t[2] not in AUTO_NICHT:
        return ("p", int(t[1]), PI[t[2]])
    if t[0] == "g" and len(t) == 2 and t[1] in GLOBAL_REGLER and t[1] not in AUTO_NICHT:
        return ("g", GI[t[1]])
    return None


def auto_name(key):
    t = key.split(":")
    return SPUR_REGLER.get(t[2], (t[2],))[0] if t[0] == "p" else GLOBAL_REGLER[t[1]][0]


def befehle_auto(projekt, m, key=None):
    mu = projekt["muster"][m]
    if key is None:
        yield {"c": "auto_leer", "m": m}
    for k, werte in (mu.get("auto") or {}).items():
        if key is not None and k != key:
            continue
        z = auto_ziel(k)
        if z:
            yield {"c": "auto", "m": m, "z": list(z), "d": [werte.get(str(i)) for i in range(NSTEP)]}
    if key is not None and key not in (mu.get("auto") or {}) and auto_ziel(key):
        yield {"c": "auto", "m": m, "z": list(auto_ziel(key)), "d": None}


def befehle_muster(projekt, m, spuren=None):
    mu = projekt["muster"][m]
    if spuren is None:
        yield from befehle_auto(projekt, m)
    yield {"c": "len", "m": m, "v": int(mu["len"])}
    for t in (range(NT) if spuren is None else spuren):
        yield {"c": "tlen", "m": m, "t": t, "v": int(mu["tlen"][t])}
        yield {"c": "schritte", "m": m, "t": t, "d": muster_bytes(mu, t).hex()}
    if spuren is None or 5 in spuren:
        yield from befehle_lang(projekt, m)


def skala_maske(projekt):
    return sum(1 << (s % 12) for s in (SKALEN.get(projekt.get("skala")) or SKALEN["Moll"]))


def befehle_akkorde(projekt):
    ak = projekt.get("akkorde") or {"stufen": [0] * 8, "n": 1, "schritte": 16}
    yield {"c": "g", "k": "scale", "v": float(skala_maske(projekt))}
    yield {"c": "g", "k": "folge_n", "v": float(ak["n"])}
    yield {"c": "g", "k": "folge_steps", "v": float(ak["schritte"])}
    for i in range(8):
        yield {"c": "g", "k": f"f{i}", "v": float(ak["stufen"][i])}


def akkord_name(projekt, i):
    ak = projekt["akkorde"]
    return NOTEN[(int(projekt.get("grundton", 0)) + ak["stufen"][i]) % 12]


def befehle_global(projekt):
    yield from befehle_akkorde(projekt)
    for k, v in projekt["g"].items():
        if k == "dly_time":
            v = DLY_ZEITEN[int(max(0, min(len(DLY_ZEITEN) - 1, v)))][0]
        yield {"c": "g", "k": k, "v": float(v)}
    yield {"c": "g", "k": "root", "v": float(grundton_midi(projekt))}


def befehle(projekt):
    yield from befehle_global(projekt)
    yield from befehle_zweit(projekt)
    yield from befehle_extra(projekt, maske=0)
    for t in range(NT):
        yield from befehle_spur(projekt, t)
    for m in range(NPAT):
        yield from befehle_muster(projekt, m)

# Stile, die beim zwei Takte langen Aufbau bleiben (ab 1.93). In Dubstep ist der Aufbau fast leer – zwei Snare-Schläge, ein
# paar Hi-Hats, kein Bass, keine Kick. Vier Takte davon heben den **Anteil** des Präsenz-Bands an der Gesamtenergie um gut ein
# dB (werkzeug/abgleich.py misst Anteile, nicht Pegel – darum hilft kein Leisermachen), und Dubsteps Korridor ist eng:
# höchstens −14,75 dB. Über sechs Saaten gemessen lag der Stil mit vier Takten durchweg 1 bis 1,5 dB darüber.
# Gemeldet hatte der Nutzer den doppelten Aufbaumoment für Tekk, Dark Psy und Psycore – dort gilt der vier Takte lange Aufbau.
AUFBAU_VIER_AUS = ("Dubstep",)
