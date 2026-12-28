# -*- coding: utf-8 -*-
"""Probehören (ab 1.104): Während ein Track läuft, entstehen im Hintergrund mehrere neue – gespielt wird der beste davon.

Ein Produzent wirft neun von zehn Skizzen weg. Bis 1.103 spielte die Maschine jede, auch die schwachen. Jetzt würfelt ein eigener,
nachrangiger Prozess ein paar Kandidaten, bewertet sie nach Noten und hört auf dem Zynthian in die besten drei hinein (der Weg in den
Drop, am echten Klang-Kern gerechnet). „Würfeln“ nimmt den Sieger – und weil er schon fertig ist, ohne Wartezeit.

  Noten   Dramaturgie (werkzeug/liedgefuehl.py) · Eingängigkeit des Hooks (ohrwurm.py) · Güte des Themas (extra.py) · Neuheit gegenüber
          den letzten Würfen (gedaechtnis.py) · was bisher gefiel und missfiel (geschmack.py)
  Klang   Wie weit der Drop aufgeht, und ob Tiefen, Mulm, Präsenz und Höhen im Korridor des Stils liegen (werkzeug/abgleich_ziele.py)

Damit es nicht eintönig wird: Neuheit zählt so viel wie der Hook, und unter fast gleich guten entscheidet der Würfel.
Damit der Ton nie leidet: eigener Prozess mit der niedrigsten Priorität (SCHED_IDLE), auf einem Kern, der nicht der des Tons ist; erst
einige Sekunden nach dem letzten Wurf; nie im Auftritts-Modus und nicht bei hoher Last; nach einem Aussetzer ist für diesen Abend Schluss.

„Mehr davon“ (geschwister): neue Tracks aus dem Erbgut des laufenden – derselbe Groove, dieselbe Melodie oder dieselben Klänge.

Als Prozess: python3 auslese.py < auftrag.json → je Verbesserung eine Zeile JSON. Die Handy-Fassung ruft würfeln() und noten() direkt."""
import json
import math
import os
import random
import statistics
import subprocess
import sys
import threading
import time

HIER = os.path.dirname(os.path.abspath(__file__))
STUFEN = ("aus", "noten", "klang")
STUFEN_TEXT = {"aus": "aus (jeder Wurf wird gespielt)", "noten": "nach Noten", "klang": "nach Noten und Klang"}
ANZAHL = 8                                                 # Kandidaten je Wurf
GEWICHT = {"lied": 0.26, "hook": 0.22, "thema": 0.12, "neu": 0.22, "geschmack": 0.18}
KLANG_ANTEIL = 0.3                                         # so viel zählt das Hineinhören, wenn es stattfindet
ERBE = {"groove": "gleicher Groove, neue Melodie", "melodie": "gleiche Melodie, neuer Groove", "klang": "gleiche Klänge, neue Noten"}
RUHE_S = 8.0                                               # so lange nach einem Wurf bleibt es im Hintergrund still
LAST_MAX = 0.6


# ---------------------------------------------------------------------------------------------------------
# Bewerten nach Noten (reine Rechnung – auch in der Handy-Fassung)
# ---------------------------------------------------------------------------------------------------------
def _liedgefuehl():
    try:
        import liedgefuehl
    except ImportError:
        pfad = os.path.join(HIER, "werkzeug")
        if pfad not in sys.path:
            sys.path.append(pfad)
        import liedgefuehl
    return liedgefuehl


def neuheit(p):
    """Wie anders ist der Wurf als die letzten dieses Stils? 0 (kennt man) … 1"""
    import gedaechtnis
    import ohrwurm
    alt = gedaechtnis.hooks(p.get("stil"))[-8:]
    if not alt:
        return 0.7
    hier = gedaechtnis.eintrag(p)
    summe = gew = 0.0
    for i, a in enumerate(alt):
        g = 0.4 + 0.6 * (i + 1) / len(alt)                 # die jüngsten zählen am meisten
        rest = [0.0 if hier.get(k) == a.get(k) else 1.0 for k in ("form", "charakter")]
        summe += g * (0.65 * ohrwurm.abstand(hier, a) + 0.35 * statistics.mean(rest))
        gew += g
    return summe / gew


