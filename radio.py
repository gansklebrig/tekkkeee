# -*- coding: utf-8 -*-
"""Radio (ab 1.66): Die Maschine spielt einen Wurf und würfelt in groben Abständen von selbst den nächsten – hinüber geht
es mit denselben Übergängen wie beim Würfeln von Hand (wechsel.py). Eine Stunde Musik, ohne eine Taste anzufassen.

Drei Teile, mehr ist es nicht:

  **Zeitgeber**  – takt() läuft in der Bildschleife mit (keine Fäden, keine Zeitgeber-Objekte). Er entscheidet nur, *wann*
                   gewechselt wird: nach Zeit, am Ende des laufenden Liedteils (Grundwert) oder nach einem vollen
                   Ketten-Durchlauf. Ist der Wechsel fällig und die Stelle passt, wird gewürfelt – sonst wartet er.
  **Vorbereiten** – ein Wurf dauert mehrere Sekunden; das darf man nie hören. Darum rechnet ein Hintergrund-Faden den
                   nächsten Wurf lange vorher fertig (VORLAUF_S vor dem Wechsel, mindestens aber sofort nach dem letzten
                   Wechsel). Scheitert er, läuft die Musik einfach weiter und beim nächsten Mal wird es neu versucht.
  **Sender**     – eine Stilauswahl mit Namen. Feste Sender (Alles, Psy, Dark Psy & Psycore, Tekk, Ruhig, Beat) und eigene,
                   die der Nutzer aus der gerade angekreuzten Auswahl anlegt. Namen vergibt die App (keine Tastatur).

Es wird nichts nachgebaut, was es schon gibt: gewürfelt wird über app.wuerfeln(stil, fertig=…), bewertet über
geschmack.py (Klänge, Stil + Art, Liedform, Charakter), behalten über die Set-Liste, übergeblendet über wechsel.py.
"""
import copy
import json
import random
import threading
import time

import geschmack

VORLAUF_S = 50.0            # so lange vor dem Wechsel steht der nächste Wurf schon fertig da
SPAET_S = 90.0              # so lange darf auf die musikalisch passende Stelle gewartet werden, dann wird trotzdem gewechselt
MINUTEN = [3, 5, 8, 12, 20]  # „alle … Minuten“ (Grundwert 5)
WANN = ["teil", "zeit", "kette"]
WANN_TEXT = {"teil": "am Ende des Liedteils", "zeit": "genau nach der Zeit", "kette": "nach jedem Ketten-Durchlauf"}
TEMPO = ["halten", "frei"]
TEMPO_TEXT = {"halten": "bleibt wie jetzt", "frei": "jeder Wurf bringt sein eigenes"}

# Die festen Sender. Der Nutzer legt eigene an (aus der angekreuzten Auswahl); Dark Psy, Tekk und Psycore sind ihm am
# wichtigsten – dafür gibt es einen eigenen festen Sender, der nur diese drei Richtungen spielt.
SENDER = [
    ("alles", "Alles", []),
    ("darkpsy", "Dark Psy · Psycore · Tekk", ["Dark Psy", "Psycore", "Tekk"]),
    ("psy", "Psy", ["Psytrance", "Psy-Bounce", "Dark Psy", "Psycore", "Hi-Tech"]),
    ("tekk", "Tekk", ["Tekk", "Hardtekk", "Techno", "Acid"]),
    ("ruhig", "Ruhig", ["Ambient-Techno", "Downtempo", "Dub", "Dub-Techno", "Synthwave", "Darkwave"]),
    ("beat", "Beat", ["Hip-Hop", "Dubstep", "Glitch-Hop"]),
]
GRUND = {"radio_sender": "alles", "radio_min": 5, "radio_wann": "teil", "radio_tonart": True,
         "radio_tempo": "halten", "radio_nur_gut": False, "radio_eigene": []}


# ---------------------------------------------------------------------------------------------------------
# Sender
# ---------------------------------------------------------------------------------------------------------
def eigene(e):
    """Die selbst angelegten Sender aus den Einstellungen – robust gegen alles, was dort stehen könnte."""
    raus = []
    for x in (e.get("radio_eigene") or []):
        if isinstance(x, dict) and isinstance(x.get("stile"), list) and x.get("name"):
            raus.append(("eigen:" + str(x["name"]), str(x["name"]), [str(s) for s in x["stile"]]))
    return raus[:12]


