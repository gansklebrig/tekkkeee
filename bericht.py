# -*- coding: utf-8 -*-
"""Fehlerberichte: schmiert der Ton ab, hängt die Oberfläche oder stürzt etwas ab, entsteht ein Bericht (was passiert
ist, die Protokolle, der Zustand des Geräts). Er liegt erst in <daten>/berichte/offen und wird – sobald Internet da
ist – in das private Diagnose-Repository auf GitHub geladen, Ordner „tekk-maschine/“. Dort kann Claude ihn lesen.

Die Zugangsdaten sind dieselben wie bei ZynSimple (Zentrale → Extras → „Diagnose automatisch hochladen“:
privates Repository + Fine-grained Token, Recht „Contents: Read and write“), Datei
/zynthian/zynthian-my-data/zynsimple/diagnose.json  = {"repo": "besitzer/name", "token": "github_pat_…"}.
Ohne Einrichtung bleiben die Berichte einfach auf dem Gerät liegen (höchstens 40)."""
import base64
import json
import os
import subprocess
import threading
import time
import urllib.error
import urllib.request

KONF = os.environ.get("TM_DIAGNOSE_KONF", "/zynthian/zynthian-my-data/zynsimple/diagnose.json")
API = os.environ.get("TM_GITHUB_API", "https://api.github.com")
MAX_OFFEN, JE_ART_SEK, JE_TAG = 40, 300, 30
_zuletzt, _heute = {}, [None, 0]
status = {"text": "", "zeit": 0.0, "pause_bis": 0.0}
_sperre = threading.Lock()


def konf():
    try:
        with open(KONF, encoding="utf-8") as f:
            k = json.load(f)
        if k.get("token") and k.get("repo"):
            return k
    except (OSError, ValueError, AttributeError):
        pass
    return None


def _ordner(daten, teil):
    o = os.path.join(daten, "berichte", teil)
    os.makedirs(o, exist_ok=True)
    return o


def offen(daten):
    try:
        return sorted(f for f in os.listdir(_ordner(daten, "offen")) if f.endswith(".txt"))
    except OSError:
        return []


def _aus(cmd, zeit=4):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=zeit).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _ende(pfad, zeilen):
    try:
        with open(pfad, encoding="utf-8", errors="replace") as f:
            return "".join(f.readlines()[-zeilen:]).rstrip()
    except OSError:
        return "(leer)"


def ausgabe_datei(daten):
    """Hierhin schreibt die Ton-Maschine ihre Meldungen (Arbeitsspeicher, damit nie die SD-Karte den Ton bremst)."""
    if os.environ.get("TM_TON_AUSGABE"):
        return os.environ["TM_TON_AUSGABE"]
    return "/dev/shm/tekk-ton-ausgabe.log" if os.path.isdir("/dev/shm") and os.path.exists("/zynthian") else os.path.join(daten, "ton-ausgabe.log")


def geraet_kurz():
    """Schnelle Momentaufnahme (ohne journalctl/dmesg): Soundkarte und Fäden – dauert wenige Millisekunden."""
    teile = []
    try:
        import glob
        for pf in sorted(glob.glob("/proc/asound/card*/pcm*/sub0/status"))[:8]:
            with open(pf) as f:
                t_ = " ".join(f.read().split())
            if t_ and t_ != "closed":
                teile.append(f"{pf[13:]}: {t_[:230]}")
    except OSError:
        pass
    for pid in [p_ for p_ in os.listdir("/proc") if p_.isdigit()]:
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                cmd = f.read().replace(b"\0", b" ").decode("utf-8", "replace")
            if "maschine.py" not in cmd and "jackd" not in cmd:
                continue
            zeilen = []
            for tid in sorted(os.listdir(f"/proc/{pid}/task"))[:24]:
                with open(f"/proc/{pid}/task/{tid}/stat") as f:
                    roh = f.read()
                fn, s_ = roh[roh.index("(") + 1:roh.rindex(")")], roh.rsplit(")", 1)[1].split()
                zeilen.append(f"{fn}:{s_[0]}:{(int(s_[11]) + int(s_[12])) / 100:.1f}s")
            teile.append(f"{cmd[:40]} (PID {pid}): " + " ".join(zeilen))
        except (OSError, ValueError, IndexError):
            continue
    return "\n".join(teile)


