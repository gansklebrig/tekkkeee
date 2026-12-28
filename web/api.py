# -*- coding: utf-8 -*-
"""
Tekk-Maschine für Android – Brücke zwischen der Touch-Oberfläche (JavaScript) und dem Würfel der Tekk-Maschine.

Würfel, Presets und Projekt-Modell (generator.py, presets.py, modell.py, klang.py, geschmack.py) sind dieselben Dateien
wie auf dem Zynthian und laufen hier unverändert (mit Pyodide). Diese Datei reicht nur Aufrufe durch:
    ruf("name", "[json-argumente]")  →  "json-antwort"
Das Projekt selbst lebt in der Oberfläche; jede Funktion bekommt, was sie braucht, und gibt zurück, was sich geändert hat.
"""
import json
import os
import sys
import types

os.environ["TM_DATEN"] = "/daten"
if "numpy" not in sys.modules:                     # klang.py rechnet auf dem Zynthian Klänge mit numpy aus – hier sind sie fertig dabei
    sys.modules["numpy"] = types.ModuleType("numpy")

import generator                                   # noqa: E402
import geschmack                                   # noqa: E402
try:                                               # Vielfalt (Kern ab 1.59): Gedächtnis der letzten Würfe, Überraschungen
    import charakter                               # noqa: E402,F401
    import gedaechtnis                             # noqa: E402
    import ueberraschung                           # noqa: E402
except ImportError:                                # pragma: no cover (älterer Kern ohne die Dateien)
    charakter = gedaechtnis = ueberraschung = None
import klang                                       # noqa: E402
import mastering                                   # noqa: E402

# Am Handy 2 dB lauter als am Zynthian (ab 1.79) – das sind 26 % mehr. Der Zynthian geht mit Reserve in den Band-Mischer, das Handy
# spielt direkt in Kopfhörer oder Box. Übersteuern kann nichts: Der Begrenzer hält −1 dB, tests/uebersteuerung_test.py im Zweig
# main misst alle Stile mit genau diesen Werten. (Club nur 1 dB: das war schon die lauteste Stufe.)
HANDY_LAUTER = {"zuhause": 2.0, "auftritt": 2.0, "club": 1.0}
mastering.LAUTHEIT = [(k, n, v + HANDY_LAUTER.get(k, 0.0)) for k, n, v in mastering.LAUTHEIT]
mastering.LAUT_WERT = {k: v for k, _, v in mastering.LAUTHEIT}
import modell as M                                 # noqa: E402
import presets as PR                               # noqa: E402
import pads                                        # noqa: E402
import regie                                       # noqa: E402
import wechsel                                     # noqa: E402


def _geschmack_sichern():
    """ohne Fäden (die gibt es im Browser nicht): gleich schreiben – die Oberfläche hebt den Stand dauerhaft auf"""
    try:
        os.makedirs("/daten", exist_ok=True)
        with open("/daten/geschmack.json", "w", encoding="utf-8") as f:
            json.dump(geschmack.laden(), f, ensure_ascii=False)
    except OSError:
        pass


geschmack._sichern = _geschmack_sichern


def _kurz(k):
    return k[5:].split(" ", 1)[1] if k.startswith("frei/") else k.split("/")[1]


def _regler(tabelle):
    return {k: {"name": v[0], "min": v[1], "max": v[2], "schritt": v[3]} for k, v in tabelle.items()}


def info():
    faecher = [{"titel": "Synth", "klaenge": [[n, "synth/" + n] for n in PR.SYNTH_KLAENGE]}]
    for g, titel in klang.GRUPPEN:
        ks = klang.auswahl(g)
        if ks:
            faecher.append({"titel": titel, "gruppe": g, "klaenge": [[_kurz(k), k] for k in ks]})
    return {
        "stile": generator.STIL_NAMEN, "arten": generator.ART_NAMEN, "arten_text": generator.ARTEN,
        "muster_titel": generator.MUSTER_TITEL, "skalen": M.SKALEN, "noten": M.NOTEN, "wellen": M.WELLEN, "akkorde": M.AKKORDE,
        "dly_zeiten": M.DLY_ZEITEN, "muster_namen": M.MUSTER_NAMEN, "stotter": M.STOTTER, "masken": M.MASKEN,
        "fx2_arten": M.FX2_ARTEN, "folge_schritte": M.FOLGE_SCHRITTE, "P": M.P, "G": M.G,
        "spur_regler": _regler(M.SPUR_REGLER), "global_regler": _regler(M.GLOBAL_REGLER),
        "seiten_sample": M.SEITEN_SAMPLE, "seiten_synth": M.SEITEN_SYNTH, "auto_nicht": sorted(M.AUTO_NICHT),
        "faecher": faecher, "werk": PR.WERK_NAMEN, "werk_klaenge": klang.NAMEN, "frei_ab": klang.FREI_AB,
        "p_standard": M.P_STANDARD, "g_standard": M.G_STANDARD,
    }


def neu():
    return M.neues_projekt()


def wuerfeln(alt, stil, art, bpm=0, methode=None, zweit=None, grundton=None, skala=None, extras=None, extra_db=0):
    """Ein kompletter neuer Track. Festgehaltene Spuren bleiben; hängt eine tonale dabei, bleibt auch die Tonleiter.
    methode/zweit (Kern ab 1.44): Spielmethode der Melodie (kurz · bogen) und zweite Stimme (aus · drop · immer) für diesen Track.
    grundton/skala (ab 1.72): Tonart vorgeben – das Radio hält damit die Tonart über viele Würfe (für die Handpan)."""
    fest = [x for x in (alt or {}).get("fest", []) if 0 <= x < M.NT]
    tonal = bool(alt and any(x in (4, 5, 6) for x in fest))
    p = generator.erzeugen(stil, projekt=alt, art=art,
                            grundton=(int(grundton) % 12 if grundton is not None and not tonal else None),
                            skala=(alt.get("skala") if tonal else (skala if skala in M.SKALEN else None)),
                            bpm=float(bpm) if bpm else None)
    if fest:
        generator.festhalten(p, alt, fest)
        if 5 in fest and hasattr(generator, "spielweisen"):
            generator.spielweisen(p)                # die festgehaltene Melodie bekommt Bogen und zweite Stimme neu
        elif hasattr(generator, "komposition_setzen"):
            generator.komposition_setzen(p)
    if hasattr(M, "SPIELMETHODEN"):
        p["spielmethode"] = methode if methode in M.SPIELMETHODEN else "bogen"
        p["zweitstimme"] = zweit if zweit in M.ZWEITSTIMME else "drop"
    if hasattr(M, "EXTRA_STUFEN"):                  # Extra-Spuren (Kern ab 1.101): aus · wenig · voll (= wechselnd nach Plan)
        p["extras"] = extras if extras in M.EXTRA_STUFEN else "voll"
        p["extra_db"] = max(-9, min(6, int(extra_db or 0)))
    return p


