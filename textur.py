# -*- coding: utf-8 -*-
"""Die Textur-Schicht (ab 1.67): die Schicht, die nie stehen bleibt.

Was Dark Psy „tief“ macht, ist nicht die Melodie und nicht der Bass, sondern eine Schicht darunter und dazwischen:
Rauschen, Granulares, Atmosphäre, rückwärts laufende Reste, langsam wandernde Resonanzen. Bis 1.65 hatte die Maschine
Flächen (Spur 6) und Effekte (Spur 7) – beide spielen Muster und wiederholen sich darum alle zwei Takte. Etwas, das
sich über Minuten dauernd verändert und sich nie wiederholt, gab es nicht.

**Wo die Schicht sitzt und warum.** Geprüft wurden drei Wege:

  1. *Eine freie Spur.* Es gibt keine: alle acht sind vergeben (Kick, Snare, Hat, Percussion, Bass, Melodie, Akkorde,
     Effekte), und eine neunte Spur geht nicht (acht Nummern-Tasten, acht Bits je Stumm-Maske, Projekt-Format).
  2. *Die neunte, unsichtbare Stimme im Kern.* Die gehört seit 1.44 der zweiten Stimme (engine.c, E.t[ZW]).
     Sie ist außerdem eine Schritt-Stimme: sie spielt Noten aus einem Muster und wiederholt sich damit genauso.
  3. *Ein eigener Weg im C-Kern.* Genommen – und nur dieser kann die Anforderung überhaupt erfüllen: „über acht Minuten
     darf kein Abschnitt klingen wie ein früherer“ geht mit Mustern grundsätzlich nicht, weil ein Muster höchstens vier
     Takte lang ist und danach von vorn beginnt. Der Weg im Kern ist klein (Rauschen, drei wandernde Resonanzen, ein
     rückwärts gelesener Ring aus der Mischung) und kostet im Leerlauf nichts, weil er nur läuft, wenn er eingeschaltet
     ist (`tm_textur`).

**Wer sagt, was sie tut.** Nicht der Kern: die Bewegung wird hier gerechnet (zustand()) und von der Regie ein paar Mal
je Sekunde an den Kern geschickt – genau wie die Versätze der Entwicklung. So gibt es für die Bewegung **eine** Quelle,
sie ist ohne Ton prüfbar, und gleiche Saat gibt dieselbe Schicht. Der Kern glättet die Werte und macht daraus Klang.

**Warum sie sich nicht wiederholt.** Die Bewegung ist eine Summe von Schwingungen, deren Dauern paarweise in keinem
einfachen Verhältnis stehen (PERIODEN: 23, 37, 59, 89, 149, 233 Sekunden und Verwandte, je Wurf gewürfelt und noch
einmal um einen krummen Faktor gedehnt). Ihre gemeinsame Wiederkehr liegt weit jenseits einer Lied-Länge; über acht
Minuten gleicht kein Abschnitt einem früheren (geprüft in tests/bassbogen_test.py).

**Wie laut.** Leise – sie füllt den Raum zwischen den Stimmen und trägt nie den Takt. Der Pegel steht in `vol` und
kommt aus schliff.py (Platz im Spektrum und Lautheit je Stil); die Obergrenzen je Stil stehen hier in GRENZE und
werden im Test nachgeprüft, damit die gemessenen Korridore je Genre (werkzeug/abgleich.py) heil bleiben.
"""
import math
import os as _os
import random as _random

try:
    import charakter as _ch
except ImportError:                      # pragma: no cover
    _ch = None

