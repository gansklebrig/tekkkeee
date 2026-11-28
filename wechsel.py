# -*- coding: utf-8 -*-
"""Würfeln bei laufender Musik: statt hart umzuschalten, wandert die Musik in ein paar Takten vom alten Track in den
neuen – jedes Mal auf eine andere Art (Schicht für Schicht, Filterfahrt, Break und Einschlag, Ausdünnen und neu
aufbauen, Echo-Wolke, harter Schnitt auf die Eins). Das Tempo gleitet dabei mit.

Die Oberfläche kennt ab dem Wurf nur noch den neuen Track; an die Ton-Maschine geht er hier in Etappen, immer kurz
vor einer Eins. Wer mittendrin noch einmal würfelt oder etwas lädt, bekommt sofort alles (alles_senden bricht ab)."""
import random

import modell as M

ARTEN = ["schicht", "schicht", "filter", "break", "duenn", "echo", "schnitt", "treppe", "bremse", "trommeln", "melodie", "leiter"]
NAMEN = {"schicht": "Schicht für Schicht", "filter": "Filterfahrt", "break": "Break und Einschlag", "duenn": "ausdünnen und neu aufbauen",
         "echo": "Echo-Wolke", "schnitt": "Schnitt auf die Eins", "treppe": "Stotter-Treppe", "bremse": "Bandbremse",
         "trommeln": "Trommel-Brücke", "melodie": "Melodie-Brücke", "leiter": "Tonleiter hinauf"}
_r = random.Random()


def _spuren_senden(app, spuren, m_jetzt):
    """Klang und Schritte dieser Spuren auf den neuen Track umstellen – das gerade spielende Muster zuerst."""
    p, t_ = app.projekt, app.ton
    for t in spuren:
        for b in M.befehle_spur(p, t):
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
    letzte = getattr(app, "wue_letzte", None)
    art = art or _r.choice([a for a in ARTEN if a != letzte])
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

    if art == "duenn" and sum(1 for t in alle if klingt(alt, t)) < 4:
        art = w["art"] = "filter"                               # zu wenig da zum Ausdünnen
    if art == "schicht":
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
    if s < 8:
        w["scharf"] = True
    elif s >= 15 and w["scharf"]:                               # letztes Sechzehntel: was jetzt rausgeht, gilt ab der Eins
        w["scharf"] = False
        w["takt"] += 1
        for grenze, f in w["plan"]:
            if grenze == w["takt"]:
                f()
        if w["takt"] >= w["ende"]:
            return fertig(app, sauber=True)
    pos = w["takt"] + (0.0 if s >= 15 and not w["scharf"] else (s + 1) / 16.0)
    for key, a, b, von, bis in w["rampen"]:
        if von <= pos <= bis and bis > von:
            v = a + (b - a) * (pos - von) / (bis - von)
            if abs(v - w.get("r_" + key + str(von), 1e9)) > (0.2 if key == "bpm" else 0.004):
                w["r_" + key + str(von)] = v
                app.ton.cmd(c="g", k=key, v=v)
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
        for k in ("mute", "dly"):
            t_.cmd(c="p", t=t, k=M.PI[k], v=float(app.projekt["spuren"][t]["p"].get(k, 0)))
    live_zurueck(app)


def live_zurueck(app):
    """Aufbau, Break und Stotter wieder so, wie die Tasten gerade stehen (der Übergang hat sie sich geliehen)."""
    t_ = app.ton
    t_.cmd(c="g", k="stutter", v=M.STOTTER[app.e["stotter"] % len(M.STOTTER)][0] if app.live.get("stutter") else 0)
    t_.cmd(c="g", k="transpose", v=float(app.projekt["g"].get("transpose", 0)))
    t_.cmd(c="g", k="build", v=1 if app.live.get("build") else 0)
    maske = 0
    for k, m in M.MASKEN.items():
        if app.live.get(k):
            maske |= m
    t_.cmd(c="g", k="breakmask", v=maske)
