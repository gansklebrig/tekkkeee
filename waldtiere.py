# -*- coding: utf-8 -*-
"""
Tekk-Maschine – die kleinen Waldtiere, die im Party-Ruhebild vor der Boxenwand mittanzen: Igel, Fuchs, Hase, Eichhörnchen
und eine Eule (sitzt oben auf einer Box). Warme Farben, kein Blau, Kulleraugen.

Jedes Tier wird in vier Posen gezeichnet (nach links / rechts geneigt × in die Knie / Arme hoch) – einmal, auf eine kleine
Fläche, die das Ruhebild dann nur noch verschiebt. Gezeichnet wird auf einer Leinwand von 120 × 140 Punkten, die Füße stehen
unten in der Mitte (60, 136).

  bild = pose(name, neigung, hoch)      # neigung -1 | 1, hoch 0 (in die Knie) | 1 (Arme hoch) → Fläche mit Alpha
"""
import math

import pygame

LEINWAND = (120, 140)
FUSS = (60, 136)
AUGE, GLANZ, NASE = (30, 22, 18), (255, 250, 240), (40, 28, 22)
BACKE = (236, 150, 140)


def _oval(s, farbe, mitte, a, b, winkel=0.0, n=24):
    c, si = math.cos(winkel), math.sin(winkel)
    pts = []
    for i in range(n):
        w = i * 2 * math.pi / n
        x, y = a * math.cos(w), b * math.sin(w)
        pts.append((mitte[0] + x * c - y * si, mitte[1] + x * si + y * c))
    pygame.draw.polygon(s, farbe, pts)


def _augen(s, x, y, abstand, gross=5.0, zu=False):
    for sx in (-1, 1):
        ax = x + sx * abstand
        if zu:
            pygame.draw.arc(s, AUGE, pygame.Rect(int(ax - gross), int(y - gross * 0.6), int(2 * gross), int(gross * 1.4)), 0.2, math.pi - 0.2, 2)
        else:
            _oval(s, AUGE, (ax, y), gross * 0.8, gross)
            pygame.draw.circle(s, GLANZ, (int(ax + gross * 0.25), int(y - gross * 0.4)), max(1, int(gross * 0.35)))


def _backen(s, x, y, abstand):
    for sx in (-1, 1):
        _oval(s, BACKE, (x + sx * abstand, y), 3.6, 2.2)


def _arme(s, farbe, pfote, schulter_l, schulter_r, hoch, neigung, laenge=20, dicke=6):
    """Ärmchen: oben = jubeln (winken im Takt), unten = locker angewinkelt"""
    for sx, sch in ((-1, schulter_l), (1, schulter_r)):
        if hoch:
            w = -math.pi / 2 + sx * 0.55 + 0.25 * neigung
        else:
            w = math.pi / 2 + sx * 0.9
        hand = (sch[0] + math.cos(w) * laenge, sch[1] + math.sin(w) * laenge)
        pygame.draw.line(s, farbe, sch, hand, dicke)
        pygame.draw.circle(s, pfote, (int(hand[0]), int(hand[1])), int(dicke * 0.75))


# ---------------------------------------------------------------------------------------------------------
def igel(s, neigung, hoch):
    stachel, stachel2, fell, fuss = (104, 72, 44), (138, 98, 60), (224, 192, 150), (150, 110, 76)
    dy = 0 if hoch else 5
    mx, my = 60 + 3 * neigung, 104 + dy
    for sx in (-1, 1):
        _oval(s, fuss, (60 + sx * 14, 132), 8, 4)
    # Stachelkleid: Zacken rund um den Rücken
    pts = []
    for i in range(23):
        w = math.pi * (0.92 + 1.16 * i / 22)
        r = 44 if i % 2 == 0 else 33
        pts.append((mx + math.cos(w) * r, my + 4 + math.sin(w) * r * 0.86))
    pts += [(mx + 36, my + 22), (mx - 36, my + 22)]
    pygame.draw.polygon(s, stachel, pts)
    _oval(s, stachel2, (mx, my + 2), 31, 26)
    for i in range(9):                                       # helle Stachelspitzen innen
        w = math.pi * (1.05 + 0.9 * i / 8)
        pygame.draw.line(s, stachel, (mx + math.cos(w) * 16, my + 4 + math.sin(w) * 14), (mx + math.cos(w) * 29, my + 4 + math.sin(w) * 25), 3)
    # Gesicht und Bauch
    _oval(s, fell, (mx, my + 14), 24, 20)
    fx, fy = mx + 2 * neigung, my + 8
    _arme(s, fuss, NASE, (mx - 24, my + 18), (mx + 24, my + 18), hoch, neigung, laenge=15, dicke=6)
    _augen(s, fx, fy - 2, 9, 4.6)
    _backen(s, fx, fy + 6, 14)
    _oval(s, fell, (fx, fy + 8), 7, 5)
    _oval(s, NASE, (fx, fy + 5), 3.4, 2.6)
    pygame.draw.arc(s, NASE, pygame.Rect(int(fx - 5), int(fy + 6), 10, 7), math.pi + 0.5, 2 * math.pi - 0.5, 2)


