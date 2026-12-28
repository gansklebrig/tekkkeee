# -*- coding: utf-8 -*-
"""
Tekk-Maschine – der Würfel: baut aus Stil + Saat einen kompletten, tanzbaren Track (Klänge und vier Muster).

  A  Intro · Haupt · Voll · Break                 die vier Grundmuster
  B  Haupt 2 · Haupt 3 · Voll 2 · Voll 3          andere Kick-/Hat-/Bass-Figuren, neue Acid-Linien
  C  Gipfel · Aufbau · Nackt · Outro              alles drauf · Snare-Wirbel mit Filterfahrt · nur Kick/Bass/Hat · Ausklang
  D  frei                                         für eigene Kopien und Variationen

Gleiche Saat = gleicher Track. Jede Spur lässt sich einzeln neu würfeln (spur_wuerfeln).
"""
import collections
import math
import os
import random

import charakter as ch_mod
try:
    import gedaechtnis                    # Gedächtnis der letzten Würfe (ab 1.59) – der Würfel liest es nur
except ImportError:                      # pragma: no cover (ältere Handy-Fassung ohne die Datei)
    gedaechtnis = None
import geschmack
import json
import klang
import modell
try:                                     # die Melodie-Engine (ab 1.29) – fehlt sie (ältere Handy-Fassung ohne melodie.py), bleiben die alten Melodien
    import melodie as melodie_engine
except ImportError:                      # pragma: no cover
    melodie_engine = None
try:
    import dub
except ImportError:                      # (Handy-Fassung, solange dub.py dort noch nicht in der Dateiliste steht: Dub würfelt dann als Dub-Techno)
    dub = None
try:
    import schliff                       # Feinschliff (ab 1.39): Mischregeln aus dem Mess-Abgleich als letzter Schritt des Würfels
except ImportError:                      # pragma: no cover
    schliff = None
try:
    import ueberraschung                 # Überraschungen (ab 1.59): ein seltenes, gut gebautes Ereignis je Wurf
except ImportError:                      # pragma: no cover (ältere Handy-Fassung ohne die Datei)
    ueberraschung = None
try:
    import bogen                         # lange Bögen und zweite Stimme (ab 1.44): letzter Schritt des Würfels – ändert am Track sonst nichts
    import zweit
except ImportError:                      # pragma: no cover (Handy-Fassung, solange die Dateien dort noch nicht in der Liste stehen)
    bogen = zweit = None
try:
    import extra                         # die Extra-Spuren (ab 1.101): allerletzter Schritt des Würfels, eigener Würfel
except ImportError:                      # pragma: no cover
    extra = None
try:
    import effekte                       # die mitgewürfelten Effekte (ab 1.102): ein Plan je Liedteil, eigener Würfel
except ImportError:                      # pragma: no cover
    effekte = None
try:
    import komposition                   # Motiv, Signatur-Moment und B-Teil (ab 1.104)
except ImportError:                      # pragma: no cover
    komposition = None
try:
    import verlauf                       # der Melodie-Verlauf: jeder Liedteil bekommt eigene Bögen (ab 1.105)
except ImportError:                      # pragma: no cover
    verlauf = None
try:
    import bassbogen                     # der Bass-Bogen (ab 1.67): die Bassfigur entwickelt sich über die Teile des Lieds
except ImportError:                      # pragma: no cover (ältere Handy-Fassung ohne die Datei)
    bassbogen = None
try:
    import textur                        # die Textur-Schicht (ab 1.67): eine Schicht, die nie stehen bleibt
except ImportError:                      # pragma: no cover
    textur = None
from modell import (NT, P_STANDARD, G_STANDARD, SKALEN, ROLLE, ketten_durchlaeufe, leeres_muster, muster_leer, neues_projekt, schritt)

STILE = {
    "Tekk": dict(bpm=(166, 176), swing=0.0, bass_anders=("off",), kick=["kick/Tekk Hart", "kick/Bounce", "kick/Rumpel"], kickdrive=0.12, kickdecay=0.5,
                 bass="huepf", acid=0.7, stab=0.6, snare="back", hat="off", hall=0.5, zerre=0.15),
    # Hardtekk: harte, gerade Kick, Clap auf Zwei und Vier, Off-Beat-Bass, eine Lead-Figur, die sich wiederholt – keine Zufallsteile
    "Hardtekk": dict(bpm=(180, 192), swing=0.0, bass_anders=("off",), kick=["kick/Säge", "kick/Tekk Hart"], kickdrive=0.3, kickdecay=0.55,
                     bass="huepf", acid=0.5, stab=0.25, snare="back", hat="16", hall=0.35, zerre=0.3),
    # Techno: gerade, trocken, hypnotisch – Clap auf Zwei und Vier, offene Hat auf dem „und“, ein tiefer Off-Beat-Bass („Rumpeln“),
    # eine kurze Sequenz statt einer quietschenden Acid-Linie
    "Techno": dict(bpm=(128, 136), swing=0.04, kick=["kick/Rund", "kick/Punch", "kick/Rumpel"], kickdrive=0.1,
                   bass="rumpel", bass_anders=("off", "rumpel"), acid=0.4, stab=0.8, snare="back", hat="off", hall=0.6, zerre=0.08),
    # Acid: die 303-Linie ist Pflicht (Synth mit Resonanz, Gleiten, Akzenten) – kein Instrument nimmt ihr den Platz
    "Acid": dict(bpm=(136, 144), swing=0.06, kick=["kick/Punch", "kick/Rund"], kickdrive=0.15,
                 bass="off", bass_anders=("huepf", "tief"), acid=1.0, stab=0.3, snare="back", hat="16", hall=0.45, zerre=0.12),
    # Psy-Bounce: der Bass hüpft „K–BB“ (zwei Sechzehntel nach jeder Kick, das zweite oft eine Oktave höher), Psy-Effekt auf der Linie
    "Psy-Bounce": dict(bpm=(146, 152), swing=0.0, kick=["kick/Punch", "kick/Bounce"], kickdrive=0.1,
                       bass="bounce", bass_anders=("bounce",), acid=0.6, stab=0.4, snare="back", hat="off", hall=0.5, zerre=0.1),
    "Ambient-Techno": dict(bpm=(112, 124), swing=0.08, kick=["kick/Weich", "kick/Rund"], kickdrive=0.0,
                           bass="tief", acid=0.3, stab=1.0, snare="rim", hat="off", hall=0.9, zerre=0.0),
    # Psytrance: hell und treibend (Moll, Dorisch, auch Phrygisch) – das Dunkle gehört dem Dark Psy
    "Psytrance": dict(bpm=(140, 146), bass_formen=("kbbb", "kbbb", "treiber", "phrase"), swing=0.0, kick=[], kickdrive=0.05, bass="roll", acid=0.8, stab=0.2, snare="back", hat="off",
                      hall=0.6, zerre=0.08, psy=1),
    "Dark Psy": dict(bpm=(150, 164), bass_formen=("kbbb", "kbbb", "treiber", "phrase"), swing=0.0, kick=[], kickdrive=0.1, bass="roll", acid=0.7, stab=0.2, snare="rim", hat="off",
                     hall=0.75, zerre=0.14, psy=2),
    # Hi-Tech: hell, zappelig, verspielt – Laser, Zwitschern, Stotter-Leads über kurzen, klickenden Kicks
    "Hi-Tech": dict(bpm=(178, 198), swing=0.0, kick=[], kickdrive=0.15, bass="roll", acid=1.0, stab=0.2, snare="off", hat="16",
                    hall=0.45, zerre=0.2, psy=3),
    # Psycore: finster und schnell, aber nicht überladen – unten rast der Beat, darüber trägt eine ruhige, weite Melodie.
    # Nur der Gipfel ist dicht (rasender Lauf); Becken und Effekte halten sich zurück
    "Psycore": dict(bpm=(200, 228), swing=0.0, bass_formen=("kbbb", "kbbb", "treiber", "phrase"), kick=[], kickdrive=0.22, bass="roll", acid=0.9, stab=0.2, snare="back", hat="off",
                    hall=0.75, zerre=0.22, psy=4),
}
# die ruhigen: echte Instrumente statt Acid-Linie, weiche Trommeln, viel Raum
STILE.update({
    "Downtempo": dict(bpm=(84, 104), swing=0.14, kick=[], kickdrive=0.0, bass="dub", acid=0.6, stab=1.0, snare="weich", hat="locker",
                      hall=0.55, zerre=0.0, ruhig=1),
    "Dub": dict(bpm=(124, 150), swing=0.1, kick=[], kickdrive=0.0, bass="dub", acid=0.5, stab=1.0, snare="onedrop", hat="locker",
                hall=0.85, zerre=0.0, ruhig=2),
    "Dub-Techno": dict(bpm=(114, 124), swing=0.06, kick=[], kickdrive=0.0, bass="tief", acid=0.4, stab=1.0, snare="rim", hat="off",
                       hall=0.95, zerre=0.0, ruhig=3),
})
# die Wellen: Achtziger-Trommeln mit Gate-Hall, Achtel-Bass, Arpeggio oder klagende Melodie, breite Flächen
STILE.update({
    "Synthwave": dict(bpm=(86, 108), swing=0.0, kick=[], kickdrive=0.05, bass="welle", acid=0.8, stab=1.0, snare="gate", hat="acht",
                      hall=0.8, zerre=0.03, welle=1),
    # bass_anders=("tief",): Ohne diese Angabe nimmt die Bauart „Anderer Bass“ aus dem Rückfall (roll/off/huepf) – und „huepf“
    # wie „off“ würfeln ihrerseits die Form „oktav“. Damit sprang der Bass in Oktaven, und genau das verbietet das Genre
    # (genres.py: „Oktav-Hüpfer im Bass – das ist Synthwave“). „tief“ dagegen passt zu Darkwave: tief und lang statt Hüpfer.
    "Darkwave": dict(bpm=(112, 132), swing=0.0, kick=[], kickdrive=0.08, bass="welle2", bass_anders=("tief",), acid=0.5, stab=1.0,
                     snare="gate", hat="acht", hall=0.9, zerre=0.1, welle=2),
})
# Hip-Hop: drei Spielarten, gewürfelt – Boom Bap (staubige Trommeln, Swing, gechoppte Akkorde), Lo-Fi (weich, langsam, Knistern,
# E-Piano-Akkorde), Trap (halbes Tempo, 808-Bass, Hat-Wirbel, Glocken-Melodie)
STILE.update({
    "Hip-Hop": dict(bpm=(84, 96), swing=0.16, kick=[], kickdrive=0.0, bass="hiphop", acid=0.5, stab=1.0, snare="back", hat="off",
                    hall=0.45, zerre=0.05, hiphop=1),
})
HIPHOP_ARTEN = [("Boom Bap", 45), ("Lo-Fi", 30), ("Trap", 25)]
# Bassmusik – gebaut wie Hip-Hop (wenige, kräftige Spuren), aber mit eigenen Trommeln und dem Wobble-Bass:
#   Dubstep     140, halbes Tempo (Snare auf der Drei), der Bass wobbelt in wechselnden Raten, Riser und Impacts
#   Glitch-Hop  100–112, Hip-Hop-Groove mit Stotter-Wirbeln, Blips und einem sprechenden, hüpfenden Bass
STILE.update({
    "Dubstep": dict(bpm=(138, 142), swing=0.0, kick=[], kickdrive=0.1, bass="hiphop", acid=0.5, stab=1.0, snare="back", hat="off",
                    hall=0.55, zerre=0.12, hiphop=2),
    "Glitch-Hop": dict(bpm=(100, 112), swing=0.08, kick=[], kickdrive=0.05, bass="hiphop", acid=0.5, stab=1.0, snare="back", hat="off",
                       hall=0.45, zerre=0.08, hiphop=3),
})
BASSMUSIK = {2: "Dubstep", 3: "Glitch-Hop"}
# ---------------------------------------------------------------------------------------------------------
# Die Leitern je Stil (ab 1.66)
# ---------------------------------------------------------------------------------------------------------
# Bis 1.65 stand je Stil eine Liste mit doppelten Einträgen („Moll“, „Moll“, „Phrygisch“ …) – das war eine Gewichtung mit
# versteckter Rechnung, und zwei dort genannte Leitern (Mixolydisch) gab es gar nicht, sie fielen still weg. Jetzt steht je
# Stil-Familie eine Gewichtstabelle, und ein Stil weicht davon einzeln ab.
#
#   Dark Psy, Psycore und Hi-Tech leben von Phrygisch, Phrygisch-Dominant (Hijaz) und Harmonisch Moll: die übermäßige Sekunde
#   darin ist der Klang des Genres. Doppelharmonisch hat gleich zwei davon – die finsterste Farbe, die noch singbar ist.
#   Lokrisch (verminderte Quinte, kein tragender Grundton-Akkord) ist überall selten und gehört den härtesten Stilen.
#   Ganzton schwebt ohne Grundton-Zug: ein Farbtupfer für Psy und die Flächen, nie die Hauptfarbe.
#   Psytrance bleibt hell (GENRES.md: „das Dunkle gehört dem Dark Psy“), die ruhigen Stile und Synthwave bleiben bei Moll und
#   Dorisch, Dub lebt von Moll und Dorisch.
LEITER_FAMILIE = {
    "tekk":   {"Moll": 32, "Phrygisch": 25, "Harmonisch": 14, "Dorisch": 14, "Hijaz": 10, "Doppelharmonisch": 5},
    # Techno und Acid kennen kein Phrygisch-Dominant: die Handpan-Prüfung rechnet fest damit, dass Hijaz dort zu Phrygisch
    # wird (tests/tonart_handpan_test.py) – hypnotisches Moll ist die Handschrift, nicht die übermäßige Sekunde.
    "techno": {"Moll": 36, "Phrygisch": 24, "Dorisch": 21, "Harmonisch": 13, "Ganzton": 6},
    "psy":    {"Phrygisch": 25, "Harmonisch": 19, "Hijaz": 18, "Moll": 15, "Doppelharmonisch": 10, "Dorisch": 7, "Ganzton": 3, "Lokrisch": 3},
    # Psycore: die übermäßige Sekunde ist hier alles. Ganzton (kein Leitton, kein Zug) steht nicht drin – gemessen war es dort
    # auch die am wenigsten eingängige Leiter (0,855 gegen 0,89 im Schnitt).
    "core":   {"Phrygisch": 26, "Harmonisch": 23, "Hijaz": 19, "Moll": 13, "Doppelharmonisch": 13, "Lokrisch": 6},
    "ruhig":  {"Moll": 35, "Dorisch": 30, "Dur": 12, "Mixolydisch": 7, "Phrygisch": 9, "Harmonisch": 5, "Ganzton": 2},
    # Dub braucht einen Moll-Dreiklang auf dem Grundton: der Skank ist einer (dub.skank_ton). Dur und Mixolydisch gehören
    # deshalb nicht hierher, ebenso wenig Phrygisch-Dominant (Hijaz) – über einem Dur-Grundton klingt kein Riddim.
    "dub":    {"Moll": 36, "Dorisch": 30, "Phrygisch": 20, "Harmonisch": 14},
    "welle":  {"Moll": 38, "Dorisch": 23, "Dur": 22, "Mixolydisch": 14, "Phrygisch": 3},
    "hiphop": {"Moll": 34, "Dorisch": 21, "Phrygisch": 18, "Harmonisch": 16, "Mixolydisch": 11},
}
# Abweichungen einzelner Stile von ihrer Familie (ganze Tabelle, damit man sie auf einen Blick liest)
LEITER_STIL = {
    # hell und treibend – das Dunkle gehört dem Dark Psy (genres.py)
    "Psytrance":   {"Moll": 29, "Dorisch": 20, "Phrygisch": 20, "Harmonisch": 14, "Hijaz": 9, "Ganzton": 5, "Doppelharmonisch": 3},
    # die finsterste Handschrift: nur Leitern mit kleiner Sekunde oder übermäßiger Sekunde. Moll und Dorisch sind hier verboten
    # (genres.py: „dunkle Tonleiter“ ist Pflicht), Dur erst recht.
    "Dark Psy":    {"Phrygisch": 30, "Hijaz": 23, "Harmonisch": 21, "Doppelharmonisch": 17, "Lokrisch": 9},
    # zappelig und hell, aber mit derselben Würze
    "Hi-Tech":     {"Phrygisch": 26, "Hijaz": 21, "Harmonisch": 17, "Moll": 14, "Doppelharmonisch": 9, "Dorisch": 6, "Ganzton": 4, "Lokrisch": 3},
    # hüpfend und freundlich – zwischen Tekk und Psy
    "Psy-Bounce":  {"Moll": 30, "Phrygisch": 22, "Dorisch": 16, "Harmonisch": 14, "Hijaz": 11, "Doppelharmonisch": 4, "Ganzton": 3},
    # die 303 braucht wenige Töne und viel Grundton
    "Acid":        {"Moll": 38, "Phrygisch": 27, "Dorisch": 17, "Harmonisch": 13, "Ganzton": 5},
    # hart und finster – hier darf auch Lokrisch stehen
    "Hardtekk":    {"Moll": 30, "Phrygisch": 26, "Harmonisch": 16, "Hijaz": 11, "Dorisch": 9, "Doppelharmonisch": 5, "Lokrisch": 3},
    # Achtziger-Pop-Moll, selten Dur – nichts Dunkles (genres.py: dunkle Leiter wäre Darkwave)
    "Synthwave":   {"Moll": 42, "Dorisch": 23, "Dur": 23, "Mixolydisch": 12},
    # die dunkle Schwester: klagend, mit Leitton – „Moll oder dunkler“ ist Pflicht
    "Darkwave":    {"Moll": 32, "Harmonisch": 22, "Phrygisch": 22, "Hijaz": 14, "Doppelharmonisch": 10},
    # viel Raum, wenig Spannung
    "Ambient-Techno": {"Moll": 33, "Dorisch": 29, "Dur": 11, "Mixolydisch": 10, "Phrygisch": 8, "Ganzton": 4},
    # tief und hypnotisch – kein Dur, der Stil kennt keine Auflösung
    "Dub-Techno":  {"Moll": 37, "Dorisch": 31, "Phrygisch": 17, "Harmonisch": 10, "Ganzton": 5},
    # Wobble und 808 mögen die harte Farbe
    "Dubstep":     {"Moll": 30, "Phrygisch": 23, "Harmonisch": 17, "Dorisch": 13, "Hijaz": 8, "Doppelharmonisch": 6, "Lokrisch": 4},
}

STIL_NAMEN = list(STILE)
MUSTER_TITEL = ["Intro", "Haupt", "Voll", "Break", "Haupt 2", "Haupt 3", "Voll 2", "Voll 3", "Gipfel", "Aufbau", "Nackt", "Outro", "Aufbau 2"]
TAKT = 16
L = 32                                   # zwei Takte je Muster


def euklid(k, n, rot=0):
    m = [(i * k) % n < k for i in range(n)]
    return [m[(i + rot) % n] for i in range(n)]


def _grad(skala, stufe):
    st = SKALEN[skala]
    return (stufe // len(st)) * 12 + st[stufe % len(st)]


def _setze(m, spur, pos, **k):
    if 0 <= pos < 64:
        m["spuren"][spur][pos] = schritt(**k)


# ---------------------------------------------------------------------------------------------------------
# einzelne Spuren (jeweils für L Schritte) – geben {pos: schritt} zurück
# ---------------------------------------------------------------------------------------------------------
def kick(r, stil, voll=True):
    s = {}
    ruhig = STILE.get(stil, {}).get("ruhig", 0)
    if ruhig == 1:                                     # Downtempo: die Eins, dann versetzt – nie stur durch
        v = r.choice([[0, 10], [0, 7, 10], [0, 6], [0, 10, 11], [0, 3, 10], [0, 8, 10]])
        w = r.choice([v, v, [0, 7], [0, 10, 14]])
        return {**{i: schritt(vel=118 if i == 0 else 98) for i in v}, **{16 + i: schritt(vel=114 if i == 0 else 96) for i in w}}
    if ruhig == 2:                                     # Dub: „One Drop“ (Kick erst auf der Drei) oder „Steppers“ (jede Viertel)
        art = r.choice(["onedrop", "onedrop", "steppers", "rockers"])
        if art == "steppers":
            return {i: schritt(vel=112 if i % 16 == 0 else 104) for i in range(0, L, 4)}
        if art == "rockers":
            return {i: schritt(vel=116 if i % 16 == 0 else 104) for i in (0, 8, 16, 24, 30)}
        return {8: schritt(vel=118), 24: schritt(vel=118), **({30: schritt(vel=84, prob=60)} if r.random() < 0.4 else {})}
    if ruhig == 3:
        return {**{i: schritt(vel=112 if i % 16 == 0 else 106) for i in range(0, L, 4)}, **({L - 2: schritt(vel=84)} if r.random() < 0.3 else {})}
    for i in range(0, L, 4):
        s[i] = schritt(vel=120 if i % 16 == 0 else 112)
    psy_ = STILE.get(stil, {}).get("psy", 0)
    if psy_:                                           # Psy: die Kick bleibt stur (der Bass füllt die Lücken) – höchstens ein Vorschlag am Ende
        art = r.choice(["glatt", "glatt", "glatt", "ende"])
    elif stil == "Hardtekk":                           # Hardtekk stampft gerade durch – nur am Ende der Phrase ein Vorschlag
        art = r.choice(["glatt", "glatt", "glatt", "ende", "luecke"])
    elif stil == "Tekk":                               # Tekk hüpft: nie ganz gerade (der Hardtekk stampft gerade)
        art = r.choice(["ende", "doppel", "huepf", "huepf", "synkope", "stolper"])
    else:
        art = r.choice(["glatt", "glatt", "ende", "synkope", "vorschlag", "luecke"])
    if art in ("ende", "huepf"):
        s[L - 2] = schritt(vel=96)
    if art == "doppel":
        s[L - 3] = schritt(vel=90)
        s[L - 1] = schritt(vel=100)
    if art == "huepf":
        s[TAKT - 2] = schritt(vel=92)
        s[10] = schritt(vel=88) if r.random() < 0.5 else None
    if art == "synkope":                               # ein leiser Schlag zwischen den Vierteln, in beiden Takten an derselben Stelle
        p_ = r.choice([3, 7, 10, 11, 14])
        s[p_] = schritt(vel=86)
        s[TAKT + p_] = schritt(vel=86, prob=r.choice([100, 70]))
    if art == "vorschlag":                             # kurzer Vorschlag vor der Eins des zweiten Takts
        s[TAKT - 1] = schritt(vel=84)
        if r.random() < 0.5:
            s[L - 1] = schritt(vel=88)
    if art == "stolper":                               # Takt 2 endet mit drei schnellen Schlägen
        for p_, v_ in ((L - 4, 112), (L - 3, 88), (L - 2, 96), (L - 1, 104)):
            s[p_] = schritt(vel=v_)
    if art == "luecke":                                # die letzte Viertel fehlt – Luft vor der nächsten Eins
        s.pop(L - 4, None)
        if r.random() < 0.5:
            s[L - 2] = schritt(vel=92)
    return {k: v for k, v in s.items() if v}


def snare(r, art):
    s = {}
    if art == "weich":                                 # Downtempo: Zwei und Vier, dazu leise Geisternoten
        for i in (4, 12, 20, 28):
            s[i] = schritt(vel=116)
        for i in r.sample([7, 9, 15, 23, 25, 31], r.randint(1, 3)):
            s[i] = schritt(vel=r.choice([44, 52, 60]), prob=r.choice([100, 70]))
        return s
    if art == "onedrop":                               # Dub: Rimshot mit der Kick auf der Drei, kleine Antworten dazwischen
        for i in (8, 24):
            s[i] = schritt(vel=108)
        for i in r.sample([3, 6, 14, 19, 22, 27, 30], r.randint(1, 3)):
            s[i] = schritt(vel=r.choice([56, 68]), prob=r.choice([100, 75, 60]))
        return s
    if art == "gate":                                  # Achtziger: schwer auf Zwei und Vier, sonst Ruhe
        form = r.choice(["gerade", "gerade", "nachschlag", "vier", "doppel"])
        for i in (4, 12, 20, 28):
            s[i] = schritt(vel=120)
        if form == "nachschlag":                           # leiser Schlag auf der „und“ nach der Vier
            s[14], s[30] = schritt(vel=76, prob=80), schritt(vel=84)
        elif form == "vier":                               # nur die Vier – halbes Tempo-Gefühl
            s.pop(4, None)
            s.pop(20, None)
        elif form == "doppel":
            s[27] = schritt(vel=88)
        elif r.random() < 0.3:
            s[L - 1] = schritt(vel=80, prob=60)
        return s
    if art == "off":                                   # Hardtekk: Snare hüpft auf den Off-Beats
        form = r.choice(["alle", "alle", "jede2", "wirbel", "paar"])
        for i in range(2, L, 4):
            if form == "jede2" and i % 8 == 2:
                continue                               # nur jeder zweite Off-Beat – luftiger
            s[i] = schritt(vel=100 if i % 8 == 2 else 112)
        if form == "wirbel":
            s[L - 3], s[L - 1] = schritt(vel=80), schritt(vel=96)
        if form == "paar":                             # ein Nachschlag hinter jedem zweiten Off-Beat
            for i in (7, 23):
                s[i] = schritt(vel=72, prob=80)
    elif art == "rim":
        for i in (4, 12, 20, 28):
            s[i] = schritt(vel=84)
        s[r.choice([7, 10, 15])] = schritt(vel=60, prob=60)
    else:
        form = r.choice(["gerade", "gerade", "geist", "spaet", "doppel", "halb"])
        for i in (4, 12, 20, 28):
            s[i] = schritt(vel=112)
        if form == "gerade":
            if r.random() < 0.7:
                s[L - 1] = schritt(vel=72, prob=70)
            if r.random() < 0.4:
                s[15] = schritt(vel=64, prob=50)
        elif form == "geist":                          # leise Geisternoten um die Schläge herum
            for i in r.sample([3, 7, 9, 15, 19, 23, 25, 31], r.randint(2, 4)):
                s[i] = schritt(vel=r.choice([44, 52, 60]), prob=r.choice([100, 75]))
        elif form == "spaet":                          # im zweiten Takt kommt der letzte Schlag ein Sechzehntel später
            s.pop(28, None)
            s[29] = schritt(vel=108)
            s[L - 1] = schritt(vel=76)
        elif form == "doppel":                         # Doppelschlag auf der Vier
            for i in (13, 29):
                s[i] = schritt(vel=84, prob=85)
        elif form == "halb":                           # nur die Vier trägt – die Zwei ist leise
            for i in (4, 20):
                s[i] = schritt(vel=70)
    return s


def hat(r, art):
    s = {}
    if art == "locker":                                # Achtel mit Betonung, ab und zu ein Sechzehntel dazwischen
        betont = r.choice([0, 2])
        for i in range(0, L, 2):
            s[i] = schritt(vel=(96 if i % 4 == betont else 66) + r.choice([-6, 0, 6]))
        for i in r.sample([3, 7, 11, 15, 19, 23, 27, 31], r.randint(0, 3)):
            s[i] = schritt(vel=48, prob=70)
        return s
    if art == "acht":                                  # gerade Achtel, die „und“ betont; manchmal Sechzehntel dazwischen
        form = r.choice(["achtel", "achtel", "voll", "off", "trab", "luft"])
        for i in range(L):
            if form == "off":                              # nur die „und“
                if i % 4 == 2:
                    s[i] = schritt(vel=100)
            elif form == "trab":                           # Achtel plus ein Sechzehntel vor jeder Zwei und Vier
                if i % 2 == 0 or i % 8 == 3:
                    s[i] = schritt(vel=100 if i % 4 == 2 else (56 if i % 2 else 78))
            elif i % 2 == 0:
                if not (form == "luft" and i % 16 == 0):   # „luft“: die Eins bleibt frei
                    s[i] = schritt(vel=100 if i % 4 == 2 else 78)
            elif form == "voll":
                s[i] = schritt(vel=50)
        return s
    if art == "16":
        form = r.choice(["voll", "voll", "betont3", "luecke", "galopp", "welle"])
        betonung = {"voll": [96, 56, 84, 60], "betont3": [70, 56, 104, 60], "luecke": [96, 0, 84, 60], "galopp": [0, 0, 100, 76], "welle": [60, 76, 96, 76]}[form]
        for i in range(L):
            v = betonung[i % 4]
            if v:
                s[i] = schritt(vel=v, prob=100 if i % 2 == 0 else 85, ratch=2 if (i % 16 == 15 and r.random() < 0.6) else 1)
    else:
        form = r.choice(["off", "off", "off-paar", "achtel", "kette", "trab"])
        if form == "achtel":                           # gerade Achtel, die „und“ lauter
            for i in range(0, L, 2):
                s[i] = schritt(vel=104 if i % 4 == 2 else 62)
        elif form == "kette":                          # Off-Beat plus das Sechzehntel danach: „ts-t“
            for i in range(2, L, 4):
                s[i] = schritt(vel=104)
                s[i + 1] = schritt(vel=60, prob=85)
        elif form == "trab":                           # drei Schläge je Viertel, die Eins bleibt frei
            for i in range(L):
                if i % 4:
                    s[i] = schritt(vel=[0, 62, 104, 74][i % 4])
        else:
            for i in range(2, L, 4):
                s[i] = schritt(vel=104)
            if form == "off-paar":                     # jeder zweite Off-Beat doppelt
                for i in range(6, L, 8):
                    s[i - 1] = schritt(vel=58)
            for i in r.sample([1, 3, 5, 7, 9, 11, 13, 15], r.randint(1, 3)):
                s[i] = schritt(vel=52, prob=75)
                s[i + 16] = schritt(vel=52, prob=75)
        if r.random() < 0.5:
            s[L - 2] = schritt(vel=90, ratch=3)
    return s


def offen(r, art):
    s = {}
    if art == "16":                                    # zu durchlaufenden Hats: offene Hat auf dem Off-Beat – in wechselnden Formen
        form = r.choice(["alle", "alle", "jede2", "ende", "versetzt", "paar"])
        for i in range(2, L, 4):
            if form == "jede2" and i % 8 == 2:
                continue
            if form == "ende" and i % 16 != 14:
                continue
            s[i + (1 if (form == "versetzt" and i % 16 == 10) else 0)] = schritt(vel=96)
        if form == "paar":
            for i in (15, 31):
                s[i] = schritt(vel=70, prob=80)
    else:
        # zwei verschiedene Takte: der zweite ist der erste, gedreht oder mit anderer Schlagzahl – das hält die Figur lebendig
        k1 = r.choice([2, 3, 3, 4, 5, 5, 7])
        m1 = euklid(k1, 16, r.randint(0, 7))
        m2 = m1 if r.random() < 0.4 else euklid(r.choice([k1, k1, max(2, k1 - 1), k1 + 1]), 16, r.randint(0, 7))
        laut = r.choice([[64, 76, 88], [56, 64, 100], [80, 88, 96]])
        for i in range(L):
            if (m1 if i < 16 else m2)[i % 16] and i % 4 != 0:
                s[i] = schritt(vel=r.choice(laut), prob=r.choice([100, 100, 70]))
    return s


def bass(r, art, skala, folge, formen=None):
    """folge: Stufe (Halbtöne) je Vierteltakt-Abschnitt (8 Einträge für 2 Takte) · formen: welche Formen der Stil erlaubt"""
    s = {}
    quinte = _grad(skala, 4) - 12
    wendung = r.choice([12, quinte + 12, 12, _grad(skala, 6) - 12])
    form = r.choice(formen or {"huepf": ["huepf", "huepf", "oktav", "doppel", "anlauf", "synkope"], "off": ["glatt", "glatt", "oktav", "lang", "anlauf", "synkope"],
                               "roll": ["kbbb", "kbbb", "galopp", "treiber", "luft", "phrase"], "tief": ["lang", "lang", "zwei", "puls"],
                               "rumpel": ["glatt", "glatt", "nachhall", "synkope"], "bounce": ["bounce", "bounce", "galopp", "oktav"]}.get(art, ["glatt"]))
    for i in range(L):
        ton = folge[i // 4]
        if art == "rumpel":                            # Techno: tiefer Off-Beat-Bass, der nachklingt wie der Hall der Kick („Rumpeln“)
            if i % 4 == 2:
                s[i] = schritt(vel=110, note=ton, laenge=2)
            elif form == "nachhall" and i % 8 == 7:
                s[i] = schritt(vel=72, note=ton, laenge=1)
            elif form == "synkope" and i % 16 == 13:
                s[i] = schritt(vel=86, note=ton + (quinte if i >= 16 else 0), laenge=1)
            continue
        if art == "bounce":                            # Psy-Bounce: K–B–B: nach jeder Kick eine Lücke, dann zwei Bass-Sechzehntel, die hüpfen
            if i % 4 == 2:
                s[i] = schritt(vel=116, note=ton)
            elif i % 4 == 3:
                hoch = 12 if (form == "bounce" and i % 8 == 7) or (form == "oktav" and i % 16 == 15) else 0
                s[i] = schritt(vel=100 if hoch else 94, note=ton + hoch)
            elif form == "galopp" and i % 16 == 13:
                s[i] = schritt(vel=80, note=ton)
            continue
        if art in ("huepf", "off"):                    # auf den Off-Beats – das hüpft mit der Kick
            if i % 4 == 2:
                s[i] = schritt(vel=116, note=ton + (12 if (form == "oktav" and i % 8 == 6) else 0), laenge=2 if form == "lang" else 1)
            elif form == "doppel" and i % 4 == 3:
                s[i] = schritt(vel=92, note=ton)
            elif form == "anlauf" and i % 8 == 1:
                s[i] = schritt(vel=80, note=ton)
            elif form == "synkope" and i % 16 in (5, 13):
                s[i] = schritt(vel=88, note=ton + (quinte if i % 16 == 13 else 0))
            elif art == "huepf" and form == "huepf" and i % 4 == 3 and r.random() < 0.35:
                s[i] = schritt(vel=84, note=ton + 12, laenge=1)
        elif art == "roll":                            # rollender 16tel-Bass, Kick-Schlag bleibt frei
            if i % 4 != 0:
                v_ = {"kbbb": [0, 96, 112, 90], "galopp": [0, 0, 112, 96], "treiber": [0, 104, 84, 112], "luft": [0, 96, 112, 0]}.get(form, [0, 96, 112, 90])[i % 4]
                if form == "phrase" and i % 16 >= 12:  # letzte Viertel jedes Takts: Quinte oder Oktave als kleine Wendung
                    s[i] = schritt(vel=[0, 96, 112, 90][i % 4], note=ton + (wendung if i % 4 != 1 else 0))
                elif v_:
                    s[i] = schritt(vel=v_, note=ton + (12 if (i % 8 == 7 and r.random() < 0.3) else 0))
        elif art in ("welle", "welle2"):
            continue
        elif art == "dub":
            continue
        elif form == "zwei":                           # tief: zwei Töne je Takt, der zweite kommt vorgezogen
            if i % 16 == 0:
                s[i] = schritt(vel=100, note=ton, laenge=8)
            elif i % 16 == 10:
                s[i] = schritt(vel=88, note=ton + (quinte if r.random() < 0.4 else 0), laenge=5)
        elif form == "puls":                           # tief: weiche Achtel
            if i % 2 == 0:
                s[i] = schritt(vel=96 if i % 4 == 0 else 78, note=ton, laenge=2)
        else:                                          # tief und lang
            if i % 8 == 0:
                s[i] = schritt(vel=100, note=ton, laenge=6)
            elif i % 8 == 6 and r.random() < 0.5:
                s[i] = schritt(vel=84, note=ton, laenge=2, slide=1)
    if art in ("welle", "welle2"):                     # Achtel-Bass: stur (Darkwave) oder mit Oktav-Hüpfer und Galopp (Synthwave)
        # Synthwave: der Bass springt in Oktaven, galoppiert, läuft · Darkwave: stur in Achteln wie eine Maschine (Post-Punk)
        fig = r.choice(["oktav", "oktav", "galopp", "oktav2", "332", "lauf"] if art == "welle" else ["stur", "stur", "zug", "atem"])
        q = _grad(skala, 4) - 12
        for i in range(L):
            ton = folge[i // 4]
            if fig == "332":                               # drei – drei – zwei: der Bass tanzt gegen die gerade Kick
                if i % 8 in (0, 3, 6):
                    s[i] = schritt(vel=110 if i % 8 == 0 else 98, note=ton + (12 if (i % 16 == 14 and art == "welle") else 0), laenge=2)
                continue
            if fig == "atem" and i % 16 >= 12:             # die letzte Viertel jedes Takts schweigt
                continue
            if fig == "lauf" and i % 16 >= 12:             # am Taktende ein kleiner Lauf: Terz, Quinte hinauf zur Oktave
                s[i] = schritt(vel=96, note=ton + [0, _grad(skala, 2), _grad(skala, 4), 12][i % 4])
                continue
            if i % 2 == 0:
                hoch = 12 if (fig == "oktav" and i % 4 == 2) or (fig == "oktav2" and i % 8 in (4, 6)) else 0
                if fig == "zug" and i % 16 == 14:
                    hoch = q                               # Quinte von unten als Anlauf in den nächsten Takt
                s[i] = schritt(vel=110 if i % 4 == 0 else 98, note=ton + hoch, laenge=1)
            elif fig == "galopp" and i % 4 == 3:
                s[i] = schritt(vel=88, note=ton)
        return s
    if art == "dub":                                   # wenige, schwere Töne mit Luft dazwischen – Grundton, Quinte, Septime, Oktave
        q, sept, terz = _grad(skala, 4), _grad(skala, 6) - 12, _grad(skala, 2)
        figuren = [[(0, 0, 3), (6, 0, 2), (10, q - 12, 3)], [(0, 0, 2), (3, 0, 1), (6, sept, 2), (10, 0, 3)], [(0, 0, 4), (8, terz, 2), (11, q - 12, 2), (14, 0, 2)],
                   [(0, 0, 2), (4, 12, 1), (6, 0, 2), (12, q - 12, 3)], [(2, 0, 2), (6, 0, 2), (8, sept, 3), (14, q - 12, 2)], [(0, 0, 6), (10, 0, 2), (13, terz, 2)]]
        a = r.choice(figuren)
        b = r.choice([a, a, r.choice(figuren)])
        for takt, fig in enumerate((a, b)):
            for pos, n, ln in fig:
                s[takt * 16 + pos] = schritt(vel=112 if pos == 0 else 98, note=n, laenge=ln)
    return s


# Rhythmus-Haken für Melodien: ein Takt, (Position, Länge) in Sechzehnteln – mit Synkopen (Töne vor dem Schlag, die
# hinüberklingen), wie man sie mitklatscht. Nach Dichte sortiert: luftig · mittel · bewegt
MEL_RHYTHMEN = (
    [[(0, 6), (8, 6)], [(0, 3), (3, 5), (10, 4)], [(2, 2), (4, 8)], [(0, 4), (6, 2), (8, 6)], [(0, 6), (6, 2), (12, 4)], [(3, 3), (6, 6), (14, 2)]],
    [[(0, 2), (3, 3), (6, 2), (8, 6)], [(0, 3), (3, 1), (4, 4), (10, 2), (12, 4)], [(0, 2), (2, 2), (4, 4), (8, 3), (11, 5)],
     [(2, 2), (4, 2), (6, 4), (12, 4)], [(0, 3), (3, 3), (6, 2), (8, 8)], [(0, 2), (4, 2), (6, 4), (10, 2), (12, 4)]],
    [[(0, 2), (2, 1), (3, 3), (6, 2), (8, 2), (10, 2), (12, 4)], [(0, 1), (2, 2), (4, 1), (6, 2), (8, 2), (11, 1), (12, 4)],
     [(0, 2), (3, 1), (4, 2), (6, 2), (8, 3), (11, 3), (14, 2)], [(0, 3), (3, 3), (6, 1), (7, 1), (8, 2), (10, 2), (12, 4)]],
)


def _akkord_stufen(skala):
    """Stufen der Tonleiter, die zum Grundakkord gehören (Grundton, Terz, Quinte) – die Ruhepunkte einer Melodie"""
    st = SKALEN[skala]
    return [i for i, t in enumerate(st) if t % 12 in (0, 3, 4, 7)] or [0]


def _linie(r, skala, anzahl, start, ende=None):
    """Tonhöhen-Bogen: meist Schritte auf der Tonleiter, ab und zu ein Sprung zu einem Akkordton, nie wild hin und her"""
    n = len(SKALEN[skala])
    akk = _akkord_stufen(skala)
    st, out, richtung = start, [start], r.choice([1, 1, -1])
    for i in range(1, anzahl):
        w = r.random()
        if w < 0.62:                                   # Schritt
            st += richtung
        elif w < 0.82:                                 # Sprung zu einem Akkordton in Laufrichtung
            ziele = [a + o for a in akk for o in (-n, 0, n) if 0 < (a + o - st) * richtung <= 4]
            st = min(ziele, key=lambda z: abs(z - st)) if ziele else st + 2 * richtung
            richtung = -richtung                       # nach einem Sprung geht es zurück (wie beim Singen)
        elif w < 0.9:
            pass                                       # Tonwiederholung – sparsam
        else:
            st += 2 * richtung
        if st > n + 3 or st < -2:                      # im singbaren Bereich bleiben: umkehren
            richtung = -richtung
            st = max(-2, min(n + 3, st))
        if r.random() < 0.18:
            richtung = -richtung
        out.append(st)
    if ende is not None:
        out[-1] = ende
    return out


def melodie(r, skala, dichte=0.5):
    """Für echte Instrumente: eine singbare Linie aus einem Rhythmus-Haken (mit Synkopen), der im zweiten Takt wiederkehrt.
    Frage und Antwort: der erste Takt endet offen (Sekunde, Quinte), der zweite kommt nach Hause (Grundton). Die Töne laufen
    meist in Schritten, auf den Schlägen 1 und 3 stehen Akkordtöne – so bleibt sie im Ohr und passt zum Bass."""
    n_st = len(SKALEN[skala])
    akk = _akkord_stufen(skala)
    stufe = 0 if dichte < 0.4 else (1 if dichte < 0.75 else 2)
    if r.random() < 0.25:
        stufe = max(0, min(2, stufe + r.choice([-1, 1])))
    rh = r.choice(MEL_RHYTHMEN[stufe])
    start = r.choice([a for a in akk if a <= 4] or [0]) + (n_st if r.random() < 0.15 else 0)
    offen = r.choice([1, 4 if n_st >= 7 else 3, 1, 4 if n_st >= 7 else 2])
    frage = _linie(r, skala, len(rh), start, ende=offen)
    for i, (pos, _) in enumerate(rh):                   # Schlag 1 und 3: Akkordton (nächster)
        if pos in (0, 8) and i < len(rh) - 1 and frage[i] % n_st not in akk:
            frage[i] = min((a + o for a in akk for o in (-n_st, 0, n_st)), key=lambda z: abs(z - frage[i]))
    antwort = list(frage)
    art = r.random()
    if art < 0.55:                                     # Antwort: gleicher Anfang, anderes Ende – nach Hause
        antwort[-1] = r.choice([0, 0, n_st]) if frage[-1] != 0 else 2
        if len(antwort) >= 3 and r.random() < 0.6:
            antwort[-2] = antwort[-1] + r.choice([1, 1, 2, -1])
    elif art < 0.8:                                    # Sequenz: dieselbe Figur eine Stufe tiefer, Schluss auf dem Grundton
        antwort = [x - 1 for x in frage]
        antwort[-1] = 0
    else:                                              # Echo: die zweite Hälfte bleibt leer, nur der Anfang kehrt wieder
        h = max(1, len(rh) // 2)
        antwort = frage[:h] + [None] * (len(rh) - h)
        antwort[h - 1] = 0
    s = {}
    for takt, linie in enumerate((frage, antwort)):
        for j, ((pos, ln), st) in enumerate(zip(rh, linie)):
            if st is None:
                continue
            synk = pos % 4 != 0
            vel = 108 if pos == 0 else (100 if synk else 90)
            s[takt * 16 + pos] = schritt(vel=vel + r.choice([-4, 0, 0, 4]), note=_grad(skala, st), laenge=max(1, min(8, ln)))
    return s


def flaeche_form(r, bewegt=0.5):
    """Wie eine Fläche oder ein Akkord-Instrument seine zwei Takte füllt: lang liegend, in Halben, vorgezogen, atmend …
    bewegt: 0 = nur liegen lassen … 1 = auch rhythmische Formen"""
    formen = [{0: 14, 16: 14}, {0: 14, 16: 14}, {0: 30}, {0: 7, 8: 7, 16: 7, 24: 7}, {0: 9, 10: 5, 16: 9, 26: 5}, {4: 11, 20: 11}, {0: 14, 16: 6, 24: 6},
              {0: 5, 6: 9, 16: 5, 22: 9}]
    if bewegt >= 0.5:
        formen += [{0: 3, 3: 3, 6: 9, 16: 3, 19: 3, 22: 9}, {2: 5, 10: 5, 18: 5, 26: 5}, {0: 11, 12: 3, 16: 11, 28: 3}]
    f = r.choice(formen)
    return {pos: schritt(vel=88 if pos % 16 == 0 else 80, laenge=ln) for pos, ln in f.items()}


# Dub-Techno-Akkordfiguren (Schritte im Takt, nie auf einem Viertel): Offbeat-Achtel · nach der Eins und vor der Drei · drei Schläge
# versetzt · die klassische „und“ nach Zwei und Vier …
DUBTECHNO_AKKORD = ([2, 10], [3, 11], [6, 14], [3, 9], [2, 6, 10, 14], [3, 6, 11], [2, 7, 10], [3, 10, 14], [6, 9, 14], [2, 10, 13], [3, 7, 11, 14])


def stab_ruhig(r, ruhig):
    """Akkord-Spur der ruhigen Stile: Dub = kurze Schläge neben dem Schlag (das Echo macht den Rest), sonst lange Fläche."""
    if ruhig == 1:
        return flaeche_form(r, 0.7)
    if ruhig == 2:                                     # Skank: kurz auf Zwei und Vier – immer an derselben Stelle, das ist der Puls des Dub
        form = r.choice(["skank", "skank", "doppel", "bubble"])
        s = {i: schritt(vel=r.choice([92, 100]), laenge=1) for i in (4, 12, 20, 28)}
        if form == "doppel":                           # „chka-chka“: das Sechzehntel danach leiser
            s.update({i + 1: schritt(vel=70, laenge=1) for i in (4, 12, 20, 28)})
        elif form == "bubble":                         # die Orgel blubbert dazwischen auf den Achteln
            s.update({i: schritt(vel=62, laenge=1) for i in (2, 6, 10, 14, 18, 22, 26, 30)})
        return s
    # Dub-Techno (ab 1.41): der Akkord ist der Puls des Stils – er schlägt in jedem Takt mindestens zweimal neben dem Schlag, in einer
    # festen Figur (Offbeat-Achtel, drei-drei-zwei versetzt, „Antwort auf die Kick“), mit einem betonten und leiseren Schlägen: so
    # schaukelt er sich mit dem Echo auf. Vorher fiel oft nur ein Schlag je Takt – der Würfel klang dann hohl (untere Mitten leer).
    v = r.choice(DUBTECHNO_AKKORD)
    betont = r.choice(v)
    lang = r.choice([1, 2])
    s = {}
    for takt in range(2):
        for p_ in v:
            if takt == 1 and p_ != betont and r.random() < 0.15:      # im zweiten Takt fehlt manchmal ein leiser Schlag (Atem)
                continue
            s[takt * 16 + p_] = schritt(vel=r.choice([104, 110]) if p_ == betont else r.choice([84, 90, 96]), laenge=lang)
    return s


def fx_ruhig(r):
    return {r.choice([0, 16]): schritt(vel=r.choice([70, 84]), prob=r.choice([50, 35, 25]))}


def acid(r, skala, dichte=0.6, eingaengig=False):
    """Ohrwurm-Regel: ein kurzes Motiv, dreimal wiederholt, beim vierten Mal beantwortet.
    eingaengig: das Motiv kreist um den Grundton und höchstens zwei Farbtöne, die Oktave sitzt immer an derselben Stelle –
    so bleibt es im Ohr (Psytrance, Dark Psy, Hi-Tech, Acid, Hardtekk; vorher wählte jeder Schritt frei aus der Tonleiter)."""
    if eingaengig:
        return _acid_eingaengig(r, skala, dichte)
    if len(SKALEN[skala]) >= 7:                        # jeder Track nimmt einen anderen Ausschnitt der Tonleiter – das gibt ihm sein Gesicht
        stufen = r.choice([[0, 0, 0, 2, 3, 4, 4, 6, 7], [0, 0, 2, 4, 4, 7], [0, 0, 1, 2, 4, 5], [0, 0, 3, 4, 6, 7, 9], [0, 2, 2, 4, 6, 7]])
    else:
        stufen = [0, 0, 1, 2, 3, 4, 5]
    betont = r.choice([(0, 3, 6), (0, 3, 6), (0, 2, 5), (0, 4, 6), (1, 4, 7), (0, 3, 5)])      # 3-3-2 und seine Verwandten
    zelle_rhythmus = [r.random() < (0.85 if i in betont else dichte * 0.6) for i in range(8)]
    zelle_rhythmus[0] = True
    zelle_ton = [0]
    for _ in range(7):                                 # meist der nähere von zwei Kandidaten: die Linie läuft, statt wild zu springen
        anders = [x for x in stufen if x != zelle_ton[-1]] or stufen
        a_, b_ = r.choice(anders), r.choice(anders)
        zelle_ton.append(min(a_, b_, key=lambda x: abs(x - zelle_ton[-1])) if r.random() < 0.65 else r.choice(stufen))
    antwort = list(zelle_ton)
    for i in r.sample(range(4, 8), 2):
        antwort[i] = r.choice([4, 6, 7, 9])
    s = {}
    for z in range(4):
        tonr = antwort if z == 3 else zelle_ton
        for i in range(8):
            if not zelle_rhythmus[i] and not (z == 3 and i >= 5 and r.random() < 0.5):
                continue
            hoch = 12 if (z == 1 and i == 6) or r.random() < 0.08 else 0
            s[z * 8 + i] = schritt(vel=118 if (i in betont and r.random() < 0.6) else 88,
                                   note=_grad(skala, tonr[i]) + hoch, slide=1 if (i and r.random() < 0.22) else 0)
    return s


def arpeggio(r, skala, dichte=0.8):
    """Gebrochener Akkord in Sechzehnteln oder Achteln – Grundton, Terz, Quinte, Oktave, auf und ab."""
    toene = [0, _grad(skala, 2), _grad(skala, 4), 12, _grad(skala, 2) + 12]
    form = r.choice([[0, 1, 2, 3], [0, 2, 3, 2], [3, 2, 1, 0], [0, 1, 2, 3, 4, 3, 2, 1], [0, 2, 1, 3], [0, 3, 2, 3, 1, 3, 2, 3],
                     [0, 1, 2, 1, 3, 1, 2, 1], [4, 3, 2, 1, 0, 1, 2, 3], [0, 0, 3, 2], [0, 2, 3, 4, 3, 2]])
    schrittweite = 1 if dichte > 0.6 else 2
    luecken = r.choice([(), (), (3,), (7,), (2, 6), (5,)])        # welche Sechzehntel jeder Viertel-Gruppe schweigen – der Rhythmus des Arpeggios
    s, k = {}, 0
    for i in range(0, L, schrittweite):
        if schrittweite == 1 and i % 16 >= 14 and r.random() < 0.3:      # Atempause am Taktende
            continue
        if i % 8 in luecken:
            k += 1
            continue
        s[i] = schritt(vel=104 if i % 4 == 0 else 84, note=toene[form[k % len(form)]], laenge=1)
        k += 1
    return s


def core_melodie(r, skala, form="lauf"):
    """Melodischer Psycore: ein kleines Motiv, das Schlag für Schlag die Tonleiter hinab- oder hinaufwandert (Sequenz).
    form: „lauf“ Sechzehntel-Sequenz · „bogen“ gebrochene Akkorde mit Antwort · „triller“ Wechselnoten und Sprünge · „weit“ langsam, für den Break"""
    n = len(SKALEN[skala])
    grad = lambda st: _grad(skala, st % n) + 12 * (st // n)       # noqa: E731  (Stufe darf über die Oktave hinaus)
    s = {}
    if form == "weit":                                            # wenige lange Töne, fallend – der Atemzug im Break
        st, pos = r.choice([7, 9, 4]), 0
        while pos < L:
            ln = r.choice([3, 4, 6])
            s[pos] = schritt(vel=100, note=grad(st), laenge=ln, slide=1 if pos and r.random() < 0.3 else 0)
            st += r.choice([-1, -1, -2, 2])
            pos += ln + r.choice([0, 1, 2])
        return s
    motive = {"lauf": [[0, 1, 2, 1], [0, 2, 1, 0], [2, 1, 0, 1], [0, 1, 2, 4], [4, 2, 1, 0]],
              "bogen": [[0, 2, 4, 7], [7, 4, 2, 0], [0, 4, 2, 4], [0, 2, 4, 2]],
              "triller": [[0, 1, 0, 1], [0, 7, 0, 7], [0, 1, 0, 4], [4, 0, 4, 0]]}[form]
    motiv = r.choice(motive)
    weg = r.choice([[7, 6, 5, 4, 5, 4, 3, 2], [4, 5, 6, 7, 6, 5, 4, 4], [7, 7, 5, 5, 4, 4, 2, 2], [2, 4, 5, 7, 5, 4, 2, 0], [7, 5, 6, 4, 5, 3, 4, 2]])
    if form == "bogen":
        weg = r.choice([[0, 0, 3, 3, 4, 4, 0, 0], [0, 3, 0, 4, 0, 3, 4, 0], [0, 0, 5, 5, 3, 3, 4, 4]])
    for schlag in range(8):
        halten = schlag in (3, 7) and r.random() < 0.6           # Phrasen-Ende: ein langer Ton statt vier kurzer
        pause = schlag in (1, 5) and form == "bogen" and r.random() < 0.35
        if pause:
            continue
        if halten:
            s[schlag * 4] = schritt(vel=112, note=grad(weg[schlag] + motiv[0]), laenge=3)
            continue
        for i in range(4):
            if i == 3 and r.random() < 0.12:
                continue
            s[schlag * 4 + i] = schritt(vel=112 if i == 0 else 90, note=grad(weg[schlag] + motiv[i]), slide=1 if (i == 2 and r.random() < 0.15) else 0)
    return s


def tragend(r, skala, lage=0, ruhe=0.5):
    """Eine tragende Melodie über schnellem Beat: wenige lange Töne, meist in Schritten, mit einem Bogen (hinauf und zurück).
    Der Rhythmus des ersten Takts kehrt im zweiten wieder (das macht sie mitsummbar), der zweite Takt antwortet und kommt zur
    Ruhe (Grundton oder Quinte). lage: 0 = mittig, 1 = eine Terz höher beginnen (für die Antwort). ruhe: 0 = bewegter … 1 = ganz ruhig."""
    n = len(SKALEN[skala])
    laengen, rest = [], 16                             # Tonlängen für einen Takt würfeln – jede Melodie atmet anders
    vorrat = [8, 6, 4, 4, 6, 3, 5] if ruhe >= 0.5 else [4, 4, 3, 2, 6, 2, 3]
    while rest > 0:
        ln = min(rest, r.choice(vorrat))
        if rest - ln == 1:                             # kein einzelnes Sechzehntel übrig lassen
            ln += 1
        laengen.append(ln)
        rest -= ln
    if len(laengen) < 2:
        laengen = [10, 6] if ruhe >= 0.5 else [6, 4, 6]
    bogen = r.choice([[0, 1, 2, 1, 0, -1], [0, 2, 4, 2, 1, 0], [4, 3, 2, 3, 4, 2], [0, -1, 0, 2, 4, 2], [2, 4, 5, 4, 2, 1], [0, 4, 2, 4, 5, 4]])
    start = r.choice([0, 0, 2, 4]) + (2 if lage else 0)
    frage = [start + bogen[i % len(bogen)] for i in range(len(laengen))]
    if frage[-1] % n == 0 and len(frage) > 1:          # die Frage endet offen
        frage[-1] += r.choice([1, -1, 4])
    if r.random() < 0.6:                               # Antwort: gleicher Rhythmus, gleicher Anfang, Ende zu Hause
        antwort = list(frage)
        antwort[-1] = r.choice([0, 4, n if lage else 0])
    else:                                              # Sequenz: die Figur eine Stufe tiefer, dann Ruhepunkt
        antwort = [x - 1 for x in frage]
        antwort[-1] = r.choice([0, 4])
    s = {}
    for takt, linie in enumerate((frage, antwort)):
        pos = 0
        for i, (ln, st) in enumerate(zip(laengen, linie)):
            s[takt * 16 + pos] = schritt(vel=104 if pos == 0 else 94, note=_grad(skala, st), laenge=max(1, ln - 1),
                                         slide=1 if (i and r.random() < 0.4) else 0)
            pos += ln
    return s


def klage(r, skala):
    """Darkwave-Melodie: wenige, lange Töne, die fallen – mit viel Platz für das Echo."""
    stufen = [4, 2, 0, 6, 5, 7]
    s, pos = {}, r.choice([0, 2])
    ton = r.choice([4, 7, 2])
    while pos < L:
        ln = r.choice([2, 3, 4, 6])
        s[pos] = schritt(vel=r.choice([92, 104]), note=_grad(skala, ton), laenge=ln, slide=1 if r.random() < 0.2 else 0)
        ton = max(0, ton - r.choice([1, 1, 2])) if r.random() < 0.7 else r.choice(stufen)
        pos += ln + r.choice([0, 2, 2, 4])
    return s


def darkwave_hook(r, skala, hoch=False):
    """Darkwave-Melodie, wie man sie mitsummt: ein Motiv aus einem Takt, im zweiten Takt wiederholt und mit anderem Ende beantwortet.
    Auf den Schlägen 1 und 3 liegen Akkordtöne (Grundton, Terz, Quinte, Oktave) – sie wandern mit der Akkordfolge mit, also passt
    jeder lange Ton zum Bass darunter. Die Linien fallen meist (das klagt), die Rhythmen sind einfach und kehren wieder."""
    rhythmen = [[(0, 3), (4, 2), (6, 2), (8, 6)], [(0, 2), (2, 2), (4, 4), (10, 2), (12, 4)], [(0, 6), (6, 2), (8, 4), (12, 4)],
                [(0, 1), (2, 1), (4, 2), (8, 1), (10, 1), (12, 4)], [(2, 2), (4, 2), (6, 4), (12, 2), (14, 2)], [(0, 4), (4, 4), (8, 8)],
                [(0, 2), (3, 1), (4, 4), (8, 2), (11, 1), (12, 4)]]
    linien = [[4, 3, 2, 0], [7, 6, 4, 2, 0], [4, 2, 1, 0], [2, 4, 7, 4, 2], [0, 2, 4, 2, 1, 0], [7, 4, 5, 4, 2], [4, 4, 2, 3, 2, 0], [2, 1, 0, -1, 0]]
    akkordton = (0, 2, 4, 7, -3)
    rh = r.choice(rhythmen)
    li = r.choice(linien)
    lage = 7 if hoch else 0
    toene = [li[i % len(li)] for i in range(len(rh))]
    for i, (pos, _) in enumerate(rh):                     # Schlag 1 und 3: ein Akkordton
        if pos in (0, 8) and toene[i] not in akkordton:
            toene[i] = min(akkordton, key=lambda a: abs(a - toene[i]))
    antwort = list(toene)
    antwort[-1] = r.choice([0, 0, 4, -3])                 # der zweite Takt endet anders: meist zu Hause
    if len(antwort) > 2 and r.random() < 0.5:
        antwort[-2] = r.choice([2, 1, 4])
    s = {}
    for takt, folge_ in enumerate((toene, antwort)):
        for (pos, ln), st in zip(rh, folge_):
            ln = min(ln, 16 - pos)
            s[takt * 16 + pos] = schritt(vel=104 if pos % 8 == 0 else (96 if pos % 4 == 0 else 86), note=_grad(skala, st + lage), laenge=ln)
    return s


def darkwave_kalt(r, skala):
    """Kaltes Arpeggio in Achteln: Akkordtöne auf und ab, in jedem Takt gleich – das Uhrwerk unter dem Gesang."""
    toene = [0, 2, 4, 7]
    form = r.choice([[0, 1, 2, 3, 2, 1, 0, 1], [0, 2, 1, 3, 2, 1, 0, 2], [3, 2, 1, 0, 1, 2, 3, 2], [0, 1, 2, 1, 0, 1, 2, 3]])
    return {i: schritt(vel=96 if i % 4 == 0 else 80, note=_grad(skala, toene[form[(i // 2) % 8]]), laenge=1) for i in range(0, L, 2)}


def hiphop_trommeln(r, art):
    """Kick, Snare, Hat und Offen/Perc für Hip-Hop – je zwei Fassungen (Grund und Variation)."""
    def zwei(a, b, vel_a=118, vel=100):
        return {**{i: schritt(vel=vel_a if i == 0 else vel) for i in a}, **{16 + i: schritt(vel=vel_a if i == 0 else vel) for i in b}}
    raus = {}
    if art == "Dubstep":
        # halbes Tempo: Snare auf der Drei, die Kick auf der Eins und dazwischen versetzt, Hats in Achteln mit Triolen-Wirbeln
        figuren = [[0], [0, 10], [0, 3, 10], [0, 11], [0, 6, 10], [0, 14], [0, 2, 10], [0, 10, 11]]

        def ds_hat():
            form = r.choice(["achtel", "achtel", "viertel", "sechzehntel"])
            schr = {"achtel": 2, "viertel": 4, "sechzehntel": 1}[form]
            s = {i: schritt(vel=92 if i % 4 == 0 else 70) for i in range(0, L, schr)}
            for p_ in r.sample([6, 7, 14, 15, 22, 23, 30, 31], r.randint(1, 3)):   # (Wirbel gehören dem Trap – hier nur versetzte Schläge)
                s[p_] = schritt(vel=r.choice([64, 76, 84]))
            return s
        a = r.choice(figuren)
        raus["kick"] = zwei(a, r.choice([a, a, r.choice(figuren)]), 124, 112)
        a2 = r.choice(figuren)
        raus["kick_b"] = zwei(a2, r.choice([a2, a]), 124, 112)
        raus["snare"] = {8: schritt(vel=126), 24: schritt(vel=126)}
        raus["snare_b"] = {8: schritt(vel=126), 24: schritt(vel=126), r.choice([14, 30, 23]): schritt(vel=74, prob=80)}
        raus["hat"], raus["hat_b"] = ds_hat(), ds_hat()
        raus["offen"] = {r.choice([4, 12]): schritt(vel=86), 16 + r.choice([4, 12]): schritt(vel=86, prob=70)}
        raus["offen_b"] = {i: schritt(vel=82) for i in (4, 12, 20, 28)} if r.random() < 0.5 else {12: schritt(vel=88), 28: schritt(vel=88)}
        return raus
    if art == "Glitch-Hop":
        # Hip-Hop-Groove, aber zerhackt: Snare-Stotter am Taktende, Hat-Wirbel, Blips als Percussion
        figuren = [[0, 7, 10], [0, 3, 6, 10], [0, 10, 11], [0, 6, 8, 14], [0, 2, 7, 10], [0, 7, 9, 14], [0, 6, 10]]

        def gl_snare():
            s = {i: schritt(vel=120) for i in (4, 12, 20, 28)}
            for p_ in r.sample([7, 9, 15, 23, 25], r.randint(1, 2)):
                s[p_] = schritt(vel=r.choice([48, 58]), prob=r.choice([100, 70]))
            p_ = r.choice([15, 31, 30, 14])
            s[p_] = schritt(vel=96, ratch=r.choice([3, 4, 4]), prob=r.choice([100, 75]))           # Stotter
            return s

        def gl_hat():
            s = {i: schritt(vel=(92 if i % 4 == 2 else 62 if i % 2 else 76)) for i in range(L)}
            for p_ in r.sample(range(L), r.randint(2, 4)):
                s[p_] = schritt(vel=84, ratch=r.choice([2, 3, 4]))
            for p_ in r.sample([1, 5, 9, 13, 17, 21, 25, 29], r.randint(1, 3)):
                s.pop(p_, None)                                                                   # Lücken: so stolpert es
            return s

        def blips():
            m_ = euklid(r.choice([3, 5, 5, 7]), 16, r.randint(0, 7))
            return {i: schritt(vel=r.choice([70, 84, 96]), note=r.choice([0, 0, 7, 12, -5, 3]), prob=r.choice([100, 100, 70]))
                    for i in range(L) if m_[i % 16] and i % 4}
        a = r.choice(figuren)
        raus["kick"] = zwei(a, r.choice([a, a, r.choice(figuren)]), 120, 104)
        a2 = r.choice(figuren)
        raus["kick_b"] = zwei(a2, r.choice([a2, a]), 120, 104)
        raus["snare"], raus["snare_b"] = gl_snare(), gl_snare()
        raus["hat"], raus["hat_b"] = gl_hat(), gl_hat()
        raus["offen"], raus["offen_b"] = blips(), blips()
        return raus
    if art == "Trap":
        # halbes Tempo: die Clap auf der Drei, die Kick synkopiert, die Hats rasen mit Wirbeln (Triolen und 32tel)
        def trap_kick():
            a = [0] + sorted(r.sample([3, 6, 7, 10, 11, 13, 14], r.randint(1, 3)))
            b = [0] + sorted(r.sample([3, 6, 7, 10, 11, 13, 14], r.randint(1, 3))) if r.random() < 0.6 else a
            return zwei(a, b, 122, 110)

        def trap_hat():
            grund = r.choice([2, 2, 1])                    # Achtel oder Sechzehntel
            s = {i: schritt(vel=96 if i % 4 == 0 else 74) for i in range(0, L, grund)}
            for p_ in r.sample([6, 7, 14, 15, 22, 23, 30, 31, 11, 27], r.randint(2, 4)):
                s[p_] = schritt(vel=82, ratch=r.choice([2, 2, 3, 3, 4]))
            return s
        raus["kick"], raus["kick_b"] = trap_kick(), trap_kick()
        raus["snare"] = {8: schritt(vel=122), 24: schritt(vel=122)}
        raus["snare_b"] = {8: schritt(vel=122), 24: schritt(vel=122), r.choice([30, 31, 15]): schritt(vel=86)}
        raus["hat"], raus["hat_b"] = trap_hat(), trap_hat()
        raus["offen"] = {r.choice([6, 14]): schritt(vel=88), 16 + r.choice([6, 14]): schritt(vel=88, prob=70)}
        raus["offen_b"] = {i: schritt(vel=84) for i in (2, 10, 18, 26)} if r.random() < 0.5 else {14: schritt(vel=90), 30: schritt(vel=90)}
        return raus
    figuren = [[0, 7, 10], [0, 10, 11], [0, 3, 10], [0, 8, 10, 15], [0, 6, 10], [0, 2, 7, 10], [0, 7, 9, 14], [0, 10], [0, 7, 8, 14]]
    if art == "Lo-Fi":
        figuren = [[0, 10], [0, 7, 10], [0, 8, 10], [0, 3, 10], [0, 9], [0, 10, 14]]
    a = r.choice(figuren)
    b = r.choice([a, a, r.choice(figuren)])
    raus["kick"] = zwei(a, b)
    a2 = r.choice(figuren)
    raus["kick_b"] = zwei(a2, r.choice([a2, a]))

    def boom_snare():
        s = {i: schritt(vel=118) for i in (4, 12, 20, 28)}
        for p_ in r.sample([7, 9, 15, 23, 25, 31], r.randint(1, 2 if art == "Lo-Fi" else 3)):
            s[p_] = schritt(vel=r.choice([40, 48, 56]), prob=r.choice([100, 70]))   # Geisternoten
        if r.random() < 0.3:
            s.pop(28, None)
            s[29] = schritt(vel=112)                       # die letzte Snare kommt ein Sechzehntel zu spät
        return s

    def boom_hat():
        s = {}
        akzent = r.choice([0, 2])
        for i in range(0, L, 2):
            s[i] = schritt(vel=(92 if i % 4 == akzent else 64) + r.choice([-6, 0, 6]))
        for p_ in r.sample([3, 7, 11, 15, 19, 23, 27, 31], r.randint(0, 2)):
            s[p_] = schritt(vel=46, prob=75)
        if art == "Lo-Fi" and r.random() < 0.4:            # Lo-Fi: manchmal nur Viertel – noch mehr Ruhe
            s = {i: schritt(vel=84 if i % 8 == 0 else 66) for i in range(0, L, 4)}
        return s
    raus["snare"], raus["snare_b"] = boom_snare(), boom_snare()
    raus["hat"], raus["hat_b"] = boom_hat(), boom_hat()
    raus["offen"] = {30: schritt(vel=84)} if r.random() < 0.6 else {14: schritt(vel=80, prob=70), 30: schritt(vel=84)}
    raus["offen_b"] = {i: schritt(vel=r.choice([60, 72])) for i in r.sample([2, 6, 10, 14, 18, 22, 26, 30], 3)}
    return raus


def hiphop_bass(r, art, skala, kick_s):
    """Bass, der mit der Kick geht: bei Trap die 808 (lange Töne bis zur nächsten Kick), sonst gezupft mit kleinen Wendungen."""
    q, sept, terz = _grad(skala, 4) - 12, _grad(skala, 6) - 12, _grad(skala, 2)
    orte = sorted(kick_s)
    s = {}
    if art == "Dubstep":
        # lange, wobbelnde Töne: je Takt zwei bis vier Anschläge, die Snare auf der Drei bekommt manchmal Luft
        sext = _grad(skala, 5) - 12
        for takt in (0, 16):
            starts = sorted(set([0] + r.sample([2, 3, 6, 10, 11, 12, 14], r.randint(1, 3))))
            if r.random() < 0.5:
                starts = [x for x in starts if x != 8]
            for j, o in enumerate(starts):
                bis = starts[j + 1] if j + 1 < len(starts) else 16
                note = 0 if o == 0 else r.choice([0, 0, 12, q, sext, sept, 1 if 1 in SKALEN[skala] else 0])
                s[takt + o] = schritt(vel=118 if o == 0 else 108, note=note, laenge=max(1, min(8, bis - o - (1 if r.random() < 0.4 else 0))),
                                      slide=1 if (o and r.random() < 0.2) else 0)
        return s
    if art == "Glitch-Hop":
        # hüpfend: auf der Kick und dazwischen Sechzehntel, Oktavsprünge, manchmal gleitend
        for pos in range(L):
            auf_kick = pos in kick_s
            if auf_kick or (pos % 2 and r.random() < 0.22) or (pos % 4 == 2 and r.random() < 0.3):
                note = 0 if pos % 16 == 0 else r.choice([0, 0, 12, 12, q, sept, terz])
                s[pos] = schritt(vel=114 if auf_kick else 96, note=note, laenge=r.choice([1, 1, 2]) if not auf_kick else 2,
                                 slide=1 if (not auf_kick and r.random() < 0.25) else 0)
        return s
    for j, pos in enumerate(orte):
        bis = orte[j + 1] if j + 1 < len(orte) else L
        if art == "Trap":
            note = 0 if pos % 16 == 0 else r.choice([0, 0, 0, 12, q, sept])
            s[pos] = schritt(vel=116, note=note, laenge=max(1, min(8, bis - pos)))
        else:
            note = 0 if pos % 16 == 0 else r.choice([0, 0, q, sept, terz, 12])
            s[pos] = schritt(vel=110 if pos % 16 == 0 else 96, note=note, laenge=max(1, min(4, bis - pos - 1)))
    if art != "Trap" and r.random() < 0.5:                 # am Ende des zweiten Takts ein Lauf in die Eins
        s[29] = schritt(vel=90, note=q if r.random() < 0.5 else sept, laenge=1)
        s[31] = schritt(vel=94, note=r.choice([terz, sept, -1 if 11 in SKALEN[skala] else sept]), laenge=1)
    return s


def trap_melodie(r, skala):
    """Trap-Melodie: eine kurze Achtel-Figur aus vier Tönen (Glocke, Flöte, Pluck), dreimal gleich, beim vierten Mal anders"""
    vorrat = [0, 2, 3, 4, 7] if len(SKALEN[skala]) >= 7 else [0, 1, 2, 3, 5]
    zelle = [r.choice(vorrat) for _ in range(4)]
    zelle[0] = r.choice([0, 4, 7]) if len(SKALEN[skala]) >= 7 else 0
    ende = list(zelle[:2]) + [r.choice(vorrat), 0]
    rhythmus = r.choice([[0, 2, 4, 6], [0, 3, 6, 10], [0, 2, 6, 7], [0, 3, 4, 6]])
    s = {}
    for z in range(4):
        tonr = ende if z == 3 else zelle
        for k, o in enumerate(rhythmus):
            pos = z * 8 + o
            if pos < L:
                st_ = tonr[k]
                s[pos] = schritt(vel=100 if k == 0 else 86, note=_grad(skala, st_ % len(SKALEN[skala])) + (12 if st_ >= len(SKALEN[skala]) else 0), laenge=2)
    return s


def bass_melodie(r, art, skala, dicht=False):
    """Dubstep: wenige, lange Töne oder eine Glocken-Figur über dem Wobble · Glitch-Hop: Chip-Arpeggio oder eine kurze, hüpfende Figur"""
    if art == "Glitch-Hop":
        if r.random() < 0.5:
            return arpeggio(r, skala, 0.9 if dicht else 0.6)
        return trap_melodie(r, skala)
    if r.random() < 0.45 and not dicht:
        n = len(SKALEN[skala])
        tone = [r.choice([0, 2, 4, 4, n - 1]) for _ in range(4)]
        return {i * 8: schritt(vel=96 if i % 2 == 0 else 86, note=_grad(skala, t_ % n) + (12 if t_ >= n else 0), laenge=6) for i, t_ in enumerate(tone)}
    return trap_melodie(r, skala) if not dicht else melodie(r, skala, 0.6)


def hiphop_akkorde(r, art):
    """Akkord-Spur: Lo-Fi liegt (je Takt ein Akkord, manchmal vorgezogen), Boom Bap ist gechoppt (kurze Stücke wie aus einer Platte
    geschnitten), Trap trägt eine lange Fläche."""
    if art == "Lo-Fi":
        return r.choice([{0: schritt(vel=88, laenge=14), 16: schritt(vel=84, laenge=14)},
                         {0: schritt(vel=88, laenge=13), 14: schritt(vel=76, laenge=2), 16: schritt(vel=84, laenge=14)},
                         {0: schritt(vel=88, laenge=6), 6: schritt(vel=76, laenge=8), 16: schritt(vel=84, laenge=6), 22: schritt(vel=76, laenge=8)}])
    if art in ("Trap", "Dubstep"):
        return r.choice([{0: schritt(vel=84, laenge=30)}, {0: schritt(vel=84, laenge=14), 16: schritt(vel=80, laenge=14)}])
    chops = [{0: 3, 3: 3, 6: 4, 16: 3, 19: 3, 22: 4}, {0: 6, 10: 4, 16: 6, 26: 4}, {0: 2, 3: 2, 8: 6, 16: 2, 19: 2, 24: 6},
             {0: 7, 8: 7, 16: 7, 24: 7}, {0: 4, 6: 2, 10: 4, 16: 4, 22: 2, 26: 4}]
    return {p_: schritt(vel=90 if p_ % 16 == 0 else 80, laenge=ln) for p_, ln in r.choice(chops).items()}


def vocal_chop(r, skala):
    """Vocal-Chop: kurze gesungene Silben, rhythmisch gesetzt – eine Figur aus einem Takt, im zweiten Takt mit anderem Ende.
    Nur Akkordtöne (Grundton, Terz, Quinte, Oktave): so klingt es wie ein zerschnittener Gesang, nicht wie eine Tonleiter."""
    n = len(SKALEN[skala])
    stufen = [0, 2, 4, n] if n >= 7 else [0, 1, 2, n]
    rhythmus = r.choice([[0, 3, 6, 10, 12], [0, 2, 3, 6, 8, 11], [0, 3, 4, 7, 10, 14], [2, 3, 6, 10, 11, 14], [0, 6, 8, 10, 14], [0, 3, 6, 8, 11, 14]])
    zelle = [r.choice(stufen) for _ in rhythmus]
    zelle[0] = r.choice([0, 0, stufen[2]])
    ende = list(zelle)
    for i in range(max(1, len(zelle) - 2), len(zelle)):
        ende[i] = r.choice(stufen)
    s = {}
    for takt, tonr in enumerate((zelle, ende)):
        for k, o in enumerate(rhythmus):
            st_ = tonr[k]
            bis = rhythmus[k + 1] if k + 1 < len(rhythmus) else 16
            s[takt * 16 + o] = schritt(vel=r.choice([100, 112]) if k == 0 else r.choice([84, 96]),
                                       note=_grad(skala, st_ % n) + 12 * (st_ // n), laenge=max(1, min(2, bis - o)))
    return s


def an_akkorden_teilen(muster_spuren, laenge, akkorde, spuren, tlen=None):
    """Lange Töne, die über einen Akkordwechsel hinaus klingen würden, an der Grenze neu anschlagen: die Ton-Maschine setzt den
    Akkord beim Anschlag – ein gehaltener Ton bliebe im alten Akkord stehen und reibt dann am Bass (am häufigsten bei Darkwave)."""
    n, st, stu = akkorde.get("n", 1), akkorde.get("schritte", 16), akkorde.get("stufen", [0] * 8)
    if n <= 1 or st < 1 or len(set(stu[:n])) <= 1:
        return
    # Die Folge läuft über die Musterlänge hinaus weiter (vier Takte Akkorde, zwei Takte Muster): an welcher Grenze sich der Akkord
    # ändert, hängt vom Durchlauf ab – darum wird an jeder Akkordgrenze und am Musterende neu angeschlagen.
    for t in spuren:
        sp = muster_spuren[t]
        ln = (tlen[t] if tlen and tlen[t] else 0) or laenge                 # (eine längere Spur – die Melodie über vier Takte – bis zu ihrem Ende)
        for i in range(min(ln, len(sp))):
            s = sp[i]
            if not s:
                continue
            ende = i + int(s[2])
            grenze = min((i // st + 1) * st, ln)
            if grenze < ende:
                s[2] = grenze - i
                if grenze < ln and not sp[grenze]:
                    sp[grenze] = [max(1, int(s[0]) - 8), s[1], ende - grenze] + list(s[3:])


EINGAENGIG = ("Psytrance", "Dark Psy", "Hi-Tech", "Acid", "Hardtekk")


def _acid_eingaengig(r, skala, dichte):
    if len(SKALEN[skala]) >= 7:
        farben_wahl = [[2, 4], [4, 6], [1, 4], [2, 6], [4, 7], [1, 2], [3, 4]]
    else:
        farben_wahl = [[2, 3], [3, 4], [1, 3]]
    f1, f2 = r.choice(farben_wahl)
    betont = r.choice([(0, 3, 6), (0, 3, 6), (0, 2, 5), (0, 4, 6), (0, 3, 5)])
    rhythmus = [r.random() < (0.9 if i in betont else dichte * 0.55) for i in range(8)]
    rhythmus[0] = True
    zelle = []
    for i in range(8):
        w = r.random()
        if i == 0:
            zelle.append(0)
        elif i in betont:
            zelle.append(0 if w < 0.55 else f1)
        else:
            zelle.append(0 if w < 0.5 else (f1 if w < 0.8 else f2))
    okt = r.choice([k for k in range(1, 8) if rhythmus[k]] or [0])    # die Oktave: immer an derselben Stelle der Zelle
    gleiten = {k for k in range(1, 8) if rhythmus[k] and r.random() < 0.18}
    antwort = list(zelle)
    for i in r.sample(range(4, 8), 2):
        antwort[i] = r.choice([f2, 4, 0])
    s = {}
    for z in range(4):
        tonr = antwort if z == 3 else zelle
        for i in range(8):
            if not rhythmus[i]:
                continue
            s[z * 8 + i] = schritt(vel=118 if i in betont else 86, note=_grad(skala, tonr[i]) + (12 if i == okt and z != 3 else 0),
                                   slide=1 if i in gleiten else 0)
    return s


def stab(r, skala, folge, stil):
    vorlagen = [[3, 11], [0, 3, 6], [2, 5, 10, 13], [6, 14], [0, 3, 6, 8, 11, 14], [4, 7, 12], [2, 10], [0, 6, 10], [3, 6, 11, 14], [1, 4, 9, 12],
                [0, 7], [2, 6, 10, 14], [5, 8, 13], [0, 3, 10, 13]]
    if stil == "Ambient-Techno":
        return {pos: s_[:1] + [folge[pos // 4]] + s_[2:] for pos, s_ in flaeche_form(r, 0.2).items()}
    v = r.choice(vorlagen)
    v2 = v if r.random() < 0.55 else r.choice(vorlagen)   # zweiter Takt: gleich – oder eine Antwort
    s = {}
    for takt in range(2):
        for p in (v, v2)[takt]:
            i = takt * 16 + p
            s[i] = schritt(vel=r.choice([84, 96, 112]), note=folge[i // 4], laenge=r.choice([1, 1, 2]))
    return s


def fx(r):
    s = {0: schritt(vel=96, prob=50)}
    if r.random() < 0.6:
        s[L - 4] = schritt(vel=80, prob=60, note=r.choice([0, 5, 12]))
    return s


# ---------------------------------------------------------------------------------------------------------
# Klänge
# ---------------------------------------------------------------------------------------------------------
# Welche Klänge zu welchem Stil passen (Kennungen aus klang.auswahl); fehlt einer, wird er übersprungen.
KICKS = {
    "Tekk": ["kick/Tekk Hart", "kick/Bounce", "kick/Rumpel", "frei/kick Tek", "frei/kick Zum", "frei/kick Boom", "frei/kick Fat", "frei/kick Haus"],
    "Hardtekk": ["kick/Säge", "kick/Tekk Hart", "frei/kick Tek", "frei/kick Zum", "frei/kick Gas", "frei/kick Heavy Kick"],
    "Techno": ["kick/Rund", "kick/Punch", "kick/Rumpel", "frei/kick Haus", "frei/kick Klub", "frei/kick 808", "frei/kick Sone", "frei/kick Zome", "frei/kick Ada"],
    "Acid": ["kick/Punch", "kick/Rund", "frei/kick Haus", "frei/kick 808", "frei/kick Klub", "frei/kick Pure", "frei/kick Mehackit"],
    "Psy-Bounce": ["kick/Punch", "kick/Bounce", "frei/kick Klub", "frei/kick Tek", "frei/kick Sone", "frei/kick Chip"],
    "Ambient-Techno": ["kick/Weich", "kick/Rund", "frei/kick Pure", "frei/kick Soft Kick", "frei/kick Hollow Kick", "frei/kick 808", "frei/kick Bass Soft"],
}
KICKS["Synthwave"] = [f"frei/kick Welle {i}" for i in range(1, 7)] + ["frei/kick 808", "kick/Rund", "kick/Punch", "frei/kick Klub", "frei/kick Pure"]
KICKS["Darkwave"] = [f"frei/kick Welle {i}" for i in (2, 4, 5, 6)] + ["frei/kick 808", "kick/Punch", "frei/kick Haus", "frei/kick Lofi 1", "frei/kick Lofi 2"]
KICKS["Psytrance"] = [f"frei/kick Psy {i}" for i in (1, 2, 3, 4, 6, 7, 10)] + ["frei/kick Mess Snappy 2", "frei/kick Mess Snappy 5"]
KICKS["Dark Psy"] = [f"frei/kick Psy {i}" for i in (5, 8, 9, 3)] + [f"frei/kick Dunkel {i}" for i in (1, 3)] + ["frei/kick Mess Deep 3", "frei/kick Mess Distorted 1"]
KICKS["Hi-Tech"] = ([f"frei/kick Hitech {i}" for i in range(1, 9)] + [f"frei/kick Psycore {i}" for i in (1, 2, 3)]
                    + [f"frei/kick Psy {i}" for i in (4, 7, 10)] + ["frei/kick Mess Snappy 2", "frei/kick Mess Snappy 5"])
KICKS["Psycore"] = [f"frei/kick Psycore {i}" for i in range(1, 11)] + [f"frei/kick Mess Distorted {i}" for i in (1, 2, 3)]
PSY_HATS = [f"frei/hat Psy {i}" for i in range(1, 7)]
PSY_SNARES = [f"frei/snare Psy {i}" for i in range(1, 5)] + ["frei/snare Psycore Clap"]
HITECH_HATS = PSY_HATS + [f"frei/hat Hitech {i}" for i in range(1, 5)]
HITECH_SNARES = PSY_SNARES + [f"frei/snare Hitech {i}" for i in range(1, 4)]
# Effekt-Spur je Psy-Stufe: welche Familien passen (Anfang des Namens). 1 Psytrance · 2 Dark Psy · 3 Hi-Tech · 4 Psycore
PSY_FAMILIEN = {
    1: ("Zap", "Blubber", "Quetscher", "Tropfen", "Alien", "Glitch", "Gummi", "Laser"),
    2: ("Zen", "Alien", "Kreisch", "Quetscher", "Glitch", "Tropfen", "Blubber", "Grollen"),      # „Zen …“ = aus dem eigenen Klang-Pack
    3: ("Laser", "Zwitscher", "Morse", "Gummi", "Zap", "Glitch", "Blubber", "Quetscher", "Tropfen"),
    4: ("Zen", "Grollen", "Kettensäge", "Kreisch", "Alien", "Glitch"),
}
CORE_FLAECHEN = ("Abgrund", "Dröhnen", "Höhle", "Metall", "Geisterchor", "Haunted", "Dark", "Drone")


# Ab 1.37 (Auswertung der Bewertungen vom 10./11.12.2026: 21-mal „klang raus“, fast alles schrille psy-Effekte in Psycore
# und Dark Psy): die schrillsten Familien kommen dort nur noch halb so oft, die ruhigen dafür öfter (und sind jetzt auch im
# Psycore dabei). Gezogen wird gleichmäßig aus der Liste – das Gewicht ist, wie oft ein Klang darin steht.
PSY_SCHRILL = ("Alien", "Kreisch", "Kettensäge", "Quetscher")
PSY_RUHIG = ("Blubber", "Tropfen", "Zap")
PSY_SANFTER = (2, 4)                                   # Dark Psy, Psycore


def psy_familie(kennung):
    """„frei/psy Alien 3“ → „Alien 3“ (der Name hinter der Gruppe)"""
    return kennung.split("/", 1)[-1].split(" ", 1)[-1]


def psy_klaenge(stufe):
    """Alle Effekt-Klänge der Gruppe „psy“, die zu dieser Psy-Stufe passen (auch eigene, die so heißen). In Dark Psy und
    Psycore mit Gewicht: schrille einfach, alle anderen doppelt (= die schrillen halb so oft wie bisher); die ruhigen Familien
    (Blubber, Tropfen, Zap) gehören dort jetzt immer dazu."""
    fam = (PSY_FAMILIEN.get(stufe) or ()) + (PSY_RUHIG if stufe in PSY_SANFTER else ())
    alle = klang.auswahl("psy")
    liste = [k for k in alle if any(psy_familie(k).startswith(f) for f in fam)] or list(alle)
    if stufe in PSY_SANFTER:
        liste = [k for k in liste
                 for _ in range(1 if psy_familie(k).startswith(PSY_SCHRILL) else 2)]
    return liste
HATS_ZU = ["hat/Zu", "hat/Zu Hell", "hat/Shaker", "frei/hat Tick", "frei/hat Cymbal Closed", "frei/hat Snap", "frei/hat Tap", "frei/hat Zap",
           "frei/hat Bdu", "frei/hat Gnu", "frei/hat Hier", "frei/hat Len", "frei/hat Raw", "frei/hat Yosh", "frei/hat Perc Hat", "frei/hat Cab"]
HATS_OFFEN = ["hat/Offen", "hat/Offen Hell", "hat/Ride", "frei/hat Cymbal Open", "frei/hat Cymbal Pedal", "frei/hat Gem", "frei/hat Metal",
              "frei/hat Noiz", "frei/hat Psych", "frei/hat Sci", "frei/hat Star", "frei/hat Zild", "frei/hat Zan", "frei/hat Tri", "frei/hat Via"]
SNARES = {"off": ["snare/Snare Hart", "snare/Snare", "frei/snare Hi Snare", "frei/snare Snare Hard", "frei/snare Generic", "frei/snare Zome"],
          "back": ["snare/Clap", "snare/Clap Lang", "snare/Snare", "frei/snare Dolf", "frei/snare Dub", "frei/snare Snap", "frei/snare Snap2",
                   "frei/snare Snare", "frei/snare Filt Snare", "frei/snare Lo Snare", "frei/snare Mid Snare"],
          "rim": ["snare/Rim", "frei/snare Snap", "frei/perc Wood", "frei/perc Tabla Na", "frei/perc Perc Tap 1"]}


# ---- Klang-Charakter: welche Klänge zu welchem Stil passen ----
# Vorher zog der Würfel Becken, Percussion und Effekte aus allen Klängen der Gruppe – so landeten weiche Rasseln im Hardtekk,
# Lo-Fi-Trommeln im Techno und Regen im Acid. Jetzt hat jede Stil-Familie ihren Charakter: was nicht passt, fällt heraus.
WEICHE_WORTE = ("weich", "Besen", "Akustik", "Rassel", "Shaker", "Cabasa", "Tamburin", "Staub", "Lofi", "Rost", "Konzert", "Pauke", "Jazz",
                "Cajon", "Triangel", "Schellen", "echt", "Boom Bap", "Franken", "Linn", "CR78", "505", "Rhythm King", "Trap", "Schnipp",
                "Welle", "Gate", "Bobobo", "Djembe", "Darbuka", "Tabla", "Conga", "Bongo", "Klatsch", "Feder", "Kinder")
# … aber die harten Klänge der alten Maschinen passen auch zu Techno, Acid und Tekk: Kuhglocken, Claves, Rims, Metall-Hats
HART_ERLAUBT = ("505 Kuhglocke", "505 Timbal", "505 Rim", "505 zu", "505 offen", "Linn Kuhglocke", "Linn Rim", "CR78 Kuhglocke", "CR78 Metall",
                "CR78 Rim", "Rhythm King Claves", "Rhythm King Holz", "Trap zu", "Trap offen")
HART_PERC = ("Blip", "Klick", "Glitch", "Metall", "FM Tom", "Tribal", "Kuhglocke", "Holzblock", "Wood", "Claves", "Perc Tap", "Plip", "Pop",
             "Twip", "Flip", "Till", "Amboss", "Bong", "Blup", "Fuzz Tom", "Cowbell", "Timbal", "Rim")
HART_FX = ("Crash", "Laser", "Wumms", "Sirene", "Rückwärts", "Swoosh", "Swash", "Sog", "Impact", "Einschlag", "Aufbau", "Abfall", "Stotter",
           "Glitch", "Cineboom")
AMBIENT_RAUS = ("Trap", "Linn", "CR78", "505", "Rhythm King", "Boom Bap", "Gate", "Psy", "Hitech", "Psycore", "Mess", "Rost", "Konzert",
                "Pauke", "Franken", "Peitsche", "Hard", "Hart", "Welle", "Zap", "Noiz")
AMBIENT_PERC = ("Holz", "Tropfen", "Shaker", "Claves", "Perc Tap", "Plip", "Wood", "Bongo", "Conga", "Rahmentrommel", "Schlitztrommel",
                "Triangel", "Kalimba", "Cabasa", "Udu", "Tabla", "Darbuka leise", "Nepal-Glocke")
AMBIENT_FX = ("Chimes", "Swoosh", "Regen", "Meer", "Echo Tropfen", "Vogel", "Gong", "Federhall", "Sog", "Swash", "Wind", "Glas", "Ozeantrommel")
# Ambient-Techno: statt der quietschenden Acid-Linie singt ein weiches Instrument mit viel Echo
AMBIENT_MELODIE = ["ton Glocke weich", "ton Kalimba", "ton Kalimba weich", "ton Vibraphon", "ton Glöckchen weich", "taste Rhodes", "taste E-Piano",
                   "taste Celesta", "ton Marimba", "ton Handpan weich", "taste Lofi Keys", "ton Mbira", "saite Harfe", "taste Vibraphon weich",
                   "ton Zungentrommel", "ton Klangschale"]              # (Welt-Klänge, ab 1.35)


def _wort(k):
    return k.split("/", 1)[-1]


def stilecht(stil, rolle, liste):
    """Nur die Klänge, die zum Charakter des Stils passen (bleibt nichts übrig, die ganze Liste)."""
    liste = list(liste)
    d = STILE.get(stil, {})
    if d.get("psy") or d.get("ruhig") or d.get("welle") or d.get("hiphop"):
        return liste
    if stil == "Ambient-Techno":
        raus = [k for k in liste if not any(w in _wort(k) for w in AMBIENT_RAUS)]
        if rolle == "perc":
            raus = [k for k in raus if any(w in _wort(k) for w in AMBIENT_PERC)]
        elif rolle == "fx":
            raus = [k for k in raus if any(w in _wort(k) for w in AMBIENT_FX)]
        return raus or liste
    raus = [k for k in liste if any(w in _wort(k) for w in HART_ERLAUBT) or not any(w in _wort(k) for w in WEICHE_WORTE)]
    if rolle == "perc":
        raus = [k for k in raus if any(w in _wort(k) for w in HART_PERC)]
    elif rolle == "fx":
        raus = [k for k in raus if any(w in _wort(k) for w in HART_FX)]
    return raus or liste


# Geschrei kommt nie von selbst in einen Track (die Ork-Rufe, Growls und Schreie bleiben als Pads zum Spaß)
# Ab 0.88 kommen Stimmen und Sprach-Samples nie mehr von selbst in einen Track (Rufe, Ansagen, Vocal-Chops, Gesang,
# Roboter- und Telefonstimmen) – sie waren zu oft und nervten. Abgefeuert werden sie nur noch von Hand über die Pads.
# Gesummte Vokale („Ah dunkel“ …) bleiben als Fläche erlaubt: die klingen wie ein Instrument, nicht wie ein Sample.
WUERFEL_NIE = (" Ruf ", " Ausruf ", " Growl ", "Schrei", " Chop ", " Gesang ", "Mehackit", "Roboter", "frei/pad ")


def ohne_geschrei(liste):
    return [k for k in liste if not any(w in k + " " for w in WUERFEL_NIE)]


def _nimm(r, liste, gruppe=None, zufall=0.0):
    """Einen vorhandenen Klang aus der Liste; mit Wahrscheinlichkeit „zufall“ irgendeinen aus der ganzen Gruppe."""
    liste = ohne_geschrei(liste)
    da = set(ohne_geschrei(klang.auswahl(gruppe))) if gruppe else None
    alle = {k for g_, _ in klang.GRUPPEN for k in klang.auswahl(g_)}
    gut = [k for k in liste if k in alle]
    if gruppe and da and (not gut or r.random() < zufall):
        return r.choice(geschmack.filtern(sorted(da)))
    return r.choice(geschmack.filtern(gut)) if gut else klang.NAMEN[0]


# ---- Würfel-Arten: derselbe Stil, andere Stimmung ----
ARTEN = {
    "Gemischt": "jedes Mal eine andere Art",
    "Klassisch": "Synths wie gehabt: Bass, Acid, Stab",
    "Instrumente": "echte Instrumente spielen Melodie und Akkorde",
    "Orchester": "Streicher, Holz und Blech – echte Orchester-Aufnahmen",
    "Verträumt": "weiche Instrumente, Flächen, viel Raum",
    "Dunkel": "finstere Tonart, tiefe Flächen, mehr Druck",
    "Minimal": "wenig Spuren, trocken, viel Luft",
    "Wild": "dicht, schnell, Wirbel und Zerre",
}
ART_NAMEN = list(ARTEN)
ART_GEWICHT = [("Klassisch", 16), ("Instrumente", 28), ("Orchester", 24), ("Verträumt", 12), ("Dunkel", 8), ("Minimal", 6), ("Wild", 6)]
ORCH_MELODIE = ["streich Violine", "streich Geigen", "streich Bratschen", "blas Querflöte", "blas Oboe", "blas Klarinette B", "blas Horn", "blas Trompete", "blas Fagott",
                "saite Harfe", "taste Flügel", "taste Kawai", "taste Cembalo", "blas Piccolo", "ton Xylophon", "ton Glockenspiel Konzert", "blas Posaune"]
ORCH_FLAECHE = ["streich Geigen ", "streich Bratschen ", "streich Celli ", "blas Horn ", "blas Posaune ", "taste Orgel", "taste Pfeifenorgel"]
ORCH_FLAECHE = [x for x in ORCH_FLAECHE] + ["streich Geigen Tremolo", "streich Celli Tremolo"]
ORCH_SCHLAG = ["streich Geigen kurz", "streich Celli kurz", "streich Bratschen kurz", "streich Violine kurz", "streich Geigen Pizzicato", "streich Celli Pizzicato",
               "streich Bratschen Pizzicato", "blas Trompete kurz", "blas Posaune kurz", "blas Horn kurz", "blas Fagott kurz", "blas Klarinette B kurz"]
ORCH_PAUKE = ["perc Pauke", "fx Paukenwirbel", "fx Gong Konzert", "hat Becken", "perc Schlitztrommel K"]
INSTR_MELODIE = ["taste ", "saite ", "blas ", "streich ", "ton Kalimba", "ton Glöckchen", "ton Vibraphon", "ton Marimba", "ton Mbira", "ton Balafon", "ton Handpan weich", "ton Glockenspiel"]
INSTR_WEICH = ["taste Rhodes", "taste E-Piano", "taste Flügel leise", "taste Celesta", "taste Vibraphon weich", "taste Spieluhr", "saite Harfe", "saite Volksharfe",
               "saite Nylon", "saite Koto", "blas Flöte weich", "blas Okarina", "blas Panflöte", "ton Glöckchen weich", "ton Kalimba", "ton Handpan weich", "ton Vibraphon"]
INSTR_DUNKEL = ["blas Baritonsax", "blas Tuba", "blas Didgeridoo", "saite Cello", "taste Orgel", "taste Pfeifenorgel", "saite Sitar", "saite Dan Tranh", "blas Bassflöte",
                "taste Cembalo", "saite Psalter", "blas Tenorsax"]
INSTR_FLAECHE = ["atmo Fläche warm", "atmo Streicher weich", "atmo Chor", "atmo Fläche Glas", "taste Orgel leise", "taste Truhenorgel", "taste Pfeifenorgel Flöten",
                 "atmo Psalter Bogen", "taste Akkordeon", "blas Bläsersatz"]
INSTR_SCHLAG = ["saite Streicher kurz", "taste Dub Orgel", "ton Dub Akkord", "saite E-Gitarre kurz", "taste Clavi", "blas Bläsersatz", "taste Wurli", "blas Tenorsax kurz",
                "taste Marimba weich", "taste Steeldrum", "saite Koto"]


def art_waehlen(r=random, stil=None):
    """Für „Gemischt“: eine Art auslosen (Instrumente am häufigsten) – bewertete Würfe verschieben die Chancen je Stil."""
    return r.choices([a for a, _ in ART_GEWICHT], [w * (geschmack.art_gewicht(stil, a) if stil else 1.0) for a, w in ART_GEWICHT])[0]


KENNSTIMME_SYNTH = ("Acid", "Hi-Tech")


def _art_klaenge(r, projekt, stil, setz):
    """Nach den Grundklängen des Stils: je nach Würfel-Art Melodie, Akkorde und Raum umbesetzen."""
    art = projekt.get("art", "Klassisch")
    d = STILE[stil]
    sp = projekt["spuren"]
    grundton = int(projekt.get("grundton", 0)) % 12
    schnell = d["bpm"][0] >= 128

    def passend(namen, von, bis):
        raus = []
        for k in _da(namen):
            m, st = klang.merkmal(k), klang.stimmung(k, grundton)
            if m and st is not None and von <= m["ton"] + st <= bis:
                raus.append(k)
        return raus

    def melodie_instr(namen, auch_kennstimme=False, **mehr):
        if stil in KENNSTIMME_SYNTH and not auch_kennstimme:      # die Kennstimme bleibt der Synth (die 303 im Acid, der Zwitscher-Lead im Hi-Tech)
            return
        k = passend(namen, 52, 82)
        if k:
            # bei schnellen Stilen klingt jeder Ton kürzer aus – sonst verschwimmt die Linie
            setz(5, "Melodie", r.choice(k), "ton", mal=1.0, rev=0.3 * d["hall"] + 0.1, dly=r.choice([0.2, 0.3, 0.45]), pan=r.uniform(-0.25, 0.25), sc=0.25,
                 decay=0.55 if schnell else 1.0, **mehr)

    def akkord_instr(namen, lang, **mehr):
        if stil == "Ambient-Techno" and not lang:                # Ambient-Techno: die Flächen liegen immer lang
            namen, lang = INSTR_FLAECHE, True
        k = passend(namen, 34, 76)
        if lang:                                                 # (ab 1.41) eine Fläche liegt – kurz angerissene Aufnahmen tragen sie nicht
            k = [x for x in k if " kurz" not in x and "Pizzicato" not in x] or k
        if k:
            setz(6, "Fläche" if lang else "Akkord", r.choice(k), "ton", mal=0.7 if lang else 0.85, rev=0.5 * d["hall"] + 0.1, dly=0.2 if lang else 0.5,
                 sc=0.45, pan=0.12, decay=1.0 if lang else 0.5, **mehr)
            projekt["_flaeche"] = bool(lang)
            projekt["_akkord"] = not lang

    ruhig, psy = d.get("ruhig", 0) or d.get("hiphop", 0), d.get("psy", 0)
    if stil == "Dub":
        _art_klaenge_dub(r, projekt, art, melodie_instr, akkord_instr)
        return
    if art == "Instrumente":
        if not ruhig:
            melodie_instr(INSTR_MELODIE)
            if psy < 2 and r.random() < 0.7:
                akkord_instr(INSTR_SCHLAG if r.random() < 0.6 else INSTR_FLAECHE[:8], lang=False if r.random() < 0.6 else True)
        if r.random() < 0.5:                                       # manchmal auch die Percussion von Hand: Conga, Djembe, Darbuka …
            setz(3, "Perc", r.choice(_da(RUHIG_PERC[:9]) or ["perc/Rim"]), "perc", pan=0.2, rev=0.25, dly=r.choice([0, 0.2]), var=0.2)
    elif art == "Orchester":
        melodie_instr(ORCH_MELODIE)
        if psy < 2:
            lang = r.random() < 0.5
            akkord_instr([x for x in ORCH_FLAECHE if not (x.endswith(" ") and False)] if lang else ORCH_SCHLAG, lang=lang)
        pauke = _da(ORCH_PAUKE)
        if pauke and not psy:
            setz(7, "Pauke", r.choice(pauke), "fx", mal=0.9, rev=0.5, dly=0.1)
        projekt["g"].update(rev_size=max(projekt["g"].get("rev_size", 0.6), 0.8))
    elif art == "Verträumt":
        melodie_instr(INSTR_WEICH)
        akkord_instr(INSTR_FLAECHE, lang=True)
        for i in (1, 2, 3):
            sp[i]["p"]["vol"] = round(sp[i]["p"]["vol"] * 0.8, 3)
            sp[i]["p"]["rev"] = min(1.0, sp[i]["p"].get("rev", 0) + 0.2)
        sp[0]["p"]["drive"] = 0.0
        projekt["g"].update(rev_size=0.95, rev_damp=0.3, drive=0.0, dly_fb=0.55)
    elif art == "Dunkel":
        if not psy and r.random() < 0.7:
            melodie_instr(INSTR_DUNKEL)
        dunkle = [k for k in klang.auswahl("atmo") if klang.stimmung(k, grundton) is not None and (klang.merkmal(k) or {}).get("hell", 9999) < 900]
        if dunkle and psy < 2:
            setz(6, "Dunkel", r.choice(geschmack.filtern(dunkle)), "ton", mal=0.9, rev=0.55, sc=0.4)
            projekt["_flaeche"] = True
        if sp[5]["p"]["typ"] >= 0.5:
            sp[5]["p"].update(okt=0, drive=min(1.0, sp[5]["p"].get("drive", 0.3) + 0.1))
        projekt["g"].update(filter=0.45, rev_damp=0.65, drive=min(0.5, projekt["g"].get("drive", 0) + 0.06))
    elif art == "Minimal":
        for i in range(1, NT):
            sp[i]["p"]["rev"] = round(sp[i]["p"].get("rev", 0) * 0.45, 3)
            sp[i]["p"]["dly"] = round(sp[i]["p"].get("dly", 0) * 0.6, 3)
    elif art == "Wild":
        projekt["g"]["drive"] = min(0.6, projekt["g"].get("drive", 0) + 0.12)
        sp[0]["p"]["drive"] = min(1.0, sp[0]["p"].get("drive", 0) + 0.1)
        if sp[5]["p"]["typ"] >= 0.5:
            sp[5]["p"].update(res=min(0.85, sp[5]["p"].get("res", 0.7) + 0.05), drive=min(1.0, sp[5]["p"].get("drive", 0.3) + 0.15))
    # (ab 1.46) Für die Aufgabe der Melodie-Spur ist keine Synth-Sorte mehr erlaubt (alle verbannt, oder so viele, dass sie als
    # aufgegeben gilt): eine Aufnahme statt des Synths. Nur das Genre Acid behält seine 303 – dort in der zahmsten Fassung
    # (synth_bann). Bis 1.45 fiel der Würfel hier still auf eine verbannte Sorte zurück.
    projekt.pop("synth_hinweis", None)
    if sp[5]["p"]["typ"] >= 0.5 and stil != "Acid" and geschmack.synth_alle_verbannt(sp[5]["name"]):
        rolle_alt = sp[5]["name"]
        melodie_instr(INSTR_DUNKEL + INSTR_MELODIE if art == "Dunkel" else INSTR_MELODIE, auch_kennstimme=True)
        if sp[5]["p"]["typ"] < 0.5:
            projekt["synth_hinweis"] = [f"Melodie: eine Aufnahme statt des Synths – die Synth-Sorten „{rolle_alt}“ sind verbannt"]


def _art_muster(r, p, art):
    """Minimal dünnt aus, Wild legt nach – auf den fertigen zwölf Mustern."""
    if art == "Minimal":
        for nr, m in enumerate(p["muster"][:13]):
            voll = nr in (2, 6, 7, 8)
            m["spuren"][7] = [None] * len(m["spuren"][7])
            if not voll:
                m["spuren"][5] = [None] * len(m["spuren"][5])
            for t in (2, 3):                                   # Hats und Percussion: jede zweite Nebennote raus
                for i, s in enumerate(m["spuren"][t]):
                    if s and i % 4 != 2 and r.random() < 0.55:
                        m["spuren"][t][i] = None
            if nr not in (2, 8):
                m["spuren"][6] = [s if (s and i % 16 < 8) else None for i, s in enumerate(m["spuren"][6])]
    elif art == "Wild":
        for nr, m in enumerate(p["muster"][:13]):
            if nr in (0, 3, 10, 11):
                continue
            n = m["len"]
            for i in (n - 4, n - 3, n - 2, n - 1):             # Wirbel am Ende (nicht im Dub und Dubstep: Hat-Wirbel gehören dem Trap)
                if m["spuren"][2][i] is None and p.get("stil") not in ("Dub", "Dubstep"):
                    m["spuren"][2][i] = list(schritt(vel=70 + 8 * (i % 4), ratch=2 if i >= n - 2 else 1))
            for i in r.sample([3, 6, 11, 14, 19, 22, 27, 30], 3):
                if i < n and m["spuren"][3][i] is None:
                    m["spuren"][3][i] = list(schritt(vel=r.choice([64, 80, 96]), prob=80))
            if m["spuren"][0][0] and r.random() < 0.6 and m["spuren"][0][n - 5] is None:
                m["spuren"][0][n - 5] = list(schritt(vel=86, prob=70))
            for i in r.sample(range(1, n, 2), 2):
                if m["spuren"][1][i] is None:
                    m["spuren"][1][i] = list(schritt(vel=52, prob=60))


def _klaenge(r, projekt, stil):
    setz = _klaenge_grund(r, projekt, stil)
    _art_klaenge(r, projekt, stil, setz)
    _ausreisser(projekt, stil)


# ---- Synth-Klänge nach Geschmack (ab 1.37): Verbanntes meiden, Gutes bevorzugen ----
# Kennung und Stufen stehen in geschmack.py („synth/Acid Säge hell scharf“). Der Würfel baut die Synth-Spuren wie immer und
# sieht erst danach nach: ist diese Sorte verbannt, weicht er auf die nächstgelegene aus (erst weniger Biss, dann eine andere
# Klangfarbe, zuletzt eine andere Welle); gibt es für die Aufgabe gut Bewertetes, nimmt er öfter das – mit den Einstellungen von damals.
SYNTH_GUT_ANTEIL = 0.4                                 # so oft wird eine als gut gemerkte Sorte statt der gewürfelten genommen
SYNTH_MEIDEN_AB = -2.0                                 # Punkte aus bewerteten Würfen: ab hier wird die Sorte meist gemieden


def synth_nachbarn(stufen):
    """Alle anderen Sorten (Welle, Klangfarbe, Biss), die nächstgelegene zuerst. Sanfter und dunkler liegt näher als
    schärfer und heller – wer etwas verbannt, dem war es selten zu zahm."""
    w0, t0, b0 = stufen
    alle = []
    for w in range(len(geschmack.SYNTH_WELLEN)):
        for t in range(3):
            for b in range(3):
                if (w, t, b) == (w0, t0, b0):
                    continue
                weit = abs(b - b0) + 1.2 * abs(t - t0) + (1.6 if w != w0 else 0.0) + (0.3 if b > b0 else 0.0) + (0.3 if t > t0 else 0.0) \
                    + (0.5 if w == 2 and w0 != 2 else 0.0) \
                    - (0.2 if w == 3 and w0 != 3 else 0.0)        # (auf Sinus nur zur Not: der klingt nach Bass, nicht nach Melodie – das Dreieck ist die weiche Wahl)
                alle.append((weit, (w, t, b)))
    return [x for _, x in sorted(alle)]


def synth_setzen(spur, stufen, r=random):
    """Die Spur auf diese Sorte stellen – nur, was sich ändern muss (Welle; Filter und Resonanz in die Mitte der neuen Stufe).
    Wird sie dunkler oder weicher, gehen Filter-Hüllkurve und Akzent mit (sonst reißt die Hüllkurve das Filter gleich wieder auf)."""
    q = spur["p"]
    w0, t0, b0 = geschmack.synth_stufen(q)
    w, t, b = stufen
    if w != w0:
        q["wave"] = w
    if t != t0:
        q["cut"] = round(geschmack.SYNTH_TON_MITTE[t] + r.uniform(-0.03, 0.03), 3)
        if t < t0:
            q["envmod"] = round(min(float(q.get("envmod", 0.3)), 0.45 if t == 1 else 0.35), 3)
    if b != b0:
        q["res"] = round(geschmack.SYNTH_BISS_MITTE[b] + r.uniform(-0.05, 0.05), 3)
        if b < b0:
            q["accent"] = round(min(float(q.get("accent", 0.6)), 0.7), 3)


def synth_ausweichen(spur, r=random):
    """Die Sorte dieser Synth-Spur ist verbannt: auf die nächstgelegene stellen, die erlaubt ist (weder verbannt noch in einer
    gemiedenen Richtung, geschmack.synth_erlaubt). → neue Kennung (oder None, wenn die Spur kein Synth ist oder für diese
    Aufgabe keine Sorte mehr erlaubt ist – dann stellt synth_bann die dunkelste, weichste Fassung ein)."""
    k = geschmack.synth_kennung(spur)
    teile = geschmack.synth_teile(k) if k else None
    if not teile:
        return None
    g = geschmack.synth_gemieden()
    for stufen in synth_nachbarn(teile[1]):
        if geschmack.synth_erlaubt(teile[0], stufen, g):
            synth_setzen(spur, stufen, r)
            return geschmack.synth_kennung(spur)
    return None


# ---- Der Bann gilt am Endzustand (ab 1.46) ----
# Belegt an den Bewertungen vom 15.12.2026: alle 27 Sorten der Aufgabe „Acid“ verbannt (eine nach der anderen, in 90 Sekunden) –
# und der nächste Wurf brachte wieder „Acid Säge dunkel scharf“. Nachgestellt (200 Würfe je Stil): mit dieser Liste trug in
# Dark Psy, Psycore, Psytrance, Psy-Bounce, Hi-Tech und Acid JEDER Wurf mit Synth-Melodie eine verbannte Sorte; mit einer Liste,
# die nur die hellen und scharfen Sorten verbannt, fuhren Filterfahrt, Regie und zweite Stimme sie in 30–100 % der Würfe wieder
# hinein. synth_bann() ist deshalb der letzte Schritt des Würfels und läuft nach jeder späteren Änderung an einer Synth-Stimme.
def _fahrt_begrenzen(projekt, i, kennwert, d_alt, grenze):
    """Aufgezeichnete Fahrten p:<i>:<kennwert> aller Muster um d_alt verschieben und bei grenze deckeln"""
    for m in projekt.get("muster", []):
        fahrt = (m.get("auto") or {}).get(f"p:{i}:{kennwert}")
        if isinstance(fahrt, dict):
            for s_ in fahrt:
                try:
                    fahrt[s_] = round(max(0.02, min(grenze, float(fahrt[s_]) + d_alt)), 3)
                except (TypeError, ValueError):
                    pass


def synth_bann(projekt, r=None, zweit_auch=True):
    """Letzte Prüfung am fertigen Track: keine Synth-Stimme klingt als verbannte oder gemiedene Sorte – auch nicht über eine
    Filterfahrt, die Regie, den Bogen oder die zweite Stimme, und nicht knapp unter einer Schwelle, hinter der Verbanntes liegt.
      • verbannte Sorte → die nächstgelegene erlaubte; ist für die Aufgabe keine mehr erlaubt, die dunkelste, weichste Fassung
      • aufgezeichnete Filter-/Resonanz-Fahrten der Spur fahren mit und werden gedeckelt
      • projekt["synth_raum"] = {"5": [Filter, Resonanz]}: so weit dürfen Regie und Bogen die Stimme noch öffnen (regie.py)
      • zweite Stimme: leiht sie sich eine andere Welle, die nicht sein darf → dieselbe Welle wie die Melodie
    → Liste der Änderungen [(Spur, Kennung vorher, Kennung nachher)]; ohne Synth-Urteile ändert sich nichts."""
    projekt.pop("synth_raum", None)
    hinweis = [h for h in (projekt.get("synth_hinweis") or []) if not str(h).startswith("Synth ")]
    g = geschmack.synth_gemieden()
    if not g["raus"]:
        projekt.pop("synth_hinweis", None)
        return []
    r = r or random.Random(f"{projekt.get('stil')}/{projekt.get('saat')}/bann")
    aend, raum = [], {}
    for i, spur in enumerate(projekt["spuren"]):
        k = geschmack.synth_kennung(spur)
        teile = geschmack.synth_teile(k) if k else None
        if not teile:
            continue
        rolle, stufen = teile
        q = spur["p"]
        cut0, res0 = float(q.get("cut", 1.0)), float(q.get("res", 0.1))
        if geschmack.synth_alle_verbannt(rolle, g):
            # Die Aufgabe ist ganz verbannt (oder aufgegeben) und spielt trotzdem als Synth – im Genre Acid, auf einer festgehaltenen
            # Spur, im laufenden Track: so zahm wie möglich (Dreieck, dunkel, weich, wenig Zerre) – und es steht in der Wurfkarte
            ziel = (stufen[0] if rolle in geschmack.SYNTH_BASS_ROLLEN else 3, 0, 0)
            q["drive"] = round(min(float(q.get("drive", 0.0)), 0.2), 3)
            hinweis.append(f"Synth „{rolle}“: jede Sorte ist verbannt – hier die dunkelste, weichste Fassung")
            if stufen != ziel:
                synth_setzen(spur, ziel, r)
        elif not geschmack.synth_erlaubt(rolle, stufen, g):
            ziel = next((s_ for s_ in synth_nachbarn(stufen) if geschmack.synth_erlaubt(rolle, s_, g)), None)
            if ziel is not None:
                synth_setzen(spur, ziel, r)
        # knapp unter einer Schwelle, hinter der Verbanntes liegt: Abstand halten (sonst klingt es wie die verbannte Sorte)
        w, t, b = geschmack.synth_stufen(q)
        if geschmack.synth_alle_verbannt(rolle, g):    # (die zahmste Fassung bleibt, wo sie ist: mitten in „dunkel“ und „weich“, ohne Fahrt nach oben)
            raum[str(i)] = [0.0, 0.0]
            _fahrt_begrenzen(projekt, i, "cut", float(q.get("cut", 1.0)) - cut0, float(q.get("cut", 1.0)))
            _fahrt_begrenzen(projekt, i, "res", float(q.get("res", 0.1)) - res0, float(q.get("res", 0.1)))
            if geschmack.synth_kennung(spur) != k:
                aend.append((i, k, geschmack.synth_kennung(spur)))
            continue
        if t < 2 and not geschmack.synth_erlaubt(rolle, (w, t + 1, b), g):
            oben = geschmack.SYNTH_TON_GRENZEN[t] - geschmack.SYNTH_ABSTAND_TON
            if float(q.get("cut", 1.0)) > oben:
                q["cut"] = round(oben - r.uniform(0.0, 0.02), 3)
        if b < 2 and not geschmack.synth_erlaubt(rolle, (w, t, b + 1), g):
            oben = geschmack.SYNTH_BISS_GRENZEN[b] - geschmack.SYNTH_ABSTAND_BISS
            if float(q.get("res", 0.1)) > oben:
                q["res"] = round(oben - r.uniform(0.0, 0.03), 3)
        d_cut, d_res = geschmack.synth_spielraum(spur, g)
        cut1, res1 = float(q.get("cut", 1.0)), float(q.get("res", 0.1))
        _fahrt_begrenzen(projekt, i, "cut", cut1 - cut0, min(1.0, cut1 + d_cut))
        _fahrt_begrenzen(projekt, i, "res", res1 - res0, min(1.0, res1 + d_res))
        if d_cut < 1.0 or d_res < 1.0:
            raum[str(i)] = [d_cut, d_res]
        k1 = geschmack.synth_kennung(spur)
        if k1 != k or abs(cut1 - cut0) > 1e-6 or abs(res1 - res0) > 1e-6:
            aend.append((i, k, k1))
    if raum:
        projekt["synth_raum"] = raum
    if zweit_auch:
        _zweit_bann(projekt, g)
    projekt.pop("synth_hinweis", None)
    if hinweis:
        projekt["synth_hinweis"] = hinweis
    return aend


def _zweit_bann(projekt, g=None):
    """Die zweite Stimme spielt den Synth ihrer Quell-Spur – mit anderer Welle und eigenem Filter-Versatz. Wäre das eine Sorte,
    die nicht sein darf: dieselbe Welle wie die Quelle, und nie heller als sie."""
    z = projekt.get("zweit")
    if not isinstance(z, dict):
        return
    if str(z.get("klang") or ""):                      # (ab 1.54) sie hat einen eigenen Klang – eine Aufnahme, keine Synth-Sorte
        return
    g = g if g is not None else geschmack.synth_gemieden()
    if not g["raus"]:
        return
    try:
        qu = 6 if int(z.get("quelle", 5)) == 6 else 5
        sp = projekt["spuren"][qu]
        q = sp["p"]
        if float(q.get("typ", 0)) < 0.5:
            return
        rolle = geschmack.synth_teile(geschmack.synth_kennung(sp))[0]

        def darf(welle, versatz):
            probe = dict(q, cut=float(q.get("cut", 1.0)) + versatz)
            if welle >= 0:
                probe["wave"] = welle
            return geschmack.synth_erlaubt(rolle, geschmack.synth_stufen(probe), g)

        welle, versatz = int(z.get("welle", -1)), float(z.get("cut", 0.0))
        for w_, v_ in ((welle, versatz), (welle, min(versatz, -0.1)), (-1, versatz), (-1, min(versatz, 0.0)), (-1, 0.0)):
            if darf(w_, v_):
                z["welle"], z["cut"] = w_, round(v_, 3)
                return
        z["welle"], z["cut"] = -1, 0.0                 # (wie die Quelle – die ist geprüft)
    except (KeyError, TypeError, ValueError, IndexError):
        pass


def _synth_geschmack(projekt, stil):
    if not geschmack.synth_bewertet():                 # nichts bewertet: der Wurf bleibt Bit für Bit, wie er war
        return
    r = random.Random(f"{stil}/{projekt.get('saat')}/synth")        # eigener Würfel: der Rest des Wurfs bleibt, wie er ist
    s = geschmack.laden()
    gemieden, punkte = geschmack.synth_gemieden(), (s["punkte"] if geschmack.EINFLUSS else {})
    for i, spur in enumerate(projekt["spuren"]):
        k = geschmack.synth_kennung(spur)
        teile = geschmack.synth_teile(k) if k else None
        if not teile:
            continue
        rolle, cut_vorher = teile[0], float(spur["p"].get("cut", 1.0))
        gute = sorted(g for g, n in s["gut"].items() if n and g.startswith(f"synth/{rolle} ") and geschmack.synth_teile(g))
        if not geschmack.synth_erlaubt(rolle, teile[1], gemieden) or (punkte.get(k, 0.0) <= SYNTH_MEIDEN_AB and r.random() < 0.6):
            ziel = r.choice(gute) if (gute and r.random() < 0.5) else None
            if ziel:
                synth_setzen(spur, geschmack.synth_teile(ziel)[1], r)
            else:
                synth_ausweichen(spur, r)
        elif gute and k not in gute and r.random() < SYNTH_GUT_ANTEIL:
            ziel = r.choices(gute, [s["gut"][g] for g in gute])[0]
            synth_setzen(spur, geschmack.synth_teile(ziel)[1], r)
        k = geschmack.synth_kennung(spur)
        gemerkt = geschmack.einstellung(k, i) if (k and s["gut"].get(k)) else None
        if gemerkt:                                    # „gut“ bewertet: so, wie er damals eingestellt war
            vorher = geschmack.synth_stufen(spur["p"])
            for k_, v_ in gemerkt.items():
                if k_ in geschmack.SYNTH_REGLER and k_ in spur["p"]:
                    spur["p"][k_] = v_
            if geschmack.synth_stufen(spur["p"]) != vorher:      # (die gemerkten Werte gehören zu einer anderen Sorte: nicht anwenden)
                synth_setzen(spur, vorher, r)
        d_cut = float(spur["p"].get("cut", 1.0)) - cut_vorher
        if abs(d_cut) > 1e-6:                          # aufgezeichnete Filterfahrten dieser Spur fahren mit (sonst sprängen sie zurück)
            for m in projekt.get("muster", []):
                fahrt = (m.get("auto") or {}).get(f"p:{i}:cut")
                if isinstance(fahrt, dict):
                    for s_ in fahrt:
                        fahrt[s_] = round(max(0.0, min(1.0, float(fahrt[s_]) + d_cut)), 3)


# ---- Ausreißer: ganz selten spielt eine Spur etwas, das nicht zum Stil gehört – ein verspielter Zufallsmoment ----
AUSREISSER = 0.025                                     # je Spur (Hat, Perc/Offen, Melodie, FX): rund jeder zehnte Wurf hat einen
AUSREISSER_TONAL = ("ton", "taste", "saite", "blas", "streich")


def _ausreisser(projekt, stil):
    r = random.Random(f"{stil}/{projekt.get('saat')}/ausreisser")   # eigener Würfel: der Rest des Wurfs bleibt, wie er ist
    sp = projekt["spuren"]
    grundton = int(projekt.get("grundton", 0)) % 12
    projekt["ausreisser"] = []
    for i, gruppe in ((2, "hat"), (3, None), (5, "tonal"), (7, "fx")):
        q = sp[i]["p"]
        if r.random() >= AUSREISSER or q.get("typ", 0) >= 0.5:
            continue
        if stil == "Dub" and i == 3 and sp[i]["name"] == "Bubble":     # (die Orgel-Bubble bleibt eine Orgel – sie spielt Töne, keine Trommel)
            continue
        if gruppe is None:
            gruppe = "hat" if sp[i]["name"] == "Offen" else "perc"
        if gruppe == "tonal":                          # ein anderes Instrument – aber gestimmt und in der Lage der Melodie
            vorrat = []
            for g_ in AUSREISSER_TONAL:
                for k in ohne_geschrei(klang.auswahl(g_)):
                    m, st = klang.merkmal(k), klang.stimmung(k, grundton)
                    if m and st is not None and 55 <= m["ton"] + st <= 86 and 0.15 <= m.get("lang", 0) <= 3.0:
                        vorrat.append((k, st))
            if not vorrat:
                continue
            k, st = r.choice(vorrat)
            q.update(tune=st, keyref=grundton, folgt=1)
        else:
            vorrat = [k for k in ohne_geschrei(klang.auswahl(gruppe) + (klang.auswahl("perc") if gruppe == "fx" else []))
                      if (klang.merkmal(k) or {}).get("lang", 9) <= (3.0 if gruppe == "fx" else 0.8)]
            if not vorrat:
                continue
            k = r.choice(vorrat)
            skala_ = SKALEN.get(projekt.get("skala")) or SKALEN["Moll"]
            st = (klang.stimmung(k, grundton, (0,)) if gruppe == "fx" else klang.stimmung(k, grundton, tuple(skala_), weit=2.0, sicher=0.7))
            q.update(tune=st or 0, keyref=grundton, folgt=2 if st is not None else 0)      # wie im Stil: was einen Ton hat, wird gestimmt
        q["sample"], sp[i]["eigen"] = klang.platz(k)
        rolle = {"hat": "offen" if sp[i]["name"] == "Offen" else "hat", "perc": "perc", "fx": "fx", "tonal": "ton"}[gruppe]
        q["vol"] = round(min(1.15, klang.pegel(k, rolle) * (0.9 if rolle in ("ton", "fx") else 1.0)), 3)
        projekt["ausreisser"].append(sp[i]["name"])


def _klaenge_grund(r, projekt, stil):
    d = STILE[stil]
    sp = projekt["spuren"]

    grundton = int(projekt.get("grundton", 0)) % 12
    skala = SKALEN.get(projekt.get("skala")) or SKALEN["Moll"]

    laut_mal = {1: 1.4, 2: 1.45, 3: 1.1}.get(STILE.get(stil, {}).get("ruhig", 0), 1.0)
    if STILE.get(stil, {}).get("hiphop"):              # wenige, luftige Spuren: sonst gut 6 dB leiser als der Rest
        laut_mal = 1.6

    def setz(i, name, kennung=None, rolle=None, **p):
        """rolle: der Klang bekommt den Pegel, der zu seiner Aufgabe passt, und wird – wenn er einen Ton hat – in die Tonart gestimmt"""
        sp[i]["name"] = name
        sp[i]["eigen"] = ""
        sp[i]["p"] = dict(P_STANDARD)
        if kennung:
            p["typ"] = 0
            p["sample"], sp[i]["eigen"] = klang.platz(kennung)
            if rolle:
                p["vol"] = klang.pegel(kennung, rolle) * p.pop("mal", 1.0)
                if rolle == "kick":                    # Kick auf Grundton oder Quinte – höchstens drei Halbtöne weit
                    st = klang.stimmung(kennung, grundton, (0, 7), weit=3.0, sicher=0.6)
                    p.update(tune=st or 0, keyref=grundton, folgt=2 if st is not None else 0)
                elif rolle in ("ton", "fx"):           # Flächen und tonale Effekte genau auf den Grundton
                    st = klang.stimmung(kennung, grundton, (0,))
                    p.update(tune=st or 0, keyref=grundton, folgt=(1 if rolle == "ton" else 2) if st is not None else 0)
                elif rolle == "perc":                  # Trommeln mit Ton auf den nächsten Skalenton
                    st = klang.stimmung(kennung, grundton, tuple(skala), weit=2.0, sicher=0.7)
                    p.update(tune=st or 0, keyref=grundton, folgt=2 if st is not None else 0)
        p.pop("mal", None)
        if laut_mal != 1.0 and "vol" in p:             # die Ruhigen waren gut 6 dB leiser als der Rest – beim Wechsel fiel die Lautstärke ab
            p["vol"] = round(min(1.15, float(p["vol"]) * laut_mal), 3)
        sp[i]["p"].update(p)
        gemerkt = geschmack.einstellung(kennung, i) if kennung else None
        if gemerkt:                                        # „gut“ bewertet: so, wie er damals eingestellt war (in dieser Tonart, bei diesem Pegel)
            q = sp[i]["p"]
            for k_, v_ in gemerkt.items():
                if k_ == "tune_d":
                    q["tune"] = max(-24.0, min(24.0, q.get("tune", 0) + v_))
                elif k_ == "vol_f":
                    q["vol"] = round(max(0.03, min(1.2, q.get("vol", 0.5) * v_)), 3)
                elif k_ in q:
                    q[k_] = v_

    psy = d.get("psy", 0)
    if d.get("hiphop"):
        _klaenge_hiphop(r, projekt, stil, setz)
        return setz
    if stil == "Dub":
        dub.klaenge(r, projekt, setz)
        return setz
    if d.get("ruhig"):
        _klaenge_ruhig(r, projekt, stil, setz)
        return setz
    gute_snares, zu, auf = set(klang.snares()), stilecht(stil, "hat", klang.becken("zu")), stilecht(stil, "hat", klang.becken("offen"))

    def passend(liste, erlaubt):
        return [k for k in liste if k in erlaubt] or sorted(erlaubt) or liste

    if d.get("welle"):
        _klaenge_welle(r, projekt, stil, setz, d["welle"])
        return setz
    setz(0, "Kick", _nimm(r, KICKS[stil] + (_da(("kick Zen",)) if psy in (2, 4) else [])), "kick", drive=d["kickdrive"], decay=d.get("kickdecay", 1.0))
    if psy:
        setz(1, "Snare", _nimm(r, passend(HITECH_SNARES if psy == 3 else PSY_SNARES, gute_snares)), "snare", mal=0.85, rev=0.3 * d["hall"], dly=0.15)
    elif d["snare"] == "rim":
        setz(1, "Rim", _nimm(r, SNARES["rim"]), "snare", mal=0.8, rev=0.5, dly=0.3)
    else:
        # meist ein bewährter Klang für den Stil, manchmal irgendeiner aus allen, die als Snare taugen
        wahl = stilecht(stil, "snare", sorted(gute_snares)) if r.random() < 0.25 else passend(SNARES[d["snare"]], gute_snares)
        setz(1, "Snare" if d["snare"] == "off" else "Clap", _nimm(r, wahl), "snare", rev=0.36 * d["hall"])
    setz(2, "Hat", _nimm(r, passend((HITECH_HATS if psy == 3 else PSY_HATS) + (_da(("hat Zen",)) if psy in (2, 4) else []), set(zu) | set(HITECH_HATS) | set(_da(("hat Zen",)))) if psy else zu), "hat", pan=-0.15, sc=0.2, cut=0.94, var=0.15 if psy else 0)
    if psy:                                            # Psy: treibende Trommeln statt offener Hat
        zen_perc = _da(("perc Zen",)) if psy in (2, 4) else []      # Dark Psy und Psycore: am liebsten aus dem eigenen Pack
        setz(3, "Perc", _nimm(r, zen_perc if (zen_perc and r.random() < 0.8) else
                              [f"frei/perc Tribal {i}" for i in range(1, 5)] + [f"frei/perc FM Tom {i}" for i in range(1, 5)]
                              + [f"frei/perc Metall {i}" for i in range(1, 5)] + ["frei/perc Darbuka 2", "frei/perc Rahmentrommel 1"]),
             "perc", pan=0.2, sc=0.2, rev=0.3, dly=0.25, var=0.25)
    elif d["hat"] == "16" or r.random() < 0.5:
        setz(3, "Offen", _nimm(r, auf), "offen", pan=0.2, sc=0.3, rev=0.15, cut=0.94, decay=r.choice([0.3, 0.45, 0.6]))
    else:                                              # statt offener Hat: irgendeine Percussion – Tabla, Conga, Holz, Blip …
        kurz = stilecht(stil, "perc", [k for k in klang.auswahl("perc") if (klang.merkmal(k) or {}).get("lang", 9) <= 0.7])
        setz(3, "Perc", _nimm(r, kurz), "perc", pan=0.2, sc=0.2, rev=0.25, dly=r.choice([0, 0.2]))
    if d["bass"] == "tief":
        # (Sinus allein war auf kleinen Boxen unhörbar: Säge hinter dem Tiefpass, etwas Sättigung – rund, aber mit Obertönen)
        setz(4, "Bass", typ=1, wave=0, okt=0, cut=0.3, envmod=0.1, decay=0.8, rel=0.3, sub=0.6, vol=0.75, sc=0.7, drive=0.2)
    elif psy:                                          # kurzer, trockener Roll-Bass – das Herz von Psy
        # Bis 1.58 war die Sorte dieses Basses in ALLEN 40 gemessenen Würfen dieselbe („synth/Bass Säge dunkel kernig“):
        # Welle fest, Filter 0,27–0,33 (immer „dunkel“), Resonanz fest 0,35 (immer „kernig“). Der rollende Psy-Bass bleibt,
        # was er ist – kurz, trocken, tief – aber seine Farbe darf wechseln (ab 1.59).
        # Die Welle bleibt die Säge (ab 1.60): ein kurzes, helles Rechteck bringt zu wenig Grundton mit – Dark Psy Saat 27 fiel
        # damit auf sub −15,4 dB (Korridor ab −12,5), auch mit mehr Sub und ohne scharfe Resonanz. Die Farbe wechselt über
        # Filter und Resonanz; das sind vier Sorten statt der einen bis 1.58 („Säge dunkel/warm × weich/kernig“).
        welle_ = 0
        cut_ = r.uniform(0.24, 0.42)
        # Der Sub hängt am Filter: ein helleres Filter bringt weniger Grundton mit – mehr Sub holt das zurück, ohne dass der
        # Bass weicher wird (er sitzt unter dem Filter, nicht darin).
        # Resonanz höchstens „kernig“ (ab 1.60): eine scharfe Resonanz auf dem Bass macht eine Spitze in den Mitten und frisst
        # den Grundton – Dark Psy Saat 27 („Rechteck warm scharf“) fiel damit auf sub −15,4 dB (Korridor ab −12,5). Der
        # rollende Psy-Bass ist kein Quietscher; die Farbe wechselt über Welle und Filter.
        setz(4, "Bass", typ=1, wave=welle_, okt=0, cut=cut_, res=r.choice([0.22, 0.30, 0.35, 0.35, 0.45]),
             envmod=r.uniform(0.44, 0.58), fdecay=r.uniform(0.1, 0.15), decay=r.uniform(0.14, 0.19), rel=0.03,
             sub=round(min(0.5, 0.2 + 0.7 * max(0.0, cut_ - 0.26)), 3),
             vol=0.85, sc=0.6, drive=0.3 + d["zerre"])
    elif d["bass"] == "rumpel":                         # Techno: tief, dunkel, klingt ein wenig nach
        setz(4, "Bass", typ=1, wave=0, okt=0, cut=r.uniform(0.32, 0.4), res=0.15, envmod=0.25, fdecay=0.3, decay=0.55, rel=0.12,
             sub=0.7, vol=0.85, sc=0.6, drive=0.22)
    elif d["bass"] == "bounce":                         # Psy-Bounce: trocken und kurz wie im Psy, aber er hüpft
        setz(4, "Bass", typ=1, wave=0, okt=0, cut=r.uniform(0.3, 0.36), res=0.3, envmod=0.5, fdecay=0.14, decay=0.2, rel=0.04,
             sub=0.35, vol=0.85, sc=0.55, drive=0.28)
    elif d["bass"] == "roll":
        setz(4, "Bass", typ=1, wave=0, okt=0, cut=0.36, res=0.25, envmod=0.4, fdecay=0.18, decay=0.22, rel=0.05, sub=0.4,
             vol=0.8, sc=0.55, drive=0.25)
    else:
        setz(4, "Bass", typ=1, wave=r.choice([0, 1]), okt=0, cut=0.4, res=0.3, envmod=0.45, fdecay=0.28, decay=0.4, rel=0.08,
             sub=0.6, vol=0.85, sc=0.35, drive=0.3 + d["zerre"])
    # (ab 1.46) Synth-Stimmen wärmer: Filter tiefer, weniger Resonanz und Hüllkurven-Hub, weniger Zerre hinter dem Filter – gemessen
    # saß das Schrille bei 2–5 kHz (Resonanz-Spitze, die mit der Hüllkurve hochfährt, dahinter die Zerre). Die Zahl der Würfelzüge
    # bleibt, nur die Bereiche wandern: der Rest des Wurfs (Noten, Drums) ist je Saat derselbe wie vorher.
    setz(5, "Acid", typ=1, wave=r.choice([0, 0, 1]), okt=1, cut=r.uniform(0.28, 0.4), res=r.uniform(0.62, 0.78), envmod=r.uniform(0.4, 0.58),
         fdecay=r.uniform(0.2, 0.4), decay=0.5, rel=0.06, glide=0.25, accent=0.8, drive=round(0.24 + 0.8 * d["zerre"], 3), vol=0.55, dly=0.3,
         rev=0.12, sc=0.25)
    if psy:
        sp[5]["p"].update(glide=0.35, dly=0.45, rev=0.25, wave=r.choice([0, 1, 1]))
    if stil in ("Tekk", "Hardtekk"):                   # Tekk/Hardtekk: ein hüpfender, rauer Lead (Rechteck, wenig Resonanz) – die Quietsch-Linie gehört dem Acid
        sp[5]["name"] = "Lead"
        sp[5]["p"].update(wave=1, res=r.uniform(0.3, 0.48), envmod=r.uniform(0.28, 0.4), glide=0.12, fat=0.45,
                          drive=min(1.0, sp[5]["p"].get("drive", 0.4) + (0.15 if stil == "Hardtekk" else 0.0)))
    if stil == "Techno":                               # Techno: kurze, trockene Sequenz statt quietschender Acid-Linie
        sp[5]["name"] = "Sequenz"
        sp[5]["p"].update(res=r.uniform(0.2, 0.4), envmod=r.uniform(0.2, 0.35), glide=0.0, decay=0.28, accent=0.5, wave=r.choice([1, 1, 0]),
                          cut=r.uniform(0.4, 0.5), drive=0.15, dly=0.4)
    if stil == "Psy-Bounce":                           # Psy-Bounce: der Psy-Effekt (Phaser/Flanger) wandert über die Linie
        sp[5]["p"]["fx2"] = 0.35
        projekt["g"].update(fx2_art=r.choice([0, 1]), fx2_rate=r.uniform(0.25, 0.55), fx2_tiefe=r.uniform(0.45, 0.75))
    if psy == 3:                                       # Hi-Tech: heller, quietschender, schneller Lead
        sp[5]["p"].update(okt=1, cut=r.uniform(0.36, 0.46), res=r.uniform(0.64, 0.76), envmod=r.uniform(0.5, 0.62), fdecay=r.uniform(0.14, 0.24),
                          decay=0.3, glide=0.4, dly=0.4, rev=0.15)
    elif psy == 4:                                     # Psycore: ein singender Lead für lange, tragende Töne – weich gebunden, mit Raum
        sp[5]["p"].update(okt=1, wave=r.choice([3, 0, 3]), cut=r.uniform(0.38, 0.48), res=r.uniform(0.2, 0.34), envmod=r.uniform(0.18, 0.3),
                          fdecay=r.uniform(0.4, 0.7), decay=r.uniform(0.8, 1.0), rel=r.uniform(0.25, 0.4), drive=0.2, dly=0.38, rev=0.45,
                          vol=0.5, glide=0.28, fat=0.45, accent=0.4)
        sp[4]["p"].update(cut=r.uniform(0.22, 0.27), drive=min(1.0, 0.45 + d["zerre"]), decay=0.13)
        projekt["g"].update(rev_size=0.85, dly_fb=0.6)
    if psy in (2, 4):
        # mit eigenem Klang-Pack: manchmal singt nicht der Synth, sondern eine der Lead-Gesten aus dem Pack (nur solche mit klarem
        # Ton – sie werden in die Tonart gestimmt und spielen die Melodie als kurze Rufe)
        zen_lead = [k for k in _da(("psy Zen Lead", "psy Zen Seq")) if klang.stimmung(k, grundton) is not None and 0.2 <= (klang.merkmal(k) or {}).get("lang", 0) <= 0.9]
        if zen_lead and r.random() < (0.35 if psy == 2 else 0.2):
            setz(5, "Ruf", _nimm(r, zen_lead), "ton", mal=0.85, dly=0.4, rev=0.3, sc=0.2, pan=r.uniform(-0.2, 0.2), var=0.1)
    if psy >= 2:
        fl = [k for k in klang.auswahl("atmo") if klang.stimmung(k, grundton) is not None]
        if psy == 4:                                   # nur die finsteren Flächen
            fl = [k for k in fl if any(w in k for w in CORE_FLAECHEN)] or fl
        zen_fl = _da(("atmo Zen",))
        if zen_fl and r.random() < 0.7:                # aus dem eigenen Pack: Geisterchöre, unheimliche Räume
            fl = zen_fl
        setz(6, "Dunkel", _nimm(r, fl or [], "atmo", 0.0), "ton", mal=0.9, rev=0.5, sc=0.3)
    elif stil == "Ambient-Techno":
        def _lage(k):
            m_ = klang.merkmal(k)
            st_ = klang.stimmung(k, grundton)
            return bool(m_) and st_ is not None and 58 <= m_["ton"] + st_ <= 86
        weich = [k for k in _da(AMBIENT_MELODIE) if _lage(k)]
        if weich:
            setz(5, "Melodie", r.choice(weich), "ton", mal=0.9, rev=0.6, dly=r.choice([0.4, 0.5, 0.6]), pan=r.uniform(-0.25, 0.25), sc=0.2)
        setz(6, "Fläche", typ=1, wave=0, okt=2, chord=r.choice([3, 7, 4]), fat=0.9, cut=0.5, res=0.15, envmod=0.15, fdecay=0.9,
             decay=1.0, rel=0.75, vol=0.42, rev=0.8, dly=0.4, sc=0.5)
    else:
        setz(6, "Stab", typ=1, wave=0, okt=2, chord=r.choice([1, 1, 3, 4]), fat=0.75, cut=r.uniform(0.46, 0.56), res=0.28, envmod=0.32,
             fdecay=0.25, decay=0.28, rel=0.2, vol=0.5, rev=0.45, dly=0.4, sc=0.4, pan=0.1)
    if psy:
        setz(7, "Psy", _nimm(r, psy_klaenge(psy)), "fx", rev=0.4, dly=0.45, pan=r.uniform(-0.4, 0.4), var=0.15, fx2=0.5)
        sp[5]["p"]["fx2"] = 0.3
        projekt["g"].update(fx2_art=r.choice([0, 0, 1, 2]), fx2_rate=r.uniform(0.2, 0.6), fx2_tiefe=r.uniform(0.4, 0.8))
    else:
        fx_liste = stilecht(stil, "fx", ["fx/Crash", "fx/Laser", "fx/Wumms", "fx/Sirene", "fx/Rückwärts"] + klang.auswahl("fx")
                            + (klang.auswahl("atmo") if stil == "Ambient-Techno" else []))
        setz(7, "FX", _nimm(r, fx_liste), "fx", rev=0.5, dly=0.35)
    return setz


def _klaenge_welle(r, projekt, stil, setz, welle):
    """Synthwave (1) und Darkwave (2): Trommel-Maschine der Achtziger, Synth-Bass, Arpeggio oder Klage, breite Fläche."""
    d = STILE[stil]
    dunkel = welle == 2
    setz(0, "Kick", _nimm(r, KICKS[stil]), "kick", drive=d["kickdrive"])
    setz(1, "Snare", _nimm(r, [f"frei/snare Gate {i}" for i in ((4, 5, 6, 7, 8) if dunkel else (1, 2, 3, 4, 5, 6))]), "snare", rev=0.25 * d["hall"])
    setz(2, "Hat", _nimm(r, [f"frei/hat Welle {i}" for i in range(1, 5)] + ["hat/Zu", "frei/hat Tick"]), "hat", pan=-0.15, sc=0.1, cut=0.9)
    setz(3, "Tom", _nimm(r, [f"frei/perc Tom Welle {i}" for i in range(1, 7)]), "perc", pan=0.2, rev=0.35)
    if dunkel:                                         # hohl und kalt, leicht angezerrt – trägt das ganze Stück
        setz(4, "Bass", typ=1, wave=r.choice([0, 1]), okt=0, cut=r.uniform(0.3, 0.38), res=0.25, envmod=0.3, fdecay=0.3, decay=0.4, rel=0.08,
             sub=0.3, fat=0.35, vol=0.85, sc=0.25, drive=0.3)
        setz(5, "Klage", typ=1, wave=r.choice([1, 1, 0]), okt=1, cut=r.uniform(0.4, 0.5), res=0.3, envmod=0.25, fdecay=0.5, decay=0.7, rel=0.35,
             glide=0.2, fat=0.3, vol=0.5, dly=0.55, rev=0.5, sc=0.15)
        setz(6, "Fläche", typ=1, wave=0, okt=1, chord=r.choice([3, 7, 3]), fat=0.9, cut=r.uniform(0.34, 0.42), res=0.15, envmod=0.1, fdecay=0.9,
             decay=1.0, rel=0.75, vol=0.42, rev=0.8, dly=0.3, sc=0.3)
        projekt["g"].update(dly_fb=0.55, fx2_art=0, fx2_rate=0.15, fx2_tiefe=0.5)
        projekt["spuren"][4]["p"]["fx2"] = 0.35        # der Chor-Schimmer auf dem Bass
    else:                                              # satt und warm, mit Biss beim Anschlag
        setz(4, "Bass", typ=1, wave=0, okt=0, cut=r.uniform(0.4, 0.48), res=0.2, envmod=0.4, fdecay=0.22, decay=0.32, rel=0.06,
             sub=0.4, fat=0.25, vol=0.85, sc=0.4, drive=0.12)
        setz(5, "Arp", typ=1, wave=r.choice([0, 0, 1]), okt=r.choice([1, 2]), cut=r.uniform(0.55, 0.68), res=0.25, envmod=0.3, fdecay=0.2, decay=0.3,
             rel=0.12, fat=0.5, vol=0.45, dly=0.45, rev=0.3, sc=0.25, pan=-0.1)
        setz(6, "Fläche", typ=1, wave=0, okt=1, chord=r.choice([3, 7, 4]), fat=0.95, cut=r.uniform(0.5, 0.6), res=0.15, envmod=0.15, fdecay=0.9,
             decay=1.0, rel=0.75, vol=0.42, rev=0.75, dly=0.35, sc=0.5, pan=0.1)
    setz(7, "FX", _nimm(r, ["fx/Crash", "frei/fx Swoosh", "frei/fx Swash", "frei/fx Chimes"] + [f"frei/fx Aufbau {i}" for i in (1, 2, 3)], "fx", 0.2), "fx", rev=0.6, dly=0.3)


HIPHOP_KLAENGE = {
    "Dubstep": dict(
        kick=["kick Dubstep", "kick Dubstep", "kick Boom Bap 2", "kick Mess Snappy", "kick Fat"],
        snare=["snare Dubstep", "snare Dubstep", "snare Dubstep Clap", "snare Trap Clap"],
        hat=["hat Dubstep zu", "hat Trap zu", "hat 505 zu"],
        offen=["hat Dubstep offen", "hat Trap offen"],
        bass=["bass Growl", "bass Reese"],
        melodie=["ton Bell", "ton Glocke weich", "streich Geigen", "blas Querflöte", "ton Glockenspiel", "taste Flügel", "ton Chip", "ton Kalimba"],
        akkord=["atmo Dubstep Fläche"],
        fx=["fx Impact", "fx Riser", "fx Sub Drop", "fx Yoi", "fx Impact"]),
    "Glitch-Hop": dict(
        kick=["kick Glitch", "kick Glitch", "kick Boom Bap", "kick 505", "kick Linn"],
        snare=["snare Glitch", "snare Glitch", "snare Boom Bap", "snare 505"],
        hat=["hat Glitch zu", "hat 505 zu", "hat Linn zu kurz"],
        offen=["perc Glitch Blip"],
        bass=["bass Glitch Talk", "bass Growl"],
        melodie=["ton Chip", "ton Chip", "taste Rhodes", "taste Clavi", "blas Trompete", "ton Glockenspiel", "taste Lofi Keys", "ton Vibraphon"],
        akkord=["ton Lofi Akkord"],
        fx=["fx Glitch Stotter", "fx Glitch Stotter", "fx Bandstopp", "fx Vinyl Scratch", "fx Scratch"]),
    "Boom Bap": dict(
        kick=["kick Boom Bap", "kick Lofi", "kick Akustik", "kick Linn", "kick Rhythm King", "kick Fat", "kick Jazz", "kick Staub", "kick Samt"],
        snare=["snare Boom Bap", "snare Linn", "snare Lofi 1", "snare Lofi 2", "snare Lofi Knall", "snare Staub", "snare Franken klein", "snare Rost", "snare 505",
               "snare Akustik", "snare CR78 hart"],
        hat=["hat Boom Bap", "hat Staub", "hat Lofi", "hat Linn zu", "hat Akustik", "hat Rost zu", "hat Rhythm King zu", "hat 505 zu"],
        offen=["hat Boom Bap offen", "hat Linn offen", "hat Staub offen", "hat Linn Tamburin", "hat Tamburin", "hat Rost offen", "hat 505 offen"],
        bass=["bass E-Bass", "bass Jazzbass", "bass Kontrabass", "bass Sub", "bass Warm", "bass 808 kurz"],
        melodie=["blas Trompete", "blas Posaune", "blas Tenorsax", "blas Altsax", "taste Rhodes", "taste Lofi Keys", "taste Flügel", "streich Geigen",
                 "streich Violine", "saite Jazzgitarre", "ton Vibraphon", "blas Querflöte", "taste Wurli", "taste Clavi"],
        akkord=["ton Lofi Akkord"],
        fx=["fx Scratch", "fx Vinyl Scratch", "fx Vinyl Backspin", "fx Vinyl Knistern"]),
    "Lo-Fi": dict(
        kick=["kick Lofi", "kick Staub", "kick Samt", "kick Boom Bap", "kick Akustik", "kick Soft Kick", "kick Rhythm King", "kick CR78"],
        snare=["snare Lofi 1", "snare Lofi 2", "snare Staub", "snare Schnipp", "snare Rim Boom Bap", "snare Besen 1", "snare Lofi Rim", "snare Boom Bap",
               "snare Linn Rim", "snare Rhythm King"],
        hat=["hat Staub", "hat Lofi", "hat Rassel weich", "hat Shaker klein", "hat Boom Bap", "hat Besen zu", "hat CR78 zu"],
        offen=["hat Shaker gross", "perc Holz weich", "snare Schnipp", "perc Rhythm King Claves", "hat Tamburin", "hat Linn Cabasa", "perc CR78 Guiro"],
        bass=["bass Jazzbass", "bass Kontrabass", "bass E-Bass", "bass Warm", "bass Sub"],
        melodie=["taste Lofi Keys", "taste Rhodes", "taste E-Piano", "taste Wurli", "ton Vibraphon", "saite Jazzgitarre", "saite Gitarre", "ton Kalimba weich",
                 "blas Querflöte", "taste Flügel leise", "ton Glöckchen weich", "ton Glocke weich", "blas Altsax"],
        akkord=["ton Lofi Akkord"],
        fx=["fx Vinyl Knistern", "fx Vinyl Knistern", "fx Regen", "fx Vinyl Rewind"]),
    "Trap": dict(
        kick=["kick Boom Bap 2", "kick Boom Bap 4", "kick Mess Snappy", "kick 505", "kick Linn", "kick Fat", "kick Klub"],      # kurz: die 808 trägt den Bass
        snare=["snare Trap Clap", "snare Trap", "snare Klatscher", "snare 505 Clap", "snare Linn Clap"],
        hat=["hat Trap zu", "hat 505 zu", "hat Linn zu kurz"],
        offen=["hat Trap offen", "hat 505 offen", "perc 505 Kuhglocke", "hat Linn offen"],
        bass=["bass 808 sauber", "bass 808 Zerre", "bass 808 lang", "bass 808 kurz"],
        melodie=["ton Glockenspiel", "ton Glocke weich", "ton Glöckchen weich", "blas Querflöte", "ton Marimba", "ton Xylophon", "streich Geigen", "taste Flügel",
                 "ton Kalimba", "ton Mbira", "saite Harfe", "ton Bell", "streich Violine kurz", "blas Panflöte"],
        akkord=["atmo Fläche warm", "atmo Chor", "atmo Streicher weich", "streich Geigen Tremolo", "atmo Fläche Glas", "ton Choir"],
        fx=["fx Vinyl Backspin", "fx Sog", "fx Impact", "fx Einschlag", "fx Swoosh", "fx Rückwärts"]),
}


def _klaenge_hiphop(r, projekt, stil, setz):
    """Hip-Hop: Trommeln, Bass, Melodie und Akkorde passend zur Spielart (Boom Bap, Lo-Fi, Trap)."""
    art = projekt.get("hiphop_art", "Boom Bap")
    k_ = HIPHOP_KLAENGE[art]
    grundton = int(projekt.get("grundton", 0)) % 12
    dur = projekt.get("skala") in ("Dur", "Mixolydisch", "Lydisch")

    def nimm(namen, ersatz):
        da = _da(namen)
        return r.choice(da) if da else ersatz

    def lage(namen, von, bis):
        raus = []
        for k in _da(namen):
            m, st = klang.merkmal(k), klang.stimmung(k, grundton)
            if m and st is not None and von <= m["ton"] + st <= bis:
                raus.append(k)
        return raus

    setz(0, "Kick", nimm(k_["kick"], "kick/Weich"), "kick", decay=1.0)
    setz(1, "Clap" if art == "Trap" else "Snare", nimm(k_["snare"], "snare/Snare"), "snare", rev=0.18, dly=0.0)
    setz(2, "Hat", nimm(k_["hat"], "hat/Zu"), "hat", pan=-0.15, cut=0.9, var=0.15, sc=0.1)
    perc3 = art in ("Lo-Fi", "Glitch-Hop")
    setz(3, "Perc" if perc3 else "Offen", nimm(k_["offen"], "hat/Offen"), "perc" if perc3 else "offen", pan=0.2, rev=0.2,
         **({"dly": 0.2} if art == "Glitch-Hop" else {}))
    baesse = lage(k_["bass"], 22, 46)
    if art == "Dubstep" or (art == "Glitch-Hop" and (not baesse or r.random() < 0.75)):     # Dubstep: immer der Wobble-Synth
        # der Synth-Bass mit Wobble (Filter-LFO im Takt, Rate wechselt von Ton zu Ton: siehe _wobble)
        if art == "Dubstep":
            setz(4, "Wobble", typ=1, wave=r.choice([0, 0, 1]), okt=0, cut=r.uniform(0.5, 0.62), res=r.uniform(0.35, 0.55), envmod=0.12,
                 fdecay=0.5, decay=1.0, rel=0.06, sub=0.9, fat=r.uniform(0.5, 0.9), drive=r.uniform(0.35, 0.55), glide=0.06, wob=3, vol=0.9, sc=0.2)
        else:
            setz(4, "Bass", typ=1, wave=r.choice([1, 1, 0]), okt=0, cut=r.uniform(0.38, 0.5), res=r.uniform(0.45, 0.6), envmod=0.5,
                 fdecay=0.15, decay=0.45, rel=0.06, sub=0.7, fat=0.3, drive=0.3, glide=0.08, wob=0, vol=0.88, sc=0.15)
    elif baesse:
        setz(4, "808" if art == "Trap" else "Bass", r.choice(baesse), "ton", mal=1.5 if art != "Trap" else 1.3, sc=0.1, cut=0.9)
    else:
        setz(4, "Bass", typ=1, wave=2, okt=0, cut=0.35, res=0.1, envmod=0.1, decay=0.8, rel=0.2, sub=0.8, vol=0.9, sc=0.1)
    melo = lage(k_["melodie"], 55, 86)
    setz(5, "Melodie", r.choice(melo) if melo else "perc/Handpan", "ton", mal=0.95, rev=0.3, dly=r.choice([0.15, 0.25, 0.35]),
         pan=r.uniform(-0.2, 0.2), sc=0.15)
    akk = [k for k in lage(k_["akkord"], 34, 76) if not ("Lofi Akkord" in k and ("Dur" in k or "Sus" in k) != dur and "Sus" not in k)]
    # Akkorde: echte Akkord-Aufnahmen (Lo-Fi-E-Piano) – oder der Synth mit Akkord (Einzeltöne eines Instruments wären nur der Grundton)
    if art == "Dubstep" and r.random() < 0.5:          # die dunkle Fläche aus dem Synth: breit, mit Reibung
        setz(6, "Fläche", typ=1, wave=0, okt=1, chord=r.choice([3, 3, 7]), fat=1.0, cut=0.36, res=0.12, envmod=0.05, fdecay=0.9,
             decay=1.0, rel=0.8, vol=0.36, rev=0.55, dly=0.15, sc=0.4)
    elif art == "Glitch-Hop" and r.random() < 0.6:     # kurzer Synth-Stab, gechoppt
        setz(6, "Stab", typ=1, wave=1, okt=1, chord=r.choice([3, 7, 2]), fat=0.5, cut=0.45, res=0.3, envmod=0.35, fdecay=0.18,
             decay=0.35, rel=0.12, vol=0.4, rev=0.3, dly=0.2, sc=0.3)
    elif akk and r.random() < (0.75 if art != "Trap" else 0.6):
        setz(6, "Akkord" if art == "Boom Bap" else "Fläche", r.choice(akk), "ton", mal=0.75, rev=0.35, dly=0.15, sc=0.3, pan=0.1)
    elif art == "Boom Bap":                            # kurzer E-Piano-Stab aus dem Synth
        setz(6, "Akkord", typ=1, wave=1, okt=1, chord=2 if dur else r.choice([3, 7]), fat=0.4, cut=0.38, res=0.15, envmod=0.25, fdecay=0.25,
             decay=0.45, rel=0.2, vol=0.42, rev=0.35, dly=0.15, sc=0.3)
    else:
        setz(6, "Fläche", typ=1, wave=0, okt=1, chord=2 if dur else r.choice([3, 7]), fat=0.9, cut=0.42, res=0.1, envmod=0.1, fdecay=0.9,
             decay=1.0, rel=0.7, vol=0.38, rev=0.6, dly=0.2, sc=0.3)
    setz(7, "FX", nimm(k_["fx"], "fx/Crash"), "fx", mal=0.75, rev=0.3, dly=0.2)
    projekt["g"].update(dly_fb=0.35, rev_size=0.55 if art != "Trap" else 0.7, drive=0.04 if art != "Trap" else 0.08)
    if art == "Dubstep":
        projekt["g"].update(rev_size=0.75, drive=0.1, dly_fb=0.4)
    elif art == "Glitch-Hop":
        projekt["g"].update(rev_size=0.5, drive=0.08, dly_fb=0.3, dly_time=2)


def _da(praefixe):
    """alle freien Klänge, deren Name mit einem der Anfänge beginnt („snare Staub“ → frei/snare Staub 1 …)"""
    return geschmack.filtern(ohne_geschrei(["frei/" + n for n in klang.frei_liste() if n.startswith(tuple(praefixe))]))


RUHIG = {
    1: dict(kick=["kick Samt", "kick Staub", "kick Lofi", "kick Akustik", "kick Cajon", "kick Dub 3", "kick Soft Kick", "kick Rost"],
            snare=["snare Staub", "snare Lofi 1", "snare Lofi 2", "snare Besen 1", "snare Besen 2", "snare Akustik", "snare Franken gedämpft", "snare Franken Besen",
                   "snare Schnipser", "snare Rost"],
            hat=["hat Staub 1", "hat Staub 2", "hat Staub 3", "hat Staub 4", "hat Staub 5", "hat Rassel weich", "hat Lofi 2", "hat Akustik 2", "hat Besen zu", "hat Rost zu"],
            fl=["atmo Fläche warm", "atmo Streicher weich", "atmo Chor", "atmo Fläche Glas", "taste Dub Orgel", "taste Orgel", "taste Truhenorgel"]),
    2: dict(kick=["kick Dub", "kick Rost", "kick Pauke 1", "kick Akustik", "kick Samt 3"],
            snare=["snare Dub Rim", "snare Lofi Rim", "snare Rim Holz", "snare Rost", "snare Lofi Knall", "snare Franken Rimshot"],
            hat=["hat Staub 1", "hat Staub 3", "hat Staub 5", "hat Rost zu", "hat Akustik 2", "hat Lofi 2", "hat Rassel weich"],
            fl=["ton Dub Akkord", "taste Dub Orgel 2", "taste Dub Orgel 3", "saite E-Gitarre kurz", "taste Clavi"]),
    3: dict(kick=["kick Dub 1", "kick Dub 3", "kick Samt", "kick Soft Kick", "kick Pure"],
            snare=["snare Dub Rim", "snare Schnipser", "snare Lofi Rim", "snare Rim Holz"],
            hat=["hat Staub 1", "hat Staub 2", "hat Staub 3", "hat Staub 4", "hat Staub 5", "hat Rassel weich"],
            fl=["ton Dub Akkord"]),
}
RUHIG_PERC = ["perc Conga V", "perc Bongo hoch", "perc Bongo tief", "perc Shaker V", "perc Tamburin V", "perc Djembe", "perc Darbuka S", "perc Cajon G", "perc Bobobo",
              "perc Dub Tom", "perc Tropfen", "perc Holz weich", "perc Guiro V", "perc Claves V", "perc Tumba", "perc Agogo V", "perc Triangel V", "perc Cabasa V",
              "perc Udu", "perc Tabla Tun", "perc Rahmentrommel Hand", "perc Darbuka leise", "perc Maultrommel"]     # (Welt-Klänge, ab 1.35)
RUHIG_BASS = ["bass Sub", "bass Dub", "bass Warm", "bass Reese weich", "bass Kontrabass", "bass E-Bass", "bass Jazzbass", "bass FM Tief"]
RUHIG_MELODIE = ["taste Rhodes", "taste E-Piano", "taste Flügel", "taste Klavier", "taste Wurli", "taste Clavi", "taste Digitalpiano", "saite Zupfer", "saite Gitarre",
                 "saite Harfe", "saite E-Gitarre", "saite Stahlgitarre", "saite Jazzgitarre", "saite Volksharfe", "saite Psalter", "saite Dan Tranh", "blas Tenorsax",
                 "blas Altsax", "blas Okarina", "blas Mundharmonika", "blas Blockflöte", "ton Kalimba", "ton Glöckchen weich", "ton Vibraphon", "ton Marimba", "ton Mbira",
                 "saite Sitar Raga", "blas Shehnai", "ton Zungentrommel", "ton Handpan weich", "blas Panflöte"]                    # (Welt-Klänge, ab 1.35)
RUHIG_FX = ["fx Vinyl Knistern", "fx Regen", "fx Meer", "fx Vogel", "fx Echo Tropfen", "fx Dub Sirene", "fx Handsirene", "fx Bandstopp"]
# Dub: Melodica, Bläser und Orgel singen – kein Psalter und keine Harfe; Effekte sind Sirene, Federhall, Echo-Tropfen
DUB_MELODIE = ["blas Melodica", "blas Posaune", "blas Trompete", "blas Tenorsax", "blas Altsax", "blas Horn", "blas Mundharmonika", "taste Dub Orgel",
               "taste Orgel", "blas Trompete Dämpfer"]
DUB_FX = ["fx Dub Sirene", "fx Handsirene", "fx Federhall", "fx Echo Tropfen", "fx Bandstopp", "fx Sog"]
DUB_BASS = ["bass Dub", "bass Sub", "bass Warm", "bass E-Bass", "bass Orgelbass", "bass Jazzbass"]
# Dub-Techno (ab 1.41): tief und rund – kein gezupfter oder gestrichener Kontrabass, kein Jazzbass (die trugen unten nicht: „hohl“);
# die Melodie ist ein Ton im Echo (Tasten, Glöckchen, Schlagwerk, Zupfer) – keine Solo-Bläser, kein Sitar-Raga
DUBTECHNO_BASS = ["bass Sub", "bass Dub", "bass Warm", "bass Reese weich", "bass FM Tief", "bass E-Bass"]
DUBTECHNO_MELODIE = ["taste Rhodes", "taste E-Piano", "taste Wurli", "taste Digitalpiano", "taste Flügel leise", "saite Zupfer", "saite Harfe", "saite Volksharfe",
                     "ton Kalimba", "ton Glöckchen weich", "ton Vibraphon", "ton Marimba", "ton Mbira", "ton Zungentrommel", "ton Handpan weich"]


def _klaenge_ruhig(r, projekt, stil, setz):
    """Downtempo, Dub, Dub-Techno: weiche Trommeln, ein echter Bass, ein Instrument als Melodie, Fläche oder Dub-Akkord."""
    d = STILE[stil]
    art = RUHIG[d["ruhig"]]
    grundton = int(projekt.get("grundton", 0)) % 12
    hall = d["hall"]

    def nimm(namen, ersatz):
        da = _da(namen)
        return r.choice(da) if da else ersatz

    def hoehe(k, von, bis):                             # liegt der Klang (nach dem Stimmen) in dieser Lage?
        m = klang.merkmal(k)
        st = klang.stimmung(k, grundton)
        return bool(m) and st is not None and von <= m["ton"] + st <= bis

    satt = d["ruhig"] == 1                              # Downtempo: satt statt lau – runde Kick mit Sub, dicke Snare, immer ein Bass, breite Fläche
    w_ = r.random()
    if satt and w_ < 0.75:
        setz(0, "Kick", nimm(["kick Satt"] if w_ < 0.55 else ["kick Boom Bap", "kick Dubstep 3"], "kick/Weich"), "kick", decay=1.0, mal=1.15)
    else:
        setz(0, "Kick", nimm(art["kick"], "kick/Weich"), "kick", decay=1.0, mal=1.1 if satt else 1.0)
    w_ = r.random()
    if satt and w_ < 0.65:
        setz(1, "Snare", nimm(["snare Satt"] if w_ < 0.45 else ["snare Boom Bap"], "snare/Rim"), "snare", mal=1.0, rev=0.3 * hall, dly=0.05)
    else:
        setz(1, "Rim" if d["ruhig"] >= 2 else "Snare", nimm(art["snare"], "snare/Rim"), "snare", mal=0.9, rev=0.35 * hall, dly=0.25 if d["ruhig"] >= 2 else 0.05)
    setz(2, "Hat", nimm(art["hat"], "hat/Zu"), "hat", pan=-0.15, cut=0.95 if d["ruhig"] == 3 else 0.9, var=0.2, sc=0.1)
    setz(3, "Perc", nimm(RUHIG_PERC, "perc/Rim"), "perc", pan=0.2, rev=0.3 * hall, dly=r.choice([0, 0.2, 0.35]), var=0.2)
    baesse = [k for k in _da(DUB_BASS if d["ruhig"] == 2 else (DUBTECHNO_BASS if d["ruhig"] == 3 else RUHIG_BASS)) if hoehe(k, 24, 46)]
    satte = [k for k in _da(["bass Satt"]) if hoehe(k, 24, 46)]
    w_ = r.random()
    if satt and satte and w_ < 0.4:
        setz(4, "Bass", r.choice(satte), "ton", mal=1.6, sc=0.15, cut=0.9)
    elif satt and w_ < 0.7:                            # Synth-Bass: Säge, leicht verstimmt, Sub darunter, etwas Sättigung
        setz(4, "Bass", typ=1, wave=0, okt=0, cut=0.3, res=0.15, envmod=0.25, fdecay=0.35, decay=0.85, rel=0.15, sub=0.9, fat=0.35,
             drive=0.15, vol=0.9, sc=0.15)
    elif baesse and r.random() < 0.85:
        setz(4, "Bass", r.choice(baesse), "ton", mal=1.6 if satt else 1.5, sc=0.15 if satt else (0.3 if d["ruhig"] != 2 else 0.1), cut=0.85,
             **({"drive": 0.14} if d["ruhig"] == 3 else {}))     # Dub-Techno (ab 1.41): etwas Sättigung – Obertöne füllen die unteren Mitten
    else:
        setz(4, "Bass", typ=1, wave=r.choice([0, 1]), okt=0, cut=0.3, res=0.2, envmod=0.3, fdecay=0.3, decay=0.6, rel=0.12, sub=0.8, vol=0.85, sc=0.3,
             **({"drive": 0.14} if d["ruhig"] == 3 else {}))
    melo = [k for k in _da(DUB_MELODIE if d["ruhig"] == 2 else (DUBTECHNO_MELODIE if d["ruhig"] == 3 else RUHIG_MELODIE)) if hoehe(k, 52, 80)]
    setz(5, "Melodie", r.choice(melo) if melo else "perc/Handpan", "ton", mal=1.0, rev=0.45 * hall, dly=r.choice([0.25, 0.4, 0.5]), pan=r.uniform(-0.25, 0.25), sc=0.15)
    fl = [k for k in _da(art["fl"]) if klang.stimmung(k, grundton) is not None]
    breit = [k for k in _da(["atmo Satt Fläche"]) if klang.stimmung(k, grundton) is not None]
    if satt and breit and r.random() < 0.5:
        fl = breit
    dub = d["ruhig"] >= 2
    # (Dub-Techno ab 1.41: der Akkord etwas offener – er war oft zu dumpf; ab 1.56 dazu Sättigung: der gefilterte Akkord ist der
    #  Kern des Stils und braucht Obertöne zwischen 800 Hz und 3 kHz, sonst klingt der ganze Track dunkel und hohl in den
    #  unteren Mitten. Gemessen lag die Präsenz in 2 von 12 Würfen unter dem Korridor, die unteren Mitten in einem weiteren.)
    akkord = r.choice(fl) if fl else "perc/Handpan"
    # (ab 1.57) Die Sättigung richtet sich danach, wie dunkel der gewürfelte Akkord selbst ist (gemessene Helligkeit in
    #  samples/merkmale.json): ein Akkord mit Schwerpunkt unter 550 Hz bekommt mehr Obertöne, sonst bleibt der ganze Wurf
    #  unter dem Präsenz-Korridor (Saat 22: Präsenz -29,8 dB bei lauter dunklen Klängen).
    dunkel_akk = (klang.merkmal(akkord) or {}).get("hell", 9999) < 550
    drive_akk = 0.44 if dunkel_akk else 0.30
    setz(6, "Akkord" if dub else "Fläche", akkord, "ton", mal=0.8 if dub else 0.7,
         rev=0.5 * hall, dly=0.75 if dub else 0.2, sc=(0.2 if satt else 0.35) if d["ruhig"] != 2 else 0.1, pan=0.12,
         cut=((0.96 if dunkel_akk else 0.93) if d["ruhig"] == 3 else 0.8) if dub else 1.0,
         **({"drive": drive_akk} if d["ruhig"] == 3 else {}))
    setz(7, "FX", nimm(DUB_FX if d["ruhig"] == 2 else RUHIG_FX, "fx/Crash"), "fx", mal=0.7, rev=0.5, dly=0.5)
    projekt["g"].update(dly_fb=r.uniform(0.55, 0.72) if dub else 0.45, dly_time=r.choice([2, 3, 3]) if dub else r.choice([3, 4]))
    if satt:                                           # ein Hauch Band-Sättigung über allem: dichter, wärmer
        projekt["g"]["drive"] = max(float(projekt["g"].get("drive", 0)), 0.06)


def _folge(r, skala):
    """Stufen-Folge für zwei Takte in Vierteltakten: meist Grundton, am Ende ein Schritt weg – das zieht nach vorn."""
    st = SKALEN[skala]
    ziel = r.choice([st[2 % len(st)], st[-1] - 12, st[3 % len(st)], 0, st[4 % len(st)] - 12])
    f = [0] * 8
    if r.random() < 0.8:
        f[6] = f[7] = ziel
    if r.random() < 0.3:
        f[3] = st[-1] - 12
    return f


def skalen_fuer(stil, art=None):
    """Welche Tonleitern Stil und Würfel-Art erlauben (die Gewichte stehen in LEITER_FAMILIE / LEITER_STIL)."""
    eigen = [s for s in leiter_gewichte(stil) if s != "Chromatisch"] or ["Moll"]
    farbe = {"Dunkel": ("Phrygisch", "Harmonisch", "Hijaz", "Doppelharmonisch", "Lokrisch", "Ganzton"),
             "Verträumt": ("Dorisch", "Dur", "Moll", "Pentatonik", "Mixolydisch")}.get(art)
    if farbe:
        return [s for s in eigen if s in farbe] or eigen
    return eigen


def naechste_tonart(grund, skala, erlaubt, r=random):
    """Beim Neuwürfeln durch die Tonarten wandern – aber nur in Sprüngen, die gut klingen: die neue Tonart teilt (fast) alle
    Töne mit der alten, und ihr Grundton kommt in der alten vor. Also: Quinte hoch/runter, die verwandten Tonarten mit
    denselben Tönen (D Moll → F Dur → A Phrygisch → G Dorisch), dieselbe Tonart mit einer anderen Färbung – oder sie bleibt."""
    def toene(g_, s_):
        st = SKALEN.get(s_) or SKALEN["Moll"]
        return {(g_ + x) % 12 for x in (st if len(st) < 12 else SKALEN["Moll"])}
    grund = int(grund) % 12
    alt = toene(grund, skala)
    wahl, gewicht = [], []
    for s_ in dict.fromkeys(erlaubt):
        for g_ in range(12):
            neu = toene(g_, s_)
            gemeinsam = len(alt & neu) / float(min(len(alt), len(neu)))
            if g_ not in alt or grund not in neu:              # der neue Grundton muss im alten Klang liegen (und umgekehrt)
                continue
            if g_ == grund and s_ == skala:
                w = 5.0                                        # oft bleibt sie einfach – dann passt beim Übergang jeder Ton
            elif gemeinsam >= 0.999:
                w = 2.0 if (g_ - grund) % 12 in (5, 7, 3, 9, 4, 8) else 1.0     # dieselben Töne, anderer Mittelpunkt: kein Ton reibt
            elif gemeinsam >= 0.84:
                w = 0.45 if (g_ - grund) % 12 in (0, 5, 7) else 0.08             # ein Ton anders: Quinte, Quarte, andere Färbung – seltener
            else:
                continue
            wahl.append((g_, s_))
            gewicht.append(w)
    if not wahl:                                               # nichts Verwandtes erlaubt: Grundton halten, nächstliegende Tonleiter
        return grund, max(dict.fromkeys(erlaubt), key=lambda s_: len(alt & toene(grund, s_)))
    return r.choices(wahl, gewicht)[0]


# ---- Abwandlungen einer Linie: derselbe Bass, dieselben Stabs – aber nicht in jeder Variation Ton für Ton gleich ----
def bass_wende(r, b, art=0):
    """Der Bass mit einer Wendung am Ende des zweiten Takts – nur Grundton und Oktave: der Bass bleibt auf dem Grundton der Akkordfolge."""
    if not b:
        return b
    s = {k: list(v) for k, v in b.items() if k < L - 4}
    letzte = [v for k, v in sorted(b.items())][-1]
    n0, vel = letzte[1], letzte[0]
    n0 = 0 if n0 % 12 == 0 else n0                              # (Linien mit anderen Tönen behalten ihren letzten Ton als Ausgang)
    formen = [[(0, 0), (1, 12), (2, 0), (3, 12)], [(0, 0), (2, 12), (3, 12)], [(0, 12), (1, 12), (3, 0)], [(1, 0), (2, 0), (3, 12)], [(0, 0), (1, 0), (2, 12)],
              [(0, 12), (2, 0)], [(1, 12), (3, 12)]]
    for pos, dazu in formen[(art + r.randrange(len(formen))) % len(formen)]:
        s[L - 4 + pos] = schritt(vel=min(120, vel + (8 if dazu else 0)), note=n0 + dazu)
    return s


def bass_luft(b):
    """Der Bass mit Luft: nur die tragenden Töne (auf den Zählzeiten und die betonten) – für Intro und ruhige Stellen."""
    s = {k: v for k, v in b.items() if k % 4 == 0 or v[0] >= 110}
    if len(s) < max(2, len(b) // 3):                     # der Bass lebt von den Zwischentönen (Offbeat-Bass): dann jeden zweiten
        s = {k: v for i, (k, v) in enumerate(sorted(b.items())) if i % 2 == 0}
    return s or b


def bass_sprung(r, b):
    """Der Bass mit Oktav-Sprüngen im zweiten Takt: einzelne unbetonte Töne springen hinauf."""
    s = {k: list(v) for k, v in b.items()}
    kandidaten = [k for k in sorted(s) if k >= 16 and k % 4 != 0]
    for k in kandidaten[::r.choice([2, 2, 3])][:4]:
        s[k][1] = s[k][1] + 12 if s[k][1] < 12 else s[k][1] - 12   # hinauf – oder, wenn er schon oben ist, hinunter
    return s if kandidaten else bass_wende(r, b, 1)


def stab_luft(st):
    """Die Stabs gelichtet: jeder zweite Schlag – nur wenn es genug sind (eine liegende Fläche bleibt, wie sie ist)."""
    if len(st) < 4:
        return st
    return {k: v for i, (k, v) in enumerate(sorted(st.items())) if i % 2 == 0}


def stab_antwort(r, st):
    """Die Stabs als Antwort: der zweite Takt beginnt eine Achtel später und endet früher – dieselben Töne, anderer Atem."""
    if len(st) < 4:
        return st
    s = {}
    for k, v in sorted(st.items()):
        if k < 16:
            s[k] = v
        elif k + 2 < L - 2:
            s[k + 2] = v
    return s


# ---------------------------------------------------------------------------------------------
# Bauarten: derselbe Stil, aber anders gebaut. Jeder Wurf zieht eine Bauart aus dem Vorrat seiner Stil-Familie; sie formt die
# fertigen dreizehn Variationen um (wer die Melodie trägt, wie sie gebaut ist, wo Luft bleibt, wie die Trommeln gehen).
# „Grundform“ lässt alles, wie es der Stil vorgibt. Eigener Würfel – die Grundform einer Saat bleibt, wie sie immer war.
# ---------------------------------------------------------------------------------------------
BAUARTEN = {
    "Grundform": "so, wie der Stil es vorgibt",
    "Riff": "die Melodie-Linie trägt von Anfang an – schon im Hauptteil, die Akkorde halten sich zurück",
    "Hymne": "die Akkorde tragen schon im Hauptteil; die Melodie kommt erst in den vollen Teilen dazu",
    "Hypnose": "ein Takt, der sich dreht: Bass, Melodie und Akkorde wiederholen ihren ersten Takt",
    "Frage und Antwort": "erster Takt die Melodie, zweiter Takt die Akkorde – sie reden miteinander",
    "Luftloch": "am Ende jedes zweiten Takts halten alle den Atem an – nur die Kick läuft",
    "Trommelfeuer": "die Trommeln erzählen: dichte Percussion, die Melodie kommt nur in den vollen Teilen",
    "Halbzeit": "die Snare schlägt nur halb so oft, die Becken lassen Platz – schwer und weit",
    "Erzähler": "eine tragende Melodie aus langen Tönen statt der schnellen Linie",
    "Lauf": "die Melodie rast in Sechzehntel-Figuren die Tonleiter entlang",
    "Arpeggio": "gebrochene Akkorde statt einer Melodie",
    "Weite": "wenige, fallende Töne mit viel Platz für das Echo",
    "Gesang": "eine singende Melodie: Frage im ersten Takt, Antwort im zweiten",
    "Anderer Bass": "der Bass geht anders als im Stil üblich: rollend, hüpfend oder zwischen den Kicks",
    "Bruch": "in manchen Teilen bricht die Kick aus dem Vierer aus – ein gebrochener Beat",
    "Langer Atem": "der Hauptteil ist nackt (Kick, Bass, Becken); erst die vollen Teile bringen Farbe",
    "Dreierfigur": "die Melodie läuft in Dreier-Schritten gegen den Vierer der Kick – sie verschiebt sich von Schlag zu Schlag",
    "Versetzt": "die Akkorde sitzen zwischen den Schlägen – kurz, auf dem Offbeat, wie im Dub",
    "Keim": "die Melodie wächst: erst ein paar Töne im Hauptteil, dann mehr, erst im vollen Teil ist sie ganz da",
    "Peitsche": "in den vollen Teilen laufen die Becken in Sechzehnteln durch – mit Betonung zwischen den Schlägen",
    "Oktavantwort": "der zweite Takt antwortet dem ersten eine Oktave höher (oder, wenn sie schon hoch liegt, von unten)",
}
BAU_VORRAT = {
    "tekk": [("Grundform", 28), ("Riff", 14), ("Frage und Antwort", 12), ("Hymne", 10), ("Luftloch", 10), ("Hypnose", 8), ("Trommelfeuer", 8), ("Erzähler", 6), ("Halbzeit", 4),
             ("Anderer Bass", 12), ("Langer Atem", 8), ("Bruch", 5), ("Dreierfigur", 8), ("Versetzt", 8), ("Keim", 9), ("Peitsche", 8)],
    "techno": [("Grundform", 24), ("Hypnose", 16), ("Riff", 14), ("Frage und Antwort", 12), ("Hymne", 10), ("Luftloch", 8), ("Trommelfeuer", 8), ("Erzähler", 5), ("Arpeggio", 3),
               ("Anderer Bass", 12), ("Langer Atem", 10), ("Bruch", 6), ("Dreierfigur", 11), ("Versetzt", 8), ("Keim", 9), ("Peitsche", 6)],
    "psy": [("Grundform", 28), ("Erzähler", 14), ("Lauf", 12), ("Frage und Antwort", 10), ("Luftloch", 10), ("Riff", 8), ("Hypnose", 8), ("Trommelfeuer", 8), ("Arpeggio", 2),
            ("Langer Atem", 8), ("Dreierfigur", 9), ("Peitsche", 8), ("Oktavantwort", 8)],
    "core": [("Grundform", 38), ("Erzähler", 14), ("Frage und Antwort", 14), ("Luftloch", 12), ("Trommelfeuer", 10), ("Hypnose", 8), ("Arpeggio", 4), ("Langer Atem", 8),
             ("Dreierfigur", 7), ("Peitsche", 10), ("Oktavantwort", 7)],
    "ruhig": [("Grundform", 28), ("Arpeggio", 14), ("Frage und Antwort", 14), ("Weite", 12), ("Halbzeit", 10), ("Hypnose", 10), ("Luftloch", 6), ("Hymne", 6),
              ("Bruch", 10), ("Langer Atem", 6), ("Versetzt", 12), ("Keim", 9), ("Oktavantwort", 7)],
    # Dub: der Riddim bleibt unangetastet (er ist ausgeschrieben) – die Bauart ändert nur Melodie (Weite, Keim) und Besetzung (Langer Atem, Luftloch)
    "dub": [("Grundform", 56), ("Weite", 16), ("Keim", 12), ("Langer Atem", 8), ("Luftloch", 8)],
    "hiphop": [("Grundform", 34), ("Hypnose", 14), ("Frage und Antwort", 10), ("Langer Atem", 10), ("Luftloch", 10), ("Keim", 8), ("Halbzeit", 5),
               ("Versetzt", 5), ("Oktavantwort", 4)],
    "welle": [("Grundform", 28), ("Gesang", 14), ("Erzähler", 12), ("Frage und Antwort", 12), ("Halbzeit", 12), ("Hypnose", 10), ("Luftloch", 8), ("Weite", 4),
              ("Bruch", 6), ("Langer Atem", 6), ("Anderer Bass", 6), ("Versetzt", 7), ("Oktavantwort", 10), ("Dreierfigur", 5)],
}


# Mischen: manche Würfe ziehen zwei Bauarten, die sich nicht in die Quere kommen – je eine aus verschiedenen Gruppen
# (Reihenfolge der Gruppen = Reihenfolge, in der sie angewendet werden: erst der Stoff, dann die Form).
BAU_GRUPPEN = [
    ("Erzähler", "Lauf", "Arpeggio", "Weite", "Gesang"),                      # woraus die Melodie besteht
    ("Riff", "Hymne", "Keim", "Langer Atem", "Trommelfeuer"),                 # wer trägt
    ("Hypnose", "Frage und Antwort", "Dreierfigur", "Oktavantwort"),          # wie die Melodie geformt ist
    ("Anderer Bass",),
    ("Versetzt",),
    ("Halbzeit", "Bruch", "Peitsche", "Luftloch"),                            # Trommeln
]
BAU_NICHT_ZUSAMMEN = [{"Riff", "Keim"} | set(BAU_GRUPPEN[0]), {"Hymne", "Frage und Antwort"}, {"Langer Atem", "Halbzeit"}, {"Trommelfeuer", "Peitsche"}]
BAU_MISCH = 0.3


def bau_gruppe(bau):
    return next((i for i, g in enumerate(BAU_GRUPPEN) if bau in g), -1)


def bau_zweite(r, stil, erste):
    """Eine zweite Bauart, die zur ersten passt – oder None."""
    g1 = bau_gruppe(erste)
    wahl = [(n, w) for n, w in bau_vorrat(stil)
            if bau_gruppe(n) not in (-1, g1) and not any(erste in s and n in s for s in BAU_NICHT_ZUSAMMEN)]
    return r.choices([n for n, _ in wahl], [w for _, w in wahl])[0] if g1 >= 0 and wahl else None


def bau_familie(stil):
    d = STILE.get(stil, {})
    if d.get("hiphop"):
        return "hiphop"
    if d.get("welle"):
        return "welle"
    if stil == "Dub":
        return "dub"
    if d.get("ruhig") or stil == "Ambient-Techno":
        return "ruhig"
    if d.get("psy") == 4:
        return "core"
    if d.get("psy"):
        return "psy"
    return "techno" if stil in ("Techno", "Acid") else "tekk"


def leiter_gewichte(stil):
    """Die Gewichtstabelle dieses Stils (eigene Abweichung, sonst die seiner Familie) → {Leiter: Gewicht}."""
    g = LEITER_STIL.get(stil) or LEITER_FAMILIE.get(bau_familie(stil)) or LEITER_FAMILIE["tekk"]
    return {k: float(v) for k, v in g.items() if k in SKALEN and v > 0}


# Die Leiter-Listen von 1.65, Wort für Wort. Sie werden nicht mehr gewürfelt – aber der Würfel `r` des Wurfs zog bis 1.65 an
# dieser Stelle ein- oder zweimal aus ihnen, und alles danach (Trommeln, Bass, Klänge, Liedform) hängt daran. Wird hier genauso
# gezogen und weggeworfen, bleibt jeder Wurf Wert für Wert der von 1.65, sobald dieselbe Leiter herauskommt – so ließ sich beim
# Umbau beweisen, dass sich nur die Tonleiter geändert hat (siehe tests/bogen_test.py, Docstring von summe()).
_LEITER_ALT = {
    "Psytrance": ["Moll", "Moll", "Phrygisch", "Harmonisch", "Dorisch"], "Dark Psy": ["Phrygisch", "Harmonisch", "Hijaz", "Phrygisch"],
    "Hi-Tech": ["Phrygisch", "Hijaz", "Harmonisch", "Phrygisch"], "Psycore": ["Harmonisch", "Phrygisch", "Moll", "Moll", "Hijaz"],
    "Downtempo": ["Moll", "Dorisch", "Dorisch", "Dur"], "Dub": ["Moll", "Moll", "Dorisch", "Phrygisch"],
    "Dub-Techno": ["Moll", "Moll", "Dorisch"], "Synthwave": ["Moll", "Moll", "Dorisch", "Dur", "Dur"],
    "Darkwave": ["Moll", "Moll", "Phrygisch", "Harmonisch"], "Hip-Hop": ["Moll", "Moll", "Dorisch", "Phrygisch", "Harmonisch"],
    "Dubstep": ["Moll", "Phrygisch", "Harmonisch", "Moll", "Phrygisch"], "Glitch-Hop": ["Moll", "Dorisch", "Moll", "Phrygisch"],
}
_LEITER_ALT_FARBE = {"Dunkel": ["Phrygisch", "Harmonisch", "Hijaz"], "Verträumt": ["Dorisch", "Dur", "Moll", "Pentatonik"]}


def _leiter_alt_ziehen(r, stil, art):
    """Die Züge, die 1.65 an dieser Stelle aus `r` nahm – das Ergebnis wird weggeworfen."""
    liste = _LEITER_ALT.get(stil) or ["Moll", "Moll", "Phrygisch", "Dorisch"]
    r.choice(liste)
    if art in _LEITER_ALT_FARBE:
        eigen = [x for x in (_LEITER_ALT.get(stil) or ["Moll", "Phrygisch", "Dorisch"]) if x != "Chromatisch"] or ["Moll"]
        r.choice([x for x in _LEITER_ALT_FARBE[art] if x in eigen] or eigen)


def leiter_wuerfeln(r, stil, art=None, reg=None, nur=None):
    """Die Tonleiter dieses Wurfs. Das Gewicht des Stils zieht der Track-Charakter zurecht: dunkle, wilde Charaktere greifen
    eher zu Lokrisch und Doppelharmonisch, helle und ruhige bleiben bei Moll und Dorisch (charakter.regler „leiter_dunkel“,
    modell.SKALEN_FINSTERNIS). Die Würfel-Art färbt wie bisher vor („Dunkel“, „Verträumt“). Der Grundton bleibt unberührt –
    nur der Modus darüber wechselt."""
    g = dict(leiter_gewichte(stil))
    if nur:
        eng = {k: v for k, v in g.items() if k in set(nur)}
        g = eng or g
    dunkel = float((reg or {}).get("leiter_dunkel", 0.0))
    farbe = {"Dunkel": 0.55, "Verträumt": -0.5}.get(art, 0.0)
    zug = max(-1.4, min(1.4, dunkel + farbe))
    if abs(zug) > 0.01:
        for k in list(g):
            g[k] = max(0.05, g[k] * max(0.06, 1.0 + 2.8 * zug * (modell.finsternis(k) - 0.45)))
    namen = sorted(g)                                  # feste Reihenfolge: gleiche Saat, gleiche Leiter
    return r.choices(namen, [g[k] for k in namen])[0]


# Bauarten, die einem Stil seine Handschrift nähmen (Halbzeit-Snare im Tekk, gebrochene Kick im Hardtekk …)
BAU_NIE = {"Tekk": ("Halbzeit",), "Hardtekk": ("Halbzeit", "Bruch"), "Psy-Bounce": ("Halbzeit",), "Downtempo": ("Halbzeit",),
           "Dub-Techno": ("Halbzeit", "Bruch"), "Ambient-Techno": ("Halbzeit", "Bruch", "Versetzt"), "Synthwave": ("Halbzeit",)}


def bau_vorrat(stil):
    """die Bauarten, die dieser Stil würfeln kann: der Vorrat seiner Familie ohne die, die ihm die Handschrift nähmen"""
    return [(n, w) for n, w in BAU_VORRAT[bau_familie(stil)] if n not in BAU_NIE.get(stil, ())]


def bau_waehlen(r, stil):
    v = bau_vorrat(stil)
    return r.choices([n for n, _ in v], [w for _, w in v])[0]


# Stile, deren Genre-Handschrift die durchlaufende Viertel-Kick **verlangt** (genres.py, `_GERADE`: kick_vier ≥ 0,6).
# Dort darf die Bauart „Bruch“ nicht drei der dreizehn Variationen aus dem Vierer nehmen – gemessen fiel kick_vier damit auf
# 0,574 (Acid) bzw. knapp darunter (Techno), und der Wurf war kein Acid und kein Techno mehr. Ab 1.89 bleibt dort „Haupt 3“
# gerade; der gebrochene Beat steht weiter in „Haupt 2“ und „Voll 3“.
GERADE_PFLICHT = ("Tekk", "Hardtekk", "Techno", "Acid", "Psy-Bounce", "Ambient-Techno", "Psytrance", "Dark Psy", "Hi-Tech", "Psycore")
BRUCH_SPARSAM = True     # Schalter für den Beleg


def _bauart(rb, bau, pl, sk, teile, bass_art="huepf", anders=None, stil=None):
    """Formt die fertigen Variationen (pl: Titel → {Spur: Schritte}) nach der Bauart um."""
    def nur(s, a, b):
        return {k: v for k, v in s.items() if a <= k < b}

    def erster_takt_doppelt(s):
        e = nur(s, 0, 16)
        return {**e, **{k + 16: list(v) for k, v in e.items()}} if e else s

    melodie_titel = [n for n, sp in pl.items() if sp.get(5)]
    if bau == "Riff":
        riff = erster_takt_doppelt(teile[5]) if teile[5] else {}
        for n in ("Haupt", "Haupt 2"):
            if riff and n in pl and not pl[n].get(5):
                pl[n][5] = riff if n == "Haupt 2" else nur(riff, 0, 16)       # im ersten Hauptteil nur jeder zweite Takt – sie stellt sich vor
        for n in ("Haupt", "Voll", "Haupt 2"):
            if n in pl and pl[n].get(6):
                pl[n][6] = stab_luft(pl[n][6])
    elif bau == "Hymne":
        for n in ("Haupt", "Haupt 3", "Aufbau", "Intro"):          # (im ersten vollen Teil ist sie da – nur davor schweigt sie)
            if n in pl and pl[n].get(5) and len(melodie_titel) > 3:
                pl[n][5] = {}
        for n in ("Haupt", "Haupt 3", "Nackt"):
            if n in pl and not pl[n].get(6) and teile[6]:
                pl[n][6] = teile[6]
    elif bau == "Hypnose":
        for sp in pl.values():
            for t in (4, 5, 6):
                if sp.get(t) and any(k >= 16 for k in sp[t]) and any(k < 16 for k in sp[t]) and len(sp[t]) > 2:
                    sp[t] = erster_takt_doppelt(sp[t])
    elif bau == "Frage und Antwort":
        for sp in pl.values():
            if sp.get(5) and sp.get(6) and len(sp[6]) >= 3 and any(k < 16 for k in sp[5]) and any(k >= 16 for k in sp[6]):
                sp[5], sp[6] = nur(sp[5], 0, 16), nur(sp[6], 16, L)
    elif bau == "Luftloch":
        for n, sp in pl.items():
            if n.startswith(("Aufbau", "Break", "Intro", "Outro")):
                continue
            for t in (1, 2, 3, 4, 5, 6):
                if sp.get(t) and len(nur(sp[t], 0, L - 4)) >= 1:
                    sp[t] = nur(sp[t], 0, L - 4)
    elif bau == "Trommelfeuer":
        dicht = {i: schritt(vel=rb.choice([70, 84, 98]), prob=rb.choice([100, 100, 80])) for i in range(L) if euklid(rb.choice([7, 9, 11]), 16, rb.randint(0, 7))[i % 16] and i % 4}
        dicht2 = {i: schritt(vel=rb.choice([72, 88, 104]), ratch=2 if rb.random() < 0.15 else 1) for i in range(L) if euklid(rb.choice([5, 7]), 16, rb.randint(0, 7))[i % 16] and i % 4}
        for n, sp in pl.items():
            if n.startswith(("Aufbau", "Break", "Intro", "Outro", "Nackt")):
                continue
            sp[3] = dicht if n in ("Haupt", "Voll", "Haupt 3", "Voll 2") else dicht2
        for n in ("Haupt", "Haupt 3"):
            if n in pl and pl[n].get(5) and len(melodie_titel) > 3:
                pl[n][5] = {}
    elif bau == "Halbzeit":
        for n, sp in pl.items():
            if n.startswith(("Aufbau", "Break")):
                continue
            if sp.get(1):
                vel = max(v[0] for v in sp[1].values())
                sp[1] = {8: schritt(vel=vel), 24: schritt(vel=vel)}
            if sp.get(2) and len(sp[2]) > 8:
                sp[2] = {k: v for i, (k, v) in enumerate(sorted(sp[2].items())) if i % 2 == 0}
    elif bau == "Anderer Bass":
        neu = bass(rb, rb.choice([a for a in (anders or ("roll", "off", "huepf")) if a != bass_art] or list(anders or ["off"])), sk, [0] * 8)
        luft, wende, wende2 = bass_luft(neu), bass_wende(rb, neu, 0), bass_wende(rb, neu, 3)
        for n, sp in pl.items():
            if sp.get(4):
                sp[4] = luft if n in ("Intro", "Aufbau 2", "Break") else (wende if n in ("Voll 2", "Haupt 3") else (wende2 if n in ("Gipfel", "Voll 3") else neu))
    elif bau == "Bruch":
        form = rb.choice([[0, 6, 10, 16, 22, 26], [0, 10, 16, 19, 26], [0, 6, 16, 22, 28], [0, 3, 10, 16, 26, 29]])
        bruch = {i: schritt(vel=118 if i % 16 == 0 else 104) for i in form}
        bruch2 = dict(bruch)
        bruch2[30] = schritt(vel=98)
        wohin = (("Haupt 2", bruch), ("Voll 3", bruch2)) if (BRUCH_SPARSAM and stil in GERADE_PFLICHT) else (
            ("Haupt 2", bruch), ("Haupt 3", bruch), ("Voll 3", bruch2))
        for n, ersatz in wohin:
            if n in pl and pl[n].get(0):
                pl[n][0] = ersatz
                if not pl[n].get(1):                             # ein gebrochener Beat braucht seinen Gegenschlag
                    pl[n][1] = {8: schritt(vel=108), 24: schritt(vel=108)}
    elif bau == "Langer Atem":
        for n, behalten in (("Haupt", (0, 2, 4)), ("Haupt 2", (0, 1, 2, 3, 4)), ("Nackt", (0, 4))):
            if n in pl and pl[n].get(0):
                pl[n] = {t_: s_ for t_, s_ in pl[n].items() if t_ in behalten}
    elif bau == "Dreierfigur":
        for n, sp in pl.items():
            toene = [v for _, v in sorted((sp.get(5) or {}).items())]
            if len(toene) < 3:
                continue
            ende = 16 if max(sp[5]) < 16 else (L - 2 if n == "Aufbau 2" else L)
            plaetze = [i for i in range(0, ende, 3)][:max(len(toene), 6)]
            sp[5] = {k: [*toene[i % len(toene)][:2], min(toene[i % len(toene)][2], 2), *toene[i % len(toene)][3:]] for i, k in enumerate(plaetze)}
    elif bau == "Versetzt":
        for sp in pl.values():
            if sp.get(6) and len(sp[6]) >= 2:
                neu = {}
                for k, v in sorted(sp[6].items()):
                    neu.setdefault(k // 4 * 4 + 2, [v[0], v[1], min(v[2], 2), *v[3:]])
                sp[6] = neu
    elif bau == "Keim":
        ganz = sorted(teile[5].items())
        if len(ganz) >= 4:
            for n, jeder in (("Haupt", 3), ("Haupt 2", 2), ("Nackt", 4)):
                if n in pl and pl[n].get(0) and not pl[n].get(5):
                    pl[n][5] = {k: v for i, (k, v) in enumerate(ganz) if i % jeder == 0}
    elif bau == "Peitsche":
        ab = rb.choice([0, 0, 1])
        peitsche = {i: schritt(vel=106 if i % 4 == 2 else (58 if i % 2 else 76) + rb.randint(-4, 4), prob=100 if i % 2 == 0 else 92) for i in range(ab, L)}
        for n in ("Voll", "Voll 2", "Voll 3", "Gipfel"):
            if n in pl and pl[n].get(0):
                pl[n][2] = peitsche if n != "Voll 2" else {k: v for k, v in peitsche.items() if k % 8 != 7}
    elif bau == "Oktavantwort":
        for sp in pl.values():
            s = sp.get(5) or {}
            oben = [v[1] for k, v in s.items() if k >= 16]
            um = 12 if oben and max(oben) <= 12 else (-12 if oben and min(oben) >= 5 else 0)     # (liegt sie schon hoch, antwortet sie von unten)
            if len(oben) >= 2 and any(k < 16 for k in s) and um:
                sp[5] = {k: (v if k < 16 else [v[0], v[1] + um, *v[2:]]) for k, v in s.items()}
    elif bau in ("Erzähler", "Lauf", "Arpeggio", "Weite", "Gesang"):
        if bau == "Erzähler":
            a, b, c = tragend(rb, sk), tragend(rb, sk, lage=1), tragend(rb, sk, ruhe=0.0)
        elif bau == "Lauf":
            a, b, c = core_melodie(rb, sk, "lauf"), core_melodie(rb, sk, "bogen"), core_melodie(rb, sk, rb.choice(["triller", "lauf"]))
        elif bau == "Arpeggio":
            a, b, c = arpeggio(rb, sk, 0.5), arpeggio(rb, sk, 0.9), arpeggio(rb, sk, 0.5)
        elif bau == "Weite":
            a, b, c = klage(rb, sk), klage(rb, sk), melodie(rb, sk, 0.5)
        else:
            a, b, c = melodie(rb, sk, 0.5), melodie(rb, sk, 0.7), melodie(rb, sk, 0.85)
        wer = {"Voll 2": b, "Aufbau": b, "Haupt 2": b, "Voll 3": c, "Gipfel": c, "Aufbau 2": c}
        for n, sp in pl.items():
            if not sp.get(5) or (n == "Break" and bau == "Lauf"):
                continue
            neu = wer.get(n, a)
            ende = max(sp[5])
            sp[5] = nur(neu, 0, 16) if ende < 16 else (nur(neu, 0, L - 2) if n == "Aufbau 2" else neu)


AUFBAU_PLAETZE = (9, 12)         # die beiden Aufbau-Variationen
DROP_PLAETZE = (2, 6, 7, 8)      # die vollen Variationen, auf die ein Aufbau zuläuft
AUFBAU_LINIE_LEISER = 0.74       # so viel leiser spielt eine Linie im Aufbau, die dichter läuft als die im Drop


AUFBAU_RAMPE = (0.72, 1.15)      # ab 1.93: Anschlag über das vier Takte lange Aufbau-Muster, von … bis


def aufbau_rampe(p):
    """Ein vier Takte langer Aufbau wird über seine Länge lauter (ab 1.93).

    Bis 1.92 war der Aufbau zwei Takte lang und stand am Ende eines Teils, dem sechs Takte dünner Vorlauf vorausgingen. Jetzt
    trägt er vier Takte und damit den größten Teil des Abschnitts – ohne Rampe wäre der Teil im Schnitt lauter als der Drop,
    auf den er zuläuft (tests/liedteil_test.py). Die Rampe tut beides auf einmal: Die erste Hälfte tritt zurück und übernimmt
    die Rolle des früheren Vorlaufs, und der Teil steigt über seine ganze Länge statt in seiner Mitte abzufallen.

    Nur Anschlagstärken – Noten, Lagen und Zeiten bleiben, wie sie sind."""
    mu = p.get("muster") or []
    a, b = AUFBAU_RAMPE
    for nr in AUFBAU_PLAETZE:
        if not (0 <= nr < len(mu)) or int(mu[nr].get("len") or 0) <= 32:
            continue
        n_ = int(mu[nr]["len"])
        for t_ in range(NT):
            spur = mu[nr]["spuren"][t_]
            for i in range(n_):
                s_ = spur[i]
                if not s_:
                    continue
                w = list(s_)
                w[0] = max(1, min(127, int(round(w[0] * (a + (b - a) * i / float(n_ - 1))))))
                spur[i] = w
        # Die Hi-Hats dünnen in der ersten Hälfte aus. Im Aufbau fällt die Kick weg; ohne tiefes Fundament trägt alles, was
        # übrig bleibt, das Präsenz-Band (2–5 kHz) allein – und über vier Takte doppelt so lang wie früher über zwei. Gemessen
        # lag Dubstep damit über dem Korridor seines Genres (tests/abgleich_test.py, Saat 27: −13,4 dB statt höchstens
        # −14,75). Dünn anfangen und sich füllen ist ohnehin das, was ein Aufbau tun soll. Die Eins und die Mitte jedes Takts
        # bleiben stehen, damit der Puls nicht verloren geht: erster Takt nur Achtel, zweiter Takt halb besetzt, dann voll.
        # Steht hier und nicht beim Bauen der Muster, weil jeder Stil
        # seine Aufbauten anders zusammensetzt – so gilt die Regel für alle.
        # Nur ein Einschlag auf der Eins: `an_akkorden_teilen` teilt lange Töne an der Akkordgrenze – in einem vier Takte
        # langen Muster liegt die mitten drin, und aus dem einen Einschlag der Effekt-Spur wurden zwei (tests/kern_test.py).
        gefunden = False
        for i in range(n_):
            if mu[nr]["spuren"][7][i]:
                if gefunden:
                    mu[nr]["spuren"][7][i] = None
                gefunden = True
        # Die Melodie darf auch hier nicht dichter laufen, als die Energie des Platzes erlaubt. Der Arrangeur prüft das
        # (_arrangieren, „Dichte je Energie“), aber die Melodie-Engine schreibt danach neu – und über vier Takte verdichtet
        # sie den Aufbau (melodie._vier_takte). Darum hier noch einmal, nur für die Aufbau-Plätze.
        try:
            arr_ = ARR[bau_familie(p.get("stil") or "Tekk")]
            e_ = ENERGIE.get(nr, 2) - 1
            t5_ = {i: mu[nr]["spuren"][5][i] for i in range(n_) if mu[nr]["spuren"][5][i]}
            if _je_takt(t5_, n_) > arr_["lead"][e_]:
                bleibt = ausduennen(t5_, arr_["lead"][e_], n_)
                for i in range(n_):
                    mu[nr]["spuren"][5][i] = bleibt.get(i)
        except Exception:                                  # (eine Dichte-Grenze darf nie einen Wurf verhindern)
            pass
        hats = [i for i in range(n_) if mu[nr]["spuren"][2][i]]
        if len(hats) >= 8:
            viertel = max(1, n_ // 4)
            for i in hats:
                if i % 16 in (0, 8):                       # die Eins und die Mitte jedes Takts halten den Puls
                    continue
                if i < viertel and i % 8:                  # erster Takt: nur noch die Achtel
                    mu[nr]["spuren"][2][i] = None
                elif viertel <= i < 2 * viertel and (i // 2) % 2:   # zweiter Takt: jeder zweite Schlag
                    mu[nr]["spuren"][2][i] = None


def _stumm_zu_kurz(p, i, kn, weniger=1):
    """Würde dieser Eintrag mit einem Durchlauf weniger seinen **stummen** Teil unter acht Takte drücken? (ab 1.95)

    Ein Teil ohne Melodie braucht Länge, sonst wirkt er wie ein Aussetzer statt wie Absicht (tests/modi_test.py: „ein stummer
    Teil ist mindestens acht Takte lang“). Die Kürzer von 1.94 (Intro-Länge, erster voller Teil) wussten davon nichts."""
    teile, kette = p.get("teile") or [], p.get("kette") or []
    zu = list(p.get("kette_teil") or [])
    if not teile or not zu or not (0 <= i < len(zu)):
        return False
    ti = zu[i]
    if not (0 <= ti < len(teile)) or not teile[ti].get("ohne_melodie"):
        return False
    tak = 0
    for j, m in enumerate(kette):
        if j < len(zu) and zu[j] == ti:
            n_ = max(1, int(kn[j]) - (weniger if j == i else 0))
            tak += n_ * max(1, int(p["muster"][m]["len"]) // 16)
    return tak < 8


def _teile_takte_neu(p):
    """Die Takte je Teil aus der Kette neu rechnen – nötig, sobald Durchläufe gekürzt wurden (ab 1.94).

    `p["teile"]` entsteht zusammen mit der Kette; wer danach an `kette_n` dreht, muss die Teil-Längen mitziehen, sonst zeigt
    die Oberfläche eine falsche Länge an und die Regie rechnet mit der falschen Lage (tests/lied_test.py: „Anzeige“)."""
    teile, kette, kn = p.get("teile") or [], p.get("kette") or [], p.get("kette_n") or []
    if not teile or not kette:
        return
    zu_teil = list(p.get("kette_teil") or [])
    for ti, t in enumerate(teile):
        eintraege = [i for i, x in enumerate(zu_teil) if x == ti] if zu_teil else list(t.get("eintraege") or [])
        if not eintraege:
            continue
        t["takte"] = sum(max(1, int(kn[i])) * max(1, int(p["muster"][kette[i]]["len"]) // 16)
                         for i in eintraege if 0 <= i < len(kette))


TEILE_TAKTE_NEU = os.environ.get("TM_TEILE_TAKTE", "1") != "0"   # ab 1.97 (Schalter für den Beleg)

INTRO_SEK = float(os.environ.get("TM_INTRO_SEK", "24"))   # ab 1.94: so lange darf ein Intro höchstens dauern (0 = aus)


# ---------------------------------------------------------------------------------------------------------
# Längere Lieder (ab 1.105)
# ---------------------------------------------------------------------------------------------------------
# Die Liedformen haben meist zwei Drops und dauern im Schnitt 2,3 bis 4 Minuten. Für „lang“ und „episch“ kommen weitere Runden
# dazu: jede mit eigenem Weg (Breakdown, Umweg im Groove, direkter Anlauf …) und eigenem Drop. Sie stehen hinter dem ersten Drop,
# nie hinter dem letzten – der bleibt der Höhepunkt. Die Regeln der Kette gelten weiter: nie dieselbe Variation zweimal
# hintereinander, jeder Aufbau genau ein Durchlauf, nie zwei Aufbauten nacheinander. Eigener Würfel; „kurz“ gibt Note für Note
# die Lieder bis 1.104.
LIED_LAENGE = "lang"                                       # Einstellung „Liedlänge“ (tekk.py setzt sie)
LIED_LAENGEN = ("kurz", "lang", "episch")
LIED_LAENGE_TEXT = {"kurz": "kurz (2–4 Minuten)", "lang": "lang (rund 4–6 Minuten)", "episch": "episch (rund 6–9 Minuten)"}
LAENGE_ZIEL = {"lang": (4.2, 24), "episch": (6.5, 32)}     # so viele Minuten mindestens, höchstens so viele Ketten-Einträge
RUNDEN = {      # Name → Bausteine (Rolle, Zeichen, Takte): B Breakdown · N nackt · H Hauptteil · A Aufbau · V voll
    "Atem": (("breakdown", "B", 8), ("groove", "H", 16), ("aufbau", "A", 4), ("drop", "V", 16)),
    "Umweg": (("groove", "N", 8), ("groove", "H", 16), ("aufbau", "A", 4), ("drop", "V", 16)),
    "Anlauf": (("groove", "H", 16), ("groove", "N", 4), ("aufbau", "A", 4), ("drop", "V", 24)),
    "Doppel": (("breakdown", "B", 8), ("aufbau", "A", 4), ("drop", "V", 16), ("drop", "V", 8)),
    "Insel": (("breakdown", "B", 16), ("aufbau", "A", 4), ("drop", "V", 24)),
    "Tal": (("groove", "H", 8), ("breakdown", "B", 8), ("groove", "N", 4), ("aufbau", "A", 4), ("drop", "V", 16)),
}


def lied_verlaengern(p, stil, r, laenge="lang"):
    """Weitere Runden hinter den ersten Drop setzen, bis das Lied lang genug ist → wie viele"""
    kette, kn, kt, teile = list(p["kette"]), list(p["kette_n"]), list(p["kette_teil"]), [dict(t) for t in p["teile"]]
    ziel, hoechstens = LAENGE_ZIEL.get(laenge, LAENGE_ZIEL["lang"])
    drops = [i for i, t in enumerate(teile) if t.get("rolle") == "drop"]
    ohne_aufbau = p.get("form") in FORM_OHNE_AUFBAU        # (diese Formen leben davon, dass der Drop ohne Anlauf kommt)
    if stil == "Dub" or not drops:
        return 0                                           # (Dub: die Reihenfolge der Mischpult-Griffe ist die Aussage)
    tpp = [max(1, int(round(mu["len"] / 16.0))) for mu in p["muster"]]
    takt_min = 4.0 / max(60.0, float(p["g"]["bpm"]))

    def minuten():
        return sum(n * tpp[m] for m, n in zip(kette, kn)) * takt_min
    namen = {rolle: next((str(t["name"]).rstrip("0123456789 ") for t in teile if t.get("rolle") == rolle), std)
             for rolle, std in (("breakdown", "Breakdown"), ("groove", "Groove"), ("aufbau", "Aufbau"), ("drop", "Drop"))}
    halb = p.get("halbzeit")
    vorrat = {"B": [3], "N": [10], "H": [m for m in (1, 4, 5) if m != halb], "A": [9, 12], "V": [2, 6, 7]}
    frei = list(RUNDEN)
    runden = 0
    # Jede Runde kommt hinter den Drop davor: so wächst das Lied Runde für Runde, und der alte zweite Teil bleibt der Schluss
    hinter = max(i for i, t in enumerate(kt) if t == drops[0]) + 1
    while minuten() < ziel and runden < 5:
        if not frei:
            frei = list(RUNDEN)
        danach = teile[kt[hinter]]["rolle"] if hinter < len(kt) else "outro"
        wahl = [n for n in frei if not (danach == "breakdown" and RUNDEN[n][0][0] == "breakdown")] or frei
        name = r.choice(wahl)
        frei.remove(name)
        steine = tuple(x for x in RUNDEN[name] if not (ohne_aufbau and x[1] == "A"))
        if len(kette) + len(steine) > hoechstens:
            break
        neu_k, neu_n, neu_t = [], [], []
        for j, (rolle, z, takte) in enumerate(steine):
            vor = neu_k[-1] if neu_k else kette[hinter - 1]
            nach = kette[hinter] if j == len(steine) - 1 and hinter < len(kette) else None
            oft = {m: kette.count(m) + 2 * neu_k.count(m) for m in vorrat[z]}
            ks = [m for m in vorrat[z] if m not in (vor, nach) and not muster_leer(p["muster"][m])]
            if not ks:                                     # hier passt nichts Neues: dieser Baustein entfällt (Aufbau und Drop nie)
                if z in "AV":
                    return _lied_fertig(p, kette, kn, kt, teile, runden)
                continue
            if stil == "Tekk" and z in "HV":               # im Tekk hüpft die Kick: Muster mit gerader Kick nur, wenn es nicht anders geht
                ks = [m for m in ks if any(p["muster"][m]["spuren"][0][i] for i in range(p["muster"][m]["len"]) if i % 4)] or ks
            m = min(ks, key=lambda m: (oft[m], r.random()))        # was bisher am seltensten kam
            durch = 1 if z == "A" else max(1, min(16, int(round(takte / float(tpp[m])))))
            if not neu_t or neu_t[-1][0] != rolle:
                neu_t.append([rolle, []])
            neu_t[-1][1].append(len(neu_k))
            neu_k.append(m)
            neu_n.append(durch)
        ti = kt[hinter - 1] + 1
        kt = [t + len(neu_t) if i >= hinter else t for i, t in enumerate(kt)]
        zu = [ti + a for a, (_, js) in enumerate(neu_t) for _ in js]
        kette[hinter:hinter], kn[hinter:hinter], kt[hinter:hinter] = neu_k, neu_n, zu
        en = {"breakdown": 0.3, "groove": 0.7, "aufbau": 0.55, "drop": 0.92}
        teile[ti:ti] = [{"name": namen[rolle], "rolle": rolle, "energie": en[rolle], "takte": sum(neu_n[j] * tpp[neu_k[j]] for j in js)} for rolle, js in neu_t]
        hinter += len(neu_k)
        runden += 1
    return _lied_fertig(p, kette, kn, kt, teile, runden)


def _lied_fertig(p, kette, kn, kt, teile, runden):
    zahl = {}
    if runden:                                             # Namen neu zählen: Drop, Drop 2, Drop 3 …
        for t in teile:
            grund = str(t["name"]).rstrip("0123456789 ") or str(t["name"])
            zahl[grund] = zahl.get(grund, 0) + 1
            t["name"] = grund if zahl[grund] == 1 else f"{grund} {zahl[grund]}"
        p["runden"] = runden
    p["kette"], p["kette_n"], p["kette_teil"], p["teile"] = kette, kn, kt, teile
    return runden


def intro_kuerzen(p):
    """Ein Intro dauert höchstens `INTRO_SEK` Sekunden (ab 1.94).

    Die Länge stand bisher in **Takten** (4 bis 32), und ein Takt dauert je nach Tempo zwischen 1,4 und 2,3 Sekunden. Gemessen
    über alle Stile liefen die längsten Intros darum bis zu **61 Sekunden**, bevor der Track überhaupt anfing (Downtempo
    Saat 5 und Synthwave Saat 8: 24 Takte; Psytrance Saat 12: 32 Takte). Das ist bei einem Stück von drei, vier Minuten ein
    Viertel der Spielzeit – und bei Glitch-Hop Saat 21 lagen in der ersten Minute ganze sechs Melodie-Töne, weshalb der
    Melodie-Anteil unter den Korridor des Genres rutschte (werkzeug/abgleich.py: a_lead −22,3 bei −18,0 gefordert).

    Gekürzt werden nur **Durchläufe** des Intro-Musters, nie das Muster selbst: Die Kette bleibt, nur ihr erster Eintrag läuft
    seltener. Mindestens ein Durchlauf bleibt immer stehen."""
    if INTRO_SEK <= 0:
        return
    kette, kn = p.get("kette") or [], p.get("kette_n") or []
    if not kette or kette[0] != 0 or not kn:
        return
    bpm = float((p.get("g") or {}).get("bpm") or 140.0)
    takt_sek = 4.0 * 60.0 / max(60.0, bpm)
    takte_je = max(1, int(p["muster"][0]["len"]) // 16)
    hoechstens = max(1, int(INTRO_SEK / (takt_sek * takte_je)))
    if kn[0] > hoechstens:
        if _stumm_zu_kurz(p, 0, kn, weniger=kn[0] - hoechstens):
            return                                         # (ein stummer Teil bleibt lang genug – siehe _stumm_zu_kurz)
        kn[0] = hoechstens
        _teile_takte_neu(p)


ERSTER_VOLL = float(os.environ.get("TM_ERSTER_VOLL", "0.45"))   # ab 1.94: bis hierher ist der erste volle Teil da (0 = aus)


def voll_nicht_zu_spaet(p):
    """Der erste volle Teil kommt in den ersten 45 % des Stücks (ab 1.94).

    Gemessen über 216 Würfe lag er im Mittel bei 26 % – gut. Einzelne Würfe aber warteten bis weit über die Hälfte: Downtempo
    Saat 4 brachte den ersten vollen Teil nach 205 von 289 Sekunden (71 %), Dark Psy Saat 11 nach 141 von 203 (70 %). Ein
    Stück, dessen Hauptteil erst im letzten Drittel anfängt, wirkt wie zwei Stücke hintereinander – davor passiert nichts, was
    man wiedererkennen könnte.

    Gekürzt werden nur **Durchläufe** der Einträge davor, von hinten nach vorn und nie unter einen Durchlauf. Die Kette selbst
    bleibt, wie die Liedform sie gebaut hat."""
    if ERSTER_VOLL <= 0:
        return
    kette, kn = p.get("kette") or [], p.get("kette_n") or []
    if not kette or not kn:
        return
    voll = next((i for i, m in enumerate(kette) if m in DROP_PLAETZE), None)
    if voll in (None, 0):
        return
    takte = [max(1, int(kn[i])) * max(1, int(p["muster"][m]["len"]) // 16) for i, m in enumerate(kette)]
    ges = float(sum(takte)) or 1.0
    # Von hinten nach vorn Durchläufe wegnehmen, bis der erste volle Teil früh genug steht. Jede Runde nimmt einem Eintrag
    # einen Durchlauf – so bleibt die Reihenfolge erhalten und kein Eintrag verschwindet ganz.
    for _ in range(64):
        vor = sum(takte[:voll])
        if vor / ges <= ERSTER_VOLL:
            _teile_takte_neu(p)
            return
        gekuerzt = False
        for i in range(voll - 1, -1, -1):
            if kn[i] > 1 and not _stumm_zu_kurz(p, i, kn):
                kn[i] -= 1
                takte[i] = kn[i] * max(1, int(p["muster"][kette[i]]["len"]) // 16)
                ges = float(sum(takte)) or 1.0
                gekuerzt = True
                break
        if not gekuerzt:
            _teile_takte_neu(p)
            return


def aufbau_zaehmen(p):
    """Der Aufbau darf nie lauter sein als der Drop, auf den er zuläuft (tests/liedteil_test.py prüft das).

    Im Aufbau fällt die Kick weg und oft auch der Bass – dafür läuft die Linie durch, meist in Sechzehnteln und eine Lage
    höher. Genau dort hört das Ohr am empfindlichsten hin: eine durchlaufende helle Linie ist lauter als ein Drop aus Kick,
    Bass und ein paar Linientönen, obwohl im Drop viel mehr los ist. Läuft die Linie im Aufbau also deutlich dichter als die
    im Drop, spielt sie leiser. Sie bleibt hell und drängend – der Drop bleibt der lauteste Augenblick.

    Anschlagstärken, nichts sonst: Noten, Lagen und Zeiten bleiben, wie sie sind."""
    mu = p.get("muster") or []

    def dichte(nr, t_):
        if not (0 <= nr < len(mu)):
            return 0.0
        m_ = mu[nr]
        n_ = max(1, int(m_.get("len") or 0))
        return sum(1 for s in m_["spuren"][t_][:n_] if s) / (n_ / 16.0)

    # ab 1.93 auch die Trommeln: Der Aufbau ist jetzt vier Takte lang, sein Wirbel trägt darum doppelt so viele Schläge wie
    # früher – gemessen lag der Teil damit über dem Drop (tests/liedteil_test.py: Tekk Saat 21 +0,72 LU). Dieselbe Regel wie
    # für die Linie: Wer dichter läuft als der Drop, spielt leiser.
    for t_ in ((1, 2, 5, 6) if AUFBAU_VIER_KETTE else (5, 6)):      # (ohne den vier Takte langen Aufbau wie 1.92: nur die Linie)
        werte = [dichte(nr, t_) for nr in DROP_PLAETZE]
        d_drop = sum(werte) / len(werte) if werte else 0.0      # der Schnitt der vollen Variationen, nicht die dichteste
        for nr in AUFBAU_PLAETZE:
            if not (0 <= nr < len(mu)):
                continue
            d_auf = dichte(nr, t_)
            if d_auf <= max(1.0, d_drop * 1.5):          # nicht dichter als im Drop: der Aufbau darf bleiben, wie er ist
                continue
            n_ = max(1, int(mu[nr].get("len") or 0))
            for i in range(n_):
                s_ = mu[nr]["spuren"][t_][i]
                if s_:
                    w = list(s_)
                    w[0] = max(1, min(127, int(round(w[0] * AUFBAU_LINIE_LEISER))))
                    mu[nr]["spuren"][t_][i] = w


def _kette(r, aufbau, sanft=False):
    """Die Lied-Kette jedes Mal anders bauen – nach denselben Regeln: es fängt ruhig an, wird voller, atmet einmal durch,
    baut auf, erreicht den Gipfel und läuft aus. Kein Muster steht zweimal hintereinander, kein Aufbau wird wiederholt."""
    haupt, voll = r.sample([1, 4, 5], 3), r.sample([2, 6, 7], 3)
    k = []

    def dazu(m, n):
        if not k or k[-1][0] != m:
            k.append((m, n))

    start = r.random()
    if start < 0.65:
        dazu(0, r.choice([1, 2, 2]))
    elif start < 0.85:
        dazu(10, r.choice([1, 2]))
    dazu(haupt.pop(), r.choice([1, 2, 2]))
    if r.random() < 0.5:
        dazu(haupt.pop(), r.choice([1, 2]))
    dazu(voll.pop(), r.choice([1, 2, 2]))
    if r.random() < 0.45:
        dazu(voll.pop(), r.choice([1, 2]))
    dazu(r.choice([3, 3, 10]), 1)
    for a in aufbau:
        dazu(a, 1)
    dazu(8, r.choice([1, 2, 2]) if not sanft else 1)      # (bei den Ruhigen ist Platz 8 „Alle“: einmal genügt)
    if voll and r.random() < 0.8:
        dazu(voll.pop(), r.choice([1, 2, 2]))
    if haupt and r.random() < 0.6:
        dazu(haupt.pop(), r.choice([1, 2]))
    if r.random() < 0.35 and len(aufbau) == 1:                 # zweite Welle mit dem anderen Aufbau
        dazu(r.choice([3, 10]), 1)
        dazu(12 if aufbau[0] == 9 else 9, 1)
        dazu(r.choice([8, 2, 7]), 2)
    if r.random() < 0.3:
        dazu(10, 1)
    dazu(11, r.choice([1, 2]))
    k = k[:16]
    return [m for m, _ in k], [n for _, n in k]


# ---------------------------------------------------------------------------------------------
# Liedformen (ab 1.14): je Stil eigene Formen mit Spannungskurve – Intro, Aufbau, Drop, Breakdown, zweiter Aufbau, zweiter Drop,
# Outro – und Teile von 8, 16 oder 32 Takten. Jeder Teil hat eine Rolle (für die Regie: Fills, Übergänge, Entwicklung) und eine
# Energie (0 … 1). Die Würfel-Art (die „Stimmung“) wählt mit (Minimal und Verträumt mögen die ruhigen Formen, Wild die
# drängenden) und dehnt oder strafft die Teile (Verträumt: lange Intros und Breakdowns, Wild: kurze Intros, lange Drops …).
# Ein Wurf wiederholt die Form der letzten Würfe nicht (Gedächtnis im Projekt: „formen_zuletzt“).
#
# Schreibweise: „Teil:Bausteine | Teil:Bausteine …“; ein Baustein ist ein Zeichen und Takte:
#   I Intro · H Hauptteil (wechselt durch Haupt, Haupt 2, Haupt 3) · V voller Teil (Voll, Voll 2, Voll 3) · B Break · N Nackt ·
#   A/Z die beiden Aufbauten (immer ein Durchlauf) · G Gipfel · O Outro · #n/t = Variation n für t Takte (Dub: die Versionen)
#   T Halbzeit (ab 1.68) · L Loch (ab 1.68) – siehe unten
# Der Teil-Name bestimmt Rolle und Energie (TEIL_ART); eine Ziffer dahinter zählt nur (Drop 2).
# ---------------------------------------------------------------------------------------------
TEIL_ART = {"Intro": ("intro", 0.25), "Aufbau": ("aufbau", 0.55), "Schwebe": ("aufbau", 0.5), "Drop": ("drop", 1.0), "Höhepunkt": ("drop", 0.9),
            "Breakdown": ("breakdown", 0.3), "Groove": ("groove", 0.7), "Outro": ("outro", 0.2), "Strophe": ("groove", 0.55),
            "Refrain": ("drop", 0.85), "Hook": ("drop", 0.85), "Bridge": ("breakdown", 0.4), "Switch": ("drop", 1.0), "Riddim": ("groove", 0.6),
            "Vokal": ("drop", 0.8), "Echo-Loch": ("breakdown", 0.25), "Version": ("groove", 0.55), "Hall-Fahne": ("aufbau", 0.4),
            "Filter-Fahrt": ("aufbau", 0.5), "Alle": ("drop", 0.9), "Drum & Bass": ("groove", 0.5), "Stopp": ("breakdown", 0.35), "Beat": ("groove", 0.6),
            # ab 1.59
            "Gipfel": ("drop", 0.95), "Insel": ("breakdown", 0.22), "Stille": ("breakdown", 0.08), "Anlauf": ("aufbau", 0.5),
            # ab 1.68
            "Halbzeit": ("groove", 0.65), "Loch": ("breakdown", 0.12), "Schleppe": ("groove", 0.6)}
# je Stil: (Name, Gewicht, Teile, was man hört). Ruhige und drängende Namen stehen in FORM_RUHIG / FORM_DRANG.
# ---- Mehr Reihenfolgen und Proportionen (ab 1.59) ----
# Gemessen (werkzeug/vielfalt.py, 40 Würfe Dark Psy auf Stand 1.57): vier Liedformen je Stil, vier Reihenfolgen der Teile, die
# drei häufigsten deckten 82,5 % – und der erste Drop lag nur je auf Takt 24, 48, 56 oder 88. Deshalb gibt es jetzt je Stil
# zehn bis vierzehn Formen, und vor allem verschiedene **Stellen** für den ersten Drop: sofort, nach vier Takten, in der Mitte,
# erst im letzten Drittel – oder gar nicht. Die Spannungskurve wird für jede neue Form Takt für Takt geprüft (tests/lied_test.py).

DURCHLAUF_BOGEN = True      # ab 1.85: Im „Durchlauf“ stehen die Variationen nach Dichte (Schalter für den Beleg)

def _mehr(lang=True, drop="Drop", gipfel="Gipfel", groove="Groove", bridge="Breakdown", ruhig=False):
    """Die zusätzlichen Formen einer Stil-Familie. lang: Intro, Breakdown und „nackt“ 16 Takte (Psy, die Ruhigen) oder 8 (Tekk,
    Techno, Beat-Familie). drop/gipfel/groove/bridge: wie die Teile in diesem Stil heißen („Drop“, „Höhepunkt“, „Refrain“ …).
    ruhig: zusätzlich zwei Formen ganz ohne Drop (ein durchlaufendes Stück) – nur für die ruhigen Stile."""
    g = 16 if lang else 8
    h, v, n = 16, 16, g
    D, G, H, B = drop, gipfel, groove, bridge
    formen = [
        ("Sofort voll", 14, f"{D}:V{v} V{v} | {H}:H{h} | {B}:B{g} | Aufbau:N6 A | {D} 2:G{v} V{v} | {H} 2:N{n} | Outro:O8",
         "kein Intro, kein Aufbau – es geht sofort voll los, Luft kommt erst später"),
        ("Falscher Drop", 13, f"Intro:I{g} H{h} | Aufbau:N6 A | {D}:V{v} | {B}:B8 | Aufbau 2:N8 H8 Z | {D} 2:V{v} G{v} | Outro:O8",
         "der erste Drop bricht nach der halben Zeit ab – der ganze kommt erst nach dem Breakdown"),
        ("Später Drop", 13, f"Intro:I{g} | {H}:H{h} H{h} | {H} 2:N{n} H{h} | Aufbau:N6 A | {D}:V{v} V{v} | Outro:O{g}",
         "zwei Drittel Groove, dann erst der Drop"),
        ("Zwei Gipfel", 14, f"Intro:I8 | {H}:H{h} | Aufbau:N6 A | {D}:V{v} | {H} 2:N{n} H{h} | Aufbau 2:N6 Z | {G}:G{v} V{v} | Outro:O8",
         "zwei Höhepunkte, dazwischen Luft zum Atmen"),
        ("Treppe", 12, f"Intro:I8 | Aufbau:N6 A | {D}:V8 | Aufbau 2:N6 Z | {D} 2:V{v} | {B}:B8 | Aufbau 3:N6 A | {G}:G{v} | Outro:O8",
         "drei Drops, jeder größer als der davor"),
        ("Mini-Drop", 11, f"Intro:I{g} | Aufbau:N8 H8 A | {D}:V{v} | Aufbau 2:N6 Z | {D} 2:V{v} V{v} | {B}:B8 | {D} 3:G{v} | Outro:O8",
         "ein sehr langer Aufbau, ein halber Drop – und dann der doppelte"),
        ("Spiegel", 12, f"Intro:I8 N8 | {H}:H{h} | {D}:V{v} | {B}:B{g} | {D} 2:V{v} | {H} 2:H{h} | Outro:N8 O8",
         "gleichmäßig gebaut: in der Mitte der Breakdown, außen die Drops"),
        ("Tunnel", 11, f"{H}:N{n} H{h} H{h} | Aufbau:N6 A | {D}:V{v} V{v} G{v} | Outro:O{g}",
         "ein langer Tunnel und ein einziger großer Drop, kein Breakdown"),
        ("Dreisatz", 11, f"Intro:I8 | {H}:H{h} | {D}:V{v} | {B}:B8 | {H} 2:N{n} | {D} 2:V{v} | {B} 2:B8 | Aufbau:N6 Z | {G}:G{v} | Outro:O8",
         "drei gleich lange Blöcke, jeder mit eigenem Drop"),
        ("Flucht", 10, f"{D}:V8 | {H}:H8 | {D} 2:V8 | {B}:B8 | Aufbau:N6 A | {D} 3:G8 V8 | {H} 2:H8 | {D} 4:V8 | Outro:O8",
         "lauter kurze Teile, es bleibt nie lange stehen"),
    ]
    if not ruhig:
        # Halbzeit und Loch (ab 1.68) – nur in den härteren Familien: bei Psycore, Hi-Tech und Tekk gehört beides zum Genre,
        # in einem Ambient-Techno-Stück hätte ein Einbruch auf halbe Zeit nichts, in das er einbrechen könnte.
        formen += [
            ("Einbruch", 12, f"Intro:I{g} | {H}:H{h} | {D}:V{v} | Halbzeit:T{h} | Aufbau:N6 A | {D} 2:G{v} V{v} | Outro:O8",
             "mitten im Lauf fallen die Trommeln auf halbe Zeit – das Stück sackt in sich zusammen und reißt danach umso heftiger auf"),
            ("Das Loch", 12, f"Intro:I{g} | {H}:H{h} | Aufbau:N6 A | {D}:V{v} V{v} | Loch:L{g} L{g} | {H} 2:N{n} | {G}:G{v} | Outro:O8",
             "nach dem Drop fällt alles weg – keine Kick, keine Hats, nur Fläche und FX – und dann der Gipfel"),
            ("Schleppe", 10, f"{H}:H{h} | Halbzeit:T{h} | {H} 2:H{h} | Aufbau:N6 A | {D}:V{v} G{v} | Schleppe:T{n} | Outro:O8",
             "zweimal fällt der Takt auf halbe Zeit – der Track schleppt sich hin, bevor er wirklich losgeht"),
        ]
    if ruhig:
        formen += [
            # („Durchlauf“ muss volle Variationen enthalten: aus I, H, N und O allein kann in den ruhigen Stilen ein ganzes Lied
            #  ohne eine einzige Melodie entstehen – dort tragen nur die vollen Teile eine. Die Teil-Namen bleiben ruhig, es
            #  gibt also weiter keinen Drop; das Stück füllt sich nur, ohne je aufzureißen.)
            #  Ab 1.85 stehen die Variationen **nach Dichte**: dünn · Groove · Groove · voll · voll · Groove. Vorher war die
            #  Reihenfolge H H | N V | H V, und weil die nackte Variation (N) mitten im Stück steht, sägte die Energie statt zu
            #  steigen – gemessen in Ambient-Techno 7,7 → 8,7 → 3,7 → 10,5 → 5,5 → 9,6. Ein Stück, das sich „nur langsam füllt
            #  und wieder leer läuft“, braucht genau einen Bogen, nicht sechs Sprünge.
            ("Durchlauf", 16, (f"Intro:I{g} | {H}:N{n} H{h} | {H} 2:H{h} V{v} | {H} 3:V{v} H{h} | Outro:O{g}" if DURCHLAUF_BOGEN
                               else f"Intro:I{g} | {H}:H{h} H{h} | {H} 2:N{n} V{v} | {H} 3:H{h} V{v} | Outro:O{g}"),
             "ein durchlaufendes Stück: kein Drop, kein Breakdown – es füllt sich nur langsam und läuft wieder leer"),
            ("Insel", 14, f"Intro:I{g} | {H}:H{h} | {G}:V{v} | Insel:B{g} B{g} | {H} 2:N{n} | {G} 2:G{v} | Outro:O{g}",
             "in der Mitte eine Ambient-Insel: alles tritt zurück, nur Fläche und zweite Stimme bleiben"),
        ]
    return formen


_TEKK_FORMEN = [
    ("Rave-Bogen", 30, "Intro:N8 I8 | Groove:H16 | Aufbau:H6 A | Drop:V16 V16 | Breakdown:B8 | Aufbau 2:N6 Z | Drop 2:G16 V8 | Outro:O8",
     "Intro mit Kick, Groove, Aufbau, ein langer Drop, Breakdown, zweiter Aufbau, zweiter Drop, Outro"),
    ("Kaltstart", 18, "Drop:V16 | Groove:H16 | Breakdown:B8 | Aufbau:H6 A | Drop 2:G16 V16 | Groove 2:N8 | Outro:O8",
     "kein Intro – es geht mit dem Drop los, dann erst Luft holen"),
    ("Doppel-Drop", 22, "Intro:I8 | Aufbau:N6 A | Drop:V16 | Aufbau 2:H6 Z | Drop 2:G16 V16 | Breakdown:B8 | Aufbau 3:N6 A | Drop 3:V16 | Outro:O8",
     "zwei Drops gleich hintereinander, nach dem Breakdown ein dritter"),
    ("Langer Atem", 16, "Intro:I8 N8 | Groove:H16 H16 | Aufbau:N6 A | Drop:V16 V16 | Breakdown:B8 | Groove 2:H16 | Outro:N8 O8",
     "lange Grooves, ein einziger großer Drop"),
]
FORMEN = {
    "Tekk": _TEKK_FORMEN,
    "Hardtekk": [
        ("Hardstyle-Bogen", 30, "Intro:N8 | Aufbau:H6 A | Drop:V16 V16 | Breakdown:B8 | Aufbau 2:N6 Z | Drop 2:G16 V16 | Outro:N8 O8",
         "kurzes Intro, langer Drop, Breakdown, zweiter Drop"),
        ("Dauerfeuer", 20, "Drop:V16 V16 | Breakdown:B8 | Aufbau:H6 A | Drop 2:G16 V16 | Outro:O8", "fast nur Drops"),
        ("Doppel-Drop", 20, "Intro:I8 | Aufbau:N6 A | Drop:V16 | Aufbau 2:H6 Z | Drop 2:G16 V16 | Breakdown:B8 | Aufbau 3:N6 A | Drop 3:V16 | Outro:O8",
         "zwei Drops gleich hintereinander"),
        ("Langer Atem", 14, "Intro:I8 N8 | Groove:H16 H16 | Aufbau:N6 A | Drop:V16 V16 | Breakdown:B8 | Groove 2:H16 | Outro:N8 O8", "lange Grooves, ein großer Drop"),
    ],
    "Techno": [
        ("DJ-Werkzeug", 26, "Intro:N16 | Groove:H16 H16 | Aufbau:H6 A | Drop:V16 V16 | Breakdown:B8 | Groove 2:N8 H8 | Outro:N8 O8",
         "Intro und Outro mit Kick zum Mischen, lange Grooves, ein Drop"),
        ("Hypnose", 22, "Intro:N16 | Groove:H16 V16 H16 | Breakdown:B8 | Aufbau:N6 Z | Drop:G16 V16 | Outro:O16", "kreist lange, bevor es aufgeht"),
        ("Bogen", 24, "Intro:I8 N8 | Groove:H16 | Aufbau:H6 A | Drop:V16 V16 | Breakdown:B16 | Aufbau 2:N6 Z | Drop 2:G16 | Outro:O8",
         "der klassische Bogen mit zwei Drops"),
        ("Kaltstart", 12, "Groove:N8 H16 | Drop:V16 V16 | Breakdown:B8 | Aufbau:H6 A | Drop 2:G16 | Outro:O8", "fängt gleich im Groove an"),
    ],
    "Acid": [
        ("Säure-Bogen", 26, "Intro:N16 | Groove:H16 | Aufbau:H6 A | Drop:V16 V16 | Breakdown:B8 | Aufbau 2:N6 Z | Drop 2:G16 V8 | Outro:O8",
         "die 303 schält sich heraus, Drop, Breakdown, zweiter Drop"),
        ("Hypnose", 22, "Intro:N16 | Groove:H16 V16 H16 | Breakdown:B8 | Aufbau:N6 Z | Drop:G16 V16 | Outro:O16", "die Linie kreist lange"),
        ("Langer Anlauf", 18, "Intro:I8 N16 | Groove:H16 H8 | Aufbau:N6 A | Drop:V16 G16 | Outro:N8 O8", "es dauert, bis es voll wird"),
        ("Kaltstart", 12, "Drop:V16 | Groove:H16 | Breakdown:B8 | Aufbau:N6 A | Drop 2:G16 V16 | Outro:O8", "gleich mit dem Drop"),
    ],
    "Psy-Bounce": [
        ("Bounce-Bogen", 28, "Intro:I8 N8 | Groove:H16 | Aufbau:H6 A | Drop:V16 V16 | Breakdown:B16 | Aufbau 2:N6 Z | Drop 2:G16 V8 | Outro:O8",
         "Intro, Bounce, Drop, Breakdown, zweiter Drop"),
        ("Doppel-Drop", 20, "Intro:I8 | Aufbau:N6 A | Drop:V16 | Aufbau 2:H6 Z | Drop 2:G16 V16 | Breakdown:B8 | Aufbau 3:N6 A | Drop 3:V16 | Outro:O8",
         "zwei Drops gleich hintereinander"),
        ("Kaltstart", 14, "Drop:V16 | Groove:H16 | Breakdown:B16 | Aufbau:N6 A | Drop 2:G16 V16 | Outro:O8", "gleich mit dem Drop"),
        ("Langer Atem", 14, "Intro:I16 | Groove:N8 H16 | Aufbau:H6 A | Drop:V16 V16 | Breakdown:B8 | Groove 2:H16 | Outro:O8", "lange Grooves, ein großer Drop"),
    ],
    "Ambient-Techno": [
        ("Flächen-Aufbau", 30, "Intro:I8 N8 | Schwebe:A H6 | Höhepunkt:V16 V16 | Breakdown:B8 | Schwebe 2:Z N6 | Höhepunkt 2:G16 V8 | Outro:O16",
         "die Flächen bauen sich auf, kein harter Drop – es blüht auf und atmet wieder aus"),
        ("Gezeiten", 22, "Intro:I8 N8 | Groove:H16 | Höhepunkt:V16 | Breakdown:B8 | Groove 2:H16 | Schwebe:A N6 | Höhepunkt 2:G16 | Outro:O16",
         "füllt sich, läuft leer, füllt sich wieder"),
        ("Langer Atem", 22, "Intro:N16 I8 | Groove:H16 H16 | Schwebe:N6 A | Höhepunkt:V16 V16 | Outro:O16", "lange Grooves, ein weiter Höhepunkt"),
        ("Nachtfahrt", 14, "Groove:N8 H16 | Höhepunkt:V16 | Breakdown:B8 | Schwebe:Z H6 | Höhepunkt 2:G16 V16 | Outro:O16", "gleich unterwegs, zwei Höhepunkte"),
    ],
    "Psytrance": [
        ("Reise", 30, "Intro:I16 N16 | Groove:H16 | Aufbau:H6 A | Drop:V16 V16 | Breakdown:B16 | Aufbau 2:N6 Z | Drop 2:G16 V16 | Outro:N8 O8",
         "langes Intro, Drop, Breakdown mit Fläche und Melodie, zweiter Drop"),
        ("Doppel-Drop", 24, "Intro:I16 | Aufbau:N6 A | Drop:V16 | Aufbau 2:H6 Z | Drop 2:G16 V16 | Breakdown:B16 | Aufbau 3:N6 A | Drop 3:V16 G8 | Outro:O8",
         "Doppel-Drop: der zweite kommt gleich nach dem ersten"),
        ("Langes Intro", 18, "Intro:I16 N16 | Groove:H16 H16 | Breakdown:B16 | Aufbau:N6 A | Drop:V16 V16 | Outro:O16", "ein langer Weg zu einem großen Drop"),
        ("Kaltstart", 10, "Drop:N8 V16 | Groove:H16 | Breakdown:B16 | Aufbau:H6 A | Drop 2:G16 V16 | Outro:O8", "gleich mit dem rollenden Bass"),
    ],
    "Dark Psy": [
        ("Abstieg", 28, "Intro:I16 N16 | Groove:H16 | Aufbau:H6 A | Drop:V16 V16 | Breakdown:B16 | Aufbau 2:N6 Z | Drop 2:G16 V16 | Outro:O8",
         "tief hinein: langes Intro, Drop, finsterer Breakdown, zweiter Drop"),
        ("Doppel-Drop", 24, "Intro:I16 | Aufbau:N6 A | Drop:V16 | Aufbau 2:H6 Z | Drop 2:G16 V16 | Breakdown:B16 | Aufbau 3:N6 A | Drop 3:V16 | Outro:O8",
         "Doppel-Drop"),
        ("Langes Intro", 18, "Intro:I16 N16 | Groove:H16 H16 | Breakdown:B16 | Aufbau:N6 A | Drop:V16 V16 | Outro:O16", "ein langer Weg zu einem großen Drop"),
        ("Ritual", 12, "Groove:N16 H16 | Breakdown:B8 | Aufbau:H6 A | Drop:V16 G16 | Breakdown 2:B8 | Aufbau 2:N6 Z | Drop 2:V16 | Outro:O8", "kreisend, zwei Breakdowns"),
    ],
    "Hi-Tech": [
        ("Zwitscher-Reise", 26, "Intro:I16 | Groove:N8 H16 | Aufbau:H6 A | Drop:V16 V16 | Breakdown:B16 | Aufbau 2:N6 Z | Drop 2:G16 V16 | Outro:O8",
         "Intro, Drop, Breakdown, zweiter Drop"),
        ("Doppel-Drop", 24, "Intro:I8 | Aufbau:N6 A | Drop:V16 | Aufbau 2:H6 Z | Drop 2:G16 V16 | Breakdown:B16 | Aufbau 3:N6 A | Drop 3:V16 | Outro:O8", "Doppel-Drop"),
        ("Sturm", 18, "Drop:V16 V16 | Breakdown:B8 | Aufbau:H6 A | Drop 2:G16 V16 | Breakdown 2:B8 | Aufbau 2:N6 Z | Drop 3:V16 G16 | Outro:O8", "fast nur Drops"),
        ("Langes Intro", 12, "Intro:I16 N16 | Groove:H16 | Breakdown:B16 | Aufbau:N6 A | Drop:V16 V16 | Outro:O16", "ein langer Weg zu einem großen Drop"),
    ],
    "Psycore": [
        ("Dauerdruck", 26, "Intro:N16 | Drop:V16 V16 | Aufbau:H6 A | Drop 2:G16 V16 | Breakdown:B16 | Aufbau 2:N6 Z | Drop 3:V16 G16 | Groove:H16 | Outro:O8",
         "kaum Pausen: fast nur Drops"),
        ("Tür ins Haus", 20, "Drop:G16 V16 | Breakdown:B16 | Groove:H16 H16 | Aufbau:N6 A | Drop 2:V16 V16 | Groove 2:N16 | Outro:O8", "fängt mit dem Gipfel an"),
        ("Doppel-Drop", 22, "Intro:I16 N16 | Aufbau:H6 A | Drop:V16 V16 | Aufbau 2:H6 Z | Drop 2:G16 V16 | Breakdown:B16 | Aufbau 3:N6 A | Drop 3:V16 G16 | Outro:O8",
         "Doppel-Drop"),
        ("Langes Intro", 12, "Intro:I16 N16 | Groove:H16 H16 | Breakdown:B16 | Aufbau:N6 A | Drop:V16 G16 | Outro:O16", "ein langer Weg zu einem großen Drop"),
    ],
    "Downtempo": [
        ("Strophe und Refrain", 30, "Intro:I8 | Strophe:H16 | Refrain:V16 | Strophe 2:H16 | Refrain 2:V16 | Bridge:B8 | Aufbau:A N6 | Refrain 3:G16 | Outro:O8",
         "Strophe, Refrain, Strophe, Refrain, Bridge, letzter Refrain"),
        ("Sitzung", 22, "Intro:I8 N8 | Strophe:H16 | Bridge:B8 | Strophe 2:H16 | Refrain:V16 | Aufbau:A N6 | Refrain 2:G16 | Outro:O8",
         "ruhig und lang, die Bridge kommt früh"),
        ("Ebbe und Flut", 20, "Intro:I8 | Groove:H16 | Refrain:V16 | Breakdown:B8 N8 | Aufbau:Z H6 | Refrain 2:V16 | Outro:N8 O8", "füllt sich, läuft leer, füllt sich wieder"),
        ("Kaltstart", 10, "Refrain:V16 | Strophe:H16 | Bridge:B8 | Aufbau:A N6 | Refrain 2:G16 V8 | Outro:O8", "gleich mit dem Refrain"),
    ],
    # Dub (1.35): die Variationen sind Mischpult-Zustände; „#1/14 #4/2“ = vierzehn Takte Riddim, dann zwei Takte Version – der Echo-Wurf am
    # Ende der Phrase (auch „#1/6 #4/2“). Ebenso „#2/14 #7/2“ (Melodie, ihr letzter Ton fliegt) und „#10/14 #12/2“ (Drum & Bass, Filter-Fahrt).
    # Höchstens 16 Ketten-Einträge je Form.
    "Dub": [
        ("Platte und Version", 34, "Intro:I4 | Riddim:#1/14 #4/2 | Vokal:#2/14 #7/2 | Echo-Loch:B4 | Drum & Bass:#10/8 | Version:#5/14 #4/2 | Hall-Fahne:#9/2 | "
         "Alle:#8/16 | Vokal 2:#2/14 #7/2 | Drum & Bass 2:#10/14 #12/2 | Outro:O8",
         "erst die Platte mit Melodie, dann die Version auf der B-Seite: zerlegt, im Echo"),
        ("Sitzung", 20, "Intro:I4 | Riddim:#1/14 #4/2 | Vokal:#2/14 #7/2 | Version:#5/8 #1/6 #4/2 | Echo-Loch:B4 | Hall-Fahne:#9/2 | "
         "Alle:#8/8 #6/6 #7/2 | Drum & Bass:#10/8 #12/2 | Outro:O8",
         "lange im Riddim, der Mischer spielt"),
        ("Schleife", 16, "Riddim:#10/4 #1/10 #4/2 | Version:#5/8 #1/6 #4/2 | Echo-Loch:B4 | Filter-Fahrt:#12/2 | Vokal:#2/14 #7/2 | Drum & Bass:#10/8 | "
         "Alle:#8/16 #6/14 #7/2 | Outro:O8",
         "kreist um den Riddim – wenig Auf und Ab"),
        ("Ebbe und Flut", 14, "Intro:I4 | Riddim:#1/6 #4/2 | Vokal:#2/14 #7/2 | Echo-Loch:B4 | Version:#5/16 | Hall-Fahne:#9/2 | Alle:#8/8 #2/6 #7/2 | "
         "Drum & Bass:#10/6 #12/2 | Vokal 2:#6/14 #7/2 | Outro:O8",
         "füllt sich, läuft leer, füllt sich wieder"),
        ("Bogen", 12, "Intro:I4 | Riddim:#1/14 #4/2 | Vokal:#2/8 #6/6 #7/2 | Echo-Loch:B4 | Filter-Fahrt:#12/2 | Alle:#8/8 #2/6 #7/2 | "
         "Version:#10/16 #5/14 #4/2 | Outro:O8",
         "der Bogen: einmal voll, einmal zerlegt"),
        ("Soundsystem", 10, "Riddim:#10/8 #1/6 #4/2 | Alle:#8/8 #2/6 #7/2 | Echo-Loch:B4 | Version:#5/8 #1/6 #4/2 | Filter-Fahrt:#12/2 | Alle 2:#8/16 | "
         "Drum & Bass:#10/8 | Vokal:#2/14 #7/2 | Outro:O8",
         "gleich mit Trommeln und Bass – wie eine Platte auf dem Soundsystem"),
        # Vier weitere ab 1.82: Dub hatte als einziger Stil nur elf Liedformen (die anderen 16 bis 17), und gemessen waren von
        # 24 Würfen nur neun Formen verschieden – zusammen mit 14 % Zwillingen der schlechteste Wert aller Stile
        # (werkzeug/vielfalt.py). Die vier sind in der Sprache des Genres gebaut, nicht aus der EDM-Schublade.
        ("Showcase", 16, "Intro:I4 | Vokal:#2/14 #7/2 | Riddim:#1/14 #4/2 | Vokal 2:#6/14 #7/2 | Echo-Loch:B4 | Hall-Fahne:#9/2 | Alle:#8/16 | "
         "Version:#10/8 #5/6 #4/2 | Outro:O8",
         "wie die Showcase-Platte: erst der Gesangs-Schnitt, dann seine Version – zweimal im Wechsel"),
        ("Steppers", 14, "Riddim:#1/14 #4/2 | Alle:#8/8 #2/6 #7/2 | Version:#5/16 | Echo-Loch:B8 | Drum & Bass:#10/8 #12/2 | Alle 2:#8/16 | "
         "Vokal:#2/14 #7/2 | Outro:O8",
         "durchlaufender Steppers-Riddim, ein langes Echo-Loch in der Mitte"),
        ("Dub-Out", 12, "Intro:I4 | Riddim:#1/14 #4/2 | Vokal:#2/14 #7/2 | Dub-Out:#10/16 #12/2 | Echo-Loch:B8 | Hall-Fahne:#9/2 | Alle:#8/16 | "
         "Version:#5/14 #4/2 | Outro:O8",
         "mittendrin fällt alles weg: sechzehn Takte nur Trommeln, Bass und Echo"),
        ("Rewind", 10, "Riddim:#1/8 #4/2 | Alle:#8/8 | Hall-Fahne:#9/2 | Riddim 2:#1/14 #4/2 | Vokal:#2/14 #7/2 | Echo-Loch:B4 | "
         "Version:#5/8 #1/6 #4/2 | Alle 2:#8/8 #6/6 #7/2 | Outro:O8",
         "einmal kurz voll, Hall-Fahne, und zurück auf Anfang – der Rewind"),
    ],
    "Dub-Techno": [
        ("Nebelbank", 26, "Intro:N16 | Groove:H16 H16 | Breakdown:B8 | Schwebe:A N6 | Höhepunkt:V16 V16 | Outro:O16", "lange im Nebel, ein weiter Höhepunkt"),
        ("Dub-Bogen", 26, "Intro:I8 N8 | Groove:H16 | Schwebe:A N6 | Höhepunkt:V16 V16 | Breakdown:B16 | Schwebe 2:Z H6 | Höhepunkt 2:G16 | Outro:O16",
         "Aufbau, Höhepunkt, Breakdown im Echo, zweiter Höhepunkt"),
        ("Gezeiten", 20, "Intro:N16 | Groove:H16 | Höhepunkt:V16 | Breakdown:B16 | Groove 2:H16 | Schwebe:A N6 | Höhepunkt 2:G16 | Outro:O16", "füllt sich und läuft leer"),
        ("Kaltstart", 10, "Groove:N8 H16 | Höhepunkt:V16 | Breakdown:B8 | Schwebe:A H6 | Höhepunkt 2:G16 V16 | Outro:O16", "gleich unterwegs"),
    ],
    "Synthwave": [
        ("Strophe und Refrain", 30, "Intro:I8 | Strophe:H16 | Refrain:V16 | Strophe 2:H16 | Refrain 2:V16 | Bridge:B8 | Aufbau:N6 A | Refrain 3:G16 | Outro:O8",
         "Strophe, Refrain, Strophe, Refrain, Bridge, letzter Refrain"),
        ("Brücke", 22, "Intro:I8 | Strophe:H16 | Refrain:V16 | Bridge:B16 | Aufbau:N6 Z | Refrain 2:G16 V16 | Outro:O8", "die lange Bridge teilt das Lied"),
        ("Nachtfahrt", 18, "Intro:I16 | Strophe:N8 H16 | Refrain:V16 | Bridge:B8 | Strophe 2:H16 | Aufbau:N6 A | Refrain 2:G16 | Outro:O16",
         "ein langes Intro, dann Strophe und Refrain"),
        ("Kaltstart", 10, "Refrain:V16 | Strophe:H16 | Refrain 2:V16 | Bridge:B8 | Aufbau:N6 A | Refrain 3:G16 | Outro:O8", "gleich mit dem Refrain"),
    ],
    "Darkwave": [
        ("Strophe und Refrain", 28, "Intro:I8 | Strophe:H16 | Refrain:V16 | Strophe 2:H16 | Refrain 2:V16 | Bridge:B8 | Aufbau:N6 A | Refrain 3:G16 | Outro:O8",
         "Strophe, Refrain, Strophe, Refrain, Bridge, letzter Refrain"),
        ("Brücke", 22, "Intro:I8 | Strophe:H16 | Refrain:V16 | Bridge:B16 | Aufbau:N6 Z | Refrain 2:G16 V16 | Outro:O8", "die lange Bridge teilt das Lied"),
        ("Maschine", 18, "Intro:N16 | Strophe:H16 H16 | Refrain:V16 | Bridge:B8 | Aufbau:N6 A | Refrain 2:G16 | Outro:N8 O8", "die Maschine läuft lange, bevor der Refrain kommt"),
        ("Kaltstart", 10, "Refrain:V16 | Strophe:H16 | Refrain 2:V16 | Bridge:B8 | Aufbau:N6 A | Refrain 3:G16 | Outro:O8", "gleich mit dem Refrain"),
    ],
    "Hip-Hop": [
        ("Strophe und Hook", 32, "Intro:I4 | Strophe:H16 | Hook:V8 | Strophe 2:H16 | Hook 2:V8 | Bridge:B8 | Beat:N6 | Stopp:A | Hook 3:G8 | Outro:O8",
         "Strophe, Hook, Strophe, Hook, Bridge, letzte Hook"),
        ("Brücke", 20, "Intro:I4 | Strophe:H16 | Hook:V8 | Bridge:B16 | Beat:N6 | Stopp:Z | Hook 2:G8 V8 | Outro:O8", "die lange Bridge teilt den Beat"),
        ("Sitzung", 16, "Intro:I8 | Strophe:H16 H16 | Hook:V8 | Bridge:B8 | Beat:N6 | Stopp:A | Hook 2:G8 | Outro:O8", "lange Strophen"),
        ("Kaltstart", 12, "Hook:V8 | Strophe:H16 | Hook 2:V8 | Bridge:B8 | Beat:N6 | Stopp:A | Hook 3:G8 | Outro:O8", "gleich mit der Hook"),
    ],
    "Dubstep": [
        ("Build-Drop-Switch", 32, "Intro:I8 N8 | Aufbau:H6 A | Drop:V16 | Switch:V16 | Breakdown:B8 | Aufbau 2:N6 Z | Drop 2:G16 | Switch 2:V8 | Outro:O8",
         "Aufbau, Drop, der Switch (ein anderer Bass), Breakdown, zweiter Aufbau, zweiter Drop"),
        ("Doppel-Drop", 22, "Intro:I8 | Aufbau:N6 A | Drop:V16 | Aufbau 2:H6 Z | Drop 2:G16 V16 | Breakdown:B8 | Aufbau 3:N6 A | Drop 3:V16 | Outro:O8", "Doppel-Drop"),
        ("Halbzeit-Reise", 16, "Intro:I16 | Groove:N8 H16 | Aufbau:H6 A | Drop:V16 V16 | Breakdown:B16 | Groove 2:H16 | Outro:O8", "lang und schwer, ein großer Drop"),
        ("Kaltstart", 12, "Drop:V16 | Switch:V16 | Breakdown:B16 | Aufbau:N6 A | Drop 2:G16 V16 | Switch 2:V16 | Outro:O8", "gleich mit dem Drop"),
    ],
    "Glitch-Hop": [
        ("Strophe und Hook", 28, "Intro:I4 | Strophe:H16 | Hook:V8 | Strophe 2:H16 | Hook 2:V8 | Bridge:B8 | Beat:N6 | Stopp:A | Hook 3:G8 | Outro:O8",
         "Strophe, Hook, Strophe, Hook, Bridge, letzte Hook"),
        ("Stotter-Bogen", 22, "Intro:I8 | Groove:H16 | Aufbau:N6 A | Drop:V16 | Breakdown:B8 | Aufbau 2:H6 Z | Drop 2:G16 V8 | Outro:O8", "Aufbau, Drop, Breakdown, zweiter Drop"),
        ("Sitzung", 16, "Intro:I8 | Groove:H16 H16 | Drop:V16 | Bridge:B8 | Beat:N6 | Stopp:A | Drop 2:G8 | Outro:O8", "lange im Groove"),
        ("Kaltstart", 12, "Drop:V16 | Groove:H16 | Bridge:B8 | Beat:N6 | Stopp:A | Drop 2:G16 V8 | Outro:N8 O8", "gleich mit dem Drop"),
    ],
}
# ---- je Stil die zehn bis zwölf zusätzlichen Formen aus _mehr() (ab 1.59) ----
for _s, _arg in (("Tekk", dict(lang=False)), ("Hardtekk", dict(lang=False)), ("Techno", dict(lang=False)), ("Acid", dict(lang=False)),
                 ("Psy-Bounce", dict()), ("Psytrance", dict()), ("Dark Psy", dict()), ("Hi-Tech", dict()), ("Psycore", dict()),
                 ("Ambient-Techno", dict(drop="Höhepunkt", gipfel="Höhepunkt", groove="Schwebe", ruhig=True)),
                 ("Dub-Techno", dict(drop="Höhepunkt", gipfel="Höhepunkt", groove="Schwebe", ruhig=True)),
                 ("Downtempo", dict(drop="Refrain", gipfel="Refrain", groove="Strophe", bridge="Bridge", ruhig=True)),
                 ("Synthwave", dict(drop="Refrain", gipfel="Refrain", groove="Strophe", bridge="Bridge")),
                 ("Darkwave", dict(drop="Refrain", gipfel="Refrain", groove="Strophe", bridge="Bridge")),
                 ("Hip-Hop", dict(lang=False, drop="Hook", gipfel="Hook", groove="Strophe", bridge="Bridge")),
                 ("Glitch-Hop", dict(lang=False, drop="Hook", gipfel="Hook", groove="Strophe", bridge="Bridge")),
                 ("Dubstep", dict(lang=False))):
    _da_ = {n for n, _, _, _ in FORMEN[_s]}
    FORMEN[_s] = FORMEN[_s] + [f for f in _mehr(**_arg) if f[0] not in _da_]
# Dub baut seine Formen aus Mischpult-Zuständen – er bekommt eigene Reihenfolgen statt der gemeinsamen
FORMEN["Dub"] = FORMEN["Dub"] + [
    ("Sofort voll", 12, "Alle:#8/16 | Riddim:#1/14 #4/2 | Echo-Loch:B4 | Filter-Fahrt:#12/2 | Vokal:#2/14 #7/2 | Version:#5/14 #4/2 | Drum & Bass:#10/8 | Outro:O8",
     "gleich alles auf einmal, danach wird abgebaut"),
    ("Später Drop", 12, "Intro:I4 | Riddim:#1/14 #4/2 #10/8 | Version:#5/14 #4/2 | Echo-Loch:B4 | Filter-Fahrt:#12/2 | Alle:#8/16 #6/14 #7/2 | Outro:O8",
     "lange im Riddim, der volle Satz kommt erst zum Schluss"),
    ("Insel", 12, "Intro:I4 | Riddim:#1/14 #4/2 | Vokal:#2/14 #7/2 | Insel:B4 B4 | Hall-Fahne:#9/2 | Filter-Fahrt:#12/2 | Alle:#8/16 | Version:#5/14 #4/2 | Outro:O8",
     "in der Mitte eine Insel: nur Hall, Fläche und zweite Stimme"),
    ("Spiegel", 10, "Intro:I4 | Riddim:#1/14 #4/2 | Alle:#8/16 | Echo-Loch:B4 | Filter-Fahrt:#12/2 | Alle 2:#6/14 #7/2 | Version:#5/14 #4/2 | Outro:O8",
     "außen die vollen Teile, in der Mitte das Echo-Loch"),
    ("Durchlauf", 10, "Riddim:#1/14 #4/2 | Version:#5/8 #1/6 #4/2 | Vokal:#2/14 #7/2 | Drum & Bass:#10/8 #12/2 | Riddim 2:#1/14 #4/2 | Vokal 2:#6/14 #7/2 | Outro:O8",
     "läuft durch, ohne je ganz aufzumachen"),
]
# Formen, die mit Absicht ohne Aufbau auskommen (ab 1.59): „Drop ohne Aufbau“ und das durchlaufende Stück. Der Test
# tests/kern_test.py kennt sie – überall sonst gehört in jede Kette ein Aufbau.
FORM_OHNE_AUFBAU = ("Spiegel", "Durchlauf", "Insel")
FORM_RUHIG = ("Langer Atem", "Sitzung", "Schleife", "Ebbe und Flut", "Langes Intro", "Nachtfahrt", "Gezeiten", "Nebelbank", "Hypnose", "DJ-Werkzeug",
              "Halbzeit-Reise", "Langer Anlauf", "Später Drop", "Tunnel", "Durchlauf", "Insel", "Spiegel")
FORM_DRANG = ("Kaltstart", "Doppel-Drop", "Dauerdruck", "Tür ins Haus", "Dauerfeuer", "Sturm", "Soundsystem", "Sofort voll", "Flucht", "Treppe")
FORM_VORRAT = {stil: [(n, w) for n, w, _, _ in f] for stil, f in FORMEN.items()}
LIEDFORMEN = {}
for _f in FORMEN.values():
    for _n, _w, _t, _b in _f:
        LIEDFORMEN.setdefault(_n, _b)
# wie die Stimmung (Würfel-Art) die Teile dehnt oder strafft: je Rolle ein Faktor auf die Takte (Aufbauten bleiben ein Durchlauf)
STIMMUNG_TAKTE = {"Verträumt": {"intro": 1.5, "breakdown": 1.5, "outro": 1.5, "drop": 0.75},
                  "Wild": {"intro": 0.5, "breakdown": 0.5, "drop": 1.25, "outro": 0.5},
                  "Minimal": {"groove": 1.5, "drop": 0.75, "intro": 1.25},
                  "Dunkel": {"breakdown": 1.5, "intro": 1.25},
                  "Orchester": {"breakdown": 1.25}}


# ---- Teil-Längen würfeln (ab 1.68) ----
# Bis 1.65 stand die Länge jedes Liedteils in der Form: „Drop:V16 V16“ waren immer 32 Takte, und nur die Stimmung dehnte sie
# je Rolle um einen festen Faktor (STIMMUNG_TAKTE). Zwei Würfe derselben Form hatten darum **Takt für Takt denselben Aufbau** –
# derselbe Drop an derselben Stelle, gleich lang. Hier bekommt jeder Teil je Wurf einen eigenen Faktor. Das Ergebnis muss auf
# dem Raster der üblichen Teil-Längen landen (4/8/12/16/24/32/48 Takte), sonst gilt der Faktor nicht: ein Teil von 6 oder 28
# Takten läge quer zur Lied-Kette und zu den Bögen. Aufbauten bleiben unangetastet – die sind immer ein Durchlauf.
TEIL_LAENGEN = (4, 8, 12, 16, 24, 32, 48)
LAENGE_WUERFEL = {
    "intro":     ((0.5, 2), (0.75, 2), (1.0, 5), (1.5, 3), (2.0, 2)),
    "groove":    ((0.5, 1), (0.75, 2), (1.0, 4), (1.5, 3), (2.0, 2)),
    "drop":      ((0.75, 2), (1.0, 5), (1.5, 3), (2.0, 1)),
    # Ein Breakdown wird nur kürzer, nie länger gewürfelt: seit 1.15 gilt, dass er ein Liedteil von 4 bis 16 Takten ist –
    # eine Atempause, kein Stillstand. Lang wird er nur dort, wo er es sein soll: in der Form „Das Loch“, die ihre Länge
    # ausgeschrieben mitbringt.
    "breakdown": ((0.5, 2), (0.75, 3), (1.0, 5)),
    "outro":     ((0.5, 2), (0.75, 2), (1.0, 4), (1.5, 2)),
    "aufbau":    ((1.0, 1),),
}


# In den ruhigen Stilen, den Wellen und Dub wird ein voller Teil nie **länger** gewürfelt, nur kürzer. Gemessen
# (tests/abgleich_test.py, Ambient-Techno Saat 27): ein Höhepunkt von 32 statt 16 Takten hebt die Präsenz im gemessenen
# Ausschnitt um 1,3 dB und schiebt den Stil aus seinem Korridor. Diese Stile leben nicht davon, lange auf dem Gipfel zu
# stehen – ein Ambient-Techno-Stück, das 24 oder 32 Takte am Stück voll dasteht, ist keins mehr. Die anderen Rollen werden
# dort ganz normal gewürfelt, die Vielfalt im Aufbau bleibt also.
DROP_NICHT_LAENGER = ("ruhig", "welle", "dub")


def _laenge_faktor(r, rolle, lang, zug, fam=None):
    """Der Längen-Faktor eines Teils, in der Reihenfolge, in der er versucht wird (der erste, der aufs Raster passt, gilt).

    lang: `form_lang` des Charakters (erzählende Charaktere mögen lange Teile, knappe kurze).
    zug:  wie weit das Lied bisher über oder unter seiner gedachten Länge liegt (< 1 zu kurz, > 1 zu lang). Damit zieht sich
          ein Lied, das schon aus dem Ruder läuft, von selbst wieder zusammen – sonst käme irgendwann ein Zwölf-Minuten-Wurf."""
    v = LAENGE_WUERFEL.get(rolle) or LAENGE_WUERFEL["groove"]
    if rolle == "drop" and fam in DROP_NICHT_LAENGER:
        v = [(f, w) for f, w in v if f <= 1.0]
    gew = []
    for f, w in v:
        w *= lang if f > 1.0 else (1.0 / lang if f < 1.0 else 1.0)
        if zug > 1.12 and f > 1.0:                        # schon zu lang: lange Teile werden unwahrscheinlicher
            w *= 0.25
        elif zug < 0.88 and f < 1.0:
            w *= 0.25
        gew.append(max(0.01, w))
    reihe = []
    rest = [f for f, _ in v]
    g = list(gew)
    while rest:                                            # ohne Zurücklegen ziehen: die ganze Reihenfolge würfeln
        i = r.choices(range(len(rest)), g)[0]
        reihe.append(rest.pop(i))
        g.pop(i)
    return reihe


# Welche Formen eine Halbzeit bzw. ein Loch brauchen (ab 1.68) und wie oft ein Wurf überhaupt eines davon bekommt.
# Die Entscheidung fällt im Wurf, nicht in der Form – siehe liedform().
FORM_BRAUCHT_HALBZEIT = ("Einbruch", "Schleppe")
FORM_BRAUCHT_LOCH = ("Das Loch",)
HALBZEIT_CHANCE = 0.3                                      # in den härteren Familien; die ruhigen bekommen keine
LOCH_CHANCE = 0.25
# Hip-Hop steht bewusst nicht dabei: Trap läuft ohnehin im halben Tempo, und Boom Bap bei 90 BPM noch einmal zu halbieren
# wäre ein Trauermarsch.
HALBZEIT_FAMILIEN = ("tekk", "techno", "psy", "core", "welle")
# Die Halbzeit sitzt nie auf dem ersten Haupt-Platz (A2): der trägt die Handschrift des Stils – daran erkennt man ihn, und
# darauf schauen die Stil-Prüfungen. Sie nimmt B1 oder B2.
HALBZEIT_PLAETZE = (4, 5)


# ---- Der Kick-Charakter (ab 1.70) ----
# Bei Tekk und Hardtekk ist die Kick das Genre, und bei Psy entscheidet sie über den Sog. Bis 1.69 wurden je Wurf nur das
# Sample und die Stimmung gewürfelt – Ausklang, Zerre, Sub, Fett, Nachklang und Akzent standen je Stil **fest**. Zwei Würfe
# desselben Stils hatten damit dieselbe Kick, nur mit einem anderen Sample darunter. Hier bekommt jeder Wurf einen benannten
# Kick-Charakter, der an diesen Reglern dreht – als Faktor bzw. Zuschlag auf das, was der Stil vorgibt, nicht als fester Wert:
# die Handschrift des Stils bleibt, sie bekommt nur eine Ausprägung.
# Der Feinschliff (schliff._kick_mass) misst danach die Kick und zieht ihren Pegel zurecht – der Charakter hebt also nie die
# Lautheit des Tracks, er ändert die Form des Schlags.
# Der Ausklang wird nur **gekürzt**, nie verlängert: der Feinschliff setzt ihn so, dass die Kick nicht länger klingt als ihr
# Platz im Takt (schliff._kick_mass), und diese Grenze ist hart. Das „lange“ Gefühl macht darum der Nachklang (rel), nicht der
# Ausklang. (Die erste Fassung multiplizierte den Ausklang vor dem Feinschliff und hob ihn damit von 0,35 auf 0,82 – gemessen
# fiel Dark Psy dadurch auf −29,1 dB Höhen, weil die Kick den ganzen Raum zudeckte.)
KICK_ARTEN = {
    "Brett":    dict(decay=1.00, drive=0.10, sub=0.30, fat=0.18, rel=1.8, accent=0.04, text="lang und breit, mit Sub darunter"),
    "Nagel":    dict(decay=0.72, drive=0.14, sub=0.00, fat=0.00, rel=0.7, accent=0.10, text="kurz und hart, viel Klick"),
    "Pumpe":    dict(decay=1.00, drive=0.00, sub=0.34, fat=0.10, rel=1.6, accent=0.00, text="weich und tief, sie pumpt mehr als sie schlägt"),
    "Knüppel":  dict(decay=0.88, drive=0.18, sub=0.10, fat=0.22, rel=0.9, accent=0.08, text="verzerrt und fett, mitten ins Gesicht"),
    "Trocken":  dict(decay=0.78, drive=0.04, sub=0.00, fat=0.00, rel=0.8, accent=0.02, text="trocken, ohne Nachklang"),
    "Rund":     dict(decay=1.00, drive=0.02, sub=0.16, fat=0.08, rel=1.2, accent=0.00, text="rund und satt, nichts sticht heraus"),
    "Spitz":    dict(decay=0.70, drive=0.08, sub=0.00, fat=0.00, rel=0.7, accent=0.12, text="spitz und schnell – macht Platz für den Bass"),
    "Tief":     dict(decay=1.00, drive=0.00, sub=0.32, fat=0.06, rel=1.4, accent=0.00, text="tief und lang, sie trägt den Raum"),
}
KICK_VORRAT = {
    "tekk":   [("Brett", 26), ("Knüppel", 24), ("Nagel", 20), ("Trocken", 14), ("Rund", 10), ("Pumpe", 6)],
    "techno": [("Rund", 28), ("Trocken", 22), ("Brett", 18), ("Pumpe", 16), ("Nagel", 10), ("Knüppel", 6)],
    "psy":    [("Spitz", 30), ("Trocken", 24), ("Nagel", 18), ("Tief", 14), ("Rund", 10), ("Brett", 4)],
    "core":   [("Nagel", 28), ("Spitz", 24), ("Knüppel", 20), ("Trocken", 16), ("Brett", 8), ("Rund", 4)],
    "ruhig":  [("Rund", 30), ("Tief", 26), ("Pumpe", 22), ("Trocken", 14), ("Brett", 8)],
    "welle":  [("Rund", 28), ("Trocken", 24), ("Tief", 20), ("Pumpe", 16), ("Nagel", 12)],
    "hiphop": [("Tief", 30), ("Rund", 24), ("Trocken", 20), ("Pumpe", 16), ("Brett", 10)],
    "dub":    [("Tief", 34), ("Rund", 26), ("Pumpe", 24), ("Trocken", 16)],
}


# Wie weit der Charakter an der Kick drehen darf. Bei Psy und Psycore ist der Korridor des Genres eng und die Kick trägt dort
# fast die ganze Tiefe: schon ein halber Schritt mehr Sub oder Zerre schiebt über den Begrenzer die oberen Bänder nach unten
# (gemessen: Dark Psy Saat 21 fiel auf −29,2 dB Höhen, Psycore auf −26,3 dB Präsenz). Dort wirkt der Charakter darum nur halb
# so weit – hörbar bleibt er trotzdem, weil Ausklang und Nachklang mitgehen.
# Wie weit der Charakter an der Kick drehen darf. Bei Psy und Psycore trägt die Kick fast die ganze Tiefe des Tracks und der
# Korridor des Genres ist eng – dort wirkt er etwas zurückhaltender.
KICK_STAERKE = {"psy": 0.7, "core": 0.7, "tekk": 1.0, "techno": 0.9, "ruhig": 0.8, "welle": 0.8, "hiphop": 0.8, "dub": 0.7}


def kick_charakter(p, stil, r):
    """Dem Wurf einen benannten Kick-Charakter geben (dreht nur an Spur 0). → der Name (oder None)

    Eine Kick, die der Nutzer **mit ihren Einstellungen** gut bewertet hat, bleibt unangetastet: „gut“ heißt in dieser Maschine,
    dass genau diese Werte wiederkommen (geschmack.einstellung). Ein Charakter, der sie danach überschriebe, machte das
    Versprechen kaputt (tests/kern_test.py: „gut mit Einstellungen“)."""
    try:
        k_ = geschmack.kennung_fuer(p["spuren"][0]) if hasattr(geschmack, "kennung_fuer") else (p["spuren"][0].get("eigen") or "")
        if k_ and geschmack.einstellung(k_, 0):
            p["kick_art"] = None
            return None
    except Exception:                                      # pragma: no cover
        pass
    fam = bau_familie(stil)
    v = KICK_VORRAT.get(fam) or KICK_VORRAT["tekk"]
    name = r.choices([n for n, _ in v], [w for _, w in v])[0]
    a = KICK_ARTEN[name]
    st = float(KICK_STAERKE.get(fam, 0.8))
    q = p["spuren"][0]["p"]

    def mal(wert, f):                                  # Faktor zur Stärke hin abschwächen (1,35 bei halber Stärke → 1,175)
        return 1.0 + (f - 1.0) * st

    q["decay"] = round(max(0.02, min(1.0, float(q.get("decay", 0.5)) * mal(0, a["decay"]))), 3)
    q["drive"] = round(max(0.0, min(0.62, float(q.get("drive", 0.1)) + a["drive"] * st)), 3)
    q["sub"] = round(max(0.0, min(0.5, float(q.get("sub", 0.0)) + a["sub"] * st)), 3)
    q["fat"] = round(max(0.0, min(0.4, float(q.get("fat", 0.0)) + a["fat"] * st)), 3)
    q["rel"] = round(max(0.0, min(1.0, float(q.get("rel", 0.1)) * mal(0, a["rel"]))), 3)
    q["accent"] = round(max(0.0, min(1.0, float(q.get("accent", 0.6)) + a["accent"] * st)), 3)
    p["kick_art"] = name
    return name


def besonderes_waehlen(r, stil):
    """Ob dieser Wurf eine Halbzeit (und auf welchem Platz) und ein Loch bekommt – gewürfelt aus der Saat, **bevor** die
    Liedform feststeht. So hängen die dreizehn Muster nie an der Form: sie sind das Material, die Form ordnet es nur an.
    → (Platz der Halbzeit oder None, Loch ja/nein)"""
    if bau_familie(stil) not in HALBZEIT_FAMILIEN:
        return None, False
    hz = r.choice(list(HALBZEIT_PLAETZE)) if r.random() < HALBZEIT_CHANCE else None
    return hz, r.random() < LOCH_CHANCE


def formen_fuer(stil):
    return FORMEN.get(stil) or FORMEN["Tekk"]


def form_waehlen(r, stil, art="Klassisch", vermeiden=(), reg=None, halbzeit=None, loch=False):
    """Die Liedform für diesen Wurf: aus den Formen des Stils, nach der Würfel-Art und dem Track-Charakter gewichtet – ohne die
    zuletzt gespielten. reg: die Regler des Charakters (charakter.regler) – wild zieht an den drängenden Formen, ruhig an den
    ruhigen, erzählend an denen mit vielen Teilen."""
    mal = {"Minimal": (2.5, 0.3), "Verträumt": (2.5, 0.3), "Wild": (0.3, 2.5), "Dunkel": (1.5, 0.8)}.get(art, (1.0, 1.0))
    reg = reg or ch_mod.NEUTRAL
    mal = (mal[0] * reg.get("form_ruhig", 1.0), mal[1] * reg.get("form_drang", 1.0))
    lang = reg.get("form_lang", 1.0)
    v = [(n, w * (mal[0] if n in FORM_RUHIG else mal[1] if n in FORM_DRANG else 1.0)
          * (lang if len(form_teile(stil, n)) >= 8 else (1.0 / lang if len(form_teile(stil, n)) <= 6 else 1.0))
          # hat dieser Wurf eine Halbzeit oder ein Loch, soll die Form sie auch benutzen – sonst bliebe das Besondere ungehört
          * (3.0 if (halbzeit is not None and n in FORM_BRAUCHT_HALBZEIT) or (loch and n in FORM_BRAUCHT_LOCH) else 1.0))
         for n, w, _, _ in formen_fuer(stil)]
    aus = set(vermeiden or ())
    if halbzeit is None:                                   # ohne Halbzeit-Platz keine Form, die eine braucht (ab 1.68)
        aus |= set(FORM_BRAUCHT_HALBZEIT)
    if not loch:
        aus |= set(FORM_BRAUCHT_LOCH)
    frei = [(n, w) for n, w in v if n not in aus] or [(n, w) for n, w in v if n not in set(vermeiden or ())] or v
    # Track-Bewertungen „Struktur/Aufbau“: mehrfach schlecht bewertete Formen dieses Stils seltener (ohne Bewertungen: Faktor 1)
    return r.choices([n for n, _ in frei], [w * geschmack.track_gewicht("struktur", stil, n) for n, w in frei])[0]


# ---- Halbzeit und Loch (ab 1.68) ----
# Zwei Teile, die der Würfel bis 1.65 nicht bauen konnte und die bei Psycore, Hi-Tech und Tekk zum Genre gehören:
#
#   Halbzeit („T“)  Die Trommeln spielen halb so schnell, das Tempo bleibt. Die Kick steht nur noch auf der Eins und der Drei,
#                   die Snare auf der Drei, die Hats auf jedem zweiten ihrer alten Schläge – Bass, Melodie und alles Tonale
#                   laufen weiter in ihrem Raster. Das Stück fällt dadurch in sich zusammen, ohne langsamer zu werden. Über
#                   das **Tempo** geht das ausdrücklich nicht: auf der Bühne kommt der Takt von der TR-8S, da lässt sich die
#                   Geschwindigkeit nicht für einen Teil halbieren. Deshalb ein eigenes Muster.
#                   Der Platz dafür kommt aus dem Haupt-Vorrat (1/4/5), damit die freien Plätze D3 und D4 frei bleiben – die
#                   gehören dem Nutzer zum Kopieren, und Platz D2 (13) der Überraschung.
#   Loch („L“)      Der Break ohne alles: Platz 3 trägt ohnehin keine Kick, hier fallen zusätzlich die Hats weg. Übrig bleiben
#                   Fläche, Stab und FX – das Loch, auf das ein Dark-Psy-Satz zuläuft.
HALBZEIT_SPUREN = (0, 1, 2, 3)                         # Kick, Snare, Hats, Percussion – alles Tonale bleibt im Raster
# Zwei Stile verbieten die Halbtakt-Snare ausdrücklich (genres.py: Tekk, Psytrance – dort gehört die Snare auf Zwei und Vier
# bzw. auf die Off-Beats, und eine Snare auf der Drei klingt sofort nach einem anderen Genre). Dort bleibt die Snare im
# Raster stehen, während Kick, Hats und Percussion auf halbe Zeit gehen: der Teppich wird weit, die Snare treibt weiter.
# tests/genre_identitaet_test.py prüft, dass diese Liste zum Verbot in genres.py passt.
HALBZEIT_SNARE_BLEIBT = ("Tekk", "Psytrance")


def _halbzeit(p, platz, stil=None):
    """Die Trommeln auf Platz „platz“ auf halbe Zeit bringen: jeder Trommelschlag rückt auf die doppelte Position, was danach
    über das Muster hinausragt, fällt weg. Der erste Schlag jeder Spur bleibt, wo er ist.

    In den Stilen aus HALBZEIT_SNARE_BLEIBT bleibt die Snare, wo sie ist – ihre Lage ist dort die Handschrift des Genres."""
    if platz is None or not (0 <= int(platz) < len(p.get("muster") or [])):
        return
    mu = p["muster"][int(platz)]
    n_ = int(mu.get("len") or 0)
    if n_ <= 0:
        return
    spuren = tuple(t for t in HALBZEIT_SPUREN if not (t == 1 and (stil or p.get("stil")) in HALBZEIT_SNARE_BLEIBT))
    for t_ in spuren:
        alt = list(mu["spuren"][t_][:n_])
        neu = [None] * n_
        for i, s_ in enumerate(alt):
            if s_ and 2 * i < n_:
                neu[2 * i] = s_
        mu["spuren"][t_][:n_] = neu


def _loch(p):
    """Das Loch: aus dem Break (Platz 3) verschwinden auch die Hats und die Percussion. Die Kick trägt er ohnehin nie.

    Bleibt danach nichts übrig, gibt es kein Loch: ein leeres Muster in der Lied-Kette wäre keine Spannung, sondern ein Loch
    im Wortsinn – zwei Takte Stille mitten im Lied. Das kommt vor, wenn der Break dieses Wurfs nur aus Trommeln bestand."""
    mu = (p.get("muster") or [None] * 4)[3]
    if not mu:
        p["loch"] = 0
        return
    n_ = int(mu.get("len") or 0)
    if not any(any(mu["spuren"][t_][:n_]) for t_ in (4, 5, 6, 7)):
        p["loch"] = 0
        return
    vorher = [list(mu["spuren"][t_][:n_]) for t_ in (1, 2, 3)]
    for t_ in (1, 2, 3):
        mu["spuren"][t_][:n_] = [None] * n_
    # Bleibt dabei etwas übrig, das genauso klingt wie eine andere Variation (meist das Intro – auch das trägt keine Kick),
    # ist es kein Loch mehr, sondern eine Wiederholung. Dann lieber kein Loch: der gewöhnliche Break ist besser als ein
    # Breakdown, der klingt wie der Anfang.
    _wie = json.dumps(mu["spuren"], default=str)
    if any(json.dumps(p["muster"][m_]["spuren"], default=str) == _wie for m_ in range(len(p["muster"])) if m_ != 3):
        for t_, alt_ in zip((1, 2, 3), vorher):
            mu["spuren"][t_][:n_] = alt_
        p["loch"] = 0


def _teil_art(name):
    basis = name.rstrip("0123456789 ").strip()
    return TEIL_ART.get(basis) or TEIL_ART.get(name) or ("groove", 0.6)


def form_teile(stil, form):
    """[(Teil-Name, Rolle, Energie, [(Zeichen oder Platz, Takte) …])] einer Form"""
    spec = next((t for n, _, t, _ in formen_fuer(stil) if n == form), formen_fuer(stil)[0][2])
    erg = []
    for teil in spec.split("|"):
        name, _, bau = teil.strip().partition(":")
        rolle, en = _teil_art(name.strip())
        steine = []
        for b in bau.split():
            if b.startswith("#"):
                platz, _, t = b[1:].partition("/")
                steine.append((int(platz), int(t or 2)))
            else:
                steine.append((b[0], int(b[1:] or 2)))
        erg.append((name.strip(), rolle, en, steine))
    return erg


# Wie oft ein Aufbau zweistufig gebaut wird (ab 1.80) – je Stil-Familie. Techno und die Wellen bauen lange auf, Psy und Core
# leben vom kurzen Zug, Dub baut praktisch nie auf.
VORLAUF_NACKT = os.environ.get("TM_VORLAUF_NACKT", "1") != "0"
VORLAUF_KURZ = os.environ.get("TM_VORLAUF_KURZ", "1") != "0"   # ab 1.93: der Baustein vor dem Aufbau läuft einen Durchlauf
VORLAUF_WEG = os.environ.get("TM_VORLAUF_WEG", "1") != "0"   # ab 1.93: ein Vorlauf, der dichter ist als der Aufbau, entfällt ganz
AUFBAU_VIER_KETTE = os.environ.get("TM_AUFBAU_VIER", "1") != "0"


def vier_takte(stil):
    """Trägt dieser Stil den vier Takte langen Aufbau? (ab 1.93 – `modell.AUFBAU_VIER_AUS` nennt die Ausnahmen)"""
    return AUFBAU_VIER_KETTE and stil not in modell.AUFBAU_VIER_AUS   # ab 1.93: Das Aufbau-Muster ist vier Takte lang
# (Schalter für den Beleg: Mit TM_AUFBAU_VIER=0 – zusammen mit demselben Schalter in melodie.py – würfelt das Programm
#  wieder wie 1.92. So lässt sich zeigen, dass die 216 Würfe der Noten-Referenz Wert für Wert dieselben sind.)
LA = 64                    # vier Takte – so lang ist ein Aufbau-Muster (das Datenmodell lässt höchstens das zu)
# Ab 1.99 ganz aus: Seit 1.93 trugen nur noch Stile ohne den langen Aufbau (Dubstep) die zweite Stufe – 11 von 60 Dubstep-Würfen
# hatten dadurch zwei Aufbauten direkt hintereinander (an 14 Stellen). Dass es zwei verschiedene waren, ändert nichts: Man hört zweimal „jetzt
# kommt's“. Nutzer-Regel: entweder ein längerer oder ein kurzer Aufbau, nie zwei. (TM_AUFBAU_ZWEI=1 = wie 1.98, für den Beleg)
AUFBAU_ZWEI_AN = os.environ.get("TM_AUFBAU_ZWEI", "0") == "1"
AUFBAU_ZWEI = {"techno": 0.7, "welle": 0.65, "ruhig": 0.6, "tekk": 0.5, "psy": 0.45, "core": 0.4, "hiphop": 0.45, "dub": 0.0}

_ERSATZ = {"N": "H", "H": "N", "B": "N", "G": "V", "V": "G", "O": "N", "I": "N", "A": "Z", "Z": "A", "T": "N", "L": "N"}


def liedform(stil, stimmung="Klassisch", ab_position=0, projekt=None, saat=None, form=None, r=None, vermeiden=(), anteil=None, reg=None,
             halbzeit=None, loch=False, dichte=None, r_zwei=None):
    """Eine Liedform ausschreiben → {"form", "teile", "kette", "kette_n", "kette_teil"}.
      teile       [{"name", "rolle", "energie", "takte"}] – die Teile mit Rolle und Energie (für Regie und Anzeige)
      kette_teil  zu jedem Ketten-Eintrag der Index seines Teils
    ab_position > 0 (mit projekt): die Kette bis dorthin bleibt, wie sie ist (samt ihren Teilen); ab dort geht es mit einer neu
    gewürfelten Form weiter – an der Stelle, die im Lied ähnlich weit hinten liegt, nie mit derselben Variation wie davor, immer
    bis zum Outro. So lässt sich „Kette ab hier neu würfeln“ bauen (kette_ab_hier). anteil: wie weit das Lied schon ist (0 … 1),
    wenn die Kette im Projekt nicht das ganze Lied ist. Ohne r würfelt saat (oder der Zufall)."""
    r = r or random.Random(saat if saat is not None else random.randrange(10 ** 9))
    # Eigener Würfel für den zweistufigen Aufbau (ab 1.80): Er darf den Würfel der Form nicht weiterdrehen – sonst fiele in
    # jeder Form eine andere Variation, und das wäre eine zweite, ungewollte Änderung (tests/lied_test.py misst die
    # Energiekurve aller 594 Formen; tests/kurz_referenz.json hält den Wurf Note für Wert fest).
    r_zwei = r_zwei or random.Random(f"{stil}/{stimmung}/{saat}/aufbau-zwei")
    if stil not in STILE:
        stil = "Tekk"
    muster = (projekt or {}).get("muster") or []

    def tpp(m):
        try:
            return max(1, int(round(muster[m]["len"] / 16.0)))
        except (IndexError, KeyError, TypeError):
            return 2
    alt_kette = list((projekt or {}).get("kette") or [])
    ab = max(0, min(int(ab_position or 0), len(alt_kette))) if projekt else 0
    vorher_k, vorher_n, vorher_t, teile_ = [], [], [], []
    if ab > 0:
        alt_n = list((projekt.get("kette_n") or [])) + [1] * 64
        alt_kt, alt_tl = projekt.get("kette_teil"), projekt.get("teile")
        gueltig = isinstance(alt_kt, list) and isinstance(alt_tl, list) and len(alt_kt) == len(alt_kette) and all(
            isinstance(x, int) and 0 <= x < len(alt_tl) for x in alt_kt) and projekt.get("kette_teil_zu") in (None, alt_kette)
        neu_idx = {}
        for i in range(ab):
            m_ = alt_kette[i]
            if gueltig:
                alt_i = alt_kt[i]
                if alt_i not in neu_idx:
                    neu_idx[alt_i] = len(teile_)
                    teile_.append(dict(alt_tl[alt_i]) if isinstance(alt_tl[alt_i], dict) else {"name": "Teil", "rolle": "groove", "energie": 0.6})
                ti = neu_idx[alt_i]
            else:
                rolle_ = {"intro": "intro", "haupt": "groove", "voll": "drop", "gipfel": "drop", "break": "breakdown", "nackt": "groove",
                          "aufbau": "aufbau", "outro": "outro"}.get(modell.ROLLE.get(m_, "haupt"), "groove")
                if not teile_ or teile_[-1]["rolle"] != rolle_:
                    teile_.append({"name": {"intro": "Intro", "groove": "Groove", "drop": "Drop", "breakdown": "Breakdown", "aufbau": "Aufbau",
                                            "outro": "Outro"}[rolle_], "rolle": rolle_, "energie": {"intro": 0.25, "groove": 0.7, "drop": 1.0, "breakdown": 0.3,
                                                                                                    "aufbau": 0.55, "outro": 0.2}[rolle_]})
                ti = len(teile_) - 1
            vorher_k.append(m_)
            vorher_n.append(max(1, int(alt_n[i])))
            vorher_t.append(ti)
        for t_ in teile_:
            t_["takte"] = 0
        for m_, n_, ti in zip(vorher_k, vorher_n, vorher_t):
            teile_[ti]["takte"] = teile_[ti].get("takte", 0) + n_ * tpp(m_)
        if anteil is None:
            gesamt = sum(n_ * tpp(m_) for m_, n_ in zip(alt_kette, alt_n[:len(alt_kette)])) or 1
            anteil = sum(n_ * tpp(m_) for m_, n_ in zip(vorher_k, vorher_n)) / float(gesamt)
    if form not in [n for n, _, _, _ in formen_fuer(stil)]:
        form = form_waehlen(r, stil, stimmung, vermeiden, reg, halbzeit, loch)
    plan = form_teile(stil, form)
    start = 0
    if ab > 0:                                             # an der Stelle weiter, die ähnlich weit hinten liegt (das Outro bleibt immer)
        takte = [sum(t for _, t in steine) for _, _, _, steine in plan]
        summe, start = 0, len(plan) - 1
        for i, tk in enumerate(takte):
            if summe / float(sum(takte)) >= anteil - 1e-6:
                start = i
                break
            summe += tk
        if teile_ and plan[start][1] == teile_[-1].get("rolle") and start < len(plan) - 1 and plan[start][1] != "drop":
            start += 1
    haupt, voll = r.sample([1, 4, 5], 3), r.sample([2, 6, 7], 3)
    auf = [9, 12] if r.random() < 0.5 else [12, 9]
    dehn = STIMMUNG_TAKTE.get(stimmung, {})
    k, n, kt = list(vorher_k), list(vorher_n), list(vorher_t)
    zwei_kand = []                                         # vorgemerkte zweistufige Aufbauten (ab 1.80)
    lang_ch = float((reg or ch_mod.NEUTRAL).get("form_lang", 1.0))
    # Halbzeit und Loch (ab 1.68) kommen **von außen**: welcher Platz die Halbzeit trägt und ob der Break ein Loch ist,
    # entscheidet der Wurf (erzeugen), nicht die Form. Sonst hinge aus, wie die Muster gebaut sind, an der Liedform – und
    # genau das darf nicht sein: die dreizehn Muster sind das Material, die Form ordnet es nur an. Eine Form mit „T“ oder „L“
    # wird darum erst gar nicht gewürfelt, wenn dieser Wurf keine Halbzeit und kein Loch hat.
    nutzt_t = "T" in {z_ for _, _, _, st_ in plan[start:] for z_, _ in st_ if not isinstance(z_, int)}
    if nutzt_t and halbzeit is not None and halbzeit in haupt and len(haupt) > 1:
        haupt.remove(halbzeit)                             # spielt die Form eine Halbzeit, läuft ihr Platz nicht auch als Hauptteil mit
    soll_bis, ist_ges = 0, 0                               # gedachte und wirkliche Takte der schon gebauten Teile
    for name, rolle, en, steine in plan[start:]:
        ti = len(teile_)
        takte_teil = 0
        # Den Längen-Faktor dieses Teils würfeln: der erste, mit dem der Teil auf dem Raster der üblichen Längen landet, gilt.
        # Ein Teil mit Aufbau-Baustein wird nicht gedehnt – ein Aufbau ist immer genau ein Durchlauf.
        roh = sum(t for z_, t in steine if not isinstance(z_, int))
        hat_aufbau = any(z_ in ("A", "Z") for z_, _ in steine if not isinstance(z_, int))
        fak = 1.0
        if roh and not hat_aufbau:
            zug = (ist_ges / float(soll_bis)) if soll_bis > 0 else 1.0
            for f in _laenge_faktor(r, rolle, lang_ch, zug, bau_familie(stil)):
                summe = sum(max(2, 2 * int(round(t * f * dehn.get(rolle, 1.0) / 2.0))) for z_, t in steine if not isinstance(z_, int))
                summe += sum(t for z_, t in steine if isinstance(z_, int))
                if summe in TEIL_LAENGEN:
                    fak = f
                    break
        # ab 1.93: Der Aufbau trägt eine Melodie über vier Takte (melodie._vier_takte) und läuft darum zwei Durchläufe statt
        # einem. Damit der Teil nicht länger wird, bekommt sein Vorlauf die zwei Takte weniger, die der Aufbau mehr bekommt.
        # Der Vorlauf läuft **einen** Durchlauf: Steigt er erst selbst und fängt der Aufbau danach wieder dünn an, sägt die
        # Energiekurve in der Mitte des Teils (gemessen Hip-Hop „Zwei Gipfel“: 10,4 → 13,6 → 5,8 → 12,5). Mit kurzem Vorlauf
        # steigt der ganze Teil durch. Die Takte, die der Vorlauf verliert, hat der Aufbau selbst dazubekommen.
        # Gekürzt wird nur der Baustein **direkt vor** dem Aufbau: In „N6 A“ ist das der ganze Vorlauf, in „N8 H8 Z“ aber nur
        # das H – das N davor gehört zum Teil und trägt seine acht Takte weiter. Alles zu kürzen nähme einer Form wie
        # „Falscher Drop“ zwölf Takte und damit ihre Gestalt.
        vorlauf_kurz = {}
        vorlauf_gespart = 0                                # wie viele Takte der kurze Vorlauf in diesem Teil abgibt
        if vier_takte(stil) and VORLAUF_KURZ:
            for i_s, (z_, _) in enumerate(steine):
                if not isinstance(z_, int) and z_ in ("A", "Z") and i_s > 0:
                    z_vor = steine[i_s - 1][0]
                    # „N“ (die nackte Variation) wird nie gekürzt: Sie ist kein Groove, der vor dem Aufbau noch steigt,
                    # sondern der Atemzug davor – die Stelle, an der wenig los ist. Gemessen an Dubstep Saat 27: Gekürzt
                    # schrumpfte sie von 18 auf 4 von 88 Takten, und im fertigen Ton stieg das Präsenz-Band über den
                    # Korridor seines Genres (tests/abgleich_test.py). Nach Dichte lässt sich das nicht entscheiden – in
                    # Dubstep ist der Aufbau selbst fast leer, die nackte Variation also „dichter“.
                    _aus = ("A", "Z", "I", "O", "B", "L") if VORLAUF_NACKT else ("A", "Z", "N", "I", "O", "B", "L")
                    if isinstance(z_vor, int) or z_vor not in _aus:
                        vorlauf_kurz[i_s - 1] = (auf[0] if z_ == "A" else auf[1], VORLAUF_NACKT and z_vor == "N")
        for i_stein, (zeichen, takte) in enumerate(steine):
            takte_roh = takte                              # (der Wert aus der Form – `takte` wird unten gedehnt)
            if isinstance(zeichen, int):
                m = zeichen
            elif zeichen == "H":
                m, haupt = haupt[0], haupt[1:] + haupt[:1]
            elif zeichen == "V":
                m, voll = voll[0], voll[1:] + voll[:1]
            elif zeichen == "T":                           # Halbzeit (ab 1.68): der Platz, den dieser Wurf dafür trägt
                m = halbzeit if halbzeit is not None else 10
            elif zeichen == "L":                           # Loch (ab 1.68): der Break, aus dem auch die Hats verschwunden sind
                m = 3
            else:
                m = {"I": 0, "B": 3, "N": 10, "A": auf[0], "Z": auf[1], "G": 8, "O": 11}[zeichen]
            if k and k[-1] == m:                           # nie dieselbe Variation zweimal hintereinander
                ers = _ERSATZ.get(zeichen) if not isinstance(zeichen, int) else None
                if ers == "H":
                    m2, haupt = haupt[0], haupt[1:] + haupt[:1]
                elif ers == "V":
                    m2, voll = voll[0], voll[1:] + voll[:1]
                elif ers:
                    m2 = {"N": 10, "A": auf[0], "Z": auf[1]}.get(ers, 10)
                else:
                    m2 = 10 if m != 10 else 1
                m = m2 if m2 != k[-1] else (1 if k[-1] != 1 else 4)
            aufbau = m in (9, 12)
            if not aufbau and not isinstance(zeichen, int):
                takte = max(2, 2 * int(round(takte * fak * dehn.get(rolle, 1.0) / 2.0)))
                if i_stein in vorlauf_kurz:
                    # Die nackte Variation („N") behält zwei Durchläufe und entfällt nie: Sie ist der Atemzug vor dem
                    # Aufbau. Gemessen an Dubstep Saat 27: Auf einen Durchlauf gekürzt schrumpfte sie von 18 auf 4 von 88
                    # Takten, dem Track fehlte die Stelle, an der wenig los ist, und der Anteil des Präsenz-Bands stieg
                    # über den Korridor des Genres (tests/abgleich_test.py). Alles andere läuft einen Durchlauf.
                    _platz, _nackt = vorlauf_kurz[i_stein]
                    _durch = 2 if _nackt else 1
                    vorlauf_gespart += max(0, takte - _durch * tpp(m))
                    takte = min(takte, _durch * tpp(m))
                    # … und ganz weg, wenn er dichter wäre als der Aufbau selbst: Dann fiele der Teil in seiner Mitte ab,
                    # statt zu steigen (gemessen in Glitch-Hop „Einbruch“: 14,2 → 17,4 → 7,9 → 14,3). Ein Aufbau, vor dem
                    # ein vollerer Groove steht, braucht diesen Groove nicht – er gehört in den Teil davor.
                    # … aber nie so weit, dass die Kette unter acht Abschnitte fällt (tests/kern_test.py verlangt 8 bis 16;
                    # kurze Formen wie Hardtekks „Dauerfeuer“ haben keinen Baustein übrig). Dann bleibt der Vorlauf stehen
                    # und läuft eben einen Durchlauf.
                    if (VORLAUF_WEG and not _nackt and dichte is not None and dichte(m) > dichte(_platz)
                            and len(k) + sum(1 for j in range(i_stein + 1, len(steine))) > 8):
                        vorlauf_gespart += tpp(m)          # auch der eine Durchlauf, der jetzt ganz entfällt
                        continue
            durch = 1 if aufbau else max(1, min(16, int(round(takte / float(tpp(m))))))
            k.append(m)
            n.append(durch)
            kt.append(ti)
            takte_teil += durch * tpp(m)
            # Zweistufiger Aufbau (ab 1.80): Hinter den Aufbau kommt die **andere** Aufbau-Variation – erst die eine Stufe, dann
            # die nächste. Gemessen waren Aufbau-Teile im Schnitt 8 bis 9 Takte lang, davon aber nur **2 Takte** wirklich Aufbau
            # (alle 379 Aufbau-Bausteine aller Liedformen stehen auf zwei Takten); die übrigen sechs trug eine nackte Variation.
            # Zwei Takte sind für das, was man vor einem Drop erwartet, zu kurz. Wiederholt wird dabei nichts: Platz 9 und 12
            # tragen verschiedene Muster, die zweite Stufe steht höher und dichter (melodie._steigend / _steigend2), und jeder
            # Platz läuft weiter genau einen Durchlauf (tests/kern_test.py: „kein Aufbau wird wiederholt“).
            if aufbau and not isinstance(zeichen, int) and zeichen in ("A", "Z") and (zeichen, takte_roh) == steine[-1]:
                # Zweistufiger Aufbau (ab 1.80): Hinter den Aufbau kommt die **andere** Aufbau-Variation – erst die dünnere
                # Stufe, dann die dichtere. Gemessen waren Aufbau-Teile im Schnitt 8 bis 9 Takte lang, davon aber nur 1,9
                # Takte wirklich Aufbau (alle 379 Aufbau-Bausteine aller Liedformen stehen auf zwei Takten); die übrigen trug
                # eine nackte Variation davor. Zwei Takte sind für das, was man vor einem Drop erwartet, zu kurz.
                # Hier wird nur **vorgemerkt**; eingefügt wird nach der ganzen Form, solange die Kette unter sechzehn
                # Einträgen bleibt (tests/kern_test.py: „8–16 Abschnitte“).
                # Zwei Bedingungen, beide aus der Energiekurve (tests/lied_test.py, Takt für Takt über alle 594 Formen): Der
                # Aufbau muss der letzte Baustein seines Teils sein – sonst stünde die zweite Stufe mitten im Teil –, und sie
                # muss mindestens so dicht sein wie das, was im selben Teil davor lief.
                andere = 12 if m == 9 else 9
                schon = any(z_ in ("A", "Z") for z_, _ in steine if z_ != zeichen and not isinstance(z_, int))
                # Ab 1.93 hinfällig: Der zweistufige Aufbau aus 1.80 war der Behelf dafür, dass ein Aufbau nur zwei Takte
                # lang war. Jetzt ist er vier Takte lang und steigt über seine ganze Länge durch. Zwei davon hintereinander
                # ergäben acht Takte mit einem Einbruch in der Mitte – gemessen in Ambient-Techno „Falscher Drop“:
                # 6,2 → 7,8 → 20,4 → 23,8 → 11,9 → 13,7 → 15,3 → 16,7. Genau das, was der Nutzer gemeldet hat.
                if (AUFBAU_ZWEI_AN and not vier_takte(stil) and not schon and andere != m
                        and r_zwei.random() < AUFBAU_ZWEI.get(bau_familie(stil), 0.0)):
                    # Die dünnere Stufe steht vorn (gemessen an den Mustern, wie sie jetzt dastehen – Melodie und Bass-Bogen
                    # kommen erst danach). Stünde die dichtere vorn, fiele der Aufbau in seiner Mitte ab.
                    erst, dann = (m, andere)
                    if dichte is not None and dichte(andere) < dichte(m) and (len(k) < 2 or k[-2] != andere):
                        erst, dann = andere, m
                    vorher_d = max([dichte(m_) for m_, t_i in zip(k[:-1], kt[:-1]) if t_i == ti] or [0.0]) if dichte else 0.0
                    if dichte is None or dichte(dann) >= vorher_d:
                        zwei_kand.append((len(k) - 1, erst, dann, ti))
        # ab 1.79: Der Track-Charakter spreizt oder staucht die Energie der Teile um ihre Mitte. Bis 1.78 hatte **jeder** Wurf
        # dieselbe Dynamik-Spanne (werkzeug/vielfalt.py, Merkmal „dynamik“: 0,80 in fast jedem Wurf), weil die Energien allein
        # aus der Liedform kamen. Ein erzählender Wurf atmet jetzt weiter als ein hypnotischer – dieselbe Zahl steuert, wie weit
        # die Regie im Betrieb ausschlägt (charakter „entw“, regie._versatz).
        en_ = round(max(0.05, min(1.0, 0.6 + (en - 0.6) * float((reg or ch_mod.NEUTRAL).get("entw", 1.0)))), 3)
        # Ab 1.97: Heißt ein Teil schon so, bekommt er eine Nummer. In den Formen stehen Platzhalter für die Namen des Stils
        # („{D}“ = Drop, „{G}“ = Gipfel). Nennt ein Stil beide gleich – Ambient-Techno sagt zu beiden „Höhepunkt“ –, standen
        # zwei Teile mit demselben Namen in der Liste (10 von 216 Würfen). Die Form nummeriert nur, was sie selbst doppelt
        # schreibt („Schwebe 2“), vom Namen des Stils weiß sie nichts.
        if any(t_["name"] == name for t_ in teile_):
            n_ = 2
            while any(t_["name"] == f"{name} {n_}" for t_ in teile_):
                n_ += 1
            name = f"{name} {n_}"
        teile_.append({"name": name, "rolle": rolle, "energie": en_, "takte": takte_teil})
        # Die Takte, die der kurze Vorlauf abgibt, zählen hier **mit**: Sonst läge der Teil hinter seinem Soll, und die
        # Nachführung (`zug`) dehnte die folgenden Teile, um es aufzuholen – gemessen wanderte die Zeit damit vom nackten
        # Vorlauf in den Gipfel (Dubstep Saat 27: Gipfel 8 → 12 Durchläufe), und im fertigen Ton stieg das Präsenz-Band über
        # den Korridor des Genres (tests/abgleich_test.py). Gemeint war: Der Teil wird kürzer, nicht ein anderer länger.
        ist_ges += takte_teil + vorlauf_gespart
        soll_bis += sum(t for _, t in steine)
    for i_, erst_, dann_, ti_ in reversed(zwei_kand):       # von hinten, damit die vorgemerkten Stellen gültig bleiben
        if len(k) >= 16:
            break
        if k[i_] != erst_ and k[i_] != dann_:              # (die Stelle wurde durch die „nie zweimal dieselbe“-Regel ersetzt)
            continue
        if i_ + 1 < len(k) and k[i_ + 1] == dann_:
            continue
        k[i_] = erst_
        k.insert(i_ + 1, dann_)
        n.insert(i_ + 1, 1)
        kt.insert(i_ + 1, ti_)
        if 0 <= ti_ < len(teile_):
            teile_[ti_]["takte"] = int(teile_[ti_].get("takte", 0)) + tpp(dann_)
    if DURCHLAUF_BOGEN and form in FORM_BOGEN and stil in FORM_BOGEN_STILE and dichte is not None:
        k, n, kt = _bogen_sortieren(k, n, kt, teile_, dichte)
    return {"form": form, "teile": teile_, "kette": k, "kette_n": n, "kette_teil": kt}


FORM_BOGEN = ("Durchlauf",)      # Formen ohne Drop: ihre Mitte gehört nach Dichte sortiert (ab 1.85)
# Nur die ruhigen Stile, denn nur dort stammt „Durchlauf“ aus _mehr(ruhig=True) und meint einen einzigen Bogen. Dub hat eine
# eigene Form desselben Namens, und die baut aus Mischpult-Zuständen: Riddim → Version → Vokal → Drum & Bass → Riddim → Vokal.
# Deren Reihenfolge **ist** die Aussage – nach Dichte sortiert wäre sie zerstört (gemessen: zwei der 216 Referenz-Würfe).
FORM_BOGEN_STILE = ("Ambient-Techno", "Dub-Techno", "Downtempo")


def _bogen_sortieren(k, n, kt, teile_, dichte):
    """Die Mitte einer Form **ohne Drop** nach Dichte in einen einzigen Bogen bringen: dünn → voll → wieder dünner.

    In den ruhigen Stilen gibt es die Form „Durchlauf“, die mit Absicht keinen Drop und keinen Breakdown hat – sie soll sich
    „nur langsam füllen und wieder leer laufen“. Gebaut war sie aber aus Bausteinen in fester Reihenfolge, und welche Variation
    hinter H, N oder V steckt, würfelt jeder Wurf anders aus. Gemessen sägte die Energie darum, statt zu steigen (Ambient-Techno
    Saat 7: 1,5 → 7,7 → 8,7 → **3,7** → 10,5 → **5,5** → 9,6 → 1,2 – sechs Sprünge ohne Richtung). Die Buchstaben allein in eine
    andere Reihenfolge zu setzen half nur in der Hälfte der Fälle, weil nicht jede H-Variation dünner ist als jede V-Variation.

    Darum wird hier mit der wirklichen Dichte sortiert (Anschläge je Takt, über alle Spuren): Intro und Outro bleiben, wo sie
    sind; die Einträge dazwischen steigen bis zum dichtesten und nehmen danach wieder ab. Die Teil-Zuordnung wandert mit, damit
    die Regie weiter weiß, welcher Eintrag zu welchem Teil gehört."""
    innen = [i for i, t_i in enumerate(kt)
             if 0 <= t_i < len(teile_) and str(teile_[t_i].get("rolle")) not in ("intro", "outro")]
    if len(innen) < 4 or innen != list(range(innen[0], innen[-1] + 1)):
        return k, n, kt
    stuecke = sorted(((dichte(k[i]), k[i], n[i], kt[i]) for i in innen), key=lambda x: x[0])
    # Der dichteste Augenblick liegt hinten, aber nicht ganz am Schluss: aufsteigend, dann die letzten Einträge absteigend.
    ab = max(1, len(stuecke) // 3)
    geordnet = stuecke[:len(stuecke) - ab] + list(reversed(stuecke[len(stuecke) - ab:]))
    for platz, (_, m_, n_, t_) in zip(innen, geordnet):
        k[platz], n[platz], kt[platz] = m_, n_, t_
    return k, n, kt


def kette_ab_hier(p, vorn, m, saat=0):
    """Lied-Kette ab Variation m neu würfeln (Einstellung „Kette ab hier neu“): die ersten `vorn` Einträge bleiben (samt ihren
    Liedteilen), dann kommt m, dahinter ein neuer Rest aus den Liedformen des Stils und der Stimmung (liedform, ab 1.15) – an der
    Stelle der Form, die im Lied ähnlich weit hinten liegt, immer bis zum Outro. Leere Variationen fallen heraus, nichts steht
    zweimal hintereinander. Schreibt auch p["kette_teil"] und p["teile"] neu. → (kette, kette_n)"""
    stil = p.get("stil") if p.get("stil") in STILE else "Tekk"
    alt = list(p.get("kette") or [])
    alt_n = ([int(x) for x in (p.get("kette_n") or [])] + [1] * len(alt))[:len(alt)]
    vorn = max(0, min(int(vorn), len(alt)))
    tpp = [max(1, int(round(mu["len"] / 16.0))) for mu in p["muster"]]
    gesamt = sum(n_ * tpp[x] for x, n_ in zip(alt, alt_n)) or 1
    anteil = sum(n_ * tpp[x] for x, n_ in zip(alt[:vorn], alt_n[:vorn])) / float(gesamt)
    k0, n0 = alt[:vorn], alt_n[:vorn]
    kt_alt, tl_alt = p.get("kette_teil"), p.get("teile")
    gueltig = (isinstance(kt_alt, list) and isinstance(tl_alt, list) and len(kt_alt) == len(alt) and p.get("kette_teil_zu") in (None, alt)
               and all(isinstance(x, int) and 0 <= x < len(tl_alt) for x in kt_alt))
    kt0, tl0 = (list(kt_alt[:vorn]), [dict(t_) for t_ in tl_alt]) if gueltig else (None, None)
    if not k0 or k0[-1] != m:                           # m beginnt einen eigenen Teil (nach seiner Rolle)
        k0, n0 = k0 + [m], n0 + [ketten_durchlaeufe(m, alt, alt_n)]
        if kt0 is not None:
            rolle = {"intro": "intro", "haupt": "groove", "voll": "drop", "gipfel": "drop", "break": "breakdown", "nackt": "groove",
                     "aufbau": "aufbau", "outro": "outro"}.get(ROLLE.get(m, "haupt"), "groove")
            name = ((p.get("titel") or []) + [""] * 16)[m] or {"intro": "Intro", "groove": "Groove", "drop": "Drop", "breakdown": "Breakdown",
                                                               "aufbau": "Aufbau", "outro": "Outro"}[rolle]
            tl0 = tl0[:max(kt0) + 1 if kt0 else 0] + [{"name": name, "rolle": rolle, "energie": _teil_art(name)[1]}]
            kt0 = kt0 + [len(tl0) - 1]
    vor_p = dict(p, kette=k0, kette_n=n0, kette_teil=kt0, teile=tl0, kette_teil_zu=list(k0))
    # „Kette ab hier neu“ darf Halbzeit und Loch benutzen (ab 1.68), ohne ein Muster anzufassen: beide stehen schon im
    # Projekt, der Umbau ist beim Würfeln passiert. Die Form wird nur so gewählt, dass sie zu dem passt, was da ist.
    lf = liedform(stil, p.get("art") or "Klassisch", ab_position=len(k0), projekt=vor_p, saat=saat, anteil=anteil, reg=ch_mod.fuer(p),
                  vermeiden=[p.get("form")] if p.get("form") else (),
                  halbzeit=p.get("halbzeit"), loch=bool(p.get("loch")))
    k, n, kt, tl = lf["kette"], lf["kette_n"], lf["kette_teil"], lf["teile"]
    neu = []
    for x, y, t_ in zip(k, n, kt):                      # (leere Variationen heraus, nichts doppelt hintereinander)
        if not (0 <= x < len(p["muster"])) or (muster_leer(p["muster"][x]) and x != m):
            continue
        if neu and neu[-1][0] == x:
            neu[-1][1] = min(16, neu[-1][1] + y)
            continue
        neu.append([x, y, t_])
    neu = neu[:32]
    p["kette_teil"] = [t_ for _, _, t_ in neu]
    p["teile"] = tl
    p["kette_teil_zu"] = [x for x, _, _ in neu]
    return [x for x, _, _ in neu], [max(1, min(16, int(y))) for _, y, _ in neu]


def festhalten(neu, alt, spuren):
    """Würfel festhalten: diese Spuren behalten Klang und Schritte des alten Tracks – der Rest ist neu."""
    for t in spuren:
        if not 0 <= t < NT:
            continue
        neu["spuren"][t] = json.loads(json.dumps(alt["spuren"][t]))
        for m in range(min(len(neu["muster"]), len(alt["muster"]))):
            a, n = alt["muster"][m], neu["muster"][m]
            n["spuren"][t] = json.loads(json.dumps(a["spuren"][t]))
            n["tlen"][t] = a["tlen"][t]
            for key, werte in (a.get("auto") or {}).items():       # aufgezeichnete Regler dieser Spur gehören dazu
                if key.startswith(f"p:{t}:"):
                    n.setdefault("auto", {})[key] = dict(werte)
    neu["fest"] = sorted(set(int(t) for t in spuren if 0 <= t < NT))
    synth_bann(neu)                                    # (ab 1.46) auch eine festgehaltene Synth-Spur klingt nicht als verbannte Sorte weiter
    return neu


# ---------------------------------------------------------------------------------------------
# Klang-Feinschliff: was einen fertig gemischten Track ausmacht (gemessen an allen Stilen, siehe ANLEITUNG „Fertiger Klang“)
#   Kick-Sub  – ein kurzer Sinus auf dem Grundton unter der Kick: wo die Kick unten dünn ist (Psy, Psycore, Darkwave …)
#   Kleber    – Bus-Kompressor auf der Summe: am stärksten bei den Ruhigen (sie lagen 5 dB leiser, mit 15 dB Spitzen über dem Mittel)
#   Tiefen    – Hochpass unter Melodie, Fläche und Effekten: knapp unter ihrem tiefsten Ton, höchstens 180 Hz
#   Bass      – mehr Sub (Synth) bzw. eine Sub-Schicht (Sample-Bass), etwas mehr Zerre mit Glättung, Platz für die Kick
# ---------------------------------------------------------------------------------------------
KICK_SUB = {"Tekk": 0.35, "Hardtekk": 0.35, "Techno": 0.1, "Acid": 0.1, "Psy-Bounce": 0.35, "Ambient-Techno": 0.25, "Psytrance": 0.5,
            "Dark Psy": 0.4, "Hi-Tech": 0.4, "Psycore": 0.45, "Downtempo": 0.45, "Dub": 0.2, "Dub-Techno": 0.0, "Synthwave": 0.0, "Darkwave": 0.4,
            "Hip-Hop": 0.2}
BASS_MEHR = {"tekk": (0.1, 0.05), "techno": (0.0, 0.05), "psy": (0.15, 0.05), "core": (0.15, 0.05), "ruhig": (0.4, 0.0), "welle": (0.1, 0.05), "hiphop": (0.3, 0.0),
             "dub": (0.15, 0.0)}


# ---------------------------------------------------------------------------------------------------------
# Arrangeur: dass die Variationen zueinander passen und nicht alles auf einmal spielt
#   1. Ein Stück, ein Motiv: Melodie (Spur 6), Akkorde/Stabs (7) und Percussion (4) kommen in allen Variationen aus derselben
#      Figur – als Antwort, Abwandlung, gedehnt, verdichtet oder eine Lage höher – statt aus neu gewürfelten, fremden Linien.
#   2. Energie je Platz (Intro 1 … Gipfel 4): wie dicht die Melodie sein darf und wie viele Spuren gleichzeitig „beschäftigt“
#      sein dürfen – je Stil-Familie verschieden. Zu viel wird ausgedünnt (die schwachen Töne zuerst), nicht gelöscht.
#   3. Effekte (Spur 8) nur als Einschlag auf der Eins, und nur dort, wo ein Teil beginnt – nicht alle zwei Takte ein Becken.
# Kick, Snare, Hat und Bass bleiben, wie sie sind (die tragen schon).
# ---------------------------------------------------------------------------------------------------------
ENERGIE = {0: 1, 1: 2, 2: 3, 3: 1, 4: 2, 5: 2, 6: 3, 7: 3, 8: 4, 9: 2, 10: 2, 11: 1, 12: 3}
# je Familie: Melodie-Töne je Takt höchstens (Energie 1 … 4) · „beschäftigte“ Spuren (≥ 4 Anschläge je Takt) höchstens ·
# Percussion-Schläge je Takt höchstens
ARR = {
    "tekk":   dict(lead=(4, 8, 12, 16), voll=(1, 2, 2, 3), perc=(2, 3, 4, 5)),
    "techno": dict(lead=(4, 6, 10, 14), voll=(1, 2, 2, 3), perc=(2, 3, 4, 5)),
    "psy":    dict(lead=(16, 16, 16, 16), voll=(2, 2, 3, 3), perc=(3, 4, 5, 6)),
    "core":   dict(lead=(6, 8, 8, 16), voll=(2, 2, 3, 3), perc=(2, 3, 4, 5)),    # Psycore: nur der Gipfel darf rasen
    "ruhig":  dict(lead=(3, 5, 7, 9), voll=(1, 2, 2, 3), perc=(2, 3, 3, 4)),
    "dub":    dict(lead=(3, 4, 6, 7), voll=(2, 2, 3, 3), perc=(16, 16, 16, 16)),     # Dub: Bubble und Skank sind der Puls – nie ausdünnen
    "welle":  dict(lead=(8, 12, 16, 16), voll=(1, 2, 2, 3), perc=(2, 2, 3, 4)),
    "hiphop": dict(lead=(4, 6, 8, 10), voll=(1, 2, 2, 3), perc=(2, 3, 3, 4)),
}
# Effekt-Einschlag auf der Eins: wie sicher er je Platz kommt (0 = gar nicht) – Familien, deren Effekt-Spur Teil des Grooves ist
# (Psy, Psycore: Effekt-Schläge im Takt; Glitch-Hop: Stotter), behalten ihre Spur
FX_JE_PLATZ = {0: 60, 1: 45, 2: 70, 3: 100, 4: 0, 5: 0, 6: 35, 7: 35, 8: 100, 9: 100, 10: 0, 11: 50, 12: 100}


def _ansch(t):
    return {k: v for k, v in t.items() if v}


def _aehnlich(a, b):
    """Wie sehr zwei Figuren einander gleichen: Anteil gemeinsamer Anschläge (0 … 1)"""
    a, b = set(a), set(b)
    return len(a & b) / max(1, len(a | b))


def _je_takt(t, L_=L):
    return max(sum(1 for k in t if k // 16 == tk) for tk in range((L_ + 15) // 16)) if t else 0


def _akkordtoene(sk):
    n = len(SKALEN[sk])
    return sorted({0, _grad(sk, 2 % n), _grad(sk, 4 % n), 12})


def mot_antwort(ref, r, sk):
    """Frage und Antwort: der erste Takt bleibt, im zweiten enden die letzten zwei, drei Töne anders (auf Akkordtönen)"""
    neu = {k: list(v) for k, v in ref.items()}
    zweite = sorted(k for k in neu if k >= 16)
    toene = _akkordtoene(sk)
    for k in zweite[-r.choice([2, 2, 3]):]:
        alt, lage = neu[k][1] % 12, (neu[k][1] // 12) * 12
        neu[k][1] = lage + r.choice([t % 12 for t in toene if t % 12 != alt] or [0])
    return neu


def mot_abwandlung(ref, r, sk):
    """Kleine Abwandlung: ein Durchgangston dazu oder ein schwacher Ton weniger – die Figur bleibt erkennbar"""
    neu = {k: list(v) for k, v in ref.items()}
    ks = sorted(neu)
    if len(ks) >= 3 and r.random() < 0.6:
        luecken = [(a, b) for a, b in zip(ks, ks[1:]) if b - a >= 3]
        if luecken:
            a, b = r.choice(luecken)
            neu[(a + b) // 2] = [max(40, neu[a][0] - 18), neu[a][1], 1, 100, 1, 0, 0]
            return neu
    schwach = [k for k in ks[1:] if k % 4] or ks[1:]
    if schwach:
        neu.pop(min(schwach, key=lambda k: neu[k][0]), None)
    return neu


def mot_gedehnt(ref):
    """Für den Break: nur die Töne auf den Schlägen, jeder klingt bis zum nächsten"""
    ks = [k for k in sorted(ref) if k % 4 == 0] or sorted(ref)[:2]
    return {k: [ref[k][0], ref[k][1], max(1, min(8, (ks[i + 1] if i + 1 < len(ks) else L) - k)), *ref[k][3:]] for i, k in enumerate(ks)}


def mot_hoch(ref, fam):
    """Für den Gipfel: eine Lage höher (ruhige Stile und Hip-Hop: dieselbe Lage, dafür zwei Töne gewirbelt)"""
    if fam in ("ruhig", "hiphop", "dub"):
        neu = {k: list(v) for k, v in ref.items()}
        for k in [k for k in sorted(neu) if k % 4 == 2][:2]:
            neu[k][4] = 2
        return neu
    return {k: [v[0], v[1] + 12, *v[2:]] for k, v in ref.items()}


def mot_auftakt(ref):
    """Für den Aufbau: der erste Takt zweimal – am Ende ein Atemzug Luft vor dem Einschlag"""
    t1 = {k: list(v) for k, v in ref.items() if k < 16}
    return {**t1, **{k + 16: list(v) for k, v in t1.items() if k + 16 < L - 2}}


def ausduennen(t, hoechstens, L_=L):
    """Zu viele Anschläge je Takt: zuerst die leisen, die nicht auf einer Achtel liegen – die Eins jedes Takts bleibt"""
    t = dict(t)
    for tk in range((L_ + 15) // 16):
        im = sorted(k for k in t if k // 16 == tk)
        while len(im) > hoechstens:
            kand = [k for k in im if k % 16] or im
            weg = min(kand, key=lambda k: (k % 2 == 0, k % 4 == 0, t[k][0]))
            t.pop(weg)
            im.remove(weg)
    return t


def _arrangieren(p, stil, r):
    fam = bau_familie(stil)
    arr = ARR.get(fam, ARR["tekk"])
    mal = ch_mod.fuer(p)["spuren"]                           # Track-Charakter: sparsam dünnt aus, dicht lässt mehr stehen
    if abs(mal - 1.0) > 0.01:
        arr = {k: tuple(max(2, int(round(x * mal))) for x in v) if k != "voll" else
               tuple(max(1, min(3, int(round(x * (1.0 + 0.5 * (mal - 1.0)))))) for x in v) for k, v in arr.items()}
    sk = p["skala"]
    mus = p["muster"]
    d = STILE.get(stil, {})

    def spur(nr, t):
        return _ansch({k: v for k, v in enumerate(mus[nr]["spuren"][t][:mus[nr]["len"]])})

    def setzen(nr, t, neu):
        mu = mus[nr]
        mu["spuren"][t] = [None] * len(mu["spuren"][t])
        for k, v in neu.items():
            if 0 <= k < mu["len"]:
                mu["spuren"][t][k] = list(v)
    # 1. ein Motiv für die Melodie
    ref5 = spur(2, 5)
    if len(ref5) >= 3:
        plan5 = {6: "antwort", 7: "abwandlung", 8: "hoch", 9: "auftakt", 12: "auftakt", 3: "gedehnt"}
        if d.get("psy") == 4:                                       # Psycore: Break und Gipfel sind absichtlich eigene Melodien
            plan5.pop(3)
            plan5.pop(8)
        for nr, art in plan5.items():
            jetzt = spur(nr, 5)
            if not jetzt or _aehnlich(jetzt, ref5) >= 0.35:
                continue                                            # fehlt hier mit Absicht oder ist schon verwandt
            neu = {"antwort": lambda: mot_antwort(ref5, r, sk), "abwandlung": lambda: mot_abwandlung(ref5, r, sk),
                   "hoch": lambda: mot_hoch(ref5, fam), "auftakt": lambda: mot_auftakt(ref5), "gedehnt": lambda: mot_gedehnt(ref5)}[art]()
            if nr == 12:
                neu = {k: [v[0], v[1] + (12 if fam not in ("ruhig", "hiphop", "dub") else 0), *v[2:]] for k, v in neu.items()}
            setzen(nr, 5, neu)
    # Akkorde/Stabs: die neu gewürfelten Figuren durch Abwandlungen der Haupt-Figur ersetzen
    ref6 = spur(2, 6)
    if len(ref6) >= 2 and fam != "welle":
        for nr in (4, 7, 8, 12):
            jetzt = spur(nr, 6)
            if not jetzt or _aehnlich(jetzt, ref6) >= 0.35:
                continue
            setzen(nr, 6, stab_luft(ref6) if nr == 4 else (stab_antwort(r, ref6) if nr == 7 else ref6))
    # Percussion: dieselbe Figur, leicht abgewandelt (statt einer fremden neuen)
    ref3 = spur(1, 3) or spur(2, 3)
    if len(ref3) >= 2 and fam not in ("welle",):
        for nr in (4, 7, 8, 12):
            jetzt = spur(nr, 3)
            if not jetzt or _aehnlich(jetzt, ref3) >= 0.35:
                continue
            setzen(nr, 3, mot_abwandlung(ref3, r, sk))
    # 2. Dichte je Energie
    for nr in range(min(13, len(mus))):
        e = ENERGIE.get(nr, 2) - 1
        L_ = mus[nr]["len"]
        t5 = spur(nr, 5)
        if _je_takt(t5, L_) > arr["lead"][e]:
            setzen(nr, 5, ausduennen(t5, arr["lead"][e], L_))
        t3 = spur(nr, 3)
        if fam != "welle" and _je_takt(t3, L_) > arr["perc"][e]:
            setzen(nr, 3, ausduennen(t3, arr["perc"][e], L_))
        # nicht alles gleichzeitig beschäftigt: erst die Percussion, dann die Stabs ausdünnen
        besch = [t_ for t_ in (5, 6, 3) if _je_takt(spur(nr, t_), L_) >= 4]
        while len(besch) > arr["voll"][e]:
            t_ = 3 if 3 in besch else (6 if 6 in besch else 5)
            setzen(nr, t_, ausduennen(spur(nr, t_), 2 if t_ != 5 else 3, L_))
            besch.remove(t_)
    # 3. Effekte nur als Einschlag auf der Eins, wo ein Teil beginnt
    if fam not in ("psy", "core") and p.get("hiphop_art") != "Glitch-Hop" and p["spuren"][7]["name"] != "Ruf":
        for nr in range(min(13, len(mus))):
            t7 = spur(nr, 7)
            if not t7:
                continue
            w = FX_JE_PLATZ.get(nr, 50)
            if w <= 0 or 0 not in t7:
                setzen(nr, 7, {} if w <= 0 else {0: [t7[min(t7)][0], 0, 1, w, 1, 0, 0]})
            else:
                v = list(t7[0])
                v[3] = min(v[3], w)
                setzen(nr, 7, {0: v})


# ---- Tempo-Ziel: derselbe Stil, für ein anderes Tempo neu gerechnet ----
# Etwa alle 12 BPM Abstand zum eigenen Tempo des Stils eine Stufe. Schneller = luftiger: weniger Sechzehntel in Hats, Bass und
# Melodie, keine Wirbel, kein Swing, Akkorde wechseln seltener, Kick-Schwanz kürzer, weniger Hall. Die Melodie behält dabei ihr
# Achtel-Gerüst (das, was man mitsummt) und ihre Töne klingen länger, damit sie trotz weniger Anschlägen eine Linie bleibt.
# Langsamer = mehr Bewegung: leise Zwischen-Hats, etwas Swing, längere Töne, Akkorde wechseln öfter.
TEMPO_SCHRITT = 12


def tempo_stufe(bpm, natur):
    return int(round((float(bpm) - float(natur)) / TEMPO_SCHRITT))


def _legato(t, L_, bis=4):
    """Töne bis kurz vor den nächsten Anschlag klingen lassen (höchstens „bis“ Schritte)"""
    ks = sorted(t)
    for i, k in enumerate(ks):
        luecke = (ks[i + 1] if i + 1 < len(ks) else L_) - k
        t[k][2] = max(t[k][2], min(bis, luecke))
    return t


SWING_STREU = 0.35       # ab 1.86: Spielraum des Swings je Wurf, als Anteil des Stil-Werts (Schalter: 0.0 = wie bis 1.85)
# Untergrenzen aus genres.py, damit die Handschrift des Genres erhalten bleibt: Downtempo verlangt Swing ≥ 0,08, Hip-Hop im
# Boom Bap ≥ 0,12. Alle anderen swingenden Stile dürfen bis 0,02 herunter.
# (Hip-Hop 0,14, nicht 0,12: tests/kern_test.py prüft für Boom Bap und Lo-Fi strenger als genres.py, nämlich Swing ≥ 0,13.)
SWING_MINDEST = {"Downtempo": 0.08, "Hip-Hop": 0.14}
SWING_HOECHST = 0.22     # Grenze des Kerns
SWING_KLEIN = 0.04       # darunter wird nur nach unten gestreut (sonst reißt eine Genre-Grenze wie Trap: Swing ≤ 0,03)


def _swing_streuen(p, stil, r):
    """Nicht jeder Wurf desselben Stils swingt gleich weit (ab 1.86).

    Gemessen war der Swing in **jedem** Wurf eines Stils derselbe Wert – Techno immer 0,04, Acid immer 0,06, Ambient-Techno
    immer 0,08 (werkzeug/vielfalt.py, Merkmal „swing“: 0 % Unterschied in 17 von 18 Stilen). Nur Dub streute schon, weil sein
    Mischpult den Swing selbst würfelt (0,041 … 0,139), und das ist hörbar: Zwei Dub-Würfe haben ein eigenes Zeitgefühl, zwei
    Techno-Würfe liegen auf dem Sechzehntel exakt gleich.

    „Kein Swing“ bleibt kein Swing: Stile mit 0,0 werden nicht angefasst, sonst fiele die Handschrift-Prüfung des Genres
    (genres.py, `_KEIN_SWING`). Wer swingt, bekommt ±35 %, nach unten begrenzt durch das, was sein Genre verlangt."""
    g = p["g"]
    s0 = float(g.get("swing") or 0.0)
    if s0 <= 0.01 or SWING_STREU <= 0.0:
        return
    f = r.uniform(1.0 - SWING_STREU, 1.0 + SWING_STREU)
    if s0 < SWING_KLEIN:
        f = min(f, 1.0)        # wer ohnehin fast gerade spielt, wird nur gerader – sonst reißt es eine Genre-Grenze
                               # (Trap im Hip-Hop: tests/kern_test.py verlangt Swing ≤ 0,03, und 0,025 · 1,35 wären 0,034)
    elif s0 * f > SWING_HOECHST:
        f = 2.0 - f            # dicht an der Grenze des Kerns nach unten spiegeln, statt sich dort zu stapeln
    # Die Untergrenze darf den Swing nie **heben**: Trap läuft im Hip-Hop mit fast null, und der Stil-Mindestwert gilt dem
    # Boom Bap. Darum min(s0, …) – gedeckelt wird nur, wie weit es nach unten geht.
    unten = min(s0, SWING_MINDEST.get(stil, 0.02))
    g["swing"] = round(max(unten, min(SWING_HOECHST, s0 * f)), 3)


def _tempo_anpassen(p, stil, natur, r):
    st = tempo_stufe(p["g"]["bpm"], natur)
    p["tempo_stufe"] = st
    if st == 0:
        return
    g = p["g"]
    if st > 0:
        g["swing"] = round(g["swing"] * max(0.0, 1 - 0.25 * st), 3)
        g["rev_size"] = round(max(0.3, g["rev_size"] * (1 - 0.03 * st)), 3)
        if st >= 4 and p.get("akkorde"):
            p["akkorde"]["schritte"] = 32                              # bei hohem Tempo hält ein Akkord zwei Takte
        if st >= 5:
            sp0 = p["spuren"][0]["p"]
            sp0["decay"] = round(sp0.get("decay", 1.0) * max(0.55, 1 - 0.06 * (st - 4)), 3)
    else:
        g["swing"] = round(min(0.22, g["swing"] + 0.02 * -st), 3)
        g["rev_size"] = round(min(0.98, g["rev_size"] * (1 + 0.03 * -st)), 3)
        if st <= -4 and p.get("akkorde") and p["akkorde"].get("schritte", 16) == 32:
            p["akkorde"]["schritte"] = 16
    for mu in p["muster"]:
        for t_ in range(NT):
            L_ = (mu.get("tlen") or [0] * NT)[t_] or mu["len"]
            zeile = mu["spuren"][t_]
            t = {k: list(zeile[k]) for k in range(L_) if zeile[k]}
            if not t:
                continue
            t = _tempo_spur(t_, t, st, L_, r)
            for k in range(L_):
                zeile[k] = t.get(k)


def _tempo_spur(t_, t, st, L_, r):
    if st > 0:
        for s in t.values():                                           # Wirbel werden bei hohem Tempo zum Maschinengewehr
            s[4] = min(s[4], 2 if st < 4 else 1)
        if t_ == 0:
            if st >= 4:
                t = {k: s for k, s in t.items() if k % 2 == 0}
            if st >= 7:
                t = {k: s for k, s in t.items() if k % 4 == 0} or t
        elif t_ == 1:
            t = {k: s for k, s in t.items() if not (s[0] < 60 + 6 * min(st, 4) and k % 4)}   # Geister-Schläge raus
            if st >= 5:
                t = {k: s for k, s in t.items() if k % 2 == 0} or t
        elif t_ == 2:
            t = ausduennen(t, max(4, 16 - 2 * st), L_)
            if st >= 6:
                off = {k: s for k, s in t.items() if k % 4 == 2}
                t = off if len(off) >= 2 else t
        elif t_ == 3:
            t = ausduennen(t, max(2, 8 - st), L_)
        elif t_ == 4:
            t = ausduennen(t, max(4, int(14 - 1.5 * st)), L_)
            if st >= 6:
                t = {k: s for k, s in t.items() if k % 2 == 0} or t
        elif t_ in (5, 6):
            t = ausduennen(t, max(3, 12 - st), L_)
            if st >= 6:                                                # auf Achtel ziehen statt streichen: Tonfolge und Hook bleiben
                acht = {k: v for k, v in t.items() if k % 2 == 0}
                for k in sorted(k for k in t if k % 2):
                    frei = [z for z in (k - 1, k + 1, k - 3, k + 3) if 0 <= z < L_ and z % 2 == 0 and z not in acht]
                    if frei:
                        acht[frei[0]] = t[k]
                t = acht or t
            t = _legato(t, L_, 2 + min(4, st // 2))
        elif t_ == 7 and st >= 3:
            erst = min(t)
            t = {erst: t[erst]}
        return t
    tief = -st                                                         # langsamer als der Stil
    if t_ == 2 and tief >= 2:
        for tk in range((L_ + 15) // 16):
            im = [k for k in t if k // 16 == tk]
            if len(im) <= 8:
                for k in range(tk * 16 + 1, min(L_, tk * 16 + 16), 2):
                    if k not in t and r.random() < min(0.75, 0.2 * tief):
                        t[k] = schritt(vel=r.choice([38, 46, 54]), prob=r.choice([60, 80, 100]))
        if tief >= 3 and t:
            k = r.choice(sorted(t))
            t[k][4] = max(t[k][4], 2)                                  # ein kleiner Hat-Wirbel bringt Leben in langsame Takte
    elif t_ in (4, 5, 6) and tief >= 2:
        t = _legato(t, L_, 2 + min(4, tief // 2))
    return t



def _platz_fuer_melodie(p, stil):
    """Platz für die Melodie: wo sie spielt, treten die anderen zurück – wie in einem gemischten Track, in dem die Hook vorne steht.
      Stab/Arp (Spur 6): höchstens zwei Anschläge je Takt, nie auf demselben Sechzehntel wie die Melodie (lange Flächen bleiben)
      Effekte (7): nur noch der eine Einschlag auf der Eins
      Perc (3): höchstens zwei Schläge je Takt, neben den Melodietönen
    Ändert sich ein Muster dadurch so, dass es einem anderen gleicht, bleibt es, wie es war (jede Variation soll anders sein)."""
    import json as _j
    if stil == "Dub":                                              # Dub: Skank, Bubble und die Effekte stellt der Dub-Mischer
        return
    muster = p["muster"][:13]
    for i, mu in enumerate(muster):
        L_ = mu["len"]
        sp = mu["spuren"]
        mel = {k % L_ for k, s in enumerate(sp[5][:mu["tlen"][5] or L_]) if s}     # (Melodie über vier Takte: beide Hälften)
        if len(mel) < 3:
            continue
        vorher = [list(x) if x else x for x in sp]
        # Stab / Arpeggio
        s6 = [k for k, s in enumerate(sp[6][:L_]) if s]
        lang6 = all(sp[6][k][2] >= 6 for k in s6) if s6 else True
        if (STILE.get(stil, {}).get("ruhig", 0) >= 2 or STILE.get(stil, {}).get("welle") or stil == "Ambient-Techno"
                or p.get("hiphop_art") in ("Lo-Fi", "Trap", "Dubstep")):
            s6 = []                                                # Dub und Dub-Techno: der Skank ist der Puls; Synth-/Darkwave: die Fläche trägt
        if s6 and not lang6:
            behalten, je_takt = [], collections.Counter()
            for k in sorted(s6, key=lambda k: (k % 16 != 0, k % 4 != 0, k)):
                if k in mel or (k - 1) in mel or je_takt[k // 16] >= 2:
                    continue
                behalten.append(k)
                je_takt[k // 16] += 1
            for k in s6:
                if k not in behalten:
                    sp[6][k] = None
        # Effekte: nur der Einschlag auf der Eins
        for k, s in enumerate(sp[7][:L_]):
            if s and k != 0:
                sp[7][k] = None
        # Perc: höchstens zwei je Takt, nicht auf den Melodietönen
        je_takt = collections.Counter()
        for k, s in enumerate(sp[3][:L_]):
            if not s:
                continue
            if k in mel or je_takt[k // 16] >= 2:
                sp[3][k] = None
            else:
                je_takt[k // 16] += 1
        bild = _j.dumps(sp)
        if any(_j.dumps(o["spuren"]) == bild for j, o in enumerate(muster) if j != i) or all(not any(x) for x in sp):
            mu["spuren"] = vorher
    if bau_familie(stil) not in ("ruhig", "hiphop"):             # Echos nur dort, wo sie etwas erzählen: Melodie ja, Begleitung kaum
        for t_ in (3, 6, 7):
            q = p["spuren"][t_]["p"]
            q["dly"] = round(min(float(q.get("dly", 0)), 0.2), 2)


LEBEN = {"dub": 0.7, "ruhig": 0.8, "hiphop": 0.55, "welle": 0.6, "techno": 0.6, "tekk": 0.45, "psy": 0.5, "core": 0.4}


def _groove(p, stil, r):
    """Groove: Snare, Becken und Percussion sitzen nicht starr im Raster. Je Familie ein eigenes Gefühl – fest je Stelle im Schlag
    (wie ein Schlagzeuger, der immer gleich spielt), nicht zufällig je Schlag; dazu leicht wechselnde Anschlagstärke.
    Versatz in % eines Sechzehntels (− früher, + später). Der Track-Charakter bestimmt mit, wie sehr es lebt (roh = mehr)."""
    fam = bau_familie(stil)
    art = p.get("hiphop_art")
    zurueck = r.uniform(0.7, 1.3)                                  # wie stark dieser Wurf „hinten“ sitzt
    if art == "Glitch-Hop":                                        # Glitch-Hop: enger als Boom Bap – nur ein Hauch hinten
        tab = {1: {0: 4}, 2: {2: 4}, 3: {}}
        streu = 8
    elif fam == "hiphop" and art not in ("Trap", "Dubstep"):       # Boom Bap, Lo-Fi: Snare spät, Achtel-Hats auf dem „und“ später
        tab = {1: {0: 10, 2: 6, 1: 4, 3: 4}, 2: {0: 0, 2: 7, 1: 3, 3: 3}, 3: {0: 4, 2: 8, 1: 4, 3: 4}}
        streu = 9
    elif fam == "dub":                                             # Dub: der Rim auf der Drei liegt hinten, die Hat-„und“ schleppen
        tab = {1: {0: 9, 2: 5, 1: 3, 3: 3}, 2: {0: 0, 2: 6, 1: 2, 3: 4}, 3: {0: 2, 2: 6, 1: 3, 3: 5}}
        streu = 6
    elif fam == "ruhig":                                           # Downtempo, Ambient, Dub-Techno: entspannt, die Snare liegt hinten
        tab = {1: {0: 7, 2: 4, 1: 3, 3: 3}, 2: {0: 0, 2: 4, 1: -2, 3: 2}, 3: {0: 3, 2: 5, 1: 2, 3: -3}}
        streu = 7
    elif fam in ("tekk", "techno"):                                # Off-Beat-Hats leicht vorne – das schiebt
        tab = {2: {2: -3, 1: 2, 3: 2}, 3: {2: -2, 1: 3, 3: -2}}
        streu = 6
    elif fam == "hiphop":                                          # Trap: Hats minimal lebendig, Clap genau
        tab = {2: {1: 2, 3: -2}}
        streu = 6
    else:                                                          # Psy, Psycore, die Wellen: Maschine – nur die Stärke lebt
        tab = {}
        streu = 4 if fam != "welle" else 0
    for mu in p["muster"][:13]:
        for t_ in (1, 2, 3):
            for i, s_ in enumerate(mu["spuren"][t_][:mu["len"]]):
                if not s_:
                    continue
                s_ = mu["spuren"][t_][i] = (list(s_) + [0] * 7)[:7]
                v = tab.get(t_, {}).get(i % 4, 0)
                if v and not s_[6]:
                    s_[6] = int(round(max(-20, min(20, v * zurueck))))
                if streu and t_ in (2, 3):
                    s_[0] = max(30, min(127, s_[0] + r.randint(-streu, streu)))
    p["g"]["leben"] = round(max(0.15, min(1.0, LEBEN.get(fam, 0.5) * ch_mod.fuer(p)["leben"])), 3)


# Welche Spuren die Groove-Handschrift des Charakters bekommen. Die Kick (0) und alles Tonale (4 … 6) bleiben genau auf dem
# Raster: der Puls des Stils darf nicht verschwimmen, und die Seitenkette der Mischung hängt an der Kick.
CH_GROOVE_SPUREN = (1, 2, 3)
CH_GROOVE_MAX = 16                                   # mehr als ±16 % eines Sechzehntels gibt es nie (bei 170 BPM rund 14 ms)
# Nur diese Familien grooven überhaupt. Psy, Psycore und die Wellen sind mit Absicht Maschine – ihre Hats sitzen auf dem
# Raster, da lebt nur die Anschlagstärke (siehe _groove und GENRES.md, „Handschrift“). Der Charakter darf daran nichts ändern:
# ein Psytrance, dessen Hats wippen, ist kein Psytrance mehr. Dort bringt er seine Vielfalt über Bogen-Schnitt, Melodie,
# Besetzung und Überraschungen ein. (tests/kern_test.py prüft das: „Groove: Psy bleibt auf dem Raster“.)
_GROOVE_EIGEN = ("hiphop", "dub", "ruhig", "tekk", "techno", "welle")
# Wie weit die Handschrift je Familie trägt (ab 1.86). Die Wellen sind Drum-Machine-Musik und sollen eng bleiben – aber eine
# LinnDrum hat einen Shuffle-Regler, und gemessen lagen **alle** Synthwave- und Darkwave-Würfe auf demselben Sechzehntel
# (werkzeug/vielfalt.py, Merkmal „groove_vers“: 0 % gegen 40–59 % in allen anderen zugelassenen Familien, und Groove-Vielfalt
# 21,3 % – der schlechteste Wert aller 18 Stile). Sie bekommen darum die halbe Handschrift. Die Psy-Familie und der Core
# bleiben außen vor: Der rollende Sechzehntel-Bass muss auf dem Raster sitzen.
_GROOVE_STAERKE = {"welle": 0.5}


def _charakter_groove(p, stil, r):
    """Die Groove-Handschrift des Track-Charakters (ab 1.64) – oben auf den Groove des Stils (_groove, bei Dub dub.fertig).

    Bis 1.63 lag der Groove allein an der Stil-Familie: zwei Dark-Psy-Würfe hatten dieselbe Kick, dieselbe Hat **und** dasselbe
    Timing, egal welchen Charakter sie trugen – „Glut“ (glimmt vor sich hin) und „Fieber“ (ohne Ruhe) spielten gleich genau.
    Hier zieht der Charakter daran: er sitzt hinter oder vor dem Schlag (zug), lässt die Gegenschläge wippen (wippe) und legt
    jeden Schlag etwas anders (streu, fest je Saat und Schritt – wie ein Schlagzeuger, nicht wie ein Zufall je Durchlauf).

    Geschrieben wird der Versatz je Schritt (Feld 7, % eines Sechzehntels; der Kern plant frühe Schläge vom Schritt davor aus
    ein, engine.c). Am Swing des Stils wird nicht gedreht – die Handschrift-Regeln der Genres (genres.py: „Swing“, „kein
    Swing“) bleiben damit unberührt. Die Eins jedes Takts bleibt stehen."""
    gv = ch_mod.groove(str(p.get("charakter") or ""))
    zug, wippe, streu = gv["zug"], gv["wippe"], gv["streu"]
    if bau_familie(stil) not in _GROOVE_EIGEN:                     # Maschine bleibt Maschine (siehe oben)
        return
    if abs(zug) < 0.02 and wippe < 0.02 and streu < 0.02:
        return
    staerke = r.uniform(0.8, 1.2) * _GROOVE_STAERKE.get(bau_familie(stil), 1.0)   # nicht jeder Wurf desselben Charakters liegt gleich weit
    for mi, mu in enumerate(p["muster"][:13]):
        for t_ in CH_GROOVE_SPUREN:
            if p["spuren"][t_]["p"].get("typ", 0) >= 0.5:          # eine Synth-Stimme auf einer Trommelspur: unangetastet
                continue
            spur = mu["spuren"][t_]
            n_ = mu["len"]
            for i, s_ in enumerate(spur[:n_]):
                if not s_ or i % 16 == 0:                          # die Eins des Takts bleibt genau
                    continue
                s_ = spur[i] = (list(s_) + [0] * 7)[:7]
                v = -9.0 * zug
                if i % 4 == 2:                                     # der Achtel-Gegenschlag wippt am weitesten
                    v += 13.0 * wippe
                elif i % 2 == 1:                                   # die Sechzehntel dazwischen halb so weit
                    v += 6.5 * wippe
                if streu:
                    rr = random.Random(f"{p.get('saat', 0)}/ch-groove/{mi}/{t_}/{i}")
                    v += (rr.random() * 2.0 - 1.0) * 6.0 * streu
                if s_[0] >= 110:                                   # Akzente nur halb so weit – sie tragen den Takt
                    v *= 0.5
                s_[6] = int(round(max(-CH_GROOVE_MAX, min(CH_GROOVE_MAX, s_[6] + v * staerke))))
    p["groove_text"] = ch_mod.groove_text(str(p.get("charakter") or ""))


def groove_entzerren(p):
    """Letzter Schritt vor dem Packen: kein Schlag wandert auf einen anderen zu.

    Ein Hat, den der Charakter nach hinten schiebt, fällt sonst mit der Kick, der Snare oder einer Percussion des nächsten
    Schritts zusammen; beide Wellen addieren sich zu einer Kante, die die Ton-Fehler-Suche zu Recht als möglichen Knacks
    zählt (tests/ton_test.py, „Dub-Techno → Dub (kaskade)“: größter Sprung 0,91 statt 0,85 – während eines Übergangs laufen
    zwei Tracks gleichzeitig, da trifft das besonders leicht zu). Musikalisch ist es ohnehin richtig: ein Groove lebt davon,
    dass die Schläge auseinanderliegen, nicht davon, dass sie aufeinanderfallen.

    Steht hier am Ende und nicht in _charakter_groove, weil Fills und Zusatzschläge erst danach in die Muster kommen – erst
    jetzt steht fest, welcher Nachbarschritt wirklich belegt ist."""
    for mu in p["muster"]:
        n_ = int(mu.get("len") or 0)
        if n_ <= 0:
            continue
        belegt = [tuple(o for o in (0, 1, 2, 3, 7) if mu["spuren"][o][j]) for j in range(n_)]
        for t_ in CH_GROOVE_SPUREN:
            spur = mu["spuren"][t_]
            for i in range(n_):
                s_ = spur[i]
                if not s_:
                    continue
                v = (list(s_) + [0] * 7)[6]
                if not v:
                    continue
                j = (i + (1 if v > 0 else -1)) % n_
                if any(o != t_ for o in belegt[j]):
                    grenze = int(CH_GROOVE_MAX * 0.4)
                    neu_ = max(-grenze, min(grenze, int(v * 0.5)))
                    if neu_ != v:
                        s_ = spur[i] = (list(s_) + [0] * 7)[:7]
                        s_[6] = neu_


# Stimmen: wie oft ein Wurf einen Vocal-Chop als Melodie bekommt und wie oft vor dem Drop gerufen wird (je Familie)
# Seit 0.88 aus: Samples und Rufe nur noch von Hand (Pads). Die Funktionen bleiben, falls es je wieder an soll.
CHOP_CHANCE = {}
RUF_CHANCE = {}
# Was vor dem Drop gesagt wird: gesprochene Ansagen aus dem Fach „pad“ (die geschrienen Ork-Rufe nie – die sind nur noch Pads)
VOR_DROP = ("Go M", "Go F", "Ready M", "Ready F", "Ready", "Go Go Go M", "Drei Zwei Eins Go M", "Drei Zwei Eins Go F", "Fight", "Begin",
            "Prepare Yourself", "Level Up M", "Level Up F", "Power Up M", "Power Up F", "Hurry Up M", "Final Round M")
VOR_DROP_SAETZE = ("Neues Zeitalter", "Wieder atmen", "Um Mitternacht", "Klangfarben")


def _stimmen_klaenge(p, stil, r):
    """Vor dem Rest des Wurfs: wird es ein Vocal-Chop (Spur 6, die Melodie) und/oder ein Ruf vor dem Drop (Spur 8)?"""
    fam = bau_familie(stil)
    sp = p["spuren"]
    grundton = int(p.get("grundton", 0)) % 12
    p["_chop"] = p["_ruf"] = False
    if r.random() < CHOP_CHANCE.get(fam, 0.0):
        chops = [k for k in klang.auswahl("stimme") if "Chop" in k and klang.stimmung(k, grundton) is not None
                 and 58 <= klang.merkmal(k)["ton"] + klang.stimmung(k, grundton) <= 74]
        if chops:
            k = r.choice(chops)
            if sp[5]["name"] in (p.get("ausreisser") or []):
                p["ausreisser"].remove(sp[5]["name"])
            st = klang.stimmung(k, grundton)
            sp[5]["name"], sp[5]["p"] = "Chop", dict(P_STANDARD)
            sp[5]["p"].update(typ=0, tune=st, keyref=grundton, folgt=1, vol=round(min(1.15, klang.pegel(k, "ton")), 3), rev=0.35, dly=0.3,
                              pan=r.uniform(-0.15, 0.15), sc=0.15, decay=0.6)
            sp[5]["p"]["sample"], sp[5]["eigen"] = klang.platz(k)
            p["_chop"] = True
    if r.random() < RUF_CHANCE.get(fam, 0.0):
        hart = fam == "core" or STILE.get(stil, {}).get("psy") == 2
        da = set(klang.auswahl("pad"))
        rufe = [k for k in ("frei/pad Ansage " + n for n in VOR_DROP) if k in da]     # gesprochen – auch bei Core und Dark Psy
        if rufe and fam == "psy":                           # Psy: vor dem Drop darf auch ein Satz oder eine Weisheit stehen
            rufe += sorted(k for k in da if " Weisheit " in k or any(k.endswith(" Satz " + n) for n in VOR_DROP_SAETZE))
        if hart:                                            # (keine geschrienen Ork-Rufe und Growls mehr – die gibt es nur noch als Pads)
            rufe = [k for k in rufe if " Go" in k or "Fight" in k or "Ready" in k] or rufe
        if rufe:
            k = r.choice(rufe)
            sp[7]["name"], sp[7]["p"] = "Ruf", dict(P_STANDARD)
            sp[7]["p"].update(typ=0, vol=round(min(1.15, klang.pegel(k, "ton") * 1.1), 3), rev=0.25, dly=0.35, sc=0.0)
            sp[7]["p"]["sample"], sp[7]["eigen"] = klang.platz(k)
            p["_ruf"] = True
            if "FX" in (p.get("ausreisser") or []):
                p["ausreisser"].remove("FX")


def _ruf_setzen(p):
    """Der Ruf kommt nur am Ende der Aufbauten (und im Stopp beim Hip-Hop): er endet kurz vor der Eins, auf der es losgeht."""
    if not p.pop("_ruf", False):
        return
    k = p["spuren"][7].get("eigen")
    lang = (klang.merkmal(k) or {}).get("lang", 1.5)
    schritte = int(math.ceil(lang / (60.0 / float(p["g"]["bpm"]) / 4)))
    start = max(0, min(L - 4, L - schritte - 1))
    for nr, mu in enumerate(p["muster"][:13]):
        mu["spuren"][7] = [None] * len(mu["spuren"][7])
        if nr in (9, 12):
            mu["spuren"][7][start] = list(schritt(vel=110))


# =========================================================================================================
# Dub: seit 1.35 in dub.py (Riddim-Sammlung, Spielarten, Mischpult, Timing). Hier bleiben nur die Würfel-Arten.
# =========================================================================================================
DUB_SPIELARTEN = dub.SPIELARTEN if dub is not None else []


def _art_klaenge_dub(r, projekt, art, melodie_instr, akkord_instr):
    """Würfel-Arten im Dub: sie färben die Bläser-Stimme, nehmen dem Dub aber nie den Skank, die Orgel oder den Bass"""
    sp = projekt["spuren"]
    if art == "Orchester":
        melodie_instr(["blas Horn", "blas Posaune", "blas Trompete", "blas Fagott", "blas Bläsersatz"])
        if r.random() < 0.35:
            akkord_instr(["streich Geigen Pizzicato", "streich Celli Pizzicato", "streich Geigen kurz"], lang=False)
            sp[6]["name"] = "Skank"
    elif art == "Verträumt":
        melodie_instr(["blas Melodica", "taste Rhodes", "ton Vibraphon", "blas Querflöte", "ton Kalimba"])
        for i in (1, 2):
            sp[i]["p"]["vol"] = round(sp[i]["p"]["vol"] * 0.85, 3)
    elif art == "Instrumente":
        melodie_instr(DUB_MELODIE + ["saite E-Gitarre", "taste Rhodes", "blas Saxello"])
    elif art == "Dunkel":
        melodie_instr(["blas Baritonsax", "blas Tuba", "blas Posaune", "blas Horn", "blas Bassflöte"])
        projekt["g"].update(filter=0.46, rev_damp=0.6)
    elif art == "Minimal":
        for i in range(1, NT):
            sp[i]["p"]["rev"] = round(sp[i]["p"].get("rev", 0) * 0.6, 3)
    elif art == "Wild":
        projekt["g"]["dly_fb"] = min(0.76, projekt["g"].get("dly_fb", 0.6) + 0.06)
    if sp[5]["name"] == "Melodie":
        sp[5]["name"] = "Bläser"


def _kennung(sp):
    if sp.get("eigen"):
        return sp["eigen"]
    s = int(sp["p"].get("sample", 0))
    return klang.NAMEN[s] if 0 <= s < len(klang.NAMEN) else None


# Wobble-Raten (engine.c P_WOB): 1 = ½ · 2 = ¼ · 3 = ⅛ · 4 = ⅛-Triole · 5 = ⅟₁₆ · 6 = ⅟₁₆-Triole · 7 = ⅟₃₂ · 0 = steht (reiner Growl)
WOB_RATEN = {"Dubstep": [2, 3, 3, 3, 4, 4, 5, 6, 0], "Glitch-Hop": [0, 0, 0, 5, 5, 6, 3]}


def _wobble(p, saat):
    """Der Wobble-Bass wechselt die Rate von Ton zu Ton – wie beim echten Dubstep: ⅛, dann Triolen, dann ⅟₁₆ …
    Fest je Stelle und Ton (gleiche Figur = gleicher Wobble in allen Mustern). Als Automation „p:4:wob“ in jedem Muster mit Bass."""
    raten = WOB_RATEN.get(p.get("hiphop_art"))
    bass = p["spuren"][4]["p"]
    if not raten or bass.get("typ", 0) < 0.5:
        return
    for mu in p["muster"]:
        sp = mu["spuren"][4]
        if not any(sp[:mu["len"]]):
            continue
        werte, akt = {}, float(bass.get("wob", 0))
        for i in range(mu["len"]):
            s_ = sp[i]
            if s_ and not (len(s_) > 5 and s_[5]):                      # neuer Anschlag (nicht gebunden): neue Rate
                rr = random.Random(f"{saat}/wob/{i % 32}/{s_[1]}")
                akt = float(rr.choice(raten))
            werte[str(i)] = akt
        mu.setdefault("auto", {})["p:4:wob"] = werte


def _charakter_feinheiten(p, stil):
    """Der Track-Charakter färbt den Klang (ab 1.59): Filterlage der tonalen Stimmen (dunkel ↔ schimmernd), Sättigung
    (roh ↔ poliert) und der Anteil von Hall und Echo (Effekte). Die Spannen sind klein gehalten – die Zielkorridore je Stil
    (GENRES.md, werkzeug/abgleich.py) bleiben eingehalten; Pegel und Raum macht danach schliff.fertig.

    Nebenwirkung mit Absicht: Weil die Filterlage mitwandert, trägt ein Wurf auch eine andere **Synth-Sorte**
    („Bass Säge dunkel kernig“ ⇄ „… warm kernig“). Bis 1.58 war die Sorte des Psy-Basses in allen 40 gemessenen Würfen
    dieselbe – das war der größte einzelne Grund dafür, dass zwei Würfe gleich klangen."""
    reg = ch_mod.fuer(p)
    dcut, drv, fx = reg["cut"], reg["drive"], reg["fx"]
    for t_ in (5, 6, 7):
        q = p["spuren"][t_]["p"]
        if dcut and q.get("typ", 0) >= 0.5:
            q["cut"] = round(max(0.14, min(0.95, float(q.get("cut", 0.5)) + dcut)), 3)
        if abs(drv - 1.0) > 0.01 and t_ != 7:
            q["drive"] = round(max(0.0, min(1.0, float(q.get("drive", 0.0)) * drv)), 3)
        if abs(fx - 1.0) > 0.01:
            q["dly"] = round(max(0.0, min(0.9, float(q.get("dly", 0.0)) * fx)), 3)
            q["rev"] = round(max(0.0, min(0.9, float(q.get("rev", 0.0)) * fx)), 3)
    q4 = p["spuren"][4]["p"]
    if dcut and q4.get("typ", 0) >= 0.5:                          # der Bass geht halb mit (sein Filter trägt den Ton)
        q4["cut"] = round(max(0.14, min(0.8, float(q4.get("cut", 0.3)) + 0.6 * dcut)), 3)


def _feinschliff(p, stil):
    g = p["g"]
    fam = bau_familie(stil)
    kick = p["spuren"][0]
    ks = KICK_SUB.get(stil, 0.25)
    m0 = klang.merkmal(_kennung(kick)) if kick["p"].get("typ", 0) < 0.5 else None
    if m0 and m0.get("hell", 999) < 90:                          # die Kick ist fast nur Sub: weniger dazu
        ks *= 0.5
    if p.get("hiphop_art") == "Trap":                            # die 808 ist schon der Sub
        ks = 0.0
    g["kicksub"] = round(ks, 2)
    g["kleber"] = 0.8 if fam in ("ruhig", "hiphop", "dub") else 0.6
    wurzel = 36 + int(p.get("grundton", 0)) % 12
    for t_, sp in enumerate(p["spuren"]):
        q = sp["p"]
        tief_ton = None
        if q.get("typ", 0) < 0.5:
            m = klang.merkmal(_kennung(sp)) if _kennung(sp) else None
            if m and m.get("ton") is not None and m.get("sicher", 0) >= 0.55:
                q["grund"] = round(float(m["ton"]), 2)
                tief_ton = q["grund"] + float(q.get("tune", 0))
        else:
            tief_ton = wurzel + 12 * float(q.get("okt", 0)) + float(q.get("tune", 0))
        if t_ in (5, 6, 7):
            noten = [s_[1] for mu in p["muster"] for s_ in mu["spuren"][t_] if s_]
            if tief_ton is not None and noten:
                f = 440.0 * 2 ** ((tief_ton + min(noten) - 69) / 12)
                schnitt = min(180.0, 0.7 * f)
                q["tief"] = round(schnitt, 1) if schnitt >= 40 else 0
            elif q.get("typ", 0) < 0.5:
                m = klang.merkmal(_kennung(sp)) if _kennung(sp) else None
                q["tief"] = 140.0 if m and m.get("hell", 0) > 900 and t_ == 7 else 0
    bass = p["spuren"][4]["p"]
    sub_mehr, zerre_mehr = BASS_MEHR.get(fam, (0.1, 0.05))
    if bass.get("typ", 0) >= 0.5:
        bass["sub"] = round(min(0.85, float(bass.get("sub", 0)) + sub_mehr * (1 if (fam != "ruhig" or stil == "Downtempo") else 0.25)), 2)
        bass["drive"] = round(min(0.6, float(bass.get("drive", 0)) + zerre_mehr), 2)
    else:
        bass["sub"] = round(sub_mehr if bass.get("grund") else 0.0, 2)
    if fam in ("tekk", "techno", "welle") and bass.get("sc", 0) < 0.45:
        bass["sc"] = 0.45                                        # der Bass macht der Kick Platz: kurz, nur am Anschlag


# ---------------------------------------------------------------------------------------------------------
# 0.98: Frage und Antwort zwischen den Stimmen, satteres Downtempo, Anschlag mit Leben
# ---------------------------------------------------------------------------------------------------------
def _melodie_luecken(mu, mindest=4):
    """Pausen der Melodie (Spur 5): Folgen freier Schritte (weder Anschlag noch klingender Ton), mindestens „mindest“ lang
    → [(von, bis_ausschliesslich, die letzten Melodietöne davor)]"""
    L_ = mu["len"]
    sp = mu["spuren"][5]
    belegt = [False] * L_
    toene = []
    lang_ = (mu.get("tlen") or [0] * NT)[5] or L_                        # (Melodie über vier Takte: frei nur, wo beide Hälften schweigen)
    for k in range(lang_):
        s_ = sp[k]
        if s_:
            if k < L_:
                toene.append((k, s_[1]))
            for j in range(k, min(lang_, k + max(1, int(s_[2])))):
                belegt[j % L_] = True
    erg, k = [], 0
    while k < L_:
        if belegt[k]:
            k += 1
            continue
        j = k
        while j < L_ and not belegt[j]:
            j += 1
        if j - k >= mindest:
            erg.append((k, j, [n for kk, n in toene if kk < k][-3:]))
        k = j
    return erg


def _in_lage(n, mitte):
    """Ton n um Oktaven so verschieben, dass er nahe „mitte“ liegt"""
    while n - mitte > 6:
        n -= 12
    while mitte - n > 6:
        n += 12
    return n


ANTWORT_HOECHSTENS = {"Psycore": 4}                              # so viele Antworten höchstens im ganzen Wurf (None = ohne Grenze)


# In den ruhigen Stilen antwortet der Bass nur in den vollen Teilen (ab 1.78). Auf False gestellt, antwortet er wieder überall
# wie bis 1.77 – damit lässt sich belegen, was sich geändert hat.
RUHIG_BASS_NUR_VOLL = True


def _antwort(p, stil, r):
    """Frage und Antwort: wo die Melodie Luft holt (mindestens ein Viertel Pause), antwortet eine zweite Stimme mit einer kurzen
    Figur aus den letzten Melodietönen – das Arpeggio/der Stab (Spur 6), wenn er in dieser Variation kurze Töne spielt, sonst
    der Bass mit einem Durchgang zum nächsten Ton. Nie auf einem Melodie-Anschlag, höchstens eine Antwort je Takt, leiser als
    die Melodie. Dub und Dub-Techno: der Skank bleibt der Puls (dort antwortet nur der Bass)."""
    fam = bau_familie(stil)
    if p.get("art") == "Minimal":                                # Minimal bleibt minimal
        return
    # Höchstens so viele Antworten im ganzen Wurf (ab 1.59). Psycore soll luftig bleiben – seit die Melodien mehr Pausen als
    # Gestaltmittel nutzen (melodie.py: Formen mit Pausen-Takt, ausgedünnte Phrasen, verschobene Einsätze) gäbe es sonst in
    # jeder Lücke eine Antwort, und der Stil verlöre seinen Platz zwischen den Tönen.
    hoechstens = ANTWORT_HOECHSTENS.get(stil)
    gesamt = [0]
    sk = SKALEN.get(p.get("skala"), SKALEN["Moll"])
    skank = STILE.get(stil, {}).get("ruhig", 0) >= 2
    for nr, mu in enumerate(p["muster"][:13]):
        L_ = mu["len"]
        sp = mu["spuren"]
        mel_an = {k % L_ for k in range(mu["tlen"][5] or L_) if sp[5][k]}
        if len(mel_an) < 3:
            continue
        if fam == "core" and nr == 8:                            # Psycore: der Gipfel rast schon – nicht noch mehr hineinpacken
            continue
        if fam == "dub" and nr in (3, 9):                        # Dub: im Echo-Loch und in der Hall-Fahne schweigt der Bass mit Absicht
            continue
        s6 = [(k, s_) for k, s_ in enumerate(sp[6][:L_]) if s_]
        kurz6 = bool(s6) and not skank and all(s_[2] <= 4 for _, s_ in s6)
        bass = [(k, s_) for k, s_ in enumerate(sp[4][:L_]) if s_]
        takte = set()
        for von, bis, motiv in _melodie_luecken(mu):
            if hoechstens is not None and gesamt[0] >= hoechstens:
                return
            if not motiv or r.random() < 0.15:                   # (manchmal bleibt die Pause einfach eine Pause)
                continue
            start = von + 1 + (von + 1) % 2                      # erst einen Atemzug lassen, dann auf ein Achtel
            if start // 16 in takte or start >= bis - 1:
                continue
            if kurz6:
                mitte = sum(s_[1] for _, s_ in s6) / len(s6)
                figur = [_in_lage(n, mitte) for n in reversed(motiv)][:3]     # die Frage rückwärts: die Antwort geht zurück
                vel = int(min(110, max(55, 0.85 * sum(s_[0] for _, s_ in s6) / len(s6))))
                gesetzt = 0
                for i, n in enumerate(figur):
                    k = start + 2 * i
                    if k >= bis - 1 or sp[6][k] or k in mel_an:
                        break
                    sp[6][k] = list(schritt(vel=vel - 6 * i, note=n, laenge=2 if i < len(figur) - 1 else 3))
                    gesetzt += 1
                if gesetzt:
                    takte.add(start // 16)
                    gesamt[0] += gesetzt                     # (die Grenze zählt Töne, nicht Antworten)
                continue
            if not bass:
                continue
            # Ab 1.78: In den ruhigen Stilen antwortet der Bass nur in den vollen Teilen. Seit die Haupt-Groove-Plätze den
            # Keim des Hooks tragen (melodie.GROOVE_KEIM), gäbe es sonst auch in den leisen Teilen in jeder Melodie-Pause
            # einen kurzen Bass-Durchgang – und genau davon lebt Downtempo nicht: dort soll der Bass lang und warm stehen
            # (tests/melodie_test.py „der Bass klingt länger und wärmer“). Das Arpeggio darf dort weiter antworten.
            if RUHIG_BASS_NUR_VOLL and fam == "ruhig" and ENERGIE.get(nr, 2) <= 2:
                continue
            klingt = [False] * L_                                # wo der Bass schon klingt, bleibt er, wie er ist
            for k, s_ in bass:
                for j in range(k, min(L_, k + max(1, int(s_[2])))):
                    klingt[j] = True
            frei = [k for k in range(start, bis - 1) if not klingt[k] and k not in mel_an]
            if not frei:
                continue
            k = frei[-1] if fam in ("psy", "core") else frei[0]
            naechster = next((s_[1] for kk, s_ in bass if kk > k), bass[0][1][1])
            grund_ = naechster % 12
            stufen = sorted({(g_ - grund_) % 12 for g_ in sk})
            unter = max((st for st in stufen if st != 0), default=10) - 12      # ein Leiterton unter dem Ziel: der Durchgang
            if fam in ("tekk", "techno", "psy", "core"):             # Techno-Bässe bleiben auf dem Grundton: die Antwort ist der Oktav-Sprung
                n = 12 if naechster % 12 == 0 and r.random() < 0.7 else naechster
            else:
                n = naechster + unter if r.random() < 0.6 else _in_lage(motiv[-1], naechster)
            vel = int(min(105, max(60, 0.8 * sum(s_[0] for _, s_ in bass) / len(bass))))
            sp[4][k] = list(schritt(vel=vel, note=n, laenge=1 if fam in ("psy", "core", "tekk", "techno") else 2))
            takte.add(start // 16)
            gesamt[0] += 1


def _satt(p, stil, r):
    """Downtempo satter und breiter, ohne zu matschen:
      – eine zweite Flächen-Schicht (Spur 7) aus demselben Klang eine Oktave höher, auf der anderen Seite des Panoramas, leiser und
        unten ausgedünnt (der Feinschliff schneidet den Tiefbass weg) – die Fläche steht breit, ohne den Bass zuzudecken
      – die Fläche klingt bis zum nächsten Akkord (kein Loch im Teppich)
      – der Bass etwas dunkler und länger gehalten: wärmer"""
    if stil != "Downtempo":
        return
    sp = p["spuren"]
    fl = sp[6]
    if fl["p"].get("typ", 0) < 0.5 and not fl.get("eigen") and "Handpan" in str(fl.get("name", "")):
        return
    q = dict(fl["p"])
    pan6 = float(q.get("pan", 0.12)) or 0.12
    q.update(pan=0.55 if pan6 < 0 else -0.55, vol=round(float(q.get("vol", 0.7)) * 0.5, 3),
             rev=round(min(0.9, float(q.get("rev", 0.3)) + 0.15), 2), dly=0.0, mute=0)
    fl["p"]["pan"] = round(-q["pan"] * 0.75, 2)                     # die beiden Schichten stehen links und rechts
    sp[7] = {k_: (json.loads(json.dumps(v_)) if isinstance(v_, (dict, list)) else v_) for k_, v_ in fl.items()}
    sp[7]["name"], sp[7]["p"] = "Schicht", q
    hoch = 12 if r.random() < 0.7 else 7
    for nr, mu in enumerate(p["muster"][:13]):
        L_ = mu["len"]
        t6 = {k: s_ for k, s_ in enumerate(mu["spuren"][6][:L_]) if s_}
        if t6 and max(s_[2] for s_ in t6.values()) >= 6:           # nur wo die Fläche wirklich liegt (nicht bei kurzen Akkorden)
            _legato(t6, L_, bis=16)
        neu = [None] * len(mu["spuren"][7])
        if t6 and nr not in (0, 10, 11):                             # Intro, Riddim und Outro bleiben schlank
            neu[0] = list(schritt(vel=74, note=hoch, laenge=L_))
        mu["spuren"][7] = neu
        b = {k: s_ for k, s_ in enumerate(mu["spuren"][4][:L_]) if s_}
        if b:
            _legato(b, L_, bis=4)
    bq = sp[4]["p"]
    bq["cut"] = round(min(float(bq.get("cut", 1.0)), 0.3 if bq.get("typ", 0) >= 0.5 else 0.7), 2)
    if bq.get("typ", 0) >= 0.5:
        bq["fat"] = round(min(0.5, float(bq.get("fat", 0)) + 0.1), 2)


def _anschlag(p, stil, r):
    """Anschlag mit Leben (ohne Swing): Ghost-Notes zwischen den Hi-Hats, eine leise Vorschlag-Snare nach dem Backbeat
    (Ruhige und Hip-Hop), leichte Akzente (die Eins etwas kräftiger, die Achtel-Hats im Wechsel) und vor dem Musterende ein
    kleiner Schub. Psy und Psycore bleiben Maschine – dort nur der Schub."""
    fam = bau_familie(stil)
    art = p.get("hiphop_art")
    geister = {"ruhig": 2, "hiphop": 2, "dub": 1, "tekk": 1, "techno": 1, "welle": 1}.get(fam, 0)
    if art == "Trap" or p.get("art") == "Minimal":
        geister = 0
    for mu in p["muster"][:13]:
        L_ = mu["len"]
        sp = mu["spuren"]
        hats = [k for k in range(L_) if sp[2][k]]
        if len(hats) >= 6 and len({sp[2][k][0] for k in hats}) == 1:       # stur gleich laut (Wellen): Achtel im Wechsel
            for k in hats:
                sp[2][k][0] = max(30, min(127, sp[2][k][0] - (10 if k % 8 == 6 else 0) - (4 if k % 2 else 0)))
        if geister and len(hats) >= 4:
            for takt in range(0, L_, 16):
                frei = [k for k in range(takt + 1, min(L_, takt + 16), 2) if not sp[2][k] and not sp[0][k]]
                r.shuffle(frei)
                for k in frei[:geister]:
                    if r.random() < 0.75:
                        sp[2][k] = list(schritt(vel=r.randint(34, 46), prob=r.choice([70, 85, 100])))
        if fam in ("ruhig", "hiphop", "dub") and art != "Trap":
            schl = [k for k in range(L_) if sp[1][k] and sp[1][k][0] >= 80]
            for takt in range(0, L_, 16):
                im = [k for k in schl if takt <= k < takt + 16 and k + 3 < L_ and not sp[1][k + 3] and not sp[0][k + 3]]
                if im and r.random() < 0.6:
                    k = r.choice(im) + 3
                    sp[1][k] = list(schritt(vel=r.randint(30, 40), prob=80))
        if fam not in ("psy", "core"):
            for k in range(0, L_, 16):
                if sp[0][k]:
                    sp[0][k][0] = min(127, sp[0][k][0] + 4)
        for k in range(max(0, L_ - 4), L_):                              # Schub ins nächste Muster
            if sp[2][k]:
                sp[2][k][0] = min(127, sp[2][k][0] + 5)


# ---------------------------------------------------------------------------------------------------------
# Handschrift (1.12): was jedes Genre unverwechselbar macht – nach allem anderen, damit keine Würfel-Art und keine Bauart es
# verwischt. Dazu für alle: Bass und Kick bleiben trocken und mittig (kein Hall, kein Echo auf dem Sub), der Bass bekommt Sub
# und etwas Sättigung (Obertöne, damit man ihn auch auf kleinen Boxen hört), Synth-Melodien klingen breit (Unisono).
# Die Regeln für Menschen stehen in GENRES.md, die Prüfung in genres.py.
# ---------------------------------------------------------------------------------------------------------
# Mastering-Profil je Stil (Name aus mastering.PROFILE – die Summen-Kette im Ton-Kern liest das Feld „mastering“ des Stil-Profils)
MASTERING = {"Dub": "Dub", "Psycore": "Straff", "Dark Psy": "Straff", "Psytrance": "Straff", "Downtempo": "Satt", "Hi-Tech": "Hart",
             "Hardtekk": "Hart", "Ambient-Techno": "Weit", "Dub-Techno": "Weit", "Synthwave": "Welle", "Darkwave": "Welle",
             "Hip-Hop": "Beat", "Dubstep": "Beat", "Glitch-Hop": "Beat", "Techno": "Druck", "Tekk": "Druck", "Acid": "Druck", "Psy-Bounce": "Druck"}
for _n, _s in STILE.items():
    _s["mastering"] = MASTERING.get(_n, "Ausgewogen")


def _handschrift(p, stil, r):
    sp = p["spuren"]
    p["mastering"] = MASTERING.get(stil, "Ausgewogen")
    # Bass: mittig, trocken, voll
    b = sp[4]["p"]
    b.update(pan=0.0, dly=0.0, rev=round(min(float(b.get("rev", 0)), 0.04), 2))
    if b.get("typ", 0) >= 0.5:
        b["sub"] = round(max(float(b.get("sub", 0)), 0.5), 2)
        b["drive"] = round(max(float(b.get("drive", 0)), 0.1), 2)
    else:
        b["sub"] = round(max(float(b.get("sub", 0)), 0.15 if b.get("grund") else 0.0), 2)
        b["drive"] = round(max(float(b.get("drive", 0)), 0.06), 2)
    k = sp[0]["p"]
    k.update(pan=0.0, dly=0.0, rev=round(min(float(k.get("rev", 0)), 0.06), 2))
    # Synth-Melodie und Synth-Akkorde breit (die 303 im Acid bleibt eine einzelne, schmale Stimme – so klingt sie)
    for t_, mind in ((5, 0.4), (6, 0.5)):
        q = sp[t_]["p"]
        if q.get("typ", 0) >= 0.5 and not (stil == "Acid" and t_ == 5):
            q["fat"] = round(max(float(q.get("fat", 0)), mind), 2)
    if stil == "Psy-Bounce":                           # der Psy-Effekt auch dann, wenn ein Instrument die Linie spielt
        sp[5]["p"]["fx2"] = max(float(sp[5]["p"].get("fx2", 0)), 0.35)
        sp[6]["p"]["fx2"] = max(float(sp[6]["p"].get("fx2", 0)), 0.2)
    if stil == "Hardtekk":                             # Hardtekk: die Kick ist immer verzerrt
        sp[0]["p"]["drive"] = round(max(float(sp[0]["p"].get("drive", 0)), 0.3), 2)
    if stil == "Ambient-Techno":                       # Ambient-Techno: nichts kratzt
        p["g"]["drive"] = round(min(float(p["g"].get("drive", 0)), 0.06), 2)
        sp[0]["p"]["drive"] = round(min(float(sp[0]["p"].get("drive", 0)), 0.08), 2)


def _handschrift_muster(p, stil, r):
    """Der Muster-Teil der Handschrift (vor dem Klang-Feinschliff, der den Hochpass nach dem tiefsten Ton richtet)."""
    if stil == "Glitch-Hop":                           # Glitch-Hop: in jedem vollen Teil mindestens ein Snare-Stotter
        for nr in (2, 6, 7, 8):
            sn = p["muster"][nr]["spuren"][1]
            if any(sn[:L]) and not any(s_ and s_[4] >= 3 for s_ in sn[:L]):
                k_ = 30 if not sn[30] else 14
                sn[k_] = list(schritt(vel=96, ratch=r.choice([3, 4]) if p.get("tempo_stufe", 0) < 2 else 2))
    if stil == "Techno":                               # Techno-Sequenz: kein Gleiten (das ist Acid)
        for mu in p["muster"][:13]:
            for s_ in mu["spuren"][5]:
                if s_:
                    s_[5] = 0
    if stil == "Acid":                                 # Acid: die 303 gleitet – in jeder Linie mindestens zwei gebundene Töne
        for mu in p["muster"][:13]:
            t5 = [i for i in range(mu["len"]) if mu["spuren"][5][i]]
            if len(t5) >= 4 and sum(1 for i in t5 if mu["spuren"][5][i][5]) < 2:
                for i in r.sample(t5[1:], 2):
                    mu["spuren"][5][i][5] = 1
    # klare Kontur: ein Sprung über die Quinte (außer der Oktave) wird eine Oktave zum Vorgänger hin geklappt – derselbe Ton, nur nah
    # (das Motiv bleibt, gleiche Figur = gleiches Ergebnis)
    import json as _j
    for nr, mu in enumerate(p["muster"][:13]):
        ks = [k for k in range(mu["tlen"][5] or mu["len"]) if mu["spuren"][5][k]]
        if len(ks) < 3:
            continue
        vorher = [list(x) if x else x for x in mu["spuren"][5]]
        for a_, b_ in zip(ks, ks[1:]):
            x, y = mu["spuren"][5][a_], mu["spuren"][5][b_]
            d_ = y[1] - x[1]
            while abs(d_) > 7 and abs(d_) != 12:
                y[1] += -12 if d_ > 0 else 12
                d_ = y[1] - x[1]
        bild = _j.dumps(mu["spuren"])
        if any(_j.dumps(o["spuren"]) == bild for j, o in enumerate(p["muster"][:13]) if j != nr):
            mu["spuren"][5] = vorher
    # nie zwei Leadstimmen zugleich im selben Register: spielen Melodie (Spur 6, intern 5) und Stab/Arp (Spur 7, intern 6) beide dicht und kurz in
    # derselben Lage, tritt der Stab zurück (zwei Anschläge je Takt, nie auf einem Melodieton)
    for nr, mu in enumerate(p["muster"][:13]):
        L_ = mu["len"]
        t5 = {k: s_ for k, s_ in enumerate(mu["spuren"][5][:L_]) if s_}
        t6 = {k: s_ for k, s_ in enumerate(mu["spuren"][6][:L_]) if s_}
        if len(t5) < 4 or len(t6) < 4 or _je_takt(t5, L_) < 4 or _je_takt(t6, L_) < 4 or sum(s_[2] for s_ in t6.values()) / len(t6) > 4:
            continue
        if abs(sum(s_[1] for s_ in t5.values()) / len(t5) - sum(s_[1] for s_ in t6.values()) / len(t6)) >= 7:
            continue
        vorher = [list(x) if x else x for x in mu["spuren"][6]]
        je, behalten = collections.Counter(), set()
        for k in sorted(t6, key=lambda k: (k % 16 != 0, k % 4 != 0, k)):
            if k not in t5 and je[k // 16] < 2:
                behalten.add(k)
                je[k // 16] += 1
        for k in t6:
            if k not in behalten:
                mu["spuren"][6][k] = None
        bild = _j.dumps(mu["spuren"])
        if any(_j.dumps(o["spuren"]) == bild for j, o in enumerate(p["muster"][:13]) if j != nr):
            mu["spuren"][6] = vorher


# ---------------------------------------------------------------------------------------------------------
# 1.14: Zwei Takte mit Plan – der zweite Takt antwortet dem ersten, statt ihn zu kopieren
#   Melodie   Frage → Antwort: Takt 1 endet offen (Quinte oder Sekunde), Takt 2 schließt (Grundton oder Terz); ist der zweite Takt
#             eine reine Kopie, enden seine letzten Töne anders (auf Akkordtönen). Techno bleibt minimal (nur der Schlusston),
#             Psy wandelt Lead und Effekte ab (die Bass-Rolle bleibt), Dub lässt den zweiten Takt dem Echo (dort nur der Schluss).
#   Bass      andere Endfigur: ein Durchgang zum Grundton (Techno-Familien: der Oktav-Sprung) – nicht bei Psy und Dub
#   Drums     eine kleine Abwandlung am Ende von Takt 2, je Familie: Ghost-Snare, offene Hat, Kick-Vorschlag, Hat-Wirbel (Trap)
# Nie werden dabei zwei Variationen gleich – sonst bleibt die Variation, wie sie war.
# ---------------------------------------------------------------------------------------------------------
def _ton_naechst(n, klassen, vorher=None):
    """der Ton mit einer der Tonklassen (Halbtöne über dem Grundton), der n am nächsten liegt – möglichst nah am Vorgänger"""
    kand = [o * 12 + c for o in range(-3, 6) for c in klassen]
    kand.sort(key=lambda x: (abs(x - n) + (0 if vorher is None or abs(x - vorher) <= 7 or abs(x - vorher) == 12 else 6), x))
    return kand[0] if kand else n


def _muster_bild(mu):
    return json.dumps(mu["spuren"])


def _einzigartig(p, nr):
    bild = _muster_bild(p["muster"][nr])
    return not any(_muster_bild(o) == bild for j, o in enumerate(p["muster"][:13]) if j != nr)


def _zweiter_takt(p, stil, r):
    fam = bau_familie(stil)
    d = STILE.get(stil, {})
    st = SKALEN.get(p.get("skala"), SKALEN["Moll"])
    offen = sorted({st[4 % len(st)] % 12, st[1 % len(st)] % 12})
    zu = sorted({0, st[2 % len(st)] % 12})
    akkord = sorted({0, st[2 % len(st)] % 12, st[4 % len(st)] % 12})
    bassmel = d.get("hiphop", 0) in (2, 3)                        # Dubstep, Glitch-Hop: Spur 6 ist die Bass-Linie selbst
    hart = p.get("hiphop_art")
    for nr, mu in enumerate(p["muster"][:13]):
        if mu["len"] != 32:
            continue
        vorher = json.loads(json.dumps(mu["spuren"]))
        sp = mu["spuren"]
        # ---- Melodie: Frage und Antwort ----
        if not bassmel:
            t1 = [k for k in range(16) if sp[5][k]]
            t2 = [k for k in range(16, 32) if sp[5][k]]
            if len(t1) >= 2 and len(t2) >= 2 and stil != "Dub":
                kopie = [(k, sp[5][k][1]) for k in t1] == [(k - 16, sp[5][k][1]) for k in t2]
                if kopie:
                    wie_viele = 1 if fam == "techno" else r.choice([2, 2, 3])
                    for k in t2[-wie_viele:]:
                        alt = sp[5][k][1]
                        vor = sp[5][max(x for x in t1 + t2 if x < k)][1]
                        neu = _ton_naechst(alt, [c for c in akkord if c != alt % 12] or akkord, vor)
                        sp[5][k][1] = neu
                if fam != "techno":                                 # (Techno: nur der Schluss, die Sequenz bleibt stur)
                    k1 = t1[-1]
                    vor1 = sp[5][t1[-2]][1]
                    sp[5][k1][1] = _ton_naechst(sp[5][k1][1], offen, vor1)
                k2 = t2[-1]
                vor2 = sp[5][t2[-2]][1]
                sp[5][k2][1] = _ton_naechst(sp[5][k2][1], zu, vor2)
            elif len(t2) >= 2 and stil == "Dub":                    # Dub: der zweite Takt gehört dem Echo – nur der Schluss schließt
                sp[5][t2[-1]][1] = _ton_naechst(sp[5][t2[-1]][1], zu, sp[5][t2[-2]][1])
        # ---- Bass: andere Endfigur ----
        if fam not in ("psy", "core", "dub") and not bassmel:
            e1 = [(k, sp[4][k][1]) for k in range(12, 16) if sp[4][k]]
            e2 = [(k - 16, sp[4][k][1]) for k in range(28, 32) if sp[4][k]]
            if e2 and e1 == e2:
                k = max(x for x, _ in e2) + 16
                n = sp[4][k][1]
                if fam in ("tekk", "techno"):
                    sp[4][k][1] = n + 12 if n < 12 else n - 12      # der Oktav-Sprung: Techno-Bässe bleiben auf dem Grundton
                else:
                    grund = 12 * int(round(n / 12.0))
                    unten, oben = grund - (12 - st[-1]), grund + st[1 % len(st)]
                    sp[4][k][1] = unten if abs(unten - n) <= abs(oben - n) and unten != n else (oben if oben != n else unten)
        # ---- Drums: kleine Abwandlung am Ende von Takt 2 ----
        def gleich(t):
            return [(k, (sp[t][k] or [0])[0]) for k in range(12, 16) if sp[t][k]] == [(k - 16, (sp[t][k] or [0])[0]) for k in range(28, 32) if sp[t][k]]
        if fam in ("tekk", "welle") and any(sp[0][:32]) and gleich(1) and not sp[1][31]:
            sp[1][31] = list(schritt(vel=r.randint(42, 52), prob=85))                  # Ghost-Snare vor der Eins
        elif fam == "techno" and any(sp[0][:32]) and gleich(3):
            if p["spuren"][3]["name"] in ("Offen", "Hat offen") and not sp[3][30]:
                sp[3][30] = list(schritt(vel=r.choice([78, 86]), laenge=2))              # die offene Hat atmet einmal anders
            elif not sp[2][31]:
                sp[2][31] = list(schritt(vel=r.randint(38, 48), prob=80))
        elif fam in ("ruhig",) and any(sp[1][:32]) and gleich(1) and not sp[1][29] and not sp[0][29]:
            sp[1][29] = list(schritt(vel=r.randint(34, 44), prob=85))
        elif fam == "dub" and any(sp[1][:32]) and gleich(1) and not sp[1][30]:
            sp[1][30] = list(schritt(vel=r.randint(40, 48), prob=80))                  # leiser Rim-Nachschlag (keine Hat-Wirbel im Dub)
        elif fam == "hiphop" and any(sp[0][:32]) and gleich(0):
            if hart == "Trap" and sp[2][30]:
                sp[2][30][4] = 3                                                        # Trap: der Hat-Wirbel am Ende
            elif hart in ("Boom Bap", "Lo-Fi") and not sp[0][30] and not sp[1][30]:
                sp[0][30] = list(schritt(vel=r.randint(76, 88)))                        # die Kick rutscht einmal nach
            elif not sp[1][31]:
                sp[1][31] = list(schritt(vel=r.randint(40, 50), prob=80))
        elif fam in ("psy", "core") and any(sp[7][:32]):
            f1 = [(k, sp[7][k][1]) for k in range(16) if sp[7][k]]
            f2 = [(k - 16, sp[7][k][1]) for k in range(16, 32) if sp[7][k]]
            if f1 and f1 == f2:                                                         # Psy: der Effekt-Schlag antwortet woanders
                k = max(x for x, _ in f2) + 16
                if k + 1 < 32 and not sp[7][k + 1]:
                    sp[7][k + 1], sp[7][k] = sp[7][k], None
        if not _einzigartig(p, nr):
            mu["spuren"] = vorher


# ---------------------------------------------------------------------------------------------------------
# 1.14: Gehaltene Melodien – lange Töne über zwei bis acht Schläge, Haltebögen über die Taktgrenze, gebunden (Portamento bei
# Synths), mit längerem Ausklang und einer Filter-Hüllkurve, die langsam öffnet; im Breakdown und in den ruhigen Teilen, während
# der Drop rhythmisch bleibt. Darunter manchmal eine Gegenmelodie aus kurzen Tönen.
# ---------------------------------------------------------------------------------------------------------
GEHALTEN_VORLAGEN = [[(0, 12), (12, 12), (24, 8)], [(0, 8), (8, 8), (16, 8), (24, 8)], [(0, 16), (16, 16)], [(0, 6), (6, 10), (16, 6), (22, 10)],
                     [(2, 14), (16, 2), (18, 14)], [(0, 24), (24, 8)], [(0, 10), (10, 14), (24, 8)]]
# Plätze (Variationen) mit gehaltener Melodie je Stil: Intro 0, Break 3, Haupt 2 = 4, Voll 2 = 6, Voll 3 = 7, Aufbau/Schwebe 9, Outro 11
GEHALTEN_PLAETZE = {"Ambient-Techno": (0, 3, 9, 11, 4), "Downtempo": (3, 9, 11, 7), "Dub-Techno": (0, 3, 9, 11), "Dub": (9, 11),
                    "Psytrance": (3,), "Dark Psy": (3,), "Hi-Tech": (3,), "Psy-Bounce": (3,), "Psycore": (3,),
                    "Synthwave": (6, 3, 0), "Darkwave": (3, 0)}
GEHALTEN_SONST = (3,)                                        # alle anderen: der Break, wenn dort eine Melodie spielt (nicht immer)
# wo die Variation keine Melodie hat, singt dort das Motiv des vollen Teils gehalten (Breakdown, Outro der ruhigen Stile)
GEHALTEN_DAZU = {"Ambient-Techno": (3, 11), "Downtempo": (3, 11), "Dub-Techno": (3, 11), "Synthwave": (3,), "Darkwave": (3,)}


def _gehalten(p, stil, r):
    sp_ = p["spuren"]
    synth = sp_[5]["p"].get("typ", 0) >= 0.5
    st = SKALEN.get(p.get("skala"), SKALEN["Moll"])
    akkord = sorted({0, st[2 % len(st)] % 12, st[4 % len(st)] % 12})
    offen = sorted({st[4 % len(st)] % 12, st[1 % len(st)] % 12})
    zu = sorted({0, st[2 % len(st)] % 12})
    plaetze = GEHALTEN_PLAETZE.get(stil)
    if plaetze is None:
        plaetze = GEHALTEN_SONST if r.random() < 0.6 else ()
    if STILE.get(stil, {}).get("hiphop", 0) in (2, 3):
        plaetze = ()                                            # Dubstep/Glitch-Hop: Spur 6 ist der Wobble-Bass
    gleiten = synth and stil not in ("Techno",)                 # (Techno kennt keine gleitenden Töne – das ist Acid)
    erledigt = []
    for nr in plaetze:
        mu = p["muster"][nr]
        if mu["len"] != 32:
            continue
        t = {k: s for k, s in enumerate(mu["spuren"][5][:32]) if s}
        if len(t) < 2 and nr in GEHALTEN_DAZU.get(stil, ()):
            ref = {k: s for k, s in enumerate(p["muster"][2]["spuren"][5][:32]) if s}
            if len(ref) >= 3:
                t = {k: [max(50, s[0] - 10)] + list(s[1:]) for k, s in ref.items()}
        if len(t) < 2 or sum(s[2] for s in t.values()) / len(t) >= 6:
            continue                                            # keine Melodie hier – oder sie liegt schon lang
        vorher = json.loads(json.dumps(mu))
        vel = int(min(104, max(70, sum(s[0] for s in t.values()) / len(t))))
        ks = sorted(t)
        # die Vorlage, deren Einsätze am besten zu den Einsätzen des Motivs passen (die gehaltene Melodie bleibt dem Motiv verwandt)
        eigen = []                                              # die Einsätze des Motivs selbst, jeder Ton mindestens zwei Schläge lang
        for k in ks:
            if not eigen or k - eigen[-1] >= 8:
                eigen.append(k)
        vorlagen = list(GEHALTEN_VORLAGEN)
        if len(eigen) >= 2 and 32 - eigen[-1] >= 4:
            vorlagen.append([(k, (eigen[i + 1] if i + 1 < len(eigen) else 32) - k) for i, k in enumerate(eigen)])
        guete = sorted(vorlagen, key=lambda v: (-len({k0 for k0, _ in v} & set(ks)) / len({k0 for k0, _ in v} | set(ks)), r.random()))
        vorlage = r.choice(guete[:2])
        neu = {}
        letzt = None
        frage = max(i for i, (k0, _) in enumerate(vorlage) if k0 < 16)
        for i, (k0, ln) in enumerate(vorlage):
            quelle = max((k for k in ks if k <= k0), default=ks[0])
            n = t[quelle][1]
            ziel = akkord
            if i == len(vorlage) - 1:
                ziel = zu                                       # schließt auf Grundton oder Terz
            elif i == frage:
                ziel = offen                                    # der letzte Ton des ersten Takts bleibt offen
            n = _ton_naechst(n, ziel, letzt)
            neu[k0] = [vel - (0 if i == 0 else 4), n, ln, 100, 1, 1 if (gleiten and i > 0) else 0, 0]
            letzt = n
        mu["spuren"][5] = [None] * len(mu["spuren"][5])
        for k, s in neu.items():
            mu["spuren"][5][k] = s
        # Gegenmelodie aus kurzen Tönen darunter (nur wo Spur 7 kurze Stabs spielt – nie im Skank, nie in einer Fläche)
        t6 = {k: s for k, s in enumerate(mu["spuren"][6][:32]) if s}
        if t6 and sum(s[2] for s in t6.values()) / len(t6) <= 3 and STILE.get(stil, {}).get("ruhig", 0) < 2 and r.random() < 0.5:
            lage = int(round(sum(s[1] for s in t6.values()) / len(t6)))
            mitte = sum(s[1] for s in neu.values()) / len(neu)
            if lage > mitte - 5:
                lage -= 12                                      # darunter
            pos = [k for k in (2, 6, 11, 14, 18, 22, 27, 30) if k not in neu]
            pos = sorted(r.sample(pos, min(len(pos), r.choice([4, 5, 6]))))
            v6 = int(min(96, max(56, sum(s[0] for s in t6.values()) / len(t6) - 6)))
            mu["spuren"][6] = [None] * len(mu["spuren"][6])
            vor = None
            for k in pos:
                quelle = max((x for x in neu if x <= k), default=min(neu))
                n6 = _ton_naechst(lage + (neu[quelle][1] - int(mitte)) // 2, akkord, vor)
                mu["spuren"][6][k] = [v6, n6, 1, 100, 1, 0, 0]
                vor = n6
        if synth:                                               # längerer Ausklang, Filter öffnet langsam, gebunden gleiten
            au = mu.setdefault("auto", {})
            rel = round(max(float(sp_[5]["p"].get("rel", 0.1)), r.choice([0.55, 0.62, 0.7])), 2)
            au["p:5:rel"] = {str(i): rel for i in range(32)}
            fan = r.choice([0.5, 0.6, 0.7])
            au["p:5:fan"] = {str(i): fan for i in range(32)}
            if gleiten:
                gl = round(max(float(sp_[5]["p"].get("glide", 0)), r.choice([0.25, 0.32, 0.4])), 2)
                au["p:5:glide"] = {str(i): gl for i in range(32)}
        if not _einzigartig(p, nr):
            p["muster"][nr] = vorher
            continue
        erledigt.append(nr)
    p["gehalten"] = erledigt


def _gehalten_binden(p, stil):
    """Nach dem Teilen an den Akkordgrenzen: die neu angeschlagenen Stücke eines gehaltenen Tons gleiten gebunden weiter (Synth)."""
    if p["spuren"][5]["p"].get("typ", 0) < 0.5 or stil == "Techno":
        return
    for nr in p.get("gehalten") or []:
        sp = p["muster"][nr]["spuren"][5]
        ks = [k for k in range(p["muster"][nr]["tlen"][5] or 32) if sp[k]]
        for k in ks[1:]:
            sp[k][5] = 1


def stil_finden(name):
    """Einen Stil-Namen auflösen, auch in der Schreibweise der Werkzeuge („dark-psy", „ambient_techno", „HI-TECH"). → Name oder None.

    Grund (ab 1.97): `erzeugen` nahm bis dahin für jeden unbekannten Namen still „Tekk". Die Hörproben-Werkzeuge schreiben
    ihre Dateinamen klein und mit Bindestrich und gaben genau diese Namen wieder herein – damit kamen für „dark-psy" und
    „psycore" in Wahrheit drei Tekk-Würfe heraus, ohne dass es irgendwo aufgefallen wäre. Still falsch ist schlimmer als laut
    kaputt: Jetzt findet die Auflösung diese Schreibweisen, und wer wirklich Unsinn hineingibt, bekommt None."""
    if name in STILE:
        return name
    def _flach(x):
        x = str(x).strip().lower().replace("-", " ").replace("_", " ")
        for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
            x = x.replace(a, b)
        return " ".join(x.split())
    ziel = _flach(name)
    for s_ in STILE:
        if _flach(s_) == ziel:
            return s_
    return None


def leiter_finden(name):
    """Einen Leiter-Namen auflösen, auch klein geschrieben („moll", „HARMONISCH"). → Name oder None. (ab 1.97, wie `stil_finden`)"""
    if name in SKALEN:
        return name
    ziel = " ".join(str(name).strip().lower().replace("-", " ").replace("_", " ").split())
    for s_ in SKALEN:
        if " ".join(str(s_).strip().lower().replace("-", " ").replace("_", " ").split()) == ziel:
            return s_
    return None


def erzeugen(stil="Tekk", saat=None, grundton=None, skala=None, projekt=None, art="Klassisch", bau=None, form=None, bpm=None, charakter=None, nur_klaenge=False):
    # nur_klaenge (ab 1.106): die Klänge stehen fest, Bögen, Verlauf und Extra-Spuren bleiben weg – für „kommt nie wieder“, wo nur
    # ein Ersatzklang gesucht wird (bis zu acht ganze Lieder zu komponieren hielt dort die Oberfläche sekundenlang an)
    stil = stil_finden(stil) or "Tekk"
    if stil == "Dub" and dub is None:
        stil = "Dub-Techno"
    if art not in ARTEN or art == "Gemischt":
        art = art_waehlen(stil=stil) if art == "Gemischt" else "Klassisch"
    saat = random.randrange(1, 10 ** 6) if saat is None else int(saat)
    r = random.Random(f"{stil}/{saat}" + ("" if art == "Klassisch" else "/" + art))
    alt = projekt
    p = neues_projekt()
    p["stil"], p["saat"], p["art"] = stil, saat, art
    p["grundton"] = (alt["grundton"] if alt else r.choice([0, 2, 4, 5, 7, 9])) if grundton is None else grundton
    # Track-Charakter (ab 1.59): die Persönlichkeit dieses Wurfs – eigener Würfel, nicht derselbe wie in den letzten Würfen.
    # Er steht seit 1.66 vor der Tonleiter, denn er zieht an ihrer Wahl (regler „leiter_dunkel“).
    ch_zuletzt = [c_ for c_ in ((alt.get("charaktere_zuletzt") or []) + [alt.get("charakter")] if alt else []) if isinstance(c_, str) and c_][-2:]
    if not ch_zuletzt and gedaechtnis is not None:           # kein Vorgänger-Projekt (Neustart, Handy): das Gedächtnis weiß es trotzdem
        try:
            ch_zuletzt = [c_ for c_ in gedaechtnis.charaktere(stil, 2) if c_]
        except Exception:
            ch_zuletzt = []
    # charakter: ausdrücklich vorgegeben (Tests, Hörproben) – sonst gewürfelt
    p["charakter"] = charakter if charakter in ch_mod.CHARAKTERE else ch_mod.waehlen(random.Random(f"{stil}/{saat}/charakter"), stil, ch_zuletzt)
    p["charaktere_zuletzt"] = ch_zuletzt
    reg = ch_mod.fuer(p)
    # Der Grundton bleibt (Handpan!) – nur der Modus darüber wird gewürfelt, aus der Gewichtstabelle des Stils, gezogen vom
    # Charakter. Eigener Würfel (wie Charakter, Liedform und Groove): alles andere am Wurf bleibt dadurch Wert für Wert, wie es
    # in 1.65 war, solange dieselbe Leiter herauskommt.
    if skala is None:
        _leiter_alt_ziehen(r, stil, art)                     # (nur damit der Würfel r danach genauso weiterrollt wie bisher)
        p["skala"] = leiter_wuerfeln(random.Random(f"{stil}/{saat}/leiter" + ("" if art == "Klassisch" else "/" + art)), stil, art, reg)
    else:
        # Eine Leiter, die es nicht gibt, hat bis 1.96 mitten im Wurf einen KeyError geworfen (`SKALEN[skala]`) – und damit
        # den ganzen Wurf. Jetzt wird sie wie der Stil aufgelöst (auch „harmonisch", „DORISCH"), und bleibt sie unbekannt,
        # würfelt der Wurf seine Leiter selbst, statt abzustürzen.
        p["skala"] = leiter_finden(skala) or leiter_wuerfeln(
            random.Random(f"{stil}/{saat}/leiter" + ("" if art == "Klassisch" else "/" + art)), stil, art, reg)
    d = STILE[stil]
    lo, hi = d["bpm"]
    spanne = {"Verträumt": (lo, lo + (hi - lo) // 3), "Wild": (hi - (hi - lo) // 3, hi)}.get(art, (lo, hi))
    if spanne == (lo, hi) and abs(reg["tempo"]) > 0.05:      # der Charakter wählt, wo in der Spanne des Stils (wild oben, ruhig unten)
        t_ = reg["tempo"]
        spanne = (lo + int(round((hi - lo) * 0.45 * max(0.0, t_))), hi - int(round((hi - lo) * 0.45 * max(0.0, -t_))))
        spanne = (min(spanne[0], hi), max(spanne[1], spanne[0]))
    p["g"] = dict(G_STANDARD)
    p["g"].update(bpm=r.randint(*spanne), swing=d["swing"], rev_size=0.45 + 0.5 * d["hall"], drive=d["zerre"] * 0.5,
                  dly_time=r.choice([3, 3, 2, 4]))
    hh = d.get("hiphop", 0)
    if hh:                                             # Hip-Hop: erst die Spielart, sie bestimmt Tempo und Swing
        rh = random.Random(f"{stil}/{saat}/spielart")
        p["hiphop_art"] = BASSMUSIK.get(hh) or rh.choices([a_ for a_, _ in HIPHOP_ARTEN], [w_ for _, w_ in HIPHOP_ARTEN])[0]
        tempo, sw = {"Boom Bap": ((86, 96), (0.13, 0.2)), "Lo-Fi": ((72, 88), (0.18, 0.25)), "Trap": ((134, 150), (0.0, 0.03)),
                     "Dubstep": ((138, 142), (0.0, 0.0)), "Glitch-Hop": ((100, 112), (0.04, 0.12))}[p["hiphop_art"]]
        if art == "Verträumt":
            tempo = (tempo[0], (tempo[0] + tempo[1]) // 2)
        p["g"].update(bpm=rh.randint(*tempo), swing=round(rh.uniform(*sw), 3))
    if stil == "Dub":                                  # Dub (1.35): Spielart, Tempo, Swing und der Riddim stehen vor den Klängen fest
        p["spielart"], tempo_, swing_ = dub.anlage(stil, saat, art)
        p["g"].update(bpm=tempo_, swing=swing_)
        p["riddim"] = random.Random(f"{stil}/{saat}/riddim").choice(dub.riddims_fuer(p["spielart"], p["skala"]))["name"]
    natur = float(p["g"]["bpm"])                       # das Tempo, das der Stil selbst gewürfelt hätte
    if bpm:                                            # Tempo-Ziel: ab hier wird für dieses Tempo gerechnet (Liedlänge, Dichte, Akkordwechsel)
        p["g"]["bpm"] = max(40, min(300, int(round(float(bpm)))))
    if alt:                                            # Eingang und MIDI-Kanäle gehören zum Aufbau, nicht zum Track
        for k in ("in_gain", "in_dly", "in_rev", "in_tune", "vol"):
            p["g"][k] = alt["g"].get(k, p["g"][k])
    _klaenge(r, p, stil)
    _stimmen_klaenge(p, stil, random.Random(f"{stil}/{saat}/stimmen"))
    if alt:
        for i in range(NT):
            p["spuren"][i]["p"]["midich"] = alt["spuren"][i]["p"].get("midich", 0)
    sk = p["skala"]
    # Akkordfolge: die Muster stehen auf dem Grundton, die Folge schiebt Bass, Acid und Stabs Takt für Takt weiter
    st_ = SKALEN[sk]
    vorlagen = [[0, 0, 5, 6], [0, 0, 3, 2], [0, 3, 0, 4], [0, 5, 3, 4], [0, 0, 0, 6], [0, 2, 0, 5], [0, 0, 5, 3], [0, 6, 5, 6],
                [0, 5, 6, 4], [0, 3, 5, 4], [0, 0, 2, 3], [0, 6, 3, 4], [0, 4, 5, 3], [0, 0, 6, 5], [0, 2, 3, 0], [0, 0, 0, 0]]
    grade = r.choice(vorlagen)
    ra = random.Random(f"{stil}/{saat}/akkordfolge")         # genretypische Folgen (eigener Würfel – der Rest des Wurfs bleibt)
    typisch = None
    if d.get("psy") and sk in ("Phrygisch", "Hijaz"):        # Psy: die kleine Sekunde (bII) reibt am Grundton – der dunkle Sog
        typisch = [[0, 0, 1, 0], [0, 0, 0, 1], [0, 1, 0, 6], [0, 6, 1, 0], [0, 0, 6, 1], [0, 5, 1, 0]]
    elif d.get("psy") and sk == "Harmonisch":                # harmonisch Moll: die Dur-Dominante (V) zieht zurück zum Grundton
        typisch = [[0, 0, 4, 4], [0, 5, 4, 0], [0, 3, 4, 0], [0, 0, 5, 4]]
    elif d.get("welle") and sk in ("Moll", "Dorisch", "Phrygisch", "Harmonisch"):   # Synthwave/Darkwave: i–VI–III–VII und Verwandte
        typisch = [[0, 5, 2, 6], [0, 5, 6, 6], [0, 3, 5, 6], [0, 5, 3, 6], [0, 6, 5, 6], [0, 5, 2, 4]]
    elif d.get("welle") and sk == "Dur":                     # Dur-Synthwave: I–V–vi–IV
        typisch = [[0, 4, 5, 3], [0, 5, 3, 4], [0, 3, 5, 4]]
    elif stil == "Dub":                                      # Dub: ein, zwei Akkorde, die lange liegen – i–iv, i–VII, i–v
        typisch = {"Dorisch": [[0, 3, 0, 3], [0, 0, 3, 3], [0, 0, 0, 3]], "Phrygisch": [[0, 1, 0, 1], [0, 0, 1, 1], [0, 0, 6, 0]]}.get(
            sk, [[0, 0, 3, 3], [0, 0, 6, 6], [0, 6, 0, 6], [0, 3, 0, 3], [0, 0, 0, 0], [0, 0, 4, 4], [0, 5, 6, 0]])
    elif d.get("ruhig") and sk == "Dorisch":                 # Dorisch: i–IV, das helle Licht der Sexte
        typisch = [[0, 3, 0, 3], [0, 0, 3, 3], [0, 3, 6, 0]]
    elif d.get("ruhig") and sk in ("Moll", "Dur", "Mixolydisch"):   # Downtempo: weite Wege, die sich Zeit lassen
        typisch = [[0, 5, 3, 4], [0, 3, 5, 4], [0, 5, 2, 6], [0, 2, 3, 4]]
    if typisch and ra.random() < 0.7:
        grade = ra.choice(typisch)
    if hh == 1:
        zweit = {"Dorisch": 4, "Dur": 3, "Mixolydisch": 3}.get(sk, 3)                       # die Stufe, auf der derselbe Akkord-Typ passt
        grade = r.choice([[0, 0, zweit, zweit], [0, zweit, 0, zweit], [0, 0, 0, 0], [0, 0, 0, zweit], [0, 0, zweit, 0]])
    elif hh:                                           # Bassmusik: Moll-Folgen, die nach unten ziehen (i – VI – VII, i – iv …)
        grade = r.choice([[0, 0, 5, 6], [0, 5, 3, 6], [0, 0, 5, 4], [0, 3, 5, 6], [0, 0, 0, 5], [0, 0, 1, 0] if sk == "Phrygisch" else [0, 0, 5, 5]])
    p["akkorde"] = {"stufen": [(_grad(sk, d_ % len(st_)) - (12 if d_ % len(st_) >= 4 else 0)) for d_ in grade] + [0] * 4, "n": 4,
                    "schritte": 32 if d.get("psy") or d.get("ruhig") or d.get("hiphop") or stil == "Ambient-Techno" else 16}
    if stil == "Dub":                                  # der Riddim bringt seine Akkorde mit (je Takt einer, die Folge ist ein Muster lang)
        p["akkorde"] = dub.akkorde(next(x for x in dub.RIDDIMS if x["name"] == p["riddim"]), sk)
    _folge(r, sk)
    folge = [0] * 8
    p["folge"] = list(folge)
    for i_ in (4, 5, 6):
        if p["spuren"][i_]["p"]["typ"] >= 0.5:        # Synths folgen immer; Samples nur, wenn sie gestimmt werden konnten
            p["spuren"][i_]["p"]["folgt"] = 1
        p["spuren"][i_]["p"]["keyref"] = p["grundton"]
    teile = {0: kick(r, stil), 1: snare(r, d["snare"]), 2: hat(r, d["hat"]), 3: offen(r, d["hat"]),
             4: bass(r, d["bass"], sk, folge, d.get("bass_formen")), 5: acid(r, sk, 0.4 + 0.4 * d["acid"], eingaengig=stil in EINGAENGIG), 6: stab(r, sk, folge, stil), 7: fx(r)}
    ruhig = d.get("ruhig", 0)
    if ruhig:
        teile[5], teile[6], teile[7] = melodie(r, sk, 0.3 + 0.4 * d["acid"]), stab_ruhig(r, ruhig), fx_ruhig(r)
        teile[3] = {i: schritt(vel=r.choice([60, 72, 84]), prob=r.choice([100, 80, 60])) for i in range(L) if euklid(r.choice([3, 4, 5]), 16, r.randint(0, 7))[i % 16] and i % 4}
    welle = d.get("welle", 0)
    if welle:
        teile[5] = arpeggio(r, sk, r.choice([0.9, 0.9, 0.5])) if welle == 1 else darkwave_hook(r, sk)
        teile[6] = flaeche_form(r, 0.4)
        absteigend = [7, 4, 0, -5]                                   # Tom-Lauf ins nächste Muster, nicht jedes Mal
        teile[3] = {28 + i_: schritt(vel=104 - 4 * i_, note=absteigend[i_], prob=55) for i_ in range(4)}
        if r.random() < 0.5:
            teile[3][14] = schritt(vel=88, note=4, prob=50)
        teile[7] = {0: schritt(vel=88, prob=30)}
    if hh:
        hart = p["hiphop_art"]
        tr_ = hiphop_trommeln(r, hart)
        teile[0], teile[1], teile[2], teile[3] = tr_["kick"], tr_["snare"], tr_["hat"], tr_["offen"]
        teile[4] = hiphop_bass(r, hart, sk, teile[0])
        teile[5] = bass_melodie(r, hart, sk) if hart in BASSMUSIK.values() else (
            trap_melodie(r, sk) if hart == "Trap" else melodie(r, sk, 0.45 if hart == "Boom Bap" else 0.3))
        teile[6] = hiphop_akkorde(r, hart)
        teile[7] = {0: schritt(vel=80, prob=40)} if hart != "Lo-Fi" else {0: schritt(vel=76)}
        if hart == "Glitch-Hop":                       # Stotter-Effekt am Ende der Takte
            teile[7] = {14: schritt(vel=90, prob=45, ratch=r.choice([2, 3])), 30: schritt(vel=96, prob=70, ratch=r.choice([3, 4]))}
    # lange Effekte (Becken, Regen, Aufbauten, Sirenen) nur ab und zu – nicht in jeder Runde
    fx_k = p["spuren"][7].get("eigen") or (klang.NAMEN[int(p["spuren"][7]["p"]["sample"])] if p["spuren"][7]["p"]["typ"] < 0.5 else "")
    fx_m = klang.merkmal(fx_k) or {}
    if fx_m.get("lang", 0) >= 1.0 and not d.get("psy"):
        teile[7] = {0: schritt(vel=84, prob=20 if klang.rauschig(fx_k) else 35)}
    instr5 = p["spuren"][5]["p"]["typ"] < 0.5 and not ruhig and not hh and not p.get("_chop")        # ein Instrument statt der Acid-Linie: singen statt zwitschern
    if instr5:
        teile[5] = melodie(r, sk, 0.25 if stil == "Ambient-Techno" else {"Verträumt": 0.3, "Wild": 0.9}.get(art, 0.6))
    flaeche = p.pop("_flaeche", False)
    if flaeche and not ruhig and not hh:
        teile[6] = flaeche_form(r, 0.3 if art in ("Verträumt", "Dunkel") else 0.7)
    if d.get("psy"):
        teile[3] = {i: schritt(vel=r.choice([70, 84, 100]), prob=r.choice([100, 100, 75])) for i in range(L) if euklid(r.choice([5, 7]), 16, r.randint(0, 5))[i % 16] and i % 4}
        teile[7] = {pos: schritt(vel=r.choice([80, 96, 110]), note=r.choice([0, 0, 0, _grad(sk, 2), _grad(sk, 4), _grad(sk, 4) - 12, 12]), prob=r.choice([100, 80, 60]))
                    for pos in r.sample([3, 6, 10, 13, 14, 19, 22, 27, 30], 3 + d["psy"])}
        if d["psy"] >= 2:
            teile[6] = {0: schritt(vel=96)}
        if d["psy"] == 2:
            # Dark Psy, wie es gebaut wird: die Effekt-Schläge sitzen am Ende der Phrase (letzte Viertel jedes Takts), nicht irgendwo;
            # die Fläche rückt im zweiten Takt manchmal einen Halbton – diese Reibung ist der dunkle Ton des Stils
            teile[7] = {pos: schritt(vel=r.choice([84, 96, 110]), note=r.choice([0, 0, 0, 1, -2, 12]), prob=r.choice([100, 85, 65]))
                        for pos in sorted(r.sample([12, 14, 28, 30, 31], 3) + r.sample([6, 22, 27], 1))}
            if r.random() < 0.5:
                teile[6][16] = schritt(vel=88, note=r.choice([1, 1, -2, 0]))
        if d["psy"] == 3:                              # Hi-Tech: Kick mit Vorschlag, Lead stottert und springt, Effekte wirbeln
            teile[0] = {i: schritt(vel=120 if i % 4 == 0 else 96) for i in range(L) if i % 4 == 0 or (i % 16 in (14,) and r.random() < 0.7)}
            if not instr5:
                for i, s_ in teile[5].items():
                    w = r.random()
                    if w < 0.22:
                        s_[4] = r.choice([2, 2, 3])                # Wirbel
                    elif w < 0.4:
                        s_[1] += r.choice([12, 12, -12])           # Oktavsprung
            for s_ in teile[7].values():
                if r.random() < 0.4:
                    s_[4] = r.choice([2, 3, 4])
        if d["psy"] == 4:                              # Psycore: gerade Kick ohne Gnade, darüber rasende Melodien, Reibung und Lärm
            teile[0] = {i: schritt(vel=124) for i in range(L) if i % 4 == 0}
            teile[5] = tragend(r, sk)                              # die Melodie trägt – auch wenn ein Instrument sie spielt
            teile[3] = {i: schritt(vel=r.choice([64, 76, 88]), prob=r.choice([100, 80, 60])) for i in range(L) if euklid(r.choice([3, 5]), 16, r.randint(0, 5))[i % 16] and i % 4}
            teile[6] = {0: schritt(vel=96)}
            teile[7] = {pos: schritt(vel=r.choice([80, 92]), note=r.choice([0, 0, -5, 7]), prob=r.choice([100, 70, 50])) for pos in r.sample([6, 14, 22, 27, 30], 2)}
    dub_t = None
    if stil == "Dub":                                  # Dub: der Riddim aus der Sammlung (dub.py) – Trommeln, Bass, Skank, Bubble oder Handtrommel
        rd = random.Random(f"{stil}/{saat}/riddim-teile")
        dub_rd = next(x for x in dub.RIDDIMS if x["name"] == p["riddim"])
        dub_t = dub.teile(rd, dub_rd, p["spielart"], sk, p.pop("_dub_bubble", False))
        teile = {0: dub_t["kick"], 1: dub_t["rim"], 2: dub_t["hat"], 3: dub_t["drei"], 4: dub_t["bass"], 5: {0: schritt(vel=100, laenge=3)},
                 6: {k_: schritt(vel=v_[0], laenge=v_[1]) for k_, v_ in dub_t["skank"].items()}, 7: {}}
        for i_ in (4, 6):
            p["spuren"][i_]["p"]["folgt"] = 2
    kick2 = dict(teile[0])
    kick2.pop(L - 2, None)
    # ---- zwölf Muster aus demselben Stoff: vier Grundmuster und acht Variationen; die Reihe D bleibt frei ----
    snare_art = "back" if d["snare"] == "rim" else d["snare"]
    kick_b, snare_b, hat_b = kick(r, stil), snare(r, snare_art), hat(r, "16" if d["hat"] != "16" else "off")
    offen_b = offen(r, "x")
    bass_b = bass(r, {"huepf": "off", "off": "huepf", "roll": "roll", "tief": "tief"}.get(d["bass"], d["bass"]), sk, [x for x in folge[:4]] + [folge[6]] * 2 + folge[6:],
                  d.get("bass_formen"))
    acid_b, acid_c = acid(r, sk, 0.5 + 0.3 * d["acid"], eingaengig=stil in EINGAENGIG), acid(r, sk, 0.75, eingaengig=stil in EINGAENGIG)
    stab_b = stab(r, sk, folge, stil)
    if instr5:
        acid_b, acid_c = (melodie(r, sk, 0.35), melodie(r, sk, 0.5)) if stil == "Ambient-Techno" else (melodie(r, sk, 0.5), melodie(r, sk, 0.85))
    if flaeche and not ruhig:
        stab_b = {0: schritt(vel=84, laenge=30)}
    break_mel = None
    gipfel_mel = None
    if d.get("psy") == 4:                              # drei tragende Melodien (Frage, Antwort, bewegter), eine weite für den Break –
        acid_b, acid_c, break_mel = tragend(r, sk, lage=1), tragend(r, sk, ruhe=0.0), core_melodie(r, sk, "weit")
        if not instr5:                                 # … und nur der Gipfel rast (ein dichter Lauf)
            gipfel_mel = core_melodie(r, sk, r.choice(["lauf", "bogen"]))
    if welle:
        acid_b = arpeggio(r, sk, 0.5 if welle == 1 else 0.4) if welle == 1 else darkwave_kalt(r, sk)
        acid_c = arpeggio(r, sk, 0.9) if welle == 1 else darkwave_hook(r, sk, hoch=True)
        stab_b = {0: schritt(vel=84, laenge=7), 8: schritt(vel=80, laenge=7), 16: schritt(vel=84, laenge=7), 24: schritt(vel=80, laenge=7)}
        offen_b = {28 + i_: schritt(vel=108 - 4 * i_, note=[7, 4, 0, -5][i_]) for i_ in range(4)}
    if hh:
        kick_b, snare_b, hat_b, offen_b = tr_["kick_b"], tr_["snare_b"], tr_["hat_b"], tr_["offen_b"]
        bass_b = hiphop_bass(r, hart, sk, kick_b)
        if hart in BASSMUSIK.values():
            acid_b, acid_c = bass_melodie(r, hart, sk), bass_melodie(r, hart, sk, dicht=True)
        else:
            acid_b, acid_c = ((trap_melodie(r, sk), trap_melodie(r, sk)) if hart == "Trap" else (melodie(r, sk, 0.4), melodie(r, sk, 0.6)))
        stab_b = hiphop_akkorde(r, hart)
    if ruhig:
        acid_b, acid_c, stab_b = melodie(r, sk, 0.5), melodie(r, sk, 0.8), stab_ruhig(r, ruhig)
        snare_b, hat_b = snare(r, d["snare"]), hat(r, "off" if d["hat"] == "locker" else "locker")
        bass_b = bass(r, d["bass"], sk, folge)
    if p.pop("_chop", False):                          # Vocal-Chop statt Melodie: drei verschiedene Figuren für Haupt, Voll und Gipfel
        rc = random.Random(f"{stil}/{saat}/chop")
        teile[5], acid_b, acid_c = vocal_chop(rc, sk), vocal_chop(rc, sk), vocal_chop(rc, sk)
    halb = {k: v for k, v in teile[1].items() if k % 8 == 4}
    # ab 1.93: Der Aufbau ist vier Takte lang (LA). Die Wirbel wachsen über die ganze Länge – Anschlag steigt, die Dichte geht
    # von jedem vierten über jeden zweiten auf jeden Schritt, die Ratschen kommen zum Schluss. Mit TM_AUFBAU_VIER=0
    # steht darunter der Wortlaut von 1.92, Wert für Wert – so lässt sich der Beleg führen.
    _la = LA if vier_takte(stil) else L
    # Über vier Takte kämen mit dem alten Raster doppelt so viele Schläge zusammen wie über zwei – gemessen lag der Aufbau
    # dann über dem Drop (tests/liedteil_test.py: Tekk Saat 21 +0,72 LU). Darum fängt der Wirbel eine Stufe dünner und leiser
    # an: erstes Viertel jeder achte Schritt, dann jeder vierte, dann jeder zweite, zuletzt jeder.
    # Der Wirbel liegt von Anfang an auf jedem zweiten Schritt und geht in der zweiten Hälfte auf jeden – gesteigert wird
    # über den **Anschlag** (46 → 122) und die Ratschen am Schluss, nicht über die Dichte. Grund: Ein Aufbau, der mit zwei
    # Schlägen im Takt anfängt, ist dünner als der Groove davor, und dann fällt der Teil in seiner Mitte ab, statt zu steigen
    # (tests/lied_test.py, Glitch-Hop „Einbruch“: 14,2 → 17,4 → 7,9 → 14,3). Dichte trägt die Kurve, Anschlag die Spannung.
    if vier_takte(stil):
        # Dichte wie in 1.92, nur über vier Takte gezogen: erst jeder vierte Schritt, ab der Hälfte jeder zweite, im letzten
        # Viertel jeder. So trägt der Wirbel je Takt etwa so viele Schläge wie früher (rund zehn) – mit „jeder zweite von
        # Anfang an“ waren es fast fünfzig im Muster, und im fertigen Ton lag das Präsenz-Band über dem Korridor des Genres
        # (tests/abgleich_test.py, Dubstep Saat 27: −13,4 dB statt höchstens −14,75). Gesteigert wird über Anschlag und
        # Ratschen, nicht über eine Dichte, die den Drop überholt.
        wirbel = {i: schritt(vel=int(46 + 76 * i / float(_la - 1)), ratch=2 if i >= _la - 4 else 1)
                  for i in range(_la) if i >= _la * 3 // 4 or (i >= _la // 2 and i % 2 == 0) or i % 4 == 0}
        wirbel2 = {i: schritt(vel=min(124, int(66 + 58 * i / float(_la - 1))),
                              ratch=1 if i < _la // 2 else (2 if i < _la * 13 // 16 else 3))
                   for i in range(_la - 2) if i >= _la // 4 or i % 2 == 0}
    else:                                              # genau die zwei Takte von 1.92 – Wert für Wert (für den Beleg)
        wirbel = {i: schritt(vel=58 + i * 2, ratch=2 if i >= 28 else 1) for i in range(L) if i >= 24 or (i >= 16 and i % 2 == 0) or i % 4 == 0}
        wirbel2 = {i: schritt(vel=min(124, 66 + i * 2), ratch=1 if i < 16 else (2 if i < 26 else 3)) for i in range(L - 2) if i >= 8 or i % 2 == 0}

    def _lang(d, bis=None):
        """Ein Zwei-Takt-Bett auf vier Takte bringen: dieselben Schläge noch einmal (ab 1.93)."""
        if not vier_takte(stil):
            return d
        raus = dict(d)
        for k, v in d.items():
            if k < L and (bis is None or k + L < bis):
                raus[k + L] = v
        return raus

    def _lang_duenn(d, bis=None):
        """Wie `_lang`, aber die ersten zwei Takte nur halb besetzt: Der Aufbau fängt dünn an und füllt sich (ab 1.93).

        Gemessen an den Hi-Hats: Über vier volle Takte trägt der Aufbau doppelt so viel Präsenz wie früher über zwei, und im
        fertigen Ton lag das Präsenz-Band dann über dem Korridor des Genres (tests/abgleich_test.py, Dubstep Saat 27:
        −13,4 dB statt höchstens −14,75). Halb besetzt im ersten Teil klingt zudem richtiger: ein Aufbau dünnt aus und
        verdichtet sich, er läuft nicht von Anfang an voll."""
        voll = _lang(d, bis)
        if not vier_takte(stil):
            return voll
        ks = sorted(voll)
        # Erste Hälfte: jeder zweite Schlag weg. Zweite Hälfte: jeder vierte. Im Aufbau fällt die Kick weg, und ohne tiefes
        # Fundament trägt alles, was übrig bleibt, das Präsenz-Band allein – über vier Takte doppelt so lang wie früher über
        # zwei (tests/abgleich_test.py, Dubstep Saat 27). Die Eins und die Mitte jedes Takts bleiben immer stehen.
        weg = {k for i, k in enumerate(ks)
               if k % 16 not in (0, 8) and ((k < L and i % 2 == 1) or (k >= L and i % 4 == 3))}
        return {k: v for k, v in voll.items() if k not in weg}
    gipfel_kick = dict(teile[0])
    gipfel_kick.update({L - 3: schritt(vel=92), L - 1: schritt(vel=104)})
    hoch = {k: v[:1] + [v[1] + 12] + v[2:] for k, v in acid_c.items()} if not (ruhig or instr5 or welle or hh) else acid_c
    if gipfel_mel is not None:
        hoch = gipfel_mel
    mit_stab = teile[6] if d["stab"] >= 0.4 or d.get("psy", 0) >= 2 else {}
    # Abwandlungen von Bass und Stabs für einzelne Variationen (eigener Würfel: die übrigen Muster bleiben, wie sie waren)
    r2 = random.Random(f"{stil}/{saat}/abwandlung")
    bass_i, bass_h2, bass_v2, bass_g = bass_luft(teile[4]), bass_sprung(r2, teile[4]), bass_wende(r2, teile[4], 0), bass_wende(r2, teile[4], 2)
    stab_l, stab_a = stab_luft(teile[6]), stab_antwort(r2, teile[6])
    plan = [
        ("Intro", {2: teile[2], 3: teile[3], 4: bass_i, 6: stab_l if d["stab"] > 0.5 else {}}),
        ("Haupt", {0: kick2, 1: teile[1], 2: teile[2], 3: teile[3], 4: teile[4], 6: mit_stab, 7: teile[7]}),
        ("Voll", {0: teile[0], 1: teile[1], 2: teile[2], 3: teile[3], 4: teile[4], 5: teile[5], 6: teile[6], 7: teile[7]}),
        ("Break", {1: halb, 3: teile[3], 5: break_mel if break_mel is not None else (teile[5] if d["acid"] >= 0.5 else {}), 6: teile[6], 7: {0: schritt(vel=100)}}),
        ("Haupt 2", {0: kick_b, 1: teile[1], 2: hat_b, 3: offen_b, 4: bass_h2, 6: stab_b, 7: teile[7]}),
        ("Haupt 3", {0: kick2, 1: snare_b, 2: teile[2], 3: teile[3], 4: bass_b, 5: {k: v for k, v in teile[5].items() if k < 16}, 7: teile[7]}),
        ("Voll 2", {0: teile[0], 1: teile[1], 2: hat_b, 3: teile[3], 4: bass_v2, 5: acid_b, 6: stab_a, 7: teile[7]}),
        ("Voll 3", {0: kick_b, 1: snare_b, 2: teile[2], 3: offen_b, 4: bass_b, 5: acid_c, 6: stab_b, 7: teile[7]}),
        ("Gipfel", {0: gipfel_kick, 1: teile[1], 2: hat_b, 3: offen_b, 4: bass_g, 5: hoch, 6: stab_b, 7: {0: schritt(vel=110), 16: schritt(vel=90)}}),
        ("Aufbau", {1: wirbel, 2: _lang_duenn(teile[2]), 5: _lang(acid_b), 6: _lang(teile[6]), 7: {0: schritt(vel=90)}}),
        ("Nackt", {0: kick2, 2: teile[2], 4: teile[4]}),
        ("Outro", {0: kick2, 2: teile[2], 3: teile[3], 6: stab_l}),
        # zweiter Aufbau (auf D1): setzt den ersten fort statt ihn zu wiederholen – Wirbel durchgehend und immer dichter,
        # Hats in Sechzehnteln, die Linie eine Lage höher, und ganz am Ende ein Atemzug Stille vor dem Einschlag
        ("Aufbau 2", {1: wirbel2, 2: {k: v for k, v in _lang_duenn(hat_b, _la - 2).items() if k < _la - 2},
                      3: {k: v for k, v in _lang(offen_b, _la - 2).items() if k >= 16 and k < _la - 2},
                      5: {k: v for k, v in _lang(hoch, _la - 2).items() if k < _la - 2},
                      6: _lang(stab_b if not d.get("ruhig") else teile[6]), 7: {0: schritt(vel=100)}}),
    ]
    # ---- Dramaturgie je Stil-Familie: dieselben dreizehn Plätze, aber jede Familie nutzt sie auf ihre Art ----
    pl = dict(plan)
    umbenannt = {}
    psy_ = d.get("psy", 0)
    if dub_t is not None:
        # Dub: die Variationen sind Versionen desselben Riddims – der Mischer nimmt Spuren heraus und wirft sie ins Echo
        pl = dub.plan(rd, dub_t, dub_rd, sk)
        umbenannt = dict(dub.TITEL)
    elif welle:
        # Strophe und Refrain: das Intro gehört Fläche und Arpeggio, die Strophe trägt der Bass, erst der Refrain bringt die Melodie
        pl["Intro"] = {5: {k_: v_ for k_, v_ in teile[5].items() if k_ < 16}, 6: teile[6]}
        if welle == 1:
            # Synthwave fängt an wie die Platten des Genres – nicht mit einem halben Arpeggio, sondern mit
            # „Nachtfahrt“ (Fläche, darunter der Achtel-Bass), „Arpeggio“ (das ganze Arpeggio über der Fläche, der Filter geht auf),
            # „Maschine“ (Kick, Achtel-Hats und Bass – die Fahrt läuft schon) oder „Aufgang“ (Fläche allein, am Ende der Tom-Lauf)
            beginn = r.choice(["nachtfahrt", "nachtfahrt", "arpeggio", "arpeggio", "maschine", "aufgang"])
            if beginn == "nachtfahrt":                 # (der Bass holt am Ende Luft – der Einsatz der Trommeln wird spürbar)
                pl["Intro"] = {4: {k_: v_ for k_, v_ in teile[4].items() if k_ < L - 4}, 6: teile[6]}
            elif beginn == "arpeggio":
                pl["Intro"] = {5: teile[5], 6: teile[6]}
            elif beginn == "maschine":
                pl["Intro"] = {0: {k_: v_ for k_, v_ in teile[0].items() if k_ % 4 == 0}, 2: {k_: v_ for k_, v_ in teile[2].items() if k_ % 4 == 2},
                               4: {k_: v_ for k_, v_ in teile[4].items() if k_ < L - 4}}
            else:
                pl["Intro"] = {6: {0: schritt(vel=88, laenge=30)}, 3: {28 + i_: schritt(vel=100 - 4 * i_, note=[7, 4, 0, -5][i_]) for i_ in range(4)}}
            p["_beginn"] = beginn
        if welle == 2:
            # Darkwave beginnt nicht mit zwei verlorenen Melodietönen, sondern so, wie die Platten des Genres anfangen:
            # die Maschine läuft schon (Kick, Hat, Bass) – oder die Kälte (Fläche und Achtel-Arpeggio) – oder der Bass pulst allein
            beginn = r.choice(["maschine", "maschine", "kaelte", "puls"])
            if beginn == "maschine":
                pl["Intro"] = {0: {k_: v_ for k_, v_ in teile[0].items() if k_ % 4 == 0}, 2: {k_: v_ for k_, v_ in teile[2].items() if k_ % 4 == 2},
                               4: {k_: v_ for k_, v_ in teile[4].items() if k_ < L - 4}}     # (die Hat erst auf dem „und“; der Bass holt am Ende Luft)
            elif beginn == "kaelte":
                pl["Intro"] = {5: darkwave_kalt(r, sk), 6: teile[6]}
            else:
                pl["Intro"] = {4: teile[4], 2: {k_: v_ for k_, v_ in teile[2].items() if k_ % 4 == 2}, 6: teile[6]}
        pl["Haupt"] = {0: kick2, 1: teile[1], 2: teile[2], 4: teile[4], 6: teile[6]}
        pl["Haupt 2"] = {0: kick_b, 1: teile[1], 2: hat_b, 4: bass_b, 6: stab_b, 3: offen_b}
        pl["Break"] = {5: teile[5], 6: teile[6], 3: teile[3]}
        pl["Nackt"] = {0: kick2, 1: teile[1], 4: teile[4]}
        umbenannt = {"Haupt": "Strophe", "Haupt 2": "Strophe 2", "Haupt 3": "Strophe 3", "Voll": "Refrain", "Voll 2": "Refrain 2", "Voll 3": "Refrain 3",
                     "Nackt": "Bass & Drums"}
    elif hh:
        # Hip-Hop wie ein Beat für eine Strophe: das Intro gehört Akkorden und Platte, die Strophe lässt Platz für die Stimme (Trommeln,
        # Bass, Akkorde), die Hook bringt die Melodie, die Pause nimmt die Trommeln heraus, beim „Stopp“ bricht alles bis auf
        # die Hat weg und kommt auf der Eins zurück – keine Trommelwirbel, kein Filter-Aufbau
        stopp = {k_: v_ for k_, v_ in teile[2].items() if k_ < 24}
        pl["Intro"] = {6: teile[6], 7: teile[7], **({5: {k_: v_ for k_, v_ in teile[5].items() if k_ >= 16}} if r.random() < 0.5 else {}),
                       **({2: {k_: v_ for k_, v_ in teile[2].items() if k_ % 4 == 0}} if r.random() < 0.5 else {})}
        pl["Haupt"] = {0: teile[0], 1: teile[1], 2: teile[2], 3: teile[3], 4: teile[4], 6: teile[6], 7: teile[7]}
        pl["Haupt 2"] = {0: kick_b, 1: snare_b, 2: hat_b, 3: offen_b, 4: bass_b, 6: stab_b}
        pl["Haupt 3"] = {0: teile[0], 1: snare_b, 2: teile[2], 4: teile[4], 6: stab_b, 5: {k_: v_ for k_, v_ in teile[5].items() if k_ < 8}}
        pl["Voll"] = {0: teile[0], 1: teile[1], 2: teile[2], 3: teile[3], 4: teile[4], 5: teile[5], 6: teile[6], 7: teile[7]}
        pl["Voll 2"] = {0: kick_b, 1: teile[1], 2: hat_b, 3: teile[3], 4: bass_b, 5: acid_b, 6: teile[6]}
        pl["Voll 3"] = {0: teile[0], 1: snare_b, 2: teile[2], 3: offen_b, 4: teile[4], 5: acid_c, 6: stab_b, 7: teile[7]}
        pl["Gipfel"] = {0: kick_b, 1: snare_b, 2: hat_b, 3: offen_b, 4: bass_b, 5: acid_c, 6: teile[6], 7: teile[7]}
        pl["Break"] = {5: teile[5], 6: teile[6], 7: teile[7], 3: {k_: v_ for k_, v_ in teile[3].items() if k_ >= 16}}
        pl["Aufbau"] = {2: stopp, 4: {k_: v_ for k_, v_ in teile[4].items() if k_ < 16}, 6: {k_: v_ for k_, v_ in teile[6].items() if k_ < 16},
                        1: {k_: v_ for k_, v_ in teile[1].items() if k_ < 16}}
        pl["Aufbau 2"] = {0: {k_: v_ for k_, v_ in teile[0].items() if k_ < 16}, 4: {k_: v_ for k_, v_ in teile[4].items() if k_ < 16},
                          2: stopp, 5: {k_: v_ for k_, v_ in acid_b.items() if k_ < 24}}
        pl["Nackt"] = {0: teile[0], 1: teile[1], 2: teile[2], 4: teile[4]}
        pl["Outro"] = {6: teile[6], 2: teile[2], 7: teile[7], 5: {k_: v_ for k_, v_ in teile[5].items() if k_ < 16}}
        umbenannt = {"Haupt": "Strophe", "Haupt 2": "Strophe 2", "Haupt 3": "Strophe 3", "Voll": "Hook", "Voll 2": "Hook 2", "Voll 3": "Hook 3",
                     "Gipfel": "Alle", "Break": "Pause", "Aufbau": "Stopp", "Aufbau 2": "Stopp 2", "Nackt": "Beat"}
    elif psy_:
        # Psy: das Intro ist Raum und Geräusch (der Bass kommt erst mit der Kick), „Nackt“ ist das rollende Herz aus Kick, Bass und
        # Hat, im Break steht die Melodie allein über der Fläche
        pl["Intro"] = {2: teile[2], 3: teile[3], 6: teile[6] if psy_ >= 2 else {}, 7: teile[7], **({4: bass_i} if psy_ < 2 else {})}
        pl["Break"] = {5: break_mel if break_mel is not None else teile[5], 6: teile[6] if psy_ >= 2 else {}, 3: {k_: v_ for k_, v_ in teile[3].items() if k_ >= 16},
                       7: {0: schritt(vel=100)}}
        umbenannt = {"Nackt": "Kick & Bass"}
        if psy_ == 4 and teile[5]:                     # melodischer Psycore: auch der zweite Hauptteil trägt – die Melodie in langen Tönen
            pl["Haupt 2"] = dict(pl["Haupt 2"])        # (düster und leer bleiben nur Hauptteil 1 und „Kick & Bass“)
            pl["Haupt 2"][5] = mot_gedehnt(teile[5])
    elif ruhig or stil == "Ambient-Techno":
        # die Ruhigen kennen keinen Trommelwirbel und keinen Gipfel-Rausch: statt „Aufbau“ eine Schwebe ohne Kick, die sich füllt;
        # „Nackt“ ist die Riddim-Fassung (Kick, Snare, Bass), der Break ein Dub-Moment (Bass und Akkorde im Echo)
        pl["Aufbau"] = {2: teile[2], 3: teile[3], 5: acid_b, 6: teile[6]}
        pl["Aufbau 2"] = {1: halb, 2: hat_b, 3: offen_b, 4: bass_i, 5: acid_c, 6: stab_b}
        pl["Gipfel"] = {0: teile[0], 1: teile[1], 2: hat_b, 3: offen_b, 4: bass_g, 5: acid_c, 6: stab_b, 7: teile[7]}
        pl["Nackt"] = {0: kick2, 1: teile[1], 4: teile[4]}
        pl["Break"] = {4: teile[4], 6: teile[6], 7: {0: schritt(vel=96)}, 3: {k_: v_ for k_, v_ in teile[3].items() if k_ >= 16}}
        umbenannt = {"Aufbau": "Schwebe", "Aufbau 2": "Schwebe 2", "Nackt": "Riddim", "Gipfel": "Alle"}
    # ---- Bauart: derselbe Stoff, anders gebaut (eigener Würfel; „Grundform“ ändert nichts) ----
    rb = random.Random(f"{stil}/{saat}/bauart" + ("" if art == "Klassisch" else "/" + art))
    vorrat_ = [n_ for n_, _ in bau_vorrat(stil)]
    teile_b = [b_ for b_ in str(bau or "").split(" + ") if b_ in vorrat_][:2]
    if not teile_b:
        rw = random.Random(f"{stil}/{saat}/bauwahl" + ("" if art == "Klassisch" else "/" + art))     # (eigener Würfel: eine festgelegte Bauart baut genauso wie die gezogene)
        teile_b = [bau_waehlen(rw, stil)]
        zweite = bau_zweite(rw, stil, teile_b[0]) if rw.random() < BAU_MISCH else None
        if zweite:
            teile_b.append(zweite)
    teile_b.sort(key=bau_gruppe)
    p["bau"] = teile_b[0]
    if p["bau"] != "Grundform":
        pl = {n_: dict(sp_) for n_, sp_ in pl.items()}
        _bauart(rb, teile_b[0], pl, sk, teile, d["bass"], d.get("bass_anders"), stil)
        if len(teile_b) > 1:                              # die zweite nur, wenn danach noch alle dreizehn Muster verschieden und gefüllt sind
            pl2 = {n_: dict(sp_) for n_, sp_ in pl.items()}
            _bauart(rb, teile_b[1], pl2, sk, teile, d["bass"], d.get("bass_anders"), stil)
            bilder = [json.dumps(sorted((t_, sorted(s_.items())) for t_, s_ in pl2[n_].items() if s_)) for n_, _ in plan]
            if len(set(bilder)) == len(bilder) and all(b_ != "[]" for b_ in bilder):
                pl, p["bau"] = pl2, " + ".join(teile_b)
    plan = [(umbenannt.get(n_, n_), pl[n_]) for n_, _ in plan]
    p["titel"] = [t for t, _ in plan]
    for nr, (_, spuren) in enumerate(plan):
        m = leeres_muster(LA if (vier_takte(stil) and nr in AUFBAU_PLAETZE) else L)
        for t, schritte in spuren.items():
            for pos, s in schritte.items():
                m["spuren"][t][pos] = list(s)
        p["muster"][nr] = m
    _art_muster(r, p, art)
    for nr in range(len(plan)):                        # Sicherheitsnetz: keine Variation darf leer sein (z. B. wenn die Art Spuren herausnimmt)
        if not any(any(sp_) for sp_ in p["muster"][nr]["spuren"]):
            for pos, s_ in teile[2].items():
                p["muster"][nr]["spuren"][2][pos] = list(s_)
            for pos, s_ in teile[4].items():
                p["muster"][nr]["spuren"][4][pos] = list(s_)
    # eingebaute Bewegungen: das Intro macht den Filter auf, der Aufbau zieht ihn hoch, Voll 3 öffnet die Acid-Linie
    p["muster"][0]["auto"] = {"g:filter": {str(i): round(0.22 + 0.28 * i / (L - 1), 3) for i in range(L)}}
    # die beiden Aufbauten ziehen den Filter nacheinander hoch: der erste bis zur Hälfte, der zweite von dort bis oben
    if not hh:
        _lf = p["muster"][9]["len"]
        p["muster"][9]["auto"] = {"g:filter": {str(i): round(0.5 + 0.16 * (i / (_lf - 1)) ** 2, 3) for i in range(_lf)}}
        _lf2 = p["muster"][12]["len"]
        p["muster"][12]["auto"] = {"g:filter": {str(i): round(0.66 + 0.2 * (i / (_lf2 - 1)) ** 1.5, 3) for i in range(_lf2)}}
    cut0 = p["spuren"][5]["p"]["cut"]
    if p["spuren"][5]["p"]["typ"] >= 0.5:              # nur die Synth-Linie bekommt die Filterfahrt
        p["muster"][7]["auto"] = {"p:5:cut": {str(i): round(cut0 + 0.15 * i / (L - 1), 3) for i in range(L)}}    # (bis 1.45: +0,25 – das fuhr „dunkel“ bis „hell“)
    # nie zweimal derselbe Aufbau hintereinander (das klingt wie ein Hänger): meist beide nacheinander, sonst einer von beiden
    wahl_ = r.random()
    aufbau = [9, 12] if wahl_ < 0.6 else ([9] if wahl_ < 0.8 else [12])
    _kette(r, aufbau, sanft=bool(ruhig or hh or stil == "Ambient-Techno"))    # (nur damit der Würfel r danach genauso weiterrollt wie bisher)
    # Liedform (ab 1.14): je Stil eigene Formen mit Spannungskurve und Teilen von 8–32 Takten; die Stimmung (Würfel-Art) wählt mit und
    # dehnt die Teile; die Formen der letzten Würfe kommen nicht gleich wieder (Gedächtnis im Projekt)
    rk = random.Random(f"{stil}/{saat}/liedform" + ("" if art == "Klassisch" else "/" + art))    # eigener Würfel – der Rest des Wurfs bleibt, wie er ist
    zuletzt = [f_ for f_ in ((alt.get("formen_zuletzt") or []) + [alt.get("form")] if alt else []) if isinstance(f_, str)][-3:]
    if not zuletzt and gedaechtnis is not None:
        try:
            zuletzt = [f_ for f_ in gedaechtnis.formen(stil, 3) if f_]
        except Exception:
            zuletzt = []
    # Halbzeit und Loch (ab 1.68) werden **vor** der Form gewürfelt: die dreizehn Muster dürfen nie davon abhängen, welche
    # Liedform gefallen ist (tests/kern_test.py prüft genau das). Die Form wird danach so gewählt, dass sie zu dem passt, was
    # dieser Wurf hat – eine Form mit Halbzeit kommt nur, wenn es auch einen Halbzeit-Platz gibt.
    p["halbzeit"], _loch_ja = besonderes_waehlen(random.Random(f"{stil}/{saat}/besonderes"), stil)
    p["loch"] = 1 if _loch_ja else 0
    def _dichte_platz(m_):                               # Anschläge je Takt einer Variation (für den zweistufigen Aufbau)
        try:
            mu_ = p["muster"][m_]
            L_ = max(1, mu_["len"])
            return sum(1 for t_ in range(NT) for s_ in mu_["spuren"][t_][:L_] if s_) / (L_ / 16.0)
        except Exception:
            return 0.0
    lf = liedform(stil, art, r=rk, form=form if form in [n_ for n_, _ in FORM_VORRAT.get(stil, [])] else None, vermeiden=zuletzt, reg=reg,
                  halbzeit=p["halbzeit"], loch=bool(p["loch"]), dichte=_dichte_platz,
                  r_zwei=random.Random(f"{stil}/{saat}/aufbau-zwei"))
    p["form"], p["kette"], p["kette_n"], p["kette_teil"], p["teile"] = lf["form"], lf["kette"], lf["kette_n"], lf["kette_teil"], lf["teile"]
    if LIED_LAENGE != "kurz":                            # (ab 1.105) längere Lieder: weitere Runden mit eigenem Drop
        lied_verlaengern(p, stil, random.Random(f"{stil}/{saat}/laenge"), LIED_LAENGE)
    p["kette_teil_zu"] = list(p["kette"])                # (die Teile gelten für genau diese Kette – wird sie von Hand umgebaut, zählen die Rollen)
    p["formen_zuletzt"] = zuletzt
    if stil != "Dub":                                  # (Dub: der Riddim ist ausgeschrieben – kein Arrangeur, keine Abwandlung des zweiten Takts)
        _arrangieren(p, stil, random.Random(f"{stil}/{saat}/arrangeur"))
        _zweiter_takt(p, stil, random.Random(f"{stil}/{saat}/zweiter-takt"))
    _gehalten(p, stil, random.Random(f"{stil}/{saat}/gehalten"))
    # 1.29: die Melodie-Engine (melodie.py) setzt die Melodie aller Variationen neu – mit harmonischem Plan, Motiv aus der Bibliothek,
    # Lead-Art des Stils, Phrasen über vier Takte und Spannungsbogen (eigener Würfel: alle anderen Spuren bleiben, wie sie waren)
    if melodie_engine is not None:
        melodie_engine.satz(p, stil, saat)
    _platz_fuer_melodie(p, stil)
    if stil != "Dub":
        _antwort(p, stil, random.Random(f"{stil}/{saat}/antwort"))
        _satt(p, stil, random.Random(f"{stil}/{saat}/satt"))
    if bpm:
        _tempo_anpassen(p, stil, natur, random.Random(f"{stil}/{saat}/tempo"))
    _swing_streuen(p, stil, random.Random(f"{stil}/{saat}/swing"))     # ab 1.86: eigener Würfel, danach – sonst verschöbe er die Tempo-Stufe
    # 1.67: der Bass-Bogen (bassbogen.py) – die Bassfigur entwickelt sich über die Teile des Lieds. Er steht hier, weil
    # die Lied-Kette schon feststeht (er braucht sie, um die Handschrift des Stils nachzuprüfen) und weil danach noch an
    # den Akkordgrenzen geteilt wird: so bekommen auch die neuen Töne ihren Akkord. Eigener Würfel – alle anderen Spuren
    # bleiben Ton für Ton, wie sie waren.
    if bassbogen is not None:
        try:
            bassbogen.setzen(p, stil, saat)
        except Exception:                          # ein Fehler im Bogen darf nie einen Wurf verhindern
            p.pop("bassbogen", None)
        if melodie_engine is not None:             # (ab 1.71) die Melodie wieder aufs Raster des neuen Basses ziehen
            try:
                melodie_engine.raster_nachziehen(p)
            except Exception:
                pass
    folgend = [t_ for t_ in range(NT) if p["spuren"][t_]["p"].get("folgt") in (1, 3)]
    for mu in p["muster"]:
        an_akkorden_teilen(mu["spuren"], mu["len"], p.get("akkorde") or {}, folgend, mu.get("tlen"))
    _gehalten_binden(p, stil)
    if stil != "Dub":
        _handschrift_muster(p, stil, random.Random(f"{stil}/{saat}/handschrift-muster"))
    if ueberraschung is not None:                      # Überraschung (ab 1.59): nach Melodie, Arrangeur, Liedform und Handschrift –
        ueberraschung.anwenden(p, stil, saat)          # aber VOR dem Feinschliff, damit Hochpass, Pegel und Raum auch für die
    _feinschliff(p, stil)                              # neuen Variationen stimmen (eine Mediante rückt Töne nach unten)
    if stil == "Dub":                                  # Dub: Mischpult-Bewegungen und das zurückgelehnte Timing (dub.py)
        dub.fertig(p, saat)
    else:
        _groove(p, stil, random.Random(f"{stil}/{saat}/groove"))
    _charakter_groove(p, stil, random.Random(f"{stil}/{saat}/ch-groove"))   # oben auf den Groove des Stils: der Charakter
    _anschlag(p, stil, random.Random(f"{stil}/{saat}/anschlag"))
    _handschrift(p, stil, random.Random(f"{stil}/{saat}/handschrift"))
    _wobble(p, saat)
    _charakter_feinheiten(p, stil)                     # Track-Charakter: Filterlage, Sättigung, Effekt-Anteil (vor dem Synth-Geschmack)
    melodie_aussetzer(p, stil, random.Random(f"{stil}/{saat}/mel-aussetzer"), reg)   # einzelne Teile laufen ganz ohne Melodie
    _ruf_setzen(p)
    p["akt"] = 1
    p["name"] = f"{stil} {saat}"
    p.pop("_flaeche", None)
    p.pop("_akkord", None)
    p.pop("_beginn", None)
    _synth_geschmack(p, stil)                          # ganz am Schluss: erst jetzt steht der Lead-Klang fest (melodie.klang_setzen)
    if textur is not None:                             # die Textur-Schicht (ab 1.67): Stärke, Farbe und Bewegung je Stil, Saat und Charakter
        try:
            textur.setzen(p, stil, saat)
        except Exception:                              # pragma: no cover – eine Schicht darf nie einen Wurf verhindern
            p.pop("textur", None)
    if schliff is not None:
        schliff.fertig(p, stil, saat)                  # Feinschliff: Kick-Maß, Pegel je Rolle, Platz im Spektrum, Raum (schliff.py)
    kick_charakter(p, stil, random.Random(f"{stil}/{saat}/kickart"))   # (ab 1.70) nach dem Feinschliff: dessen Ausklang-Grenze gilt
    # (ab 1.73) vor den Spielweisen: die zweite Stimme richtet sich nach der Linie, also muss die Linie vorher endgültig sein –
    # sonst käme beim späteren „Spielweisen neu rechnen“ eine andere zweite Stimme heraus (tests/synth_bann_test.py)
    aufbau_rampe(p)
    intro_kuerzen(p)
    voll_nicht_zu_spaet(p)
    aufbau_zaehmen(p)
    melodie_engine.decke_muster(p)                     # (ab 1.101) keine Synth-Melodie über D6 – auch nicht in Aufbau und Gipfel
    if nur_klaenge:
        synth_bann(p)
        return p
    spielweisen(p, stil, saat, bann=False)
    if p.get("halbzeit") is not None:                  # (ab 1.68) erst ganz am Schluss: davor darf der Platz wie ein Hauptteil entstehen
        _halbzeit(p, p["halbzeit"], stil)
    if p.get("loch"):
        _loch(p)
    synth_bann(p)                                      # (ab 1.46) der Bann gilt am Endzustand: nach Schliff, Bogen, zweiter Stimme, Filterfahrten
    groove_entzerren(p)
    # Ab 1.97 ganz am Schluss: Die Takte je Teil kommen aus der fertigen Kette. Gekürzt wird an mehreren Stellen (kurzer
    # Vorlauf, Intro, „erster voller Teil nicht zu spät“, Halbzeit, Loch); wer dabei an `kette_n` dreht, musste die Teil-Längen
    # bisher selbst mitziehen, und wo das fehlte, stand in der Liste eine andere Länge als in der Kette (36 von 216 Würfen,
    # meist 2 Takte). Die Regie rechnet mit diesen Längen, die Oberfläche zeigt sie an – also werden sie einmal am Ende aus
    # dem gerechnet, was wirklich in der Kette steht.
    if TEILE_TAKTE_NEU:
        _teile_takte_neu(p)
    verlauf_setzen(p, stil, saat)                      # (ab 1.105) die Melodie erzählt durch das ganze Lied
    extra_setzen(p, stil, saat)                        # (ab 1.101) die Extra-Spuren: hier steht die Kette mit allen Teil-Längen fest
    if effekte is not None:
        try:
            effekte.setzen(p, stil, saat)
        except Exception:                              # pragma: no cover – Effekte dürfen nie einen Wurf verhindern
            p.pop("effekte", None)
    komposition_setzen(p, stil, saat)                  # (ab 1.104) Motiv, Signatur-Moment und B-Teil
    return p


# ---------------------------------------------------------------------------------------------------------
# Teile ohne Melodie (ab 1.66)
# ---------------------------------------------------------------------------------------------------------
# Bei Dark Psy läuft oft über 16 bis 32 Takte überhaupt keine Melodie – nur Bass, Drums und Atmosphäre, und genau das macht
# den Sog. Bis 1.65 spielte in jedem vollen Teil eine Melodie. Jetzt kann ein ganzer Liedteil sie weglassen – **stumm**, nicht
# leise: die Regie legt in diesem Teil Pegel und Dichte der Melodie-Spur (und damit auch der zweiten Stimme, engine.c: sie hängt
# an den Regie-Versätzen der Melodie) auf 0. Am Projekt ändert sich nichts, der Teil trägt nur die Marke „ohne_melodie“.
# Wo das liegen darf:
#   · nie im Drop und nie im Aufbau – dort ist die Melodie die Spannung, die der Drop einlöst
#   · nie im Intro und nie im Outro – dort ist ohnehin kaum eine Melodie, es wäre nicht zu hören
#   · also im Hauptteil (groove) und im Breakdown, und dort lieber im zweiten Durchlauf als gleich beim ersten Mal
#   · nie zwei Teile hintereinander
#   · nie mehr als die Hälfte der Teile, die überhaupt eine Melodie tragen – ein Wurf ganz ohne Melodie kommt nie vor
MEL_AUSSETZER_STIL = {
    "Dark Psy": 0.60, "Psycore": 0.55, "Hi-Tech": 0.40, "Psytrance": 0.32, "Psy-Bounce": 0.24,
    "Techno": 0.38, "Acid": 0.32, "Tekk": 0.22, "Hardtekk": 0.18,
    "Dub-Techno": 0.34, "Ambient-Techno": 0.26, "Dub": 0.26, "Downtempo": 0.20,
    "Synthwave": 0.12, "Darkwave": 0.18, "Hip-Hop": 0.16, "Dubstep": 0.22, "Glitch-Hop": 0.18,
}
MEL_AUSSETZER_ROLLEN = ("groove", "breakdown")


def teile_mit_melodie(p):
    """Zu jedem Liedteil: klingt dort überhaupt eine Melodie? → {Teil-Index: True/False}"""
    teile_ = p.get("teile") or []
    kt = p.get("kette_teil") or []
    kette = p.get("kette") or []
    mit = {i: False for i in range(len(teile_))}
    for i, m in enumerate(kette):
        if i >= len(kt):
            break
        ti = kt[i]
        if not isinstance(ti, int) or not 0 <= ti < len(teile_):
            continue
        try:
            if any(p["muster"][m]["spuren"][5]):
                mit[ti] = True
        except (IndexError, KeyError, TypeError):
            continue
    return mit


def melodie_aussetzer(p, stil, r, reg=None):
    """Welche Liedteile ohne Melodie laufen (Marke „ohne_melodie“ im Teil) → Liste der Teil-Indizes."""
    teile_ = p.get("teile") or []
    for t_ in teile_:
        t_.pop("ohne_melodie", None)
    if len(teile_) < 3:
        return []
    mit = teile_mit_melodie(p)
    traegt = [i for i, ja in mit.items() if ja]
    hoechstens = len(traegt) // 2                        # mindestens die Hälfte behält ihre Melodie (bei einem einzigen: keiner geht)
    if hoechstens < 1:
        return []
    grund = float(MEL_AUSSETZER_STIL.get(stil, 0.2))
    zug = max(0.0, float((reg or {}).get("mel_pause", 1.0)))
    gesehen, aus = {}, []
    for i, t_ in enumerate(teile_):
        rolle = str(t_.get("rolle") or "groove")
        vorher = gesehen.get(rolle, 0)
        gesehen[rolle] = vorher + 1
        if rolle not in MEL_AUSSETZER_ROLLEN or not mit.get(i):
            continue
        if int(t_.get("takte") or 0) < 8:                # unter acht Takten ist es kein Sog, sondern ein Loch
            continue
        if aus and aus[-1] == i - 1:                     # nie zwei Teile hintereinander
            continue
        chance = min(0.85, grund * zug * (1.0 if vorher else 0.45) * (1.15 if rolle == "breakdown" else 1.0))
        if r.random() < chance:
            aus.append(i)
    aus = aus[:hoechstens]
    for i in aus:
        teile_[i]["ohne_melodie"] = 1
    return aus


def spielweisen(p, stil=None, saat=None, bann=True):
    """Lange Bögen und zweite Stimme zum fertigen Track legen (ab 1.44): p["bogen"] und p["zweit"] – beide Spielmethoden stehen
    danach im Projekt, welche klingt, sagen p["spielmethode"] und p["zweitstimme"] (fehlen sie: „kurz“ und „aus“, wie bis 1.43).
    Am Track selbst ändert sich nichts. Auch zum Nachrüsten (älteres Projekt, von Hand geänderte Melodie)."""
    if bogen is None:
        return p
    try:
        bogen.setzen(p, stil, saat)
        for d_ in ((p.get("bogen") or {}).get("muster") or {}).values():
            melodie_engine.decke(p, d_["s"], True)          # (ab 1.101) die Decke gilt für die Linie, die wirklich spielt
        zweit.setzen(p, stil, saat)
    except Exception:                                   # ein Fehler hier darf nie einen Wurf verhindern – dann bleibt es bei „kurz“
        p.pop("bogen", None)
        p.pop("zweit", None)
    if bann:                                            # (ab 1.46) die neu gerechnete zweite Stimme leiht sich keine verbannte Sorte
        try:
            _zweit_bann(p)
        except Exception:
            pass
        komposition_setzen(p, stil, saat)
        verlauf_setzen(p, stil, saat)
        extra_setzen(p, stil, saat)                     # (beim Nachrüsten auch die Extra-Spuren; beim Würfeln kommen sie ganz am Schluss)
    return p


def extra_setzen(p, stil=None, saat=None):
    """Die Extra-Spuren und ihren Plan dazulegen (ab 1.101, extra.py) – ein Fehler hier darf nie einen Wurf verhindern"""
    if extra is None:
        return
    try:
        extra.setzen(p, stil, saat)
    except Exception:
        p.pop("extra", None)


def verlauf_setzen(p, stil=None, saat=None):
    """Den Melodie-Verlauf (ab 1.105, verlauf.py) und seine zweite Stimme dazulegen – ein Fehler hier darf nie einen Wurf verhindern"""
    if verlauf is None or bogen is None:
        return
    try:
        verlauf.setzen(p, stil, saat)
        zweit.verlauf_setzen(p, stil, saat)
    except Exception:
        p.pop("verlauf", None)


def komposition_setzen(p, stil=None, saat=None):
    """Motiv, Signatur-Moment und B-Teil dazulegen (ab 1.104, komposition.py) – ein Fehler hier darf nie einen Wurf verhindern"""
    if komposition is None:
        return
    try:
        komposition.setzen(p, stil, saat)
    except Exception:
        for k in ("motiv", "signatur", "b_teil"):
            p.pop(k, None)


def spur_wuerfeln(projekt, muster_nr, spur, saat=None):
    """Nur die Schritte einer Spur im aktuellen Muster neu erfinden (der Klang bleibt)."""
    r = random.Random(saat if saat is not None else random.randrange(10 ** 9))
    stil = projekt.get("stil") if projekt.get("stil") in STILE else "Tekk"
    d = STILE[stil]
    sk = projekt.get("skala", "Moll")
    if sk not in SKALEN:
        sk = "Moll"
    folge = _folge(r, sk)
    syn = projekt["spuren"][spur]["p"].get("typ", 0) >= 0.5
    if spur == 5 and melodie_engine is not None:       # 1.29: die Melodie kommt aus der Melodie-Engine (Motiv der Bibliothek, Rolle der Variation)
        melodie_engine.neu_wuerfeln(projekt, muster_nr, r.randrange(10 ** 9))
        return projekt
    if stil == "Dub" and dub is not None:              # Dub: eine andere Fassung aus dem Vorrat der Spielart (der Bass: ein anderer Riddim über denselben Akkorden)
        s = dub.spur(projekt, spur, r)
    elif spur == 0:
        s = kick(r, stil)
    elif spur == 1:
        s = snare(r, r.choice([d["snare"], "back"]) if not d.get("ruhig") else d["snare"])
    elif spur == 2:
        s = hat(r, r.choice(["off", "16", d["hat"]]) if not d.get("ruhig") else r.choice(["off", "locker", d["hat"]]))
    elif spur == 3:
        s = offen(r, "x")
    elif spur == 4:
        s = bass(r, r.choice([d["bass"], "huepf", "roll", "off"]) if not d.get("ruhig") else d["bass"], sk, folge)
    elif spur == 5:
        s = melodie(r, sk, r.uniform(0.3, 0.9)) if (d.get("ruhig") or not syn) else acid(r, sk, r.uniform(0.4, 0.9))
    elif spur == 6:
        s = stab_ruhig(r, d["ruhig"]) if d.get("ruhig") else stab(r, sk, folge, stil)
    else:
        s = fx_ruhig(r) if d.get("ruhig") else fx(r)
    if not syn:
        s = {k: (v if spur >= 4 else v[:1] + [0] + v[2:]) for k, v in s.items()}
    m = projekt["muster"][muster_nr]
    laenge = m["tlen"][spur] or m["len"]
    m["spuren"][spur] = [None] * 64
    for pos, v in s.items():
        if pos < laenge:
            m["spuren"][spur][pos] = list(v)
    if laenge > L:                                     # längere Muster: einfach wiederholen
        for pos in range(L, laenge):
            src = m["spuren"][spur][pos % L]
            m["spuren"][spur][pos] = list(src) if src else None
    return projekt


# ---------------------------------------------------------------------------------------------------------
# Figuren: fertige Rhythmen zum Durchdrehen (Regler „Figur“ im Raster) – so entsteht ein Beat ohne einzelnes Tippen
#   X Akzent · x normal · o leise · . Pause      (ein Takt; längere Muster wiederholen ihn)
# ---------------------------------------------------------------------------------------------------------
FIGUREN = {
    0: [("Vier gerade", "X...x...x...x..."), ("Ende doppelt", "X...x...x...x.x."), ("Hüpfer", "X...x...x..xx..."),
        ("Galopp", "X..xx...x..xx..."), ("Tresillo", "X..x..x.X..x..x."), ("Bruch", "X..x..x...x.x..."),
        ("Stampfer", "X.x.x.x.X.x.x.x."), ("Halbzeit", "X.......x......."), ("Nur die Eins", "X...............")],
    1: [("Backbeat", "....X.......X..."), ("Mit Geist", "....X..o....X..o"), ("Offbeat-Hüpfer", "..x...X...x...X."),
        ("Spät", "....X.......X.xx"), ("Doppelt", "....X..x.x..X..."), ("Marsch", "..x.X.x...x.X.xx"),
        ("Dreier", "...x..x...x..x.."), ("Nur die Drei", "........X.......")],
    2: [("Offbeat", "..x...x...x...x."), ("Sechzehntel", "XoxoXoxoXoxoXoxo"), ("Achtel", "x.x.x.x.x.x.x.x."),
        ("Schieber", "x.xx.xx.x.xx.xx."), ("Lücke auf der Kick", ".xxx.xxx.xxx.xxx"), ("Zischel", "..x..x..x.x...xx"),
        ("Offbeat + Geist", "..xo..x...xo..xo")],
    3: [("Offbeat", "..x...x...x...x."), ("Drei auf acht", "x..x..x.x..x..x."), ("Fünf auf sechzehn", "x..x.x..x..x.x.."),
        ("Sieben auf sechzehn", "x.xx.x.xx.x.x.x."), ("Antwort", "......x.......x."), ("Synkope", ".x..x..x.x..x..."),
        ("Clave", "x..x..x...x.x...")],
    7: [("Auf die Eins", "X..............."), ("Vor der Eins", "..............x."), ("Zwei Rufe", "......x.......o."),
        ("Echo", "x..o..o........."), ("Auftakt", "............x.xx")],
}
FIGUREN_STAB = [[3, 11], [0, 3, 6], [2, 5, 10, 13], [6, 14], [0, 3, 6, 8, 11, 14], [4, 7, 12], [2, 10], [0, 6, 12]]
BASS_ARTEN = [("Offbeat", "off"), ("Hüpfer", "huepf"), ("Rollend", "roll"), ("Tief und lang", "tief")]


def figuren_anzahl(spur, synth):
    if synth:
        return {4: len(BASS_ARTEN) + 8, 6: len(FIGUREN_STAB)}.get(spur, 24)
    return len(FIGUREN.get(spur, FIGUREN[3]))


def figur(projekt, muster_nr, spur, nr):
    """Figur nr in die Spur schreiben. → Name der Figur"""
    m = projekt["muster"][muster_nr]
    laenge = m["tlen"][spur] or m["len"]
    synth = projekt["spuren"][spur]["p"].get("typ", 0) >= 0.5
    sk = projekt.get("skala") if projekt.get("skala") in SKALEN else "Moll"
    folge = projekt.get("folge") or [0] * 8
    nr %= figuren_anzahl(spur, synth)
    if not synth:
        name, bild = FIGUREN.get(spur, FIGUREN[3])[nr]
        s = {i: schritt(vel={"X": 120, "x": 100, "o": 58}[c]) for i, c in enumerate(bild) if c != "."}
        periode = 16
    else:
        periode = L
        r = random.Random(f"figur/{spur}/{nr}")
        if spur == 4 and nr < len(BASS_ARTEN):
            name, art = BASS_ARTEN[nr]
            s = bass(r, art, sk, folge)
        elif spur == 4:
            name = f"Linie {nr - len(BASS_ARTEN) + 1}"
            s = {k: v[:2] + [1] + v[3:] for k, v in acid(r, sk, 0.35).items()}
            for v in s.values():
                v[1] = v[1] % 12 if v[1] < 12 else 12
        elif spur == 6:
            name = f"Stab {nr + 1}"
            s = {t * 16 + p: schritt(vel=[84, 96, 112][(p + t) % 3], note=folge[(t * 16 + p) // 4], laenge=1 + (p % 3 == 0))
                 for t in range(2) for p in FIGUREN_STAB[nr]}
        elif spur == 5 and melodie_engine is not None:  # 1.29: die Motive der Bibliothek des Stils
            name, s = melodie_engine.figur_motiv(projekt, muster_nr, nr)
        else:
            name = f"Motiv {nr + 1}"
            s = acid(r, sk, 0.35 + 0.5 * (nr % 6) / 5)
    m["spuren"][spur] = [None] * 64
    for pos in range(laenge):
        v = s.get(pos % periode)
        if v:
            m["spuren"][spur][pos] = list(v)
    return name


def drehen(projekt, muster_nr, spur, d):
    """Die Spur um d Schritte nach rechts (+) oder links (−) schieben."""
    m = projekt["muster"][muster_nr]
    laenge = m["tlen"][spur] or m["len"]
    alt = m["spuren"][spur][:laenge]
    m["spuren"][spur][:laenge] = [alt[(i - d) % laenge] for i in range(laenge)]


def takt_kopieren(projekt, muster_nr, spur):
    """Den ersten Takt der Spur auf alle weiteren Takte legen."""
    m = projekt["muster"][muster_nr]
    laenge = m["tlen"][spur] or m["len"]
    for pos in range(16, laenge):
        q = m["spuren"][spur][pos % 16]
        m["spuren"][spur][pos] = list(q) if q else None


def variation(projekt, quelle, staerke=1, saat=None):
    """Eine veränderte Kopie eines Musters: gleicher Charakter, andere Kleinigkeiten (staerke 1 leicht · 2 deutlich · 3 kräftig)."""
    r = random.Random(saat if saat is not None else random.randrange(10 ** 9))
    alt = projekt["muster"][quelle]
    m = {"len": alt["len"], "tlen": list(alt["tlen"]), "dichte": list(alt.get("dichte") or [100] * NT),
         "auto": {k: dict(v) for k, v in (alt.get("auto") or {}).items()},
         "spuren": [[list(s) if s else None for s in sp] for sp in alt["spuren"]]}
    n = m["len"]
    sk = projekt.get("skala") if projekt.get("skala") in SKALEN else "Moll"

    def syn(t):
        return projekt["spuren"][t]["p"].get("typ", 0) >= 0.5
    kandidaten = []

    def kick_ende():
        sp = m["spuren"][0]
        if any(sp):
            sp[n - 2] = None if sp[n - 2] else schritt(vel=96)
            if staerke > 1:
                sp[n - 5] = None if sp[n - 5] else schritt(vel=88)

    def snare_geist():
        sp = m["spuren"][1]
        if any(sp):
            for pos in r.sample(sorted({n - 1, n - 3, n // 2 - 1, 7 % n}), min(3, staerke)):
                sp[pos] = None if (sp[pos] and sp[pos][0] < 100) else (sp[pos] or schritt(vel=62, prob=80))

    def hat_wirbel():
        sp = m["spuren"][2]
        gesetzt = [i for i in range(n) if sp[i]]
        for i in r.sample(gesetzt, min(len(gesetzt), staerke)):
            sp[i][4] = 1 if sp[i][4] > 1 else r.choice([2, 3])
        frei = [i for i in range(n) if not sp[i] and i % 2] if gesetzt else []
        for i in r.sample(frei, min(len(frei), staerke, 2)):
            sp[i] = schritt(vel=50, prob=70)

    def perc_drehen():
        t = 3
        if any(m["spuren"][t]):
            ln = m["tlen"][t] or n
            a = m["spuren"][t][:ln]
            d = r.choice([1, 2, 3, -1])
            m["spuren"][t][:ln] = [a[(i - d) % ln] for i in range(ln)]

    def bass_ende():
        sp = m["spuren"][4]
        if syn(4):
            d = r.choice([SKALEN[sk][2 % len(SKALEN[sk])], -2, 5, 7, 12])
            for i in range(n - 4 * staerke, n):
                if sp[i]:
                    sp[i][1] += d if i >= n - 4 or r.random() < 0.5 else 0

    def melodie_antwort():
        if any(m["spuren"][5]) and melodie_engine is not None:      # 1.29: der letzte Takt wird eine neue Antwort (Melodie-Engine)
            melodie_engine.variation_antwort(projekt, m, staerke, random.Random(r.random()))

    def stab_schieben():
        sp = m["spuren"][6]
        gesetzt = [i for i in range(n) if sp[i]]
        if gesetzt:
            i = r.choice(gesetzt)
            j = (i + r.choice([-1, 1, 2])) % n
            if not sp[j]:
                sp[j], sp[i] = sp[i], None

    kandidaten = [kick_ende, snare_geist, hat_wirbel, perc_drehen, bass_ende, melodie_antwort, stab_schieben]
    for f in r.sample(kandidaten, min(len(kandidaten), 2 + 2 * staerke)):
        f()
    return m
