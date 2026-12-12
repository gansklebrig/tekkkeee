# -*- coding: utf-8 -*-
"""
Tekk-Maschine – Anbindung an die gemeinsame Bibliothek zyngemeinsam (ab 1.17).

Was hier passiert (die Oberfläche wartet dabei nie):
  • MIDI-Weg: EINE Einstellung für alle Programme (/zynthian/zynthian-my-data/midi-weg.json). Thru (Handpan → Streichfett,
    Kanal rein/raus) und die Takt-Quelle kommen von dort und gehen wie bisher als Befehl an die Ton-Maschine. Umgestellt
    wird nur im Menü („Takt und MIDI“), auf der Seite „MIDI-Weg“ und im Bühnen-Check – nie mit einer Taste.
  • „Was spielt gerade“-Leiste: zustand.zustand() liefert die Felder (Takt-Quelle, MIDI-Lämpchen, Last, Schloss …); die
    Tekk-Maschine meldet, was nur sie weiß (spielt, Tempo, Tonart, Pegel, Ton weg, Clock).
  • Bühnen-Check: buehne.BuehnenCheck mit Testnote an den DIN-Ausgang, Testton der Ton-Maschine, Pegel von Summe und Eingang.
  • Auftritts-Modus und Dauertest: zyngemeinsam.auftritt (ein Begriff für alle Programme).

Alles, was Dateien liest oder schreibt (MIDI-Weg, Lämpchen, Last), läuft in EINEM Hintergrund-Faden (2× je Sekunde, schneller,
solange die MIDI-Weg-Seite oder der Bühnen-Check offen ist). Die Oberfläche liest nur, was er fertig hingelegt hat.
Ohne Bibliothek (zg.da False) tut diese Klasse nichts – dann gilt der eigene Weg der Tekk-Maschine wie in 1.16.
"""
import collections
import math
import threading
import time

import zg

NAME = "Tekk-Maschine"


def db_aus(linear):
    try:
        return 20.0 * math.log10(max(float(linear), 1e-6))
    except (TypeError, ValueError):
        return None


