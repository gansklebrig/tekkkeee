#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Aufnahme starten/stoppen nur nach 5 s Halten – auch per Touch und im Menü (ab 1.19).

Geprüft (ohne Bildschirm, mit der echten Ton-Maschine, stumm):
  • mit Bibliothek nimmt die Tekk-Maschine wirklich zyngemeinsam.tasten.HalteTaste (nicht den eigenen Rückfall);
    mit TM_OHNE_ZG=1 den Rückfall HalteTasteEigen – beides muss dasselbe tun
  • jeder Touch-Knopf, der eine Aufnahme startet/stoppt (Aufn., Mitschnitt in „Mehr“ und im Effekt-Pult, mitschreiben,
    ● Mikro auf jeder Bühne): antippen tut nichts, 4,9 s halten nichts, 5 s halten schaltet, Loslassen danach schaltet nicht
    zurück, zu früh losgelassen nichts, aus dem Knopf gezogen nichts; Balken im Knopf und dasselbe Banner wie bei REC
  • Menü „● Aufnehmen“: SEL kurz nichts, SEL 4,9 s nichts, 5 s schaltet und schließt das Menü; Antippen 5 s halten ebenso;
    Menü zu während des Haltens bricht ab
Aufruf:  python3 tests/aufnahme_halten_test.py [fotos]      (TM_OHNE_ZG=1 → Rückfall ohne Bibliothek)"""
import os
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-halten-")
FOTOS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(TMP, "fotos")
os.makedirs(FOTOS, exist_ok=True)
os.environ["TM_KEIN_JACK_SUCHEN"] = "1"
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480")
os.environ["TM_UPDATE_STAND"] = os.path.join(TMP, "update-stand.json")
os.environ["TM_KEINE_BERICHTE"] = "1"
import pygame  # noqa: E402

import ansichten  # noqa: E402
import gemeinsam as GM  # noqa: E402
import steuerung as ST  # noqa: E402
import zg  # noqa: E402
import tekk  # noqa: E402

fehler = []
OHNE = os.environ.get("TM_OHNE_ZG") == "1"


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


app = tekk.App()


def runde(n=1, pause=0.0):
    for _ in range(n):
        app.meldungen()
        app.ereignisse()
        app.schritt_zeit()
        ansichten.zeichnen(app)
        pygame.display.flip()
        if pause:
            time.sleep(pause)


def foto(name):
    pygame.image.save(app.s, os.path.join(FOTOS, name + ".png"))


t0 = time.time()
while not (app.ton.bereit and app.werk[0] >= 1.0) and time.time() - t0 < 60:
    runde(1, 0.05)
pruef(app.ton.bereit, "Ton-Maschine läuft")

print("Welche Halte-Klasse?")
k = GM.halte_klasse()
if OHNE:
    pruef(not zg.da and k is GM.HalteTasteEigen, "ohne Bibliothek: der eigene Rückfall HalteTasteEigen")
else:
    pruef(zg.da and getattr(zg.tasten, "HAT_HALTETASTE", False), "Bibliothek geladen und kennt HalteTaste")
    pruef(k is zg.tasten.HalteTaste, f"mit Bibliothek wird zyngemeinsam.tasten.HalteTaste genommen (ist: {k.__module__}.{k.__name__})")
for K in {k, GM.HalteTasteEigen}:
    n = []
    h = K("REC", 5.0, lambda: n.append(1))
    h.druck(100.0)
    GM.ausloesen(h, 104.9)
    a = len(n)
    GM.ausloesen(h, 105.0)
    GM.ausloesen(h, 106.0)
    pruef(a == 0 and len(n) == 1, f"{K.__name__}: 4,9 s nichts, 5 s genau einmal")

ZUSTAND = {"aufnahme": lambda: app.rec, "mitschnitt": lambda: app.mitschnitt, "mikro": lambda: app.mikro_an,
           "mitschreiben": lambda: app.mitschreiben}


def halte_zonen():
    """alle Touch-Flächen des aktuellen Bildes, die eine Aufnahme halten → {was: rect}"""
    runde()
    gefunden = {}
    for z in list(app.zonen.liste):
        down = z[1]
        if down is None or "halte_zone" not in getattr(down, "__qualname__", ""):
            continue
        app.zonen.druck(z[0].center, "probe")
        rh = app.rec_halt
        app.zonen.finger.pop("probe", None)
        if rh is not None:
            gefunden[rh["was"]] = pygame.Rect(z[0])
        ST.rec_halten_ab(app)
    return gefunden


def halten(rect, sek, loslassen=True):
    """Finger auf den Knopf, sek Sekunden halten (simulierte Uhr), dann los"""
    app.zonen.druck(rect.center, "f")
    rh = app.rec_halt
    seit = rh["k"].seit if rh is not None else 0.0
    if rh is not None:
        ST.rec_halten_takt(app, seit + sek)
    if loslassen:
        app.zonen.los(rect.center, "f")
    return seit


def knopf_pruefen(was, rect, name):
    z = ZUSTAND[was]
    vor = z()
    runde()
    app.zonen.druck(rect.center, "f")
    app.zonen.los(rect.center, "f")
    runde()
    pruef(z() == vor, f"{name}: antippen startet keine Aufnahme")
    app.zonen.druck(rect.center, "f")
    rh = app.rec_halt
    pruef(rh is not None and rh["was"] == was and rh["taste"] is None, f"{name}: Finger drauf = Halten beginnt")
    t = rh["k"].seit
    ST.rec_halten_takt(app, t + 2.2)
    txt = ST.rec_halten_text(app, t + 2.2)
    rh["k"].seit -= 2.2                                          # (für Bild und Licht: so, als wären 2,2 s vergangen)
    runde()
    f = ST.halte_fortschritt(app, rect)
    led = ST.karte(app)[1].get("REC", ("", (0, 0, 0)))[1]
    foto(f"halten-{was}")
    pruef(txt is not None and txt[0].startswith("weiter halten → ") and txt[0].endswith("(3 s)"),
          f"{name}: Banner wie bei REC – „{txt[0] if txt else ''}“")
    pruef(f is not None and 0.3 < f < 0.6, f"{name}: Fortschrittsbalken im Knopf ({f})")
    pruef(led[0] > led[1] and led[0] > led[2] and led[2] <= led[0] // 2, f"{name}: REC-Licht füllt sich rot ({led}), nie blau")
    t = app.rec_halt["k"].seit
    ST.rec_halten_takt(app, t + 4.9)
    pruef(z() == vor and app.rec_halt is not None, f"{name}: 4,9 s gehalten – noch nichts")
    ST.rec_halten_takt(app, t + 5.0)
    pruef(z() != vor and app.rec_halt is None, f"{name}: 5 s gehalten – geschaltet")
    app.zonen.los(rect.center, "f")
    runde()
    pruef(z() != vor, f"{name}: Loslassen danach schaltet nicht zurück")
    # zu früh losgelassen
    seit = halten(rect, 3.0)
    ST.rec_halten_takt(app, seit + 9.0)
    pruef(z() != vor and app.rec_halt is None, f"{name}: nach 3 s losgelassen – nichts passiert")
    # weggezogen
    app.zonen.druck(rect.center, "f")
    seit = app.rec_halt["k"].seit if app.rec_halt else 0.0
    app.zonen.zieh((rect.centerx, rect.bottom + tekk.S(40)), "f")
    pruef(app.rec_halt is None, f"{name}: aus dem Knopf gezogen – Halten abgebrochen")
    ST.rec_halten_takt(app, seit + 9.0)
    app.zonen.los((rect.centerx, rect.bottom + tekk.S(40)), "f")
    pruef(z() != vor, f"{name}: weggezogen und gewartet – nichts passiert")
    # eine Taste während des Haltens bricht ab
    app.zonen.druck(rect.center, "f")
    app.taste("UP", True)
    app.taste("UP", False)
    pruef(app.rec_halt is None, f"{name}: eine Taste während des Haltens bricht ab")
    app.zonen.los(rect.center, "f")
    # zurück: nochmal 5 s
    halten(rect, 5.0)
    runde()
    pruef(z() == vor, f"{name}: nochmal 5 s halten = wieder aus")


def seite(ansicht, mseite=0):
    app.liste, app.hilfe = None, False
    app.ansicht = ansicht
    app.mseite = mseite
    runde()


print("Touch-Knöpfe")
seite("raster")
z = halte_zonen()
pruef("aufnahme" in z, "„Aufn.“ unten rechts hält (5 s)")
if "aufnahme" in z:
    knopf_pruefen("aufnahme", z["aufnahme"], "Aufn.")
seite("muster", 1)
z = halte_zonen()
pruef("mitschreiben" in z, "Lied: „mitschreiben“ hält (5 s)")
if "mitschreiben" in z:
    knopf_pruefen("mitschreiben", z["mitschreiben"], "Lied · mitschreiben")
for ms, name in ((2, "Mehr"), (3, "Effekt-Pult")):
    seite("muster", ms)
    z = halte_zonen()
    pruef("mitschnitt" in z, f"{name}: „Mitschnitt“ hält (5 s)")
    if "mitschnitt" in z:
        knopf_pruefen("mitschnitt", z["mitschnitt"], f"{name} · Mitschnitt")
for lay, _ in app.BUEHNEN_LAYOUTS:
    app.e["buehne_layout"] = lay
    seite("muster", 4)
    z = halte_zonen()
    pruef("mikro" in z, f"Bühne ({lay}): „● Mikro“ hält (5 s)")
    if "mikro" in z:
        knopf_pruefen("mikro", z["mikro"], f"Bühne {lay} · ● Mikro")
app.e["buehne_layout"] = "klassisch"
# kein Touch-Knopf schaltet eine Aufnahme mehr direkt: jeder Tipp auf jede Fläche jeder Seite lässt alles aus
seite("raster")
for ans in ("raster", "klang", "mischer", "muster"):
    for ms in (range(5) if ans == "muster" else (0,)):
        seite(ans, ms)
        vor = {w: f() for w, f in ZUSTAND.items()}
        for zz in list(app.zonen.liste):
            if zz[1] is not None and "halte_zone" in getattr(zz[1], "__qualname__", ""):
                continue
            if zz[4] is None or zz[0].w >= app.b - 2:
                continue
            if app.liste is not None or app.ansicht != ans:
                break
            try:
                zz[4](zz[0].center)
            except Exception:
                pass
            if {w: f() for w, f in ZUSTAND.items()} != vor:
                fehler.append(f"Tipp auf {zz[0]} in {ans}/{ms} schaltet eine Aufnahme direkt")
                break
        app.liste = None
pruef(not [f for f in fehler if "schaltet eine Aufnahme direkt" in f], "kein einfacher Tipp irgendwo startet oder stoppt eine Aufnahme")

print("Menü")


def menue_zeile():
    app.menue_alles()
    for i, zz in enumerate(app.liste.zeilen):
        if isinstance(zz, dict) and zz.get("halten") == "mikro":
            app.liste.wahl = i
            return zz
    return None


vor = app.mikro_an
zz = menue_zeile()
pruef(zz is not None and "5 s" in zz["wert"](), "Menü: „● Aufnehmen“ steht da, mit „5 s halten“")
app.taste("SEL", True)
app.taste("SEL", False)
runde()
pruef(app.mikro_an == vor and app.liste is not None, "Menü: SEL kurz – nichts")
app.taste("SEL", True)
rh = app.rec_halt
pruef(rh is not None and rh["taste"] == "SEL", "Menü: SEL gehalten = Halten beginnt")
ST.rec_halten_takt(app, rh["k"].seit + 2.2)
rh["k"].seit -= 2.2
runde()
foto("halten-menue")
led = ST.karte(app)[1].get("SEL", ("", (0, 0, 0)))
pruef("weiter halten" in led[0] and led[1][0] > led[1][2], f"Menü: SEL zeigt den Fortschritt rot ({led})")
ST.rec_halten_takt(app, rh["k"].seit + 4.9)
pruef(app.mikro_an == vor, "Menü: SEL 4,9 s – nichts")
ST.rec_halten_takt(app, rh["k"].seit + 5.0)
app.taste("SEL", False)
pruef(app.mikro_an != vor and app.liste is None, "Menü: SEL 5 s – Aufnahme geschaltet, Menü zu")
zz = menue_zeile()
app.taste("SEL", True)
seit = app.rec_halt["k"].seit
app.taste("SEL", False)
ST.rec_halten_takt(app, seit + 9.0)
pruef(app.mikro_an != vor and app.rec_halt is None, "Menü: SEL zu früh losgelassen – nichts")
app.taste("SEL", True)
seit = app.rec_halt["k"].seit
app.liste = None                                                # Menü zu (z. B. aus einem anderen Weg)
ST.rec_halten_takt(app, seit + 9.0)
app.taste("SEL", False)
pruef(app.mikro_an != vor, "Menü zu während des Haltens – nichts")
zz = menue_zeile()
app.taste("DREH1", True)
rh = app.rec_halt
pruef(rh is not None and rh["taste"] == "DREH1", "Menü: Regler drücken und halten zählt wie SEL")
app.taste("DREH1", False)
pruef(app.rec_halt is None, "Menü: Regler losgelassen – abgebrochen")
app.liste.nav("ok")
pruef(app.mikro_an != vor, "Menü: nav(ok) allein schaltet keine Aufnahme")
runde()
zeile = None
for zz2 in app.zonen.liste:
    if zz2[1] is not None and "halte_zone" in getattr(zz2[1], "__qualname__", ""):
        zeile = pygame.Rect(zz2[0])
pruef(zeile is not None, "Menü: die Zeile ist eine Halte-Fläche (Antippen halten)")
if zeile is not None:
    app.zonen.druck(zeile.center, "f")
    app.zonen.los(zeile.center, "f")
    pruef(app.mikro_an != vor, "Menü: kurz antippen – nichts")
    app.zonen.druck(zeile.center, "f")
    rh = app.rec_halt
    ST.rec_halten_takt(app, rh["k"].seit + 4.9)
    pruef(app.mikro_an != vor, "Menü: 4,9 s angetippt gehalten – nichts")
    ST.rec_halten_takt(app, rh["k"].seit + 5.0)
    app.zonen.los(zeile.center, "f")
    pruef(app.mikro_an == vor and app.liste is None, "Menü: 5 s angetippt gehalten – Aufnahme fertig, Menü zu")
    zz = menue_zeile()
    runde()
    app.zonen.druck(zeile.center, "f")
    app.zonen.zieh((zeile.centerx, zeile.bottom + tekk.S(60)), "f")
    pruef(app.rec_halt is None, "Menü: Finger weggezogen (Blättern) – abgebrochen")
    app.zonen.los((zeile.centerx, zeile.bottom + tekk.S(60)), "f")
app.liste = None

runde()
app.laeuft = False
print()
if fehler:
    print(f"{len(fehler)} Fehler:")
    for f in fehler:
        print("  ✗ " + f)
    sys.exit(1)
print("Alles gut – Aufnahme nur nach 5 s Halten, auch per Touch und im Menü." + (" (Rückfall ohne Bibliothek)" if OHNE else ""))
os._exit(0)