def liste(e):
    """Alle Sender: die festen, dann die eigenen → [(schluessel, name, [stile])]"""
    return list(SENDER) + eigene(e)


def sender(e, schluessel=None):
    """→ (schluessel, name, [stile]) des gewählten Senders (unbekannt: „Alles“)"""
    s = schluessel if schluessel is not None else e.get("radio_sender", "alles")
    for x in liste(e):
        if x[0] == s:
            return x
    return SENDER[0]


def sender_weiter(e, d=1):
    """Einen Sender weiter/zurück (ringsum) → der neue Sender"""
    alle = liste(e)
    i = next((i for i, x in enumerate(alle) if x[0] == e.get("radio_sender", "alles")), 0)
    e["radio_sender"] = alle[(i + (1 if d > 0 else -1)) % len(alle)][0]
    return sender(e)


def stile_des_senders(e, alle_stile, schluessel=None):
    """Die Stile, aus denen dieser Sender würfelt (leer = alle, die es gibt)."""
    st = [s for s in sender(e, schluessel)[2] if s in alle_stile]
    return st or list(alle_stile)


def name_erfinden(stile, schon):
    """Namen vergibt die App selbst – nie eine Texteingabe am Gerät. Aus bis zu drei Stilen, sonst durchnummeriert."""
    kurz = [s.replace("-Techno", "").replace("Techno", "Techno") for s in stile[:3]]
    name = " · ".join(kurz) + (" …" if len(stile) > 3 else "")
    if not name:
        name = "Sender"
    namen = {n for _, n, _ in schon}
    if name not in namen:
        return name
    for i in range(2, 40):
        if f"{name} {i}" not in namen:
            return f"{name} {i}"
    return name + " " + str(int(time.time()) % 1000)


def sender_anlegen(e, stile):
    """Einen eigenen Sender aus der angekreuzten Auswahl anlegen → (schluessel, name) oder None (nichts angekreuzt)."""
    stile = [s for s in stile if s]
    if not stile:
        return None
    vorhanden = eigene(e)
    for k, n, st in vorhanden:
        if sorted(st) == sorted(stile):
            e["radio_sender"] = k
            return k, n                                  # gibt es schon: einfach wiederfinden statt doppelt anlegen
    name = name_erfinden(stile, liste(e))
    e.setdefault("radio_eigene", [])
    e["radio_eigene"] = (e["radio_eigene"] or [])[:11] + [{"name": name, "stile": list(stile)}]
    e["radio_sender"] = "eigen:" + name
    return "eigen:" + name, name


def sender_loeschen(e, schluessel):
    if not str(schluessel).startswith("eigen:"):
        return False
    name = str(schluessel)[6:]
    e["radio_eigene"] = [x for x in (e.get("radio_eigene") or []) if not (isinstance(x, dict) and x.get("name") == name)]
    if e.get("radio_sender") == schluessel:
        e["radio_sender"] = "alles"
    return True


# ---------------------------------------------------------------------------------------------------------
# Zustand
# ---------------------------------------------------------------------------------------------------------
def zustand(app):
    """Der Zustand des Radios am App-Objekt (wird beim ersten Zugriff angelegt)."""
    z = getattr(app, "radio", None)
    if z is None:
        z = app.radio = {"an": False, "seit": 0.0, "faellig": 0.0, "fest": False, "naechster": None, "gen": 0,
                         "rechnet": False, "wuerfe": 0, "kette_runden": 0, "kette_pos": -1, "faellig_seit": None,
                         "fehler": 0, "letzter_stil": "", "hinweis": ""}
    return z


def an(app):
    return bool(zustand(app)["an"])


def minuten(e):
    v = e.get("radio_min", 5)
    try:
        v = int(v)
    except (TypeError, ValueError):
        v = 5
    return v if v in MINUTEN else 5


def wann(e):
    w = e.get("radio_wann", "teil")
    return w if w in WANN else "teil"


def tempo_art(e):
    t = e.get("radio_tempo", "halten")
    return t if t in TEMPO else "halten"


def starten(app, melden=True):
    """Radio an: ab jetzt läuft die Uhr, der nächste Wurf wird sofort im Hintergrund vorbereitet."""
    z = zustand(app)
    z.update(an=True, seit=time.monotonic(), fest=False, faellig_seit=None, kette_runden=0,
             kette_pos=getattr(app, "kette_pos", -1), letzter_stil=app.projekt.get("stil", ""))
    z["faellig"] = z["seit"] + minuten(app.e) * 60.0
    vorbereiten(app)
    if melden:
        app.melde(f"Radio an · Sender {sender(app.e)[1]} · neuer Wurf {WANN_TEXT[wann(app.e)]}"
                  + (f" (alle {minuten(app.e)} min)" if wann(app.e) != "kette" else ""), 4)
    app.dirty()


