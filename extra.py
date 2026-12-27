# -*- coding: utf-8 -*-
"""Die Extra-Spuren (ab 1.101): vier weitere Instrumente neben den acht Spuren – und ein Plan, wann welches spielt.

Warum. Ein fertiges Stück lebt davon, dass etwas dazukommt: eine zweite Melodie im zweiten Drop, eine Kalimba-Figur unter dem
Hook, Congas ab der Hälfte, ein Cello im Breakdown. Bis 1.100 hatte jeder Track acht Spuren und eine leise zweite Stimme – der
zweite Drop klang darum fast wie der erste.

Was es gibt (je Track vier Spuren, je Stil eigene Instrumente, alles Aufnahmen aus dem Klangvorrat):
  Zweite Melodie   ein eigenes Thema mit eigenem Instrument. Spielt der Hook dicht, singt sie lange Töne darüber oder darunter;
                   lässt er Platz, antwortet sie in seine Lücken. Im Breakdown darf sie allein stehen
  Begleitfigur     eine kurze, gezupfte Figur aus Akkordtönen, die sich wiederholt (Ostinato)
  Halteton         ein langer Ton, der mit den Akkorden wandert (Streicher, Bläser, Fläche)
  Percussion       Hand- und Kleinpercussion in den Lücken der eigenen Percussion-Spur
  Akzent           ein einzelner Schlag an der großen Phrase (Gong, Glocke, Bläser)
Melodie, Figur und Percussion sind immer dabei, dazu Halteton oder Akzent.

Damit es nicht voll wird, spielen nie alle vier. Der Plan (plan_bauen) sagt je Liedteil, wer dabei ist, und in langen Teilen auch,
wann jemand dazukommt:
  · gleichzeitig höchstens zwei, nur im letzten Drop drei – in Psycore nur dort überhaupt mehr als zwei („höchstens eine
    Variation dicht“)
  · im Aufbau niemand: was vor dem Drop fehlt, macht ihn groß
  · der zweite Drop hat andere Gäste als der erste
  · spielt die zweite Melodie, schweigt die zweite Stimme (zweit.py) – sonst wären es drei Melodien auf einmal

Technik: engine.c, E.t[XW + i]. Jede Extra-Spur hat eine Leitspur und schweigt mit ihr (Melodie weg, Drums weg, Break, Solo, Fills).
Die acht Spuren, das Muster und die Bedienung bleiben, wie sie sind. Alles hier kommt aus einem eigenen Würfel: dieselbe Saat gibt
dieselben acht Spuren wie ohne dieses Modul. Reine Rechnung (kein Gerät, kein Ton) – läuft unverändert in der Handy-Fassung.
"""
import math
import random as _random

import bogen as _bogen
import melodie as _mel
import modell as M
import zweit as _zweit
try:
    import klang as _klang
except ImportError:                      # pragma: no cover
    _klang = None
try:
    import geschmack as _geschmack
except ImportError:                      # pragma: no cover
    _geschmack = None
try:
    import schliff as _schliff
except ImportError:                      # pragma: no cover
    _schliff = None

ANZAHL = 4
ROLLEN = ("melodie", "figur", "halte", "perc", "akzent")
ROLLEN_TEXT = {"melodie": "Zweite Melodie", "figur": "Begleitfigur", "halte": "Halteton", "perc": "Percussion", "akzent": "Akzent"}
LEIT = {"melodie": 5, "figur": 6, "halte": 6, "perc": 3, "akzent": 7}          # mit welcher Spur sie schweigt und atmet

