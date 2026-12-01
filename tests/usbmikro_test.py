#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""USB-Mikros ohne Zynthian: ein nachgestelltes /proc/asound mit typischen Mikros (Stereo-Mikro mit 48 kHz, billiges Mikro mit nur
16 kHz, Mikro mit Ratenbereich, Podcast-Mikro mit 24 Bit / 4 Kanälen, Headset ohne stream0), dazu ein DJ-Pult ohne Aufnahme und
die Karte des Ton-Servers. Geprüft: richtige Auswahl, passende Startbefehle, Ausweichwege, Pegel, Aus-/Einstecken, Neustart."""
import os
import stat
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-usb-")
ASOUND, PROC, BIN = os.path.join(TMP, "asound"), os.path.join(TMP, "proc"), os.path.join(TMP, "bin")
for d in (ASOUND, PROC, BIN):
    os.makedirs(d)
LOG = os.path.join(TMP, "aufrufe.log")


def skript(name, rumpf):
    p = os.path.join(BIN, name)
    with open(p, "w") as f:
        f.write("#!/bin/sh\necho \"$(basename $0) $*\" >> " + LOG + "\n" + rumpf)
    os.chmod(p, os.stat(p).st_mode | stat.S_IEXEC)
    return p


# die Brücke: läuft, solange nichts anderes gesagt ist; „-r 16000“ geht bei diesem Gerät nicht (wie manche Billig-Mikros, die
# ihre Rate falsch melden) → sofort Ende, dann muss die nächste Einstellung kommen
ZITA = skript("zita-a2j", 'case "$*" in *"-r 16000"*) exit 1;; esac\nexec sleep 300\n')
ALSA = skript("alsa_in", "exec sleep 300\n")
AMIX = skript("amixer", '''case "$*" in *scontents*) cat <<'X'
Simple mixer control 'Mic',0
  Capabilities: cvolume cvolume-joined cswitch cswitch-joined
  Capture channels: Mono
  Limits: Capture 0 - 16
  Mono: Capture 0 [0%] [0.00dB] [off]
Simple mixer control 'Auto Gain Control',0
  Capabilities: pswitch pswitch-joined
Simple mixer control 'Speaker',0
  Capabilities: pvolume pswitch
X
;; esac
''')
os.environ.update(TM_ASOUND=ASOUND, TM_PROC=PROC, TM_ZITA=ZITA, TM_ALSA_IN=ALSA, TM_AMIXER=AMIX)

import usbmikro  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


STREAM = {
    "Microphone": """Blue Microphones Yeti Stereo Microphone at usb-xhci-hcd.1-1, full speed : USB Audio

Playback:
  Status: Stop
  Interface 1
    Altset 1
    Format: S16_LE
    Channels: 2
    Rates: 48000

Capture:
  Status: Stop
  Interface 2
    Altset 1
    Format: S16_LE
    Channels: 2
    Endpoint: 0x82 (2 IN) (ASYNC)
    Rates: 48000
""",
    "Device": """C-Media USB PnP Sound Device at usb-xhci-hcd.0-2, full speed : USB Audio

Capture:
  Status: Stop
  Interface 2
    Altset 1
    Format: S16_LE
    Channels: 1
    Endpoint: 0x82 (2 IN) (SYNC)
    Rates: 16000, 44100
""",
    "USBMIC": """Generic USB MIC at usb-xhci-hcd.0-3, full speed : USB Audio

Capture:
  Status: Stop
  Interface 1
    Altset 1
    Format: S16_LE
    Channels: 1
    Rates: 8000 - 48000 (continuous)
""",
    "PodMic": """Zoom PodTrak at usb-xhci-hcd.1-2, high speed : USB Audio

Capture:
  Status: Stop
  Interface 2
    Altset 1
    Format: S24_3LE
    Channels: 4
    Rates: 44100, 48000
  Interface 2
    Altset 2
    Format: S16_LE
    Channels: 2
    Rates: 44100, 48000
""",
    "ChatHeadset": "",                  # Headset ohne stream0 – nur pcm0c
    "DDJ400": """Pioneer DDJ-400 at usb-xhci-hcd.1-4, high speed : USB Audio

Playback:
  Status: Stop
  Interface 1
    Altset 1
    Format: S24_3LE
    Channels: 4
    Rates: 44100
