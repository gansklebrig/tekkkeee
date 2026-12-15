"""Der Synth-Bann gilt am Endzustand – und die Synth-Stimmen sind wärmer (ab 1.46).

Meldung vom 15.12.2026 (Handy, Dark Psy): „Die ganzen Synth-Töne, so was wie die Säge, klingen alle immer sehr schrill … Ich habe die
jetzt alle schon rausgeworfen und trotzdem erscheinen sie noch.“ Seine Bewertungen im Diagnose-Repository belegen es: alle 27 Sorten
der Aufgabe „Acid“ verbannt (eine nach der anderen, 12:20–12:21 Uhr), und der Wurf von 12:29 trägt wieder „Acid Säge dunkel scharf“.

Dieser Test misst – unabhängig von generator.synth_bann, mit eigener Auswertung – am FERTIGEN Track:
  1. mit seiner Liste und mit einer Liste „alles Helle und Scharfe“: null verbannte Sorten in irgendeiner Synth-Stimme, in allen
     Stilen, beiden Spielmethoden, mit und ohne zweite Stimme – fest im Track, in aufgezeichneten Filterfahrten, in dem, was die
     echte Regie schickt, in der zweiten Stimme und knapp unter einer Schwelle (ohne den Fix: Hunderte Treffer)
  2. Aufgabe ganz verbannt: eine Aufnahme statt des Synths (Acid: die dunkelste, weichste Fassung) – und es steht im Track
  3. Richtungen: drei „… hell …“ einer Welle bzw. drei „… scharf“ → die ganze Richtung, auch in anderen Aufgaben; der Bass bleibt
  4. „raus“ am laufenden Track, festgehaltene Spuren, Wechsel der Spielmethode; ohne Urteile bleibt jeder Wurf, wie er ist
  5. Würfel: die Synth-Melodien liegen dunkler (kaum noch „hell“, nie „hell + scharf“ in den Psy-Stilen) und nicht mehr über C6
  6. Kern: Regler „Synth-Helligkeit“, Resonanz-Deckel, Höhen-Abfall, Pegel über die Lage, Dreieck, kein Aliasing – der Bass unverändert
  7. Einstellung: Grundwert, Menüzeile, Werte an den Kern"""
import collections
import copy
import json
import os
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
sys.path.insert(0, os.path.join(os.path.dirname(HIER), "werkzeug"))
TMP = tempfile.mkdtemp(prefix="tekk-bann-")
os.environ.update(TM_DATEN=TMP, TM_TON_SHM=TMP + "/zustand", TM_UI_SOCK=TMP + "/ui", TM_TON_SOCK=TMP + "/ton")
import numpy as np  # noqa: E402

import generator  # noqa: E402
import geschmack  # noqa: E402
import mastering  # noqa: E402
import modell as M  # noqa: E402
import regie  # noqa: E402
import synth_messen  # noqa: E402

fehler = []
SAATEN = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 40


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


def bann(liste, gut=()):
    s = geschmack.laden(True)
    for k in ("gut", "punkte", "arten", "einst"):
        s[k].clear()
    s["raus"][:] = list(liste)
    for k in gut:
        s["gut"][k] = 1
    geschmack.EINFLUSS = True


# seine Liste vom 15.12.2026 (27 Sorten) und eine zweite: alles Helle, alles Scharfe und ein paar einzelne
NUTZER = [f"synth/Acid {w} {t} {b}" for w in ("Säge", "Rechteck", "Sinus") for t in geschmack.SYNTH_TON for b in geschmack.SYNTH_BISS]
TEIL = ([f"synth/{r} {w} hell {b}" for r in ("Acid", "Stab", "Arp", "Klage", "Fläche", "Lead", "Sequenz") for w in ("Säge", "Rechteck") for b in geschmack.SYNTH_BISS]
        + [f"synth/{r} {w} {t} scharf" for r in ("Acid", "Stab", "Arp", "Klage", "Lead") for w in ("Säge", "Rechteck") for t in ("dunkel", "warm")]
        + ["synth/Acid Säge warm kernig", "synth/Bass Säge warm kernig", "synth/Bass Rechteck warm kernig"])


