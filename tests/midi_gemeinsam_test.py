#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Die DIN-Buchse über die gemeinsame Bibliothek (ab 1.17) – und der Rückfall ohne sie:
  • mit zyngemeinsam: EIN DinLeser (Running Status, Thru mit Kanal rein/raus, Note aus folgt Note an, Clock an den Ton,
    eigene Nachrichten der Maschine, Anzeige „DIN-Buchse“), Lämpchen im MIDI-Weg, Testton für den Bühnen-Check
  • Latenz des Thru: gemeinsamer Weg gegen den eigenen Weg von 1.16 (an einem Pseudo-Terminal gemessen) – darf nicht steigen
  • ohne Bibliothek (TM_OHNE_ZG=1, eigener Prozess): der eigene Weg wie bis 1.16
    python3 tests/midi_gemeinsam_test.py"""
import os
import pty
import statistics
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
sys.path.insert(0, WURZEL)
TMP = tempfile.mkdtemp(prefix="tekk-mg-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TON_SHM=TMP + "/zustand", TM_GERAETE=TMP + "/geraete.json",
                  TM_DIN=TMP + "/gibt-es-nicht", TM_KEIN_DIN="1", TM_KEINE_BERICHTE="1", ZG_ZIEL=TMP + "/keine-installierte",
                  ZG_BOOT_KONFIG=TMP + "/config.txt")
with open(TMP + "/config.txt", "w") as f:
    f.write("dtoverlay=midi-uart0\n")                       # wie das Zynthian-Abbild: Overlay → 38400 eingestellt = 31250 an der Buchse

import numpy as np  # noqa: E402

import maschine  # noqa: E402
import zg  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


def lesen(fd, n, zeit=3.0):
    os.set_blocking(fd, False)
    d = b""
    ende = time.time() + zeit
    while len(d) < n and time.time() < ende:
        try:
            d += os.read(fd, 256)
        except BlockingIOError:
            time.sleep(0.0005)
    return d


def warten_bis(bed, zeit=3.0):
    ende = time.time() + zeit
    while time.time() < ende and not bed():
        time.sleep(0.01)
    return bed()


print("gemeinsame Bibliothek geladen")
pruef(zg.da and zg.herkunft().startswith("Ersatzkopie"), f"zyngemeinsam aus der Ersatzkopie: {zg.herkunft()}")
pruef(getattr(zg.bib, "API_VERSION", 0) >= 2, "API 2")

print("DIN-Buchse über midi.DinLeser (Pseudo-Terminal statt /dev/ttyAMA0)")
haupt, neben = pty.openpty()
maschine.DIN = os.ttyname(neben)
KERN = type("KernAttrappe", (), {"lib": None})()             # die Befehle „midi“, „din_roh“, „testton“ brauchen keinen Klang-Kern
m = maschine.Maschine()
m.kern = KERN
m.befehl({"c": "midi", "ein_aus": [], "aus_aus": [], "thru": True, "thru_rein": 0, "thru_raus": 0})
m._din_pruefen()
pruef(m.din_leser is not None, "ein gemeinsamer DinLeser ist gestartet")
pruef(warten_bis(lambda: (m._din_leser_stand() or True) and m.din_status == "direkt"), f"Buchse offen ({m.din_status} · {m.din_baud})")
pruef("31250" in m.din_baud, "Geschwindigkeit über din_baud_einstellen: " + m.din_baud)
threading_n = len([t for t in __import__("threading").enumerate() if t.name == "din-leser"])
pruef(threading_n == 1, "genau EIN Lese-Faden an der Buchse")
m._din_pruefen()
pruef(len([t for t in __import__("threading").enumerate() if t.name == "din-leser"]) == 1, "nochmal nachsehen startet keinen zweiten")
# Running Status, Clock dazwischen, Kanal 1 → 5
m.befehl({"c": "midi", "ein_aus": [], "aus_aus": [], "thru": True, "thru_rein": 1, "thru_raus": 5})
pruef(m.din_leser.thru_fest == (True, 1, 5), "Thru-Werte kommen über den Befehl „midi“ (aus dem MIDI-Weg) sofort an")
m.roh_ein.clear()
os.write(haupt, bytes([0x90, 57, 100, 59, 100, 0xF8, 0x92, 60, 90]))
d = lesen(haupt, 6)
pruef(d == bytes([0x94, 57, 100, 0x94, 59, 100]), f"Thru Kanal 1 → 5 mit Running Status, Kanal 3 bleibt draußen ({d.hex()})")
pruef(warten_bis(lambda: len(m.roh_ein) >= 4), "alles geht auch an den Ton (Gehört, Tonart, Clock)")
roh = list(m.roh_ein)
pruef(bytes([0xF8]) in roh and bytes([0x92, 60, 90]) in roh, "Clock und Noten anderer Kanäle hört die Maschine trotzdem")
pruef(any(x.startswith("ND 57 100 1") for x in m.melde_q), "Note an der DIN-Buchse wird gemeldet (für den Bühnen-Check)")
pruef(m.thru_letzt is not None and maschine.nachricht_text(m.thru_letzt[0]) == "H3", "„zuletzt weitergeleitet“ für die Anzeige")
# Note aus folgt Note an (Test aus 1.07)
m.befehl({"c": "midi", "ein_aus": [], "aus_aus": [], "thru": True, "thru_rein": 1, "thru_raus": 7})
os.write(haupt, bytes([0x80, 57, 0]))
d = lesen(haupt, 3)
pruef(d == bytes([0x84, 57, 0]), f"Kanal umgestellt, während die Note klingt: ihr „Note aus“ geht an Kanal 5 wie ihr „Note an“ ({d.hex()})")
os.write(haupt, bytes([0x90, 62, 80]))
d = lesen(haupt, 3)
pruef(d == bytes([0x96, 62, 80]), f"neue Noten gehen an den neuen Kanal 7 ({d.hex()})")
os.write(haupt, bytes([0x90, 62, 0]))
pruef(lesen(haupt, 3) == bytes([0x96, 62, 0]), "Note an mit Anschlag 0 zählt als Note aus")
# eigene Nachrichten (Clock der Maschine, Noten nach außen) über denselben Leser
m.roh_aus.put_nowait(bytes([0xB2, 74, 30]))
pruef(lesen(haupt, 3) == bytes([0xB2, 74, 30]), "eigene Nachrichten der Maschine gehen über denselben Leser hinaus")
g = m.geraete()
pruef(g["din"] == "direkt" and g["din_geschrieben"] and g["din_bytes"] >= 15 and "MIDI-Buchse" in g["ein"],
      f"Geräteliste fürs Menü: direkt, {g['din_bytes']} Bytes geschrieben")
# Thru aus, Eingang aus
m.befehl({"c": "midi", "ein_aus": [], "aus_aus": [], "thru": False, "thru_rein": 0, "thru_raus": 0})
os.write(haupt, bytes([0x90, 64, 90]))
pruef(lesen(haupt, 3, 0.4) == b"", "Thru aus: nichts geht weiter")
m.befehl({"c": "midi", "ein_aus": ["MIDI-Buchse"], "aus_aus": [], "thru": True, "thru_rein": 0, "thru_raus": 0})
m.roh_ein.clear()
os.write(haupt, bytes([0x90, 65, 90]))
pruef(lesen(haupt, 3, 0.4) == b"" and not m.roh_ein, "Eingang „MIDI-Buchse“ aus: nichts weiter, nichts an den Ton")
m.befehl({"c": "midi", "ein_aus": [], "aus_aus": [], "thru": True, "thru_rein": 0, "thru_raus": 0})
# Testnote vom Bühnen-Check
m.befehl({"c": "din_roh", "d": [0x90, 48, 80]})
pruef(lesen(haupt, 3) == bytes([0x90, 48, 80]), "Bühnen-Check: Testnote geht an den DIN-Ausgang")
# Lämpchen
akt = zg.midiweg._aktiv_alle()["quellen"].get("din") or {}
pruef(akt.get("noten") and time.time() - akt["noten"] < 10, "Lämpchen: der MIDI-Weg weiß, dass an der DIN-Buchse gespielt wurde")
pruef(zg.midiweg.aktivitaet_schreiben("Tekk-Maschine", erzwingen=True) and os.path.exists(os.environ["ZG_MIDI_AKTIV"]),
      "Lämpchen liegen für andere Programme bereit (im Probe-Ordner)")


# ---- Latenz: Byte rein → Byte raus, eigener Weg (1.16) gegen gemeinsamen Weg ----
def latenz(mm, fd, n=200):
    werte = []
    for i in range(n):
        note = 40 + i % 40
        t0 = time.perf_counter()
        os.write(fd, bytes([0x90, note, 90]))
        d = lesen(fd, 3, 1.0)
        werte.append((time.perf_counter() - t0) * 1000.0)
        if len(d) != 3:
            return None
        os.write(fd, bytes([0x80, note, 0]))
        lesen(fd, 3, 1.0)
    werte.sort()
    return statistics.median(werte), werte[int(len(werte) * 0.95)]


m.befehl({"c": "midi", "ein_aus": [], "aus_aus": [], "thru": True, "thru_rein": 0, "thru_raus": 0})
lesen(haupt, 999, 0.3)
neu = latenz(m, haupt)
m.laeuft = False
m.din_leser.stop()
os.close(haupt)
os.close(neben)
time.sleep(0.6)

haupt2, neben2 = pty.openpty()
maschine.DIN = os.ttyname(neben2)
alt_da = maschine.zg.da
maschine.zg.da = False                                       # der eigene Weg von 1.16 im selben Prozess
m2 = maschine.Maschine()
m2.kern = KERN
m2.befehl({"c": "midi", "ein_aus": [], "aus_aus": [], "thru": True, "thru_rein": 0, "thru_raus": 0})
m2._din_pruefen()
pruef(m2.din_leser is None and m2.din_status == "direkt", "Vergleich: der eigene Weg öffnet die Buchse wie bis 1.16")
alt = latenz(m2, haupt2)
m2.laeuft = False
maschine.zg.da = alt_da
pruef(neu is not None and alt is not None, "beide Wege leiten weiter")
if neu and alt:
    print(f"    Latenz Thru (Median / 95 %): gemeinsam {neu[0]:.3f} / {neu[1]:.3f} ms · eigener Weg 1.16 {alt[0]:.3f} / {alt[1]:.3f} ms")
    with open(os.path.join(TMP, "latenz.txt"), "w") as f:
        f.write(f"gemeinsam {neu[0]:.3f} {neu[1]:.3f}\neigen {alt[0]:.3f} {alt[1]:.3f}\n")
    pruef(neu[0] <= alt[0] * 1.4 + 0.25, f"Latenz steigt nicht (Median {neu[0]:.3f} ms ≤ {alt[0]:.3f} ms + Messrauschen)")
    pruef(neu[0] < 3.0, "Thru unter 3 ms (bei 31250 Baud dauert eine Note allein ~1 ms auf dem Kabel)")

print("Testton für den Bühnen-Check (im Ton-Faden, ohne Warten)")
m3 = maschine.Maschine()
m3.kern = KERN
m3.rate = 48000
m3.befehl({"c": "testton", "dauer": 0.2, "db": -20})
a_, b_ = np.zeros(256, np.float32), np.zeros(256, np.float32)
for _ in range(60):
    a_[:] = 0
    b_[:] = 0
    if m3.testton is None:
        break
    m3._testton_block(256, a_, b_)
tt = [x for x in m3.melde_q if x.startswith("TT ")]
pruef(m3.testton is None and tt and abs(float(tt[0].split()[1]) + 20) < 0.6, f"Testton −20 dB gemessen: {tt}")
pruef(float(np.max(np.abs(a_))) < 0.2, "danach ist wieder Ruhe (weich ausgeblendet)")

print("Rückfall ohne Bibliothek (eigener Prozess, TM_OHNE_ZG=1)")
r = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, %r); import zg, maschine, gemeinsam, aktualisieren, netzwahl, bluetoothwahl;"
                    "print(zg.da, maschine.din_leser_klasse() is None, gemeinsam.Gemeinsam.__name__, aktualisieren.Updater().gemeinsam is None,"
                    " netzwahl.netz.__name__, bluetoothwahl._gemeinsam())" % WURZEL],
                   capture_output=True, text=True, env=dict(os.environ, TM_OHNE_ZG="1"), timeout=60)
letzte = (r.stdout.strip().splitlines() or [""])[-1]
pruef(letzte.split() == ["False", "True", "Gemeinsam", "True", "netz", "None"], f"alles auf dem eigenen Weg: {letzte} {r.stderr[-300:]}")
r = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, %r); import zg; print(zg.da)" % WURZEL],
                   capture_output=True, text=True, env=dict(os.environ, ZG_ZIEL="/gibt/es/nicht"), timeout=60)
pruef((r.stdout.strip().splitlines() or [""])[-1] == "True", "fehlt die installierte Bibliothek, kommt die Ersatzkopie")

print("MIDI-Gemeinsam-Test: " + ("alles in Ordnung" if not fehler else f"{len(fehler)} FEHLER"))
sys.exit(1 if fehler else 0)
