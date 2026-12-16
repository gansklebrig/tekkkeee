# -*- coding: utf-8 -*-
"""Lange Bögen (ab 1.44): die Melodie als 8- oder 16-taktiger Bogen statt als 4-Takt-Schleife – die zweite Spielmethode.

Die Melodie-Engine (melodie.py) setzt wie bisher je Variation eine Phrase über vier Takte (Spielmethode „Kurz“). Hier entsteht
daraus – als letzter Schritt des Würfels, ohne am Track sonst etwas zu ändern – je Variation eine lange Linie, die der Kern über
das Muster legt (engine.c, tm_set_lang). Dieselbe Saat ergibt in beiden Methoden denselben Track: Stil, Tempo, Tonart, Klänge,
Trommeln, Bass, Harmonie und Liedform sind gleich, nur die Gestaltung der Melodie unterscheidet sich. Beide Fassungen stehen im
Projekt; umgeschaltet wird am laufenden Track (der Kern wechselt am Phrasenende).

Was ein Bogen ist:
  Periode      Vordersatz und Nachsatz: die Frage endet offen (Quinte oder Sekunde über dem Akkord), die Antwort schließt auf dem
               Grundton. In den ruhigen Teilen (Intro, Breakdown, Groove) bleibt die Frage offen – die Antwort bringt der Drop.
  Entwicklung  Hook → Hook variiert → Steigerung (Sequenz eine Akkord-Sprosse höher, Durchgänge) → Entspannung (nur die
               Gerüsttöne, lang). Die erste Phrase ist fast immer der Hook, wie „Kurz“ ihn spielt – er bleibt der Hook.
  Höhepunkt    Ein einziger höchster Ton je Bogen, bei etwa zwei Dritteln (je Form etwas früher oder später).
  Atem         Zwischen den Halbsätzen bleibt Luft (je Stil eine Viertel bis drei Viertel eines Takts).
  Verlauf      Die Lautstärke der Anschläge folgt dem Bogen (ruhig → drängend → gelöst); Filter und Hall der Melodie führt die
               Regie mit (regie.py, bogen_kurve).
Je Stil die Länge (ruhige Stile 16 Takte, Tekk/Techno/Acid 8, die Psy-Familie 8 oder 16, Hip-Hop/Dubstep/Glitch-Hop 8 als Ruf
und Antwort) und mehrere Formen – gewürfelt je Saat, in der Wurfkarte benannt. Ein Bogen wird nie mitten abgeschnitten: seine
Länge richtet sich nach dem kürzesten Liedteil, in dem die Variation in der Lied-Kette steht (16 → 8 Takte; wo nur vier Takte
Platz sind, bleibt die kurze Phrase).

„Der beste von fünf“ gilt für den ganzen Bogen: fünf Ausformungen der gewürfelten Form (Sprossen, Lage des Höhepunkts,
Verdichtung), bewertet mit ohrwurm.bogen_werte (Handwerk je Phrase, Wiederkehr des Hooks, Höhepunkt, Periode, Atem, Verlauf).

Alles hier ist reine Rechnung (kein Gerät, kein Ton) und läuft unverändert in der Handy-Fassung.
"""
import random as _random

import melodie as _mel
import modell as M
try:
    import ohrwurm
except ImportError:                      # pragma: no cover
    ohrwurm = None

KANDIDATEN = 5
OHNE_BOGEN = (9, 11, 12)                 # die Aufbauten und das Outro: ein Durchlauf, eigene Dramaturgie
KLASSE = {2: "drop", 6: "drop", 7: "drop", 8: "drop", 1: "groove", 4: "groove", 5: "groove", 0: "frage", 3: "frage", 10: "frage"}

