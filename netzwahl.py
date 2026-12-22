# -*- coding: utf-8 -*-
"""
Tekk-Maschine – WLAN am Gerät: die Zeile im Menü, die WLAN-Liste (eine Ebene tief) und die Bildschirm-Tastatur fürs Passwort.

Die Tekk-Maschine läuft im Vollbild statt der Zynthian-Oberfläche – darum kann man hier nach Netzen suchen und sich
verbinden. Alle Arbeit macht netz.Verwalter in einem Hintergrund-Faden; hier wird nur gezeichnet und angestoßen.

Passwort: eine Bildschirm-Tastatur (QWERTZ, ⇧, 123, #+=, ⌫, Leertaste, Verbinden, Auge) zum Tippen mit dem Finger.
Drehregler gehen zusätzlich: Regler 1 wählt die Taste, Regler 2 (oder ▲/▼) die Reihe, SEL oder Regler drücken tippt,
← löscht, → verbindet. Noch bequemer am Handy über die Fernbedienung.
"""
import time

import pygame

import bild as B
import netz as netz_eigen
import zg
from bild import S

# WLAN/LAN: die gemeinsame Bibliothek (zyngemeinsam.netz, API kompatibel) – sonst die eigene netz.py wie bis 1.16.
# Der Port der Handy-Seite (FERN_PORT) bleibt in der Tekk-Maschine.
if zg.da:
    netz = zg.netz
    lan_stand = zg.netz_lan.stand

    def lan_text(st):
        """„LAN: verbunden · IP … · 1000 Mbit/s“ – der Text der Bibliothek, mit „LAN:“ davor wie bisher"""
        return "LAN: kein Anschluss" if not (st or {}).get("da") else "LAN: " + zg.netz_lan.text(st)
else:
    netz = netz_eigen
    lan_stand, lan_text = netz_eigen.lan_stand, netz_eigen.lan_text
FERN_PORT = netz_eigen.FERN_PORT

NEU_SCHAUEN = 15.0                  # so oft frischt die offene WLAN-Liste den Stand auf (Sekunden)
MENUE_STAND_SEK = 60.0              # der WLAN-Wert im Menü fragt nmcli höchstens so oft (sonst gilt der gemerkte Stand)
ERGEBNIS_SEK = 30.0                 # so lange steht das Ergebnis des letzten Verbindens oben in der Liste
PW_MAX = 63


def _verwalter(app):
    v = getattr(app, "netz", None)
    if v is None:
        v = app.netz = netz.Verwalter(getattr(app, "protokoll", None))
    return v


def fern_adresse(app):
    ip = _verwalter(app).ip()
    return f"http://{ip}:{FERN_PORT}" if ip else f"die IP-Adresse des Zynthian, Port {FERN_PORT}"


def fern_pin(app):
    """„ · PIN 1234“, solange die Fernbedienung eine verlangt (ab 1.99)."""
    return f" · PIN {app.e.get('fern_pin')}" if app.e.get("fern_zugang", "pin") == "pin" and app.e.get("fern_pin") else ""


# ---------------------------------------------------------------------------------------------------------
# Die Zeile im Menü
# ---------------------------------------------------------------------------------------------------------
_lan = {"zeit": -9.0, "st": {"da": False, "kabel": False, "ip": "", "mbit": 0}}


def lan(app=None):
    """LAN-Stand (nur /sys, wartet nie) – höchstens 1 s alt, damit das Zeichnen je Bild nichts kostet."""
    if time.monotonic() - _lan["zeit"] >= 1.0:
        _lan["zeit"] = time.monotonic()
        try:
            _lan["st"] = lan_stand()
        except Exception:
            pass
    return _lan["st"]


def kurz_text(app):
    t = _kurz_wlan(app)
    ls = lan(app)
    if ls.get("ip"):
        return f"LAN {ls['ip']} · {t}" if t != "nicht verbunden" else f"LAN {ls['ip']}"
    return t


