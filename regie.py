# -*- coding: utf-8 -*-
"""
Tekk-Maschine – die Regie (ab 1.14): was aus einer gewürfelten Schleife ein fertiges Lied macht.

  Fills        an den Phrasengrenzen (alle 4/8/16 Takte, je Stil) ein Wirbel, Tom-Lauf, eine Pause, ein Kick-Aussetzer, ein Becken
               auf die Eins … – je Stil ein eigener Vorrat, nie zweimal derselbe hintereinander. Sie kommen als Zusatzmuster in den
               Klang-Kern (engine.c, tm_zusatz) und lassen die gespeicherte Variation, wie sie ist.
  Übergänge    an den Grenzen der Liedteile (Aufbau → Drop, Drop → Breakdown …): Riser, Rauschfahnen, Snare-Build mit steigender
               Dichte, Filter-Öffnung über den Aufbau, Einschlag, Rückwärts-Becken, Bandstopp, Hall-Fahne, kurze Stille vor dem Drop.
               Gerechnet im Kern (tm_regie_klang) – keine Aufnahmen, keine Stimmen.
  Entwicklung  innerhalb eines Teils wandern über 8–32 Takte langsam Filter, Hall und Echo, die Dichte der Becken und Percussion,
               die Lautstärke der Flächen, das Panorama, die Resonanz – als Kurve je Teil und Stil, nie zufällig zappelnd.
               Es sind Versätze im Kern (tm_regie_versatz): wer am Regler dreht, ändert die Grundlage – nichts springt zurück.

Alles hier ist reine Logik ohne Bildschirm und ohne Zynthian (die Handy-Fassung kann es genauso benutzen): die Oberfläche ruft
je Bild Regie.tick() mit dem Zustand des Kerns und der Lage in der Kette auf; die Befehle gehen über die mitgegebene
Sende-Funktion. Geplant wird immer einen Takt im Voraus – der Kern verankert alles am nächsten Taktanfang.
"""
import math
import random

import modell as M

try:
    import charakter as _ch             # Track-Charakter (ab 1.59): wie weit die Regie je Teil ausschlägt (ab 1.79)
except Exception:                       # pragma: no cover – ohne das Modul arbeitet die Regie wie bis 1.78
    _ch = None
try:
    import bogen as _bogen             # lange Bögen (ab 1.44): Filter, Pegel und Hall der Melodie folgen dem Bogen
except ImportError:                    # pragma: no cover
    _bogen = None
try:
    import bassbogen as _bassbogen     # der Bass-Bogen (ab 1.67): der Bass bekommt je Teil seine eigene Filterfahrt
except ImportError:                    # pragma: no cover
    _bassbogen = None
try:
    import textur as _textur           # die Textur-Schicht (ab 1.67): die Schicht, die nie stehen bleibt
except ImportError:                    # pragma: no cover
    _textur = None
try:
    import extra as _extra             # die Extra-Spuren (ab 1.101): der Plan, wer in welchem Liedteil dazukommt
except ImportError:                    # pragma: no cover
    _extra = None
try:
    import effekte as _effekte         # die mitgewürfelten Effekte (ab 1.102)
except ImportError:                    # pragma: no cover
    _effekte = None
try:
    import komposition as _komp        # Motiv-Fills, Signatur-Moment und B-Teil (ab 1.104)
except ImportError:                    # pragma: no cover
    _komp = None
try:
    import verlauf as _verlauf         # der Melodie-Verlauf (ab 1.105): jeder Liedteil bekommt eigene Bögen
except ImportError:                    # pragma: no cover
    _verlauf = None

FILLS = ("aus", "selten", "normal", "oft")
FILL_GROESSE = ("klein", "gemischt", "groß")
UEBERGAENGE = ("aus", "dezent", "normal", "viel")
ENTWICKLUNG = ("aus", "sanft", "stark")
EFFEKTE = ("aus", "selten", "normal", "oft")
AN_AUS = ("aus", "an")
STANDARD = {"fills": "normal", "fill_groesse": "gemischt", "uebergaenge": "normal", "entwicklung": "sanft", "effekte": "normal",
            "signatur": "an", "b_teil": "an", "motiv_fills": "an", "verlauf": "an"}
TEXTE = {
    "fills": ("Fills an den Phrasengrenzen", {"aus": "aus", "selten": "selten (alle 8–16 Takte)", "normal": "normal (klein alle 4, größer alle 8/16)",
                                              "oft": "oft (fast jede Phrase)"}),
    "fill_groesse": ("Fill-Größe", {"klein": "klein (ein Schlag)", "gemischt": "gemischt (klein, an großen Grenzen größer)", "groß": "groß (Wirbel, Tom-Läufe, Becken)"}),
    "uebergaenge": ("Übergänge zwischen Liedteilen (Riser, Einschlag, Hall-Fahne …)", {"aus": "aus", "dezent": "dezent", "normal": "normal", "viel": "viel"}),
    "entwicklung": ("Entwicklung innerhalb der Teile (Filter, Hall, Dichte wandern langsam)", {"aus": "aus", "sanft": "sanft", "stark": "stark"}),
    "effekte": ("Mitgewürfelte Effekte auf einzelnen Spuren (Hall, Echo, Stottern, Gate, Filterfahrt …)", {"aus": "aus", "selten": "selten", "normal": "normal", "oft": "oft"}),
    "verlauf": ("Melodie-Verlauf (jeder Liedteil bekommt eigene Bögen)", {"aus": "aus", "an": "an"}),
    "motiv_fills": ("Motiv-Fills und Bass-Antworten (Fills aus dem Kopf des Hooks)", {"aus": "aus", "an": "an"}),
    "signatur": ("Signatur-Moment vor jedem Drop (je Track ein eigener)", {"aus": "aus", "an": "an"}),
    "b_teil": ("B-Teil (andere Akkorde im letzten Drop)", {"aus": "aus", "an": "an"}),
}

# Regie-Klänge im Kern (engine.c RK_…) und Versätze (RV_…)
KLANG = {"riser": 1, "rauschen_hoch": 2, "rauschen_runter": 3, "einschlag": 4, "rueckwaerts": 5, "becken": 6, "bandstopp": 7, "hallfahne": 8}
KLANG_NAMEN = {"riser": "Riser", "rauschen_hoch": "Rauschfahne", "rauschen_runter": "Rauschfahne abwärts", "einschlag": "Einschlag",
               "rueckwaerts": "Rückwärts-Becken", "becken": "Becken", "bandstopp": "Bandstopp", "hallfahne": "Hall-Fahne"}
RV = {"cut": 0, "res": 1, "rev": 2, "dly": 3, "pan": 4, "vol": 5, "dichte": 6}
RV_NEUTRAL = {"cut": 0.0, "res": 0.0, "rev": 0.0, "dly": 0.0, "pan": 0.0, "vol": 1.0, "dichte": 1.0}
SUMME = -1                                    # „Spur“ der Summe (Master-Filter, Hall-Pegel, Echo-Rückkopplung)
ZU_N = 64                                     # so lang darf ein Zusatzmuster sein (Schritte)
K_SPIELT, K_SLIDE, K_DURCH, K_STILL = 1, 2, 4, 8

# Rollen der Liedteile (die Formen in generator.py nennen sie; ohne Form kommt die Rolle aus dem Platz der Variation)
ROLLEN = ("intro", "aufbau", "drop", "breakdown", "groove", "outro")
ROLLE_AUS_PLATZ = {"intro": "intro", "haupt": "groove", "voll": "drop", "gipfel": "drop", "break": "breakdown", "nackt": "groove",
                   "aufbau": "aufbau", "outro": "outro"}
ROLLEN_TEXT = {"intro": "Intro", "aufbau": "Aufbau", "drop": "Drop", "breakdown": "Breakdown", "groove": "Groove", "outro": "Outro"}


# ---------------------------------------------------------------------------------------------------------
# Stil-Profile der Regie
#   phrase    kleinste, mittlere, große Phrase in Takten (dort sitzen kleine, größere, große Fills)
#   fill      Häufigkeit (Faktor) · vorrat: je Größe die Fills mit Gewicht
#   ueb       Übergänge: je Ziel-Rolle die Bündel mit Gewicht (siehe BUENDEL)
#   entw      Stärke der Entwicklung je Art (Filter, Hall/Echo, Dichte, Raum)
# ---------------------------------------------------------------------------------------------------------
def _p(phrase=(4, 8, 16), fill=1.0, klein=(), mittel=(), gross=(), ueb=None, entw=None):
    return dict(phrase=phrase, fill=fill, vorrat={"klein": list(klein), "mittel": list(mittel), "groß": list(gross)}, ueb=ueb or {},
                entw=dict(dict(filter=1.0, raum=1.0, dichte=1.0, flaeche=1.0, pan=1.0, res=0.5), **(entw or {})))


# Übergangs-Bündel: Name → Liste von Bausteinen (art, Takte vor dem Ende, wo im Takt, Dauer in Schritten, Stärke)
#   „vor“ = in welchem Takt vor der Grenze der Baustein beginnt (1 = im letzten Takt, 0 = auf der Eins des neuen Teils)
BUENDEL = {
    # in den Drop
    "aufbau_gross": [("riser", 8, 0, 128, 0.9), ("snare_build", 4, 0, 64, 1.0), ("stille", 1, 15, 1, 1.0), ("einschlag", 0, 0, 1, 1.0), ("becken", 0, 0, 1, 0.8)],
    "aufbau_rauschen": [("rauschen_hoch", 8, 0, 128, 0.9), ("snare_build", 2, 0, 32, 0.9), ("stille", 1, 14, 2, 1.0), ("einschlag", 0, 0, 1, 0.9)],
    "aufbau_psy": [("rauschen_hoch", 8, 0, 128, 0.8), ("riser", 4, 0, 64, 0.7), ("snare_build", 2, 0, 32, 0.8), ("stille", 1, 12, 4, 1.0), ("einschlag", 0, 0, 1, 1.0)],
    "aufbau_dubstep": [("riser", 8, 0, 128, 1.0), ("snare_build", 4, 0, 64, 1.0), ("stille", 1, 12, 4, 1.0), ("einschlag", 0, 0, 1, 1.0), ("becken", 0, 0, 1, 0.7)],
    "aufbau_techno": [("rauschen_hoch", 8, 0, 128, 0.6), ("stille", 1, 15, 1, 0.8), ("becken", 0, 0, 1, 0.6)],
    "aufbau_kurz": [("rauschen_hoch", 2, 0, 32, 0.6), ("rueckwaerts", 1, 8, 8, 0.9), ("stille", 1, 15, 1, 0.8), ("becken", 0, 0, 1, 0.8)],
    "aufbau_tom": [("tom_build", 1, 0, 16, 1.0), ("becken", 0, 0, 1, 0.9), ("rauschen_hoch", 4, 0, 64, 0.5)],
    "aufbau_sanft": [("rauschen_hoch", 8, 0, 128, 0.45), ("rueckwaerts", 1, 0, 16, 0.6)],
    "aufbau_stopp": [("stille", 1, 12, 4, 1.0), ("becken", 0, 0, 1, 0.7)],
    "aufbau_band": [("rauschen_hoch", 4, 0, 64, 0.7), ("bandstopp", 1, 12, 4, 1.0), ("einschlag", 0, 0, 1, 0.8)],
    # in den Breakdown
    "break_hall": [("hallfahne", 0, 0, 32, 1.0), ("rauschen_runter", 0, 0, 64, 0.7), ("becken", 0, 0, 1, 0.6)],
    "break_band": [("bandstopp", 1, 8, 8, 1.0), ("hallfahne", 0, 0, 32, 0.8)],
    "break_runter": [("rauschen_runter", 0, 0, 64, 0.9), ("kick_aus", 1, 8, 8, 1.0)],
    "break_sanft": [("hallfahne", 0, 0, 32, 0.6), ("rueckwaerts", 1, 8, 8, 0.5)],
    "break_stopp": [("stille", 1, 12, 4, 1.0), ("hallfahne", 0, 0, 16, 0.7)],
    # Dub: Griffe am Mischpult statt Becken
    "dub_stille": [("stille", 1, 12, 4, 1.0)],
    "dub_hall": [("hallfahne", 0, 0, 32, 0.8)],
    "dub_band": [("bandstopp", 1, 8, 8, 1.0), ("hallfahne", 0, 0, 32, 0.7)],
    # in einen Aufbau, ins Groove, ins Outro, aus dem Intro
    "weiter_becken": [("fill_gross", 1, 0, 16, 1.0), ("becken", 0, 0, 1, 0.8)],
    "weiter_rueck": [("rueckwaerts", 1, 8, 8, 0.8), ("becken", 0, 0, 1, 0.6)],
    "weiter_fill": [("fill_gross", 1, 0, 16, 1.0)],
    "weiter_rauschen": [("rauschen_hoch", 2, 0, 32, 0.6), ("becken", 0, 0, 1, 0.6)],
    "weiter_sanft": [("rueckwaerts", 1, 0, 16, 0.5)],
    "outro_hall": [("hallfahne", 0, 0, 32, 0.7), ("becken", 0, 0, 1, 0.6)],
    "outro_band": [("fill_gross", 1, 0, 16, 1.0), ("becken", 0, 0, 1, 0.7)],
}