# ---------------------------------------------------------------------------------------------------------
# Die Formen. Je Phrase (vier Takte) eine Liste von Schritten, die aus der Phrase P der Variation die Phrase des Bogens machen:
#   ("offen",) letzter Ton auf Quinte/Sekunde · ("zu",) letzter Ton auf den Grundton · ("rung", k, ab, bis) Töne zwischen den
#   Schritten ab/bis um k Akkord-Sprossen höher („R“ = gewürfelt 1 oder 2) · ("dicht",) Durchgangstöne · ("duenn",) nur die
#   Gerüsttöne, lang · ("kopf", takte) nur der Anfang · ("takte", (…)) nur diese Takte · ("okt", d) oktaviert ·
#   ("ruf", …) Ruf und Antwort (siehe _ruf)
# Dazu je Phrase die Stärke der Anschläge und für den Bogen der Takt des Höhepunkts (ab 0; „G“ = gewürfelt in der Nähe).
# ---------------------------------------------------------------------------------------------------------
FORMEN = {
    # ---- 16 Takte ----
    "Welle": {4: dict(gipfel=10, phrasen=[([], 0.9), ([("rung", "R", 32, 64), ("offen",)], 1.0), ([("rung", 1, 0, 64)], 1.08),
                                           ([("duenn",), ("zu",)], 0.85)]),
              2: dict(gipfel=5, phrasen=[([], 0.95), ([("rung", 1, 0, 32), ("duenn2",), ("zu",)], 1.05)])},
    "Aufstieg": {4: dict(gipfel=13, phrasen=[([("duenn",), ("offen",)], 0.82), ([], 0.92), ([("rung", 1, 0, 64), ("offen",)], 1.0),
                                              ([("rung", "R", 0, 32), ("zu",)], 1.08)]),
                 2: dict(gipfel=6, phrasen=[([("offen",)], 0.9), ([("rung", 1, 0, 48), ("zu",)], 1.08)])},
    "Gipfel und Abstieg": {4: dict(gipfel=9, phrasen=[([], 0.95), ([("dicht",), ("offen",)], 1.02), ([("rung", "R", 0, 32), ("rung", 1, 32, 48)], 1.1),
                                                       ([("duenn",), ("zu",)], 0.84)]),
                           2: dict(gipfel=4, phrasen=[([("offen",)], 1.0), ([("rung", 1, 0, 32), ("zu",)], 1.02)])},
    "Antwort im Drop": {4: dict(gipfel=10, phrasen=[([("zu",)], 1.04), ([("rung", 1, 32, 64), ("offen",)], 0.96), ([("rung", 1, 0, 64)], 1.08),
                                                     ([("zu",)], 1.0)]),
                        2: dict(gipfel=5, phrasen=[([("zu",)], 1.04), ([("rung", 1, 0, 32), ("zu",)], 1.06)])},
    "Atem": {4: dict(gipfel=10, phrasen=[([], 0.92), ([("kopf", 1)], 0.8), ([("rung", 1, 0, 64), ("offen",)], 1.05), ([("duenn",), ("zu",)], 0.85)])},
    "Ruf und Echo": {4: dict(gipfel=9, phrasen=[([], 0.95), ([("kopf", 2), ("okt", -1)], 0.78), ([("rung", 1, 0, 32)], 1.06), ([("kopf", 2), ("zu",)], 0.88)]),
                     2: dict(gipfel=5, phrasen=[([("ruf", "echo")], 0.95), ([("rung", 1, 0, 32), ("zu",)], 1.05)])},
    # ---- Psy: Schichtung und Lead-Verlauf ----
    "Schichtung": {4: dict(gipfel=10, phrasen=[([("takte", (0, 2))], 0.86), ([], 0.95), ([("dicht",), ("rung", 1, 32, 64)], 1.08), ([("zu",)], 1.0)]),
                   2: dict(gipfel=5, phrasen=[([("takte", (0, 2)), ("offen",)], 0.9), ([("dicht",), ("zu",)], 1.06)])},
    "Lead-Verlauf": {4: dict(gipfel=10, phrasen=[([], 0.95), ([("rung", 1, 32, 64), ("offen",)], 1.0), ([("rung", 1, 0, 64)], 1.08), ([("zu",)], 0.96)]),
                     2: dict(gipfel=5, phrasen=[([("offen",)], 0.96), ([("rung", 1, 0, 32), ("zu",)], 1.06)])},
    "Sog": {2: dict(gipfel=5, phrasen=[([("offen",)], 0.95), ([("dicht",), ("zu",)], 1.06)]),
            4: dict(gipfel=11, phrasen=[([("offen",)], 0.92), ([], 0.98), ([("dicht",), ("offen",)], 1.04), ([("rung", 1, 0, 32), ("zu",)], 1.08)])},
    # ---- 8 Takte: Tekk, Techno, Acid ----
    "Frage und Antwort": {2: dict(gipfel=5, phrasen=[([("offen",)], 0.98), ([("zu",)], 1.04)])},
    "Steigerung": {2: dict(gipfel=5, phrasen=[([], 0.95), ([("rung", 1, 0, 32), ("dicht",), ("zu",)], 1.08)])},
    "Treppe": {2: dict(gipfel=4, phrasen=[([("offen",)], 0.98), ([("rung", "R", 0, 32), ("zu",)], 1.05)])},
    # ---- 8 Takte: Ruf und Antwort (Hip-Hop, Dubstep, Glitch-Hop) ----
    "Ruf und Antwort": {2: dict(gipfel=4, phrasen=[([("ruf", "tief")], 0.98), ([("ruf", "heim")], 1.05)])},
    "Doppelruf": {2: dict(gipfel=2, phrasen=[([("ruf", "doppel")], 1.0), ([("ruf", "lang"), ("zu",)], 0.95)])},
}
# Ruhige Teile: die Frage bleibt offen (Groove treibt zum Drop, Intro und Breakdown fragen nur)
GROOVE = {2: dict(gipfel=5, phrasen=[([], 0.95), ([("rung", 1, 48, 64), ("offen",)], 1.0)]),
          4: dict(gipfel=10, phrasen=[([], 0.92), ([("offen",)], 0.96), ([("rung", 1, 32, 48)], 1.02), ([("offen",)], 1.0)])}
FRAGE = {2: dict(gipfel=5, phrasen=[([("offen",)], 0.92), ([("rung", 1, 0, 64), ("offen",)], 1.0)]),
         4: dict(gipfel=10, phrasen=[([("offen",)], 0.9), ([("kopf", 1)], 0.82), ([("rung", 1, 0, 64), ("offen",)], 1.0), ([("spannung",)], 0.9)])}
