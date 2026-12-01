#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Siebte Ladung freier Klänge: „Trash“ – herrlich sinnlose deutsche Sätze, ernst vorgelesen (Fach „pad“).

Echte Aufnahmen einer Sprecherin aus rhasspy „dataset-voice-kerstin“ (CC0, https://github.com/rhasspy/dataset-voice-kerstin).
Die Sätze stammen aus Wikipedia- und Parlaments-Texten – aus dem Zusammenhang gerissen werden sie zum Trash.

  python3 werkzeug/trash_bauen.py <dataset-voice-kerstin>      (mit git clone --filter=blob:none --no-checkout; danach klang_messen.py)
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import frei_bauen as FB  # noqa: E402
import sprueche_bauen as SB  # noqa: E402

ZIEL = SB.ZIEL
KOPF = "\n## Trash (dataset-voice-kerstin)"
# Nummer im Datensatz → Name
TRASH = {
    "0129": "Frau Kommissionspräsidentin", "0151": "Frau Oomen-Ruijten bitte", "0145": "Verzögert epigäisch", "0164": "Der Embryo ist gekrümmt",
    "1239": "Gössner ist parteilos", "1448": "Getriebeöl", "1196": "Tanz subventionieren", "1939": "Alles Leben auslöschen",
    "2198": "Neunkirchen-Seelscheid", "1200": "Achänen und Pappus", "0681": "USB-Schnittstelle", "1794": "Was ist in Interlaken passiert",
    "2067": "Liest der Verbraucher", "0313": "Herr Kommissar", "1915": "Feuerstöße", "2392": "Besitzt einen Hund",
    "0168": "Myon-Kammern", "2054": "Staubfäden", "0270": "Die jungen Leute gehen weg", "1537": "Neujahr in Bangladesch",
    "0517": "Überwiegend olivbraun", "1300": "Die Band löste sich auf", "0343": "Zukunft der Menschheit", "1621": "Die Diskussionen dauern an",
    # zweite Ladung (Version 0.72)
    "0456": "Chill-Out-Schiene", "2448": "Repetitive Gesten", "2378": "Rhythmisch ausgesaugt", "0419": "Logik modifiziert",
    "2419": "Berühren sich nicht", "0138": "Zeit zum Nachdenken", "0193": "Geschwätz Unsinn", "0933": "Raus aus meinem Laden",
    "0153": "Ich verstehe das nicht", "0150": "Zu bescheiden", "0207": "Zutiefst human", "0233": "Kopf oder Zahl",
    "0268": "Lautstärkeregler", "0294": "Nasenlöcher", "0335": "Herausforderungen", "0473": "Fräsmaschine",
    "0523": "Kofferraum", "0697": "Zwei Dinge", "0720": "Schweröl", "0735": "Keine Trumpffarbe",
    "0799": "Tüte Süßigkeiten", "0807": "Wichtige Richtlinie", "0884": "Mogli weigert sich", "0885": "Gespött der Medien",
    "1024": "Politischer Wille", "1111": "Europa hilfreich", "1261": "Keinerlei Entscheidung", "1482": "Nicht alleine gewinnen",
    "1757": "Voll und ganz", "1803": "Der Stöpsel", "1810": "Ungestüm", "1890": "Herzlichen Glückwunsch",
    "2189": "Zwei Euro pro Paar", "2190": "Begrüßenswerte Methode", "2231": "Biomüll", "2349": "Zu nobel",
    "1998": "Selten fertiggestellt", "1841": "Kein Bezugspunkt", "2151": "Teufelskreis", "1728": "Canyons",
}


def main(kerstin):
    texte = dict(z.rstrip("\n").split("|", 1) for z in open(os.path.join(kerstin, "metadata.csv"), encoding="utf-8"))
    subprocess.run(["git", "-C", kerstin, "checkout", "HEAD", "--"] + [f"verified/de_rhasspy-{nr}.flac" for nr in TRASH], check=True)
    zeilen = []
    for nr, name in TRASH.items():
        x = FB.lesen(os.path.join(kerstin, f"verified/de_rhasspy-{nr}.flac"))
        if FB.schreiben(ZIEL, "pad Trash " + name, SB.sprache(SB.kuerzen(x)), "pad"):
            zeilen.append(f"| pad Trash {name} | `de_rhasspy-{nr}` – „{texte['de_rhasspy-' + nr]}“ |")
    liz = os.path.join(ZIEL, "LIZENZ.md")
    text = open(liz, encoding="utf-8").read()
    vorn, _, rest = text.partition(KOPF)
    rest = rest.partition("\n## ")[2]
    text = vorn.rstrip("\n") + (KOPF + "\n\nGebaut von `werkzeug/trash_bauen.py`. Echte Aufnahmen, CC0 1.0: rhasspy, dataset-voice-kerstin, "
                                "https://github.com/rhasspy/dataset-voice-kerstin\n\n| Klang | Satz |\n|---|---|\n" + "\n".join(zeilen) + "\n")
    if rest:
        text += "\n## " + rest
    open(liz, "w", encoding="utf-8").write(text)
    print(len(zeilen), "Trash-Sätze")


if __name__ == "__main__":
    FB.MAX.update(pad=6.5)
    main(sys.argv[1])
