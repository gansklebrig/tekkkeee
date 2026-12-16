# -*- coding: utf-8 -*-
"""Überraschungen (ab 1.59): seltene, gut gebaute Ereignisse, die einen Wurf unverwechselbar machen.

„Es soll Würfe geben, die überraschen – sodass meine Ohren überrascht werden und meine Lippen lächeln.“ Dafür bekommt etwa
jeder fünfte bis achte Wurf **ein** Ereignis, und es steht mit Namen in der Wurfkarte, damit man weiß, worauf man wartet.

Regeln, an die sich jede Überraschung hält:

* **taktgenau** – sie sitzt auf einer Taktgrenze der Lied-Kette, nie mittendrin; die Kette bleibt eine gültige Kette.
* **nie lauter als der Drop** – sie nimmt weg (Stille, Kick aus, nur die Melodie) oder verschiebt (Halbtempo, Taktart,
  Mediante, rückwärts); sie legt nie eine Spur mehr auf den Drop. Der Liedteil-Test (`tests/liedteil_test.py`) bleibt grün.
* **sie sprengt den Stil nicht** – jede Überraschung hat eine Liste der Stile, in denen sie vorkommt.
* **eine je Wurf** – zwei Überraschungen wären ein Programm, keine Überraschung.
* **regelbar** – Einstellung „Überraschungen: aus · selten · öfter“ (Standard „selten“, MENGE unten).

Technisch benutzt sie die drei freien Variations-Plätze 13, 14 und 15 (der Arrangeur schreibt 0 … 12). Sie werden mit einem
Namen versehen, damit man sie am Gerät sieht und von Hand antippen kann."""
import copy
import random

MENGE = "selten"                         # Einstellung: "aus" · "selten" · "oefter"
CHANCE = {"aus": 0.0, "selten": 0.16, "oefter": 0.38}     # „selten“ = etwa jeder sechste bis siebte Wurf
# Nur der Variations-Platz 13 (Pad D2). D3 und D4 bleiben frei für eigene Kopien – eine Überraschung besetzt genau einen Platz,
# und er bekommt einen Namen („Stille“, „Halbtempo“, „Mediante“ …), damit man sie am Gerät sieht und antippen kann.
PLAETZE = (13,)

PSY = ("Psytrance", "Dark Psy", "Psycore", "Hi-Tech", "Psy-Bounce")
TREIBEND = PSY + ("Tekk", "Hardtekk", "Techno", "Acid", "Dubstep", "Glitch-Hop")
# Dub bekommt keine Überraschungen: dort sind die Variationen Mischpult-Zustände und die Lied-Kette ist eine genaue Folge
# („auf den Riddim folgt die Version mit dem Wurf“) – eine eingeschobene Variation nähme dem Stil seine Handschrift.
RUHIG = ("Ambient-Techno", "Downtempo", "Dub-Techno", "Synthwave", "Darkwave")
ALLE = TREIBEND + RUHIG + ("Hip-Hop",)


# ---------------------------------------------------------------------------------------------------------
# Werkzeug: an der Lied-Kette arbeiten, ohne sie kaputt zu machen
# ---------------------------------------------------------------------------------------------------------
def _frei(p):
    """Die freien Variations-Plätze, die wirklich leer sind."""
    raus = []
    for nr in PLAETZE:
        if nr < len(p.get("muster") or []) and not any(any(sp) for sp in p["muster"][nr]["spuren"]):
            raus.append(nr)
    return raus


def _rollen(p):
    """Zu jedem Ketten-Eintrag die Rolle seines Liedteils."""
    teile = p.get("teile") or []
    kt = p.get("kette_teil") or []
    return [(teile[i].get("rolle") if 0 <= i < len(teile) else "groove") for i in kt]


def _stelle(p, rolle, welcher=0, vor=False):
    """Index in der Kette: der „welcher“-te Eintrag mit dieser Rolle (vor=True: der Eintrag davor). → None, wenn es ihn nicht gibt."""
    roll = _rollen(p)
    treffer, letzte = [], None
    for i, r_ in enumerate(roll):
        if r_ == rolle and r_ != letzte:
            treffer.append(i)
        letzte = r_
    if len(treffer) <= welcher:
        return None
    i = treffer[welcher]
    return max(0, i) if not vor else max(0, i)


