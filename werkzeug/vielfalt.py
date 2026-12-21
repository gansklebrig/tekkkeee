#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Vielfalt messen (ab 1.58): Wie verschieden klingen zwei Würfe desselben Stils?

  python3 werkzeug/vielfalt.py [Würfe je Stil] [--stile "Dark Psy,Psycore"] [--json datei] [--vergleich datei]
                              [--geschmack datei] [--kandidaten 12] [--fortsetzen ordner] [--kurz] [--ohne-gedaechtnis]

Je Stil werden N Würfe gewürfelt (Saat 1 … N, Würfel-Art gemischt wie im Betrieb) und **paarweise** verglichen – in fünf
Dimensionen, jede 0 (gleich) … 1 (völlig verschieden):

  melodie     Tonhöhen-Kontur · Intervall-Verteilung · Motiv-Rhythmus · Phrasenlänge · Tonumfang · Dichte · Hook-Position
  aufbau      Liedform · Reihenfolge und Längen der Teile · wo der erste Drop liegt · Zahl und Art der Breaks, Fills, Übergänge
  besetzung   Klangfamilien · Lead-Art · zweite Stimme · Effekte
  groove      Tempo · Swing · Betonungen (Kick, Hat, Bass)
  klang       Spektral-Schwerpunkt (aus Filter, Welle und Rolle geschätzt) · Dynamik (Energie-Spanne der Teile)

Daraus je Stil die Kennzahl **vielfalt** (Mittel der fünf) – und, wichtiger, die Liste **„gleich“**: die Dinge, die in fast
jedem Wurf gleich sind (Anteil des häufigsten Wertes je Merkmal, absteigend). Nichts davon braucht Ton: nur der Würfel.

