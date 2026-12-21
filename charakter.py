# -*- coding: utf-8 -*-
"""Track-Charakter (ab 1.59): Jeder Wurf bekommt eine Persönlichkeit – damit zwei Würfe desselben Stils verschieden klingen,
ohne den Stil zu verlassen.

Gemessen (werkzeug/vielfalt.py, Stand 1.57) klangen zwei Dark-Psy-Würfe deshalb so ähnlich, weil sie zwar verschiedene Motive
und Hook-Rhythmen hatten, aber **jede** Melodie auf der Eins und auf dem Grundton begann, im selben Register lag, dieselbe
Lead-Art hatte – und darunter dieselbe Kick, dieselbe Hat und derselbe Bass-Klang liefen. Ein Stil ist eine Handschrift, kein
einziger Track.

Der Charakter ist ein Punkt in fünf Achsen, jede −1 … +1:

  dichte      sparsam ↔ dicht          wie viele Töne, wie viele Spuren, wie voll die ruhigen Teile sind
  erzaehlung  hypnotisch ↔ erzählend   kreist es, oder entwickelt es sich? (Liedform, Bogenlänge, zweite Stimme)
  licht       dunkel ↔ schimmernd      Filterlage, helle oder finstere Klangfamilien, Register der Melodie
  wildheit    ruhig ↔ wild             Tempo in der Spanne des Stils, Fill-Häufigkeit, drängende oder ruhige Liedformen
  politur     roh ↔ poliert            Sättigung, Effekt-Anteil, wie gerade die Drums sitzen

Jeder Charakter hat einen Namen (er steht in der Wurfkarte) und je Stil ein Gewicht – ein Stil kennt nur die Charaktere, die
zu ihm passen. Die Achsen sind **Vorschläge an den Würfel**, keine Pflicht: Pflicht und Verbote des Stils (genres.py,
„Handschrift“) gelten unverändert und setzen sich am Ende durch."""

ACHSEN = ("dichte", "erzaehlung", "licht", "wildheit", "politur")


def _c(text, dichte=0.0, erzaehlung=0.0, licht=0.0, wildheit=0.0, politur=0.0):
    return {"text": text, "dichte": dichte, "erzaehlung": erzaehlung, "licht": licht, "wildheit": wildheit, "politur": politur}


# Die Charaktere. Die Namen sind das, was in der Wurfkarte steht – sie sollen etwas sagen, bevor der Track spielt.
CHARAKTERE = {
    "Sog":           _c("kreist um wenige Töne und zieht nach unten", dichte=-0.5, erzaehlung=-0.8, licht=-0.5, wildheit=-0.3, politur=-0.3),
    "Katakombe":     _c("sparsam, finster, viel Platz zwischen den Schlägen", dichte=-0.8, erzaehlung=-0.4, licht=-0.9, wildheit=-0.4, politur=-0.2),
    "Maschinenraum": _c("dicht und hypnotisch, alles greift ineinander", dichte=0.7, erzaehlung=-0.7, licht=-0.4, wildheit=0.1, politur=-0.4),
    "Gewitter":      _c("dicht, dunkel und außer sich", dichte=0.8, erzaehlung=0.1, licht=-0.5, wildheit=0.9, politur=-0.6),
    "Fieber":        _c("schnell, hell und ohne Ruhe", dichte=0.9, erzaehlung=0.4, licht=0.6, wildheit=0.9, politur=-0.2),
    "Erzähler":      _c("entwickelt eine Linie von vorn bis hinten", dichte=0.1, erzaehlung=0.9, licht=0.1, wildheit=-0.2, politur=0.5),
    "Schimmer":      _c("hell, weich, fast schwebend", dichte=-0.3, erzaehlung=0.2, licht=0.9, wildheit=-0.6, politur=0.7),
    "Weite":         _c("wenige Töne, viel Raum, langer Atem", dichte=-0.9, erzaehlung=0.5, licht=0.5, wildheit=-0.8, politur=0.6),
    "Karussell":     _c("dreht sich, hüpft und wechselt ständig die Farbe", dichte=0.6, erzaehlung=0.7, licht=0.5, wildheit=0.5, politur=0.3),
    "Predigt":       _c("dunkel und erzählend, eine Stimme führt", dichte=-0.2, erzaehlung=0.8, licht=-0.6, wildheit=-0.3, politur=0.3),
    "Werkbank":      _c("roh zusammengeschraubt, wiederholt sich gern", dichte=0.4, erzaehlung=-0.6, licht=-0.1, wildheit=0.2, politur=-0.9),
    "Glut":          _c("dunkel und warm, glimmt vor sich hin", dichte=0.0, erzaehlung=0.3, licht=-0.7, wildheit=-0.5, politur=0.2),
    "Flirren":       _c("hell, dicht und nervös", dichte=0.7, erzaehlung=-0.3, licht=0.8, wildheit=0.6, politur=0.1),
    "Scherbe":       _c("scharfkantig, löchrig, unberechenbar", dichte=-0.6, erzaehlung=0.1, licht=-0.3, wildheit=0.8, politur=-0.8),
}
NAMEN = list(CHARAKTERE)