# ---------------------------------------------------------------------------------------------------------
# Instrumente je Stil (Familien aus samples/, die erste Wahl zuerst; „raus“ aus den Bewertungen gilt auch hier)
# ---------------------------------------------------------------------------------------------------------
STIL = {
    # Psy-Familie: Welt-Instrumente und tiefe Streicher tragen, Holz und Fell statt Blech
    "Psytrance": dict(melodie=["saite Sitar", "blas Bassflöte", "blas Altflöte", "streich Violine", "saite Psalter", "blas Klarinette"],
                      figur=["ton Kalimba", "saite Koto", "ton Mbira", "saite Zupfer", "ton Zungentrommel"], halte=["streich Celli", "saite Tanpura", "atmo Fläche warm", "atmo Streicher weich"],
                      perc=["perc Darbuka", "perc Conga echt", "perc Djembe", "hat Shaker klein", "perc Bongo"], akzent=["fx Gong", "ton Klangschale", "fx Chimes"], vier=("halte", "akzent")),
    "Dark Psy": dict(melodie=["streich Celli", "saite Sitar", "blas Bassflöte", "blas Klarinette", "saite Cello", "blas Fagott", "saite Psalter Bogen kurz"],
                     figur=["ton Mbira", "ton Kalimba weich", "ton Balafon", "saite Koto", "ton Marimba"], halte=["streich Celli Tremolo", "atmo Drone", "blas Didgeridoo", "saite Tanpura"],
                     perc=["perc Holz weich", "perc Rahmentrommel", "perc Holzblock", "perc Schlitztrommel", "perc Metall"], akzent=["fx Gong", "ton Klangschale", "perc Pauke", "fx Echo Tropfen"], vier=("halte", "akzent")),
    "Psycore": dict(melodie=["streich Celli", "saite Cello", "blas Bassflöte", "blas Fagott", "blas Klarinette", "saite Sitar", "blas Horn"],
                    figur=["ton Mbira", "ton Kalimba weich", "ton Marimba", "saite Koto", "ton Zungentrommel"], halte=["streich Celli Tremolo", "atmo Dröhnen", "blas Didgeridoo", "atmo Streicher weich"],
                    perc=["perc Holz weich", "perc Schlitztrommel", "perc Rahmentrommel gedämpft", "perc Darbuka"], akzent=["fx Gong", "perc Pauke", "ton Klangschale"], vier=("halte", "halte", "akzent")),
    "Hi-Tech": dict(melodie=["saite Koto", "blas Klarinette", "ton Vibraphon", "saite Sitar", "blas Altflöte"],
                    figur=["ton Kalimba", "ton Mbira", "ton Xylophon", "saite Dan Tranh", "ton Balafon"], halte=["streich Celli", "atmo Fläche Glas", "atmo Metall"],
                    perc=["perc Holzblock", "perc Glitch Blip", "perc Bongo", "perc Klick"], akzent=["fx Echo Tropfen", "fx Glitch Stotter", "ton Klangschale"], vier=("akzent", "halte")),
    "Psy-Bounce": dict(melodie=["saite E-Gitarre", "blas Tenorsax", "taste Rhodes", "blas Trompete Dämpfer", "ton Vibraphon"],
                       figur=["ton Kalimba", "taste Clavi", "ton Marimba", "saite E-Gitarre kurz"], halte=["streich Celli", "atmo Fläche warm", "taste Orgel leise"],
                       perc=["perc Bongo", "perc Conga echt", "hat Shaker klein", "perc Cajon"], akzent=["blas Bläsersatz", "fx Gong", "ton Röhrenglocke"], vier=("akzent", "halte")),
    # Tekk, Hardtekk: E-Gitarre, Sax, Orgel, Klavier – dazu Kuhglocke und Handtrommeln
    "Tekk": dict(melodie=["saite E-Gitarre", "blas Tenorsax", "taste E-Piano", "streich Violine", "blas Trompete Dämpfer", "taste Klavier alt", "blas Klarinette"],
                 figur=["taste Clavi", "ton Marimba", "streich Celli Pizzicato", "saite E-Gitarre kurz", "ton Vibraphon", "taste Cembalo"], halte=["streich Celli", "taste Orgel leise", "atmo Fläche warm"],
                 perc=["perc Kuhglocke", "perc Conga echt", "perc Bongo", "hat Tamburin", "hat Shaker klein"], akzent=["blas Bläsersatz", "ton Röhrenglocke", "fx Gong", "perc Amboss"], vier=("akzent", "halte")),
    "Hardtekk": dict(melodie=["saite E-Gitarre", "blas Posaune", "streich Celli", "taste Klavier alt", "blas Horn"],
                     figur=["streich Celli Pizzicato", "taste Clavi", "ton Marimba", "taste Cembalo"], halte=["streich Celli Tremolo", "taste Orgel leise"],
                     perc=["perc Metall", "perc Bremstrommel", "perc Kuhglocke", "perc Conga echt"], akzent=["perc Amboss", "blas Bläsersatz", "perc Pauke"], vier=("akzent", "halte")),
    "Techno": dict(melodie=["taste Rhodes", "ton Vibraphon", "taste E-Piano", "blas Trompete Dämpfer", "streich Celli"],
                   figur=["ton Marimba", "taste Clavi", "ton Kalimba", "taste Marimba weich"], halte=["taste Truhenorgel", "streich Celli", "atmo Fläche Glas"],
                   perc=["perc Conga echt", "hat Shaker klein", "perc Claves", "perc Metall", "hat Ride Akustik"], akzent=["fx Echo Tropfen", "ton Röhrenglocke", "fx Gong"], vier=("halte", "akzent")),
    "Acid": dict(melodie=["taste Rhodes", "saite Nylon", "ton Vibraphon", "taste E-Piano", "blas Klarinette"],
                 figur=["ton Marimba", "taste Clavi", "ton Kalimba"], halte=["streich Celli", "taste Orgel leise", "atmo Fläche warm"],
                 perc=["perc Kuhglocke", "perc Conga echt", "hat Tamburin", "perc Claves"], akzent=["ton Röhrenglocke", "fx Echo Tropfen"], vier=("akzent", "halte")),
    # Die Ruhigen: Holzbläser, Harfe, Nylon, Handpan
    "Ambient-Techno": dict(melodie=["blas Altflöte", "taste Rhodes", "streich Violine", "blas Klarinette", "saite Harfe", "blas Okarina"],
                           figur=["ton Handpan weich", "saite Harfe", "ton Kalimba weich", "ton Vibraphon", "ton Zungentrommel"], halte=["atmo Streicher weich", "streich Celli", "atmo Fläche warm", "taste Truhenorgel"],
                           perc=["hat Shaker klein", "perc Rahmentrommel", "perc Udu", "perc Holz weich"], akzent=["ton Klangschale", "ton Glocke weich", "fx Chimes"], vier=("halte", "akzent")),
    "Downtempo": dict(melodie=["saite Nylon", "blas Tenorsax", "blas Querflöte", "streich Violine", "taste Rhodes", "saite Cello"],
                      figur=["saite Harfe", "ton Vibraphon", "ton Kalimba weich", "taste E-Piano", "saite Volksharfe"], halte=["atmo Streicher weich", "streich Celli", "streich Bratschen", "atmo Fläche warm"],
                      perc=["perc Cajon", "perc Conga echt", "hat Shaker klein", "perc Rahmentrommel", "perc Udu"], akzent=["fx Chimes", "ton Klangschale", "ton Glocke weich"], vier=("halte", "halte", "akzent")),
    "Dub": dict(melodie=["blas Melodica", "blas Posaune", "blas Tenorsax", "saite E-Gitarre", "blas Shehnai"],
                figur=["ton Kalimba", "saite E-Gitarre kurz", "ton Balafon", "taste Clavi"], halte=["taste Truhenorgel", "blas Horn"],
                perc=["perc Bongo", "perc Conga echt", "perc Djembe", "hat Shaker klein", "perc Holzblock"], akzent=["fx Dub Sirene", "blas Bläsersatz", "fx Echo Tropfen"], vier=("akzent",)),
    "Dub-Techno": dict(melodie=["taste Rhodes", "blas Melodica", "ton Vibraphon", "blas Altflöte"],
                       figur=["ton Marimba", "ton Kalimba weich", "taste Marimba weich"], halte=["atmo Fläche warm", "taste Truhenorgel", "atmo Streicher weich"],
                       perc=["hat Shaker klein", "perc Holz weich", "perc Conga echt"], akzent=["fx Echo Tropfen", "ton Klangschale"], vier=("akzent", "halte")),
    # Die Wellen: Streicher, Hörner, Glocken, Klavier
    "Synthwave": dict(melodie=["saite E-Gitarre", "blas Altsax", "taste E-Piano", "streich Violine", "blas Horn"],
                      figur=["ton Glockenspiel", "taste Celesta", "ton Vibraphon", "taste Clavi"], halte=["streich Geigen", "atmo Streicher weich", "atmo Fläche warm"],
                      perc=["hat Tamburin", "hat Shaker klein", "perc Conga echt"], akzent=["ton Röhrenglocke", "fx Chimes"], vier=("halte", "akzent")),
    "Darkwave": dict(melodie=["streich Violine", "saite Cello", "taste Klavier", "blas Klarinette", "saite E-Gitarre dunkel"],
                     figur=["taste Cembalo", "ton Glocke weich", "streich Celli Pizzicato", "saite Harfe"], halte=["streich Celli", "taste Pfeifenorgel Flöten", "atmo Streicher weich"],
                     perc=["hat Tamburin", "perc Rahmentrommel", "perc Metall"], akzent=["ton Röhrenglocke", "fx Gong", "perc Pauke"], vier=("halte", "akzent")),
    # Beat-Familie: Bläser, Gitarre, Vibraphon – Percussion zwischen den Schlägen
    "Hip-Hop": dict(melodie=["blas Tenorsax", "blas Trompete Dämpfer", "saite Jazzgitarre", "blas Querflöte", "ton Vibraphon", "saite Nylon"],
                    figur=["saite Harfe", "taste Rhodes", "ton Vibraphon", "streich Geigen Pizzicato", "taste Celesta"], halte=["streich Geigen", "atmo Streicher weich", "taste Orgel leise"],
                    perc=["perc Bongo", "perc Conga echt", "hat Shaker klein", "hat Tamburin", "perc Cajon"], akzent=["blas Bläsersatz", "fx Chimes", "fx Vinyl Scratch"], vier=("halte", "akzent")),
    "Dubstep": dict(melodie=["streich Violine", "blas Horn", "taste Klavier", "saite Cello", "blas Klarinette"],
                    figur=["ton Vibraphon", "saite Harfe", "ton Kalimba", "taste Celesta"], halte=["streich Celli", "atmo Streicher weich", "blas Horn"],
                    perc=["perc Metall", "hat Shaker klein", "perc Holz weich", "perc Conga echt"], akzent=["blas Bläsersatz", "perc Pauke", "fx Gong"], vier=("akzent", "halte")),
    "Glitch-Hop": dict(melodie=["blas Trompete Dämpfer", "taste Rhodes", "saite E-Gitarre", "blas Tenorsax", "saite Koto"],
                       figur=["ton Kalimba", "ton Marimba", "taste Clavi", "ton Balafon"], halte=["atmo Fläche Glas", "streich Celli", "taste Orgel leise"],
                       perc=["perc Glitch Blip", "perc Bongo", "perc Holzblock", "hat Shaker klein"], akzent=["fx Glitch Stotter", "blas Bläsersatz", "fx Echo Tropfen"], vier=("akzent", "halte")),
}
STIL_SONST = STIL["Tekk"]
NIE_FAMILIE = ("stimme ", "pad ")                        # nie Gesang oder Sprache aus dem Würfel (Wunsch des Nutzers)
HELL = {"melodie": 3200, "figur": 4500, "halte": 3000}   # heller darf ein Klang der Rolle nicht sein (nichts Schrilles)
OBEN = {"melodie": 81, "figur": 86, "halte": 74}         # höchster klingender Ton (MIDI) – A5, D6, D5
UNTEN = {"melodie": 53, "figur": 55, "halte": 45}
# Wie viele zugleich: (sonst, letzter Drop)
HOECHSTENS = {"Psycore": (1, 2), "Dark Psy": (2, 2), "Hi-Tech": (1, 2), "Hardtekk": (1, 2), "Dub-Techno": (2, 2), "Dub": (1, 2)}
HOECHSTENS_SONST = (2, 3)
# So viele dB steht die Rolle unter der Melodie (Percussion: unter der Kick), wenn beide spielen
UNTER = {"melodie": 2.5, "figur": 8.0, "halte": 9.0, "perc": 15.0, "akzent": 6.0}
UNTER_STIL = {"Psycore": {"figur": 9.0, "halte": 9.5}, "Hi-Tech": {"figur": 9.0}}
# Was Filter, Hochpass, Sidechain und Lage davon wegnehmen (gemessen: 54 Würfe durch den Kern, je Stil drei Saaten, 90 s – der
# Median jeder Rolle lag um so viele dB unter dem Ziel; die Streuung danach ist rund ±3 dB, wie bei der zweiten Stimme)
AUSGLEICH = {"melodie": 2.1, "figur": 2.5, "halte": 1.3, "perc": 2.6, "akzent": -1.0}


