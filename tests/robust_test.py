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


def unsinn():
    """ein Stück Unsinn – immer eine eigene Kopie. Die Liste enthält Listen und Verzeichnisse; würde dasselbe Objekt an zwei
    Stellen des Baums landen, könnte das Verbiegen daraus einen Ring bauen (es steigt ja in Listen und Verzeichnisse hinab),
    und json.dump bricht dann mit „Circular reference detected“ ab – ein Fall, den es als Datei nie gibt."""
    return copy.deepcopy(r.choice(UNSINN))


def verbiegen(o):
    """eine zufällige Stelle im Baum durch Unsinn ersetzen"""
    if isinstance(o, dict) and o:
        s_ = r.choice(list(o))
        if r.random() < 0.35 or not isinstance(o[s_], (dict, list)) or not o[s_]:
            o[s_] = unsinn()
        else:
            verbiegen(o[s_])
    elif isinstance(o, list) and o:
        i_ = r.randrange(len(o))
        if r.random() < 0.35 or not isinstance(o[i_], (dict, list)) or not o[i_]:
            o[i_] = unsinn()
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
    app.menue_alles()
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
        app.menue_alles()
        app.halt = "ALT"
        b0 = app.bilder
        wurf["n"] = 1
        ergebnis["weiter"] = warten_bis(lambda: app.bilder > b0 + 10 and getattr(app, "fehler_abgefangen", 0) == 1, 10)
        ergebnis["zu"] = app.liste is None and app.halt is None
        ergebnis["meldung"] = "abgefangen" in app.toast[0]
        time.sleep(0.3)
        b1 = app.bilder                                         # ein Würfel-Übergang, dessen Schritt bei jedem Bild scheitert:
        echt_schritt = tekk.wechsel.schritt                     # er wird abgebrochen (sonst käme der Fehler dreimal → Ende der Musik)

        def schritt_kaputt(a_):
            raise KeyError("absichtlicher Fehler im Übergang")
        tekk.wechsel.schritt = schritt_kaputt
        app.wue = {"art": "schicht", "ende": 4}
        ergebnis["uebergang"] = warten_bis(lambda: app.wue is None and app.bilder > b1 + 8 and getattr(app, "fehler_abgefangen", 0) == 2, 10)
        tekk.wechsel.schritt = echt_schritt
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
pruef(ergebnis.get("uebergang"), "ein Würfel-Übergang, der bei jedem Bild scheitert, wird abgebrochen – ein Fehler, nicht drei (die Oberfläche läuft weiter)")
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
app.menue_alles()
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

print("Bewertungs-Tagebuch: Reihenfolge")
import geschmack  # noqa: E402
try:
    os.remove(geschmack.tagebuch_datei())
except OSError:
    pass
probe_p = PR.werk("Hüpfburg")
for i in range(60):                                             # sechzig Bewertungen so schnell es geht (gut → schlecht → offen …)
    geschmack.notieren(f"probe {i}", probe_p)


def tagebuch_zeilen():
    try:
        with open(geschmack.tagebuch_datei(), encoding="utf-8") as f:
            return [json.loads(z_)["was"] for z_ in f.read().splitlines() if z_.startswith("{") and '"probe ' in z_]
    except (OSError, ValueError):
        return []


warten_bis(lambda: len(tagebuch_zeilen()) >= 60, 10)
pruef(tagebuch_zeilen() == [f"probe {i}" for i in range(60)],
      "60 Einträge kurz hintereinander stehen in ihrer Reihenfolge im Tagebuch (bis 1.33 je Zeile ein eigener Faden: manchmal vertauscht – daran scheiterte bewertung_test)")

