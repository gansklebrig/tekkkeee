# -*- coding: utf-8 -*-
"""Die zweite Stimme (ab 1.44): eine leise Begleitstimme zur Melodie – wählbar aus / im Drop / durchgehend.

Technik: Die acht Spuren sind vergeben (Kick, Snare, Hat, Percussion, Bass, Melodie, Akkorde, Effekte), und eine neunte Spur ließe
weder das Projekt-Format noch die Bedienung (acht Nummern-Tasten, acht Bits je Stumm-Maske) zu. Darum spielt die zweite Stimme
über eine neunte, unsichtbare Stimme im Klang-Kern (engine.c, E.t[ZW]): sie leiht sich den Klang der Melodie-Spur – oder, wenn
Melodie und Akkord-Spur beide Synths sind, für Gegenstimme, Bordun und Umspielung den der Akkord-Spur als Einzelton –, hat aber
ihre eigene Linie, ihren eigenen Pegel, ihre eigene Seite im Panorama, ihre Lage und ihren Filter. Keine Spur wird geopfert, das
gespeicherte Muster bleibt, wie es ist; ohne zweite Stimme rechnet der Kern nichts zusätzlich.

Die Arten (je Stil gewürfelt, fest je Saat, in der Wurfkarte benannt):
  Antwort       füllt die Atempausen des Hooks (Ruf und Antwort): zwei, drei Töne im Rhythmus seines Kopfs, tiefer, sie löst auf
  Parallele     Terz oder Sexte unter der Melodie, in der Leiter (nie in der Psy-Familie)
  Gegenstimme   lange Töne in Gegenbewegung: steigt die Melodie, sinkt sie – und umgekehrt
  Schatten      die tragenden Töne der Melodie eine Oktave tiefer, weich
  Bordun        Orgelpunkt: der Grundton der Tonart liegt (er folgt den Akkorden nicht) – passt zu Didgeridoo und Handpan
  Umspielung    gebrochene Akkordtöne auf den „Und“-Zählzeiten unter den langen Tönen der Melodie

Die Regeln (pruefen() misst sie, der Test hält sie fest): Die zweite Stimme maskiert den Hook nie – sie liegt immer unter dem
klingenden Melodieton (keine Stimmkreuzung, mindestens eine kleine Terz Abstand) oder spielt in seinen Pausen; auf den schweren
Zeiten keine Sekunde gegen Melodie und keinen Halbton gegen den Bass; nie Akzente; 4–8 dB unter der Melodie (schliff.zweit_pegel),
leicht seitlich, etwas dunkler.

Reine Rechnung (kein Gerät, kein Ton) – läuft unverändert in der Handy-Fassung.
"""
import random as _random

import bogen as _bogen
import melodie as _mel
import modell as M
try:
    import schliff
except ImportError:                      # pragma: no cover
    schliff = None

try:
    import klang as _klang
except ImportError:                      # pragma: no cover
    _klang = None
try:
    import geschmack as _geschmack
except ImportError:                      # pragma: no cover
    _geschmack = None

ARTEN = ("Antwort", "Parallele", "Gegenstimme", "Schatten", "Bordun", "Umspielung")
ART_TEXT = {"Antwort": "antwortet in den Pausen des Hooks", "Parallele": "Terz oder Sexte unter der Melodie", "Gegenstimme": "lange Töne in Gegenbewegung",
            "Schatten": "die tragenden Töne eine Oktave tiefer", "Bordun": "der Grundton liegt (Orgelpunkt)", "Umspielung": "gebrochene Akkordtöne unter langen Tönen"}
STIL = {
    "Ambient-Techno": [("Bordun", 30), ("Gegenstimme", 30), ("Antwort", 20), ("Umspielung", 20)],
    "Downtempo": [("Antwort", 30), ("Parallele", 25), ("Gegenstimme", 25), ("Umspielung", 20)],
    "Dub": [("Antwort", 45), ("Bordun", 20), ("Schatten", 20), ("Parallele", 15)],
    "Dub-Techno": [("Bordun", 35), ("Gegenstimme", 35), ("Schatten", 30)],
    "Synthwave": [("Parallele", 30), ("Umspielung", 30), ("Gegenstimme", 20), ("Schatten", 20)],
    "Darkwave": [("Umspielung", 30), ("Gegenstimme", 30), ("Schatten", 25), ("Parallele", 15)],
    "Tekk": [("Schatten", 35), ("Antwort", 35), ("Parallele", 30)],
    "Hardtekk": [("Schatten", 40), ("Antwort", 40), ("Parallele", 20)],
    "Techno": [("Schatten", 40), ("Bordun", 30), ("Antwort", 30)],
    "Acid": [("Schatten", 40), ("Antwort", 35), ("Bordun", 25)],
    "Psy-Bounce": [("Schatten", 40), ("Antwort", 35), ("Gegenstimme", 25)],
    "Psytrance": [("Gegenstimme", 35), ("Schatten", 30), ("Antwort", 20), ("Umspielung", 15)],
    "Dark Psy": [("Bordun", 35), ("Gegenstimme", 35), ("Schatten", 30)],
    "Psycore": [("Gegenstimme", 40), ("Bordun", 30), ("Schatten", 30)],
    "Hi-Tech": [("Schatten", 40), ("Antwort", 40), ("Bordun", 20)],
    "Hip-Hop": [("Antwort", 45), ("Schatten", 25), ("Parallele", 15), ("Gegenstimme", 15)],
    "Dubstep": [("Antwort", 45), ("Schatten", 30), ("Gegenstimme", 25)],
    "Glitch-Hop": [("Antwort", 45), ("Schatten", 30), ("Gegenstimme", 25)],
}
STIL_SONST = STIL["Tekk"]
NIE_PARALLEL = ("Psytrance", "Dark Psy", "Psycore", "Hi-Tech", "Psy-Bounce", "Darkwave")   # (Darkwave: nur über die Tabelle oben, selten)
ABSTAND = 3                              # so viele Halbtöne bleibt sie mindestens unter dem klingenden Melodieton


