#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""„Probe mitschreiben“ in der Tekk-Maschine (ab 1.36) – gegen die Bibliothek, wie sie am Gerät installiert ist
(tests/zyngemeinsam/aktuell: unveränderte Kopie von ZynSimples gemeinsam/zyngemeinsam, API 2.13):
  • ohne Probe: nichts wird gezählt, nichts geschrieben, kein Ereignis – exakt wie bisher
  • Menü „Takt und MIDI“: die Zeile „Probe mitschreiben“ schaltet denselben gemeinsamen Zustand (Marke fürs ganze Gerät),
    zeigt „läuft seit …“, kein Dialog; im Dauertest gesperrt
  • Oberfläche: Tasten, Regler, Touch, Würfe, Meldungen, abgefangene Fehler, Fenster/Stil/Tonart/Ton stehen in der Mitschrift
  • Ton-Maschine (eigener Prozess, hier: python3 tests/probe_test.py ton <ordner>): Noten je Kanal und Clock an der
    DIN-Buchse, was das Thru hinausgibt, das Ton-Protokoll („MIDI-Eingang wieder verbunden“)
  • der Probe-Bericht hat die Zeile „Tekk: …“ im Klartext
  • nichts davon hält die Oberfläche auf (gemessen), auch wenn der Ordner der Mitschrift nicht beschreibbar ist
  • Rückfall: nur die Ersatzkopie (älter, ohne probe) oder gar keine Bibliothek → keine Zeile, kein Faden, alles wie bisher
    python3 tests/probe_test.py"""
import os
import pty
import subprocess
import sys
import tempfile
import threading
import time

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
sys.path.insert(0, WURZEL)
ROLLE = sys.argv[1] if len(sys.argv) > 1 else "alles"
TMP = sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp(prefix="tekk-probe-")
AKTUELL = os.path.join(HIER, "zyngemeinsam", "aktuell")
os.environ["TM_KEIN_JACK_SUCHEN"] = "1"
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1",
                  TM_KEINE_BERICHTE="1", TM_DIN=TMP + "/gibt-es-nicht", ZG_BOOT_KONFIG=TMP + "/config.txt",
                  ZS_AUFTRITT=TMP + "/auftritt-modus", ZS_DT_MARKE=TMP + "/dauertest.laeuft", ZS_DT_STOPP=TMP + "/dauertest.stopp",
                  ZG_PROBE=TMP + "/zg/probe", ZG_PROBE_HALTER=TMP + "/zg/probe-geraet", ZG_PROBE_WURZEL=TMP + "/wurzel",
                  ZG_MIDI_WEG=TMP + "/zg/midi-weg.json")
os.environ["TM_UPDATE_STAND"] = TMP + "/update-stand.json"
if ROLLE in ("alles", "ton"):
    os.environ["ZG_ZIEL"] = AKTUELL                         # „installierte“ Bibliothek = der Stand von ZynSimple (neuer als die Ersatzkopie)
elif ROLLE == "ersatz":
    os.environ["ZG_ZIEL"] = TMP + "/keine-installierte"     # nur die Ersatzkopie der Tekk-Maschine (kennt probe noch nicht)
elif ROLLE == "ohne":
    os.environ["TM_OHNE_ZG"] = "1"
if not os.path.exists(TMP + "/config.txt"):
    with open(TMP + "/config.txt", "w") as f:
        f.write("dtoverlay=midi-uart0\n")

fehler = []


def pruef(ok, text, mehr=""):
    print(("  ✓ " if ok else "  ✗ ") + text + (f"   [{mehr}]" if mehr and not ok else ""), flush=True)
    if not ok:
        fehler.append(text)


def warten_bis(bed, zeit=6.0):
    ende = time.time() + zeit
    while time.time() < ende and not bed():
        time.sleep(0.02)
    return bool(bed())


def faeden(name):
    return [t for t in threading.enumerate() if t.name == name]


def schnell(probe):
    """Der Mitschreiber schaut im Test alle 0,15 s (am Gerät: 2 s mit Probe, 5 s ohne) und schreibt jede Sekunde die „Minute“."""
    probe.TAKT_AN_S, probe.TAKT_AUS_S, probe.MINUTE_S = 0.15, 0.15, 1.0


# =====================================================================================================================
# Ton-Maschine (eigener Prozess wie am Gerät – je Prozess gibt es EINEN Mitschreiber)
# =====================================================================================================================
def ton():
    import maschine
    import mitschrift
    import zg
    pr = zg.probe
    pruef(pr is not None and zg.herkunft().startswith("installiert"), f"Ton-Maschine: probe aus der installierten Bibliothek ({zg.herkunft()})")
    schnell(pr)
    haupt, neben = pty.openpty()
    maschine.DIN = os.ttyname(neben)
    m = maschine.Maschine()
    m.kern = type("KernAttrappe", (), {"lib": None})()
    m.befehl({"c": "midi", "ein_aus": [], "aus_aus": [], "thru": True, "thru_rein": 0, "thru_raus": 5})
    m._din_pruefen()
    pruef(warten_bis(lambda: (m._din_leser_stand() or True) and m.din_status == "direkt"), "DIN-Buchse offen (Pseudo-Terminal)")
    m.probe_st = mitschrift.ton_anbinden(m)
    pruef(m.probe_st is pr._st and len(faeden("zg-probe")) == 1, "ein Mitschreiber-Faden, der Ton-Rückruf sieht nur den Speicher der Bibliothek")
    mitschrift.ton_anbinden(m)
    pruef(len(faeden("zg-probe")) == 1, "nochmal anbinden startet keinen zweiten Faden")

    def lesen(n, zeit=3.0):
        os.set_blocking(haupt, False)
        d, ende = b"", time.time() + zeit
        while len(d) < n and time.time() < ende:
            try:
                d += os.read(haupt, 512)
            except BlockingIOError:
                time.sleep(0.001)
        return d

    # ---- ohne Probe: nichts gezählt, nichts geschrieben
    os.write(haupt, bytes([0x90, 60, 100, 0x80, 60, 0]))
    raus = lesen(6)
    maschine.notiz("MIDI-Eingang wieder verbunden: Testgerät (ohne Probe)")
    time.sleep(0.5)
    pruef(raus == bytes([0x94, 60, 100, 0x84, 60, 0]), "ohne Probe: das Thru läuft wie immer (Kanal 1 → 5)", raus.hex())
    pruef(not pr._midi["ein"] and not pr._midi["aus"] and not pr._ereignisse and not os.path.isdir(pr.ORDNER),
          "ohne Probe: nichts gezählt, kein Ereignis, kein Ordner, keine Datei")
    # ---- Probe an (wie im Mischpult eingeschaltet)
    pr.starten("Mischpult", warten=True)
    pruef(warten_bis(lambda: m.probe_st["an"]), "Probe im Mischpult eingeschaltet: die Ton-Maschine merkt es von selbst")
    time.sleep(0.4)
    t0 = time.perf_counter()
    for i in range(40):
        os.write(haupt, bytes([0x90, 50 + i % 7, 90]))
        os.write(haupt, bytes([0xF8]))
        os.write(haupt, bytes([0x80, 50 + i % 7, 0]))
    raus = lesen(240)
    dauer = time.perf_counter() - t0
    pruef(len(raus) == 240 and raus[:3] == bytes([0x94, 50, 90]), f"mit Probe: 40 Noten gehen genauso weiter ({dauer * 1000:.0f} ms für alle)", f"{len(raus)} Bytes")
    maschine.notiz("MIDI-Eingang wieder verbunden: Testgerät")
    maschine.notiz("Fehler im Ton-Rückruf: (nachgestellt)")
    z = type("Z", (), {"din": False, "anzeige": "Waldorf Streichfett", "schluessel": "streichfett"})()
    pruef(mitschrift.ziel_name(z) == "usb:waldorf-streichfett" and mitschrift.ziel_name(type("Z", (), {"din": True})()) == "din",
          "Namen der Ausgänge wie im MIDI-Weg („din“, „usb:waldorf-streichfett“)")
    time.sleep(1.6)
    pr.beenden("Mischpult", warten=True)
    pruef(warten_bis(lambda: [x for x in pr.liste() if not x["laeuft"]], 12), "Probe beendet: der Bericht entsteht von selbst")
    text = pr.bericht_text()
    u = pr.bericht() or {}
    zeile = next((x for x in u.get("programme", []) if x["titel"] == "Tekk"), {})
    pruef("[Tekk-Maschine/Ton] schreibt mit" in text, "Verlauf: die Ton-Maschine schreibt unter ihrem Namen mit")
    pruef("[Tekk-Maschine/Ton] MIDI EIN din: 40 Noten · auf Kanal 1" in text and "40 Clock-Meldungen" in text,
          "Verlauf: MIDI-Eingang – 40 Noten auf Kanal 1, Clock gezählt", "\n".join(z_ for z_ in text.splitlines() if "MIDI" in z_)[:400])
    pruef("[Tekk-Maschine/Ton] MIDI AUS → din: 40 Noten · auf Kanal 5" in text, "Verlauf: an DIN weitergegeben – 40 Noten auf Kanal 5")
    pruef("midi: MIDI-Eingang wieder verbunden: Testgerät" in text and "(ohne Probe)" not in text and "fehler: Fehler im Ton-Rückruf" in text,
          "Verlauf: Ton-Protokoll („MIDI-Eingang wieder verbunden“, Fehler) – nur aus der Zeit der Probe")
    pruef("thru_ton = an · rein alle → raus 5" in text and "din_buchse_ton = direkt" in text and "thru_n=" in text,
          "Verlauf: Thru, DIN-Buchse und Zähler der Ton-Maschine")
    pruef("Handpan-Noten kamen an: 40 auf Kanal 1" in zeile.get("satz", "") and "weitergegeben an DIN: 40 Noten" in zeile["satz"]
          and "Clock von „din“: ja" in zeile["satz"] and "1 Fehler" in zeile["satz"] and zeile.get("stufe") == "gelb",
          "Probe-Bericht: Zeile „Tekk: Handpan-Noten kamen an: 40 auf Kanal 1 · Clock … · weitergegeben an DIN: 40 Noten“", str(zeile))
    hp = next((x for x in u.get("glieder", []) if x["titel"] == "Handpan-MIDI kam an"), {})
    pruef(hp.get("stufe") == "gruen" and "40 Noten" in hp.get("satz", ""), "… und die Kette des Mischpults liest dieselben Noten (Handpan-MIDI kam an)")
    m.laeuft = False


# =====================================================================================================================
# Oberfläche
# =====================================================================================================================
def oberflaeche():
    import mitschrift
    import tekk
    import zg
    pr = zg.probe
    pruef(pr is not None and getattr(pr, "HAT_PROGRAMM_ZEILEN", False), f"Oberfläche: zyngemeinsam.probe da ({zg.herkunft()})")
    schnell(pr)
    gestartet = []
    tekk.losgeloest = lambda cmd: gestartet.append(cmd) or True
    app = tekk.App()

    def bilder(sek):
        ende = time.time() + sek
        while time.time() < ende:
            app.schritt_zeit()
            time.sleep(0.03)

    def zeile():
        app.menue_alles()
        z = app.liste.zeilen if app.liste is not None else []
        i = next((i for i, x in enumerate(z) if str(x.get("text", "")).startswith("Probe mitschreiben")), -1)
        return z, i

    bilder(1.5)
    z, i = zeile()
    kopf = [x.get("text") for x in z[:i] if x.get("kopf")]
    pruef(i > 0 and kopf and kopf[-1] == "Takt und MIDI", "Menü: „Probe mitschreiben“ steht im Abschnitt „Takt und MIDI“", str(kopf[-1:]))
    pruef(z[i]["wert"]().startswith("aus") and "ok" in z[i] and "dreh" not in z[i], "… zeigt „aus“ und schaltet mit einem Tipp (kein Dialog)")
    app.liste = None
    # ---- ohne Probe: exakt wie bisher
    for name in ("PLAY", "STOP", "ZS3", "F1"):
        app.taste(name, True)
        app.taste(name, False)
    app.dreh(0, 1)
    app.melde("nur eine Meldung")
    app.ms.tipp((100, 100))
    app.ms.fehler("zählt nicht")
    bilder(0.5)
    pruef(not app.ms.an() and not pr._ereignisse and not os.path.isdir(pr.ORDNER) and app.ms.spitze == 0.0,
          "ohne Probe: Tasten, Regler, Touch, Meldungen hinterlassen nichts (kein Ereignis, kein Ordner, keine Datei)")
    t0 = time.perf_counter()
    for _ in range(20000):
        app.ms.an()
    je = (time.perf_counter() - t0) / 20000
    pruef(je < 5e-6, f"ohne Probe kostet die Abfrage {je * 1e9:.0f} ns (ein Blick in den Speicher, kein Dateizugriff)")
    # ---- Dauertest: gesperrt
    open(os.environ["ZS_DT_MARKE"], "w").close()
    tekk._dt[0] = 0.0
    app.ms.umschalten()
    time.sleep(0.4)
    pruef(not pr.an(), "Dauertest: der Schalter ist gesperrt")
    os.remove(os.environ["ZS_DT_MARKE"])
    tekk._dt[0] = 0.0
    # ---- einschalten über das Menü
    z, i = zeile()
    t0 = time.perf_counter()
    z[i]["ok"]()
    dauer = time.perf_counter() - t0
    pruef(dauer < 0.05, f"Einschalten kehrt sofort zurück ({dauer * 1000:.1f} ms) – geschaltet wird in einem eigenen Faden")
    pruef(warten_bis(lambda: app.ms.an() and os.path.exists(pr.MARKE)), "… die gemeinsame Marke liegt da (gilt fürs ganze Gerät)")
    pruef(pr.stand()["von"] == "Tekk-Maschine" and z[i]["wert"]().startswith("läuft seit ") and "antippen = beenden" in z[i]["wert"](),
          "… die Zeile zeigt „läuft seit …“", z[i]["wert"]())
    pruef("Probe wird mitgeschrieben" in app.toast[0], "… und eine Meldung sagt es (kein Rückfrage-Dialog)")
    app.liste = None
    # ---- bedienen
    bilder(0.6)
    app.taste("PLAY", True)
    app.taste("PLAY", False)
    app.taste("MIXER", True)
    app.taste("MIXER", False)
    for _ in range(12):
        app.dreh(1, 1)
    app.ms.tipp((321, 123))
    app.wuerfeln()
    app.melde("Tonart D Moll (Test)")
    app.ms.fehler("Fehler abgefangen, die Musik läuft weiter – KeyError: 'test'")
    bilder(0.6)                                                 # (der Mitschreiber holt die Zeilen ab)
    t0 = time.perf_counter()
    for k in range(4000):
        app.ms.taste("F1", "Test")
    je = (time.perf_counter() - t0) / 4000
    pruef(je < 2e-4, f"mit Probe: eine Zeile für die Mitschrift kostet die Oberfläche {je * 1e6:.1f} µs (nur Speicher)")
    bilder(2.5)
    # ---- der Ordner der Mitschrift ist plötzlich nicht beschreibbar: die Oberfläche merkt nichts
    roh = pr._roh_pfad(pr.stand()["name"])
    pruef(os.path.exists(roh), "die Mitschrift liegt auf der Karte – geschrieben vom Faden der Bibliothek")
    alt = pr._anhaengen
    steht = threading.Event()

    def haengt(name, zeilen):
        steht.set()
        time.sleep(3.0)                                         # die Karte steht 3 s
        raise OSError("Karte steht")
    pr._anhaengen = haengt
    app.taste("STOP", True)
    app.taste("STOP", False)
    laengste, ende = 0.0, time.time() + 2.0
    while time.time() < ende:
        t0 = time.perf_counter()
        app.schritt_zeit()
        app.taste("F2", True)
        app.taste("F2", False)
        laengste = max(laengste, time.perf_counter() - t0)
        time.sleep(0.02)
    pruef(steht.is_set() and laengste < 0.25, f"stehende Karte beim Mitschreiben: die Oberfläche läuft weiter (längster Schritt {laengste * 1000:.0f} ms)")
    time.sleep(1.5)
    pr._anhaengen = alt
    bilder(1.5)
    # ---- ausschalten über das Menü → Bericht
    z, i = zeile()
    z[i]["ok"]()
    app.liste = None
    pruef(warten_bis(lambda: not app.ms.an()), "Ausschalten über dieselbe Zeile")
    for _ in range(200):
        app.schritt_zeit()
        if [x for x in pr.liste() if not x["laeuft"]]:
            break
        time.sleep(0.05)
    text = pr.bericht_text()
    u = pr.bericht() or {}
    pruef(text.startswith("PROBE-BERICHT") and "gestartet im Tekk-Maschine" in text.splitlines()[1], "der Bericht entsteht von selbst (gestartet in der Tekk-Maschine)",
          text[:200])
    pruef("[Tekk-Maschine] schreibt mit" in text and "[Tekk-Maschine/Ton] schreibt mit" in text, "Oberfläche UND Ton-Maschine (zwei Prozesse) schreiben in dieselbe Mitschrift")
    pruef("[Tekk-Maschine] taste: PLAY" in text and "[Tekk-Maschine] taste: MIXER" in text and "taste: Regler 2 gedreht +" in text
          and text.count("Regler 2 gedreht") == 1 and "taste: Tipp bei 321,123" in text, "Bedienung: Tasten, Regler (eine Zeile je Sekunde), Touch")
    pruef("wurf: gewürfelt wird: " in text and "meldung: Tonart D Moll (Test)" in text, "Wurf und Meldungen (Tonart) stehen drin")
    pruef("fehler: Fehler abgefangen, die Musik läuft weiter – KeyError" in text, "„Fehler abgefangen“ steht drin")
    pruef("weitere Tasten (nur gezählt)" in text and text.count("taste: F1 · Test") <= pr.TASTEN_JE_MINUTE, "Tastenflut: gedrosselt (höchstens 40 je Minute, der Rest gezählt)")
    pruef(all(k in text for k in ("] seite = ", "] stil = ", "] tonart = ", "] spielt = ", "] takt = ", "] ton = ", "] projekt = ", "] midi_ein = ")),
          "Zustand: Fenster, Stil, Tonart, spielt, Takt-Quelle, Ton, Projekt, MIDI-Eingänge")
    pruef("summe_db" in text and "tempo_bpm" in text and "luecken=" in text and "last " in text, "Messwerte je Minute: Pegel-Spitze der Summe, Tempo, Last · Zähler: Lücken")
    zl = next((x for x in u.get("programme", []) if x["titel"] == "Tekk"), {})
    pruef("Clock: nein (eigener Takt, " in zl.get("satz", "") and "Ton: " in zl["satz"] and "Lücken" in zl["satz"] and "1 Fehler: Fehler abgefangen" in zl["satz"]
          and zl.get("stufe") == "rot",                         # (hier im Test gibt es kein JACK: „Ton: weg …“ = rot ist richtig)
          "Probe-Bericht: Zeile „Tekk: … Clock … · Ton: …, 0 Lücken, Spitze … · Fehler“", str(zl))
    pruef(len(u.get("glieder", [])) == 8, "die acht Kettenglieder des Mischpults bleiben")
    pruef(not gestartet, "nichts hat das Programm verlassen")
    # ---- Tastenkarte: nichts Neues, kein Blau
    import steuerung as ST
    _, karte, _ = ST.karte(app)
    pruef(all(not (f[2] > f[0] + 30 and f[2] > f[1] + 30) for _, f in karte.values()), "Tastenkarte unverändert ohne Blau (karte() bleibt die einzige LED-Quelle)")
    pruef(mitschrift.NAME == "Tekk-Maschine", "Name in der Mitschrift: Tekk-Maschine")
    app.laeuft = False
    try:
        app.ende()
    except BaseException:
        pass


def rueckfall(rolle):
    import tekk
    import zg
    app = tekk.App()
    app.menue_alles()
    texte = [str(x.get("text", "")) for x in app.liste.zeilen]
    app.liste = None
    app.taste("PLAY", True)
    app.taste("PLAY", False)
    app.dreh(0, 1)
    app.melde("Test")
    app.wuerfeln()
    for _ in range(10):
        app.schritt_zeit()
    wer = "nur die Ersatzkopie (ohne probe)" if rolle == "ersatz" else "ganz ohne Bibliothek"
    pruef(zg.probe is None and not app.ms.da and not app.ms.an(), f"{wer}: kein Probe-Modus ({zg.herkunft()})")
    pruef(not any(t.startswith("Probe mitschreiben") for t in texte) and "Takt und MIDI" in texte, f"{wer}: Menü ohne die Zeile, sonst wie bisher")
    pruef(not faeden("zg-probe") and not os.path.isdir(TMP + "/zg/probe"), f"{wer}: kein Faden, kein Ordner – keine Mehrlast")
    app.laeuft = False
    try:
        app.ende()
    except BaseException:
        pass


if ROLLE == "ton":
    ton()
elif ROLLE in ("ersatz", "ohne"):
    rueckfall(ROLLE)
else:
    print("Oberfläche (mit der echten Ton-Maschine, stumm)")
    oberflaeche()
    for rolle, titel in (("ton", "Ton-Maschine: MIDI an der DIN-Buchse"), ("ersatz", "Rückfall: nur die Ersatzkopie"), ("ohne", "Rückfall: ohne Bibliothek")):
        print(titel)
        r = subprocess.run([sys.executable, os.path.abspath(__file__), rolle, tempfile.mkdtemp(prefix=f"tekk-probe-{rolle}-")], timeout=180)
        if r.returncode != 0:
            fehler.append(f"Teil „{rolle}“ ist gescheitert")
print("\nProbe mitschreiben:", "alles in Ordnung" if not fehler else f"{len(fehler)} Fehler")
for f_ in fehler:
    print("   ✗", f_)
os._exit(1 if fehler else 0)
