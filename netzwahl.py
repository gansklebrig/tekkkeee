# -*- coding: utf-8 -*-
"""
Tekk-Maschine – WLAN am Gerät: die Zeile im Menü, die WLAN-Liste (eine Ebene tief) und die Passwort-Zeichenwahl.

Die Tekk-Maschine läuft im Vollbild statt der Zynthian-Oberfläche – darum kann man hier nach Netzen suchen und sich
verbinden. Alle Arbeit macht netz.Verwalter in einem Hintergrund-Faden; hier wird nur gezeichnet und angestoßen.

Passwort ohne Tastatur: Drehregler 1 wählt das Zeichen, Drehregler 2 (oder ▲/▼) den Zeichensatz, SEL oder Regler
drücken hängt es an, ← löscht, → verbindet. Alles auch per Touch. Leichter geht es am Handy über die Fernbedienung.
"""
import string
import time

import pygame

import bild as B
import netz
from bild import S

NEU_SCHAUEN = 15.0                  # so oft frischt die offene WLAN-Liste den Stand auf (Sekunden)
ERGEBNIS_SEK = 30.0                 # so lange steht das Ergebnis des letzten Verbindens oben in der Liste
SAETZE = [("a–z", string.ascii_lowercase), ("A–Z", string.ascii_uppercase), ("0–9", string.digits),
          ("Sonderzeichen", " " + string.punctuation)]
PW_MAX = 63


def _verwalter(app):
    v = getattr(app, "netz", None)
    if v is None:
        v = app.netz = netz.Verwalter(getattr(app, "protokoll", None))
    return v


def fern_adresse(app):
    ip = _verwalter(app).ip()
    return f"http://{ip}:{netz.FERN_PORT}" if ip else f"die IP-Adresse des Zynthian, Port {netz.FERN_PORT}"


# ---------------------------------------------------------------------------------------------------------
# Die Zeile im Menü
# ---------------------------------------------------------------------------------------------------------
def kurz_text(app):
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
    _verwalter(app).auffrischen()                                # leicht und im Hintergrund – der Wert stimmt gleich danach

    def malen(s, r, aktiv):
        w = _verwalter(app).stand.get("wlan") or {}
        B.wlan_balken(s, (r.x + S(24), r.centery), S(9), w.get("signal", 0) if w else 0, B.GRUEN if w else B.TX2)
        B.text(s, "WLAN und Netzwerk ▸", 16, (r.x + S(44), r.centery), B.CHAMP, "links", max_b=r.w * 0.42)
        B.text(s, kurz_text(app), 15, (r.right - S(14), r.centery), B.GOLD2 if w else B.TX2, "rechts", max_b=r.w * 0.5)
    return {"text": "WLAN und Netzwerk", "kennung": "wlan", "malen": malen, "ok": lambda: liste_oeffnen(app)}


def zum_menue(app):
    """BACK in der WLAN-Liste: zurück ins Menü, auf die WLAN-Zeile."""
    app.liste = None
    app.menue()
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
        v.suchen()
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
    app.liste = Zeichenwahl(app, n["ssid"], n.get("sicherheit", ""))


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
        z = []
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
                  "wert": (lambda: f"Handy: {ip}:{netz.FERN_PORT}") if ip else None, "kennung": "ip",
                  "ok": lambda: app.melde(f"Fernbedienung am Handy: {fern_adresse(app)} (zynthian.local geht am Handy oft nicht)", 6)})
        e = v.ergebnis
        if v.arbeit == "verbindet":
            z.append({"text": f"verbindet mit „{v.ziel}“ …", "farbe": B.GOLD, "kennung": "ergebnis"})
        elif e and time.monotonic() - e["zeit"] < ERGEBNIS_SEK:
            neu_pw = e.get("grund") == "passwort"
            z.append({"text": e["text"] + (" – antippen: neues Passwort" if neu_pw else ""), "farbe": B.GRUEN if e["ok"] else B.ROT, "kennung": "ergebnis",
                      "ok": (lambda ssid=e["ssid"]: setattr(app, "liste", Zeichenwahl(app, ssid, ""))) if neu_pw else None})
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
            v.auffrischen()
        if v.nr != self._nr:
            self._bauen()
        super().zeichnen(s)