# Die Groove-Handschrift (ab 1.64). Sie steht hier ausdrücklich und wird nicht aus den fünf Achsen gerechnet: „hüpft“ ist
# etwas anderes als „dicht und hell“, und ein roher Track muss nicht schleppen. Angewandt wird sie auf Snare, Hats und
# Percussion (generator._charakter_groove) – die Kick und alle tonalen Stimmen bleiben genau auf dem Raster.
#   zug    −1 schleppend (hinter dem Schlag) … +1 drängend (davor)
#   wippe   0 gerade … 1 die Gegenschläge rücken nach hinten (Bounce, ohne am Swing des Stils zu drehen)
#   streu   0 wie gestanzt … 1 jeder Schlag liegt ein wenig anders
GROOVE = {
    "Sog":           (-0.30, 0.10, 0.30),
    "Katakombe":     (-0.50, 0.00, 0.25),
    "Maschinenraum": ( 0.00, 0.00, 0.10),
    "Gewitter":      ( 0.50, 0.15, 0.70),
    "Fieber":        ( 0.70, 0.10, 0.40),
    "Erzähler":      ( 0.00, 0.25, 0.20),
    "Schimmer":      (-0.20, 0.30, 0.20),
    "Weite":         (-0.50, 0.20, 0.20),
    "Karussell":     ( 0.10, 0.80, 0.45),
    "Predigt":       (-0.35, 0.15, 0.20),
    "Werkbank":      (-0.15, 0.10, 0.90),
    "Glut":          (-0.55, 0.35, 0.30),
    "Flirren":       ( 0.45, 0.20, 0.50),
    "Scherbe":       ( 0.20, 0.45, 0.85),
}
GROOVE_TEXT = (("schleppend", -0.35), ("hinter dem Schlag", -0.15), ("gerade", 0.15), ("drängend", 0.55), ("weit vorn", 9.0))


def groove(name):
    """Die Groove-Handschrift eines Charakters (unbekannter Name: gerade, wie bis 1.63)."""
    z, wi_, st = GROOVE.get(name, (0.0, 0.0, 0.0))
    return {"zug": float(z), "wippe": float(wi_), "streu": float(st)}


def groove_text(name):
    """Kurz gesagt, wie dieser Charakter liegt – für die Wurfkarte."""
    g = groove(name)
    wo = next(t for t, grenze in GROOVE_TEXT if g["zug"] <= grenze)
    dazu = [wo]
    if g["wippe"] >= 0.3:
        dazu.append("wippend")
    if g["streu"] >= 0.6:
        dazu.append("ungleich")
    return ", ".join(dazu)

