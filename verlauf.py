# -*- coding: utf-8 -*-
"""Der Melodie-Verlauf (ab 1.105): Die Melodie erzählt durch das ganze Lied, statt in jedem Drop denselben Bogen zu wiederholen.

Bis 1.104 gehörte zu jeder Variation genau ein Bogen über 8 oder 16 Takte. Lief sie 32 Takte, kam er viermal wörtlich; kehrte sie im
zweiten Drop zurück, wieder. Jetzt bekommt jeder Abschnitt der Lied-Kette seine eigene Folge von Bögen: Der Hook wird vorgestellt,
umspielt, gespiegelt, sequenziert, gedehnt oder von einem Gegengedanken beantwortet – und kehrt dazwischen immer wieder heim.

  Vorstellung  der Bogen, wie bogen.py ihn gebaut hat: am Anfang des ersten und des letzten Drops, dort erkennt man ihn
  Schmuck      derselbe Hook mit Wechselnoten in seinen Lücken
  Sequenz      der Kopf des Hooks steigt Takt für Takt eine Sprosse
  Spiegel      Frage umgekehrt, Antwort wie gewohnt
  Weite        der Anfang des Hooks halb so schnell
  Kontrast     ein Gegengedanke aus dem Rhythmus des Hooks, dann der Hook
  Reprise      der Hook kehrt zurück und steigt über sich hinaus
  Krönung      der höchste Bogen, ganz am Ende

Regeln: Nach jeder Verarbeitung kommt der Hook zurück · keine Verarbeitung zweimal, solange noch eine frisch ist · der letzte Drop
beginnt mit der Vorstellung und endet mit der Krönung · ruhige Teile fragen nur (sie enden offen).

p["verlauf"] = {"kette": die Lied-Kette, zu der er gehört · "plan": je Ketten-Eintrag [[ab Takt, Bogen], …] (−1 = der Bogen der Variation) ·
"boegen": [{m, art, n, s, zu}]}. Zweite Stimme und zweite Melodie haben zu jedem Bogen ihre eigene Linie (zweit["verlauf"], in den Extra-
Spuren „verlauf“). Die Regie schickt jeden Bogen kurz vor seinem Einsatz, der Kern übernimmt ihn am Phrasenende. Eigener Würfel, keine
Note der dreizehn Variationen ändert sich. Reine Rechnung – läuft unverändert in der Handy-Fassung."""
import difflib
import random as _random

import bogen as B
import melodie as _mel
import modell as M
try:
    import ohrwurm
except ImportError:                      # pragma: no cover
    ohrwurm = None

