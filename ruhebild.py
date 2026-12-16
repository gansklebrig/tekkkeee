# -*- coding: utf-8 -*-
"""
Tekk-Maschine – das Ruhebild „Teich mit Soundsystem“.

Nach einer Weile ohne Eingabe (Menü → Anzeige → „Ruhebild nach …“) zeigt die Maschine eine Nacht am Teich: hinter dem
Wasser eine Boxenwand über die ganze Breite – in der Mitte ein riesiger Sub mit Topteil und Discokugel, ringsum verschieden
hohe Stapel (bei jedem Start neu zusammengewürfelt), eingewachsen in Gras, Schilf und Efeu, mit Lichterkette, Topfpflanze,
Kerze mit Falter und Aufklebern. Vorn schwimmt die Ente aus dem Mischpult, am Rand sitzt ein Frosch, Glühwürmchen schweben.

Ohne Musik schläft das Soundsystem (nur die Bernstein-Lampe glimmt), alles andere lebt leise. Mit Musik richtet sich
alles nach der echten Lautstärke aus dem Ton-Kern (Summen-Spitze z[13]/z[14]) und dem Takt (Schritt z[1], Tempo z[4]):
die Membranen pumpen, das Wasser kräuselt sich, die Lichterkette pulsiert, die Kugel wirft Lichtpunkte. Seit 1.50 wird es
mit Musik gleich zur Party (party_soll setzt die App), ohne Musik bleibt es ruhig; hin und wieder fliegt eine Sternschnuppe.

Sparsam: Himmel, Wand, Ufer und Bewuchs werden einmal vorgezeichnet (zwei Flächen); je Bild kommen nur die bewegten
Kleinigkeiten dazu. Gezeichnet wird im Faden der Oberfläche mit etwa 10 Bildern je Sekunde – der Ton-Faden merkt nichts.
Alles ist auf die Skizze (380 × 250) entworfen und wird über den Maßstab der Oberfläche (S()) auf 800×480 bzw. 1280×720
gebracht. Kein Blau – das Wasser ist dunkles Moosgrün.

  rb = Ruhebild()                       # würfelt die Seitenstapel neu (der Riese bleibt in der Mitte)
  rb.zeichnen(flaeche, jetzt, z)        # z = Zustand aus dem Ton-Kern (oder None)
"""
import math
import random
import time

import pygame

import bild as B
import gans
import waldtiere

# Weiche Uhr (seit 1.22): Die Bewegung kommt aus der echten Zeit, aber ein verspätetes Bild (Hänger, Last) lässt nichts
# springen – je Bild rückt die Animation höchstens SCHRITT_MAX vor, verpasste Zeit wird mit höchstens NACHHOL-facher
# Geschwindigkeit weich nachgeholt; mehr als NACHHOL_MAX Rückstand wird nicht nachgeholt, nach NEU_ANSETZEN (Bild war
# lange weg) geht es bei der echten Zeit weiter. Takt und Lautstärke
# (hoeren) laufen weiter nach der echten Zeit, damit alles im Takt bleibt.
SCHRITT_MAX = 0.14
NACHHOL = 1.5
NACHHOL_MAX = 4.0
NEU_ANSETZEN = 12.0       # so lange war das Ruhebild nicht zu sehen → einfach bei der echten Zeit weitermachen
PARTY_LUECKE = 2.5        # so lange darf die Musik aussetzen (Würfeln, Variation laden), ohne dass die Party endet
ENTE_TEMPO = 0.085        # Bogenmaß je Sekunde (früher 0,11): bei 10 Bildern/s höchstens ~2,6 px je Bild auf 1280×720

# Entwurfs-Raum = die Skizze; auf 800×480 gestreckt (wie skizze.svg mit 100 % Breite)
SKIZZE_B, SKIZZE_H = 380.0, 250.0
KX, KY = 800.0 / SKIZZE_B, 480.0 / SKIZZE_H
BODEN = 171.0                                    # Oberkante des Ufers (die Boxen stehen ganz darauf)

HIMMEL = (11, 9, 8)
KAB, RAND, SCHWARZ, KAPPE = (36, 32, 27), (58, 46, 36), (11, 9, 8), (42, 34, 27)
GOLD, GOLD2, CHAMP, TX2 = B.GOLD, B.GOLD2, B.CHAMP, B.TX2
ERDE, UFERLINIE = (26, 20, 15), (58, 46, 36)
WASSER, WASSER_RAND, WASSER_LINIE = (31, 42, 28), (27, 26, 18), (47, 61, 41)
BLATT, BLATT2, BLATT3, HALM = (59, 85, 48), (47, 61, 41), (77, 107, 58), (90, 74, 42)
KOLBEN, STAMM = (122, 74, 36), (90, 74, 54)
FROSCH, FROSCH2 = (77, 138, 58), (59, 106, 44)
MOND = (232, 214, 168)
ENTE, ENTE2, SCHNABEL = (232, 220, 188), (214, 199, 159), (231, 154, 58)
SEEROSE, SEEROSE_MITTE = (231, 163, 180), (240, 208, 112)
KETTE = [B.GOLD, B.ROSA, B.ORANGE, B.GELB, B.GRUEN]


def _mix(a, b, t):
    return B.misch(a, b, t)


def weiche_zeit(v, echt, dt):
    """Animationszeit fürs nächste Bild: v = bisher, echt = echte Zeit, dt = echter Abstand zum letzten Bild."""
    if v is None:
        return echt
    rueck = echt - v
    if rueck > NEU_ANSETZEN or rueck < 0 or dt < 0:        # lange nicht gezeigt (oder Zeit springt zurück, Tests): neu ansetzen
        return echt
    if rueck > NACHHOL_MAX:                                 # langer Hänger: nicht im Zeitraffer nachholen, einfach weiter
        return v + max(0.0, min(dt, SCHRITT_MAX))
    return v + max(0.0, min(rueck, SCHRITT_MAX, dt * NACHHOL))


# Die Gans und die Waldtiere (Lage in Skizzen-Maßen)
GANS_HOEHE = 64.0                                # so hoch ist die tanzende Gans (mit Zylinder)
GANS_SITZ_HOEHE = 82.0                           # die sitzende Gans ist etwas größer (näher am Betrachter)
GANS_SITZ = (296.0, 199.0)                       # sitzt direkt am rechten Teichufer, die Schuhe knapp am Wasserrand
GANS_TANZ = (190.0, 194.0)                       # tanzt in der Mitte vor dem Riesen
TANZ_BILDER = 16                                 # Tanz-Bildchen für zwei Schläge
# (Name, x, Fußhöhe, Größe, kommt von x, setzt ein ab Party-Anteil)
TIER_PLAETZE = (("fuchs", 100.0, 190.0, 30.0, -30.0, 0.0), ("hase", 136.0, 189.0, 32.0, -30.0, 0.18),
                ("igel", 246.0, 190.0, 17.0, 410.0, 0.08), ("eichhoernchen", 280.0, 190.0, 27.0, 410.0, 0.26),
                ("eule", 0.0, 0.0, 22.0, 0.0, 0.3))
KEGEL = ((70.0, (255, 190, 90)), (310.0, (255, 96, 150)))   # Lichtkegel: Gold von links, Rosa von rechts
KEGEL_WINKEL = 7
RAUCH = (178, 168, 152)