def naechste_tonart(grund, skala, stil, art="Klassisch"):
    """Beim Weiterwürfeln durch die Tonarten wandern – nur in Sprüngen, die zur laufenden passen (wie am Zynthian).
    → [Grundton, Leiter]"""
    try:
        erlaubt = generator.skalen_fuer(stil, art if art and art != "Gemischt" else "Klassisch")
    except Exception:
        erlaubt = ["Moll"]
    g, s_ = generator.naechste_tonart(int(grund) % 12, skala or "Moll", erlaubt)
    return [g, s_]


def radio_bewerten(p, gut):
    """Daumen im Radio: Klänge und Stil + Art wie beim ganzen Wurf, dazu Liedform und Track-Charakter dieses Wurfs.
    Hängt sich ins vorhandene Geschmackssystem – es gibt kein zweites."""
    klaenge = [k for k in (spur_kennung(p, t) for t in range(M.NT)) if k]
    stil = p.get("stil", "")
    d = 1 if gut else -1
    geschmack.wurf(klaenge, stil, p.get("art", "Klassisch"), bool(gut))
    try:
        geschmack.track("struktur", geschmack.track_merkmale(p), d, klaenge)
    except Exception:
        pass
    try:                                           # (Kern ab 1.66) der Charakter des Wurfs lernt mit
        geschmack.charakter_punkt(stil, p.get("charakter", ""), d)
    except AttributeError:
        pass
    return {"text": (f"Gut – gemerkt: {stil} · {p.get('charakter', '')} · {p.get('form', '')} kommen öfter" if gut
                     else "Raus – gemerkt. Nächster Wurf …"),
            "geschmack": geschmack.laden(), "eintrag": _eintrag("wurf gut" if gut else "wurf schlecht", p)}


def radio_punkte(p):
    """Wie gut gefällt dieser Wurf nach allem, was bisher bewertet wurde? (Einstellung „nur was gefällt“)
    −99 = ein verbannter Klang ist darin."""
    s = geschmack.laden()
    klaenge = [k for k in (spur_kennung(p, t) for t in range(M.NT)) if k]
    if any(k in s.get("raus", []) for k in klaenge):
        return -99.0
    wert = sum(float(s.get("punkte", {}).get(k, 0.0)) for k in klaenge)
    stil = p.get("stil", "")
    wert += 2.0 * (geschmack.art_gewicht(stil, p.get("art", "")) - 1.0)
    wert += 2.0 * (geschmack.track_gewicht("struktur", stil, p.get("form", "")) - 1.0)
    try:
        wert += 2.0 * (geschmack.charakter_gewicht(stil, p.get("charakter", "")) - 1.0)
    except AttributeError:
        pass
    return wert


def gedaechtnis_merken(p):
    """(Kern ab 1.59) Einen Wurf ins Gedächtnis legen – die App ruft das, nachdem gewürfelt wurde. Der Würfel selbst schreibt
    nie hinein, damit „gleiche Saat = gleicher Track“ gilt und alte Projekte unverändert laden."""
    if gedaechtnis is not None:
        gedaechtnis.merken(p)
    return True


def gedaechtnis_leeren():
    """Einstellung „Vielfalt: Gedächtnis der letzten Würfe leeren“."""
    if gedaechtnis is not None:
        gedaechtnis.leeren()
    return True


def ueberraschungen(menge):
    """Einstellung „Überraschungen: aus · selten · öfter“ → an den Würfel weitergeben. → die geltende Menge."""
    if ueberraschung is None:
        return "aus"
    ueberraschung.MENGE = str(menge) if str(menge) in ueberraschung.CHANCE else "selten"
    return ueberraschung.MENGE


def spielweise(p, methode=None, zweit=None, extras=None, extra_db=None):
    """Melodie-Bögen (kurz · bogen) und zweite Stimme (aus · drop · immer) dieses Tracks umstellen (Kern ab 1.44).
    Fehlen Bogen oder zweite Stimme (älteres Projekt, von Hand geänderte Melodie), werden sie jetzt gerechnet.
    → {"p": Track, "befehle": was die Ton-Maschine bekommt – sie wechselt am Phrasenende}"""
    if not hasattr(M, "SPIELMETHODEN"):
        return {"p": p, "befehle": []}
    if methode in M.SPIELMETHODEN:
        p["spielmethode"] = methode
    if zweit in M.ZWEITSTIMME:
        p["zweitstimme"] = zweit
    if M.spielmethode(p) == "bogen" or M.zweitstimme(p) != "aus":
        b = getattr(generator, "bogen", None)
        if b is not None and (not isinstance(p.get("zweit"), dict) or not (p.get("bogen") or {}).get("muster") or not b.gueltig(p)):
            generator.spielweisen(p)
    if hasattr(M, "EXTRA_STUFEN"):
        if extra_db is not None:
            p["extra_db"] = max(-9, min(6, int(extra_db)))
            return {"p": p, "befehle": list(M.befehle_extra(p))}
        if extras in M.EXTRA_STUFEN:
            p["extras"] = extras
            if extras != "aus" and not isinstance(p.get("extra"), dict):
                generator.extra_setzen(p)
    return {"p": p, "befehle": list(M.befehle_spielweise(p))}


