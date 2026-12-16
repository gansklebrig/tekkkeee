# -*- coding: utf-8 -*-
"""
Tekk-Maschine – nach Updates suchen, laden, installieren und aufräumen.

Ein Update holt die neue Version von github.com/gansklebrig/tekkkeee (Kanal „stabil“ = nur Versionen mit grünen
Tests, „test“ = immer das Neueste), installiert sie mit install.sh und startet Tekk-Maschine neu.

Geladene Updates liegen in  <daten>/updates/tekk-<version>.zip  (während des Ladens „.teil“).
Daraus ergibt sich beim Aufräumen:
  • eine fertige ZIP der neuesten Version, die noch nicht installiert ist → Installation wurde abgebrochen,
    sie kann ohne neues Herunterladen fortgesetzt werden
  • ZIPs von installierten oder älteren Versionen, „.teil“-Reste, alte Entpack-Ordner in /tmp,
    und der Paket-Zwischenspeicher von apt → können weg
"""
import glob
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile

import zg

HIER = os.path.dirname(os.path.abspath(__file__))           # /zynthian/zynthian-my-data/tekk-maschine
DATEN = os.environ.get("TM_DATEN", "/zynthian/zynthian-my-data/tekkmaschine")
def _repo_datei():
    """Das GitHub-Repository steht in der Datei REPO (eine Zeile „besitzer/name“) – so lässt es sich ohne Code ändern."""
    try:
        with open(os.path.join(HIER, "REPO"), encoding="utf-8") as f:
            r = f.read().strip()
        return r if r.count("/") == 1 and " " not in r else None
    except OSError:
        return None


REPO = _repo_datei() or "gansklebrig/tekkkeee"
CACHE = os.path.join(DATEN, "updates")
UA = {"User-Agent": "TekkMaschine-Updater"}
LOG = os.path.join(CACHE, "update.log")                     # auf der Karte: ist /tmp voll, käme sonst keine Zeile mehr an
ENTPACK = os.path.join(CACHE, "entpackt")                   # auf der Karte, NICHT in /tmp: /tmp liegt im Arbeitsspeicher und ist für 150 MB Klänge zu klein


