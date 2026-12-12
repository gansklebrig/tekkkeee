# -*- coding: utf-8 -*-
"""
Tekk-Maschine – die gemeinsame „Was spielt gerade“-Leiste (52 px oben, in jeder App gleich) und die beiden Seiten aus
der gemeinsamen Bibliothek: Bühnen-Check und MIDI-Weg (MIXER-Fenster, zweite und dritte Seite). Ab 1.17.

Die Felder kommen aus zyngemeinsam.zustand.zustand() (Takt-Quelle als Wort und Farbe, MIDI-Lämpchen Handpan → Streichfett,
Tonart, Ton-Pegel, Last und Wärme, Schloss = Auftritts-Modus). Ohne Bibliothek baut felder_eigen() dieselben Felder aus
dem, was die Tekk-Maschine selbst weiß – das Bild bleibt gleich. Dazu kommen die Teile, die nur die Tekk-Maschine hat:
Variation (A3, „▶ startet hier“, Takt-Punkte), Lied-Teil („Aufbau 2/4 · Drop in 8 Takten“), Übergang, Mastering-LUFS.

Hier wird nur gezeichnet: alle Daten hat der Hintergrund-Faden (gemeinsam.py) vorher hingelegt.
"""
import math
import os
import time

import pygame

import bild as B
import modell as M
import wechsel
import zg
from bild import S

HOEHE = 52                         # Leiste (Entwurf 800 × 480)
VERSATZ = HOEHE - 40               # um so viel rutscht der Inhalt nach unten (vorher war der Kopf 40 hoch)
ROT_TIEF = (90, 22, 24)
FARBEN = {"gruen": B.GRUEN, "gelb": B.GELB, "rot": B.ROT, "gold": B.GOLD, "glut": B.GLUT, "violett": B.VIOLETT,
          "matt": B.TX2, "aus": B.LINIE, "orange": B.ORANGE, "text": B.CHAMP}


def _r(app, x, y, w, h, y0=None):
    return pygame.Rect(app.x0 + S(x), (app.y0 if y0 is None else y0) + S(y), S(w), S(h))


def _feld(feld, text, farbe, wichtig=1, unter="", wert=None):
    return {"feld": feld, "text": text, "unter": unter, "farbe": farbe, "rgb": FARBEN.get(farbe, B.CHAMP), "wichtig": wichtig,
            "wert": wert}


def felder_eigen(app):
    """Rückfall ohne Bibliothek: dieselben Felder aus dem eigenen Stand (Takt INT/EXT, MIDI-Thru, Last, Auftritts-Modus)."""
    z = app.z
    e = app.e
    erg = []
    extern = e.get("clock") == "extern"
    if extern:
        if z and z[17] > 0.5:
            erg.append(_feld("takt", "Clock", "gruen", 1, "Takt kommt"))
        else:
            erg.append(_feld("takt", "Clock?", "rot", 3, "kein Takt!"))
    else:
        erg.append(_feld("takt", "Maschine", "gold", 1, "führt" if e.get("clock_senden") else "eigener Takt"))
    if e.get("midi_thru", True):
        tl = (app.geraete or {}).get("thru_letzt")
        try:
            vor = time.time() - float(tl[1]) if tl else 1e9
        except (TypeError, ValueError, IndexError):
            vor = 1e9
        f = "gruen" if vor <= 10 else ("gold" if vor <= 600 else "aus")
        erg.append(_feld("midi", "DIN → DIN", "text", 1, wert={"quelle": ("DIN rein", f, FARBEN[f]), "ziel": ("DIN raus", f, FARBEN[f])}))
    if z:
        ton = z[68] != 2
        p = max(0.0, min(1.0, max(z[13], z[14])))
        erg.append(_feld("ton", "Ton" if ton else "KEIN TON", "gruen" if ton else "rot", 1 if ton else 3, wert=p if ton else 0.0))
        last = int(z[67] * 100)
        wi = 3 if last >= 85 else (2 if last >= 70 else 1)
        erg.append(_feld("last", f"{last} %", {1: "text", 2: "gelb", 3: "rot"}[wi], wi, "", (last, None)))
    an = os.path.exists(os.environ.get("ZS_AUFTRITT", "/zynthian/zynthian-my-data/auftritt-modus"))
    erg.append(_feld("schloss", "", "violett" if an else "matt", 1, "", an))
    return erg


