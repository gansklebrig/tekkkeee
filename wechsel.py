# -*- coding: utf-8 -*-
"""Würfeln bei laufender Musik: statt hart umzuschalten, wandert die Musik in ein paar Takten vom alten Track in den
neuen – jedes Mal auf eine andere Art (Schicht für Schicht, Filterfahrt, Break und Einschlag, Ausdünnen und neu
aufbauen, Echo-Wolke, harter Schnitt auf die Eins). Das Tempo gleitet dabei mit.

Die Oberfläche kennt ab dem Wurf nur noch den neuen Track; an die Ton-Maschine geht er hier in Etappen, immer kurz
vor einer Eins. Wer mittendrin noch einmal würfelt oder etwas lädt, bekommt sofort alles (alles_senden bricht ab)."""
import random
import time

import modell as M

# Die weichen Übergänge (Standard): kein Klang wird bei voller Lautstärke ausgetauscht. Jede Schicht wird erst leiser,
# wechselt im Leisen und kommt dann wieder – die Kick setzt einen Takt aus und kommt auf die Eins neu. Welcher gewählt
# wird, hängt davon ab, wie weit alter und neuer Track auseinanderliegen (Tempo, Stil).
WEICH = ["vorbote", "uebergabe", "wechselspiel", "puzzle", "morph", "staffel", "aufbau", "wirbel", "bassdrop", "tunnel", "abbau", "kaskade", "fluss", "wurzel", "dub", "nebel"]
# Die alten, harten (weiter wählbar unter „Übergang beim Würfeln“): alles wechselt auf einen Schlag.
HART = ["schicht", "filter", "break", "duenn", "echo", "schnitt", "treppe", "bremse", "trommeln", "melodie", "leiter"]
ARTEN = WEICH + HART
NAMEN = {"vorbote": "Vorbote – die neue Melodie taucht zuerst auf, als Echo über dem alten Track, dann zieht alles nach",
         "uebergabe": "Übergabe – der neue Track kommt von unten, die alte Melodie singt noch darüber und gibt dann ab",
         "wechselspiel": "Frage und Antwort – alte Melodie und neue Stimme wechseln sich taktweise ab",
         "puzzle": "Zerfallen und Zusammensetzen – die alten Muster verlieren Ton um Ton, die neuen setzen sich Ton um Ton zusammen",
         "wirbel": "Wirbel – der letzte Takt zerhackt sich immer schneller, dann steht der neue Track da",
         "aufbau": "Aufbau und Einschlag – alles spitzt sich zu, der neue Track schlägt auf der Eins ein",
         "bassdrop": "Bass-Tausch – erst die neuen Becken, dann wird es dünn, dann neue Kick und neuer Bass",
         "tunnel": "Filter-Tunnel – alles taucht ab, im Dumpfen wechselt Spur um Spur, dann öffnet es sich neu",
         "abbau": "Abbau und Neuaufbau – der alte Track löst sich auf, der neue wächst Spur für Spur",
         "kaskade": "Echo-Kaskade – eine Spur nach der anderen verabschiedet sich ins Echo",
         "morph": "Morphen – Spur für Spur, jedes Mal in anderer Reihenfolge", "staffel": "Staffel – von oben nach unten oder umgekehrt, Spur für Spur",
         "fluss": "fließend – Schicht für Schicht, leise getauscht", "wurzel": "von unten – erst Kick und Bass, dann der Rest",
         "dub": "Echo-Brücke – alles verhallt, der neue Track taucht auf", "nebel": "durch den Nebel – nur Flächen, dann baut sich der neue auf",
         "schicht": "hart: Schicht für Schicht", "filter": "hart: Filterfahrt", "break": "hart: Break und Einschlag", "duenn": "hart: ausdünnen und neu aufbauen",
         "echo": "hart: Echo-Wolke", "schnitt": "hart: Schnitt auf die Eins", "treppe": "hart: Stotter-Treppe", "bremse": "hart: Bandbremse",
         "trommeln": "hart: Trommel-Brücke", "melodie": "hart: Melodie-Brücke", "leiter": "hart: Tonleiter hinauf"}
TOPS, TONAL, BODEN = [2, 3, 7], [4, 5, 6], [0, 1]
_r = random.Random()


# ---- Eingriffe während des Übergangs ----
# Wer am Regler dreht, stumm schaltet, einen Klang wählt oder einen Live-Effekt hält, während der Übergang läuft, meint
# damit den neuen Track. Der Übergang merkt sich deshalb, mit welchen Werten der neue Track ankam („basis“), und was er selbst
# zuletzt geschickt hat („roh“). Weicht der Wert im Projekt von der Basis ab, hat jemand eingegriffen: alles, was der Übergang
# danach schickt, wird daran angepasst – Lautstärken als Faktor (die Blende läuft weiter, nur lauter oder leiser), andere
# Regler als Versatz, Schalter und Tempo werden einfach übernommen. Gehaltene Live-Effekte (Tauchen, Zerre, Hall-Wurf …)
# überschreibt der Übergang gar nicht. So springt am Ende nichts zurück.
SCHALTER = {"mute", "typ", "sample", "fx2_art", "midich", "folgt", "keyref", "grund", "tief", "wave", "chord", "okt", "wob", "bpm"}
NICHT_ANPASSEN = {"dly_time", "root"}                         # (gehen nicht als Reglerwert an die Ton-Maschine)


def _schluessel(k):
    """Befehl an die Ton-Maschine → ("p", Spur, Name) · ("g", Name) · None"""
    c = k.get("c")
    try:
        if c == "p":
            return ("p", int(k["t"]), M.P[int(k["k"])])
        if c == "g":
            return ("g", k["k"] if isinstance(k["k"], str) else M.G[int(k["k"])])
    except (KeyError, IndexError, ValueError, TypeError):
        pass
    return None


def _werte(p):
    w = {("g", k): v for k, v in p["g"].items() if k not in NICHT_ANPASSEN}
    for t in range(M.NT):
        for k, v in p["spuren"][t]["p"].items():
            w[("p", t, k)] = v
    return w


def _jetzt(app, key):
    try:
        return float((app.projekt["spuren"][key[1]]["p"] if key[0] == "p" else app.projekt["g"])[key[-1]])
    except (KeyError, IndexError, TypeError, ValueError):
        return None


def _anpassen(app, w, key, roh):
    """Was der Übergang schicken wollte (roh) – angepasst an das, was der Nutzer inzwischen am neuen Track geändert hat."""
    b0, jetzt = w["basis"].get(key), _jetzt(app, key)
    if b0 is None or jetzt is None or key[-1] in NICHT_ANPASSEN:
        return roh
    try:
        b0, roh = float(b0), float(roh)
    except (TypeError, ValueError):
        return roh
    if abs(jetzt - b0) < 1e-6:
        return roh
    name = key[-1]
    if name in SCHALTER:
        return jetzt
    if name == "vol":
        return roh * jetzt / b0 if b0 > 0.02 else (jetzt if abs(roh - b0) < 1e-6 else roh)
    v = roh + jetzt - b0
    rg = (M.SPUR_REGLER if key[0] == "p" else M.GLOBAL_REGLER).get(name)
    return max(rg[1], min(rg[2], v)) if rg else v