def geschmack_punkte(p):
    """Was bisher bewertet wurde, als 0 … 1 (0,5 = nichts bekannt; verbannter Klang = 0)"""
    import geschmack
    import radio
    w = radio._punkte(p)
    stil = p.get("stil", "")
    w += 2.0 * (geschmack.track_gewicht("melodie", stil, (p.get("melodie") or {}).get("art", "")) - 1.0)
    return 0.0 if w <= -90 else 1.0 / (1.0 + math.exp(-0.6 * w))


def noten(p):
    """→ {"lied", "hook", "thema", "neu", "geschmack", "punkte"} – alles 0 … 1"""
    import ohrwurm
    lg = _liedgefuehl()
    blatt = lg.projekt_messen(p, p.get("stil"), p.get("saat", 0))
    thema = next((float(s.get("guete", 0.6)) for s in ((p.get("extra") or {}).get("spuren") or []) if s.get("rolle") == "melodie"), 0.5)
    w = {"lied": float(blatt["lied"]), "hook": float(ohrwurm.messen(p)["lied"]), "thema": thema, "neu": neuheit(p), "geschmack": geschmack_punkte(p)}
    w["punkte"] = sum(GEWICHT[k] * w[k] for k in GEWICHT)
    if w["geschmack"] == 0.0:
        w["punkte"] *= 0.3                                 # ein verbannter Klang: nur, wenn es gar nichts anderes gibt
    return {k: round(v, 4) for k, v in w.items()}


# ---------------------------------------------------------------------------------------------------------
# Kandidaten
# ---------------------------------------------------------------------------------------------------------
def geschwister(vater, saat=None, erbe=None):
    """Ein neuer Track aus dem Erbgut des laufenden (gleiche Tonart, gleiches Tempo, gleicher Stil und Charakter)"""
    import generator as G
    saat = random.randrange(1, 10 ** 6) if saat is None else int(saat)
    r = random.Random(f"{vater.get('stil')}/{saat}/erbe")
    hat_melodie = any(any(mu["spuren"][5]) for mu in vater["muster"])
    wahl = ["groove", "groove", "melodie", "melodie", "klang"] if hat_melodie else ["groove", "klang"]
    erbe = erbe if erbe in ERBE else r.choice(wahl)
    p = G.erzeugen(vater.get("stil"), saat=saat, projekt=vater, art=vater.get("art", "Klassisch"), grundton=vater.get("grundton"),
                   skala=vater.get("skala"), bpm=float(vater["g"]["bpm"]), charakter=vater.get("charakter"))
    p["g"]["swing"] = vater["g"].get("swing", p["g"].get("swing", 0))
    if erbe == "klang":                                    # nur die Klänge: Kick, Bass und Melodie-Instrument, dazu neue Noten
        for t in (0, 1, 4, 5):
            alt, neu = vater["spuren"][t], p["spuren"][t]
            p["spuren"][t] = json.loads(json.dumps(alt))
            for k in ("folgt", "midich"):
                p["spuren"][t]["p"][k] = alt["p"].get(k, neu["p"].get(k, 0))
        G.spielweisen(p)
    else:
        G.festhalten(p, vater, [0, 1, 2, 3, 4] if erbe == "groove" else [4, 5, 6])
        if isinstance(vater.get("akkorde"), dict):         # der Bass (und die Melodie) sind an diesen Akkorden geteilt
            p["akkorde"] = json.loads(json.dumps(vater["akkorde"]))
            folgend = [t for t in ((5, 6) if erbe == "groove" else ()) if p["spuren"][t]["p"].get("folgt") in (1, 3)]
            for mu in p["muster"]:
                G.an_akkorden_teilen(mu["spuren"], mu["len"], p["akkorde"], folgend, mu.get("tlen"))
        if erbe == "melodie" and vater.get("melodie"):
            p["melodie"] = json.loads(json.dumps(vater["melodie"]))
        G.spielweisen(p)
    p["fest"] = []
    p["erbe"] = f"{ERBE[erbe]} (von {vater.get('name', 'Track')})"
    return p


def wuerfeln(a, alt, vater=None):
    """Ein Kandidat zum Auftrag a → Projekt"""
    if vater is not None:
        return geschwister(vater)
    import generator as G
    art = a.get("art") or "Gemischt"
    if art == "Gemischt":
        art = G.art_waehlen(stil=a["stil"])
    return G.erzeugen(a["stil"], projekt=alt, art=art, grundton=a.get("grundton"), skala=a.get("skala"), bpm=a.get("bpm") or None)