def _rauch_ring(radius, staerke, kringel):
    """Rauchkringel (Ring) bzw. Rauchwölkchen – halb durchsichtig, warmes Grau"""
    s = pygame.Surface((2 * radius + 3, 2 * radius + 3), pygame.SRCALPHA)
    a = min(255, 24 * staerke)
    if kringel:
        pygame.draw.circle(s, RAUCH + (a,), (radius + 1, radius + 1), radius, max(1, radius // 3))
    else:
        pygame.draw.circle(s, RAUCH + (a * 2 // 3,), (radius + 1, radius + 1), radius)
        pygame.draw.circle(s, RAUCH + (a,), (radius + 1, radius + 1), max(1, radius // 2))
    return s


# ---------------------------------------------------------------------------------------------------------
# Die Boxenwand: Rezept würfeln (bei jedem Start anders, der Riese steht immer in der Mitte)
# ---------------------------------------------------------------------------------------------------------
RIESE = (128.0, 124.0, [("riese", 96), ("mhm", 30, 6), ("horn", 14, 30)])


def _hoehe(teile):
    return sum(t[1] + 1.5 for t in teile)


def _seitenstapel(r, aussen):
    """Ein Stapel aus Kisten (von unten nach oben). Außen schlanke Säulen mit Line-Array-Reihen, innen Bass-Türme."""
    for _ in range(40):
        if aussen:
            teile = [("sub", r.choice([30, 34, 36, 40]))]
            teile += [("line", 10)] * r.randint(2, 4)
            teile += r.choice([[("mid", 18), ("horn", 12)], [("horn", 12)], [("mid", 16)], [("line", 10), ("horn", 12)]])
        else:
            teile = list(r.choice([[("sub", 44), ("sub", 44)], [("sub2", 30), ("sub", 44)], [("sub", 44), ("sub2", 30)],
                                   [("sub2", 30), ("sub2", 30)], [("sub", 48)], [("sub", 40), ("sub2", 28), ("sub", 40)]]))
            teile += r.choice([[("mid", 22), ("horn", 14)], [("mid", 20), ("horn", 12, 3)], [("horn", 14), ("mid", 18, 6)],
                               [("mid", 20)], [("line", 10), ("line", 10), ("horn", 12)], [("mid", 18), ("mid", 18, 4), ("horn", 12, 6)]])
        if 64 <= _hoehe(teile) <= 136:
            return teile
    return [("sub", 44), ("mid", 20), ("horn", 12)]


def wand_wuerfeln(r):
    """→ Liste von Stapeln (x, w, teile), links nach rechts; je Seite drei Stapel, außen schlank."""
    stapel = []
    for seite in (-1, 1):
        aussen = r.randint(30, 36)
        rest = 116 - aussen
        a = r.randint(38, rest - 38)
        breiten = [aussen, a, rest - a] if seite < 0 else [rest - a, a, aussen]
        hoehen = []
        reihe = []
        for i, w in enumerate(breiten):
            ist_aussen = (seite < 0 and i == 0) or (seite > 0 and i == 2)
            for _ in range(12):                                   # Skyline: Nachbarn sollen sichtbar verschieden hoch sein
                teile = _seitenstapel(r, ist_aussen)
                if not hoehen or abs(_hoehe(teile) - hoehen[-1]) >= 9:
                    break
            hoehen.append(_hoehe(teile))
            reihe.append((w, teile))
        x = 6.0 if seite < 0 else 254.0
        for w, teile in reihe:
            stapel.append((x, float(w), teile))
            x += w + 2
        if seite < 0:
            stapel.append(RIESE)
    return stapel


# ---------------------------------------------------------------------------------------------------------
# Leuchten: weiche Lichthöfe, einmal vorgerechnet, additiv aufgelegt (kein Alpha-Mischen je Bild nötig)
# ---------------------------------------------------------------------------------------------------------
_hof = {}


def _lichthof(farbe, radius, staerke):
    stufe = max(0, min(8, int(round(staerke * 8))))
    radius = max(2, int(radius))
    key = (farbe, radius, stufe)
    s = _hof.get(key)
    if s is None:
        s = pygame.Surface((2 * radius + 1, 2 * radius + 1))
        s.fill((0, 0, 0))
        n = max(3, min(12, radius // 2))
        for k in range(n, 0, -1):
            f = (1 - k / (n + 1.0)) ** 2 * stufe / 8.0
            pygame.draw.circle(s, tuple(int(c * f) for c in farbe), (radius, radius), int(radius * k / n))
        if len(_hof) > 600:
            _hof.clear()
        _hof[key] = s
    return s


def _leuchten(ziel, farbe, pos, radius, staerke):
    if staerke <= 0.04:
        return
    s = _lichthof(farbe, radius, staerke)
    ziel.blit(s, (int(pos[0]) - s.get_width() // 2, int(pos[1]) - s.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)


# ---------------------------------------------------------------------------------------------------------
class Ruhebild:
    def __init__(self, saat=None):
        self.saat = saat if saat is not None else int(time.time() * 1000) & 0xFFFFFF
        r = random.Random(self.saat)
        self.stapel = wand_wuerfeln(r)
        self.t0 = time.monotonic()
        self.key = None
        self.hinten = self.vorn = None
        self.vorn_y = 0
        # Takt und Lautstärke
        self.pegel = 0.0                       # geglättete Lautstärke 0 … 1 (nach Gehör, logarithmisch)
        self.schritt, self.schritt_zeit = -1, 0.0
        self.letzt = None
        self.puls = 0.0
        self.noten = []                        # treibende kleine Noten: [x, y, vx, vy, geboren]
        self.noten_schlag = -1
        self.spritzer = []                     # Ringe auf dem Wasser: [x, y, geboren, groesse]
        self.ente_tauch = 0.0                  # wann die Ente zuletzt den Kopf eintauchte
        self.ente_tauch_naechst = 14.0 + r.uniform(0, 12)
        self.frosch_sprung = None              # Zeit, zu der der letzte Hüpfer begann
        self.frosch_naechst = 35.0 + r.uniform(0, 30)
        self.frosch_blinzeln = 3.0
        self.ente_spur = []                    # Bugwelle: kleine V an festen Stellen [(x, y, geboren)]
        self.ente_welle = -99.0
        self.ente_gespritzt = self.frosch_gespritzt = None
        # die Gans: sitzt gemütlich direkt am rechten Teichufer (raucht, wenn gewünscht) – in der Party tanzt sie in der Mitte
        self.joint = True                      # Einstellung „Gans: mit Joint · ohne“ (setzt die App)
        self.gans_pose, self.gans_pose_bis = 0, 6.0
        self.rauch = []                        # Rauchkringel: [x, y, geboren, groesse, drift] in Bildpunkten
        self.rauch_naechst = 0.0
        self.ausgeatmet = -1
        # Sternschnuppen (ab 1.50): hin und wieder zieht eine über den Himmel – in der Party etwas öfter
        self.schnuppe = None                   # (beginn, x, y, dx, dy, dauer) in Skizzen-Maßen
        self.schnuppe_naechst = 5.0 + r.uniform(0, 8)
        self.schnuppen = 0                     # wie viele schon flogen (für Tests)
        # Party (ab 1.50): sobald Musik läuft – ohne Musik das ruhige Bild (entscheidet die App: party_soll)
        self.party_soll = False
        self.spielte = -99.0                   # wann zuletzt Musik lief (kurze Lücken, z. B. beim Würfeln, beenden die Party nicht)
        self.party_f = 0.0                     # 0 = ruhig … 1 = volle Party (weicher Übergang in beide Richtungen)
        self.party_richtung = 0
        self.viertel = 0.0                     # Stelle im Takt in Vierteln (fortlaufend)
        self.bild_zeit = None
        self.v_jetzt = None                    # weiche Uhr: Animationszeit (siehe SCHRITT_MAX)
        self.ente_xy = None                    # wo die Ente zuletzt gezeichnet wurde (für Tests)
        self.bilder = {}
        self.zeiten = []                       # Zeichenzeit der letzten Bilder (ms) – für Tests und Protokoll
        self._rezept(r)

    # -------------------------------------------------------------- Lage der Dinge (in Skizzen-Maßen)
    def _rezept(self, r):
        self.kisten, self.treiber, self.spitzen = [], [], []
        self.treiber_stapel = []                               # zu welchem Stapel gehört die Membran (Party: die Stapel wackeln)
        for si_, (x, w, teile) in enumerate(self.stapel):
            y = BODEN
            for t in teile:
                art, h = t[0], float(t[1])
                ein = float(t[2]) if len(t) > 2 else 0.0
                xx, ww = x + ein, w - 2 * ein
                y -= h
                self.kisten.append((art, xx, y, ww, h))
                cx, cy = xx + ww / 2, y + h / 2
                if art in ("sub", "riese", "mid"):
                    self.treiber.append((cx, cy, min(ww, h) / 2 - (5 if art == "riese" else 4 if art == "sub" else 3), art))
                elif art == "sub2":
                    rr = min(ww / 2, h) / 2 - 3
                    self.treiber += [(xx + ww / 4, cy, rr, "sub"), (xx + 3 * ww / 4, cy, rr, "sub")]
                elif art == "line":
                    n = max(1, int(ww // 11))
                    for i in range(n):
                        self.treiber.append((xx + ww * (i + 0.5) / n, cy, min(ww / n, h) / 2 - 1.5, "line"))
                elif art == "mhm":
                    rr = h / 2 - 3
                    self.treiber += [(xx + rr + 4, cy, rr, "mid"), (xx + ww - rr - 4, cy, rr, "mid")]
                y -= 1.5
            self.treiber_stapel += [si_] * (len(self.treiber) - len(self.treiber_stapel))
            self.spitzen.append((x + w / 2, y + 1.5))
        self.riese_i = next(i for i, s in enumerate(self.stapel) if s is RIESE)
        rx, _, _ = RIESE
        # Sterne: nur über den Boxen, jeder mit eigenem langsamen Funkeln
        self.sterne = []
        for _ in range(20):
            x = r.uniform(8, 372)
            oben = min([sy for sx, sy in self.spitzen if abs(sx - x) < 30] + [80.0])
            if 330 < x < 368:
                oben = min(oben, 60.0)
            y = r.uniform(4, max(6.0, oben - 10))
            if 336 < x < 366 and y < 28:                        # nicht in den Mond
                y = r.uniform(30, max(31.0, oben - 8))
            self.sterne.append((x, y, r.choice([0.7, 0.9, 1.1, 1.3]), r.uniform(2.5, 6.5), r.uniform(0, 6.3)))
        # Lichterkette: Bögen zwischen benachbarten Stapelspitzen, drei Lämpchen je Bogen
        self.boegen, self.lampen = [], []
        k = 0
        for (x1, y1), (x2, y2) in zip(self.spitzen, self.spitzen[1:]):
            mx, my = (x1 + x2) / 2, max(y1, y2) + 12
            self.boegen.append((x1, y1, mx, my, x2, y2))
            for t in (0.25, 0.5, 0.75):
                lx = (1 - t) ** 2 * x1 + 2 * t * (1 - t) * mx + t * t * x2
                ly = (1 - t) ** 2 * y1 + 2 * t * (1 - t) * my + t * t * y2 + 1.6
                self.lampen.append((lx, ly, KETTE[k % len(KETTE)], r.uniform(0, 6.3)))
                k += 1
        self.kugel = self.spitzen[self.riese_i]
        self.pflanze = self.spitzen[1]
        self.kerze = self.spitzen[-2]
        # Aufkleber: Herz auf einem Bass links, Stern auf dem Riesen, „161“ auf einem Bass rechts (verblichen, schräg)
        lx, lw, _ = self.stapel[1]
        self.herz = (lx + 5 + r.uniform(0, 4), BODEN - 38 - r.uniform(0, 8))
        self.stern = (rx + 9, 84.0)
        qx, qw, _ = self.stapel[self.riese_i + 1]
        self.zahl = (qx + 3, BODEN - 42 - r.uniform(0, 6))
        self.lampe = (rx + RIESE[1] - 6, BODEN - 5)              # Bernstein-Lampe = Bereitschaft
        # Glühwürmchen
        self.gluehw = [(x, y, r.uniform(0.3, 0.7), r.uniform(0, 6.3), r.uniform(2, 4)) for x, y in
                       ((90, 190), (240, 186), (320, 196), (30, 160), (205, 180), (350, 150), (120, 150), (160, 205), (290, 162))]
        # Seerosenblätter (eins mit Blüte) treiben langsam
        self.blaetter = [(105, 221, 14, 4.5, False, 0.4), (275, 222, 12, 4, True, 2.1), (150, 230, 9, 3, False, 4.0),
                         (232, 233, 10, 3.2, False, 5.1), (318, 213, 8, 2.6, False, 1.2)]
        # tanzende Halme vor den Boxen (der Rest des Grases ist vorgezeichnet)
        self.halme = []
        for x0 in range(5, 380, 14):
            if r.random() < 0.7:
                self.halme.append((x0 + r.uniform(-3, 3), r.uniform(16, 34), r.uniform(-4, 4), r.choice([BLATT, BLATT2, BLATT3, HALM]), r.uniform(0, 6.3)))
        self.kolben = [(38, 40), (112, 30), (268, 34), (334, 46)]
        self.rnd = r

    # -------------------------------------------------------------- Umrechnung Skizze → Bildpunkte
    def P(self, x, y):
        return (self.x0 + x * self.kx, self.y0 + y * self.ky)

    def L(self, v):
        return v * self.k

    def _ip(self, x, y):
        p = self.P(x, y)
        return (int(round(p[0])), int(round(p[1])))

    # -------------------------------------------------------------- einmal vorzeichnen
    def _aufbauen(self, W, H):
        u = B.U
        self.W, self.H = W, H
        self.kx, self.ky = KX * u, KY * u
        self.k = (self.kx + self.ky) / 2
        self.x0 = (W - 800 * u) / 2
        self.y0 = (H - 480 * u) / 2
        hinten = pygame.Surface((W, H))
        hinten.fill(HIMMEL)
        # Mond (Sichel)
        mx, my = self.P(352, 16)
        _leuchten(hinten, MOND, (mx, my), self.L(17), 0.22)
        pygame.draw.circle(hinten, MOND, (int(mx), int(my)), int(self.L(8)))
        pygame.draw.circle(hinten, HIMMEL, (int(mx + self.L(4)), int(my - self.L(2))), int(self.L(6.5)))
        leer = hinten.copy()
        for art, x, y, w, h in self.kisten:
            self._kiste(hinten, art, x, y, w, h)
        for cx, cy, r, art in self.treiber:
            self._treiber(hinten, cx, cy, r, 0.0, art, ruhe=True)
        # Lichterkette: Drähte
        for x1, y1, mx_, my_, x2, y2 in self.boegen:
            pts = []
            for i in range(13):
                t = i / 12
                pts.append(self.P((1 - t) ** 2 * x1 + 2 * t * (1 - t) * mx_ + t * t * x2, (1 - t) ** 2 * y1 + 2 * t * (1 - t) * my_ + t * t * y2))
            pygame.draw.lines(hinten, (90, 74, 54), False, pts, max(1, int(self.L(0.8))))
            pygame.draw.lines(leer, (90, 74, 54), False, pts, max(1, int(self.L(0.8))))
        # Discokugel-Stab, Topfpflanze, Kerze
        kx, ky = self.kugel
        pygame.draw.line(hinten, (90, 74, 54), self.P(kx, ky), self.P(kx, ky - 6), max(1, int(self.L(0.8))))
        px, py = self.pflanze
        pygame.draw.polygon(hinten, (160, 82, 45), [self.P(px - 5, py), self.P(px + 5, py), self.P(px + 4, py - 7), self.P(px - 4, py - 7)])
        pygame.draw.line(hinten, (120, 60, 32), self.P(px - 4.6, py - 6), self.P(px + 4.6, py - 6), max(1, int(self.L(1))))
        for pfad in ([(px, py - 7), (px - 4, py - 12), (px - 5, py - 16), (px - 3, py - 19)],
                     [(px, py - 7), (px + 3.5, py - 11), (px + 5, py - 16), (px + 4, py - 20)],
                     [(px, py - 7), (px, py - 12), (px, py - 17)]):
            pygame.draw.lines(hinten, (61, 160, 100), False, [self.P(*q) for q in pfad], max(2, int(self.L(1.4))))
        for q in ((px - 3, py - 19), (px + 4, py - 20), (px, py - 17), (px - 4.5, py - 13)):
            self._oval(hinten, (77, 170, 110), q, 1.8, 1.1)
        kx, ky = self.kerze
        pygame.draw.rect(hinten, CHAMP, pygame.Rect(*self._ip(kx - 2.5, ky - 9), int(self.L(5)), int(self.P(0, ky)[1] - self.P(0, ky - 9)[1])))
        pygame.draw.rect(hinten, (200, 190, 170), pygame.Rect(*self._ip(kx - 2.5, ky - 9), int(self.L(5)), max(1, int(self.L(1.2)))))
        # Aufkleber
        hx, hy = self.herz
        self._herz(hinten, hx, hy, 3.2, B.ROSA)
        self._stern(hinten, *self.stern, 4, B.GELB)
        self._zahl(hinten)
        # Boden + Teich: ab der Ufer-Kante alles in die vordere Fläche (darüber liegt der Bewuchs)
        self.vorn_y = int(self.P(0, 84)[1])
        vorn = pygame.Surface((W, H - self.vorn_y))
        vorn.fill((255, 0, 255))
        vorn.set_colorkey((255, 0, 255))
        oy = self.vorn_y
        boden = int(self.P(0, BODEN)[1]) - oy
        pygame.draw.rect(vorn, ERDE, (0, boden, W, H - oy - boden))
        pygame.draw.line(vorn, UFERLINIE, (0, boden), (W, boden), max(1, int(self.L(1))))
        self.vorn, self.hinten = vorn, hinten
        self._efeu(vorn, oy)
        self._bewuchs(vorn, oy)
        # Teich
        tx, ty = self.P(190, 214)
        rx, ry = self.L(150) * self.kx / self.k, 24 * self.ky
        pygame.draw.ellipse(vorn, WASSER_RAND, pygame.Rect(tx - rx - self.L(4), ty - ry - self.L(3) - oy, 2 * rx + self.L(8), 2 * ry + self.L(6)))
        pygame.draw.ellipse(vorn, WASSER, pygame.Rect(tx - rx, ty - ry - oy, 2 * rx, 2 * ry))
        pygame.draw.ellipse(vorn, WASSER_LINIE, pygame.Rect(tx - rx * 0.64, ty - ry * 0.54 - oy, 2 * rx * 0.64, 2 * ry * 0.54), 1)
        self.teich = (tx, ty, rx, ry)
        # Ufer vorn: Steine und dunkle Grasbüschel
        for x in (6, 44, 70, 320, 342, 376):
            self._oval(vorn, (34, 27, 21), (x, 244), 9, 4, oy)
        # Party: jeder Stapel als eigenes Bildchen (samt Pflanze, Kerze, Kugelstab), damit er im Takt wackeln kann
        self.leer = leer
        self.stapel_bilder = []
        for i, (x, w, teile) in enumerate(self.stapel):
            oben = self.spitzen[i][1] - 24
            a, b = self._ip(x - 1, oben), self._ip(x + w + 1, BODEN + 0.5)
            r = pygame.Rect(a[0], a[1], b[0] - a[0], b[1] - a[1]).clip(hinten.get_rect())
            self.stapel_bilder.append((hinten.subsurface(r).copy(), r.topleft))
        self.versatz = [(0, 0)] * len(self.stapel)
        self.bilder = {}                                        # fertige Bildchen (Gans, Tiere, Lichtkegel) für diese Größe
        self.key = (W, H, u)

    def _oval(self, s, farbe, mitte, a, b, oy=0, rand=0):
        x, y = self.P(*mitte)
        ax, by = a * self.kx, b * self.ky
        pygame.draw.ellipse(s, farbe, pygame.Rect(x - ax, y - by - oy, 2 * ax, 2 * by), rand)

    def _kiste(self, s, art, x, y, w, h):
        x1, y1 = self.P(x, y)
        x2, y2 = self.P(x + w, y + h)
        r = pygame.Rect(int(x1), int(y1), max(2, int(x2) - int(x1)), max(2, int(y2) - int(y1)))
        pygame.draw.rect(s, KAB, r, border_radius=max(1, int(self.L(2))))
        pygame.draw.rect(s, RAND, r, max(1, int(self.L(0.6))), border_radius=max(1, int(self.L(2))))
        for qx, qy in ((r.x + self.L(2.2), r.y + self.L(2.2)), (r.right - self.L(2.2), r.y + self.L(2.2)),
                       (r.x + self.L(2.2), r.bottom - self.L(2.2)), (r.right - self.L(2.2), r.bottom - self.L(2.2))):
            if r.w > self.L(14) and r.h > self.L(9):
                pygame.draw.circle(s, RAND, (int(qx), int(qy)), max(1, int(self.L(0.7))))
        if art == "horn" or art == "mhm":
            if art == "horn":
                hx, hw = x, w
            else:
                rr = h / 2 - 3
                hx, hw = x + 2 * rr + 8, w - 4 * rr - 16
            pts = [self.P(hx + 3, y + 2), self.P(hx + hw - 3, y + 2), self.P(hx + hw - hw * 0.22, y + h - 2), self.P(hx + hw * 0.22, y + h - 2)]
            pygame.draw.polygon(s, SCHWARZ, pts)
            pygame.draw.polygon(s, GOLD, pts, max(1, int(self.L(0.6))))
            pygame.draw.line(s, (70, 52, 26), self.P(hx + hw * 0.4, y + h - 2.5), self.P(hx + hw * 0.6, y + h - 2.5), max(1, int(self.L(0.6))))

    def _treiber(self, s, cx, cy, r, hub, art, ruhe=False, d=(0, 0)):
        """Membran: Sicke, goldener Konus-Ring, Staubkappe. hub > 0 = sie kommt gerade nach vorn. d = Versatz (Party-Wackeln)."""
        x, y = self.P(cx, cy)
        x, y = x + d[0], y + d[1]
        R = self.L(r)
        if ruhe:
            pygame.draw.circle(s, SCHWARZ, (int(x), int(y)), int(R))
            pygame.draw.circle(s, RAND, (int(x), int(y)), int(R), max(1, int(self.L(0.6))))
        else:
            pygame.draw.circle(s, SCHWARZ, (int(x), int(y)), max(1, int(R - self.L(0.7))))
        ring = R * 0.66 * (1 + 0.16 * hub)
        kappe = max(1.5, R * 0.27 * (1 + 0.3 * hub))
        pygame.draw.circle(s, _mix(GOLD, GOLD2, hub) if hub > 0.05 else GOLD, (int(x), int(y)), max(1, int(ring)), max(1, int(self.L(0.6))))
        pygame.draw.circle(s, _mix(KAPPE, (70, 56, 42), hub), (int(x), int(y)), max(1, int(kappe)))
        if R > self.L(6):
            pygame.draw.circle(s, _mix(KAPPE, GOLD, 0.25 + 0.4 * hub), (int(x - kappe * 0.3), int(y - kappe * 0.3)), max(1, int(kappe * 0.28)))

    def _herz(self, s, x, y, g, farbe):
        pts = []
        for i in range(24):
            a = i / 24 * 2 * math.pi
            hx = 16 * math.sin(a) ** 3
            hy = -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))
            pts.append(self.P(x + hx / 16 * g, y + hy / 16 * g))
        pygame.draw.polygon(s, farbe, pts)

    def _stern(self, s, x, y, g, farbe):
        pts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            rr = g if i % 2 == 0 else g * 0.42
            pts.append(self.P(x + math.cos(a) * rr, y + math.sin(a) * rr))
        pygame.draw.polygon(s, farbe, pts)

    def _zahl(self, s):
        """dezentes, verblichenes „161“ – klein, schräg aufgeklebt"""
        x, y = self.zahl
        w, h = int(self.L(15) * self.kx / self.k), int(7 * self.ky)
        kl = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(kl, (50, 41, 33), kl.get_rect(), border_radius=max(1, int(self.L(1))))
        schrift = B.schrift(max(7.0, 4.6 * KY))
        t = schrift.render("161", True, (112, 102, 88))
        if t.get_height() > h:
            t = pygame.transform.smoothscale(t, (max(1, int(t.get_width() * h / t.get_height())), h))
        kl.blit(t, ((w - t.get_width()) // 2, (h - t.get_height()) // 2))
        kl = pygame.transform.rotate(kl, 6)
        p = self.P(x, y)
        s.blit(kl, (int(p[0]), int(p[1])))

    def _efeu(self, s, oy):
        r = random.Random(self.saat + 3)
        rx, rw, _ = RIESE
        links_oben = self.spitzen[0][1] + 8
        rechts_oben = self.spitzen[-1][1] + 8
        for x, y1, sgn in ((7, links_oben, 1), (373, rechts_oben, -1), (rx + 2, 118, 1), (rx + rw - 2, 132, -1)):
            y, pts = BODEN, [self.P(x, BODEN)]
            blaetter = []
            while y > y1:
                y -= 8
                dx = r.uniform(-3, 3)
                pts.append(self.P(x + sgn * 2 + dx, y + 4))
                pts.append(self.P(x + dx, y))
                blaetter.append((x + dx + sgn * 3, y, BLATT))
                blaetter.append((x + dx - sgn * 2, y + 4, BLATT3))
            pts = [(p[0], p[1] - oy) for p in pts]
            if len(pts) > 1:
                pygame.draw.lines(s, BLATT2, False, pts, max(1, int(self.L(0.8))))
            for bx, by, f in blaetter:
                self._oval(s, f, (bx, by), 2.6 if f == BLATT else 2.2, 1.6 if f == BLATT else 1.4, oy)

    def _bewuchs(self, s, oy):
        r = random.Random(self.saat + 5)
        # Büsche vor den unteren Boxen
        for x, y, a, b, f in ((160, 176, 16, 9, BLATT2), (170, 172, 10, 7, BLATT), (151, 173, 8, 6, BLATT), (300, 177, 13, 7, BLATT2),
                              (292, 173, 8, 6, BLATT), (72, 177, 11, 6, BLATT2), (222, 176, 9, 5, BLATT2), (352, 176, 7, 5, BLATT2)):
            self._oval(s, f, (x, y), a, b, oy)
        # Grasbüschel (still) – die langen Halme tanzen und werden je Bild gezeichnet
        for x0 in range(3, 380, 4):
            if r.random() < 0.7:
                h = r.uniform(5, 16)
                lean = r.uniform(-4, 4)
                f = r.choice([BLATT, BLATT2, BLATT3, HALM])
                pts = [self.P(x0, 178), self.P(x0 + lean / 2, 178 - h / 2), self.P(x0 + lean, 178 - h)]
                pygame.draw.lines(s, f, False, [(p[0], p[1] - oy) for p in pts], max(1, int(self.L(1.4))))
        # Schilf an den Teichrändern (die Stängel ganz vorn wiegen sich je Bild)
        for x0 in (12, 20, 26, 34, 348, 356, 364, 372):
            pygame.draw.line(s, HALM, (self.P(x0, 238)[0], self.P(0, 238)[1] - oy), (self.P(x0 + r.uniform(-2, 2), 206)[0], self.P(0, 206)[1] - oy),
                             max(1, int(self.L(1.2))))

    # -------------------------------------------------------------- Takt und Lautstärke aus dem Ton-Kern
    def hoeren(self, z, jetzt):
        """→ (pegel 0…1, puls 0…1, schlag-zähler, spielt). Pegel nach Gehör (dB), geglättet; puls = Anschlag je Viertel."""
        dt = 0.1 if self.letzt is None else max(0.0, min(0.5, jetzt - self.letzt))
        self.letzt = jetzt
        spitze = max(z[13], z[14]) if z else 0.0
        db = 20 * math.log10(max(1e-6, spitze))
        roh = max(0.0, min(1.0, (db + 48.0) / 44.0))
        if roh > self.pegel:
            self.pegel += (roh - self.pegel) * min(1.0, dt * 10)
        else:
            self.pegel = max(roh, self.pegel - dt * 0.6)
        spielt = bool(z and z[0] > 0.5)
        if spielt:
            st = int(z[1])
            if st != self.schritt:
                self.schritt, self.schritt_zeit = st, jetzt
            bpm = max(40.0, min(300.0, z[4] or 120.0))
            pos = (st + min(1.0, (jetzt - self.schritt_zeit) * bpm * 4 / 60.0)) / 4.0
            phase = pos % 1.0
            puls = (1 - phase) ** 2.2
            schlag = int(pos) + (int(z[18]) * 4 if len(z) > 18 else 0)
            self.viertel = schlag + phase
        else:
            self.schritt = -1
            puls, schlag = 0.0, -1
            self.viertel = (jetzt - self.t0) * 2.0
            if self.pegel > 0.05:                          # klingt etwas ohne Takt (Pads, Eingang): sachtes Atmen
                puls = 0.5 + 0.5 * math.sin(jetzt * 5.0)
        return self.pegel, puls * self.pegel, schlag, spielt

    def puls_jetzt(self):
        """Anschlag im Takt (0 … 1, schon nach Lautstärke gewichtet) – für das Tastenlicht"""
        return self.puls

    # -------------------------------------------------------------- je Bild
    def zeichnen(self, s, jetzt=None, z=None):
        t_mess = time.perf_counter()
        jetzt = time.monotonic() if jetzt is None else jetzt
        W, H = s.get_size()
        if self.key != (W, H, B.U):
            self._aufbauen(W, H)
        dt = 0.1 if self.bild_zeit is None else max(0.0, min(0.5, jetzt - self.bild_zeit))
        echt_dt = 0.0 if self.bild_zeit is None else jetzt - self.bild_zeit
        self.bild_zeit = jetzt
        pegel, puls, schlag, spielt = self.hoeren(z, jetzt)    # Takt und Lautstärke: echte Zeit
        jetzt = self.v_jetzt = weiche_zeit(self.v_jetzt, jetzt, echt_dt)
        t = jetzt - self.t0
        self.puls = puls
        musik = pegel > 0.03
        if spielt:
            self.spielte = jetzt
        self._party_schritt(dt, spielt or jetzt - self.spielte < PARTY_LUECKE)
        pf = self.party_f
        self._vorrat(pf)
        s.blit(self.hinten, (0, 0))
        if pf > 0:                                              # Party: nur die Stapel, die gerade wackeln, neu auflegen
            self._wackeln(pf)
            for (bild_, (x, y)), (dx, dy) in zip(self.stapel_bilder, self.versatz):
                if dx or dy:
                    s.blit(self.leer, (x, y), pygame.Rect(x, y, bild_.get_width(), bild_.get_height()))
                    s.blit(bild_, (x + dx, y + dy))
        self._sterne(s, t)
        self._schnuppe(s, t, pf)
        if musik:
            self._membranen(s, puls, pegel, pf)
            self._kugellicht(s, t, puls, pegel, pf)
        self._kugel(s, t, musik)
        self._lichterkette(s, t, puls, pegel, musik, pf)
        self._kerze(s, t)
        lampe = self.P(*self.lampe)
        d = self.versatz[self.riese_i]
        lampe = (lampe[0] + d[0], lampe[1] + d[1])
        _leuchten(s, (255, 150, 30), lampe, self.L(5), 0.55 + 0.15 * math.sin(t * 1.3))
        pygame.draw.circle(s, _mix((120, 60, 10), (255, 170, 60), 0.6 + 0.3 * math.sin(t * 1.3)), (int(lampe[0]), int(lampe[1])), max(1, int(self.L(1.8))))
        if pf > 0.35:
            self._kegel(s, t, pf)
        s.blit(self.vorn, (0, self.vorn_y))
        if pf > 0:
            self._tiere(s, pf)
        self._halme(s, t, pegel)
        self._gans(s, t, jetzt, pf)
        self._wasser(s, t, puls, pegel, musik)
        self._blaetter(s, t)
        self._spritzer(s, jetzt)
        self._ente(s, t, jetzt)
        self._frosch(s, t, jetzt, puls, musik)
        self._schilf(s, t)
        self._noten(s, jetzt, schlag, spielt, pegel)
        self._rauch(s, jetzt)
        self._gluehwuermchen(s, t, pegel)
        self.zeiten = (self.zeiten + [(time.perf_counter() - t_mess) * 1000])[-50:]

    # -------------------------------------------------------------- Party: Übergang, Wackeln, vorbereitete Bildchen
    def _party_schritt(self, dt, spielt):
        soll = self.party_soll and spielt
        alt = self.party_f
        if soll:
            self.party_f = min(1.0, alt + dt / 1.8)
        else:
            self.party_f = max(0.0, alt - dt / 2.6)
        self.party_richtung = (self.party_f > alt) - (self.party_f < alt)

    def party(self):
        """Ist die Party-Stufe zu sehen (auch während des Übergangs)?"""
        return self.party_f > 0.0

    def _takt(self):
        """→ (anteil im Viertel 0…1, puls 1 auf dem Schlag, klingt ab)"""
        ph = self.viertel % 1.0
        return ph, math.exp(-5.0 * ph)

    def _wackeln(self, pf):
        ph, puls = self._takt()
        n = int(self.viertel)
        aus = []
        for i in range(len(self.stapel)):
            if i == self.riese_i:
                aus.append((0, -int(round(self.L(1.0) * puls * pf))))
                continue
            sg = 1 if (i + n) % 2 else -1
            aus.append((int(round(self.L(0.9) * puls * pf * sg)), -int(round(self.L(0.7) * puls * pf * ((i + n) % 2)))))
        self.versatz = aus

    def _bild(self, key, bauen):
        b = self.bilder.get(key)
        if b is None:
            b = self.bilder[key] = bauen()
        return b

    def _vorrat(self, pf):
        """Ein fehlendes Bildchen je Bild vorbereiten – dann ist bei der Party schon alles fertig (kein Ruckeln)."""
        if self._vorrat_liste is None or self._vorrat_key != (self.key, self.joint):
            self._vorrat_key = (self.key, self.joint)
            liste = [("sitz", p, bl, self.joint) for p in range(len(gans.KOPF_POSEN)) for bl in (False, True)]
            liste += [("tanz", i) for i in range(TANZ_BILDER)]
            liste += [("tier", n, ne, ho) for n, *_ in TIER_PLAETZE for ne in (-1, 1) for ho in (0, 1)]
            liste += [("kegel", k, w) for k in range(len(KEGEL)) for w in range(KEGEL_WINKEL)]
            self._vorrat_liste = liste
        for key in self._vorrat_liste:
            if key not in self.bilder:
                self._bauen(key)
                return
        self._vorrat_liste = []

    _vorrat_liste = None
    _vorrat_key = None

    def _bauen(self, key):
        return self._bild(key, lambda: {"sitz": self._bau_sitz, "tanz": self._bau_tanz, "tier": self._bau_tier, "kegel": self._bau_kegel}[key[0]](*key[1:]))

    def _gans_mass(self, hoehe=GANS_HOEHE):
        return hoehe * self.ky / gans.SITZ_RECHTECK.h               # Bildpunkte je Punkt der 800×480-Gans

    def _bau_sitz(self, pose, blinzeln, joint):
        f = pygame.Surface((800, 480), pygame.SRCALPHA)
        a = gans.sitzend(f, pose, blinzeln, joint)
        r = gans.SITZ_RECHTECK
        m = self._gans_mass(GANS_SITZ_HOEHE)
        b = pygame.transform.flip(pygame.transform.smoothscale(f.subsurface(r), (max(1, int(r.w * m)), max(1, int(r.h * m)))), True, False)

        def ort(p):                                              # Punkt der großen Gans → Punkt im (gespiegelten) Bildchen
            return None if p is None else (b.get_width() - (p[0] - r.x) * m, (p[1] - r.y) * m)
        return b, ort((400, gans.SITZ_BODEN)), ort(a["glut"]), ort(a["mund"])

    def _bau_tanz(self, i):
        ph = (i + 0.5) / TANZ_BILDER                              # zwei Schläge: hin und her
        puls = math.exp(-5.0 * ((ph * 2) % 1.0))
        f = pygame.Surface((800, 480), pygame.SRCALPHA)
        gans._gans(f, i * 0.37, puls, ph)
        r = gans.TANZ_RECHTECK
        m = self._gans_mass()
        b = pygame.transform.smoothscale(f.subsurface(r), (max(1, int(r.w * m)), max(1, int(r.h * m))))
        return b, ((400 - r.x) * m, (gans.TANZ_BODEN - r.y) * m)

    def _bau_tier(self, name, neigung, hoch):
        roh = waldtiere.pose(name, neigung, hoch)
        hoehe = next(h for n, _, _, h, _, _ in TIER_PLAETZE if n == name)
        bb = self._bild(("tier-mass", name), lambda: waldtiere.pose(name, 1, 1).get_bounding_rect().h)
        m = hoehe * self.ky / max(1, bb)
        b = pygame.transform.smoothscale(roh, (max(1, int(roh.get_width() * m)), max(1, int(roh.get_height() * m))))
        return b, (waldtiere.FUSS[0] * m, waldtiere.FUSS[1] * m)

    def _bau_kegel(self, k, w):
        """Lichtkegel von oben (additiv aufgelegt): weich, warm, kein Blau"""
        qx, farbe = KEGEL[k]
        winkel = -0.42 + 0.84 * w / (KEGEL_WINKEL - 1)
        lang = self.L(205)
        quelle = self.P(qx, -8)
        breit = self.L(30)
        mitte = (quelle[0] + math.sin(winkel) * lang, quelle[1] + math.cos(winkel) * lang)
        ex, ey = math.cos(winkel), -math.sin(winkel)
        x0 = int(min(quelle[0], mitte[0] - breit) - 2)
        x1 = int(max(quelle[0], mitte[0] + breit) + 2)
        y0, y1 = int(quelle[1]), int(max(quelle[1], mitte[1] + breit * 0.4) + 2)
        fl = pygame.Surface((max(1, x1 - x0), max(1, y1 - y0)))
        fl.fill((0, 0, 0))
        for stufe, (br, st) in enumerate(((1.0, 0.05), (0.7, 0.05), (0.42, 0.06))):
            f_ = tuple(int(c * (st * (stufe + 1))) for c in farbe)
            pts = [(quelle[0] - x0, quelle[1] - y0), (mitte[0] - ex * breit * br - x0, mitte[1] - ey * breit * br - y0),
                   (mitte[0] + ex * breit * br - x0, mitte[1] + ey * breit * br - y0)]
            pygame.draw.polygon(fl, f_, pts)
        return fl, (x0, y0)

    def _kegel(self, s, t, pf):
        ph, puls = self._takt()
        for k in range(len(KEGEL)):
            w = int(round((0.5 + 0.5 * math.sin(t * (0.45 + 0.12 * k) + k * 2.1)) * (KEGEL_WINKEL - 1)))
            fl, pos = self._bild(("kegel", k, w), lambda k=k, w=w: self._bau_kegel(k, w))
            s.blit(fl, pos, special_flags=pygame.BLEND_RGB_ADD)
            if puls > 0.5 and pf > 0.8:                         # auf dem Schlag noch einmal heller
                s.blit(fl, pos, special_flags=pygame.BLEND_RGB_ADD)

    # -------------------------------------------------------------- die Gans
    def _gans(self, s, t, jetzt, pf):
        sitz = self.P(*GANS_SITZ)
        if pf <= 0:
            self._gans_ruhig(s, t, jetzt, sitz)
            return
        mitte = self.P(*GANS_TANZ)
        weg = min(1.0, pf * 1.5)
        weg = weg * weg * (3 - 2 * weg)
        x = sitz[0] + (mitte[0] - sitz[0]) * weg
        y = sitz[1] + (mitte[1] - sitz[1]) * weg
        if 0 < weg < 1:
            y -= self.L(3) * abs(math.sin(math.pi * self.viertel))  # hüpft hinüber
        i = int((self.viertel % 2.0) / 2.0 * TANZ_BILDER) % TANZ_BILDER
        b, (ax, ay) = self._bild(("tanz", i), lambda: self._bau_tanz(i))
        if weg < 1:                                               # vorn am Ufer ist sie größer: unterwegs passend wachsen/schrumpfen
            f = 1.0 + (GANS_SITZ_HOEHE / GANS_HOEHE - 1.0) * (1.0 - weg)
            if f > 1.01:
                b = pygame.transform.smoothscale(b, (int(b.get_width() * f), int(b.get_height() * f)))
                ax, ay = ax * f, ay * f
        if weg < 1 and self.party_richtung > 0:                   # auf dem Weg zur Mitte schaut sie nach links
            b = pygame.transform.flip(b, True, False)
            ax = b.get_width() - ax
        s.blit(b, (int(x - ax), int(y - ay)))

    def _gans_ruhig(self, s, t, jetzt, sitz):
        zug = t % 17.0 if self.joint else 99.0                    # alle 17 s ein gemütlicher Zug
        if t > self.gans_pose_bis:
            self.gans_pose = self.rnd.choice([0, 0, 0, 1, 1, 2, 2, 3])
            self.gans_pose_bis = t + self.rnd.uniform(4.0, 9.0)
        pose = 0 if 9.0 < zug < 12.5 else self.gans_pose
        blinzeln = (t % 4.3) < 0.16 and pose != 3
        b, (ax, ay), glut, mund = self._bild(("sitz", pose, blinzeln, self.joint), lambda: self._bau_sitz(pose, blinzeln, self.joint))
        x0, y0 = int(sitz[0] - ax), int(sitz[1] - ay)
        s.blit(b, (x0, y0))
        if not self.joint or glut is None:
            return
        gx, gy = x0 + glut[0], y0 + glut[1]
        zieht = max(0.0, math.sin((zug - 9.6) / 1.4 * math.pi)) if 9.6 < zug < 11.0 else 0.0
        h = 0.7 + 0.15 * math.sin(t * 3.1) + 0.3 * zieht
        _leuchten(s, (255, 110, 20), (gx, gy), self.L(3.2 + 2.4 * zieht), min(1.0, h))
        pygame.draw.circle(s, _mix((200, 60, 20), (255, 220, 120), min(1.0, h - 0.3 + 0.3 * zieht)), (int(gx), int(gy)), max(2, int(self.L(0.9))))
        if jetzt > self.rauch_naechst and len(self.rauch) < 14:   # dünner Faden von der Glut
            self.rauch_naechst = jetzt + 0.5
            self.rauch.append([gx, gy - self.L(0.8), jetzt, 0.5, self.rnd.uniform(-1, 1)])
        runde = int(t // 17.0)
        if 11.8 < zug and self.ausgeatmet != runde and mund is not None:   # … und dann gemütlich Kringel ausatmen
            self.ausgeatmet = runde
            mx, my = x0 + mund[0], y0 + mund[1]
            for k in range(3):
                self.rauch.append([mx - self.L(2) * k, my - self.L(1) * k, jetzt + 0.35 * k, 1.0, self.rnd.uniform(-1, 1)])

    def _rauch(self, s, jetzt):
        rest = []
        for x, y, geb, gr, drift in self.rauch:
            alter = jetzt - geb
            if alter > 4.0:
                continue
            rest.append([x, y, geb, gr, drift])
            if alter < 0:
                continue
            f = alter / 4.0
            rx = x + drift * self.L(3) * alter + self.L(1.5) * math.sin(alter * 1.7 + drift * 3)
            ry = y - self.L(4.5) * alter
            radius = max(2, int(self.L((0.9 + 2.6 * f) * (1.6 if gr >= 1 else 1.0))))
            staerke = int(round((1 - f) * (8 if gr >= 1 else 6)))
            if staerke <= 0:
                continue
            ring = self._bild(("rauch", radius, staerke, gr >= 1), lambda: _rauch_ring(radius, staerke, gr >= 1))
            s.blit(ring, (int(rx) - ring.get_width() // 2, int(ry) - ring.get_height() // 2))
        self.rauch = rest

    # -------------------------------------------------------------- die Waldtiere tanzen mit
    def _tiere(self, s, pf):
        ph, puls = self._takt()
        neigung = 1 if int(self.viertel) % 2 else -1
        hoch = 0 if ph < 0.28 else 1
        sprung = self.L(2.6) * math.sin(math.pi * min(1.0, max(0.0, (ph - 0.25) / 0.75)))
        for name, x, y, _, von, spaet in TIER_PLAETZE:
            f = max(0.0, min(1.0, (pf - spaet) / (1.0 - spaet)))
            if f <= 0:
                continue
            f = f * f * (3 - 2 * f)
            if name == "eule":                                   # die Eule sitzt oben auf dem äußersten Stapel rechts
                sx, sy = self.spitzen[-1]
                d = self.versatz[-1]
                ziel = self.P(sx, sy)
                start = self.P(400, -20)
                px = start[0] + (ziel[0] - start[0]) * f + d[0]
                py = start[1] + (ziel[1] - start[1]) * f + d[1] - self.L(6) * math.sin(math.pi * f)
                hop = 0.0
            else:
                ziel = self.P(x, y)
                start = self.P(von, y)
                px = start[0] + (ziel[0] - start[0]) * f
                py = ziel[1]
                hop = sprung
            b, (ax, ay) = self._bild(("tier", name, neigung, hoch), lambda n=name: self._bau_tier(n, neigung, hoch))
            s.blit(b, (int(px - ax), int(py - ay - hop)))

    def _sterne(self, s, t):
        for x, y, r, dauer, ph in self.sterne:
            h = 0.25 + 0.65 * (0.5 + 0.5 * math.sin(t * 2 * math.pi / dauer + ph))
            pygame.draw.circle(s, _mix(HIMMEL, MOND, h), self._ip(x, y), max(1, int(round(self.L(r)))))

    def _schnuppe(self, s, t, pf=0.0):
        """Hin und wieder eine Sternschnuppe: zieht schräg nach unten über den Himmel und verglüht, bevor sie die Boxen
        erreicht. Nur ein paar Linien je Bild, solange sie fliegt – sonst kostet sie nichts."""
        if self.schnuppe is None:
            if t < self.schnuppe_naechst:
                return
            r = self.rnd
            rechts = r.random() < 0.5
            weit = r.uniform(80, 140)
            x = r.uniform(10, 370 - weit) if rechts else r.uniform(10 + weit, 370)
            xe = x + (weit if rechts else -weit)
            unter = [sy for sx, sy in self.spitzen if min(x, xe) - 30 < sx < max(x, xe) + 30] or [60.0]
            oben = min(unter) - 6                                   # verglüht, bevor sie eine Box erreicht
            y = r.uniform(3, max(3.5, min(16.0, oben - 8)))
            dy = max(1.0, min(weit * r.uniform(0.3, 0.5), oben - y))
            self.schnuppe = (t, x, y, xe - x, dy, r.uniform(1.0, 1.5))
            self.schnuppen += 1
            self.schnuppe_naechst = t + (r.uniform(4, 11) if pf > 0.5 else r.uniform(9, 24))
        t0, x, y, dx, dy, dauer = self.schnuppe
        u = (t - t0) / dauer
        if u >= 1.0 or u < 0:
            self.schnuppe = None
            return
        hell = min(1.0, u * 6.0) * min(1.0, (1.0 - u) / 0.45)        # flammt auf, verglüht in der zweiten Hälfte
        kopf = u ** 0.8                                             # schnell los, sanft verglühen
        schweif = 0.38
        teile = 8
        dicke = max(1, int(round(self.L(1.5))))
        for i in range(teile):
            a = max(0.0, kopf - schweif * (i + 1) / teile)
            b = max(0.0, kopf - schweif * i / teile)
            if b <= a:
                continue
            h = hell * (1.0 - i / teile) ** 1.4
            farbe = _mix(HIMMEL, (255, 236, 190), h)
            pygame.draw.line(s, farbe, self._ip(x + dx * a, y + dy * a), self._ip(x + dx * b, y + dy * b), dicke if i < 3 else 1)
        if hell > 0.15:
            k_ = self.P(x + dx * kopf, y + dy * kopf)
            _leuchten(s, (255, 220, 150), k_, self.L(5.0), 0.75 * hell)
            pygame.draw.circle(s, _mix(HIMMEL, (255, 248, 225), hell), (int(k_[0]), int(k_[1])), max(1, int(round(self.L(1.2)))))

    def _membranen(self, s, puls, pegel, pf=0.0):
        if pf > 0:                                             # Party: die Membranen pumpen kräftig, der Riese schickt Druckringe
            _, p2 = self._takt()
            puls = max(puls, p2 * pf)
        for (cx, cy, r, art), si_ in zip(self.treiber, self.treiber_stapel):
            staerke = {"riese": 1.0, "sub": 0.8, "mid": 0.35, "line": 0.25}[art]
            self._treiber(s, cx, cy, r, puls * staerke * (0.35 + 0.65 * pegel) * (1 + 1.3 * pf), art, d=self.versatz[si_])
        if pf > 0.2:
            cx, cy, r, _ = next(d for d in self.treiber if d[3] == "riese")
            ph, _ = self._takt()
            x, y = self.P(cx, cy)
            rr = self.L(r) * (1.02 + 0.5 * ph)
            pygame.draw.circle(s, _mix(KAB, GOLD, 0.55 * (1 - ph) * pf), (int(x), int(y)), int(rr), max(1, int(self.L(0.8))))

    def _kugel(self, s, t, musik):
        kx, ky = self.kugel
        x, y = self.P(kx, ky - 10)
        x, y = x + self.versatz[self.riese_i][0], y + self.versatz[self.riese_i][1]
        R = self.L(4.5)
        pygame.draw.circle(s, (166, 154, 138), (int(x), int(y)), int(R))
        dreh = t * (1.6 if musik else 0.25)
        for i in range(6):                                  # Facetten: Streifen, die beim Drehen wandern
            a = dreh + i * math.pi / 3
            fx = x + math.cos(a) * R * 0.6
            if math.sin(a) > 0:
                for j in (-1, 0, 1):
                    pygame.draw.circle(s, (210, 198, 178) if (i + j) % 2 else (120, 110, 98), (int(fx), int(y + j * R * 0.5)), max(1, int(R * 0.18)))
        pygame.draw.circle(s, (90, 74, 54), (int(x), int(y)), int(R), 1)

    def _kugellicht(self, s, t, puls, pegel, pf=0.0):
        """Discokugel wirft ein paar Lichtpunkte auf die Wand – in der Party viele, bis auf Ufer und Wasser"""
        n = 6 + int(round(12 * pf))
        if pf > 0:
            puls = max(puls, self._takt()[1] * pf)
        for i in range(n):
            a = t * (0.35 + 0.25 * pf) + i * (1.047 if i < 6 else 0.83)
            x = 190 + math.cos(a) * (70 + 40 * math.sin(i * 1.7) + (60 if i >= 6 else 0))
            y = 92 + math.sin(a * 1.3 + i) * (34 if i < 6 else 70)
            farbe = (GOLD2, B.ROSA, CHAMP, B.GLUT)[i % 4]
            _leuchten(s, farbe, self.P(x, y), self.L(5.5 + 1.5 * pf), 0.3 + 0.6 * puls + 0.2 * pegel)
            pygame.draw.circle(s, _mix(KAB, farbe, 0.3 + 0.5 * puls), self._ip(x, y), max(1, int(self.L(0.8))))

    def _lichterkette(self, s, t, puls, pegel, musik, pf=0.0):
        n = int(self.viertel)
        _, p2 = self._takt()
        for i, (x, y, farbe, ph) in enumerate(self.lampen):
            if pf > 0.3:                                       # Party: ein Lauflicht im Takt, alles pulsiert kräftig
                h = 0.3 + 0.7 * (1.0 if (i + n) % 3 == 0 else 0.35) * (0.45 + 0.55 * p2)
            elif musik:
                h = 0.35 + 0.65 * (puls if i % 2 == 0 else puls * 0.7 + 0.3 * pegel)
            else:
                h = 0.5 + 0.1 * math.sin(t * 0.6 + ph)
            p = self.P(x, y)
            _leuchten(s, farbe, p, self.L(4.5), h * 0.7)
            pygame.draw.circle(s, _mix(HIMMEL, farbe, 0.35 + 0.65 * h), (int(p[0]), int(p[1])), max(1, int(self.L(1.7))))

    def _kerze(self, s, t):
        kx, ky = self.kerze
        d = self.versatz[len(self.stapel) - 2]
        kx, ky = kx + d[0] / self.kx, ky + d[1] / self.ky
        fl = 1 + 0.12 * math.sin(t * 9.1) + 0.08 * math.sin(t * 13.7 + 1)
        neig = 0.6 * math.sin(t * 2.3)
        spitze = (kx + neig, ky - 9 - 5 * fl)
        pts = [self.P(*spitze), self.P(kx + 1.8, ky - 11), self.P(kx, ky - 9), self.P(kx - 1.8, ky - 11)]
        _leuchten(s, (255, 150, 40), self.P(kx, ky - 11), self.L(7), 0.45 * fl)
        pygame.draw.polygon(s, B.ORANGE, pts)
        pygame.draw.circle(s, B.GELB, self._ip(kx, ky - 10.6), max(1, int(self.L(0.9))))
        # Nachtfalter kreist um die Flamme
        a = t * 1.7
        fx, fy = kx + math.cos(a) * 7, ky - 14 + math.sin(a * 2) * 3
        flug = abs(math.sin(t * 18)) * 2.2 + 0.6
        for sg in (-1, 1):
            pygame.draw.polygon(s, (166, 154, 138), [self.P(fx, fy), self.P(fx + sg * 3, fy - flug), self.P(fx + sg * 3.2, fy + 1.2)])
        pygame.draw.circle(s, (120, 110, 98), self._ip(fx, fy), max(1, int(self.L(0.6))))

    def _halme(self, s, t, pegel):
        dicke = max(1, int(self.L(1.5)))
        for x0, h, lean, f, ph in self.halme:
            w = lean + 1.6 * math.sin(t * 0.8 + ph) + 1.2 * pegel * math.sin(t * 3 + ph)
            pygame.draw.lines(s, f, False, [self.P(x0, 178), self.P(x0 + w * 0.4, 178 - h / 2), self.P(x0 + w, 178 - h)], dicke)
        for x, h in self.kolben:
            w = 1.2 * math.sin(t * 0.7 + x)
            pygame.draw.line(s, HALM, self.P(x, 180), self.P(x + w, 180 - h), max(1, int(self.L(1.2))))
            kx, ky = self.P(x + w - 1.6, 180 - h - 2)
            pygame.draw.rect(s, KOLBEN, pygame.Rect(int(kx), int(ky), max(2, int(self.L(4.2))), max(3, int(10 * self.ky))), border_radius=max(1, int(self.L(2))))

    def _wasser(self, s, t, puls, pegel, musik):
        tx, ty, rx, ry = self.teich
        mx = self.P(352, 0)[0]
        # Mond im Wasser
        spx = tx + (mx - tx) * 0.7
        pygame.draw.ellipse(s, _mix(WASSER, MOND, 0.22 + 0.06 * math.sin(t * 0.8)), pygame.Rect(spx - self.L(7), ty - ry * 0.62, self.L(14), self.L(3)))
        # leise Wellenlinien
        for k in range(4):
            yy = ty - ry * 0.25 + k * ry * 0.22
            x0 = tx - rx * (0.55 - 0.08 * k) + self.L(6) * math.sin(t * 0.4 + k)
            pygame.draw.line(s, _mix(WASSER, (90, 106, 70), 0.35), (x0, yy), (x0 + rx * 0.3, yy), 1)
        if musik:                                           # vor der Wand kräuselt sich das Wasser im Takt
            amp = self.L(0.3 + 1.2 * puls)
            for k in range(3):
                yy = ty - ry * (0.74 - k * 0.15)
                breite = rx * (0.55 + 0.12 * k)
                pts = []
                for i in range(31):
                    xx = tx - breite + 2 * breite * i / 30
                    pts.append((xx, yy + amp * math.sin(i * 0.7 - t * 4 + k * 1.3) * math.sin(math.pi * i / 30)))
                pygame.draw.lines(s, _mix(WASSER, (120, 130, 86), 0.2 + 0.45 * puls * (1 - k * 0.25)), False, pts, 1)

    def _blaetter(self, s, t):
        for x, y, a, b, bluete, ph in self.blaetter:
            xx = x + 3 * math.sin(t * 0.07 + ph)
            yy = y + 0.6 * math.sin(t * 0.3 + ph)
            self._oval(s, (44, 66, 36), (xx, yy), a, b)
            self._oval(s, BLATT, (xx, yy), a, b, 0, 1)
            pygame.draw.polygon(s, WASSER, [self.P(xx, yy), self.P(xx + a, yy - b * 0.5), self.P(xx + a, yy + b * 0.2)])
            if bluete:
                for w_ in range(5):
                    an = w_ * 1.256 + t * 0.05
                    self._oval(s, SEEROSE, (xx + math.cos(an) * 1.8, yy - 2.5 + math.sin(an) * 0.9), 1.9, 1.3)
                pygame.draw.circle(s, SEEROSE_MITTE, self._ip(xx, yy - 2.7), max(1, int(self.L(1))))

    def _spritzer(self, s, jetzt):
        rest = []
        for x, y, geb, gr in self.spritzer:
            alter = (jetzt - geb) / 2.2
            if 0 <= alter < 1:
                rest.append((x, y, geb, gr))
                for k in range(2):
                    a2 = alter - k * 0.25
                    if a2 > 0:
                        r = gr * (2 + a2 * 10)
                        self._oval(s, _mix((120, 130, 86), WASSER, a2), (x, y), r, r * 0.3, 0, 1)
        self.spritzer = rest

    def _ente(self, s, t, jetzt):
        """Die Ente aus dem Mischpult (ZynSimple): schwimmt hin und her, wendet weich, wippt – und taucht ab und zu den Kopf ein."""
        tx, ty, rx, ry = self.teich
        u = B.U
        lauf = math.sin(t * ENTE_TEMPO)
        ex = tx + lauf * rx * 0.62
        k_ = max(-1.0, min(1.0, math.cos(t * ENTE_TEMPO) * 5))     # wendet weich: dreht sich durch, statt umzuklappen
        ey = ty - ry * 0.1 + 2 * u * math.sin(t * 1.7)
        self.ente_xy = (ex, ey)
        if t > self.ente_tauch_naechst:
            self.ente_tauch = t
            self.ente_tauch_naechst = t + 22 + self.rnd.uniform(0, 26)
        tauch = t - self.ente_tauch
        tief = math.sin(tauch / 1.8 * math.pi) if 0 <= tauch < 1.8 and self.ente_tauch > 0 else 0.0
        if 0.5 < tauch < 1.8 and self.ente_gespritzt != self.ente_tauch:
            self.ente_gespritzt = self.ente_tauch
            self.spritzer.append(((ex - self.x0) / self.kx + k_ * 20 / KX, (ey - self.y0) / self.ky + 2, jetzt, 0.6))
        # Bugwelle: alle 0,4 s ein kleines V an fester Stelle, das 3 s lang aufgeht und verblasst (springt nicht)
        if jetzt - self.ente_welle > 0.4 or jetzt < self.ente_welle:
            self.ente_welle = jetzt
            self.ente_spur.append((ex - k_ * 24 * u, ey + 6 * u, jetzt))
        self.ente_spur = [p for p in self.ente_spur if 0 <= jetzt - p[2] < 3.0][-10:]
        for px, py, tt in self.ente_spur:
            alt = (jetzt - tt) / 3.0
            br = (6 + alt * 26) * u
            pygame.draw.lines(s, _mix((90, 106, 70), WASSER, alt), False, [(px - k_ * br, py + alt * 3 * u), (px, py), (px - k_ * br, py - alt * 1 * u)], 1)

        def E(dx, dy):
            return (ex + dx * u, ey + dy * u)

        def oval(farbe, x1, y1, x2, y2):
            a, b = E(x1, y1), E(x2, y2)
            pygame.draw.ellipse(s, farbe, pygame.Rect(min(a[0], b[0]), min(a[1], b[1]), abs(b[0] - a[0]), abs(b[1] - a[1])))

        oval((22, 32, 22), -24, 4, 24, 10)                                         # Spiegelung
        schwanz = 8 * tief                                                          # beim Eintauchen kippt der Schwanz hoch
        oval(ENTE, -22, -14, 20, 8)                                                 # Körper
        pygame.draw.polygon(s, ENTE, [E(-k_ * 22, -6), E(-k_ * 30, -14 - schwanz), E(-k_ * 18, -2)])   # Schwanz
        oval(ENTE2, -k_ * 6 - 8, -10, -k_ * 6 + 10, -1)                             # Flügel
        hx, hy = k_ * (16 + 6 * tief), -22 + 1.5 * math.sin(t * 0.9) + 24 * tief
        if tief < 0.7:
            oval(ENTE, hx - 9, hy - 9, hx + 9, hy + 9)                              # Kopf
            pygame.draw.polygon(s, SCHNABEL, [E(hx + k_ * 7, hy - 1), E(hx + k_ * 17, hy + 2), E(hx + k_ * 7, hy + 4)])   # Schnabel
            oval((26, 20, 16), hx + k_ * 3 - 1.6, hy - 4, hx + k_ * 3 + 1.6, hy - 1)     # Auge
            oval((231, 150, 150), hx + k_ * 1 - 2.2, hy + 1, hx + k_ * 1 + 2.2, hy + 3.4)   # Bäckchen
            if tief > 0.15:                                                         # Wasserlinie über dem Hals
                pygame.draw.line(s, WASSER_LINIE, E(hx - 10, 6), E(hx + 10, 6), 1)
        else:
            oval(ENTE, hx - 9, 2, hx + 9, 8)

    def _frosch(self, s, t, jetzt, puls, musik):
        fx, fy = 58.0, 206.0
        if self.party_f > 0 and self.frosch_sprung is None:   # Party: der Frosch hüpft im Takt mit
            ph, _ = self._takt()
            fy -= 5.0 * self.party_f * math.sin(math.pi * ph)
        if t > self.frosch_naechst and self.frosch_sprung is None:
            self.frosch_sprung = t
        im_wasser = False
        if self.frosch_sprung is not None:
            st = t - self.frosch_sprung
            ziel = (82.0, 214.0)
            if st < 0.6:                                     # hinein
                f = st / 0.6
                fx, fy = fx + (ziel[0] - fx) * f, fy + (ziel[1] - fy) * f - 14 * math.sin(f * math.pi)
            elif st < 3.8:
                if self.frosch_gespritzt != self.frosch_sprung:
                    self.frosch_gespritzt = self.frosch_sprung
                    self.spritzer.append((ziel[0], ziel[1] + 2, jetzt, 0.9))
                fx, fy = ziel
                im_wasser = True
            elif st < 4.4:                                   # wieder heraus
                f = (st - 3.8) / 0.6
                fx, fy = ziel[0] + (fx - ziel[0]) * f, ziel[1] + (fy - ziel[1]) * f - 12 * math.sin(f * math.pi)
            else:
                self.frosch_sprung = None
                self.frosch_naechst = t + 45 + self.rnd.uniform(0, 50)
        nick = 1.2 * puls if musik else 0.0
        if im_wasser:                                        # nur die Augen schauen heraus
            for sx in (-3.5, 3.5):
                pygame.draw.circle(s, FROSCH, self._ip(fx + sx, fy - 1), max(1, int(self.L(2.1))))
                pygame.draw.circle(s, (11, 9, 8), self._ip(fx + sx, fy - 1.3), max(1, int(self.L(0.9))))
            return
        self._oval(s, FROSCH2, (fx - 6, fy + 3), 3, 1.4)
        self._oval(s, FROSCH2, (fx + 6, fy + 3), 3, 1.4)
        self._oval(s, FROSCH, (fx, fy + nick * 0.3), 7, 4.5)
        self._oval(s, (110, 160, 80), (fx, fy + 1.6 + nick * 0.3), 4, 2)          # heller Bauch
        blinzeln = (t % (self.frosch_blinzeln + 3.1)) < 0.18
        for sx in (-3.5, 3.5):
            pygame.draw.circle(s, FROSCH, self._ip(fx + sx, fy - 4 + nick), max(1, int(self.L(2.3))))
            if blinzeln:
                pygame.draw.line(s, (11, 9, 8), self.P(fx + sx - 1.2, fy - 4.2 + nick), self.P(fx + sx + 1.2, fy - 4.2 + nick), 1)
            else:
                pygame.draw.circle(s, (11, 9, 8), self._ip(fx + sx, fy - 4.3 + nick), max(1, int(self.L(1))))
                pygame.draw.circle(s, CHAMP, self._ip(fx + sx - 0.4, fy - 4.8 + nick), max(1, int(self.L(0.35))))
        pygame.draw.lines(s, BLATT2, False, [self.P(fx - 3, fy - 0.5 + nick), self.P(fx, fy + 1.2 + nick), self.P(fx + 3, fy - 0.5 + nick)], 1)
        self._oval(s, (200, 120, 110), (fx - 4.6, fy + nick * 0.5), 1.1, 0.6)
        self._oval(s, (200, 120, 110), (fx + 4.6, fy + nick * 0.5), 1.1, 0.6)

    def _schilf(self, s, t):
        tx, ty, rx, ry = self.teich
        for seite in (-1, 1):
            for k in range(6):
                x = 190 + seite * (150 + k * 4.2)
                h = 26 + 7 * ((k * 37) % 5)
                w = 2.0 * math.sin(t * 0.9 + k * 0.7 + seite)
                pygame.draw.line(s, (74, 68, 38), self.P(x, 236), self.P(x + w, 236 - h), max(1, int(self.L(1.1))))
                if k % 2 == 0:
                    p = self.P(x + w - 1.4, 236 - h - 2)
                    pygame.draw.rect(s, (90, 58, 28), pygame.Rect(int(p[0]), int(p[1]), max(2, int(self.L(2.8))), max(3, int(8 * self.ky))), border_radius=max(1, int(self.L(1.4))))

    def _noten(self, s, jetzt, schlag, spielt, pegel):
        """ab und zu treibt eine kleine Note von der Wand zum Teich"""
        if spielt and pegel > 0.08 and schlag >= 0 and schlag != self.noten_schlag and schlag % 4 == 0:
            self.noten_schlag = schlag
            if len(self.noten) < 3 and self.rnd.random() < 0.35 + 0.3 * pegel:
                cx, cy, r, _ = self.rnd.choice([d for d in self.treiber if d[3] in ("sub", "riese")])
                self.noten.append([cx, cy - r * 0.3, self.rnd.uniform(-4, 4), self.rnd.uniform(7, 11), jetzt])
        rest = []
        for n in self.noten:
            alter = jetzt - n[4]
            if alter > 5.0:
                continue
            rest.append(n)
            x = n[0] + n[2] * alter + 3 * math.sin(alter * 2.2)
            y = n[1] + n[3] * alter
            h = min(1.0, alter * 2) * max(0.0, 1 - alter / 5.0)
            farbe = _mix(HIMMEL, GOLD2, 0.85 * h)
            self._oval(s, farbe, (x, y), 1.5, 1.1)
            pygame.draw.line(s, farbe, self.P(x + 1.3, y), self.P(x + 1.3, y - 5), max(1, int(self.L(0.7))))
            pygame.draw.line(s, farbe, self.P(x + 1.3, y - 5), self.P(x + 3.3, y - 3.6), max(1, int(self.L(0.7))))
        self.noten = rest

    def _gluehwuermchen(self, s, t, pegel):
        tempo = 1.0 + 0.8 * pegel
        for x, y, sp, ph, d in self.gluehw:
            xx = x + 9 * math.sin(t * 0.21 * tempo * (1 + sp) + ph) + 3 * math.sin(t * 0.9 * tempo + ph * 2)
            yy = y + 5 * math.sin(t * 0.17 * tempo * (1 + sp) + ph * 1.7)
            h = 0.3 + 0.7 * (0.5 + 0.5 * math.sin(t * 2 * math.pi / d * tempo + ph))
            h = min(1.0, h * (0.8 + 0.4 * pegel))
            p = self.P(xx, yy)
            _leuchten(s, B.GELB, p, self.L(5), 0.8 * h)
            pygame.draw.circle(s, _mix((60, 50, 10), (255, 240, 150), h), (int(p[0]), int(p[1])), max(1, int(self.L(1.0))))


# ---------------------------------------------------------------------------------------------------------
# Tastenlicht im Ruhebild: ein weiches Licht wandert über die 20 Tasten, die Nachbarn glimmen mit;
# bei Musik pulsiert es dezent im Takt. (Wird nur über steuerung.karte() benutzt – die eine Licht-Quelle.)
# ---------------------------------------------------------------------------------------------------------
LICHT_FARBEN = ((210, 140, 30), (200, 90, 20), (190, 60, 70))     # Gold, Glut, Rosa – je nach Zeit sanft gemischt


def tasten_licht(raster, t, puls=0.0, pegel=0.0):
    """→ {Taste: (r, g, b)} – raster = 5 Reihen × 4 Tasten (wie auf dem V5)"""
    sx = 1.5 + 1.5 * math.sin(t * 0.23)
    sy = 2.0 + 2.0 * math.sin(t * 0.17 + 1.1)
    m = (math.sin(t * 0.05) + 1) / 2
    stufe = t / 40.0
    c0, c1 = LICHT_FARBEN[int(stufe) % 3], LICHT_FARBEN[(int(stufe) + 1) % 3]
    basis = tuple(c0[i] + (c1[i] - c0[i]) * (stufe % 1) for i in range(3))
    aus = {}
    for zi, reihe in enumerate(raster):
        for si, name in enumerate(reihe):
            d2 = (si - sx) ** 2 + (zi - sy) ** 2
            f = 0.05 + 0.85 * math.exp(-d2 / 0.9) + 0.03 * m + pegel * (0.06 + 0.22 * puls) * math.exp(-d2 / 3.0)
            f = max(0.03, min(1.0, f))
            aus[name] = (int(basis[0] * f), int(basis[1] * f), int(basis[2] * f))
    return aus


PARTY_FARBEN = ((210, 140, 30), (220, 90, 10), (200, 40, 80), (190, 30, 20), (200, 170, 10))   # Gold, Orange, Rosa, Rot, Gelb


def tasten_licht_party(raster, viertel, pegel=1.0):
    """Party-Ruhebild: ein kräftiges Lauflicht im Takt – jeder Schlag eine Reihe weiter (und eine Farbe weiter), die Reihe
    blitzt auf dem Schlag auf, die Nachbarn glühen nach; auf der Eins des Takts blitzen alle kurz mit. Kein Blau.
    → {Taste: (r, g, b)}"""
    n = int(viertel)
    ph = viertel % 1.0
    puls = math.exp(-4.0 * ph)
    reihen = len(raster)
    weg = n % (2 * reihen - 2)                                  # hin und zurück: 0 1 2 3 4 3 2 1 …
    an = weg if weg < reihen else 2 * reihen - 2 - weg
    farbe = PARTY_FARBEN[n % len(PARTY_FARBEN)]
    nach = PARTY_FARBEN[(n - 1) % len(PARTY_FARBEN)]
    eins = n % 4 == 0
    stark = 0.55 + 0.45 * max(0.0, min(1.0, pegel))
    aus = {}
    for zi, reihe in enumerate(raster):
        for si, name in enumerate(reihe):
            d = abs(zi - an)
            if d == 0:
                f, c = 0.45 + 0.55 * puls, farbe
            elif d == 1:
                f, c = 0.12 + 0.18 * puls, nach
            else:
                f, c = 0.05, nach
            if eins:
                f = max(f, 0.35 * puls)
            if (si + n) % 4 == 0:                               # ein Funke wandert in jeder Reihe mit
                f = min(1.0, f + 0.15 * puls)
            f *= stark
            aus[name] = (int(c[0] * f), int(c[1] * f), int(c[2] * f))
    return aus
