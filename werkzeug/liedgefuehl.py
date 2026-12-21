#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lied-Gefühl messen (ab 1.76): Klingt ein Wurf wie ein **fertig produziertes Stück** – oder wie eine Schleife, die läuft?

  python3 werkzeug/liedgefuehl.py [Würfe je Stil] [--stile "Dark Psy,Tekk"] [--json datei] [--vergleich datei] [--kurz]

Die Vielfalt (werkzeug/vielfalt.py) misst, wie **verschieden** zwei Würfe sind. Hier geht es um das andere Ziel: wie weit ein
einzelner Wurf die Dramaturgie eines gebauten Stücks hat. Gemessen wird ohne Ton, aus der Lied-Kette, den Mustern und der Regie –
also genau aus dem, was der Kern später spielt.

Sechs Maße, jedes 0 … 1:

  bogen       Der Spannungsverlauf steigt zu einem Drop und hat danach ein Tal und einen zweiten Gipfel. Gerechnet über die
              Energie je Ketten-Eintrag (regie.energie mit der Dichte des Musters): Anstieg in einen Drop, Tiefe des tiefsten
              Tals danach, Höhe des letzten Gipfels. Fängt ein Stück mit Absicht sofort voll an, zählt der Anstieg in den
              **zweiten** Drop (ab 1.84, siehe `_bogen`).
  kontrast    Ob man jede Teil-Grenze **hört** – und zwar so, wie die Stelle es verlangt (ab 1.84). Gemessen wird je Grenze
              gegen das, was eine Produktion dort tut: **in den Drop** soll es deutlich hochgehen, **aus dem Drop in den
              Breakdown** deutlich herunter, **in einen Aufbau** gerade *nicht* springen – ein Aufbau fängt dort an, wo der
              Breakdown aufgehört hat, und muss dafür **innerhalb** seines Teils steigen. An allen anderen Grenzen genügt eine
              hörbare Änderung (ein Siebtel der Spanne des Stücks). Jede Grenze gibt 0 … 1, gezählt wird das Mittel.
              Bis 1.83 stand hier der mittlere Sprung geteilt durch die größte Spanne. Das war falsch gerechnet: Bei sieben
              Teilen kann ein Mittelwert die Spanne gar nicht erreichen, und die Zahl bestrafte genau die weichen Übergänge,
              die ein Aufbau braucht. Gemessen lagen 95 % aller Grenzen längst über einem Siebtel der Spanne.
  gipfel      Der lauteste Augenblick ist ein **Drop** (und nicht der Aufbau, nicht das Intro) und liegt in der zweiten Hälfte.
  rahmen      Das Stück fängt dünner an, als es aufhört zu steigen, und es endet dünner als sein Gipfel – Intro und Outro
              tragen also wirklich Anfang und Ende und sind nicht nur zwei weitere Groove-Takte.
  thema       Über wie viel der gespielten Zeit das Thema zu hören ist (die Variationen, in denen der Hook, seine Ausdünnung
              oder – ab 1.84 – seine Verdichtung bzw. Versetzung erkennbar ist, gewichtet nach ihren Takten). Dass auch
              Verdichtung und Versetzung zählen, ist keine Lockerung, sondern eine Berichtigung: Es sind die beiden
              klassischen Arten, ein Thema zu variieren, und beide fielen vorher durch (siehe `_thema_getragen`).
  praesenz    Über wie viel der gespielten Zeit überhaupt eine Melodie läuft. Eine niedrige Zahl ist nicht ohne Weiteres ein
              Fehler – die „nackte“ Stelle und das Outro sollen still sein –, aber sie zeigt, wie melodisch ein Stil angelegt ist.
  handwerk    Übergänge und Fills: an wie vielen Teil-Grenzen die Regie einen Übergang setzt, und ob nie zweimal derselbe
              hintereinander kommt.

