#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kette hält (ab 1.37) – „nur die Kette pausieren: das Lied läuft an der gewählten Variation weiter, schaltet aber nicht von
selbst weiter“. Mit echtem Ton-Prozess.

  1. ZS3 + PLAY hält die Kette: die laufende Variation wiederholt sich, der Takt läuft weiter; Tastenkarte (ZS3 gehalten)
     zeigt es gelb, der Knopf im Spielen-Fenster heißt „Kette hält“.
  2. Eine andere Variation wählen (ZS3 + Nummer) wechselt dorthin und bleibt dort.
  3. Nochmal ZS3 + PLAY: die Kette läuft von dieser Stelle weiter.
  4. Die Regie darf in der gehaltenen Variation weiter Fills spielen, bekommt aber keine Lied-Lage (keine Übergänge).
  5. Von selbst friert die Kette nie ein: nach jedem Eingriff im Übergang läuft sie weiter (ab 1.107).
  6. Kette aus: der Griff schaltet sie ein; Würfeln löst das Halten; Zufall ohne Ausnahme."""
import os
import random
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-kette-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock", TM_KEIN_JACK_SUCHEN="1",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand", TM_TON_PID=TMP + "/ton.pid",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1", TM_KEINE_BERICHTE="1", TM_DIN="/dev/null/nichts")
import pygame  # noqa: E402

import ansichten  # noqa: E402
import generator  # noqa: E402
import modell as M  # noqa: E402
import steuerung as ST  # noqa: E402
import tekk  # noqa: E402

FOTOS = sys.argv[1] if len(sys.argv) > 1 else None
fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


app = tekk.App()
gesendet = []
_cmd = app.ton.cmd


def cmd_mit(**b):
    gesendet.append(b)
    return _cmd(**b)


app.ton.cmd = cmd_mit
app.regie.senden = lambda **k: app.ton.cmd(**k)


def runden(sek, bis=None):
    t0 = time.monotonic()
    while time.monotonic() - t0 < sek:
        app.meldungen()
        app.ereignisse()
        app.schritt_zeit()
        ansichten.zeichnen(app)
        pygame.display.flip()
        time.sleep(0.01)
        if bis and bis():
            return True
    return bis is None


def foto(name):
    if FOTOS:
        os.makedirs(FOTOS, exist_ok=True)
        ansichten.zeichnen(app)
        pygame.image.save(app.s, os.path.join(FOTOS, f"kette-{name}.png"))


def taste(name):
    ST.taste(app, name, True)
    ST.taste(app, name, False)


def mit_ebene(ebene, name):
    ST.taste(app, ebene, True)
    runden(0.05)
    ST.taste(app, name, True)
    ST.taste(app, name, False)
    ST.taste(app, ebene, False)


def gespielt(sek):
    """welche Variationen in dieser Zeit liefen (in Reihenfolge) und wie viele Schritte der Takt weiterging"""
    folge, schritte, s0 = [], 0, None
    t0 = time.monotonic()
    while time.monotonic() - t0 < sek:
        runden(0.02)
        z = app.z
        if z and z[0] > 0.5:
            m = int(z[2])
            if not folge or folge[-1] != m:
                folge.append(m)
            if int(z[1]) != s0:
                s0 = int(z[1])
                schritte += 1
    return folge, schritte


def halt():
    app.panik()
    runden(0.4, lambda: not app.spielt())


t0 = time.monotonic()
while time.monotonic() - t0 < 60 and not (app.ton.z and app.ton.z[63] >= 1.0):
    runden(0.3)


def frisch(saat, bpm=240):
    halt()
    if app.bearbeiten:
        app.bearbeiten_schalten(False)
    p = app.projekt = generator.erzeugen("Techno", saat=saat)
    p["g"]["bpm"] = bpm
    gef = [i for i in range(M.NPAT) if not M.muster_leer(p["muster"][i])]
    for i in gef:
        p["muster"][i]["len"] = 16                               # kurze Muster: die Kette zählt schnell weiter
    p["kette"], p["kette_n"] = gef[:4], [1, 1, 1, 1]
    app.e.update(lied=True, autofill=2, fills="oft", uebergaenge="viel", var_tippen="sofort", var_wechsel="sofort")
    app.kette_halt = None
    app.var_start = None
    app.ansicht = "raster"
    app.alles_senden()
    runden(0.3)
    return p


print("1. Kette halten (ZS3 + PLAY)")
p = frisch(50)
app.ansicht, app.mseite = "muster", 0
app.play(True)
runden(3, lambda: app.spielt() and app.kette_pos >= 0)
folge, _ = gespielt(2.5)
pruef(len(folge) >= 2, f"ohne Halten läuft die Kette weiter ({[M.MUSTER_NAMEN[m] for m in folge]})")
mit_ebene("ZS3", "PLAY")
pruef(app.kette_haelt and app.e["lied"], "ZS3 + PLAY: Kette hält (die Kette selbst bleibt an)")
runden(0.6)                                                      # ein vorgemerkter Wechsel darf noch ankommen
m0 = int(app.z[2])
folge, schritte = gespielt(3.0)
pruef(folge == [m0] and schritte > 16, f"die Variation {M.MUSTER_NAMEN[m0]} wiederholt sich, der Takt läuft ({schritte} Schritte, {[M.MUSTER_NAMEN[m] for m in folge]})")
ST.taste(app, "ZS3", True)
runden(0.05)
_, k, _ = ST.karte(app)
ST.taste(app, "ZS3", False)
pruef("hält" in k["PLAY"][0] and k["PLAY"][1] == ST.GELB, f"Tastenkarte: PLAY = „{k['PLAY'][0]}“ gelb")
pruef(all(not (f[2] > f[0] + 30 and f[2] > f[1] + 30) for _, f in k.values()), "kein Blau")
texte = []
_knopf = ansichten.knopf
app.ansicht, app.mseite = "muster", 0                            # (ZS3 antippen hat eben weitergeblättert)
ansichten.knopf = lambda app_, r, text, *a, **kw: (texte.append(text), _knopf(app_, r, text, *a, **kw))[1]
ansichten.zeichnen(app)
ansichten.knopf = _knopf
pruef("Kette hält" in texte, "Spielen-Fenster: Knopf „Kette hält“")
foto("haelt")
gesehen = []
_tick = app.regie.tick
app.regie.tick = lambda *a, **kw: (gesehen.append((kw.get("lied"), kw.get("pausiert"))), _tick(*a, **kw))[1]
runden(0.5)
pruef(gesehen and all(l is None and not pa for l, pa in gesehen), "Regie läuft weiter (Fills, Entwicklung), aber ohne Lied-Lage: keine Übergänge")

print("2. Andere Variation wählen: wechselt und bleibt")
kette = p["kette"]
ziel = next(m for m in kette if m != m0)
mit_ebene("ZS3", ST.NUMMERN[ziel % 8]) if ziel < 8 else app.variation_waehlen(ziel)
runden(2, lambda: int(app.z[2]) == ziel)
folge, _ = gespielt(3.0)
pruef(folge == [ziel], f"gewählt {M.MUSTER_NAMEN[ziel]}: bleibt dort ({[M.MUSTER_NAMEN[m] for m in folge]})")
pruef(app.kette_haelt, "die Kette hält weiter")

print("3. Nochmal: die Kette läuft von dort weiter")
mit_ebene("ZS3", "PLAY")
pruef(not app.kette_haelt, "ZS3 + PLAY: Kette läuft")
folge, _ = gespielt(3.0)
i = kette.index(ziel)
pruef(len(folge) >= 3 and folge[0] == ziel and folge[1] == kette[(i + 1) % len(kette)],
      f"weiter ab {M.MUSTER_NAMEN[ziel]} in der Reihenfolge der Kette ({[M.MUSTER_NAMEN[m] for m in folge]}, Kette {[M.MUSTER_NAMEN[m] for m in kette]})")
runden(0.3)
pruef(any(l is not None for l, _ in gesehen[-20:]), "die Regie kennt die Lied-Lage wieder")
app.regie.tick = _tick

print("4. Kette aus, Würfeln, Zufall")
app.kette_halten(True)
app.kette_schalten()
pruef(not app.e["lied"] and not app.kette_haelt, "Kette ganz aus löst das Halten")
mit_ebene("ZS3", "PLAY")
pruef(app.e["lied"] and not app.kette_haelt, "bei „Kette aus“ schaltet ZS3 + PLAY sie ein")
app.kette_halten(True)
app.wuerfeln()
runden(1.0)
pruef(not app.kette_haelt, "Würfeln: der neue Track läuft wieder als Kette")
halt()
ausnahmen = 0
r = random.Random(7)
p = frisch(51)
app.play(True)
for _ in range(120):
    try:
        w = r.randrange(6)
        if w == 0:
            app.kette_halten()
        elif w == 1:
            app.variation_waehlen(r.randrange(M.NPAT))
        elif w == 2:
            app.play(not app.spielt())
        elif w == 3:
            app.kette_schalten()
        elif w == 4:
            app.bearbeiten_schalten()
        else:
            app.kette_entfernen() if r.random() < 0.3 else app.kette_anhaengen()
        runden(0.05)
        k_ = app.projekt.get("kette") or []
        assert app.kette_pos < max(1, len(k_)), (app.kette_pos, k_)
    except Exception as e_:
        ausnahmen += 1
        print("   Ausnahme:", repr(e_))
pruef(ausnahmen == 0, f"Zufall: keine Ausnahme ({ausnahmen})")
halt()

# ---------------------------------------------------------------- Fernbedienung (ab 1.40): Kette hält und Eingang vom Handy
print("Fernbedienung: Kette hält und Eingang (Handpan)")
import eingang  # noqa: E402
import fern  # noqa: E402
app.e["lied"] = True
if not app.projekt.get("kette"):
    app.wuerfeln("Tekk")
app.kette_haelt = False
fern.ausfuehren(app, {"c": "kette_haelt"})
pruef(app.kette_haelt is True and fern.stand(app)["haelt"] is True, "vom Handy: Kette hält – und der Stand meldet es")
fern.ausfuehren(app, {"c": "kette_haelt"})
pruef(app.kette_haelt is False and fern.stand(app)["haelt"] is False, "nochmal: die Kette läuft weiter")
war = eingang.an(app)
fern.ausfuehren(app, {"c": "eingang", "an": not war})
pruef(eingang.an(app) == (not war) and fern.stand(app)["eingang"] == (not war), "vom Handy: Eingang (Handpan) an/aus – dieselbe Einstellung wie am Gerät")
fern.ausfuehren(app, {"c": "eingang", "an": war})
pruef(eingang.an(app) == war, "… und zurück")
seite = open(os.path.join(os.path.dirname(os.path.abspath(tekk.__file__)), "fern.html"), encoding="utf-8").read()
pruef("id=\"haelt\"" in seite and "id=\"eingang\"" in seite and "kette_haelt" in seite, "die Handy-Seite hat beide Knöpfe")

print("5. Die Kette friert nie von selbst ein (ab 1.107)")


def weiter(wie, tun, warten=None):
    """Eingriff bei laufender Kette: danach muss sie weiterlaufen – mindestens drei verschiedene Abschnitte hintereinander"""
    p_ = frisch(70)
    app.play(True)
    runden(3, lambda: app.spielt() and app.kette_pos >= 1)
    tun(p_)
    if warten:
        pruef(runden(60, warten), "   (der Übergang ist durch)")
    q_ = app.projekt
    for mu_ in q_["muster"]:
        if not M.muster_leer(mu_):
            mu_["len"] = 16
    q_["kette_n"] = [1] * len(q_["kette"])
    q_["g"]["bpm"] = 240
    app.alles_senden()
    folge_, _ = gespielt(9)
    pruef(len(set(folge_)) >= 3 and app.kette_pos >= 0 and not app.kette_haelt, f"{wie}: die Kette läuft weiter {[M.MUSTER_NAMEN[x] for x in folge_]}")


def im_uebergang(tun=None):
    def f(p_):
        app.e["wuerfel_ueb"] = True
        app.wuerfeln("Dark Psy")
        runden(1.0)
        pruef(app.wue is not None, "   (ein Würfel-Übergang läuft)")
        if tun:
            tun()
    return f


def tippen_(in_kette):
    def f():
        q_ = app.projekt
        k_ = q_["kette"]
        weg_ = next(x for x in k_ if x not in (k_[0], k_[-1], k_[app.kette_pos], int(app.z[2])))
        if not in_kette:
            n_ = [x for x in k_ if x != weg_]
            q_["kette"], q_["kette_n"] = n_, [1] * len(n_)
            app.kette_pos = min(app.kette_pos, len(n_) - 1)
        app.variation_waehlen(weg_)
    return f


def ohne():
    return app.wue is None and app.ueb is None


weiter("Würfel-Übergang, nichts angefasst", im_uebergang(), ohne)
weiter("im Würfel-Übergang eine Variation angetippt", im_uebergang(tippen_(True)), ohne)
weiter("im Würfel-Übergang eine Variation außerhalb der Kette angetippt", im_uebergang(tippen_(False)), ohne)
weiter("im Würfel-Übergang die Stimmung gewechselt und neu gewürfelt", im_uebergang(lambda: app.wuerfeln("Psycore")), ohne)
weiter("im Würfel-Übergang neu gewürfelt, dann getippt", im_uebergang(lambda: (app.wuerfeln("Tekk"), runden(0.5), tippen_(True)())), ohne)
weiter("„Übergang → nächstes“", lambda p_: app.uebergang(), ohne)
weiter("„Übergang → nächstes“ mit anderem Ziel", lambda p_: (app.uebergang(), runden(0.2), app.variation_waehlen(p_["kette"][3])), ohne)
weiter("Rückgängig mitten im Übergang", im_uebergang(lambda: app.zurueck()), ohne)
weiter("Kette aus und wieder an", lambda p_: (app.kette_schalten(), runden(1.0), app.kette_schalten()))
weiter("Eintrag der Kette verschoben", lambda p_: (setattr(app, "ket_wahl", 1), app.kette_schieben(1)))
p = frisch(71)
p["muster"][p["kette"][1]]["len"] = 8                         # (kürzer als das Vormerk-Fenster: dort blieb die Kette stehen)
app.alles_senden()
app.play(True)
folge, _ = gespielt(8)
pruef(len(set(folge)) >= 3, f"Variation mit nur acht Schritten: die Kette läuft darüber hinweg {[M.MUSTER_NAMEN[x] for x in folge]}")
p = frisch(72)
app.play(True)
runden(3, lambda: app.spielt() and app.kette_pos >= 1)
app.uebergang()
runden(20, ohne)
app.kette_halten(True)
runden(0.5)
folge, _ = gespielt(5)
pruef(app.kette_haelt and len(folge) <= 2, f"„Kette hält“ von Hand hält weiterhin {[M.MUSTER_NAMEN[x] for x in folge]}")
app.kette_halten(False)
halt()

print()
if fehler:
    print(f"{len(fehler)} Fehler:")
    for f in fehler:
        print("  -", f)
    sys.exit(1)
print("Alles in Ordnung.")
pygame.quit()
os._exit(0)