def blob_sha(pfad):
    """Git-Prüfsumme einer Datei (dieselbe, die GitHub in seiner Dateiliste nennt) – so erkennt man, was sich geändert hat."""
    import hashlib
    h = hashlib.sha1()
    h.update(b"blob %d\0" % os.path.getsize(pfad))
    with open(pfad, "rb") as f:
        while True:
            b = f.read(1 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def platz_pruefen(ordner, noetig):
    """Reicht der Platz dort? Sonst eine Meldung, die sagt wo es fehlt und wie viel da ist."""
    try:
        frei = shutil.disk_usage(ordner).free
    except OSError:
        return
    if frei < noetig:
        raise RuntimeError(f"Zu wenig Platz in {ordner}: {groesse_text(frei)} frei, {groesse_text(noetig)} nötig")


def platz_machen(ordner, noetig):
    """Platz vor dem Laden und vor dem Entpacken: Kann es die gemeinsame Bibliothek (ab ZynSimple 11.72), räumt sie dabei
    alte Installationsdateien weg (Regel „laufende + eine vorige Fassung“, Schalter „Nach Updates aufräumen“ – alles dort).
    Sonst wie bisher: nur nachsehen und sagen, wo es fehlt."""
    zu = getattr(zg, "update", None) if zg.da else None
    if zu is not None and hasattr(zu, "platz_schaffen"):
        try:
            return zu.platz_schaffen(ordner, noetig, "Tekk-Maschine", app=zg_app())
        except Exception as e:                                  # nie an einem Aufräumversuch scheitern
            print(f"Platz schaffen ging nicht ({e!r}) – nur nachsehen", flush=True)
    return platz_pruefen(ordner, noetig)
APT_CACHE = "/var/cache/apt/archives"


def ver(s):
    try:
        return tuple(int(x) for x in str(s).strip().lstrip("v").split("."))
    except ValueError:
        return (0,)


def installiert():
    try:
        with open(os.path.join(HIER, "VERSION"), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return "?"


def kanal():
    """(repo, zweig) – Einstellung „Update-Kanal“."""
    try:
        with open(os.path.join(DATEN, "einstellungen.json"), encoding="utf-8") as f:
            s = json.load(f)
    except (OSError, ValueError):
        s = {}
    return s.get("update_repo") or REPO, "main" if s.get("update_kanal", "stabil") == "test" else "stabil"


def _holen_alles(url, timeout=20, grenze=8_000_000):
    with urllib.request.urlopen(urllib.request.Request(url, headers=dict(UA, Accept="application/vnd.github+json")), timeout=timeout) as r:
        return r.read(grenze).decode("utf-8", "replace")


def _holen(url, timeout=10):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read(64).decode("utf-8", "replace").strip()


def pruefen(timeout=10):
    """→ {installiert, neueste, verfuegbar, fehler, zweig}"""
    repo, zweig = kanal()
    raus = {"installiert": installiert(), "neueste": None, "verfuegbar": False, "fehler": None, "zweig": zweig,
            "zeit": time.time()}
    try:
        try:
            neu = _holen(f"https://raw.githubusercontent.com/{repo}/{zweig}/VERSION?t={int(time.time())}", timeout)
        except urllib.error.HTTPError as e:
            if e.code != 404 or zweig == "main":
                raise
            zweig = raus["zweig"] = "main"
            neu = _holen(f"https://raw.githubusercontent.com/{repo}/main/VERSION?t={int(time.time())}", timeout)
        raus["neueste"] = neu
        raus["verfuegbar"] = ver(neu) > ver(raus["installiert"])
    except urllib.error.HTTPError as e:
        raus["fehler"] = f"GitHub antwortet mit Fehler {e.code}"
    except Exception:
        raus["fehler"] = "Kein Internet oder GitHub nicht erreichbar"
    return raus


# ---------------------------------------------------------------------------------------------------------
# Bestand: was liegt herum?
# ---------------------------------------------------------------------------------------------------------
def _groesse(p):
    try:
        if os.path.isdir(p):
            return sum(os.path.getsize(os.path.join(w, f)) for w, _, fs in os.walk(p) for f in fs)
        return os.path.getsize(p)
    except OSError:
        return 0


def zip_version(p):
    """Version in einer Tekk-Maschinen-ZIP (None = kaputt oder keine solche ZIP)."""
    try:
        with zipfile.ZipFile(p) as z:
            if z.testzip() is not None:
                return None
            namen = z.namelist()
            if not any(n.endswith("tekk.py") for n in namen):
                return None
            for n in namen:
                if n.count("/") <= 1 and n.endswith("VERSION"):
                    return z.read(n).decode("utf-8", "replace").strip()
    except Exception:                 # auch zlib.error, EOFError, KeyError … – jede beschädigte Datei gilt als beschädigt (und lässt sich
        return None                   # aufräumen); bis 1.32 blieb die Update-Suche dann für immer auf „sucht …“ stehen
    return None


def bestand(neueste=None):
    """→ {"bereit": (pfad, version) | None, "weg": [(pfad, groesse, grund)]}"""
    jetzt = ver(installiert())
    bereit = None
    weg = []
    for p in sorted(glob.glob(os.path.join(CACHE, "*"))):
        if p.endswith(".teil"):
            weg.append((p, _groesse(p), "abgebrochener Download"))
            continue
        if not p.endswith(".zip"):
            continue
        v = zip_version(p)
        if v is None:
            weg.append((p, _groesse(p), "beschädigte Datei"))
        elif ver(v) <= jetzt:
            weg.append((p, _groesse(p), f"Version {v} ist schon installiert"))
        elif neueste and ver(v) < ver(neueste):
            weg.append((p, _groesse(p), f"Version {v} ist überholt"))
        elif bereit is None or ver(v) > ver(bereit[1]):
            if bereit:
                weg.append((bereit[0], _groesse(bereit[0]), f"Version {bereit[1]} ist überholt"))
            bereit = (p, v)
    # Entpack-Reste früherer Updates (älter als eine Stunde, damit nichts Laufendes erwischt wird)
    for p in glob.glob(os.path.join(tempfile.gettempdir(), "tekk-update-*")) + glob.glob(os.path.join(ENTPACK, "tekk-update-*")):
        try:
            if time.time() - os.path.getmtime(p) > 3600:
                weg.append((p, _groesse(p), "Entpack-Rest eines früheren Updates"))
        except OSError:
            pass
    # Paket-Zwischenspeicher (von der Installation von pygame & Co.)
    debs = glob.glob(os.path.join(APT_CACHE, "*.deb"))
    if debs:
        weg.append((APT_CACHE, sum(_groesse(d) for d in debs), f"Paket-Zwischenspeicher ({len(debs)} Pakete)"))
    return {"bereit": bereit, "weg": weg}


def aufraeumen(weg):
    frei = 0
    for p, g, _ in weg:
        try:
            if p == APT_CACHE:
                subprocess.call(["apt-get", "clean"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
            elif os.path.isdir(p):
                shutil.rmtree(p)
            else:
                os.remove(p)
            frei += g
        except (OSError, subprocess.TimeoutExpired):
            pass
    return frei


def groesse_text(n):
    for e, f in (("GB", 1e9), ("MB", 1e6), ("kB", 1e3)):
        if n >= f:
            return f"{n / f:.1f} {e}".replace(".", ",")
    return f"{n} B"


# ---------------------------------------------------------------------------------------------------------
# Laden und Installieren (läuft in einem Faden; Fortschritt in self.stand)
# ---------------------------------------------------------------------------------------------------------
STAND_DATEI = os.environ.get("TM_UPDATE_STAND", "/dev/shm/tekk-update.json" if os.path.isdir("/dev/shm") else os.path.join(DATEN, "update-stand.json"))


def stand_von_aussen():
    """Läuft gerade ein Update in einem anderen Prozess (von der Zentrale gestartet)? → Stand oder None"""
    try:
        with open(STAND_DATEI, encoding="utf-8") as f:
            s = json.load(f)
        if s.get("pid") != os.getpid() and time.time() - float(s.get("zeit", 0)) < 8 and (s.get("aktiv") or s.get("fertig")):
            return s
    except (OSError, ValueError):
        pass
    return None


def gesperrt():
    """→ (gesperrt, Grund): Auftritts-Modus oder „Updates für heute sperren“ – dann wird nichts geladen und nichts installiert."""
    if zg.da:
        try:
            return zg.auftritt.updates_gesperrt()
        except Exception:
            pass
    datei = os.environ.get("ZS_AUFTRITT", "/zynthian/zynthian-my-data/auftritt-modus")
    return (True, "Auftritts-Modus") if os.path.exists(datei) else (False, "")


def nach_update_aufraeumen():
    """Nach jedem Update nach alten Installationsdateien suchen und aufräumen – das macht die gemeinsame Bibliothek
    (ab ZynSimple 11.72) nebenher in ihrem eigenen Faden: Schalter „Nach Updates aufräumen“ (Standard an) und die Regel
    „laufende + eine vorige Fassung“ stehen dort, hier wird nur angestoßen. Der ZIP-Weg des gemeinsamen Updaters räumt
    selbst auf; nötig ist das nur auf dem eigenen sparsamen Weg (aktualisieren.py --jetzt, so ruft die Zentrale an).
    Fehlt die neue Bibliothek, bleibt alles wie bisher."""
    zu = getattr(zg, "update", None) if zg.da else None
    if zu is None or not hasattr(zu, "auto_aufraeumen_nebenher"):
        return False
    try:
        zu.auto_aufraeumen_nebenher("Tekk-Maschine", app=zg_app())
        return True
    except Exception as e:
        print(f"Aufräumen nach dem Update ging nicht ({e!r})", flush=True)
        return False


def zg_app():
    """Die Tekk-Maschine für den gemeinsamen Updater (gleiche Ordner, gleiche ZIP-Namen tekk-<version>.zip wie bisher)."""
    return zg.update.App("tekk", REPO, HIER, DATEN, "tekk.py", dienst="tekk-maschine", user_agent=UA["User-Agent"])


class Updater:
    """Laden und Installieren im Faden; Fortschritt in self.stand (das Update-Bild mit der Gans liest ihn, auch über
    STAND_DATEI, wenn das Update von der Zentrale kommt).
    Mit der gemeinsamen Bibliothek: zyngemeinsam.update.Updater(app, teilweise=True) – erst sparsam (nur Geändertes, per
    Git-Prüfsumme), sonst das ganze ZIP; er beachtet den Auftritts-Modus und „Updates für heute sperren“. Ohne Bibliothek
    der eigene Weg wie bis 1.16 (mit derselben Sperre)."""

    def __init__(self):
        self.stand = {"aktiv": False, "phase": "", "anteil": 0.0, "text": "", "fehler": None, "fertig": False}
        self.lock = threading.Lock()
        self.gemeinsam = None
        if zg.da and not os.environ.get("TM_UPDATE_EIGEN"):
            try:
                self.gemeinsam = zg.update.Updater(zg_app(), stand_datei=STAND_DATEI, ohne_systemd=bool(os.environ.get("TM_OHNE_SYSTEMD")),
                                                   teilweise=True)
                self.stand = self.gemeinsam.stand         # dasselbe Wörterbuch: die Oberfläche liest es wie bisher
            except Exception as e:
                print(f"Gemeinsamer Updater geht nicht ({e!r}) – eigener Weg", flush=True)
                self.gemeinsam = None

    def _setzen(self, **k):
        with self.lock:
            self.stand.update(k)
            jetzt = time.time()
            if jetzt - getattr(self, "_geschrieben", 0) > 0.3 or "aktiv" in k or "fertig" in k or "fehler" in k:
                self._geschrieben = jetzt                       # auch für die laufende Oberfläche sichtbar, wenn das Update von außen
                try:                                            # (Zentrale) angestoßen wurde: sie zeigt dann das Update-Bild
                    with open(STAND_DATEI + ".neu", "w", encoding="utf-8") as f:
                        json.dump(dict(self.stand, zeit=jetzt, pid=os.getpid()), f)
                    os.replace(STAND_DATEI + ".neu", STAND_DATEI)
                except OSError:
                    pass

    def starten(self, version, bereit=None):
        if self.stand["aktiv"]:
            return
        g, grund = gesperrt()
        if g:
            self._setzen(fehler=f"gesperrt: {grund}")
            return
        if self.gemeinsam is not None:
            self._reste_in_tmp()
            self.gemeinsam.starten(version, bereit)
            return
        self._setzen(aktiv=True, phase="laden", anteil=0.0, text="", fehler=None, fertig=False)
        threading.Thread(target=self._lauf, args=(version, bereit), daemon=True).start()

    def _lauf(self, version, bereit):
        try:
            if not bereit:
                # erst der sparsame Weg: nur laden, was sich geändert hat (Klänge bleiben, wie sie sind). Klappt das nicht
                # (GitHub gibt die Dateiliste nicht her, etwas passt nicht), kommt wie früher das ganze Paket.
                try:
                    fertig = self._laden_teilweise()
                except Exception as e:
                    fertig = None
                    self.hinweis = f"Teil-Update ging nicht ({type(e).__name__}: {str(e)[:120]}) – lade das ganze Paket"
                    self._setzen(text=self.hinweis)
                    print(self.hinweis, flush=True)
                if fertig:
                    return self._starten_install(*fertig)
            pfad = bereit or self._laden(version)
            self._installieren(pfad)
        except Exception as e:
            self._setzen(aktiv=False, fehler=str(e))

    def _laden_teilweise(self):
        """Dateiliste von GitHub holen, mit dem installierten Stand vergleichen, nur Geändertes laden. → (Quellordner, Arbeitsordner)"""
        repo, zweig = kanal()
        self._setzen(phase="laden", anteil=0.0, text="Vergleiche mit dem installierten Stand")
        # erst den genauen Stand (Commit) des Zweigs festhalten: Liste und Dateien kommen dann garantiert aus demselben Stand –
        # über den Zweignamen liefert GitHub Dateien bis zu fünf Minuten lang noch aus dem alten
        try:
            stand = json.loads(_holen_alles(f"https://api.github.com/repos/{repo}/commits/{zweig}"))["sha"]
        except Exception:
            if zweig == "main":
                raise
            stand = json.loads(_holen_alles(f"https://api.github.com/repos/{repo}/commits/main"))["sha"]
        if not re.fullmatch(r"[0-9a-f]{40}", str(stand)):
            raise RuntimeError("Stand nicht lesbar")
        liste = json.loads(_holen_alles(f"https://api.github.com/repos/{repo}/git/trees/{stand}?recursive=1"))
        if liste.get("truncated") or not liste.get("tree"):
            raise RuntimeError("Dateiliste unvollständig")
        dateien = [e for e in liste["tree"] if e.get("type") == "blob" and not e["path"].startswith(("tests/", ".github/"))
                   and ".." not in e["path"].split("/") and not e["path"].startswith("/")]
        if not any(e["path"] == "install.sh" for e in dateien) or not any(e["path"] == "tekk.py" for e in dateien):
            raise RuntimeError("Dateiliste passt nicht")
        shutil.rmtree(ENTPACK, ignore_errors=True)
        os.makedirs(ENTPACK, exist_ok=True)
        platz_machen(ENTPACK, sum(int(e.get("size", 0)) for e in dateien) + 30_000_000)
        tmp = tempfile.mkdtemp(prefix="tekk-update-", dir=ENTPACK)
        src = os.path.join(tmp, "neu")
        holen, gleich = [], 0
        for i, e in enumerate(dateien):
            ziel, hier = os.path.join(src, e["path"]), os.path.join(HIER, e["path"])
            os.makedirs(os.path.dirname(ziel), exist_ok=True)
            try:
                if os.path.isfile(hier) and os.path.getsize(hier) == int(e.get("size", -1)) and blob_sha(hier) == e["sha"]:
                    try:
                        os.link(hier, ziel)                    # unverändert: kein Download, kein zweites Mal auf die Karte
                    except OSError:
                        shutil.copy2(hier, ziel)
                    gleich += 1
                    continue
            except OSError:
                pass
            holen.append(e)
            if i % 50 == 0:
                self._setzen(anteil=0.2 * i / len(dateien), text=f"Vergleiche … {gleich} unverändert")
        gesamt = sum(int(e.get("size", 0)) for e in holen) or 1
        n = 0
        for e in holen:
            url = f"https://raw.githubusercontent.com/{repo}/{stand}/" + urllib.request.quote(e["path"])
            ziel = os.path.join(src, e["path"])
            for versuch in range(3):
                try:
                    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r, open(ziel, "wb") as f:
                        shutil.copyfileobj(r, f, 256 * 1024)
                    if blob_sha(ziel) == e["sha"]:
                        break
                except Exception:
                    pass
                if versuch == 2:
                    shutil.rmtree(tmp, ignore_errors=True)
                    raise RuntimeError(f"{e['path']} kam nicht heil an")
            if e.get("mode") == "100755":
                os.chmod(ziel, 0o755)
            n += int(e.get("size", 0))
            self._setzen(anteil=0.2 + 0.8 * n / gesamt, text=f"{len(holen)} geänderte Dateien · {groesse_text(n)} von {groesse_text(gesamt)} ({gleich} bleiben)")
        self._setzen(anteil=1.0, text=f"{len(holen)} Dateien geladen, {gleich} unverändert")
        return src, tmp

    @staticmethod
    def _reste_in_tmp():
        """frühere Versionen packten in /tmp aus (Arbeitsspeicher) – liegengebliebene Reste machen ihn voll"""
        for alt in glob.glob(os.path.join(tempfile.gettempdir(), "tekk-update-*")) + glob.glob(os.path.join(tempfile.gettempdir(), "tekk-app-*")):
            if os.path.isdir(alt):
                shutil.rmtree(alt, ignore_errors=True)

    def _laden(self, version):
        os.makedirs(CACHE, exist_ok=True)
        repo, zweig = kanal()
        if zweig != "main":
            try:
                _holen(f"https://raw.githubusercontent.com/{repo}/{zweig}/VERSION")
            except Exception:
                zweig = "main"
        url = f"https://codeload.github.com/{repo}/zip/refs/heads/{zweig}"
        ziel = os.path.join(CACHE, f"tekk-{version}.zip")
        teil = ziel + ".teil"
        self._setzen(phase="laden", text="Update wird heruntergeladen")
        for alt in glob.glob(os.path.join(CACHE, "*.teil")):          # halbe Downloads von früher weg
            try:
                os.remove(alt)
            except OSError:
                pass
        platz_machen(CACHE, 200_000_000)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r, \
                    open(teil, "wb") as f:
                total = int(r.headers.get("Content-Length") or 0) or 150_000_000
                n = 0
                while True:
                    b = r.read(64 * 1024)
                    if not b:
                        break
                    f.write(b)
                    n += len(b)
                    if n > 600 * 1024 * 1024:
                        raise RuntimeError("Download ist unerwartet groß")
                    self._setzen(anteil=min(0.97, n / total), text=f"{groesse_text(n)} geladen")
        except Exception as e:
            raise RuntimeError(f"Download fehlgeschlagen ({e}) – hat der Zynthian Internet?")
        v = zip_version(teil)
        if v is None:
            os.remove(teil)
            raise RuntimeError("Die geladene Datei ist beschädigt – bitte nochmal versuchen")
        ziel = os.path.join(CACHE, f"tekk-{v}.zip")
        os.replace(teil, ziel)
        self._setzen(anteil=1.0, text=f"Version {v} geladen")
        return ziel

    def _installieren(self, pfad):
        self._setzen(phase="installieren", anteil=0.0, text="Wird ausgepackt")
        shutil.rmtree(ENTPACK, ignore_errors=True)             # Reste eines abgebrochenen Versuchs
        for alt in glob.glob(os.path.join(tempfile.gettempdir(), "tekk-update-*")) + glob.glob(os.path.join(tempfile.gettempdir(), "tekk-app-*")):
            # frühere Versionen packten in /tmp aus (Arbeitsspeicher) – liegengebliebene Reste machen ihn voll, und dann scheitert alles
            if os.path.isdir(alt):
                shutil.rmtree(alt, ignore_errors=True)
        os.makedirs(ENTPACK, exist_ok=True)
        with zipfile.ZipFile(pfad) as z:
            for name in z.namelist():
                if name.startswith("/") or ".." in name.split("/"):
                    raise RuntimeError("Ungültige ZIP-Datei")
            # ausgepackt + die neue Kopie im Programm-Ordner (die alte bleibt als „.vorher“ liegen)
            platz_machen(ENTPACK, 2 * sum(i.file_size for i in z.infolist()) + 20_000_000)
            tmp = tempfile.mkdtemp(prefix="tekk-update-", dir=ENTPACK)
            try:
                z.extractall(tmp)
            except OSError as e:
                shutil.rmtree(tmp, ignore_errors=True)
                raise RuntimeError(f"Auspacken ging nicht ({e}) – Ordner {ENTPACK}")
        src = next((w for w, _, fs in os.walk(tmp) if "install.sh" in fs and "tekk.py" in fs), None)
        if not src:
            shutil.rmtree(tmp, ignore_errors=True)
            raise RuntimeError("In der ZIP fehlt install.sh")
        self._starten_install(src, tmp, pfad)

    def _starten_install(self, src, tmp, pfad=None):
        self._setzen(phase="installieren", anteil=0.0, text="Wird installiert")
        try:
            os.remove(LOG)
        except OSError:
            pass
        # außerhalb des Spiel-Dienstes installieren (der Dienst wird danach neu gestartet)
        cmd = f"TMPDIR='{ENTPACK}' bash '{src}/install.sh' > '{LOG}' 2>&1; echo \"ENDE $?\" >> '{LOG}'; rm -rf '{tmp}'"
        if shutil.which("systemd-run") and not os.environ.get("TM_OHNE_SYSTEMD"):
            subprocess.Popen(["systemd-run", "--no-block", "--collect", "--quiet",
                              f"--unit=tekk-update-{int(time.time())}", "/bin/bash", "-c", cmd],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.Popen(["/bin/bash", "-c", cmd], start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        t0 = time.monotonic()
        while time.monotonic() - t0 < 600:
            time.sleep(0.4)
            try:
                with open(LOG, encoding="utf-8", errors="replace") as f:
                    zeilen = [z.strip() for z in f if z.strip()]
            except OSError:
                continue
            for z in zeilen:
                m = re.match(r"SCHRITT (\d+)/(\d+) (.*)", z)
                if m:
                    self._setzen(anteil=(int(m.group(1)) - 1) / max(1, int(m.group(2)) - 1), text=m.group(3))
            ende = [z for z in zeilen if z.startswith("ENDE ")]
            if ende:
                if ende[-1] != "ENDE 0" or not any("Fertig!" in z for z in zeilen):
                    letzte = [z for z in zeilen if not z.startswith(("ENDE", "SCHRITT", "=="))][-1:]
                    raise RuntimeError("Installation fehlgeschlagen" + (f": {letzte[0][:80]}" if letzte else ""))
                try:
                    if pfad:
                        os.remove(pfad)                # installiert → die ZIP braucht es nicht mehr
                except OSError:
                    pass
                self._setzen(aktiv=False, fertig=True, anteil=1.0, text="Installiert – Tekk-Maschine startet neu")
                return
        raise RuntimeError("Installation hat zu lange gedauert")


def neu_starten():
    cmd = ["systemctl", "restart", "tekk-maschine.service"]
    if shutil.which("systemd-run"):
        cmd = ["systemd-run", "--no-block", "--collect", "--quiet"] + cmd
    subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    # ohne Oberfläche (so ruft es die Zynthian-Zentrale auf):  python3 aktualisieren.py --jetzt [--auch-wenn-aktuell]
    import sys
    if "--jetzt" not in sys.argv:
        print("Aufruf: aktualisieren.py --jetzt")
        sys.exit(2)
    g_, grund_ = gesperrt()
    if g_:
        print(f"FEHLER Updates sind gesperrt ({grund_})")
        sys.exit(1)
    st = pruefen()
    if st.get("fehler"):
        print("FEHLER " + str(st["fehler"]))
        sys.exit(1)
    if not st.get("verfuegbar") and "--auch-wenn-aktuell" not in sys.argv:
        print(f"Schon aktuell (Version {st.get('installiert')})")
        sys.exit(0)
    u = Updater()
    u.starten(st.get("neueste"))
    letzter = ""
    while u.stand["aktiv"]:
        t_ = f"{u.stand['text']} {int(u.stand['anteil'] * 100)} %"
        if t_ != letzter:
            print(t_, flush=True)
            letzter = t_
        time.sleep(0.3)
    if u.stand.get("fehler"):
        print("FEHLER " + str(u.stand["fehler"]))
        sys.exit(1)
    nach_update_aufraeumen()
    print("Fertig! " + str(u.stand["text"]))