# ---------------------------------------------------------------------------------------------------------
# Passwort-Zeichenwahl – ohne Tastatur
# ---------------------------------------------------------------------------------------------------------
class Zeichenwahl:
    """Drehregler 1 = Zeichen · Drehregler 2 oder ▲/▼ = Zeichensatz · SEL/Regler drücken = anhängen · ← = löschen ·
    → = verbinden · Regler 2 drücken = Passwort zeigen/verbergen · BACK = zurück zur WLAN-Liste. Alles auch per Touch."""

    karten_art = "zeichen"
    SPALTEN = 13

    def __init__(self, app, ssid, sicherheit=""):
        self.app, self.ssid, self.sicherheit = app, ssid, sicherheit
        self.satz, self.zeichen = 0, 0
        self._pw = ""                                   # nur hier und im Verbindungs-Faden – nie protokolliert
        self.zeigen = False
        self.wartet = False
        self.meldung = ("", B.TX2)
        self.wahl = 0
        self.zeilen = []                                  # (für Tests: wie Liste)

    # ---- Zustand ----
    @property
    def laenge(self):
        return len(self._pw)

    def bereit(self):
        return 8 <= len(self._pw) <= PW_MAX and not self.wartet

    def _vorrat(self):
        return SAETZE[self.satz][1]

    def satz_weiter(self, d):
        self.satz = (self.satz + (1 if d > 0 else -1)) % len(SAETZE)
        self.zeichen = min(self.zeichen, len(self._vorrat()) - 1)

    def zeichen_weiter(self, d):
        self.zeichen = (self.zeichen + d) % len(self._vorrat())

    def anhaengen(self, i=None):
        if self.wartet:
            return
        if i is not None:
            self.zeichen = i
        if len(self._pw) >= PW_MAX:
            self.meldung = (f"Höchstens {PW_MAX} Zeichen", B.ROT)
            return
        self._pw += self._vorrat()[self.zeichen]
        self.meldung = ("", B.TX2)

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

    # ---- Bedienung (wie eine Liste, siehe steuerung.taste) ----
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
            self.satz_weiter(-1 if n == "hoch" else 1)
        elif isinstance(n, tuple):
            d, nr = n[1], (n[2] if len(n) > 2 else 0)
            if nr == 0:
                self.zeichen_weiter(d)
            elif nr == 1:
                self.satz_weiter(d)

    def druck(self, nr):
        """Drehregler gedrückt: 1 = Zeichen anhängen, 2 = Passwort zeigen/verbergen, 3/4 = anhängen."""
        if nr == 1:
            self.auge()
        else:
            self.anhaengen()

    def rollen(self, d):
        return False                                      # ▲/▼ halten rollt hier nicht

    # ---- Bild ----
    def zeichnen(self, s):
        self._nachsehen()
        app = self.app
        x0, y0 = app.x0, app.y0
        dunkel = pygame.Surface((app.b, app.h), pygame.SRCALPHA)
        dunkel.fill((0, 0, 0, 200))
        s.blit(dunkel, (0, 0))
        rahmen = pygame.Rect(x0 + S(20), y0 + S(6), S(760), S(468))
        B.kasten(s, B.KARTE, rahmen, 10)
        B.kasten(s, B.LINIE, rahmen, 10, 2)
        app.zonen.neu(pygame.Rect(0, 0, app.b, app.h), tipp=lambda p: None)
        B.text(s, f"Passwort für „{self.ssid}“", 19, (rahmen.x + S(16), rahmen.y + S(22)), B.GOLD, "links", fett=True, max_b=S(560))
        zu = pygame.Rect(rahmen.right - S(118), rahmen.y + S(6), S(110), S(34))
        B.kasten(s, B.KARTE2, zu, 8)
        B.text(s, "Zurück", 15, zu.center, B.CHAMP)
        app.zonen.neu(zu, tipp=lambda p: self.zurueck())
        # Passwort-Feld, Auge, Löschen
        feld = pygame.Rect(rahmen.x + S(14), rahmen.y + S(46), S(520), S(48))
        B.kasten(s, B.KARTE2, feld, 8)
        B.kasten(s, B.GOLD if not self.wartet else B.LINIE, feld, 8, 2)
        if self._pw:
            sicht = self._pw if self.zeigen else "•" * len(self._pw)
            B.text(s, sicht + ("" if self.wartet else "▏"), 20, (feld.x + S(12), feld.centery), B.CHAMP, "links", max_b=feld.w - S(70))
        else:
            B.text(s, "noch leer – Zeichen wählen", 15, (feld.x + S(12), feld.centery), B.TX2, "links")
        B.text(s, f"{len(self._pw)}", 13, (feld.right - S(10), feld.centery), B.GOLD2 if 8 <= len(self._pw) else B.TX2, "rechts")
        ag = pygame.Rect(feld.right + S(8), feld.y, S(64), feld.h)
        B.kasten(s, B.misch(B.KARTE2, B.GOLD, 0.3) if self.zeigen else B.KARTE2, ag, 8)
        B.symbol(s, "auge" if self.zeigen else "auge_zu", ag.center, S(14), B.GOLD2 if self.zeigen else B.TX2)
        app.zonen.neu(ag, tipp=lambda p: self.auge())
        lo = pygame.Rect(ag.right + S(8), feld.y, rahmen.right - S(14) - ag.right - S(8), feld.h)
        B.kasten(s, B.misch(B.KARTE2, B.ORANGE, 0.25), lo, 8)
        B.text(s, "← löschen", 15, lo.center, B.ORANGE)
        app.zonen.neu(lo, tipp=lambda p: self.loeschen())
        # Zeichensätze
        tb = (rahmen.w - S(28) - S(6) * 3) // 4
        for i, (name, _) in enumerate(SAETZE):
            r = pygame.Rect(rahmen.x + S(14) + i * (tb + S(6)), rahmen.y + S(102), tb, S(34))
            an = i == self.satz
            B.kasten(s, B.misch(B.KARTE2, B.GOLD, 0.5) if an else B.KARTE2, r, 7)
            B.text(s, name, 14, r.center, B.CHAMP if an else B.TX2, fett=an)
            app.zonen.neu(r, tipp=lambda p, i=i: (setattr(self, "satz", i), setattr(self, "zeichen", min(self.zeichen, len(SAETZE[i][1]) - 1))))
        # Zeichen-Raster
        vorrat = self._vorrat()
        zb = (rahmen.w - S(28)) / self.SPALTEN
        zh = S(44)
        for i, c in enumerate(vorrat):
            r = pygame.Rect(int(rahmen.x + S(14) + (i % self.SPALTEN) * zb), rahmen.y + S(144) + (i // self.SPALTEN) * zh, int(zb) - S(4), zh - S(4))
            an = i == self.zeichen
            B.kasten(s, B.misch(B.KARTE2, B.GOLD, 0.35) if an else B.KARTE2, r, 6)
            if an:
                B.kasten(s, B.GOLD2, r, 6, 2)
            B.text(s, "Leer" if c == " " else c, 13 if c == " " else 20, r.center, B.GOLD2 if an else B.CHAMP)
            app.zonen.neu(r, tipp=lambda p, i=i: self.anhaengen(i))
        # unten: Hinweis, Meldung, Verbinden
        y = rahmen.y + S(144) + 3 * zh + S(6)
        B.text(s, f"Leichter: am Handy über die Fernbedienung ({fern_adresse(app)}) → WLAN", 13, (rahmen.x + S(16), y + S(10)), B.GOLD2, "links", max_b=S(720))
        B.text(s, "geht, wenn das Handy schon im selben Netz ist oder im Hotspot des Zynthian", 11, (rahmen.x + S(16), y + S(28)), B.TX2, "links", max_b=S(720))
        B.text(s, "Regler 1 Zeichen · Regler 2 / ▲▼ Zeichensatz · SEL anhängen · ← löschen · → verbinden", 11,
               (rahmen.x + S(16), rahmen.bottom - S(56)), B.TX2, "links", max_b=S(500))
        if self.meldung[0]:
            B.text(s, self.meldung[0], 14, (rahmen.x + S(16), rahmen.bottom - S(28)), self.meldung[1], "links", max_b=S(500))
        vb = pygame.Rect(rahmen.right - S(214), rahmen.bottom - S(62), S(200), S(52))
        ok = self.bereit()
        B.kasten(s, B.misch(B.KARTE2, B.GRUEN, 0.55 if ok else 0.12), vb, 10)
        B.text(s, "verbindet …" if self.wartet else "✓ Verbinden", 18, vb.center, B.CHAMP if ok else B.TX2, fett=ok)
        app.zonen.neu(vb, tipp=lambda p: self.verbinden())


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
