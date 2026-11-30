# -*- coding: utf-8 -*-
"""Pads der Live-Seite: acht Knöpfe, die einzelne Klänge abfeuern – Stimmen, Rufe, Effekte. Auf die nächste Achtel gesetzt.

Bänke: je acht Plätze; ein Platz nennt Anfänge von Klang-Namen (aus dem Fach „frei“). Gespielt wird der erste vorhandene;
tonale Klänge (Vocal-Chops, gesungene Vokale, Chor) werden in die Tonart des Tracks gestimmt, Rufe und Effekte nicht.
Geteilt von der Zynthian-Oberfläche und der Handy-App."""
import klang

# (Beschriftung, Farbe als Name aus bild.SPUR_FARBEN-Reihenfolge 0–7, Klang-Anfänge, gestimmt?)
BAENKE = {
    "Stimmen": [
        ("Hey!", 0, ("stimme Ausruf Hey",), False),
        ("Ah-Chop", 1, ("stimme Chop Ah 2",), True),
        ("Da-Chop", 2, ("stimme Chop Da 2",), True),
        ("Ya-Chop", 3, ("stimme Chop Ya 3",), True),
        ("Here We Go", 4, ("stimme Ruf Here We Go",), False),
        ("Lets Go", 5, ("stimme Ruf Lets Go",), False),
        ("Chor Ah", 6, ("stimme Vokal A", "atmo Chor"), True),
        ("Drop The Bass", 7, ("stimme Ruf Drop The Bass",), False),
    ],
    "Rufe": [
        ("Are You Ready", 0, ("stimme Ruf Are You Ready",), False),
        ("Yeah", 1, ("stimme Ruf Yeah",), False),
        ("Move It", 2, ("stimme Ruf Move It",), False),
        ("Turn It Up", 3, ("stimme Ruf Turn It Up",), False),
        ("1 2 3 4", 4, ("stimme Ruf One Two Three Four",), False),
        ("Hell Yeah", 5, ("stimme Ruf Hell Yeah",), False),
        ("Light It Up", 6, ("stimme Ruf Light It Up",), False),
        ("Growl", 7, ("stimme Growl A",), False),
    ],
    "Effekte": [
        ("Scratch", 0, ("fx Scratch 1", "fx Vinyl Scratch"), False),
        ("Einschlag", 1, ("fx Impact1", "fx Einschlag", "fx Cineboom"), False),
        ("Sirene", 2, ("fx Dub Sirene", "fx Handsirene"), False),
        ("Rückwärts", 3, ("fx Rückwärts", "fx Swoosh"), False),
        ("Backspin", 4, ("fx Vinyl Backspin", "fx Vinyl Rewind"), False),
        ("Federhall", 5, ("fx Federhall 1",), False),
        ("Gong", 6, ("fx Gong",), False),
        ("Crash", 7, ("fx Linn Crash", "fx 505 Crash"), False),
    ],
}
BANK_NAMEN = list(BAENKE)


def _finden(anfaenge):
    alle = klang.frei_liste()
    for a in anfaenge:
        for n in alle:
            if n == a or n.startswith(a + " ") or n.startswith(a):
                return "frei/" + n
    return None


def belegung(bank, grundton=0):
    """→ Liste von acht Einträgen: {"name", "farbe", "kennung", "slot", "rate", "gain"} (kennung None, wenn der Klang fehlt)"""
    raus = []
    for name, farbe, anfaenge, gestimmt in BAENKE.get(bank) or BAENKE["Stimmen"]:
        k = _finden(anfaenge)
        e = {"name": name, "farbe": farbe, "kennung": k, "slot": -1, "rate": 1.0, "gain": 0.8}
        if k:
            e["slot"] = klang.platz(k)[0]
            if gestimmt:
                st = klang.stimmung(k, int(grundton) % 12)
                if st is not None:
                    e["rate"] = round(2.0 ** (st / 12.0), 5)
            e["gain"] = round(min(1.2, klang.pegel(k, "ton") * 0.9), 3)
        raus.append(e)
    return raus