# Je Stil: welche Charaktere er kennt, mit Gewicht. Keiner über 25 % – sonst wäre der Charakter nur ein neuer Name für dasselbe.
STIL = {
    "Tekk": [("Karussell", 20), ("Gewitter", 18), ("Werkbank", 16), ("Maschinenraum", 14), ("Fieber", 12), ("Erzähler", 10), ("Glut", 10)],
    "Hardtekk": [("Gewitter", 22), ("Werkbank", 20), ("Maschinenraum", 18), ("Fieber", 16), ("Karussell", 12), ("Scherbe", 12)],
    "Techno": [("Maschinenraum", 22), ("Sog", 20), ("Katakombe", 16), ("Werkbank", 14), ("Glut", 14), ("Weite", 8), ("Predigt", 6)],
    "Acid": [("Sog", 20), ("Maschinenraum", 18), ("Werkbank", 16), ("Flirren", 14), ("Gewitter", 12), ("Karussell", 10), ("Katakombe", 10)],
    "Psy-Bounce": [("Karussell", 22), ("Flirren", 18), ("Maschinenraum", 16), ("Fieber", 14), ("Werkbank", 12), ("Erzähler", 10), ("Glut", 8)],
    "Psytrance": [("Maschinenraum", 18), ("Sog", 16), ("Erzähler", 14), ("Flirren", 14), ("Glut", 12), ("Karussell", 10), ("Gewitter", 10), ("Weite", 6)],
    "Dark Psy": [("Katakombe", 18), ("Sog", 16), ("Maschinenraum", 14), ("Gewitter", 14), ("Scherbe", 12), ("Predigt", 10), ("Werkbank", 10), ("Glut", 6)],
    "Psycore": [("Gewitter", 18), ("Predigt", 16), ("Katakombe", 14), ("Fieber", 14), ("Glut", 12), ("Maschinenraum", 10), ("Scherbe", 10), ("Erzähler", 6)],
    "Hi-Tech": [("Flirren", 20), ("Fieber", 20), ("Karussell", 16), ("Scherbe", 12), ("Maschinenraum", 12), ("Gewitter", 10), ("Werkbank", 10)],
    "Ambient-Techno": [("Weite", 22), ("Schimmer", 20), ("Sog", 16), ("Glut", 14), ("Erzähler", 12), ("Katakombe", 8), ("Predigt", 8)],
    "Downtempo": [("Glut", 20), ("Erzähler", 18), ("Weite", 16), ("Schimmer", 16), ("Predigt", 12), ("Sog", 10), ("Karussell", 8)],
    "Dub": [("Glut", 22), ("Weite", 18), ("Sog", 16), ("Erzähler", 14), ("Werkbank", 12), ("Predigt", 10), ("Schimmer", 8)],
    "Dub-Techno": [("Sog", 22), ("Weite", 18), ("Katakombe", 16), ("Glut", 16), ("Maschinenraum", 14), ("Schimmer", 8), ("Predigt", 6)],
    "Synthwave": [("Erzähler", 20), ("Schimmer", 18), ("Karussell", 16), ("Glut", 14), ("Maschinenraum", 12), ("Weite", 10), ("Flirren", 10)],
    "Darkwave": [("Predigt", 20), ("Katakombe", 18), ("Glut", 16), ("Erzähler", 14), ("Sog", 12), ("Scherbe", 10), ("Schimmer", 10)],
    "Hip-Hop": [("Glut", 20), ("Werkbank", 18), ("Erzähler", 16), ("Schimmer", 12), ("Sog", 12), ("Karussell", 12), ("Weite", 10)],
    "Dubstep": [("Gewitter", 20), ("Werkbank", 18), ("Scherbe", 16), ("Maschinenraum", 14), ("Predigt", 12), ("Glut", 10), ("Karussell", 10)],
    "Glitch-Hop": [("Karussell", 20), ("Flirren", 18), ("Scherbe", 16), ("Werkbank", 16), ("Fieber", 12), ("Glut", 10), ("Erzähler", 8)],
}


def vorrat(stil):
    return STIL.get(stil) or STIL["Tekk"]