ARTEN = ("Vorstellung", "Schmuck", "Sequenz", "Spiegel", "Weite", "Kontrast", "Reprise", "Krönung")
KANDIDATEN = 4
GUT_AB = 0.72                             # so viele Punkte (ohrwurm.bogen_werte) braucht ein Bogen mindestens
# je Bogenlänge (4, 2 oder 1 Phrase) die Schritte wie in bogen.FORMEN; „offen“ statt „zu“ in den ruhigen Teilen macht _tabelle
FORMEN = {
    "Schmuck": {4: dict(gipfel=10, phrasen=[([], 0.95), ([("schmuck",), ("offen",)], 1.0), ([("schmuck",), ("rung", 1, 32, 64)], 1.06), ([("schmuck",), ("zu",)], 0.98)]),
                2: dict(gipfel=5, phrasen=[([("schmuck",), ("offen",)], 0.98), ([("rung", 1, 0, 32), ("schmuck",), ("zu",)], 1.05)]),
                1: dict(gipfel=2, phrasen=[([("schmuck",), ("zu",)], 1.0)])},
    "Sequenz": {4: dict(gipfel=9, phrasen=[([("stufen", (0, 0, 1, 1))], 0.95), ([("stufen", (1, 1, 2, 2)), ("offen",)], 1.02), ([("rung", 1, 0, 64)], 1.08), ([("zu",)], 0.98)]),
                2: dict(gipfel=3, phrasen=[([("stufen", (0, 1, 2, 1)), ("offen",)], 1.02), ([("zu",)], 1.02)]),
                1: dict(gipfel=2, phrasen=[([("stufen", (0, 1, 2, 0)), ("zu",)], 1.02)])},
    "Spiegel": {4: dict(gipfel=10, phrasen=[([("umkehr",)], 0.94), ([("offen",)], 0.98), ([("umkehr",), ("rung", 1, 0, 64)], 1.06), ([("zu",)], 1.0)]),
                2: dict(gipfel=5, phrasen=[([("umkehr",), ("offen",)], 0.98), ([("zu",)], 1.04)]),
                1: dict(gipfel=2, phrasen=[([("umkehr",), ("zu",)], 1.0)])},
    "Weite": {4: dict(gipfel=10, phrasen=[([("gross",)], 0.9), ([("gross",), ("rung", 1, 0, 64), ("offen",)], 0.96), ([("dicht",)], 1.05), ([("zu",)], 1.0)]),
              2: dict(gipfel=5, phrasen=[([("gross",), ("offen",)], 0.94), ([("rung", 1, 0, 32), ("zu",)], 1.04)]),
              1: dict(gipfel=2, phrasen=[([("gross",), ("zu",)], 0.95)])},
    "Kontrast": {4: dict(gipfel=10, phrasen=[([("gegen", 0)], 0.92), ([("gegen", 1), ("offen",)], 0.97), ([("rung", 1, 32, 64)], 1.05), ([("zu",)], 1.0)]),
                 2: dict(gipfel=5, phrasen=[([("gegen", 1), ("offen",)], 0.96), ([("rung", 1, 0, 32), ("zu",)], 1.03)]),
                 1: dict(gipfel=2, phrasen=[([("gegen", 0), ("zu",)], 0.95)])},
    "Reprise": {4: dict(gipfel=10, phrasen=[([], 0.97), ([("rung", "R", 32, 64), ("offen",)], 1.0), ([("rung", 1, 0, 64), ("dicht",)], 1.08), ([("zu",)], 1.0)]),
                2: dict(gipfel=5, phrasen=[([], 0.98), ([("rung", 1, 0, 48), ("zu",)], 1.05)]),
                1: dict(gipfel=2, phrasen=[([("zu",)], 1.0)])},
    "Krönung": {4: dict(gipfel=10, phrasen=[([("rung", 1, 0, 64)], 1.02), ([("dicht",), ("offen",)], 1.04), ([("rung", "R", 0, 32), ("rung", 1, 32, 64), ("schmuck",)], 1.12), ([("zu",)], 1.04)]),
                2: dict(gipfel=5, phrasen=[([("dicht",), ("offen",)], 1.02), ([("rung", 1, 0, 64), ("schmuck",), ("zu",)], 1.1)]),
                1: dict(gipfel=2, phrasen=[([("rung", 1, 0, 32), ("dicht",), ("zu",)], 1.08)])},
}
VERARBEITUNG = {      # Gewichte je Stil-Gruppe – was zum Genre passt
    "psy": dict(Schmuck=3, Sequenz=4, Spiegel=3, Weite=2, Kontrast=2), "tekk": dict(Schmuck=3, Sequenz=3, Spiegel=2, Weite=2, Kontrast=3),
    "ruhig": dict(Schmuck=2, Sequenz=2, Spiegel=3, Weite=4, Kontrast=3), "beat": dict(Schmuck=3, Sequenz=2, Spiegel=2, Weite=2, Kontrast=4)}
RUHIG = ("Ambient-Techno", "Downtempo", "Dub-Techno", "Synthwave", "Darkwave", "Dub")
PSY = ("Psytrance", "Dark Psy", "Psycore", "Hi-Tech", "Psy-Bounce")
BEAT = ("Hip-Hop", "Dubstep", "Glitch-Hop")


def _gruppe(stil):
    return "ruhig" if stil in RUHIG else "psy" if stil in PSY else "beat" if stil in BEAT else "tekk"


def _tabelle(art, klasse, K):
    t = FORMEN[art][K]
    if klasse == "drop":
        return t
    return dict(t, phrasen=[([x if x != ("zu",) else ("offen",) for x in s], f * 0.97) for s, f in t["phrasen"]])


def stuecke(T):
    """Einen Abschnitt von T Takten in Bögen teilen → [(ab Takt, Phrasen)] – die langen zuerst (der Kern zählt ab dem Einsatz des Musters)"""
    raus, ab = [], 0
    while T - ab >= 14:                                    # (14: die letzten zwei Takte gehören dem Aufbau oder der Wende)
        raus.append((ab, 4))
        ab += 16
    if T - ab >= 6:
        raus.append((ab, 2))
        ab += 8
    if T - ab >= 2:
        raus.append((ab, 1))
    return raus


def _abfolge(r, stil, wo):
    """wo: [(Klasse, letzter Drop?, erster Bogen des Abschnitts?)] je Bogen des Lieds → je Bogen seine Art"""
    gew = VERARBEITUNG[_gruppe(stil)]
    frisch, arten = [], []
    zuletzt = {"drop": None, "groove": None, "frage": None}
    drops = [i for i, w in enumerate(wo) if w[0] == "drop"]
    letzte = [i for i in drops if wo[i][1]]
    for i, (klasse, _, _) in enumerate(wo):
        vor = zuletzt[klasse]
        if vor is None or (letzte and i == letzte[0] and len(letzte) > 1):
            art = "Vorstellung"
        elif drops and i == drops[-1] and len(drops) > 2:
            art = "Krönung"
        elif vor in gew and klasse == "drop":              # nach jeder Verarbeitung kommt der Hook zurück
            art = "Reprise" if r.random() < 0.65 else "Vorstellung"
        else:
            if not frisch:
                frisch = list(gew)
            ks = [k for k in frisch if k != vor] or list(gew)
            art = r.choices(ks, [gew[k] for k in ks])[0]
            if art in frisch:
                frisch.remove(art)
        zuletzt[klasse] = art
        arten.append(art)
    return arten