_KLEIN_STD = [("wirbel_kurz", 3), ("doppelt", 2), ("geister", 2), ("offen", 2), ("luft", 2), ("kick_doppel", 1)]
_MITTEL_STD = [("wirbel", 3), ("snare_roll", 2), ("tom_lauf", 2), ("pause", 2), ("kick_aus", 2), ("rueckwaerts", 1)]
_GROSS_STD = [("wirbel_gross", 3), ("tom_lauf_gross", 2), ("pause_becken", 2), ("kick_aus_becken", 2), ("rueckwaerts_becken", 2)]
_UEB_STD = {"drop": [("aufbau_gross", 4), ("aufbau_rauschen", 3), ("aufbau_kurz", 1)], "breakdown": [("break_hall", 3), ("break_runter", 2), ("break_band", 1)],
            "aufbau": [("weiter_rueck", 2), ("weiter_fill", 2)], "groove": [("weiter_becken", 3), ("weiter_fill", 2)],
            "outro": [("outro_hall", 2), ("outro_band", 2)], "intro": [("weiter_rueck", 1)]}

PROFIL = {
    "Tekk": _p((4, 8, 16), 1.1, _KLEIN_STD, _MITTEL_STD, _GROSS_STD, _UEB_STD),
    "Hardtekk": _p((4, 8, 16), 1.1, [("wirbel_kurz", 3), ("doppelt", 2), ("kick_doppel", 2), ("luft", 1)], [("wirbel", 3), ("snare_roll", 3), ("kick_aus", 2), ("pause", 2)],
                   [("wirbel_gross", 4), ("kick_aus_becken", 2), ("pause_becken", 2)], dict(_UEB_STD, drop=[("aufbau_gross", 5), ("aufbau_rauschen", 2)])),
    "Techno": _p((8, 16, 32), 0.75, [("geister", 3), ("offen", 3), ("luft", 2), ("kick_doppel", 1)], [("kick_aus", 3), ("pause", 2), ("geister_lang", 2), ("rueckwaerts", 1)],
                 [("kick_aus_becken", 3), ("rueckwaerts_becken", 2), ("pause_becken", 1)],
                 {"drop": [("aufbau_techno", 4), ("aufbau_rauschen", 2), ("aufbau_kurz", 1)], "breakdown": [("break_runter", 3), ("break_hall", 2)],
                  "aufbau": [("weiter_rueck", 2), ("weiter_sanft", 2)], "groove": [("weiter_rueck", 2), ("weiter_rauschen", 2)], "outro": [("outro_hall", 2)],
                  "intro": [("weiter_sanft", 1)]}, dict(res=1.0, filter=1.2)),
    "Acid": _p((8, 16, 32), 0.85, [("geister", 2), ("offen", 3), ("doppelt", 2)], [("kick_aus", 3), ("wirbel", 2), ("pause", 2)],
               [("kick_aus_becken", 3), ("wirbel_gross", 2), ("rueckwaerts_becken", 2)],
               dict(_UEB_STD, drop=[("aufbau_rauschen", 3), ("aufbau_techno", 3), ("aufbau_gross", 1)]), dict(res=1.4, filter=1.2)),
    "Psy-Bounce": _p((8, 16, 32), 0.9, [("wirbel_kurz", 2), ("offen", 2), ("luft", 2)], [("snare_roll", 3), ("kick_aus", 2), ("pause", 2)],
                     [("wirbel_gross", 3), ("kick_aus_becken", 2), ("rueckwaerts_becken", 2)], dict(_UEB_STD, drop=[("aufbau_psy", 4), ("aufbau_rauschen", 2)])),
    "Ambient-Techno": _p((8, 16, 32), 0.6, [("geister", 2), ("offen", 2), ("luft", 2)], [("kick_aus", 3), ("rueckwaerts", 3), ("geister_lang", 1)],
                         [("rueckwaerts_becken", 3), ("kick_aus_becken", 2)],
                         {"drop": [("aufbau_sanft", 4), ("weiter_rueck", 2)], "breakdown": [("break_sanft", 3), ("break_hall", 2)], "aufbau": [("weiter_sanft", 2)],
                          "groove": [("weiter_rueck", 2), ("weiter_sanft", 2)], "outro": [("outro_hall", 2)], "intro": [("weiter_sanft", 1)]},
                         dict(raum=1.6, flaeche=1.4, filter=0.9)),
    "Psytrance": _p((8, 16, 32), 0.9, [("offen", 2), ("luft", 2), ("doppelt", 1)], [("snare_roll", 3), ("kick_aus", 2), ("pause", 2), ("rueckwaerts", 1)],
                    [("wirbel_gross", 3), ("kick_aus_becken", 2), ("pause_becken", 2)],
                    dict(_UEB_STD, drop=[("aufbau_psy", 5), ("aufbau_rauschen", 2)], breakdown=[("break_hall", 3), ("break_runter", 3)]), dict(dichte=0.4)),
    "Dark Psy": _p((8, 16, 32), 0.9, [("offen", 2), ("luft", 2)], [("snare_roll", 3), ("kick_aus", 2), ("pause", 2)], [("wirbel_gross", 2), ("kick_aus_becken", 2), ("pause_becken", 2)],
                   dict(_UEB_STD, drop=[("aufbau_psy", 4), ("aufbau_band", 1), ("aufbau_rauschen", 2)], breakdown=[("break_hall", 2), ("break_band", 2), ("break_runter", 2)]),
                   dict(dichte=0.4, res=0.8)),
    "Hi-Tech": _p((8, 16, 32), 1.0, [("stotter", 3), ("doppelt", 2), ("luft", 1)], [("snare_roll", 3), ("stotter", 2), ("pause", 2)],
                  [("wirbel_gross", 3), ("pause_becken", 2), ("kick_aus_becken", 1)], dict(_UEB_STD, drop=[("aufbau_psy", 4), ("aufbau_gross", 2)]), dict(dichte=0.4)),
    "Psycore": _p((8, 16, 32), 0.8, [("luft", 2), ("offen", 2)], [("snare_roll", 2), ("pause", 3), ("kick_aus", 2)], [("pause_becken", 3), ("wirbel_gross", 2), ("kick_aus_becken", 1)],
                  dict(_UEB_STD, drop=[("aufbau_psy", 4), ("aufbau_band", 1)]), dict(dichte=0.3)),
    "Downtempo": _p((4, 8, 16), 0.9, [("geister", 3), ("rim_lauf", 2), ("doppelt", 1), ("luft", 1)], [("perc_lauf", 3), ("rueckwaerts", 2), ("kick_aus", 1), ("tom_lauf", 1)],
                    [("rueckwaerts_becken", 3), ("perc_lauf_becken", 2), ("tom_lauf_gross", 1)],
                    {"drop": [("weiter_rueck", 3), ("aufbau_sanft", 2), ("aufbau_kurz", 1)], "breakdown": [("break_sanft", 3), ("break_hall", 2)],
                     "aufbau": [("weiter_rueck", 2)], "groove": [("weiter_becken", 2), ("weiter_rueck", 2)], "outro": [("outro_hall", 2)], "intro": [("weiter_sanft", 1)]},
                    dict(raum=1.2, flaeche=1.3)),
    # Dub (1.35): keine Becken und keine Rauschfahnen – Übergänge sind Griffe am Mischpult (ein Schlag Stille, Bandstopp, Hall-Fahne);
    # die großen Echo-Würfe stehen schon in den Variationen (Ende der Sechzehn-Takt-Phrase); die Regie setzt die kleinen dazwischen
    "Dub": _p((8, 16, 32), 0.85, [("rim_lauf", 3), ("luft", 2), ("geister", 1)], [("rim_lauf", 3), ("echo_wurf", 2), ("pause", 1)],
              [("echo_wurf_lang", 3), ("pause", 2), ("rim_lauf", 1)],
              {"drop": [("dub_stille", 3), ("dub_hall", 2), ("dub_band", 1)], "breakdown": [("dub_band", 3), ("dub_hall", 3)],
               "aufbau": [("dub_hall", 2)], "groove": [("dub_hall", 2), ("dub_stille", 2)], "outro": [("dub_hall", 3)], "intro": [("dub_hall", 1)]},
              dict(raum=1.5, dichte=0.6)),
    "Dub-Techno": _p((8, 16, 32), 0.65, [("geister", 2), ("offen", 2), ("echo_wurf", 2)], [("kick_aus", 3), ("rueckwaerts", 2), ("echo_wurf", 2)],
                     [("rueckwaerts_becken", 3), ("kick_aus_becken", 2)],
                     {"drop": [("aufbau_sanft", 4), ("weiter_rueck", 2)], "breakdown": [("break_hall", 3), ("break_sanft", 2)], "aufbau": [("weiter_sanft", 2)],
                      "groove": [("weiter_rueck", 2), ("weiter_sanft", 2)], "outro": [("outro_hall", 2)], "intro": [("weiter_sanft", 1)]},
                     dict(raum=1.7, flaeche=1.3)),
    "Synthwave": _p((4, 8, 16), 1.0, [("doppelt", 2), ("tom_kurz", 3), ("offen", 1)], [("tom_lauf", 4), ("wirbel", 2), ("pause", 1)],
                    [("tom_lauf_gross", 4), ("pause_becken", 1), ("rueckwaerts_becken", 2)],
                    {"drop": [("aufbau_tom", 4), ("aufbau_kurz", 2), ("aufbau_rauschen", 1)], "breakdown": [("break_hall", 3), ("break_sanft", 2)],
                     "aufbau": [("weiter_fill", 2), ("weiter_rueck", 2)], "groove": [("weiter_becken", 3), ("weiter_fill", 2)], "outro": [("outro_hall", 2)],
                     "intro": [("weiter_rueck", 1)]}, dict(flaeche=1.3, raum=1.1)),
    "Darkwave": _p((4, 8, 16), 0.95, [("doppelt", 2), ("tom_kurz", 2), ("luft", 1)], [("tom_lauf", 3), ("kick_aus", 2), ("pause", 2)],
                   [("tom_lauf_gross", 3), ("pause_becken", 2), ("rueckwaerts_becken", 1)],
                   {"drop": [("aufbau_tom", 3), ("aufbau_kurz", 2), ("aufbau_rauschen", 2)], "breakdown": [("break_hall", 3), ("break_band", 1)],
                    "aufbau": [("weiter_rueck", 2)], "groove": [("weiter_becken", 2), ("weiter_fill", 2)], "outro": [("outro_hall", 2)], "intro": [("weiter_rueck", 1)]}),
    "Hip-Hop": _p((4, 8, 16), 0.8, [("geister", 2), ("luft", 3), ("perc_lauf", 1)], [("pause", 3), ("kick_aus", 2), ("perc_lauf", 1)],
                  [("pause_becken", 3), ("rueckwaerts_becken", 1)],
                  {"drop": [("aufbau_stopp", 3), ("aufbau_band", 2), ("weiter_rueck", 1)], "breakdown": [("break_band", 2), ("break_stopp", 2)],
                   "aufbau": [("weiter_sanft", 2)], "groove": [("aufbau_stopp", 2), ("weiter_rueck", 1)], "outro": [("outro_band", 2), ("outro_hall", 1)],
                   "intro": [("weiter_sanft", 1)]}, dict(dichte=0.5, filter=0.7)),
    "Dubstep": _p((8, 16, 32), 0.9, [("luft", 2), ("doppelt", 2), ("kick_doppel", 1)], [("snare_roll", 3), ("pause", 2), ("kick_aus", 1)],
                  [("pause_becken", 3), ("wirbel_gross", 2)],
                  {"drop": [("aufbau_dubstep", 6), ("aufbau_stopp", 1)], "breakdown": [("break_band", 2), ("break_hall", 2), ("break_stopp", 1)],
                   "aufbau": [("weiter_rauschen", 2), ("weiter_rueck", 1)], "groove": [("weiter_becken", 2)], "outro": [("outro_hall", 2)], "intro": [("weiter_rueck", 1)]},
                  dict(dichte=0.5)),
    "Glitch-Hop": _p((4, 8, 16), 1.0, [("stotter", 3), ("luft", 2), ("doppelt", 1)], [("stotter", 3), ("pause", 2), ("snare_roll", 1)],
                     [("pause_becken", 2), ("wirbel_gross", 2)],
                     {"drop": [("aufbau_band", 2), ("aufbau_stopp", 2), ("aufbau_gross", 1)], "breakdown": [("break_band", 3), ("break_stopp", 1)],
                      "aufbau": [("weiter_rueck", 2)], "groove": [("weiter_becken", 2), ("aufbau_stopp", 1)], "outro": [("outro_band", 2)], "intro": [("weiter_rueck", 1)]},
                     dict(dichte=0.5)),
}
STANDARD_PROFIL = PROFIL["Tekk"]