# Je Stil: wie viel Textur (0 … 1) und welcher Art.
#   "fein"  nervös und körnig, die Resonanzen wandern schnell – die Psy-Familie
#   "weit"  weich und langsam, kaum Korn – die ruhigen Stile
#   "karg"  wenig, dunkel, fast nur Luft – Techno und Hardtekk
ART_TEXT = {"fein": "körnig und wandernd", "weit": "weich und langsam", "karg": "ein dunkler Hauch"}
STIL = {
    "Dark Psy":       dict(staerke=1.00, art="fein", farbe=0.42, tempo=1.15, korn=0.85, hall=0.55),
    "Psycore":        dict(staerke=0.92, art="fein", farbe=0.50, tempo=1.30, korn=0.80, hall=0.45),
    "Hi-Tech":        dict(staerke=0.90, art="fein", farbe=0.58, tempo=1.35, korn=0.90, hall=0.40),
    "Psytrance":      dict(staerke=0.70, art="fein", farbe=0.50, tempo=1.00, korn=0.55, hall=0.55),
    "Psy-Bounce":     dict(staerke=0.55, art="fein", farbe=0.55, tempo=1.05, korn=0.50, hall=0.50),
    "Acid":           dict(staerke=0.40, art="karg", farbe=0.52, tempo=0.95, korn=0.35, hall=0.45),
    "Tekk":           dict(staerke=0.28, art="karg", farbe=0.48, tempo=0.95, korn=0.30, hall=0.40),
    "Hardtekk":       dict(staerke=0.24, art="karg", farbe=0.50, tempo=1.00, korn=0.30, hall=0.35),
    "Techno":         dict(staerke=0.28, art="karg", farbe=0.45, tempo=0.80, korn=0.25, hall=0.50),
    "Ambient-Techno": dict(staerke=0.75, art="weit", farbe=0.38, tempo=0.55, korn=0.30, hall=0.75),
    "Downtempo":      dict(staerke=0.65, art="weit", farbe=0.40, tempo=0.50, korn=0.30, hall=0.70),
    "Dub":            dict(staerke=0.55, art="weit", farbe=0.36, tempo=0.55, korn=0.35, hall=0.80),
    "Dub-Techno":     dict(staerke=0.70, art="weit", farbe=0.34, tempo=0.50, korn=0.25, hall=0.80),
    "Synthwave":      dict(staerke=0.38, art="weit", farbe=0.46, tempo=0.60, korn=0.20, hall=0.65),
    "Darkwave":       dict(staerke=0.46, art="weit", farbe=0.40, tempo=0.60, korn=0.25, hall=0.65),
    "Hip-Hop":        dict(staerke=0.30, art="weit", farbe=0.44, tempo=0.55, korn=0.40, hall=0.50),
    "Dubstep":        dict(staerke=0.36, art="karg", farbe=0.46, tempo=0.85, korn=0.40, hall=0.45),
    "Glitch-Hop":     dict(staerke=0.46, art="fein", farbe=0.54, tempo=0.95, korn=0.60, hall=0.45),
}
STIL_SONST = dict(staerke=0.3, art="karg", farbe=0.45, tempo=0.9, korn=0.3, hall=0.45)

# Obergrenze des Pegels je Art (linear, auf die Summe vor dem Mastering). Dahinter steckt eine Messung: über −30 dBFS
# hebt die Schicht das Luft-Band (10–20 kHz) um mehr als 1 dB an, und genau dort liegen mehrere Stile schon dicht an der
# Kante ihres Korridors (siehe schliff.py, Kommentar zu Dub-Techno). Darum bleibt sie weit darunter.
GRENZE = {"fein": 0.030, "weit": 0.024, "karg": 0.016}
# Nachbar-Arten (ab 1.95): Von welcher Art eine Schicht abweichen darf, ohne dass der Stil fremd klingt. „fein" (körnig und
# wandernd) und „karg" (ein dunkler Hauch) sind die beiden Enden, „weit" (weich und langsam) liegt dazwischen.
ART_NACHBAR = {"fein": ["weit"], "weit": ["fein", "karg"], "karg": ["weit"]}
ART_ANDERS = float(_os.environ.get("TM_TEXTUR_ANDERS", "0.25"))   # so oft nimmt ein Wurf die Nachbar-Art (0 = wie bis 1.94)
# Wie die Rolle des Teils die Schicht skaliert: im Break darf sie vorkommen, im Drop steht sie hinter der Musik.
ROLLE_ST = {"intro": 1.15, "aufbau": 0.9, "drop": 0.7, "breakdown": 1.35, "groove": 0.95, "outro": 1.2}
# Dauern der Schwingungen in Sekunden – paarweise ohne einfaches Verhältnis (Primzahlen, danach noch gedehnt).
PERIODEN = (23.0, 31.0, 37.0, 43.0, 59.0, 71.0, 89.0, 107.0, 149.0, 181.0, 233.0, 307.0)


