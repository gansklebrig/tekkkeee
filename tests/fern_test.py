#!/usr/bin/env python3
"""Fernbedienung am Handy: der Zugang mit PIN (ab 1.99) – über echte Anfragen an den kleinen Server.

  1. ohne PIN: die Seite kommt (sie fragt danach), Stand, WLAN, Protokoll und Befehle nicht
  2. mit PIN: alles wie vorher · die PIN übersteht einen Neustart
  3. fünfmal falsch: 30 s Pause – nur für dieses Handy
  4. „ohne PIN“ und „aus“ · das Gerät selbst braucht nie eine"""
import json
import os
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tm-fern-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_FERN_PORT="0")
import fern  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


class App:
    def __init__(self, e=None):
        self.e = e if e is not None else {}
        self.fern_q, self.fern_stand, self.gesichert, self.gemeldet = [], {"name": "Probe"}, 0, ""

    def einst_speichern(self):
        self.gesichert += 1

    def protokoll_text(self, n):
        return "Protokoll"

    def melde(self, text, sek=2.5, tipp=None):
        self.gemeldet = text

    class netz:
        @staticmethod
        def fuer_handy():
            return {"netze": []}

        @staticmethod
        def ip():
            return "192.168.4.7"


app = App()
fern.LOKAL = ()                                       # die Probe kommt vom selben Rechner – sie soll wie ein fremdes Handy behandelt werden
fern.starten(app)
ADR = f"http://127.0.0.1:{fern._server.server_address[1]}"


def ruf(weg, pin=None, daten=None):
    a = urllib.request.Request(ADR + weg, data=json.dumps(daten).encode() if daten is not None else None, headers={"X-Pin": pin} if pin else {})
    try:
        with urllib.request.urlopen(a, timeout=5) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as f:
        return f.code, f.read()


print("1. ohne PIN")
PIN = app.e.get("fern_pin", "")
pruef(len(PIN) == 4 and PIN.isdigit() and app.gesichert == 1, "beim ersten Start wird eine vierstellige PIN gewürfelt und gespeichert")
pruef(ruf("/")[0] == 200 and b"pin_wand" in ruf("/")[1] and ruf("/")[1] == open(os.path.join(os.path.dirname(HIER), "fern.html"), "rb").read(), "die Seite selbst kommt und verrät die PIN nicht")
pruef(all(ruf(w)[0] == 401 for w in ("/api/stand", "/api/wlan", "/protokoll")), "Stand, WLAN und Protokoll: 401")
pruef(ruf("/api/tun", daten={"c": "stop"})[0] == 401 and not app.fern_q, "ein Befehl kommt nicht an")
for _ in range(12):
    ruf("/api/stand")
pruef(ruf("/api/stand", PIN)[0] == 200, "Anfragen ganz ohne PIN zählen nicht als Fehlversuch (die Seite fragt mehrmals je Sekunde)")

print("2. mit PIN")
pruef(json.loads(ruf("/api/stand", PIN)[1]) == {"name": "Probe"}, "der Stand kommt")
pruef(ruf("/api/tun", PIN, {"c": "play"})[0] == 200 and app.fern_q == [{"c": "play"}], "ein Befehl kommt an")
pruef(ruf("/protokoll?pin=" + PIN)[0] == 200, "das Protokoll geht auch als Link mit ?pin=")
pruef(ruf("/api/tun", PIN, ["x"])[0] == 400, "Unsinn wird weiter abgewiesen")
pruef(fern.pin_sicher(App(dict(app.e))) == PIN, "nach einem Neustart gilt dieselbe PIN")

print("3. falsch geraten")
falsch = f"{(int(PIN) + 1) % 10000:04d}"
antworten = [json.loads(ruf("/api/stand", falsch)[1]) for _ in range(5)]
pruef(antworten[0]["falsch"] and not antworten[3]["warte"] and antworten[4]["warte"] == 30, "nach fünf Fehlversuchen 30 s Pause")
pruef(ruf("/api/stand", PIN)[0] == 401, "in der Pause hilft auch die richtige PIN nicht (sonst könnte man weiterraten)")
pruef(fern.pruefen(app, "10.0.0.9", PIN) == (True, 0), "andere Handys sind davon nicht betroffen")
fern._falsch["127.0.0.1"] = (0, time.monotonic() - 1)
pruef(ruf("/api/stand", PIN)[0] == 200, "danach geht es wieder")
ts = [threading.Thread(target=lambda: ruf("/api/stand", falsch)) for _ in range(20)]
[t.start() for t in ts]
[t.join() for t in ts]
pruef(fern.pruefen(app, "127.0.0.1", PIN)[0] is False, "zwanzig Versuche auf einmal umgehen die Pause nicht")
fern._falsch.clear()

print("4. ohne PIN, aus, Menü")
z = fern.menue_zeile(app)
pruef(z["wert"]() == f"mit PIN · {PIN}", f"Menü zeigt „{z['wert']()}“")
z["ok"]()
pruef("192.168.4.7" in app.gemeldet and PIN in app.gemeldet, f"antippen: „{app.gemeldet}“")
z["dreh"](1)
pruef(app.e["fern_zugang"] == "frei" and ruf("/api/stand")[0] == 200, "„ohne PIN“: wie bis 1.98")
z["dreh"](1)
a = ruf("/api/stand", PIN)
pruef(app.e["fern_zugang"] == "aus" and a[0] == 401 and json.loads(a[1])["aus"] is True, "„aus“: nichts geht, die Seite sagt warum")
z["dreh"](1)
pruef(app.e["fern_zugang"] == "pin", "und wieder „mit PIN“")
fern.LOKAL = ("127.0.0.1",)
pruef(ruf("/api/stand")[0] == 200, "das Gerät selbst braucht keine PIN")
app.e["fern_zugang"] = "quatsch"
pruef(fern.zugang(app) == "pin", "ein kaputter Wert in den Einstellungen heißt „mit PIN“, nicht „offen“")

print("\n" + (f"{len(fehler)} Fehler:\n  - " + "\n  - ".join(fehler) if fehler else "Alles in Ordnung."))
sys.stdout.flush()
os._exit(1 if fehler else 0)