# =========================================================================================================
# Der eigene Klang der zweiten Stimme (ab 1.54)
#
# Bis 1.47 lieh sie sich den Klang der Melodie-Spur: bei einem Synth mit anderer Welle, bei einer Aufnahme mit demselben
# Instrument eine Oktave tiefer. Wer alle Synth-Sorten der Melodie verbannt hat, hörte darum immer „dasselbe Instrument tiefer“ –
# keine zweite Farbe. Jetzt bekommt sie ein EIGENES Instrument aus dem Klangvorrat, auf einem eigenen Sample-Platz im Kern
# (engine.c: tm_zweit_klang), gewählt nach musikalischen Paarungs-Regeln je Stil und Art:
#
#   Antwort      ein kontrastierendes Instrument – gezupft antwortet auf gestrichen oder geblasen und umgekehrt
#   Gegenstimme  ein lang klingendes Instrument (Streicher, Bläser, Fläche) gegen einen kurzen Lead
#   Bordun       Didgeridoo, Tanpura, Shruti-Artiges, tiefer Streicher – die Welt-Familie, die unter allem liegt
#   Schatten     ein dunkles Instrument, eine Oktave unter der Melodie
#   Umspielung   etwas Perkussiv-Tonales: Kalimba, Vibraphon, Harfe, Glocken, Gezupftes
#   Parallele    ein verwandtes Instrument (dieselbe Familie, ein anderes Mitglied)
#
# Nie zwei Instrumente im selben Register mit derselben Hüllkurve (sie verschmelzen zu Matsch), nie etwas Schrilles, nie Gesang
# oder Sprache. Die kuratierten Listen je Stil stehen in STIL_KLANG, die Begründung in GENRES.md.
# =========================================================================================================
# Spielweise einer Familie: wie ein Ton entsteht und wie er endet
GEZUPFT = ("saite ", "ton ", "taste ", "bass ")         # angerissen oder angeschlagen – er klingt von selbst ab
GEHALTEN = ("streich ", "blas ", "atmo ")               # gestrichen, geblasen oder liegend – er hält, solange man will
ORGEL = ("Orgel", "Akkordeon", "Harmonium")             # Tasten, die trotzdem halten (der Balg hört nicht auf)
HELL_MAX = 6500                                         # heller darf die zweite Stimme nicht sein (sie soll warm tragen, nicht stechen)
# In dieser Lage muss ihr Grundton liegen (gestimmt auf den Grundton der Tonart) – Bordun und Schatten dürfen tiefer
TON_LAGE = {"Bordun": (26, 62), "Schatten": (30, 66)}
TON_LAGE_SONST = (40, 78)
NIE = ("stimme ", "pad ", "psy ", "fx ", "kick ", "snare ", "hat ", "perc ")   # nie Gesang, Sprache, Kreischen, Geräusche, Trommeln

# Antwort: gezupft antwortet auf gestrichen/geblasen – und umgekehrt
ANTWORT_GEZUPFT = ["ton Kalimba", "ton Marimba", "ton Vibraphon", "ton Mbira", "ton Balafon", "ton Glockenspiel", "ton Glöckchen weich",
                   "saite Harfe", "saite Volksharfe", "saite Nylon", "saite Jazzgitarre", "saite E-Gitarre", "saite Koto", "saite Psalter",
                   "taste Rhodes", "taste E-Piano", "taste Celesta", "taste Wurli", "taste Clavi", "taste Vibraphon weich",
                   "streich Geigen Pizzicato", "streich Celli Pizzicato", "bass Kontrabass Pizzicato"]
ANTWORT_GEHALTEN = ["blas Tenorsax kurz", "blas Tenorsax", "blas Altsax", "blas Klarinette B", "blas Querflöte gerade", "blas Melodica",
                    "blas Horn", "blas Posaune", "blas Okarina", "blas Panflöte", "blas Saxello", "blas Mundharmonika", "blas Altflöte",
                    "streich Violine", "streich Geigen", "streich Bratschen", "streich Celli"]
# Gegenstimme: etwas, das lange klingt
GEGEN_LANG = ["streich Geigen", "streich Celli", "streich Bratschen", "streich Violine", "streich Geigen Tremolo", "streich Celli Tremolo",
              "streich Violine Tremolo", "blas Horn", "blas Posaune", "blas Klarinette", "blas Fagott", "blas Bassflöte", "blas Altflöte",
              "atmo Streicher weich", "atmo Fläche warm", "atmo Chor", "atmo Fläche Glas", "taste Pfeifenorgel Flöten", "taste Truhenorgel",
              "taste Orgel leise"]
# Bordun: die Welt-Familie, die unter allem liegt (passt zu Handpan und Didgeridoo)
BORDUN_KLANG = ["blas Didgeridoo Bordun", "blas Didgeridoo", "saite Tanpura", "saite Sitar Raga", "bass Kontrabass Bogen",
                "bass Kontrabass gestrichen", "bass Orgelpedal", "streich Celli Tremolo", "streich Celli", "atmo Drone", "atmo Dröhnen",
                "taste Truhenorgel", "taste Pfeifenorgel Flöten", "ton Klangschale"]
# Schatten: dunkel, eine Oktave unter der Melodie
SCHATTEN_KLANG = ["bass Kontrabass", "bass E-Bass", "bass Jazzbass", "saite Cello", "saite E-Gitarre dunkel", "streich Celli",
                  "blas Baritonsax", "blas Bassflöte", "blas Fagott", "blas Posaune", "blas Tuba", "taste Rhodes", "taste E-Piano",
                  "ton Marimba", "taste Marimba weich"]
# Umspielung: perkussiv-tonal
UMSPIEL_KLANG = ["ton Kalimba", "ton Kalimba weich", "ton Vibraphon", "ton Marimba", "ton Mbira", "ton Balafon", "ton Glockenspiel",
                 "ton Glöckchen weich", "ton Glocke weich", "ton Röhrenglocke", "ton Zungentrommel", "saite Harfe", "saite Volksharfe",
                 "saite Koto", "saite Psalter", "taste Celesta", "taste Spieluhr", "taste Steeldrum", "taste Vibraphon weich",
                 "streich Geigen Pizzicato"]
