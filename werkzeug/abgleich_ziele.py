#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Zielkorridore je Genre für den Mess-Abgleich (werkzeug/abgleich.py) – was ein fertig produzierter Track des Stils misst.

Die Korridore kommen aus der Ästhetik des Stils (GENRES.md, je Stil „Mischung · Raum · Breite · Timing“), nicht aus dem, was der
Würfel zufällig liefert: Psytrance straffer Sub und Präsenz · Dub tiefer warmer Bass, gedämpfte Höhen, viel Raum · Ambient breit
und dynamisch · Tekk und Hardtekk laut und dicht · Downtempo warm mit der Melodie vorn. Ein Track außerhalb eines Korridors ist
ein „Ausreißer“ – dann wird die Würfel-Regel gesucht, die ihn erzeugt hat (schliff.py), nicht der Summen-EQ verbogen.

Bänder sind Anteile an der Summe in dB (sub 20–60 Hz · bass 60–200 · mulm 200–400 · mitten 400–2000 · praesenz 2–5 k ·
hoehen 5–10 k · luft 10–20 k · schaerfe 6–10 k · tief = alles unter 200 Hz zusammen – ob der Grundton von Kick und Bass
gerade unter oder über 60 Hz liegt, hängt an der Tonart, nicht an der Mischung; darum zählt für die meisten Stile „tief“, nur
die Psy-Familie hat zusätzlich ein eigenes Maß für den Sub); a_… der Anteil einer Spur an der Mischung; korr die Stereo-Korrelation.
"""
import numpy as np

# für alle Stile: Lautheit „Auftritt“ −12 LUFS (±1), nie über −1 dBTP, kein Gleichanteil, nichts an der Vollaussteuerung,
# Bass mono (Seite unter 120 Hz mindestens 25 dB unter der Mitte), mono-fest (Korrelation im Mittel ≥ 0,35, auch die
# schwächsten Stellen nicht im Minus), die Kick nie mehr als drei Viertel der Mischung, kein Zischeln
ALLE = {"lufs": (-13.0, -11.0), "tp": (None, -1.0), "dc": (None, 0.003), "clip": (None, 0), "breite_tief": (None, -25.0),
        "korr": (0.35, None), "korr_min": (-0.05, None), "a_kick": (-12.0, -1.3), "schaerfe": (None, -16.0), "crest": (8.5, 14.0),
        "sub": (-20.0, -1.0), "bass": (-10.5, -1.0), "mulm": (-18.0, -5.5), "mitten": (-16.0, -3.0)}

# je Stil: (von, bis) – None = offen. Kommentar: warum.
# Präsenz (2–5 kHz, ab 1.55): die Korridore waren nur knapp breiter als die natürliche Streuung des Würfels selbst. In
# „Klassisch“ streuen die Würfe eines Stils von 10. bis 90. Perzentil um 7,6 dB, der Korridor ist 9,0 dB breit – die äußersten
# Würfe liegen damit praktisch immer auf der Grenze (gemessen: 55 von 432 Tracks knapp daneben, im Mittel 0,2–1,0 dB, nach
# beiden Seiten gleich oft). 1,5 dB mehr Breite lassen die Streuung des Würfels zu, ohne einen echten Fehler durchzulassen:
# eine wirklich zu dünne oder zu scharfe Mischung liegt 3–5 dB daneben.
# Lautheits-Spanne „dyn“ (ab 1.55): seit 1.49 regelt die Lautheits-Regelung des Masterings leise Teile nicht mehr hoch – ein
# Intro aus einem einzelnen Klang bleibt leise, statt auf Drop-Lautheit gezogen zu werden. Derselbe Track misst dadurch rund
# 1 LU mehr Spanne (gemessen an 15 Tracks: im Mittel +1,0 LU, bis +4,7 bei einem Dub mit langem Intro), und dafür trifft er die
# Ziel-Lautheit genauer (−12,1 … −12,5 statt −10,9 … −12,1 LUFS). Das ist gewollt: darum sind die Obergrenzen 1,5 LU weiter.
STIL = {
    # laut und dicht: wenig Dynamik, die Kick trägt, Bass und Lead dicht dahinter, klare Hats
    "Tekk":           dict(tief=(-3.0, -0.6), praesenz=(-22.75, -13.75), hoehen=(-26.5, -18.0), luft=(-30.5, -21.0), dyn=(1.5, 8.0), a_lead=(-13.0, None)),
    "Hardtekk":       dict(tief=(-3.0, -0.6), praesenz=(-22.25, -13.75), hoehen=(-26.0, -17.5), luft=(-29.0, -20.0), dyn=(1.5, 8.0), a_lead=(-13.5, None)),
    # dunkel und hypnotisch: voller Bass, zurückgenommene Höhen
    "Techno":         dict(tief=(-3.0, -0.5), praesenz=(-25.75, -14.25), hoehen=(-28.5, -19.5), luft=(-32.0, -22.5), dyn=(1.5, 8.0), a_lead=(-17.0, None)),
    # die 303 vorn in den Mitten
    "Acid":           dict(tief=(-3.0, -0.5), praesenz=(-23.75, -11.75), hoehen=(-27.0, -16.5), luft=(-31.0, -20.0), dyn=(1.5, 7.5), a_lead=(-12.5, None)),
    "Psy-Bounce":     dict(tief=(-3.5, -0.7), praesenz=(-21.75, -13.25), hoehen=(-26.0, -18.0), luft=(-30.5, -21.5), dyn=(2.0, 9.0), a_lead=(-12.5, None)),
    # breit und dynamisch: Flächen und Raum tragen, weiche Kick, kaum Höhen-Schärfe
    "Ambient-Techno": dict(tief=(-4.5, -1.0), praesenz=(-27.75, -16.25), hoehen=(-34.0, -22.0), luft=(-36.0, -25.0), dyn=(1.5, 8.5), korr=(0.35, 0.92), a_lead=(-21.0, None)),
    # straffer Sub (nicht mehr als ein Drittel der Energie), Präsenz für Lead und Hats, Bewegung zwischen den Teilen
    "Psytrance":      dict(tief=(-4.5, -0.9), sub=(-12.0, -4.0), mulm=(-15.0, -8.0), praesenz=(-22.25, -12.25), hoehen=(-25.5, -18.5), luft=(-29.0, -22.0), dyn=(3.5, 10.5), a_lead=(-13.0, None)),
    "Dark Psy":       dict(tief=(-4.5, -0.9), sub=(-12.5, -3.5), praesenz=(-23.25, -14.25), hoehen=(-27.5, -18.5), luft=(-30.5, -22.0), dyn=(2.5, 10.5), a_lead=(-14.0, None)),
    "Hi-Tech":        dict(tief=(-4.5, -1.2), sub=(-13.5, -4.5), praesenz=(-19.25, -10.25), hoehen=(-23.5, -16.0), luft=(-26.5, -19.5), dyn=(2.5, 10.5), a_lead=(-12.5, None)),
    "Psycore":        dict(tief=(-4.0, -0.45), sub=(-14.0, -2.5), praesenz=(-23.75, -13.25), hoehen=(-27.0, -18.5), luft=(-31.0, -21.5), dyn=(2.5, 9.5), a_lead=(-16.0, None)),
    # warm: tiefer Bass, die Melodie deutlich da, weiche Höhen
    "Downtempo":      dict(tief=(-3.5, -0.45), praesenz=(-25.25, -14.75), hoehen=(-31.0, -20.0), luft=(-37.0, -24.5), dyn=(1.0, 7.5), a_lead=(-20.0, None), a_kick=(-13.0, -2.0)),
    # tiefer, warmer Bass, gedämpfte Höhen, viel Raum
    "Dub":            dict(tief=(-4.5, -0.45), praesenz=(-27.75, -13.25), hoehen=(-36.0, -17.0), luft=(-41.0, -24.0), dyn=(0.8, 8.0), a_lead=(-21.0, None), a_kick=(-16.0, -1.3)),
    # tief und dunkel, die Akkorde im großen Raum
    "Dub-Techno":     dict(tief=(-3.0, -0.4), praesenz=(-29.25, -15.25), hoehen=(-33.5, -20.0), luft=(-36.0, -24.0), dyn=(1.0, 7.0), a_lead=(-23.0, None), a_rest=(-21.0, None)),
    # hell und breit, große Gate-Snare, singender Lead
    "Synthwave":      dict(tief=(-4.5, -1.2), mulm=(-11.0, -5.0), praesenz=(-21.75, -13.25), hoehen=(-25.5, -17.0), luft=(-27.5, -20.0), dyn=(1.5, 7.5), a_lead=(-19.0, None)),
    "Darkwave":       dict(tief=(-4.5, -1.2), mulm=(-10.5, -4.5), praesenz=(-25.75, -12.75), hoehen=(-29.5, -19.0), luft=(-31.0, -22.5), dyn=(1.5, 7.5), a_lead=(-16.0, None)),
    # Snare knallt, runder Bass, drei sehr verschiedene Spielarten (Boom Bap, Lo-Fi, Trap) – darum weit
    "Hip-Hop":        dict(tief=(-5.0, -0.4), praesenz=(-28.75, -10.25), hoehen=(-33.0, -14.0), luft=(-39.5, -22.0), dyn=(1.5, 10.0), a_lead=(-21.0, None), a_kick=(-15.0, -1.3)),
    # Wobble-Bass vorn, riesige Snare, halbes Tempo: viel Bewegung
    "Dubstep":        dict(tief=(-3.5, -0.6), praesenz=(-22.25, -14.75), hoehen=(-31.0, -20.5), luft=(-38.0, -24.5), dyn=(2.0, 10.5), a_lead=(-24.0, None), a_kick=(-13.5, -2.0)),
    "Glitch-Hop":     dict(tief=(-3.5, -0.7), praesenz=(-21.75, -8.75), hoehen=(-24.0, -13.5), luft=(-32.5, -19.5), dyn=(2.0, 10.0), a_lead=(-18.0, None), a_kick=(-11.0, -2.0)),
}
# ---------------------------------------------------------------------------------------------------------
# Zusätzlich je Würfel-Art (ab 1.55)
#
# Die Korridore oben sind an „Klassisch“ gemessen – dort spielt in den meisten Stilen ein SYNTH die Melodie. In den Würfel-Arten
# Instrumente, Orchester, Verträumt, Dunkel und Minimal spielt dort eine AUFNAHME, und die trägt bei gleicher gehörter Präsenz
# einen kleineren Anteil der Energie: ein Synth-Lead ist ein schmales, dauerndes Sirren, ein Instrument ein breiter Klang, der
# abklingt und dessen Energie sich über das Spektrum verteilt. Gemessen über 432 Tracks (18 Stile × 4 Saaten × 6 Arten + Klassisch)
# liegt der Anteil der Melodie in diesen Arten 1,4–2,8 dB tiefer als in Klassisch. Genau diese Arten bewertet der Besitzer am
# besten (Instrumente 33 gut / 4 schlecht, Verträumt und Dunkel durchweg positiv) – hier ist also die Messlatte falsch, nicht die
# Musik.
#
# Die Zahlen unten sind VERSCHIEBUNGEN (von, bis) auf den Korridor des Stils – die Breite bleibt, nur die Mitte wandert. Und sie
# sind nicht gewählt, damit Ausreißer verschwinden, sondern GEMESSEN: es ist der Median der Abweichung derselben Saat desselben
# Stils zwischen der Art und „Klassisch“ (432 Tracks, auf halbe dB gerundet, nur ab 0,4 dB). So wird in jeder Art derselbe
# Anteil an Würfen beanstandet wie in Klassisch – keine Art wird härter oder milder gemessen als die andere.
ART = {
    # Instrumente: ein gezupftes oder angeschlagenes Instrument statt des Synth-Leads – weniger Anteil, weniger untere Mitten,
    # dafür mehr Obertöne (Saiten, Tasten, Glocken)
    "Instrumente": {"a_lead": (-5.5, 0.0), "tief": (0.0, 0.3), "mulm": (-0.5, -0.5), "mitten": (-0.5, -0.5), "hoehen": (0.5, 0.5), "luft": (0.5, 0.5)},
    # Orchester: Streicher und Bläser tragen breit und lang; ihre Energie liegt tiefer im Spektrum verteilt
    "Orchester":   {"a_lead": (-6.5, 0.0), "tief": (0.0, 0.3), "mulm": (-1.0, -1.0), "mitten": (-1.0, -1.0)},
    # Verträumt: Celesta, Spieluhr, Glockenspiel und Harfe – glitzernder, also mehr Präsenz und Höhen
    "Verträumt":   {"a_lead": (-5.5, 0.0), "tief": (0.0, 0.3), "praesenz": (0.5, 0.5), "hoehen": (0.5, 0.5)},
    # Dunkel: dunkle Instrumente und Flächen, Filter zu – messbar weniger Höhen und deutlich weniger Luft
    "Dunkel":      {"a_lead": (-3.5, 0.0), "tief": (0.0, 0.3), "praesenz": (-0.5, -0.5), "hoehen": (-1.0, -1.0), "luft": (-2.0, -2.0)},
    # Minimal: weniger Spuren, mehr Pause. Kick und Bass tragen einen größeren Anteil, Mitten und Präsenz sind von Haus aus
    # dünner, und zwischen den Teilen liegt mehr Spanne. Hier ist die Leere die Art – darum der Korridor, nicht die Musik.
    # (die Mitten wandern dort nur mit der Untergrenze: im Mittel fehlen 2,8 dB, die dichtesten Würfe erreichen aber fast
    #  dieselbe Höhe wie in Klassisch)
    "Minimal":     {"a_lead": (-7.0, 0.0), "mitten": (-3.0, -1.0), "praesenz": (-1.5, -1.5), "mulm": (-1.5, -1.5),
                    "tief": (0.5, 0.5), "sub": (1.0, 1.0), "bass": (0.5, 0.5), "dyn": (0.0, 0.5)},
    # Wild: dichter und härter, etwas weniger Luft – sonst wie Klassisch
    "Wild":        {"luft": (-0.5, -0.5), "tief": (0.0, 0.3)},
}

# was im Test der CI geprüft wird (wenige Saaten je Stil): das, was ein einzelner kaputter Wurf sofort zeigt
PFLICHT = ("lufs", "tp", "dc", "clip", "breite_tief", "korr", "korr_min", "crest", "a_kick", "tief", "sub", "praesenz", "hoehen",
           "schaerfe", "mulm", "mitten", "a_lead", "lead_kick")


# Pegel-Abstand der Melodie zur Kick (ab 1.55): „a_lead“ misst den ENERGIE-Anteil der Melodie an der Mischung – und der hängt
# nicht nur an ihrem Pegel, sondern auch daran, wie dicht und wie lang sie spielt. Eine Kalimba oder ein Balafon mit wenigen
# kurzen Tönen trägt wenig Energie, auch wenn ihr Pegel genau dort steht, wo ihn der Feinschliff haben will (gemessen:
# Darkwave/Instrumente Saat 23, ton Balafon – a_lead 9,7 dB unter dem Korridor, der Pegel aber auf 1 dB am Ziel). In den
# Würfel-Arten mit Aufnahmen ist der Energie-Anteil darum kein brauchbares Maß mehr; an seine Stelle tritt hier das, was man
# wirklich hört: der Abstand des Melodie-PEGELS zur Kick (p_lead − p_kick, beides „wenn die Spur spielt“). Er hängt nicht an der
# Dichte. Die Grenzen kommen aus der Messung: in „Klassisch“ liegt er zwischen −8,6 und −1,4 dB (10. bis 90. Perzentil), in den
# Aufnahme-Arten bis −10,8 dB. Beanstandet wird darum erst, was deutlich darunter liegt – eine Melodie, die wirklich im Keller
# steht, und nicht eine, die nur selten spielt.
LEAD_KICK = {}
# Nach oben ist er offen: eine Melodie, die lauter steht als die Kick, ist kein Fehler (die 303 im Acid steht so) – beanstandet
# wird nur, was im Keller verschwindet.
# Die Grenze liegt unter dem leisesten Ziel, das ein Stil überhaupt vorsieht: Dub-Techno zielt mit −10,5 dB am tiefsten, dazu
# 2,5 dB Abschlag für Aufnahmen – also −13,0. Ein dB Luft darunter, damit nicht die Absicht selbst beanstandet wird.
LEAD_KICK_SONST = (-14.0, None)


def korridor(stil, art=None):
    """Der Korridor eines Stils – mit den Verschiebungen seiner Würfel-Art (ab 1.55, siehe ART)"""
    k = dict(ALLE)
    k.update(STIL.get(stil) or {})
    k["lead_kick"] = LEAD_KICK.get(stil, LEAD_KICK_SONST)
    for name, (dlo, dhi) in (ART.get(art) or {}).items():
        lo, hi = k.get(name, (None, None))
        k[name] = (None if lo is None else round(lo + dlo, 2), None if hi is None else round(hi + dhi, 2))
    return k


def pruefen(werte, stil=None, nur=None, luft=0.0):
    """→ Liste der Verstöße [(Messgröße, Wert, von, bis)] eines Tracks. luft: so viel Spielraum je Seite (dB) zusätzlich."""
    stil = stil or werte.get("stil")
    raus = []
    for name, (lo, hi) in korridor(stil, werte.get("art")).items():
        if nur is not None and name not in nur:
            continue
        v = werte.get(name)
        if v is None and name == "tief" and werte.get("sub") is not None and werte.get("bass") is not None:
            v = float(10 * np.log10(10 ** (werte["sub"] / 10) + 10 ** (werte["bass"] / 10)))
        if name == "lead_kick":                        # abgeleitet: der Pegel-Abstand der Melodie zur Kick
            v = (werte["p_lead"] - werte["p_kick"]) if (werte.get("p_lead") is not None and werte.get("p_kick") is not None) else None
        if v is None:
            continue
        sp = luft * (0.02 if name in ("korr", "korr_min") else 0.0 if name in ("clip", "dc") else 1.0)
        if (lo is not None and v < lo - sp) or (hi is not None and v > hi + sp):
            raus.append((name, v, lo, hi))
    return raus


def ausreisser(alle, luft=0.0):
    """→ {stil: [(saat, [Verstöße])]}"""
    raus = {}
    for z in alle:
        v = pruefen(z, luft=luft)
        raus.setdefault(z["stil"], [])
        if v:
            raus[z["stil"]].append((z.get("saat"), v))
    return raus


def mittel(zeilen, key):
    v = [z[key] for z in zeilen if z.get(key) is not None]
    return float(np.mean(v)) if v else float("nan")


SPALTEN = ("lufs", "crest", "dyn", "tief", "sub", "bass", "mulm", "mitten", "praesenz", "hoehen", "luft", "korr", "a_kick", "a_bass", "a_lead")


def bericht(alle, datei=None):
    """Tabelle je Stil (Mittel über die Saaten) und die Ausreißer mit ihren Verstößen"""
    stile = []
    for z in alle:
        if z["stil"] not in stile:
            stile.append(z["stil"])
    aus = ausreisser(alle)
    zeilen = ["Stil".ljust(15) + " ".join(k[:8].rjust(8) for k in SPALTEN) + "  Ausreißer"]
    for stil in stile:
        zs = [z for z in alle if z["stil"] == stil]
        for z_ in zs:
            if z_.get("tief") is None and z_.get("sub") is not None:
                z_["tief"] = float(10 * np.log10(10 ** (z_["sub"] / 10) + 10 ** (z_["bass"] / 10)))
        zeilen.append(stil.ljust(15) + " ".join(f"{mittel(zs, k):8.2f}" for k in SPALTEN) + f"  {len(aus[stil])}/{len(zs)}")
    for stil in stile:
        for saat, v in aus[stil]:
            zeilen.append(f"  {stil} {saat}: " + " · ".join(f"{n} {w:.1f} (soll {'' if lo is None else lo} … {'' if hi is None else hi})" for n, w, lo, hi in v))
    text = "\n".join(zeilen)
    if datei:
        with open(datei, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    else:
        print(text)
    return text
