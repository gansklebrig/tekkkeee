# -*- coding: utf-8 -*-
"""
Tekk-Maschine – „Probe mitschreiben“ (zyngemeinsam.probe, ab 1.36).

Im Mischpult, im DJ-Pult und in der Zentrale gibt es den Schalter „Probe mitschreiben“: bei einer echten Probe schreibt das
Gerät mit, was gespielt und was weitergeleitet wird, und sagt danach am Gerät, wo die Kette hakt. Die Marke gilt fürs ganze
Gerät (übersteht Programmwechsel und Neustart, endet nach höchstens 2 Stunden). Seit 1.36 schreibt die Tekk-Maschine mit,
solange eine Probe läuft – in dieselbe Mitschrift, mit ihrem Namen vor jeder Zeile:

  Oberfläche („Tekk-Maschine“)      Fenster, spielt/steht, Stil, Tonart, Projekt, Takt-Quelle, Ton da/weg · Tempo, Pegel-Spitze
                                    der Summe, Last · Lücken (Aussetzer) · Bedienung (Tasten, Touch, Regler) als kurze Zeilen ·
                                    Würfe · jede Meldung im Bild · „Fehler abgefangen“
  Ton-Maschine („Tekk-Maschine/Ton“) MIDI-Eingang je Anschluss (Noten je Kanal, Clock) und was an DIN/USB hinausgeht – gezählt
                                    von der Bibliothek (midiweg.aktivitaet/gesendet, DinLeser), hier kommt nur das dazu, was an
                                    die JACK-Ausgänge der Geräte geht · DIN-Buchse, Thru, Geräteliste · das Ton-Protokoll
                                    („MIDI-Eingang wieder verbunden“, „JACK hat die Verbindung beendet“, „eng: …“)

Regeln (Auftritt): Kein Ton wird aufgenommen. Geschrieben wird NUR im Faden der Bibliothek (probe.Mitschreiber, ein kleiner
Schreibvorgang höchstens alle 2 s) – nie im Ton-Rückruf, nie im Oberflächen-Faden. Dort wird nur im Arbeitsspeicher gezählt
bzw. eine Zeile in eine Warteschlange gelegt. Ob eine Probe läuft, liest die Oberfläche aus dem Speicher der Bibliothek (der
Mitschreiber frischt ihn auf: ohne Probe ein Dateiblick alle 5 s in seinem Faden) – kein Dateizugriff im Bildtakt.
Ohne gemeinsame Bibliothek, mit einer Bibliothek vor API 2.12 oder ohne laufende Probe tut dieses Modul nichts.
"""
import threading
import time

import zg

NAME = "Tekk-Maschine"
NAME_TON = "Tekk-Maschine/Ton"
FENSTER = {0: "Mischer", 1: "Bühnen-Check", 2: "MIDI-Weg"}


def _db(linear):
    try:
        import math
        return round(20.0 * math.log10(max(float(linear), 1e-6)), 1)
    except (TypeError, ValueError):
        return None


def speicher():
    """Der Zustand der Bibliothek ({"an": …, "marke": …}) – oder None, wenn es „Probe mitschreiben“ hier nicht gibt.
    Ton-Rückruf und Bildtakt sehen nur in dieses Wörterbuch (kein Dateizugriff)."""
    pr = zg.probe
    try:
        return pr._st if pr is not None else None
    except AttributeError:
        return None


