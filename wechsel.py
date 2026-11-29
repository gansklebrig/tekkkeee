# -*- coding: utf-8 -*-
"""Würfeln bei laufender Musik: statt hart umzuschalten, wandert die Musik in ein paar Takten vom alten Track in den
neuen – jedes Mal auf eine andere Art (Schicht für Schicht, Filterfahrt, Break und Einschlag, Ausdünnen und neu
aufbauen, Echo-Wolke, harter Schnitt auf die Eins). Das Tempo gleitet dabei mit.

Die Oberfläche kennt ab dem Wurf nur noch den neuen Track; an die Ton-Maschine geht er hier in Etappen, immer kurz
vor einer Eins. Wer mittendrin noch einmal würfelt oder etwas lädt, bekommt sofort alles (alles_senden bricht ab)."""
import random

import modell as M

# Die weichen Übergänge (Standard): kein Klang wird bei voller Lautstärke ausgetauscht. Jede Schicht wird erst leiser,
# wechselt im Leisen und kommt dann wieder – die Kick setzt einen Takt aus und kommt auf die Eins neu. Welcher gewählt
# wird, hängt davon ab, wie weit alter und neuer Track auseinanderliegen (Tempo, Stil).
WEICH = ["morph", "staffel", "fluss", "wurzel", "dub", "nebel"]
# Die alten, harten (weiter wählbar unter „Übergang beim Würfeln“): alles wechselt auf einen Schlag.
HART = ["schicht", "filter", "break", "duenn", "echo", "schnitt", "treppe", "bremse", "trommeln", "melodie", "leiter"]
ARTEN = WEICH + HART
NAMEN = {"morph": "Morphen – Spur für Spur, jedes Mal in anderer Reihenfolge", "staffel": "Staffel – von oben nach unten oder umgekehrt, Spur für Spur",
         "fluss": "fließend – Schicht für Schicht, leise getauscht", "wurzel": "von unten – erst Kick und Bass, dann der Rest",
         "dub": "Echo-Brücke – alles verhallt, der neue Track taucht auf", "nebel": "durch den Nebel – nur Flächen, dann baut sich der neue auf",
         "schicht": "hart: Schicht für Schicht", "filter": "hart: Filterfahrt", "break": "hart: Break und Einschlag", "duenn": "hart: ausdünnen und neu aufbauen",
         "echo": "hart: Echo-Wolke", "schnitt": "hart: Schnitt auf die Eins", "treppe": "hart: Stotter-Treppe", "bremse": "hart: Bandbremse",
         "trommeln": "hart: Trommel-Brücke", "melodie": "hart: Melodie-Brücke", "leiter": "hart: Tonleiter hinauf"}
TOPS, TONAL, BODEN = [2, 3, 7], [4, 5, 6], [0, 1]
_r = random.Random()


def _spuren_senden(app, spuren, m_jetzt, leise=False):
    """Klang und Schritte dieser Spuren auf den neuen Track umstellen – das gerade spielende Muster zuerst.
    leise: die Spur kommt mit Lautstärke null an (eine Rampe holt sie danach herauf)."""
    p, t_ = app.projekt, app.ton
    for t in spuren:
        for b in M.befehle_spur(p, t):
            if leise and b["k"] == M.PI["vol"]:
                b = dict(b, v=0.0)
            t_.cmd(**b)
        app.eigen_laden(t)
    for m in [m_jetzt] + [x for x in range(M.NPAT) if x != m_jetzt]:
        mu = p["muster"][m]
        for t in spuren:
            t_.cmd(c="tlen", m=m, t=t, v=int(mu["tlen"][t]))
            t_.cmd(c="schritte", m=m, t=t, d=M.muster_bytes(mu, t).hex())


def _global_senden(app, ohne=()):
    """Tonart, Akkorde, Tempo, Effekt-Grundwerte, Musterlängen und aufgezeichnete Regler des neuen Tracks."""
    p, t_ = app.projekt, app.ton
    for b in M.befehle_global(p):
        if b.get("k") not in ohne:
            t_.cmd(**b)
    for m in range(M.NPAT):
        for b in M.befehle_auto(p, m):
            t_.cmd(**b)
        t_.cmd(c="len", m=m, v=int(p["muster"][m]["len"]))


def abstand(alt, neu):
    """Wie weit liegen die beiden Tracks auseinander? → (Ziel-Tempo für das Gleiten, Abstand als ln-Verhältnis, doppelt/halb?)
    Liegt das neue Tempo nahe am Doppelten oder Halben, gleitet das alte dorthin (z. B. 80 → 85 statt 80 → 170): der Schlag
    bleibt derselbe, er wird am Ende nur doppelt oder halb so schnell gezählt."""
    import math
    ba, bn = float(alt["g"]["bpm"]), float(neu["g"]["bpm"])
    ziel = min((bn, bn / 2.0, bn * 2.0), key=lambda x: abs(math.log(x / ba)))
    return ziel, abs(math.log(ziel / ba)), ziel != bn


