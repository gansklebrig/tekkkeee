#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bewertungen (ab 1.31): Pad-Sätze (Daumen hoch / Favorit / Daumen runter) und der Track auf der Wurfkarte.

  1. Pad: ein kurzer Tipp spielt sofort (kein Blatt); 2 s halten öffnet das Bewertungsblatt (Finger und REC + Nummer),
     BACK schließt es ohne Bewertung.
  2. Daumen runter blendet aus (nie gelöscht, ein anderes rückt nach, Menü „Ausgeblendete Pads wieder zeigen“ holt zurück);
     Favorit füllt die Bank „♥ Favoriten“ von selbst (ab neun Favoriten eine zweite); Daumen hoch wird gemerkt.
  3. Speichern und Laden: die Bewertungen liegen im Daten-Ordner und sind nach dem Neulesen da.
  4. Wurfkarte: „Instrumente/Klang“, „Melodie“, „Struktur/Aufbau“ – ein Tipp je Zeile (gut → schlecht → offen), gespeichert mit
     Stil, Lead-Art, Motiv/Zitat, Liedform, Mastering-Profil und Saat; alles geht mit in den Bewertungs-Bericht.
  5. Würfel: ohne Bewertungen und mit ausgeschaltetem Einfluss rollt er genau wie vorher; eine mehrfach schlecht bewertete
     Lead-Art / Liedform eines Stils kommt deutlich seltener, eine gut bewertete etwas öfter; einmal schlecht ändert nichts.
  6. Zufall: Halten, Blätter, Wurfkarte, Würfeln, Bank-Wechsel durcheinander – keine Ausnahme, die Bank bleibt gültig."""
import collections
import json
import os
import random
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-bewertung-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock", TM_KEIN_JACK_SUCHEN="1",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand", TM_TON_PID=TMP + "/ton.pid",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1", TM_KEINE_BERICHTE="1", TM_DIN="/dev/null/nichts")
import pygame  # noqa: E402

import ansichten  # noqa: E402
import bericht  # noqa: E402
import generator  # noqa: E402
import geschmack  # noqa: E402
import lieblinge  # noqa: E402
import pads  # noqa: E402
import steuerung as ST  # noqa: E402
import tekk  # noqa: E402

FOTOS = sys.argv[1] if len(sys.argv) > 1 else None
fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


app = tekk.App()
gesendet = []
_cmd = app.ton.cmd


def cmd_mit(**b):
    gesendet.append(b)
    return _cmd(**b)


app.ton.cmd = cmd_mit


def runde(n=1):
    for _ in range(n):
        app.meldungen()
        app.ereignisse()
        app.schritt_zeit()
        ansichten.zeichnen(app)
        pygame.display.flip()


def foto(name):
    if FOTOS:
        os.makedirs(FOTOS, exist_ok=True)
        runde()
        pygame.image.save(app.s, os.path.join(FOTOS, f"bewertung-{name}.png"))


def pad_zonen():
    """die Tipp-Flächen der acht Pads auf der Bühne (drücken = spielen + halten, loslassen = Halten vorbei)"""
    runde()
    return [z for z in app.zonen.liste if z[1] and z[3] and not z[2] and not z[4]]


def warten(bedingung, sek=3.0):
    t0 = time.monotonic()
    while time.monotonic() - t0 < sek and not bedingung():
        time.sleep(0.02)
    return bedingung()


def zeile(text):
    return next(z for z in app.liste.zeilen if str(z.get("text", "")).startswith(text))


print("1. Pad: kurzer Tipp spielt, Halten öffnet das Bewertungsblatt")
app.e["pad_bank"] = "Stimmen"
app.buehne_zeigen()
zonen = pad_zonen()
pruef(len(zonen) >= 8, f"die Bühne hat acht Pad-Flächen ({len(zonen)})")
bel = app.pad_belegung()
k1, name1 = bel[0]["kennung"], bel[0]["name"]
gesendet.clear()
ort = zonen[0][0].center
app.zonen.druck(ort)
gespielt_sofort = any(b.get("c") == "pad" for b in gesendet)
runde(3)
app.zonen.los(ort)
runde(2)
pruef(gespielt_sofort and app.liste is None, "kurzer Tipp: das Pad spielt sofort, kein Blatt")
gesendet.clear()
app.zonen.druck(ort)
pruef(any(b.get("c") == "pad" for b in gesendet), "auch beim Halten spielt das Pad sofort beim Drücken")
app._pad_halt[1] -= 1.0
runde(2)
pruef(app.liste is None, "nach 1 s: noch kein Blatt")
app._pad_halt[1] -= 1.2
runde(2)
pruef(app.liste is not None and name1 in app.liste.titel, f"2 s gehalten: das Bewertungsblatt für „{name1}“ ist offen")
texte = [str(z.get("text", "")) for z in app.liste.zeilen]
pruef(len(texte) == 4 and "Daumen hoch" in texte[0] and "Favorit" in texte[1] and "Daumen runter" in texte[2], f"Daumen hoch / Favorit / Daumen runter ({len(texte)} Zeilen)")
foto("blatt")
app.zonen.los(ort)
ST.taste(app, "BACK", True)
ST.taste(app, "BACK", False)
runde()
pruef(app.liste is None and not lieblinge.info(app.bew(), k1).get("plus") and not lieblinge.info(app.bew(), k1).get("fav"), "BACK schließt das Blatt ohne Bewertung")
app.taste("REC", True)
app.taste("SEL", True)                                        # REC + Nummer 3 (SEL) = Pad 3
k3, name3 = bel[2]["kennung"], bel[2]["name"]
app._pad_halt[1] -= 2.5
runde()
pruef(app.liste is not None and name3 in app.liste.titel, "Tastenweg am Zynthian: REC + Nummer 2 s halten öffnet das Blatt")
app.taste("SEL", False)
app.taste("REC", False)
pruef(not (app.rec or app.mitschnitt or getattr(app, "mikro_an", False)), "dabei beginnt keine Aufnahme")
app.liste.nav("ok")
pruef(app.liste is None and lieblinge.info(app.bew(), k3).get("plus") == 1, "Daumen hoch wird gemerkt, das Blatt schließt nach der Wahl")

print("2. Daumen runter blendet aus · Favorit füllt die Bank")
app.pad_bewerten(1)
k2, name2 = bel[1]["kennung"], bel[1]["name"]
zeile("−  Daumen runter")["ok"]()
neu = app.pad_belegung()
pruef(app.liste is None and k2 in lieblinge.weg_menge(app.bew()) and neu[1]["kennung"] not in (None, k2), f"„{name2}“ fällt aus der Bank, „{neu[1]['name']}“ rückt nach")
pruef(all(k2 != pd["kennung"] for b in pads.BANK_NAMEN[:6] for pd in pads.belegung(b, weg=lieblinge.weg_menge(app.bew()))), "… in keiner Bank mehr zu sehen")
pruef(os.path.exists(tekk.klang.frei_pfad(k2[5:])), "gelöscht wird nichts – die Datei ist noch da")
app.menue_alles()
mz = [z for z in app.liste.zeilen if "Ausgeblendete Pads wieder zeigen" in str(z.get("text", ""))]
pruef(len(mz) == 1 and mz[0]["wert"]() == "1", "Menü: „Ausgeblendete Pads wieder zeigen“ zählt eins")
mz[0]["ok"]()
pruef(len(app.liste.zeilen) == 1 and name2 in str(app.liste.zeilen[0]["text"]), "die Liste zeigt das ausgeblendete Pad")
foto("ausgeblendet")
app.liste.nav("ok")
app.liste = None
pruef(k2 not in lieblinge.weg_menge(app.bew()) and app.pad_belegung()[1]["kennung"] == k2, "antippen holt es zurück an seinen Platz")

pruef(not any(pads.favoriten_seite(b) is not None for b in app.pad_bank_namen()), "ohne Favoriten gibt es keine Favoriten-Bank")
app.pad_bewerten(0)
zeile("♥  Favorit")["ok"]()
pruef(app.liste is None and lieblinge.info(app.bew(), k1).get("fav") is True, f"„{name1}“ ist Favorit")
pruef(app.pad_bank_namen()[0] == pads.FAVORITEN and app.pad_kategorien()[0][0] == pads.FAVORITEN, "die Bank „♥ Favoriten“ ist da (vorn, eigener Reiter)")
app.e["pad_bank"] = pads.FAVORITEN
fb = app.pad_belegung()
pruef(fb[0]["kennung"] == k1 and all(pd["kennung"] is None for pd in fb[1:]), "sie enthält genau den Favoriten")
gesendet.clear()
app.pad_spielen(0)
pruef(any(b.get("c") == "pad" for b in gesendet), "der Favorit spielt von dort")
foto("favoriten")
app.e["pad_bank"] = "Stimmen"
for i in range(2, 8):                                         # sechs weitere aus „Stimmen“ …
    app.pad_bewerten(i)
    zeile("♥  Favorit")["ok"]()
app.e["pad_bank"] = pads.BANK_NAMEN[1]
for i in range(0, 3):                                         # … und drei aus der nächsten Bank: zehn Favoriten
    app.pad_bewerten(i)
    zeile("♥  Favorit")["ok"]()
fav_n = len(app.favoriten_jetzt())
fav_baenke = [b for b in app.pad_bank_namen() if pads.favoriten_seite(b) is not None]
pruef(fav_n == 10 and fav_baenke == [pads.FAVORITEN, pads.FAVORITEN + " 2"], f"{fav_n} Favoriten: zwei Bänke ({fav_baenke})")
app.e["pad_bank"] = pads.FAVORITEN + " 2"
fb2 = app.pad_belegung()
pruef(len([pd for pd in fb2 if pd["kennung"]]) == 2 and fb2[0]["kennung"] not in [pd["kennung"] for pd in fb], "die zweite Bank zeigt die übrigen zwei")
app.e["pad_bank"] = pads.FAVORITEN
erster = app.pad_belegung()[0]["kennung"]
app.pad_bewerten(0)
pruef("✓" in zeile("♥  Favorit")["text"], "im Blatt eines Favoriten steht der Haken")
zeile("♥  Favorit")["ok"]()
pruef(not lieblinge.info(app.bew(), erster).get("fav") and len(app.favoriten_jetzt()) == 9, "nochmal antippen: kein Favorit mehr")
app.pad_bewerten(0)
kweg = app.pad_belegung()[0]["kennung"]
zeile("−  Daumen runter")["ok"]()
pruef(kweg not in app.favoriten_jetzt() and kweg in lieblinge.weg_menge(app.bew()) and app.pad_bank() == pads.FAVORITEN, "Daumen runter nimmt einen Favoriten auch aus der Favoriten-Bank")
pruef(fav_baenke[1] not in app.pad_bank_namen() and len(app.favoriten_jetzt()) == 8, "bei acht Favoriten gibt es wieder nur eine Bank")
app.e["pad_bank"] = fav_baenke[1]
pruef(app.pad_bank() == "Stimmen" and len(app.pad_belegung()) == 8, "eine Bank, die es nicht mehr gibt, führt zurück zu „Stimmen“")

print("3. Speichern und Laden")
neu_gelesen = lieblinge.laden(TMP)
pruef(os.path.exists(os.path.join(TMP, lieblinge.DATEI)) and lieblinge.favoriten(neu_gelesen) == lieblinge.favoriten(app.bew()) and len(lieblinge.favoriten(neu_gelesen)) == 8,
      "Favoriten stehen in pad_bewertung.json im Daten-Ordner")
pruef(lieblinge.info(neu_gelesen, k3).get("plus") == 1 and kweg in lieblinge.weg_menge(neu_gelesen), "Daumen hoch und Daumen runter ebenso")
text_pads = lieblinge.bericht_text(neu_gelesen)
pruef("FAVORIT" in text_pads and "AUSGEBLENDET" in text_pads, "der Pad-Bericht nennt Favoriten und Ausgeblendete")

print("4. Wurfkarte: Track bewerten")
geschmack.laden(neu=True)
app.e["tonart_wandert"] = False
app.projekt = generator.erzeugen("Psytrance", saat=4)
app.alles_senden()
p = app.projekt
lead, form = p["melodie"]["art"], p["form"]
app.wurfkarte()
texte = [str(z.get("text", "")) for z in app.liste.zeilen]
pruef(all(any(t.startswith(n) for t in texte) for _, n in geschmack.TRACK_TEILE), "die Wurfkarte hat „Instrumente / Klang“, „Melodie“, „Struktur / Aufbau“")
pruef(any(t.startswith("+ Wurf passt") for t in texte), "die Bewertung des ganzen Wurfs bleibt daneben")
zm = [z for z in app.liste.zeilen if z.get("text") == "Melodie" and z.get("ok")][0]
pruef(zm["wert"]().endswith("offen"), "am Anfang offen")
zm["ok"]()
pruef(app.liste is not None and zm["wert"]() == "+ gut" and geschmack.laden()["track"]["melodie"].get(f"Psytrance/{lead}") == 1.0, f"ein Tipp: Melodie gut (Psytrance/{lead}) – die Karte bleibt offen")
zm["ok"]()
pruef(zm["wert"]() == "− schlecht" and geschmack.laden()["track"]["melodie"].get(f"Psytrance/{lead}") == -1.0, "noch ein Tipp: schlecht (die erste Meinung ist zurückgenommen)")
zm["ok"]()
pruef(zm["wert"]().endswith("offen") and f"Psytrance/{lead}" not in geschmack.laden()["track"]["melodie"], "dritter Tipp: wieder offen, nichts bleibt hängen")
zm["dreh"](-1)
pruef(zm["wert"]() == "− schlecht", "drehen nach links: schlecht")
zs = [z for z in app.liste.zeilen if str(z.get("text", "")).startswith("Struktur") and z.get("ok")][0]
zs["ok"]()
zk = [z for z in app.liste.zeilen if str(z.get("text", "")).startswith("Instrumente") and z.get("ok")][0]
punkte_vor = dict(geschmack.laden()["punkte"])
zk["ok"]()
klaenge = [k for k in (app.spur_kennung(t) for t in range(tekk.M.NT)) if k]
pruef(geschmack.laden()["track"]["struktur"].get(f"Psytrance/{form}") == 1.0, f"Struktur gut: Psytrance/{form}")
pruef(bool(klaenge) and all(geschmack.laden()["punkte"].get(k, 0) == punkte_vor.get(k, 0) + 0.5 for k in set(klaenge)), f"Klang gut: die {len(set(klaenge))} Klänge des Wurfs bekommen je einen halben Punkt")
foto("wurfkarte")
app.liste = None
app.wurfkarte()
pruef([z for z in app.liste.zeilen if z.get("text") == "Melodie" and z.get("ok")][0]["wert"]() == "− schlecht", "die Wurfkarte zeigt die Bewertung beim nächsten Öffnen wieder")
app.liste = None
warten(lambda: os.path.exists(geschmack.tagebuch_datei()) and len(open(geschmack.tagebuch_datei(), encoding="utf-8").read().splitlines()) >= 6)
tage = [json.loads(z) for z in open(geschmack.tagebuch_datei(), encoding="utf-8").read().splitlines()]
letzte = [t for t in tage if t["was"].startswith("track melodie")][-1]
profil = tekk.mastering.aktuelles_profil(app)
pruef(letzte["was"] == "track melodie schlecht" and letzte["stil"] == "Psytrance" and letzte["lead"] == lead and letzte["motiv"] == p["melodie"].get("motiv", "")
      and letzte["form"] == form and letzte["mastering"] == profil and letzte["saat"] == 4 and "zitat" in letzte,
      f"Tagebuch: Stil, Lead-Art ({lead}), Motiv ({letzte.get('motiv')}), Zitat, Liedform ({form}), Mastering-Profil ({profil}), Saat")
pruef({t["was"] for t in tage} >= {"track melodie gut", "track melodie schlecht", "track melodie offen", "track struktur gut", "track klang gut"}, "jede Änderung steht im Tagebuch")
# Gewartet wird auf **das, was geprüft wird** – nicht auf „die Datei enthält das Wort track“ und danach 0,3 s. Das Speichern
# läuft gebündelt im Hintergrund: Auf einem ausgelasteten Bau-Rechner stand beim Lesen erst die halbe Datei da, und die Prüfung
# fiel, obwohl nichts kaputt war (Lauf 50971968307).
def _gelesen_da():
    global gelesen
    gelesen = geschmack.laden(neu=True)
    return (gelesen.get("track", {}).get("melodie", {}).get(f"Psytrance/{lead}") == -1.0
            and gelesen.get("track", {}).get("struktur", {}).get(f"Psytrance/{form}") == 1.0)


gelesen = {}
pruef(warten(_gelesen_da, 20.0), "geschmack.json im Daten-Ordner: nach dem Neulesen ist alles da")
angelegt = []
_anlegen = bericht.anlegen
bericht.anlegen = lambda daten, art, text, *a, **k: angelegt.append((art, text)) or True
bericht.senden = lambda *a, **k: None
app.geschmack_senden(sofort=True)
bericht.anlegen = _anlegen
pruef(len(angelegt) == 1 and angelegt[0][0] == "bewertungen" and '"track"' in angelegt[0][1] and "track melodie schlecht" in angelegt[0][1] and "FAVORIT" in angelegt[0][1],
      "der Bewertungs-Bericht (derselbe Weg wie die Übergangs-Bewertung) enthält Track-Bewertungen und Favoriten")
app.wuerfeln("Psytrance")
pruef(app.track_urteil("melodie") == 0, "ein neuer Wurf beginnt unbewertet")

print("5. Würfel-Gewichtung")
SAATEN = range(300, 460)


def zaehlen(stil="Psytrance"):
    leads, formen, kern = collections.Counter(), collections.Counter(), []
    for s in SAATEN:
        q = generator.erzeugen(stil, saat=s)
        leads[(q.get("melodie") or {}).get("art")] += 1
        formen[q.get("form")] += 1
        kern.append(((q.get("melodie") or {}).get("art"), q.get("form"), q["grundton"], q["skala"], q["g"]["bpm"]))
    return leads, formen, kern


geschmack._stand = None
try:
    os.remove(os.path.join(TMP, "geschmack.json"))
except OSError:
    pass
geschmack.laden(neu=True)
geschmack.EINFLUSS = True
leads0, formen0, kern0 = zaehlen()
oft_lead, oft_form = leads0.most_common(1)[0][0], formen0.most_common(1)[0][0]
selten_lead = [a for a, _ in leads0.most_common() if a][-2]
m = {"stil": "Psytrance", "lead": oft_lead, "form": oft_form, "mastering": "x"}
geschmack.track("melodie", m, -1)
geschmack.track("struktur", m, -1)
pruef(zaehlen()[2] == kern0, "einmal schlecht ändert den Würfel nicht (erst mehrfach)")
pruef(geschmack.track_gewicht("melodie", "Psytrance", oft_lead) == 1.0, "… Faktor 1")
for _ in range(2):
    geschmack.track("melodie", m, -1)
    geschmack.track("struktur", m, -1)
g_lead = geschmack.track_gewicht("melodie", "Psytrance", oft_lead)
leads1, formen1, kern1 = zaehlen()
pruef(g_lead < 0.5 and leads1[oft_lead] < 0.7 * leads0[oft_lead] and leads1[oft_lead] > 0,
      f"dreimal schlecht: Lead-Art „{oft_lead}“ in Psytrance kommt seltener ({leads0[oft_lead]} → {leads1[oft_lead]} von {len(SAATEN)}), aber nicht nie")
pruef(formen1[oft_form] < 0.7 * formen0[oft_form], f"Liedform „{oft_form}“ ebenso ({formen0[oft_form]} → {formen1[oft_form]})")
andere = zaehlen("Techno")[0]
geschmack.EINFLUSS = False
pruef(zaehlen()[2] == kern0, "Schalter „Bewertungen beeinflussen den Würfel“ aus: der Würfel rollt genau wie ohne Bewertungen")
geschmack.EINFLUSS = True
geschmack._stand = None
try:
    os.remove(os.path.join(TMP, "geschmack.json"))
except OSError:
    pass
time.sleep(0.3)
try:
    os.remove(os.path.join(TMP, "geschmack.json"))
except OSError:
    pass
geschmack.laden(neu=True)
pruef(zaehlen("Techno")[0] == andere, "andere Stile sind nicht betroffen (die Bewertung gilt je Stil)")
pruef(zaehlen()[2] == kern0, "ohne Bewertungen: derselbe Würfel wie vorher")
m2 = {"stil": "Psytrance", "lead": selten_lead, "form": "", "mastering": ""}
for _ in range(4):
    geschmack.track("melodie", m2, 1)
leads2 = zaehlen()[0]
g2 = geschmack.track_gewicht("melodie", "Psytrance", selten_lead)
# (ab 1.59 hat jeder Stil mehr Lead-Arten mit flacheren Gewichten – die Zahl je Art ist kleiner und streut darum stärker;
#  entscheidend ist der Faktor, der bei ×1,5 gedeckelt bleibt)
pruef(1.0 < g2 <= 1.5 and leads2[selten_lead] >= leads0[selten_lead] and leads2[selten_lead] <= 3 * leads0[selten_lead] + 3,
      f"viermal gut: „{selten_lead}“ kommt leicht öfter ({leads0[selten_lead]} → {leads2[selten_lead]}, Faktor {g2:.2f}) – dezent")
app.menue_alles()
schalter_zeile = [z for z in app.liste.zeilen if str(z.get("text", "")).startswith("Bewertungen beeinflussen den Würfel")]
pruef(len(schalter_zeile) == 1 and schalter_zeile[0]["wert"]() == "an" and app.e["wuerfel_bewertungen"] is True, "Menü: „Bewertungen beeinflussen den Würfel“ – Standard an")
schalter_zeile[0]["dreh"](1)
pruef(geschmack.EINFLUSS is False and schalter_zeile[0]["wert"]() == "aus", "ausschalten wirkt sofort")
schalter_zeile[0]["dreh"](1)
pruef(geschmack.EINFLUSS is True, "… und wieder an")
app.liste = None
geschmack._stand = None
geschmack.laden(neu=True)

print("6. Zufall")
rnd = random.Random(31)
ausnahmen = 0
app.buehne_zeigen()
for i in range(500):
    try:
        w = rnd.random()
        if w < 0.2:
            zl = pad_zonen()
            if zl:
                o = rnd.choice(zl)[0].center
                app.zonen.druck(o)
                if rnd.random() < 0.5 and getattr(app, "_pad_halt", None):
                    app._pad_halt[1] -= 2.5
                runde()
                app.zonen.los(o)
        elif w < 0.35:
            app.pad_bewerten(rnd.randrange(8))
        elif w < 0.55 and app.liste is not None:
            app.liste.nav(rnd.choice(["hoch", "runter", "ok", "ok", "links", "rechts", "zurueck"]))
        elif w < 0.65:
            app.wurfkarte()
        elif w < 0.72:
            app.track_bewerten(rnd.choice(["klang", "melodie", "struktur"]), rnd.choice([None, 1, -1]))
        elif w < 0.8:
            app.liste = None
            app.wuerfeln(rnd.choice(generator.STIL_NAMEN))
        elif w < 0.88:
            namen = app.pad_bank_namen()
            app.e["pad_bank"] = rnd.choice(namen)
            app.pads_laden()
        elif w < 0.93:
            app.pad_ausgeblendet_liste()
        elif w < 0.97:
            kats = app.pad_kategorien()
            app.pad_kategorie_tipp(rnd.choice(kats)[0])
        else:
            t = rnd.choice(["BACK", "SEL", "UP", "DOWN", "REC", "PAD", "ZS3"])
            ST.taste(app, t, True)
            ST.taste(app, t, False)
        runde()
        bel = app.pad_belegung()
        if len(bel) != 8 or app.pad_bank() not in app.pad_bank_namen() + list(pads.BAENKE):
            pruef(False, f"Zufall Schritt {i}: Bank ungültig ({app.pad_bank()}, {len(bel)} Pads)")
            break
        if app.rec or app.mitschnitt or getattr(app, "mikro_an", False):
            pruef(False, f"Zufall Schritt {i}: eine Aufnahme läuft")
            break
    except Exception as e:
        ausnahmen += 1
        import traceback
        traceback.print_exc()
        print("    Ausnahme:", repr(e))
pruef(ausnahmen == 0, f"Zufall: keine Ausnahme ({ausnahmen})")

print()
if fehler:
    print(f"{len(fehler)} Fehler:")
    for f in fehler:
        print("  -", f)
    sys.exit(1)
print("Alles in Ordnung.")
pygame.quit()
os._exit(0)
