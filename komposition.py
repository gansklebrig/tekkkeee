# -*- coding: utf-8 -*-
"""Aus einem Guss (ab 1.104): Motiv, Signatur-Moment und B-Teil – was einen Track wie komponiert wirken lässt.

  Motiv      Der Kopf des Hooks (extra.motiv). Aus ihm entstehen die Begleitfigur (extra.py), ein Teil der Fills („Motiv-Fill“) und die
             Antwort des Basses am Ende einer Phrase. Nichts davon ist neu erfunden: Man hört dieselbe Idee in anderen Händen.
  Signatur   Jeder Track hat EINEN eigenen Augenblick direkt vor jedem Drop – ein Ruf, ein Unisono-Schlag, ein Stottern, ein Loch …
             Er kehrt vor jedem Drop wörtlich wieder: Beim zweiten Mal weiß man, was kommt.
  B-Teil     Der letzte Drop (oder die zweite Hälfte eines langen) bekommt eine andere Akkordfolge. Hook, Bass und Extra-Spuren gehen
             mit (engine.c, tm_folge_b) – dieselbe Melodie, anderes Licht. Danach geht es nach Hause.

Alles steht im Projekt (p["motiv"], p["signatur"], p["b_teil"]), kommt aus eigenen Würfeln und ändert keine Note der acht Spuren. Die
Regie (regie.py) spielt es. Reine Rechnung – läuft unverändert in der Handy-Fassung."""
import collections
import random as _random

import extra as _extra
import melodie as _mel
import modell as M

PSY = ("Psytrance", "Dark Psy", "Psycore", "Hi-Tech", "Psy-Bounce")
TEKK = ("Tekk", "Hardtekk", "Techno", "Acid")
RUHIG = ("Ambient-Techno", "Downtempo", "Dub-Techno", "Synthwave", "Darkwave")

# ---------------------------------------------------------------------------------------------------------
# Signatur-Moment
# ---------------------------------------------------------------------------------------------------------
SIGNATUREN = {"ruf": "Ruf: der Kopf des Hooks allein", "unisono": "Unisono-Schlag: Bass, Melodie und Snare spielen das Motiv", "stottern": "Stottern",
              "trommel": "Trommel-Ruf: das Motiv auf den Trommeln", "bremse": "Band-Stopp", "sog": "Rückwärts-Sog",
              "loch": "Loch mit letztem Ruf", "duenn": "Hochpass-Fahrt ohne Kick"}
OHNE_MOTIV = ("stottern", "bremse", "sog", "duenn")
SIG_GEWICHT = {
    "psy": dict(stottern=3, unisono=3, ruf=3, sog=2, loch=3, duenn=2, trommel=1),
    "tekk": dict(trommel=3, stottern=3, bremse=2, unisono=3, loch=2, ruf=3, duenn=1),
    "ruhig": dict(ruf=5, sog=3, duenn=3, loch=1),
    "beat": dict(bremse=3, loch=3, ruf=3, stottern=3, unisono=2, trommel=1)}
K_AN, K_DURCH = 1, 4                                       # Kennungen eines Schritts im Zusatzmuster (wie regie.py)


def _gruppe(stil):
    return "psy" if stil in PSY else "tekk" if stil in TEKK else "ruhig" if stil in RUHIG else "beat"


def signatur_setzen(p, stil, saat):
    p.pop("signatur", None)
    if stil == "Dub" or not any(t.get("rolle") == "drop" for t in (p.get("teile") or [])[1:]):
        return None                                        # (Dub: die Griffe am Mischpult sind seine Signatur)
    gew = dict(SIG_GEWICHT[_gruppe(stil)])
    if not p.get("motiv"):
        gew = {k: v for k, v in gew.items() if k in OHNE_MOTIV}
    # Eine Überraschung an derselben Stelle: nicht zweimal dieselbe Geste
    for name, sig in (("Loch vor dem Drop", "loch"), ("Stotter-Fill", "stottern"), ("Kick aus", "duenn"), ("Rückwärts", "sog")):
        if p.get("ueberraschung") == name:
            gew.pop(sig, None)
    r = _random.Random(f"{stil}/{saat}/signatur")
    ks = list(gew)
    p["signatur"] = r.choices(ks, [gew[k] for k in ks])[0]
    return p["signatur"]


def _s(vel, note=0, laenge=1):
    return [K_AN, int(max(1, min(127, vel))), int(max(-64, min(63, note))), int(laenge), 100, 1, 0]


def _bass_grund(p, m):
    """Der Ton, auf dem der Bass dieser Variation steht (der häufigste)"""
    mu = p["muster"][m]
    z = collections.Counter(int(s[1]) for s in mu["spuren"][4][:mu["len"]] if s)
    return z.most_common(1)[0][0] if z else 0