def extra_spur(p, i, was):
    """Eine Extra-Spur an/aus („an“) oder ihr Instrument verbannen und sofort ein anderes nehmen („raus“)
    → {"text", "p", "befehle", "geschmack", "eintrag"}"""
    ex = getattr(generator, "extra", None)
    sp = M.extra_spuren(p) if ex is not None else []
    if not 0 <= int(i) < len(sp):
        return {"text": "Dieser Track hat keine Extra-Spuren"}
    i, name = int(i), ex.ROLLEN_TEXT[sp[int(i)]["rolle"]]
    if was == "an":
        sp[i]["an"] = 0 if sp[i].get("an", 1) else 1
        return {"text": name + (": an – spielt, wo der Plan sie vorsieht" if sp[i]["an"] else ": aus in diesem Track"), "p": p, "befehle": []}
    alt = sp[i]["klang"]
    eintrag = _eintrag("extra raus", p, ex.LEIT[sp[i]["rolle"]], alt)
    geschmack.raus(alt)
    neu = ex.klang_tauschen(p, i, weiter=1)
    bef = list(M.befehle_extra(p)) + [b for m in range(M.NPAT) for b in M.befehle_lang(p, m) if b["st"] == 2 + i]
    return {"text": f"„{alt.split('/')[-1]}“ kommt nie wieder · {name} jetzt: {(neu or '–').split('/')[-1]} (↶ holt ihn zurück)", "p": p, "befehle": bef,
            "geschmack": geschmack.laden(), "eintrag": eintrag}


def spur_wuerfeln(p, m, t):
    generator.spur_wuerfeln(p, m, t)
    return p["muster"][m]["spuren"][t]


def figuren_anzahl(t, synth):
    return generator.figuren_anzahl(t, synth)


def figur(p, m, t, nr):
    name = generator.figur(p, m, t, nr)
    return {"spur": p["muster"][m]["spuren"][t], "name": name}


def drehen(p, m, t, d):
    generator.drehen(p, m, t, d)
    return p["muster"][m]["spuren"][t]


def takt_kopieren(p, m, t):
    generator.takt_kopieren(p, m, t)
    return p["muster"][m]["spuren"][t]


def variation(p, quelle, staerke):
    return generator.variation(p, quelle, staerke)


def werk(name):
    return PR.werk(name)


def spur_kennung(p, t):
    """Kennung des Klangs einer Spur: Sample („frei/kick Dub 1“, „kick/Rund“) oder – ab Kern 1.37 – die Synth-Sorte
    („synth/Acid Säge hell scharf“). None bei eigenen Klängen."""
    sp = p["spuren"][t]
    if sp["p"].get("typ", 0) >= 0.5:
        return geschmack.synth_kennung(sp)
    eig = sp.get("eigen", "")
    if eig.startswith("frei/"):
        return eig
    nr = int(sp["p"].get("sample", 0))
    return klang.NAMEN[nr] if not eig and nr < len(klang.NAMEN) else None


def klang_nehmen(p, t, kennung):
    """Einen Klang aus dem Regal auf die Spur legen: Synth-Klang oder Sample – gepegelt nach seiner Rolle, auf die Tonart gestimmt."""
    sp = p["spuren"][t]
    st = None
    if kennung.startswith("synth/"):
        PR.klang_setzen(sp, kennung[6:])
    else:
        if sp["p"].get("typ", 0) >= 0.5:               # vorher Synth: dessen Filter und Hüllkurve würden das Sample verbiegen – frisch anfangen
            alt = sp["p"]
            sp["p"] = dict(M.P_STANDARD)
            sp["p"].update(vol=0.6, mute=alt.get("mute", 0), midich=alt.get("midich", 0), dly=alt.get("dly", 0), rev=alt.get("rev", 0), pan=alt.get("pan", 0))
        sp["p"]["typ"] = 0
        sp["p"]["sample"], sp["eigen"] = klang.platz(kennung)
        rolle = {0: "kick", 1: "snare", 2: "hat"}.get(t) or ("fx" if klang.rauschig(kennung) and kennung.split("/")[-1].startswith(("fx ", "psy ", "Crash", "Rückwärts")) else None)
        sp["p"].update(folgt=0, tune=0, keyref=int(p["grundton"]) % 12)
        st = PR.einpassen(sp, kennung, p["grundton"], rolle)
    return {"spur": sp, "st": st}


def tonart(p, grundton, skala):
    """Tonart wechseln: beim Wechsel der Skala rücken alle Synth-Töne auf die neue Leiter. → geänderte Muster"""
    geaendert = {}
    p["grundton"] = int(grundton) % 12
    if skala in M.SKALEN and skala != p.get("skala"):
        p["skala"] = skala
        for mi, m in enumerate(p["muster"]):
            for t in range(M.NT):
                if p["spuren"][t]["p"]["typ"] >= 0.5:
                    for s in m["spuren"][t]:
                        if s:
                            s[1] = M.in_skala(s[1], skala)
            if not M.muster_leer(m):
                geaendert[str(mi)] = m
    return {"muster": geaendert, "grundton": p["grundton"], "skala": p["skala"]}


def skala_schritt(note, skala, d):
    return M.skala_schritt(note, skala, d)


def urteil(kennung):
    return geschmack.urteil(kennung) if kennung else ""


def _eintrag(was, p, t=None, k=None):
    """die Zeile fürs Bewertungs-Tagebuch (wie am Zynthian) – die App hebt sie auf und lädt sie, wenn eingerichtet, hoch"""
    try:
        return geschmack.eintrag(was, p, t, k)
    except Exception:
        return None


def zweit_klang_bewerten(p, gut, stil=None):
    """Der eigene Klang der zweiten Stimme (ab 1.54): antippen = gut ⇄ offen · „raus“ = sofort die nächste passende Paarung
    (die Linie bleibt, nur die Farbe wechselt). Hat ein älteres Projekt noch keinen eigenen Klang, rüstet „raus“ einen nach.
    → {"text", "geschmack", "eintrag", "p", "befehle"}"""
    z = p.get("zweit") if isinstance(p.get("zweit"), dict) else None
    zw = getattr(generator, "zweit", None)
    if not z or zw is None:
        return {"text": "Dieser Track hat keine zweite Stimme"}
    k = str(z.get("klang") or "")
    if gut and not k:
        return {"text": "Die zweite Stimme leiht sich hier den Klang der Melodie – nach „raus“ bekommt sie einen eigenen"}
    if gut:
        if geschmack.urteil(k) == "gut":
            geschmack.neutral(k)
            return {"text": "Bewertung zurückgenommen", "geschmack": geschmack.laden(), "eintrag": _eintrag("zweit neutral", p, 5, k)}
        geschmack.gut(k)
        return {"text": f"Gemerkt: zweite Stimme „{k.split('/')[-1]}“ kommt öfter", "geschmack": geschmack.laden(),
                "eintrag": _eintrag("zweit gut", p, 5, k)}
    if k:
        geschmack.raus(k)
    neu = zw.klang_tauschen(p, stil or p.get("stil"), weiter=1 if k else 0)
    try:
        generator.synth_bann(p)                              # (der Bann gilt am Endzustand – auch nach einem Tausch)
    except Exception:
        pass
    text = (f"„{k.split('/')[-1]}“ kommt nie wieder · zweite Stimme jetzt: " if k else "Zweite Stimme bekommt einen eigenen Klang: ")
    text += (neu.split("/")[-1] if neu else "wie die Melodie")
    return {"text": text, "geschmack": geschmack.laden() if k else None, "eintrag": _eintrag("zweit raus" if k else "zweit neu", p, 5, k or neu),
            "p": p, "befehle": list(M.befehle_zweit(p))}


