# -*- coding: utf-8 -*-
"""Das Update-Bild: eine herausgeputzte Gans (Zylinder, Sonnenbrille, Goldkette) tanzt zwischen zwei Lautsprecher-Türmen,
darunter der Fortschritt in Klartext. Alles gezeichnet – keine Bilddatei. Läuft Musik, tanzt sie im Takt.

  zeichnen(flaeche, zeit, anteil, text, titel, schlag)   → malt auf eine 800×480-Fläche
"""
import math

import pygame

BG, KARTE, KARTE2, LINIE = (11, 9, 8), (24, 19, 15), (34, 27, 21), (58, 46, 36)
GOLD, GOLD2, CHAMP, TX2 = (232, 176, 74), (255, 217, 138), (243, 233, 216), (166, 154, 138)
GLUT, ROSA, VIOLETT, ORANGE, GRUEN = (242, 163, 58), (255, 96, 150), (198, 74, 204), (255, 144, 0), (61, 214, 140)
FEDER, FEDER2, FEDER3 = (246, 241, 230), (226, 217, 200), (203, 192, 172)
SCHNABEL, SCHNABEL2 = (255, 150, 30), (214, 110, 16)
B, H = 800, 480
_schrift = {}


def _text(s, text, groesse, pos, farbe, fett=False, anker="mitte"):
    key = (groesse, fett)
    if key not in _schrift:
        try:
            import bild
            _schrift[key] = bild.schrift(groesse, fett) if not fett else bild.schrift(groesse, True)
        except Exception:
            _schrift[key] = pygame.font.Font(None, int(groesse * 1.4))
    f = _schrift[key]
    try:
        bildchen = f.render(text, True, farbe)
    except Exception:
        return
    r = bildchen.get_rect()
    if anker == "mitte":
        r.center = pos
    elif anker == "links":
        r.midleft = pos
    else:
        r.midright = pos
    s.blit(bildchen, r)


def _dreh(punkte, mitte, winkel):
    c, si = math.cos(winkel), math.sin(winkel)
    return [(mitte[0] + x * c - y * si, mitte[1] + x * si + y * c) for x, y in punkte]


def _ellipse(s, farbe, mitte, a, b, winkel=0.0, n=28):
    pygame.draw.polygon(s, farbe, _dreh([(a * math.cos(i * 2 * math.pi / n), b * math.sin(i * 2 * math.pi / n)) for i in range(n)], mitte, winkel))


def _box(s, x, puls, zeit, seite):
    """Ein Lautsprecher-Turm: zwei Bässe, ein Hochtöner – die Membranen springen im Takt, Ringe laufen nach außen"""
    r = pygame.Rect(x, 150, 132, 268)
    pygame.draw.rect(s, (18, 14, 11), r.move(5, 6), border_radius=10)
    pygame.draw.rect(s, KARTE2, r, border_radius=10)
    pygame.draw.rect(s, GOLD, r, 2, border_radius=10)
    for i, (cy, rad) in enumerate(((r.y + 196, 50), (r.y + 92, 38))):
        hub = puls * (5 if i == 0 else 3)
        pygame.draw.circle(s, (14, 11, 9), (r.centerx, cy), rad + 6)
        pygame.draw.circle(s, LINIE, (r.centerx, cy), rad + 6, 2)
        pygame.draw.circle(s, (46, 37, 29), (r.centerx, cy), int(rad + hub))
        pygame.draw.circle(s, (70, 56, 42), (r.centerx, cy), int(rad * 0.62 + hub), 2)
        pygame.draw.circle(s, GOLD if i == 0 else GLUT, (r.centerx, cy), int(rad * 0.3 + hub * 0.6))
        pygame.draw.circle(s, GOLD2, (r.centerx - int(rad * 0.1), cy - int(rad * 0.1)), max(2, int(rad * 0.09)))
    pygame.draw.circle(s, (14, 11, 9), (r.centerx, r.y + 28), 13)
    pygame.draw.circle(s, ROSA, (r.centerx, r.y + 28), int(6 + puls * 2))
    for sx in (r.x + 12, r.right - 12):
        for sy in (r.y + 12, r.bottom - 12):
            pygame.draw.circle(s, LINIE, (sx, sy), 3)
    # Schall-Ringe zur Bühnenmitte hin
    for k in range(3):
        ph = (zeit * 0.9 + k / 3.0) % 1.0
        rad = 60 + ph * 120
        hell = max(0.0, 1.0 - ph) * (0.5 + 0.5 * puls)
        farbe = tuple(int(BG[j] + (GOLD[j] - BG[j]) * hell * 0.75) for j in range(3))
        mitte = (r.right + 6 if seite < 0 else r.x - 6, r.y + 196)
        rect = pygame.Rect(mitte[0] - rad, mitte[1] - rad, 2 * rad, 2 * rad)
        if seite < 0:
            pygame.draw.arc(s, farbe, rect, -0.7, 0.7, 3)
        else:
            pygame.draw.arc(s, farbe, rect, math.pi - 0.7, math.pi + 0.7, 3)