class Gemeinsam:
    def __init__(self, app, protokoll=None):
        self.app = app
        self.protokoll_fn = protokoll or (lambda t: None)
        self.da = zg.da
        self.felder = None                 # Leiste: Felder aus zustand.zustand() (vom Faden)
        self.bild = None                   # MIDI-Weg-Seite: midiweg.bild_daten() (vom Faden, nur wenn die Seite offen ist)
        self.zeilen = []                   # Menü: midiweg.zeilen()
        self.weg = None                    # {"thru": (an, rein, raus), "takt": modus, "takt_name"}
        self.weg_nr = None
        self.neu = False                   # MIDI-Weg hat sich geändert → im Bildtakt an die Ton-Maschine
        self.auftraege = collections.deque(maxlen=64)
        self.befehle = collections.deque(maxlen=64)      # Befehle aus Fäden an die Ton-Maschine (gehen im Bildtakt raus)
        self.meldungen = collections.deque(maxlen=8)
        self.wecken = threading.Event()
        self.tt_db, self.tt_fertig = None, threading.Event()
        self.laeuft_seit = time.monotonic()
        self.check = None
        self.fehler = ""
        if not self.da:
            return
        try:
            self.check = zg.buehne.BuehnenCheck(NAME, senden=self._senden, testton=self._testton, ton_pegel=self._ton_db,
                                                eingang_pegel=self._eingang_db, protokoll=self._protokoll)
        except Exception as e:
            self.check, self.fehler = None, repr(e)
        threading.Thread(target=self._lauf, daemon=True, name="tm-gemeinsam").start()

    # ------------------------------------------------------------------ Hintergrund-Faden
    def _lauf(self):
        app = self.app
        while getattr(app, "laeuft", True):
            schnell = app.seite_midiweg() or app.seite_check() if hasattr(app, "seite_midiweg") else False
            self.wecken.wait(0.25 if schnell else 0.5)
            self.wecken.clear()
            try:
                self._schritt(schnell)
            except Exception as e:                                # nie die Oberfläche mitreißen – beim nächsten Mal wieder
                self.fehler = repr(e)[:200]
                time.sleep(1.0)

    def _schritt(self, schnell=False):
        mw = zg.midiweg
        while self.auftraege:
            schluessel, richtung, text = self.auftraege.popleft()
            try:
                wert = mw.weiter(schluessel, richtung)
                if text:
                    self.meldungen.append(f"{text}: {wert}")
            except Exception as e:
                self.meldungen.append(f"MIDI-Weg: {e!r}"[:80])
        d = mw.lesen()
        nr = mw.stand_nr()
        if nr != self.weg_nr:
            self.weg_nr = nr
            t, tk = mw.thru("din", "din", d), mw.takt(d)
            self.weg = {"thru": (bool(t["an"]), int(t["kanal_rein"]), int(t["kanal_raus"])), "takt": tk["modus"],
                        "takt_name": tk["name"]}
            self.neu = True
        self.zeilen = mw.zeilen(d=d)
        self.felder = zg.zustand.zustand(NAME, weg=d)
        if self.app.seite_midiweg():
            self.bild = mw.bild_daten(NAME, d)
        mw.aktivitaet_schreiben(NAME)

    def weiter(self, schluessel, richtung=1, text=""):
        """Eine Zeile des MIDI-Wegs umstellen – geschrieben wird im Faden, die Oberfläche wartet nicht."""
        if self.da:
            schritte = max(1, min(16, abs(int(richtung or 1))))      # ein Drehregler kann mehrere Rasten auf einmal melden
            for i in range(schritte):
                self.auftraege.append((schluessel, 1 if richtung >= 0 else -1, text if i == schritte - 1 else ""))
            self.wecken.set()

    # ------------------------------------------------------------------ im Bildtakt (Hauptfaden)
    def takt(self):
        if not self.da:
            return
        app = self.app
        while self.befehle:
            app.ton.cmd(**self.befehle.popleft())
        while self.meldungen:
            app.melde(self.meldungen.popleft(), 2.5)
        if self.neu and self.weg:
            self.neu = False
            self._anwenden(self.weg)
        z = app.z
        zu = zg.zustand
        spielt = app.spielt()
        zu.melden("spielt", spielt)
        p = app.projekt
        extern = app.e.get("clock") == "extern"
        zu.melden("tempo", float(z[4] if (z and extern and z[4] > 0) else p["g"]["bpm"]))
        try:
            import modell as M
            zu.melden("tonart", M.tonart_text(p))
        except Exception:
            pass
        if z:
            zu.melden("pegel", max(0.0, min(1.0, max(z[13], z[14]))))
            zu.melden("ton", z[68] != 2)
            if extern and z[17] > 0.5:
                zu.melden("clock", time.time())
        if spielt:
            zg.auftritt.spielt_melden()

    def _anwenden(self, w):
        """MIDI-Weg → Einstellungen der Tekk-Maschine (gespiegelt, damit der Rückfall ohne Bibliothek denselben Stand hat)
        → Ton-Maschine. extern = Slave (folgt der Clock), app = Master (schickt Clock, Start, Stop), aus = eigener Takt ohne Senden."""
        e = self.app.e
        an, rein, raus = w["thru"]
        soll = {"clock": "extern" if w["takt"] == "extern" else "intern", "clock_senden": w["takt"] == "app",
                "midi_thru": an, "thru_rein": rein, "thru_raus": raus}
        if any(e.get(k) != v for k, v in soll.items()):
            e.update(soll)
            self.app.einst_speichern()
            self.app.einst_senden()

    # ------------------------------------------------------------------ Bühnen-Check
    def _protokoll(self, text):
        try:
            self.protokoll_fn(text)
        except Exception:
            pass

    def _senden(self, ziel, b):
        """Testnote an den DIN-Ausgang – nur, wenn die Ton-Maschine die Buchse offen hat (sonst None: nie ins Leere)."""
        g = self.app.geraete or {}
        if ziel != "din" or g.get("din") != "direkt" or "MIDI-Buchse" in self.app.e.get("aus_aus", []):
            return None
        self.befehle.append({"c": "din_roh", "d": list(bytes(b))})
        try:
            zg.midiweg.gesendet("din", bytes(b))
        except Exception:
            pass
        return True

    def _testton(self, sek):
        """1 s leiser Testton der Ton-Maschine (440 Hz, −20 dBFS) → gemessene Spitze am Ausgang in dB (None = keine Antwort)."""
        if not self.app.ton.bereit:
            return None
        self.tt_db = None
        self.tt_fertig.clear()
        self.befehle.append({"c": "testton", "dauer": float(sek), "db": -20.0})
        self.tt_fertig.wait(float(sek) + 2.0)
        return self.tt_db

    def testton_fertig(self, db):
        self.tt_db = db
        self.tt_fertig.set()

    def _ton_db(self):
        z = self.app.z
        return db_aus(max(z[13], z[14])) if z else None

    def _eingang_db(self):
        z = self.app.z
        return db_aus(z[15]) if z else None

    def note_din(self, note, vel, kanal):
        """Eine Note kam an der DIN-Buchse an (Meldung „ND“ der Ton-Maschine) – für den Bühnen-Check und die Kanal-Erkennung."""
        if self.check is None or not self.check.laeuft:
            return
        m = bytes([0x90 | ((kanal - 1) & 15), note & 127, vel & 127])
        self.check.note_gesehen("din", m)
        try:
            zg.midiweg.aktivitaet("din", m)
        except Exception:
            pass

    def check_starten(self):
        if self.check is not None:
            return self.check.starten()
        return False

    def takt_app_fuehrt(self):
        """Nur aus dem Bühnen-Check (SEL, wenn der Takt fehlt): die Tekk-Maschine gibt den Takt – wie im MIDI-Weg."""
        if not self.da:
            return

        def lauf():
            try:
                zg.midiweg.takt_setzen("app")
                self.meldungen.append("Takt: die Tekk-Maschine führt (MIDI-Weg)")
            except Exception as e:
                self.meldungen.append(f"Takt umstellen ging nicht: {e!r}"[:80])
            self.wecken.set()
        threading.Thread(target=lauf, daemon=True).start()