print("Update: nach jedem Update aufräumen (gemeinsame Bibliothek ab ZynSimple 11.72)")
import zg as _zg  # noqa: E402
_zg_update_echt = getattr(_zg, "update", None)
try:
    # ohne die neue Bibliothek: genau das alte Verhalten
    class _AlteBib:                                            # (wie bis ZynSimple 11.65: kein auto_aufraeumen_nebenher, kein platz_schaffen)
        App = getattr(_zg_update_echt, "App", object)
    _zg.update = _AlteBib
    pruef(aktualisieren.nach_update_aufraeumen() is False, "ohne die neue Bibliothek: es wird nichts angestoßen (altes Verhalten)")
    try:
        aktualisieren.platz_machen(TMP, 10 ** 15)
        _fehlt = "kein Fehler"
    except RuntimeError as e_:
        _fehlt = str(e_)
    pruef("Zu wenig Platz" in _fehlt, f"… und zu wenig Platz wird wie bisher nur gemeldet: {_fehlt[:60]}")
    # mit der neuen Bibliothek: beides wird angestoßen, mit Namen und App
    gerufen = []

    class _NeueBib:
        App = getattr(_zg_update_echt, "App", object)

        @staticmethod
        def auto_aufraeumen_nebenher(name, app=None, ordner=None, muster=None):
            gerufen.append(("auto", name, app is not None))

        @staticmethod
        def platz_schaffen(ordner, noetig, name, app=None):
            gerufen.append(("platz", ordner, noetig, name, app is not None))
            return True
    _zg.update = _NeueBib
    da_vorher = _zg.da
    _zg.da = True
    pruef(aktualisieren.nach_update_aufraeumen() is True and gerufen and gerufen[0][:2] == ("auto", "Tekk-Maschine") and gerufen[0][2],
          f"mit der Bibliothek: auto_aufraeumen_nebenher(„Tekk-Maschine“, app=…) wird gerufen ({gerufen[:1]})")
    aktualisieren.platz_machen(TMP, 12345)
    pruef(("platz", TMP, 12345, "Tekk-Maschine", True) in gerufen, f"vor dem Entpacken: platz_schaffen(…) statt nur nachsehen ({gerufen[-1:]})")

    class _KaputteBib(_NeueBib):                               # eine Bibliothek, die dabei stolpert, darf kein Update verhindern
        @staticmethod
        def auto_aufraeumen_nebenher(*a, **k):
            raise OSError("geht nicht")

        @staticmethod
        def platz_schaffen(*a, **k):
            raise OSError("geht nicht")
    _zg.update = _KaputteBib
    pruef(aktualisieren.nach_update_aufraeumen() is False, "scheitert das Aufräumen, läuft das Update trotzdem durch")
    aktualisieren.platz_machen(TMP, 1)
    pruef(True, "… und platz_schaffen fällt auf das bloße Nachsehen zurück")
    _zg.da = da_vorher
finally:
    if _zg_update_echt is not None:
        _zg.update = _zg_update_echt
    else:
        try:
            del _zg.update
        except AttributeError:
            pass

print("Update: beschädigte Update-Dateien")
os.makedirs(aktualisieren.CACHE, exist_ok=True)
heil = os.path.join(TMP, "heil.zip")
with zipfile.ZipFile(heil, "w", zipfile.ZIP_DEFLATED) as z_:
    z_.writestr("t/tekk.py", "x = 1\n" * 5000)
    z_.writestr("t/VERSION", "99.9")
    z_.writestr("t/samples/a.wav", os.urandom(100000))
    z_.writestr("t/b.py", "abc" * 30000)
with open(heil, "rb") as f:
    roh_zip = f.read()
kaputt_zip = os.path.join(aktualisieren.CACHE, "tekk-99.9.zip")
ausnahmen, als_kaputt = collections.Counter(), 0
for i in range(400):                                            # (Saat 1: darunter die Verbiegung, die zlib.error wirft)
    b_ = bytearray(roh_zip)
    art_ = r.choice(["kipp", "kurz", "null"])
    if art_ == "kipp":
        for _ in range(r.randint(1, 4)):
            b_[r.randrange(len(b_))] ^= 1 << r.randrange(8)
    elif art_ == "kurz":
        b_ = b_[:r.randrange(len(b_))]
    else:
        a_ = r.randrange(len(b_))
        b_[a_:a_ + 200] = bytes(200)
    with open(kaputt_zip, "wb") as f:
        f.write(b_)
    try:
        als_kaputt += aktualisieren.zip_version(kaputt_zip) is None
        aktualisieren.bestand("99.9")
    except Exception as ex:
        ausnahmen[f"{type(ex).__name__}: {ex}"[:70]] += 1
with open(kaputt_zip, "wb") as f:                               # und die eine, die sicher zlib.error wirft: gültiger Kopf, Inhalt Müll
    k_ = roh_zip.index(b"t/samples/a.wav") + len(b"t/samples/a.wav")
    f.write(roh_zip[:k_] + bytes(60000) + roh_zip[k_ + 60000:])