def profil(stil):
    return PROFIL.get(stil, STANDARD_PROFIL)


# ---------------------------------------------------------------------------------------------------------
# Fills: aus dem Stoff des laufenden Musters gebaut (Klänge der eigenen Spuren), Positionen im Ziel-Takt (0–15; 16 = Eins danach)
# ---------------------------------------------------------------------------------------------------------
FILL_NAMEN = {"wirbel": "Snare-Wirbel", "wirbel_kurz": "kurzer Wirbel", "doppelt": "Doppelschlag", "geister": "Ghost-Notes", "offen": "offene Hat", "luft": "Atemholen",
              "kick_doppel": "Kick-Vorschlag", "snare_roll": "Snare-Roll", "tom_lauf": "Tom-Lauf", "tom_kurz": "kurzer Tom-Lauf", "pause": "Drop-out",
              "kick_aus": "Kick-Aussetzer", "rueckwaerts": "Rückwärts-Becken", "wirbel_gross": "großer Wirbel", "tom_lauf_gross": "großer Tom-Lauf",
              "pause_becken": "Pause und Becken", "kick_aus_becken": "Kick-Aussetzer und Becken", "rueckwaerts_becken": "Rückwärts und Becken",
              "geister_lang": "Ghost-Notes", "perc_lauf": "Percussion-Lauf", "perc_lauf_becken": "Percussion-Lauf und Becken", "stotter": "Stotter",
              "motiv": "Motiv-Fill", "motiv_gross": "großer Motiv-Fill", "motiv_bass": "Bass-Antwort", "rim_lauf": "Rim-Lauf", "echo_wurf": "Echo-Wurf", "echo_wurf_lang": "großer Echo-Wurf", "tom_build": "Tom-Aufbau"}
GROESSE_VON = {}
for _g, _ns in (("klein", ("wirbel_kurz", "doppelt", "geister", "offen", "luft", "kick_doppel", "tom_kurz", "stotter", "rim_lauf", "echo_wurf")),
                ("mittel", ("wirbel", "snare_roll", "tom_lauf", "pause", "kick_aus", "rueckwaerts", "geister_lang", "perc_lauf", "motiv", "motiv_bass")),
                ("groß", ("wirbel_gross", "tom_lauf_gross", "pause_becken", "kick_aus_becken", "rueckwaerts_becken", "perc_lauf_becken", "echo_wurf_lang", "tom_build", "motiv_gross"))):
    for _n in _ns:
        GROESSE_VON[_n] = _g


def _s(vel=100, note=0, ratch=1, k=K_SPIELT, laenge=1):
    return [int(k), int(max(1, min(127, vel))), int(max(-64, min(63, note))), int(laenge), 100, int(max(1, min(4, ratch))), 0]


def fill_bauen(name, ctx, r):
    """→ {"spuren": {spur: {pos: schritt}}, "still": {spur: [pos …]}, "klaenge": [(art, pos, dauer, stärke)], "versatz": [(pos, dauer, spur, art, wert)]}
    pos im Ziel-Takt (0–15), 16 = die Eins des nächsten Takts. ctx: was das laufende Muster bietet (siehe _kontext)."""
    sp, still, kl, vs = {}, {}, [], []
    sn = 1
    kick, hat, perc = 0, 2, 3

    def wirbel(von, bis, v0=62, v1=118, ratch_ab=None):
        d = sp.setdefault(sn, {})
        n = max(1, bis - von)
        for i, pos in enumerate(range(von, bis)):
            d[pos] = _s(v0 + (v1 - v0) * i / n, ratch=2 if (ratch_ab is not None and pos >= ratch_ab) else 1)

    if name == "wirbel":
        wirbel(r.choice([8, 10]), 16, ratch_ab=14)
    elif name in ("motiv", "motiv_gross"):                      # das Motiv des Tracks auf den Trommeln (ab 1.104, komposition.py)
        t = perc if ctx["tom_spur"] == 3 or not ctx["snare_da"] else sn
        sp[t] = _komp.motiv_fill(ctx["motiv"], t == perc, name == "motiv_gross")
        still[kick] = [15]
        if name == "motiv_gross":
            kl.append(("becken", 16, 1, 0.75))
    elif name == "motiv_bass":                                   # der Bass antwortet mit dem Motiv
        sp[4] = ctx["bass_antwort"]
    elif name == "wirbel_kurz":
        wirbel(12, 16, v0=72, ratch_ab=15)
    elif name == "wirbel_gross":
        d = sp.setdefault(sn, {})
        for pos in range(0, 16):
            if pos < 8 and pos % 2:
                continue
            d[pos] = _s(58 + 4 * pos, ratch=3 if pos >= 14 else (2 if pos >= 12 else 1))
        kl.append(("becken", 16, 1, 0.8))
    elif name == "snare_roll":
        d = sp.setdefault(sn, {})
        for pos in range(12, 16):
            d[pos] = _s(84 + 8 * (pos - 12), ratch=r.choice([2, 3]) if pos < 15 else 2)
    elif name == "doppelt":
        d = sp.setdefault(sn, {})
        for pos in r.choice([(14, 15), (13, 15), (12, 14, 15)]):
            d[pos] = _s(92 + 6 * (pos - 13))
    elif name == "geister" or name == "geister_lang":
        d = sp.setdefault(sn, {})
        # leise Zwischenschläge: das Muster bleibt, nur ein paar Geister kommen dazu
        for pos in range(0, 16):
            d[pos] = _s(k=K_DURCH)
        for pos in (r.sample([9, 11, 13, 15], 3) if name == "geister_lang" else r.sample([13, 15, 11], 2)):
            d[pos] = _s(r.randint(36, 52))
    elif name == "offen":
        d = sp.setdefault(perc if ctx["offen_hat"] else hat, {})
        for pos in range(0, 16):
            d[pos] = _s(k=K_DURCH)
        d[14] = _s(104, laenge=2) if ctx["offen_hat"] else _s(100, ratch=2)
    elif name == "luft":
        for t in ctx["tragend"]:
            still.setdefault(t, []).extend([15] if r.random() < 0.6 else [14, 15])
    elif name == "kick_doppel":
        d = sp.setdefault(kick, {})
        for pos in range(0, 16):
            d[pos] = _s(k=K_DURCH)
        d[r.choice([14, 15, 11])] = _s(92)
    elif name in ("tom_lauf", "tom_lauf_gross", "tom_kurz", "tom_build"):
        t = perc if ctx["tom_spur"] == 3 else kick
        lauf = {"tom_kurz": (12, 16), "tom_lauf": (8, 16), "tom_lauf_gross": (4, 16), "tom_build": (0, 16)}[name]
        hoehen = [17, 15, 12, 10, 8, 5, 3, 0] if t == kick else [12, 9, 7, 4, 2, 0, -3, -5]
        d = sp.setdefault(t, {})
        poss = [p for p in range(*lauf) if (name != "tom_build" or p >= 8 or p % 2 == 0)]
        for i, pos in enumerate(poss):
            stufe = int(i * len(hoehen) / max(1, len(poss)))
            d[pos] = _s(96 + min(24, i * 2), note=hoehen[min(len(hoehen) - 1, stufe)], ratch=2 if (name == "tom_build" and pos >= 14) else 1)
        if name in ("tom_lauf_gross", "tom_build"):
            kl.append(("becken", 16, 1, 0.9))
    elif name in ("pause", "pause_becken"):
        ab = r.choice([12, 14]) if name == "pause" else r.choice([12, 12])      # höchstens ein Schlag Stille (ab 1.18; die Lückenfahne hält sie hörbar)
        for t in range(M.NT):
            if t != 7:
                still.setdefault(t, []).extend(range(ab, 16))
        if name == "pause_becken":
            kl.append(("becken", 16, 1, 0.85))
            if ctx["snare_da"]:                                # ein Schlag in die Stille, dann die Eins
                sp.setdefault(sn, {})[15] = _s(110)
                still[sn] = [x for x in still.get(sn, []) if x != 15]
    elif name in ("kick_aus", "kick_aus_becken"):
        ab = r.choice([8, 12]) if name == "kick_aus" else 0
        still.setdefault(kick, []).extend(range(ab, 16))
        if name == "kick_aus_becken":
            still.setdefault(4, []).extend(range(12, 16))
            kl.append(("becken", 16, 1, 0.75))
    elif name in ("rueckwaerts", "rueckwaerts_becken"):
        d_ = r.choice([4, 8]) if name == "rueckwaerts" else 8
        kl.append(("rueckwaerts", 16 - d_, d_, 0.75))
        if name == "rueckwaerts_becken":
            kl.append(("becken", 16, 1, 0.7))
            still.setdefault(kick, []).extend([14, 15])
    elif name in ("perc_lauf", "perc_lauf_becken"):
        t = perc if ctx["perc_da"] else sn
        d = sp.setdefault(t, {})
        noten = r.choice([[5, 3, 0, -2, -5], [7, 5, 3, 0, 0], [0, 3, 5, 3, 0]])
        for i, pos in enumerate(range(11, 16)):
            d[pos] = _s(78 + 6 * i, note=noten[i])
        if name == "perc_lauf_becken":
            kl.append(("becken", 16, 1, 0.6))
    elif name == "stotter":
        d = sp.setdefault(sn, {})
        for pos in r.choice([(12, 14), (13, 14, 15), (10, 12, 14)]):
            d[pos] = _s(96, ratch=r.choice([3, 4]))
        h = sp.setdefault(hat, {})
        for pos in range(0, 16):
            h[pos] = _s(k=K_DURCH)
        h[15] = _s(90, ratch=4)
    elif name == "rim_lauf":
        d = sp.setdefault(sn, {})
        for pos in range(0, 16):
            d[pos] = _s(k=K_DURCH)
        for i, pos in enumerate(r.choice([(13, 14, 15), (11, 13, 15), (14, 15)])):
            d[pos] = _s(80 + 10 * i, note=r.choice([0, 0, 2, -2]))
    elif name in ("echo_wurf", "echo_wurf_lang"):
        # Dub: ein Schlag der Rim (oder des Skanks) fliegt ins Echo – das Echo der Spur geht für einen Schlag ganz auf
        d = sp.setdefault(sn, {})
        for pos in range(0, 16):
            d[pos] = _s(k=K_DURCH)
        d[12] = _s(104)
        vs.append((12, 4 if name == "echo_wurf" else 8, sn, "dly", 0.75))
        if name == "echo_wurf_lang":
            vs.append((8, 8, 6, "dly", 0.6))
            vs.append((12, 6, SUMME, "dly", 0.6))
    return {"name": name, "spuren": sp, "still": still, "klaenge": kl, "versatz": vs}