def geraet():
    """Was am Gerät gerade los ist – alles, was beim Suchen nach „Ton weg“ hilft."""
    teile = []
    try:
        teile.append("Last: " + open("/proc/loadavg").read().strip())
        mem = dict(z.split(":", 1) for z in open("/proc/meminfo").read().splitlines()[:5])
        teile.append("Speicher frei: " + mem.get("MemAvailable", "?").strip())
    except (OSError, ValueError):
        pass
    try:
        teile.append("Temperatur: %.1f °C" % (int(open("/sys/class/thermal/thermal_zone0/temp").read()) / 1000.0))
    except (OSError, ValueError):
        pass
    # Soundkarte: läuft sie noch, wo steht ihr Zähler? (zeigt, ob der Ton-Server oder die Karte stehen geblieben ist)
    try:
        import glob
        for pf in sorted(glob.glob("/proc/asound/card*/pcm*/sub0/status"))[:8]:
            with open(pf) as f:
                t_ = " ".join(f.read().split())
            if t_ and t_ != "closed":
                teile.append(f"{pf[13:]}: {t_[:230]}")
    except OSError:
        pass
    # die Ton-Maschine selbst und der Ton-Server: was tun ihre Fäden gerade? (R = rechnet, S = wartet, D = hängt an der Karte)
    for name in ("maschine.py", "jackd"):
        try:
            for pid in _aus(["pgrep", "-f", name]).split()[:2]:
                zeilen = []
                for tid in sorted(os.listdir(f"/proc/{pid}/task"))[:24]:
                    with open(f"/proc/{pid}/task/{tid}/stat") as f:
                        s_ = f.read().rsplit(")", 1)[1].split()
                    try:
                        with open(f"/proc/{pid}/task/{tid}/comm") as f:
                            fn = f.read().strip()
                    except OSError:
                        fn = "?"
                    zeilen.append(f"{fn}:{s_[0]}:{(int(s_[11]) + int(s_[12])) // 100}s")
                teile.append(f"{name} (PID {pid}) Fäden [Name:Zustand:Rechenzeit]: " + " ".join(zeilen))
        except (OSError, ValueError, IndexError):
            pass
    if os.path.exists("/zynthian"):
        teile.append("Drosselung (vcgencmd get_throttled): " + _aus(["vcgencmd", "get_throttled"]))
        teile.append("jack2.service: " + _aus(["systemctl", "is-active", "jack2.service"]))
        teile.append("--- JACK, letzte Zeilen ---\n" + _aus(["journalctl", "-u", "jack2", "-n", "25", "--no-pager", "-o", "short-precise"], 6))
        teile.append("--- System-Protokoll, letzte zwei Minuten ---\n" + _aus(["journalctl", "--since", "-2min", "-n", "60", "--no-pager", "-o", "short-precise"], 8)[-5000:])
        teile.append("--- Kern-Meldungen (Ton, USB, Speicher) ---\n" + "\n".join(
            z for z in _aus(["dmesg", "--ctime"], 6).splitlines()[-400:] if any(w in z.lower() for w in ("xrun", "snd", "usb", "oom", "killed", "voltage", "alsa", "jack")))[-3000:])
    return "\n".join(teile)


def anlegen(daten, art, text, version="?", mehr="", schlank=False):
    """Einen Bericht in die Warteliste legen. Gleiche Art höchstens alle fünf Minuten, höchstens 30 am Tag.
    schlank: nur der Text (für die Bewertungen) – ohne Protokolle und Geräte-Auskunft."""
    jetzt = time.time()
    tag = time.strftime("%Y-%m-%d")
    with _sperre:
        if _heute[0] != tag:
            _heute[0], _heute[1] = tag, 0
        if jetzt - _zuletzt.get(art, 0) < JE_ART_SEK or _heute[1] >= JE_TAG:
            return None
        _zuletzt[art] = jetzt
        _heute[1] += 1
    try:
        inhalt = "\n".join([f"Tekk-Maschine {version} · {art}", time.strftime("%Y-%m-%d %H:%M:%S"), "", text, "", mehr]) if schlank else "\n".join([
            f"Tekk-Maschine {version} · {art}", time.strftime("%Y-%m-%d %H:%M:%S"), "", text, "",
            "--- ton.log ---", _ende(os.path.join(daten, "ton.log"), 80), "",
            "--- haenger.log ---", _ende(os.path.join(daten, "haenger.log"), 60), "",
            "--- ton-haenger.log (wo die Ton-Maschine hing) ---", _ende(os.path.join(daten, "ton-haenger.log"), 120), "",
            "--- ton-ausgabe.log (Meldungen der Ton-Maschine und der JACK-Bibliothek) ---", _ende(ausgabe_datei(daten), 60), "",
            "--- Gerät ---", geraet(), "", mehr])
        o = _ordner(daten, "offen")
        for alt in offen(daten)[:-MAX_OFFEN + 1]:
            os.remove(os.path.join(o, alt))
        name = f"{time.strftime('%Y-%m-%d_%H-%M-%S')}_{art}.txt"
        with open(os.path.join(o, name), "w", encoding="utf-8") as f:
            f.write(inhalt[-200000:])
        return name
    except OSError:
        return None


