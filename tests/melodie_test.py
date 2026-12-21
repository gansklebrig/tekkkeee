#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Melodien und Variationen messen (ohne Ton): jeder Stil wird mehrfach gewürfelt und geprüft, ob die Melodie singt
(nicht nur Tonwiederholungen, sinnvoller Tonumfang, meist Schritte statt wilder Sprünge), ob die Phrasen wiederkehren
und sich abwandeln, ob die Variationen verschieden dicht sind und ob jeder Stil mehrere Ketten-Folgen kennt."""
import os
import random
import statistics
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
os.environ.setdefault("TM_DATEN", tempfile.mkdtemp(prefix="tekk-melodie-"))

import generator as g  # noqa: E402
import melodie  # noqa: E402
from modell import SKALEN  # noqa: E402

fehler = []
N = 12


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


def toene(mu, spur=5):
    return {k: v for k, v in enumerate(mu["spuren"][spur][:mu["len"]]) if v}


def kennzahlen(t):
    ks = sorted(t)
    no = [t[k][1] for k in ks]
    iv = [abs(b - a) for a, b in zip(no, no[1:])]
    return dict(wdh=sum(x == 0 for x in iv) / len(iv), schritt=sum(1 <= x <= 2 for x in iv) / len(iv),
                sprung=sum(x > 7 and x != 12 for x in iv) / len(iv), umfang=max(no) - min(no), verschieden=len(set(no)))


# 1. die Melodie-Bausteine selbst (echte Instrumente, tragende Melodie über schnellem Beat)
for name, fn in (("melodie", lambda r, sk: g.melodie(r, sk, r.choice([0.3, 0.5, 0.8]))), ("tragend", lambda r, sk: g.tragend(r, sk, ruhe=r.random()))):
    werte, gleich_rh, gleich_ton = [], 0, 0
    for i in range(300):
        r = random.Random(i)
        sk = r.choice([s for s in SKALEN if s != "Chromatisch"])
        t = fn(r, sk)
        if len(t) >= 3:
            werte.append(kennzahlen(t))
        t1 = {k: v[1] for k, v in t.items() if k < 16}
        t2 = {k - 16: v[1] for k, v in t.items() if k >= 16}
        gleich_rh += len(set(t1) & set(t2)) / max(1, len(set(t1) | set(t2))) >= 0.5
        gleich_ton += t1 == t2
    m = {k: statistics.mean(w[k] for w in werte) for k in werte[0]}
    pruef(m["schritt"] >= 0.3, f"{name}: läuft meist in Schritten ({m['schritt']:.0%} Schritte)")
    pruef(m["sprung"] <= 0.12, f"{name}: kaum wilde Sprünge ({m['sprung']:.0%} über eine Quinte, ohne Oktaven)")
    pruef(m["wdh"] <= 0.25, f"{name}: nicht nur Tonwiederholungen ({m['wdh']:.0%})")
    pruef(4 <= m["umfang"] <= 14, f"{name}: singbarer Tonumfang (im Mittel {m['umfang']:.1f} Halbtöne)")
    pruef(gleich_rh >= 200, f"{name}: der Rhythmus des ersten Takts kehrt im zweiten wieder ({gleich_rh} von 300)")
    pruef(gleich_ton <= 60, f"{name}: … aber der zweite Takt antwortet anders ({300 - gleich_ton} von 300)")

# 2. ganze Würfe je Stil
for stil in g.STIL_NAMEN:
    ketten, stufen, umf, versch, dicht_core = set(), [], [], [], []
    for s in range(1, N + 1):
        p = g.erzeugen(stil, saat=s * 101)
        ketten.add(tuple(p["kette"]))
        dichte = [sum(len(toene(p["muster"][nr], sp)) for sp in range(8)) for nr in range(13)]
        stufen.append(len(set(dichte)))
        for nr in (2, 6, 7):
            mu_ = p["muster"][nr]
            t = {k: v for k, v in enumerate(mu_["spuren"][5][:mu_["tlen"][5] or mu_["len"]]) if v}      # (ab 1.29: die ganze Phrase)
            if len(t) >= 3:
                k = kennzahlen(t)
                umf.append(k["umfang"])
                versch.append(k["verschieden"])
        if stil == "Psycore":
            je_takt = [g._je_takt(toene(p["muster"][nr]), 32) for nr in range(13)]
            dicht_core.append(sum(x > 8 for x in je_takt))
    pruef(len(ketten) >= 3, f"{stil}: {len(ketten)} verschiedene Ketten-Folgen in {N} Würfen")
    pruef(statistics.mean(stufen) >= 4, f"{stil}: Variationen verschieden dicht (im Mittel {statistics.mean(stufen):.1f} Dichte-Stufen)")
    if versch:
        mind = 2.5 if stil in ("Dubstep", "Techno") else 3    # (Dubstep: die Wobble-Linie lebt vom Rhythmus · Techno: hypnotische Sequenz aus ein bis drei Tönen)
        pruef(statistics.mean(versch) >= mind, f"{stil}: Melodie hat mehrere Töne (im Mittel {statistics.mean(versch):.1f})")
        pruef(statistics.mean(umf) <= 20, f"{stil}: Tonumfang der Melodie sinnvoll (im Mittel {statistics.mean(umf):.1f} Halbtöne)")
    if dicht_core:
        pruef(max(dicht_core) <= 1, f"Psycore: höchstens eine Variation mit dichter Melodie (höchstens {max(dicht_core)})")

# 3. (0.98) Frage und Antwort, satteres Downtempo, Anschlag mit Leben – gemessen gegen denselben Wurf ohne diese Schritte
_echt = (g._antwort, g._satt, g._anschlag)


# Gemessen wird **in dem Augenblick, in dem der jeweilige Schritt gelaufen ist** – nicht am fertigen Wurf. Das ging gut,
# solange keine spätere Stufe die Bass- und Arpeggio-Spur anfasst. Inzwischen tun das mehrere; vor allem teilt
# `an_akkorden_teilen` lange Töne an den Akkordgrenzen und setzt dort einen neuen Ton. Weil diese Stufen das Muster lesen,
# schreiben sie in „mit“ zwangsläufig etwas anderes als in „ohne“ – der Vergleich schriebe das den Antworten zu.
# Seit die Aufbau-Muster vier Takte lang sind (1.93) fiel das auf: Die Fläche, von _satt verlängert, läuft über die
# Akkordgrenze bei Schritt 32 und wird dort geteilt – genau dort, wo die zweite Hälfte der Melodie beginnt. Das ist richtig
# so (die Fläche muss den Akkord mitnehmen) und keine Antwort.
# Darum zwei Haltepunkte: nach _satt (Bass, Melodie, Fläche) und nach _anschlag (Hi-Hats, die Ghost-Notes).
SPUREN_HIER = (2, 4, 5, 6)                               # Hi-Hats (Ghost-Notes), Bass, Melodie, Arpeggio/Fläche


def _schnapp(p):
    """Die vier Spuren, um die es hier geht, so wie sie gerade stehen"""
    return [{"len": mu["len"], "spuren": {t: list(mu["spuren"][t][:mu["len"]]) for t in SPUREN_HIER}}
            for mu in p["muster"][:13]]


def wurf(stil, saat, mit):
    """Ein Wurf mit (mit=True) oder ohne die drei Schritte, festgehalten an beiden Haltepunkten"""
    halt = {}
    def nach_satt(p, stil_, r):
        if mit:
            _echt[1](p, stil_, r)
        halt["satt"] = _schnapp(p)
    def nach_anschlag(p, stil_, r):
        if mit:
            _echt[2](p, stil_, r)
        halt["anschlag"] = _schnapp(p)
        # Dub läuft ohne _antwort und ohne _satt (dort ist der Riddim ausgeschrieben) – dann gibt es keinen ersten Haltepunkt.
        halt.setdefault("satt", halt["anschlag"])
    if not mit:
        g._antwort = lambda *a: None
    g._satt, g._anschlag = nach_satt, nach_anschlag
    try:
        g.erzeugen(stil, saat=saat)
    finally:
        g._antwort, g._satt, g._anschlag = _echt
    return halt


for stil in ("Downtempo", "Synthwave", "Tekk", "Hip-Hop", "Dub", "Psycore"):
    dazu, auf_mel, luecken_mit, geist, still_mehr = 0, 0, 0, 0, 0
    for s in range(1, N + 1):
        a, b = wurf(stil, s * 101, False), wurf(stil, s * 101, True)
        for nr in range(13):
            ma, mb = a["satt"][nr], b["satt"][nr]
            ha, hb = a["anschlag"][nr], b["anschlag"][nr]
            for t_ in (4, 6):
                for k in range(mb["len"]):
                    if mb["spuren"][t_][k] and not ma["spuren"][t_][k]:
                        dazu += 1
                        auf_mel += bool(mb["spuren"][5][k])
            geist += sum(1 for k in range(hb["len"]) if hb["spuren"][2][k] and not ha["spuren"][2][k] and hb["spuren"][2][k][0] < 50)
            still_mehr += sum(1 for k in range(mb["len"]) if mb["spuren"][5][k]) - sum(1 for k in range(ma["len"]) if ma["spuren"][5][k])
    pruef(auf_mel == 0, f"{stil}: Antworten fallen nie auf einen Melodie-Anschlag ({dazu} Antwort-Töne)")
    pruef(still_mehr == 0, f"{stil}: die Melodie selbst bleibt unverändert")
    if stil not in ("Psycore", "Dub"):                    # (Dub ab 1.35: der Bass ist ein ausgeschriebener Riddim – er antwortet nicht, er trägt)
        pruef(dazu >= N, f"{stil}: Bass/Arp antworten in den Pausen der Melodie (im Mittel {dazu / N:.1f} Töne je Wurf)")
    if stil in ("Downtempo", "Hip-Hop", "Tekk", "Dub"):
        pruef(geist >= 2 * N, f"{stil}: leise Ghost-Notes zwischen den Hi-Hats (im Mittel {geist / N:.1f} je Wurf)")
    if stil == "Psycore":
        pruef(geist == 0 and dazu <= 4 * N, f"Psycore: bleibt luftig – keine Ghost-Hats, kaum Antworten ({dazu} in {N} Würfen)")

# 1.81: Die Mitte einer Synth-Melodie liegt nicht unter Gis4, solange die Linie oben Luft hat – sonst steht ihr Grundton im
# Mulm-Band (200–400 Hz). Gemessen an Psy-Bounce Saat 27: Dort trug die Lead-Spur allein 9,2 dB dieses Bandes, und der
# Mess-Abgleich war rot (mulm −4,4 dB, erlaubt bis −5,5).
_tief, _hoch_fehl = 0, []
for _st in g.STIL_NAMEN:
    for _s in range(1, 13):
        _p = g.erzeugen(_st, saat=_s)
        _q = _p["spuren"][5]["p"]
        if float(_q.get("typ", 0)) < 0.5:
            continue
        # klingende Tonhöhe: Lage der Stimme + Grundton der Tonart + Notenwert (so rechnet auch melodie._lage_deckeln)
        _lage = melodie._okt_lage(_p["spuren"][5]) + int(_p.get("grundton", 0)) % 12
        _t = sorted(_lage + x[1] for _mu in _p["muster"][:13] for x in _mu["spuren"][5][:_mu["len"]] if x)
        if len(_t) < 3:
            continue
        _mitte, _p95 = statistics.median(_t), _t[int(0.95 * (len(_t) - 1))]
        if _mitte < melodie.LEAD_MITTE_TIEF and _p95 + 12 <= melodie.LEAD_HOCH + 2:
            _hoch_fehl.append((_st, _s, _mitte, _p95))     # hätte noch Luft nach oben, liegt aber tief
        _tief += 1 if _mitte < melodie.LEAD_MITTE_TIEF else 0
pruef(not _hoch_fehl, f"Synth-Melodien: keine liegt tief, obwohl oben noch eine Oktave Luft ist ({_hoch_fehl[:2]}; "
      f"{_tief} liegen tief, weil oben kein Platz ist – die treten dafür im Mulm-Band drei dB zurück, schliff._lead_im_mulm)")

def ohne_voll(stil, saat):
    """Ganzer Wurf ohne die drei Schritte (für die Mischpult-Werte und die Tonlängen – hier zählt der fertige Stand)"""
    g._antwort = g._satt = g._anschlag = lambda *a: None
    try:
        return g.erzeugen(stil, saat=saat)
    finally:
        g._antwort, g._satt, g._anschlag = _echt


schicht, flaeche_lang, bass_l = 0, [], ([], [])
for s in range(1, N + 1):
    a, b = ohne_voll("Downtempo", s * 101), g.erzeugen("Downtempo", saat=s * 101)
    schicht += b["spuren"][7]["name"] == "Schicht" and b["spuren"][7]["p"]["pan"] * b["spuren"][6]["p"]["pan"] < -0.1
    # Verglichen wird **Ton für Ton derselbe Ton**: Wo in beiden Würfen an derselben Stelle ein Bass-Ton steht, muss er mit
    # der Schicht länger klingen. Vorher wurden einfach alle Töne beider Würfe gemittelt – da mischen sich Töne hinein, die
    # es nur auf einer Seite gibt (Antworten, verschobene Durchgänge), und seit die Aufbau-Muster vier Takte lang sind (1.93)
    # wiegen diese Muster doppelt. Der Satz hier heißt „derselbe Bass klingt länger“, und genau das wird jetzt gemessen.
    for nr in range(13):
        ma, mb = a["muster"][nr], b["muster"][nr]
        for k in range(min(ma["len"], mb["len"])):
            x_, y_ = ma["spuren"][4][k], mb["spuren"][4][k]
            if x_ and y_:
                bass_l[0].append(x_[2])
                bass_l[1].append(y_[2])
pruef(schicht == N, f"Downtempo: zweite Flächen-Schicht auf der anderen Seite ({schicht} von {N})")
pruef(statistics.mean(bass_l[1]) >= statistics.mean(bass_l[0]) + 0.5,
      f"Downtempo: der Bass klingt länger und wärmer (im Mittel {statistics.mean(bass_l[0]):.1f} → {statistics.mean(bass_l[1]):.1f} Schritte)")

# 4. (1.29) Die Melodie-Engine: jede Note hat einen Grund – gemessen so, wie der Klang-Kern die Töne spielt (Akkordfolge, Folgen „in der Leiter“)
import melodie  # noqa: E402

print("Melodie-Engine: Harmonie, Groove, Motiv")
GRENZEN = dict(akkord_betont=0.90, begruendet=0.95, groove=0.95, motiv=0.5, hook=0.4, schluss=0.85)
zitate_gesehen, wuerfe = 0, 0
for stil in g.STIL_NAMEN:
    werte = {k: [] for k in list(GRENZEN) + ["reibung", "kollision", "register"]}
    # 20 statt 10 Würfe je Stil (ab 1.76): Mit zehn hing das Ergebnis an einzelnen Würfen. Hip-Hop etwa lag mit genau diesen
    # zehn Saaten bei 94,9–95,0 % begründeter Töne – also auf der Grenze, und jede Änderung an der Melodie kippte den Test in
    # die eine oder andere Richtung, ohne dass sich an der Musik etwas zum Schlechten geändert hätte. Über 30 Würfe gemessen
    # liegt Hip-Hop bei 96,1 % (Median 100 %, fünf Würfe unter 90 %: Loop-Motive mit Septime und None – der Klang des Genres).
    # Mit 20 Würfen ist der Mittelwert stabil, die Grenzen bleiben, wo sie waren.
    for s in range(1, 21):
        art = random.Random(f"art/{stil}/{s}").choices([a for a, _ in g.ART_GEWICHT], [w for _, w in g.ART_GEWICHT])[0]
        p = g.erzeugen(stil, saat=4000 + 13 * s, art=art)
        wuerfe += 1
        if (p.get("melodie") or {}).get("zitat"):
            zitate_gesehen += 1
            continue                                         # (ein Zitat behält die Töne der Vorlage – gemessen wird es unten)
        m = melodie.messen(p)
        for k in werte:
            if m.get(k) is not None:
                werte[k].append(m[k])
    mi = {k: (statistics.mean(v) if v else None) for k, v in werte.items()}
    zeile = " · ".join(f"{k} {mi[k]:.0%}" for k in werte if mi[k] is not None)
    print(f"   {stil}: {zeile}")
    for k, grenze in GRENZEN.items():
        if mi[k] is not None:
            pruef(mi[k] >= grenze, f"{stil}: {k} ≥ {grenze:.0%} ({mi[k]:.0%})")
    # keine kleine Sekunde (große Septime) gegen den klingenden Bass auf einem Schlag – Dark Psy darf reiben, aber selten und gezählt
    pruef(mi["reibung"] is None or mi["reibung"] <= (0.05 if stil == "Dark Psy" else 0.01), f"{stil}: Halbton gegen den Bass auf einem Schlag ({(mi['reibung'] or 0):.1%})")
    pruef(mi["kollision"] is None or mi["kollision"] <= 0.02, f"{stil}: keine Zufallstreffer zwischen den Bass-Tönen ({(mi['kollision'] or 0):.1%})")
    pruef(mi["register"] is None or mi["register"] <= 0.05, f"{stil}: die Melodie liegt über dem Bass ({(mi['register'] or 0):.1%} näher als eine Oktave)")
pruef(0 < zitate_gesehen <= 0.12 * wuerfe, f"Zitat-Würfe sind selten: {zitate_gesehen} von {wuerfe}")

# Bibliothek und Lead-Arten
for stil in g.STIL_NAMEN:
    pruef(len(melodie.motive_fuer(stil)) >= 8, f"{stil}: {len(melodie.motive_fuer(stil))} Motive in der Bibliothek")
    pruef(len(melodie.STIL_LEADS.get(stil, [])) >= 2, f"{stil}: {len(melodie.STIL_LEADS.get(stil, []))} Lead-Arten")
pruef(all(a in melodie.LEADARTEN for v in melodie.STIL_LEADS.values() for a, _ in v), "jede Lead-Art ist beschrieben")
genres_md = open(os.path.join(os.path.dirname(HIER), "GENRES.md"), encoding="utf-8").read()
pruef(all(n in genres_md and q in genres_md for n, q, _, _ in melodie.ZITATE), "jedes Zitat steht mit seiner Herkunft in GENRES.md")
pruef(all(a in genres_md for a in melodie.LEADARTEN), "jede Lead-Art steht in GENRES.md")

# jede Note hat einen Grund: zufällige Noten → richten → betonte Töne sind Akkordtöne, die anderen lösen sich in einem Schritt auf
rr = random.Random(7)
schlecht = 0
for i in range(400):
    sk = rr.choice(["Moll", "Phrygisch", "Dorisch", "Harmonisch", "Hijaz", "Dur"])
    noten = [melodie._n(pos, rr.choice([1, 2, 3]), rr.randint(-3, 10), rr.choice([0, 0, 0, 1, -1])) for pos in sorted(rr.sample(range(32), 10))]
    aus = melodie.richten(noten, sk)
    for j, n in enumerate(aus):
        if n["p"] % 4 == 0:
            schlecht += not melodie.ist_akkordton(n["s"], n["c"])
        elif not melodie.ist_akkordton(n["s"], n["c"]):
            nach = aus[j + 1] if j + 1 < len(aus) else None
            vor = aus[j - 1] if j else None
            gut = nach is not None and (abs(nach["s"] - n["s"]) <= 2 or abs(melodie.halbton(nach["s"], nach["c"], sk) - melodie.halbton(n["s"], n["c"], sk)) == 1)
            gut = gut or (vor is not None and nach is not None and abs(vor["s"] - n["s"]) <= 2)
            schlecht += not gut
pruef(schlecht == 0, f"richten: jede Note hat einen Grund ({schlecht} ohne)")

# Zitate bleiben erkennbar: im vollen Teil stehen die Töne der Vorlage (in der Leiter des Tracks)
for name, _, fam, _ in melodie.ZITATE:
    stil = next(s_ for s_, f_ in melodie.STIL_FAMILIEN.items() if set(f_) & set(fam))
    melodie.ZITAT_ZWANG = name
    try:
        p = g.erzeugen(stil, saat=77)
    finally:
        melodie.ZITAT_ZWANG = None
    mu = p["muster"][2]
    voll = {k: s_ for k, s_ in enumerate(mu["spuren"][5][:mu["tlen"][5] or mu["len"]]) if s_}
    vorlage = melodie.ZITAT_MOTIVE[name]
    soll = {n[0] for n in vorlage.noten if n[0] < 64}
    da = len(soll & set(voll)) / max(1, len(soll)) if voll else 1.0
    pruef(p["melodie"]["zitat"] == name and p["akkorde"]["n"] == 1 and (not voll or da >= 0.6),
          f"Zitat „{name}“ ({stil}): Orgelpunkt, {da:.0%} der Einsätze der Vorlage im vollen Teil")

# Die Melodie läuft über vier Takte, der Kern folgt den Akkorden „in der Leiter“
p = g.erzeugen("Psytrance", saat=5)
pruef(p["muster"][2]["tlen"][5] == 64 and p["spuren"][5]["p"]["folgt"] == melodie.FOLGT_DIATONISCH, "Psytrance: Melodie über vier Takte, folgt in der Leiter")
pruef(melodie.diatonisch(3, -4, melodie.maske_von("Moll")) == 0 and melodie.diatonisch(7, 1, melodie.maske_von("Phrygisch")) == 8,
      "in der Leiter: die Terz über dem sechsten Akkord ist dessen Terz, die Quinte über dem zweiten dessen Quinte")

if fehler:
    print(f"Melodien: {len(fehler)} Fehler")
    sys.exit(1)
print("Melodien: alles in Ordnung")