def _bass_ton(k, grund, skala):
    """Eine Sprosse des Motivs im Bass: gefaltet in die Quinte darunter bis zur Oktave darüber"""
    t = _extra._sprosse(k, skala)
    while t > 12:
        t -= 12
    while t < -5:
        t += 12
    return grund + t


def _schnell(mo, ab, bis=16):
    """Das Motiv doppelt so schnell ab Schritt „ab“ → [(Schritt, Sprosse, Ton)]"""
    raus = {}
    for e, k, t in zip(mo["e"], mo["k"], mo["t"]):
        raus.setdefault(ab + e // 2, (k, t))
    return [(pos, k, t) for pos, (k, t) in sorted(raus.items()) if pos < bis]


def signatur_takt(p, m):
    """Der letzte Takt vor dem Drop → {"ab", "spuren", "still", "klaenge", "fx"} (Schritte 0 … 15 des Takts) oder None"""
    art, mo = p.get("signatur"), p.get("motiv")
    if art not in SIGNATUREN or (not mo and art not in OHNE_MOTIV) or not 0 <= m < len(p["muster"]):
        return None
    skala, bass = p.get("skala") or "Moll", _bass_grund(p, m if any(p["muster"][m]["spuren"][4]) else 2)
    x = {"ab": 8, "spuren": {}, "still": {}, "klaenge": [], "fx": []}
    hinten = list(range(8, 16))

    def still(spuren, wo=hinten):
        for t in spuren:
            x["still"][t] = [j for j in wo if j not in x["spuren"].get(t, {})]
    if art == "ruf":
        q = _schnell(mo, 8)
        x["spuren"][5] = {pos: _s(112 - 4 * i, t, 2) for i, (pos, _, t) in enumerate(q)}
        still((0, 1, 2, 3, 4, 6))
        x["fx"] = [("echo", (5,), 8, 16, 0.8, 1)]
    elif art == "unisono":
        q = _schnell(mo, 8)
        x["spuren"][5] = {pos: _s(116, t) for pos, _, t in q}
        x["spuren"][4] = {pos: _s(118, _bass_ton(k, bass, skala)) for pos, k, _ in q}
        x["spuren"][1] = {pos: _s(100 + 4 * i) for i, (pos, _, _) in enumerate(q)}
        still((0, 2, 3, 6))
    elif art == "trommel":
        q = _schnell(mo, 8)
        x["spuren"][1] = {pos: _s(92 + 6 * i) for i, (pos, _, _) in enumerate(q)}
        x["spuren"][3] = {pos: _s(96 + 4 * i, 5 - 3 * i) for i, (pos, _, _) in enumerate(q)}
        still((0, 2, 4, 5, 6))
    elif art == "loch":
        x["ab"] = 12
        q = [(12 + i, t) for i, t in ((0, mo["t"][0]), (2, mo["t"][1]))]
        x["spuren"][5] = {pos: _s(104, t) for pos, t in q}
        still((0, 1, 2, 3, 4, 6), list(range(12, 16)))
    elif art == "stottern":
        still((0, 4))
        x["fx"] = [("stottern", (1, 2, 3, 5, 6, 7), 8, 8, 0.95, 2)]
    elif art == "bremse":
        x["klaenge"] = [("bandstopp", 8, 8, 1.0)]
    elif art == "sog":
        still((0,))
        x["klaenge"] = [("rueckwaerts", 8, 8, 0.8)]
        x["fx"] = [("rueckwaerts", (1, 2, 3, 5, 6), 0, 16, 0.9, 4)]
    elif art == "duenn":
        still((0,))
        x["fx"] = [("hochpass", (1, 2, 3, 4, 5, 6, 7), 0, 16, 0.95, 1)]
    return x


# ---------------------------------------------------------------------------------------------------------
# Fills aus dem Motiv (regie.fill_bauen ruft das)
# ---------------------------------------------------------------------------------------------------------
def motiv_fill(mo, trommel, gross=False):
    """Das Motiv auf den Trommeln: in der zweiten Takthälfte doppelt so schnell; groß: erst in voller Länge angedeutet, dann schnell"""
    d = {}
    if gross:
        for e in mo["e"]:
            if e < 8:
                d[e] = _s(84)
    q = _schnell(mo, 8)
    for i, (pos, k, _) in enumerate(q):
        d[pos] = _s(92 + 6 * i, max(-5, min(12, 2 + 3 * k)) if trommel else 0)
    return d


def bass_antwort(p, m, mo):
    """Der Bass antwortet: die letzten acht Schritte seiner Figur sprechen das Motiv. Rollt er, behält er seinen Rhythmus und nimmt nur
    die Töne; hat er Platz, nimmt er auch den Rhythmus. → {Schritt: …} (0 … 7 läuft das Muster weiter) oder None"""
    mu = p["muster"][m]
    L_ = mu["len"]
    if L_ < 16 or not any(mu["spuren"][4][:L_]):
        return None
    letzter = mu["spuren"][4][L_ - 16:L_]
    skala, grund = p.get("skala") or "Moll", _bass_grund(p, m)
    q = _schnell(mo, 8)
    d = {j: [K_DURCH, 1, 0, 1, 100, 1, 0] for j in range(8)}
    eigen = [j for j in range(8, 16) if letzter[j]]
    if len(eigen) >= 5:
        for j in eigen:
            k = [k for pos, k, _ in q if pos <= j]
            s = M.voll(letzter[j])
            d[j] = [K_AN, int(s[0]), _bass_ton(k[-1] if k else 0, grund, skala), int(s[2]), 100, 1, 0]
    else:
        kick = {j for j in range(8, 16) if mu["spuren"][0][:L_][L_ - 16:][j]}
        for i, (pos, k, _) in enumerate(q):
            pos = pos + 1 if pos in kick and pos + 1 < 16 and pos + 1 not in kick else pos
            d[pos] = _s(104, _bass_ton(k, grund, skala), 1)
    return d if any(s[2] != grund for s in d.values() if s[0] == K_AN) else None


# ---------------------------------------------------------------------------------------------------------
# B-Teil
# ---------------------------------------------------------------------------------------------------------
B_FOLGEN = {      # Stufen der Leiter (0 = Grundton), je Gruppe; die erste, die passt, gewinnt nach gewürfelter Reihenfolge
    "psy": [[0, 0, 5, 6], [0, 0, 1, 0], [5, 5, 6, 0], [0, 5, 0, 6], [0, 0, 3, 2], [0, 2, 0, 6], [3, 3, 0, 0]],
    "tekk": [[5, 6, 0, 0], [0, 5, 2, 6], [0, 3, 5, 6], [5, 2, 6, 0], [0, 0, 5, 6], [3, 0, 6, 0], [0, 6, 5, 6]],
    "ruhig": [[5, 2, 6, 0], [0, 5, 2, 6], [3, 5, 0, 6], [5, 6, 0, 2], [0, 2, 5, 3], [3, 0, 5, 6]],
    "beat": [[5, 6, 0, 0], [0, 5, 3, 6], [3, 0, 5, 6], [5, 2, 0, 6], [0, 0, 5, 3]]}
B_NICHT_BEI = ("Mediante", "Schluss höher")                 # Überraschungen, die selbst schon die Harmonie des letzten Drops verschieben
REIBUNG_MEHR = 0.04                                         # so viel mehr Reibung als die eigene Folge darf der B-Teil höchstens haben


def _reibung(p, muster, stufen):
    """Anteil der Melodie-Anschläge auf Vierteln, die über diesen Akkorden gegen den Bass oder gegen den Akkord reiben"""
    skala = p.get("skala") or "Moll"
    maske = _mel.maske_von(skala)
    q5, q4 = dict(p["spuren"][5]["p"]), p["spuren"][4]["p"]
    n = schlimm = 0
    for m in muster:
        mu = p["muster"][m]
        bass = _mel._bass_toene(mu["spuren"][4], mu["len"])
        for z in _extra._bogen.noten_von(p, m, "bogen")[0]:
            b = bass.get(z["p"] % mu["len"])
            if b is None or z["p"] % 4:
                continue
            for sh in stufen:
                n += 1
                d = (_mel.klingend(q5, _extra._bogen.ton(z, skala), sh, maske) - _mel.klingend(q4, b, sh, maske)) % 12
                schlimm += d in (1, 11)
    return schlimm / float(n) if n else 0.0


def _haengt(p, muster, schritte):
    """Anteil der Melodie-Töne, die über einen Akkordwechsel hinweg liegen bleiben"""
    n = h = 0
    for m in muster:
        for z in _extra._bogen.noten_von(p, m, "bogen")[0]:
            n += 1
            h += z["p"] // schritte != (z["p"] + min(z["d"], 16) - 1) // schritte
    return h / float(n) if n else 0.0


def _wo(p):
    """Welcher Teil bekommt das B? → (Teil, ab Takt) oder None. Ein langer Drop beginnt, wie man ihn kennt, und hebt dann ab."""
    teile = p.get("teile") or []
    drops = [i for i, t in enumerate(teile) if t.get("rolle") == "drop"]
    if not drops:
        return None
    i = drops[-1]
    T = int(teile[i].get("takte") or 0)
    if T >= 32 or len(drops) == 1:
        ab = T // 2 // 8 * 8
        return (i, ab) if ab >= 8 else None
    return (i, 0) if T >= 8 else None


def b_setzen(p, stil, saat):
    p.pop("b_teil", None)
    ak, skala = p.get("akkorde") or {}, p.get("skala") or "Moll"
    st = M.SKALEN.get(skala) or []
    wo = _wo(p)
    if ak.get("fest") or stil == "Dub" or len(st) != 7 or wo is None or p.get("ueberraschung") in B_NICHT_BEI:
        return None
    r = _random.Random(f"{stil}/{saat}/b-teil")
    muster = sorted({m for m, t in zip(p.get("kette") or [], p.get("kette_teil") or []) if t == wo[0]})
    n = max(1, int(ak.get("n", 1)))
    eigen = [int(x) for x in (ak.get("stufen") or [0])[:n]]
    schritte = int(ak.get("schritte", 16)) if len(set(eigen)) > 1 else 32
    if _haengt(p, muster, schritte) > 0.15:
        schritte = 64 if schritte == 32 and _haengt(p, muster, 64) <= 0.15 else 0
    if not schritte:
        return None
    grenze = _reibung(p, muster, sorted(set(eigen))) + REIBUNG_MEHR
    folgen = [list(f) for f in B_FOLGEN[_gruppe(stil)]]
    r.shuffle(folgen)
    for f in folgen:
        if any((st[(i + 4) % 7] - st[i]) % 12 != 7 for i in f):      # verminderte Akkorde klingen hier nur falsch
            continue
        stufen = [_mel._stufen_wert(skala, i) for i in f]
        if stufen == (eigen * 4)[:4] or _reibung(p, muster, sorted(set(stufen))) > grenze:
            continue
        p["b_teil"] = {"teil": wo[0], "ab": wo[1], "stufen": stufen, "schritte": schritte}
        return p["b_teil"]
    return None


def b_fuer(p, teil, takt):
    """Gilt in diesem Takt die andere Akkordfolge? → der Befehl für den Kern (n = 0: nein)"""
    b = p.get("b_teil")
    if not isinstance(b, dict) or teil is None or teil != b.get("teil") or takt < b.get("ab", 0):
        return {"c": "folge_b", "n": 0}
    return {"c": "folge_b", "n": 4, "st": int(b["schritte"]), "f": [int(x) for x in b["stufen"]]}


# ---------------------------------------------------------------------------------------------------------
# Alles zusammen, prüfen, anzeigen
# ---------------------------------------------------------------------------------------------------------
def setzen(p, stil=None, saat=None):
    stil, saat = stil or p.get("stil") or "Tekk", p.get("saat", 0) if saat is None else saat
    mo = _extra.motiv(p)
    p.pop("motiv", None)
    if mo:
        p["motiv"] = mo
    signatur_setzen(p, stil, saat)
    b_setzen(p, stil, saat)
    return p


def sauber(basis):
    """Geladene Angaben prüfen – was die falsche Form hat, fällt weg"""
    def zahlen(x, n=None):
        return isinstance(x, list) and (n is None or len(x) == n) and all(isinstance(v, int) and not isinstance(v, bool) and abs(v) <= 64 for v in x)
    mo = basis.pop("motiv", None)
    if isinstance(mo, dict) and all(zahlen(mo.get(k)) for k in "ekt") and 2 <= len(mo["e"]) == len(mo["k"]) == len(mo["t"]) <= 8 and all(0 <= e < 16 for e in mo["e"]):
        basis["motiv"] = {k: list(mo[k]) for k in "ekt"}
    if basis.get("signatur") not in SIGNATUREN:
        basis.pop("signatur", None)
    b = basis.pop("b_teil", None)
    if isinstance(b, dict) and zahlen(b.get("stufen"), 4) and zahlen([b.get("teil"), b.get("ab")]) and b.get("schritte") in (8, 16, 32, 64) and b["teil"] >= 0:
        basis["b_teil"] = {"teil": b["teil"], "ab": b["ab"], "stufen": [max(-24, min(24, x)) for x in b["stufen"]], "schritte": b["schritte"]}


def karte(p):
    """Für die Wurfkarte: [(Zeile, Text), …]"""
    raus = [("Signatur vor dem Drop", SIGNATUREN.get(p.get("signatur"), "–"))]
    b, teile = p.get("b_teil"), p.get("teile") or []
    if isinstance(b, dict) and b["teil"] < len(teile):
        noten = [M.NOTEN[(int(p.get("grundton", 0)) + x) % 12] for x in b["stufen"]]
        raus.append(("B-Teil", f"{teile[b['teil']].get('name', 'Drop')} ab Takt {b['ab'] + 1}: andere Akkorde ({' – '.join(noten)})"))
    else:
        raus.append(("B-Teil", "–"))
    return raus