# „Antwort im Drop“: davor wird nur gefragt – der Kopf des Hooks, dann Raum
NUR_FRAGE = {2: dict(gipfel=5, phrasen=[([("kopf", 2), ("offen",)], 0.92), ([("kopf", 2), ("rung", 1, 0, 64), ("offen",)], 1.0)]),
             4: dict(gipfel=10, phrasen=[([("kopf", 2), ("offen",)], 0.9), ([("kopf", 1)], 0.82), ([("kopf", 2), ("rung", 1, 0, 64), ("offen",)], 1.0),
                                         ([("spannung",)], 0.9)])}
FORM_TEXT = {
    "Welle": "ruhig beginnen, anschwellen, lösen",
    "Aufstieg": "aus den Gerüsttönen wächst der Hook nach oben",
    "Gipfel und Abstieg": "früher Höhepunkt, dann langer Abstieg",
    "Antwort im Drop": "Intro und Breakdown fragen nur – der Drop antwortet",
    "Atem": "Hook, Echo seines Kopfs, Aufschwung, Ruhe",
    "Ruf und Echo": "der Hook ruft, sein Kopf antwortet eine Oktave tiefer",
    "Schichtung": "erst jeder zweite Takt, dann der Hook, dann verdichtet",
    "Lead-Verlauf": "der Lead steigt Phrase für Phrase und kehrt heim",
    "Sog": "offene Frage, verdichtete Antwort",
    "Frage und Antwort": "Vordersatz offen, Nachsatz schließt",
    "Steigerung": "Hook, dann eine Sprosse höher und dichter",
    "Treppe": "Sequenz: der Hook steigt eine Stufe und schließt",
    "Ruf und Antwort": "zwei Takte Ruf, zwei Takte Antwort in tiefer Lage",
    "Doppelruf": "Ruf, Ruf eine Sprosse höher, lange Antwort",
}
_RUHIG = [("Welle", 28), ("Aufstieg", 18), ("Gipfel und Abstieg", 22), ("Antwort im Drop", 16), ("Atem", 16)]
_ACHT = [("Frage und Antwort", 30), ("Steigerung", 30), ("Treppe", 25), ("Welle", 15)]
_PSY = [("Schichtung", 30), ("Lead-Verlauf", 35), ("Sog", 20), ("Gipfel und Abstieg", 15)]
_RUF = [("Ruf und Antwort", 45), ("Doppelruf", 25), ("Ruf und Echo", 30)]
# je Stil: Bogenlänge in Takten (mehrere: gewürfelt), Atempause in Schritten, wie stark die Anschläge dem Bogen folgen, Formen
STIL = {
    "Ambient-Techno": dict(takte=(16,), atem=10, dyn=1.0, formen=_RUHIG),
    "Downtempo": dict(takte=(16,), atem=8, dyn=1.0, formen=_RUHIG),
    "Dub": dict(takte=(16,), atem=12, dyn=0.8, formen=[("Ruf und Echo", 35), ("Atem", 30), ("Welle", 20), ("Antwort im Drop", 15)]),
    "Dub-Techno": dict(takte=(16,), atem=10, dyn=0.8, formen=[("Atem", 30), ("Welle", 30), ("Gipfel und Abstieg", 20), ("Aufstieg", 20)]),
    "Synthwave": dict(takte=(16,), atem=6, dyn=1.0, formen=_RUHIG),
    "Darkwave": dict(takte=(16,), atem=6, dyn=1.0, formen=_RUHIG),
    "Tekk": dict(takte=(8,), atem=4, dyn=0.8, formen=_ACHT),
    "Hardtekk": dict(takte=(8,), atem=4, dyn=0.7, formen=_ACHT),
    "Techno": dict(takte=(8,), atem=3, dyn=0.7, formen=[("Frage und Antwort", 35), ("Steigerung", 35), ("Treppe", 15), ("Welle", 15)]),
    "Acid": dict(takte=(8,), atem=2, dyn=0.8, formen=_ACHT),
    "Psy-Bounce": dict(takte=(8,), atem=3, dyn=0.8, formen=_PSY),
    "Psytrance": dict(takte=(16, 8), atem=3, dyn=0.9, formen=_PSY),
    "Dark Psy": dict(takte=(16, 8), atem=3, dyn=0.9, formen=_PSY),
    "Psycore": dict(takte=(16, 8), atem=2, dyn=0.9, formen=[("Lead-Verlauf", 40), ("Gipfel und Abstieg", 25), ("Schichtung", 20), ("Sog", 15)]),
    "Hi-Tech": dict(takte=(8, 16), atem=2, dyn=0.8, formen=_PSY),
    "Hip-Hop": dict(takte=(8,), atem=6, dyn=0.9, formen=_RUF),
    "Dubstep": dict(takte=(8,), atem=6, dyn=0.9, formen=_RUF),
    "Glitch-Hop": dict(takte=(8,), atem=4, dyn=0.9, formen=_RUF),
}
STIL_SONST = STIL["Tekk"]

# Filter-, Pegel- und Hall-Verlauf der Melodie über den Bogen (für die Regie): Stärke je Stil-Familie
VERLAUF = {"tekk": 0.9, "techno": 1.0, "psy": 0.7, "core": 0.6, "ruhig": 0.6, "dub": 0.5, "welle": 0.6, "hiphop": 0.5}


