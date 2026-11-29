#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Klang-Pack: Rezept schreiben (aus einem nachgemachten Pack), über einen nachgemachten GitHub-Server holen, zuschneiden,
einbinden – auch mit Abbruch mittendrin und ohne Teilstück-Abruf. Braucht kein Internet.   python3 tests/pack_test.py"""
import http.server
import json
import os
import re
import struct
import sys
import tempfile
import threading
import urllib.parse

import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "werkzeug"))
TMP = tempfile.mkdtemp(prefix="tekk-pack-")
QUELLE, DATEN = os.path.join(TMP, "repo"), os.path.join(TMP, "daten")
os.makedirs(os.path.join(QUELLE, "Pack A"))
os.makedirs(DATEN)
os.environ.update(TM_DATEN=DATEN, TM_PACK_KONF=os.path.join(TMP, "klaenge.json"), TM_PACK_REZEPT=os.path.join(TMP, "rezept.json"),
                  TM_PACK_ROH="http://127.0.0.1:8739", TM_PACK_API="http://127.0.0.1:8739", no_proxy="127.0.0.1", NO_PROXY="127.0.0.1")

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


def wav(pfad, x, rate=44100, bits=24, kan=2, gleit=False):
    x = np.repeat(np.asarray(x, dtype=np.float64)[:, None], kan, axis=1).reshape(-1)
    if gleit:
        roh, art, bits = x.astype("<f4").tobytes(), 3, 32
    elif bits == 24:
        g = (x * 8388607).astype(np.int32)
        roh, art = b"".join(struct.pack("<i", int(v))[:3] for v in g), 1
    else:
        roh, art = (x * 32767).astype("<i2").tobytes(), 1
    kopf = struct.pack("<4sI4s4sIHHIIHH", b"RIFF", 36 + len(roh) + 12, b"WAVE", b"fmt ", 16, art, kan, rate, rate * kan * bits // 8, kan * bits // 8, bits)
    with open(pfad, "wb") as f:                                   # mit einem fremden Abschnitt vor den Daten, wie ihn manche Programme schreiben
        f.write(kopf + b"LIST" + struct.pack("<I", 4) + b"abcd" + b"data" + struct.pack("<I", len(roh)) + roh)


r = np.random.default_rng(1)
t = np.arange(44100 * 4) / 44100
lead = np.zeros(len(t))
for i, f in enumerate([220, 330, 277, 440, 196, 523, 262, 392]):       # acht deutlich getrennte Töne
    a = int(i * 0.5 * 44100)
    n = int(0.3 * 44100)
    lead[a:a + n] += 0.7 * np.sin(2 * np.pi * f * t[:n]) * np.exp(-t[:n] / 0.12)
wav(os.path.join(QUELLE, "Pack A", "05 Nasty Lead 1.wav"), lead)
wav(os.path.join(QUELLE, "Pack A", "160 Cyber FX 1.wav"), 0.5 * r.standard_normal(20000) * np.exp(-np.arange(20000) / 4000), gleit=True)
wav(os.path.join(QUELLE, "Pack A", "70 Creepy Ambience 1.wav"), 0.3 * np.sin(2 * np.pi * 110 * np.arange(44100 * 8) / 44100), bits=16, kan=1)
wav(os.path.join(QUELLE, "Pack A", "234 Bassline 1.wav"), lead)

import pack_rezept  # noqa: E402
pack_rezept.ZIEL = os.environ["TM_PACK_REZEPT"]
sys.argv = ["pack_rezept.py", QUELLE, "abc123"]
pack_rezept.main()
rez = json.load(open(os.environ["TM_PACK_REZEPT"]))
namen = [k["name"] for k in rez["klaenge"]]
print("Rezept")
pruef(sum(n.startswith("psy Zen Lead") for n in namen) == 3 and "psy Zen FX 1" in namen and "atmo Zen 1" in namen, f"Stücke gefunden und benannt ({', '.join(namen)})")
pruef(not any("Bass" in k["quelle"] for k in rez["klaenge"]), "Basslinien bleiben draußen")
pruef("RIFF" not in open(os.environ["TM_PACK_REZEPT"]).read() and os.path.getsize(os.environ["TM_PACK_REZEPT"]) < 5000, "im Rezept steht kein Ton, nur Stellen und Messwerte")

anfragen = {"n": 0, "teil": 0, "modus": "bereich", "stopp_nach": 0}


class Server(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        anfragen["n"] += 1
        if self.headers.get("Authorization") != "token github_pat_RICHTIG":
            self.send_response(401)
            return self.end_headers()
        if anfragen["stopp_nach"] and anfragen["n"] > anfragen["stopp_nach"]:
            self.send_response(500)
            return self.end_headers()
        p = urllib.parse.unquote(self.path.split("?")[0])
        api = p.startswith("/repos/")
        if not api and anfragen["modus"] == "nur-api":
            self.send_response(404)
            return self.end_headers()
        if api and "/commits/" in p:
            d = b'{"sha": "abc123"}'
            self.send_response(200)
            self.send_header("Content-Length", str(len(d)))
            self.end_headers()
            return self.wfile.write(d)
        rel = p.split("/contents/", 1)[1] if api else p.split("/", 4)[4]
        d = open(os.path.join(QUELLE, rel), "rb").read()
        m = re.match(r"bytes=(\d+)-(\d+)", self.headers.get("Range", ""))
        if m and not api:
            d = d[int(m.group(1)):int(m.group(2)) + 1]
            anfragen["teil"] += 1
            self.send_response(206)
        else:
            self.send_response(200)
        self.send_header("Content-Length", str(len(d)))
        self.end_headers()
        self.wfile.write(d)


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8739), Server)
threading.Thread(target=srv.serve_forever, daemon=True).start()

import klang  # noqa: E402
import pack  # noqa: E402

print("Holen")
pruef(pack.pruefen()[0] is False and "eingerichtet" in pack.pruefen()[1], "ohne Schlüssel: klare Auskunft")
json.dump({"repo": "ich/meins", "token": "github_pat_FALSCH"}, open(os.environ["TM_PACK_KONF"], "w"))
pruef("abgelehnt" in pack.pruefen()[1], "falscher Schlüssel: „wird abgelehnt“")
json.dump({"repo": "ich/meins", "token": "github_pat_RICHTIG"}, open(os.environ["TM_PACK_KONF"], "w"))
pruef(pack.pruefen()[0], pack.pruefen()[1])
anfragen.update(n=0, stopp_nach=2)
ok, text = pack.holen(faeden=1)
pruef(not ok and 0 < pack.stand()["fertig"] < len(namen), f"Abbruch mittendrin: {text}")
anfragen.update(n=0, stopp_nach=0, teil=0)
ok, text = pack.holen()
pruef(ok and pack.stand()["fertig"] == len(namen) and anfragen["n"] < len(namen), f"Fortsetzen holt nur den Rest ({anfragen['n']} Abrufe): {text}")
pruef(anfragen["teil"] == anfragen["n"], "es werden nur die benötigten Bytes geholt, nicht die ganzen Dateien")
klang.neu_lesen()
pruef(klang.pack_da() == len(namen) and "frei/psy Zen FX 1" in klang.auswahl("psy"), "die Klänge stehen im Regal (Gruppe Psy)")
x = klang.wav_lesen(klang.frei_pfad("psy Zen Lead 1"), 48000)
pruef(0.8 < float(np.abs(x).max()) < 0.95 and abs(x[0]) < 0.01, "zugeschnitten: volle Aussteuerung, weich eingeblendet")
pruef(klang.merkmal("frei/psy Zen Lead 1") is not None and klang.merkmal("frei/kick Tek") is not None, "Messwerte von Pack und Werk nebeneinander")
werk = [n for n in klang.frei_liste() if not n.startswith(("psy Zen", "atmo Zen"))]
pruef(klang.frei_slot(werk[-1]) < klang.frei_slot("atmo Zen 1"), "Pack-Klänge liegen hinter den mitgelieferten – deren Plätze bleiben")

print("Ohne Teilstück-Abruf (Ersatzweg)")
for f in os.listdir(pack.ordner()):
    os.remove(os.path.join(pack.ordner(), f))
anfragen.update(n=0, teil=0, modus="nur-api")
pruef(pack.pruefen()[0], "die Zugangs-Prüfung kommt auch dann durch (fragt die Schnittstelle)")
ok, text = pack.holen(faeden=1)
pruef(ok and anfragen["teil"] == 0, f"geht auch über ganze Dateien: {text}")

srv.shutdown()
print()
if fehler:
    print(f"{len(fehler)} Fehler:", *fehler, sep="\n  ")
    sys.exit(1)
print("Pack-Test: alles in Ordnung")
