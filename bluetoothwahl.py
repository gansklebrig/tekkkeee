# -*- coding: utf-8 -*-
"""
Tekk-Maschine – Musik zusätzlich über Bluetooth (Lautsprecher, Anlage, Kopfhörer): die Zeile im Menü (Abschnitt „Gerät“,
unter dem WLAN) und die Bluetooth-Seite (eine Ebene tief).

Die eigentliche Arbeit macht ZynSimple (ab 10.0) mit seinem Werkzeug dj/bluetooth.py: es koppelt, verbindet und hält
eine Brücke, die alles vom Kabelausgang zusätzlich ans Bluetooth-Gerät schickt. Hier wird nur angestoßen und gezeichnet.
Jeder Aufruf läuft in einem Hintergrund-Faden mit Zeitgrenze (eigene Prozessgruppe, wird nach der Frist beendet) –
die Oberfläche wartet nie. Pfad umstellbar über TM_BLUETOOTH (für Tests eine Attrappe).

Achtung: Bluetooth hinkt ~0,2 s hinterher – zum Hören gut, zum Live-Spielen den Kabelausgang nehmen.
"""
import json
import os
import signal
import subprocess
import sys
import threading
import time

import bild as B
import zg
from bild import S

PFAD = os.environ.get("TM_BLUETOOTH", "/zynthian/zynthian-my-data/zynsimple/dj/bluetooth.py")
ZYNSIMPLE_AB = "10.0"
FRIST = {"stand": 15, "suchen": 22, "verbinden": 70, "trennen": 20, "vergessen": 20, "an": 15, "aus": 15, "einrichten": 1200}
SUCH_SEK = 8                       # so lange sucht der Funk (bluetooth.py suchen 8)
ARBEIT_TEXT = {"schaut": "schaut …", "sucht": "sucht …", "verbindet": "verbindet …", "trennt": "trennt …",
               "vergisst": "vergisst …", "schaltet": "schaltet …", "richtet ein": "richtet ein … (kann Minuten dauern)"}
ARBEIT = {"stand": "schaut", "suchen": "sucht", "verbinden": "verbindet", "trennen": "trennt", "vergessen": "vergisst",
          "an": "schaltet", "aus": "schaltet", "einrichten": "richtet ein"}
NEU_SCHAUEN = 10.0                 # so oft frischt die offene Bluetooth-Seite den Stand auf
MENUE_STAND_SEK = 60.0             # der Wert im Menü fragt höchstens so oft
ERGEBNIS_SEK = 30.0
NOCHMAL_SEK = 4.0                  # „Nochmal tippen = vergessen“ gilt so lange
HINWEIS = "Bluetooth hinkt ~0,2 s hinterher – zum Live-Spielen den Kabelausgang nehmen"


def _gemeinsam():
    """Ordner der gemeinsamen Bibliothek, wenn ihr Bluetooth-Werkzeug (zyngemeinsam.bluetooth) da ist – sonst None.
    Eine Attrappe für Tests (TM_BLUETOOTH) geht immer vor."""
    if os.environ.get("TM_BLUETOOTH"):
        return None
    w = zg.wurzel()
    return w if w and os.path.isfile(os.path.join(w, "zyngemeinsam", "bluetooth.py")) else None


def vorhanden():
    return _gemeinsam() is not None or os.path.isfile(PFAD)


def befehl(args):
    """Der Aufruf: zyngemeinsam.bluetooth (gleiche Befehle, eine Zeile JSON) – sonst ZynSimples dj/bluetooth.py."""
    w = _gemeinsam()
    if w:
        return [sys.executable, "-m", "zyngemeinsam.bluetooth"] + [str(a) for a in args], dict(os.environ, PYTHONPATH=w)
    return [sys.executable, PFAD] + [str(a) for a in args], None


