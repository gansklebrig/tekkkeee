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
    while _t(s0, skala) > tief - ABSTAND:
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


def regler(p, stil, art, r):
    """Der Klang der zweiten Stimme → Regler für den Kern (tm_zweit)"""
    q5, q6 = p["spuren"][5]["p"], p["spuren"][6]["p"]
    synth5, synth6 = float(q5.get("typ", 0)) >= 0.5, float(q6.get("typ", 0)) >= 0.5
    quelle = 6 if (synth5 and synth6 and art in ("Gegenstimme", "Bordun", "Umspielung")) else 5
    pan5 = float(q5.get("pan", 0))
    seite = -1.0 if pan5 > 0.01 else (1.0 if pan5 < -0.01 else r.choice([-1.0, 1.0]))
    d = {"quelle": quelle, "pan": round(0.3 * seite, 2), "okt": 0, "cut": -0.1 if quelle == 5 else 0.0, "hall": 0.08, "echo": 0.0, "frei": 1 if art == "Bordun" else 0,
         "welle": -1}
    if quelle == 6:
        d["okt"] = int(round(float(q5.get("oct", 0)) - float(q6.get("oct", 0))))
    elif synth5:
        # derselbe Synth, andere Welle: verwandt, aber nicht derselbe Klang (zum Dreieck – ab 1.46 – der Sinus: weich bleibt weich)
        d["welle"] = {0: 1, 1: 0, 2: 1, 3: 2}.get(int(float(q5.get("wave", 0))), -1)
    if art == "Antwort":
        d["echo"] = 0.2 if stil in ("Dub", "Dub-Techno") else 0.1
    if art in ("Bordun", "Gegenstimme"):
        d["hall"] = 0.12
    d["gain"] = schliff.zweit_pegel(p, stil, art, quelle, d["welle"]) if schliff is not None and hasattr(schliff, "zweit_pegel") else 0.5
    return d


def setzen(p, stil=None, saat=None):
    """Zu jeder Variation mit Melodie die Linie der zweiten Stimme schreiben – für „Kurz“ und für „Bögen“ (p["zweit"]).
    Ändert nichts anderes am Projekt."""
    stil = stil or p.get("stil") or "Tekk"
    saat = p.get("saat", 0) if saat is None else saat
    skala = p.get("skala") or "Moll"
    r = _random.Random(f"{stil}/{saat}/zweit")
    vorrat = [(a, g) for a, g in STIL.get(stil, STIL_SONST) if not (a == "Parallele" and stil in NIE_PARALLEL and stil != "Darkwave")]
    art = r.choices([a for a, _ in vorrat], [g for _, g in vorrat])[0]
    haupt = 2 if any(p["muster"][2]["spuren"][5]) else next((m for m in range(13) if any(p["muster"][m]["spuren"][5])), None)
    raus = {"art": art, "kurz": {}, "bogen": {}}
    if haupt is None:
        raus.update(regler(p, stil, art, r))
        p["zweit"] = raus
        return raus
    # trägt die gewürfelte Art beim Hook nichts (z. B. Antwort ohne Pausen), die nächste des Stils
    for a in [art] + [a for a, _ in sorted(vorrat, key=lambda x: -x[1]) if a != art] + ["Schatten"]:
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
    raus.update(regler(p, stil, art, r))
    p["zweit"] = raus
    return raus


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