def _kurz_wlan(app):
    v = _verwalter(app)
    st = v.stand
    if v.arbeit == "verbindet":
        return f"verbindet mit „{v.ziel}“ …"
    if st.get("da") is None:
        return "schaut …"
    if st.get("da") is False:
        return "nicht verfügbar"
    w = st.get("wlan")
    if w:
        if w.get("hotspot"):
            return f"eigener Hotspot „{w['ssid']}“ · {w.get('ip') or '–'}"
        return f"{w['ssid']} · {w.get('signal', 0)} % · {w.get('ip') or 'noch ohne IP'}"
    if st.get("kabel"):
        return f"Kabel · {st['kabel'].get('ip') or 'noch ohne IP'}"
    return "nicht verbunden"


def menue_zeile(app):
    """Die Zeile „WLAN“ für den Abschnitt „Gerät“ im Menü (aktuelles Netz + Signal als Wert)."""
    _verwalter(app).auffrischen(hoechstens_alle=MENUE_STAND_SEK)                 # leicht, im Hintergrund, höchstens alle 60 s – kein Scan, kein Verbinden

    def malen(s, r, aktiv):
        w = _verwalter(app).stand.get("wlan") or {}
        B.wlan_balken(s, (r.x + S(24), r.centery), S(9), w.get("signal", 0) if w else 0, B.GRUEN if w else B.TX2)
        B.text(s, "WLAN und Netzwerk ▸", 16, (r.x + S(44), r.centery), B.CHAMP, "links", max_b=r.w * 0.42)
        B.text(s, kurz_text(app), 15, (r.right - S(14), r.centery), B.GOLD2 if w else B.TX2, "rechts", max_b=r.w * 0.5)
    return {"text": "WLAN und Netzwerk", "kennung": "wlan", "malen": malen, "ok": lambda: liste_oeffnen(app)}


def zum_menue(app):
    """BACK in der WLAN-Liste: zurück ins Menü, auf die WLAN-Zeile."""
    app.liste = None
    app.menue_kategorie("geraet")                               # (ab 1.74) zurück in die Kachel „Gerät“, nicht in die ganze Liste
    L = app.liste
    if L is not None:
        L.wahl = next((i for i, z in enumerate(L.zeilen) if z.get("kennung") == "wlan"), L.wahl)


# ---------------------------------------------------------------------------------------------------------
# Die WLAN-Liste
# ---------------------------------------------------------------------------------------------------------
def liste_oeffnen(app, suchen=True):
    if app.dauertest_sperrt("WLAN"):
        return
    v = _verwalter(app)
    if suchen:
        # Besteht eine Verbindung (WLAN oder LAN), sucht der Funk NICHT von selbst nach anderen Netzen: ein WLAN-Scan
        # bringt auf dem Pi (WLAN-Chip am SDIO-Bus) Ton-Aussetzer. Gezeigt wird die Liste, die NetworkManager schon kennt;
        # wirklich gesucht wird nur auf ↻ Suchen (oder ohne jede Verbindung).
        v.suchen(neu=not v.verbunden())
    app.liste = WlanListe(app)


def antippen(app, n):
    """Ein Netz aus der Liste wurde angetippt."""
    v = _verwalter(app)
    if app.dauertest_sperrt("WLAN"):
        return
    if v.beschaeftigt() and v.arbeit != "schaut":
        return app.melde("Moment – " + ("sucht noch …" if v.arbeit == "sucht" else "verbindet gerade …"), 2)
    if n.get("verbunden"):
        return app.melde(f"Schon verbunden · IP {v.ip() or '–'}", 3)
    if n["art"] in ("firma", "wep"):
        return app.melde(netz.GRUENDE[n["art"]], 4)
    if n.get("bekannt") or n["art"] == "offen":
        _warten_und(app, lambda: v.verbinden(n["ssid"], None, n.get("sicherheit", "")))
        return
    app.liste = Tastatur(app, n["ssid"], n.get("sicherheit", ""))


def _warten_und(app, tun, frist=45.0):
    """Ist der Netz-Faden gerade beschäftigt (Suchen, Auffrischen), danach starten – ohne die Oberfläche anzuhalten."""
    if tun():
        app.netz_spaeter = None
        return
    app.netz_spaeter = (tun, time.monotonic() + frist)