ART_KLANG = {"Antwort": ANTWORT_GEZUPFT + ANTWORT_GEHALTEN, "Gegenstimme": GEGEN_LANG, "Bordun": BORDUN_KLANG,
             "Schatten": SCHATTEN_KLANG, "Umspielung": UMSPIEL_KLANG, "Parallele": ANTWORT_GEZUPFT + ANTWORT_GEHALTEN + GEGEN_LANG}

# Was zum Stil gehört (kuratiert, Begründung in GENRES.md „Zweite Stimme“): diese Instrumente werden zuerst gezogen – alles
# andere aus der Liste der Art bleibt als Ausweichmöglichkeit dahinter.
STIL_KLANG = {
    # Psy-Familie: dunkel und organisch, die Welt-Familie trägt (Didgeridoo, Tanpura, Sitar, Kalimba, tiefe Streicher)
    "Psytrance": ["blas Didgeridoo", "saite Tanpura", "saite Sitar", "streich Celli", "ton Kalimba", "blas Bassflöte", "atmo Streicher weich"],
    "Dark Psy": ["blas Didgeridoo Bordun", "blas Didgeridoo", "saite Tanpura", "streich Celli", "streich Celli Tremolo", "atmo Drone", "ton Klangschale"],
    "Psycore": ["blas Didgeridoo", "streich Celli", "streich Celli Tremolo", "saite Tanpura", "bass Kontrabass Bogen", "atmo Dröhnen"],
    "Hi-Tech": ["ton Kalimba", "ton Mbira", "saite Koto", "blas Didgeridoo", "streich Celli", "taste Vibraphon weich"],
    "Psy-Bounce": ["saite E-Gitarre", "ton Kalimba", "streich Celli", "blas Tenorsax kurz", "taste Rhodes"],
    # Tekk und Hardtekk: was er gut findet – E-Gitarre, E-Bass, Tenorsax, Geigen Tremolo, E-Piano
    "Tekk": ["saite E-Gitarre", "bass E-Bass", "blas Tenorsax kurz", "streich Geigen Tremolo", "taste E-Piano", "streich Celli"],
    "Hardtekk": ["saite E-Gitarre", "bass E-Bass", "streich Celli", "blas Posaune", "taste E-Piano"],
    "Techno": ["taste Rhodes", "taste E-Piano", "streich Celli", "ton Marimba", "taste Truhenorgel", "bass E-Bass"],
    "Acid": ["taste Rhodes", "ton Marimba", "streich Celli", "taste E-Piano", "saite Nylon"],
    # Ruhige: Flächen, weiche Tasten, Welt-Töne
    "Ambient-Techno": ["atmo Streicher weich", "atmo Fläche warm", "taste Truhenorgel", "ton Klangschale", "ton Handpan weich",
                       "saite Tanpura", "streich Celli Tremolo"],
    "Dub-Techno": ["atmo Fläche warm", "atmo Streicher weich", "taste Truhenorgel", "bass Orgelpedal", "streich Celli", "ton Klangschale"],
    "Downtempo": ["taste Rhodes", "taste E-Piano", "saite Nylon", "ton Vibraphon", "blas Tenorsax kurz", "saite Harfe", "streich Geigen Tremolo"],
    "Dub": ["blas Melodica", "blas Posaune", "bass E-Bass", "taste Truhenorgel", "blas Tenorsax kurz", "saite E-Gitarre"],
    # Die Wellen: weiche Tasten, Streicher, Hörner
    "Synthwave": ["taste E-Piano", "streich Celli", "blas Horn", "atmo Fläche warm", "ton Glockenspiel"],
    "Darkwave": ["streich Celli", "streich Celli Tremolo", "taste E-Piano", "blas Horn", "atmo Chor"],
    # Beat-Familie: Rhodes, E-Bass, Vibraphon, Harfe
    "Hip-Hop": ["taste Rhodes", "bass E-Bass", "ton Vibraphon", "saite Harfe", "taste Wurli", "saite Nylon"],
    "Dubstep": ["taste Rhodes", "bass E-Bass", "ton Vibraphon", "streich Celli", "saite Harfe"],
    "Glitch-Hop": ["taste Rhodes", "ton Kalimba", "ton Vibraphon", "bass E-Bass", "saite Harfe"],
}


def _spielweise(kennung):
    """„gezupft“ (angerissen/angeschlagen), „gehalten“ (gestrichen/geblasen/liegend) oder „“ (unbekannt, z. B. ein Synth)"""
    if not kennung or not kennung.startswith("frei/"):
        return ""
    name = kennung[5:]
    if "Pizzicato" in name or "Zupfer" in name:
        return "gezupft"
    if " Tremolo" in name or " Bogen" in name or " gestrichen" in name or any(w in name for w in ORGEL):
        return "gehalten"
    if name.startswith(GEHALTEN):
        return "gezupft" if " kurz" in name else "gehalten"
    return "gezupft" if name.startswith(GEZUPFT) else ""


def _familie(kennung):
    """„frei/saite Harfe 3“ → „saite Harfe“ (das Instrument, nicht die einzelne Aufnahme)"""
    if not kennung or "/" not in kennung:
        return str(kennung or "")
    name = kennung.split("/", 1)[1]
    t = name.rsplit(" ", 1)
    return t[0] if len(t) == 2 and t[1].isdigit() else name


def _merkmal(k):
    return (_klang.merkmal(k) or {}) if _klang is not None else {}


def _lage(k, grundton):
    """Wo der Klang nach dem Stimmen liegt (MIDI-Note) – None, wenn er sich nicht stimmen lässt"""
    m = _merkmal(k)
    st = _klang.stimmung(k, grundton, (0,)) if _klang is not None else None
    if not m or m.get("ton") is None or st is None:
        return None
    return float(m["ton"]) + float(st)


