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


def eigen_datei():
    return os.path.join(os.environ.get("TM_DATEN", DATEN), "samples", "pack_rezept_eigen.json")


def eingang():
    """Hier legt die Zentrale ab, was der Browser vom Rechner des Besitzers schickt (Stücke oder ganze Dateien) – nur kurz."""
    return os.path.join(ordner(), "eingang")


def rezept():
    """Das mitgelieferte Rezept – ergänzt um das, was auf diesem Gerät selbst vermessen wurde (Namen, die es dort noch nicht gibt)."""
    try:
        with open(REZEPT, encoding="utf-8") as f:
            r = json.load(f)
    except (OSError, ValueError):
        r = {"klaenge": [], "merkmale": {}, "sha": ""}
    try:
        with open(eigen_datei(), encoding="utf-8") as f:
            e = json.load(f)
        da = {k["name"] for k in r["klaenge"]}
        r["klaenge"] = r["klaenge"] + [k for k in e.get("klaenge", []) if k["name"] not in da]
        r["merkmale"] = dict(e.get("merkmale", {}), **r["merkmale"])
    except (OSError, ValueError, KeyError):
        pass
    return r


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
    try:
        wartet = len([x for x in os.listdir(eingang()) if x.endswith((".roh", ".wav"))])
    except OSError:
        wartet = 0
    return {"gesamt": n, "fertig": n - f, "eingerichtet": konf() is not None, "laeuft": bool(lauf), "text": lauf.get("text", ""),
            "fehler": lauf.get("fehler", ""), "wartet": wartet, "eigen": os.path.exists(eigen_datei())}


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


def merkmale_auffrischen():
    """Nach einem Update kann das Rezept neue Messwerte bringen (z. B. besser gemessene Tonhöhen): liegen die Klänge schon da,
    die Messwerte daneben neu schreiben – ohne einen Klang neu zu holen. → True, wenn sich etwas geändert hat"""
    try:
        r = rezept()
        pf = os.path.join(ordner(), "merkmale.json")
        if not os.path.exists(pf):
            return False
        with open(pf, encoding="utf-8") as f:
            jetzt = json.load(f)
        da = {k["name"] for k in r["klaenge"] if os.path.exists(os.path.join(ordner(), k["name"] + ".wav"))}
        soll = {ken: v for ken, v in r["merkmale"].items() if ken[5:] in da}
        if soll == jetzt:
            return False
        _merkmale_schreiben(r)
        return True
    except (OSError, ValueError, KeyError):
        return False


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


# ---------------------------------------------------------------------------------------------
# Ohne GitHub: der Browser am Rechner des Besitzers liest den Pack-Ordner und schickt über die Zentrale (im eigenen WLAN)
#   a) nur die Stücke, die das Rezept braucht  → plan() · einlesen()
#   b) zum Vermessen ganze Dateien, eine nach der anderen → liste() · vermessen()
# ---------------------------------------------------------------------------------------------
def _lauf(text, fehler=""):
    try:
        os.makedirs(ordner(), exist_ok=True)
        with open(os.path.join(ordner(), "lauf.json"), "w", encoding="utf-8") as h:
            json.dump({"zeit": time.time(), "text": text, "fehler": fehler}, h)
    except OSError:
        pass


def _lauf_ende():
    try:
        os.remove(os.path.join(ordner(), "lauf.json"))
    except OSError:
        pass


def stueck_datei(name):
    """Wohin ein hochgeladenes Stück gehört – nur für Namen, die im Rezept stehen (sonst None)"""
    if not any(k["name"] == name for k in rezept()["klaenge"]):
        return None
    return os.path.join(eingang(), name + ".roh")


def plan():
    """Was fehlt noch? → für den Browser: aus welcher Datei welche Bytes"""
    r = rezept()
    return {"gesamt": len(r["klaenge"]), "klaenge": [{"name": k["name"], "quelle": k["quelle"], "ab": k["ab"], "bytes": k["bytes"]} for k in fehlend(r)]}


def einlesen():
    """Die hochgeladenen Stücke prüfen (Länge, Prüfzahl), zuschneiden, ablegen – und den Eingang leeren. → (ok, Text)"""
    import zlib
    r = rezept()
    gut = falsch = 0
    offen = fehlend(r)
    for i, k in enumerate(offen):
        pf = os.path.join(eingang(), k["name"] + ".roh")
        if not os.path.exists(pf):
            continue
        try:
            with open(pf, "rb") as f:
                roh = f.read()
            if len(roh) != k["bytes"] or ("crc" in k and zlib.crc32(roh) & 0xFFFFFFFF != k["crc"]):
                falsch += 1                                    # andere Fassung der Datei: lieber kein Klang als ein falscher
            else:
                _schreiben(k, zuschneiden(roh, k))
                gut += 1
        except (OSError, ValueError):
            falsch += 1
        try:
            os.remove(pf)
        except OSError:
            pass
        if i % 10 == 0:
            _lauf(f"Klang-Pack: schneide zu … {i + 1} von {len(offen)}")
    _aufraeumen()
    _merkmale_schreiben(r)
    _lauf_ende()
    rest = len(fehlend(r))
    text = f"{gut} Klänge neu" + (f", {falsch} passten nicht zum Rezept (andere Fassung der Datei?)" if falsch else "") + \
        (f" · {rest} fehlen noch" if rest else f" · Klang-Pack vollständig: {len(r['klaenge'])} Klänge")
    return falsch == 0, text


def _aufraeumen():
    try:
        for n in os.listdir(eingang()):
            os.remove(os.path.join(eingang(), n))
        os.rmdir(eingang())
    except OSError:
        pass


def _werkzeug():
    sys.path.insert(0, os.path.join(HIER, "werkzeug"))
    import pack_rezept
    return pack_rezept