def spaeter_pruefen(app):
    """Aus jedem Bild (tekk.schritt_zeit): eine vorgemerkte Verbindung starten, sobald der Faden frei ist."""
    w = getattr(app, "netz_spaeter", None)
    if not w:
        return
    tun, frist = w
    if _verwalter(app).beschaeftigt() and time.monotonic() < frist:
        return
    app.netz_spaeter = None
    if time.monotonic() < frist:
        tun()


class WlanListe(B.Liste):
    """Oben: verbunden mit …, IP groß. Dann ↻ Suchen, dann die Netze in der Nähe (gespeicherte zuerst, dann nach Signal).
    Antippen: gespeichert oder offen = verbinden, geschützt = Passwort-Eingabe. BACK = zurück ins Menü."""

    karten_art = "wlan"

    def __init__(self, app):
        self._nr = -1
        self._schau = time.monotonic()
        super().__init__(app, "WLAN und Netzwerk", [], vorher=lambda: zum_menue(app))
        self._bauen()

    def _bauen(self):
        app, v = self.app, _verwalter(self.app)
        st = v.stand
        alt = self.zeilen[self.wahl].get("kennung") if self.zeilen and 0 <= self.wahl < len(self.zeilen) else None
        ls = lan(app)
        self._lan = (ls.get("kabel"), ls.get("ip"))
        z = [{"text": lan_text(ls), "farbe": B.GRUEN if ls.get("ip") else (B.GOLD if ls.get("kabel") else B.TX2), "kennung": "lan"}]
        w, k = st.get("wlan"), st.get("kabel")
        if st.get("da") is None:
            z.append({"text": "schaut, wie der Zynthian verbunden ist …", "farbe": B.TX2, "kennung": "stand"})
        elif st.get("da") is False:
            z.append({"text": st.get("grund") or netz.GRUENDE["fehlt"], "farbe": B.ROT, "kennung": "stand"})
        elif w:
            z.append({"text": ("Eigener Hotspot „{}“ – das Handy kann sich damit verbinden" if w.get("hotspot") else "Verbunden mit „{}“").format(w["ssid"]),
                      "farbe": B.GRUEN, "kennung": "stand", "malen": self._stand_malen})
        elif k:
            z.append({"text": "Verbunden über Kabel", "farbe": B.GRUEN, "kennung": "stand"})
        else:
            z.append({"text": "Nicht verbunden", "farbe": B.ROT, "kennung": "stand"})
        ip = st.get("ip") or ""
        z.append({"text": f"IP-Adresse  {ip}" if ip else "IP-Adresse: noch keine", "groesse": 24 if ip else 16, "farbe": B.GOLD2 if ip else B.TX2,
                  "wert": (lambda: f"Handy: {ip}:{FERN_PORT}") if ip else None, "kennung": "ip",
                  "ok": lambda: app.melde(f"Fernbedienung am Handy: {fern_adresse(app)}{fern_pin(app)} (zynthian.local geht am Handy oft nicht)", 6)})
        e = v.ergebnis
        if v.arbeit == "verbindet":
            z.append({"text": f"verbindet mit „{v.ziel}“ …", "farbe": B.GOLD, "kennung": "ergebnis"})
        elif e and time.monotonic() - e["zeit"] < ERGEBNIS_SEK:
            neu_pw = e.get("grund") == "passwort"
            z.append({"text": e["text"] + (" – antippen: neues Passwort" if neu_pw else ""), "farbe": B.GRUEN if e["ok"] else B.ROT, "kennung": "ergebnis",
                      "ok": (lambda ssid=e["ssid"]: setattr(app, "liste", Tastatur(app, ssid, ""))) if neu_pw else None})
        such = "sucht …" if v.arbeit == "sucht" else (f"zuletzt vor {int(time.monotonic() - v.such_zeit)} s" if v.such_zeit else "")
        z.append({"text": "↻ Suchen", "wert": lambda: ("sucht …" if v.arbeit == "sucht" else (f"vor {int(time.monotonic() - v.such_zeit)} s" if v.such_zeit else "")),
                  "ok": lambda: v.suchen() or app.melde("Moment – es läuft noch etwas", 2), "kennung": "suchen"})
        z.append({"kopf": True, "text": "Netze in der Nähe · antippen = verbinden (gespeicherte zuerst)"})
        if v.such_fehler:
            z.append({"text": v.such_fehler, "farbe": B.ROT, "kennung": "fehler"})
        elif not v.naehe:
            z.append({"text": "sucht …" if v.arbeit == "sucht" else ("noch nichts gefunden – ↻ Suchen" if such else "↻ Suchen tippen"), "farbe": B.TX2, "kennung": "leer"})
        for n in list(v.naehe):
            z.append({"text": n["ssid"], "kennung": "netz:" + n["ssid"], "ok": lambda n=n: antippen(app, n),
                      "malen": lambda s, r, aktiv, n=n: self._netz_malen(s, r, n)})
        self.zeilen = z
        self.wahl = next((i for i, x in enumerate(z) if alt and x.get("kennung") == alt), None)
        if self.wahl is None:
            self.wahl = next((i for i, x in enumerate(z) if x.get("kennung", "").startswith("netz:")), next(i for i, x in enumerate(z) if x.get("kennung") == "suchen"))
        self._nr = v.nr

    def _stand_malen(self, s, r, aktiv):
        w = _verwalter(self.app).stand.get("wlan") or {}
        B.wlan_balken(s, (r.x + S(24), r.centery), S(9), w.get("signal", 0), B.GRUEN)
        z = next((x for x in self.zeilen if x.get("kennung") == "stand"), {})
        B.text(s, z.get("text", ""), 16, (r.x + S(44), r.centery), B.GRUEN, "links", max_b=r.w * 0.7)
        if not w.get("hotspot"):
            B.text(s, f"Signal {w.get('signal', 0)} %", 15, (r.right - S(14), r.centery), B.TX2, "rechts")

    def _netz_malen(self, s, r, n):
        farbe = B.GRUEN if n.get("verbunden") else (B.GOLD2 if n.get("bekannt") else B.CHAMP)
        B.wlan_balken(s, (r.x + S(24), r.centery), S(9), n["staerke"], farbe)
        B.text(s, n["ssid"], 16, (r.x + S(44), r.centery), farbe, "links", max_b=r.w * 0.5)
        x = r.right - S(14)
        if n.get("verbunden"):
            wert, wf = "● verbunden", B.GRUEN
        elif n.get("bekannt"):
            wert, wf = "✓ gespeichert", B.GOLD2
        elif n["art"] == "offen":
            wert, wf = "offen", B.TX2
        elif n["art"] in ("firma", "wep"):
            wert, wf = "geht hier nicht", B.TX2
        else:
            wert, wf = "Passwort", B.TX2
        rt = B.text(s, wert, 14, (x, r.centery), wf, "rechts")
        if n["art"] != "offen":
            B.symbol(s, "schloss", (rt.x - S(14), r.centery), S(7), B.TX2)
        B.text(s, f"{n['staerke']} %", 13, (r.right - S(200), r.centery), B.TX2, "rechts")

    def zeichnen(self, s):
        v = _verwalter(self.app)
        spaeter_pruefen(self.app)
        if time.monotonic() - self._schau > NEU_SCHAUEN and not v.beschaeftigt():
            self._schau = time.monotonic()
            v.auffrischen(hoechstens_alle=0.01)
        ls = lan(self.app)
        if v.nr != self._nr or (ls.get("kabel"), ls.get("ip")) != getattr(self, "_lan", None):   # auch: Kabel gesteckt/gezogen
            self._bauen()
        super().zeichnen(s)


