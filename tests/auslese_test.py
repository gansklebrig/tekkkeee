#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Probehören und „Mehr davon“ (ab 1.104, auslese.py): Bewertung, Prozess, Vorrat in der App, Rücksicht auf den Ton, Geschwister."""
import json
import os
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-auslese-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock", TM_KEIN_JACK_SUCHEN="1",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand", TM_TON_PID=TMP + "/ton.pid",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1", TM_KEINE_BERICHTE="1",
                  TM_DIN="/dev/null/nichts")
import ansichten  # noqa: E402
import auslese as A  # noqa: E402
import generator as G  # noqa: E402
import geschmack  # noqa: E402
import modell as M  # noqa: E402
import tekk  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


print("1. Bewerten")
p = G.erzeugen("Dark Psy", saat=31)
vorher = json.dumps(M._packen(p), sort_keys=True)
w = A.noten(p)
pruef(all(0.0 <= v <= 1.0 for v in w.values()) and w == A.noten(p), f"alle Werte zwischen 0 und 1, zweimal gleich {w}")
pruef(json.dumps(M._packen(p), sort_keys=True) == vorher, "bewerten ändert nichts am Track")
kahl = json.loads(json.dumps(p))
for mu in kahl["muster"]:
    mu["spuren"][5] = [None] * len(mu["spuren"][5])
pruef(A.noten(kahl)["punkte"] < w["punkte"] - 0.1, "ein Track ohne Melodie bekommt deutlich weniger")
k = geschmack.kennung_fuer(p["spuren"][0])
geschmack.laden()["raus"].append(k)
pruef(A.noten(p)["punkte"] < 0.5 * w["punkte"], "ein verbannter Klang wirft den Track aus der Wahl")
geschmack.laden()["raus"].remove(k)
pruef({A.sieger([(0.5,), (0.8,), (0.79,)]) for _ in range(60)} == {1, 2}, "unter fast gleich guten entscheidet der Würfel, schwache gewinnen nie")

print("2. Geschwister")
for erbe in A.ERBE:
    q = A.geschwister(p, saat=77, erbe=erbe)
    gleich = [t for t in range(8) if all(p["muster"][m]["spuren"][t] == q["muster"][m]["spuren"][t] for m in (1, 2, 6, 7))]
    klang = [t for t in range(8) if p["spuren"][t].get("eigen") == q["spuren"][t].get("eigen") and p["spuren"][t]["p"].get("sample") == q["spuren"][t]["p"].get("sample")]
    soll = {"groove": {0, 1, 2, 3, 4}, "melodie": {4, 5, 6}, "klang": set()}[erbe]
    pruef(soll <= set(gleich) and len(gleich) < 8 and (erbe != "klang" or {0, 1, 4, 5} <= set(klang)), f"{erbe}: das Erbe bleibt {sorted(gleich)}, der Rest ist neu")
    pruef(q["g"]["bpm"] == p["g"]["bpm"] and (q["grundton"], q["skala"], q["stil"], q["charakter"]) == (p["grundton"], p["skala"], p["stil"], p["charakter"])
          and q["name"] != p["name"] and not q["fest"], "gleiches Tempo, gleiche Tonart, gleicher Charakter – und nichts ist festgehalten")
    pruef(bool(q.get("extra")) and M._entpacken(json.loads(json.dumps(M._packen(q)))).get("erbe") == q["erbe"], "vollständig und speicherbar")
pruef(all(A.geschwister(G.erzeugen(st, saat=5), saat=9) for st in G.STIL_NAMEN), "in jedem Stil")

print("3. Der Prozess")
a = {"stil": "Tekk", "art": "Gemischt", "grundton": 2, "skala": "Moll", "bpm": 170, "alt": M._packen(p), "anzahl": 3, "klang": True}
gemeldet = []
d = A.rechnen(a, gemeldet.append)
q = A._fertig(d)["projekt"]
pruef(d["von"] == 3 and q["stil"] == "Tekk" and q["grundton"] == 2 and q["skala"] == "Moll" and q["g"]["bpm"] == 170, "drei Kandidaten, Vorgaben eingehalten")
pruef("klang" in d["werte"] and 0 <= d["werte"]["klang"] <= 1, f"in den Drop hineingehört ({d['werte']})")
pruef(len(gemeldet) >= 2, "das vorläufig Beste steht schon früher bereit")
t0 = time.monotonic()
A.rechnen(dict(a, anzahl=12), lambda d_: None, lebt=lambda: False)
pruef(time.monotonic() - t0 < 3.0, "lässt sich sofort abbrechen")
pruef(A.rechnen({"quatsch": 1}, lambda d_: None) is None, "ein kaputter Auftrag gibt nichts – und kein Hänger")