def anlegen_spaeter(daten, art, text, version="?", mehr=""):
    """wie anlegen, aber in einem eigenen Faden – das Sammeln (journalctl, dmesg) darf die Oberfläche nie aufhalten"""
    threading.Thread(target=anlegen, args=(daten, art, text, version, mehr), daemon=True).start()


def _hoch(k, pfad_im_repo, inhalt, nachricht):
    url = f"{API}/repos/{k['repo']}/contents/{urllib.request.quote(pfad_im_repo)}"
    req = urllib.request.Request(url, data=json.dumps({"message": nachricht, "content": base64.b64encode(inhalt).decode()}).encode(), method="PUT", headers={
        "Authorization": f"Bearer {k['token']}", "Accept": "application/vnd.github+json", "User-Agent": "Tekk-Maschine-Bericht",
        "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status


def senden(daten):
    """Alles Wartende hochladen. Gibt die Zahl der gesendeten Berichte zurück; status["text"] sagt, woran es hängt."""
    liste = offen(daten)
    if not liste:
        status["text"] = "nichts zu senden"
        return 0
    k = konf()
    if not k:
        status["text"] = f"{len(liste)} warten – Upload ist nicht eingerichtet (Zentrale → Extras → Diagnose)"
        return 0
    if time.time() < status["pause_bis"]:
        return 0
    gesendet = 0
    for name in liste:
        pfad = os.path.join(_ordner(daten, "offen"), name)
        try:
            with open(pfad, "rb") as f:
                inhalt = f.read()
            try:
                _hoch(k, f"tekk-maschine/{name}", inhalt, f"Tekk-Maschine: {name}")
            except urllib.error.HTTPError as e:
                if e.code != 422:                                 # 422 = liegt schon dort (zweimal gesendet): als erledigt werten
                    raise
            os.replace(pfad, os.path.join(_ordner(daten, "gesendet"), name))
            gesendet += 1
        except urllib.error.HTTPError as e:
            status["text"] = {401: "Token falsch oder abgelaufen", 403: "Token darf nicht schreiben (Contents: Read and write?)",
                              404: "Repository nicht gefunden"}.get(e.code, f"GitHub antwortet mit Fehler {e.code}")
            status["pause_bis"] = time.time() + 1800
            break
        except (urllib.error.URLError, OSError, ValueError):
            status["text"] = f"{len(offen(daten))} warten – kein Internet"
            break
    else:
        status["text"] = f"{gesendet} gesendet"
    alt = sorted(os.listdir(_ordner(daten, "gesendet")))
    for a in alt[:-20]:
        try:
            os.remove(os.path.join(_ordner(daten, "gesendet"), a))
        except OSError:
            pass
    status["zeit"] = time.time()
    return gesendet


AUFTRITT_DATEI = os.environ.get("ZS_AUFTRITT", "/zynthian/zynthian-my-data/auftritt-modus")


def starten(daten):
    """Hintergrund-Faden: jede Minute schauen, ob etwas wartet und Internet da ist.
    Im Auftritts-Modus ruht das Hochladen – die Berichte sammeln sich und gehen danach raus."""
    def lauf():
        time.sleep(20)
        while True:
            try:
                if os.path.exists(AUFTRITT_DATEI):
                    status["text"] = f"{len(offen(daten))} warten – Auftritts-Modus ist an"
                else:
                    senden(daten)
            except Exception:
                pass
            time.sleep(60)
    threading.Thread(target=lauf, daemon=True).start()