def ausschalten(app, melden=True):
    z = zustand(app)
    z.update(an=False, naechster=None, faellig_seit=None, fest=False)
    if melden:
        app.melde("Radio aus – der laufende Track bleibt", 2.5)
    app.dirty()


def umschalten(app):
    (ausschalten if an(app) else starten)(app)


def festhalten(app):
    """Den laufenden Wurf festhalten: das Radio schaltet nicht weiter, bis er wieder freigegeben wird."""
    z = zustand(app)
    z["fest"] = not z["fest"]
    if not z["fest"]:
        z["seit"] = time.monotonic()
        z["faellig"] = z["seit"] + minuten(app.e) * 60.0
        z["faellig_seit"] = None
    app.melde("Wurf festgehalten – das Radio schaltet nicht weiter" if z["fest"] else "Wurf freigegeben – das Radio läuft weiter", 2.5)
    app.dirty()


def rest(app):
    """Sekunden bis zum Wechsel (None: läuft nicht, hält fest oder wartet auf die Kette)."""
    z = zustand(app)
    if not z["an"] or z["fest"]:
        return None
    if wann(app.e) == "kette":
        return None
    return max(0.0, z["faellig"] - time.monotonic())


def rest_text(app):
    z = zustand(app)
    if not z["an"]:
        return "aus"
    if z["fest"]:
        return "festgehalten"
    if wann(app.e) == "kette":
        return "am Ende des Durchlaufs"
    r = rest(app)
    if r is None:
        return "–"
    if z.get("faellig_seit") is not None:
        return "gleich – am Ende des Liedteils"
    return f"{int(r) // 60}:{int(r) % 60:02d}"


def naechster_text(app):
    """Was als Nächstes kommt – steht es schon fertig bereit, mit Namen; sonst, woran gerade gerechnet wird."""
    z = zustand(app)
    n = z.get("naechster")
    if n:
        return f"{n['name']} · {n['stil']} · {n['art']} · {n['bpm']:.0f} BPM · {n['tonart']}"
    if z.get("rechnet"):
        return "wird vorbereitet …"
    return "kommt gleich"


# ---------------------------------------------------------------------------------------------------------
# Vorbereiten – im Hintergrund, lange bevor der Wurf dran ist
# ---------------------------------------------------------------------------------------------------------
def stil_waehlen(app, zuletzt=""):
    """Einen Stil aus dem Sender ziehen – möglichst nicht denselben wie eben."""
    import generator
    st = stile_des_senders(app.e, generator.STIL_NAMEN)
    frei = [s for s in st if s != zuletzt] or st
    gew = [max(0.05, geschmack.art_gewicht(s, "Klassisch") if app.e.get("radio_nur_gut") else 1.0) for s in frei]
    return random.Random().choices(frei, gew)[0]


def _punkte(p):
    """Wie gut gefällt dieser Wurf nach allem, was bisher bewertet wurde? (grob: Klänge + Stil/Art + Liedform + Charakter)"""
    s = geschmack.laden()
    kl = [k for k in (geschmack.kennung_fuer(sp) for sp in p.get("spuren", [])) if k]
    if any(k in s["raus"] for k in kl):
        return -99.0                                      # ein verbannter Klang: auf keinen Fall
    wert = sum(float(s["punkte"].get(k, 0.0)) for k in kl)
    stil = p.get("stil", "")
    wert += 2.0 * (geschmack.art_gewicht(stil, p.get("art", "")) - 1.0)
    wert += 2.0 * (geschmack.track_gewicht("struktur", stil, p.get("form", "")) - 1.0)
    wert += 2.0 * (geschmack.charakter_gewicht(stil, p.get("charakter", "")) - 1.0)
    return wert


