#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Das Menü in acht Kacheln (ab 1.74).

  1. MENU öffnet die Kachelseite: acht Kategorien, jede mit Namen, Symbol und der Zahl ihrer Einstellungen.
  2. Jede Überschrift des Menüs gehört zu genau einer Kachel – keine geht verloren, keine ist doppelt.
  3. Eine Kachel öffnet die kurze Liste ihrer Kategorie; BACK führt zu den Kacheln zurück, BACK noch einmal schließt.
  4. Die Listen sind wirklich kurz – keine ist länger als ein Drittel der alten Gesamtliste.
  5. MENU auf der Kachelseite zeigt weiter alles in einer einzigen Liste (für alle, die lieber blättern).
  6. Der Eingangs-Streifen steht über den Kacheln und über jeder Kategorie; Antippen schaltet den Eingang.
  7. Die Tastenkarte der Kachelseite stimmt, und nur Regler 1 gehört dem Menü.
  8. Die Kachelseite merkt sich, wo man zuletzt war.
  9. Alle Zeilen aller Kategorien lassen sich lesen und anfassen, ohne dass etwas hochgeht."""
import os
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-menue-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock", TM_KEIN_JACK_SUCHEN="1",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand", TM_TON_PID=TMP + "/ton.pid",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1", TM_KEINE_BERICHTE="1",
                  TM_DIN="/dev/null/nichts", ZS_DT_MARKE=TMP + "/dauertest.laeuft", ZS_DT_STOPP=TMP + "/dauertest.stopp", ZS_AUFTRITT=TMP + "/auftritt")
import pygame  # noqa: E402

import bild as B  # noqa: E402
import eingang  # noqa: E402
import steuerung as ST  # noqa: E402
import tekk  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


app = tekk.App()
app.wuerfeln("Tekk")
s = pygame.Surface((app.b, app.h))

# ------------------------------------------------------------------------------------------------------
print("1. Die Kachelseite")

app.menue()
kacheln = app.liste
pruef(kacheln is not None and getattr(kacheln, "karten_art", None) == "kacheln", "MENU öffnet die Kachelseite")
pruef(len(kacheln.zeilen) == len(tekk.MENUE_KATEGORIEN) == 8, f"acht Kacheln ({len(kacheln.zeilen)})")
pruef([z["kat"] for z in kacheln.zeilen] == [k for k, _n, _s in tekk.MENUE_KATEGORIEN], "in der Reihenfolge aus MENUE_KATEGORIEN")
pruef(all(z.get("malen") and z.get("ok") for z in kacheln.zeilen), "jede Kachel malt sich selbst und lässt sich öffnen")
pruef(all(z["zahl"] > 0 for z in kacheln.zeilen),
      "in jeder Kachel steckt etwas: " + ", ".join(f"{z['text']} {z['zahl']}" for z in kacheln.zeilen))

# Die Symbole muss bild.symbol auch wirklich kennen (sonst bliebe die Kachel leer)
leer = pygame.Surface((60, 60))
ohne = []
for _k, name, sym in tekk.MENUE_KATEGORIEN:
    leer.fill((0, 0, 0))
    B.symbol(leer, sym, (30, 30), 14, B.GLUT)
    if not pygame.transform.average_color(leer)[:3] != (0, 0, 0):
        ohne.append(f"{name} ({sym})")
pruef(not ohne, "jedes Kachel-Symbol zeichnet wirklich etwas" + (" – fehlt: " + ", ".join(ohne) if ohne else ""))

kacheln.zeichnen(s)
pruef(True, "die Kachelseite lässt sich zeichnen")

# ------------------------------------------------------------------------------------------------------
print("2. Jede Überschrift hat ihre Kachel")

alle = app.menue_zeilen()
koepfe = [z.get("text", "") for z in alle if z.get("kopf")]
ohne_kat = [t for t in koepfe if tekk.menue_kategorie_von(t) is None]
pruef(not ohne_kat, "jede Überschrift ist einer Kachel zugeordnet" + (" – offen: " + " · ".join(ohne_kat) if ohne_kat else ""))
pruef(tekk.menue_nach_kategorie([{"text": "ohne Überschrift"}]) == {"geraet": [{"text": "ohne Überschrift"}]},
      "eine Zeile vor der ersten Überschrift („Auftritts-Modus ist an“) landet in „Gerät“")
nach = tekk.menue_nach_kategorie(alle)
pruef(sum(len(v) for v in nach.values()) == len(alle), f"keine Zeile geht verloren ({len(alle)} Zeilen)")
pruef(set(nach) <= {k for k, _n, _s in tekk.MENUE_KATEGORIEN}, "keine Zeile landet in einer Kachel, die es nicht gibt")
kats = {k for k, _n, _s in tekk.MENUE_KATEGORIEN}
pruef(kats - set(nach) == set(), "jede Kachel bekommt auch Zeilen: " + ", ".join(sorted(kats - set(nach))) if kats - set(nach) else
      "jede Kachel bekommt auch Zeilen")

# ------------------------------------------------------------------------------------------------------
print("3. Eine Ebene tief – und wieder zurück")

app.menue_kategorie("mitspielen")
pruef(app.liste is not None and app.liste.titel.endswith("Mitspielen"), f"die Kachel öffnet ihre Liste ({app.liste.titel})")
pruef(all(tekk.menue_kategorie_von(z.get("text", "")) in (None, "mitspielen") for z in app.liste.zeilen if z.get("kopf")),
      "darin stehen nur Überschriften dieser Kategorie")
app.liste.zurueck()
pruef(getattr(app.liste, "karten_art", None) == "kacheln", "BACK führt zurück zu den Kacheln")
app.liste.zurueck()
pruef(app.liste is None, "BACK noch einmal schließt das Menü")

# ------------------------------------------------------------------------------------------------------
print("4. Die Listen sind kurz")

lang = len(alle)
laengen = {k: len(v) for k, v in nach.items()}
groesste = max(laengen.values())
pruef(groesste <= lang / 3, f"die längste Kategorie hat {groesste} von {lang} Zeilen (höchstens ein Drittel)")
pruef(all(n <= 40 for n in laengen.values()), "keine Kategorie über 40 Zeilen: " + ", ".join(f"{k} {n}" for k, n in sorted(laengen.items())))

# ------------------------------------------------------------------------------------------------------
print("5. Alles in einer Liste gibt es weiter")

app.menue()
app.taste("MENU", True)                                          # echte Taste, nicht nur der Aufruf
app.taste("MENU", False)
pruef(app.liste is not None and len(app.liste.zeilen) == lang, f"MENU auf der Kachelseite zeigt alle {lang} Zeilen")
pruef(app.liste.titel.endswith("alles"), f"und sagt es im Titel ({app.liste.titel})")
app.liste.zurueck()
pruef(getattr(app.liste, "karten_art", None) == "kacheln", "BACK führt von dort zu den Kacheln zurück")

# ------------------------------------------------------------------------------------------------------
print("6. Der Eingangs-Streifen")

app.menue()
pruef(app.liste.KOPF_H > 0, "über den Kacheln ist Platz für den Eingangs-Streifen")
app.liste.zeichnen(s)
vorher = eingang.an(app)
# Zonen sind (Fläche, down, drag, up, tipp) – die oberste im Streifen-Bereich gehört dem Eingang
streifen = [z for z in app.zonen.liste if z[4] and z[0].h <= B.S(50) and z[0].y <= B.S(120)]
pruef(bool(streifen), f"der Streifen meldet eine Fläche zum Antippen an ({len(streifen)})")
if streifen:
    streifen[-1][4](streifen[-1][0].center)
    pruef(eingang.an(app) != vorher, "Antippen des Streifens schaltet den Eingang an bzw. aus")
    eingang.schalten(app, vorher)
app.menue_kategorie("klang")
pruef(app.liste.KOPF_H > 0, "auch über jeder Kategorie steht der Streifen")

# ------------------------------------------------------------------------------------------------------
print("7. Tastenkarte und Regler")

app.menue()
k, name, regler = ST._menue_tasten(app)
pruef(name == "Menü" and k.get("SEL", ("", 0))[0] == "öffnen", "SEL öffnet die Kachel")
pruef(k.get("BACK", ("", 0))[0].startswith("Menü schließen"), "BACK schließt")
pruef("alles" in k.get("MENU", ("", 0))[0], "MENU zeigt alles in einer Liste")
pruef(all(t in k for t in ("UP", "DOWN", "LEFT", "RIGHT")), "die vier Pfeile wählen die Kachel")
pruef(regler[0] and not any(regler[1:]), f"nur Regler 1 gehört dem Menü ({regler[0]})")
pruef(ST.menue_regler(app) == (0,), "… und das sagt auch die Steuerung")

# ------------------------------------------------------------------------------------------------------
print("8. Die Kachelseite merkt sich, wo man war")

app.menue_kategorie("takt")
app.liste.zurueck()
pruef(app.liste.zeilen[app.liste.wahl]["kat"] == "takt", "zurück auf den Kacheln steht die zuletzt geöffnete vorn")

# ------------------------------------------------------------------------------------------------------
print("9. Alle Zeilen lassen sich anfassen")

schlecht = []
for kat, _name, _sym in tekk.MENUE_KATEGORIEN:
    app.menue_kategorie(kat)
    app.liste.zeichnen(s)
    for z in app.liste.zeilen:
        try:
            if z.get("wert"):
                str(z["wert"]())
        except Exception as e:
            schlecht.append(f"{kat}/{z.get('text', '')[:28]}: {e!r}")
    for _ in range(len(app.liste.zeilen) + 2):
        app.liste.nav("runter")
pruef(not schlecht, "jeder Wert lässt sich lesen" + (" – " + " · ".join(schlecht[:3]) if schlecht else ""))

app.liste = None
print()
if fehler:
    print(f"{len(fehler)} Fehler:")
    for f in fehler:
        print("  - " + f)
    sys.exit(1)
print("Menü: alles in Ordnung.")
