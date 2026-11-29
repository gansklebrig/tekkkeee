#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Klang-Pack: baut aus den gekauften Packs des Besitzers einzelne Klänge – auf diesem Gerät, für dieses Gerät.

Im öffentlichen Repo der Tekk-Maschine steht nur das REZEPT (samples/pack_rezept.json): aus welcher Datei welche Bytes
gebraucht werden, wie ein- und ausgeblendet wird, und die Messwerte. Die Dateien selbst liegen im privaten Repo des
Besitzers. Mit seinem Schlüssel (Zentrale → System & Updates → Klang-Pack) holt dieses Programm genau die benötigten
Stücke (nur die Bytes, nicht die ganzen Dateien), schneidet sie zu und legt sie nach <daten>/samples/pack.

  pack.py --stand      wie weit ist es? (eine Zeile JSON)
  pack.py --pruefen    kommt der Schlüssel an das Repo?
  pack.py --holen      alles Fehlende holen (lässt sich jederzeit abbrechen und fortsetzen)
"""
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import wave

HIER = os.path.dirname(os.path.abspath(__file__))
DATEN = os.environ.get("TM_DATEN", "/zynthian/zynthian-my-data/tekkmaschine")
KONF = os.environ.get("TM_PACK_KONF", "/zynthian/zynthian-my-data/zynsimple/klaenge.json")
REZEPT = os.environ.get("TM_PACK_REZEPT", os.path.join(HIER, "samples", "pack_rezept.json"))
ROH = os.environ.get("TM_PACK_ROH", "https://raw.githubusercontent.com")
API = os.environ.get("TM_PACK_API", "https://api.github.com")
SPITZE = 0.89


def ordner():
    return os.path.join(os.environ.get("TM_DATEN", DATEN), "samples", "pack")


def konf():
    try:
        with open(KONF, encoding="utf-8") as f:
            k = json.load(f)
        return k if k.get("repo") and k.get("token") else None
    except (OSError, ValueError):
        return None


def rezept():
    try:
        with open(REZEPT, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"klaenge": [], "merkmale": {}, "sha": ""}


def fehlend(r=None):
    r = r or rezept()
    o = ordner()
    return [k for k in r["klaenge"] if not os.path.exists(os.path.join(o, k["name"] + ".wav"))]


def stand():
    r = rezept()
    n = len(r["klaenge"])
    f = len(fehlend(r))
    lauf = {}
    try:
        with open(os.path.join(ordner(), "lauf.json"), encoding="utf-8") as h:
            lauf = json.load(h)
        if time.time() - lauf.get("zeit", 0) > 30:           # läuft nicht mehr (abgebrochen, ausgeschaltet)
            lauf = {}
    except (OSError, ValueError):
        pass
    return {"gesamt": n, "fertig": n - f, "eingerichtet": konf() is not None, "laeuft": bool(lauf), "text": lauf.get("text", ""),
            "fehler": lauf.get("fehler", "")}


def _holen(url, token, bereich=None, zeit=40):
    kopf = {"Authorization": "token " + token, "User-Agent": "tekk-maschine"}
    if bereich:
        kopf["Range"] = f"bytes={bereich[0]}-{bereich[1]}"
    if url.startswith(API):
        kopf["Accept"] = "application/vnd.github.raw"
    with urllib.request.urlopen(urllib.request.Request(url, headers=kopf), timeout=zeit) as a:
        return a.status, a.read()


def _roh_url(repo, sha, quelle):
    return f"{ROH}/{repo}/{sha}/{urllib.parse.quote(quelle)}"


def _api_url(repo, sha, quelle):
    return f"{API}/repos/{repo}/contents/{urllib.parse.quote(quelle)}?ref={sha}"


def pruefen():
    """→ (geht, Text)"""
    k = konf()
    if not k:
        return False, "Noch nicht eingerichtet: Repository und Schlüssel in der Zentrale eintragen"
    r = rezept()
    if not r["klaenge"]:
        return False, "Diese Fassung der Tekk-Maschine bringt kein Rezept mit"
    eins = r["klaenge"][0]
    gut = f"Zugang geht – {len(fehlend(r))} von {len(r['klaenge'])} Klängen fehlen noch"
    try:
        try:
            status, d = _holen(_roh_url(k["repo"], r["sha"], eins["quelle"]), k["token"], (0, 43))
            if status in (200, 206) and d[:4] == b"RIFF":
                return True, gut
        except urllib.error.HTTPError as e:
            if e.code not in (401, 403, 404, 416):
                raise
        # der direkte Weg nimmt den Schlüssel nicht an: über die Schnittstelle fragen, ob der Stand des Rezepts dort liegt
        with urllib.request.urlopen(urllib.request.Request(f"{API}/repos/{k['repo']}/commits/{r['sha']}", headers={
                "Authorization": "token " + k["token"], "User-Agent": "tekk-maschine", "Accept": "application/vnd.github+json"}), timeout=40) as a:
            if a.status == 200:
                return True, gut
        return False, "Die Antwort sieht nicht nach den Pack-Dateien aus"
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            return False, "Der Schlüssel wird abgelehnt – gilt er für dieses Repository (Contents: Read-only)?"
        if e.code == 404:
            return False, "Datei nicht gefunden – stimmt das Repository, und liegen die Packs unverändert darin?"
        return False, f"GitHub antwortet mit Fehler {e.code}"
    except (OSError, ValueError) as e:
        return False, f"Kein Internet oder GitHub nicht erreichbar ({str(e)[:60]})"


def _mono(roh, art, kan, bits):
    import numpy as np
    roh = roh[:len(roh) - len(roh) % (kan * bits // 8)]
    if art == 3 and bits == 32:
        a = np.frombuffer(roh, dtype="<f4").astype(np.float64)
    elif bits == 16:
        a = np.frombuffer(roh, dtype="<i2").astype(np.float64) / 32768
    elif bits == 24:
        b = np.frombuffer(roh, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        a = ((b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)) << 8 >> 8).astype(np.float64) / 8388608
    elif bits == 32:
        a = np.frombuffer(roh, dtype="<i4").astype(np.float64) / 2147483648
    else:
        raise ValueError("unbekanntes Format")
    return a.reshape(-1, kan).mean(axis=1)


def zuschneiden(roh, k):
    """Rohe Bytes eines Stücks → fertiger Klang (mono, ein-/ausgeblendet, auf einheitliche Spitze gebracht) als 16-Bit-Bytes"""
    import numpy as np
    x = _mono(roh, k["art"], k["kan"], k["bits"])
    ne, na = int(k["ein"] * k["rate"]), int(k["aus"] * k["rate"])
    if ne and ne < len(x):
        x[:ne] *= np.linspace(0, 1, ne)
    if na and na < len(x):
        x[len(x) - na:] *= np.linspace(1, 0, na)
    spitze = float(np.abs(x).max()) or 1.0
    return (x / spitze * SPITZE * 32767).astype("<i2").tobytes()


def _schreiben(k, daten16):
    pf = os.path.join(ordner(), k["name"] + ".wav")
    with wave.open(pf + ".teil", "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(k["rate"])
        w.writeframes(daten16)
    os.replace(pf + ".teil", pf)


def _merkmale_schreiben(r):
    da = {k["name"] for k in r["klaenge"] if os.path.exists(os.path.join(ordner(), k["name"] + ".wav"))}
    m = {ken: v for ken, v in r["merkmale"].items() if ken[5:] in da}
    pf = os.path.join(ordner(), "merkmale.json")
    with open(pf + ".teil", "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False)
    os.replace(pf + ".teil", pf)


def holen(melden=None, halt=None, faeden=4):
    """Holt, was fehlt. melden(fertig, gesamt, text) · halt() → True bricht ab. → (ok, Text)"""
    k = konf()
    if not k:
        return False, "Noch nicht eingerichtet"
    r = rezept()
    os.makedirs(ordner(), exist_ok=True)
    for alt in os.listdir(ordner()):                           # Reste eines abgebrochenen Laufs
        if alt.endswith(".teil"):
            try:
                os.remove(os.path.join(ordner(), alt))
            except OSError:
                pass
    offen = fehlend(r)
    gesamt = len(r["klaenge"])
    zustand = {"fertig": gesamt - len(offen), "fehler": "", "ganz": False}
    schloss = threading.Lock()
    ganze = {}                                                 # Ersatzweg: ganze Datei (wenn der Server keine Teilstücke gibt)

    def lauf_schreiben(text, fehler=""):
        try:
            with open(os.path.join(ordner(), "lauf.json"), "w", encoding="utf-8") as h:
                json.dump({"zeit": time.time(), "text": text, "fehler": fehler}, h)
        except OSError:
            pass
        if melden:
            melden(zustand["fertig"], gesamt, text)

    def eins(kl):
        if zustand["fehler"] or (halt and halt()):
            return
        try:
            roh = None
            if not zustand["ganz"]:
                try:
                    status, roh = _holen(_roh_url(k["repo"], r["sha"], kl["quelle"]), k["token"], (kl["ab"], kl["ab"] + kl["bytes"] - 1))
                    if status == 200 and len(roh) > kl["bytes"]:        # ganze Datei bekommen: das Stück selbst herausnehmen
                        roh = roh[kl["ab"]:kl["ab"] + kl["bytes"]]
                except urllib.error.HTTPError as e:
                    if e.code in (401, 403, 404, 416):
                        zustand["ganz"], roh = True, None                # dieser Weg geht hier nicht – über die Schnittstelle versuchen
                    else:
                        raise
            if roh is None:
                with schloss:
                    d = ganze.get(kl["quelle"])
                if d is None:
                    _, d = _holen(_api_url(k["repo"], r["sha"], kl["quelle"]), k["token"], zeit=180)
                    with schloss:
                        ganze.clear()                                  # immer nur eine ganze Datei im Speicher
                        ganze[kl["quelle"]] = d
                roh = d[kl["ab"]:kl["ab"] + kl["bytes"]]
            if len(roh) < kl["bytes"] * 0.98:
                raise ValueError("unvollständig")
            _schreiben(kl, zuschneiden(roh, kl))
            with schloss:
                zustand["fertig"] += 1
                n = zustand["fertig"]
            if n % 5 == 0 or n == gesamt:
                lauf_schreiben(f"Klang-Pack: {n} von {gesamt}")
        except urllib.error.HTTPError as e:
            zustand["fehler"] = ("Der Schlüssel wird abgelehnt" if e.code in (401, 403) else
                                 "Datei im Repository nicht gefunden" if e.code == 404 else f"GitHub-Fehler {e.code}")
        except (OSError, ValueError) as e:
            zustand["fehler"] = f"Abgebrochen: {str(e)[:70]} – später fortsetzen"

    lauf_schreiben(f"Klang-Pack: {zustand['fertig']} von {gesamt}")
    offen.sort(key=lambda kl: (kl["quelle"], kl["ab"]))
    lage = {"i": 0}

    def arbeiter():
        while True:
            with schloss:
                i = lage["i"]
                lage["i"] += 1
            if i >= len(offen) or zustand["fehler"] or (halt and halt()):
                return
            eins(offen[i])

    fl = [threading.Thread(target=arbeiter, daemon=True) for _ in range(max(1, faeden))]
    for f in fl:
        f.start()
    for f in fl:
        f.join()
    _merkmale_schreiben(r)
    try:
        os.remove(os.path.join(ordner(), "lauf.json"))
    except OSError:
        pass
    rest = len(fehlend(r))
    if zustand["fehler"]:
        lauf_schreiben("", zustand["fehler"])
        return False, f"{zustand['fehler']} ({gesamt - rest} von {gesamt} da)"
    if rest:
        return False, f"Angehalten – {gesamt - rest} von {gesamt} Klängen sind da, der Rest kommt beim nächsten Mal"
    return True, f"Klang-Pack vollständig: {gesamt} Klänge"


if __name__ == "__main__":
    was = sys.argv[1] if len(sys.argv) > 1 else "--stand"
    if was == "--stand":
        print(json.dumps(stand(), ensure_ascii=False))
    elif was == "--pruefen":
        ok, text = pruefen()
        print(text)
        sys.exit(0 if ok else 1)
    elif was == "--holen":
        ok, text = holen(melden=lambda f, g, t: print(f"SCHRITT {f}/{g} {t}", flush=True))
        print(text)
        sys.exit(0 if ok else 1)