Daraus das Mittel **lied** – und, wichtiger als die Zahl, die Liste der Würfe mit den schlechtesten Werten je Maß: dort steht,
woran der Würfel als Nächstes arbeiten muss."""
import json
import os
import random
import statistics
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))


def _opt(name, std=None):
    a = sys.argv[1:]
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else std


os.environ.setdefault("TM_DATEN", _opt("--daten") or tempfile.mkdtemp(prefix="tekk-lied-"))

import generator as g      # noqa: E402
import melodie             # noqa: E402
import modell as M         # noqa: E402
import regie               # noqa: E402

ROLLE_PLATZ = {"intro": "intro", "haupt": "groove", "voll": "drop", "gipfel": "drop", "break": "breakdown", "nackt": "groove",
               "aufbau": "aufbau", "outro": "outro"}


def _thema_da(mel, ref):
    """Ist das Thema in dieser Variation zu hören – auch als Ausdünnung? Die Töne sitzen auf Einsätzen des Hooks und sind dort
    dieselben Töne (mod Oktave). Das erkennt auch den gehaltenen Breakdown, den die strenge Hook-Messung (melodie._hook_da)
    nicht erkennen kann: eine Ausdünnung hat zwangsläufig andere Tonschritte."""
    if len(mel) < 3 or not ref:
        return False
    tref = {}
    for i, s in ref.items():
        tref.setdefault(i % 16, set()).add(s[1] % 12)
    treffer = sum(1 for i, s in mel.items() if s[1] % 12 in tref.get(i % 16, ()))
    return treffer / float(len(mel)) >= 0.6


def _nach_schlag(mel):
    """Die Töne auf Schläge (Viertel) zusammenfassen → {Schlag: {Tonklasse, …}}."""
    raus = {}
    for i, s in mel.items():
        raus.setdefault(i // 4, set()).add(s[1] % 12)
    return raus


def _thema_getragen(mel, ref):
    """Trägt diese Variation das Thema – gemessen an den **Schlägen des Themas**, und unabhängig davon, in welche Lage es
    versetzt ist? (ab 1.84)

    Gefragt wird nicht mehr „wie viel von dem, was hier läuft, ist Thema“ (so misst `_thema_da`), sondern umgekehrt: **wie viel
    vom Thema höre ich wieder.** Das ist der Unterschied, auf den es ankommt, denn die beiden klassischen Arten, ein Thema zu
    variieren, fielen vorher beide durch:

      · **Verdichten.** Der Gipfel spielt die Linie in Sechzehnteln aus (`_f_raser`: die Eins jedes Schlags trägt den Ton der
        Linie, die drei danach umspielen ihn). Von 60 Tönen sitzen dann nur 15 auf Einsätzen des Hooks – nach Tönen gerechnet
        14 von 60, also 23 %, und damit „fremd“, obwohl man die Linie deutlich heraushört.
      · **Versetzen.** Liegt der Hook tief, hebt die Gipfel-Rolle ihn um eine **Quinte** (`melodie.rolle_noten`, Rolle
        „gipfel“). Nach Tonklassen gerechnet stimmt danach kein einziger Ton mehr – gemessen 0 %, gehört dasselbe Thema.

    Darum: je Schlag, auf dem das Thema etwas spielt, zählt, ob hier eine seiner Tonklassen erklingt; und geprüft werden alle
    zwölf Versetzungen, genommen die beste. Ab 60 % der Schläge gilt das Thema als getragen."""
    if len(mel) < 3 or not ref:
        return False
    tref = _nach_schlag(ref)
    hier = _nach_schlag(mel)
    if not tref:
        return False
    best = 0.0
    for v in range(12):
        treffer = sum(1 for b, pc in tref.items() if hier.get(b, set()) & {(x + v) % 12 for x in pc})
        best = max(best, treffer / float(len(tref)))
    return best >= 0.6


def verlauf(p, stil):
    """Die Energie je Ketten-Eintrag → [(Takte, Energie, Rolle, Variation)] – so, wie die Regie sie im Betrieb rechnet."""
    kette = list(p.get("kette") or [])
    kn = (list(p.get("kette_n") or []) + [1] * len(kette))[:len(kette)]
    teile = regie.teile(p)
    try:                                 # ab 1.79: Wie weit die Regie je Teil ausschlägt, hängt am Track-Charakter
        import charakter as _ch
        entw = float(_ch.fuer(p).get("entw", 1.0))
    except Exception:
        entw = 1.0
    zu_teil = {}
    for ti, t in enumerate(teile):
        for i in t["eintraege"]:
            zu_teil[i] = ti
    raus = []
    for i, m in enumerate(kette):
        t = teile[zu_teil.get(i, 0)] if teile else {"rolle": "groove", "energie": 0.6}
        takte = max(1, int(kn[i])) * regie.takte_je_durchlauf(p, m)
        # Wo im Teil steht dieser Eintrag (0 … 1)? Davon hängt die Regie ab (Filter öffnet über den Aufbau …)
        eintraege = t.get("eintraege") or [i]
        x = (eintraege.index(i) + 0.5) / float(len(eintraege)) if i in eintraege else 0.5
        e = regie.energie(stil, t["rolle"], x, min(1.0, entw), True, regie.muster_dichte(p, m))
        raus.append((takte, e * float(t.get("energie", 0.6)), t["rolle"], m))
    return raus


def _bogen(v):
    """Anstieg zu einem Drop · Tal danach · zweiter Gipfel – jeweils 0 … 1, als Mittel.

    Ab 1.84 wird der Anstieg bei einem Stück, das **sofort voll anfängt**, nicht mehr vorne gemessen. Sechs Liedformen tun das
    mit Absicht – „Sofort voll“, „Kaltstart“, „Flucht“, „Dauerfeuer“, „Tür ins Haus“, „Sturm“ –, und das sind 37 von 216 Würfen.
    Bei ihnen stand hier bis 1.83 zwangsläufig eine Null, denn vor dem ersten Drop liegt nichts, aus dem er steigen könnte; die
    Zahl bestrafte also die Form, nicht den Wurf. Jetzt zählt bei ihnen der Anstieg aus dem Tal **nach** dem ersten Drop in den
    nächsten hinein – genau das, was diese Formen aufbauen."""
    if len(v) < 3:
        return 0.0
    e = [x[1] for x in v]
    rollen = [x[2] for x in v]
    spanne = (max(e) - min(e)) or 1e-6
    drops = [i for i, r in enumerate(rollen) if r == "drop"]
    if not drops:
        return 0.0
    d0 = drops[0]
    if d0 == 0 and len(drops) > 1:
        d1 = drops[1]
        anstieg = (e[d1] - min(e[1:d1 + 1] or [e[d1]])) / spanne
    else:
        anstieg = (e[d0] - min(e[:d0 + 1])) / spanne if d0 else 0.0
    tal = 0.0
    if len(drops) > 1:
        zwischen = e[drops[0]:drops[-1] + 1]
        tal = (max(zwischen) - min(zwischen)) / spanne
    letzter = (e[drops[-1]] - min(e)) / spanne
    return max(0.0, min(1.0, (anstieg + tal + letzter) / 3.0))


HOERBAR = 1.0 / 7.0          # So viel der Spanne muss sich ändern, damit man eine Teil-Grenze überhaupt hört.


def _teil_stufen(v):
    """Die Teile als [(Rolle, Energie am Anfang, Energie am Ende, Mittel)] – aufeinanderfolgende Einträge gleicher Rolle."""
    raus = []
    for takte, en, rolle, _ in v:
        if raus and raus[-1][0] == rolle:
            raus[-1][1].append(en)
        else:
            raus.append([rolle, [en]])
    return [(r, e[0], e[-1], statistics.mean(e)) for r, e in raus]


def _kontrast(v):
    """Hört man jede Teil-Grenze – und zwar so, wie die Stelle es verlangt? (ab 1.84)

    Je Grenze wird gegen die Absicht gemessen, nicht gegen die größte Spanne des Stücks:
      · in den Drop        → deutlich hoch (ein Drittel der Spanne ist voll)
      · Drop → Breakdown   → deutlich herunter (ebenso)
      · in einen Aufbau    → gerade **kein** Sprung; dafür muss der Aufbau in sich steigen
      · sonst              → eine hörbare Änderung genügt (ein Siebtel der Spanne)
    """
    if len(v) < 3:
        return 0.0
    st = _teil_stufen(v)
    if len(st) < 2:
        return 0.0
    alle = [x[1] for x in v]
    spanne = (max(alle) - min(alle)) or 1e-6
    noten = []
    for i in range(1, len(st)):
        vor, jetzt = st[i - 1], st[i]
        sprung = (jetzt[1] - vor[2]) / spanne                     # vom Ende des vorigen Teils zum Anfang dieses Teils
        if jetzt[0] == "drop":
            noten.append(max(0.0, min(1.0, sprung / 0.34)))
        elif jetzt[0] == "breakdown" and vor[0] == "drop":
            noten.append(max(0.0, min(1.0, -sprung / 0.34)))
        elif jetzt[0] == "aufbau":
            # Nicht springen (ein Siebtel Spielraum nach oben) – und in sich steigen (ein Fünftel der Spanne ist voll).
            ruhig = max(0.0, min(1.0, 1.0 - max(0.0, sprung - HOERBAR) / 0.34))
            steigt = max(0.0, min(1.0, (jetzt[2] - jetzt[1]) / (0.2 * spanne)))
            noten.append(0.4 * ruhig + 0.6 * steigt)
        else:
            noten.append(max(0.0, min(1.0, abs(sprung) / HOERBAR)))
    return max(0.0, min(1.0, statistics.mean(noten)))


def _gipfel(v):
    """Der lauteste Augenblick ist ein Drop und liegt hinten."""
    if not v:
        return 0.0
    e = [x[1] for x in v]
    i = max(range(len(v)), key=lambda k: e[k])
    takte = [x[0] for x in v]
    ges = sum(takte) or 1
    vorn = sum(takte[:i]) / float(ges)
    return (0.6 if v[i][2] == "drop" else 0.0) + 0.4 * max(0.0, min(1.0, vorn / 0.6))


def _rahmen(v):
    """Intro dünner als der erste Gipfel, Outro dünner als der Gipfel."""
    if len(v) < 3:
        return 0.0
    e = [x[1] for x in v]
    spanne = (max(e) - min(e)) or 1e-6
    anfang = (max(e) - e[0]) / spanne
    ende = (max(e) - e[-1]) / spanne
    return max(0.0, min(1.0, (anfang + ende) / 2.0))


def _thema(p, v):
    """Zwei Zahlen (ab 1.84): **thema** = von den Takten, in denen überhaupt eine Melodie läuft, wie viele tragen das Thema;
    **praesenz** = wie viel der gespielten Zeit überhaupt eine Melodie trägt.

    Bis 1.83 war es eine Zahl: Anteil der gespielten Takte mit Thema. Darin steckte die Stille – und die ist größtenteils
    **gewollt**: Die mit Abstand häufigste stumme Variation ist Nummer 10, die „nackte“ Stelle, in der ein Stück bewusst auf
    Beat und Bass zurückgeht (44–112 Takte je Stil), dazu das Outro. Beides als fehlendes Thema zu zählen, misst die Produktion
    falsch. Getrennt zeigt sich, woran wirklich zu arbeiten ist: läuft eine **fremde** Melodie (Zusammenhalt), oder ist der
    Wurf an Stellen still, an denen etwas klingen sollte (Präsenz)?"""
    m2 = p["muster"][2]
    L5 = (m2.get("tlen") or [0] * 8)[5] or m2["len"]
    ref = {i: s for i, s in enumerate(m2["spuren"][5][:L5]) if s}
    if not ref:
        return 0.0, 0.0
    da, klingt = {}, {}
    for m in range(min(13, len(p["muster"]))):
        mu = p["muster"][m]
        L_ = (mu.get("tlen") or [0] * 8)[5] or mu["len"]
        mel = {i: s for i, s in enumerate(mu["spuren"][5][:L_]) if s}
        klingt[m] = bool(mel)
        da[m] = bool(mel) and (melodie._hook_da(mel, ref) or _thema_da(mel, ref) or _thema_getragen(mel, ref))
    ges = sum(t for t, _, _, _ in v) or 1
    mit = sum(t for t, _, _, m in v if klingt.get(m)) or 1
    return sum(t for t, _, _, m in v if da.get(m)) / float(mit), mit / float(ges)


def _handwerk(p, stil, saat):
    """Übergänge an den Teil-Grenzen: wie viele Grenzen einen bekommen, und ob sich keiner wiederholt."""
    teile = regie.teile(p)
    if len(teile) < 2:
        return 0.0
    r = random.Random(f"{stil}/{saat}/uebergang")
    gewaehlt, zuletzt = [], None
    for i in range(1, len(teile)):
        takte_von = sum(regie.takte_je_durchlauf(p, p["kette"][k]) * max(1, int((list(p.get("kette_n") or []) + [1] * 64)[k]))
                        for k in (teile[i - 1].get("eintraege") or [])) or 16
        name, _ = regie.uebergang_waehlen(stil, teile[i - 1]["rolle"], teile[i]["rolle"], "normal", zuletzt, r, takte_von)
        gewaehlt.append(name)
        zuletzt = name or zuletzt
    gesetzt = sum(1 for u in gewaehlt if u)
    doppelt = sum(1 for a, b in zip(gewaehlt, gewaehlt[1:]) if a and a == b)
    return max(0.0, min(1.0, gesetzt / float(len(gewaehlt)) - 0.5 * doppelt / float(len(gewaehlt))))


def messen(stil, saat, art=None):
    """Ein Wurf → sein Lied-Blatt."""
    if art is None:
        art = random.Random(f"art/{stil}/{saat}").choices([a for a, _ in g.ART_GEWICHT], [w for _, w in g.ART_GEWICHT])[0]
    p = g.erzeugen(stil, saat=saat, art=art)
    v = verlauf(p, stil)
    thema, praesenz = _thema(p, v)
    w = {"bogen": _bogen(v), "kontrast": _kontrast(v), "gipfel": _gipfel(v), "rahmen": _rahmen(v),
         "thema": thema, "praesenz": praesenz, "handwerk": _handwerk(p, stil, saat)}
    # „praesenz“ zählt bewusst **nicht** mit: Stille an der nackten Stelle und im Outro ist gewollt, kein Mangel.
    w["lied"] = statistics.mean([w[k] for k in ("bogen", "kontrast", "gipfel", "rahmen", "thema", "handwerk")])
    w["takte"] = sum(t for t, _, _, _ in v)
    w["teile"] = len(regie.teile(p))
    w["form"] = str(p.get("form") or "")
    return w


MASSE = ("bogen", "kontrast", "gipfel", "rahmen", "thema", "praesenz", "handwerk")


def stil_messen(stil, wuerfe):
    blaetter = [messen(stil, s) for s in range(1, wuerfe + 1)]
    mittel = {k: statistics.mean(b[k] for b in blaetter) for k in MASSE}
    mittel["lied"] = statistics.mean(b["lied"] for b in blaetter)
    mittel["takte"] = statistics.mean(b["takte"] for b in blaetter)
    mittel["teile"] = statistics.mean(b["teile"] for b in blaetter)
    mittel["schlecht"] = {k: sorted(range(1, wuerfe + 1), key=lambda i: blaetter[i - 1][k])[:3] for k in MASSE}
    return mittel


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    wuerfe = int(args[0]) if args else 12
    stile = [s.strip() for s in (_opt("--stile") or ",".join(g.STIL_NAMEN)).split(",") if s.strip()]
    erg = {}
    kopf = f"{'Stil':<16}" + "".join(f"{k[:9]:>10}" for k in MASSE) + f"{'lied':>8}{'Takte':>7}{'Teile':>7}"
    print(kopf)
    for stil in stile:
        m = stil_messen(stil, wuerfe)
        erg[stil] = m
        print(f"{stil:<16}" + "".join(f"{100 * m[k]:>9.1f}%" for k in MASSE) + f"{100 * m['lied']:>7.1f}%{m['takte']:>7.0f}{m['teile']:>7.1f}")
        if "--kurz" not in sys.argv:
            for k in MASSE:
                if m[k] < 0.6:
                    print(f"       schwach in {k}: Saaten {m['schlecht'][k]}")
    if len(stile) > 1:
        print(f"{'MITTEL':<16}" + "".join(f"{100 * statistics.mean(erg[s][k] for s in stile):>9.1f}%" for k in MASSE)
              + f"{100 * statistics.mean(erg[s]['lied'] for s in stile):>7.1f}%")
    if _opt("--json"):
        with open(_opt("--json"), "w", encoding="utf-8") as f:
            json.dump({s: {k: erg[s][k] for k in list(MASSE) + ["lied", "takte", "teile"]} for s in erg}, f, ensure_ascii=False, indent=1)
    if _opt("--vergleich"):
        with open(_opt("--vergleich"), encoding="utf-8") as f:
            alt = json.load(f)
        print("\nvorher → nachher")
        for s in stile:
            if s in alt:
                print(f"{s:<16}" + "".join(f"{100 * alt[s][k]:>6.0f}→{100 * erg[s][k]:<4.0f}" for k in MASSE))


if __name__ == "__main__":
    main()