def sieger(liste, r=random):
    """[(Punkte, …)] → Index: der beste – unter den fast gleich guten (2 Punkte von 100) entscheidet der Würfel"""
    best = max(x[0] for x in liste)
    return r.choice([i for i, x in enumerate(liste) if x[0] >= best - 0.02])


# ---------------------------------------------------------------------------------------------------------
# Hineinhören: der Weg in den Drop am echten Klang-Kern
# ---------------------------------------------------------------------------------------------------------
def _ausschnitt(p):
    """Eine kurze Kette: vier Takte vor dem Hauptdrop und acht Takte Drop → (Projekt, Takte davor) oder None"""
    import regie
    kette, kt, teile = p.get("kette") or [], p.get("kette_teil") or [], p.get("teile") or []
    ab = next((i for i in range(1, len(kette)) if teile[kt[i]].get("rolle") == "drop" and teile[kt[i - 1]].get("rolle") != "drop"), None)
    if ab is None:
        return None
    q = json.loads(json.dumps(p))
    q["kette"], q["kette_teil"] = kette[ab - 1:ab + 1], kt[ab - 1:ab + 1]
    tv, tn = (regie.takte_je_durchlauf(p, m) for m in q["kette"])
    q["kette_n"] = [max(1, 4 // tv), max(1, 8 // tn)]
    q["kette_teil_zu"] = list(q["kette"])
    return q, q["kette_n"][0] * tv, q["kette_n"][1] * tn


def klang(p):
    """→ {"wirkung": dB, "klang": 0 … 1} oder None (kein Drop, auf den etwas zuläuft)"""
    import numpy as np
    werk = os.path.join(HIER, "werkzeug")
    if werk not in sys.path:
        sys.path.append(werk)
    import abgleich as A
    import abgleich_ziele as Z
    x = _ausschnitt(p)
    if x is None:
        return None
    q, vor, drop = x
    m, lg = A.maschine_fuer(q)
    lauf = A.LH.Lauf(q, None, m=m)
    for b in lg:
        m.befehl(b)
    A.einstellungen_senden(m, q, None)
    takt = 240.0 / float(q["g"]["bpm"])
    y = lauf.rechnen(takt * (vor + drop)).mean(axis=1).astype(np.float64)

    def spektrum(von, bis):
        s = y[int(von * takt * A.RATE):int(bis * takt * A.RATE)]
        e = np.abs(np.fft.rfft(s)) ** 2
        return e, np.fft.rfftfreq(len(s), 1.0 / A.RATE), len(s)
    e, f, n = spektrum(vor, vor + drop)
    ev, fv, nv = spektrum(max(0, vor - 4), vor)
    hoer, hoerv = (np.where(g > 100.0, 1.0, (g / 100.0) ** 2) * np.where(g > 2000.0, 1.6, 1.0) for g in (f, fv))      # grob K-gewichtet
    wirkung = 10 * math.log10(((e * hoer).sum() / n ** 2 + 1e-15) / ((ev * hoerv).sum() / nv ** 2 + 1e-15))
    ziele = dict(Z.ALLE, **Z.STIL.get(p.get("stil"), {}))
    ganz, gut = e.sum() + 1e-15, []
    for name, a, b in A.BAENDER + [("tief", 20, 200)]:
        if name not in ziele:
            continue
        von, bis = ziele[name]
        w = 10 * math.log10(e[(f >= a) & (f < b)].sum() / ganz + 1e-12)
        daneben = max(0.0, (von - w) if von is not None else 0.0, (w - bis) if bis is not None else 0.0)
        gut.append(max(0.0, 1.0 - daneben / 4.0))           # vier Dezibel daneben: null Punkte
    auf = max(0.0, min(1.0, wirkung / 5.0)) if wirkung < 12 else 0.7
    return {"wirkung": round(wirkung, 1), "klang": round(0.5 * auf + 0.5 * statistics.mean(gut), 4)}


# ---------------------------------------------------------------------------------------------------------
# Der Prozess
# ---------------------------------------------------------------------------------------------------------
def _nachrangig():
    """Niedrigste Priorität, und nie auf dem ersten Kern (dort laufen auf dem Raspberry die Unterbrechungen der Soundkarte)"""
    for tun in (lambda: os.nice(19), lambda: os.sched_setscheduler(0, os.SCHED_IDLE, os.sched_param(0)),
                lambda: os.sched_setaffinity(0, {max(os.sched_getaffinity(0))})):
        try:
            tun()
        except (OSError, AttributeError, ValueError):
            pass


def arbeiten(a, aus):
    """Den Auftrag abarbeiten; aus(dict) bekommt jede Verbesserung"""
    import geschmack
    import modell as M
    import ueberraschung
    geschmack.EINFLUSS = bool(a.get("einfluss", True))
    if a.get("menge") in ueberraschung.CHANCE:
        ueberraschung.MENGE = a["menge"]
    if a.get("laenge"):
        import generator
        if a["laenge"] in generator.LIED_LAENGEN:
            generator.LIED_LAENGE = a["laenge"]
    alt = M._entpacken(a["alt"]) if a.get("alt") else None
    vater = alt if a.get("mehr") else None
    r, liste, fuehrt = random.Random(), [], None

    def melden(i):
        pt, p, w = liste[i]
        aus({"projekt": M._packen(p), "punkte": round(pt, 4), "werte": w, "von": len(liste), "stil": p.get("stil"), "art": p.get("art")})
    for _ in range(max(1, min(12, int(a.get("anzahl", ANZAHL))))):
        try:
            p = wuerfeln(a, alt, vater)
            w = noten(p)
        except Exception as ex:                            # ein misslungener Kandidat zählt nicht
            print("Kandidat gescheitert:", repr(ex), file=sys.stderr)
            continue
        liste.append([w["punkte"], p, w])
        if fuehrt is None or w["punkte"] > liste[fuehrt][0]:
            fuehrt = len(liste) - 1
            melden(fuehrt)
    if a.get("klang") and len(liste) > 1:
        for i in sorted(range(len(liste)), key=lambda i: -liste[i][0])[:3]:
            try:
                k = klang(dict(liste[i][1], extras=a.get("extras", "voll"), spielmethode=a.get("methode", "bogen"), zweitstimme=a.get("zweit", "drop")))
            except Exception as ex:
                print("Hineinhören gescheitert:", repr(ex), file=sys.stderr)
                break
            liste[i][2].update(k or {"klang": 0.6})
            liste[i][0] = (1 - KLANG_ANTEIL) * liste[i][0] + KLANG_ANTEIL * liste[i][2]["klang"]
        gehoert = [x for x in liste if "klang" in x[2]]
        if gehoert:
            liste[:] = gehoert
    if liste:
        melden(sieger(liste, r))
    aus({"fertig": True})


def rechnen(auftrag, melden, grenze_s=90.0, lebt=None):
    """Den Prozess starten und seine Meldungen weitergeben (läuft in einem Faden). lebt(): False = abbrechen. → die letzte Meldung"""
    p = subprocess.Popen([sys.executable, os.path.join(HIER, "auslese.py")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                         cwd=HIER, env=dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1"))
    ende = threading.Event()

    def waechter():
        t0 = time.monotonic()
        while not ende.wait(0.25):
            if time.monotonic() - t0 > grenze_s or (lebt is not None and not lebt()):
                p.kill()
                return
    threading.Thread(target=waechter, daemon=True, name="tm-auslese-wache").start()
    letzte = None
    try:
        p.stdin.write(json.dumps(auftrag))
        p.stdin.close()
        for zeile in p.stdout:
            try:
                d = json.loads(zeile)
            except ValueError:
                continue
            if d.get("projekt"):
                letzte = d
                melden(d)
    except OSError:
        pass
    finally:
        ende.set()
        try:
            p.wait(timeout=2)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
        p.stdout.close()
    return letzte


def auftrag(app, stil, art, grundton, skala, bpm, mehr=False, anzahl=ANZAHL):
    """Alles, was der Prozess wissen muss"""
    import geschmack
    import modell as M
    import ueberraschung
    e = app.e
    return {"stil": stil, "art": art, "grundton": grundton, "skala": skala, "bpm": bpm, "alt": M._packen(app.projekt), "mehr": bool(mehr), "anzahl": anzahl,
            "klang": stufe(app) == "klang", "einfluss": bool(geschmack.EINFLUSS), "menge": ueberraschung.MENGE, "laenge": e.get("lied_laenge", "lang"), "extras": e.get("extra_spuren", "voll"),
            "methode": e.get("melodie_boegen", "bogen"), "zweit": e.get("zweite_stimme", "drop")}


# ---------------------------------------------------------------------------------------------------------
# In der App: der Vorrat
# ---------------------------------------------------------------------------------------------------------
def stufe(app):
    s = app.e.get("probehoeren", "klang")
    return s if s in STUFEN else "klang"


def zustand(app):
    z = getattr(app, "auslese", None)
    if z is None:
        z = app.auslese = {"schluessel": None, "bestes": None, "laeuft": False, "seit": time.monotonic(), "fehler": 0, "aus": "", "aussetzer": None, "von": 0}
    return z


def _vorgabe(app):
    """Womit der nächste Wurf gerechnet würde → (stil, art, grundton, skala, bpm, handpan) oder None (festgehaltene Spuren: von Hand)"""
    import generator
    p = app.projekt
    if any(0 <= x < 8 for x in p.get("fest", [])):
        return None
    stil, art = app.stil(), app.art()
    hp = app.handpan_vorgabe(stil, art if art != "Gemischt" else "Klassisch")
    if hp:
        g, s = hp[0], hp[1]
    elif not app.e.get("tonart_wandert", True):
        g, s = p["grundton"], None
    else:
        g, s = generator.naechste_tonart(p["grundton"], p.get("skala", "Moll"), generator.skalen_fuer(stil, art if art != "Gemischt" else "Klassisch"))
    return stil, art, g, s, app.wurf_bpm_ziel(p), hp


def _schluessel(app):
    """Ändert sich etwas davon, passt der Vorrat nicht mehr"""
    p, e = app.projekt, app.e
    art = app.art()
    hp = app.handpan_vorgabe(app.stil(), art if art != "Gemischt" else "Klassisch")
    return (p.get("name"), p.get("saat"), p.get("grundton"), p.get("skala"), app.stil(), art, bool(e.get("tonart_wandert", True)), app.wurf_bpm_ziel(p),
            tuple(p.get("fest", [])), hp[:2] if hp else None, e.get("ueberraschungen"), e.get("lied_laenge"), e.get("wuerfel_bewertungen", True), stufe(app),
            getattr(app, "geschmack_geaendert", 0))


def erlaubt(app, z_ton=None):
    """Darf gerade im Hintergrund gerechnet werden? → "" oder der Grund, warum nicht"""
    z = zustand(app)
    if stufe(app) == "aus":
        return "aus"
    if app.auftritt_laeuft():
        return "ruht im Auftritts-Modus"
    if app.dauertest_laeuft():
        return "ruht im Dauertest"
    if z["fehler"] >= 3:
        return "geht auf diesem Gerät nicht"
    last, auss = app.ton_last()
    if z["aussetzer"] is None or auss < z["aussetzer"]:
        z["aussetzer"] = auss
    if z["laeuft"] and auss > z["aussetzer"]:
        z["aus"] = "aus bis zum Neustart (der Ton hatte einen Aussetzer)"
    if not z["laeuft"]:
        z["aussetzer"] = auss
    if z["aus"]:
        return z["aus"]
    return "wartet (hohe Last)" if last > LAST_MAX else ""


def takt(app):
    """Jedes Bild: Lohnt es sich, einen Vorrat zu rechnen? Blockiert nie."""
    import radio
    z = zustand(app)
    if z["laeuft"] or time.monotonic() - z["seit"] < RUHE_S or time.monotonic() < z.get("wieder", 0) or radio.an(app):
        return
    if getattr(app, "wue", None) or getattr(app, "ueb", None):
        z["seit"] = time.monotonic()
        return
    if erlaubt(app):
        return
    z["wieder"] = time.monotonic() + 1.0                    # (den Schlüssel höchstens einmal je Sekunde rechnen)
    s = _schluessel(app)
    if z["schluessel"] == s:
        return
    v = _vorgabe(app)
    if v is None:
        return
    stil, art, g, sk, bpm, hp = v
    a = auftrag(app, stil, art, g, sk, bpm)
    z.update(laeuft=True, schluessel=s, bestes=None, von=0)

    def melden(d):
        if z["schluessel"] == s:
            z.update(bestes=dict(d, grundton=g, skala=sk, vorgabe=hp), von=d["von"])

    def lauf():
        try:
            d = rechnen(a, melden, lebt=lambda: z["schluessel"] == s and not erlaubt(app).startswith("aus"))
            z["fehler"] = 0 if d or z["schluessel"] != s else z["fehler"] + 1
        except Exception as ex:
            print("Probehören:", repr(ex))
            z["fehler"] += 1
        finally:
            z["laeuft"] = False
    threading.Thread(target=lauf, daemon=True, name="tm-auslese").start()


def _fertig(d):
    import modell as M
    return {"projekt": M._entpacken(d["projekt"]), "stil": d["stil"], "art": d["art"], "grundton": d.get("grundton"), "skala": d.get("skala"),
            "vorgabe": d.get("vorgabe"), "punkte": d["punkte"], "von": d["von"]}


def nehmen(app, stil):
    """Der Sieger für diesen Wurf – oder None (nichts Passendes da: es wird gewürfelt wie immer)"""
    z = zustand(app)
    z["seit"] = time.monotonic()
    d, s = z["bestes"], z["schluessel"]
    z.update(bestes=None, schluessel=None)
    if not d or stufe(app) == "aus" or s != _schluessel(app) or d["stil"] != stil:
        return None
    try:
        return _fertig(d)
    except Exception as ex:
        print("Probehören:", repr(ex))
        return None


def text(app):
    """Eine Zeile fürs Menü und die Wurfkarte"""
    z, w = zustand(app), None
    if stufe(app) == "aus":
        return STUFEN_TEXT["aus"]
    w = erlaubt(app)
    if w and not z["bestes"]:
        return w
    return STUFEN_TEXT[stufe(app)] + (f" · der nächste steht bereit (bester von {z['von']})" if z["bestes"] else " · hört gerade" if z["laeuft"] else "")


def mehr_davon(app):
    """Einen verwandten Track holen: im Hintergrund entstehen drei Geschwister, das beste spielt (ein paar Sekunden, die Musik läuft weiter)"""
    z = zustand(app)
    if z.get("mehr"):
        return app.melde("Verwandter Track entsteht schon …", 1.5)
    p = app.projekt
    a = auftrag(app, p.get("stil"), p.get("art"), p.get("grundton"), p.get("skala"), float(p["g"]["bpm"]), mehr=True, anzahl=3)
    a["klang"] = False
    z.update(mehr=True, schluessel=None, bestes=None, seit=time.monotonic() + 30.0)
    marke = (p.get("name"), p.get("saat"))
    app.melde("Mehr davon: ein verwandter Track entsteht …", 4)

    def lauf():
        d = None
        try:
            d = rechnen(a, lambda d_: None, grenze_s=40.0)
        except Exception as ex:
            print("Mehr davon:", repr(ex))
        z["mehr"] = False
        z["mehr_fertig"] = (marke, d)
    threading.Thread(target=lauf, daemon=True, name="tm-mehr").start()


def mehr_abholen(app):
    """In der Bildschleife: Ist der verwandte Track da? Dann hinüberblenden."""
    z = zustand(app)
    x = z.pop("mehr_fertig", None)
    if not x:
        return
    marke, d = x
    if marke != (app.projekt.get("name"), app.projekt.get("saat")):
        return                                             # inzwischen läuft etwas anderes
    p = None
    try:
        p = _fertig(d) if d else {"projekt": geschwister(app.projekt), "stil": app.projekt.get("stil"), "art": app.projekt.get("art"),
                                  "grundton": app.projekt.get("grundton"), "skala": app.projekt.get("skala")}
        app.wuerfeln(p["stil"], fertig=p)
        app.melde("Verwandt: " + str(app.projekt.get("erbe", "")), 5)
    except Exception as ex:
        print("Mehr davon:", repr(ex))
        app.melde("Das hat nicht geklappt – der Track läuft weiter", 3)


if __name__ == "__main__":
    _nachrangig()
    _echt = os.fdopen(os.dup(1), "w")
    os.dup2(2, 1)                                          # (Meldungen der Module gehören nicht in die Antwort)

    def _aus(d):
        _echt.write(json.dumps(d, ensure_ascii=False) + "\n")
        _echt.flush()
    arbeiten(json.load(sys.stdin), _aus)
