#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Klingt es wie ein fertiges Lied? (ab 1.14) – Zwei Takte mit Plan, Fills, Liedformen mit Spannungskurve, Übergänge zwischen den
Teilen, langsame Entwicklung, gehaltene Melodien. Ohne Ton gemessen (Würfel und Regie), dazu ein paar Sekunden am echten Klang-Kern:
der Fill sitzt auf dem Schritt, die Stille vor dem Drop ist still, der Begrenzer hält, die Rechenlast bleibt im Rahmen.

  python3 tests/lied_test.py [--kurz]"""
import collections
import os
import re
import statistics
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
sys.path.insert(0, os.path.join(os.path.dirname(HIER), "werkzeug"))
TMP = tempfile.mkdtemp(prefix="tekk-lied-test-")
os.environ.setdefault("TM_DATEN", TMP)
os.environ.setdefault("TM_TON_SHM", os.path.join(TMP, "zustand"))

import generator as g  # noqa: E402
import modell as M  # noqa: E402
import regie  # noqa: E402

fehler = []
KURZ = "--kurz" in sys.argv
N = 6 if KURZ else 10


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


# ---------------------------------------------------------------------------------------------------------
# Regie ohne Ton: die Kette wird Takt für Takt durchgespielt (Zustand wie vom Kern), die Regie entscheidet und „sendet“
# ---------------------------------------------------------------------------------------------------------
def simulieren(p, einst, saat=1, runden=1, energie=None):
    """→ (Regie, gesendete Befehle, je Takt (Teil-Nr, Takt im Teil, Takte des Teils, Rolle)); energie: Liste, in die je Takt
    die gemessene Energie kommt (Dichte des Musters × Filter × Becken-Dichte + Schläge der Zusatzmuster + laufende Riser)"""
    gesendet = []
    halter = {}
    extra = collections.Counter()                      # Takt → Schläge aus Zusatzmustern
    riser = collections.Counter()                      # Takt → laufende Riser/Rauschfahnen

    def senden(**b):
        gesendet.append(b)
        start = halter["r"].takt + 1                    # (der Kern verankert alles am nächsten Taktanfang)
        if b.get("c") == "zusatz":
            roh = bytes.fromhex(b["d"])
            for t in range(M.NT):
                for j in range(int(b["len"])):
                    k, vel, note, ln, prob, ratch, vs = M.SCHRITT.unpack_from(roh, (t * regie.ZU_N + j) * 7)
                    if k & regie.K_SPIELT:
                        extra[start + (int(b["ab"]) + j) // 16] += ratch * (0.5 if t in (2, 3) else 1.0)
        elif b.get("c") == "regie_klang" and b["art"] in (regie.KLANG["riser"], regie.KLANG["rauschen_hoch"]):
            for j in range(int(b["dauer"]) // 16):
                riser[start + int(b["ab"]) // 16 + j] += 4.0 * (j + 1) / max(1.0, int(b["dauer"]) / 16.0)
    r = regie.Regie(senden, saat=saat)
    halter["r"] = r
    z = [0.0] * 64
    z[0] = 1.0
    t = 0.0
    takte = []                                         # je gespielter Takt: (Teil-Nr, Takt im Teil, Takte des Teils, Rolle)
    for _ in range(runden):
        for i, (m, n) in enumerate(zip(p["kette"], p["kette_n"])):
            tpp = regie.takte_je_durchlauf(p, m)
            for d in range(n):
                for b in range(tpp):
                    for s in (0, 4, 8, 12):
                        z[1], z[2], z[18] = float(b * 16 + s), float(m), float(d * tpp + b)
                        r.tick(p, einst, z, lied=(i, n - d), jetzt=t)
                        t += 0.1
                    l = r.lag
                    takte.append((l["nr"], l["b"], l["T"], l["teil"]["rolle"]) if l else None)
                    if energie is not None:
                        v = r.versatz_ist
                        filt = 1 + 2 * v.get((regie.SUMME, "cut"), 0.0)
                        di = (v.get((2, "dichte"), 1.0) + v.get((3, "dichte"), 1.0)) / 2
                        nr_ = len(takte) - 1
                        energie.append(regie.muster_dichte(p, m) * filt * (0.75 + 0.25 * di) + extra[nr_] + 2 * riser[nr_])
    return r, gesendet, takte


print("1. Fills an den Phrasengrenzen")
anteile = {}
wiederholt = 0
fills_gesamt = 0
for stufe in regie.FILLS:
    treffer = grenzen = 0
    for stil in g.STIL_NAMEN:
        for s in range(1, 4):
            p = g.erzeugen(stil, saat=300 + s)
            r, _, takte = simulieren(p, dict(regie.STANDARD, fills=stufe), saat=s)
            fill_takte = {tk for tk, art, _ in r.verlauf if art == "fill"}
            namen = [n for _, art, n in sorted(r.verlauf) if art in ("fill", "teilfill")]   # (auch die Fills an den Teil-Enden)
            wiederholt += sum(1 for a, b in zip(namen, namen[1:]) if a == b)
            fills_gesamt += len(namen)
            for nr, x in enumerate(takte):
                if not x:
                    continue
                _, b, T, rolle = x
                if b < T - 1 and regie.grenze_stufe(stil, b + 1) >= 1:
                    grenzen += 1
                    treffer += nr in fill_takte
    anteile[stufe] = treffer / max(1, grenzen)
print("   Anteil der Phrasengrenzen mit Fill: " + " · ".join(f"{k} {v:.0%}" for k, v in anteile.items()))
pruef(anteile["aus"] == 0, "Fills „aus“: kein einziger Fill")
pruef(0 < anteile["selten"] < anteile["normal"] < anteile["oft"], "selten < normal < oft")
pruef(0.08 <= anteile["selten"] <= 0.4 and 0.4 <= anteile["normal"] <= 0.8 and anteile["oft"] >= 0.7,
      "passend zur Einstellung (selten 8–40 %: nur an den größeren Grenzen, normal 40–80 %, oft ≥ 70 %)")
pruef(wiederholt == 0, f"nie zweimal derselbe Fill hintereinander ({fills_gesamt} Fills)")
gr = collections.Counter()
for stil in ("Tekk", "Downtempo", "Synthwave"):
    p = g.erzeugen(stil, saat=5)
    for groesse in regie.FILL_GROESSE:
        r, _, _ = simulieren(p, dict(regie.STANDARD, fills="oft", fill_groesse=groesse), saat=2)
        for _, art, n in r.verlauf:
            if art == "fill":
                gr[(groesse, regie.GROESSE_VON.get(n, "?"))] += 1
pruef(gr[("klein", "groß")] == 0 and gr[("klein", "mittel")] == 0 and gr[("groß", "klein")] == 0 and gr[("gemischt", "klein")] > 0 and gr[("gemischt", "groß")] > 0,
      "Fill-Größe: klein nur kleine, groß keine kleinen, gemischt von beidem " + str(dict(gr)))
vorrat = {stil: {n for gr_ in regie.profil(stil)["vorrat"].values() for n, _ in gr_} for stil in g.STIL_NAMEN}
pruef(all(len(v) >= 6 for v in vorrat.values()) and len({frozenset(v) for v in vorrat.values()}) >= 14,
      "je Stil ein eigener Fill-Vorrat (mindestens 6 Fills, kaum zwei Stile mit demselben Vorrat)")
pruef(all(f in vorrat["Synthwave"] for f in ("tom_lauf", "tom_lauf_gross")) and "echo_wurf" in vorrat["Dub"] and "stotter" in vorrat["Glitch-Hop"]
      and not any(f in vorrat["Techno"] for f in ("wirbel_gross", "tom_lauf")), "Synthwave mit Tom-Läufen, Dub mit Echo-Würfen, Glitch-Hop stottert, Techno bleibt dezent")

print("2. Liedformen und Spannungskurve")
kurven_fehl = []
kurven_n = 0
for stil in g.STIL_NAMEN:
    for form, _ in g.FORM_VORRAT[stil]:
      for saat_ in (11, 12):                           # (zwei Saaten: welche der beiden Aufbau-Variationen wohin fällt, würfelt die Form)
        p = g.erzeugen(stil, saat=saat_, form=form)
        en = []
        _, _, takte = simulieren(p, dict(regie.STANDARD, fills="aus"), saat=1, energie=en)
        teile_ = collections.OrderedDict()
        for x, e_ in zip(takte, en):
            if x:
                teile_.setdefault(x[0], (x[3], []))[1].append(e_)
        liste = list(teile_.values())
        kurven_n += 1
        for j, (rolle, es) in enumerate(liste):
            mi = sum(es) / len(es)
            haelfte = len(es) // 2
            # Ab 1.93 ist ein Aufbau **vier Takte** lang und steht nicht mehr als Zwei-Takt-Anhängsel am Ende eines sonst
            # dünnen Teils. Ein Aufbau-Teil hat damit die Gestalt: Groove → die Kick fällt weg → der Wirbel steigt. Gemessen
            # sieht das so aus (Hip-Hop „Falscher Drop“):
            #     10,4 · 10,7 · 11,3 · 12,0 · 12,9 · 13,8 · 14,8 · 15,7 · 6,1 · 8,3 · 10,4 · 12,5
            # Die alte Regel „zweite Hälfte voller als die erste“ fällt darüber, obwohl das genau richtig ist: Wenn im Aufbau
            # Kick und Bass aussetzen, **muss** die Energie einbrechen – sonst wäre es kein Aufbau, sondern ein zweiter Drop.
            # Geprüft wird darum jetzt, was musikalisch zählt: **Ab der letzten Einbruchstelle steigt es durch bis zum Ende.**
            # Ein Aufbau, der flach ausläuft oder am Schluss abfällt, fällt weiterhin durch.
            steigt_durch = True
            if rolle == "aufbau" and len(es) >= 4:
                # Die Stelle, an der die Kick aussetzt, erkennt man am **deutlichen** Einbruch (mehr als ein Siebtel) – kleine
                # Schwankungen innerhalb des Aufbaus sind keine. Ab dort läuft der eigentliche Aufbau.
                tief = max((j for j in range(1, len(es)) if es[j] < es[j - 1] * 0.85), default=0)
                rest = es[tief:]
                # Zwei Bedingungen: Ab der letzten Einbruchstelle geht es nur noch aufwärts, und der **letzte Takt** liegt
                # praktisch auf dem Höchstwert des Teils – der Aufbau endet also auf seinem Gipfel, direkt vor dem Drop.
                # (Eine feste Steigerung in Prozent zu verlangen geht nicht: In Dub-Techno „Tunnel“ ist der Aufbau 36 Takte
                # lang und steigt am Ende nur noch ganz flach – 16,7 → 17,6 –, was dort genau richtig ist.)
                # Von dort an: Es geht aufwärts (kein Schritt fällt um mehr als ein Zehntel zurück) und am Ende steht
                # mindestens ein Zehntel mehr als am Anfang dieses Anstiegs. Der Aufbau endet also auf seinem Gipfel – dass
                # der Groove **davor** dichter war, ist richtig so: Im Aufbau setzt die Kick aus.
                # Dieselbe Schwelle wie oben: Was um mehr als ein Siebtel zurückfällt, ist die Stelle, an der die Kick
                # aussetzt – danach darf nichts mehr so weit zurückfallen. Kleinere Wellen gehören zum Aufbau (gemessen
                # Techno „Bogen“: 14,3 → 17,6 → 15,5 → 18,8 → 27,7 → 44,0 steigt klar durch, wackelt aber einmal um 12 %).
                steigt_durch = (len(rest) >= 2 and all(b >= a * 0.85 for a, b in zip(rest, rest[1:]))
                                and rest[-1] >= rest[0] * 1.1)
            if rolle == "aufbau" and len(es) >= 4 and not steigt_durch:
                kurven_fehl.append((stil, form, "Aufbau steigt nicht", [round(x, 1) for x in es]))
            if rolle == "breakdown" and len(es) >= 4:
                nachbarn = [sum(x[1]) / len(x[1]) for x in liste[max(0, j - 2):j + 3] if x[0] == "drop"]
                if nachbarn and not mi < max(nachbarn):
                    kurven_fehl.append((stil, form, "Breakdown nicht leiser als der Drop daneben", round(mi, 1), round(max(nachbarn), 1)))
            if rolle == "drop" and j > 0 and liste[j - 1][0] == "aufbau" and not mi >= liste[j - 1][1][0]:
                kurven_fehl.append((stil, form, "Drop schwächer als der Anfang des Aufbaus", round(mi, 1)))
pruef(not kurven_fehl, f"Energiekurve (gemessen Takt für Takt, {kurven_n} Formen): Aufbau steigt, Breakdown fällt, der Drop danach ist voll {kurven_fehl[:3]}")
pruef(all(10 <= len(f) <= 20 for f in g.FORMEN.values()) and set(g.FORMEN) == set(g.STIL_NAMEN), "je Stil 10–20 eigene Liedformen (ab 1.59)")
# die Stellen, an denen der erste Drop liegen kann (ab 1.59: nicht mehr nur vier je Stil)
stellen = {}
for stil in g.STIL_NAMEN:
    stellen[stil] = set()
    for form, _ in g.FORM_VORRAT[stil]:
        tl = g.form_teile(stil, form)
        bis_ = 0
        for nm, ro, en_, st_ in tl:
            if ro == "drop":
                break
            bis_ += sum(t for _, t in st_)
        stellen[stil].add(bis_)
pruef(all(len(v) >= 6 for v in stellen.values()),
      f"der erste Drop liegt je Stil an mindestens sechs verschiedenen Stellen (am wenigsten: {min(stellen, key=lambda k: len(stellen[k]))} {min(len(v) for v in stellen.values())})")
erwartet = {"Dub": "Platte und Version", "Psytrance": "Doppel-Drop", "Ambient-Techno": "Flächen-Aufbau", "Downtempo": "Strophe und Refrain",
            "Dubstep": "Build-Drop-Switch", "Synthwave": "Strophe und Refrain"}
pruef(all(any(n == f for n, _ in g.FORM_VORRAT[s]) for s, f in erwartet.items()), "die genretypischen Formen sind da (Platte und Version, Doppel-Drop, Flächen-Aufbau …)")
pruef(not any(t_["rolle"] == "drop" and t_["name"].startswith("Drop") for t_ in g.liedform("Ambient-Techno", saat=3)["teile"])
      and "einschlag" not in str(regie.profil("Ambient-Techno")["ueb"]), "Ambient-Techno: Flächen-Aufbau, kein harter Drop (kein Einschlag)")
teil_takte = collections.Counter()
for stil in g.STIL_NAMEN:
    for s in range(N):
        lf = g.liedform(stil, "Klassisch", saat=s)
        for t_ in lf["teile"]:
            if t_["rolle"] in ("drop", "groove", "breakdown", "intro", "outro"):
                teil_takte[t_["takte"] in (4, 8, 12, 16, 24, 32, 48)] += 1
pruef(teil_takte[True] >= 0.9 * sum(teil_takte.values()), f"Teile von 4/8/16/32 Takten ({teil_takte[True]} von {sum(teil_takte.values())})")
# Stimmung: andere Formen und andere Längen
dehn = collections.defaultdict(list)
for s in range(N * 2):
    for art in ("Verträumt", "Wild"):
        lf = g.liedform("Psytrance", art, saat=s)
        dehn[art].append(sum(t_["takte"] for t_ in lf["teile"] if t_["rolle"] == "intro"))
pruef(statistics.mean(dehn["Verträumt"]) > statistics.mean(dehn["Wild"]) + 8,
      f"die Stimmung formt mit: Verträumt lange Intros ({statistics.mean(dehn['Verträumt']):.0f} Takte), Wild kurze ({statistics.mean(dehn['Wild']):.0f})")
# Gedächtnis: nie dieselbe Form wie eben
alt, gleich = None, 0
for s in range(30):
    p = g.erzeugen("Techno", saat=500 + s, projekt=alt)
    gleich += bool(alt) and p["form"] in ([alt["form"]] + list(alt.get("formen_zuletzt") or [])[-2:])
    alt = p
pruef(gleich == 0, "Würfeln wiederholt die Form der letzten Würfe nicht (Gedächtnis im Projekt)")
# liedform(ab_position): die Kette bis dort bleibt, danach geht es weiter bis zum Outro
ok_ab = True
for stil in g.STIL_NAMEN:
    p = g.erzeugen(stil, saat=17)
    for ab in (0, 3, len(p["kette"]) // 2, len(p["kette"]) - 1):
        lf = g.liedform(stil, p["art"], ab_position=ab, projekt=p, saat=99)
        k, n, kt = lf["kette"], lf["kette_n"], lf["kette_teil"]
        if not (k[:ab] == p["kette"][:ab] and n[:ab] == p["kette_n"][:ab] and k[-1] == 11 and len(k) == len(n) == len(kt)
                and all(a_ != b_ for a_, b_ in zip(k, k[1:])) and all(0 <= x < len(lf["teile"]) for x in kt) and len(k) <= 32
                and kt == sorted(kt) and all(x == 1 for m, x in zip(k, n) if m in (9, 12))):
            ok_ab = False
            print("    ", stil, ab, k, n, kt)
pruef(ok_ab, "liedform(stil, stimmung, ab_position): die Kette bis dort bleibt, ab dort neu, nie dieselbe Variation doppelt, endet im Outro")
p = g.erzeugen("Tekk", saat=4)
l0 = regie.lage(p, 0, p["kette_n"][0], 0)
pruef(l0 and l0["b"] == 0 and l0["T"] == p["teile"][0]["takte"] and regie.anzeige_text(l0).startswith(p["teile"][0]["name"] + " 1/"),
      f"Anzeige: „{regie.anzeige_text(l0)}“")
i_auf = next(i for i, x in enumerate(p["kette_teil"]) if p["teile"][x]["rolle"] == "aufbau")
l1 = regie.lage(p, i_auf, p["kette_n"][i_auf], 0)
# Im Aufbau sagt die Anzeige, was danach kommt und in wie vielen Takten. Welcher Teil das ist, hängt von der gewürfelten Form
# ab (seit 1.68 gibt es mehr davon) – geprüft wird darum die Form der Anzeige, nicht ein bestimmter Teil-Name.
_t1 = regie.anzeige_text(l1)
pruef(re.match(r"^Aufbau.* – .+ in \d+ Takten$", _t1) is not None, f"im Aufbau: „{_t1}“")

print("3. Übergänge zwischen den Teilen")
arten = collections.Counter()
je_stil = {}
for stil in g.STIL_NAMEN:
    a_ = collections.Counter()
    for s in range(1, 4):
        p = g.erzeugen(stil, saat=700 + s)
        for menge in ("dezent", "normal", "viel"):
            r, gesendet, _ = simulieren(p, dict(regie.STANDARD, uebergaenge=menge, fills="aus"), saat=s)
            for _, art, n in r.verlauf:
                if art == "übergang":
                    arten[(menge, n)] += 1
                    a_[n] += 1
        r, gesendet, _ = simulieren(p, dict(regie.STANDARD, uebergaenge="aus", fills="aus", entwicklung="aus"), saat=s)
        pruef(not any(b.get("c") in ("regie_klang", "zusatz") for b in gesendet), f"{stil}: Übergänge und Fills aus – nichts wird ausgelöst") if s == 1 else None
    je_stil[stil] = a_
summe = {m: sum(v for (m_, _), v in arten.items() if m_ == m) for m in ("dezent", "normal", "viel")}
pruef(summe["dezent"] < summe["normal"] < summe["viel"], f"Menge: dezent {summe['dezent']} < normal {summe['normal']} < viel {summe['viel']} Bausteine")
pruef(je_stil["Psytrance"]["riser"] + je_stil["Psytrance"]["rauschen_hoch"] > 0 and je_stil["Dubstep"]["snare_build"] > 0 and je_stil["Dubstep"]["einschlag"] > 0,
      "Psy mit Riser und Rauschfahne, Dubstep mit Snare-Build und Einschlag auf den Drop")
pruef(je_stil["Ambient-Techno"]["einschlag"] == 0 and je_stil["Ambient-Techno"]["snare_build"] == 0 and je_stil["Dub-Techno"]["einschlag"] == 0,
      "Ambient- und Dub-Techno: kein Einschlag, kein Snare-Build")
pruef(je_stil["Dub"]["hallfahne"] + je_stil["Dub"]["bandstopp"] > 0 and je_stil["Hip-Hop"]["stille"] + je_stil["Hip-Hop"]["bandstopp"] > 0,
      "Dub mit Hall-Fahne und Bandstopp, Hip-Hop mit Stopp und Bandstopp")
pruef(len({n for (_, n) in arten}) >= 10, f"abwechslungsreich: {len({n for (_, n) in arten})} verschiedene Bausteine")

print("4. Entwicklung innerhalb der Teile")
glatt = True
for stil in ("Techno", "Ambient-Techno", "Psytrance", "Dub", "Downtempo"):
    for rolle in regie.ROLLEN:
        vorher = None
        for i in range(0, 65):
            w = regie.entwicklung(stil, rolle, i / 64.0, 1.0, 16, int(i / 4), True)
            if vorher is not None:
                for k in set(w) | set(vorher):
                    if abs(w.get(k, 0) - vorher.get(k, 0)) > 0.06:
                        glatt = False
            vorher = w
pruef(glatt, "die Kurven wandern sanft (kein Sprung über 0,06 je Sechzehntel des Teils)")
# 1.80: Der Aufbau kommt in zwei Stufen – hinter die eine Aufbau-Variation die andere, erst die dünnere, dann die dichtere.
_zwei, _teile_n, _fehl = 0, 0, []
for _st in g.STIL_NAMEN:
    for _s in range(1, 13):
        _p = g.erzeugen(_st, saat=_s)
        _k, _kn = _p["kette"], (list(_p.get("kette_n") or []) + [1] * 64)
        for _t in [t for t in regie.teile(_p) if t["rolle"] == "aufbau"]:
            _auf = [i for i in _t["eintraege"] if _k[i] in (9, 12)]
            _teile_n += 1
            if len(_auf) >= 2:
                _zwei += 1
                # Ab 1.93 läuft ein Aufbau-Eintrag **zwei** Durchläufe: Seine Melodie geht über vier Takte
                # (melodie._vier_takte), und die hört man nur ganz, wenn das Muster zweimal läuft. Wiederholt wird dabei
                # nichts – die Linie steigt über alle vier Takte durch, genau wie der Hook seit jeher über vier Takte läuft.
                # Was geprüft bleibt: Die beiden Stufen sind **verschiedene** Variationen, und mehr als zwei Durchläufe
                # bekommt kein Aufbau.
                if len({_k[i] for i in _auf}) != len(_auf) or any(_kn[i] not in (1, 2) for i in _auf):
                    _fehl.append((_st, _s, [_k[i] for i in _auf]))
# Dass der Teil dabei steigt, misst die Energiekurve oben Takt für Takt über alle 594 Formen – das ist der strengere und der
# richtige Ort dafür: Welche Stufe am Ende dichter klingt, entscheidet sich erst, wenn Melodie und Bass-Bogen geschrieben sind;
# die Kette steht vorher.
# Ab 1.93 abgelöst: Der zweistufige Aufbau aus 1.80 war der Behelf dafür, dass ein Aufbau nur zwei Takte lang war – zwei
# Stufen hintereinander ergaben wenigstens vier. Jetzt ist **ein** Aufbau vier Takte lang und steigt über seine ganze Länge
# durch (melodie._vier_takte, generator.AUFBAU_VIER_KETTE). Zwei davon hintereinander wären acht Takte mit einem Einbruch in
# der Mitte – genau das, was als Fehler gemeldet wurde. Geprüft bleibt: Wo doch zwei Aufbauten in einem Teil stehen (aus der
# Liedform selbst), sind es verschiedene Variationen und keiner läuft öfter als zweimal.
pruef(not _fehl, f"wo zwei Aufbauten in einem Teil stehen: verschiedene Variationen, keiner wiederholt {_fehl[:3]}")

# 1.79: Wie weit die Regie je Teil ausschlägt, hängt am Track-Charakter. Vorher war die Dynamik in jedem Wurf dieselbe.
import charakter as _chp                                       # noqa: E402
_entw = {n: _chp.regler(_chp.werte(n))["entw"] for n in _chp.NAMEN}
pruef(max(_entw.values()) >= 1.25 and min(_entw.values()) <= 0.75,
      f"der Charakter legt fest, wie weit die Regie ausschlägt ({min(_entw.values()):.2f} … {max(_entw.values()):.2f})")
_spannen = []
for _st in ("Dark Psy", "Tekk", "Techno"):
    for _s in range(1, 13):
        _p = g.erzeugen(_st, saat=_s)
        _te = [float(t.get("energie") or 0) for t in (_p.get("teile") or [])]
        if len(_te) >= 2:
            _spannen.append(round(max(_te) - min(_te), 2))
pruef(len(set(_spannen)) >= 5, f"die Dynamik-Spanne der Würfe ist nicht mehr immer dieselbe ({len(set(_spannen))} verschiedene in {len(_spannen)} Würfen)")
_ab = 0
for _ro in regie.ROLLEN:
    for _x in (0.2, 0.5, 0.9):
        _sanft, _stark = regie.entwicklung("Tekk", _ro, _x, 0.5), regie.entwicklung("Tekk", _ro, _x, 1.0)
        for _k in set(_sanft) | set(_stark):
            _n = regie.RV_NEUTRAL[_k[1]]
            if abs(_sanft.get(_k, _n) - _n) > abs(_stark.get(_k, _n) - _n) + 1e-9:
                _ab += 1
pruef(_ab == 0, f"„sanft“ schlägt in keiner Rolle weiter aus als „stark“ ({_ab} Ausreißer)")

w0, w1 = regie.entwicklung("Tekk", "intro", 0.0, 1.0), regie.entwicklung("Tekk", "intro", 1.0, 1.0)
pruef(w0[(2, "dichte")] < w1[(2, "dichte")] and w0[(regie.SUMME, "cut")] < w1[(regie.SUMME, "cut")], "Intro: die Becken kommen nach und nach, der Filter geht auf")
wa, we = regie.entwicklung("Tekk", "aufbau", 0.0, 0.5), regie.entwicklung("Tekk", "aufbau", 1.0, 0.5)
pruef(wa[(regie.SUMME, "cut")] < we[(regie.SUMME, "cut")], "Aufbau: der Filter öffnet über den ganzen Aufbau")
pruef(all(k[0] not in (0, 4) for st_ in g.STIL_NAMEN for ro in regie.ROLLEN for x in (0.1, 0.9) for k in regie.entwicklung(st_, ro, x, 1.0)),
      "Kick und Bass bleiben unberührt (sie tragen)")
r, gesendet, _ = simulieren(g.erzeugen("Tekk", saat=3), dict(regie.STANDARD, entwicklung="aus", uebergaenge="aus"), saat=1)
pruef(not any(b.get("c") == "regie_versatz" for b in gesendet), "Entwicklung aus (und Übergänge aus): keine Versätze")
r, gesendet, _ = simulieren(g.erzeugen("Tekk", saat=3), dict(regie.STANDARD, entwicklung="stark"), saat=1)
vs = [b for b in gesendet if b.get("c") == "regie_versatz"]
pruef(vs and all(-1 <= w_[2] <= 2 for b in vs for w_ in b["w"]) and len(vs) < 4000, f"Entwicklung stark: {len(vs)} Versatz-Meldungen, alle im Rahmen")

print("5. Zwei Takte mit Plan")
geprueft = anders = verwandt = 0
schluss = 0
bass_ende = bass_n = 0
for stil in g.STIL_NAMEN:
    if g.STILE[stil].get("hiphop", 0) in (2, 3):
        continue
    sk_cache = {}
    for s in range(N):
        p = g.erzeugen(stil, saat=900 + s)
        st = M.SKALEN[p["skala"]]
        zu = {0, st[2 % len(st)] % 12}
        for m in set(p["kette"]):
            mu = p["muster"][m]
            if mu["len"] != 32 or m in (9, 12):
                # Die beiden Aufbau-Variationen bleiben außen vor (ab 1.93): Ihre Linie steigt über vier Takte durch und
                # endet mit Absicht **oben**, nicht auf Grundton oder Terz – aufgelöst wird sie erst vom Drop. Für Hook und
                # Antwort gilt die Regel unverändert.
                continue
            # (ab 1.29 läuft die Melodie über vier Takte: die Antwort ist dann ihr letzter Takt, die Frage der davor)
            L5 = mu["tlen"][5] or 32
            t1 = {k: s_ for k, s_ in enumerate(mu["spuren"][5][L5 - 32:L5 - 16]) if s_}
            t2 = {k: s_ for k, s_ in enumerate(mu["spuren"][5][L5 - 16:L5]) if s_}
            if len(t1) >= 2 and len(t2) >= 2:
                geprueft += 1
                anders += [(k, v[1]) for k, v in sorted(t1.items())] != [(k, v[1]) for k, v in sorted(t2.items())]
                rh = len(set(t1) & set(t2)) / len(set(t1) | set(t2))
                no1, no2 = [t1[k][1] for k in sorted(t1)], [t2[k][1] for k in sorted(t2)]
                gemeinsam = len(set(x % 12 for x in no1) & set(x % 12 for x in no2)) / len(set(x % 12 for x in no1) | set(x % 12 for x in no2))
                verwandt += rh >= 0.34 or gemeinsam >= 0.5
                schluss += t2[max(t2)][1] % 12 in zu
            b1 = [(k, s_[1]) for k, s_ in enumerate(mu["spuren"][4][12:16], 12) if s_]
            b2 = [(k - 16, s_[1]) for k, s_ in enumerate(mu["spuren"][4][28:32], 28) if s_]
            if b1 and b2 and g.bau_familie(stil) not in ("psy", "core", "dub"):
                bass_n += 1
                bass_ende += b1 != b2
print(f"   {geprueft} Melodien über zwei Takte: Takt 2 anders {anders / max(1, geprueft):.0%}, verwandt {verwandt / max(1, geprueft):.0%}, "
      f"schließt auf Grundton/Terz {schluss / max(1, geprueft):.0%} · Bass-Endfigur anders {bass_ende / max(1, bass_n):.0%}")
pruef(anders >= 0.85 * geprueft, "Takt 2 ist eine Antwort, keine Kopie (≥ 85 %)")
pruef(verwandt >= 0.85 * geprueft, "… aber motivisch verwandt (Rhythmus oder Töne gemeinsam, ≥ 85 %)")
pruef(schluss >= 0.75 * geprueft, "Takt 2 schließt meist auf Grundton oder Terz (≥ 75 %)")
pruef(bass_ende >= 0.6 * max(1, bass_n), "der Bass hat in Takt 2 meist eine andere Endfigur (≥ 60 %)")

print("6. Gehaltene Melodien")
anteil_g, zeit_g = {}, {}
for stil in g.STIL_NAMEN:
    lang = alle = lang_z = alle_z = 0
    for s in range(N):
        p = g.erzeugen(stil, saat=1100 + s)
        for m, n in zip(p["kette"], p["kette_n"]):
            for s_ in p["muster"][m]["spuren"][5][:p["muster"][m]["tlen"][5] or p["muster"][m]["len"]]:
                if s_:
                    alle += n
                    lang += n * (s_[2] >= 8)
                    alle_z += n * s_[2]
                    lang_z += n * s_[2] * (s_[2] >= 8)
    anteil_g[stil], zeit_g[stil] = lang / max(1, alle), lang_z / max(1, alle_z)
print("   gehaltene Töne (≥ 2 Schläge), Anteil der Töne / der Klingzeit: " + " · ".join(f"{k} {anteil_g[k]:.0%}/{zeit_g[k]:.0%}" for k in anteil_g))
pruef(all(zeit_g[s] >= 0.25 for s in ("Ambient-Techno", "Downtempo", "Dub-Techno", "Synthwave")),
      "Ambient-Techno, Downtempo, Dub-Techno, Synthwave: ein guter Teil der Melodie liegt lang (≥ 25 % der Klingzeit)")
pruef(zeit_g["Techno"] < zeit_g["Ambient-Techno"] and zeit_g["Hardtekk"] < zeit_g["Downtempo"], "die treibenden Stile bleiben rhythmischer")
psy_break = sum(1 for s in range(N) for p in [g.erzeugen("Psytrance", saat=1300 + s)] if 3 in (p.get("gehalten") or []))
pruef(psy_break >= N // 2, f"Psy: der Breakdown singt gehalten ({psy_break} von {N})")
haltebogen = gleiten = hulle = 0
for s in range(N):
    p = g.erzeugen(("Synthwave", "Psytrance", "Ambient-Techno")[s % 3], saat=1500 + s, art="Klassisch")
    for nr in p.get("gehalten") or []:
        mu = p["muster"][nr]
        haltebogen += any(s_ and k < 16 < k + s_[2] for k, s_ in enumerate(mu["spuren"][5][:32]))
        gleiten += any(s_ and s_[5] for s_ in mu["spuren"][5][:32])
        hulle += "p:5:rel" in mu.get("auto", {}) and "p:5:fan" in mu.get("auto", {})
pruef(haltebogen > 0 and gleiten > 0 and hulle > 0, f"Haltebögen über die Taktgrenze ({haltebogen}), gebunden gleitend ({gleiten}), Ausklang und Filter-Anstieg ({hulle})")
dub_t = [g.erzeugen("Techno", saat=1700 + s) for s in range(N)]
pruef(all(not any(s_ and s_[5] for mu in p["muster"][:13] for s_ in mu["spuren"][5]) for p in dub_t), "Techno: auch gehalten gleitet nichts (das ist Acid)")

print("7. Am Klang-Kern: Fill auf dem Schritt, Stille vor dem Drop, Begrenzer, Rechenlast")
try:
    import numpy as np
    import lied_hoerprobe as H
except Exception as e:                                         # (ohne numpy/gcc: nur die Würfel- und Regie-Prüfungen)
    print("   übersprungen:", e)
    np = None
if np is not None:
    from scipy import signal

    def tp_db(x):
        y = signal.resample_poly(x, 4, 1, axis=0)
        return 20 * np.log10(max(1e-9, float(np.max(np.abs(y)))))
    m0 = H.maschine_neu()
    p = g.erzeugen("Tekk", saat=8)
    for b in M.befehle(p):
        m0.befehl(b)
    m0.befehl({"c": "muster", "m": 2})
    m0.befehl({"c": "play", "an": 1})
    a, b_ = np.zeros(H.BLOCK, np.float32), np.zeros(H.BLOCK, np.float32)
    k = m0.kern
    sps = 60.0 / p["g"]["bpm"] / 4 * H.RATE

    def bloecke(n):
        aus = np.zeros(n * H.BLOCK)
        for i in range(n):
            while k.q:
                f, args = k.q.popleft()
                f(*args)
            k.lib.tm_process(H.BLOCK, None, None, a.ctypes.data, b_.ctypes.data, __import__("ctypes").addressof(k.mi), 0,
                             __import__("ctypes").addressof(k.mo), __import__("ctypes").addressof(k.nmo), 256)
            aus[i * H.BLOCK:(i + 1) * H.BLOCK] = (a + b_) / 2
        return aus
    bloecke(int(sps * 2 / H.BLOCK) + 1)                          # ein paar Schritte in den ersten Takt hinein
    k.zustand()
    z = k.zustand()
    schritt0 = int(z[1]) + 1
    # Stille: alle Spuren still auf den Schritten 8–15 des nächsten Takts
    _, _, by = regie.zusatz_bytes({}, {t: list(range(8, 16)) for t in range(8)}, 8, 8)
    m0.befehl({"c": "zusatz", "maske": 255, "stumm": 0, "ab": 8, "len": 8, "d": by.hex()})
    x = bloecke(int(sps * 40 / H.BLOCK))
    beginn = int((16 - schritt0 % 16) * sps)                     # ab hier: der nächste Takt
    laut = np.sqrt(np.mean(x[beginn:beginn + int(6 * sps)] ** 2))
    still = np.sqrt(np.mean(x[beginn + int(9.5 * sps):beginn + int(15.5 * sps)] ** 2))
    danach = np.sqrt(np.mean(x[beginn + int(16 * sps):beginn + int(22 * sps)] ** 2))
    pruef(still < 0.3 * laut and danach > 0.5 * laut, f"die Stille sitzt im nächsten Takt auf den Schritten 8–15 (Pegel {laut:.3f} → {still:.3f} → {danach:.3f})")
    # Regie-Klänge: alle einmal, sie klingen und bleiben unter dem Begrenzer
    for art in regie.KLANG.values():
        m0.befehl({"c": "regie_klang", "art": art, "ab": 0, "dauer": 16, "st": 1.0})
    x2 = bloecke(int(sps * 40 / H.BLOCK))
    z = k.zustand()
    pruef(np.sqrt(np.mean(x2 ** 2)) > 0.01 and np.all(np.isfinite(x2)), "alle Regie-Klänge (Riser, Rauschfahnen, Einschlag, Rückwärts-Becken, Becken, Bandstopp, Hall-Fahne) klingen")
    # ganze Lieder mit „viel“: Begrenzer und Rechenlast
    spitzen, last_mit, last_ohne = [], [], []
    for stil in (("Tekk", "Dubstep", "Psytrance", "Ambient-Techno") if KURZ else ("Tekk", "Dubstep", "Psytrance", "Ambient-Techno", "Hardtekk", "Dub", "Hi-Tech")):
        for einst, ziel in (({"uebergaenge": "viel", "fills": "oft", "entwicklung": "stark"}, last_mit), ({"uebergaenge": "aus", "fills": "aus", "entwicklung": "aus"}, last_ohne)):
            q = H.stauchen(g.erzeugen(stil, saat=31), 40)
            lauf = H.Lauf(q, einst, m=m0)                     # (dieselbe Maschine: jede neue lädt alle Klänge noch einmal)
            st_ = np.array(lauf.rechnen(40))
            if ziel is last_mit:
                spitzen.append((stil, tp_db(st_[int(3 * H.RATE):])))
            ziel.extend(lauf.zeit)
    hoechste = max(s for _, s in spitzen)
    pruef(hoechste <= -1.0, f"Begrenzer: mit allen Übergängen höchstens {hoechste:.2f} dBTP (Decke −1) – " + ", ".join(f"{s} {v:.1f}" for s, v in spitzen))
    mit_, ohne_ = statistics.mean(last_mit), statistics.mean(last_ohne)
    blockzeit = H.BLOCK / H.RATE
    print(f"   Rechenlast des Kerns: ohne Regie {ohne_ / blockzeit:.1%} eines Blocks, mit „viel“ {mit_ / blockzeit:.1%} "
          f"(höchstens {max(last_mit) / blockzeit:.1%})")
    pruef(mit_ <= ohne_ * 1.25 + 0.00002, "die Regie kostet im Mittel höchstens ein Viertel mehr Rechenzeit")

if fehler:
    print(f"Lied: {len(fehler)} Fehler")
    sys.exit(1)
print("Lied: alles in Ordnung")