def _stil(stil):
    return STIL.get(stil) or STIL_SONST


def setzen(p, stil=None, saat=None):
    """Die Textur-Schicht dieses Wurfs festlegen. → p["textur"]"""
    stil = stil or p.get("stil") or "Tekk"
    saat = p.get("saat", 0) if saat is None else saat
    d = _stil(stil)
    r = _random.Random(f"{stil}/{saat}/textur")
    # Der Charakter zieht mit: „Katakombe“ und „Sog“ bekommen viel davon, „Maschinenraum“ fast nichts.
    zug = 1.0
    if _ch is not None:
        try:
            zug = float(_ch.fuer(p).get("textur", 1.0))
        except Exception:                            # pragma: no cover
            zug = 1.0
    # Der Charakter zieht, aber er entscheidet nicht: „Je Stil verschieden stark“ geht vor. Darum wirkt er nur zu vier
    # Zehnteln – sonst hätte ein dichter Dark-Psy-Wurf weniger Textur als ein sparsamer Techno-Wurf, und die Stil-Tabelle
    # oben wäre für die Katz (so gemessen, bevor diese Zeile stand: Dark Psy im Mittel 0,21 gegen Techno 0,25).
    zug = 0.6 + 0.4 * max(0.0, min(1.6, zug))
    staerke = max(0.0, min(1.3, float(d["staerke"]) * zug))      # 1,3 = der stärkste Stil im stärksten Charakter
    # Drei wandernde Resonanzen: Lage (0 … 1 wie ein Filter-Regler), Güte und wie weit jede wandert
    lagen = sorted(round(max(0.05, min(0.95, r.gauss(d["farbe"] + i * 0.16 - 0.16, 0.06))), 3) for i in range(3))
    # Je Schwingung eine Dauer aus dem Vorrat, noch einmal um einen krummen Faktor gedehnt: so trifft keine zwei Würfe
    # dieselbe Wiederkehr, und innerhalb eines Wurfs liegen die Dauern in keinem einfachen Verhältnis.
    dauern = [round(t * r.uniform(0.82, 1.23) / max(0.3, float(d["tempo"])), 3) for t in r.sample(PERIODEN, 6)]
    # Ab 1.95: In etwa jedem vierten Wurf nimmt die Schicht die **Nachbar-Art** – „karg" wird „weit", „weit" wird „fein" und
    # umgekehrt. Gemessen war die Art bis dahin je Stil fest (Tekk: 16 von 20 Würfen „karg 1"), und die Textur ist eine der
    # Stellschrauben, an denen man den Klang eines Wurfs am ehesten wiedererkennt. Die Stärke tritt dabei etwas zurück, damit
    # die Handschrift des Stils gewahrt bleibt: Der Stil sagt, wie viel Textur – die Art sagt nur, von welcher Farbe.
    art = d["art"]
    if ART_NACHBAR and r.random() < ART_ANDERS:
        art = r.choice(ART_NACHBAR.get(art) or [art])
        staerke = round(staerke * 0.85, 3)
    p["textur"] = {
        "art": art,
        "staerke": round(staerke, 3),
        # Der Pegel bleibt IMMER unter der Grenze der Art (GRENZE): der stärkste Charakter im stärksten Stil trifft sie
        # genau, alles andere liegt darunter. schliff.py zieht ihn danach noch auf den Platz im Spektrum.
        # Der Pegel bleibt der des **Stils**, auch wenn die Art eine andere ist: „fein" darf lauter stehen als „karg", und
        # eine geborgte Art soll die Farbe ändern, nicht die Lautstärke. Ohne diese Grenze lag ein Downtempo-Wurf mit
        # geborgtem „weit" um 1,3 LU über dem Drop, auf den er zuläuft (tests/liedteil_test.py, Saat 21).
        "vol": round(min(GRENZE[art], GRENZE[d["art"]]) * min(1.0, staerke / 1.3), 6),
        "farbe": round(float(d["farbe"]), 3),
        "lagen": lagen,
        "korn": round(max(0.0, min(1.0, float(d["korn"]) * (0.7 + 0.5 * zug))), 3),
        "hall": round(float(d["hall"]), 3),
        "breite": round(r.uniform(0.45, 0.9), 3),
        "dauern": dauern,
        "phasen": [round(r.random(), 4) for _ in range(6)],
        "text": f"{ART_TEXT[art]} · {int(round(100 * staerke))} %",
    }
    return p["textur"]