def fuchs(s, neigung, hoch):
    fell, dunkel, weiss, pfote = (228, 112, 40), (178, 78, 26), (248, 236, 218), (70, 42, 26)
    dy = 0 if hoch else 6
    kx = 60 + 7 * neigung
    # buschiger Schwanz, wedelt gegen die Neigung
    w = 0.55 * neigung
    _oval(s, dunkel, (60 - 22 * neigung + 2, 104 + dy), 12, 27, w)
    _oval(s, fell, (60 - 22 * neigung, 102 + dy), 11, 26, w)
    _oval(s, weiss, (60 - 22 * neigung + math.sin(w) * 22, 102 + dy - math.cos(w) * 22), 7, 7)
    for sx in (-1, 1):                                       # Beinchen
        pygame.draw.line(s, dunkel, (60 + sx * 8, 118 + dy), (60 + sx * 10, 134), 7)
        _oval(s, pfote, (60 + sx * 11, 134), 6, 3.5)
    _oval(s, fell, (60 + 2 * neigung, 106 + dy), 19, 22)
    _oval(s, weiss, (60 + 2 * neigung, 112 + dy), 11, 15)
    _arme(s, fell, pfote, (46 + 3 * neigung, 94 + dy), (74 + 3 * neigung, 94 + dy), hoch, neigung, laenge=19, dicke=6)
    hy = 66 + dy
    for sx in (-1, 1):                                       # spitze Ohren mit dunklen Spitzen
        ohr = [(kx + sx * 8, hy - 12), (kx + sx * 22, hy - 38), (kx + sx * 25, hy - 8)]
        pygame.draw.polygon(s, fell, ohr)
        pygame.draw.polygon(s, pfote, [(kx + sx * 19, hy - 30), (kx + sx * 22, hy - 38), (kx + sx * 24, hy - 27)])
        pygame.draw.polygon(s, (250, 210, 180), [(kx + sx * 12, hy - 13), (kx + sx * 20, hy - 30), (kx + sx * 21, hy - 12)])
    _oval(s, fell, (kx, hy), 24, 19)
    pygame.draw.polygon(s, weiss, [(kx - 23, hy + 2), (kx, hy + 18), (kx + 23, hy + 2), (kx + 10, hy + 6), (kx, hy + 4), (kx - 10, hy + 6)])
    _oval(s, weiss, (kx, hy + 12), 10, 7)
    _augen(s, kx, hy - 3, 9, 4.8)
    _oval(s, NASE, (kx, hy + 8), 3.6, 2.6)
    pygame.draw.arc(s, NASE, pygame.Rect(int(kx - 5), int(hy + 9), 10, 6), math.pi + 0.5, 2 * math.pi - 0.5, 2)


def hase(s, neigung, hoch):
    fell, hell, innen, pfote = (198, 166, 128), (240, 224, 200), (236, 160, 160), (226, 206, 178)
    dy = 0 if hoch else 6
    kx = 60 + 6 * neigung
    for sx in (-1, 1):
        _oval(s, pfote, (60 + sx * 12, 132), 10, 5)
    _oval(s, fell, (60 + 2 * neigung, 108 + dy), 20, 23)
    _oval(s, hell, (60 + 2 * neigung, 114 + dy), 12, 15)
    _arme(s, fell, pfote, (45 + 3 * neigung, 96 + dy), (75 + 3 * neigung, 96 + dy), hoch, neigung, laenge=18, dicke=6)
    hy = 70 + dy
    for sx in (-1, 1):                                       # lange Ohren: hoch = steil, in den Knien = sie wippen nach außen
        w = sx * (0.18 if hoch else 0.42) + 0.12 * neigung
        mitte = (kx + sx * 9 + math.sin(w) * 22, hy - 16 - math.cos(w) * 22)
        _oval(s, fell, mitte, 7, 24, w)
        _oval(s, innen, (mitte[0] + math.sin(w) * 2, mitte[1] + 2), 3.6, 17, w)
    _oval(s, fell, (kx, hy), 21, 19)
    _oval(s, hell, (kx, hy + 9), 11, 7)
    _augen(s, kx, hy - 3, 8, 4.8)
    _backen(s, kx, hy + 5, 13)
    pygame.draw.polygon(s, innen, [(kx - 3, hy + 4), (kx + 3, hy + 4), (kx, hy + 7)])
    for sx in (-1, 1):                                       # Schnurrhaare
        pygame.draw.line(s, (150, 128, 100), (kx + sx * 6, hy + 8), (kx + sx * 18, hy + 6), 1)
        pygame.draw.line(s, (150, 128, 100), (kx + sx * 6, hy + 9), (kx + sx * 17, hy + 12), 1)


