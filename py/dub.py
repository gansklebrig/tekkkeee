# -*- coding: utf-8 -*-
"""
Tekk-Maschine – Dub (ab 1.35 von Grund auf neu): Riddims aus der Hand, vier Spielarten, ein Mischpult als Dramaturgie.

Was Dub ausmacht (und was der alte Dub falsch machte):
  Tempo        Dub wird in Vierteln bei 124–150 gezählt (gefühlt halb so schnell: 62–75). Ein Takt hat 16 Schritte: Rim/Snare auf
               der Drei (Schritt 8), der Skank auf Zwei und Vier (4 und 12), Hats in Achteln mit betontem „und“. Der alte Dub
               spielte genau dieses Raster bei 66–80 – also in halbem Tempo: ein Skank alle 1,6 s, eine Drei alle 3,3 s. Er kroch.
  Schlagzeug   One Drop: Kick und Rim fallen zusammen auf die Drei, die Eins bleibt leer (Carlton Barrett) · Rockers: Kick auf
               Eins und Drei (Sly Dunbar) · Steppers: Kick auf jeder Viertel, Rim auf der Drei (Jah Shaka, Iration Steppas) ·
               gebrochen (Psydub): Kick auf der Eins und synkopiert vor der Vier. Ghost-Notes auf der Rim, die Hat schleppt.
  Bass         die Leitstimme. Ein Riddim ist eine feste, zweitaktige Bass-Figur über ein oder zwei Akkorden, die das ganze
               Stück trägt: Grundton auf der Eins, Dreiklangstöne, Achtel und punktierte Achtel, und Luft – meist um die Drei.
               Sie wird nicht gewürfelt, sondern steht in der Riddim-Sammlung unten; der Würfel wählt und stimmt sie.
  Harmonik     ein oder zwei Moll-Akkorde je zwei Takte (i–iv, i–VII, i–v, i–VI, phrygisch i–bII) oder ein Orgelpunkt.
  Skank        kurzer Akkord auf Zwei und Vier (Klavier und Orgel, Gitarre), als „chk-a“ doppelt oder bei Steppers auf jedem
               „und“; dazu die Orgel-Bubble (links-rechts-links auf den Achteln zwischen den Schlägen).
  Melodie      Melodica (Augustus Pablo), Bläsersatz, Flöte – im Ethno-Dub Shehnai, Sitar, Flöten, Kalimba, Handpan.
  Mischpult    das eigentliche Instrument (King Tubby, Lee Perry, Scientist): Spuren fallen heraus, ein einzelner Schlag fliegt
               ins Bandecho, die Rim schlägt in den Federhall, die Rückkopplung steigt, der Filter fährt – immer am Ende einer
               Phrase von vier oder acht Takten, nie gestreut.
  Klangbild    warm, tief, räumlich: runder Bass ohne Klick, gedämpfte Höhen, Bandecho (punktierte Achtel) und langer Hall.

Abgrenzung: Dub-Techno hat die gerade Kick bei 114–124 und Akkorde im Nebel statt eines Riddims; Dubstep den Wobble-Bass;
Downtempo die Snare auf Zwei und Vier.

Der Aufbau im Projekt: die dreizehn Variationen sind Mischpult-Zustände desselben Riddims (Riddim, Vokal, Version = Riddim mit
Echo-Wurf am Ende, Echo-Loch, Drum & Bass …); die Liedformen (generator.FORMEN["Dub"]) setzen sie taktgenau zu Phrasen zusammen –
„sechs Takte Riddim, zwei Takte Version“ ist ein Echo-Wurf am Phrasenende.
"""
import random as _random

from modell import SKALEN, schritt

L = 32
SPIELARTEN = [("Roots", 30), ("Steppers", 24), ("Ethno-Dub", 28), ("Digital", 18)]
SPIELART_NAMEN = [a for a, _ in SPIELARTEN]
TEMPO = {"Roots": (124, 140), "Steppers": (134, 146), "Ethno-Dub": (126, 142), "Digital": (138, 150)}
SWING = {"Roots": (0.1, 0.16), "Steppers": (0.04, 0.09), "Ethno-Dub": (0.08, 0.14), "Digital": (0.0, 0.05)}
TITEL = {"Intro": "Intro", "Haupt": "Riddim", "Voll": "Vokal", "Break": "Echo-Loch", "Haupt 2": "Version", "Haupt 3": "Version 2",
         "Voll 2": "Vokal 2", "Voll 3": "Vokal 3", "Gipfel": "Alle", "Aufbau": "Hall-Fahne", "Nackt": "Drum & Bass", "Outro": "Outro",
         "Aufbau 2": "Filter-Fahrt"}

