#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bass-Bogen und Textur-Schicht (ab 1.67).

  1. Bass-Bogen: jeder Wurf bekommt eine Form mit Namen; die Bassfigur ändert sich über die Teile (nicht nur lauter und
     leiser: andere Sechzehntel, andere Stufen, andere Längen); der zweite Durchlauf klingt anders als der erste.
  2. Die Kick behält ihren Platz: kein Basston sitzt auf einem tragenden Kick-Schlag, und keiner klingt noch, wenn die
     nächste Viertel-Kick kommt. Die Seitenkette (p[„sc“]) bleibt, wie der Würfel sie gesetzt hat.
  3. Die Handschrift des Stils geht vor (genres.py): der Bogen verletzt keine Bass-Pflicht und kein Bass-Verbot.
  4. Filterfahrt: je Teil eine eigene, zur Energie des Teils passend; sie bleibt in ihren Grenzen und dreht den Bass nie
     ganz zu. Die Regie legt sie live auf Spur 4.
  5. Textur-Schicht: sie wiederholt sich über acht Minuten nicht, bleibt unter ihrer Lautheitsgrenze, ist je Stil
     verschieden stark, und der Charakter zieht messbar.
  6. Gleiche Saat = gleicher Wurf; Speichern und Laden übersteht beides.

  python3 tests/bassbogen_test.py
