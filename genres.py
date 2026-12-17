# -*- coding: utf-8 -*-
"""
Tekk-Maschine – Genre-Identität: woran man jeden Stil erkennt (Merkmale), was er immer tut (Pflicht) und was er nie tut (Verbote).

Wird vom Unterscheidbarkeits-Test (tests/genre_identitaet_test.py) und vom Mess-Werkzeug (werkzeug/genre_messen.py) benutzt.
Der Würfel selbst (generator.py) braucht diese Datei nicht – sie misst nur, was er gebaut hat (ohne Ton, nur aus den Mustern
und Klängen). Die Regeln für Menschen stehen in GENRES.md.

Gemessen wird, was man hört: die Variationen der Lied-Kette, so oft gewichtet, wie sie gespielt werden.
"""
import math

import generator

L = 32


def _ansch(spur, laenge):
    return [(k, s) for k, s in enumerate(spur[:laenge]) if s]


def _klangname(sp):
    """der Name des Klangs einer Spur ohne Fach („frei/blas Melodica 2“ → „blas Melodica 2“); Synth → „synth“"""
    if sp["p"].get("typ", 0) >= 0.5:
        return "synth"
    k = sp.get("eigen") or ""
    return k.split("/", 1)[-1] if k else "werk"


FAMILIEN = ("synth", "blas", "taste", "saite", "streich", "ton", "atmo", "psy", "perc", "fx", "bass", "werk", "stimme")


def _familie(name):
    if name in ("synth", "werk"):
        return name
    vorn = name.split(" ", 1)[0]
    return vorn if vorn in FAMILIEN else "werk"