class HalteTasteEigen:
    """Rückfall für zyngemeinsam.tasten.HalteTaste (gleicher Name, gleiche Bedeutung): eine Taste muss `sekunden` am Stück
    gehalten werden, dann ruft sie bei_fertig() – einmal. Loslassen oder eine andere Taste vorher bricht ab, ohne dass etwas
    passiert. fortschritt(jetzt) 0…1 für Bild und LED. Ohne eigenen Faden: pruefen(jetzt) im Bildtakt aufrufen."""

    def __init__(self, name, sekunden, bei_fertig):
        self.name, self.sekunden, self.bei_fertig = name, float(sekunden), bei_fertig
        self.seit = None
        self.fertig = False

    def druck(self, jetzt=None):
        self.seit = time.monotonic() if jetzt is None else jetzt
        self.fertig = False

    def los(self, jetzt=None):
        self.seit = None

    def abbrechen(self):
        self.seit = None

    def laeuft(self):
        return self.seit is not None and not self.fertig

    def fortschritt(self, jetzt=None):
        if self.seit is None:
            return 1.0 if self.fertig else 0.0
        jetzt = time.monotonic() if jetzt is None else jetzt
        return max(0.0, min(1.0, (jetzt - self.seit) / self.sekunden))

    def rest(self, jetzt=None):
        if self.seit is None:
            return 0.0
        jetzt = time.monotonic() if jetzt is None else jetzt
        return max(0.0, self.sekunden - (jetzt - self.seit))

    def pruefen(self, jetzt=None):
        """→ True, wenn die Zeit eben erreicht wurde (bei_fertig ist dann gelaufen)"""
        if self.seit is None or self.fertig:
            return False
        if self.fortschritt(jetzt) >= 1.0:
            self.fertig = True
            self.seit = None
            self.bei_fertig()
            return True
        return False

    tick = pruefen                         # gleiche Namen wie tasten.HalteTaste der Bibliothek
    andere_taste = abbrechen


REC_HALTEN_S = 5.0


def halte_klasse():
    """tasten.HalteTaste der Bibliothek (seit ZynSimple 10.92: druck/tick/los/andere_taste/fortschritt/text/led), wenn sie da
    ist – sonst der Rückfall oben. Bis 1.18 wurde hier noch „pruefen“ verlangt, das die Bibliothek nicht hat (sie heißt dort
    tick) – darum lief immer der Rückfall. Ausgelöst wird über ausloesen(), abgebrochen über abbrechen() (beide Namen)."""
    t = zg.tasten if zg.da else None
    k = getattr(t, "HalteTaste", None) if (t is not None and getattr(t, "HAT_HALTETASTE", False)) else None
    if k is not None and all(hasattr(k, a) for a in ("druck", "los", "fortschritt")) and \
            (hasattr(k, "tick") or hasattr(k, "pruefen")) and (hasattr(k, "andere_taste") or hasattr(k, "abbrechen")):
        return k
    return HalteTasteEigen


def ausloesen(k, jetzt=None):
    """Im Bildtakt: ist die Zeit um? → True genau einmal (bei_fertig ist dann gelaufen). Bibliothek: tick, Rückfall: pruefen."""
    f = getattr(k, "tick", None) or getattr(k, "pruefen")
    return bool(f(jetzt))


def abbrechen(k):
    f = getattr(k, "andere_taste", None) or getattr(k, "abbrechen", None)
    if f is not None:
        f()


def rec_halten_s():
    t = zg.tasten if zg.da else None
    try:
        return float(getattr(t, "REC_HALTEN_S", REC_HALTEN_S))
    except (TypeError, ValueError):
        return REC_HALTEN_S