def aufruf(args, frist):
    """bluetooth.py mit Zeitgrenze aufrufen → dict (eine Zeile JSON). Läuft nur im Hintergrund-Faden."""
    try:
        cmd, umgebung = befehl(args)
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=umgebung,
                             stdin=subprocess.DEVNULL, text=True, start_new_session=True)
    except OSError as e:
        return {"fehler": f"Bluetooth-Werkzeug startet nicht: {e}"}
    try:
        aus, _ = p.communicate(timeout=frist)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            p.communicate(timeout=5)
        except Exception:
            pass
        return {"fehler": f"dauerte zu lange (über {frist} s) – abgebrochen"}
    zeilen = [z for z in (aus or "").splitlines() if z.strip()]
    try:
        d = json.loads(zeilen[-1]) if zeilen else None
    except ValueError:
        d = None
    if not isinstance(d, dict):
        return {"fehler": "Bluetooth-Werkzeug antwortet nicht verständlich"}
    return d


class Verwalter:
    """Hält den letzten Stand und führt Befehle einzeln im Hintergrund aus (nie zwei zugleich)."""

    def __init__(self, protokoll=None):
        self.protokoll = protokoll
        self.stand = {}                        # letzter „stand“ (leer = noch nie gefragt)
        self.arbeit = None                     # None oder ein Wert aus ARBEIT
        self.ziel = ""                         # Name des Geräts, mit dem gerade verbunden wird
        self.ergebnis = None                   # {"ok", "text", "zeit"}
        self.nr = 0                            # zählt hoch, sobald sich etwas geändert hat (Seite neu bauen)
        self.stand_zeit = -999.0
        self.such_zeit = 0.0
        self._sperre = threading.Lock()
        self._vorgemerkt = None                # (befehl, args): startet, sobald das leise Auffrischen fertig ist

    def beschaeftigt(self):
        return self.arbeit is not None

    def _log(self, text):
        if self.protokoll:
            try:
                self.protokoll("Bluetooth: " + text)
            except Exception:
                pass

    def starten(self, was, *args, ziel=""):
        """Befehl im Hintergrund starten. False = es läuft schon etwas (oder kein Werkzeug).
        Läuft gerade nur ein leises Auffrischen („schaut“), wird der Befehl vorgemerkt und startet gleich danach."""
        if not vorhanden():
            return False
        with self._sperre:
            if self.arbeit == "schaut" and was != "stand" and self._vorgemerkt is None:
                self._vorgemerkt = (was, args)
                self.arbeit, self.ziel = ARBEIT.get(was, "schaut"), ziel
                self.nr += 1
                return True
            if self.arbeit is not None:
                return False
            self.arbeit = ARBEIT.get(was, "schaut")
            self.ziel = ziel
        self.nr += 1
        threading.Thread(target=self._lauf, args=(was, args), daemon=True, name="bluetooth").start()
        return True

    def _lauf(self, was, args):
        while True:
            self._einmal(was, args)
            with self._sperre:
                if self._vorgemerkt is None:
                    self.arbeit = None
                    self.ziel = ""
                    self.nr += 1
                    return
                (was, args), self._vorgemerkt = self._vorgemerkt, None
            self.nr += 1

    def _einmal(self, was, args):
        try:
            argv = [was] + list(args)
            if was == "suchen":
                argv = ["suchen", SUCH_SEK]
            d = aufruf(argv, FRIST.get(was, 20))
            if was not in ("stand",):
                self._log(f"{was} {' '.join(str(a) for a in args)} → {d.get('fehler') or d.get('text') or 'ok'}")
            if was in ("stand", "suchen"):
                if "fehler" in d and "geraete" not in d:
                    if was == "suchen":
                        self.ergebnis = {"ok": False, "text": "Suchen ging nicht: " + str(d["fehler"]), "zeit": time.monotonic()}
                else:
                    self.stand = d
                self.stand_zeit = time.monotonic()
                if was == "suchen":
                    self.such_zeit = time.monotonic()
            else:
                ok = "fehler" not in d
                self.ergebnis = {"ok": ok, "text": str(d.get("text") if ok else d.get("fehler")) or ("✓" if ok else "ging nicht"),
                                 "zeit": time.monotonic()}
                neu = aufruf(["stand"], FRIST["stand"])           # danach gleich den neuen Stand holen
                if "geraete" in neu or "da" in neu:
                    self.stand = neu
                    self.stand_zeit = time.monotonic()
        except Exception as e:                                      # nie den Faden sterben lassen, ohne „fertig“ zu melden
            self.ergebnis = {"ok": False, "text": f"Bluetooth: {e}", "zeit": time.monotonic()}

    def auffrischen(self, alter=0.0):
        """Stand neu holen, wenn er älter als `alter` Sekunden ist (leicht, im Hintergrund)."""
        if self.arbeit is None and time.monotonic() - self.stand_zeit >= alter:
            self.starten("stand")