# ---------------------------------------------------------------------------------------------------------
# Klang
# ---------------------------------------------------------------------------------------------------------
def _taugt(k, rolle, grundton, belegt):
    name = k[5:]
    if name.startswith(NIE_FAMILIE) or _zweit._familie(k) in belegt:
        return False
    m = _zweit._merkmal(k)
    if not m or m.get("ew") is None or m.get("hell") is None:
        return False
    if rolle in ("perc", "akzent"):
        return True
    if float(m["hell"]) > HELL[rolle] or _zweit._lage(k, grundton) is None:
        return False
    if rolle == "halte" and float(m.get("lang", 0)) < 0.9:
        return False
    return True


def kandidaten(p, stil, rolle, belegt=()):
    """Passende Klänge der Rolle, in fester Reihenfolge je Saat (eine Aufnahme je Instrument zuerst) – „raus“ rückt weiter."""
    if _klang is None:
        return []
    grundton = int(p.get("grundton", 0)) % 12
    raus = set(_geschmack.laden()["raus"]) if _geschmack is not None else set()
    fam = {}
    wunsch = (STIL.get(stil) or STIL_SONST)[rolle]
    for n in _klang.frei_liste():
        k = "frei/" + n
        f = _zweit._familie(k)
        if f in wunsch and k not in raus and _taugt(k, rolle, grundton, belegt):
            fam.setdefault(f, []).append(k)
    r = _random.Random(f"{stil}/{p.get('saat', 0)}/extra/{rolle}")
    rang = sorted(fam, key=lambda f: r.random() * (1.0 + 0.18 * wunsch.index(f)))      # vorne in der Liste = etwas öfter
    ziel = {"melodie": 66, "figur": 70, "halte": 58}.get(rolle)
    erste, rest = [], []
    for f in rang:
        ks = _geschmack.filtern(sorted(fam[f])) if _geschmack is not None else sorted(fam[f])
        if not ks:
            continue
        if ziel is not None:                              # die Aufnahme, die am wenigsten verstimmt werden muss
            k0 = min(sorted(set(ks)), key=lambda k: (abs(_zweit._lage(k, grundton) - ziel), k))
        else:
            k0 = r.choice(ks)
        erste.append(k0)
        rest += [k for k in sorted(set(ks)) if k != k0][:2]
    return (erste + rest)[:12]