def _kontext(projekt, m):
    """Was das laufende Muster an Klängen bietet – damit die Fills aus dem eigenen Stoff kommen."""
    mu = projekt["muster"][m] if 0 <= m < len(projekt["muster"]) else M.leeres_muster(32)
    sp = projekt["spuren"]
    an = [any(mu["spuren"][t][:mu["len"]]) for t in range(M.NT)]
    name3 = str(sp[3].get("name", "")) + " " + str(sp[3].get("eigen", ""))
    offen_hat = "Offen" in name3 or "hat" in str(sp[3].get("eigen", "")).lower()
    return {"kick_da": an[0], "snare_da": an[1], "hat_da": an[2], "perc_da": an[3] and not offen_hat, "offen_hat": offen_hat,
            "motiv": projekt.get("motiv") if _komp is not None else None, "tom_spur": 3 if "Tom" in name3 else 0, "tragend": [t for t in range(M.NT) if an[t] and t != 7], "leer": not (an[0] or an[1] or an[2])}


def zusatz_bytes(spuren, still, ab, laenge):
    """Fill → (maske, stumm, Bytes für tm_zusatz): Positionen relativ zu „ab“; Spuren ohne eigene Schritte, die nur still sind,
    bekommen „durchlassen“ außer an ihren stillen Stellen."""
    zeilen = [[None] * ZU_N for _ in range(M.NT)]
    maske = 0
    laenge = max(1, min(ZU_N, laenge))
    for t in set(spuren) | set(still):
        maske |= 1 << t
        eigen = spuren.get(t)
        stumm_hier = set(still.get(t) or ())
        for j in range(laenge):
            pos = ab + j
            if pos in stumm_hier:
                s = [K_STILL, 1, 0, 1, 100, 1, 0]            # ganz still (auch was noch klingt, blendet aus)
            elif eigen is None:
                s = [K_DURCH, 1, 0, 1, 100, 1, 0]            # nur still gemeint: sonst läuft das Muster
            else:
                s = eigen.get(pos) or [0, 1, 0, 1, 100, 1, 0]   # eigene Schritte – dazwischen Pause
            zeilen[t][j] = s
    roh = bytearray()
    for t in range(M.NT):
        for j in range(ZU_N):
            s = zeilen[t][j]
            if s is None:
                roh += b"\0" * 7
            else:
                k, vel, note, ln, prob, ratch, vs = s
                roh += M.SCHRITT.pack(k & 15, max(1, min(127, vel)), max(-64, min(63, note)), max(1, min(64, ln)), max(0, min(100, prob)), max(1, min(4, ratch)), 0)
    return maske, 0, bytes(roh)


def _fill_fenster(f):
    """Von wo bis wo der Fill im Ziel-Takt wirkt (Schritte 0–15)."""
    pos = [p for d in f["spuren"].values() for p, s in d.items() if s[0] & K_SPIELT and p < 16] + [p for ps in f["still"].values() for p in ps if p < 16]
    if not pos:
        return None
    return min(pos), 16 - min(pos)


