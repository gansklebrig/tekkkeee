# -*- coding: utf-8 -*-
"""
Tekk-Maschine – die gemeinsame Bibliothek zyngemeinsam (API 2) sicher laden, mit Rückfall.

Zwei Kandidaten: die installierte Bibliothek (/usr/local/lib/zyngemeinsam, kommt mit ZynSimple und aktualisiert sich vor
den Apps) und die Ersatzkopie, die die Tekk-Maschine selbst mitbringt (zyngemeinsam_ersatz/zyngemeinsam, Stand der
ZynSimple-Version in zyngemeinsam_ersatz/zyngemeinsam/VERSION). zg_laden.laden() nimmt immer die neuere, die mindestens
API 2 kann, und führt vorher nichts aus.

    import zg
    if zg.da:                 # gemeinsame Teile: zg.midiweg, zg.zustand, zg.auftritt, zg.buehne, zg.tasten, zg.update …
        …
    else:                     # Bibliothek fehlt oder ist zu alt: der eigene, bisherige Weg der Tekk-Maschine
        …

Ohne Bibliothek bleibt alles wie in 1.16. Abschalten zum Prüfen: TM_OHNE_ZG=1 (Tests „Rückfall ohne Bibliothek“).

Für Tests (TM_DATEN zeigt auf einen Probe-Ordner): die Pfade der Bibliothek (MIDI-Weg, Lämpchen, Übernahme der alten
Einstellungen) werden in denselben Ordner gelegt, wenn sie nicht ausdrücklich gesetzt sind – so schreibt kein Test in
/zynthian oder in das gemeinsame /tmp.
"""
import importlib.util
import os

HIER = os.path.dirname(os.path.abspath(__file__))
ERSATZ = os.path.join(HIER, "zyngemeinsam_ersatz")
INSTALLIERT = os.environ.get("ZG_ZIEL", "/usr/local/lib/zyngemeinsam")
MINDEST_API = 2
_ECHT_DATEN = "/zynthian/zynthian-my-data/tekkmaschine"


def _probe_pfade():
    d = os.environ.get("TM_DATEN")
    if not d or os.path.realpath(d) == _ECHT_DATEN:
        return
    zg = os.path.join(d, "zg")
    os.environ.setdefault("ZG_DATEN", zg)
    os.environ.setdefault("ZG_MIDI_AKTIV", os.path.join(zg, "midiweg-aktiv.json"))
    os.environ.setdefault("ZG_MIDI_STAND", os.path.join(zg, "verteiler-stand.json"))
    os.environ.setdefault("ZG_MIDI_SOCK", os.path.join(zg, "verteiler.sock"))
    os.environ.setdefault("ZS_JSON", os.path.join(zg, "zynsimple.json"))
    os.environ.setdefault("ZG_ALT_TEKK", os.path.join(d, "einstellungen.json"))
    os.environ.setdefault("ZG_ALT_BB", os.path.join(zg, "bb.json"))
    os.environ.setdefault("ZG_ALT_BH", os.path.join(zg, "bh.json"))
    os.environ.setdefault("ZG_UPDATESPERRE", os.path.join(zg, "updates-gesperrt.json"))
    os.environ.setdefault("ZG_CHECK_LOG", os.path.join(d, "buehnen-check.log"))
    os.environ.setdefault("ZS_SPIELT", os.path.join(zg, "spielt"))
    os.environ.setdefault("ZG_AUSSETZER_LOG", os.path.join(zg, "wache.log"))
    os.environ.setdefault("ZG_PLATZ_ORDNER", d)
    os.environ.setdefault("ZS_AUFTRITT", os.path.join(zg, "auftritt-modus"))
    os.environ.setdefault("ZG_PROBE", os.path.join(zg, "probe"))                # „Probe mitschreiben“: nie die echte Mitschrift des Geräts
    os.environ.setdefault("ZG_PROBE_HALTER", os.path.join(zg, "probe-geraet"))
    try:
        os.makedirs(zg, exist_ok=True)
        # Probe-Ordner ohne ZynSimple: die Takt-Quelle der Tekk-Einstellungen ist der Ausgangsstand des MIDI-Wegs
        # (auf dem Gerät übernimmt die Bibliothek sie aus zynsimple.json – ohne diese Datei stünde sie auf „extern“)
        zs = os.environ["ZS_JSON"]
        if not os.path.exists(zs) and not os.path.exists(os.path.join(zg, "midi-weg.json")):
            import json
            try:
                with open(os.path.join(d, "einstellungen.json"), encoding="utf-8") as f:
                    e = json.load(f)
            except (OSError, ValueError):
                e = {}
            takt = "folgen" if e.get("clock") == "extern" else ("senden" if e.get("clock_senden", True) else "aus")
            with open(zs, "w", encoding="utf-8") as f:
                json.dump({"takt": takt}, f)
    except OSError:
        pass


