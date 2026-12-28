#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tekk-Maschine – Groovebox für den Zynthian: 8 Spuren, Schritt-Raster, eigene Klänge, Würfel für ganze Tracks,
Effekte zum Festhalten, MIDI-Clock als Master oder Slave. Läuft allein im Vollbild (wie Bard Hero).

Fünf Ansichten – jede hat eine Taste, nichts ist verschachtelt:
  PAD Raster · CTRL Klang · MIXER Mischer · ZS3 Spielen (nochmal: Lied)        MENU = Menü (Projekt, Programme, Einstellungen)
  PLAY/STOP/REC · F1 Fill · F2 Aufbau · F3 Stotter · F4 Break (festhalten) · TEMPO tippen · Pfeile + SEL im Raster
Die vier Drehregler stehen rechts im Bild und zeigen immer, was sie gerade tun (drücken = Zweitfunktion).
"""
import collections
import faulthandler
import json
import math
import os
import shutil
import socket
import struct
import subprocess
import sys
import threading
import random
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame  # noqa: E402

import aktualisieren as akt  # noqa: E402
import gemeinsam as GM  # noqa: E402
import zg  # noqa: E402
import bericht  # noqa: E402
import bild as B  # noqa: E402
import charakter  # noqa: E402
import bassbogen  # noqa: E402
import textur  # noqa: E402
import extra  # noqa: E402
import effekte  # noqa: E402
import komposition  # noqa: E402
import auslese  # noqa: E402
import verlauf  # noqa: E402
import eingang  # noqa: E402
import fern  # noqa: E402
import generator  # noqa: E402
import gehoer  # noqa: E402
import gedaechtnis  # noqa: E402
import geschmack  # noqa: E402
import lieblinge  # noqa: E402
import mastering  # noqa: E402
import mitschrift  # noqa: E402
import mitspiel  # noqa: E402
import ueberraschung  # noqa: E402
import klang  # noqa: E402
import numpy as np  # noqa: E402
import mikro  # noqa: E402
import schnitt  # noqa: E402
import pads  # noqa: E402
import pack  # noqa: E402
import radio  # noqa: E402
import modell as M  # noqa: E402
import netzwahl  # noqa: E402
import bluetoothwahl  # noqa: E402
import presets as PR  # noqa: E402
import regie  # noqa: E402

# Module, die erst später gebraucht werden (Ruhebild, Update-Gans), lädt ein Hintergrund-Faden gleich beim Start:
# Ein „import“ im Hauptfaden liest von der SD-Karte – ist die gerade langsam (Update eines anderen Programms schreibt,
# 04.12.: 27 s für eine kleine Datei), stünde die Oberfläche, und der Wächter startet sie neu.
VORLADEN = ("ruhebild", "gans", "waldtiere", "wave")
VORGELADEN = threading.Event()
VORLADEN_LAEUFT = threading.Event()


def vorladen():
    import importlib
    VORLADEN_LAEUFT.set()
    for name in VORLADEN:
        try:
            importlib.import_module(name)
        except Exception as e:                                      # dann eben später – mit einer Meldung
            print(f"Vorladen {name}: {e}", flush=True)
    VORGELADEN.set()
    VORLADEN_LAEUFT.clear()


def modul_fertig(name):
    """Ist das Modul fertig geladen (nicht gerade mitten im Laden durch den Vorlade-Faden)? Dann kostet „import“ nichts."""
    m = sys.modules.get(name)
    return m is not None and not getattr(getattr(m, "__spec__", None), "_initializing", False)
import steuerung as ST  # noqa: E402
import stick  # noqa: E402
import wechsel  # noqa: E402
from bild import S  # noqa: E402

DATEN = os.environ.get("TM_DATEN", "/zynthian/zynthian-my-data/tekkmaschine")
UI_SOCK = os.environ.get("TM_UI_SOCK", "/tmp/tekk-ui.sock")
TON_SOCK = os.environ.get("TM_TON_SOCK", "/tmp/tekk-ton.sock")
TASTEN_SOCK = os.environ.get("TM_TASTEN_SOCK", "/tmp/tekk-tasten.sock")
BEFEHL = "/usr/local/bin/tekk-maschine"
HAENGER = os.path.join(DATEN, "haenger.log")
EINST = os.path.join(DATEN, "einstellungen.json")
AKTUELL = os.path.join(DATEN, "aktuell.json")
SETLISTE = os.path.join(DATEN, "setliste.json")
PROJEKTE = os.path.join(DATEN, "projekte")
PROGRAMME = [("Mischpult (ZynSimple)", [BEFEHL, "zynthian"], None),
             ("DJ-Pult", ["/usr/local/bin/zynsimple-dj", "dj"], "/usr/local/bin/zynsimple-dj"),
             ("Barden Beats", ["/usr/local/bin/imres-modus", "imres"], "/usr/local/bin/imres-modus"),
             ("Bard Hero", ["/usr/local/bin/bard-hero", "start"], "/usr/local/bin/bard-hero")]
STANDARD = {"clock": "intern", "clock_senden": True, "noten_senden": False, "midi_kanal": 0, "metronom": False,
            "ein_monitor": True, "eingang_an": None, "eingang_laut": 1.0, "ein_aus": [], "aus_aus": [], "ausgabe": "auto", "update_check": True,
            "update_kanal": "stabil", "stotter": 0, "lied": False, "folgen": True, "led_hell": 1.0, "autofill": 0, "karte_immer": False, "stil": "", "wuerfel_ueb": True, "art": "Gemischt", "ueb_art": "", "daumen": True, "regler_wahl": {}, "lagen": True, "tonart_folgt": False, "tonart_handpan": "aus", "tonart_laufend": False, "wuerfel_bewertungen": True, "ueberraschungen": "selten", "midi_stumm": True, "midi_thru": True, "thru_rein": 0, "thru_raus": 0, "midi_v2": False, "tonart_wandert": True, "druck_echo": True, "bewertungen_senden": True, "akzente": True, "pad_bank": "Stimmen", "pad_laut": 1.0, "pad_echo": 0.3, "pad_hall": 0.25, "pad_stimmen": True, "mikro_art": "zerteilt", "mikro_gain_db": 0, "aufnahme_quelle": "mikro", "in_tune_zuletzt": 0.6, "usb_an": True, "usb_aus": [], "usb_pegel": 80, "usb_nur": False, "wurf_echo": 1.0, "wurf_hall": 1.0, "hilfsanzeige": "aus", "ruhebild": 45, "party_musik": True, "gans_joint": True,
            "var_tippen": "sofort", "var_wechsel": "takt", "var_ausserhalb": "einbauen",
            "fills": "normal", "fill_groesse": "gemischt", "uebergaenge": "normal", "entwicklung": "sanft", "effekte": "normal", "signatur": "an", "b_teil": "an", "motiv_fills": "an", "probehoeren": "klang", "verlauf": "an", "lied_laenge": "lang",
            "melodie_boegen": "bogen", "zweite_stimme": "drop", "extra_spuren": "voll", "extra_db": 0,
            # Radio (ab 1.66): Sender, Abstand, wann gewechselt wird, Tonart/Tempo halten, nur gut Bewertetes
            "radio_sender": "alles", "radio_min": 5, "radio_wann": "teil", "radio_tonart": True,
            "radio_tempo": "halten", "radio_nur_gut": False, "radio_eigene": [],
            # Fernbedienung am Handy (ab 1.99): "pin" · "frei" (jeder im selben WLAN) · "aus"; die PIN würfelt fern.py beim ersten Start
            "fern_zugang": "pin", "fern_pin": ""}        # (ab 1.44: Spielmethode der Melodie und zweite Stimme für neue Würfe)
# Auftritts-Modus (ein Schalter fürs ganze Gerät): solange die Datei da ist – keine Update-Suche, keine Updates, nichts im Hintergrund.
AUFTRITT_DATEI = os.environ.get("ZS_AUFTRITT", "/zynthian/zynthian-my-data/auftritt-modus")
# Dauertest (das Gerät probt allein und drückt wahllos Tasten): die Marke wird alle 10 s erneuert und zählt 90 s.
DAUERTEST_MARKE = os.environ.get("ZS_DT_MARKE", "/run/zynsimple-dauertest.laeuft")
DAUERTEST_STOPP = os.environ.get("ZS_DT_STOPP", "/run/zynsimple-dauertest.stopp")
_dt = [0.0, False]


def auftritt_an():
    """Auftritts-Modus fürs ganze Gerät – über die gemeinsame Bibliothek (kennt auch einen eben umgeschalteten Stand),
    sonst wie bisher: die Datei ist da."""
    if zg.da:
        try:
            return zg.auftritt.an()
        except Exception:
            pass
    return os.path.exists(AUFTRITT_DATEI)


def updates_gesperrt():
    """→ (gesperrt, Grund): Auftritts-Modus oder „Updates für heute sperren“ (gemeinsame Bibliothek)"""
    if zg.da:
        try:
            return zg.auftritt.updates_gesperrt()
        except Exception:
            pass
    return (True, "Auftritts-Modus") if auftritt_an() else (False, "")


def dauertest_laeuft():
    """Höchstens zweimal je Sekunde nachsehen – gefragt wird bei jedem Tastendruck."""
    jetzt = time.monotonic()
    if jetzt - _dt[0] > 0.5:
        _dt[0] = jetzt
        if zg.da:
            try:
                _dt[1] = zg.auftritt.dauertest_laeuft()
                return _dt[1]
            except Exception:
                pass
        try:
            _dt[1] = time.time() - os.path.getmtime(DAUERTEST_MARKE) < 90
        except OSError:
            _dt[1] = False
    return _dt[1]


def version():
    try:
        with open(os.path.join(HIER, "VERSION"), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return "?"


START_MARKE = os.path.join(DATEN, "start-versuche")       # zählt Starts, die nicht bis zu einem ruhigen Lauf kamen
NOTSTART_AB = 2                                            # so viele missglückte Starts hintereinander, dann der Notstart


def notstart_pruefen():
    """Stürzt die Oberfläche zweimal hintereinander gleich nach dem Start ab, liegt es fast immer an einer gespeicherten Datei
    (Einstellungen, letzter Stand), die diese Version nicht verträgt – dann käme man ohne Rechner nie wieder hinein: jeder
    Start endet im Mischpult. Der dritte Start legt beide Dateien beiseite (….beschaedigt.json, nichts wird gelöscht) und
    beginnt mit den Grundeinstellungen. Die Marke verschwindet, sobald die Oberfläche einige Sekunden ruhig lief.
    → Hinweis für den Bildschirm oder None"""
    try:
        with open(START_MARKE, encoding="utf-8") as f:
            n = int(f.read().strip() or 0)
    except (OSError, ValueError):
        n = 0
    hinweis = None
    if n >= NOTSTART_AB:
        weg = []
        for pfad in (EINST, AKTUELL):
            try:
                os.replace(pfad, pfad[:-5] + ".beschaedigt.json")
                weg.append(os.path.basename(pfad))
            except OSError:
                pass
        n = 0
        if weg:
            protokoll(f"Notstart: die Oberfläche kam {NOTSTART_AB}-mal nicht hoch – {' und '.join(weg)} beiseitegelegt (….beschaedigt.json), Start mit Grundeinstellungen")
            hinweis = "Notstart: die Tekk-Maschine kam nicht hoch – Einstellungen und letzter Stand sind beiseitegelegt, es geht mit den Grundwerten weiter"
    try:
        os.makedirs(DATEN, exist_ok=True)
        with open(START_MARKE, "w", encoding="utf-8") as f:
            f.write(str(n + 1))
    except OSError:
        pass
    return hinweis


def start_geglueckt():
    """die Oberfläche läuft: die Marke kann weg (eigener Faden – nichts an der Karte hält die Oberfläche auf)"""
    def weg():
        try:
            os.remove(START_MARKE)
        except OSError:
            pass
    threading.Thread(target=weg, daemon=True, name="tm-startmarke").start()


def midi_umstellen(e):
    """Einmalig (1.04): ältere Einstellungen auf den sicheren MIDI-Stand bringen. Auf der Bühne spielte die Handpan wahllos und
    laut die gewählte Spur. Jetzt: gespielte Noten nur mithören, keine Noten der
    Maschine nach außen. Danach gilt, was eingestellt wird. → True, wenn umgestellt wurde (dann speichern)."""
    if e.get("midi_v2"):
        return False
    e["noten_senden"] = False
    e["midi_stumm"] = True
    e["midi_v2"] = True
    return True


def tonart_umstellen(e):
    """Einmalig (1.31): der alte Schalter „Tonart folgt von selbst“ wird zur Wahl „Tonart folgt der Handpan: aus / vorschlagen /
    automatisch“. War er an, gilt „automatisch“ samt „auch laufenden Track anpassen“ – so ändert das Update nichts. → True, wenn umgestellt"""
    if not e.get("tonart_folgt"):
        return False
    e["tonart_folgt"] = False
    e["tonart_handpan"], e["tonart_laufend"] = "automatisch", True
    return True


def json_laden(pfad, standard):
    """Gespeicherte Werte über die Voreinstellungen legen. Fehlt ein Schlüssel (ältere Datei), gilt die Voreinstellung;
    hat ein Wert einen falschen Typ (kaputte oder von Hand bearbeitete Datei), ebenso – sonst stürzt später das Menü."""
    e = json.loads(json.dumps(standard))
    try:
        with open(pfad, encoding="utf-8") as f:
            neu = json.load(f)
    except (OSError, ValueError):
        return e
    if not isinstance(neu, dict):
        return e
    for k, v in neu.items():
        if k in standard and not _typ_passt(standard[k], v):
            continue
        if isinstance(v, float) and not (v == v and abs(v) < 1e12):     # NaN/unendlich stehen nie zu Recht in der Datei
            continue
        if k in standard and isinstance(standard[k], int) and not isinstance(standard[k], bool) and isinstance(v, float):
            if v != int(v):                                # Zähler und Nummern (Stotter-Art, Kanal …) sind ganze Zahlen: 3.7 wäre später ein Absturz
                continue
            v = int(v)
        e[k] = v
    return e


def _typ_passt(vor, v):
    if isinstance(vor, bool):
        return isinstance(v, (bool, int))
    if isinstance(vor, (int, float)):
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    if vor is None:
        return True
    return isinstance(v, type(vor))


# ---- Schreiben auf die SD-Karte: NIE im Faden der Oberfläche ----
# Eine SD-Karte kann beim Schreiben sekunden- bis minutenlang stehen (vor allem kurz nach einem Update, wenn noch
# 90 MB Klänge auf die Karte wandern). Deshalb landet alles, was regelmäßig gespeichert wird (Zwischenstand des
# Tracks, Einstellungen), in dieser Schlange; ein eigener Faden schreibt es weg. Je Datei zählt nur der neueste Stand.
_schreib = {}                     # pfad → (text, sync)
_schreib_da = threading.Event()
_schreib_sperre = threading.Lock()
_schreib_ruhe = threading.Event()
_schreib_ruhe.set()
schreib_stand = {"laengste": 0.0, "fehler": ""}


SYNC_ABSTAND = float(os.environ.get("TM_SYNC_ABSTAND", "30"))   # fsync je Datei höchstens so oft (Sekunden)
_sync_letzt = {}                  # pfad → Zeit des letzten fsync


def _leise_schreiben():
    """Dieser Faden schreibt mit der niedrigsten Platten-Priorität (best-effort 7, wie „ionice -c2 -n7“) – seine
    Schreibstaus sollen nichts anderes auf der Karte aufhalten. Klappt das nicht (kein Linux), egal."""
    try:
        import ctypes
        import platform
        nr = {"aarch64": 30, "armv7l": 314, "armv6l": 314, "x86_64": 251}.get(platform.machine())
        if nr:
            ctypes.CDLL(None, use_errno=True).syscall(nr, 1, threading.get_native_id(), (2 << 13) | 7)
    except Exception:
        pass


def _schreiber():
    _leise_schreiben()
    while True:
        _schreib_da.wait()
        with _schreib_sperre:
            if not _schreib:
                _schreib_da.clear()
                _schreib_ruhe.set()
                continue
            pfad, (text, sync) = next(iter(_schreib.items()))
            del _schreib[pfad]
        t0 = time.monotonic()
        try:
            os.makedirs(os.path.dirname(pfad), exist_ok=True)
            with open(pfad + ".neu", "w", encoding="utf-8") as f:
                f.write(text)
                # fsync wartet, bis die Karte alles hat – auf einer vollen SD-Karte 2–6 s, und es zieht die ganze
                # Schreib-Warteschlange mit. Der Zwischenstand ändert sich beim Spielen alle paar Sekunden: höchstens alle
                # SYNC_ABSTAND Sekunden erzwingen; dazwischen bringt ihn der Kernel ohnehin binnen ~30 s auf die Karte
                # (und os.replace sorgt auf ext4 dafür, dass nie eine halbe Datei liegt).
                if sync and time.monotonic() - _sync_letzt.get(pfad, -1e9) >= SYNC_ABSTAND:
                    f.flush()
                    os.fsync(f.fileno())
                    _sync_letzt[pfad] = time.monotonic()
            os.replace(pfad + ".neu", pfad)
        except OSError as e:
            schreib_stand["fehler"] = str(e)
            schreib_stand["neu"] = ("die Karte ist voll" if e.errno == 28 else str(e)[:60], os.path.basename(pfad))   # (die Oberfläche sagt es, siehe schritt_zeit)
            print("Speichern ging nicht:", e, file=sys.stderr)
        d = time.monotonic() - t0
        if d > schreib_stand["laengste"]:
            schreib_stand["laengste"] = d
        if d > 2.0:
            protokoll(f"Speichern auf die Karte dauerte {d:.1f} s ({os.path.basename(pfad)}) – die Oberfläche lief weiter")


def spaeter_schreiben(pfad, text, sync=False):
    with _schreib_sperre:
        _schreib[pfad] = (text, sync)
        _schreib_ruhe.clear()
        _schreib_da.set()
    if not getattr(spaeter_schreiben, "faden", None):
        spaeter_schreiben.faden = threading.Thread(target=_schreiber, daemon=True)
        spaeter_schreiben.faden.start()


def schreiben_abwarten(sek=5.0):
    """Vor dem Beenden / vor einem Programmwechsel: warten, bis alles auf der Karte ist (höchstens sek)."""
    return _schreib_ruhe.wait(sek)


def json_speichern(pfad, daten):
    try:
        spaeter_schreiben(pfad, json.dumps(daten, ensure_ascii=False, indent=1))
    except (TypeError, ValueError) as e:
        print("Speichern ging nicht:", e, file=sys.stderr)


def python_mit(*module):
    for py in ("/usr/bin/python3", "/zynthian/venv/bin/python3", sys.executable):
        if os.path.exists(py) and subprocess.call([py, "-c", "import " + ",".join(module)],
                                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0:
            return py
    return sys.executable


def losgeloest(cmd):
    """Außerhalb unseres Dienstes starten – das andere Programm beendet uns."""
    if shutil.which("systemd-run"):
        cmd = ["systemd-run", "--quiet", "--collect", "--no-block"] + cmd
    try:
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return True
    except OSError:
        return False


def protokoll(text):
    """Eine Zeile ins Ton-Protokoll (dieselbe Datei, in die die Ton-Maschine schreibt)."""
    try:
        with open(os.path.join(DATEN, "ton.log"), "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {text}\n")
    except OSError:
        pass


def protokoll_text(zeilen=60):
    raus = [f"Tekk-Maschine {version()}"]
    for name in ("ton.log", "haenger.log"):
        try:
            with open(os.path.join(DATEN, name), encoding="utf-8", errors="replace") as f:
                raus += [f"--- {name} ---"] + [z.rstrip() for z in f.readlines()[-zeilen:]]
        except OSError:
            raus.append(f"--- {name}: leer ---")
    return "\n".join(raus)


GAIN_MIN, GAIN_MAX = -12, 30                    # Mikro-Gain in dB


def gain_db(v):
    """Einstellung → Mikro-Gain in dB, ganzzahlig, −12 … +30; Unsinn → 0"""
    try:
        v = int(round(float(v)))
    except (TypeError, ValueError, OverflowError):
        return 0
    return max(GAIN_MIN, min(GAIN_MAX, v))


def gain_faktor(v):
    """dB → Faktor für den Kern (0 dB = 1, +6 dB ≈ 2, +30 dB ≈ 31,6)"""
    return round(10 ** (gain_db(v) / 20.0), 5)


def pegel_db(spitze):
    """Spitze (0–1, linear) → dBFS für die Anzeige; Stille → −60"""
    try:
        spitze = float(spitze)
    except (TypeError, ValueError):
        return -60.0
    return max(-60.0, 20 * math.log10(spitze)) if spitze > 1e-3 else -60.0


def kanal_zahl(v):
    """Einstellung → MIDI-Kanal 0–16 (0 = alle / wie gekommen); Unsinn in der Datei → 0"""
    try:
        v = int(v)
    except (TypeError, ValueError):
        return 0
    return v if 0 <= v <= 16 else 0


def kanal_text(v, null):
    v = kanal_zahl(v)
    return null if not v else f"Kanal {v}"


# ---- Das Menü in acht Kacheln (ab 1.74) -----------------------------------------------------------------------------
# Vorher war das Menü eine einzige Liste mit sechzehn Überschriften und über hundert Zeilen – richtig zu finden war darin
# nichts mehr. Jetzt öffnet MENU eine Seite mit acht Kacheln; eine Kachel zeigt die kurze Liste ihrer Kategorie, BACK führt
# zurück zu den Kacheln, BACK noch einmal schließt. Genau eine Ebene tief, kein Menü-Labyrinth.
#
# (Schlüssel, Name auf der Kachel, Symbol aus bild.symbol)
MENUE_KATEGORIEN = [
    ("projekt", "Projekt", "ordner"),
    ("lied", "Lied", "note"),
    ("klang", "Klang", "regler"),
    ("mitspielen", "Mitspielen", "hand"),
    ("takt", "Takt & MIDI", "metronom"),
    ("buehne", "Bühne", "buehne"),
    ("programme", "Programme", "tausch"),
    ("geraet", "Gerät", "zahnrad"),
]

# Welche Überschrift gehört in welche Kachel (Anfang der Überschrift genügt). Kommt eine neue Überschrift dazu, muss sie
# hier eingetragen werden – tests/menue_test.py besteht darauf.
MENUE_ZUORDNUNG = (
    ("Projekt", "projekt"),
    ("Radio", "lied"),
    ("Mastering", "lied"),
    ("Klingt wie ein fertiges Lied", "lied"),
    ("Klang – der Feinschliff", "klang"),
    ("USB-Mikro", "mitspielen"),
    ("Wiedergabe", "lied"),
    ("Melodie", "lied"),
    ("Pads und Effekt", "klang"),
    ("Mikro auf die Pads", "klang"),
    ("Eingang (Handpan)", "mitspielen"),
    ("Mikrofon am Eingang", "mitspielen"),
    ("Mitspielen", "mitspielen"),
    ("Takt und MIDI", "takt"),
    ("Bühne", "buehne"),
    ("Anzeige", "buehne"),
    ("Andere Programme", "programme"),
    ("Update", "geraet"),
    ("Gerät", "geraet"),
)


def menue_kategorie_von(ueberschrift):
    """→ Schlüssel der Kachel, in die eine Überschrift gehört (None, wenn sie noch niemandem zugeordnet ist)."""
    for anfang, kat in MENUE_ZUORDNUNG:
        if (ueberschrift or "").startswith(anfang):
            return kat
    return None


def menue_nach_kategorie(zeilen):
    """Die lange Menüliste auf die Kacheln verteilen: jede Zeile gehört zu der Überschrift über ihr.
    → {Kachel: [Zeilen …]} – die Überschriften bleiben erhalten, damit die kurzen Listen ihre Gliederung behalten."""
    nach, kat = {}, None
    for z in zeilen:
        if z.get("kopf"):
            kat = menue_kategorie_von(z.get("text", "")) or "geraet"
        if kat is None:
            kat = "geraet"                                       # vor der ersten Überschrift steht nur „Auftritts-Modus ist an“
        nach.setdefault(kat, []).append(z)
    return nach


class MenueListe(B.Liste):
    """Eine Menü-Liste mit dem Eingangs-Streifen darüber: Was die Handpan am Eingang macht, steht in jeder Kategorie da.

    Antippen des Streifens schaltet den Eingang an und aus – das ist live der am häufigsten gebrauchte Griff."""

    KOPF_H = 46

    def kopf_malen(self, s, rect):
        app = self.app
        B.kasten(s, B.KARTE2, rect, 7)
        an = False
        try:
            an = bool(eingang.an(app))
            txt = "Eingang (Handpan): " + eingang.text(app)
        except Exception as fehler:                              # nie das Menü aufhalten
            txt = f"Eingang: (nicht lesbar: {fehler!r})"
        B.text(s, txt, 15, (rect.x + B.S(12), rect.centery), B.GOLD2 if an else B.TX2, "links", max_b=rect.w * 0.6)
        try:
            db = pegel_db(app.pegel_spitze)
        except Exception:
            db = -60.0
        balken = pygame.Rect(rect.right - B.S(180), rect.centery - B.S(6), B.S(168), B.S(12))
        B.kasten(s, B.BG, balken, 4)
        anteil = (db + 60.0) / 60.0
        if an and anteil > 0:
            B.kasten(s, B.ROT if db > -3 else (B.GELB if db > -12 else B.GRUEN),
                     pygame.Rect(balken.x, balken.y, int(balken.w * min(1.0, anteil)), balken.h), 4)
        app.zonen.neu(rect, tipp=lambda p: eingang.schalten(app))


class MenueKacheln(MenueListe):
    """Die Kachelseite: acht Kategorien in zwei Reihen zu vier. Pfeile und Regler 1 wählen, SEL oder Antippen öffnet."""

    H = 170
    karten_art = "kacheln"

    def __init__(self, app, titel, zeilen):
        super().__init__(app, titel, zeilen, spalten=4)
        zuletzt = getattr(app, "menue_zuletzt", None)            # dort weitermachen, wo man zuletzt war
        if zuletzt:
            for i, z in enumerate(zeilen):
                if z.get("kat") == zuletzt:
                    self.wahl = i
                    break


class Ton:
    """Verbindung zur Ton-Maschine (maschine.py, eigener Prozess).

    Nichts hier darf die Oberfläche je anhalten: Befehle gehen über einen nicht blockierenden Socket; ist die
    Maschine gerade beschäftigt, warten sie in einer Schlange und gehen mit dem nächsten Bild raus."""

    PID_DATEI = os.environ.get("TM_TON_PID", "/tmp/tekk-ton.pid")
    python = None

    def __init__(self):
        from maschine import ZUSTAND, ZUSTAND_DATEI
        self.ZUSTAND, self.datei = ZUSTAND, ZUSTAND_DATEI
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.sock.setblocking(False)
        self.wartend = collections.deque(maxlen=6000)
        self.proc = None
        self.fremd_pid = None             # übernommene Maschine (nach einem Neustart der Oberfläche läuft der Ton weiter)
        self.fd = None
        self.z = None
        self.zaehler = -1
        self.bereit = False
        self.neu = False                  # frisch gestartet → Projekt (nochmal) schicken
        self.neu_geladen = True           # … und die Klänge neu laden
        self.still_seit = time.monotonic()
        self.verworfen = 0
        if not self.uebernehmen():
            self.starten()

    def _zustand_roh(self):
        try:
            if self.fd is None:
                self.fd = os.open(self.datei, os.O_RDONLY)
            d = os.pread(self.fd, self.ZUSTAND.size, 0)
            return self.ZUSTAND.unpack(d) if len(d) == self.ZUSTAND.size else None
        except (OSError, struct.error):
            self.zu()
            return None

    def zu(self):
        if self.fd is not None:
            try:
                os.close(self.fd)
            except OSError:
                pass
            self.fd = None

    def uebernehmen(self):
        """Läuft schon eine Ton-Maschine (weil nur die Oberfläche neu gestartet wurde)? Dann weiterbenutzen."""
        if os.environ.get("TM_TON_EXTERN"):
            return True
        try:
            with open(self.PID_DATEI) as f:
                pid = int(f.read().strip())
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                if b"maschine.py" not in f.read():
                    return False
        except (OSError, ValueError):
            return False
        a = self._zustand_roh()
        time.sleep(0.15)
        b = self._zustand_roh()
        if a and b and b[64] != a[64] and os.path.exists(TON_SOCK):
            self.fremd_pid = pid
            return True
        try:
            os.kill(pid, 9)                               # hängt oder ist halb tot: weg damit
        except OSError:
            pass
        self.zu()
        return False

    starts = 0

    def starten(self):
        self.starts += 1
        self.bereit = False
        self.fremd_pid = None
        self.still_seit = time.monotonic()
        self.wartend.clear()
        self.zu()
        if os.environ.get("TM_TON_EXTERN"):
            return
        try:
            os.remove(self.datei)
        except OSError:
            pass
        try:
            Ton.python = Ton.python or python_mit("numpy", "jack")
            aus = None
            try:                                               # was die Ton-Maschine und die JACK-Bibliothek melden, kommt in den Fehlerbericht
                pf = bericht.ausgabe_datei(DATEN)               # im Arbeitsspeicher – auf der SD-Karte könnte das Schreiben den Ton aufhalten
                if os.path.exists(pf) and os.path.getsize(pf) > 150000:
                    os.replace(pf, pf + ".alt")
                aus = open(pf, "ab")
                aus.write(f"\n===== Start {time.strftime('%Y-%m-%d %H:%M:%S')} =====\n".encode())
                aus.flush()
            except OSError:
                aus = None
            self.proc = subprocess.Popen([Ton.python, os.path.join(HIER, "maschine.py")], stderr=aus)
            if aus:
                aus.close()
        except OSError as e:
            print("Ton-Maschine startet nicht:", e, file=sys.stderr)

    def cmd(self, **k):
        self.wartend.append(json.dumps(k).encode("utf-8"))
        self.schicken()

    def schicken(self):
        """So viel aus der Schlange senden, wie die Maschine gerade annimmt – ohne zu warten."""
        w = self.wartend
        while w:
            try:
                self.sock.sendto(w[0], TON_SOCK)
            except (BlockingIOError, InterruptedError):
                return                                    # Maschine beschäftigt: beim nächsten Bild weiter
            except OSError:
                self.verworfen += 1                       # Maschine (noch) nicht da: verwerfen – nach ihrem Start kommt alles neu
            except IndexError:
                return                                    # inzwischen geleert (Neustart der Ton-Maschine)
            try:
                w.popleft()
            except IndexError:
                return

    def lesen(self):
        self.schicken()
        z = self._zustand_roh()
        if z is not None:
            if z[64] != self.zaehler:
                if not self.bereit and z[64] > 0 and os.path.exists(TON_SOCK):
                    self.bereit = self.neu = self.neu_geladen = True
                self.zaehler = z[64]
                self.still_seit = time.monotonic()
            self.z = z
        # abgestürzt oder hängt? neu starten
        if not os.environ.get("TM_TON_EXTERN"):
            if self.proc is not None:
                tot = self.proc.poll() is not None
            else:
                tot = self.fremd_pid is None or not os.path.exists(f"/proc/{self.fremd_pid}")
            if tot or (time.monotonic() - self.still_seit > (4.0 if self.bereit else 25.0)):
                self.spielte = bool(self.z and self.z[0] > 0.5) or getattr(self, "spielte", False)
                protokoll(f"Oberfläche: Ton-Maschine {'ist beendet' if tot else 'antwortet seit 4 s nicht'} – wird neu gestartet (Start Nr. {self.starts + 1})")
                if self.bereit:                                # (nicht beim allerersten Start und nicht in der Startphase)
                    try:                                       # Momentaufnahme, solange die hängende Maschine noch lebt
                        self.lage = getattr(self, "lage", "") + "\n--- im Augenblick des Stillstands ---\n" + bericht.geraet_kurz()
                    except Exception:
                        pass
                    bericht.anlegen_spaeter(DATEN, "ton-neustart", f"Die Ton-Maschine {'ist beendet' if tot else 'antwortet seit 4 s nicht'} und wird neu gestartet. "
                                            f"Rückgabewert: {self.proc.poll() if self.proc else '–'} · spielte: {self.spielte}", version(), getattr(self, "lage", ""))
                self.z = None
                self.beenden_hart()
                self.starten()
        return self.z

    def beenden_hart(self):
        try:
            import signal
            pid = self.proc.pid if self.proc is not None else self.fremd_pid
            if pid and (self.proc is None or self.proc.poll() is None):
                os.kill(pid, signal.SIGUSR1)                    # erst aufschreiben lassen, wo sie hängt (ton-haenger.log) …
                time.sleep(0.25)
        except (OSError, AttributeError):
            pass
        try:
            if self.proc is not None:
                self.proc.kill()
                self.proc.wait(timeout=2)
            elif self.fremd_pid:
                os.kill(self.fremd_pid, 9)
        except (OSError, subprocess.TimeoutExpired):
            pass
        self.proc = None

    def ende(self):
        self.cmd(c="ende")
        t0 = time.monotonic()
        while self.wartend and time.monotonic() - t0 < 0.5:
            time.sleep(0.02)
            self.schicken()
        if self.proc is not None:
            try:
                self.proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        elif self.fremd_pid:
            for _ in range(20):
                if not os.path.exists(f"/proc/{self.fremd_pid}"):
                    break
                time.sleep(0.1)
            else:
                self.beenden_hart()
        self.zu()


class App:
    def __init__(self):
        os.makedirs(PROJEKTE, exist_ok=True)
        erster_start = not os.path.exists(EINST)
        self.e = json_laden(EINST, STANDARD)
        if tonart_umstellen(self.e) | midi_umstellen(self.e):
            json_speichern(EINST, self.e)
        pygame.init()
        pygame.mouse.set_visible(bool(os.environ.get("TM_FENSTER")))
        self.bild_neu()
        self.uhr = pygame.time.Clock()
        self.zonen = B.Zonen()
        self.liste = None
        self.hilfe = False
        self.ansicht = "raster"
        self.spur = 0
        self.cur = 0
        self.seite = 0
        self.kseite = 0
        self.vorgabe = M.schritt()
        self.festhalten = None             # Raster: festgehaltene Variation (wird bearbeitet, während woanders gespielt wird) – None = folgt dem Takt
        self.bearbeiten = False            # ✎ Halten (ab 1.27): die bearbeitete Variation wiederholt sich, Kette/Regie/Auto-Fill ruhen
        self.bearbeiten_kette = -1         # wo die Lied-Kette stand, als ✎ Halten anging
        self.kopie = None                  # Raster: Kopieren läuft – {"quelle", "ziele", "nur_spur"}
        self.chip_druck = None             # Raster: gerade gedrückter Variations-Chip (Nummer, Zeit) – für langes Drücken
        self.fx_druck = None               # Bühne: seit wann der FX-Knopf gedrückt ist (halten = Einstellungen)
        self.rmodus = "schritt"            # Regler im Raster: „schritt“ (Ton, Anschlag …) oder „spur“ (Figur, Dichte …)
        self.figur_nr = {}
        self.figur_name = {}
        self.merk_zeit = 0.0
        self.auto_fill = False
        self.auto_letzt = {}
        self.halt = None                   # gehaltene Ebenen-Taste (siehe steuerung.py)
        self.halt_seit = 0.0
        self.halt_benutzt = False
        self.alt_fx = set()
        self.wuerfel_druck = 0.0
        self.gehoert = collections.deque(maxlen=48)     # zuletzt gespielte MIDI-Noten: (Note, Zeit)
        self.ohr = gehoer.Ohr()                         # Gehör für die Handpan: gleitendes Fenster, Grundton + Leiter mit Hysterese
        self.hp_vorschlag = None                        # „vorschlagen“: was die Leiste gerade zum Antippen anbietet
        self.hp_abgelehnt = None                        # (Grundton, Leiter), die schon übernommen oder zurückgenommen wurde – nicht nochmal fragen
        self.hp_laufend = None                          # „auch laufenden Track anpassen“: (Grundton, Leiter) wartet aufs Phrasenende
        self.hp_hinweis = (0.0, "")                     # kurzer Text in der Leiste (bis wann, was)
        self.hp_schritt = -1                            # letzter gesehener Schritt (Phrasenende = der Schritt springt zurück)
        self.mitspiel = mitspiel.Mitspiel()             # „Tekk hört zu“: Platz machen und antworten (ab 1.48)
        self.hoert_text = ""                            # kleine Zeile in der Leiste („hört zu · du spielst“)
        self.hoert_takt = -1                            # letzter Takt, in dem der Zuhörer gerechnet hat
        self.hp_tempo = (0.0, 0.0, 0.0)                 # Tempo-Vorschlag aus dem Spiel: (BPM, Sicherheit, wann gerechnet)
        self.hoert_zusatz = False                       # liegt gerade eine Antwort als Zusatzmuster im Kern?
        self._zweit_aus = False                         # hält der Zuhörer die zweite Stimme gerade zurück?
        self.track_bewertet = (None, {})                # (Wurf, {"klang" | "melodie" | "struktur": +1 / −1})
        geschmack.EINFLUSS = bool(self.e.get("wuerfel_bewertungen", True))
        ueberraschung.MENGE = self.einst_wahl("ueberraschungen", list(ueberraschung.CHANCE))
        generator.LIED_LAENGE = self.einst_wahl("lied_laenge", list(generator.LIED_LAENGEN))
        gedaechtnis.laden(True)                             # Gedächtnis der letzten Würfe (ab 1.59) – der Würfel liest es
        self.dreh_gedreht = [False] * 4
        self.set = None
        self.muster_fx = {}                # im Muster-Fenster gedrückte F-Tasten → was sie gerade halten
        self.wurf = False                  # Echo-Wurf wird gehalten
        self.sprung = None                 # Springen wird gehalten: {"von": Muster, "scharf": …}
        self.bank = 0
        self.radio = None                  # Radio (ab 1.66): Zustand, wird beim ersten Zugriff angelegt (radio.zustand)
        self.radio_wahl = None             # angekreuzte Stile für einen eigenen Sender
        self.mseite = 0                    # Spielen-Fenster: 0 Spielen · 1 Lied (Kette, Tonart) · 2 Mehr (Akkorde, Szenen, Schalter) · 3 Effekt-Pult · 5 Radio
        self.filter_tipp = 0.0             # wann das Filter-Feld zuletzt angetippt wurde (Doppeltipp = zurück auf offen)
        self.akk_wahl = 0
        self.ket_wahl = 0
        self.sz_speichern = False
        self.ueb = None                    # laufender Übergang
        self.wue = None                    # laufender Würfel-Übergang (wechsel.py)
        self.regie = regie.Regie(lambda **k: self.ton.cmd(**k))        # Fills, Übergänge zwischen Teilen, Entwicklung (ab 1.14)
        self.kette_rest = 0
        self.kette_scharf = True
        self.mitschreiben = False
        self.mit = None
        self.fern_q = collections.deque(maxlen=200)
        self.fern_stand = {}
        self.fern_zeit = 0.0
        self.solo_maske = 0
        self.eingabe_zeit = time.monotonic()
        self.bild_zeit = time.monotonic()
        self.bilder = 0
        self.haenger = 0
        self.stick_lauf = None
        self.live = {k: False for k in M.LIVE}
        self.pad_blitz = {}                                    # Pad → wann zuletzt gespielt (es blitzt kurz auf)
        self.pack_schau, self.pack_mz = 0.0, None
        threading.Thread(target=pack.merkmale_auffrischen, daemon=True).start()     # (neue Messwerte aus einem Update; der Wächter liest sie dann ein)
        self.halte_an, self.roll_stufe = {}, -1            # Halte-Effekte mit Verlauf: Name → seit wann gehalten
        self.duenn = 0                                         # „Ausdünnen“: so viele Spuren sind gerade herausgedreht
        self.wurf_davor = None                                 # der Track vor dem letzten Würfeln
        self.hallwurf = self.tauch = False
        self.f_haelt = {}                                      # F-Taste → Effekt, den sie gerade hält
        self.live_touch = set()                                # Live-Knöpfe, die gerade ein Finger hält
        self.pack_lauf, self.pack_stand = None, ""
        self.update_bild_aus, self.upd_aussen = False, None    # Update-Bild weggetippt · Stand eines von außen gestarteten Updates
        self.geschmack_geaendert = 0.0                         # wann zuletzt bewertet wurde (danach gehen die Bewertungen ins Diagnose-Repo)
        self.echo = ("", (0, 0, 0), 0.0)                       # Rückmeldung zum letzten Tastendruck (Text, Farbe, Zeit)
        self.regler_puls = [0.0] * 4
        self.gruppe_merk = {}
        self.gruppe_grund = {}
        self.regler_fx, self.regler_fx_an = "stutter", False
        if self.e.get("regler_stand") != self.REGLER_STAND:    # die Auswahl der Drehregler wurde neu geordnet – alte Wahl verwerfen
            self.e["regler_wahl"], self.e["regler_stand"] = {}, self.REGLER_STAND
        self.e["regler_wahl"] = {k_: v_ for k_, v_ in self.e["regler_wahl"].items()         # (beschädigte Datei: nur echte Nummern bleiben)
                                 if isinstance(v_, int) and not isinstance(v_, bool) and v_ > 0}
        if self.e.get("ueb_stand") != 2:                       # seit 0.27 gibt es die weichen Übergänge: einmalig auf „von selbst“ stellen
            self.e["ueb_art"], self.e["ueb_stand"] = "", 2
        self.rec = False
        self.mitschnitt = False
        self.toast = ("", 0.0)
        self.toast_tipp = None                                 # antippbare Meldung (↶ rückgängig nach dem Einbauen in die Kette)
        self.kette_rueck = None
        self.werk = (0.0, "Klänge werden gebaut")
        self.rueck = []
        self.eigene = {}
        self.geladen = set()
        self.kette_pos = -1
        self.kette_halt = None                 # (Lied-Stelle beim letzten Stop: Play macht dort weiter)
        self.kette_einschub = None             # gewählte Variation, die nicht in der Kette steht: läuft einmal, dann geht die Kette weiter
        self.stop_zeit = 0.0
        self.tipps = []
        self.geaendert = 0.0
        self.led_alt = {}
        self.led_zeit = 0.0
        self.led_voll = 0.0
        self.geraete = {"ein": [], "aus": [], "din": ""}
        self.update = {"stand": None, "zeit": 0.0}
        self.updater = akt.Updater()
        self.laeuft = True
        self.gedrueckt = {}
        self.rollen = None                 # Schnellrollen in Listen (▲/▼ gehalten, siehe steuerung.rollen_takt)
        self.mixseite = 0                  # MIXER-Fenster: 0 Mischer · 1 Bühnen-Check / 2 MIDI-Weg nur übers Menü (Abschnitt „Bühne“ ganz oben)
        self.midiweg_wahl = 0              # MIDI-Weg-Seite: gewähltes Gerät links (▲ ▼)
        self.rec_halt = None               # REC (oder REC-Ebene + PLAY) muss 5 s gehalten werden: (HalteTaste, Text)
        self.ms = mitschrift.Mitschrift(self)      # „Probe mitschreiben“ (zyngemeinsam.probe): nur während einer Probe, nie im Bild-Faden auf die Karte
        self.gm = GM.Gemeinsam(self, protokoll)   # gemeinsame Bibliothek: MIDI-Weg, Leiste, Bühnen-Check (nichts davon wartet)
        self.netz = netzwahl.netz.Verwalter(protokoll)   # WLAN: aller nmcli-Kram in einem Hintergrund-Faden (zyngemeinsam.netz oder netz.py)
        self.bt = bluetoothwahl.Verwalter(protokoll)   # Bluetooth: ZynSimples bluetooth.py, immer im Hintergrund-Faden (bluetoothwahl.py)
        self.netz_spaeter = None
        self.ruhe_an = False               # Ruhebild „Teich mit Soundsystem“ ist zu sehen (ruhebild.py)
        self.ruhe_seit = 0.0
        self.ruhebild = None               # wird beim ersten Mal gebaut – die Seitenstapel sind bei jedem Start neu gewürfelt
        self.ruhe_schluck = set()          # Tasten, deren Druck das Ruhebild beendet hat: auch ihr Loslassen tut nichts
        self.ruhe_finger = set()           # dasselbe für Finger und Maus
        self.ruhe_dreh_bis = 0.0           # nach dem Wecken per Drehregler: die restlichen Rasten kurz schlucken
        self.ruhe_wunsch = 0.0             # „Ruhebild jetzt zeigen“ (Menü oder Hotkey): kommt, sobald nichts mehr gehalten wird
        start_hinweis = None
        try:
            self.projekt = M.laden(AKTUELL)
            try:                                               # (ab 1.46) auch der gemerkte letzte Stand spielt keine inzwischen verbannte Synth-Sorte
                generator.synth_bann(self.projekt)
            except Exception:
                pass
        except OSError:
            self.projekt = PR.werk("Hüpfburg")
        except (ValueError, KeyError, TypeError) as e_:        # beschädigter Zwischenstand: beiseitelegen (nicht überschreiben), neu anfangen
            self.projekt = PR.werk("Hüpfburg")
            try:
                os.replace(AKTUELL, os.path.join(DATEN, "aktuell.beschaedigt.json"))
            except OSError:
                pass
            protokoll(f"Oberfläche: der letzte Stand (aktuell.json) ließ sich nicht lesen ({e_}) – liegt jetzt als aktuell.beschaedigt.json da")
            start_hinweis = "Der letzte Stand ließ sich nicht lesen – es geht mit „Hüpfburg“ weiter (die Datei liegt als aktuell.beschaedigt.json da)"
        try:
            os.remove(UI_SOCK)
        except OSError:
            pass
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.sock.bind(UI_SOCK)
        self.sock.setblocking(False)
        self.led_sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.led_sock.setblocking(False)
        self.tasten_sock = TASTEN_SOCK
        self.ton = Ton()
        self.tasten_proc = self._tasten_starten()
        self.z = None
        if os.environ.pop("TM_NACH_HAENGER", None):
            self.melde("Die Oberfläche hing und wurde neu gestartet – der Ton lief weiter. Bericht: haenger.log", 12)
            bericht.anlegen_spaeter(DATEN, "haenger", "Die Oberfläche stand länger als 6 s und wurde vom Wächter neu gestartet.", version())
        elif erster_start:
            json_speichern(EINST, self.e)
            self.melde("Willkommen! PLAY startet das Preset „Hüpfburg“ · MENU → Kurzanleitung erklärt alles", 12)
        if start_hinweis:
            self.melde(start_hinweis, 12)

    # ------------------------------------------------------------------ Grundlagen
    def bild_neu(self):
        info = pygame.display.get_desktop_sizes()[0] if hasattr(pygame.display, "get_desktop_sizes") else (800, 480)
        dw, dh = info if info and info[0] else (800, 480)
        if os.environ.get("TM_GROESSE"):
            dw, dh = (int(x) for x in os.environ["TM_GROESSE"].split("x"))
        flags = 0 if (os.environ.get("SDL_VIDEODRIVER") == "dummy" or os.environ.get("TM_FENSTER")) else pygame.FULLSCREEN
        if os.environ.get("TM_FENSTER") and not os.environ.get("TM_GROESSE"):
            dw, dh = 800, 480
        self.s = pygame.display.set_mode((dw, dh), flags)
        pygame.display.set_caption("Tekk-Maschine")
        self.b, self.h = self.s.get_size()
        B.massstab(self.b, self.h)
        # alles wird auf 800×480 entworfen und mittig gesetzt
        self.x0 = (self.b - S(800)) // 2
        self.y0 = (self.h - S(480)) // 2

    def _tasten_starten(self):
        """Der Tasten-Helfer (eigener Prozess, Python der Zynthian-Oberfläche – kennt libzyncore und die LEDs): der gemeinsame
        aus der Bibliothek (python3 -m zyngemeinsam.tasten), sonst wie bisher tasten.py."""
        if os.environ.get("TM_KEINE_TASTEN") or not os.path.exists("/zynthian"):
            return None
        py = "/zynthian/venv/bin/python3" if os.path.exists("/zynthian/venv/bin/python3") else "/usr/bin/python3"
        w = zg.wurzel()
        if w and os.path.isfile(os.path.join(w, "zyngemeinsam", "tasten.py")):
            try:
                return subprocess.Popen([py, "-m", "zyngemeinsam.tasten", "--app", UI_SOCK, "--led", TASTEN_SOCK, "--name", "tekk",
                                         "--dienst", "tekk-maschine"], env=dict(os.environ, PYTHONPATH=w), cwd=w)
            except OSError:
                pass
        try:
            return subprocess.Popen([py, os.path.join(HIER, "tasten.py")])
        except OSError:
            return None

    def einst_speichern(self):
        json_speichern(EINST, self.e)

    def seite_midiweg(self):
        return zg.da and self.ansicht == "mischer" and self.mixseite == 2

    def seite_check(self):
        return zg.da and self.ansicht == "mischer" and self.mixseite == 1

    def melde(self, text, sek=2.5, tipp=None):
        """kurze Meldung oben; mit tipp ist sie antippbar (z. B. ↶ = rückgängig)"""
        self.toast = (text, time.monotonic() + sek)
        self.toast_tipp = tipp
        ms = getattr(self, "ms", None)
        if ms is not None and ms.an():                         # Probe läuft: jede Meldung steht auch in der Mitschrift (nur Speicher)
            ms.meldung(text)

    def dauertest_sperrt(self, was=""):
        """Im Dauertest wird wahllos gedrückt: nichts tun, was das Programm verlässt oder Dauerhaftes ändert."""
        if not dauertest_laeuft():
            return False
        self.melde(f"Dauertest läuft{' – ' + was + ' ist gesperrt' if was else ''} · BACK lange halten beendet ihn", 3)
        return True

    def dauertest_laeuft(self):
        return dauertest_laeuft()

    def dauertest_beenden(self):
        if zg.da:
            try:
                if zg.auftritt.dauertest_stoppen():
                    return self.melde("Dauertest wird beendet …", 6)
            except Exception:
                pass
        try:
            open(DAUERTEST_STOPP, "w").close()
            self.melde("Dauertest wird beendet …", 6)
        except OSError as e:
            self.melde(f"Dauertest ließ sich nicht beenden: {e}", 5)

    def auftritt_aus(self):
        if zg.da:
            zg.auftritt.setzen(False, von="tekk")                 # kehrt sofort zurück (schreibt im Faden), an() weiß es sofort
        else:
            try:
                os.remove(AUFTRITT_DATEI)
            except FileNotFoundError:
                pass
            except OSError as e:
                return self.melde(f"Ging nicht: {e}", 5)
        self.melde("Auftritts-Modus ist aus – Updates und Hintergrund-Arbeit gehen wieder", 5)
        self.menue()

    def dirty(self):
        self.geaendert = time.monotonic()

    def merken(self):
        self.rueck.append(json.dumps(M._packen(self.projekt)))
        del self.rueck[:-12]

    # ---- Melodie-Bögen und zweite Stimme (ab 1.44) ----
    def spielweise_neu(self, p):
        """Ein frisch gewürfelter Track bekommt die eingestellte Spielmethode und zweite Stimme (beides steht dann im Projekt)."""
        p["spielmethode"] = self.e.get("melodie_boegen") if self.e.get("melodie_boegen") in M.SPIELMETHODEN else "bogen"
        p["zweitstimme"] = self.e.get("zweite_stimme") if self.e.get("zweite_stimme") in M.ZWEITSTIMME else "drop"
        p["extras"] = self.e.get("extra_spuren") if self.e.get("extra_spuren") in M.EXTRA_STUFEN else "voll"       # (ab 1.101)
        try:
            p["extra_db"] = max(-9, min(6, int(self.e.get("extra_db", 0))))
        except (TypeError, ValueError, OverflowError):
            p["extra_db"] = 0

    # ---- Probehören (ab 1.104, auslese.py) ----
    def ton_last(self):
        """(Last der Ton-Maschine 0 … 1, hörbare Aussetzer seit dem Start)"""
        z = self.z
        try:
            return float(z[67]), int(z[66])
        except (TypeError, IndexError, ValueError):
            return 0.0, 0

    def auftritt_laeuft(self):
        return bool(auftritt_an())

    def mehr_davon(self):
        """Einen verwandten Track holen – und merken, dass dieser hier gefallen hat (Lead-Art und Liedform kommen öfter)"""
        if self.dauertest_sperrt("Mehr davon"):
            return
        p = self.projekt
        marke = (p.get("name"), p.get("saat"))
        if getattr(self, "mehr_marke", None) != marke:
            self.mehr_marke = marke
            for teil in ("melodie", "struktur"):
                geschmack.track(teil, geschmack.track_merkmale(p), 1)
            geschmack.notieren("mehr davon", p)
            self.geschmack_geaendert = time.monotonic()
        auslese.mehr_davon(self)

    # ---- Extra-Spuren (ab 1.101, extra.py) ----
    def effekte_setzen(self, d=1):
        """Mitgewürfelte Effekte (ab 1.102): wie oft sie spielen – gilt sofort, auch im laufenden Track"""
        i = regie.EFFEKTE.index(self.einst_wahl("effekte", regie.EFFEKTE))
        neu = regie.EFFEKTE[(i + (1 if d >= 0 else -1)) % len(regie.EFFEKTE)]
        self.e["effekte"] = neu
        json_speichern(EINST, self.e)
        if neu == "aus":
            self.ton.cmd(c="fx_aus")
        self.dirty()
        self.melde(f"Mitgewürfelte Effekte: {neu}", 2)
        self.wurfkarte_auffrischen()

    def extra_text(self):
        st = M.extra_stufe(self.projekt)
        return M.EXTRA_TEXT[st] if self.projekt.get("extra") or st == "aus" else "dieser Track hat keine"

    def extra_setzen(self, wert=None, d=1):
        """Extra-Spuren: aus → wenig → wechselnd (drehen: vor/zurück) – am laufenden Track, gilt auch für neue Würfe"""
        self.merken()
        p = self.projekt
        i = M.EXTRA_STUFEN.index(M.extra_stufe(p))
        neu = wert if wert in M.EXTRA_STUFEN else M.EXTRA_STUFEN[(i + (1 if d >= 0 else -1)) % len(M.EXTRA_STUFEN)]
        if neu != "aus" and not isinstance(p.get("extra"), dict):
            generator.extra_setzen(p)
        p["extras"] = neu
        if not dauertest_laeuft():
            self.e["extra_spuren"] = neu
            json_speichern(EINST, self.e)
        self.spielweise_senden()
        self.melde(f"Extra-Spuren: {M.EXTRA_TEXT[neu]}" + (" – ab dem nächsten Takt" if self.spielt() else ""), 2.5)

    def extra_db_text(self):
        v = int(self.projekt.get("extra_db") or 0)
        return "wie gemischt" if not v else f"{v:+d} dB"

    def extra_db_setzen(self, d=0):
        """Lautstärke aller Extra-Spuren (drehen: 1 dB je Schritt, antippen: zurück auf den Grundwert)"""
        self.merken_sanft()
        v = max(-9, min(6, int(self.projekt.get("extra_db") or 0) + (1 if d > 0 else -1))) if d else 0
        self.projekt["extra_db"] = v
        if not dauertest_laeuft():
            self.e["extra_db"] = v
            json_speichern(EINST, self.e)
        for b in M.befehle_extra(self.projekt):
            self.ton.cmd(**b)
        self.dirty()

    def extra_spielt(self, i):
        """Hört man die Extra-Spur i gerade? (was die Regie zuletzt angesagt hat)"""
        return bool(self.spielt() and (self.regie.extra_ist or 0) >> i & 1)

    def extra_zeile_text(self, i):
        sp = M.extra_spuren(self.projekt)
        if i >= len(sp):
            return "–"
        return ("▸ " if self.extra_spielt(i) else "") + geschmack.klang_name(sp[i]["klang"]) + (f" · {extra.WEGE[sp[i]['weg']]}" if sp[i].get("weg") in extra.WEGE else "") + ("" if sp[i].get("an", 1) else "  · aus")

    def extra_schalten(self, i):
        """Wurfkarte: eine Extra-Spur an/aus (sie geht bzw. kommt am nächsten Takt)"""
        sp = M.extra_spuren(self.projekt)
        if i >= len(sp):
            return
        self.merken()
        sp[i]["an"] = 0 if sp[i].get("an", 1) else 1
        self.dirty()
        self.melde(f"{extra.ROLLEN_TEXT[sp[i]['rolle']]}: " + ("an – spielt, wo der Plan sie vorsieht" if sp[i]["an"] else "aus in diesem Track"), 2)
        self.wurfkarte_auffrischen()

    def extra_tauschen(self, i, raus=True):
        """Wurfkarte: nach links drehen = dieses Instrument kommt nie wieder, sofort das nächste passende · nach rechts = nur weiter"""
        sp = M.extra_spuren(self.projekt)
        if i >= len(sp) or (raus and self.dauertest_sperrt("Bewerten")):
            return
        self.merken()
        alt, rolle = sp[i]["klang"], sp[i]["rolle"]
        if raus:
            geschmack.raus(alt)
            geschmack.notieren("extra raus", self.projekt, extra.LEIT[rolle], alt)
            self.geschmack_geaendert = time.monotonic()
        neu = extra.klang_tauschen(self.projekt, i, weiter=1)
        self.zweit_klang_laden()
        for m in range(M.NPAT):
            for b in M.befehle_lang(self.projekt, m):
                if b["st"] == 2 + i:
                    self.ton.cmd(**b)
        self.dirty()
        self.melde((f"„{geschmack.klang_name(alt)}“ kommt nie wieder · " if raus else "") + f"{extra.ROLLEN_TEXT[rolle]} jetzt: "
                   + (geschmack.klang_name(neu) if neu else "–") + (" (Rückgängig holt ihn zurück)" if raus else ""), 4)
        self.wurfkarte_auffrischen()

    def spielweise_senden(self):
        """Spielmethode/zweite Stimme an den Kern: er wechselt am Phrasenende (taktgenau, klingende Töne laufen aus)."""
        self._zweit_aus = False                            # der Kern kennt wieder den Stand des Projekts
        self.zweit_klang_laden()                           # (ab 1.54: ihr eigener Klang muss auf seinem Platz liegen)
        for b in M.befehle_spielweise(self.projekt):
            self.ton.cmd(**b)
        self.dirty()

    def _spielweise_da(self):
        """Fehlen Bogen oder zweite Stimme (älteres Projekt, von Hand geänderte Melodie): jetzt aus dem Track rechnen."""
        p = self.projekt
        if not isinstance(p.get("zweit"), dict) or not generator.bogen or not generator.bogen.gueltig(p) or not (p.get("bogen") or {}).get("muster"):
            generator.spielweisen(p)

    def spielmethode_text(self):
        p = self.projekt
        if M.spielmethode(p) != "bogen":
            return M.SPIELMETHODE_TEXT["kurz"]
        b = p.get("bogen") or {}
        if not b.get("muster"):
            return "Bögen"
        schnitt = "+".join(str(t) for t in (b.get("schnitt") or []))
        wie = b.get("schnitt_text") or ""
        return f"Bögen · {b.get('form', '')} ({b.get('takte_haupt') or b.get('takte', 8)} Takte" + (f", {schnitt}: {wie})" if schnitt and wie else ")")

    def zweitstimme_text(self):
        p = self.projekt
        art = M.zweitstimme(p)
        z = p.get("zweit") or {}
        return M.ZWEITSTIMME_TEXT[art] + (f" · {z['art']}" if art != "aus" and z.get("art") else "")

    def zweit_klang_text(self):
        """Der eigene Klang der zweiten Stimme (ab 1.54) mit seinem Urteil – oder „wie die Melodie“ (so war es bis 1.49)"""
        z = self.projekt.get("zweit") or {}
        k = str(z.get("klang") or "")
        if not k:
            return "wie die Melodie" if z else "–"
        return geschmack.klang_name(k) + {"gut": "  + gut", "raus": "  − raus"}.get(geschmack.urteil(k), "")

    def zweit_klang_bewerten(self, gut):
        """Wurfkarte: der Klang der zweiten Stimme – antippen = gut ⇄ offen · nach links drehen = raus (sofort die nächste Paarung)"""
        if self.dauertest_sperrt("Bewerten"):
            return
        z = self.projekt.get("zweit") or {}
        if not z:
            return self.melde("Dieser Track hat keine zweite Stimme", 2)
        k = str(z.get("klang") or "")
        if not k and gut:
            return self.melde("Die zweite Stimme leiht sich hier den Klang der Melodie (so war es bis 1.49) – "
                              "nach links drehen gibt ihr einen eigenen", 4)
        self.merken()
        if not k:                                            # älteres Projekt: jetzt einen eigenen Klang nachrüsten
            self.geschmack_geaendert = time.monotonic()
            neu = generator.zweit.klang_tauschen(self.projekt, self.projekt.get("stil"), weiter=0) if generator.zweit else None
            generator.synth_bann(self.projekt)
            self.zweit_klang_laden()
            self.dirty()
            self.wurfkarte_auffrischen()
            return self.melde(f"Zweite Stimme bekommt einen eigenen Klang: {geschmack.klang_name(neu)}" if neu
                              else "Hier passt kein eigener Klang – sie bleibt bei dem der Melodie", 4)
        self.geschmack_geaendert = time.monotonic()
        if gut:
            if geschmack.urteil(k) == "gut":
                geschmack.neutral(k)
                self.melde(f"„{geschmack.klang_name(k)}“ ist wieder offen", 2)
            else:
                geschmack.gut(k)
                geschmack.notieren("zweit gut", self.projekt, 5, k)
                self.melde(f"Zweite Stimme „{geschmack.klang_name(k)}“ kommt jetzt öfter", 2.5)
            self.dirty()
            return self.wurfkarte_auffrischen()
        geschmack.raus(k)
        geschmack.notieren("zweit raus", self.projekt, 5, k)
        neu = generator.zweit.klang_tauschen(self.projekt, self.projekt.get("stil")) if generator.zweit else None
        generator.synth_bann(self.projekt)                   # (der Bann gilt am Endzustand – auch nach einem Tausch)
        self.zweit_klang_laden()
        self.dirty()
        self.melde(f"„{k.split('/')[-1]}“ kommt nie wieder · zweite Stimme jetzt: "
                   f"{geschmack.klang_name(neu) if neu else 'wie die Melodie'} (Rückgängig holt ihn zurück)", 4)
        self.wurfkarte_auffrischen()

    def wurfkarte_auffrischen(self):
        """Die Wurfkarte neu aufbauen, ohne die Stelle in der Liste zu verlieren"""
        if self.liste is None:
            return
        wahl = self.liste.wahl
        self.wurfkarte()
        if self.liste is not None:
            self.liste.wahl = min(wahl, len(self.liste.zeilen) - 1)

    def spielmethode_setzen(self, wert=None):
        """Kurz ⇄ Bögen – am laufenden Track (Direktvergleich): gilt für diesen Track und für neue Würfe. Mit Rückgängig."""
        self.merken()
        p = self.projekt
        neu = wert if wert in M.SPIELMETHODEN else ("kurz" if M.spielmethode(p) == "bogen" else "bogen")
        if neu == "bogen":
            self._spielweise_da()
        p["spielmethode"] = neu
        if not dauertest_laeuft():                          # (im Dauertest schaltet nur der Track um – die Einstellung bleibt, wie sie war)
            self.e["melodie_boegen"] = neu
            json_speichern(EINST, self.e)
        self.spielweise_senden()
        self.melde(f"Melodie: {self.spielmethode_text()}" + (" – ab dem Phrasenende" if self.spielt() else ""), 2.5)

    def zweitstimme_setzen(self, wert=None, d=1):
        """Zweite Stimme: aus → im Drop → durchgehend (drehen: vor/zurück) – am laufenden Track, gilt auch für neue Würfe."""
        self.merken()
        p = self.projekt
        i = M.ZWEITSTIMME.index(M.zweitstimme(p))
        neu = wert if wert in M.ZWEITSTIMME else M.ZWEITSTIMME[(i + (1 if d >= 0 else -1)) % len(M.ZWEITSTIMME)]
        if neu != "aus":
            self._spielweise_da()
        p["zweitstimme"] = neu
        if not dauertest_laeuft():
            self.e["zweite_stimme"] = neu
            json_speichern(EINST, self.e)
        self.spielweise_senden()
        self.melde(f"Zweite Stimme: {self.zweitstimme_text()}" + (" – ab dem Phrasenende" if self.spielt() and neu != "aus" else ""), 2.5)

    def merken_sanft(self):
        """Beim Drehen an einem Regler nur einmal je Geste merken."""
        jetzt = time.monotonic()
        if jetzt - self.merk_zeit > 1.5:
            self.merken()
        self.merk_zeit = jetzt

    def zurueck(self):
        if not self.rueck:
            return self.melde("Nichts zum Zurücknehmen")
        self.projekt = M._entpacken(json.loads(self.rueck.pop()))
        if self.kette_pos >= len(self.projekt.get("kette") or []):        # (die Kette kann kürzer geworden sein)
            self.kette_pos = len(self.projekt["kette"]) - 1 if self.projekt.get("kette") else -1
        self.kette_rueck = None
        self.alles_senden()
        self.melde("Zurückgenommen")

    @property
    def muster(self):
        return self.projekt["muster"][self.projekt["akt"]]

    def ist_synth(self, t=None):
        return self.projekt["spuren"][self.spur if t is None else t]["p"]["typ"] >= 0.5

    def laenge(self, t=None):
        t = self.spur if t is None else t
        return self.muster["tlen"][t] or self.muster["len"]

    # ------------------------------------------------------------------ zur Ton-Maschine
    def alles_senden(self):
        if self.wue:                                        # ein laufender Würfel-Übergang ist damit erledigt
            self.wue = None
            wechsel.live_zurueck(self)
        if getattr(self, "regie", None):                    # neuer Stand: die Regie fängt frisch an (Versätze neutral)
            self.regie.zuruecksetzen()
        self._zweit_aus = False                             # (der Kern bekommt gleich den Stand des Projekts)
        self.hoert_zusatz = False
        t = self.ton
        for b in M.befehle(self.projekt):
            t.cmd(**b)
        self.einst_senden()
        t.cmd(c="muster", m=self.spielendes())
        if self.ton.neu_geladen:
            self.ton.neu_geladen = False
            self.eigene, self.geladen = {}, set()
        for i in range(M.NT):
            self.eigen_laden(i)
        self.zweit_klang_laden()
        self.dirty()

    def einst_senden(self):
        e, t = self.e, self.ton
        self.pad_send()
        self.usb_senden()
        t.cmd(c="g", k="clock_src", v=1 if e["clock"] == "extern" else 0)
        t.cmd(c="g", k="clock_out", v=1 if e["clock_senden"] else 0)
        t.cmd(c="g", k="notes_out", v=1 if e["noten_senden"] else 0)
        t.cmd(c="g", k="metro", v=1 if e["metronom"] else 0)
        t.cmd(c="g", k="in_mon", v=1 if e["ein_monitor"] else 0)
        t.cmd(c="g", k="in_vor", v=gain_faktor(e.get("mikro_gain_db", 0)))
        eingang.anwenden(self)                              # Eingang (Handpan): an/aus und Lautstärke gehören dem Gerät, nicht dem Projekt
        t.cmd(c="g", k="midi_ch", v=e["midi_kanal"])
        t.cmd(c="g", k="midi_track", v=-1 if e.get("midi_stumm") else self.spur)
        t.cmd(c="g", k="rec", v=1 if self.rec else 0)
        t.cmd(c="midi", ein_aus=e["ein_aus"], aus_aus=e["aus_aus"], thru=bool(e.get("midi_thru", True)),
              thru_rein=kanal_zahl(e.get("thru_rein")), thru_raus=kanal_zahl(e.get("thru_raus")))
        mastering.senden(self, erzwingen=True)

    def zweit_klang_laden(self):
        """Der eigene Klang der zweiten Stimme (ab 1.54) und seine Lagen: Sample-Plätze laden, falls noch nicht geschehen, und
        die Regler schicken. Geladen wird im eigenen Faden (wie jeder andere Klang) – der Ton reißt dabei nie ab."""
        self.zusatz_klaenge_laden()
        for b in M.befehle_zweit(self.projekt):
            self.ton.cmd(**b)
        for b in M.befehle_extra(self.projekt):             # die Extra-Spuren (ab 1.101) – wer gerade spielt, sagt die Regie
            self.ton.cmd(**b)

    def zusatz_klaenge_laden(self):
        """Nur die Samples der zweiten Stimme und der Extra-Spuren auf ihre Plätze laden (eigener Faden, der Ton läuft weiter) – beim
        Würfeln schon zu Beginn des Übergangs, damit sie auch von einer langsamen Speicherkarte rechtzeitig da sind."""
        z = self.projekt.get("zweit") or {}
        slot, lg = M.zweit_plaetze(self.projekt)
        plaetze = [(slot, str(z.get("klang") or ""))] + [(e[0], n[0]) for e, n in zip(lg, (z.get("lagen") or []))]
        for slot, name, lagen_ in M.extra_plaetze(self.projekt):
            plaetze += [(slot, name)] + [(e[0], e[1]) for e in lagen_]
        for s_, name in plaetze:
            if s_ >= 0 and s_ not in self.geladen and name.startswith("frei/"):
                self.geladen.add(s_)
                self.ton.cmd(c="sample", slot=s_, pfad=klang.frei_pfad(name[5:]))

    def eigen_laden(self, t, anspielen=False):
        """Spur mit eigenem („datei.wav“) oder mitgeliefertem freien Klang („frei/kick Tek“): den Sample-Platz bestimmen
        und den Klang – falls noch nicht geschehen – in die Ton-Maschine laden (erst dann, wenn er gebraucht wird)."""
        sp = self.projekt["spuren"][t]
        name = sp.get("eigen")
        if not name:
            if anspielen:
                self.ton.cmd(c="trig", t=t, n=0, v=110)
            return
        pfad = None
        if name.startswith("frei/"):
            slot = klang.frei_slot(name[5:])
            if slot is None:
                sp["eigen"], slot = "", 0
            else:
                pfad = klang.frei_pfad(name[5:])
        else:
            pfad = os.path.join(klang.eigene_ordner(DATEN), name)
            if not os.path.isfile(pfad):
                sp["eigen"], slot, pfad = "", 0, None
            else:
                if name not in self.eigene:
                    self.eigene[name] = klang.EIGENE_AB + len(self.eigene) % klang.EIGENE_PLAETZE
                    self.geladen.discard(self.eigene[name])
                slot = self.eigene[name]
        sp["p"]["sample"] = slot
        self.ton.cmd(c="p", t=t, k=M.PI["sample"], v=slot)
        # mehrere Lagen: die anderen Aufnahmen desselben Instruments laden – je Ton spielt die Ton-Maschine die nächstliegende
        lg = klang.lagen(name) if (self.e.get("lagen", True) and name.startswith("frei/")) else []
        if lg:
            ls = []
            for k_, basis, gain in lg:
                s_ = klang.frei_slot(k_[5:])
                if s_ is None:
                    continue
                if s_ not in self.geladen:
                    self.geladen.add(s_)
                    self.ton.cmd(c="sample", slot=s_, pfad=klang.frei_pfad(k_[5:]))
                ls.append((s_, basis, gain))
            self.ton.cmd(c="lagen", t=t, s=[x[0] for x in ls], b=[x[1] for x in ls], g=[x[2] for x in ls])
        if pfad and slot not in self.geladen:
            self.geladen.add(slot)
            self.ton.cmd(c="sample", slot=slot, pfad=pfad, **({"trig": t} if anspielen else {}))
        elif anspielen:
            self.ton.cmd(c="trig", t=t, n=0, v=110)

    def muster_senden(self, spuren=None, m=None):
        m = self.projekt["akt"] if m is None else m
        for b in M.befehle_muster(self.projekt, m, spuren):
            self.ton.cmd(**b)
        self.dirty()

    def spur_aendern(self, t, key, d=0, wert=None):
        name, mn, mx, st, fmt = M.SPUR_REGLER[key]
        p = self.projekt["spuren"][t]["p"]
        v = M.regler_wert(p[key], mn, mx, st, M.P_STANDARD.get(key)) + d * st if wert is None else wert
        v = M.regler_wert(v, mn, mx, st, M.P_STANDARD.get(key))
        if key == "folgt" and v >= 0.5 and p[key] < 0.5:      # ab jetzt zieht die Spur bei Tonart-Wechseln mit – Bezug ist die jetzige Tonart
            p["keyref"] = int(self.projekt["grundton"]) % 12
            self.ton.cmd(c="p", t=t, k=M.PI["keyref"], v=p["keyref"])
        p[key] = v
        self.ton.cmd(c="p", t=t, k=M.PI[key], v=wechsel.nutzer_wert(self, ("p", t, key), v))   # mitten im Würfel-Übergang: relativ zu dessen Blende
        self.auto_schreiben(f"p:{t}:{key}", v)
        self.dirty()

    def glob_aendern(self, key, d=0, wert=None):
        name, mn, mx, st, fmt = M.GLOBAL_REGLER[key]
        g = self.projekt["g"]
        v = M.regler_wert(g[key], mn, mx, st, M.G_STANDARD.get(key)) + d * st if wert is None else wert
        v = M.regler_wert(v, mn, mx, st, M.G_STANDARD.get(key))
        g[key] = v
        self.ton.cmd(c="g", k=key, v=M.DLY_ZEITEN[int(v)][0] if key == "dly_time" else wechsel.nutzer_wert(self, ("g", key), v))
        self.auto_schreiben(f"g:{key}", M.DLY_ZEITEN[int(v)][0] if key == "dly_time" else v)
        self.dirty()

    # ------------------------------------------------------------------ Regler-Bewegungen aufzeichnen
    def auto_schreiben(self, key, v):
        """Läuft die Aufnahme (REC) und die Maschine, wandert jede Regler-Bewegung Schritt für Schritt ins Muster."""
        z = self.z
        if not (self.rec and z and z[0] > 0.5) or not M.auto_ziel(key):
            return
        m, schritt = int(z[2]), int(z[1])
        mu = self.projekt["muster"][m]
        bahn = mu.setdefault("auto", {}).setdefault(key, {})
        jetzt = time.monotonic()
        letzt = self.auto_letzt.get(key)
        if letzt and letzt[0] == m and jetzt - letzt[1] < 0.7 and letzt[2] != schritt:
            i = letzt[2]                               # was die alte Bewegung auf den überfahrenen Schritten hatte, fliegt raus
            for _ in range(M.NSTEP):
                i = (i + 1) % mu["len"]
                if i == schritt:
                    break
                bahn.pop(str(i), None)
        elif not letzt or jetzt - letzt[1] > 4:
            self.melde(f"Bewegung wird aufgezeichnet: {M.auto_name(key)}", 2)
        bahn[str(schritt)] = float(v)
        self.auto_letzt[key] = (m, jetzt, schritt)
        for b in M.befehle_auto(self.projekt, m, key):
            self.ton.cmd(**b)

    def auto_anzahl(self):
        return len(self.muster.get("auto") or {})

    def auto_loeschen(self):
        if not self.auto_anzahl():
            return self.melde("In diesem Muster ist keine Bewegung aufgezeichnet – REC an, Start, Regler drehen")
        self.merken()
        self.muster["auto"] = {}
        for b in M.befehle_auto(self.projekt, self.projekt["akt"]):
            self.ton.cmd(**b)
        self.dirty()
        self.melde("Bewegungen dieses Musters gelöscht (Rückgängig holt sie zurück)")

    def hat_auto(self, key):
        return key in (self.muster.get("auto") or {})

    # ------------------------------------------------------------------ Klänge vom USB-Stick
    def stick_liste(self, pfad=None, wurzel=None):
        if pfad is None:
            da = stick.sticks()
            if not da:
                self.liste = B.Liste(self, "Klänge vom USB-Stick", [
                    {"text": "Kein Stick gefunden – anstecken, kurz warten, dann hier tippen", "ok": self.stick_liste},
                    {"text": "Es gehen WAV, MP3, FLAC, AIFF, OGG – höchstens 30 Sekunden je Klang", "farbe": B.TX2}])
                return
            if len(da) > 1:
                self.liste = B.Liste(self, "Welcher Stick?", [{"text": n, "ok": lambda o=o: self.stick_liste(o, o)} for n, o in da])
                return
            pfad = wurzel = da[0][1]
        ordner, dateien = stick.inhalt(pfad)
        z = []
        if pfad != wurzel:
            z.append({"text": "← zurück", "farbe": B.TX2, "ok": lambda: self.stick_liste(os.path.dirname(pfad), wurzel)})
        if dateien:
            z.append({"text": f"Alle {len(dateien)} Klänge dieses Ordners holen", "farbe": B.GOLD2, "ok": lambda: self.stick_holen([p for _, p in dateien])})
        z += [{"text": n, "wert": lambda a=a: f"{a} Klänge" if a else "Ordner", "ok": lambda p=p: self.stick_liste(p, wurzel)} for n, p, a in ordner]
        if dateien:
            z.append({"kopf": True, "text": f"Antippen = holen und auf die Spur „{self.projekt['spuren'][self.spur]['name']}“ legen"})
            z += [{"text": n, "ok": lambda p=p: self.stick_holen([p], True)} for n, p in dateien]
        if not z:
            z = [{"text": "Hier liegen keine Klänge", "farbe": B.TX2}]
        self.liste = B.Liste(self, "USB-Stick: " + (os.path.basename(pfad) or "Stick"), z)

    def stick_holen(self, dateien, auf_spur=False):
        import threading
        if self.stick_lauf is not None and self.stick_lauf.is_alive():
            return self.melde("Es wird gerade noch kopiert …")
        ziel = klang.eigene_ordner(DATEN)

        def lauf():
            ok, nein = stick.uebernehmen(dateien, ziel, lambda i, n, name: self.melde(f"Hole {i + 1}/{n}: {name}", 30))
            if auf_spur and (ok or nein):
                name = ok[0] if ok else nein[0][0] + ".wav"
                if os.path.isfile(os.path.join(ziel, name)):
                    self.stick_fertig = name
            grund = f" · {len(nein)} übersprungen ({nein[0][1]})" if nein else ""
            self.melde(f"{len(ok)} Klänge geholt{grund} – zu finden unter Klang → Klang wählen → Eigene Klänge", 6)
        self.stick_lauf = threading.Thread(target=lauf, daemon=True)
        self.stick_lauf.start()

    def stick_auf_spur(self, name):
        sp = self.projekt["spuren"][self.spur]
        sp["eigen"] = name
        sp["p"]["typ"] = 0
        self.ton.cmd(c="p", t=self.spur, k=M.PI["typ"], v=0)
        self.eigen_laden(self.spur)
        self.vorhoer_spaet = (time.monotonic() + 0.4, self.spur)
        self.dirty()

    def glob_text(self, key):
        name, mn, mx, st, fmt = M.GLOBAL_REGLER[key]
        v = self.projekt["g"][key]
        return M.DLY_ZEITEN[int(v)][1] if key == "dly_time" else fmt(v)

    def spielt(self):
        return bool(self.z and (self.z[0] > 0.5 or self.z[62] > 0.5))

    def wartet_auf_takt(self):
        """Play ist gedrückt, die Clock von außen läuft aber noch auf ihren nächsten Taktanfang zu"""
        return bool(self.z and self.z[62] > 0.5 and self.z[0] < 0.5)

    # ---- Variationen: wo Play beginnt, wie gewechselt wird, was mit einer Variation außerhalb der Kette passiert ----
    WECHSEL_ARTEN = {"sofort": 0, "schlag": 1, "takt": 2, "phrase": 3}
    WECHSEL_TEXT = {"sofort": "sofort (an derselben Stelle im Takt)", "schlag": "nächster Schlag", "takt": "nächster Takt", "phrase": "Ende der Phrase"}
    TIPPEN_TEXT = {"sofort": "spielt sofort", "waehlen": "nur wählen (Play startet dort)"}
    AUSSERHALB_TEXT = {"einbauen": "einbauen (an passender Stelle in die Kette)", "neu": "Kette ab hier neu würfeln", "einmal": "einmal spielen, dann weiter mit der Kette"}

    @property
    def var_start(self):
        """von Hand gewählte Variation: Play beginnt dort, die Kette läuft von dort weiter (je Projekt gespeichert)"""
        p = getattr(self, "projekt", None)
        v = p.get("start_var") if isinstance(p, dict) else None
        return v if (isinstance(v, int) and not isinstance(v, bool) and 0 <= v < M.NPAT) else None

    @var_start.setter
    def var_start(self, v):
        p = getattr(self, "projekt", None)
        if isinstance(p, dict):
            p["start_var"] = v if (isinstance(v, int) and 0 <= v < M.NPAT) else None

    def einst_wahl(self, key, werte):
        v = self.e.get(key)
        return v if v in werte else STANDARD[key]

    def start_variation(self):
        """Womit das nächste Play beginnt – dieselbe Rechnung wie in play(), damit die Anzeige („▶ startet hier“) nie lügt."""
        if self.wartet_auf_takt() and 0 <= int(self.z[2]) < M.NPAT:
            return int(self.z[2])                           # Play ist schon gedrückt: das wartet auf den Takt von außen
        p = self.projekt
        kette = p.get("kette") or []
        vs = self.var_start
        if vs is not None and M.muster_leer(p["muster"][vs]):
            vs = None
        if self.e["lied"] and kette:
            if vs is not None:
                return vs
            halt_ = getattr(self, "kette_halt", None)
            if halt_ and halt_[0] == self.kette_marke() and 0 < halt_[1] < len(kette):
                return kette[halt_[1]]
            return kette[0]
        return vs if vs is not None else self.spielendes()

    def start_text(self):
        m = self.start_variation()
        titel_ = ((self.projekt.get("titel") or []) + [""] * M.NPAT)[m]
        return f"▶ {M.MUSTER_NAMEN[m]}" + (f" ({titel_})" if titel_ else "") + (" · läuft gerade" if self.spielt() else "")

    def kette_eingriff_rueck(self):
        """↶ am Hinweis: die Kette wieder so, wie sie vor dem Einbauen/Neu-Würfeln war"""
        r = getattr(self, "kette_rueck", None)
        self.kette_rueck = None
        if not r or r[0] is not self.projekt:
            return self.melde("Nichts zum Zurücknehmen", 1.5)
        _, kette, kette_n, pos = r
        jetzt_m = int(self.z[2]) if (self.z and self.z[0] > 0.5) else None
        self.projekt["kette"], self.projekt["kette_n"] = kette, kette_n
        for k_, v_ in (getattr(self, "kette_rueck_teile", None) or {}).items():   # (die Liedteile der alten Kette, ab 1.15)
            self.projekt[k_] = v_
        if self.kette_pos >= 0:
            if jetzt_m is not None and jetzt_m not in kette:     # die eingebaute Variation läuft gerade: einmal zu Ende, dann alte Kette
                self.kette_einschub = jetzt_m
                self.kette_pos = min(max(0, pos + 1), len(kette) - 1) if kette else -1
            else:
                self.kette_pos = min(max(0, pos), len(kette) - 1) if kette else -1
            self.kette_rest = ((kette_n or []) + [1] * 32)[max(0, self.kette_pos)]
        self.kette_halt = None
        self.toast_tipp = None
        self.dirty()
        self.melde("Kette wie vorher", 1.5)

    def variation_in_kette(self, m, laeuft):
        """Variation m soll in die Lied-Kette – sie steht dort noch nicht. Je nach Einstellung „Variation außerhalb der Kette“:
        einbauen (mit ↶), die Kette ab hier neu würfeln (mit ↶) oder einmal spielen. → Ketten-Stelle, an der m jetzt steht
        (oder None bei „einmal spielen“: dann gilt kette_einschub)."""
        p = self.projekt
        kette = list(p.get("kette") or [])
        art = self.einst_wahl("var_ausserhalb", self.AUSSERHALB_TEXT)
        halt_ = getattr(self, "kette_halt", None)
        halt_pos = halt_[1] if (halt_ and halt_[0] == self.kette_marke() and 0 < halt_[1] < len(kette)) else None
        nach = self.kette_pos if (laeuft and 0 <= self.kette_pos < len(kette)) else None
        if art == "einmal" or not kette:
            return None
        self.merken()                                       # (auch das allgemeine Rückgängig holt die alte Kette)
        rueck = (p, kette, list(p.get("kette_n") or []), self.kette_pos if laeuft else (halt_pos or 0))
        self.kette_rueck_teile = {k_: json.loads(json.dumps(p[k_])) for k_ in ("kette_teil", "teile", "kette_teil_zu") if k_ in p}
        titel_ = ((p.get("titel") or []) + [""] * M.NPAT)[m] or M.MUSTER_NAMEN[m]
        if art == "neu":
            vorn = (nach + 1) if nach is not None else (halt_pos if halt_pos is not None else M.kette_einbauen(p, m)[2])
            p["kette"], p["kette_n"] = generator.kette_ab_hier(p, vorn, m, saat=random.randrange(1 << 30))
            stelle = min(vorn, len(p["kette"]) - 1)
            text = f"{titel_}: Kette ab hier neu gewürfelt ↶"
        else:
            p["kette"], p["kette_n"], stelle, ersetzt = M.kette_einbauen(p, m, nach=nach, halt=halt_pos)
            text = f"{titel_} in Kette eingebaut" + (" (statt eines ähnlichen Teils)" if ersetzt else "") + " ↶"
        self.kette_halt = None
        self.kette_rueck = rueck
        self.melde(text + "  · antippen = rückgängig", 5, tipp=self.kette_eingriff_rueck)
        self.dirty()
        return stelle

    def kette_marke(self):
        return f"{self.projekt.get('name')}|{self.projekt.get('saat')}|{json.dumps(self.projekt.get('kette'))}"

    def play(self, an=None):
        an = (not self.spielt()) if an is None else an
        self.ruhe_gestoppt = not an                         # bewusst angehalten: das Ruhebild wird gleich ruhig (keine Lücken-Gnade)
        if not an and self.e["lied"] and self.kette_pos >= 0 and self.spielt():
            self.kette_halt = (self.kette_marke(), self.kette_pos)      # wo das Lied stand: Play macht dort weiter
        if an and self.bearbeiten:                          # ✎ Halten: genau die bearbeitete Variation, ohne Kette
            self.kette_pos = -1
            self.kette_einschub = None
            self.var_start = None
            self.ton.cmd(c="muster", m=self.projekt["akt"])
        elif an:
            self.kette_pos = -1
            self.kette_einschub = None
            vs = self.var_start
            if vs is not None and not (0 <= vs < M.NPAT and not M.muster_leer(self.projekt["muster"][vs])):
                vs = None
            kette = self.projekt["kette"]
            hinweis_ = bool(getattr(self, "toast_tipp", None)) and time.monotonic() < self.toast[1]
            if self.e["lied"] and kette and vs is not None:
                # von Hand gewählte Variation: dort beginnen, die Kette läuft ab ihrer Stelle weiter
                halt_ = getattr(self, "kette_halt", None)
                ab = halt_[1] if halt_ and halt_[0] == self.kette_marke() and 0 <= halt_[1] < len(kette) else 0
                stellen = [i for i, m_ in enumerate(kette) if m_ == vs]
                titel_ = ((self.projekt.get("titel") or []) + [""] * M.NPAT)[vs] or M.MUSTER_NAMEN[vs]
                if not stellen:                             # steht nicht in der Kette: einbauen, ab hier neu – oder einmal spielen
                    stelle_ = self.variation_in_kette(vs, False)
                    kette = self.projekt["kette"]
                    hinweis_ = stelle_ is not None
                    if stelle_ is not None:
                        stellen = [stelle_]
                if stellen:
                    pos = next((i for i in stellen if i >= ab), stellen[0])
                    self.kette_rest = ((self.projekt.get("kette_n") or []) + [1] * 32)[pos]
                    if not hinweis_:
                        self.melde(f"Lied beginnt bei {titel_} und läuft von dort weiter · zweimal STOP = von vorn", 3)
                else:                                       # einmal spielen, dann das nächste Ketten-Element
                    pos = next((i for i, m_ in enumerate(kette) if m_ > vs), 0)
                    self.kette_einschub = vs
                    self.kette_rest = 1
                    self.melde(f"Lied beginnt bei {titel_}, danach geht die Kette weiter · zweimal STOP = von vorn", 3)
                self.kette_pos = pos
                self.kette_scharf = True
                self.muster_wahl(vs, kette=True)
            elif self.e["lied"] and kette:
                pos = 0
                halt_ = getattr(self, "kette_halt", None)
                if halt_ and halt_[0] == self.kette_marke() and 0 < halt_[1] < len(self.projekt["kette"]):
                    pos = halt_[1]                              # weiter, wo es aufgehört hat (zweimal STOP: wieder von vorn)
                    m_ = self.projekt["kette"][pos]
                    titel_ = ((self.projekt.get("titel") or []) + [""] * M.NPAT)[m_] or M.MUSTER_NAMEN[m_]
                    self.melde(f"Lied geht weiter bei {titel_} · zweimal STOP = von vorn", 3)
                self.kette_pos = pos
                self.kette_rest = ((self.projekt.get("kette_n") or []) + [1] * 32)[pos]
                self.kette_scharf = True
                self.muster_wahl(self.projekt["kette"][pos], kette=True)
            else:                                           # ohne Kette: genau die gewählte Variation (auch wenn das Raster gerade woanders festhält)
                m_ = vs if vs is not None else self.spielendes()
                self.ton.cmd(c="muster", m=m_)
            self.var_start = None                           # verbraucht – ab jetzt zählt, wo das Lied steht
        self.ton.cmd(c="play", an=1 if an else 0)
        if an and self.e["clock"] == "extern" and not (getattr(self, "toast_tipp", None) and time.monotonic() < self.toast[1]):
            self.melde("Wartet auf den Takt von außen – setzt am nächsten Taktanfang ein")

    def kette_anzeige(self):
        """→ (Eintrag, Durchläufe übrig) dessen, was gerade wirklich klingt. Die Kette selbst zählt schon einen halben Takt vor der
        Eins weiter (da merkt sie das nächste Muster vor) – die Anzeige darf das erst zeigen, wenn es so weit ist."""
        v = getattr(self, "kette_vor", None)
        if v and self.kette_pos >= 0 and (self.kette_pos, self.kette_rest) == v[2:]:
            return v[0], v[1]
        return self.kette_pos, self.kette_rest

    def muster_wahl(self, m, kette=False, sofort=False, art=None):
        """Variation wählen. kette: die Lied-Kette schaltet (wechselt am Ende des Musters); art: wann ein Wechsel von Hand bei
        laufender Musik greift (0 sofort · 1 Schlag · 2 Takt · 3 Phrase; None = wie bisher am Ende des Musters)."""
        if self.ueb and not sofort and not kette and self.ueb["stufe"] == 0:
            self.ueb["ziel"] = m
            return self.melde(f"Ziel des Übergangs: {M.MUSTER_NAMEN[m]}", 2)
        befehl = {"c": "muster", "m": m} if (art is None or kette) else {"c": "muster", "m": m, "art": int(art)}
        if self.festhalten is not None and (kette or self.ansicht == "raster"):
            self.ton.cmd(**befehl)                            # spielt woanders weiter – das Raster bleibt auf der festgehaltenen
            if not kette:
                self.kette_pos = -1
                self.var_start = m
                self.kette_einschub = None
                if self.wue:
                    self.wue["danach"] = None
                    self.wue["m"] = m
            return
        self.festhalten = None
        self.kopie = None
        self.projekt["akt"] = m
        self.ton.cmd(**befehl)
        if not kette:
            self.kette_pos = -1
            self.var_start = m                                # Play beginnt hier (und die Kette läuft von hier weiter)
            self.kette_einschub = None
            if self.wue:                                      # mitten im Würfel-Übergang gewählt: dabei bleibt es auch danach
                self.wue["danach"] = None
                self.wue["m"] = m
        else:
            self.var_start = None
        self.cur = min(self.cur, self.laenge() - 1)
        self.seite = min(self.seite, (self.muster["len"] - 1) // 16)

    def variation_waehlen(self, m):
        """Eine Variation von Hand wählen (antippen, ZS3 + Nummer, Handy).
        Steht die Musik: mit „Variation antippen: spielt sofort“ startet sie genau mit dieser Variation (ohne Vorzähler; bei
        Clock von außen am nächsten Taktanfang), mit „nur wählen“ beginnt dort das nächste Play.
        Läuft sie: Wechsel nach „Wechsel bei laufender Musik“ (sofort · Schlag · Takt · Phrase). Im Lied läuft die Kette von
        dieser Variation aus weiter; steht sie nicht in der Kette, gilt „Variation außerhalb der Kette“."""
        if not (0 <= m < M.NPAT):
            return
        if self.bearbeiten:                                 # ✎ Halten: dort weiter bearbeiten (und hören) – die Kette wartet
            return self.bearbeiten_variation(m)
        leer = M.muster_leer(self.projekt["muster"][m])
        laeuft = bool(self.z and self.z[0] > 0.5)
        if not laeuft or self.ueb or self.wue or leer:
            self.muster_wahl(m, art=self.WECHSEL_ARTEN[self.einst_wahl("var_wechsel", self.WECHSEL_TEXT)] if laeuft else None)
            if not self.ueb and not leer and (self.wartet_auf_takt() or (not self.spielt() and self.einst_wahl("var_tippen", self.TIPPEN_TEXT) == "sofort")):
                self.play(True)
            elif not self.spielt() and not leer:
                self.melde(f"{M.MUSTER_NAMEN[m]} gewählt – Play startet hier", 1.5)
            elif self.wue and not self.ueb and not leer and self.e["lied"] and self.projekt.get("kette") and not self.kette_haelt:
                self.melde(f"{M.MUSTER_NAMEN[m]} – nach dem Übergang läuft das Lied von hier weiter", 2.5)
            return
        art = self.WECHSEL_ARTEN[self.einst_wahl("var_wechsel", self.WECHSEL_TEXT)]
        kette = list(self.projekt.get("kette") or [])
        lied = self.e["lied"] and kette and self.kette_pos >= 0
        pos_alt = self.kette_pos
        self.muster_wahl(m, art=art)
        if not lied:
            return
        self.var_start = None                               # die Kette läuft weiter – Play nach Stop macht dort weiter, wo sie steht
        self.kette_pos = pos_alt
        stellen = [i for i, x in enumerate(kette) if x == m]
        if stellen:                                         # steht in der Kette: von ihrer (nächsten) Stelle aus weiter
            if 0 <= pos_alt < len(kette) and m == kette[pos_alt]:
                pos = pos_alt
            else:                                           # (die Kette kann kürzer geworden sein als die alte Stelle)
                pos = next((i for i in stellen if i > pos_alt), stellen[0])
        else:
            pos = self.variation_in_kette(m, True)
            if pos is None:                                 # „einmal spielen“: danach das nächste Ketten-Element
                self.kette_einschub = m
                self.kette_pos = (pos_alt + 1) % len(kette)
                self.kette_scharf = False
                return
        self.kette_pos = pos
        self.kette_rest = ((self.projekt.get("kette_n") or []) + [1] * 32)[pos]
        self.kette_scharf = False                           # gezählt wird erst, wenn die neue Variation wirklich läuft
        self.kette_vor = None

    def gehaltene_werte(self):
        """Was gehaltene Live-Effekte gerade an der Ton-Maschine festhalten: Schlüssel → None (der Würfel-Übergang schickt dafür
        nichts) oder eine Funktion, die seinen Wert anpasst. So wischt das Ende eines Übergangs keinen gehaltenen Effekt weg."""
        h = {}
        if self.tauch or "steig" in self.halte_an:
            h[("g", "filter")] = h[("g", "fres")] = None
        if "zerre" in self.halte_an:
            h[("g", "drive")] = None
        if "strudel" in self.halte_an:
            h[("g", "fx2_mix")] = h[("g", "fx2_tiefe")] = None
        if "hoch" in self.halte_an:
            h[("g", "transpose")] = None
        if "roll" in self.halte_an or self.live.get("stutter"):
            h[("g", "stutter")] = None
        if self.hallwurf:
            h[("g", "rev_size")] = h[("g", "rev_mix")] = None
            for t in (1, 2, 3, 5, 6, 7):
                h[("p", t, "rev")] = None
        if self.wurf:
            h[("g", "dly_fb")] = None
            for t in (1, 2, 3, 5, 6, 7):
                h[("p", t, "dly")] = None
        maske = self._maske()
        if maske:
            h[("g", "breakmask")] = lambda v, m_=maske: float(int(v) | m_)
        if self.live.get("build"):
            h[("g", "build")] = lambda v: 1.0
        if self.live.get("fill"):
            h[("g", "fill")] = lambda v: 1.0
        return h

    def spur_wahl(self, t, vorhoeren=False):
        self.spur = t
        self.kseite = 0
        self.cur = min(self.cur, self.laenge() - 1)
        self.ton.cmd(c="g", k="midi_track", v=-1 if self.e.get("midi_stumm") else t)
        if vorhoeren:
            self.ton.cmd(c="trig", t=t, n=self.vorgabe[1] if self.ist_synth(t) else 0, v=110)
            if self.ist_synth(t):
                self.vorhoer_aus = (time.monotonic() + 0.25, t)
            if self.rec and self.spielt() and self.z:
                self.schritt_setzen(t, int(self.z[52 + t]) % self.laenge(t), M.schritt(note=self.vorgabe[1] if self.ist_synth(t) else 0))

    def live_setzen(self, name, an):
        if self.live[name] == an:
            return
        self.live[name] = an
        if name == "stutter":
            self.ton.cmd(c="g", k="stutter", v=M.STOTTER[self.e["stotter"] % len(M.STOTTER)][0] if an else 0)
        elif name in M.MASKEN:
            maske = 0
            for k, m in M.MASKEN.items():
                if self.live[k]:
                    maske |= m
            self.ton.cmd(c="g", k="breakmask", v=self._maske())
        else:
            self.ton.cmd(c="g", k=name, v=1 if an else 0)

    def echo_wurf(self, an):
        """Halten: alles außer Kick und Bass fliegt ins Echo, das Echo trägt lange nach. Loslassen: zurück, die Fahnen klingen aus."""
        if an == self.wurf:
            return
        self.wurf = an
        p = self.projekt
        st = self.wurf_staerke("wurf_echo")
        for t in (1, 2, 3, 5, 6, 7):
            eigen = float(p["spuren"][t]["p"].get("dly", 0))
            self.ton.cmd(c="p", t=t, k=M.PI["dly"], v=min(1.0, eigen + 0.65 * st) if an else eigen)
        fb = float(p["g"].get("dly_fb", 0.45))
        self.ton.cmd(c="g", k="dly_fb", v=max(fb, fb + (0.86 - fb) * st) if an else fb)

    WURF_STUFEN = (0.25, 0.4, 0.55, 0.7, 0.85, 1.0)

    def wurf_staerke(self, key):
        """Wie kräftig Echo-Wurf („wurf_echo“) und Hall-Wurf („wurf_hall“) zupacken: 0,25 = dezent … 1 = voll (wie früher)"""
        try:
            return max(0.1, min(1.0, float(self.e.get(key, 1.0))))
        except (TypeError, ValueError):
            return 1.0

    def wurf_staerke_dreh(self, key, d, rund=False):
        st = self.WURF_STUFEN
        i = min(range(len(st)), key=lambda j: abs(st[j] - self.wurf_staerke(key))) + (1 if d > 0 else -1)
        self.e[key] = st[i % len(st) if rund else max(0, min(len(st) - 1, i))]
        json_speichern(EINST, self.e)
        self.melde(("Echo-Wurf" if key == "wurf_echo" else "Hall-Wurf") + f": Stärke {self.e[key] * 100:.0f} %", 1.5)

    def hall_wurf(self, an):
        """Halten: alles außer Kick und Bass taucht in einen großen Hall. Loslassen: zurück, der Raum klingt aus."""
        if an == self.hallwurf:
            return
        self.hallwurf = an
        p = self.projekt
        st = self.wurf_staerke("wurf_hall")
        for t in (1, 2, 3, 5, 6, 7):
            eigen = float(p["spuren"][t]["p"].get("rev", 0))
            self.ton.cmd(c="p", t=t, k=M.PI["rev"], v=min(1.0, eigen + 0.7 * st) if an else eigen)
        gr, mi = float(p["g"].get("rev_size", 0.6)), float(p["g"].get("rev_mix", 1.0))
        self.ton.cmd(c="g", k="rev_size", v=max(gr, gr + (0.96 - gr) * st) if an else gr)
        self.ton.cmd(c="g", k="rev_mix", v=max(mi, mi + (1.3 - mi) * st) if an else mi)

    def tauchen(self, an):
        """Halten: der ganze Klang taucht unter Wasser (Tiefpass zu, etwas Resonanz). Loslassen: sofort wieder klar."""
        if an == self.tauch:
            return
        self.tauch = an
        g = self.projekt["g"]
        self.ton.cmd(c="g", k="filter", v=0.14 if an else float(g.get("filter", 0.5)))
        self.ton.cmd(c="g", k="fres", v=0.55 if an else float(g.get("fres", 0.25)))

    # ---- Halte-Tasten F1–F4: frei belegbar (Einstellungen → Halte-Tasten). Drei Sätze: Raster-Klang-Mischer · im Spielen-Fenster · mit ALT ----
    F_EFFEKTE = {"fill": "Fill", "build": "Aufbau", "stutter": "Stotter", "roll": "Wirbel (wird schneller)", "break": "Break", "drums": "Drums weg",
                 "melodie": "Melodie weg", "boden": "Nur Kick und Bass", "tops": "Becken weg", "bass": "Bass weg", "kick": "Kick weg",
                 "wurf": "Echo-Wurf", "hall": "Hall-Wurf", "sprung": "Springen", "tauch": "Tauchen (Filter zu)", "steig": "Steigen (wird dünn)",
                 "hoch": "Oktave hoch", "zerre": "Zerre", "strudel": "Strudel (Psy-Effekt voll)", "bremse": "Bandbremse",
                 "ruhe": "Ruhebild zeigen (beim Loslassen; mit Musik gleich Party)",
                 "autotune": "Autotune hart (Robot, solange gehalten)", "mikrorec": "Mikro aufnehmen (solange gehalten)", "": "nichts"}
    ZEIT_EFFEKTE = ("roll", "steig", "hoch", "zerre", "strudel", "bremse")

    def effekt(self, key, an):
        """Einen Halte-Effekt ein- oder ausschalten – die eine Stelle für Tasten, Finger und „alles loslassen“."""
        if key == "ruhe":                                       # Hotkey „Ruhebild zeigen“: kommt beim Loslassen
            if not an:
                self.ruhe_zeigen()
            return
        if key in self.ZEIT_EFFEKTE:
            return self.halte_effekt(key, an)
        if key == "autotune":
            return self.autotune_hart(an)
        if key == "mikrorec":
            return self.mikro_halten(an)
        {"wurf": self.echo_wurf, "sprung": self.springen, "hall": self.hall_wurf, "tauch": self.tauchen}.get(key, lambda an_: self.live_setzen(key, an_))(an)

    def halte_effekt(self, key, an):
        """Effekte, die sich beim Halten entwickeln oder einen Regler verbiegen. Loslassen stellt alles wieder her."""
        if an == (key in self.halte_an):
            return
        g = self.projekt["g"]
        if an:
            self.halte_an[key] = time.monotonic()
        else:
            self.halte_an.pop(key, None)
        if key == "roll":                                       # Wirbel: 1/4 → 1/8 → 1/16 → 1/32, jede halbe Zählzeit kürzer (halte_lauf)
            self.roll_stufe = -1
            if not an:
                self.ton.cmd(c="g", k="stutter", v=M.STOTTER[self.e["stotter"] % len(M.STOTTER)][0] if self.live.get("stutter") else 0)
        elif key == "steig" and not an:
            if not self.tauch:
                self.ton.cmd(c="g", k="filter", v=float(g.get("filter", 0.5)))
                self.ton.cmd(c="g", k="fres", v=float(g.get("fres", 0.25)))
        elif key == "hoch":
            self.ton.cmd(c="g", k="transpose", v=float(g.get("transpose", 0)) + (12 if an else 0))
        elif key == "zerre":
            self.ton.cmd(c="g", k="drive", v=max(0.8, float(g.get("drive", 0))) if an else float(g.get("drive", 0)))
        elif key == "strudel":
            self.ton.cmd(c="g", k="fx2_mix", v=1.0 if an else float(g.get("fx2_mix", 0)))
            self.ton.cmd(c="g", k="fx2_tiefe", v=max(0.75, float(g.get("fx2_tiefe", 0.5))) if an else float(g.get("fx2_tiefe", 0.5)))
        elif key == "bremse" and not an:
            if not self.wue:
                self.ton.cmd(c="g", k="bpm", v=float(g["bpm"]))
        if an:
            self.halte_lauf()

    def halte_lauf(self):
        """jedes Bild: die Effekte weiterführen, die sich über die Zeit entwickeln"""
        jetzt = time.monotonic()
        g = self.projekt["g"]
        schlag = 60.0 / max(40.0, float(g["bpm"]))
        if "roll" in self.halte_an:
            stufe = min(3, int((jetzt - self.halte_an["roll"]) / (schlag * 2)))      # alle zwei Zählzeiten eine Stufe kürzer
            if stufe != self.roll_stufe:
                self.roll_stufe = stufe
                self.ton.cmd(c="g", k="stutter", v=(4.0, 2.0, 1.0, 0.5)[stufe])
        if "steig" in self.halte_an:                            # über zwei Takte immer dünner und schärfer
            a = min(1.0, (jetzt - self.halte_an["steig"]) / (schlag * 8))
            self.ton.cmd(c="g", k="filter", v=0.56 + 0.4 * a)
            self.ton.cmd(c="g", k="fres", v=0.3 + 0.35 * a)
        if "bremse" in self.halte_an and self.e["clock"] != "extern" and not self.wue:   # das Band läuft aus: in gut einer Sekunde auf 40 %
            a = min(1.0, (jetzt - self.halte_an["bremse"]) / 1.2)
            self.ton.cmd(c="g", k="bpm", v=max(40.0, float(g["bpm"]) * (1.0 - 0.6 * a * a)))

    F_STANDARD = {"F1": "fill", "F2": "build", "F3": "stutter", "F4": "break",
                  "Muster:F1": "drums", "Muster:F2": "melodie", "Muster:F3": "stutter", "Muster:F4": "break",
                  "ALT+F1": "wurf", "ALT+F2": "hall", "ALT+F3": "sprung", "ALT+F4": "tauch"}

    def f_belegung(self, platz):
        key = (self.e.get("f_tasten") or {}).get(platz, self.F_STANDARD.get(platz, ""))
        return key if key in self.F_EFFEKTE else self.F_STANDARD.get(platz, "")

    def f_aktiv(self, key):
        """Ist dieser Halte-Effekt gerade an? (für Tastenlicht und Tastenkarte)"""
        if key in self.live:
            return bool(self.live[key])
        if key in self.ZEIT_EFFEKTE:
            return key in self.halte_an
        if key == "ruhe":
            return False
        if key == "autotune":
            return self.autotune_halt is not None
        if key == "mikrorec":
            return bool(self.mikro_an)
        return bool({"wurf": self.wurf, "hall": self.hallwurf, "sprung": self.sprung, "tauch": self.tauch}.get(key))

    def f_liste(self):
        def weiter(platz, d):
            namen = list(self.F_EFFEKTE)
            jetzt = self.f_belegung(platz)
            self.e.setdefault("f_tasten", {})[platz] = namen[(namen.index(jetzt) + (1 if d >= 0 else -1)) % len(namen)]
            json_speichern(EINST, self.e)
        z = []
        for titel, vor in (("In Raster, Klang und Mischer", ""), ("Im Spielen-Fenster", "Muster:"), ("Mit ALT gehalten", "ALT+")):
            z.append({"kopf": True, "text": titel + " – drehen oder antippen wechselt den Effekt"})
            for f in ("F1", "F2", "F3", "F4"):
                pl = vor + f
                z.append({"text": ("ALT + " if vor == "ALT+" else "") + f, "wert": lambda pl=pl: self.F_EFFEKTE[self.f_belegung(pl)],
                          "dreh": lambda d, pl=pl: weiter(pl, d), "ok": lambda pl=pl: weiter(pl, 1)})
        z += [{"kopf": True, "text": "Zurücksetzen"},
              {"text": "Alles wie ab Werk", "ok": lambda: (self.e.pop("f_tasten", None), json_speichern(EINST, self.e), self.melde("Halte-Tasten wie ab Werk", 2))}]
        self.liste = B.Liste(self, "Halte-Tasten F1–F4: wirken, solange gedrückt", z)

    def springen(self, an):
        """Halten: jeden Takt eine andere Variation (zufällig aus den gefüllten). Loslassen: zurück zur vorigen."""
        if an and not self.sprung:
            self.sprung = {"von": self.projekt["akt"], "scharf": False}
            self._sprung()
        elif not an and self.sprung:
            von, self.sprung = self.sprung["von"], None
            self.ton.cmd(c="muster", m=von)

    def _sprung(self):
        z = self.z
        jetzt = int(z[2]) if z else self.projekt["akt"]
        wahl = [i for i in range(M.NPAT) if not M.muster_leer(self.projekt["muster"][i]) and i != jetzt]
        if wahl:
            import random
            self.ton.cmd(c="muster", m=random.choice(wahl))

    def rec_setzen(self, an):
        self.rec = an
        self.ton.cmd(c="g", k="rec", v=1 if an else 0)
        self.melde("Aufnahme: gespielte Noten und Regler-Bewegungen landen im Muster" if an else "Aufnahme aus", 3)

    def mitschnitt_setzen(self, an):
        if an and self.dauertest_sperrt("Mitschnitt"):
            return
        self.mitschnitt = an
        self.mitschnitt_zeit = time.monotonic()
        self.ton.cmd(c="mitschnitt", an=an)
        if an:
            self.melde("Mitschnitt läuft (WAV in „aufnahmen“)")

    def tippen(self):
        jetzt = time.monotonic()
        self.tipps = [t for t in self.tipps if jetzt - t < 2.5] + [jetzt]
        if len(self.tipps) >= 3:
            d = (self.tipps[-1] - self.tipps[0]) / (len(self.tipps) - 1)
            self.glob_aendern("bpm", wert=60.0 / d)
            self.melde(f"Tempo {self.projekt['g']['bpm']:.0f}")
        else:
            self.melde("Tempo tippen … weiter")

    # ------------------------------------------------------------------ Schritte
    def schritt(self, t=None, pos=None):
        return self.muster["spuren"][self.spur if t is None else t][self.cur if pos is None else pos]

    def neuer_schritt(self, t):
        """Neuer Schritt aus der Vorgabe – immer mit allen 7 Feldern (auch Versatz), egal ob per Tipp oder SEL gesetzt"""
        neu = M.voll(self.vorgabe)
        if not self.ist_synth(t):
            neu[1], neu[2], neu[5] = 0, 1, 0
        return neu

    def schritt_setzen(self, t, pos, s):
        self.muster["spuren"][t][pos] = None if s is None else M.voll(s)   # nie ein kurzer Schritt im Projekt (sonst ändert Speichern/Laden ihn)
        self.muster_senden([t])

    def feld_tipp(self, t, pos):
        s = self.muster["spuren"][t][pos]
        gewaehlt = (t == self.spur and pos == self.cur)
        if t != self.spur:
            self.spur_wahl(t)
        self.cur = pos
        if s is None:
            self.schritt_setzen(t, pos, self.neuer_schritt(t))
        elif gewaehlt:
            self.schritt_setzen(t, pos, None)
        else:
            self.vorgabe = list(s)

    def schritt_dreh(self, feld, d):
        s = self.schritt()
        ziel = s if s else self.vorgabe
        if feld == 1:
            ziel[1] = M.skala_schritt(ziel[1], self.projekt["skala"], d) if self.ist_synth() else max(-24, min(24, ziel[1] + d))
            ziel[1] = max(-36, min(48, ziel[1]))
        elif feld == 0:
            ziel[0] = max(10, min(127, ziel[0] + 4 * d))
        elif feld == 2:
            ziel[2] = max(1, min(16, ziel[2] + d))
        elif feld == 3:
            ziel[3] = max(10, min(100, ziel[3] + 10 * d))
        if s:
            self.vorgabe = list(s)
            self.muster_senden([self.spur])
            if feld == 1 and not self.spielt():
                self.ton.cmd(c="trig", t=self.spur, n=s[1], v=s[0])
                self.vorhoer_aus = (time.monotonic() + 0.2, self.spur)

    def schritt_druck(self, feld):
        s = self.schritt()
        if not s:
            return self.melde("Erst einen Schritt setzen (Feld antippen oder SEL)")
        if feld == 1:
            s[5] = 0 if s[5] else 1
            self.melde("Slide an – gleitet in diesen Ton" if s[5] else "Slide aus")
        elif feld == 0:
            s[0] = 100 if s[0] >= 110 else 120
        elif feld == 2:
            s[4] = s[4] % 4 + 1
            self.melde(f"Wirbel ×{s[4]}" if s[4] > 1 else "Wirbel aus")
        elif feld == 3:
            self.muster["spuren"][self.spur][self.cur] = None
        self.muster_senden([self.spur])

    # ------------------------------------------------------------------ Beat bauen: Figur · Dichte · Drehen · Lebendig
    def figur_dreh(self, d):
        self.merken_sanft()
        key = (self.projekt["akt"], self.spur)
        n = generator.figuren_anzahl(self.spur, self.ist_synth())
        self.figur_nr[key] = (self.figur_nr.get(key, -1 if d > 0 else 0) + (1 if d > 0 else -1)) % n
        self.figur_name[key] = generator.figur(self.projekt, key[0], self.spur, self.figur_nr[key])
        self.muster_senden([self.spur])

    def dichte_dreh(self, d=0, wert=None):
        m = self.muster
        m.setdefault("dichte", [100] * M.NT)
        m["dichte"][self.spur] = max(5, min(100, m["dichte"][self.spur] + 5 * d if wert is None else wert))
        self.muster_senden([self.spur])

    def drehen(self, d):
        self.merken_sanft()
        generator.drehen(self.projekt, self.projekt["akt"], self.spur, 1 if d > 0 else -1)
        self.dreh_stand = getattr(self, "dreh_stand", 0) + (1 if d > 0 else -1)
        self.muster_senden([self.spur])

    def spur_leeren(self):
        self.merken()
        self.muster["spuren"][self.spur] = [None] * M.NSTEP
        self.muster_senden([self.spur])
        self.melde(f"{self.projekt['spuren'][self.spur]['name']} geleert (Rückgängig holt sie zurück)")

    def takt_kopieren(self):
        self.merken()
        generator.takt_kopieren(self.projekt, self.projekt["akt"], self.spur)
        self.muster_senden([self.spur])
        self.melde("Takt 1 auf alle Takte kopiert")

    def rmodus_wechsel(self):
        self.rmodus = {"schritt": "spur", "spur": "fein", "fein": "schritt"}[self.rmodus]
        self.melde({"spur": "Bauen: Figur · Dichte · Drehen · Lebendig – der Beat baut sich beim Drehen",
                    "fein": "Fein: Versatz (früher/später) · Wirbel · Slide · Spurlänge für den gewählten Schritt",
                    "schritt": "Schritt: Ton · Anschlag · Länge · Chance"}[self.rmodus], 3.5)

    def fein_dreh(self, feld, d):
        s = self.schritt()
        if not s:
            return self.melde("Erst einen Schritt setzen (Feld antippen oder SEL)")
        s[:] = M.voll(s)
        if feld == 6:
            s[6] = max(-50, min(50, (s[6] + 2 * d) if d else 0))
        elif feld == 4:
            s[4] = max(1, min(4, (s[4] + d) if d else 1))
        elif feld == 5:
            s[5] = 0 if s[5] else 1
        self.vorgabe = list(s)
        self.muster_senden([self.spur])

    # ------------------------------------------------------------------ Lied: Akkordfolge, Kette mit Wiederholungen, Stumm-Szenen, Übergang
    def akkorde_senden(self):
        for b in M.befehle_akkorde(self.projekt):
            self.ton.cmd(**b)
        self.dirty()

    def akkord_dreh(self, d):
        ak = self.projekt["akkorde"]
        i = max(0, min(7, self.akk_wahl))
        ak["stufen"][i] = max(-12, min(12, M.skala_schritt(ak["stufen"][i], self.projekt["skala"], 1 if d > 0 else -1))) if d else 0
        if i >= ak["n"]:
            ak["n"] = i + 1
        self.akkorde_senden()

    def akkord_anzahl(self, d=0, wert=None):
        ak = self.projekt["akkorde"]
        ak["n"] = max(1, min(8, ak["n"] + d if wert is None else wert))
        self.akk_wahl = min(self.akk_wahl, ak["n"] - 1)
        self.akkorde_senden()
        if ak["n"] == 1:
            self.melde("Akkordfolge aus – alles bleibt auf dem Grundton", 2)

    def akkord_dauer(self, d=1):
        ak = self.projekt["akkorde"]
        st = [x for x, _ in M.FOLGE_SCHRITTE]
        ak["schritte"] = st[max(0, min(len(st) - 1, st.index(ak["schritte"]) + (1 if d > 0 else -1)))]
        self.akkorde_senden()

    def kette_anhaengen(self):
        p = self.projekt
        if len(p["kette"]) >= M.KETTE_GRENZE:
            return self.melde(f"Die Kette ist voll ({M.KETTE_GRENZE} Einträge)")
        p["kette"].append(p["akt"])
        p["kette_n"] = (p.get("kette_n", []) + [1] * 32)[:len(p["kette"]) - 1] + [2]
        self.ket_wahl = len(p["kette"]) - 1
        self.dirty()

    def kette_dazu(self, m, n=2):
        """Muster m ans Ende der Kette (ist es schon der letzte Eintrag: einfach einmal öfter)."""
        p = self.projekt
        p["kette_n"] = (p.get("kette_n", []) + [1] * 32)[:len(p["kette"])]
        if p["kette"] and p["kette"][-1] == m:
            p["kette_n"][-1] = min(16, p["kette_n"][-1] + 1)
        elif len(p["kette"]) >= M.KETTE_GRENZE:
            return self.melde(f"Die Kette ist voll ({M.KETTE_GRENZE} Einträge)")
        else:
            p["kette"].append(m)
            p["kette_n"].append(n)
        self.ket_wahl = len(p["kette"]) - 1
        self.dirty()

    def kette_tipp(self, i):
        """Eintrag antippen = wählen; den gewählten nochmal antippen = Wiederholungen weiterschalten (1 · 2 · 4 · 8)."""
        p = self.projekt
        if i == self.ket_wahl and i < len(p["kette"]):
            p["kette_n"] = (p.get("kette_n", []) + [1] * 32)[:len(p["kette"])]
            p["kette_n"][i] = {1: 2, 2: 4, 4: 8}.get(p["kette_n"][i], 1)
            self.dirty()
        self.ket_wahl = i

    def kette_schieben(self, d):
        p = self.projekt
        i, j = self.ket_wahl, self.ket_wahl + d
        if not (0 <= i < len(p["kette"]) and 0 <= j < len(p["kette"])):
            return
        p["kette_n"] = (p.get("kette_n", []) + [1] * 32)[:len(p["kette"])]
        for liste in (p["kette"], p["kette_n"]):
            liste[i], liste[j] = liste[j], liste[i]
        self.ket_wahl = j
        self.kette_pos = -1
        self.dirty()

    def kette_leeren(self):
        if self.projekt["kette"]:
            self.merken()
        self.projekt["kette"], self.projekt["kette_n"] = [], []
        self.ket_wahl, self.kette_pos = 0, -1
        self.dirty()

    def mitschreiben_schalten(self):
        """Kette mitschreiben: einfach spielen und die Muster wechseln – Reihenfolge und Wiederholungen werden notiert."""
        self.mitschreiben = not self.mitschreiben
        self.mit = None
        if self.mitschreiben:
            self.kette_leeren()
            self.e["lied"] = False
            self.melde("Kette wird mitgeschrieben: Start drücken und die Muster wechseln, wie das Lied laufen soll", 5)
        else:
            self.melde(f"Mitschreiben beendet: {len(self.projekt['kette'])} Einträge – „Kette: an“ spielt sie ab", 4)

    def _mit_ablegen(self):
        if self.mit:
            self.kette_dazu(self.mit["m"], 0)
            p = self.projekt
            if p["kette"] and p["kette"][-1] == self.mit["m"]:
                p["kette_n"][-1] = max(1, min(16, self.mit["n"] + max(0, p["kette_n"][-1] - 1)))
        self.mit = None

    def kette_entfernen(self):
        p = self.projekt
        if not p["kette"]:
            return
        i = max(0, min(len(p["kette"]) - 1, self.ket_wahl))
        self.merken()
        del p["kette"][i]
        p["kette_n"] = (p.get("kette_n", []) + [1] * 32)[:len(p["kette"]) + 1]
        del p["kette_n"][i]
        self.ket_wahl = max(0, min(len(p["kette"]) - 1, i))
        self.kette_pos = -1
        self.dirty()

    def kette_wdh(self, d):
        p = self.projekt
        if not p["kette"]:
            return
        p["kette_n"] = (p.get("kette_n", []) + [1] * 32)[:len(p["kette"])]
        i = max(0, min(len(p["kette"]) - 1, self.ket_wahl))
        p["kette_n"][i] = max(1, min(16, p["kette_n"][i] + d))
        self.dirty()

    def stumm_maske(self):
        return sum(1 << i for i in range(M.NT) if self.projekt["spuren"][i]["p"]["mute"])

    def szene(self, i):
        """Stumm-Szene i: abrufen (wechselt genau auf dem nächsten Takt) – oder speichern, wenn „Speichern“ scharf ist."""
        p = self.projekt
        if self.sz_speichern:
            p["szenen"][i] = self.stumm_maske()
            self.sz_speichern = False
            self.dirty()
            return self.melde(f"Szene {i + 1} gespeichert: " + (", ".join(p["spuren"][t]["name"] for t in range(M.NT) if p["szenen"][i] >> t & 1) or "alle Spuren laut") + " stumm"[:6 if p["szenen"][i] else 0], 3)
        maske = p["szenen"][i]
        if maske is None:
            return self.melde(f"Szene {i + 1} ist leer – erst Spuren stumm schalten, dann „Speichern“ und die Szene antippen", 4)
        for t in range(M.NT):
            p["spuren"][t]["p"]["mute"] = 1 if maske >> t & 1 else 0
        self.ton.cmd(c="szene", v=maske)
        self.dirty()
        self.melde(f"Szene {i + 1}" + (" – ab dem nächsten Takt" if self.spielt() else ""), 1.5)

    def naechstes_muster(self):
        p = self.projekt
        if self.e["lied"] and p["kette"] and self.kette_pos >= 0 and not self.kette_haelt:
            return p["kette"][(self.kette_pos + 1) % len(p["kette"])]
        m = p["akt"]
        for _ in range(M.NPAT):
            m = (m + 1) % M.NPAT
            if not M.muster_leer(p["muster"][m]):
                return m
        return p["akt"]

    def uebergang(self, ziel=None):
        """In rund vier Takten zum nächsten Muster: Aufbau schwillt an, im letzten Takt setzen Kick und Bass aus, dann Einschlag."""
        z = self.z
        if not (z and z[0] > 0.5):
            return self.melde("Der Übergang braucht laufende Musik")
        if self.ueb:
            self.ueb_ende(abbruch=True)
            return self.melde("Übergang abgebrochen", 1.5)
        bpm = z[4] if z[4] > 20 else self.projekt["g"]["bpm"]
        sps = 60.0 / (bpm * 4)
        rest = 16 - int(z[1]) % 16
        jetzt = time.monotonic()
        self.ueb = {"ziel": self.naechstes_muster() if ziel is None else ziel, "vor": jetzt + (rest + 32) * sps, "ende": jetzt + (rest + 48) * sps, "stufe": 0}
        self.live_setzen("build", True)
        self.melde(f"Übergang → {M.MUSTER_NAMEN[self.ueb['ziel']]} (anderes Muster antippen ändert das Ziel)", 4)

    def ueb_ende(self, abbruch=False):
        self.ueb = None
        if not self.gedrueckt.get("F2"):
            self.live_setzen("build", False)
        if not self.gedrueckt.get("F4"):
            self.live_setzen("break", False)
        if not abbruch:
            self.ton.cmd(c="trig", t=7, n=0, v=120)

    def variation(self):
        frei = next((i for i in list(range(self.projekt["akt"] + 1, M.NPAT)) + list(range(self.projekt["akt"]))
                     if M.muster_leer(self.projekt["muster"][i])), None)
        if frei is None:
            return self.melde("Kein freier Platz – erst ein Muster leeren")
        self.merken()
        self.var_staerke = getattr(self, "var_staerke", 0) % 3 + 1
        self.projekt["muster"][frei] = generator.variation(self.projekt, self.projekt["akt"], self.var_staerke)
        self.muster_senden(m=frei)
        self.muster_wahl(frei)
        self.melde(f"Variation ({['leicht', 'deutlich', 'kräftig'][self.var_staerke - 1]}) liegt auf {M.MUSTER_NAMEN[frei]} – nochmal tippen = stärker", 4)

    # ------------------------------------------------------------------ Klänge und Stimmungen
    def spur_klang_senden(self, t):
        for b in M.befehle_spur(self.projekt, t):
            self.ton.cmd(**b)
        self.eigen_laden(t)
        self.kseite = 0
        self.dirty()

    def klang_speichern(self):
        sp = self.projekt["spuren"][self.spur]
        try:
            name = PR.speichern(DATEN, "klang", PR.klang_von(sp), sp["name"])
        except OSError as e:
            return self.melde("Speichern ging nicht – " + ("die Karte ist voll" if e.errno == 28 else str(e)[:60]), 6)
        self.liste = None
        self.melde(f"Klang gespeichert als „{name}“", 4)

    def klang_laden(self, inhalt=None, werk=None):
        self.merken()
        sp = self.projekt["spuren"][self.spur]
        if werk:
            PR.klang_setzen(sp, werk)
        else:
            PR.klang_auf(sp, inhalt)
        self.spur_klang_senden(self.spur)
        self.ton.cmd(c="trig", t=self.spur, n=0, v=110)
        self.vorhoer_aus = (time.monotonic() + 0.3, self.spur)

    def stimmung_speichern(self):
        try:
            name = PR.speichern(DATEN, "stimmung", PR.stimmung_von(self.projekt), self.projekt.get("stil", ""))
        except OSError as e:
            return self.melde("Speichern ging nicht – " + ("die Karte ist voll" if e.errno == 28 else str(e)[:60]), 6)
        self.liste = None
        self.melde(f"Stimmung gespeichert als „{name}“ (alle 8 Klänge, Effekte, Tempo)", 4)

    def stimmung_laden(self, inhalt):
        self.merken()
        PR.stimmung_auf(self.projekt, inhalt, mit_tempo=not self.spielt())
        self.alles_senden()
        self.liste = None
        self.melde(f"Stimmung „{inhalt.get('name', '')}“ – die Muster bleiben" + ("" if not self.spielt() else ", das Tempo auch"), 4)

    def stimmung_liste(self):
        z = [{"text": "＋ Jetzige Stimmung speichern", "farbe": B.GOLD2, "ok": self.stimmung_speichern},
             {"kopf": True, "text": "Eigene Stimmungen"}]
        eigene = PR.liste(DATEN, "stimmung")
        z += [{"text": n, "ok": lambda p=p: self.stimmung_laden(PR.lesen(p))} for n, p in eigene] or [{"text": "noch keine", "farbe": B.TX2}]
        z.append({"kopf": True, "text": "Ab Werk"})
        z += [{"text": n, "ok": lambda n=n: self.stimmung_laden(dict(PR.werk_stimmung(n), name=n))} for n in PR.WERK_NAMEN]
        self.liste = B.Liste(self, "Stimmung: alle 8 Klänge + Effekte (Muster bleiben)", z)

    def loesch_liste(self):
        z = []
        for art, titel in (("klang", "Eigene Klänge"), ("stimmung", "Eigene Stimmungen")):
            z.append({"kopf": True, "text": titel + " – antippen wirft sie in den Papierkorb"})
            z += [{"text": n, "wert": lambda: "löschen", "ok": lambda p=p: (PR.loeschen(DATEN, p), self.loesch_liste())} for n, p in PR.liste(DATEN, art)]
        z.append({"kopf": True, "text": "Gespeicherte Projekte"})
        z += [{"text": n, "wert": lambda: "löschen", "ok": lambda p=p: (PR.loeschen(DATEN, p), self.loesch_liste())} for n, p, _ in M.projekte(PROJEKTE)]
        if len(z) == 3:
            z.append({"text": "Es gibt noch nichts Eigenes", "farbe": B.TX2})
        self.liste = B.Liste(self, "Eigenes löschen (landet im Ordner „papierkorb“)", z)

    def werk_laden(self, name):
        self.merken()
        self.projekt = PR.werk(name)
        self.festhalten = self.kopie = None
        self.alles_senden()
        self.liste = None
        self.cur = self.seite = 0
        self.melde(f"Preset „{name}“ · {self.projekt['g']['bpm']:.0f} BPM · {M.tonart_text(self.projekt)}", 4)

    def noten_name(self, note, t=None):
        if not self.ist_synth(t):
            return f"{note:+d}" if note else "0"
        m = M.grundton_midi(self.projekt) + note
        return f"{M.NOTEN[m % 12]}{m // 12 - 1 + int(self.projekt['spuren'][self.spur if t is None else t]['p']['okt'])}"

    # ------------------------------------------------------------------ Projekt
    # ---- Tempo-Ziel beim Würfeln: frei (je nach Stil) · bleibt wie jetzt · fest (60–280 BPM)
    WURF_BPM = [0, -1] + list(range(60, 281))

    def wurf_bpm(self):
        try:
            v = int(self.e.get("wurf_bpm", 0))
        except (TypeError, ValueError):
            v = 0
        return v if v in self.WURF_BPM else 0

    def wurf_bpm_ziel(self, alt=None):
        v = self.wurf_bpm()
        if v == -1:
            return float((alt or self.projekt)["g"]["bpm"])
        return float(v) if v > 0 else None

    def wurf_bpm_text(self):
        v = self.wurf_bpm()
        return "frei (je nach Stil)" if v == 0 else ("bleibt wie jetzt" if v == -1 else f"{v} BPM")

    def wurf_bpm_dreh(self, d):
        i = self.WURF_BPM.index(self.wurf_bpm())
        v = self.WURF_BPM[max(0, min(len(self.WURF_BPM) - 1, i + (1 if d > 0 else -1) * (1 if abs(d) < 3 else 5)))]
        if v > 0:
            self.e["wurf_bpm_fest"] = v
        self.e["wurf_bpm"] = v
        json_speichern(EINST, self.e)
        self.melde("Tempo beim Würfeln: " + self.wurf_bpm_text(), 1.2)

    def wurf_bpm_umschalten(self):
        v = self.wurf_bpm()
        self.e["wurf_bpm"] = 0 if v else int(self.e.get("wurf_bpm_fest") or round(float(self.projekt["g"]["bpm"])))
        json_speichern(EINST, self.e)
        self.melde("Tempo beim Würfeln: " + self.wurf_bpm_text(), 1.2)

    def wuerfeln(self, stil=None, fertig=None):
        """fertig: ein im Hintergrund schon fertig gerechneter Wurf (radio.py) – dann wird hier nicht mehr gewürfelt,
        sondern nur noch hinübergeblendet. Alles andere bleibt genau gleich."""
        self.merken()
        self.var_start = self.kette_einschub = None            # neuer Track: eine vorher gewählte Variation zählt nicht mehr
        self.duenn = 0                                         # der neue Track kommt vollständig
        war = self.spielt()
        alt = self.projekt
        fest = [x for x in alt.get("fest", []) if 0 <= x < M.NT]
        # festgehaltene Spuren bleiben: hängt eine tonale dabei, bleibt auch die Tonleiter – sonst klänge sie schief
        stil_ = (fertig or {}).get("stil") or stil or self.stil()
        if not fertig:                                         # (ab 1.104) Probehören: der beste aus mehreren, im Hintergrund fertig gerechnet
            fertig = auslese.nehmen(self, stil_)
        else:
            auslese.zustand(self)["seit"] = time.monotonic()
        self.ms.wurf(stil_)
        art_ = (fertig or {}).get("art") or self.art()
        if art_ == "Gemischt":
            art_ = generator.art_waehlen(stil=stil_)
        if fertig:                                          # schon im Hintergrund gerechnet: Tonart und Leiter stehen darin
            vorgabe = fertig.get("vorgabe") if not any(x in (4, 5, 6) for x in fest) else None
            grund_, skala_ = fertig.get("grundton"), fertig.get("skala")
        else:
            vorgabe = None if any(x in (4, 5, 6) for x in fest) else self.handpan_vorgabe(stil_, art_)
        if fertig:
            pass
        elif vorgabe:                                       # „Tonart folgt der Handpan: automatisch“ – Grundton und Leiter als Vorgabe an den Würfel
            grund_, skala_ = vorgabe[0], vorgabe[1]
        elif any(x in (4, 5, 6) for x in fest) or not self.e.get("tonart_wandert", True):
            grund_, skala_ = alt["grundton"], (alt.get("skala") if any(x in (4, 5, 6) for x in fest) else None)
        else:                                               # durch die Tonarten wandern – nur in Sprüngen, die zur laufenden passen
            grund_, skala_ = generator.naechste_tonart(alt["grundton"], alt.get("skala", "Moll"), generator.skalen_fuer(stil_, art_))
        self.wurf_davor = json.dumps(M._packen(alt))          # für „zurück zum letzten Wurf“ (ZS3 + ALT)
        kette_alt, pos_alt = list(alt.get("kette") or []), self.kette_pos
        m_jetzt = int(self.z[2]) % M.NPAT if (self.z and war) else alt.get("akt", 0)
        ziel_bpm = self.wurf_bpm_ziel(alt)                  # Tempo-Ziel: der Track wird gleich für dieses Tempo gerechnet (sonst frei je nach Stil)
        if fertig and fertig.get("projekt") is not None:
            self.projekt = fertig["projekt"]                # der Wurf des Radios – vor Sekunden im Hintergrund fertig gerechnet
            for k_ in ("in_gain", "in_dly", "in_rev", "in_tune", "vol"):     # was am Aufbau hängt, gilt so, wie es jetzt steht
                if k_ in alt["g"]:
                    self.projekt["g"][k_] = alt["g"][k_]
            for t_ in range(M.NT):
                self.projekt["spuren"][t_]["p"]["midich"] = alt["spuren"][t_]["p"].get("midich", 0)
        else:
            self.projekt = generator.erzeugen(stil_, projekt=self.projekt, art=art_, grundton=grund_, skala=skala_, bpm=ziel_bpm)
        self.spielweise_neu(self.projekt)
        gedaechtnis.merken(self.projekt)                    # (ab 1.59) jetzt liegt der Wurf auf dem Tisch: der nächste soll anders werden.
        # Nur hier – der Würfel selbst schreibt nie ins Gedächtnis, damit „gleiche Saat = gleicher Track“ gilt und alte
        # Projekte unverändert laden.
        self.festhalten = self.kopie = None
        self.kette_haelt = False                            # neuer Track: die Kette läuft wieder
        if vorgabe:
            self.hp_laufend = None                          # der neue Track steht schon in der Tonart der Handpan
            self.hp_hinweis = (time.monotonic() + 8.0, vorgabe[2])
        if fest:
            generator.festhalten(self.projekt, alt, fest)
            if 5 in fest:                                   # die festgehaltene Melodie bekommt ihren Bogen und ihre zweite Stimme neu
                generator.spielweisen(self.projekt)
            else:
                generator.komposition_setzen(self.projekt)      # (Motiv, Signatur und B-Teil passen zum festgehaltenen Bass)
        self.cur = self.seite = 0
        if self.kette_pos >= len(self.projekt.get("kette") or []):
            self.kette_pos = -1                             # (die neue Kette ist kürzer – Play beginnt ohnehin neu; gefunden vom ✎-Halten-Zufallstest)
        ziel_ = None
        if war and self.e["lied"] and self.projekt.get("kette"):
            # mitten im Lied: das neue Lied geht an der passenden Stelle weiter (voll bleibt voll, Break bleibt Break)
            pos_, ziel_ = M.kette_anschluss(kette_alt, pos_alt, self.projekt["kette"], m_jetzt)
            self.kette_pos = pos_
            n_ = ((self.projekt.get("kette_n") or []) + [1] * 32)[pos_]
            self.kette_rest = max(1, n_ - 2) if n_ > 2 else n_   # (der Übergang selbst braucht schon ein paar Takte davon)
            self.kette_scharf = False
            self.kette_halt = None
        if war and self.e.get("wuerfel_ueb", True) and not self.ueb and self.z and self.z[0] > 0.5:
            if self.wue:                                    # noch mitten im vorigen Übergang: dessen geliehene Effekte zurück
                self.wue = None
                wechsel.live_zurueck(self)
            wechsel.starten(self, alt, self.e.get("ueb_art") if self.e.get("ueb_art") in wechsel.NAMEN else None, ziel=ziel_)   # in ein paar Takten hinüberwandern
            self.dirty()
            return
        if ziel_ is not None:
            self.projekt["akt"] = ziel_
        self.alles_senden()
        bau_ = self.projekt.get("bau", "")
        self.melde(f"Neuer Track: {self.projekt['name']}" + (f" ({self.projekt['hiphop_art']})" if self.projekt.get("hiphop_art") not in (None, "", self.projekt.get("stil")) else "") +
                   f" · {self.projekt.get('art', '')}" + (f" · Bauart {bau_}" if bau_ and bau_ != "Grundform" else "") +
                   (f" · Ausreißer: {', '.join(self.projekt['ausreisser'])}" if self.projekt.get("ausreisser") else "") +
                   (f" · Melodie: {(self.projekt.get('melodie') or {}).get('art')}" if (self.projekt.get("melodie") or {}).get("art") else "") +
                   (f" · Zitat: {self.projekt['melodie']['zitat']}" if (self.projekt.get("melodie") or {}).get("zitat") else "") +
                   (" · Aufnahme statt Synth (Synth-Sorten verbannt)" if any("Aufnahme statt" in str(h_) for h_ in self.projekt.get("synth_hinweis") or []) else "") +
                   (f" · {self.spielmethode_text()}" if M.spielmethode(self.projekt) == "bogen" else "") +
                   (f" · Lied: {self.projekt['form']}" if self.e.get("lied") and self.projekt.get("form") else "") +
                   f" · {self.projekt['g']['bpm']:.0f} BPM · {M.tonart_text(self.projekt)}", 5)

    # ---- MIDI-Thru: Stand fürs Menü (kommt alle 2 s mit der Geräteliste aus der Ton-Maschine) ----
    def thru_text(self):
        if not self.e.get("midi_thru", True):
            return "aus – nichts wird weitergeleitet"
        tl = self.geraete.get("thru_letzt")
        if not tl:
            return "an · noch nichts angekommen"
        try:
            vor = max(0, int(time.time() - float(tl[1])))
        except (TypeError, ValueError, IndexError):
            return "an"
        was = f"{tl[0]} ({tl[2]})" if len(tl) > 2 and tl[2] else str(tl[0])
        return f"an · zuletzt weitergeleitet: {was} vor {vor} s" if vor < 3600 else f"an · zuletzt weitergeleitet: {was} vor über einer Stunde"

    def din_text(self):
        g = self.geraete
        d = g.get("din", "")
        if d == "direkt":
            t = "DIN-Buchse direkt" + (" · " + g["din_baud"] if g.get("din_baud") else "")
        elif d == "über JACK":
            t = "über JACK"
        elif d == "belegt":
            return "DIN-Buchse belegt " + (g.get("din_fehler") or "(ein anderes Programm hat sie)")
        elif d == "geht nicht":
            return "DIN-Buchse geht nicht: " + (g.get("din_fehler") or "lässt sich nicht öffnen")
        else:
            return "nicht gefunden"
        return t + " · " + self.din_aus_text()

    def din_aus_text(self):
        z = self.geraete.get("din_geschrieben")
        if not z:
            return "an den DIN-Ausgang noch nichts geschrieben"
        try:
            vor = max(0, int(time.time() - float(z)))
        except (TypeError, ValueError):
            return ""
        return f"zuletzt an DIN-Ausgang geschrieben vor {vor} s" if vor < 3600 else "an den DIN-Ausgang seit über einer Stunde nichts"

    # ---- Mithören: gespielte Noten (Handpan …) → Tonart ----
    def gehoert_text(self):
        jetzt = time.monotonic()
        n = [x for x, z_ in self.gehoert if jetzt - z_ < 60][-10:]
        return " ".join(f"{M.NOTEN[x % 12]}{x // 12 - 1}" for x in n) if n else "noch nichts – spiel ein paar Töne"

    def tonart_erkennen(self):
        """Aus den Tönen der letzten zwei Minuten: (Grundton 0–11, Skala, wie viele verschiedene Töne) oder None.
        Grundton = der tiefste Ton, der mehr als einmal vorkam (bei der Handpan der „Ding“); Skala = die engste, in die alle Töne passen."""
        jetzt = time.monotonic()
        noten = [x for x, z_ in self.gehoert if jetzt - z_ < 120]
        klassen = {}
        for x in noten:
            klassen[x % 12] = klassen.get(x % 12, 0) + 1
        if len(klassen) < 3:
            return None
        oft = [x for x in noten if noten.count(x) >= 2] or noten
        grund = min(oft) % 12
        rel = {(k - grund) % 12 for k, c in klassen.items() if c >= 2 or len(noten) < 24}      # erst bei vielen Tönen zählt ein einzelner als Ausrutscher
        beste = None
        for name in ("Moll", "Dorisch", "Phrygisch", "Dur", "Harmonisch", "Hijaz", "Pentatonik"):
            sk = set(M.SKALEN[name])
            fehlt = len(rel - sk)
            wert = (fehlt, len(sk - rel))
            if beste is None or wert < beste[0]:
                beste = (wert, name)
        return (grund, beste[1], len(klassen)) if beste and beste[0][0] <= 1 else (grund, self.projekt.get("skala", "Moll"), len(klassen))

    def tonart_text(self):
        e_ = self.tonart_erkennen()
        return f"{M.NOTEN[e_[0]]} {e_[1]} ({e_[2]} verschiedene Töne gehört) – antippen übernimmt" if e_ else "braucht mindestens drei verschiedene Töne"

    def tonart_aus_gehoert(self, still=False):
        e_ = self.tonart_erkennen()
        if not e_:
            return None if still else self.melde("Noch zu wenig gehört – spiel ein paar Töne auf der Handpan", 3)
        if (e_[0], e_[1]) == (int(self.projekt["grundton"]) % 12, self.projekt["skala"]):
            return None if still else self.melde(f"Passt schon: {M.NOTEN[e_[0]]} {e_[1]}", 2)
        if still and time.monotonic() - getattr(self, "tonart_zeit", 0) < 4.0:
            return                                             # von selbst höchstens alle paar Sekunden umstellen
        self.tonart_zeit = time.monotonic()
        self.tonart(grundton=e_[0], skala=e_[1])

    # ---- Tonart folgt der Handpan: aus / vorschlagen / automatisch (gehoer.py: gleitendes Fenster, Hysterese) ----
    HANDPAN_ARTEN = ("aus", "vorschlagen", "automatisch")

    def handpan_art(self):
        return self.e.get("tonart_handpan") if self.e.get("tonart_handpan") in self.HANDPAN_ARTEN else "aus"

    def handpan_art_dreh(self, d=1):
        a = self.HANDPAN_ARTEN
        self.e["tonart_handpan"] = a[(a.index(self.handpan_art()) + (1 if (d or 1) > 0 else -1)) % len(a)]
        json_speichern(EINST, self.e)
        self.hp_vorschlag = self.hp_laufend = self.hp_abgelehnt = None
        if self.handpan_art() == "aus":
            self.ohr.vergessen()

    def handpan_kanal(self):
        """Der MIDI-Kanal der Handpan aus dem gemeinsamen MIDI-Weg (Thru „Kanal rein“) – 0 = alle Kanäle zählen"""
        try:
            return int((getattr(self.gm, "weg", None) or {}).get("thru", (True, 0, 0))[1])
        except (TypeError, ValueError, IndexError, AttributeError):
            return 0

    def handpan_note(self, note, kanal=0, vel=100):
        """Eine mitgehörte Note: ist „Tonart folgt der Handpan“ an, hört das Gehör mit; ist „Tekk hört zu“ an, zählt sie als
        Spielaktivität (mitspiel.py). Ist beides aus, geschieht nichts."""
        soll = self.handpan_kanal()
        if soll and kanal and kanal != soll:                    # ein anderes Gerät (Keytar …) auf einem anderen Kanal
            return
        if self.hoert_zu():
            self.mitspiel.note(note, vel, time.monotonic())
        art = self.handpan_art()
        if art == "aus":
            return
        e_ = self.ohr.note(note, time.monotonic())
        if not e_:
            return
        k = (e_["grund"], e_["skala"])
        if art == "vorschlagen":
            passt = k == (int(self.projekt["grundton"]) % 12, self.projekt["skala"])
            self.hp_vorschlag = None if (passt or k == self.hp_abgelehnt) else e_
        elif self.e.get("tonart_laufend") and k != self.hp_abgelehnt:
            self.hp_laufend = k                                 # wird am Phrasenende angewandt (handpan_takt)

    def handpan_vorgabe(self, stil, art):
        """Für den Würfel (nur „automatisch“): (Grundton, Leiter, Hinweis) – die Leiter der Handpan, oder die nächstliegende,
        die Stil und Würfel-Art erlauben (Dark Psy bleibt dunkel). None: nichts (sicher) gehört oder ausgeschaltet."""
        if self.handpan_art() != "automatisch":
            return None
        e_ = self.ohr.entscheiden(time.monotonic())
        if not e_:
            return None
        skala, angepasst = gehoer.leiter_fuer_genre(e_["skala"], generator.skalen_fuer(stil, art))
        n = M.NOTEN[e_["grund"] % 12]
        hinweis = f"Handpan: {gehoer.text(e_)} – {stil} erlaubt das nicht: {n} {skala}" if angepasst else f"Tonart von der Handpan: {gehoer.text(e_)}"
        return e_["grund"] % 12, skala, hinweis

    def handpan_text(self):
        if self.handpan_art() == "aus":
            return "aus"
        e_ = self.ohr.entscheiden(time.monotonic())
        if e_:
            return f"{gehoer.text(e_)} · sicher {e_['sicher'] * 100:.0f} %"
        roh = self.ohr.lesen(time.monotonic())
        return f"vielleicht {gehoer.text(roh)} – hört noch zu" if roh else f"noch zu wenig gehört (ab {gehoer.MIN_TOENE} verschiedenen Tönen)"

    def handpan_leiste(self):
        """Was die Leiste dezent zeigt → (Zeile 1, Zeile 2, antippbar?) oder None"""
        v = self.hp_vorschlag
        if v and self.handpan_art() == "vorschlagen":
            return f"Handpan: {gehoer.text(v)}", "übernehmen?", True
        if self.hp_tempo[0]:                                   # Tempo aus dem Spiel – nur bei stehender Musik, nur als Vorschlag
            return f"Handpan: ~{round(self.hp_tempo[0])} BPM", "übernehmen?", True
        if self.hp_hinweis[1] and time.monotonic() < self.hp_hinweis[0]:
            return self.hp_hinweis[1], "", False
        if self.hoert_text:                                    # „hört zu · du spielst“ / „… antwortet“ – klein und ohne Knopf
            return self.hoert_text, "", False
        return None

    def handpan_tipp(self):
        """Antippen des Hinweises in der Leiste: Tonart oder Tempo der Handpan übernehmen."""
        if self.hp_tempo[0] and not (self.hp_vorschlag and self.handpan_art() == "vorschlagen"):
            return self.hoert_tempo_uebernehmen()
        return self.handpan_uebernehmen()

    def handpan_uebernehmen(self):
        """Antippen des Hinweises (oder der Menüzeile): der laufende Track bekommt Grundton und Leiter der Handpan – mit Rückgängig."""
        e_ = self.hp_vorschlag or self.ohr.entscheiden(time.monotonic())
        if not e_:
            return self.melde("Noch nichts sicher erkannt – spiel ein paar Töne auf der Handpan", 2.5)
        self.hp_vorschlag = None
        self.hp_abgelehnt = (e_["grund"], e_["skala"])          # dieselbe Tonart wird nicht nochmal angeboten
        if self.hp_abgelehnt == (int(self.projekt["grundton"]) % 12, self.projekt["skala"]):
            return self.melde(f"Passt schon: {gehoer.text(e_)}", 2)
        self.merken()
        self.tonart(grundton=e_["grund"], skala=e_["skala"])
        self.dirty()
        self.melde(f"Tonart von der Handpan: {gehoer.text(e_)} · Rückgängig nimmt es zurück", 3)

    def handpan_takt(self):
        """Jedes Bild: wartet eine Tonart auf den laufenden Track („auch laufenden Track anpassen“), kommt sie am Phrasenende
        (das Muster beginnt von vorn) – steht die Musik, sofort. Mit Rückgängig; dieselbe Tonart kommt danach nicht von selbst wieder."""
        z = self.z
        schritt_ = int(z[1]) if (z and z[0] > 0.5) else -1
        ende = schritt_ < 0 or schritt_ < self.hp_schritt
        self.hp_schritt = schritt_
        k = self.hp_laufend
        if not k or not ende:
            return
        self.hp_laufend = None
        if self.handpan_art() != "automatisch" or not self.e.get("tonart_laufend") or self.ueb or self.wue:
            return
        p = self.projekt
        skala, angepasst = gehoer.leiter_fuer_genre(k[1], generator.skalen_fuer(p.get("stil"), p.get("art")))
        self.hp_abgelehnt = k
        if (k[0] % 12, skala) == (int(p["grundton"]) % 12, p["skala"]):
            return
        self.merken()
        self.tonart(grundton=k[0], skala=skala)
        self.dirty()
        self.hp_hinweis = (time.monotonic() + 8.0, f"Handpan → {M.NOTEN[k[0] % 12]} {skala}" + (" (Stil-Leiter)" if angepasst else ""))
        self.melde(f"Tonart folgt der Handpan: {M.NOTEN[k[0] % 12]} {skala} · Rückgängig nimmt es zurück", 3)

    # ---- Mitspielen: „Tekk hört zu“ (mitspiel.py, ab 1.48) ----
    def hoert_zu(self):
        """Ist „Tekk hört zu“ eingeschaltet? (nur am Zynthian sinnvoll – nur dort kommen MIDI-Noten an)"""
        return bool(self.e.get("hoert_zu"))

    def hoert_schalten(self, neu=None, melden=True):
        """an/aus – Standard ist aus (er entscheidet). Beim Ausschalten geht alles sofort auf das heutige Verhalten zurück."""
        self.e["hoert_zu"] = (not self.hoert_zu()) if neu is None else bool(neu)
        for k_, v_ in mitspiel.STANDARD.items():                # sinnvolle Vorgaben, sobald es zum ersten Mal an ist
            self.e.setdefault(k_, v_)
        self.einst_speichern()
        if not self.hoert_zu():
            self.hoert_aus()
        else:
            self.mitspiel.stellen(self.e)
        if melden:
            self.melde("Tekk hört zu: " + (f"an · {self.e['hoert_platz']} · Antwort {self.e['hoert_antwort']}"
                                           if self.hoert_zu() else "aus"), 2.5)
        self.dirty()

    def hoert_aus(self):
        """Alles zurück auf neutral: keine Versätze, keine Antwort, zweite Stimme wie im Projekt."""
        self.mitspiel.aus()
        self.hoert_text = ""
        self.hp_tempo = (0.0, 0.0, 0.0)
        if self.hoert_zusatz:
            self.hoert_zusatz = False
            self.regie.antwort_aus()
        self._zweit_setzen(True)

    def hoert_dreh(self, key, d=1):
        """Eine Einstellung weiterdrehen (Platz machen · Antwort · Pause ab) – gehört zum Gerät, nicht zum Projekt."""
        werte = {"hoert_platz": list(mitspiel.PLATZ), "hoert_antwort": list(mitspiel.ANTWORT), "hoert_pause": list(mitspiel.PAUSE_TAKTE)}[key]
        jetzt_ = mitspiel.wert(self.e, key)
        self.e[key] = werte[(werte.index(jetzt_) + (1 if (d or 1) > 0 else -1)) % len(werte)]
        self.einst_speichern()
        self.mitspiel.stellen(self.e)
        self.dirty()

    def hoert_grundwert(self, key):
        self.e[key] = mitspiel.STANDARD[key]
        self.einst_speichern()
        self.mitspiel.stellen(self.e)

    def hoert_dynamik_schalten(self, d=0):
        self.e["hoert_dynamik"] = not mitspiel.wert(self.e, "hoert_dynamik")
        self.einst_speichern()
        self.dirty()

    def _zweit_setzen(self, an):
        """Die zweite Stimme im Kern an/aus, ohne das Projekt zu ändern (tm_zweit gilt sofort: klingende Töne laufen aus,
        es kommen nur keine neuen dazu). Gemerkt wird nur, ob der Zuhörer sie gerade zurückhält – schickt die Oberfläche
        die Spielweise neu (Würfel, Laden, Umschalten), setzt sie die Marke zurück und der Zuhörer hält sie wieder an."""
        if bool(an) == (not self._zweit_aus):
            return
        self._zweit_aus = not bool(an)
        # auch die Extra-Melodie und die Begleitfigur machen der Handpan Platz (Percussion, Halteton und Akzent bleiben)
        self.regie.extra_aus = sum((1 << i) | (128 if sp["rolle"] == "melodie" else 0) for i, sp in enumerate(M.extra_spuren(self.projekt))
                                   if sp["rolle"] in ("melodie", "figur")) if self._zweit_aus else 0
        for b in M.befehle_zweit(self.projekt):
            self.ton.cmd(**(dict(b, an=0) if self._zweit_aus else b))

    def hoert_takt_lauf(self, jetzt, z):
        """Je Bild: Spielaktivität fortschreiben, Platz machen, Antworten setzen. → Versätze für die Regie ({} = nichts).
        Alles hier ist Rechnen im Oberflächen-Faden – im Ton-Rückruf passiert nichts."""
        if not self.hoert_zu():
            if self.hoert_text or self.mitspiel.ohr.gesehen:
                self.hoert_aus()
            return {}
        spielt_ = bool(z is not None and z[0] > 0.5)
        m_ = int(z[2]) if z is not None else self.projekt["akt"]
        bpm_ = float(z[4]) if (z is not None and z[4] > 0) else float(self.projekt["g"]["bpm"])
        takt_nr = int(z[18]) if z is not None else 0
        plan = self.mitspiel.takt(jetzt, self.e, self.projekt, m_, bpm_, takt_nr, int(z[1]) if z is not None else 0,
                                  spielt_ and not (self.wue or self.ueb or self.sprung or self.bearbeiten))
        if plan["antwort_aus"] and self.hoert_zusatz:
            self.hoert_zusatz = False
            self.regie.antwort_aus()
        a = plan["antwort"]
        if a and self.regie.antwort_frei():
            schritte, laenge, name = a
            if self.regie.antwort_senden({5: schritte}, laenge):
                self.hoert_zusatz = True
                self.ms.mitspiel(f"Antwort {name}")
        elif a:
            self.mitspiel.warte_antwort = True                  # im nächsten Takt liegt schon ein Fill: eine Grenze später
            self.mitspiel.antwort = None
        self._zweit_setzen(plan["zweit_an"])
        if plan["text"] != self.hoert_text:
            self.hoert_text = plan["text"]
            self.ms.mitspiel(plan["text"].replace("hört zu · ", ""))
        return plan["versatz"]

    def hoert_tempo(self, jetzt):
        """Tempo-Vorschlag aus dem Spiel – nur, wenn keine Clock von außen kommt und die Musik steht. Nie von selbst
        übernommen (die Takt-Quelle wird allein im MIDI-Weg umgestellt): der Vorschlag ist antippbar."""
        if not self.hoert_zu() or self.spielt() or self.e.get("clock") == "extern" or (self.z is not None and self.z[17] > 0.5):
            if self.hp_tempo[0]:
                self.hp_tempo = (0.0, 0.0, 0.0)
            return 0.0
        if jetzt - self.hp_tempo[2] < 1.5:
            return self.hp_tempo[0]
        bpm, sicher = self.mitspiel.ohr.tempo(float(self.projekt["g"]["bpm"]))
        if bpm and self.hp_tempo[0] and abs(bpm / self.hp_tempo[0] - 1.0) > 0.03:
            bpm = 0.0                                           # erst beim zweiten Mal dasselbe Tempo (Einrasten)
        self.hp_tempo = (bpm, sicher, jetzt)
        return bpm

    def hoert_tempo_text(self):
        if not self.hoert_zu():
            return "„Tekk hört zu“ ist aus"
        if self.spielt():
            return "nur bei stehender Musik (der Takt wird nie von selbst geändert)"
        if self.e.get("clock") == "extern":
            return "der Takt kommt von außen (TR-8S) – bleibt, wie er ist"
        bpm = self.hp_tempo[0]
        return f"~{round(bpm)} BPM – antippen übernimmt" if bpm else "noch kein klarer Puls gehört"

    def hoert_tempo_uebernehmen(self):
        bpm = self.hp_tempo[0]
        if not bpm or self.spielt():
            return self.melde("Tempo aus der Handpan gibt es nur bei stehender Musik", 2.5)
        self.merken()
        self.glob_aendern("bpm", wert=round(bpm))
        self.hp_tempo = (0.0, 0.0, 0.0)
        self.melde(f"Tempo von der Handpan: {round(bpm)} BPM · Rückgängig nimmt es zurück", 3)

    # ---- Würfel festhalten ----
    def fest_schalten(self, t=None):
        """Diese Spur bleibt beim Würfeln, wie sie ist (Klang und Schritte) – der Rest wird neu."""
        t = self.spur if t is None else t
        fest = set(self.projekt.get("fest", []))
        (fest.discard if t in fest else fest.add)(t)
        self.projekt["fest"] = sorted(fest)
        self.dirty()
        name = self.projekt["spuren"][t]["name"]
        self.melde(f"{name} bleibt beim Würfeln" if t in fest else f"{name} wird wieder mitgewürfelt", 2)

    # ---- Daumen hoch / runter ----
    def spur_kennung(self, t=None):
        """Kennung des Klangs einer Spur: Sample („frei/kick Dub 1“, „kick/Rund“) oder – ab 1.37 – Synth-Sorte
        („synth/Acid Säge hell scharf“, siehe geschmack.py). None bei eigenen Klängen."""
        sp = self.projekt["spuren"][self.spur if t is None else t]
        if sp["p"].get("typ", 0) >= 0.5:
            return geschmack.synth_kennung(sp)
        eig = sp.get("eigen", "")
        if eig.startswith("frei/"):
            return eig
        nr = int(sp["p"].get("sample", 0))
        return klang.NAMEN[nr] if not eig and nr < len(klang.NAMEN) else None

    def wurf_bewerten(self, gut):
        """Den ganzen Wurf bewerten – die Mischung, nicht einen einzelnen Klang. Gut: alle Klänge darin und die Verbindung
        Stil + Art bekommen einen Pluspunkt. Schlecht: je einen Minuspunkt (kein Bann), und es wird gleich neu gewürfelt."""
        if self.dauertest_sperrt("Bewerten"):
            return
        p = self.projekt
        klaenge = [k for k in (self.spur_kennung(t) for t in range(M.NT)) if k]
        marke = (p.get("name"), p.get("saat"))
        if getattr(self, "wurf_bewertet", None) == (marke, gut):
            if gut:                                              # (ab 1.104) nochmal „+“: ein verwandter Track
                return self.mehr_davon()
            return self.melde("Dieser Wurf ist schon bewertet", 1.5)
        if getattr(self, "wurf_bewertet", (None, None))[0] == marke:     # Meinung geändert: die erste Bewertung zurücknehmen
            geschmack.wurf(klaenge, p.get("stil", ""), p.get("art", "Klassisch"), not self.wurf_bewertet[1])
        geschmack.wurf(klaenge, p.get("stil", ""), p.get("art", "Klassisch"), gut)
        self.wurf_bewertet = (marke, gut)
        geschmack.notieren("wurf gut" if gut else "wurf schlecht", p)
        self.geschmack_geaendert = time.monotonic()
        if gut:
            return self.melde(f"Guter Wurf – gemerkt: {p.get('stil', '')} · {p.get('art', '')} und seine {len(klaenge)} Klänge kommen öfter · nochmal + = Mehr davon", 3)
        self.melde("Wurf passt nicht – gemerkt. Es wird neu gewürfelt …", 2)
        self.wuerfeln(self.stil())

    # ---- Wurfkarte: Tipp auf den Namen oben – alles über den Wurf auf einen Blick, mit Bewertung des Wurfs und des letzten Übergangs ----
    def wurfkarte(self):
        p = self.projekt
        g = p["g"]
        ausr = set(p.get("ausreisser") or [])
        z = [{"kopf": True, "text": f"{p.get('name', '')}" + (f" · {p['hiphop_art']}" if p.get("hiphop_art") not in (None, "", p.get("stil")) else "")},
             {"text": "Tempo · Tonart", "wert": lambda: f"{float(g['bpm']):.0f} BPM · {M.tonart_text(p)}"},
             {"text": "Art · Bauart", "wert": lambda: f"{p.get('art', '')} · {p.get('bau', '') or 'Grundform'}"},
             {"text": "Liedform", "wert": lambda: (p.get("form", "") or "–") + (lambda n_, m_: f" · {n_} Abschnitte · {int(m_)}:{int(m_ * 60) % 60:02d} min" if n_ else "")(
                 len(p.get("kette") or []), sum(max(1, int(a_)) * p["muster"][b_]["len"] for a_, b_ in zip(p.get("kette_n") or [], p.get("kette") or [])) / 4.0 / max(40.0, float(g["bpm"])))},
             # ab 1.66: Teile, in denen die Melodie ganz aussetzt (nur Bass, Drums und Atmosphäre)
             {"text": "Teile ohne Melodie", "wert": lambda: ", ".join(str(t_.get("name", "Teil")) + f" ({int(t_.get('takte') or 0)} Takte)"
                                                                      for t_ in (p.get("teile") or []) if t_.get("ohne_melodie")) or "–"},
             # ab 1.59: der Track-Charakter und die Überraschung – damit man weiß, was dieser Wurf anders macht
             {"text": "Charakter", "wert": lambda: (f"{p['charakter']} – {charakter.text(p['charakter'])}" if p.get("charakter") else "–")},
             {"text": "Groove", "wert": lambda: (charakter.groove_text(p["charakter"]) if p.get("charakter") in charakter.CHARAKTERE else "–")},
             {"text": "Kick", "wert": lambda: (f"{p['kick_art']} – {generator.KICK_ARTEN[p['kick_art']]['text']}"
                                               if p.get("kick_art") in generator.KICK_ARTEN else "–")},
             {"text": "Besonderes", "wert": lambda: (", ".join(
                 ([f"Halbzeit auf {M.MUSTER_NAMEN[p['halbzeit']]}"] if p.get("halbzeit") is not None else [])
                 + (["Loch (Break ohne Kick und Hats)"] if p.get("loch") else [])) or "–")},
             dict({"text": "Überraschung", "wert": lambda: (p.get("ueberraschung_text") or p.get("ueberraschung") or "–")},
                  **({"farbe": B.GOLD} if p.get("ueberraschung") else {})),
             {"text": "Melodie", "wert": lambda: (lambda m_: f"{m_.get('art', '')} · {m_.get('motiv', '')}" + (f" ({m_.get('quelle')})" if m_.get("zitat") else "")
                                                  + (f" · {round(100 * float(m_['punkte']))} %" if m_.get("punkte") else "")
                                                  if m_.get("art") else "–")(p.get("melodie") or {})},
             # ab 1.67: der Bass-Bogen (wie sich die Bassfigur über das Lied entwickelt) und die Textur-Schicht
             {"text": "Bass-Bogen", "wert": lambda: bassbogen.karten_text(p)},
             {"text": "Textur-Schicht", "wert": lambda: textur.karten_text(p)},
             {"text": "Melodie-Bögen (antippen: Kurz ⇄ Bögen)", "wert": self.spielmethode_text, "ok": self.spielmethode_setzen,
              "dreh": lambda d=1: self.spielmethode_setzen("bogen" if d > 0 else "kurz"), "farbe": B.GOLD},
             {"text": "Zweite Stimme (antippen: aus → im Drop → durchgehend)", "wert": self.zweitstimme_text, "ok": self.zweitstimme_setzen,
              "dreh": lambda d=1: self.zweitstimme_setzen(d=d), "farbe": B.GOLD},
             {"text": "  ihr Klang (antippen = gut ⇄ offen · links = raus, nächste Paarung)", "wert": self.zweit_klang_text,
              "ok": lambda: self.zweit_klang_bewerten(True), "dreh": lambda d=1: self.zweit_klang_bewerten(d > 0), "farbe": B.GOLD}]
        z += [{"kopf": True, "text": "Extra-Spuren (Instrument antippen = an ⇄ aus · nach links drehen = raus, sofort ein anderes)"},
              {"text": "Extra-Spuren (antippen: aus → wenig → wechselnd)", "wert": self.extra_text, "ok": self.extra_setzen,
               "dreh": lambda d=1: self.extra_setzen(d=d), "farbe": B.GOLD}]
        if M.extra_spuren(p):
            z.append({"text": "Lautstärke (drehen · antippen = Grundwert)", "wert": self.extra_db_text, "ok": self.extra_db_setzen,
                      "dreh": self.extra_db_setzen})
            for i_, sp_ in enumerate(M.extra_spuren(p)):
                z.append({"text": extra.ROLLEN_TEXT[sp_["rolle"]], "wert": lambda i_=i_: self.extra_zeile_text(i_),
                          "ok": lambda i_=i_: self.extra_schalten(i_), "dreh": lambda d=1, i_=i_: self.extra_tauschen(i_, raus=d < 0)})
            for teil_, wer_ in extra.plan_zeilen(p):
                z.append({"text": "  " + teil_, "wert": lambda w_=wer_: w_})
        weg_ = verlauf.karte(p)
        if weg_:
            z.append({"kopf": True, "text": f"Melodie-Verlauf ({len(p['verlauf']['boegen']) + 1} Bögen)"})
            z += [{"text": "  " + a_, "wert": lambda b_=b_: b_} for a_, b_ in weg_]
        z.append({"kopf": True, "text": "Aus einem Guss"})
        z += [{"text": a_, "wert": lambda b_=b_: b_} for a_, b_ in komposition.karte(p)]
        if p.get("erbe"):
            z.append({"text": "Verwandt", "wert": lambda: p["erbe"]})
        z += [{"kopf": True, "text": "Mitgewürfelte Effekte"},
              {"text": "Effekte (antippen: aus → selten → normal → oft)", "wert": lambda: self.einst_wahl("effekte", regie.EFFEKTE), "ok": self.effekte_setzen,
               "dreh": self.effekte_setzen, "farbe": B.GOLD}]
        for teil_, was_ in effekte.zeilen(p, self.einst_wahl("effekte", regie.EFFEKTE)):
            z.append({"text": "  " + teil_, "wert": lambda w_=was_: w_})
        for h_ in (p.get("synth_hinweis") or [])[:3]:            # (ab 1.46) der Würfel sagt, wenn er wegen verbannter Synth-Sorten umbesetzt hat
            z.append({"text": str(h_), "farbe": B.GLUT})
        z.append({"kopf": True, "text": "Track bewerten (antippen wechselt: gut · schlecht · offen)"})
        for teil, name_ in geschmack.TRACK_TEILE:
            z.append({"text": name_, "wert": lambda teil=teil: {1: "+ gut", -1: "− schlecht"}.get(self.track_urteil(teil), "–  offen"),
                      "ok": lambda teil=teil: self.track_bewerten(teil), "dreh": lambda d=1, teil=teil: self.track_bewerten(teil, 1 if d > 0 else -1)})
        z.append({"kopf": True, "text": "Klänge"})
        z[-1]["text"] = "Klänge (antippen = gut ⇄ offen · nach links drehen = raus, sofort ein anderer)"
        for t_, sp in enumerate(p["spuren"]):                   # ab 1.37 hier bewertbar – auch die Synth-Klänge (Kennung: geschmack.py)
            def wert_(t_=t_):
                sp_ = self.projekt["spuren"][t_]
                k_ = self.spur_kennung(t_)
                if not k_:
                    return (sp_.get("eigen") or "eigener Klang").split("/", 1)[-1]
                return ("Synth: " if k_.startswith("synth/") else "") + geschmack.klang_name(k_).replace(sp_["name"] + " · ", "", 1) \
                    + {"gut": "  + gut", "raus": "  − raus"}.get(geschmack.urteil(k_), "")
            z.append({"text": ("✦ " if sp["name"] in ausr else "") + sp["name"], "wert": wert_,
                      "ok": lambda t_=t_: self.klang_zeile_bewerten(t_, True),
                      "dreh": lambda d=1, t_=t_: self.klang_zeile_bewerten(t_, d > 0),
                      **({"farbe": B.ROSA} if sp["name"] in ausr else {})})
        z += [{"kopf": True, "text": "Wurf bewerten"},
              {"text": "★ Mehr davon (ein verwandter Track)", "ok": lambda: (setattr(self, "liste", None), self.mehr_davon()), "farbe": B.GOLD2},
              {"text": "+ Wurf passt", "ok": lambda: (self.wurf_bewerten(True), setattr(self, "liste", None)), "farbe": B.GRUEN},
              {"text": "− Wurf passt nicht (neu würfeln)", "ok": lambda: (setattr(self, "liste", None), self.wurf_bewerten(False)), "farbe": B.ROT}]
        u = getattr(self, "ueb_zuletzt", None)
        if u and u.get("nach_name") == p.get("name"):
            z += [{"kopf": True, "text": f"Übergang hierher: {u['name']}" + (f" (aus {u['von']})" if u.get("von") else "")},
                  {"text": "+ Übergang war gut", "ok": lambda: self.uebergang_bewerten(True), "farbe": B.GRUEN},
                  {"text": "− Übergang war nicht gut", "ok": lambda: self.uebergang_bewerten(False), "farbe": B.ROT}]
        if self.wurf_davor:
            z += [{"kopf": True, "text": "Zurück"}, {"text": "◂ zum Wurf davor", "ok": lambda: (setattr(self, "liste", None), self.wurf_zurueck())}]
        self.liste = B.Liste(self, "Wurfkarte", z)

    def track_urteil(self, teil):
        """+1 / −1 / 0: wie dieser Teil des Wurfs gerade bewertet ist"""
        marke, urteile = self.track_bewertet
        return urteile.get(teil, 0) if marke == (self.projekt.get("name"), self.projekt.get("saat")) else 0

    def track_bewerten(self, teil, wert=None):
        """Wurfkarte: „Instrumente/Klang“, „Melodie“ oder „Struktur/Aufbau“ bewerten – ein Tipp je Zeile (gut → schlecht → offen;
        drehen: rechts gut, links schlecht). Gemerkt wird je Stil die Lead-Art (Melodie), die Liedform (Struktur) und die Klänge
        des Wurfs (Klang); ins Tagebuch kommen dazu Motiv/Zitat, Mastering-Profil und Saat. Die Wurfkarte bleibt offen."""
        if self.dauertest_sperrt("Bewerten"):
            return
        p = self.projekt
        marke = (p.get("name"), p.get("saat"))
        if self.track_bewertet[0] != marke:
            self.track_bewertet = (marke, {})
        urteile = self.track_bewertet[1]
        alt_ = urteile.get(teil, 0)
        neu_ = {0: 1, 1: -1, -1: 0}[alt_] if wert is None else (0 if wert == alt_ else wert)
        merkmale = geschmack.track_merkmale(p, mastering.aktuelles_profil(self))
        klaenge = [k for k in (self.spur_kennung(t) for t in range(M.NT)) if k]
        if alt_:
            geschmack.track(teil, merkmale, -alt_, klaenge)      # die vorige Meinung zurücknehmen
        if neu_:
            geschmack.track(teil, merkmale, neu_, klaenge)
        urteile[teil] = neu_
        name_ = dict(geschmack.TRACK_TEILE)[teil]
        geschmack.notieren(f"track {teil} " + {1: "gut", -1: "schlecht", 0: "offen"}[neu_], p, mehr=merkmale)
        self.geschmack_geaendert = time.monotonic()
        self.melde(f"{name_}: " + {1: "gut – gemerkt", -1: "schlecht – gemerkt", 0: "Bewertung zurückgenommen"}[neu_], 1.5)

    def uebergang_bewerten(self, gut):
        u = getattr(self, "ueb_zuletzt", None)
        if not u:
            return
        if u.get("bewertet") == gut:
            return self.melde("Dieser Übergang ist schon bewertet", 1.5)
        u["bewertet"] = gut
        geschmack.notieren("übergang gut" if gut else "übergang schlecht", self.projekt,
                           mehr={"uebergang": u["art"], "uebergang_name": u["name"], "von_stil": u.get("von", ""), "von_name": u.get("von_name", "")})
        self.geschmack_geaendert = time.monotonic()
        self.liste = None
        self.melde(f"Übergang „{u['name']}“: " + ("gut – gemerkt" if gut else "nicht gut – gemerkt"), 2)

    def daumen_hoch(self):
        if self.dauertest_sperrt("Bewerten"):
            return
        k = self.spur_kennung()
        if not k:
            return self.melde("Eigene Klänge lassen sich nicht bewerten", 2)
        if geschmack.urteil(k) == "gut":
            geschmack.neutral(k)
            geschmack.notieren("klang neutral", self.projekt, self.spur, k)
            self.geschmack_geaendert = time.monotonic()
            return self.melde("Bewertung zurückgenommen", 1.5)
        if k.startswith("synth/"):                              # Synth-Sorte: gut – mit Filter, Hüllkurve, Fett von jetzt
            geschmack.synth_merken(k, self.spur, self.projekt["spuren"][self.spur]["p"])
            geschmack.gut(k)
            geschmack.notieren("klang gut", self.projekt, self.spur, k)
            self.geschmack_geaendert = time.monotonic()
            return self.melde(f"Gemerkt: Synth „{geschmack.klang_name(k)}“ kommt öfter – mit den Einstellungen von jetzt", 2.5)
        # mit den Einstellungen von jetzt (Stimmung, Ausklang, Filter, Hall …) – nicht so, wie er gewürfelt wurde
        sp = self.projekt["spuren"][self.spur]
        rolle = {0: "kick", 1: "snare", 2: "hat"}.get(self.spur)
        probe = {"p": dict(sp["p"]), "eigen": sp.get("eigen", ""), "name": sp["name"]}
        st = PR.einpassen(probe, k, self.projekt["grundton"], rolle)          # was die Automatik für diese Tonart einstellen würde
        geschmack.einstellung_merken(k, self.spur, sp["p"], tune_auto=st or 0.0, vol_auto=probe["p"].get("vol") if rolle else None)
        geschmack.gut(k)
        geschmack.notieren("klang gut", self.projekt, self.spur, k)
        self.geschmack_geaendert = time.monotonic()
        self.melde(f"Gemerkt: „{k.split('/')[-1]}“ kommt öfter – mit den Einstellungen von jetzt", 2.5)

    def daumen_runter(self):
        """Klang verbannen – und die Spur bekommt sofort einen anderen, der zur selben Aufgabe passt."""
        if self.dauertest_sperrt("Bewerten"):
            return
        k = self.spur_kennung()
        if not k:
            return self.melde("Eigene Klänge lassen sich nicht bewerten", 2)
        self.merken()
        geschmack.notieren("klang raus", self.projekt, self.spur, k)
        self.geschmack_geaendert = time.monotonic()
        geschmack.raus(k)
        t = self.spur
        alt = self.projekt["spuren"][t]
        if k.startswith("synth/"):                              # Synth-Sorte verbannt: sofort die nächstgelegene erlaubte, die Noten bleiben
            self.synth_bann_anwenden(t)                         # (ab 1.46: am ganzen Track – auch Filterfahrten, zweite Stimme, Regie-Spielraum)
            neu_k = self.spur_kennung(t)
            self.dirty()
            if geschmack.synth_alle_verbannt(alt["name"]):
                if self.projekt.get("stil") == "Acid":
                    return self.melde(f"Für „{alt['name']}“ ist jetzt jede Synth-Sorte verbannt – im Acid bleibt die 303, ab jetzt in der "
                                      f"dunkelsten, weichsten Fassung ({geschmack.klang_name(neu_k)})", 6)
                return self.melde(f"Für „{alt['name']}“ ist jetzt jede Synth-Sorte verbannt – ab dem nächsten Wurf spielt hier eine Aufnahme "
                                  f"statt des Synths (jetzt: {geschmack.klang_name(neu_k)} · ADMIN → „Verbannte Klänge wieder zulassen“)", 6)
            return self.melde(f"Synth „{geschmack.klang_name(k)}“ kommt nie wieder · jetzt: {geschmack.klang_name(neu_k)} (Rückgängig holt ihn zurück)", 4)
        for versuch in range(8):                                # ein frischer Wurf im selben Stil liefert den Ersatz für genau diese Spur
            neu = generator.erzeugen(self.projekt.get("stil") or self.stil(), projekt=self.projekt,
                                     art=self.projekt.get("art") if self.projekt.get("art") in generator.ARTEN else "Klassisch", skala=self.projekt.get("skala"),
                                     nur_klaenge=True)
            sp = neu["spuren"][t]
            if sp["p"].get("typ", 0) < 0.5 and (sp.get("eigen") or klang.NAMEN[int(sp["p"]["sample"])]) != k:
                sp["p"]["midich"] = alt["p"].get("midich", 0)
                sp["p"]["mute"] = alt["p"].get("mute", 0)
                self.projekt["spuren"][t] = sp
                break
        for b in M.befehle_spur(self.projekt, t):
            self.ton.cmd(**b)
        self.eigen_laden(t, anspielen=not self.spielt())
        self.dirty()
        neu_k = self.spur_kennung(t) or "eigener Klang"
        self.melde(f"„{k.split('/')[-1]}“ kommt nie wieder · jetzt: {geschmack.klang_name(neu_k)} (Rückgängig holt ihn zurück)", 4)

    def synth_bann_anwenden(self, t=None):
        """(ab 1.46) Den Synth-Bann am ganzen laufenden Track durchsetzen (generator.synth_bann) und alles Geänderte an den Kern
        schicken: die Spuren, die zweite Stimme und aufgezeichnete Filter-/Resonanz-Fahrten."""
        aend = generator.synth_bann(self.projekt)
        for t_ in sorted(set(i for i, _, _ in aend) | ({t} if t is not None else set())):
            for b in M.befehle_spur(self.projekt, t_):
                self.ton.cmd(**b)
        self._zweit_aus = False
        self.zweit_klang_laden()
        for m in range(M.NPAT):
            if any(k_.startswith("p:") and k_.rsplit(":", 1)[-1] in ("cut", "res") for k_ in (self.projekt["muster"][m].get("auto") or {})):
                for b in M.befehle_auto(self.projekt, m):
                    self.ton.cmd(**b)
        return aend

    def klang_zeile_bewerten(self, t, gut):
        """Wurfkarte, Abschnitt „Klänge“: antippen / rechts drehen = gut (nochmal = offen), links drehen = raus (sofort ein anderer)"""
        self.spur = t
        (self.daumen_hoch if gut else self.daumen_runter)()
        if self.liste is not None:
            wahl = self.liste.wahl
            self.wurfkarte()
            if self.liste is not None:
                self.liste.wahl = min(wahl, len(self.liste.zeilen) - 1)

    def verbannt_liste(self):
        """Verbannte Klänge (Samples und Synth-Sorten) – antippen = wieder zulassen. Eine Ebene, ohne Rückfrage."""
        raus = sorted(geschmack.laden()["raus"], key=lambda k: (not k.startswith("synth/"), geschmack.klang_name(k).lower()))

        def zurueck(k):
            geschmack.neutral(k)
            geschmack.notieren("klang neutral", self.projekt, None, k)
            self.geschmack_geaendert = time.monotonic()
            self.verbannt_liste()
            self.melde(f"„{geschmack.klang_name(k)}“ darf wieder gewürfelt werden", 2)
        z = []
        fam = geschmack.gemiedene_familien()
        if fam:
            z.append({"kopf": True, "text": "Kommt seltener, weil 3 oder mehr daraus verbannt sind: "
                      + ", ".join(sorted(f.split("/", 1)[-1] for f in fam))})
        synth = [k for k in raus if k.startswith("synth/")]
        if synth:
            z.append({"kopf": True, "text": "Synth-Klänge (Aufgabe · Welle · Klangfarbe · Biss)"})
            z += [{"text": geschmack.klang_name(k), "wert": lambda: "antippen = wieder zulassen", "ok": lambda k=k: zurueck(k)} for k in synth]
        rest = [k for k in raus if not k.startswith("synth/")]
        if rest:
            z.append({"kopf": True, "text": "Sample-Klänge"})
            z += [{"text": geschmack.klang_name(k), "wert": lambda k=k: k.split("/", 1)[0], "ok": lambda k=k: zurueck(k)} for k in rest]
        if not raus:
            z = [{"text": "Nichts verbannt", "ok": lambda: setattr(self, "liste", None)}]
        self.liste = B.Liste(self, "Verbannte Klänge · antippen = wieder zulassen", z, 0)

    # ---- Set-Liste: gute Würfe merken und der Reihe nach abrufen ----
    def set_lesen(self):
        if getattr(self, "set", None) is None:
            self.set = json_laden(SETLISTE, {"liste": [], "pos": -1})
            self.set["liste"] = [x for x in self.set.get("liste", []) if isinstance(x, dict) and "p" in x][:64]
        return self.set

    def set_merken(self):
        s = self.set_lesen()
        if len(s["liste"]) >= 64:
            return self.melde("Die Set-Liste ist voll (64) – erst etwas entfernen", 3)
        p = self.projekt
        s["liste"].append({"name": p.get("name", "Track"), "info": f"{p['g']['bpm']:.0f} BPM · {M.tonart_text(p)} · {p.get('art', '')}", "p": M._packen(p)})
        s["pos"] = len(s["liste"]) - 1
        json_speichern(SETLISTE, s)
        self.melde(f"In der Set-Liste: {p.get('name', 'Track')} (Platz {len(s['liste'])})", 2.5)

    def wurf_zurueck(self):
        """Der neue Wurf war schlechter? Zurück zum Track davor – bei laufender Musik mit Übergang. Nochmal = wieder der neue."""
        if not self.wurf_davor:
            return self.melde("Noch kein Wurf davor", 2)
        self.merken()
        alt = self.projekt
        neu = M._entpacken(json.loads(self.wurf_davor))
        neu.pop("datei", None)
        self.wurf_davor = json.dumps(M._packen(alt))
        self.projekt = neu
        self.festhalten = self.kopie = None
        self.duenn = 0
        self.cur = self.seite = 0
        if self.e.get("wuerfel_ueb", True) and not self.ueb and self.z and self.z[0] > 0.5:
            if self.wue:
                self.wue = None
                wechsel.live_zurueck(self)
            wechsel.starten(self, alt, self.e.get("ueb_art") if self.e.get("ueb_art") in wechsel.NAMEN else None)
            self.dirty()
        else:
            self.alles_senden()
        self.melde(f"Zurück zu: {self.projekt.get('name', '')} · {self.projekt['g']['bpm']:.0f} BPM · {M.tonart_text(self.projekt)}", 3)

    def set_gehen(self, d=1, i=None):
        """Zum nächsten/vorigen (oder einem bestimmten) Track der Set-Liste – bei laufender Musik mit Übergang."""
        s = self.set_lesen()
        if not s["liste"]:
            return self.melde("Die Set-Liste ist leer – gute Würfe mit „Merken“ hineinlegen (ZS3 + MIXER)", 3)
        s["pos"] = (s["pos"] + d) % len(s["liste"]) if i is None else max(0, min(len(s["liste"]) - 1, i))
        json_speichern(SETLISTE, s)
        self.merken()
        alt = self.projekt
        self.projekt = M._entpacken(json.loads(json.dumps(s["liste"][s["pos"]]["p"])))
        self.festhalten = self.kopie = None
        self.projekt.pop("datei", None)
        self.liste = None
        self.cur = self.seite = 0
        if self.e.get("wuerfel_ueb", True) and not self.ueb and self.z and self.z[0] > 0.5:
            if self.wue:
                self.wue = None
                wechsel.live_zurueck(self)
            wechsel.starten(self, alt, self.e.get("ueb_art") if self.e.get("ueb_art") in wechsel.NAMEN else None)
            self.dirty()
        else:
            self.alles_senden()
            self.melde(f"Set-Liste {s['pos'] + 1}/{len(s['liste'])}: {self.projekt.get('name', '')}", 3)

    def set_entfernen(self, i):
        s = self.set_lesen()
        if 0 <= i < len(s["liste"]):
            weg = s["liste"].pop(i)
            s["pos"] = min(s["pos"], len(s["liste"]) - 1)
            json_speichern(SETLISTE, s)
            self.melde(f"Aus der Set-Liste: {weg['name']}", 2)
        self.set_liste()

    # ---- Radio (ab 1.66): Sender, Einstellungen, Ansicht ----
    def radio_zeigen(self):
        """Die Radio-Ansicht öffnen (Spielen-Fenster, Seite 5). ZS3 blättert Spielen → Lied → Radio."""
        self.ansicht, self.mseite = "muster", 5
        self.liste = None
        self.dirty()

    def radio_einst(self, key):
        """Eine Radio-Einstellung weiterschalten (antippen im Bild, Regler im Menü) – sofort gespeichert."""
        e = self.e
        if key == "radio_min":
            e["radio_min"] = radio.MINUTEN[(radio.MINUTEN.index(radio.minuten(e)) + 1) % len(radio.MINUTEN)]
        elif key == "radio_wann":
            e["radio_wann"] = radio.WANN[(radio.WANN.index(radio.wann(e)) + 1) % len(radio.WANN)]
        elif key == "radio_tempo":
            e["radio_tempo"] = radio.TEMPO[(radio.TEMPO.index(radio.tempo_art(e)) + 1) % len(radio.TEMPO)]
        elif key in ("radio_tonart", "radio_nur_gut"):
            e[key] = not e.get(key, radio.GRUND[key])
        json_speichern(EINST, e)
        if key in ("radio_min", "radio_wann") and radio.an(self):
            radio.zustand(self)["faellig"] = time.monotonic() + radio.minuten(e) * 60.0
            radio.zustand(self)["faellig_seit"] = None
        self.dirty()

    def radio_sender_weiter(self, d=1):
        """Einen Sender weiter (Drehregler, Handy) – sofort gespeichert, der nächste Wurf kommt aus dem neuen Sender."""
        radio.sender_weiter(self.e, d)
        json_speichern(EINST, self.e)
        if radio.an(self):
            radio.vorbereiten(self, zwingen=True)
        self.melde(f"Sender {radio.sender(self.e)[1]}", 1.5)

    def radio_sender_waehlen(self, schluessel):
        self.e["radio_sender"] = schluessel
        json_speichern(EINST, self.e)
        if radio.an(self):
            radio.vorbereiten(self, zwingen=True)           # der nächste Wurf kommt aus dem neuen Sender
        self.melde(f"Sender {radio.sender(self.e)[1]}", 2)
        self.radio_sender_liste()

    def radio_stil_kreuzen(self, stil):
        """Stil für einen eigenen Sender an-/abkreuzen (steht nur in der Liste, bis er angelegt wird)."""
        w = getattr(self, "radio_wahl", None)
        if w is None:
            w = self.radio_wahl = set(radio.sender(self.e)[2])
        (w.discard if stil in w else w.add)(stil)
        self.radio_sender_liste()

    def radio_sender_anlegen(self):
        w = sorted(getattr(self, "radio_wahl", None) or [], key=generator.STIL_NAMEN.index)
        r = radio.sender_anlegen(self.e, w)
        if not r:
            return self.melde("Erst Stile ankreuzen, dann den Sender anlegen", 3)
        json_speichern(EINST, self.e)
        self.melde(f"Sender „{r[1]}“ angelegt – er steht jetzt oben in der Liste", 4)
        if radio.an(self):
            radio.vorbereiten(self, zwingen=True)
        self.radio_sender_liste()

    def radio_sender_weg(self, schluessel):
        if radio.sender_loeschen(self.e, schluessel):
            json_speichern(EINST, self.e)
            self.melde("Sender entfernt", 2)
        self.radio_sender_liste()

    def radio_sender_liste(self):
        """Sender wählen oder einen eigenen anlegen – ohne Tastatur: Stile ankreuzen, den Namen vergibt die App."""
        e = self.e
        jetzt = e.get("radio_sender", "alles")
        if getattr(self, "radio_wahl", None) is None:
            self.radio_wahl = set(radio.sender(e)[2])
        z = [{"kopf": True, "text": "Sender · antippen = wählen"}]
        for k, name, stile in radio.liste(e):
            z.append({"text": ("● " if k == jetzt else "   ") + name, **({"farbe": B.GRUEN} if k == jetzt else {}),
                      "wert": (lambda stile=stile: ", ".join(stile) if stile else "alle Stile"),
                      "ok": (lambda k=k: self.radio_sender_waehlen(k)),
                      **({"dreh": (lambda d, k=k: self.radio_sender_weg(k))} if k.startswith("eigen:") else {})})
        z.append({"kopf": True, "text": "Eigener Sender · Stile ankreuzen, den Namen vergibt die App"})
        for stil in generator.STIL_NAMEN:
            z.append({"text": ("✓  " if stil in self.radio_wahl else "    ") + stil,
                      **({"farbe": B.GOLD2} if stil in self.radio_wahl else {}),
                      "ok": (lambda stil=stil: self.radio_stil_kreuzen(stil))})
        z.append({"text": f"＋ Sender aus dieser Auswahl anlegen ({len(self.radio_wahl)} Stile)", "farbe": B.GRUEN,
                  "ok": self.radio_sender_anlegen})
        self.liste = B.Liste(self, "Radio · Sender", z, wahl=next((i for i, x in enumerate(z) if not x.get("kopf")), 0))

    def set_liste(self):
        s = self.set_lesen()
        z = [{"text": "Diesen Track merken", "farbe": B.GOLD2, "ok": lambda: (self.set_merken(), self.set_liste())},
             {"kopf": True, "text": f"Set-Liste · {len(s['liste'])} Tracks · antippen = spielen · drehen = entfernen"}]
        z += [{"text": f"{i + 1}  {x['name']}", "wert": lambda x=x: x.get("info", ""), **({"farbe": B.GRUEN} if i == s["pos"] else {}),
               "ok": lambda i=i: self.set_gehen(i=i), "dreh": lambda d, i=i: self.set_entfernen(i)} for i, x in enumerate(s["liste"])]
        if not s["liste"]:
            z.append({"text": "noch leer", "farbe": B.TX2})
        self.liste = B.Liste(self, "Set-Liste", z, wahl=max(0, s["pos"]) + 2 if s["liste"] else 0)

    def uebergang_liste(self):
        """Welcher Übergang beim Würfeln? Zufall (jedes Mal anders), ein bestimmter – oder keiner."""
        def nimm(art):
            self.e["wuerfel_ueb"] = art != "aus"
            self.e["ueb_art"] = art if art in wechsel.NAMEN else ""
            json_speichern(EINST, self.e)
            self.liste = None
            self.melde("Würfeln: " + ("sofort umschalten" if art == "aus" else "Übergang " + (wechsel.NAMEN.get(art) or "jedes Mal anders")), 2.5)
        jetzt = "aus" if not self.e.get("wuerfel_ueb", True) else (self.e.get("ueb_art") or "zufall")
        def zeile(a):
            return {"text": {"zufall": "Von selbst: der weiche Übergang, der zu beiden Tracks passt", "aus": "Kein Übergang – sofort umschalten"}.get(a) or wechsel.NAMEN[a],
                    **({"farbe": B.GOLD2} if a == jetzt else {}), "ok": lambda a=a: nimm(a)}
        z = ([zeile("zufall"), {"kopf": True, "text": "Weich – immer dieser"}] + [zeile(a) for a in wechsel.WEICH]
             + [{"kopf": True, "text": "Hart – alles wechselt auf einen Schlag (wie früher)"}] + [zeile(a) for a in wechsel.HART] + [zeile("aus")])
        self.liste = B.Liste(self, "Übergang beim Würfeln", z, wahl=next((i for i, x in enumerate(z) if x.get("farbe") == B.GOLD2), 0))

    def spur_wuerfeln(self):
        self.merken()
        generator.spur_wuerfeln(self.projekt, self.projekt["akt"], self.spur)
        self.muster_senden([self.spur])
        self.melde(f"{self.projekt['spuren'][self.spur]['name']} neu gewürfelt")

    # ------------------------------------------------------------------ Raster: Variation festhalten, folgen, kopieren
    def spielendes(self):
        """Welche Variation die Ton-Maschine spielen soll: beim Festhalten die gerade laufende, sonst die gewählte."""
        if self.festhalten is not None and self.z and 0 <= int(self.z[2]) < M.NPAT:
            return int(self.z[2])
        return self.projekt["akt"]

    def laufende(self):
        z = self.z
        return int(z[2]) if (z and z[0] > 0.5) else -1

    def variation_tippen(self, i):
        """Chip im Raster angetippt: festhalten (ansehen und bearbeiten, die Musik läuft weiter) – die festgehaltene nochmal = wieder folgen."""
        if self.kopie is not None:
            return self.kopie_ziel(i)
        if self.bearbeiten:
            return self.bearbeiten_variation(i)
        if self.festhalten == i:
            return self.variation_folgen()
        self.festhalten = i
        self.projekt["akt"] = i                              # nur das Raster wechselt – die Ton-Maschine nicht
        self.cur = min(self.cur, self.laenge() - 1)
        self.seite = min(self.seite, (self.muster["len"] - 1) // 16)
        self.seite_zeit = time.monotonic()
        self.melde(f"{M.MUSTER_NAMEN[i]} festgehalten – nochmal tippen: Raster folgt wieder dem Takt", 2)

    def variation_folgen(self):
        if self.festhalten is None:
            return
        self.festhalten = None
        lf = self.laufende()
        if lf >= 0:
            self.projekt["akt"] = lf
        elif self.z and 0 <= int(self.z[2]) < M.NPAT:
            self.projekt["akt"] = int(self.z[2])
        self.cur = min(self.cur, self.laenge() - 1)
        self.seite = min(self.seite, (self.muster["len"] - 1) // 16)
        self.melde("Raster folgt wieder dem Takt", 2)

    # ------------------------------------------------------------------ ✎ Halten: Bearbeiten wie an einem Step-Sequencer (ab 1.27)
    def bearbeiten_schalten(self, an=None):
        """✎ Halten (wie in der Handy-App): an = die Wiedergabe wiederholt die bearbeitete Variation – Lied-Kette, Auto-Fill und Regie
        (Fills, Übergänge, Entwicklung) ruhen, der Takt läuft weiter, jede Änderung ist beim nächsten Durchlauf zu hören.
        Eine andere Variation wählen = dort weiter bearbeiten. Aus = die Lied-Kette läuft ab hier weiter.
        Eine festgehaltene Variation (Raster) wird dabei zur gespielten – beides zugleich gibt es nicht."""
        an = (not self.bearbeiten) if an is None else bool(an)
        if an == self.bearbeiten:
            return
        p = self.projekt
        kette = list(p.get("kette") or [])
        if an:
            ziel = p["akt"]
            self.bearbeiten = True
            self.bearbeiten_kette = self.kette_pos
            self.kopie = None
            self.festhalten = None
            self.kette_einschub = None
            if self.wue:                                        # ein laufender Würfel-Übergang ist sofort fertig
                wechsel.fertig(self)
            if self.spielt() and self.laufende() != ziel and not M.muster_leer(p["muster"][ziel]):
                self.ton.cmd(c="muster", m=ziel, art=self.WECHSEL_ARTEN[self.einst_wahl("var_wechsel", self.WECHSEL_TEXT)])
            self.melde(f"✎ Halten: {M.MUSTER_NAMEN[ziel]} wiederholt sich – Kette, Fills und Übergänge warten", 3)
        else:
            self.bearbeiten = False
            self.kopie = None
            lf = self.laufende()
            if self.e["lied"] and kette and lf >= 0:              # die Kette läuft ab hier weiter
                alt = self.bearbeiten_kette if 0 <= self.bearbeiten_kette < len(kette) else 0
                stellen = [i for i, x in enumerate(kette) if x == lf]
                if stellen:
                    self.kette_pos = next((i for i in stellen if i >= alt), stellen[0])
                    self.kette_rest = 1
                    self.kette_einschub = None
                else:                                           # nicht in der Kette: zu Ende spielen, dann der nächste Eintrag
                    self.kette_einschub = lf
                    self.kette_pos = (alt + 1) % len(kette)
                self.kette_scharf = False
                self.kette_vor = None
                self.melde("✎ Halten aus – die Lied-Kette läuft ab hier weiter", 2.5)
            else:
                self.melde("✎ Halten aus", 2)
        self.bearbeiten_kette = self.bearbeiten_kette if an else -1

    def bearbeiten_variation(self, m):
        """Im ✎ Halten eine Variation wählen: Raster und Wiedergabe gehen dorthin und bleiben da."""
        if self.kopie is not None:
            return self.kopie_ziel(m)
        laeuft = bool(self.z and self.z[0] > 0.5)
        if laeuft and m == self.projekt["akt"] and self.laufende() == m:
            return
        self.muster_wahl(m, art=self.WECHSEL_ARTEN[self.einst_wahl("var_wechsel", self.WECHSEL_TEXT)] if laeuft else None)
        self.cur = min(self.cur, self.laenge() - 1)
        self.seite = min(self.seite, (self.muster["len"] - 1) // 16)
        if not laeuft and not M.muster_leer(self.projekt["muster"][m]) and self.einst_wahl("var_tippen", self.TIPPEN_TEXT) == "sofort":
            self.play(True)

    def kopie_start(self, i):
        self.kopie = {"quelle": i, "ziele": set(), "nur_spur": False}
        self.melde(f"{M.MUSTER_NAMEN[i]} kopieren: Ziele antippen, dann Einfügen", 3)

    def kopie_ziel(self, i):
        k = self.kopie
        if k is None:
            return
        if i == k["quelle"]:
            return self.kopie_abbrechen()
        k["ziele"] ^= {i}

    def kopie_art(self):
        if self.kopie is not None:
            self.kopie["nur_spur"] = not self.kopie["nur_spur"]

    def kopie_abbrechen(self):
        if self.kopie is not None:
            self.kopie = None
            self.melde("Kopieren abgebrochen", 2)

    def kopie_einfuegen(self):
        k = self.kopie
        if k is None:
            return
        if not k["ziele"]:
            return self.melde("Erst Ziele antippen – oder ✕ zum Abbrechen", 2)
        self.merken()
        q = self.projekt["muster"][k["quelle"]]
        t = self.spur
        for z_ in sorted(k["ziele"]):
            ziel = self.projekt["muster"][z_]
            if k["nur_spur"]:
                ziel["spuren"][t] = json.loads(json.dumps(q["spuren"][t]))
                tl = q["tlen"][t] or q["len"]
                ziel["tlen"][t] = 0 if tl == ziel["len"] else tl
                if "dichte" in q and "dichte" in ziel:
                    ziel["dichte"][t] = q["dichte"][t]
            else:
                self.projekt["muster"][z_] = json.loads(json.dumps(q))
            self.muster_senden(m=z_)
        n = len(k["ziele"])
        was = f"Spur {self.projekt['spuren'][t]['name']}" if k["nur_spur"] else "Ganze Variation"
        self.kopie = None
        self.melde(f"{was} auf {n} {'Variation' if n == 1 else 'Variationen'} kopiert – Rückgängig holt es zurück", 3)

    def muster_kopieren(self):
        frei = next((i for i in list(range(self.projekt["akt"] + 1, M.NPAT)) + list(range(self.projekt["akt"]))
                     if M.muster_leer(self.projekt["muster"][i])), None)
        if frei is None:
            return self.melde("Kein freier Platz – erst ein Muster leeren")
        self.merken()
        self.projekt["muster"][frei] = json.loads(json.dumps(self.muster))
        self.muster_senden(m=frei)
        self.muster_wahl(frei)
        self.melde(f"Kopie liegt auf {M.MUSTER_NAMEN[frei]} – wird ab dem nächsten Takt gespielt")

    def muster_leeren(self):
        self.merken()
        self.projekt["muster"][self.projekt["akt"]] = M.leeres_muster(self.muster["len"])
        self.muster_senden()
        self.melde("Muster geleert (Rückgängig holt es zurück)")

    def muster_laenge(self, d):
        stufen = [16, 32, 48, 64]
        alt = self.muster["len"]
        i = max(0, min(3, (stufen.index(alt) if alt in stufen else 0) + d))
        neu = stufen[i]
        if neu == alt:
            return
        if neu > alt:                                  # beim Verlängern den Anfang wiederholen
            for sp in self.muster["spuren"]:
                for pos in range(alt, neu):
                    if sp[pos] is None and sp[pos % alt]:
                        sp[pos] = list(sp[pos % alt])
        self.muster["len"] = neu
        self.seite = min(self.seite, (neu - 1) // 16)
        self.cur = min(self.cur, self.laenge() - 1)
        self.muster_senden()

    def spur_laenge(self, d):
        m = self.muster
        v = m["tlen"][self.spur] or m["len"]
        v = max(1, min(64, v + d))
        m["tlen"][self.spur] = 0 if v == m["len"] else v
        self.cur = min(self.cur, self.laenge() - 1)
        self.muster_senden([self.spur])

    def tonart(self, grundton=None, skala=None):
        p = self.projekt
        if grundton is not None:
            p["grundton"] = grundton % 12
            self.ton.cmd(c="g", k="root", v=M.grundton_midi(p))
        if skala is not None and skala != p["skala"]:
            p["skala"] = skala
            for mi, m in enumerate(p["muster"]):
                for t in range(M.NT):
                    if self.ist_synth(t):
                        for s in m["spuren"][t]:
                            if s:
                                s[1] = M.in_skala(s[1], skala)
                if not M.muster_leer(m):
                    self.muster_senden(m=mi)
        self.akkorde_senden()
        self.melde(f"Tonart {M.tonart_text(p)}")

    def speichern(self, neu=False):
        if self.dauertest_sperrt("Speichern"):
            return
        p = self.projekt
        if neu or not p.get("datei"):
            vergeben = self.__dict__.setdefault("namen_vergeben", set())    # (zweimal „neu speichern“, bevor die Karte fertig ist: nie derselbe Name)
            p["datei"] = M.freier_name(PROJEKTE, p.get("stil", "Track"), vergeben)
            vergeben.add(p["datei"])
        p["name"] = p["datei"]
        # über den Schreib-Faden (wie der Zwischenstand): bis 1.32 schrieb „Speichern“ im Faden der Oberfläche und wartete auf die
        # Karte (fsync: 2–6 s, länger als 6 s = Wächter-Neustart); war sie voll, stürzte die Oberfläche ab
        pfad = os.path.join(PROJEKTE, p["datei"] + ".json")
        try:
            text = json.dumps(M._packen(p), ensure_ascii=False, separators=(",", ":"))
        except (TypeError, ValueError) as e:
            return self.melde(f"Speichern ging nicht: {e}"[:80], 5)
        _sync_letzt.pop(pfad, None)                             # von Hand gespeichert: sicher auf die Karte zwingen
        spaeter_schreiben(pfad, text, sync=True)
        self.melde(f"Gespeichert als „{p['datei']}“")

    def laden(self, pfad):
        try:
            neu = M.laden(pfad)
        except (OSError, ValueError, KeyError, TypeError) as e:
            return self.melde(f"Lässt sich nicht laden: {e}")
        self.merken()
        self.projekt = neu
        self.festhalten = self.kopie = None
        self.kette_einschub = self.kette_halt = None           # (die gespeicherte Start-Variation des Projekts gilt: Play beginnt dort)
        self.alles_senden()
        self.liste = None
        self.cur = self.seite = 0
        self.melde(f"„{neu.get('name', '')}“ geladen")

    def klang_wahl(self):
        """Das Klang-Regal: links die Fächer, rechts die Klänge – antippen (oder Regler 2 drehen) = hören und nehmen."""
        t = self.spur
        sp = self.projekt["spuren"][t]
        self.merken()

        def nimm(kennung=None, eigen=""):
            sp["p"]["typ"] = 0
            self.ton.cmd(c="p", t=t, k=M.PI["typ"], v=0)
            if kennung:
                sp["p"]["sample"], sp["eigen"] = klang.platz(kennung)
                # passend machen: gleiche Lautheit wie der Klang davor in dieser Rolle, tonale Klänge auf die Tonart gestimmt
                rolle = {0: "kick", 1: "snare", 2: "hat"}.get(t) or ("fx" if klang.rauschig(kennung) and kennung.split("/")[-1].startswith(("fx ", "psy ", "Crash", "Rückwärts")) else None)
                sp["p"].update(folgt=0, tune=0, keyref=int(self.projekt["grundton"]) % 12)
                st = PR.einpassen(sp, kennung, self.projekt["grundton"], rolle)
                for k_ in ("folgt", "keyref", "tune", "vol"):
                    self.ton.cmd(c="p", t=t, k=M.PI[k_], v=wechsel.nutzer_wert(self, ("p", t, k_), sp["p"][k_]))
                if st is not None and abs(st) >= 0.05:
                    self.melde(f"auf {M.NOTEN[int(self.projekt['grundton']) % 12]} gestimmt ({st:+.1f} Halbtöne)", 1.5)
            else:
                sp["eigen"] = eigen
                mastering.eigen_einpassen(self, t, eigen)       # eigene Aufnahme mit klarem Ton: in die Tonart (Einstellung „Klänge stimmen“)
            if not sp["eigen"]:
                self.ton.cmd(c="p", t=t, k=M.PI["sample"], v=sp["p"]["sample"])
            self.eigen_laden(t, anspielen=True)
            self.dirty()

        def kurz(k):
            return k[5:].split(" ", 1)[1] if k.startswith("frei/") else k.split("/")[1]
        faecher = [("Meine Klänge", [("＋ speichern", self.klang_speichern, None)] + [(n, lambda p=p: self.klang_laden(PR.lesen(p)), None) for n, p in PR.liste(DATEN, "klang")]),
                   ("Synth", [(n, lambda n=n: self.klang_laden(werk=n), None) for n in PR.SYNTH_KLAENGE])]
        eig = klang.eigene_liste(DATEN)
        faecher.append(("Eigene (Stick)", [(n[:-4], lambda n=n: nimm(eigen=n), n) for n in eig] or [("vom USB-Stick holen …", self.stick_liste, None)]))
        for g, titel in klang.GRUPPEN:
            ks = klang.auswahl(g)
            if ks:
                faecher.append((titel, [(kurz(k), lambda k=k: nimm(k), k if k.startswith("frei/") else klang.NAMEN.index(k)) for k in ks]))
        jetzt = None if self.ist_synth(t) else (sp.get("eigen") or int(sp["p"]["sample"]))
        vorn = {0: "Kicks", 1: "Snares & Claps", 2: "Hats & Becken", 3: "Percussion", 4: "Bass", 5: "Synth", 6: "Synth", 7: "Effekte"}[t]
        fach = next((i for i, (_, es) in enumerate(faecher) if jetzt is not None and any(e[2] == jetzt and e[2] is not None for e in es)),
                    next(i for i, f in enumerate(faecher) if f[0] == vorn))
        self.liste = B.Regal(self, f"Klang für {sp['name']}", faecher, fach, jetzt)

    def typ_wechsel(self):
        t = self.spur
        p = self.projekt["spuren"][t]["p"]
        p["typ"] = 0 if p["typ"] >= 0.5 else 1
        if p["typ"] and p["cut"] > 0.9:
            p.update(cut=0.5, envmod=0.4, decay=0.4)
        for b in M.befehle_spur(self.projekt, t):
            self.ton.cmd(**b)
        self.kseite = 0
        self.dirty()
        self.melde("Diese Spur ist jetzt ein " + ("Synth" if p["typ"] else "Sample"))

    # ------------------------------------------------------------------ Menü und Einstellungen
    def menue_zeilen(self):
        """Alle Menüzeilen in einer Liste – mit Überschriften, wie sie seit jeher gebaut werden.

        Welche Zeile in welche Kachel gehört, entscheidet die Überschrift darüber (MENUE_ZUORDNUNG); gezeigt wird immer
        nur eine Kategorie (menue_kategorie). Gebaut wird hier alles auf einmal, damit die Zeilen und ihre Werte genau
        dieselben bleiben wie vorher – nur verteilt auf acht kurze Listen statt einer langen."""
        e = self.e

        def schalter(key, senden=True):
            def tun(d=0):
                e[key] = not e[key]
                json_speichern(EINST, e)
                if senden:
                    self.einst_senden()
            return tun

        def wahl(key, werte, senden=True):
            def tun(d=1):
                e[key] = werte[(werte.index(e[key]) + d) % len(werte)] if e[key] in werte else werte[0]
                json_speichern(EINST, e)
                if senden:
                    self.einst_senden()
            return tun

        def janein(key):
            return lambda: "an" if e[key] else "aus"

        def kanal_dreh(key):
            """MIDI-Kanal mit dem Drehregler: 0 (alle / wie gekommen) · 1 … 16, ringsum; sofort gespeichert und geschickt"""
            def tun(d=1):
                e[key] = (kanal_zahl(e.get(key)) + (d or 1)) % 17
                json_speichern(EINST, e)
                self.einst_senden()
            return tun

        def geraet(liste_key, name):
            def tun(d=0):
                if name in e[liste_key]:
                    e[liste_key].remove(name)
                else:
                    e[liste_key].append(name)
                json_speichern(EINST, e)
                self.einst_senden()
            return tun
        auftritt = auftritt_an()
        az = None
        if zg.da and auftritt:
            try:
                az = zg.auftritt.zeile()                       # dieselbe Zeile wie in jedem Programm
            except Exception:
                az = None
        if az:
            z = [{"text": az["text"], "farbe": B.ROT, "wert": lambda az=az: az.get("wert", "") + " · keine Updates, nichts im Hintergrund", "ok": self.auftritt_aus}]
        else:
            z = [{"text": "Auftritts-Modus ist an – ausschalten", "farbe": B.ROT, "wert": lambda: "keine Updates, nichts im Hintergrund", "ok": self.auftritt_aus}] if auftritt else []
        if zg.da:                                              # gut sichtbar ganz oben – nie mehr per Taste (ab 1.26)
            z += [{"kopf": True, "text": "Bühne"},
                  {"text": "🔀 MIDI-Weg ▸", "wert": lambda: "Takt, Thru, Kanäle als Bild", "farbe": B.GOLD2,
                   "ok": lambda: self.mixseite_zeigen(2)},
                  {"text": "✓ Bühnen-Check ▸", "wert": lambda: "spielt einen Testton", "farbe": B.GOLD2,
                   "ok": lambda: self.mixseite_zeigen(1)}]
        def glob_zeile(key):
            return {"text": M.GLOBAL_REGLER[key][0], "wert": lambda key=key: self.glob_text(key), "dreh": lambda d, key=key: self.glob_aendern(key, d * 2)}
        z += eingang.menue_zeilen(self, glob_zeile, self.pegel_malen)   # gut sichtbar weit oben (ab 1.37): an/aus, Lautstärke, Pegel
        z += [{"kopf": True, "text": "Projekt"},
             {"text": "Speichern", "wert": lambda: self.projekt.get("datei", "noch ohne Namen"), "ok": self.speichern},
             {"text": "Als neues Projekt speichern", "ok": lambda: self.speichern(True)},
             {"text": "Laden … (eigene Projekte und Werk-Presets)", "ok": self.laden_liste},
             {"text": "Stimmung speichern / laden … (Klänge + Effekte)", "ok": self.stimmung_liste},
             {"text": "Klänge vom USB-Stick holen …", "ok": self.stick_liste},
             {"text": "Eigenes löschen …", "ok": self.loesch_liste},
             {"text": "Rückgängig", "wert": lambda: f"{len(self.rueck)} Schritte", "ok": self.zurueck},
             {"text": "Set-Liste", "wert": lambda: f"{len(self.set_lesen()['liste'])} Tracks", "ok": self.set_liste},
             {"kopf": True, "text": "Andere Programme"}]
        for name, cmd, datei in PROGRAMME:
            if datei is None or os.path.exists(datei) or not os.path.exists("/zynthian"):
                z.append({"text": name, "farbe": B.GOLD2, "ok": lambda cmd=cmd, name=name: self.programm(cmd, name)})
        z += [{"kopf": True, "text": "Radio – würfelt von selbst weiter"},
              {"text": "📻 Radio ▸", "farbe": B.GOLD2, "wert": lambda: ("läuft · " + radio.rest_text(self)) if radio.an(self) else "aus",
               "ok": lambda: (self.radio_zeigen(), setattr(self, "liste", None))},
              {"text": "Radio an / aus", "wert": lambda: "an" if radio.an(self) else "aus", "ok": lambda: radio.umschalten(self)},
              {"text": "Sender …", "wert": lambda: radio.sender(e)[1], "ok": self.radio_sender_liste},
              {"text": "Wechsel alle", "wert": lambda: f"{radio.minuten(e)} min", "dreh": lambda d: self.radio_einst("radio_min")},
              {"text": "Gewechselt wird", "wert": lambda: radio.WANN_TEXT[radio.wann(e)], "dreh": lambda d: self.radio_einst("radio_wann")},
              {"text": "Tonart halten (für die Handpan)", "wert": lambda: "an" if e.get("radio_tonart", True) else "aus", "dreh": lambda d: self.radio_einst("radio_tonart")},
              {"text": "Tempo", "wert": lambda: radio.TEMPO_TEXT[radio.tempo_art(e)], "dreh": lambda d: self.radio_einst("radio_tempo")},
              {"text": "Nur spielen, was gefällt", "wert": lambda: "an" if e.get("radio_nur_gut") else "aus", "dreh": lambda d: self.radio_einst("radio_nur_gut")}]
        z += mastering.menue_zeilen(self)
        z += [{"kopf": True, "text": "Klingt wie ein fertiges Lied (gilt sofort)"}]
        for key_, werte_ in (("fills", regie.FILLS), ("fill_groesse", regie.FILL_GROESSE), ("uebergaenge", regie.UEBERGAENGE), ("entwicklung", regie.ENTWICKLUNG), ("effekte", regie.EFFEKTE),
                             ("verlauf", regie.AN_AUS), ("motiv_fills", regie.AN_AUS), ("signatur", regie.AN_AUS), ("b_teil", regie.AN_AUS)):
            z.append({"text": regie.TEXTE[key_][0], "wert": lambda key_=key_: regie.menue_text(e, key_), "dreh": wahl(key_, list(werte_), False)})
        z.append({"text": "Liedlänge (ab dem nächsten Wurf)", "wert": lambda: generator.LIED_LAENGE_TEXT[self.einst_wahl("lied_laenge", list(generator.LIED_LAENGEN))],
                  "dreh": lambda d=1: (wahl("lied_laenge", list(generator.LIED_LAENGEN), False)(d or 1), setattr(generator, "LIED_LAENGE", e["lied_laenge"]))})
        z.append({"text": "Probehören: der nächste Wurf ist der beste aus mehreren", "wert": lambda: auslese.text(self), "dreh": wahl("probehoeren", list(auslese.STUFEN), False)})
        z += [{"kopf": True, "text": "Takt und MIDI"}]
        if zg.da:                                              # EIN MIDI-Weg für alle Programme (Takt-Quelle, Thru, Kanäle)
            z += self.midiweg_menue()
        else:                                                  # ohne gemeinsame Bibliothek: die eigenen Zeilen wie bis 1.16
            z += [{"text": "Takt kommt von", "wert": lambda: "außen (MIDI-Clock)" if e["clock"] == "extern" else "dieser Maschine", "dreh": wahl("clock", ["intern", "extern"])},
                  {"text": "Takt nach außen senden (Clock, Start, Stop)", "wert": janein("clock_senden"), "dreh": schalter("clock_senden")},
                  {"text": "MIDI-Thru: was an den Eingängen ankommt, geht an die Ausgänge weiter", "wert": janein("midi_thru"), "dreh": schalter("midi_thru")},
                  {"text": "MIDI-Thru: Kanal rein (nur dieser geht weiter)", "wert": lambda: kanal_text(e.get("thru_rein"), "alle"), "dreh": kanal_dreh("thru_rein")},
                  {"text": "MIDI-Thru: Kanal raus (wird darauf umgeschrieben)", "wert": lambda: kanal_text(e.get("thru_raus"), "wie gekommen"), "dreh": kanal_dreh("thru_raus")}]
        z += [{"text": "MIDI-Thru", "wert": self.thru_text},
              {"text": "DIN-Buchse", "wert": self.din_text}]
        z += self.ms.menue_zeilen()                            # „Probe mitschreiben“ – derselbe Schalter wie im Mischpult (nur mit zyngemeinsam ab 2.12)
        z += [
              {"text": "Noten der Maschine nach außen senden (alle Spuren, Kanal je Spur im Klang)", "wert": janein("noten_senden"), "dreh": schalter("noten_senden")},
              {"text": "Gespielte Noten: MIDI-Kanal (worauf sie hört)", "wert": lambda: kanal_text(e.get("midi_kanal"), "alle"),
               "dreh": kanal_dreh("midi_kanal")},
              {"text": "Metronom", "wert": janein("metronom"), "dreh": schalter("metronom")},
              {"text": "Swing", "wert": lambda: self.glob_text("swing"), "dreh": lambda d: self.glob_aendern("swing", d)},
              {"kopf": True, "text": "Wiedergabe: Variationen"},
              {"text": "✎ Halten – die bearbeitete Variation wiederholt sich, die Kette wartet (PAD + PLAY)", "wert": lambda: "an" if self.bearbeiten else "aus",
               "dreh": lambda d=0: self.bearbeiten_schalten()},
              {"text": "Variation antippen", "wert": lambda: self.TIPPEN_TEXT[self.einst_wahl("var_tippen", self.TIPPEN_TEXT)],
               "dreh": wahl("var_tippen", list(self.TIPPEN_TEXT), False)},
              {"text": "Wechsel bei laufender Musik", "wert": lambda: self.WECHSEL_TEXT[self.einst_wahl("var_wechsel", self.WECHSEL_TEXT)],
               "dreh": wahl("var_wechsel", list(self.WECHSEL_TEXT), False)},
              {"text": "Variation außerhalb der Kette", "wert": lambda: self.AUSSERHALB_TEXT[self.einst_wahl("var_ausserhalb", self.AUSSERHALB_TEXT)],
               "dreh": wahl("var_ausserhalb", list(self.AUSSERHALB_TEXT), False)},
              {"text": "Play startet bei", "wert": self.start_text},
              {"kopf": True, "text": "Melodie: Bögen und zweite Stimme (auch ZS3 halten + Regler 3 / 4 drücken)"},
              {"text": "Melodie-Bögen (Kurz = 4-Takt-Phrase wie bisher · Bögen = 8/16 Takte)", "wert": self.spielmethode_text,
               "dreh": lambda d=0: self.spielmethode_setzen()},
              {"text": "Zweite Stimme", "wert": self.zweitstimme_text, "dreh": lambda d=1: self.zweitstimme_setzen(d=d)},
              {"text": "Extra-Spuren: weitere Instrumente, die sich im Lied abwechseln (einzeln in der Wurfkarte)", "wert": self.extra_text,
               "dreh": lambda d=1: self.extra_setzen(d=d)},
              {"text": "Extra-Spuren: Lautstärke", "wert": self.extra_db_text, "dreh": self.extra_db_setzen, "ok": self.extra_db_setzen},
              {"kopf": True, "text": "Mitspielen: Handpan oder Tastatur per MIDI"},
              {"text": "MIDI-Thru", "wert": self.thru_text},
              {"text": "DIN-Buchse", "wert": self.din_text},
              {"text": "Gehört", "wert": self.gehoert_text},
              {"text": "Tonart daraus", "wert": self.tonart_text, "ok": self.tonart_aus_gehoert},
              {"text": "Tonart folgt der Handpan (vorschlagen = Hinweis oben antippen · automatisch = der nächste Wurf nimmt sie)",
               "wert": lambda: e.get("tonart_handpan") if e.get("tonart_handpan") in self.HANDPAN_ARTEN else "aus", "dreh": self.handpan_art_dreh},
              {"text": "… auch laufenden Track anpassen (nur bei „automatisch“: am Phrasenende, mit Rückgängig)", "wert": janein("tonart_laufend"),
               "dreh": schalter("tonart_laufend", False)},
              {"text": "Handpan erkannt (antippen = jetzt übernehmen)", "wert": self.handpan_text, "ok": self.handpan_uebernehmen},
              {"kopf": True, "text": "Mitspielen: Tekk hört zu (ab 1.48 · auch ZS3 halten + F3)"},
              {"text": "Tekk hört zu – sie dünnt die Melodie aus, solange du spielst, und antwortet in deinen Pausen",
               "wert": lambda: self.mitspiel.text_menue(e), "farbe": B.GOLD2,
               "ok": lambda: self.hoert_schalten(), "dreh": lambda d=0: self.hoert_schalten(d > 0 if d else None)},
              {"text": "Platz machen", "wert": lambda: mitspiel.PLATZ_TEXT[mitspiel.wert(e, "hoert_platz")],
               "dreh": lambda d=1: self.hoert_dreh("hoert_platz", d), "ok": lambda: self.hoert_grundwert("hoert_platz")},
              {"text": "Antwort in seinen Pausen", "wert": lambda: mitspiel.ANTWORT_TEXT[mitspiel.wert(e, "hoert_antwort")],
               "dreh": lambda d=1: self.hoert_dreh("hoert_antwort", d), "ok": lambda: self.hoert_grundwert("hoert_antwort")},
              {"text": "Pause ab (so lange ohne Anschlag gilt als Pause)", "wert": lambda: mitspiel.PAUSE_TEXT[mitspiel.wert(e, "hoert_pause")],
               "dreh": lambda d=1: self.hoert_dreh("hoert_pause", d), "ok": lambda: self.hoert_grundwert("hoert_pause")},
              {"text": "Dynamik folgen (dichtes, kräftiges Spiel baut etwas Spannung auf – sehr behutsam)",
               "wert": lambda: "an" if mitspiel.wert(e, "hoert_dynamik") else "aus", "dreh": self.hoert_dynamik_schalten},
              {"text": "Tempo aus deinem Spiel (nur bei stehender Musik, nur als Vorschlag in der Leiste)",
               "wert": self.hoert_tempo_text, "ok": self.hoert_tempo_uebernehmen},
              {"text": "Gespielte Noten (Handpan, Keytar …) lösen einen Klang der Maschine aus", "wert": lambda: "aus" if e["midi_stumm"] else "an",
               "dreh": schalter("midi_stumm")},
              {"text": "Instrumente in mehreren Lagen (je Ton die nächste Aufnahme)", "wert": janein("lagen"),
               "dreh": lambda d=0: (e.__setitem__("lagen", not e["lagen"]), json_speichern(EINST, e), self.alles_senden())}]
        for name in self.geraete.get("ein", []):
            z.append({"text": f"Eingang: {name}", "wert": lambda name=name: "aus" if name in e["ein_aus"] else "an", "dreh": geraet("ein_aus", name)})
        for name in self.geraete.get("aus", []):
            z.append({"text": f"Ausgang: {name}", "wert": lambda name=name: "aus" if name in e["aus_aus"] else "an", "dreh": geraet("aus_aus", name)})
        if not self.geraete.get("ein") and not self.geraete.get("aus"):
            z.append({"text": "Noch kein MIDI-Gerät gefunden", "farbe": B.TX2})
        z += self.usb_menue(e, janein, schalter)
        z += [{"kopf": True, "text": "Mikro auf die Pads"},
              {"text": "■ Aufnahme beenden" if self.mikro_an else "● Aufnehmen (auch REC + PLAY halten)", "wert": lambda: "SEL / antippen 5 s halten",
               "halten": "mikro", "nachher": lambda: setattr(self, "liste", None), "farbe": B.ROT},     # wie REC: erst nach 5 s
              {"text": "Aufnahme auf die Pads", "wert": lambda: {"zerteilt": "zerteilt: neue Bank, Pad 1 ganz, 2–8 Stücke", "sammeln": "sammeln: je Aufnahme ein Pad",
                                                                 "schneiden": "selbst schneiden: Anfang/Ende, auf ein Pad"}[self.mikro_art()],
               "dreh": lambda d=1: (e.__setitem__("mikro_art", mikro.ARTEN[(mikro.ARTEN.index(self.mikro_art()) + (1 if d >= 0 else -1)) % len(mikro.ARTEN)]),
                                    json_speichern(EINST, e))},
              {"text": "Aufnehmen von", "wert": lambda: "Gesamt-Ausgang (was die Maschine spielt)" if self.aufnahme_quelle() == "ausgang" else "Mikro / Eingang",
               "dreh": lambda d=0: (e.__setitem__("aufnahme_quelle", "mikro" if self.aufnahme_quelle() == "ausgang" else "ausgang"), json_speichern(EINST, e))},
              {"text": "Letzte Aufnahme schneiden ▸ (Anfang, Ende, Vorhören, auf ein Pad)", "ok": self.letzte_schneiden},
              {"text": "Neue leere Bank anlegen (Name würfelt die Maschine)", "ok": self.eigene_bank_neu}]
        if self.pad_bank() not in pads.BAENKE and not pads.selbstfuellend(self.pad_bank()):
            z.append({"text": f"Bank {self.pad_bank()} umbenennen (neuer Würfel-Name)", "ok": self.eigene_bank_umbenennen})
            z.append({"text": f"Bank {self.pad_bank()} löschen", "wert": self.loesch_text, "ok": self.eigene_bank_loeschen_tippen, "farbe": B.ROT})
        if getattr(self, "mikro_rueck", None):
            z.append({"text": "Gelöschte Aufnahme-Bank zurückholen", "ok": self.mikro_bank_zurueck})
        z += [{"kopf": True, "text": "Mikrofon am Eingang (an/aus und Lautstärke: ganz oben „Eingang (Handpan)“)"},
              {"text": "Mikro-Gain (gleich am Eingang, vor allem anderen)", "wert": self.gain_text, "dreh": self.gain_dreh},
              {"text": "Pegel am Eingang", "malen": self.pegel_malen},
              {"text": "Autotune (Stimme stimmen, auf Tonart und Leiter)", "wert": self.autotune_text, "dreh": self.autotune_schalten, "ok": self.autotune_schalten}]
        z.append(glob_zeile("in_tune"))
        z += [{"text": "Eingang direkt hören", "wert": janein("ein_monitor"), "dreh": schalter("ein_monitor")},
              {"text": "Tonart beim Würfeln", "wert": lambda: "wandert (nur in verwandte Tonarten)" if e.get("tonart_wandert", True) else "bleibt, wie sie ist",
               "dreh": lambda d=0: (e.__setitem__("tonart_wandert", not e.get("tonart_wandert", True)), json_speichern(EINST, e))},
              {"text": "Tempo beim Würfeln (drehen; antippen: frei ⇄ Ziel)", "wert": self.wurf_bpm_text, "dreh": self.wurf_bpm_dreh, "ok": self.wurf_bpm_umschalten},
              {"text": "Übergang beim Würfeln", "wert": lambda: "sofort umschalten" if not e.get("wuerfel_ueb", True) else (wechsel.NAMEN.get(e.get("ueb_art")) or "jedes Mal anders"),
               "ok": self.uebergang_liste},
              {"kopf": True, "text": "Pads und Effekt-Würfe"},
              {"text": "Bühnen-Layout (Spielen → Bühne)", "wert": lambda: dict(self.BUEHNEN_LAYOUTS)[self.buehnen_layout()], "dreh": lambda d: self.buehnen_layout_dreh(d)},
              {"text": "Verbannte Klänge wieder zulassen ▸ (Samples und Synth-Klänge)", "wert": lambda: str(len(geschmack.laden()["raus"])), "ok": self.verbannt_liste},
              {"text": "Ausgeblendete Pads wieder zeigen ▸ (Pad 2 s halten = bewerten)", "wert": lambda: str(len(lieblinge.weg_menge(self.bew()))), "ok": self.pad_ausgeblendet_liste},
              {"text": "Pad-Bank wählen ▸ (auch REC halten + Regler 3)", "wert": lambda: self.pad_bank_text(), "ok": self.pad_bank_liste},
              {"text": "Pads: Pegel", "wert": lambda: f"{self.pad_wert('pad_laut') * 100:.0f} %", "dreh": lambda d: self.pad_dreh("pad_laut", d)},
              {"text": "Pads: zur Tonart stimmen", "wert": janein("pad_stimmen"), "dreh": schalter("pad_stimmen", False)},
              {"text": "Pads: Echo-Anteil", "wert": lambda: f"{self.pad_wert('pad_echo') * 100:.0f} %", "dreh": lambda d: self.pad_dreh("pad_echo", d)},
              {"text": "Pads: Hall-Anteil", "wert": lambda: f"{self.pad_wert('pad_hall') * 100:.0f} %", "dreh": lambda d: self.pad_dreh("pad_hall", d)},
              {"text": "Stimm-Effekt auf den Pads (auch REC halten + Regler 1)", "wert": lambda: self.stimm_fx_name(), "dreh": lambda d: self.stimm_fx_dreh(d, rund=False)},
              {"text": "Stimm-Effekt: Stärke (REC halten + Regler 2)", "wert": lambda: f"{self.stimm_fx_st() * 100:.0f} %", "dreh": lambda d: self.stimm_fx_st_dreh(d)},
              {"text": "Echo-Wurf: Stärke", "wert": lambda: f"{self.wurf_staerke('wurf_echo') * 100:.0f} %", "dreh": lambda d: self.wurf_staerke_dreh("wurf_echo", d)},
              {"text": "Hall-Wurf: Stärke", "wert": lambda: f"{self.wurf_staerke('wurf_hall') * 100:.0f} %", "dreh": lambda d: self.wurf_staerke_dreh("wurf_hall", d)},
              {"text": "Akzente in der Lied-Kette (Wirbel, Atemholen, Echo-Wurf an Wendepunkten)", "wert": janein("akzente"), "dreh": schalter("akzente", False)},
              {"text": "Daumen-Tasten im Klang-Fenster (Klänge bewerten)", "wert": janein("daumen"), "dreh": schalter("daumen", False)},
              {"text": "Bewertungen beeinflussen den Würfel (oft schlecht Bewertetes kommt seltener, Gutes etwas öfter)", "wert": janein("wuerfel_bewertungen"),
               "dreh": lambda d=0: (schalter("wuerfel_bewertungen", False)(), setattr(geschmack, "EINFLUSS", bool(e["wuerfel_bewertungen"])))},
              {"text": "Überraschungen (seltene, gut gebaute Ereignisse: ein Takt Stille vor dem Drop, Halbtempo, Taktart-Wechsel, "
                       "Mediante, Melodie allein, rückwärts, Stotter-Fill, Kick aus, nur Percussion – sie stehen in der Wurfkarte)",
               "wert": lambda: {"aus": "aus", "selten": "selten (etwa jeder sechste Wurf)", "oefter": "öfter (etwa jeder dritte)"}.get(
                   self.einst_wahl("ueberraschungen", list(ueberraschung.CHANCE)), "selten"),
               "dreh": lambda d=1: (wahl("ueberraschungen", ["aus", "selten", "oefter"], False)(d or 1),
                                    setattr(ueberraschung, "MENGE", self.einst_wahl("ueberraschungen", list(ueberraschung.CHANCE))))},
              {"text": "Vielfalt: Gedächtnis der letzten Würfe leeren (der Würfel meidet, was zuletzt kam – Charakter, Liedform, "
                       "Lead-Art, Hook)", "ok": lambda: (gedaechtnis.leeren(), self.melde("Gedächtnis der letzten Würfe geleert", 2))},
              {"kopf": True, "text": "Anzeige"},
              {"text": "Halte-Tasten F1–F4 belegen ▸", "wert": lambda: " · ".join(self.F_EFFEKTE[self.f_belegung(f)].split(" ")[0] for f in ("F1", "F2", "F3", "F4")), "ok": self.f_liste},
              {"text": "Hilfs-Anzeige (drehen): Wegweiser = unten steht, was die Tasten gerade tun · Tastenspiegel = alle 20 Tasten rechts im Bild",
               "wert": lambda: {"aus": "aus", "wegweiser": "Wegweiser (für live)", "spiegel": "Tastenspiegel (zum Lernen)"}.get(e.get("hilfsanzeige"), "aus"),
               "dreh": wahl("hilfsanzeige", ["aus", "wegweiser", "spiegel"], False)},
              {"text": "Ruhebild jetzt zeigen (läuft Musik: Party, sonst ruhig; die erste Eingabe holt nur zurück)", "ok": self.ruhe_zeigen},
              {"text": "Ruhebild nach (Teich mit Soundsystem; die erste Eingabe holt nur zurück)", "wert": self.ruhe_text, "dreh": self.ruhe_dreh},
              {"text": "Party im Ruhebild (die Gans tanzt mit den Waldtieren – zeigt zugleich: Musik läuft)", "wert": self.party_text, "dreh": self.party_dreh, "ok": self.party_dreh},
              {"text": "Gans im Ruhebild", "wert": lambda: "mit Joint" if e.get("gans_joint", True) else "ohne", "dreh": self.joint_dreh, "ok": self.joint_dreh},
              {"text": "Tastenkarte immer zeigen (was jede Taste gerade tut)", "wert": janein("karte_immer"), "dreh": schalter("karte_immer", False)},
              {"text": "Tasten-Echo (kurz zeigen, was ein Druck gerade auslöst)", "wert": janein("druck_echo"), "dreh": schalter("druck_echo", False)},
              {"text": "Raster läuft bei langen Mustern mit", "wert": janein("folgen"), "dreh": schalter("folgen", False)},
              {"text": "Bild", "wert": lambda: {"auto": "automatisch", "display": "Zynthian-Display", "hdmi": "HDMI", "beide": "beide"}[e["ausgabe"]],
               "dreh": wahl("ausgabe", ["auto", "display", "hdmi", "beide"], False), "hinweis": "gilt ab dem nächsten Start"},
              {"kopf": True, "text": f"Update · installiert ist Version {version()}"},
              {"text": "Nach Updates suchen", "wert": self.update_text, "ok": lambda: self.update_ok() or self.update_suchen()},
              {"text": "Update-Kanal", "wert": lambda: "Test (immer das Neueste)" if e["update_kanal"] == "test" else "Stabil (geprüft)", "dreh": wahl("update_kanal", ["stabil", "test"], False)},
              {"text": "Beim Start nach Updates suchen", "wert": janein("update_check"), "dreh": schalter("update_check", False)},
              {"text": "Alte Update-Dateien aufräumen", "wert": lambda: self.spaet_wert("aufraeumen", self.aufraeum_text), "ok": self.aufraeumen},
              {"kopf": True, "text": "Gerät"},
              netzwahl.menue_zeile(self),
              bluetoothwahl.menue_zeile(self),
              fern.menue_zeile(self),
              {"text": "Protokoll (was dem Ton zuletzt passiert ist)", "ok": self.protokoll_liste},
              {"text": "Fehlerberichte an GitHub (antippen = Test senden)", "wert": lambda: self.spaet_wert("bericht", self.bericht_text), "ok": self.bericht_test},
              {"text": "Bewertungen mitsenden – hilft, den Würfel zu verbessern (antippen = jetzt senden)", "wert": janein("bewertungen_senden"), "dreh": schalter("bewertungen_senden", False),
               "ok": lambda: self.geschmack_senden(sofort=True)},
              {"text": "Klang-Pack: eigene gekaufte Klänge für Dark Psy und Psycore (antippen = holen)", "wert": lambda: self.spaet_wert("pack", self.pack_text, 2.0), "ok": self.pack_holen},
              {"text": "Kurzanleitung", "ok": lambda: (setattr(self, "liste", None), setattr(self, "hilfe", True))},
              {"text": "Neu starten", "ok": lambda: self.programm([BEFEHL, "neustart"], "Neustart")},
              {"text": "Ausschalten", "farbe": B.ROT, "ok": lambda: self.programm([BEFEHL, "aus"], "Ausschalten")}]
        return z

    # ---- Das Menü: acht Kacheln, eine Ebene tief (ab 1.74) -------------------------------------------------

    def menue(self):
        """MENU: die Kachelseite. Jede Kachel öffnet die kurze Liste ihrer Kategorie, BACK führt wieder hierher zurück."""
        if self.dauertest_sperrt("das Menü"):
            return
        zahl = self.menue_zahlen()
        kacheln = []
        for kat, name, sym in MENUE_KATEGORIEN:
            n_ = zahl.get(kat, 0)
            kacheln.append({"text": name, "kat": kat, "zahl": n_,
                            "malen": (lambda s_, r_, aktiv, kat=kat, name=name, sym=sym, n_=n_:
                                      self._kachel_malen(s_, r_, aktiv, kat, name, sym, n_)),
                            "ok": (lambda kat=kat: self.menue_kategorie(kat))})
        self.liste = MenueKacheln(self, "Menü", kacheln)

    def menue_alles(self):
        """Alles in einer einzigen Liste – wie bis 1.73. Von der Kachelseite aus mit MENU, für alle, die lieber durchblättern."""
        if self.dauertest_sperrt("das Menü"):
            return
        self.liste = MenueListe(self, "Menü · alles", self.menue_zeilen(), vorher=self.menue)

    def menue_kategorie(self, kat):
        """Eine Kachel ist angetippt: nur die Zeilen dieser Kategorie zeigen. BACK (und „Zurück“) führt zu den Kacheln."""
        name = next((n for k, n, _s in MENUE_KATEGORIEN if k == kat), kat)
        zeilen = menue_nach_kategorie(self.menue_zeilen()).get(kat, [])
        if not zeilen:
            zeilen = [{"text": "Hier ist gerade nichts einzustellen.", "farbe": B.TX2}]
        self.liste = MenueListe(self, "Menü · " + name, zeilen, vorher=self.menue)
        self.menue_zuletzt = kat

    def menue_zahlen(self):
        """Wie viele Einstellungen in jeder Kachel stecken (Überschriften zählen nicht mit)."""
        nach = menue_nach_kategorie(self.menue_zeilen())
        return {kat: sum(1 for z in zl if not z.get("kopf")) for kat, zl in nach.items()}

    def menue_punkt(self, kat):
        """Ein Punkt auf der Kachel: hier wartet etwas oder läuft gerade etwas."""
        try:
            if kat == "lied":
                return bool(getattr(self, "radio", None) and self.radio.get("an"))
            if kat == "mitspielen":
                return bool(eingang.an(self)) or bool(self.e.get("hoert"))
            if kat == "geraet":
                if auftritt_an():                                # der Auftritts-Modus hält Updates und Hintergrund-Arbeit an
                    return True
                st = self.update["stand"]
                return bool(st and not isinstance(st, str) and st.get("verfuegbar"))
        except Exception:
            return False
        return False

    def _kachel_malen(self, s, r, aktiv, kat, name, sym, zahl):
        """Eine Kachel: Symbol, Name, wie viele Einstellungen drin sind – und ein Punkt, wenn dort etwas wartet."""
        B.symbol(s, sym, (r.centerx, r.y + int(r.h * 0.34)), max(B.S(9), int(r.h * 0.17)), B.GOLD2 if aktiv else B.GLUT)
        B.text(s, name, 16 if r.h >= B.S(90) else 14, (r.centerx, r.y + int(r.h * 0.66)), B.CHAMP, "mitte", max_b=r.w - B.S(8))
        B.text(s, "1 Zeile" if zahl == 1 else f"{zahl} Zeilen", 12, (r.centerx, r.y + int(r.h * 0.84)), B.TX2)
        if self.menue_punkt(kat):
            pygame.draw.circle(s, B.GRUEN, (r.right - B.S(12), r.y + B.S(12)), B.S(5))

    def midiweg_menue(self):
        """Die Zeilen des gemeinsamen MIDI-Wegs (midiweg.zeilen) als Menüzeilen: drehen = ±1, antippen = weiter. Gespeichert
        wird im Hintergrund-Faden (gemeinsam.py); der Wert in der Zeile kommt aus dem zuletzt gelesenen Stand."""
        gm = self.gm
        zeilen = []
        for zl in gm.zeilen or []:
            if zl.get("art") == "titel":
                continue
            sch = zl["schluessel"]

            def wert(sch=sch, alt=zl.get("wert", "")):
                for x in gm.zeilen or []:
                    if x.get("schluessel") == sch:
                        return x.get("wert", "")
                return alt
            if zl.get("art") == "dreh":
                zeilen.append({"text": zl["text"], "wert": wert, "dreh": lambda d=1, sch=sch: gm.weiter(sch, d or 1),
                               "hinweis": zl.get("hinweis", "")})
            else:
                zeilen.append({"text": zl["text"], "wert": wert, "ok": lambda sch=sch: gm.weiter(sch, 1),
                               "dreh": lambda d=1, sch=sch: gm.weiter(sch, 1), "hinweis": zl.get("hinweis", "")})
        if not zeilen:
            zeilen.append({"text": "MIDI-Weg wird gelesen …", "farbe": B.TX2})
        zeilen.append({"text": "MIDI-Weg als Bild ▸", "ok": lambda: self.mixseite_zeigen(2)})
        zeilen.append({"text": "Bühnen-Check ▸ (spielt einen Testton)", "ok": lambda: self.mixseite_zeigen(1)})
        zeilen.append({"text": "Gemeinsame Bibliothek", "wert": lambda: self.spaet_wert("zg", zg.herkunft, 30.0), "farbe": B.TX2})
        return zeilen

    def mixseite_zeigen(self, n):
        self.liste = None
        self.ansicht, self.mixseite = "mischer", n
        if n == 1 and self.gm.check is not None and not self.gm.check.laeuft and not self.gm.check.zeit:
            self.gm.check_starten()

    def _lage_sicher(self):
        try:
            return self.lage_text()
        except Exception as e:
            return f"(Lage nicht lesbar: {e!r})"

    def lage_text(self):
        """Was die Maschine gerade tat – kommt mit in jeden Bericht."""
        z, p = self.z, self.projekt
        return (f"--- Lage ---\nAnsicht {self.ansicht} · Track „{p.get('name')}“ ({p.get('stil')}) · {p['g']['bpm']:.0f} BPM · Muster {p['akt']} · "
                f"spielt {bool(z and z[0] > 0.5)} · Übergang {self.wue['art'] if self.wue else '–'} · Ton-Starts {self.ton.starts} · "
                f"Last {z[67] * 100 if z else -1:.0f} % · Aussetzer {z[66] if z else -1} · Befehle wartend {len(self.ton.wartend)} · verworfen {self.ton.verworfen}\n"
                f"Klänge: " + " · ".join((sp.get('eigen') or ('Synth' if sp['p'].get('typ', 0) >= 0.5 else f"Werk {int(sp['p'].get('sample', 0))}")) for sp in p['spuren']))

    def geschmack_senden(self, sofort=False):
        """Die Bewertungen als Bericht ins private Diagnose-Repository legen (wenn eingeschaltet und eingerichtet).
        Von selbst: zehn Minuten nach der letzten Bewertung – so kommt ein ganzer Abend in einem Stück."""
        if not self.e.get("bewertungen_senden", True) and not sofort:
            return
        if auftritt_an() and not sofort:                      # im Auftritt geht nichts von selbst ins Netz
            return
        seit = int(self.e.get("tagebuch_gesendet", 0))
        text, gesamt = geschmack.bericht_text(seit)
        pad_summe = lieblinge.summe(self.bew()) + 1000 * getattr(self, "_bew_stand", 0)
        pads_neu = pad_summe != int(self.e.get("pads_gesendet", -1))
        if gesamt <= seit and not pads_neu and not sofort:
            return
        text += "\n\n" + lieblinge.bericht_text(self._bew)          # Pads: wie oft gespielt, Pluspunkte, ausgeblendet
        lieblinge.speichern(DATEN, self._bew)
        if bericht.anlegen(DATEN, "bewertungen", text, version(), schlank=True):
            self.e["tagebuch_gesendet"] = gesamt
            self.e["pads_gesendet"] = pad_summe
            json_speichern(EINST, self.e)
            threading.Thread(target=lambda: bericht.senden(DATEN), daemon=True).start()
            if sofort:
                self.melde("Bewertungen angelegt – sie werden gesendet, wenn Internet und Upload eingerichtet sind", 4)
        elif sofort:
            self.melde("Gerade erst gesendet – in ein paar Minuten wieder", 2.5)

    def pack_text(self):
        s = pack.stand()
        if self.pack_lauf and self.pack_lauf.is_alive():
            return self.pack_stand or "läuft …"
        if not s["gesamt"]:
            return "kein Rezept"
        if s["fertig"] == s["gesamt"]:
            return f"{s['gesamt']} Klänge da"
        if not s["eingerichtet"]:
            return "in der Zentrale einrichten (System & Updates)"
        return f"{s['fertig']} von {s['gesamt']} – antippen holt den Rest"

    def pack_holen(self, leise=False):
        """Im Hintergrund holen, was fehlt (nur die benötigten Stücke aus dem privaten Repo). Stört weder Bild noch Ton."""
        if leise and auftritt_an():                           # im Auftritt geht nichts von selbst ins Netz
            return None
        if self.pack_lauf and self.pack_lauf.is_alive():
            return self.melde("Das Klang-Pack wird schon geholt", 2)
        if not pack.konf():
            return None if leise else self.melde("Klang-Pack: am Rechner die Zentrale öffnen → System & Updates → Klang-Pack → den Pack-Ordner wählen", 6)
        if not pack.fehlend():
            return None if leise else self.melde("Das Klang-Pack ist vollständig", 2)

        def lauf():
            ok, text = pack.holen(melden=lambda f, g, tx: setattr(self, "pack_stand", f"{f} von {g}"), halt=lambda: not self.laeuft, faeden=2)
            klang.neu_lesen()
            self.pack_stand = ""
            if ok or not leise:
                self.melde(text + (" – ab dem nächsten Würfeln dabei" if ok else ""), 5)
        self.pack_stand = "beginnt …"
        self.pack_lauf = threading.Thread(target=lauf, daemon=True)
        self.pack_lauf.start()
        if not leise:
            self.melde("Klang-Pack wird geholt – du kannst weiterspielen", 3)

    def bericht_text(self):
        n = len(bericht.offen(DATEN))
        if not bericht.konf():
            return f"{n} warten · Upload nicht eingerichtet" if n else "Upload nicht eingerichtet"
        return bericht.status["text"] or (f"{n} warten" if n else "bereit")

    def bericht_test(self):
        bericht.anlegen(DATEN, "test", "Test-Bericht, von Hand ausgelöst (Einstellungen).", version(), self.lage_text())
        threading.Thread(target=lambda: (bericht.status.__setitem__("pause_bis", 0), bericht.senden(DATEN)), daemon=True).start()
        self.melde("Test-Bericht angelegt – wird gesendet, wenn Internet und Upload eingerichtet sind", 4)

    def protokoll_liste(self):
        zeilen = protokoll_text(40).split("\n")
        z = [{"text": "Am Handy lesen und kopieren: Fernbedienung öffnen → ganz unten „Protokoll“", "farbe": B.GOLD2}]
        z += [{"text": (s[11:] if len(s) > 20 and s[4] == "-" and s[13] == ":" else s)[:110], "farbe": B.TX2} for s in reversed(zeilen)]
        self.liste = B.Liste(self, "Protokoll – das Neueste oben", z)

    protokoll_text = staticmethod(protokoll_text)

    def laden_liste(self):
        z = [{"text": n, "wert": lambda t=t: time.strftime("%d.%m. %H:%M", time.localtime(t)), "ok": lambda p=p: self.laden(p)}
             for n, p, t in M.projekte(PROJEKTE)]
        z = [{"kopf": True, "text": "Werk-Presets"}] + [
            {"text": n, "wert": lambda w=w: f"{w[1]} · {w[2]} BPM", "farbe": B.GOLD2, "ok": lambda n=n: self.werk_laden(n)}
            for n, w in zip(PR.WERK_NAMEN, PR.WERK)] + [{"kopf": True, "text": "Eigene Projekte"}] + (z or [{"text": "noch nichts gespeichert", "farbe": B.TX2}])
        self.liste = B.Liste(self, "Laden", z)

    def stil(self):
        """Der Stil, in dem gewürfelt wird (bleibt gewählt, bis man ihn ändert)."""
        s = self.e.get("stil") or self.projekt.get("stil")
        return s if s in generator.STILE else "Tekk"

    def art(self):
        a = self.e.get("art", "Gemischt")
        return a if a in generator.ARTEN else "Gemischt"

    def art_weiter(self, d=1):
        """Würfel-Art: derselbe Stil, andere Stimmung – Gemischt, Klassisch, Instrumente, Verträumt, Dunkel, Minimal, Wild."""
        n = generator.ART_NAMEN
        self.e["art"] = n[(n.index(self.art()) + d) % len(n)]
        json_speichern(EINST, self.e)
        self.melde(f"Würfel-Art {self.e['art']}: {generator.ARTEN[self.e['art']]}", 3)

    def stil_weiter(self, d):
        n = generator.STIL_NAMEN
        self.e["stil"] = n[(n.index(self.stil()) + d) % len(n)]
        json_speichern(EINST, self.e)

    def stil_liste(self):
        def nimm(n):
            self.e["stil"] = n
            json_speichern(EINST, self.e)
            self.liste = None
        z = [{"text": n, "wert": lambda n=n: f"{generator.STILE[n]['bpm'][0]}–{generator.STILE[n]['bpm'][1]} BPM", "ok": lambda n=n: nimm(n)}
             for n in generator.STIL_NAMEN]
        z.append({"text": "Tempo-Ziel (drehen)", "wert": self.wurf_bpm_text, "dreh": self.wurf_bpm_dreh, "ok": self.wurf_bpm_umschalten})
        self.liste = B.Liste(self, "Stil für den Würfel", z, generator.STIL_NAMEN.index(self.stil()), spalten=2)

    def programm(self, cmd, name):
        if self.dauertest_sperrt("Programmwechsel"):
            return
        _sync_letzt.clear()                                     # vor dem Wechsel: sicher auf die Karte
        self.sichern()
        self.melde(f"{name} …", 6)
        if not os.path.exists(cmd[0]):
            return self.melde(f"{name} ist auf diesem Gerät nicht installiert")
        if cmd[0] != BEFEHL:
            try:
                with open("/run/tekkmaschine.ziel", "w") as f:
                    f.write("anderes")
            except OSError:
                pass
        schreiben_abwarten(3.0)                             # der Zwischenstand soll auf der Karte sein, bevor etwas anderes startet oder das Gerät ausgeht
        losgeloest(cmd)

    # ---- Updates ----
    def update_suchen(self):
        import threading
        gesperrt, grund = updates_gesperrt()
        if gesperrt:
            if auftritt_an():
                return self.melde("Auftritts-Modus ist an – keine Updates. Ausschalten: ganz oben im Menü", 4)
            return self.melde(f"Updates sind gesperrt ({grund})", 4)
        if self.dauertest_sperrt("Update"):
            return
        self.update = {"stand": "sucht", "zeit": time.monotonic()}

        def lauf():
            try:
                st = akt.pruefen()
                st["bereit"] = akt.bestand(st.get("neueste"))["bereit"]
            except Exception as e:                              # (nie auf „sucht …“ stehen bleiben)
                st = {"installiert": akt.installiert(), "neueste": None, "verfuegbar": False, "fehler": f"Suche ging nicht ({type(e).__name__})", "zweig": "", "zeit": time.time(),
                      "bereit": None}
            self.update = {"stand": st, "zeit": time.monotonic()}
        threading.Thread(target=lauf, daemon=True).start()

    def update_bild(self):
        """Läuft ein Update (hier oder von der Zentrale gestartet)? → (Anteil, Text) für das Update-Bild mit der tanzenden Gans, sonst None"""
        u = self.updater.stand
        jetzt = time.monotonic()
        if not (u["aktiv"] or u["fertig"]):
            if jetzt - getattr(self, "upd_aussen_zeit", 0) > 0.7:
                self.upd_aussen_zeit = jetzt
                self.upd_aussen = akt.stand_von_aussen()
            u = self.upd_aussen
            if not u:
                self.update_bild_aus = False
                return None
        if self.update_bild_aus:
            return None
        text = u.get("text") or {"laden": "Lade die neue Version", "installieren": "Installiere"}.get(u.get("phase", ""), "Update läuft")
        return (1.0 if u.get("fertig") else float(u.get("anteil", 0.0)), "Fertig – startet gleich neu" if u.get("fertig") else text)

    def update_text(self):
        st = self.update["stand"]
        u = self.updater.stand
        if auftritt_an() and not u["aktiv"]:
            return "Auftritts-Modus: keine Updates"
        if u["aktiv"]:
            return f"{u['text']} {int(u['anteil'] * 100)} %"
        if u["fehler"]:
            return u["fehler"][:40]
        if st is None:
            return "antippen"
        if st == "sucht":
            return "sucht …"
        if st["fehler"]:
            return st["fehler"]
        if st["verfuegbar"]:
            return f"Version {st['neueste']} – antippen zum Installieren"
        return f"aktuell ({st['installiert']})"

    def update_ok(self):
        if updates_gesperrt()[0] or dauertest_laeuft():
            return False
        st = self.update["stand"]
        if isinstance(st, dict) and st.get("verfuegbar") and not self.updater.stand["aktiv"]:
            _sync_letzt.clear()
            self.sichern()
            self.updater.starten(st["neueste"], st["bereit"][0] if st.get("bereit") else None)
            return True
        return False

    def spaet_wert(self, name, rechnen, alle=4.0):
        """Wert einer Menü-Zeile, für den die Karte gelesen werden muss (Update-Reste zählen, Berichte, Klang-Pack): ein
        Hintergrund-Faden rechnet ihn höchstens alle paar Sekunden, die Zeile zeigt den letzten Stand. Die Zeilen-Werte werden
        bei JEDEM Bild gefragt – bis 1.30 las das Menü dabei jedes Mal die Karte (mit einer liegengebliebenen Update-Datei
        prüfte es sie bei jedem Bild ganz durch: das Menü stockte, Lied-Kette und Regie kamen zu spät)."""
        alle_ = self.__dict__.setdefault("_spaet", {})
        c = alle_.get(name)
        if c is None:
            c = alle_[name] = {"text": "…", "zeit": -1e9, "lauf": False}
        if not c["lauf"] and time.monotonic() - c["zeit"] > alle:
            c["lauf"] = True

            def lauf():
                try:
                    c["text"] = str(rechnen())
                except Exception as e:
                    c["text"] = "?"
                    print("Menü-Wert", name, repr(e), file=sys.stderr)
                c["zeit"] = time.monotonic()
                c["lauf"] = False
            threading.Thread(target=lauf, daemon=True, name="tm-wert-" + name).start()
        return c["text"]

    def spaet_neu(self, name):
        """nach einer Aktion: den Wert gleich neu rechnen lassen"""
        c = self.__dict__.get("_spaet", {}).get(name)
        if c:
            c["zeit"] = -1e9

    def aufraeum_text(self):
        weg = akt.bestand()["weg"]
        return "nichts zu tun" if not weg else f"{len(weg)} Dinge · {akt.groesse_text(sum(g for _, g, _ in weg))}"

    def aufraeumen(self):
        if getattr(self, "aufraeum_lauf", None) and self.aufraeum_lauf.is_alive():
            return

        def lauf():                                         # Löschen von 150 MB auf der Karte kann Sekunden dauern: nie im Faden der Oberfläche
            try:
                self.melde(f"{akt.groesse_text(akt.aufraeumen(akt.bestand()['weg']))} freigegeben")
            except Exception as e:
                self.melde(f"Aufräumen ging nicht: {e}"[:80], 5)
            self.spaet_neu("aufraeumen")
        self.aufraeum_lauf = threading.Thread(target=lauf, daemon=True, name="tm-aufraeumen")
        self.aufraeum_lauf.start()

    def sichern(self):
        """Zwischenstand des Tracks – der eigene Schreib-Faden bringt ihn auf die Karte, die Oberfläche wartet nie darauf."""
        try:
            spaeter_schreiben(AKTUELL, json.dumps(M._packen(self.projekt), ensure_ascii=False, separators=(",", ":")), sync=True)
        except (TypeError, ValueError) as e:
            print("Sichern:", e, file=sys.stderr)
        self.geaendert = 0.0

    # ------------------------------------------------------------------ Drehregler je Ansicht
    def r_spur(self, key, t=None):
        t = self.spur if t is None else t
        name, mn, mx, st, fmt = M.SPUR_REGLER[key]
        v = self.projekt["spuren"][t]["p"][key]
        return (name + (" ~" if self.hat_auto(f"p:{t}:{key}") else ""), fmt(v), (v - mn) / (mx - mn), lambda d: self.spur_aendern(t, key, d), None)

    def r_glob(self, key, druck=None, faktor=1):
        name, mn, mx, st, fmt = M.GLOBAL_REGLER[key]
        v = self.projekt["g"][key]
        return (name + (" ~" if self.hat_auto(f"g:{key}") else ""), self.glob_text(key), (v - mn) / (mx - mn), lambda d: self.glob_aendern(key, d * faktor), druck)

    def klang_seiten(self):
        return M.SEITEN_SYNTH if self.ist_synth() else M.SEITEN_SAMPLE

    # Was ein Drehregler außer seiner Grundbelegung noch sein kann: Regler drücken + drehen (oder oben auf sein Feld tippen)
    # schaltet durch. Gemerkt je Fenster und Regler – so spart man sich den Sprung in ein anderes Fenster.
    # Zugeschnitten aufs Spielen: zuerst die Effekte und Live-Griffe, dann Griffe auf ganze Gruppen (Melodie, Bass, Drums),
    # dann die gewählte Spur – Pegel und Bauen stehen ganz hinten. Oben auf das Feld tippen öffnet dieselbe Auswahl als Liste.
    REGLER_SORTIMENT = [
        ("Effekte", [("g", "filter"), ("g", "fres"), ("m", "echo"), ("g", "dly_time"), ("m", "hall"), ("g", "drive"),
                     ("g", "fx2_mix"), ("g", "fx2_rate"), ("g", "fx2_tiefe"), ("g", "fx2_art")]),
        ("Live", [("m", "effekt"), ("m", "stotter"), ("m", "duenn"), ("m", "variation"), ("g", "transpose"), ("m", "stil")]),
        ("Melodie · Bass · Drums", [("s", "melodie.cut"), ("s", "melodie.dly"), ("s", "melodie.rev"), ("s", "bass.cut"), ("s", "becken.cut"),
                                    ("s", "drums.dly"), ("s", "drums.rev")]),
        ("Gewählte Spur", [("p", "cut"), ("p", "dly"), ("p", "rev"), ("p", "decay"), ("p", "tune"), ("p", "drive")]),
        ("Pegel und Bauen", [("m", "drums"), ("m", "bass"), ("m", "melodie"), ("p", "vol"), ("g", "vol"), ("x", "musterlaenge"), ("x", "spurlaenge")]),
        ("Eingang (Handpan)", [("e", "eingang"), ("g", "in_rev"), ("g", "in_dly")]),     # ab 1.37 – hinten angehängt: gemerkte Wahlen bleiben gültig
    ]
    REGLER_FACH = [e_ for _, liste_ in REGLER_SORTIMENT for e_ in liste_]
    REGLER_STAND = 3                                            # ändert sich die Liste, gilt die gemerkte Wahl nicht mehr
    GRUPPEN = {"drums": ("Drums", (0, 1, 2, 3)), "bass": ("Bass", (4,)), "melodie": ("Melodie", (5, 6, 7)), "becken": ("Becken", (2, 3))}
    GRUPPEN_GRIFF = {"cut": "{}-Filter", "dly": "{} → Echo", "rev": "{} → Hall"}
    REGLER_EFFEKTE = ("stutter", "roll", "fill", "build", "break", "drums", "melodie", "boden", "tops", "bass", "kick", "wurf", "hall", "tauch", "steig",
                      "hoch", "zerre", "strudel", "bremse")
    DUENN_FOLGE = (7, 6, 5, 3, 2, 1, 4)                         # in dieser Reihenfolge fallen die Spuren weg – die Kick bleibt bis zuletzt

    # ---- Übergangs-Akzente: an Wendepunkten der Lied-Kette ein Trommelwirbel, ein Atemholen oder ein Echo-Wurf ----
    def akzent_planen(self, von, nach, jetzt):
        if not self.e.get("akzente", True) or getattr(self, "akzent", None):
            return
        if self.e.get("uebergaenge", "normal") != "aus" and self.projekt.get("teile"):
            return                                          # die Regie (ab 1.14) macht die Übergänge zwischen den Teilen

        if jetzt - getattr(self, "akzent_zeit", -1e9) < M.AKZENT_ABSTAND:
            return
        art = M.akzent_waehlen(von, nach, random.random(), getattr(self, "akzent_zuletzt", None))
        if not art:
            return
        self.akzent = {"art": art, "m": von, "zeit": jetzt}
        self.akzent_zeit, self.akzent_zuletzt = jetzt, art
        if art == "fill" and not self.live.get("fill"):
            self.live_setzen("fill", True)
        elif art == "echo":
            self.echo_wurf(True)

    def akzent_lauf(self, z):
        a = getattr(self, "akzent", None)
        if not a:
            return
        spielt = bool(z and z[0] > 0.5)
        m = int(z[2]) if z else -1
        if a["art"] == "luft" and spielt and m == a["m"]:
            ln = self.projekt["muster"][m]["len"]
            soll = int(z[1]) >= ln - 4
            if soll != getattr(self, "akzent_maske", False):
                self.akzent_maske = soll
                self.ton.cmd(c="g", k="breakmask", v=self._maske())
        if not spielt or m != a["m"] or time.monotonic() - a["zeit"] > 20:
            self.akzent = None
            if a["art"] == "fill" and not self.gedrueckt.get("F1") and not self.auto_fill:
                self.live_setzen("fill", False)
            elif a["art"] == "echo" and not self.gedrueckt.get("ALT"):
                self.echo_wurf(False)
            if getattr(self, "akzent_maske", False):
                self.akzent_maske = False
                self.ton.cmd(c="g", k="breakmask", v=self._maske())

    def _maske(self):
        maske = 0
        if getattr(self, "akzent_maske", False):
            maske |= M.MASKEN["break"]
        for k, m in M.MASKEN.items():
            if self.live[k]:
                maske |= m
        for t_ in self.DUENN_FOLGE[:getattr(self, "duenn", 0)]:
            maske |= 1 << t_
        return maske

    def duenn_dreh(self, d=0, wert=None):
        """Ausdünnen: ein Dreh nimmt Spur um Spur heraus (FX, Stab, Acid, Becken … zuletzt der Bass) und bringt sie zurück."""
        self.duenn = max(0, min(len(self.DUENN_FOLGE), (self.duenn + d) if wert is None else wert))
        self.ton.cmd(c="g", k="breakmask", v=self._maske())

    def echo_dreh(self, d=0, wert=None):
        g = self.projekt["g"]
        m = max(0.0, min(1.0, (g["dly_mix"] / 1.5 + d * 0.04) if wert is None else wert))
        self.glob_aendern("dly_mix", wert=m * 1.5)
        self.glob_aendern("dly_fb", wert=0.25 + m * 0.6)        # mehr Echo = auch längere Fahnen

    def hall_dreh(self, d=0, wert=None):
        g = self.projekt["g"]
        m = max(0.0, min(1.0, (g["rev_mix"] / 1.5 + d * 0.04) if wert is None else wert))
        self.glob_aendern("rev_mix", wert=m * 1.5)
        self.glob_aendern("rev_size", wert=0.35 + m * 0.6)

    def gruppe_pegel(self, name, key="vol"):
        sp = self.projekt["spuren"]
        return max(sp[t_]["p"][key] for t_ in self.GRUPPEN[name][1])

    def _gruppe_ort(self, name, key):
        return f"{name}.{key}/{self.projekt.get('name')}/{self.projekt.get('saat')}"

    def gruppe_dreh(self, name, d, key="vol"):
        """Ein Regler einer ganzen Gruppe (Pegel, Filter, Echo- oder Hall-Anteil) – das Verhältnis der Spuren untereinander bleibt."""
        alt = self.gruppe_pegel(name, key)
        neu = max(0.0, min(1.2 if key == "vol" else 1.0, alt + d * 0.04))
        merk = self.gruppe_merk.setdefault(name if key == "vol" else f"{name}.{key}", {})
        self.gruppe_grund.setdefault(self._gruppe_ort(name, key), {t_: self.projekt["spuren"][t_]["p"][key] for t_ in self.GRUPPEN[name][1]})
        if alt > 0.02:                                          # Verhältnis merken, solange etwas zu hören ist
            for t_ in self.GRUPPEN[name][1]:
                merk[t_] = self.projekt["spuren"][t_]["p"][key] / alt
        for t_ in self.GRUPPEN[name][1]:
            self.spur_aendern(t_, key, wert=neu * (merk.get(t_, 1.0) if alt > 0.02 or key == "vol" else 1.0))

    def gruppe_zurueck(self, name, key):
        """Regler drücken: die Gruppe steht wieder so, wie sie vor dem ersten Dreh war."""
        for t_, v in (self.gruppe_grund.pop(self._gruppe_ort(name, key), None) or {}).items():
            self.spur_aendern(t_, key, wert=v)

    def regler_effekt_dreh(self, d):
        """Live-Effekt auf dem Drehregler: drehen wählt (ein laufender wird dabei losgelassen), drücken schaltet ein und aus."""
        if self.regler_fx_an:
            self.effekt(self.regler_fx, False)
            self.regler_fx_an = False
        n = self.REGLER_EFFEKTE
        self.regler_fx = n[(n.index(self.regler_fx) + (1 if d > 0 else -1)) % len(n)]

    def regler_effekt_druck(self):
        self.regler_fx_an = not self.regler_fx_an
        self.effekt(self.regler_fx, self.regler_fx_an)

    def stotter_dreh(self, d):
        self.e["stotter"] = (self.e["stotter"] + (1 if d > 0 else -1)) % len(M.STOTTER)
        if self.live.get("stutter"):
            self.ton.cmd(c="g", k="stutter", v=M.STOTTER[self.e["stotter"]][0])

    def variation_dreh(self, d):
        """Zur nächsten Variation, in der etwas steht (leere Muster werden übersprungen)."""
        ms = self.projekt["muster"]
        m = self.projekt["akt"]
        for _ in range(len(ms)):
            m = (m + (1 if d > 0 else -1)) % len(ms)
            if any(s for sp in ms[m]["spuren"] for s in sp):
                break
        self.muster_wahl(m)

    def _regler_ort(self):
        a = self.ansicht
        return a + {"raster": ":" + self.rmodus, "klang": f":{self.kseite}", "muster": f":{self.mseite}",
                    "mischer": f":{self.mixseite}" if self.mixseite else ""}.get(a, "")

    # ---- MIXER-Fenster, zweite und dritte Seite: Bühnen-Check und MIDI-Weg (gemeinsame Bibliothek) ----
    def midiweg_zeile(self, anfang, ende=""):
        """Die erste Zeile des MIDI-Wegs, deren Schlüssel so beginnt (und endet) → Zeile oder None"""
        for zl in self.gm.zeilen or []:
            sch = zl.get("schluessel", "")
            if sch.startswith(anfang) and sch.endswith(ende):
                return zl
        return None

    def midiweg_geraete(self):
        b = self.gm.bild
        return list(b["links"]) if b else []

    def midiweg_geraet(self):
        g = self.midiweg_geraete()
        if not g:
            return None
        self.midiweg_wahl = max(0, min(len(g) - 1, self.midiweg_wahl))
        return g[self.midiweg_wahl]

    def midiweg_grundwert(self, art, kennung=None):
        """Regler drücken = Grundwert: Thru-Kanal rein „alle“, Kanal raus „wie gekommen“, Geräte-Kanal „alle“, Takt „extern“.
        Geschrieben wird im Hintergrund-Faden."""
        mw = zg.midiweg

        def f(d):
            if art == "rein":
                for w in d["wege"]:
                    if w["art"] == "thru":
                        w["kanal_rein"] = 0
                        break
            elif art == "raus":
                for z_ in d["ziele"]:
                    if z_["anschluss"] == "din":
                        z_["kanal"] = 0
                        break
            elif art == "geraet":
                for q in d["quellen"]:
                    if q["id"] == kennung:
                        q["kanal"], q["erkennen"], q["erkannt"] = 0, False, False
            elif art == "takt":
                d["takt"]["modus"] = "extern"
            return d
        threading.Thread(target=lambda: (mw.aendern(f), self.gm.wecken.set()), daemon=True).start()
        self.melde({"rein": "Thru: alle Kanäle", "raus": "Kanal raus: wie gekommen", "geraet": "Kanal: alle", "takt": "Takt: von außen"}[art], 1.5)

    def _seiten_regler(self):
        if self.ansicht == "muster" and self.mseite == 5:
            # Radio: Sender · Abstand · wann gewechselt wird · nur was gefällt. Drücken = Grundwert (wie überall).
            e = self.e

            def sender_dreh(d):
                self.radio_sender_weiter(d or 1)

            def min_dreh(d):
                i = radio.MINUTEN.index(radio.minuten(e))
                e["radio_min"] = radio.MINUTEN[max(0, min(len(radio.MINUTEN) - 1, i + (1 if d > 0 else -1)))]
                json_speichern(EINST, e)
                if radio.an(self):
                    radio.zustand(self)["faellig"] = time.monotonic() + radio.minuten(e) * 60.0

            def wann_dreh(d):
                i = radio.WANN.index(radio.wann(e))
                e["radio_wann"] = radio.WANN[(i + (1 if d > 0 else -1)) % len(radio.WANN)]
                json_speichern(EINST, e)

            def gut_dreh(d):
                e["radio_nur_gut"] = d > 0
                json_speichern(EINST, e)

            def grund(key, wert):
                def tun():
                    e[key] = wert
                    json_speichern(EINST, e)
                    if key == "radio_sender" and radio.an(self):
                        radio.vorbereiten(self, zwingen=True)
                return tun
            alle = radio.liste(e)
            i_s = next((i for i, x in enumerate(alle) if x[0] == e.get("radio_sender", "alles")), 0)
            return [("Sender", radio.sender(e)[1], (i_s + 1) / max(1, len(alle)), sender_dreh, grund("radio_sender", "alles")),
                    ("Wechsel alle", f"{radio.minuten(e)} min", (radio.MINUTEN.index(radio.minuten(e)) + 1) / len(radio.MINUTEN), min_dreh, grund("radio_min", 5)),
                    ("Gewechselt wird", radio.WANN_TEXT[radio.wann(e)], (radio.WANN.index(radio.wann(e)) + 1) / len(radio.WANN), wann_dreh, grund("radio_wann", "teil")),
                    ("Nur was gefällt", "an" if e.get("radio_nur_gut") else "aus", 1.0 if e.get("radio_nur_gut") else 0.0, gut_dreh, grund("radio_nur_gut", False))]
        if self.seite_check():
            c = self.gm.check
            return [("Bühnen-Check · drücken = nochmal", "prüft …" if c and c.laeuft else "bereit", 1.0 if c and c.laeuft else 0.0,
                     lambda d: None, self.gm.check_starten),
                    ("", "", 0.0, lambda d: None, None), ("", "", 0.0, lambda d: None, None), ("", "", 0.0, lambda d: None, None)]
        if not self.seite_midiweg():
            return None
        gm = self.gm
        rein, raus, takt_ = self.midiweg_zeile("weg:", ":kanal_rein"), self.midiweg_zeile("ziel:"), self.midiweg_zeile("takt")
        g = self.midiweg_geraet()
        gz = self.midiweg_zeile(f"quelle:{g['id']}:") if g else None

        def r(zl, name, grund):
            if not zl:
                return (name, "–", 0.0, lambda d: None, None)
            return (name, zl.get("wert", ""), 0.5, lambda d, sch=zl["schluessel"]: gm.weiter(sch, d or 1), grund)
        return [r(rein, "Thru: Kanal rein", lambda: self.midiweg_grundwert("rein")),
                r(raus, "Kanal raus" + (f" · {raus['text'].split(':')[0]}" if raus else ""), lambda: self.midiweg_grundwert("raus")),
                r(gz, "Kanal · " + (g["name"] if g else "Gerät"), (lambda: self.midiweg_grundwert("geraet", g["id"])) if g else None),
                r(takt_, "Takt kommt von", lambda: self.midiweg_grundwert("takt"))]

    def _regler_aus_fach(self, art, key):
        if art == "g" and key in M.GLOBAL_REGLER:
            if key == "fres":
                return self.r_glob(key, lambda: self.glob_aendern("fres", wert=0.25), 2)
            if key == "transpose":
                return self.r_glob(key, lambda: self.glob_aendern("transpose", wert=0))
            return self.r_glob(key, None, 2 if key in ("filter", "vol", "dly_fb", "rev_mix", "rev_size", "drive", "dly_mix", "fx2_mix", "fx2_rate", "fx2_tiefe", "fres") else 1)
        if art == "e":
            return eingang.regler(self)
        if art == "p" and key in M.SPUR_REGLER:
            r = self.r_spur(key)
            return (f"{r[0]} · {self.projekt['spuren'][self.spur]['name']}",) + tuple(r[1:])
        if art == "s":
            name, was = key.split(".")
            v = self.gruppe_pegel(name, was)
            return (self.GRUPPEN_GRIFF[was].format(self.GRUPPEN[name][0]), "offen" if was == "cut" and v >= 0.99 else f"{v * 100:.0f} %", v,
                    lambda d: self.gruppe_dreh(name, d, was), lambda: self.gruppe_zurueck(name, was))
        if art == "m":
            g = self.projekt["g"]
            if key == "effekt":
                return ("Effekt · drücken schaltet", self.F_EFFEKTE[self.regler_fx].split(" (")[0] + (" ●" if self.regler_fx_an else ""),
                        1.0 if self.regler_fx_an else (self.REGLER_EFFEKTE.index(self.regler_fx) + 1) / len(self.REGLER_EFFEKTE) * 0.6,
                        self.regler_effekt_dreh, self.regler_effekt_druck)
            if key == "stotter":
                an = bool(self.live.get("stutter"))
                return ("Stotter · drücken schaltet", M.STOTTER[self.e["stotter"] % len(M.STOTTER)][1] + (" ●" if an else ""), 1.0 if an else 0.3,
                        self.stotter_dreh, lambda: self.live_setzen("stutter", not self.live.get("stutter")))
            if key == "echo":
                v = g["dly_mix"] / 1.5
                return ("Echo", f"{v * 100:.0f} %", v, lambda d: self.echo_dreh(d), lambda: self.echo_dreh(wert=0.0 if v > 0.02 else 0.67))
            if key == "hall":
                v = g["rev_mix"] / 1.5
                return ("Hall", f"{v * 100:.0f} %", v, lambda d: self.hall_dreh(d), lambda: self.hall_dreh(wert=0.0 if v > 0.02 else 0.67))
            if key == "duenn":
                n = self.duenn
                namen = [self.projekt["spuren"][t_]["name"] for t_ in self.DUENN_FOLGE[:n]]
                return ("Ausdünnen", "alles da" if not n else ("nur Kick" if n >= 7 else f"ohne {namen[-1]} +{n - 1}" if n > 1 else f"ohne {namen[0]}"),
                        n / 7, lambda d: self.duenn_dreh(d), lambda: self.duenn_dreh(wert=0))
            if key == "variation":
                return ("Variation", M.MUSTER_NAMEN[self.projekt["akt"]], (self.projekt["akt"] + 1) / len(self.projekt["muster"]),
                        self.variation_dreh, lambda: self.variation_dreh(1))
            if key == "stil":
                n = generator.STIL_NAMEN
                return ("Stil · drücken würfelt", self.stil(), (n.index(self.stil()) + 1) / len(n), self.stil_weiter, lambda: self.wuerfeln())
            if key in self.GRUPPEN:
                v = self.gruppe_pegel(key)
                return (self.GRUPPEN[key][0] + " leiser/lauter", f"{v * 100:.0f} %", v / 1.2, lambda d: self.gruppe_dreh(key, d), None)
            return None
        m = self.muster
        if key == "musterlaenge":
            return ("Musterlänge", f"{m['len']} Schritte", m["len"] / 64, self.muster_laenge, None)
        if key == "spurlaenge":
            return (f"Länge {self.projekt['spuren'][self.spur]['name']}", "wie Muster" if not m["tlen"][self.spur] else str(m["tlen"][self.spur]),
                    self.laenge() / 64, self.spur_laenge, lambda: (m["tlen"].__setitem__(self.spur, 0), self.muster_senden([self.spur])))
        return None

    def regler(self):
        grund = list(self._seiten_regler() or self._regler_grund())
        wahl = self.e.get("regler_wahl") or {}
        ort = self._regler_ort()
        for i in range(4):
            w = wahl.get(f"{ort}:{i}", 0)
            if w:
                r = self._regler_aus_fach(*self.REGLER_FACH[(w - 1) % len(self.REGLER_FACH)])
                if r:
                    grund[i] = tuple(r) + ((None,) if len(r) < 5 else ())
        return grund

    def regler_gewaehlt(self, i):
        return bool((self.e.get("regler_wahl") or {}).get(f"{self._regler_ort()}:{i}", 0))

    def regler_weiter(self, i, d=1):
        """Belegung dieses Drehreglers weiterschalten (0 = Grundbelegung des Fensters)."""
        wahl = self.e.setdefault("regler_wahl", {})
        key = f"{self._regler_ort()}:{i}"
        grund_namen = {r[0] for r in self._regler_grund()}
        n = len(self.REGLER_FACH) + 1
        w = wahl.get(key, 0)
        for _ in range(n):                                      # überspringen, was es hier nicht gibt oder schon auf einem Regler liegt
            w = (w + (1 if d > 0 else -1)) % n
            if w == 0:
                break
            r = self._regler_aus_fach(*self.REGLER_FACH[w - 1])
            if r and r[0] not in grund_namen and not any(wahl.get(f"{self._regler_ort()}:{j}", 0) == w for j in range(4) if j != i):
                break
        if w:
            wahl[key] = w
        else:
            wahl.pop(key, None)
        json_speichern(EINST, self.e)
        self.melde(f"Regler {i + 1}: {self.regler()[i][0]}" + ("" if w else " (Grundbelegung)"), 1.5)

    def regler_setzen(self, i, w):
        """Belegung dieses Drehreglers festlegen (0 = Grundbelegung des Fensters); lag sie schon auf einem anderen Regler, wird der frei."""
        wahl = self.e.setdefault("regler_wahl", {})
        ort = self._regler_ort()
        for j in range(4):
            if w and j != i and wahl.get(f"{ort}:{j}", 0) == w:
                wahl.pop(f"{ort}:{j}", None)
        if w:
            wahl[f"{ort}:{i}"] = w
        else:
            wahl.pop(f"{ort}:{i}", None)
        json_speichern(EINST, self.e)
        self.liste = None
        self.melde(f"Regler {i + 1}: {self.regler()[i][0]}" + ("" if w else " (Grundbelegung)"), 1.5)

    def regler_liste(self, i):
        """Was dieser Drehregler in diesem Fenster einstellt – eine Liste, eine Ebene."""
        jetzt = (self.e.get("regler_wahl") or {}).get(f"{self._regler_ort()}:{i}", 0)
        grund = self._regler_grund()[i]
        z = [{"text": f"Grundbelegung: {grund[0]}", "ok": lambda: self.regler_setzen(i, 0), **({"farbe": B.GOLD2} if not jetzt else {})}]
        w, wahl_zeile = 0, 0
        for titel, eintraege in self.REGLER_SORTIMENT:
            z.append({"text": titel, "kopf": True})
            for art, key in eintraege:
                w += 1
                r = self._regler_aus_fach(art, key)
                if not r:
                    continue
                if w == jetzt:
                    wahl_zeile = len(z)
                z.append({"text": r[0], "wert": lambda art=art, key=key: (self._regler_aus_fach(art, key) or ("", ""))[1], "ok": lambda w=w: self.regler_setzen(i, w),
                          **({"farbe": B.GOLD2} if w == jetzt else {})})
        self.liste = B.Liste(self, f"Drehregler {i + 1} in diesem Fenster", z, wahl_zeile)

    def _regler_grund(self):
        a = self.ansicht
        if a == "raster" and self.rmodus == "spur":
            key = (self.projekt["akt"], self.spur)
            d = (self.muster.get("dichte") or [100] * M.NT)[self.spur]
            gesetzt = sum(1 for s in self.muster["spuren"][self.spur] if s)
            n = generator.figuren_anzahl(self.spur, self.ist_synth())
            return [("Figur", self.figur_name.get(key, "drehen …"), (self.figur_nr.get(key, 0) + 1) / n, self.figur_dreh, self.spur_leeren),
                    ("Dichte", f"{d} %", d / 100, self.dichte_dreh, lambda: self.dichte_dreh(wert=100)),
                    ("Drehen", f"{gesetzt} Schritte", 0.5, self.drehen, self.takt_kopieren),
                    self.r_spur("var")[:4] + (lambda: self.spur_aendern(self.spur, "var", wert=0),)]
        if a == "raster" and self.rmodus == "fein":
            s = M.voll(self.schritt() or self.vorgabe)
            grau = "" if self.schritt() else " ·"
            vt = "genau" if not s[6] else (f"{-s[6]} % früher" if s[6] < 0 else f"{s[6]} % später")
            m = self.muster
            return [("Versatz" + grau, vt, (s[6] + 50) / 100, lambda d: self.fein_dreh(6, d), lambda: self.fein_dreh(6, 0)),
                    ("Wirbel" + grau, f"×{s[4]}" if s[4] > 1 else "aus", s[4] / 4, lambda d: self.fein_dreh(4, d), lambda: self.fein_dreh(4, 0)),
                    ("Slide" + grau, "an" if s[5] else "aus", 1.0 if s[5] else 0.0, lambda d: self.fein_dreh(5, d), lambda: self.fein_dreh(5, 0)),
                    (f"Länge {self.projekt['spuren'][self.spur]['name']}", "wie Muster" if not m["tlen"][self.spur] else str(m["tlen"][self.spur]),
                     self.laenge() / 64, self.spur_laenge, lambda: (m["tlen"].__setitem__(self.spur, 0), self.muster_senden([self.spur])))]
        if a == "raster":
            s = self.schritt()
            z = s or self.vorgabe
            grau = "" if s else " ·"
            return [("Ton" + grau, self.noten_name(z[1]) + (" ~" if z[5] else ""), (z[1] + 24) / 60, lambda d: self.schritt_dreh(1, d), lambda: self.schritt_druck(1)),
                    ("Anschlag" + grau, f"{z[0]}" + (" !" if z[0] >= 110 else ""), z[0] / 127, lambda d: self.schritt_dreh(0, d), lambda: self.schritt_druck(0)),
                    ("Länge" + grau, f"{z[2]}" + (f" ×{z[4]}" if z[4] > 1 else ""), z[2] / 16, lambda d: self.schritt_dreh(2, d), lambda: self.schritt_druck(2)),
                    ("Chance" + grau, f"{z[3]} %", z[3] / 100, lambda d: self.schritt_dreh(3, d), lambda: self.schritt_druck(3))]
        if a == "klang":
            seiten = self.klang_seiten()
            return [self.r_spur(k) for k in seiten[self.kseite % len(seiten)][1]]
        if a == "mischer":
            return [self.r_spur("vol"), self.r_spur("pan"), self.r_spur("rev"), self.r_glob("vol")]
        if a == "muster" and self.mseite == 1:
            p, ak = self.projekt, self.projekt["akkorde"]
            i = max(0, min(7, self.akk_wahl))
            kn = (p.get("kette_n") or []) + [1] * 32
            kw = max(0, min(len(p["kette"]) - 1, self.ket_wahl)) if p["kette"] else -1
            return [(f"Akkord {i + 1}", M.akkord_name(p, i) + (f" {ak['stufen'][i]:+d}" if ak["stufen"][i] else ""), (ak["stufen"][i] + 12) / 24, self.akkord_dreh, lambda: self.akkord_dreh(0)),
                    ("Akkorde", "aus" if ak["n"] == 1 else str(ak["n"]), ak["n"] / 8, self.akkord_anzahl, lambda: self.akkord_anzahl(wert=1)),
                    ("je Akkord", dict(M.FOLGE_SCHRITTE)[ak["schritte"]], [8, 16, 32, 64].index(ak["schritte"]) / 3, self.akkord_dauer, None),
                    ("Wiederholen", "–" if kw < 0 else f"{M.MUSTER_NAMEN[p['kette'][kw]]} ×{kn[kw]}", 0 if kw < 0 else kn[kw] / 16, self.kette_wdh, None)]
        if a == "muster" and self.mseite == 3:
            return [self.r_glob("fx2_rate", None, 2), self.r_glob("fx2_tiefe", None, 2), self.r_glob("fx2_mix", None, 2), self.r_glob("rev_size", None, 2)]
        if a == "muster":
            return [self.r_glob("bpm", self.tippen), self.r_glob("filter", self.filter_mitte, 2),
                    self._regler_aus_fach("m", "echo"), self._regler_aus_fach("m", "duenn")]
        return [self.r_glob("filter", lambda: self.glob_aendern("filter", wert=0.5), 2), self._regler_aus_fach("m", "echo"),
                self._regler_aus_fach("m", "hall"), self._regler_aus_fach("m", "duenn")]

    # ------------------------------------------------------------------ Eingaben
    # ------------------------------------------------------------------ Ruhebild
    RUHE_STUFEN = [0, 20, 45, 90, 180]

    def ruhe_sek(self):
        """Nach so vielen Sekunden ohne Eingabe kommt das Ruhebild (0 = nie). Ohne Bildschirm (Tests) nur auf Wunsch."""
        if os.environ.get("SDL_VIDEODRIVER") == "dummy" and not os.environ.get("TM_RUHEBILD_TEST"):
            return 0
        try:
            return max(0, int(self.e.get("ruhebild", 45)))
        except (TypeError, ValueError):
            return 45

    def ruhe_text(self):
        sek = self.e.get("ruhebild", 45)
        return {0: "nie", 20: "20 s", 45: "45 s", 90: "1½ min", 180: "3 min"}.get(sek, f"{sek} s")

    def ruhe_dreh(self, d=1):
        st = self.RUHE_STUFEN
        jetzt_ = self.e.get("ruhebild", 45)
        i = st.index(jetzt_) if jetzt_ in st else 2
        self.e["ruhebild"] = st[(i + (1 if d >= 0 else -1)) % len(st)]
        json_speichern(EINST, self.e)

    def party_musik(self):
        """Ab 1.50: Wird das Ruhebild zur Party, sobald Musik läuft? (Menü → Anzeige → „Party im Ruhebild“, Standard an)
        So zeigt das Ruhebild auf einen Blick, ob gerade Musik läuft: ruhig = Stille, Party = Musik."""
        return bool(self.e.get("party_musik", True))

    def party_text(self):
        return "sobald Musik läuft" if self.party_musik() else "nie (nur ruhiges Bild)"

    def party_dreh(self, d=1):
        self.e["party_musik"] = not self.party_musik()
        json_speichern(EINST, self.e)

    def joint_dreh(self, d=1):
        self.e["gans_joint"] = not self.e.get("gans_joint", True)
        json_speichern(EINST, self.e)

    def ruhe_zeigen(self):
        """Menü „Ruhebild jetzt zeigen“ oder der Hotkey: das Ruhebild kommt, sobald nichts mehr gehalten wird
        (also nach dem Loslassen der Taste bzw. des Fingers) – läuft Musik, gleich als Party."""
        self.liste, self.hilfe = None, False
        self.ruhe_wunsch = time.monotonic()

    def ruhe_wunsch_verwerfen(self):
        """Eine neue Eingabe nach „Ruhebild jetzt zeigen“ heißt: doch nicht. Sonst kam das Ruhebild bis zu 6 s später trotzdem
        und schloss dabei das eben mit MENU geöffnete Menü wieder (Zufallstest, 1.74). Gerufen vor der Tastenlogik – die
        Taste, die den Wunsch auslöst (Menüzeile per SEL, F-Taste beim Loslassen), setzt ihn erst danach."""
        self.ruhe_wunsch = 0.0

    def ruhe_party(self, jetzt):
        """Soll das Ruhebild gerade Party machen? Ab 1.50 einfach: sobald Musik läuft (ohne Musik das ruhige Bild).
        Kurze Lücken – Würfeln, eine Variation laden, Play wartet auf den Takt – beenden die Party nicht (PARTY_LUECKE)."""
        if not self.party_musik():
            return False
        if self.spielt():
            self.ruhe_spielte = jetzt
            return True
        if getattr(self, "ruhe_gestoppt", False):                  # mit STOP angehalten: gleich ruhig werden
            return False
        return jetzt - getattr(self, "ruhe_spielte", -99.0) < 2.5

    def ruhe_party_an(self):
        return bool(self.ruhe_an and self.ruhebild is not None and self.ruhebild.party())

    def ruhe_pruefen(self, jetzt):
        """Aus dem Hauptschleifen-Takt: Ruhebild ein (nach der eingestellten Zeit ohne Eingabe) oder aus (es kam eine Eingabe)."""
        if self.ruhe_an:
            if self.eingabe_zeit > self.ruhe_seit or self.update_bild() is not None:
                self.ruhe_wecken()
                return
            self.ruhebild.joint = bool(self.e.get("gans_joint", True))
            self.ruhebild.party_soll = self.ruhe_party(jetzt)
            return
        wunsch = self.ruhe_wunsch and jetzt - self.ruhe_wunsch < 6.0
        if not wunsch:
            self.ruhe_wunsch = 0.0
        sek = self.ruhe_sek()
        if not wunsch and (not sek or jetzt - self.eingabe_zeit < sek):
            return
        if self.update_bild() is not None:
            return
        if not self.ton.bereit or self.werk[0] < 1.0:             # Aufbau-Anzeigen bleiben sichtbar
            return
        if any(self.gedrueckt.values()) or self.halt or self.f_haelt or self.zonen.aktiv is not None or self.ruhe_finger:
            return                                                  # es wird gerade etwas gehalten: nie dazwischen
        if self.ruhebild is None:
            if VORLADEN_LAEUFT.is_set() and not modul_fertig("ruhebild"):  # noch nicht von der Karte geladen: nicht hier warten
                return                                              # (04.12.: Karte 27 s langsam → Oberfläche hing)
            import ruhebild
            self.ruhebild = ruhebild.Ruhebild()
        self.ruhe_wunsch = 0.0
        self.liste, self.hilfe = (None, False) if wunsch else (self.liste, self.hilfe)
        self.ruhe_an, self.ruhe_seit = True, max(jetzt, self.eingabe_zeit)
        self.ruhebild.joint = bool(self.e.get("gans_joint", True))
        self.ruhebild.party_soll = self.ruhe_party(jetzt)

    def ruhe_knopf(self, pos):
        """Ein Tipp ins Ruhebild: auf Würfel, Play oder Stop tut er das, ohne das Ruhebild zu beenden (→ True).
        Jeder andere Tipp weckt wie bisher (→ False)."""
        try:
            import ansichten
            name = next((n for n, r in ansichten.ruhe_flaechen(self).items() if r.collidepoint(pos)), None)
        except Exception:
            return False
        if name is None:
            return False
        jetzt = time.monotonic()
        if name == "wuerfel":
            if jetzt - getattr(self, "ruhe_wurf_zeit", -9) >= 1.0:   # schneller Doppeltipp würfelt nicht zweimal
                self.ruhe_wurf_zeit = jetzt
                self.wuerfeln(self.stil())
        elif name == "play":
            if not self.spielt():
                self.play(True)
        elif name == "stop":
            if self.spielt():
                self.panik()
        self.eingabe_zeit = self.ruhe_seit = time.monotonic()     # das Ruhebild bleibt (es zählt nicht als „Eingabe“)
        return True

    def ruhe_wecken(self):
        """Die erste Eingabe holt nur das Pult zurück und löst nichts aus (auch nicht aus der Party). Die Musik läuft weiter."""
        self.ruhe_an = False
        self.ruhe_wunsch = 0.0
        if self.ruhebild is not None:                              # beim nächsten Mal beginnt es wieder ruhig
            self.ruhebild.party_soll, self.ruhebild.party_f = False, 0.0
        self.eingabe_zeit = time.monotonic()

    def taste(self, name, an):
        """Zynthian-Taste (oder ihr Ersatz auf der Tastatur) – die ganze Logik steht in steuerung.py"""
        if name in self.ruhe_schluck or (name == "BACK_LANG" and "BACK" in self.ruhe_schluck):
            if not an and name != "BACK_LANG":                    # das Loslassen der Weck-Taste gehört noch zum Wecken
                self.ruhe_schluck.discard(name)
            self.eingabe_zeit = time.monotonic()
            return
        if self.ruhe_an:
            self.ruhe_wecken()
            if an:
                self.ruhe_schluck.add(name)
            return
        self.eingabe_zeit = time.monotonic()
        if an:
            self.ruhe_wunsch_verwerfen()
        if an and self.e.get("druck_echo", True):              # kurz und leise zeigen, was diese Taste hier gerade tut
            try:
                if name.startswith("DREH"):
                    self.regler_puls[int(name[4]) - 1] = time.monotonic()
                elif not ST.menue_gehoert(self, name):          # im Menü: das Echo der Tasten, die wie auf der Seite wirken
                    text, farbe = ST.karte(self)[1].get(name, ("", ST.AUS))
                    if text and farbe != ST.AUS:
                        self.echo = (text, farbe, time.monotonic())
            except Exception:
                pass
        if an and self.ms.an():                                # Probe läuft: die Taste als kurze Zeile (was sie hier gerade tut)
            try:
                was = "" if name.startswith("DREH") else ST.karte(self)[1].get(name, ("", None))[0]
            except Exception:
                was = ""
            self.ms.taste(name, was)
        ST.taste(self, name, an)

    def metronom(self):
        self.e["metronom"] = not self.e["metronom"]
        self.einst_senden()
        self.melde("Metronom an" if self.e["metronom"] else "Metronom aus", 1.5)

    def panik(self):
        jetzt_ = time.monotonic()
        if not self.spielt() and jetzt_ - getattr(self, "stop_zeit", 0.0) < 1.5 and (getattr(self, "kette_halt", None) or self.var_start is not None):
            self.kette_halt = None                              # zweimal STOP: das Lied fängt beim nächsten Play wieder vorn an
            self.var_start = None                               # (auch eine von Hand gewählte Variation zählt dann nicht mehr)
            self.melde("Lied wieder auf Anfang", 1.5)
        self.stop_zeit = jetzt_
        self.play(False)
        for t in range(M.NT):
            self.ton.cmd(c="los", t=t)
        self.ton.cmd(c="pad_stop")
        self.alles_loslassen()

    # ---- Pads: acht Klänge zum Abfeuern (Live-Seite und REC halten + Nummern-Taste) ----
    def pad_bank_namen(self):
        """mitgelieferte Bänke, dahinter die eigenen Mikro-Aufnahmen (● …) in der Reihenfolge, in der sie entstanden sind"""
        if getattr(self, "_mikro_baenke", None) is None:
            self._mikro_baenke = [n for n, _ in mikro.baenke(DATEN)]
        vorn = pads.favoriten_baenke(len(self.favoriten_jetzt())) + ([pads.LIEBLINGE] if self.lieblinge_jetzt() else [])
        return vorn + pads.BANK_NAMEN + self._mikro_baenke

    # ---- Pad-Bewertungen: zählen, Pluspunkte, „eher nicht“, ausblenden (Pad 2 s halten) ----
    def bew(self):
        if getattr(self, "_bew", None) is None:
            self._bew = lieblinge.laden(DATEN)
            self._bew_stand, self._bew_gesichert = 0, time.monotonic()
        return self._bew

    def lieblinge_jetzt(self):
        """die Kennungen der Lieblinge-Bank – höchstens alle 5 s neu ausgerechnet (die Bank-Leiste fragt jedes Bild)"""
        auf_lieb = self.e.get("pad_bank") == pads.LIEBLINGE          # solange man auf der Bank spielt, rutscht nichts herum
        schl = (getattr(self, "_bew_stand", 0), 0 if auf_lieb else int(time.monotonic() // 5))
        if getattr(self, "_lieb", (None,))[0] != schl:
            self._lieb = (schl, lieblinge.lieblinge(self.bew()))
        return self._lieb[1]

    def favoriten_jetzt(self):
        """die Kennungen der Favoriten (Bank „♥ Favoriten“, je acht eine Bank) – neu gerechnet nur, wenn sich eine Bewertung ändert"""
        self.bew()
        if getattr(self, "_fav", (None,))[0] != self._bew_stand:
            nk = pads.nach_kennung()
            self._fav = (self._bew_stand, tuple(k for k in lieblinge.favoriten(self._bew) if k in nk))
        return self._fav[1]

    def _bew_geaendert(self, sofort=True):
        self._bew_stand = getattr(self, "_bew_stand", 0) + 1
        self.geschmack_geaendert = time.monotonic()             # geht zehn Minuten später mit den anderen Bewertungen ins Diagnose-Repository
        if sofort:
            lieblinge.speichern(DATEN, self._bew)
            self._bew_gesichert = time.monotonic()

    def pad_info(self, kennung):
        return lieblinge.info(self.bew(), kennung)

    def pad_halten(self, i, an, taste=None):
        """Pad gedrückt (Finger oder REC + Nummer): nach 2 s geht das Bewertungsfeld auf"""
        self._pad_halt = [i, time.monotonic(), False, taste] if an else None

    def pad_halten_pruefen(self):
        h = getattr(self, "_pad_halt", None)
        if h and h[3] and not self.gedrueckt.get(h[3]):         # Taste schon los (auch wenn REC zuerst losgelassen wurde)
            self._pad_halt = h = None
        if h and not h[2] and time.monotonic() - h[1] >= 2.0 and self.liste is None:
            h[2] = True
            self.pad_bewerten(h[0])

    def pad_bewerten(self, i):
        bel = self.pad_belegung()
        if not 0 <= i < len(bel) or not bel[i]["kennung"]:
            return
        pd = bel[i]
        k, name = pd["kennung"], pd["name"]
        e = lieblinge.info(self.bew(), k)

        def tun(was):
            if self.dauertest_sperrt("Bewerten"):
                return
            fav = None
            if was == "plus":
                lieblinge.plus(self._bew, k, name)
            elif was == "fav":
                fav = lieblinge.favorit(self._bew, k, name)
            elif was == "weg":
                lieblinge.weg(self._bew, k, name)
            else:
                lieblinge.neutral(self._bew, k)
            self._bew_geaendert()
            self.liste = None
            self.melde({"plus": f"„{name}“: Daumen hoch {'★' * int(lieblinge.info(self._bew, k).get('plus', 0))} – gemerkt",
                        "fav": f"„{name}“ ist Favorit – Bank „{pads.FAVORITEN}“" if fav else f"„{name}“ ist kein Favorit mehr",
                        "weg": f"„{name}“: Daumen runter – ausgeblendet · MENU → Pads → „Ausgeblendete Pads wieder zeigen“ holt es zurück",
                        "neutral": f"„{name}“: Bewertung zurückgesetzt"}[was], 2.5)
        plusse = int(e.get("plus", 0))
        z = [{"text": "+  Daumen hoch" + ("  " + "★" * plusse if plusse else ""), "ok": lambda: tun("plus"), "farbe": B.GRUEN},
             {"text": "♥  Favorit" + ("  ✓ (antippen = kein Favorit mehr)" if e.get("fav") else f"  → Bank „{pads.FAVORITEN}“"), "ok": lambda: tun("fav"), "farbe": B.GOLD2},
             {"text": "−  Daumen runter (ausblenden – ein anderes rückt nach)", "ok": lambda: tun("weg"), "farbe": B.ROT},
             {"text": "Bewertung zurücksetzen", "ok": lambda: tun("neutral")}]
        self.liste = B.Liste(self, f"Pad {i + 1} „{name}“ · {int(e.get('n', 0))}× gespielt", z, 0)

    def pad_ausgeblendet_liste(self):
        """ausgeblendete Pads – antippen = wieder zeigen"""
        d = self.bew()
        weg = sorted(lieblinge.weg_menge(d))

        def zurueck(k):
            lieblinge.zurueck(self._bew, k)
            self._bew_geaendert()
            self.pad_ausgeblendet_liste()
            self.melde("wieder da", 1.2)
        z = [{"text": lieblinge.info(d, k).get("name") or lieblinge.kurz(k), "wert": lambda k=k: lieblinge.kurz(k), "ok": lambda k=k: zurueck(k)} for k in weg]
        if not z:
            z = [{"text": "Nichts ausgeblendet", "ok": lambda: setattr(self, "liste", None)}]
        self.liste = B.Liste(self, "Ausgeblendete Pads · antippen = zurückholen", z, 0)

    def pad_bank_text(self):
        """„8/27 · Griechen“ – Nummer der Bank, wie viele es gibt, Name"""
        namen = self.pad_bank_namen()
        b = self.pad_bank()
        return f"{namen.index(b) + 1}/{len(namen)} · {b}" if b in namen else b

    def pad_bank(self):
        b = self.e.get("pad_bank", "Stimmen")
        return b if b in pads.BAENKE or b in self.pad_bank_namen() else "Stimmen"

    def pad_belegung(self):
        self.bew()
        schluessel = (self.pad_bank(), int(self.projekt.get("grundton", 0)) % 12, self.projekt.get("skala"), bool(self.e.get("pad_stimmen", True)),
                      getattr(self, "_mikro_stand", 0), self._bew_stand, self.lieblinge_jetzt() if self.pad_bank() == pads.LIEBLINGE else ())
        if getattr(self, "_pads", (None,))[0] != schluessel:
            if schluessel[0] in pads.BAENKE or pads.selbstfuellend(schluessel[0]):
                selbst = self.favoriten_jetzt() if pads.favoriten_seite(schluessel[0]) is not None else self.lieblinge_jetzt()
                bel = pads.belegung(*schluessel[:4], weg=lieblinge.weg_menge(self._bew), lieblinge=selbst)
            else:
                bel = mikro.belegung(DATEN, *schluessel[:4], sprache_weit=pads.SPRACHE_WEIT, pad_db=pads.PAD_DB)
            self._pads = (schluessel, bel)
        return self._pads[1]

    def _pad_pfad(self, pd):
        return pd.get("pfad") or klang.frei_pfad(pd["kennung"][5:])

    def _pad_laden(self, pd):
        """Klang des Pads in seinen Platz laden, wenn dort noch nicht genau dieser liegt (Mikro-Bänke teilen sich Plätze)"""
        geladen = self.__dict__.setdefault("pad_geladen", {})
        pfad = self._pad_pfad(pd)
        if geladen.get(pd["slot"]) != pfad:
            geladen[pd["slot"]] = pfad
            self.ton.cmd(c="sample", slot=pd["slot"], pfad=pfad)

    def pad_spielen(self, i):
        bel = self.pad_belegung()
        if not 0 <= i < len(bel) or not bel[i]["kennung"]:
            return
        pd = bel[i]
        self._pad_laden(pd)                                     # (ein Klang, der noch nicht im Speicher ist: erst laden, er kommt dann gleich)
        self.ton.cmd(c="pad", slot=pd["slot"], rate=pd["rate"], gain=pd["gain"] * self.pad_wert("pad_laut"),
                     radio=pd.get("radio", 1.0), q=1 if self.spielt() else 0)
        self.pad_blitz[i] = time.monotonic()
        lieblinge.gespielt(self.bew(), pd["kennung"], pd["name"])   # zählen – sagt mehr über den Geschmack als jede Beschreibung
        self.geschmack_geaendert = time.monotonic()
        if time.monotonic() - self._bew_gesichert > 60:
            lieblinge.speichern(DATEN, self._bew)
            self._bew_gesichert = time.monotonic()

    def pads_laden(self):
        for pd in self.pad_belegung():
            if pd["kennung"]:
                self._pad_laden(pd)

    PAD_VOREIN = {"pad_laut": 1.0, "pad_echo": 0.3, "pad_hall": 0.25}

    def pad_wert(self, key):
        """Pad-Pegel („pad_laut“, 1 = 100 %), Pad-Echo und Pad-Hall (0–1)"""
        try:
            return max(0.0, min(3.0 if key == "pad_laut" else 1.0, float(self.e.get(key, self.PAD_VOREIN[key]))))
        except (TypeError, ValueError):
            return self.PAD_VOREIN[key]

    def pad_dreh(self, key, d, rund=False):
        st = pads.PEGEL_STUFEN if key == "pad_laut" else pads.SEND_STUFEN
        i = min(range(len(st)), key=lambda j: abs(st[j] - self.pad_wert(key))) + (1 if d > 0 else -1)
        self.e[key] = st[i % len(st) if rund else max(0, min(len(st) - 1, i))]
        json_speichern(EINST, self.e)
        self.pad_send()

    def pad_send(self):
        self.ton.cmd(c="pad_send", echo=self.pad_wert("pad_echo"), hall=self.pad_wert("pad_hall"))
        self.ton.cmd(c="pad_fx", art=self.stimm_fx(), st=self.stimm_fx_st())

    # ---- Stimm-Effekte: wirken nur auf die Pads (REC halten + Regler 1 = welcher, Regler 2 = wie stark) ----
    STIMM_FX = ["aus", "Radio", "Rückwärts", "Tief (Dämon)", "Hoch (Kind)", "Stotter", "Einfrieren", "Chor", "Wortsalat"]
    STIMM_FX_FARBE = [B.TX2, B.ORANGE, B.ROSA, B.ROT, B.GELB, B.ROSA, B.GOLD2, B.VIOLETT, B.GRUEN]

    def stimm_fx_liste(self):
        """FX-Knopf gehalten: welcher Effekt (antippen = dieser, an) und wie stark (drehen)"""
        z = [{"kopf": True, "text": "Effekt – antippen schaltet ihn an"}]
        for k in range(1, len(self.STIMM_FX)):
            z.append({"text": self.STIMM_FX[k], "wert": (lambda k=k: "● an" if self.stimm_fx() == k else ("zuletzt" if self.stimm_fx(zuletzt=True) == k and not self.stimm_fx() else "")),
                      "ok": lambda k=k: self.stimm_fx_setzen(k)})
        z.append({"kopf": True, "text": "Stärke"})
        z.append({"text": "Stärke (drehen)", "wert": lambda: f"{self.stimm_fx_st() * 100:.0f} %", "dreh": lambda d: self.stimm_fx_st_dreh(d),
                  "ok": lambda: self.stimm_fx_st_dreh(wert=0.5)})
        z.append({"text": "Effekt aus", "wert": lambda: "" if self.stimm_fx() else "● aus", "ok": lambda: self.stimm_fx_setzen(0)})
        self.liste = B.Liste(self, "Stimm-Effekt auf den Pads", z)

    def stimm_fx(self, zuletzt=False):
        if zuletzt:
            try:
                return max(1, min(len(self.STIMM_FX) - 1, int(self.e.get("stimm_fx", 0) or self.e.get("stimm_fx_zuletzt", 1) or 1)))
            except (TypeError, ValueError):
                return 1
        try:
            return max(0, min(len(self.STIMM_FX) - 1, int(self.e.get("stimm_fx", 0))))
        except (TypeError, ValueError):
            return 0

    def stimm_fx_st(self):
        try:
            return max(0.0, min(1.0, float(self.e.get("stimm_fx_st", 0.5))))
        except (TypeError, ValueError):
            return 0.5

    def stimm_fx_name(self, kurz=False, zuletzt=False):
        n = self.STIMM_FX[self.stimm_fx(zuletzt=zuletzt)]
        return n.split(" (")[0] if kurz else n

    def stimm_fx_dreh(self, d, rund=True):
        n = len(self.STIMM_FX)
        w = self.stimm_fx() + (1 if d > 0 else -1)
        self.e["stimm_fx"] = w % n if rund else max(0, min(n - 1, w))
        json_speichern(EINST, self.e)
        self.pad_send()
        self.melde(f"Stimm-Effekt: {self.stimm_fx_name()}", 1.2)

    def stimm_fx_setzen(self, art):
        if self.stimm_fx():
            self.e["stimm_fx_zuletzt"] = self.stimm_fx()
        self.e["stimm_fx"] = max(0, min(len(self.STIMM_FX) - 1, int(art)))
        json_speichern(EINST, self.e)
        self.pad_send()
        self.melde(f"Stimm-Effekt: {self.stimm_fx_name()}", 1.2)

    def stimm_fx_st_dreh(self, d=0, wert=None):
        v = wert if wert is not None else round(self.stimm_fx_st() + (0.05 if d > 0 else -0.05), 2)
        self.e["stimm_fx_st"] = max(0.0, min(1.0, v))
        json_speichern(EINST, self.e)
        self.pad_send()
        self.melde(f"Stimm-Effekt-Stärke: {self.stimm_fx_st() * 100:.0f} %", 1.0)

    def stimm_fx_regler(self):
        """die vier Regler, solange REC gehalten wird"""
        fx, st = self.stimm_fx(), self.stimm_fx_st()
        return [("Stimm-Effekt", self.stimm_fx_name(True), fx / (len(self.STIMM_FX) - 1), self.stimm_fx_dreh, self._stimm_fx_aus),
                ("Effekt-Stärke", f"{st * 100:.0f} %", st, lambda d: self.stimm_fx_st_dreh(d), lambda: self.stimm_fx_st_dreh(wert=0.5)),
                ("Pad-Bank", self.pad_bank(), (self.pad_bank_namen().index(self.pad_bank()) if self.pad_bank() in self.pad_bank_namen() else 0) / max(1, len(self.pad_bank_namen()) - 1),
                 lambda d: self.pad_bank_weiter(1 if d > 0 else -1), self.pad_bank_liste),
                ("Pad-Pegel", f"{self.pad_wert('pad_laut') * 100:.0f} %", self.pad_wert("pad_laut") / 3, lambda d: self.pad_dreh("pad_laut", d), None)]

    def _stimm_fx_aus(self):
        """Regler 1 drücken: Effekt aus – nochmal drücken: der letzte wieder an"""
        if self.stimm_fx():
            self.e["stimm_fx_zuletzt"] = self.stimm_fx()
            self.e["stimm_fx"] = 0
        else:
            self.e["stimm_fx"] = int(self.e.get("stimm_fx_zuletzt", 1) or 1)
        json_speichern(EINST, self.e)
        self.pad_send()
        self.melde(f"Stimm-Effekt: {self.stimm_fx_name()}", 1.2)

    # ---- USB-Mikros: die Ton-Maschine erkennt sie selbst (usbmikro.py); hier nur Anzeige und Einstellungen ----
    def usb_senden(self):
        e = self.e
        self.ton.cmd(c="usbmikro", an=bool(e.get("usb_an", True)), aus=list(e.get("usb_aus", [])), pegel=int(e.get("usb_pegel", 80)),
                     nur=bool(e.get("usb_nur", False)))

    def usb_neu_pruefen(self):
        """Ist gerade ein USB-Mikro bereit geworden und der Eingang zugedreht: aufdrehen – sonst hört man nichts"""
        laeuft = {g["id"] for g in self.geraete.get("usbmikro", []) if g.get("status") == "läuft"}
        neu = laeuft - getattr(self, "_usb_lief", set())
        self._usb_lief = laeuft
        if neu and self.projekt["g"].get("in_gain", 0) < 0.05:
            eingang.schalten(self, True, grundwert=True, pruefen=False, melden=False)   # USB-Mikro: die Soundkarte ist nicht im Spiel
            self.melde("USB-Mikro liegt auf dem Eingang – Eingang aufgedreht (MENU → Eingang (Handpan))", 5)

    def usb_menue(self, e, janein, schalter):
        z = [{"kopf": True, "text": "USB-Mikro (einstecken genügt)"}]
        geraete_ = self.geraete.get("usbmikro", [])
        for g in geraete_:
            def wechseln(d=0, kid=g["id"]):
                aus = set(e.get("usb_aus", []))
                aus ^= {kid}
                e["usb_aus"] = sorted(aus)
                json_speichern(EINST, e)
                self.usb_senden()
            zeichen = {"läuft": "●", "startet": "…", "geht nicht": "✗", "fehlt": "✗", "aus": "○"}.get(g.get("status"), "…")
            z.append({"text": f"{zeichen} {g['name']}", "wert": lambda g=g: ("aus" if not g.get("an", True) else (g.get("text") or g.get("status", ""))),
                      "dreh": wechseln})
        if not geraete_:
            z.append({"text": "Kein USB-Mikro eingesteckt", "farbe": B.TX2})
        z += [{"text": "USB-Mikro allein (Eingang des Zynthian abhängen)", "wert": janein("usb_nur"), "dreh": schalter("usb_nur")},
              {"text": "Aufnahme-Pegel am USB-Mikro", "wert": lambda: f"{int(e.get('usb_pegel', 80))} %",
               "dreh": lambda d: (e.__setitem__("usb_pegel", max(10, min(100, int(e.get("usb_pegel", 80)) + (10 if d > 0 else -10)))),
                                  json_speichern(EINST, e), self.usb_senden())},
              {"text": "USB-Mikros erkennen", "wert": janein("usb_an"), "dreh": schalter("usb_an")}]
        if any(g.get("status") == "fehlt" for g in geraete_):
            z.append({"text": "USB-Mikro: Hilfsprogramm laden (Internet nötig)", "ok": self.usb_paket_laden, "farbe": B.GOLD})
        return z

    def usb_paket_laden(self):
        if self.dauertest_sperrt("Paket laden"):
            return
        try:
            subprocess.Popen(["systemd-run", "--no-block", "--collect", "/usr/local/bin/tekk-maschine", "usb-paket"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            self.melde("Hilfsprogramm für USB-Mikros wird geladen – in einer Minute einfach neu einstecken", 6)
        except OSError as e:
            self.melde(f"Geht nicht: {e}", 5)

    # ---- Mikro-Aufnahme auf die Pads (REC halten + PLAY, oder „● Aufnehmen“ auf der Bühne) ----
    mikro_an = False
    mikro_seit = 0.0

    def mikro_umschalten(self):
        if not self.mikro_an and self.dauertest_sperrt("Mikro-Aufnahme"):
            return
        self.mikro_an = not self.mikro_an
        quelle = self.aufnahme_quelle()
        self.ton.cmd(c="mikro", an=self.mikro_an, quelle=quelle)
        if self.mikro_an:
            self.mikro_seit = time.monotonic()
            self.melde("● Aufnahme läuft – " + ("vom Gesamt-Ausgang" if quelle == "ausgang" else "sprich oder sing ins Mikro") +
                       " · nochmal = fertig (höchstens 60 s)", 4)
        else:
            self.melde("Aufnahme fertig – " + ("gleich kommt der Schnitt …" if self.mikro_art() == "schneiden" else "wird zerteilt …"), 3)

    def aufnahme_quelle(self):
        return "ausgang" if self.e.get("aufnahme_quelle") == "ausgang" else "mikro"

    def mikro_art(self):
        a = self.e.get("mikro_art", "zerteilt")
        return a if a in mikro.ARTEN else "zerteilt"

    def mikro_fertig(self, pfad):
        """Meldung „M <pfad>“ vom Ton-Prozess: zuschneiden, zerteilen, als Bank ablegen – im Hintergrund"""
        self.mikro_an = False

        def lauf():
            x = None
            try:
                x = klang.wav_lesen(pfad, klang.RATE, max_sek=61)
                os.replace(pfad, mikro.letzte_pfad(DATEN))          # bleibt liegen: „Letzte Aufnahme schneiden“ (ersetzt die vorige)
            except Exception as e:
                self.melde(f"Aufnahme ging schief: {e}", 6)
                try:
                    os.remove(pfad)
                except OSError:
                    pass
                return
            if self.mikro_art() == "schneiden":
                return self._schnitt_bauen(x)
            try:
                bank, n = mikro.ablegen(DATEN, x, self.mikro_art())
            except Exception as e:
                bank, n = None, 0
                self.melde(f"Aufnahme ging schief: {e}", 6)
            if not bank:
                self.melde("Nichts zu hören – hängt das Mikro am Eingang? (Menü → Eingang)", 6)
                return
            self._mikro_baenke = None
            self._mikro_stand = getattr(self, "_mikro_stand", 0) + 1
            self.e["pad_bank"] = bank
            json_speichern(EINST, self.e)
            self.mikro_neu = True                           # die Oberfläche lädt die Klänge im nächsten Bild (aus ihrem eigenen Faden)
            self.melde(f"Neue Bank {bank}: {n} Pad{'s' if n != 1 else ''}" if self.mikro_art() == "zerteilt"
                       else f"Aufnahme liegt in {bank}", 5)
        threading.Thread(target=lauf, daemon=True).start()

    # ---- Mikro-Gain, Pegel, Autotune (ab 1.08) ----
    pegel_spitze = 0.0                                      # Spitze am Eingang nach dem Gain (0–1), fällt langsam ab
    pegel_zu_laut = 0.0                                     # Uhrzeit: zuletzt übersteuert
    pegel_gewarnt = 0.0

    def pegel_lesen(self, jetzt):
        """je Bild: Spitze nach dem Mikro-Gain (Zustand 41) – Anzeige und Übersteuerungs-Warnung (höchstens alle 8 s)"""
        z = self.z
        sp = float(z[41]) if z is not None and len(z) > 41 else 0.0
        self.pegel_spitze = max(sp, self.pegel_spitze * 0.85)
        if sp >= 0.98:
            self.pegel_zu_laut = jetzt
            if jetzt - self.pegel_gewarnt > 8.0 and self.projekt["g"].get("in_gain", 0) > 0.001:
                self.pegel_gewarnt = jetzt
                db = gain_db(self.e.get("mikro_gain_db", 0))
                self.melde("Mikro übersteuert – " + (f"Mikro-Gain runter (jetzt {db:+d} dB, MENU → Eingang)" if db > 0
                                                       else "schon vor dem Zynthian zu laut: am Mischer/Interface oder Mikro leiser"), 4)

    def gain_text(self):
        db = gain_db(self.e.get("mikro_gain_db", 0))
        return ("0 dB (unverändert)" if db == 0 else f"{db:+d} dB") + (" · übersteuert!" if time.monotonic() - self.pegel_zu_laut < 2.0 else "")

    def gain_dreh(self, d=1):
        e = self.e
        e["mikro_gain_db"] = gain_db(gain_db(e.get("mikro_gain_db", 0)) + (1 if d > 0 else -1) * max(1, min(3, abs(int(d)))))
        json_speichern(EINST, e)
        self.ton.cmd(c="g", k="in_vor", v=gain_faktor(e["mikro_gain_db"]))

    def pegel_malen(self, s, r, aktiv):
        """Pegelbalken: grün bis −12 dBFS, gelb bis −3, rot darüber; rot blinkend „übersteuert“"""
        B.text(s, "Pegel am Eingang (nach dem Gain)", 16, (r.x + B.S(14), r.centery), B.CHAMP, "links", max_b=r.w * 0.45)
        db = pegel_db(self.pegel_spitze)
        balken = pygame.Rect(r.right - B.S(260), r.centery - B.S(7), B.S(170), B.S(14))
        B.kasten(s, B.BG, balken, 4)
        anteil = (db + 60.0) / 60.0
        if anteil > 0:
            w = int(balken.w * min(1.0, anteil))
            farbe = B.ROT if db > -3 else (B.GELB if db > -12 else B.GRUEN)
            B.kasten(s, farbe, pygame.Rect(balken.x, balken.y, w, balken.h), 4)
        for marke in (-12, -3):
            x_ = balken.x + int(balken.w * (marke + 60) / 60)
            pygame.draw.line(s, B.LINIE, (x_, balken.y), (x_, balken.bottom))
        zu_laut = time.monotonic() - self.pegel_zu_laut < 2.0
        B.text(s, "übersteuert" if zu_laut else ("still" if db <= -59 else f"{db:.0f} dB"), 13, (r.right - B.S(14), r.centery),
               B.ROT if zu_laut else B.TX2, "rechts")

    def autotune_text(self):
        st = float(self.projekt["g"].get("in_tune", 0) or 0)
        if st <= 0.001:
            return "aus"
        return f"an · {st * 100:.0f} % " + ("(hart/Robot)" if st >= 0.95 else "(weich)" if st < 0.45 else "")

    def autotune_schalten(self, d=0):
        """an ⇄ aus; „an“ holt die zuletzt benutzte Stärke zurück (Stärke selbst: Zeile „Stimme stimmen“)"""
        g = self.projekt["g"]
        if float(g.get("in_tune", 0) or 0) > 0.001:
            self.e["in_tune_zuletzt"] = float(g["in_tune"])
            json_speichern(EINST, self.e)
            self.glob_aendern("in_tune", wert=0.0)
            self.melde("Autotune aus", 1.2)
        else:
            self.glob_aendern("in_tune", wert=max(0.05, min(1.0, float(self.e.get("in_tune_zuletzt", 0.6) or 0.6))))
            self.melde(f"Autotune an – {self.autotune_text()[5:]} · folgt Tonart und Leiter des Tracks", 2)

    autotune_halt = None

    def autotune_hart(self, an):
        """Hotkey „Autotune hart“: solange gehalten 100 % (Robot), loslassen = wie vorher"""
        g = self.projekt["g"]
        if an and self.autotune_halt is None:
            self.autotune_halt = float(g.get("in_tune", 0) or 0)
            self.ton.cmd(c="g", k="in_tune", v=1.0)
        elif not an and self.autotune_halt is not None:
            self.ton.cmd(c="g", k="in_tune", v=float(g.get("in_tune", self.autotune_halt) or 0))
            self.autotune_halt = None

    def mikro_halten(self, an):
        """Hotkey „Mikro aufnehmen“: halten = aufnehmen, loslassen = fertig"""
        if bool(an) != self.mikro_an:
            self.mikro_umschalten()

    # ---- Schnitt (ab 1.08): Aufnahme selbst zuschneiden, auf ein Pad einer eigenen Bank legen ----
    schnitt_neu = None

    def _schnitt_bauen(self, x):
        """im Hintergrund-Faden: das Fenster bauen (liest die Bänke); das nächste Bild zeigt es"""
        try:
            self.schnitt_neu = schnitt.Schnitt(self, x, DATEN)
        except Exception as e:
            self.melde(f"Schnitt geht nicht: {e}", 5)

    def letzte_schneiden(self):
        pfad = mikro.letzte_pfad(DATEN)
        self.liste = None

        def lauf():
            try:
                x = klang.wav_lesen(pfad, klang.RATE, max_sek=61)
            except Exception:
                return self.melde("Noch keine Aufnahme da – erst aufnehmen (● Aufnehmen oder REC halten + PLAY)", 4)
            self._schnitt_bauen(x)
        threading.Thread(target=lauf, daemon=True).start()
        self.melde("Schnitt wird geöffnet …", 1.5)

    def _eigene_neu(self, bank=None):
        """nach einer Änderung an den eigenen Bänken (aus einem Faden): Liste neu lesen, Klänge im nächsten Bild laden"""
        self._mikro_baenke = None
        self._mikro_stand = getattr(self, "_mikro_stand", 0) + 1
        if bank:
            self.e["pad_bank"] = bank
            json_speichern(EINST, self.e)
        self.mikro_neu = True

    def schnitt_speichern(self, x, von, bis, bank, pad):
        if self.dauertest_sperrt("Speichern"):
            return
        self.liste = None
        self.ton.cmd(c="pad_stop")

        def lauf():
            try:
                name, nr = mikro.schnitt_ablegen(DATEN, x, von, bis, bank, pad)
            except Exception as e:
                return self.melde(f"Speichern ging schief: {e}", 6)
            if not name:
                return self.melde("Zu kurz oder nichts zu hören – nichts gespeichert", 4)
            self._eigene_neu(name)
            self.melde(f"Liegt auf Pad {nr + 1} in {name}", 4)
        threading.Thread(target=lauf, daemon=True).start()
        self.melde("Wird auf das Pad gelegt …", 2)

    def schnitt_zerteilen(self, x):
        if self.dauertest_sperrt("Speichern"):
            return
        self.liste = None

        def lauf():
            try:
                bank, n = mikro.ablegen(DATEN, x, "zerteilt")
            except Exception as e:
                return self.melde(f"Zerteilen ging schief: {e}", 6)
            if not bank:
                return self.melde("Nichts zu hören – nichts gespeichert", 4)
            self._eigene_neu(bank)
            self.melde(f"Neue Bank {bank}: {n} Pad{'s' if n != 1 else ''}", 4)
        threading.Thread(target=lauf, daemon=True).start()

    def eigene_bank_neu(self):
        if self.dauertest_sperrt("Bank anlegen"):
            return

        def lauf():
            try:
                bank = mikro.neue_bank(DATEN)
            except OSError as e:
                return self.melde(f"Geht nicht: {e}", 5)
            self._eigene_neu(bank)
            self.melde(f"Neue leere Bank {bank} – Aufnahmen kommen im Schnitt darauf („In Bank“)", 5)
        threading.Thread(target=lauf, daemon=True).start()

    def eigene_bank_umbenennen(self):
        if self.dauertest_sperrt("Umbenennen"):
            return
        alt = self.pad_bank()

        def lauf():
            try:
                neu = mikro.umbenennen(DATEN, alt)
            except OSError as e:
                return self.melde(f"Geht nicht: {e}", 5)
            if not neu:
                return
            self._eigene_neu(neu)
            self.melde(f"{alt} heißt jetzt {neu}", 3)
        threading.Thread(target=lauf, daemon=True).start()

    loesch_frage = (None, 0.0)

    def eigene_bank_loeschen_tippen(self):
        """Löschen nur mit „Nochmal tippen“ (innerhalb von 4 s) – kein Rückfrage-Fenster"""
        bank = self.pad_bank()
        if self.loesch_frage[0] == bank and time.monotonic() - self.loesch_frage[1] < 4.0:
            self.loesch_frage = (None, 0.0)
            return self.mikro_bank_loeschen()
        self.loesch_frage = (bank, time.monotonic())
        self.melde(f"Nochmal tippen = {bank} in den Papierkorb", 4)

    def loesch_text(self):
        if self.loesch_frage[0] == self.pad_bank() and time.monotonic() - self.loesch_frage[1] < 4.0:
            return "nochmal tippen = löschen"
        return "→ Papierkorb"

    def mikro_bank_loeschen(self):
        if self.dauertest_sperrt("Löschen"):
            return
        bank = self.pad_bank()
        korb = mikro.loeschen(DATEN, bank)
        if not korb:
            return
        self.mikro_rueck = korb
        self._mikro_baenke = None
        self._mikro_stand = getattr(self, "_mikro_stand", 0) + 1
        self.e["pad_bank"] = "Stimmen"
        json_speichern(EINST, self.e)
        self.pads_laden()
        self.melde(f"{bank} liegt im Papierkorb – Menü → „Gelöschte Aufnahme-Bank zurückholen“", 5)

    def mikro_bank_zurueck(self):
        if mikro.zurueckholen(DATEN, getattr(self, "mikro_rueck", None)):
            self.mikro_rueck = None
            self._mikro_baenke = None
            self._mikro_stand = getattr(self, "_mikro_stand", 0) + 1
            self.e["pad_bank"] = self.pad_bank_namen()[-1] if self.pad_bank_namen()[-1:] else "Stimmen"
            json_speichern(EINST, self.e)
            self.pads_laden()
            self.melde("Aufnahme-Bank ist zurück", 3)

    def pad_pegel_weiter(self):
        self.pad_dreh("pad_laut", 1, rund=True)

    def buehne_zeigen(self):
        self.ansicht, self.mseite = "muster", 4
        self.pads_laden()

    # ---- Bank-Reiter (Bühnen-Layouts A und B): Kategorien wie Griechen, Nietzsche, Trash … ----
    def pad_kategorien(self):
        """→ [(Name, [Bänke])] – nur Kategorien, die es gibt; eigene Mikro-Bänke als „● Eigene“ hinten"""
        namen = self.pad_bank_namen()
        erg = [(pads.FAVORITEN, [b for b in namen if pads.favoriten_seite(b) is not None]), (pads.LIEBLINGE, [b for b in namen if b == pads.LIEBLINGE])] + [(k, [b for b in namen if pads.kategorie(b) == k]) for k, _ in pads.KATEGORIEN]
        erg.append((pads.EIGENE, [b for b in namen if pads.kategorie(b) == pads.EIGENE]))
        return [(k, bs) for k, bs in erg if bs]

    def pad_kategorie_tipp(self, kat):
        """Reiter antippen: in eine andere Kategorie = dort, wo man zuletzt war; in der eigenen = nächste Bank darin"""
        baenke = dict(self.pad_kategorien()).get(kat) or []
        if not baenke:
            return
        b = self.pad_bank()
        zuletzt = self.e.setdefault("pad_kat_zuletzt", {})
        if pads.kategorie(b) == kat:
            ziel = baenke[(baenke.index(b) + 1) % len(baenke)] if b in baenke else baenke[0]
        else:
            ziel = zuletzt.get(kat) if zuletzt.get(kat) in baenke else baenke[0]
        zuletzt[kat] = ziel
        self.e["pad_bank"] = ziel
        json_speichern(EINST, self.e)
        self.pads_laden()
        self.melde("Pad-Bank " + self.pad_bank_text(), 1.2)

    def pad_welle(self, pd, n=24):
        """grobes Wellenbild eines Pads (n Balken 0–1), einmal gelesen und gemerkt. Gelesen wird im Hintergrund
        (eine WAV von der Karte kann dauern) – bis dahin: leer, das Bild zeichnet es im nächsten Takt."""
        cache = self.__dict__.setdefault("_wellen", {})
        pfad = self._pad_pfad(pd) if pd.get("kennung") else None
        if not pfad:
            return [], 0.0
        if pfad not in cache:
            cache[pfad] = ([], 0.0)

            def lesen():
                try:
                    import wave
                    with wave.open(pfad) as w:
                        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
                        if w.getnchannels() > 1:
                            x = x.reshape(-1, w.getnchannels()).mean(axis=1)
                        dauer = len(x) / float(w.getframerate())
                    teile = np.array_split(np.abs(x), n) if len(x) >= n else [np.zeros(1)] * n
                    sp = np.array([float(t.max()) if len(t) else 0.0 for t in teile])
                    cache[pfad] = ([float(v) for v in sp / max(1.0, sp.max())], dauer)
                except Exception:
                    cache[pfad] = ([], 0.0)
            if os.environ.get("TM_WELLE_SOFORT"):                   # Tests: gleich lesen
                lesen()
            else:
                threading.Thread(target=lesen, daemon=True, name="tm-welle").start()
            if len(cache) > 400:
                cache.pop(next(iter(cache)))
        return cache.get(pfad, ([], 0.0))

    def pad_fortschritt(self, i, pd):
        """wie weit der Satz auf Pad i schon gespielt ist (0–1) – oder None, wenn er nicht (mehr) klingt"""
        t0 = self.pad_blitz.get(i)
        if t0 is None:
            return None
        _, dauer = self.pad_welle(pd)
        if dauer <= 0:
            return None
        fx = self.stimm_fx()
        if fx == 6:                                             # eingefroren: bleibt stehen
            return 1.0 if time.monotonic() - t0 < 60 else None
        tempo = float(pd.get("rate", 1.0)) * ({3: 0.6, 4: 1.6}.get(fx, 1.0))
        a = (time.monotonic() - t0) * tempo / dauer
        return a if 0 <= a < 1.0 else None

    BUEHNEN_LAYOUTS = [("klassisch", "Standard (mit FX-Knopf)"), ("pads", "B · Pads mit Wellen und Stimm-Effekten"), ("regal", "A · Bank-Regal"),
                       ("lied", "C · Lied im Blick")]

    def buehnen_layout(self):
        w = self.e.get("buehne_layout", "klassisch")
        return w if w in dict(self.BUEHNEN_LAYOUTS) else "klassisch"

    def buehnen_layout_dreh(self, d=1):
        k = [a for a, _ in self.BUEHNEN_LAYOUTS]
        self.e["buehne_layout"] = k[(k.index(self.buehnen_layout()) + (1 if d > 0 else -1)) % len(k)]
        json_speichern(EINST, self.e)
        self.melde("Bühne: " + dict(self.BUEHNEN_LAYOUTS)[self.buehnen_layout()], 1.5)

    def pad_kategorie_liste(self):
        """Bank-Menü: die Überbegriffe (Griechen, Nietzsche, Feminismus …) – antippen = gleich in die erste Bank davon
        (weiterschalten mit ◂ ▸ über den Pads); „Alle Gruppen“ zeigt die Bänke einzeln"""
        kats = self.pad_kategorien()
        hier = pads.kategorie(self.pad_bank())
        z = [{"text": f"{k} · {len(bs)}", "ok": lambda bs=bs: self._pad_bank_nehmen(bs[0]), **({"farbe": B.GOLD2} if k == hier else {})}
             for k, bs in kats if bs]
        z.append({"text": "Alle Gruppen auf einer Seite", "ok": lambda: self.pad_bank_liste()})
        self.liste = B.Liste(self, "Pad-Bank wählen · Überbegriff", z, next((i for i, (k, _) in enumerate(kats) if k == hier), 0), spalten=2)

    def _pad_bank_nehmen(self, b):
        self.e["pad_bank"] = b
        json_speichern(EINST, self.e)
        self.pads_laden()
        self.liste = None
        self.melde("Pad-Bank " + self.pad_bank_text(), 1.2)

    def pad_bank_liste(self, kat=None):
        """Pad-Bänke wählen, entschlackt: je Gruppe (Griechen, Nietzsche, Carroll …) nur eine Zeile. Antippen: hat die Gruppe nur eine
        Bank, wird sie geladen – sonst gehen ihre Bänke auf (Griechen 1 … Griechen 7)."""
        alle = self.pad_bank_namen()
        namen = (dict(self.pad_kategorien()).get(kat) or alle) if kat else alle
        gruppen = {}
        for b in namen:
            gruppen.setdefault(pads.gruppe(b), []).append(b)
        jetzt = self.pad_bank()
        z = [{"text": g, "ok": (lambda bs=bs: self._pad_bank_nehmen(bs[0])) if len(bs) == 1 else (lambda g=g, bs=bs: self.pad_gruppe_liste(g, bs, kat)),
              "wert": (lambda bs=bs: f"{bs.index(jetzt) + 1}/{len(bs)} ▸" if jetzt in bs else f"{len(bs)} ▸") if len(bs) > 1 else None,
              **({"farbe": B.GOLD2} if jetzt in bs else {})} for g, bs in gruppen.items()]
        for zz in z:
            if zz["wert"] is None:
                del zz["wert"]
        titel = "Pad-Bank wählen" + (f" · {kat}" if kat else "")
        sel = next((i for i, bs in enumerate(gruppen.values()) if jetzt in bs), 0)
        self.liste = B.Liste(self, titel, z, sel, spalten=2 if len(z) > 6 else 1)

    def pad_gruppe_liste(self, g, bs, kat=None):
        """die Bänke einer Gruppe (Griechen 1 … Griechen 7) – antippen = laden"""
        z = [{"text": b, "ok": lambda b=b: self._pad_bank_nehmen(b), **({"farbe": B.GOLD2} if b == self.pad_bank() else {})} for b in bs]
        self.liste = B.Liste(self, f"Pad-Bank wählen · {g}", z, bs.index(self.pad_bank()) if self.pad_bank() in bs else 0, spalten=2 if len(z) > 6 else 1)

    def pad_bank_weiter(self, d=1):
        namen = self.pad_bank_namen()
        self.e["pad_bank"] = namen[(namen.index(self.pad_bank()) + d) % len(namen)]
        json_speichern(EINST, self.e)
        self.pads_laden()
        self.melde("Pad-Bank " + self.pad_bank_text(), 1.2)

    def alles_loslassen(self):
        """Jeden gehaltenen Effekt beenden (Aufbau, Break, Stotter, Echo-/Hall-Wurf, Tauchen, Springen, Ausdünnen) – nichts bleibt hängen."""
        self.f_haelt.clear()
        self.alt_fx.clear()
        self.muster_fx.clear()
        self.live_touch.clear()
        for k in list(self.live):
            self.live[k] = False
        self.duenn = 0
        self.regler_fx_an = False
        self.echo_wurf(False)
        self.hall_wurf(False)
        self.tauchen(False)
        for k in list(self.halte_an):
            self.halte_effekt(k, False)
        if self.sprung:
            self.springen(False)
        if self.ueb:
            self.ueb = None
        wechsel.live_zurueck(self)
        self.ton.cmd(c="g", k="fill", v=0)

    def stotter_weiter(self):
        self.e["stotter"] = (self.e["stotter"] + 1) % len(M.STOTTER)
        self.melde("Stotter " + M.STOTTER[self.e["stotter"]][1], 1.5)

    kette_haelt = False                                     # „Kette hält“ (ab 1.37): die laufende Variation wiederholt sich, die Kette wartet

    def kette_halten(self, an=None):
        """Kette hält ⇄ läuft (ZS3 + PLAY, Knopf im Spielen-Fenster). Hält sie, wiederholt sich die laufende Variation; eine
        andere antippen wechselt wie immer im Takt dorthin und bleibt dort. Nochmal = die Kette läuft von dieser Stelle weiter.
        Die Regie spielt in der gehaltenen Variation weiter Fills und Entwicklung, aber keine Übergänge zum nächsten Teil.
        Ist die Kette aus (oder leer), schaltet der Griff sie ein – so bleibt auf ZS3 + PLAY alles erreichbar."""
        if not self.e["lied"] or not self.projekt.get("kette"):
            self.kette_haelt = False
            if not self.e["lied"]:
                return self.kette_schalten()
            return self.melde("Die Kette ist leer – es bleibt ohnehin bei dieser Variation", 2.5)
        self.kette_haelt = (not self.kette_haelt) if an is None else bool(an)
        m = self.laufende() if self.laufende() >= 0 else self.projekt["akt"]
        z3 = int(self.z[3]) if (self.z and self.spielt()) else -1
        name = M.MUSTER_NAMEN[z3 if 0 <= z3 < M.NPAT else m]
        if self.kette_haelt:
            self.kette_vor = None
            self.melde(f"Kette hält: {name} läuft in Schleife · nochmal = die Kette läuft von hier weiter", 3)
        else:
            self.kette_scharf = False                           # der laufende Durchlauf zählt neu – kein Sprung mitten im Takt
            self.melde(f"Kette läuft weiter ab {name}", 2)

    kette_letzt = None                                      # (Projekt, Stelle): wo das Lied zuletzt stand
    kette_fremd = 0.0                                       # seit wann Musik und Kette auseinander sind

    def kette_einklinken(self, m, z, jetzt):
        """Ist die Kette an, läuft sie auch (ab 1.107). Weitergeschaltet wird nur, wenn die laufende Variation zur Stelle der Kette
        passt. Nach einem Eingriff im Übergang, „Übergang → nächstes“, Rückgängig oder dem Einschalten der Kette passte sie nicht mehr
        (oder es gab gar keine Stelle) – dann wiederholte sich eine Variation endlos, ohne dass es jemand gewollt hätte.
        Jetzt geht das Lied von dem weiter, was gerade klingt. Anhalten dürfen die Kette nur „Kette hält“ und ✎ Halten."""
        p = self.projekt
        kette = p.get("kette") or []
        if self.kette_pos >= 0:
            self.kette_letzt = (p, self.kette_pos)
        if not self.e["lied"] or not kette or self.kette_haelt or self.bearbeiten or self.ueb or self.wue or self.sprung or int(z[3]) >= 0:
            self.kette_fremd = 0.0
            return
        pos = self.kette_pos
        if 0 <= pos < len(kette) and m == (kette[pos] if self.kette_einschub is None else self.kette_einschub):
            self.kette_fremd = 0.0
            return
        if not self.kette_fremd:
            self.kette_fremd = jetzt
        if jetzt - self.kette_fremd < 0.4:                  # (ein Wechsel ist vielleicht nur noch unterwegs zur Ton-Maschine)
            return
        self.kette_fremd = 0.0
        alt = self.kette_letzt[1] if self.kette_letzt and self.kette_letzt[0] is p else -1
        stellen = [i for i, x in enumerate(kette) if x == m]
        if stellen:                                         # von ihrer (nächsten) Stelle aus weiter
            pos = alt if alt in stellen else next((i for i in stellen if i > alt), stellen[0])
            self.kette_einschub = None
        else:                                               # nicht in der Kette: zu Ende spielen, dann der nächste Eintrag
            pos = (alt + 1) % len(kette)
            self.kette_einschub = m
        self.kette_pos = pos
        self.kette_rest = ((p.get("kette_n") or []) + [1] * 32)[pos]
        self.kette_scharf = False
        self.kette_vor = None
        self.var_start = None

    def kette_schalten(self):
        self.e["lied"] = not self.e["lied"]
        self.kette_haelt = False
        self.kette_pos = -1
        self.melde(("Kette an: das Lied läuft ab hier weiter" if self.spielt() else "Kette an: die Reihenfolge läuft durch") if self.e["lied"] else "Kette aus – das Muster bleibt, bis du wechselst", 3)

    def navigieren(self, n):
        a = self.ansicht
        if n == "zurueck" and a == "muster" and self.mseite in (4, 5):
            self.mseite = 0                                     # Bühne, Radio → Spielen
        elif n == "zurueck" and a == "muster" and self.mseite >= 2:
            self.mseite -= 1                                    # BACK = eine Ebene zurück: Effekt-Pult → Mehr → Lied
        elif n == "zurueck" and a == "raster" and self.kopie is not None:
            self.kopie_abbrechen()
        elif n == "zurueck" and a == "raster" and self.bearbeiten:
            self.bearbeiten_schalten(False)
        elif n == "zurueck" and a == "raster" and self.festhalten is not None:
            self.variation_folgen()
        elif n == "zurueck":
            self.ansicht = "raster"
        elif a == "raster" and n == "ok" and self.kopie is not None:
            self.kopie_einfuegen()
        elif a == "raster":
            if n in ("links", "rechts"):
                self.cur = (self.cur + (1 if n == "rechts" else -1)) % self.laenge()
                self.seite = self.cur // 16
            elif n in ("hoch", "runter"):
                self.spur_wahl((self.spur + (1 if n == "runter" else -1)) % M.NT)
            elif n == "ok":
                s = self.schritt()
                self.schritt_setzen(self.spur, self.cur, None if s else self.neuer_schritt(self.spur))
        elif a == "klang":
            if n in ("links", "rechts"):
                self.kseite = (self.kseite + (1 if n == "rechts" else -1)) % len(self.klang_seiten())
            elif n in ("hoch", "runter"):
                self.spur_wahl((self.spur + (1 if n == "runter" else -1)) % M.NT, True)
            elif n == "ok":
                self.spur_wuerfeln()
        elif a == "mischer":
            if n in ("links", "rechts"):
                self.spur_wahl((self.spur + (1 if n == "rechts" else -1)) % M.NT)
            elif n == "ok":
                self.stumm(self.spur)
        elif a == "muster" and self.mseite == 1:
            if n in ("links", "rechts"):
                self.akk_wahl = (self.akk_wahl + (1 if n == "rechts" else -1)) % 8
            elif n in ("hoch", "runter"):
                self.akkord_dreh(1 if n == "hoch" else -1)
            elif n == "ok":
                self.kette_dazu(self.projekt["akt"])
        elif a == "muster" and self.mseite == 5:
            # Radio: ← → Wurf festhalten / behalten · ↑ gut · ↓ raus · SEL = Radio an bzw. nächster Wurf
            if n == "ok":
                radio.weiter(self) if radio.an(self) else radio.starten(self)
            elif n == "hoch":
                radio.bewerten(self, True)
            elif n == "runter":
                radio.bewerten(self, False)
            elif n == "links":
                radio.festhalten(self)
            elif n == "rechts":
                radio.behalten(self)
        elif a == "muster" and self.mseite == 3 and n == "ok":
            self.glob_aendern("fx2_art", wert=(self.projekt["g"]["fx2_art"] + 1) % 3)
        elif a == "muster" and self.mseite == 0:
            d = {"links": -1, "rechts": 1, "hoch": -4, "runter": 4}.get(n)
            if d:
                self.muster_wahl((self.projekt["akt"] + d) % M.NPAT)
            elif n == "ok":
                self.wuerfeln(self.stil())

    def filter_mitte(self):
        """Filter und Resonanz zurück auf „offen“ (Doppeltipp ins Filter-Feld, Regler drücken)"""
        self.glob_aendern("filter", wert=0.5)
        self.glob_aendern("fres", wert=0.25)

    def filter_feld(self, x, y, druck=False):
        """Filter-Feld im Spielen-Fenster: quer = Filter (Mitte rastet auf offen), hoch = Resonanz. Zweimal kurz antippen = zurück."""
        jetzt = time.monotonic()
        if druck and not self.e.get("filter_feder", True):
            if jetzt - self.filter_tipp < 0.4:
                self.filter_tipp = 0.0
                self.filter_gesperrt = jetzt + 0.35             # der zweite Tipp soll nicht gleich wieder verstellen
                self.filter_mitte()
                self.melde("Filter offen", 1.2)
                return
            self.filter_tipp = jetzt
        if jetzt < getattr(self, "filter_gesperrt", 0.0):
            return
        self.glob_aendern("filter", wert=0.5 if abs(x - 0.5) < 0.035 else max(0.0, min(1.0, x)))
        self.glob_aendern("fres", wert=max(0.0, min(0.9, y * 0.9)))

    def filter_los(self):
        """Finger weg vom Filter-Feld: in der Einstellung „federt“ springt der Filter sofort zurück auf offen."""
        if self.e.get("filter_feder", True):
            self.filter_mitte()

    def filter_art(self):
        self.e["filter_feder"] = not self.e.get("filter_feder", True)
        self.melde("Filter-Feld: springt beim Loslassen zurück auf offen" if self.e["filter_feder"] else "Filter-Feld: bleibt stehen – zweimal tippen = zurück auf offen", 3)

    def effekt_halten(self, key, an):
        """Einen Halte-Effekt mit dem Finger halten (die kleine Tasten-Anzeige im Spielen-Fenster)."""
        if an:
            self.live_touch.add(key)
        else:
            self.live_touch.discard(key)
            if key in self.f_haelt.values():
                return                                          # eine Taste hält ihn noch
        self.effekt(key, an)

    def stumm(self, t):
        p = self.projekt["spuren"][t]["p"]
        p["mute"] = 0 if p["mute"] else 1
        self.ton.cmd(c="p", t=t, k=M.PI["mute"], v=wechsel.nutzer_wert(self, ("p", t, "mute"), p["mute"]))
        self.dirty()

    def solo(self, t):
        self.solo_maske = self.solo_maske ^ (1 << t)
        self.ton.cmd(c="g", k="solomask", v=self.solo_maske)

    def dreh(self, nr, d):
        if self.ruhe_an or time.monotonic() < self.ruhe_dreh_bis:   # weckt nur (die übrigen Rasten derselben Bewegung auch)
            if self.ruhe_an:
                self.ruhe_dreh_bis = time.monotonic() + 0.4
            self.ruhe_wecken()
            return
        self.eingabe_zeit = time.monotonic()
        self.ruhe_wunsch_verwerfen()
        if 0 <= nr < 4:
            self.regler_puls[nr] = time.monotonic()            # sein Feld rechts leuchtet kurz auf
        if self.ms.an():
            self.ms.dreh(nr, d)
        ST.dreh(self, nr, d)

    def meldungen(self):
        """Höchstens 400 Meldungen je Bild (was darüber hinausgeht, kommt beim nächsten) – eine Flut von einem
        klemmenden Regler oder Gerät kann die Oberfläche so nie festhalten. Drehungen werden je Regler zusammengezählt."""
        drehungen = {}
        for _ in range(400):
            try:
                d = self.sock.recv(4096).decode("utf-8", "replace")
            except (BlockingIOError, OSError):
                break
            t = d.split(" ")
            try:
                if t[0] == "T":
                    for nr, summe in drehungen.items():
                        self.dreh(nr, max(-24, min(24, summe)))
                    drehungen = {}
                    self.taste(t[1], t[2] == "1")
                elif t[0] == "D":
                    drehungen[int(t[1])] = drehungen.get(int(t[1]), 0) + int(t[2])
                elif t[0] == "N":                         # eine gespielte Note (Handpan, Tastatur): mithören, Tonart daraus lesen
                    self.gehoert.append((int(t[1]), time.monotonic()))
                    self.handpan_note(int(t[1]), int(t[3]) if len(t) > 3 else 0, int(t[2]) if len(t) > 2 else 100)
                elif t[0] == "R":                         # live gespielte Note → ins Muster, das gerade läuft
                    sp, pos, note, vel = (int(x) for x in t[1:5])
                    m = int(self.z[2]) if self.z else self.projekt["akt"]
                    self.projekt["muster"][m]["spuren"][sp][pos] = M.schritt(vel=vel, note=max(-36, min(48, note)))
                    self.muster_senden([sp], m)
                elif t[0] == "W":
                    self.werk = (float(t[1]), " ".join(t[2:]))
                elif t[0] == "F":
                    self.melde(d[2:], 6)
                elif t[0] == "A":
                    self.melde("Mitschnitt gespeichert: " + os.path.basename(d[2:]), 5)
                elif t[0] == "M":
                    self.mikro_fertig(d[2:])
                elif t[0] == "TT":                        # Bühnen-Check: Testton gespielt, gemessene Spitze am Ausgang
                    self.gm.testton_fertig(float(t[1]))
                elif t[0] == "ND":                        # Note an der DIN-Buchse (Bühnen-Check: Handpan kommt an, Kanal erkennen)
                    self.gm.note_din(int(t[1]), int(t[2]), int(t[3]))
            except (ValueError, IndexError, KeyError):
                pass
        for nr, summe in drehungen.items():
            try:
                self.dreh(nr, max(-24, min(24, summe)))
            except (ValueError, IndexError, KeyError):
                pass

    TASTATUR = {pygame.K_SPACE: "PLAY", pygame.K_1: "PAD", pygame.K_2: "CTRL", pygame.K_3: "MIXER", pygame.K_4: "ZS3",
                pygame.K_5: "ALT", pygame.K_UP: "UP", pygame.K_DOWN: "DOWN", pygame.K_LEFT: "LEFT", pygame.K_RIGHT: "RIGHT",
                pygame.K_RETURN: "SEL", pygame.K_BACKSPACE: "BACK", pygame.K_m: "MENU", pygame.K_r: "REC", pygame.K_t: "TEMPO",
                pygame.K_F1: "F1", pygame.K_F2: "F2", pygame.K_F3: "F3", pygame.K_F4: "F4", pygame.K_s: "STOP"}

    def ereignisse(self):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                self.laeuft = False
            elif ev.type == pygame.KEYDOWN and self.ruhe_an and ev.key not in self.TASTATUR:
                self.ruhe_wecken()
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    if self.liste or self.hilfe:
                        self.liste, self.hilfe = None, False
                    elif os.environ.get("TM_FENSTER"):
                        self.laeuft = False
                elif ev.key in self.TASTATUR:
                    self.taste(self.TASTATUR[ev.key], True)
                elif ev.key in (pygame.K_q, pygame.K_w, pygame.K_e, pygame.K_z):
                    self.dreh((pygame.K_q, pygame.K_w, pygame.K_e, pygame.K_z).index(ev.key), -1 if ev.mod & pygame.KMOD_SHIFT else 1)
            elif ev.type == pygame.KEYUP and ev.key in self.TASTATUR:
                self.taste(self.TASTATUR[ev.key], False)
            elif ev.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
                # Touchscreen mit mehreren Fingern: jeder Finger hält seine eigene Fläche (zwei Tasten zugleich, Regler + Taste …)
                self.finger_da = True
                bw, bh = self.s.get_size()
                pos = (int(ev.x * bw), int(ev.y * bh))
                f = ("f", getattr(ev, "finger_id", 0))
                knopf_f = getattr(self, "ruhe_knopf_finger", set())
                if f not in knopf_f:                            # (ein Finger auf Würfel/Play/Stop im Ruhebild weckt auch beim Loslassen nicht)
                    self.eingabe_zeit = time.monotonic()
                if ev.type == pygame.FINGERDOWN and self.ruhe_an:
                    if self.ruhe_knopf(pos):
                        knopf_f.add(f)
                        self.ruhe_knopf_finger = knopf_f
                    else:
                        self.ruhe_wecken()                      # die erste Berührung weckt nur (außer Würfel, Play, Stop)
                    self.ruhe_finger.add(f)
                elif f in self.ruhe_finger:
                    if ev.type == pygame.FINGERUP:
                        self.ruhe_finger.discard(f)
                        knopf_f.discard(f)
                elif ev.type == pygame.FINGERDOWN:
                    self.ms.tipp(pos)
                    if self.hilfe:
                        self.hilfe = False
                    else:
                        self.zonen.druck(pos, f)
                elif ev.type == pygame.FINGERMOTION:
                    self.zonen.zieh(pos, f)
                else:
                    self.zonen.los(pos, f)
            elif ev.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION, pygame.MOUSEBUTTONUP) and getattr(ev, "touch", False) and getattr(self, "finger_da", False):
                pass                                            # kommt vom Finger – der ist oben schon behandelt
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.ruhe_an:
                if not self.ruhe_knopf(ev.pos):
                    self.ruhe_wecken()                          # der erste Klick weckt nur (außer Würfel, Play, Stop)
                self.ruhe_finger.add("maus")
            elif ev.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONUP) and "maus" in self.ruhe_finger:
                if ev.type == pygame.MOUSEBUTTONUP:
                    self.ruhe_finger.discard("maus")
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                self.eingabe_zeit = time.monotonic()
                self.ms.tipp(ev.pos)
                if self.hilfe:
                    self.hilfe = False
                else:
                    self.zonen.druck(ev.pos)
            elif ev.type == pygame.MOUSEMOTION and ev.buttons[0]:
                self.eingabe_zeit = time.monotonic()
                self.zonen.zieh(ev.pos)
            elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                self.zonen.los(ev.pos)
            elif ev.type == pygame.MOUSEWHEEL and self.ruhe_an:
                self.ruhe_wecken()
            elif ev.type == pygame.MOUSEWHEEL:
                if self.liste:
                    self.liste.nav("hoch" if ev.y > 0 else "runter")

    # ------------------------------------------------------------------ Ablauf
    def schritt_zeit(self):
        jetzt = time.monotonic()
        # nie mit verbogenen Zeigern zeichnen (z. B. nach dem Kürzen eines Musters)
        self.spur = max(0, min(M.NT - 1, self.spur))
        self.cur = max(0, min(self.laenge() - 1, self.cur))
        self.seite = max(0, min((self.muster["len"] - 1) // 16, self.seite))
        self.z = self.ton.lesen()
        if self.z and self.ms.an():                            # Probe läuft: Pegel-Spitze der Summe festhalten (zwei Vergleiche)
            self.ms.bild(self.z)
        self.pegel_lesen(jetzt)
        eingang.takt(self, jetzt)                              # Soundkarten-Prüfung abholen, „kein Signal“ melden
        self.gm.takt()                                         # gemeinsame Bibliothek: MIDI-Weg anwenden, Leiste melden
        ST.rec_halten_takt(self, jetzt)                        # REC 5 s halten: Fortschritt, bei 5 s auslösen
        if self.schnitt_neu is not None:                    # der Schnitt ist fertig gebaut (Hintergrund-Faden): zeigen
            self.liste, self.schnitt_neu = self.schnitt_neu, None
        if self.geschmack_geaendert and jetzt - self.geschmack_geaendert > 600:
            self.geschmack_geaendert = 0.0
            self.geschmack_senden()
        self.pad_halten_pruefen()                               # Pad (oder REC + Nummer) 2 s gehalten → Bewertungsfeld
        self.handpan_takt()                                     # Tonart der Handpan wartet aufs Phrasenende (nur „automatisch“ + laufender Track)
        self.ruhe_pruefen(jetzt)                                # Ruhebild nach der eingestellten Zeit ohne Eingabe
        ST.rollen_takt(self)                                    # ▲/▼ in Listen gehalten: immer schneller rollen
        if self.halte_an:
            self.halte_lauf()
        if time.monotonic() > self.pack_schau:                  # kamen (über die Zentrale, vom Rechner) neue Pack-Klänge? Dann ohne Neustart ins Regal
            self.pack_schau = time.monotonic() + 5.0
            try:
                mz = os.path.getmtime(os.path.join(pack.ordner(), "merkmale.json"))
            except OSError:
                mz = 0
            if mz != self.pack_mz:
                if self.pack_mz is not None and not (self.pack_lauf and self.pack_lauf.is_alive()):
                    klang.neu_lesen()
                    self.melde(f"Klang-Pack: {klang.pack_da()} Klänge im Regal – ab dem nächsten Würfeln dabei", 5)
                self.pack_mz = mz
        if self.live_touch and (not self.zonen.finger or self.ansicht != "muster" or self.mseite != 0 or self.liste is not None):
            for k_ in list(self.live_touch):                    # Finger weg oder Fenster gewechselt: der Knopf darf nicht hängen bleiben
                self.effekt_halten(k_, False)
        if self.ton.neu:
            self.ton.neu = False
            self.alles_senden()
            if self.mitschnitt:                             # der Ton musste neu starten, während der Mitschnitt lief: in einer neuen Datei weiter
                self.mitschnitt_zeit = jetzt                # (bis 1.30 stand weiter „läuft“ da, aufgenommen wurde aber nichts mehr)
                self.ton.cmd(c="mitschnitt", an=True)
                self.melde("Mitschnitt läuft in einer neuen Datei weiter (der Ton war neu gestartet)", 6)
            if getattr(self.ton, "spielte", False):         # der Ton musste mitten im Spiel neu starten: von selbst weiterspielen
                self.ton.spielte = False
                self.play(True)
                self.melde("Der Ton ist neu gestartet und spielt weiter · Einzelheiten: Einstellungen → Protokoll", 6)
            if self.e["update_check"] and self.update["stand"] is None and os.path.exists("/zynthian") and not updates_gesperrt()[0] and not dauertest_laeuft():
                self.update_suchen()
        fertig = getattr(self, "stick_fertig", None)
        if fertig:
            self.stick_fertig = None
            self.stick_auf_spur(fertig)
        spaet = getattr(self, "vorhoer_spaet", None)
        if spaet and jetzt > spaet[0]:
            self.vorhoer_spaet = None
            self.ton.cmd(c="trig", t=spaet[1], n=0, v=110)
        if self.z and self.z[68] == 2 and not getattr(self, "jack_gemeldet", False):
            self.jack_gemeldet = True
            bericht.anlegen_spaeter(DATEN, "kein-ton", "Die Ton-Maschine läuft stumm: der Ton-Server (JACK) hat sie nicht angenommen.", version(), self.lage_text())
        elif self.z and self.z[68] == 1:
            self.jack_gemeldet = False
        self.ton.lage = self.lage_text() if int(jetzt * 2) != getattr(self, "lage_takt", 0) else getattr(self.ton, "lage", "")
        self.lage_takt = int(jetzt * 2)
        if self.z and self.z[68] == 2 and os.path.exists("/zynthian") and jetzt - getattr(self, "jack_versuch", 0) > 8.0:
            self.jack_versuch = jetzt                      # kein Ton, weil der Ton-Server fehlt: anstoßen (die Maschine merkt selbst, wenn er da ist)
            self.jack_n = getattr(self, "jack_n", 0) + 1     # erst anstoßen; hilft das dreimal nicht, hängt der Ton-Server selbst: neu starten
            try:
                subprocess.Popen(["systemctl", "restart" if self.jack_n % 4 == 3 else "start", "--no-block", "jack2.service"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:
                pass
        if self.z and self.z[40] > getattr(self, "geheilt", 0):
            self.geheilt = self.z[40]
            self.melde("Der Klang-Kern hat sich nach einem Rechenfehler selbst zurückgesetzt – ein Bericht wird gesendet", 8)
            bericht.anlegen_spaeter(DATEN, "kern-geheilt", "Der Klang-Kern hat einen Rechenfehler (NaN/Überlauf) bemerkt und sich zurückgesetzt.", version(), self.lage_text())
        if self.tasten_proc is not None and jetzt - getattr(self, "tasten_schau", 0.0) > 2.0:
            self.tasten_schau = jetzt                           # der Tasten-Helfer (eigener Prozess) ist beendet: neu starten – bis 1.32 blieben
            rc_ = self.tasten_proc.poll()                       # dann alle Tasten, Drehregler und Lichter tot, bis das Programm neu startete
            if rc_ is not None:
                self.tasten_starts = getattr(self, "tasten_starts", 0) + 1
                if self.tasten_starts <= 20:
                    protokoll(f"Oberfläche: der Tasten-Helfer ist beendet (Rückgabewert {rc_}) – wird neu gestartet (Nr. {self.tasten_starts})")
                    self.tasten_proc = self._tasten_starten()
                    self.led_alt.clear()                        # alle Lichter neu schicken
                    self.tasten_schau = jetzt + 3.0             # (nicht im Kreis: frühestens in 5 s wieder nachsehen)
                    if self.tasten_starts == 1:
                        bericht.anlegen_spaeter(DATEN, "tasten-helfer", f"Der Tasten-Helfer ist beendet (Rückgabewert {rc_}) und wurde neu gestartet.", version())
                else:
                    self.tasten_proc = None
                    self.melde("Die Tasten antworten nicht mehr – bitte die Tekk-Maschine neu starten (Menü antippen → Gerät)", 20)
        if schreib_stand.get("neu") and jetzt - getattr(self, "schreib_gemeldet", -1e9) > 60.0:
            grund_, datei_ = schreib_stand.pop("neu")           # der Schreib-Faden kam nicht auf die Karte: sagen (höchstens einmal je Minute) –
            self.schreib_gemeldet = jetzt                       # sonst merkt man erst nach dem Ausschalten, dass nichts gespeichert wurde
            self.melde(f"Speichern ging nicht ({datei_}) – {grund_}", 8)
            protokoll(f"Oberfläche: Speichern ging nicht ({datei_}) – {grund_}")
        if self.mitschnitt and self.z and not self.z[69] and self.ton.bereit and not self.ton.wartend and jetzt - getattr(self, "mitschnitt_zeit", 0.0) > 3.0:
            self.mitschnitt = False                         # die Ton-Maschine nimmt nicht (mehr) auf – z. B. Karte voll: Anzeige und REC-Licht folgen
            if jetzt >= self.toast[1]:
                self.melde("Mitschnitt ist beendet – die Ton-Maschine nimmt nicht mehr auf", 6)
        if self.z and self.z[63] > self.werk[0]:
            self.werk = (self.z[63], self.werk[1])
        if self.ton.neu:
            self.werk = (self.z[63] if self.z else 0.0, self.werk[1])
        aus = getattr(self, "vorhoer_aus", None)
        if aus and jetzt > aus[0]:
            self.ton.cmd(c="los", t=aus[1])
            self.vorhoer_aus = None
        z = self.z
        if z and z[0] > 0.5:
            m = int(z[2])
            if int(z[3]) < 0 and m != self.projekt["akt"] and self.kette_pos < 0 and jetzt - self.geaendert > 0.5:
                pass
            self.kette_einklinken(m, z, jetzt)
            # Lied-Kette: im letzten halben Takt das nächste Muster vormerken
            if self.e["lied"] and self.kette_pos >= 0 and self.projekt["kette"] and int(z[3]) < 0 and not self.ueb and not self.sprung and not self.wue \
                    and not self.bearbeiten and not self.kette_haelt:   # (✎ Halten und „Kette hält“: die Kette wartet)
                ln = self.projekt["muster"][m]["len"]
                kette = self.projekt["kette"]
                if z[1] < max(ln - 8, ln // 2):                # (Variationen mit höchstens acht Schritten: ab ihrer Mitte)
                    self.kette_scharf = True                   # je Durchlauf nur einmal zählen
                    self.kette_vor = None
                elif self.kette_scharf and self.kette_einschub is not None and m == self.kette_einschub:
                    self.kette_scharf = False                  # die gewählte Variation (nicht in der Kette) ist einmal durch: weiter mit der Kette
                    self.kette_einschub = None
                    self.kette_rest = ((self.projekt.get("kette_n") or []) + [1] * 32)[self.kette_pos % len(kette)]
                    nxt = kette[self.kette_pos % len(kette)]
                    if nxt != m:
                        self.muster_wahl(nxt, kette=True)
                        self.akzent_planen(m, nxt, jetzt)
                    self.kette_vor = None
                elif self.kette_scharf and self.kette_einschub is None and m == kette[self.kette_pos % len(kette)]:
                    self.kette_scharf = False
                    vor = (self.kette_pos, self.kette_rest)   # für die Anzeige: bis zur Eins klingt noch dieser Eintrag, dieser Durchlauf
                    self.kette_rest -= 1
                    if self.kette_rest <= 0:
                        self.kette_pos = (self.kette_pos + 1) % len(kette)
                        self.kette_rest = ((self.projekt.get("kette_n") or []) + [1] * 32)[self.kette_pos]
                        nxt = kette[self.kette_pos]
                        if nxt != m:
                            self.muster_wahl(nxt, kette=True)
                            self.akzent_planen(m, nxt, jetzt)
                    self.kette_vor = vor + (self.kette_pos, self.kette_rest)
            if self.mitschreiben:
                if self.mit is None:
                    self.mit = {"m": m, "n": 1, "p": z[1]}
                elif m != self.mit["m"]:
                    self._mit_ablegen()
                    self.mit = {"m": m, "n": 1, "p": z[1]}
                else:
                    if z[1] < self.mit["p"] - 4:                 # Muster ist einmal herum
                        self.mit["n"] += 1
                    self.mit["p"] = z[1]
            if self.ueb:
                if self.ueb["stufe"] == 0 and jetzt >= self.ueb["vor"]:
                    self.ueb["stufe"] = 1
                    self.live_setzen("break", True)
                    self.muster_wahl(self.ueb["ziel"], sofort=True)
                elif jetzt >= self.ueb["ende"]:
                    self.ueb_ende()
            if self.e["folgen"] and self.ansicht == "raster" and m == self.projekt["akt"] and self.zonen.aktiv is None \
                    and jetzt - getattr(self, "seite_zeit", 0) > 4:
                self.seite = min(int(z[1]) // 16, (self.muster["len"] - 1) // 16)
        self.akzent_lauf(z)
        hoert_versatz = {}
        try:                                                   # „Tekk hört zu“: Platz machen und antworten (mitspiel.py)
            hoert_versatz = self.hoert_takt_lauf(jetzt, z)
            self.hoert_tempo(jetzt)
        except Exception as e_:                                # bei einem Fehler spielt die Maschine einfach normal weiter
            print("Tekk hört zu:", repr(e_), file=sys.stderr)
            try:
                self.hoert_aus()
            except Exception:
                pass
        try:                                                   # die Regie: Fills, Übergänge, Entwicklung – plant einen Takt im Voraus
            lied_ = self.kette_anzeige() if (self.e.get("lied") and self.kette_pos >= 0 and self.projekt.get("kette")
                                             and not self.kette_haelt) else None     # Kette hält: Fills und Entwicklung ja, Übergänge nein
            self.regie.tick(self.projekt, self.e, z, lied=lied_, jetzt=jetzt, pausiert=bool(self.wue or self.ueb or self.sprung or self.bearbeiten),
                            versatz_dazu=hoert_versatz)
        except Exception as e_:                                # nie die Oberfläche anhalten – lieber ohne Regie weiter
            print("Regie:", repr(e_), file=sys.stderr)
        n = self.e.get("autofill", 0)
        soll = bool(n and not self.bearbeiten and z and z[0] > 0.5 and int(z[18]) % n == n - 1 and int(z[1]) % 16 >= 12)
        if soll != self.auto_fill:
            self.auto_fill = soll
            if not self.gedrueckt.get("F1"):
                self.live_setzen("fill", soll)
        netzwahl.spaeter_pruefen(self)                         # WLAN: vorgemerkte Verbindung starten, sobald der Netz-Faden frei ist
        while self.fern_q:
            try:
                fern.ausfuehren(self, self.fern_q.popleft())
            except Exception as e:
                print("Fernbedienung:", repr(e), file=sys.stderr)
        if jetzt - self.fern_zeit > 0.25:
            self.fern_zeit = jetzt
            self.fern_stand = fern.stand(self)
        if self.wue:
            wechsel.schritt(self)
        if getattr(self, "radio", None) and self.radio.get("an"):   # Radio: Uhr prüfen, rechtzeitig vorbereiten, zur passenden Stelle wechseln
            try:
                radio.takt(self, jetzt, z)
                auslese.mehr_abholen(self)
                auslese.takt(self)
            except Exception as e_:                                 # nie die Oberfläche anhalten – die Musik läuft einfach weiter
                print("Radio:", repr(e_), file=sys.stderr)
        if self.sprung and z and z[0] > 0.5:                   # Springen: kurz nach jeder Eins die nächste Variation vormerken
            s_ = int(z[1]) % 16
            if s_ >= 8:
                self.sprung["scharf"] = True
            elif self.sprung["scharf"]:
                self.sprung["scharf"] = False
                self._sprung()
        if self.mit and not (z and z[0] > 0.5):               # Stop: den letzten Abschnitt noch notieren
            self._mit_ablegen()
        if self.geaendert and jetzt - self.geaendert > 3.0:
            self.sichern()
        if self.updater.stand["fertig"]:
            self.updater.stand["fertig"] = False
            self.melde("Update installiert – startet neu", 10)
            akt.neu_starten()
        if jetzt - getattr(self, "geraete_zeit", 0) > 2.0:
            self.geraete_zeit = jetzt
            try:
                from maschine import GERAETE_DATEI
                with open(GERAETE_DATEI, encoding="utf-8") as f:
                    self.geraete = json.load(f)
                self.usb_neu_pruefen()
            except (OSError, ValueError):
                pass
        if jetzt - self.led_zeit > 0.08:
            self.led_zeit = jetzt
            self.leds()

    def leds(self):
        ST.leds(self)

    def waechter(self):
        """Eigener Faden: steht die Oberfläche länger als 6 s, schreibt er auf, wo sie hängt (haenger.log), und startet
        nur die Oberfläche neu – der Ton läuft dabei weiter, das Projekt ist gesichert."""
        while self.laeuft:
            time.sleep(1.0)
            # scharf erst nach den ersten Bildern (der allererste Aufbau darf dauern: Schriften suchen, Klänge bauen)
            if not self.laeuft or self.bilder < 5 or time.monotonic() - self.bild_zeit < 6.0:
                continue
            try:
                with open(HAENGER, "a", encoding="utf-8") as f:
                    f.write(f"\n===== Oberfläche hing · {time.strftime('%Y-%m-%d %H:%M:%S')} · Version {version()} · Ansicht {self.ansicht} "
                            f"· Liste {type(self.liste).__name__} · gehalten {self.halt} · wartende Befehle {len(self.ton.wartend)} =====\n")
                    f.flush()
                    faulthandler.dump_traceback(file=f, all_threads=True)
            except Exception:
                pass
            try:
                M.speichern(AKTUELL, self.projekt)
            except Exception:
                pass
            if os.environ.get("TM_WAECHTER_NUR_MELDEN"):
                self.haenger += 1
                self.bild_zeit = time.monotonic()
                continue
            zahl = int(os.environ.get("TM_HAENGER_ZAHL", "0")) + 1
            if zahl > 3:                                    # hängt es immer wieder, bringt Neustarten nichts: aufgeben statt Schleife
                self.bild_zeit = time.monotonic() + 3600
                continue
            os.environ["TM_HAENGER_ZAHL"] = str(zahl)
            os.environ["TM_NACH_HAENGER"] = "1"
            try:
                if self.tasten_proc is not None:
                    self.tasten_proc.kill()
            except OSError:
                pass
            os.execv(sys.executable, [sys.executable, os.path.abspath(__file__)])

    def bild(self, ansichten):
        """Ein Durchlauf: Eingaben, Zustand, Zeichnen."""
        if getattr(self, "mikro_neu", False):              # eine neue Mikro-Bank ist fertig: ihre Klänge laden
            self.mikro_neu = False
            self.pads_laden()
        self.meldungen()
        self.ereignisse()
        self.schritt_zeit()
        ansichten.zeichnen(self)
        pygame.display.flip()
        self.bild_zeit = time.monotonic()
        self.bilder += 1

    def lauf(self):
        import ansichten
        threading.Thread(target=vorladen, daemon=True, name="tm-vorladen").start()
        if not os.environ.get("TM_KEIN_WAECHTER"):
            threading.Thread(target=self.waechter, daemon=True).start()
        fern.starten(self)
        if not os.environ.get("TM_KEINE_BERICHTE"):
            bericht.starten(DATEN)
            threading.Timer(25.0, lambda: self.pack_holen(leise=True)).start()     # fehlt nach einem Update etwas vom Klang-Pack: still nachholen
        fehler_zeiten = []
        while self.laeuft:
            try:
                self.bild(ansichten)
                if self.bilder == 150:                      # einige Sekunden ruhig gelaufen: der Start ist geglückt (siehe notstart_pruefen)
                    start_geglueckt()
            except Exception:
                # Fehler in der Oberfläche. Bis 1.30 endete sie hier sofort – und mit ihr die Ton-Maschine: die Musik riss ab.
                # Jetzt: Bericht schreiben, alles Offene schließen (Liste, Hilfe, gehaltene Tasten und Effekte) und weiterlaufen.
                # Erst wenn es gleich wieder und wieder passiert (dreimal in 20 s), enden wie bisher – dann hilft nur der Neustart.
                import traceback
                tb = traceback.format_exc()
                jetzt = time.monotonic()
                fehler_zeiten = [t for t in fehler_zeiten if jetzt - t < 20.0] + [jetzt]
                print(tb, file=sys.stderr)
                if len(fehler_zeiten) >= 3 or self.bilder < 5:
                    bericht.anlegen(DATEN, "absturz", "Die Oberfläche ist abgestürzt:\n" + tb[-6000:], version(), self._lage_sicher())
                    raise
                bericht.anlegen_spaeter(DATEN, "absturz", "Fehler in der Oberfläche – abgefangen, die Musik lief weiter:\n" + tb[-6000:], version(), self._lage_sicher())
                protokoll("Oberfläche: Fehler abgefangen, läuft weiter – " + tb.strip().splitlines()[-1][:160])
                self.fehler_abgefangen = getattr(self, "fehler_abgefangen", 0) + 1
                self.ms.fehler("Fehler abgefangen, die Musik läuft weiter – " + tb.strip().splitlines()[-1][:120])
                try:
                    self.liste, self.hilfe, self.halt, self.rec_halt, self.rollen = None, False, None, None, None
                    self.zonen.aktiv = None
                    self.gedrueckt.clear()
                    self.alles_loslassen()
                except Exception:
                    pass
                try:                                        # lief gerade ein Würfel-Übergang oder ein Sprung: abbrechen und der
                    if self.wue or self.ueb or self.sprung:  # Ton-Maschine den ganzen Track neu schicken (kein halber Zustand)
                        self.wue = self.ueb = self.sprung = None
                        self.alles_senden()
                except Exception:
                    pass
                self.melde("Ein Fehler in der Oberfläche wurde abgefangen – die Musik läuft weiter, ein Bericht wird gesendet", 8)
                self.bild_zeit = time.monotonic()
                self.uhr.tick(30)
                continue
            mastering.pruefen(self)                         # Stil gewechselt oder Last zu hoch: Mastering nachführen (nie blockierend)
            # volle Bildrate nur, wenn etwas passiert: es läuft Musik, jemand bedient, eine Meldung steht da
            jetzt = time.monotonic()
            bedient = jetzt - self.eingabe_zeit < 3.0 or jetzt < self.toast[1] or self.werk[0] < 1.0 or self.zonen.aktiv is not None
            # 30 Bilder/s, solange jemand bedient; läuft nur die Musik (niemand fasst etwas an), reichen 20 – der Ton hat
            # Vorrang (die Wache maß 16 % eines Kerns allein fürs Zeichnen bei 30 Bildern/s, Dez. 2026). Ohne beides: 8.
            fps = 30 if bedient else (20 if self.spielt() else 8)
            self.uhr.tick((12 if self.ruhe_party_an() else 10) if self.ruhe_an else fps)   # Ruhebild: sparsam, 10 (Party 12) Bilder je Sekunde
        self.ende()

    def ende(self):
        try:                                                    # sauber beendet: kein missglückter Start
            os.remove(START_MARKE)
        except OSError:
            pass
        _sync_letzt.clear()                                     # beim Beenden: der letzte Stand wird sicher auf die Karte gezwungen
        self.sichern()
        json_speichern(EINST, self.e)
        if getattr(self, "_bew", None) is not None:
            lieblinge.speichern(DATEN, self._bew)
        schreiben_abwarten(8.0)
        try:
            self.led_sock.sendto(b"A 0 0 0", TASTEN_SOCK)
        except OSError:
            pass
        self.ton.ende()
        if self.tasten_proc is not None:
            self.tasten_proc.terminate()
        pygame.quit()


def main():
    import signal
    hinweis = notstart_pruefen()
    app = App()
    if hinweis:
        app.melde(hinweis, 15)
    signal.signal(signal.SIGTERM, lambda *a: setattr(app, "laeuft", False))
    app.lauf()


if __name__ == "__main__":
    main()