def _verwalter(app):
    v = getattr(app, "bt", None)
    if v is None:
        v = app.bt = Verwalter(getattr(app, "protokoll", None))
    return v


# ---------------------------------------------------------------------------------------------------------
# Die Zeile im Menü
# ---------------------------------------------------------------------------------------------------------
def kurz_text(app):
    if not vorhanden():
        return f"braucht ZynSimple {ZYNSIMPLE_AB}"
    v = _verwalter(app)
    st = v.stand
    if v.arbeit and v.arbeit != "schaut":
        return (f"verbindet mit „{v.ziel}“ …" if v.arbeit == "verbindet" and v.ziel else ARBEIT_TEXT[v.arbeit])
    if not st:
        return "schaut …"
    if st.get("da") is False:
        return "nicht verfügbar"
    name = st.get("name") or st.get("ziel") or ""
    if st.get("an") and st.get("verbunden"):
        return f"♪ an · {name}"
    if st.get("an") and name:
        return f"an · „{name}“ nicht verbunden"
    if name:
        return f"aus · zuletzt „{name}“"
    if not st.get("eingerichtet"):
        return "aus · noch nicht eingerichtet"
    return "aus"


def menue_zeile(app):
    """Die Zeile „🎧 Bluetooth“ für den Abschnitt „Gerät“ im Menü (direkt unter dem WLAN)."""
    if vorhanden():
        _verwalter(app).auffrischen(MENUE_STAND_SEK)

    def malen(s, r, aktiv):
        st = _verwalter(app).stand if vorhanden() else {}
        an = bool(st.get("an") and st.get("verbunden"))
        B.symbol(s, "kopfhoerer", (r.x + S(24), r.centery), S(9), B.GRUEN if an else B.TX2)
        if not vorhanden():
            B.text(s, f"Bluetooth: braucht ZynSimple {ZYNSIMPLE_AB}", 16, (r.x + S(44), r.centery), B.TX2, "links", max_b=r.w * 0.9)
            return
        B.text(s, "Bluetooth ▸", 16, (r.x + S(44), r.centery), B.CHAMP, "links", max_b=r.w * 0.42)
        B.text(s, kurz_text(app), 15, (r.right - S(14), r.centery), B.GRUEN if an else B.TX2, "rechts", max_b=r.w * 0.5)

    def ok():
        if not vorhanden():
            return app.melde(f"Bluetooth: braucht ZynSimple {ZYNSIMPLE_AB} – erst das Mischpult aktualisieren", 4)
        liste_oeffnen(app)
    if not vorhanden():
        return {"text": f"Bluetooth: braucht ZynSimple {ZYNSIMPLE_AB}", "kennung": "bluetooth", "malen": malen, "ok": ok}
    return {"text": "🎧 Bluetooth", "kennung": "bluetooth", "malen": malen, "ok": ok}


def zum_menue(app):
    """BACK auf der Bluetooth-Seite: zurück ins Menü, auf die Bluetooth-Zeile."""
    app.liste = None
    app.menue_kategorie("geraet")                               # (ab 1.74) zurück in die Kachel „Gerät“, nicht in die ganze Liste
    L = app.liste
    if L is not None:
        L.wahl = next((i for i, z in enumerate(L.zeilen) if z.get("kennung") == "bluetooth"), L.wahl)


# ---------------------------------------------------------------------------------------------------------
# Die Bluetooth-Seite
# ---------------------------------------------------------------------------------------------------------
def liste_oeffnen(app):
    if app.dauertest_sperrt("Bluetooth"):
        return
    if not vorhanden():
        return app.melde(f"Bluetooth: braucht ZynSimple {ZYNSIMPLE_AB}", 3)
    _verwalter(app).auffrischen()
    app.liste = BluetoothListe(app)


def _moment(app, v):
    app.melde("Moment – " + ARBEIT_TEXT.get(v.arbeit, "es läuft noch etwas"), 2)


