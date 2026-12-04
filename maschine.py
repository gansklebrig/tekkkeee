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
from modell import GI, NSTEP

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
    cmd = [os.environ.get("CC", "gcc"), "-O2", "-fPIC", "-shared", "-o", ziel + ".neu", quelle, "-lm"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    except FileNotFoundError:
        raise RuntimeError("Der Übersetzer gcc fehlt – einmal mit Internet „tekk-maschine installieren“ ausführen")
    if r.returncode != 0:
        raise RuntimeError("Der Klang-Kern ließ sich nicht bauen: " + r.stderr.strip()[-300:])
    os.replace(ziel + ".neu", ziel)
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
        L.tm_process.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                 ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
        L.tm_state.argtypes = [ctypes.c_void_p]
        self.rate = int(rate)
        if not L.tm_init(float(rate)):
            raise RuntimeError("Kern: zu wenig Speicher")
        self.q = collections.deque()
        self.samples = {}
        self.mi = (MEv * 256)()
        self.mo = (MEv * 256)()
        self.nmo = ctypes.c_int(0)
        self.zu = np.zeros(64, np.float32)
        self._stumm = np.zeros(8192, np.float32)

    je_block = 1 << 30                      # mit JACK: 48 (siehe jack_starten)

    def befehl(self, f, *a):
        self.q.append((f, a))

    def lagen_setzen(self, t, slots, basis, gain):
        n = min(8, len(slots), len(basis), len(gain))
        s, b, g = (ctypes.c_int * 8)(*slots[:n]), (ctypes.c_float * 8)(*basis[:n]), (ctypes.c_float * 8)(*gain[:n])
        self.lib.tm_set_lagen(int(t), n, ctypes.addressof(s), ctypes.addressof(b), ctypes.addressof(g))

    def sample_setzen(self, slot, daten):
        h1, h2 = klang.oktaven(daten[:-1])                      # (hier, nicht in der Ton-Schleife: das Filtern dauert)

        def tun():
            self.lib.tm_set_sample(slot, daten.ctypes.data, len(daten) - 1)
            for stufe, h in enumerate((h1, h2)):
                if h is not None:
                    self.lib.tm_set_mip(slot, stufe, h.ctypes.data, len(h) - 4)
            self.samples[slot] = (daten, h1, h2)                # festhalten: die Ton-Maschine liest direkt aus diesem Speicher
        self.q.append((tun, ()))

    def block(self, n, ein_l, ein_r, aus_l, aus_r, midi_ein):
        """midi_ein: [(versatz, bytes)] → Liste [(versatz, bytes)] für MIDI raus"""
        q = self.q
        for _ in range(self.je_block):      # ein Würfelwurf schickt hunderte Befehle: über mehrere Blöcke verteilen, keiner darf zu lang werden
            if not q:
                break
            f, a = q.popleft()
            f(*a)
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
    """Rohe MIDI-Bytes → Nachrichten; Echtzeit-Bytes (Clock, Start, Stop) kommen sofort durch."""

    def __init__(self):
        self.status = 0
        self.daten = []
        self.sysex = False

    def futter(self, bytes_):
        raus = []
        for b in bytes_:
            if b >= 0xF8:
                raus.append(bytes([b]))
            elif b == 0xF0:
                self.sysex = True
            elif b == 0xF7:
                self.sysex = False
            elif self.sysex:
                continue
            elif b & 0x80:
                self.status, self.daten = b, []
            elif self.status:
                self.daten.append(b)
                if len(self.daten) == (1 if self.status & 0xF0 in (0xC0, 0xD0) else 2):
                    raus.append(bytes([self.status] + self.daten))
                    self.daten = []
        return raus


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
        if self.auto or self.auto_soll:
            self._auto(z)
        if z[19] > 0:                                           # live eingespielte Noten → Oberfläche trägt sie ein
            for i in range(int(z[19])):
                self.melde_q.append("R %d %d %d %d" % tuple(int(x) for x in z[20 + 4 * i:24 + 4 * i]))
        z[63] = self.werk_stand                                  # Fortschritt beim Klänge-Bauen (1 = fertig)
        ZUSTAND.pack_into(self.zm, 0, *z.tolist(), self.zaehler, self.rate, self.aussetzer, self.last, self.backend,
                          1 if self.rec_q is not None else 0, self.block)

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

    # ---- ein Block Ton ----
    def _lauf(self, n, ein_l, ein_r, aus_l, aus_r, midi):
        t0 = time.perf_counter()
        while self.roh_ein:
            midi.append((0, self.roh_ein.popleft()))
        for _, d_ in midi:
            if len(d_) == 3 and d_[0] & 0xF0 == 0x90 and d_[2] > 0 and len(self.melde_q) < 64:
                self.melde_q.append("N %d %d %d" % (d_[1], d_[2], (d_[0] & 15) + 1))
        raus = self.kern.block(n, ein_l, ein_r, aus_l, aus_r, midi)
        if self.rec_q is not None:
            try:
                self.rec_q.put_nowait(np.stack([aus_l, aus_r], axis=1))
            except queue.Full:
                pass
        if self.mik_q is not None and ein_l is not None:      # Mikro-Aufnahme für die Pads: der rohe Eingang, mono
            try:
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

    # ---- JACK ----
    def jack_starten(self):
        import jack
        c = jack.Client("tekk", no_start_server=True)
        self.c = c
        self.rate, self.block = c.samplerate, c.blocksize
        self.kern = Kern(self.rate)
        self.kern.je_block = 48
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
                lauf(frames)
            except Exception as e:                         # nie den Ton-Faden sterben lassen
                self.rueckruf_fehler += 1
                if self.rueckruf_fehler < 5:
                    import traceback
                    notiz("Fehler im Ton-Rückruf: " + traceback.format_exc()[-600:].replace("\n", " | "))
                    log("Rückruf:", repr(e))
                for p in self.aus:
                    p.get_array().fill(0)

        def lauf(frames):
            midi = []
            for name, (port, anzeige) in list(self.midi_ports.items()):
                if anzeige in self.ein_aus:
                    continue
                for off, daten in port.incoming_midi_events():
                    midi.append((off, bytes(daten)))
            if len(midi) > 1:
                midi.sort(key=lambda e: e[0])
            raus = self._lauf(frames, self.ein[0].get_array(), self.ein[1].get_array(),
                              self.aus[0].get_array(), self.aus[1].get_array(), midi)
            self.midi_aus.clear_buffer()
            for off, d in raus:
                try:
                    self.midi_aus.write_midi_event(off, d)
                except Exception:
                    pass
                if self.din_fd is not None:
                    try:
                        self.roh_aus.put_nowait(d)
                    except queue.Full:
                        pass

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

    def _midi_suchen(self):
        """Neue MIDI-Geräte finden (auch frisch eingesteckte): Eingänge einzeln, Ausgänge an unseren MIDI-Ausgang."""
        n = 0
        alt = None
        while self.laeuft:
            try:
                for q in self.c.get_ports(is_midi=True, is_output=True):
                    if q.name in self.midi_ports or q.name.startswith("tekk:") or "through" in q.name.lower() or self._sackgasse(q):
                        continue
                    n += 1
                    port = self.c.midi_inports.register(f"midi_{n}")
                    self.midi_ports[q.name] = (port, self._anzeige(q))
                    try:
                        self.c.connect(q, port)
                    except Exception as e:
                        log("MIDI verbinden:", e)
                for z in self.c.get_ports(is_midi=True, is_input=True, is_physical=True):
                    if z.name.startswith("tekk:") or "through" in z.name.lower():
                        continue
                    if self._sackgasse(z):                      # nie dorthin senden (siehe oben) – und lösen, falls doch verbunden
                        try:
                            if any(p.name == z.name for p in self.c.get_all_connections(self.midi_aus)):
                                self.c.disconnect(self.midi_aus, z)
                        except Exception:
                            pass
                        continue
                    anz = self._anzeige(z)
                    self.midi_aus_ziele[z.name] = anz
                    verbunden = any(p.name == z.name for p in self.c.get_all_connections(self.midi_aus))
                    try:
                        if anz in self.aus_aus and verbunden:
                            self.c.disconnect(self.midi_aus, z)
                        elif anz not in self.aus_aus and not verbunden:
                            self.c.connect(self.midi_aus, z)
                    except Exception:
                        pass
                da = {z.name for z in self.c.get_ports(is_midi=True, is_input=True, is_physical=True)}
                for k in [k for k in self.midi_aus_ziele if k not in da]:
                    self.midi_aus_ziele.pop(k, None)
            except Exception as e:
                log("MIDI suchen:", e)
            self._din_pruefen()
            stand = self.geraete()
            if stand != alt:
                alt = stand
                self._geraete_schreiben(stand)
            time.sleep(2.0)

    # ---- DIN-Buchse direkt (wenn JACK sie nicht hat) ----
    def _din_in_jack(self):
        namen = [a for _, a in self.midi_ports.values()] + list(self.midi_aus_ziele.values())
        return any(any(w in a.lower() for w in ("ttymidi", "serial", "uart", "din")) for a in namen)

    def _din_pruefen(self):
        if self.din_fd is not None or not os.path.exists(DIN) or self._din_in_jack():
            if self._din_in_jack():
                self.din_status = "über JACK"
            return
        baud = os.environ.get("TM_DIN_BAUD") or "38400"
        try:
            with open("/boot/firmware/config.txt", encoding="utf-8", errors="replace") as f:
                if "midi-uart" not in f.read():
                    baud = os.environ.get("TM_DIN_BAUD") or "31250"
        except OSError:
            pass
        try:
            if subprocess.call(["stty", "-F", DIN, baud, "raw", "-echo"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) != 0:
                subprocess.call(["stty", "-F", DIN, "38400", "raw", "-echo"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.din_fd = os.open(DIN, os.O_RDWR | os.O_NOCTTY)
            self.din_status = "direkt"
            threading.Thread(target=self._din_lesen, daemon=True).start()
            threading.Thread(target=self._din_schreiben, daemon=True).start()
            log("DIN-Buchse direkt geöffnet")
        except OSError as e:
            self.din_status = "belegt" if e.errno == 16 else "geht nicht"

    def _din_lesen(self):
        leser = MidiLeser()
        while self.laeuft and self.din_fd is not None:
            try:
                d = os.read(self.din_fd, 64)
            except OSError:
                break
            if "MIDI-Buchse" in self.ein_aus:
                continue
            for m in leser.futter(d):
                self.roh_ein.append(m)

    def _din_schreiben(self):
        while self.laeuft and self.din_fd is not None:
            d = self.roh_aus.get()
            if "MIDI-Buchse" in self.aus_aus:
                continue
            try:
                os.write(self.din_fd, d)
            except OSError:
                break

    # ---- ohne JACK: stumm weiterlaufen (PC, Tests) ----
    def stumm_starten(self):
        self.kern = Kern(self.rate)
        self.zustand_jeder = max(1, int(self.rate / self.block / 45))
        self.backend = 2
        log("Kein JACK – die Maschine läuft stumm (Takt und Anzeige gehen)")

        def lauf():
            a, b = np.zeros(self.block, np.float32), np.zeros(self.block, np.float32)
            naechster = time.monotonic()
            while self.laeuft:
                self._lauf(self.block, None, None, a, b, [])
                naechster += self.block / self.rate
                time.sleep(max(0.0, naechster - time.monotonic()))
        threading.Thread(target=lauf, daemon=True).start()

    # ---- Geräte ----
    def geraete(self):
        ein = sorted({a for _, a in self.midi_ports.values()})
        aus = sorted(set(self.midi_aus_ziele.values()))
        if self.din_fd is not None:
            ein.append("MIDI-Buchse")
            aus.append("MIDI-Buchse")
        return {"ein": ein, "aus": aus, "ein_aus": sorted(self.ein_aus), "aus_aus": sorted(self.aus_aus), "din": self.din_status,
                "usbmikro": self.usb.zustand() if self.usb is not None else []}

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
            slot, pfad, trig = self.lade_q.get()
            self.sample_laden(slot, pfad, trig)
            time.sleep(0.002)

    def sample_laden(self, slot, pfad, trig=None):
        try:
            self.kern.sample_setzen(int(slot), klang.wav_lesen(pfad, self.rate, max_sek=61))
            if trig is not None:                                # gleich anspielen (Vorhören beim Durchstöbern)
                self.kern.befehl(self.kern.lib.tm_trigger, int(trig), 0, 110)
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
            klang.werk_bauen(DATEN, self.rate)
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

            def schreiben(q=q, pfad=self.rec_datei):
                with wave.open(pfad, "wb") as w:
                    w.setnchannels(2)
                    w.setsampwidth(2)
                    w.setframerate(self.rate)
                    while True:
                        b = q.get()
                        if b is None:
                            break
                        w.writeframes((np.clip(b, -1, 1) * 32767).astype("<i2").tobytes())
                self.melden("A " + pfad)
            threading.Thread(target=schreiben, daemon=True).start()
            self.rec_q = q
        elif not an and self.rec_q is not None:
            q, self.rec_q = self.rec_q, None
            q.put(None)

    # ---- Mikro-Aufnahme für die Pads (höchstens 60 s; fertig = Meldung „M <pfad>“, die Oberfläche zerteilt sie) ----
    mik_q = None

    def mikro(self, an):
        if an and self.mik_q is None:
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
                x = np.concatenate(teile) if teile else np.zeros(1, np.float32)
                spitze = float(np.abs(x).max()) or 1.0
                with wave.open(pfad, "wb") as w:
                    w.setnchannels(1)
                    w.setsampwidth(2)
                    w.setframerate(rate)
                    w.writeframes((np.clip(x / spitze * 0.89, -1, 1) * 32767).astype("<i2").tobytes())
                self.melden("M " + pfad)
            threading.Thread(target=sammeln, daemon=True).start()
            self.mik_q = q
        elif not an and self.mik_q is not None:
            q, self.mik_q = self.mik_q, None
            q.put(None)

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
        elif c == "tlen":
            k.befehl(L.tm_set_tlen, int(b["m"]), int(b["t"]), int(b["v"]))
        elif c == "play":
            k.befehl(L.tm_play, int(b["an"]))
        elif c == "muster":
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
        elif c == "sample":
            self.lade_q.put((b["slot"], b["pfad"], b.get("trig")))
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
            self.mikro(bool(b["an"]))
        elif c == "usbmikro":
            if self.usb is None:
                self.usb_wunsch = b                             # die Wache startet gleich – dann gilt das
            else:
                self.usb_einstellen(b)
        elif c == "midi":
            self.ein_aus = set(b.get("ein_aus", []))
            self.aus_aus = set(b.get("aus_aus", []))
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
        probe = lage = time.monotonic()
        if self.backend == 1:
            notiz(f"läuft über JACK ({self.rate} Hz, Block {self.block})")
        threading.Thread(target=self.werk_laden, daemon=True).start()
        threading.Thread(target=self._lader, daemon=True).start()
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