def _laden(mindest_api):
    """→ das Modul zyngemeinsam (die neuere passende Fassung) oder None (eigener Weg). Wirft nie."""
    if os.environ.get("TM_OHNE_ZG"):
        return None
    for p in (os.path.join(INSTALLIERT, "zyngemeinsam", "zg_laden.py"), os.path.join(ERSATZ, "zyngemeinsam", "zg_laden.py")):
        try:
            if not os.path.isfile(p):
                continue
            spec = importlib.util.spec_from_file_location("zg_laden", p)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            return m.laden(mindest_api, ERSATZ, INSTALLIERT)
        except Exception:
            continue
    return None


_probe_pfade()
bib = _laden(MINDEST_API)
da = bib is not None
auftritt = buehne = midi = midiweg = tasten = update = zustand = netz = netz_lan = None
if da:
    try:
        from zyngemeinsam import auftritt, buehne, midi, midiweg, tasten, update, zustand  # noqa: F811
        from zyngemeinsam import netz, netz_lan  # noqa: F811
    except Exception as _e:                                    # unvollständige Fassung: lieber ganz der eigene Weg
        print(f"zyngemeinsam: nicht nutzbar ({_e!r}) – eigener Weg", flush=True)
        bib, da = None, False
        auftritt = buehne = midi = midiweg = tasten = update = zustand = netz = netz_lan = None


def _probe_holen():
    """„Probe mitschreiben“ (zyngemeinsam.probe, ab API 2.12 – kommt mit ZynSimple 11.61). Die Ersatzkopie der Tekk-Maschine
    ist älter: dann None, und es wird nichts mitgeschrieben (mitschrift.py tut nichts)."""
    if not da or not getattr(bib, "HAT_PROBE", False):
        return None
    try:
        from zyngemeinsam import probe as p
        return p if getattr(p, "HAT_PROBE", False) and hasattr(p, "mitschreiber") else None
    except Exception:
        return None


probe = _probe_holen()


soundkarte = None
if da:
    try:                                                       # Eingang der Soundkarte (ab ZynSimple 11.08) – die Ersatzkopie hat ihn nicht
        from zyngemeinsam import soundkarte  # noqa: F811
    except Exception:
        soundkarte = None


def midi_alsa_schluessel(name):
    """„Arturia BeatStep Pro“ → „arturia-beatstep-pro“ – dieselbe Schreibweise wie im MIDI-Weg (midi_alsa.schluessel)"""
    import re
    n = re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")
    return n or "geraet"


def wurzel():
    """Ordner, der das geladene Paket zyngemeinsam/ enthält (für Hilfsprozesse: PYTHONPATH) – oder None"""
    if not da:
        return None
    return os.path.dirname(os.path.dirname(os.path.abspath(bib.__file__)))


def version():
    return bib.version() if da else ""


def herkunft():
    """„installiert 10.89“ / „Ersatzkopie 10.89“ / „fehlt – eigener Weg“ (fürs Menü und den Fehlerbericht)"""
    if not da:
        return "fehlt – eigener Weg"
    w = wurzel() or ""
    art = "Ersatzkopie" if os.path.realpath(w) == os.path.realpath(ERSATZ) else "installiert"
    return f"{art} {version()} (API {getattr(bib, 'API_VERSION', '?')})"


def menue_durchreichen(karte_letzte_seite, menue_tasten):
    """Menü offen: die Tasten der zuletzt benutzten Seite gelten weiter, nur die Menü-Tasten (Pfeile, SEL, BACK, MENU,
    der Menü-Regler) gehören dem Menü. → neues {taste: (beschriftung, farbe)} – die Mischung für LEDs und Tastenkarte.

    Nimmt zyngemeinsam.tasten.menue_durchreichen, sobald die Bibliothek sie hat; sonst der eigene Rückfall mit derselben
    Bedeutung: Seite als Grundlage, die Menü-Tasten darüber. Wirft nie."""
    f = getattr(tasten, "menue_durchreichen", None) if da else None
    if f is not None:
        try:
            k = f(karte_letzte_seite, menue_tasten)
            if isinstance(k, dict):
                return k
        except Exception:
            pass
    k = dict(karte_letzte_seite)
    k.update(menue_tasten)
    return k
