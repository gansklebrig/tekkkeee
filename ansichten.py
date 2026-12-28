# -*- coding: utf-8 -*-
"""
Tekk-Maschine – die fünf Ansichten. Entworfen auf 800×480 (Zynthian-Display), skaliert auf jedes Bild.

  Leiste (52)    „Was spielt gerade“ – dieselbe in jeder App (leiste.py): Start/Stop · Tempo · Takt-Quelle · MIDI-Lämpchen ·
                 Tonart · Variation/Lied-Teil · Ton (Pegel, LUFS) · Last · Schloss · Menü
  Inhalt (392)   links 690 breit die Ansicht, rechts 110 die vier Drehregler (wie am Gerät übereinander) – entworfen ab
                 y = 40 wie bis 1.16 und um 12 nach unten gesetzt (app.y0 = Rand + 12)
  Fuß (34)       vier Fenster + Aufnahme
"""
import math
import time

import pygame

import bild as B
import geschmack
import leiste as LE
import steuerung as ST
import wechsel
import modell as M
import pads
from bild import S

INHALT_B = 690                     # Breite der Ansicht links der Regler; mit Tastenspiegel schmaler (SPIEGEL_X)
VOLL_B, SPIEGEL_X = 690, 590


def _r(app, x, y, w, h):
    return pygame.Rect(app.x0 + S(x), app.y0 + S(y), S(w), S(h))


def knopf(app, rect, label, tipp=None, aktiv=False, farbe=B.GOLD, groesse=15, down=None, up=None, text_farbe=None):
    s = app.s
    B.kasten(s, B.misch(B.KARTE2, farbe, 0.55) if aktiv else B.KARTE2, rect, 7)
    B.kasten(s, farbe if aktiv else B.LINIE, rect, 7, 2 if aktiv else 1)
    if label:
        B.text(s, label, groesse, rect.center, text_farbe or (B.CHAMP if not aktiv else (255, 250, 240)), max_b=rect.w - S(8))
    if tipp or down or up:
        app.zonen.neu(rect, down=down, up=up, tipp=tipp)


def halte_knopf(app, rect, label, was, aktiv=False, farbe=B.ROT, groesse=15, text_farbe=None):
    """Touch-Knopf, der eine Aufnahme startet oder stoppt (Aufn., Mitschnitt, ● Mikro, mitschreiben): wie REC erst nach 5 s
    gedrückt halten. Während des Haltens füllt sich unten im Knopf ein roter Balken, oben steht dasselbe Banner wie bei REC
    („weiter halten → Aufnahme starten (3 s)“). Loslassen oder den Finger aus dem Knopf ziehen bricht ab."""
    knopf(app, rect, label, aktiv=aktiv, farbe=farbe, groesse=groesse, text_farbe=text_farbe)
    f = ST.halte_fortschritt(app, rect)
    if f is not None:
        s = app.s
        B.kasten(s, B.misch(B.LINIE, B.ROT, f), rect, 7, 2)
        bar = pygame.Rect(rect.x + S(5), rect.bottom - S(6), rect.w - S(10), S(3))
        B.kasten(s, B.KARTE, bar, 1)
        B.kasten(s, B.ROT, pygame.Rect(bar.x, bar.y, max(S(2), int(bar.w * f)), bar.h), 1)
    app.zonen.neu(rect, **ST.halte_zone(app, rect, was))


def stimm_fx_knopf(app, rect, label, fx, groesse):
    """Stimm-Effekt: antippen = an/aus (der zuletzt gewählte) · halten = Einstellungen (welcher Effekt, wie stark)"""
    d = app.fx_druck
    if d is not None and time.monotonic() - d > 0.55:
        app.fx_druck = None
        if app.zonen.aktiv is not None:
            app.stimm_fx_liste()

    def runter(q):
        app.fx_druck = time.monotonic()

    def hoch(q):
        if app.fx_druck is not None:                  # kurz: an/aus
            app.fx_druck = None
            app._stimm_fx_aus()
    knopf(app, rect, label, aktiv=bool(fx), farbe=app.STIMM_FX_FARBE[fx or app.stimm_fx(zuletzt=True)], groesse=groesse, down=runter, up=hoch)