def merkmale(p):
    """Zahlen, an denen man einen Wurf erkennt – aus den Mustern der Lied-Kette (gewichtet nach Wiederholungen) und den Klängen."""
    g = p["g"]
    kette = list(p.get("kette") or range(13))
    wdh = list(p.get("kette_n") or [1] * len(kette))
    zahl = {}
    for m, n in zip(kette, wdh):
        zahl[m] = zahl.get(m, 0) + max(1, int(n))
    summe = float(sum(zahl.values())) or 1.0
    f = dict.fromkeys(("kick_takt", "kick_vier", "kick_eins", "kick_drei_allein", "snare_24", "snare_3", "snare_off", "snare_takt",
                       "hat_takt", "hat_off", "hat_16", "hat_wirbel", "bass_takt", "bass_laenge", "bass_off", "bass_still", "bass_auf_kick",
                       "akk_takt", "akk_off", "akk_laenge", "mel_takt", "mel_laenge", "fx_takt", "ohne_kick", "ohne_bass", "nur_trommel_bass",
                       "bewegung", "echo_wurf", "perc_takt", "kick_extra", "kick_drei", "bass_16", "bass_roll", "bass_oktav", "mel_slide",
                       "snare_wirbel", "skank"), 0.0)
    anteil = {}                                         # Anteils-Merkmale: nur über die Muster gemittelt, in denen die Spur spielt

    def mit(name, wert, w):
        a_ = anteil.setdefault(name, [0.0, 0.0])
        a_[0] += w * wert
        a_[1] += w
    for m, n in zahl.items():
        mu = p["muster"][m]
        L_ = mu["len"]
        takte = max(1.0, L_ / 16.0)
        w = n / summe
        sp = mu["spuren"]
        ki, sn, ha, of, ba, me, ak, fx = (_ansch(sp[t], L_) for t in range(8))
        kpos = {k for k, _ in ki}
        f["kick_takt"] += w * len(ki) / takte
        f["kick_vier"] += w * (sum(1 for k in range(0, L_, 4) if k in kpos) / (L_ / 4.0))
        f["kick_eins"] += w * (sum(1 for k in range(0, L_, 16) if k in kpos) / takte)
        f["kick_drei_allein"] += w * (sum(1 for k in range(0, L_, 16) if (k + 8) in kpos and k not in kpos) / takte)
        f["kick_drei"] += w * (sum(1 for k in range(0, L_, 16) if (k + 8) in kpos) / takte)
        f["kick_extra"] += w * sum(1 for k in kpos if k % 4) / takte
        laut = [(k, s) for k, s in sn if s[0] >= 80]
        if laut:
            mit("snare_24", sum(1 for k, _ in laut if k % 16 in (4, 12)) / len(laut), w)
            mit("snare_3", sum(1 for k, _ in laut if k % 16 == 8) / len(laut), w)
            mit("snare_off", sum(1 for k, _ in laut if k % 4 == 2) / len(laut), w)
        f["snare_takt"] += w * len(laut) / takte
        if sn:
            mit("snare_wirbel", sum(1 for _, s in sn if s[4] >= 3) / len(sn), w)
        f["hat_takt"] += w * len(ha) / takte
        if ha:
            mit("hat_off", sum(1 for k, _ in ha if k % 4 == 2) / len(ha), w)
            mit("hat_16", sum(1 for k, _ in ha if k % 2 == 1) / len(ha), w)
            mit("hat_wirbel", sum(1 for _, s in ha if s[4] >= 2) / len(ha), w)
        f["perc_takt"] += w * len(of) / takte
        f["bass_takt"] += w * len(ba) / takte
        if ba:
            mit("bass_laenge", sum(s[2] for _, s in ba) / len(ba), w)
            mit("bass_off", sum(1 for k, _ in ba if k % 4 == 2) / len(ba), w)
            mit("bass_auf_kick", sum(1 for k, _ in ba if k in kpos) / len(ba), w)
            mit("bass_16", sum(1 for k, _ in ba if k % 2 == 1) / len(ba), w)
            schlaege = {k // 4 for k, _ in ba}
            mit("bass_roll", sum(1 for k, _ in ba if k % 4) / max(1, len(schlaege)), w)     # Bass-Töne zwischen den Vierteln je Schlag (KBBB = 3)
            no = [s[1] for _, s in ba]
            mit("bass_oktav", sum(1 for a, b in zip(no, no[1:]) if abs(a - b) == 12) / max(1, len(no) - 1), w)
            klingt = set()
            for k, s in ba:
                klingt.update(range(k, min(L_, k + max(1, s[2]))))
            f["bass_still"] += w * (1 - len(klingt) / float(L_))
        else:
            f["bass_still"] += w
        f["akk_takt"] += w * len(ak) / takte
        if ak:
            mit("akk_off", sum(1 for k, _ in ak if k % 8 != 0) / len(ak), w)
            mit("akk_laenge", sum(min(16, s[2]) for _, s in ak) / len(ak), w)
            mit("skank", sum(1 for k, s in ak if k % 8 != 0 and s[2] <= 2) / len(ak), w)
        f["mel_takt"] += w * len(me) / takte
        if me:
            mit("mel_laenge", sum(min(16, s[2]) for _, s in me) / len(me), w)
            mit("mel_slide", sum(1 for _, s in me if s[5]) / len(me), w)
        f["fx_takt"] += w * len(fx) / takte
        f["ohne_kick"] += w * (not ki)
        f["ohne_bass"] += w * (not ba)
        f["nur_trommel_bass"] += w * (bool(ki or sn) and bool(ba) and not me and not ak)
        auto = mu.get("auto") or {}
        f["bewegung"] += w * len([z for z in auto if z != "g:filter" and z.split(":")[-1] not in ("rel", "fan", "glide")])   # (Hüllkurven gehaltener Melodien sind kein Mischpult)
        f["echo_wurf"] += w * len([z for z in auto if z.endswith(":dly") or z in ("g:dly_fb", "g:dly_mix")])
    for name, (summe_, gew) in anteil.items():
        f[name] = summe_ / gew if gew else 0.0
    # Einprägsamkeit der Melodie (Spur 6): kehrt der Rhythmus des ersten Takts im zweiten wieder, gehören die Melodien der Variationen
    # zum selben Motiv (Ähnlichkeit zur Melodie des vollen Teils), läuft sie in Schritten mit sinnvollem Umfang (Kontur)?
    def mel(m):
        mu = p["muster"][m]
        return {k: s for k, s in enumerate(mu["spuren"][5][:mu["len"]]) if s}
    ref = mel(2) if len(mel(2)) >= 3 else max((mel(m) for m in zahl), key=len)
    wdh, treue, schritte, umfang, n_ = 0.0, 0.0, 0.0, 0.0, 0.0
    doppel = 0.0
    for m, n in zahl.items():
        t = mel(m)
        mu = p["muster"][m]
        t6 = {k: s for k, s in enumerate(mu["spuren"][6][:mu["len"]]) if s}
        if len(t) >= 4 and len(t6) >= 4 and max(len([k for k in t if k // 16 == b]) for b in (0, 1)) >= 4 \
                and max(len([k for k in t6 if k // 16 == b]) for b in (0, 1)) >= 4 and sum(s[2] for s in t6.values()) / len(t6) <= 4 \
                and abs(sum(s[1] for s in t.values()) / len(t) - sum(s[1] for s in t6.values()) / len(t6)) < 7:
            doppel += n / summe
        if len(t) < 3:
            continue
        # kehrt der Rhythmus wieder? (im nächsten Takt, im nächsten halben Takt – oder als Dreier-/Sechser-Figur gegen den Takt)
        L5 = p["muster"][m]["len"]
        wieder = 0.0
        for schub in (16, 8, 12, 6, 3):
            vorn = [k for k in t if k + schub < L5]
            if len(vorn) >= 2:
                wieder = max(wieder, sum(1 for k in vorn if (k + schub) in t) / len(vorn))
        wdh += n * wieder
        treue += n * len(set(t) & set(ref)) / max(1, len(set(t) | set(ref)))
        no = [t[k][1] for k in sorted(t)]
        iv = [abs(y - x) for x, y in zip(no, no[1:]) if y != x]
        schritte += n * (sum(1 for x in iv if x <= 7 or x == 12) / len(iv) if iv else 1.0)
        umfang += n * (max(no) - min(no))
        n_ += n
    f.update(motiv_wdh=wdh / n_ if n_ else 0.0, motiv_treue=treue / n_ if n_ else 0.0, kontur_schritte=schritte / n_ if n_ else 0.0,
             kontur_umfang=umfang / n_ if n_ else 0.0, zwei_leads=doppel)
    f["einpraegsam"] = (f["motiv_wdh"] + f["motiv_treue"]) / 2
    sp = p["spuren"]
    fam5, fam6, fam4 = _familie(_klangname(sp[5])), _familie(_klangname(sp[6])), _familie(_klangname(sp[4]))
    f.update(
        bpm=float(g["bpm"]),
        tempo_log=math.log(float(g["bpm"])),
        # gefühltes Tempo: wo die Snare nur auf der Drei schlägt (Halbtakt, One Drop), zählt man halb so schnell
        gefuehlt_log=math.log(float(g["bpm"]) * (0.5 if f["snare_3"] > 0.5 else 1.0)),
        swing=float(g.get("swing", 0)),
        hall=float(g.get("rev_size", 0.6)),
        echos=float(g.get("dly_fb", 0.45)),
        echo_spuren=sum(float(sp[t]["p"].get("dly", 0)) for t in (1, 3, 5, 6, 7)) / 5.0,
        hall_spuren=sum(float(sp[t]["p"].get("rev", 0)) for t in (1, 3, 5, 6, 7)) / 5.0,
        zerre=float(g.get("drive", 0)) + float(sp[0]["p"].get("drive", 0)),
        psy_effekt=float(sp[5]["p"].get("fx2", 0)) + float(sp[7]["p"].get("fx2", 0)),
        wobble=float(any(z == "p:4:wob" for mu in p["muster"][:13] for z in (mu.get("auto") or {}))),
        bass_synth=float(sp[4]["p"].get("typ", 0) >= 0.5),
        mel_synth=float(fam5 == "synth"),
        mel_res=float(sp[5]["p"].get("res", 0)) if fam5 == "synth" else 0.0,
        akk_synth=float(fam6 == "synth"),
        moll=float(p.get("skala") in _MOLLIG),
        dunkel=float(p.get("skala") in _DUNKLE),
    )
    b = sp[4]["p"]
    f["bass_trocken"] = float(abs(float(b.get("pan", 0))) < 0.01 and float(b.get("dly", 0)) <= 0.0 and float(b.get("rev", 0)) <= 0.05)
    f["bass_voll"] = float((float(b.get("sub", 0)) >= 0.5 and float(b.get("drive", 0)) >= 0.1) if b.get("typ", 0) >= 0.5 else float(b.get("drive", 0)) >= 0.05)
    f["mel_da"] = float(n_ > 0)
    f["_spielart"] = p.get("hiphop_art") or p.get("spielart") or ""
    f["_skala"] = p.get("skala", "")
    for fam in FAMILIEN:
        f["mel_" + fam] = float(fam5 == fam)
        f["akk_" + fam] = float(fam6 == fam)
        f["bassklang_" + fam] = float(fam4 == fam)
    f["_familien"] = (fam4, fam5, fam6)
    f["_namen"] = tuple(_klangname(s) for s in sp)
    return f


ZAHLEN = None
# was man hört – die Merkmale für den Klassifikator (die Klang-Fächer einzeln wären zu viele, sie verwässern den Abstand)
KERN = ("tempo_log", "gefuehlt_log", "swing", "kick_takt", "kick_vier", "kick_eins", "kick_drei", "kick_drei_allein", "kick_extra",
        "snare_24", "snare_3", "snare_off", "snare_takt", "snare_wirbel", "hat_takt", "hat_off", "hat_16", "hat_wirbel", "perc_takt",
        "bass_takt", "bass_laenge", "bass_off", "bass_still", "bass_auf_kick", "bass_16", "bass_roll", "bass_oktav", "bass_synth",
        "akk_takt", "akk_off", "akk_laenge", "skank", "mel_takt", "mel_laenge", "mel_synth", "mel_res", "mel_slide",
        "psy_effekt", "wobble", "echos", "hall", "echo_spuren", "hall_spuren", "zerre", "echo_wurf", "bewegung",
        "ohne_kick", "ohne_bass", "nur_trommel_bass", "fx_takt", "dunkel", "moll")


def vektor(f):
    """Die Merkmale als Liste fester Reihenfolge (nur Zahlen, ohne die mit „_“)"""
    global ZAHLEN
    if ZAHLEN is None:
        ZAHLEN = [k for k in KERN if k in f]
    return [float(f.get(k, 0.0)) for k in ZAHLEN]


# ---------------------------------------------------------------------------------------------
# Nächster Schwerpunkt: ein einfacher Klassifikator. Wenn er die Stile auseinanderhält, hört man sie auch.
# ---------------------------------------------------------------------------------------------
def schwerpunkte(daten):
    """daten: [(stil, vektor)] → (Mittel je Merkmal, Streuung je Merkmal, Schwerpunkt je Stil) – Merkmale auf gleiche Skala gebracht"""
    n = len(daten[0][1])
    mittel = [sum(v[i] for _, v in daten) / len(daten) for i in range(n)]
    # Streuung innerhalb der Stile (gemittelt): ein Merkmal zählt so viel, wie es die Stile trennt – nicht, wie sehr es überhaupt schwankt
    roh = {}
    for stil, v in daten:
        roh.setdefault(stil, []).append(v)
    mi = {s: [sum(v[i] for v in vs) / len(vs) for i in range(n)] for s, vs in roh.items()}
    streu = [math.sqrt(sum((v[i] - mi[s][i]) ** 2 for s, vs in roh.items() for v in vs) / len(daten)) for i in range(n)]
    gesamt = [math.sqrt(sum((v[i] - mittel[i]) ** 2 for _, v in daten) / len(daten)) or 1.0 for i in range(n)]
    streu = [max(x, 0.15 * g_) for x, g_ in zip(streu, gesamt)]          # (ein Merkmal, das in einem Stil nie schwankt, soll nicht allein entscheiden)
    je = {}
    for stil, v in daten:
        je.setdefault(stil, []).append([(v[i] - mittel[i]) / streu[i] for i in range(n)])
    sp = {s: [sum(x[i] for x in vs) / len(vs) for i in range(n)] for s, vs in je.items()}
    return mittel, streu, sp


def erkennen(v, modell_):
    mittel, streu, sp = modell_
    z = [(v[i] - mittel[i]) / streu[i] for i in range(len(v))]
    return min(sp, key=lambda s: sum((a - b) ** 2 for a, b in zip(z, sp[s])))


def abstaende(modell_):
    """Abstand der Schwerpunkte je Stil-Paar (aufsteigend: die ähnlichsten zuerst)"""
    sp = modell_[2]
    st = list(sp)
    paare = [(math.sqrt(sum((a - b) ** 2 for a, b in zip(sp[x], sp[y]))), x, y) for i, x in enumerate(st) for y in st[i + 1:]]
    return sorted(paare)


def wuerfe(stil, saaten, arten=None):
    """Würfe eines Stils – mit den Würfel-Arten so gemischt, wie „Gemischt“ sie auslost (oder alle „Klassisch“)"""
    import random as _r
    raus = []
    for s in saaten:
        art = "Klassisch" if arten is None else _r.Random(f"art/{stil}/{s}").choices([a for a, _ in arten], [w for _, w in arten])[0]
        raus.append(generator.erzeugen(stil, saat=s, art=art))
    return raus


# ---------------------------------------------------------------------------------------------
# Pflicht und Verbote je Stil: (Text, Prüfung auf den Merkmalen). Pflicht: in fast jedem Wurf (≥ 95 %), Verbote: nie.
# ---------------------------------------------------------------------------------------------
def _bpm(lo, hi):
    return lambda f: lo <= f["bpm"] <= hi


PROFILE = {}


def profil(stil, pflicht=(), verbote=()):
    PROFILE[stil] = dict(pflicht=list(pflicht), verbote=list(verbote))


def pruefen(stil, f):
    """→ (verfehlte Pflichten, gebrochene Verbote) als Texte"""
    pr = PROFILE.get(stil, {})
    return [t for t, fn in pr.get("pflicht", []) if not fn(f)], [t for t, fn in pr.get("verbote", []) if fn(f)]


# ---- gemeinsam für alle Stile: Bass und Melodie (voll, mitreißend, einprägsam) ----
GEMEINSAM_PFLICHT = [
    ("der Bass ist trocken und mittig (kein Hall, kein Echo auf dem Sub, Mono)", lambda f: f["bass_trocken"] == 1),
    ("der Bass klingt voll: Sub und etwas Sättigung (Obertöne für kleine Boxen)", lambda f: f["bass_voll"] == 1),
    ("die Melodie ist ein Motiv: der Rhythmus kehrt wieder, die Variationen gehören dazu", lambda f: not f["mel_da"] or f["einpraegsam"] >= 0.45),
    ("die Melodie hat eine klare Kontur (keine wilden Sprünge über die Quinte, außer Oktaven)", lambda f: not f["mel_da"] or f["kontur_schritte"] >= 0.75),
]
GEMEINSAM_VERBOTE = [
    ("zwei Leadstimmen zugleich dicht im selben Register", lambda f: f["zwei_leads"] > 0.05),
]
_GERADE = ("Kick gerade auf jeder Viertel", lambda f: f["kick_vier"] >= 0.6)
_KEIN_SWING = ("Swing", lambda f: f["swing"] > 0.01)
_KEIN_PSY = ("Psy-Effekt (Phaser/Flanger auf der Linie)", lambda f: f["psy_effekt"] > 0)
_KEIN_WOBBLE = ("Wobble-Bass", lambda f: f["wobble"] > 0)
# Die „dunklen“ Leitern: kleine Sekunde oder übermäßige Sekunde über dem Grundton – das, was Dark Psy, Psycore und Hi-Tech
# ihren Klang gibt. Ab 1.66 gehören Doppelharmonisch (zwei übermäßige Sekunden) und Lokrisch (verminderte Quinte) dazu.
# Ganzton steht bewusst NICHT hier: es hat eine große Terz und klingt eher schwebend als finster.
_DUNKLE = ("Phrygisch", "Harmonisch", "Hijaz", "Doppelharmonisch", "Lokrisch")
_MOLLIG = ("Moll",) + _DUNKLE                 # „Moll oder dunkler“ (Darkwave)

profil("Tekk", [("166–176 BPM", _bpm(164, 178)), _GERADE, ("die Kick hüpft (Vorschläge zwischen den Vierteln)", lambda f: f["kick_extra"] >= 0.4),
                ("Off-Beat-Bass", lambda f: f["bass_off"] >= 0.4)],
       [_KEIN_SWING, _KEIN_PSY, ("rollender Psy-Bass", lambda f: f["bass_roll"] > 2.2), ("Halbtakt-Snare", lambda f: f["snare_3"] > 0.3)])
profil("Hardtekk", [("180–192 BPM", _bpm(178, 194)), _GERADE, ("verzerrte Kick", lambda f: f["zerre"] >= 0.25),
                    ("Clap auf Zwei und Vier", lambda f: f["snare_24"] >= 0.5), ("Off-Beat-Bass", lambda f: f["bass_off"] >= 0.4)],
       [_KEIN_SWING, _KEIN_PSY, ("hüpfende Kick wie im Tekk", lambda f: f["kick_extra"] > 1.0), ("rollender Psy-Bass", lambda f: f["bass_roll"] > 2.2)])
profil("Techno", [("128–136 BPM", _bpm(126, 138)), _GERADE, ("Clap/Snare auf Zwei und Vier", lambda f: f["snare_24"] >= 0.5),
                  ("tiefer Off-Beat-Bass (Rumpeln)", lambda f: f["bass_off"] >= 0.5)],
       [_KEIN_PSY, ("rollender Psy-Bass", lambda f: f["bass_roll"] > 2.2), ("gleitende Acid-Linie", lambda f: f["mel_slide"] > 0)])
profil("Acid", [("136–144 BPM", _bpm(134, 146)), _GERADE, ("die 303-Linie: Synth mit viel Resonanz", lambda f: f["mel_synth"] == 1 and f["mel_res"] >= 0.65),
                ("die 303 gleitet (gebundene Töne)", lambda f: f["mel_slide"] > 0)],
       [_KEIN_PSY, ("ein Instrument statt der 303", lambda f: f["mel_synth"] == 0), ("rollender Psy-Bass", lambda f: f["bass_roll"] > 2.2)])
profil("Psy-Bounce", [("146–152 BPM", _bpm(144, 154)), _GERADE, ("Bounce-Bass K–B–B", lambda f: 1.4 <= f["bass_roll"] <= 2.3),
                      ("Psy-Effekt auf der Linie", lambda f: f["psy_effekt"] > 0)],
       [_KEIN_SWING, ("rollender KBBB-Bass wie im Psytrance", lambda f: f["bass_roll"] > 2.4)])
profil("Ambient-Techno", [("112–124 BPM", _bpm(110, 126)), _GERADE, ("Flächen liegen lang", lambda f: f["akk_laenge"] >= 4)],
       [_KEIN_PSY, ("Acid-Linie", lambda f: f["mel_res"] >= 0.6), ("Zerre", lambda f: f["zerre"] > 0.2)])
profil("Psytrance", [("140–146 BPM", _bpm(138, 148)), _GERADE, ("rollender Bass (KBBB)", lambda f: f["bass_roll"] >= 2.0),
                     ("Psy-Effekt", lambda f: f["psy_effekt"] > 0)],
       [_KEIN_SWING, ("Halbtakt-Snare", lambda f: f["snare_3"] > 0.3)])
profil("Dark Psy", [("150–164 BPM", _bpm(148, 166)), _GERADE, ("rollender Bass (KBBB)", lambda f: f["bass_roll"] >= 2.0),
                    ("dunkle Tonleiter (Phrygisch, Harmonisch Moll, Phrygisch-Dominant, Doppelharmonisch, Lokrisch)", lambda f: f["_skala"] in _DUNKLE), ("Psy-Effekt", lambda f: f["psy_effekt"] > 0)],
       [_KEIN_SWING, ("Dur", lambda f: f["_skala"] in ("Dur", "Mixolydisch"))])
profil("Hi-Tech", [("178–198 BPM", _bpm(176, 200)), _GERADE, ("Snare auf den Off-Beats", lambda f: f["snare_off"] >= 0.5),
                   ("der zwitschernde Synth-Lead", lambda f: f["mel_synth"] == 1), ("Psy-Effekt", lambda f: f["psy_effekt"] > 0)],
       [_KEIN_SWING, ("Dur", lambda f: f["_skala"] in ("Dur", "Mixolydisch"))])
profil("Psycore", [("200–228 BPM", _bpm(196, 232)), _GERADE, ("rollender Bass", lambda f: f["bass_roll"] >= 2.0), ("Psy-Effekt", lambda f: f["psy_effekt"] > 0)],
       [_KEIN_SWING, ("Dur", lambda f: f["_skala"] in ("Dur", "Mixolydisch"))])
profil("Downtempo", [("84–104 BPM", _bpm(82, 106)), ("Swing", lambda f: f["swing"] >= 0.08), ("Snare auf Zwei und Vier", lambda f: f["snare_24"] >= 0.4)],
       [_KEIN_PSY, _KEIN_WOBBLE, ("Kick gerade durch wie im Techno", lambda f: f["kick_vier"] > 0.6)])
profil("Dub", [("124–150 BPM (in Vierteln gezählt – gefühlt halb so schnell)", _bpm(122, 152)), ("Rim/Snare auf der Drei (Roots, Steppers, Ethno-Dub, Digital)", lambda f: f["snare_3"] >= 0.6),
               ("Skank neben dem Schlag", lambda f: f["skank"] >= 0.6), ("der Bass atmet (mindestens ein Viertel Pause)", lambda f: f["bass_still"] >= 0.25),
               ("Echo-Würfe des Dub-Mischers", lambda f: f["echo_wurf"] >= 0.5), ("lange Echos", lambda f: f["echos"] >= 0.55)],
       [_KEIN_PSY, _KEIN_WOBBLE, ("Snare auf Zwei und Vier", lambda f: f["snare_24"] > 0.15), ("Synth-Melodie", lambda f: f["mel_synth"] == 1),
        ("Hat-Wirbel", lambda f: f["hat_wirbel"] > 0.0)])
profil("Dub-Techno", [("114–124 BPM", _bpm(112, 126)), _GERADE, ("Dub-Akkorde neben dem Schlag", lambda f: f["skank"] >= 0.5),
                      ("lange Echos", lambda f: f["echos"] >= 0.55)],
       [_KEIN_PSY, ("Acid-Linie", lambda f: f["mel_res"] >= 0.6)])
profil("Synthwave", [("86–108 BPM", _bpm(84, 110)), ("Snare auf Zwei und Vier (Gate-Hall)", lambda f: f["snare_24"] >= 0.4),
                     ("treibender Achtel-Bass", lambda f: f["bass_takt"] >= 4)],
       [_KEIN_SWING, _KEIN_PSY, ("dunkle Tonleiter (das ist Darkwave)", lambda f: f["_skala"] in _DUNKLE)])
profil("Darkwave", [("112–132 BPM", _bpm(110, 134)), ("Moll oder dunkler", lambda f: f["moll"] == 1), ("sturer Achtel-Bass", lambda f: f["bass_takt"] >= 4)],
       [_KEIN_SWING, _KEIN_PSY, ("Oktav-Hüpfer im Bass (das ist Synthwave)", lambda f: f["bass_oktav"] > 0.15)])
profil("Hip-Hop", [("Boom Bap/Lo-Fi 72–96 mit Swing, Trap 134–150", lambda f: (134 <= f["bpm"] <= 150) if f["_spielart"] == "Trap" else (f["bpm"] <= 96 and f["swing"] >= 0.12)),
                   ("Trap: Hat-Wirbel", lambda f: f["_spielart"] != "Trap" or f["hat_wirbel"] > 0)],
       [_KEIN_PSY, _KEIN_WOBBLE, ("Kick gerade durch", lambda f: f["kick_vier"] > 0.6)])
profil("Dubstep", [("138–142 BPM", _bpm(136, 144)), ("Snare auf der Drei (halbes Tempo)", lambda f: f["snare_3"] >= 0.6), ("Wobble-Bass", lambda f: f["wobble"] > 0)],
       [_KEIN_SWING, _KEIN_PSY, ("Hat-Wirbel (die gehören dem Trap)", lambda f: f["hat_wirbel"] > 0.0)])
profil("Glitch-Hop", [("100–112 BPM", _bpm(98, 114)), ("Snare-Stotter", lambda f: f["snare_wirbel"] > 0)],
       [_KEIN_PSY, ("Kick gerade durch", lambda f: f["kick_vier"] > 0.6)])
for _p in PROFILE.values():
    _p["pflicht"] += GEMEINSAM_PFLICHT
    _p["verbote"] += GEMEINSAM_VERBOTE
