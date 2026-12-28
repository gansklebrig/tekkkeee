# -*- coding: utf-8 -*-
"""Eingängigkeit (ab 1.40): was eine Melodie zum Ohrwurm macht – als Zahl.

Die Melodie-Engine (melodie.py) würfelt je Track mehrere Kandidaten (Motiv, Phrasen-Form, Spielweise) und nimmt den, der hier am
besten abschneidet – fest je Saat. Dieselbe Messung läuft als Test (tests/ohrwurm_test.py) und als Werkzeug
(werkzeug/ohrwurm_messen.py).

Gemessen wird der Hook, so wie er im vollen Teil klingt (vier Takte, 64 Sechzehntel), an acht Dingen, jedes 0 … 1:

  rhythmus   Der Rhythmus kehrt wieder: Takt 3 greift Takt 1 auf, Takt 2 oder 4 antworten im selben Rhythmus.
  profil     Der Rhythmus hat ein Gesicht: nicht alles gleich lang (lang–kurz, Lücke, Vorgriff), ein Teil der Töne sitzt neben
             den Schlägen – aber nicht alle.
  akkord     Auf den Vierteln stehen Akkordtöne (Spannung nur als Durchgang dazwischen).
  kontur     Die Linie ist singbar: Schritte, Terzen und Tonwiederholungen überwiegen, Sprünge sind die Ausnahme –
             und sie besteht nicht nur aus einem Ton.
  gipfel     Begrenzter Tonumfang (höchstens eine Dezime) mit einem Höhepunkt, der selten vorkommt.
  atem       Lücken gehören zum Hook: jede Zwei-Takt-Hälfte hat eine Pause, insgesamt weder zugestopft noch leer.
  form       Frage und Antwort: Takt 3 = Takt 1 (auch in den Tönen), Takt 2 endet offen, Takt 4 kommt nach Hause.
  kopf       Die ersten drei, vier Töne (der eigentliche Haken: Rhythmus + Tonschritte) kehren wieder – gleich oder als Sequenz.

Dazu über das ganze Lied (nur messen(), nicht bei der Auswahl):
  wiederkehr In wie vielen Teilen der Liedform, die eine Melodie haben, der Hook zu erkennen ist.

Was die Zahl nicht kann: Sie misst Handwerk (Wiederholung, Gestalt, Auflösung), nicht ob eine Melodie jemanden berührt. Sie hebt
den Durchschnitt und sortiert Belangloses aus – einen Geniestreich erkennt sie nicht."""
import random as _random

# Wie eine Lead-Art spielt: lang (wenige, lange Töne) · dicht (Sechzehntel-Figuren) · luft (kurzer Ruf, dann Raum fürs Echo) ·
# sonst hook (Achtel-Motive). Danach richten sich die Soll-Werte für Dichte und Pausen.
KLASSE = {"Ruf": "lang", "Tragend": "lang", "Singend": "lang", "Klage": "lang", "Rückwärts": "lang", "Glocken": "lang",
          "Synth-Hook": "lang", "Rolling-Arp": "dicht", "Raser": "dicht", "Gate-Pad": "dicht", "Synth-Arp": "dicht", "Chip-Arp": "dicht",
          "Kalt-Arp": "dicht", "Melodica": "luft", "Bläsersatz": "luft", "Echo-Antwort": "luft"}
# (Einsätze je Takt von–bis, Pausenanteil von–bis, kürzeste Lücke, die als Atemzug zählt)
SOLL = {"lang": ((1.0, 5.0), (0.0, 0.6), 2), "hook": ((2.5, 9.0), (0.2, 0.7), 3), "dicht": ((6.0, 15.0), (0.05, 0.5), 1),
        "luft": ((1.0, 6.0), (0.3, 0.85), 6)}
GEWICHT = {"rhythmus": 0.17, "profil": 0.17, "akkord": 0.12, "kontur": 0.11, "gipfel": 0.09, "atem": 0.10, "form": 0.11, "kopf": 0.13}
# „luft“ (Dub: ein Ruf, dann antwortet das Echo): die Wiederholung macht das Echo, nicht die Phrase – Rhythmus-Wiederkehr zählt weniger
GEWICHT_LUFT = {"rhythmus": 0.08, "profil": 0.2, "akkord": 0.14, "kontur": 0.14, "gipfel": 0.1, "atem": 0.16, "form": 0.08, "kopf": 0.1}
# Gemessen (werkzeug/vielfalt.py, sechs Stile, je 16 Würfe): mit zwölf Kandidaten, Mindest-Güte 0,62 und einem Fenster von 0,10
# lag die Eingängigkeit im Mittel bei 90,8 %, mit 24 Kandidaten, 0,78 und 0,045 bei 93,0 % – bei **gleicher** Vielfalt (42,8 %).
# Die Vielfalt kommt also nicht aus einer weichen Auswahl, sondern aus mehr Material (Motive, Formen, Charaktere, Lead-Arten);
# die Auswahl darf darum streng bleiben. Ein Wurf kostet dabei rund 90 ms – wie mit fünf Kandidaten.
KANDIDATEN = 24                         # so viele Hooks würfelt die Engine je Track (bis 1.58: fünf)
MINDEST = 0.78                          # so gut muss ein Kandidat mindestens sein, um in die engere Wahl zu kommen
ABSTAND_ZUM_BESTEN = 0.045              # … und höchstens so viel schlechter als der beste
RHYTHMUS_MINDEST = 0.35                 # … und sein Rhythmus muss wiederkehren
KOPF_MINDEST = 0.45                     # … und sein Kopf muss zurückkommen
AKKORD = (0, 2, 4)