def _bauen(app, alt, stil_, art_, grund_, skala_, bpm_, nur_gut):
    """Der eigentliche Wurf – läuft im Hintergrund-Faden. Gibt (projekt, art) zurück oder wirft."""
    import generator
    try:                                                  # (ab 1.104) Probehören: ein eigener Prozess wählt den besten aus mehreren
        import auslese
        if auslese.stufe(app) != "aus" and not app.auftritt_laeuft():
            a = auslese.auftrag(app, stil_, art_, grund_, skala_, bpm_)
            a["klang"] = a["klang"] and not auslese.erlaubt(app)
            d = auslese.rechnen(a, lambda d_: None, grenze_s=60.0)
            if d:
                f = auslese._fertig(d)
                if not nur_gut or _punkte(f["projekt"]) >= 0.0:
                    return f["projekt"], f["art"]
    except Exception as ex:
        print("Radio: Probehören:", repr(ex))
    if art_ == "Gemischt":
        art_ = generator.art_waehlen(stil=stil_)
    versuche = 3 if nur_gut else 1
    bestes = None
    for i in range(versuche):
        p = generator.erzeugen(stil_, projekt=alt, art=art_, grundton=grund_, skala=skala_, bpm=bpm_)
        if not nur_gut:
            return p, art_
        w = _punkte(p)
        if bestes is None or w > bestes[1]:
            bestes = (p, w)
        if w >= 0.0:
            return p, art_
    return bestes[0], art_


def vorbereiten(app, zwingen=False):
    """Den nächsten Wurf im Hintergrund rechnen lassen. Läuft schon einer oder liegt schon einer bereit: nichts tun."""
    z = zustand(app)
    if z.get("naechster") and not zwingen:
        return
    if zwingen:
        z["gen"] = z.get("gen", 0) + 1                    # was gerade gerechnet wird, gilt nicht mehr (anderer Sender, andere Tonart)
        z["naechster"] = None
    if z.get("rechnet"):
        return
    try:
        import generator
        e = app.e
        stil_ = stil_waehlen(app, z.get("letzter_stil") or app.projekt.get("stil", ""))
        art_ = app.art()
        alt = copy.deepcopy(app.projekt)                  # der Faden rechnet auf einer Kopie – am laufenden Track wird nichts angefasst
        vorgabe = app.handpan_vorgabe(stil_, art_ if art_ != "Gemischt" else "Klassisch")
        if vorgabe:                                       # die Handpan gibt die Tonart vor (geht vor „Tonart halten“)
            grund_, skala_ = vorgabe[0], vorgabe[1]
        elif e.get("radio_tonart", True):                 # Tonart halten: er spielt eine Stunde Handpan dazu
            grund_, skala_ = alt.get("grundton", 0), alt.get("skala")
        else:
            grund_, skala_ = generator.naechste_tonart(alt.get("grundton", 0), alt.get("skala", "Moll"),
                                                       generator.skalen_fuer(stil_, art_ if art_ != "Gemischt" else "Klassisch"))
        bpm_ = float(alt["g"]["bpm"]) if tempo_art(e) == "halten" else app.wurf_bpm_ziel(alt)
        nur_gut = bool(e.get("radio_nur_gut"))
    except Exception as ex:                               # nie die Oberfläche anhalten – beim nächsten Mal noch einmal
        print("Radio vorbereiten:", repr(ex))
        z["fehler"] += 1
        return
    z["rechnet"] = True
    gen = z.get("gen", 0)

    def lauf():
        try:
            p, art2 = _bauen(app, alt, stil_, art_, grund_, skala_, bpm_, nur_gut)
            import modell as M
            if z.get("gen", 0) != gen:                    # inzwischen hat sich die Vorgabe geändert: dieser Wurf zählt nicht mehr
                return
            z["naechster"] = {"projekt": p, "stil": stil_, "art": art2, "grundton": grund_, "skala": skala_,
                              "vorgabe": vorgabe, "name": p.get("name", "Track"), "bpm": float(p["g"]["bpm"]),
                              "tonart": M.tonart_text(p), "charakter": p.get("charakter", ""), "form": p.get("form", "")}
            z["fehler"] = 0
        except Exception as ex:                           # Würfeln schiefgegangen: die Musik läuft weiter, gleich wird es neu versucht
            print("Radio: Wurf gescheitert:", repr(ex))
            z["naechster"] = None
            z["fehler"] = z.get("fehler", 0) + 1
        finally:
            z["rechnet"] = False
            if z.get("gen", 0) != gen and z["an"]:        # die Vorgabe hat sich geändert: gleich noch einmal mit der neuen
                try:
                    vorbereiten(app)
                except Exception:
                    pass
            try:
                app.dirty()
            except Exception:
                pass
    z["faden"] = threading.Thread(target=lauf, daemon=True, name="tm-radio")
    z["faden"].start()


