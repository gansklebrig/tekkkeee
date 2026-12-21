#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tonart folgt der Handpan (ab 1.31): aus / vorschlagen / automatisch.

  1. Gehör (gehoer.py, rein rechnend): MIDI-Notenfolgen typischer Handpan-Skalen (D Kurd, Celtic Minor, Hijaz, Integral,
     Harmonisch-Moll, Pygmy, in mehreren Grundtönen) → Grundton (der Ding) und Leiter der Maschine; zu wenige Töne = nichts.
  2. Hysterese: eine neue Tonart gilt erst, wenn sie sich hält – einzelne fremde Noten lassen nichts springen; nach langer
     Stille verfällt die Entscheidung.
  3. Genre-Regeln: passt die Leiter nicht zum Stil, kommt die nächstliegende erlaubte (Dark Psy bleibt dunkel).
  4. In der Maschine: „aus“ = keine Wirkung · „vorschlagen“ = antippbarer Hinweis in der Leiste, Antippen übernimmt, Rückgängig
     nimmt zurück, es wird nicht nochmal gefragt · „automatisch“ = der nächste Wurf nimmt Grundton und Leiter, der laufende
     Track nur mit „auch laufenden Track anpassen“ und erst am Phrasenende, mit Rückgängig.
  5. Würfel: Tonart und Leiter kommen als Vorgabe im Track an (alle Stile), Pflicht und Verbote der Genres halten weiter.
  6. Umstellung: der alte Schalter „Tonart folgt von selbst“ wird zu „automatisch“ + laufender Track."""
import os
import random
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-tonart-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock", TM_KEIN_JACK_SUCHEN="1",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand", TM_TON_PID=TMP + "/ton.pid",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1", TM_KEINE_BERICHTE="1", TM_DIN="/dev/null/nichts")
import pygame  # noqa: E402

import ansichten  # noqa: E402
import gehoer  # noqa: E402
import generator  # noqa: E402
import genres  # noqa: E402
import modell as M  # noqa: E402
import tekk  # noqa: E402

FOTOS = sys.argv[1] if len(sys.argv) > 1 else None
fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


def folge(toene, n=40, saat=1, ding=0.22):
    """so wird eine Handpan gespielt: der Ding (tiefster Ton) kommt oft, die Tonfelder wahllos"""
    r = random.Random(saat)
    return [toene[0] if r.random() < ding else r.choice(toene[1:]) for _ in range(n)]


def versetzt(toene, halbtoene):
    return [t + halbtoene for t in toene]


# Ding + Tonfelder (MIDI), wie die Skalen gebaut werden – alle in D
D_KURD = [50, 57, 58, 60, 62, 64, 65, 67, 69]
D_CELTIC = [50, 57, 60, 62, 64, 65, 67, 69, 72]
D_HIJAZ = [50, 57, 60, 62, 63, 66, 67, 69, 72]
D_INTEGRAL = [50, 57, 58, 60, 62, 64, 65, 69]
D_HARMONISCH = [50, 57, 58, 61, 62, 64, 65, 69]
D_PYGMY = [50, 57, 60, 62, 64, 65, 69, 72][:1] + [52, 53, 57, 60, 62, 64, 65]

print("1. Gehör: typische Handpan-Skalen")
for name, toene, leiter in (("Kurd", D_KURD, "Moll"), ("Celtic Minor", D_CELTIC, "Moll"), ("Hijaz", D_HIJAZ, "Hijaz"),
                            ("Integral", D_INTEGRAL, "Moll"), ("Harmonisch-Moll", D_HARMONISCH, "Harmonisch")):
    gut, texte = 0, set()
    for grund in (0, -2, 2, 3, 5):                           # D, C, E, F, G
        for saat in range(4):
            e = gehoer.auswerten(folge(versetzt(toene, grund), saat=saat))
            ok = bool(e) and e["grund"] == (2 + grund) % 12 and e["skala"] == leiter and e["sicher"] >= gehoer.SICHER_AB
            gut += ok
            if e:
                texte.add(gehoer.text(e))
    pruef(gut == 20, f"{name}: in 5 Grundtönen × 4 Spielweisen erkannt als Grundton + {leiter} ({gut}/20, z. B. {sorted(texte)[0]})")
e = gehoer.auswerten(D_KURD * 3)
pruef(gehoer.text(e) == "D Kurd (Moll)", f"der ganze Tonvorrat heißt wie auf der Handpan: {gehoer.text(e)}")
e = gehoer.auswerten(D_CELTIC * 3)
pruef(gehoer.handpan_name(e) == "Celtic Minor" and e["skala"] == "Moll", f"Celtic Minor (sechs Töne) → {gehoer.text(e)}")
e = gehoer.auswerten([45, 52, 57, 58, 60, 62, 64] * 3)
pruef(e and (e["grund"], e["skala"]) == (9, "Phrygisch"), f"A E A B C D E → {gehoer.text(e)}")
e = gehoer.auswerten([50, 57, 60, 62, 65, 67, 69, 72] * 3)
pruef(e and (e["grund"], e["skala"]) == (2, "Pentatonik"), f"fünf Töne D F G A C → {gehoer.text(e)}")
pruef(gehoer.auswerten([50, 57, 62, 50, 57, 62, 50, 57, 62, 50, 57, 62]) is None, "nur zwei verschiedene Töne: keine Entscheidung")
pruef(gehoer.auswerten(D_KURD[:6]) is None, "sechs Anschläge: noch keine Entscheidung")
e = gehoer.auswerten(folge(D_KURD, n=60) + [61])
pruef(e and (e["grund"], e["skala"]) == (2, "Moll"), "ein einzelner falscher Ton unter vielen ändert nichts")

print("2. Hysterese")
ohr = gehoer.Ohr()
t = 100.0
entschieden_nach = None
for i, n in enumerate(folge(D_KURD, n=60, saat=3)):
    t += 0.4
    if ohr.note(n, t) and entschieden_nach is None:
        entschieden_nach = i + 1
pruef(ohr.fest and (ohr.fest["grund"], ohr.fest["skala"]) == (2, "Moll") and entschieden_nach is not None and entschieden_nach >= gehoer.MIN_ANSCHLAEGE,
      f"D Kurd steht nach {entschieden_nach} Noten (nicht früher als {gehoer.MIN_ANSCHLAEGE})")
ohr2 = gehoer.Ohr()
t2, frueh = 0.0, False
for n in folge(D_KURD, n=14, saat=3):                         # 14 Noten in 1,4 s: genug Töne, aber noch nicht lange genug
    t2 += 0.1
    frueh = frueh or bool(ohr2.note(n, t2))
pruef(not frueh, "in den ersten Sekunden wird nichts entschieden (die Tonart muss sich erst halten)")
wechsel_ = []
for n in (61, 63, 66, 68):                                   # ein paar fremde Töne dazwischen
    t += 0.4
    f = ohr.note(n, t)
    wechsel_.append((f["grund"], f["skala"]))
pruef(set(wechsel_) == {(2, "Moll")}, "vier fremde Noten: die Tonart springt nicht")
spruenge, vorher, stand_ = 0, (2, "Moll"), None
for i, n in enumerate(folge(versetzt(D_HIJAZ, 2), n=120, saat=5)):   # jetzt eine andere Handpan: E Hijaz
    t += 0.4
    f = ohr.note(n, t)
    jetzt_ = (f["grund"], f["skala"])
    if jetzt_ != vorher:
        spruenge, vorher = spruenge + 1, jetzt_
        stand_ = stand_ or i + 1
pruef(vorher == (4, "Hijaz") and spruenge == 1, f"andere Handpan (E Hijaz): genau ein Wechsel, nach {stand_} Noten (kein Hin und Her)")
pruef(stand_ is not None and stand_ >= gehoer.HALTE_NOTEN, f"der Wechsel braucht mindestens {gehoer.HALTE_NOTEN} Noten")
pruef(ohr.entscheiden(t + 60) is not None and ohr.entscheiden(t + gehoer.GILT_S + 5) is None, "nach langer Stille verfällt die Entscheidung")

print("3. Genre-Regeln: die nächstliegende erlaubte Leiter")
for stil in generator.STIL_NAMEN:
    for art in ("Klassisch", "Dunkel", "Verträumt"):
        erlaubt = generator.skalen_fuer(stil, art)
        for leiter in gehoer.LEITERN:
            s_, angepasst = gehoer.leiter_fuer_genre(leiter, erlaubt)
            if s_ not in erlaubt or angepasst != (leiter not in erlaubt):
                pruef(False, f"{stil}/{art}: {leiter} → {s_} (erlaubt {erlaubt})")
pruef(gehoer.leiter_fuer_genre("Moll", generator.skalen_fuer("Dark Psy", "Klassisch")) == ("Phrygisch", True), "Dark Psy: Moll → Phrygisch (bleibt dunkel)")
pruef(gehoer.leiter_fuer_genre("Hijaz", generator.skalen_fuer("Dark Psy", "Klassisch")) == ("Hijaz", False), "Dark Psy: Hijaz bleibt Hijaz")
pruef(gehoer.leiter_fuer_genre("Hijaz", generator.skalen_fuer("Techno", "Klassisch")) == ("Phrygisch", True), "Techno: Hijaz → Phrygisch")
pruef(gehoer.leiter_fuer_genre("Pentatonik", generator.skalen_fuer("Dub", "Klassisch"))[0] == "Moll", "Dub: Pentatonik → Moll")

print("4. In der Maschine")
app = tekk.App()
app.ohr.halte_s = 0.0                                         # (die Wartezeit ist oben geprüft – hier zählen nur die Noten)


def bild():
    ansichten.zeichnen(app)


def foto(name):
    if FOTOS:
        os.makedirs(FOTOS, exist_ok=True)
        app.toast = ("", 0.0)                                 # (die Meldung oben verdeckt sonst die Leiste)
        ansichten.zeichnen(app)
        pygame.image.save(app.s, os.path.join(FOTOS, f"tonart-{name}.png"))


def spielen(toene, n=40, saat=1, kanal=1):
    for x in folge(toene, n=n, saat=saat):
        app.gehoert.append((x, time.monotonic()))
        app.handpan_note(x, kanal)


pruef(app.e["tonart_handpan"] == "aus" and app.e["tonart_laufend"] is False, "Standard: „Tonart folgt der Handpan“ ist aus, „laufenden Track anpassen“ ist aus")
app.projekt = generator.erzeugen("Techno", saat=11, grundton=9, skala="Dorisch")
app.alles_senden()
spielen(D_KURD)
pruef(not app.ohr.noten and app.hp_vorschlag is None and app.handpan_leiste() is None, "aus: das Gehör hört nicht mit, kein Hinweis")
app.e["tonart_wandert"] = False                               # (dann bleibt die Tonart beim Würfeln – so ist „keine Wirkung“ eindeutig)
app.wuerfeln("Techno")
pruef(app.handpan_vorgabe("Techno", "Klassisch") is None and app.projekt["grundton"] % 12 == 9, "aus: keine Vorgabe an den Würfel, die Tonart bleibt A")
app.e["tonart_wandert"] = True
menue_text = None
app.menue_alles()
for z_ in app.liste.zeilen:
    if str(z_.get("text", "")).startswith("Tonart folgt der Handpan"):
        menue_text = z_["wert"]()
        z_["dreh"](1)
        pruef(app.e["tonart_handpan"] == "vorschlagen" and z_["wert"]() == "vorschlagen", "Menüzeile „Tonart folgt der Handpan“: aus → vorschlagen")
        z_["dreh"](1)
        pruef(app.e["tonart_handpan"] == "automatisch", "… → automatisch")
        z_["dreh"](1)
        pruef(app.e["tonart_handpan"] == "aus", "… → aus")
        z_["dreh"](-1); z_["dreh"](-1)  # noqa: E702
pruef(menue_text == "aus" and app.e["tonart_handpan"] == "vorschlagen", "die Menüzeile gibt es, Standard „aus“")
pruef(any("auch laufenden Track anpassen" in str(z_.get("text", "")) for z_ in app.liste.zeilen), "Menüzeile „auch laufenden Track anpassen“")
foto("menue")
app.liste = None

# vorschlagen
app.projekt = generator.erzeugen("Techno", saat=11, grundton=9, skala="Dorisch")
app.alles_senden()
spielen(D_KURD[:5], n=8)
pruef(app.hp_vorschlag is None, "vorschlagen: nach wenigen Noten noch kein Hinweis")
spielen(D_KURD)
hp = app.handpan_leiste()
pruef(hp is not None and hp[0].startswith("Handpan: D ") and "übernehmen" in hp[1] and hp[2], f"vorschlagen: Hinweis in der Leiste ({hp[0] if hp else None} – {hp[1] if hp else None})")
pruef((app.projekt["grundton"] % 12, app.projekt["skala"]) == (9, "Dorisch") and app.liste is None, "der Track bleibt, wie er ist – kein Dialog, keine Liste")
foto("vorschlag")
bild()
ort = (app.x0 + tekk.S(280), app.y0 + tekk.S(26))               # das Feld in der Leiste (wo sonst die MIDI-Lämpchen stehen)
app.zonen.druck(ort)
app.zonen.los(ort)
pruef((app.projekt["grundton"] % 12, app.projekt["skala"]) == (2, "Moll"), f"Antippen des Hinweises übernimmt: {M.tonart_text(app.projekt)}")
pruef(app.handpan_leiste() is None, "der Hinweis ist weg")
app.zurueck()
pruef((app.projekt["grundton"] % 12, app.projekt["skala"]) == (9, "Dorisch"), "Rückgängig nimmt es zurück")
spielen(D_KURD, saat=2)
pruef(app.handpan_leiste() is None, "dieselbe Tonart wird nicht nochmal angeboten")
spielen(versetzt(D_HIJAZ, 2), n=80, saat=4)
hp = app.handpan_leiste()
pruef(hp is not None and "E Hijaz" in hp[0], f"eine andere Handpan-Tonart wird wieder angeboten ({hp[0] if hp else None})")
app.wuerfeln("Techno")
pruef(app.handpan_vorgabe("Techno", "Klassisch") is None, "vorschlagen: der Würfel bekommt keine Vorgabe")

# automatisch
app.e["tonart_handpan"] = "automatisch"
app.ohr.vergessen()
app.hp_vorschlag = app.hp_abgelehnt = app.hp_laufend = None
app.projekt = generator.erzeugen("Techno", saat=11, grundton=9, skala="Dorisch")
app.alles_senden()
spielen(D_KURD)
pruef((app.projekt["grundton"] % 12, app.projekt["skala"]) == (9, "Dorisch") and app.hp_laufend is None, "automatisch: der laufende Track bleibt (Einstellung „laufenden Track anpassen“ ist aus)")
app.e["art"] = "Klassisch"
app.wuerfeln("Techno")
pruef((app.projekt["grundton"] % 12, app.projekt["skala"]) == (2, "Moll"), f"automatisch: der nächste Wurf nimmt Tonart und Leiter ({M.tonart_text(app.projekt)})")
hp = app.handpan_leiste()
pruef(hp is not None and "Handpan" in hp[0] and not hp[2], f"die Leiste zeigt es kurz ({hp[0] if hp else None})")
app.wuerfeln("Dark Psy")
pruef(app.projekt["grundton"] % 12 == 2 and app.projekt["skala"] == "Phrygisch", f"Dark Psy: D bleibt, die Leiter wird die nächstliegende dunkle ({M.tonart_text(app.projekt)})")
hp = app.handpan_leiste()
pruef(hp is not None and "erlaubt das nicht" in hp[0] and "Phrygisch" in hp[0], f"… und das wird angezeigt ({hp[0] if hp else None})")
foto("dark-psy")
app.projekt["fest"] = [4]
bass_tonart = (app.projekt["grundton"], app.projekt["skala"])
app.ohr.vergessen()
spielen(versetzt(D_HIJAZ, 2), n=60, saat=4)
app.wuerfeln("Techno")
pruef((app.projekt["grundton"], app.projekt["skala"]) == bass_tonart, "ein festgehaltener Bass geht vor: die Tonart bleibt")
app.projekt["fest"] = []

# laufender Track: nur mit der eigenen Einstellung, am Phrasenende, mit Rückgängig
app.e["tonart_laufend"] = True
app.ohr.vergessen()
app.hp_abgelehnt = None
app.projekt = generator.erzeugen("Techno", saat=12, grundton=9, skala="Dorisch")
app.alles_senden()
app.hp_schritt = -1
z = [0.0] * 96
z[0], z[1] = 1.0, 5.0                                         # die Musik läuft, Schritt 5
app.z = z
app.handpan_takt()
spielen(D_KURD)
pruef(app.hp_laufend == (2, "Moll"), "laufender Track: die Tonart wartet")
for s_ in (6, 9, 14, 30):
    z[1] = float(s_)
    app.handpan_takt()
pruef((app.projekt["grundton"] % 12, app.projekt["skala"]) == (9, "Dorisch"), "mitten in der Phrase ändert sich nichts")
z[1] = 0.0                                                    # das Muster beginnt von vorn
app.handpan_takt()
pruef((app.projekt["grundton"] % 12, app.projekt["skala"]) == (2, "Moll"), f"am Phrasenende zieht der Track mit: {M.tonart_text(app.projekt)}")
app.zurueck()
pruef((app.projekt["grundton"] % 12, app.projekt["skala"]) == (9, "Dorisch"), "Rückgängig nimmt es zurück")
spielen(D_KURD, saat=7)
z[1] = 3.0
app.handpan_takt()
z[1] = 0.0
app.handpan_takt()
pruef((app.projekt["grundton"] % 12, app.projekt["skala"]) == (9, "Dorisch"), "… und dieselbe Tonart kommt nicht von selbst wieder")
app.z = None
app.e["tonart_handpan"], app.e["tonart_laufend"] = "aus", False

print("5. Würfel: Vorgabe kommt an, Genre-Regeln halten")
schlecht, zahl, pflicht_weg, verbote = 0, 0, 0, 0
for stil in generator.STIL_NAMEN:
    for i, (grund, leiter) in enumerate(((2, "Moll"), (4, "Hijaz"), (0, "Pentatonik"), (7, "Harmonisch"))):
        art = ("Klassisch", "Dunkel", "Verträumt", "Wild")[i]
        skala, _ = gehoer.leiter_fuer_genre(leiter, generator.skalen_fuer(stil, art))
        p = generator.erzeugen(stil, saat=7000 + i, grundton=grund, skala=skala, art=art)
        zahl += 1
        schlecht += (p["grundton"] % 12, p["skala"]) != (grund, skala) or skala not in generator.skalen_fuer(stil, art)
        erg = genres.pruefen(stil, genres.merkmale(p))
        frei = generator.erzeugen(stil, saat=7000 + i, art=art)       # derselbe Wurf ohne Vorgabe als Maßstab
        erg0 = genres.pruefen(stil, genres.merkmale(frei))
        weg = [x for x in erg[0] if x not in erg0[0]] if isinstance(erg, tuple) else []
        if weg:
            # Liegt es wirklich an der Vorgabe? Derselbe Wurf mit derselben Leiter, aber im Grundton des freien Wurfs:
            # fehlt die Pflicht dort genauso, hängt sie nicht an der Tonart (1.85: Tekk/Verträumt, Saat 7002 – „Motiv“ 0,418
            # in allen zwölf Grundtönen; eine Schwäche des Würfels bei ~1 % der verträumten Würfe, nicht der Vorgabe)
            gleich = generator.erzeugen(stil, saat=7000 + i, grundton=frei["grundton"], skala=skala, art=art)
            erg1 = genres.pruefen(stil, genres.merkmale(gleich))
            weg = [x for x in weg if not (isinstance(erg1, tuple) and x in erg1[0])]
        pflicht_weg += len(weg)
        verbote += len(erg[1]) if isinstance(erg, tuple) else 0
pruef(schlecht == 0, f"{zahl} Würfe in allen Stilen: Grundton und (erlaubte) Leiter der Handpan stehen im Track")
pruef(verbote == 0, f"kein Genre-Verbot verletzt ({verbote})")
pruef(pflicht_weg == 0, f"keine Genre-Pflicht geht durch die Vorgabe verloren ({pflicht_weg})")

print("6. Umstellung der alten Einstellung")
e_alt = {"tonart_folgt": True, "tonart_handpan": "aus", "tonart_laufend": False}
pruef(tekk.tonart_umstellen(e_alt) and e_alt == {"tonart_folgt": False, "tonart_handpan": "automatisch", "tonart_laufend": True},
      "„Tonart folgt von selbst“ an → automatisch + laufender Track")
e_neu = {"tonart_folgt": False, "tonart_handpan": "vorschlagen", "tonart_laufend": False}
pruef(not tekk.tonart_umstellen(e_neu) and e_neu["tonart_handpan"] == "vorschlagen", "sonst bleibt alles, wie es eingestellt ist")

print()
if fehler:
    print(f"{len(fehler)} Fehler:")
    for f in fehler:
        print("  -", f)
    sys.exit(1)
print("Alles in Ordnung.")
pygame.quit()
os._exit(0)