def _gemuet(projekt):
    """Wie ein Stil ankommt: ruhig (lange Blenden, kein Einschlag) oder zupackend (Kick-Pause mit Aufbau, Einschlag auf die Eins)."""
    try:
        import generator
        d = generator.STILE.get(projekt.get("stil"), {})
    except Exception:
        d = {}
    ruhig = bool(d.get("ruhig") or d.get("welle") or projekt.get("stil") == "Ambient-Techno")
    return {"ruhig": ruhig, "psy": d.get("psy", 0), "dub": d.get("ruhig") == 2}


def waehlen(alt, neu):
    """Der passende weiche Übergang für dieses Paar."""
    _, weit, _ = abstand(alt, neu)
    ga, gn = _gemuet(alt), _gemuet(neu)
    if weit > 0.30:                                             # Tempo zu weit auseinander: nur über eine Brücke ohne Rhythmus
        return "nebel" if _r.random() < 0.75 else "dub"
    if weit > 0.09:                                             # das Tempo braucht ein paar Takte: Spur für Spur, während es gleitet
        return _r.choice(["morph", "morph", "staffel", "fluss", "nebel"])
    if gn["dub"] or ga["dub"]:
        return _r.choice(["dub", "morph", "morph", "staffel", "fluss"])
    if ga["ruhig"] != gn["ruhig"]:                              # von ruhig nach hart oder umgekehrt
        return _r.choice(["morph", "morph", "staffel", "nebel", "fluss", "dub"])
    return _r.choice(["morph", "morph", "morph", "morph", "staffel", "staffel", "fluss", "fluss", "wurzel", "dub", "nebel"])


