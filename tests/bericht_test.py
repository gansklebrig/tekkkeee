#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fehlerberichte: anlegen, begrenzen, ohne Internet liegen lassen, mit (nachgestelltem) GitHub hochladen."""
import base64
import http.server
import json
import os
import sys
import tempfile
import threading

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-bericht-")
os.environ["TM_DIAGNOSE_KONF"] = TMP + "/diagnose.json"
os.environ["TM_GITHUB_API"] = "http://127.0.0.1:1"            # erst: nichts erreichbar
import bericht  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


open(TMP + "/ton.log", "w").write("2026-01-01 12:00:00 läuft über JACK\n2026-01-01 12:10:00 JACK hat die Verbindung beendet\n")
n1 = bericht.anlegen(TMP, "ton-neustart", "Test äöü", "9.9", "--- Lage ---\nx")
pruef(n1 and bericht.offen(TMP) == [n1], "Bericht liegt in der Warteliste")
txt = open(os.path.join(TMP, "berichte", "offen", n1), encoding="utf-8").read()
pruef("JACK hat die Verbindung beendet" in txt and "Tekk-Maschine 9.9" in txt and "--- Lage ---" in txt, "enthält Version, Protokoll und Lage")
pruef(bericht.anlegen(TMP, "ton-neustart", "gleich nochmal", "9.9") is None, "gleiche Art gleich nochmal: wird nicht doppelt gemeldet")
pruef(bericht.senden(TMP) == 0 and "nicht eingerichtet" in bericht.status["text"], "ohne Einrichtung: bleibt liegen")
json.dump({"repo": "ich/diagnose", "token": "github_pat_test"}, open(TMP + "/diagnose.json", "w"))
pruef(bericht.senden(TMP) == 0 and len(bericht.offen(TMP)) == 1 and "kein Internet" in bericht.status["text"], "ohne Internet: bleibt liegen")
empfangen = []


class H(http.server.BaseHTTPRequestHandler):
    def do_PUT(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        empfangen.append((self.path, self.headers["Authorization"], base64.b64decode(b["content"]).decode("utf-8")))
        self.send_response(201)
        self.end_headers()
        self.wfile.write(b"{}")

    def log_message(self, *a):
        pass


s = http.server.HTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=s.serve_forever, daemon=True).start()
bericht.API = f"http://127.0.0.1:{s.server_port}"
bericht._zuletzt.clear()
bericht.anlegen(TMP, "kein-ton", "zweiter", "9.9")
pruef(bericht.senden(TMP) == 2 and not bericht.offen(TMP), "mit Internet: beide hochgeladen, Warteliste leer")
pruef(len(empfangen) == 2 and all(e[0].startswith("/repos/ich/diagnose/contents/tekk-maschine/") and e[1] == "Bearer github_pat_test" for e in empfangen)
      and any("Test äöü" in e[2] for e in empfangen), "landet im richtigen Repository, Ordner tekk-maschine/, Inhalt unversehrt")
pruef(len(os.listdir(os.path.join(TMP, "berichte", "gesendet"))) == 2, "gesendete werden aufgehoben")
for i in range(60):
    bericht._zuletzt.clear()
    bericht.anlegen(TMP, f"art{i}", "x", "9.9")
pruef(len(bericht.offen(TMP)) <= 30, f"Flut wird begrenzt ({len(bericht.offen(TMP))} von 60 angenommen)")
print("Berichte:", "alles in Ordnung" if not fehler else f"{len(fehler)} FEHLER")
sys.exit(1 if fehler else 0)
