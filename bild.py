# -*- coding: utf-8 -*-
"""
Tekk-Maschine – Zeichen-Werkzeug: Farben (warm, ohne Blau – wie Mischpult und Bard Hero), Schrift, Knöpfe, Symbole,
Berührungs-Zonen und die Listen-Ansicht für Menü und Einstellungen.
"""
import math

import pygame

BG = (11, 9, 8)
KARTE = (24, 19, 15)
KARTE2 = (34, 27, 21)
LINIE = (58, 46, 36)
GOLD = (232, 176, 74)
GOLD2 = (255, 217, 138)
CHAMP = (243, 233, 216)
TX2 = (166, 154, 138)
GLUT = (242, 163, 58)
ROT = (229, 72, 77)
GRUEN = (61, 214, 140)
GELB = (245, 217, 10)
VIOLETT = (176, 74, 208)
ORANGE = (255, 144, 0)
ROSA = (255, 96, 150)
# eine Farbe je Spur: Kick, Snare, Hat, Offen, Bass, Acid, Stab, FX
SPUR_FARBEN = [ROT, ORANGE, GELB, GOLD2, GRUEN, (150, 225, 70), VIOLETT, ROSA]
FONT_NAMEN = "audiowide,rajdhani,exo2,dejavusans,freesans,sans"

_fonts = {}
_cache = {}
U = 1.0                                   # Maßstab: 1.0 = 800×480


def massstab(breite, hoehe):
    global U
    U = min(breite / 800.0, hoehe / 480.0)
    _fonts.clear()
    _cache.clear()
    return U


def S(x):
    return int(round(x * U))


def R(x, y, w, h):
    return pygame.Rect(S(x), S(y), S(w), S(h))