def _pegel(p, stil, rolle, k, vel, dauer):
    """Lautstärke-Regler aus den gemessenen Lautheiten: so viele dB unter der Melodie (Percussion: unter der Kick), wie die Rolle soll."""
    if _schliff is None:
        return 0.4
    m = _zweit._merkmal(k)
    unter = UNTER_STIL.get(stil, {}).get(rolle, UNTER[rolle])
    kick = _schliff.pegel_vorhersage(p, 0)
    lead = _schliff.lead_pegel(p, stil, wie_zweit=True)
    kick = -9.0 if kick is None else kick
    lead = kick - 7.0 if lead is None else max(kick - 13.0, min(kick + 1.0, lead))
    ziel = (kick if rolle == "perc" else lead) - unter + AUSGLEICH[rolle]
    ist = _schliff.klang_pegel_bei(m, dauer)
    if ist is None:
        return 0.3
    db = ziel - ist - 40.0 * math.log10(max(40.0, vel) / 127.0)
    return round(max(0.03, min(1.6, 10 ** (db / 20.0))), 3)


def _oeffnung(rolle, k):
    """Filter: helle, nasale Aufnahmen (gedämpfte Trompete, Geige, Shehnai) kommen dunkler – gemessen hoben sie das Band 2–5 kHz
    sonst um bis zu 4,6 dB, und genau dort klingt es schrill. (0,72 ≈ 3,4 kHz · 0,82 ≈ 6,6 kHz)"""
    offen = {"melodie": 0.82, "figur": 0.8, "halte": 0.72, "perc": 0.93, "akzent": 0.88}[rolle]
    hell = float(_zweit._merkmal(k).get("hell") or 0)
    if rolle in ("melodie", "figur", "halte") and hell > 1500:
        offen = min(offen, 0.72)
    elif hell > 5000:
        offen -= 0.05
    return offen


def regler(p, stil, rolle, k, okt, vel, dauer, r):
    """Die Spur-Regler einer Extra-Spur (dieselben wie bei den acht Spuren)"""
    grundton = int(p.get("grundton", 0)) % 12
    raum = {"melodie": (0.22, 0.16), "figur": (0.16, 0.14), "halte": (0.3, 0.0), "perc": (0.1, 0.05), "akzent": (0.35, 0.15)}[rolle]
    trocken = 0.6 if stil in ("Psycore", "Hi-Tech", "Hardtekk", "Tekk") else 1.0       # schnelle Stile: weniger Hall, sonst verschwimmt es
    leit = p["spuren"][LEIT[rolle]]["p"]
    tonal = rolle in ("melodie", "figur", "halte")
    lang = float(_zweit._merkmal(k).get("lang", 0.5))
    tune = 0.0
    if tonal or (rolle == "akzent" and _klang.stimmung(k, grundton, (0,)) is not None):
        tune = float(_klang.stimmung(k, grundton, (0,)) or 0.0) + 12.0 * okt
        tonal = True
    decay = {"melodie": 0.8, "figur": 0.45, "halte": 1.0, "perc": 0.6, "akzent": 1.0}[rolle]
    if rolle == "melodie" and lang < 0.5:
        decay = 1.0
    return {"vol": _pegel(p, stil, rolle, k, vel, dauer), "pan": 0.0, "mute": 0, "dly": round(raum[1] * trocken, 3), "rev": round(raum[0] * trocken, 3),
            "cut": _oeffnung(rolle, k), "res": 0.0, "drive": 0.0, "decay": decay,
            "tune": round(tune, 2), "sc": round(max(0.25 if rolle in ("halte", "figur") else 0.0, min(0.7, float(leit.get("sc", 0)))), 3), "typ": 0,
            "rel": 0.25, "accent": 0.3, "folgt": 3 if tonal else 0, "keyref": grundton,
            "tief": {"melodie": 170.0, "figur": 220.0, "halte": 180.0, "perc": 160.0, "akzent": 90.0}[rolle]}


# ---------------------------------------------------------------------------------------------------------
# Linien
# ---------------------------------------------------------------------------------------------------------
# Rhythmen je Takt (Einsatz, Länge). „hook“ füllt Lücken eines sparsamen Hooks, „lang“ singt über einen dichten, „frei“ steht allein
R_HOOK = {
    "psy": [[(2, 4), (6, 4), (12, 4)], [(4, 3), (7, 3), (10, 6)], [(0, 3), (6, 4), (11, 5)], [(2, 2), (6, 6), (14, 2)]],
    "gerade": [[(2, 2), (6, 4), (10, 4)], [(3, 3), (6, 4), (12, 4)], [(0, 4), (6, 2), (10, 6)], [(4, 4), (10, 2), (12, 4)]],
    "ruhig": [[(4, 6), (12, 4)], [(2, 6), (10, 6)], [(6, 4), (11, 5)], [(0, 6), (8, 3), (12, 4)]],
    "beat": [[(3, 3), (6, 4), (11, 5)], [(2, 4), (7, 3), (10, 4)], [(0, 3), (5, 3), (10, 6)], [(6, 4), (10, 2), (13, 3)]],
}
R_LANG = [[(0, 12)], [(0, 8), (8, 8)], [(4, 12)], [(0, 6), (6, 10)], [(8, 8)]]
R_FREI = [[(0, 6), (6, 2), (8, 8)], [(0, 4), (4, 4), (8, 8)], [(0, 10), (10, 6)], [(0, 6), (8, 4), (12, 4)]]
SCHLUSS = [(0, 12)]
# Umrisse über vier Takte (Sprossen der Akkord-Leiter um die Mitte; je Takt fängt ein neuer Abschnitt an)
UMRISSE = [[[0, 1, 2], [1, 0, 1], [2, 1, 0], [0, -1, 0]], [[2, 1, 0], [1, 2, 1], [0, 1, 2], [1, 0, 0]], [[0, 2, 1], [0, 2, 1], [1, 3, 2], [1, 0, 0]],
           [[1, 0, -1], [0, 1, 0], [1, 2, 1], [0, 0, 0]], [[0, 0, 1], [2, 1, 1], [0, 0, 1], [-1, 0, 0]], [[2, 2, 1], [1, 1, 0], [2, 3, 1], [0, 1, 0]]]