def daumen_hoch(p, t):
    k = spur_kennung(p, t)
    if not k:
        return {"text": "Eigene Klänge lassen sich nicht bewerten"}
    if geschmack.urteil(k) == "gut":
        geschmack.neutral(k)
        return {"text": "Bewertung zurückgenommen", "geschmack": geschmack.laden(), "eintrag": _eintrag("klang neutral", p, t, k)}
    if k.startswith("synth/"):                                # Synth-Sorte: gut – mit Filter, Hüllkurve, Fett von jetzt
        geschmack.synth_merken(k, t, p["spuren"][t]["p"])
        geschmack.gut(k)
        return {"text": f"Gemerkt: Synth „{geschmack.klang_name(k)}“ kommt öfter – mit den Einstellungen von jetzt", "geschmack": geschmack.laden(),
                "eintrag": _eintrag("klang gut", p, t, k)}
    # wie am Zynthian: „gut“ gilt dem Klang so, wie er gerade eingestellt ist (Stimmung, Ausklang, Filter, Lautstärke …)
    sp = p["spuren"][t]
    rolle = {0: "kick", 1: "snare", 2: "hat"}.get(t)
    probe = {"p": dict(sp["p"]), "eigen": sp.get("eigen", ""), "name": sp["name"]}
    try:
        st = PR.einpassen(probe, k, p["grundton"], rolle)
    except Exception:
        st = 0.0
    geschmack.einstellung_merken(k, t, sp["p"], tune_auto=st or 0.0, vol_auto=probe["p"].get("vol") if rolle else None)
    geschmack.gut(k)
    return {"text": f"Gemerkt: „{k.split('/')[-1]}“ kommt öfter – mit den Einstellungen von jetzt", "geschmack": geschmack.laden(),
            "eintrag": _eintrag("klang gut", p, t, k)}


def daumen_runter(p, t, stil):
    """Klang verbannen – und die Spur bekommt sofort einen anderen, der zur selben Aufgabe passt."""
    k = spur_kennung(p, t)
    if not k:
        return {"text": "Eigene Klänge lassen sich nicht bewerten"}
    geschmack.raus(k)
    eintrag_ = _eintrag("klang raus", p, t, k)                # (vor dem Tausch: die Zeile beschreibt den verbannten Klang)
    alt = p["spuren"][t]
    if k.startswith("synth/"):                                # Synth-Sorte verbannt: sofort die nächstgelegene erlaubte, die Noten bleiben
        if not hasattr(generator, "synth_bann"):              # (Kern vor 1.46)
            neu_k = generator.synth_ausweichen(alt)
            text = (f"Synth „{geschmack.klang_name(k)}“ kommt nie wieder · jetzt: {geschmack.klang_name(neu_k)}" if neu_k else
                    f"Synth „{geschmack.klang_name(k)}“ verbannt – für diese Spur ist jetzt jede Sorte verbannt (☰ → „Verbannte Klänge wieder zulassen“)")
            return {"text": text, "spur": alt, "geschmack": geschmack.laden(), "eintrag": eintrag_}
        # ab Kern 1.46: der Bann gilt am ganzen Track – auch für Filterfahrten, die zweite Stimme und den Spielraum der Regie
        antwort = _bann_anwenden(p, t)
        neu_k = spur_kennung(p, t)
        if geschmack.synth_alle_verbannt(alt["name"]):
            text = (f"Für „{alt['name']}“ ist jetzt jede Synth-Sorte verbannt – im Acid bleibt die 303, ab jetzt in der dunkelsten, weichsten Fassung"
                    if (p.get("stil") or stil) == "Acid" else
                    f"Für „{alt['name']}“ ist jetzt jede Synth-Sorte verbannt – ab dem nächsten Wurf spielt hier eine Aufnahme statt des Synths "
                    f"(jetzt: {geschmack.klang_name(neu_k)})")
        else:
            text = f"Synth „{geschmack.klang_name(k)}“ kommt nie wieder · jetzt: {geschmack.klang_name(neu_k)}"
        return dict(antwort, text=text, geschmack=geschmack.laden(), eintrag=eintrag_)
    for _ in range(8):
        neu_p = generator.erzeugen(p.get("stil") or stil, projekt=p, art=p.get("art") if p.get("art") in generator.ARTEN else "Klassisch", skala=p.get("skala"))
        sp = neu_p["spuren"][t]
        if sp["p"].get("typ", 0) < 0.5 and (sp.get("eigen") or klang.NAMEN[int(sp["p"]["sample"])]) != k:
            sp["p"]["midich"] = alt["p"].get("midich", 0)
            sp["p"]["mute"] = alt["p"].get("mute", 0)
            p["spuren"][t] = sp
            break
    neu_k = spur_kennung(p, t) or "eigener Klang"
    return {"text": f"„{k.split('/')[-1]}“ kommt nie wieder · jetzt: {geschmack.klang_name(neu_k)}", "spur": p["spuren"][t], "geschmack": geschmack.laden(), "eintrag": eintrag_}