def nutzer_wert(app, key, v):
    """Der Nutzer hat am neuen Track key auf v gestellt (steht schon im Projekt): was jetzt an die Ton-Maschine geht.
    Ohne laufenden Übergang einfach v; mitten im Übergang der Stand des Übergangs, angepasst an den neuen Wert."""
    w = getattr(app, "wue", None)
    if not w or "basis" not in w or key[-1] in NICHT_ANPASSEN:
        return v
    roh = w["roh"].get(key, w["alt"].get(key))
    return v if roh is None else _anpassen(app, w, key, roh)


def _filter(app, w, roh_cmd):
    gehalten = app.gehaltene_werte() if hasattr(app, "gehaltene_werte") else {}

    def cmd(**k):
        key = _schluessel(k)
        if key is not None and "v" in k:
            if w.get("_live"):                                  # kommt frisch aus dem Projekt: ist schon der Wert des Nutzers
                w["roh"][key] = w["basis"].get(key, k["v"])
                v = k["v"]
            else:
                w["roh"][key] = k["v"]
                v = _anpassen(app, w, key, k["v"])
            if key in gehalten:                                 # ein gehaltener Live-Effekt besitzt diesen Regler gerade
                f = gehalten[key]
                if f is None:
                    return None
                v = f(v)
            k = dict(k, v=v)
        return roh_cmd(**k)
    return cmd


def _mit(app, w, f, *a):
    """f ausführen – alles, was es an die Ton-Maschine schickt, geht durch den Filter für Nutzer-Eingriffe."""
    if w is None or w.get("_im") or "basis" not in w:
        return f(*a)
    ton = app.ton
    vorher = ton.__dict__.get("cmd")
    ton.cmd = _filter(app, w, ton.cmd)
    w["_im"] = True
    try:
        return f(*a)
    finally:
        w["_im"] = False
        if vorher is None:
            ton.__dict__.pop("cmd", None)
        else:
            ton.cmd = vorher


def _live(app, f, *a):
    """f schickt Werte frisch aus dem Projekt (die schon den Nutzer-Stand haben)"""
    w = getattr(app, "wue", None) or getattr(app, "_wue_ende", None)
    if not w:
        return f(*a)
    alt_, w["_live"] = w.get("_live"), True
    try:
        return f(*a)
    finally:
        w["_live"] = alt_


def _spuren_senden(app, spuren, m_jetzt, leise=False):
    """Klang und Schritte dieser Spuren auf den neuen Track umstellen – das gerade spielende Muster zuerst.
    leise: die Spur kommt mit Lautstärke null an (eine Rampe holt sie danach herauf)."""
    p, t_ = app.projekt, app.ton

    def klang(t):
        for b in M.befehle_spur(p, t):
            if not (leise and b["k"] == M.PI["vol"]):
                app.ton.cmd(**b)
        app.eigen_laden(t)
    for t in spuren:
        if leise:
            app.ton.cmd(c="p", t=t, k=M.PI["vol"], v=0.0)
        _live(app, klang, t)
    for m in [m_jetzt] + [x for x in range(M.NPAT) if x != m_jetzt]:
        mu = p["muster"][m]
        for t in spuren:
            t_.cmd(c="tlen", m=m, t=t, v=int(mu["tlen"][t]))
            t_.cmd(c="schritte", m=m, t=t, d=M.muster_bytes(mu, t).hex())
        if 5 in spuren:                                         # mit der Melodie kommen ihr langer Bogen und die zweite Stimme (ab 1.44)
            for b in M.befehle_lang(p, m):
                t_.cmd(**b)
    if 5 in spuren:
        app.zweit_klang_laden()                                 # samt ihrem eigenen Klang und den Extra-Spuren (bis 1.100 kamen hier nur die
        if app.wue is not None:                                 # Regler: nach jedem Würfeln bei laufender Musik blieb die zweite Stimme stumm)
            app.wue["zusatz_da"] = True


def _dichte_senden(app, projekt, spuren, prozent):
    """Nur ein Teil der Töne dieser Spuren klingt (die wichtigsten bleiben am längsten) – im gerade spielenden Muster.
    So kann ein Muster Ton um Ton zerfallen oder sich zusammensetzen. 100 = wieder alles."""
    if prozent >= 100:                                          # wieder alles – und zwar in jedem Muster (falls inzwischen gewechselt wurde)
        for m in range(M.NPAT):
            for t in spuren:
                app.ton.cmd(c="schritte", m=m, t=t, d=M.muster_bytes(projekt["muster"][m], t).hex())
            if 5 in spuren:
                for b in M.befehle_lang(projekt, m):
                    app.ton.cmd(**b)
        return
    z = app.z
    m = int(z[2]) % M.NPAT if z else int(projekt.get("akt", 0))
    mu = projekt["muster"][m]
    if app.wue is not None:
        app.wue["gelichtet"] = True                             # am Ende sicherheitshalber alle Muster noch einmal ganz schicken
    for t in spuren:
        d = list(mu.get("dichte") or [100] * M.NT)
        d[t] = max(1, int(d[t] * prozent / 100))
        app.ton.cmd(c="schritte", m=m, t=t, d=M.muster_bytes(dict(mu, dichte=d), t).hex())
    if 5 in spuren:                                             # auch der lange Bogen und die zweite Stimme lichten sich
        for b in M.befehle_lang(projekt, m, prozent=prozent):
            app.ton.cmd(**b)


def _global_senden(app, ohne=()):
    """Tonart, Akkorde, Tempo, Effekt-Grundwerte, Musterlängen und aufgezeichnete Regler des neuen Tracks."""
    p, t_ = app.projekt, app.ton

    def glob():
        for b in M.befehle_global(p):
            if b.get("k") not in ohne:
                app.ton.cmd(**b)
    _live(app, glob)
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
    ruhig = bool(d.get("ruhig") or d.get("welle") or d.get("hiphop") or projekt.get("stil") == "Ambient-Techno")
    return {"ruhig": ruhig, "psy": d.get("psy", 0), "dub": d.get("ruhig") == 2}


ZULETZT = []                                                # die letzten Übergänge – derselbe soll nicht gleich wiederkommen


SCHNITT = {"aufbau": 0.22, "nebel": 0.2, "dub": 0.3, "bassdrop": 0.35, "abbau": 0.5, "tunnel": 0.6, "wirbel": 0.5}
# Effekt-Grundwerte, die beim Wechsel nicht springen, sondern über zwei Takte gleiten (ein Sprung in Zerre, Hall oder Echo ist ein Schnitt)
GLEITEN = ("drive", "dly_mix", "rev_size", "rev_mix", "rev_damp", "fx2_rate", "fx2_tiefe", "fx2_mix", "vol", "sc_time")