# ---------------------------------------------------------------------------------------------------------
# Zeitgeber – läuft in der Bildschleife mit
# ---------------------------------------------------------------------------------------------------------
def _stelle_passt(app, z_ton, spaet):
    """Sitzt der Wechsel hier musikalisch? („am Ende des Liedteils“ = letzter Takt des Ketten-Eintrags, kurz vor der Eins)"""
    if spaet:
        return True                                       # zu lange gewartet: lieber jetzt als gar nicht
    if not z_ton or z_ton[0] < 0.5:
        return True                                       # es läuft nichts: sofort (der Wurf wird dann ohne Übergang gesetzt)
    s = int(z_ton[1]) % 16
    if not (12 <= s <= 13):                               # kurz vor der Eins – genau da setzt auch wechsel.py an
        return False
    kette = app.projekt.get("kette") or []
    if app.e.get("lied") and kette and getattr(app, "kette_pos", -1) >= 0:
        return int(getattr(app, "kette_rest", 1)) <= 1    # letzter Durchlauf dieses Liedteils
    return int(z_ton[18]) % 4 == 3                        # ohne Lied: am Ende der Vierer-Phrase


def _kette_runde(app, z):
    """Ist ein voller Ketten-Durchlauf vorbei? (die Ketten-Stelle ist auf 0 zurückgesprungen)"""
    pos = getattr(app, "kette_pos", -1)
    alt = z.get("kette_pos", -1)
    z["kette_pos"] = pos
    return pos == 0 and alt > 0


def takt(app, jetzt=None, z_ton=None):
    """Jedes Bild: Uhr prüfen, rechtzeitig vorbereiten, zur passenden Stelle wechseln. Darf nie blockieren und nie werfen."""
    z = zustand(app)
    if not z["an"]:
        return False
    jetzt = time.monotonic() if jetzt is None else jetzt
    z_ton = app.z if z_ton is None else z_ton
    if wann(app.e) == "kette" and _kette_runde(app, z):
        z["kette_runden"] += 1
    if z["fest"] or app.dauertest_laeuft():
        return False
    if getattr(app, "wue", None) or getattr(app, "ueb", None) or getattr(app, "sprung", None):
        return False                                      # ein Übergang läuft noch: der nächste wartet
    if wann(app.e) == "kette":
        faellig = z["kette_runden"] >= 1 and bool(app.e.get("lied") and (app.projekt.get("kette") or []))
        if not faellig and z["kette_runden"] < 1 and jetzt - z["seit"] > max(minuten(app.e) * 60.0, 180.0) * 2:
            faellig = True                                # kein Lied, keine Kette: nach der doppelten Zeit trotzdem (keine Sackgasse)
    else:
        faellig = jetzt >= z["faellig"]
    if jetzt >= z["faellig"] - VORLAUF_S or faellig:
        vorbereiten(app)                                  # rechtzeitig – ein Wurf dauert mehrere Sekunden
    if not faellig:
        return False
    if z.get("faellig_seit") is None:
        z["faellig_seit"] = jetzt
    spaet = (jetzt - z["faellig_seit"]) > SPAET_S or wann(app.e) == "zeit"
    if not z.get("naechster"):
        if z.get("rechnet"):
            return False                                  # noch nicht fertig gerechnet: die Musik läuft weiter
        if spaet and z.get("fehler", 0) >= 3:             # dreimal gescheitert: weiterzählen, nicht festhängen
            _neu_zaehlen(app, z, jetzt)
        vorbereiten(app)
        return False
    if not _stelle_passt(app, z_ton, spaet):
        return False
    return schalten(app)


def _neu_zaehlen(app, z, jetzt=None):
    jetzt = time.monotonic() if jetzt is None else jetzt
    z["seit"] = jetzt
    z["faellig"] = jetzt + minuten(app.e) * 60.0
    z["faellig_seit"] = None
    z["kette_runden"] = 0
    z["kette_pos"] = getattr(app, "kette_pos", -1)


