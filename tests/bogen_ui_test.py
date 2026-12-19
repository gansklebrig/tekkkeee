#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Melodie-Bögen und zweite Stimme in der Oberfläche (ab 1.44) – mit echtem Ton-Prozess.

  1. Ein neuer Wurf bekommt die eingestellte Spielmethode („Bögen“) und zweite Stimme („im Drop“); beides steht im Projekt.
  2. Menü (Abschnitt „Melodie“) und Wurfkarte zeigen beide Zeilen und schalten direkt um.
  3. ZS3 halten + Regler 3 / 4 drücken: Kurz ⇄ Bögen und zweite Stimme aus → im Drop → durchgehend; die Tastenkarte sagt es.
  4. Am laufenden Track: der Kern wechselt am Phrasenende (die Maschine spielt durch), Rückgängig holt den alten Stand.
  5. Ein älteres Projekt (ohne die Angaben) spielt „Kurz“ ohne zweite Stimme; Umschalten rüstet Bogen und zweite Stimme nach.
  6. Die Wahl gilt für den nächsten Wurf; im Dauertest schaltet nur der Track um, die Einstellungen bleiben."""
import json
import os
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-bogenui-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock", TM_KEIN_JACK_SUCHEN="1",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand", TM_TON_PID=TMP + "/ton.pid",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1", TM_KEINE_BERICHTE="1", TM_DIN="/dev/null/nichts",
                  ZS_DT_MARKE=TMP + "/dauertest.laeuft", ZS_DT_STOPP=TMP + "/dauertest.stopp", ZS_AUFTRITT=TMP + "/auftritt")
import pygame  # noqa: E402

import ansichten  # noqa: E402
import generator  # noqa: E402
import modell as M  # noqa: E402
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


def foto(name):
    if FOTOS:
        os.makedirs(FOTOS, exist_ok=True)
        ansichten.zeichnen(app)
        pygame.image.save(app.s, os.path.join(FOTOS, f"bogen-{name}.png"))


def mit_ebene(ebene, name):
    ST.taste(app, ebene, True)
    runden(0.05)
    ST.taste(app, name, True)
    ST.taste(app, name, False)
    ST.taste(app, ebene, False)


def zeile(anfang):
    return next((z for z in app.liste.zeilen if str(z.get("text", "")).startswith(anfang)), None)


t0 = time.monotonic()
while time.monotonic() - t0 < 60 and not (app.ton.z and app.ton.z[63] >= 1.0):
    runden(0.3)

print("1. Neuer Wurf")
pruef(tekk.STANDARD["melodie_boegen"] == "bogen" and tekk.STANDARD["zweite_stimme"] == "drop", "Grundwerte: Melodie-Bögen „Bögen“, zweite Stimme „im Drop“")
app.e["wuerfel_ueb"] = False
app.wuerfeln("Downtempo")
p = app.projekt
pruef(M.spielmethode(p) == "bogen" and M.zweitstimme(p) == "drop" and p["bogen"]["muster"] and p["zweit"]["kurz"], "der Wurf trägt Spielmethode, zweite Stimme und beide Linien im Projekt")
lang = [b for b in gesendet if b.get("c") == "lang"]
pruef(any(b["st"] == 0 and b["n"] in (128, 256) for b in lang) and any(b["st"] == 1 and b["n"] > 0 for b in lang) and any(b.get("c") == "zweit" and b["an"] == 1 for b in gesendet),
      "… und der Kern bekommt Bögen und die zweite Stimme")

print("2. Menü und Wurfkarte")
app.menue_alles()
runden(0.1)
texte = [str(z.get("text", "")) for z in app.liste.zeilen]
pruef(any(t.startswith("Melodie: Bögen und zweite Stimme") for t in texte) and zeile("Melodie-Bögen") and zeile("Zweite Stimme"), "Menü: Abschnitt „Melodie: Bögen und zweite Stimme“ mit beiden Zeilen")
pruef(zeile("Melodie-Bögen")["wert"]().startswith("Bögen · ") and "Takte" in zeile("Melodie-Bögen")["wert"]() and zeile("Zweite Stimme")["wert"]().startswith("im Drop · "),
      f"… sie zeigen Form und Art: „{zeile('Melodie-Bögen')['wert']()}“ · „{zeile('Zweite Stimme')['wert']()}“")
foto("menue")
zeile("Melodie-Bögen")["dreh"](1)
pruef(M.spielmethode(app.projekt) == "kurz" and app.e["melodie_boegen"] == "kurz" and zeile("Melodie-Bögen")["wert"]() == "Kurz (4 Takte)", "Zeile antippen: Kurz (4 Takte) – im Projekt und als Einstellung")
zeile("Zweite Stimme")["dreh"](1)
pruef(M.zweitstimme(app.projekt) == "immer" and zeile("Zweite Stimme")["wert"]().startswith("durchgehend"), "zweite Stimme: im Drop → durchgehend")
zeile("Zweite Stimme")["dreh"](-1)
zeile("Zweite Stimme")["dreh"](-1)
pruef(M.zweitstimme(app.projekt) == "aus" and app.e["zweite_stimme"] == "aus" and zeile("Zweite Stimme")["wert"]() == "aus", "… zurückdrehen: aus")
gespeichert = {}
for _ in range(60):                                       # (Speichern läuft im Hintergrund – die Oberfläche wartet nie auf die Karte)
    try:
        with open(tekk.EINST, encoding="utf-8") as f:
            gespeichert = json.load(f)
    except (OSError, ValueError):
        gespeichert = {}
    if gespeichert.get("melodie_boegen") == "kurz" and gespeichert.get("zweite_stimme") == "aus":
        break
    runden(0.1)
pruef(gespeichert.get("melodie_boegen") == "kurz" and gespeichert.get("zweite_stimme") == "aus", "die Wahl ist gespeichert")
app.liste = None
app.wurfkarte()
runden(0.1)
pruef(zeile("Melodie-Bögen") is not None and zeile("Zweite Stimme") is not None, "Wurfkarte: beide Zeilen")
zeile("Melodie-Bögen")["ok"]()
zeile("Zweite Stimme")["ok"]()
pruef(M.spielmethode(app.projekt) == "bogen" and M.zweitstimme(app.projekt) == "drop", "… antippen schaltet direkt um (Bögen, im Drop)")
foto("wurfkarte")
app.liste = None

print("3. ZS3 + Regler 3 / 4")
app.ansicht, app.mseite = "muster", 0
ST.taste(app, "ZS3", True)
runden(0.3)
titel, karte, regler = ST.karte(app)
pruef("Melodie Kurz" in regler[2] and "2. Stimme" in regler[3], f"Tastenkarte (ZS3 gehalten): Regler 3 „{regler[2]}“ · Regler 4 „{regler[3]}“")
foto("zs3")
ST.taste(app, "ZS3", False)
mit_ebene("ZS3", "DREH3")
pruef(M.spielmethode(app.projekt) == "kurz", "ZS3 + Regler 3 drücken: Kurz")
mit_ebene("ZS3", "DREH3")
pruef(M.spielmethode(app.projekt) == "bogen", "… nochmal: Bögen")
mit_ebene("ZS3", "DREH4")
mit_ebene("ZS3", "DREH4")
pruef(M.zweitstimme(app.projekt) == "aus", "ZS3 + Regler 4 drücken: im Drop → durchgehend → aus")
mit_ebene("ZS3", "DREH4")
pruef(M.zweitstimme(app.projekt) == "drop" and app.ansicht == "muster", "… → im Drop; das Fenster bleibt")

print("4. Am laufenden Track")
p = app.projekt
p["g"]["bpm"] = 300
p["kette"], p["kette_n"] = [2], [16]
app.e["lied"] = False
p["akt"] = 2
app.alles_senden()
runden(0.2)
app.ton.cmd(c="muster", m=2)
app.ton.cmd(c="play", an=1)
pruef(runden(8, lambda: app.z and app.z[0] > 0.5 and int(app.z[2]) == 2 and app.z[51] >= 1.0), "der volle Teil spielt seinen Bogen (der Kern meldet die Stelle)")
del gesendet[:]
app.spielmethode_setzen("kurz")
umschalt = [b for b in gesendet if b.get("c") == "lang"]
pruef(umschalt and all("gleich" not in b for b in umschalt), "Umschalten schickt die Linien zum Vormerken (ohne „gleich“)")
lief = []
pruef(runden(8, lambda: (lief.append(app.z[0] > 0.5), app.z[51] == 0)[1]) and all(lief), "„Kurz“ gilt nach spätestens vier Takten – die Maschine spielt durch")
app.spielmethode_setzen("bogen")
pruef(runden(8, lambda: app.z[51] >= 1.0) and app.z[0] > 0.5, "… und zurück auf „Bögen“ ebenso (Direktvergleich am laufenden Track)")
vor = M.spielmethode(app.projekt), M.zweitstimme(app.projekt)
app.zweitstimme_setzen("immer")
app.zurueck()
pruef((M.spielmethode(app.projekt), M.zweitstimme(app.projekt)) == vor and app.z[0] > 0.5, "Rückgängig holt den Stand vor dem Umschalten zurück, die Musik läuft")
app.panik()
runden(0.4, lambda: not app.spielt())

print("5. Älteres Projekt")
alt = generator.erzeugen("Dub", saat=3)
for k in ("spielmethode", "zweitstimme", "bogen", "zweit"):
    alt.pop(k, None)
app.projekt = M._entpacken(json.loads(json.dumps(M._packen(alt))))
del gesendet[:]
app.alles_senden()
pruef(M.spielmethode(app.projekt) == "kurz" and M.zweitstimme(app.projekt) == "aus" and all(b["n"] == 0 for b in gesendet if b.get("c") == "lang")
      and app.spielmethode_text() == "Kurz (4 Takte)" and app.zweitstimme_text() == "aus", "es lädt als „Kurz“ ohne zweite Stimme – der Kern bekommt keine Linie")
app.spielmethode_setzen("bogen")
pruef(app.projekt["bogen"]["muster"] and M.bogen_von(app.projekt, int(next(iter(app.projekt["bogen"]["muster"])))) is not None, "Umschalten auf „Bögen“ rüstet die Bögen nach")
app.zweitstimme_setzen("immer")
pruef(app.projekt["zweit"]["art"] and any(b.get("c") == "zweit" and b["an"] == 1 for b in gesendet), "… und die zweite Stimme")

print("6. Nächster Wurf, Dauertest")
app.spielmethode_setzen("kurz")
app.zweitstimme_setzen("aus")
app.wuerfeln("Tekk")
pruef(M.spielmethode(app.projekt) == "kurz" and M.zweitstimme(app.projekt) == "aus" and app.projekt["bogen"]["muster"], "die Wahl gilt für den nächsten Wurf (Kurz, aus) – der Bogen liegt trotzdem bereit")
with open(os.environ["ZS_DT_MARKE"], "w") as f:
    f.write("1")
tekk._dt[0] = 0.0
app.spielmethode_setzen("bogen")
app.zweitstimme_setzen("immer")
pruef(M.spielmethode(app.projekt) == "bogen" and M.zweitstimme(app.projekt) == "immer" and app.e["melodie_boegen"] == "kurz" and app.e["zweite_stimme"] == "aus",
      "im Dauertest schaltet nur der Track um (der Kern wird geprüft) – die Einstellungen bleiben, wie sie waren")
os.remove(os.environ["ZS_DT_MARKE"])
tekk._dt[0] = 0.0

print()
if fehler:
    print(f"{len(fehler)} Fehler:")
    for f in fehler:
        print("  -", f)
    pygame.quit()
    os._exit(1)
print("Alles in Ordnung.")
pygame.quit()
os._exit(0)
