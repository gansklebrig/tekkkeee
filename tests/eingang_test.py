#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Eingang (Handpan) – ab 1.37. Vom Gerät gemeldet: „Die MIDI-Signale der Handpan werden weitergeleitet, aber ich konnte die
Handpan nicht hören und es gab keinen Lautstärkeregler dafür.“ (Der Pegel „Eingang“ stand ab Werk auf 0 und nur weit unten im Menü.)

  1. Kern: Der Eingang übersteuert den Ausgang nie – auch mit +30 dB Gain und voller Lautstärke bleibt die Summe unter 1,0;
     aus = still; an = hörbar.
  2. Oberfläche: ab Werk aus; ganz oben im Menü steht „Eingang (Handpan)“ mit an/aus, Lautstärke, Pegel, Hall, Echo, Soundkarte.
  3. Einschalten öffnet die Soundkarte (nachgestellt: „ADC Left Input = No Select“) im Hintergrund-Faden und meldet es;
     ohne Eingangsregler und bei bleibender Stille kommt eine Meldung im Klartext; im Dauertest wird nichts verstellt.
  4. ALT + Regler 2: drehen = Lautstärke (0 = aus), drücken = an/aus mit Grundwert. Auch als Belegung für jeden Drehregler.
  5. Der Zustand steht in den Einstellungen und überlebt Laden und Würfeln; ältere Einstellungen übernehmen den Projekt-Pegel.
  6. Tastenkarte: ALT zeigt den Regler, kein Blau.