--geschmack lädt eine geschmack.json (seine Bewertungen) in den Mess-Ordner – so lässt sich prüfen, ob der Geschmack die
Vielfalt verengt. --kandidaten setzt ohrwurm.KANDIDATEN (1 = ohne „der beste von fünf“). --fortsetzen schreibt je Stil eine
Zwischendatei und überspringt, was schon gemessen ist (der Server startet oft neu)."""
import json
import os
import random
import statistics
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))


def _opt(name, std=None):
    a = sys.argv[1:]
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else std


DATEN = _opt("--daten") or tempfile.mkdtemp(prefix="tekk-vielfalt-")
os.environ["TM_DATEN"] = DATEN
if _opt("--geschmack"):
    os.makedirs(DATEN, exist_ok=True)
    with open(_opt("--geschmack"), encoding="utf-8") as _f, open(os.path.join(DATEN, "geschmack.json"), "w", encoding="utf-8") as _z:
        _z.write(_f.read())

import gedaechtnis               # noqa: E402
import generator as g            # noqa: E402
import geschmack                 # noqa: E402
import ohrwurm                   # noqa: E402
import regie                     # noqa: E402

DIMENSIONEN = ("melodie", "aufbau", "besetzung", "groove", "klang")

# ---------------------------------------------------------------------------------------------------------
# Merkmale eines Wurfs
# ---------------------------------------------------------------------------------------------------------
SPEKTRUM = {"kick": 0.08, "snare": 0.4, "hat": 0.8, "perc": 0.45, "bass": 0.1, "atmo": 0.35, "ton": 0.55, "taste": 0.45,
            "saite": 0.5, "blas": 0.45, "streich": 0.4, "psy": 0.7, "fx": 0.6, "stimme": 0.45, "pad": 0.4, "synth": 0.5}


def _familie(kennung):
    """„frei/streich Celli 1“ → „streich“ · „synth/Acid Säge hell scharf“ → „synth“ · „werk/12“ → „werk“"""
    k = str(kennung)
    if "/" not in k:
        return k or "-"
    kopf, _, rest = k.partition("/")
    if kopf == "synth":
        return "synth"
    if kopf in ("kick", "snare", "hat", "perc", "bass", "fx"):
        return kopf
    return (rest.split(" ") or ["-"])[0]


def _unterfamilie(kennung):
    """„frei/streich Celli 1“ → „streich Celli“ (ohne die Nummer) – das ist das, was man als Instrument hört."""
    k = str(kennung)
    rest = k.partition("/")[2] or k
    teile = rest.split(" ")
    while teile and teile[-1].isdigit():
        teile.pop()
    return " ".join(teile) or rest


def _spektrum(p):
    """Grober Spektral-Schwerpunkt des Wurfs (0 tief … 1 hell): je Spur die Familie ihres Klangs, gewichtet mit Pegel und
    Filterstellung. Ersetzt keine Messung am Ton – aber er unterscheidet dunkle von schimmernden Würfen."""
    s, w = 0.0, 0.0
    for sp, kennung in zip(p["spuren"], geschmack.eintrag("mess", p)["klaenge"]):
        pp = sp["p"]
        if pp.get("mute"):
            continue
        basis = SPEKTRUM.get(_familie(kennung), 0.5)
        cut = float(pp.get("cut", 0.0))
        vol = max(0.05, float(pp.get("vol", 1.0)))
        s += vol * max(0.0, min(1.0, basis + 0.4 * cut))
        w += vol
    return s / w if w else 0.5


def _master_fein(p):
    """Die Mastering-Handschrift dieses Wurfs als Bild (ab 1.86): die fünf Abweichungen auf dem Profil des Stils, gerundet.

    Bis 1.85 stand hier nur der Name des Profils – und den hat jeder Wurf eines Stils gemeinsam, also waren zwei Würfe im
    Mastering gemessen **immer** gleich (0 % in allen 18 Stilen). Seit 1.86 dreht jeder Wurf fest nach seiner Saat an Tiefe,
    Luft, Kleber, Sättigung und Breite (mastering.fein_fuer)."""
    try:
        import mastering as _ms
        f = _ms.fein_fuer(p)
        return tuple(int(round(f.get(k, 0.0) / (_ms.FEIN_WEITE[k] / 4.0))) for k in _ms.FEIN)
    except Exception:
        return ()


def _hook(p):
    """Der Hook, so wie er im vollen Teil steht → Noten mit Stufen (ohrwurm.aus_muster) und seine Länge."""
    for nr in (2, 6, 7, 8):
        mu = p["muster"][nr] if nr < len(p["muster"]) else None
        if mu and any(mu["spuren"][5]):
            return ohrwurm.aus_muster(mu, p.get("skala") or "Moll")
    return [], 64


def _fill_vorschau(p, stil, saat):
    """Was die Regie über das Lied verteilt (Fills an den Phrasengrenzen, Übergänge an den Teilgrenzen) – vorausberechnet mit
    festem Würfel. Die Regie plant im Betrieb live; für die Messung genügt dieselbe Wahl über dieselbe Teil-Folge."""
    r = random.Random(f"regie/{stil}/{saat}")
    teile = p.get("teile") or []
    fills, uebs, zu_f, zu_u = [], [], None, None
    for i, t in enumerate(teile):
        T = max(1, int(t.get("takte") or 2))
        rolle = t.get("rolle") or "groove"
        nach = (teile[i + 1].get("rolle") if i + 1 < len(teile) else None)
        if nach:
            name, _b = regie.uebergang_waehlen(stil, rolle, nach, "normal", zu_u, r, T)
            if name:
                uebs.append(name)
                zu_u = name
        for takt in range(1, T + 1):
            if nach and takt >= T - 1:
                continue                                   # die letzten Takte gehören dem Übergang
            stufe = regie.grenze_stufe(stil, takt)
            name = regie.fill_waehlen(stil, stufe, "normal", "gemischt", zu_f, r, rolle, rolle == "breakdown")
            if name:
                fills.append(name)
                zu_f = name
    return fills, uebs


def merkmale(stil, saat, art=None, merken=True):
    """Ein Wurf → sein Merkmals-Blatt (alles, was die Vielfalt ausmacht). merken: den Wurf danach ins Gedächtnis legen – so
    misst das Werkzeug das, was am Gerät wirklich passiert (dort merkt die Oberfläche jeden Wurf)."""
    if art is None:
        art = random.Random(f"art/{stil}/{saat}").choices([a for a, _ in g.ART_GEWICHT], [w for _, w in g.ART_GEWICHT])[0]
    p = g.erzeugen(stil, saat=saat, art=art)
    if merken:
        gedaechtnis.merken(p)
    noten, laenge = _hook(p)
    stufen = [n["s"] for n in noten]
    schritte = [b - a for a, b in zip(stufen, stufen[1:])]
    onsets = frozenset(n["p"] for n in noten)
    mel = p.get("melodie") or {}
    bogen = p.get("bogen") or {}
    teile = p.get("teile") or []
    rollen = tuple(t.get("rolle") or "?" for t in teile)
    takte = [int(t.get("takte") or 0) for t in teile]
    ges = sum(takte) or 1
    bis_drop, drop_da = 0, None
    for t, tk in zip(teile, takte):
        if (t.get("rolle") or "") == "drop":
            drop_da = bis_drop
            break
        bis_drop += tk
    klaenge = geschmack.eintrag("mess", p)["klaenge"]
    zweit = p.get("zweit") if isinstance(p.get("zweit"), dict) else {}
    fills, uebs = _fill_vorschau(p, stil, saat)
    sp5 = p["spuren"][5]["p"]
    m = {
        "stil": stil, "saat": saat, "art": art, "bau": str(p.get("bau") or ""), "form": str(p.get("form") or ""),
        # --- Melodie ---
        "mel_onsets": onsets,
        "mel_kontur": tuple(("+" if d > 0 else "-" if d < 0 else "0") for d in schritte),
        "mel_intervalle": tuple(sorted(abs(d) for d in schritte)),
        "mel_umfang": (max(stufen) - min(stufen)) if stufen else 0,
        "mel_dichte": len(noten) / max(1, laenge / 16.0),
        "mel_start": min(onsets) if onsets else 0,
        "mel_startstufe": (stufen[0] % 7) if stufen else 0,
        "mel_toene": len(set(stufen)),
        "mel_register": (statistics.mean(stufen) if stufen else 0),
        "mel_phrase": int(bogen.get("takte") or 4),
        "mel_schnitt": "+".join(str(t) for t in (bogen.get("schnitt") or [])) or "–",
        # Ab 1.64 wird auch die **wirklich gespielte** Linie gemessen, nicht nur die kurze Phrase des Musters: im Betrieb steht
        # die Spielmethode auf „Bögen“, gehört wird also der Bogen. Bis 1.63 sah die Messung davon nichts – zwei Würfe mit
        # demselben Hook, aber verschieden geschnittenen Bögen galten als gleich.
        "bog_onsets": _bogen_onsets(p),
        "bog_kontur": _bogen_kontur(p),
        "groove": str(p.get("groove_text") or "–"),
        "groove_vers": _versatz_bild(p),
        "mel_motiv": mel.get("motiv") or "", "mel_lead": mel.get("art") or "", "mel_form": mel.get("form") or "",
        "mel_bogen": bogen.get("form") or "", "mel_zitat": mel.get("zitat") or "",
        "mel_punkte": float(mel.get("punkte") or 0.0),
        "charakter": str(p.get("charakter") or ""), "ueberraschung": str(p.get("ueberraschung") or ""),
        # --- Aufbau ---
        "rollen": rollen, "takte": tuple(takte), "n_teile": len(teile),
        "takte_ges": ges,
        "drop_anteil": (drop_da / float(ges)) if drop_da is not None else 1.0,
        "n_drop": sum(1 for r_ in rollen if r_ == "drop"), "n_break": sum(1 for r_ in rollen if r_ == "breakdown"),
        "n_aufbau": sum(1 for r_ in rollen if r_ == "aufbau"),
        "erster_teil": rollen[0] if rollen else "?",
        "fills": tuple(fills), "uebergaenge": tuple(uebs), "n_fills": len(fills),
        # --- Besetzung ---
        "klaenge": frozenset(_unterfamilie(k) for k in klaenge if k),
        "familien": frozenset(_familie(k) for k in klaenge if k),
        "lead_klang": _unterfamilie(klaenge[5]) if len(klaenge) > 5 else "",
        "zweit_art": zweit.get("art") or "", "zweit_klang": _unterfamilie(zweit.get("klang") or ""),
        "mastering": str(p.get("mastering") or ""),
        "master_fein": _master_fein(p),                               # die Mastering-Handschrift des Wurfs (ab 1.86)
        "ausreisser": tuple(sorted(p.get("ausreisser") or [])),
        "effekte": round(float(sp5.get("rev", 0)) + float(sp5.get("dly", 0)), 2),
        # --- Groove ---
        "bpm": float(p["g"].get("bpm", 0)), "swing": float(p["g"].get("swing", 0)),
        "kick": frozenset(k for k, s in enumerate(p["muster"][2]["spuren"][0]) if s),
        "hat": frozenset(k for k, s in enumerate(p["muster"][2]["spuren"][2]) if s),
        "bassfig": frozenset(k for k, s in enumerate(p["muster"][2]["spuren"][4]) if s),
        # Ab 1.67: nicht nur die eine Bassfigur des vollen Teils, sondern ihre **Entwicklung** über das Lied – welche
        # Stufen der Bass-Bogen setzt und wie viele verschiedene Figuren dabei herauskommen. Bis 1.65 hatte ein Wurf
        # eine Bassfigur, und „Bass-Figur“ war in der Liste „was ist in fast jedem Wurf gleich“ entsprechend starr.
        "bass_bogen": str((p.get("bassbogen") or {}).get("form") or "–"),
        "bass_stufen": _bass_stufen(p),
        "bass_entw": _bass_entwicklung(p),
        # … und die Textur-Schicht (ab 1.67): Art und Stärke
        "textur": _textur_bild(p),
        "textur_st": float((p.get("textur") or {}).get("staerke") or 0.0),
        # --- Klang ---
        "spektrum": _spektrum(p),
        "dynamik": (max((t.get("energie") or 0.0) for t in teile) - min((t.get("energie") or 0.0) for t in teile)) if teile else 0.0,
        "skala": str(p.get("skala") or ""),
    }
    return m


def _bass_figur(mu):
    """Die Bassfigur einer Variation: welche Sechzehntel besetzt sind, mit Ton, Länge und Versatz (ab 1.67)."""
    L_ = int((list(mu.get("tlen") or []) + [0] * 8)[4] or mu.get("len") or 16)
    return tuple((k, s[1], s[2], (list(s) + [0] * 7)[6]) for k, s in enumerate(mu["spuren"][4][:L_]) if s)


def _bass_stufen(p):
    """Die Stufen des Bass-Bogens in der Reihenfolge der Variationen (ab 1.67)."""
    st = (p.get("bassbogen") or {}).get("stufen") or {}
    return tuple(st.get(str(m), "–") for m in range(13))


def _bass_entwicklung(p):
    """Wie viele verschiedene Bassfiguren ein Wurf über die Variationen mit Bass hat (ab 1.67)."""
    figuren = [_bass_figur(p["muster"][m]) for m in range(min(13, len(p["muster"])))]
    mit = [f for f in figuren if f]
    return (len(set(mit)) / float(len(mit))) if mit else 0.0


def _textur_bild(p):
    t = p.get("textur") if isinstance(p.get("textur"), dict) else None
    if not t or float(t.get("vol", 0.0)) <= 0.0:
        return "–"
    return f"{t.get('art', '?')} {int(round(5 * float(t.get('staerke', 0.0))))}"


def _bogen_noten(p):
    """Die Noten, die der volle Teil in der Spielmethode „Bögen“ wirklich spielt (leer, wenn es keinen Bogen gibt)."""
    try:
        import bogen as _b
        noten, laenge = _b.noten_von(p, 2, "bogen")
        return sorted(noten, key=lambda n: n["p"]), laenge
    except Exception:
        return [], 0


def _bogen_onsets(p):
    noten, laenge = _bogen_noten(p)
    return frozenset(n["p"] for n in noten) if laenge else frozenset()


def _bogen_kontur(p):
    noten, _ = _bogen_noten(p)
    st = [n["s"] for n in noten]
    return tuple(("+" if b > a else "-" if b < a else "0") for a, b in zip(st, st[1:]))


def _versatz_bild(p):
    """Wie die Schläge im Takt liegen: je Spur (Snare, Hats) und Stelle im Schlag der mittlere Versatz in % eines
    Sechzehntels, gerundet auf 2 % – das ist der Groove, den der Track-Charakter schreibt (generator._charakter_groove)."""
    raus = []
    try:
        mu = p["muster"][2]
        for t_ in (1, 2, 3):
            je = {}
            for i, s in enumerate(mu["spuren"][t_][:mu["len"]]):
                if s:
                    je.setdefault(i % 4, []).append((list(s) + [0] * 7)[6])
            for i in range(4):
                w = je.get(i) or [0]
                raus.append(int(round(statistics.mean(w) / 2.0)))
    except Exception:
        return ()
    return tuple(raus)


# ---------------------------------------------------------------------------------------------------------
# Abstände
# ---------------------------------------------------------------------------------------------------------
def _jac(a, b):
    if not a and not b:
        return 0.0
    return 1.0 - len(a & b) / float(len(a | b))


def _zahl(a, b, spanne):
    return min(1.0, abs(a - b) / float(spanne))


def _folge(a, b):
    """Abstand zweier Folgen: wie viel von der kürzeren an derselben Stelle gleich ist (plus Längenunterschied)."""
    if not a and not b:
        return 0.0
    n = min(len(a), len(b))
    gleich = sum(1 for i in range(n) if a[i] == b[i])
    return 1.0 - gleich / float(max(len(a), len(b)))


def _hist(a, b):
    """Abstand zweier Intervall-Verteilungen (als Multimengen)."""
    import collections
    ca, cb = collections.Counter(a), collections.Counter(b)
    if not ca and not cb:
        return 0.0
    gleich = sum((ca & cb).values())
    return 1.0 - 2.0 * gleich / float(len(a) + len(b) or 1)


def abstand(x, y):
    """Zwei Merkmals-Blätter → {Dimension: 0 … 1, "vielfalt": Mittel}"""
    d = {}
    d["melodie"] = statistics.mean([
        _jac(x["mel_onsets"], y["mel_onsets"]),                       # Motiv-Rhythmus
        _folge(x["mel_kontur"], y["mel_kontur"]),                     # Tonhöhen-Kontur
        _hist(x["mel_intervalle"], y["mel_intervalle"]),              # Intervall-Verteilung
        _zahl(x["mel_umfang"], y["mel_umfang"], 10),                  # Tonumfang
        _zahl(x["mel_dichte"], y["mel_dichte"], 8),                   # Dichte
        _zahl(x["mel_start"], y["mel_start"], 8),                     # Hook-Position
        _zahl(x["mel_register"], y["mel_register"], 10),              # Register
        0.0 if x["mel_phrase"] == y["mel_phrase"] else 1.0,           # Phrasenlänge
        0.0 if x["mel_schnitt"] == y["mel_schnitt"] else 1.0,         # Schnitt des Bogens (ab 1.64)
        _jac(x["bog_onsets"], y["bog_onsets"]),                       # Rhythmus der gespielten Linie (ab 1.64)
        _folge(x["bog_kontur"], y["bog_kontur"]),                     # Kontur der gespielten Linie (ab 1.64)
        0.0 if x["mel_motiv"] == y["mel_motiv"] else 1.0,
        0.0 if x["mel_lead"] == y["mel_lead"] else 1.0,
        0.0 if x["mel_form"] == y["mel_form"] else 1.0,
    ])
    d["aufbau"] = statistics.mean([
        0.0 if x["form"] == y["form"] else 1.0,
        _folge(x["rollen"], y["rollen"]),
        _folge(x["takte"], y["takte"]),
        _zahl(x["drop_anteil"], y["drop_anteil"], 0.5),
        _zahl(x["n_break"], y["n_break"], 2),
        _zahl(x["n_drop"], y["n_drop"], 2),
        _zahl(x["takte_ges"], y["takte_ges"], 80),
        0.0 if x["erster_teil"] == y["erster_teil"] else 1.0,
        _hist(x["fills"], y["fills"]),
        _hist(x["uebergaenge"], y["uebergaenge"]),
    ])
    d["besetzung"] = statistics.mean([
        _jac(x["klaenge"], y["klaenge"]),
        _jac(x["familien"], y["familien"]),
        0.0 if x["lead_klang"] == y["lead_klang"] else 1.0,
        0.0 if x["zweit_art"] == y["zweit_art"] else 1.0,
        0.0 if x["zweit_klang"] == y["zweit_klang"] else 1.0,
        0.0 if x["art"] == y["art"] else 1.0,
        0.0 if x["bau"] == y["bau"] else 1.0,
        _zahl(x["effekte"], y["effekte"], 1.0),
    ])
    d["groove"] = statistics.mean([
        _zahl(x["bpm"], y["bpm"], 20),
        _zahl(x["swing"], y["swing"], 0.3),
        _jac(x["kick"], y["kick"]),
        _jac(x["hat"], y["hat"]),
        _jac(x["bassfig"], y["bassfig"]),
        _folge(x["groove_vers"], y["groove_vers"]),                   # wie die Schläge im Takt liegen (ab 1.64)
        0.0 if x["bass_bogen"] == y["bass_bogen"] else 1.0,           # Bass-Bogen: die Form (ab 1.67)
        _folge(x["bass_stufen"], y["bass_stufen"]),                   # … und seine Stufen über die Teile
        _zahl(x["bass_entw"], y["bass_entw"], 0.8),                   # wie stark sich die Figur über das Lied ändert
    ])
    d["klang"] = statistics.mean([
        _zahl(x["spektrum"], y["spektrum"], 0.3),
        _zahl(x["dynamik"], y["dynamik"], 0.5),
        0.0 if x["mastering"] == y["mastering"] else 1.0,
        _folge(x.get("master_fein") or (), y.get("master_fein") or ()),   # … und seine Handschrift im Mastering (ab 1.86)
        0.0 if x["skala"] == y["skala"] else 1.0,
        _zahl(x["textur_st"], y["textur_st"], 0.8),                   # die Textur-Schicht (ab 1.67)
    ])
    d["vielfalt"] = statistics.mean(d[k] for k in DIMENSIONEN)
    return d


# Merkmale, die in der Liste „was ist in fast jedem Wurf gleich“ geprüft werden (Name → wie man den Wert eines Wurfs ausliest)
GLEICH = [
    ("Liedform", lambda m: m["form"]),
    ("Reihenfolge der Teile", lambda m: " ".join(m["rollen"])),
    ("Zahl der Teile", lambda m: str(m["n_teile"])),
    ("Länge des Lieds (Takte)", lambda m: str(m["takte_ges"])),
    ("erster Teil", lambda m: m["erster_teil"]),
    ("erster Drop (Fünftel des Lieds)", lambda m: str(int(min(4, m["drop_anteil"] * 5)))),
    ("Zahl der Breaks", lambda m: str(m["n_break"])),
    ("Zahl der Drops", lambda m: str(m["n_drop"])),
    ("Würfel-Art", lambda m: m["art"]),
    ("Bauart", lambda m: m["bau"]),
    ("Lead-Art", lambda m: m["mel_lead"]),
    ("Motiv", lambda m: m["mel_motiv"]),
    ("Phrasen-Form der Melodie", lambda m: m["mel_form"]),
    ("Bogen-Form", lambda m: m["mel_bogen"]),
    ("Bogen-Schnitt", lambda m: m["mel_schnitt"]),
    ("Groove", lambda m: m["groove"]),
    ("Phrasenlänge (Takte)", lambda m: str(m["mel_phrase"])),
    ("Hook-Rhythmus", lambda m: ",".join(str(k) for k in sorted(m["mel_onsets"]))),
    ("Melodie beginnt auf Stufe", lambda m: str(m["mel_startstufe"])),
    ("Melodie beginnt auf der Eins", lambda m: "ja" if m["mel_start"] == 0 else "nein"),
    ("Tonumfang der Melodie", lambda m: str(m["mel_umfang"])),
    ("Zahl verschiedener Töne", lambda m: str(m["mel_toene"])),
    ("Kick-Muster", lambda m: ",".join(str(k) for k in sorted(m["kick"]))),
    ("Bass-Figur", lambda m: ",".join(str(k) for k in sorted(m["bassfig"]))),
    ("Bass-Bogen", lambda m: m["bass_bogen"]),
    ("Bass-Entwicklung (Fünftel)", lambda m: str(int(min(4, m["bass_entw"] * 5)))),
    ("Textur-Schicht", lambda m: m["textur"]),
    ("Art der zweiten Stimme", lambda m: m["zweit_art"]),
    ("Klang der Melodie", lambda m: m["lead_klang"]),
    ("Leiter", lambda m: m["skala"]),
    ("Mastering", lambda m: m["mastering"]),
    ("Charakter", lambda m: m["charakter"] or "–"),
    ("Überraschung", lambda m: m["ueberraschung"] or "–"),
]


def gleich_liste(blaetter, ab=0.5):
    """[(Merkmal, häufigster Wert, wie oft, von wie vielen)] – absteigend nach Anteil, nur ab „ab“ (Standard: die Hälfte)."""
    import collections
    aus = []
    n = len(blaetter)
    for name, hol in GLEICH:
        c = collections.Counter(hol(m) for m in blaetter)
        wert, oft = c.most_common(1)[0]
        if oft / float(n) >= ab:
            aus.append((name, wert, oft, n, len(c)))
    aus.sort(key=lambda x: -x[2])
    return aus


# Merkmale, bei denen nicht EIN Wert, sondern ein kleiner Vorrat die Vielfalt deckelt („zu 80 % aus denselben drei Mustern“)
DREI = [("Hook-Rhythmus", lambda m: ",".join(str(k) for k in sorted(m["mel_onsets"]))),
        ("Tonhöhen-Kontur", lambda m: "".join(m["mel_kontur"])),
        ("Motiv", lambda m: m["mel_motiv"]),
        ("Liedform", lambda m: m["form"]),
        ("Reihenfolge der Teile", lambda m: " ".join(m["rollen"])),
        ("Lead-Art", lambda m: m["mel_lead"]),
        ("Klang der Melodie", lambda m: m["lead_klang"]),
        ("Fill-Folge", lambda m: ",".join(m["fills"][:6]))]


def drei_liste(blaetter):
    """[(Merkmal, Anteil der drei häufigsten Werte, Zahl verschiedener Werte)] – absteigend."""
    import collections
    n = float(len(blaetter))
    aus = []
    for name, hol in DREI:
        c = collections.Counter(hol(m) for m in blaetter)
        aus.append((name, sum(x for _, x in c.most_common(3)) / n, len(c)))
    aus.sort(key=lambda x: -x[1])
    return aus


def stil_messen(stil, wuerfe, ab=1):
    gedaechtnis.leeren(stil)
    blaetter = [merkmale(stil, s, merken="--ohne-gedaechtnis" not in sys.argv) for s in range(ab, ab + wuerfe)]
    paare = [abstand(blaetter[i], blaetter[j]) for i in range(len(blaetter)) for j in range(i + 1, len(blaetter))]
    mittel = {k: statistics.mean(d[k] for d in paare) for k in (DIMENSIONEN + ("vielfalt",))} if paare else {}
    mittel["zwillinge"] = (sum(1 for d in paare if d["vielfalt"] < 0.35) / float(len(paare))) if paare else 0.0
    mittel["eingaengig"] = statistics.mean(m["mel_punkte"] for m in blaetter)
    mittel["gleich"] = [[a, b, c, d, e] for a, b, c, d, e in gleich_liste(blaetter)]
    mittel["drei"] = [[a, round(b, 3), c] for a, b, c in drei_liste(blaetter)]
    mittel["motive"] = len({m["mel_motiv"] for m in blaetter})
    mittel["formen"] = len({m["form"] for m in blaetter})
    mittel["hooks"] = len({m["mel_onsets"] for m in blaetter})
    mittel["charaktere"] = len({m["charakter"] for m in blaetter if m["charakter"]})
    mittel["ueberraschungen"] = sum(1 for m in blaetter if m["ueberraschung"])
    return mittel


def main():
    a = sys.argv[1:]
    zahlen = [x for x in a if x.isdigit()]
    wuerfe = int(zahlen[0]) if zahlen else 20
    stile = (_opt("--stile") or ",".join(g.STIL_NAMEN)).split(",")
    if _opt("--kandidaten"):
        ohrwurm.KANDIDATEN = int(_opt("--kandidaten"))
    alt = json.load(open(_opt("--vergleich"), encoding="utf-8")) if _opt("--vergleich") else {}
    fort = _opt("--fortsetzen")
    if fort:
        os.makedirs(fort, exist_ok=True)
    kurz = "--kurz" in a
    erg = {}
    kopf = ("Stil".ljust(16) + "".join(k[:9].rjust(10) for k in (DIMENSIONEN + ("vielfalt", "zwillinge", "eingaengig")))
            + "  Motive Formen Hooks")
    print(kopf, flush=True)
    for stil in stile:
        datei = os.path.join(fort, f"{stil.replace('/', '-')}.json") if fort else None
        if datei and os.path.exists(datei):
            with open(datei, encoding="utf-8") as f:
                erg[stil] = json.load(f)
        else:
            erg[stil] = stil_messen(stil, wuerfe)
            if datei:
                with open(datei, "w", encoding="utf-8") as f:
                    json.dump(erg[stil], f, ensure_ascii=False, indent=1)
        m = erg[stil]
        zeile = stil.ljust(16)
        for k in (DIMENSIONEN + ("vielfalt", "zwillinge", "eingaengig")):
            v, a_ = m.get(k), (alt.get(stil) or {}).get(k)
            if v is None:
                zeile += "–".rjust(10)
            elif a_ is not None:
                zeile += f"{a_ * 100:3.0f}→{v * 100:3.0f}".rjust(10)
            else:
                zeile += f"{v * 100:7.1f} %".rjust(10)
        zeile += f"  {m.get('motive', 0):6d} {m.get('formen', 0):6d} {m.get('hooks', 0):5d}"
        print(zeile, flush=True)
        if not kurz:
            for name, wert, oft, n, versch in m.get("gleich") or []:
                print(f"      {oft:3d}/{n}  {name}: {str(wert)[:70]}  ({versch} verschiedene)", flush=True)
            print("      — die drei häufigsten Werte decken:", flush=True)
            for name, anteil, versch in m.get("drei") or []:
                print(f"        {anteil * 100:5.1f} %  {name}  ({versch} verschiedene)", flush=True)
    if _opt("--json"):
        with open(_opt("--json"), "w", encoding="utf-8") as f:
            json.dump(erg, f, ensure_ascii=False, indent=1)
    return erg


if __name__ == "__main__":
    main()