def _bann_anwenden(p, t=None):
    """Den Synth-Bann am ganzen Track durchsetzen (generator.synth_bann, Kern ab 1.46) → {"p": Track, "befehle": was die Ton-Maschine
    davon wissen muss (geänderte Spuren, zweite Stimme, aufgezeichnete Filter-/Resonanz-Fahrten), "geaendert": [Spuren]}"""
    aend = generator.synth_bann(p)
    spuren = sorted(set(i for i, _, _ in aend) | ({int(t)} if t is not None else set()))
    bef = []
    for t_ in spuren:
        bef += list(M.befehle_spur(p, t_))
    if aend or t is not None:
        if hasattr(M, "befehle_zweit"):
            bef += list(M.befehle_zweit(p))
        for m in range(M.NPAT):
            if any(k_.startswith("p:") and k_.rsplit(":", 1)[-1] in ("cut", "res") for k_ in (p["muster"][m].get("auto") or {})):
                bef += list(M.befehle_auto(p, m))
    return {"p": p, "befehle": bef, "geaendert": spuren}


def bann_pruefen(p):
    """Beim Start (gemerkter Stand, vorgewürfelter Erst-Track) und nach dem Laden einer Datei: spielt der Track eine inzwischen
    verbannte Synth-Sorte, weicht sie aus – so gilt die Bann-Liste auch für Tracks, die vor dem „raus“ entstanden sind.
    → {"p", "befehle", "geaendert", "text"}; ohne Synth-Urteile ändert sich nichts."""
    if not hasattr(generator, "synth_bann"):
        return {"p": p, "befehle": [], "geaendert": [], "text": ""}
    vorher = json.dumps([p.get("zweit"), p.get("synth_raum")], sort_keys=True)
    antwort = _bann_anwenden(p)
    if not antwort["geaendert"] and vorher == json.dumps([p.get("zweit"), p.get("synth_raum")], sort_keys=True):
        antwort["befehle"] = []
    antwort["text"] = "Verbannte Synth-Sorte ersetzt: " + ", ".join(p["spuren"][i]["name"] for i in antwort["geaendert"]) if antwort["geaendert"] else ""
    return antwort


def klang_zulassen(p, kennung):
    """Einen verbannten Klang (Sample oder Synth-Sorte) wieder zulassen – ☰ → „Verbannte Klänge wieder zulassen“."""
    geschmack.neutral(str(kennung))
    return {"text": f"„{geschmack.klang_name(kennung)}“ darf wieder gewürfelt werden", "geschmack": geschmack.laden(),
            "eintrag": _eintrag("klang neutral", p, None, str(kennung))}


def verbannt_liste():
    """→ {"synth": [[kennung, name]], "samples": [[kennung, name]], "familien": [name]} – für das Blatt „Verbannte Klänge“"""
    raus = sorted(geschmack.laden()["raus"], key=lambda k: geschmack.klang_name(k).lower())
    return {"synth": [[k, geschmack.klang_name(k)] for k in raus if k.startswith("synth/")],
            "samples": [[k, geschmack.klang_name(k)] for k in raus if not k.startswith("synth/")],
            "familien": sorted(f.split("/", 1)[-1] for f in geschmack.gemiedene_familien())}


def wurf_bewerten(p, gut, vorher):
    """Den ganzen Wurf bewerten (wie am Zynthian): alle Klänge darin und die Verbindung Stil + Art bekommen einen Plus- oder
    Minuspunkt. vorher = die frühere Bewertung desselben Wurfs (True/False) oder None – sie wird dann zurückgenommen."""
    klaenge = [k for k in (spur_kennung(p, t) for t in range(M.NT)) if k]
    stil, art = p.get("stil", ""), p.get("art", "Klassisch")
    if vorher is not None and bool(vorher) != bool(gut):
        geschmack.wurf(klaenge, stil, art, not gut)
    geschmack.wurf(klaenge, stil, art, bool(gut))
    return {"text": (f"Guter Wurf – gemerkt: {stil} · {art} und seine {len(klaenge)} Klänge kommen öfter" if gut else "Wurf passt nicht – gemerkt. Es wird neu gewürfelt …"),
            "geschmack": geschmack.laden(), "eintrag": _eintrag("wurf gut" if gut else "wurf schlecht", p)}


def pad_belegung(bank, grundton, skala=None, stimmen=True, weg=None, lieblinge=None):
    """die acht Pads der Bank (wie am Zynthian): Name, Farbe, Klang, Platz, Geschwindigkeit (zur Tonart gestimmt), Pegel.
    weg: ausgeblendete Kennungen (ein anderer Klang derselben Kategorie rückt nach); lieblinge: Kennungen für „★ Lieblinge“"""
    if hasattr(pads, "LIEBLINGE"):
        return pads.belegung(bank, int(grundton), skala, bool(stimmen), weg=tuple(weg or ()), lieblinge=tuple(lieblinge or ()))
    return pads.belegung(bank, int(grundton), skala, bool(stimmen))


def pad_baenke():
    return pads.BANK_NAMEN


def pad_kategorien():
    """Überbegriffe für das Bank-Menü: [[Name, [Bänke]], …] in der Reihenfolge der Bänke"""
    erg = {}
    for b in pads.BANK_NAMEN:
        erg.setdefault(pads.kategorie(b), []).append(b)
    return [[k, v] for k, v in erg.items()]


def uebergang_bewerten(p, gut, u):
    """Bewertung des letzten Übergangs (Wurfkarte) → die Zeile fürs Tagebuch"""
    try:
        return geschmack.eintrag("übergang gut" if gut else "übergang schlecht", p, mehr={"uebergang": u.get("art", ""), "uebergang_name": u.get("name", ""),
                                                                                        "von_stil": u.get("von", ""), "von_name": u.get("von_name", "")})
    except Exception:
        return None


def track_bewerten(p, teil, alt, neu):
    """Wurfkarte (wie Tekk-Maschine 1.31): „klang“, „melodie“ oder „struktur“ bewerten. alt/neu = +1 gut, −1 schlecht, 0 offen –
    die vorige Meinung wird zurückgenommen. Gemerkt je Stil: Lead-Art (Melodie), Liedform (Struktur), Klänge (Klang); ins
    Tagebuch dazu Motiv/Zitat, Mastering-Profil und Saat."""
    alt, neu = int(alt or 0), int(neu or 0)
    merkmale = geschmack.track_merkmale(p, mastering.profil_fuer(p.get("stil")))
    klaenge = [k for k in (spur_kennung(p, t) for t in range(M.NT)) if k]
    if alt:
        geschmack.track(teil, merkmale, -alt, klaenge)
    if neu:
        geschmack.track(teil, merkmale, neu, klaenge)
    name = dict(geschmack.TRACK_TEILE).get(teil, teil)
    try:
        eintrag = geschmack.eintrag(f"track {teil} " + {1: "gut", -1: "schlecht", 0: "offen"}[neu], p, mehr=merkmale)
    except Exception:
        eintrag = None
    return {"text": f"{name}: " + {1: "gut – gemerkt", -1: "schlecht – gemerkt", 0: "Bewertung zurückgenommen"}[neu],
            "geschmack": geschmack.laden(), "eintrag": eintrag}