def waehlen(r, stil, zuletzt=()):
    """Den Charakter dieses Wurfs würfeln – nicht derselbe wie in den letzten Würfen dieses Stils.
    Bewertete Charaktere (Daumen im Radio) ziehen das Gewicht mit: Gutes kommt öfter, „raus“ seltener (geschmack.py)."""
    v = [(n, w) for n, w in vorrat(stil) if n not in set(zuletzt or ())] or vorrat(stil)
    g = [max(0.01, w * _gewicht(stil, n)) for n, w in v]
    return r.choices([n for n, _ in v], g)[0]


def _gewicht(stil, name):
    try:
        import geschmack
        return float(geschmack.charakter_gewicht(stil, name))
    except Exception:
        return 1.0


def werte(name):
    """Die fünf Achsen eines Charakters (unbekannter Name: alles 0 = der Stil allein entscheidet, wie bis 1.58)."""
    c = CHARAKTERE.get(name)
    return {k: float(c[k]) if c else 0.0 for k in ACHSEN}


def text(name):
    return (CHARAKTERE.get(name) or {}).get("text", "")


# ---------------------------------------------------------------------------------------------------------
# Die Regler, die der Charakter stellt. Alle Spannen sind bewusst eng: der Stil bleibt zu erkennen.
# ---------------------------------------------------------------------------------------------------------
def regler(w):
    """Achsen → die Faktoren und Versätze, mit denen der Würfel arbeitet."""
    d, e, l, wi, po = (w.get(k, 0.0) for k in ACHSEN)
    # Am Mess-Abgleich nachgeprüft (werkzeug/abgleich.py, 6 Saaten über sieben Stile): Die Würfe außerhalb der Zielkorridore
    # stiegen von 7 auf 12 von 42. Das liegt NICHT an diesen Spannen – mit ±0,03 statt ±0,055 Filterlage und ±28 statt ±42 %
    # Melodie-Dichte waren es genau dieselben 12. Es liegt am anderen Material (andere Liedformen, Motive, Lead-Arten,
    # Instrumente): am häufigsten „Melodie zu leise“ (a_lead, viermal) – ein Haken mit Pausen trägt weniger Energie in die
    # Mischung, auch wenn sein Pegel stimmt. Genau dieses Argument steht seit 1.56 in GENRES.md für Aufnahmen. Alle Abweichungen
    # liegen zwischen 0,2 und 2,2 dB; Lautheit (−12,2 ± 0,3 LUFS), Spitze (≤ −1,3 dBTP) und Korrelation bleiben wie vorher.
    return {
        "mel_dichte": round(1.0 + 0.34 * d, 3),            # wie viele Töne die Melodie je Platz haben darf
        "mel_register": int(round(2.0 * l)),               # Halbtöne: schimmernd etwas höher, dunkel etwas tiefer
        "spuren": round(1.0 + 0.25 * d, 3),                # wie voll die ruhigen Teile sind (Arrangeur)
        "fill": round(max(0.35, 1.0 + 0.45 * wi + 0.15 * d), 3),
        "fx": round(max(0.5, 1.0 + 0.26 * po + 0.12 * l), 3),
        "drive": round(max(0.6, 1.0 - 0.3 * po), 3),
        "cut": round(0.045 * l, 3),                        # Filterlage aller tonalen Stimmen
        "tempo": round(0.65 * wi, 3),                      # wo in der Tempo-Spanne des Stils (−1 unten … +1 oben)
        "bogen_lang": round(0.5 + 0.4 * e, 3),             # Chance auf den langen Bogen (16 statt 8 Takte)
        "bogen_schief": round(max(0.0, 0.7 + 0.8 * e + 0.3 * wi - 0.2 * po), 3),      # wie gern der Bogen ungerade geteilt wird
                                                           # (bogen.SCHNITTE: hypnotisch bleibt im Raster, erzählend teilt schief)
        # Der Bass-Bogen (ab 1.67): wie weit die Bassfigur über das Lied ausschlägt und wie weit ihr Filter wandert.
        # „Maschinenraum“ und „Werkbank“ wollen eine Figur, die steht – „Erzähler“, „Gewitter“ und „Sog“ eine, die sich
        # entwickelt. Die Spanne ist bewusst eng: der rollende Psy-Bass bleibt in jedem Charakter ein rollender Psy-Bass.
        "bass_bogen": round(max(0.3, 1.0 + 0.5 * e + 0.2 * wi - 0.25 * d), 3),
        "bass_fahrt": round(max(0.35, 1.0 + 0.35 * e + 0.3 * wi - 0.3 * po), 3),
        # Die Textur-Schicht (ab 1.67): sie füllt den Raum zwischen den Stimmen – wer ohnehin dicht spielt, braucht sie
        # kaum. „Katakombe“ und „Sog“ (sparsam, finster) bekommen viel davon, „Maschinenraum“ und „Fieber“ fast nichts.
        "textur": round(max(0.12, min(1.6, 1.0 - 1.0 * d - 0.3 * l)), 3),
        "form_ruhig": round(max(0.25, 1.0 - 1.1 * wi + 0.25 * e), 3),
        "form_drang": round(max(0.25, 1.0 + 1.1 * wi - 0.2 * e), 3),
        "form_lang": round(max(0.3, 1.0 + 0.8 * e), 3),    # Formen mit vielen Teilen (erzählend) oder wenigen (hypnotisch)
        "leben": round(max(0.4, 1.0 - 0.45 * po), 3),      # wie sehr die Drums „leben“ (roh = mehr Streuung)
        "start_frei": round(max(0.1, 0.5 + 0.35 * e + 0.2 * wi), 3),   # wie oft der Hook NICHT auf der Eins beginnt
        "pausen": round(max(0.3, 1.0 - 0.5 * d), 3),       # Pausen als Gestaltmittel
        # ab 1.66: wie finster die Tonleiter sein darf (−1 hell … +1 finster). Wie „bogen_schief“ ist das ein Zug an der Wahl des
        # Würfels, kein Befehl: der Stil bleibt der Stil (generator.leiter_wuerfeln, modell.SKALEN_FINSTERNIS).
        # „Katakombe“, „Gewitter“ und „Scherbe“ greifen damit eher zu Lokrisch und Doppelharmonisch, „Schimmer“ und „Weite“
        # bleiben bei Moll und Dorisch.
        "leiter_dunkel": round(-0.55 * l + 0.25 * wi, 3),
        # ab 1.66: wie gern ein ganzer Liedteil ohne Melodie läuft (nur Bass, Drums, Atmosphäre). Sparsame und hypnotische
        # Charaktere lassen die Melodie eher aus, dichte und erzählende tragen sie durch (generator.melodie_aussetzer).
        "mel_pause": round(max(0.0, 1.0 - 0.55 * d - 0.5 * e), 3),
        # ab 1.79: wie weit die Regie je Liedteil ausschlägt – Filterfahrten, Dichte der Becken, Raum (regie.entwicklung).
        # Gemessen war die Dynamik bis 1.78 in **jedem** Wurf dieselbe (werkzeug/vielfalt.py, Merkmal „dynamik“: 0,80 in 11 von
        # 12 Würfen je Stil), weil die Tiefe der Entwicklung allein am Stil hing. Ein erzählender Charakter atmet jetzt weit,
        # ein hypnotischer bleibt flach – genau das ist der Unterschied zwischen „Erzähler“ und „Maschinenraum“.
        "entw": round(max(0.55, min(1.45, 1.0 + 0.4 * e + 0.15 * wi - 0.1 * d)), 3),
    }


def fuer(p):
    """Die Regler des Wurfs – auch für ältere Projekte (ohne Charakter: alles neutral, der Würfel arbeitet wie bis 1.58)."""
    name = str((p or {}).get("charakter") or "")
    return regler(werte(name)) if name in CHARAKTERE else regler({k: 0.0 for k in ACHSEN})


NEUTRAL = regler({k: 0.0 for k in ACHSEN})