def suchen(app):
    if app.dauertest_sperrt("Bluetooth"):
        return
    v = _verwalter(app)
    if not v.starten("suchen"):
        _moment(app, v)


def geraet_antippen(app, g):
    """Ein Gerät aus der Liste: verbinden (koppeln, vertrauen, verbinden – wird das Ziel, Musik an)."""
    if app.dauertest_sperrt("Bluetooth"):
        return
    v = _verwalter(app)
    st = v.stand
    if g.get("verbunden") and st.get("an") and st.get("ziel") == g["mac"]:
        return app.melde(f"„{g['name']}“ ist schon verbunden – die Musik läuft auch dort", 3)
    if not v.starten("verbinden", g["mac"], ziel=g["name"]):
        return _moment(app, v)
    if not g.get("gekoppelt"):
        app.melde("Gerät in den Kopplungs-Modus bringen (meist Bluetooth-Taste lange drücken)", 5)


def musik_schalten(app):
    """▶ Musik auch über Bluetooth / ■ Trennen"""
    if app.dauertest_sperrt("Bluetooth"):
        return
    v = _verwalter(app)
    st = v.stand
    if st.get("an"):
        if not v.starten("trennen"):
            _moment(app, v)
        return
    ziel = st.get("ziel") or ""
    if not ziel:
        app.melde("Erst ein Gerät suchen und antippen", 3)
        if not v.beschaeftigt():
            v.starten("suchen")
        return
    if not v.starten("verbinden", ziel, ziel=st.get("name") or ziel):
        _moment(app, v)


def einrichten(app):
    if app.dauertest_sperrt("Bluetooth"):
        return
    if _auftritt(app):
        return app.melde("Im Auftritts-Modus wird nichts installiert", 3)
    v = _verwalter(app)
    if not v.starten("einrichten"):
        return _moment(app, v)
    app.melde("Bluetooth-Ton wird eingerichtet (braucht Internet, dauert ein paar Minuten) – die Musik läuft weiter", 5)


def _auftritt(app=None):
    """Auftritts-Modus an? (dieselbe Datei wie in tekk.py – dort ist es das Hauptprogramm, darum nicht importieren)"""
    return os.path.exists(os.environ.get("ZS_AUFTRITT", "/zynthian/zynthian-my-data/auftritt-modus"))


