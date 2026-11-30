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
import shutil as _sh  # noqa: E402
_sh.copy(os.environ["TM_PACK_REZEPT"], os.path.join(TMP, "rezept_mit_crc.json"))
print("Rezept")
pruef(all("crc" in k for k in rez["klaenge"]), "jedes Stück hat eine Prüfzahl")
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

print("Ohne GitHub: Stücke vom eigenen Rechner (über die Zentrale)")
import hashlib  # noqa: E402
vorher = {n: hashlib.md5(open(os.path.join(pack.ordner(), n), "rb").read()).hexdigest() for n in os.listdir(pack.ordner()) if n.endswith(".wav")}
for f in os.listdir(pack.ordner()):
    os.remove(os.path.join(pack.ordner(), f))
os.remove(os.environ["TM_PACK_KONF"])                      # kein Schlüssel, kein Repository
pl = pack.plan()
pruef(len(pl["klaenge"]) == len(namen) == pl["gesamt"] and all(set(k) == {"name", "quelle", "ab", "bytes"} for k in pl["klaenge"]), "der Plan nennt je Klang Datei und Bytes")
pruef(pack.stueck_datei("gibt es nicht") is None and pack.stueck_datei("../../etc/passwd") is None, "nur Namen aus dem Rezept werden angenommen")
os.makedirs(pack.eingang(), exist_ok=True)
for i, k in enumerate(pl["klaenge"]):
    roh = open(os.path.join(QUELLE, k["quelle"]), "rb").read()[k["ab"]:k["ab"] + k["bytes"]]
    if i == 0:
        roh = bytes(len(roh))                              # eine andere Fassung der Datei: gleiche Länge, anderer Inhalt
    open(pack.stueck_datei(k["name"]), "wb").write(roh)
ok, text = pack.einlesen()
pruef(not ok and pack.stand()["fertig"] == len(namen) - 1 and "passten nicht" in text, f"ein falsches Stück wird abgewiesen, der Rest genommen: {text}")
k0 = pl["klaenge"][0]
os.makedirs(pack.eingang(), exist_ok=True)
open(pack.stueck_datei(k0["name"]), "wb").write(open(os.path.join(QUELLE, k0["quelle"]), "rb").read()[k0["ab"]:k0["ab"] + k0["bytes"]])
ok, text = pack.einlesen()
jetzt = {n: hashlib.md5(open(os.path.join(pack.ordner(), n), "rb").read()).hexdigest() for n in os.listdir(pack.ordner()) if n.endswith(".wav")}
pruef(ok and jetzt == vorher, f"danach liegen genau dieselben Klänge da wie über GitHub: {text}")
pruef(not os.path.exists(pack.eingang()) and pack.plan()["klaenge"] == [], "der Eingang ist wieder leer, nichts fehlt mehr")

print("Vermessen: ganze Dateien kommen nacheinander, das Gerät schreibt sein eigenes Rezept")
for f in os.listdir(pack.ordner()):
    os.remove(os.path.join(pack.ordner(), f))
open(os.environ["TM_PACK_REZEPT"], "w").write('{"stand": 2, "sha": "", "klaenge": [], "merkmale": {}}')    # ein neues Pack: noch kein Rezept dafür
os.environ["TM_PACK_DIAGNOSE"] = pack.DIAGNOSE = os.path.join(TMP, "diagnose")
os.makedirs(pack.DIAGNOSE)
dateien = []
for wurzel, _, ns in os.walk(QUELLE):
    dateien += [{"pfad": os.path.relpath(os.path.join(wurzel, n), QUELLE), "bytes": os.path.getsize(os.path.join(wurzel, n))} for n in ns]
li = pack.liste(dateien + [{"pfad": "Pack A/liesmich.txt", "bytes": 12}])
pruef(0 < len(li["brauche"]) < len(dateien) and li["andere"] >= 1, f"nur Dateien mit einer Regel müssen zum Gerät ({len(li['brauche'])} von {len(dateien)})")
ergebnis = {}
faden = threading.Thread(target=lambda: ergebnis.update(r=pack.vermessen(warten=20)))
faden.start()
import shutil  # noqa: E402
import time  # noqa: E402
for i, rel in enumerate(li["brauche"]):
    time.sleep(0.2)
    shutil.copy(os.path.join(QUELLE, rel), os.path.join(pack.eingang(), f"{i}.wav.teil"))
    os.replace(os.path.join(pack.eingang(), f"{i}.wav.teil"), os.path.join(pack.eingang(), f"{i}.wav"))
faden.join(60)
ok, text = ergebnis.get("r", (False, "läuft noch"))
jetzt = {n: hashlib.md5(open(os.path.join(pack.ordner(), n), "rb").read()).hexdigest() for n in os.listdir(pack.ordner()) if n.endswith(".wav")}
pruef(ok and jetzt == vorher, f"das Gerät kommt selbst auf dieselben Klänge: {text}")
eigen = json.load(open(pack.eigen_datei()))
pruef([{k: v for k, v in e.items()} for e in eigen["klaenge"]] == rez_neu["klaenge"] if (rez_neu := json.load(open(os.path.join(TMP, "rezept_mit_crc.json")))) else False,
      "sein Rezept gleicht dem des Werkzeugs am Rechner")
pruef(not os.path.exists(pack.eingang()) and not any(n.endswith(".wav") and "Zen" not in n for n in os.listdir(pack.ordner())), "keine ganze Datei bleibt auf dem Gerät liegen")
dt = sorted(os.listdir(pack.DIAGNOSE))
dtext = "".join(open(os.path.join(pack.DIAGNOSE, n), encoding="utf-8").read() for n in dt)
pruef(len(dt) >= 1 and json.loads(dtext)["klaenge"] == eigen["klaenge"] and "RIFF" not in dtext and "ausgelassen" in dtext, "eine Kopie des Rezepts (kein Ton) liegt im Diagnose-Ordner")
klang.neu_lesen()
pruef(klang.pack_da() == len(namen) and klang.merkmal("frei/psy Zen Lead 1") is not None, "die selbst vermessenen Klänge stehen mit Messwerten im Regal")
mf_ = os.path.join(pack.ordner(), "merkmale.json")
pruef(not pack.merkmale_auffrischen(), "Messwerte frisch: nichts wird neu geschrieben")
mz_ = json.load(open(mf_, encoding="utf-8"))
k_ = next(iter(mz_))
mz_[k_] = dict(mz_[k_], ton=1.0, sicher=0.99)
json.dump(mz_, open(mf_, "w", encoding="utf-8"))
pruef(pack.merkmale_auffrischen() and json.load(open(mf_, encoding="utf-8"))[k_]["ton"] != 1.0, "alte Messwerte neben den Klängen (vor dem Update gemessen) werden aus dem Rezept erneuert")
ergebnis.clear()
pack.liste(dateien)
ok, text = pack.vermessen(warten=1)
pruef(not ok and not os.path.exists(pack.eingang()) and "bgebrochen" in (pack.stand()["fehler"] + text), "kommt nichts mehr an, bricht das Vermessen sauber ab")

srv.shutdown()
print()
if fehler:
    print(f"{len(fehler)} Fehler:", *fehler, sep="\n  ")
    sys.exit(1)
print("Pack-Test: alles in Ordnung")
