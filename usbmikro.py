#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""USB-Mikrofone von selbst erkennen und als Eingang der Tekk-Maschine nutzen.

Für Linux ist ein USB-Mikro eine eigene, zweite Soundkarte. Der Ton-Server (JACK) arbeitet aber nur mit einer Karte – der des
Zynthian. Darum wird für jedes USB-Mikro eine Brücke gestartet (zita-a2j, sonst alsa_in), die seinen Ton passend umrechnet
und als JACK-Eingang „usbmikro-<karte>:capture_1 …“ bereitstellt. Die Ton-Maschine verbindet ihn dann mit ihrem Eingang.

Damit es mit möglichst allen Mikros klappt:
  • erkannt wird jede USB-Soundkarte, die aufnehmen kann – nicht die Karte, mit der JACK selbst läuft, und nichts ohne Aufnahme
    (etwa ein DJ-Pult, das nur ausgibt)
  • Abtastrate und Kanalzahl kommen aus den Angaben der Karte (/proc/asound/cardN/stream0): 48 kHz bevorzugt, sonst 44,1 kHz,
    sonst die höchste bis 96 kHz (billige Mikros können oft nur 16 oder 32 kHz); eins, zwei oder mehr Kanäle
  • Format (16, 24, 32 Bit, Gleitkomma) wählt die Brücke selbst
  • geht ein Start schief, werden der Reihe nach andere Einstellungen versucht (größere Puffer, andere Rate, anderes Programm)
  • viele Mikros starten leise oder stumm: der Aufnahme-Regler der Karte wird beim Einstecken einmal aufgedreht und eingeschaltet
  • Ausstecken und wieder Einstecken geht jederzeit; eine abgestürzte Brücke startet von selbst neu