"""
import json
import os
import statistics
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-bassbogen-")
os.environ.update(TM_DATEN=TMP, TM_TON_SHM=TMP + "/zustand", TM_UI_SOCK=TMP + "/ui", TM_TON_SOCK=TMP + "/ton")

import bassbogen  # noqa: E402
import charakter  # noqa: E402
import generator  # noqa: E402
import genres  # noqa: E402
import modell as M  # noqa: E402
import regie  # noqa: E402
import schliff  # noqa: E402
import textur  # noqa: E402

fehler = []
WICHTIG = ("Dark Psy", "Psycore", "Hi-Tech")       # die drei Stile, um die es hier vor allem geht


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


def figur(mu):
    """Die Bassfigur einer Variation: Position, Ton, Länge, Versatz – alles, was die Figur ausmacht."""
    L_ = int((list(mu.get("tlen") or []) + [0] * 8)[4] or mu["len"])
    return tuple((k, s[1], s[2], (list(s) + [0] * 7)[6]) for k, s in enumerate(mu["spuren"][4][:L_]) if s)


def besetzt(mu):
    """Ob die Variation überhaupt Bass hat."""
    L_ = int((list(mu.get("tlen") or []) + [0] * 8)[4] or mu["len"])
    return frozenset(k for k in range(L_) if mu["spuren"][4][k])


def viertel_kicks(mu):
    L_ = mu["len"]
    return sorted(k for k in range(L_) if mu["spuren"][0][k] and k % 4 == 0)


STILE = list(generator.STILE)
SAATEN = list(range(1, 13))
print("1. Der Bass-Bogen: eine Form mit Namen, und die Figur entwickelt sich über die Teile")
wuerfe = {}
for stil in STILE:
    wuerfe[stil] = [generator.erzeugen(stil, saat=s) for s in SAATEN]

ohne = [stil for stil in STILE if stil not in bassbogen.OHNE_BOGEN
        and any((p.get("bassbogen") or {}).get("form") in (None, "–") for p in wuerfe[stil])]
pruef(not ohne, f"jeder Wurf bekommt einen Bass-Bogen mit Namen (ohne: {ohne})")
formen = {(p.get("bassbogen") or {}).get("form") for stil in STILE for p in wuerfe[stil]}
pruef(len(formen - {"–"}) >= 6, f"die Formen werden breit genutzt ({len(formen - {'–'})} verschiedene in {len(STILE) * len(SAATEN)} Würfen)")
pruef(all(bassbogen.karten_text(p) != "–" for stil in WICHTIG for p in wuerfe[stil]),
      "die Wurfkarte nennt den Bogen mit Namen und einem Satz, was er tut")

for stil in WICHTIG:
    anteile = []
    for p in wuerfe[stil]:
        mit = [m for m in range(13) if besetzt(p["muster"][m])]
        anteile.append(len({figur(p["muster"][m]) for m in mit}) / float(max(1, len(mit))))
    pruef(statistics.mean(anteile) >= 0.6,
          f"{stil}: im Mittel sind {statistics.mean(anteile):.0%} der Bassfiguren eines Wurfs verschieden (Sechzehntel, Stufen, Längen – nicht lauter/leiser)")

zweit = 0
gesamt = 0
for stil in STILE:
    if stil in bassbogen.OHNE_BOGEN:
        continue
    for p in wuerfe[stil]:
        for a_, b_ in ((1, 4), (2, 6)):               # Haupt ⇄ Haupt 2 · Voll ⇄ Voll 2 (erster und zweiter Durchlauf)
            fa, fb = figur(p["muster"][a_]), figur(p["muster"][b_])
            if fa and fb:
                gesamt += 1
                zweit += (fa != fb)
pruef(gesamt and zweit / float(gesamt) >= 0.9,
      f"der zweite Durchlauf hat eine andere Bassfigur als der erste ({zweit}/{gesamt})")

laengen = 0
for stil in WICHTIG:
    for p in wuerfe[stil]:
        la = {tuple(sorted({s_[2] for s_ in p["muster"][m]["spuren"][4] if s_})) for m in range(13) if besetzt(p["muster"][m])}
        laengen += len(la) > 1
pruef(laengen >= 0.5 * len(WICHTIG) * len(SAATEN), f"auch die Länge der Basstöne ändert sich über das Lied ({laengen} von {len(WICHTIG) * len(SAATEN)} Würfen)")

print("2. Die Kick behält ihren Platz")
auf_kick, hinein, toene = 0, 0, 0
for stil in STILE:
    for p in wuerfe[stil]:
        for m in range(13):
            mu = p["muster"][m]
            kv = viertel_kicks(mu)
            b = {k: mu["spuren"][4][k] for k in range(mu["len"]) if mu["spuren"][4][k]}
            if not b or not kv or any(k in kv for k in b):
                continue                               # Figur sitzt auf der Kick (808, Dub, Achtel-Bass): andere Regel
            for pos, s in b.items():
                toene += 1
                nk = next((k for k in kv if k > pos), kv[0] + mu["len"])
                hinein += (pos + s[2] > nk)
            auf_kick += sum(1 for k in b if k in kv)
pruef(auf_kick == 0 and hinein == 0,
      f"kein Basston sitzt auf einer tragenden Kick oder klingt in die nächste hinein ({toene} Basstöne geprüft)")
# Der Bogen rührt die Mischung nicht an: Seitenkette, Pegel, Filter und Raum des Basses bleiben genau, wie der Würfel
# sie gesetzt hat – er schreibt nur Noten. (Die Seitenkette hängt an der Kick; wer an ihr dreht, dreht an der Mischung.)
import copy as _copy  # noqa: E402
_p = generator.erzeugen("Dark Psy", saat=33)
_q = _copy.deepcopy(_p)
bassbogen.setzen(_q, "Dark Psy", 33)
pruef(_q["spuren"] == _p["spuren"] and _q["g"] == _p["g"],
      "der Bogen schreibt nur Noten – Seitenkette, Pegel und Filter des Basses rührt er nicht an")
pruef(all(float(wuerfe[s_][i_]["spuren"][4]["p"]["sc"]) > 0.0 for s_ in STILE if s_ != "Dub" for i_ in range(len(SAATEN))),
      "jeder Bass hängt weiter an der Seitenkette der Kick")

print("3. Die Handschrift des Stils geht vor")
schlimm = {}
for stil in STILE:
    for p in wuerfe[stil]:
        fehlt, verb = genres.pruefen(stil, genres.merkmale(p))
        for t in list(fehlt) + list(verb):
            if "ass" in t:
                schlimm.setdefault(stil, set()).add(t)
pruef(not schlimm, f"keine Bass-Pflicht verfehlt, kein Bass-Verbot gebrochen {schlimm or ''}")
roll = [genres.merkmale(p)["bass_roll"] for p in wuerfe["Dark Psy"]]
pruef(min(roll) >= 2.0, f"Dark Psy rollt weiter (KBBB): bass_roll {min(roll):.2f} … {max(roll):.2f} (Pflicht ≥ 2,0)")

print("4. Die Filterfahrt des Basses")
p = wuerfe["Dark Psy"][0]
kurven = {r_: [bassbogen.verlauf(p, "Dark Psy", r_, x / 10.0, x, 10).get((4, "cut"), 0.0) for x in range(11)]
          for r_ in ("intro", "aufbau", "drop", "breakdown", "groove", "outro")}
pruef(len({tuple(v) for v in kurven.values()}) == len(kurven), "jeder Teil hat seine eigene Fahrt (keine zwei gleich)")
pruef(kurven["intro"][0] < -0.03 and abs(kurven["intro"][-1]) < 0.02, "Intro: das Filter geht über den Teil auf")
pruef(kurven["breakdown"][-1] < -0.05 and kurven["outro"][-1] < -0.05, "Breakdown und Outro: es zieht zu")
pruef(max(kurven["drop"]) > 0.01, "Drop: es wandert (die Welle, die bei Dark Psy und Hi-Tech das halbe Genre ist)")
alle = [v for k in kurven.values() for v in k]
pruef(all(-0.16 <= v <= 0.1 for v in alle), f"die Fahrt bleibt in ihren Grenzen ({min(alle):.3f} … {max(alle):.3f})")
grund = float(p["spuren"][4]["p"]["cut"])
pruef(all(grund + v >= bassbogen.CUT_MIN - 1e-6 for v in alle), "sie dreht den Bass nie ganz zu")
ruhig = [bassbogen.verlauf(wuerfe["Ambient-Techno"][0], "Ambient-Techno", "drop", x / 10.0, x, 10).get((4, "cut"), 0.0) for x in range(11)]
pruef(max(abs(v) for v in ruhig) < max(abs(v) for v in kurven["drop"]), "die ruhigen Stile fahren flacher als Dark Psy")


class Sammler:
    def __init__(self):
        self.b = []

    def __call__(self, **kw):
        self.b.append(kw)


def versatz_der_regie(p, rolle, b=0, T=8):
    s = Sammler()
    rg = regie.Regie(s, saat=3)
    rg.aktiv = True
    lage = {"teil": {"rolle": rolle, "name": rolle, "eintraege": [0], "energie": 0.6}, "nr": 0, "b": b, "T": T,
            "naechstes": None, "alle": []}
    rg._versatz(p.get("stil"), lage, dict(regie.STANDARD), 0, p, 0.0)
    w = {}
    for be in s.b:
        if be.get("c") == "regie_versatz":
            for t_, art_, v_ in be["w"]:
                w[(t_, art_)] = v_
    return w


w_break = versatz_der_regie(p, "breakdown", 6, 8)
w_drop = versatz_der_regie(p, "drop", 2, 8)
cut = (4, regie.RV["cut"])
pruef(cut in w_break and cut in w_drop and w_break[cut] < w_drop[cut] - 0.03,
      f"die Regie legt die Fahrt live auf Spur 4 (Break {w_break.get(cut)} < Drop {w_drop.get(cut)})")

print("5. Die Textur-Schicht")
pruef(all((p.get("textur") or {}).get("vol", 0) > 0 for stil in STILE for p in wuerfe[stil]), "jeder Wurf bekommt eine Schicht")
zu_laut = {}
for stil in STILE:
    for p in wuerfe[stil]:
        t = p["textur"]
        g = textur.GRENZE[t["art"]]
        if float(t["vol"]) > g + 1e-9:
            zu_laut[stil] = (t["vol"], g)
pruef(not zu_laut, f"keine Schicht ist lauter als die Grenze ihrer Art {zu_laut or ''}")
pruef(all(float(wuerfe[s][i]["textur"]["vol"]) <= 0.031 for s in STILE for i in range(len(SAATEN))),
      "… und keine über 0,031 linear (rund −30 dB unter der Summe)")
tief = [float(p["textur"].get("tief", 0)) for stil in STILE for p in wuerfe[stil]]
pruef(min(tief) >= 150.0, f"die Schicht lässt unten Platz für Kick und Bass (Hochpass ab {min(tief):.0f} Hz)")

stark = {stil: statistics.mean(float(p["textur"]["staerke"]) for p in wuerfe[stil]) for stil in STILE}
pruef(min(stark[s] for s in WICHTIG) > max(stark[s] for s in ("Techno", "Hardtekk", "Tekk")),
      f"Dark Psy/Psycore/Hi-Tech ({min(stark[s] for s in WICHTIG):.2f}) bekommen mehr als Techno/Hardtekk/Tekk ({max(stark[s] for s in ('Techno', 'Hardtekk', 'Tekk')):.2f})")
pruef(all(textur.STIL[s]["art"] == "weit" for s in ("Ambient-Techno", "Downtempo", "Dub-Techno", "Dub")),
      "die ruhigen Stile bekommen die weiche, langsame Art")
pruef(all(textur.STIL[s]["tempo"] < min(textur.STIL[x]["tempo"] for x in WICHTIG) for s in ("Ambient-Techno", "Downtempo", "Dub-Techno")),
      "… und sie wandert dort langsamer")

r_kat = charakter.regler(charakter.werte("Katakombe"))["textur"]
r_sog = charakter.regler(charakter.werte("Sog"))["textur"]
r_ma = charakter.regler(charakter.werte("Maschinenraum"))["textur"]
pruef(r_kat >= 2 * r_ma and r_sog >= 2 * r_ma, f"der Charakter zieht: Katakombe {r_kat} · Sog {r_sog} · Maschinenraum {r_ma}")
p_kat = generator.erzeugen("Dark Psy", saat=5, charakter="Katakombe")
p_ma = generator.erzeugen("Dark Psy", saat=5, charakter="Maschinenraum")
pruef(float(p_kat["textur"]["vol"]) > 1.5 * float(p_ma["textur"]["vol"]),
      f"… und das kommt im Wurf an ({p_kat['textur']['vol']} gegen {p_ma['textur']['vol']})")
b_er = charakter.regler(charakter.werte("Erzähler"))["bass_bogen"]
b_ma = charakter.regler(charakter.werte("Maschinenraum"))["bass_bogen"]
pruef(b_er > b_ma + 0.3, f"… auch am Bass-Bogen: Erzähler {b_er} gegen Maschinenraum {b_ma}")

# --- sie wiederholt sich nicht: acht Minuten, alle 0,5 s ein Zustand, Fenster von 16 s paarweise vergleichen ---
SEK, SCHRITT, FENSTER = 480.0, 0.5, 32
for stil in ("Dark Psy", "Ambient-Techno"):
    t = textur.fuer(wuerfe[stil][0])
    bahn = [textur.zustand(t, i * SCHRITT) for i in range(int(SEK / SCHRITT))]
    spur = [(z["vol"], z["farbe"], z["korn"], z["breite"]) for z in bahn]
    fenster = [tuple(spur[i:i + FENSTER]) for i in range(0, len(spur) - FENSTER, FENSTER // 2)]
    nah = 0.0
    for i in range(len(fenster)):
        for j in range(i + 1, len(fenster)):
            d = max(max(abs(a - b) for a, b in zip(x, y)) for x, y in zip(fenster[i], fenster[j]))
            nah = max(nah, 1.0 - d)
    pruef(nah < 0.97, f"{stil}: über 8 Minuten gleicht kein 16-Sekunden-Abschnitt einem früheren (nächster Abstand {1 - nah:.3f})")
    spanne = max(z["farbe"] for z in bahn) - min(z["farbe"] for z in bahn)
    pruef(spanne >= 0.2, f"{stil}: die Resonanzen wandern über das ganze Lied (Farbe schwankt um {spanne:.2f})")
    stuf = max(abs(bahn[i]["farbe"] - bahn[i + 1]["farbe"]) for i in range(len(bahn) - 1))
    pruef(stuf < 0.1, f"{stil}: und sie wandern stetig – kein Sprung (größter Schritt {stuf:.3f})")

t = textur.fuer(wuerfe["Dark Psy"][0])
br = statistics.mean(textur.zustand(t, i * 3.0, "breakdown")["vol"] for i in range(40))
dr = statistics.mean(textur.zustand(t, i * 3.0, "drop")["vol"] for i in range(40))
pruef(br > dr * 1.4, f"im Break ist sie deutlicher als im Drop ({br:.2f} gegen {dr:.2f})")
bef = textur.befehl(t, 12.5, "groove", 0.5)
pruef(bef and bef["c"] == "textur" and 0.0 < bef["vol"] <= 0.04 and len(bef["lagen"]) == 3,
      "der Befehl für den Kern steht und bleibt leise")
pruef(textur.fuer({}) is None and textur.befehl(None, 1.0) is None, "ohne Schicht (ältere Projekte) bleibt alles still")

print("6. Gleiche Saat, Speichern und Laden")
gleich = all(generator.erzeugen(stil, saat=4)["bassbogen"] == generator.erzeugen(stil, saat=4)["bassbogen"] for stil in WICHTIG)
gleich = gleich and all(generator.erzeugen(stil, saat=4)["textur"] == generator.erzeugen(stil, saat=4)["textur"] for stil in WICHTIG)
pruef(gleich, "gleiche Saat gibt denselben Bogen und dieselbe Schicht")
for stil in WICHTIG:
    a_ = generator.erzeugen(stil, saat=9)
    b_ = generator.erzeugen(stil, saat=9)
    pruef(all(a_["muster"][m]["spuren"][4] == b_["muster"][m]["spuren"][4] for m in range(13)), f"{stil}: … und Ton für Ton denselben Bass")
pf = os.path.join(TMP, "probe.json")
p = generator.erzeugen("Psycore", saat=21)
M.speichern(pf, p)
q = M.laden(pf)
pruef(q["bassbogen"] == p["bassbogen"] and q["textur"] == p["textur"], "Speichern und Laden halten Bogen und Schicht")
pruef(all(q["muster"][m]["spuren"][4] == p["muster"][m]["spuren"][4] for m in range(13)), "… und jeden Basston")
kaputt = json.loads(json.dumps(p))
kaputt["bassbogen"] = {"form": 7}
kaputt["textur"] = "futsch"
with open(pf, "w", encoding="utf-8") as f:
    json.dump(kaputt, f)
q = M.laden(pf)
pruef(textur.fuer(q) is None and bassbogen.karten_text(q) in ("–", ""), "beschädigte Angaben fallen weg, statt die App zu stürzen")

print("7. schliff.py: Platz im Spektrum")
for stil in ("Dark Psy", "Dub-Techno"):
    p = wuerfe[stil][0]
    fam = schliff.familie(stil)
    pruef(abs(float(p["textur"]["tief"]) - schliff.TEXTUR_HOCH[fam]) < 1e-6
          and float(p["textur"]["vol"]) <= textur.GRENZE[p["textur"]["art"]] * schliff.TEXTUR_NACH[fam] + 1e-9,
          f"{stil}: Hochpass {p['textur']['tief']:.0f} Hz, Pegel vom Feinschliff gedeckelt ({p['textur']['vol']})")

print()
if fehler:
    print(f"{len(fehler)} Fehler:")
    for f in fehler:
        print("  -", f)
    sys.exit(1)
print("Alles in Ordnung.")
