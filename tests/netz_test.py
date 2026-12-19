#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WLAN am Gerät (netz.py, netzwahl.py) mit einer nachgestellten nmcli (tests/nmcli_attrappe.py):
Stand und IP, Suchen, Verbinden (neu mit Passwort, gespeichert, offen), falsches Passwort, Netz weg, Zeitüberschreitung,
Rückfall aufs vorige Netz, nie das aktive Netz löschen, Passwort nie im Protokoll – und die Oberfläche wartet nie:
Menü-Zeile, WLAN-Liste, Bildschirm-Tastatur, Tastenlicht, Fernbedienung.   python3 tests/netz_test.py"""
import json
import os
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-netz-")
ZUSTAND = TMP + "/nmcli.json"
os.environ["TM_KEIN_JACK_SUCHEN"] = "1"
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1", TM_KEINE_BERICHTE="1",
                  ZG_NMCLI=os.path.join(HIER, "nmcli_attrappe.py"), NMCLI_ZUSTAND=ZUSTAND, TM_NETZ_ZEIT="2", TM_NETZ_PUFFER="1.5", ZS_WLAN_ZEIT="2", ZS_WLAN_PUFFER="1.5",
                  TM_SYS_NET=TMP + "/net", ZS_SYS_NET=TMP + "/net", ZS_AUFTRITT=TMP + "/auftritt", ZS_DT_MARKE=TMP + "/dt.laeuft", ZS_DT_STOPP=TMP + "/dt.stopp")

os.makedirs(TMP + "/net/eth0")                                   # LAN-Anschluss nachgebaut: zuerst ohne Kabel
open(TMP + "/net/eth0/carrier", "w").write("0\n")

PW_HEIM, PW_NEU = "heimgeheim1", "Tanz!Gans#2026"
GRUND = {"geraete": [{"dev": "wlan0", "typ": "wifi", "ip": "192.168.178.42"}, {"dev": "eth0", "typ": "ethernet", "ip": "10.0.0.5"}],
         "funk": [{"ssid": "Heimnetz", "signal": 72, "sicherheit": "WPA2", "passwort": PW_HEIM},
                  {"ssid": "Proberaum", "signal": 81, "sicherheit": "WPA1 WPA2", "passwort": PW_NEU},
                  {"ssid": "Café: offen", "signal": 40, "sicherheit": ""},
                  {"ssid": "Firma", "signal": 50, "sicherheit": "WPA2 802.1X"},
                  {"ssid": "Bühne", "signal": 20, "sicherheit": "WPA2", "passwort": "buehne12345"}],
         "profile": [{"name": "Heimnetz", "uuid": "11111111-1111-1111-1111-111111111111", "ssid": "Heimnetz", "psk": PW_HEIM, "auto": True, "prio": 3},
                     {"name": "Bühne", "uuid": "22222222-2222-2222-2222-222222222222", "ssid": "Bühne", "psk": "buehne12345", "auto": True, "prio": 1},
                     {"name": "Weit weg", "uuid": "33333333-3333-3333-3333-333333333333", "ssid": "Weit weg", "psk": "irgendwas1", "auto": True, "prio": 2}],
         "aktiv": "11111111-1111-1111-1111-111111111111"}
HEIM = GRUND["aktiv"]


def zustand(**mehr):
    z = json.loads(json.dumps(GRUND))
    z.update(mehr)
    with open(ZUSTAND, "w", encoding="utf-8") as f:
        json.dump(z, f)


def lesen():
    with open(ZUSTAND, encoding="utf-8") as f:
        return json.load(f)


fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


zustand()
import netz  # noqa: E402

print("netz.py – direkt")
st = netz.stand()
pruef(st["da"] and st["wlan"] and st["wlan"]["ssid"] == "Heimnetz" and st["wlan"]["signal"] == 72, f"Stand: verbunden mit Heimnetz, Signal 72 % ({st.get('wlan')})")
pruef(st["ip"] == "192.168.178.42", f"IP-Adresse des WLAN ({st['ip']})")
nah = netz.in_der_naehe()
pruef([n["ssid"] for n in nah][:2] == ["Proberaum", "Heimnetz"], "In der Nähe: stärkstes zuerst")
pruef(next(n for n in nah if n["ssid"] == "Café: offen")["art"] == "offen", "offenes Netz erkannt (Doppelpunkt im Namen geht)")
pruef(next(n for n in nah if n["ssid"] == "Firma")["art"] == "firma", "Firmen-Netz (802.1X) erkannt")
pruef(netz.sicherheit_art("WPA3") == "wpa3" and netz.sicherheit_art("WPA2 WPA3") == "wpa", "WPA3 nur dort als SAE, wo es kein WPA2 gibt")

# neues Netz mit richtigem Passwort
e = netz.verbinden("Proberaum", PW_NEU, "WPA1 WPA2")
z = lesen()
neu = next((p for p in z["profile"] if p["ssid"] == "Proberaum"), None)
pruef(e["ok"] and "192.168.178.42" in e["text"], f"neues Netz mit Passwort: verbunden ✓ IP ({e['text']})")
pruef(neu and z["aktiv"] == neu["uuid"], "das neue Netz ist jetzt aktiv")
pruef(neu and neu["auto"] and neu["prio"] > 3 and neu.get("retries") == 0, "danach: verbindet von selbst, höchste Priorität, gibt nie auf")
pruef(any(p["uuid"] == HEIM for p in z["profile"]), "das vorige Netz bleibt gespeichert")
pruef(not z.get("aktives_geloescht"), "das aktive Netz wurde nie gelöscht")

# falsches Passwort: neues Profil wieder weg, zurück aufs vorige
zustand()
e = netz.verbinden("Proberaum", "ganzfalsch99", "WPA2")
z = lesen()
pruef(not e["ok"] and e["grund"] == "passwort" and "Passwort falsch" in e["text"], f"falsches Passwort erkannt ({e['text']})")
pruef(z["aktiv"] == HEIM and "zurück bei „Heimnetz“" in e["text"], "Rückfall: wieder mit Heimnetz verbunden")
pruef(not any(p["ssid"] == "Proberaum" for p in z["profile"]), "das nicht funktionierende neue Profil ist wieder weg")
pruef(not z.get("aktives_geloescht") and len(z["profile"]) == 3, "kein anderes Profil gelöscht")
pruef("ganzfalsch99" not in json.dumps(e), "das Passwort steht nicht im Ergebnis")

# gespeichertes, aber nicht erreichbares Netz
zustand()
e = netz.verbinden("Weit weg")
pruef(not e["ok"] and e["grund"] == "weg" and "nicht erreichbar" in e["text"], f"Netz nicht erreichbar ({e['text']})")
pruef(lesen()["aktiv"] == HEIM, "Rückfall aufs Heimnetz")

# Zeitüberschreitung
zustand(haengen="Bühne")
t0 = time.monotonic()
e = netz.verbinden("Bühne")
dauer = time.monotonic() - t0
pruef(not e["ok"] and e["grund"] == "zeit", f"Zeitüberschreitung erkannt ({e['text']})")
pruef(dauer < netz.ZEIT + netz.PUFFER + 3, f"bricht nach der Zeitgrenze ab ({dauer:.1f} s)")
pruef(lesen()["aktiv"] == HEIM and "zurück bei" in e["text"], "nach der Zeitüberschreitung zurück aufs Heimnetz")
pruef(any(p["ssid"] == "Bühne" for p in lesen()["profile"]), "ein gespeichertes Netz wird bei einem Fehlschlag nicht gelöscht")

# gespeichertes Netz, offenes Netz, kurze Passwörter, Firmen-Netz
zustand()
e = netz.verbinden("Bühne")
pruef(e["ok"] and lesen()["aktiv"] == "22222222-2222-2222-2222-222222222222", "gespeichertes Netz: verbindet ohne Passwort")
zustand()
e = netz.verbinden("Café: offen", None, "")
pruef(e["ok"] and any(p["ssid"] == "Café: offen" for p in lesen()["profile"]), "offenes Netz: verbunden und gespeichert")
zustand()
e = netz.verbinden("Proberaum", "kurz", "WPA2")
pruef(not e["ok"] and e["grund"] == "kurz" and not any(a[:2] == ["con", "add"] for a in lesen().get("aufrufe", [])), "zu kurzes Passwort: gar nicht erst versucht")
e = netz.verbinden("Firma", "langgenug1", "WPA2 802.1X")
pruef(not e["ok"] and e["grund"] == "firma", "Firmen-Netz: sagt, dass es hier nicht geht")
e = netz.verbinden("Heimnetz")
pruef(e["ok"] and "schon verbunden" in e["text"], "schon verbunden: nichts tun")
alt_nm = netz.NMCLI
netz.NMCLI = "/gibt/es/nicht/nmcli"
pruef(netz.stand()["da"] is False and netz.verbinden("X", None)["grund"] == "fehlt", "ohne nmcli: klare Meldung, kein Absturz")
netz.NMCLI = alt_nm

print("Verwalter – Hintergrund-Faden")
zustand(schlaf=0.4)
prot = []
v = netz.Verwalter(prot.append)
t0 = time.monotonic()
v.suchen()
pruef(time.monotonic() - t0 < 0.05 and v.arbeit == "sucht", f"Suchen kehrt sofort zurück ({(time.monotonic() - t0) * 1000:.0f} ms)")
pruef(not v.verbinden("Proberaum", PW_NEU), "während gesucht wird, startet nichts Zweites")
while v.beschaeftigt():
    time.sleep(0.05)
pruef([n["ssid"] for n in v.naehe][:3] == ["Heimnetz", "Bühne", "Proberaum"], f"sortiert: verbunden, gespeichert, dann Signal ({[n['ssid'] for n in v.naehe]})")
zustand(schlaf=0.2)
t0 = time.monotonic()
v.verbinden("Proberaum", PW_NEU, "WPA2")
pruef(time.monotonic() - t0 < 0.05 and v.arbeit == "verbindet", "Verbinden kehrt sofort zurück")
while v.beschaeftigt():
    time.sleep(0.05)
pruef(v.ergebnis and v.ergebnis["ok"], f"Ergebnis liegt bereit ({v.ergebnis and v.ergebnis['text']})")
pruef(any(n["ssid"] == "Proberaum" and n["verbunden"] for n in v.naehe), "die Liste zeigt das neue Netz gleich als verbunden")
pruef(prot and not any(PW_NEU in p for p in prot), "Protokoll erwähnt das Netz, aber nie das Passwort")
pruef(PW_NEU not in json.dumps(v.fuer_handy(), ensure_ascii=False), "Handy-Stand enthält kein Passwort")

print("Oberfläche")
zustand(schlaf=0.25)
import pygame  # noqa: E402

import ansichten  # noqa: E402
import fern  # noqa: E402
import netzwahl  # noqa: E402
import steuerung as ST  # noqa: E402
import tekk  # noqa: E402

app = tekk.App()
langsam = []


def runde(n=1):
    for _ in range(n):
        t = time.monotonic()
        app.meldungen()
        app.ereignisse()
        app.schritt_zeit()
        ansichten.zeichnen(app)
        pygame.display.flip()
        d = time.monotonic() - t
        if d > 0.25:
            langsam.append(d)


def tt(name):
    t = time.monotonic()
    app.taste(name, True)
    app.taste(name, False)
    d = time.monotonic() - t
    if d > 0.1:
        langsam.append(d)


def warten(bed, sek=20):
    t0 = time.monotonic()
    while not bed() and time.monotonic() - t0 < sek:
        runde()
        time.sleep(0.03)
    return bed()


def licht(t):
    return ST.karte(app)[1][t]


app.menue_alles()
i = next((i for i, z in enumerate(app.liste.zeilen) if z.get("kennung") == "wlan"), None)
gk = next((j for j, z in enumerate(app.liste.zeilen) if z.get("kopf") and z.get("text") == "Gerät"), -1)
pruef(i is not None and i == gk + 1, "Menü → Gerät: erste Zeile „WLAN und Netzwerk“")
pruef(warten(lambda: "Heimnetz" in netzwahl.kurz_text(app)), f"die Zeile zeigt Netz, Signal und IP ({netzwahl.kurz_text(app)})")
app.liste.wahl = i
tt("SEL")
pruef(isinstance(app.liste, netzwahl.WlanListe), "antippen öffnet die WLAN-Liste (eine Ebene tief)")
pruef(app.netz.arbeit == "sucht", "beim Öffnen wird gleich gesucht")
runde()
pruef(licht("UP")[1] != ST.AUS and licht("DOWN")[1] != ST.AUS and licht("SEL")[1] == ST.GRUEN and licht("BACK")[1] == ST.ROT, "Licht: ▲ ▼ SEL BACK leuchten")
pruef(licht("LEFT")[1] == ST.AUS and licht("RIGHT")[1] == ST.AUS, "Licht: ← → aus (nichts zum Drehen)")
pruef(warten(lambda: not app.netz.beschaeftigt() and any(z.get("kennung") == "netz:Proberaum" for z in app.liste.zeilen)), "Netze in der Nähe erscheinen")
kenn = [z.get("kennung") for z in app.liste.zeilen]
pruef(kenn[:3] == ["lan", "stand", "ip"] and "suchen" in kenn and kenn.index("suchen") < kenn.index("netz:Heimnetz"),
      "Aufbau: LAN, verbunden mit …, IP, ↻ Suchen, dann die Netze")
pruef(app.liste.zeilen[0]["text"] == "LAN: kein Kabel", f"oben: LAN ohne Kabel ({app.liste.zeilen[0]['text']})")
for _n, _w in (("carrier", "1"), ("speed", "1000"), ("ip4", "10.0.0.5")):           # Kabel einstecken
    os.makedirs(TMP + "/net/eth0", exist_ok=True)
    open(TMP + "/net/eth0/" + _n, "w").write(_w + "\n")
netzwahl._lan["zeit"] = -9.0
runde()
pruef(app.liste.zeilen[0]["text"] == "LAN: verbunden · IP 10.0.0.5 · 1000 Mbit/s", f"Kabel gesteckt: Zeile von selbst neu ({app.liste.zeilen[0]['text']})")
pruef(netzwahl.kurz_text(app).startswith("LAN 10.0.0.5 · Heimnetz"), f"Menü-Wert mit LAN ({netzwahl.kurz_text(app)})")
open(TMP + "/net/eth0/carrier", "w").write("0\n")
netzwahl._lan["zeit"] = -9.0
runde()
pruef(app.liste.zeilen[0]["text"] == "LAN: kein Kabel" and "LAN" not in netzwahl.kurz_text(app), "Kabel gezogen: kein Kabel")
kenn = [z.get("kennung") for z in app.liste.zeilen]
ipz = app.liste.zeilen[2]
pruef("192.168.178.42" in ipz["text"] and ipz.get("groesse", 16) > 16, "IP-Adresse groß")
foto = os.environ.get("TM_FOTOS")
if foto:
    os.makedirs(foto, exist_ok=True)
    pygame.image.save(app.s, os.path.join(foto, "wlan-liste.png"))

# geschütztes neues Netz → Bildschirm-Tastatur
app.liste.wahl = kenn.index("netz:Proberaum")
tt("SEL")
zw = app.liste
pruef(isinstance(zw, netzwahl.Tastatur) and zw.ssid == "Proberaum", "geschütztes Netz: die Bildschirm-Tastatur geht auf")
runde()
pruef(licht("RIGHT")[1] != ST.GRUEN, "Verbinden-Taste noch nicht grün (Passwort zu kurz)")
pruef(licht("LEFT")[0] == "löschen" and licht("SEL")[0] == "Taste tippen" and licht("BACK")[1] == ST.ROT, "Licht der Tastatur: SEL, ←, BACK")
pruef(licht("PLAY")[0] == "Start/Stop" and licht("STOP")[0] == "Stop", "PLAY und STOP bleiben in der Hand")
mass = min(r.w for r in zw.tasten_orte.values()), min(r.h for r in zw.tasten_orte.values())
pruef(mass[0] >= 50 * app.b / 800 and mass[1] >= 60 * app.b / 800, f"fingergroße Tasten ({mass[0]}×{mass[1]} Punkte)")


def finger(name):
    """eine Taste der Bildschirm-Tastatur mit dem Finger (Maus) antippen"""
    runde()
    ort = next(r for (ri, si), r in zw.tasten_orte.items() if zw.reihen()[ri][si][0] == name)
    for art in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
        pygame.event.post(pygame.event.Event(art, button=1, pos=ort.center))
    runde()


def tippe(text):
    """per Finger: Lage (123, #+=, abc) und ⇧ umschalten wie ein Mensch"""
    for c in text:
        ziel = next(lg for lg in ("abc", "123", "#+=") if c == " " or any(n == c or n == c.lower() for reihe in netzwahl.LAGEN[lg] for n, _ in reihe))
        while zw.lage != ziel:
            weg = [n for reihe in zw.reihen() for n, _ in reihe if n in ("abc", "123", "#+=")]
            finger(ziel if ziel in weg else "123")
        if c.isalpha() and c.isupper() != bool(zw.gross):
            finger("⇧")
        finger("Leertaste" if c == " " else (c.lower() if c.isalpha() else c))


def drehtippe(text):
    """nur mit Drehreglern und SEL: Regler 1 sucht die Taste, Regler 2 die Reihe"""
    for c in text:
        name = c.lower() if c.isalpha() else c
        while True:
            lage_namen = [n for reihe in zw.reihen() for n, _ in reihe]
            if name in lage_namen:
                break
            ziel = next((lg for lg in ("abc", "123", "#+=") if lg in lage_namen and name in [n for reihe in netzwahl.LAGEN[lg] for n, _ in reihe]),
                        "123" if "123" in lage_namen else "#+=")
            while zw.gewaehlt() != ziel:
                app.dreh(0, 1)
            tt("SEL")
        if c.isalpha() and c.isupper() != bool(zw.gross):
            while zw.gewaehlt() != "⇧":
                app.dreh(0, 1)
            tt("SEL")
        n = 0
        while zw.gewaehlt() != name and n < 60:
            app.dreh(0, 1)
            n += 1
        tt("SEL")


tippe("Tanz!Gans#2026x")
foto and pygame.image.save(app.s, os.path.join(foto, "wlan-tastatur.png"))
tt("LEFT")
pruef(zw._pw == PW_NEU, f"Finger tippen das Passwort (⇧, 123, #+=), ← löscht ({len(zw._pw)} Zeichen)")
zw._pw = ""
drehtippe("Tanz!Gans#2026x")
finger("⌫")
pruef(zw._pw == PW_NEU, "Drehregler + SEL tippen dasselbe, ⌫ löscht")
zw.lage, zw.gross = "abc", 0
finger("⇧")
finger("⇧")
finger("q")
finger("w")
pruef(zw._pw.endswith("QW") and zw.gross == 2, "⇧ zweimal schnell = Feststellen")
finger("⇧")
zw._pw = PW_NEU
runde()
pruef(licht("RIGHT")[1] == ST.GRUEN and licht("RIGHT")[0] == "Verbinden", "Verbinden-Taste grün")
app.taste("DREH2", True)
app.taste("DREH2", False)
pruef(zw.zeigen, "Regler 2 drücken: Passwort zeigen (Auge)")
zw.auge()
pruef(not zw.zeigen, "Auge: wieder verbergen")
tt("BACK")
pruef(isinstance(app.liste, netzwahl.WlanListe), "BACK: zurück zur WLAN-Liste")
tt("BACK")
pruef(app.liste is not None and app.liste.zeilen[app.liste.wahl].get("kennung") == "wlan", "nochmal BACK: zurück ins Menü, auf der WLAN-Zeile")
app.liste = None

# falsches Passwort über die Tastatur: Oberfläche läuft weiter, Ergebnis wird angezeigt, Rückfall
netzwahl.liste_oeffnen(app)
warten(lambda: not app.netz.beschaeftigt())
n = next(n for n in app.netz.naehe if n["ssid"] == "Proberaum")
netzwahl.antippen(app, n)
zw = app.liste
tippe("falsch!!123")
t0 = time.monotonic()
tt("RIGHT")
pruef(time.monotonic() - t0 < 0.1 and zw.wartet, "→ Verbinden kehrt sofort zurück, Bild zeigt „verbindet …“")
bilder = 0
t0 = time.monotonic()
while app.netz.beschaeftigt() and time.monotonic() - t0 < 20:
    runde()
    bilder += 1
runde(2)
pruef(bilder >= 5, f"die Oberfläche zeichnet weiter, während verbunden wird ({bilder} Bilder)")
pruef(app.liste is zw and "Passwort falsch" in zw.meldung[0], f"falsches Passwort: Meldung in der Tastatur ({zw.meldung[0]})")
pruef(lesen()["aktiv"] == HEIM, "zurück aufs Heimnetz")
foto and pygame.image.save(app.s, os.path.join(foto, "wlan-passwort.png"))

# richtiges Passwort
zw._pw = ""
tippe(PW_NEU)
tt("RIGHT")
pruef(warten(lambda: isinstance(app.liste, netzwahl.WlanListe), 25), "richtiges Passwort: zurück in der WLAN-Liste")
pruef(app.netz.ergebnis and app.netz.ergebnis["ok"] and any(z.get("kennung") == "ergebnis" and "verbunden ✓" in z["text"] for z in app.liste.zeilen),
      "oben steht „verbunden ✓ IP …“")
pruef(PW_NEU not in tekk.protokoll_text(200), "Passwort steht nicht im Protokoll")
app.liste = None

# gespeichertes Netz per Tipp, Fernbedienung
zustand(schlaf=0.1)
app.netz.suchen()
warten(lambda: not app.netz.beschaeftigt())
fern.ausfuehren(app, {"c": "wlan_verbinden", "v": "Proberaum", "pw": PW_NEU})
pruef(app.netz.arbeit == "verbindet" or app.netz_spaeter, "Fernbedienung: Verbinden mit Handy-Passwort startet im Hintergrund")
warten(lambda: not app.netz.beschaeftigt() and not app.netz_spaeter, 25)
pruef(app.netz.ergebnis and app.netz.ergebnis["ok"] and app.netz.ergebnis["ssid"] == "Proberaum", "Fernbedienung: verbunden")
pruef(PW_NEU not in json.dumps(app.netz.fuer_handy(), ensure_ascii=False), "/api/wlan liefert nie ein Passwort")
fern.ausfuehren(app, {"c": "wlan_verbinden", "v": 7})
fern.ausfuehren(app, {"c": "wlan_verbinden", "v": "X", "pw": ["a"]})
pruef(True, "Fernbedienung: unsinnige Befehle werden still verworfen")

# Verbunden: nichts sucht oder verbindet von selbst (ein WLAN-Scan bringt auf dem Pi Ton-Aussetzer).
# 10 Minuten nachgestellte Laufzeit, das Menü geht alle 5 s auf und zu, die WLAN-Seite bleibt zu.
zustand(schlaf=0.0)
app.liste = None
warten(lambda: not app.netz.beschaeftigt())


class _Uhr:                                                       # nachgestellte Zeit für netz.py und netzwahl.py
    versatz = 0.0

    def __getattr__(self, n):
        return getattr(time, n)

    def monotonic(self):
        return time.monotonic() + self.versatz


uhr = _Uhr()
netz.time, netzwahl.time = uhr, uhr
z_ = lesen()
z_["aufrufe"] = []
with open(ZUSTAND, "w", encoding="utf-8") as f:
    json.dump(z_, f)


def aufrufe():
    return lesen().get("aufrufe", [])


def scans(a):
    return [x for x in a if "wifi" in x and "--rescan" in x and x[x.index("--rescan") + 1] != "no"]


def verbindet(a):
    return [x for x in a if ("con" in x and "up" in x) or ("connect" in x) or ("con" in x and "add" in x)]


for _ in range(120):
    uhr.versatz += 5.0
    app.menue_alles()
    runde()
    app.liste = None
    runde()
    warten(lambda: not app.netz.beschaeftigt(), 3)
a_ = aufrufe()
pruef(not scans(a_) and not verbindet(a_), f"verbunden, WLAN-Seite zu, 10 min mit Menü auf/zu: 0 Scans, 0 Verbinden ({len(scans(a_))} / {len(verbindet(a_))})")
st_ = [x for x in a_ if "status" in x]
pruef(len(st_) <= 12, f"der Menü-Wert fragt nmcli höchstens jede Minute ({len(st_)}× „dev status“ in 10 min)")
pruef(not [x for x in a_ if "wifi" in x and "--rescan" not in x], "kein „dev wifi list“ ohne „--rescan no“ (das sucht sonst je nach Alter selbst)")
# WLAN-Seite öffnen, während verbunden: gezeigt wird, was NetworkManager kennt – kein Scan
netzwahl.liste_oeffnen(app)
warten(lambda: not app.netz.beschaeftigt())
for _ in range(10):                                               # 2,5 min offen: frischt nur den Stand auf
    uhr.versatz += 15.0
    runde()
    warten(lambda: not app.netz.beschaeftigt(), 3)
a_ = aufrufe()
pruef(not scans(a_) and not verbindet(a_) and any(z.get("kennung") == "netz:Proberaum" for z in app.liste.zeilen),
      f"WLAN-Seite offen und verbunden: Liste da, trotzdem 0 Scans ({len(scans(a_))}), 0 Verbinden")
# ↻ Suchen von Hand: dann (und nur dann) sucht der Funk
k_ = next(j for j, z in enumerate(app.liste.zeilen) if z.get("kennung") == "suchen")
app.liste.wahl = k_
tt("SEL")
warten(lambda: not app.netz.beschaeftigt())
pruef(len(scans(aufrufe())) == 1, "↻ Suchen von Hand: genau ein Scan")
# keine Verbindung (WLAN und LAN weg): beim Öffnen wird gesucht
z_ = lesen()
z_["aktiv"] = None
for g in z_["geraete"]:
    g["verbunden"] = False
z_["aufrufe"] = []
with open(ZUSTAND, "w", encoding="utf-8") as f:
    json.dump(z_, f)
app.netz.stand = {"da": True, "wlan": None, "kabel": None, "ip": ""}
app.liste = None
netzwahl.liste_oeffnen(app)
warten(lambda: not app.netz.beschaeftigt())
pruef(len(scans(aufrufe())) == 1 and not verbindet(aufrufe()), "ohne Verbindung: Öffnen der WLAN-Seite sucht (aber verbindet nicht von selbst)")
netz.time, netzwahl.time = time, time
app.liste = None
zustand(schlaf=0.0)

# Dauertest: WLAN gesperrt
open(os.environ["ZS_DT_MARKE"], "w").close()
tekk._dt[0] = 0.0
app.liste = None
netzwahl.liste_oeffnen(app)
pruef(app.liste is None, "Dauertest: WLAN-Liste geht nicht auf")
os.remove(os.environ["ZS_DT_MARKE"])
tekk._dt[0] = 0.0

pruef(not langsam, f"kein Bild und kein Tastendruck hat gewartet ({['%.2f' % x for x in langsam]})")
pruef(not lesen().get("aktives_geloescht"), "das gerade genutzte Netz wurde nie gelöscht")
app.laeuft = False
app.ton.ende()

print()
if fehler:
    print(f"✗ {len(fehler)} Fehler:\n  " + "\n  ".join(fehler))
    sys.exit(1)
print("✓ WLAN: alles in Ordnung")
os._exit(0)