Die echte Soundkarte (amixer am Zynthian) ist hier nur nachgestellt."""
import json
import os
import sys
import tempfile
import threading
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-eingang-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock", TM_KEIN_JACK_SUCHEN="1",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand", TM_TON_PID=TMP + "/ton.pid",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1", TM_KEINE_BERICHTE="1", TM_DIN="/dev/null/nichts")
import numpy as np  # noqa: E402
import pygame  # noqa: E402

import ansichten  # noqa: E402
import eingang  # noqa: E402
import maschine  # noqa: E402
import modell as M  # noqa: E402
import steuerung as ST  # noqa: E402
import tekk  # noqa: E402
import zg  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


# ---------------------------------------------------------------- 1. Kern
RATE, BLOCK = 48000, 256


def kern_lauf(gain, vor, sek=1.5):
    k = maschine.Kern(RATE)
    L, g = k.lib, M.GI
    for key, v in (("in_gain", gain), ("in_vor", vor), ("in_mon", 1.0), ("in_dly", 0.0), ("in_rev", 0.0), ("vol", 1.0)):
        L.tm_set_g(g[key], v)
    n = int(sek * RATE)
    x = (0.98 * np.sign(np.sin(2 * np.pi * 220 * np.arange(n) / RATE))).astype(np.float32)   # Rechteck fast auf Vollausschlag
    aus = np.zeros(n, np.float32)
    for i in range(0, n - BLOCK + 1, BLOCK):
        bl, br = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)
        k.block(BLOCK, x[i:i + BLOCK], x[i:i + BLOCK], bl, br, [])
        aus[i:i + BLOCK] = np.maximum(np.abs(bl), np.abs(br))
    return aus


print("Kern")
a = kern_lauf(0.0, 1.0)
pruef(float(a.max()) < 1e-4, f"Eingang aus: still ({a.max():.5f})")
a = kern_lauf(1.0, 1.0)
pruef(0.05 < float(a[RATE // 2:].max()) <= 1.0, f"Eingang an (100 %): hörbar und nicht übersteuert ({a[RATE // 2:].max():.3f})")
for gain, vor in ((2.0, 1.0), (4.0, 31.6)):
    a = kern_lauf(gain, vor)
    pruef(np.isfinite(a).all() and float(a.max()) <= 1.0, f"Lautstärke {gain * 100:.0f} %, Gain ×{vor}: Ausgang bleibt ≤ 1,0 ({a.max():.3f})")

# ---------------------------------------------------------------- 2. Oberfläche
print("Oberfläche")


class Karte:
    """nachgestellte zyngemeinsam.soundkarte: Zynthian V5 mit abgeklemmtem Eingang"""

    def __init__(self, zu=True, leer=False):
        self.zu, self.leer, self.geoeffnet, self.faeden = zu, leer, 0, set()

    def eingang_stand(self):
        self.faeden.add(threading.current_thread().name)
        time.sleep(0.15)                                        # amixer braucht Zeit – die Oberfläche darf nicht warten
        if self.leer:
            return []
        return [{"name": "ADC Left Input", "art": "quelle", "wert": "No Select" if self.zu else "VINL1[SE]", "zu": self.zu}]

    def pruefen(self, stand):
        zu = any(e["zu"] for e in stand)
        return {"zu": zu, "satz": "Soundkarten-Eingang ist zu: ADC Left Input = No Select (Eingang abgeklemmt)" if zu else "Soundkarten-Eingang offen", "gruende": []}

    def oeffnen(self, stand):
        self.geoeffnet += 1
        self.zu = False
        return ["ADC Left Input → VINL1[SE]"]


app = tekk.App()
gesendet = []
_cmd = app.ton.cmd


def cmd_mit(**b):
    gesendet.append(b)
    return _cmd(**b)


app.ton.cmd = cmd_mit
zg_da_vorher, zg.da = zg.da, True
karte = zg.soundkarte = Karte()


def runden(sek, bis=None):
    t0 = time.monotonic()
    while time.monotonic() - t0 < sek:
        app.meldungen()
        app.ereignisse()
        app.schritt_zeit()
        ansichten.zeichnen(app)
        pygame.display.flip()
        time.sleep(0.01)
        if bis and bis():
            return True
    return bis is None


def gain_gesendet():
    w = [b["v"] for b in gesendet if b.get("c") == "g" and b.get("k") == "in_gain"]
    return w[-1] if w else None


def einst_datei():
    for _ in range(100):
        try:
            with open(tekk.EINST, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            time.sleep(0.05)
    return {}


runden(0.2)
pruef(not eingang.an(app) and app.projekt["g"]["in_gain"] == 0, "ab Werk aus (kein Rauschen, keine Rückkopplung ungefragt)")
app.menue_alles()
texte = [z.get("text", "") for z in app.liste.zeilen]
i_ein = next((i for i, t in enumerate(texte) if t.startswith("Eingang (Handpan) hören")), -1)
i_proj = texte.index("Projekt")
pruef(0 <= i_ein < i_proj, f"Menü: „Eingang (Handpan)“ steht oben, vor „Projekt“ (Zeile {i_ein})")
block = texte[i_ein - 1:i_proj]
pruef(len(block) == 7 and "Lautstärke Eingang" in block and "Pegel am Eingang" in block and "Eingang→Hall" in block and "Eingang→Delay" in block
      and "Soundkarten-Eingang" in block, f"Abschnitt: an/aus, Lautstärke, Pegel, Hall, Echo, Soundkarte ({block})")
pruef(any(t == "Swing" for t in texte), "Swing steht im Menü (ALT + Regler 2 gehört jetzt dem Eingang)")
zeile = app.liste.zeilen[i_ein]
t0 = time.monotonic()
zeile["ok"]()
dauer = time.monotonic() - t0
pruef(dauer < 0.1, f"Einschalten wartet nicht auf die Soundkarte ({dauer * 1000:.0f} ms)")
pruef(eingang.an(app) and gain_gesendet() == 1.0 and app.projekt["g"]["in_gain"] == 1.0, "an: Pegel 100 % geht an den Kern")
pruef(eingang.karte_text(app) == "wird geprüft …", "Soundkarte: „wird geprüft …“ solange der Faden läuft")
runden(3, lambda: karte.geoeffnet == 1 and "geöffnet" in app.toast[0])
pruef(karte.geoeffnet == 1 and "geöffnet" in app.toast[0] and "VINL1[SE]" in app.toast[0], f"Soundkarte war zu → geöffnet und gemeldet („{app.toast[0]}“)")
pruef(karte.faeden == {"eingang-soundkarte"}, f"die Soundkarte wird nur im Hintergrund-Faden gefragt ({karte.faeden})")
pruef(einst_datei().get("eingang_an") is True, "Zustand steht in den Einstellungen")
zeile["wert"]()
ansichten.zeichnen(app)                                         # Menü mit Pegelbalken zeichnet ohne Fehler
app.liste = None

# kein Signal → Meldung im Klartext (einmal)
eingang.schalten(app, False)
eingang.WARTEN = 0.4
eingang.schalten(app, True)
runden(3, lambda: "kein Signal" in app.toast[0])
pruef("kein Signal" in app.toast[0] and "kein Signal" in eingang.text(app), f"bleibt es still: „{app.toast[0][:60]}…“")
pruef(karte.geoeffnet == 1, "eine offene Soundkarte wird nicht noch einmal verstellt")
app.pegel_spitze = 0.2
app.toast = ("", 0.0)
eingang.takt(app, time.monotonic())
pruef("kein Signal" not in eingang.text(app), "kommt Signal, verschwindet der Hinweis")

# Soundkarte ohne Eingang
eingang.schalten(app, False)
zg.soundkarte = Karte(leer=True)
eingang.schalten(app, True)
runden(3, lambda: "kein Eingangsregler" in app.toast[0])
pruef("kein Eingangsregler" in app.toast[0], f"Soundkarte ohne Eingang: Klartext („{app.toast[0][:70]}…“)")
# Bibliothek ohne Soundkarten-Teil (Ersatzkopie)
eingang.schalten(app, False)
zg.soundkarte = None
eingang.schalten(app, True)
pruef("nicht prüfbar" in eingang.karte_text(app) and eingang.an(app), "ohne Soundkarten-Teil der Bibliothek: Eingang geht trotzdem an, Zeile sagt es")
# Dauertest: nichts an der Soundkarte verstellen
eingang.schalten(app, False)
zg.soundkarte = k2 = Karte()
dt, app.dauertest_laeuft = app.dauertest_laeuft, lambda: True
eingang.schalten(app, True)
runden(3, lambda: "ist zu" in app.toast[0])
app.dauertest_laeuft = dt
pruef(k2.geoeffnet == 0 and "ist zu" in app.toast[0], "im Dauertest wird die Soundkarte nur gelesen, nicht verstellt")
zg.soundkarte = karte

# ---------------------------------------------------------------- 4. ALT + Regler 2, Regler-Belegung
eingang.schalten(app, False)
ST.taste(app, "ALT", True)
_, k_alt, regler_alt = ST.karte(app)
pruef(regler_alt[1].startswith("Eingang (Handpan)") and "Swing" not in " ".join(regler_alt), f"Tastenkarte ALT: Regler 2 = Eingang ({regler_alt})")
pruef(all(not (f[2] > f[0] + 30 and f[2] > f[1] + 30) for _, f in k_alt.values()), "Tastenkarte ALT ohne Blau")
ST.dreh(app, 1, 1)
pruef(eingang.an(app) and abs(eingang.laut(app) - 0.05) < 1e-6 and abs(gain_gesendet() - 0.05) < 1e-6, "ALT + Regler 2 aus 0 herausdrehen schaltet ein (5 %)")
ST.dreh(app, 1, 9)
pruef(abs(eingang.laut(app) - 0.5) < 1e-6, f"drehen = Lautstärke ({eingang.text(app)})")
ST.dreh(app, 1, 200)
pruef(abs(eingang.laut(app) - eingang.MAX) < 1e-6 and abs(gain_gesendet() - 2.0) < 1e-6, "oben ist bei 200 % Schluss")
ST.dreh(app, 1, -200)
pruef(not eingang.an(app) and gain_gesendet() == 0.0, "auf 0 drehen = aus")
ST.taste(app, "DREH2", True)
ST.taste(app, "DREH2", False)
pruef(eingang.an(app) and eingang.laut(app) == 1.0, "ALT + Regler 2 drücken: an, mit Grundwert 100 %")
ST.taste(app, "DREH2", True)
ST.taste(app, "DREH2", False)
pruef(not eingang.an(app), "nochmal drücken: aus")
ST.taste(app, "ALT", False)
fach = [app._regler_aus_fach(a, k) for a, k in app.REGLER_FACH]
namen = [r[0] for r in fach if r]
pruef("Eingang (Handpan)" in namen and any(n.startswith("Eingang→Hall") for n in namen), "als Belegung für jeden Drehregler wählbar")
r = app._regler_aus_fach("e", "eingang")
r[3](4)
pruef(eingang.an(app) and abs(eingang.laut(app) - 0.2) < 1e-6, "Regler-Belegung: drehen stellt die Lautstärke")
r[4]()
pruef(not eingang.an(app), "Regler-Belegung: drücken schaltet")

# ---------------------------------------------------------------- 5. bleibt über Laden und Würfeln
eingang.schalten(app, True)
eingang.dreh(app, wert=0.8)
app.projekt["g"]["in_gain"] = 3.5                               # ein geladenes Projekt bringt einen anderen Pegel mit
app.alles_senden()
pruef(abs(app.projekt["g"]["in_gain"] - 0.8) < 1e-6 and abs(gain_gesendet() - 0.8) < 1e-6, "nach dem Laden gilt der Stand des Geräts (80 %)")
app.wuerfeln()
runden(1.5)
pruef(abs(app.projekt["g"]["in_gain"] - 0.8) < 1e-6, "nach dem Würfeln ebenso")
eingang.schalten(app, False)
app.projekt["g"]["in_gain"] = 1.0
app.alles_senden()
pruef(app.projekt["g"]["in_gain"] == 0 and gain_gesendet() == 0.0, "aus bleibt aus, auch wenn das Projekt einen Pegel mitbringt")
app.e["eingang_an"] = None                                      # Einstellungen von vor 1.37
app.projekt["g"]["in_gain"] = 1.5
app.alles_senden()
pruef(eingang.an(app) and abs(eingang.laut(app) - 1.5) < 1e-6, "ältere Einstellungen: wer den Eingang aufgedreht hatte, behält ihn")
e_ = {}
for _ in range(60):                                             # die Einstellungen schreibt ein Hintergrund-Faden
    e_ = einst_datei()
    if e_.get("eingang_an") is True and abs(e_.get("eingang_laut", 0) - 1.5) < 1e-6:
        break
    time.sleep(0.05)
pruef(e_.get("eingang_an") is True and abs(e_.get("eingang_laut", 0) - 1.5) < 1e-6, "… und es wird gespeichert")
app.e["ein_monitor"] = False
eingang.schalten(app, False)
eingang.schalten(app, True)
pruef(app.e["ein_monitor"] is True, "Einschalten stellt „direkt hören“ an (sonst bliebe nur der Hall-Anteil)")
runden(0.3)
zg.da = zg_da_vorher
app.ende() if hasattr(app, "ende") else None
print("FEHLER: " + "; ".join(fehler) if fehler else "Alles in Ordnung")
os._exit(1 if fehler else 0)