# ---------------------------------------------------------------------------------------------------------
# Die Riddims. Bass: je Takt „Stelle.Länge.Stufe“ (Sechzehntel im Takt · Länge in Sechzehnteln · Stufe der Leiter über dem
# Grundton des Akkords: 0 Grundton, 2 Terz, 4 Quinte, 6 Septime, 7 Oktave, −1 Septime darunter, −3 Quinte darunter; ein „>“
# dahinter gleitet in den Ton). akk: Stufe des Akkords je Takt (zwei Einträge) oder je halbem Takt (vier).
# kick: onedrop · rockers · steppers · bruch · digital     skank: zv (Zwei und Vier) · chka (doppelt) · und (jedes „und“) · synk
# hat: off (Achtel, „und“ betont) · shuffle · fliegend (offene Hat auf Zwei und Vier – „Flying Cymbal“) · nur_off · sechzehn
# ---------------------------------------------------------------------------------------------------------
RIDDIMS = [
    # ---- Roots: One Drop und Rockers ----
    dict(name="Steinweg", arten=("Roots",), kick="rockers", akk=[0, 3], skank="zv", hat="off",
         bass="0.3.0 4.2.0 6.2.2 10.2.4 12.3.2 | 0.3.0 6.2.2 8.2.4 12.2.2 14.2.0"),
    dict(name="Tiefer Fluss", arten=("Roots", "Ethno-Dub"), kick="onedrop", akk=[0, 6], skank="chka", hat="shuffle",
         bass="0.2.0 2.2.0 6.2.4 10.3.2 14.2.0 | 0.2.0 2.2.0 6.2.4 8.4.2"),
    dict(name="Wurzelgrund", arten=("Roots",), kick="onedrop", akk=[0, 0], skank="zv", hat="fliegend",
         bass="0.4.0 6.1.0 7.3.2 12.2.4 14.2.2 | 0.4.0 8.2.-1 10.3.0"),
    dict(name="Morgenland", arten=("Roots", "Steppers"), kick="rockers", akk=[0, 4], skank="zv", hat="off",
         bass="0.2.0 3.1.0 4.2.4 8.2.2 10.2.4 14.2.6 | 0.4.0 6.2.4 8.2.2 12.3.0"),
    dict(name="Langer Atem", arten=("Roots", "Ethno-Dub"), kick="onedrop", akk=[0, 3], skank="zv", hat="shuffle",
         bass="0.6.0 8.2.4 12.3.2 | 0.6.0 8.2.2 10.2.4 14.1.0"),
    dict(name="Treppe", arten=("Roots",), kick="rockers", akk=[0, 5], skank="chka", hat="off",
         bass="0.2.0 2.2.2 4.2.4 8.3.4 12.2.2 | 0.2.0 2.2.2 4.2.4 8.4.7"),
    dict(name="Hinterhof", arten=("Roots",), kick="onedrop", akk=[0, 0, 0, 6], skank="zv", hat="shuffle",
         bass="2.2.0 4.2.0 8.3.4 12.2.2 14.2.0 | 2.2.0 4.2.2 8.4.0 14.2.-1"),
    # ---- Steppers: die Kick marschiert, der Bass kreist ----
    dict(name="Marsch", arten=("Steppers",), kick="steppers", akk=[0, 0], skank="und", hat="nur_off",
         bass="0.3.0 4.2.0 8.2.0 10.2.2 12.2.4 | 0.3.0 4.2.0 8.2.0 10.2.-1 12.3.0"),
    dict(name="Zion-Tor", arten=("Steppers", "Digital"), kick="steppers", akk=[0, 6], skank="zv", hat="nur_off",
         bass="0.2.0 2.1.0 4.2.7 6.1.0 10.2.0 12.2.6 14.1.4 | 0.2.0 2.1.0 4.2.7 6.1.0 8.3.4 12.3.2"),
    dict(name="Unterstrom", arten=("Steppers", "Ethno-Dub"), kick="steppers", akk=[0, 0], skank="zv", hat="shuffle",
         bass="0.4.0 6.2.0 8.2.2 10.1.0 14.2.-1 | 0.4.0 6.2.0 8.2.4 10.1.2 12.3.0"),
    dict(name="Krieger", arten=("Steppers",), kick="steppers", akk=[0, 3], skank="und", hat="sechzehn",
         bass="0.2.0 3.1.0 4.2.0 8.2.4 11.1.4 12.2.2 | 0.2.0 3.1.0 4.2.0 8.2.6 10.2.4 12.2.2 14.2.0"),
    dict(name="Tiefland", arten=("Steppers", "Roots"), kick="steppers", akk=[0, 3], skank="zv", hat="nur_off",
         bass="0.5.0 8.3.0 12.2.2 14.1.4 | 0.5.0 8.3.0 12.3.-3"),
    # ---- Ethno-Dub / Psydub: Sub-Bass mit Gleiten, phrygische Farbe, Handtrommeln ----
    dict(name="Karawane", arten=("Ethno-Dub",), kick="bruch", akk=[0, 1], skalen=("Phrygisch",), skank="synk", hat="shuffle",
         bass="0.4.0 6.2.0 8.2.1 10.3.0> | 0.4.0 6.2.4 8.2.2 10.2.0 12.2.-1>"),
    dict(name="Tempelhof", arten=("Ethno-Dub",), kick="onedrop", akk=[0, 0], skank="zv", hat="shuffle",
         bass="0.5.0 8.2.0 10.2.2 12.2.3 14.1.2 | 0.5.0 10.2.-1> 12.3.0"),
    dict(name="Wüstenwind", arten=("Ethno-Dub",), kick="bruch", akk=[0, 0, 5, 6], skank="synk", hat="sechzehn",
         bass="0.3.0 3.2.0 8.2.4 10.2.2 14.2.0 | 0.3.0 3.2.0 6.2.2 8.2.0 11.2.0 14.1.4"),
    dict(name="Mondfähre", arten=("Ethno-Dub", "Roots"), kick="onedrop", akk=[0, 3], skank="zv", hat="off",
         bass="0.6.0 10.2.4 12.2.6> 14.1.4 | 0.5.0 8.2.2 10.2.4 12.3.0>"),
    dict(name="Basar", arten=("Ethno-Dub", "Steppers"), kick="steppers", akk=[0, 6], skank="synk", hat="shuffle",
         bass="0.2.0 4.2.0 6.2.1 8.2.2 12.2.1 14.2.0 | 0.2.0 4.2.0 6.2.-1 8.4.0"),
    dict(name="Lehmkrug", arten=("Ethno-Dub",), kick="bruch", akk=[0, 0], skank="zv", hat="sechzehn",
         bass="0.3.0 3.2.4 6.2.0 10.2.6> 12.2.7 | 0.3.0 3.2.4 6.2.0 10.2.2 12.2.-1 14.1.0"),
    # ---- Digital: Maschinen-Trommeln, der Bass pulst in Achteln ----
    dict(name="Schaltkreis", arten=("Digital",), kick="digital", akk=[0, 0], skank="zv", hat="sechzehn",
         bass="0.1.0 2.1.0 4.2.0 6.1.2 8.1.0 10.1.0 12.2.-1 14.1.0 | 0.1.0 2.1.0 4.2.0 6.1.2 8.1.3 10.1.2 12.2.0"),
    dict(name="Kassette", arten=("Digital", "Steppers"), kick="steppers", akk=[0, 3], skank="und", hat="nur_off",
         bass="0.2.0 3.2.0 6.2.0 8.2.4 11.2.4 14.1.2 | 0.2.0 3.2.0 6.2.0 8.2.6 10.2.4 12.2.2"),
    dict(name="Neonlicht", arten=("Digital",), kick="digital", akk=[0, 5], skank="chka", hat="sechzehn",
         bass="0.1.0 2.1.7 4.1.0 6.1.7 8.1.0 10.1.7 12.2.4 14.1.2 | 0.1.0 2.1.7 4.1.0 6.1.7 8.2.4 10.2.2 12.3.0"),
    dict(name="Funkturm", arten=("Digital", "Steppers"), kick="steppers", akk=[0, 6], skank="zv", hat="off",
         bass="0.3.0 4.2.0 8.2.0 10.2.2 12.1.0 14.1.-1 | 0.3.0 4.2.0 8.2.4 10.2.2 12.3.0"),
]
RIDDIM_NAMEN = [rd["name"] for rd in RIDDIMS]

# Handtrommel-Muster des Ethno-Dub (eine Spur, ein Klang: tief = der Bass-Schlag „Dum“, hoch = „Tek“ über die Tonhöhe):
# (Stelle im Takt, Ton über dem Grundschlag in Halbtönen, Stärke)
HANDTROMMEL = {
    "Maqsum": [(0, 0, 112), (2, 7, 92), (6, 7, 96), (8, 0, 108), (12, 7, 98), (14, 7, 62), (5, 7, 48), (10, 7, 50)],
    "Baladi": [(0, 0, 112), (2, 0, 100), (6, 7, 96), (8, 0, 108), (12, 7, 98), (15, 7, 54), (10, 7, 50)],
    "Keherwa": [(0, 0, 112), (2, 0, 70), (4, 7, 92), (6, 5, 66), (8, 7, 96), (10, 5, 58), (12, 0, 100), (14, 7, 90)],
    "Ayub": [(0, 0, 112), (3, 7, 70), (4, 0, 96), (6, 7, 98), (8, 0, 110), (11, 7, 70), (12, 0, 94), (14, 7, 98)],
    "Kreis": [(0, 0, 108), (3, 5, 84), (6, 7, 92), (8, 0, 76), (10, 7, 88), (11, 5, 56), (14, 7, 80)],
}
NYABINGHI = [(0, 0, 98), (2, 0, 74), (8, 0, 94), (10, 0, 70)]          # der Herzschlag der Funde-Trommel: bumm-bumm … bumm-bumm


def spielart_waehlen(r):
    return r.choices(SPIELART_NAMEN, [w for _, w in SPIELARTEN])[0]