def einfluss(an):
    """Schalter „Bewertungen beeinflussen den Würfel“ (Standard an)"""
    geschmack.EINFLUSS = bool(an)
    return bool(an)


def geschmack_stand():
    return geschmack.laden()


def befehle(p):
    return list(M.befehle(p))


def befehle_muster(p, m, spuren):
    return list(M.befehle_muster(p, m, spuren))


def befehle_spur(p, t):
    return list(M.befehle_spur(p, t))


def befehle_akkorde(p):
    return list(M.befehle_akkorde(p))


def packen(p):
    return M._packen(p)


def entpacken(p):
    return M._entpacken(p)


def muster_leer_liste(p):
    return [M.muster_leer(m) for m in p["muster"]]


# ---------------------------------------------------------------------------------------------
# Weiche Übergänge beim Würfeln: dieselbe Datei wie auf dem Zynthian (wechsel.py) plant und fährt den Übergang. Sie bekommt hier
# gerade so viel „Oberfläche“, wie sie braucht: ihre Befehle an die Ton-Maschine werden gesammelt und der App zurückgegeben.
# ---------------------------------------------------------------------------------------------
class _Ton:
    def __init__(self):
        self.raus = []

    def cmd(self, **k):
        self.raus.append(k)


class _Alles:
    """die Klänge des neuen Tracks hat die App schon geladen, bevor der Übergang beginnt"""
    def __contains__(self, x):
        return True

    def add(self, x):
        pass


class _Wechsler:
    def __init__(self):
        self.ton, self.projekt, self.e = _Ton(), None, {"clock": "intern", "stotter": 0}
        self.live = {k: False for k in M.LIVE}
        self.geladen, self.wue, self.z, self.text, self.alles, self.wue_letzte = _Alles(), None, None, "", False, ""

    def _maske(self):
        return 0

    def zusatz_klaenge_laden(self):
        """(Kern ab 1.101) die Klänge von zweiter Stimme und Extra-Spuren lädt die Oberfläche schon vor dem Übergang (kern.js)"""

    def zweit_klang_laden(self):
        for b in list(M.befehle_zweit(self.projekt)) + (list(M.befehle_extra(self.projekt)) if hasattr(M, "befehle_extra") else []):
            self.ton.cmd(**b)

    def eigen_laden(self, t, anspielen=False):
        pass

    def melde(self, text, sek=0):
        self.text = text

    def alles_senden(self):
        self.alles = True


_W = _Wechsler()


def _w_antwort():
    raus, _W.ton.raus = _W.ton.raus, []
    text, _W.text = _W.text, ""
    alles, _W.alles = _W.alles, False
    fs = wechsel.fortschritt(_W)
    return {"befehle": raus, "laeuft": _W.wue is not None, "text": text, "alles": alles, "akt": _W.projekt["akt"] if _W.projekt else 0,
            "fort": round(fs[0], 3) if fs else 1.0,
            "art": wechsel.NAMEN.get(_W.wue_letzte, "").split(" – ")[0], "art_key": _W.wue_letzte or ""}


def kette_anschluss(kette_alt, pos_alt, kette_neu, m_jetzt):
    """wie am Zynthian: wo das neue Lied weitergeht, wenn mitten im Lied gewürfelt wird → [Stelle, Muster]"""
    return list(M.kette_anschluss(list(kette_alt or []), int(pos_alt), list(kette_neu or []), int(m_jetzt)))


def wechsel_start(alt, neu_p, z, stotter=0, art=None, ziel=None):
    """alt klingt noch, neu_p ist gewürfelt: den Übergang planen. → die ersten Befehle"""
    if _W.wue is not None:                             # noch mitten im vorigen Übergang: dessen geliehene Effekte zurück
        _W.wue = None
        wechsel.live_zurueck(_W)
    _W.projekt, _W.z = neu_p, z
    _W.e["stotter"] = int(stotter or 0)
    wechsel.starten(_W, alt, art if art in wechsel.NAMEN else None, ziel=None if ziel is None else int(ziel))
    return _w_antwort()


def _nachfuehren(stand):
    """Eingriffe aus der Oberfläche in den Track des Übergangs übernehmen (Regler, Stumm, Klang-Werte, Tempo, Variation) –
    wechsel.py vergleicht sie mit dem Stand, mit dem der neue Track ankam, und passt alles, was es danach schickt, daran an.
    So springt am Ende des Übergangs nichts zurück (wie am Zynthian ab 1.09)."""
    p = _W.projekt
    if not p or not isinstance(stand, dict):
        return
    g = stand.get("g")
    if isinstance(g, dict):
        p["g"].update({k: v for k, v in g.items() if k in p["g"]})
    for t, sp in enumerate((stand.get("p") or [])[:M.NT]):
        if isinstance(sp, dict):
            p["spuren"][t]["p"].update({k: v for k, v in sp.items() if k in p["spuren"][t]["p"]})
    mu = stand.get("mu")                               # Schritte aus dem Raster: ab jetzt schickt der Übergang diese
    if isinstance(mu, list) and len(mu) == len(p["muster"]):
        for m, x in enumerate(mu):
            if isinstance(x, dict) and isinstance(x.get("spuren"), list) and len(x["spuren"]) == M.NT:
                p["muster"][m] = x
    live = stand.get("live")
    if isinstance(live, dict):
        _W.live.update({k: bool(v) for k, v in live.items() if k in _W.live})


def wechsel_schritt(z, stand=None):
    """rund 37-mal je Sekunde mit dem Zustand der Ton-Maschine: Blenden fahren, vor jeder Eins die fälligen Etappen schicken.
    stand: was der Nutzer inzwischen am neuen Track geändert hat (nur wenn sich etwas geändert hat)"""
    _W.z = z
    if stand:
        _nachfuehren(stand)
    wechsel.schritt(_W)
    return _w_antwort()