# ---------------------------------------------------------------------------------------------------------
# Töne: Stufe ↔ Halbton (je Leiter eine Tabelle)
# ---------------------------------------------------------------------------------------------------------
_TAB = {}


def _tabelle(skala):
    t = _TAB.get(skala)
    if t is None:
        hoch = {i: _mel.halbton(i, 0, skala) for i in range(-35, 43)}
        runter = {}
        for i in sorted(hoch):
            h = hoch[i]
            if h not in runter or (runter[h] % 7 not in _mel.AKKORD_STUFEN and i % 7 in _mel.AKKORD_STUFEN):
                runter[h] = i                      # (Leitern mit fünf Tönen: mehrere Stufen klingen gleich – die Akkordstufe zählt)
        t = _TAB[skala] = (hoch, runter)
    return t


def stufe(note, skala):
    """Halbtöne über dem Grundton → (Stufe, chromatischer Rest): der Leiterton genau oder der darunter"""
    _, runter = _tabelle(skala)
    for c in range(12):
        if note - c in runter:
            return runter[note - c], c
    return 0, 0


def ton(n, skala):
    hoch, _ = _tabelle(skala)
    return hoch.get(n["s"], _mel.halbton(n["s"], 0, skala)) + n["c"]


def _note(p, d, s, v=100, c=0, w=1, g=0):
    return {"p": p, "d": d, "s": s, "c": c, "v": v, "pr": 100, "w": w, "g": g, "x": 0, "a": v >= 110, "z": bool(c), "grund": "motiv"}


def phrase_lesen(mu, skala):
    """Die Melodie einer Variation als Phrase über vier Takte → Noten (oder None, wenn das Muster keine zwei Takte lang ist)"""
    L5 = (list(mu.get("tlen") or []) + [0] * 8)[5] or mu["len"]
    if mu["len"] != 32 or L5 not in (32, 64):
        return None
    noten = []
    for k, s in enumerate(mu["spuren"][5][:L5]):
        if s:
            v, nt, ln, pr, w, g, x = M.voll(s)
            st, c = stufe(int(nt), skala)
            noten.append({"p": k, "d": max(1, int(ln)), "s": st, "c": c, "v": int(v), "pr": int(pr), "w": int(w), "g": int(g), "x": int(x),
                          "a": v >= 110, "z": bool(c), "grund": "motiv", "n0": int(nt), "s0": st, "c0": c})
    if L5 == 32:
        noten += [dict(n, p=n["p"] + 32) for n in noten]
    return noten


def _schritte(noten, laenge, skala):
    """Noten → {"Schritt": [vel, note, länge, chance, wirbel, slide, versatz]} (ein Ton je Schritt, Länge bis zum nächsten Einsatz)"""
    noten = sorted((n for n in noten if 0 <= n["p"] < laenge), key=lambda n: n["p"])
    raus = {}
    for i, n in enumerate(noten):
        if str(n["p"]) in raus:
            continue
        bis = next((m["p"] for m in noten[i + 1:] if m["p"] > n["p"]), laenge)
        d = max(1, min(16, int(n["d"]), bis - n["p"]))
        nt = n["n0"] if (n.get("n0") is not None and n["s"] == n.get("s0") and n["c"] == n.get("c0")) else ton(n, skala)
        raus[str(n["p"])] = [max(1, min(127, int(n["v"]))), max(-64, min(63, int(nt))), d, int(n.get("pr", 100)), max(1, min(4, int(n.get("w", 1)))),
                             1 if n.get("g") else 0, max(-50, min(50, int(n.get("x", 0))))]
    return raus


# ---------------------------------------------------------------------------------------------------------
# Die Schritte der Formen
# ---------------------------------------------------------------------------------------------------------
def _kopie(noten):
    return [dict(n) for n in noten]


def _ende_auf(noten, ziele):
    neu = _kopie(noten)
    if neu:
        n = max(neu, key=lambda x: x["p"])
        n["s"] = min((o * 7 + z for o in range(-4, 5) for z in ziele), key=lambda k: (abs(k - n["s"]), k))
        n["c"], n["z"] = 0, False
        n["grund"] = "schluss"
    return neu


def _offen(noten):
    """Die Frage: der letzte Ton bleibt offen – auf einem Schlag die Quinte (Akkordton, aber nicht zu Hause), daneben auch die
    Sekunde (sie reibt mit Absicht: die Regeln der Melodie-Engine lassen sie stehen)"""
    if not noten:
        return noten
    letzt = max(noten, key=lambda x: x["p"])
    if letzt["p"] % 4 == 0 or letzt["d"] >= 4:
        return _ende_auf(noten, (4,))
    neu = _ende_auf(noten, (4, 1))
    n = max(neu, key=lambda x: x["p"])
    if n["s"] % 7 == 1:
        n["grund"] = "reibung"
    return neu


