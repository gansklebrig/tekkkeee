#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Synth-Klänge bewerten und ausblenden, Unterfamilien, ruhigere Psy-Effekte (ab 1.37).

Wunsch: „Bei den Synth-Tönen kann man aktuell keine Bewertung hinzufügen und sie nicht ausblenden. Die sind manchmal sehr nervig.“
Dazu aus den Bewertungen vom 10./11.12.2026: 21-mal „klang raus“, fast alles schrille „frei/psy …“-Effekte in Psycore/Dark Psy.

  1. Kennung: jede Synth-Spur hat eine stabile Kennung („synth/Acid Säge hell scharf“) und einen lesbaren Namen; im Tagebuch
     steht sie statt des nackten „synth“ (alte Zeilen bleiben lesbar).
  2. Würfel: ohne Synth-Bewertungen rollt er genau wie vorher; eine verbannte Sorte kommt nie mehr (die nächstgelegene
     stattdessen, auch bei ausgeschaltetem Einfluss); eine gute kommt öfter, mit den Einstellungen von damals; sind alle
     Sorten einer Aufgabe verbannt, bleibt der Wurf heil.
  3. Unterfamilie: ab drei verbannten Klängen mit gleichem Namen (ohne Nummer) kommen die übrigen nur ein Viertel so oft –
     abschaltbar über „Bewertungen beeinflussen den Würfel“; ausdrücklich gute bleiben.
  4. Psy-Effekte: in Dark Psy und Psycore kommen Alien, Kreisch, Kettensäge, Quetscher halb so oft, Blubber/Tropfen/Zap öfter.
  5. Oberfläche: „gut“ / „raus“ auf einer Synth-Spur (Tasten, Spur-Ansicht, Wurfkarte); „raus“ tauscht sofort, die Noten
     bleiben; „Verbannte Klänge wieder zulassen“ im Menü holt Samples und Synth-Sorten zurück."""
import collections
import json
import os
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-synth-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock", TM_KEIN_JACK_SUCHEN="1",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand", TM_TON_PID=TMP + "/ton.pid",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1", TM_KEINE_BERICHTE="1", TM_DIN="/dev/null/nichts")
import generator  # noqa: E402
import geschmack  # noqa: E402
import klang  # noqa: E402

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


def leeren():
    s = geschmack.laden(True)
    for k in ("gut", "punkte", "arten", "einst"):
        s[k].clear()
    del s["raus"][:]
    geschmack.EINFLUSS = True


SAATEN = list(range(300, 340))


def wuerfe(stil="Acid"):
    return [generator.erzeugen(stil, saat=n) for n in SAATEN]


def sorten(ps, spur=5):
    return [geschmack.synth_kennung(p["spuren"][spur]) for p in ps]


print("1. Kennung und Name")
leeren()
spur = {"name": "Acid", "p": {"typ": 1, "wave": 0, "cut": 0.6, "res": 0.8}}
k = geschmack.synth_kennung(spur)
pruef(k == "synth/Acid Säge hell scharf", f"Kennung aus Aufgabe · Welle · Klangfarbe · Biss ({k})")
pruef(geschmack.klang_name(k) == "Acid · Säge · hell · scharf" and geschmack.klang_name("frei/psy Alien 3") == "psy Alien 3", "lesbarer Name")
pruef(geschmack.synth_teile(k) == ("Acid", (0, 2, 2)) and geschmack.synth_teile("synth") is None and geschmack.synth_teile("frei/kick 1") is None,
      "Kennung lässt sich zurücklesen; das alte „synth“ ist keine Sorte")
spur["p"]["cut"] = 0.61
pruef(geschmack.synth_kennung(spur) == k, "stabil: kleine Regler-Bewegungen ändern die Kennung nicht")
pruef(geschmack.synth_kennung({"name": "Kick", "p": {"typ": 0}}) is None, "Sample-Spur: keine Synth-Kennung")
pruef(geschmack.synth_kennung({"name": "Tiefer Bass", "p": {"typ": 1, "wave": 2, "cut": 0.3, "res": 0.1}}) == "synth/Tiefer Bass Sinus dunkel weich"
      and geschmack.synth_teile("synth/Tiefer Bass Sinus dunkel weich")[0] == "Tiefer Bass", "Aufgaben mit Leerzeichen gehen")
grund = wuerfe()
e = geschmack.eintrag("klang raus", grund[0], 5, sorten(grund)[0])
pruef(all(x != "synth" for x in e["klaenge"]) and any(x.startswith("synth/") for x in e["klaenge"]) and e["kennung"].startswith("synth/"),
      f"Tagebuch: Feld klaenge mit Kennung ({[x for x in e['klaenge'] if x.startswith('synth')][:2]})")
with open(geschmack.tagebuch_datei(), "w", encoding="utf-8") as f:      # eine Zeile von vor 1.37
    f.write(json.dumps({"zeit": "2026-12-10 20:00:00", "was": "wurf gut", "stil": "Acid", "klaenge": ["frei/kick 1", "synth", "synth"]}, ensure_ascii=False) + "\n")
try:
    text = geschmack.bericht_text(0)
    pruef(isinstance(text, tuple) and "synth" in text[0], "alte Tagebuch-Zeilen (nur „synth“) bleiben lesbar")
except Exception as ex:
    pruef(False, f"alte Tagebuch-Zeilen lesbar ({ex!r})")
os.remove(geschmack.tagebuch_datei())

print("2. Würfel")
noch = wuerfe()
pruef([json.dumps(a["spuren"], sort_keys=True) for a in grund] == [json.dumps(b["spuren"], sort_keys=True) for b in noch], "ohne Bewertungen: derselbe Wurf wie immer")
zahl = collections.Counter(sorten(grund))
haeufig, n_h = zahl.most_common(1)[0]
pruef(haeufig is not None and haeufig.startswith("synth/Acid "), f"Acid, Spur 6: häufigste Sorte „{geschmack.klang_name(haeufig)}“ ({n_h} von {len(SAATEN)})")
geschmack.raus(haeufig)
nach = sorten(wuerfe())
pruef(haeufig not in nach and all(x and x.startswith("synth/") for x in nach), f"verbannt: kommt nie mehr, die Spur bleibt ein Synth ({collections.Counter(nach).most_common(2)})")
t0, t1 = geschmack.synth_teile(haeufig)[1], geschmack.synth_teile(collections.Counter(nach).most_common(1)[0][0])[1]
pruef(sum(a != b for a, b in zip(t0, t1)) == 1, f"… stattdessen die nächstgelegene Sorte ({geschmack.klang_name(collections.Counter(nach).most_common(1)[0][0])})")
geschmack.EINFLUSS = False
pruef(haeufig not in sorten(wuerfe()), "auch mit ausgeschaltetem Einfluss bleibt ausdrücklich Verbanntes draußen")
geschmack.EINFLUSS = True
for stufen in [(w, t, b) for w in range(3) for t in range(3) for b in range(3)]:
    geschmack.raus(geschmack.synth_bauen("Acid", stufen))
try:
    alle = sorten(wuerfe())
    pruef(all(x for x in alle), "alle Sorten einer Aufgabe verbannt: der Wurf bleibt heil (dann gilt, was gewürfelt wurde)")
except Exception as ex:
    pruef(False, f"alle Sorten verbannt: Ausnahme {ex!r}")
leeren()
selten = next(x for x, _ in reversed(zahl.most_common())) if len(zahl) > 1 else None
ziel = selten if (selten and zahl[selten] <= len(SAATEN) // 4) else geschmack.synth_bauen("Acid", (1, 0, 0))
vor = zahl.get(ziel, 0)
geschmack.synth_merken(ziel, 5, {"wave": geschmack.synth_teile(ziel)[1][0], "cut": geschmack.SYNTH_TON_MITTE[geschmack.synth_teile(ziel)[1][1]],
                                 "res": geschmack.SYNTH_BISS_MITTE[geschmack.synth_teile(ziel)[1][2]], "fat": 0.77})
geschmack.gut(ziel)
gw = wuerfe()
nach = sorten(gw).count(ziel)
pruef(nach >= vor + len(SAATEN) // 5, f"gut bewertet: „{geschmack.klang_name(ziel)}“ kommt öfter ({vor} → {nach} von {len(SAATEN)})")
treffer = [p["spuren"][5]["p"] for p in gw if geschmack.synth_kennung(p["spuren"][5]) == ziel]
pruef(treffer and all(abs(q["fat"] - 0.77) < 1e-6 for q in treffer), "… mit den Einstellungen von damals (Fett 77 %)")
leeren()
schlecht = zahl.most_common(1)[0][0]
geschmack.wurf([schlecht], "Acid", "Klassisch", False)
geschmack.wurf([schlecht], "Acid", "Klassisch", False)
n1 = sorten(wuerfe()).count(schlecht)
geschmack.EINFLUSS = False
n2 = sorten(wuerfe()).count(schlecht)
geschmack.EINFLUSS = True
pruef(n1 < n_h * 0.7 and n2 == n_h, f"zwei schlechte Würfe mit dieser Sorte: seltener ({n_h} → {n1}); Einfluss aus: wie vorher ({n2})")

print("3. Unterfamilie")
leeren()
alien = [f"frei/psy Alien {i}" for i in range(1, 9)]
liste = alien + ["frei/psy Blubber 1", "frei/psy Tropfen 1", "frei/psy Zap 2", "frei/kick 808"]
pruef(geschmack.unterfamilie("frei/psy Alien 3") == "frei/psy Alien" and geschmack.unterfamilie("frei/kick 808") == "frei/kick"
      and geschmack.unterfamilie("kick/Rund") == "" and geschmack.unterfamilie("synth/Acid Säge hell scharf") == "", "Unterfamilie = Name ohne die Nummer am Ende")
for k in alien[:2]:
    geschmack.raus(k)
z = collections.Counter(geschmack.filtern(liste))
pruef(z[alien[5]] == z["frei/psy Blubber 1"] and alien[0] not in z, f"zwei verbannt: die übrigen kommen wie alle anderen ({z[alien[5]]}:{z['frei/psy Blubber 1']})")
geschmack.raus(alien[2])
z = collections.Counter(geschmack.filtern(liste))
pruef(z[alien[5]] * 4 == z["frei/psy Blubber 1"] and z[alien[5]] >= 1 and all(a not in z for a in alien[:3]),
      f"drei verbannt: die ganze Unterfamilie nur noch ein Viertel so oft, nicht verboten ({z[alien[5]]}:{z['frei/psy Blubber 1']})")
pruef(geschmack.gemiedene_familien() == {"frei/psy Alien": 3}, f"gemiedene Unterfamilien: {geschmack.gemiedene_familien()}")
geschmack.gut(alien[6])
z = collections.Counter(geschmack.filtern(liste))
pruef(z[alien[6]] > z["frei/psy Blubber 1"], "ein ausdrücklich guter Klang daraus bleibt bevorzugt")
geschmack.EINFLUSS = False
z = collections.Counter(geschmack.filtern(liste))
pruef(z[alien[5]] == z["frei/psy Blubber 1"] and alien[0] not in z and geschmack.gemiedene_familien() == {},
      "Schalter „Bewertungen beeinflussen den Würfel“ aus: Unterfamilie wieder normal, Verbanntes bleibt draußen")
leeren()

print("4. Psy-Effekte in Dark Psy und Psycore")
alle_psy = klang.auswahl("psy")


def anteil(liste, worte):
    return sum(1 for k in liste if generator.psy_familie(k).startswith(worte)) / max(1, len(liste))


for stufe, name in ((2, "Dark Psy"), (4, "Psycore")):
    fam_alt = generator.PSY_FAMILIEN[stufe]
    alt = [k for k in alle_psy if generator.psy_familie(k).startswith(fam_alt)]
    neu = generator.psy_klaenge(stufe)
    a0, a1 = anteil(alt, generator.PSY_SCHRILL), anteil(neu, generator.PSY_SCHRILL)
    r0, r1 = anteil(alt, generator.PSY_RUHIG), anteil(neu, generator.PSY_RUHIG)
    pruef(a0 * 0.3 <= a1 <= a0 * 0.62 and r1 > r0 and r1 >= 0.15, f"{name}: schrille {a0 * 100:.0f} % → {a1 * 100:.0f} %, ruhige {r0 * 100:.0f} % → {r1 * 100:.0f} %")
    pruef(set(neu) >= set(alt), f"{name}: kein Klang fällt weg (nur die Häufigkeit ändert sich)")
for stufe in (1, 3):
    neu = generator.psy_klaenge(stufe)
    pruef(len(neu) == len(set(neu)), f"Psy-Stufe {stufe} (Psytrance/Hi-Tech): unverändert, ohne Gewichte")
fx = collections.Counter()
for n in range(400, 460):
    p = generator.erzeugen("Psycore", saat=n)
    if p["spuren"][7].get("eigen", "").startswith("frei/psy "):
        fx[generator.psy_familie(p["spuren"][7]["eigen"]).rsplit(" ", 1)[0]] += 1
schrill = sum(v for k_, v in fx.items() if k_.startswith(generator.PSY_SCHRILL))
pruef(sum(fx.values()) >= 40 and schrill <= sum(fx.values()) * 0.45, f"60 Psycore-Würfe, Effekt-Spur: {schrill} schrille von {sum(fx.values())} ({dict(fx.most_common(6))})")

# ---------------------------------------------------------------- 5. Oberfläche
print("5. Oberfläche")
import pygame  # noqa: E402

import ansichten  # noqa: E402
import steuerung as ST  # noqa: E402
import tekk  # noqa: E402

app = tekk.App()
gesendet = []
_cmd = app.ton.cmd
app.ton.cmd = lambda **b: (gesendet.append(b), _cmd(**b))[1]


def runden(sek):
    t0 = time.monotonic()
    while time.monotonic() - t0 < sek:
        app.meldungen()
        app.ereignisse()
        app.schritt_zeit()
        ansichten.zeichnen(app)
        pygame.display.flip()
        time.sleep(0.01)


leeren()
app.projekt = generator.erzeugen("Acid", saat=SAATEN[0])
app.alles_senden()
app.spur = 5
runden(0.2)
k0 = app.spur_kennung()
pruef(k0 and k0.startswith("synth/Acid "), f"Spur 6 (Acid): Kennung {k0}")
ST.taste(app, "CTRL", True)
_, karte, _ = ST.karte(app)
pruef(karte["PLAY"][0] == "Klang gut" and karte["MENU"][0] == "Klang raus", "Tastenkarte CTRL: „Klang gut“ / „Klang raus“ auch auf der Synth-Spur")
ST.taste(app, "PLAY", True)
ST.taste(app, "PLAY", False)
pruef(geschmack.urteil(k0) == "gut" and geschmack.einstellung(k0, 5), f"CTRL + PLAY: gut, mit Einstellungen gemerkt („{app.toast[0][:50]}…“)")
ST.taste(app, "PLAY", True)
ST.taste(app, "PLAY", False)
pruef(geschmack.urteil(k0) == "", "nochmal: Bewertung zurückgenommen")
noten = json.dumps([m["spuren"][5] for m in app.projekt["muster"]])
del gesendet[:]
ST.taste(app, "MENU", True)
ST.taste(app, "MENU", False)
ST.taste(app, "CTRL", False)
k1 = app.spur_kennung()
pruef(geschmack.urteil(k0) == "raus" and k1 != k0 and k1.startswith("synth/Acid "), f"CTRL + MENU: raus – sofort eine andere Sorte ({geschmack.klang_name(k0)} → {geschmack.klang_name(k1)})")
pruef(any(b.get("c") == "p" and b.get("t") == 5 for b in gesendet) or any(b.get("t") == 5 for b in gesendet), "die neue Einstellung geht sofort an den Klang-Kern")
pruef(json.dumps([m["spuren"][5] for m in app.projekt["muster"]]) == noten, "die Noten der Spur bleiben")
zeilen = []
for _ in range(200):                                            # das Tagebuch schreibt ein eigener Faden, Zeile für Zeile
    if os.path.exists(geschmack.tagebuch_datei()):
        try:
            zeilen = [json.loads(z) for z in open(geschmack.tagebuch_datei(), encoding="utf-8") if z.strip()]
        except ValueError:
            zeilen = []
        if any(z["was"] == "klang raus" for z in zeilen):
            break
    time.sleep(0.05)
pruef(any(z["was"] == "klang raus" and z.get("kennung") == k0 and k0 in z["klaenge"] for z in zeilen), "Tagebuch: „klang raus“ mit der Synth-Kennung")
app.ansicht = "klang"
ansichten.zeichnen(app)                                         # Spur-Ansicht mit den Daumen zeichnet ohne Fehler
# Wurfkarte
app.wurfkarte()
zl = app.liste.zeilen
i_k = next(i for i, z in enumerate(zl) if z.get("kopf") and z["text"].startswith("Klänge"))
zeile = zl[i_k + 6]
pruef(callable(zeile.get("ok")) and callable(zeile.get("dreh")) and zeile["wert"]().startswith("Synth: "), f"Wurfkarte: Synth-Zeile bewertbar („{zeile['text']}: {zeile['wert']()}“)")
zeile["ok"]()
pruef(geschmack.urteil(k1) == "gut" and "+ gut" in app.liste.zeilen[i_k + 6]["wert"](), "Wurfkarte antippen: gut")
app.liste.zeilen[i_k + 6]["dreh"](-1)
k2 = app.spur_kennung(5)
pruef(geschmack.urteil(k1) == "raus" and k2 not in (k0, k1), f"Wurfkarte nach links drehen: raus, sofort getauscht (jetzt {geschmack.klang_name(k2)})")
ansichten.zeichnen(app)
# eine Sample-Zeile geht wie bisher
zs = app.liste.zeilen[i_k + 1]
pruef(callable(zs.get("ok")), "Wurfkarte: Sample-Zeilen sind dort ebenso bewertbar")
app.liste = None
# Menü: wieder zulassen
geschmack.raus("frei/psy Alien 1")
app.menue_alles()
m = next((z for z in app.liste.zeilen if z.get("text", "").startswith("Verbannte Klänge wieder zulassen")), None)
pruef(m is not None and m["wert"]() == "3", f"Menü: „Verbannte Klänge wieder zulassen“ zeigt die Anzahl ({m and m['wert']()})")
m["ok"]()
texte = [z.get("text", "") for z in app.liste.zeilen]
pruef(geschmack.klang_name(k0) in texte and geschmack.klang_name(k1) in texte and "psy Alien 1" in texte, f"Liste: Synth-Sorten und Samples ({texte})")
ansichten.zeichnen(app)
next(z for z in app.liste.zeilen if z.get("text") == geschmack.klang_name(k0))["ok"]()
pruef(geschmack.urteil(k0) == "" and geschmack.klang_name(k0) not in [z.get("text") for z in app.liste.zeilen], "antippen: wieder zugelassen, die Liste bleibt offen")
app.liste = None
# Wurf bewerten zählt Synth-Sorten mit
leeren()
app.projekt = generator.erzeugen("Acid", saat=SAATEN[1])
app.alles_senden()
app.wurf_bewerten(True)
pruef(any(k_.startswith("synth/") for k_ in geschmack.laden()["punkte"]), "ein guter Wurf gibt auch seinen Synth-Sorten einen Pluspunkt")
runden(0.2)
print("FEHLER: " + "; ".join(fehler) if fehler else "Alles in Ordnung")
pygame.quit()
os._exit(1 if fehler else 0)