print("4. In der App")
app = tekk.App()
app.e.update(stil="Tekk", probehoeren="noten")
app.projekt = G.erzeugen("Tekk", saat=3)
z = A.zustand(app)


def bis(was, sek=40.0):
    t0 = time.monotonic()
    while time.monotonic() - t0 < sek:
        A.takt(app)
        A.mehr_abholen(app)
        if was():
            return True
        time.sleep(0.02)
    return False


z["seit"] = time.monotonic()
A.takt(app)
pruef(not z["laeuft"], "gleich nach einem Wurf bleibt es ruhig")
z["seit"] -= A.RUHE_S + 1
dauer = []
t0 = time.monotonic()
while time.monotonic() - t0 < 30 and not (z["bestes"] and not z["laeuft"]):
    t1 = time.perf_counter()
    A.takt(app)
    dauer.append(time.perf_counter() - t1)
    time.sleep(0.02)
pruef(bool(z["bestes"]) and z["von"] == A.ANZAHL, f"der Vorrat steht bereit (bester von {z['von']})")
pruef(max(dauer) < 0.12, f"die Oberfläche wartet nie (höchstens {1000 * max(dauer):.0f} ms)")
name = A._fertig(z["bestes"])["projekt"]["name"]
app.wuerfeln("Tekk")
pruef(app.projekt["name"] == name and z["bestes"] is None, "Würfeln nimmt den Sieger")
ansichten.zeichnen(app)
app.wurfkarte()
pruef(any("Signatur" in str(x.get("text")) for x in app.liste.zeilen), "die Wurfkarte zeigt Signatur und B-Teil")
app.liste = None
z["seit"] -= A.RUHE_S + 1
pruef(bis(lambda: z["bestes"] and not z["laeuft"]), "danach entsteht der nächste")
alt = A._fertig(z["bestes"])["projekt"]["name"]
app.e["stil"] = "Dark Psy"
app.wuerfeln(app.stil())
pruef(app.projekt["name"] != alt and app.projekt["stil"] == "Dark Psy", "anderer Stil gewählt: der Vorrat gilt nicht, es wird gewürfelt wie immer")
app.projekt["fest"] = [5]
z.update(seit=0.0, wieder=0.0)
A.takt(app)
pruef(not z["laeuft"], "mit festgehaltenen Spuren rechnet niemand vor")
app.projekt["fest"] = []
app.e["probehoeren"] = "aus"
pruef(A.erlaubt(app) == "aus" and A.nehmen(app, "Dark Psy") is None, "ausschaltbar")
app.e["probehoeren"] = "noten"
echt = app.ton_last
app.ton_last = lambda: (0.8, 0)
pruef(A.erlaubt(app).startswith("wartet"), "bei hoher Last wartet es")
app.ton_last = lambda: (0.2, 1)
A.erlaubt(app)
z["laeuft"] = True
app.ton_last = lambda: (0.2, 2)
pruef(A.erlaubt(app).startswith("aus bis"), "nach einem Aussetzer während des Rechnens ist Schluss")
z.update(laeuft=False, aus="")
app.ton_last = echt
app.auftritt_laeuft = lambda: True
pruef("Auftritt" in A.erlaubt(app), "im Auftritts-Modus ruht es")
app.auftritt_laeuft = lambda: False

print("5. Mehr davon")
vater = app.projekt
app.wurf_bewerten(True)
pruef(app.projekt is vater, "einmal + bewertet nur")
app.wurf_bewerten(True)
pruef(bis(lambda: app.projekt is not vater), "nochmal + holt einen verwandten Track")
pruef(vater["name"] in app.projekt.get("erbe", "") and app.projekt["g"]["bpm"] == vater["g"]["bpm"], str(app.projekt.get("erbe")))
app.mehr_davon()
app.projekt = G.erzeugen("Tekk", saat=4)
bis(lambda: "mehr_fertig" not in z and not z.get("mehr"))
pruef(app.projekt["saat"] == 4, "läuft inzwischen etwas anderes, drängt sich der Verwandte nicht dazwischen")
print("Alles in Ordnung" if not fehler else f"{len(fehler)} FEHLER: " + " | ".join(fehler), flush=True)
os._exit(1 if fehler else 0)