def waehlen(alt, neu):
    """Der passende weiche Übergang für dieses Paar – ausgesucht nach dem Track, der kommt:
    zupackende Stile (Tekk, Hardtekk, Psy, Hi-Tech) bekommen Aufbau, Bass-Tausch und Morphen; ruhige (Ambient, Downtempo, Dub,
    die Wellen) Abbau, Echo-Kaskade und lange Blenden; Techno und Acid den Filter-Tunnel. Liegen die Tempi weit auseinander,
    kommen die langen Arten, in denen das Tempo unbemerkt gleiten kann – oder eine Brücke ohne Rhythmus."""
    _, weit, _ = abstand(alt, neu)
    ga, gn = _gemuet(alt), _gemuet(neu)
    stil = neu.get("stil", "")
    if weit > 0.30:                                             # Tempo zu weit zum Gleiten: es springt – dort, wo man es nicht hört
        # im Nebel oder Echo (kein Rhythmus) · im Abbau, wenn nur noch Bass und Fläche im Hall stehen · beim Einschlag nach Aufbau
        # oder Wirbel (das letzte Viertel davor schweigt, dann kommt der neue Track in seinem Tempo)
        wahl = ({"abbau": 7, "nebel": 1.5, "dub": 1, "aufbau": 1} if gn["ruhig"] else {"abbau": 5, "aufbau": 4, "nebel": 1, "dub": 0.5})
        if not gn["ruhig"] and (gn["psy"] >= 3 or stil in ("Hardtekk", "Tekk", "Psy-Bounce")):
            wahl["wirbel"] = 2
    elif weit > 0.15:                                           # das Tempo braucht viele Takte
        wahl = ({"abbau": 4, "kaskade": 3, "morph": 3, "staffel": 2, "nebel": 1, "fluss": 1} if gn["ruhig"] else
                {"aufbau": 4, "morph": 4, "abbau": 2, "staffel": 2, "tunnel": 1, "nebel": 1})
    elif gn["dub"]:
        wahl = {"kaskade": 5, "dub": 3, "abbau": 3, "morph": 3, "staffel": 2, "tunnel": 1, "fluss": 1}
    elif gn["ruhig"]:
        wahl = {"abbau": 5, "kaskade": 4, "morph": 4, "staffel": 3, "tunnel": 2, "fluss": 2, "nebel": 1}
    elif gn["psy"] or stil in ("Tekk", "Hardtekk", "Psy-Bounce"):
        wahl = {"aufbau": 5, "bassdrop": 5, "morph": 5, "staffel": 2, "tunnel": 2, "wurzel": 1, "fluss": 1}
    else:                                                       # Techno, Acid und alles Übrige
        wahl = {"tunnel": 5, "morph": 5, "bassdrop": 3, "staffel": 3, "aufbau": 2, "fluss": 2, "wurzel": 1, "kaskade": 1}
    def melodie(p):
        """wie viel Melodie steckt in diesem Track? (Töne der beiden Melodie-Stimmen in den ersten vier Variationen)"""
        try:
            return sum(1 for m_ in p["muster"][:4] for t_ in (5, 6) for s_ in m_["spuren"][t_] if s_)
        except (KeyError, IndexError, TypeError):
            return 0
    ma, mn = melodie(alt), melodie(neu)
    if weit > 0.30:
        mn = ma = 0                                             # (die Melodie-Übergänge brauchen ein Tempo, das gleiten kann)
    if weit <= 0.30:                                            # von der Melodie her gedacht – passt zu allem, was Melodie hat
        mel = 5 if gn["ruhig"] else 4
        if mn >= 8:                                             # der neue Track hat eine Melodie: sie darf vorausgehen – je mehr, desto lieber
            wahl["vorbote"] = mel + (3 if mn >= 40 else 1)
        if ma >= 8:                                             # der alte hatte eine: sie darf noch nachklingen
            wahl["uebergabe"] = mel + (2 if ma >= 40 and mn < 40 else 0)
        if ma >= 8 and mn >= 8 and weit <= 0.2:
            wahl["wechselspiel"] = mel - 1
    if alt.get("skala") != neu.get("skala"):                   # andere Tonleiter: die neue Melodie klänge über dem alten Track leicht schief – seltener vorausschicken
        for mel_art in ("vorbote", "wechselspiel"):
            if mel_art in wahl:
                wahl[mel_art] = max(1, wahl[mel_art] // 2)
    if weit <= 0.2:                                             # Ton um Ton: passt überall, wo das Tempo nah genug ist
        wahl["puzzle"] = 4
    if weit <= 0.09 and not gn["ruhig"] and (gn["psy"] >= 3 or stil in ("Hardtekk", "Tekk", "Psy-Bounce")):
        wahl["wirbel"] = 4 if gn["psy"] >= 3 or stil == "Hardtekk" else 2
    if ga["ruhig"] and not gn["ruhig"] and weit <= 0.15:        # aus der Ruhe ins Zupackende: mit Anlauf
        wahl["aufbau"] = wahl.get("aufbau", 0) + 4
    if weit > 0.09:                                             # diese Arten sind zu kurz, um das Tempo mitzunehmen
        for kurz in ("bassdrop", "wurzel"):
            wahl.pop(kurz, None)
    # Gemessen (Klangsprung von einer Sekunde zur nächsten, über dem, was die Tracks von sich aus tun): Vorbote, Übergabe, Frage und
    # Antwort, Ton um Ton, Morphen, Staffel, Kaskade und Fluss bleiben unter 2 dB – Aufbau, Bass-Tausch, Abbau, Echo-Brücke und Nebel
    # haben einen hörbaren Schnitt (7 bis 25 dB). Die mit Schnitt sind das Besondere, nicht die Regel: sie kommen selten –
    # außer das Tempo liegt so weit weg, dass es nur dort wechseln kann.
    if weit <= 0.30:
        for hart_, mal_ in SCHNITT.items():
            if hart_ in wahl:
                wahl[hart_] = wahl[hart_] * mal_
        for sanft_ in ("morph", "staffel", "fluss", "kaskade"):
            if sanft_ in wahl:
                wahl[sanft_] = wahl[sanft_] * 1.5
    for i, alt_ in enumerate(reversed(ZULETZT[-2:])):           # was gerade dran war, kommt seltener (das letzte gar nicht)
        if alt_ in wahl and len(wahl) > 1:
            if i == 0:
                del wahl[alt_]
            else:
                wahl[alt_] = wahl[alt_] / 3.0
    art = _r.choices(list(wahl), weights=list(wahl.values()))[0]
    ZULETZT.append(art)
    del ZULETZT[:-4]
    return art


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

    gleit = tuple(k_ for k_ in GLEITEN if abs(float(alt["g"].get(k_, 0)) - float(neu["g"].get(k_, 0))) > 0.004)

    def glob(grenze, mit_tempo=False):
        w.setdefault("glob_bei", grenze)
        plan.append((ab + grenze, lambda: _global_senden(app, ohne=(() if mit_tempo else ("bpm",)) + gleit)))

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
    # zu weit zum Gleiten: in Abbau, Aufbau und Wirbel springt das Tempo an der Stelle, an der kein Rhythmus zu hören ist
    springt = (not extern) and weit > 0.30 and art in ("abbau", "aufbau", "wirbel")
    if springt:
        tempo_takte = 0
        w["gleiten"] = False
    bpm_neu = float(neu["g"]["bpm"])
    fa, fn = float(alt["g"].get("filter", 0.5)), float(neu["g"].get("filter", 0.5))
    ra, rn = float(alt["g"].get("fres", 0.25)), float(neu["g"].get("fres", 0.25))

    def weg_(spuren, von, grenze):
        """leiser werden – und schon ein Sechzehntel vor der Eins ganz still sein: genau dann wird getauscht"""
        aus(spuren, min(von, grenze - 0.25), grenze - 0.0625)

    def glob_ohne_filter(grenze):
        w.setdefault("glob_bei", grenze)
        plan.append((ab + grenze, lambda: _global_senden(app, ohne=("bpm", "filter", "fres") + gleit)))

    def fahrt(key, a, b, von, bis):
        """ein Regler der Summe fährt (Filter, Resonanz)"""
        rampen.append((key, float(a), float(b), max(jetzt, ab + von), ab + bis))

    def kick_neu(k, anlauf=True):
        """die Kick wechselt auf der Eins k: ruhig als Blende, sonst kurz weg und mit Einschlag wieder da"""
        if ruhig:
            weg_([0], k - 1, k)
            tausch([0], k)
            ein([0], k, k + 1)
        else:
            weg_([0], k - (0.5 if anlauf else 0.3), k)
            tausch([0], k, leise=False)
            schlag(k)

    if art == "wurzel" and tempo_takte > 2:
        art = w["art"] = "fluss"
    if art == "bassdrop" and tempo_takte > 4:                   # zu weit für den kurzen Tausch: mit Anlauf
        art = w["art"] = "aufbau"
    # ---- Übergänge, die von der Melodie ausgehen: welche Stimme trägt sie – im alten und im neuen Track? ----
    def noten(p, t):
        try:
            return sum(1 for s_ in p["muster"][w["m"]]["spuren"][t] if s_)
        except (KeyError, IndexError):
            return 0
    stern = max([5, 6], key=lambda t: noten(neu, t)) if (noten(neu, 5) or noten(neu, 6)) else None           # die Melodie-Stimme des neuen Tracks
    stern_alt = max([5, 6], key=lambda t: noten(alt, t)) if (noten(alt, 5) or noten(alt, 6)) else None       # … und die des alten
    if (art == "vorbote" and (stern is None or stern in bleibt)) or (art == "uebergabe" and (stern_alt is None or stern_alt in bleibt)) or \
            (art == "wechselspiel" and (stern_alt is None or tempo_takte > 5 or not noten(neu, 11 - stern_alt) or {5, 6} & bleibt)):
        art = w["art"] = "morph"                                # dafür fehlt die Stimme (oder das Tempo liegt zu weit weg): Spur für Spur

    def fahre(t, key, a, b, von, bis):
        """ein Regler einer Spur fährt"""
        if t not in bleibt:
            rampen.append((("p", t, key), float(a), float(b), max(jetzt, ab + von), ab + bis))

    def tops_morphen(k0, schritt_=1):
        """die Becken wechseln nebenbei, in zwei Gruppen mit kurzer Senke; → die Eins nach der letzten Gruppe"""
        k_ = k0
        for gr in _r.choice([[[2, 3], [7]], [[7], [2, 3]], [[2], [3, 7]], [[2, 3, 7]]]):
            weg_(gr, k_ - 0.5, k_)
            tausch(gr, k_)
            ein(gr, k_, k_ + _r.choice([0.4, 0.75]))
            k_ += schritt_
        return k_

    def snare_neu(k_):
        weg_([1], k_ - 0.4, k_)
        tausch([1], k_)
        ein([1], k_, k_ + 0.3)

    def zerfall(spuren, grenze, prozent):
        """die alten Muster dieser Spuren verlieren Töne"""
        sp = [t for t in spuren if t not in bleibt]
        if ab + grenze <= 0:                                    # gleich jetzt (vor der ersten Eins gibt es keine Etappe)
            w["zeit"].append((jetzt, lambda: _dichte_senden(app, alt, sp, prozent)))
        else:
            plan.append((ab + grenze, lambda: _dichte_senden(app, alt, sp, prozent)))

    def wuchs(spuren, grenze, prozent):
        """die neuen Muster dieser Spuren haben erst einen Teil ihrer Töne"""
        sp = [t for t in spuren if t not in bleibt]
        plan.append((ab + grenze, lambda: _dichte_senden(app, app.projekt, sp, prozent)))

    if art == "puzzle":
        # Zerfallen und Zusammensetzen: nichts wird ausgeblendet – die alten Muster verlieren Takt für Takt Töne, bis nur ihr Gerüst
        # bleibt; nach einer kurzen Senke stehen dort die Gerüste der neuen Muster, die sich Takt für Takt füllen. Gruppe für Gruppe,
        # die Kick wechselt dazwischen auf einer Eins. Der Rhythmus läuft die ganze Zeit durch.
        tonart_neu = alt.get("grundton") != neu.get("grundton") or alt.get("skala") != neu.get("skala")
        gruppen = _r.choice([[TOPS + [1], TONAL], [TONAL, TOPS + [1]], [[2, 3], [5, 6, 4], [7, 1]], [[7, 1], [2, 3], TONAL], [[5, 6, 4], [2, 3, 7, 1]]])
        stufen_raus = _r.choice([[65, 35], [70, 45, 25], [50, 25]])
        stufen_rein = _r.choice([[35, 65], [30, 55, 80], [45, 75]])
        k, glob_da, kick_da = 0, False, False
        kick_nach = _r.randint(0, len(gruppen) - 1)             # nach welcher Gruppe die Kick wechselt
        for i, gr in enumerate(gruppen):
            for proz in stufen_raus:                            # zerfallen: jeden Takt weniger Töne
                zerfall(gr, k, proz)
                k += 1
            weg_(gr, k - 0.3, k)
            tausch(gr, k)
            if not glob_da and (any(t in TONAL for t in gr) if tonart_neu else 4 in gr):
                glob(k)
                glob_da = True
            for j, proz in enumerate(stufen_rein):              # zusammensetzen: jeden Takt mehr Töne
                wuchs(gr, k + j, proz)
            wuchs(gr, k + len(stufen_rein), 100)
            ein(gr, k, k + 0.3)
            if i == kick_nach:
                k += 1
                kick_neu(k, anlauf=False)
                kick_da = True
            # die nächste Gruppe beginnt zu zerfallen, während diese sich noch füllt
        if not glob_da:
            glob(k)
        if not kick_da:
            k += 1
            kick_neu(k, anlauf=False)
        k = max(k, tempo_takte)
        ende = k + len(stufen_rein) + 1
        w["bpm_bis"] = ab + max(1, k)
    elif art == "vorbote":
        # Vorbote: die neue Melodie erscheint zuerst – leise, fast nur als Echo und Hall, in der Tonart des alten Tracks, über dem
        # alles weiterläuft. Takt für Takt wird sie klarer. Dann, auf einer Eins, kommen neuer Bass und neue Kick, die Tonart rückt
        # – und die Melodie ist zu Hause. Die zweite Stimme und die Becken ziehen nach.
        zweite = 11 - stern
        dn, rn_ = float(neu["spuren"][stern]["p"].get("dly", 0)), float(neu["spuren"][stern]["p"].get("rev", 0))
        geist = _r.choice([2, 2, 3])                            # so viele Takte bleibt sie ein Echo
        weg_([stern], 0.4, 1)
        tausch([stern], 1)
        if _r.random() < 0.6:                                   # … und zeigt erst nur ihre wichtigsten Töne
            wuchs([stern], 1, 45)
            wuchs([stern], 2, 75)
            wuchs([stern], 3, 100)
        plan.append((ab + 1, cmd_p(stern, "dly", max(dn, 0.85))))
        plan.append((ab + 1, cmd_p(stern, "rev", max(rn_, 0.6))))
        K = max(1 + geist + _r.choice([0, 1]), tempo_takte, 3)  # die Eins, auf der alles umschlägt
        fahre(stern, "vol", 0.0, 0.4 * vn[stern], 1, min(1 + 0.75 * geist, K - 1))
        fahre(stern, "dly", max(dn, 0.85), dn, K - 1, K)
        fahre(stern, "rev", max(rn_, 0.6), rn_, K - 1, K)
        fahre(stern, "vol", 0.4 * vn[stern], vn[stern], K - 1, K + 0.25)
        tops_morphen(2) if K >= 4 else None
        hallfahne([zweite], K - 1, echo=0.5, hall=0.5)
        weg_([zweite], K - 0.75, K)
        weg_([4], K - 0.4, K)
        tausch([4, zweite], K)
        glob(K)
        if not ruhig and _r.random() < 0.5:
            plan.append((ab + K - 1, g("build", 1)))
            plan.append((ab + K, g("build", 0)))
        kick_neu(K, anlauf=False)
        ein([4], K, K + 0.1)
        ein([zweite], K + _r.choice([0.5, 1]), K + 2.5)
        if K < 4:
            ende = tops_morphen(K + 1) + 0.5
            snare_neu(K + 1)
        else:
            snare_neu(K + 1)
            ende = K + 2.5
        w["bpm_bis"] = ab + K
    elif art == "uebergabe":
        # Übergabe: der neue Track schiebt sich von unten darunter – Becken, dann Bass und Kick (die Tonart rückt). Die alte Melodie
        # singt weiter, jetzt in der neuen Tonart über dem neuen Fundament, bekommt immer mehr Echo – und gibt an die neue ab.
        andere = 11 - stern_alt
        k = tops_morphen(1)
        K = max(k, tempo_takte, 3)
        hallfahne([andere], K - 1, echo=0.5, hall=0.5)
        weg_([andere], K - 0.75, K)
        weg_([4], K - 0.4, K)
        tausch([4, andere], K)
        glob(K)
        kick_neu(K, anlauf=False)
        ein([4], K, K + 0.1)
        ein([andere], K + 1, K + 2.5)
        snare_neu(K + 1)
        bleib = _r.choice([2, 2, 3])                            # so lange singt die alte Melodie noch über dem neuen Track
        da_ = float(alt["spuren"][stern_alt]["p"].get("dly", 0))
        fahre(stern_alt, "dly", da_, max(da_, 0.8), K, K + bleib - 0.5)
        fahre(stern_alt, "vol", va[stern_alt], 0.0, K + bleib - 0.75, K + bleib - 0.0625)
        tausch([stern_alt], K + bleib)
        ein([stern_alt], K + bleib, K + bleib + _r.choice([0.3, 0.75]))
        ende = K + bleib + 1.5
        w["bpm_bis"] = ab + K
    elif art == "wechselspiel":
        # Frage und Antwort: die neue zweite Stimme kommt dazu und wechselt sich taktweise mit der alten Melodie ab – ein Takt die
        # alte, ein Takt die neue (beide in der alten Tonart). Darunter wechseln die Becken. Nach vier Takten kommen neuer Bass,
        # neue Kick und die neue Melodie: aus dem Gespräch wird der neue Track.
        a_, b_ = stern_alt, 11 - stern_alt
        weg_([b_], 0.5, 1)
        tausch([b_], 1, leise=False)                            # (die Spur ist hier schon still; sie kommt gleich in voller Lautstärke an)
        runden_ = _r.choice([2, 2, 3])
        for i in range(runden_):                                # Takt 1, 3, (5): die neue Stimme antwortet · Takt 2, 4, (6): die alte Melodie
            stumm([a_], 1 + 2 * i, True)
            stumm([b_], 1 + 2 * i, False)
            stumm([a_], 2 + 2 * i, False)
            stumm([b_], 2 + 2 * i, True)
        tops_morphen(2)
        K = 1 + 2 * runden_
        weg_([a_], K - 0.4, K)
        weg_([4], K - 0.4, K)
        tausch([a_, 4], K)
        glob(K)
        if not ruhig and _r.random() < 0.6:
            plan.append((ab + K - 1, g("build", 1)))
            plan.append((ab + K, g("build", 0)))
        kick_neu(K, anlauf=False)
        stumm([b_], K, False)
        ein([4], K, K + 0.1)
        ein([a_], K, K + 0.4)
        snare_neu(K + 1)
        ende = K + 2
        w["bpm_bis"] = ab + K
    elif art in ("morph", "staffel"):
        # Morphen: jede Spur wechselt für sich, zu ihrem eigenen Zeitpunkt – dazwischen spielen alte und neue Spuren miteinander.
        # Reihenfolge, Abstand und die Art, wie eine Spur geht und kommt (Blende · Filter fährt zu und wieder auf · Echo-Fahne),
        # werden jedes Mal neu gewürfelt. Die Kick wechselt auf einer Eins: kurz weg, dann die neue mit Einschlag.
        tonart_neu = alt.get("grundton") != neu.get("grundton") or alt.get("skala") != neu.get("skala")
        ca = [float(alt["spuren"][t]["p"].get("cut", 1.0)) for t in range(M.NT)]
        cn = [float(neu["spuren"][t]["p"].get("cut", 1.0)) for t in range(M.NT)]
        if tonart_neu and _r.random() < 0.45:                   # neue Tonart: oft wechseln Bass, Melodie und Fläche im selben Moment …
            tonal = [[4, 5, 6]]
        else:                                                   # … sonst einzeln: alle Stimmen folgen der Tonart, sie rückt mit dem ersten Wechsel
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
                weise = _r.choice(["blende", "blende", "filter", "filter", "fahne", "noten", "noten"]) if gr != [1] else _r.choice(["blende", "fahne", "noten"])
                lang = _r.choice([0.5, 0.75, 1.0]) * (1.5 if ruhig else 1.0)
                mit_tonart = not glob_da and (any(t in TONAL for t in gr) if tonart_neu else 4 in gr)
                if not mit_tonart and k >= 2 and _r.random() < 0.3:      # diese Gruppe wechselt mitten im Takt, auf der „Drei“
                    kh = k - 0.5
                    weg_(gr, kh - min(lang, 0.75), kh)
                    w["zeit"].append((ab + kh, (lambda gr_=[t for t in gr if t not in bleibt]: _spuren_senden(app, gr_, w["m"], True))))
                    ein(gr, kh, kh + _r.choice([0.3, 0.5, 1.0]))
                    k += schritt_w if _r.random() < 0.8 else max(1, schritt_w - 1 + _r.choice([0, 2]))
                    continue
                if weise == "noten":                            # Ton um Ton: das alte Muster lichtet sich, das neue füllt sich
                    if k >= 3:
                        zerfall(gr, k - 2, 65)
                    zerfall(gr, k - 1, 35)
                    weg(gr, k - 0.3, k)
                elif weise == "fahne":
                    hallfahne(gr, max(0, k - 1), echo=_r.choice([0.5, 0.65]), hall=_r.choice([0.35, 0.6]))
                    weg(gr, k - min(lang, 0.5), k)
                elif weise == "filter":                         # der Filter der Spur fährt zu, erst ganz am Ende wird sie leise
                    for t in [t for t in gr if t not in bleibt]:
                        rampen.append((("p", t, "cut"), ca[t], ca[t] * 0.12, max(jetzt, ab + k - 1.0), ab + k - 0.05))
                    weg(gr, k - 0.35, k)
                else:
                    weg(gr, k - lang, k)
                tausch(gr, k)
                if not glob_da and (any(t in TONAL for t in gr) if tonart_neu else 4 in gr):
                    glob(k)
                    glob_da = True
                if weise == "noten":
                    wuchs(gr, k, 40)
                    wuchs(gr, k + 1, 70)
                    wuchs(gr, k + 2, 100)
                    ein(gr, k, k + 0.3)
                elif weise == "filter":                         # … und die neue Spur kommt dumpf herein und öffnet sich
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
    elif art == "aufbau":
        # Aufbau und Einschlag: Melodien verhallen, die Summe wird dünn und scharf, ein Wirbel schwillt an, die Kick setzt aus –
        # und auf der Eins steht der neue Track mit allem auf einmal da. Für alles Zupackende.
        L = max(_r.choice([4, 4, 6, 8]), tempo_takte + 1)
        hallfahne([5, 6], 0, echo=_r.choice([0.5, 0.7]), hall=0.6)
        weg_([5, 6], _r.choice([0, 0.5, 1]), L - 1)
        weg_([4], L - 2, L - 1)
        weg_(TOPS, L - 1.75 if _r.random() < 0.5 else L - 1.25, L - 1)
        tausch(TOPS + TONAL, L - 1)                             # alles Leise wechselt schon einen Takt vorher
        glob_ohne_filter(L - 1)
        if not extern:
            fahrt("filter", fa, 0.74, L - _r.choice([2, 2, 3]), L - 0.07)
            fahrt("fres", ra, max(ra, 0.5), L - 2, L - 0.07)
        plan.append((ab + L - _r.choice([1, 2]), g("build", 1)))
        if springt or (not ruhig and _r.random() < 0.12):       # Atempause: das letzte Viertel vor der Eins schweigt alles – dann der Einschlag
            aus([1], L - 0.45, L - 0.27)                        # (weich weggenommen, nicht abgeschnitten: sonst knackt es)
            aus([0], L - 0.6, L - 0.27)
            w["zeit"].append((ab + L - 0.27, g("build", 0)))
            tausch([1], L)
            tausch([0], L, leise=ruhig)
            if ruhig:
                ein([0], L, L + 0.5)
            schlag(L)
        else:
            weg_([1], L - 0.3, L)
            tausch([1], L)
            kick_neu(L)
        if springt:                                             # … und der neue Track kommt in seinem eigenen Tempo
            plan.append((ab + L, g("bpm", bpm_neu)))
        plan.append((ab + L, g("build", 0)))
        if extern:
            plan.append((ab + L, g("filter", fn)))
            plan.append((ab + L, g("fres", rn)))
        else:                                                   # der Filter springt nicht zurück, er schnappt in einem Achtel auf (ein Sprung knackt)
            fahrt("filter", 0.74, fn, L, L + 0.25)
            fahrt("fres", max(ra, 0.5), rn, L, L + 0.25)
        ein([1], L, L + 0.1)
        ein([4], L, L + 0.08)
        ein(TOPS, L, L + _r.choice([0.5, 1.0, 1.0]))            # Kick und Bass schlagen ein – Becken und Melodie wachsen nach
        ein([5, 6], L, L + _r.choice([1.0, 2.0, 2.0]))
        ende = L + 2
        w["bpm_bis"] = ab + L
    elif art == "wirbel":
        # Wirbel: Melodie und Fläche verhallen, dann zerhackt sich der letzte Takt immer schneller (1/4 → 1/8 → 1/16 → 1/32), die Summe
        # wird dabei dünn – und auf der Eins steht der neue Track da. Kurz und heftig: für Hi-Tech, Psycore, Hardtekk, Tekk.
        L = max(_r.choice([2, 3, 3, 4]), tempo_takte + 1)
        hallfahne([5, 6], 0, echo=0.6, hall=0.5)
        weg_([5, 6], 0, L - 1)
        tausch([5, 6], L - 1)
        stufen = _r.choice([[(1.0, 4), (0.5, 2), (0.25, 1), (0.125, 0.5)], [(1.0, 2), (0.5, 1), (0.25, 0.5)], [(0.5, 2), (0.25, 1), (0.125, 0.5)]])
        for vor_, laenge in stufen:
            w["zeit"].append((ab + L - vor_, g("stutter", laenge)))
        if not extern:
            fahrt("filter", fa, 0.74, L - 1, L - 0.07)
        weg_(TOPS + [1, 4], L - 0.3, L)
        tausch(TOPS + [1, 4], L)
        glob_ohne_filter(L)
        if springt:                                             # ein Achtel Stille, dann der neue Track in seinem Tempo
            aus([0], L - 0.35, L - 0.14)
            tausch([0], L, leise=ruhig)
            if ruhig:
                ein([0], L, L + 0.5)
            schlag(L)
            plan.append((ab + L, g("bpm", bpm_neu)))
        else:
            kick_neu(L, anlauf=False)
        plan.append((ab + L, g("stutter", 0)))
        if extern:
            plan.append((ab + L, g("filter", fn)))
            plan.append((ab + L, g("fres", rn)))
        else:                                                   # der Filter springt nicht zurück, er schnappt in einem Achtel auf (ein Sprung knackt)
            fahrt("filter", 0.74, fn, L, L + 0.25)
            plan.append((ab + L, g("fres", rn)))
        ein([1, 4], L, L + 0.08)
        ein(TOPS, L, L + _r.choice([0.3, 0.75, 1.0]))
        ein([5, 6], L, L + _r.choice([1.0, 2.0]))
        ende = L + 2
        w["bpm_bis"] = ab + L
    elif art == "bassdrop":
        # Bass-Tausch wie am DJ-Pult: zuerst kommen die neuen Becken über den alten Track, dann wird die Summe dünn (der alte
        # Bass verschwindet), und auf der Eins sitzen neue Kick und neuer Bass. Melodie und Fläche folgen danach.
        erste, zweite = _r.choice([([2, 3], [7]), ([7], [2, 3]), ([2], [3, 7])])
        weg_(erste, 0.5, 1)
        tausch(erste, 1)
        ein(erste, 1, 1.6)
        weg_(zweite, 1.5, 2)
        tausch(zweite, 2)
        ein(zweite, 2, 2.6)
        K = _r.choice([4, 4, 5])                                # die Eins des Tauschs
        hallfahne([5, 6], K - 2, echo=0.6, hall=0.5)
        weg_([5, 6], K - 2, K)
        weg_([4], K - 0.5, K)
        if not extern:
            fahrt("filter", fa, 0.8, K - 2, K - 0.07)
        if _r.random() < 0.6:
            plan.append((ab + K - 1, g("build", 1)))
        tausch(TONAL, K)
        glob_ohne_filter(K)
        kick_neu(K, anlauf=False)
        plan.append((ab + K, g("build", 0)))
        if extern:
            plan.append((ab + K, g("filter", fn)))
        else:
            fahrt("filter", 0.8, fn, K, K + 0.12)
        plan.append((ab + K, g("fres", rn)))
        ein([4], K, K + 0.08)
        weg_([1], K + 0.6, K + 1)
        tausch([1], K + 1)
        ein([1], K + 1, K + 1.3)
        mel = _r.choice([0.5, 1, 2])
        ein([6], K + mel, K + mel + 1.5)
        ein([5], K + mel + _r.choice([0, 1]), K + mel + 2)
        ende = K + mel + 2
        w["bpm_bis"] = ab + K
    elif art == "tunnel":
        # Filter-Tunnel: die ganze Summe taucht ab ins Dumpfe; dort unten wechselt eine Spur nach der anderen (man hört es kaum),
        # die Kick bleibt als Puls – dann öffnet sich der Filter über mehrere Takte und der neue Track kommt zum Vorschein.
        zu = _r.choice([1.5, 2, 2])
        tief = _r.choice([0.1, 0.14, 0.18])
        if not extern:
            fahrt("filter", fa, tief, 0, zu)
            fahrt("fres", ra, max(ra, 0.42), 0, zu)
        gruppen = _r.choice([[[2, 3], [7], TONAL, [1]], [[7], TONAL, [2, 3], [1]], [TONAL, [2, 3, 7], [1]], [[2, 3, 7], [1], TONAL]])
        k = int(math.ceil(zu))
        for gr in gruppen:
            weg_(gr, k - 0.5, k)
            tausch(gr, k)
            if gr is TONAL:
                glob_ohne_filter(k)
                ein([4], k, k + 0.3)
                ein([5, 6], k, k + 1)
            else:
                ein(gr, k, k + 0.5)
            k += 1
        k = max(k, tempo_takte)
        kick_neu(k, anlauf=False)
        auf = _r.choice([2, 3, 4])
        if not extern:
            fahrt("filter", tief, fn, k - _r.choice([0, 1]), k + auf)
            fahrt("fres", max(ra, 0.42), rn, k, k + auf)
        else:
            plan.append((ab + k, g("filter", fn)))
            plan.append((ab + k, g("fres", rn)))
        ende = k + auf + 0.5
        w["bpm_bis"] = ab + k
    elif art == "abbau":
        # Abbau und Neuaufbau: der alte Track löst sich Spur für Spur auf, bis nur noch seine Fläche im Hall steht; darunter
        # gleitet das Tempo. Dann wächst der neue: Fläche, Bass, Kick, Becken, Melodie. Lang – für Ruhiges und für weite Wege.
        raus = _r.choice([[[2], [3, 7], [1]], [[7], [2, 3], [1]], [[2, 3], [1], [7]], [[3, 7], [2], [1]]])
        # Spielt im alten Muster kaum Bass, Melodie oder Fläche, bliebe nach den Trommeln fast nichts im Hall stehen – ein Loch.
        # Dann halten Kick und Hat den Puls bis zum Tausch.
        am_ = alt["muster"][int(app.z[2]) % M.NPAT] if getattr(app, "z", None) else alt["muster"][int(alt.get("akt", 0)) % M.NPAT]
        traegt = sum(1 for t_ in (4, 5, 6) for s_ in am_["spuren"][t_] if s_) >= 8 and sum(va[t_] for t_ in (4, 5, 6)) >= 0.9
        # was den Puls hält, bis das Neue da ist: Trommeln, die in diesem Muster wirklich spielen (Kick, Hat, Perc, Snare –
        # im Break oft nur Perc und Snare); trägt das Tonale, reicht eine
        spielen = [t_ for t_ in (0, 2, 3, 1) if sum(1 for s_ in am_["spuren"][t_] if s_) >= 2]
        puls = spielen[:1] if traegt else spielen[:2]
        raus = [[t_ for t_ in gr if t_ not in puls] for gr in raus]
        raus = [gr for gr in raus if gr]
        k = 1
        for gr in raus:                                         # die Trommeln gehen, eine Gruppe je Takt
            weg_(gr, k - 1, k)
            tausch(gr, k)
            k += 1
        if 0 not in puls:                                       # (die Kick geht mit – es sei denn, sie hält gerade den Puls)
            weg_([0], k - 1, k)
            tausch([0], k)
        hallfahne([4, 5, 6], k - 1, echo=0.5, hall=0.8)
        steh = _r.choice([1, 1, 2])                             # so lange stehen Bass, Melodie und Fläche des alten Tracks allein im Hall
        k = max(k + steh, tempo_takte)
        if puls:                                                # der Puls trägt noch einen Takt über den Tausch hinweg, bis das Neue da ist
            weg_(puls, k + 0.5, k + 1)
            tausch(puls, k + 1)
        weg_([5, 6], k - 0.75, k)                               # erst ganz zuletzt leiser: ihre Hallfahne trägt über den Tausch
        weg_([4], k - 0.4, k)
        tausch(TONAL, k)
        glob(k, mit_tempo=springt)                              # (bei weitem Weg springt das Tempo hier: es stehen nur Bass und Fläche im Hall)
        rein = _r.choice(["flaeche", "flaeche", "bass"])        # womit der neue Track beginnt – beide sind gleich da, eines davon zuerst voll
        ein([6], k, k + (0.5 if rein == "flaeche" else 1.5))
        ein([4], k, k + (0.75 if rein == "flaeche" else 0.3))
        if ruhig:
            ein([0], k + 1, k + 2)
        else:                                                   # zupackend: die Kick kommt mit Einschlag
            plan.append((ab + k + 1, g("build", 1)))
            plan.append((ab + k + 2, cmd_p(0, "vol", vn[0])) if 0 not in bleibt else (ab + k + 2, lambda: None))
            plan.append((ab + k + 2, g("build", 0)))
            schlag(k + 2)
        erst, dann = _r.choice([([2, 3], [1, 7]), ([7], [1, 2, 3]), ([1, 2], [3, 7])])
        ein(erst, k + 2, k + 3)
        ein(dann, k + 3, k + 4)
        ein([5], k + _r.choice([3, 4]), k + 5.5)
        ende = k + 6
        w["bpm_bis"] = ab + k
    elif art == "kaskade":
        # Echo-Kaskade: lange Echos auf der Summe; von oben nach unten wirft sich eine Spur nach der anderen ins Echo und kommt
        # als neue trocken zurück, während die Fahne der alten noch ausklingt. Für Dub, Dub-Techno und alles Schwebende.
        plan.append((ab, g("dly_fb", _r.choice([0.78, 0.84]))))
        gruppen = _r.choice([[[7], [2, 3], [5, 6]], [[2, 3], [7], [5, 6]], [[5, 6], [7], [2, 3]], [[7], [5, 6], [2, 3]]])
        schritt_k = 2 if (ruhig and _r.random() < 0.5) else 1
        k = 1
        for gr in gruppen:
            hallfahne(gr, max(0, k - 1), echo=_r.choice([0.65, 0.8]), hall=_r.choice([0.3, 0.5]))
            weg_(gr, k - 0.6, k)
            if 5 in gr:                                         # mit Melodie und Fläche wechseln auch Bass und Tonart
                weg_([4], k - 0.5, k)
                tausch(TONAL, k)
                glob(k)
                ein([4], k, k + 0.4)
            else:
                tausch(gr, k)
            ein(gr, k, k + _r.choice([1, 1.5, 2]))
            k += schritt_k
        if not any(5 in gr for gr in gruppen):
            glob(k - 1)
        hallfahne([1], k - 1, echo=0.8, hall=0.3)
        weg_([1], k - 0.5, k)
        tausch([1], k)
        ein([1], k, k + 1)
        k = max(k + 1, tempo_takte)
        kick_neu(k)
        ende = k + 1.5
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
    gb_ = w.get("glob_bei")
    for k_ in gleit:                                            # Zerre, Hall, Echo … des neuen Tracks kommen nicht auf einen Schlag
        a_, b_ = float(alt["g"].get(k_, 0)), float(neu["g"].get(k_, 0))
        if gb_ is None:
            rampen.append((k_, a_, b_, jetzt, w["ende"]))
        else:
            rampen.append((k_, a_, b_, max(jetzt, ab + gb_ - 1), min(w["ende"], ab + gb_ + 1)))
    if w["gleiten"] and not extern and abs(w["bpm"][0] - ziel_bpm) > 0.5:
        rampen.append(("bpm", w["bpm"][0], ziel_bpm, jetzt, max(w["bpm_bis"], ab + 1)))
    if doppelt and not extern and w["gleiten"]:                 # am Ende vom halben/doppelten auf das wirkliche Tempo: derselbe Schlag, anders gezählt
        plan.append((w["bpm_bis"], g("bpm", float(neu["g"]["bpm"]))))
    w["gleiten"] = False                                        # (die Tempo-Rampe steht schon)


def fortschritt(app):
    """Wie weit ist der laufende Würfel-Übergang? → (Anteil 0…1, Name der Art, Takte noch) oder None, wenn keiner läuft"""
    w = getattr(app, "wue", None)
    if not w:
        return None
    ende = max(1, int(w.get("ende", 1)))
    z = getattr(app, "z", None)
    teil = (int(z[1]) % 16) / 16.0 if z else 0.0
    anteil = max(0.0, min(1.0, (w.get("takt", 0) + teil) / ende))
    return anteil, NAMEN.get(w.get("art", ""), w.get("art", "")).split(" – ")[0], max(0, ende - w.get("takt", 0))


def starten(app, alt, art=None, ziel=None):
    """alt = der Track, der gerade noch klingt · app.projekt = der neue. Legt den Plan fest; schritt() führt ihn aus.
    ziel: auf diese Variation hinüber (die Lied-Kette geht dort weiter) – sonst bleibt die, die gerade spielt."""
    neu = app.projekt
    app.zusatz_klaenge_laden()                                  # zweite Stimme und Extra-Spuren: ihre Klänge laden schon jetzt
    z = app.z
    m = int(z[2]) if z else alt.get("akt", 0)
    danach = None
    if ziel is not None and 0 <= ziel < M.NPAT and ziel != m and not M.muster_leer(neu["muster"][ziel]):
        # nicht sofort springen (das klang hart: der alte Track sprang mitten im Takt in eine andere Variation) – der Übergang
        # läuft auf der Variation, die gerade spielt; erst wenn er durch ist, geht es am Ende des Musters zur passenden Stelle
        if M.muster_leer(neu["muster"][m]):
            m = ziel
            app.ton.cmd(c="muster", m=m)
        else:
            danach = ziel
    if M.muster_leer(neu["muster"][m]):
        # die gerade spielende Variation gibt es im neuen Track nicht (z. B. eine eigene auf D1–D4): auf eine wechseln, die es
        # in beiden gibt – sonst spielt die Ton-Maschine nach dem Wechsel ein leeres Muster und es bleibt still
        m = neu["akt"] if not M.muster_leer(neu["muster"][neu["akt"]]) else next((i for i in range(M.NPAT) if not M.muster_leer(neu["muster"][i])), 0)
        app.ton.cmd(c="muster", m=m)
    neu["akt"] = m
    art = art or waehlen(alt, neu)
    app.wue_letzte = art
    app.ueb_zuletzt = {"art": art, "name": NAMEN.get(art, art), "von": alt.get("stil", ""), "von_name": alt.get("name", ""),
                       "nach": neu.get("stil", ""), "nach_name": neu.get("name", ""), "zeit": time.time()}    # für die Bewertung auf der Wurfkarte
    for t in range(M.NT):                                       # neue Klänge schon mal laden (stört die alten nicht)
        if neu["spuren"][t].get("eigen", "").startswith("frei/"):
            import klang
            slot = klang.frei_slot(neu["spuren"][t]["eigen"][5:])
            if slot is not None and slot not in app.geladen:
                app.geladen.add(slot)
                app.ton.cmd(c="sample", slot=slot, pfad=klang.frei_pfad(neu["spuren"][t]["eigen"][5:]))
    w = {"art": art, "m": m, "danach": danach, "takt": 0, "scharf": bool(z) and int(z[1]) % 16 < 14,   # ganz knapp vor der Eins gewürfelt: erst die übernächste zählt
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
    w["basis"], w["alt"], w["roh"] = _werte(neu), _werte(alt), {}   # womit der neue Track ankommt – Eingriffe des Nutzers sind Abweichungen davon
    app.wue = w
    for grenze, f in plan:
        if grenze == 0:
            _mit(app, w, f)
    dauer = w["ende"]
    app.melde(f"→ {neu['name']} · {neu.get('art', '')} · {neu['g']['bpm']:.0f} BPM · {M.tonart_text(neu)} · Übergang: {NAMEN[art]} ({dauer} Takt{'e' if dauer != 1 else ''})", 5)


def schritt(app):
    """Jedes Bild: Rampen fahren, kurz vor jeder Eins die fälligen Etappen schicken."""
    w, z = app.wue, app.z
    if not w or not z:
        return
    return _mit(app, w, _schritt, app, w, z)


def _schritt(app, w, z):
    if z[0] < 0.5:                                              # angehalten: den Rest sofort – aber nicht wegen eines einzelnen
        if not w.get("halt_seit"):                              # verrutschten Blicks auf den Zustand der Ton-Maschine: erst wenn sie
            w["halt_seit"] = time.monotonic()                   # eine Drittelsekunde lang „steht“ meldet, ist wirklich Stop
        if time.monotonic() - w["halt_seit"] < 0.33:
            return
        return fertig(app)
    w["halt_seit"] = None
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
    if w.get("basis") and abs((_jetzt(app, ("g", "bpm")) or 0) - float(w["basis"].get(("g", "bpm"), 0))) > 1e-6:
        w["rampen"] = [r_ for r_ in w["rampen"] if r_[0] != "bpm"]     # das Tempo hat der Nutzer selbst gestellt: es gleitet nicht mehr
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
    app._wue_ende = w                                           # Schlusswerte kommen frisch aus dem Projekt (mit allen Eingriffen)
    try:
        _mit(app, w, _live, app, _fertig, app, w, sauber)
    finally:
        app._wue_ende = None


def _fertig(app, w, sauber):
    if not sauber:
        app.alles_senden()
        return live_zurueck(app)                                # Aufbau/Break/Stotter hatte sich der Übergang geliehen
    t_ = app.ton
    z = app.z
    if w.get("danach") is not None:                             # jetzt erst an die passende Stelle des Lieds (am Ende des Musters)
        app.projekt["akt"] = w["danach"]
        t_.cmd(c="muster", m=w["danach"])
    elif z and M.muster_leer(app.projekt["muster"][int(z[2]) % M.NPAT]) and int(z[3]) < 0:
        t_.cmd(c="muster", m=app.projekt["akt"])               # Sicherheitsnetz: nie auf einem leeren Muster stehen bleiben
    if w.get("gelichtet"):                                      # ein Übergang hat Muster Ton um Ton aufgebaut: jetzt steht überall alles
        _dichte_senden(app, app.projekt, list(range(M.NT)), 100)
    if not w.get("zusatz_da"):                                  # die Melodie blieb festgehalten: zweite Stimme und Extra-Spuren kommen jetzt
        for m in range(M.NPAT):
            for b in M.befehle_lang(app.projekt, m):
                if b["st"] >= 1:
                    t_.cmd(**b)
        app.zweit_klang_laden()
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