def wechsel_variation(m):
    """mitten im Übergang eine Variation gewählt: dabei bleibt es auch danach (wie am Zynthian)"""
    if _W.wue is not None and _W.projekt is not None and 0 <= int(m) < M.NPAT:
        _W.wue["danach"] = None
        _W.wue["m"] = int(m)
        _W.projekt["akt"] = int(m)
    return True


# ---- Variationen außerhalb der Lied-Kette (ab 1.48, wie Tekk-Maschine 1.14): dieselben Regeln wie am Zynthian ----
def kette_einbauen(p, m, nach=None, halt=None):
    """→ [kette, kette_n, stelle, ersetzt]"""
    return list(M.kette_einbauen(p, int(m), nach=None if nach is None else int(nach), halt=None if halt is None else int(halt)))


def kette_ab_hier(p, vorn, m, saat=0):
    """→ [kette, kette_n]"""
    return list(generator.kette_ab_hier(p, int(vorn), int(m), saat=int(saat)))


# ---- Regie (wie Tekk-Maschine 1.15): Fills, Übergänge zwischen Liedteilen, Entwicklung – regie.py unverändert ----
_R_RAUS = []
_R = regie.Regie(lambda **k: _R_RAUS.append(k))
_R_P = [None]


def regie_tick(p=None, z=None, lied=None, pausiert=False, e=None, jetzt=0.0):
    """p: der Track (nur wenn er sich geändert hat) · z: [spielt, schritt, muster, takt im muster] · lied: [stelle, rest] oder None
    → die Befehle für die Ton-Maschine"""
    if p is not None:
        if _R_P[0] is not None and (p.get("name"), p.get("saat")) != (_R_P[0].get("name"), _R_P[0].get("saat")):
            _R.zuruecksetzen()                     # neuer Track: die Regie fängt frisch an
        _R_P[0] = p
    if _R_P[0] is None or not z:
        return []
    zz = [0.0] * 64
    zz[0], zz[1], zz[2], zz[18] = float(z[0]), float(z[1]), float(z[2]), float(z[3])
    if len(z) > 4:                                 # Stelle im Melodie-Bogen (Kern ab 1.44): die Regie führt Filter und Hall der Melodie mit
        zz[51] = float(z[4] or 0.0)
    try:
        _R.tick(_R_P[0], e or {}, zz, lied=tuple(lied) if lied else None, jetzt=float(jetzt), pausiert=bool(pausiert))
    except Exception:
        pass
    raus = list(_R_RAUS)
    del _R_RAUS[:]
    return {"befehle": raus, "text": _R.text if z[0] > 0.5 else ""}      # text: „Aufbau 2/4 – Drop in 8 Takten“


def komposition_zeilen(p):
    """Signatur-Moment und B-Teil (Kern ab 1.104) fürs Track-Blatt: [[Zeile, Text], …]"""
    f = getattr(generator, "komposition", None)
    raus = [list(x) for x in f.karte(p)] if f is not None and p.get("extra") else []
    return raus + ([["Verwandt", p["erbe"]]] if p.get("erbe") else [])


# ---- Probehören und „Mehr davon“ (Kern ab 1.104, auslese.py) – die ersten beiden ruft der zweite Würfel im Worker (auslese.js) ----
def verlauf_zeilen(p):
    """Der Melodie-Verlauf (Kern ab 1.105) fürs Track-Blatt: [[Liedteil, „Vorstellung → Sequenz“], …]"""
    f = getattr(generator, "verlauf", None)
    return [list(x) for x in f.karte(p)] if f is not None else []


def liedlaenge(wert=None):
    """Einstellung „Liedlänge“ (Kern ab 1.105): kurz · lang · episch → [gewählt, [[Schlüssel, Text], …]]"""
    if wert in getattr(generator, "LIED_LAENGEN", ()):
        generator.LIED_LAENGE = wert
    return [getattr(generator, "LIED_LAENGE", "kurz"), [[k, generator.LIED_LAENGE_TEXT[k]] for k in getattr(generator, "LIED_LAENGEN", ())]]


def auslese_vorbereiten(stand, an=True, menge="selten", alt=None, laenge=None):
    """Geschmack und Einstellungen übernehmen; der laufende Track kommt ins Gedächtnis, damit der nächste anders wird"""
    with open(os.path.join(os.environ.get("TM_DATEN", "/daten"), "geschmack.json"), "w", encoding="utf-8") as f:
        json.dump(stand or {}, f)
    geschmack._stand = None
    einfluss(an)
    ueberraschungen(menge)
    liedlaenge(laenge)
    if alt and gedaechtnis is not None and (alt.get("name"), alt.get("saat")) != getattr(auslese_vorbereiten, "zuletzt", None):
        auslese_vorbereiten.zuletzt = (alt.get("name"), alt.get("saat"))
        gedaechtnis.merken(alt)
    return True


def auslese_kandidat(a, alt, mehr=False):
    """Ein Track samt Bewertung → {"projekt", "werte"}"""
    import auslese
    if mehr:
        p = auslese.geschwister(alt)
        p["spielmethode"] = a.get("methode") if a.get("methode") in M.SPIELMETHODEN else "bogen"
        p["zweitstimme"] = a.get("zweit") if a.get("zweit") in M.ZWEITSTIMME else "drop"
        p["extras"] = a.get("extras") if a.get("extras") in M.EXTRA_STUFEN else "voll"
        p["extra_db"] = max(-9, min(6, int(a.get("extra_db") or 0)))
    else:
        p = wuerfeln(alt, a["stil"], a.get("art") or "Gemischt", a.get("bpm") or 0, a.get("methode"), a.get("zweit"), a.get("grundton"), a.get("skala"),
                     a.get("extras"), a.get("extra_db") or 0)
    return {"projekt": p, "werte": auslese.noten(p)}


def mehr_merken(p):
    """„Mehr davon“ heißt auch: Der hier gefällt – Lead-Art und Liedform kommen öfter"""
    for teil in ("melodie", "struktur"):
        geschmack.track(teil, geschmack.track_merkmale(p), 1)
    return {"geschmack": geschmack.laden(), "eintrag": _eintrag("mehr davon", p)}