def kenn(sp, **mehr):
    return geschmack.synth_kennung({"name": sp["name"], "p": dict(sp["p"], **mehr)})


def regie_hoechst(p):
    """Was die ECHTE Regie der Melodie-Spur höchstens an Filter und Resonanz dazugibt: ein Aufbau und ein Drop bis zum Ende,
    Entwicklung „stark“, in der Spielmethode des Tracks (der Bogen fährt mit)."""
    gesendet = []
    rg = regie.Regie(lambda **b: gesendet.append(b), saat=3)
    e = dict(regie.STANDARD, entwicklung="stark")
    hoch = {"cut": 0.0, "res": 0.0}
    for rolle in ("aufbau", "drop", "groove", "breakdown"):
        for b in range(16):
            for schritt in (0, 8, 15):
                rg._versatz(p.get("stil"), {"b": b, "T": 16, "teil": {"rolle": rolle}}, e, schritt, p, 1.0 + b % 8 + 0.008)
    for b in gesendet:
        if b.get("c") == "regie_versatz":
            for spur, art, wert in b["w"]:
                if spur == 5 and art in (regie.RV["cut"], regie.RV["res"]):
                    name = "cut" if art == regie.RV["cut"] else "res"
                    hoch[name] = max(hoch[name], float(wert))
    return hoch


def stimmen(p):
    """→ [(Weg, Spur, Kennung)] aller Synth-Stimmen im Endzustand – eigene Auswertung, ohne generator.synth_bann zu fragen"""
    aus = []
    kette = set(p.get("kette") or range(13))
    for t, sp in enumerate(p["spuren"]):
        q = sp["p"]
        if float(q.get("typ", 0)) < 0.5 or not any(any(p["muster"][m]["spuren"][t]) for m in kette):
            continue
        cut, res = float(q.get("cut", 1)), float(q.get("res", 0))
        aus.append(("fest", t, kenn(sp)))
        for m in kette:
            for was in ("cut", "res"):
                fahrt = (p["muster"][m].get("auto") or {}).get(f"p:{t}:{was}")
                if isinstance(fahrt, dict) and fahrt and any(p["muster"][m]["spuren"][t]):
                    aus.append(("fahrt", t, kenn(sp, **{was: max(float(v) for v in fahrt.values())})))
        if t == 5:
            h = regie_hoechst(p)
            aus.append(("regie", t, kenn(sp, cut=cut + h["cut"])))
            aus.append(("regie", t, kenn(sp, res=min(0.97, res + h["res"]))))
            aus.append(("regie", t, kenn(sp, cut=cut + h["cut"], res=min(0.97, res + h["res"]))))
        for dc, dr in ((0.03, 0), (0, 0.04)):
            aus.append(("knapp", t, kenn(sp, cut=cut + dc, res=res + dr)))
    z = p.get("zweit")
    if isinstance(z, dict) and (z.get("kurz") or z.get("bogen")):
        qu = int(z.get("quelle", 5))
        sp = p["spuren"][qu]
        if float(sp["p"].get("typ", 0)) >= 0.5:
            w = int(z.get("welle", -1))
            aus.append(("zweit", qu, kenn(sp, wave=w if w >= 0 else sp["p"].get("wave", 0), cut=float(sp["p"].get("cut", 1)) + float(z.get("cut", 0)))))
    return aus