""",
}
NAMEN = {"Microphone": "Yeti Stereo Microphone", "Device": "USB PnP Sound Device", "USBMIC": "USB MIC", "PodMic": "PodTrak",
         "ChatHeadset": "USB Headset", "DDJ400": "DDJ-400"}


def karten_schreiben(ids):
    z = [" 0 [sndrpihifiberry]: HifiberryDacp - snd_rpi_hifiberry_dacplusadcpro", "                      snd_rpi_hifiberry"]
    for d in os.listdir(ASOUND):
        if d.startswith("card") and d[4:].isdigit() and d != "card0":
            import shutil
            shutil.rmtree(os.path.join(ASOUND, d))
    for i, kid in enumerate(ids, start=1):
        z.append(f" {i} [{kid:<15}]: USB-Audio - {NAMEN[kid]}")
        z.append(f"                      {NAMEN[kid]} at usb-xhci")
        o = os.path.join(ASOUND, f"card{i}")
        os.makedirs(o)
        open(os.path.join(o, "usbid"), "w").write("1234:5678\n")
        if STREAM[kid]:
            open(os.path.join(o, "stream0"), "w").write(STREAM[kid])
        if kid == "ChatHeadset":
            os.makedirs(os.path.join(o, "pcm0c"))
            os.makedirs(os.path.join(o, "pcm0p"))
    os.makedirs(os.path.join(ASOUND, "card0"), exist_ok=True)
    open(os.path.join(ASOUND, "cards"), "w").write("\n".join(z) + "\n")


# Der Ton-Server läuft mit der Karte des Zynthian
os.makedirs(os.path.join(PROC, "4242"))
open(os.path.join(PROC, "4242", "cmdline"), "w").write("\0".join(["/usr/local/bin/jackd", "-P", "70", "-s", "-d", "alsa", "-d",
                                                                  "hw:sndrpihifiberry", "-r", "48000", "-p", "256"]) + "\0")

# ---- Lesen ----
pruef(usbmikro.raten_lesen("Rates: 44100, 48000") == {44100, 48000}, "Raten als Liste")
pruef(usbmikro.raten_lesen("Rates: 8000 - 48000 (continuous)") == (8000, 48000), "Raten als Bereich")
pruef(usbmikro.raten_lesen("Rates: 48000") == {48000}, "eine einzige Rate")
pod = usbmikro.stream_lesen(STREAM["PodMic"])
pruef([(a["format"], a["kanaele"]) for a in pod] == [("S24_3LE", 4), ("S16_LE", 2)], f"zwei Einstellungen eines Podcast-Mikros ({pod})")
pruef(usbmikro.stream_lesen(STREAM["DDJ400"]) == [], "DJ-Pult: keine Aufnahme")
pruef(usbmikro.waehlen(pod)[0] == (48000, 2), f"Podcast-Mikro: 48 kHz mit 2 Kanälen statt 4 ({usbmikro.waehlen(pod)[0]})")
pruef(usbmikro.waehlen(usbmikro.stream_lesen(STREAM["Device"]))[0] == (44100, 1), "Billig-Mikro: 44,1 kHz statt 16 kHz")
pruef(usbmikro.waehlen(usbmikro.stream_lesen(STREAM["USBMIC"]))[0] == (48000, 1), "Ratenbereich: 48 kHz")
pruef(usbmikro.jack_karten() == {"sndrpihifiberry"}, f"Karte des Ton-Servers erkannt ({usbmikro.jack_karten()})")

karten_schreiben(["Microphone", "Device", "USBMIC", "PodMic", "ChatHeadset", "DDJ400"])
gefunden = [k["id"] for k in usbmikro.mikros()]
pruef(gefunden == ["Microphone", "Device", "USBMIC", "PodMic", "ChatHeadset"], f"fünf Mikros, kein DJ-Pult, nicht die eigene Karte ({gefunden})")
pruef(all(k["name"] and "USB-Audio" not in k["name"] for k in usbmikro.karten()[1:]), "Namen ohne Treiber-Bezeichnung")

# ---- Wache ----
meldungen, verbunden, getrennt = [], [], []
w = usbmikro.Wache(melden=meldungen.append, verbinden=lambda n, c: (verbunden.append((n, c)), True)[1], trennen=getrennt.append)
w.tick()
time.sleep(1.2)
w.tick()
st = {g["id"]: g for g in w.zustand()}
pruef(len(st) == 5 and all(g["status"] == "läuft" for g in st.values()), "alle fünf Mikros laufen: " + ", ".join(f"{k} {g['status']}" for k, g in st.items()))
befehle = {g["id"]: g["befehl"] for g in w.geraete.values()}
pruef(befehle["Microphone"][:1] == [ZITA] and "-c" in befehle["Microphone"] and befehle["Microphone"][befehle["Microphone"].index("-c") + 1] == "2",
      "Stereo-Mikro: zita-a2j mit 2 Kanälen")
pruef("hw:CARD=Microphone,DEV=0" in befehle["Microphone"], "Gerät über seinen Namen angesprochen (bleibt beim Umstecken gleich)")
pruef(befehle["Device"][befehle["Device"].index("-r") + 1] == "44100", "Billig-Mikro mit 44,1 kHz gestartet")
pruef(dict(verbunden).get("usbmikro-PodMic") == 2 and dict(verbunden).get("usbmikro-USBMIC") == 1, f"Ports verbunden ({verbunden})")
pruef(any("erkannt" in m for m in meldungen) and any("bereit" in m for m in meldungen), "Meldungen: erkannt und bereit")
aufrufe = open(LOG).read()
pruef("sset Mic,0 80% cap" in aufrufe and "Auto Gain" not in aufrufe.split("scontents")[-1] and "Speaker" not in aufrufe,
      "Aufnahme-Regler aufgedreht und eingeschaltet, Lautsprecher und Auto-Gain nicht angerührt")

# Ausweichweg: ein Mikro, das nur 16 kHz meldet und bei 16 kHz nicht startet → nächste Einstellung
STREAM["Nur16"] = STREAM["Device"].replace("Rates: 16000, 44100", "Rates: 16000")
NAMEN["Nur16"] = "Cheap Mic"
karten_schreiben(["Microphone", "Nur16"])
w.tick()
pruef("Device" not in {g["id"] for g in w.zustand()} and any("ausgesteckt" in m for m in meldungen), "Ausstecken erkannt")
for _ in range(4):
    time.sleep(1.2)
    w.tick()
g16 = w.geraete["Nur16"]
pruef(g16["versuch"] >= 1 and g16["status"] in ("läuft", "startet"), f"16-kHz-Mikro: nach dem Fehlstart die nächste Einstellung ({g16['text']}, Versuch {g16['versuch']})")

# Absturz der Brücke nach längerem Lauf → dieselbe Einstellung neu
gy = w.geraete["Microphone"]
gy["seit"] -= 60
gy["proc"].kill()
gy["proc"].wait()
w.tick()
pruef(gy["proc"] is not None and gy["proc"].poll() is None and gy["versuch"] == 0, "abgestürzte Brücke startet mit derselben Einstellung neu")
pruef("usbmikro-Microphone" in getrennt, "vorher getrennt")

# abschalten je Gerät und ganz
w.aus = {"Microphone"}
w.tick()
pruef(w.geraete["Microphone"]["status"] == "aus" and w.geraete["Microphone"]["proc"] is None, "einzelnes Mikro abschaltbar")
w.aus = set()
w.tick()
time.sleep(1.2)
w.tick()
pruef(w.geraete["Microphone"]["status"] == "läuft", "wieder eingeschaltet")
w.an = False
w.tick()
pruef(all(g["proc"] is None for g in w.geraete.values()), "alle USB-Mikros abschaltbar")
w.an = True

# ohne Hilfsprogramm: klare Meldung statt Absturz
os.environ["TM_ZITA"] = usbmikro.ZITA = os.path.join(BIN, "gibtsnicht")
usbmikro.ALSA_IN = os.path.join(BIN, "gibtsauchnicht")
w2 = usbmikro.Wache()
w2.tick()
pruef(all(g["status"] == "fehlt" for g in w2.zustand()), "ohne zita-a2j und alsa_in: „Hilfsprogramm fehlt“")
w.ende()
w2.ende()

# nur alsa_in da (zita fehlt): geht auch
usbmikro.ALSA_IN = ALSA
w3 = usbmikro.Wache(verbinden=lambda n, c: True)
w3.tick()
pruef(all(g["befehl"][0] == ALSA for g in w3.geraete.values()), "ohne zita-a2j: alsa_in")
w3.ende()

if fehler:
    print(f"USB-Mikro-Test: {len(fehler)} Fehler")
    sys.exit(1)
print("USB-Mikro-Test: alles in Ordnung")
