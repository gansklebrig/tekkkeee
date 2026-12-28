#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Radio (ab 1.66) – die Maschine würfelt in groben Abständen von selbst weiter und blendet hinüber.

  1. Der Wechsel kommt zur gesetzten Zeit (und keine Sekunde vorher).
  2. Der nächste Wurf steht lange vorher fertig da – gerechnet wird im Hintergrund, nie beim Umschalten.
  3. „Tonart halten“ hält wirklich: über viele Würfe bleiben Grundton und Leiter gleich. Aus = sie wandert.
  4. Geht beim Würfeln etwas schief, läuft die Musik weiter und beim nächsten Mal wird es neu versucht.
  5. Die Oberfläche blockiert nie: takt() braucht nie länger als ein Bild.
  6. Zufallstest: Tasten und Einstellungen wahllos – das Radio kommt in keine Sackgasse.
  7. Sender: feste da, eigene aus der angekreuzten Auswahl (Namen vergibt die App, keine Tastatur), wiederfindbar.
  8. Bewerten hängt sich in geschmack.py ein (Klänge, Stil + Art, Liedform, Charakter) – kein zweites System."""
import os
import random
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-radio-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock", TM_KEIN_JACK_SUCHEN="1",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand", TM_TON_PID=TMP + "/ton.pid",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1", TM_KEINE_BERICHTE="1",
                  TM_DIN="/dev/null/nichts")
import pygame  # noqa: E402

import ansichten  # noqa: E402
import generator  # noqa: E402
import modell as M  # noqa: E402
import geschmack  # noqa: E402
import radio as RA  # noqa: E402
import steuerung as ST  # noqa: E402
import tekk  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


app = tekk.App()
app.e["radio_min"] = 3
app.e["radio_wann"] = "zeit"


def bild(n=1):
    for _ in range(n):
        app.meldungen()
        app.ereignisse()
        app.schritt_zeit()
        ansichten.zeichnen(app)


def taste(name):
    ST.taste(app, name, True)
    ST.taste(app, name, False)


def warten(bis, sek=25.0, mit_takt=False):
    """Bilder zeichnen, bis etwas eintritt. mit_takt: das Radio darf dabei auch wirklich weiterschalten."""
    t0 = time.monotonic()
    while time.monotonic() - t0 < sek:
        bild()
        if mit_takt:
            RA.takt(app)
        if bis():
            return True
        time.sleep(0.005)
    return False


print("1/8  Zeitgeber")
RA.starten(app, melden=False)
z = RA.zustand(app)
pruef(z["an"] and z["faellig"] > time.monotonic() + 170, "Radio an: der Wechsel steht in 3 Minuten an")
name0 = app.projekt.get("name")
RA.takt(app)
pruef(app.projekt.get("name") == name0, "vor der Zeit wird nicht gewechselt")

print("2/8  Vorbereiten im Hintergrund")
pruef(warten(lambda: z.get("naechster") is not None or not z.get("rechnet"), 60, mit_takt=True), "der Vorlauf-Faden ist durch")
pruef(z.get("naechster") is not None, "der nächste Wurf steht fertig bereit, bevor er dran ist")
pruef(bool(z["naechster"].get("name")) and z["naechster"]["projekt"].get("stil"), "er hat Namen, Stil und ein fertiges Projekt")
t0 = time.monotonic()
RA.takt(app)
pruef(time.monotonic() - t0 < 0.05, "takt() kostet nichts, solange nichts fällig ist")

print("3/8  Der Wechsel kommt zur Zeit")
z["faellig"] = time.monotonic() - 0.01                        # die Uhr vorstellen statt drei Minuten zu warten
vorher = app.projekt.get("saat")
t0 = time.monotonic()
RA.takt(app)
dauer = time.monotonic() - t0
pruef(app.projekt.get("saat") != vorher, "fällig: es wurde auf den vorbereiteten Wurf gewechselt")
pruef(dauer < 0.6, f"… und das Umschalten blockiert die Oberfläche nicht ({dauer * 1000:.0f} ms)")
pruef(z["wuerfe"] == 1 and z["faellig"] > time.monotonic() + 170, "die Uhr läuft für den nächsten Wurf neu")

print("4/8  Tonart halten")
app.e["radio_tonart"] = True
app.e["radio_tempo"] = "halten"
grund0, skala0, bpm0 = app.projekt["grundton"], app.projekt.get("skala"), float(app.projekt["g"]["bpm"])
gleich = True
tempo_gleich = True
for i in range(4):
    z["naechster"] = None
    RA.vorbereiten(app)
    if not warten(lambda: z.get("naechster") is not None, 60):
        break
    z["faellig"] = time.monotonic() - 0.01
    RA.takt(app)
    gleich = gleich and app.projekt["grundton"] == grund0 and app.projekt.get("skala") == skala0
    tempo_gleich = tempo_gleich and abs(float(app.projekt["g"]["bpm"]) - bpm0) < 0.6
pruef(gleich, f"vier Würfe später immer noch {M.NOTEN[grund0]} {skala0}")
pruef(tempo_gleich, f"„Tempo halten“: immer noch {bpm0:.0f} BPM")
app.e["radio_tonart"] = False
app.e["tonart_wandert"] = True
gewandert = False
for _ in range(5):
    warten(lambda: not z.get("rechnet"), 60)
    RA.vorbereiten(app, zwingen=True)
    warten(lambda: z.get("naechster") is not None, 60)
    n_ = z.get("naechster")
    gewandert = gewandert or (n_ is not None and (n_["grundton"] != app.projekt["grundton"] or n_["skala"] != app.projekt.get("skala")))
pruef(gewandert, "ausgeschaltet wandert die Tonart wieder")
app.e["radio_tonart"] = True

print("5/8  Ein Fehler beim Würfeln lässt die Musik weiterlaufen")
echt = generator.erzeugen
warten(lambda: not z.get("rechnet"), 90)                  # (ein noch laufender Vorlauf brächte sonst einen gelungenen Wurf)
app.e["probehoeren"] = "aus"                              # (sonst rechnet ein eigener Prozess – der Fehler hier träfe ihn nicht)
generator.erzeugen = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("Würfel kaputt"))
z["naechster"] = None
z["fehler"] = 0
RA.vorbereiten(app)
warten(lambda: not z.get("rechnet"), 30)
name_jetzt = app.projekt.get("name")
z["faellig"] = time.monotonic() - 0.01
for _ in range(5):
    RA.takt(app)
    bild()
pruef(app.projekt.get("name") == name_jetzt, "der laufende Track spielt einfach weiter")
pruef(z["an"] and z["fehler"] >= 1, "das Radio bleibt an und merkt sich den Fehlschlag")
generator.erzeugen = echt
warten(lambda: not z.get("rechnet"), 30)
z["fehler"] = 0
z["naechster"] = None
RA.vorbereiten(app)
pruef(warten(lambda: z.get("naechster") is not None, 60), "beim nächsten Mal klappt es wieder")
pruef(warten(lambda: z.get("naechster") is not None, 60, mit_takt=True) and z["an"],
      "… und das Radio holt den Rückstand von selbst auf (takt() bereitet immer wieder vor)")

print("6/8  Nie eine Sackgasse")
app.e["radio_wann"] = "kette"
app.e["lied"] = False
z["naechster"] = None
RA.vorbereiten(app)
warten(lambda: z.get("naechster") is not None, 60)
z["kette_runden"] = 0
z["faellig_seit"] = None
z["seit"] = time.monotonic() - 10000.0                       # ohne Lied und ohne Kette: nach doppelter Zeit trotzdem weiter
war = app.projekt.get("saat")
for _ in range(10):
    RA.takt(app)
    bild()
pruef(app.projekt.get("saat") != war, "ohne Lied und ohne Kette hängt „nach dem Ketten-Durchlauf“ nicht fest")
app.e["radio_wann"] = "teil"

print("7/8  Sender")
pruef([x[0] for x in RA.SENDER][:2] == ["alles", "darkpsy"], "Dark Psy · Psycore · Tekk ist ein eigener fester Sender")
for k, name, stile in RA.SENDER:
    pruef(all(s in generator.STIL_NAMEN for s in stile), f"Sender „{name}“ kennt nur Stile, die es gibt")
app.e["radio_eigene"] = []
r = RA.sender_anlegen(app.e, ["Dark Psy", "Psycore"])
pruef(r is not None and r[1] and app.e["radio_sender"] == r[0], f"eigener Sender angelegt: „{r[1] if r else '–'}“ – Namen vergibt die App")
pruef(RA.sender_anlegen(app.e, ["Psycore", "Dark Psy"])[0] == r[0] and len(RA.eigene(app.e)) == 1,
      "dieselbe Auswahl noch einmal legt keinen zweiten Sender an, sondern findet ihn wieder")
pruef(RA.sender_anlegen(app.e, []) is None, "ohne angekreuzte Stile wird nichts angelegt")
app.e["radio_sender"] = r[0]
pruef(sorted(RA.stile_des_senders(app.e, generator.STIL_NAMEN)) == ["Dark Psy", "Psycore"], "aus diesem Sender kommen nur seine Stile")
pruef(all(RA.stil_waehlen(app) in ("Dark Psy", "Psycore") for _ in range(30)), "30 Würfe aus dem Sender bleiben in seinen Stilen")
RA.sender_loeschen(app.e, r[0])
pruef(not RA.eigene(app.e) and app.e["radio_sender"] == "alles", "eigener Sender wieder entfernt")

print("7b   Senderliste im Bild")
app.ansicht, app.mseite = "muster", 5
app.radio_wahl = None
app.radio_sender_liste()
bild()
pruef(app.liste is not None and app.liste.titel == "Radio · Sender", "die Senderliste geht auf und zeichnet sich")
for i, zl in enumerate(app.liste.zeilen):
    pruef(zl.get("farbe") is None or (isinstance(zl["farbe"], tuple) and len(zl["farbe"]) == 3), f"Zeile {i} hat eine gültige Farbe")
app.radio_stil_kreuzen("Dark Psy")
app.radio_stil_kreuzen("Psycore")
bild()
app.radio_sender_anlegen()
bild()
pruef(len(RA.eigene(app.e)) == 1 and app.liste is not None, "aus der Liste heraus einen eigenen Sender angelegt – und sie steht noch")
for zl in list(app.liste.zeilen):                            # jede Zeile einmal auslösen: nichts darf stürzen
    try:
        if zl.get("wert"):
            zl["wert"]()
        if zl.get("ok"):
            zl["ok"]()
            bild()
    except Exception as ex:
        pruef(False, f"Zeile „{zl.get('text')}“ stürzt: {ex!r}")
pruef(True, "jede Zeile der Senderliste einmal ausgelöst, kein Absturz")
app.liste = None
app.e["radio_eigene"] = []
app.e["radio_sender"] = "alles"

print("8/8  Bewerten hängt sich ins Geschmackssystem")
app.e["radio_sender"] = "alles"
p = app.projekt
stil_, ch_, form_ = p.get("stil", ""), p.get("charakter", ""), p.get("form", "")
vorher_ch = geschmack.charakter_gewicht(stil_, ch_)
RA.bewerten(app, True)
pruef(geschmack.charakter_gewicht(stil_, ch_) > vorher_ch, "„gut“: dieser Charakter kommt danach öfter")
pruef(geschmack.track_gewicht("struktur", stil_, form_) >= 1.0, "… und seine Liedform ebenso")
pruef(geschmack.art_gewicht(stil_, p.get("art", "Klassisch")) > 1.0, "… und die Verbindung Stil + Würfel-Art")
r = random.Random(7)
for _ in range(6):
    geschmack.charakter_punkt("Tekk", "Prüfling", -1)
pruef(geschmack.charakter_gewicht("Tekk", "Prüfling") < 0.5, "mehrmals „raus“: dieser Charakter kommt deutlich seltener")
pruef(geschmack.charakter_gewicht("Tekk", "Gibt es nicht") == 1.0, "ein unbewerteter Charakter zählt ganz normal")

print("Zufallstest: Tasten und Einstellungen wahllos, das Radio läuft mit")
app.ansicht, app.mseite = "muster", 5
RA.starten(app, melden=False)
app.e["radio_min"] = 3
tasten = ["UP", "DOWN", "LEFT", "RIGHT", "SEL", "BACK", "ZS3", "PLAY", "F1", "MENU", "STOP", "MIXER", "CTRL", "PAD"]
abstuerze = 0
t_max = 0.0
for i in range(260):
    n = r.choice(tasten)
    try:
        ST.taste(app, n, True)
        ST.taste(app, n, False)
        if r.random() < 0.2:
            app.radio_einst(r.choice(["radio_min", "radio_wann", "radio_tonart", "radio_tempo", "radio_nur_gut"]))
        if r.random() < 0.3:
            RA.zustand(app)["faellig"] = time.monotonic() - 0.01
        t0 = time.monotonic()
        RA.takt(app)
        t_max = max(t_max, time.monotonic() - t0)
        bild()
    except Exception as ex:
        abstuerze += 1
        print("    Absturz:", repr(ex))
pruef(abstuerze == 0, "260 wahllose Eingaben mit laufendem Radio – kein Absturz")
pruef(t_max < 0.6, f"takt() blockiert die Oberfläche nie (längster Durchlauf {t_max * 1000:.0f} ms)")
pruef(RA.stand(app)["sender"] and isinstance(RA.stand(app)["wuerfe"], int), "der Stand lässt sich jederzeit ablesen")
RA.ausschalten(app, melden=False)
pruef(not RA.an(app) and app.projekt.get("name"), "Radio aus – der laufende Track bleibt")

app.ansicht, app.mseite = "muster", 5
app.liste = None
app.hilfe = None
app.halt = None
titel, k, regler = ST.karte(app)
pruef(titel == "Radio", "die Tastenkarte kennt die Radio-Ansicht")
for t in ("UP", "DOWN", "LEFT", "RIGHT", "SEL", "BACK"):
    pruef(bool(k.get(t) and k[t][0]), f"{t} ist auf der Radio-Seite belegt")
blau = [t for t, (_, c) in k.items() if c[2] > max(c[0], c[1]) and c[0] < c[2] * 0.5]   # (wie ui_test: Violett ist kein Blau)
pruef(not blau and set(k) == set(ST.ALLE), f"Radio-Seite: jede Taste belegt oder bewusst aus, nirgends Blau ({blau})")
pruef(regler[0][:6] == "Sender" and "Wechsel" in regler[1], f"Regler 1 = Sender, Regler 2 = Abstand ({regler})")

print()
if fehler:
    print(f"{len(fehler)} Fehler:")
    for f in fehler:
        print("  -", f)
    sys.exit(1)
print("Radio-Test: alles in Ordnung.")
pygame.quit()
os._exit(0)