def _phrase(p, m, skala, reibt):
    """Die Phrase der Variation und ihre Regeln (wie bogen.setzen) → (P, richten) oder None"""
    mu = p["muster"][m]
    P = B.phrase_lesen(mu, skala)
    if not P or len(P) < 2:
        return None
    bass = mu["spuren"][4]
    neben = {k for k in range(mu["len"]) if bass[k] and bass[k][0] < 110}
    bt, akk = _mel._bass_toene(bass, mu["len"]), _mel._akk_schritte(p)
    return P, (lambda noten: _mel.richten(noten, skala, neben, bt, reibt, akk))


def setzen(p, stil=None, saat=None):
    """Den Melodie-Verlauf zum fertigen Lied schreiben (nach bogen.setzen, vor zweit.setzen) → p["verlauf"] oder None"""
    p.pop("verlauf", None)
    stil, saat = stil or p.get("stil") or "Tekk", p.get("saat", 0) if saat is None else saat
    skala, b = p.get("skala") or "Moll", (p.get("bogen") or {}).get("muster") or {}
    kette, kn, kt, teile = p.get("kette") or [], p.get("kette_n") or [], p.get("kette_teil") or [], p.get("teile") or []
    if not b or not kette or len(kt) != len(kette):
        return None
    d = B.STIL.get(stil, B.STIL_SONST)
    drops = [i for i, t in enumerate(teile) if t.get("rolle") == "drop"]
    reibt, vorrat = _mel._reibt_fuer(p), {}
    wo, stellen = [], []
    plan = [[] for _ in kette]
    for i, m in enumerate(kette):
        if m in B.OHNE_BOGEN or str(m) not in b or (0 <= kt[i] < len(teile) and teile[kt[i]].get("ohne_melodie")):
            continue
        if m not in vorrat:
            vorrat[m] = _phrase(p, m, skala, reibt)
        if vorrat[m] is None:
            continue
        T = max(1, int(kn[i])) * max(1, int(round(p["muster"][m]["len"] / 16.0)))
        for j, (ab, K) in enumerate(stuecke(T)):
            wo.append((B.KLASSE.get(m, "groove"), bool(drops) and kt[i] == drops[-1], j == 0))
            stellen.append((i, m, ab, K))
    if not wo:
        return None
    arten = _abfolge(_random.Random(f"{stil}/{saat}/verlauf"), stil, wo)
    haupt = vorrat.get(2) or next(v for v in vorrat.values() if v)
    lead, boegen, schon = (p.get("melodie") or {}).get("art"), [], {}
    for nr, ((i, m, ab, K), (klasse, _, _), art) in enumerate(zip(stellen, wo, arten)):
        eigen = b[str(m)]
        if art == "Vorstellung" and eigen["n"] == 64 * K:
            plan[i].append([ab, -1])
            continue
        if art == "Vorstellung" and K == 1:                # (für vier Takte gibt es keine Form)
            art = "Reprise"
        P, richt = vorrat[m]
        for art in dict.fromkeys((art, "Schmuck", "Reprise") if art in VERARBEITUNG["psy"] else (art, "Reprise")):     # trägt eine Verarbeitung diesen Hook nicht, kommt die nächste
            beste = None
            for k in range(KANDIDATEN if ohrwurm is not None else 1):
                w = B._wuerfel(_random.Random(f"{stil}/{saat}/verlauf/{nr}/{k}"), k)
                w["nr"] = k
                # (passt der Bogen der Variation nicht in die Länge dieser Stelle, stellt sich der Hook in derselben Form neu vor)
                arc = B.bauen(P, p["bogen"].get("form") if art == "Vorstellung" else art, klasse, K, w, skala, d["atem"], d["dyn"], richt,
                              tab=None if art == "Vorstellung" else _tabelle(art, klasse, K))
                pt = ohrwurm.bogen_werte(arc, 64 * K, lead, haupt[0], klasse)["punkte"] if ohrwurm is not None else 1
                if beste is None or pt > beste[0] + 0.01:
                    beste = (pt, arc)
            if beste[0] >= GUT_AB and len(beste[1]) >= 4 * K:
                break
        s = B._schritte(beste[1], 64 * K, skala)
        _mel.decke(p, s, True)
        if len(s) < 2:
            plan[i].append([ab, -1])
            continue
        gleich = (m, 64 * K, str(sorted(s.items())))
        if gleich not in schon:
            schon[gleich] = len(boegen)
            boegen.append({"m": m, "art": art, "n": 64 * K, "s": s, "zu": M.melodie_pruefzahl(p["muster"][m])})
        plan[i].append([ab, schon[gleich]])
    p["verlauf"] = {"kette": [[int(m), int(n)] for m, n in zip(kette, kn)], "plan": plan, "boegen": boegen}
    return p["verlauf"]