def fuer(p):
    """Die Angaben der Schicht eines Projekts (ältere Projekte ohne Schicht: aus)."""
    t = p.get("textur") if isinstance(p.get("textur"), dict) else None
    if not t or float(t.get("vol", 0.0)) <= 0.0:
        return None
    return t


def zustand(t, sek, rolle="groove", x=0.0):
    """Wo die Schicht gerade steht → {"vol", "farbe", "korn", "hall", "breite"} (alle 0 … 1).

    sek: Sekunden seit dem Start des Stücks · rolle/x: Teil der Lied-Kette und wie weit er ist. Alles ist eine Summe von
    Schwingungen mit krummen Dauern – deshalb kehrt kein Zustand wieder."""
    if not t:
        return {}
    d = list(t.get("dauern") or PERIODEN[:6]) + [37.0] * 6
    ph = list(t.get("phasen") or [0.0] * 6) + [0.0] * 6
    s = [math.sin(2 * math.pi * (sek / max(1.0, float(d[i])) + float(ph[i]))) for i in range(6)]
    rs = float(ROLLE_ST.get(rolle, 1.0))
    # Pegel: zwei langsame Schwingungen, nie ganz aus und nie voll – dazu die Rolle des Teils und ein Hauch Verlauf.
    pegel = 0.55 + 0.30 * s[0] + 0.15 * s[3]
    pegel *= rs * (0.92 + 0.16 * max(0.0, min(1.0, float(x))))
    farbe = float(t.get("farbe", 0.45)) + 0.28 * s[1] + 0.12 * s[4]
    korn = float(t.get("korn", 0.4)) * (0.55 + 0.45 * (0.5 + 0.5 * s[2]))
    breite = float(t.get("breite", 0.6)) * (0.75 + 0.25 * (0.5 + 0.5 * s[5]))
    return {"vol": round(max(0.0, min(1.4, pegel)), 4),
            "farbe": round(max(0.04, min(0.96, farbe)), 4),
            "korn": round(max(0.0, min(1.0, korn)), 4),
            "hall": round(max(0.0, min(1.0, float(t.get("hall", 0.5)))), 4),
            "breite": round(max(0.0, min(1.0, breite)), 4)}


def befehl(t, sek, rolle="groove", x=0.0):
    """Der Befehl für den Kern (siehe maschine.befehl „textur“) – oder None, wenn die Schicht aus ist."""
    if not t:
        return None
    z = zustand(t, sek, rolle, x)
    return {"c": "textur", "an": 1, "vol": round(float(t.get("vol", 0.0)) * z["vol"], 6), "farbe": z["farbe"],
            "korn": z["korn"], "hall": z["hall"], "breite": z["breite"],
            "lagen": [float(v) for v in (t.get("lagen") or [0.3, 0.5, 0.7])[:3]]}


def karten_text(p):
    """Was in der Wurfkarte steht."""
    t = p.get("textur") if isinstance(p.get("textur"), dict) else None
    if not t or float(t.get("vol", 0.0)) <= 0.0:
        return "–"
    return str(t.get("text") or ART_TEXT.get(t.get("art"), "–"))