class Mitschrift:
    """Die Seite der Oberfläche. Alles hier kehrt sofort zurück; ohne Probe kostet jeder Aufruf einen Blick in den Speicher."""

    def __init__(self, app):
        self.app = app
        self.pr = zg.probe
        self.st = speicher()
        self.da = self.pr is not None and self.st is not None
        self.spitze = 0.0                  # höchster Pegel der Summe seit dem letzten Takt des Mitschreibers (0–1)
        self.spitze_ein = 0.0
        self._meldung = ("", 0.0)
        self._dreh = {}
        self._tipp = 0.0
        if self.da:
            try:
                self.pr.mitschreiber(NAME, zustand=self._zustand)
            except Exception:
                self.da = False

    def an(self):
        return self.da and bool(self.st["an"])

    # ------------------------------------------------------------------ Schalter im Menü
    def menue_text(self):
        """Wert der Menüzeile: „aus · antippen = …“ oder „läuft seit 19:02 (12:40) · noch höchstens 107 min · antippen = beenden“."""
        if not self.an():
            return "aus · antippen = mitschreiben (höchstens 2 Stunden, kein Ton wird aufgenommen)"
        try:
            m = self.st.get("marke") or {}
            jetzt = time.time()
            d = max(0, int(jetzt - float(m["start"])))
            rest = max(0, int(float(m["ende"]) - jetzt))
            return (f"läuft seit {time.strftime('%H:%M', time.localtime(float(m['start'])))} ({d // 60}:{d % 60:02d}) · "
                    f"noch höchstens {(rest + 59) // 60} min · antippen = beenden")
        except (KeyError, TypeError, ValueError):
            return "läuft · antippen = beenden"

    def umschalten(self, d=0):
        """Derselbe Schalter wie im Mischpult (eine Marke fürs ganze Gerät). Geschaltet wird in einem eigenen kurzen Faden –
        der Blick auf die Marke und das Schreiben gehören nicht in den Oberflächen-Faden."""
        if not self.da:
            return
        if self.app.dauertest_sperrt("Probe mitschreiben"):
            return
        war = self.an()
        self.app.melde("Probe beendet – der Bericht steht im Mischpult (PAD dreimal) und in der Zentrale" if war else
                       "Probe wird mitgeschrieben – höchstens 2 Stunden, kein Ton wird aufgenommen", 4)

        def lauf():
            try:
                (self.pr.beenden if war else self.pr.starten)(NAME)
            except Exception:
                pass
        threading.Thread(target=lauf, daemon=True, name="tm-probe-schalter").start()

    def menue_zeilen(self):
        if not self.da:
            return []
        return [{"text": "Probe mitschreiben (was gespielt und weitergeleitet wird – Bericht im Mischpult und in der Zentrale)",
                 "wert": self.menue_text, "ok": self.umschalten}]

    # ------------------------------------------------------------------ Bedienung (nur Speicher)
    def _ereignis(self, art, text):
        try:
            self.pr.ereignis(art, text)
        except Exception:
            pass

    def _wo(self):
        app = self.app
        if getattr(app, "liste", None) is not None:
            return "Menü"
        if getattr(app, "hilfe", False):
            return "Hilfe"
        a = str(getattr(app, "ansicht", "?"))
        return FENSTER.get(getattr(app, "mixseite", 0), a) if a == "mischer" else a

    def taste(self, name, was=""):
        """Eine Taste wurde gedrückt: „PLAY · Start (raster)“. Die Bibliothek drosselt (höchstens 40 je Minute, der Rest wird gezählt)."""
        if self.an():
            self._ereignis("taste", f"{name}{' · ' + was if was else ''} ({self._wo()})")

    def dreh(self, nr, d):
        """Ein Drehregler: höchstens eine Zeile je Regler und Sekunde (eine Drehung sind viele Rasten)."""
        if not self.an():
            return
        jetzt = time.monotonic()
        if jetzt - self._dreh.get(nr, 0.0) < 1.0:
            return
        self._dreh[nr] = jetzt
        self._ereignis("taste", f"Regler {nr + 1} gedreht {'+' if d > 0 else '−'} ({self._wo()})")

    def tipp(self, pos):
        """Ein Finger aufs Bild: höchstens zwei Zeilen je Sekunde."""
        if not self.an():
            return
        jetzt = time.monotonic()
        if jetzt - self._tipp < 0.5:
            return
        self._tipp = jetzt
        self._ereignis("taste", f"Tipp bei {int(pos[0])},{int(pos[1])} ({self._wo()})")

    def meldung(self, text):
        """Jede Meldung oben im Bild steht auch in der Mitschrift (dieselbe nicht öfter als alle 2 s). Meldungen über Fehler
        zählen als Fehler – die Zeile „Tekk: …“ im Probe-Bericht nennt sie."""
        if not self.an() or not text:
            return
        jetzt = time.monotonic()
        if text == self._meldung[0] and jetzt - self._meldung[1] < 2.0:
            return
        self._meldung = (text, jetzt)
        t = str(text)
        self._ereignis("fehler" if ("Fehler" in t or "abgefangen" in t or "Kein Ton" in t) else "meldung", t)

    def fehler(self, text):
        if self.an():
            self._ereignis("fehler", str(text))

    def mitspiel(self, text):
        """„Tekk hört zu“ (mitspiel.py): spielt / Pause / Antwort – nur, solange eine Probe läuft."""
        if self.an():
            self._ereignis("meldung", "hört zu: " + str(text))

    def wurf(self, stil):
        if self.an():
            self._ereignis("wurf", f"gewürfelt wird: {stil}")

    def bild(self, z):
        """Im Bildtakt, nur solange eine Probe läuft: die Spitze der Summe und des Eingangs festhalten (zwei Vergleiche)."""
        try:
            s = max(z[13], z[14])
            if s > self.spitze:
                self.spitze = s
            if z[15] > self.spitze_ein:
                self.spitze_ein = z[15]
        except (TypeError, IndexError):
            pass

    # ------------------------------------------------------------------ Zustand (läuft im Faden des Mitschreibers, alle 2 s)
    def _zustand(self):
        app = self.app
        z = getattr(app, "z", None)
        e = getattr(app, "e", {}) or {}
        p = getattr(app, "projekt", {}) or {}
        fest = {"seite": self._wo(), "spielt": "ja" if (z and z[0] > 0.5) else "nein"}
        mess, zaehler = {}, {}
        try:
            fest["stil"] = str(app.stil())
        except Exception:
            pass
        try:
            import modell as M
            fest["tonart"] = str(M.tonart_text(p))
        except Exception:
            pass
        fest["projekt"] = str(p.get("datei") or p.get("name") or "ohne Namen")[:60]
        extern = e.get("clock") == "extern"
        fest["takt"] = "von außen (MIDI-Clock)" if extern else ("eigener Takt, wird gesendet" if e.get("clock_senden", True) else "eigener Takt")
        fest["thru_tekk"] = (f"an · rein {e.get('thru_rein') or 'alle'} → raus {e.get('thru_raus') or 'wie gekommen'}"
                             if e.get("midi_thru", True) else "aus")
        weg = getattr(getattr(app, "gm", None), "weg", None)
        if extern and weg and weg.get("takt_name"):
            fest["takt_von"] = str(weg["takt_name"])[:40]
        ton = getattr(app, "ton", None)
        if not z or (ton is not None and not getattr(ton, "bereit", True)):
            fest["ton"] = "weg – die Ton-Maschine antwortet nicht"
        elif z[68] == 2:
            fest["ton"] = "weg – der Ton-Server (JACK) antwortet nicht, die Maschine läuft stumm"
        else:
            fest["ton"] = "JACK da"
        if ton is not None:
            fest["ton_starts"] = int(getattr(ton, "starts", 0))
        g = getattr(app, "geraete", None) or {}
        fest["midi_ein"] = ", ".join(g.get("ein", [])) or "keins"
        fest["midi_aus"] = ", ".join(g.get("aus", [])) or "keins"
        if g.get("din"):
            fest["din_buchse"] = f"{g.get('din')} {g.get('din_baud', '')}".strip()
        if z:
            self.bild(z)
            s, self.spitze = self.spitze, 0.0
            s_ein, self.spitze_ein = self.spitze_ein, 0.0
            mess["summe_db"] = _db(s)
            mess["eingang_db"] = _db(s_ein)
            mess["last"] = round(float(z[67]) * 100.0, 1)
            bpm = float(z[4]) if (extern and z[4] > 20) else float((p.get("g") or {}).get("bpm", 0) or 0)
            if bpm > 20:
                mess["tempo_bpm"] = round(bpm, 1)
            zaehler["luecken"] = int(z[66])
        zaehler["fehler_abgefangen"] = int(getattr(app, "fehler_abgefangen", 0))
        return {"fest": fest, "mess": mess, "zaehler": zaehler}