def liste(dateien):
    """dateien = [{"pfad": "Pack/…/x.wav", "bytes": n}, …] wie der Browser sie im gewählten Ordner sieht.
    → welche davon zum Vermessen gebraucht werden, in der Reihenfolge, in der sie kommen sollen. Merkt sich die Liste im Eingang."""
    pr = _werkzeug()
    gebraucht = sorted([d for d in dateien if pr.gebraucht(str(d.get("pfad", "")))], key=lambda d: pr.ordnung(d["pfad"]))
    andere = sorted(os.path.basename(str(d.get("pfad", ""))) for d in dateien if not pr.gebraucht(str(d.get("pfad", ""))))
    os.makedirs(eingang(), exist_ok=True)
    for n in os.listdir(eingang()):
        os.remove(os.path.join(eingang(), n))
    with open(os.path.join(eingang(), "liste.json"), "w", encoding="utf-8") as f:
        json.dump({"dateien": [{"pfad": d["pfad"], "bytes": int(d.get("bytes", 0))} for d in gebraucht], "andere": andere}, f, ensure_ascii=False)
    return {"brauche": [d["pfad"] for d in gebraucht], "bytes": sum(int(d.get("bytes", 0)) for d in gebraucht), "andere": len(andere)}


def vermessen(warten=180):
    """Läuft, während der Browser die Dateien der Liste schickt (eingang/<nr>.wav): jede vermessen, ihre Klänge schneiden, Datei löschen.
    Am Ende steht das eigene Rezept (ohne einen Ton) im Daten-Ordner – und, wenn es den Diagnose-Ordner gibt, eine Kopie dort."""
    import zlib
    pr = _werkzeug()
    try:
        with open(os.path.join(eingang(), "liste.json"), encoding="utf-8") as f:
            li = json.load(f)
    except (OSError, ValueError):
        return False, "Keine Liste – erst den Ordner wählen"
    r = pr.Rezept("eigen")
    n = len(li["dateien"])
    for i, d in enumerate(li["dateien"]):
        pf = os.path.join(eingang(), f"{i}.wav")
        t0 = time.time()
        while not os.path.exists(pf):
            _lauf(f"Vermessen: warte auf Datei {i + 1} von {n}")
            if time.time() - t0 > warten:
                _aufraeumen()
                _lauf("", "Abgebrochen: es kam keine Datei mehr an – bitte den Ordner noch einmal wählen")
                return False, "abgebrochen"
            time.sleep(0.3)
        _lauf(f"Vermessen: {i + 1} von {n} · {os.path.basename(d['pfad'])[:40]}")
        try:
            for k in r.nimm(d["pfad"], pf):
                with open(pf, "rb") as f:
                    f.seek(k["ab"])
                    roh = f.read(k["bytes"])
                if zlib.crc32(roh) & 0xFFFFFFFF == k["crc"]:
                    _schreiben(k, zuschneiden(roh, k))
        except Exception as e:                                 # eine kaputte Datei hält die anderen nicht auf
            r.ausgelassen.append(f"{os.path.basename(d['pfad'])} ({type(e).__name__}: {str(e)[:60]})")
        try:
            os.remove(pf)
        except OSError:
            pass
    fertig = r.fertig()
    fertig["ausgelassen"] = r.ausgelassen + li.get("andere", [])
    fertig["zeit"] = time.strftime("%Y-%m-%d %H:%M")
    with open(eigen_datei() + ".teil", "w", encoding="utf-8") as f:
        json.dump(fertig, f, ensure_ascii=False)
    os.replace(eigen_datei() + ".teil", eigen_datei())
    _aufraeumen()
    _merkmale_schreiben(rezept())
    _diagnose(fertig)
    _lauf_ende()
    return True, f"Vermessen fertig: {len(fertig['klaenge'])} Klänge aus {n} Dateien · {len(fertig['ausgelassen'])} Dateien ohne Regel"


DIAGNOSE = os.environ.get("TM_PACK_DIAGNOSE", "/zynthian/zynthian-my-data/dj/MUSIK gekauft/_Diagnose")


def _diagnose(fertig):
    """Das Ergebnis des Vermessens (Dateinamen, Schnittstellen, Messwerte – kein Ton) in den Diagnose-Ordner: von dort geht es,
    wenn der Besitzer das Hochladen eingerichtet hat, in sein privates Diagnose-Repository. So lassen sich die Regeln verbessern."""
    if not os.path.isdir(DIAGNOSE):
        return
    text = json.dumps(fertig, ensure_ascii=False, separators=(",", ":"))
    marke = time.strftime("%Y%m%d-%H%M%S")
    teile = [text[i:i + 600000] for i in range(0, len(text), 600000)]
    for i, teil in enumerate(teile):
        try:
            with open(os.path.join(DIAGNOSE, f"klangpack-vermessung-{marke}-{i + 1}von{len(teile)}.txt"), "w", encoding="utf-8") as f:
                f.write(teil)
        except OSError:
            return


if __name__ == "__main__":
    was = sys.argv[1] if len(sys.argv) > 1 else "--stand"
    if was == "--plan":
        print(json.dumps(plan(), ensure_ascii=False))
        sys.exit(0)
    if was == "--stueck":
        print(stueck_datei(sys.argv[2]) or "")
        sys.exit(0)
    if was == "--einlesen":
        ok, text = einlesen()
        print(text)
        sys.exit(0 if ok else 1)
    if was == "--liste":
        print(json.dumps(liste(json.load(sys.stdin)), ensure_ascii=False))
        sys.exit(0)
    if was == "--vermessen":
        ok, text = vermessen()
        print(text)
        sys.exit(0 if ok else 1)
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
