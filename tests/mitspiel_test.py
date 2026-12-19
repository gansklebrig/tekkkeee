#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mitspielen: „Tekk hört zu“ (ab 1.48) – sie dünnt die Melodie aus, solange er spielt, und antwortet in seinen Pausen.

  1. Erkennen (mitspiel.py, rein rechnend): künstliches Handpan-Spiel als MIDI – Phrasen mit Pausen, dichtes Dauerfeuer,
     einzelne Töne, Wirbel, gar keine Noten (nur Clock). „spielt“ / „Pause“ mit Hysterese, taktbezogen, einstellbar.
  2. Platz machen: die Versätze je Stärke (leicht · mittel · ganz), der Verlauf über 1–2 Takte, stetig ohne Sprung.
  3. Antworten: Hook · Echo · Frage–Antwort – in der Leiter, höchstens 1–2 Takte, Echo nie eine stumpfe Wiederholung.
  4. Tempo aus dem Spiel: Grooves werden erkannt, freies Spiel ergibt keinen Vorschlag.
  5. In der Maschine: Standard aus (dann exakt das heutige Verhalten), Menü, Schnellgriff MIXER + REC mit LED, Zeile in
     der Leiste, falscher MIDI-Kanal, keine Handpan-Noten, Probe-Mitschrift, „Kette hält“ und zweite Stimme zusammen.
  6. Am Klang-Kern: der Anteil der Melodie im Ton sinkt, während er spielt, und steigt danach wieder – stetig, ohne
     Knackser; die Antwort beginnt auf einer Taktgrenze und klingt; „aus“ ändert nichts; Rechenlast.

  python3 tests/mitspiel_test.py [ORDNER-FÜR-FOTOS]"""
import os
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
sys.path.insert(0, os.path.join(os.path.dirname(HIER), "werkzeug"))
TMP = tempfile.mkdtemp(prefix="tekk-mitspiel-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TM_DATEN=TMP, TM_UI_SOCK=TMP + "/ui.sock", TM_KEIN_JACK_SUCHEN="1",
                  TM_TON_SOCK=TMP + "/ton.sock", TM_TASTEN_SOCK=TMP + "/tasten.sock", TM_TON_SHM=TMP + "/zustand", TM_TON_PID=TMP + "/ton.pid",
                  TM_GERAETE=TMP + "/geraete.json", TM_KEINE_TASTEN="1", TM_GROESSE="800x480", TM_KEINE_FERN="1", TM_KEINE_BERICHTE="1",
                  TM_DIN="/dev/null/nichts")
import pygame  # noqa: E402

import bogen  # noqa: E402
import generator  # noqa: E402
import maschine  # noqa: E402
import mitspiel  # noqa: E402
import modell as M  # noqa: E402

FOTOS = sys.argv[1] if len(sys.argv) > 1 else None
fehler = []
maschine.bauen()                   # den Klang-Kern gleich hier übersetzen: später bauen die Oberfläche und der Lauf am Kern sonst gleichzeitig


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


# ---------------------------------------------------------------------------------------------------------
# Künstliches Handpan-Spiel (D Kurd: Ding D3 + Tonfelder)
# ---------------------------------------------------------------------------------------------------------
D_KURD = [50, 57, 58, 60, 62, 64, 65, 67, 69]
BILD = 0.025                       # so oft ruft die Oberfläche takt() auf (40 Bilder je Sekunde)


def spiel(art, takt_s, takte=4):
    """→ [(Zeit, Note, Stärke)] eines Spielmusters über „takte“ Takte, ab Zeit 0"""
    s16 = takt_s / 16.0
    raus = []
    if art == "phrase":                                        # Achtel, der Ding auf der Eins
        for j in range(int(takte * 8)):
            raus.append((j * 2 * s16, D_KURD[0] if j % 8 == 0 else D_KURD[1 + (j * 3) % 8], 112 if j % 8 == 0 else 92))
    elif art == "dauerfeuer":                                  # Sechzehntel ohne Pause
        for j in range(int(takte * 16)):
            raus.append((j * s16, D_KURD[1 + (j * 5) % 8], 96))
    elif art == "einzeln":                                     # ein Ton alle zwei Takte
        for j in range(max(1, int(takte / 2))):
            raus.append((j * 2 * takt_s, D_KURD[0], 80))
    elif art == "wirbel":                                      # ein kurzer Wirbel, dann nichts
        for j in range(12):
            raus.append((j * 0.035, D_KURD[2 + j % 6], 70))
    return raus


def laufen(ms, e, p, dauer, noten, bpm, start_takt=0, spielt_musik=True, dt=BILD):
    """Die Oberfläche nachspielen: Bild für Bild Noten einspeisen und takt() aufrufen.
    → [(Zeit, Takt, Zustand, f, Versatz, Antwort, Antwort-aus)]"""
    raus, i, t = [], 0, 0.0
    takt_s = mitspiel.takt_sekunden(bpm)
    noten = sorted(noten)
    while t < dauer:
        t += dt
        while i < len(noten) and noten[i][0] <= t:
            ms.note(noten[i][1], noten[i][2], t)
            i += 1
        takt_nr = start_takt + int(t / takt_s)
        plan = ms.takt(t, e, p, 2, bpm, takt_nr, int((t % takt_s) / takt_s * 16), spielt_musik)
        raus.append((t, takt_nr, plan["zustand"], ms.f, plan["versatz"], plan["antwort"], plan["antwort_aus"]))
    return raus


def zustaende(lauf):
    """die Folge der Zustände ohne Wiederholungen: [("spielt", ab Sekunde), …]"""
    raus = []
    for t, _tk, z, _f, _v, _a, _aus in lauf:
        if not raus or raus[-1][0] != z:
            raus.append((z, round(t, 2)))
    return raus


p0 = generator.erzeugen("Ambient-Techno", saat=7, grundton=2)
BPM = float(p0["g"]["bpm"])
TAKT_S = mitspiel.takt_sekunden(BPM)
E_AN = dict(mitspiel.STANDARD, hoert_zu=True)

print("1. Erkennen: spielt / Pause mit Hysterese, taktbezogen")
# Phrase (4 Takte) – Pause (4 Takte) – Phrase
noten = spiel("phrase", TAKT_S, 4) + [(8 * TAKT_S + z, n, v) for z, n, v in spiel("phrase", TAKT_S, 4)]
ms = mitspiel.Mitspiel()
lauf = laufen(ms, dict(E_AN, hoert_antwort="aus"), p0, 16 * TAKT_S, noten, BPM)
zs = zustaende(lauf)
pruef([z for z, _ in zs] == ["pause", "spielt", "pause", "spielt"] or [z for z, _ in zs][:4] == ["pause", "spielt", "pause", "spielt"],
      f"Phrase – Pause – Phrase: {[z for z, _ in zs]}")
ein1 = next(t for z, t in zs if z == "spielt")
aus1 = next(t for (z, t), nr in zip(zs, range(len(zs))) if z == "pause" and nr > 0)
pruef(ein1 <= 0.5, f"er setzt ein: nach {ein1:.2f} s erkannt (zwei Anschläge in einem Dreiviertel-Takt)")
pruef(TAKT_S * 0.9 <= aus1 - 4 * TAKT_S + (4 * TAKT_S - noten[31][0]) <= TAKT_S * 1.6,
      f"Pause erst nach einem Takt ohne Anschlag (erkannt {aus1:.2f} s, letzter Anschlag {noten[31][0]:.2f} s)")

# Dauerfeuer: durchgehend „spielt“
ms2 = mitspiel.Mitspiel()
lauf2 = laufen(ms2, dict(E_AN, hoert_antwort="aus"), p0, 8 * TAKT_S, spiel("dauerfeuer", TAKT_S, 8), BPM)
pruef(all(z == "spielt" for _t, _tk, z, _f, _v, _a, _x in lauf2[20:]), "dichtes Dauerfeuer: durchgehend „du spielst“")
pruef(ms2.ohr.aktivitaet > 0.85 and ms2.dyn() > 0.5, f"Spielaktivität geglättet {ms2.ohr.aktivitaet:.2f}, Dynamik {ms2.dyn():+.2f}")

# einzelne Töne: nie „spielt“
ms3 = mitspiel.Mitspiel()
lauf3 = laufen(ms3, dict(E_AN, hoert_antwort="aus"), p0, 8 * TAKT_S, spiel("einzeln", TAKT_S, 8), BPM)
pruef(all(z != "spielt" for _t, _tk, z, _f, _v, _a, _x in lauf3), "einzelne Töne alle zwei Takte: kein „du spielst“ (ein Ton lässt nichts springen)")
pruef(all(not v for _t, _tk, _z, _f, v, _a, _x in lauf3), "… und kein einziger Versatz")

# Wirbel: zählt als Spiel, danach gleich wieder Pause
ms4 = mitspiel.Mitspiel()
lauf4 = laufen(ms4, dict(E_AN, hoert_antwort="aus"), p0, 4 * TAKT_S, spiel("wirbel", TAKT_S), BPM)
z4 = [z for z, _ in zustaende(lauf4)]
pruef("spielt" in z4 and z4[-1] == "pause", f"kurzer Wirbel: kurz „spielt“, dann wieder Pause ({z4})")

# gar keine Noten (nur Clock): nichts passiert
ms5 = mitspiel.Mitspiel()
lauf5 = laufen(ms5, dict(E_AN, hoert_antwort="Hook"), p0, 4 * TAKT_S, [], BPM)
pruef(all(z == "still" and not v and a is None for _t, _tk, z, _f, v, a, _x in lauf5), "nur Clock, keine Noten: nichts passiert, kein Versatz, keine Antwort")
pruef(ms5.text_menue(E_AN) == "an · keine Handpan-Noten gesehen", f"Menü sagt es: „{ms5.text_menue(E_AN)}“")

# „Pause ab“ einstellbar
for takte in mitspiel.PAUSE_TAKTE:
    ms6 = mitspiel.Mitspiel()
    ms6.stellen(dict(E_AN, hoert_pause=takte))
    l6 = laufen(ms6, dict(E_AN, hoert_pause=takte, hoert_antwort="aus"), p0, 6 * TAKT_S, spiel("phrase", TAKT_S, 2), BPM)
    ende = next((t for z, t in zustaende(l6)[1:] if z == "pause"), None)
    letzt = max(z for z, _n, _v in spiel("phrase", TAKT_S, 2))
    pruef(ende is not None and abs((ende - letzt) - takte * TAKT_S) < 0.12 + BILD * 2,
          f"„Pause ab {mitspiel.PAUSE_TEXT[takte]}“: erkannt {ende - letzt:.2f} s nach dem letzten Anschlag (soll {takte * TAKT_S:.2f} s)")

print("2. Platz machen: Pegel, Filter, Dichte – stetig über 1–2 Takte")
for platz, (vol, cut, dichte, _zw) in mitspiel.PLATZ_WERTE.items():
    msx = mitspiel.Mitspiel()
    lx = laufen(msx, dict(E_AN, hoert_platz=platz, hoert_antwort="aus"), p0, 6 * TAKT_S, spiel("phrase", TAKT_S, 6), BPM)
    v_ende = lx[-1][4]
    pruef(abs(v_ende.get((5, "vol"), 1.0) - vol) < 0.01 and abs(v_ende.get((5, "cut"), 0.0) - cut) < 0.01,
          f"„{platz}“: Melodie Pegel ×{v_ende.get((5, 'vol'), 1.0):.3f}, Filter {v_ende.get((5, 'cut'), 0.0):+.2f}")
    if dichte < 0.999:
        pruef(abs(v_ende.get((5, "dichte"), 1.0) - dichte) < 0.01, f"„{platz}“: Melodie ausgedünnt (Dichte {v_ende.get((5, 'dichte'), 1.0):.2f})")
    pruef(v_ende.get((6, "vol"), 1.0) < 0.95 and v_ende.get((7, "vol"), 1.0) < 0.95,
          f"„{platz}“: Akkord/Fläche {v_ende.get((6, 'vol'), 1.0):.2f} und Effekt-Würfe {v_ende.get((7, 'vol'), 1.0):.2f} treten zurück (Bereich der Handpan frei)")
    pruef(not lx[-1][5] and all(not x[6] for x in lx), f"„{platz}“: keine Antwort, solange „Antwort“ aus ist")

# Verlauf: stetig, 1–2 Takte, nie ein Sprung
msv = mitspiel.Mitspiel()
noten_v = spiel("phrase", TAKT_S, 4) + [(8 * TAKT_S + z, n, v) for z, n, v in spiel("phrase", TAKT_S, 4)]
lv = laufen(msv, dict(E_AN, hoert_platz="ganz", hoert_antwort="aus"), p0, 16 * TAKT_S, noten_v, BPM)
kurve = [x[4].get((5, "vol"), 1.0) for x in lv]
spruenge = max(abs(b - a) for a, b in zip(kurve, kurve[1:]))
pruef(spruenge < 0.02, f"der Pegelverlauf ist stetig: größter Sprung je Bild {spruenge:.4f} (kein Knackser)")
rein = next(i for i, v in enumerate(kurve) if v < 0.02) * BILD - next(i for i, v in enumerate(kurve) if v < 0.98) * BILD
pruef(0.8 * TAKT_S <= rein <= 2.2 * TAKT_S, f"hinein über {rein / TAKT_S:.2f} Takte")
ab = next(i for i, v in enumerate(kurve) if v < 0.02)
raus_i = next(i for i in range(ab, len(kurve)) if kurve[i] > 0.98)
zurueck = (raus_i - next(i for i in range(ab, len(kurve)) if kurve[i] > 0.02)) * BILD
pruef(0.4 * TAKT_S <= zurueck <= 2.4 * TAKT_S, f"wieder heraus über {zurueck / TAKT_S:.2f} Takte")
pruef(kurve[0] == 1.0 and min(kurve) < 0.02 and max(kurve[int(6 * TAKT_S / BILD):int(8 * TAKT_S / BILD)]) > 0.98,
      "vorher voller Pegel, während er spielt ganz zurückgenommen, in seiner Pause wieder voll da")

print("3. Antworten: Hook · Echo · Frage–Antwort")
skala = p0.get("skala") or "Moll"
stufen = set(M.SKALEN[skala])
for art in ("Hook", "Echo", "Frage–Antwort"):
    msa = mitspiel.Mitspiel()
    la = laufen(msa, dict(E_AN, hoert_antwort=art), p0, 10 * TAKT_S, spiel("phrase", TAKT_S, 4), BPM)
    gesetzt = [x for x in la if x[5]]
    pruef(len(gesetzt) == 1, f"{art}: genau eine Antwort je Pause ({len(gesetzt)})")
    if not gesetzt:
        continue
    schritte, laenge, name = gesetzt[0][5]
    pruef(laenge in (16, 32), f"{art}: {laenge // 16} Takt(e) lang – nie länger als zwei ({name})")
    toene = [s[2] for s in schritte.values()]
    pruef(all(t % 12 in stufen for t in toene), f"{art}: alle Töne liegen in der Leiter {skala} ({sorted(set(t % 12 for t in toene))})")
    pruef(all(s[1] < 110 for s in schritte.values()), f"{art}: keine Akzente (bleibt im Synth-Raum und in den Mischregeln)")
    pruef(all(0 <= k_ < laenge for k_ in schritte), f"{art}: alle Schritte liegen im Fenster")
    # die Antwort endet von selbst wieder
    aus = [x for x in la if x[6]]
    pruef(len(aus) == 1 and aus[0][1] - gesetzt[0][1] == 1 + laenge // 16,
          f"{art}: sie endet nach {aus[0][1] - gesetzt[0][1] - 1} Takt(en) von selbst (das Zusatzmuster beginnt erst am nächsten Taktanfang)")

# Frage–Antwort endet auf dem Grundton
s_fa, n_fa, _ = mitspiel.antwort_bauen("Frage–Antwort", p0, 2, [], 2, TAKT_S)
letzt_fa = s_fa[max(s_fa)][2]
pruef(letzt_fa % 12 == 0, f"Frage–Antwort endet auf dem Grundton ({letzt_fa} Halbtöne = {M.NOTEN[letzt_fa % 12]})")

# Hook: der Kopf des Hooks der Variation
L_hook, _ = bogen.noten_von(p0, 2)
s_h, n_h, _ = mitspiel.antwort_bauen("Hook", p0, 2, [], 1, TAKT_S)
pruef(s_h and all(any(x["p"] == k_ for x in L_hook) for k_ in s_h), "Hook: genau die Töne des Hooks (sein Kopf), nichts Erfundenes")

# Echo: sein Motiv, variiert – nie eine stumpfe Wiederholung
grund = int(p0.get("grundton", 0))
motiv = [(n, 100, i * TAKT_S / 8.0) for i, n in enumerate([50, 57, 62, 65, 69])]
varianten, stumpf = set(), 0
for nr in range(6):
    s_e, n_e, name_e = mitspiel.antwort_bauen("Echo", p0, 2, motiv, 2, TAKT_S, nr)
    if not s_e:
        continue
    varianten.add(name_e)
    folge_e = [s_e[k_][2] for k_ in sorted(s_e)]
    roh = [bogen.ton({"s": bogen.stufe(n - grund, skala)[0], "c": 0}, skala) for n, _v, _z in motiv]
    if [t - folge_e[0] for t in folge_e] == [t - roh[0] for t in roh]:
        stumpf += 1
    pruef(all(t % 12 in stufen for t in folge_e), f"Echo {nr}: in der Leiter ({name_e})")
    pruef(max(folge_e) - min(folge_e) <= 24, f"Echo {nr}: nicht weiter als zwei Oktaven ({max(folge_e) - min(folge_e)} Halbtöne)")
pruef(stumpf == 0, f"Echo wiederholt nie stumpf ({stumpf} von 6)")
pruef(len(varianten) >= 2, f"Echo wechselt die Art der Variation: {sorted(varianten)}")

# Wiedereinsatz bricht die Antwort weich ab
msb = mitspiel.Mitspiel()
noten_b = spiel("phrase", TAKT_S, 2) + [(4.2 * TAKT_S + z, n, v) for z, n, v in spiel("phrase", TAKT_S, 2)]
lb = laufen(msb, dict(E_AN, hoert_antwort="Echo"), p0, 8 * TAKT_S, noten_b, BPM)
gesetzt_b = [x for x in lb if x[5]]
aus_b = [x for x in lb if x[6]]
pruef(bool(gesetzt_b) and bool(aus_b) and aus_b[0][0] < gesetzt_b[0][0] + (1 + gesetzt_b[0][5][1] // 16) * TAKT_S,
      "setzt er wieder ein, hört die Antwort sofort auf, neue Töne zu setzen (Ausklang, kein Abschneiden)")
kurve_b = [x[3] for x in lb]
pruef(max(abs(b - a) for a, b in zip(kurve_b, kurve_b[1:])) < 0.06, "auch beim Abbruch gleitet der Platz (kein Sprung)")

print("4. Tempo aus dem Spiel (nur Vorschlag)")
for bpm_soll in (96.0, 120.0, 140.0):
    ts = mitspiel.takt_sekunden(bpm_soll)
    ohr = mitspiel.Zuhoerer()
    for j in range(40):                                        # Achtel, kräftig auf den Vierteln
        ohr.note(D_KURD[j % 9], 118 if j % 2 == 0 else 88, j * ts / 8.0)
    bpm, sicher = ohr.tempo(110.0)
    pruef(bpm > 0 and abs(bpm - bpm_soll) < 2.5, f"Groove bei {bpm_soll:.0f} BPM erkannt: {bpm:.1f} BPM (Sicherheit {sicher:.2f})")
ohr_frei = mitspiel.Zuhoerer()
for j, z in enumerate([0.0, 0.37, 0.91, 1.05, 1.9, 2.6, 2.72, 3.9, 4.4, 5.6, 6.05, 7.3, 8.8, 9.1]):
    ohr_frei.note(D_KURD[j % 9], 80, z)
bpm_frei, s_frei = ohr_frei.tempo(110.0)
pruef(bpm_frei == 0, f"freies Spiel ohne Puls: kein Vorschlag (Sicherheit {s_frei:.2f})")
pruef(mitspiel.Zuhoerer().tempo(110.0) == (0.0, 0.0), "ohne Anschläge: kein Vorschlag")

print("5. In der Maschine")
import ansichten  # noqa: E402
import steuerung as ST  # noqa: E402
import tekk  # noqa: E402

app = tekk.App()


def foto(name):
    if FOTOS:
        os.makedirs(FOTOS, exist_ok=True)
        app.toast = ("", 0.0)
        ansichten.zeichnen(app)
        pygame.image.save(app.s, os.path.join(FOTOS, f"mitspiel-{name}.png"))


pruef(app.e.get("hoert_zu", False) is False and not app.hoert_zu(), "Standard: „Tekk hört zu“ ist aus (er entscheidet)")
app.projekt = generator.erzeugen("Ambient-Techno", saat=7, grundton=2)
app.alles_senden()
befehle = []
app.ton.cmd = lambda **b: befehle.append(b)                    # alles, was an den Kern ginge, mitschreiben

# aus: exakt das heutige Verhalten
for i in range(40):
    app.handpan_note(D_KURD[i % 9], 1, 100)
pruef(app.mitspiel.ohr.gesehen == 0 and not app.hoert_text and app.handpan_leiste() is None,
      "aus: der Zuhörer hört nicht mit, keine Zeile in der Leiste")
pruef(app.hoert_takt_lauf(time.monotonic(), None) == {} and not befehle, "aus: kein einziger Befehl an den Kern")

# Menü
app.menue_alles()
zeilen = {str(z_.get("text", ""))[:30]: z_ for z_ in app.liste.zeilen}
for text_ in ("Tekk hört zu – sie dünnt die Me", "Platz machen", "Antwort in seinen Pausen", "Pause ab (so lange ohne Ansch", "Dynamik folgen (dichtes, kräft"):
    pruef(any(k_.startswith(text_[:24]) for k_ in zeilen), f"Menüzeile „{text_[:24]}…“")
zl = next(z_ for z_ in app.liste.zeilen if str(z_.get("text", "")).startswith("Tekk hört zu"))
pruef(zl["wert"]() == "aus", "Menü: „aus“")
zl["ok"]()
pruef(app.hoert_zu() and app.e["hoert_platz"] == "mittel" and app.e["hoert_antwort"] == "Hook" and app.e["hoert_pause"] == 1.0,
      f"an → sinnvolle Vorgaben: {app.e['hoert_platz']} · {app.e['hoert_antwort']} · {mitspiel.PAUSE_TEXT[app.e['hoert_pause']]}")
pruef(app.e.get("hoert_dynamik") is False, "„Dynamik folgen“ bleibt aus, bis er es einschaltet")
zp = next(z_ for z_ in app.liste.zeilen if str(z_.get("text", "")) == "Platz machen")
werte_p = []
for _ in range(4):
    werte_p.append(mitspiel.wert(app.e, "hoert_platz"))
    zp["dreh"](1)
pruef(werte_p == ["mittel", "ganz", "leicht", "mittel"], f"Platz machen drehen: {werte_p}")
za = next(z_ for z_ in app.liste.zeilen if str(z_.get("text", "")) == "Antwort in seinen Pausen")
werte_a = []
for _ in range(5):
    werte_a.append(mitspiel.wert(app.e, "hoert_antwort"))
    za["dreh"](1)
pruef(werte_a == ["Hook", "Echo", "Frage–Antwort", "aus", "Hook"], f"Antwort drehen: {werte_a}")
# Regler drücken = zurück auf den Grundwert
for zl_, key_ in ((zp, "hoert_platz"), (za, "hoert_antwort"),
                  (next(z_ for z_ in app.liste.zeilen if str(z_.get("text", "")).startswith("Pause ab")), "hoert_pause")):
    zl_["dreh"](1)
    zl_["ok"]()
    pruef(mitspiel.wert(app.e, key_) == mitspiel.STANDARD[key_], f"Regler drücken = Grundwert ({key_} → {mitspiel.wert(app.e, key_)})")
foto("menue")
app.liste = None
app.e["hoert_antwort"] = "Hook"
app.einst_speichern()

# Schnellgriff MIXER + REC, Licht
app.halt = "MIXER"
titel, k, _ = ST.karte(app)
pruef(k.get("REC", ("", None))[0].startswith("Tekk hört zu"), f"Tastenkarte: MIXER halten → REC = „{k.get('REC', ('', None))[0]}“")
hell_an = k["REC"][1]
ST.taste(app, "REC", True)
pruef(not app.hoert_zu(), "MIXER + REC schaltet aus")
_, k2, _ = ST.karte(app)
pruef(k2["REC"][1] != hell_an and sum(k2["REC"][1]) < sum(hell_an), "die LED zeigt den Zustand (aus = dunkler)")
ST.taste(app, "REC", True)
pruef(app.hoert_zu(), "… und wieder an")
pruef(all(not (c_[2] > max(c_[0], c_[1]) and c_[0] < c_[2] * 0.5) for _, c_ in ST.karte(app)[1].values()), "kein Blau in der Tastenkarte")
foto("karte")
app.halt = None

# Zeile in der Leiste
app.e["hoert_antwort"] = "Hook"
app.mitspiel.ohr.vergessen()
app.hoert_text = ""
jetzt = time.monotonic()
for i in range(8):
    app.handpan_note(D_KURD[i % 9], 1, 100)
app.hoert_takt_lauf(jetzt, None)
hp = app.handpan_leiste()
pruef(hp is not None and hp[0] == "hört zu · du spielst" and not hp[2], f"Leiste: „{hp[0] if hp else None}“ (klein, kein Knopf)")
pruef(len(app.mitspiel.ohr.anschlaege) == 8, f"an: die Anschläge kommen an ({len(app.mitspiel.ohr.anschlaege)})")
foto("leiste")

# falscher MIDI-Kanal (der „Kanal rein“ aus dem MIDI-Weg – hier fest vorgegeben, damit nichts vom Gerät abhängt)
app.mitspiel.ohr.vergessen()
kanal_echt = app.handpan_kanal
try:
    app.handpan_kanal = lambda: 1                               # nur Kanal 1 gilt als Handpan
    for i in range(20):
        app.handpan_note(D_KURD[i % 9], 5, 100)                 # Keytar auf Kanal 5
    pruef(len(app.mitspiel.ohr.anschlaege) == 0, "falscher MIDI-Kanal (Keytar auf 5, Handpan auf 1): nichts wird gezählt")
    for i in range(4):
        app.handpan_note(D_KURD[i % 9], 1, 100)
    pruef(len(app.mitspiel.ohr.anschlaege) == 4, "der eingestellte Kanal zählt")
    app.handpan_kanal = lambda: 0
    for i in range(4):
        app.handpan_note(D_KURD[i % 9], 7, 100)                 # „alle Kanäle“: jede Quelle, die selbst Noten spielt
    pruef(len(app.mitspiel.ohr.anschlaege) == 8, "ohne eingestellten Kanal zählen alle Nicht-Clock-Quellen")
finally:
    app.handpan_kanal = kanal_echt

# zusammen mit Bögen, zweiter Stimme und „Kette hält“
app.mitspiel.ohr.vergessen()
app.spielmethode_setzen("bogen")
app.zweitstimme_setzen("immer")
app.e["lied"] = True
app.kette_haelt = True
befehle.clear()
for i in range(12):
    app.handpan_note(D_KURD[i % 9], 1, 104)
v = app.hoert_takt_lauf(time.monotonic(), None)
pruef(v.get((5, "vol"), 1.0) <= 1.0 and any(b.get("c") == "zweit" and b.get("an") == 0 for b in befehle),
      "mit Bögen und zweiter Stimme: die zweite Stimme schweigt, solange er spielt")
app.hoert_schalten(False)
pruef(any(b.get("c") == "zweit" and b.get("an") == 1 for b in befehle), "„hört zu“ aus: die zweite Stimme kommt zurück")
app.kette_haelt = False

# zusammen mit „Tonart folgt der Handpan“
app.hoert_schalten(True)
app.e["tonart_handpan"] = "vorschlagen"
app.ohr = __import__("gehoer").Ohr()
app.ohr.halte_s = 0.0
app.mitspiel.ohr.vergessen()
app.projekt = generator.erzeugen("Techno", saat=11, grundton=9, skala="Dorisch")
app.alles_senden()
import random as _r  # noqa: E402
_rr = _r.Random(3)
for _ in range(40):
    app.handpan_note(D_KURD[0] if _rr.random() < 0.22 else _rr.choice(D_KURD[1:]), 1, 100)
app.hoert_takt_lauf(time.monotonic(), None)
pruef(app.hp_vorschlag is not None and len(app.mitspiel.ohr.anschlaege) > 0,
      "„Tonart folgt der Handpan“ und „Tekk hört zu“ hören zusammen mit (Vorschlag da, Anschläge gezählt)")
hp2 = app.handpan_leiste()
pruef(hp2 is not None and hp2[0].startswith("Handpan: ") and hp2[2], f"der Tonart-Vorschlag geht vor der Zeile des Zuhörers ({hp2[0] if hp2 else None})")
app.e["tonart_handpan"] = "aus"

# Probe-Mitschrift
zeilen_ms = []
app.ms.an = lambda: True
app.ms._ereignis = lambda art, text: zeilen_ms.append((art, text))
app.hoert_schalten(True)
app.e["hoert_antwort"] = "Hook"
app.mitspiel.ohr.vergessen()
app.hoert_text = ""
for i in range(12):
    app.handpan_note(D_KURD[i % 9], 1, 100)
app.hoert_takt_lauf(time.monotonic(), None)
pruef(any("hört zu: du spielst" in t for _a, t in zeilen_ms), f"Probe-Mitschrift schreibt mit: {[t for _a, t in zeilen_ms][:3]}")

print("6. Am Klang-Kern: der Anteil der Melodie sinkt und kommt zurück")
try:
    import ctypes
    import numpy as np
    import lied_hoerprobe as H
    import regie as R
except Exception as e_:                                        # pragma: no cover
    print("   übersprungen:", e_)
    np = None
if np is not None:
    # Der Track für diese Mess-Strecke ist festgelegt (ab 1.62): Gemessen wird, wie der Zuhörer die Melodie zurücknimmt und in
    # den Pausen antwortet – dafür muss die Melodie durchspielen. Seit 1.59 würfelt der Track-Charakter auch absichtlich
    # sparsame Melodien („Weite“: wenige Töne, viel Raum), und in Ambient-Techno tragen Haupt, Break und Nackt ohnehin keine.
    # Mit dem gewürfelten Charakter landete die Messung auf Takten ohne einen einzigen Melodieton und verglich Stille mit
    # Stille. Charakter und Liedform sind darum vorgegeben; am Zuhörer ändert das nichts.
    HOERT_TRACK = (("Ambient-Techno",), dict(saat=7, grundton=2, charakter="Erzähler", form="Flächen-Aufbau"))

    def kern_lauf(hoert_an, platz="ganz", antwort="Hook", sek=24.0, m=None, dynamik=False):
        """Lied mit Regie rechnen und dabei „Tekk hört zu“ mitlaufen lassen.
        → (Ton, [(Sekunde, Energie der Melodie)], Befehle des Zuhörers, Rechenzeiten)"""
        p = H.stauchen(generator.erzeugen(*HOERT_TRACK[0], **HOERT_TRACK[1]), sek)
        lauf = H.Lauf(p, None, m=m)
        bpm = float(p["g"]["bpm"])
        takt_s = mitspiel.takt_sekunden(bpm)
        noten = []
        for runde in range(1 + int(sek / (8 * takt_s)) + 1):   # je 4 Takte spielen, 4 Takte Pause
            noten += [(runde * 8 * takt_s + z, n, vv) for z, n, vv in spiel("phrase", takt_s, 4)]
        noten.sort()
        ms_ = mitspiel.Mitspiel()
        e_h = dict(mitspiel.STANDARD, hoert_zu=True, hoert_platz=platz, hoert_antwort=antwort, hoert_dynamik=dynamik)
        energie = (ctypes.c_double * 8)()
        kurve, zusatz_an, i_n = [], False, 0
        n_bl = int(sek * H.RATE / H.BLOCK)
        aus = np.zeros((n_bl * H.BLOCK, 2), np.float32)
        a_, b_ = np.zeros(H.BLOCK, np.float32), np.zeros(H.BLOCK, np.float32)
        for i in range(n_bl):
            t = i * H.BLOCK / H.RATE
            if hoert_an:
                while i_n < len(noten) and noten[i_n][0] <= t:
                    ms_.note(noten[i_n][1], noten[i_n][2], t)
                    i_n += 1
                z_ = lauf.m.kern.zu
                plan = ms_.takt(t, e_h, p, int(z_[2]), bpm, int(z_[18]), int(z_[1]), bool(z_[0] > 0.5))
                lauf.versatz_dazu = plan["versatz"]
                if plan["antwort_aus"] and zusatz_an:
                    zusatz_an = False
                    lauf.regie.antwort_aus()
                if plan["antwort"] and lauf.regie.antwort_frei():
                    s_, l_, _nm = plan["antwort"]
                    zusatz_an = lauf.regie.antwort_senden({5: s_}, l_)
            lauf.schritt(a_, b_)
            aus[i * H.BLOCK:(i + 1) * H.BLOCK, 0] = a_
            aus[i * H.BLOCK:(i + 1) * H.BLOCK, 1] = b_
            lauf.m.kern.lib.tm_spur_energie(energie)
            kurve.append((t, float(energie[5])))
        return aus, kurve, ms_, lauf

    def fenster(kurve, sek=0.5):
        """die Energie der Melodie in Fenstern von „sek“ Sekunden → [(Sekunde, dB)]"""
        raus, eimer = [], {}
        for t, e2 in kurve:
            eimer.setdefault(int(t / sek), []).append(e2)
        for k_ in sorted(eimer):
            s_ = sum(eimer[k_])
            raus.append((k_ * sek, 10.0 * np.log10(s_ + 1e-12)))
        return raus

    m_kern = H.maschine_neu()
    x_an, kurve_an, ms_an, lauf_an = kern_lauf(True, platz="ganz", antwort="Hook", m=m_kern)
    x_aus, kurve_aus, _ms, lauf_aus = kern_lauf(False, m=m_kern)
    takt_s = mitspiel.takt_sekunden(float(generator.erzeugen(*HOERT_TRACK[0], **HOERT_TRACK[1])["g"]["bpm"]))
    f_an, f_aus = fenster(kurve_an), fenster(kurve_aus)
    # während er spielt (Takt 1–4, also ~0 … 4 Takte) soll die Melodie leiser sein als in seiner Pause (Takt 5–8)
    spielt_db = [d for t, d in f_an if 1.5 * takt_s <= t < 4.0 * takt_s]
    pause_db = [d for t, d in f_an if 5.5 * takt_s <= t < 7.5 * takt_s]
    pruef(bool(spielt_db) and bool(pause_db) and np.mean(pause_db) - np.mean(spielt_db) > 10.0,
          f"„ganz“: die Melodie tritt um {np.mean(pause_db) - np.mean(spielt_db):.1f} dB zurück, solange er spielt, und kommt danach wieder")
    leise = [d for t, d in f_aus if 1.5 * takt_s <= t < 4.0 * takt_s]
    pruef(np.mean(leise) - np.mean(spielt_db) > 8.0, f"… „hört zu“ aus: die Melodie bleibt, wie sie ist ({np.mean(leise):.1f} dB)")
    pruef(np.all(np.isfinite(x_an)) and np.max(np.abs(x_an)) < 1.0, "der Ton bleibt sauber (keine NaN, keine Übersteuerung)")
    # kein Knackser: die Hüllkurve der Summe springt nirgends
    hue = np.sqrt(np.mean(np.reshape((x_an[:, 0] + x_an[:, 1]) ** 2 / 4.0, (-1, 256)), axis=1))
    spr = float(np.max(np.abs(np.diff(hue))))
    hue_aus = np.sqrt(np.mean(np.reshape((x_aus[:, 0] + x_aus[:, 1]) ** 2 / 4.0, (-1, 256)), axis=1))
    pruef(spr <= float(np.max(np.abs(np.diff(hue_aus)))) * 1.3 + 0.01,
          f"keine Sprünge im Ton: größter Hüllkurven-Sprung {spr:.3f} (ohne Zuhörer {float(np.max(np.abs(np.diff(hue_aus)))):.3f})")
    # Antwort: beginnt auf einer Taktgrenze
    antworten = [(b_["ab"], nr) for nr, b_ in lauf_an.befehle if b_.get("c") == "zusatz" and (int(b_["maske"]) >> 5 & 1)]
    pruef(bool(antworten) and all(ab == 0 for ab, _ in antworten),
          f"die Antwort beginnt immer auf der Eins des nächsten Takts ({len(antworten)} Antworten, ab = {sorted(set(ab for ab, _ in antworten))})")
    pruef(not any(b_.get("c") == "zusatz" and (int(b_["maske"]) >> 5 & 1) for _nr, b_ in lauf_aus.befehle), "„aus“: kein Zusatzmuster auf der Melodie-Spur")
    # „aus“ ändert den Ton nicht: dieselbe Regie, dieselben Versätze
    # die Regie rührt die Effekt-Spur (7) nie an – ein Versatz dort kommt also nur vom Zuhörer
    eigen = lambda bef: [1 for _nr, b_ in bef if b_.get("c") == "regie_versatz" for t_, art_, _w in b_["w"] if t_ == 7 and art_ == R.RV["dichte"]]  # noqa: E731
    pruef(not eigen(lauf_aus.befehle), "„aus“: kein einziger Versatz vom Zuhörer (die Regie allein, wie bisher)")
    pruef(len(eigen(lauf_an.befehle)) >= 2, f"„an“: der Zuhörer nimmt die Effekt-Würfe zurück ({len(eigen(lauf_an.befehle))} Versätze)")
    # Rechenlast
    ohne = float(np.mean(lauf_aus.zeit)) / (H.BLOCK / H.RATE)
    mit = float(np.mean(lauf_an.zeit)) / (H.BLOCK / H.RATE)
    t0 = time.perf_counter()
    for _ in range(2000):
        ms_an.takt(time.monotonic(), dict(mitspiel.STANDARD, hoert_zu=True), p0, 2, BPM, 0, 0, True)
    je_bild = (time.perf_counter() - t0) / 2000.0
    print(f"   Rechenlast: Kern ohne Zuhörer {ohne:.2%} eines Blocks, mit {mit:.2%} · der Zuhörer selbst {je_bild * 1e6:.0f} µs je Bild "
          f"(= {je_bild / BILD:.2%} eines Bildes, Oberflächen-Faden)")
    pruef(mit <= ohne * 1.1 + 0.0005, "im Kern ist kein Mehraufwand messbar (höchstens ein Zehntel mehr)")
    pruef(je_bild < 0.002, "der Zuhörer selbst braucht unter 2 ms je Bild")
    # zweite Stimme und Dynamik laufen mit, ohne dass etwas kaputtgeht
    x_dyn, kurve_dyn, _ms2, lauf_dyn = kern_lauf(True, platz="mittel", antwort="Echo", dynamik=True, m=m_kern, sek=16.0)
    pruef(np.all(np.isfinite(x_dyn)) and np.max(np.abs(x_dyn)) < 1.0, "„mittel“ + Echo + Dynamik folgen: der Ton bleibt sauber")
    f_dyn = fenster(kurve_dyn)
    sp_d = [d for t, d in f_dyn if 1.5 * takt_s <= t < 4.0 * takt_s]
    pa_d = [d for t, d in f_dyn if 5.5 * takt_s <= t < 7.5 * takt_s]
    pruef(np.mean(pa_d) - np.mean(sp_d) > 3.0, f"„mittel“: die Melodie tritt um {np.mean(pa_d) - np.mean(sp_d):.1f} dB zurück (ausgedünnt, nicht weg)")

if fehler:
    print(f"\n{len(fehler)} Fehler:")
    for f_ in fehler:
        print("  " + f_)
    sys.exit(1)
print("\nAlles in Ordnung.")