def eichhoernchen(s, neigung, hoch):
    fell, dunkel, hell, pfote = (184, 90, 40), (140, 64, 28), (240, 208, 164), (110, 56, 26)
    dy = 0 if hoch else 6
    kx = 58 + 6 * neigung
    # großer, eingerollter Schwanz auf der Seite – schwingt im Takt
    sx_ = -1 if neigung > 0 else 1
    for i, (ox, oy, a, b) in enumerate(((22, 108, 12, 22), (30, 82, 13, 18), (24, 60, 12, 13), (12, 56, 8, 8))):
        _oval(s, dunkel if i % 2 else fell, (60 + sx_ * ox, oy + dy), a, b, sx_ * 0.3)
    for sx in (-1, 1):
        _oval(s, pfote, (58 + sx * 10, 133), 7, 4)
    _oval(s, fell, (58 + 2 * neigung, 110 + dy), 16, 21)
    _oval(s, hell, (58 + 2 * neigung, 115 + dy), 9, 14)
    _arme(s, fell, pfote, (46 + 3 * neigung, 100 + dy), (70 + 3 * neigung, 100 + dy), hoch, neigung, laenge=15, dicke=5)
    hy = 76 + dy
    for sx in (-1, 1):                                       # Ohren mit Pinseln
        pygame.draw.polygon(s, fell, [(kx + sx * 6, hy - 12), (kx + sx * 16, hy - 30), (kx + sx * 18, hy - 8)])
        pygame.draw.line(s, dunkel, (kx + sx * 16, hy - 30), (kx + sx * 19, hy - 36), 3)
    _oval(s, fell, (kx, hy), 18, 16)
    _oval(s, hell, (kx, hy + 7), 9, 6)
    _augen(s, kx, hy - 2, 7, 4.6)
    _backen(s, kx, hy + 5, 11)
    _oval(s, NASE, (kx, hy + 4), 2.6, 2)
    # eine Haselnuss in den Pfoten, wenn es in die Knie geht
    if not hoch:
        _oval(s, (160, 104, 50), (58 + 2 * neigung, 106 + dy), 5, 5)
        _oval(s, (120, 76, 36), (58 + 2 * neigung, 102 + dy), 5, 2.4)


def eule(s, neigung, hoch):
    fell, dunkel, bauch, gesicht, fuss = (132, 92, 56), (96, 64, 38), (206, 170, 120), (222, 196, 150), (226, 160, 60)
    dy = 0 if hoch else 3
    kx = 60 + 4 * neigung
    for sx in (-1, 1):                                       # Flügel: schlagen im Takt hoch
        w = sx * (1.0 if hoch else 0.25)
        _oval(s, dunkel, (60 + sx * 26 + sx * (8 if hoch else 0), 104 + dy - (12 if hoch else 0)), 9, 24, w)
    _oval(s, fell, (60, 102 + dy), 28, 32)
    _oval(s, bauch, (60, 112 + dy), 18, 20)
    for i in range(3):                                       # Federmuster auf dem Bauch
        for j in range(3 - i % 2):
            x = 50 + j * 10 + (5 if i % 2 else 0)
            pygame.draw.arc(s, (170, 132, 86), pygame.Rect(x - 3, 102 + dy + i * 8, 7, 5), math.pi, 2 * math.pi, 1)
    hy = 76 + dy
    for sx in (-1, 1):                                       # Federohren
        pygame.draw.polygon(s, fell, [(kx + sx * 10, hy - 14), (kx + sx * 22, hy - 30), (kx + sx * 24, hy - 8)])
    _oval(s, fell, (kx, hy), 26, 20)
    for sx in (-1, 1):                                       # Gesichtsschleier und große Bernstein-Augen
        _oval(s, gesicht, (kx + sx * 11, hy), 12, 12)
        pygame.draw.circle(s, (240, 182, 60), (int(kx + sx * 11), int(hy)), 8)
        pygame.draw.circle(s, AUGE, (int(kx + sx * 11 + neigung), int(hy + 1)), 5)
        pygame.draw.circle(s, GLANZ, (int(kx + sx * 11 + 2), int(hy - 2)), 2)
    pygame.draw.polygon(s, (214, 140, 50), [(kx - 4, hy + 8), (kx + 4, hy + 8), (kx, hy + 16)])
    for sx in (-1, 1):
        for k in (-3, 0, 3):
            pygame.draw.line(s, fuss, (60 + sx * 10 + k, 130 + dy), (60 + sx * 10 + k * 1.6, 136), 3)


TIERE = {"igel": igel, "fuchs": fuchs, "hase": hase, "eichhoernchen": eichhoernchen, "eule": eule}


def pose(name, neigung, hoch):
    """→ Fläche 120 × 140 mit Alpha; Füße bei FUSS"""
    s = pygame.Surface(LEINWAND, pygame.SRCALPHA)
    TIERE[name](s, neigung, hoch)
    return s