class BluetoothListe(B.Liste):
    """Oben der Stand (Gerät, verbunden, Musik an/aus), dann 🔍 Geräte suchen, ▶ Musik auch über Bluetooth / ■ Trennen,
    ⚙ Bluetooth-Ton einrichten (nur wenn nötig, nie im Auftritts-Modus), der Hinweis zur Verzögerung, dann die Geräte
    (antippen = verbinden) und – für gekoppelte – „vergessen“ (nur mit „Nochmal tippen“). BACK = zurück ins Menü."""

    karten_art = "bluetooth"

    def __init__(self, app):
        self._nr = -1
        self._schau = time.monotonic()
        self.vergessen_bereit = {}                # MAC → Zeitpunkt des ersten Tippens
        super().__init__(app, "Bluetooth", [], vorher=lambda: zum_menue(app))
        self._bauen()

    def _vergessen(self, g):
        app = self.app
        if app.dauertest_sperrt("Bluetooth"):
            return
        t = self.vergessen_bereit.get(g["mac"])
        if t is None or time.monotonic() - t > NOCHMAL_SEK:
            self.vergessen_bereit = {g["mac"]: time.monotonic()}
            app.melde(f"Nochmal tippen = „{g['name']}“ vergessen", NOCHMAL_SEK)
            return
        self.vergessen_bereit = {}
        v = _verwalter(app)
        if not v.starten("vergessen", g["mac"]):
            _moment(app, v)

    def _bauen(self):
        app, v = self.app, _verwalter(self.app)
        st = v.stand
        alt = self.zeilen[self.wahl].get("kennung") if self.zeilen and 0 <= self.wahl < len(self.zeilen) else None
        z = []
        name = st.get("name") or st.get("ziel") or ""
        if not st:
            z.append({"text": "schaut, was Bluetooth gerade macht …", "farbe": B.TX2, "kennung": "stand"})
        elif st.get("da") is False:
            z.append({"text": st.get("grund") or "Bluetooth ist an diesem Gerät nicht verfügbar", "farbe": B.ROT, "kennung": "stand"})
        else:
            if name:
                verb = "verbunden" if st.get("verbunden") else "nicht verbunden"
                z.append({"text": f"Gerät „{name}“ · {verb}", "farbe": B.GRUEN if st.get("verbunden") else B.GOLD, "kennung": "stand",
                          "malen": self._stand_malen})
            else:
                z.append({"text": "Noch kein Gerät gewählt – suchen und antippen", "farbe": B.TX2, "kennung": "stand"})
            musik = ("an" if st.get("an") else "aus")
            if st.get("an") and st.get("verbunden") and not st.get("bruecke"):
                musik += " (die Brücke startet …)"
            z.append({"text": f"Musik über Bluetooth: {musik}", "farbe": B.GRUEN if st.get("an") and st.get("bruecke") else B.TX2,
                      "kennung": "musik_stand"})
            if st.get("meldung"):
                z.append({"text": st["meldung"], "farbe": B.ORANGE, "kennung": "meldung"})
        e = v.ergebnis
        if v.arbeit and v.arbeit != "schaut":
            txt = f"verbindet mit „{v.ziel}“ …" if v.arbeit == "verbindet" and v.ziel else ARBEIT_TEXT[v.arbeit]
            z.append({"text": txt, "farbe": B.GOLD, "kennung": "ergebnis"})
        elif e and time.monotonic() - e["zeit"] < ERGEBNIS_SEK:
            z.append({"text": e["text"], "farbe": B.GRUEN if e["ok"] else B.ROT, "kennung": "ergebnis"})
        z.append({"text": "🔍 Geräte suchen", "kennung": "suchen", "ok": lambda: suchen(app),
                  "wert": lambda: ("sucht …" if v.arbeit == "sucht" else (f"vor {int(time.monotonic() - v.such_zeit)} s" if v.such_zeit else "")),
                  "malen": lambda s, r, a: self._knopf_malen(s, r, "lupe", "Geräte suchen", B.CHAMP, "suchen")})
        if st.get("an"):
            z.append({"text": "■ Trennen", "kennung": "schalten", "ok": lambda: musik_schalten(app),
                      "malen": lambda s, r, a: self._knopf_malen(s, r, "stop", "Trennen – Musik nur noch über den Kabelausgang", B.ROT, "schalten")})
        else:
            z.append({"text": "▶ Musik auch über Bluetooth", "kennung": "schalten", "ok": lambda: musik_schalten(app),
                      "malen": lambda s, r, a: self._knopf_malen(s, r, "play", "Musik auch über Bluetooth" + (f" („{name}“)" if name else ""), B.GRUEN, "schalten")})
        if st and st.get("da") is not False and not st.get("eingerichtet") and not _auftritt(app):
            z.append({"text": "⚙ Bluetooth-Ton einrichten", "kennung": "einrichten", "ok": lambda: einrichten(app),
                      "malen": lambda s, r, a: self._knopf_malen(s, r, "zahnrad", "Bluetooth-Ton einrichten (einmalig, braucht Internet)", B.GOLD2, "einrichten")})
        z.append({"text": HINWEIS, "farbe": B.TX2, "kennung": "hinweis",
                  "malen": lambda s, r, a: B.text(s, HINWEIS, 13, (r.x + S(14), r.centery), B.TX2, "links", max_b=r.w - S(24))})
        z.append({"kopf": True, "text": "Geräte · antippen = verbinden (Musik geht dann auch dorthin)"})
        geraete = [g for g in (st.get("geraete") or []) if isinstance(g, dict) and g.get("mac")]
        if not geraete:
            z.append({"text": "sucht …" if v.arbeit == "sucht" else "noch keine Geräte – Gerät einschalten, in den Kopplungs-Modus, dann 🔍 suchen",
                      "farbe": B.TX2, "kennung": "leer", "malen": self._leer_malen})
        for g in geraete:
            z.append({"text": g.get("name") or g["mac"], "kennung": "geraet:" + g["mac"], "ok": lambda g=g: geraet_antippen(app, g),
                      "malen": lambda s, r, a, g=g: self._geraet_malen(s, r, g)})
        gekoppelt = [g for g in geraete if g.get("gekoppelt")]
        if gekoppelt:
            z.append({"kopf": True, "text": "Gekoppelte Geräte vergessen (zweimal tippen)"})
            for g in gekoppelt:
                z.append({"text": f"„{g.get('name') or g['mac']}“ vergessen", "kennung": "vergessen:" + g["mac"], "ok": lambda g=g: self._vergessen(g),
                          "wert": lambda g=g: ("Nochmal tippen = vergessen" if time.monotonic() - self.vergessen_bereit.get(g["mac"], -99) < NOCHMAL_SEK else ""),
                          "farbe": B.TX2})
        self.zeilen = z
        self.wahl = next((i for i, x in enumerate(z) if alt and x.get("kennung") == alt), None)
        if self.wahl is None:
            self.wahl = next(i for i, x in enumerate(z) if x.get("kennung") == "suchen")
        self._nr = v.nr

    # ---- Bild ----
    def _stand_malen(self, s, r, aktiv):
        st = _verwalter(self.app).stand
        an = bool(st.get("verbunden"))
        B.symbol(s, "kopfhoerer", (r.x + S(24), r.centery), S(9), B.GRUEN if an else B.GOLD)
        z = next((x for x in self.zeilen if x.get("kennung") == "stand"), {})
        B.text(s, z.get("text", ""), 16, (r.x + S(44), r.centery), B.GRUEN if an else B.GOLD, "links", max_b=r.w * 0.85)

    def _knopf_malen(self, s, r, symbol, text, farbe, kennung):
        B.symbol(s, symbol, (r.x + S(24), r.centery), S(8), farbe)
        B.text(s, text, 16, (r.x + S(44), r.centery), B.CHAMP, "links", max_b=r.w * 0.62)
        z = next((x for x in self.zeilen if x.get("kennung") == kennung), {})
        if z.get("wert"):
            B.text(s, z["wert"](), 15, (r.right - S(14), r.centery), B.TX2, "rechts", max_b=r.w * 0.3)

    def _leer_malen(self, s, r, aktiv):
        v = _verwalter(self.app)
        if v.arbeit == "sucht":
            B.text(s, "sucht …", 15, (r.x + S(14), r.centery), B.TX2, "links")
        else:
            B.symbol(s, "lupe", (r.x + S(24), r.centery), S(7), B.TX2)
            B.text(s, "noch keine Geräte – Gerät einschalten, in den Kopplungs-Modus, dann suchen", 14, (r.x + S(44), r.centery), B.TX2, "links", max_b=r.w * 0.9)

    def _geraet_malen(self, s, r, g):
        st = _verwalter(self.app).stand
        ziel = st.get("ziel") == g["mac"]
        farbe = B.GRUEN if g.get("verbunden") else (B.GOLD2 if g.get("gekoppelt") else (B.CHAMP if g.get("audio") else B.TX2))
        B.symbol(s, "kopfhoerer", (r.x + S(24), r.centery), S(8), farbe if g.get("audio") else B.LINIE)
        B.text(s, g.get("name") or g["mac"], 16, (r.x + S(44), r.centery), farbe, "links", max_b=r.w * 0.5)
        if g.get("verbunden"):
            wert, wf = ("● verbunden · Musik" if ziel and st.get("an") else "● verbunden"), B.GRUEN
        elif g.get("gekoppelt"):
            wert, wf = "✓ gekoppelt", B.GOLD2
        elif g.get("audio"):
            wert, wf = "Lautsprecher/Kopfhörer", B.TX2
        else:
            wert, wf = "kein Audio-Gerät?", B.TX2
        B.text(s, wert, 14, (r.right - S(14), r.centery), wf, "rechts", max_b=r.w * 0.4)

    def zeichnen(self, s):
        v = _verwalter(self.app)
        if time.monotonic() - self._schau > NEU_SCHAUEN and not v.beschaeftigt():
            self._schau = time.monotonic()
            v.auffrischen()
        if v.nr != self._nr:
            self._bauen()
        super().zeichnen(s)