def _fluegel(s, schulter, winkel, laenge, offen, hinten=False):
    """Ein Flügel, der an der Schulter sitzt und nach hinten zeigt (die Gans schaut nach rechts).
    winkel: Richtung der Flügelspitze (math.pi = waagrecht nach hinten, größer = höher gehoben) · offen 0…1: Federn gespreizt."""
    f1, f2, f3 = (FEDER3, (184, 172, 152), (160, 148, 128)) if hinten else (FEDER, FEDER2, FEDER3)
    rand = (150, 138, 118) if hinten else (178, 166, 146)
    c, si = math.cos(winkel), math.sin(winkel)
    # Querrichtung: zeigt immer zur Unterseite des Flügels (dorthin hängen die Schwungfedern)
    qx, qy = si, -c
    if qy < 0:
        qx, qy = -qx, -qy

    def p(u, v):
        return (schulter[0] + c * u + qx * v, schulter[1] + si * u + qy * v)
    # Schwungfedern: lange, schmale Federn, am hinteren Rand des Flügels – gehoben fächern sie auf
    breit = 1.0 + 0.5 * offen
    for k in range(6, -1, -1):
        u0 = laenge * (0.30 + 0.10 * k)
        lang = laenge * (0.30 + 0.045 * k) * (1.0 + 0.25 * offen)
        basis = p(u0, 4 * breit)
        # die äußeren zeigen fast zur Spitze, die inneren hängen zur Unterseite
        ab = (0.95 - 0.13 * k) * (0.55 + 0.45 * offen)
        rx, ry = c * math.cos(ab) + qx * math.sin(ab), si * math.cos(ab) + qy * math.sin(ab)
        spitze = (basis[0] + rx * lang, basis[1] + ry * lang)
        mitte = ((basis[0] + spitze[0]) / 2, (basis[1] + spitze[1]) / 2)
        _ellipse(s, f3 if k % 2 else f2, mitte, lang / 2 + 3, 7, math.atan2(ry, rx))
        pygame.draw.aaline(s, rand, basis, spitze)
    # Armschwingen und Deckfedern: die Fläche des Flügels
    kontur = [p(0, -11), p(laenge * 0.25, -14), p(laenge * 0.55, -12), p(laenge * 0.86, -5), p(laenge, 2),
              p(laenge * 0.86, 10 * breit), p(laenge * 0.70, 17 * breit), p(laenge * 0.52, 22 * breit), p(laenge * 0.34, 24 * breit),
              p(laenge * 0.16, 20 * breit), p(0, 12)]
    pygame.draw.polygon(s, f1, kontur)
    pygame.draw.aalines(s, rand, True, kontur)
    for k in range(4):                                           # Reihe kleiner Deckfedern
        a = p(laenge * (0.14 + 0.17 * k), 4)
        _ellipse(s, f2, (a[0] + qx * 6, a[1] + qy * 6), 12, 6, winkel + 0.5 * (1 if qy > 0 else -1))
    pygame.draw.aalines(s, rand, False, [p(laenge * 0.08, 6), p(laenge * 0.35, 10), p(laenge * 0.62, 9), p(laenge * 0.85, 4)])
    # Schulter rund abschließen
    pygame.draw.circle(s, f1, (int(schulter[0]), int(schulter[1] + 1)), 13)


