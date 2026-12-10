#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fehlermöglichkeiten (ab 1.31) – was auf der Bühne schiefgehen kann, wird hier absichtlich herbeigeführt:

  Ton-Maschine   Karte voll während des Mitschnitts · Karte steht und die Schlange ist voll · ein Befehl mit unpassenden
                 Werten im Ton-Faden · Mikro-Aufnahme lässt sich nicht speichern
  Projekte       beschädigte Projekt-Dateien (tausende zufällig verbogene): Laden meldet einen Fehler oder liefert ein
                 Projekt, das sich schicken und speichern lässt – nie etwas dazwischen
  Oberfläche     beschädigter letzter Stand, verbogene Einstellungen, Notstart nach zwei missglückten Starts, ein Fehler
                 mitten im Bild (die Musik läuft weiter), Menü liest nie bei jedem Bild die Karte, Aufräumen im Hintergrund,
                 Mitschnitt-Anzeige folgt der Ton-Maschine

    python3 tests/robust_test.py [saat=1]"""
import collections
import copy
import json
import os
import random
import socket
import sys
import tempfile
import threading
import time
import wave
import zipfile

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
sys.path.insert(0, WURZEL)
TMP = tempfile.mkdtemp(prefix="tekk-robust-")
os.environ["TM_KEIN_JACK_SUCHEN"] = "1"
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1",
                  TM_KEINE_BERICHTE="1", TM_TON_EXTERN="1", TM_DIN=TMP + "/gibt-es-nicht", TM_KEIN_DIN="1", TM_KEIN_WAECHTER="1")
SAAT = int(sys.argv[1]) if len(sys.argv) > 1 else 1

import numpy as np  # noqa: E402
import pygame  # noqa: E402

import aktualisieren  # noqa: E402
import ansichten  # noqa: E402
import generator  # noqa: E402
import maschine  # noqa: E402
import modell as M  # noqa: E402
import presets as PR  # noqa: E402
import tekk  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


def warten_bis(bed, sek=5.0):
    ende = time.time() + sek
    while time.time() < ende:
        if bed():
            return True
        time.sleep(0.02)
    return bool(bed())


# =========================================================================================================
print("Ton-Maschine: Mitschnitt, wenn die Karte voll ist oder steht")
m = maschine.Maschine()
m.kern = maschine.Kern(48000)
aus_l, aus_r = np.zeros(256, np.float32), np.zeros(256, np.float32)
echt_schreiben = wave.Wave_write.writeframes


def voll(self, d):
    raise OSError(28, "No space left on device")


wave.Wave_write.writeframes = voll
m.mitschnitt(True)
for _ in range(4300):                                           # mehr Blöcke, als in die Schlange passen (der Schreiber ist längst tot)
    m._lauf(256, None, None, aus_l, aus_r, [])
pruef(m.rec_q is None, "Karte voll: die Ton-Maschine hört von selbst auf mitzuschneiden (Anzeige „läuft“ stimmt nicht mehr → geht aus)")
pruef(any(str(t).startswith("F Mitschnitt abgebrochen") and "voll" in str(t) for t in m.melde_q), "… und sagt es der Oberfläche: „Mitschnitt abgebrochen – die Karte ist voll“")
wave.Wave_write.writeframes = echt_schreiben

# die Karte steht (der Schreiber hängt in einem Schreibaufruf), die Schlange läuft voll, dann „Mitschnitt aus“
frei = threading.Event()


def steht(self, d):
    frei.wait(20)
    return echt_schreiben(self, d)


wave.Wave_write.writeframes = steht
m.mitschnitt(True)
datei = m.rec_datei
for _ in range(4300):
    m._lauf(256, None, None, aus_l, aus_r, [])
pruef(m.rec_q is not None and m.rec_q.full(), "Karte steht: die Schlange des Mitschnitts ist voll (der Ton lief dabei weiter)")
t = threading.Thread(target=lambda: m.mitschnitt(False), daemon=True)
t0 = time.time()
t.start()
t.join(3.0)
pruef(not t.is_alive() and time.time() - t0 < 1.0, f"„Mitschnitt aus“ wartet nie auf die Karte ({time.time() - t0:.2f} s) – bis 1.30 stand danach die ganze Befehls-Schleife der Ton-Maschine")
frei.set()
wave.Wave_write.writeframes = echt_schreiben


def wav_fertig():
    try:
        with wave.open(datei) as w:
            return w.getnframes() > 4000 * 256 * 0.9
    except Exception:
        return False


pruef(warten_bis(wav_fertig, 20), "… und sobald die Karte wieder schreibt, wird die Datei fertig (alles bis zur vollen Schlange ist drin)")

print("Ton-Maschine: Mikro-Aufnahme lässt sich nicht speichern")
echt_open = wave.open


def kein_platz(pfad, mode=None):
    if mode == "wb" and "mikro" in str(pfad):
        raise OSError(28, "No space left on device")
    return echt_open(pfad, mode)


wave.open = kein_platz
m.melde_q.clear()
m.mikro(True)
ein = (np.sin(np.arange(256) * 0.1) * 0.3).astype(np.float32)
for _ in range(50):
    m._lauf(256, ein, ein, aus_l, aus_r, [])
m.mikro(False)
pruef(warten_bis(lambda: any(str(t).startswith("F Aufnahme nicht gespeichert") for t in m.melde_q), 5), "Karte voll: „Aufnahme nicht gespeichert“ statt einer Aufnahme, die spurlos verschwindet")
wave.open = echt_open

print("Ton-Maschine: ein Befehl mit unpassenden Werten im Ton-Faden")
k = m.kern
m._lauf(256, None, None, aus_l, aus_r, [])
k.befehl(k.lib.tm_set_g, M.GI["vol"], 0.8)
k.befehl(k.lib.tm_trigger, "keine Zahl", None, 3.5)             # ctypes wirft
k.befehl(lambda: 1 / 0)
k.befehl(k.lib.tm_set_p, 4, M.PI["typ"], 1.0)
k.befehl(k.lib.tm_trigger, 4, 0, 120)                           # der Synth-Bass danach muss klingen
laut = 0.0
for _ in range(20):
    m._lauf(256, None, None, aus_l, aus_r, [])
    laut = max(laut, float(np.abs(aus_l).max()))
pruef(k.befehl_fehler == 2 and laut > 0.01, f"zwei kaputte Befehle übersprungen, der Block wurde trotzdem gerechnet und die Befehle danach kamen an (Spitze {laut:.2f})")

# =========================================================================================================
print("Projekte: beschädigte Dateien")
r = random.Random(SAAT)
UNSINN = [None, [], {}, "x", "12", -1, 0, 1e12, -1e12, 3.7, True, [1, 2], {"a": 1}, 99999, "", [None], [[]], {"x": None}, float("nan"), float("inf")]


def verbiegen(o):
    """eine zufällige Stelle im Baum durch Unsinn ersetzen"""
    if isinstance(o, dict) and o:
        s_ = r.choice(list(o))
        if r.random() < 0.35 or not isinstance(o[s_], (dict, list)) or not o[s_]:
            o[s_] = r.choice(UNSINN)
        else:
            verbiegen(o[s_])
    elif isinstance(o, list) and o:
        i_ = r.randrange(len(o))
        if r.random() < 0.35 or not isinstance(o[i_], (dict, list)) or not o[i_]:
            o[i_] = r.choice(UNSINN)
        else:
            verbiegen(o[i_])


gute = [M._packen(PR.werk(n)) for n in PR.WERK_NAMEN[:3]] + [M._packen(generator.erzeugen(st, saat=SAAT + i)) for i, st in enumerate(("Tekk", "Dub", "Hi-Tech"))]
pfad = os.path.join(TMP, "verbogen.json")
arten = collections.Counter()
for i in range(1500):
    p = copy.deepcopy(r.choice(gute))
    for _ in range(r.randint(1, 3)):
        verbiegen(p)
    with open(pfad, "w", encoding="utf-8") as f:
        json.dump(p, f) if i % 50 else f.write(r.choice(["", "[]", "null", "3", '"x"', "{", '{"muster": 5}', '{"g": []}', '{"spuren": [1, 2]}']))
    try:
        q = M.laden(pfad)
    except (OSError, ValueError):
        arten["abgelehnt"] += 1
        continue
    except Exception as e:
        arten[f"FALSCHE AUSNAHME {type(e).__name__}: {e}"[:90]] += 1
        continue
    try:
        for _ in M.befehle(q):
            pass
        zurueck = M._entpacken(json.loads(json.dumps(M._packen(q))))
        if M._packen(zurueck) != M._packen(q):
            arten["RUNDLAUF verändert das geladene Projekt"] += 1
        else:
            arten["geladen"] += 1
    except Exception as e:
        arten[f"GELADEN, ABER KAPUTT {type(e).__name__}: {e}"[:90]] += 1
schlimm = {a: n for a, n in arten.items() if a not in ("abgelehnt", "geladen")}
pruef(not schlimm and arten["geladen"] > 300, f"1500 verbogene Projekt-Dateien: {arten['geladen']} geladen und brauchbar, {arten['abgelehnt']} sauber abgelehnt, nichts dazwischen {schlimm or ''}")
for name in PR.WERK_NAMEN[:2]:
    with open(pfad, "w", encoding="utf-8") as f:
        json.dump(M._packen(PR.werk(name)), f)
    pruef(M._packen(M.laden(pfad)) == M._packen(PR.werk(name)), f"heile Datei bleibt, wie sie ist ({name})")

# =========================================================================================================
print("Oberfläche: beschädigter letzter Stand und verbogene Einstellungen")


def runde(app, n=1):
    for _ in range(n):
        app.meldungen()
        app.ereignisse()
        app.schritt_zeit()
        ansichten.zeichnen(app)
        pygame.display.flip()


def durch(app):
    """alle Fenster und Seiten, das ganze Menü, Play, Würfeln, Stop"""
    runde(app, 2)
    for a, _, _ in M.ANSICHTEN:
        app.ansicht = a
        for s_ in range(4):
            app.mseite = s_
            app.kseite = s_ % 3
            app.seite = s_
            runde(app)
    app.ansicht, app.mseite = "raster", 0
    app.menue()
    if app.liste is not None:
        for _ in range(len(app.liste.zeilen) + 2):
            app.taste("DOWN", True)
            app.taste("DOWN", False)
            runde(app)
        app.dreh(0, 1)
    app.liste = None
    app.taste("PLAY", True)
    app.taste("PLAY", False)
    runde(app, 2)
    app.wuerfeln("Tekk")
    runde(app, 2)
    for i_ in range(4):
        app.dreh(i_, 1)
        app.taste(f"DREH{i_ + 1}", True)
        app.taste(f"DREH{i_ + 1}", False)
    app.taste("STOP", True)
    app.taste("STOP", False)
    runde(app)


def zu(app):
    tekk.schreiben_abwarten(5)
    try:
        app.sock.close()
    except OSError:
        pass


with open(tekk.AKTUELL, "w", encoding="utf-8") as f:              # gültiges JSON, aber kein brauchbares Projekt
    json.dump({"name": "Kaputt", "g": {"bpm": "schnell"}, "spuren": [None, 5], "muster": {"a": 1}, "grundton": None, "teile": "x"}, f)
app = tekk.App()
pruef(app.projekt["name"] == "Kaputt" and app.projekt["g"]["bpm"] == M.G_STANDARD["bpm"] and app.projekt["grundton"] == 2 and "teile" not in app.projekt,
      "verbogene Werte im letzten Stand (Tempo „schnell“, Spuren als Zahl …): Unbrauchbares fällt auf den Grundwert, der Rest bleibt")
durch(app)
pruef(True, "… und die Oberfläche läuft damit durch alle Fenster")
zu(app)
with open(tekk.AKTUELL, "w", encoding="utf-8") as f:
    f.write('["gar", "kein", "Projekt"]')
app = tekk.App()
beiseite = os.path.join(TMP, "aktuell.beschaedigt.json")
pruef(app.projekt.get("name") == PR.werk("Hüpfburg").get("name") and os.path.exists(beiseite) and "gar" in open(beiseite).read() and "beschaedigt" in app.toast[0],
      f"unlesbarer letzter Stand: Start mit „Hüpfburg“, die Datei liegt als aktuell.beschaedigt.json da (nichts wird überschrieben), Hinweis im Bild: {app.toast[0][:50]}…")
durch(app)
zu(app)

app = tekk.App()
app.wuerfeln("Dub")
app.regler_weiter(1, 1)
durch(app)
app.einst_speichern()
app.sichern()
zu(app)
with open(tekk.EINST, encoding="utf-8") as f:
    gut_e = json.load(f)
with open(tekk.AKTUELL, encoding="utf-8") as f:
    gut_p = json.load(f)
N_E = 40
abstuerze = collections.Counter()
for i in range(N_E):
    e = copy.deepcopy(gut_e)
    for _ in range(r.randint(1, 3)):
        verbiegen(e)
    with open(tekk.EINST, "w", encoding="utf-8") as f:
        json.dump(e, f) if i else f.write('{"stotter": 3.7, "regler_wahl": {"raster:0": {"a": 1}, "raster:1": "x"}, "midi_kanal": 2.5, "led_hell": NaN}')
    with open(tekk.AKTUELL, "w", encoding="utf-8") as f:
        json.dump(gut_p, f)
    try:
        app = tekk.App()
        durch(app)
        zu(app)
    except Exception as ex:
        import traceback
        tb = traceback.format_exc().strip().splitlines()
        abstuerze[f"{type(ex).__name__}: {ex} @ {tb[-3].strip()}"[:160]] += 1
# Nicht jede denkbare Verbiegung der Einstellungen lässt sich einzeln abfangen – dafür gibt es den Notstart (unten). Die
# häufigen Fälle (Zahlen statt Text, Kommazahl als Nummer, NaN, verbogene Regler-Belegung) müssen aber ohne ihn gehen.
pruef(sum(abstuerze.values()) <= N_E // 10, f"{N_E} verbogene Einstellungs-Dateien: {N_E - sum(abstuerze.values())} starten und laufen durch alle Fenster {dict(abstuerze) or ''}")
with open(tekk.EINST, "w", encoding="utf-8") as f:
    json.dump(gut_e, f)

print("Oberfläche: Notstart nach zwei missglückten Starts")
try:
    os.remove(tekk.START_MARKE)
except OSError:
    pass
pruef(tekk.notstart_pruefen() is None and open(tekk.START_MARKE).read() == "1", "erster Start: Marke 1, nichts wird angefasst")
pruef(tekk.notstart_pruefen() is None and open(tekk.START_MARKE).read() == "2" and os.path.exists(tekk.EINST), "zweiter Start ohne ruhigen Lauf dazwischen: Marke 2")
hinweis = tekk.notstart_pruefen()
pruef(bool(hinweis) and not os.path.exists(tekk.EINST) and not os.path.exists(tekk.AKTUELL) and os.path.exists(tekk.EINST[:-5] + ".beschaedigt.json")
      and open(tekk.START_MARKE).read() == "1", "dritter Start: Einstellungen und letzter Stand beiseitegelegt (nicht gelöscht), Hinweis fürs Bild, Zähler von vorn")
app = tekk.App()
durch(app)
pruef(app.e["stil"] == tekk.STANDARD["stil"], "… die Oberfläche startet danach mit den Grundeinstellungen")
tekk.start_geglueckt()
pruef(warten_bis(lambda: not os.path.exists(tekk.START_MARKE), 5), "läuft die Oberfläche ruhig, verschwindet die Marke")

print("Oberfläche: ein Fehler mitten im Bild – die Musik läuft weiter")
gestartet = []
tekk.losgeloest = lambda cmd: gestartet.append(cmd) or True
echt_zeichnen = ansichten.zeichnen
wurf = {"n": 0, "immer": False}


def kaputt(a):
    if wurf["n"] > 0 or wurf["immer"]:
        wurf["n"] -= 1
        raise RuntimeError("absichtlicher Fehler im Bild")
    return echt_zeichnen(a)


ansichten.zeichnen = kaputt
berichte = []
tekk.bericht.anlegen_spaeter = lambda *a, **k_: berichte.append(a[1])
tekk.bericht.anlegen = lambda *a, **k_: berichte.append(a[1] + " (Ende)")
ergebnis = {}


def ablauf():
    try:
        warten_bis(lambda: app.bilder > 10, 20)
        app.menue()
        app.halt = "ALT"
        b0 = app.bilder
        wurf["n"] = 1
        ergebnis["weiter"] = warten_bis(lambda: app.bilder > b0 + 10 and getattr(app, "fehler_abgefangen", 0) == 1, 10)
        ergebnis["zu"] = app.liste is None and app.halt is None
        ergebnis["meldung"] = "abgefangen" in app.toast[0]
        time.sleep(0.3)
        wurf["immer"] = True                                    # jetzt bei jedem Bild: nach dem dritten Mal ist Schluss (wie bisher)
        time.sleep(3.0)
    finally:
        app.laeuft = False


threading.Thread(target=ablauf, daemon=True).start()
ende_ausnahme = None
try:
    app.lauf()
except RuntimeError as ex:
    ende_ausnahme = ex
ansichten.zeichnen = echt_zeichnen
pruef(ergebnis.get("weiter") and ergebnis.get("zu") and ergebnis.get("meldung"),
      f"ein Fehler in einem Bild: abgefangen, Liste und gehaltene Ebene geschlossen, Meldung im Bild, die Oberfläche läuft weiter {ergebnis}")
pruef("absturz" in berichte, "… ein Fehlerbericht wird angelegt")
pruef(ende_ausnahme is not None and "absturz (Ende)" in berichte, "passiert es bei jedem Bild (dreimal in 20 s), endet die Oberfläche wie bisher mit Bericht – keine Endlos-Schleife")
zu(app)

print("Oberfläche: das Menü liest nie bei jedem Bild die Karte")
os.makedirs(os.path.join(TMP, "updates", "entpackt", "tekk-update-alt"), exist_ok=True)
os.utime(os.path.join(TMP, "updates", "entpackt", "tekk-update-alt"), (1, 1))       # Entpack-Rest eines alten Updates
ALT_ZIP = os.path.join(TMP, "updates", "tekk-0.1.zip")
with zipfile.ZipFile(ALT_ZIP, "w") as z_:                                           # liegengebliebene Update-Datei
    z_.writestr("tekkkeee-stabil/tekk.py", "x")
    z_.writestr("tekkkeee-stabil/VERSION", "0.1")
    z_.writestr("tekkkeee-stabil/samples/gross.wav", os.urandom(3_000_000))
app = tekk.App()
runde(app, 3)
app.menue()
zeilen = app.liste.zeilen
haupt, an, funde = threading.get_ident(), [False], collections.Counter()
ERLAUBT = ("geraete.json", "/zustand", "/zg/", "/dev/shm/", "/sys/class/net", "/proc/", "/dev/null", "auftritt", "dauertest", "/run/", "midi-weg", "midiweg", "tasten-grund")


def lauscher(ereignis, args):
    if not an[0] or threading.get_ident() != haupt:
        return
    if ereignis in ("open", "os.listdir", "os.scandir", "os.mkdir", "glob.glob", "subprocess.Popen", "os.remove", "shutil.rmtree"):
        ziel = str(args[0]) if args else ""
        if any(w in ziel for w in ERLAUBT):
            return
        funde[f"{ereignis} {ziel.replace(TMP, '<daten>')[:60]}"] += 1


sys.addaudithook(lauscher)
for i in range(len(zeilen)):
    app.liste.wahl = i
    runde(app)                                                  # (erstes Bild an dieser Stelle: Werte dürfen im Hintergrund losrechnen)
time.sleep(0.5)
an[0] = True
for i in range(len(zeilen)):
    app.liste.wahl = i
    runde(app, 2)
an[0] = False
pruef(not funde, f"{len(zeilen)} Menü-Zeilen, je zwei Bilder: kein Datei-Zugriff im Faden der Oberfläche {dict(funde) or ''}")
zeile = [z_ for z_ in zeilen if z_.get("text", "").startswith("Alte Update-Dateien")][0]
pruef(warten_bis(lambda: "2 Dinge" in zeile["wert"](), 8), f"die Zeile „Alte Update-Dateien aufräumen“ zeigt den Stand trotzdem (aus dem Hintergrund): {zeile['wert']()}")
echt_aufr = aktualisieren.aufraeumen


def langsam(weg):
    time.sleep(1.5)                                             # so lange braucht das Löschen von 150 MB auf einer müden Karte leicht
    return echt_aufr(weg)


aktualisieren.aufraeumen = langsam
t0 = time.time()
zeile["ok"]()
pruef(time.time() - t0 < 0.3, f"Aufräumen antippen kehrt sofort zurück ({time.time() - t0:.2f} s) – gelöscht wird im Hintergrund")
pruef(warten_bis(lambda: "freigegeben" in app.toast[0], 8) and not os.path.exists(ALT_ZIP),
      f"… die liegengebliebene Update-Datei ist weg, Meldung: {app.toast[0]}")
aktualisieren.aufraeumen = echt_aufr
app.liste = None
zu(app)

print("Oberfläche: Mitschnitt-Anzeige folgt der Ton-Maschine")
# eine Attrappe statt der Ton-Maschine: Zustand im gemeinsamen Speicher, ein Socket, der die Befehle schluckt
attrappe = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
try:
    os.remove(TMP + "/ton.sock")
except OSError:
    pass
attrappe.bind(TMP + "/ton.sock")
attrappe.setblocking(False)
stand = {"zaehler": 0, "nimmt_auf": 0}


def zustand_schreiben():
    stand["zaehler"] += 1
    with open(TMP + "/zustand.neu", "wb") as f:
        f.write(maschine.ZUSTAND.pack(*([0.0] * 64), stand["zaehler"], 48000, 0, 0.1, 2, stand["nimmt_auf"], 256))
    os.replace(TMP + "/zustand.neu", TMP + "/zustand")


def befehle_holen():
    raus = []
    while True:
        try:
            raus.append(json.loads(attrappe.recv(65536).decode()))
        except (BlockingIOError, OSError):
            return raus


def takt(app, n=1):
    """n Bilder; dabei holt die Attrappe alles ab, was die Oberfläche schickt (ein Projekt sind hunderte Befehle) → Befehle"""
    raus = []
    for i_ in range(400):
        zustand_schreiben()
        app.ton.zu()                                            # (die Datei wurde ersetzt: neu öffnen)
        runde(app)
        raus += befehle_holen()
        if i_ >= n - 1 and not app.ton.wartend:
            break
    return raus + befehle_holen()


app = tekk.App()
takt(app, 5)
pruef(app.ton.bereit and app.z is not None and not app.ton.wartend, "Attrappe: die Oberfläche hält sie für die Ton-Maschine und hat ihr das Projekt geschickt")
app.mitschnitt_setzen(True)
stand["nimmt_auf"] = 1
gekommen = takt(app, 3)
pruef(app.mitschnitt and any(b.get("c") == "mitschnitt" and b.get("an") for b in gekommen), "Mitschnitt an: Befehl geht hinaus, Anzeige „läuft“")
app.mitschnitt_zeit -= 10
takt(app, 3)
pruef(app.mitschnitt, "… und bleibt an, solange die Ton-Maschine aufnimmt")
stand["nimmt_auf"] = 0                                          # Karte voll: die Ton-Maschine hat von selbst aufgehört
app.toast = ("", 0.0)
takt(app, 3)
pruef(not app.mitschnitt and "Mitschnitt" in app.toast[0], f"die Ton-Maschine nimmt nicht mehr auf: Anzeige und REC-Licht gehen aus, Meldung: {app.toast[0]}")
app.mitschnitt_setzen(True)
stand["nimmt_auf"] = 1
takt(app, 3)
app.ton.neu = True                                              # die Ton-Maschine ist mitten im Mitschnitt neu gestartet
gekommen = takt(app, 2)
pruef(app.mitschnitt and any(b.get("c") == "mitschnitt" and b.get("an") for b in gekommen),
      "Ton-Maschine neu gestartet, während der Mitschnitt lief: er wird von selbst wieder eingeschaltet (neue Datei)")
zu(app)
attrappe.close()

print()
if fehler:
    print(f"{len(fehler)} Fehler:", *fehler, sep="\n  ")
    sys.exit(1)
print("Fehlermöglichkeiten: alles in Ordnung")
os._exit(0)                                                     # (Hintergrund-Fäden der Oberflächen nicht abwarten)
