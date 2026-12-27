# -*- coding: utf-8 -*-
"""
Tekk-Maschine – Melodie-Engine (ab 1.29): Melodien, die einen Grund haben.

Messen: wie eine Melodie zu Bass, Akkord und Groove steht (ohne Ton, aus den Mustern – so, wie der Klang-Kern die Töne spielt).
"""
import collections

from modell import SKALEN, AUFBAU_VIER_AUS

# ---------------------------------------------------------------------------------------------------------
# Wie der Klang-Kern Töne verschiebt (engine.c: folge_ton) – in Python nachgebaut, damit Würfel und Messung dasselbe hören
# ---------------------------------------------------------------------------------------------------------
FOLGT_DIATONISCH = 3                    # „Akkord in der Leiter“: der Ton wandert Stufe für Stufe mit dem Akkord (bleibt Akkordton)


def maske_von(skala):
    return sum(1 << (s % 12) for s in (SKALEN.get(skala) or SKALEN["Moll"]))


def skala_ton(n, maske):
    """nächster Ton der Leiter abwärts (wie skala_ton im Kern)"""
    if maske <= 0:
        return n
    for d in range(12):
        if maske >> ((n - d) % 12) & 1:
            return n - d
    return n


def diatonisch(note, sh, maske):
    """Ton um den Akkord-Versatz sh verschieben – in Stufen der Leiter (wie folge_diatonisch im Kern): der Grundton des Akkords
    nimmt den Platz des Grundtons ein, Terz bleibt Terz, Quinte bleibt Quinte. Chromatische Nebennoten behalten ihren Abstand."""
    st = [i for i in range(12) if maske >> i & 1]
    n = len(st)
    if n < 5 or n >= 12:
        return skala_ton(note + sh, maske) if sh else note
    shm = sh % 12
    if shm not in st:
        return skala_ton(note + sh, maske) if sh else note
    ds = st.index(shm)
    okt_sh = (sh - shm) // 12
    nn = skala_ton(note, maske)
    rest = note - nn
    nm = nn % 12
    dn = st.index(nm)
    okt_n = (nn - nm) // 12
    d = dn + ds
    return (okt_n + okt_sh + d // n) * 12 + st[d % n] + rest


def klingend(spur_p, note, sh, maske):
    """welcher Ton (relativ zum Grundton) erklingt für diese Spur, wenn der Akkord um sh versetzt ist"""
    f = float(spur_p.get("folgt", 0))
    if f < 0.5:
        return note
    if f > 2.5:
        return diatonisch(note, sh, maske)
    if float(spur_p.get("typ", 0)) < 0.5:
        return note + (0 if f > 1.5 else sh)
    return skala_ton(note + sh, maske) if sh else note


def akkord_toene(sh, skala):
    """Tonklassen des Akkords auf dem Versatz sh (Dreiklang der Leiter auf dieser Stufe; liegt sh nicht in der Leiter: Moll/Dur)"""
    st = SKALEN.get(skala) or SKALEN["Moll"]
    shm = sh % 12
    if shm in st and len(st) >= 6:                      # ab sechs Tönen der Dreiklang über Leiter-Stufen (Ganzton: der übermäßige)
        i = st.index(shm)
        return {st[i], st[(i + 2) % len(st)], st[(i + 4) % len(st)]}
    if shm in st:                                       # Pentatonik: Grundton, die nächsten beiden Stufen darüber sind Terz/Quinte-artig
        i = st.index(shm)
        return {st[i], st[(i + 1) % len(st)], st[(i + 3) % len(st)]}
    return {shm, (shm + 3) % 12, (shm + 4) % 12, (shm + 7) % 12}


# ---------------------------------------------------------------------------------------------------------
# Messen
# ---------------------------------------------------------------------------------------------------------
def _durchlaeufe(p):
    """[(muster, globaler Schritt des Anfangs, Schritt seit Beginn dieses Ketten-Eintrags)] in der Reihenfolge der Lied-Kette"""
    k, raus = 0, []
    for m, n in zip(p.get("kette") or [], p.get("kette_n") or []):
        rel = 0
        for _ in range(max(1, int(n))):
            raus.append((m, k, rel))
            k += p["muster"][m]["len"]
            rel += p["muster"][m]["len"]
    return raus


def _okt_lage(sp):
    q = sp["p"]
    if float(q.get("typ", 0)) >= 0.5:
        return 36 + 12 * float(q.get("okt", 0)) + float(q.get("tune", 0))
    return float(q.get("grund", 60) or 60) + float(q.get("tune", 0))


def messen(p, nur=None):
    """Kennzahlen der Melodie (Spur 6, intern 5) gegen Bass und Akkord über die ganze Lied-Kette, so gespielt, wie der Kern sie hört.
      akkord_13     Anteil der Melodie-Anschläge auf Schlag 1 und 3, die Akkordtöne des klingenden Akkords sind
      akkord_betont dasselbe auf allen vier Vierteln
      reibung       Anteil der Anschläge auf einem Viertel, die gegen den klingenden Bass eine kleine Sekunde/große Septime bilden
      konsonanz     Anteil aller Anschläge ohne kleine Sekunde, große Septime oder Tritonus gegen den Bass
      groove        Anteil der Anschläge mit Bezug zum Groove: auf dem Achtel-Raster, in einer Sechzehntel-Kette, wo der Bass schweigt,
                    oder unisono mit einem Bass-Akzent
      wdh           Rhythmus-Wiederholung: Takt 2 greift den Rhythmus von Takt 1 auf (Jaccard der Einsätze)
      treue         Melodien der Variationen gehören zum Haupt-Motiv (gemeinsame Einsätze oder gemeinsame Tonschritt-Kette)
      schritte      Anteil der Tonschritte bis zu einer kleinen Terz (oder Oktave)
      register      Anteil der Anschläge, die weniger als eine Oktave über dem klingenden Bass liegen
      schluss       Anteil der Phrasen, deren letzter Ton ein Grundakkord-Ton ist
      begruendet    Anteil der Anschläge mit Grund: Akkordton, oder Durchgang/Wechselnote/Vorhalt auf einer unbetonten Stelle
      kollision     Anteil einzelner Noten auf einem ungeraden Sechzehntel, auf dem der Bass eine Nebennote spielt (Zufallstreffer)
      hook          Anteil der Variationen, in denen das Haupt-Motiv (aus dem vollen Teil) zu erkennen ist
      motiv         Anteil der Phrasen, in denen das Motiv wiederkehrt (Takt 3 = Takt 1 bzw. Takt 2 = Takt 1, Rhythmus und Töne)"""
    skala = p.get("skala") or "Moll"
    maske = maske_von(skala)
    ak = p.get("akkorde") or {}
    stufen, n_ak, st_ak = list(ak.get("stufen") or [0] * 8), max(1, int(ak.get("n", 1))), max(1, int(ak.get("schritte", 16)))
    sp5, sp4 = p["spuren"][5]["p"], p["spuren"][4]["p"]
    lage5, lage4 = _okt_lage(p["spuren"][5]), _okt_lage(p["spuren"][4])
    z = collections.Counter()
    gesehen = set()
    m2_ = p["muster"][2]
    ref_hook = {i: s for i, s in enumerate(m2_["spuren"][5][:(m2_.get("tlen") or [0] * 8)[5] or m2_["len"]]) if s} or None
    ref = None
    for m, k0, rel0 in _durchlaeufe(p):
        if nur is not None and m not in nur:
            continue
        mu = p["muster"][m]
        L_ = mu["len"]
        L5 = (mu.get("tlen") or [0] * 8)[5] or L_
        mel = {i: s for i, s in enumerate(mu["spuren"][5][:L5]) if s}
        if len(mel) < 2:
            continue
        bass = {i: s for i, s in enumerate(mu["spuren"][4][:L_]) if s}
        ab = rel0 % L5                                   # (eine längere Melodie-Spur läuft über mehrere Durchläufe des Musters)
        for i, s in sorted(mel.items()):
            if not ab <= i < ab + L_:
                continue
            k = k0 + i - ab
            sh = int(stufen[(k // st_ak) % n_ak]) if n_ak > 1 else int(stufen[0]) if stufen else 0
            ton = klingend(sp5, s[1], sh, maske)
            akk = akkord_toene(sh, skala)
            ib = i % L_
            vor = [j for j in bass if j <= ib and j + max(1, bass[j][2]) > ib] or [j for j in bass if j <= ib]
            if vor:
                jb = max(vor)
                bton = klingend(sp4, bass[jb][1], sh, maske)
            else:
                bton = sh
            iv = (ton - bton) % 12
            z["n"] += 1
            if i % 8 == 0:
                z["n13"] += 1
                z["akk13"] += ton % 12 in akk
            if i % 4 == 0:
                z["nbet"] += 1
                z["akkbet"] += ton % 12 in akk
                z["reib"] += iv in (1, 11)
            z["kons"] += iv not in (1, 11, 6)
            kette = (i - 1) in mel or (i + 1) in mel
            akzent = ib in bass and bass[ib][0] >= 110
            schweigt = ib not in bass
            z["groove"] += (i % 2 == 0) or kette or schweigt or akzent
            z["kollision"] += (i % 2 == 1) and not kette and not schweigt and not akzent
            # begründet: Akkordton – oder ein Durchgang/Wechselton (Schritt hin und Schritt weg) auf einer unbetonten Stelle
            ks_ = sorted(mel)
            j_ = ks_.index(i)
            nb = [klingend(sp5, mel[ks_[x]][1], sh, maske) for x in (j_ - 1, j_ + 1) if 0 <= x < len(ks_)]
            nach_ = klingend(sp5, mel[ks_[j_ + 1]][1], sh, maske) if j_ + 1 < len(ks_) else None
            durchgang = i % 4 != 0 and ((nach_ is not None and abs(nach_ - ton) <= 3) or (nb and all(abs(x - ton) <= 3 for x in nb)))
            z["begr"] += (ton % 12 in akk) or bool(durchgang)
            hoehe = lage5 + ton - (lage4 + bton)
            z["reg"] += hoehe < 12
        key = (m, ab)
        if key in gesehen:
            continue
        gesehen.add(key)
        z["muster"] += 1
        t1 = {i - ab for i in mel if ab <= i < ab + 16}
        t2 = {i - ab - 16 for i in mel if ab + 16 <= i < ab + 32}
        if ref_hook is not None:
            z["hook"] += _hook_da(mel, ref_hook) * 1.0
            z["hook_n"] += 1
        # kehrt das Motiv innerhalb der Phrase wieder? Ein späterer Takt greift Rhythmus und Töne von Takt 1 auf – gleich oder als
        # Sequenz (alle Töne um denselben Abstand verschoben)
        if ab == 0:
            b1 = {i: mel[i] for i in mel if i < 16}
            beste = None
            for t in range(1, L5 // 16):
                b2 = {i - 16 * t: mel[i] for i in mel if 16 * t <= i < 16 * (t + 1)}
                if len(b1) >= 2 and len(b2) >= 2:
                    gem = set(b1) & set(b2)
                    rh = len(gem) / len(set(b1) | set(b2))
                    abst = collections.Counter(b2[i][1] - b1[i][1] for i in gem)
                    ton = (abst.most_common(1)[0][1] / len(gem)) if gem else 0.0
                    beste = max(beste or 0, float(rh >= 0.5 and ton >= 0.5))
            if beste is not None:
                z["motiv"] += beste
                z["motiv_n"] += 1
        if t1 and t2:
            z["wdh"] += len(t1 & t2) / len(t1 | t2)
            z["wdh_n"] += 1
        ks = sorted(mel)
        no = [mel[i][1] for i in ks]
        iv_ = [abs(b - a) for a, b in zip(no, no[1:]) if b != a]
        z["schr"] += sum(1 for x in iv_ if x <= 3 or x == 12)
        z["schr_n"] += len(iv_)
        letzt = mel[ks[-1]][1]
        z["schluss"] += klingend(sp5, letzt, 0, maske) % 12 in akkord_toene(0, skala)
        if ref is None and m == 2 or (ref is None and len(mel) >= 3):
            ref = mel
    # Treue zum Haupt-Motiv (Voll, sonst die erste Melodie)
    ref = ref_hook or ref or {}
    ref_iv = _schrittketten(ref)
    tr, trn = 0.0, 0
    for m in {m for m, _, _ in _durchlaeufe(p)}:
        if nur is not None and m not in nur:
            continue
        mu = p["muster"][m]
        mel = {i: s for i, s in enumerate(mu["spuren"][5][:(mu.get("tlen") or [0] * 8)[5] or mu["len"]]) if s}
        if len(mel) < 3 or not ref:
            continue
        a, b = {i % 16 for i in mel}, {i % 16 for i in ref}
        gemeinsam = len(a & b) / len(a | b) >= 0.5 or bool(_schrittketten(mel) & ref_iv)
        tr += gemeinsam
        trn += 1

    def q(a, b):
        return z[a] / z[b] if z[b] else None
    return dict(akkord_13=q("akk13", "n13"), akkord_betont=q("akkbet", "nbet"), reibung=q("reib", "nbet"), konsonanz=q("kons", "n"),
                groove=q("groove", "n"), wdh=q("wdh", "wdh_n"), treue=tr / trn if trn else None, schritte=q("schr", "schr_n"),
                register=q("reg", "n"), schluss=q("schluss", "muster"), begruendet=q("begr", "n"), kollision=q("kollision", "n"),
                hook=q("hook", "hook_n"), motiv=q("motiv", "motiv_n"), anschlaege=z["n"])


def _hook_da(mel, ref):
    """Ist das Haupt-Motiv in dieser Melodie zu erkennen? Gleiche Einsätze (in einem Takt) und gleiche Tonschritte – auch versetzt
    oder in einer anderen Lage."""
    if not mel or not ref:
        return False
    a = {i % 16 for i in mel}
    b = {i % 16 for i in ref}
    rh = len(a & b) / len(a | b)
    ka, kb = _schrittketten(mel, 2), _schrittketten(ref, 2)
    iv = len(ka & kb) / max(1, min(len(ka), len(kb)))
    return rh >= 0.5 and iv >= 0.4 or iv >= 0.75


def _schrittketten(mel, laenge=3):
    no = [mel[i][1] for i in sorted(mel)]
    iv = [b - a for a, b in zip(no, no[1:])]
    return {tuple(iv[i:i + laenge]) for i in range(len(iv) - laenge + 1)}


# =========================================================================================================
# Die Melodie-Engine
#
# 1. Harmonischer Plan zuerst: Grundton und Akkordfolge stehen (der Bass folgt ihnen). Die Melodie wird relativ zum klingenden
#    Akkord geschrieben und wandert im Kern „in der Leiter“ mit (folgt = 3): Terz bleibt Terz, Quinte bleibt Quinte – so steht auf
#    jeder betonten Zählzeit ein Akkordton, egal welcher Akkord gerade liegt. Psy spielt oft über einem Orgelpunkt (Pedalton).
# 2. Ein Motiv aus der Bibliothek (Stufen relativ zur Tonart) – die Lead-Art des Stils formt daraus die Linie (Rolling-Arp mit
#    Gate, Acid-Riff mit Slides, Ruf mit Pitchbend, Oktav-Hook, Echo-Antwort, Stabs, Klettermotive, Hupen-Hook …).
# 3. Phrasen über vier Takte (die Melodie-Spur ist 64 Schritte lang und läuft über zwei Durchläufe des Musters): A B A C,
#    A A A B, Sequenz, Umkehrung – Takt 2 endet offen, Takt 4 kommt nach Hause.
# 4. Spannungsbogen über die Liedform: Hauptteil nur der Ruf, Drop mit dem ganzen Hook, Breakdown gehalten, Aufbau steigend,
#    Gipfel eine Lage höher oder dichter.
# 5. Jede Note hat einen Grund: auf den Vierteln Akkordtöne, dazwischen Durchgänge, Wechselnoten oder Vorhalte, die sich in
#    einem Schritt auflösen; chromatische Nebennoten (Dark Psy) lösen sich im Halbton auf. Was keinen Grund hat, rückt auf den
#    nächsten Akkordton. Über dem rollenden Psy-Bass sitzt keine einzelne Note auf einer Bass-Nebennote.
# =========================================================================================================
import re
import random as _random

MOLL = SKALEN["Moll"]


# ---- Schreibweise der Motive ----
# Je Sechzehntel ein Zeichen (Leerzeichen trennen, „|“ zählt nicht): Stufe 1 = Grundton … 8 = Oktave, 0 = Stufe unter dem Grundton,
# −2 = Quinte darunter; „.“ Pause, „-“ der Ton davor klingt weiter. Hinter der Stufe: „#“/„b“ ein Halbton höher/tiefer (bezogen
# auf natürliches Moll – chromatisch), „~“ gleitet hinein, „!“ Akzent, „*“ Wirbel.
_TOKEN = re.compile(r"^(-?\d+)([#b]?)([~!*]*)$")


def lesen(text):
    """Motiv-Text → Noten [pos, dauer, stufe (0 = Grundton), chrom, akzent, gleiten, wirbel]"""
    zeichen = [z for z in text.replace("|", " ").split() if z]
    noten = []
    for pos, z in enumerate(zeichen):
        if z == ".":
            continue
        if z == "-":
            if noten and noten[-1][0] + noten[-1][1] == pos:
                noten[-1][1] += 1
            continue
        m = _TOKEN.match(z)
        if not m:
            raise ValueError(f"Motiv: unbekanntes Zeichen {z!r}")
        st = int(m.group(1))
        chrom = {"#": 1, "b": -1, "": 0}[m.group(2)]
        noten.append([pos, 1, st - 1, chrom, "!" in m.group(3), "~" in m.group(3), 2 if "*" in m.group(3) else 1])
    return noten, len(zeichen)


class Motiv:
    def __init__(self, name, text, typ, quelle="eigen"):
        self.name, self.typ, self.quelle, self.text = name, typ, quelle, text
        self.noten, self.laenge = lesen(text)
        self.takte = max(1, self.laenge // 16)


def halbton(stufe, chrom, skala):
    """Stufe (+ chromatischer Halbton) → Halbtöne über dem Grundton in dieser Leiter. Chromatische Noten beziehen sich auf
    natürliches Moll (so klingt „4#“ in jeder Leiter als übermäßige Quarte); Leitern mit fünf Tönen nehmen den nächsten Leiterton."""
    st = SKALEN.get(skala) or MOLL
    if chrom:
        return (stufe // 7) * 12 + MOLL[stufe % 7] + chrom
    if len(st) == 7:
        return (stufe // len(st)) * 12 + st[stufe % len(st)]
    x = (stufe // 7) * 12 + MOLL[stufe % 7]
    # Die Kandidaten liegen um die Oktave von x herum – nicht in einem festen Bereich. Mit einem festen Bereich blieb der
    # gefundene Ton unter einer bestimmten Stufe stehen (bei „Ganzton“ ab Stufe −28 immer −36), und wer in einer Schleife
    # immer tiefer sucht, kam nie ans Ende: zweit._bordun drehte sich dort fest und die Maschine blieb stehen. Jede Leiter
    # spannt eine Oktave, also liegt der nächste Ton immer in der Oktave darunter, darin oder darüber.
    okt = x // 12
    kand = [o * 12 + t for o in range(okt - 1, okt + 2) for t in st]
    # Bei Gleichstand nimmt die Pentatonik den tieferen Ton (so war es immer; dort kommt kein Gleichstand vor). Sechs-Ton-Leitern
    # (Ganzton) nehmen den höheren: so wird aus Terz und Quinte 4 und 8 – der übermäßige Dreiklang, den auch akkord_toene liefert.
    hoch = len(st) == 6
    return min(kand, key=lambda k: (abs(k - x), (k < x) if hoch else (k > x)))


AKKORD_STUFEN = (0, 2, 4)


def ist_akkordton(stufe, chrom=0):
    return chrom == 0 and stufe % 7 in AKKORD_STUFEN


def naechster_akkordton(stufe, richtung=0):
    """die nächste Stufe, die zum Akkord gehört (bei Gleichstand: richtung > 0 aufwärts, sonst abwärts)"""
    kand = [o * 7 + a for o in range(-3, 4) for a in AKKORD_STUFEN]
    return min(kand, key=lambda k: (abs(k - stufe), (k < stufe) if richtung > 0 else (k > stufe)))


def leiter_akkord(k):
    """k-te Sprosse der Akkord-Leiter (0 = Grundton, 1 = Terz, 2 = Quinte, 3 = Oktave …) als Stufe"""
    return AKKORD_STUFEN[k % 3] + 7 * (k // 3)


def sprosse(stufe):
    """welche Sprosse der Akkord-Leiter (nächste darunter)"""
    o, r = divmod(stufe, 7)
    return o * 3 + max(i for i, a in enumerate(AKKORD_STUFEN) if a <= r)


# ---------------------------------------------------------------------------------------------------------
# Die Bibliothek: ausgearbeitete Motive je Familie – alle eigen (für die Tekk-Maschine geschrieben). Typ sagt, wofür ein Motiv
# taugt: riff (Sechzehntel-Figur) · hook (Achtel, singbar) · lang (lange Töne) · stab (kurz, mit Pausen) · chrom (chromatisch) ·
# zwitscher (Mikro-Motiv) · hypno (ein bis drei Töne) · hupe (Hupen-Hook) · glocke (luftig, für Glocken/Plucks) · arp (Akkord)
# ---------------------------------------------------------------------------------------------------------
_B = {
    "psy": [
        ("Rollende Anker", "riff", "1 . 8 . | 1 . 7 8 | 1 . 5 . | 1 . 6 5"),
        ("Kreisel", "riff", "1 3 5 3 | 1 3 5 3 | 1 3 5 8 | 7 5 3 2"),
        ("Gate-Treppe", "riff", "1 1 . 1 | 3 3 . 3 | 5 5 . 5 | 3 3 . 3"),
        ("Sog nach unten", "riff", "8 7 5 . | 8 7 5 . | 8 7 5 3 | 2 1 . ."),
        ("Phrygische Wende", "riff", "1 . 2 1 | . . 1 . | 1 . 2 1 | . . 5 ."),
        ("Offbeat-Stich", "riff", ". . 8 . | . . 8 . | . . 5 . | . . 7 8"),
        ("Wellenlauf", "riff", "1 2 3 5 | 3 2 1 . | 1 2 3 5 | 8 7 5 ."),
        ("Oktavpendel", "hook", "1 . 8 . | 1 . 8 . | 5 . 12 . | 3 . 10 ."),
        ("Hüpfer", "hook", "1 . 3 . | 5 . 3 . | 8 . 5 . | 3 . 1 ."),
        ("Spiegel", "hook", "3 . 5 . | 8 . 5 . | 3 . 1 . | -2 . 1 ."),
        ("Zwei-Takt-Frage", "hook", "5 . 5 . | 8 . 7 . | 5 . 5 . | 3 . 2 . | 1 . 1 . | 3 . 5 . | 8 . 7 . | 5 . . ."),
        ("Leiter hinauf", "hook", "1 . 2 . | 3 . 5 . | 8 . 7 . | 5 . 3 ."),
        ("Ruf und Echo", "lang", "8 - - - | - - 7 - | 5 - - - | . . . . | 3 - - - | - - 2 - | 1 - - - | . . . ."),
        ("Weiter Bogen", "lang", "5 - - - | - - - - | 8 - - - | - - 7 - | 5 - - - | - - 3 - | 1 - - - | - - - -"),
        ("Gate-Fläche", "lang", "1 - - - | - - - - | 3 - - - | - - - - | 5 - - - | - - - - | 3 - 2 - | - - - -"),
    ],
    "dark": [
        ("Kletterer", "chrom", "1 . 2 2# | 3 . 4 4# | 5 - . . | 8 . 7 5"),
        ("Stich und Pause", "stab", "1 . . . | . . 1# . | 1 . . . | . . . . | 5 . . . | . . 5# . | 5 . . . | 3 2 . ."),
        ("Tritonus-Schatten", "chrom", "1 . . . | . . 5b 5 | 8 . . . | . . 5b 5"),
        ("Fallende Chromatik", "chrom", "8 7 7b 6 | 5 . . . | . . . . | . . . . | 8 7 7b 6 | 5 4 4b 3 | . . . . | 1 . . ."),
        ("Stabs", "stab", "1 . 1 . | . . 1 . | 1 . . . | 5 . 6 5"),
        ("Dunkle Achse", "stab", "1 . . . | . . 2 1 | 1 . . . | . . 6 5"),
        ("Spinne", "stab", "1 2 1 0 | 1 . . . | 1 2 1 0 | 1 . 3 ."),
        ("Abgrund", "lang", "8 - - - | . . 7 6 | 5 - - - | . . . ."),
        ("Ruf aus dem Nebel", "lang", "5 - - - | - - - - | . . . . | . . 5b~ 5 | 1 - - - | - - - - | . . . . | . . 1#~ 1"),
        ("Tritonus-Ruf", "chrom", "1 - - - | - - 4# 5 | 1 - - - | - - 4# 5"),
        ("Halbton-Pendel", "stab", "1 . 1# 1 | . . 1 . | 5 . 5# 5 | . . 5 ."),
        ("Kriecher", "chrom", "1 1# 2 2# | 3 . . . | 3 3# 4 4# | 5 . . ."),
        ("Schleicher", "riff", ". . 8 . | . . 7 . | . . 6 . | . . 5 ."),
    ],
    "core": [
        ("Fernes Licht", "lang", "5 - - - | - - - - | 3 - - - | - - 2 - | 1 - - - | - - - - | -2 - - - | - - - -"),
        ("Sturz", "lang", "8 - - - | - - 7 - | 5 - - - | - - 4 - | 3 - - - | - - 2 - | 1 - - - | - - - -"),
        ("Aufschrei", "lang", "1 - - - | 3 - - - | 5 - - - | 8 - - - | - - - - | - - 7 - | 5 - - - | - - - -"),
        ("Trauerbogen", "lang", "3 - - - | - - 2 - | 1 - - - | -2 - - - | 1 - - - | - - 2 - | 3 - - - | - - - -"),
        ("Klage hoch", "lang", "10 - - - | - - 9 - | 8 - - - | - - 7 - | 5 - - - | - - - - | 8 - - - | - - - -"),
        ("Ostinato der Nacht", "hook", "1 . 3 . | 5 . 3 . | 1 . 3 . | 5 . 6 5"),
        ("Glockenturm", "hook", "8 . . . | 5 . . . | 3 . . . | 5 . . . | 8 . . . | 5 . . . | 3 . . . | 1 . . ."),
        ("Pfad", "hook", "1 - 2 - | 3 - - - | 5 - 4 - | 3 - - - | 1 - 2 - | 3 - 2 - | 1 - - - | - - - -"),
        ("Zwielicht", "lang", "5 - - - | - - 6 - | 5 - - - | - - 3 - | 1 - - - | - - 2 - | 3 - - - | - - - -"),
        ("Abstieg in Terzen", "hook", "10 - - - | 8 - - - | 5 - - - | 3 - - - | 8 - - - | 5 - - - | 3 - - - | 1 - - -"),
        ("Wächter", "lang", "1 - - - | - - - - | 1 - - - | - - 2 - | 3 - - - | - - - - | 5 - - - | - - - -"),
        ("Dämmerfall", "lang", "5 - - - | - - 4 - | 3 - - - | - - 2 - | 1 - - - | - - 0 - | 1 - - - | - - - -"),
    ],
    "hitech": [
        ("Zwitscher", "zwitscher", ". . 8 10 | . . . . | . . 8 10 | . . 12 ."),
        ("Doppelpiep", "zwitscher", "8* . . . | . . 5 8 | . . . . | 10* . . ."),
        ("Piepser", "zwitscher", ". . 12 . | 10 . . . | . . 12 . | 8 . . ."),
        ("Tropfen", "zwitscher", "8 . 5 . | . . 8* . | 3 . . . | . . 5 8"),
        ("Laser-Hüpfer", "zwitscher", "1 . 8 . | 1 . 8 . | 1 8 1 8 | 12 . . ."),
        ("Morse", "zwitscher", "5 5 . . | 5 5 . . | 8 8 . . | 5 . . ."),
        ("Kolibri", "zwitscher", "10 9 8 . | . . . . | 10 9 8 . | . . 5 ."),
        ("Sprungfeder", "zwitscher", "1 . 8 . | 12 . . . | 1 . 8 . | 10 . . ."),
        ("Funkenflug", "zwitscher", ". . 3 5 | 8 . . . | . . 5 8 | 10 . . ."),
        ("Glitzer", "zwitscher", "12* . . . | . . . . | 10 . 8 . | . . . ."),
        ("Kreisel klein", "zwitscher", "8 10 8 . | 5 . . . | 8 10 8 . | 3 . . ."),
    ],
    "techno": [
        ("Ein Ton", "hypno", "1 . . 1 | . . 1 . | . 1 . . | 1 . 1 ."),
        ("Zwei Töne", "hypno", "1 . . 5 | . . 1 . | . 5 . . | 1 . . ."),
        ("Terz-Puls", "hypno", "1 . 3 . | . 1 . 3 | . . 1 . | 3 . . ."),
        ("Quint-Kreis", "hypno", "1 . . . | 5 . . 1 | . . 5 . | . 8 . ."),
        ("Moll-Haken", "hypno", "1 . 1 3 | . . 1 . | 1 . 1 3 | . . 7 8"),
        ("Sekund-Reibung", "hypno", "1 . . 2 | 1 . . . | 1 . . 2 | 1 . . ."),
        ("Drei auf acht", "hypno", "1 . . 5 | . . 3 . | 1 . . 5 | . . 3 ."),
        ("Tiefer Puls", "hypno", "-2 . . 1 | . . -2 . | . 1 . . | -2 . 1 ."),
        ("Stufe", "hook", "1 . 1 . | 3 . 3 . | 5 . 5 . | 3 . 3 ."),
        ("Bogen", "hypno", "1 . . 3 | . . 5 . | . 3 . . | 1 . . ."),
    ],
    "acid": [
        ("Säure", "riff", "1! . 1 8~ | . 1 . 7~ | 1! . 1 5 | . 3~ 1 ."),
        ("Gleiter", "riff", "1! 1 3~ 1 | 5! . 1 . | 8~ 7 5 . | 3! . 2~ 1"),
        ("Gummiband", "riff", "1! . 8~ 1 | . 1 8~ 1 | . 1 . 5~ | 1 . 6 5"),
        ("Quietscher", "riff", "1! . . 1 | 3~ . 1 . | 5! . 3 1 | . 7~ 8 ."),
        ("Sprung-Säure", "riff", "1! 8 1 8 | 1! 5~ 3 1 | 1! 8 1 8 | 7~ 5 3 2"),
        ("Treiber", "riff", "1 1! . 1 | 1 . 3~ . | 1 1! . 1 | 5~ . 3 ."),
        ("Wurm", "riff", "1! 2~ 3 . | 5! . 3~ 2 | 1! . 0~ 1 | . 3 . ."),
        ("Pfeife", "riff", "8! . 8 7~ | 5 . 3 . | 1! . 1 . | 3~ 5 7~ 8"),
        ("Hacken", "riff", "1! . 1 . | 1! . 3~ . | 1! . 1 . | 8~ . 7 5"),
        ("Zwei-Takt-Säure", "riff", "1! . 1 8~ | 1 . 3 . | 5! . 3~ 1 | . 1 . . | 1! . 1 8~ | 1 . 3 . | 8! 7~ 5 3 | 2 1 . ."),
        ("Tropfende Säure", "riff", "8! 7~ 5 . | 3 . 1 . | 8! 7~ 5 . | 3~ 2 1 ."),
    ],
    "tekk": [
        ("Hupe", "hupe", ". . 1 - | . . 1 - | . . 1 - | . . 3 -"),
        ("Hupe hoch", "hupe", ". . 8 - | . . 8 - | . . 7 - | . . 5 -"),
        ("Doppelhupe", "hupe", ". . 5 5 | . . 5 5 | . . 3 3 | . . 1 1"),
        ("Rave-Fanfare", "hook", "1 - . 1 | . 1 . . | 3 - . 3 | . 3 . 5"),
        ("Ohrwurm", "hook", "5 . 5 . | 3 . 1 . | 3 . 3 . | 5 - - - | 5 . 5 . | 8 . 7 . | 5 . 3 . | 1 - - -"),
        ("Treppe", "hook", "1 . 3 . | 5 . 8 . | 8 . 7 . | 5 . 3 ."),
        ("Galopp-Hook", "hook", "1 . . 1 | . . 3 . | 5 . . 5 | . . 3 ."),
        ("Schunkler", "hook", "8 . 5 . | 8 . 5 . | 5 . 6 5 | 3 . . ."),
        ("Fahnen", "hook", "1 - - 3 | - - 5 - | 3 - - 1 | - - -2 -"),
        ("Kinderlied", "hook", "3 . 3 4 | 5 . 5 4 | 3 . 3 2 | 1 . . ."),
        ("Säge", "hupe", "1 1 . 1 | 1 . 1 . | 8 8 . 8 | 8 . 7 5"),
        ("Stampfer", "hupe", "5 . 5 . | 5 . 5 . | 3 . 3 . | 1 . 3 ."),
    ],
    "ambient": [
        ("Atem", "lang", "5 - - - | - - - - | 3 - - - | - - 2 - | 1 - - - | - - - - | - - - - | - - - -"),
        ("Morgen", "lang", "1 - - - | 3 - - - | 5 - - - | - - 6 - | 5 - - - | - - - - | 3 - - - | - - - -"),
        ("Wiegen", "hook", "3 - - 2 | 1 - - - | 3 - - 2 | 1 - - - | 5 - - 4 | 3 - - - | 3 - - 2 | 1 - - -"),
        ("Glasperlen", "glocke", "8 . . . | . . 5 . | . . . . | 3 . . . | . . 5 . | . . . . | 8 . . . | . . . ."),
        ("Tropfstein", "glocke", ". . 12 . | . . . . | . . 10 . | . . . . | . . 8 . | . . . . | . . 5 . | . . . ."),
        ("Schweben", "lang", "3 - - - | - - - - | - - - - | - - 2 - | 1 - - - | - - - - | - - - - | - - - -"),
        ("Sehnsucht", "lang", "5 - - - | - - 6 - | 5 - - - | 3 - - - | 1 - - - | - - 2 - | 3 - - - | - - - -"),
        ("Spieluhr", "glocke", "1 . 3 . | 5 . 8 . | 5 . 3 . | 5 . . ."),
        ("Wellengang", "hook", "1 - 2 - | 3 - - - | 5 - 4 - | 3 - - - | 1 - 2 - | 3 - 2 - | 1 - - - | - - - -"),
        ("Nebelhorn", "lang", "1 - - - | - - - - | - - - - | - - - - | 5 - - - | - - - - | 3 - - - | - - - -"),
        ("Lichtung", "lang", "8 - - - | - - 7 - | 5 - - - | - - - - | 3 - - - | - - 2 - | 3 - - - | - - - -"),
        ("Sternbild", "glocke", ". . 5 . | 8 . . . | . . 10 . | 8 . . . | . . 5 . | 3 . . . | . . 5 . | . . . ."),
    ],
    "dub": [
        ("Ruf der Melodica", "hook", "5 - - 5 | - - 3 - | 1 - - - | . . . . | . . . . | . . . . | . . . . | . . . ."),
        ("Antwort im Hall", "hook", "3 - - 2 | 1 - - - | 3 - 5 - | . . . . | . . . . | . . . . | . . . . | . . . ."),
        ("Seufzer", "lang", "8 - - - | - - 7 - | 5 - - 3 | - - - - | . . . . | . . . . | . . . . | . . . ."),
        ("Wanderer", "hook", "1 - 3 - | 5 - - - | 3 - 1 - | . . . . | . . . . | . . . . | . . . . | . . . ."),
        ("Sonnenseite", "hook", ". . 5 - | 8 - - - | . . 7 - | 5 - - - | . . . . | . . . . | . . . . | . . . ."),
        ("Riddim-Pfiff", "hook", "1 . 1 . | 3 - - - | . . . . | . . . . | 1 . 1 . | -2 - - - | . . . . | . . . ."),
        ("Klage am Hafen", "lang", "5 - - - | - - 4 - | 3 - - - | . . . . | . . . . | . . 2 - | 1 - - - | . . . ."),
        ("Offbeat-Melodie", "hook", ". . 1 - | . . 3 - | . . 5 - | . . 3 - | . . . . | . . . . | . . . . | . . . ."),
        ("Echo-Sprung", "hook", "8 - - - | 5 - - - | 3 - 5 - | . . . . | . . . . | . . . . | 3 - - - | 1 - - -"),
        ("Rocksteady", "hook", "3 . 3 . | 5 - 3 - | 1 - - - | . . . . | . . . . | . . . . | . . . . | . . . ."),
        ("Bass-Echo", "hook", "1 - - - | 3 - - - | 5 - 3 - | . . . . | . . . . | . . 3 - | 1 - - - | . . . ."),
    ],
    "welle": [
        ("Nachtfahrt", "hook", "5 - - - | 3 - - - | 1 - - - | 3 - 5 - | 8 - - - | - - 7 - | 5 - - - | - - - -"),
        ("Neon", "hook", "1 . 1 . | 3 . 5 - | - - 5 . | 3 . 1 ."),
        ("Kassette", "hook", "8 - 7 - | 5 - - - | 3 - 5 - | 1 - - - | 8 - 7 - | 5 - - - | 3 - 2 - | 1 - - -"),
        ("Horizont", "lang", "3 - - - | - - - - | 5 - - - | - - 4 - | 3 - - - | - - 2 - | 1 - - - | - - - -"),
        ("Klage", "lang", "5 - - - | - - 4 - | 3 - - - | - - 2 - | 1 - - - | - - 0 - | 1 - - - | - - - -"),
        ("Fallende Nacht", "lang", "8 - - - | - - 7 - | 5 - - - | - - - - | 3 - - - | - - 2 - | 1 - - - | - - - -"),
        ("Kaltes Licht", "arp", "1 . 5 . | 8 . 5 . | 1 . 5 . | 8 . 5 ."),
        ("Uhrwerk", "arp", "1 . 3 . | 5 . 3 . | 1 . 3 . | 5 . 8 ."),
        ("Spiegelsaal", "arp", "8 . 5 . | 3 . 5 . | 8 . 5 . | 3 . 1 ."),
        ("Sehnsucht 84", "hook", "3 - 2 - | 1 - - - | 3 - 5 - | 5 - - - | 5 - 6 - | 5 - - - | 3 - 2 - | 1 - - -"),
        ("Gewitter", "lang", "1 - - - | - - - - | 3 - - - | - - - - | 5 - - - | - - 4 - | 3 - - - | - - - -"),
        ("Laufband", "arp", "1 3 5 8 | 5 3 1 3 | 5 8 10 8 | 5 3 5 8"),
    ],
    "hiphop": [
        ("Kiste", "hook", "5 . . 3 | . . 1 . | 3 . . 1 | . . -2 ."),
        ("Staub", "hook", "1 - - 3 | - - 5 - | 3 - - - | . . . ."),
        ("Rhodes-Gang", "hook", "3 - - - | - - 2 - | 1 - - - | - - -2 -"),
        ("Glocke", "glocke", "8 . 5 . | 3 . 5 . | 8 . 5 . | 3 . 1 ."),
        ("Glocke hoch", "glocke", "5 . . 8 | . . 5 . | 3 . . 5 | . . 3 ."),
        ("Glocke tief", "glocke", "1 . 3 . | 5 . . . | 1 . 3 . | 1 . 0 1"),
        ("Chip", "arp", "1 3 5 8 | 1 3 5 8 | 1 3 5 8 | 7 5 3 2"),
        ("Chip hoch", "arp", "8 . 5 3 | 8 . 5 3 | 10 . 8 5 | 3 . 2 ."),
        ("Loop-Seufzer", "hook", "8 - 7 - | 5 - - - | . . . . | . . . ."),
        ("Sample-Haken", "hook", "1 . 1 3 | . 5 . 3 | 1 . . . | . . . ."),
        ("Nachtzug", "hook", "5 - - - | 3 - - - | 1 - - - | - - 2 3"),
        ("Hüpfball", "riff", "1 . 8 . | . 5 . . | 1 . 8 . | . 3 . ."),
    ],
}
# ---- Neue Haken (ab 1.59): je Familie ein Dutzend wirklich verschiedene Rhythmus-Gestalten ----
# Gemessen (werkzeug/vielfalt.py) lag die Ähnlichkeit zweier Würfe nicht am Hook-Rhythmus (33 verschiedene in 40 Würfen),
# sondern daran, dass jede Melodie auf der Eins und auf dem Grundton begann. Trotzdem war der Vorrat an Rhythmus-Gestalten
# klein: fast alle Motive setzten auf der Eins ein und füllten gleichmäßige Achtel oder Viertel. Die neuen Haken bringen die
# Gestalten mit, die fehlten – Dreier-Gruppen (3-3-2), Auftakt, punktiert, nur Offbeat, Pochen auf einem Ton, Pendel aus zwei
# Tönen über acht Takte, Lücke in der Mitte, Bindung über die Taktgrenze, wachsende Dichte, spiegelbildlicher Rhythmus.
_B_NEU = {
    "psy": [
        ("Drei-drei-zwei", "riff", "1 . . 5 | . . 1 . | 3 . . 5 | . . 1 ."),
        ("Auftakt-Anker", "hook", ". . . 5 | 1 - - . | . . . 3 | 1 - - ."),
        ("Punktierter Sog", "riff", "8 - - 7 | 5 - - . | 3 - - 2 | 1 - - ."),
        ("Nur das Und", "riff", ". . 1 . | . . 5 . | . . 3 . | . . 1 ."),
        ("Pochen", "hypno", "1 . 1 1 | . 1 . . | 1 . 1 1 | . 1 . ."),
        ("Pendel aus zwei", "hypno", "1 - - - | 5 - - - | 1 - - - | 5 - - - | 1 - - - | 5 - - - | 1 - - - | - - - -"),
        ("Loch in der Mitte", "hook", "1 . 3 5 | 3 . 1 . | . . . . | . . . . | 1 . 3 5 | 8 . 5 . | 3 . 2 . | 1 . . ."),
        ("Bindung", "riff", ". . . 5 | - - 1 . | . . . 3 | - - 1 ."),
        ("Wachsende Dichte", "riff", "1 . . . | 1 . 3 . | 1 3 5 . | 1 3 5 8"),
        ("Spiegelrhythmus", "hook", "1 . 3 . | . 5 . . | . . 5 . | . 3 . 1"),
        ("Zwei kurz eine lang", "hook", "1 1 5 - | - - . . | 3 3 8 - | - - . ."),
        ("Später Einsatz", "lang", ". . . . | . . 5 - | - - - - | - - . . | . . . . | . . 1 - | - - - - | - - . ."),
        ("Hinkender Anker", "riff", "1 . 1 . | . 1 . 1 | . . 1 . | 5 . . ."),
    ],
    "dark": [
        ("Drei-drei-zwei dunkel", "stab", "1 . . 5b | . . 1 . | 4# . . 5 | . . 1 ."),
        ("Auftakt aus dem Keller", "stab", ". . . -2 | 1 - - . | . . . -4 | 1 - - ."),
        ("Punktierter Schatten", "chrom", "5 - - 4# | 4 - - . | 3 - - 2 | 1 - - ."),
        ("Nur das Und", "stab", ". . 1 . | . . 4# . | . . 5 . | . . 1 ."),
        ("Pochen im Dunkeln", "hypno", "1 . 1 1 | . 1 . . | 1 . 1 1 | . 1 . ."),
        ("Zwei Töne acht Takte", "hypno", "1 - - - | - - - - | 2b - - - | - - - - | 1 - - - | - - - - | 2b - - - | - - - -"),
        ("Loch vor dem Fall", "stab", "1 . 1 . | 5b . . . | . . . . | . . . . | 1 . 1 . | 5 . 4# . | 3 . 2b . | 1 . . ."),
        ("Bindung über die Eins", "chrom", ". . . 4# | - - 5 . | . . . 2b | - - 1 ."),
        ("Verdichtung", "stab", "1 . . . | 1 . 2b . | 1 2b 3 . | 1 2b 3 4#"),
        ("Spiegel im Nebel", "stab", "1 . 5b . | . 5 . . | . . 5 . | . 5b . 1"),
        ("Zwei kurz eine lange", "stab", "1 1 5b - | - - . . | 1 1 5 - | - - . ."),
        ("Fernruf", "lang", ". . . . | . . 5 - | - - - - | - - . . | . . . . | . . 1 - | - - - - | - - . ."),
        ("Gegenzeit", "stab", ". 1 . . | . 5b . . | . 1 . . | . 4# . ."),
        ("Herzschlag", "stab", "1 1 . . | . . . . | 1 1 . . | . . 5b ."),
        # (Dark Psy kannte bis 1.58 nur drei lange und keinen einzigen singbaren Haken – „Ruf“ und „Rolling-Arp“ hatten darum
        #  nur drei Motive zur Wahl; diese acht füllen die Lücke, ohne dem Stil sein Finsteres zu nehmen)
        ("Nebelbogen", "lang", "5 - - - | - - - - | 4# - - - | - - - - | 5 - - - | - - - - | 1 - - - | - - - -"),
        ("Aus der Tiefe", "lang", "-2 - - - | - - - - | 1 - - - | - - - - | 3 - - - | - - 2b - | 1 - - - | - - - -"),
        ("Letzter Atem", "lang", "8 - - - | - - - - | - - 7b - | 5 - - - | - - - - | - - 4# - | 5 - - - | - - - -"),
        ("Hohler Ruf", "lang", "1 - - - | - - - - | . . . . | . . 5b~ 5 | 8 - - - | - - - - | . . . . | . . . ."),
        ("Finsterer Haken", "hook", "1 . 1 . | 5b . 5 . | 1 . 1 . | 4# . 3 ."),
        ("Krähenruf", "hook", "8 . 5 . | 4# . 5 . | 8 . 5 . | 3 . 1 ."),
        ("Schaukel im Dunkeln", "hook", "1 - 2b - | 3 - - - | 1 - 2b - | 5b - - - | 1 - 2b - | 3 - 4# - | 5 - - - | 1 - - -"),
        ("Dunkle Terzen", "hook", "5 . 3 . | 1 . 3 . | 5 . 3 . | 2b . 1 ."),
    ],
    "core": [
        ("Drei-drei-zwei weit", "hook", "1 - - 5 | - - 3 - | 8 - - 5 | - - 1 -"),
        ("Auftakt zur Klage", "lang", ". . . 5 | 8 - - - | - - - - | - - 7 - | . . . 5 | 3 - - - | - - 2 - | 1 - - -"),
        ("Punktierter Sturz", "lang", "10 - - 8 | - - - - | 5 - - 3 | - - - - | 8 - - 5 | - - - - | 3 - - 1 | - - - -"),
        ("Nur das Und", "hook", ". . 1 . | . . 5 . | . . 8 . | . . 5 ."),
        ("Pochen der Raserei", "hypno", "1 . 1 1 | . 1 . . | 1 . 1 1 | . 1 . ."),
        ("Pendel am Abgrund", "hypno", "5 - - - | - - - - | 3 - - - | - - - - | 5 - - - | - - - - | 3 - - - | - - - -"),
        ("Loch in der Klage", "lang", "8 - - - | - - 7 - | . . . . | . . . . | 5 - - - | - - 3 - | 2 - - - | 1 - - -"),
        ("Bindung ins Leere", "hook", ". . . 8 | - - 5 . | . . . 3 | - - 1 ."),
        ("Verdichtung zum Gipfel", "hook", "1 - - - | 1 - 3 - | 1 3 5 - | 1 3 5 8"),
        ("Spiegel der Nacht", "hook", "1 . 5 . | . 8 . . | . . 8 . | . 5 . 1"),
        ("Zwei kurz eine lange", "hook", "5 5 8 - | - - . . | 3 3 5 - | - - . ."),
        ("Später Aufschrei", "lang", ". . . . | . . . . | 10 - - - | - - - - | - - 8 - | 5 - - - | - - 3 - | 1 - - -"),
        ("Atemzug", "lang", "5 - - - | - - - - | - - - - | . . . . | 3 - - - | - - - - | 1 - - - | . . . ."),
    ],
    "hitech": [
        ("Drei-drei-zwei klein", "zwitscher", "8 . . 12 | . . 8 . | 10 . . 12 | . . 8 ."),
        ("Auftakt-Piep", "zwitscher", ". . . 5 | 8* . . . | . . . 3 | 8* . . ."),
        ("Punktiertes Flirren", "zwitscher", "12 - - 10 | 8 - - . | 10 - - 8 | 5 - - ."),
        ("Nur das Und", "zwitscher", ". . 8 . | . . 10 . | . . 12 . | . . 8 ."),
        ("Pochen schnell", "zwitscher", "8 . 8 8 | . 8 . . | 8 . 8 8 | . 8 . ."),
        ("Pendel klein", "zwitscher", "8 . . . | 10 . . . | 8 . . . | 10 . . ."),
        ("Loch im Funkeln", "zwitscher", "8 10 12 . | 10 . 8 . | . . . . | . . . . | 8 10 12 . | 15 . 12 . | 10 . 9 . | 8 . . ."),
        ("Bindung klein", "zwitscher", ". . . 10 | - - 8 . | . . . 12 | - - 8 ."),
        ("Verdichtung klein", "zwitscher", "8 . . . | 8 . 10 . | 8 10 12 . | 8 10 12 15"),
        ("Spiegel klein", "zwitscher", "8 . 10 . | . 12 . . | . . 12 . | . 10 . 8"),
        ("Zwei kurz eine lang", "zwitscher", "8 8 12 - | - - . . | 10 10 15 - | - - . ."),
        ("Später Funke", "zwitscher", ". . . . | . . 12* . | . . . . | . . 8 ."),
    ],
    "techno": [
        ("Drei-drei-zwei hypno", "hypno", "1 . . 5 | . . 1 . | 1 . . 5 | . . 1 ."),
        ("Auftakt-Puls", "hypno", ". . . 5 | 1 - - . | . . . 5 | 1 - - ."),
        ("Punktierter Puls", "hypno", "5 - - 3 | 1 - - . | 5 - - 3 | 1 - - ."),
        ("Nur das Und", "hypno", ". . 1 . | . . 1 . | . . 5 . | . . 1 ."),
        ("Pochen", "hypno", "1 . 1 1 | . 1 . . | 1 . 1 1 | . 1 . ."),
        ("Pendel acht Takte", "hypno", "1 - - - | - - - - | 2 - - - | - - - - | 1 - - - | - - - - | 2 - - - | - - - -"),
        ("Loch in der Schleife", "hypno", "1 . . 5 | . . 1 . | . . . . | . . . . | 1 . . 5 | . . 3 . | 2 . . . | 1 . . ."),
        ("Bindung", "hypno", ". . . 3 | - - 1 . | . . . 5 | - - 1 ."),
        ("Verdichtung", "hypno", "1 . . . | 1 . 1 . | 1 1 1 . | 1 1 1 1"),
        ("Spiegel", "hypno", "1 . 3 . | . 5 . . | . . 5 . | . 3 . 1"),
        ("Zwei kurz eine lange", "hook", "1 1 5 - | - - . . | 1 1 3 - | - - . ."),
        ("Später Ton", "hypno", ". . . . | . . 1 - | - - - - | - - . . | . . . . | . . 5 - | - - - - | - - . ."),
    ],
    "acid": [
        ("Drei-drei-zwei sauer", "riff", "1! . . 5 | . . 1~ . | 3 . . 5 | . . 1~ ."),
        ("Auftakt-Säure", "riff", ". . . 5~ | 1! - - . | . . . 3~ | 1! - - ."),
        ("Punktierte Säure", "riff", "8! - - 7~ | 5 - - . | 3! - - 2~ | 1 - - ."),
        ("Nur das Und", "riff", ". . 1! . | . . 5~ . | . . 3! . | . . 1~ ."),
        ("Pochen sauer", "riff", "1! . 1 1 | . 1~ . . | 1! . 1 1 | . 1~ . ."),
        ("Pendel sauer", "riff", "1! - - - | 8~ - - - | 1! - - - | 8~ - - -"),
        ("Loch in der Linie", "riff", "1! . 3 5 | 3~ . 1 . | . . . . | . . . . | 1! . 3 5 | 8~ . 5 . | 3 . 2 . | 1 . . ."),
        ("Bindung sauer", "riff", ". . . 5~ | - - 1! . | . . . 3~ | - - 1! ."),
        ("Verdichtung sauer", "riff", "1! . . . | 1 . 3~ . | 1 3 5~ . | 1 3 5 8~"),
        ("Spiegel sauer", "riff", "1! . 3 . | . 5~ . . | . . 5 . | . 3~ . 1"),
        ("Zwei kurz eine lange", "riff", "1! 1 5~ - | - - . . | 3! 3 8~ - | - - . ."),
        ("Spätes Quietschen", "riff", ". . . . | . . 8! - | - 7~ 5 . | . . . ."),
    ],
    "tekk": [
        ("Drei-drei-zwei Hupe", "hupe", "1 . . 5 | . . 1 . | 3 . . 5 | . . 1 ."),
        ("Auftakt-Fanfare", "hook", ". . . 5 | 8 - - . | . . . 3 | 5 - - ."),
        ("Punktierte Hupe", "hupe", "5 - - 3 | 1 - - . | 8 - - 7 | 5 - - ."),
        ("Nur das Und", "hupe", ". . 1 . | . . 5 . | . . 8 . | . . 5 ."),
        ("Pochen", "hupe", "1 . 1 1 | . 1 . . | 1 . 1 1 | . 1 . ."),
        ("Pendel", "hupe", "5 - - - | 8 - - - | 5 - - - | 8 - - -"),
        ("Loch vor dem Knall", "hook", "1 . 3 5 | 3 . 1 . | . . . . | . . . . | 1 . 3 5 | 8 . 5 . | 3 . 2 . | 1 . . ."),
        ("Bindung", "hook", ". . . 5 | - - 1 . | . . . 3 | - - 1 ."),
        ("Verdichtung", "hook", "1 . . . | 1 . 3 . | 1 3 5 . | 1 3 5 8"),
        ("Spiegel", "hook", "1 . 3 . | . 5 . . | . . 5 . | . 3 . 1"),
        ("Zwei kurz eine lange", "hook", "1 1 5 - | - - . . | 3 3 8 - | - - . ."),
        ("Später Ruf", "hook", ". . . . | . . 8 - | - - 5 . | . . . ."),
    ],
    "ambient": [
        ("Drei-drei-zwei weich", "hook", "1 - - 5 | - - 3 - | 5 - - 8 | - - 5 -"),
        ("Auftakt-Atem", "lang", ". . . 3 | 5 - - - | - - - - | - - - - | . . . 2 | 1 - - - | - - - - | - - - -"),
        ("Punktierte Weite", "lang", "8 - - 7 | - - - - | 5 - - 3 | - - - - | 5 - - 4 | - - - - | 3 - - 1 | - - - -"),
        ("Nur das Und", "glocke", ". . 5 . | . . 8 . | . . 10 . | . . 8 ."),
        ("Pochen weich", "glocke", "5 . 5 5 | . 5 . . | 5 . 5 5 | . 5 . ."),
        ("Pendel acht Takte", "lang", "5 - - - | - - - - | 6 - - - | - - - - | 5 - - - | - - - - | 6 - - - | - - - -"),
        ("Loch in der Lichtung", "lang", "5 - - - | - - 3 - | . . . . | . . . . | 3 - - - | - - 2 - | 1 - - - | - - - -"),
        ("Bindung", "glocke", ". . . 8 | - - 5 . | . . . 10 | - - 5 ."),
        ("Verdichtung weich", "glocke", "5 . . . | 5 . 8 . | 5 8 10 . | 5 8 10 12"),
        ("Spiegel", "glocke", "5 . 8 . | . 10 . . | . . 10 . | . 8 . 5"),
        ("Zwei kurz eine lange", "hook", "3 3 5 - | - - . . | 1 1 3 - | - - . ."),
        ("Später Tropfen", "glocke", ". . . . | . . . . | . . 10 . | . . . . | . . . . | . . . . | . . 5 . | . . . ."),
    ],
    "dub": [
        ("Drei-drei-zwei Riddim", "hook", "1 . . 5 | . . 3 . | . . . . | . . . . | 1 . . 5 | . . 1 . | . . . . | . . . ."),
        ("Auftakt-Melodica", "hook", ". . . 5 | 8 - - . | . . . . | . . . . | . . . 3 | 1 - - . | . . . . | . . . ."),
        ("Punktierter Skank", "hook", "5 - - 3 | 1 - - . | . . . . | . . . . | 8 - - 7 | 5 - - . | . . . . | . . . ."),
        ("Nur das Und", "hook", ". . 1 . | . . 5 . | . . . . | . . . . | . . 3 . | . . 1 . | . . . . | . . . ."),
        ("Pochen im Hall", "hook", "5 . 5 5 | . . . . | . . . . | . . . . | 3 . 3 3 | . . . . | . . . . | . . . ."),
        ("Pendel im Echo", "lang", "5 - - - | - - - - | . . . . | . . . . | 3 - - - | - - - - | . . . . | . . . ."),
        ("Bindung", "hook", ". . . 5 | - - 1 . | . . . . | . . . . | . . . 3 | - - 1 . | . . . . | . . . ."),
        ("Verdichtung", "hook", "1 . . . | 1 . 3 . | . . . . | . . . . | 1 3 5 . | 1 3 5 8 | . . . . | . . . ."),
        ("Spiegel", "hook", "1 . 3 . | . 5 . . | . . . . | . . . . | . . 5 . | . 3 . 1 | . . . . | . . . ."),
        ("Zwei kurz eine lange", "hook", "1 1 5 - | - - . . | . . . . | . . . . | 3 3 8 - | - - . . | . . . . | . . . ."),
        ("Später Pfiff", "hook", ". . . . | . . 8 - | - - 5 . | . . . . | . . . . | . . . . | . . . . | . . . ."),
    ],
    "welle": [
        ("Drei-drei-zwei Neon", "hook", "1 - - 5 | - - 3 - | 5 - - 8 | - - 5 -"),
        ("Auftakt-Nachtfahrt", "hook", ". . . 5 | 8 - - - | - - 7 - | 5 - - - | . . . 3 | 5 - - - | - - 2 - | 1 - - -"),
        ("Punktierte Nacht", "lang", "8 - - 7 | 5 - - - | 3 - - 2 | 1 - - -"),
        ("Nur das Und", "arp", ". . 1 . | . . 5 . | . . 8 . | . . 5 ."),
        ("Pochen kalt", "arp", "1 . 1 1 | . 1 . . | 5 . 5 5 | . 5 . ."),
        ("Pendel", "lang", "5 - - - | - - - - | 3 - - - | - - - - | 5 - - - | - - - - | 3 - - - | - - - -"),
        ("Loch im Neon", "hook", "1 . 3 5 | 3 . 1 . | . . . . | . . . . | 1 . 3 5 | 8 . 5 . | 3 . 2 . | 1 . . ."),
        ("Bindung", "hook", ". . . 5 | - - 1 . | . . . 3 | - - 1 ."),
        ("Verdichtung", "arp", "1 . . . | 1 . 3 . | 1 3 5 . | 1 3 5 8"),
        ("Spiegel", "arp", "1 . 3 . | . 5 . . | . . 5 . | . 3 . 1"),
        ("Zwei kurz eine lange", "hook", "3 3 5 - | - - . . | 1 1 3 - | - - . ."),
        ("Später Horizont", "lang", ". . . . | . . 5 - | - - - - | - - . . | . . . . | . . 1 - | - - - - | - - . ."),
    ],
    "hiphop": [
        ("Drei-drei-zwei Boom", "hook", "1 . . 5 | . . 3 . | 5 . . 8 | . . 5 ."),
        ("Auftakt-Kiste", "hook", ". . . 5 | 3 - - . | . . . 2 | 1 - - ."),
        ("Punktierter Staub", "hook", "5 - - 3 | 1 - - . | 8 - - 7 | 5 - - ."),
        ("Nur das Und", "glocke", ". . 8 . | . . 5 . | . . 3 . | . . 5 ."),
        ("Pochen", "glocke", "5 . 5 5 | . 5 . . | 5 . 5 5 | . 5 . ."),
        ("Pendel", "hook", "3 - - - | 5 - - - | 3 - - - | 5 - - -"),
        ("Loch im Beat", "hook", "1 . 3 5 | 3 . 1 . | . . . . | . . . . | 1 . 3 5 | 8 . 5 . | 3 . 2 . | 1 . . ."),
        ("Bindung", "hook", ". . . 5 | - - 1 . | . . . 3 | - - 1 ."),
        ("Verdichtung", "arp", "1 . . . | 1 . 3 . | 1 3 5 . | 1 3 5 8"),
        ("Spiegel", "hook", "1 . 3 . | . 5 . . | . . 5 . | . 3 . 1"),
        ("Zwei kurz eine lange", "hook", "1 1 5 - | - - . . | 3 3 8 - | - - . ."),
        ("Später Haken", "hook", ". . . . | . . 8 - | - - 5 . | . . . ."),
    ],
}
for _fam, _liste in _B_NEU.items():
    _da = {n for n, _, _ in _B[_fam]}
    _B[_fam] = _B[_fam] + [x for x in _liste if x[0] not in _da]
BIBLIOTHEK = {fam: [Motiv(n, t, typ) for n, typ, t in liste] for fam, liste in _B.items()}
try:                                     # Eingängigkeit (ab 1.40): Haken mit eigenem Rhythmus und die Auswahl des besten Kandidaten
    import ohrwurm
    for _fam, _liste in ohrwurm.HAKEN.items():
        BIBLIOTHEK[_fam] += [Motiv(n, t, typ) for n, typ, t in _liste]
except ImportError:                      # (ältere Handy-Fassung ohne ohrwurm.py: die Engine würfelt wie bis 1.39)
    ohrwurm = None
try:                                     # Track-Charakter und Gedächtnis der letzten Würfe (ab 1.59)
    import charakter as ch_mod
    import gedaechtnis
except ImportError:                      # pragma: no cover (ältere Handy-Fassung ohne die Dateien)
    ch_mod = gedaechtnis = None

# ---------------------------------------------------------------------------------------------------------
# Zitate: gemeinfreie Melodien (Volkslieder, Kirchengesang, Klassik vor 1929), in die Leiter des Tracks übertragen und im
# Rhythmus des Genres gespielt („Zitat-Wurf“ – selten, damit es besonders bleibt). Chromatische Töne der Vorlage bleiben.
# (Name, Herkunft, Familien, Text – je Takt 16 Sechzehntel, Stufen auf das Moll der Vorlage bezogen)
# ---------------------------------------------------------------------------------------------------------
ZITATE = [
    ("In der Halle des Bergkönigs", "Edvard Grieg, Peer Gynt (1875)", ("psy", "dark", "core", "hitech", "acid", "tekk", "hiphop"),
     "1 . 2 . 3 . 4 . | 5 . 3 . 5 - - . | 4# . 2 . 4# - - . | 4 . 2b . 4 - - . | 1 . 2 . 3 . 4 . | 5 . 3 . 5 . 8 . | 7 . 5 . 3 . 5 . | 7 - - - - - - ."),
    ("Dies irae", "gregorianische Sequenz (13. Jahrhundert)", ("dark", "core", "techno", "welle", "hiphop", "ambient"),
     "3 - - . 2 - - . 3 - - . 1 - - . | 2 - - . 0 - - . 1 - - . 1 - - ."),
    ("Toccata d-Moll", "Johann Sebastian Bach, Toccata und Fuge BWV 565 (um 1705)", ("psy", "dark", "core", "techno"),
     "5 4 5 - - - - - - - . . . . . . | 4 3 2 1 0# - - - 1 - - - - - - ."),
    ("Korobeiniki", "russisches Volkslied (1861)", ("tekk", "hitech", "psy", "acid", "hiphop"),
     "5 - - - 2 - 3 - 4 - - - 3 - 2 - | 1 - - - 1 - 3 - 5 - - - 4 - 3 - | 2 - - - - - 3 - 4 - - - 5 - - - | 3 - - - 1 - - - 1 - - - - - - ."),
    ("Für Elise", "Ludwig van Beethoven, Bagatelle WoO 59 (1810)", ("welle", "hiphop", "ambient"),
     "5 4# 5 4# 5 2 4 3 1 - - -4 -2 1 2 - | - -2 0# 2 3 - - . 5 4# 5 4# 5 2 4 3 | 1 - - -4 -2 1 2 - - -2 3 2 1 - - - | 1 - - - . . . . . . . . . . . ."),
    ("Ode an die Freude", "Ludwig van Beethoven, 9. Sinfonie (1824)", ("welle", "hiphop", "tekk"),
     "3 - - - 3 - - - 4 - - - 5 - - - | 5 - - - 4 - - - 3 - - - 2 - - - | 1 - - - 1 - - - 2 - - - 3 - - - | 3 - - - - - 2 - 2 - - - - - - ."),
    ("Kanon in D", "Johann Pachelbel (um 1680)", ("welle", "ambient"),
     "3 - - - - - - - 2 - - - - - - - | 1 - - - - - - - 0 - - - - - - - | -1 - - - - - - - -2 - - - - - - - | -1 - - - - - - - 0 - - - - - - -"),
    ("Greensleeves", "englisches Volkslied (16. Jahrhundert)", ("dub", "ambient", "hiphop"),
     "3 - - - - - - - - - - 4 - - - - | 5 - - - - - - - 6# - - 5 - - - - | 4 - - - - - - - - - - 2 - - - - | 0 - - - - - - - 1 - - 2 - - - -"),
    ("Gymnopédie Nr. 1", "Erik Satie (1888)", ("ambient",),
     ". . . . . 3 - - - - - 5 - - - - | 4 - - - - 3 - - - - - 0 - - - - | -1 - - - - 0 - - - - - 1 - - - - | -2 - - - - - - - - - - - - - - -"),
    ("Kleine Fuge g-Moll", "Johann Sebastian Bach, BWV 578 (um 1707)", ("psy", "techno", "acid"),
     "1 - - - 5 - - - 3 - - - - - 2 - | 1 - 3 - 2 - 1 - 0# - 2 - -2 - - -"),
    ("Trauermarsch", "Frédéric Chopin, Sonate b-Moll op. 35 (1839)", ("core", "dark", "welle", "hiphop"),
     "1 - - - 1 - - 1 1 - - - - - - - | 3 - - - 2 - - 2 1 - - 0# 1 - - -"),
    ("Mondschein-Arpeggio", "Ludwig van Beethoven, Sonate op. 27 Nr. 2 (1801)", ("welle",),
     "-2 1 3 -2 1 3 -2 1 3 -2 1 3 -2 1 3 -2 | 1 3 -2 1 3 -2 1 3 -2 1 3 -2 1 3 -2 1"),
    ("Schwanensee", "Pjotr Tschaikowski (1876)", ("welle", "core"),
     "-2 - - - - - - - 1 - 2 - 3 - 4 - | 5 - - - - - - - - - - - 3 - - - | 5 - - - - - - - - - - - 3 - - - | 5 - - - - - 1 - 3 - - - 1 - - -"),
    ("Hava Nagila", "chassidische Volksweise", ("dark", "hitech", "psy"),
     "1 - - - 1 - 3 - 2 - 1 - - - - - | 3 - - - 3 - 5 - 4 - 3 - - - - - | 4 - - - 4 - 6 - 5 - 4 - - - - - | 3 - 2 - 2 - - - 1 - - - - - - ."),
    ("Drunken Sailor", "Seemannslied (traditionell)", ("tekk", "dub", "psy"),
     "5 - 5 5 5 - 5 5 5 - 1 - 3 - 5 - | 4 - 4 4 4 - 4 4 4 - 0 - 2 - 4 - | 5 - 5 5 5 - 5 5 5 - 6 - 7 - 8 - | 7 - 5 - 4 - 2 - 1 - - - 1 - - ."),
    ("Bruder Jakob", "Volkslied (18. Jahrhundert)", ("hiphop", "dub", "ambient"),
     "1 - - - 2 - - - 3 - - - 1 - - - | 3 - - - 4 - - - 5 - - - - - - - | 5 - 6 - 5 - 4 - 3 - - - 1 - - - | 1 - - - -2 - - - 1 - - - - - - ."),
    ("Sakura Sakura", "japanisches Volkslied", ("ambient", "dark", "hitech", "psy"),
     "1 - - - 1 - - - 2 - - - - - - - | 1 - - - 1 - - - 2 - - - - - - - | 1 - - - 2 - - - 3 - - - 2 - - - | 1 - - - 2 - 1 - -1 - - - - - - -"),
]
ZITAT_MOTIVE = {n: Motiv(n, t, "zitat", quelle) for n, quelle, _, t in ZITATE}
ZITAT_FAM = {n: fam for n, _, fam, _ in ZITATE}
ZITAT_CHANCE = 0.04                    # etwa jeder 25. Wurf
ZITAT_ZWANG = None                     # (Hörproben und Tests: dieses Zitat erzwingen)

# Welche Familien der Bibliothek ein Stil nutzt
STIL_FAMILIEN = {
    "Psytrance": ("psy",), "Psy-Bounce": ("psy", "tekk"), "Dark Psy": ("dark",), "Psycore": ("core",), "Hi-Tech": ("hitech", "psy"),
    "Techno": ("techno",), "Acid": ("acid",), "Tekk": ("tekk",), "Hardtekk": ("tekk",), "Ambient-Techno": ("ambient",),
    "Downtempo": ("ambient", "hiphop"), "Dub": ("dub",), "Dub-Techno": ("ambient", "techno"), "Synthwave": ("welle",),
    "Darkwave": ("welle",), "Hip-Hop": ("hiphop",), "Dubstep": ("hiphop", "core"), "Glitch-Hop": ("hiphop", "hitech"),
}


def motive_fuer(stil, typen=None):
    """die Motive der Bibliothek, die ein Stil nutzen kann (nach Typ gefiltert)"""
    raus = [m for f in STIL_FAMILIEN.get(stil, ("psy",)) for m in BIBLIOTHEK[f]]
    return [m for m in raus if typen is None or m.typ in typen] or raus


def zitate_fuer(stil):
    fam = set(STIL_FAMILIEN.get(stil, ()))
    return [n for n, f in ZITAT_FAM.items() if fam & set(f)]


# ---------------------------------------------------------------------------------------------------------
# Lead-Arten: wie ein Motiv gespielt wird. typen = welche Motive passen · fig = Figuration · ziel = mittlere Tonhöhe (MIDI), nach der
# die Oktavlage des Synths gewählt wird (über dem Bass) · klang = Synth-Werte (Spannen werden gewürfelt; nur für Synth-Melodien)
# ---------------------------------------------------------------------------------------------------------
LEADARTEN = {
    "Rolling-Arp": dict(typen=("hook", "lang"), fig="arp16", ziel=69,
                        klang=dict(wave=(0, 0, 3), cut=(0.4, 0.52), res=(0.36, 0.5), envmod=(0.38, 0.52), fdecay=(0.12, 0.2), decay=0.18, rel=0.04,
                                   glide=0.0, accent=0.75, dly=0.32, rev=0.2, fat=0.55),
                        text="gebrochene Akkorde in Sechzehnteln mit Gate – rollt mit dem Bass"),
    "Acid-Riff": dict(typen=("riff",), fig="motiv", ziel=57, gleiten=0.22,
                      klang=dict(wave=0, cut=(0.28, 0.38), res=(0.66, 0.8), envmod=(0.45, 0.6), fdecay=(0.2, 0.34), decay=0.45, rel=0.05,
                                 glide=0.3, accent=0.85, dly=0.3, rev=0.14),
                      text="303-Riff mit Akzenten und Slides"),
    "Ruf": dict(typen=("lang", "hook"), fig="ruf", ziel=70,
                klang=dict(wave=(3, 3, 0), cut=(0.44, 0.54), res=(0.2, 0.34), envmod=(0.22, 0.35), fdecay=(0.5, 0.8), decay=0.9, rel=0.3, glide=0.45,
                           dly=0.45, rev=0.4, fat=0.6),
                text="lange Rufe, die von unten hineingleiten (Pitchbend)"),
    "Oktav-Hook": dict(typen=("hook", "riff"), fig="oktav", ziel=64,
                       klang=dict(wave=(1, 3), cut=(0.43, 0.54), res=(0.3, 0.44), envmod=(0.35, 0.48), fdecay=(0.15, 0.25), decay=0.3, rel=0.06,
                                  glide=0.08, dly=0.38, rev=0.2, fat=0.5),
                       text="Hook, der zwischen den Oktaven springt"),
    "Echo-Antwort": dict(typen=("hook", "stab", "riff", "hypno"), fig="echo", ziel=69,
                         klang=dict(wave=(1, 3), cut=(0.45, 0.55), res=(0.26, 0.4), envmod=(0.38, 0.48), fdecay=(0.12, 0.2), decay=0.22, rel=0.05,
                                    dly=0.55, rev=0.3, fat=0.4),
                         text="kurzer Ruf, das Echo antwortet in der Pause"),
    "Gate-Pad": dict(typen=("lang",), fig="gatepad", ziel=64,
                     klang=dict(wave=0, chord=(5, 6), cut=(0.45, 0.55), res=(0.18, 0.28), envmod=0.2, fdecay=0.4, decay=0.9, rel=0.05, fat=0.8,
                                dly=0.3, rev=0.4),
                     text="gegatete Quint-Fläche in Sechzehnteln"),
    "Stab-Reibung": dict(typen=("stab", "chrom"), fig="stab", ziel=62,
                         klang=dict(wave=1, cut=(0.37, 0.47), res=(0.4, 0.54), envmod=0.48, fdecay=(0.1, 0.16), decay=0.14, rel=0.03, dly=0.45,
                                    rev=0.3),
                         text="kurze, dunkle Stabs mit Pausen und Halbton-Reibung"),
    "Kletterer": dict(typen=("chrom", "stab"), fig="motiv", ziel=60, gleiten=0.15,
                      klang=dict(wave=(0, 3), cut=(0.32, 0.42), res=(0.5, 0.64), envmod=(0.42, 0.54), fdecay=(0.18, 0.3), decay=0.4, rel=0.05, glide=0.25,
                                 dly=0.35, rev=0.2),
                      text="chromatische Klettermotive"),
    "Rückwärts": dict(typen=("lang", "stab"), fig="rueck", ziel=66,
                      klang=dict(wave=(0, 3), cut=(0.38, 0.48), res=(0.32, 0.46), envmod=0.32, fdecay=(0.5, 0.7), decay=0.8, rel=0.35, glide=0.5, dly=0.4,
                                 rev=0.45),
                      text="Töne, die rückwärts anschwellen und hineingleiten"),
    "Raser": dict(typen=("lang", "hook"), fig="raser", ziel=71,
                  klang=dict(wave=(0, 3), cut=(0.45, 0.55), res=(0.32, 0.46), envmod=(0.42, 0.52), fdecay=(0.1, 0.15), decay=0.16, rel=0.03, dly=0.25,
                             rev=0.25, fat=0.5),
                  text="rasende Sechzehntel mit wandernden Akzenten um eine tragende Linie"),
    "Tragend": dict(typen=("lang", "hook"), fig="tragend", ziel=69,
                    klang=dict(wave=(3, 3, 0), cut=(0.42, 0.52), res=(0.2, 0.34), envmod=(0.2, 0.32), fdecay=(0.4, 0.7), decay=0.9, rel=0.32, glide=0.28,
                               dly=0.38, rev=0.45, fat=0.5, accent=0.4),
                    text="lange, singende Töne über dem schnellen Beat"),
    "Zwitscher": dict(typen=("zwitscher",), fig="zwitscher", ziel=76,
                      klang=dict(wave=0, cut=(0.36, 0.46), res=(0.64, 0.76), envmod=(0.5, 0.62), fdecay=(0.14, 0.24), decay=0.3, glide=0.4, dly=0.4,
                                 rev=0.15),
                      text="zwitschernde Mikro-Motive mit Wirbeln und Oktavsprüngen"),
    "Hypno": dict(typen=("hypno",), fig="hypno", ziel=58,
                  klang=dict(wave=1, cut=(0.36, 0.46), res=(0.2, 0.36), envmod=(0.2, 0.35), fdecay=0.25, decay=0.28, glide=0.0, accent=0.5, dly=0.4,
                             drive=0.15),
                  text="hypnotische Sequenz aus ein bis drei Tönen, der Filter wandert"),
    "Hupe": dict(typen=("hupe",), fig="hupe", ziel=62,
                 klang=dict(wave=1, chord=(0, 5), cut=(0.48, 0.58), res=(0.24, 0.34), envmod=0.3, fdecay=0.25, decay=0.35, rel=0.08, fat=0.5,
                            glide=0.05),
                 text="einprägsame Hupen-Hooks auf dem Offbeat"),
    "Lead-Hook": dict(typen=("hook",), fig="motiv", ziel=66,
                      klang=dict(wave=1, cut=(0.46, 0.56), res=(0.3, 0.44), envmod=(0.28, 0.42), decay=0.5, rel=0.1, glide=0.12, fat=0.45),
                      text="singbarer Lead-Hook"),
    "Melodica": dict(typen=("hook", "lang"), fig="motiv", ziel=67, klang={},
                     text="sparsame Melodica-Phrasen mit viel Platz fürs Echo"),
    "Bläsersatz": dict(typen=("hook",), fig="motiv", ziel=67, klang={},
                       text="kurze, gemeinsame Phrasen des Bläsersatzes – Posaune, Trompete, Saxofon antworten dem Riddim"),
    "Singend": dict(typen=("lang", "hook"), fig="singend", ziel=67,
                    klang=dict(wave=(0, 3), cut=(0.4, 0.5), res=(0.15, 0.3), envmod=0.2, fdecay=0.6, decay=0.9, rel=0.4, glide=0.2, dly=0.4, rev=0.5),
                    text="gehaltene, singbare Linie"),
    "Glocken": dict(typen=("glocke", "lang"), fig="glocke", ziel=74,
                    klang=dict(wave=2, cut=(0.55, 0.65), res=(0.15, 0.3), envmod=0.3, fdecay=0.3, decay=0.5, rel=0.3, dly=0.5, rev=0.5),
                    text="luftige Glocken-Töne mit Echo"),
    "Synth-Arp": dict(typen=("arp", "hook"), fig="akkord_arp", ziel=64,
                      klang=dict(wave=0, cut=(0.47, 0.57), res=(0.25, 0.35), envmod=0.4, fdecay=0.15, decay=0.2, rel=0.05, dly=0.4, rev=0.3),
                      text="arpeggierte Akkorde"),
    "Synth-Hook": dict(typen=("hook", "lang"), fig="singend", ziel=69,
                       klang=dict(wave=0, cut=(0.51, 0.61), res=(0.22, 0.32), envmod=0.3, decay=0.7, rel=0.25, glide=0.2, fat=0.7, dly=0.4, rev=0.4),
                       text="Lead mit Hook"),
    "Klage": dict(typen=("lang",), fig="singend", ziel=64, klang={},
                  text="fallende, klagende Linie"),
    "Kalt-Arp": dict(typen=("arp",), fig="motiv", ziel=62, klang={},
                     text="kaltes Achtel-Arpeggio"),
    "Loop-Motiv": dict(typen=("hook", "riff"), fig="loop", ziel=66, klang={},
                       text="kurzes Motiv wie aus einer Platte geschnitten, das sich wiederholt"),
    "Trap-Glocke": dict(typen=("glocke",), fig="motiv", ziel=72, klang={},
                        text="Glocken-Figur in Achteln"),
    "Chip-Arp": dict(typen=("arp", "riff"), fig="motiv", ziel=70, klang={},
                     text="Chip-Arpeggio"),
}

LEAD_HOCH = 84                                         # C6: höher sollen 95 % der Töne einer Synth-Melodie nicht liegen (ab 1.46, mit zwei Halbtönen Luft)
LEAD_MITTE_TIEF = 68                                   # Gis4: tiefer soll die Mitte einer Synth-Melodie nach dem Herunterrücken nicht liegen
# Dieselbe Grenze auch nach oben (ab 1.81): Auf False gestellt, liegt die Melodie wieder genau wie bis 1.80 – damit lässt sich
# belegen, dass sonst nichts anders ist.
MITTE_HEBEN = True

# Lead-Arten je Stil (Gewichte)
# Ab 1.59 hat jeder Stil mindestens vier Lead-Arten, die auch eine Aufnahme spielen kann, und die Gewichte sind flacher –
# eine Lead-Art prägt den Klang eines Tracks mehr als alles andere, und drei davon dürfen nicht 80 % der Würfe decken.
# Ab 1.94 hält das jeder Stil ein (vorher nur sechs von achtzehn: Acid lag bei 100 %, Glitch-Hop bei 94 %, Tekk bei 86 %).
# Dazugekommen sind nur Arten, die zum Genre gehören – Acid bekommt den Rolling-Arp und die Echo-Antwort (beides gehört zur
# 303), Tekk und Hardtekk den Ruf, Synthwave den Oktav-Hook, Dubstep die Echo-Antwort. Geprüft wird das in
# tests/melodie_test.py; dass jeder Stil trotzdem erkennbar bleibt, prüft tests/genre_identitaet_test.py.
STIL_LEADS = {
    "Psytrance": [("Rolling-Arp", 20), ("Acid-Riff", 16), ("Ruf", 14), ("Oktav-Hook", 16), ("Echo-Antwort", 14), ("Gate-Pad", 8),
                  ("Tragend", 10), ("Lead-Hook", 8)],
    "Psy-Bounce": [("Acid-Riff", 24), ("Oktav-Hook", 22), ("Echo-Antwort", 18), ("Hupe", 14), ("Rolling-Arp", 14), ("Lead-Hook", 10)],
    "Dark Psy": [("Stab-Reibung", 22), ("Kletterer", 20), ("Rückwärts", 14), ("Echo-Antwort", 12), ("Ruf", 12), ("Rolling-Arp", 8),
                 ("Oktav-Hook", 12), ("Tragend", 8)],
    "Psycore": [("Raser", 28), ("Tragend", 24), ("Ruf", 14), ("Klage", 14), ("Oktav-Hook", 10), ("Kletterer", 6), ("Zwitscher", 4)],
    "Hi-Tech": [("Zwitscher", 30), ("Oktav-Hook", 18), ("Rolling-Arp", 10), ("Echo-Antwort", 16), ("Lead-Hook", 10), ("Tragend", 8), ("Kletterer", 8)],
    "Techno": [("Hypno", 34), ("Echo-Antwort", 18), ("Oktav-Hook", 18), ("Loop-Motiv", 12), ("Stab-Reibung", 8), ("Rolling-Arp", 10)],
    "Acid": [("Acid-Riff", 52), ("Hypno", 16), ("Oktav-Hook", 10), ("Rolling-Arp", 10), ("Echo-Antwort", 8), ("Stab-Reibung", 4)],
    "Tekk": [("Lead-Hook", 28), ("Hupe", 24), ("Oktav-Hook", 20), ("Echo-Antwort", 8), ("Glocken", 6), ("Ruf", 10), ("Klage", 4)],
    "Hardtekk": [("Lead-Hook", 30), ("Hupe", 26), ("Oktav-Hook", 16), ("Echo-Antwort", 10), ("Ruf", 12), ("Glocken", 6)],
    "Ambient-Techno": [("Singend", 26), ("Glocken", 26), ("Echo-Antwort", 16), ("Tragend", 12), ("Hypno", 8), ("Gate-Pad", 8), ("Klage", 4)],
    # (Downtempo und Glitch-Hop bekommen **keine** Echo-Antwort: Diese Spielweise – kurzer Ruf, dann Raum fürs Echo – trägt
    #  von allen Arten am wenigsten Energie in die Mischung (gemessen −23,6 dB Anteil gegen −9,6 der Hupe), und beide Genres
    #  verlangen eine deutlich hörbare Melodie (werkzeug/abgleich.py: a_lead ≥ −20,0 bzw. ≥ −18,0). Stattdessen „Tragend"
    #  bzw. „Oktav-Hook".)
    "Downtempo": [("Singend", 30), ("Glocken", 22), ("Loop-Motiv", 20), ("Klage", 8), ("Tragend", 16), ("Hypno", 4)],
    "Dub": [("Melodica", 45), ("Echo-Antwort", 20), ("Singend", 15), ("Bläsersatz", 12), ("Glocken", 8)],
    "Dub-Techno": [("Glocken", 26), ("Singend", 22), ("Hypno", 22), ("Tragend", 12), ("Echo-Antwort", 8), ("Melodica", 6), ("Klage", 4)],
    "Synthwave": [("Synth-Hook", 32), ("Synth-Arp", 24), ("Singend", 12), ("Glocken", 8), ("Oktav-Hook", 14), ("Tragend", 6), ("Klage", 4)],
    "Darkwave": [("Klage", 30), ("Kalt-Arp", 22), ("Synth-Hook", 16), ("Singend", 10), ("Glocken", 6), ("Tragend", 10), ("Echo-Antwort", 6)],
    "Hip-Hop": [("Loop-Motiv", 34), ("Singend", 18), ("Trap-Glocke", 16), ("Glocken", 10), ("Klage", 8), ("Echo-Antwort", 8), ("Chip-Arp", 6)],
    "Dubstep": [("Trap-Glocke", 30), ("Singend", 28), ("Loop-Motiv", 12), ("Klage", 8), ("Echo-Antwort", 10), ("Oktav-Hook", 8), ("Chip-Arp", 4)],
    "Glitch-Hop": [("Chip-Arp", 30), ("Loop-Motiv", 30), ("Trap-Glocke", 12), ("Hupe", 8), ("Oktav-Hook", 10), ("Singend", 6), ("Klage", 4)],
}
# Die Gewichte von 1.93 – nur für den Beleg (TM_LEADS_FLACH=0 würfelt die Lead-Arten wieder wie damals, siehe den
# Beleg im Docstring von tests/bogen_test.py).
LEADS_1_93 = {
    "Psytrance": [("Rolling-Arp", 20), ("Acid-Riff", 16), ("Ruf", 14), ("Oktav-Hook", 16), ("Echo-Antwort", 14), ("Gate-Pad", 8),
                  ("Tragend", 10), ("Lead-Hook", 8)],
    "Psy-Bounce": [("Acid-Riff", 24), ("Oktav-Hook", 22), ("Echo-Antwort", 18), ("Hupe", 14), ("Rolling-Arp", 14), ("Lead-Hook", 10)],
    "Dark Psy": [("Stab-Reibung", 22), ("Kletterer", 20), ("Rückwärts", 14), ("Echo-Antwort", 12), ("Ruf", 12), ("Rolling-Arp", 8),
                 ("Oktav-Hook", 12), ("Tragend", 8)],
    "Psycore": [("Raser", 32), ("Tragend", 28), ("Ruf", 14), ("Klage", 14), ("Oktav-Hook", 10)],
    "Hi-Tech": [("Zwitscher", 38), ("Oktav-Hook", 20), ("Rolling-Arp", 8), ("Echo-Antwort", 16), ("Lead-Hook", 10), ("Tragend", 8)],
    "Techno": [("Hypno", 48), ("Echo-Antwort", 18), ("Oktav-Hook", 18), ("Loop-Motiv", 10), ("Stab-Reibung", 6)],
    "Acid": [("Acid-Riff", 74), ("Hypno", 18), ("Oktav-Hook", 8)],
    "Tekk": [("Lead-Hook", 34), ("Hupe", 30), ("Oktav-Hook", 22), ("Echo-Antwort", 8), ("Glocken", 6)],
    "Hardtekk": [("Lead-Hook", 40), ("Hupe", 34), ("Oktav-Hook", 16), ("Echo-Antwort", 10)],
    "Ambient-Techno": [("Singend", 32), ("Glocken", 32), ("Echo-Antwort", 18), ("Tragend", 10), ("Hypno", 8)],
    "Downtempo": [("Singend", 40), ("Glocken", 28), ("Loop-Motiv", 24), ("Klage", 8)],
    "Dub": [("Melodica", 45), ("Echo-Antwort", 20), ("Singend", 15), ("Bläsersatz", 12), ("Glocken", 8)],
    "Dub-Techno": [("Glocken", 32), ("Singend", 26), ("Hypno", 26), ("Tragend", 10), ("Echo-Antwort", 6)],
    "Synthwave": [("Synth-Hook", 46), ("Synth-Arp", 32), ("Singend", 12), ("Glocken", 10)],
    "Darkwave": [("Klage", 40), ("Kalt-Arp", 26), ("Synth-Hook", 18), ("Singend", 10), ("Glocken", 6)],
    "Hip-Hop": [("Loop-Motiv", 46), ("Singend", 18), ("Trap-Glocke", 18), ("Glocken", 10), ("Klage", 8)],
    "Dubstep": [("Trap-Glocke", 40), ("Singend", 40), ("Loop-Motiv", 12), ("Klage", 8)],
    "Glitch-Hop": [("Chip-Arp", 42), ("Loop-Motiv", 42), ("Trap-Glocke", 10), ("Hupe", 6)],
}
import os as _os_leads
if _os_leads.environ.get("TM_LEADS_FLACH", "1") == "0":
    STIL_LEADS = LEADS_1_93


# Dub: Bläser spielen Sätze, Gezupftes und Geschlagenes klingt aus (keine langen Haltetöne), Flöte und Shehnai singen
DUB_LEADS = {"Melodica": [("Melodica", 60), ("Echo-Antwort", 25), ("Singend", 15)],
             "Bläser": [("Bläsersatz", 50), ("Melodica", 30), ("Echo-Antwort", 20)],
             "Flöte": [("Singend", 40), ("Melodica", 40), ("Echo-Antwort", 20)], "Shehnai": [("Singend", 45), ("Melodica", 35), ("Echo-Antwort", 20)],
             "Harmonika": [("Melodica", 60), ("Singend", 25), ("Echo-Antwort", 15)], "Orgel": [("Melodica", 60), ("Echo-Antwort", 40)],
             "Sitar": [("Melodica", 50), ("Echo-Antwort", 30), ("Glocken", 20)], "Kalimba": [("Glocken", 40), ("Melodica", 35), ("Echo-Antwort", 25)],
             "Handpan": [("Glocken", 40), ("Melodica", 35), ("Echo-Antwort", 25)], "Zither": [("Melodica", 45), ("Echo-Antwort", 30), ("Glocken", 25)]}
# Bauarten, die sagen, woraus die Melodie besteht → Lead-Art (wenn der Stil sie kennt, sonst die nächstliegende)
BAU_LEAD = {"Erzähler": ("Tragend", "Ruf", "Singend", "Klage", "Synth-Hook", "Lead-Hook"),
            "Lauf": ("Raser", "Rolling-Arp", "Acid-Riff", "Chip-Arp", "Kletterer", "Zwitscher"),
            "Arpeggio": ("Rolling-Arp", "Synth-Arp", "Kalt-Arp", "Chip-Arp", "Gate-Pad"),
            "Weite": ("Echo-Antwort", "Glocken", "Ruf", "Klage", "Melodica"),
            "Gesang": ("Synth-Hook", "Singend", "Lead-Hook", "Tragend", "Klage")}
# Lead-Arten, die ein Instrument (Aufnahme statt Synth) gut spielen kann – schnelle Figuren bleiben dem Synth
# Welche Lead-Arten auch eine Aufnahme spielen kann (die schnellen Sechzehntel-Figuren bleiben dem Synth). Ab 1.59 kommen
# „Kletterer“ und „Hypno“ dazu: ein chromatisches Klettermotiv und eine Sequenz aus ein bis drei Tönen kann jedes Instrument
# spielen. Gemessen war das der Grund dafür, dass die drei häufigsten Lead-Arten 80 % der Dark-Psy-Würfe deckten – in den
# Würfel-Arten mit Aufnahme (zusammen rund 84 % der Würfe) blieben dort nur DREI Lead-Arten übrig.
FUER_INSTRUMENT = ("Ruf", "Oktav-Hook", "Echo-Antwort", "Tragend", "Lead-Hook", "Melodica", "Bläsersatz", "Singend", "Glocken", "Synth-Hook", "Klage",
                   "Loop-Motiv", "Trap-Glocke", "Kalt-Arp", "Hupe", "Stab-Reibung", "Kletterer", "Hypno")
# Familien, deren Bass in Sechzehnteln rollt: dort sitzt keine einzelne Note auf einer Bass-Nebennote
ROLL_STILE = ("Psytrance", "Dark Psy", "Psycore", "Hi-Tech")

# Formen für vier Takte (A = Motiv, B = zweiter Takt/Fortsetzung, C = Antwort, die nach Hause kommt, A' = A mit offenem Ende,
# S = Sequenz (A eine Stufe höher), U = Umkehrung)
# Phrasen-Formen (vier Takte, je Takt ein Baustein). Bausteine: A das Motiv · B sein zweiter Takt · C die Antwort, schließt ·
# A' offen · B' schließt · S Sequenz aufwärts · T Sequenz abwärts · U Umkehrung · K Krebs · L ausgedünnt · V verziert ·
# R nur der Rhythmus auf einem Ton · D Diminution (zweimal halb so lang) · G Augmentation (doppelt so lang) · W um ein Achtel
# versetzt · P Pause (ein ganzer Takt Stille – Pausen gehören zur Gestalt). Ab 1.59: aus drei bis vier Formen je Familie
# wurden neun bis zwölf.
# In den Familien mit sparsamen Melodien (techno, ruhig, welle) hat jede Form die Gestalt „A ? A ?“: Takt 1 und Takt 3 sind
# immer das Motiv. Ohne diese Regel verfehlten Downtempo, Dub-Techno und Synthwave die Pflicht „die Melodie ist ein Motiv“
# (gemessen: 2 bis 3 von 40 Würfen statt höchstens 2) – dort trägt die Melodie wenige Töne, und ein ausgedünnter oder
# versetzter dritter Takt lässt das Motiv verschwinden.
FORMEN = {
    "psy": [("A A A C", 20), ("A B A C", 20), ("A A' A C", 14), ("A S A C", 14), ("A K A C", 10), ("A A P C", 8),
            ("A B A W", 8), ("A L A S", 8), ("A V A C", 8), ("A A T C", 6), ("A R A C", 5), ("A D A C", 5)],
    "techno": [("A A A A'", 22), ("A A A C", 18), ("A A' A A", 12), ("A R A A'", 9), ("A P A A'", 9), ("A L A A'", 8),
               ("A W A A'", 8), ("A G A C", 7), ("A K A A'", 7)],
    "tekk": [("A B A C", 22), ("A A' A C", 18), ("A B A B'", 16), ("A K A B'", 10), ("A V A C", 9), ("A A P C", 8),
             ("A S A C", 8), ("A B A W", 7), ("A D A C", 5), ("A L A S", 5)],
    "ruhig": [("A B A C", 26), ("A S A C", 14), ("A P A C", 12), ("A G A C", 11), ("A L A C", 9), ("A V A C", 9),
              ("A K A C", 7), ("A T A C", 7), ("A B A W", 5)],
    "welle": [("A B A C", 24), ("A A' A C", 16), ("A U A C", 12), ("A K A C", 9), ("A V A C", 9), ("A S A C", 9),
              ("A B A W", 7), ("A L A C", 7), ("A P A C", 7), ("A G A C", 6)],
    "hiphop": [("A A A C", 26), ("A A' A A", 16), ("A B A C", 14), ("A A P C", 10), ("A L A S", 8), ("A A R A", 8),
               ("A W A A'", 7), ("A V A C", 6), ("A D A C", 5), ("A K A C", 5)],
    "dub": [("A B A C", 28), ("A A' A C", 22), ("A A P C", 12), ("A L A C", 10), ("A V A C", 9), ("A K A C", 8),
            ("A B P C", 7), ("A G A C", 6)],
}
STIL_FORM = {"Psytrance": "psy", "Psy-Bounce": "psy", "Dark Psy": "psy", "Psycore": "ruhig", "Hi-Tech": "psy", "Techno": "techno",
             "Acid": "techno", "Tekk": "tekk", "Hardtekk": "tekk", "Ambient-Techno": "ruhig", "Downtempo": "ruhig", "Dub": "dub",
             "Dub-Techno": "techno", "Synthwave": "welle", "Darkwave": "welle", "Hip-Hop": "hiphop", "Dubstep": "hiphop", "Glitch-Hop": "hiphop"}

# Rolle jeder Variation (Platz 0 … 12) im Spannungsbogen
ROLLEN = {0: "anfang", 1: "keim", 2: "hook", 3: "gehalten", 4: "keim2", 5: "keim3", 6: "hook_var", 7: "hook_dicht", 8: "gipfel",
          9: "steigend", 10: "anfang", 11: "ausklang", 12: "steigend2"}


# ---------------------------------------------------------------------------------------------------------
# Noten einer Phrase: dict p (Position 0 … 63), d (Dauer), s (Stufe), c (chromatisch), a (Akzent), g (gleitet hinein), w (Wirbel),
# z (Zitat – Töne bleiben, wie die Vorlage sie hat), grund (warum die Note da ist)
# ---------------------------------------------------------------------------------------------------------
def _n(p, d, s, c=0, a=False, g=False, w=1, z=False, grund="motiv"):
    return {"p": p, "d": d, "s": s, "c": c, "a": a, "g": g, "w": w, "z": z, "grund": grund}


def _aus_motiv(m, zitat=False):
    return [_n(p, d, s, c, a, g, w, zitat) for p, d, s, c, a, g, w in m.noten]


def _kopie(noten):
    return [dict(n) for n in noten]


def _takt(noten, t):
    return [dict(n, p=n["p"] - 16 * t) for n in noten if 16 * t <= n["p"] < 16 * (t + 1)]


def _an(noten, ab):
    return [dict(n, p=n["p"] + ab) for n in noten]


def _transp(noten, d):
    return [dict(n, s=n["s"] + d) for n in noten]


def _ende(noten, ziele):
    """der letzte Ton der Figur auf eine der Stufen ziele (nächste Lage)"""
    neu = _kopie(noten)
    if neu:
        n = max(neu, key=lambda x: x["p"])
        if not n["z"]:
            n["s"] = min((o * 7 + z for o in range(-2, 3) for z in ziele), key=lambda k: (abs(k - n["s"]), k))
            n["c"] = 0
    return neu


def _offen(noten):
    return _ende(noten, (4, 1))


def _zu(noten):
    return _ende(noten, (0, 2))


def _umkehren(noten):
    if not noten:
        return noten
    s0 = noten[0]["s"]
    return [dict(n, s=2 * s0 - n["s"], c=0) for n in noten]


def _antwort(noten, r):
    """Antwort: der Anfang bleibt, die zweite Hälfte läuft in Schritten nach Hause (Grundton)"""
    vorn = [dict(n) for n in noten if n["p"] < 8]
    hinten = sorted({n["p"] for n in noten if n["p"] >= 8}) or [8, 12]
    if len(hinten) < 2:
        hinten = sorted(set(hinten) | {12})
    st = vorn[-1]["s"] if vorn else 4
    ziel = 0 if st < 5 else 7
    schritte = len(hinten)
    raus = vorn
    for i, p in enumerate(hinten):
        rest = schritte - 1 - i
        s = ziel if rest == 0 else ziel + min(rest, max(1, abs(st - ziel) - i)) * (1 if st >= ziel else -1)
        bis = hinten[i + 1] if i + 1 < len(hinten) else 16
        raus.append(_n(p, max(1, bis - p), s))
    return raus


# ---- Motiv-Verwandlungen (ab 1.59): die Bausteine der Phrasen-Formen ----
def _krebs(noten, laenge=16):
    """Krebs: der Takt rückwärts – aus lang–kurz wird kurz–lang, die Gestalt bleibt zu erkennen"""
    if not noten:
        return noten
    ein = sorted(n["p"] for n in noten)
    ende = max(n["p"] + max(1, n["d"]) for n in noten)
    raus = []
    for n in sorted(noten, key=lambda x: x["p"]):
        raus.append(dict(n, p=max(0, min(laenge - 1, ende - n["p"] - max(1, n["d"])))))
    raus.sort(key=lambda x: x["p"])
    for i, n in enumerate(raus):                           # Dauern an die neuen Abstände anpassen
        bis = raus[i + 1]["p"] if i + 1 < len(raus) else laenge
        n["d"] = max(1, min(n["d"], bis - n["p"]))
    return [n for n in raus if n["p"] < laenge] or [dict(noten[0], p=ein[0])]


def _lichtung(noten):
    """Ausdünnen: nur die Töne auf den Vierteln bleiben, sie klingen dafür länger (aus einem Lauf wird ein Gerüst)"""
    stark = [dict(n) for n in sorted(noten, key=lambda x: x["p"]) if n["p"] % 4 == 0] or [dict(min(noten, key=lambda x: x["p"]))]
    for i, n in enumerate(stark):
        bis = stark[i + 1]["p"] if i + 1 < len(stark) else 16
        n["d"] = max(1, bis - n["p"])
    return stark


def _verzieren(noten, r):
    """Verzieren: vor einen gehaltenen Ton kommt seine Nebennote (Vorschlag) – aus wenigen Tönen wird eine Figur"""
    raus, ein = [], {n["p"] for n in noten}
    for n in sorted(noten, key=lambda x: x["p"]):
        if n["d"] >= 3 and n["p"] + 1 not in ein and n["p"] + n["d"] - 1 > n["p"] + 1 and not n["z"]:
            raus.append(dict(n, d=max(1, n["d"] - 2)))
            raus.append(_n(n["p"] + max(1, n["d"] - 2), 1, n["s"] + r.choice([1, -1, 2]), grund="wechselnote"))
            raus.append(_n(n["p"] + max(1, n["d"] - 1), 1, n["s"], grund="motiv"))
        else:
            raus.append(dict(n))
    return sorted(raus, key=lambda x: x["p"])


def _ein_ton(noten):
    """Nur der Rhythmus, auf einem einzigen Ton – der Haken lebt dann allein von seiner Gestalt"""
    if not noten:
        return noten
    s0 = min(noten, key=lambda n: n["p"])["s"]
    return [dict(n, s=s0, c=0) for n in noten]


def _diminution(noten):
    """Diminution: das Motiv halb so lang – es passt zweimal in den Takt"""
    halb = [dict(n, p=n["p"] // 2, d=max(1, n["d"] // 2)) for n in sorted(noten, key=lambda x: x["p"]) if n["p"] // 2 < 8]
    raus, da = [], set()
    for n in halb:
        if n["p"] in da:
            continue
        da.add(n["p"])
        raus.append(n)
    return raus + [dict(n, p=n["p"] + 8) for n in raus]


def _augmentation(noten):
    """Augmentation: das Motiv doppelt so lang – nur die erste Hälfte, jeder Ton hält doppelt"""
    raus = [dict(n, p=n["p"] * 2, d=max(2, n["d"] * 2)) for n in sorted(noten, key=lambda x: x["p"]) if n["p"] * 2 < 16]
    for i, n in enumerate(raus):
        bis = raus[i + 1]["p"] if i + 1 < len(raus) else 16
        n["d"] = max(1, min(n["d"], bis - n["p"]))
    return raus


def _versetzt(noten, d=2, laenge=16):
    """Im Takt verschoben: derselbe Haken, aber ein Achtel später – er greift anders ins Raster"""
    raus = [dict(n, p=(n["p"] + d) % laenge) for n in noten]
    raus.sort(key=lambda x: x["p"])
    for i, n in enumerate(raus):
        bis = raus[i + 1]["p"] if i + 1 < len(raus) else laenge
        n["d"] = max(1, min(n["d"], bis - n["p"]))
    return raus


def phrase(motiv, form, r, zitat=False):
    """Motiv + Form → Noten über vier Takte (64 Schritte)"""
    alle = _aus_motiv(motiv, zitat)
    if motiv.takte >= 4:                                   # (lange Zitate: so, wie sie sind)
        return [n for n in alle if n["p"] < 64]
    A = _takt(alle, 0)
    B = _takt(alle, 1) if motiv.takte >= 2 else _offen(_transp(A, r.choice([1, -1, 2])))
    if zitat:
        B_ = _takt(alle, 1)
        return A + _an(B_, 16) + _an(A, 32) + _an(_zu(B_), 48)
    leer_b = motiv.takte >= 2 and not B                     # (zweiter Takt leer – Platz fürs Echo: die Antwort kommt im vierten Takt)
    teile = {"A": A, "B": _offen(B) if motiv.takte < 2 else B, "C": _zu(_antwort(A, r)) if (motiv.takte < 2 or leer_b) else _zu(B),
             "A'": _offen(A), "B'": _zu(B), "S": _offen(_transp(A, r.choice([1, 2]))), "U": _offen(_umkehren(A)),
             # ab 1.59: mehr Verwandlungen – Krebs, Ausdünnen, Verzieren, ein Ton, Diminution, Augmentation, Versatz, Pause,
             # Sequenz abwärts. Sie machen aus demselben Motiv eine andere Gestalt, ohne das Motiv zu verlassen.
             "K": _offen(_krebs(A)), "L": _lichtung(A), "V": _offen(_verzieren(A, r)), "R": _ein_ton(A),
             "D": _offen(_diminution(A)), "G": _augmentation(A), "W": _offen(_versetzt(A, r.choice([2, 2, 4]))),
             "P": [], "T": _offen(_transp(A, r.choice([-1, -2])))}
    raus = []
    for t, x in enumerate(form.split()):
        raus += _an(_kopie(teile.get(x, A)), 16 * t)
    return raus


# ---- Figurationen: wie eine Lead-Art das Gerüst spielt ----
def _klingt(noten, pos):
    """der Ton, der an dieser Stelle klingt oder zuletzt anschlug"""
    vor = [n for n in noten if n["p"] <= pos]
    return max(vor, key=lambda n: n["p"]) if vor else (min(noten, key=lambda n: n["p"]) if noten else None)


def _pause_um(noten, pos, weite=4):
    """liegt die Stelle in einer Pause des Gerüsts (seit „weite“ Schritten klingt nichts, und es schlägt nichts an)?"""
    for n in noten:
        if n["p"] <= pos < n["p"] + max(n["d"], 1) or pos <= n["p"] < pos + weite or (n["p"] < pos and pos - (n["p"] + n["d"]) < 1):
            return False
    return True


ARPS = ([0, 1, 2, 1], [0, 1, 2, 3], [0, 2, 1, 2], [2, 1, 0, 1], [0, 1, 0, 2], [1, 0, 1, 2])
GATES_ROLL = ("xxxx", "x.xx", "xx.x", "xxx.", "x.x.", "x.xx")
GATES_8 = ("xx.xx.x.", "x.xxx.x.", "xxx.x.x.", "x.x.xx.x")
# Gates über einen ganzen Takt (ab 1.40): der Rolling-Arp bekommt einen Rhythmus, den man wiedererkennt (drei-drei-zwei, Atemzug am Ende)
GATES_16 = ("xx.xx.x.xx.xx.x.", "x.xx.xx.x.xx.xx.", "xxx.xxx.xx.xx...", "x.x.xxx.x.x.xx..", "xx.x.xx.xx.x.x..", "x.xxx.x.x.xxx...")


def _f_arp16(geruest, r, laenge, art_r):
    figur, gate = art_r["arp"], art_r.get("gate16") or art_r["gate"] * 4
    raus = []
    for b in range(laenge // 4):
        if _pause_um(geruest, 4 * b, 4):
            continue
        n = _klingt(geruest, 4 * b)
        k0 = sprosse(naechster_akkordton(n["s"]))
        for j in range(4):
            if gate[(4 * b + j) % 16] != "x":
                continue
            raus.append(_n(4 * b + j, 1, leiter_akkord(k0 + figur[j]), a=(j == 0), grund="akkord"))
    return raus


def _f_akkord_arp(geruest, r, laenge, art_r):
    figur = art_r["arp6"]
    schritt_ = art_r["arp_schritt"]
    raus, k0 = [], None
    for i, pos in enumerate(range(0, laenge, schritt_)):
        if _pause_um(geruest, pos, 8):
            continue
        n = _klingt(geruest, pos)
        if pos % 16 == 0 or k0 is None:
            k0 = sprosse(naechster_akkordton(n["s"]))
        raus.append(_n(pos, 1, leiter_akkord(k0 + figur[i % len(figur)]), a=(pos % 8 == 0), grund="akkord"))
    return raus


def _f_ruf(geruest, r, laenge, art_r):
    kern = [n for n in geruest if n["p"] % 4 == 0 or n["d"] >= 3 or n["z"]]
    if len(kern) > laenge / 6 and not any(n["z"] for n in kern):          # (dichte Motive: nur die Töne auf den halben Takten rufen)
        kern = [n for n in kern if n["p"] % 8 == 0] or kern
    raus = []
    for i, n in enumerate(kern):
        bis = kern[i + 1]["p"] if i + 1 < len(kern) else min(laenge, n["p"] + 12)
        if bis - n["p"] < 2 and not n["z"]:
            continue
        s = n["s"] if n["z"] else naechster_akkordton(n["s"])
        vor = raus[-1] if raus else None
        platz = n["p"] >= 2 and (vor is None or n["p"] - 2 - vor["p"] >= 2)
        if platz and art_r["bend"] and not n["z"] and r.random() < 0.75:
            if vor is not None:
                vor["d"] = min(vor["d"], n["p"] - 2 - vor["p"])
            raus.append(_n(n["p"] - 2, 2, s - 1, grund="vorschlag"))
            raus.append(_n(n["p"], min(12, bis - n["p"]), s, g=True, grund="akkord"))
        else:
            raus.append(_n(n["p"], max(1, min(12, bis - n["p"])), s, c=n["c"] if n["z"] else 0, z=n["z"], grund="akkord"))
    return raus


def _f_oktav(geruest, r, laenge, art_r):
    raus = _kopie(geruest)
    wie = art_r["oktav_wie"] if any(n["p"] % 4 == 2 for n in raus) else 0
    for i, n in enumerate(sorted(raus, key=lambda x: x["p"])):
        if (wie == 0 and i % 2 == 1) or (wie == 1 and n["p"] % 4 == 2):
            n["s"] += 7
            n["grund"] = "oktave"
        n["d"] = 1
    return raus


def _f_echo(geruest, r, laenge, art_r):
    """der Ruf in Takt 1 und 3 (die erste Hälfte des Motivs), in Takt 2 und 4 antwortet das Echo: dieselben Töne eine punktierte
    Achtel später und leiser – das letzte Echo kommt nach Hause"""
    raus = []
    for t in range(0, laenge // 16, 2):
        ruf = [dict(n) for n in geruest if 16 * t <= n["p"] < 16 * t + 10]
        for n in ruf:
            n["d"] = min(n["d"], 2)
            raus.append(n)
        for j, n in enumerate(ruf[-3:]):
            p = n["p"] + 16 - (n["p"] - 16 * t) + art_r["echo_ab"] + 3 * j
            if p < 16 * (t + 2):
                raus.append(dict(n, p=p, d=1, a=False, grund="echo", v=0.62))
    if raus:
        letzt = max(raus, key=lambda n: n["p"])
        if not letzt["z"]:
            letzt["s"] = naechster_akkordton(letzt["s"]) if letzt["s"] % 7 not in (0, 2) else letzt["s"]
    return raus


def _f_gatepad(geruest, r, laenge, art_r):
    raus = []
    gate = art_r["gate8"]
    for h in range(laenge // 8):
        if _pause_um(geruest, 8 * h, 8):
            continue
        n = _klingt(geruest, 8 * h)
        s = naechster_akkordton(n["s"])
        for j in range(8):
            if gate[j] == "x":
                raus.append(_n(8 * h + j, 1, s, a=(j == 0), grund="akkord"))
    return raus


def _f_stab(geruest, r, laenge, art_r):
    raus = []
    weg = {k for k in range(16) if r.random() < 0.3}       # (an denselben Stellen jedes Takts – die Figur bleibt erkennbar)
    for n in geruest:
        if n["p"] % 4 and n["c"] == 0 and n["p"] % 16 in weg and n["grund"] == "motiv":
            continue
        raus.append(dict(n, d=1))
    return raus


def _f_rueck(geruest, r, laenge, art_r):
    raus = []
    kern = [n for n in geruest if n["p"] % 8 == 0 or n["d"] >= 4]
    for i, n in enumerate(kern):
        bis = kern[i + 1]["p"] if i + 1 < len(kern) else min(laenge, n["p"] + 8)
        s = n["s"] if n["z"] else naechster_akkordton(n["s"])
        if n["p"] >= 4 and not any(x["p"] + x["d"] > n["p"] - 4 for x in raus):
            raus.append(dict(_n(n["p"] - 4, 2, s, grund="anschwellen"), w=2, v=0.45))
            raus.append(dict(_n(n["p"] - 2, 2, s, grund="anschwellen"), w=3, v=0.7))
        raus.append(_n(n["p"], max(1, min(8, bis - n["p"])), s, g=True, z=n["z"], grund="akkord"))
    return raus


def _f_raser(geruest, r, laenge, art_r):
    """Sechzehntel um die tragende Linie: jeder Schlag umspielt den Ton der Linie (Wechselnoten oder gebrochener Akkord), die Akzente
    wandern im Drei-drei-zwei – schnell, aber man hört die Linie darin"""
    raus = []
    figur = art_r["raser"]
    for b in range(laenge // 4):
        if _pause_um(geruest, 4 * b, 4):
            continue
        n = _klingt(geruest, 4 * b)
        s = naechster_akkordton(n["s"])
        for j in range(4):
            if b % 4 == 3 and j == 3:
                continue                                    # Atemzug am Ende jedes Takts
            art, x = figur[j]
            st = s + x if art == "w" else leiter_akkord(sprosse(s) + x)
            raus.append(_n(4 * b + j, 1, st, a=((4 * b + j) % 8 in (0, 3, 6)), grund="wechselnote" if art == "w" and x else "akkord"))
    return raus


def _f_tragend(geruest, r, laenge, art_r):
    kern = [n for n in geruest if n["p"] % 4 == 0 or n["d"] >= 2 or n["z"]]
    if not kern:
        kern = geruest
    raus = []
    for i, n in enumerate(kern):
        bis = kern[i + 1]["p"] if i + 1 < len(kern) else laenge
        s = n["s"] if n["z"] else (naechster_akkordton(n["s"]) if n["p"] % 4 == 0 else n["s"])
        vor = raus[-1] if raus else None
        raus.append(_n(n["p"], max(1, min(16, bis - n["p"])), s, c=n["c"] if n["z"] else 0, z=n["z"],
                       g=bool(vor and abs(vor["s"] - s) <= 2 and vor["p"] + vor["d"] >= n["p"]), grund="akkord" if s % 7 in AKKORD_STUFEN else "durchgang"))
    for n in raus if art_r.get("atem", True) else ():      # Atemzug (ab 1.40): am Ende jeder Zwei-Takt-Hälfte bleibt ein Achtel frei
        ende = (n["p"] // 32 + 1) * 32 - 2
        if n["p"] < ende < n["p"] + n["d"] and not n["z"]:
            n["d"] = ende - n["p"]
    return raus


def _f_zwitscher(geruest, r, laenge, art_r):
    raus = _kopie(geruest)
    sprung = {k for k in range(16) if k % 4 and r.random() < 0.25}            # Oktavsprünge und Wirbel an festen Stellen im Takt
    wirbel = {k: r.choice([2, 3]) for k in range(16) if r.random() < 0.2}
    for n in raus:
        n["d"] = 1
        if n["p"] % 16 in sprung:
            n["s"] += 7 if n["s"] < 9 else -7
            n["grund"] = "oktave"
        if n["p"] % 16 in wirbel and n["w"] < 2:
            n["w"] = wirbel[n["p"] % 16]
    return raus


def _f_hupe(geruest, r, laenge, art_r):
    raus = _kopie(geruest)
    for n in raus:
        n["d"] = max(2, min(n["d"], 3))
        n["a"] = n["a"] or n["p"] % 4 == 2
    return raus


def _f_singend(geruest, r, laenge, art_r):
    raus = sorted(_kopie(geruest), key=lambda n: n["p"])
    for i, n in enumerate(raus):
        bis = raus[i + 1]["p"] if i + 1 < len(raus) else laenge
        n["d"] = max(n["d"], min(8, bis - n["p"]))
        if i and abs(raus[i - 1]["s"] - n["s"]) <= 2 and raus[i - 1]["p"] + raus[i - 1]["d"] >= n["p"]:
            n["g"] = True
    return raus


def _f_glocke(geruest, r, laenge, art_r):
    raus = []
    for n in sorted(geruest, key=lambda n: n["p"]):
        # Glocken bleiben luftig – dicht beieinander liegende Töne fallen weg. Ein **Zitat** nicht: Dort sind die Einsätze
        # die Vorlage, und ohne sie erkennt man das Stück nicht mehr (tests/melodie_test.py prüft, dass mindestens 60 % der
        # Einsätze stehen bleiben; „Für Elise“ mit Glocken lag bei 54 %).
        if raus and n["p"] - raus[-1]["p"] < 2 and not n.get("z"):
            continue
        raus.append(dict(n, d=min(n["d"], 2), v=0.82))
    return raus


def _f_motiv(geruest, r, laenge, art_r):
    raus = sorted(_kopie(geruest), key=lambda n: n["p"])
    for i, n in enumerate(raus):
        bis = raus[i + 1]["p"] if i + 1 < len(raus) else laenge
        n["d"] = max(1, min(n["d"], bis - n["p"], art_r["gate_max"]))
        if art_r["gleiten"] and i and abs(raus[i - 1]["s"] - n["s"]) in (1, 2, 7) and n["p"] % 4 and r.random() < art_r["gleiten"] * 2:
            n["g"] = True
    return raus


FIGUREN = {"arp16": _f_arp16, "akkord_arp": _f_akkord_arp, "ruf": _f_ruf, "oktav": _f_oktav, "echo": _f_echo, "gatepad": _f_gatepad,
           "stab": _f_stab, "rueck": _f_rueck, "raser": _f_raser, "tragend": _f_tragend, "zwitscher": _f_zwitscher, "hupe": _f_hupe,
           "singend": _f_singend, "glocke": _f_glocke, "motiv": _f_motiv, "loop": _f_motiv, "hypno": _f_motiv}
# Figuren, die ein Zitat so lassen, dass man es erkennt
ZITAT_FIGUREN = ("motiv", "loop", "hypno", "oktav", "hupe", "singend", "tragend", "glocke", "ruf")


# ---- Rollen im Spannungsbogen ----
def _verdichten(noten):
    """Durchgangstöne in größere Lücken (die Figur bleibt, sie wird nur flüssiger)"""
    raus = sorted(_kopie(noten), key=lambda n: n["p"])
    dazu = []
    for a, b in zip(raus, raus[1:]):
        if b["p"] - a["p"] >= 4 and abs(b["s"] - a["s"]) >= 2 and not a["z"]:
            p = a["p"] + (b["p"] - a["p"]) // 2
            p -= p % 2
            if p > a["p"]:
                a["d"] = min(a["d"], p - a["p"])
                dazu.append(_n(p, max(1, b["p"] - p), a["s"] + (1 if b["s"] > a["s"] else -1), grund="durchgang"))
    return sorted(raus + dazu, key=lambda n: n["p"])


GEHALTEN_FORMEN = ([(0, 12), (12, 12), (24, 8)], [(0, 8), (8, 8), (16, 8), (24, 8)], [(0, 16), (16, 16)], [(0, 6), (6, 10), (16, 6), (22, 10)],
                   [(0, 10), (10, 14), (24, 8)], [(0, 14), (14, 10), (24, 8)])


def _gehalten(noten, r=None, laenge=64):
    """Breakdown: der Hook ausgedünnt – seine Gerüsttöne lang und gebunden, **auf den Einsätzen des Hooks** (ab 1.40: je Takt die
    ein, zwei tragenden Töne dort, wo der Hook sie spielt; so bleibt sein Rhythmus zu erkennen). Hat der Hook dort nichts Tragendes,
    die alte Art: Gerüsttöne auf einer festen Form, manche ziehen vorgezogen über die Taktgrenze (Haltebogen)."""
    form = (r or _random).choice(GEHALTEN_FORMEN)
    kern = []
    for t in range(laenge // 16):
        im_takt = sorted((n for n in noten if 16 * t <= n["p"] < 16 * (t + 1)), key=lambda n: n["p"])
        if not im_takt:
            continue
        # der erste Ton des Takts und der gewichtigste danach (lang vor betont vor spät)
        rest = sorted(im_takt[1:], key=lambda n: (-(n["d"] >= 3), n["p"] % 4 != 0, -n["p"]))
        wahl = [im_takt[0]] + [n for n in rest[:1] if n["p"] - im_takt[0]["p"] >= 4]
        kern += sorted(wahl, key=lambda n: n["p"])
    if len(kern) >= max(2, laenge // 32):
        raus = []
        for i, n in enumerate(kern):
            bis = kern[i + 1]["p"] if i + 1 < len(kern) else laenge
            s = n["s"] if n["z"] else naechster_akkordton(n["s"])
            raus.append(_n(n["p"], max(2, min(14, bis - n["p"])), s, c=n["c"] if n["z"] else 0, z=n["z"], g=bool(raus), grund="akkord"))
        return _zu(raus) if not raus[-1]["z"] else raus
    raus = []
    for h in range(0, laenge, 32):
        for p0, d in form:
            p = h + p0
            if _pause_um(noten, p, 8):
                continue
            n = _klingt(noten, p)
            s = n["s"] if n["z"] else naechster_akkordton(n["s"])
            raus.append(_n(p, d, s, c=n["c"] if n["z"] else 0, z=n["z"], g=bool(raus), grund="akkord"))
    return _zu(raus) if raus and not raus[-1]["z"] else raus


# Der Aufbau zitiert den Hook (ab 1.76). Auf False gestellt, baut der Aufbau wieder genau wie bis 1.74 – damit lässt sich
# belegen, dass der neue Stand am übrigen Track nichts ändert (tests/bogen_test.py, Beleg zur Referenz).
AUFBAU_ZITAT = True

# Der Keim des Hooks auf den Haupt-Groove-Plätzen (ab 1.78). Auf False gestellt, bleiben die Plätze 1 und 4 leer wie bis 1.77 –
# damit lässt sich belegen, dass der Rest des Tracks davon unberührt ist. Dub bleibt außen vor: dort ist der Riddim Ton für Ton
# aus der Sammlung, und der Arrangeur lässt ihn ganz in Ruhe (generator.erzeugen).
GROOVE_KEIM = True
GROOVE_KEIM_OHNE = ("Dub",)
# Welche Plätze den Keim bekommen. In der Hip-Hop-Familie **nicht die erste Strophe**: Dort lässt die Maschine mit Absicht
# Platz für die Stimme (tests/kern_test.py: „Strophe ohne Melodie“) – ein Rap-Vers gehört dem Text, nicht dem Lead. Die zweite
# Strophe trägt den Keim trotzdem.
GROOVE_KEIM_PLAETZE = {"Hip-Hop": (4,), "Dubstep": (4,), "Glitch-Hop": (4,)}
GROOVE_KEIM_PLAETZE_STD = (1, 4)
# Wie dicht der Keim höchstens sein darf – Anschläge je Takt, je Stil-Familie. Vier ist der Regelfall: So bleibt der Hauptteil
# deutlich unter dem Drop. Die ruhigen Stile bekommen nur einen Hauch (dort trägt die Fläche, und ein Teil vor dem Drop wurde
# sonst zu laut – tests/liedteil_test.py). Die Hip-Hop-Familie behält ihre eigene Grenze aus dem Arrangeur (sechs): Ihre Hooks
# sind kurz, und ein auf vier gekürzter Keim hatte mit dem Hook zu wenige gemeinsame Einsätze – das Genre verlangt aber, dass
# die Variationen zum Motiv gehören (tests/genre_identitaet_test.py, „die Melodie ist ein Motiv“).
KEIM_DICHTE = {"ruhig": 2, "hiphop": 6, "dub": 2}
KEIM_DICHTE_STD = 4


def _steigend_1_74(noten, r, dicht=False):
    """Der Aufbau bis 1.74: der Anfang des Motivs viermal, jedes Mal eine Stufe höher und dichter."""
    zelle = [n for n in noten if n["p"] < 8] or sorted(noten, key=lambda n: n["p"])[:2]
    p0 = min(n["p"] for n in zelle)
    raus = []
    for c, hoch in enumerate((0, 2, 4, 7)):
        for n in zelle:
            p = 8 * c + n["p"] - p0
            if p >= 30 or (c < 2 and not dicht and p % 4):
                continue
            raus.append(dict(n, p=p, d=1 if dicht else min(n["d"], 2), s=n["s"] + hoch, c=0 if not n["z"] else n["c"], grund="aufbau"))
    return raus


def _steigend2_1_74(noten, roll):
    """Der zweite Aufbau bis 1.74: eine reine Treppe aus der Akkord-Leiter, ohne Bezug zum Thema."""
    k0 = sprosse(naechster_akkordton(min(noten, key=lambda n: n["p"])["s"])) if noten else 0
    raus = []
    for i in range(0, 30, 1 if roll else 2):
        k = k0 + i // 8 + [0, 1, 0, 2][(i if roll else i // 2) % 4]
        raus.append(_n(i, 1, leiter_akkord(k), a=i % 4 == 0, grund="aufbau"))
    return raus


def _sprossen_hoch(stufe, chrom, mal=1):
    """Eine Stufe um `mal` Akkord-Sprossen heben – ein Akkordton bleibt dabei ein Akkordton (Grundton → Terz → Quinte → Oktave).

    Bis 1.74 hob der Aufbau die Töne um **diatonische** Stufen (+2, +4, +7). Dabei wird aus der Quinte die Septime: gemessen
    sank der Anteil begründeter Töne. Über die Akkord-Leiter zu gehen ist auch musikalisch das, was ein Aufbau tut – er steigt
    durch den Akkord."""
    if chrom:
        return stufe + 2 * mal                              # (chromatische Durchgänge bleiben Durchgänge)
    return leiter_akkord(sprosse(stufe) + mal)              # Töne ohne Akkordbezug landen dabei **auf** der Leiter: ein Aufbau
                                                            # steigt durch den Akkord, da hat eine Sexte nichts verloren.


import os as _os
AUFBAU_VIER = _os.environ.get("TM_AUFBAU_VIER", "1") != "0"   # ab 1.93: Der Aufbau läuft über vier Takte statt zwei


def _vier(stil=None):
    """Trägt dieser Stil den vier Takte langen Aufbau? (die Ausnahmen stehen in `modell.AUFBAU_VIER_AUS`)"""
    return AUFBAU_VIER and (stil is None or stil not in AUFBAU_VIER_AUS)


KEIM3_SCHLAG = _os.environ.get("TM_KEIM3", "1") != "0"      # ab 1.94: Platz 5 dünnt je Schlag aus statt je Takthälfte
AUFBAU_OKTAVE = 3 if _os.environ.get("TM_AUFBAU_OKTAVE", "1") != "0" else 2   # ab 1.94: zweite Aufbau-Hälfte eine Oktave höher


def _nur_zwei(noten):
    """Für die Stile ohne den langen Aufbau: nur die ersten zwei Takte – genau die Töne, die `_vier_takte` schon hatte."""
    return [n for n in noten if n["p"] < 32]
# (Schalter für den Beleg, siehe generator.AUFBAU_VIER_KETTE: TM_AUFBAU_VIER=0 würfelt wieder wie 1.92.)


def _vier_takte(raus, dicht):
    """Aus zwei Takten Aufbau vier machen (ab 1.93): dieselbe Gestalt noch einmal, zwei Akkord-Sprossen höher und dichter.

    Warum: Von allen Rollen war der Aufbau die **einzige**, deren Melodie nur zwei Takte lang ist – Hook, Hook-Variante,
    Gipfel und die gehaltenen Rollen laufen längst über 64 Schritte, also vier Takte über zwei Durchläufe des Musters. Ein
    Aufbau-Teil ist aber sechs bis zehn Takte lang. Die Folge war der Fehler, den der Nutzer gemeldet hat: „dieser Aufbautakt
    läuft zweimal“. Jetzt steigt die Linie über vier Takte durch – Takt 1 der Hook, Takt 2 eine Sprosse höher, Takt 3 und 4
    zwei Sprossen darüber und dichter. Die letzten beiden Schritte bleiben frei; dort sitzt der Einschlag."""
    if not raus:
        return raus
    # Wie weit die zweite Hälfte steigt, hängt davon ab, wie hoch die Linie ohnehin schon liegt: Reicht ihr höchster Ton
    # schon über die neunte Stufe hinaus, bleibt sie, wo sie ist – sonst rutscht sie über die Lage, die der Stil verträgt
    # (gemessen Hi-Tech, dessen „Zwitscher“ von Haus aus hoch sitzt: 95 % der Töne lagen im Mittel bei MIDI 87,8 statt
    # höchstens 85,0, und 45 % der Würfe reichten über E6 – tests/synth_bann_test.py). Dann trägt die zweite Hälfte die
    # Steigerung über Dichte und Anschlag; die Töne sind dieselben, das Thema bleibt also hörbar. Die Grenze liegt bei
    # der neunten Stufe und nicht tiefer, weil sonst auch Linien unten blieben, über denen noch eine Oktave Luft ist
    # (tests/melodie_test.py: „keine liegt tief, obwohl oben noch eine Oktave Luft ist“, Synthwave Saat 4).
    hoch = AUFBAU_OKTAVE
    if AUFBAU_OKTAVE == 3 and max((n["s"] for n in raus), default=0) >= 9:
        hoch = 0                                           # (hängt am selben Schalter: TM_AUFBAU_OKTAVE=0 würfelt wie 1.93)
    zweite = []
    for n in raus:
        q = n["p"] + 32
        if q >= 62:
            continue
        # Drei Akkord-Sprossen = eine **Oktave**: Grundton → Terz → Quinte → Oktave. Damit bleiben die Tonklassen dieselben,
        # das Thema ist in der zweiten Hälfte also weiter zu hören (werkzeug/liedgefuehl.py, Maß „thema“) – und eine Oktave
        # nach oben ist ohnehin die Geste, die ein Aufbau macht. Mit zwei Sprossen (bis 1.93) wurde aus dem Grundton die
        # Quinte: gemessen trug der Aufbau das Thema dann in 41 von 116 Würfen nicht mehr (mit Oktave: wie vorher).
        zweite.append(dict(n, p=q, d=max(1, min(n["d"], 62 - q)), s=_sprossen_hoch(n["s"], n["c"], hoch), grund="aufbau"))
    zweite = [x for x in _verdichten(zweite) if x["p"] < 62] if not dicht else zweite
    return raus + zweite


def _steigend(noten, r, dicht=False):
    """Aufbau: **erst der Hook selbst, dann steigt er** (ab 1.76).

    Vorher nahm der Aufbau nur die ersten acht Schritte des Motivs und schob sie viermal eine Sprosse höher. Gemessen war das
    Thema darin fast nie wiederzuerkennen (9 % der Aufbau-Variationen, gegen 93 % im Drop): Eine halbe Takt-Zelle, viermal
    versetzt, ist kein Zitat mehr. Ein fertig produzierter Track macht es umgekehrt – im Aufbau hört man das Thema kommen,
    darum wartet man auf den Drop. Jetzt steht im ersten Takt **ein ganzer Takt des Hooks unverändert** (gleiche Einsätze,
    gleiche Tonschritte), im zweiten derselbe Takt zwei Sprossen höher und dichter. Die letzten zwei Schritte bleiben frei –
    dort sitzt der Einschlag."""
    if not AUFBAU_ZITAT:
        return _steigend_1_74(noten, r, dicht)
    zelle = [n for n in sorted(noten, key=lambda n: n["p"]) if n["p"] < 16]
    if len(zelle) < 3:
        # Ein dünner Hook (Ruf, Oktav-Hook, tragende Linie) hat im ersten Takt nur zwei Töne – daraus wird kein hörbares Zitat.
        # Dann trägt der Aufbau **zwei Takte des Hooks**: der erste unverändert, im zweiten steigen seine Töne (ab 1.76).
        zwei = [n for n in sorted(noten, key=lambda n: n["p"]) if n["p"] < 32]
        if len(zwei) >= 3:
            # **Nicht** auf den ersten Ton schieben: wo der Hook im Takt steht (Auftakt, Off-Beat), gehört zu ihm.
            p0 = 16 * (min(n["p"] for n in zwei) // 16)
            raus = []
            for n in zwei:
                q = n["p"] - p0
                if q >= 30:
                    continue
                hoch = 1 if q >= 16 else 0
                raus.append(dict(n, p=q, d=max(1, min(n["d"], 30 - q)), s=_sprossen_hoch(n["s"], n["c"], hoch) if hoch else n["s"],
                                 c=n["c"], grund="motiv" if not hoch else "aufbau"))
            if dicht:
                raus = [x for x in _verdichten(raus) if x["p"] < 30]
            return _vier_takte(raus, dicht) if AUFBAU_VIER else raus
    if len(zelle) < 2:                                     # (ein Hook, der erst im zweiten Takt anfängt: wie bisher die ersten Töne)
        zelle = [n for n in noten if n["p"] < 8] or sorted(noten, key=lambda n: n["p"])[:2]
    p0 = min(n["p"] for n in zelle)
    breit = max(n["p"] for n in zelle) - p0 + 1
    takt0 = 16 * (min(n["p"] for n in zelle) // 16)         # der Takt, in dem die Zelle steht (ihre Lage im Takt bleibt erhalten)
    if breit <= 8:                                         # eine halbe Zelle: viermal, wie bisher – sonst stünde der halbe Takt leer
        raus = []
        for c, hoch in enumerate((0, 0, 1, 2)):            # (die ersten beiden Male unverändert: das Thema darf ankommen)
            for n in zelle:
                p = 8 * c + n["p"] - p0
                if p >= 30 or (c < 1 and not dicht and p % 4):
                    continue
                raus.append(dict(n, p=p, d=1 if dicht else min(n["d"], 2),
                                 s=_sprossen_hoch(n["s"], n["c"], hoch) if hoch else n["s"], c=n["c"],
                                 grund="aufbau" if c else "motiv"))
        return _vier_takte(raus, dicht) if AUFBAU_VIER else raus
    raus = []
    for c, hoch in enumerate((0, 1)):                      # Takt 1: der Hook, Takt 2: derselbe Takt eine Akkord-Sprosse höher
        for n in zelle:
            p = 16 * c + n["p"] - takt0
            if p >= 30:
                continue
            d = min(n["d"], 30 - p)
            raus.append(dict(n, p=p, d=max(1, d if not (dicht and c) else min(d, 2)),
                             s=_sprossen_hoch(n["s"], n["c"], hoch) if hoch else n["s"],
                             c=n["c"], grund="motiv" if not hoch else "aufbau"))
    if dicht:
        raus = [n for n in _verdichten(raus) if n["p"] < 30]
    return _vier_takte(raus, dicht) if AUFBAU_VIER else raus


def _atmen(noten, laenge, ab=26):
    """Atemzug am Ende jeder Zwei-Takt-Phrase (die letzte Viertel bleibt frei): dort antwortet der Bass"""
    raus = []
    for n in noten:
        rel = n["p"] % 32
        if rel >= ab and not n["z"]:
            continue
        n = dict(n)
        if rel < ab and rel + n["d"] > ab:
            n["d"] = ab - rel
        raus.append(n)
    return raus


def _steigend2(noten, roll):
    """Der zweite Aufbau (Platz 12): **ein Takt Hook, dann die Leiter hinauf** (ab 1.76).

    Bis 1.74 war das hier eine reine Tonleiter-Treppe ohne jeden Bezug zum Thema – im Aufbau lief also etwas, das im Rest des
    Liedes nicht vorkommt. Jetzt steht im ersten Takt der Hook (unverändert, damit man ihn hört), im zweiten die steigende
    Treppe zum Drop. So unterscheidet sich dieser Aufbau weiter hörbar von Platz 9 (dort steigt der Hook selbst), bleibt aber
    Teil desselben Stücks."""
    if not AUFBAU_ZITAT:
        return _steigend2_1_74(noten, roll)
    zelle = [n for n in sorted(noten, key=lambda n: n["p"]) if n["p"] < 16]
    if len(zelle) < 3:                                     # dünner Hook: zwei Takte zitieren, danach erst die Treppe (ab 1.76)
        zelle = [n for n in sorted(noten, key=lambda n: n["p"]) if n["p"] < 32][:6]
    k0 = sprosse(naechster_akkordton(min(noten, key=lambda n: n["p"])["s"])) if noten else 0
    raus = []
    if len(zelle) >= 2:
        p0 = 16 * (min(n["p"] for n in zelle) // 16)        # (auf den Takt, nicht auf den ersten Ton: der Auftakt gehört zum Hook)
        for n in zelle:
            p = n["p"] - p0
            raus.append(dict(n, p=p, d=max(1, min(n["d"], 32 - p)), grund="motiv"))
        k0 = sprosse(naechster_akkordton(max(zelle, key=lambda n: n["p"])["s"]))
        ab = 16 if max(n["p"] for n in zelle) < 16 else 24      # (zwei zitierte Takte: nur das letzte halbe Takt steigt)
    else:
        ab = 0
    for i in range(ab, 30, 1 if roll else 2):
        k = k0 + (i - ab) // 8 + [0, 1, 0, 2][((i - ab) if roll else (i - ab) // 2) % 4]
        raus.append(_n(i, 1, leiter_akkord(k), a=i % 4 == 0, grund="aufbau"))
    return raus


def rolle_noten(rolle, ger, ger2, r, fig, stil, oktavantwort=False):
    """→ (Noten, Länge der Melodie-Spur, Figur)"""
    def takte(noten, welche):
        return [dict(n) for n in noten if n["p"] // 16 in welche]
    roll = stil in ROLL_STILE
    if rolle == "hook":
        return ger, 64, fig
    if rolle == "hook_var":
        neu = _kopie(ger2)
        if oktavantwort or (r.random() < 0.35 and max(n["s"] for n in neu) <= 7):
            for n in neu:
                if n["p"] // 16 in (1, 3):
                    n["s"] += 7
        return neu, 64, fig
    if rolle == "hook_dicht":
        return _verdichten(ger), 64, fig
    if rolle == "gipfel":
        hoch = max(n["s"] for n in ger) <= 7
        neu = _transp(ger, 7) if hoch else _verdichten(ger)          # (liegt der Hook schon hoch: dichter statt höher)
        for n in neu:
            n["a"] = n["a"] or n["p"] % 4 == 0
        if stil == "Psycore" or (fig == "tragend" and roll):
            return neu, 64, "raser"
        return neu, 64, fig
    if rolle == "keim":
        return takte(ger, (0, 2)), 64, fig
    if rolle == "keim2":
        raus = takte(ger, (0, 2))
        for t in (1, 3):
            erst = sorted(takte(ger, (t,)), key=lambda n: n["p"])[:1]
            raus += [dict(n, d=8) for n in erst]
        return raus, 64, fig
    if rolle == "keim3":
        # Dünner als „keim“, aber über den ganzen Takt verteilt: jeder zweite Ton, die Eins jedes Takts bleibt immer. Bis 1.93
        # blieb hier nur die **erste Takthälfte** stehen – damit verschwand das Thema aus der zweiten, und gemessen trug
        # Platz 5 das Thema in 8 von 12 Synthwave-Würfen nicht mehr (werkzeug/liedgefuehl.py, Maß „thema“: 86,5 %). Der Platz
        # soll ausdünnen, nicht abbrechen: So bleibt die Gestalt des Themas über den Takt erkennbar.
        roh = sorted(takte(ger, (0, 2)), key=lambda n: n["p"])
        if not KEIM3_SCHLAG:                               # (Schalter für den Beleg: wie bis 1.93)
            return [n for n in roh if n["p"] % 16 < 8], 64, fig
        erste = {}
        for n in roh:                                      # je Schlag der erste Ton – so bleibt jeder Schlag des Themas besetzt
            erste.setdefault(n["p"] // 4, n)
        return list(erste.values()), 64, fig
    if rolle == "gehalten":
        return _gehalten(ger, r), 64, "tragend"
    if rolle == "steigend":
        # ab 1.76: der Aufbau behält die **Figur des Leads** (Oktav-Hook bleibt ein Oktav-Hook, Acid bleibt Acid). Vorher wurde
        # hier auf „motiv“ gestellt – dann spielte der Aufbau zwar die Töne des Hooks, aber in einer anderen Gestalt, und
        # gemessen war das Thema nicht wiederzuerkennen. Die Figuren, die ganze vier Takte brauchen, bleiben ausgenommen.
        return (_steigend(ger, r) if _vier(stil) else _nur_zwei(_steigend(ger, r))), (64 if _vier(stil) else 32), (fig if fig not in ("echo", "rueck", "akkord_arp") else "motiv") if AUFBAU_ZITAT else (
            fig if fig in ("arp16", "raser", "gatepad") else "motiv")
    if rolle == "steigend2":
        if fig in ("tragend", "singend", "ruf", "glocke"):
            return (_steigend(ger, r, dicht=True) if _vier(stil) else _nur_zwei(_steigend(ger, r, dicht=True))), \
            (64 if _vier(stil) else 32), fig if AUFBAU_ZITAT else "motiv"
        return (_vier_takte(_steigend2(ger, roll and stil != "Psycore"), True) if _vier(stil)
                else _nur_zwei(_steigend2(ger, roll and stil != "Psycore"))), \
            (64 if _vier(stil) else 32), (fig if fig not in ("echo", "rueck", "akkord_arp") else "motiv") if AUFBAU_ZITAT else "motiv"
    if rolle == "anfang":
        if stil in ("Synthwave", "Darkwave"):             # (die Wellen beginnen mit dem ganzen Arpeggio bzw. der ganzen Linie über der Fläche)
            return _kopie(ger), 64, fig
        raus = []
        for t in (0, 1, 2, 3):
            erst = sorted(takte(ger, (t,)), key=lambda n: n["p"])[:1]
            raus += [dict(n, d=12) for n in erst]
        return raus, 64, "tragend"
    if rolle == "ausklang":
        raus = takte(ger, (0,))
        raus.append(_n(16, 14, 0, grund="schluss"))
        return raus, 32, "singend"
    return ger, 64, fig


# ---- Jede Note hat einen Grund ----
def richten(noten, skala, roll_bass=None, bass_ton=None, reibt=None, akkord_schritte=0):
    """Betonte Zählzeiten (Viertel) tragen Akkordtöne; dazwischen nur Durchgänge, Wechselnoten und Vorhalte, die sich im nächsten Ton
    um höchstens zwei Stufen (chromatisch: einen Halbton) auflösen. Was keinen Grund hat, rückt auf den nächsten Akkordton.
    Vorher: keine einzelne Note auf einem ungeraden Sechzehntel, auf dem der Bass eine Nebennote spielt (über dem rollenden Psy-Bass
    sonst ein Zufallstreffer zwischen den Bass-Tönen) – sie rückt aufs Achtel. Danach kein Halbton gegen den klingenden Bass auf
    einem Schlag und die Kontur (kein Sprung über die Quinte außer der Oktave)."""
    noten = sorted((dict(n) for n in noten), key=lambda n: n["p"])
    # 1. Raster gegen den Bass
    if roll_bass:
        belegt = {n["p"] for n in noten}
        for n in list(noten):
            p = n["p"]
            if p % 2 and (p - 1) not in belegt and (p + 1) not in belegt and (p % 32) in roll_bass and n["grund"] not in ("dreier",) and not n["z"]:
                for q in (p - 1, p + 1):
                    if q not in belegt and q >= 0:
                        belegt.discard(p)
                        belegt.add(q)
                        n["p"] = q
                        break
                else:
                    noten.remove(n)
                    belegt.discard(p)
        noten.sort(key=lambda n: n["p"])
    # 2. Gründe
    for _ in range(2):
        for i, n in enumerate(noten):
            if n["z"] or n["grund"] == "reibung":
                continue
            stark = n["p"] % 4 == 0
            if ist_akkordton(n["s"], n["c"]):
                if n["grund"] in ("motiv", "durchgang", "wechselnote", "vorhalt"):
                    n["grund"] = "akkord"
                continue
            nach = noten[i + 1] if i + 1 < len(noten) else None
            vor = noten[i - 1] if i else None
            if not stark:
                if n["c"]:
                    if nach and abs(halbton(nach["s"], nach["c"], skala) - halbton(n["s"], n["c"], skala)) == 1:
                        n["grund"] = "chromatisch"
                        continue
                elif nach and abs(nach["s"] - n["s"]) <= 2 and (ist_akkordton(nach["s"], nach["c"]) or nach["z"]):
                    n["grund"] = "vorhalt" if abs(nach["s"] - n["s"]) == 1 else "durchgang"
                    continue
                elif vor and nach and abs(vor["s"] - n["s"]) <= 2 and abs(nach["s"] - n["s"]) <= 2:
                    n["grund"] = "durchgang"
                    continue
            n["s"] = naechster_akkordton(n["s"], 1 if (nach and nach["s"] > n["s"]) else 0)
            n["c"] = 0
            n["grund"] = "akkord"
    # 3. kein Halbton gegen den klingenden Bass auf einem Schlag (der Bass spielt auch Quinten, Septimen, Durchgänge)
    if reibt is None:
        def reibt(ton, b):
            return (ton - b) % 12 in (1, 11)

    def _stellen(n):
        """Wo dieser Ton gegen den Bass geprüft wird: sein Anschlag auf einem Schlag – und die Akkordgrenze, an der ihn
        generator.an_akkorden_teilen neu anschlägt, wenn er darüber hinaus klingt (ab 1.59; dort entstand die Reibung,
        nachdem der Haken nicht mehr immer auf der Eins beginnt)."""
        raus = [] if n["p"] % 4 else [n["p"]]
        if akkord_schritte >= 1:
            g = ((n["p"] // akkord_schritte) + 1) * akkord_schritte
            if n["p"] < g < n["p"] + max(1, int(n["d"])):
                raus.append(g)
        return raus

    def entreiben():
        if not bass_ton:
            return
        for n in noten:
            if n["z"] or n["grund"] == "reibung":
                continue
            for pos in _stellen(n):
                b = bass_ton.get(pos % 32)
                if b is None or not reibt(halbton(n["s"], n["c"], skala), b):
                    continue
                k = sprosse(naechster_akkordton(n["s"]))
                for kk in (k + 1, k - 1, k + 2, k - 2):
                    kand = leiter_akkord(kk)
                    if all(not reibt(halbton(kand, 0, skala), bass_ton.get(q % 32)) for q in _stellen(n) if bass_ton.get(q % 32) is not None):
                        n["s"], n["c"], n["grund"] = kand, 0, "akkord"
                        break
                break
    entreiben()
    # 4. Kontur
    vor = None
    for n in noten:
        if vor is not None and not n["z"]:
            d = halbton(n["s"], n["c"], skala) - halbton(vor["s"], vor["c"], skala)
            while abs(d) > 7 and abs(d) != 12:
                n["s"] += -7 if d > 0 else 7
                d = halbton(n["s"], n["c"], skala) - halbton(vor["s"], vor["c"], skala)
        vor = n
    # 5. noch einmal gegen den Bass (ab 1.59): der Kontur-Ausgleich in Schritt 4 klappt Töne um eine Oktave oder eine Quinte –
    # dabei konnte er auf einem Schlag eine neue Reibung aufmachen (gemessen in Synthwave, Hip-Hop und Glitch-Hop: 1,3 bis 2,3 %
    # statt höchstens 1 %). Die Umklappung ändert die Stufe, nicht die Gestalt – darum darf hier noch einmal gerichtet werden.
    entreiben()
    return noten


def schreiben(mu, noten, laenge, skala, staerke=1.0, lage=0):
    """Noten in die Melodie-Spur (intern 5) eines Musters – 64 Schritte = vier Takte über zwei Durchläufe"""
    sp = [None] * len(mu["spuren"][5])
    ende = laenge
    noten = sorted(noten, key=lambda n: n["p"])
    for i, n in enumerate(noten):
        p = n["p"]
        if not 0 <= p < ende or sp[p]:
            continue
        bis = noten[i + 1]["p"] if i + 1 < len(noten) else ende
        d = max(1, min(16, n["d"], max(1, bis - p) if n["grund"] != "echo" else n["d"]))
        v = 116 if p % 16 == 0 else (108 if p % 4 == 0 else (98 if p % 2 == 0 else 90))
        if n["a"]:
            v += 8
        v = int(max(40, min(127, v * staerke * n.get("v", 1.0))))
        sp[p] = [v, halbton(n["s"], n["c"], skala) + lage, d, 100, int(n["w"]), 1 if n["g"] else 0, 0]
    mu["spuren"][5] = sp
    tl = list(mu.get("tlen") or [0] * 8)
    tl[5] = laenge if laenge != mu["len"] else 0
    mu["tlen"] = tl


# ---------------------------------------------------------------------------------------------------------
# Harmonischer Plan, Klang, Satz
# ---------------------------------------------------------------------------------------------------------
# Wie oft ein Stil über einem Orgelpunkt spielt (der Bass bleibt auf dem Grundton, die Melodie trägt die Bewegung)
ORGELPUNKT = {"Psytrance": 0.3, "Dark Psy": 0.45, "Psycore": 0.3, "Hi-Tech": 0.35, "Psy-Bounce": 0.2, "Techno": 0.3, "Acid": 0.3,
              "Dub-Techno": 0.4}


def _stufen_wert(skala, i):
    st = SKALEN.get(skala) or MOLL
    i %= len(st)
    return st[i] - (12 if i >= 4 else 0)


def harmonie(p, stil, r, zitat=None):
    """Die Akkordfolge für die Melodie zurechtlegen: Orgelpunkt (Psy, Techno, Zitate – die Vorlage bringt ihre eigene Bewegung) oder die
    gewürfelte Folge ohne verminderte Akkorde (deren Quinte reibt am Bass)."""
    ak = p.get("akkorde")
    if not isinstance(ak, dict) or ak.get("fest"):          # („fest“: die Folge gehört zu einem ausgeschriebenen Riddim – Dub ab 1.35)
        return
    skala = p.get("skala") or "Moll"
    st = SKALEN.get(skala) or MOLL
    if zitat or r.random() < ORGELPUNKT.get(stil, 0.0):
        ak["stufen"] = [0] * 8
        ak["n"] = 1
        return
    if len(st) != 7:
        return
    neu = []
    for v in ak.get("stufen", [0] * 8):
        vm = int(v) % 12
        if vm in st:
            i = st.index(vm)
            if (st[(i + 4) % 7] - st[i]) % 12 != 7:                # verminderter Dreiklang: auf die Nachbarstufe mit reiner Quinte
                for j in (i - 1, i + 1, 0):
                    if (st[(j + 4) % 7] - st[j % 7]) % 12 == 7:
                        v = _stufen_wert(skala, j)
                        break
        neu.append(int(v))
    ak["stufen"] = neu


def klang_setzen(p, stil, art, r):
    """Der Lead-Klang passend zur Lead-Art (nur Synth-Melodien) – ohne dem Stil seine Handschrift zu nehmen"""
    q = p["spuren"][5]["p"]
    if float(q.get("typ", 0)) < 0.5:
        return
    for k, v in (LEADARTEN.get(art, {}).get("klang") or {}).items():
        if isinstance(v, tuple):
            v = r.choice(v) if k in ("chord", "wave") else round(r.uniform(*v), 3)
        q[k] = v
    if int(float(q.get("wave", 0))) == 3:                 # das Dreieck hat von sich aus kaum Obertöne: die leicht verstimmte Säge daneben
        q["fat"] = max(float(q.get("fat", 0.0)), 0.75)    # („Fett“) gibt ihm Glanz – ein weicher Körper, der trotzdem durchkommt
    if stil == "Acid":                                    # die 303: Resonanz und Gleiten bleiben (ab 1.46 etwas zahmer: 0,68 statt 0,74 –
        # die Spitze deckelt ohnehin der Kern, und wer „scharf“ verbannt hat, bekommt sie über generator.synth_bann kernig)
        q.update(res=max(float(q.get("res", 0)), 0.68), glide=max(float(q.get("glide", 0)), 0.28), chord=0)
    if stil in ("Ambient-Techno", "Dub-Techno"):         # nichts quietscht
        q["res"] = min(float(q.get("res", 0)), 0.5)
    if stil == "Techno":
        q["glide"] = 0.0
    if stil == "Hi-Tech":
        q["res"] = max(float(q.get("res", 0)), 0.5)
    if stil == "Psycore" and LEAD_DECKE:
        # (ab 1.101) „knatschig“: Langes Gleiten von Ton zu Ton und eine Filter-Hüllkurve, die weit durch 1–3 kHz fährt, machen
        # zusammen das quengelnde „Wäh“. Beides bleibt als Farbe, aber gebremst – die Melodie soll tragen, nicht quengeln.
        q["glide"] = min(float(q.get("glide", 0)), 0.2)
        q["envmod"] = min(float(q.get("envmod", 0.3)), 0.38)
        q["res"] = min(float(q.get("res", 0.1)), 0.5)


def _okt_und_lage(p, noten, art, skala):
    """Oktavlage des Synths (bzw. Verschiebung der Töne bei einem Instrument): die Melodie liegt um ihre Ziel-Höhe, deutlich über dem Bass"""
    if not noten:
        return 0
    gt = int(p.get("grundton", 0)) % 12
    toene = sorted(halbton(n["s"], n["c"], skala) for n in noten)
    mitte = toene[len(toene) // 2]
    ziel = LEADARTEN.get(art, {}).get("ziel", 66)
    q = p["spuren"][5]["p"]
    if float(q.get("typ", 0)) >= 0.5:
        okt = max(1, min(3, int(round((ziel - 36 - gt - mitte) / 12.0))))
        bass_hoch = 36 + gt + 12 * int(float(p["spuren"][4]["p"].get("okt", 0))) + 12
        while okt < 3 and 36 + gt + 12 * okt + toene[0] < bass_hoch + 7:
            okt += 1
        q["okt"] = okt                                    # (ob die fertige Linie zu hoch liegt, prüft _lage_deckeln an den geschriebenen Tönen)
        return 0
    try:
        import klang
        import generator
        m = klang.merkmal(generator._kennung(p["spuren"][5])) or {}
        basis = float(m.get("ton")) + float(q.get("tune", 0))
    except Exception:
        return 0
    return max(-24, min(24, 12 * int(round((ziel - basis - mitte) / 12.0))))


def _lage_deckeln(p):
    """(ab 1.46) Die fertige Synth-Melodie soll nicht dauerhaft über C6 liegen: gemessen reichten die Figuren (Oktavsprünge, Wirbel)
    bis D7 – dort klingt jeder Synth schrill. Liegt sie zu hoch, eine Oktave tiefer – aber nur, wenn sie dann noch eine Melodie
    bleibt: ihre Mitte nicht unter Gis4 und ihre tiefen Töne klar über dem Bass (sonst mulmt sie bei 200–400 Hz; gemessen an
    Psytrance, Saat 24). Einzelne Spitzentöne dürfen bleiben (es zählt, wo 95 % der Töne liegen); was sehr weit gespannt ist,
    bleibt oben – dort nimmt der Kern die Höhe zurück (Pegel über die Lage). Die Noten selbst ändern sich nicht."""
    q = p["spuren"][5]["p"]
    toene = sorted(int(s[1]) for mu in p["muster"][:13] for s in mu["spuren"][5][:mu["len"]] if s)
    if len(toene) < 2:
        return
    if float(q.get("typ", 0)) < 0.5:
        return
    gt = int(p.get("grundton", 0)) % 12
    hoch, mitte, tief = toene[int(0.95 * (len(toene) - 1))], toene[len(toene) // 2], toene[int(0.1 * (len(toene) - 1))]
    okt = int(float(q.get("okt", 1)))
    bass_hoch = 36 + gt + 12 * int(float(p["spuren"][4]["p"].get("okt", 0))) + 12
    while (okt > 1 and 36 + gt + 12 * okt + hoch > LEAD_HOCH + 2 and 36 + gt + 12 * (okt - 1) + tief >= bass_hoch + 5
           and 36 + gt + 12 * (okt - 1) + mitte >= LEAD_MITTE_TIEF):
        okt -= 1
    # … und ab 1.81 dieselbe Grenze nach oben: Liegt die Mitte der **geschriebenen** Linie unter Gis4, obwohl oben noch eine
    # Oktave Luft ist, steht ihr Grundton im Mulm-Band (200–400 Hz) – dort deckt sie Bass und Kick zu. Die Lage wird hier
    # entschieden, nicht in _okt_und_lage: Dort stehen erst die Gerüsttöne, hier die fertige Figur mit allen Sprüngen.
    while (MITTE_HEBEN and okt < 3 and 36 + gt + 12 * okt + mitte < LEAD_MITTE_TIEF
           and 36 + gt + 12 * (okt + 1) + hoch <= LEAD_HOCH + 2):
        okt += 1
    q["okt"] = okt


# Die Decke der Synth-Melodie (ab 1.101). _lage_deckeln prüft, wo 95 % der Töne der kurzen MUSTER liegen, und schiebt höchstens die
# ganze Spur. Gespielt werden aber die langen Bögen, und die entstehen danach: Ihr Höhepunkt steigt bis zur neunten Stufe, der
# Gipfel-Platz legt noch eine Oktave darauf. Gemessen über 60 Würfe lagen in Psycore 15 % aller Bogen-Töne über C6 und 266 Töne
# über C7 – das war das Schrille. Darum bekommt jede fertige Linie dieselbe Decke: Was darüber liegt, kommt eine Oktave herunter –
# möglichst die ganze Zwei-Takt-Phrase am Stück (die Linie behält ihre Form), sonst nur die Spitzen.
# (Schalter für den Beleg: TM_LEAD_DECKE=0 lässt alles, wie es bis 1.100 war.)
LEAD_DECKE = _os_leads.environ.get("TM_LEAD_DECKE", "1") != "0"


def decke(p, toene, ein_gipfel=False, nur_spitzen=False):
    """toene: {Schritt: Schritt-Liste} oder Liste mit Lücken – senkt die Töne über der Decke an Ort und Stelle. → wie viele
    ein_gipfel: (lange Bögen) der höchste Ton bleibt der einzige höchste – sonst verlöre der Bogen seinen Höhepunkt"""
    q = p["spuren"][5]["p"]
    if not LEAD_DECKE or float(q.get("typ", 0)) < 0.5:
        return 0
    basis = 36 + int(p.get("grundton", 0)) % 12 + 12 * int(float(q.get("okt", 1))) + float(q.get("tune", 0))
    bass_hoch = 36 + int(p.get("grundton", 0)) % 12 + 12 * int(float(p["spuren"][4]["p"].get("okt", 0))) + 12
    eintraege = sorted(((int(k), s) for k, s in (toene.items() if isinstance(toene, dict) else enumerate(toene)) if s), key=lambda e: e[0])
    grenze, n = LEAD_HOCH + 2, 0
    boden = max(bass_hoch + 2, 55)                         # (G3, 196 Hz: tiefer nähme der Hochpass der Spur den Grundton weg)
    spitze = max((s for _, s in eintraege), key=lambda s: s[1], default=None)
    phrasen = {}
    for k, s in eintraege:
        phrasen.setdefault(k // 32, []).append(s)
    for im in phrasen.values():
        for _ in range(4):
            hohe = [s for s in im if basis + s[1] > grenze]
            if not hohe:
                break
            lagen_ = sorted(basis + s[1] for s in im)
            ganz = not nur_spitzen and lagen_[0] - 12 >= boden and lagen_[len(lagen_) // 2] - 12 >= LEAD_MITTE_TIEF - 6
            for s in (im if ganz else hohe):
                s[1] -= 12
                n += 1
    if n and ein_gipfel:
        oben = max(s[1] for _, s in eintraege)
        gleich = [s for _, s in eintraege if s[1] == oben]
        bleibt = next((s for s in gleich if s is spitze), gleich[0])
        for s in gleich:
            if s is not bleibt and basis + s[1] - 12 >= boden:
                s[1] -= 12
    return n


def _wie_akkorde(mu):
    """Liegen Melodie und dichte Akkord-Schläge dieses Musters in derselben Lage (weniger als eine Quinte auseinander)?"""
    a, b = ([s for s in mu["spuren"][t][:mu["len"]] if s] for t in (5, 6))
    return len(a) >= 4 and len(b) >= 4 and abs(sum(s[1] for s in a) / len(a) - sum(s[1] for s in b) / len(b)) < 7


def decke_muster(p):
    """Die Decke für alle Muster. Rutschte die Melodie dadurch in die Lage der Akkorde, kommen nur ihre Spitzen herunter; reicht
    das nicht, weichen die Akkorde dieses Musters eine Oktave nach unten aus. Danach passt der Hochpass der Spur zur neuen Lage."""
    n = 0
    for mu in p["muster"][:13]:
        spur = mu["spuren"][5]
        vorher, eng = [list(s) if s else s for s in spur], _wie_akkorde(mu)
        k = decke(p, spur[:mu["len"]])
        if k and not eng and _wie_akkorde(mu):
            spur[:] = [list(s) if s else s for s in vorher]
            k = decke(p, spur[:mu["len"]], nur_spitzen=True)
            if _wie_akkorde(mu):
                for s in mu["spuren"][6][:mu["len"]]:
                    if s:
                        s[1] -= 12
        n += k
    if n:
        decke_hochpass(p, [s[1] for mu in p["muster"] for s in mu["spuren"][5] if s])
    return n


def decke_hochpass(p, noten):
    """Der Hochpass der Melodie-Spur bleibt unter ihrem tiefsten Ton (dieselbe Regel wie generator._feinschliff)"""
    q = p["spuren"][5]["p"]
    if LEAD_DECKE and noten and float(q.get("typ", 0)) >= 0.5 and q.get("tief"):
        tief = 36 + int(p.get("grundton", 0)) % 12 + 12 * int(float(q.get("okt", 1))) + float(q.get("tune", 0)) + min(noten)
        q["tief"] = min(q["tief"], round(0.7 * 440.0 * 2 ** ((tief - 69) / 12), 1))


# Grenzen für den Geschmack und die Wiederholung (ab 1.59): „gut“ hebt an, schließt aber nichts aus; dieselbe Lead-Art kommt
# nicht gleich wieder. LEAD_SPERRE: so viele der letzten Würfe werden angesehen.
LEAD_SPERRE = 3
LEAD_GLEICH = 0.12                      # dieselbe Lead-Art wie im letzten Wurf
LEAD_NAH = 0.5                          # eine aus den letzten Würfen


def _geschmack_gewicht(stil, lead):
    """Track-Bewertungen „Melodie“ (Wurfkarte): Lead-Arten, die in diesem Stil mehrfach schlecht waren, kommen seltener."""
    try:
        import geschmack
        return float(geschmack.track_gewicht("melodie", stil, lead))
    except Exception:                                         # (ohne das Modul, z. B. in einem Werkzeug: neutral)
        return 1.0


def _lead_waehlen(p, stil, r, synth):
    arten = list(STIL_LEADS.get(stil) or [("Lead-Hook", 1)])
    if stil == "Dub":                                      # Dub (1.35): die Lead-Art richtet sich nach dem Instrument, das die Melodie spielt
        arten = DUB_LEADS.get(str(p["spuren"][5].get("name")), DUB_LEADS["Melodica"])
    if not synth:
        arten = [(a, w) for a, w in arten if a in FUER_INSTRUMENT] or [("Singend", 1)]
    bau = [b for b in str(p.get("bau") or "").split(" + ")]
    for b in bau:
        for a in BAU_LEAD.get(b, ()):
            if a in [x for x, _ in arten] or (a in LEADARTEN and (synth or a in FUER_INSTRUMENT) and a in [x for x, _ in STIL_LEADS.get(stil, [])]):
                if _geschmack_gewicht(stil, a) < 0.5 and len(arten) > 1:
                    continue                                   # in diesem Stil mehrfach schlecht bewertet: die Bauart erzwingt sie nicht mehr
                return a
    # Gedächtnis (ab 1.59): dieselbe Lead-Art soll nicht in Folge kommen. Gemessen deckten die drei häufigsten Lead-Arten
    # 77,5 % der Dark-Psy-Würfe; eine Lead-Art prägt den Klang eines Tracks mehr als alles andere.
    letzte = []
    if gedaechtnis is not None:
        try:
            letzte = [str(x.get("lead") or "") for x in reversed(gedaechtnis.hooks(stil))][:LEAD_SPERRE]
        except Exception:
            letzte = []
    gew = []
    for a, w in arten:
        f = w * _geschmack_gewicht(stil, a)
        if letzte and a == letzte[0]:
            f *= LEAD_GLEICH                               # direkt noch einmal: nur noch ein Achtel so oft
        elif a in letzte:
            f *= LEAD_NAH                                  # in den letzten Würfen schon dagewesen: halb so oft
        gew.append(max(0.01, f))
    return r.choices([a for a, _ in arten], gew)[0]


def _art_wuerfel(r):
    return dict(arp=r.choice(ARPS), gate=r.choice(GATES_ROLL), arp6=r.choice([[0, 1, 2, 3, 2, 1], [0, 1, 2, 1], [0, 2, 1, 2, 3, 2], [0, 1, 2, 3]]),
                arp_schritt=r.choice([1, 2, 2]), bend=r.random() < 0.8, oktav_wie=r.choice([0, 1]), echo_ab=r.choice([2, 4, 6]),
                gate8=r.choice(GATES_8), raser=r.choice([[("w", 0), ("w", 1), ("w", 0), ("w", -1)], [("k", 0), ("k", 1), ("k", 2), ("k", 1)],
                                                         [("k", 0), ("w", 1), ("k", 0), ("k", 1)], [("k", 2), ("k", 1), ("k", 0), ("w", -1)]]),
                gate_max=r.choice([2, 3]), gleiten=0.0, gate16=r.choice(GATES_16 + (None, None)))


def _dreier(noten, roll):
    """Dreierfigur: die Töne der Linie auf jedes dritte Sechzehntel (über dem rollenden Bass: jede dritte Achtel) – sie verschieben sich
    gegen den Vierer"""
    toene = [n for n in sorted(noten, key=lambda n: n["p"])][:6]
    if len(toene) < 3:
        return noten
    schritt_ = 6 if roll else 3
    raus = []
    for h in (0, 32):                                      # (je zwei Takte beginnt die Figur neu – so kehrt sie wieder)
        raus += [dict(toene[i % len(toene)], p=h + p, d=2, grund="dreier") for i, p in enumerate(range(0, 31, schritt_))]
    return raus


RANG_GRUND = {"echo": 0, "anschwellen": 0, "oktave": 1, "durchgang": 1, "wechselnote": 1, "vorhalt": 2, "chromatisch": 2, "vorschlag": 2}


def _duennen(noten, hoechstens):
    """Höchstens so viele Anschläge je Takt, wie die Energie des Platzes erlaubt (Arrangeur): zuerst Echos und Durchgänge, dann was
    nicht auf einer Achtel liegt – die Zählzeiten und der Schlusston jeder Phrase bleiben"""
    raus = sorted(noten, key=lambda n: n["p"])
    for t in range(4):
        im = [n for n in raus if n["p"] // 16 == t]
        schluss = max(im, key=lambda n: n["p"]) if im and t % 2 == 1 else None
        while len(im) > hoechstens:
            kand = [n for n in im if n["p"] % 16 and n is not schluss] or im
            weg = min(kand, key=lambda n: (n["p"] % 4 == 0, n["p"] % 2 == 0, RANG_GRUND.get(n["grund"], 3), -n["p"]))
            raus.remove(weg)
            im.remove(weg)
    return raus


def _bass_toene(bass, laenge):
    """Welcher Bass-Ton (Halbtöne über dem Grundton) an jeder Stelle gilt: der, der klingt – und wo keiner mehr klingt, der
    zuletzt angeschlagene. Genau so misst messen() die Reibung („der klingende Bass“); bis 1.58 sah richten() nur die wirklich
    klingenden Töne und ließ darum Reibungen stehen, die die Messung zählte (gemessen in Hip-Hop und Glitch-Hop)."""
    raus, an = {}, None
    for k in range(laenge):
        if bass[k]:
            an = (k, bass[k])
        if an:
            raus[k] = int(an[1][1])
    return raus


def _akk_schritte(p):
    """An welchem Raster generator.an_akkorden_teilen gehaltene Töne neu anschlägt (0 = der Akkord wechselt nicht)."""
    ak = p.get("akkorde") or {}
    n = int(ak.get("n", 1) or 1)
    st = int(ak.get("schritte", 16) or 16)
    stu = (ak.get("stufen") or [0] * 8)[:n]
    return st if (n > 1 and st >= 1 and len(set(stu)) > 1) else 0


def _reibt_fuer(p):
    """Reibt ein Melodieton (relativ, vor dem Akkord) mit einem Bass-Ton – über irgendeinem Akkord der Folge? (so, wie der Kern beide
    verschiebt: die Melodie in der Leiter, der Bass parallel)"""
    ak = p.get("akkorde") or {}
    n = max(1, int(ak.get("n", 1)))
    shifts = sorted({int(x) for x in (ak.get("stufen") or [0])[:n]}) or [0]
    maske = maske_von(p.get("skala") or "Moll")
    q5, q4 = dict(p["spuren"][5]["p"]), p["spuren"][4]["p"]
    q5["folgt"] = FOLGT_DIATONISCH if float(q5.get("folgt", 0)) >= 0.5 else 0

    def reibt(ton, b):
        return any((klingend(q5, ton, sh, maske) - klingend(q4, b, sh, maske)) % 12 in (1, 11) for sh in shifts)
    return reibt


# Auf welchem Akkordton der Haken anfängt (ab 1.59). Gemessen begann in 33 von 40 Dark-Psy-Würfen die Melodie auf dem
# Grundton und in 38 von 40 auf der Eins – das war der größte einzelne Grund dafür, dass die Melodien einander glichen.
LAGEN = ((0, 50), (2, 30), (4, 20))                        # Grundton · Terz · Quinte (diatonische Stufen – bleibt Akkordton)
# Wo der Haken einsetzt. „auftakt“ zieht ihn vor die Eins (im Schleifen-Raster: er wandert ans Ende), „nach“ setzt ihn eine
# Sechzehntel/ein Achtel später, „synkope“ auf ein ungerades Achtel. Wie oft etwas anderes als die Eins kommt, sagt der
# Track-Charakter (charakter.regler „start_frei“).
ANFAENGE = ("eins", "auftakt", "nach", "synkope")


def _kandidat(stil, saat, k, art, zitat, bau, skala, roll, neben, bass_toene, reibt, reg=None, akk_st=0):
    """Ein Hook-Kandidat: Motiv, Lage, Einsatz, Phrasen-Formen und Spielweise aus einem eigenen Würfel – dazu der Hook, wie er im
    vollen Teil klänge (Figur, Atemzug, gerichtet), damit ohrwurm.waehlen() ihn bewerten kann."""
    r = _random.Random(f"{stil}/{saat}/melodie/{art}/{k}")
    la = LEADARTEN[art]
    fig = la["fig"]
    if fig == "raser":                                     # (die Raserei gehört dem Gipfel – davor trägt die Linie in langen Tönen)
        fig = "tragend"
    if zitat:
        motiv = ZITAT_MOTIVE[zitat]
        if fig not in ZITAT_FIGUREN:
            fig = "motiv"
    else:
        motiv = r.choice(motive_fuer(stil, la["typen"]))
    formen = FORMEN[STIL_FORM.get(stil, "psy")]
    pausen = float((reg or {}).get("pausen", 1.0))          # sparsame Charaktere mögen Formen mit einem Pausen-Takt
    gew = [w * (pausen if (" P" in f or f.endswith(" R") or " R " in f) else 1.0) for f, w in formen]
    form = ("A B A B" if motiv.takte >= 2 else "A A A A") if "Hypnose" in bau else r.choices([f for f, _ in formen], gew)[0]
    # Die zweite Form („Voll 2“ spielt eine andere Form desselben Hooks) soll den Anfang teilen – sonst ist das Haupt-Motiv in
    # den Variationen nicht mehr zu erkennen (gemessen an Downtempo: motiv_treue fiel auf 0,3, die Pflicht „die Melodie ist ein
    # Motiv“ verfehlte 4 von 40 Würfen).
    andere = [f for f, _ in formen if f != form]
    nah = [f for f in andere if f.split()[:2] == form.split()[:2]] or [f for f in andere if f.split()[:1] == form.split()[:1]]
    form2 = r.choice(nah or andere or [form])
    if "Hypnose" in bau:
        form2 = "A B A B'" if motiv.takte >= 2 else "A A A A'"
    ger = phrase(motiv, form, r, bool(zitat))
    ger2 = phrase(motiv, form2, r, bool(zitat)) if not zitat or motiv.takte < 4 else _kopie(ger)
    # Lage und Einsatz dieses Kandidaten (nie bei einem Zitat – das bringt seine eigene Gestalt mit)
    lage_st, anfang, versatz = 0, "eins", 0
    if not zitat:
        frei = float((reg or {}).get("start_frei", 0.5))
        lage_st = r.choices([x for x, _ in LAGEN], [w for _, w in LAGEN])[0]
        if lage_st:
            ger, ger2 = _transp(ger, lage_st), _transp(ger2, lage_st)
        anfang = r.choices(ANFAENGE, [100.0 - 62.0 * frei, 22.0 * frei, 24.0 * frei, 16.0 * frei])[0]
        versatz = {"eins": 0, "auftakt": -r.choice([2, 3, 4]), "nach": r.choice([1, 2]), "synkope": r.choice([3, 6])}[anfang]
        if versatz:
            ger, ger2 = _versetzt(ger, versatz, 64), _versetzt(ger2, versatz, 64)
    art_r = _art_wuerfel(r)
    art_r["gleiten"] = la.get("gleiten", 0.0)
    if stil == "Acid":
        art_r["gleiten"] = max(art_r["gleiten"], 0.2)
    if fig == "hypno":
        art_r["gate_max"] = 1
    art_r["atem"] = stil != "Psycore"                      # (Psycore: die tragende Linie bleibt gebunden über dem Sturm – so mag er sie)
    saat_figur = f"{stil}/{saat}/melodie/{art}/{k}/figur"
    hook = FIGUREN[fig](_kopie(ger), _random.Random(saat_figur), 64, art_r)
    if fig not in ("arp16", "raser", "gatepad", "akkord_arp") and not roll:
        hook = _atmen(hook, 64)
    hook = richten(hook, skala, neben, bass_toene, reibt, akk_st)
    return dict(motiv=motiv, form=form, ger=ger, ger2=ger2, art_r=art_r, fig=fig, hook=hook, r=r, saat_figur=saat_figur,
                lage=lage_st, anfang=anfang, versatz=versatz)


# (im Dub gehört das Intro dem Riddim – die Melodica kommt mit ihrem Einsatz; die Wellen beginnen mit der ganzen Linie oder gar nicht)
# Psy-Familie und Hi-Tech: 1.42/1.43 war die Andeutung dort abgeschaltet, weil das Intro in einzelnen Würfen 6–8 dB lauter wurde
# als der Drop. Die Ursache lag nicht in der Andeutung, sondern in der Lautheits-Regelung des Masterings (engine.c: die
# Nachregelung „korr“ las das Einschwingen der Verstärkung als Verlust der Kette und legte bis zu +9 dB darauf; dazu folgte die
# lange Eingangs-Lautheit einem sich aufbauenden Intro erst nach 8 s). Beides ist ab 1.49 behoben und nachgemessen
# (Psycore Saat 29: Intro +4,31 → −0,62 LU gegen den Drop; Dark Psy/Instrumente Saat 24 ebenso) – seither deutet das Intro
# in der ganzen Psy-Familie wieder an.
ANDEUTUNG_AUS = ("Dub", "Synthwave", "Darkwave")


def _andeuten(p, stil, ger, kand, art_r, skala, lage, hoechstens=4):
    """Der Hook kündigt sich an (ab 1.40): hat das Intro (Variation 1) keine Melodie, spielt es leise den Kopf des Hooks – nur den
    ersten Takt von vieren, in der Spielweise des Hooks. So ist der Hook im Drop ein Wiedersehen, kein Fremder."""
    mu = p["muster"][0]
    if stil in ANDEUTUNG_AUS or mu["len"] != 32 or any(mu["spuren"][5]):     # (hängt nicht an der Liedform: dieselbe Saat, dieselben Muster)
        return
    if not any(any(m["spuren"][5]) for m in p["muster"][1:13]):
        return
    kopf = [dict(n) for n in ger if n["p"] < 16]
    if len(kopf) < 2:
        return
    fig = kand["fig"] if kand["fig"] not in ("arp16", "raser", "gatepad", "akkord_arp") else "tragend"
    noten = FIGUREN[fig](kopf, _random.Random(kand["saat_figur"]), 16, art_r)
    noten = [n for n in noten if n["p"] < 14]
    bass = mu["spuren"][4]
    neben = {k for k in range(mu["len"]) if bass[k] and bass[k][0] < 110}
    noten = richten(noten, skala, neben, _bass_toene(bass, mu["len"]), _reibt_fuer(p), _akk_schritte(p))
    # Nur Einsätze, die auch im Hook vorkommen (ab 1.59): seit der Haken nicht mehr immer auf der Eins beginnt, kann die Figur
    # der Andeutung sonst neben dem Hook liegen – dann wäre es kein Wiedersehen, sondern ein zweiter Fremder.
    mu2 = p["muster"][2] if len(p["muster"]) > 2 else None
    if mu2:
        hook_ein = {k for k in range(16) if mu2["spuren"][5][k]}
        gleich = [n for n in noten if n["p"] in hook_ein]
        if len(gleich) >= 2:
            noten = gleich
    if len(noten) > hoechstens:                          # nie dichter, als die Energie des Intros erlaubt (Arrangeur) – die ersten Töne des Kopfs
        noten = richten(sorted(noten, key=lambda n: n["p"])[:hoechstens], skala, neben, _bass_toene(bass, mu["len"]), _reibt_fuer(p), _akk_schritte(p))
    if 2 <= len(noten) <= hoechstens:
        schreiben(mu, noten, 64, skala, 0.62, lage)


def _hook_merkmal(kand):
    """Der Merkzettel eines Hook-Kandidaten – dieselben Felder wie gedaechtnis.eintrag, damit ohrwurm.abstand beides vergleicht."""
    noten = sorted(kand["hook"], key=lambda n: n["p"])
    stufen = [n["s"] for n in noten]
    return {"onsets": [n["p"] for n in noten],
            "kontur": "".join("+" if b > a else ("-" if b < a else "0") for a, b in zip(stufen, stufen[1:])),
            "motiv": kand["motiv"].name, "lead": "", "lage": kand.get("lage", 0), "anfang": kand.get("anfang", "eins")}


def satz(p, stil, saat=None):
    """Die Melodie (Spur 6, intern 5) aller Variationen neu setzen. Welche Variationen eine Melodie haben, bleibt, wie Plan, Bauart und
    Würfel-Art es vorgegeben haben; was sie spielen, kommt von hier. Eigener Würfel – der Rest des Wurfs bleibt, wie er war."""
    saat = p.get("saat", 0) if saat is None else saat
    r = _random.Random(f"{stil}/{saat}/melodie")
    rz = _random.Random(f"{stil}/{saat}/zitat")
    skala = p.get("skala") or "Moll"
    sp5 = p["spuren"][5]
    synth = float(sp5["p"].get("typ", 0)) >= 0.5
    plaetze = {}
    for nr, mu in enumerate(p["muster"][:13]):
        if mu["len"] != 32 and not (AUFBAU_VIER and mu["len"] == 64):   # ab 1.93: die Aufbau-Muster sind vier Takte lang (64 Schritte)
            continue
        ks = [k for k in range(mu["len"]) if mu["spuren"][5][k]]
        if ks:
            plaetze[nr] = all(k < 16 for k in ks) and len(ks) >= 1
    if not plaetze:
        return
    # ab 1.78: Die beiden Haupt-Groove-Plätze bekommen den **Keim** des Hooks, auch wenn der Würfel dort keine Melodie gelegt
    # hat. Bis 1.74 standen die Plätze 1 und 4 in fast jedem Wurf ganz leer (gemessen 12 von 12 Würfen in Dark Psy, Techno,
    # Dub, Darkwave) – und weil nur Plätze mit schon vorhandenen Noten in diese Liste kamen, schrieb die Engine dort nie etwas
    # hin, obwohl ihre eigene Rollen-Tabelle für sie „keim“ und „keim2“ vorsieht. Über ein ganzes Lied lief das Thema dadurch
    # nur über gut die Hälfte der Zeit (werkzeug/liedgefuehl.py, Maß „thema“). Der Keim ist Takt 1 und 3 des Hooks, also die
    # Hälfte – der Abstand zum Drop bleibt. Ganze Teile ohne Melodie macht weiter die Regie (GENRES.md „Teile ohne Melodie“),
    # das ist eine andere Sache: dort schweigt die Spur im Betrieb, hier geht es um die Muster.
    keim_neu = set()
    if GROOVE_KEIM and stil not in GROOVE_KEIM_OHNE:
        for nr in GROOVE_KEIM_PLAETZE.get(stil, GROOVE_KEIM_PLAETZE_STD):
            if nr not in plaetze and nr < len(p["muster"]) and p["muster"][nr]["len"] == 32:
                plaetze[nr] = False
                keim_neu.add(nr)
    # Klang, Oktavlage und Akkordplan hängen nur an Stil und Saat (eigener Würfel) – eine Bauart ändert, was gespielt wird, nicht womit
    rk = _random.Random(f"{stil}/{saat}/melodie-klang")
    art_klang = _lead_waehlen(dict(p, bau=""), stil, rk, synth)
    rk.choice(motive_fuer(stil, LEADARTEN[art_klang]["typen"]))     # (bis 1.39 das Motiv; der Zug bleibt, damit Akkordplan und Klang je Saat bleiben)
    art = _lead_waehlen(p, stil, r, synth) if any(b in BAU_LEAD for b in str(p.get("bau") or "").split(" + ")) else art_klang
    zitate = zitate_fuer(stil)
    zitat = ZITAT_ZWANG if ZITAT_ZWANG in ZITAT_MOTIVE else (rz.choice(zitate) if zitate and rz.random() < ZITAT_CHANCE else None)
    if zitat and zitat != ZITAT_ZWANG and (p.get("akkorde") or {}).get("fest") and int((p.get("akkorde") or {}).get("n", 1)) > 1:
        zitat = None                                       # ein Zitat bringt seine eigene Harmonie mit – über einem Riddim mit Akkordwechsel reibt es
    la = LEADARTEN[art]
    bau = str(p.get("bau") or "")
    # Eingängigkeit (ab 1.40): mehrere Kandidaten (Motiv, Phrasen-Form, Spielweise) würfeln, den Hook jedes Kandidaten so setzen, wie er
    # im vollen Teil klingt, und den besten nehmen – fest je Saat. Ein Zitat bleibt, wie es ist (ein Kandidat).
    reg = ch_mod.fuer(p) if ch_mod is not None else None
    akk_st = _akk_schritte(p)
    gedacht = gedaechtnis.hooks(stil) if gedaechtnis is not None else []
    mu2 = p["muster"][2] if len(p["muster"]) > 2 else None
    bass2 = mu2["spuren"][4] if mu2 else []
    n2 = mu2["len"] if mu2 else 0
    neben2 = {k for k in range(n2) if bass2[k] and bass2[k][0] < 110}
    bt2, reibt2 = (_bass_toene(bass2, n2) if mu2 else None), _reibt_fuer(p)
    roll = stil in ROLL_STILE or stil == "Psy-Bounce"

    def bester(art_):
        anzahl = 1 if (zitat or ohrwurm is None) else ohrwurm.KANDIDATEN
        ks = [_kandidat(stil, saat, k, art_, zitat, bau, skala, roll, neben2, bt2, reibt2, reg, akk_st) for k in range(anzahl)]
        if anzahl == 1:
            return ks[0]
        return ks[ohrwurm.waehlen([(k["hook"], 64, art_) for k in ks], f"{stil}/{saat}/{art_}",
                                  merkmale=[_hook_merkmal(k) for k in ks], gedaechtnis=gedacht)]
    kand_klang = bester(art_klang)
    motiv_klang = kand_klang["motiv"]
    kand = kand_klang if art == art_klang else bester(art)
    motiv, form, ger, ger2, art_r, fig, r = kand["motiv"], kand["form"], kand["ger"], kand["ger2"], kand["art_r"], kand["fig"], kand["r"]
    harmonie(p, stil, rk, zitat)
    if int(float(sp5["p"].get("folgt", 0))) == 1:
        sp5["p"]["folgt"] = FOLGT_DIATONISCH
    lage = _okt_und_lage(p, ger if zitat else _aus_motiv(motiv_klang), art_klang, skala)
    klang_setzen(p, stil, art_klang, rk)                   # (der Klang hängt an der Saat, nicht an der Bauart: jede Bauart desselben Wurfs klingt gleich)
    try:                                                   # wie dicht die Melodie je Platz sein darf (Energie des Platzes, Arrangeur)
        import generator as _g
        lead_ = _g.ARR.get(_g.bau_familie(stil), _g.ARR["tekk"])["lead"]
        grenze_ = {nr: lead_[_g.ENERGIE.get(nr, 2) - 1] for nr in range(13)}
    except Exception:
        grenze_ = {}
    for nr in keim_neu:
        # Der Keim bleibt dünn: höchstens KEIM_DICHTE Anschläge je Takt, auch wo der Stil mehr erlaubt (bei Psy lässt der
        # Arrangeur auf dieser Energie-Stufe bis zu 16 zu). Sonst stünde im Hauptteil so viel wie im Drop – gemessen wurde der
        # Teil vor dem Drop zu laut (tests/liedteil_test.py) und die untere Mitte zu voll (tests/abgleich_test.py, „mulm“).
        try:
            import generator as _g2
            fam_ = _g2.bau_familie(stil)
        except Exception:
            fam_ = ""
        hoechst = KEIM_DICHTE.get(fam_, KEIM_DICHTE_STD)
        grenze_[nr] = min(int(grenze_.get(nr, hoechst)), hoechst)
    for nr, nur_t1 in plaetze.items():
        mu = p["muster"][nr]
        rolle = ROLLEN.get(nr, "hook")
        if "Riff" in bau and nr in (1, 4):
            rolle = "hook"
        if nr in (p.get("gehalten") or []) and rolle not in ("steigend", "steigend2", "gipfel"):
            rolle = "gehalten"                             # (wo der Stil gehaltene Melodien vorsieht – Breakdown, Schwebe, Synthwave-Refrain 2 …)
        noten, laenge, f_ = rolle_noten(rolle, ger, ger2, r, fig, stil, oktavantwort="Oktavantwort" in bau)
        if zitat and rolle.startswith("hook"):
            nur_t1 = False
        if nur_t1 and laenge == 64:                       # (Frage und Antwort: die Melodie fragt im ersten Takt, die Akkorde antworten)
            noten = [n for n in noten if (n["p"] // 16) % 2 == 0]
        elif nur_t1:
            noten = [n for n in noten if n["p"] < 16]
        if not noten:                                     # (nichts in dieser Rolle: der Anfang des Motivs, damit nie die alte Linie stehen bleibt)
            noten = [dict(n) for n in ger if n["p"] < 16] or [_n(0, 8, 0)]
        if "Dreierfigur" in bau and rolle.startswith("hook") and not zitat:
            noten = _dreier(noten, roll)                   # (die Dreierfigur ist selbst die Figur – aus den Tönen des Gerüsts)
        else:                                              # (eigener, immer gleicher Würfel: die Figur fällt in jeder Variation gleich)
            noten = FIGUREN[f_](noten, _random.Random(kand["saat_figur"]), laenge, art_r)
        _atem_aus = ("gehalten", "steigend", "steigend2") if AUFBAU_VIER else ("gehalten",)
        if (laenge == 64 and f_ not in ("arp16", "raser", "gatepad", "akkord_arp") and not roll
                and rolle not in _atem_aus):                  # ab 1.93: ein Aufbau atmet nicht, er läuft durch
            noten = _atmen(noten, laenge)
        bass = mu["spuren"][4]
        neben = {k for k in range(mu["len"]) if bass[k] and bass[k][0] < 110}        # Bass-Nebennoten: dort sitzt keine einzelne Note
        noten = richten(noten, skala, neben, _bass_toene(bass, mu["len"]), _reibt_fuer(p), akk_st)
        if grenze_ and nr in grenze_:
            noten = richten(_duennen(noten, grenze_[nr]), skala, neben, _bass_toene(bass, mu["len"]), _reibt_fuer(p), akk_st)
        staerke = {"anfang": 0.82, "ausklang": 0.85, "keim": 0.92, "keim2": 0.92, "keim3": 0.9, "gehalten": 0.88, "steigend": 0.9,
                   "steigend2": 0.95, "gipfel": 1.05}.get(rolle, 1.0)
        if nr in keim_neu:
            staerke *= 0.85                                # ein neu bespielter Haupt-Groove-Platz tritt zurück: in der Strophe
                                                            # sitzt der Lead hinten, sonst ist der Teil vor dem Drop zu laut
                                                            # (tests/liedteil_test.py: Downtempo Saat 21, +0,65 LU)
        schreiben(mu, noten, laenge, skala, staerke, lage)
    _lage_deckeln(p)                                       # (vor der Andeutung: über die Oktavlage entscheidet die Melodie selbst,
    _andeuten(p, stil, ger, kand, art_r, skala, lage, min(4, grenze_.get(0, 4)))   # nicht der leise Hinweis im Intro)
    merk = _hook_merkmal(kand)
    merk["lead"] = art
    p["melodie"] = {"art": art, "motiv": motiv.name, "quelle": motiv.quelle, "form": form, "zitat": zitat,
                    "text": la.get("text", ""), "lage": kand.get("lage", 0), "anfang": kand.get("anfang", "eins"),
                    "hook": {"onsets": merk["onsets"], "kontur": merk["kontur"]}}
    if ohrwurm is not None:
        try:                                               # Eingängigkeit des Hooks, so wie er jetzt im vollen Teil steht (Wurfkarte, Tagebuch)
            p["melodie"]["punkte"] = round(float(ohrwurm.messen(p)["punkte"]), 2)
        except Exception:
            pass


def raster_nachziehen(p):
    """Nach dem Bass-Bogen (ab 1.71) die Melodie wieder aufs Raster des Basses ziehen.

    `satz()` richtet die Melodie gegen die Bassfigur, die **zu dieser Zeit** im Muster steht (richten, Schritt 1: keine einzelne
    Note auf einem ungeraden Sechzehntel, auf dem der Bass eine Nebennote spielt – sonst ein Zufallstreffer zwischen den
    Bass-Tönen). Seit 1.67 schreibt der Bass-Bogen die Bassfigur danach noch einmal um; dadurch konnten einzelne Melodie-Noten
    nachträglich auf einer Bass-Nebennote landen (gemessen mit melodie.messen „kollision“: einzelne Würfe bis 13 % der Noten).

    Gerückt wird **nicht Note für Note, sondern Sechzehntel für Sechzehntel über den ganzen Wurf**: Stellt sich heraus, dass auf
    dem n-ten Sechzehntel eines Takts einzelne Melodie-Noten auf einer Bass-Nebennote sitzen, rücken **alle** Noten auf diesem
    Sechzehntel – in jedem Takt und in jeder Variation – gemeinsam aufs Achtel daneben. Nur so bleibt das Motiv erhalten: die
    Genre-Pflicht „die Melodie ist ein Motiv – der Rhythmus kehrt wieder, die Variationen gehören dazu“ (genres.py) vergleicht
    die Einsätze jeder Variation mit denen des vollen Teils; rückte man einzelne Noten, zerfiele diese Treue. Ist auch nur ein
    Ziel belegt, bleibt alles, wie es ist. Töne, Längen, Anschlag und alles andere bleiben unberührt.
    → wie viele Noten gerückt sind"""
    muster = [mu for mu in (p.get("muster") or []) if int(mu.get("len") or 0) > 0]
    if not muster:
        return 0
    treffer = set()
    for mu in muster:
        L, mel, bass = int(mu["len"]), mu["spuren"][5], mu["spuren"][4]
        for k in range(1, L, 2):
            if not mel[k] or not bass[k] or bass[k][0] >= 110:
                continue
            if (mel[k - 1] if k - 1 >= 0 else None) or (mel[k + 1] if k + 1 < L else None):
                continue                                   # eine Kette von Noten ist kein Zufallstreffer
            treffer.add(k % 16)
    gerueckt = 0
    for off in sorted(treffer):
        stellen = [(mu, i) for mu in muster for i in range(off, int(mu["len"]), 16) if mu["spuren"][5][i]]
        for d in (-1, 1):
            if all(0 <= i + d < int(mu["len"]) and not mu["spuren"][5][i + d] for mu, i in stellen):
                for mu, i in stellen:
                    mel = mu["spuren"][5]
                    mel[i + d], mel[i] = mel[i], None
                    gerueckt += 1
                break
    return gerueckt


def neu_wuerfeln(p, nr, saat):
    """Nur die Melodie einer Variation neu (Spur würfeln): ein anderes Motiv derselben Lead-Art, in der Rolle dieser Variation."""
    stil = p.get("stil") or "Tekk"
    r = _random.Random(saat)
    skala = p.get("skala") or "Moll"
    art = (p.get("melodie") or {}).get("art") or _lead_waehlen(p, stil, r, float(p["spuren"][5]["p"].get("typ", 0)) >= 0.5)
    la = LEADARTEN.get(art) or LEADARTEN["Lead-Hook"]
    motiv = r.choice(motive_fuer(stil, la["typen"]))
    formen = FORMEN[STIL_FORM.get(stil, "psy")]
    ger = phrase(motiv, r.choices([f for f, _ in formen], [w for _, w in formen])[0], r)
    rolle = ROLLEN.get(nr, "hook")
    noten, laenge, f_ = rolle_noten(rolle, ger, ger, r, la["fig"], stil)
    mu = p["muster"][nr]
    laenge = laenge if mu["len"] == 32 else mu["len"]
    noten = FIGUREN[f_](noten, r, laenge, _art_wuerfel(r))
    bass = mu["spuren"][4]
    noten = richten(noten, skala, {k for k in range(mu["len"]) if bass[k] and bass[k][0] < 110}, _bass_toene(bass, mu["len"]),
                    akkord_schritte=_akk_schritte(p))
    schreiben(mu, noten, laenge, skala)


def _stufe_von(n, skala):
    """Halbton über dem Grundton → (Stufe, chromatisch): der Leiterton darunter (bzw. genau), der Rest chromatisch"""
    for d in range(12):
        for idx in range(-21, 29):
            if halbton(idx, 0, skala) == n - d:
                return idx, d
    return 0, 0


def figur_motiv(projekt, muster_nr, nr):
    """Figur für die Melodie-Spur (Regler „Figur“ im Raster): Motiv nr der Bibliothek des Stils, zwei Takte, gerichtet → (Name, {Schritt: …})"""
    stil = projekt.get("stil") or "Tekk"
    skala = projekt.get("skala") if projekt.get("skala") in SKALEN else "Moll"
    vorrat = motive_fuer(stil)
    m = vorrat[nr % len(vorrat)]
    noten = _aus_motiv(m)
    if m.takte == 1:
        noten += _an(_zu(_aus_motiv(m)), 16)
    noten = [n for n in noten if n["p"] < 32]
    mu = projekt["muster"][muster_nr]
    bass = mu["spuren"][4]
    ln = min(32, mu["len"])
    noten = richten(noten, skala, {k for k in range(ln) if bass[k] and bass[k][0] < 110}, _bass_toene(bass, ln),
                    akkord_schritte=_akk_schritte(projekt))
    probe = {"len": 32, "tlen": [0] * 8, "spuren": [[None] * 64 for _ in range(8)]}
    schreiben(probe, noten, 32, skala)
    return m.name, {k: s for k, s in enumerate(probe["spuren"][5][:32]) if s}


def variation_antwort(projekt, mu, staerke, r):
    """Variation eines Musters (Würfel „Variation“): der letzte Takt der Melodie wird eine neue Antwort auf den vorletzten – sie
    beginnt wie die Frage und läuft in Schritten nach Hause."""
    skala = projekt.get("skala") if projekt.get("skala") in SKALEN else "Moll"
    L5 = (mu.get("tlen") or [0] * 8)[5] or mu["len"]
    sp = mu["spuren"][5]
    if L5 < 32 or not any(sp[:L5]):
        return
    frage = [k for k in range(L5 - 32, L5 - 16) if sp[k]]
    if len(frage) < 2:
        return
    noten = []
    for k in frage:
        s_, c_ = _stufe_von(sp[k][1], skala)
        noten.append(_n(k - (L5 - 32), max(1, sp[k][2]), s_, c_, g=bool(sp[k][5]), w=sp[k][4]))
    neu = _zu(_antwort(noten, r)) if staerke < 3 else _zu(_transp(_antwort(noten, r), r.choice([2, -2])))
    neu = richten(_an(neu, L5 - 16), skala)
    for k in range(L5 - 16, L5):
        sp[k] = None
    probe = {"len": L5, "tlen": [0] * 8, "spuren": [[None] * 64 for _ in range(8)]}
    schreiben(probe, neu, L5, skala)
    for k in range(L5 - 16, L5):
        sp[k] = probe["spuren"][5][k]