R_FIGUR = {
    "psy": ["x..x..x...x..x..", "..x..x..x..x..x.", "x..x..x..x..x...", "..x...x...x..x.."],
    "tekk": ["..x...x...x...x.", "..x..x....x..x..", "x..x..x.x..x..x.", "..x.x.....x.x..."],
    "ruhig": ["x...x...x...x...", "..x...x...x...x.", "x..x..x...x..x..", "x.....x...x....."],
    "beat": ["x..x..x...x.....", "..x...x..x....x.", "x.....x..x..x...", "...x..x....x..x."],
}
FIGUREN = [[0, 1, 2, 1], [2, 1, 0, 1], [0, 2, 1, 2], [0, 1, 2, 3], [0, 0, 1, 2], [3, 2, 1, 0]]
R_PERC = {      # X betont · x normal · o leise · t tiefer Ton · h höherer Ton
    "psy": ["..x...t...x..ot.", "...x..x....x..t.", "..xo..t...xo.ht.", "...x...x..x..t.."],
    "tekk": ["..x..x..X...x.x.", "...x..x...t..x..", "..xo.x....xo.xt.", "x..x..x...t.t..."],
    "ruhig": ["..x...o...x...t.", "...o..x...o..t..", "..o...x..o....x.", "x..o..t...o.x..."],
    "beat": ["...x..o..x....t.", "..o...x...t..x..", "..xo...x..o..t.h", "...x.o....x.t..."],
}
RUHIG = ("Ambient-Techno", "Downtempo", "Dub", "Dub-Techno")
PSY = ("Psytrance", "Dark Psy", "Psycore", "Hi-Tech", "Psy-Bounce")
BEAT = ("Hip-Hop", "Dubstep", "Glitch-Hop")


def _art(stil):
    return "ruhig" if stil in RUHIG else "psy" if stil in PSY else "beat" if stil in BEAT else "tekk"


def _n(p, d, t, v):
    """Ton einer Linie: Stelle, Länge, Halbtöne über dem Grundton, Anschlag"""
    return {"p": int(p), "d": max(1, int(d)), "t": int(t), "v": int(max(30, min(118, v)))}


def _sprosse(k, skala):
    return _bogen.ton({"s": _mel.leiter_akkord(k), "c": 0}, skala)


def _reibt_lead(z, L, skala):
    """Liegt der Ton neben einem klingenden Ton der Melodie (kleine oder große Sekunde, auch über Oktaven)?"""
    a, b = z["p"], z["p"] + z["d"]
    for n in L:
        d = max(1, min(n["d"], 6))
        ueber = min(b, n["p"] + d) - max(a, n["p"])
        if ueber <= 0:
            continue
        if (_bogen.ton(n, skala) - z["t"]) % 12 in (1, 11) and (ueber >= 1):
            return True
        if (_bogen.ton(n, skala) - z["t"]) % 12 in (2, 10) and (z["p"] % 4 == 0 and n["p"] <= a < n["p"] + d):
            return True
    return False


def _saeubern(Z, L, skala, bass=None, reibt=None, streng=True):
    """Jeder Ton, der reibt, rückt auf die nächste Sprosse des Akkords; hilft das nicht, fällt er weg. Danach: keine Überlappung."""
    raus = []
    for z in sorted(Z, key=lambda n: n["p"]):
        st, c = _bogen.stufe(z["t"], skala)
        k0 = _mel.sprosse(_mel.naechster_akkordton(st))
        gut = None
        for i, dk in enumerate((None, 0, 1, -1, 2, -2)):
            t = z["t"] if dk is None else _sprosse(k0 + dk, skala)
            y = dict(z, t=t)
            if streng and _reibt_lead(y, L, skala):
                continue
            b = bass.get(z["p"] % 32) if bass else None
            if b is not None and z["p"] % 4 == 0 and (reibt(t, b) if reibt else (t - b) % 12 in (1, 11)):
                continue
            gut = y
            break
        if gut:
            raus.append(gut)
    for a, b in zip(raus, raus[1:]):
        a["d"] = max(1, min(a["d"], b["p"] - a["p"]))
    return raus