def _taugt(k, grundton, lead, art):
    """Taugt dieser Klang als zweite Stimme? lead: {fam, weise, lage, lang} der Melodie (lage/lang None bei einem Synth).

    Verlangt: gestimmt und in der Lage, warm (nicht schrill), vermessen (sonst nicht sauber einzupegeln), ein anderes
    Instrument als die Melodie – und nie zwei Instrumente im selben Register mit derselben Hüllkurve."""
    name = k[5:] if k.startswith("frei/") else k
    tief_erlaubt = art in ("Schatten", "Bordun") and name.startswith("bass ")
    if any(name.startswith(x) for x in NIE) and not tief_erlaubt:
        return False
    m = _merkmal(k)
    if not m or m.get("hell") is None or float(m["hell"]) > HELL_MAX or m.get("ew") is None:
        return False
    lage = _lage(k, grundton)
    von, bis = TON_LAGE.get(art, TON_LAGE_SONST)
    if lage is None or not von <= lage <= bis:
        return False
    if art != "Parallele" and _familie(k) == lead["fam"]:        # ein zweites Instrument – nicht dasselbe noch einmal
        return False
    weise, lang = _spielweise(k), float(m.get("lang", 0.5))
    if art == "Antwort" and lead["weise"] and weise and weise == lead["weise"]:
        return False                                             # Antwort: Kontrast in der Spielweise
    if art == "Gegenstimme" and (weise != "gehalten" or lang < 0.8):
        return False                                             # Gegenstimme: etwas, das wirklich lange klingt
    if art == "Umspielung" and weise != "gezupft":
        return False                                             # Umspielung: perkussiv-tonal, nichts Liegendes
    if art == "Bordun" and lang < 0.8 and " Bordun" not in name:
        return False                                             # ein Orgelpunkt muss liegen können
    if art == "Schatten" and float(m["hell"]) > 2000:
        return False                                             # ein Schatten ist dunkel
    if lead["lage"] is not None and lage > lead["lage"] + 2:
        return False                                             # sie steht unter der Melodie, nicht darüber
    if (art != "Parallele" and weise and weise == lead["weise"] and lead["lage"] is not None
            and abs(lage - lead["lage"]) < 7 and lead["lang"] and 0.5 < lang / max(0.05, lead["lang"]) < 2.0):
        return False                                             # gleiches Register, gleiche Hüllkurve: sie verschmelzen zu Matsch
    return True


def kandidaten(p, stil, art, hoechstens=12):
    """Die passenden Klänge für die zweite Stimme, beste Paarung zuerst (fest je Stil, Art und Saat).
    „raus“ in der Wurfkarte rückt einen Platz weiter – darum eine geordnete Liste statt einer einzelnen Wahl."""
    if _klang is None:
        return []
    grundton = int(p.get("grundton", 0)) % 12
    sp5 = p["spuren"][5]
    lead_kennung = sp5.get("eigen") or ""
    lead_m = _merkmal(lead_kennung) if lead_kennung else {}
    lead = {"fam": _familie(lead_kennung) if lead_kennung else "", "weise": _spielweise(lead_kennung),
            "lage": _lage(lead_kennung, grundton) if lead_kennung else None,
            "lang": float(lead_m["lang"]) if lead_m.get("lang") is not None else None}
    if not lead["weise"] and float(sp5["p"].get("typ", 0)) >= 0.5:
        lead["weise"] = "gezupft"                        # ein Synth-Lead zirpt und sticht: die zweite Stimme darf tragen
    stil_liste = STIL_KLANG.get(stil, STIL_KLANG["Tekk"])
    art_liste = ART_KLANG.get(art, ANTWORT_GEZUPFT)
    raus = set(_geschmack.laden()["raus"]) if _geschmack is not None else set()
    alle = ["frei/" + n for n in _klang.frei_liste()]

    def treffer(namen):
        """genau die Aufnahmen dieser Instrumente („saite Harfe“ → „frei/saite Harfe 1 … 5“, nicht „saite Harfe laut“)"""
        n = set(namen)
        return [k for k in alle if _familie(k) in n]

    # erst die kuratierte Liste des Stils (was zu seinem Klangbild gehört), dann der ganze Vorrat der Art als Ausweg.
    # Welche davon zur Art passen, entscheidet _taugt – darum darf die Stil-Liste breit sein.
    stufen = [treffer(stil_liste), treffer(art_liste)]
    gesehen, geordnet = set(), []
    for stufe, liste in enumerate(stufen):
        gut = [k for k in liste if k not in raus and k not in gesehen and _taugt(k, grundton, lead, art)]
        if not gut:
            continue
        # innerhalb einer Stufe nach Geschmack gewichtet mischen (fest je Saat) – eine Familie höchstens zweimal
        r = _random.Random(f"{stil}/{p.get('saat', 0)}/zweitklang/{art}/{stufe}")
        gewichtet = _geschmack.filtern(sorted(gut)) if _geschmack is not None else sorted(gut)
        je_familie = {}
        while gewichtet and len(geordnet) < hoechstens:
            k = r.choice(gewichtet)
            gewichtet = [x for x in gewichtet if x != k]
            fam = _familie(k)
            if je_familie.get(fam, 0) >= 2:
                continue
            je_familie[fam] = je_familie.get(fam, 0) + 1
            gesehen.add(k)
            geordnet.append(k)
        if len(geordnet) >= hoechstens:
            break
    return geordnet


def klang_regler(p, stil, art, kennung):
    """Die Regler des eigenen Klangs → {klang, tune, keyref, decay, rel, vol, lagen} (oder None)"""
    if _klang is None or not kennung:
        return None
    grundton = int(p.get("grundton", 0)) % 12
    st = _klang.stimmung(kennung, grundton, (0,))
    m = _merkmal(kennung)
    if st is None or not m:
        return None
    lang = float(m.get("lang", 0.5))
    # Ausklang: liegende Arten dürfen klingen, kurze Arten enden zügig – aber nie länger, als die Aufnahme hergibt
    decay = {"Bordun": 1.0, "Gegenstimme": 1.0, "Schatten": 0.7, "Parallele": 0.7, "Antwort": 0.55, "Umspielung": 0.4}.get(art, 0.6)
    if lang < 0.4:
        decay = min(decay, 0.5)
    lagen = [(k, b, g) for k, b, g in _klang.lagen(kennung) if _klang.frei_slot(k[5:]) is not None]
    # vol bleibt 1: der ganze Pegel steckt im Faktor auf den Fader der Melodie (schliff.zweit_pegel)
    return {"klang": kennung, "tune": round(float(st), 2), "keyref": grundton, "decay": round(decay, 3), "rel": 0.25,
            "vol": 1.0, "lagen": [[k, b, g] for k, b, g in lagen[:6]]}