def _gans(s, zeit, puls, phase):
    """phase: 0…1 über zwei Schläge (für das Hin und Her), puls: 1 auf dem Schlag, klingt ab"""
    wiegen = math.sin(phase * 2 * math.pi)                       # links – rechts
    hoch = -9 * puls                                             # springt auf den Schlag
    cx, cy = 400 + 10 * wiegen, 300 + hoch
    boden = 414
    # Schatten
    _ellipse(s, (20, 16, 13), (400 + 6 * wiegen, boden + 6), 92 - 8 * puls, 11)
    # Beine: eines stampft, eines hebt sich
    for i, seite in enumerate((-1, 1)):
        heben = max(0.0, seite * wiegen) * 22
        huefte = (cx + seite * 22, cy + 52)
        knie = (huefte[0] + seite * 8 + 6 * wiegen, huefte[1] + 26 - heben * 0.4)
        fuss = (400 + seite * 34 + 4 * wiegen, boden - heben)
        pygame.draw.line(s, SCHNABEL2, huefte, knie, 9)
        pygame.draw.line(s, SCHNABEL, knie, fuss, 8)
        pygame.draw.polygon(s, SCHNABEL, [(fuss[0] - 6, fuss[1] - 4), (fuss[0] + 30, fuss[1] + 4), (fuss[0] + 16, fuss[1] + 7), (fuss[0] + 24, fuss[1] + 12),
                                          (fuss[0] + 6, fuss[1] + 9), (fuss[0] - 8, fuss[1] + 12)])
        # Plateau-Sohle in Rosa – wer tanzt, trägt Absatz
        pygame.draw.rect(s, ROSA, (fuss[0] - 10, fuss[1] + 10, 42, 6), border_radius=3)
    neig = 0.10 * wiegen
    # Flügel: abwechselnd hochgerissen – im Takt, mit einem Zucken auf jedem Schlag
    hub_v = max(0.0, wiegen) ** 0.7
    hub_h = max(0.0, -wiegen) ** 0.7
    schulter = (cx + 18 + 3 * wiegen, cy - 22)
    _fluegel(s, (schulter[0] + 10, schulter[1] - 6), math.pi + 0.15 + 1.2 * hub_h + 0.12 * puls, 104, hub_h, hinten=True)
    # Schwanz: kurze, spitz nach oben gestellte Federn – wackelt auf dem Schlag
    wackel = 0.25 * puls * (1 if wiegen > 0 else -1)
    for k, w in enumerate((0.55, 0.30, 0.05)):
        a = math.pi + 0.35 + w + neig + wackel
        basis = (cx - 66, cy - 2 + k * 6)
        _ellipse(s, (FEDER3, FEDER2, FEDER)[k], (basis[0] + 22 * math.cos(a), basis[1] + 22 * math.sin(a)), 30, 9, a)
    # Rumpf
    _ellipse(s, FEDER3, (cx + 2, cy + 12), 84, 60, neig)
    _ellipse(s, FEDER, (cx, cy + 4), 84, 58, neig)
    _ellipse(s, FEDER2, (cx - 6, cy + 28), 62, 30, neig)
    _fluegel(s, schulter, math.pi - 0.12 + 1.3 * hub_v + 0.12 * puls, 112, hub_v)
    # Hals: eine Kette aus Kreisen entlang einer Kurve, der Kopf nickt und wiegt gegenläufig
    kopf = (cx + 66 - 16 * wiegen, cy - 122 + 10 * puls)
    fuss_hals = (cx + 46, cy - 34)
    mitte = (cx + 86 + 8 * wiegen, cy - 76)
    punkte = []
    for i in range(15):
        u = i / 14.0
        x = (1 - u) ** 2 * fuss_hals[0] + 2 * (1 - u) * u * mitte[0] + u ** 2 * kopf[0]
        y = (1 - u) ** 2 * fuss_hals[1] + 2 * (1 - u) * u * mitte[1] + u ** 2 * kopf[1]
        punkte.append((x, y, 24 - 9 * u))
    for x, y, rad in punkte:
        pygame.draw.circle(s, FEDER3, (int(x + 2), int(y + 2)), int(rad))
    for x, y, rad in punkte:
        pygame.draw.circle(s, FEDER, (int(x), int(y)), int(rad))
    # Goldkette mit Anhänger
    kette = punkte[2]
    for k in range(9):
        w = math.pi * (0.1 + 0.8 * k / 8)
        pygame.draw.circle(s, GOLD if k % 2 else GOLD2, (int(kette[0] - 26 * math.cos(w) + 2), int(kette[1] + 6 + 20 * math.sin(w) + 3 * puls)), 4)
    anh = (int(kette[0] + 2 + 4 * wiegen), int(kette[1] + 34 + 5 * puls))
    pygame.draw.circle(s, GOLD, anh, 11)
    pygame.draw.circle(s, (120, 84, 20), anh, 11, 2)
    _text(s, "G", 12, anh, (60, 40, 8), fett=True)
    # Kopf
    pygame.draw.circle(s, FEDER3, (int(kopf[0] + 2), int(kopf[1] + 2)), 25)
    pygame.draw.circle(s, FEDER, (int(kopf[0]), int(kopf[1])), 25)
    auf = 5 + 9 * puls                                           # der Schnabel schnattert mit
    pygame.draw.polygon(s, SCHNABEL, [(kopf[0] + 17, kopf[1] - 8), (kopf[0] + 62, kopf[1] - 1 - auf * 0.3), (kopf[0] + 18, kopf[1] + 5)])
    pygame.draw.polygon(s, SCHNABEL2, [(kopf[0] + 16, kopf[1] + 6), (kopf[0] + 52, kopf[1] + 4 + auf), (kopf[0] + 14, kopf[1] + 14)])
    pygame.draw.circle(s, (120, 60, 8), (int(kopf[0] + 34), int(kopf[1] - 4)), 2)
    # Sonnenbrille: dunkle Gläser, Goldrand, ein rosa Glanz
    glas = pygame.Rect(int(kopf[0] - 12), int(kopf[1] - 14), 34, 17)
    pygame.draw.rect(s, (22, 17, 14), glas, border_radius=7)
    pygame.draw.rect(s, GOLD, glas, 2, border_radius=7)
    pygame.draw.line(s, ROSA, (glas.x + 6, glas.y + 5), (glas.x + 15, glas.y + 4), 2)
    pygame.draw.line(s, GOLD, (glas.x, glas.y + 6), (glas.x - 12, glas.y + 9), 2)
    # Zylinder, schief aufgesetzt, wippt nach
    hut_w = -0.22 - 0.08 * wiegen
    hm = (kopf[0] - 4, kopf[1] - 24 - 3 * puls)
    pygame.draw.polygon(s, (92, 36, 112), _dreh([(-27, 0), (27, 0), (27, -5), (-27, -5)], hm, hut_w))
    pygame.draw.polygon(s, VIOLETT, _dreh([(-17, -5), (17, -5), (19, -37), (-19, -37)], hm, hut_w))
    pygame.draw.polygon(s, GOLD, _dreh([(-17, -5), (17, -5), (17.5, -12), (-17.5, -12)], hm, hut_w))
    feder = _dreh([(15, -12), (26, -40), (34, -46), (30, -34), (20, -10)], hm, hut_w + 0.1 * math.sin(zeit * 6))
    pygame.draw.polygon(s, ROSA, feder)