Nichts davon läuft im Ton-Faden. Die Prüfung alle 3 Sekunden liest nur ein paar kleine Dateien unter /proc.
Alle Pfade und Programme sind über Umgebungsvariablen umstellbar (Tests ohne Zynthian).
"""
import os
import re
import shutil
import signal
import subprocess
import time

ASOUND = os.environ.get("TM_ASOUND", "/proc/asound")
PROC = os.environ.get("TM_PROC", "/proc")
ZITA = os.environ.get("TM_ZITA", "zita-a2j")
ALSA_IN = os.environ.get("TM_ALSA_IN", "alsa_in")
AMIXER = os.environ.get("TM_AMIXER", "amixer")
VORSILBE = "usbmikro-"


# ---------------------------------------------------------------------------------------------------------
# Karten lesen
# ---------------------------------------------------------------------------------------------------------
def _lesen(pfad):
    try:
        with open(pfad, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def raten_lesen(text):
    """„Rates: 44100, 48000“ → {44100, 48000} · „Rates: 8000 - 48000 (continuous)“ → (8000, 48000)"""
    t = text.split(":", 1)[-1]
    m = re.search(r"(\d+)\s*-\s*(\d+)", t)
    if m and "continuous" in t.lower() or (m and "," not in t):
        return (int(m.group(1)), int(m.group(2)))
    return {int(z) for z in re.findall(r"\d+", t)}


def stream_lesen(text):
    """Teil „Capture:“ aus /proc/asound/cardN/stream0 → Liste der Einstellungen [{"format", "kanaele", "raten"}]"""
    if "Capture:" not in text:
        return []
    teil = text.split("Capture:", 1)[1]
    teil = re.split(r"\n(?:Playback):", teil)[0]
    raus, akt = [], None
    for z in teil.splitlines():
        z = z.strip()
        if z.startswith("Altset") or z.startswith("Interface") and akt is None:
            if akt:
                raus.append(akt)
            akt = {"format": "", "kanaele": 0, "raten": set()}
        elif z.startswith("Format:"):
            if akt is None:
                akt = {"format": "", "kanaele": 0, "raten": set()}
            akt["format"] = z.split(":", 1)[1].strip()
        elif z.startswith("Channels:") and akt is not None:
            try:
                akt["kanaele"] = int(re.findall(r"\d+", z)[0])
            except IndexError:
                pass
        elif z.startswith("Rates:") and akt is not None:
            akt["raten"] = raten_lesen(z)
    if akt:
        raus.append(akt)
    return [a for a in raus if a["kanaele"] > 0 and a["raten"]]


def _kann(raten, r):
    return (raten[0] <= r <= raten[1]) if isinstance(raten, tuple) else r in raten


def _alle_raten(raten):
    if isinstance(raten, tuple):
        return [r for r in (48000, 44100, 96000, 32000, 22050, 16000, 8000) if raten[0] <= r <= raten[1]] or [raten[1]]
    return sorted(raten)


def waehlen(einst):
    """Beste Einstellung zum Aufnehmen → Liste von (rate, kanaele), die beste zuerst (die übrigen sind Ausweichwege)"""
    kandidaten = []
    for a in einst:
        for r in _alle_raten(a["raten"]):
            kandidaten.append((r, a["kanaele"]))

    def guete(k):
        r, ch = k
        if r == 48000:
            g = 0
        elif r == 44100:
            g = 1
        elif r <= 96000:
            g = 2 + (96000 - r) / 1e6                  # die höchste brauchbare zuerst
        else:
            g = 5
        return (g, 0 if ch in (1, 2) else 1, ch)
    raus = []
    for k in sorted(set(kandidaten), key=guete):
        if k not in raus:
            raus.append(k)
    return raus


def jack_karten():
    """Welche Karten benutzt der Ton-Server selbst? (aus seiner Befehlszeile: „-d hw:sndrpihifiberry“, „-dhw:0“, „--device hw:1,0“)"""
    raus = set()
    try:
        pids = [p for p in os.listdir(PROC) if p.isdigit()]
    except OSError:
        return raus
    for p in pids:
        roh = _lesen(os.path.join(PROC, p, "cmdline"))
        if not roh:
            continue
        teile = [t for t in roh.split("\0") if t]
        if not teile or not os.path.basename(teile[0]).startswith(("jackd", "jackdbus")):
            continue
        for t in teile:
            for m in re.finditer(r"hw:(?:CARD=)?([A-Za-z0-9_\-]+)", t):
                raus.add(m.group(1))
    return raus


def karten():
    """Alle Soundkarten: [{"nr", "id", "name", "usb", "aufnahme": [Einstellungen]}]"""
    text = _lesen(os.path.join(ASOUND, "cards"))
    raus = []
    for m in re.finditer(r"^\s*(\d+)\s+\[([^\]]+?)\s*\]:\s*(.*?)\s+-\s+(.*)$", text, re.M):
        nr, kid, treiber, name = int(m.group(1)), m.group(2).strip(), m.group(3).strip(), m.group(4).strip()
        ordner = os.path.join(ASOUND, f"card{nr}")
        usb = os.path.exists(os.path.join(ordner, "usbid")) or "USB" in treiber
        einst = stream_lesen(_lesen(os.path.join(ordner, "stream0"))) if usb else []
        if usb and not einst:                           # ohne stream0: wenigstens schauen, ob es ein Aufnahme-Gerät gibt
            try:
                if any(n.startswith("pcm") and n.endswith("c") for n in os.listdir(ordner)):
                    einst = [{"format": "", "kanaele": 1, "raten": {48000, 44100}}]
            except OSError:
                pass
        raus.append({"nr": nr, "id": kid, "name": name, "usb": usb, "aufnahme": einst})
    return raus


def mikros(ausgenommen=()):
    """USB-Karten, die aufnehmen können und nicht die Karte des Ton-Servers sind"""
    jk = jack_karten()
    return [k for k in karten() if k["usb"] and k["aufnahme"] and k["id"] not in jk and str(k["nr"]) not in jk
            and k["id"] not in ausgenommen]


# ---------------------------------------------------------------------------------------------------------
# Brücke starten
# ---------------------------------------------------------------------------------------------------------
def versuche(karte):
    """Die Startbefehle für eine Karte, der Reihe nach: → [(beschreibung, befehl, rate, kanaele)]"""
    name = VORSILBE + karte["id"]
    geraet = f"hw:CARD={karte['id']},DEV=0"
    raus = []
    wahl = waehlen(karte["aufnahme"]) or [(48000, 1)]
    zita = shutil.which(ZITA) or (ZITA if os.path.isabs(ZITA) and os.access(ZITA, os.X_OK) else None)
    alsa = shutil.which(ALSA_IN) or (ALSA_IN if os.path.isabs(ALSA_IN) and os.access(ALSA_IN, os.X_OK) else None)
    if zita:
        r, ch = wahl[0]
        raus.append((f"{r} Hz, {ch} Kanal" + ("" if ch == 1 else "e"), [zita, "-j", name, "-d", geraet, "-r", str(r), "-c", str(ch), "-p", "256", "-n", "3"], r, ch))
        raus.append(("größerer Puffer", [zita, "-j", name, "-d", geraet, "-r", str(r), "-c", str(ch), "-p", "512", "-n", "3"], r, ch))
        for r2, ch2 in wahl[1:4]:
            raus.append((f"{r2} Hz, {ch2} Kanal" + ("" if ch2 == 1 else "e"), [zita, "-j", name, "-d", geraet, "-r", str(r2), "-c", str(ch2), "-p", "512", "-n", "3"], r2, ch2))
        raus.append(("über plughw", [zita, "-j", name, "-d", f"plughw:CARD={karte['id']},DEV=0", "-r", "48000", "-c", str(wahl[0][1]), "-p", "512", "-n", "3"], 48000, wahl[0][1]))
    if alsa:
        r, ch = wahl[0]
        raus.append(("alsa_in", [alsa, "-j", name, "-d", geraet, "-r", str(r), "-c", str(ch), "-p", "512", "-n", "3", "-q", "1"], r, ch))
        raus.append(("alsa_in über plughw", [alsa, "-j", name, "-d", f"plughw:CARD={karte['id']}", "-r", "48000", "-c", str(ch), "-p", "1024", "-n", "3", "-q", "1"], 48000, ch))
    return raus


def pegel_setzen(nr, prozent):
    """Aufnahme-Regler der Karte aufdrehen und einschalten (viele USB-Mikros starten leise oder stumm). → Liste der Regler"""
    try:
        roh = subprocess.run([AMIXER, "-c", str(nr), "scontents"], capture_output=True, text=True, timeout=4).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    gesetzt = []
    for block in re.split(r"(?m)^Simple mixer control ", roh):
        m = re.match(r"'([^']+)',(\d+)", block)
        if not m:
            continue
        name, idx = m.group(1), m.group(2)
        cap = re.search(r"Capabilities:(.*)", block)
        faehig = cap.group(1).split() if cap else []
        ziel = f"{name},{idx}"
        if "cvolume" in faehig or "cvolume-joined" in faehig:
            args = [AMIXER, "-q", "-c", str(nr), "sset", ziel, f"{int(prozent)}%", "cap"]
        elif "cswitch" in faehig or "cswitch-joined" in faehig:
            args = [AMIXER, "-q", "-c", str(nr), "sset", ziel, "cap"]
        elif ("volume" in faehig or "volume-joined" in faehig) and re.search(r"mic|capture|input|aufnahme", name, re.I):
            args = [AMIXER, "-q", "-c", str(nr), "sset", ziel, f"{int(prozent)}%", "unmute"]   # manche Mikros melden ihren Pegel als „volume“
        else:
            continue
        if re.search(r"auto gain|agc", name, re.I):     # automatische Pegelregelung nicht anrühren
            continue
        try:
            subprocess.run(args, capture_output=True, timeout=4)
            gesetzt.append(name)
        except (OSError, subprocess.SubprocessError):
            pass
    return gesetzt


class Wache:
    """Hält für jedes eingesteckte USB-Mikro genau eine laufende Brücke. tick() alle paar Sekunden aufrufen (nicht im Ton-Faden).
    melden(text): kurze Nachricht für die Oberfläche · verbinden(jack_name, kanaele): die Brücke läuft, ihre Ports anschließen"""

    def __init__(self, melden=None, verbinden=None, trennen=None):
        self.melden = melden or (lambda t: None)
        self.verbinden = verbinden or (lambda n, c: None)
        self.trennen = trennen or (lambda n: None)
        self.aus = set()                    # Karten-IDs, die nicht benutzt werden sollen
        self.pegel = 80
        self.an = True
        self.geraete = {}                   # id → Zustand
        self._alte_wegraeumen()

    def _alte_wegraeumen(self):
        """Brücken einer früheren Ton-Maschine (Absturz, Neustart) beenden – sonst wäre die Karte belegt"""
        try:
            pids = [p for p in os.listdir(PROC) if p.isdigit()]
        except OSError:
            return
        for p in pids:
            teile = [t for t in _lesen(os.path.join(PROC, p, "cmdline")).split("\0") if t]
            if len(teile) > 2 and any(t.startswith(VORSILBE) for t in teile) and any(x in os.path.basename(teile[0]) for x in ("zita-a2j", "alsa_in")):
                try:
                    os.kill(int(p), signal.SIGTERM)
                except OSError:
                    pass

    def zustand(self):
        """für die Anzeige: [{"id", "name", "status", "text", "rate", "kanaele", "an"}]"""
        return [{k: g[k] for k in ("id", "name", "status", "text", "rate", "kanaele")} | {"an": g["id"] not in self.aus}
                for g in self.geraete.values()]

    def _stoppen(self, g):
        p = g.get("proc")
        if p is not None and p.poll() is None:
            try:
                p.terminate()
                p.wait(timeout=2)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass
        if g.get("verbunden"):
            self.trennen(VORSILBE + g["id"])
        g.update(proc=None, verbunden=False)

    def _starten(self, g):
        vs = versuche(g["karte"])
        if not vs:
            g.update(status="fehlt", text="Hilfsprogramm fehlt (zita-ajbridge) – Menü → „USB-Mikro: Hilfsprogramm laden“")
            return
        if g["versuch"] >= len(vs):
            if g["status"] != "geht nicht":
                self.melden(f"F USB-Mikro „{g['name']}“ lässt sich nicht öffnen – andere Buchse oder neu einstecken")
            g.update(status="geht nicht", text="lässt sich nicht öffnen")
            return
        beschr, befehl, r, ch = vs[g["versuch"]]
        try:
            g["proc"] = subprocess.Popen(befehl, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                         start_new_session=True)
        except OSError:
            g["proc"] = None
            g["versuch"] += 1
            return
        g.update(status="startet", text=beschr, rate=r, kanaele=ch, seit=time.monotonic(), befehl=befehl)

    def tick(self):
        if not self.an:
            for g in self.geraete.values():
                self._stoppen(g)
                g.update(status="aus", text="USB-Mikros abgeschaltet")
            return
        da = {k["id"]: k for k in mikros()}
        for kid in list(self.geraete):                  # ausgesteckt
            if kid not in da:
                g = self.geraete.pop(kid)
                self._stoppen(g)
                self.melden(f"USB-Mikro ausgesteckt: {g['name']}")
        for kid, k in da.items():
            g = self.geraete.get(kid)
            if g is None:                               # neu eingesteckt
                g = {"id": kid, "name": k["name"][:40], "karte": k, "status": "neu", "text": "", "rate": 0, "kanaele": 0,
                     "versuch": 0, "proc": None, "verbunden": False, "seit": 0.0, "fehler_zeit": 0.0, "pegel_da": False}
                self.geraete[kid] = g
                if kid not in self.aus:
                    self.melden(f"USB-Mikro erkannt: {g['name']}")
            if kid in self.aus:
                if g["proc"] is not None or g["status"] != "aus":
                    self._stoppen(g)
                    g.update(status="aus", text="nicht benutzt")
                continue
            if g["status"] == "aus":
                g.update(status="neu", versuch=0)
            if not g["pegel_da"]:
                g["pegel_da"] = True
                g["regler"] = pegel_setzen(k["nr"], self.pegel)
            p = g["proc"]
            if p is None:
                if g["status"] in ("geht nicht", "fehlt") and time.monotonic() - g["fehler_zeit"] < 60:
                    continue                            # nicht dauernd probieren – in einer Minute wieder
                if g["status"] in ("geht nicht", "fehlt"):
                    g["versuch"] = 0
                g["fehler_zeit"] = time.monotonic()
                self._starten(g)
                continue
            if p.poll() is not None:                    # Brücke beendet
                lief = time.monotonic() - g["seit"]
                if g["verbunden"]:
                    self.trennen(VORSILBE + kid)
                g.update(proc=None, verbunden=False)
                if lief < 6:                            # sofort wieder weg: diese Einstellung geht nicht – die nächste
                    g["versuch"] += 1
                else:                                   # lief schon: einfach neu starten (dieselbe Einstellung)
                    self.melden(f"USB-Mikro „{g['name']}“ neu verbunden")
                self._starten(g)
                continue
            if not g["verbunden"] and time.monotonic() - g["seit"] > 1.0:
                if self.verbinden(VORSILBE + kid, g["kanaele"]):
                    g["verbunden"] = True
                    g.update(status="läuft", text=f"{g['rate'] / 1000:g} kHz · {g['kanaele']} Kanal" + ("" if g["kanaele"] == 1 else "e"))
                    self.melden(f"USB-Mikro bereit: {g['name']} – liegt auf dem Eingang")

    def pegel_neu(self, prozent):
        self.pegel = max(0, min(100, int(prozent)))
        for g in self.geraete.values():
            pegel_setzen(g["karte"]["nr"], self.pegel)

    def ende(self):
        for g in self.geraete.values():
            self._stoppen(g)
