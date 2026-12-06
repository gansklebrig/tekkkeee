#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MIDI-Thru und Handpan (1.04) – was auf der Bühne schiefging, darf nie wiederkommen:
  • DIN rein (mit Running Status) → genau die Kanal-Nachrichten raus an der DIN-Buchse; Clock, SysEx, Active Sensing nicht
  • Thru und eigene Nachrichten mischen sich nie mitten in einer Nachricht (eine Attrappe statt /dev/ttyAMA0)
  • keine Rückkopplung an das Gerät, von dem es kam; keine Noten an ein Gerät, das selbst spielt
  • alte Einstellungen werden genau einmal umgestellt (nur mithören, keine Noten nach außen)
  • nur mithören = kein Klang; Noten nach außen aus = keine Noten der Spuren am Ausgang
Seit 1.17 prüft dieser Test den eigenen Weg (Rückfall ohne zyngemeinsam); den gemeinsamen Weg prüft midi_gemeinsam_test.py.
    python3 tests/midi_thru_test.py"""
import os
import socket
import sys
import tempfile
import threading
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-thru-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TON_SHM=TMP + "/zustand", TM_GERAETE=TMP + "/geraete.json",
                  TM_DIN=TMP + "/gibt-es-nicht", TM_KEIN_DIN="1", TM_KEINE_BERICHTE="1",
                  TM_OHNE_ZG="1")      # hier: der eigene Weg (Rückfall ohne gemeinsame Bibliothek) – den gemeinsamen prüft midi_gemeinsam_test.py

import numpy as np  # noqa: E402

import generator  # noqa: E402
import maschine  # noqa: E402
import modell  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


def zerlegen(daten):
    """streng: jede Nachricht muss mit ihrem Statusbyte beginnen und vollständig sein (kein Running Status, nichts gemischt)"""
    raus, i = [], 0
    while i < len(daten):
        st = daten[i]
        if not 0x80 <= st <= 0xEF:
            return None, f"Byte {i}: {st:#x} ist kein Statusbyte einer Kanal-Nachricht"
        n = 2 if st & 0xF0 in (0xC0, 0xD0) else 3
        teil = daten[i:i + n]
        if len(teil) < n or any(b & 0x80 for b in teil[1:]):
            return None, f"Byte {i}: Nachricht {teil.hex()} unvollständig oder gemischt"
        raus.append(bytes(teil))
        i += n
    return raus, ""


def warten_bis(bed, zeit=3.0):
    """Der Lese-Faden setzt „zuletzt weitergeleitet“ und den Byte-Zähler erst, nachdem geschrieben ist – die Bytes können
    also schon beim Test sein, bevor die Anzeige-Werte stehen (in der CI so geschehen). Kurz darauf warten."""
    ende = time.time() + zeit
    while time.time() < ende and not bed():
        time.sleep(0.01)
    return bed()


def lesen_bis(sock, n_bytes, zeit=3.0):
    sock.settimeout(0.2)
    d = b""
    ende = time.time() + zeit
    while len(d) < n_bytes and time.time() < ende:
        try:
            d += sock.recv(65536)
        except socket.timeout:
            pass
    return d


# ---------- 1. Running Status beim Lesen ----------
print("Running Status und Filter beim Lesen der DIN-Buchse")
L = maschine.MidiLeser()
roh = bytes([0x90, 60, 100, 62, 100,          # Note an + Running Status
             0xF8,                            # Clock mitten zwischen zwei Nachrichten
             64, 0xF8, 90,                    # … und mitten in einer Nachricht
             0xFE,                            # Active Sensing
             0xF0, 0x41, 0x10, 0x42, 0xF7,    # SysEx hebt den Running Status auf
             65, 100,                         # → diese Datenbytes gehören zu nichts
             0xB0, 7, 100, 10, 64,            # CC + Running Status
             0xC0, 5, 6,                      # Programmwechsel + Running Status (1 Datenbyte)
             0xF2, 1, 2,                      # Song-Position (System-Common) – verworfen, hebt Running Status auf
             3,                               # → gehört zu nichts
             0xE1, 0, 64, 0x81, 60, 0])
nachrichten = L.futter(roh[:7]) + L.futter(roh[7:])          # in zwei Stücken, wie es aus os.read kommt
kanal = [m for m in nachrichten if maschine.kanal_nachricht(m)]
soll = [bytes([0x90, 60, 100]), bytes([0x90, 62, 100]), bytes([0x90, 64, 90]), bytes([0xB0, 7, 100]), bytes([0xB0, 10, 64]),
        bytes([0xC0, 5]), bytes([0xC0, 6]), bytes([0xE1, 0, 64]), bytes([0x81, 60, 0])]
pruef(kanal == soll, "Running Status aufgelöst, jede Nachricht mit Statusbyte: " + " ".join(m.hex() for m in kanal))
pruef([m for m in nachrichten if not maschine.kanal_nachricht(m)] == [b"\xf8", b"\xf8", b"\xfe"],
      "Echtzeit-Bytes kommen einzeln heraus (für den Takt), SysEx und Song-Position gar nicht")

# ---------- 2. Thru an der DIN-Buchse (Attrappe statt /dev/ttyAMA0) ----------
print("Thru: DIN rein → DIN raus")
m = maschine.Maschine()
geraet, buchse = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)    # „geraet“: Handpan/Synth-Seite, „buchse“: das fd der Maschine
m.din_fd = buchse.fileno()
m.din_status = "direkt"
threading.Thread(target=m._din_lesen, args=(m.din_fd,), daemon=True).start()
threading.Thread(target=m._din_schreiben, args=(m.din_fd,), daemon=True).start()
geraet.sendall(roh)
d = lesen_bis(geraet, sum(len(x) for x in soll))
warten_bis(lambda: m.thru_letzt is not None and m.din_bytes >= sum(len(x) for x in soll))
teile, grund = zerlegen(d)
pruef(teile == soll, f"am DIN-Ausgang genau die Kanal-Nachrichten, ohne Clock/SysEx/Active Sensing ({d.hex()}) {grund}")
pruef(m.thru_letzt is not None and maschine.nachricht_text(m.thru_letzt[0]) == "C4 los", "„zuletzt weitergeleitet“ steht für die Anzeige bereit")
pruef(len(m.roh_ein) >= len(soll), "dieselben Noten gehen auch an die Maschine (Gehört, Tonart)")
pruef(m.din_geschrieben and time.time() - m.din_geschrieben < 5 and m.din_bytes == sum(len(x) for x in soll),
      f"„zuletzt an DIN-Ausgang geschrieben“ und Byte-Zähler stimmen ({m.din_bytes} Bytes)")
m.roh_ein.clear()
st = m.geraete()
pruef(st.get("din") == "direkt" and st.get("thru") is True and st.get("thru_letzt") and st["thru_letzt"][0] == "C4 los",
      "Geräteliste für das Menü: DIN direkt, Thru an, letzte Nachricht")

print("Thru und eigene Nachrichten gleichzeitig: nie gemischt")
N = 3000
stopp = threading.Event()


def eigene():
    for i in range(N):
        while True:
            try:
                m.roh_aus.put_nowait(bytes([0x95, i % 128, 1 + i % 120]))       # Kanal 6: „von der Maschine“
                break
            except Exception:
                time.sleep(0.001)


def handpan():
    for i in range(N):
        geraet.sendall(bytes([0x90, i % 128, 1 + i % 120]) if i % 2 or i == 0 else bytes([i % 128, 1 + i % 120]))   # mal mit, mal ohne Statusbyte
    geraet.sendall(bytes([0x90, 0, 1]))                                                                 # das letzte wieder vollständig


a, b = threading.Thread(target=eigene), threading.Thread(target=handpan)
a.start()
b.start()
d = lesen_bis(geraet, 3 * (2 * N + 1), 20.0)
a.join()
b.join()
teile, grund = zerlegen(d)
pruef(teile is not None, "jede Nachricht am Ausgang ist ganz – " + (grund or f"{len(d)} Bytes, {len(teile or [])} Nachrichten"))
if teile:
    von_thru = [t for t in teile if t[0] == 0x90]
    von_uns = [t for t in teile if t[0] == 0x95]
    pruef(len(von_thru) == N + 1 and len(von_uns) == N, f"nichts verloren: {len(von_thru)} weitergeleitet, {len(von_uns)} eigene")
    pruef([t[1] for t in von_thru[:-1]] == [i % 128 for i in range(N)], "weitergeleitete Noten in der richtigen Reihenfolge")
m.roh_ein.clear()

print("Thru aus und Ausgang abgeschaltet")
m.thru = False
geraet.sendall(bytes([0x90, 70, 100]))
pruef(lesen_bis(geraet, 1, 0.6) == b"", "Thru aus: nichts geht weiter")
m.thru = True
m.aus_aus = {"MIDI-Buchse"}
geraet.sendall(bytes([0x90, 71, 100]))
pruef(lesen_bis(geraet, 1, 0.6) == b"", "Ausgang „MIDI-Buchse“ abgeschaltet: nichts geht hinaus")
m.aus_aus = set()
m.laeuft = False
geraet.close()

# ---------- 2b. echtes serielles Gerät (Pseudo-Terminal): Thru und eigene Noten kommen nachweislich am fd an ----------
print("Pseudo-Terminal als DIN-Buchse (wie /dev/ttyAMA0, über den ganzen Weg: öffnen, roh stellen, Baudrate, lesen, schreiben)")
import pty  # noqa: E402
import termios  # noqa: E402
haupt, neben = pty.openpty()
os.environ.pop("TM_KEIN_DIN", None)
maschine.DIN = os.ttyname(neben)
mp = maschine.Maschine()
mp._din_pruefen()
pruef(mp.din_status == "direkt" and mp.din_fd is not None, f"Pseudo-Terminal direkt geöffnet ({mp.din_status} {mp.din_fehler}) · {mp.din_baud}")
pruef(mp.din_baud.startswith("31250") or mp.din_baud.startswith("38400 Baud (Overlay"), "Baudrate steht fest und wird angezeigt: " + mp.din_baud)
attr = termios.tcgetattr(neben)
pruef(not attr[3] & (termios.ICANON | termios.ECHO), "roh gestellt (kein Zeilenpuffer, kein Echo)")
os.write(haupt, bytes([0x90, 57, 100, 59, 100, 0xF8, 0x80, 57, 0]))
d = b""
ende = time.time() + 3
while len(d) < 9 and time.time() < ende:
    try:
        os.set_blocking(haupt, False)
        d += os.read(haupt, 64)
    except BlockingIOError:
        time.sleep(0.02)
pruef(d == bytes([0x90, 57, 100, 0x90, 59, 100, 0x80, 57, 0]), f"Thru kommt am Ausgang der Buchse an ({d.hex()})")
mp.roh_aus.put_nowait(bytes([0xB2, 74, 30]))
d = b""
ende = time.time() + 3
while len(d) < 3 and time.time() < ende:
    try:
        d += os.read(haupt, 64)
    except BlockingIOError:
        time.sleep(0.02)
pruef(d == bytes([0xB2, 74, 30]), f"eigene Nachrichten der Maschine kommen am Ausgang der Buchse an ({d.hex()})")
pruef(mp.geraete().get("din_geschrieben") is not None and mp.geraete().get("din_baud"), "Geräteliste fürs Menü: Baudrate und „zuletzt geschrieben“")
fd_alt = mp.din_fd
mp.din_schliessen(fd_alt, "Probe")
pruef(mp.din_fd is None and mp.din_status == "geht nicht", "nach einem Fehler wird die Buchse geschlossen …")
mp._din_pruefen()
pruef(mp.din_fd is not None and mp.din_status == "direkt", "… und beim nächsten Nachsehen wieder geöffnet")
benutzer = maschine.tty_benutzer(maschine.DIN, ich=-1)
pruef(bool(benutzer), f"wer die Buchse offen hat, wird erkannt ({', '.join(benutzer)})")
mp.laeuft = False
os.environ["TM_KEIN_DIN"] = "1"

print("31250 Baud an der DIN-Buchse (stty kennt das nicht)")
try:
    import pty
    _haupt, _neben = pty.openpty()
    pruef(maschine.baud_setzen(_neben, 31250), "31250 Baud lassen sich über termios2 setzen (an einem Pseudo-Terminal geprobt)")
except OSError as e_:
    print("   (kein Pseudo-Terminal:", e_, ")")

# ---------- 3. Wohin darf was (JACK: ein Ausgang je Gerät) ----------
print("Rückkopplung und Spieler-Schutz")
S = maschine.geraet_schluessel
usb_ein = S(["system:midi_capture_3", "alsa_pcm:in-hw-2-0-0-Arturia-BeatStep-Pro-MIDI-1"])
usb_aus = S(["system:midi_playback_3", "alsa_pcm:out-hw-2-0-0-Arturia-BeatStep-Pro-MIDI-1"])
pruef(usb_ein == usb_aus and usb_ein, f"Ein- und Ausgang desselben USB-Geräts haben denselben Schlüssel ({usb_ein})")
pruef(S(["a2j:Neotone [24] (capture): Neotone MIDI 1"]) == S(["a2j:Neotone [24] (playback): Neotone MIDI 1"]), "… auch bei a2j-Namen")
synth = S(["alsa_pcm:out-hw-3-0-0-Streichfett-MIDI-1"])
pruef(synth != usb_ein, "verschiedene Geräte bleiben verschieden")
pruef(maschine.ist_din_name(["ttymidi:MIDI_in"]) and not maschine.ist_din_name([usb_ein]), "DIN über JACK wird erkannt")

uhr = (5, b"\xf8")
note = (7, bytes([0x92, 48, 100]))
thru = [(3, bytes([0x90, 60, 90]), usb_ein, False), (9, bytes([0x90, 62, 90]), "din-buchse", True)]
ev, n = maschine.ziel_ereignisse(usb_aus, False, [uhr, note], thru, frozenset())
pruef(bytes([0x90, 60, 90]) not in [d for _, d in ev], "Thru geht nie an das Gerät zurück, von dem es kam")
pruef(bytes([0x90, 62, 90]) in [d for _, d in ev] and n == 1, "… was von der DIN-Buchse kam, schon")
pruef([o for o, _ in ev] == sorted(o for o, _ in ev), "Ereignisse je Block in zeitlicher Folge (JACK verlangt das)")
ev, n = maschine.ziel_ereignisse(synth, False, [uhr], thru, frozenset())
pruef(n == 2 and len(ev) == 3, "ein Synth bekommt alles Weitergeleitete und den Takt")
ev, n = maschine.ziel_ereignisse(usb_aus, False, [uhr, note], thru, frozenset([usb_ein]))
pruef(ev == [uhr] and n == 0, "an ein Gerät, das selbst Noten spielt: keine Noten der Maschine, kein Thru – nur der Takt")
din = S(["ttymidi:MIDI_out"])
ev, n = maschine.ziel_ereignisse(din, True, [uhr, note], [(3, bytes([0x90, 60, 90]), S(["ttymidi:MIDI_in"]), True)],
                                 frozenset([S(["ttymidi:MIDI_in"])]))
pruef(n == 1 and note in ev, "DIN-Buchse über JACK: Eingang (Handpan) und Ausgang (Synth) sind zwei Geräte – Thru und Takt gehen hinaus")

m2 = maschine.Maschine.__new__(maschine.Maschine)
m2.noten_von = {"a": time.monotonic(), "b": time.monotonic() - maschine.Maschine.SPIELER_ZEIT - 1}
m2.spieler_neu()
pruef(m2.spieler == frozenset(["a"]), "„spielt selbst“ gilt nur für Geräte mit Noten in den letzten Minuten")

# ---------- 4. Klang-Kern: nur mithören, keine Noten nach außen ----------
print("Klang-Kern")
RATE, BLOCK = 48000, 256
k = maschine.Kern(RATE)
m3 = maschine.Maschine()
m3.kern = k
m3._sicher_voreinstellen()
m3.befehl({"c": "midi", "ein_aus": [], "aus_aus": [], "thru": False})
pruef(m3.thru is False, "die Oberfläche schaltet Thru über den Befehl „midi“")
m3.befehl({"c": "midi", "ein_aus": [], "aus_aus": []})
pruef(m3.thru is False, "… und ein älterer Befehl ohne „thru“ ändert daran nichts")
a_, b_ = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)


def rechnen(sek, midi_fn=None):
    raus, spitze = [], 0.0
    for i in range(int(sek * RATE / BLOCK)):
        for _, d in k.block(BLOCK, None, None, a_, b_, midi_fn(i) if midi_fn else []):
            raus.append(d)
        spitze = max(spitze, float(np.abs(a_).max()), float(np.abs(b_).max()))
    return raus, spitze


p = generator.erzeugen("Tekk", saat=5)
for bf in modell.befehle(p):
    m3.befehl(bf)
for t in range(modell.NT):
    m3.befehl({"c": "p", "t": t, "k": modell.PI["midich"], "v": t + 1})
m3._sicher_voreinstellen()                       # die Befehle oben laufen erst im Block; danach gilt wieder die sichere Voreinstellung
rechnen(0.5)
m3._sicher_voreinstellen()
handpan_noten = lambda i: [(0, bytes([0x90, 50 + i % 20, 110]))] if i % 8 == 0 else ([(0, bytes([0x80, 50 + (i - 4) % 20, 0]))] if i % 8 == 4 else [])  # noqa: E731
raus, spitze = rechnen(2.0, handpan_noten)
pruef(spitze < 1e-4, f"nur mithören (Voreinstellung): gespielte Noten lösen keinen Klang aus (Spitze {spitze:.5f})")
k.lib.tm_set_g(modell.GI["midi_track"], 0.0)
raus, spitze = rechnen(1.0, handpan_noten)
pruef(spitze > 1e-3, f"Gegenprobe: mit „lösen Klang aus: an“ klingt es (Spitze {spitze:.3f})")
k.lib.tm_set_g(modell.GI["midi_track"], -1.0)
k.lib.tm_play(1)
raus, _ = rechnen(3.0)
pruef(not any(d[0] & 0xF0 == 0x90 for d in raus), f"Noten nach außen aus (Voreinstellung): keine Spur-Noten am Ausgang ({len(raus)} Nachrichten, nur Takt)")
k.lib.tm_set_g(modell.GI["notes_out"], 1.0)
raus, _ = rechnen(3.0)
pruef(any(d[0] & 0xF0 == 0x90 for d in raus), "Gegenprobe: eingeschaltet kommen die Spur-Noten")
k.lib.tm_play(0)

# ---------- 5. Einmalige Umstellung der Einstellungen ----------
print("Einstellungen umstellen – genau einmal")
import tekk  # noqa: E402
alt = {"noten_senden": True, "midi_stumm": False}
pruef(tekk.midi_umstellen(alt) and alt["noten_senden"] is False and alt["midi_stumm"] is True and alt["midi_v2"] is True,
      "alte Einstellungen: Noten nach außen aus, gespielte Noten nur mithören")
alt["noten_senden"] = True                       # danach schaltet der Nutzer es selbst wieder ein
alt["midi_stumm"] = False
pruef(not tekk.midi_umstellen(alt) and alt["noten_senden"] is True and alt["midi_stumm"] is False, "… danach gilt, was eingestellt ist")
e = tekk.json_laden(TMP + "/fehlt.json", tekk.STANDARD)
pruef(e["noten_senden"] is False and e["midi_stumm"] is True and e["midi_thru"] is True, "Voreinstellung: Thru an, nur mithören, keine Noten nach außen")

# ---------- 6. Kanäle frei wählbar (1.07): Filter und Umschreiben ----------
print("MIDI-Thru-Kanäle: Kanal rein (Filter), Kanal raus (umschreiben)")
U = maschine.thru_umschreiben
offen = {}
pruef(U(bytes([0x93, 60, 100]), 0, 0, offen) == bytes([0x93, 60, 100]), "alle / wie gekommen: unverändert")
pruef(U(bytes([0x83, 60, 0]), 0, 0, offen) == bytes([0x83, 60, 0]) and not offen, "… Note aus ebenso, nichts bleibt offen")
pruef(U(bytes([0x91, 60, 100]), 1, 0, {}) is None, "Kanal rein 1: Kanal 2 wird nicht weitergeleitet")
pruef(U(bytes([0xB0, 7, 90]), 1, 0, {}) == bytes([0xB0, 7, 90]), "Kanal rein 1: Kanal 1 geht weiter")
pruef(U(bytes([0xE5, 0, 64]), 16, 0, {}) is None and U(bytes([0xEF, 0, 64]), 16, 0, {}) == bytes([0xEF, 0, 64]), "Kanal rein 16 passt genau auf Kanal 16")
offen = {}
pruef(U(bytes([0x90, 57, 100]), 0, 5, offen) == bytes([0x94, 57, 100]), "Handpan Kanal 1 → Streichfett Kanal 5: Note an")
pruef(U(bytes([0x80, 57, 0]), 0, 5, offen) == bytes([0x84, 57, 0]), "… Note aus")
pruef(U(bytes([0x90, 59, 100]), 0, 5, offen) == bytes([0x94, 59, 100]) and U(bytes([0x90, 59, 0]), 0, 5, offen) == bytes([0x94, 59, 0]),
      "… Note an mit Anschlag 0 (= Note aus)")
pruef(U(bytes([0xB0, 74, 30]), 0, 5, offen) == bytes([0xB4, 74, 30]), "… CC")
pruef(U(bytes([0xE0, 0, 96]), 0, 5, offen) == bytes([0xE4, 0, 96]), "… Pitchbend")
pruef(U(bytes([0xC0, 7]), 0, 5, offen) == bytes([0xC4, 7]) and U(bytes([0xD0, 50]), 0, 5, offen) == bytes([0xD4, 50]), "… Programmwechsel und Druck (2 Bytes)")
pruef(U(bytes([0x92, 40, 100]), 3, 5, offen) == bytes([0x94, 40, 100]) and U(bytes([0x93, 40, 100]), 3, 5, offen) is None, "Filter und Umschreiben zusammen")
offen = {}
U(bytes([0x90, 62, 100]), 0, 5, offen)
pruef(U(bytes([0x80, 62, 0]), 0, 7, offen) == bytes([0x84, 62, 0]), "Kanal raus während einer Note umgestellt: Note aus geht dorthin, wo Note an war (nichts hängt)")
U(bytes([0x90, 63, 100]), 0, 0, offen)
pruef(U(bytes([0x80, 63, 0]), 2, 0, offen) == bytes([0x80, 63, 0]), "Kanal rein während einer Note umgestellt: Note aus kommt trotzdem durch")
offen = {}
for i in range(2000):
    U(bytes([0x90 | (i % 16), (i // 16) % 128, 100]), 0, 0, offen)
pruef(len(offen) <= 513, f"offene Noten wachsen nie unbegrenzt ({len(offen)})")
pruef(maschine.thru_kanal_text(0, 4) == "Kanal 1 → 5" and maschine.thru_kanal_text(0, 0) == "Kanal 1", "Anzeige „Kanal 1 → 5“")

print("Kanäle über den Befehl „midi“")
m4 = m3                                           # braucht einen Kern
m4.befehl({"c": "midi", "ein_aus": [], "aus_aus": [], "thru": True, "thru_rein": 1, "thru_raus": 5})
pruef(m4.thru_rein == 1 and m4.thru_raus == 5, "die Oberfläche schickt Kanal rein / raus")
m4.befehl({"c": "midi", "ein_aus": [], "aus_aus": []})
pruef(m4.thru_rein == 1 and m4.thru_raus == 5, "… ein älterer Befehl ohne Kanäle ändert nichts")
m4.befehl({"c": "midi", "ein_aus": [], "aus_aus": [], "thru_rein": 99, "thru_raus": "x"})
pruef(m4.thru_rein == 0 and m4.thru_raus == 5, "… Unsinn wird zu „alle“ bzw. ignoriert, nie ein Absturz")

print("DIN rein → DIN raus mit Kanal 1 → 5 (Lese-Faden, Attrappe)")
m5 = maschine.Maschine()
m5.thru_rein, m5.thru_raus = 1, 5
g5, b5 = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
m5.din_fd = b5.fileno()
m5.din_status = "direkt"
threading.Thread(target=m5._din_lesen, args=(m5.din_fd,), daemon=True).start()
threading.Thread(target=m5._din_schreiben, args=(m5.din_fd,), daemon=True).start()
t0 = time.time()
g5.sendall(bytes([0x90, 57, 100, 59, 100,            # Kanal 1, Running Status
                  0x91, 30, 100,                     # Kanal 2 → gefiltert
                  0xB0, 1, 64, 0xE0, 0, 80, 0xF8,    # CC, Pitchbend, Clock
                  0x80, 57, 0, 59, 0]))              # Note aus mit Running Status
soll5 = [bytes([0x94, 57, 100]), bytes([0x94, 59, 100]), bytes([0xB4, 1, 64]), bytes([0xE4, 0, 80]), bytes([0x84, 57, 0]), bytes([0x84, 59, 0])]
d = lesen_bis(g5, 18)
dauer = time.time() - t0
warten_bis(lambda: m5.thru_letzt is not None and m5.thru_letzt[0][0] & 0xF0 == 0x80)
teile, grund = zerlegen(d)
pruef(teile == soll5, f"nur Kanal 1, umgeschrieben auf Kanal 5, jede Nachricht mit Statusbyte ({d.hex()}) {grund}")
pruef(dauer < 0.5, f"ohne spürbare Verzögerung ({dauer * 1000:.0f} ms in der Attrappe)")
st = m5.geraete()
pruef(st.get("thru_letzt") and st["thru_letzt"][2] == "Kanal 1 → 5", f"Geräteliste: „Kanal 1 → 5“ für die Anzeige ({st.get('thru_letzt')})")
pruef(len([x for x in m5.roh_ein if maschine.kanal_nachricht(x)]) == 7, "die Maschine selbst hört alles wie gekommen (auch Kanal 2, für Gehört/Tonart)")
m5.laeuft = False
g5.close()

print("über JACK: Ziel-Ereignisse mit umgeschriebenem Kanal")
w = maschine.thru_umschreiben(bytes([0x90, 60, 90]), 0, 5, {})
ev, n = maschine.ziel_ereignisse(synth, False, [uhr], [(3, w, usb_ein, False)], frozenset())
pruef(n == 1 and (3, bytes([0x94, 60, 90])) in ev, "der Synth an USB/JACK bekommt Kanal 5")

print("Einstellungen bleiben nach Neustart")
e = tekk.json_laden(TMP + "/fehlt2.json", tekk.STANDARD)
pruef(e["thru_rein"] == 0 and e["thru_raus"] == 0, "Voreinstellung: alle Kanäle, wie gekommen")
e["thru_rein"], e["thru_raus"], e["midi_kanal"] = 1, 5, 3
tekk.json_speichern(TMP + "/kanal.json", e)
tekk.schreiben_abwarten()
e2 = tekk.json_laden(TMP + "/kanal.json", tekk.STANDARD)
pruef(e2["thru_rein"] == 1 and e2["thru_raus"] == 5 and e2["midi_kanal"] == 3, "nach dem Neustart wieder Kanal 1 → 5, gespielte Noten Kanal 3")
pruef(tekk.kanal_zahl("x") == 0 and tekk.kanal_zahl(17) == 0 and tekk.kanal_zahl(16) == 16, "kaputte Werte in der Datei → „alle“")
pruef(tekk.kanal_text(0, "wie gekommen") == "wie gekommen" and tekk.kanal_text(5, "alle") == "Kanal 5", "Menütexte")
pruef(modell.SPUR_REGLER["midich"][1:3] == (0, 16) and modell.SPUR_REGLER["midich"][4](0) == "aus", "Spuren nach außen: MIDI-Kanal raus aus / 1–16")

print()
if fehler:
    print(f"{len(fehler)} Fehler")
    sys.exit(1)
print("MIDI-Thru: alles in Ordnung")
os._exit(0)