def _felder(app):
    f = app.gm.felder if zg.da else None
    return {x["feld"]: x for x in (f if f else felder_eigen(app))}


def _box(s, r, f, voll=False):
    rgb = f["rgb"]
    if f["wichtig"] >= 3:
        B.kasten(s, B.misch(B.KARTE2, rgb, 0.55), r, 8)
        B.kasten(s, rgb, r, 8, 2)
    elif voll:
        B.kasten(s, B.misch(B.KARTE2, rgb, 0.16), r, 8)
        B.kasten(s, B.misch(B.LINIE, rgb, 0.7), r, 8, 1)
    else:
        B.kasten(s, B.KARTE2, r, 8)
        B.kasten(s, B.LINIE, r, 8, 1)


def leiste(app, basis):
    """Die Leiste: 52 hoch, oben am Bild (basis = oberer Rand des 800 × 480-Entwurfs)."""
    from ansichten import knopf
    s, z, p = app.s, app.z, app.projekt
    F = _felder(app)
    pygame.draw.rect(s, B.KARTE, _r(app, 0, 0, 800, HOEHE, basis))
    pygame.draw.line(s, B.LINIE, (app.x0, basis + S(HOEHE) - 1), (app.x0 + S(800), basis + S(HOEHE) - 1))
    jetzt = time.monotonic()
    spielt = app.spielt()
    # ▶ / ■
    r = _r(app, 4, 4, 46, 44, basis)
    knopf(app, r, "", tipp=lambda q: app.play(), aktiv=spielt, farbe=B.GRUEN)
    B.symbol(s, "stop" if spielt else "play", r.center, S(10), B.CHAMP if spielt else B.GRUEN)
    if app.mitschnitt or app.rec or getattr(app, "mikro_an", False):    # Aufnahme läuft: roter Punkt in der Ecke (pulsiert)
        a = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(jetzt * 2 * math.pi * 1.2))
        pygame.draw.circle(s, tuple(int(c * a) for c in B.ROT), (r.right - S(8), r.y + S(8)), S(5))
    # Tempo (antippen = tippen)
    r = _r(app, 54, 4, 64, 44, basis)
    extern = app.e.get("clock") == "extern"
    bpm = z[4] if (z and extern and z[4] > 0) else p["g"]["bpm"]
    app.zonen.neu(r, tipp=lambda q: app.tippen())
    B.text(s, f"{bpm:.0f}", 24, (r.centerx, r.y + S(19)), B.GOLD2, fett=True)
    B.text(s, "BPM · tippen", 9, (r.centerx, r.y + S(38)), B.TX2)
    # Takt-Quelle als Wort und Farbe (antippen: MIDI-Weg – umgestellt wird nur dort, nie mit einer Taste)
    f = F.get("takt")
    r = _r(app, 122, 6, 78, 40, basis)
    if f:
        _box(s, r, f, voll=True)
        weiss = f["wichtig"] >= 3
        B.text(s, f["text"], 13, (r.centerx, r.y + S(14)), B.CHAMP if weiss else f["rgb"], fett=True, max_b=r.w - S(6))
        B.text(s, f["unter"], 10, (r.centerx, r.y + S(30)), B.CHAMP if weiss else B.misch(B.TX2, f["rgb"], 0.4), max_b=r.w - S(6))
    if zg.da:
        app.zonen.neu(r, tipp=lambda q: app.mixseite_zeigen(2))
    # MIDI-Weg als zwei Lämpchen: Handpan → Streichfett
    f = F.get("midi")
    r = _r(app, 204, 6, 152, 40, basis)
    hp = app.handpan_leiste() if not (f and f.get("wichtig", 0) >= 3) else None      # (ein MIDI-Problem geht vor)
    if hp:                                                # Tonart der Handpan: dezenter Hinweis – antippen übernimmt (kein Dialog)
        _box(s, r, {"rgb": B.GLUT if hp[2] else B.LINIE, "wichtig": 1})
        if hp[1]:
            B.text(s, hp[0], 12, (r.centerx, r.y + S(13)), B.GOLD2, fett=True, max_b=r.w - S(8))
            B.text(s, hp[1], 11, (r.centerx, r.y + S(29)), B.GLUT, max_b=r.w - S(8))
        else:
            B.text(s, hp[0], 11, r.center, B.TX2, max_b=r.w - S(8))
        if hp[2]:
            app.zonen.neu(r, tipp=lambda q: app.handpan_uebernehmen())
    elif f and isinstance(f.get("wert"), dict):
        _box(s, r, f)
        (qn, qf, qrgb), (zn, zf, zrgb) = f["wert"]["quelle"], f["wert"]["ziel"]
        rot = f["wichtig"] >= 3
        y1, y2 = r.y + S(13), r.y + S(29)                     # zwei Zeilen: ● Handpan / → ● Streichfett
        pygame.draw.circle(s, qrgb if qf != "aus" else B.LINIE, (r.x + S(12), y1), S(5))
        B.text(s, qn, 12, (r.x + S(22), y1), B.ROT if qf == "rot" else B.CHAMP, "links", fett=True, max_b=r.w - S(26))
        B.text(s, "→", 12, (r.x + S(8), y2), B.GLUT, "links")
        pygame.draw.circle(s, zrgb if zf != "aus" else B.LINIE, (r.x + S(30), y2), S(5))
        B.text(s, zn, 12, (r.x + S(40), y2), B.ROT if (zf == "rot" or rot) else B.CHAMP, "links", fett=True, max_b=r.w - S(44))
    else:
        _box(s, r, {"rgb": B.LINIE, "wichtig": 1})
        B.text(s, "MIDI-Thru aus", 11, r.center, B.TX2)
    if zg.da and not (hp and hp[2]):
        app.zonen.neu(r, tipp=lambda q: app.mixseite_zeigen(2))
    # Tonart (groß) und Name des Wurfs – antippen: Wurfkarte
    r = _r(app, 360, 4, 102, 44, basis)
    B.text(s, M.tonart_text(p), 15, (r.x + S(2), r.y + S(15)), B.CHAMP, "links", fett=True, max_b=r.w - S(2))
    B.text(s, str(p.get("name", "")), 10, (r.x + S(2), r.y + S(35)), B.TX2, "links", max_b=r.w - S(2))
    app.zonen.neu(r, tipp=lambda q: app.wurfkarte())
    _muster_feld(app, basis, jetzt, spielt)
    # Ton: Pegel als Balken, darunter Mastering-LUFS (oder Aussetzer) – fällt der Ton aus: das ganze Feld rot und groß
    f = F.get("ton")
    if f and f["wichtig"] >= 3:
        r = _r(app, 594, 6, 152, 40, basis)
        B.kasten(s, B.ROT, r, 9)
        B.kasten(s, B.GOLD2, r, 9, 2)
        B.text(s, "KEIN TON", 18, r.center, B.CHAMP, fett=True)
        app.zonen.neu(r, tipp=lambda q: app.protokoll_liste())
    else:
        r = _r(app, 594, 6, 70, 40, basis)
        B.kasten(s, B.KARTE2, r, 8)
        B.kasten(s, B.LINIE, r, 8, 1)
        pegel = f["wert"] if f and isinstance(f.get("wert"), (int, float)) else (max(z[13], z[14]) if z else 0.0)
        n_an = int(round(max(0.0, min(1.0, pegel)) * 8))
        for i in range(8):
            h = S(4 + i * 1.6)
            farbe = (B.GRUEN if i < 6 else (B.GELB if i < 7 else B.ROT)) if i < n_an else B.LINIE
            pygame.draw.rect(s, farbe, (r.x + S(6 + i * 4.2), r.y + S(22) - h, S(3), h))
        B.text(s, "Ton", 11, (r.right - S(4), r.y + S(13)), B.CHAMP, "rechts", fett=True)
        unter, farbe = _ton_unter(app)
        B.text(s, unter, 9, (r.centerx, r.y + S(31)), farbe, max_b=r.w - S(4))
        app.zonen.neu(r, tipp=lambda q: setattr(app, "ansicht", "mischer"))
        # Last und Wärme
        f = F.get("last")
        r = _r(app, 668, 4, 44, 44, basis)
        if f:
            B.text(s, f["text"], 12, (r.centerx, r.y + S(15)), f["rgb"] if f["wichtig"] >= 2 else B.CHAMP, fett=True, max_b=r.w)
            B.text(s, f.get("unter", ""), 9, (r.centerx, r.y + S(32)), B.TX2, max_b=r.w)
        # Schloss = Auftritts-Modus
        f = F.get("schloss")
        r = _r(app, 716, 9, 30, 34, basis)
        an = bool(f and f.get("wert"))
        if an:
            B.kasten(s, B.misch(B.KARTE2, B.VIOLETT, 0.45), r, 7)
            B.kasten(s, B.VIOLETT, r, 7, 2)
        else:
            B.kasten(s, B.LINIE, r, 7, 1)
        B.symbol(s, "schloss", r.center, S(7), B.VIOLETT if an else B.LINIE)
        app.zonen.neu(r, tipp=lambda q: app.melde("Auftritts-Modus ist an – keine Updates, nichts im Hintergrund · ausschalten: ganz oben im Menü"
                                                  if an else "Auftritts-Modus: im Mischpult (⇄ Apps) oder am Ende des Bühnen-Checks", 3))
    # Menü
    r = _r(app, 750, 4, 46, 44, basis)
    knopf(app, r, "", tipp=lambda q: app.menue())
    B.symbol(s, "punkte", r.center, S(10), B.GOLD2)
    fs = wechsel.fortschritt(app)                               # Würfel-Übergang: ganz unten an der Leiste dieselbe Leiste über die Breite
    if fs:
        pygame.draw.rect(s, B.GLUT, (app.x0, basis + S(HOEHE - 3), int(S(800) * fs[0]), S(3)))