try:
    v_ = aktualisieren.zip_version(kaputt_zip)
    weg_ = aktualisieren.bestand("99.9")["weg"]
except Exception as ex:
    ausnahmen[f"{type(ex).__name__}: {ex}"[:70]] += 1
    v_, weg_ = "?", []
pruef(not ausnahmen and als_kaputt > 300 and v_ is None and any("beschädigt" in g_ for _, _, g_ in weg_),
      f"401 verbogene Update-Dateien: jede gilt als „beschädigte Datei“ und lässt sich aufräumen, nie eine Ausnahme {dict(ausnahmen) or ''}")
os.remove(kaputt_zip)

print("Oberfläche: der Tasten-Helfer stirbt")
import subprocess  # noqa: E402
app = tekk.App()
runde(app, 2)
helfer = []


def helfer_starten():
    helfer.append(subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"]))
    return helfer[-1]


app._tasten_starten = helfer_starten
app.tasten_proc = subprocess.Popen([sys.executable, "-c", "raise SystemExit(3)"])       # der Helfer ist abgestürzt
app.tasten_proc.wait()
app.led_alt["PLAY"] = (1, 2, 3)
app.tasten_schau = 0.0
runde(app, 2)
pruef(len(helfer) == 1 and app.tasten_proc is helfer[0] and not app.led_alt.get("PLAY") == (1, 2, 3),
      "Tasten-Helfer beendet: er wird neu gestartet, alle Lichter gehen neu hinaus (bis 1.32 blieben Tasten und Regler tot)")
runde(app, 3)
pruef(len(helfer) == 1, "… läuft er, wird nichts doppelt gestartet")
for h_ in helfer:
    h_.kill()
app.tasten_proc = None

print("Oberfläche: „Speichern“, wenn die Karte steht oder voll ist")
app = tekk.App()
runde(app, 2)
echt_fsync = os.fsync
tekk.os.fsync = lambda fd: (time.sleep(2.0), echt_fsync(fd))    # die Karte braucht 2 s je Datei
t0 = time.time()
app.speichern(neu=True)
name1 = app.projekt["datei"]
app.wuerfeln(app.projekt.get("stil", "Tekk"))                   # derselbe Stil: der Name würde derselbe, läge der erste schon auf der Karte … tut er aber nicht
app.speichern(neu=True)
name2 = app.projekt["datei"]
d_ = time.time() - t0
pruef(d_ < 1.0, f"zweimal „Speichern“ bei stehender Karte hält die Oberfläche nicht auf ({d_:.2f} s; die Karte braucht 4 s) – bis 1.32 wartete sie auf jede Datei")
pruef(name1 != name2, f"… und zwei neue Tracks bekommen zwei Namen, auch wenn der erste noch nicht auf der Karte liegt ({name1}, {name2})")
tekk.schreiben_abwarten(15)
tekk.os.fsync = echt_fsync
p1, p2 = (os.path.join(tekk.PROJEKTE, n_ + ".json") for n_ in (name1, name2))
pruef(os.path.exists(p1) and os.path.exists(p2) and M._packen(M.laden(p1)) != M._packen(M.laden(p2)) and M._packen(M.laden(p2)) == M._packen(app.projekt),
      "beide liegen danach vollständig auf der Karte")
echt_open_ = open


def volle_karte(pfad_, *a_, **k_):
    if str(pfad_).endswith(".neu") and a_ and "w" in a_[0]:
        raise OSError(28, "No space left on device")
    return echt_open_(pfad_, *a_, **k_)


tekk.open = volle_karte                                         # (gilt nur im Modul tekk: der Schreib-Faden)
tekk.PR.open = volle_karte
app.toast = ("", 0.0)
app.speichern(neu=True)
tekk.schreiben_abwarten(5)
runde(app, 2)
pruef("Speichern ging nicht" in app.toast[0] and "voll" in app.toast[0], f"Karte voll: die Oberfläche läuft weiter und sagt es: „{app.toast[0]}“")
app.toast = ("", 0.0)
app.klang_speichern()
pruef("Speichern ging nicht" in app.toast[0], f"Klang speichern bei voller Karte: Meldung statt Absturz: „{app.toast[0]}“")
app.stimmung_speichern()
pruef("Speichern ging nicht" in app.toast[0], "Stimmung speichern ebenso")
del tekk.open
del tekk.PR.open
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