def zaehlen(liste, stile, saaten, spielweisen=(("bogen", "drop"),)):
    """→ (Würfe, Würfe mit Synth-Melodie, Würfe mit einer verbannten Sorte, Wege)"""
    raus = set(liste)
    n = synth5 = treffer = 0
    wege = collections.Counter()
    arten = list(generator.ARTEN)
    for stil in stile:
        for i in range(saaten):
            p = generator.erzeugen(stil, saat=5000 + i, art=arten[i % len(arten)])
            for methode, zweit in spielweisen:
                p["spielmethode"], p["zweitstimme"] = methode, zweit
                if zweit == "aus":
                    q = copy.deepcopy(p)
                    q.pop("zweit", None)
                else:
                    q = p
                n += 1
                synth5 += float(q["spuren"][5]["p"].get("typ", 0)) >= 0.5
                tr = [(w, t, k) for w, t, k in stimmen(q) if k in raus]
                treffer += bool(tr)
                for w in set(w for w, _, _ in tr):
                    wege[w] += 1
    return n, synth5, treffer, dict(wege)


print("1. Viele Würfe mit Bann-Liste: null verbannte Sorten im Endzustand")
ALLE = [("kurz", "aus"), ("kurz", "immer"), ("bogen", "aus"), ("bogen", "immer")]
for name, liste in (("seine Liste (27 Sorten „Acid“)", NUTZER), ("alles Helle und Scharfe", TEIL)):
    bann(liste)
    n, s5, treffer, wege = zaehlen(liste, generator.STIL_NAMEN, max(8, SAATEN // 4), ALLE)
    pruef(treffer == 0, f"{name}: {n} Fassungen (alle {len(generator.STIL_NAMEN)} Stile × Kurz/Bögen × ohne/mit zweiter Stimme), {s5} mit Synth-Melodie – "
                        f"verbannte Sorten: {treffer} {wege or ''}")
    n, s5, treffer, wege = zaehlen(liste, ["Dark Psy", "Psycore", "Psytrance", "Hi-Tech", "Tekk", "Acid", "Psy-Bounce"], SAATEN)
    pruef(treffer == 0, f"{name}: seine Stile und Tekk/Acid, {n} Würfe – verbannte Sorten: {treffer} {wege or ''}")

print("2. Aufgabe ganz verbannt")
bann(NUTZER)
pruef(geschmack.synth_alle_verbannt("Acid") and not geschmack.synth_alle_verbannt("Bass") and not geschmack.synth_alle_verbannt("Lead"),
      "27 verbannte Sorten: die Aufgabe „Acid“ gilt als ganz verbannt (Bass und Lead nicht)")
for stil in ("Dark Psy", "Psycore", "Psytrance", "Hi-Tech", "Psy-Bounce"):
    ps = [generator.erzeugen(stil, saat=n, art="Klassisch") for n in range(700, 712)]
    aufnahme = [p for p in ps if float(p["spuren"][5]["p"].get("typ", 0)) < 0.5]
    hinweis = [p for p in aufnahme if any("Aufnahme statt" in h for h in p.get("synth_hinweis") or [])]
    pruef(len(aufnahme) == len(ps) and len(hinweis) == len(ps), f"{stil}: die Melodie spielt eine Aufnahme statt des Synths ({len(aufnahme)} von {len(ps)}), "
          f"und es steht im Track ({(ps[0].get('synth_hinweis') or ['–'])[0][:60]} …)")
    pruef(all(any(any(p["muster"][m]["spuren"][5]) for m in p["kette"]) for p in ps) and all((p.get("melodie") or {}).get("art") for p in ps),
          f"{stil}: die Melodie ist da und hat eine Lead-Art ({collections.Counter((p.get('melodie') or {}).get('art') for p in ps).most_common(3)})")
ps = [generator.erzeugen("Acid", saat=n) for n in range(700, 712)]
sorten = collections.Counter(geschmack.synth_kennung(p["spuren"][5]) for p in ps)
pruef(set(sorten) == {"synth/Acid Dreieck dunkel weich"}, f"Genre Acid behält seine Linie – als dunkelste, weichste Fassung ({dict(sorten)})")
bann(NUTZER + [f"synth/Acid Dreieck {t} {b}" for t in geschmack.SYNTH_TON for b in geschmack.SYNTH_BISS])
p = generator.erzeugen("Acid", saat=701)
pruef(geschmack.synth_kennung(p["spuren"][5]) == "synth/Acid Dreieck dunkel weich" and any("jede Sorte ist verbannt" in h for h in p.get("synth_hinweis") or []),
      f"wirklich jede Sorte verbannt (auch das Dreieck): die zahmste Fassung, mit Hinweis ({(p.get('synth_hinweis') or ['–'])[0]})")

print("3. Richtungen")
bann(["synth/Acid Säge hell scharf", "synth/Stab Säge hell kernig", "synth/Lead Säge hell weich"])
g = geschmack.synth_gemieden()
pruef(g["hell"] == {0} and not g["scharf"], "drei verbannte „Säge hell …“ (in drei Aufgaben): Säge kommt nirgends mehr hell")
pruef(not geschmack.synth_erlaubt("Arp", (0, 2, 0)) and geschmack.synth_erlaubt("Arp", (1, 2, 0)) and geschmack.synth_erlaubt("Arp", (0, 1, 0))
      and geschmack.synth_erlaubt("Bass", (0, 2, 0)), "… auch in einer anderen Aufgabe; Rechteck hell und Säge warm bleiben; der Bass ist ausgenommen")
bann(["synth/Acid Säge warm scharf", "synth/Acid Rechteck dunkel scharf", "synth/Lead Rechteck warm scharf"])
pruef(geschmack.synth_gemieden()["scharf"] and not geschmack.synth_erlaubt("Stab", (3, 0, 2)) and geschmack.synth_erlaubt("Stab", (3, 0, 1)),
      "drei verbannte „… scharf“: nichts Scharfes mehr, in keiner Melodie-Aufgabe")
geschmack.EINFLUSS = False
pruef(geschmack.synth_erlaubt("Stab", (3, 0, 2)) and not geschmack.synth_erlaubt("Acid", (0, 1, 2)),
      "Schalter „Bewertungen beeinflussen den Würfel“ aus: keine Richtungen – ausdrücklich Verbanntes bleibt draußen")
geschmack.EINFLUSS = True
bann(["synth/Acid Säge hell scharf", "synth/Stab Säge hell kernig", "synth/Lead Säge hell weich"], gut=["synth/Arp Säge hell weich"])
pruef(geschmack.synth_erlaubt("Arp", (0, 2, 0)), "eine ausdrücklich gute Sorte bleibt erlaubt, auch in einer gemiedenen Richtung")
bann([f"synth/Stab Säge {t} {b}" for t in ("dunkel", "warm") for b in geschmack.SYNTH_BISS])
pruef(not geschmack.synth_erlaubt("Stab", (0, 2, 1)) and geschmack.synth_erlaubt("Stab", (1, 2, 1)) and geschmack.synth_erlaubt("Lead", (0, 0, 0)),
      "sechs von neun Sorten einer Welle in einer Aufgabe verbannt: dort die ganze Welle (anderswo nicht)")
bann(["synth/Lead Rechteck hell kernig"])
spur = {"name": "Lead", "p": dict(M.P_STANDARD, typ=1, wave=1, cut=0.515, res=0.45)}
pruef(geschmack.synth_kennung(spur) == "synth/Lead Rechteck warm kernig" and geschmack.synth_spielraum(spur)[0] == 0.0,
      "Schwelle: Filter 51,5 % heißt „warm“, klingt aber wie das verbannte „hell“ – kein Spielraum nach oben")
pr = {"stil": "Tekk", "saat": 1, "spuren": [{"name": "x", "p": dict(M.P_STANDARD)} for _ in range(5)] + [spur] + [{"name": "x", "p": dict(M.P_STANDARD)} for _ in range(2)],
      "muster": [{"auto": {"p:5:cut": {"0": 0.5, "8": 0.75}}, "spuren": [[] for _ in range(8)], "len": 16}]}
generator.synth_bann(pr)
pruef(spur["p"]["cut"] <= 0.52 - geschmack.SYNTH_ABSTAND_TON + 1e-9 and max(pr["muster"][0]["auto"]["p:5:cut"].values()) <= 0.52 - geschmack.SYNTH_ABSTAND_TON + 1e-9
      and spur["p"]["cut"] + pr.get("synth_raum", {}).get("5", [1, 1])[0] <= 0.52 - geschmack.SYNTH_ABSTAND_TON + 1e-9,
      f"… synth_bann hält Abstand (Filter {spur['p']['cut']}), deckelt die Filterfahrt ({max(pr['muster'][0]['auto']['p:5:cut'].values())}) und sagt der Regie: nicht weiter auf")

print("4. Am laufenden Track, festgehalten, Spielmethode – und ohne Urteile bleibt alles, wie es ist")
bann([])
ohne = [generator.erzeugen(st, saat=n) for st in ("Dark Psy", "Acid", "Tekk", "Synthwave") for n in range(40, 46)]
pruef(all("synth_raum" not in p and "synth_hinweis" not in p for p in ohne), "ohne Synth-Urteile: kein Spielraum-Deckel, kein Hinweis im Track")
vorher = [json.dumps(p, sort_keys=True) for p in ohne]
for p in ohne:
    generator.synth_bann(p)
    generator.spielweisen(p)
pruef(vorher == [json.dumps(p, sort_keys=True) for p in ohne], "ohne Synth-Urteile ändert synth_bann nichts (Bit für Bit), auch nicht über „Spielweisen neu rechnen“")
p = next(p for p in ohne if p["stil"] == "Acid")
k0 = geschmack.synth_kennung(p["spuren"][5])
geschmack.raus(k0)
aend = generator.synth_bann(p)
k1 = geschmack.synth_kennung(p["spuren"][5])
pruef(k1 != k0 and geschmack.urteil(k1) != "raus" and any(i == 5 for i, _, _ in aend) and not [x for x in stimmen(p) if x[2] == k0],
      f"„raus“ am laufenden Track: {geschmack.klang_name(k0)} → {geschmack.klang_name(k1)} – auch Fahrten, Regie und zweite Stimme sind frei davon")
alt = generator.erzeugen("Acid", saat=77)
bann([geschmack.synth_kennung(alt["spuren"][5])])
neu = generator.erzeugen("Acid", saat=78, projekt=alt)
generator.festhalten(neu, alt, [5])
pruef(geschmack.urteil(geschmack.synth_kennung(neu["spuren"][5])) != "raus" and json.dumps(neu["muster"][2]["spuren"][5]) == json.dumps(alt["muster"][2]["spuren"][5]),
      "festgehaltene Synth-Spur mit inzwischen verbannter Sorte: die Noten bleiben, der Klang weicht aus")
bann(TEIL)
p = generator.erzeugen("Hi-Tech", saat=5003)
p["zweit"]["welle"], p["zweit"]["cut"] = 0, 0.2                    # jemand (ein älterer Stand) hat der zweiten Stimme eine helle Säge gegeben
generator.spielweisen(p)
pruef(not [x for x in stimmen(p) if x[2] in set(TEIL)], "Spielweisen neu gerechnet (Wechsel Kurz ⇄ Bögen, zweite Stimme): keine verbannte Sorte")

print("5. Würfel: dunkler, wärmer, tiefer")
bann([])
for stil in ("Dark Psy", "Psycore", "Psytrance", "Hi-Tech"):
    ps = [p for p in (generator.erzeugen(stil, saat=n) for n in range(900, 900 + SAATEN)) if float(p["spuren"][5]["p"].get("typ", 0)) >= 0.5]
    st = [geschmack.synth_stufen(p["spuren"][5]["p"]) for p in ps]
    hell = sum(1 for s_ in st if s_[1] == 2) / max(1, len(st))
    hell_scharf = sum(1 for s_ in st if s_[1] == 2 and s_[2] == 2)
    cut = float(np.mean([p["spuren"][5]["p"]["cut"] for p in ps]))
    res = float(np.mean([p["spuren"][5]["p"]["res"] for p in ps]))
    pruef(len(ps) >= SAATEN // 4 and hell <= 0.2 and hell_scharf == 0 and cut <= 0.48 and res <= (0.72 if stil == "Hi-Tech" else 0.55),
          f"{stil}: {len(ps)} Synth-Melodien – „hell“ {hell * 100:.0f} % (bis 1.45: 17–50 %), „hell + scharf“ {hell_scharf}, Filter im Mittel {cut:.2f}, Resonanz {res:.2f}")
    hoch, mitte = [], []
    for p in ps:
        toene = sorted(int(s[1]) for mu in p["muster"][:13] for s in mu["spuren"][5][:mu["len"]] if s)
        if toene:
            basis = 36 + int(p["grundton"]) % 12 + 12 * int(p["spuren"][5]["p"]["okt"])
            hoch.append(basis + toene[int(0.95 * (len(toene) - 1))])
            mitte.append(basis + toene[len(toene) // 2])
    oben = sum(1 for h in hoch if h > 88) / max(1, len(hoch))
    # (bis 1.45, dieselben Saaten: Hi-Tech 86,4 im Mittel und 40 % der Würfe über E6, Psycore 88,3 und 45 % – weit gespannte Linien
    #  bleiben oben, damit die Melodie nicht in den Bass rutscht; dort nimmt der Kern Pegel und Filter zurück, siehe Abschnitt 6)
    pruef(hoch and float(np.mean(hoch)) <= (85.0 if stil == "Hi-Tech" else 88.0) and oben <= (0.3 if stil == "Hi-Tech" else 0.5) and min(mitte) >= 59,
          f"{stil}: Lage – 95 % der Töne liegen im Mittel unter MIDI {np.mean(hoch):.1f} (C6 = 84), {oben * 100:.0f} % der Würfe reichen über E6; "
          f"die Mitte der Melodie fällt nie unter MIDI {min(mitte)}")
welle = collections.Counter(int(p["spuren"][5]["p"]["wave"]) for stil in ("Dark Psy", "Psycore") for p in (generator.erzeugen(stil, saat=n) for n in range(900, 900 + SAATEN))
                            if float(p["spuren"][5]["p"].get("typ", 0)) >= 0.5)
pruef(welle[3] >= 0.25 * sum(welle.values()) and welle[0] <= 0.6 * sum(welle.values()),
      f"Dark Psy und Psycore: das weiche Dreieck singt mit (Säge {welle[0]}, Rechteck {welle[1]}, Dreieck {welle[3]})")
for stil, lead in (("Psycore", "Tragend"), ("Dark Psy", "Ruf")):
    # (Grundform: dort gehört der Klang zur Lead-Art, die spielt – eine Bauart kann die Lead-Art wechseln, der Klang bleibt je Saat)
    ps = [p for p in (generator.erzeugen(stil, saat=n, bau="Grundform") for n in range(900, 900 + 3 * SAATEN))
          if float(p["spuren"][5]["p"].get("typ", 0)) >= 0.5 and (p.get("melodie") or {}).get("art") == lead]
    q = [p["spuren"][5]["p"] for p in ps]
    pruef(len(q) >= 3 and all(x["res"] <= 0.36 and x["cut"] <= 0.56 and x["envmod"] <= 0.36 for x in q) and any(int(x["wave"]) == 3 for x in q),
          f"{stil}: seine Lead-Art „{lead}“ bleibt ({len(q)} Würfe) – mit weichem, warmem Klang (Resonanz ≤ {max(x['res'] for x in q):.2f}, Filter ≤ {max(x['cut'] for x in q):.2f}, "
          f"Dreieck in {sum(1 for x in q if int(x['wave']) == 3)} davon)")

print("6. Kern")


def db(x):
    return float(10 * np.log10(x + 1e-30))


def anteil(x, lo, hi=20000):
    f, p = synth_messen.spektrum(x)
    return db(p[(f >= lo) & (f < hi)].sum() / (p[(f >= 20) & (f < 20000)].sum() + 1e-30))


def zentroid(x):
    f, p = synth_messen.spektrum(x)
    m = (f >= 20) & (f < 20000)
    return float((f[m] * p[m]).sum() / (p[m].sum() + 1e-30))


klang = (("cut", 0.6), ("res", 0.3))
z = [zentroid(synth_messen.ton(0, 60, mehr=klang, helligkeit=h)) for h in (0.0, 0.2, 0.4, 0.7, 1.0)]
pruef(all(a < b for a, b in zip(z, z[1:])) and z[0] < 0.85 * z[2] and z[4] > 1.25 * z[2],
      f"Synth-Helligkeit: dunkler … heller in jeder Stufe (Schwerpunkt {' · '.join(f'{v:.0f}' for v in z)} Hz bei 0 · 20 · 40 · 70 · 100 %)")
ohne_regler = synth_messen.ton(0, 60, mehr=klang)
pruef(abs(zentroid(ohne_regler) - z[2]) < 1.0, "ohne die Einstellung gilt der Grundwert 40 %")
hoehen = [anteil(synth_messen.ton(0, 72, mehr=(("cut", 1.0),), helligkeit=h), 10000) for h in (0.0, 0.4, 1.0)]
pruef(hoehen[0] < hoehen[1] - 3.0 and hoehen[1] < hoehen[2] - 3.0 and hoehen[1] < -17.0,
      f"Höhen-Abfall: über 10 kHz bleibt bei ganz offenem Filter {hoehen[1]:.1f} dB der Stimme (dunkel {hoehen[0]:.1f}, hell {hoehen[2]:.1f})")
spitzen = {}
f0 = 440.0 * 2 ** ((36 - 69) / 12.0)
for cut in (0.45, 0.85):                                         # (leise gespielt: sonst misst man die Sättigung der Summe mit)
    f, p0 = synth_messen.spektrum(synth_messen.ton(0, 36, mehr=(("cut", cut), ("res", 0.0), ("vol", 0.15))))
    f, p1 = synth_messen.spektrum(synth_messen.ton(0, 36, mehr=(("cut", cut), ("res", 0.97), ("vol", 0.15))))
    spitzen[cut] = max(db(p1[(f > k * f0 - 8) & (f < k * f0 + 8)].sum()) - db(p0[(f > k * f0 - 8) & (f < k * f0 + 8)].sum()) for k in range(1, int(16000 / f0)))
pruef(17.0 <= spitzen[0.45] <= 21.0 and spitzen[0.85] <= 11.5,
      f"Resonanz-Spitze gedeckelt (größte Anhebung eines Obertons gegen dieselbe Stimme ohne Resonanz): unten darf sie beißen (+{spitzen[0.45]:.1f} dB), "
      f"bei offenem Filter kaum noch (+{spitzen[0.85]:.1f} dB) – bis 1.45 überall bis +34 dB")
laut = [db((synth_messen.ton(2, m, mehr=(("cut", 1.0),))[-20000:] ** 2).mean()) for m in (60, 72, 84, 96)]
pruef(abs(laut[0] - laut[1]) < 0.4 and 1.0 < laut[1] - laut[2] < 2.2 and 2.2 < laut[1] - laut[3] < 3.8,
      f"Pegel über die Lage (Sinus, offen): bis C5 gleich, darüber 1,5 dB je Oktave leiser ({' · '.join(f'{v:.1f}' for v in laut)} dB bei C4 · C5 · C6 · C7)")
dreieck, sinus = synth_messen.ton(3, 60), synth_messen.ton(2, 60)
f, pd = synth_messen.spektrum(dreieck)
dritte = db(pd[(f > 3 * 261.6 - 12) & (f < 3 * 261.6 + 12)].sum() / pd[(f > 261.6 - 12) & (f < 261.6 + 12)].sum())
pruef(-21.5 < dritte < -17.0 and anteil(dreieck, 2000) < -30.0 and anteil(sinus, 600) < -50.0,
      f"Dreieck (neue Welle): dritter Oberton {dritte:.1f} dB (rechnerisch −19,1), über 2 kHz nur {anteil(dreieck, 2000):.1f} dB – weich")
alias = [synth_messen.oszillator(w, m)[0] for w in (0, 1, 3) for m in (84, 96)]
pruef(max(alias) < -34.0, f"Oszillatoren bandbegrenzt: neben den Obertönen höchstens {max(alias):.1f} dB (Säge, Rechteck, Dreieck bei C6 und C7)")
pruef(M.WELLEN[3] == "Dreieck" and M.SPUR_REGLER["wave"][2] == 3 and geschmack.synth_kennung({"name": "Lead", "p": {"typ": 1, "wave": 3, "cut": 0.4, "res": 0.2}})
      == "synth/Lead Dreieck warm weich" and geschmack.synth_teile("synth/Lead Dreieck warm weich") == ("Lead", (3, 1, 0)),
      "Dreieck in Modell und Kennung („synth/Lead Dreieck warm weich“)")

print("7. Einstellung „Synth-Helligkeit“")
pruef(mastering.synth_hell({}) == 0.4 and mastering.synth_hell({"synth_hell": 0.9}) == 0.9 and mastering.synth_hell({"synth_hell": "x"}) == 0.4
      and mastering.GRUNDWERTE["synth_hell"] == 0.4, "Grundwert 40 % (deutlich wärmer als bis 1.45), kaputte Werte fallen darauf zurück")
w = dict((int(a), b) for a, b in mastering.werte({"synth_hell": 0.25}, "Dark Psy"))
pruef(w.get(mastering.SHELL) == 0.25 and mastering.SHELL == 25, "der Wert geht mit dem Feinschliff an den Kern (Nummer 25)")


class _App:
    def __init__(self):
        self.e, self.projekt, self.z, self.gesendet = {}, {"stil": "Dark Psy", "saat": 1}, None, []
        self.ton = self
        self.m = None

    def cmd(self, **b):
        self.gesendet.append(b)


app = _App()
zeilen = mastering.menue_zeilen(app)
zeile = next((z_ for z_ in zeilen if z_.get("text", "").startswith("Synth-Helligkeit")), None)
pruef(zeile is not None and zeile["wert"]() == "40 % · Grundwert", f"Menüzeile im Feinschliff: „{zeile and zeile['text']}“ = {zeile and zeile['wert']()}")
try:
    zeile["dreh"](-1)
    zeile["dreh"](-1)
    runter = (app.e.get("synth_hell"), zeile["wert"]())
    zeile["ok"]()
    pruef(runter == (0.3, "30 % · dunkler") and app.e.get("synth_hell") == 0.4,
          f"drehen = dunkler/heller in 5-%-Schritten ({runter[1]}), drücken = Grundwert")
    pruef(any(b.get("c") == "master" and [mastering.SHELL, 0.3] in b["w"] for b in app.gesendet), "… und jede Änderung geht sofort an den Kern")
except Exception as ex:
    pruef(False, f"Menüzeile bedienen: {ex!r}")
pruef(mastering.fern_stand(app).get("synth_hell") == 0.4, "Fernbedienung kennt den Wert")

print()
if fehler:
    print(f"FEHLER ({len(fehler)}):")
    for f_ in fehler:
        print("  -", f_)
    sys.exit(1)
print("Synth-Bann am Endzustand und wärmere Synth-Stimmen: alles in Ordnung")