def anlage(stil, saat, art="Klassisch"):
    """Spielart, Tempo und Swing eines Wurfs (eigener Würfel – hängt nur an Stil und Saat)"""
    r = _random.Random(f"{stil}/{saat}/spielart")
    sa = spielart_waehlen(r)
    lo, hi = TEMPO[sa]
    if art == "Verträumt":
        hi = lo + (hi - lo) // 3
    elif art == "Wild":
        lo = hi - (hi - lo) // 3
    return sa, r.randint(lo, hi), round(r.uniform(*SWING[sa]), 3)


# ---------------------------------------------------------------------------------------------------------
# Harmonik
# ---------------------------------------------------------------------------------------------------------
def _stufe(skala, d):
    st = SKALEN.get(skala) or SKALEN["Moll"]
    return (d // len(st)) * 12 + st[d % len(st)]


def akkord_art(skala, d):
    """„moll“, „dur“ oder None (vermindert, übermäßig, keine Siebenton-Leiter) für den Dreiklang auf Stufe d"""
    st = SKALEN.get(skala) or []
    if len(st) != 7:
        return "moll" if d % max(1, len(st)) == 0 else None
    g, t, q = st[d % 7], st[(d + 2) % 7], st[(d + 4) % 7]
    if (q - g) % 12 != 7:
        return None
    return {3: "moll", 4: "dur"}.get((t - g) % 12)


def skank_ton(skala, d):
    """Welchen Ton der Skank (ein Moll-Dreiklang als ein Klang) für den Akkord auf Stufe d spielt – in Halbtönen über dem Grundton.
    Moll-Akkord: sein Grundton. Dur-Akkord: der Moll-Dreiklang eine kleine Terz darunter (über dem Bass klingt das als Dur mit
    Sexte – so greifen es Gitarre und Orgel im Reggae oft); passt auch der nicht in die Leiter: None."""
    st = SKALEN.get(skala) or SKALEN["Moll"]
    art = akkord_art(skala, d)
    g = st[d % len(st)]
    if art == "moll":
        n = g
    elif art == "dur" and (g - 3) % 12 in st and (g + 4) % 12 in st:
        n = g - 3
    else:
        return None
    n %= 12
    return n - 12 if n > 5 else n


def passt(rd, skala):
    return (not rd.get("skalen") or skala in rd["skalen"]) and all(skank_ton(skala, d) is not None for d in rd["akk"])


def riddims_fuer(spielart, skala):
    da = [rd for rd in RIDDIMS if spielart in rd["arten"] and passt(rd, skala)]
    return da or [rd for rd in RIDDIMS if spielart in rd["arten"] and set(rd["akk"]) == {0}] or [RIDDIMS[2]]


def akkorde(rd, skala):
    """Akkordfolge für Kern und Melodie-Engine: je Takt (oder halbem Takt) ein Akkord, die Folge ist genau ein Muster lang"""
    st = SKALEN.get(skala) or SKALEN["Moll"]
    stufen = [(_stufe(skala, d % len(st)) - (12 if d % len(st) >= 4 else 0)) for d in rd["akk"]]
    if len(set(stufen)) == 1:
        return {"stufen": [0] * 8, "n": 1, "schritte": 32, "fest": True}
    return {"stufen": stufen + [0] * (8 - len(stufen)), "n": len(stufen), "schritte": L // len(stufen), "fest": True}


def _akk_bei(rd, pos):
    return rd["akk"][(pos % L) * len(rd["akk"]) // L]


# ---------------------------------------------------------------------------------------------------------
# Die Stimmen des Riddims
# ---------------------------------------------------------------------------------------------------------
def bass(rd, skala, zweite=False):
    """Die Bass-Figur des Riddims ausschreiben. zweite: die Abwandlung für die Versionen – der zweite Takt hält nach der Eins
    inne und kommt erst mit dem Schluss wieder (der Mischer hat den Bass kurz herausgenommen)."""
    s = {}
    for takt, teil in enumerate(rd["bass"].split("|")):
        for j, tok in enumerate(teil.split()):
            gleitet = tok.endswith(">")
            pos, ln, d = [int(x) for x in tok.rstrip(">").split(".")]
            if zweite and takt == 1 and 2 < pos < 10:
                continue
            k = takt * 16 + pos
            ton = _stufe(skala, d + _akk_bei(rd, k)) - (_stufe(skala, _akk_bei(rd, k)) - _stufe_tief(skala, _akk_bei(rd, k)))
            s[k] = schritt(vel=114 if pos == 0 else (104 if ln >= 3 else (98 if pos % 4 == 0 else 92)), note=ton, laenge=ln, slide=1 if gleitet else 0)
    return s


def _stufe_tief(skala, d):
    """Grundton des Akkords in der Lage des Basses: Stufen ab der Quinte liegen unter dem Grundton der Tonart (wie in p["akkorde"])"""
    st = SKALEN.get(skala) or SKALEN["Moll"]
    return _stufe(skala, d % len(st)) - (12 if d % len(st) >= 4 else 0)


def kick(r, art):
    if art == "onedrop":
        s = {8: 118, 24: 118}
    elif art == "rockers":
        s = {0: 114, 8: 112, 16: 114, 24: 112}
        if r.random() < 0.5:
            s[22] = 70                                                # leiser Vorschlag vor der Drei
    elif art == "steppers":
        s = {i: (116 if i % 8 == 0 else 108) for i in range(0, L, 4)}
    elif art == "bruch":                                              # Psydub: Eins, dann synkopiert vor und nach der Drei
        s = {0: 116, 10: 98, 16: 116, 22: 78, 26: 102}
        if r.random() < 0.5:
            s[7] = 64
    else:                                                             # digital: Eins und Drei, dazu ein Doppelschlag der Maschine
        s = {0: 116, 8: 110, 16: 116, 24: 110, 6: 84, 27: 80}
    return {k: schritt(vel=v) for k, v in s.items()}


def rim(r, lauf=False, digital=False):
    """Rim auf der Drei – immer. Dazu leise Geister-Schläge auf den Sechzehnteln davor und danach (sie kommen nicht jedes Mal)."""
    s = {8: schritt(vel=110), 24: schritt(vel=114)}
    if not digital:
        for i in r.sample([3, 7, 11, 14, 19, 22, 27, 30], r.randint(2, 3)):
            s[i] = schritt(vel=r.choice([38, 44, 50]), prob=r.choice([100, 75, 60]))
    if lauf:                                                          # Phrasenende: der Timbale-Lauf, mit dem ein Reggae-Schlagzeuger übergibt
        for i, v in ((26, 72), (28, 76), (29, 70), (30, 96), (31, 102)):
            s[i] = schritt(vel=v, note=(0 if digital else {26: 0, 28: 2, 29: 2, 30: 0, 31: -2}[i]))
    return s


def hat(r, form):
    s = {}
    for i in range(L):
        t = i % 4
        if form == "off" and i % 2 == 0:                              # Achtel, das „und“ betont
            s[i] = schritt(vel=96 if t == 2 else 58)
        elif form == "shuffle" and (i % 2 == 0 or t == 3):            # „ts – ts-t“: das Sechzehntel vor dem Schlag kommt mit Swing
            s[i] = schritt(vel={0: 60, 2: 94, 3: 46}[t], prob=100 if t != 3 else r.choice([100, 80]))
        elif form == "fliegend" and i % 8 == 4:                       # Flying Cymbal: die offene Hat zischt auf Zwei und Vier
            s[i] = schritt(vel=100, laenge=2)
        elif form == "nur_off" and t == 2:
            s[i] = schritt(vel=98 if i % 8 == 6 else 90)
        elif form == "sechzehn":
            s[i] = schritt(vel=[66, 40, 92, 46][t], prob=100 if i % 2 == 0 else 85)
    return s


def skank(form):
    """Wo der Skank schlägt (die Töne setzt skank_setzen nach der Akkordfolge): immer neben dem Schlag"""
    s = {}
    for i in range(L):
        t = i % 8
        if form in ("zv", "chka") and t == 4:
            s[i] = (100, 1)
        elif form == "chka" and t == 5:                               # „chk-a“: der Aufschlag gleich hinterher, leiser
            s[i] = (62, 1)
        elif form == "und" and i % 4 == 2:                            # Steppers: auf jedem „und“
            s[i] = (98 if t == 6 else 86, 1)
        elif form == "synk" and (t == 4 or i % 16 == 14):             # Zwei und Vier, dazu ein Vorgriff vor der nächsten Eins
            s[i] = (98 if t == 4 else 70, 1)
    return s


def bubble():
    """Orgel-Bubble: links – rechts – links auf den Achteln zwischen den Schlägen (tief, hoch mit dem Skank, tief)"""
    s = {}
    for i in range(L):
        t = i % 8
        if t in (2, 6):
            s[i] = schritt(vel=70 if t == 2 else 64, note=0, laenge=1)
        elif t == 4:
            s[i] = schritt(vel=84, note=12, laenge=1)
    return s


def handtrommel(r, name=None):
    name = name or r.choice(list(HANDTROMMEL))
    m = HANDTROMMEL[name]
    s = {}
    for takt in (0, 1):
        for pos, ton, v in m:
            if v < 60 and r.random() < 0.3:
                continue
            s[takt * 16 + pos] = schritt(vel=v, note=ton, prob=100 if v >= 60 else 75)
    for pos, ton, v in ((27, 7, 58), (29, 5, 70), (30, 7, 84), (31, 0, 92)):     # kleiner Lauf in die nächste Eins
        if r.random() < 0.6:
            s[pos] = schritt(vel=v, note=ton, prob=80)
    return s


def nyabinghi(r):
    s = {t * 16 + pos: schritt(vel=v, note=ton) for t in (0, 1) for pos, ton, v in NYABINGHI}
    for pos in r.sample([5, 13, 21, 29, 30], 2):                      # die Repeater-Trommel wirft ein, zwei helle Schläge ein
        s[pos] = schritt(vel=r.choice([60, 72]), note=12, prob=70)
    return s


def maschinen_perc(r):
    """Digital: Kuhglocke/Conga der Trommelmaschine – ein festes kleines Muster"""
    s = {i: schritt(vel=v, note=n) for i, v, n in ((3, 80, 0), (6, 92, 0), (11, 76, 0), (14, 88, 5), (19, 80, 0), (22, 92, 0), (27, 70, 0), (30, 90, 5))}
    for i in r.sample(sorted(s), 2):
        s.pop(i)
    return s


def teile(r, rd, spielart, skala, mit_bubble):
    kick_ = kick(r, rd["kick"])
    digital = spielart == "Digital"
    if spielart == "Ethno-Dub" or (spielart != "Digital" and not mit_bubble and r.random() < 0.3):
        drei = handtrommel(r)
    elif digital:
        drei = maschinen_perc(r)
    else:
        drei = bubble() if mit_bubble else nyabinghi(r)
    hat_b = {"off": "shuffle", "shuffle": "off", "fliegend": "fliegend", "nur_off": "sechzehn", "sechzehn": "nur_off"}[rd["hat"]]
    return dict(kick=kick_, rim=rim(r, digital=digital), rim_f=rim(r, lauf=True, digital=digital), hat=hat(r, rd["hat"]), hat_b=hat(r, hat_b),
                bass=bass(rd, skala), bass_b=bass(rd, skala, zweite=True), skank=skank(rd["skank"]),
                skank_b=skank({"zv": "chka", "chka": "zv", "und": "zv", "synk": "zv"}[rd["skank"]]), drei=drei)


def _skank_schritte(sk_form, rd, skala):
    s = {}
    for k, (v, ln) in sk_form.items():
        s[k] = schritt(vel=v, note=skank_ton(skala, _akk_bei(rd, k)) or 0, laenge=ln)
    return s


def plan(r, t, rd, skala):
    """Die dreizehn Plätze als Zustände des Mischpults über demselben Riddim (Titel siehe TITEL)"""
    def takt(s, nr):
        return {k: v for k, v in s.items() if nr * 16 <= k < nr * 16 + 16}

    def ab(s, von):
        return {k: v for k, v in s.items() if k >= von}

    def bis(s, ende):
        return {k: v for k, v in s.items() if k < ende}

    kick_, rim_, hat_, bass_, drei = t["kick"], t["rim"], t["hat"], t["bass"], t["drei"]
    sk, sk_b = _skank_schritte(t["skank"], rd, skala), _skank_schritte(t["skank_b"], rd, skala)
    sk_m = _skank_schritte(skank("zv"), rd, skala)                     # unter der Melodie: schlicht auf Zwei und Vier – sie hat das Wort
    ton = {0: schritt(vel=100, laenge=4)}                              # Platzhalter: die Melodie-Engine setzt die Melodie
    mel = {0: schritt(vel=100, laenge=3), 6: schritt(vel=92, laenge=2), 16: schritt(vel=96, laenge=3)}
    einwurf = {29: schritt(vel=92, note=7), 30: schritt(vel=104, note=7), 31: schritt(vel=110)}
    return {
        # Intro: der Skank steht allein im Echo, die Hat zählt mit, am Ende ruft der Rim-Lauf die Band herein
        "Intro": {1: ab(t["rim_f"], 26), 2: hat_, 6: sk, 3: ab(drei, 16)},
        "Haupt": {0: kick_, 1: rim_, 2: hat_, 3: drei, 4: bass_, 6: sk},                                   # Riddim
        "Voll": {0: kick_, 1: rim_, 2: hat_, 3: drei, 4: bass_, 5: mel, 6: sk_m},                            # Vokal: die Melodie singt
        # Echo-Loch: alles bricht weg – ein Skank und ein Rim-Schlag stehen im Echo, der Bass kommt im zweiten Takt zurück
        "Break": {1: {8: schritt(vel=112)}, 2: ab(hat_, 24), 4: takt(bass_, 1), 5: ton, 6: {4: sk.get(4) or schritt(vel=100)}},
        # Version: der Riddim mit dem Wurf am Phrasenende – die Trommeln setzen auf der letzten Drei aus, Rim und Skank fliegen
        "Haupt 2": {0: bis(kick_, 24), 1: bis(rim_, 25), 2: bis(hat_, 24), 3: bis(drei, 24), 4: bass_, 6: sk},
        # Version 2: die Kick ist herausgenommen – Bass, Rim, Hat und die Bubble tragen allein
        "Haupt 3": {1: rim_, 2: t["hat_b"], 3: drei, 4: t["bass_b"], 6: takt(sk, 0)},
        "Voll 2": {0: kick_, 1: rim_, 2: t["hat_b"], 3: drei, 4: bass_, 5: mel, 6: sk_m},
        # Vokal 3: das Phrasenende der Melodie – ihr letzter Ton fliegt ins Echo, der Rim-Lauf übergibt
        "Voll 3": {0: kick_, 1: t["rim_f"], 2: hat_, 3: drei, 4: bass_, 5: mel, 6: sk_m},
        "Gipfel": {0: kick_, 1: t["rim_f"], 2: t["hat_b"], 3: drei, 4: bass_, 5: mel, 6: sk_m, 7: {0: schritt(vel=100)}},
        # Hall-Fahne: Kick und Bass weg, Skank und Melodie schwimmen im Hall, die Rim schlägt in die Feder
        "Aufbau": {1: {8: schritt(vel=100), 24: schritt(vel=112)}, 2: takt(hat_, 1), 5: ton, 6: sk, 7: {16: schritt(vel=90)}},
        "Nackt": {0: kick_, 1: rim_, 2: hat_, 4: bass_},                                                  # Drum & Bass
        "Outro": {0: takt(kick_, 0), 1: rim_, 2: hat_, 3: takt(drei, 0), 6: sk, 4: takt(t["bass_b"], 0)},
        # Filter-Fahrt: der ganze Riddim hinter dem Tiefpass, der aufgeht; am Ende wirft die Rim ein
        "Aufbau 2": {0: kick_, 1: {**rim_, **einwurf}, 2: hat_, 3: drei, 4: t["bass_b"], 6: sk_b},
    }


def spur(projekt, nr, r):
    """„Spur würfeln“ im Dub: eine andere Fassung dieser Stimme – der Bass bekommt die Figur eines anderen Riddims, der über
    dieselben Akkorde geht; der Skank eine andere Schlagfolge; die Trommeln eine andere Spielweise. Immer aus der Sammlung."""
    skala = projekt.get("skala") if projekt.get("skala") in SKALEN else "Moll"
    sa = projekt.get("spielart") if projekt.get("spielart") in SPIELART_NAMEN else "Roots"
    rd = next((x for x in RIDDIMS if x["name"] == projekt.get("riddim")), RIDDIMS[2])
    if nr == 0:
        return kick(r, r.choice({"Roots": ["onedrop", "rockers"], "Steppers": ["steppers", "rockers"], "Ethno-Dub": ["bruch", "onedrop", "steppers"],
                                 "Digital": ["digital", "steppers"]}[sa]))
    if nr == 1:
        return rim(r, lauf=r.random() < 0.35, digital=sa == "Digital")
    if nr == 2:
        return hat(r, r.choice(["off", "shuffle", "nur_off", "sechzehn"]))
    if nr == 3:
        if projekt["spuren"][3].get("name") == "Bubble":
            return bubble()
        return maschinen_perc(r) if sa == "Digital" else (handtrommel(r) if sa == "Ethno-Dub" or r.random() < 0.5 else nyabinghi(r))
    if nr == 4:
        gleich = [x for x in RIDDIMS if x["akk"] == rd["akk"] and x["name"] != rd["name"]] or [x for x in RIDDIMS if set(x["akk"]) == {0}]
        andere = r.choice(gleich)
        return bass(dict(andere, akk=rd["akk"]), skala, zweite=r.random() < 0.25)
    if nr == 6:
        return _skank_schritte(skank(r.choice(["zv", "chka", "synk"] + (["und"] if sa in ("Steppers", "Digital") else []))), rd, skala)
    return {r.choice([16, 24, 28]): schritt(vel=90)}


# ---------------------------------------------------------------------------------------------------------
# Klänge je Spielart
# ---------------------------------------------------------------------------------------------------------
KLANG = {
    "Roots": dict(
        kick=["kick Dub", "kick Akustik", "kick Samt", "kick Jazz", "kick Rost"],
        rim=["snare Dub Rim", "snare Rim Holz", "snare Franken Rimshot", "snare Lofi Rim", "snare Rim Boom Bap"],
        hat=["hat Rost zu", "hat Staub", "hat Hi-Hat echt", "hat Akustik", "hat Besen zu"],
        hat_offen=["hat Rost offen", "hat Rost halb", "hat Staub offen", "hat Besen offen"],
        perc=["perc Conga echt", "perc Bongo tief", "perc Tumba", "perc Rahmentrommel", "perc Dub Tom"],
        bass=["bass E-Bass T", "bass E-Bass F", "bass E-Bass L", "bass E-Bass 1", "bass E-Bass 2", "bass Jazzbass", "bass Dub rund", "bass Dub rund"],
        skank=["ton Skank Klavier Orgel", "ton Skank Klavier", "ton Skank Orgel", "ton Skank Gitarre"],
        melodie=[("Melodica", ["blas Melodica"], 40), ("Bläser", ["blas Posaune", "blas Trompete", "blas Tenorsax", "blas Altsax", "blas Bläsersatz", "blas Horn"], 35),
                 ("Flöte", ["blas Querflöte", "blas Blockflöte", "blas Altflöte"], 15), ("Harmonika", ["blas Mundharmonika", "blas Chromonika"], 10)],
        fx=["fx Federhall", "fx Dub Sirene", "fx Echo Tropfen", "fx Handsirene"]),
    "Steppers": dict(
        kick=["kick Dub", "kick Samt", "kick Soft Kick", "kick Pure", "kick Satt"],
        rim=["snare Dub Rim", "snare Linn Rim", "snare Rim Boom Bap", "snare Lofi Rim", "snare Rim Holz"],
        hat=["hat Rost zu", "hat Linn zu", "hat Staub", "hat Shaker klein", "hat Cabasa"],
        hat_offen=["hat Rost offen", "hat Linn offen", "hat Staub offen"],
        perc=["perc Bongo hoch", "perc Bongo tief", "perc Conga echt", "perc Shaker V", "perc Dub Tom"],
        bass=["bass Dub rund", "bass Dub rund", "bass Sub", "bass Dub", "bass Orgelbass"],
        skank=["ton Skank Orgel", "ton Skank Orgel", "ton Skank Klavier Orgel", "ton Dub Akkord", "ton Skank Gitarre"],
        melodie=[("Melodica", ["blas Melodica"], 45), ("Bläser", ["blas Posaune", "blas Horn", "blas Trompete Dämpfer", "blas Bläsersatz"], 30),
                 ("Flöte", ["blas Querflöte", "blas Altflöte", "blas Flöte weich"], 25)],
        fx=["fx Dub Sirene", "fx Dub Sirene", "fx Handsirene", "fx Federhall", "fx Echo Tropfen"]),
    "Ethno-Dub": dict(
        kick=["kick Dub", "kick Pauke dumpf", "kick Cajon", "kick Samt", "kick Grosse Trommel"],
        rim=["perc Darbuka S", "perc Tabla Na", "snare Rim Holz", "perc Rahmentrommel Hand", "perc Rahmentrommel gedämpft", "snare Dub Rim", "perc Udu 3"],
        hat=["hat Shaker klein", "hat Shaker gross", "hat Cabasa", "hat Rassel weich", "hat Schellen", "hat Tamburin"],
        hat_offen=["hat Fingerzimbel", "hat Triangel", "hat Schellen"],
        perc=["perc Tabla Ghe", "perc Tabla Tun", "perc Darbuka 1", "perc Darbuka 4", "perc Darbuka leise", "perc Djembe", "perc Udu 1", "perc Udu 2", "perc Conga echt",
              "perc Rahmentrommel 2", "perc Rahmentrommel 4", "perc Bobobo tief", "perc Maultrommel"],
        bass=["bass Dub rund", "bass Sub", "bass Dub rund"],
        skank=["ton Skank Gitarre", "ton Skank Orgel", "ton Skank Klavier Orgel", "ton Skank Gitarre"],
        melodie=[("Shehnai", ["blas Shehnai"], 14), ("Sitar", ["saite Sitar Raga", "saite Sitar"], 16), ("Flöte", ["blas Panflöte", "blas Altflöte", "blas Flöte weich", "blas Okarina"], 22),
                 ("Kalimba", ["ton Kalimba", "ton Mbira", "ton Balafon"], 14), ("Handpan", ["ton Handpan weich", "ton Zungentrommel"], 14),
                 ("Zither", ["saite Dan Tranh", "saite Koto"], 10), ("Melodica", ["blas Melodica"], 10)],
        fx=["perc Gong", "ton Klangschale", "perc Nepal-Glocke", "fx Ozeantrommel", "fx Gong Kratzen", "saite Sitar Gleiten"],
        bordun=["blas Didgeridoo Bordun", "blas Didgeridoo 1", "blas Didgeridoo 3", "saite Tanpura", "blas Didgeridoo Phrase"]),
    "Digital": dict(
        kick=["kick Linn", "kick CR78", "kick Rhythm King", "kick Dub", "kick Samt"],
        rim=["snare Linn Rim", "snare 505", "snare CR78", "snare Dub Rim", "snare Lofi Rim"],
        hat=["hat 505 zu", "hat Linn zu", "hat CR78 zu", "hat Rhythm King zu"],
        hat_offen=["hat 505 offen", "hat Linn offen", "hat Rhythm King offen"],
        perc=["perc 505 Kuhglocke", "perc Linn Conga", "perc CR78 Bongo", "perc 505 Conga", "perc Linn Tom", "perc Kuhglocke"],
        bass=[],
        skank=["ton Dub Akkord", "ton Skank Orgel", "ton Skank Klavier"],
        melodie=[("Melodica", ["blas Melodica"], 50), ("Bläser", ["blas Trompete Dämpfer", "blas Saxello", "blas Posaune", "blas Altsax"], 30),
                 ("Orgel", ["taste Dub Orgel 2", "taste Dub Orgel 3", "taste Orgel"], 20)],
        fx=["fx Dub Sirene", "fx Handsirene", "fx Echo Tropfen", "fx Federhall"]),
}
BUBBLE = ["taste Orgel leise", "taste Orgel 1", "taste Orgel 2", "taste Orgel 3", "taste Dub Orgel 2", "taste Truhenorgel"]
WELT_SPUREN = ("Shehnai", "Sitar", "Kalimba", "Handpan", "Zither", "Bordun", "Welt")


def klaenge(r, projekt, setz):
    """Kick rund und tief, Rim trocken, die Hat der Spielart; Bubble/Handtrommel; der Bass als lauteste, rundeste Stimme; Melodie-
    Instrument; der Skank als voller Akkord-Klang; Effekte des Mischers (oder im Ethno-Dub ein Bordun)."""
    import generator as G
    import klang
    grundton = int(projekt.get("grundton", 0)) % 12
    sa = projekt.get("spielart") or "Roots"
    kl = KLANG[sa]
    rd = next((x for x in RIDDIMS if x["name"] == projekt.get("riddim")), RIDDIMS[0])

    def da(namen):
        return [k for k in G._da(namen) if "Dubstep" not in k]

    def nimm(namen, ersatz):
        vorrat = da(namen)
        return r.choice(vorrat) if vorrat else ersatz

    def lage(namen, von, bis, weit=7.0):
        """Klänge, deren Grundton nach dem Stimmen in [von, bis] liegt – notfalls eine Oktave versetzt: [(Kennung, Oktav-Versatz)]"""
        raus = []
        for k in da(namen):
            m, st = klang.merkmal(k), klang.stimmung(k, grundton)
            if not m or st is None or abs(st) > weit:
                continue
            for okt in (0, -12, 12):
                if von <= m["ton"] + st + okt <= bis:
                    raus.append((k, okt))
                    break
        return [x for x in raus if x[1] == 0] or raus

    setz(0, "Kick", nimm(kl["kick"], "kick/Weich"), "kick", decay=1.0, mal=0.95)
    setz(1, "Rim", nimm(kl["rim"], "snare/Rim"), "snare", mal=1.0, rev=0.22, dly=0.08, pan=0.08)
    fliegend = rd["hat"] == "fliegend"
    setz(2, "Hat", nimm(kl["hat_offen"] if fliegend else kl["hat"], "hat/Zu"), "hat", pan=-0.22, cut=0.92 if not fliegend else 0.8, var=0.25,
         decay=0.5 if fliegend else 1.0, mal=1.3 if not fliegend else 1.0, rev=0.08, dly=0.05)
    orgel = lage(BUBBLE, 43, 62)
    mit_bubble = sa in ("Roots", "Steppers") and bool(orgel) and r.random() < (0.65 if sa == "Roots" else 0.35)
    if mit_bubble:
        k, okt = r.choice(orgel)
        setz(3, "Bubble", k, "ton", mal=1.1, decay=0.3, pan=0.3, rev=0.12, dly=0.0, cut=0.7)
        projekt["spuren"][3]["p"]["tune"] = round(projekt["spuren"][3]["p"]["tune"] + okt, 2)
    else:
        setz(3, "Trommel" if sa == "Ethno-Dub" else "Perc", nimm(kl["perc"], "perc/Rim"), "perc", pan=0.28, rev=0.25, dly=0.12, var=0.15,
             mal=1.4 if sa == "Ethno-Dub" else 1.1)
    if mit_bubble:                                                     # die Bubble geht mit dem Akkord (ihr Ton ist dessen Grundton)
        projekt["spuren"][3]["p"]["folgt"] = 3
    projekt["_dub_bubble"] = mit_bubble
    # Bass: die tragende, rundeste Stimme – Grundton zwischen G1 und Fis2 (49–92 Hz), die Höhen gedämpft, etwas Sättigung
    # (Obertöne für kleine Lautsprecher), kein Echo, kein Hall
    baesse = lage(kl["bass"], 31, 42) if kl["bass"] else []
    tief = -1 if grundton >= 7 else 0                                  # Synth-Bass: Grundton zwischen G1 und Fis2
    if baesse:
        k, okt = r.choice(baesse)
        echt = "E-Bass" in k or "Jazzbass" in k
        setz(4, "Bass", k, "ton", mal=1.3 if echt else 0.85, sc=0.0, cut=0.5 if echt else 0.75, decay=1.0, rel=0.12, drive=0.0 if echt else 0.22)
        projekt["spuren"][4]["p"]["tune"] = round(projekt["spuren"][4]["p"]["tune"] + okt, 2)
    elif sa == "Digital":                                              # der Bass der Tischorgel: Rechteck, gedämpft, kurz
        setz(4, "Bass", typ=1, wave=1, okt=tief, cut=0.3, res=0.12, envmod=0.22, fdecay=0.25, decay=0.55, rel=0.08, sub=0.45, vol=0.72, glide=0.0)
    else:                                                              # Sinus mit Sub, der gleiten kann (Psydub)
        setz(4, "Bass", typ=1, wave=2, okt=tief, cut=0.3, res=0.05, envmod=0.1, fdecay=0.4, decay=0.9, rel=0.2, sub=0.45, vol=0.8, glide=0.14)
    projekt["spuren"][4]["p"].update(dly=0.0, rev=0.0, pan=0.0, folgt=2)
    # Melodie
    wahl = [(n, lage(v, 55, 84), w) for n, v, w in kl["melodie"]]
    wahl = [(n, v, w) for n, v, w in wahl if v]
    if wahl:
        name, vorrat, _ = r.choices(wahl, [w for _, _, w in wahl])[0]
        k, okt = r.choice(vorrat)
        gezupft = name in ("Sitar", "Kalimba", "Handpan", "Zither")
        setz(5, name, k, "ton", mal=1.9 if not gezupft else 1.7, rev=0.3, dly=0.3, pan=r.uniform(-0.3, -0.1), sc=0.0)
        projekt["spuren"][5]["p"]["tune"] = round(projekt["spuren"][5]["p"]["tune"] + okt, 2)
    else:
        setz(5, "Melodica", nimm(["blas Melodica", "blas "], "perc/Handpan"), "ton", mal=1.9, rev=0.3, dly=0.3, sc=0.0)
    # Skank: ein Moll-Dreiklang als ein Klang (aus echten Aufnahmen gemischt), kurz, mit Echo
    skanks = [k for k in da(kl["skank"]) if klang.stimmung(k, grundton) is not None]
    if skanks and not (sa == "Digital" and r.random() < 0.5):
        setz(6, "Skank", r.choice(skanks), "ton", mal=2.0, decay=0.5, rev=0.2, dly=0.22, pan=0.22, cut=0.85, sc=0.0)
    else:                                                              # Digital: der Akkord der Tischorgel
        setz(6, "Skank", typ=1, wave=1, okt=1, chord=1, cut=0.45, res=0.15, envmod=0.35, fdecay=0.12, decay=0.16, rel=0.06, fat=0.4,
             vol=0.62, dly=0.22, rev=0.2, pan=0.22)
    projekt["spuren"][6]["p"]["folgt"] = 2
    # Spur 8: Effekte des Mischers – im Ethno-Dub oft ein Bordun (Didgeridoo, Tanpura) unter allem
    bordun = lage(kl.get("bordun", []), 34, 50, weit=6.0) if kl.get("bordun") else []
    if bordun and r.random() < 0.55:
        k, okt = r.choice(bordun)
        setz(7, "Bordun", k, "ton", mal=0.8, rev=0.45, dly=0.15, pan=r.uniform(-0.15, 0.15), cut=0.8)
        projekt["spuren"][7]["p"].update(folgt=2, tune=round(projekt["spuren"][7]["p"]["tune"] + okt, 2))
    else:
        setz(7, "Welt" if sa == "Ethno-Dub" else "Dub-FX", nimm(kl["fx"], "fx/Crash"), "fx", mal=0.9, rev=0.55, dly=0.6, pan=r.uniform(-0.3, 0.3))
    q7 = projekt["spuren"][7]                                         # Spur 8 bleibt Hintergrund: höchstens Pegel 0,6, Rauschendes deutlich leiser
    laut7 = float((klang.merkmal(q7.get("eigen") or "") or {}).get("laut", -12.0))
    pegel7 = float(q7["p"]["vol"])
    if klang.rauschig(q7.get("eigen") or ""):
        pegel7 = min(pegel7 * 0.45, 10 ** ((-24.5 - laut7) / 20.0))
    q7["p"]["vol"] = round(min(0.6, pegel7), 3)
    # Raum: Bandecho auf der punktierten Achtel (Delay-Zeit 3; manchmal Viertel = 4 oder punktierte Viertel = 5), langer, gedämpfter Hall; Phaser für Hat und Skank
    g = projekt["g"]
    g.update(dly_fb=round(r.uniform(0.56, 0.66), 2), dly_time=r.choice([3, 3, 3, 4, 5]), dly_mix=1.0, dly_art=1, rev_damp=round(r.uniform(0.5, 0.65), 2),
             rev_size=round(r.uniform(0.78, 0.9), 2), rev_mix=0.9)
    if sa in ("Steppers", "Ethno-Dub") or r.random() < 0.35:
        g.update(fx2_art=0, fx2_rate=round(r.uniform(0.06, 0.16), 2), fx2_tiefe=round(r.uniform(0.45, 0.7), 2), fx2_mix=0.8)
        projekt["spuren"][2]["p"]["fx2"] = round(r.uniform(0.2, 0.4), 2)
        projekt["spuren"][6]["p"]["fx2"] = round(r.uniform(0.15, 0.3), 2)


# ---------------------------------------------------------------------------------------------------------
# Timing: laid back
# ---------------------------------------------------------------------------------------------------------
def groove(p, r):
    """Mikro-Versatz (in % eines Sechzehntels, + = später): die Kick sitzt, alles andere lehnt sich zurück – die Rim auf der Drei
    am weitesten, der Skank einen Hauch, der Bass hinter der Kick, die Hat-„und“ schleppen. Fest je Stelle (ein Schlagzeuger spielt
    seinen Groove immer gleich), dazu wenig Streuung und atmende Anschlagstärke. Digital bleibt Maschine."""
    sa = p.get("spielart") or "Roots"
    tief = {"Roots": 1.0, "Steppers": 0.6, "Ethno-Dub": 0.85, "Digital": 0.15}[sa] * r.uniform(0.8, 1.25)
    tab = {1: {0: 16, 1: 6, 2: 9, 3: 7}, 2: {0: 2, 1: 5, 2: 10, 3: 7}, 3: {0: 5, 1: 6, 2: 10, 3: 7}, 4: {0: 6, 1: 4, 2: 7, 3: 4}, 6: {0: 12, 1: 8, 2: 12, 3: 7}}
    streu = {"Roots": 3, "Steppers": 2, "Ethno-Dub": 3, "Digital": 0}[sa]
    for mu in p["muster"][:13]:
        for t_, je in tab.items():
            if t_ == 4 and float(p["spuren"][4]["p"].get("typ", 0)) >= 0.5 and sa == "Digital":
                continue
            ln = (mu.get("tlen") or [0] * 8)[t_] or mu["len"]
            for i, s_ in enumerate(mu["spuren"][t_][:ln]):
                if not s_:
                    continue
                s_ = mu["spuren"][t_][i] = (list(s_) + [0] * 7)[:7]
                v = je.get(i % 4, 0) * tief + (r.uniform(-streu, streu) if streu else 0)
                s_[6] = int(round(max(-6, min(28, v))))
                if t_ in (2, 3) and streu:
                    s_[0] = max(28, min(127, s_[0] + r.randint(-5, 5)))
    p["g"]["leben"] = {"Roots": 0.7, "Steppers": 0.55, "Ethno-Dub": 0.75, "Digital": 0.3}[sa]


# ---------------------------------------------------------------------------------------------------------
# Das Mischpult
# ---------------------------------------------------------------------------------------------------------
def mischer(p, r):
    """Die Bewegungen des Mischpults, taktgenau in die Variationen geschrieben. Jede Variation ist ein Zustand des Pults; die
    Würfe (Echo einer Spur für einen Schlag ganz auf, dazu die Rückkopplung hoch) sitzen auf dem letzten Skank, dem letzten
    Melodieton oder der Rim der letzten Drei – nur in den Variationen, die die Liedform an das Ende einer Phrase stellt
    (Version, Vokal 3, Filter-Fahrt) und in den Löchern (Echo-Loch, Hall-Fahne, Outro). Riddim, Vokal und Drum & Bass bleiben
    trocken genug, dass der Wurf als Ereignis wirkt."""
    sp = p["spuren"]
    g = p["g"]
    fb0 = float(g.get("dly_fb", 0.55))
    rv0 = float(g.get("rev_mix", 0.9))
    bordun = sp[7]["name"] == "Bordun"

    def bahn(basis, werte):
        return {str(i): round(float(werte.get(i, basis)), 3) for i in range(L)}

    def auto(nr):
        return p["muster"][nr].setdefault("auto", {})

    def wurf(nr, t, von, bis, hoch=1.0):
        if any(p["muster"][nr]["spuren"][t][von:bis]):
            auto(nr)[f"p:{t}:dly"] = bahn(float(sp[t]["p"].get("dly", 0.2)), {i: hoch for i in range(von, bis)})
            return True
        return False

    def feder(nr, stelle, lang=4):
        if p["muster"][nr]["spuren"][1][stelle]:
            auto(nr)["p:1:rev"] = bahn(float(sp[1]["p"].get("rev", 0.2)), {i: 0.95 for i in range(stelle, min(L, stelle + lang))})

    def fahne(nr, von, bis, hoch=0.8):
        alt = auto(nr).get("g:dly_fb") or bahn(fb0, {})
        alt.update({str(i): hoch for i in range(von, bis)})
        auto(nr)["g:dly_fb"] = alt

    def letzter(nr, t, von=0, bis=L):
        ks = [k for k in range(von, bis) if p["muster"][nr]["spuren"][t][k]]
        return ks[-1] if ks else None

    def fx(nr, orte):
        mu = p["muster"][nr]
        mu["spuren"][7] = [None] * len(mu["spuren"][7])
        for k, v in orte.items():
            mu["spuren"][7][k] = list(schritt(vel=v, laenge=30 if bordun else 1))

    for nr, mu in enumerate(p["muster"][:13]):
        mu["auto"] = {}
    # Spur 8: Bordun liegt unter Riddim und Vokal (alle zwei Takte neu angeblasen), sonst Effekte nur an Phrasen-Enden und in Löchern
    if bordun:
        for nr in (0, 1, 2, 3, 5, 6, 8, 9, 11):
            fx(nr, {0: 84})
        for nr in (4, 7, 10, 12):
            fx(nr, {})
    else:
        for nr, orte in {0: {0: 88}, 1: {}, 2: {}, 3: {16: 86}, 4: {28: 90}, 5: {}, 6: {}, 7: {}, 8: {0: 100}, 9: {16: 90}, 10: {}, 11: {16: 78}, 12: {24: 88}}.items():
            fx(nr, orte)
    # Intro: der Skank im Echo, der Tiefpass geht auf
    auto(0)["g:filter"] = bahn(0.5, {i: 0.3 + 0.2 * i / (L - 1) for i in range(L)})
    auto(0)["p:6:dly"] = bahn(0.6, {})
    # Echo-Loch: Skank, Rim und der eine Melodieton fliegen, die Fahne steht über dem ersten Takt und fällt, wenn der Bass kommt
    for t_ in (5, 6, 1):
        wurf(3, t_, 0, 14, 1.0)
    fahne(3, 0, 15, 0.84)
    feder(3, 8, 6)
    # Version (Phrasenende): Rim der letzten Drei in die Feder, der letzte Skank ins Echo, die Rückkopplung steigt bis zur Eins
    k_ = letzter(4, 6)
    if k_ is not None:
        wurf(4, 6, k_, L)
        fahne(4, k_, L, 0.82)
    feder(4, 24, 8)
    wurf(4, 1, 24, 26, 0.7)
    # Version 2 (ohne Kick): der Skank des ersten Takts hallt im Echo durch den zweiten
    k_ = letzter(5, 6, 0, 16)
    if k_ is not None:
        wurf(5, 6, k_, k_ + 2)
        fahne(5, k_, 30, 0.78)
    feder(5, 24)
    # Vokal 3 (Phrasenende der Melodie): ihr letzter Ton fliegt
    k_ = letzter(7, 5)
    if k_ is not None:
        wurf(7, 5, k_, min(L, k_ + 4), 0.95)
        fahne(7, k_, L, 0.8)
    feder(7, 24)
    # Alle: der Effekt auf der Eins hallt weit
    wurf(8, 7, 0, 4, 0.9)
    # Hall-Fahne: Hall und Echo wachsen über zwei Takte, die Rim schlägt in die Feder
    auto(9)["g:rev_mix"] = bahn(rv0, {i: rv0 + 0.5 * i / (L - 1) for i in range(L)})
    auto(9)["g:dly_fb"] = bahn(fb0, {i: fb0 + (0.84 - fb0) * i / (L - 1) for i in range(L)})
    auto(9)["p:6:dly"] = bahn(0.7, {})
    feder(9, 8)
    # Outro: die Echos werden länger, der Tiefpass schließt sich
    auto(11)["g:dly_fb"] = bahn(fb0, {i: fb0 + (0.82 - fb0) * min(1.0, i / 16.0) for i in range(L)})
    auto(11)["g:filter"] = bahn(0.5, {i: 0.5 - 0.2 * (i / (L - 1)) ** 1.5 for i in range(L)})
    auto(11)["p:6:dly"] = bahn(0.2, {i: 0.9 for i in range(16, L)})
    # Filter-Fahrt: der Riddim hinter dem Tiefpass, der aufgeht; die Resonanz singt; der Rim-Einwurf am Ende fliegt
    auto(12)["g:filter"] = bahn(0.5, {i: 0.18 + 0.32 * (i / (L - 1)) ** 1.3 for i in range(L)})
    auto(12)["g:fres"] = bahn(float(g.get("fres", 0.25)), {i: 0.45 for i in range(L - 2)})
    wurf(12, 1, 29, L, 0.9)
    # Drum & Bass: nur ein Hauch Feder auf der Rim der zweiten Drei
    feder(10, 24, 2)
    # Riddim und Vokal: ein kleiner, fester Echo-Anteil auf dem Skank – kein Wurf (die Würfe gehören den Phrasenenden)


def fertig(p, saat):
    """Nach Melodie-Engine und Feinschliff: Timing und Mischpult (eigene Würfel)"""
    stil = p.get("stil", "Dub")
    mischer(p, _random.Random(f"{stil}/{saat}/dubwurf"))
    groove(p, _random.Random(f"{stil}/{saat}/groove"))
    for t_ in (4, 6):                                                 # Bass und Skank sind ausgeschrieben: nur die Tonart verschiebt sie
        p["spuren"][t_]["p"]["folgt"] = 2
    p["spuren"][0]["p"]["sc"] = 0.0