def _weich(app, w, alt, neu, art, s0):
    """Plan für einen weichen Übergang. Zeit in Takten ab jetzt; Grenze k = die k-te Eins."""
    import math
    plan, rampen = w["plan"], w["rampen"]
    ziel_bpm, weit, doppelt = abstand(alt, neu)
    gn = _gemuet(neu)
    ruhig = gn["ruhig"]
    ab = 1 if s0 >= 6 else 0                                    # zu wenig Takt übrig für eine saubere Blende: einen Takt später beginnen
    jetzt = 0.0 if ab else (s0 + 1) / 16.0
    u = 2 if ruhig else 1                                       # Länge einer Blende in Takten
    va = [float(alt["spuren"][t]["p"].get("vol", 0.8)) for t in range(M.NT)]
    vn = [float(neu["spuren"][t]["p"].get("vol", 0.8)) for t in range(M.NT)]
    extern = app.e["clock"] == "extern"
    # festgehaltene Spuren, die im neuen Track genau dieselben sind, bleiben einfach stehen: nicht leiser fahren, nicht tauschen
    bleibt = {t for t in neu.get("fest", []) if 0 <= t < M.NT and alt["spuren"][t]["p"] == neu["spuren"][t]["p"]
              and alt["spuren"][t].get("eigen") == neu["spuren"][t].get("eigen")
              and all(alt["muster"][i]["spuren"][t] == neu["muster"][i]["spuren"][t] for i in range(M.NPAT))}
    if alt.get("grundton") != neu.get("grundton") or alt.get("skala") != neu.get("skala"):
        bleibt -= {4, 5, 6}                                     # ändert sich die Tonart, müssen tonale Spuren trotzdem im Leisen mitwechseln

    def cmd_p(t, key, v):
        return lambda: app.ton.cmd(c="p", t=t, k=M.PI[key], v=float(v))

    def g(k, v):
        return lambda: app.ton.cmd(c="g", k=k, v=float(v))

    def aus(spuren, von, bis):
        for t in [t for t in spuren if t not in bleibt]:
            rampen.append((("p", t, "vol"), va[t], 0.0, max(jetzt, ab + von), ab + bis))

    def ein(spuren, von, bis):
        for t in [t for t in spuren if t not in bleibt]:
            rampen.append((("p", t, "vol"), 0.0, vn[t], ab + von, ab + bis))

    def tausch(spuren, grenze, leise=True):
        spuren = [t for t in spuren if t not in bleibt]
        plan.append((ab + grenze, lambda: _spuren_senden(app, spuren, w["m"], leise)))

    def glob(grenze, mit_tempo=False):
        plan.append((ab + grenze, lambda: _global_senden(app, ohne=() if mit_tempo else ("bpm",))))

    def stumm(spuren, grenze, an):
        for t in [t for t in spuren if t not in bleibt]:
            plan.append((ab + grenze, cmd_p(t, "mute", 1 if an else float(neu["spuren"][t]["p"].get("mute", 0)))))

    def hallfahne(spuren, grenze, echo=0.55, hall=0.5):
        """die alten Klänge bekommen Echo und Hall mit – ihre Fahne trägt über den Tausch"""
        for t in [t for t in spuren if t not in bleibt]:
            plan.append((ab + grenze, cmd_p(t, "dly", max(echo, float(alt["spuren"][t]["p"].get("dly", 0))))))
            plan.append((ab + grenze, cmd_p(t, "rev", max(hall, float(alt["spuren"][t]["p"].get("rev", 0))))))

    def schlag(grenze):
        if not ruhig:
            plan.append((ab + grenze, lambda: app.ton.cmd(c="trig", t=7, n=0, v=112)))

    tempo_takte = 0 if extern else int(math.ceil(weit / 0.045))  # höchstens rund 4,5 % Tempo je Takt – das hört man nicht als Ruck

    if art == "wurzel" and tempo_takte > 2:
        art = w["art"] = "fluss"
    if art in ("morph", "staffel"):
        # Morphen: jede Spur wechselt für sich, zu ihrem eigenen Zeitpunkt – dazwischen spielen alte und neue Spuren miteinander.
        # Reihenfolge, Abstand und die Art, wie eine Spur geht und kommt (Blende · Filter fährt zu und wieder auf · Echo-Fahne),
        # werden jedes Mal neu gewürfelt. Die Kick wechselt auf einer Eins: kurz weg, dann die neue mit Einschlag.
        tonart_neu = alt.get("grundton") != neu.get("grundton") or alt.get("skala") != neu.get("skala")
        ca = [float(alt["spuren"][t]["p"].get("cut", 1.0)) for t in range(M.NT)]
        cn = [float(neu["spuren"][t]["p"].get("cut", 1.0)) for t in range(M.NT)]
        if tonart_neu:                                          # neue Tonart: Bass, Melodie und Fläche müssen im selben Moment wechseln
            tonal = [[4, 5, 6]]
        else:
            tonal = _r.choice([[[4], [5], [6]], [[4], [5, 6]], [[4, 5], [6]]])
        tops = _r.choice([[[2], [3], [7]], [[2, 3], [7]], [[2], [3, 7]], [[7], [2, 3]]])
        gruppen = [[1]] + tops + tonal
        if art == "staffel":                                    # geordnet: von oben nach unten (Becken → Melodien → Bass) oder umgekehrt
            gruppen.sort(key=lambda g_: -max(g_))
            gruppen = [g_ for g_ in gruppen if 4 not in g_ and g_ != [1]] + [g_ for g_ in gruppen if 4 in g_] + [[1]]
            if _r.random() < 0.5:
                gruppen.reverse()
        else:
            _r.shuffle(gruppen)
        kick_an = _r.randint(1, len(gruppen)) if art == "morph" else _r.choice([0, len(gruppen)])
        if art == "morph" and _r.random() < 0.7:
            kick_an = max(kick_an, len(gruppen) // 2)           # meist bleibt die alte Kick erst einmal als Halt stehen
        gruppen.insert(min(kick_an, len(gruppen)), [0])
        schritt_w = 2 if (ruhig and _r.random() < 0.6) else 1   # Takte zwischen zwei Wechseln
        # das Tempo braucht seine Zeit: reicht die Folge dafür nicht, liegen die Wechsel weiter auseinander
        while len(gruppen) * schritt_w + 1 < tempo_takte and schritt_w < 3:
            schritt_w += 1

        def weg(spuren, von, grenze):
            """leiser werden – und schon ein Sechzehntel vor der Eins ganz still sein: genau dann wird getauscht"""
            aus(spuren, min(von, grenze - 0.25), grenze - 0.0625)

        k = 1                                                   # Grenze (Eins), auf der die nächste Gruppe wechselt
        glob_da = False
        for gr in gruppen:
            if gr == [0]:
                if ruhig:
                    weg([0], k - 1, k)
                    tausch([0], k)
                    ein([0], k, k + 1)
                else:                                           # die letzte Viertel-Zählzeit ohne Kick, dann die neue auf die Eins
                    weg([0], k - 0.3, k)
                    if _r.random() < 0.5:
                        plan.append((ab + k - 1, g("build", 1)))
                        plan.append((ab + k, g("build", 0)))
                    tausch([0], k, leise=False)
                    schlag(k)
            else:
                weise = _r.choice(["blende", "blende", "filter", "filter", "fahne"]) if gr != [1] else _r.choice(["blende", "fahne"])
                lang = _r.choice([0.5, 0.75, 1.0]) * (1.5 if ruhig else 1.0)
                if weise == "fahne":
                    hallfahne(gr, max(0, k - 1), echo=_r.choice([0.5, 0.65]), hall=_r.choice([0.35, 0.6]))
                    weg(gr, k - min(lang, 0.5), k)
                elif weise == "filter":                         # der Filter der Spur fährt zu, erst ganz am Ende wird sie leise
                    for t in [t for t in gr if t not in bleibt]:
                        rampen.append((("p", t, "cut"), ca[t], ca[t] * 0.12, max(jetzt, ab + k - 1.0), ab + k - 0.05))
                    weg(gr, k - 0.35, k)
                else:
                    weg(gr, k - lang, k)
                tausch(gr, k)
                if 4 in gr or (tonart_neu and not glob_da and any(t in TONAL for t in gr)):
                    glob(k)
                    glob_da = True
                if weise == "filter":                           # … und die neue Spur kommt dumpf herein und öffnet sich
                    for t in [t for t in gr if t not in bleibt]:
                        rampen.append((("p", t, "cut"), cn[t] * 0.15, cn[t], ab + k + 0.02, ab + k + 1.0))
                    ein(gr, k, k + 0.35)
                else:
                    ein([t for t in gr if t == 4], k, k + 0.4)  # der Bass ist schnell wieder da
                    ein([t for t in gr if t != 4], k, k + lang + _r.choice([0, 0.25, 0.5]))
            k += schritt_w if _r.random() < 0.8 else max(1, schritt_w - 1 + _r.choice([0, 2]))
        if not glob_da:
            glob(k - 1)
        ende = k
        w["bpm_bis"] = ab + max(1, min(k - 1, max(tempo_takte, 2)))
    elif art == "fluss":
        # zwei Schichten nacheinander (oben und tonal, Reihenfolge wechselt), jede: leiser werden · tauschen · wiederkommen.
        # Die Blenden überlappen: während die eine geht, kommt die andere schon. Zum Schluss setzt die Kick einen Takt aus.
        folge = [TOPS, TONAL] if _r.random() < 0.6 else [TONAL, TOPS]
        pos = 0
        for gr in folge:
            if gr is TONAL and _r.random() < 0.6:
                hallfahne([5, 6], pos)
            aus(gr, pos, pos + u)
            tausch(gr, pos + u)
            if gr is TONAL:
                glob(pos + u)
                ein([4], pos + u, pos + u + 0.5 * u)            # der Bass ist schnell wieder da, Melodie und Fläche lassen sich Zeit
                ein([5, 6], pos + u, pos + 2 * u)
            else:
                ein(gr, pos + u, pos + 2 * u)
            pos += u
        k = max(pos + u, tempo_takte, 3)
        if ruhig:                                               # sanft: die Kick blendet aus und neu wieder ein
            aus(BODEN, k - 1, k)
            tausch(BODEN, k)
            ein(BODEN, k, k + 1)
            ende = k + 1
        else:                                                   # zupackend: ein Takt ohne Kick mit Aufbau, dann die neue auf die Eins
            stumm(BODEN, k - 1, True)
            plan.append((ab + k - 1, g("build", 1)))
            tausch(BODEN, k, leise=False)
            plan.append((ab + k, g("build", 0)))
            schlag(k)
            ende = k
        w["bpm_bis"] = ab + k
    elif art == "wurzel":
        # erst das Fundament: Melodie und Fläche gehen, die Kick setzt aus, dann kommen neue Kick und neuer Bass zusammen
        # auf die Eins (samt Tonart) – darüber wechseln die Becken, zuletzt kehren Melodie und Fläche zurück
        hallfahne([5, 6], 0)
        aus([5, 6], 0, 1.5)
        aus([4], 1, 2)
        stumm(BODEN, 1, True)
        if not ruhig:
            plan.append((ab + 1, g("build", 1)))
        tausch(BODEN, 2, leise=False)
        tausch(TONAL, 2)
        glob(2)
        plan.append((ab + 2, g("build", 0)))
        schlag(2)
        ein([4], 2, 2.5)
        aus(TOPS, 2, 3)
        tausch(TOPS, 3)
        ein(TOPS, 3, 4)
        ein([5, 6], 3, 4.5)
        ende = 5
        w["bpm_bis"] = ab + 2
    elif art == "dub":
        # Echo-Brücke: alles bekommt lange Echos und wird leiser, die Kick geht – in die Fahne hinein taucht der neue Track auf
        plan.append((ab, g("dly_fb", 0.84)))
        hallfahne([1, 2, 3, 5, 6, 7], 0, echo=0.7, hall=0.4)
        aus(TOPS + TONAL, 0, 1.5 if ruhig else 1)
        stumm(BODEN, 1, True)
        n = 2
        tausch(list(range(M.NT)), n)
        stumm(BODEN, n, True)
        glob(n, mit_tempo=True)                                 # im Leisen: das Tempo darf hier springen
        ein(TOPS, n, n + 1)
        ein([4], n, n + 0.5)
        ein([5, 6], n + 0.5, n + 2)
        if ruhig:
            for t in [t for t in BODEN if t not in bleibt]:
                plan.append((ab + n, cmd_p(t, "vol", 0)))
            stumm(BODEN, n, False)
            ein(BODEN, n, n + 1)
        else:
            stumm(BODEN, n + 1, False)
            for t in [t for t in BODEN if t not in bleibt]:
                plan.append((ab + n + 1, cmd_p(t, "vol", vn[t])))
            schlag(n + 1)
        ende = n + 2
        w["gleiten"] = False
        w["bpm_bis"] = ab + n
    else:                                                       # nebel
        # durch den Nebel: alles verhallt bis auf Fahnen; dann kommt zuerst die neue Fläche, darauf Becken und Bass,
        # die Melodie – und nach einem Takt Aufbau die neue Kick. Das Tempo wechselt, während kein Rhythmus zu hören ist.
        art = w["art"] = "nebel"
        plan.append((ab, g("dly_fb", 0.8)))
        hallfahne([1, 2, 3, 4, 5, 6, 7], 0, echo=0.5, hall=0.75)
        aus(TOPS + TONAL, 0, 1.75)
        stumm(BODEN, 1, True)
        n = 2
        tausch(list(range(M.NT)), n)
        stumm(BODEN, n, True)
        glob(n, mit_tempo=True)
        ein([6], n, n + 1.5 * u)
        ein([7], n, n + 1)
        ein([2, 3], n + 1, n + 2)
        ein([4], n + 1, n + 1.5)
        ein([5], n + 2, n + 3)
        if ruhig:
            for t in [t for t in BODEN if t not in bleibt]:
                plan.append((ab + n + 2, cmd_p(t, "vol", 0)))
            stumm(BODEN, n + 2, False)
            ein(BODEN, n + 2, n + 3)
        else:
            plan.append((ab + n + 2, g("build", 1)))
            stumm(BODEN, n + 3, False)
            for t in [t for t in BODEN if t not in bleibt]:
                plan.append((ab + n + 3, cmd_p(t, "vol", vn[t])))
            plan.append((ab + n + 3, g("build", 0)))
            schlag(n + 3)
        ende = max(n + 3, int(math.ceil(n + 1.5 * u)))
        w["gleiten"] = False
        w["bpm_bis"] = ab + n
    w["ende"] = ab + int(math.ceil(max([ende] + [r_[4] - ab for r_ in rampen])))
    if w["gleiten"] and not extern and abs(w["bpm"][0] - ziel_bpm) > 0.5:
        rampen.append(("bpm", w["bpm"][0], ziel_bpm, jetzt, max(w["bpm_bis"], ab + 1)))
    if doppelt and not extern and w["gleiten"]:                 # am Ende vom halben/doppelten auf das wirkliche Tempo: derselbe Schlag, anders gezählt
        plan.append((w["bpm_bis"], g("bpm", float(neu["g"]["bpm"]))))
    w["gleiten"] = False                                        # (die Tempo-Rampe steht schon)


def starten(app, alt, art=None):
    """alt = der Track, der gerade noch klingt · app.projekt = der neue. Legt den Plan fest; schritt() führt ihn aus."""
    neu = app.projekt
    z = app.z
    m = int(z[2]) if z else alt.get("akt", 0)
    if M.muster_leer(neu["muster"][m]):
        # die gerade spielende Variation gibt es im neuen Track nicht (z. B. eine eigene auf D1–D4): auf eine wechseln, die es
        # in beiden gibt – sonst spielt die Ton-Maschine nach dem Wechsel ein leeres Muster und es bleibt still
        m = neu["akt"] if not M.muster_leer(neu["muster"][neu["akt"]]) else next((i for i in range(M.NPAT) if not M.muster_leer(neu["muster"][i])), 0)
        app.ton.cmd(c="muster", m=m)
    neu["akt"] = m
    art = art or waehlen(alt, neu)
    app.wue_letzte = art
    for t in range(M.NT):                                       # neue Klänge schon mal laden (stört die alten nicht)
        if neu["spuren"][t].get("eigen", "").startswith("frei/"):
            import klang
            slot = klang.frei_slot(neu["spuren"][t]["eigen"][5:])
            if slot is not None and slot not in app.geladen:
                app.geladen.add(slot)
                app.ton.cmd(c="sample", slot=slot, pfad=klang.frei_pfad(neu["spuren"][t]["eigen"][5:]))
    w = {"art": art, "m": m, "takt": 0, "scharf": bool(z) and int(z[1]) % 16 < 14,   # ganz knapp vor der Eins gewürfelt: erst die übernächste zählt
          "plan": [], "rampen": [], "stumm": set(), "fertig": False,
         "bpm": (float(alt["g"]["bpm"]), float(neu["g"]["bpm"])), "alt_filter": float(alt["g"].get("filter", 0.5)), "zeit": [], "gleiten": True}
    alle = list(range(M.NT))
    plan = w["plan"]                                            # (Takt-Grenze, Funktion) – Grenze 1 = die nächste Eins

    def spuren(s):
        return lambda: _spuren_senden(app, s, w["m"])

    def glob():
        _global_senden(app)

    def g(k, v):
        return lambda: app.ton.cmd(c="g", k=k, v=v)

    def stumm(t, an):
        def tun():
            (w["stumm"].add if an else w["stumm"].discard)(t)
            app.ton.cmd(c="p", t=t, k=M.PI["mute"], v=1 if an else float(neu["spuren"][t]["p"].get("mute", 0)))
        return tun

    def schlag():
        app.ton.cmd(c="trig", t=7, n=0, v=118)

    def klingt(p_, t):
        return any(p_["muster"][m]["spuren"][t][:p_["muster"][m]["len"]])

    if art in WEICH:
        _weich(app, w, alt, neu, art, int(z[1]) % 16 if z else 0)
        art = w["art"]
    elif art == "duenn" and sum(1 for t in alle if klingt(alt, t)) < 4:
        art = w["art"] = "filter"                               # zu wenig da zum Ausdünnen
    if art in WEICH:
        pass
    elif art == "schicht":
        # Gruppen in zufälliger Reihenfolge, 1 oder 2 Takte je Etappe; alles Tonale wechselt zusammen mit der Tonart
        gruppen = [[2, 3], [7], [4, 5, 6], [0, 1]]
        _r.shuffle(gruppen)
        if _r.random() < 0.4:                                   # manchmal zwei Gruppen auf einmal
            i = _r.randrange(3)
            gruppen[i:i + 2] = [gruppen[i] + gruppen[i + 1]]
        weit = _r.choice([1, 1, 2])
        for i, gr in enumerate(gruppen):
            plan.append((1 + i * weit, spuren(gr)))
            if 4 in gr:
                plan.append((1 + i * weit, glob))
                w["bpm_bis"] = 1 + i * weit
        w["ende"] = 1 + (len(gruppen) - 1) * weit
    elif art == "filter":
        n = _r.choice([1, 2, 2, 4])
        tief = _r.random() < 0.7                                 # meist dumpf zufahren, manchmal dünn nach oben weg
        ziel = _r.uniform(0.1, 0.18) if tief else _r.uniform(0.82, 0.9)
        auf = _r.choice([1, 2])
        w["rampen"] += [("filter", w["alt_filter"], ziel, 0, n), ("filter", ziel, float(neu["g"].get("filter", 0.5)), n, n + auf)]
        plan += [(n, spuren(alle)), (n, lambda: _global_senden(app, ohne=("filter",)))]
        w["bpm_bis"], w["ende"] = n, n + auf
    elif art == "break":
        n = _r.choice([2, 2, 3, 4])
        plan += [(0, g("build", 1)), (n - 1, g("breakmask", M.MASKEN["break"])),
                 (n, spuren(alle)), (n, glob), (n, g("breakmask", 0)), (n, g("build", 0)), (n, schlag)]
        w["bpm_bis"], w["ende"] = n, n
    elif art == "duenn":
        # der alte Track verliert Spur um Spur, eine bleibt übrig; dann kommt der neue Spur um Spur dazu
        reihe = alle[:]
        _r.shuffle(reihe)
        bleibt = _r.choice([t for t in (2, 3, 5, 6, 4) if klingt(alt, t)] or [0])     # übrig bleibt nur eine Spur, die auch wirklich spielt
        reihe = [t for t in reihe if t != bleibt]
        je = _r.choice([2, 3])
        k = 0
        for i in range(0, len(reihe), je):
            for t in reihe[i:i + je]:
                plan.append((1 + k, stumm(t, True)))
            k += 1
        n = k + 1
        plan += [(n, spuren(alle)), (n, glob)]
        rein = [t for t in ([0, 2] if _r.random() < 0.6 else [4, 2]) if klingt(neu, t)]   # der neue beginnt mit Kick + Hat oder Bass + Hat
        if not rein:
            rein = [t for t in alle if klingt(neu, t)][:2]
        rest = [t for t in alle if t not in rein]
        _r.shuffle(rest)
        for t in rest:
            plan.append((n, stumm(t, True)))
        k = 1
        for i in range(0, len(rest), je):
            for t in rest[i:i + je]:
                plan.append((n + k, stumm(t, False)))
            k += 1
        w["bpm_bis"], w["ende"] = n, n + k - 1
    elif art == "echo":
        n = _r.choice([1, 2, 2])
        plan.append((0, g("dly_fb", 0.86)))
        for t in (1, 2, 3, 5, 7):
            plan.append((0, (lambda t=t: app.ton.cmd(c="p", t=t, k=M.PI["dly"], v=0.75))))
        if n > 1:
            plan.append((n - 1, g("breakmask", M.MASKEN["break"])))
        st = _r.choice([s[0] for s in M.STOTTER if s[0]] or [0])
        w["zeit"].append((n - (0.5 if _r.random() < 0.6 else 0.25), g("stutter", st)))
        plan += [(n, g("stutter", 0)), (n, g("breakmask", 0)), (n, spuren(alle)), (n, glob)]
        w["bpm_bis"], w["ende"] = n, n
    elif art == "treppe":
        # im letzten Takt wird das Stottern immer kürzer: 1/4 → 1/8 → 1/16 → 1/32, dann der neue Track
        n = _r.choice([1, 2, 2])
        for wann, wert in ((n - 1.0, 4.0), (n - 0.5, 2.0), (n - 0.25, 1.0), (n - 0.125, 0.5)):
            w["zeit"].append((wann, g("stutter", wert)))
        plan += [(n, g("stutter", 0)), (n, spuren(alle)), (n, glob), (n, schlag)]
        w["bpm_bis"], w["ende"] = n, n
    elif art == "bremse":
        # wie ein Tonband, das ausläuft: im letzten Takt wird es langsamer und dumpfer, auf die Eins springt der neue Track an
        n = _r.choice([1, 2])
        if app.e["clock"] != "extern":
            w["rampen"].append(("bpm", w["bpm"][0], max(40.0, w["bpm"][0] * _r.uniform(0.5, 0.65)), n - 1, n))
            w["gleiten"] = False
        w["rampen"].append(("filter", w["alt_filter"], 0.22, n - 1, n))
        plan += [(n, spuren(alle)), (n, glob), (n, schlag)]
        w["bpm_bis"], w["ende"] = n, n
    elif art in ("trommeln", "melodie"):
        # Brücke: erst geht die Melodie (bzw. gehen die Trommeln) raus, darunter wechselt der Track, dann kommt der Rest neu dazu
        maske = M.MASKEN["melodie"] if art == "trommeln" else M.MASKEN["drums"]
        vor, nach = _r.choice([1, 2]), _r.choice([1, 2])
        plan += [(1, g("breakmask", maske)), (1 + vor, spuren(alle)), (1 + vor, glob), (1 + vor, g("breakmask", maske)),
                 (1 + vor + nach, g("breakmask", 0)), (1 + vor + nach, schlag)]
        w["bpm_bis"], w["ende"] = 1 + vor, 1 + vor + nach
    elif art == "leiter":
        # alles Tonale steigt Takt für Takt (Skalenstufen), der Aufbau schwillt an – oben angekommen setzt der neue Track ein
        sk = M.SKALEN.get(alt.get("skala")) or M.SKALEN["Moll"]
        stufen = [sk[2 % len(sk)], sk[4 % len(sk)], 12][:_r.choice([2, 3])]
        plan.append((0, g("build", 1)))
        for i, hub in enumerate(stufen):
            plan.append((1 + i, g("transpose", float(hub))))
        n = 1 + len(stufen)
        plan += [(n, g("transpose", float(neu["g"].get("transpose", 0)))), (n, g("build", 0)), (n, spuren(alle)), (n, glob), (n, schlag)]
        w["bpm_bis"], w["ende"] = n, n
    else:                                                       # Schnitt: einfach auf die nächste Eins, mit Einschlag
        plan += [(1, spuren(alle)), (1, glob), (1, schlag)]
        w["bpm_bis"], w["ende"] = 1, 1
    if w["gleiten"] and abs(w["bpm"][0] - w["bpm"][1]) > 0.5 and app.e["clock"] != "extern":
        w["rampen"].append(("bpm", w["bpm"][0], w["bpm"][1], 0, max(1, w["bpm_bis"])))
    app.wue = w
    for grenze, f in plan:
        if grenze == 0:
            f()
    dauer = w["ende"]
    app.melde(f"→ {neu['name']} · {neu.get('art', '')} · {neu['g']['bpm']:.0f} BPM · {M.tonart_text(neu)} · Übergang: {NAMEN[art]} ({dauer} Takt{'e' if dauer != 1 else ''})", 5)


def schritt(app):
    """Jedes Bild: Rampen fahren, kurz vor jeder Eins die fälligen Etappen schicken."""
    w, z = app.wue, app.z
    if not w or not z:
        return
    if z[0] < 0.5:                                              # angehalten: den Rest sofort
        return fertig(app)
    s = int(z[1]) % 16
    faellig = False
    s_alt, w["s_alt"] = w.get("s_alt", s), s
    if s < s_alt and s_alt >= 8 and s <= 6:                     # ein neuer Takt hat begonnen (der Zähler ist von hinten nach vorn gesprungen)
        if w["scharf"]:                                         # … und das letzte Sechzehntel davor haben wir verpasst (ein Bild kam zu spät):
            faellig = True                                      # lieber jetzt gleich als einen ganzen Takt später
        w["scharf"] = True
    elif s >= 15 and w["scharf"]:                               # letztes Sechzehntel: was jetzt rausgeht, gilt ab der Eins
        w["scharf"] = False
        faellig = True
    if faellig:
        w["takt"] += 1
        for key, a, b, von, bis in w["rampen"]:                 # erst jede Blende zu Ende bringen, die bis zu dieser Eins fertig sein soll –
            if bis <= w["takt"] and not w.get("e_" + str(key) + str(von)) and key != "bpm":   # auch wenn ein Bild fehlte: getauscht wird nur im Leisen
                w["e_" + str(key) + str(von)] = True
                app.ton.cmd(c="p", t=key[1], k=M.PI[key[2]], v=b) if isinstance(key, tuple) else app.ton.cmd(c="g", k=key, v=b)
        for grenze, f in w["plan"]:
            if grenze == w["takt"]:
                f()
        if w["takt"] >= w["ende"]:
            return fertig(app, sauber=True)
    pos = w["takt"] + (0.0 if s >= 15 and not w["scharf"] else (s + 1) / 16.0)
    pos = w["pos"] = max(pos, w.get("pos", 0.0))                # die Zeit des Übergangs läuft nie rückwärts (keine Sprünge in den Rampen)
    for key, a, b, von, bis in w["rampen"]:
        if von <= pos <= bis and bis > von:
            v = a + (b - a) * (pos - von) / (bis - von)
            merk = "r_" + str(key) + str(von)
            if abs(v - w.get(merk, 1e9)) > (0.2 if key == "bpm" else 0.004):
                w[merk] = v
                if isinstance(key, tuple):                      # ("p", Spur, Regler): eine einzelne Spur
                    app.ton.cmd(c="p", t=key[1], k=M.PI[key[2]], v=v)
                else:
                    app.ton.cmd(c="g", k=key, v=v)
        elif pos > bis and not w.get("e_" + str(key) + str(von)):   # Rampe vorbei: den Endwert genau setzen
            w["e_" + str(key) + str(von)] = True
            if isinstance(key, tuple):
                app.ton.cmd(c="p", t=key[1], k=M.PI[key[2]], v=b)
            elif key != "bpm" or w.get("bpm_fest", True):
                app.ton.cmd(c="g", k=key, v=b)
    while w["zeit"] and pos >= min(e[0] for e in w["zeit"]):    # Aktionen mitten im Takt (Stottern …)
        e = min(w["zeit"], key=lambda e_: e_[0])
        w["zeit"].remove(e)
        e[1]()


def fertig(app, sauber=False):
    """Übergang beenden. sauber = der Plan ist durch; sonst (Abbruch, Stop) wird der neue Track komplett geschickt."""
    w, app.wue = app.wue, None
    if not w:
        return
    if not sauber:
        app.alles_senden()
        return live_zurueck(app)                                # Aufbau/Break/Stotter hatte sich der Übergang geliehen
    t_ = app.ton
    z = app.z
    if z and M.muster_leer(app.projekt["muster"][int(z[2]) % M.NPAT]) and int(z[3]) < 0:
        t_.cmd(c="muster", m=app.projekt["akt"])               # Sicherheitsnetz: nie auf einem leeren Muster stehen bleiben
    for b in M.befehle_global(app.projekt):                    # Effekt-Grundwerte, Tempo, Filter: sicher auf dem Stand des neuen Tracks
        t_.cmd(**b)
    for t in range(M.NT):
        for k in ("mute", "dly", "rev", "vol", "cut"):
            t_.cmd(c="p", t=t, k=M.PI[k], v=float(app.projekt["spuren"][t]["p"].get(k, 0)))
    live_zurueck(app)


def live_zurueck(app):
    """Aufbau, Break und Stotter wieder so, wie die Tasten gerade stehen (der Übergang hat sie sich geliehen)."""
    t_ = app.ton
    t_.cmd(c="g", k="stutter", v=M.STOTTER[app.e["stotter"] % len(M.STOTTER)][0] if app.live.get("stutter") else 0)
    t_.cmd(c="g", k="transpose", v=float(app.projekt["g"].get("transpose", 0)))
    t_.cmd(c="g", k="build", v=1 if app.live.get("build") else 0)
    t_.cmd(c="g", k="breakmask", v=app._maske())               # samt dem, was am Regler „Ausdünnen“ gerade herausgedreht ist