def _einfuegen(p, pos, m, n=1):
    """Variation m an Stelle pos der Kette einfügen (n Durchläufe) – der Liedteil davor wird um ihre Takte länger.
    Nie zweimal dieselbe Variation hintereinander. → True, wenn es geklappt hat."""
    k, kn, kt = list(p.get("kette") or []), list(p.get("kette_n") or []), list(p.get("kette_teil") or [])
    # Die Lied-Kette hat je Form acht bis sechzehn Abschnitte – eine Überraschung darf sie nicht länger machen
    # (tests/kern_test.py prüft das für jede Form und jeden Stil).
    if not k or len(k) >= 16 or not (0 <= pos <= len(k)):
        return False
    if (pos > 0 and k[pos - 1] == m) or (pos < len(k) and k[pos] == m):
        return False
    ti = kt[max(0, pos - 1)] if kt else 0
    k.insert(pos, m)
    kn.insert(pos, max(1, int(n)))
    kt.insert(pos, ti)
    takte = max(1, int(round(p["muster"][m]["len"] / 16.0))) * max(1, int(n))
    p["kette"], p["kette_n"], p["kette_teil"] = k, kn, kt
    p["kette_teil_zu"] = list(k)
    if p.get("teile") and 0 <= ti < len(p["teile"]):
        p["teile"][ti]["takte"] = int(p["teile"][ti].get("takte") or 0) + takte
    return True


def _kopie(p, von, nach, laenge=None):
    """Variation „von“ nach „nach“ kopieren (Noten, Länge, Dichte, Bewegungen) – „laenge“ schneidet sie zu."""
    q = copy.deepcopy(p["muster"][von])
    ln = int(laenge or q["len"])
    q["len"] = max(1, min(64, ln))
    q["tlen"] = [min(int(x), q["len"]) if x else 0 for x in (q.get("tlen") or [0] * 8)]
    for t in range(len(q["spuren"])):
        for i in range(q["len"], len(q["spuren"][t])):
            q["spuren"][t][i] = None
    q["auto"] = {}
    p["muster"][nach] = q
    _titel(p, nach, p.get("titel", [])[von] if von < len(p.get("titel") or []) else "Teil")
    return q


def _titel(p, nr, name):
    t = list(p.get("titel") or [])
    while len(t) <= nr:
        t.append("")
    t[nr] = name
    p["titel"] = t


def _leeren(q, spuren):
    for t in spuren:
        q["spuren"][t] = [None] * len(q["spuren"][t])
        if q.get("tlen"):
            q["tlen"][t] = 0


def _transponieren(q, spuren, halbtoene):
    for t in spuren:
        for s in q["spuren"][t]:
            if s:
                s[1] = max(-48, min(48, int(s[1]) + int(halbtoene)))


def _leiser(q, spuren, mal):
    for t in spuren:
        for s in q["spuren"][t]:
            if s:
                s[0] = max(1, min(127, int(round(int(s[0]) * mal))))


# ---------------------------------------------------------------------------------------------------------
# Die Überraschungen
# ---------------------------------------------------------------------------------------------------------
def _stille_vor_dem_drop(p, stil, r):
    """Ein Takt Loch vor dem Drop: Trommeln, Bass und Melodie brechen weg, nur die Fläche bleibt stehen – und in sie hinein
    fällt der Drop. Ganz still darf der Takt nicht sein: „Nie still, solange Musik läuft“ (tests/stille_test.py – kein Fenster
    von 300 ms unter −45 dBFS) ist eine Auftritts-Regel, und ein ganzer Takt bei 170 BPM dauert 1,4 Sekunden."""
    frei = _frei(p)
    pos = _stelle(p, "drop", 0)
    if not frei or pos is None or pos == 0:
        return None
    k = p.get("kette") or []
    von = k[pos - 1]
    if von in PLAETZE:
        return None
    nr = frei[0]
    q = _kopie(p, von, nr, laenge=16)
    _leeren(q, (0, 1, 2, 3, 4, 5, 7))
    if not any(q["spuren"][6][:16]):                       # keine Fläche in diesem Teil: die des vollen Teils leihen
        voll = p["muster"][2]["spuren"][6]
        for i in range(16):
            q["spuren"][6][i] = list(voll[i]) if voll[i] else None
    _leiser(q, (6,), 0.8)
    if not any(q["spuren"][6][:16]):
        return None
    _titel(p, nr, "Loch")
    if not _einfuegen(p, pos, nr, 1):
        return None
    return "ein Takt Loch vor dem Drop – nur die Fläche bleibt stehen"


def _kick_setzt_aus(p, stil, r):
    """Die Kick setzt zwei Takte aus, während alles andere weiterläuft."""
    frei = _frei(p)
    pos = _stelle(p, "drop", 1) or _stelle(p, "drop", 0)
    if not frei or pos is None:
        return None
    k = p.get("kette") or []
    von = k[max(0, pos)] if k else 2
    if von in PLAETZE:
        return None
    nr = frei[0]
    q = _kopie(p, von, nr)
    _leeren(q, (0,))
    _titel(p, nr, "ohne Kick")
    if not _einfuegen(p, pos + 1, nr, 1):
        return None
    return "die Kick setzt zwei Takte aus"