def schatten(p, bg):
    """Das Projekt, wie es während dieses Bogens klingt (für zweite Stimme und zweite Melodie): derselbe Track, nur sein Bogen getauscht"""
    b = dict(p.get("bogen") or {})
    b["muster"] = dict(b.get("muster") or {}, **{str(bg["m"]): bg})
    return dict(p, bogen=b)


_zu = [None, None]


def zuordnung(p):
    """Zu jedem Eintrag der heutigen Kette seine Zeile im Plan (oder None). Baut jemand live eine Variation ein oder nimmt eine heraus,
    behalten die übrigen Abschnitte ihre Melodie – nur der neue spielt den Bogen seiner Variation."""
    v = p.get("verlauf")
    if not isinstance(v, dict):
        return None
    alt, neu = tuple(e[0] for e in v["kette"]), tuple(int(m) for m in p.get("kette") or [])
    if _zu[0] != (alt, neu):
        zu = [None] * len(neu)
        for x in difflib.SequenceMatcher(None, alt, neu, autojunk=False).get_matching_blocks():
            for i in range(x.size):
                zu[x.b + i] = x.a + i
        _zu[:] = [(alt, neu), zu]
    return _zu[1]


def gueltig(p):
    """Gibt es einen Verlauf, der zu wenigstens der halben Kette passt? (sonst ist es ein anderes Lied)"""
    zu = zuordnung(p)
    return bool(zu) and 2 * sum(x is not None for x in zu) >= len(zu)


def bogen_fuer(p, eintrag, takt):
    """Welcher Bogen klingt im Takt „takt“ dieses Ketten-Eintrags? → (Nummer, seit Takt); −1 = der Bogen der Variation"""
    if not gueltig(p) or not 0 <= eintrag < len(_zu[1]) or _zu[1][eintrag] is None:
        return -1, 0
    plan, nr, seit = p["verlauf"]["plan"], -1, 0
    for ab, n in plan[_zu[1][eintrag]] if _zu[1][eintrag] < len(plan) else []:
        if takt >= ab:
            nr, seit = n, ab
    if nr >= 0 and p["verlauf"]["boegen"][nr]["m"] != p["kette"][eintrag]:
        return -1, 0
    return nr, seit


def sauber(basis):
    """Geladene Angaben prüfen – was die falsche Form hat, fällt weg"""
    v = basis.pop("verlauf", None)
    if not isinstance(v, dict) or not all(isinstance(v.get(k), list) for k in ("kette", "plan", "boegen")):
        return
    boegen = []
    for x in v["boegen"][:64]:
        d = M._lang_sauber(x)
        if not d or not isinstance(x.get("m"), int) or not 0 <= x["m"] < M.NPAT:
            return                                         # (der Plan zählt sie ab)
        boegen.append(dict(d, m=x["m"], art=str(x.get("art", ""))[:16]))
    plan = [[[int(e[0]), int(e[1])] for e in (zeile if isinstance(zeile, list) else [])[:16]
             if isinstance(e, list) and len(e) == 2 and all(isinstance(y, int) for y in e) and -1 <= e[1] < len(boegen)] for zeile in v["plan"][:32]]
    if len(plan) == len(v["kette"][:32]) and all(isinstance(e, list) and len(e) == 2 and all(isinstance(y, int) for y in e) for e in v["kette"]):
        basis["verlauf"] = {"kette": [[int(y) for y in e] for e in v["kette"][:32]], "plan": plan, "boegen": boegen}


def karte(p):
    """Für die Wurfkarte: was die Melodie in jedem Liedteil macht → [(Teil, „Vorstellung → Sequenz“), …]"""
    if [e[0] for e in (p.get("verlauf") or {}).get("kette", [])] != list(p.get("kette") or [0]):
        return []
    v, teile, kt, raus = p["verlauf"], p.get("teile") or [], p.get("kette_teil") or [], {}
    for i, zeile in enumerate(v["plan"]):
        for _, nr in zeile:
            if i < len(kt) and kt[i] < len(teile):
                raus.setdefault(kt[i], []).append("Vorstellung" if nr < 0 else v["boegen"][nr]["art"])
    return [(str(teile[t].get("name", "Teil")), " → ".join(a)) for t, a in sorted(raus.items())]