def schalten(app, melden=True):
    """Jetzt auf den vorbereiteten Wurf hinüber (oder, wenn keiner da ist, ganz normal würfeln)."""
    z = zustand(app)
    n = z.get("naechster")
    z["naechster"] = None
    try:
        if n:
            z["letzter_stil"] = n["stil"]
            app.wuerfeln(n["stil"], fertig=n)
        else:
            stil_ = stil_waehlen(app, z.get("letzter_stil"))
            z["letzter_stil"] = stil_
            app.wuerfeln(stil_)
        z["wuerfe"] += 1
        z["fehler"] = 0
    except Exception as ex:                               # beim Würfeln abgestürzt: das laufende Lied läuft weiter
        print("Radio: Wechsel gescheitert:", repr(ex))
        z["fehler"] = z.get("fehler", 0) + 1
    _neu_zaehlen(app, z)
    vorbereiten(app)                                      # gleich den übernächsten vorbereiten
    app.dirty()
    return True


def weiter(app):
    """„Nächster“ von Hand: sofort umschalten (der vorbereitete Wurf wird genommen, wenn er fertig ist)."""
    if not an(app):
        return starten(app)
    zustand(app)["fest"] = False
    schalten(app)
    app.melde("Nächster Wurf …", 2)


# ---------------------------------------------------------------------------------------------------------
# Bewerten – hängt sich ins vorhandene Geschmackssystem (geschmack.py), baut kein zweites
# ---------------------------------------------------------------------------------------------------------
def bewerten(app, gut):
    """Daumen im Radio: Klänge und Stil + Art wie bisher (wurf_bewerten), dazu Liedform und Charakter dieses Wurfs.
    „raus“ schaltet gleich weiter – dafür ist es ja da."""
    if app.dauertest_sperrt("Bewerten"):
        return
    p = app.projekt
    stil = p.get("stil", "")
    try:
        geschmack.track("struktur", geschmack.track_merkmale(p), 1 if gut else -1,
                        [k for k in (geschmack.kennung_fuer(sp) for sp in p.get("spuren", [])) if k])
        geschmack.charakter_punkt(stil, p.get("charakter", ""), 1 if gut else -1)
    except Exception as ex:
        print("Radio bewerten:", repr(ex))
    if gut:
        app.wurf_bewerten(True)
        app.melde(f"Gut – gemerkt: {stil} · {p.get('charakter', '')} · {p.get('form', '')} kommen öfter", 3)
        return
    marke = (p.get("name"), p.get("saat"))                 # „raus“: merken wie bisher, dann sofort weiter (ohne zweites Würfeln)
    try:
        klaenge = [k for k in (geschmack.kennung_fuer(sp) for sp in p.get("spuren", [])) if k]
        geschmack.wurf(klaenge, stil, p.get("art", "Klassisch"), False)
        geschmack.notieren("wurf schlecht", p)
        app.wurf_bewertet = (marke, False)
        app.geschmack_geaendert = time.monotonic()
    except Exception as ex:
        print("Radio bewerten:", repr(ex))
    app.melde("Raus – gemerkt. Nächster Wurf …", 2.5)
    zustand(app)["fest"] = False
    schalten(app, melden=False)


def behalten(app):
    """Den laufenden Wurf behalten – er geht in die Set-Liste (dieselbe wie ZS3 + MIXER), damit er nicht verloren geht."""
    app.set_merken()


# ---------------------------------------------------------------------------------------------------------
# Für die Oberfläche
# ---------------------------------------------------------------------------------------------------------
def kopf(app):
    """→ (Titel, Zeilen) für die Radio-Ansicht: was läuft, wie lange noch, was kommt."""
    p = app.projekt
    import modell as M
    z = zustand(app)
    laeuft = [("Stil", p.get("stil", "")), ("Charakter", p.get("charakter", "") or "–"),
              ("Liedform", p.get("form", "") or "–"), ("Tonart", M.tonart_text(p)),
              ("Tempo", f"{float(p['g']['bpm']):.0f} BPM")]
    return p.get("name", "Track"), laeuft, rest_text(app), naechster_text(app), sender(app.e)[1], z


def stand(app):
    """Kurzfassung für die Fernbedienung und die Tests."""
    z = zustand(app)
    return {"an": bool(z["an"]), "fest": bool(z["fest"]), "sender": sender(app.e)[1], "rest": rest(app),
            "rest_text": rest_text(app), "naechster": naechster_text(app), "wuerfe": z["wuerfe"],
            "wann": wann(app.e), "minuten": minuten(app.e), "tonart": bool(app.e.get("radio_tonart", True)),
            "tempo": tempo_art(app.e), "nur_gut": bool(app.e.get("radio_nur_gut"))}


def json_stand(app):
    return json.dumps(stand(app), ensure_ascii=False)