def _ton_unter(app):
    z = app.z
    if not z:
        return "", B.TX2
    if z[66]:
        return f"{int(z[66])} Aussetzer", B.ROT
    if len(z) > 47 and z[46] > 0.01:
        return f"{z[42]:.1f} LUFS".replace(".", ",").replace("-", "−"), B.GOLD2
    return ("Begrenzer" if len(z) > 61 and z[61] < 0.97 else ""), B.ROT


def _muster_feld(app, basis, jetzt, spielt):
    """Variation und Lied: „A3 ▶ startet hier“ / „A3 → B1“, darunter der Lied-Teil („Aufbau 2/4 · Drop in 8 Takten“),
    der laufende Übergang oder die Takt-Punkte."""
    s, z, p = app.s, app.z, app.projekt
    x = 466
    m = int(z[2]) if (z and spielt and not app.wartet_auf_takt()) else app.start_variation()
    B.text(s, M.MUSTER_NAMEN[m], 20, (app.x0 + S(x), basis + S(17)), B.GOLD, "links", fett=True)
    tx = app.x0 + S(x + 34)
    if app.wartet_auf_takt():
        blink = int(jetzt * 3) % 2
        B.text(s, "wartet auf Takt", 11, (tx, basis + S(17)), B.GELB if blink else B.TX2, "links", max_b=S(90))
    elif not spielt:
        B.text(s, "▶ startet hier", 11, (tx, basis + S(17)), B.GRUEN, "links", max_b=S(90))
    elif z and int(z[3]) >= 0:
        blink = int(jetzt * 4) % 2
        B.text(s, "→ " + M.MUSTER_NAMEN[int(z[3])], 14, (tx, basis + S(17)), B.GOLD2 if blink else B.TX2, "links")
    y2 = basis + S(39)
    fs = wechsel.fortschritt(app)
    regie = getattr(app, "regie", None)
    if fs:
        anteil, art_, rest_ = fs
        an_ = int(jetzt * 3) % 2
        B.symbol(s, "wuerfel", (app.x0 + S(x + 6), y2), S(6), B.GLUT if an_ else B.TX2)
        B.text(s, f"{art_} · noch {rest_} T.", 9, (app.x0 + S(x + 16), y2 - S(3)), B.GLUT, "links", max_b=S(106))
        leiste_ = pygame.Rect(app.x0 + S(x + 16), y2 + S(5), S(106), S(4))
        B.kasten(s, B.KARTE2, leiste_, 2)
        B.kasten(s, B.GLUT, pygame.Rect(leiste_.x, leiste_.y, max(S(3), int(leiste_.w * anteil)), leiste_.h), 2)
    elif getattr(app, "kette_haelt", False) and app.e.get("lied") and spielt:
        B.text(s, "Kette hält", 10, (app.x0 + S(x), y2), B.GELB, "links", fett=True, max_b=S(124))
    elif regie is not None and regie.text:
        teil_, _, kommt_ = regie.text.partition(" – ")
        t = B.text(s, teil_, 10, (app.x0 + S(x), y2), B.GOLD2, "links", fett=True, max_b=S(64))
        if kommt_:
            B.text(s, kommt_, 9, (t.right + S(5), y2), B.GLUT, "links", max_b=app.x0 + S(x + 124) - t.right - S(5))
    else:
        takte = max(1, p["muster"][m]["len"] // 16)
        takt = int(z[1]) // 16 if z else 0
        schlag = int(z[1]) % 16 // 4 if z else 0
        steht = not spielt or app.wartet_auf_takt()
        for i in range(0 if steht else min(4, takte)):
            for j in range(4):
                an = spielt and i == takt and j == schlag
                pygame.draw.rect(s, B.GOLD if an else (B.LINIE if i != takt or not spielt else (120, 92, 40)),
                                 (app.x0 + S(x + i * 31 + j * 7), y2 - S(4), S(5), S(8)), border_radius=2)


# ---------------------------------------------------------------------------------------------------------
# MIXER, zweite Seite: Bühnen-Check (zyngemeinsam.buehne.BuehnenCheck)
# ---------------------------------------------------------------------------------------------------------
def _umbruch(text, n):
    worte, zeilen, z = str(text).split(), [], ""
    for w in worte:
        if len(z) + len(w) + 1 > n and z:
            zeilen.append(z)
            z = w
        else:
            z = (z + " " + w).strip()
    if z:
        zeilen.append(z)
    return zeilen


def check_seite(app, breite):
    s = app.s
    c = app.gm.check
    rr = lambda x, y, w, h: _r(app, x, y, w, h)          # noqa: E731
    B.text(s, "Bühnen-Check", 17, (app.x0 + S(8), app.y0 + S(54)), B.GOLD2, "links", fett=True)
    if c is None:
        B.text(s, "nicht verfügbar: " + (app.gm.fehler or "gemeinsame Bibliothek fehlt"), 12, (app.x0 + S(8), app.y0 + S(90)), B.TX2, "links")
        return
    B.text(s, f"geprüft für: Tekk-Maschine{' · ' + c.zeit if c.zeit else ''}", 10, (app.x0 + S(breite - 8), app.y0 + S(54)), B.TX2, "rechts")
    u = c.urteil()
    r = rr(4, 66, breite - 8, 56)
    B.kasten(s, B.misch(B.KARTE2, u["rgb"], 0.25), r, 10)
    B.kasten(s, u["rgb"], r, 10, 2)
    zeichen = {"rot": "✗", "gruen": "✓", "laeuft": "…", "offen": "▶"}.get(u["stufe"], "?")
    pygame.draw.circle(s, u["rgb"], (r.x + S(28), r.centery), S(18))
    B.text(s, zeichen, 20, (r.x + S(28), r.centery), B.KARTE, fett=True)
    B.text(s, u["titel"], 19, (r.x + S(56), r.y + S(19)), B.CHAMP, "links", fett=True)
    B.text(s, u["satz"], 11, (r.x + S(56), r.y + S(41)), B.TX2, "links", max_b=r.w - S(170))
    B.text(s, "PLAY = nochmal", 12, (r.right - S(10), r.y + S(19)), B.GOLD, "rechts", fett=True)
    app.zonen.neu(r, tipp=lambda q: app.gm.check_starten())
    w = (breite - 8 - 12) / 3
    wartet = c.wartet_auf_antwort()
    for i, pkt in enumerate(c.punkte()[:9]):
        x, y = 4 + (i % 3) * (w + 6), 128 + (i // 3) * 82
        r = rr(x, y, w, 76)
        B.kasten(s, B.misch(B.KARTE2, pkt["rgb"], 0.14), r, 9)
        B.kasten(s, pkt["rgb"] if pkt["stufe"] != "offen" else B.LINIE, r, 9, 2 if pkt["stufe"] in ("rot", "wartet") else 1)
        pygame.draw.circle(s, pkt["rgb"], (r.x + S(18), r.y + S(20)), S(12))
        B.text(s, pkt["zeichen"], 14, (r.x + S(18), r.y + S(20)), B.KARTE, fett=True)
        B.text(s, pkt["titel"], 13, (r.x + S(36), r.y + S(20)), B.CHAMP, "links", fett=True, max_b=r.w - S(40))
        for j, zl in enumerate(_umbruch(pkt["satz"], 34)[:2]):
            B.text(s, zl, 10, (r.x + S(10), r.y + S(42 + j * 14)), B.TX2, "links", max_b=r.w - S(14))
        if pkt["id"] == "testnote" and wartet:
            for k, (txt, ja, farbe) in enumerate((("F1 klingt", True, B.GRUEN), ("F2 nicht", False, B.ROT))):
                kr = pygame.Rect(r.x + S(10 + k * (w / 2 - 6)), r.bottom - S(22), S(w / 2 - 14), S(18))
                B.kasten(s, B.misch(B.KARTE2, farbe, 0.4), kr, 5)
                B.kasten(s, farbe, kr, 5, 1)
                B.text(s, txt, 10, kr.center, B.CHAMP, fett=True)
                app.zonen.neu(kr, tipp=lambda q, ja=ja: c.antwort(ja))
    r = rr(4, 376, breite - 8, 54)
    B.kasten(s, B.KARTE, r, 10)
    B.kasten(s, B.GOLD, r, 10, 1)
    B.text(s, "WAS TUN", 9, (r.x + S(12), r.y + S(11)), B.GOLD, "links", fett=True)
    tun = u.get("was_tun") or ("nichts – alles bereit" if u["stufe"] == "gruen" else ("PLAY startet die Prüfung" if u["stufe"] == "offen" else "…"))
    for j, zl in enumerate(_umbruch(tun, 96)[:2]):
        B.text(s, zl, 12 if j == 0 else 11, (r.x + S(12), r.y + S(27 + j * 16)), B.CHAMP, "links", max_b=r.w - S(20))


# ---------------------------------------------------------------------------------------------------------
# MIXER, dritte Seite: MIDI-Weg (zyngemeinsam.midiweg.bild_daten – dasselbe Bild wie in jedem Programm)
# ---------------------------------------------------------------------------------------------------------
def midiweg_seite(app, breite):
    s = app.s
    b = app.gm.bild
    rr = lambda x, y, w, h: _r(app, x, y, w, h)          # noqa: E731
    B.text(s, "MIDI-Weg", 18, (app.x0 + S(8), app.y0 + S(54)), B.GOLD2, "links", fett=True)
    B.text(s, "gilt in jedem Programm · eine Einstellung für alle", 10, (app.x0 + S(100), app.y0 + S(56)), B.TX2, "links")
    if not b:
        B.text(s, "wird gelesen …", 12, (app.x0 + S(8), app.y0 + S(100)), B.TX2, "links")
        return
    B.text(s, "vorne: " + str(b.get("vorne", "")), 10, (app.x0 + S(breite - 8), app.y0 + S(56)), B.GOLD, "rechts", fett=True)
    gm = app.gm
    pos, links = {}, b["links"][:5]
    h = min(76, (330 - 6 * (len(links) - 1)) / max(1, len(links)))
    wahl = max(0, min(len(links) - 1, app.midiweg_wahl)) if links else 0
    for i, e in enumerate(links):
        r = rr(4, 68 + i * (h + 6), 210, h)
        gewaehlt = i == wahl
        B.kasten(s, B.misch(B.KARTE2, B.GOLD, 0.18) if gewaehlt else B.KARTE2, r, 9)
        B.kasten(s, B.GOLD if gewaehlt else B.LINIE, r, 9, 2 if gewaehlt else 1)
        pygame.draw.circle(s, e["rgb"] if e["lampe"] != "aus" else B.LINIE, (r.x + S(14), r.y + S(15)), S(6))
        B.text(s, e["name"], 14, (r.x + S(26), r.y + S(15)), B.CHAMP, "links", fett=True, max_b=r.w - S(30))
        if h >= 60:
            B.text(s, e["sub"], 10, (r.x + S(10), r.y + S(34)), B.TX2, "links", max_b=r.w - S(14))
        B.text(s, e["kanal_text"], 11, (r.x + S(10), r.bottom - S(12)), B.GOLD2, "links", fett=True, max_b=S(120))
        B.text(s, e["aktiv"], 9, (r.right - S(6), r.bottom - S(12)), e["rgb"] if e["lampe"] != "aus" else B.TX2, "rechts", max_b=S(80))
        pos[e["id"]] = (r.right, r.centery)

        def tipp(q, i=i, e=e):
            if app.midiweg_wahl == i:
                gm.weiter(e["schluessel"], 1, e["name"] + ": Kanal")
            app.midiweg_wahl = i
        app.zonen.neu(r, tipp=tipp)
    mitte = rr(300, 176, 150, 110)
    B.kasten(s, B.misch(B.KARTE2, B.GOLD, 0.2), mitte, 12)
    B.kasten(s, B.GOLD, mitte, 12, 2)
    B.text(s, b["mitte"]["name"], 14, (mitte.centerx, mitte.y + S(22)), B.CHAMP, fett=True, max_b=mitte.w - S(8))
    for j, zl in enumerate(b["mitte"]["zeilen"][:3]):
        B.text(s, zl, 10, (mitte.centerx, mitte.y + S(44 + j * 16)), B.GOLD2 if j == 1 else B.TX2, max_b=mitte.w - S(8))
    pos["app"] = (mitte.x, mitte.centery)
    rechts = b["rechts"][:3]
    for i, e in enumerate(rechts):
        r = rr(488, 92 + i * 108, breite - 492, 86)
        B.kasten(s, B.KARTE2, r, 9)
        B.kasten(s, B.LINIE, r, 9, 1)
        pygame.draw.circle(s, e["rgb"] if e["lampe"] != "aus" else B.LINIE, (r.x + S(14), r.y + S(16)), S(6))
        B.text(s, e["name"], 14, (r.x + S(26), r.y + S(16)), B.CHAMP, "links", fett=True, max_b=r.w - S(30))
        B.text(s, e["sub"], 10, (r.x + S(10), r.y + S(38)), B.TX2, "links", max_b=r.w - S(14))
        B.text(s, e["kanal_text"], 11, (r.x + S(10), r.bottom - S(14)), B.GOLD2, "links", fett=True)
        B.text(s, e["aktiv"], 9, (r.right - S(6), r.bottom - S(14)), e["rgb"] if e["lampe"] != "aus" else B.TX2, "rechts", max_b=S(70))
        pos[e["id"]] = (r.x, r.centery)
        app.zonen.neu(r, tipp=lambda q, e=e: gm.weiter(e["schluessel"], 1, e["name"] + ": Kanal raus"))
    for n, li in enumerate(b["linien"]):
        if li["von"] not in pos or li["nach"] not in pos:
            continue
        a, z = pos[li["von"]], pos[li["nach"]]
        bus = a[0] + S(14 + 7 * (n % 8))
        if li["nach"] == "app":
            punkte = [a, (bus, a[1]), (bus, z[1] + S(-20 + 8 * (n % 6))), (z[0], z[1] + S(-20 + 8 * (n % 6)))]
        else:
            mx = mitte.right + S(16)
            punkte = [a, (bus, a[1]), (bus, mitte.y - S(18)), (mx, mitte.y - S(18)), (mx, z[1]), z]
        pygame.draw.lines(s, li["rgb"], False, punkte, S(3) if li["an"] else 1)
        if li["art"] == "thru":
            t = B.text(s, li["text"] + ("" if li["an"] else " · aus"), 10, (mitte.centerx, mitte.y - S(28)), li["rgb"] if li["an"] else B.TX2, fett=True)
            app.zonen.neu(t.inflate(S(20), S(16)), tipp=lambda q, li=li: gm.weiter(li["schluessel"], 1, "Thru"))
    y = app.y0 + S(420)
    x = app.x0 + S(8)
    for lg in b["legende"]:
        pygame.draw.line(s, lg["rgb"], (x, y), (x + S(22), y), S(3))
        t = B.text(s, lg["text"], 10, (x + S(28), y), B.CHAMP, "links")
        x = t.right + S(16)
    tz = b["takt"]                                             # Takt-Quelle: in der Mitte (antippen = weiter: extern → App führt → aus)
    t = B.text(s, f"{tz['wort']} · {tz['unter']}".rstrip(" ·"), 9, (mitte.centerx, mitte.bottom - S(12)), tz["rgb"], fett=True, max_b=mitte.w - S(8))
    app.zonen.neu(pygame.Rect(mitte.x, mitte.bottom - S(26), mitte.w, S(26)), tipp=lambda q: gm.weiter("takt", 1, "Takt kommt von"))
    B.text(s, "Regler 1 Kanal rein · 2 Kanal raus · 3 Gerät · SEL Thru an/aus", 9, (app.x0 + S(breite - 6), y), B.GOLD, "rechts")


# ---------------------------------------------------------------------------------------------------------
# REC 5 s halten: Fortschritt im Bild
# ---------------------------------------------------------------------------------------------------------
def rec_halten_bild(app, basis):
    import steuerung as ST
    t = ST.rec_halten_text(app)
    if t is None:
        return
    text, f = t
    s = app.s
    r = _r(app, 180, 70, 440, 58, basis)
    B.kasten(s, B.KARTE, r, 12)
    B.kasten(s, B.misch(B.LINIE, B.ROT, f), r, 12, 2)
    B.symbol(s, "rec", (r.x + S(26), r.y + S(22)), S(9), tuple(int(a + (b - a) * f) for a, b in zip((90, 30, 30), B.ROT)))
    B.text(s, text, 15, (r.x + S(46), r.y + S(22)), B.CHAMP, "links", fett=True, max_b=r.w - S(56))
    bar = pygame.Rect(r.x + S(16), r.bottom - S(16), r.w - S(32), S(7))
    B.kasten(s, B.KARTE2, bar, 3)
    B.kasten(s, B.ROT, pygame.Rect(bar.x, bar.y, max(S(3), int(bar.w * f)), bar.h), 3)
