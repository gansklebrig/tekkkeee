# -*- coding: utf-8 -*-
"""Die mitgewürfelten Effekte (ab 1.102): einzelne Spuren oder kleine Gruppen bekommen an passenden Stellen des Lieds Hall, Echo,
Stottern, Gate, Filterfahrten …

Warum. Dieselbe Variation kehrt in einem Lied oft wieder. Ein Produzent lässt sie nie zweimal gleich: Die Melodie verschwindet einmal
im Hall, die Hats stottern vor dem Break, die Fläche wird im Takt zerhackt. Genau das würfelt dieses Modul dazu.

Zwei Arten von Einsätzen:
  Wurf   ein halber bis zwei Takte am Ende einer Vier-Takt-Phrase – der klassische Platz für einen Effekt
  Fahrt  vier bis acht Takte lang in Groove, Breakdown, Intro und Outro (Gate auf der Fläche, Filterfahrt der Melodie, viel Hall)

Regeln: immer nur einer zugleich · nie auf der Kick, nie Hall oder Echo auf dem Bass · in den letzten beiden Takten eines Teils keiner
(die gehören dem Übergang) · im Aufbau keiner (der hat seine eigene Spannung) · nie zweimal hintereinander derselbe.

Jeder Einsatz trägt eine gewürfelte Zahl „los“ (0 … 1). Ob er spielt, entscheidet die Einstellung „Effekte“ (HAEUFIG): So lässt sich
die Häufigkeit mitten im Lied ändern, ohne neu zu würfeln, und „selten“ ist eine Auswahl aus „oft“.

Technik: engine.c, tm_fx – je Spur, taktgenau, mit weichen Kanten. Der Plan steht in p["effekte"], kommt aus einem eigenen Würfel und
ändert keine Note. Die Regie (regie.py) schickt jeden Einsatz einen Takt vorher."""
import random as _random

ARTEN = {"hall": 1, "echo": 2, "hochpass": 3, "dumpf": 4, "stottern": 5, "rueckwaerts": 6, "gate": 7, "grob": 8}
TEXT = {"hall": "starker Hall", "echo": "Echo", "hochpass": "Hochpass-Fahrt", "dumpf": "Filter zu und auf", "stottern": "Stottern",
        "rueckwaerts": "Rückwärts", "gate": "Gate", "grob": "Lo-Fi"}
HAEUFIG = {"aus": 0.0, "selten": 0.3, "normal": 0.6, "oft": 1.0}
# Ziele: Name → Spuren (0 Kick … 7 Effekte). Extra-Spuren und zweite Stimme gehen mit ihrer Leitspur.
ZIELE = {"Melodie": (5,), "Akkorde": (6,), "Musik": (5, 6), "Snare": (1,), "Hats": (2,), "Percussion": (3,), "Drums": (1, 2, 3), "Bass": (4,),
         "Alles ohne Kick": (1, 2, 3, 4, 5, 6, 7)}
# Wurf: Art → [(Ziel, Gewicht)] – was zusammenpasst
WURF = {"hall": [("Melodie", 4), ("Snare", 3), ("Akkorde", 2), ("Percussion", 1)],
        "echo": [("Melodie", 5), ("Snare", 2), ("Akkorde", 2), ("Percussion", 2)],
        "hochpass": [("Drums", 3), ("Bass", 2), ("Alles ohne Kick", 3), ("Musik", 1)],
        "dumpf": [("Musik", 3), ("Drums", 1), ("Alles ohne Kick", 2)],
        "stottern": [("Melodie", 4), ("Drums", 3), ("Musik", 2), ("Alles ohne Kick", 2), ("Hats", 1)],
        "rueckwaerts": [("Melodie", 3), ("Drums", 2), ("Percussion", 2)],
        "gate": [("Musik", 3), ("Akkorde", 3)],
        "grob": [("Drums", 3), ("Melodie", 1), ("Percussion", 2)]}