def zeichnen(app):
    s = app.s
    app.y0 = (app.h - S(480)) // 2
    s.fill(B.BG)
    app.zonen.leeren()
    upd = app.update_bild()
    if upd is not None:                                         # während eines Updates: die Gans tanzt, darunter der Fortschritt
        import gans
        fl = getattr(app, "gans_fl", None)
        if fl is None:
            fl = app.gans_fl = pygame.Surface((gans.B, gans.H))
        z_ = app.z
        spielt = bool(z_ and z_[0] > 0.5)
        if spielt:                                              # im Takt der laufenden Musik (fortlaufend in Vierteln)
            jetzt_ = time.monotonic()
            st_ = int(z_[1])
            if st_ != getattr(app, "gans_schritt", -1):
                app.gans_schritt, app.gans_zeit = st_, jetzt_
            schlag = (st_ + min(1.0, (jetzt_ - app.gans_zeit) * max(60.0, z_[4]) * 4 / 60.0)) / 4.0
        else:
            schlag = None
        gans.zeichnen(fl, time.monotonic(), upd[0], upd[1], "Tekk-Maschine wird aktualisiert", schlag, spielt)
        ziel = (S(gans.B), S(gans.H))
        s.blit(fl if ziel == fl.get_size() else pygame.transform.smoothscale(fl, ziel), ((app.b - ziel[0]) // 2, app.y0))
        B.text(s, "antippen oder BACK = ausblenden (das Update läuft weiter)", 10, (app.b // 2, app.y0 + S(72)), B.TX2)
        app.zonen.neu(pygame.Rect(0, 0, app.b, app.h), tipp=lambda q: setattr(app, "update_bild_aus", True))
        return
    if app.ruhe_an and app.ruhebild is not None:                # Ruhebild „Teich mit Soundsystem“ – Berührungen wecken nur (tekk.py)
        app.ruhebild.zeichnen(s, time.monotonic(), app.z)
        ruhe_knoepfe(app)                                       # … außer Würfel, Play und Stop
        return
    global INHALT_B
    hilfe_art = hilfsanzeige(app)
    INHALT_B = SPIEGEL_X - 4 if hilfe_art == "spiegel" else VOLL_B
    basis = app.y0
    LE.leiste(app, basis)                                       # 52 hoch; der Inhalt (entworfen ab y = 40) rutscht um 12 nach unten
    fuss(app, basis)
    app.y0 = basis + S(LE.VERSATZ)
    {"raster": raster, "klang": klang_ansicht, "mischer": mischer_fenster, "muster": muster}[app.ansicht](app)
    regler(app)
    if hilfe_art == "spiegel":
        tastenspiegel(app)
    elif hilfe_art == "wegweiser":
        wegweiser(app)
    if app.werk[0] < 1.0 and app.ton.bereit:
        r = _r(app, 200, 200, 400, 70)
        B.kasten(s, B.KARTE, r, 10)
        B.kasten(s, B.GOLD, r, 10, 2)
        B.text(s, f"Klänge werden einmalig gebaut: {app.werk[1]}", 15, (r.centerx, r.y + S(24)))
        pygame.draw.rect(s, B.GOLD, (r.x + S(20), r.y + S(46), int((r.w - S(40)) * app.werk[0]), S(8)), border_radius=3)
    elif not app.ton.bereit:
        r = _r(app, 240, 210, 320, 50)
        B.kasten(s, B.KARTE, r, 10)
        B.text(s, "Ton-Maschine startet …", 16, r.center, B.GOLD)
    innen = app.y0
    app.y0 = basis                                              # Hilfe, Listen und Tastenkarte liegen über dem ganzen Bild
    if app.hilfe:
        hilfe(app)
    if app.liste is not None:
        app.zonen.leeren()
        app.liste.zeichnen(s)
    if ST.karte_sichtbar(app):
        tastenkarte(app)
    LE.rec_halten_bild(app, basis)                              # REC 5 s halten: „weiter halten → Aufnahme starten (3 s)“
    app.y0 = innen
    if hilfe_art == "wegweiser" and app.liste is None and not app.hilfe and not ST.karte_sichtbar(app):
        erklaer_blase(app)
    if app.toast[0] and time.monotonic() < app.toast[1] and app.liste is None:
        # Ab 1.99 steht die Meldung zwischen Takt-Quelle und Variation: Start, Tempo, Variation und „KEIN TON“ bleiben immer
        # sichtbar. Dafür darf sie bis zu vier Zeilen haben – lange Meldungen wurden vorher abgeschnitten.
        zeilen_ = B.umbrechen(app.toast[0], 13, S(236), 4)
        r = pygame.Rect(app.x0 + S(204), basis + S(4), S(256), S(max(42, 10 + 17 * len(zeilen_))))
        B.kasten(s, (52, 38, 20), r, 12)
        B.kasten(s, B.GOLD, r, 12, 1)
        for i_, z_ in enumerate(zeilen_):
            B.text(s, z_, 13, (r.centerx, r.centery + S(17) * (i_ - (len(zeilen_) - 1) / 2)), B.GOLD2, max_b=S(240))
        if getattr(app, "toast_tipp", None):                    # antippbar (↶ = rückgängig): etwas größere Fläche, damit der Finger sie trifft
            B.kasten(s, B.GLUT, r, 12, 2)
            app.zonen.neu(r.inflate(S(10), S(14)), tipp=lambda q: (app.toast_tipp or (lambda: None))())
    elif app.echo[0] and not ST.karte_sichtbar(app):          # auch im Menü: zeigt, was eine durchgereichte Taste ausgelöst hat
        alt = time.monotonic() - app.echo[2]                   # Tasten-Echo: kleiner als eine Meldung, in der Farbe der Taste, blendet aus
        if alt < ECHO_DAUER:
            k_ = min(1.0, (ECHO_DAUER - alt) / 0.35)
            spitze = max(app.echo[1]) or 1
            farbe = tuple(int(c * 255 / spitze) for c in app.echo[1])
            misch = lambda a1, b1: tuple(int(b1[i_] + (a1[i_] - b1[i_]) * k_) for i_ in range(3))  # noqa: E731
            f = B.schrift(12)
            w = min(S(300), f.size(app.echo[0])[0] + S(34))
            r = pygame.Rect((app.b - w) // 2, app.y0 + S(9), w, S(22))
            B.kasten(s, misch((30, 24, 18), B.BG), r, 11)
            B.kasten(s, misch(farbe, B.BG), r, 11, 1)
            pygame.draw.circle(s, misch(farbe, B.BG), (r.x + S(12), r.centery), S(4))
            B.text(s, app.echo[0], 12, (r.centerx + S(7), r.centery), misch(B.CHAMP, B.BG), max_b=w - S(30))


# ---------------------------------------------------------------------------------------------------------
def ruhe_flaechen(app):
    """Die drei Flächen im Ruhebild, die etwas tun, ohne es zu beenden: Play und Stop oben links, der Würfel oben rechts
    (groß genug für den Finger). → {name: Rect}"""
    b, h = app.s.get_size()
    g = S(46)
    return {"play": pygame.Rect(S(10), S(10), g, g), "stop": pygame.Rect(S(10) + g + S(8), S(10), g, g),
            "wuerfel": pygame.Rect(b - S(10) - S(58), S(10), S(58), S(58))}


def ruhe_knoepfe(app):
    """Würfel, Play, Stop im Ruhebild – in den Glut-Farben, halb durchsichtig. Play ist gedimmt, solange Musik läuft, Stop,
    solange sie steht. Der Würfel dreht sich und leuchtet kurz, wenn er angetippt wurde."""
    s, jetzt = app.s, time.monotonic()
    fl = ruhe_flaechen(app)
    spielt = app.spielt()
    for name, r in fl.items():
        aktiv = (name == "play" and not spielt) or (name == "stop" and spielt) or name == "wuerfel"
        glut = name == "wuerfel" and jetzt - getattr(app, "ruhe_wurf_zeit", -9) < 0.8
        flaeche = pygame.Surface(r.size, pygame.SRCALPHA)
        rr = flaeche.get_rect()
        grund = (60, 34, 14, 200) if glut else (24, 16, 10, 140 if aktiv else 90)
        pygame.draw.rect(flaeche, grund, rr, border_radius=r.w // 3)
        rand = (255, 196, 92, 240) if glut else ((242, 163, 58, 200) if aktiv else (120, 84, 40, 110))
        pygame.draw.rect(flaeche, rand, rr, 2, border_radius=r.w // 3)
        farbe = (255, 217, 138) if glut else (B.GLUT if aktiv else (120, 90, 52))
        if name == "wuerfel":
            innen = pygame.Surface(r.size, pygame.SRCALPHA)
            B.symbol(innen, "wuerfel", (r.w // 2, r.h // 2), int(r.w * 0.28), farbe)
            if glut:                                            # kurze Drehung als Rückmeldung
                innen = pygame.transform.rotozoom(innen, (jetzt - app.ruhe_wurf_zeit) / 0.8 * 360.0, 1.0)
            flaeche.blit(innen, innen.get_rect(center=rr.center))
        else:
            B.symbol(flaeche, name, rr.center, int(r.w * 0.22), farbe)
        s.blit(flaeche, r.topleft)


# ---------------------------------------------------------------------------------------------------------
def fuss(app, basis=None):
    """Unten die vier Fenster und die Aufnahme – 34 hoch (seit der 52-px-Leiste oben); mit Wegweiser flacher."""
    s = app.s
    if basis is not None:
        app_y0, app.y0 = app.y0, basis
    w = VOLL_B / len(M.ANSICHTEN)
    eng = hilfsanzeige(app) == "wegweiser"                     # Wegweiser: oben die Zeile, darunter die Ansichten flacher
    for i, (a, name, taste) in enumerate(M.ANSICHTEN):
        r = _r(app, i * w + 2, 465 if eng else 446, w - 4, 14 if eng else 32)
        knopf(app, r, "", tipp=lambda q, a=a: setattr(app, "ansicht", a), aktiv=app.ansicht == a)
        if eng:
            B.text(s, f"{name}  ·  {taste}", 10, r.center, B.CHAMP, fett=app.ansicht == a)
            continue
        t = B.text(s, name, 16, (r.centerx - S(10), r.centery), B.CHAMP, fett=app.ansicht == a)
        B.text(s, taste, 9, (t.right + S(6), r.centery + S(2)), B.TX2, "links")
    r = _r(app, 694, 446, 104, 32)
    halte_knopf(app, r, "", "aufnahme", aktiv=app.rec)          # Aufnahme: 5 s halten, nie ein einfacher Tipp
    B.symbol(s, "rec", (r.x + S(22), r.centery), S(8), B.ROT if not app.rec else B.CHAMP)
    B.text(s, "Aufn.", 14, (r.x + S(64), r.centery), B.CHAMP)
    if basis is not None:
        app.y0 = app_y0


ECHO_DAUER = 1.1


def regler(app):
    """Die vier Drehregler: Name, Wert, Balken. Ziehen (hoch/runter) dreht, antippen drückt."""
    s = app.s
    spiegel = hilfsanzeige(app) == "spiegel"                   # mit Tastenspiegel: die vier Regler als 2 × 2 unter dem Spiegel
    for i, (name, wert, anteil, dreh, druck) in enumerate(app.regler()):
        r = _r(app, SPIEGEL_X + (i % 2) * 105, 300 + (i // 2) * 66, 101, 62) if spiegel else _r(app, 694, 44 + i * 97, 104, 93)
        B.kasten(s, B.KARTE, r, 8)
        puls = 1.0 - (time.monotonic() - app.regler_puls[i]) / 0.7        # gerade bewegt: der Rand glüht kurz
        if puls > 0:
            B.kasten(s, tuple(int(B.LINIE[j] + (B.GLUT[j] - B.LINIE[j]) * puls) for j in range(3)), r, 8, 2)
        else:
            B.kasten(s, B.LINIE, r, 8, 1)
        B.text(s, name, 11, (r.centerx, r.y + S(14)), B.TX2, max_b=r.w - S(6))
        B.text(s, wert, (15 if spiegel else 19) if len(str(wert)) < 8 else (12 if spiegel else 14), (r.centerx, r.y + S(33 if spiegel else 44)),
               B.GOLD2, fett=True, max_b=r.w - S(6))
        bx, bw = r.x + S(10), r.w - S(20)
        unten = S(10) if spiegel else S(22)
        pygame.draw.rect(s, B.LINIE, (bx, r.bottom - unten, bw, S(5 if spiegel else 6)), border_radius=3)
        pygame.draw.rect(s, B.GOLD, (bx, r.bottom - unten, int(bw * max(0.0, min(1.0, anteil))), S(5 if spiegel else 6)), border_radius=3)
        B.text(s, str(i + 1), 9, (r.x + S(9), r.y + S(11)), B.LINIE)
        halt = {"y": 0}

        def down(q, halt=halt):
            halt["y"] = q[1]

        def drag(q, halt=halt, dreh=dreh):
            d = (halt["y"] - q[1]) // S(7)
            if d:
                halt["y"] -= d * S(7)
                dreh(int(d))
        app.zonen.neu(r, down=down, drag=drag, tipp=(lambda q, druck=druck: druck()) if druck else None)
        # oben auf das Feld tippen = Liste mit allem, was dieser Regler sein kann (Regler drücken + drehen schaltet dasselbe durch);
        # ein goldener Punkt zeigt: nicht die Grundbelegung
        kopf_ = pygame.Rect(r.x, r.y, r.w, S(20 if spiegel else 26))
        if app.regler_gewaehlt(i):
            pygame.draw.circle(s, B.GOLD2, (r.right - S(9), r.y + S(10)), S(3))
        else:
            pygame.draw.circle(s, B.LINIE, (r.right - S(9), r.y + S(10)), S(3), 1)
        app.zonen.neu(kopf_, tipp=lambda q, i=i: app.regler_liste(i))


# ---------------------------------------------------------------------------------------------------------
def variationen_leiste(app, kopf_h, nb, x0, seiten):
    """Kopf des Rasters: 16 Variationen. Grün = spielt, Gold mit Schloss = festgehalten (wird bearbeitet, die Musik läuft weiter).
    Antippen = festhalten · die festgehaltene nochmal = wieder dem Takt folgen · lang drücken = kopieren.
    Rechts „✎ Halten“: die bearbeitete Variation wiederholt sich, die Kette wartet – dann wechselt Antippen die gespielte Variation."""
    s, p = app.s, app.projekt
    y, h = 42, kopf_h - 3
    kopie = app.kopie
    lf = app.laufende()
    jetzt = time.monotonic()
    cd = app.chip_druck
    if cd is not None:
        if app.zonen.aktiv is None:
            app.chip_druck = None
        elif jetzt - cd[1] > 0.55:                                 # lang gedrückt: Kopieren beginnt
            app.chip_druck = None
            if kopie is None:
                app.kopie_start(cd[0])
                kopie = app.kopie
    if kopie is not None:
        knopf(app, _r(app, 2, y, 44, h), "✕", tipp=lambda q: app.kopie_abbrechen(), farbe=B.ROT, aktiv=True, groesse=13)
        knopf(app, _r(app, 48, y, nb - 50, h), ("Spur " + p["spuren"][app.spur]["name"]) if kopie["nur_spur"] else "ganz",
              tipp=lambda q: app.kopie_art(), aktiv=kopie["nur_spur"], farbe=B.SPUR_FARBEN[app.spur] if kopie["nur_spur"] else B.GOLD, groesse=11)
    else:
        def blaettern(q):
            app.seite = (app.seite + 1) % seiten
            app.seite_zeit = time.monotonic()
        knopf(app, _r(app, 2, y, 44, h), f"T {app.seite + 1}/{seiten}", tipp=blaettern if seiten > 1 else None, groesse=11)
        knopf(app, _r(app, 48, y, nb - 50, h), {"schritt": "Schritt", "spur": "Bauen", "fein": "Fein"}[app.rmodus], tipp=lambda q: app.rmodus_wechsel(),
              aktiv=app.rmodus != "schritt", farbe=B.GRUEN if app.rmodus == "spur" else B.VIOLETT, groesse=11)
    rechts_b = 62
    cb = (INHALT_B - x0 - rechts_b - 2) / M.NPAT
    start_ = start_fuer_raster(app)
    for i in range(M.NPAT):
        r = _r(app, x0 + i * cb + 1, y, cb - 2, h)
        leer = M.muster_leer(p["muster"][i])
        grund = (18, 15, 12) if leer else B.KARTE2
        rand, textf, dicke = B.LINIE, (B.TX2 if leer else B.CHAMP), 1
        if kopie is not None:
            if i == kopie["quelle"]:
                grund, rand, textf, dicke = B.misch(B.KARTE2, B.ORANGE, 0.6), B.ORANGE, (255, 250, 240), 2
            elif i in kopie["ziele"]:
                grund, rand, textf, dicke = B.misch(B.KARTE2, B.GRUEN, 0.45), B.GRUEN, (255, 250, 240), 2
        elif app.bearbeiten and i == p["akt"]:                    # ✎ Halten: diese wird bearbeitet und wiederholt sich
            grund, rand, textf, dicke = B.misch(B.KARTE2, B.GLUT, 0.55), B.GLUT, (255, 250, 240), 2
        elif app.festhalten == i:
            grund, rand, textf, dicke = B.misch(B.KARTE2, B.GOLD, 0.6), B.GOLD2, (255, 250, 240), 2
        elif i == p["akt"]:
            rand, dicke = B.GOLD, 2
        if i == lf and kopie is None and app.festhalten != i:
            grund, textf = B.misch(grund, B.GRUEN, 0.35), (255, 250, 240)
        B.kasten(s, grund, r, 5)
        B.kasten(s, rand, r, 5, dicke)
        B.text(s, M.MUSTER_NAMEN[i], 10, (r.centerx, r.centery - S(1)), textf, max_b=r.w - S(2))
        if i == lf:                                                 # spielt gerade: grüner Strich unten
            pygame.draw.rect(s, B.GRUEN, (r.x + S(3), r.bottom - S(4), r.w - S(6), S(2)))
        if i == start_ and not leer:                                # ▶ hier beginnt das nächste Play
            pygame.draw.polygon(s, B.GRUEN, [(r.x + S(2), r.y + S(2)), (r.x + S(2), r.y + S(10)), (r.x + S(8), r.y + S(6))])
        if app.festhalten == i and kopie is None:                   # Schloss oben rechts
            lx, ly = r.right - S(8), r.y + S(4)
            pygame.draw.rect(s, (40, 28, 10), (lx - S(1), ly + S(3), S(7), S(5)), border_radius=1)
            pygame.draw.arc(s, (40, 28, 10), (lx, ly, S(5), S(7)), 0, math.pi, 1)
        if kopie is not None and i in kopie["ziele"]:
            B.text(s, "+", 9, (r.right - S(5), r.y + S(6)), (255, 250, 240))

        def chip_down(q, i=i):
            app.chip_druck = (i, time.monotonic())

        def chip_up(q, i=i):
            if app.chip_druck is not None and app.chip_druck[0] == i:   # kurz: antippen
                app.chip_druck = None
                app.variation_tippen(i)
        app.zonen.neu(r, down=chip_down, up=chip_up)
    rr = _r(app, INHALT_B - rechts_b, y, rechts_b - 2, h)
    if kopie is not None:
        n = len(kopie["ziele"])
        knopf(app, rr, f"Einfügen {n}" if n else "Ziele…", tipp=lambda q: app.kopie_einfuegen(), aktiv=bool(n), farbe=B.GRUEN, groesse=10)
    elif app.bearbeiten:                                           # ✎ Halten an: die bearbeitete Variation wiederholt sich
        knopf(app, rr, "✎ hält", tipp=lambda q: app.bearbeiten_schalten(False), aktiv=True, farbe=B.GLUT, groesse=11)
    elif app.festhalten is not None:
        knopf(app, rr, "bleibt", tipp=lambda q: app.variation_folgen(), aktiv=True, farbe=B.GOLD, groesse=11)
    else:                                                           # antippen = ✎ Halten (Bearbeiten wie an einem Step-Sequencer)
        knopf(app, rr, "✎ Halten", tipp=lambda q: app.bearbeiten_schalten(True), aktiv=False, farbe=B.GOLD, groesse=11,
              text_farbe=B.GOLD2 if lf >= 0 else B.TX2)


def raster(app):
    s, p, z, mu = app.s, app.projekt, app.z, app.muster
    kopf_h, zh = 30, 44.75                            # Kopf: Variationen-Leiste · 8 Spuren enden wie bisher bei 430
    nb, x0 = 96, 98                                   # Namensspalte, Beginn der Felder
    fb = (INHALT_B - x0 - 2) / 16
    seiten = (mu["len"] - 1) // 16 + 1
    app.seite = min(app.seite, seiten - 1)
    ab = app.seite * 16
    spielt_hier = bool(z and z[0] > 0.5 and int(z[2]) == p["akt"])
    variationen_leiste(app, kopf_h, nb, x0, seiten)
    for t in range(M.NT):
        sp = p["spuren"][t]
        farbe = B.SPUR_FARBEN[t]
        y = 42 + kopf_h + t * zh
        gewaehlt = t == app.spur
        stumm = sp["p"]["mute"] > 0.5
        # stumm-Knopf und Name
        rm = _r(app, 2, y + 2, 28, zh - 4)
        knopf(app, rm, "M", tipp=lambda q, t=t: app.stumm(t), aktiv=stumm, farbe=B.ROT, groesse=12)
        rn = _r(app, 32, y + 2, nb - 34, zh - 4)
        B.kasten(s, B.misch(B.KARTE2, farbe, 0.35 if gewaehlt else 0.08), rn, 6)
        if gewaehlt:
            B.kasten(s, farbe, rn, 6, 2)
        pegel = min(1.0, z[5 + t] * 1.6) if z else 0
        if pegel > 0.02:
            pygame.draw.rect(s, farbe, (rn.x + S(3), rn.bottom - S(5), int((rn.w - S(6)) * pegel), S(3)))
        B.text(s, sp["name"], 13, (rn.centerx, rn.centery - S(2)), B.TX2 if stumm else B.CHAMP, max_b=rn.w - S(4))
        app.zonen.neu(rn, tipp=lambda q, t=t: app.spur_wahl(t, True))
        tl = mu["tlen"][t] or mu["len"]
        pos_t = int(z[52 + t]) if (z and spielt_hier) else -1
        zeile = mu["spuren"][t]
        klingt = M.dichte_maske(mu, t)
        for i in range(16):
            pos = ab + i
            rf = _r(app, x0 + i * fb + 1, y + 2, fb - 2, zh - 4)
            if pos >= tl:
                pygame.draw.rect(s, (16, 13, 11), rf, border_radius=S(4))
                continue
            st = zeile[pos]
            grund = B.KARTE2 if (i // 4) % 2 == 0 else (28, 22, 18)
            if st:
                kraft = 0.45 + 0.55 * st[0] / 127
                f = B.misch(grund, farbe, kraft * (0.45 if stumm else 1.0) * (1.0 if pos in klingt else 0.22))
                if st[3] < 100:
                    f = B.misch(grund, f, 0.35 + 0.65 * st[3] / 100)
                # Länge als Balken über die Folgefelder
                if st[2] > 1 and app.ist_synth(t):
                    lw = min(st[2], 16 - i) * S(fb) - S(4)
                    pygame.draw.rect(s, B.misch(grund, farbe, 0.3), (rf.x, rf.bottom - S(9), lw, S(6)), border_radius=3)
                vs = st[6] if len(st) > 6 else 0
                if vs:                                 # Versatz: das Feld rutscht sichtbar nach links (früher) oder rechts (später)
                    rf = rf.move(int(rf.w * vs / 120), 0)
                B.kasten(s, f, rf, 5)
                if st[0] >= 110:
                    pygame.draw.rect(s, (255, 250, 235), (rf.x + S(3), rf.y + S(3), rf.w - S(6), S(3)), border_radius=1)
                if app.ist_synth(t):
                    B.text(s, app.noten_name(st[1], t), 10, (rf.centerx, rf.centery + S(2)), (20, 14, 8))
                    if st[5]:
                        pygame.draw.line(s, (20, 14, 8), (rf.x + S(4), rf.bottom - S(5)), (rf.right - S(4), rf.bottom - S(11)), 2)
                elif st[1]:
                    B.text(s, f"{st[1]:+d}", 10, (rf.centerx, rf.centery + S(2)), (20, 14, 8))
                for k in range(st[4] - 1):
                    pygame.draw.rect(s, (20, 14, 8), (rf.x + S(5 + k * 6), rf.bottom - S(8), S(3), S(4)))
            else:
                B.kasten(s, grund, rf, 5)
            if pos == pos_t:
                B.kasten(s, (255, 252, 240), rf, 5, 2)
            if gewaehlt and pos == app.cur:
                B.kasten(s, B.GOLD2, rf.inflate(S(2), S(2)), 6, 2)
            app.zonen.neu(rf, tipp=lambda q, t=t, pos=pos: app.feld_tipp(t, pos))


def schieber(app, rect, name, wert, anteil, setzen, farbe=B.GOLD):
    """waagrechter Schieber zum Ziehen; setzen(anteil 0..1)"""
    s = app.s
    B.kasten(s, B.KARTE, rect, 8)
    fuell = pygame.Rect(rect.x, rect.y, int(rect.w * max(0.0, min(1.0, anteil))), rect.h)
    B.kasten(s, B.misch(B.KARTE, farbe, 0.45), fuell, 8)
    B.kasten(s, B.LINIE, rect, 8, 1)
    pygame.draw.rect(s, farbe, (fuell.right - S(3), rect.y + S(3), S(4), rect.h - S(6)), border_radius=2)
    B.text(s, name, 15, (rect.x + S(12), rect.centery), B.CHAMP, "links")
    B.text(s, wert, 17, (rect.right - S(12), rect.centery), B.GOLD2, "rechts", fett=True)

    def zieh(q):
        setzen(max(0.0, min(1.0, (q[0] - rect.x) / rect.w)))
    app.zonen.neu(rect, down=zieh, drag=zieh)


def spur_reiter(app, y, vorhoeren=True):
    p = app.projekt
    w = INHALT_B / 8
    z = app.z
    glut = app.__dict__.setdefault("reiter_glut", [0.0] * M.NT)
    for t in range(M.NT):
        r = _r(app, t * w + 1, y, w - 2, 36)
        farbe = B.SPUR_FARBEN[t]
        knopf(app, r, "", tipp=lambda q, t=t: app.spur_wahl(t, vorhoeren), aktiv=t == app.spur, farbe=farbe)
        # der Reiter blitzt auf, wenn auf der Spur gerade ein Ton spielt (Pegel der Spur) – so findet man die richtige Spur mit dem Auge
        pegel = min(1.0, z[5 + t] * 1.8) if z else 0.0
        glut[t] = pegel if pegel > glut[t] else glut[t] * 0.82
        g_ = glut[t] if glut[t] > 0.04 else 0.0
        if g_:
            if t != app.spur:
                B.kasten(app.s, B.misch(B.KARTE2, farbe, 0.15 + 0.6 * g_), r, 7)
            B.kasten(app.s, B.misch(farbe, (255, 250, 240), 0.55 * g_), r, 7, 2)
            pygame.draw.rect(app.s, B.misch(farbe, (255, 250, 240), 0.5), (r.x + S(5), r.y + S(3), int((r.w - S(10)) * g_), S(3)), border_radius=1)
        B.text(app.s, p["spuren"][t]["name"], 15, r.center, (255, 250, 240) if t == app.spur or g_ > 0.5 else B.CHAMP, fett=t == app.spur, max_b=r.w - S(6))
        if t in p.get("fest", []):                             # bleibt beim Würfeln: kleiner goldener Riegel
            pygame.draw.rect(app.s, B.GOLD2, (r.x + S(6), r.bottom - S(5), r.w - S(12), S(3)), border_radius=1)


def klang_ansicht(app):
    s, p = app.s, app.projekt
    spur_reiter(app, 44)
    sp = p["spuren"][app.spur]
    seiten = app.klang_seiten()
    app.kseite %= len(seiten)
    w = INHALT_B / len(seiten)
    for i, (name, _) in enumerate(seiten):
        r = _r(app, i * w + 2, 82, w - 4, 32)
        knopf(app, r, name, tipp=lambda q, i=i: setattr(app, "kseite", i), aktiv=i == app.kseite, groesse=13)
    for i, key in enumerate(seiten[app.kseite][1]):
        name, mn, mx, st, fmt = M.SPUR_REGLER[key]
        v = sp["p"][key]
        r = _r(app, 4, 120 + i * 62, INHALT_B - 8, 56)
        schieber(app, r, f"{i + 1}  {name}", fmt(v), (v - mn) / (mx - mn),
                 lambda a, key=key, mn=mn, mx=mx: app.spur_aendern(app.spur, key, wert=mn + a * (mx - mn)), B.SPUR_FARBEN[app.spur])
    synth = app.ist_synth()
    if synth:
        klang_name = f"{M.WELLEN[int(sp['p']['wave'])]} · {M.AKKORDE[int(sp['p']['chord'])]}"
    else:
        import klang
        nr = int(sp["p"]["sample"])
        eig = sp.get("eigen", "")
        klang_name = (eig[5:].split(" ", 1)[-1] if eig.startswith("frei/") else eig[:-4]) or (klang.NAMEN[nr].split("/")[1] if nr < len(klang.NAMEN) else "?")
    # unten: vier große Knöpfe, rechts daneben klein „fest“ und (abschaltbar) die beiden Daumen für den Klang dieser Spur
    daumen = app.e.get("daumen", True) and not synth
    klein = 3 if daumen else 1
    kb = 50
    bw = (INHALT_B - 8 - klein * kb) / 4
    r = _r(app, 4, 372, bw - 4, 52)
    knopf(app, r, "", tipp=lambda q: app.spur_wuerfeln())
    B.symbol(s, "wuerfel", (r.x + S(22), r.centery), S(11), B.GOLD2)
    B.text(s, "Spur würfeln", 12, (r.x + S(86), r.centery), B.CHAMP, max_b=r.w - S(44))
    knopf(app, _r(app, 4 + bw, 372, bw - 4, 52), "Synth" if synth else "Sample", tipp=lambda q: app.typ_wechsel(), groesse=15)
    B.text(s, "Art (antippen wechselt)", 9, (app.x0 + S(4 + bw * 1.5), app.y0 + S(416)), B.TX2)
    knopf(app, _r(app, 4 + 2 * bw, 372, bw - 4, 52), klang_name if not synth else "Klang wählen", tipp=lambda q: app.klang_wahl(), groesse=13,
          text_farbe=B.GOLD2 if not synth else B.CHAMP)
    B.text(s, "Sample wählen" if not synth else "macht ein Sample daraus", 9, (app.x0 + S(4 + bw * 2.5), app.y0 + S(416)), B.TX2)
    knopf(app, _r(app, 4 + 3 * bw, 372, bw - 4, 52), "Anspielen", groesse=14,
          down=lambda q: app.ton.cmd(c="trig", t=app.spur, n=app.vorgabe[1] if synth else 0, v=115), up=lambda q: app.ton.cmd(c="los", t=app.spur))
    x = 4 + 4 * bw
    fest = app.spur in p.get("fest", [])
    r = _r(app, x, 372, kb - 4, 52)
    knopf(app, r, "", tipp=lambda q: app.fest_schalten(), aktiv=fest, farbe=B.GOLD)
    B.text(s, "fest", 12, (r.centerx, r.centery - S(6)), (255, 250, 240) if fest else B.CHAMP, fett=fest)
    B.text(s, "bleibt", 9, (r.centerx, r.centery + S(11)), (60, 40, 10) if fest else B.TX2, max_b=r.w - S(2))
    if daumen:
        urteil = geschmack.urteil(app.spur_kennung() or "")
        for j, (zeichen, farbe, tun, an) in enumerate((("+", B.GRUEN, app.daumen_hoch, urteil == "gut"), ("–", B.ROT, app.daumen_runter, False))):
            r = _r(app, x + (j + 1) * kb, 372, kb - 4, 52)
            B.kasten(s, B.misch(B.KARTE2, farbe, 0.6 if an else 0.12), r, 7)
            B.kasten(s, farbe, r, 7, 2 if an else 1)
            B.text(s, zeichen, 24, (r.centerx, r.centery - S(7)), (255, 250, 240) if an else farbe, fett=True)
            B.text(s, "gut" if j == 0 else "raus", 9, (r.centerx, r.centery + S(13)), B.CHAMP if an else B.TX2)
            app.zonen.neu(r, tipp=lambda q, tun=tun: tun())


def mischer_fenster(app):
    """MIXER: Mischer · MIDI-Weg und Bühnen-Check nur übers Menü, Abschnitt „Bühne“ (beide aus der gemeinsamen Bibliothek)"""
    import zg
    if zg.da and app.mixseite == 1:
        return LE.check_seite(app, INHALT_B)
    if zg.da and app.mixseite == 2:
        return LE.midiweg_seite(app, INHALT_B)
    return mischer(app)


def mischer(app):
    s, p, z = app.s, app.projekt, app.z
    w = 608 / 8
    solo = getattr(app, "solo_maske", 0)

    def strip(x, breite, name, farbe, wert, mx, pegel, setzen, gewaehlt, tipp=None):
        rn = _r(app, x + 2, 44, breite - 4, 26)
        B.kasten(s, B.misch(B.KARTE2, farbe, 0.4 if gewaehlt else 0.1), rn, 6)
        B.text(s, name, 12, rn.center, B.CHAMP, max_b=rn.w - S(4))
        if tipp:
            app.zonen.neu(rn, tipp=tipp)
        rf = _r(app, x + 8, 76, breite - 16, 262)
        B.kasten(s, B.KARTE, rf, 8)
        if gewaehlt:
            B.kasten(s, farbe, rf, 8, 2)
        ph = int(rf.h * min(1.0, pegel))
        pygame.draw.rect(s, B.misch(B.KARTE, B.ROT if pegel > 0.95 else farbe, 0.5), (rf.x + S(3), rf.bottom - ph, rf.w - S(6), ph), border_radius=S(5))
        fy = rf.bottom - int(rf.h * wert / mx)
        pygame.draw.rect(s, B.CHAMP, (rf.x - S(3), fy - S(5), rf.w + S(6), S(10)), border_radius=S(4))
        B.text(s, f"{int(wert * 100)}", 11, (rf.centerx, rf.y + S(12)), B.TX2)

        def zieh(q):
            setzen(max(0.0, min(1.0, (rf.bottom - q[1]) / rf.h)) * mx)
        app.zonen.neu(rf, down=lambda q: (tipp(q) if tipp else None, zieh(q)), drag=zieh)
    for t in range(M.NT):
        sp = p["spuren"][t]
        x = t * w
        strip(x, w, sp["name"], B.SPUR_FARBEN[t], sp["p"]["vol"], 1.5, (z[5 + t] if z else 0) * 1.2,
              lambda v, t=t: app.spur_aendern(t, "vol", wert=v), t == app.spur, lambda q, t=t: app.spur_wahl(t))
        knopf(app, _r(app, x + 4, 344, w - 8, 38), "Solo", tipp=lambda q, t=t: app.solo(t), aktiv=bool(solo >> t & 1), farbe=B.GELB, groesse=13)
        knopf(app, _r(app, x + 4, 386, w - 8, 40), "Stumm", tipp=lambda q, t=t: app.stumm(t), aktiv=sp["p"]["mute"] > 0.5, farbe=B.ROT, groesse=13)
    spitze = max(z[13], z[14]) if z else 0
    strip(610, 78, "Summe", B.GOLD, p["g"]["vol"], 1.2, spitze, lambda v: app.glob_aendern("vol", wert=v), False)
    etwas_stumm = bool(solo) or any(sp_["p"]["mute"] > 0.5 for sp_ in p["spuren"])
    knopf(app, _r(app, 614, 344, 70, 38), "Alle laut", tipp=lambda q: ST._alle_laut(app), aktiv=etwas_stumm, farbe=B.GOLD, groesse=12)
    if z:
        if z[46] > 0.01:                                     # Mastering: Lautheit und Regelung (Kleber + Begrenzer) klein oben in der Summe
            r = _r(app, 616, 98, 66, 46)
            B.kasten(s, B.KARTE2, r, 5)
            B.text(s, "Master" + (" einf." if z[47] < 0.5 else ""), 9, (r.centerx, r.y + S(9)), B.GLUT)
            B.text(s, f"{z[42]:.1f} LUFS".replace(".", ",").replace("-", "−"), 11, (r.centerx, r.y + S(23)), B.GOLD2, max_b=r.w - S(4))
            B.text(s, f"Regel. {z[43] + z[44]:.1f} dB".replace(".", ","), 9, (r.centerx, r.y + S(37)), B.ROT if z[44] > 4 else B.TX2, max_b=r.w - S(4))
        else:
            B.text(s, "Begrenzer" if z[61] < 0.97 else "", 10, (app.x0 + S(649), app.y0 + S(326)), B.ROT)
        ein = min(1.0, z[15])
        r = _r(app, 614, 386, 70, 40)
        B.kasten(s, B.KARTE, r, 6)
        pygame.draw.rect(s, B.GRUEN if ein < 0.9 else B.ROT, (r.x + S(4), r.bottom - S(10), int((r.w - S(8)) * ein), S(5)), border_radius=2)
        B.text(s, "Eingang", 11, (r.centerx, r.y + S(13)), B.TX2)
        app.zonen.neu(r, tipp=lambda q: app.menue())


BILD_FARBE = {"fill": B.ORANGE, "build": B.GELB, "stutter": B.ROSA, "break": B.ROT, "drums": B.VIOLETT, "melodie": B.VIOLETT, "wurf": B.ROSA, "hall": B.GOLD,
              "sprung": B.GELB, "tauch": B.ORANGE, "roll": B.ROSA, "boden": B.ROT, "tops": B.VIOLETT, "bass": B.VIOLETT, "kick": B.ROT, "steig": B.ORANGE,
              "hoch": B.GELB, "zerre": B.ROT, "strudel": B.GRUEN, "bremse": B.GOLD}


def muster(app):
    """Das Spielen-Fenster (früher „Muster“ und „Live“): 0 Spielen · 1 Lied · 2 Mehr · 3 Effekt-Pult · 4 Bühne · 5 Radio"""
    return (spielen, lied, mehr, effekt_pult, buehne, radio_seite)[max(0, min(5, app.mseite))](app)


# ---------------------------------------------------------------------------------------------------------
# Radio (ab 1.66): läuft, würfelt in groben Abständen den nächsten Wurf und blendet hinüber
# ---------------------------------------------------------------------------------------------------------
def radio_seite(app):
    """Links der laufende Wurf, in der Mitte Uhr und was als Nächstes kommt, rechts der Sender.
    Darunter die Knöpfe zum Bewerten, Weiterschalten, Festhalten und Behalten – alles auch auf Tasten (siehe karte())."""
    import radio as RA
    s = app.projekt
    z = RA.zustand(app)
    laeuft = RA.an(app)
    B.text(app.s, "Radio", 11, (app.x0 + S(8), app.y0 + S(50)), B.TX2, "links")
    # ---- an/aus ----
    knopf(app, _r(app, 4, 60, 150, 44), "■ Radio aus" if laeuft else "▶ Radio an",
          tipp=lambda q: RA.umschalten(app), aktiv=laeuft, farbe=B.GRUEN if laeuft else B.GOLD, groesse=16)
    # ---- der laufende Wurf ----
    r = _r(app, 4, 110, 330, 150)
    B.kasten(app.s, B.KARTE2, r, 9)
    B.kasten(app.s, B.GOLD if laeuft else B.LINIE, r, 9, 2 if laeuft else 1)
    B.text(app.s, s.get("name", "Track"), 18, (r.x + S(10), r.y + S(16)), B.GOLD2, "links", fett=True, max_b=r.w - S(20))
    zeilen = [("Stil", s.get("stil", "") + " · " + (s.get("art", "") or "")),
              ("Charakter", s.get("charakter", "") or "–"),
              ("Liedform", s.get("form", "") or "–"),
              ("Tonart · Tempo", f"{M.tonart_text(s)} · {float(s['g']['bpm']):.0f} BPM")]
    for i, (k_, v_) in enumerate(zeilen):
        y = r.y + S(40 + i * 26)
        B.text(app.s, k_, 12, (r.x + S(10), y), B.TX2, "links")
        B.text(app.s, str(v_), 14, (r.right - S(10), y), B.CHAMP, "rechts", max_b=r.w - S(140))
    app.zonen.neu(r, tipp=lambda q: app.wurfkarte())
    # ---- Uhr und was als Nächstes kommt ----
    r2 = _r(app, 342, 110, 344, 150)
    B.kasten(app.s, B.KARTE2, r2, 9)
    B.kasten(app.s, B.LINIE, r2, 9, 1)
    B.text(app.s, "nächster Wurf in", 12, (r2.x + S(10), r2.y + S(16)), B.TX2, "links")
    B.text(app.s, RA.rest_text(app), 30, (r2.right - S(10), r2.y + S(22)), B.GLUT if laeuft else B.TX2, "rechts", fett=True)
    r_bal = pygame.Rect(r2.x + S(10), r2.y + S(52), r2.w - S(20), S(7))
    B.kasten(app.s, B.KARTE, r_bal, 2)
    rest_ = RA.rest(app)
    if laeuft and rest_ is not None:
        voll = max(1.0, RA.minuten(app.e) * 60.0)
        B.kasten(app.s, B.GLUT, pygame.Rect(r_bal.x, r_bal.y, max(S(2), int(r_bal.w * max(0.0, min(1.0, 1.0 - rest_ / voll)))), r_bal.h), 2)
    B.text(app.s, "danach", 12, (r2.x + S(10), r2.y + S(76)), B.TX2, "links")
    B.text(app.s, RA.naechster_text(app), 13, (r2.x + S(10), r2.y + S(96)), B.CHAMP if z.get("naechster") else B.TX2, "links", max_b=r2.w - S(20))
    B.text(app.s, f"Sender: {RA.sender(app.e)[1]}  ·  {RA.WANN_TEXT[RA.wann(app.e)]}", 12, (r2.x + S(10), r2.y + S(124)), B.GOLD2, "links", max_b=r2.w - S(20))
    app.zonen.neu(r2, tipp=lambda q: app.radio_sender_liste())
    # ---- bedienen ----
    kn = [("+  gut", lambda q: RA.bewerten(app, True), B.GRUEN),
          ("−  raus", lambda q: RA.bewerten(app, False), B.ROT),
          ("▶▶ nächster", lambda q: RA.weiter(app), B.ORANGE),
          ("‖ festhalten" if not z.get("fest") else "▶ freigeben", lambda q: RA.festhalten(app), B.GELB),
          ("♥ behalten", lambda q: RA.behalten(app), B.GOLD)]
    for i, (t_, f_, c_) in enumerate(kn):
        knopf(app, _r(app, 4 + i * 137, 268, 133, 44), t_, tipp=f_, farbe=c_,
              aktiv=(i == 3 and bool(z.get("fest"))), groesse=14)
    # ---- Einstellungen auf einen Blick (antippen ändert) ----
    e = app.e
    ein = [(f"alle {RA.minuten(e)} min", lambda q: app.radio_einst("radio_min"), RA.wann(e) != "kette"),
           (RA.WANN_TEXT[RA.wann(e)], lambda q: app.radio_einst("radio_wann"), True),
           ("Tonart hält" if e.get("radio_tonart", True) else "Tonart wandert", lambda q: app.radio_einst("radio_tonart"), bool(e.get("radio_tonart", True))),
           ("Tempo hält" if RA.tempo_art(e) == "halten" else "Tempo frei", lambda q: app.radio_einst("radio_tempo"), RA.tempo_art(e) == "halten"),
           ("nur was gefällt" if e.get("radio_nur_gut") else "alles spielen", lambda q: app.radio_einst("radio_nur_gut"), bool(e.get("radio_nur_gut")))]
    for i, (t_, f_, a_) in enumerate(ein):
        knopf(app, _r(app, 4 + i * 137, 318, 133, 40), t_, tipp=f_, aktiv=a_, farbe=B.GOLD2, groesse=12)
    halte_knopf(app, _r(app, 4, 364, 200, 42), "● Mitschnitt läuft" if app.mitschnitt else "● Langspur mitschneiden", "mitschnitt",
                aktiv=bool(app.mitschnitt), groesse=13)
    B.text(app.s, "ADMIN halten + diesen Knopf 5 s: die ganze Radio-Stunde landet in einer Datei", 11,
           (app.x0 + S(212), app.y0 + S(378)), B.TX2, "links", max_b=S(470))
    knopf(app, _r(app, 596, 42, 92, 22), "◂ Lied", tipp=lambda q: setattr(app, "mseite", 1), groesse=11)
    knopf(app, _r(app, 160, 60, 174, 44), f"Sender: {RA.sender(app.e)[1]}", tipp=lambda q: app.radio_sender_liste(), groesse=13, farbe=B.GOLD2)
    _seiten_punkte(app, 2, "Radio · ZS3 nochmal = Spielen")


def buehne(app):
    """Bühne: das Layout ist einstellbar (MENU → „Bühnen-Layout“) – Standard (mit FX-Knopf), zum Ausprobieren B (Pads mit Wellen und
    Stimm-Effekten), A (Bank-Regal) oder C (Lied im Blick)."""
    {"pads": _buehne_b, "regal": _buehne_a, "lied": _buehne_c}.get(app.buehnen_layout(), _buehne_klassisch)(app)


def start_marke(app, r, i, start):
    """▶ an der Variation, mit der das nächste Play beginnt (nur solange die Musik steht)"""
    if i != start:
        return
    s = app.s
    B.kasten(s, B.GRUEN, r, 7, 2)
    pygame.draw.polygon(s, B.GRUEN, [(r.x + S(3), r.y + S(3)), (r.x + S(3), r.y + S(13)), (r.x + S(11), r.y + S(8))])


def start_fuer_raster(app):
    """welche Variation „▶ startet hier“ zeigt: solange die Musik steht (oder auf den Takt von außen wartet), sonst keine"""
    return app.start_variation() if (not app.spielt() or app.wartet_auf_takt()) else -1


def _buehne_klassisch(app):
    """Bühne (geteilte Bühne): links die Variationen, rechts acht Pads (Stimmen, Rufe, Effekte – auf die nächste Achtel),
    darunter die Halte-Effekte F1–F4 und das Würfeln. Pads gehen auch mit REC halten + Nummern-Taste."""
    s, p, z = app.s, app.projekt, app.z
    spielt = int(z[2]) if (z and z[0] > 0.5) else -1
    vor = int(z[3]) if z else -1
    blink = int(time.monotonic() * 4) % 2
    start_ = start_fuer_raster(app)
    titel = p.get("titel") or []
    B.text(s, "Variationen · ZS3 halten + Nummer", 10, (app.x0 + S(8), app.y0 + S(51)), B.TX2, "links")
    for i in range(M.NPAT):
        r = _r(app, 4 + (i % 4) * 76, 58 + (i // 4) * 66, 72, 62)
        leer = M.muster_leer(p["muster"][i])
        akt = i == p["akt"]
        farbe = B.GRUEN if i == spielt else (B.GOLD if akt else B.LINIE)
        B.kasten(s, B.misch(B.KARTE2, farbe, 0.45 if (akt or i == spielt) else 0.0) if not leer else (18, 15, 12), r, 7)
        B.kasten(s, B.GOLD2 if (i == vor and blink) else farbe, r, 7, 3 if (i == spielt or i == vor) else 1)
        B.text(s, M.MUSTER_NAMEN[i], 16, (r.x + S(8), r.y + S(16)), B.CHAMP if not leer else B.LINIE, "links", fett=True)
        if not leer and i < len(titel):
            B.text(s, str(titel[i]), 10, (r.x + S(8), r.bottom - S(14)), B.GRUEN if i == spielt else B.TX2, "links", max_b=r.w - S(12))
        if not leer:
            start_marke(app, r, i, start_)
            app.zonen.neu(r, tipp=lambda q, i=i: app.variation_waehlen(i))
    # ---- Pads ----
    bel = app.pad_belegung()
    jetzt = time.monotonic()
    B.text(s, "Pads · REC halten + Nummer · REC + Regler 1/2 = Stimm-Effekt", 10, (app.x0 + S(314), app.y0 + S(51)), B.TX2, "links")
    for i, pd in enumerate(bel):
        r = _r(app, 312 + (i % 4) * 95, 58 + (i // 4) * 104, 91, 100)
        farbe = B.SPUR_FARBEN[pd["farbe"]]
        da = bool(pd["kennung"])
        blitz = jetzt - app.pad_blitz.get(i, -9) < 0.25
        B.kasten(s, B.misch(B.KARTE2, farbe, 0.75 if blitz else 0.16) if da else (18, 15, 12), r, 9)
        B.kasten(s, (255, 250, 240) if blitz else (farbe if da else B.LINIE), r, 9, 2 if blitz else 1)
        B.text(s, str(i + 1), 10, (r.x + S(10), r.y + S(12)), B.TX2, "links")
        name_ = pd["name"] if da else "–"
        zeilen_ = [name_]
        if len(name_) > 9 and " " in name_:                     # lange Rufe in zwei Zeilen
            mitte_ = min((i_ for i_, c_ in enumerate(name_) if c_ == " "), key=lambda i_: abs(i_ - len(name_) / 2))
            zeilen_ = [name_[:mitte_], name_[mitte_ + 1:]]
        for j_, z_ in enumerate(zeilen_):
            B.text(s, z_, 14, (r.centerx, r.centery + S(9) * (2 * j_ - (len(zeilen_) - 1))), (255, 250, 240) if blitz else B.CHAMP, fett=True, max_b=r.w - S(10))
        if da:
            _plus_punkte(app, r, pd)
            app.zonen.neu(r, down=lambda q, i=i: (app.pad_spielen(i), app.pad_halten(i, True)), up=lambda q, i=i: app.pad_halten(i, False))
    _bank_leiste(app, 312, 266, 376, 30)                        # Bank-Leiste: ◂ vier Kategorien ▸
    fx = app.stimm_fx()                                         # darunter: Stimm-Effekt (antippen = nächster; REC + Regler 1/2), Pegel, Mikro
    rf = _r(app, 312, 300, 170, 22)
    stimm_fx_knopf(app, rf, ("FX " + app.stimm_fx_name()) if fx else ("FX " + app.stimm_fx_name(zuletzt=True) + " aus"), fx, 11)
    if fx:                                                      # die Stärke als feiner Strich unten im Knopf
        B.kasten(s, app.STIMM_FX_FARBE[fx], (rf.x + S(6), rf.bottom - S(3), max(1, int((rf.w - S(12)) * app.stimm_fx_st())), S(2)), 0)
    knopf(app, _r(app, 486, 300, 96, 22), f"Pegel {int(round(app.pad_wert('pad_laut') * 100))} %", tipp=lambda q: app.pad_pegel_weiter(), groesse=11)
    rm = _r(app, 586, 300, 102, 22)                             # Mikro: aufnehmen → neue Bank (REC halten + PLAY)
    if app.mikro_an:
        sek = int(time.monotonic() - app.mikro_seit)
        halte_knopf(app, rm, f"■ {sek} s", "mikro", groesse=11, text_farbe=B.ROT if int(jetzt * 2) % 2 else B.CHAMP)
    else:
        halte_knopf(app, rm, "● Mikro", "mikro", groesse=11, text_farbe=B.ROT)
    # ---- Halte-Effekte F1–F4 (wie im Spielen-Fenster) ----
    for i in range(4):
        key = app.f_belegung(f"Muster:F{i + 1}")
        r = _r(app, 4 + i * 171, 326, 167, 46)
        farbe = BILD_FARBE.get(key, B.LINIE)
        an = bool(key) and app.f_aktiv(key)
        B.kasten(s, B.misch(B.KARTE, farbe, 0.6 if an else 0.08), r, 7)
        B.kasten(s, farbe if an else B.LINIE, r, 7, 1)
        name = app.F_EFFEKTE.get(key, "").split(" (")[0] if key else "–"
        B.text(s, f"F{i + 1}", 10, (r.x + S(10), r.centery), B.TX2, "links")
        B.text(s, name, 13, (r.centerx + S(8), r.centery), (255, 250, 240) if an else B.CHAMP, max_b=r.w - S(36))
        if key:
            app.zonen.neu(r, down=lambda q, key=key: app.effekt_halten(key, True), up=lambda q, key=key: app.effekt_halten(key, False))
    _wuerfel_zeile(app, 378, 44)
    if app.e["lied"] and p.get("kette"):                        # die Lied-Kette als schmale Zeitleiste
        zeitleiste(app, _r(app, 4, 424, INHALT_B - 8, 5), beschriften=False)
    else:
        B.text(s, "Bühne · ZS3 = Spielen", 9, (app.x0 + S(290), app.y0 + S(426)), B.TX2, "links")



# ---------------------------------------------------------------- Bühnen-Layouts A · B · C (ab 0.72)
def _variationen(app, x, y, w, h):
    """die sechzehn Variationen als 4×4-Feld in diesem Rechteck"""
    s, p, z = app.s, app.projekt, app.z
    spielt = int(z[2]) if (z and z[0] > 0.5) else -1
    vor = int(z[3]) if z else -1
    blink = int(time.monotonic() * 4) % 2
    start_ = start_fuer_raster(app)
    titel = p.get("titel") or []
    tw, th = (w - 3 * 4) / 4.0, (h - 3 * 4) / 4.0
    for i in range(M.NPAT):
        r = _r(app, x + (i % 4) * (tw + 4), y + (i // 4) * (th + 4), tw, th)
        leer = M.muster_leer(p["muster"][i])
        akt = i == p["akt"]
        farbe = B.GRUEN if i == spielt else (B.GOLD if akt else B.LINIE)
        B.kasten(s, B.misch(B.KARTE2, farbe, 0.45 if (akt or i == spielt) else 0.0) if not leer else (18, 15, 12), r, 7)
        B.kasten(s, B.GOLD2 if (i == vor and blink) else farbe, r, 7, 3 if (i == spielt or i == vor) else 1)
        B.text(s, M.MUSTER_NAMEN[i], 16 if tw >= 60 else 14, (r.x + S(6), r.y + S(13)), B.CHAMP if not leer else B.LINIE, "links", fett=True)
        if not leer and i < len(titel) and th >= 44:
            B.text(s, str(titel[i]), 9, (r.x + S(6), r.bottom - S(11)), B.GRUEN if i == spielt else B.TX2, "links", max_b=r.w - S(8))
        if not leer:
            start_marke(app, r, i, start_)
            app.zonen.neu(r, tipp=lambda q, i=i: app.variation_waehlen(i))


def _pads(app, x, y, w, h, welle=False):
    """die acht Pads (2 × 4); mit welle: kleines Wellenbild und ein Balken, wie weit der Satz schon ist"""
    s = app.s
    bel = app.pad_belegung()
    jetzt = time.monotonic()
    pw, ph = (w - 3 * 4) / 4.0, (h - 4) / 2.0
    for i, pd in enumerate(bel):
        r = _r(app, x + (i % 4) * (pw + 4), y + (i // 4) * (ph + 4), pw, ph)
        farbe = B.SPUR_FARBEN[pd["farbe"]]
        da = bool(pd["kennung"])
        blitz = jetzt - app.pad_blitz.get(i, -9) < 0.25
        B.kasten(s, B.misch(B.KARTE2, farbe, 0.75 if blitz else 0.16) if da else (18, 15, 12), r, 9)
        B.kasten(s, (255, 250, 240) if blitz else (farbe if da else B.LINIE), r, 9, 2 if blitz else 1)
        B.text(s, str(i + 1), 10, (r.x + S(9), r.y + S(11)), B.TX2, "links")
        name_ = pd["name"] if da else "–"
        zeilen_ = [name_]
        if len(name_) > 9 and " " in name_:
            mitte_ = min((i_ for i_, c_ in enumerate(name_) if c_ == " "), key=lambda i_: abs(i_ - len(name_) / 2))
            zeilen_ = [name_[:mitte_], name_[mitte_ + 1:]]
        ny = r.centery - (S(10) if welle else 0)
        for j_, z_ in enumerate(zeilen_):
            B.text(s, z_, 13, (r.centerx, ny + S(8) * (2 * j_ - (len(zeilen_) - 1))), (255, 250, 240) if blitz else B.CHAMP, fett=True, max_b=r.w - S(8))
        if welle and da:
            werte, _ = app.pad_welle(pd)
            fs = app.pad_fortschritt(i, pd)
            if werte:
                bx, bw = r.x + S(7), r.w - S(14)
                unten, hoch = r.bottom - S(9), S(16)
                schritt = bw / float(len(werte))
                for k, v in enumerate(werte):
                    gespielt = fs is not None and k / float(len(werte)) < fs
                    hh = max(S(1), int(hoch * v))
                    pygame.draw.rect(s, farbe if gespielt else B.misch(B.KARTE2, farbe, 0.45),
                                     (int(bx + k * schritt), unten - hh, max(1, int(schritt) - 1), hh))
            if fs is not None:
                pygame.draw.rect(s, farbe, (r.x + S(4), r.bottom - S(5), int((r.w - S(8)) * min(1.0, fs)), S(3)), border_radius=S(1))
        if da:
            _plus_punkte(app, r, pd)
            app.zonen.neu(r, down=lambda q, i=i: (app.pad_spielen(i), app.pad_halten(i, True)), up=lambda q, i=i: app.pad_halten(i, False))


def _plus_punkte(app, r, pd):
    """Pluspunkte (Pad 2 s halten → „+ mag ich“) als goldene Punkte oben rechts; „eher nicht“ als kleiner roter Strich"""
    e = app.pad_info(pd["kennung"])
    for k in range(int(e.get("plus", 0))):
        pygame.draw.circle(app.s, B.GOLD2, (r.right - S(9) - k * S(8), r.y + S(10)), S(3))
    if e.get("minus"):
        pygame.draw.rect(app.s, B.ROT, (r.right - S(16), r.y + S(9), S(9), S(2)))


def _kategorie_reiter(app, x, y, w, h):
    """Reiter über den Pads: Stimmen · Sätze · Griechen · Nietzsche · Hume · Trash · Effekte · ● Eigene.
    Antippen = in die Kategorie (dorthin, wo man zuletzt war); nochmal = nächste Bank der Kategorie."""
    s = app.s
    alle = app.pad_kategorien()
    jetzt_k = pads.kategorie(app.pad_bank())
    sicht = max(4, int(w // 54))                                # so viele, wie lesbar nebeneinander passen; der Rest wandert mit
    kats = alle
    if len(alle) > sicht:
        ki = next((j for j, (k, _) in enumerate(alle) if k == jetzt_k), 0)
        start = max(0, min(len(alle) - (sicht - 2), ki - (sicht - 2) // 2))
        kats = alle[start:start + sicht - 2]
        for seite, d in ((0, -1), (1, 1)):                      # ◂ ▸ an den Enden: vorige / nächste Kategorie
            r = _r(app, x if seite == 0 else x + w - 22, y, 22, h)
            B.kasten(s, B.KARTE2, r, 6)
            B.symbol(s, "pfeil_l" if seite == 0 else "pfeil_r", r.center, S(6), B.GOLD)
            ziel = alle[(ki + d) % len(alle)][0]
            app.zonen.neu(r, tipp=lambda q, ziel=ziel: app.pad_kategorie_tipp(ziel))
        x, w = x + 25, w - 50
    bw = (w - (len(kats) - 1) * 3) / float(len(kats))
    for j, (k, baenke) in enumerate(kats):
        r = _r(app, x + j * (bw + 3), y, bw, h)
        an = k == jetzt_k
        farbe = B.ROT if k == pads.EIGENE else B.GOLD
        B.kasten(s, B.misch(B.KARTE2, farbe, 0.55) if an else B.KARTE2, r, 6)
        B.kasten(s, farbe if an else B.LINIE, r, 6, 1)
        eng = r.w <= S(44)
        B.text(s, k if not eng else {"Stimmen": "Stimme", "Griechen": "Grieche", "Nietzsche": "Nietz.", "Effekte": "FX", "Feminismus": "Femin.",
                                     "Rausch & Visionen": "Rausch"}.get(k, k),
               9 if eng else 11, r.center, (255, 250, 240) if an else B.CHAMP, fett=an and not eng, max_b=r.w - S(2))
        app.zonen.neu(r, tipp=lambda q, k=k: app.pad_kategorie_tipp(k))


def _bank_leiste(app, x, y, w, h, sichtbar=4):
    """Bank-Leiste der Standard-Bühne: ◂ / ▸ = vorige / nächste Bank, dazwischen vier Kategorien (die aktuelle mit „3/13“).
    Kategorie antippen = dorthin (wo man zuletzt war), nochmal = nächste Bank darin."""
    s = app.s
    kats = app.pad_kategorien()
    b = app.pad_bank()
    jetzt_k = pads.kategorie(b)
    ki = next((j for j, (k, _) in enumerate(kats) if k == jetzt_k), 0)
    n = min(sichtbar, len(kats))
    start = max(0, min(len(kats) - n, ki - 1))                  # die aktuelle steht an zweiter Stelle, solange es geht
    pw = 30
    for seite, (zeichen, d) in enumerate((("pfeil_l", -1), ("pfeil_r", 1))):
        r = _r(app, x if seite == 0 else x + w - pw, y, pw, h)
        B.kasten(s, B.KARTE2, r, 7)
        B.symbol(s, zeichen, r.center, S(8), B.GOLD)
        app.zonen.neu(r, tipp=lambda q, d=d: app.pad_bank_weiter(d))
    cw = (w - 2 * pw - 2 * 4 - (n - 1) * 3) / float(n)
    for j in range(n):
        k, baenke = kats[start + j]
        r = _r(app, x + pw + 4 + j * (cw + 3), y, cw, h)
        an = k == jetzt_k
        farbe = B.ROT if k == pads.EIGENE else B.GOLD
        B.kasten(s, B.misch(B.KARTE2, farbe, 0.5) if an else B.KARTE2, r, 7)
        B.kasten(s, farbe if an else B.LINIE, r, 7, 2 if an else 1)
        if an:
            nr = baenke.index(b) + 1 if b in baenke else 1
            B.text(s, k, 12, (r.centerx, r.centery - S(6)), (255, 250, 240), fett=True, max_b=r.w - S(6))
            B.text(s, f"{nr}/{len(baenke)}", 10, (r.centerx, r.centery + S(8)), B.GOLD2)
        else:
            B.text(s, k, 12, r.center, B.CHAMP, max_b=r.w - S(6))
        app.zonen.neu(r, tipp=(lambda q: app.pad_kategorie_liste()) if an else (lambda q, k=k: app.pad_kategorie_tipp(k)))


def _bank_punkte(app, x, y, w, h):
    """„Griechen 3 von 7“ und je Bank der Kategorie ein Punkt (antippen = diese Bank)"""
    s = app.s
    b = app.pad_bank()
    baenke = dict(app.pad_kategorien()).get(pads.kategorie(b)) or [b]
    nr = baenke.index(b) + 1 if b in baenke else 1
    B.text(s, f"{b} · {nr} von {len(baenke)}", 11, (app.x0 + S(x + 2), app.y0 + S(y + h / 2.0)), B.GOLD2, "links")
    px = x + 150
    for j, bb in enumerate(baenke[:24]):
        mx, my = app.x0 + S(px + j * 14), app.y0 + S(y + h / 2.0)
        pygame.draw.circle(s, B.GOLD if bb == b else B.LINIE, (mx, my), S(4 if bb == b else 3))
        app.zonen.neu(pygame.Rect(mx - S(7), my - S(8), S(14), S(16)), tipp=lambda q, bb=bb: (app.e.__setitem__("pad_bank", bb), app.pads_laden(), app.melde("Pad-Bank " + app.pad_bank_text(), 1.2)))


def _pad_unterzeile(app, x, y, w, h, fx_knopf=True):
    """unter den Pads: Bank ◂ ▸ · (Stimm-Effekt) · Pad-Pegel · Mikro"""
    s = app.s
    jetzt = time.monotonic()
    rest = w - 62 - 4 - 70 - 4 - ((112 + 4) if fx_knopf else 0)
    _pfeile(app, x, y, rest, h, app.pad_bank_text() if rest >= 190 else app.pad_bank(), lambda: app.pad_bank_weiter(-1), lambda: app.pad_bank_weiter(1), groesse=12)
    xx = x + rest + 4
    if fx_knopf:
        fx = app.stimm_fx()
        rf = _r(app, xx, y, 112, h)
        stimm_fx_knopf(app, rf, ("FX " + app.stimm_fx_name(True)) if fx else "FX aus", fx, 12)
        if fx:
            B.kasten(s, app.STIMM_FX_FARBE[fx], (rf.x + S(6), rf.bottom - S(4), max(1, int((rf.w - S(12)) * app.stimm_fx_st())), S(2)), 0)
        xx += 116
    knopf(app, _r(app, xx, y, 70, h), f"{int(round(app.pad_wert('pad_laut') * 100))} %", tipp=lambda q: app.pad_pegel_weiter(), groesse=12)
    rm = _r(app, xx + 74, y, 62, h)
    if app.mikro_an:
        halte_knopf(app, rm, f"■ {int(jetzt - app.mikro_seit)} s", "mikro", groesse=12,
                    text_farbe=B.ROT if int(jetzt * 2) % 2 else B.CHAMP)
    else:
        halte_knopf(app, rm, "● Mikro", "mikro", groesse=12, text_farbe=B.ROT)


def _fx_zeichen(s, art, c, r, farbe):
    """kleine Bildzeichen für die Stimm-Effekte – ohne Schrift"""
    x, y = c
    lw = max(1, r // 5)
    if art == 1:                                                # Radio: Kasten, Lautsprecher, Antenne
        pygame.draw.rect(s, farbe, (x - r, y - r // 2, 2 * r, r + r // 2), lw, border_radius=2)
        pygame.draw.circle(s, farbe, (x + r // 3, y + r // 6), r // 3, lw)
        pygame.draw.line(s, farbe, (x - r // 2, y - r // 2), (x + r // 2, y - r), lw)
    elif art == 2:                                              # Rückwärts: zwei Dreiecke nach links
        for dx in (0, r):
            pygame.draw.polygon(s, farbe, [(x - r + dx, y), (x + dx, y - r * 2 // 3), (x + dx, y + r * 2 // 3)])
    elif art in (3, 4):                                         # Tief / Hoch: Pfeil
        rt = 1 if art == 3 else -1
        pygame.draw.line(s, farbe, (x, y - r * rt), (x, y + r // 3 * rt), lw + 1)
        pygame.draw.polygon(s, farbe, [(x - r * 2 // 3, y + r // 4 * rt), (x + r * 2 // 3, y + r // 4 * rt), (x, y + r * rt)])
    elif art == 5:                                              # Stotter: gleiche kurze Striche
        for k in range(4):
            pygame.draw.rect(s, farbe, (x - r + k * r // 2, y - r // 2, max(2, r // 4), r))
    elif art == 6:                                              # Einfrieren: Schneeflocke
        for a in range(3):
            dx, dy = int(r * math.cos(a * math.pi / 3)), int(r * math.sin(a * math.pi / 3))
            pygame.draw.line(s, farbe, (x - dx, y - dy), (x + dx, y + dy), lw)
    elif art == 7:                                              # Chor: drei Köpfe
        for dx, dy in ((-r * 2 // 3, r // 4), (0, -r // 4), (r * 2 // 3, r // 4)):
            pygame.draw.circle(s, farbe, (x + dx, y + dy), max(2, r // 3), lw)
    elif art == 8:                                              # Wortsalat: verstreute Stücke
        for dx, dy in ((-r, -r // 2), (-r // 4, r // 3), (r // 2, -r // 2), (r - r // 4, r // 2), (-r // 2, r * 2 // 3)):
            pygame.draw.rect(s, farbe, (x + dx - r // 5, y + dy - r // 5, max(2, r * 2 // 5), max(2, r * 2 // 5)))


def _fx_feld(app, x, y, w, h):
    """rechts neben den Pads: die acht Stimm-Effekte als kleine Bildzeichen (antippen = an, nochmal = aus) und darunter die Stärke"""
    s = app.s
    fx, st = app.stimm_fx(), app.stimm_fx_st()
    B.text(s, "Stimm-Effekt", 10, (app.x0 + S(x + w / 2.0), app.y0 + S(y + 7)), B.TX2)
    tw, th = (w - 4) / 2.0, (h - 16 - 40 - 3 * 4) / 4.0
    for k in range(1, 9):
        j = k - 1
        r = _r(app, x + (j % 2) * (tw + 4), y + 16 + (j // 2) * (th + 4), tw, th)
        an = k == fx
        farbe = app.STIMM_FX_FARBE[k]
        B.kasten(s, B.misch(B.KARTE2, farbe, 0.5) if an else B.KARTE2, r, 6)
        B.kasten(s, farbe if an else B.LINIE, r, 6, 2 if an else 1)
        _fx_zeichen(s, k, (r.centerx, r.y + int(r.h * 0.4)), S(8), (255, 250, 240) if an else farbe)
        B.text(s, ("", "Radio", "Rückw.", "Tief", "Hoch", "Stotter", "Frieren", "Chor", "Salat")[k], 9, (r.centerx, r.bottom - S(7)), (255, 250, 240) if an else B.TX2, max_b=r.w - S(2))
        app.zonen.neu(r, tipp=lambda q, k=k: app.stimm_fx_setzen(0 if app.stimm_fx() == k else k))
    rb = _r(app, x, y + h - 36, w, 36)                          # Stärke: antippen oder ziehen
    B.kasten(s, B.KARTE2, rb, 6)
    farbe = app.STIMM_FX_FARBE[fx] if fx else B.LINIE
    innen = pygame.Rect(rb.x + S(5), rb.bottom - S(12), rb.w - S(10), S(7))
    B.kasten(s, B.KARTE, innen, 3)
    B.kasten(s, farbe, pygame.Rect(innen.x, innen.y, max(S(2), int(innen.w * st)), innen.h), 3)
    B.text(s, f"Stärke {int(round(st * 100))} %" if fx else "aus", 11, (rb.centerx, rb.y + S(11)), B.CHAMP if fx else B.TX2)

    def setzen(q):
        app.stimm_fx_st_dreh(wert=round(max(0.0, min(1.0, (q[0] - innen.x) / float(max(1, innen.w)))) * 20) / 20.0)
    app.zonen.neu(rb, down=setzen, drag=setzen)


def _halte_zeile(app, x, y, w, h):
    """die Halte-Effekte F1–F4 (wie im Spielen-Fenster)"""
    s = app.s
    bw = (w - 3 * 4) / 4.0
    for i in range(4):
        key = app.f_belegung(f"Muster:F{i + 1}")
        r = _r(app, x + i * (bw + 4), y, bw, h)
        farbe = BILD_FARBE.get(key, B.LINIE)
        an = bool(key) and app.f_aktiv(key)
        B.kasten(s, B.misch(B.KARTE, farbe, 0.6 if an else 0.08), r, 7)
        B.kasten(s, farbe if an else B.LINIE, r, 7, 1)
        B.text(s, f"F{i + 1}", 10, (r.x + S(9), r.centery), B.TX2, "links")
        B.text(s, app.F_EFFEKTE.get(key, "").split(" (")[0] if key else "–", 13, (r.centerx + S(8), r.centery), (255, 250, 240) if an else B.CHAMP,
               max_b=r.w - S(34))
        if key:
            app.zonen.neu(r, down=lambda q, key=key: app.effekt_halten(key, True), up=lambda q, key=key: app.effekt_halten(key, False))


def _wuerfel_klein(app, x, y, h):
    """Würfeln in kleinen Teilen: Würfel · Stil ◂ ▸ (darunter die Art) · + · –"""
    s, p = app.s, app.projekt
    r = _r(app, x, y, 104, h)

    def wuerfel_los(q):
        if time.monotonic() - app.wuerfel_druck > 0.6:
            app.uebergang_liste()
        else:
            app.wuerfeln(app.stil())
    knopf(app, r, "", down=lambda q: setattr(app, "wuerfel_druck", time.monotonic()), tipp=wuerfel_los, farbe=B.GOLD, aktiv=True)
    fs = wechsel.fortschritt(app)
    if fs:
        B.kasten(s, B.misch(B.GOLD, B.GLUT, 0.6), pygame.Rect(r.x, r.y, max(S(6), int(r.w * fs[0])), r.h), 7)
        B.text(s, f"{int(fs[0] * 100)} %", 14, (r.x + S(64), r.centery), (255, 250, 240), fett=True)
    else:
        B.text(s, "Würfeln", 13, (r.x + S(64), r.centery), (255, 250, 240), fett=True)
    B.symbol(s, "wuerfel", (r.x + S(18), r.centery), S(9), (255, 250, 240))
    rs = _r(app, x + 108, y, 196, h)
    B.kasten(s, B.KARTE2, rs, 7)
    B.kasten(s, B.GOLD, rs, 7, 1)
    B.symbol(s, "pfeil_l", (rs.x + S(12), rs.centery), S(7), B.GOLD)
    B.symbol(s, "pfeil_r", (rs.right - S(12), rs.centery), S(7), B.GOLD)
    B.text(s, app.stil(), 13, (rs.centerx, rs.centery - S(7)), B.GOLD2, fett=True, max_b=rs.w - S(48))
    B.text(s, "Art: " + app.art(), 9, (rs.centerx, rs.centery + S(10)), B.TX2, max_b=rs.w - S(48))

    def stil_tipp(q):
        if q[0] < rs.x + S(34):
            app.stil_weiter(-1)
        elif q[0] > rs.right - S(34):
            app.stil_weiter(1)
        elif q[1] > rs.centery + S(4):
            app.art_weiter(1)
        else:
            app.stil_liste()
    app.zonen.neu(rs, tipp=stil_tipp)
    urteil = getattr(app, "wurf_bewertet", (None, None))
    hier = urteil[0] == (p.get("name"), p.get("saat"))
    for j, (zeichen, farbe, gut_) in enumerate((("+", B.GRUEN, True), ("–", B.ROT, False))):
        rb = _r(app, x + 308 + j * 52, y, 48, h)
        an = hier and urteil[1] == gut_
        B.kasten(s, B.misch(B.KARTE2, farbe, 0.6 if an else 0.14), rb, 7)
        B.kasten(s, farbe, rb, 7, 2 if an else 1)
        B.text(s, zeichen, 18, rb.center, (255, 250, 240) if an else farbe, fett=True)
        app.zonen.neu(rb, tipp=lambda q, gut_=gut_: app.wurf_bewerten(gut_))


def _unten_kette(app):
    p = app.projekt
    if app.e["lied"] and p.get("kette"):
        zeitleiste(app, _r(app, 4, 424, INHALT_B - 8, 5), beschriften=False)


def _buehne_b(app):
    """B · Pads mit Wellenbild und Stimm-Effekten: links die Variationen, in der Mitte die Bank-Reiter über den Pads,
    rechts die acht Stimm-Effekte mit Stärke; darunter die Halte-Effekte und das Würfeln in kleinen Teilen."""
    _variationen(app, 4, 52, 206, 266)
    _kategorie_reiter(app, 214, 52, 380, 24)
    _pads(app, 214, 80, 380, 208, welle=True)
    _pad_unterzeile(app, 214, 292, 380, 26, fx_knopf=False)
    _fx_feld(app, 598, 52, 90, 266)
    _halte_zeile(app, 4, 324, 684, 44)
    _wuerfel_klein(app, 4, 374, 44)
    _wurf_rest(app, 418, 374, 270, 44)
    _unten_kette(app)


def _wurf_rest(app, x, y, w, h):
    """rechts neben dem kleinen Würfeln: wo das Lied steht (oder ein Hinweis)"""
    s, p = app.s, app.projekt
    r = _r(app, x, y, w, h)
    B.kasten(s, B.KARTE, r, 7)
    if app.e["lied"] and p.get("kette"):
        B.text(s, _was_kommt(app), 12, r.center, B.GOLD2, max_b=r.w - S(10))
    else:
        B.text(s, "Lied-Kette aus · ZS3 halten + PLAY", 11, r.center, B.TX2, max_b=r.w - S(10))


def _was_kommt(app):
    """„→ Gipfel in 3 Takten“ – was die Lied-Kette als Nächstes spielt"""
    p, z = app.projekt, app.z
    kette = p.get("kette") or []
    if not kette:
        return ""
    kpos, krest = app.kette_anzeige()
    if not (z and z[0] > 0.5) or kpos < 0:
        return "Kette steht bereit: " + str(((p.get("titel") or []) + [""] * 16)[kette[0]] or M.MUSTER_NAMEN[kette[0]])
    m = kette[kpos % len(kette)]
    nxt = kette[(kpos + 1) % len(kette)]
    ln = max(16, int(p["muster"][m]["len"]))
    drin = int(z[1]) % ln if int(z[2]) == m else 0
    rest = (max(1, int(krest)) - 1) * ln + (ln - drin)
    takte = max(1, -(-rest // 16))
    titel = (p.get("titel") or []) + [""] * 16
    name = str(titel[nxt] or M.MUSTER_NAMEN[nxt])
    return f"→ {name} in {takte} Takt" + ("en" if takte != 1 else "")


def _buehne_a(app):
    """A · Bank-Regal: Kategorien als Reiter, darunter die Bänke der Kategorie als Punkte, dann die Pads."""
    _variationen(app, 4, 52, 196, 266)
    _kategorie_reiter(app, 204, 52, 484, 26)
    _bank_punkte(app, 204, 80, 484, 16)
    _pads(app, 204, 100, 484, 188)
    _pad_unterzeile(app, 204, 292, 484, 26)
    _halte_zeile(app, 4, 324, 684, 44)
    _wuerfel_zeile(app, 374, 44)
    _unten_kette(app)


def _pegel_saeulen(app, x, y, w, h):
    """vier schmale Pegel: Drums, Bass, Melodie, Pads"""
    s, z = app.s, app.z
    pads_an = any(app.pad_fortschritt(i, pd) is not None for i, pd in enumerate(app.pad_belegung()) if pd["kennung"])
    werte = [max(z[5:9]) if z else 0, z[9] if z else 0, max(z[10:13]) if z else 0, 0.55 if pads_an else 0.0]
    glut = app.__dict__.setdefault("_saeulen_glut", [0.0] * 4)
    farben = (B.ROT, B.GRUEN, B.VIOLETT, B.GOLD)
    sw = (w - 3 * 3) / 4.0
    for k in range(4):
        v = min(1.0, float(werte[k]) * 1.8)
        glut[k] = v if v > glut[k] else glut[k] * 0.85
        r = _r(app, x + k * (sw + 3), y, sw, h - 14)
        B.kasten(s, B.KARTE, r, 3)
        hh = int(r.h * glut[k])
        if hh > 0:
            pygame.draw.rect(s, farben[k], (r.x, r.bottom - hh, r.w, hh), border_radius=S(3))
        B.text(s, "DBMP"[k], 9, (r.centerx, app.y0 + S(y + h - 6)), B.TX2)


def _buehne_c(app):
    """C · Lied im Blick: oben die Lied-Kette über die ganze Breite und was als Nächstes kommt, rechts kleine Pegel."""
    s, p = app.s, app.projekt
    if app.e["lied"] and p.get("kette"):
        zeitleiste(app, _r(app, 4, 52, INHALT_B - 6, 26), beschriften=True)
    else:
        r = _r(app, 4, 52, INHALT_B - 6, 26)
        B.kasten(s, B.KARTE, r, 6)
        B.text(s, "Lied-Kette aus · ZS3 halten + PLAY schaltet sie an (Kette bauen: ZS3 zweimal → Lied)", 11, r.center, B.TX2, max_b=r.w - S(10))
    rk = _r(app, 4, 82, 300, 28)
    B.kasten(s, B.misch(B.KARTE2, B.ORANGE, 0.12), rk, 6)
    B.kasten(s, B.ORANGE, rk, 6, 1)
    B.text(s, _was_kommt(app) or "Variationen · ZS3 halten + Nummer", 12, rk.center, B.CHAMP, max_b=rk.w - S(10))
    _variationen(app, 4, 114, 300, 204)
    _pads(app, 308, 82, 332, 206)
    _pegel_saeulen(app, 644, 82, 44, 206)
    _pad_unterzeile(app, 308, 292, 380, 26)
    _halte_zeile(app, 4, 324, 684, 44)
    _wuerfel_zeile(app, 374, 44)

def _seiten_punkte(app, seite, text, von=3):
    """ganz unten: kleine Striche (welche Seite des Spielen-Fensters) und was ZS3 jetzt tut"""
    s = app.s
    for i in range(von):
        pygame.draw.rect(s, B.GOLD if i == seite else B.LINIE, (app.x0 + S(224 + i * 24), app.y0 + S(424), S(18), S(4)), border_radius=2)
    B.text(s, text, 9, (app.x0 + S(224 + von * 24 + 8), app.y0 + S(426)), B.TX2, "links")


def _pfeile(app, x, y, breite, hoehe, label, minus, plus, groesse=16):
    s = app.s
    r = _r(app, x, y, breite, hoehe)
    B.kasten(s, B.KARTE2, r, 7)
    B.symbol(s, "pfeil_l", (r.x + S(14), r.centery), S(8), B.GOLD)
    B.symbol(s, "pfeil_r", (r.right - S(14), r.centery), S(8), B.GOLD)
    B.text(s, label, groesse, r.center, B.GOLD2, fett=True, max_b=r.w - S(54))
    app.zonen.neu(r, tipp=lambda q: minus() if q[0] < r.centerx else plus())


def _wuerfel_zeile(app, y, h):
    """Würfeln · Stil · Würfel-Art · passt / nein – eine Zeile über die ganze Breite"""
    s, p = app.s, app.projekt
    r = _r(app, 4, y, 132, h)

    def wuerfel_los(q):
        if time.monotonic() - app.wuerfel_druck > 0.6:          # lang gedrückt: welcher Übergang?
            app.uebergang_liste()
        else:
            app.wuerfeln(app.stil())
    knopf(app, r, "", down=lambda q: setattr(app, "wuerfel_druck", time.monotonic()), tipp=wuerfel_los, farbe=B.GOLD, aktiv=True)
    fs = wechsel.fortschritt(app)
    if fs:                                                      # der Übergang läuft noch: der Knopf füllt sich von links und der Würfel blinkt
        B.kasten(s, B.misch(B.GOLD, B.GLUT, 0.6), pygame.Rect(r.x, r.y, max(S(6), int(r.w * fs[0])), r.h), 7)
        an_ = int(time.monotonic() * 3) % 2
        B.symbol(s, "wuerfel", (r.x + S(24), r.centery), S(11), (255, 250, 240) if an_ else (90, 60, 20))
        B.text(s, f"{int(fs[0] * 100)} %", 15, (r.x + S(82), r.centery - S(6)), (255, 250, 240), fett=True)
        B.text(s, "Übergang", 9, (r.x + S(82), r.centery + S(9)), (255, 250, 240))
    else:
        B.symbol(s, "wuerfel", (r.x + S(24), r.centery), S(11), (255, 250, 240))
        B.text(s, "Würfeln", 15, (r.x + S(82), r.centery), (255, 250, 240), fett=True)
    rs = _r(app, 140, y, 226, h)
    B.kasten(s, B.KARTE2, rs, 7)
    B.kasten(s, B.GOLD, rs, 7, 1)
    B.symbol(s, "pfeil_l", (rs.x + S(14), rs.centery), S(8), B.GOLD)
    B.symbol(s, "pfeil_r", (rs.right - S(14), rs.centery), S(8), B.GOLD)
    B.text(s, app.stil(), 15, rs.center, B.GOLD2, fett=True, max_b=rs.w - S(60))

    def stil_tipp(q):
        if q[0] < rs.x + S(40):
            app.stil_weiter(-1)
        elif q[0] > rs.right - S(40):
            app.stil_weiter(1)
        else:
            app.stil_liste()
    app.zonen.neu(rs, tipp=stil_tipp)
    ra = _r(app, 370, y, 130, h)
    art_farbe = {"Gemischt": B.GOLD, "Klassisch": B.ORANGE, "Instrumente": B.GRUEN, "Orchester": B.GELB, "Verträumt": B.ROSA, "Dunkel": B.VIOLETT, "Minimal": B.TX2, "Wild": B.ROT}[app.art()]
    B.kasten(s, B.misch(B.KARTE2, art_farbe, 0.22), ra, 7)
    B.kasten(s, art_farbe, ra, 7, 1)
    pygame.draw.circle(s, art_farbe, (ra.x + S(13), ra.centery), S(4))
    B.text(s, app.art(), 13, (ra.centerx + S(6), ra.centery), B.CHAMP, fett=True, max_b=ra.w - S(32))
    app.zonen.neu(ra, tipp=lambda q: app.art_weiter(1))
    urteil = getattr(app, "wurf_bewertet", (None, None))
    hier = urteil[0] == (p.get("name"), p.get("saat"))
    for j, (zeichen, wort, farbe, gut_) in enumerate((("+", "passt", B.GRUEN, True), ("–", "nein", B.ROT, False))):
        rb = _r(app, 504 + j * 92, y, 88, h)
        an = hier and urteil[1] == gut_
        B.kasten(s, B.misch(B.KARTE2, farbe, 0.6 if an else 0.14), rb, 7)
        B.kasten(s, farbe, rb, 7, 2 if an else 1)
        B.text(s, zeichen, 17, (rb.x + S(15), rb.centery - S(1)), (255, 250, 240) if an else farbe, fett=True)
        B.text(s, wort, 13, (rb.centerx + S(9), rb.centery), B.CHAMP, max_b=rb.w - S(30))
        app.zonen.neu(rb, tipp=lambda q, gut_=gut_: app.wurf_bewerten(gut_))


def spielen(app):
    """Seite 1: links die 16 Variationen, rechts das Filter-Feld zum Anfassen, darunter klein, was auf F1–F4 und ALT+F1–F4 liegt, unten das Würfeln."""
    s, p, z = app.s, app.projekt, app.z
    spielt = int(z[2]) if (z and z[0] > 0.5) else -1
    vor = int(z[3]) if z else -1
    blink = int(time.monotonic() * 4) % 2
    start_ = start_fuer_raster(app)
    wucht = intensitaet(p)
    titel = p.get("titel") or []
    for i in range(M.NPAT):
        r = _r(app, 4 + (i % 4) * 107, 44 + (i // 4) * 70, 103, 66)
        leer = M.muster_leer(p["muster"][i])
        akt = i == p["akt"]
        farbe = B.GRUEN if i == spielt else (B.GOLD if akt else B.LINIE)
        if i == vor and blink and i != spielt and not leer:   # vorgemerkt: das ganze Feld blinkt, bis der Takt wechselt
            B.kasten(s, B.misch(B.KARTE2, B.GOLD2, 0.5), r, 8)
        else:
            B.kasten(s, B.misch(B.KARTE2, farbe, 0.45 if (akt or i == spielt) else 0.0) if not leer else (18, 15, 12), r, 8)
        B.kasten(s, B.GOLD2 if (i == vor and blink) else farbe, r, 8, 3 if (akt or i == spielt or i == vor) else 1)
        B.text(s, M.MUSTER_NAMEN[i], 20, (r.x + S(26), r.y + S(20)), B.CHAMP if not leer else B.LINIE, fett=True)
        if not leer:
            if i < len(titel):
                B.text(s, str(titel[i]), 11, (r.right - S(12), r.y + S(18)), B.TX2, "rechts", max_b=r.w - S(60))
            for t in range(M.NT):                              # kleine Vorschau: welche Spuren spielen
                if any(p["muster"][i]["spuren"][t]):
                    pygame.draw.rect(s, B.SPUR_FARBEN[t], (r.x + S(8 + t * 10), r.bottom - S(16), S(8), S(8)), border_radius=2)
            w = wucht[i]                                       # Streifen rechts: wie viel in dieser Variation los ist
            fb = B.misch(B.GRUEN, B.GELB, min(1.0, w * 2.5)) if w < 0.4 else (B.misch(B.GELB, B.ORANGE, (w - 0.4) / 0.3) if w < 0.7 else B.misch(B.ORANGE, B.ROT, min(1.0, (w - 0.7) / 0.3)))
            pygame.draw.rect(s, fb, (r.right - S(7), r.bottom - S(8) - int((r.h - S(34)) * w), S(4), S(4) + int((r.h - S(34)) * w)), border_radius=2)
            start_marke(app, r, i, start_)
        app.zonen.neu(r, tipp=lambda q, i=i: app.variation_waehlen(i))
    # ---- Filter-Feld: quer = Filter (Mitte = offen), hoch = Resonanz · zweimal antippen = zurück ----
    g = p["g"]
    f = _r(app, 436, 44, 250, 172)
    fx, fy = max(0.0, min(1.0, g["filter"])), max(0.0, min(1.0, g.get("fres", 0.25) / 0.9))
    offen = abs(fx - 0.5) < 0.025
    B.kasten(s, (28, 21, 14), f, 10)
    seite = pygame.Rect(min(f.centerx, f.x + int(f.w * fx)), f.y, abs(f.x + int(f.w * fx) - f.centerx), f.h)
    if seite.w > 0:
        B.kasten(s, B.misch((28, 21, 14), B.ORANGE, 0.28), seite, 4)
    pygame.draw.line(s, B.misch(B.LINIE, B.GOLD, 0.5), (f.centerx, f.y + S(22)), (f.centerx, f.bottom - S(18)), 1)
    B.kasten(s, B.GOLD if offen else B.ORANGE, f, 10, 1 if offen else 2)
    px, py = f.x + int(f.w * fx), f.bottom - S(20) - int((f.h - S(46)) * fy)
    pygame.draw.line(s, B.misch(B.LINIE, B.GOLD, 0.3), (f.x + S(4), py), (f.right - S(4), py), 1)
    pygame.draw.circle(s, B.GOLD2, (max(f.x + S(14), min(f.right - S(14), px)), py), S(14))
    pygame.draw.circle(s, B.GOLD if offen else B.ORANGE, (max(f.x + S(14), min(f.right - S(14), px)), py), S(10))
    B.text(s, "Filter · " + app.glob_text("filter"), 14, (f.right - S(10), f.y + S(13)), B.GOLD2, "rechts", fett=True)
    B.text(s, "Resonanz " + app.glob_text("fres"), 10, (f.x + S(8), f.y + S(13)), B.TX2, "links")
    B.text(s, "dumpf", 10, (f.x + S(8), f.bottom - S(9)), B.TX2, "links")
    feder = app.e.get("filter_feder", True)
    B.text(s, "dünn", 10, (f.right - S(8), f.bottom - S(9)), B.TX2, "rechts")

    def ort(q):
        return (q[0] - f.x) / f.w, (f.bottom - S(20) - q[1]) / max(1, f.h - S(46))
    app.zonen.neu(f, down=lambda q: app.filter_feld(*ort(q), druck=True), drag=lambda q: app.filter_feld(*ort(q)), up=lambda q: app.filter_los())
    # klein im Feld: federt der Filter beim Loslassen zurück, oder bleibt er stehen (dann: zweimal tippen = offen)?
    fa = _r(app, 436 + 62, 44 + 172 - 22, 126, 20)
    B.kasten(s, B.misch((28, 21, 14), B.GOLD, 0.3 if feder else 0.1), fa, 6)
    B.kasten(s, B.GOLD if feder else B.LINIE, fa, 6, 1)
    B.text(s, "federt zurück" if feder else "bleibt · 2× tippen", 10, fa.center, B.GOLD2 if feder else B.TX2, max_b=fa.w - S(6))
    app.zonen.neu(fa, tipp=lambda q: app.filter_art())
    # ---- klein: was liegt gerade auf den Halte-Tasten? (leuchtet, solange gehalten · geht auch mit dem Finger) ----
    for j, vor_ in enumerate(("Muster:", "ALT+")):
        for i in range(4):
            key = app.f_belegung(f"{vor_}F{i + 1}")
            r = _r(app, 436 + j * 126, 222 + i * 26, 124, 24)
            farbe = BILD_FARBE.get(key, B.LINIE)
            an = bool(key) and app.f_aktiv(key)
            B.kasten(s, B.misch(B.KARTE, farbe, 0.6 if an else 0.08), r, 5)
            B.kasten(s, farbe if an else B.LINIE, r, 5, 1)
            pygame.draw.circle(s, farbe, (r.x + S(9), r.centery), S(3))
            B.text(s, ("ALT " if j else "") + f"F{i + 1}", 9, (r.x + S(17), r.centery), B.TX2, "links")
            name = app.F_EFFEKTE.get(key, "").split(" (")[0] if key else "–"
            if key == "stutter":
                name += " " + M.STOTTER[app.e["stotter"] % len(M.STOTTER)][1]
            B.text(s, name, 11, (r.x + S(58 if j else 34), r.centery), (255, 250, 240) if an else B.CHAMP, "links", max_b=r.w - S(61 if j else 38))
            if key:
                app.zonen.neu(r, down=lambda q, key=key: app.effekt_halten(key, True), up=lambda q, key=key: app.effekt_halten(key, False))
    # ---- unten: Würfeln und das Nötigste drumherum ----
    _wuerfel_zeile(app, 330, 44)
    vb = (INHALT_B - 4) / 6
    knopf(app, _r(app, 4 + 5 * vb, 378, vb - 4, 40), "Bühne ▸", tipp=lambda q: app.buehne_zeigen(), groesse=13, text_farbe=B.GOLD2)
    knopf(app, _r(app, 4, 378, vb - 4, 40), "◂ letzter Wurf", tipp=lambda q: app.wurf_zurueck(), groesse=12, text_farbe=B.CHAMP if app.wurf_davor else B.LINIE)
    knopf(app, _r(app, 4 + vb, 378, vb - 4, 40), "Übergang läuft …" if app.ueb else "Übergang ▸", tipp=lambda q: app.uebergang(), aktiv=bool(app.ueb), farbe=B.ORANGE, groesse=12)
    knopf(app, _r(app, 4 + 2 * vb, 378, vb - 4, 40), "Variation davon", tipp=lambda q: app.variation(), groesse=12, text_farbe=B.GOLD2)
    haelt_ = bool(app.e["lied"] and app.kette_haelt)             # ab 1.37: der Knopf hält die Kette an (ganz aus: Lied-Seite)
    knopf(app, _r(app, 4 + 3 * vb, 378, vb - 4, 40), "Kette: aus" if not app.e["lied"] else ("Kette hält" if haelt_ else "Kette läuft"),
          tipp=lambda q: app.kette_halten(), aktiv=bool(app.e["lied"]), farbe=B.GELB if haelt_ else B.GRUEN, groesse=12)
    knopf(app, _r(app, 4 + 4 * vb, 378, vb - 4, 40), "Lied ▸", tipp=lambda q: setattr(app, "mseite", 1), groesse=13, text_farbe=B.GOLD2)
    _seiten_punkte(app, 0, "Spielen · ZS3 nochmal = Lied")


STUFEN_FARBE = {1: (70, 56, 40), 2: (120, 90, 40), 3: (176, 125, 38), 4: (232, 176, 74)}


def zeitleiste(app, rect, beschriften=True):
    """Das Lied als Zeitleiste: jeder Abschnitt der Kette als Block, so breit, wie er dauert (Durchläufe × Länge), in der Farbe,
    wie voll er ist; ein heller Strich zeigt, wo das Lied gerade steht. Antippen = zu diesem Eintrag (wie auf der Lied-Seite)."""
    s, p, z = app.s, app.projekt, app.z
    kette, kn = p.get("kette") or [], (p.get("kette_n") or []) + [1] * 32
    if not kette:
        return
    dauer = [max(1, int(kn[i])) * max(16, int(p["muster"][m]["len"])) for i, m in enumerate(kette)]
    ganz = float(sum(dauer))
    x = rect.x
    kpos, krest = app.kette_anzeige()
    spielt = bool(z and z[0] > 0.5) and app.e["lied"] and kpos >= 0
    titel = (p.get("titel") or []) + [""] * 16
    strich = None
    for i, m in enumerate(kette):
        w = max(2, int(rect.w * dauer[i] / ganz))
        r = pygame.Rect(x, rect.y, w - 1, rect.h)
        farbe = STUFEN_FARBE.get(M.AKZENT_STUFE.get(m, 2), B.LINIE)
        jetzt = spielt and i == kpos
        pygame.draw.rect(s, B.misch(farbe, B.GRUEN, 0.5) if jetzt else farbe, r, border_radius=S(3))
        if beschriften and w > S(26):
            B.text(s, str(titel[m] or M.MUSTER_NAMEN[m])[:10], 9, (r.x + S(3), r.centery), B.BG if M.AKZENT_STUFE.get(m, 2) >= 3 else B.CHAMP, "links", max_b=w - S(5))
        if jetzt:
            ln = max(16, int(p["muster"][m]["len"]))
            # der Schritt im Muster zählt nur mit, solange wirklich das Muster dieses Eintrags klingt
            drin = min(ln - 1, int(z[1]) % ln) if int(z[2]) == m else 0
            fertig = (kn[i] - min(kn[i], max(1, krest))) * ln + drin
            strich = x + int(w * min(1.0, fertig / float(dauer[i])))
        if beschriften:
            app.zonen.neu(r, tipp=lambda q, i=i: app.kette_tipp(i))
        x += w
    if strich is not None:
        pygame.draw.rect(s, B.GOLD2, (strich - S(1), rect.y - S(2), S(3), rect.h + S(4)), border_radius=S(1))


def lied(app):
    """Seite 2: oben die Kette (das Lied) als Zeitleiste, darunter eng beieinander Grundton · Leiter · Akkorde, unten die Muster-Werkzeuge und „Mehr“."""
    s, p, z = app.s, app.projekt, app.z
    ak = p["akkorde"]
    zb = INHALT_B / 8
    spielt = bool(z and z[0] > 0.5)
    seg = int(z[36]) if spielt else -1
    kette, kn = p["kette"], (p.get("kette_n") or []) + [1] * 32
    lied_an = app.e["lied"]
    titel = (p.get("titel") or []) + [""] * 16
    if kette and not app.mitschreiben:                          # oben: das Lied als Zeitleiste
        zeitleiste(app, _r(app, 4, 43, INHALT_B - 8, 16))
    else:
        B.text(s, "Lied bauen: Muster antippen = anhängen (nochmal = einmal öfter)" if not app.mitschreiben else "Mitschreiben läuft: einfach spielen und Muster wechseln",
               12, (app.x0 + S(6), app.y0 + S(51)), B.ROT if app.mitschreiben else B.TX2, "links")
    pb = INHALT_B / 16
    for i in range(M.NPAT):
        r = _r(app, i * pb + 1, 62, pb - 2, 38)
        leer = M.muster_leer(p["muster"][i])
        laeuft_m = spielt and int(z[2]) == i
        B.kasten(s, (16, 13, 11) if leer else B.misch(B.KARTE2, B.GRUEN if laeuft_m else B.GOLD, 0.5 if laeuft_m else 0.18), r, 5)
        B.text(s, M.MUSTER_NAMEN[i], 12, (r.centerx, r.y + S(12)), B.LINIE if leer else B.CHAMP, fett=not leer)
        B.text(s, titel[i][:6] if not leer else "", 8, (r.centerx, r.bottom - S(9)), B.TX2, max_b=r.w - S(2))
        if not leer:
            app.zonen.neu(r, tipp=lambda q, i=i: app.kette_dazu(i))
    app.ket_wahl = max(0, min(max(0, len(kette) - 1), app.ket_wahl))
    spalten = 8 if len(kette) < 16 else (12 if len(kette) < 24 else 16)      # (ab 1.105 sind Lieder bis 32 Abschnitte lang: zwei Reihen, schmaler)
    zb = INHALT_B / spalten
    eng = spalten > 8
    for i in range(2 * spalten):
        r = _r(app, (i % spalten) * zb + 2, 104 + (i // spalten) * 42, zb - 4, 38)
        if i >= len(kette):
            pygame.draw.rect(s, (16, 13, 11), r, border_radius=S(6))
            if i == len(kette):
                B.text(s, "leer – oben antippen" if not kette else "+", 10 if not kette else 16, r.center, B.LINIE)
            continue
        laeuft = spielt and lied_an and i == app.kette_anzeige()[0]
        B.kasten(s, B.misch(B.KARTE2, B.GRUEN if laeuft else B.GOLD, 0.45 if laeuft else 0.22), r, 6)
        if i == app.ket_wahl:
            B.kasten(s, B.GOLD2, r, 6, 2)
        if eng:
            B.text(s, M.MUSTER_NAMEN[kette[i]], 13, (r.centerx, r.y + S(12)), B.CHAMP, fett=True)
            B.text(s, f"×{kn[i]}", 12, (r.centerx, r.bottom - S(10)), B.GRUEN if laeuft else B.GOLD2, fett=True)
            app.zonen.neu(r, tipp=lambda q, i=i: app.kette_tipp(i))
            continue
        B.text(s, M.MUSTER_NAMEN[kette[i]], 16, (r.x + S(24), r.centery - S(4)), B.CHAMP, fett=True)
        B.text(s, titel[kette[i]][:9], 8, (r.x + S(24), r.bottom - S(8)), B.TX2, max_b=S(44))
        B.text(s, f"×{kn[i]}", 15, (r.right - S(20), r.centery), B.GOLD2, fett=True)
        if laeuft and kn[i] > 1:
            B.text(s, f"noch {max(1, app.kette_anzeige()[1])}", 8, (r.right - S(20), r.bottom - S(7)), B.GRUEN)
        app.zonen.neu(r, tipp=lambda q, i=i: app.kette_tipp(i))
    kb = INHALT_B / 8
    for i, (name, tun, aktiv, farbe) in enumerate([
            ("seltener", lambda q: app.kette_wdh(-1), False, B.GOLD), ("öfter", lambda q: app.kette_wdh(1), False, B.GOLD),
            ("◂ schieben", lambda q: app.kette_schieben(-1), False, B.GOLD), ("schieben ▸", lambda q: app.kette_schieben(1), False, B.GOLD),
            ("löschen", lambda q: app.kette_entfernen(), False, B.GOLD), ("alles leeren", lambda q: app.kette_leeren(), False, B.GOLD),
            ("mitschreiben", "mitschreiben", app.mitschreiben, B.ROT),         # Aufnahme der Kette: 5 s halten
            ("Kette: " + ("an" if lied_an else "aus"), lambda q: app.kette_schalten(), lied_an, B.GRUEN)]):
        if isinstance(tun, str):
            halte_knopf(app, _r(app, i * kb + 2, 190, kb - 4, 32), name, tun, aktiv=aktiv, farbe=farbe, groesse=11)
            continue
        knopf(app, _r(app, i * kb + 2, 190, kb - 4, 32), name, tipp=tun, aktiv=aktiv, farbe=farbe, groesse=11)
    # ---- Tonart: Grundton · Leiter · Akkorde in einer Zeile, die Akkord-Knöpfe direkt darunter ----
    B.text(s, "Tonart und Akkorde – Bass, Acid und Stabs wandern mit", 11, (app.x0 + S(6), app.y0 + S(234)), B.TX2, "links")
    skalen = list(M.SKALEN)
    si = skalen.index(p["skala"]) if p["skala"] in skalen else 0
    _pfeile(app, 2, 244, 96, 46, M.NOTEN[p["grundton"] % 12], lambda: app.tonart(grundton=p["grundton"] - 1), lambda: app.tonart(grundton=p["grundton"] + 1), 18)
    _pfeile(app, 102, 244, 184, 46, p["skala"], lambda: app.tonart(skala=skalen[(si - 1) % len(skalen)]), lambda: app.tonart(skala=skalen[(si + 1) % len(skalen)]), 14)
    ab = (INHALT_B - 292) / 8
    for i in range(8):
        r = _r(app, 290 + i * ab, 244, ab - 3, 46)
        an = i < ak["n"] and ak["n"] > 1
        B.kasten(s, B.misch(B.KARTE2, B.GOLD, 0.4) if an else (18, 15, 12), r, 7)
        if i == seg and an:
            B.kasten(s, B.GRUEN, r, 7, 3)
        elif i == app.akk_wahl:
            B.kasten(s, B.GOLD2, r, 7, 2)
        B.text(s, M.akkord_name(p, i) if an or i == 0 else "–", 15, (r.centerx, r.centery - S(5)), B.CHAMP if an else B.LINIE, fett=True, max_b=r.w - S(4))
        B.text(s, f"{ak['stufen'][i]:+d}" if (an and ak["stufen"][i]) else str(i + 1), 9, (r.centerx, r.bottom - S(9)), B.TX2 if an else B.LINIE)

        def tipp(q, i=i):
            if app.akk_wahl == i and i < ak["n"]:
                app.akkord_dreh(1)                     # gewählten Akkord nochmal antippen = eine Stufe höher
            app.akk_wahl = i
            if i >= ak["n"]:
                app.akkord_anzahl(wert=i + 1)
        app.zonen.neu(r, tipp=tipp)
    vb = INHALT_B / 5
    knopf(app, _r(app, 2, 294, vb - 4, 32), "Akkord tiefer", tipp=lambda q: app.akkord_dreh(-1), groesse=12)
    knopf(app, _r(app, 2 + vb, 294, vb - 4, 32), "Akkord höher", tipp=lambda q: app.akkord_dreh(1), groesse=12)
    knopf(app, _r(app, 2 + 2 * vb, 294, vb - 4, 32), "je Akkord: " + dict(M.FOLGE_SCHRITTE)[ak["schritte"]],
          tipp=lambda q: (ak.__setitem__("schritte", {8: 16, 16: 32, 32: 64, 64: 8}[ak["schritte"]]), app.akkorde_senden()), groesse=12)
    knopf(app, _r(app, 2 + 3 * vb, 294, vb - 4, 32), "bis hier", tipp=lambda q: app.akkord_anzahl(wert=app.akk_wahl + 1), groesse=12)
    knopf(app, _r(app, 2 + 4 * vb, 294, vb - 4, 32), "Folge aus" if ak["n"] > 1 else "Folge ist aus", tipp=lambda q: app.akkord_anzahl(wert=1), aktiv=ak["n"] == 1, farbe=B.ROT, groesse=12)
    # ---- Muster-Werkzeuge und der Weg zu allem Übrigen ----
    B.text(s, f"Muster {M.MUSTER_NAMEN[p['akt']]}", 11, (app.x0 + S(6), app.y0 + S(340)), B.TX2, "links")
    knopf(app, _r(app, 2, 350, vb - 4, 68), "kopieren", tipp=lambda q: app.muster_kopieren(), groesse=14)
    knopf(app, _r(app, 2 + vb, 350, vb - 4, 68), "Variation davon", tipp=lambda q: app.variation(), groesse=14, text_farbe=B.GOLD2)
    knopf(app, _r(app, 2 + 2 * vb, 350, vb - 4, 68), "leeren", tipp=lambda q: app.muster_leeren(), groesse=14)
    knopf(app, _r(app, 2 + 3 * vb, 350, vb - 4, 68), "Rückgängig", tipp=lambda q: app.zurueck(), groesse=14)
    r = _r(app, 2 + 4 * vb, 350, vb - 4, 68)
    knopf(app, r, "", tipp=lambda q: setattr(app, "mseite", 2), farbe=B.GOLD, aktiv=True)
    B.text(s, "Mehr ▸", 17, (r.centerx, r.centery - S(8)), (255, 250, 240), fett=True)
    B.text(s, "Szenen · Schalter · Effekte", 9, (r.centerx, r.centery + S(14)), B.CHAMP, max_b=r.w - S(8))
    import radio as RA
    knopf(app, _r(app, 596, 328, 92, 20), "Radio ▸" + (" ●" if RA.an(app) else ""),
          tipp=lambda q: app.radio_zeigen(), groesse=11, text_farbe=B.GRUEN if RA.an(app) else B.GOLD2)
    _seiten_punkte(app, 1, "Lied · ZS3 nochmal = Radio")


def mehr(app):
    """Alles Übrige auf einem Blatt: Stumm-Szenen · Würfeln und Lied · Effekte (dort geht es weiter zum Effekt-Pult)."""
    s, p = app.s, app.projekt
    g = p["g"]
    knopf(app, _r(app, 596, 42, 92, 22), "◂ Lied", tipp=lambda q: setattr(app, "mseite", 1), groesse=11)
    B.text(s, "Stumm-Szenen – wechseln auf dem Takt (TEMPO halten + Nummern-Taste)", 11, (app.x0 + S(6), app.y0 + S(53)), B.TX2, "links")
    sb = (INHALT_B - 96) / 8
    jetzt_maske = app.stumm_maske()
    for i in range(8):
        r = _r(app, i * sb + 2, 66, sb - 4, 56)
        sz = p["szenen"][i]
        farbe = B.ROT if app.sz_speichern else (B.GRUEN if (sz is not None and sz == jetzt_maske) else B.GOLD)
        B.kasten(s, B.misch(B.KARTE2, farbe, 0.3) if sz is not None or app.sz_speichern else (18, 15, 12), r, 8)
        B.kasten(s, farbe if (sz is not None or app.sz_speichern) else B.LINIE, r, 8, 2 if sz == jetzt_maske and sz is not None else 1)
        B.text(s, str(i + 1), 17, (r.centerx, r.y + S(15)), B.CHAMP if sz is not None else B.LINIE, fett=True)
        if sz is not None:
            for t in range(M.NT):                      # acht Punkte: welche Spuren in dieser Szene klingen
                laut = not (sz >> t & 1)
                pygame.draw.rect(s, B.SPUR_FARBEN[t] if laut else (40, 32, 26), (r.x + S(7 + t * 8), r.y + S(34), S(6), S(12)), border_radius=2)
        else:
            B.text(s, "leer", 10, (r.centerx, r.y + S(40)), B.LINIE)
        app.zonen.neu(r, tipp=lambda q, i=i: app.szene(i))
    knopf(app, _r(app, INHALT_B - 92, 66, 90, 56), "Speichern" if not app.sz_speichern else "Szene wählen", tipp=lambda q: setattr(app, "sz_speichern", not app.sz_speichern),
          aktiv=app.sz_speichern, farbe=B.ROT, groesse=12)
    # ---- Würfeln und Lied ----
    B.text(s, "Würfeln und Lied", 11, (app.x0 + S(6), app.y0 + S(136)), B.TX2, "links")
    vb = (INHALT_B - 4) / 4

    def wert_knopf(i, y, oben, unten, tun, aktiv=False, farbe=B.GOLD):
        r = _r(app, 4 + i * vb, y, vb - 4, 46)
        if isinstance(tun, str):                               # Aufnahme (Mitschnitt): 5 s halten
            halte_knopf(app, r, "", tun, aktiv=aktiv, farbe=farbe)
        else:
            knopf(app, r, "", tipp=lambda q: tun(), aktiv=aktiv, farbe=farbe)
        B.text(s, oben, 10, (r.centerx, r.y + S(12)), B.CHAMP if aktiv else B.TX2, max_b=r.w - S(8))
        B.text(s, unten, 14, (r.centerx, r.y + S(30)), (255, 250, 240) if aktiv else B.GOLD2, fett=True, max_b=r.w - S(8))
    ueb = "sofort" if not app.e.get("wuerfel_ueb", True) else (wechsel.NAMEN.get(app.e.get("ueb_art", "")) or "von selbst")
    af = app.e.get("autofill", 0)

    def autofill():
        app.e["autofill"] = {0: 4, 4: 8, 8: 0}.get(af, 0)
        app.melde("Auto-Fill aus" if not app.e["autofill"] else f"Auto-Fill: am Ende jedes {app.e['autofill']}. Takts ein kurzer Wirbel")
    na = app.auto_anzahl()
    ext = app.e["clock"] == "extern"

    def takt():
        import zg
        if zg.da:                                              # die Takt-Quelle gilt für alle Programme: umgestellt wird im MIDI-Weg
            return app.mixseite_zeigen(2)
        app.e["clock"] = "intern" if ext else "extern"
        app.einst_senden()
        app.melde("Takt kommt jetzt von außen (MIDI-Clock)" if not ext else "Takt kommt jetzt von dieser Maschine")
    wert_knopf(0, 146, "Übergang beim Würfeln", ueb, app.uebergang_liste)
    wert_knopf(1, 146, "Auto-Fill", f"alle {af} Takte" if af else "aus", autofill, bool(af), B.ORANGE)
    wert_knopf(2, 146, "Bewegungen · tippen löscht", f"{na} ×" if na else "keine", app.auto_loeschen, bool(na), B.VIOLETT)
    wert_knopf(3, 146, "Takt", "von außen (Slave)" if ext else "von hier (Master)", takt, ext, B.VIOLETT)
    wert_knopf(0, 196, "Set-Liste", "öffnen", app.set_liste)
    wert_knopf(1, 196, "diesen Track", "in die Set-Liste", app.set_merken)
    wert_knopf(2, 196, "Halte-Tasten F1–F4", "belegen", app.f_liste)
    wert_knopf(3, 196, "Mitschnitt · 5 s halten", "läuft" if app.mitschnitt else "aus", "mitschnitt", app.mitschnitt, B.ROT)
    # ---- Effekte ----
    B.text(s, "Effekte", 11, (app.x0 + S(6), app.y0 + S(254)), B.TX2, "links")
    hb = (INHALT_B - 8) / 2
    schieber(app, _r(app, 4, 264, hb - 3, 44), "Delay-Echos", app.glob_text("dly_fb"), g["dly_fb"] / 0.92, lambda a: app.glob_aendern("dly_fb", wert=a * 0.92))
    schieber(app, _r(app, 4 + hb + 3, 264, hb - 3, 44), "Master-Zerre", app.glob_text("drive"), g["drive"], lambda a: app.glob_aendern("drive", wert=a), B.ROT)
    schieber(app, _r(app, 4, 312, hb - 3, 44), "Delay-Pegel", app.glob_text("dly_mix"), g["dly_mix"] / 1.5, lambda a: app.glob_aendern("dly_mix", wert=a * 1.5))
    schieber(app, _r(app, 4 + hb + 3, 312, hb - 3, 44), "Hall-Pegel", app.glob_text("rev_mix"), g["rev_mix"] / 1.5, lambda a: app.glob_aendern("rev_mix", wert=a * 1.5))

    def stotter():
        app.e["stotter"] = (app.e["stotter"] + 1) % len(M.STOTTER)
    wert_knopf(0, 362, "Stotter", M.STOTTER[app.e["stotter"] % len(M.STOTTER)][1], stotter)
    wert_knopf(1, 362, "Delay-Zeit", app.glob_text("dly_time"), lambda: app.glob_aendern("dly_time", wert=(g["dly_time"] + 1) % len(M.DLY_ZEITEN)))
    wert_knopf(2, 362, "Filter", "zurück auf offen", app.filter_mitte)
    wert_knopf(3, 362, "Psy-Effekt · Delay · Hall", "Effekt-Pult ▸", lambda: setattr(app, "mseite", 3), True, B.GOLD)


def effekt_pult(app):
    """Effekt-Pult (Spielen → Lied → Mehr, oder ALT zweimal antippen): alle Effekte der Summe auf einen Blick."""
    s, p = app.s, app.projekt
    g = p["g"]
    knopf(app, _r(app, 596, 42, 92, 22), "◂ Mehr", tipp=lambda q: setattr(app, "mseite", 2), groesse=11)
    B.text(s, "Psy-Effekt – was die Spuren hineinschicken (Klang → Effekte → Psy-Effekt)", 12, (app.x0 + S(6), app.y0 + S(53)), B.TX2, "links")
    drittel = INHALT_B / 3
    for i, name in enumerate(M.FX2_ARTEN):
        knopf(app, _r(app, i * drittel + 2, 66, drittel - 4, 44), name, tipp=lambda q, i=i: app.glob_aendern("fx2_art", wert=i), aktiv=int(g["fx2_art"]) == i, farbe=B.VIOLETT, groesse=15)
    hb = (INHALT_B - 8) / 2

    def sch(x, y, key, farbe=B.GOLD):
        name, mn, mx, st, fmt = M.GLOBAL_REGLER[key]
        schieber(app, _r(app, x, y, hb - 3, 46), name + (" ~" if app.hat_auto(f"g:{key}") else ""), app.glob_text(key), (g[key] - mn) / (mx - mn),
                 lambda a_, key=key, mn=mn, mx=mx: app.glob_aendern(key, wert=mn + a_ * (mx - mn)), farbe)
    sch(4, 116, "fx2_rate", B.VIOLETT)
    sch(4 + hb + 3, 116, "fx2_tiefe", B.VIOLETT)
    sch(4, 168, "fx2_mix", B.VIOLETT)
    spuren = [sp["name"] for sp in p["spuren"] if sp["p"].get("fx2", 0) > 0.02]
    r = _r(app, 4 + hb + 3, 168, hb - 3, 46)
    knopf(app, r, "", tipp=lambda q: (app.spur_aendern(app.spur, "fx2", wert=0.0 if p["spuren"][app.spur]["p"].get("fx2", 0) > 0.02 else 0.6)))
    B.text(s, ("drin: " + ", ".join(spuren)) if spuren else "noch keine Spur schickt etwas hinein", 12, (r.centerx, r.centery - S(7)), B.CHAMP if spuren else B.TX2, max_b=r.w - S(10))
    B.text(s, f"antippen: {p['spuren'][app.spur]['name']} hinein / heraus", 10, (r.centerx, r.centery + S(12)), B.TX2)
    B.text(s, "Delay und Hall", 12, (app.x0 + S(6), app.y0 + S(230)), B.TX2, "links")
    sch(4, 242, "dly_fb")
    sch(4 + hb + 3, 242, "dly_mix")
    sch(4, 294, "rev_size")
    sch(4 + hb + 3, 294, "rev_mix")
    sch(4, 346, "rev_damp")
    sch(4 + hb + 3, 346, "sc_time", B.ORANGE)
    vb = (INHALT_B - 8) / 4
    knopf(app, _r(app, 4, 398, vb - 4, 28), "Delay " + app.glob_text("dly_time"), tipp=lambda q: app.glob_aendern("dly_time", wert=(g["dly_time"] + 1) % len(M.DLY_ZEITEN)), groesse=12)
    # Stärke der gehaltenen Würfe (ALT + F1 / F2): antippen = nächste Stufe (25 … 100 %, dann wieder von vorn)
    knopf(app, _r(app, 4 + vb, 398, vb - 4, 28), f"Echo-Wurf {app.wurf_staerke('wurf_echo') * 100:.0f} %",
          tipp=lambda q: app.wurf_staerke_dreh("wurf_echo", 1, rund=True), groesse=12, text_farbe=B.GOLD2)
    knopf(app, _r(app, 4 + 2 * vb, 398, vb - 4, 28), f"Hall-Wurf {app.wurf_staerke('wurf_hall') * 100:.0f} %",
          tipp=lambda q: app.wurf_staerke_dreh("wurf_hall", 1, rund=True), groesse=12, text_farbe=B.GOLD2)
    halte_knopf(app, _r(app, 4 + 3 * vb, 398, vb - 4, 28), "Mitschnitt", "mitschnitt", aktiv=app.mitschnitt, groesse=12)   # 5 s halten


GEWICHT = [2.2, 1.4, 0.7, 0.7, 1.6, 1.0, 1.2, 0.6]     # wie sehr eine Spur zur Wucht beiträgt: Kick und Bass am meisten


def intensitaet(p):
    """Je Muster 0…1: wie viel los ist (Schritte × Gewicht der Spur × Anschlag), bezogen auf das vollste Muster."""
    roh = []
    for mu in p["muster"]:
        n = max(1, int(mu.get("len", 16)))
        roh.append(sum(GEWICHT[t] * sum(s[0] / 100.0 for s in sp[:n] if s) for t, sp in enumerate(mu["spuren"])) / n)
    oben = max(roh) or 1.0
    unten = min((x for x in roh if x > 0), default=0.0) * 0.85
    return [max(0.0, min(1.0, (x - unten) / max(1e-6, oben - unten))) if x > 0 else 0.0 for x in roh]


def hilfe(app):
    s = app.s
    r = _r(app, 20, 12, 760, 456)
    B.kasten(s, B.KARTE, r, 10)
    B.kasten(s, B.GOLD, r, 10, 2)
    B.text(s, "Kurzanleitung – antippen zum Schließen", 17, (r.centerx, r.y + S(22)), B.GOLD, fett=True)
    y = r.y + S(50)
    f = B.schrift(13)
    for absatz in M.HILFE:
        zeile = ""
        for wort in absatz.split():
            if f.size(zeile + " " + wort)[0] > r.w - S(50) and zeile:
                B.text(s, zeile, 13, (r.x + S(24), y), B.CHAMP, "links")
                y += S(18)
                zeile = wort
            else:
                zeile = (zeile + " " + wort).strip()
        B.text(s, zeile, 13, (r.x + S(24), y), B.CHAMP, "links")
        pygame.draw.circle(s, B.GOLD, (r.x + S(13), y), S(3))
        y += S(24)


def tastenkarte(app):
    """Was jede der 20 Tasten und jeder Regler gerade tut – in den Farben, in denen die Tasten leuchten.
    Erscheint, solange eine Ebenen-Taste gehalten wird (oder dauerhaft, wenn im Menü eingeschaltet)."""
    s = app.s
    titel, k, regler_namen = ST.karte(app)
    klein = bool(app.e.get("karte_immer")) and not ST.ebene(app)
    zh = 22 if klein else 31
    hoehe = 26 + 5 * zh + 6
    r = _r(app, 0, 480 - hoehe, 800, hoehe)
    flaeche = pygame.Surface(r.size, pygame.SRCALPHA)
    flaeche.fill((8, 6, 5, 238))
    s.blit(flaeche, r.topleft)
    pygame.draw.line(s, B.GOLD, r.topleft, r.topright, 2)
    B.text(s, titel, 14, (r.x + S(10), r.y + S(14)), B.GOLD2, "links", fett=True)
    if ST.ebene(app):
        B.text(s, "loslassen = zurück", 11, (r.right - S(120), r.y + S(14)), B.TX2, "rechts")
    zb = 690 / 4
    for zi, reihe in enumerate(ST.RASTER):
        for si, t in enumerate(reihe):
            label, rgb = k[t]
            f = _r(app, 4 + si * zb, 480 - hoehe + 26 + zi * zh, zb - 4, zh - 3)
            hell = max(rgb)
            farbe = tuple(min(255, int(c * 255 / hell)) for c in rgb) if hell else B.LINIE
            staerke = min(1.0, hell / 110.0)
            B.kasten(s, B.misch(B.KARTE2, farbe, 0.12 + 0.5 * staerke) if hell else (16, 13, 11), f, 6)
            pygame.draw.rect(s, farbe if hell else B.LINIE, (f.x, f.y, S(5), f.h), border_radius=S(2))
            B.text(s, t, 9, (f.x + S(10), f.centery), B.TX2 if hell else B.LINIE, "links")
            B.text(s, label, 12 if not klein else 11, (f.x + S(50), f.centery), B.CHAMP if hell else B.LINIE, "links", max_b=f.w - S(54))
    for i, name in enumerate(regler_namen):
        f = _r(app, 696, 480 - hoehe + 26 + i * zh * 1.25, 100, zh * 1.25 - 3)
        B.kasten(s, B.misch(B.KARTE2, B.GOLD, 0.25), f, 6)
        B.text(s, f"Regler {i + 1}", 9, (f.centerx, f.y + S(8)), B.TX2)
        B.text(s, name, 12, (f.centerx, f.centery + S(5)), B.GOLD2, max_b=f.w - S(6))


# ---------------------------------------------------------------------------------------------------------
# Hilfs-Anzeigen (Menü → Anzeige): „Wegweiser“ (für live) und „Tastenspiegel“ (zum Lernen). Beide lesen ST.karte() –
# dieselbe Quelle wie die Tasten-LEDs, also nie falsch.
HILFS_ARTEN = ("aus", "wegweiser", "spiegel")
HILFS_NAMEN = {"aus": "aus", "wegweiser": "Wegweiser (für live)", "spiegel": "Tastenspiegel (zum Lernen)"}
WEG_VORRANG = ("SEL", "PLAY", "LEFT", "RIGHT", "UP", "DOWN", "F1", "ZS3", "PAD", "ALT", "BACK")
ERKLAER_NACH = 1.0                  # so lange gehalten, dann erklärt die Blase die Taste (nur im Wegweiser)
ERKLAERUNG = {"BACK": "Eine Ebene zurück. 3 s halten: Hauptmenü (Update, andere Programme, Ausschalten).",
              "STOP": "Panik: alles still. Schaltet nie das Gerät aus.",
              "MENU": "Das Menü: Projekt, andere Programme, Einstellungen, Update.",
              "PLAY": "Start und Stopp.",
              "F1": "Wirkt, solange du hältst – loslassen und es ist wieder wie vorher.",
              "F2": "Wirkt, solange du hältst – loslassen und es ist wieder wie vorher.",
              "F3": "Wirkt, solange du hältst – loslassen und es ist wieder wie vorher.",
              "F4": "Wirkt, solange du hältst – loslassen und es ist wieder wie vorher."}


def hilfsanzeige(app):
    a = app.e.get("hilfsanzeige", "aus")
    return a if a in HILFS_ARTEN else "aus"


def _hell(rgb):
    h = max(rgb)
    return tuple(min(255, int(c * 255 / h)) for c in rgb) if h else B.LINIE


def wegweiser_teile(app, k=None):
    """→ [(taste, beschriftung, farbe)] – die wichtigsten Tasten, die gerade etwas tun (höchstens vier)."""
    if k is None:
        k = ST.karte(app)[1]
    teile = []
    for t in WEG_VORRANG:
        label, rgb = k.get(t, ("", ST.AUS))
        if label and max(rgb) > 0 and not any(label == x[1] for x in teile):
            teile.append((t, label, _hell(rgb)))
        if len(teile) == 4:
            break
    return teile


def wegweiser(app):
    """Z1 · Unten in Klartext, was die wichtigsten Tasten JETZT tun; eine Taste 1 s halten = erklären."""
    s = app.s
    r = _r(app, 2, 432, VOLL_B - 4, 20)
    B.kasten(s, B.KARTE, r, 6)
    x = r.x + S(10)
    teile = wegweiser_teile(app)
    for i, (t, label, farbe) in enumerate(teile):
        if i:
            B.text(s, "|", 12, (x, r.centery), B.LINIE, "links")
            x += S(12)
        f = B.schrift(12, fett=True)
        B.text(s, t, 12, (x, r.centery), farbe, "links", fett=True)
        x += f.size(t)[0] + S(6)
        rest = r.right - x - S(130)
        if rest < S(40):
            break
        B.text(s, label, 12, (x, r.centery), B.CHAMP, "links", max_b=min(S(140), rest))
        x += min(S(140), B.schrift(12).size(label)[0]) + S(10)
    B.text(s, "Taste 1 s halten = erklären", 10, (r.right - S(8), r.centery), B.TX2, "rechts")


def erklaer_blase(app):
    """Wird eine Taste (keine Ebenen-Taste) länger als 1 s gehalten: eine Blase sagt, was sie tut."""
    jetzt = time.monotonic()
    seit = getattr(app, "gedrueckt_seit", {})
    lange = [(t, jetzt - seit.get(t, jetzt)) for t, an in app.gedrueckt.items() if an and t in ST.ALLE and t not in ST.EBENEN]
    lange = [x for x in lange if x[1] >= ERKLAER_NACH]
    if not lange:
        return
    t = max(lange, key=lambda x: x[1])[0]
    label, rgb = ST.karte(app)[1].get(t, ("", ST.AUS))
    s = app.s
    r = _r(app, VOLL_B - 290, 150, 270, 96)
    B.kasten(s, (52, 40, 28), r, 12)
    B.kasten(s, B.GOLD2, r, 12, 2)
    B.text(s, f"{t} – {label or 'hier ohne Funktion'}", 14, (r.x + S(14), r.y + S(18)), B.GOLD2, "links", fett=True, max_b=r.w - S(24))
    zeilen = _umbrechen(ERKLAERUNG.get(t, "Antippen = was draufsteht. Die Tastenkarte (eine Ebenen-Taste halten) zeigt alle Tasten."), 12, r.w - S(28))
    for i, z in enumerate(zeilen[:3]):
        B.text(s, z, 12, (r.x + S(14), r.y + S(42) + i * S(17)), B.CHAMP, "links", max_b=r.w - S(24))


def _umbrechen(text, groesse, breite):
    f, zeilen, z = B.schrift(groesse), [], ""
    for w in text.split():
        neu = (z + " " + w).strip()
        if z and f.size(neu)[0] > breite:
            zeilen.append(z)
            z = w
        else:
            z = neu
    return zeilen + ([z] if z else [])


def tastenspiegel(app):
    """Z2 · Rechts ein kleines Abbild der 20 Tasten in ihren LED-Farben mit Kurzwort – zum Lernen, wo was liegt."""
    s = app.s
    titel, k, _ = ST.karte(app)
    B.text(s, "Deine Tasten gerade", 11, (app.x0 + S(SPIEGEL_X + 2), app.y0 + S(52)), B.TX2, "links")
    zb, zh = 52.0, 46.0
    for zi, reihe in enumerate(ST.RASTER):
        for si, t in enumerate(reihe):
            label, rgb = k[t]
            f = _r(app, SPIEGEL_X + si * zb, 62 + zi * zh, zb - 3, zh - 3)
            hell = max(rgb) > 0
            farbe = _hell(rgb)
            B.kasten(s, B.misch(B.KARTE2, farbe, 0.15 + 0.45 * min(1.0, max(rgb) / 110.0)) if hell else (16, 13, 11), f, 6)
            if app.gedrueckt.get(t):
                B.kasten(s, B.CHAMP, f, 6, 2)
            B.text(s, t, 9, (f.centerx, f.y + S(11)), B.CHAMP if hell else B.LINIE, fett=True, max_b=f.w - S(4))
            B.text(s, label or "–", 9, (f.centerx, f.y + S(28)), B.CHAMP if hell else B.LINIE, max_b=f.w - S(4))
    B.text(s, "dunkel = hier ohne Funktion", 9, (app.x0 + S(SPIEGEL_X + 2), app.y0 + S(292)), B.TX2, "links")