# ---------------------------------------------------------------------------------------------------------
# Entwicklung je Teil: Kurven über den Fortschritt x (0 … 1) – sanft, genretypisch, nie zappelnd
# ---------------------------------------------------------------------------------------------------------
def _glatt(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def entwicklung(stil, rolle, x, staerke=1.0, takte=16, takt_nr=0, uebergaenge=True, ziel=None):
    """→ {(spur, art): wert} – Versätze für diesen Augenblick. staerke 0.5 sanft · 1.0 stark. Kick (0) und Bass (4) bleiben, wie sie
    sind (sie tragen); bei Psy rollt der Bass sowieso unberührt. Die Filter-Öffnung über einen Aufbau gehört zu den Übergängen."""
    pr = profil(stil)["entw"]
    w = {}
    if staerke <= 0 and not uebergaenge:
        return w
    s = staerke
    fl, ra, di, fa, pa, re = (pr[k] * s for k in ("filter", "raum", "dichte", "flaeche", "pan", "res"))
    welle = math.sin(2 * math.pi * (takt_nr / max(8.0, float(takte))))          # eine langsame Welle über den Teil (nicht je Takt)
    psy = stil in ("Psytrance", "Dark Psy", "Hi-Tech", "Psycore", "Psy-Bounce")
    if rolle == "intro":
        w[(SUMME, "cut")] = -0.22 * fl * (1 - _glatt(x / 0.85))                 # der Filter geht über das Intro auf
        for t in (2, 3):
            w[(t, "dichte")] = 1 - 0.6 * di * (1 - _glatt(x / 0.6))             # Becken und Percussion kommen nach und nach
        w[(6, "vol")] = 1 - 0.25 * fa * (1 - _glatt(x))
        w[(5, "rev")] = 0.15 * ra * (1 - x)
    elif rolle == "aufbau":
        if uebergaenge:
            w[(SUMME, "cut")] = -0.2 * (1 - _glatt(x)) * (1.0 if not psy else 0.8)   # Filter-Öffnung über den ganzen Aufbau
        for t in (2, 3):
            w[(t, "dichte")] = 1 - 0.45 * di * (1 - _glatt(x / 0.7))
        w[(5, "res")] = 0.18 * re * _glatt(x)
        w[(5, "rev")] = 0.1 * ra * _glatt(x)
        w[(6, "vol")] = 1 + 0.12 * fa * _glatt(x)
    elif rolle == "drop":
        w[(5, "cut")] = 0.05 * fl * welle
        w[(2, "pan")] = 0.12 * pa * welle
        w[(3, "pan")] = -0.15 * pa * welle
        w[(3, "dichte")] = 1 - 0.3 * di * (1 - _glatt(x / 0.3))
        w[(6, "rev")] = 0.05 * ra * _glatt(x)
    elif rolle == "breakdown":
        w[(5, "rev")] = 0.22 * ra * (0.4 + 0.6 * _glatt(x / 0.5))
        w[(6, "rev")] = 0.18 * ra * (0.4 + 0.6 * _glatt(x / 0.5))
        w[(5, "dly")] = 0.12 * ra * _glatt(x / 0.5)
        w[(6, "vol")] = 1 + 0.15 * fa * _glatt(x / 0.4)
        w[(SUMME, "rev")] = 0.15 * ra
        w[(5, "res")] = 0.12 * re * _glatt(x)
        if uebergaenge and x > 0.6:                                             # am Ende zieht der Filter zu: das Kommende wird spürbar
            w[(SUMME, "cut")] = -0.12 * _glatt((x - 0.6) / 0.4)
    elif rolle == "groove":
        w[(2, "dichte")] = 1 - 0.3 * di * (1 - _glatt(x / 0.4))
        w[(3, "dichte")] = 1 - 0.45 * di * (1 - _glatt(x / 0.5))
        w[(5, "cut")] = 0.06 * fl * welle
        w[(3, "pan")] = 0.12 * pa * welle
        w[(6, "rev")] = 0.06 * ra * welle
    elif rolle == "outro":
        w[(SUMME, "cut")] = -0.25 * fl * _glatt(x)
        for t in (2, 3):
            w[(t, "dichte")] = 1 - 0.6 * di * _glatt(x / 0.9)
        w[(5, "rev")] = 0.25 * ra * _glatt(x)
        w[(6, "rev")] = 0.2 * ra * _glatt(x)
        w[(5, "vol")] = 1 - 0.3 * fa * _glatt(x)
    if psy:                                                                     # Psy: Hats und Percussion sind Maschine – sie bleiben fast ganz
        for t in (2, 3):
            if (t, "dichte") in w:
                w[(t, "dichte")] = 1 - (1 - w[(t, "dichte")]) * 0.5
    return {k: round(v, 4) for k, v in w.items()}


def energie(stil, rolle, x, staerke=1.0, uebergaenge=True, dichte_muster=1.0):
    """Ein Maß für die Energie im Augenblick (0 … ~1.3): Dichte des Musters × wie offen der Filter ist × wie dicht die Becken sind.
    Für die Messung (steigt im Aufbau, fällt im Breakdown)."""
    w = entwicklung(stil, rolle, x, staerke, uebergaenge=uebergaenge)
    filt = 1 + w.get((SUMME, "cut"), 0.0) * 2.0
    di = (w.get((2, "dichte"), 1.0) + w.get((3, "dichte"), 1.0)) / 2
    return dichte_muster * filt * (0.75 + 0.25 * di)


def muster_dichte(projekt, m):
    """Anschläge je Takt über alle Spuren (die Becken zählen halb) – grob, wie voll es klingt"""
    mu = projekt["muster"][m]
    L_ = max(1, mu["len"])
    n = 0.0
    for t in range(M.NT):
        k = sum(1 for s in mu["spuren"][t][:L_] if s)
        n += k * (0.5 if t in (2, 3) else 1.0)
    return n / (L_ / 16.0)


# ---------------------------------------------------------------------------------------------------------
# Wo im Lied: Teile der Kette
# ---------------------------------------------------------------------------------------------------------
def takte_je_durchlauf(projekt, m):
    try:
        return max(1, int(round(projekt["muster"][m]["len"] / 16.0)))
    except (KeyError, IndexError, TypeError):
        return 2


def teile(projekt):
    """Die Teile der Kette → [{name, rolle, energie, eintraege: [Index …], takte}] (aus der Liedform des Würfels; ohne Form – oder
    wenn die Kette inzwischen von Hand umgebaut ist – aus den Rollen der Variationen)."""
    kette = list(projekt.get("kette") or [])
    kn = list(projekt.get("kette_n") or []) + [1] * 64
    kt = projekt.get("kette_teil")
    tl = projekt.get("teile")
    erg = []
    if (isinstance(kt, list) and isinstance(tl, list) and len(kt) == len(kette) and projekt.get("kette_teil_zu") in (None, kette)
            and all(isinstance(x, int) and 0 <= x < len(tl) for x in kt)):
        for i, x in enumerate(kt):
            if erg and erg[-1]["_i"] == x:
                erg[-1]["eintraege"].append(i)
            else:
                d = tl[x] if isinstance(tl[x], dict) else {}
                erg.append({"_i": x, "name": str(d.get("name", "Teil")), "rolle": d.get("rolle") if d.get("rolle") in ROLLEN else "groove",
                            "energie": float(d.get("energie", 0.6)), "ohne_melodie": bool(d.get("ohne_melodie")), "eintraege": [i]})
    else:
        for i, m in enumerate(kette):
            rolle = ROLLE_AUS_PLATZ.get(M.ROLLE.get(m, "haupt"), "groove")
            if erg and erg[-1]["rolle"] == rolle:
                erg[-1]["eintraege"].append(i)
            else:
                erg.append({"_i": len(erg), "name": ROLLEN_TEXT[rolle], "rolle": rolle, "energie": {"intro": 0.25, "aufbau": 0.55, "drop": 1.0,
                            "breakdown": 0.3, "groove": 0.7, "outro": 0.2}[rolle], "eintraege": [i]})
    for t_ in erg:
        t_["takte"] = sum(max(1, int(kn[i])) * takte_je_durchlauf(projekt, kette[i]) for i in t_["eintraege"])
    return erg


def lage(projekt, pos, rest, takt_im_durchlauf):
    """Wo im Lied klingt es gerade? pos/rest wie tekk.kette_anzeige (Eintrag, Durchläufe übrig samt dem laufenden)
    → {teil, nr, b (Takt im Teil, ab 0), T (Takte des Teils), naechstes (Teil danach oder None), alle}"""
    kette = list(projekt.get("kette") or [])
    if not kette or not (0 <= pos < len(kette)):
        return None
    kn = list(projekt.get("kette_n") or []) + [1] * 64
    alle = teile(projekt)
    for nr, t_ in enumerate(alle):
        if pos in t_["eintraege"]:
            vor = 0
            for i in t_["eintraege"]:
                if i == pos:
                    break
                vor += max(1, int(kn[i])) * takte_je_durchlauf(projekt, kette[i])
            tpp = takte_je_durchlauf(projekt, kette[pos])
            gespielt = max(0, int(kn[pos]) - max(1, int(rest)))
            b = vor + gespielt * tpp + max(0, min(tpp - 1, int(takt_im_durchlauf)))
            naechstes = alle[(nr + 1) % len(alle)] if len(alle) > 1 else None
            return {"teil": t_, "nr": nr, "b": min(b, t_["takte"] - 1), "T": t_["takte"], "naechstes": naechstes, "alle": alle}
    return None


def anzeige_text(l):
    """„Aufbau 2/4 – Drop in 8 Takten“: Teil, Phrase (je 4 Takte) von wie vielen, und was kommt"""
    if not l:
        return ""
    t_, b, T = l["teil"], l["b"], l["T"]
    phrasen = max(1, (T + 3) // 4)
    text = f"{t_['name']} {min(phrasen, b // 4 + 1)}/{phrasen}"
    if t_.get("ohne_melodie"):
        text += " · ohne Melodie"
    rest = T - b
    nx = l.get("naechstes")
    if nx and nx is not t_:
        if nx["rolle"] == "drop" and t_["rolle"] in ("aufbau", "breakdown", "intro", "groove"):
            text += f" – {nx['name']} in {rest} {'Takt' if rest == 1 else 'Takten'}"
        elif rest <= 8:
            text += f" – {nx['name']} in {rest} {'Takt' if rest == 1 else 'Takten'}"
    return text


# ---------------------------------------------------------------------------------------------------------
# Entscheidungen (rein, testbar): kommt hier ein Fill? welcher? welcher Übergang?
# ---------------------------------------------------------------------------------------------------------
FILL_CHANCE = {"aus": {}, "selten": {1: 0.0, 2: 0.45, 3: 0.85}, "normal": {1: 0.55, 2: 0.9, 3: 1.0}, "oft": {1: 0.95, 2: 1.0, 3: 1.0}}


def grenze_stufe(stil, takt_ende):
    """takt_ende = wie viele Takte bis einschließlich diesem Takt gespielt sind (im Teil) → 0 (keine Phrasengrenze) · 1 klein · 2 mittel · 3 groß"""
    a, b, c = profil(stil)["phrase"]
    if takt_ende <= 0:
        return 0
    if takt_ende % c == 0:
        return 3
    if takt_ende % b == 0:
        return 2
    if takt_ende % a == 0:
        return 1
    return 0


def fill_waehlen(stil, stufe, fills, groesse, zuletzt, r, rolle="groove", leer=False):
    """→ Name des Fills oder None. Nie derselbe wie zuletzt; je Größe aus dem Vorrat des Stils."""
    if fills == "aus" or stufe <= 0:
        return None
    pr = profil(stil)
    chance = FILL_CHANCE.get(fills, FILL_CHANCE["normal"]).get(stufe, 0.0) * pr["fill"]
    if rolle in ("intro", "outro"):
        chance *= 0.6
    if rolle == "breakdown" or leer:
        chance *= 0.4
    if r.random() >= min(1.0, chance):
        return None
    if groesse == "klein":
        g = "klein"
    elif groesse == "groß":
        g = "mittel" if stufe == 1 else "groß"
    else:
        g = {1: "klein", 2: "mittel", 3: "groß"}[stufe]
    if rolle in ("intro", "breakdown", "outro") and g == "groß":
        g = "mittel"
    vorrat = [(n, w) for n, w in pr["vorrat"].get(g) or pr["vorrat"]["klein"] if n != zuletzt]
    if leer:                                                    # ohne Schlagzeug: nur, was ohne Trommeln klingt (und nie zweimal dasselbe)
        ohne = ("echo_wurf", "luft") if g == "klein" else ("rueckwaerts", "rueckwaerts_becken", "echo_wurf", "luft")
        vorrat = [(n, w) for n, w in vorrat if n in ohne] or ([("luft", 1)] if g == "klein" else [("rueckwaerts", 1), ("rueckwaerts_becken", 1)])
        vorrat = [(n, w) for n, w in vorrat if n != zuletzt]
    if not vorrat:
        return None
    return r.choices([n for n, _ in vorrat], [w for _, w in vorrat])[0]


MENGE = {"dezent": (2, 0.6), "normal": (4, 0.85), "viel": (9, 1.0)}


STEIGUNG_UEBER_AUFBAU = True     # ab 1.92: Wirbel und Riser laufen über den ganzen Aufbau-Teil (Schalter für den Beleg)
DROP_BRAUCHT_STEIGUNG = True     # ab 1.91: In den Drop geht es nie ohne etwas, das anschwillt (Schalter für den Beleg)
STEIGT = ("snare_build", "tom_build", "riser", "rauschen_hoch", "fill_gross")   # Bausteine, die über die Takte anschwellen
# Über den ganzen Aufbau gezogen wird nur der **Wirbel** – er macht die Wiederholung unhörbar. Die Riser bleiben, wo
# sie sind: Zieht man sie auch über den ganzen Teil, steigt die Energiekurve in ihrer zweiten Hälfte nicht mehr
# (tests/lied_test.py, gemessen in Techno „DJ-Werkzeug“: erste Hälfte 134,0 gegen zweite 132,4).
import os as _os
# Ab 1.93 aus: Das Aufbau-Muster bringt seinen eigenen steigenden Wirbel über vier Takte mit. Die zwei Wirbel-Blöcke
# waren der Behelf für den zwei Takte kurzen Aufbau – an ihrer Naht brach die Energie ein (Tekk „Mini-Drop“: 62,7 → 42,2).
# Hängt am selben Schalter wie das vier Takte lange Muster (TM_AUFBAU_VIER=0 bringt auch den Behelf zurück), damit sich
# der ganze Schritt in einem Zug abschalten und so der Beleg führen lässt.
WIRBEL_ZWEI_BLOECKE = _os.environ.get("TM_AUFBAU_VIER", "1") == "0"
WIRBEL_MAX = 8                   # so weit zurück darf die Steigerung im Aufbau höchstens reichen (Takte)
WIRBEL_FRUEH = 0.55              # so laut ist der frühe Wirbel im Verhältnis zum späten


def uebergang_waehlen(stil, von, nach, menge, zuletzt, r, T_von=16):
    """→ (Bündel-Name, [Bausteine]) für die Grenze zwischen zwei Teilen – oder (None, []). Bausteine wie in BUENDEL, mit der Menge
    gekürzt (dezent: das Wichtigste, viel: alles) und an die Länge des Teils angepasst (ein Riser über 8 Takte nur, wenn der Teil so
    lang ist)."""
    if menge == "aus" or not nach:
        return None, []
    pr = profil(stil)["ueb"]
    wahl = pr.get(nach) or []
    if von == nach and nach != "drop":
        wahl = [("weiter_fill", 1)] if nach not in ("breakdown", "outro") else []
    if not wahl:
        return None, []
    wahl2 = [(n, w) for n, w in wahl if n != zuletzt] or wahl
    name = r.choices([n for n, _ in wahl2], [w for _, w in wahl2])[0]
    hoechstens, st = MENGE.get(menge, MENGE["normal"])
    teile_ = []
    for art, vor, ab, dauer, s in BUENDEL[name]:
        if vor > max(1, T_von - 1):                             # passt nicht in den Teil: kürzer
            schrumpf = max(1, T_von - 1)
            dauer = max(4, int(dauer * schrumpf / vor))
            vor = schrumpf
        teile_.append([art, vor, ab, dauer, round(s * st, 3)])
    wichtig = {"snare_build": 0, "hallfahne": 0, "bandstopp": 0, "fill_gross": 0, "tom_build": 0, "riser": 1, "rauschen_hoch": 1, "rueckwaerts": 1,
               "rauschen_runter": 1, "einschlag": 2, "stille": 2, "kick_aus": 2, "becken": 3}
    if len(teile_) > hoechstens:
        teile_.sort(key=lambda x: wichtig.get(x[0], 5))
        teile_ = teile_[:hoechstens]
    if menge == "dezent":
        teile_ = [x for x in teile_ if x[0] != "einschlag"] or teile_[:1]
    if STEIGUNG_UEBER_AUFBAU and von == "aufbau" and nach == "drop" and menge != "aus":
        # Ab 1.92: Der Wirbel soll über den **ganzen** Aufbau laufen, nicht nur über seine letzten Takte. Ein Aufbau-Teil ist
        # 6 bis 10 Takte lang (gemessen in Tekk, Dark Psy und Psycore: 8), der Wirbel reicht aber nur 2 bis 4 Takte zurück –
        # die Takte davor liefen als blanker Groove durch, und weil die Muster zwei Takte lang sind, hörte man denselben Takt
        # zweimal, mit nichts als einer Filterfahrt darüber. Genau das hat der Nutzer gemeldet.
        # Verlängern lässt sich der vorhandene Wirbel nicht: Die Zusatz-Schicht des Kerns fasst 64 Schritte, also vier Takte
        # (engine.c, ZU_N). Darum kommt ein **zweiter**, früherer und leiserer Wirbel davor – zusammen eine durchgehende
        # Steigerung über den ganzen Teil, jeder Block für sich unter der Grenze.
        # Bündel ohne Wirbel („aufbau_techno“, „aufbau_kurz“, „aufbau_band“, „aufbau_sanft“) tragen einen Riser. Der ist ein
        # Klang, kein Zusatzmuster – seine Länge ist frei. Darum reicht er hier über den ganzen Aufbau, statt nach zwei oder
        # vier Takten anzufangen. (Gemessen: „aufbau_kurz“ setzte zwei Takte vor dem Drop ein, bei acht Takten Aufbau.)
        if not any(x[0] in ("snare_build", "tom_build") for x in teile_):
            for x in teile_:
                if x[0] in ("riser", "rauschen_hoch") and 1 <= x[1] < min(T_von - 1, WIRBEL_MAX):
                    lang_ = min(T_von - 1, WIRBEL_MAX)
                    x[3] = max(x[3], int(x[3] * lang_ / max(1, x[1])))
                    x[1] = lang_
        hat = [x for x in teile_ if x[0] in ("snare_build", "tom_build")]
        reicht = max([x[1] for x in hat] or [0])
        luecke = max(0, min(T_von - 1, WIRBEL_MAX) - reicht)
        # Ab 1.93 nicht mehr nötig und darum aus: Das Aufbau-Muster ist selbst vier Takte lang und bringt seinen eigenen,
        # über die ganze Länge steigenden Wirbel mit (generator.wirbel). Ein zweiter Block davor setzt an seiner Naht wieder
        # bei null an – gemessen in Tekk „Mini-Drop“ ein Einbruch mitten im Aufbau: 62,7 → 42,2. Der gestreckte **Riser**
        # oben bleibt; der ist ein Klang und läuft durch.
        if WIRBEL_ZWEI_BLOECKE and hat and luecke >= 2:
            art_ = hat[0][0]
            luecke = min(luecke, ZU_N // 16)                    # ein Zusatzmuster fasst 64 Schritte = vier Takte
            teile_.append([art_, reicht + luecke, 0, 16 * luecke, round(hat[0][4] * WIRBEL_FRUEH, 3)])
    if DROP_BRAUCHT_STEIGUNG and nach == "drop" and menge != "aus" and not any(x[0] in STEIGT for x in teile_):
        # Ein Aufbau muss **aufbauen** (ab 1.91). Zwei Bündel tragen nichts Steigendes – „aufbau_stopp“ (nur Stille und Becken)
        # und „weiter_rueck“ (nur ein Rückwärts-Becken). Beide sind als Wirkung richtig: Der Beat setzt vor dem Drop aus. Aber
        # ohne etwas, das über die Takte davor anschwillt, hört man im Aufbau nur dasselbe Muster noch einmal – der Teil ist
        # 6 bis 10 Takte lang und aus 2-Takt-Mustern gebaut, der Vorlauf läuft also dreimal gleich. Gemessen bekamen in
        # Hip-Hop 8 von 20, in Downtempo 12 von 20 und in Ambient-Techno 7 von 20 Übergängen in den Drop nichts Steigendes.
        # Darum kommt hier ein Rauschen dazu, das über die letzten Takte anschwillt – leise genug, dass die Stille wirkt.
        vor_ = max(2, min(4, max(1, T_von - 1)))
        teile_.append(["rauschen_hoch", vor_, 0, 16 * vor_, round(0.5 * st, 3)])
    return name, teile_


# ---------------------------------------------------------------------------------------------------------
# Die Regie im Lauf
# ---------------------------------------------------------------------------------------------------------
class Regie:
    """Hält, was geplant ist, und schickt es einen Takt im Voraus an den Kern. senden(**befehl) wie Ton.cmd."""

    def __init__(self, senden, saat=None):
        self.senden = senden
        self.r = random.Random(saat)
        self.verlauf = []                  # (Takt, Art, Name) – für die Messung und die Anzeige
        self.zuruecksetzen(senden_aus=False)

    def zuruecksetzen(self, senden_aus=True):
        if senden_aus:
            self.senden(c="regie_aus")
            self.senden(c="extra_maske", maske=0)
            self.senden(c="folge_b", n=0)
            self.senden(c="textur_aus")
        self.takt_key = None
        self.takt = 0                      # Takte seit dem Start (zählt jeden neuen Takt, den der Kern meldet)
        self.geplant_fuer = -1             # für welchen Takt schon geplant wurde
        self.belegt_bis = -1               # bis zu welchem Takt (einschließlich) ein Zusatzmuster liegt
        self.fill_zuletzt = None
        self.ueb_zuletzt = None
        self.ueb_plan = None               # (Teil-Kennung, Bündel, Bausteine)
        self.versatz_ist = {}
        self.kurz = []                     # (bis_takt, bis_schritt, (spur, art), wert): kurze Versätze (Echo-Wurf)
        self.text = ""
        self.lag = None
        self.versatz_zeit = 0.0
        self.textur_zeit = -9.0            # die Textur-Schicht (ab 1.67): wann zuletzt etwas geschickt wurde
        self.textur_ist = None
        self.extra_ist = None              # Extra-Spuren (ab 1.101): welche Maske der Kern zuletzt bekam
        self.aktiv = False
        self.b_ist = {"c": "folge_b", "n": 0}
        self.bogen_ist = {}                # Melodie-Verlauf: welcher Bogen je Variation zuletzt an den Kern ging (fehlt: der eigene)
        self.versatz_dazu = {}             # Versätze von außen (siehe tick)

    # -- Senden --
    def _zusatz(self, f, ab, laenge):
        maske, stumm, d = zusatz_bytes(f["spuren"], f["still"], ab, laenge)
        if maske:
            self.senden(c="zusatz", maske=maske, stumm=stumm, ab=ab, len=laenge, d=d.hex())

    def _klang(self, art, ab, dauer, st):
        if art in KLANG:
            self.senden(c="regie_klang", art=KLANG[art], ab=int(ab), dauer=int(max(1, dauer)), st=float(st))

    # -- je Bild --
    def tick(self, projekt, einst, z, lied=None, jetzt=0.0, pausiert=False, versatz_dazu=None):
        """z: Zustand des Kerns · lied: (pos, rest) der Kette oder None · pausiert: Würfel-Übergang läuft (dann ruht die Regie).
        versatz_dazu: Versätze von außen ({(Spur, Art): Wert}, z. B. „Tekk hört zu“, mitspiel.py) – sie kommen zuletzt dazu,
        damit die Regie sie nicht gleich wieder überschreibt: Pegel und Dichte malgenommen, alles andere addiert."""
        self.versatz_dazu = dict(versatz_dazu or {})
        spielt = bool(z is not None and z[0] > 0.5)
        if not spielt or pausiert:
            if self.aktiv:
                self.zuruecksetzen(senden_aus=True)
            self.text = ""
            return
        self.aktiv = True
        stil = projekt.get("stil") or "Tekk"
        m, schritt, im_muster = int(z[2]), int(z[1]), int(z[18])
        key = (m, im_muster)
        neu_takt = key != self.takt_key
        if neu_takt:
            if self.takt_key is not None:
                self.takt += 1
            self.takt_key = key
        tpp = takte_je_durchlauf(projekt, m) if 0 <= m < len(projekt.get("muster", [])) else 1
        im_lauf = (schritt // 16) % max(1, tpp)
        l = lage(projekt, lied[0], lied[1], im_lauf) if lied and lied[0] >= 0 else None
        if l and l["teil"]["eintraege"] and projekt["kette"][lied[0]] != m:
            l = None                                             # (die Kette hat schon das nächste vorgemerkt, es klingt aber noch das alte)
        self.lag = l
        self.text = anzeige_text(l)
        e = {k: einst.get(k, v) for k, v in STANDARD.items()}
        # ---- planen: einmal je Takt, früh im Takt (später ist zu knapp – dann lieber nichts) ----
        if self.geplant_fuer != self.takt and (schritt % 16) <= 10:
            self.geplant_fuer = self.takt
            self._planen(projekt, stil, m, l, e)
            self._boegen(projekt, m, lied if l else None, im_lauf, tpp, e)
            self._extra(projekt, m, l)
            self._b_teil(projekt, l, e)
            self._effekte(projekt, l, e)
        # ---- kurze Versätze und die Entwicklung (ein paar Mal je Sekunde) ----
        if jetzt - self.versatz_zeit >= 0.2 or neu_takt:
            self.versatz_zeit = jetzt
            self._versatz(stil, l, e, schritt, projekt, float(z[51]) if len(z) > 51 else 0.0)
        # ---- die Textur-Schicht (ab 1.67): viermal je Sekunde den nächsten Punkt ihrer Bewegung schicken ----
        if jetzt - self.textur_zeit >= 0.25:
            self.textur_zeit = jetzt
            self._textur(projekt, l, jetzt)

    def _extra(self, projekt, m, l):
        """Wer von den Extra-Spuren spielt im nächsten Takt? Der Kern übernimmt die Maske am Taktanfang."""
        if _extra is None or not projekt.get("extra"):
            maske = 0
        else:
            teil, takt = None, 0
            if l:
                teil, takt = l["teil"]["_i"], l["b"] + 1
                if takt >= l["T"]:                                   # der nächste Takt gehört schon dem nächsten Teil
                    teil, takt = (l["naechstes"]["_i"], 0) if l["naechstes"] else (teil, 0)
                if projekt.get("kette_teil_zu") not in (None, list(projekt.get("kette") or [])):
                    teil = None                                      # von Hand umgebaute Kette: nach der Rolle der Variation
            maske = _extra.maske_fuer(projekt, teil, takt, m)
        if self.extra_aus:
            maske &= ~self.extra_aus
        self.extra_ist = maske                                       # (jeden Takt neu: so stimmt sie auch, wenn die Oberfläche dazwischen
        self.senden(c="extra_maske", maske=maske)                    # den ganzen Track neu geschickt hat)

    def _effekte(self, projekt, l, e):
        """Beginnt im nächsten Takt ein mitgewürfelter Effekt? Nur im laufenden Lied – und nicht auf Trommeln, die gerade einen Fill spielen."""
        if _effekte is None or not l or e.get("effekte") == "aus" or l["b"] + 1 >= l["T"] or projekt.get("kette_teil_zu") not in (None, list(projekt.get("kette") or [])):
            return
        for b in _effekte.befehle(projekt, l["teil"]["_i"], l["b"] + 1, e.get("effekte")):
            name = b.pop("name")
            if self.belegt_bis >= self.takt + 1 and b["maske"] & 14:
                continue
            self.senden(**b)
            self.verlauf.append((self.takt + 1, "effekt", name))

    def _signatur(self, projekt, nach, e, m):
        """Der Signatur-Moment des Tracks, wenn als Nächstes ein Drop kommt – sonst None"""
        if _komp is None or nach != "drop" or e["signatur"] == "aus" or not projekt.get("signatur"):
            return None
        return _komp.signatur_takt(projekt, m)

    def _signatur_senden(self, sig):
        ziel = self.takt + 1
        if self.belegt_bis < ziel and (sig["spuren"] or sig["still"]):       # (liegt ein Wirbel darauf, steckt er schon darin)
            ab = sig["ab"]
            maske, stumm, by = zusatz_bytes(sig["spuren"], sig["still"], ab, 16 - ab)
            self.senden(c="zusatz", maske=maske, stumm=stumm, ab=ab, len=16 - ab, d=by.hex())
            self.belegt_bis = ziel
        for art, ab, dauer, st in sig["klaenge"]:
            self._klang(art, ab, dauer, st)
        if _effekte is not None:
            for art, spuren, ab, dauer, st, rate in sig["fx"]:
                self.senden(c="fx", maske=sum(1 << t for t in spuren), art=_effekte.ARTEN[art], ab=ab, dauer=dauer, st=st, rate=rate)
        self.verlauf.append((ziel, "signatur", "signatur"))

    def _boegen(self, projekt, m, lied, im_lauf, tpp, e):
        """Beginnt im nächsten Takt ein neuer Bogen der Melodie? Dann geht er jetzt an den Kern (er übernimmt am Phrasenende)."""
        if _verlauf is None:
            return
        kette = projekt.get("kette") or []
        an = lied is not None and e["verlauf"] != "aus" and M.spielmethode(projekt) == "bogen" and _verlauf.gueltig(projekt)
        if not an:
            for m_, nr in list(self.bogen_ist.items()):      # abgeschaltet oder Kette umgebaut: zurück zum Bogen der Variation
                if nr >= 0 and m_ < len(projekt.get("muster") or []):
                    for b in M.befehle_lang(projekt, m_, gleich=False):
                        self.senden(**b)
            self.bogen_ist = {}
            return
        pos, rest = int(lied[0]), max(1, int(lied[1]))
        n_ges = max(1, int((list(projekt.get("kette_n") or []) + [1] * 32)[pos]))
        takt = max(0, n_ges - rest) * tpp + im_lauf + 1      # der nächste Takt dieses Eintrags
        if takt >= n_ges * tpp:
            pos, takt = (pos + 1) % len(kette), 0
        nr, seit = _verlauf.bogen_fuer(projekt, pos, takt)
        m_ = kette[pos]
        if nr >= 0 and M.bogen_von(projekt, m_) is None:      # von Hand geänderte Melodie: ihr Bogen ruht, der Verlauf auch
            nr = -1
        if self.bogen_ist.get(m_, -1) != nr or (nr >= 0 and (takt - seit) % 4 == 0):   # (alle vier Takte erneut: stimmt auch nach einem neuen Stand)
            self.bogen_ist[m_] = nr
            for b in M.befehle_verlauf(projekt, m_, nr):
                self.senden(**b)

    def _b_teil(self, projekt, l, e):
        """Die Akkordfolge des nächsten Takts: die eigene oder die des B-Teils (der Kern wechselt am Taktanfang)"""
        if _komp is None:
            return
        teil, takt = None, 0
        if l and e["b_teil"] != "aus" and projekt.get("kette_teil_zu") in (None, list(projekt.get("kette") or [])):
            teil, takt = l["teil"]["_i"], l["b"] + 1
            if takt >= l["T"]:
                teil, takt = (l["naechstes"]["_i"], 0) if l["naechstes"] else (None, 0)
        b = _komp.b_fuer(projekt, teil, takt)
        if b != self.b_ist or b["n"]:                                # (läuft er, jeden Takt neu: so stimmt es auch nach einem Neustart des Kerns)
            self.b_ist = b
            self.senden(**b)

    extra_aus = 0                          # von außen angehalten (Bits): „Tekk hört zu“ macht der Handpan Platz

    def _planen(self, projekt, stil, m, l, e):
        r = self.r
        if l:
            b, T, rolle = l["b"], l["T"], l["teil"]["rolle"]
            nach = l["naechstes"]["rolle"] if l["naechstes"] else None
            kennung = (l["nr"], self.takt - b)
            bis_ende = T - (b + 1)                               # der nächste Takt ist der so-vielte vor dem Ende (1 = der letzte des Teils)
        else:
            b, T, rolle, nach, kennung, bis_ende = self.takt, 0, "groove", None, None, None
        naechster = self.takt + 1
        # ---- Übergang an der Teilgrenze ----
        ueb_zusatz = False
        if l and nach and e["uebergaenge"] != "aus":
            if not self.ueb_plan or self.ueb_plan[0] != kennung:
                name, bausteine = uebergang_waehlen(stil, rolle, nach, e["uebergaenge"], self.ueb_zuletzt, r, T)
                if self._signatur(projekt, nach, e, m):          # der letzte Takt gehört dem Signatur-Moment des Tracks
                    bausteine = [x for x in bausteine if not (x[1] == 1 and x[0] in ("stille", "kick_aus", "fill_gross", "tom_build", "bandstopp", "rueckwaerts"))]
                    name = name or "signatur"
                self.ueb_plan = (kennung, name, bausteine, set())
                if name:
                    self.ueb_zuletzt = name
            _, name, bausteine, erledigt = self.ueb_plan
            for i, (art, vor, ab, dauer, st) in enumerate(bausteine):
                if i in erledigt:
                    continue
                # „vor“ Takte vor der Grenze beginnt er: der nächste Takt ist der bis_ende-letzte des Teils; vor=0 = Eins des neuen Teils
                if vor >= 1 and bis_ende == vor:
                    erledigt.add(i)
                    stille = next(((x[2], x[3]) for x in bausteine if x[0] == "stille"), None) if art == "snare_build" else None
                    self._baustein(projekt, stil, m, art, ab, dauer, st, vor, rolle, stille, e["fill_groesse"], self._signatur(projekt, nach, e, m))
                    if art in ("snare_build", "stille", "kick_aus", "fill_gross", "tom_build"):
                        ueb_zusatz = True
                elif vor == 0 and bis_ende == 1:                 # der nächste Takt ist der letzte: Eins-Klänge für die Eins danach
                    erledigt.add(i)
                    if art in KLANG:
                        self._klang(art, 16 + ab, dauer if art not in ("hallfahne", "rauschen_runter") else dauer, st)
                        self.verlauf.append((self.takt + 2, "übergang", art))
            sig = self._signatur(projekt, nach, e, m)
            if sig:
                if bis_ende == 1 and "signatur" not in erledigt:
                    erledigt.add("signatur")
                    self._signatur_senden(sig)
                ueb_zusatz = ueb_zusatz or bis_ende <= 1
            if any(x[0] in ("snare_build", "stille", "kick_aus", "fill_gross", "tom_build") and x[1] >= bis_ende for x in bausteine):
                ueb_zusatz = True                                # (die letzten Takte gehören dem Übergang – dort kein Phrasen-Fill)
        if naechster <= self.belegt_bis or ueb_zusatz:
            return
        # ---- Fill an der Phrasengrenze ----
        if e["fills"] == "aus":
            return
        takt_ende = (b + 2) if l else (self.takt + 2)            # der nächste Takt schließt so viele Takte ab
        if l and b + 1 >= T - 1 and e["uebergaenge"] != "aus" and nach:
            return                                               # der letzte Takt des Teils gehört dem Übergang
        stufe = grenze_stufe(stil, takt_ende)
        if l and b + 1 == T - 1 and e["uebergaenge"] == "aus":
            stufe = max(stufe, 2)                                # ohne Übergänge markiert wenigstens ein Fill das Teil-Ende
        ctx = _kontext(projekt, m)
        name = fill_waehlen(stil, stufe, e["fills"], e["fill_groesse"], self.fill_zuletzt, r, rolle, ctx["leer"])
        if not name:
            return
        name = self._aus_dem_motiv(projekt, m, ctx, name, stufe, e, l)
        f = fill_bauen(name, ctx, r)
        self._fill_senden(f, naechster)

    def _aus_dem_motiv(self, projekt, m, ctx, name, stufe, e, l):
        """Rund ein Drittel der Fills spricht das Motiv des Tracks (ab 1.104): auf den Trommeln oder als Antwort im Bass – nie zweimal
        hintereinander, nie in einem leeren Teil und nicht bei „Fill-Größe klein“"""
        mo = ctx.get("motiv")
        if not mo or ctx["leer"] or stufe < 2 or e["motiv_fills"] == "aus" or e["fill_groesse"] == "klein" or str(self.fill_zuletzt).startswith("motiv"):
            return name
        if projekt.get("stil") == "Dub" or self.r.random() > 0.4:
            return name
        rolle = l["teil"]["rolle"] if l else "groove"
        if ctx["snare_da"] and self.r.random() < 0.55 or rolle in ("breakdown", "intro", "outro"):
            return ("motiv_gross" if stufe == 3 and e["fill_groesse"] != "klein" else "motiv") if rolle in ("groove", "drop") else name
        ctx["bass_antwort"] = _komp.bass_antwort(projekt, m, mo)
        return "motiv_bass" if ctx["bass_antwort"] else name

    def _fill_senden(self, f, ziel_takt, art="fill"):
        fenster = _fill_fenster(f)
        if fenster:
            ab, laenge = fenster
            self._zusatz(f, ab, laenge)
            self.belegt_bis = ziel_takt
        for k_art, pos, dauer, st in f["klaenge"]:
            self._klang(k_art, pos, dauer, st)
        for pos, dauer, spur, v_art, wert in f["versatz"]:
            self.kurz.append((ziel_takt, pos, ziel_takt + (pos + dauer) // 16, (pos + dauer) % 16, (spur, v_art), wert))
        self.fill_zuletzt = f["name"]
        self.verlauf.append((ziel_takt, art, f["name"]))

    # -- „Tekk hört zu“: die Antwort als Zusatzmuster auf der Melodie-Spur (mitspiel.py) --
    def antwort_frei(self):
        """Liegt im nächsten Takt schon ein Fill oder ein Build? Dann wartet die Antwort einen Takt."""
        return self.aktiv and self.belegt_bis < self.takt + 1

    def antwort_senden(self, spuren, laenge):
        """spuren: {Spur: {Schritt: Schritt-Liste}} – beginnt am nächsten Taktanfang, dauert „laenge“ Schritte (≤ 64).
        Die gespeicherte Variation bleibt, wie sie ist; der Kern verankert es taktgenau."""
        laenge = max(1, min(ZU_N, int(laenge)))
        maske, stumm, d = zusatz_bytes(spuren, {}, 0, laenge)
        if not maske:
            return False
        self.senden(c="zusatz", maske=maske, stumm=stumm, ab=0, len=laenge, d=d.hex())
        self.belegt_bis = max(self.belegt_bis, self.takt + max(1, (laenge + 15) // 16))
        self.verlauf.append((self.takt + 1, "antwort", f"{laenge} Schritte"))
        return True

    def antwort_aus(self):
        """Keine neuen Antwort-Töne mehr (klingende laufen aus) – das Muster spielt wieder."""
        self.senden(c="zusatz_aus")
        self.belegt_bis = min(self.belegt_bis, self.takt)

    def _baustein(self, projekt, stil, m, art, ab, dauer, st, vor, rolle, stille=None, groesse="gemischt", sig=None):
        """Ein Baustein eines Übergangs beginnt im nächsten Takt (ab Schritt „ab“)."""
        ziel = self.takt + 1
        ctx = _kontext(projekt, m)
        if art in KLANG:
            self._klang(art, ab, dauer, st)
        elif art == "snare_build":
            # Snare-Build: Viertel → Achtel → Sechzehntel → Zweiunddreißigstel, immer lauter; die letzte Sechzehntel bleibt frei (Luft)
            n = max(16, min(ZU_N, dauer))
            d = {}
            for j in range(n):
                x = j / float(n)
                teil = 4 if x < 0.25 else (2 if x < 0.5 else 1)
                if j % teil:
                    continue
                if j >= n - 1:
                    continue
                d[j] = _s(54 + 64 * x, ratch=2 if x >= 0.75 else 1)
            still = {}
            if n >= 32 and stil not in ("Psytrance", "Dark Psy", "Psycore", "Hi-Tech", "Psy-Bounce"):
                still[0] = list(range(n - 8, n))                 # (die Kick setzt am Ende des Builds aus – bei Psy rollt sie durch)
            if stille:                                           # die Stille vor dem Drop gehört mit hinein: alles (außer Effekten) schweigt
                s_ab, s_d = stille
                for t in range(M.NT):
                    if t != 7:
                        still.setdefault(t, [])
                        still[t] = sorted(set(still[t]) | set(range(n - 16 + s_ab, min(n, n - 16 + s_ab + s_d))))
                d = {j: v for j, v in d.items() if j < n - 16 + s_ab}
            spuren_ = {1: d}
            if sig:                                              # der Signatur-Moment liegt auf dem letzten Takt des Wirbels
                o, s_ab = n - 16, sig["ab"]
                spuren_[1] = {j: v for j, v in d.items() if j < o + s_ab}
                still.pop(0, None)
                for t, schritte_ in sig["spuren"].items():
                    ziel_d = spuren_.setdefault(t, {j: _s(k=K_DURCH) for j in range(o + s_ab)})
                    ziel_d.update({o + j: v for j, v in schritte_.items()})
                if not sig["spuren"] and 1 not in sig["still"]:  # (Stottern, Sog, Band-Stopp brauchen Stoff: der Wirbel läuft durch)
                    spuren_[1] = d
                for t, wo_ in sig["still"].items():
                    still[t] = sorted(set(still.get(t, [])) | {o + j for j in wo_})
            maske, stumm, by = zusatz_bytes(spuren_, still, 0, n)
            self.senden(c="zusatz", maske=maske, stumm=stumm, ab=0, len=n, d=by.hex())
            self.belegt_bis = ziel + (n - 1) // 16
        elif art in ("stille", "kick_aus"):
            spuren = range(M.NT) if art == "stille" else (0,)
            still = {t: list(range(ab, min(16, ab + dauer))) for t in spuren if t != 7 or art == "kick_aus"}
            if self.belegt_bis >= ziel:
                return                                           # ein Build liegt schon darauf (er hat seine eigene Luft am Ende)
            maske, stumm, by = zusatz_bytes({}, still, ab, 16 - ab)
            self.senden(c="zusatz", maske=maske, stumm=stumm, ab=ab, len=16 - ab, d=by.hex())
            self.belegt_bis = ziel
        elif art in ("fill_gross", "tom_build"):
            g_ = "mittel" if groesse == "klein" else "groß"     # (Fill-Größe „klein“: am Teil-Ende höchstens ein mittlerer)
            kand = [n for n, _ in profil(stil)["vorrat"][g_] if n != self.fill_zuletzt] or ["wirbel"]
            # „tom_build“ am Teil-Ende: sonst zweimal hintereinander derselbe Fill, wenn zwei Teile nacheinander so enden
            # (seit 1.68 fällt das auf, weil die Teil-Längen gewürfelt werden und darum öfter zwei gleiche Enden treffen).
            name = art if (art == "tom_build" and groesse != "klein" and self.fill_zuletzt != "tom_build") else self.r.choice(kand)
            if ctx["leer"]:
                name = "rueckwaerts_becken" if self.fill_zuletzt != "rueckwaerts_becken" else "rueckwaerts"
            f = fill_bauen(name, ctx, self.r)
            if self.belegt_bis >= ziel:
                for art_, pos, dauer_, st_ in f["klaenge"]:
                    self._klang(art_, pos, dauer_, st_)
                return
            self._fill_senden(f, ziel, "teilfill")
            return
        self.verlauf.append((ziel, "übergang", art))

    def _versatz(self, stil, l, e, schritt, projekt=None, bogen_stelle=0.0):
        w = {}
        stufe = {"aus": 0.0, "sanft": 0.5, "stark": 1.0}.get(e["entwicklung"], 0.5)
        if stufe > 0 and _ch is not None and projekt is not None:
            # Der Track-Charakter entscheidet mit, wie weit die Regie ausschlägt: „Erzähler“ atmet weit, „Maschinenraum“
            # bleibt flach. Die Einstellung des Nutzers bleibt die Obergrenze – gedeckelt auf 1,0, damit „sanft“ nie lauter
            # wirkt als „stark“.
            stufe = min(1.0, stufe * float(_ch.fuer(projekt).get("entw", 1.0)))
        if l and (stufe > 0 or e["uebergaenge"] != "aus"):
            x = (l["b"] + (schritt % 16) / 16.0) / max(1.0, float(l["T"]))
            w = entwicklung(stil, l["teil"]["rolle"], x, stufe, l["T"], l["b"], uebergaenge=e["uebergaenge"] != "aus")
            if stufe <= 0:                                       # nur die Filter-Öffnung der Übergänge
                w = {k: v for k, v in w.items() if k == (SUMME, "cut")}
        # Spielmethode „Bögen“: der Kern meldet, wo im Bogen die Melodie steht (Takt ab 1 + Länge/1000) – ihr Filter öffnet sich zum
        # Höhepunkt und schließt sich danach etwas, der Pegel geht einen Hauch mit, am Ende etwas mehr Hall (ruhig → drängend → gelöst)
        if _bogen is not None and projekt is not None and stufe > 0 and bogen_stelle >= 1.0 and M.spielmethode(projekt) == "bogen":
            takt_b = int(bogen_stelle) - 1
            laenge_b = int(round((bogen_stelle - int(bogen_stelle)) * 1000.0))
            if laenge_b >= 8:
                for ziel, v in _bogen.verlauf(projekt, takt_b, laenge_b, (schritt % 16) / 16.0).items():
                    w[ziel] = round(w.get(ziel, RV_NEUTRAL[ziel[1]]) * v, 4) if ziel[1] == "vol" else round(w.get(ziel, 0.0) + v * (0.8 + 0.4 * stufe), 4)
        # Der Bass-Bogen (ab 1.67): der Bass bekommt je Teil seine eigene Filterfahrt – im Intro schält er sich heraus,
        # im Aufbau fährt das Filter auf, im Drop wandert es langsam (bei Dark Psy und Hi-Tech das halbe Genre), im
        # Breakdown und im Outro zieht es zu. Genau wie der Bogen der Melodie: ein Versatz auf Spur 4, kein neuer Regler.
        if _bassbogen is not None and projekt is not None and l and (stufe > 0 or e["uebergaenge"] != "aus"):
            x_ = (l["b"] + (schritt % 16) / 16.0) / max(1.0, float(l["T"]))
            for ziel, v in _bassbogen.verlauf(projekt, stil, l["teil"]["rolle"], x_, l["b"], l["T"]).items():
                w[ziel] = round(w.get(ziel, 0.0) + v * (0.7 + 0.3 * stufe), 4)
        # Versätze von außen („Tekk hört zu“): Pegel und Dichte malgenommen, alles andere addiert – zuletzt, damit die
        # Entwicklung der Regie sie nicht überschreibt (siehe tick(versatz_dazu=…))
        for ziel, v in (self.versatz_dazu or {}).items():
            art = ziel[1]
            if art in ("vol", "dichte"):
                w[ziel] = round(w.get(ziel, RV_NEUTRAL[art]) * float(v), 4)
            else:
                w[ziel] = round(w.get(ziel, 0.0) + float(v), 4)
        jetzt_k = (self.takt, schritt % 16)
        rest = []
        for von_t, von_s, bis_t, bis_s, ziel, wert in self.kurz:
            if (bis_t, bis_s) <= jetzt_k:
                continue
            rest.append((von_t, von_s, bis_t, bis_s, ziel, wert))
            if (von_t, von_s) <= jetzt_k:
                w[ziel] = max(w.get(ziel, 0.0), wert)
        self.kurz = rest
        # (ab 1.46) Der Würfel sagt je Synth-Stimme, wie weit Filter und Resonanz noch aufgehen dürfen, ohne dass sie hörbar zu einer
        # verbannten Sorte wird (projekt["synth_raum"], generator.synth_bann) – Entwicklung und Bogen bleiben darunter.
        raum = (projekt or {}).get("synth_raum") if isinstance((projekt or {}).get("synth_raum"), dict) else None
        if raum:
            for (spur_, art_), v_ in list(w.items()):
                grenze = raum.get(str(spur_))
                if grenze and art_ in ("cut", "res"):
                    try:
                        w[(spur_, art_)] = min(v_, max(0.0, float(grenze[0 if art_ == "cut" else 1])))
                    except (TypeError, ValueError, IndexError):
                        pass
        # Teil ohne Melodie (ab 1.66): stumm, nicht leise – Pegel und Dichte der Melodie-Spur auf 0. Steht ganz am Ende, damit
        # weder Entwicklung noch Bogen noch „Tekk hört zu“ die Stille wieder aufreißen. Die zweite Stimme hängt im Kern an
        # denselben Versätzen und schweigt mit (engine.c: tr = ti < NT ? ti : 5).
        if l and (l.get("teil") or {}).get("ohne_melodie"):
            w[(5, "vol")] = 0.0
            w[(5, "dichte")] = 0.0
        senden = []
        for ziel in set(self.versatz_ist) | set(w):
            spur, art = ziel
            v = w.get(ziel, RV_NEUTRAL[art])
            if abs(v - self.versatz_ist.get(ziel, RV_NEUTRAL[art])) >= 0.004 or (ziel not in w and ziel in self.versatz_ist):
                senden.append([spur, RV[art], round(v, 4)])
                if ziel in w:
                    self.versatz_ist[ziel] = v
                else:
                    self.versatz_ist.pop(ziel, None)
        if senden:
            self.senden(c="regie_versatz", w=senden)

    def _textur(self, projekt, l, jetzt):
        """Die Textur-Schicht (ab 1.67): sie wird nicht gespielt, sondern gefahren. textur.py rechnet, wo sie gerade steht
        (eine Summe von Schwingungen mit krummen Dauern – sie kehrt nie wieder), die Regie schickt den Punkt an den Kern,
        der Kern glättet ihn und macht daraus Klang. Im Break ist sie am deutlichsten, im Drop steht sie hinter der Musik."""
        if _textur is None:
            return
        t = _textur.fuer(projekt or {})
        if not t:
            if self.textur_ist is not None:
                self.textur_ist = None
                self.senden(c="textur_aus")
            return
        rolle = l["teil"]["rolle"] if l else "groove"
        x = (l["b"] / max(1.0, float(l["T"]))) if l else 0.0
        b = _textur.befehl(t, jetzt, rolle, x)
        if not b:
            return
        b["tief"] = float(t.get("tief", 220.0))
        alt = self.textur_ist
        if alt is None or any(abs(float(b[k]) - float(alt.get(k, -9))) >= (0.000004 if k == "vol" else 0.004)
                              for k in ("vol", "farbe", "korn", "hall", "breite")):
            self.textur_ist = b
            self.senden(**b)


def menue_text(einst, key):
    titel, werte = TEXTE[key]
    return werte.get(einst.get(key, STANDARD[key]), einst.get(key, STANDARD[key]))