def _halbtempo(p, stil, r):
    """Ein Halbtempo-Teil: die Trommeln spielen halb so schnell, die Melodie bleibt."""
    frei = _frei(p)
    pos = _stelle(p, "drop", 0)
    if not frei or pos is None:
        return None
    k = p.get("kette") or []
    von = k[max(0, pos)] if k else 2
    if von in PLAETZE:
        return None
    nr = frei[0]
    q = _kopie(p, von, nr)
    for t in (0, 1, 2, 3):                                 # jeder zweite Schlag bleibt, er klingt dafür doppelt so lang
        spur = q["spuren"][t]
        ein = [i for i in range(q["len"]) if spur[i]]
        for i in ein:
            if (i // 4) % 2:
                spur[i] = None
            else:
                spur[i][2] = min(16, max(1, int(spur[i][2]) * 2))
    _titel(p, nr, "Halbtempo")
    if not _einfuegen(p, pos + 1, nr, 1):
        return None
    return "ein Teil in Halbtempo"


def _taktart(p, stil, r):
    """Ein Taktart-Wechsel: vier Durchläufe in Dreivierteln, dann geht es wieder gerade weiter."""
    frei = _frei(p)
    roll = _rollen(p)
    pos = next((i for i, x in enumerate(roll) if x == "groove"), None)
    if not frei or pos is None:
        return None
    k = p.get("kette") or []
    von = k[pos]
    if von in PLAETZE:
        return None
    nr = frei[0]
    _kopie(p, von, nr, laenge=12)
    _titel(p, nr, "Dreiviertel")
    if not _einfuegen(p, pos + 1, nr, 4):
        return None
    return "vier Takte in einer anderen Taktart"


def _mediante(p, stil, r):
    """Ein überraschender Akkord-Wechsel im zweiten Drop: alles rückt um eine kleine Terz (Mediante) – zwei Takte lang."""
    frei = _frei(p)
    pos = _stelle(p, "drop", 1)
    if not frei or pos is None:
        return None
    k = p.get("kette") or []
    von = k[pos]
    if von in PLAETZE:
        return None
    nr = frei[0]
    q = _kopie(p, von, nr)
    d = r.choice([3, -4, 4, -3])
    _transponieren(q, (4, 5, 6), d)
    _titel(p, nr, "Mediante")
    if not _einfuegen(p, pos + 1, nr, 1):
        return None
    return "ein überraschender Akkord-Wechsel im zweiten Drop"


def _melodie_allein(p, stil, r):
    """Die Melodie kommt einmal eine Oktave höher und ganz allein."""
    frei = _frei(p)
    pos = _stelle(p, "drop", 0)
    if not frei or pos is None:
        return None
    k = p.get("kette") or []
    von = next((k[i] for i in range(pos, len(k)) if k[i] not in PLAETZE and any(p["muster"][k[i]]["spuren"][5])), None)
    if von is None:
        return None
    nr = frei[0]
    q = _kopie(p, von, nr)
    _leeren(q, (0, 1, 2, 3, 4, 6, 7))
    _transponieren(q, (5,), 12)
    _titel(p, nr, "allein")
    if not _einfuegen(p, pos + 1, nr, 1):
        return None
    return "die Melodie kommt einmal eine Oktave höher und ganz allein"


def _rueckwaerts(p, stil, r):
    """Ein Rückwärts-Teil: zwei Takte laufen von hinten nach vorn."""
    frei = _frei(p)
    roll = _rollen(p)
    pos = next((i for i, x in enumerate(roll) if x in ("breakdown", "groove")), None)
    if not frei or pos is None:
        return None
    k = p.get("kette") or []
    von = k[pos]
    if von in PLAETZE:
        return None
    nr = frei[0]
    q = _kopie(p, von, nr)
    ln = q["len"]
    for t in range(len(q["spuren"])):
        alt = [q["spuren"][t][i] for i in range(ln)]
        neu = [None] * ln
        for i, s in enumerate(alt):
            if s:
                neu[max(0, ln - 1 - i - (max(1, int(s[2])) - 1))] = list(s)
        for i in range(ln):
            q["spuren"][t][i] = neu[i]
    _titel(p, nr, "rückwärts")
    if not _einfuegen(p, pos + 1, nr, 1):
        return None
    return "zwei Takte laufen rückwärts"


def _stotter(p, stil, r):
    """Ein Stotter-Fill: der letzte Takt vor dem Drop stottert auf der Stelle."""
    frei = _frei(p)
    pos = _stelle(p, "drop", 0)
    if not frei or pos is None or pos == 0:
        return None
    k = p.get("kette") or []
    von = k[pos - 1]
    if von in PLAETZE:
        return None
    nr = frei[0]
    q = _kopie(p, von, nr, laenge=16)
    for t in (0, 1, 3):                                    # Kick, Snare und Percussion stottern – nie die Hats (Hat-Wirbel gehören dem Trap)
        spur = q["spuren"][t]
        for i in range(8, 16):
            if spur[i]:
                spur[i][5] = 0
                spur[i][4] = min(4, max(2, 2 + (i % 3)))   # Wirbel: zwei bis vier Schläge statt einem
    _leiser(q, (0, 1, 2, 3), 0.9)
    _titel(p, nr, "Stotter")
    if not _einfuegen(p, pos, nr, 1):
        return None
    return "ein Stotter-Fill vor dem Drop"


def _nur_percussion(p, stil, r):
    """Zwei Takte nur Percussion – alles Tonale tritt weg."""
    frei = _frei(p)
    roll = _rollen(p)
    pos = next((i for i, x in enumerate(roll) if x == "breakdown"), None)
    if pos is None:
        pos = next((i for i, x in enumerate(roll) if x == "groove"), None)
    if not frei or pos is None:
        return None
    k = p.get("kette") or []
    von = k[pos]
    if von in PLAETZE:
        return None
    nr = frei[0]
    q = _kopie(p, von, nr)
    _leeren(q, (4, 5, 6, 7))
    _titel(p, nr, "nur Perc")
    if not _einfuegen(p, pos + 1, nr, 1):
        return None
    return "zwei Takte nur Percussion"


# (Name, was man hört, in welchen Stilen, Gewicht, Funktion)
KATALOG = [
    ("Loch vor dem Drop", "ein Takt bricht alles weg bis auf die Fläche, dann fällt der Drop hinein", TREIBEND, 16, _stille_vor_dem_drop),
    ("Kick aus", "die Kick setzt zwei Takte aus, alles andere läuft weiter", TREIBEND, 12, _kick_setzt_aus),
    ("Halbtempo", "ein Teil in Halbtempo", ALLE, 12, _halbtempo),
    ("Taktart", "vier Durchläufe in einer anderen Taktart", ALLE, 9, _taktart),
    ("Mediante", "ein überraschender Akkord-Wechsel im zweiten Drop", ALLE, 11, _mediante),
    ("Melodie allein", "die Melodie kommt eine Oktave höher und ganz allein", ALLE, 14, _melodie_allein),
    ("Rückwärts", "zwei Takte laufen rückwärts", ALLE, 10, _rueckwaerts),
    ("Stotter-Fill", "der Takt vor dem Drop stottert auf der Stelle", TREIBEND + ("Hip-Hop", "Glitch-Hop"), 10, _stotter),
    ("Nur Percussion", "zwei Takte nur Percussion", ALLE, 10, _nur_percussion),
]
NAMEN = [n for n, _, _, _, _ in KATALOG]
TEXTE = {n: t for n, t, _, _, _ in KATALOG}


def vorrat(stil):
    return [(n, w) for n, _, stile, w, _ in KATALOG if stil in stile]


def anwenden(p, stil, saat, menge=None):
    """Höchstens eine Überraschung in diesen Wurf legen. → ihr Name oder "" (nichts). Schreibt p["ueberraschung"] und
    p["ueberraschung_text"]. Der Würfel ruft das als einen der letzten Schritte – nach Melodie, Arrangeur und Liedform,
    aber vor dem Feinschliff, damit Pegel und Raum auch für die neuen Variationen stimmen."""
    p["ueberraschung"] = ""
    p["ueberraschung_text"] = ""
    chance = CHANCE.get(str(menge if menge is not None else MENGE), CHANCE["selten"])
    if chance <= 0:
        return ""
    r = random.Random(f"{stil}/{saat}/ueberraschung")
    if r.random() >= chance:
        return ""
    v = vorrat(stil)
    if not v:
        return ""
    namen = [n for n, _ in v]
    gew = [w for _, w in v]
    for _ in range(len(namen)):                            # klappt eine nicht (die Liedform gibt sie nicht her), kommt die nächste
        name = r.choices(namen, gew)[0]
        i = namen.index(name)
        tun = next(f for n, _, _, _, f in KATALOG if n == name)
        try:
            text = tun(p, stil, r)
        except Exception:                                  # eine Überraschung darf nie einen Wurf verhindern
            text = None
        if text:
            p["ueberraschung"] = name
            p["ueberraschung_text"] = text
            return name
        namen.pop(i)
        gew.pop(i)
    return ""
