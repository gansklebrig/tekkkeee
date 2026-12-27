#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tekk-Maschine – Ton-Prozess (eigener Prozess, damit das Bild den Takt nie stören kann).

  • lädt den Kern (engine.c → libtekk.so, wird beim ersten Start mit gcc gebaut) und lässt ihn im JACK-Rückruf laufen
  • Audio: 2 Ausgänge, 2 Eingänge (Handpan, Mikrofon, Instrument)
  • MIDI rein: jedes Gerät einzeln (Noten spielen/aufnehmen, Clock als Slave) · MIDI raus: Clock (Master) und Noten
  • DIN-Buchse direkt, falls JACK sie nicht anbietet
  • Mitschnitt der Summe als WAV

Steuerung:  JSON-Datagramme an /tmp/tekk-ton.sock      Zustand: /dev/shm/tekk-ton (ZUSTAND)
Geräteliste: /dev/shm/tekk-geraete.json               Meldungen an die Oberfläche: /tmp/tekk-ui.sock
"""
import collections
import ctypes
import gc
import json
import mmap
import os
import queue
import socket
import struct
import subprocess
import sys
import threading
import time
import wave

import numpy as np

import klang
import mitschrift
import zg
from modell import GI, LANG_N, NSTEP

HIER = os.path.dirname(os.path.abspath(__file__))
DATEN = os.environ.get("TM_DATEN", "/zynthian/zynthian-my-data/tekkmaschine")
STEUER = os.environ.get("TM_TON_SOCK", "/tmp/tekk-ton.sock")
UI_SOCK = os.environ.get("TM_UI_SOCK", "/tmp/tekk-ui.sock")
_SHM = "/dev/shm" if os.path.isdir("/dev/shm") else "/tmp"
ZUSTAND_DATEI = os.environ.get("TM_TON_SHM", os.path.join(_SHM, "tekk-ton"))
GERAETE_DATEI = os.environ.get("TM_GERAETE", os.path.join(_SHM, "tekk-geraete.json"))
DIN = os.environ.get("TM_DIN", "/dev/ttyAMA0")
# 64 Werte aus dem Kern + Zähler, Rate, Aussetzer, Last (0–1), Backend (0 keins, 1 JACK, 2 stumm), Mitschnitt läuft, Block
ZUSTAND = struct.Struct("<64f Q i i f i i i")


class MEv(ctypes.Structure):
    _fields_ = [("off", ctypes.c_uint32), ("len", ctypes.c_uint8), ("d", ctypes.c_uint8 * 3)]


def log(*a):
    print("Ton:", *a, file=sys.stderr, flush=True)


_notizen = collections.deque(maxlen=200)
_notiz_da = threading.Event()


def _notiz_schreiber():
    """eigener Faden: die SD-Karte kann sekundenlang stehen – darauf darf weder der Ton noch die Befehls-Schleife warten"""
    while True:
        _notiz_da.wait()
        _notiz_da.clear()
        zeilen = []
        while _notizen:
            zeilen.append(_notizen.popleft())
        if not zeilen:
            continue
        try:
            pfad = os.path.join(DATEN, "ton.log")
            alt = []
            if os.path.exists(pfad):
                with open(pfad, encoding="utf-8", errors="replace") as f:
                    alt = f.readlines()[-200:]
            with open(pfad, "w", encoding="utf-8") as f:
                f.writelines(alt + zeilen)
        except OSError:
            pass


def notiz(text):
    """Für die Fehlersuche: wichtige Ereignisse des Tons landen mit Uhrzeit in <daten>/ton.log (höchstens ~200 Zeilen)."""
    log(text)
    mitschrift.ton_notiz(text)                               # läuft eine Probe, steht die Zeile auch dort (nur Speicher)
    _notizen.append(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {text}\n")
    if not getattr(notiz, "faden", None):
        notiz.faden = threading.Thread(target=_notiz_schreiber, daemon=True)
        notiz.faden.start()
    _notiz_da.set()


def lib_pfad():
    return os.environ.get("TM_LIB") or os.path.join(DATEN, "libtekk.so")


def bauen(erzwingen=False):
    """Den Kern übersetzen, wenn er fehlt oder engine.c neuer ist. → Pfad"""
    ziel = lib_pfad()
    quelle = os.path.join(HIER, "engine.c")
    try:
        if not erzwingen and os.path.getmtime(ziel) >= os.path.getmtime(quelle):
            return ziel
    except OSError:
        pass
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    roh = f"{ziel}.{os.getpid()}.neu"                     # eigener Name je Prozess: bauen zwei zugleich (Oberfläche und Ton-Maschine
    cmd = [os.environ.get("CC", "gcc"), "-O2", "-fPIC", "-shared", "-o", roh, quelle, "-lm"]   # oder ein Test daneben), nimmt keiner dem anderen die Datei weg
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    except FileNotFoundError:
        raise RuntimeError("Der Übersetzer gcc fehlt – einmal mit Internet „tekk-maschine installieren“ ausführen")
    if r.returncode != 0:
        raise RuntimeError("Der Klang-Kern ließ sich nicht bauen: " + r.stderr.strip()[-300:])
    os.replace(roh, ziel)
    return ziel


class Kern:
    """Der C-Kern. Alle Aufrufe über befehl() landen in einer Schlange und laufen im Ton-Rückruf."""

    def __init__(self, rate):
        self.lib = ctypes.CDLL(bauen())
        L = self.lib
        L.tm_init.argtypes = [ctypes.c_double]
        L.tm_set_g.argtypes = [ctypes.c_int, ctypes.c_float]
        L.tm_get_g.argtypes = [ctypes.c_int]
        L.tm_get_g.restype = ctypes.c_float
        L.tm_set_p.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_float]
        L.tm_set_steps.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_char_p]
        L.tm_set_len.argtypes = [ctypes.c_int, ctypes.c_int]
        L.tm_set_tlen.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int]
        L.tm_set_sample.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
        L.tm_set_mip.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
        L.tm_trigger.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int]
        L.tm_pad.argtypes = [ctypes.c_int, ctypes.c_float, ctypes.c_float, ctypes.c_int]
        L.tm_pad_fx.argtypes = [ctypes.c_int, ctypes.c_float]
        L.tm_pad_radio.argtypes = [ctypes.c_float]
        L.tm_pad_stop.argtypes = []
        L.tm_pad_send.argtypes = [ctypes.c_float, ctypes.c_float]
        L.tm_set_lagen.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        L.tm_szene.argtypes = [ctypes.c_int]
        L.tm_queue_art.argtypes = [ctypes.c_int, ctypes.c_int]
        L.tm_process.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                 ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
        L.tm_state.argtypes = [ctypes.c_void_p]
        L.tm_master.argtypes = [ctypes.c_int, ctypes.c_float]          # Mastering (siehe mastering.py)
        L.tm_zusatz.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_char_p]   # Regie (siehe regie.py)
        L.tm_zusatz_aus.argtypes = []
        L.tm_regie_versatz.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_float]
        L.tm_regie_klang.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_float]
        L.tm_regie_aus.argtypes = []
        try:
            L.tm_textur.argtypes = [ctypes.c_int] + [ctypes.c_float] * 9      # die Textur-Schicht (ab 1.67, textur.py)
            L.tm_textur_aus.argtypes = []
        except AttributeError:                             # pragma: no cover (älterer Kern ohne die Schicht)
            pass
        L.tm_set_lang.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_char_p]      # lange Bögen und zweite Stimme (ab 1.44)
        L.tm_zweit.argtypes = [ctypes.c_int, ctypes.c_int] + [ctypes.c_float] * 6 + [ctypes.c_int, ctypes.c_int]
        L.tm_zweit_klang.argtypes = ([ctypes.c_int] + [ctypes.c_float] * 5
                                    + [ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p])   # eigener Klang (ab 1.54)
        L.tm_zweit_energie.argtypes = [ctypes.c_void_p]
        L.tm_lang_gleich.argtypes = []
        L.tm_extra.argtypes = [ctypes.c_int, ctypes.c_int]                                      # Extra-Spuren (ab 1.101, extra.py)
        L.tm_extra_maske.argtypes = [ctypes.c_int, ctypes.c_int]
        L.tm_fx.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_float, ctypes.c_int]        # Effekte je Spur (ab 1.102)
        L.tm_fx_aus.argtypes = []
        L.tm_folge_b.argtypes = [ctypes.c_int] * 6                                               # Akkordfolge des B-Teils (ab 1.104)
        L.tm_extra_energie.argtypes = [ctypes.c_void_p]
        try:
            L.tm_heilen.argtypes = []                          # innere Zustände zurücksetzen (ab 1.51, siehe ton_wache)
        except AttributeError:
            pass
        self.rate = int(rate)
        if not L.tm_init(float(rate)):
            raise RuntimeError("Kern: zu wenig Speicher")
        self.q = collections.deque()
        self.samples = {}
        self.muell = collections.deque(maxlen=64)               # ersetzte Klänge: werden außerhalb des Ton-Rückrufs freigegeben (siehe Maschine.lauf)
        self.mi = (MEv * 256)()
        self.mo = (MEv * 256)()
        self.nmo = ctypes.c_int(0)
        self.zu = np.zeros(64, np.float32)
        self._stumm = np.zeros(8192, np.float32)

    je_block = 1 << 30                      # mit JACK: 48 (siehe jack_starten)
    befehl_fehler = 0                       # Befehle, die im Ton-Faden eine Ausnahme warfen (übersprungen, der Ton lief weiter)

    def befehl(self, f, *a):
        self.q.append((f, a))

    def lagen_setzen(self, t, slots, basis, gain):
        n = min(8, len(slots), len(basis), len(gain))
        s, b, g = (ctypes.c_int * 8)(*slots[:n]), (ctypes.c_float * 8)(*basis[:n]), (ctypes.c_float * 8)(*gain[:n])
        self.lib.tm_set_lagen(int(t), n, ctypes.addressof(s), ctypes.addressof(b), ctypes.addressof(g))

    def zweit_klang_setzen(self, slot, tune, keyref, decay, rel, vol, slots, basis, gain):
        """Eigener Klang der zweiten Stimme (ab 1.54) – samt ihren Lagen. Nur Zahlen; die Felder bleiben bis zum Aufruf gültig."""
        n = min(8, len(slots), len(basis), len(gain))
        s, b, g = (ctypes.c_int * 8)(*slots[:n]), (ctypes.c_float * 8)(*basis[:n]), (ctypes.c_float * 8)(*gain[:n])
        self.lib.tm_zweit_klang(int(slot), float(tune), float(keyref), float(decay), float(rel), float(vol), n,
                                ctypes.addressof(s), ctypes.addressof(b), ctypes.addressof(g))

    def sample_setzen(self, slot, daten):
        h1, h2 = klang.oktaven(daten[:-1])                      # (hier, nicht in der Ton-Schleife: das Filtern dauert)

        def tun():
            self.lib.tm_set_sample(slot, daten.ctypes.data, len(daten) - 1)
            for stufe, h in enumerate((h1, h2)):
                if h is not None:
                    self.lib.tm_set_mip(slot, stufe, h.ctypes.data, len(h) - 4)
            alt = self.samples.get(slot)
            self.samples[slot] = (daten, h1, h2)                # festhalten: die Ton-Maschine liest direkt aus diesem Speicher
            if alt is not None:                                 # den alten Klang nicht HIER freigeben (das läuft im Ton-Rückruf: bei einem
                self.muell.append(alt)                          # Bank-Wechsel wären das acht Speicherblöcke von mehreren MB in einem Block) –
        self.q.append((tun, ()))                                # die Befehls-Schleife räumt ihn weg (siehe Maschine.lauf)

    def block(self, n, ein_l, ein_r, aus_l, aus_r, midi_ein):
        """midi_ein: [(versatz, bytes)] → Liste [(versatz, bytes)] für MIDI raus"""
        q = self.q
        for _ in range(self.je_block):      # ein Würfelwurf schickt hunderte Befehle: über mehrere Blöcke verteilen, keiner darf zu lang werden
            if not q:
                break
            f, a = q.popleft()
            try:
                f(*a)
            except Exception as e:          # ein Befehl mit unpassenden Werten darf nie den Block kosten (der Rückruf gäbe sonst Stille aus)
                self.befehl_fehler += 1
                if self.befehl_fehler <= 5:
                    log("Befehl im Ton-Faden:", getattr(f, "__name__", f), a[:3], repr(e))
        nmi = 0
        for off, d in midi_ein:
            if nmi >= 256 or not d or len(d) > 3:
                continue
            e = self.mi[nmi]
            e.off = min(max(0, off), n - 1)
            e.len = len(d)
            for i in range(len(d)):
                e.d[i] = d[i]
            nmi += 1
        self.nmo.value = 0
        self.lib.tm_process(n, ein_l.ctypes.data if ein_l is not None else None,
                            ein_r.ctypes.data if ein_r is not None else None, aus_l.ctypes.data, aus_r.ctypes.data,
                            ctypes.addressof(self.mi), nmi, ctypes.addressof(self.mo), ctypes.addressof(self.nmo), 256)
        return [(self.mo[i].off, bytes(self.mo[i].d[:self.mo[i].len])) for i in range(self.nmo.value)]

    def zustand(self):
        self.lib.tm_state(self.zu.ctypes.data)
        return self.zu


class MidiLeser:
    """Rohe MIDI-Bytes → ganze Nachrichten. Echtzeit-Bytes (Clock, Start, Stop) kommen sofort durch, auch mitten in einer
    Nachricht. Running Status (Statusbyte nur einmal, danach nur Datenbytes) wird aufgelöst: jede Nachricht kommt mit ihrem
    Statusbyte heraus. SysEx und System-Common (Song-Position, MTC …) heben den Running Status auf und werden verworfen."""

    LAENGE = {0xF1: 1, 0xF2: 2, 0xF3: 1}                    # Datenbytes der System-Common-Nachrichten (die übrigen: 0)

    def __init__(self):
        self.status = 0
        self.daten = []
        self.sysex = False
        self.ueberspringen = 0                              # Datenbytes einer System-Common-Nachricht, die nicht weitergehen

    def futter(self, bytes_):
        raus = []
        for b in bytes_:
            if b >= 0xF8:
                raus.append(bytes([b]))
            elif b & 0x80:                                  # ein Statusbyte beendet auch ein SysEx
                self.sysex = b == 0xF0
                self.daten = []
                if b < 0xF0:
                    self.status, self.ueberspringen = b, 0
                else:
                    self.status, self.ueberspringen = 0, self.LAENGE.get(b, 0)
            elif self.sysex:
                continue
            elif self.ueberspringen:
                self.ueberspringen -= 1
            elif self.status:
                self.daten.append(b)
                if len(self.daten) == (1 if self.status & 0xF0 in (0xC0, 0xD0) else 2):
                    raus.append(bytes([self.status] + self.daten))
                    self.daten = []
        return raus


def kanal_nachricht(d):
    """Note an/aus, Aftertouch, CC, Programmwechsel, Pitchbend – das, was MIDI-Thru weitergibt (kein Takt, kein SysEx)"""
    return bool(d) and 0x80 <= d[0] <= 0xEF


def thru_umschreiben(d, rein, raus, offen):
    """MIDI-Thru-Kanäle: rein 0 = alle, 1–16 = nur dieser Kanal geht weiter; raus 0 = wie gekommen, 1–16 = der Kanal (unteres
    Halbbyte des Statusbytes) wird auf diesen umgeschrieben.  offen: {(kanal_rein, note): kanal_raus} – merkt sich, wohin ein
    „Note an“ ging, damit das passende „Note aus“ denselben Weg nimmt, auch wenn die Kanäle dazwischen umgestellt wurden
    (sonst hinge der Ton am Synth). Je Thru-Weg ein eigenes offen.  → umgeschriebene Nachricht (immer mit Statusbyte) oder None"""
    st = d[0]
    typ, k = st & 0xF0, st & 0x0F
    note = typ in (0x80, 0x90) and len(d) >= 3
    if note and (typ == 0x80 or not d[2]):
        z = offen.pop((k, d[1]), None)
        if z is not None:
            return d if z == k else bytes([typ | z]) + d[1:]
    if rein and k != rein - 1:
        return None
    z = raus - 1 if raus else k
    if note and typ == 0x90 and d[2]:
        if len(offen) > 512:                                # nie unbegrenzt wachsen (Geräte, die kein „Note aus“ senden)
            offen.clear()
        offen[(k, d[1])] = z
    return d if z == k else bytes([typ | z]) + d[1:]


def thru_kanal_text(k_rein, k_raus):
    """„Kanal 1 → 5“ bzw. „Kanal 1“ (Kanäle 0–15)"""
    return f"Kanal {k_rein + 1}" if k_rein == k_raus else f"Kanal {k_rein + 1} → {k_raus + 1}"


def nachricht_text(d):
    """kurz für die Anzeige: „C4“, „CC 7“, „Programm 5“ …"""
    if not d:
        return ""
    typ = d[0] & 0xF0
    if typ in (0x80, 0x90) and len(d) >= 2:
        n = "C C# D D# E F F# G G# A A# H".split()[d[1] % 12] + str(d[1] // 12 - 1)
        return n if typ == 0x90 and len(d) > 2 and d[2] else n + " los"
    return {0xA0: "Aftertouch", 0xB0: "CC %d" % (d[1] if len(d) > 1 else 0), 0xC0: "Programm %d" % ((d[1] if len(d) > 1 else 0) + 1),
            0xD0: "Druck", 0xE0: "Pitchbend"}.get(typ, "")


def geraet_schluessel(namen):
    """Ein Name je Gerät, gleich für seinen Ein- und Ausgang (USB-Geräte haben beides an einem Kabel):
    „in-hw-2-0-0-BeatStep“ / „out-hw-2-0-0-BeatStep“, „a2j:X [24] (capture): X“ / „… (playback): …“ → dasselbe."""
    import re
    beste = ""
    for n in namen:
        n = n.lower()
        if ":" in n and n.split(":", 1)[0] in ("alsa_pcm", "system", "a2j"):
            n = n.split(":", 1)[1]
        n = re.sub(r"\((capture|playback)\)", "", n)
        n = re.sub(r"^(in|out)-", "", n)
        n = re.sub(r"midi_(capture|playback)_\d+", "", n)
        n = re.sub(r"[^a-z0-9]+", "-", n).strip("-")
        if len(n) > len(beste):
            beste = n
    return beste


def ist_din_name(namen):
    return any(w in n.lower() for n in namen for w in ("ttymidi", "serial", "uart", "din"))


def baud_setzen(fd, baud):
    """Beliebige Baudrate (31250 für MIDI) über termios2/BOTHER – stty kennt 31250 nicht. → True, wenn es geklappt hat."""
    import fcntl
    TCGETS2, TCSETS2 = 0x802C542A, 0x402C542B                  # Linux (arm64, x86): _IOR/_IOW('T', 0x2A/0x2B, struct termios2)
    CBAUD, BOTHER = 0o010017, 0o010000
    st = struct.Struct("<4I B 19s 2I")
    try:
        roh = bytearray(st.size)
        fcntl.ioctl(fd, TCGETS2, roh)
        i, o, c, l_, line, cc, _, _ = st.unpack(bytes(roh))
        c = (c & ~CBAUD & ~(CBAUD << 16)) | BOTHER | (BOTHER << 16)
        fcntl.ioctl(fd, TCSETS2, st.pack(i, o, c, l_, line, cc, baud, baud))
        fcntl.ioctl(fd, TCGETS2, roh)
        return st.unpack(bytes(roh))[6] == baud
    except (OSError, struct.error):
        return False


def tty_benutzer(pfad, ich=None):
    """Welche anderen Programme haben die Schnittstelle offen? (z. B. ttymidi) – zwei Leser an einer seriellen Buchse teilen
    sich die Bytes zufällig auf: Noten kämen zerstückelt an, und was hinausgeht, mischt sich. → Liste von Programmnamen"""
    ich = os.getpid() if ich is None else ich
    try:
        ziel = os.path.realpath(pfad)
    except OSError:
        return []
    namen = []
    try:
        pids = [p for p in os.listdir("/proc") if p.isdigit() and int(p) != ich]
    except OSError:
        return []
    for pid in pids:
        try:
            for fd in os.listdir(f"/proc/{pid}/fd"):
                try:
                    if os.readlink(f"/proc/{pid}/fd/{fd}") == ziel:
                        with open(f"/proc/{pid}/comm", encoding="utf-8", errors="replace") as f:
                            namen.append(f.read().strip() or pid)
                        break
                except OSError:
                    continue
        except OSError:
            continue
    return sorted(set(namen))


def din_leser_klasse():
    """Die DIN-Buchse über die gemeinsame Bibliothek (zyngemeinsam.midi.DinLeser): EIN Leser mit Thru, Takt, Running Status,
    Wiederöffnen, ttymidi-Absprache und Geschwindigkeit über din_baud_einstellen (Overlay → 38400 = 31250, sonst termios2,
    nie still falsch). Die Tekk-Maschine zählt nur mit, was hinausging (Anzeige „DIN-Buchse“ im Menü). → Klasse oder None"""
    if not zg.da:
        return None

    class TekkDinLeser(zg.midi.DinLeser):
        def __init__(self, maschine, **k):
            super().__init__(**k)
            self.maschine = maschine

        def senden(self, b):
            ok = super().senden(b)
            if ok:
                self.maschine.din_geschrieben = time.time()
                self.maschine.din_bytes += len(b)
            return ok
    return TekkDinLeser


class Ziel:
    """ein MIDI-Ausgang (Gerät) mit eigenem JACK-Anschluss: so bekommt jedes Gerät genau das, was zu ihm darf"""
    __slots__ = ("port", "anzeige", "schluessel", "din", "da")

    def __init__(self, port, anzeige, schluessel, din):
        self.port, self.anzeige, self.schluessel, self.din, self.da = port, anzeige, schluessel, din, True


def ziel_ereignisse(ziel_schluessel, ziel_din, raus, thru, spieler):
    """Was geht an ein Gerät?  raus: [(versatz, bytes)] eigene Nachrichten der Maschine (Takt, ggf. Noten);
    thru: [(versatz, bytes, quell_schluessel, quelle_din)] weitergeleitete Kanal-Nachrichten; spieler: Schlüssel der Geräte,
    von denen in den letzten Minuten Noten kamen.  → ([(versatz, bytes)], wie viele davon weitergeleitet sind)
      • nie zurück an das Gerät, von dem es kam (USB: ein Kabel für beides → sonst Rückkopplung). Die DIN-Buchse ist die
        Ausnahme: Eingang und Ausgang sind zwei Kabel zu zwei Geräten (Handpan rein, Synth raus).
      • an ein Gerät, das selbst Noten spielt (Handpan, Keytar, Controller), gehen keine Noten der Maschine und kein Thru –
        der Takt schon. Auch hier gilt die DIN-Buchse als eigenes Gerät (dort hängt der Synth, nicht der Spieler)."""
    if not ziel_din and ziel_schluessel in spieler:
        return [e for e in raus if not kanal_nachricht(e[1])], 0
    ev = list(raus)
    for off, d, q, q_din in thru:
        if q != ziel_schluessel or (ziel_din and q_din):
            ev.append((off, d))
    n_thru = len(ev) - len(raus)
    if n_thru and len(ev) > 1:
        ev.sort(key=lambda e: e[0])                         # JACK will die Ereignisse eines Blocks in zeitlicher Folge
    return ev, n_thru


class Maschine:
    def __init__(self):
        self.lade_q = queue.Queue()
        self.kern = None
        self.rate = 48000
        self.block = 256
        self.backend = 0
        self.aussetzer = 0                 # hörbare Aussetzer (es spielte etwas) – die zählen und stehen im Bild
        self.aussetzer_still = 0           # während Stille (z. B. beim Start, beim Verbinden der Anschlüsse) – nur fürs Protokoll
        self.hoerbar = False
        self.last = 0.0
        self.laeuft = True
        self.zaehler = 0
        self.midi_ports = {}               # JACK-Portname → (eigener Port, Anzeigename)
        self.midi_aus_ziele = {}           # JACK-Portname → Anzeigename
        self.ein_aus = set()               # abgeschaltete Eingänge (Anzeigenamen)
        self.aus_aus = set()
        self.roh_ein = collections.deque(maxlen=512)
        self.roh_aus = queue.Queue(maxsize=2048)
        self.din_fd = None
        self.din_status = ""
        self.din_baud = ""                         # welche Baudrate an der DIN-Buchse gilt (fürs Menü und Protokoll)
        self.din_geschrieben = None                # Uhrzeit: zuletzt etwas an den DIN-Ausgang geschrieben (direkt oder über JACK)
        self.din_bytes = 0                         # so viele Bytes gingen seit dem Start an den DIN-Ausgang
        self.din_fehler = ""                       # letzter Schreib-/Lesefehler an der Buchse
        self.din_belegt_zeit = 0.0
        self.din_gen = 0                           # zählt jedes Öffnen: alte Fäden enden, auch wenn das neue fd dieselbe Nummer hat
        self.din_sperre = threading.Lock()         # Thru (Lese-Faden) und eigene Nachrichten (Schreib-Faden) nie mitten in einer Nachricht mischen
        self.thru = True                           # MIDI-Thru: Kanal-Nachrichten der Eingänge gehen an die Ausgänge weiter
        self.thru_letzt = None                     # (bytes wie hinausgegangen, Uhrzeit, Kanal wie gekommen) – für die Anzeige
        self.thru_rein = 0                         # MIDI-Thru: 0 = alle Kanäle, 1–16 = nur dieser
        self.thru_raus = 0                         # MIDI-Thru: 0 = Kanal wie gekommen, 1–16 = auf diesen umschreiben
        self.thru_offen_din = {}                   # offene Noten je Thru-Weg (DIN direkt / über JACK) – siehe thru_umschreiben
        self.thru_offen_jack = {}
        self.ziele = {}                            # JACK-Portname eines Geräte-Eingangs → Ziel (eigener Ausgang je Gerät)
        self.quellen = {}                          # JACK-Portname eines Geräte-Ausgangs → (Schlüssel, physisch, DIN)
        self.noten_von = {}                        # Geräte-Schlüssel → wann zuletzt eine Note von dort kam
        self.spieler = frozenset()                 # Geräte, die in den letzten Minuten Noten spielten
        self.din_leser = None                      # gemeinsame Bibliothek: zyngemeinsam.midi.DinLeser (sonst die eigene Lesung unten)
        self._thru_n_alt = 0
        self.probe_st = None                       # „Probe mitschreiben“: Zustand der Bibliothek (mitschrift.ton_anbinden) – der Ton-Rückruf liest nur ["an"]
        self.probe_thru_n = 0                      # … weitergeleitete Nachrichten an JACK-Ausgänge, gezählt nur während einer Probe
        self.probe_ziel = {}                       # … Ausgang → Name in der Mitschrift („din“, „usb:streichfett“)
        self.zg_anschluss = {}                     # JACK-Portname einer Quelle → Anschluss im MIDI-Weg („din“, „usb:tr-8s“ …) für die Lämpchen
        self.testton = None                        # Bühnen-Check: 1 s leiser Testton am Ausgang (im Ton-Faden, siehe _lauf)
        self.ton_fertig = False                    # der Kern hat den laufenden Block schon gerechnet
        self.still_seit = 0.0                      # Ton-Wache: seit wann kommt kein Pegel, obwohl etwas klingen müsste (0 = alles gut)
        self.still_geheilt = 0                     # … wie oft schon geheilt
        self.still_zeit = 0.0                      # … wann zuletzt
        self.wache_zaehler = 0                     # … Stand des Zustands-Zählers beim letzten Blick (erkennt einen stehenden Ton-Rückruf)
        self.wache_zeit = 0.0
        self.ui = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.ui.setblocking(False)             # hängt die Oberfläche, darf die Maschine nie mit hängen
        self.block_nr = 0
        self.werk_stand = 0.0
        self.eltern = os.getppid()
        self.zustand_jeder = 1
        self.melde_q = collections.deque(maxlen=64)
        self.rec_q = None
        self.rec_datei = ""
        self.auto = {}                     # Muster → {Ziel: [64 Werte oder None]}   Ziel = ("p", spur, nr) oder ("g", nr)
        self.basis = {}                    # Ziel → Wert, den die Oberfläche zuletzt gesetzt hat
        self.auto_ist = {}                 # Ziel → Wert, der gerade klingt (läuft dem Ziel weich nach)
        self.auto_soll = {}
        self.auto_m = -1
        self.auto_schritt = -1
        self.fenster = None
        self._zustand_oeffnen()

    # ---- Zustand für die Oberfläche ----
    def _zustand_oeffnen(self):
        with open(ZUSTAND_DATEI, "wb") as f:
            f.write(b"\0" * ZUSTAND.size)
        self.zf = open(ZUSTAND_DATEI, "r+b")
        self.zm = mmap.mmap(self.zf.fileno(), ZUSTAND.size)

    def _zustand_schreiben(self):
        self.zaehler += 1
        z = self.kern.zustand()
        self.hoerbar = bool(z[0] > 0.5 or z[62] > 0.5)          # spielt oder Pads/Eingang klingen (wie tekk.klingt())
        self._still_zaehlen(z)
        if self.auto or self.auto_soll:
            self._auto(z)
        if z[19] > 0:                                           # live eingespielte Noten → Oberfläche trägt sie ein
            for i in range(int(z[19])):
                self.melde_q.append("R %d %d %d %d" % tuple(int(x) for x in z[20 + 4 * i:24 + 4 * i]))
        z[63] = self.werk_stand                                  # Fortschritt beim Klänge-Bauen (1 = fertig)
        ZUSTAND.pack_into(self.zm, 0, *z.tolist(), self.zaehler, self.rate, self.aussetzer, self.last, self.backend,
                          1 if self.rec_q is not None else 0, self.block)

    # ---- Ton-Wache: der Ton reißt nie ab (ab 1.51) ----
    # Der vorhandene Wächter merkt, wenn der Ton-Server (JACK) weg ist. Er merkt NICHT, wenn JACK munter weiterläuft und
    # trotzdem nichts mehr kommt: ein kaputter innerer Zustand im Kern (ein NaN in Filter, Hall oder Begrenzer bleibt NaN,
    # und NaN mal irgendetwas ist Stille) oder ein Ton-Rückruf, der nicht mehr drankommt. Beides sah man bisher erst daran,
    # dass nichts zu hören war – und half nur ein Neustart. Darum: spielt die Maschine, ist die Summe aufgedreht und ist
    # nicht alles stumm, dann MUSS Pegel kommen. Tut er das 1,5 s lang nicht, setzt der Kern seine inneren Zustände zurück
    # (tm_heilen); bleibt es danach still, endet die Ton-Maschine – die Oberfläche startet sie frisch, der Track läuft
    # weiter. Die paar Vergleiche je Zustands-Schreiben (rund 45-mal je Sekunde) fallen nicht ins Gewicht.

    def _still_zaehlen(self, z):
        if z[0] <= 0.5:                                         # steht die Maschine, ist Stille richtig
            self.still_seit = 0.0
            return
        stumm = int(z[37]) & 255                                # Spuren, die auf stumm stehen
        solo = int(self.kern.lib.tm_get_g(GI["solomask"])) & 255
        hoerbar = (solo if solo else 255) & ~stumm & 255
        if not hoerbar or self.kern.lib.tm_get_g(GI["vol"]) <= 0.0:
            self.still_seit = 0.0                               # alles stumm oder Summe zu: Stille ist gewollt
            return
        if max(z[13], z[14]) > 0.0:
            self.still_seit = 0.0
        elif not self.still_seit:
            self.still_seit = time.monotonic()

    def ton_wache(self):
        """aus dem Hauptfaden, alle paar Sekunden (siehe lauf)"""
        jetzt = time.monotonic()
        # 1. Der Ton-Rückruf kommt nicht mehr dran, obwohl der Ton-Server läuft (die Uhr läuft erst ab dem Stillstand weiter)
        if self.zaehler != self.wache_zaehler or not self.wache_zeit:
            self.wache_zaehler, self.wache_zeit = self.zaehler, jetzt
        elif self.backend == 1 and jetzt - self.wache_zeit > 2.0:
            notiz(f"Ton-Wache: der Ton-Rückruf steht seit {jetzt - self.wache_zeit:.1f} s – Ton-Maschine startet neu")
            self.melden("F Ton neu gestartet")
            self.laeuft = False
            return
        # 2. Der Rückruf läuft, aber es kommt kein Pegel, obwohl etwas klingen müsste
        if not self.still_seit or jetzt - self.still_seit < 1.5:
            return
        self.still_seit = 0.0
        if jetzt - self.still_zeit > 60.0:                      # lange alles gut: der nächste Fall fängt wieder sanft an
            self.still_geheilt = 0
        self.still_zeit = jetzt
        self.still_geheilt += 1
        if self.still_geheilt <= 2 and hasattr(self.kern.lib, "tm_heilen"):
            notiz(f"Ton-Wache: kein Pegel, obwohl etwas klingen müsste – Kern wird geheilt ({self.still_geheilt}.)")
            self.kern.befehl(self.kern.lib.tm_heilen)           # läuft im Ton-Rückruf, nicht hier
            self.melden("F Ton neu gestartet")
        else:
            notiz("Ton-Wache: bleibt still – Ton-Maschine startet neu")
            self.melden("F Ton neu gestartet")
            self.laeuft = False

    # ---- aufgezeichnete Regler-Bewegungen (läuft im Ton-Rückruf, je Block) ----
    def _setz(self, ziel, v):
        if ziel[0] == "p":
            self.kern.lib.tm_set_p(ziel[1], ziel[2], v)
        else:
            self.kern.lib.tm_set_g(ziel[1], v)

    def _basis(self, ziel, v):
        if not (v == v and abs(v) < 1e6):                       # NaN oder Unsinn nie in den Kern lassen
            return
        self.basis[ziel] = v
        if ziel in self.auto_ist:
            self.auto_ist[ziel] = v
        self._setz(ziel, v)

    def _auto_setzen(self, m, ziel, werte):
        if ziel is None:
            self.auto.pop(m, None)
        elif werte is None:
            self.auto.get(m, {}).pop(ziel, None)
        else:
            self.auto.setdefault(m, {})[ziel] = werte

    def _auto(self, z):
        spielt, m, schritt = z[0] > 0.5, int(z[2]), int(z[1])
        if not spielt or m != self.auto_m:
            for ziel in self.auto_soll:                         # Muster gewechselt oder Stop: zurück auf die Regler-Stellung
                if ziel in self.basis and (not spielt or ziel not in self.auto.get(m, {})):
                    self._setz(ziel, self.basis[ziel])
                    self.auto_ist.pop(ziel, None)
            self.auto_soll = {zi: v for zi, v in self.auto_soll.items() if zi in self.auto_ist}
            self.auto_m = m if spielt else -1
            self.auto_schritt = -1
            if not spielt:
                return
        bahnen = self.auto.get(m)
        if not bahnen:
            return
        if schritt != self.auto_schritt:
            self.auto_schritt = schritt
            for ziel, werte in bahnen.items():
                v = werte[schritt] if schritt < len(werte) else None
                if v is not None:
                    self.auto_soll[ziel] = v
                    self.auto_ist.setdefault(ziel, self.basis.get(ziel, v))
        for ziel, soll in self.auto_soll.items():
            ist = self.auto_ist.get(ziel)
            if ist is None or ist == soll:
                continue
            ist += (soll - ist) * 0.3
            if abs(soll - ist) < 1e-3:
                ist = soll
            self.auto_ist[ziel] = ist
            self._setz(ziel, ist)

    spitze = 0.0
    spitze_fenster = 0.0                # höchster Block seit der letzten „eng“-Zeile (nicht nur der letzten 5 s)
    einstieg_spitze = 0.0               # spätester Einstieg in den Rückruf (Anteil des Blocks), seit der letzten Zeile
    einstieg_spaet = 0                  # wie oft der Rückruf erst nach der Hälfte des Blocks drankam
    aussetzer_gemeldet = 0
    still_gemeldet = 0
    wache_stand = 0
    eng_zeit = 0.0

    def _an_wache(self, n):
        """Hörbare Aussetzer auch der ZynSimple-Wache melden (eine Zeile je Aussetzer) – deren Zählung aus dem
        JACK-Protokoll blieb auf dem Gerät immer 0. Nie blockierend, Fehler egal."""
        try:
            with open(os.environ.get("ZS_AUSSETZER", "/run/zynsimple-aussetzer"), "a", encoding="utf-8") as f:
                f.write("tekk-maschine: hörbarer Aussetzer\n" * min(n, 50))
        except OSError:
            pass

    def lage_pruefen(self):
        """alle paar Sekunden aus dem Hauptfaden: wurde es eng (Block zu lang, Aussetzer), kommt das ins Protokoll"""
        s, self.spitze = self.spitze, 0.0
        self.spitze_fenster = max(self.spitze_fenster, s)
        neu = self.aussetzer - self.aussetzer_gemeldet
        still = self.aussetzer_still - self.still_gemeldet
        if self.aussetzer > self.wache_stand:
            self._an_wache(self.aussetzer - self.wache_stand)
            self.wache_stand = self.aussetzer
        if (s > 0.8 or neu > 0) and time.monotonic() - self.eng_zeit > 20.0:
            self.eng_zeit = time.monotonic()
            self.aussetzer_gemeldet = self.aussetzer
            self.still_gemeldet = self.aussetzer_still
            e_, n_ = self.einstieg_spitze, self.einstieg_spaet
            notiz(f"eng: längster Block {max(s, self.spitze_fenster) * 100:.0f} % der Zeit, {neu} neue Aussetzer (gesamt {self.aussetzer}), Last {self.last * 100:.0f} %, "
                  f"Befehle wartend {len(self.kern.q)} · Einstieg bis {e_ * 100:.0f} % spät ({n_}× nach der Blockmitte)"
                  + (f" · dazu {still} in der Stille" if still else ""))
            self.spitze_fenster, self.einstieg_spitze, self.einstieg_spaet = 0.0, 0.0, 0
        elif still >= 5 and time.monotonic() - self.eng_zeit > 300.0:
            # Stille-Aussetzer (Start, Anschlüsse verbinden) hört niemand – nur selten zusammengefasst ins Protokoll
            self.eng_zeit = time.monotonic()
            self.still_gemeldet = self.aussetzer_still
            notiz(f"still: {still} Aussetzer, während nichts klang (gesamt {self.aussetzer_still}) – nicht hörbar")

    def melden(self, text):
        try:
            self.ui.sendto(text.encode("utf-8"), UI_SOCK)
        except OSError:
            pass

    def _sicher_voreinstellen(self):
        """Bis die Oberfläche ihre Einstellungen schickt: gespielte Noten lösen keinen Klang aus, und die Maschine schickt
        keine Noten nach außen (auf der Bühne spielte die Handpan wahllos und laut die gewählte Spur)."""
        try:
            self.kern.lib.tm_set_g(GI["notes_out"], 0.0)
            self.kern.lib.tm_set_g(GI["midi_track"], -1.0)
        except Exception as e:
            log("Voreinstellung:", e)

    # ---- ein Block Ton ----
    def _lauf(self, n, ein_l, ein_r, aus_l, aus_r, midi):
        t0 = time.perf_counter()
        while self.roh_ein:
            midi.append((0, self.roh_ein.popleft()))
        for _, d_ in midi:
            if len(d_) == 3 and d_[0] & 0xF0 == 0x90 and d_[2] > 0 and len(self.melde_q) < 64:
                self.melde_q.append("N %d %d %d" % (d_[1], d_[2], (d_[0] & 15) + 1))
        raus = self.kern.block(n, ein_l, ein_r, aus_l, aus_r, midi)
        self.ton_fertig = True                                  # ab hier ist der Block gerechnet (siehe Rückruf: ein Fehler danach macht ihn nicht stumm)
        if self.testton is not None:
            self._testton_block(n, aus_l, aus_r)
        if self.rec_q is not None:
            try:
                self.rec_q.put_nowait(np.stack([aus_l, aus_r], axis=1))
            except queue.Full:
                pass
        if self.mik_q is not None:                              # Aufnahme für die Pads, mono: der rohe Eingang oder der Gesamt-Ausgang
            try:
                if self.mik_quelle == "ausgang":
                    self.mik_q.put_nowait((aus_l + aus_r) * 0.5)
                elif ein_l is not None:
                    self.mik_q.put_nowait((ein_l + (ein_r if ein_r is not None else ein_l)) * 0.5)
            except queue.Full:
                pass
        self.block_nr += 1                                      # Zustand für die Anzeige: gut 40-mal je Sekunde genügt
        if self.auto or self.auto_soll or self.block_nr % self.zustand_jeder == 0:
            self._zustand_schreiben()
        anteil = (time.perf_counter() - t0) / (n / self.rate)
        self.last = self.last * 0.95 + 0.05 * anteil
        if anteil > self.spitze:
            self.spitze = anteil
        return raus

    def _testton_block(self, n, aus_l, aus_r):
        """Bühnen-Check: ein leiser Sinus (440 Hz) wird zur Summe gelegt, weich ein- und ausgeblendet; gemessen wird die Spitze
        am Ausgang. Am Ende geht „TT <dB>“ an die Oberfläche. Nur Rechnen auf 256 Werten – kein Warten im Ton-Faden."""
        tt = self.testton
        try:
            k = min(n, tt["n"] - tt["pos"])
            if k > 0:
                i = np.arange(tt["pos"], tt["pos"] + k)
                huelle = np.minimum(1.0, np.minimum(i, tt["n"] - i) / tt["rampe"])
                w = (tt["amp"] * huelle * np.sin(i * tt["w"])).astype(np.float32)
                aus_l[:k] += w
                aus_r[:k] += w
                tt["pos"] += k
                tt["spitze"] = max(tt["spitze"], float(np.max(np.abs(aus_l[:k]))), float(np.max(np.abs(aus_r[:k]))))
            if tt["pos"] >= tt["n"]:
                self.testton = None
                db = 20.0 * np.log10(max(tt["spitze"], 1e-9))
                self.melde_q.append("TT %.1f" % db)
        except Exception:
            self.testton = None

    # ---- JACK ----
    def jack_starten(self):
        import jack
        c = jack.Client("tekk", no_start_server=True)
        self.c = c
        self.rate, self.block = c.samplerate, c.blocksize
        self.kern = Kern(self.rate)
        self.kern.je_block = 48
        self._sicher_voreinstellen()
        self.aus = [c.outports.register("aus_l"), c.outports.register("aus_r")]
        self.ein = [c.inports.register("ein_1"), c.inports.register("ein_2")]
        self.midi_aus = c.midi_outports.register("midi_aus")

        self.rueckruf_fehler = 0

        @c.set_process_callback
        def process(frames):
            try:
                # Wie spät kommt der Rückruf dran? (Proben seit Beginn des JACK-Zyklus.) Ist der Einstieg spät, der Block
                # selbst aber kurz, liegt die Ursache eines Aussetzers VOR unserem Code (anderes Programm, System, Karte).
                sp = c.frames_since_cycle_start / frames
                if sp > self.einstieg_spitze:
                    self.einstieg_spitze = sp
                if sp > 0.5:
                    self.einstieg_spaet += 1
                self.ton_fertig = False
                lauf(frames)
            except Exception as e:                         # nie den Ton-Faden sterben lassen
                self.rueckruf_fehler += 1
                if self.rueckruf_fehler < 5:
                    import traceback
                    notiz("Fehler im Ton-Rückruf: " + traceback.format_exc()[-600:].replace("\n", " | "))
                    log("Rückruf:", repr(e))
                if not self.ton_fertig:                    # der Kern hat den Block nicht gerechnet: Stille statt Müll.
                    for p in self.aus:                     # War er schon fertig (Fehler erst bei Anzeige/MIDI/Mitschnitt), bleibt der Ton
                        p.get_array().fill(0)

        def lauf(frames):
            midi, thru = [], []
            thru_an, t_rein, t_raus, t_offen = self.thru, self.thru_rein, self.thru_raus, self.thru_offen_jack
            letzt_k = None
            akt, jetzt_ = (zg.midiweg.aktivitaet if zg.da else None), None
            pst = self.probe_st
            for name, (port, anzeige) in list(self.midi_ports.items()):
                if anzeige in self.ein_aus:
                    continue
                q = self.quellen.get(name)
                anschluss = self.zg_anschluss.get(name) if akt is not None else None
                for off, daten in port.incoming_midi_events():
                    d = bytes(daten)
                    midi.append((off, d))
                    if anschluss:                               # Lämpchen im MIDI-Weg (nur Speicher, kein Warten)
                        try:
                            jetzt_ = jetzt_ or time.time()
                            akt(anschluss, d, jetzt_)
                        except Exception:
                            pass
                    if q is not None and d and 0x80 <= d[0] <= 0xEF:
                        if d[0] & 0xF0 == 0x90 and len(d) == 3 and d[2]:
                            self.noten_von[q[0]] = time.monotonic()
                        if thru_an and q[1]:                    # nur von echten Geräten (keine Programme) weiterleiten
                            w = thru_umschreiben(d, t_rein, t_raus, t_offen)
                            if w is not None:
                                thru.append((off, w, q[0], q[2]))
                                letzt_k = d[0] & 0x0F
            if len(midi) > 1:
                midi.sort(key=lambda e: e[0])
            while self.roh_ein:                                 # von der DIN-Buchse direkt (zum Ausgang der Buchse ging es schon im Lese-Faden)
                d = self.roh_ein.popleft()
                midi.append((0, d))
                if thru_an and d and 0x80 <= d[0] <= 0xEF:
                    w = thru_umschreiben(d, t_rein, t_raus, t_offen)
                    if w is not None:
                        thru.append((0, w, "din-buchse", True))
                        letzt_k = d[0] & 0x0F
            raus = self._lauf(frames, self.ein[0].get_array(), self.ein[1].get_array(),
                              self.aus[0].get_array(), self.aus[1].get_array(), midi)
            self.midi_aus.clear_buffer()                        # alles Eigene (nur für Verbindungen von Hand)
            for off, d in raus:
                try:
                    self.midi_aus.write_midi_event(off, d)
                except Exception:
                    pass
            spieler, aus_aus, gesendet = self.spieler, self.aus_aus, False
            for z in list(self.ziele.values()):                 # je Gerät ein eigener Ausgang
                z.port.clear_buffer()
                if not z.da or z.anzeige in aus_aus:
                    continue
                if not (raus or thru):
                    continue
                ev, n_thru = ziel_ereignisse(z.schluessel, z.din, raus, thru, spieler)
                gesendet = gesendet or n_thru > 0
                if pst is not None and pst["an"]:               # Probe läuft: mitzählen, was an dieses Gerät geht (nur Speicher)
                    try:
                        zn = self.probe_ziel.get(z.schluessel)
                        if zn is None:
                            zn = self.probe_ziel[z.schluessel] = mitschrift.ziel_name(z)
                        jetzt_ = jetzt_ or time.time()
                        for _, d in ev:
                            if d and d[0] < 0xF0:
                                zg.probe.midi_aus(zn, d, jetzt_)
                        self.probe_thru_n += n_thru
                    except Exception:
                        pass
                for off, d in ev:
                    try:
                        z.port.write_midi_event(off, d)
                        if z.din:
                            self.din_geschrieben = time.time()
                            self.din_bytes += len(d)
                    except Exception:
                        pass
            if self.din_fd is not None:
                for off, d in raus:
                    try:
                        self.roh_aus.put_nowait(d)
                    except queue.Full:
                        pass
                for off, d, q, q_din in thru:
                    if not q_din:                               # von USB-Geräten → auch an die DIN-Buchse
                        try:
                            self.roh_aus.put_nowait(d)
                            gesendet = "MIDI-Buchse" not in aus_aus or gesendet
                        except queue.Full:
                            pass
            if gesendet and thru:
                self.thru_letzt = (thru[-1][1], time.time(), thru[-1][1][0] & 0x0F if letzt_k is None else letzt_k)

        @c.set_xrun_callback
        def xrun(delay):
            # JACK meldet jeden Aussetzer im ganzen Ton-Server – auch die beim Umstecken von Anschlüssen direkt nach dem
            # Start (bis 0.79 stand deshalb nach jedem Start „1–4 Aussetzer“ im Protokoll, obwohl noch nichts spielte).
            if self.hoerbar:
                self.aussetzer += 1
            else:
                self.aussetzer_still += 1

        @c.set_shutdown_callback
        def weg(status, grund):
            # der Ton-Server hat uns abgehängt oder ist neu gestartet: sofort enden, die Oberfläche startet uns frisch
            notiz(f"JACK hat die Verbindung beendet: {grund}")
            self.laeuft = False

        self.zustand_jeder = max(1, int(self.rate / self.block / 45))
        c.activate()
        self._audio_verbinden()
        self.backend = 1
        log(f"JACK: {self.rate} Hz, Block {self.block}")
        threading.Thread(target=self._midi_suchen, daemon=True).start()
        if not os.environ.get("TM_KEIN_USBMIKRO"):
            threading.Thread(target=self._usb_wache, daemon=True).start()

    def _audio_verbinden(self):
        c = self.c
        try:
            for i, z in enumerate(c.get_ports(is_audio=True, is_input=True, is_physical=True)[:2]):
                try:
                    c.connect(self.aus[i], z)
                except Exception:
                    pass
            for i, q in enumerate(c.get_ports(is_audio=True, is_output=True, is_physical=True)[:2]):
                try:
                    c.connect(q, self.ein[i])
                except Exception:
                    pass
        except Exception as e:
            log("Verbinden:", e)

    # ---- USB-Mikros (usbmikro.py): erkennen, Brücke starten, auf den Eingang legen ----
    usb = None
    usb_nur = False                                             # True: nur das USB-Mikro, der Eingang des Zynthian ist abgehängt

    def _usb_wache(self):
        import usbmikro
        self.usb = usbmikro.Wache(melden=lambda t: self.melde_q.append(t if t.startswith("F ") else "F " + t),
                                  verbinden=self._usb_verbinden, trennen=self._usb_trennen)
        if getattr(self, "usb_wunsch", None):
            self.usb_einstellen(self.usb_wunsch)
        vorher = None
        while self.laeuft:
            try:
                self.usb.tick()
                stand = self.usb.zustand()
                if stand != vorher:
                    vorher = stand
                    self._geraete_schreiben(self.geraete())
            except Exception as e:
                log("USB-Mikro:", e)
            for _ in range(30):                                 # alle 3 s nachsehen (ein paar kleine Dateien unter /proc)
                if not self.laeuft:
                    break
                time.sleep(0.1)
        try:
            self.usb.ende()
        except Exception:
            pass

    def _usb_verbinden(self, name, kanaele):
        c = self.c
        try:
            ports = [p for p in c.get_ports(is_audio=True, is_output=True) if p.name.startswith(name + ":")]
        except Exception:
            return False
        if not ports:
            return False
        ports.sort(key=lambda p: p.name)
        ziele = [(ports[0], self.ein[0]), (ports[0] if len(ports) == 1 or kanaele == 1 else ports[1], self.ein[1])]
        for q, z in ziele:
            try:
                c.connect(q, z)
            except Exception:
                pass
        if self.usb_nur:
            self._physisch_trennen()
        return True

    def _usb_trennen(self, name):
        if self.usb_nur and not any(g.get("verbunden") for g in (self.usb.geraete.values() if self.usb else []) if "usbmikro-" + g["id"] != name):
            self._audio_verbinden()                             # kein USB-Mikro mehr: der Eingang des Zynthian kommt zurück

    def _physisch_trennen(self):
        try:
            for q in self.c.get_ports(is_audio=True, is_output=True, is_physical=True):
                for z in self.ein:
                    try:
                        self.c.disconnect(q, z)
                    except Exception:
                        pass
        except Exception:
            pass

    def usb_einstellen(self, b):
        if self.usb is None:
            return
        if "aus" in b:
            self.usb.aus = {str(x) for x in b["aus"]}
        if "an" in b:
            self.usb.an = bool(b["an"])
        if "pegel" in b and int(b["pegel"]) != self.usb.pegel:
            self.usb.pegel_neu(int(b["pegel"]))
        if "nur" in b and bool(b["nur"]) != self.usb_nur:
            self.usb_nur = bool(b["nur"])
            if self.usb_nur and any(g.get("verbunden") for g in self.usb.geraete.values()):
                self._physisch_trennen()
            elif not self.usb_nur:
                self._audio_verbinden()

    @staticmethod
    def _anzeige(port):
        name = port.name
        try:
            al = [a for a in port.aliases if ":" in a]
            if al:
                name = al[-1].split(":", 1)[1]
        except Exception:
            pass
        for v in ("alsa_pcm:", "a2j:", "system:"):
            name = name.replace(v, "")
        return name[:40]

    @staticmethod
    def _sackgasse(port):
        """Die USB-Buchse „Zynthian als MIDI-Gerät am Rechner“ (f_midi). Hängt dort kein Rechner, nimmt sie nichts ab – und der
        Ton-Server wartet nach jedem Byte zehn Sekunden auf sie. Nach gut elf Minuten Takt-Signal (2^18 Blöcke: dann ist seine
        Weck-Leitung voll) bleibt der ganze Ton-Server stehen. Genau das war der Ton-Abriss alle 11½ Minuten. Dorthin senden wir nie."""
        namen = [port.name]
        try:
            namen += list(port.aliases)
        except Exception:
            pass
        return any(w in n.lower().replace("_", "-") for n in namen for w in ("f-midi", "gadget"))

    @staticmethod
    def _namen(port):
        namen = [port.name]
        try:
            namen += list(port.aliases)
        except Exception:
            pass
        return namen

    SPIELER_ZEIT = 300.0                                         # so lange gilt ein Gerät nach seiner letzten Note als „spielt selbst“

    def spieler_neu(self):
        jetzt = time.monotonic()
        try:
            self.spieler = frozenset(k for k, t in list(self.noten_von.items()) if jetzt - t < self.SPIELER_ZEIT)
        except RuntimeError:                                    # gerade im Ton-Faden geändert – beim nächsten Mal
            pass

    def _midi_suchen(self):
        """Neue MIDI-Geräte finden (auch frisch eingesteckte): Eingänge einzeln; jedes Gerät, das MIDI empfängt, bekommt einen
        eigenen Ausgang (aus_N) – so geht Thru nie an das Gerät zurück, von dem es kam, und Noten nie an ein Gerät, das selbst spielt."""
        n = 0
        n_aus = 0
        alt = None
        while self.laeuft:
            try:
                for q in self.c.get_ports(is_midi=True, is_output=True):
                    if q.name in self.midi_ports:
                        # Gerät war kurz weg (Kabel gewackelt, aus- und eingeschaltet): sein Anschluss kommt mit demselben Namen
                        # wieder, die Verbindung zu uns ist aber fort – bis 1.30 blieb der Eingang (Takt der TR-8S, Noten der
                        # Handpan) dann tot, bis die Ton-Maschine neu startete. Der Ausgang wurde schon immer neu verbunden.
                        try:
                            port = self.midi_ports[q.name][0]
                            if not any(p.name == q.name for p in self.c.get_all_connections(port)):
                                self.c.connect(q, port)
                                notiz(f"MIDI-Eingang wieder verbunden: {self._anzeige(q)}")
                        except Exception:
                            pass
                        continue
                    if q.name.startswith("tekk:") or "through" in q.name.lower() or self._sackgasse(q):
                        continue
                    n += 1
                    port = self.c.midi_inports.register(f"midi_{n}")
                    namen = self._namen(q)
                    din = ist_din_name(namen)                    # DIN über ttymidi o. ä. ist ein eigenes Programm, gilt aber als Gerät
                    self.quellen[q.name] = (geraet_schluessel(namen), bool(getattr(q, "is_physical", False)) or din, din)
                    self.midi_ports[q.name] = (port, self._anzeige(q))
                    if zg.da:
                        self.zg_anschluss[q.name] = "din" if din else "usb:" + zg.midi_alsa_schluessel(self._anzeige(q))
                    try:
                        self.c.connect(q, port)
                    except Exception as e:
                        log("MIDI verbinden:", e)
                da = set()
                for z in self.c.get_ports(is_midi=True, is_input=True):
                    if z.name.startswith("tekk:") or "through" in z.name.lower():
                        continue
                    if not getattr(z, "is_physical", False) and not ist_din_name(self._namen(z)):
                        continue
                    if self._sackgasse(z):                      # nie dorthin senden (siehe oben) – und lösen, falls doch verbunden
                        try:
                            for p in self.c.get_all_connections(z):
                                if p.name.startswith("tekk:"):
                                    self.c.disconnect(p, z)
                        except Exception:
                            pass
                        continue
                    da.add(z.name)
                    anz = self._anzeige(z)
                    self.midi_aus_ziele[z.name] = anz
                    ziel = self.ziele.get(z.name)
                    if ziel is None:
                        n_aus += 1
                        namen = self._namen(z)
                        ziel = Ziel(self.c.midi_outports.register(f"aus_{n_aus}"), anz, geraet_schluessel(namen), ist_din_name(namen))
                        self.ziele[z.name] = ziel
                    ziel.anzeige, ziel.da = anz, True
                    try:
                        if not any(p.name == z.name for p in self.c.get_all_connections(ziel.port)):
                            self.c.connect(ziel.port, z)
                    except Exception:
                        pass
                for k in [k for k in self.midi_aus_ziele if k not in da]:
                    self.midi_aus_ziele.pop(k, None)
                for k, ziel in list(self.ziele.items()):        # Anschluss bleibt (abmelden während des Rückrufs wäre gefährlich), ruht nur
                    if k not in da:
                        ziel.da = False
            except Exception as e:
                log("MIDI suchen:", e)
            self.spieler_neu()
            self._din_pruefen()
            stand = self.geraete()
            if stand != alt:
                alt = stand
                self._geraete_schreiben(stand)
            time.sleep(2.0)

    # ---- DIN-Buchse direkt (wenn JACK sie nicht hat) ----
    def _din_in_jack(self):
        namen = [a for _, a in self.midi_ports.values()] + list(self.midi_aus_ziele.values())
        return ist_din_name(namen) or any(q[2] for q in list(self.quellen.values())) or any(z.din and z.da for z in list(self.ziele.values()))

    def _din_pruefen(self):
        if zg.da:
            return self._din_gemeinsam()
        if self.din_fd is not None or not os.path.exists(DIN):
            return
        if self._din_in_jack():
            self.din_status = "über JACK"
            return
        if time.monotonic() - self.din_belegt_zeit < 3.0:         # belegt: alle 3 s wieder nachsehen (ZynSimple gibt die Buchse frei)
            return
        andere = tty_benutzer(DIN)
        if andere:
            self.din_belegt_zeit = time.monotonic()
            if self.din_status != "belegt":
                notiz(f"DIN-Buchse {DIN} ist belegt von {', '.join(andere)} – nicht direkt geöffnet (zwei Leser zerstückeln die Noten)")
            self.din_status, self.din_fehler = "belegt", "von " + ", ".join(andere)
            return
        overlay = False
        try:
            with open("/boot/firmware/config.txt", encoding="utf-8", errors="replace") as f:
                overlay = "midi-uart" in f.read()
        except OSError:
            pass
        baud = os.environ.get("TM_DIN_BAUD") or ("38400" if overlay else "31250")
        try:
            # stty kennt 31250 nicht (bis 1.04 fiel es dann still auf 38400 zurück – das stimmt nur mit dem Overlay „midi-uart“,
            # ohne kam am Synth nur Kauderwelsch an). Erst roh stellen, dann die echte Rate über termios2 setzen.
            if subprocess.call(["stty", "-F", DIN, baud, "raw", "-echo"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) != 0:
                subprocess.call(["stty", "-F", DIN, "38400", "raw", "-echo"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            fd = os.open(DIN, os.O_RDWR | os.O_NOCTTY)
            os.set_blocking(fd, True)
            if baud == "31250":
                self.din_baud = "31250 Baud" if baud_setzen(fd, 31250) else "38400 Baud – 31250 ließ sich nicht setzen!"
            else:
                self.din_baud = baud + " Baud" + (" (Overlay midi-uart: an der Buchse 31250)" if overlay and baud == "38400" else "")
            self.din_gen += 1
            self.din_fd = fd
            self.din_status, self.din_fehler = "direkt", ""
            threading.Thread(target=self._din_lesen, args=(fd, self.din_gen), daemon=True).start()
            threading.Thread(target=self._din_schreiben, args=(fd, self.din_gen), daemon=True).start()
            log("DIN-Buchse direkt geöffnet")
            notiz(f"DIN-Buchse direkt geöffnet: {DIN}, {self.din_baud}")
        except OSError as e:
            self.din_status = "belegt" if e.errno == 16 else "geht nicht"
            self.din_fehler = str(e)

    # ---- DIN-Buchse über die gemeinsame Bibliothek (midi.DinLeser) ----
    def _din_thru_werte(self):
        an = bool(self.thru) and "MIDI-Buchse" not in self.aus_aus and "MIDI-Buchse" not in self.ein_aus
        return (an, int(self.thru_rein), int(self.thru_raus))

    def _din_gemeinsam(self):
        """Ein DinLeser für die ganze Laufzeit: er wartet selbst, solange ein anderes Programm (ttymidi) die Buchse hat, und
        öffnet nach Fehlern alle 2 s neu. Thru-Werte kommen von der Oberfläche (aus dem MIDI-Weg, Befehl „midi“)."""
        if self.din_leser is not None:
            self._din_leser_stand()
            return
        if not os.path.exists(DIN):
            return
        if self._din_in_jack():
            self.din_status = "über JACK"
            return
        klasse = din_leser_klasse()
        leser = klasse(self, pfad=DIN, bei_nachricht=self._din_nachricht, bei_takt=self._din_takt, melden=notiz,
                       thru=self._din_thru_werte())
        self.din_leser = leser
        leser.start()
        threading.Thread(target=self._din_schreiben_gemeinsam, daemon=True, name="din-schreiben").start()
        log("DIN-Buchse: gemeinsamer DinLeser gestartet")
        self._din_leser_stand()

    def _din_leser_stand(self):
        l_ = self.din_leser
        st = str(l_.zustand)
        self.din_fd = l_.fd
        if l_.fd is not None:
            self.din_status, self.din_fehler = "direkt", ""
            self.din_baud = (l_.baud or {}).get("text", "")
        elif st.startswith("wartet"):
            self.din_status, self.din_fehler = "belegt", "von " + st.split(":", 1)[-1].strip(" )") if ":" in st else st
        elif st.startswith("noch nicht"):
            self.din_status = ""
        else:
            self.din_status, self.din_fehler = "geht nicht", st

    def _din_nachricht(self, m, t):
        """Rückruf im Lese-Faden des DinLesers (das Thru ist da schon draußen): an den Ton, Note fürs Mithören."""
        if "MIDI-Buchse" in self.ein_aus:
            return
        self.roh_ein.append(m)
        if m[0] & 0xF0 == 0x90 and len(m) == 3 and m[2]:
            self.noten_von["din-buchse"] = time.monotonic()
            if len(self.melde_q) < 64:
                self.melde_q.append("ND %d %d %d" % (m[1], m[2], (m[0] & 15) + 1))
        l_ = self.din_leser
        if l_ is not None and l_.thru_n != self._thru_n_alt:
            self._thru_n_alt = l_.thru_n
            _, _, raus = l_.thru_werte()
            w = bytes([(m[0] & 0xF0) | (raus - 1)]) + bytes(m[1:]) if raus else bytes(m)
            self.thru_letzt = (w, time.time(), m[0] & 0x0F)

    def _din_takt(self, b, t):
        if "MIDI-Buchse" not in self.ein_aus:
            self.roh_ein.append(bytes([b]))

    def _din_schreiben_gemeinsam(self):
        while self.laeuft and self.din_leser is not None:
            try:
                d = self.roh_aus.get(timeout=1.0)
            except queue.Empty:
                continue
            if "MIDI-Buchse" in self.aus_aus:
                continue
            self.din_leser.senden(d)

    def _lampen(self):
        """MIDI-Weg: was dieser Prozess gesehen hat (DIN, USB) einmal je Sekunde nach /tmp legen, damit Oberfläche, Zentrale
        und andere Programme die Lämpchen sehen; erkannte Kanäle speichern. Eigener Faden, weil das Speichern eines erkannten
        Kanals auf die Karte geht – darauf darf weder der Ton noch die Befehls-Schleife warten."""
        try:
            zg.midiweg.lesen()                                  # Stand in den Speicher (Kanal-Selbsterkennung braucht ihn)
        except Exception:
            pass
        n = 0
        while self.laeuft:
            time.sleep(1.0)
            n += 1
            try:
                if n % 5 == 0:
                    zg.midiweg.lesen()
                zg.midiweg.aktivitaet_schreiben("Tekk-Maschine")
            except Exception as e:
                if n < 3:
                    log("Lämpchen:", e)

    def din_schliessen(self, fd, grund):
        """Fehler an der Buchse: schließen und protokollieren – die Geräte-Suche öffnet sie nach 2 s neu (früher blieb der
        Schreib-Faden nach einem Fehler einfach stehen, und es ging nie wieder etwas hinaus)."""
        if self.din_fd != fd:
            return
        self.din_gen += 1
        self.din_fd = None
        self.din_status, self.din_fehler = "geht nicht", grund
        notiz(f"DIN-Buchse: {grund} – wird neu geöffnet")
        try:
            os.close(fd)
        except OSError:
            pass

    def _din_lesen(self, fd, gen=None):
        """liest die DIN-Buchse. MIDI-Thru gleich hier: Kanal-Nachrichten gehen sofort zurück an den Ausgang der Buchse
        (kein Umweg über den Ton-Faden, also keine Block-Verzögerung) – immer als ganze Nachricht mit Statusbyte."""
        leser = MidiLeser()
        gen = self.din_gen if gen is None else gen
        while self.laeuft and self.din_fd == fd and self.din_gen == gen:
            try:
                import select                                   # mit Zeitgrenze: so endet der Faden auch, wenn die Buchse neu geöffnet wurde
                if not select.select([fd], [], [], 0.5)[0]:
                    continue
                if self.din_gen != gen:
                    break
                d = os.read(fd, 64)
            except (ValueError, InterruptedError):
                break
            except BlockingIOError:
                time.sleep(0.002)
                continue
            except OSError as e:
                if self.din_gen == gen:
                    self.din_schliessen(fd, f"Lesefehler: {e}")
                break
            if not d:
                time.sleep(0.05)                                # Ende der Datei (keine echte Buchse) – nicht im Kreis drehen
                continue
            if "MIDI-Buchse" in self.ein_aus:
                continue
            weiter, letzt_k = [], 0
            thru_an = self.thru and "MIDI-Buchse" not in self.aus_aus
            t_rein, t_raus = self.thru_rein, self.thru_raus
            for m in leser.futter(d):
                self.roh_ein.append(m)
                if 0x80 <= m[0] <= 0xEF:
                    if m[0] & 0xF0 == 0x90 and len(m) == 3 and m[2]:
                        self.noten_von["din-buchse"] = time.monotonic()
                    if thru_an:
                        w = thru_umschreiben(m, t_rein, t_raus, self.thru_offen_din)
                        if w is not None:
                            weiter.append(w)
                            letzt_k = m[0] & 0x0F
            if weiter:
                if self.din_senden(b"".join(weiter)):
                    self.thru_letzt = (weiter[-1], time.time(), letzt_k)

    def din_senden(self, d):
        """ganze Nachrichten an die DIN-Buchse; die Sperre hält Thru und eigene Nachrichten auseinander.
        Schreibt alles (auch wenn das System nur einen Teil auf einmal nimmt); ein Fehler wird nie verschluckt."""
        if self.din_leser is not None:
            return self.din_leser.senden(d)
        fd = self.din_fd
        if fd is None:
            return False
        with self.din_sperre:
            try:
                rest = memoryview(d)
                while rest:
                    try:
                        n = os.write(fd, rest)
                    except BlockingIOError:                     # Puffer voll (sollte blockierend nie kommen): kurz warten
                        time.sleep(0.001)
                        continue
                    rest = rest[n:]
            except OSError as e:
                self.din_schliessen(fd, f"Schreibfehler: {e}")
                return False
        self.din_geschrieben = time.time()
        self.din_bytes += len(d)
        return True

    def _din_schreiben(self, fd, gen=None):
        gen = self.din_gen if gen is None else gen
        while self.laeuft and self.din_fd == fd and self.din_gen == gen:
            try:
                d = self.roh_aus.get(timeout=1.0)
            except queue.Empty:
                continue
            if "MIDI-Buchse" in self.aus_aus or self.din_gen != gen:
                continue
            self.din_senden(d)

    # ---- ohne JACK: stumm weiterlaufen (PC, Tests) ----
    def stumm_starten(self):
        self.kern = Kern(self.rate)
        self._sicher_voreinstellen()
        self.zustand_jeder = max(1, int(self.rate / self.block / 45))
        self.backend = 2
        log("Kein JACK – die Maschine läuft stumm (Takt und Anzeige gehen)")

        def din_wache():                                        # auch ohne JACK: DIN-Buchse direkt, damit wenigstens Thru geht
            while self.laeuft and self.backend == 2 and self.din_fd is None:
                self._din_pruefen()
                time.sleep(2.0)
        if not os.environ.get("TM_KEIN_DIN"):
            threading.Thread(target=din_wache, daemon=True).start()

        def lauf():
            a, b = np.zeros(self.block, np.float32), np.zeros(self.block, np.float32)
            naechster = time.monotonic()
            while self.laeuft:
                self._lauf(self.block, None, None, a, b, [])
                naechster += self.block / self.rate
                jetzt = time.monotonic()
                if jetzt - naechster > 0.1:                     # der Rechner stockte: die Zeit ist verloren, wie bei einer echten Soundkarte –
                    naechster = jetzt                           # nie im Zeitraffer aufholen (dann liefen in den Tests ganze Takte in einem
                time.sleep(max(0.0, naechster - jetzt))         # Augenblick durch, und Lied-Kette und Übergänge kamen nicht hinterher)
        threading.Thread(target=lauf, daemon=True).start()

    # ---- Geräte ----
    def geraete(self):
        if self.din_leser is not None:
            self._din_leser_stand()
        ein = sorted({a for _, a in self.midi_ports.values()})
        aus = sorted(set(self.midi_aus_ziele.values()))
        if self.din_fd is not None:
            ein.append("MIDI-Buchse")
            aus.append("MIDI-Buchse")
        tl = self.thru_letzt
        return {"ein": ein, "aus": aus, "ein_aus": sorted(self.ein_aus), "aus_aus": sorted(self.aus_aus), "din": self.din_status, "din_baud": self.din_baud, "din_fehler": self.din_fehler,
                "din_geschrieben": self.din_geschrieben, "din_bytes": self.din_bytes,
                "usbmikro": self.usb.zustand() if self.usb is not None else [],
                "thru": self.thru, "thru_letzt": [nachricht_text(tl[0]), tl[1], thru_kanal_text(tl[2], tl[0][0] & 0x0F)] if tl else None,
                "thru_rein": self.thru_rein, "thru_raus": self.thru_raus,
                "spieler": sorted(self.spieler)}

    def _geraete_schreiben(self, stand):
        try:
            with open(GERAETE_DATEI + ".neu", "w", encoding="utf-8") as f:
                json.dump(stand, f, ensure_ascii=False)
            os.replace(GERAETE_DATEI + ".neu", GERAETE_DATEI)
        except OSError:
            pass

    # ---- Samples ----
    def _lader(self):
        while True:
            slot, pfad, trig, pad = self.lade_q.get()
            self.sample_laden(slot, pfad, trig, pad)
            time.sleep(0.002)

    def sample_laden(self, slot, pfad, trig=None, pad=None):
        try:
            self.kern.sample_setzen(int(slot), klang.wav_lesen(pfad, self.rate, max_sek=61))
            if trig is not None:                                # gleich anspielen (Vorhören beim Durchstöbern)
                self.kern.befehl(self.kern.lib.tm_trigger, int(trig), 0, 110)
            if pad is not None:                                 # als Pad anspielen, sobald geladen (Vorhören im Schnitt)
                self.kern.befehl(self.kern.lib.tm_pad, int(slot), 1.0, float(pad), 0)
        except Exception as e:
            log("Sample:", pfad, e)
            self.melden(f"F Klang „{os.path.basename(pfad)}“ lässt sich nicht laden")

    def werk_laden(self):
        try:                                                # in einem eigenen Prozess – sonst stockt derweil der Ton
            p = subprocess.Popen([sys.executable, os.path.join(HIER, "klang.py"), DATEN, str(self.rate)],
                                 stdout=subprocess.PIPE, text=True)
            for zeile in p.stdout:
                self.melden(zeile.strip())
                try:
                    self.werk_stand = min(0.99, float(zeile.split()[1]))
                except (ValueError, IndexError):
                    pass
            p.wait()
        except OSError as e:
            log("Klänge bauen:", e)
            try:
                klang.werk_bauen(DATEN, self.rate)
            except Exception as e2:                             # Karte voll: mit den Klängen weiter, die schon da sind (statt ganz ohne)
                notiz(f"Klänge ließen sich nicht bauen: {e2}")
                self.melden("F Klänge ließen sich nicht bauen – " + ("die Karte ist voll" if getattr(e2, "errno", 0) == 28 else str(e2)[:60]))
        for i in range(len(klang.NAMEN)):
            self.sample_laden(i, klang.pfad(DATEN, i))
        self.werk_stand = 1.0
        self.melden("W 1 fertig")

    # ---- Mitschnitt ----
    def mitschnitt(self, an):
        if an and self.rec_q is None:
            ordner = os.path.join(DATEN, "aufnahmen")
            os.makedirs(ordner, exist_ok=True)
            self.rec_datei = os.path.join(ordner, time.strftime("Tekk %Y-%m-%d %H.%M.%S.wav"))
            q = queue.Queue(maxsize=4000)

            ende = threading.Event()

            def schreiben(q=q, pfad=self.rec_datei, ende=ende):
                try:
                    with wave.open(pfad, "wb") as w:
                        w.setnchannels(2)
                        w.setsampwidth(2)
                        w.setframerate(self.rate)
                        while True:
                            try:
                                b = q.get(timeout=0.5)
                            except queue.Empty:
                                if ende.is_set():           # (die Ende-Marke passte nicht mehr in die volle Schlange)
                                    break
                                continue
                            if b is None:
                                break
                            w.writeframes((np.clip(b, -1, 1) * 32767).astype("<i2").tobytes())
                except Exception as e:                      # Karte voll, Karte weg, Datei über 4 GB: aufhören und es sagen –
                    if self.rec_q is q:                     # bis 1.30 starb hier nur der Faden, die Anzeige „Mitschnitt läuft“ blieb,
                        self.rec_q = None                   # und das Beenden hielt später die ganze Befehls-Schleife an
                    notiz(f"Mitschnitt abgebrochen: {e}")
                    voll = isinstance(e, OSError) and e.errno == 28
                    self.melde_q.append("F Mitschnitt abgebrochen – " + ("die Karte ist voll" if voll else f"Schreibfehler ({e})")[:120])
                    return
                self.melden("A " + pfad)
            threading.Thread(target=schreiben, daemon=True).start()
            self.rec_ende = ende
            self.rec_q = q
        elif not an and self.rec_q is not None:
            q, self.rec_q = self.rec_q, None
            try:
                q.put_nowait(None)                          # nie warten: ist die Schlange voll (Karte steht), hinge sonst die Befehls-Schleife
            except queue.Full:
                pass
            if getattr(self, "rec_ende", None) is not None:
                self.rec_ende.set()

    # ---- Mikro-Aufnahme für die Pads (höchstens 60 s; fertig = Meldung „M <pfad>“, die Oberfläche zerteilt sie) ----
    mik_q = None
    mik_quelle = "mikro"

    def mikro(self, an, quelle="mikro"):
        if an and self.mik_q is None:
            self.mik_quelle = "ausgang" if quelle == "ausgang" else "mikro"
            ordner = os.path.join(DATEN, "samples", "mikro", "roh")
            os.makedirs(ordner, exist_ok=True)
            pfad = os.path.join(ordner, time.strftime("%Y-%m-%d %H.%M.%S.wav"))
            q = queue.Queue(maxsize=8000)
            rate, grenze = self.rate, int(self.rate * 60)

            def sammeln(q=q, pfad=pfad):
                teile, n = [], 0
                while True:
                    b = q.get()
                    if b is None:
                        break
                    if n < grenze:
                        teile.append(np.array(b, dtype=np.float32))
                        n += len(b)
                        if n >= grenze and self.mik_q is q:        # 60 s voll: von selbst fertig
                            self.mik_q = None
                            break
                try:
                    x = np.concatenate(teile) if teile else np.zeros(1, np.float32)
                    spitze = float(np.abs(x).max()) or 1.0
                    with wave.open(pfad, "wb") as w:
                        w.setnchannels(1)
                        w.setsampwidth(2)
                        w.setframerate(rate)
                        w.writeframes((np.clip(x / spitze * 0.89, -1, 1) * 32767).astype("<i2").tobytes())
                except Exception as e:                      # Karte voll: sagen, statt dass die Aufnahme spurlos verschwindet
                    notiz(f"Mikro-Aufnahme ließ sich nicht speichern: {e}")
                    self.melde_q.append("F Aufnahme nicht gespeichert – " + ("die Karte ist voll" if isinstance(e, OSError) and e.errno == 28 else f"Schreibfehler ({e})")[:120])
                    return
                self.melden("M " + pfad)
            threading.Thread(target=sammeln, daemon=True).start()
            self.mik_q = q
        elif not an and self.mik_q is not None:
            q, self.mik_q = self.mik_q, None
            try:
                q.put_nowait(None)                          # nie warten (siehe Mitschnitt)
            except queue.Full:
                pass

    # ---- Befehle der Oberfläche ----
    def befehl(self, b):
        c, k = b.get("c"), self.kern
        L = k.lib
        if c == "g":
            k.befehl(self._basis, ("g", GI[b["k"]] if isinstance(b["k"], str) else int(b["k"])), float(b["v"]))
        elif c == "p":
            k.befehl(self._basis, ("p", int(b["t"]), int(b["k"])), float(b["v"]))
        elif c == "auto":
            d = b.get("d")
            k.befehl(self._auto_setzen, int(b["m"]), tuple(int(x) if i else str(x) for i, x in enumerate(b["z"])),
                     None if d is None else [None if (x is None or x != x or abs(x) > 1e6) else float(x) for x in d][:NSTEP])
        elif c == "auto_leer":
            k.befehl(self._auto_setzen, int(b["m"]), None, None)
        elif c == "schritte":
            d = bytes.fromhex(b["d"])
            if len(d) == 7 * NSTEP:
                k.befehl(L.tm_set_steps, int(b["m"]), int(b["t"]), d)
        elif c == "len":
            k.befehl(L.tm_set_len, int(b["m"]), int(b["v"]))
        elif c == "lang":                                       # Bogen (st 0) oder zweite Stimme (st 1) eines Musters; n = 0: keine
            d, n = bytes.fromhex(b.get("d") or ""), int(b.get("n", 0))
            if 0 <= n <= LANG_N and len(d) == 7 * n:
                k.befehl(L.tm_set_lang, int(b["m"]), int(b["st"]), n, d if n else None)
                if b.get("gleich"):                             # mit den Schritten eines neuen Stands: sofort – sonst gilt es ab dem Phrasenende
                    k.befehl(L.tm_lang_gleich)
        elif c == "zweit":
            k.befehl(L.tm_zweit, int(b.get("an", 0)), int(b.get("quelle", 5)), float(b.get("gain", 0.5)), float(b.get("pan", 0.0)),
                     float(b.get("okt", 0)), float(b.get("cut", 0.0)), float(b.get("hall", 0.0)), float(b.get("echo", 0.0)),
                     int(b.get("frei", 0)), int(b.get("welle", -1)))
        elif c == "extra":                                      # Extra-Spur i folgt ihrer Leitspur (ab 1.101)
            k.befehl(L.tm_extra, int(b["i"]), int(b.get("leit", 5)))
        elif c == "extra_maske":                                # welche Extra-Spuren spielen – ab dem nächsten Taktanfang
            k.befehl(L.tm_extra_maske, int(b.get("maske", 0)) & 255, 1 if b.get("gleich") else 0)
        elif c == "fx":                                         # Effekt auf einer Spur-Gruppe ab dem nächsten Takt (effekte.py)
            k.befehl(L.tm_fx, int(b["maske"]) & 254, int(b["art"]), int(b.get("ab", 0)), int(b.get("dauer", 16)), max(0.0, min(1.0, float(b.get("st", 0.8)))),
                     int(b.get("rate", 1)))
        elif c == "fx_aus":
            k.befehl(L.tm_fx_aus)
        elif c == "folge_b":                                    # andere Akkordfolge ab dem nächsten Takt (komposition.py) – n = 0: die eigene
            f_ = ([int(x) for x in (b.get("f") or [])] + [0] * 4)[:4]
            k.befehl(L.tm_folge_b, int(b.get("n", 0)), int(b.get("st", 16)), *f_)
        elif c == "zweit_klang":                                # eigener Klang der zweiten Stimme (ab 1.54)
            def zahl(x, std=0.0):
                try:
                    x = float(x)
                    return x if x == x and abs(x) < 1e6 else std
                except (TypeError, ValueError):
                    return std
            s_ = [int(zahl(x, -1)) for x in (b.get("s") or [])][:8]
            k.befehl(k.zweit_klang_setzen, int(zahl(b.get("slot"), -1)), zahl(b.get("tune")), zahl(b.get("keyref")),
                     zahl(b.get("decay"), 0.6), zahl(b.get("rel"), 0.25), zahl(b.get("vol"), 0.5) or 0.5,
                     s_, [zahl(x) for x in (b.get("b") or [])][:8], [zahl(x, 1.0) for x in (b.get("g") or [1.0] * len(s_))][:8])
        elif c == "tlen":
            k.befehl(L.tm_set_tlen, int(b["m"]), int(b["t"]), int(b["v"]))
        elif c == "play":
            k.befehl(L.tm_play, int(b["an"]))
        elif c == "muster":
            if "art" in b:                                      # Wechsel von Hand: sofort · Schlag · Takt · Phrase (siehe tm_queue_art)
                k.befehl(L.tm_queue_art, int(b["m"]), int(b["art"]))
            else:
                k.befehl(L.tm_queue, int(b["m"]))
        elif c == "trig":
            k.befehl(L.tm_trigger, int(b["t"]), int(b.get("n", 0)), int(b.get("v", 110)))
        elif c == "los":
            k.befehl(L.tm_release, int(b["t"]))
        elif c == "pad":
            if "radio" in b:                                    # Radio-Ausgleich dieses Klangs (gilt nur für diesen Anschlag)
                k.befehl(L.tm_pad_radio, float(b["radio"]))
            k.befehl(L.tm_pad, int(b["slot"]), float(b.get("rate", 1.0)), float(b.get("gain", 0.8)), int(b.get("q", 1)))
        elif c == "pad_stop":
            k.befehl(L.tm_pad_stop)
        elif c == "pad_fx":
            k.befehl(L.tm_pad_fx, int(b.get("art", 0)), float(b.get("st", 0.5)))
        elif c == "pad_send":
            k.befehl(L.tm_pad_send, float(b.get("echo", 0.3)), float(b.get("hall", 0.25)))
        elif c == "master":                                     # Mastering: {"w": [[nummer, wert], …]} – siehe mastering.py
            for nr, v in (b.get("w") or [])[:32]:
                k.befehl(L.tm_master, int(nr), float(v))
        elif c == "zusatz":                                     # Regie: Fill als Zusatzmuster (Schritte aller 8 Spuren × 64, siehe regie.py)
            d = bytes.fromhex(b.get("d") or "")
            if len(d) == 7 * NSTEP * 8:
                k.befehl(L.tm_zusatz, int(b["maske"]) & 255, int(b.get("stumm", 0)) & 255, max(0, min(64, int(b.get("ab", 0)))),
                         max(1, min(64, int(b.get("len", 16)))), d)
        elif c == "zusatz_aus":
            k.befehl(L.tm_zusatz_aus)
        elif c == "regie_versatz":
            for t, art, v in (b.get("w") or [])[:80]:
                v = float(v)
                if v == v and abs(v) < 10:
                    k.befehl(L.tm_regie_versatz, int(t), int(art), v)
        elif c == "regie_klang":
            k.befehl(L.tm_regie_klang, int(b["art"]), max(0, min(256, int(b.get("ab", 0)))), max(1, min(512, int(b.get("dauer", 16)))),
                     max(0.0, min(1.5, float(b.get("st", 1.0)))))
        elif c == "regie_aus":
            k.befehl(L.tm_regie_aus)
        elif c == "textur":                                     # die Textur-Schicht (ab 1.67): siehe textur.befehl
            if hasattr(L, "tm_textur"):
                lg = list(b.get("lagen") or [0.3, 0.5, 0.7])[:3] + [0.5] * 3

                def _z(x, lo, hi, std):
                    try:
                        x = float(x)
                    except (TypeError, ValueError):
                        return std
                    return min(hi, max(lo, x)) if x == x else std
                k.befehl(L.tm_textur, 1 if b.get("an") else 0, _z(b.get("vol"), 0.0, 0.2, 0.0), _z(b.get("farbe"), 0.02, 0.98, 0.45),
                         _z(b.get("korn"), 0.0, 1.0, 0.3), _z(b.get("hall"), 0.0, 1.0, 0.5), _z(b.get("breite"), 0.0, 1.0, 0.6),
                         _z(lg[0], 0.02, 0.98, 0.3), _z(lg[1], 0.02, 0.98, 0.5), _z(lg[2], 0.02, 0.98, 0.7),
                         _z(b.get("tief"), 40.0, 600.0, 220.0))
        elif c == "textur_aus":
            if hasattr(L, "tm_textur_aus"):
                k.befehl(L.tm_textur_aus)
        elif c == "sample":
            self.lade_q.put((b["slot"], b["pfad"], b.get("trig"), b.get("pad")))
        elif c == "lagen":
            def zahl(x, std=0.0):
                try:
                    x = float(x)
                    return x if x == x and abs(x) < 1e6 else std
                except (TypeError, ValueError):
                    return std
            s_ = [int(zahl(x, -1)) for x in (b.get("s") or [])][:8]
            k.befehl(k.lagen_setzen, int(b["t"]), s_, [zahl(x) for x in (b.get("b") or [])][:8], [zahl(x, 1.0) for x in (b.get("g") or [1.0] * len(s_))][:8])
        elif c == "szene":
            k.befehl(L.tm_szene, int(b["v"]) & 255)
        elif c == "mitschnitt":
            self.mitschnitt(bool(b["an"]))
        elif c == "mikro":
            self.mikro(bool(b["an"]), b.get("quelle", "mikro"))
        elif c == "usbmikro":
            if self.usb is None:
                self.usb_wunsch = b                             # die Wache startet gleich – dann gilt das
            else:
                self.usb_einstellen(b)
        elif c == "midi":
            self.ein_aus = set(b.get("ein_aus", []))
            self.aus_aus = set(b.get("aus_aus", []))
            if "thru" in b:
                self.thru = bool(b["thru"])
            for schl in ("thru_rein", "thru_raus"):             # 0 = alle / wie gekommen, 1–16 = Kanal
                if schl in b:
                    try:
                        v = int(b[schl])
                    except (TypeError, ValueError):
                        continue
                    setattr(self, schl, v if 0 <= v <= 16 else 0)
            if self.din_leser is not None:                      # Thru der Buchse: sofort die neuen Werte (Note aus folgt Note an bleibt)
                self.din_leser.thru_fest = self._din_thru_werte()
        elif c == "testton":
            db = max(-40.0, min(-6.0, float(b.get("db", -20.0))))
            n = int(self.rate * max(0.2, min(2.0, float(b.get("dauer", 1.0)))))
            self.testton = {"n": n, "pos": 0, "amp": 10 ** (db / 20.0), "w": 2 * np.pi * 440.0 / self.rate,
                            "rampe": max(1.0, self.rate * 0.01), "spitze": 0.0}
        elif c == "din_roh":                                    # Bühnen-Check: Testnote an den DIN-Ausgang (nur, wenn die Buchse offen ist)
            d = bytes(int(x) & 255 for x in (b.get("d") or [])[:64])
            if d and self.din_fd is not None and "MIDI-Buchse" not in self.aus_aus:
                self.din_senden(d)
        elif c == "ende":
            self.laeuft = False

    def lauf(self):
        try:
            os.remove(STEUER)
        except OSError:
            pass
        s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        s.bind(STEUER)
        try:
            with open(os.environ.get("TM_TON_PID", "/tmp/tekk-ton.pid"), "w") as f:
                f.write(str(os.getpid()))
        except OSError:
            pass
        s.settimeout(0.02)
        try:
            self.jack_starten()
        except Exception as e:
            notiz(f"JACK geht nicht: {e}")
            self.melden("F Kein Ton: der Ton-Server (JACK) antwortet nicht – wird alle paar Sekunden neu versucht")
            try:
                self.stumm_starten()
            except Exception as e2:
                log("Kern geht nicht:", e2)
                self.melden(f"F {e2}")
                time.sleep(1.0)
                return 1
        try:                                                    # hängt die Ton-Maschine, schickt die Oberfläche SIGUSR1: dann steht hier,
            import faulthandler                                 # wo jeder Faden gerade steckt – das kommt in den Fehlerbericht
            import signal
            self._hf = open(os.path.join(DATEN, "ton-haenger.log"), "a")
            self._hf.write(f"\n===== Ton-Maschine gestartet {time.strftime('%Y-%m-%d %H:%M:%S')} · PID {os.getpid()} =====\n")
            self._hf.flush()
            faulthandler.enable(self._hf)
            faulthandler.register(signal.SIGUSR1, file=self._hf, all_threads=True)
        except Exception:
            pass
        gc.disable()
        sys.setswitchinterval(0.0005)        # der Ton-Faden bekommt Python binnen einer halben Millisekunde, auch wenn hier gerade Befehle gelesen werden
        probe = lage = wache = time.monotonic()
        if self.backend == 1:
            notiz(f"läuft über JACK ({self.rate} Hz, Block {self.block})")
        threading.Thread(target=self.werk_laden, daemon=True).start()
        threading.Thread(target=self._lader, daemon=True).start()
        if zg.da:
            threading.Thread(target=self._lampen, daemon=True, name="midiweg-lampen").start()
            self.probe_st = mitschrift.ton_anbinden(self)       # „Probe mitschreiben“: eigener Faden der Bibliothek, schreibt nur während einer Probe
        if self.backend != 1:
            self._geraete_schreiben(self.geraete())
        while self.laeuft:
            try:
                d = s.recv(8192)
            except socket.timeout:
                d = None
            except OSError:
                break
            if os.getppid() != self.eltern:                     # Oberfläche abgestürzt: nicht allein weiterspielen
                break
            if self.backend == 2 and time.monotonic() - probe > 3.0 and not os.environ.get("TM_KEIN_JACK_SUCHEN"):
                probe = time.monotonic()                        # stumm, weil JACK fehlte: ist er wieder da, enden – dann geht es mit Ton weiter
                try:
                    import jack
                    jack.Client("tekk-suche", no_start_server=True).close()
                    notiz("JACK ist wieder da – Ton-Maschine startet neu")
                    break
                except Exception:
                    pass
            while self.melde_q:
                self.melden(self.melde_q.popleft())
            while self.kern.muell:                              # ersetzte Klänge hier freigeben, nicht im Ton-Rückruf
                try:
                    self.kern.muell.popleft()
                except IndexError:
                    break
            if time.monotonic() - wache > 0.5:
                wache = time.monotonic()
                self.ton_wache()
            if time.monotonic() - lage > 5.0:
                lage = time.monotonic()
                self.lage_pruefen()
            if not d:
                continue
            try:
                self.befehl(json.loads(d.decode("utf-8")))
            except Exception as e:
                log("Befehl:", e)
        self.mitschnitt(False)
        self.mikro(False)
        try:
            if self.backend == 1:
                self.kern.befehl(self.kern.lib.tm_play, 0)
                time.sleep(0.1)
                self.c.deactivate()
                self.c.close()
        except Exception:
            pass
        for _ in range(30):                                    # letzte Protokoll-Zeilen noch auf die Karte lassen (höchstens 1,5 s)
            if not _notizen and not _notiz_da.is_set():
                break
            time.sleep(0.05)
        return 0


if __name__ == "__main__":
    if "--bauen" in sys.argv:                              # nur den Kern übersetzen (bei der Installation)
        try:
            print("Kern gebaut:", bauen(True))
            sys.exit(0)
        except RuntimeError as e:
            print(e)
            sys.exit(1)
    sys.exit(Maschine().lauf())