def _t(s, skala, c=0):
    return _bogen.ton({"s": s, "c": c}, skala)


def _rung_unter(grenze, skala):
    """die höchste Akkord-Sprosse, deren Ton höchstens „grenze“ (Halbtöne) ist"""
    k = 12
    while k > -15 and _t(_mel.leiter_akkord(k), skala) > grenze:
        k -= 1
    return k


def _z(p, d, s, v):
    return {"p": int(p), "d": max(1, int(d)), "s": int(s), "c": 0, "v": int(max(40, min(108, v)))}


def _klingt(L, a, b, skala):
    """die Melodietöne, die zwischen den Schritten a und b klingen (jeder mindestens zwei Schritte lang gedacht)"""
    return [n for n in L if n["p"] < b and n["p"] + max(2, n["d"]) > a]


def _luecken(L, N, mindest=6):
    """Pausen der Melodie → [(ab, bis)] – ab dem Ende eines Tons bis zum nächsten Einsatz (oder zum Ende der Linie)"""
    raus = []
    for i, n in enumerate(L):
        ab = n["p"] + max(2, min(n["d"], 8))
        bis = L[i + 1]["p"] if i + 1 < len(L) else N
        if bis - ab >= mindest:
            raus.append((ab, bis, n))
    return raus


# ---------------------------------------------------------------------------------------------------------
# Die Arten: Melodie L (Noten mit p, d, s, c, v – sortiert), Länge N → Noten der zweiten Stimme
# ---------------------------------------------------------------------------------------------------------
def _antwort(L, N, skala, r, probe=False):
    # je zwei Takte höchstens eine Antwort: in der größten Pause
    je = {}
    for ab, bis, vor in _luecken(L, N):
        f = ab // 32
        if f not in je or bis - ab > je[f][1] - je[f][0]:
            je[f] = (ab, bis, vor)
    zelle = [b["p"] - a["p"] for a, b in zip(L, L[1:3])] if len(L) >= 3 else [2, 2]
    raus = []
    for i, f in enumerate(sorted(je)):
        ab, bis, vor = je[f]
        start = ab + 1 + ((ab + 1) % 2)
        platz = bis - start - 1
        if platz < 3:
            continue
        anz = 3 if platz >= 8 else 2
        ab_ = [0]
        for d in zelle[:anz - 1]:
            ab_.append(ab_[-1] + max(2, min(4, d)))
        while ab_[-1] > platz - 2 and len(ab_) > 2:
            ab_.pop()
        if ab_[-1] > platz - 1:
            ab_ = [0, 2] if platz >= 3 else [0]
        kb = _rung_unter(_bogen.ton(vor, skala) - ABSTAND, skala)
        offen = vor["s"] % 7 != 0 or vor["c"]
        formen = [[kb - 1, kb, kb - 1], [kb, kb - 1, kb - 2], [kb - 2, kb - 1, kb]]
        ks = formen[(i + r.randrange(3)) % 3][-len(ab_):]
        if offen:                                         # die Melodie blieb offen: die Antwort löst auf den Grundton auf
            heim = max((k for k in range(kb - 3, kb + 1) if _mel.leiter_akkord(k) % 7 == 0), default=ks[-1])
            ks[-1] = heim
        for j, (o, k) in enumerate(zip(ab_, ks)):
            letzt = j == len(ab_) - 1
            raus.append(_z(start + o, min(6, bis - (start + o) - 1) if letzt else max(1, ab_[j + 1] - o), _mel.leiter_akkord(k), vor["v"] - 14 - (0 if letzt else 4)))
    return raus


def _parallele(L, N, skala, r, probe=False):
    iv = r.choice([-2, -2, -5])
    raus = []
    for n in L:
        if n["c"] or (n["d"] < 2 and n["p"] % 2):
            continue
        raus.append(dict(_z(n["p"], n["d"], n["s"] + iv, n["v"] - 14), iv=iv))
    return raus