# ---------------------------------------------------------------------------------------------------------
# Passwort: Bildschirm-Tastatur (QWERTZ) – zum Tippen mit dem Finger, Drehregler als Zusatz
# ---------------------------------------------------------------------------------------------------------
# Jede Reihe ist 10 Einheiten breit; (Beschriftung, Breite). Nur Zeichen, die in einem WLAN-Passwort erlaubt sind (ASCII).
_R4 = [("@", 1), ("Leertaste", 3.5), (".", 1), ("Verbinden", 3)]
LAGEN = {
    "abc": [[(c, 1) for c in "qwertzuiop"], [(c, 1) for c in "asdfghjkl"],
            [("⇧", 1.5)] + [(c, 1) for c in "yxcvbnm"] + [("⌫", 1.5)], [("123", 1.5)] + _R4],
    "123": [[(c, 1) for c in "1234567890"], [(c, 1) for c in '-/:;()$&@"'],
            [("#+=", 1.5)] + [(c, 1) for c in ".,?!'_+"] + [("⌫", 1.5)], [("abc", 1.5)] + _R4],
    "#+=": [[(c, 1) for c in "[]{}#%^*+="], [(c, 1) for c in "_\\|~<>`'\".,"[:10]],
            [("123", 1.5)] + [(c, 1) for c in ".,?!'-:"] + [("⌫", 1.5)], [("abc", 1.5)] + _R4],
}
SONDER = ("⇧", "⌫", "123", "abc", "#+=", "Leertaste", "Verbinden")


