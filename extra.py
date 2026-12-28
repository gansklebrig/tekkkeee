# -*- coding: utf-8 -*-
"""Die Extra-Spuren (ab 1.101): vier weitere Instrumente neben den acht Spuren – und ein Plan, wann welches spielt.

Warum. Ein fertiges Stück lebt davon, dass etwas dazukommt: eine zweite Melodie im zweiten Drop, eine Kalimba-Figur unter dem
Hook, Congas ab der Hälfte, ein Cello im Breakdown. Bis 1.100 hatte jeder Track acht Spuren und eine leise zweite Stimme – der
zweite Drop klang darum fast wie der erste.

Was es gibt (je Track vier Spuren, je Stil eigene Instrumente, alles Aufnahmen aus dem Klangvorrat):
  Zweite Melodie   ein Thema über vier Takte mit eigenem Instrument, aus dem Hook abgeleitet oder als sein Gegenstück komponiert. Es
                   kehrt wörtlich wieder; der letzte Breakdown stellt es allein vor (siehe „Das Thema der zweiten Melodie“)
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
# Rhythmen der Begleitfigur und der Percussion je Familie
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
    """Sprosse k der Akkord-Leiter → Ton. Halbe Sprossen (k + 0,5) sind die Leitertöne dazwischen: Durchgänge"""
    unten = math.floor(k)
    return _bogen.ton({"s": _mel.leiter_akkord(unten) + (1 if k != unten else 0), "c": 0}, skala)


def _durchgaenge(satz, r):
    """Auf leichten Zeiten darf ein Ton zwischen den Akkordtönen liegen, wenn er schrittweise weitergeht – sonst klingt alles nach Fanfare"""
    raus = [list(z) for z in satz]
    wahl = {}                                              # gleiche Stelle im Takt = gleiche Entscheidung (A bleibt A)
    for a, z, b in zip(raus, raus[1:], raus[2:]):
        if z[0] % 8 == 0 or z[1] > 6 or abs(z[2] - b[2]) > 1 or a[2] == z[2] == b[2]:
            continue
        if wahl.setdefault((z[0] % 16, z[2]), r.random() < 0.75):
            z[2] += 0.5 if b[2] >= z[2] else -0.5
    return [tuple(z) for z in raus]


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


# ---- Das Thema der zweiten Melodie (ab 1.103) ----
# Bis 1.102 suchte sie sich in jedem Takt neu aus, ob sie dicht oder lang spielt, und jeder reibende Ton wurde einzeln verbogen: Nur
# 30–43 % der Takte klangen wie vier Takte vorher, jeder sechste Schritt war ein Sprung über eine Quinte. Das Ohr fand kein Thema –
# „etwas wahllos“. Jetzt gibt es je Track genau EIN Thema über vier Takte. Es entsteht aus dem Hook oder als sein Gegenstück, wird
# aus vielen Entwürfen ausgesucht (_punkte) und kehrt in jeder Variation wörtlich wieder.
WEGE = {     # Weg → Name für die Wurfkarte
    "gross": "Hook, halb so schnell", "umkehr": "Hook gespiegelt", "echo": "Antwort auf den Hook", "gegen": "Gegenmelodie", "lied": "eigenes Thema"}
WEG_GEWICHT = {"psy": dict(gross=4, umkehr=2, echo=3, gegen=3, lied=2), "tekk": dict(gross=3, umkehr=2, echo=3, gegen=3, lied=3),
               "ruhig": dict(gross=3, umkehr=2, echo=2, gegen=2, lied=4), "beat": dict(gross=2, umkehr=1, echo=4, gegen=3, lied=3)}
# Töne je Takt, größter Umfang in Halbtönen: die harten Stile bekommen weniger Töne und einen engeren Raum – sie sollen tragen
DICHTE = {"psy": (1.0, 2.0, 9), "tekk": (1.0, 2.2, 10), "ruhig": (0.8, 2.0, 12), "beat": (1.2, 2.6, 12)}
MOTIVE = {   # Rhythmus des Motivs in einem Takt: [(Einsatz, Länge)]
    "psy": [[(0, 8), (8, 6)], [(0, 12)], [(0, 6), (6, 6), (12, 4)], [(0, 3), (3, 5), (8, 8)], [(0, 6), (6, 10)], [(0, 6), (6, 8)], [(4, 8), (12, 4)], [(0, 6), (8, 4), (12, 4)]],
    "tekk": [[(0, 8), (8, 8)], [(0, 6), (6, 6), (12, 4)], [(0, 3), (3, 3), (6, 10)], [(0, 6), (6, 4), (10, 6)], [(0, 4), (4, 4), (8, 8)], [(0, 12)], [(4, 4), (8, 8)]],
    "ruhig": [[(0, 12)], [(0, 6), (6, 10)], [(4, 12)], [(0, 8), (8, 4), (12, 4)]],
    "beat": [[(0, 6), (6, 6), (12, 4)], [(2, 4), (6, 8)], [(0, 3), (3, 5), (8, 6)], [(4, 4), (10, 6)]]}
ANTWORTEN = [[(0, 12)], [(0, 14)], [(0, 6), (6, 8)], [(4, 10)]]
FORM4 = ["ABAC", "ABAC", "AABC", "AAAC"]                       # Takte des Themas: A kehrt immer wieder, C schließt
ENTWUERFE = 60


def _k(t, skala):
    """nächste Sprosse der Akkord-Leiter zu einem Ton (Halbtöne über dem Grundton)"""
    return _mel.sprosse(_mel.naechster_akkordton(_bogen.stufe(int(t), skala)[0]))


def _geruest(L, hoechstens):
    """Die tragenden Töne der ersten zwei Hook-Takte: betont, lang oder laut – höchstens so viele"""
    im = [n for n in L if n["p"] < 32]
    im.sort(key=lambda n: -(3 * (n["p"] % 8 == 0) + 1.5 * (n["p"] % 4 == 0) + min(n["d"], 8) / 4.0 + n["v"] / 80.0))
    raus, belegt = [], set()
    for n in im:
        if not belegt & {n["p"] + x for x in (-2, -1, 0, 1, 2)}:
            raus.append(n)
            belegt.add(n["p"])
        if len(raus) >= hoechstens:
            break
    return sorted(raus, key=lambda n: n["p"])


def _entwurf(weg, art, L, skala, r):
    """Ein Entwurf des Themas → [(Schritt 0…63, Länge, Sprosse), …]"""
    if weg in ("gross", "umkehr") and L:
        g = _geruest(L, r.choice([3, 4, 5]))
        if len(g) < 3:
            return None
        k = [_k(_bogen.ton(n, skala), skala) for n in g]
        if weg == "umkehr":
            k = [2 * k[0] - x for x in k]
        gross = [(min(28, (n["p"] - g[0]["p"]) * 2 // 4 * 4), x) for n, x in zip(g, k)] if weg == "gross" or r.random() < 0.5 else [(n["p"] // 2 * 2, x) for n, x in zip(g, k)]
        gross = list({p: (p, x) for p, x in gross}.values())
        satz = []
        for h in (0, 32):                                 # zwei Takte Motiv, zwei Takte Motiv mit Schluss
            for i, (p, x) in enumerate(gross):
                d = (gross[i + 1][0] if i + 1 < len(gross) else 32) - p
                satz.append([h + p, min(d, 14), x])
        satz[-1][2] = min((0, 3, -3), key=lambda z: abs(z - satz[-2][2])) if len(satz) > 1 else 0
        return [tuple(z) for z in satz]
    if weg == "echo" and L:
        kopf = _geruest([n for n in L if n["p"] < 16], r.choice([2, 3, 3]))
        if len(kopf) < 2:
            return None
        ab = r.choice([16, 16, 8])                        # einen (halben) Takt später, meist eine Sprosse tiefer
        dk = r.choice([-1, 0, -1, 1])
        satz = []
        for h in (0, 32):
            for n in kopf:
                satz.append([h + ab + (n["p"] - kopf[0]["p"]), max(2, min(n["d"] + 1, 8)), _k(_bogen.ton(n, skala), skala) + dk])
            satz[-1][1] = 10
        satz[-1][2] = min((0, 3, -3), key=lambda z: abs(z - satz[-2][2]))
        return [tuple(z) for z in satz if z[0] < 64]
    # Gegenmelodie und eigenes Thema: ein Motiv, seine Antwort, ein Schluss – schrittweise geführt
    a = list(r.choice(MOTIVE[art]))
    if weg == "gegen" and L:                              # dorthin, wo der Hook meistens schweigt
        voll = [sum(1 for n in L if n["p"] % 16 == o and n["p"] < 64) for o in range(16)]
        frei = sorted((o for o in range(0, 16, 2)), key=lambda o: (voll[o] - 0.8 * (o % 4 == 0) + 0.9 * r.random()))[:r.choice([1, 2, 2, 3])]
        frei.sort()
        a = [(o, (frei[i + 1] if i + 1 < len(frei) else 16) - o) for i, o in enumerate(frei)]
    b = a if r.random() < 0.4 else list(r.choice(MOTIVE[art]))
    form, k = r.choice(FORM4), r.choice([0, 1, 1, 2])
    gang = {}
    for q in "ABC":
        rh = {"A": a, "B": b, "C": r.choice(ANTWORTEN)}[q]
        kk, w = (k if q == "A" else gang["A"][-1][2]), []
        richt = r.choice([1, -1]) if q != "C" else (-1 if kk > 0 else 1)
        for o, d in rh:
            w.append((o, d, kk))
            kk += richt * r.choice([1, 1, 1, 0, 2] if q != "C" else [1, 1])
            if abs(kk) > 3:
                richt = -richt
        gang[q] = w
    gang["C"][-1] = gang["C"][-1][:2] + (min((0, 3, -3), key=lambda z: abs(z - gang["C"][-1][2])),)
    return [(16 * t + o, d, x) for t, q in enumerate(form) for o, d, x in gang[q]]


def _punkte(satz, saetze, art, skala, bass, reibt):
    """Wie gut passt der Entwurf? (0 … 1) saetze: [(Hook-Töne, Länge)] aller Variationen, in denen das Thema spielt"""
    Z = [_n(p, d, _sprosse(k, skala), 90) for p, d, k in satz]
    if len(Z) < 4:
        return 0.0
    von, bis, umfang = DICHTE[art]
    t = [z["t"] for z in Z]
    schritte = [abs(b - a) for a, b in zip(t, t[1:])]
    alle = reib = neben = 0
    for L, N in saetze:
        an = {n["p"] for n in L}
        for h in range(0, N, 64):
            for z in Z:
                y = dict(z, p=z["p"] + h)
                if y["p"] >= N:
                    continue
                alle += 1
                reib += _reibt_lead(y, L, skala)
                neben += y["p"] in an and y["p"] % 8 != 0
    for z in Z:
        b = bass.get(z["p"] % 32) if bass else None
        if b is not None and z["p"] % 4 == 0 and (reibt(z["t"], b) if reibt else (z["t"] - b) % 12 in (1, 11)):
            reib += 0.5 * max(1, len(saetze))
    alle = max(1, alle)
    dichte = len(Z) / 4.0
    form = {
        "passt": max(0.0, 1 - 3.0 * reib / alle),                                              # reibt nicht mit Hook und Bass
        "platz": 1 - 0.8 * neben / alle,                                                       # schlägt nicht dieselben leichten Zeiten an
        "fuehrung": max(0.0, 1 - sum(x > 5 for x in schritte) * 0.25 - sum(x > 7 for x in schritte) * 0.35 - 0.12 * sum(x == 0 for x in schritte)),
        "umfang": 1.0 if 4 <= max(t) - min(t) <= umfang else 0.35 if max(t) - min(t) < 4 else max(0.0, 1 - (max(t) - min(t) - umfang) / 6.0),
        "dichte": 1.0 if von <= dichte <= bis else max(0.0, 1 - abs(dichte - (von if dichte < von else bis)) / 1.2),
        "schluss": 1.0 if t[-1] % 12 == 0 else 0.7 if t[-1] % 12 == 7 else 0.2,
        "gipfel": 1.0 if t.count(max(t)) <= 2 else 0.6,
        "halt": min(1.0, sum(z["p"] % 8 == 0 for z in Z) / (0.4 * len(Z)))}                    # genug Töne auf den schweren Zeiten
    vielfalt, leicht = len(set(t)), sum(z["p"] % 4 != 0 for z in Z) / len(Z)
    form["gesicht"] = {1: 0.05, 2: 0.4, 3: 0.78}.get(vielfalt, 1.0) * (1.0 if vielfalt <= 6 else 0.7)      # drei bis sechs verschiedene Töne
    form["schwung"] = 1.0 if 0.1 <= leicht <= 0.45 else 0.75 if leicht < 0.1 else 0.5             # etwas neben dem Schlag, aber nicht alles
    gew = {"gesicht": 1.5, "schwung": 0.8, "passt": 3, "platz": 1, "fuehrung": 2, "umfang": 1.2, "dichte": 1, "schluss": 1, "gipfel": 0.5, "halt": 1.2}
    p = 1.0
    for n, g in gew.items():
        p *= max(0.02, form[n]) ** (g / sum(gew.values()))
    return p


class Thema:
    """Das Thema der zweiten Melodie: vier Takte, je Track einmal komponiert, in jeder Variation dasselbe."""

    def __init__(self, stil, r, saetze, skala, bass=None, reibt=None):
        art = _art(stil)
        art = "tekk" if art not in DICHTE else art
        gew = WEG_GEWICHT[art]
        beste = {}                                         # je Weg der beste Entwurf – dann entscheidet der Würfel unter den guten
        haupt = max((L for L, _ in saetze), key=len, default=[])
        for i in range(ENTWUERFE):
            weg = list(gew)[i % len(gew)]
            satz = _entwurf(weg, art, haupt, skala, r)
            if not satz:
                continue
            if i // len(gew) % 3:                          # zwei Drittel der Entwürfe mit Durchgängen
                satz = _durchgaenge(satz, r)
            pt = _punkte(satz, saetze, art, skala, bass, reibt)
            if pt > beste.get(weg, (0,))[0]:
                beste[weg] = (pt, satz)
        spitze = max(b[0] for b in beste.values())
        gut = [w for w in beste if beste[w][0] >= spitze - 0.07]
        self.weg = r.choices(gut, [gew[w] for w in gut])[0]
        self.punkte, self.satz = beste[self.weg]

    def linie(self, L, N, skala):
        """Das Thema auf die Länge N gelegt: Phrase für Phrase wörtlich (steigern darf sich der Hook, das Thema hält)"""
        Z = []
        for ph in range(max(1, N // 64)):
            for i, (p, d, k) in enumerate(self.satz):
                if ph * 64 + p < N:
                    v = 96 if p % 16 == 0 else 90 if p % 8 == 0 else 84 if p % 4 == 0 else 78
                    Z.append(dict(_n(ph * 64 + p, d, _sprosse(k, skala), v), i=i))
        return Z


def _einheitlich(Z, L, skala, bass=None, reibt=None):
    """Reibt ein Ton des Themas mit Hook oder Bass, ändert er sich überall gleich – das Thema bleibt ein Thema. Geht das nicht, schweigt er
    nur an der Stelle, an der er reibt. (Z: Töne mit „i“ = welcher Ton des Themas)"""
    def stoert(z):
        b = bass.get(z["p"] % 32) if bass else None
        return _reibt_lead(z, L, skala) or (b is not None and z["p"] % 4 == 0 and bool(reibt(z["t"], b) if reibt else (z["t"] - b) % 12 in (1, 11)))
    gruppen = {}
    for z in Z:
        gruppen.setdefault(z["i"], []).append(z)
    raus = []
    for g in gruppen.values():
        schlimm = sum(stoert(z) for z in g)
        if schlimm:
            k = _k(g[0]["t"], skala)
            for dk in (0, 1, -1):
                neu = [dict(z, t=_sprosse(k + dk, skala)) for z in g]
                n = sum(stoert(z) for z in neu)
                if n < schlimm:
                    g, schlimm = neu, n
                if not n:
                    break
        raus += [z for z in g if not stoert(z)]
    raus.sort(key=lambda z: z["p"])
    for a, b in zip(raus, raus[1:]):
        a["d"] = max(1, min(a["d"], b["p"] - a["p"]))
    for z in raus:
        z.pop("i", None)
    return raus


def motiv(p):
    """Der Kopf des Hooks als Motiv des ganzen Tracks (ab 1.104) → {"e": Einsätze im Takt, "k": Sprossen gegen den ersten Ton, "t": Töne}
    oder None. Begleitfigur, Fills, Bass-Antwort und Signatur-Moment entstehen daraus – so klingt alles nach einem Stück."""
    for me in ("bogen", "kurz"):
        for m in (2, 6, 7, 8, 1):
            mu = p["muster"][m]
            if not any(mu["spuren"][5]):
                continue
            L, _ = _bogen.noten_von(p, m, me)
            skala = p.get("skala") or "Moll"
            for takt in (0, 1):
                g = _geruest([dict(n, p=n["p"] - 16 * takt) for n in L if 16 * takt <= n["p"] < 16 * takt + 16], 5)
                if len(g) >= 3:
                    t = [_bogen.ton(n, skala) for n in g]
                    k = [_k(x, skala) for x in t]
                    return {"e": [int(n["p"]) for n in g], "k": [max(-3, min(4, x - k[0])) for x in k], "t": [int(x) for x in t]}
    return None


def _figur_aus_motiv(mo, r):
    """Die Begleitfigur aus dem Motiv: doppelt so schnell (sie kreist, der Hook schreitet) oder um ein Achtel versetzt (sie antwortet)"""
    if r.random() < 0.65:
        kopf = {}
        for e, k in zip(mo["e"], mo["k"]):
            kopf.setdefault(e // 2, k)
        takt = [(e + h, k) for h in (0, 8) for e, k in sorted(kopf.items())]
    else:
        takt = sorted({(e + 2) % 16: k for e, k in zip(mo["e"], mo["k"])}.items())
    tief = min(k for _, k in takt)
    takt = [(e, k - tief if max(x for _, x in takt) - tief <= 3 else (k - tief) % 4) for e, k in takt]
    gipfel = max(k for _, k in takt)
    if gipfel == 0:                                        # das Motiv bleibt auf einem Ton: die Figur wippt, sonst wäre sie ein Piepsen
        takt = [(e, i % 2) for i, (e, _) in enumerate(takt)]
        gipfel = 1
    return {"takt": takt, "wende": [(e, gipfel - k) for e, k in takt]}


def _figur_bauen(stil, r, mo=None):
    if mo:
        return _figur_aus_motiv(mo, r)
    a = _art(stil)
    rh = r.choice(R_FIGUR[a])
    return {"rh": rh, "fig": r.choice(FIGUREN), "wende": r.choice(FIGUREN), "neu": r.random() < 0.5}


def _figur(f, L, N, skala, mitte):
    Z, i = [], 0
    einsaetze = {n["p"] for n in L}
    if "takt" in f:                                        # aus dem Motiv: jeder Takt gleich, der vierte gespiegelt
        for t in range(4 if N < 128 else 8):
            for o, k in f["wende" if t % 4 == 3 else "takt"]:
                p = 16 * t + o
                if not (p in einsaetze and o % 4):
                    Z.append(_n(p, 2, _sprosse(mitte - 1 + k, skala), 88 if o % 8 == 0 else 78))
        return Z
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
    for Z in linien:                                       # erst die ganze Linie (sie behält ihre Form), nur im Notfall einzelne Töne
        if Z and basis + 12 * okt + max(z["t"] for z in Z) > OBEN[rolle] and basis + 12 * okt + min(z["t"] for z in Z) - 12 >= UNTEN[rolle]:
            for z in Z:
                z["t"] -= 12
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
            if not any(x.get("rolle") == "breakdown" for x in teile[i + 1:]) and i < letzter:
                wer = ("melodie",)                        # der letzte Breakdown stellt das Thema allein vor – im letzten Drop kommt es wieder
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
    if "melodie" in i_ and not any(mk >> i_["melodie"] & 1 for stufen in raus for _, mk in stufen):
        # Kein Teil hat das Thema (oft Lieder mit nur einem Drop): Es kommt in der zweiten Hälfte des längsten Drops – oder Grooves
        kand = [i for i, t in enumerate(teile) if t.get("rolle") in ("drop", "groove", "breakdown") and not t.get("ohne_melodie") and int(t.get("takte") or 0) >= 4]
        if kand:
            i = max(kand, key=lambda i: (teile[i].get("rolle") == "drop", int(teile[i]["takte"]), i))
            takte = int(teile[i]["takte"])
            mit = maske(("melodie", r.choice(["perc", vierte])), gipfel)
            raus[i] = [raus[i][0], [max(8, takte // 2 // 8 * 8), mit]] if takte >= 16 else [[0, mit]]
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
def _linien_melodie(p, skala, thema, methode):
    """Je Variation die zweite Melodie → {m: (Töne, Länge, Prüfzahl oder None)}"""
    raus = {}
    for m, (L, N, zu) in _hooks(p, methode).items():
        mu = p["muster"][m]
        Z = _einheitlich(thema.linie(L, N, skala), L, skala, _mel._bass_toene(mu["spuren"][4], mu["len"]), _mel._reibt_fuer(p))
        if Z:
            raus[m] = (Z, N, zu)
    return raus


def _verlauf_hooks(p):
    """Zu jedem Bogen des Melodie-Verlaufs (ab 1.105) seine Töne → {Bogen: (Töne, Länge, Prüfzahl, Variation)}"""
    v = p.get("verlauf")
    if not isinstance(v, dict):
        return {}
    import verlauf
    raus = {}
    for i, bg in enumerate(v["boegen"]):
        L, N = _bogen.noten_von(verlauf.schatten(p, bg), bg["m"], "bogen")
        if L:
            raus[i] = (L, N, bg["zu"], bg["m"])
    return raus


def _hooks(p, methode):
    """Je Variation die Töne des Hooks → {m: (Töne, Länge, Prüfzahl oder None)}; ohne Hook (Breakdown) ist die Liste leer"""
    raus = {}
    for m in range(13):
        mu = p["muster"][m]
        if M.ROLLE.get(m) == "aufbau" or not any(any(s) for s in mu["spuren"]):
            continue
        hat = any(mu["spuren"][5])
        L, N = _bogen.noten_von(p, m, methode) if hat else ([], 128)
        if hat and (not L or N < 32):
            continue
        raus[m] = (L, N if N % 16 == 0 else 64, M.melodie_pruefzahl(mu) if hat else None)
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
        # komponiert wird für die Variationen, in denen man beide zugleich hört: die Drops – in beiden Spielmethoden
        saetze = [(L, N) for me in ("bogen", "kurz") for m, (L, N, _) in _hooks(p, me).items() if L and M.ROLLE.get(m) in ("haupt", "voll", "gipfel")]
        mu2 = p["muster"][2]
        thema = Thema(stil, r, saetze[:5], skala, _mel._bass_toene(mu2["spuren"][4], mu2["len"]), _mel._reibt_fuer(p))
        d["weg"], d["guete"] = thema.weg, round(float(thema.punkte), 3)
        lang = float(_zweit._merkmal(k).get("lang", 1.0))
        saetze = {me: _linien_melodie(p, skala, thema, me) for me in ("kurz", "bogen")}
        saetze["verlauf"] = {}
        for i, (L, N, zu, m) in _verlauf_hooks(p).items():
            mu = p["muster"][m]
            Z = _einheitlich(thema.linie(L, N, skala), L, skala, _mel._bass_toene(mu["spuren"][4], mu["len"]), _mel._reibt_fuer(p))
            if Z:
                saetze["verlauf"][i] = (Z, N, zu)
        d["verlauf"] = {}
        alle = [Z for sa in saetze.values() for Z, _, _ in sa.values()]
        okt = _in_lage(alle, _zweit._lage(k, grundton), rolle)
        for me, sa in saetze.items():
            for m, (Z, N, zu) in sa.items():
                d[me][str(m)] = _als_linie(Z, N, zu)
        toene = [z for Z in alle for z in Z]
        dauer = min(lang, sek * 5)
    else:
        muster = [m for m in range(13) if M.ROLLE.get(m) != "aufbau" and any(any(s) for s in p["muster"][m]["spuren"])]
        f = _figur_bauen(stil, r, motiv(p) if rolle == "figur" else None)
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