def _rung(noten, k, ab, bis):
    """Töne zwischen ab und bis um k Akkord-Sprossen höher (Akkordtöne bleiben Akkordtöne; die anderen wandern mit)"""
    neu = []
    for n in noten:
        n = dict(n)
        if ab <= n["p"] < bis and k:
            if n["c"] == 0 and n["s"] % 7 in _mel.AKKORD_STUFEN:
                n["s"] = _mel.leiter_akkord(_mel.sprosse(n["s"]) + k)
            else:
                n["s"] += 2 * k if abs(k) < 3 else 7 * (k // 3)
        neu.append(n)
    return neu


def _duenn(noten, takte=(0, 1, 2, 3), je=2):
    """Nur die Gerüsttöne: je Takt der erste Ton und der gewichtigste danach – lang"""
    kern = []
    for t in takte:
        im = sorted((n for n in noten if n["p"] // 16 == t), key=lambda n: n["p"])
        if not im:
            continue
        rest = sorted(im[1:], key=lambda n: (-(n["d"] >= 3), n["p"] % 4 != 0, -n["p"]))
        kern += [im[0]] + [n for n in rest[:je - 1] if n["p"] - im[0]["p"] >= 4]
    kern.sort(key=lambda n: n["p"])
    raus = []
    for i, n in enumerate(kern):
        bis = kern[i + 1]["p"] if i + 1 < len(kern) else (n["p"] // 16 + 1) * 16
        raus.append(dict(n, d=max(int(n["d"]), min(14, bis - n["p"])), w=1))
    return raus + [dict(n) for n in noten if n["p"] // 16 not in takte]


def _dicht(noten):
    """Durchgangstöne in die größeren Lücken (die Figur bleibt, sie wird flüssiger)"""
    raus = sorted(_kopie(noten), key=lambda n: n["p"])
    dazu = []
    for a, b in zip(raus, raus[1:]):
        if b["p"] - a["p"] >= 4 and abs(b["s"] - a["s"]) >= 2 and not a["c"] and not b["c"]:
            frei = [q for q in range(a["p"] + 1, b["p"]) if q % 4 == 2] or [q for q in range(a["p"] + 2, b["p"] - 1) if q % 2 == 0 and q % 4]
            p = min(frei, key=lambda q: abs(q - (a["p"] + b["p"]) / 2.0)) if frei else a["p"]
            if p > a["p"]:
                a["d"] = min(a["d"], p - a["p"])
                dazu.append(dict(_note(p, max(1, min(2, b["p"] - p)), a["s"] + (1 if b["s"] > a["s"] else -1), max(60, min(104, a["v"] - 10))), grund="durchgang"))
    return sorted(raus + dazu, key=lambda n: n["p"])


def _ruf(noten, art, w):
    """Ruf und Antwort in einer Phrase: zwei Takte Ruf (der Anfang des Hooks), zwei Takte Antwort."""
    ruf = [dict(n) for n in noten if n["p"] < 32]
    if len(ruf) < 2:
        return _kopie(noten)
    if art == "tief":                                    # Antwort: der Rhythmus des Rufs eine Oktave tiefer, ausgedünnt, endet offen
        antw = [dict(n, p=n["p"] + 32, s=n["s"] - 7, v=max(50, n["v"] - 12)) for n in _duenn(ruf, (0, 1), 3)]
        return ruf + _ende_auf(antw, (4,))
    if art == "heim":                                    # Ruf eine Sprosse höher, die Antwort ist der Schluss des Hooks – nach Hause
        hoch = _rung(ruf, 1, 0, 32)
        schluss = [dict(n) for n in noten if n["p"] >= 32] or [dict(n, p=n["p"] + 32) for n in ruf]
        return hoch + _ende_auf(schluss, (0,))
    if art == "echo":                                    # Antwort: nur der Kopf des Rufs, eine Oktave tiefer und leise
        kopf = [dict(n, p=n["p"] + 32, s=n["s"] - 7, v=max(45, n["v"] - 20)) for n in ruf if n["p"] < 16]
        return ruf + kopf
    if art == "lang":                                    # die lange Antwort: der Schluss des Hooks, dann seine Gerüsttöne – ruhig nach Hause
        schluss = [dict(n, p=n["p"] - 32) for n in noten if n["p"] >= 32] or _kopie(ruf)
        return schluss + [dict(n, p=n["p"] + 32) for n in _duenn(ruf, (0, 1), 2)]
    # "doppel": Ruf, dann derselbe Ruf eine Sprosse höher (offen)
    return ruf + _offen([dict(n, p=n["p"] + 32) for n in _rung(ruf, w.get("rung", 1), 0, 32)])


def _phrase(P, schritte, w):
    """Die Schritte einer Form auf die Phrase P anwenden → (Noten, verändert?)"""
    ph = _kopie(P)
    for s in schritte:
        art = s[0]
        if art == "offen":
            ph = _offen(ph)
        elif art == "zu":
            ph = _ende_auf(ph, (0,))
        elif art == "rung":
            ph = _rung(ph, w.get("rung", 1) if s[1] == "R" else s[1], s[2], s[3])
        elif art == "dicht":
            ph = _dicht(ph) if w.get("dicht", True) else ph
        elif art == "duenn":
            ph = _duenn(ph)
        elif art == "duenn2":                            # nur die zweite Hälfte beruhigen
            ph = _duenn(ph, (2, 3))
        elif art == "kopf":
            ph = [n for n in ph if n["p"] < 16 * s[1]]
            for n in ph:
                n["d"] = min(n["d"], 16 * s[1] - n["p"])
        elif art == "takte":
            ph = [n for n in ph if n["p"] // 16 in s[1]] or ph
        elif art == "okt":
            ph = [dict(n, s=n["s"] + 7 * s[1]) for n in ph]
        elif art == "ruf":
            ph = _ruf(ph, s[1], w)
        elif art == "spannung":                          # die Frage bleibt stehen: ein langer Spannungston (Quinte) auf der Eins, sonst Stille
            letzt = max(ph, key=lambda n: n["p"]) if ph else _note(0, 12, 4)
            s_ = min((o * 7 + 4 for o in range(-4, 5)), key=lambda k: abs(k - letzt["s"]))
            ph = [dict(_note(0, 14, s_, max(60, letzt["v"] - 8)), grund="schluss")]
    return ph


def _gleich(a, b):
    return [(n["p"], n["s"], n["c"]) for n in a] == [(n["p"], n["s"], n["c"]) for n in b]


def _gipfel(arc, takt, skala):
    """Ein einziger höchster Ton im Bogen – im Takt „takt“ (oder dem nächsten mit Tönen): er wird über alle anderen gehoben (die
    nächste Akkord-Sprosse über der bisherigen Spitze). Der Hook selbst bleibt dabei, wie er ist. Würde der Bogen damit weiter als
    zwei Oktaven, bleibt alles stehen (dann ist die Spitze des Hooks der Höhepunkt, auch wenn sie wiederkehrt)."""
    if len(arc) < 3:
        return
    kand = []
    for d in (0, 1, -1, 2, -2, 3, -3):
        kand = [n for n in arc if n["p"] // 16 == takt + d and not n["c"]]
        if kand:
            break
    if not kand:
        return
    ziel = max(kand, key=lambda n: (n["p"] % 4 == 0, ton(n, skala), n["d"] >= 2, -n["p"]))
    andere = [n for n in arc if n is not ziel]
    hoch, tief = max(ton(n, skala) for n in andere), min(ton(n, skala) for n in arc)
    k = _mel.sprosse(_mel.naechster_akkordton(ziel["s"]))
    s = _mel.leiter_akkord(k)
    while ton({"s": s, "c": 0}, skala) <= hoch and k < 40:
        k += 1
        s = _mel.leiter_akkord(k)
    neu = ton({"s": s, "c": 0}, skala)
    if neu - tief > 24:
        return
    ziel["s"], ziel["c"], ziel["z"] = s, 0, False
    ziel["v"] = max(ziel["v"], 112)
    ziel["a"] = True
    ziel["grund"] = "gipfel"
    vor = max((n for n in andere if n["p"] < ziel["p"]), key=lambda n: n["p"], default=None)
    if vor is not None and not vor["c"] and ziel["p"] - vor["p"] <= 4 and ziel["p"] // 64 == vor["p"] // 64 and neu - ton(vor, skala) > 12:
        vor["s"] = _mel.leiter_akkord(k - 1)                  # Anlauf: der Ton davor steigt mit (kein Sprung über die Oktave)
        if ton(vor, skala) >= neu:
            vor["s"] = _mel.leiter_akkord(k - 2)


def _atem(ph, atem):
    """Luft am Ende der Phrase: in den letzten „atem“ Schritten setzt kein Ton mehr ein und keiner klingt hinein – außer dem
    Schlusston der Phrase (er trägt Frage oder Antwort): der bleibt und wird nur gekürzt."""
    if atem <= 0 or not ph:
        return ph
    grenze = 64 - atem
    letzt = max(ph, key=lambda n: n["p"])
    drin = [n for n in ph if n["p"] < grenze or n is letzt]
    for n in drin:
        if n is letzt and n["p"] >= grenze:
            n["d"] = max(1, min(n["d"], 62 - n["p"]))
        elif n["p"] + n["d"] > grenze:
            n["d"] = max(1, grenze - n["p"])
    return drin


def _staerke(n, f, eins):
    """Anschlagstärke mit dem Bogen: Akzente bleiben Akzente (außer in den leisen Phrasen), im Höhepunkt kommt die Eins dazu"""
    v = n["v"]
    if abs(f - 1.0) < 0.005:
        return v
    if v >= 110:
        return int(max(110, min(127, round(v * f)))) if f >= 0.9 else int(max(96, min(109, round(v * f))))
    neu = int(max(40, min(109, round(v * f))))
    if f >= 1.06 and eins and n["p"] % 16 == 0:
        neu = max(neu, 112)
    return neu


# ---------------------------------------------------------------------------------------------------------
# Ein Bogen
# ---------------------------------------------------------------------------------------------------------
def tabelle_fuer(form, klasse, K):
    if klasse == "groove":
        return (NUR_FRAGE if form == "Antwort im Drop" else GROOVE)[K]
    if klasse == "frage":
        return (NUR_FRAGE if form == "Antwort im Drop" else FRAGE)[K]
    f = FORMEN.get(form) or FORMEN["Welle"]
    return f.get(K) or (FORMEN["Welle"] if K == 4 else FORMEN["Frage und Antwort"])[K]


def bauen(P, form, klasse, K, w, skala, atem=4, dyn=1.0, richt=None):
    """Aus der Phrase P (vier Takte) einen Bogen über K Phrasen → Noten (Positionen 0 … 64·K − 1).
    richt(noten) → noten: die Regeln der Melodie-Engine (Akkordtöne auf den Schlägen, keine Reibung am Bass) für veränderte Phrasen."""
    tab = tabelle_fuer(form, klasse, K)
    dicht_ = sum(1 for n in P) / 4.0 > 8                 # Sechzehntel-Figuren (Rolling-Arp, Raser): kaum Atempause, keine Durchgänge
    arc = []
    for k, (schritte, f) in enumerate(tab["phrasen"]):
        ph = _phrase(P, schritte, dict(w, dicht=w.get("dicht", True) and not dicht_))
        if not _gleich(ph, P) and richt is not None:
            ph = richt(ph)
        ph = _atem(ph, min(atem, 2) if dicht_ else atem)
        f = 1.0 + (f - 0.97) * dyn                      # (um 0,97 herum: über den Bogen gemittelt bleibt die Melodie so laut wie „Kurz“)
        for n in ph:
            n["v"] = _staerke(n, f, True)
            n["p"] += 64 * k
        arc += ph
    g = tab["gipfel"] + int(w.get("gipfel", 0))
    _gipfel(arc, max(0, min(4 * K - 1, g)), skala)
    return sorted(arc, key=lambda n: n["p"])


def _wuerfel(r, k):
    """die Ausformung Nr. k einer Form (Kandidat 0 ist die Form, wie sie dasteht)"""
    if k == 0:
        return {"rung": 1, "gipfel": 0, "dicht": True}
    return {"rung": r.choice([1, 1, 2]), "gipfel": r.choice([-1, 0, 0, 1]), "dicht": r.random() < 0.7}


def takte_je_muster(p, stil_takte):
    """Wie lang der Bogen jeder Variation sein darf: der kürzeste Liedteil, in dem sie in der Kette steht (sechs Takte vor einem
    Aufbau zählen als acht, vierzehn vor einer Wende als sechzehn – Aufbau und Wende übernehmen den Schluss), höchstens die Länge
    des Stils. Darunter: kein Bogen (es bleibt die kurze Phrase)."""
    kette = list(p.get("kette") or [])
    kn = list(p.get("kette_n") or []) + [1] * len(kette)
    platz = {}
    for m, n in zip(kette, kn):
        try:
            t = max(1, int(n)) * max(1, int(round(p["muster"][m]["len"] / 16.0)))
        except (IndexError, KeyError, TypeError):
            continue
        platz[m] = min(platz.get(m, 99), t)
    raus = {}
    for m in range(min(13, len(p.get("muster") or []))):
        t = platz.get(m, stil_takte)
        raus[m] = 16 if (t >= 14 and stil_takte >= 16) else (8 if t >= 6 else 0)      # (6 bzw. 14: die letzten zwei Takte gehören dem Aufbau/der Wende)
    return raus


def setzen(p, stil=None, saat=None):
    """Zu jeder Variation mit Melodie den langen Bogen schreiben (p["bogen"]). Ändert nichts anderes am Projekt. → p["bogen"]"""
    stil = stil or p.get("stil") or "Tekk"
    saat = p.get("saat", 0) if saat is None else saat
    skala = p.get("skala") or "Moll"
    d = STIL.get(stil, STIL_SONST)
    r = _random.Random(f"{stil}/{saat}/bogen")
    form = r.choices([f for f, _ in d["formen"]], [g for _, g in d["formen"]])[0]
    # Der Track-Charakter wählt die Länge mit (ab 1.59): „erzählend“ nimmt lieber den langen Bogen, „hypnotisch“ den kurzen.
    # Gemessen hatten 24 von 40 Dark-Psy-Würfen dieselbe Phrasenlänge, obwohl der Stil beide kennt.
    stil_takte = r.choice(d["takte"])
    if len(set(d["takte"])) > 1:
        try:
            import charakter as _ch
            lang_ = _ch.fuer(p)["bogen_lang"]
            stil_takte = max(d["takte"]) if r.random() < lang_ else min(d["takte"])
        except Exception:
            pass
    laengen = takte_je_muster(p, stil_takte)
    reibt = _mel._reibt_fuer(p)
    phrasen, richter = {}, {}
    for m in range(min(13, len(p["muster"]))):
        if m in OHNE_BOGEN or not laengen.get(m):
            continue
        mu = p["muster"][m]
        P = phrase_lesen(mu, skala)
        if not P or len(P) < 2:
            continue
        bass = mu["spuren"][4]
        neben = {k for k in range(mu["len"]) if bass[k] and bass[k][0] < 110}
        bt = _mel._bass_toene(bass, mu["len"])
        phrasen[m] = P
        akk_ = _mel._akk_schritte(p)
        richter[m] = (lambda noten, neben=neben, bt=bt, akk_=akk_: _mel.richten(noten, skala, neben, bt, reibt, akk_))
    raus = {"form": form, "takte": stil_takte, "muster": {}}
    if not phrasen:
        p["bogen"] = raus
        return raus
    # der beste von fünf – gemessen am Bogen des vollen Teils (Variation 3), sonst an der dichtesten Melodie
    haupt = 2 if 2 in phrasen else max(phrasen, key=lambda m: len(phrasen[m]))
    art = (p.get("melodie") or {}).get("art")
    K_h = laengen[haupt] // 4
    kl_h = KLASSE.get(haupt, "groove")
    kand = []
    for k in range(KANDIDATEN if ohrwurm is not None else 1):
        w = _wuerfel(_random.Random(f"{stil}/{saat}/bogen/{k}"), k)
        arc = bauen(phrasen[haupt], form, kl_h, K_h, w, skala, d["atem"], d["dyn"], richter[haupt])
        kand.append((w, arc))
    if len(kand) > 1:
        rr = _random.Random(f"{stil}/{saat}/bogen/wahl")
        beste = max(range(len(kand)), key=lambda i: ohrwurm.bogen_werte(kand[i][1], 64 * K_h, art, phrasen[haupt], kl_h)["punkte"] + rr.uniform(0.0, 0.03))
    else:
        beste = 0
    w = kand[beste][0]
    for m, P in phrasen.items():
        K = laengen[m] // 4
        kl = KLASSE.get(m, "groove")
        arc = kand[beste][1] if m == haupt else bauen(P, form, kl, K, w, skala, d["atem"], d["dyn"], richter[m])
        raus["muster"][str(m)] = {"n": 64 * K, "s": _schritte(arc, 64 * K, skala), "zu": M.melodie_pruefzahl(p["muster"][m])}
    if ohrwurm is not None:
        try:
            bw = ohrwurm.bogen_werte(kand[beste][1], 64 * K_h, art, phrasen[haupt], kl_h)
            raus["punkte"] = {k: round(float(v), 3) for k, v in bw.items()}
        except Exception:
            pass
    p["bogen"] = raus
    return raus


def noten_von(p, m, methode=None):
    """Die Melodie, die Variation m in dieser Spielmethode spielt → (Noten mit Stufen, Länge) – für zweite Stimme und Messung"""
    skala = p.get("skala") or "Moll"
    mu = p["muster"][m]
    d = ((p.get("bogen") or {}).get("muster") or {}).get(str(m)) if (methode or M.spielmethode(p)) == "bogen" else None
    if d and d.get("zu") == M.melodie_pruefzahl(mu):
        noten = []
        for k in sorted(d["s"], key=int):
            v, nt, ln, pr, w_, g, x = M.voll(d["s"][k])
            st, c = stufe(int(nt), skala)
            noten.append({"p": int(k), "d": max(1, int(ln)), "s": st, "c": c, "v": int(v), "pr": pr, "w": w_, "g": g, "x": x})
        return noten, d["n"]
    L5 = (list(mu.get("tlen") or []) + [0] * 8)[5] or mu["len"]
    noten = []
    for k, s in enumerate(mu["spuren"][5][:L5]):
        if s:
            v, nt, ln, pr, w_, g, x = M.voll(s)
            st, c = stufe(int(nt), skala)
            noten.append({"p": k, "d": max(1, int(ln)), "s": st, "c": c, "v": int(v), "pr": pr, "w": w_, "g": g, "x": x})
    return noten, L5


def gueltig(p):
    """Hat das Projekt zu jeder Variation, die einen Bogen haben kann, einen, der zur Melodie passt?"""
    b = p.get("bogen")
    if not isinstance(b, dict) or not isinstance(b.get("muster"), dict):
        return False
    return all(d.get("zu") == M.melodie_pruefzahl(p["muster"][int(m)]) for m, d in b["muster"].items() if str(m).isdigit() and int(m) < len(p["muster"]))


def bogen_kurve(form, x):
    """Verlauf über den Bogen (x = 0 … 1) → −1 … 1: ruhig → drängend (Höhepunkt) → gelöst. Für Filter, Pegel und Hall der Melodie."""
    g = {"Aufstieg": 0.85, "Gipfel und Abstieg": 0.58, "Treppe": 0.6}.get(form, 0.68)
    x = max(0.0, min(1.0, x))
    if x <= g:
        a = x / g
        return -1.0 + 2.0 * a * a * (3 - 2 * a)
    a = (x - g) / max(1e-6, 1.0 - g)
    return 1.0 - 1.4 * a * a * (3 - 2 * a)


def verlauf(p, takt, laenge, bruch=0.0):
    """Regie: Versätze der Melodie-Spur an dieser Stelle des Bogens (takt ab 0, laenge in Takten) → {(5, art): wert}"""
    try:
        import generator
        fam = generator.bau_familie(p.get("stil") or "Tekk")
    except Exception:
        fam = "tekk"
    st = VERLAUF.get(fam, 0.7)
    k = bogen_kurve((p.get("bogen") or {}).get("form"), (takt + bruch) / max(1.0, float(laenge)))
    # Filter: zum Höhepunkt etwas auf, davor und danach etwas zu · Pegel: ein Hauch mit (plus 0,15 dB Ausgleich für die Atempausen –
    # gemessen stand die Melodie in „Bögen“ sonst 0,4 dB tiefer als in „Kurz“) · Hall: nach dem Höhepunkt etwas mehr (gelöst)
    return {(5, "cut"): round((0.05 if k >= 0 else 0.035) * st * k, 4), (5, "vol"): round(1.018 + 0.03 * st * k, 4),
            (5, "rev"): round(0.05 * st * max(0.0, -k) * (1.0 if takt > laenge / 2 else 0.3), 4)}