def _gegenstimme(L, N, skala, r, probe=False):
    if len(L) < 2:
        return []
    toene = sorted(_bogen.ton(n, skala) for n in L)
    k = _rung_unter(toene[len(toene) // 2] - 5, skala)
    k_tief = _rung_unter(toene[0] - 14, skala)
    vorher, raus = None, []
    einsaetze = {n["p"] for n in L}
    for t in range(N // 16):
        im = [n for n in L if n["p"] // 16 == t]
        mitte = (sum(_bogen.ton(n, skala) for n in im) / len(im)) if im else vorher
        if vorher is not None and mitte is not None:
            k -= (mitte > vorher + 0.5) - (mitte < vorher - 0.5)         # Gegenbewegung
        if mitte is not None:
            vorher = mitte
        p = next((16 * t + o for o in (0, 8, 4, 12) if 16 * t + o not in einsaetze), 16 * t + 2)
        kl = _klingt(L, p, 16 * (t + 1), skala)
        oben = _rung_unter(min(_bogen.ton(n, skala) for n in kl) - ABSTAND, skala) if kl else k
        k = max(k_tief, min(k, oben))
        raus.append(_z(p, 16 * (t + 1) - p - 2, _mel.leiter_akkord(k), 84))
    return raus


def _schatten(L, N, skala, r, probe=False):
    dicht = len(L) / max(1.0, N / 16.0) > 8
    raster = 8 if dicht else 4
    raus = [_z(n["p"], min(n["d"], 8), n["s"] - 7, n["v"] - 16) for n in L if not n["c"] and n["p"] % raster == 0 and (n["d"] >= 2 or dicht)]
    if len(raus) < max(2, N // 32):                       # kaum Töne auf den Schlägen: die geraden Achtel dazu
        raus = [_z(n["p"], min(n["d"], 8), n["s"] - 7, n["v"] - 16) for n in L if not n["c"] and n["p"] % 2 == 0]
    return raus


def _bordun(L, N, skala, r, probe=False):
    if not L:
        return []
    tief = min(_bogen.ton(n, skala) for n in L)
    s0 = 7 * ((tief - ABSTAND) // 12)                    # der Grundton unter der Melodie
    for _ in range(12):                                  # Sicherheitsnetz: die Suche endet immer (nichts darf hier stehen bleiben)
        if _t(s0, skala) <= tief - ABSTAND:
            break
        s0 -= 7
    raus = []
    for ab in range(0, N, 32):
        x = ab / float(N)
        s = s0
        if 0.5 <= x < 0.75 and N >= 128:                  # im dritten Viertel des Bogens die Quinte darüber – wenn sie unter der Melodie bleibt
            kl = _klingt(L, ab, ab + 32, skala)
            if not kl or _t(s0 + 4, skala) <= min(_bogen.ton(n, skala) for n in kl) - ABSTAND:
                s = s0 + 4
        raus.append(_z(ab, 30, s, 80))
    return raus


def _umspielung(L, N, skala, r, probe=False):
    einsaetze = {n["p"] for n in L}
    figur = r.choice([[0, -1, -2, -1], [-2, -1, 0, -1], [0, -2, -1, -2]])
    raus, i = [], 0
    for t in range(N // 16):
        if sum(1 for n in L if n["p"] // 16 == t) > 6:
            continue
        for o in (2, 6, 10, 14):
            p = 16 * t + o
            if p in einsaetze:
                continue
            kl = _klingt(L, p, p + 2, skala) or [n for n in L if n["p"] < p][-1:] or L[:1]
            k = _rung_unter(min(_bogen.ton(n, skala) for n in kl) - ABSTAND, skala)
            raus.append(_z(p, 2, _mel.leiter_akkord(k + figur[i % 4]), 74 + (6 if o in (2, 10) else 0)))
            i += 1
    return raus


BAUER = {"Antwort": _antwort, "Parallele": _parallele, "Gegenstimme": _gegenstimme, "Schatten": _schatten, "Bordun": _bordun, "Umspielung": _umspielung}


def saeubern(Z, L, N, skala, bass_ton=None, reibt=None, frei=False):
    """Die Regeln durchsetzen: unter der klingenden Melodie bleiben (Abstand), auf den schweren Zeiten keine Sekunde gegen die
    Melodie und kein Halbton gegen den Bass, nicht in den Keller. Was sich nicht retten lässt, fällt weg."""
    if not L:
        return []
    toene = sorted(_bogen.ton(n, skala) for n in L)
    boden = toene[len(toene) // 2] - 22
    raus = []
    for z in sorted(Z, key=lambda n: n["p"]):
        if not 0 <= z["p"] < N:
            continue
        z = dict(z)
        z["d"] = max(1, min(z["d"], N - z["p"]))
        ok = False
        for _ in range(6):
            kl = _klingt(L, z["p"], z["p"] + z["d"], skala)
            tz = _bogen.ton(z, skala)
            if kl and tz > min(_bogen.ton(n, skala) for n in kl) - ABSTAND:
                pass
            elif z["p"] % 4 == 0 and any((_bogen.ton(n, skala) - tz) % 12 in (1, 2, 10, 11) for n in _klingt(L, z["p"], z["p"] + 1, skala)):
                pass
            elif not frei and z["p"] % 4 == 0 and bass_ton and bass_ton.get(z["p"] % 32) is not None and (
                    reibt(tz, bass_ton[z["p"] % 32]) if reibt else (tz - bass_ton[z["p"] % 32]) % 12 in (1, 11)):
                pass
            else:
                ok = True
                break
            if z.get("iv") == -2:                         # Terz reibt: die Sexte versuchen
                z["s"], z["iv"] = z["s"] - 3, -5
            elif frei:
                z["s"] -= 7 if z["s"] % 7 == 0 else 4      # (Bordun: Grundton bleibt Grundton, die Quinte fällt auf ihn zurück)
            else:
                z["s"] = _mel.leiter_akkord(_mel.sprosse(_mel.naechster_akkordton(z["s"])) - 1)
        if ok and _bogen.ton(z, skala) >= boden:
            raus.append(z)
    # sich selbst nicht überlagern: ein Ton endet, wo der nächste beginnt
    for a, b in zip(raus, raus[1:]):
        a["d"] = max(1, min(a["d"], b["p"] - a["p"]))
    return [z for i, z in enumerate(raus) if i == 0 or z["p"] != raus[i - 1]["p"]]


def pruefen(Z, L, N, skala, bass_ton=None, reibt=None, frei=False):
    """Regelverstöße einer zweiten Stimme zählen → {"kreuzung", "sekunde", "bass", "akzent"} (alles 0 = sauber)"""
    f = {"kreuzung": 0, "sekunde": 0, "bass": 0, "akzent": 0}
    for z in Z:
        tz = _bogen.ton(z, skala)
        kl = _klingt(L, z["p"], z["p"] + z["d"], skala)
        if kl and tz > min(_bogen.ton(n, skala) for n in kl) - ABSTAND:
            f["kreuzung"] += 1
        if z["p"] % 4 == 0 and any((_bogen.ton(n, skala) - tz) % 12 in (1, 2, 10, 11) for n in _klingt(L, z["p"], z["p"] + 1, skala)):
            f["sekunde"] += 1
        if not frei and z["p"] % 4 == 0 and bass_ton and bass_ton.get(z["p"] % 32) is not None and (
                reibt(tz, bass_ton[z["p"] % 32]) if reibt else (tz - bass_ton[z["p"] % 32]) % 12 in (1, 11)):
            f["bass"] += 1
        if z["v"] >= 110:
            f["akzent"] += 1
    return f


def _schritte(Z, N, skala):
    raus = {}
    for z in Z:
        if 0 <= z["p"] < N and str(z["p"]) not in raus:
            raus[str(z["p"])] = [int(z["v"]), max(-64, min(63, _bogen.ton(z, skala))), max(1, min(32, int(z["d"]))), 100, 1, 0, 0]
    return raus


def linie(p, m, methode, art, r_saat, skala=None):
    """Die zweite Stimme zu Variation m in dieser Spielmethode → (Noten, Länge) – oder ([], 0)"""
    skala = skala or p.get("skala") or "Moll"
    L, N = _bogen.noten_von(p, m, methode)
    if len(L) < 2 or N < 32:
        return [], 0
    mu = p["muster"][m]
    bass = mu["spuren"][4]
    bt = _mel._bass_toene(bass, mu["len"])
    r = _random.Random(f"{r_saat}/{m}")
    Z = BAUER[art](L, N, skala, r)
    Z = saeubern(Z, L, N, skala, bt, _mel._reibt_fuer(p), frei=art == "Bordun")
    return Z, N


def _spiel(p, raus):
    """(wirksame Anschlagstärke, mittlere Tondauer in Sekunden) der geschriebenen Linie – so gewichtet, wie p_zweit misst"""
    schritte = [s for d in (raus.get("kurz") or {}).values() for s in (d.get("s") or {}).values() if s]
    if not schritte or schliff is None:
        return 80.0, 0.5
    return schliff._spiel([s[0] for s in schritte], [s[2] for s in schritte], schliff.schritt_sek(p))


def _spanne(raus):
    """tiefster und höchster Ton der geschriebenen Linie (Halbtöne über dem Grundton) – oder (None, None)"""
    ts = [s[1] for d in (raus.get("kurz") or {}).values() for s in (d.get("s") or {}).values() if s]
    return (min(ts), max(ts)) if ts else (None, None)


def _lead_basis(p, grundton):
    """Wo der Klang der Melodie liegt (MIDI-Note des Grundtons, so wie der Kern ihn spielt) – Synth wie Aufnahme"""
    sp5 = p["spuren"][5]
    q = sp5["p"]
    if float(q.get("typ", 0)) >= 0.5:
        return 36 + grundton + 12 * int(float(q.get("okt", 1)))
    lg = _lage(sp5.get("eigen") or "", grundton)
    return lg if lg is not None else 36 + grundton + 24


def _oktave(p, art, kennung, tief, hoch):
    """Um wie viele Oktaven der eigene Klang verschoben wird, damit die zweite Stimme im Register unter der Melodie sitzt.

    Die Linie ist in Halbtönen über dem Grundton geschrieben – das trägt nur, wenn der Klang der zweiten Stimme in derselben
    Oktavlage steht wie der der Melodie. Ein Cello (Grundton C4) unter einer Flöte (C6) klänge sonst zwei Oktaven zu tief; der
    Schatten darunter landete bei 55 Hz und fiele dem Hochpass des Kerns (140 Hz) zum Opfer. Darum: erst die Lagen angleichen,
    dann dafür sorgen, dass kein Ton unter MIDI 48 (131 Hz) rutscht – aber nie so weit hinauf, dass sie die Melodie kreuzt."""
    grundton = int(p.get("grundton", 0)) % 12
    basis = _lage(kennung, grundton)
    if basis is None or tief is None:
        return 0
    okt = int(round((_lead_basis(p, grundton) - basis) / 12.0))
    grenze = okt + 1                                             # höchstens eine Oktave über der angeglichenen Lage (sonst kreuzt sie)
    while okt < grenze and basis + 12 * okt + tief < 48:         # nicht in den Keller (Hochpass des Kerns)
        okt += 1
    return max(-2, min(3, okt))


def regler(p, stil, art, r, klang_nr=0, vel=None, dauer=None, spanne=(None, None)):
    """Der Klang der zweiten Stimme → Regler für den Kern (tm_zweit, tm_zweit_klang).

    Ab 1.54 bekommt sie zuerst einen EIGENEN Klang (klang_waehlen); findet sich keiner, leiht sie sich wie bis 1.47 den der
    Melodie- oder Akkord-Spur. klang_nr: welche Paarung (0 = die beste; „raus“ in der Wurfkarte rückt weiter)."""
    q5, q6 = p["spuren"][5]["p"], p["spuren"][6]["p"]
    synth5, synth6 = float(q5.get("typ", 0)) >= 0.5, float(q6.get("typ", 0)) >= 0.5
    ks = kandidaten(p, stil, art)
    eigen = klang_regler(p, stil, art, ks[int(klang_nr) % len(ks)]) if ks else None
    quelle = 5 if eigen else (6 if (synth5 and synth6 and art in ("Gegenstimme", "Bordun", "Umspielung")) else 5)
    pan5 = float(q5.get("pan", 0))
    seite = -1.0 if pan5 > 0.01 else (1.0 if pan5 < -0.01 else r.choice([-1.0, 1.0]))
    d = {"quelle": quelle, "pan": round(0.3 * seite, 2), "okt": 0, "cut": -0.1 if quelle == 5 else 0.0, "hall": 0.08, "echo": 0.0,
         "frei": 1 if art == "Bordun" else 0, "welle": -1, "klang": "", "klang_nr": int(klang_nr) % max(1, len(ks)),
         "tune": 0.0, "keyref": 0, "decay": 0.6, "rel": 0.25, "vol": 0.5, "lagen": []}
    if eigen:
        d.update(eigen)
        d["cut"] = -0.15 if art in ("Bordun", "Gegenstimme") else -0.1   # etwas dunkler als die Melodie (ihre Linie liegt ohnehin tiefer)
        d["okt"] = _oktave(p, art, eigen["klang"], spanne[0], spanne[1])
    elif quelle == 6:
        d["okt"] = int(round(float(q5.get("oct", 0)) - float(q6.get("oct", 0))))
    elif synth5:
        # derselbe Synth, andere Welle: verwandt, aber nicht derselbe Klang (zum Dreieck – ab 1.46 – der Sinus: weich bleibt weich)
        d["welle"] = {0: 1, 1: 0, 2: 1, 3: 2}.get(int(float(q5.get("wave", 0))), -1)
    if art == "Antwort":
        d["echo"] = 0.2 if stil in ("Dub", "Dub-Techno") else 0.1
    if art in ("Bordun", "Gegenstimme"):
        d["hall"] = 0.12
    if schliff is not None and hasattr(schliff, "zweit_pegel"):
        try:
            d["gain"] = schliff.zweit_pegel(p, stil, art, quelle, d["welle"], eigen, vel, dauer)
        except TypeError:                                 # (ältere Fassung ohne eigenen Klang)
            d["gain"] = schliff.zweit_pegel(p, stil, art, quelle, d["welle"])
    else:
        d["gain"] = 0.5
    return d


def klang_tauschen(p, stil=None, art=None, weiter=1):
    """„raus“ in der Wurfkarte: sofort auf die nächste passende Paarung (die Linie bleibt, nur der Klang wechselt).
    → die neue Kennung oder None (kein eigener Klang möglich)."""
    stil = stil or p.get("stil") or "Tekk"
    z = p.get("zweit") if isinstance(p.get("zweit"), dict) else None
    if not z:
        return None
    art = art or z.get("art") or "Schatten"
    ks = kandidaten(p, stil, art)
    if not ks:
        return None
    r = _random.Random(f"{stil}/{p.get('saat', 0)}/zweit")
    nr = (int(z.get("klang_nr", 0)) + int(weiter)) % len(ks)
    vel_, dauer_ = _spiel(p, z)
    neu = regler(p, stil, art, r, klang_nr=nr, vel=vel_, dauer=dauer_, spanne=_spanne(z))
    z.update(neu)
    return z.get("klang") or None


def setzen(p, stil=None, saat=None):
    """Zu jeder Variation mit Melodie die Linie der zweiten Stimme schreiben – für „Kurz“ und für „Bögen“ (p["zweit"]).
    Ändert nichts anderes am Projekt."""
    stil = stil or p.get("stil") or "Tekk"
    saat = p.get("saat", 0) if saat is None else saat
    skala = p.get("skala") or "Moll"
    r = _random.Random(f"{stil}/{saat}/zweit")
    vorrat = [(a, g) for a, g in STIL.get(stil, STIL_SONST) if not (a == "Parallele" and stil in NIE_PARALLEL and stil != "Darkwave")]
    # Gedächtnis (ab 1.59): nicht zweimal hintereinander dieselbe Art – sie prägt, wie die zweite Stimme antwortet
    letzte = []
    try:
        import gedaechtnis as _ged
        letzte = [str((x.get("zweit") or "")) for x in reversed(_ged.hooks(stil))][:2]
    except Exception:
        letzte = []
    gew = [g * (0.2 if a == (letzte[0] if letzte else None) else (0.6 if a in letzte else 1.0)) for a, g in vorrat]
    art = r.choices([a for a, _ in vorrat], gew)[0]
    haupt = 2 if any(p["muster"][2]["spuren"][5]) else next((m for m in range(13) if any(p["muster"][m]["spuren"][5])), None)
    raus = {"art": art, "kurz": {}, "bogen": {}}
    if haupt is None:
        raus.update(regler(p, stil, art, r))
        p["zweit"] = raus
        return raus
    # trägt die gewürfelte Art beim Hook nichts (z. B. Antwort ohne Pausen), die nächste des Stils
    # Trägt die gewürfelte Art nichts, kam bis 1.58 immer die schwerste des Stils – in Dark Psy landete darum jeder zweite Wurf
    # beim „Schatten“. Ab 1.59 entscheidet der Würfel auch über die Reihenfolge der Ausweichmöglichkeiten.
    rest = [a for a, _ in vorrat if a != art]
    r.shuffle(rest)
    for a in [art] + rest + ["Schatten"]:
        Z, N = linie(p, haupt, "kurz", a, f"{stil}/{saat}/zweit/{a}", skala)
        if len(Z) >= max(2, N // 32):
            art = a
            break
    raus["art"] = art
    hat_bogen = (p.get("bogen") or {}).get("muster") or {}
    for m in range(min(13, len(p["muster"]))):
        mu = p["muster"][m]
        if not any(mu["spuren"][5]):
            continue
        zu = M.melodie_pruefzahl(mu)
        Z, N = linie(p, m, "kurz", art, f"{stil}/{saat}/zweit/{art}", skala)
        if Z:
            raus["kurz"][str(m)] = {"n": N, "s": _schritte(Z, N, skala), "zu": zu}
        if str(m) in hat_bogen:
            Z, N = linie(p, m, "bogen", art, f"{stil}/{saat}/zweit/{art}", skala)
            if Z:
                raus["bogen"][str(m)] = {"n": N, "s": _schritte(Z, N, skala), "zu": zu}
    vel_, dauer_ = _spiel(p, raus)
    raus.update(regler(p, stil, art, r, vel=vel_, dauer=dauer_, spanne=_spanne(raus)))
    p["zweit"] = raus
    return raus


def verlauf_setzen(p, stil=None, saat=None):
    """Zu jedem Bogen des Melodie-Verlaufs (verlauf.py, ab 1.105) die Linie der zweiten Stimme → zweit["verlauf"] = {Bogen: Linie}"""
    import verlauf
    z, v = p.get("zweit"), p.get("verlauf")
    if not isinstance(z, dict):
        return
    z.pop("verlauf", None)
    if not isinstance(v, dict) or z.get("art") not in BAUER:
        return
    stil, saat, skala = stil or p.get("stil") or "Tekk", p.get("saat", 0) if saat is None else saat, p.get("skala") or "Moll"
    raus = {}
    for i, bg in enumerate(v["boegen"]):
        Z, N = linie(verlauf.schatten(p, bg), bg["m"], "bogen", z["art"], f"{stil}/{saat}/zweit/{z['art']}/verlauf/{i}", skala)
        if Z:
            raus[str(i)] = {"n": N, "s": _schritte(Z, N, skala), "zu": bg["zu"]}
    z["verlauf"] = raus


def noten_von(p, m, methode=None):
    """die Linie der zweiten Stimme (wie gespeichert) → (Noten mit Stufen, Länge)"""
    skala = p.get("skala") or "Moll"
    z = p.get("zweit") or {}
    meth = methode or M.spielmethode(p)
    d = (z.get("bogen") or {}).get(str(m)) if (meth == "bogen" and str(m) in ((p.get("bogen") or {}).get("muster") or {})) else (z.get("kurz") or {}).get(str(m))
    if not d:
        return [], 0
    noten = []
    for k in sorted(d["s"], key=int):
        v, nt, ln = d["s"][k][:3]
        st, c = _bogen.stufe(int(nt), skala)
        noten.append({"p": int(k), "d": int(ln), "s": st, "c": c, "v": int(v)})
    return noten, d["n"]