class Tastatur:
    """Die Bildschirm-Tastatur für das WLAN-Passwort: QWERTZ, ⇧ (einmal = nächster Buchstabe groß, zweimal = Feststellen),
    123 und #+= für Ziffern und Sonderzeichen, ⌫, Leertaste, „Verbinden“, Auge. Fingergroß auf 800×480, skaliert mit S().
    Zusätzlich: Drehregler 1 wählt die Taste, Drehregler 2 oder ▲/▼ die Reihe, SEL oder Regler drücken tippt sie,
    ← löscht, → verbindet, Regler 2 drücken = Auge, BACK = zurück zur WLAN-Liste. Tastenlicht über steuerung.karte()."""

    karten_art = "zeichen"
    menue_regler = (0, 1)                                   # Regler 1 Taste wählen · 2 Reihe (drücken: Auge)

    def __init__(self, app, ssid, sicherheit=""):
        self.app, self.ssid, self.sicherheit = app, ssid, sicherheit
        self.lage = "abc"
        self.gross = 0                                  # 0 = klein · 1 = nur der nächste Buchstabe groß · 2 = Feststellen
        self.gross_zeit = 0.0
        self.reihe, self.spalte = 0, 0                  # die mit dem Drehregler gewählte Taste
        self._pw = ""                                   # nur hier und im Verbindungs-Faden – nie protokolliert
        self.zeigen = False
        self.wartet = False
        self.meldung = ("", B.TX2)
        self.wahl = 0
        self.zeilen = []                                  # (für Tests: wie Liste)
        self.tasten_orte = {}                             # (reihe, spalte) → Rechteck (nach dem Zeichnen; für Tests)
        self.blase = None                                 # (Rechteck, Zeichen, Zeit): die zuletzt getippte Taste leuchtet kurz auf

    # ---- Zustand ----
    @property
    def laenge(self):
        return len(self._pw)

    def bereit(self):
        return 8 <= len(self._pw) <= PW_MAX and not self.wartet

    def reihen(self):
        return LAGEN[self.lage]

    def beschriftung(self, name):
        if len(name) == 1 and name.isalpha() and self.gross:
            return name.upper()
        return name

    def gewaehlt(self):
        r = self.reihen()
        self.reihe = max(0, min(len(r) - 1, self.reihe))
        self.spalte = max(0, min(len(r[self.reihe]) - 1, self.spalte))
        return r[self.reihe][self.spalte][0]

    # ---- Tippen ----
    def taste(self, name):
        """Eine Taste der Bildschirm-Tastatur auslösen (Finger, SEL oder Regler drücken)."""
        if name == "⌫":
            self.loeschen()
        elif name == "Verbinden":
            self.verbinden()
        elif name == "⇧":
            jetzt = time.monotonic()
            if self.gross == 1 and jetzt - self.gross_zeit < 0.6:
                self.gross = 2                            # schnell zweimal: Feststellen
            else:
                self.gross = 0 if self.gross else 1
            self.gross_zeit = jetzt
        elif name in ("123", "abc", "#+="):
            self.lage = name
            self.gewaehlt()
        else:
            self.zeichen_tippen(" " if name == "Leertaste" else self.beschriftung(name))

    def zeichen_tippen(self, c):
        if self.wartet:
            return
        if len(self._pw) >= PW_MAX:
            self.meldung = (f"Höchstens {PW_MAX} Zeichen", B.ROT)
            return
        self._pw += c
        self.meldung = ("", B.TX2)
        if self.gross == 1 and c.isalpha():
            self.gross = 0

    def anhaengen(self, i=None):
        """Die gewählte Taste tippen – oder (i) die i-te Zeichen-Taste der aktuellen Lage (für Tests und den Zufallstest)."""
        if i is None:
            self.taste(self.gewaehlt())
            return
        zeichen = [n for reihe in self.reihen() for n, _ in reihe if n not in SONDER]
        self.taste(zeichen[i % len(zeichen)])

    def schreiben(self, text):
        """Einen Text tippen, wie es ein Finger täte (Lage und ⇧ werden dabei umgeschaltet) – für Tests."""
        for c in text:
            for lage in ("abc", "123", "#+="):
                namen = [n for reihe in LAGEN[lage] for n, _ in reihe]
                if c == " " or c.lower() in namen or c in namen:
                    break
            if self.lage != lage:
                self.taste(lage)
            if c.isalpha() and c.isupper() and not self.gross:
                self.taste("⇧")
            elif c.isalpha() and c.islower() and self.gross:
                self.gross = 0
            self.taste("Leertaste" if c == " " else (c.lower() if c.isalpha() else c))

    def loeschen(self):
        if not self.wartet:
            self._pw = self._pw[:-1]

    def auge(self):
        self.zeigen = not self.zeigen

    def verbinden(self):
        if self.wartet:
            return
        if not 8 <= len(self._pw) <= PW_MAX:
            self.meldung = ("Das Passwort braucht 8 bis 63 Zeichen", B.ROT)
            return
        if self.app.dauertest_sperrt("WLAN"):
            return
        v = _verwalter(self.app)
        pw = self._pw
        if not v.verbinden(self.ssid, pw, self.sicherheit):
            _warten_und(self.app, lambda: v.verbinden(self.ssid, pw, self.sicherheit))
        self.wartet = True
        self.meldung = (f"verbindet mit „{self.ssid}“ …", B.GOLD)

    def zurueck(self):
        self._pw = ""
        liste_oeffnen(self.app, suchen=False)

    def _nachsehen(self):
        """Läuft eine Verbindung: Ergebnis abholen. Klappt es, zurück zur WLAN-Liste; sonst bleibt das Passwort zum Ändern."""
        spaeter_pruefen(self.app)
        if not self.wartet:
            return
        v = _verwalter(self.app)
        if v.beschaeftigt() or getattr(self.app, "netz_spaeter", None):
            return
        e = v.ergebnis
        self.wartet = False
        if e and e.get("ok") and e.get("ssid") == self.ssid:
            self._pw = ""
            if self.app.liste is self:
                self.app.liste = WlanListe(self.app)
        elif e and e.get("ssid") == self.ssid:
            self.meldung = (e["text"], B.ROT)
        else:
            self.meldung = ("Nicht verbunden – → drücken versucht es nochmal", B.ROT)

    # ---- Bedienung mit Tasten und Drehreglern (wie eine Liste, siehe steuerung.taste) ----
    def taste_weiter(self, d):
        """Drehregler 1: Taste für Taste durch die ganze Tastatur (am Reihenende in die nächste Reihe)."""
        alle = [(ri, si) for ri, reihe in enumerate(self.reihen()) for si in range(len(reihe))]
        self.gewaehlt()
        i = alle.index((self.reihe, self.spalte))
        self.reihe, self.spalte = alle[(i + d) % len(alle)]

    def reihe_weiter(self, d):
        """Drehregler 2 oder ▲/▼: eine Reihe hoch oder runter, ungefähr an derselben Stelle"""
        r = self.reihen()
        self.gewaehlt()
        mitte = sum(w for _, w in r[self.reihe][:self.spalte]) + r[self.reihe][self.spalte][1] / 2
        self.reihe = (self.reihe + (1 if d > 0 else -1)) % len(r)
        x = 0.0
        for si, (_, w) in enumerate(r[self.reihe]):
            if x + w > mitte or si == len(r[self.reihe]) - 1:
                self.spalte = si
                break
            x += w

    def nav(self, n):
        if n == "zurueck":
            self.zurueck()
        elif n == "ok":
            self.anhaengen()
        elif n == "links":
            self.loeschen()
        elif n == "rechts":
            self.verbinden()
        elif n in ("hoch", "runter"):
            self.reihe_weiter(-1 if n == "hoch" else 1)
        elif isinstance(n, tuple):
            d, nr = n[1], (n[2] if len(n) > 2 else 0)
            if nr == 0:
                self.taste_weiter(d)
            elif nr == 1:
                self.reihe_weiter(d)

    def druck(self, nr):
        """Drehregler gedrückt: 2 = Passwort zeigen/verbergen, die anderen = gewählte Taste tippen."""
        if nr == 1:
            self.auge()
        else:
            self.anhaengen()

    def rollen(self, d):
        return False                                      # ▲/▼ halten rollt hier nicht

    # ---- Bild ----
    def _tipp(self, name, r):
        self.blase = (r, self.beschriftung(name), time.monotonic())
        self.taste(name)

    def zeichnen(self, s):
        self._nachsehen()
        app = self.app
        x0, y0 = app.x0, app.y0
        dunkel = pygame.Surface((app.b, app.h), pygame.SRCALPHA)
        dunkel.fill((0, 0, 0, 200))
        s.blit(dunkel, (0, 0))
        rahmen = pygame.Rect(x0 + S(10), y0 + S(4), S(780), S(472))
        B.kasten(s, B.KARTE, rahmen, 10)
        B.kasten(s, B.LINIE, rahmen, 10, 2)
        app.zonen.neu(pygame.Rect(0, 0, app.b, app.h), tipp=lambda p: None)
        # oben: Netz, Passwort-Feld, Auge, Zurück
        B.text(s, f"Passwort für „{self.ssid}“", 14, (rahmen.x + S(14), rahmen.y + S(16)), B.GOLD, "links", fett=True, max_b=S(520))
        feld = pygame.Rect(rahmen.x + S(10), rahmen.y + S(30), S(560), S(46))
        B.kasten(s, B.KARTE2, feld, 8)
        B.kasten(s, B.GOLD if not self.wartet else B.LINIE, feld, 8, 2)
        if self._pw:
            sicht = self._pw if self.zeigen else "•" * len(self._pw)
            B.text(s, sicht + ("" if self.wartet else "▏"), 20, (feld.x + S(12), feld.centery), B.CHAMP, "links", max_b=feld.w - S(60))
        else:
            B.text(s, "Passwort tippen", 15, (feld.x + S(12), feld.centery), B.TX2, "links")
        B.text(s, f"{len(self._pw)}", 13, (feld.right - S(10), feld.centery), B.GOLD2 if 8 <= len(self._pw) else B.TX2, "rechts")
        ag = pygame.Rect(feld.right + S(8), feld.y, S(80), feld.h)
        B.kasten(s, B.misch(B.KARTE2, B.GOLD, 0.3) if self.zeigen else B.KARTE2, ag, 8)
        B.symbol(s, "auge" if self.zeigen else "auge_zu", ag.center, S(14), B.GOLD2 if self.zeigen else B.TX2)
        app.zonen.neu(ag, tipp=lambda p: self.auge())
        zu = pygame.Rect(ag.right + S(8), feld.y, rahmen.right - S(10) - ag.right - S(8), feld.h)
        B.kasten(s, B.misch(B.KARTE2, B.ROT, 0.18), zu, 8)
        B.text(s, "Zurück", 15, zu.center, B.CHAMP)
        app.zonen.neu(zu, tipp=lambda p: self.zurueck())
        # die Tastatur: vier Reihen, je 10 Einheiten breit
        einheit = (rahmen.w - S(20)) / 10.0
        hoehe, luecke = S(70), S(6)
        oben = rahmen.y + S(84)
        self.gewaehlt()
        self.tasten_orte = {}
        for ri, reihe in enumerate(self.reihen()):
            breite = sum(w for _, w in reihe)
            x = rahmen.x + S(10) + (10 - breite) * einheit / 2
            y = oben + ri * (hoehe + luecke)
            for si, (name, w) in enumerate(reihe):
                r = pygame.Rect(int(x) + luecke // 2, y, int(w * einheit) - luecke, hoehe)
                x += w * einheit
                self.tasten_orte[(ri, si)] = r
                gewaehlt = (ri, si) == (self.reihe, self.spalte)
                if name == "Verbinden":
                    ok = self.bereit()
                    grund, schrift = B.misch(B.KARTE2, B.GRUEN, 0.55 if ok else 0.12), B.CHAMP if ok else B.TX2
                    text, gr = ("verbindet …" if self.wartet else "✓ Verbinden"), 17
                elif name == "⌫":
                    grund, schrift, text, gr = B.misch(B.KARTE2, B.ORANGE, 0.25), B.ORANGE, "⌫", 22
                elif name == "⇧":
                    an = self.gross
                    grund, schrift, text, gr = B.misch(B.KARTE2, B.GOLD, 0.15 + 0.35 * an), B.GOLD2 if an else B.TX2, "⇧" + (" fest" if an == 2 else ""), 20
                elif name in ("123", "abc", "#+="):
                    grund, schrift, text, gr = B.misch(B.KARTE2, B.LINIE, 0.6), B.CHAMP, name, 16
                elif name == "Leertaste":
                    grund, schrift, text, gr = B.KARTE2, B.TX2, "Leertaste", 14
                else:
                    grund, schrift, text, gr = B.misch(B.KARTE2, B.CHAMP, 0.06), B.CHAMP, self.beschriftung(name), 22
                B.kasten(s, grund, r, 8)
                if gewaehlt:
                    B.kasten(s, B.GOLD2, r, 8, 2)
                B.text(s, text, gr, r.center, schrift, fett=name == "Verbinden" and self.bereit())
                app.zonen.neu(r, tipp=lambda p, n=name, r=r: self._tipp(n, r))
        # die zuletzt getippte Taste springt kurz hoch (wie am Handy)
        if self.blase and time.monotonic() - self.blase[2] < 0.35 and self.blase[1] not in SONDER:
            r, c, _ = self.blase
            b = pygame.Rect(0, 0, max(r.w, S(58)), S(62))
            b.midbottom = (r.centerx, r.y + S(8))
            B.kasten(s, B.misch(B.KARTE2, B.GOLD, 0.45), b, 10)
            B.text(s, "Leer" if c == " " else c, 26, b.center, B.CHAMP, fett=True)
        # unten: Meldung, Hinweis
        y = oben + 4 * (hoehe + luecke) + S(2)
        if self.meldung[0]:
            B.text(s, self.meldung[0], 13, (rahmen.x + S(14), y + S(10)), self.meldung[1], "links", max_b=S(750))
        else:
            B.text(s, f"Leichter: am Handy über die Fernbedienung ({fern_adresse(app)}{fern_pin(app)}) → WLAN · Regler 1 Taste · Regler 2 / ▲▼ Reihe · SEL tippt",
                   11, (rahmen.x + S(14), y + S(10)), B.TX2, "links", max_b=S(750))


Zeichenwahl = Tastatur                               # (alter Name bis 0.94)


# ---------------------------------------------------------------------------------------------------------
# Fernbedienung (Handy): Befehle laufen im Faden der Oberfläche (fern.ausfuehren)
# ---------------------------------------------------------------------------------------------------------
def vom_handy(app, c, b):
    v = _verwalter(app)
    if app.dauertest_laeuft():
        return
    if c == "wlan_suchen":
        v.suchen()
    elif c == "wlan_verbinden":
        ssid = b.get("v")
        pw = b.get("pw")
        if not isinstance(ssid, str) or not ssid or (pw is not None and not isinstance(pw, str)):
            return
        sich = next((n.get("sicherheit", "") for n in v.naehe if n["ssid"] == ssid), "")
        pw = pw if pw else None
        _warten_und(app, lambda: v.verbinden(ssid, pw, sich))