def misch(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def schrift(groesse, fett=False):
    key = (int(groesse), fett)
    if key not in _fonts:
        try:
            _fonts[key] = pygame.font.SysFont(FONT_NAMEN, max(8, int(groesse * U)), bold=fett)
        except Exception:
            _fonts[key] = pygame.font.Font(None, max(8, int(groesse * U * 1.3)))
    return _fonts[key]


def text(ziel, s, groesse, pos, farbe=CHAMP, anker="mitte", fett=False, max_b=None):
    """pos in Bildpunkten (schon skaliert). Passt der Text nicht in max_b, wird er erst etwas kleiner (bis drei Viertel, nie unter
    Größe 8) und nur dann mit … gekürzt (ab 1.99 – vorher hieß es „App Füh…“, obwohl eine Stufe kleiner alles hingepasst hätte)."""
    s = str(s)
    key = (s, int(groesse), farbe, fett, max_b)
    t = _cache.get(key)
    if t is None:
        f = schrift(groesse, fett)
        if max_b:
            g = int(groesse)
            while f.size(s)[0] > max_b and g > max(8, int(groesse * 0.75)):
                g -= 1
                f = schrift(g, fett)
            while len(s) > 1 and f.size(s)[0] > max_b:
                s = s[:-2] + "…"
        t = f.render(s, True, farbe)
        if len(_cache) > 900:
            _cache.clear()
        _cache[key] = t
    r = t.get_rect()
    setattr(r, {"mitte": "center", "links": "midleft", "rechts": "midright", "oben": "midtop", "obenlinks": "topleft"}[anker],
            (int(pos[0]), int(pos[1])))
    ziel.blit(t, r)
    return r


def umbrechen(s, groesse, breite, zeilen=3):
    """Text in höchstens `zeilen` Zeilen brechen → Liste. Was dann noch übersteht, kürzt `text` mit … in der letzten Zeile."""
    f = schrift(groesse)
    erg, zeile = [], ""
    worte = str(s).split()
    for i, w in enumerate(worte):
        neu = (zeile + " " + w).strip()
        if zeile and f.size(neu)[0] > breite:
            erg.append(zeile)
            if len(erg) == zeilen - 1:
                return erg + [" ".join(worte[i:])]
            zeile = w
        else:
            zeile = neu
    return erg + ([zeile] if zeile else [])


def kasten(ziel, farbe, rect, radius=6, rand=0):
    pygame.draw.rect(ziel, farbe, rect, rand, border_radius=S(radius))


def symbol(ziel, art, mitte, r, farbe):
    """einfache Zeichen ohne Schrift: play, stop, rec, punkte, wuerfel, pfeil_l, pfeil_r, haken"""
    x, y = mitte
    if art == "play":
        pygame.draw.polygon(ziel, farbe, [(x - r * 0.7, y - r), (x - r * 0.7, y + r), (x + r, y)])
    elif art == "stop":
        pygame.draw.rect(ziel, farbe, (x - r * 0.8, y - r * 0.8, r * 1.6, r * 1.6), border_radius=max(1, int(r * 0.15)))
    elif art == "rec":
        pygame.draw.circle(ziel, farbe, (int(x), int(y)), int(r * 0.85))
    elif art == "punkte":
        for dx in (-1, 0, 1):
            pygame.draw.circle(ziel, farbe, (int(x + dx * r * 0.8), int(y)), max(2, int(r * 0.22)))
    elif art == "wuerfel":
        pygame.draw.rect(ziel, farbe, (x - r, y - r, 2 * r, 2 * r), max(2, int(r * 0.18)), border_radius=max(2, int(r * 0.3)))
        for dx, dy in ((-0.45, -0.45), (0.45, 0.45), (0, 0), (-0.45, 0.45), (0.45, -0.45)):
            pygame.draw.circle(ziel, farbe, (int(x + dx * r), int(y + dy * r)), max(1, int(r * 0.16)))
    elif art == "pfeil_l":
        pygame.draw.polygon(ziel, farbe, [(x + r * 0.5, y - r), (x + r * 0.5, y + r), (x - r * 0.7, y)])
    elif art == "pfeil_r":
        pygame.draw.polygon(ziel, farbe, [(x - r * 0.5, y - r), (x - r * 0.5, y + r), (x + r * 0.7, y)])
    elif art == "schloss":
        pygame.draw.rect(ziel, farbe, (x - r * 0.7, y - r * 0.1, r * 1.4, r * 1.1), border_radius=max(1, int(r * 0.2)))
        pygame.draw.arc(ziel, farbe, (x - r * 0.45, y - r * 0.95, r * 0.9, r * 1.4), 0, 3.15, max(1, int(r * 0.22)))
    elif art == "auge":
        pygame.draw.ellipse(ziel, farbe, (x - r, y - r * 0.55, 2 * r, r * 1.1), max(1, int(r * 0.16)))
        pygame.draw.circle(ziel, farbe, (int(x), int(y)), max(2, int(r * 0.32)))
    elif art == "auge_zu":
        symbol(ziel, "auge", mitte, r, farbe)
        pygame.draw.line(ziel, farbe, (x - r, y + r * 0.8), (x + r, y - r * 0.8), max(2, int(r * 0.2)))
    elif art == "kopfhoerer":                                   # Bluetooth (die Schrift hat kein 🎧)
        d = max(2, int(r * 0.2))
        pygame.draw.arc(ziel, farbe, (x - r * 0.9, y - r, r * 1.8, r * 1.8), 0, 3.15, d)
        pygame.draw.rect(ziel, farbe, (x - r, y - r * 0.05, r * 0.5, r * 0.95), border_radius=max(1, int(r * 0.2)))
        pygame.draw.rect(ziel, farbe, (x + r * 0.5, y - r * 0.05, r * 0.5, r * 0.95), border_radius=max(1, int(r * 0.2)))
    elif art == "ordner":                                       # Projekt
        d = max(2, int(r * 0.18))
        pygame.draw.rect(ziel, farbe, (x - r, y - r * 0.55, 2 * r, r * 1.5), d, border_radius=max(2, int(r * 0.22)))
        pygame.draw.line(ziel, farbe, (x - r, y - r * 0.5), (x - r * 0.1, y - r * 0.5), d)
        pygame.draw.line(ziel, farbe, (x - r * 0.1, y - r * 0.5), (x + r * 0.15, y - r * 0.9), d)
    elif art == "note":                                         # Lied
        d = max(2, int(r * 0.2))
        pygame.draw.circle(ziel, farbe, (int(x - r * 0.35), int(y + r * 0.55)), max(2, int(r * 0.42)))
        pygame.draw.line(ziel, farbe, (x + r * 0.05, y + r * 0.55), (x + r * 0.05, y - r * 0.85), d)
        pygame.draw.line(ziel, farbe, (x + r * 0.05, y - r * 0.85), (x + r * 0.8, y - r * 0.55), d)
    elif art == "regler":                                       # Klang (zwei Schieber)
        d = max(2, int(r * 0.18))
        for i, hoch in ((-1, 0.35), (1, -0.25)):
            px = x + i * r * 0.5
            pygame.draw.line(ziel, farbe, (px, y - r * 0.9), (px, y + r * 0.9), d)
            pygame.draw.rect(ziel, farbe, (px - r * 0.34, y + hoch * r - r * 0.17, r * 0.68, r * 0.34),
                             border_radius=max(1, int(r * 0.12)))
    elif art == "hand":                                         # Mitspielen
        d = max(2, int(r * 0.18))
        pygame.draw.rect(ziel, farbe, (x - r * 0.75, y - r * 0.1, r * 1.5, r * 1.0), d, border_radius=max(2, int(r * 0.3)))
        for i in (-1, 0, 1):
            pygame.draw.line(ziel, farbe, (x + i * r * 0.45, y - r * 0.1), (x + i * r * 0.45, y - r * 0.95), d)
    elif art == "metronom":                                     # Takt und MIDI
        d = max(2, int(r * 0.18))
        pygame.draw.polygon(ziel, farbe, [(x - r * 0.8, y + r * 0.9), (x + r * 0.8, y + r * 0.9),
                                          (x + r * 0.32, y - r * 0.9), (x - r * 0.32, y - r * 0.9)], d)
        pygame.draw.line(ziel, farbe, (x - r * 0.1, y + r * 0.75), (x + r * 0.55, y - r * 0.5), d)
    elif art == "buehne":                                       # Bühne (Scheinwerfer-Kegel)
        d = max(2, int(r * 0.18))
        pygame.draw.polygon(ziel, farbe, [(x - r * 0.25, y - r * 0.9), (x + r * 0.25, y - r * 0.9),
                                          (x + r * 0.95, y + r * 0.9), (x - r * 0.95, y + r * 0.9)], d)
        pygame.draw.line(ziel, farbe, (x - r * 0.55, y + r * 0.2), (x + r * 0.55, y + r * 0.2), max(1, int(r * 0.12)))
    elif art == "tausch":                                       # Andere Programme
        d = max(2, int(r * 0.18))
        pygame.draw.line(ziel, farbe, (x - r * 0.85, y - r * 0.4), (x + r * 0.6, y - r * 0.4), d)
        pygame.draw.polygon(ziel, farbe, [(x + r * 0.35, y - r * 0.8), (x + r * 0.35, y), (x + r * 0.95, y - r * 0.4)])
        pygame.draw.line(ziel, farbe, (x + r * 0.85, y + r * 0.45), (x - r * 0.6, y + r * 0.45), d)
        pygame.draw.polygon(ziel, farbe, [(x - r * 0.35, y + r * 0.05), (x - r * 0.35, y + r * 0.85), (x - r * 0.95, y + r * 0.45)])
    elif art == "lupe":
        d = max(2, int(r * 0.22))
        pygame.draw.circle(ziel, farbe, (int(x - r * 0.2), int(y - r * 0.2)), int(r * 0.6), d)
        pygame.draw.line(ziel, farbe, (x + r * 0.22, y + r * 0.22), (x + r * 0.9, y + r * 0.9), d + 1)
    elif art == "zahnrad":
        for i in range(8):
            w = i * math.pi / 4
            pygame.draw.line(ziel, farbe, (x + math.cos(w) * r * 0.5, y + math.sin(w) * r * 0.5), (x + math.cos(w) * r, y + math.sin(w) * r), max(2, int(r * 0.3)))
        pygame.draw.circle(ziel, farbe, (int(x), int(y)), int(r * 0.62), max(2, int(r * 0.25)))
    elif art == "kreuz":
        d = max(2, int(r * 0.22))
        pygame.draw.line(ziel, farbe, (x - r * 0.7, y - r * 0.7), (x + r * 0.7, y + r * 0.7), d)
        pygame.draw.line(ziel, farbe, (x - r * 0.7, y + r * 0.7), (x + r * 0.7, y - r * 0.7), d)


def wlan_balken(ziel, mitte, r, staerke, farbe, aus=LINIE):
    """Vier Signal-Balken (0–100 %); leere Balken in der matten Farbe."""
    x, y = mitte
    n = 0 if staerke <= 0 else (1 if staerke < 30 else (2 if staerke < 55 else (3 if staerke < 75 else 4)))
    b = max(2, int(r * 0.38))
    for i in range(4):
        h = r * (0.5 + 0.5 * i)
        pygame.draw.rect(ziel, farbe if i < n else aus, (int(x - r + i * (b + max(1, b // 2))), int(y + r - h), b, int(h)), border_radius=1)


class Zonen:
    """Berührungs-Flächen, die beim Zeichnen angemeldet werden (die zuletzt gezeichnete liegt oben).
    Jeder Finger (und die Maus) hält seine eigene Fläche – so gehen zwei Tasten oder Taste + Regler gleichzeitig."""

    def __init__(self):
        self.liste = []
        self.finger = {}                  # Finger-Kennung → [Fläche, Startpunkt, bewegt]

    @property
    def aktiv(self):
        """irgendeine gerade gehaltene Fläche (oder None)"""
        return next((f[0] for f in self.finger.values()), None)

    @aktiv.setter
    def aktiv(self, wert):
        if wert is None:
            self.finger.clear()

    @property
    def start(self):
        return next((f[1] for f in self.finger.values()), (0, 0))

    @property
    def bewegt(self):
        return any(f[2] for f in self.finger.values())

    def leeren(self):
        self.liste = []

    def neu(self, rect, down=None, drag=None, up=None, tipp=None):
        self.liste.append((pygame.Rect(rect), down, drag, up, tipp))

    def druck(self, pos, f="maus"):
        self.finger.pop(f, None)
        if len(self.finger) >= 10:
            self.finger.clear()                                 # verlorene Finger (Loslassen nie angekommen) nicht ewig mitschleppen
        for z in reversed(self.liste):
            if z[0].collidepoint(pos):
                self.finger[f] = [z, pos, False]
                if z[1]:
                    z[1](pos)
                return True
        return False

    def zieh(self, pos, f="maus"):
        e = self.finger.get(f)
        if e:
            if abs(pos[0] - e[1][0]) + abs(pos[1] - e[1][1]) > S(10):
                e[2] = True
            if e[0][2]:
                e[0][2](pos)

    def los(self, pos, f="maus"):
        e = self.finger.pop(f, None)
        if e:
            z = e[0]
            if z[3]:
                z[3](pos)
            if z[4] and not e[2]:
                z[4](pos)


class Liste:
    """Eine Liste über dem Bild: Menü, Einstellungen, Auswahl. Keine Verschachtelung – alles in einer Ebene.

    Zeile = dict(text, wert=fn→str, ok=fn, dreh=fn(±1), kopf=True, hinweis=str, farbe, groesse=Schriftgröße,
                 malen=fn(ziel, rect, aktiv) – zeichnet den Inhalt der Zeile selbst (z. B. WLAN-Balken))
    vorher=fn: BACK und „Zurück“ gehen dorthin (eine Ebene höher) statt die Liste zu schließen."""

    H = 42
    KOPF_H = 0
    menue_regler = (0,)                                     # nur Regler 1 gehört dem Menü – die übrigen wirken wie auf der Seite (steuerung.menue_regler)                                              # Höhe eines eigenen Kopfbereichs über den Zeilen (z. B. Wellenbild im Schnitt)

    def kopf_malen(self, s, rect):
        """eigener Kopfbereich (nur, wenn KOPF_H > 0)"""

    def __init__(self, app, titel, zeilen, wahl=None, bleibt=False, spalten=1, vorher=None):
        self.app, self.titel, self.zeilen, self.bleibt, self.vorher = app, titel, zeilen, bleibt, vorher
        self.spalten = max(1, int(spalten))                 # 2 = kurze Auswahl in zwei Spalten, damit alles auf eine Seite passt
        self.wahl = wahl if wahl is not None else next((i for i, z in enumerate(zeilen) if not z.get("kopf")), 0)
        self.oben = 0
        self.zieh_y = None

    def _sichtbar(self):
        return max(3, int((self.app.h - S(56 + 12 + self.KOPF_H)) // S(self.H)))

    def nav(self, n):
        z = self.zeilen[self.wahl] if self.zeilen else {}
        if n in ("hoch", "runter"):
            d = -1 if n == "hoch" else 1
            i = self.wahl
            for _ in range(len(self.zeilen)):
                i = (i + d) % len(self.zeilen)
                if not self.zeilen[i].get("kopf"):
                    break
            self.wahl = i
        elif n in ("links", "rechts") and z.get("dreh"):
            z["dreh"](-1 if n == "links" else 1)
        elif n in ("links", "rechts") and self.spalten > 1 and self.zeilen:
            je = -(-len(self.zeilen) // self.spalten)        # Zeilen je Spalte: links/rechts springt in die Nachbar-Spalte
            i = self.wahl + (-je if n == "links" else je)
            if 0 <= i < len(self.zeilen):
                self.wahl = i
        elif n == "ok":
            if z.get("halten"):
                pass                                         # Aufnahme: nur nach 5 s Halten (SEL/Antippen halten, steuerung)
            elif z.get("ok"):
                z["ok"]()
            elif z.get("dreh"):
                z["dreh"](1)
        elif n == "zurueck":
            self.zurueck()
        elif isinstance(n, tuple):
            if z.get("dreh"):
                z["dreh"](n[1])
            else:
                for _ in range(abs(n[1])):
                    self.nav("runter" if n[1] > 0 else "hoch")

    def zurueck(self):
        if self.vorher:
            self.vorher()
        else:
            self.app.liste = None

    def rollen(self, d):
        """Beim Schnellrollen (▲/▼ gehalten): einen Eintrag weiter, Überschriften überspringen, nie über den Rand.
        False = am Ende, die Wahl bleibt stehen."""
        i = self.wahl + d
        while 0 <= i < len(self.zeilen):
            if not self.zeilen[i].get("kopf"):
                self.wahl = i
                return True
            i += d
        return False

    def zeichnen(self, s):
        app = self.app
        dunkel = pygame.Surface((app.b, app.h), pygame.SRCALPHA)
        dunkel.fill((0, 0, 0, 190))
        s.blit(dunkel, (0, 0))
        rahmen = pygame.Rect(S(40), S(8), app.b - S(80), app.h - S(16))
        kasten(s, KARTE, rahmen, 10)
        kasten(s, LINIE, rahmen, 10, 2)
        text(s, self.titel, 20, (rahmen.x + S(18), rahmen.y + S(24)), GOLD, "links", fett=True)
        zu = pygame.Rect(rahmen.right - S(120), rahmen.y + S(6), S(112), S(36))
        kasten(s, KARTE2, zu, 8)
        text(s, "Zurück", 15, zu.center, CHAMP)
        app.zonen.neu(pygame.Rect(0, 0, app.b, app.h), tipp=lambda p: None)
        app.zonen.neu(zu, tipp=lambda p: self.zurueck())
        if self.spalten > 1:
            return self._spalten_zeichnen(s, rahmen)
        n = self._sichtbar()
        if self.wahl < self.oben:
            self.oben = self.wahl
        if self.wahl >= self.oben + n:
            self.oben = self.wahl - n + 1
        self.oben = max(0, min(self.oben, max(0, len(self.zeilen) - n)))
        y = rahmen.y + S(50)
        if self.KOPF_H:
            self.kopf_malen(s, pygame.Rect(rahmen.x + S(10), y, rahmen.w - S(20), S(self.KOPF_H - 6)))
            y += S(self.KOPF_H)

        def ziehen(p):
            if self.zieh_y is not None and abs(p[1] - self.zieh_y) > S(self.H):
                d = -1 if p[1] > self.zieh_y else 1
                self.oben = max(0, min(self.oben + d, max(0, len(self.zeilen) - n)))
                self.wahl = max(self.oben, min(self.wahl, self.oben + n - 1))
                self.zieh_y = p[1]
        for i in range(self.oben, min(len(self.zeilen), self.oben + n)):
            z = self.zeilen[i]
            r = pygame.Rect(rahmen.x + S(10), y, rahmen.w - S(20), S(self.H - 4))
            y += S(self.H)
            if z.get("kopf"):
                text(s, z["text"], 13, (r.x + S(6), r.centery + S(6)), TX2, "links")
                pygame.draw.line(s, LINIE, (r.x + S(6), r.bottom - 1), (r.right - S(6), r.bottom - 1))
                continue
            aktiv = i == self.wahl
            kasten(s, KARTE2 if not aktiv else misch(KARTE2, GOLD, 0.28), r, 7)
            if aktiv:
                kasten(s, GOLD, r, 7, 2)
            if z.get("malen"):
                z["malen"](s, r, aktiv)
            else:
                text(s, z["text"], z.get("groesse", 16), (r.x + S(14), r.centery), z.get("farbe", CHAMP), "links", max_b=r.w * 0.6)
            if z.get("wert") and not z.get("malen"):
                w = z["wert"]()
                if z.get("dreh"):
                    symbol(s, "pfeil_l", (r.right - S(206), r.centery), S(7), TX2)
                    symbol(s, "pfeil_r", (r.right - S(16), r.centery), S(7), TX2)
                    text(s, w, 16, (r.right - S(111), r.centery), GOLD2, max_b=S(170))
                else:
                    text(s, w, 15, (r.right - S(14), r.centery), TX2, "rechts", max_b=r.w * 0.45)

            if z.get("halten"):                              # Aufnahme starten/stoppen: 5 s antippen und halten
                import steuerung as ST
                f = ST.halte_fortschritt(app, r)
                rh = getattr(app, "rec_halt", None)
                if f is None and rh is not None and rh.get("liste") is self and i == self.wahl:   # SEL / Regler gehalten
                    f = max(0.0, min(1.0, float(rh["k"].fortschritt())))
                if f is not None:
                    bar = pygame.Rect(r.x + S(8), r.bottom - S(6), r.w - S(16), S(4))
                    kasten(s, KARTE, bar, 2)
                    kasten(s, ROT, pygame.Rect(bar.x, bar.y, max(S(2), int(bar.w * f)), bar.h), 2)
                hz = ST.halte_zone(app, r, z["halten"], nachher=z.get("nachher"), liste=self,
                                   vorher_down=lambda p, i=i: (setattr(self, "zieh_y", p[1]), setattr(self, "wahl", i)), vorher_drag=ziehen)
                app.zonen.neu(r, **hz)
                continue

            def tipp(p, i=i, z=z, r=r):
                self.wahl = i
                if z.get("dreh") and p[0] > r.right - S(230):
                    z["dreh"](-1 if p[0] < r.right - S(111) else 1)
                elif z.get("ok"):
                    z["ok"]()
                elif z.get("dreh"):
                    z["dreh"](1)
            app.zonen.neu(r, down=lambda p: setattr(self, "zieh_y", p[1]), drag=ziehen, tipp=tipp)
        if len(self.zeilen) > n:
            hh = rahmen.h - S(60)
            pygame.draw.rect(s, LINIE, (rahmen.right - S(7), rahmen.y + S(50) + hh * self.oben // len(self.zeilen), S(4),
                                        max(S(20), hh * n // len(self.zeilen))), border_radius=2)

    def _spalten_zeichnen(self, s, rahmen):
        """Alles auf einer Seite: die Einträge laufen spaltenweise von oben nach unten (nichts blättert)."""
        app = self.app
        je = max(1, -(-len(self.zeilen) // self.spalten))
        oben = rahmen.y + S(50)
        if self.KOPF_H:                                          # eigener Kopfbereich über den Spalten (z. B. der Eingangs-Streifen im Menü)
            self.kopf_malen(s, pygame.Rect(rahmen.x + S(10), oben, rahmen.w - S(20), S(self.KOPF_H - 6)))
            oben += S(self.KOPF_H)
        zh = min(S(self.H), (rahmen.bottom - S(8) - oben) // je)
        sb = (rahmen.w - S(20) - S(8) * (self.spalten - 1)) // self.spalten
        for i, z in enumerate(self.zeilen):
            r = pygame.Rect(rahmen.x + S(10) + (i // je) * (sb + S(8)), oben + (i % je) * zh, sb, zh - S(4))
            aktiv = i == self.wahl
            kasten(s, KARTE2 if not aktiv else misch(KARTE2, GOLD, 0.28), r, 7)
            if aktiv:
                kasten(s, GOLD, r, 7, 2)
            if z.get("malen"):                                           # Zeile malt sich selbst (z. B. die Menü-Kacheln)
                z["malen"](s, r, aktiv)
                self._spalten_zone(r, i, z)
                continue
            w = z["wert"]() if z.get("wert") else ""
            gr = 16 if zh >= S(30) else (13 if zh >= S(22) else 11)      # viele Einträge: kleinere Schrift, damit nichts überlappt
            text(s, z["text"], gr, (r.x + S(12 if gr > 11 else 6), r.centery), z.get("farbe", CHAMP), "links", max_b=r.w * (0.6 if w else 0.92))
            if w:
                text(s, w, 12, (r.right - S(10), r.centery), TX2, "rechts", max_b=r.w * 0.36)

            if z.get("halten"):
                import steuerung as ST
                app.zonen.neu(r, **ST.halte_zone(app, r, z["halten"], nachher=z.get("nachher"), liste=self,
                                                 vorher_down=lambda p, i=i: setattr(self, "wahl", i)))
                continue

            self._spalten_zone(r, i, z)

    def _spalten_zone(self, r, i, z):
        """Antippen in einer Spalten-Liste: erst die Wahl setzen, dann tun, was die Zeile vorsieht."""
        def tipp(p, i=i, z=z):
            self.wahl = i
            if z.get("ok"):
                z["ok"]()
            elif z.get("dreh"):
                z["dreh"](1)
        self.app.zonen.neu(r, tipp=tipp)


class Regal:
    """Klänge durchstöbern: links die Fächer, rechts die Klänge in drei Spalten. Antippen = hören und auf die Spur legen.
    Regler 1 wechselt das Fach, Regler 2 geht Klang für Klang durch (und spielt jeden an) – so hört man schnell viel."""

    SPALTEN, ZEILEN = 3, 7
    menue_regler = (0, 1)                                   # Regler 1 Fach · 2 Klang für Klang; 3 und 4 wirken wie auf der Seite

    def __init__(self, app, titel, faecher, fach=0, jetzt=None):
        self.app, self.titel, self.faecher, self.fach, self.jetzt = app, titel, faecher, fach, jetzt
        eintraege = faecher[fach][1]
        self.wahl = next((i for i, e in enumerate(eintraege) if jetzt is not None and e[2] == jetzt), 0)
        self.zeilen = []                                   # (für Tests: wie Liste)

    def _nimm(self, i):
        es = self.faecher[self.fach][1]
        if 0 <= i < len(es):
            self.wahl = i
            self.jetzt = es[i][2]
            es[i][1]()

    def _fach(self, i):
        self.fach = i % len(self.faecher)
        self.wahl = 0

    def nav(self, n):
        es = self.faecher[self.fach][1]
        seite = self.SPALTEN * self.ZEILEN
        if n == "zurueck":
            self.app.liste = None
        elif n == "ok":
            self._nimm(self.wahl)
        elif n in ("links", "rechts"):
            self.wahl = max(0, min(len(es) - 1, self.wahl + (1 if n == "rechts" else -1)))
        elif n in ("hoch", "runter"):
            self.wahl = max(0, min(len(es) - 1, self.wahl + (self.SPALTEN if n == "runter" else -self.SPALTEN)))
        elif isinstance(n, tuple):
            d, nr = n[1], (n[2] if len(n) > 2 else 1)
            if nr == 0:
                self._fach(self.fach + (1 if d > 0 else -1))
            elif nr == 3:
                self.wahl = max(0, min(len(es) - 1, self.wahl + (seite if d > 0 else -seite)))
            else:
                self._nimm(max(0, min(len(es) - 1, self.wahl + (1 if d > 0 else -1))))

    def rollen(self, d):
        """Schnellrollen im Regal: eine Reihe weiter, am Rand stehenbleiben."""
        es = self.faecher[self.fach][1]
        neu = max(0, min(len(es) - 1, self.wahl + d * self.SPALTEN))
        if neu == self.wahl:
            return False
        self.wahl = neu
        return True

    def zeichnen(self, s):
        app = self.app
        s.fill(BG)
        x0, y0 = app.x0, app.y0
        app.zonen.neu(pygame.Rect(0, 0, app.b, app.h), tipp=lambda p: None)
        text(s, self.titel, 18, (x0 + S(10), y0 + S(20)), GOLD, "links", fett=True, max_b=S(420))
        text(s, "Regler 1 Fach · 2 Klang für Klang", 11, (x0 + S(560), y0 + S(20)), TX2, max_b=S(250))
        zu = pygame.Rect(x0 + S(694), y0 + S(4), S(102), S(32))
        kasten(s, KARTE2, zu, 8)
        text(s, "Fertig", 15, zu.center, CHAMP)
        app.zonen.neu(zu, tipp=lambda p: setattr(app, "liste", None))
        # Fächer
        fh = min(34.0, 436.0 / len(self.faecher))
        for i, (name, es) in enumerate(self.faecher):
            r = pygame.Rect(x0 + S(4), y0 + S(42 + i * fh), S(168), S(fh - 3))
            aktiv = i == self.fach
            kasten(s, misch(KARTE2, GOLD, 0.5) if aktiv else KARTE2, r, 6)
            text(s, name, 13, (r.x + S(8), r.centery), CHAMP if aktiv else TX2, "links", fett=aktiv, max_b=S(120))
            text(s, str(len(es)), 10, (r.right - S(6), r.centery), GOLD2 if aktiv else LINIE, "rechts")
            app.zonen.neu(r, tipp=lambda p, i=i: self._fach(i))
        # Klänge
        es = self.faecher[self.fach][1]
        seite = self.SPALTEN * self.ZEILEN
        seiten = max(1, (len(es) - 1) // seite + 1)
        ab = (self.wahl // seite) * seite
        kb, kh = 620.0 / self.SPALTEN, 55.0
        for j in range(seite):
            i = ab + j
            if i >= len(es):
                break
            r = pygame.Rect(x0 + S(178 + (j % self.SPALTEN) * kb), y0 + S(42 + (j // self.SPALTEN) * kh), S(kb - 5), S(kh - 5))
            ist = es[i][2] is not None and es[i][2] == self.jetzt
            kasten(s, misch(KARTE2, GRUEN, 0.45) if ist else KARTE2, r, 7)
            if i == self.wahl:
                kasten(s, GOLD2, r, 7, 2)
            text(s, es[i][0], 14, r.center, CHAMP, max_b=r.w - S(10))
            app.zonen.neu(r, tipp=lambda p, i=i: self._nimm(i))
        # Blättern
        y = y0 + S(42 + self.ZEILEN * kh + 2)
        for dx, art, d in ((178, "pfeil_l", -seite), (688, "pfeil_r", seite)):
            r = pygame.Rect(x0 + S(dx), y, S(108), S(46))
            kasten(s, KARTE2, r, 7)
            symbol(s, art, r.center, S(10), GOLD if seiten > 1 else LINIE)
            app.zonen.neu(r, tipp=lambda p, d=d: setattr(self, "wahl", max(0, min(len(es) - 1, (self.wahl // seite) * seite + d))))
        text(s, f"Seite {ab // seite + 1} von {seiten} · {len(es)} Klänge", 13, (x0 + S(488), y + S(23)), TX2)