def zeichnen(s, zeit, anteil, text, titel="Update", schlag=None, musik=False):
    """s: Fläche 800×480 · anteil 0…1 · schlag: Stelle im Takt in Vierteln (fortlaufend) – oder None: eigener Takt mit 124 BPM"""
    viertel = zeit * 124.0 / 60.0 if schlag is None else schlag
    puls = math.exp(-5.0 * (viertel % 1.0))
    phase = (viertel % 2.0) / 2.0
    s.fill(BG)
    # Lichtkegel von oben, langsam schwenkend
    licht = pygame.Surface((B, H), pygame.SRCALPHA)
    for i, farbe in enumerate((ROSA, GOLD, VIOLETT, ORANGE)):
        quelle = (130 + i * 180, -20)
        w = math.sin(zeit * (0.5 + 0.13 * i) + i * 1.7) * 0.45
        ziel = quelle[0] + math.sin(w) * 520
        pygame.draw.polygon(licht, farbe + (int(16 + 14 * puls),), [quelle, (ziel - 70, H), (ziel + 70, H)])
    s.blit(licht, (0, 0))
    # Boden
    pygame.draw.rect(s, (17, 14, 11), (0, 418, B, H - 418))
    pygame.draw.line(s, LINIE, (0, 418), (B, 418), 2)
    for i in range(9):                                           # Tanzflächen-Kacheln, die im Takt aufleuchten
        an = (int(viertel) + i) % 3 == 0
        farbe = tuple(int(c * (0.25 + 0.2 * puls)) for c in (GOLD, ROSA, VIOLETT)[i % 3]) if an else (22, 18, 14)
        pygame.draw.polygon(s, farbe, [(238 + i * 36, 420), (270 + i * 36, 420), (262 + i * 40 - 16, 436), (226 + i * 40 - 16, 436)])
    _box(s, 34, puls, zeit, -1)
    _box(s, B - 34 - 132, puls, zeit, 1)
    _gans(s, zeit, puls, phase)
    # Noten und Glitzer steigen auf
    for i in range(10):
        ph = (zeit * (0.16 + 0.02 * (i % 4)) + i * 0.37) % 1.0
        x = 210 + (i * 97) % 380 + 14 * math.sin(zeit * 2 + i)
        y = 400 - ph * 300
        hell = 1.0 - ph
        farbe = tuple(int(BG[j] + ((GOLD2, ROSA, GLUT)[i % 3][j] - BG[j]) * hell) for j in range(3))
        if i % 2:
            pygame.draw.polygon(s, farbe, [(x, y - 5), (x + 4, y), (x, y + 5), (x - 4, y)])
        else:
            pygame.draw.circle(s, farbe, (int(x), int(y)), 4)
            pygame.draw.line(s, farbe, (x + 3, y), (x + 3, y - 13), 2)
            pygame.draw.line(s, farbe, (x + 3, y - 13), (x + 9, y - 10), 2)
    # Schrift und Fortschritt
    _text(s, titel, 20, (B // 2, 30), GOLD2, fett=True)
    _text(s, "Die Gans tanzt, bis alles fertig ist" + (" – die Musik läuft weiter" if musik else ""), 11, (B // 2, 54), TX2)
    balken = pygame.Rect(170, 446, 460, 14)
    pygame.draw.rect(s, KARTE2, balken, border_radius=7)
    breite = int(balken.w * max(0.0, min(1.0, anteil)))
    if breite > 6:
        pygame.draw.rect(s, GOLD, (balken.x, balken.y, breite, balken.h), border_radius=7)
        pygame.draw.rect(s, GOLD2, (balken.x + 3, balken.y + 3, max(0, breite - 6), 3), border_radius=2)
    pygame.draw.rect(s, LINIE, balken, 1, border_radius=7)
    _text(s, f"{int(max(0.0, min(1.0, anteil)) * 100)} %", 14, (balken.right + 14, balken.centery), GOLD2, fett=True, anker="links")
    _text(s, (text or "…")[:70], 13, (B // 2, 470), CHAMP)


# ---------------------------------------------------------------------------------------------------------
# Die Gans im Ruhebild: sitzt gemütlich, lehnt sich zurück, die Beine mit den Plateau-Schuhen ausgestreckt, die Sonnenbrille
# auf den Zylinder geschoben – schaut in der Gegend herum, blinzelt, und raucht (abschaltbar) einen kleinen Joint.
# Gezeichnet in denselben Maßen wie die tanzende Gans (800×480-Fläche); das Ruhebild macht daraus kleine fertige Bildchen.
# ---------------------------------------------------------------------------------------------------------
SITZ_RECHTECK = pygame.Rect(262, 112, 312, 306)                 # dort sitzt sie auf der 800×480-Fläche (zum Ausschneiden)
SITZ_BODEN = 404                                                # … und da ist der Boden unter ihr
TANZ_RECHTECK = pygame.Rect(250, 76, 320, 370)                  # dort tanzt sie (zeichnen → _gans)
TANZ_BODEN = 430
KOPF_POSEN = (                                                  # (Kopf-Mitte, Blickrichtung ±1, Neigung, Lid 0…1)
    ((466, 208), 1, 0.0, 0.45),                                 # 0: geradeaus, entspannt
    ((452, 200), 1, -0.42, 0.35),                               # 1: schaut nach oben (zum Mond)
    ((446, 210), -1, 0.08, 0.45),                               # 2: schaut über die Schulter zurück
    ((472, 220), 1, 0.22, 0.7),                                 # 3: döst ein bisschen
)
JOINT, JOINT2 = (238, 228, 204), (206, 170, 118)


def _r(mitte, dx, dy, richtung, winkel):
    """Punkt am Kopf: dx nach vorn (in Blickrichtung), dy nach unten – gedreht um die Neigung"""
    c, si = math.cos(winkel), math.sin(winkel)
    x, y = dx * c - dy * si, dx * si + dy * c
    return (mitte[0] + richtung * x, mitte[1] + y)


def _sitz_beine(s):
    # ausgestreckt nach vorn, eines über dem anderen, die Plateau-Sohlen zeigen nach vorn
    for i, (huefte, fuss) in enumerate((((436, 384), (520, 392)), ((424, 372), (512, 374)))):
        pygame.draw.line(s, SCHNABEL2 if i == 0 else SCHNABEL, huefte, fuss, 10)
        fx, fy = fuss
        pygame.draw.polygon(s, SCHNABEL, [(fx - 4, fy + 4), (fx + 4, fy - 30), (fx + 12, fy - 20), (fx + 16, fy - 32), (fx + 18, fy - 14), (fx + 10, fy + 6)])
        pygame.draw.polygon(s, SCHNABEL2, [(fx - 4, fy + 4), (fx + 4, fy - 30), (fx + 6, fy - 2)])
        pygame.draw.rect(s, ROSA, (fx + 14, fy - 32, 7, 40), border_radius=3)


def sitzend(s, kopf=0, blinzeln=False, joint=True):
    """Malt die sitzende Gans. → {"glut": Spitze des Joints, "mund": Schnabelwinkel} (None ohne Joint) in Flächen-Maßen."""
    mitte, richtung, neig, lid = KOPF_POSEN[kopf % len(KOPF_POSEN)]
    cx, cy = 384, 340
    _ellipse(s, (20, 16, 13), (410, 404), 120, 12)
    # Schwanz hinten unten
    for k, w in enumerate((0.55, 0.30, 0.05)):
        a = math.pi + 0.15 + w
        _ellipse(s, (FEDER3, FEDER2, FEDER)[k], (cx - 74 + 22 * math.cos(a), cy + 22 + k * 6 + 22 * math.sin(a)), 30, 9, a)
    _sitz_beine(s)
    # Rumpf, zurückgelehnt
    _ellipse(s, FEDER3, (cx + 3, cy + 14), 88, 56, -0.30)
    _ellipse(s, FEDER, (cx, cy + 6), 88, 54, -0.30)
    _ellipse(s, FEDER2, (cx + 6, cy + 30), 64, 26, -0.30)
    # der Flügel liegt bequem angelegt
    _fluegel(s, (cx + 4, cy - 14), math.pi - 0.32, 104, 0.0)
    # Hals: weich nach oben zum Kopf
    fuss_hals = (cx + 54, cy - 30)
    bogen = (cx + 92 - 10 * (richtung < 0), cy - 82)
    punkte = []
    for i in range(15):
        u = i / 14.0
        x = (1 - u) ** 2 * fuss_hals[0] + 2 * (1 - u) * u * bogen[0] + u ** 2 * mitte[0]
        y = (1 - u) ** 2 * fuss_hals[1] + 2 * (1 - u) * u * bogen[1] + u ** 2 * mitte[1]
        punkte.append((x, y, 25 - 9 * u))
    for x, y, rad in punkte:
        pygame.draw.circle(s, FEDER3, (int(x + 2), int(y + 2)), int(rad))
    for x, y, rad in punkte:
        pygame.draw.circle(s, FEDER, (int(x), int(y)), int(rad))
    # Goldkette
    kette = punkte[2]
    for k in range(9):
        w = math.pi * (0.1 + 0.8 * k / 8)
        pygame.draw.circle(s, GOLD if k % 2 else GOLD2, (int(kette[0] - 26 * math.cos(w) + 2), int(kette[1] + 6 + 20 * math.sin(w))), 4)
    anh = (int(kette[0] + 2), int(kette[1] + 33))
    pygame.draw.circle(s, GOLD, anh, 10)
    pygame.draw.circle(s, (120, 84, 20), anh, 10, 2)
    _text(s, "G", 11, anh, (60, 40, 8), fett=True)
    # Kopf
    pygame.draw.circle(s, FEDER3, (int(mitte[0] + 2), int(mitte[1] + 2)), 25)
    pygame.draw.circle(s, FEDER, (int(mitte[0]), int(mitte[1])), 25)
    ob = [_r(mitte, *p, richtung, neig) for p in ((15, -7), (56, 0), (16, 5))]
    un = [_r(mitte, *p, richtung, neig) for p in ((14, 5), (46, 5), (13, 12))]
    pygame.draw.polygon(s, SCHNABEL2, un)
    pygame.draw.polygon(s, SCHNABEL, ob)
    pygame.draw.circle(s, (120, 60, 8), [int(v) for v in _r(mitte, 32, -3, richtung, neig)], 2)
    # Bäckchen und Auge (halb geschlossen = tiefenentspannt; beim Blinzeln ganz zu)
    bx, by = _r(mitte, 4, 9, richtung, neig)
    _ellipse(s, (236, 160, 150), (bx, by), 7, 4)
    ax, ay = _r(mitte, 6, -6, richtung, neig)
    if blinzeln:
        pygame.draw.arc(s, (60, 46, 36), pygame.Rect(int(ax - 7), int(ay - 6), 14, 10), math.pi + 0.3, 2 * math.pi - 0.3, 3)
    else:
        pygame.draw.circle(s, (250, 246, 236), (int(ax), int(ay)), 7)
        pygame.draw.circle(s, (34, 24, 18), (int(ax + richtung * 1.5), int(ay + 1)), 5)
        pygame.draw.circle(s, (255, 255, 250), (int(ax + richtung * 3), int(ay - 1)), 2)
        hoehe = int(14 * lid)                                    # Lid von oben
        if hoehe > 0:
            pygame.draw.rect(s, FEDER2, pygame.Rect(int(ax - 8), int(ay - 8), 16, hoehe))
            pygame.draw.line(s, (150, 132, 112), (int(ax - 7), int(ay - 8 + hoehe)), (int(ax + 7), int(ay - 8 + hoehe)), 2)
    # Zylinder, nach hinten geschoben – die Sonnenbrille sitzt oben am Hutband
    hut_w = neig - 0.30 * richtung
    hm = _r(mitte, -6, -24, richtung, neig)
    pygame.draw.polygon(s, (92, 36, 112), _dreh([(-27, 0), (27, 0), (27, -5), (-27, -5)], hm, hut_w))
    pygame.draw.polygon(s, VIOLETT, _dreh([(-17, -5), (17, -5), (19, -37), (-19, -37)], hm, hut_w))
    pygame.draw.polygon(s, GOLD, _dreh([(-17, -5), (17, -5), (17.5, -12), (-17.5, -12)], hm, hut_w))
    pygame.draw.polygon(s, ROSA, _dreh([(15, -12), (26, -40), (34, -46), (30, -34), (20, -10)], hm, hut_w))
    brille = _dreh([(-16, -14), (18, -14), (18, -2), (-16, -2)], hm, hut_w)
    pygame.draw.polygon(s, (22, 17, 14), brille)
    pygame.draw.polygon(s, GOLD, brille, 2)
    pygame.draw.line(s, ROSA, *_dreh([(-10, -10), (-2, -11)], hm, hut_w), 2)
    aus = {"glut": None, "mund": _r(mitte, 30, 6, richtung, neig)}
    if joint:                                                    # kleiner Joint im Schnabelwinkel, hängt lässig nach unten
        wurzel = _r(mitte, 28, 6, richtung, neig)
        w = neig + 0.38
        spitze = _r(mitte, 28 + 34 * math.cos(0.38), 6 + 34 * math.sin(0.38), richtung, neig)
        qx, qy = -math.sin(w) * richtung, math.cos(w)
        dx_, dy_ = (spitze[0] - wurzel[0]) / 34, (spitze[1] - wurzel[1]) / 34
        pygame.draw.polygon(s, JOINT, [(wurzel[0] - qx * 2.5, wurzel[1] - qy * 2.5), (spitze[0] - qx * 3.5, spitze[1] - qy * 3.5),
                                       (spitze[0] + qx * 3.5, spitze[1] + qy * 3.5), (wurzel[0] + qx * 2.5, wurzel[1] + qy * 2.5)])
        filt = (wurzel[0] + dx_ * 8, wurzel[1] + dy_ * 8)
        pygame.draw.line(s, JOINT2, wurzel, filt, 6)
        pygame.draw.circle(s, (120, 100, 80), (int(spitze[0]), int(spitze[1])), 4)
        aus["glut"] = spitze
    return aus
