#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rundlauf-Test: Projekt → speichern → laden → vergleichen. Über viele gewürfelte Projekte aller Stile und Würfel-Arten,
mit Variationen, Kette, Akkorden, Szenen, Regler-Bewegungen und Fein-Werten (Versatz, Wirbel, Slide) – so, wie man sie
am Gerät bearbeitet. Nichts darf verloren gehen oder sich ändern, auch nicht nach zweimal Speichern und Laden.
Dazu: jeder Schritt im Projekt hat immer alle 7 Felder (auch per SEL im Raster gesetzt – der Fehler bis 1.12).
  python3 tests/rundlauf_test.py [saaten_je_stil=3]"""
import json
import os
import random
import re
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-rundlauf-")


def unterschiede(a, b, pfad=""):
    """Liste lesbarer Unterschiede zwischen zwei gepackten Projekten (vorher, nachher)"""
    aus = []
    if type(a) is not type(b) and not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
        return [f"{pfad or '/'}: {str(a)[:60]} → {str(b)[:60]}"]
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in b:
                aus.append(f"{pfad}/{k}: geht verloren")
            elif k not in a:
                aus.append(f"{pfad}/{k}: kommt dazu")
            else:
                aus += unterschiede(a[k], b[k], f"{pfad}/{k}")
    elif isinstance(a, list):
        if len(a) != len(b):
            aus.append(f"{pfad}: Länge {len(a)} → {len(b)}")
        for i, (x, y) in enumerate(zip(a, b)):
            aus += unterschiede(x, y, f"{pfad}/{i}")
    elif a != b:
        aus.append(f"{pfad}: {str(a)[:60]} → {str(b)[:60]}")
    return aus


def rundlauf(M, projekt, pfad):
    """speichern → laden; gibt (vorher, nachher, nochmal) gepackt zurück"""
    vorher = M._packen(projekt)
    M.speichern(pfad, projekt)
    geladen = M.laden(pfad)
    M.speichern(pfad, geladen)
    return vorher, M._packen(geladen), M._packen(M.laden(pfad))


def bearbeiten(M, G, p, r):
    """Was man am Gerät anfasst – nur in den Grenzen, die die Oberfläche zulässt"""
    frei = [i for i in range(M.NPAT) if M.muster_leer(p["muster"][i])]
    for _ in range(r.randint(1, 3)):                                   # Variationen (Feld „var“ der Oberfläche)
        if frei:
            p["muster"][frei.pop(0)] = G.variation(p, p["akt"], r.choice([0, 1, 2]), saat=r.randrange(10 ** 6))
    m = r.randrange(M.NPAT)
    if not M.muster_leer(p["muster"][m]):
        sp = r.randrange(M.NT)
        [lambda: G.spur_wuerfeln(p, m, sp, saat=r.randrange(1000)), lambda: G.drehen(p, m, sp, r.choice([-1, 1])),
         lambda: G.takt_kopieren(p, m, sp), lambda: G.figur(p, m, sp, r.randrange(3))][r.randrange(4)]()
    for mu in p["muster"]:                                             # Fein-Werte: Versatz, Wirbel, Slide, Chance
        for spur in mu["spuren"]:
            for k, s in enumerate(spur):
                if s and r.random() < 0.08:
                    s[:] = M.voll(s)
                    s[3] = r.choice([10, 50, 100])
                    s[4] = r.randint(1, 4)
                    s[5] = r.randint(0, 1)
                    s[6] = r.randint(-50, 50)
    mu = p["muster"][p["akt"]]                                         # Regler-Bewegungen (REC + drehen)
    for key in r.sample(["p:%d:cut" % r.randrange(M.NT), "p:%d:vol" % r.randrange(M.NT), "g:filter", "g:dly_mix"], 2):
        if M.auto_ziel(key):
            mu.setdefault("auto", {})[key] = {str(i): round(r.random(), 3) for i in r.sample(range(mu["len"]), r.randint(1, 8))}
    mu["dichte"][r.randrange(M.NT)] = r.randint(5, 100)
    mu["tlen"][r.randrange(M.NT)] = r.choice([0, 8, 12, mu["len"]])
    belegt = [i for i in range(M.NPAT) if not M.muster_leer(p["muster"][i])]
    p["kette"] = [r.choice(belegt) for _ in range(r.randint(0, 16))]  # Kette mit Wiederholungen (höchstens 16 Einträge)
    p["kette_n"] = [r.randint(1, 16) for _ in p["kette"]]
    p["akkorde"] = {"stufen": [r.randint(-12, 12) for _ in range(8)], "n": r.randint(1, 8), "schritte": r.choice([8, 16, 32, 64])}
    p["szenen"] = [r.choice([None, r.randrange(256)]) for _ in range(8)]
    p["akt"] = r.choice(belegt)
    p["g"]["transpose"] = r.randint(-12, 12)
    p["g"]["bpm"] = r.randint(60, 240)
    p["spuren"][r.randrange(M.NT)]["eigen"] = r.choice(["", "Rostige Säge", "● Mikro 3"])
    p["spuren"][r.randrange(M.NT)]["p"]["mute"] = 1
    p["name"] = r.choice(["Rostige Säge", "Track", "Glühende Kröte"])


def pruefe_stile(saaten):
    import generator as G
    import modell as M
    fehler, anzahl = [], 0
    arten = list(G.ARTEN)
    for stil in G.STILE:
        for nr in range(saaten):
            r = random.Random(f"{stil}/{nr}")
            art = arten[(nr + len(stil)) % len(arten)]
            p = G.erzeugen(stil, saat=r.randrange(1, 10 ** 6), art=art)
            if nr % 2:
                bearbeiten(M, G, p, r)
            anzahl += 1
            vorher, nachher, nochmal = rundlauf(M, p, os.path.join(TMP, "p.json"))
            u = unterschiede(vorher, nachher) or unterschiede(nachher, nochmal)
            if u:
                fehler.append(f"{stil}/{art}/{nr}: " + "; ".join(u[:4]))
            if p.get("mastering") != G.MASTERING.get(stil, "Ausgewogen") or nachher.get("mastering") != p.get("mastering"):
                fehler.append(f"{stil}: Mastering-Profil {p.get('mastering')!r} → {nachher.get('mastering')!r}")
            kurz = [(m, t, k) for m, mu in enumerate(p["muster"]) for t, sp in enumerate(mu["spuren"]) for k, s in enumerate(sp)
                    if s is not None and len(s) != 7]
            if kurz:
                fehler.append(f"{stil}/{art}/{nr}: {len(kurz)} Schritte ohne alle 7 Felder, z. B. {kurz[0]}")
    return anzahl, fehler


def pruefe_alte_datei():
    """Projekte älterer Fassungen (Schritte mit 6 Feldern, ohne kette_n/szenen) laden und danach stabil bleiben"""
    import modell as M
    p = M._packen(M.neues_projekt())
    p["muster"][0]["spuren"][0] = {"0": [100, 0, 1, 100, 1, 0], "4": [90, 0, 1, 100, 1, 0]}
    for k in ("kette_n", "szenen"):
        p.pop(k)
    pfad = os.path.join(TMP, "alt.json")
    with open(pfad, "w", encoding="utf-8") as f:
        json.dump(p, f)
    geladen = M.laden(pfad)
    fehler = []
    if geladen["muster"][0]["spuren"][0][4] != [90, 0, 1, 100, 1, 0, 0]:
        fehler.append("alter Schritt mit 6 Feldern wird nicht ergänzt")
    vorher, nachher, nochmal = rundlauf(M, geladen, os.path.join(TMP, "alt2.json"))
    fehler += ["alte Datei: " + u for u in unterschiede(vorher, nachher)[:3]]
    return fehler


def pruefe_oberflaeche():
    """Schritte setzen wie die Oberfläche: Feld antippen und SEL im Raster – Drum- und Synth-Spur, mit Versatz in der Vorgabe"""
    os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_KEINE_TASTEN="1", TM_KEINE_FERN="1",
                      TM_KEINE_BERICHTE="1", TM_KEIN_JACK_SUCHEN="1")
    import modell as M
    import tekk

    class Attrappe:
        neuer_schritt = tekk.App.neuer_schritt
        schritt_setzen = tekk.App.schritt_setzen

        def __init__(self):
            self.muster = M.leeres_muster()
            self.vorgabe = [96, 5, 3, 70, 2, 1, -20]

        def ist_synth(self, t=None):
            return t >= 4

        def muster_senden(self, spuren):
            pass

    a, fehler = Attrappe(), []
    for t in (0, 5):
        a.schritt_setzen(t, 0, a.neuer_schritt(t))
        a.schritt_setzen(t, 1, a.vorgabe[:6])                          # auch ein kurzer Schritt von anderswo wird ergänzt
        for k in (0, 1):
            s = a.muster["spuren"][t][k]
            if len(s) != 7:
                fehler.append(f"Spur {t}: Schritt mit {len(s)} statt 7 Feldern")
        if a.muster["spuren"][t][0] is a.vorgabe:
            fehler.append("neuer Schritt teilt sich die Liste mit der Vorgabe")
    if a.muster["spuren"][0][0] != [96, 0, 1, 70, 2, 0, -20]:
        fehler.append(f"Drum-Schritt aus der Vorgabe falsch: {a.muster['spuren'][0][0]}")
    if a.muster["spuren"][5][0] != [96, 5, 3, 70, 2, 1, -20]:
        fehler.append(f"Synth-Schritt aus der Vorgabe falsch: {a.muster['spuren'][5][0]}")
    return fehler


def main():
    saaten = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    anzahl, fehler = pruefe_stile(saaten)
    fehler += pruefe_alte_datei() + pruefe_oberflaeche()
    print(f"Rundlauf: {anzahl} gewürfelte Projekte (alle Stile, alle Würfel-Arten, die Hälfte bearbeitet) gespeichert und geladen")
    gruppen = {}
    for f in fehler:
        gruppen.setdefault(re.sub(r"\d+", "#", f.split(": ", 1)[-1])[:80], f)
    for f in gruppen.values():
        print("  FEHLER:", f)
    if fehler:
        print(f"{len(fehler)} Fehler")
        sys.exit(1)
    print("Alles bleibt beim Speichern und Laden gleich.")


if __name__ == "__main__":
    main()