class Thema:
    """Das Thema der zweiten Melodie: je Track einmal gewürfelt, in jeder Variation wiederzuerkennen (gleicher Umriss, gleiche
    Rhythmen) – wie dicht es spielt, richtet sich Takt für Takt nach dem Hook."""

    def __init__(self, stil, r):
        fam = "ruhig" if stil in RUHIG else "psy" if stil in PSY else "beat" if stil in BEAT else "gerade"
        a, b = r.sample(R_HOOK[fam], 2)
        self.hook = [a, b, a, r.choice([b, SCHLUSS])]
        a, b = r.sample(R_LANG, 2)
        self.lang = [a, b, a, SCHLUSS]
        a, b = r.sample(R_FREI, 2)
        self.frei = [a, b, a, SCHLUSS]
        self.umriss = r.choice(UMRISSE)
        self.durch = r.random() < 0.6                     # Durchgangstöne zwischen den Akkordtönen
        self.wechsel = r.random() < 0.5                   # erste Hälfte nur antworten, zweite Hälfte singen

    def linie(self, L, N, skala, mitte):
        """L: Töne des Hooks · N: Länge · mitte: Sprosse, um die das Thema liegt"""
        Z = []
        for t in range(N // 16):
            im = [n for n in L if n["p"] // 16 == t]
            q, ph = t % 4, t // 4
            if not L:
                zelle, v = self.frei[q], 92
            elif len(im) >= 5:
                zelle, v = self.lang[q], 86
            else:
                zelle, v = self.hook[q], 92
                if self.wechsel and ph % 2 == 0 and q % 2 == 0 and im:
                    continue                              # Ruf und Antwort: der Hook fragt, sie antwortet im nächsten Takt
            hoch = 1 if (ph % 4 == 2) else 0              # in der dritten Phrase eine Sprosse höher
            starts = {n["p"] for n in im}
            u = self.umriss[q]
            for i, (o, d) in enumerate(zelle):
                k = mitte + u[min(i, len(u) - 1)] + hoch
                p = 16 * t + o
                if zelle is self.hook[q] and p in starts and o:
                    if p + 1 in starts or d < 3:
                        continue
                    p, d = p + 1, d - 1                   # nicht mit dem Hook zusammen anschlagen
                ton = _sprosse(k, skala)
                if self.durch and i == 1 and o % 4 == 2 and len(zelle) > 2:
                    ton = _bogen.ton({"s": _mel.leiter_akkord(k) - 1, "c": 0}, skala)
                Z.append(_n(p, d, ton, v + (8 if i == 0 else 0) - (6 if o % 4 else 0)))
        return Z


def _melodie(thema, L, N, skala, r, mitte):
    return thema.linie(L, N, skala, mitte)


def _figur_bauen(stil, r):
    a = _art(stil)
    rh = r.choice(R_FIGUR[a])
    return {"rh": rh, "fig": r.choice(FIGUREN), "wende": r.choice(FIGUREN), "neu": r.random() < 0.5}


def _figur(f, L, N, skala, mitte):
    Z, i = [], 0
    einsaetze = {n["p"] for n in L}
    for t in range(4 if N < 128 else 8):
        fig = f["wende"] if t % 4 == 3 else f["fig"]
        if f["neu"] and t % 2 == 0:
            i = 0
        for o, z in enumerate(f["rh"]):
            if z == ".":
                continue
            p = 16 * t + o
            if p in einsaetze and o % 4:                  # auf den leichten Zeiten gehört der Platz dem Hook
                i += 1
                continue
            Z.append(_n(p, 2, _sprosse(mitte + fig[i % len(fig)], skala), 88 if o % 8 == 0 else 78))
            i += 1
    return Z


def _halte(L, N, skala, mitte, schritte, gang):
    Z = []
    for j, p in enumerate(range(0, N, schritte)):
        Z.append(_n(p, schritte - 1, _sprosse(mitte + gang[j * schritte // 16 // 2 % len(gang)], skala), 84))
    return Z


def _perc(rh, eigene, N, dichter):
    """Percussion in die Lücken der eigenen Percussion-Spur (eigene: ihre Schritte)"""
    Z = []
    for t in range(N // 16):
        for o, z in enumerate(rh[t % len(rh)]):
            if z == "." or (z == "o" and not dichter):
                continue
            p = 16 * t + o
            if p % 64 in eigene and z != "X":
                continue
            Z.append(_n(p, 1, {"t": -5, "h": 3}.get(z, 0), {"X": 108, "x": 92, "t": 88, "h": 84}.get(z, 58)))
    return Z


def _akzent(N, r_wo):
    Z = [_n(0, 16, 0, 104)]
    if r_wo == 1 and N >= 128:
        Z.append(_n(N - 8, 8, 0, 84))
    elif r_wo == 2 and N >= 128:
        Z.append(_n(N // 2 + 12, 4, 0, 80))
    return Z


def _als_linie(Z, N, zu=None):
    s = {}
    for z in Z:
        if 0 <= z["p"] < N:
            s.setdefault(str(z["p"]), [z["v"], max(-64, min(63, z["t"])), max(1, min(32, z["d"])), 100, 1, 0, 0])
    return {"n": N, "s": s, "zu": -1 if zu is None else zu}         # (−1: hängt nicht am Hook)


def _mitte(ton, skala):
    """Sprosse der Akkord-Leiter, die „ton“ (Halbtöne über dem Grundton) am nächsten liegt"""
    return min(range(-9, 13), key=lambda k: (abs(_sprosse(k, skala) - ton), abs(k)))


def _in_lage(linien, basis, rolle):
    """Um wie viele Oktaven der Klang rückt, damit alle Töne zwischen UNTEN und OBEN liegen; was dann noch heraussteht, wird
    oktaviert. basis: klingende Höhe des Grundtons"""
    toene = sorted(z["t"] for Z in linien for z in Z)
    if not toene:
        return 0
    ziel = {"melodie": 67, "figur": 70, "halte": 58}[rolle]
    med = toene[len(toene) // 2]
    okt = max(-2, min(2, int(round((ziel - basis - med) / 12.0))))
    while okt > -2 and basis + 12 * okt + toene[-1] > OBEN[rolle] + 3:
        okt -= 1
    for Z in linien:
        for z in Z:
            while basis + 12 * okt + z["t"] > OBEN[rolle]:
                z["t"] -= 12
            while basis + 12 * okt + z["t"] < UNTEN[rolle]:
                z["t"] += 12
    return okt


# ---------------------------------------------------------------------------------------------------------
# Der Plan: wer spielt in welchem Liedteil
# ---------------------------------------------------------------------------------------------------------
def plan_bauen(p, stil, rollen, r):
    """→ je Liedteil [[ab Takt, Maske], …] (Bit i = Extra-Spur i, Bit 7 = zweite Stimme pausiert)"""
    teile = p.get("teile") or []
    sonst, gipfel = HOECHSTENS.get(stil, HOECHSTENS_SONST)
    i_ = {ro: i for i, ro in enumerate(rollen)}
    vierte = next((ro for ro in rollen if ro in ("halte", "akzent")), "halte")
    drops = [i for i, t in enumerate(teile) if t.get("rolle") == "drop"]
    letzter = drops[-1] if drops else -1
    # Reihenfolge der Gäste in den Drops: jeder Drop beginnt mit anderen
    folgen = [[("perc",), ("figur",), ("melodie",), ("melodie", "perc")], [("figur",), ("melodie",), ("perc",), ("melodie", "figur")],
              [("perc",), ("melodie",), ("figur",), ("melodie", "perc")], [("melodie",), ("figur",), ("melodie",), ("melodie", vierte)]]
    folge = r.choice(folgen)
    breaks = r.choice([[(vierte,), ("melodie",)], [("melodie",), (vierte,)], [("melodie",), ("figur",)]])
    grooves = r.choice([[(), ("perc",), ("figur",), (vierte,)], [("perc",), (), ("figur",), ("perc",)], [("figur",), ("perc",), (), (vierte,)]])

    def maske(wer, hoechstens):
        m = 0
        for ro in list(wer)[:hoechstens]:
            if ro in i_:
                m |= 1 << i_[ro]
        if "melodie" in list(wer)[:hoechstens]:
            m |= 128
        return m
    raus, zd, zb, zg = [], 0, 0, 0
    for i, t in enumerate(teile):
        rolle, takte = t.get("rolle"), int(t.get("takte") or 0)
        ohne = bool(t.get("ohne_melodie"))
        if rolle == "drop":
            if i == letzter and len(drops) > 1:
                wer, h = folge[3], gipfel                 # die zweite Melodie bleibt bis zum Schluss, ihre Begleitung wechselt oder wächst
                dazu = tuple(ro for ro in ("perc", "figur", vierte) if ro not in wer)
                spaeter = ("melodie",) + dazu[:1] if h < 3 else dazu[:1]
            else:
                wer, h = folge[zd % 3], sonst
                spaeter = folge[(zd + 1) % 3]
            zd += 1
        elif rolle == "breakdown":
            wer, spaeter, h = breaks[zb % 2], (), 1
            zb += 1
        elif rolle == "groove":
            wer, h = grooves[zg % 4], sonst
            spaeter = grooves[(zg + 1) % 4]
            zg += 1
        elif rolle in ("intro", "outro"):
            wer, spaeter, h = ((vierte,) if vierte == "halte" and r.random() < 0.6 else ()), (("perc",) if rolle == "intro" else ()), 1
        else:                                             # Aufbau: niemand
            wer, spaeter, h = (), (), 0
        if ohne:
            wer = tuple(ro for ro in wer if ro != "melodie") or ("figur",)
            spaeter = tuple(ro for ro in spaeter if ro != "melodie")
        stufen = [[0, maske(wer, h)]]
        if takte >= 16 and spaeter:
            halb = max(8, takte // 2 // 8 * 8)            # ab der Hälfte (auf der Acht-Takt-Phrase) kommt jemand dazu – oder löst ab
            zusammen = tuple(dict.fromkeys(tuple(wer) + tuple(spaeter)))
            neu = maske(zusammen, h) if len(zusammen) <= h else maske(spaeter, h)
            if neu != stufen[0][1]:
                stufen.append([halb, neu])
        raus.append(stufen)
    return raus


def maske_fuer(p, teil_nr, takt, m=None):
    """Welche Extra-Spuren jetzt spielen: teil_nr/takt aus der Regie (regie.lage) – ohne Lied-Kette nach der Rolle der Variation m"""
    x = p.get("extra")
    stufe = M.extra_stufe(p)
    if stufe == "aus" or not isinstance(x, dict) or not x.get("spuren"):
        return 0
    plan = x.get("plan") or []
    if teil_nr is not None and 0 <= teil_nr < len(plan):
        maske = 0
        for ab, mk in plan[teil_nr]:
            if takt >= ab:
                maske = mk
    else:
        rolle = M.ROLLE.get(m, "haupt")
        maske = {"intro": 0, "aufbau": 0, "outro": 0, "nackt": 0}.get(rolle, x.get("grund", {}).get(rolle, 0))
    for i, sp in enumerate(x["spuren"]):
        if not sp.get("an", 1):
            maske &= ~(1 << i)
            if sp.get("rolle") == "melodie":
                maske &= ~128
    if stufe == "wenig":                                  # höchstens eine: die Melodie geht vor, dann die Reihenfolge
        an = [i for i in range(ANZAHL) if maske >> i & 1]
        if len(an) > 1:
            maske = (maske & 128 if maske & 1 else 0) | (1 << an[0])
    return maske


# ---------------------------------------------------------------------------------------------------------
# Alles zusammen
# ---------------------------------------------------------------------------------------------------------
def _linien_melodie(p, skala, thema, methode, versatz):
    """Je Variation die zweite Melodie → {m: (Töne, Länge, Prüfzahl oder None)}"""
    raus = {}
    for m in range(13):
        if M.ROLLE.get(m) == "aufbau":
            continue
        mu = p["muster"][m]
        if not any(any(s) for s in mu["spuren"]):
            continue
        hat = any(mu["spuren"][5])
        L, N = _bogen.noten_von(p, m, methode) if hat else ([], 128)
        if hat and (not L or N < 32):
            continue
        N = N if N % 16 == 0 else 64
        Z = thema.linie(L, N, skala, versatz)
        Z = _saeubern(Z, L, skala, _mel._bass_toene(mu["spuren"][4], mu["len"]), _mel._reibt_fuer(p))
        if Z:
            raus[m] = (Z, N, M.melodie_pruefzahl(mu) if hat else None)
    return raus


def _spur(p, stil, rolle, klang_nr, belegt, saat):
    """Eine Extra-Spur bauen → Verzeichnis oder None (kein passender Klang)"""
    skala = p.get("skala") or "Moll"
    ks = kandidaten(p, stil, rolle, belegt)
    if not ks:
        return None
    nr = int(klang_nr) % len(ks)
    k = ks[nr]
    r = _random.Random(f"{stil}/{saat}/extra/{rolle}/linie")
    grundton = int(p.get("grundton", 0)) % 12
    sek = _schliff.schritt_sek(p) if _schliff is not None else 0.1
    d = {"rolle": rolle, "klang": k, "klang_nr": nr, "leit": LEIT[rolle], "an": 1, "kurz": {}, "bogen": {}}
    okt = 0
    if rolle == "melodie":
        thema = Thema(stil, r)
        lang = float(_zweit._merkmal(k).get("lang", 1.0))
        saetze = {me: _linien_melodie(p, skala, thema, me, 1) for me in ("kurz", "bogen")}
        alle = [Z for sa in saetze.values() for Z, _, _ in sa.values()]
        okt = _in_lage(alle, _zweit._lage(k, grundton), rolle)
        for me, sa in saetze.items():
            for m, (Z, N, zu) in sa.items():
                d[me][str(m)] = _als_linie(Z, N, zu)
        toene = [z for Z in alle for z in Z]
        dauer = min(lang, sek * 5)
    else:
        muster = [m for m in range(13) if M.ROLLE.get(m) != "aufbau" and any(any(s) for s in p["muster"][m]["spuren"])]
        f = _figur_bauen(stil, r)
        rh = r.sample(R_PERC[_art(stil)], 2)
        rh = [rh[0], rh[0], rh[0], rh[1]]
        gang = r.choice([[0, 0, 1, 1], [1, 1, 0, 0], [2, 1, 0, 0], [0, 2, 1, 0], [0, 0, 2, 2]])
        wo = r.randrange(3)
        lang = float(_zweit._merkmal(k).get("lang", 1.0))
        schritte = 8
        while schritte < 32 and schritte * 2 * sek <= lang * 1.35:
            schritte *= 2
        linien = {}
        for m in muster:
            mu = p["muster"][m]
            L, N5 = _bogen.noten_von(p, m, "bogen")
            bass, reibt = _mel._bass_toene(mu["spuren"][4], mu["len"]), _mel._reibt_fuer(p)
            if rolle == "figur":
                N = 64 if N5 <= 64 else 128
                Z = _saeubern(_figur(f, L, N, skala, 2), L, skala, bass, reibt)
            elif rolle == "halte":
                N = 128
                Z = _saeubern(_halte(L, N, skala, 0, schritte, gang), [n for n in L if n["d"] >= 3 or n["p"] % 8 == 0], skala, bass, reibt)
            elif rolle == "perc":
                N = 64
                eigene = {i for i, s in enumerate(mu["spuren"][3][:mu["len"]]) if s}
                eigene |= {i + mu["len"] for i in eigene} if mu["len"] <= 32 else set()
                Z = _perc(rh, eigene, N, M.ROLLE.get(m) in ("voll", "gipfel"))
            else:
                N = 128
                Z = _akzent(N, wo)
            if Z:
                linien[m] = (Z, N)
        alle = [Z for Z, _ in linien.values()]
        if rolle in ("figur", "halte"):
            okt = _in_lage(alle, _zweit._lage(k, grundton), rolle)
        for m, (Z, N) in linien.items():
            d["kurz"][str(m)] = _als_linie(Z, N)
        toene = [z for Z in alle for z in Z]
        dauer = min(lang, sek * {"figur": 3, "halte": schritte, "perc": 4, "akzent": 32}[rolle])
    if not toene:
        return None
    vel = (sum(z["v"] ** 8 for z in toene) / sum(z["v"] ** 6 for z in toene)) ** 0.5
    d["p"] = regler(p, stil, rolle, k, okt, vel, dauer, r)
    d["lagen"] = [[a, b, g] for a, b, g in _klang.lagen(k) if _klang.frei_slot(a[5:]) is not None][:6]
    return d


def _seiten(spuren, p):
    """Panorama: jede Extra-Spur bekommt ihre eigene Seite, gegenüber der zweiten Stimme; nichts sitzt auf dem Hook"""
    seite = -1.0 if float((p.get("zweit") or {}).get("pan", 0.3) or 0.3) > 0 else 1.0
    weit = {"melodie": 0.28 * seite, "figur": -0.42 * seite, "halte": 0.2 * seite, "perc": 0.5 * seite, "akzent": -0.15 * seite}
    for sp in spuren:
        sp["p"]["pan"] = round(weit[sp["rolle"]], 2)


def setzen(p, stil=None, saat=None):
    """Die Extra-Spuren und ihren Plan zum fertigen Track legen (p["extra"]). Ändert nichts anderes am Projekt."""
    stil = stil or p.get("stil") or "Tekk"
    saat = p.get("saat", 0) if saat is None else saat
    r = _random.Random(f"{stil}/{saat}/extra")
    d = STIL.get(stil) or STIL_SONST
    rollen = ["melodie", "figur", "perc", r.choice(d["vier"])]
    belegt = {_zweit._familie(sp.get("eigen") or "") for sp in p["spuren"]} | {_zweit._familie((p.get("zweit") or {}).get("klang") or "")}
    belegt.discard("")
    spuren = []
    for ro in rollen:
        sp = _spur(p, stil, ro, 0, belegt, saat)
        if sp is None:
            continue
        belegt.add(_zweit._familie(sp["klang"]))
        spuren.append(sp)
    _seiten(spuren, p)
    da = [sp["rolle"] for sp in spuren]
    x = {"spuren": spuren, "plan": plan_bauen(p, stil, da, r)}
    # ohne Lied-Kette (Variation von Hand gewählt): der volle Teil mit Percussion, der Gipfel mit der zweiten Melodie, der Break mit dem Halteton
    bit = {ro: 1 << i for i, ro in enumerate(da)}
    mel = bit["melodie"] | 128 if "melodie" in bit else 0
    x["grund"] = {"haupt": 0, "voll": bit.get("perc", 0), "gipfel": mel | (bit.get("perc", 0) if HOECHSTENS.get(stil, HOECHSTENS_SONST)[0] > 1 else 0),
                  "break": bit.get("halte", mel)}
    p["extra"] = x
    return x


def klang_tauschen(p, i, weiter=1, stil=None):
    """„raus“ in der Wurfkarte: die Extra-Spur i bekommt sofort das nächste passende Instrument → neue Kennung oder None"""
    x = p.get("extra") if isinstance(p.get("extra"), dict) else None
    if not x or not 0 <= i < len(x.get("spuren") or []):
        return None
    stil = stil or p.get("stil") or "Tekk"
    alt = x["spuren"][i]
    belegt = {_zweit._familie(sp.get("eigen") or "") for sp in p["spuren"]} | {_zweit._familie(sp["klang"]) for j, sp in enumerate(x["spuren"]) if j != i}
    belegt.discard("")
    ks = kandidaten(p, stil, alt["rolle"], belegt)
    if not ks:
        return None
    # erst ein anderes Instrument, dann erst eine andere Aufnahme desselben
    ab = ks.index(alt["klang"]) + weiter if alt["klang"] in ks else int(alt.get("klang_nr", 0))      # (gerade verbannt: der nächste rückt nach)
    for j in range(len(ks)):
        if _zweit._familie(ks[(ab + j) % len(ks)]) != _zweit._familie(alt["klang"]):
            ab += j
            break
    neu = _spur(p, stil, alt["rolle"], ab, belegt, p.get("saat", 0))
    if neu is None:
        return None
    neu["an"] = alt.get("an", 1)
    neu["p"]["pan"] = alt["p"].get("pan", 0.0)
    x["spuren"][i] = neu
    return neu["klang"]


def plan_zeilen(p):
    """Der Plan für die Wurfkarte: [(Teil, wer spielt), …] – nur Teile, in denen jemand dazukommt"""
    return [tuple(x.split(": ", 1)) for x in plan_text(p).split(" · ") if ": " in x]


def plan_text(p):
    """Der Plan in Worten für die Wurfkarte: „Drop: Percussion → + Begleitfigur · Breakdown: Halteton …“"""
    x = p.get("extra") if isinstance(p.get("extra"), dict) else {}
    teile, plan, sp = p.get("teile") or [], x.get("plan") or [], x.get("spuren") or []
    kurz = {"melodie": "Melodie", "figur": "Figur", "halte": "Halteton", "perc": "Percussion", "akzent": "Akzent"}
    raus = []
    for t, stufen in zip(teile, plan):
        worte = [" + ".join(kurz[sp[i]["rolle"]] for i in range(len(sp)) if mk >> i & 1 and sp[i].get("an", 1)) or "–" for _, mk in stufen]
        if any(w != "–" for w in worte):
            raus.append(f"{t.get('name', 'Teil')}: " + " → ".join(worte))
    return " · ".join(raus) or "–"