FAHRT = {"hall": [("Melodie", 3), ("Percussion", 2)], "echo": [("Melodie", 3), ("Percussion", 1)], "dumpf": [("Musik", 3), ("Melodie", 2), ("Drums", 1)],
         "hochpass": [("Drums", 2), ("Musik", 1)], "gate": [("Akkorde", 4), ("Musik", 2)], "grob": [("Drums", 2), ("Percussion", 1)]}
# Welche Effekte zu welchem Stil passen (Gewicht; fehlt = nie)
_PSY = dict(stottern=5, echo=3, hall=2, hochpass=3, gate=3, rueckwaerts=2, dumpf=2)
_TEKK = dict(stottern=5, hochpass=4, echo=2, hall=2, dumpf=2, gate=1, grob=1)
_RUHIG = dict(hall=5, echo=5, dumpf=3, hochpass=1, rueckwaerts=1)
_BEAT = dict(stottern=3, dumpf=4, grob=3, echo=3, hall=2, rueckwaerts=2, hochpass=2)
STIL = {"Psytrance": _PSY, "Dark Psy": dict(_PSY, rueckwaerts=3, dumpf=3), "Psycore": dict(_PSY, hall=3), "Hi-Tech": dict(_PSY, stottern=7, grob=2), "Psy-Bounce": _PSY,
        "Tekk": _TEKK, "Hardtekk": dict(_TEKK, grob=2), "Techno": dict(_TEKK, stottern=2, dumpf=4, echo=4, gate=2), "Acid": dict(_TEKK, echo=4, stottern=3),
        "Ambient-Techno": _RUHIG, "Downtempo": dict(_RUHIG, grob=1), "Dub": dict(_RUHIG, echo=8, hochpass=3), "Dub-Techno": dict(_RUHIG, echo=6),
        "Synthwave": dict(hall=4, echo=3, gate=5, dumpf=3, hochpass=2), "Darkwave": dict(hall=5, echo=3, gate=3, dumpf=3, hochpass=1),
        "Hip-Hop": _BEAT, "Dubstep": dict(_BEAT, stottern=5, gate=2), "Glitch-Hop": dict(_BEAT, stottern=7, rueckwaerts=4, grob=4)}
DAUER = {"hall": (8, 16), "echo": (8, 16), "hochpass": (16, 32), "dumpf": (16, 32), "stottern": (4, 8), "rueckwaerts": (8, 16), "gate": (16, 32), "grob": (16, 32)}


def _ziehen(r, gew):
    ks = list(gew)
    return r.choices(ks, [gew[k] for k in ks])[0]