def klasse(art):
    return KLASSE.get(art, "hook")


def _jaccard(a, b):
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


def _im_band(x, von, bis, weich):
    """1 im Band, fällt außerhalb über „weich“ auf 0"""
    if von <= x <= bis:
        return 1.0
    d = (von - x) if x < von else (x - bis)
    return max(0.0, 1.0 - d / weich)


def werte(noten, laenge=64, art=None):
    """Noten [{p, d, s (Stufe, 0 = Grundton), c (chromatisch)}] → die acht Werte und „punkte“ (gewichtete Summe)"""
    kl = klasse(art)
    (e_von, e_bis), (p_von, p_bis), luecke = SOLL[kl]
    noten = sorted((n for n in noten if 0 <= n["p"] < laenge), key=lambda n: n["p"])
    takte = max(1, laenge // 16)
    if len(noten) < 2:
        leer = {k: 0.0 for k in GEWICHT}
        leer["punkte"] = 0.0
        return leer
    ein = [n["p"] for n in noten]
    je_takt = [{p - 16 * t for p in ein if 16 * t <= p < 16 * (t + 1)} for t in range(takte)]
    # --- Rhythmus kehrt wieder
    if takte >= 4:
        rhy = 0.5 * _jaccard(je_takt[0], je_takt[2]) + 0.5 * max(_jaccard(je_takt[0], je_takt[1]), _jaccard(je_takt[1], je_takt[3]))
        h0, h1 = {p for p in ein if p < 32}, {p - 32 for p in ein if p >= 32}
        rhy = max(rhy, 0.9 * _jaccard(h0, h1) if (kl in ("lang", "luft") and h0 and h1) else 0.0)
    else:
        rhy = _jaccard(je_takt[0], je_takt[-1])
    # --- Gesicht des Rhythmus: die Abstände der Einsätze in der rhythmischen Einheit (ein Takt; lange Linien: zwei Takte).
    # Gleichmäßig (alles Achtel, alles Viertel) hat kein Gesicht; lang neben kurz hat eins.
    einheit = 32 if kl in ("lang", "luft") else 16
    gesichter = []
    for e in range(laenge // einheit):
        drin = [p for p in ein if einheit * e <= p < einheit * (e + 1)]
        if len(drin) < 2:
            continue
        ab = [b - a_ for a_, b in zip(drin, drin[1:])]
        if len(set(ab)) == 1:
            gesichter.append(0.25 if len(drin) >= 3 else 0.5)
        else:
            gesichter.append(1.0 if max(ab) >= 2 * min(ab) and (len(set(ab)) >= 2 and ab.count(max(set(ab), key=ab.count)) / len(ab) <= 0.75) else 0.7)
    ioi = (sum(gesichter) / len(gesichter)) if gesichter else 0.3
    # Synkope/Vorgriff: ein Einsatz neben dem Schlag, und auf dem nächsten Schlag kommt kein neuer Ton
    raster = 8 if kl == "lang" else 4
    einsatz = set(ein)
    synkopen = sum(1 for p in ein if p % raster and ((p // raster + 1) * raster) not in einsatz) / len(ein)
    synk = _im_band(synkopen, 0.1, 0.5, 0.25) if kl != "dicht" else _im_band(synkopen, 0.0, 0.4, 0.3)
    dichte = _im_band(len(ein) / takte, e_von, e_bis, 2.5)
    toene = len({n["s"] for n in noten})
    vorrat = 1.0 if 3 <= toene <= 6 else (0.7 if toene in (2, 7) else 0.4)       # ein Haken kommt mit drei bis sechs Tönen aus
    if art == "Hypno":
        vorrat = 1.0 if toene <= 4 else 0.6
    profil = (0.5 * ioi + 0.3 * synk + 0.2 * vorrat) * (0.5 + 0.5 * dichte)
    # --- Akkordtöne auf den Vierteln
    schwer = [n for n in noten if n["p"] % 4 == 0]
    akkord = (sum(1 for n in schwer if not n.get("c") and n["s"] % 7 in AKKORD) / len(schwer)) if schwer else 0.8
    # --- Kontur
    schritte = [b["s"] - a["s"] for a, b in zip(noten, noten[1:])]
    nah = sum(1 for d in schritte if abs(d) <= 2 or abs(d) == 7) / len(schritte)
    gleich = sum(1 for d in schritte if d == 0) / len(schritte)
    weit = sum(1 for d in schritte if abs(d) > 4 and abs(d) != 7) / len(schritte)
    kontur = max(0.0, nah - weit) * (1.0 if gleich <= 0.6 or art == "Hypno" else 0.65)
    # --- Umfang und Höhepunkt
    hoch, tief = max(n["s"] for n in noten), min(n["s"] for n in noten)
    umfang = hoch - tief
    u = 1.0 if 2 <= umfang <= 9 else (0.7 if umfang in (1, 10, 11) else (0.6 if art == "Hypno" and umfang == 0 else 0.3))
    oben = sum(1 for n in noten if n["s"] == hoch) / len(noten)
    gipfel = 0.5 * u + 0.5 * _im_band(oben, 0.0, 0.25, 0.4)
    # --- Atem
    belegt = [False] * laenge
    for i, n in enumerate(noten):
        bis = min(laenge, n["p"] + max(1, int(n["d"])), noten[i + 1]["p"] if i + 1 < len(noten) else laenge)
        for k in range(n["p"], bis):
            belegt[k] = True
    pause = 1.0 - sum(belegt) / laenge
    haelften = max(1, laenge // 32)
    mit_luft = 0
    for h in range(haelften):
        lauf = beste = 0
        for k in range(32 * h, min(laenge, 32 * (h + 1))):
            lauf = 0 if belegt[k] else lauf + 1
            beste = max(beste, lauf)
        mit_luft += beste >= luecke
    atem = 0.5 * mit_luft / haelften + 0.5 * _im_band(pause, p_von, p_bis, 0.25)
    # --- Form: Takt 3 = Takt 1, Takt 2 offen, Takt 4 nach Hause
    letzt = noten[-1]
    schluss = 1.0 if (not letzt.get("c") and letzt["s"] % 7 in (0, 2)) else (0.6 if letzt["s"] % 7 == 4 else 0.2)
    if takte >= 4:
        t1 = {n["p"]: n["s"] for n in noten if n["p"] < 16}
        t3 = {n["p"] - 32: n["s"] for n in noten if 32 <= n["p"] < 48}
        gem = set(t1) & set(t3)
        gleich13 = (sum(1 for k in gem if t1[k] == t3[k]) / max(len(t1), len(t3))) if (t1 and t3) else 0.0
        mitte = [n for n in noten if n["p"] < 32]
        offen = 1.0 if (mitte and mitte[-1]["s"] % 7 != 0) else 0.5
        form = 0.4 * gleich13 + 0.35 * schluss + 0.25 * offen
    else:
        form = 0.5 + 0.5 * schluss
    # --- der Kopf (die ersten Töne: Abstände + Tonschritte) kehrt wieder
    k = min(3, len(noten) - 1)
    zelle = [(noten[i + 1]["p"] - noten[i]["p"], noten[i + 1]["s"] - noten[i]["s"]) for i in range(k)]
    ganz = rh = 0
    for j in range(1, len(noten) - k):
        z2 = [(noten[j + i + 1]["p"] - noten[j + i]["p"], noten[j + i + 1]["s"] - noten[j + i]["s"]) for i in range(k)]
        if z2 == zelle:
            ganz += 1
        elif [a for a, _ in z2] == [a for a, _ in zelle]:
            rh += 1
    treffer = ganz + 0.5 * rh
    kopf = 1.0 if treffer >= 2 else (0.75 if treffer >= 1 else (0.45 if treffer > 0 else 0.15))
    w = dict(rhythmus=rhy, profil=profil, akkord=akkord, kontur=kontur, gipfel=gipfel, atem=atem, form=form, kopf=kopf)
    gew = GEWICHT_LUFT if kl == "luft" else GEWICHT
    w["punkte"] = sum(gew[k_] * w[k_] for k_ in gew)
    if toene < 3 and art != "Hypno":                   # ein, zwei Töne sind ein Signal, kein Hook (Techno-Hypnose ausgenommen)
        w["punkte"] *= 0.85
    return w


def aus_muster(mu, skala):
    """die Melodie-Spur eines Musters → (Noten mit Stufen, Länge)"""
    import melodie
    L5 = (mu.get("tlen") or [0] * 8)[5] or mu["len"]
    noten = []
    for k, s in enumerate(mu["spuren"][5][:L5]):
        if s:
            st, c = melodie._stufe_von(int(s[1]), skala)
            if len(melodie.SKALEN.get(skala) or melodie.MOLL) != 7 and c == 0:
                # Leitern mit fünf Tönen: mehrere Stufen klingen gleich – es zählt die, als die der Ton gemeint sein kann (Akkordton zuerst)
                gleich = [i for i in range(st - 2, st + 3) if melodie.halbton(i, 0, skala) == int(s[1])]
                st = next((i for i in gleich if i % 7 in AKKORD), st)
            noten.append({"p": k, "d": max(1, int(s[2])), "s": st, "c": c})
    if noten:                                          # (die Oktavlage zählt nicht: auf den tiefsten Grundton bezogen)
        o = min(n["s"] for n in noten) // 7 * 7
        for n in noten:
            n["s"] -= o
    return noten, L5


def messen(p):
    """Eingängigkeit eines gewürfelten Projekts: der Hook des vollen Teils (Variation 3) und seine Wiederkehr im Lied"""
    import melodie
    skala = p.get("skala") or "Moll"
    art = (p.get("melodie") or {}).get("art")
    noten, L5 = aus_muster(p["muster"][2], skala)
    if len(noten) < 2:                                 # (kein Hook im vollen Teil: die dichteste Melodie des Lieds)
        for mu in sorted(p["muster"][:13], key=lambda m: -sum(1 for s in m["spuren"][5] if s)):
            noten, L5 = aus_muster(mu, skala)
            break
    w = werte(noten, L5, art)
    try:
        wk = melodie.messen(p).get("hook")
    except Exception:
        wk = None
    w["wiederkehr"] = wk
    w["lied"] = w["punkte"] if wk is None else 0.85 * w["punkte"] + 0.15 * wk
    return w


def _jac_liste(a, b):
    sa, sb = set(a or ()), set(b or ())
    if not sa and not sb:
        return 0.0
    return 1.0 - len(sa & sb) / float(len(sa | sb))


def _folge_abstand(a, b):
    a, b = str(a or ""), str(b or "")
    if not a and not b:
        return 0.0
    n = min(len(a), len(b))
    gleich = sum(1 for i in range(n) if a[i] == b[i])
    return 1.0 - gleich / float(max(len(a), len(b)) or 1)


def abstand(m, alt):
    """Abstand zweier Hook-Merkzettel (gedaechtnis.eintrag / melodie._hook_merkmal) – 0 gleich … 1 völlig verschieden."""
    teile = [
        _jac_liste(m.get("onsets"), alt.get("onsets")),                       # Motiv-Rhythmus
        _folge_abstand(m.get("kontur"), alt.get("kontur")),                   # Tonhöhen-Kontur
        0.0 if m.get("motiv") == alt.get("motiv") else 1.0,
        0.0 if m.get("lead") == alt.get("lead") else 1.0,
        0.0 if int(m.get("lage") or 0) == int(alt.get("lage") or 0) else 1.0,
        0.0 if m.get("anfang") == alt.get("anfang") else 1.0,
    ]
    return sum(teile) / float(len(teile))


def waehlen(kandidaten, saat_text, merkmale=None, gedaechtnis=None):
    """[(Noten, Länge, Lead-Art, …)] → Index des Kandidaten, der genommen wird.

    Bis 1.58 gewann schlicht der mit den meisten Punkten (aus fünf Kandidaten). Gemessen (werkzeug/vielfalt.py) kostet das
    Vielfalt: mit zwölf Kandidaten und reinem Maximum sank die Zahl verschiedener Motive in 40 Dark-Psy-Würfen von 16 auf 11
    und die der Hook-Rhythmen von 36 auf 28 – wer eine einzige Kennzahl maximiert, landet immer bei derselben Gestalt.

    Ab 1.59 gilt darum **Mindest-Güte statt Maximum**: Alle Kandidaten ab MINDEST und höchstens ABSTAND_ZUM_BESTEN unter dem
    besten kommen in die engere Wahl (mindestens drei, damit immer etwas zu wählen bleibt). Aus dieser Wahl gewinnt der, der
    sich vom **Gedächtnis der letzten Würfe** dieses Stils am stärksten unterscheidet (gedaechtnis.py); ohne Gedächtnis der,
    der sich von den übrigen Kandidaten am stärksten unterscheidet. Alles fest je Saat – gleiche Saat und gleiches Gedächtnis
    geben denselben Track."""
    r = _random.Random(saat_text + "/ohrwurm")
    alle_w = [werte(k[0], k[1], k[2]) for k in kandidaten]
    punkte = [w["punkte"] + r.uniform(0.0, 0.04) for w in alle_w]
    if not punkte:
        return 0
    best = max(punkte)
    eng = [i for i, x in enumerate(punkte) if x >= max(MINDEST, best - ABSTAND_ZUM_BESTEN)]
    # Wiedererkennung ist nicht verhandelbar: ein Haken, dessen Rhythmus nicht wiederkehrt und dessen Kopf nicht zurückkommt,
    # ist kein Haken – egal wie verschieden er von den letzten Würfen ist (sonst verfehlen die sparsamen Stile die Pflicht
    # „die Melodie ist ein Motiv“).
    fest = [i for i in eng if alle_w[i]["rhythmus"] >= RHYTHMUS_MINDEST and alle_w[i]["kopf"] >= KOPF_MINDEST]
    if len(fest) >= 2:
        eng = fest
    if len(eng) < 3:                                       # zu streng: die drei besten
        eng = sorted(range(len(punkte)), key=lambda i: -punkte[i])[:min(3, len(punkte))]
    if not merkmale or len(merkmale) != len(kandidaten):
        return max(eng, key=lambda i: (punkte[i], -i))
    alt = list(gedaechtnis or ())

    def weite(i):
        if alt:                                            # Abstand zu den letzten Würfen – die jüngsten zählen am meisten
            n = len(alt)
            gew = [0.5 + 0.5 * (j + 1) / n for j in range(n)]
            return sum(g * abstand(merkmale[i], a) for g, a in zip(gew, alt)) / sum(gew)
        andere = [j for j in eng if j != i]
        return (sum(abstand(merkmale[i], merkmale[j]) for j in andere) / len(andere)) if andere else 0.0
    # Der Abstand entscheidet, die Punkte wiegen mit – ein deutlich besserer Hook gewinnt trotzdem
    return max(eng, key=lambda i: (round(0.75 * weite(i) + 0.25 * punkte[i], 4), -i))


# ---------------------------------------------------------------------------------------------------------
# Lange Bögen (ab 1.44): dieselbe Messung auf den ganzen Bogen (8 oder 16 Takte) erweitert
#   handwerk   die acht Werte oben, je Phrase (vier Takte) gemessen und gemittelt – ein Bogen aus guten Phrasen
#   hook       Wiederkehr: in wie vielen Phrasen der Hook (die Phrase der Spielmethode „Kurz“) zu erkennen ist – am Rhythmus, an
#              seinem Kopf (auch als Sequenz) oder als ausgedünnte Fassung
#   gipfel     ein einziger höchster Ton, bei etwa zwei Dritteln
#   periode    die Mitte endet offen, das Ende schließt auf dem Grundton (ruhige Teile: bleibt offen)
#   atem       zwischen den Phrasen ist Luft
#   verlauf    die Phrasen sind nicht alle gleich (und nicht alle verschieden): Entwicklung
# ---------------------------------------------------------------------------------------------------------
GEWICHT_BOGEN = {"handwerk": 0.30, "hook": 0.22, "gipfel": 0.16, "periode": 0.12, "atem": 0.10, "verlauf": 0.10}


def _erkennbar(ph, hook):
    """Wie gut ist der Hook in dieser Phrase zu erkennen (0 … 1)? Rhythmus, Kopf (auch versetzt in der Höhe), ausgedünnte Fassung."""
    if len(ph) < 2 or len(hook) < 2:
        return 0.0
    a, b = {n["p"] for n in ph}, {n["p"] for n in hook}
    rj = _jaccard(a, b)
    teil = 0.85 * len(a & b) / len(a)
    k = min(3, len(hook) - 1)
    zelle = [(hook[i + 1]["p"] - hook[i]["p"], hook[i + 1]["s"] - hook[i]["s"]) for i in range(k)]
    kopf = 0.0
    for j in range(0, len(ph) - k):
        z2 = [(ph[j + i + 1]["p"] - ph[j + i]["p"], ph[j + i + 1]["s"] - ph[j + i]["s"]) for i in range(k)]
        if z2 == zelle:
            kopf = 1.0
            break
        if [x for x, _ in z2] == [x for x, _ in zelle]:
            kopf = max(kopf, 0.7)
    return max(rj, teil, kopf)


def bogen_werte(noten, laenge, art=None, hook=None, rolle="drop"):
    """Bogen [{p, d, s, c}] über laenge Schritte (128 oder 256) → handwerk, hook, gipfel, periode, atem, verlauf, punkte (je 0 … 1).
    hook: die Phrase, aus der er gebaut ist (ohne: seine erste Phrase) · rolle: „drop“ (schließt) oder ein ruhiger Teil (bleibt offen)."""
    K = max(1, laenge // 64)
    noten = sorted((n for n in noten if 0 <= n["p"] < laenge), key=lambda n: n["p"])
    phrasen = [[dict(n, p=n["p"] - 64 * k) for n in noten if 64 * k <= n["p"] < 64 * (k + 1)] for k in range(K)]
    leer = {k: 0.0 for k in GEWICHT_BOGEN}
    leer["punkte"] = 0.0
    if len(noten) < 3:
        return leer
    hook = sorted(hook, key=lambda n: n["p"]) if hook else phrasen[0]
    luecke = SOLL[klasse(art)][2]
    voll_ = [ph for ph in phrasen if len(ph) >= 2]
    handwerk = (sum(werte(ph, 64, art)["punkte"] for ph in voll_) / len(voll_)) if voll_ else 0.0
    erk = [_erkennbar(ph, hook) for ph in phrasen]
    hook_w = sum(min(1.0, e / 0.6) for e in erk) / K
    # Höhepunkt (die Töne zählen, wie sie klingen – die Leiter kennt der Aufrufer; hier genügt die Stufe mit chromatischem Rest)
    hoch = max(n["s"] * 2 + (1 if n.get("c") else 0) for n in noten)
    spitzen = [n for n in noten if n["s"] * 2 + (1 if n.get("c") else 0) == hoch]
    einmal = 1.0 if len(spitzen) == 1 else (0.5 if len(spitzen) == 2 else 0.2)
    lage = _im_band(spitzen[0]["p"] / float(laenge), 0.42, 0.88, 0.3)
    gipfel = 0.6 * einmal + 0.4 * lage
    # Periode
    mitte = [n for n in noten if n["p"] < laenge // 2]
    offen = 1.0 if (mitte and (mitte[-1]["s"] % 7 != 0 or mitte[-1].get("c"))) else 0.4
    letzt = noten[-1]
    heim = (not letzt.get("c")) and letzt["s"] % 7 == 0
    if rolle == "drop":
        schluss = 1.0 if heim else (0.6 if letzt["s"] % 7 == 2 else 0.25)
    else:
        schluss = 1.0 if not heim else 0.5
    periode = 0.45 * offen + 0.55 * schluss
    # Atem zwischen den Phrasen
    frei = 0
    for ph in phrasen:
        ende = max((min(64, n["p"] + max(1, int(n["d"]))) for n in ph), default=0)
        frei += (64 - ende) >= max(1, min(luecke, 4))
    atem = frei / float(K)
    # Verlauf: verschiedene Phrasen
    bilder = {tuple((n["p"], n["s"], n.get("c", 0)) for n in ph) for ph in phrasen}
    v = len(bilder) / float(K)
    verlauf = (1.0 if len(bilder) == 2 else 0.2) if K == 2 else (1.0 if 0.7 <= v else (0.6 if v >= 0.5 else 0.2))
    w = dict(handwerk=handwerk, hook=hook_w, gipfel=gipfel, periode=periode, atem=atem, verlauf=verlauf)
    w["punkte"] = sum(GEWICHT_BOGEN[k] * w[k] for k in GEWICHT_BOGEN)
    w["wiederkehr"] = sum(1 for e in erk if e >= 0.5) / float(K)
    return w


def messen_bogen(p):
    """Eingängigkeit der Bögen eines Projekts (Spielmethode „Bögen“): der Bogen des vollen Teils (Variation 3) und – über alle
    Variationen mit Bogen – wie oft der Hook je Phrase wiederkehrt. → dict oder None (kein Bogen)"""
    import bogen
    import modell
    b = (p.get("bogen") or {}).get("muster") or {}
    art = (p.get("melodie") or {}).get("art")
    skala = p.get("skala") or "Moll"
    alle, haupt = [], None
    for m in sorted(b, key=int):
        mu = p["muster"][int(m)]
        if b[m].get("zu") != modell.melodie_pruefzahl(mu):
            continue
        noten, n = bogen.noten_von(p, int(m), "bogen")
        hook = bogen.phrase_lesen(mu, skala)
        w = bogen_werte(noten, n, art, hook, bogen.KLASSE.get(int(m), "groove"))
        w["takte"] = n // 16
        alle.append(w)
        if int(m) == 2:
            haupt = w
    if not alle:
        return None
    haupt = dict(haupt or alle[0])
    haupt["wiederkehr_alle"] = sum(w["wiederkehr"] for w in alle) / len(alle)
    haupt["boegen"] = len(alle)
    return haupt


# ---------------------------------------------------------------------------------------------------------
# Haken: neue Motive mit eigenem Rhythmus (ab 1.40) – alle für die Tekk-Maschine geschrieben, keine Melodie eines geschützten Songs.
# Anders als die älteren Motive (meist gleichmäßige Achtel über den Dreiklang) trägt hier der Rhythmus die Erkennung: lang–kurz,
# Vorgriff, Lücke, Tonwiederholung; meist zwei Takte (Frage und Antwort), ein Höhepunkt. Schreibweise wie in melodie.py.
# Über dem rollenden Psy-Bass liegen die Töne auf dem Achtel-Raster (dazwischen spielt der Bass).
# ---------------------------------------------------------------------------------------------------------
HAKEN = {
    "psy": [
        ("Fragezeichen", "hook", "5 . 5 . | . . 8 . | . . 7 . | 5 . . . | 5 . 5 . | . . 8 . | . . 10 . | 8 . . ."),
        ("Sprungbrett", "hook", "1 . . . | 1 . 5 . | . . 5 . | 3 . . . | 1 . . . | 1 . 5 . | . . 8 . | 5 . 3 ."),
        ("Dreiklang-Ruf", "hook", "8 . . . | . . 5 . | 8 . . . | . . 3 . | 8 . . . | . . 5 . | 3 . 2 . | 1 . . ."),
        ("Wippe", "hook", "3 . 3 . | 5 . . . | . . 3 . | 1 . . . | 3 . 3 . | 5 . . . | . . 8 . | 5 . . ."),
        ("Kette", "riff", "1 . 1 . | 3 . 1 . | . . 1 . | 5 . 3 ."),
        ("Federball", "riff", "1 . 8 . | . . 1 . | 8 . 7 . | 5 . 3 ."),
        ("Nachhall", "riff", "5 . 3 1 | . . . . | 5 . 3 1 | . . 7 8"),
        ("Stolperstein", "riff", "1 . . . | 1 . 3 . | . . 1 . | 5 . . . | 1 . . . | 1 . 3 . | . . 8 . | 5 . 3 ."),
        ("Leuchtturm", "lang", "5 - - - | - - 8 - | - - 7 - | 5 - - - | 5 - - - | - - 3 - | - - - - | 1 - - -"),
        ("Steigflug", "lang", "1 - - - | - - 3 - | - - - - | 5 - - - | 8 - - - | - - 7 - | 5 - - - | - - - -"),
    ],
    "dark": [
        ("Morsezeichen", "stab", "1 . . . | 1 . 1 . | . . . . | . . 2 1"),
        ("Klopfer", "stab", "1 . 1 . | . . 1 . | 5 . . . | . . 5b 5"),
        ("Hinkebein", "stab", "1 . 1 . | . . 3 . | . . 1 . | . . . . | 1 . 1 . | . . 3 . | . . 5 . | 3 . 2 ."),
        ("Sog", "chrom", "8 . 7 7b | 5 . . . | . . . . | 8 . 5 ."),
        ("Krähe", "chrom", "5 . . . | 5 . 4# 5 | . . . . | 3 . 1 ."),
        ("Unruhe", "lang", "1 - - - | - - - - | 3 - - - | - - 2 - | 1 - - - | - - - - | 5 - - - | - - 5b~ 5"),
        ("Schattenlauf", "riff", ". . 1 . | 3 . 1 . | . . 1 . | 5 . 3 ."),
    ],
    "core": [
        ("Heimweh", "lang", "3 - - - | - - 5 - | - - - - | 8 - - - | 8 - - - | - - 7 - | 5 - - - | 3 - - -"),
        ("Sternenwache", "lang", "8 - - - | - - - - | 5 - 8 - | - - - - | 10 - - - | - - 8 - | 5 - - - | - - - -"),
        ("Nachtmarsch", "hook", "1 - - - | 1 - 3 - | 5 - - - | 3 - - - | 1 - - - | 1 - 3 - | 5 - - - | 8 - - -"),
        ("Wiederkehr", "lang", "5 - - - | - - - - | 5 - 6 - | 5 - - - | 3 - - - | - - - - | 3 - 2 - | 1 - - -"),
        ("Zwei Schwestern", "hook", "5 - - - | 3 - 5 - | - - - - | 8 - - - | 5 - - - | 3 - 5 - | - - - - | 1 - - -"),
    ],
    "hitech": [
        ("Specht", "zwitscher", "8 . 8 . | . . 8 . | 12 . . . | . . . . | 8 . 8 . | . . 8 . | 5 . . . | . . 10 ."),
        ("Echo-Piep", "zwitscher", "12 . . . | 12 . . . | . . 10 8 | . . . ."),
        ("Kuckuck", "zwitscher", "10 . 8 . | . . . . | 10 . 8 . | . . 5 ."),
        ("Robotergruß", "zwitscher", "8 8 . 8 | . . 10 . | 8 . . . | . . . ."),
        ("Grille", "zwitscher", ". . 8 . | 8 . 10 . | . . 8 . | 5 . . ."),
    ],
    "techno": [
        ("Tresillo", "hypno", "1 . . 1 | . . 1 . | 1 . . 1 | . . 3 ."),
        ("Anklopfen", "hypno", "1 . . . | . . 1 1 | . . 3 . | . . . ."),
        ("Nachtschicht", "hypno", "5 . . 5 | . . 3 . | . . . . | 1 . . ."),
        ("Zahnrad", "hypno", "1 . 1 . | . 3 . . | 1 . 1 . | . 5 . ."),
        ("Fließband", "hypno", "1 . . 1 | . . 3 . | . 1 . . | 5 . 3 ."),
        ("Signal", "hook", "8 . . 5 | . . 8 . | . . 7 . | 5 . . ."),
    ],
    "acid": [
        ("Zange", "riff", "1! . . 1 | . . 8~ . | 1! . . 1 | . 3~ 1 ."),
        ("Blubber", "riff", "1! 1 . 3~ | . 1 . . | 5! 3~ . 1 | . . 0~ 1"),
        ("Schraube", "riff", "1! . 3 . | 1! . 5~ . | 1! . 3 . | 8~ 7 5 ."),
        ("Kaugummi", "riff", "8! . . 7~ | . . 5 . | 3! . . 1 | . . 1 ."),
        ("Zwickmühle", "riff", "1! . . 1 | . . 3~ . | 5! . . 3 | . . 1 . | 1! . . 1 | . . 3~ . | 8! . 7~ 5 | . 3 . ."),
    ],
    "tekk": [
        ("Kirmes", "hook", "5 . 5 . | 8 . . 5 | . . 3 . | 5 . . . | 5 . 5 . | 8 . . 5 | . . 3 . | 1 . . ."),
        ("Mitsing", "hook", "3 . 3 . | 3 . 5 . | . . 3 . | 1 . . . | 3 . 3 . | 3 . 5 . | . . 8 . | 5 . 3 ."),
        ("Wecker", "hook", "8 . . 8 | . . 8 . | 5 . . 5 | . . 5 . | 3 . . 3 | . . 3 . | 5 . 3 . | 1 . . ."),
        ("Hopser", "hook", "1 . 3 . | 5 . . 5 | . . 5 . | 3 . 1 ."),
        ("Schlachtruf", "hook", "1 . 1 . | . . 1 3 | . . 1 . | . . . . | 1 . 1 . | . . 1 3 | . . 5 . | . . . ."),
        ("Tröte", "hupe", ". . 5 - | . . 5 - | . . 8 - | 5 . . ."),
        ("Feierabend", "hupe", ". . 1 - | . . 1 . | 3 . . . | . . 5 -"),
    ],
    "ambient": [
        ("Zugvögel", "lang", "5 - - - | - - 3 - | - - - - | 5 - - - | 8 - - - | - - 7 - | 5 - - - | - - - -"),
        ("Heimkehr", "lang", "1 - - - | - - - - | 3 - 5 - | - - - - | 8 - - - | - - - - | 5 - 3 - | - - - -"),
        ("Federleicht", "hook", "3 - - - | 5 - 3 - | - - 1 - | - - - - | 3 - - - | 5 - 3 - | - - 8 - | - - - -"),
        ("Kreise im Wasser", "hook", "5 - 3 - | - - 5 - | - - - - | . . . . | 5 - 3 - | - - 1 - | - - - - | . . . ."),
        ("Tautropfen", "glocke", "8 . . . | . . 5 . | 8 . . . | . . . . | 10 . . . | . . 8 . | 5 . . . | . . . ."),
        ("Windspiel", "glocke", ". . 5 . | 8 . . . | . . 5 . | 3 . . . | . . 5 . | 8 . . . | . . 10 . | 8 . . ."),
        ("Leuchtkäfer", "glocke", "5 . . 8 | . . . . | 5 . . 3 | . . . . | 5 . . 8 | . . . . | 10 . 8 . | 5 . . ."),
    ],
    "dub": [
        ("Kingston-Gruß", "hook", "5 . 5 . | . . 3 - | 5 - - - | . . . . | . . . . | . . . . | . . 3 - | 1 - - -"),
        ("Schaukel", "hook", "3 - 5 - | . . 3 - | 1 - - - | . . . . | . . . . | . . . . | . . . . | . . . ."),
        ("Hafenlicht", "hook", "8 - - 7 | - - 5 - | - - 3 - | 5 - - - | . . . . | . . . . | . . . . | . . . ."),
        ("Abendruf", "lang", "1 - - - | - - 3 - | 5 - - - | - - - - | . . . . | . . 5 - | 3 - - - | . . . ."),
        ("Zwei Schritte", "hook", "1 . 1 . | . . 3 - | . . . . | . . . . | 1 . 1 . | . . 5 - | 3 - - - | . . . ."),
    ],
    "welle": [
        ("Lichterkette", "hook", "5 - 5 - | 8 - - 7 | - - 5 - | 3 - - - | 5 - 5 - | 8 - - 7 | - - 5 - | 8 - - -"),
        ("Polaroid", "hook", "3 - - 3 | - - 5 - | 3 - - 1 | - - - - | 3 - - 3 | - - 5 - | 8 - - - | 5 - - -"),
        ("Pulsar", "arp", "1 . 5 . | 8 . . 5 | . . 8 . | 5 . 3 ."),
        ("Mitternacht", "lang", "5 - - - | - - 3 - | - - - - | 1 - - - | 5 - - - | - - 8 - | - - 7 - | 5 - - -"),
    ],
    "hiphop": [
        ("Kopfnicker", "hook", "5 . . 5 | . . 3 . | . . . . | 1 . 3 . | 5 . . 5 | . . 3 . | . . . . | 1 . . ."),
        ("Plattenkiste", "hook", "1 . 3 . | . 5 . . | 3 . . . | . . . ."),
        ("Eiszapfen", "glocke", "8 . . 5 | . . 8 . | . . 5 . | 3 . . ."),
        ("Münzschacht", "arp", "1 3 5 . | 8 . 5 . | 1 3 5 . | 8 7 5 ."),
        ("Wackelkontakt", "riff", "1 . 1 . | . 8 . 1 | . . 5 . | . 3 . ."),
    ],
}