def effekte_zeilen(p, stufe="normal"):
    """Mitgewürfelte Effekte (Kern ab 1.102) fürs Track-Blatt: [[Teil, was dort geplant ist], …]"""
    f = getattr(generator, "effekte", None)
    return [list(x) for x in f.zeilen(p, stufe)] if f is not None else []


def regie_info():
    return {k: [regie.TEXTE[k][0], [[w, regie.TEXTE[k][1].get(w, w)] for w in werte]]
            for k, werte in (("fills", regie.FILLS), ("fill_groesse", regie.FILL_GROESSE), ("uebergaenge", regie.UEBERGAENGE), ("entwicklung", regie.ENTWICKLUNG), ("effekte", getattr(regie, "EFFEKTE", ())),
                             ("verlauf", regie.AN_AUS), ("motiv_fills", regie.AN_AUS), ("signatur", regie.AN_AUS), ("b_teil", regie.AN_AUS))}


# ---- Mastering (wie Tekk-Maschine 1.10/1.11): der Kern hat es ab Werk aus – die Werte kommen von hier ----
def master_werte(e, stil, stufe=1, projekt=None):
    """projekt (ab Kern 1.39): Saat und Spielart des Tracks – für den festen Zufall im „Leben in den Drums“ und den Raum des Stils"""
    e = {k: v for k, v in (e or {}).items() if v is not None}
    try:
        return mastering.werte(e, stil, int(stufe), projekt)
    except TypeError:                                   # (älterer Kern ohne Feinschliff)
        return mastering.werte(e, stil, int(stufe))


def klaenge_stimmen(an, p=None):
    """Schalter „Klänge stimmen“ (Kern ab 1.39, Standard an): gilt für den nächsten Wurf und das Klang-Regal – und sofort für den
    laufenden Track p: → [[Spur, Halbtöne], …] der Spuren, deren Stimmung sich geändert hat (p wird dabei angepasst)"""
    klang.STIMMEN = bool(an)
    if not p:
        return []
    try:
        import schliff
        return [[t, v] for t, v in schliff.stimmung_neu(p)]
    except ImportError:
        return []


def master_info():
    return {"lautheit": [[k, n, v] for k, n, v in mastering.LAUTHEIT], "profile": list(mastering.PROFILE), "profil_text": mastering.PROFIL_TEXT}


def master_profil(stil):
    return mastering.profil_fuer(stil)


def wechsel_ende():
    """abbrechen (z. B. ein Track wurde geladen): nichts weiter schicken"""
    _W.wue = None
    _W.ton.raus = []
    return True


_ERLAUBT = {f.__name__: f for f in (info, neu, wuerfeln, spielweise, kette_anschluss, wechsel_start, wechsel_schritt, wechsel_ende, wechsel_variation,
                                    kette_einbauen, kette_ab_hier, master_werte, master_info, master_profil, regie_tick, regie_info, spur_wuerfeln, figuren_anzahl, figur, drehen, takt_kopieren, variation, werk,
                                    spur_kennung, klang_nehmen, tonart, skala_schritt, urteil, daumen_hoch, daumen_runter, zweit_klang_bewerten, extra_spur, effekte_zeilen, komposition_zeilen, verlauf_zeilen, liedlaenge, auslese_vorbereiten, auslese_kandidat, mehr_merken, bann_pruefen, wurf_bewerten, geschmack_stand, klang_zulassen, verbannt_liste,
                                    pad_belegung, pad_baenke, pad_kategorien, uebergang_bewerten, track_bewerten, einfluss, klaenge_stimmen,
                                    befehle, befehle_muster, befehle_spur, befehle_akkorde, packen, entpacken, muster_leer_liste,
                                    gedaechtnis_merken, gedaechtnis_leeren, ueberraschungen,
                                    # Radio (ab 1.72): Tonart weiterwandern, bewerten, „nur was gefällt“
                                    naechste_tonart, radio_bewerten, radio_punkte)}


# ---- Speicherabbild (schneller Start ab 1.57): der Bau zieht ein Abbild des fertig gestarteten Würfels, die App lädt es ----
def vor_abbild():
    """Nur beim Bauen, direkt vor dem Abbild: einmal warm würfeln (füllt die Tabellen: Klang-Liste, Merkmale, Stimmung),
    dann alles zurück auf Anfang – im Abbild steckt kein Geschmack und kein Track."""
    import gc
    p = wuerfeln(None, "Tekk", "Gemischt")
    befehle(p)
    entpacken(packen(p))
    master_werte({"master_an": True}, p.get("stil") or "", 1, {"saat": p.get("saat") or 0, "hiphop_art": p.get("hiphop_art") or ""})
    info()
    geschmack._stand = None
    geschmack.EINFLUSS = True
    gc.collect()


def nach_abbild():
    """In der App, direkt nach dem Laden des Abbilds: Der Zufall stand im Abbild still – jeder Start würde sonst dieselben
    Tracks würfeln. Alle Würfel neu mischen (der allgemeine und jeder eigene: wechsel._r, die Regie …) und den Geschmack
    des Nutzers frisch aus /daten lesen lassen."""
    import random
    random.seed()
    for name, modul in list(sys.modules.items()):
        if not getattr(modul, "__file__", None) or not str(modul.__file__).startswith("/app/"):
            continue
        for wert in list(vars(modul).values()):
            if isinstance(wert, random.Random):
                wert.seed()
            elif not isinstance(wert, (type, types.ModuleType, types.FunctionType)) and hasattr(wert, "__dict__"):
                for innen in list(vars(wert).values()):
                    if isinstance(innen, random.Random):
                        innen.seed()
    geschmack._stand = None
    if gedaechtnis is not None:                 # (Kern ab 1.59) das Gedächtnis der letzten Würfe gehört genauso zu dem,
        gedaechtnis._stand = None               # was je Start frisch von der Platte gelesen werden muss
    return True


def abbild_probe():
    return "tekk"


_ERLAUBT["abbild_probe"] = abbild_probe


def ruf(name, argumente):
    """Jede neue Funktion muss oben in _ERLAUBT stehen, sonst gibt es sie für die Oberfläche nicht."""
    return json.dumps(_ERLAUBT[name](*json.loads(argumente)), ensure_ascii=False, separators=(",", ":"))