def setzen(p, stil=None, saat=None):
    """Den Effekt-Plan würfeln → p["effekte"] = je Liedteil [[Takt, Schritt, Dauer, Art, Maske, Stärke, Rate, los], …]"""
    stil, saat = stil or p.get("stil") or "Tekk", p.get("saat", 0) if saat is None else saat
    r = _random.Random(f"{stil}/{saat}/effekte")
    gew = STIL.get(stil, _TEKK)
    # Jedes Lied hat zwei, drei Lieblingseffekte – so klingt es nach einer Handschrift und nicht nach einer Vorführung
    vorrat, lieblinge = dict(gew), {}
    for _ in range(3):
        a = _ziehen(r, vorrat)
        lieblinge[a] = vorrat.pop(a)
    ruhig = stil in ("Ambient-Techno", "Downtempo", "Dub", "Dub-Techno")
    schnell = float((p.get("g") or {}).get("bpm", 120)) >= 150
    raus, zuletzt = [], None
    for t in p.get("teile") or []:
        rolle, T, plan = t.get("rolle"), int(t.get("takte") or 0), []
        ohne = bool(t.get("ohne_melodie"))
        if rolle != "aufbau" and T >= 8:
            belegt = -1
            if rolle in ("groove", "breakdown", "intro", "outro") and r.random() < 0.6:       # eine Fahrt
                kand = {a: g for a, g in (lieblinge if any(x in FAHRT for x in lieblinge) else gew).items() if a in FAHRT and a != zuletzt}
                if kand:
                    a = _ziehen(r, kand)
                    ab = r.choice([0, 4]) if T >= 12 else 0
                    n = min(r.choice([4, 4, 8]), T - 2 - ab)
                    ziele = [(z, g) for z, g in FAHRT[a] if not (ohne and 5 in ZIELE[z])]
                    if n >= 4 and ziele:
                        z = r.choices([x for x, _ in ziele], [g for _, g in ziele])[0]
                        plan.append(_einsatz(r, ab, 0, 16 * n, a, z, 0.55, ruhig))
                        belegt, zuletzt = ab + n - 1, a
            for b in range(3, T - 2, 4):                          # das Ende jeder Vier-Takt-Phrase
                if b - 1 <= belegt or r.random() > 0.62:
                    continue
                kand = {a: g for a, g in (lieblinge if r.random() < 0.8 else gew).items() if a != zuletzt} or gew
                a = _ziehen(r, kand)
                ziele = [(z, g) for z, g in WURF[a] if not (ohne and z in ("Melodie", "Musik"))]
                if not ziele:
                    continue
                z = r.choices([x for x, _ in ziele], [g for _, g in ziele])[0]
                d = r.choice(DAUER[a])
                if schnell and d < 16:                        # bei hohem Tempo wäre ein halber Takt nach 0,3 s vorbei
                    d *= 2
                plan.append(_einsatz(r, b if d <= 16 else b - 1, 16 - d if d <= 16 else 0, d, a, z, 0.85, ruhig))
                belegt, zuletzt = b, a
        raus.append(plan)
    p["effekte"] = raus
    return raus


def _einsatz(r, takt, ab, dauer, art, ziel, st, ruhig):
    rate = r.choice([1, 2, 2]) if art == "stottern" else r.choice([2, 4]) if art == "rueckwaerts" else r.choice([2, 4] if ruhig else [1, 2, 2]) if art == "gate" else 1
    if art == "gate" and dauer <= 32:
        st = 0.9
    return [int(takt), int(ab), int(dauer), art, sum(1 << t for t in ZIELE[ziel]), round(st * r.uniform(0.85, 1.0), 2), rate, round(r.random(), 3)]


def befehle(p, teil_nr, takt, stufe):
    """Was im Takt „takt“ des Teils beginnt → [Befehl für den Kern]"""
    x = p.get("effekte")
    h = HAEUFIG.get(stufe, HAEUFIG["normal"])
    if not isinstance(x, list) or teil_nr is None or not 0 <= teil_nr < len(x):
        return []
    return [{"c": "fx", "maske": e[4], "art": ARTEN[e[3]], "ab": e[1], "dauer": e[2], "st": e[5], "rate": e[6], "name": e[3]}
            for e in x[teil_nr] if e[0] == takt and e[7] < h]


def sauber(x):
    """Geladene Angaben prüfen → Liste oder None"""
    if not isinstance(x, list):
        return None
    zahl = (int, float)
    return [[e for e in (t if isinstance(t, list) else [])[:32] if isinstance(e, list) and len(e) == 8 and e[3] in ARTEN
             and all(isinstance(v, zahl) and not isinstance(v, bool) and abs(v) < 1e6 for i, v in enumerate(e) if i != 3)] for t in x[:64]]


def _ziel_name(maske):
    return next((n for n, sp in ZIELE.items() if sum(1 << t for t in sp) == maske), "Spuren")


def zeilen(p, stufe):
    """Für die Wurfkarte: [(Teil, „Stottern (Melodie) · Echo (Snare)“), …] – nur was bei dieser Häufigkeit spielt"""
    h, raus = HAEUFIG.get(stufe, 0.6), []
    for t, plan in zip(p.get("teile") or [], p.get("effekte") or []):
        w = [f"{TEXT[e[3]]} ({_ziel_name(e[4])})" for e in plan if e[7] < h]
        if w:
            raus.append((str(t.get("name", "Teil")), " · ".join(w)))
    return raus