# ---------------------------------------------------------------------------------------------------------------
# Ton-Maschine (eigener Prozess)
# ---------------------------------------------------------------------------------------------------------------
def ton_anbinden(maschine):
    """EINMAL beim Start der Ton-Maschine: ihr eigener Mitschreiber (ohne Gerätezustand – den schreibt die Oberfläche oder
    die Zentrale). Erst dadurch zählt die Bibliothek das MIDI dieses Prozesses mit, sobald eine Probe läuft.
    → der Zustand der Bibliothek für den Ton-Rückruf (nur lesen) oder None."""
    pr, st = zg.probe, speicher()
    if pr is None or st is None:
        return None

    def zustand():
        m = maschine
        fest = {"din_buchse_ton": f"{m.din_status or 'zu'} {m.din_baud or ''}".strip(),
                "thru_ton": (f"an · rein {m.thru_rein or 'alle'} → raus {m.thru_raus or 'wie gekommen'}" if m.thru else "aus"),
                "midi_ein_ton": ", ".join(sorted({a for _, a in list(m.midi_ports.values())})) or "keins",
                "midi_aus_ton": ", ".join(sorted(z.anzeige for z in list(m.ziele.values()) if z.da)) or "keins",
                "eingang_aus": ", ".join(sorted(m.ein_aus)) or "nichts", "ausgang_aus": ", ".join(sorted(m.aus_aus)) or "nichts"}
        thru_n = int(getattr(m, "probe_thru_n", 0))
        if m.din_leser is not None:
            thru_n += int(getattr(m.din_leser, "thru_n", 0))
        return {"fest": fest, "mess": {"block_last": round(float(m.last) * 100.0, 1)},
                "zaehler": {"thru_n": thru_n, "din_bytes": int(m.din_bytes), "luecken_still": int(m.aussetzer_still)}}
    try:
        pr.mitschreiber(NAME_TON, zustand=zustand, geraet=False)
    except Exception:
        return None
    return st


def ton_notiz(text):
    """Jede Zeile des Ton-Protokolls (ton.log) steht während einer Probe auch in der Mitschrift – nur Speicher (eine
    Warteschlange), darum auch aus dem Ton-Rückruf erlaubt."""
    st = speicher()
    if st is None or not st["an"]:
        return
    t = str(text)
    art = "fehler" if "Fehler" in t else "midi" if ("MIDI" in t or "DIN" in t) else "ton"
    try:
        zg.probe.ereignis(art, t)
    except Exception:
        pass


def ziel_name(ziel):
    """Name eines Ausgangs in der Mitschrift – wie im MIDI-Weg: „din“ oder „usb:<gerät>“."""
    return "din" if ziel.din else "usb:" + zg.midi_alsa_schluessel(ziel.anzeige)
