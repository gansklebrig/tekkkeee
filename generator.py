# -*- coding: utf-8 -*-
"""
Tekk-Maschine – der Würfel: baut aus Stil + Saat einen kompletten, tanzbaren Track (Klänge und vier Muster).

  A  Intro · Haupt · Voll · Break                 die vier Grundmuster
  B  Haupt 2 · Haupt 3 · Voll 2 · Voll 3          andere Kick-/Hat-/Bass-Figuren, neue Acid-Linien
  C  Gipfel · Aufbau · Nackt · Outro              alles drauf · Snare-Wirbel mit Filterfahrt · nur Kick/Bass/Hat · Ausklang
  D  frei                                         für eigene Kopien und Variationen

Gleiche Saat = gleicher Track. Jede Spur lässt sich einzeln neu würfeln (spur_wuerfeln).
"""
import random

import klang
from modell import (NT, P_STANDARD, G_STANDARD, SKALEN, leeres_muster, neues_projekt, schritt)

STILE = {
    "Tekk": dict(bpm=(166, 176), swing=0.0, kick=["kick/Tekk Hart", "kick/Bounce", "kick/Rumpel"], kickdrive=0.12, kickdecay=0.5,
                 bass="huepf", acid=0.7, stab=0.6, snare="back", hat="off", hall=0.5, zerre=0.15),
    "Hardtekk": dict(bpm=(180, 192), swing=0.0, kick=["kick/Säge", "kick/Tekk Hart"], kickdrive=0.3, kickdecay=0.55,
                     bass="huepf", acid=0.5, stab=0.4, snare="off", hat="16", hall=0.35, zerre=0.3),
    "Techno": dict(bpm=(130, 138), swing=0.04, kick=["kick/Rund", "kick/Punch", "kick/Rumpel"], kickdrive=0.1,
                   bass="roll", acid=0.4, stab=0.8, snare="back", hat="off", hall=0.6, zerre=0.08),
    "Acid": dict(bpm=(136, 146), swing=0.06, kick=["kick/Punch", "kick/Rund"], kickdrive=0.15,
                 bass="off", acid=1.0, stab=0.3, snare="back", hat="16", hall=0.45, zerre=0.12),
    "Psy-Bounce": dict(bpm=(144, 152), swing=0.0, kick=["kick/Punch", "kick/Bounce"], kickdrive=0.1,
                       bass="roll", acid=0.6, stab=0.4, snare="back", hat="off", hall=0.5, zerre=0.1),
    "Ambient-Techno": dict(bpm=(112, 124), swing=0.08, kick=["kick/Weich", "kick/Rund"], kickdrive=0.0,
                           bass="tief", acid=0.3, stab=1.0, snare="rim", hat="off", hall=0.9, zerre=0.0),
    "Psytrance": dict(bpm=(142, 148), swing=0.0, kick=[], kickdrive=0.05, bass="roll", acid=0.8, stab=0.2, snare="back", hat="off",
                      hall=0.6, zerre=0.08, psy=1, skalen=["Phrygisch", "Moll", "Harmonisch"]),
    "Dark Psy": dict(bpm=(152, 166), swing=0.0, kick=[], kickdrive=0.1, bass="roll", acid=0.7, stab=0.2, snare="rim", hat="off",
                     hall=0.75, zerre=0.14, psy=2, skalen=["Phrygisch", "Harmonisch", "Hijaz", "Phrygisch"]),
    "Psycore": dict(bpm=(190, 215), swing=0.0, kick=[], kickdrive=0.2, bass="roll", acid=0.9, stab=0.2, snare="off", hat="16",
                    hall=0.5, zerre=0.25, psy=3, skalen=["Phrygisch", "Hijaz", "Chromatisch"]),
}
STIL_NAMEN = list(STILE)
MUSTER_TITEL = ["Intro", "Haupt", "Voll", "Break", "Haupt 2", "Haupt 3", "Voll 2", "Voll 3", "Gipfel", "Aufbau", "Nackt", "Outro"]
TAKT = 16
L = 32                                   # zwei Takte je Muster


def euklid(k, n, rot=0):
    m = [(i * k) % n < k for i in range(n)]
    return [m[(i + rot) % n] for i in range(n)]


def _grad(skala, stufe):
    st = SKALEN[skala]
    return (stufe // len(st)) * 12 + st[stufe % len(st)]


def _setze(m, spur, pos, **k):
    if 0 <= pos < 64:
        m["spuren"][spur][pos] = schritt(**k)


# ---------------------------------------------------------------------------------------------------------
# einzelne Spuren (jeweils für L Schritte) – geben {pos: schritt} zurück
# ---------------------------------------------------------------------------------------------------------
def kick(r, stil, voll=True):
    s = {}
    for i in range(0, L, 4):
        s[i] = schritt(vel=120 if i % 16 == 0 else 112)
    art = r.choice(["glatt", "ende", "doppel", "huepf"] if stil in ("Tekk", "Hardtekk") else ["glatt", "glatt", "ende"])
    if art in ("ende", "huepf"):
        s[L - 2] = schritt(vel=96)
    if art == "doppel":
        s[L - 3] = schritt(vel=90)
        s[L - 1] = schritt(vel=100)
    if art == "huepf":
        s[TAKT - 2] = schritt(vel=92)
        s[10] = schritt(vel=88) if r.random() < 0.5 else None
    return {k: v for k, v in s.items() if v}


def snare(r, art):
    s = {}
    if art == "off":                                   # Hardtekk: Snare hüpft auf den Off-Beats
        for i in range(2, L, 4):
            s[i] = schritt(vel=100 if i % 8 == 2 else 112)
    elif art == "rim":
        for i in (4, 12, 20, 28):
            s[i] = schritt(vel=84)
        s[r.choice([7, 10, 15])] = schritt(vel=60, prob=60)
    else:
        for i in (4, 12, 20, 28):
            s[i] = schritt(vel=112)
        if r.random() < 0.7:
            s[L - 1] = schritt(vel=72, prob=70)
        if r.random() < 0.4:
            s[15] = schritt(vel=64, prob=50)
    return s


def hat(r, art):
    s = {}
    if art == "16":
        for i in range(L):
            v = [96, 56, 84, 60][i % 4]
            s[i] = schritt(vel=v, prob=100 if i % 2 == 0 else 85, ratch=2 if (i % 16 == 15 and r.random() < 0.6) else 1)
    else:
        for i in range(2, L, 4):
            s[i] = schritt(vel=104)
        for i in r.sample([1, 3, 5, 7, 9, 11, 13, 15], r.randint(1, 3)):
            s[i] = schritt(vel=52, prob=75)
            s[i + 16] = schritt(vel=52, prob=75)
        if r.random() < 0.5:
            s[L - 2] = schritt(vel=90, ratch=3)
    return s


def offen(r, art):
    s = {}
    if art == "16":
        for i in range(2, L, 4):
            s[i] = schritt(vel=96)
    else:
        m = euklid(r.choice([3, 5]), 16, r.randint(0, 7))
        for i in range(L):
            if m[i % 16] and i % 4 != 0:
                s[i] = schritt(vel=r.choice([64, 76, 88]), prob=r.choice([100, 100, 70]))
    return s


def bass(r, art, skala, folge):
    """folge: Stufe (Halbtöne) je Vierteltakt-Abschnitt (8 Einträge für 2 Takte)"""
    s = {}
    for i in range(L):
        ton = folge[i // 4]
        if art in ("huepf", "off"):                    # auf den Off-Beats – das hüpft mit der Kick
            if i % 4 == 2:
                s[i] = schritt(vel=116, note=ton, laenge=1)
            elif art == "huepf" and i % 4 == 3 and r.random() < 0.35:
                s[i] = schritt(vel=84, note=ton + 12, laenge=1)
        elif art == "roll":                            # rollender 16tel-Bass, Kick-Schlag bleibt frei
            if i % 4 != 0:
                s[i] = schritt(vel=[0, 96, 112, 90][i % 4], note=ton + (12 if (i % 8 == 7 and r.random() < 0.3) else 0))
        else:                                          # tief und lang
            if i % 8 == 0:
                s[i] = schritt(vel=100, note=ton, laenge=6)
            elif i % 8 == 6 and r.random() < 0.5:
                s[i] = schritt(vel=84, note=ton, laenge=2, slide=1)
    return s


def acid(r, skala, dichte=0.6):
    """Ohrwurm-Regel: ein kurzes Motiv, dreimal wiederholt, beim vierten Mal beantwortet."""
    stufen = [0, 0, 0, 2, 3, 4, 4, 6, 7] if len(SKALEN[skala]) >= 7 else [0, 0, 1, 2, 3, 4, 5]
    zelle_rhythmus = [r.random() < (0.85 if i in (0, 3, 6) else dichte * 0.6) for i in range(8)]
    zelle_rhythmus[0] = True
    zelle_ton = [r.choice(stufen) for _ in range(8)]
    zelle_ton[0] = 0
    antwort = list(zelle_ton)
    for i in r.sample(range(4, 8), 2):
        antwort[i] = r.choice([4, 6, 7, 9])
    s = {}
    for z in range(4):
        tonr = antwort if z == 3 else zelle_ton
        for i in range(8):
            if not zelle_rhythmus[i] and not (z == 3 and i >= 5 and r.random() < 0.5):
                continue
            hoch = 12 if (z == 1 and i == 6) or r.random() < 0.08 else 0
            s[z * 8 + i] = schritt(vel=118 if (i in (0, 3, 6) and r.random() < 0.6) else 88,
                                   note=_grad(skala, tonr[i]) + hoch, slide=1 if (i and r.random() < 0.22) else 0)
    return s


def stab(r, skala, folge, stil):
    vorlagen = [[3, 11], [0, 3, 6], [2, 5, 10, 13], [6, 14], [0, 3, 6, 8, 11, 14], [4, 7, 12]]
    if stil == "Ambient-Techno":
        return {0: schritt(vel=84, note=folge[0], laenge=14), 16: schritt(vel=80, note=folge[6], laenge=14)}
    v = r.choice(vorlagen)
    s = {}
    for takt in range(2):
        for p in v:
            i = takt * 16 + p
            s[i] = schritt(vel=r.choice([84, 96, 112]), note=folge[i // 4], laenge=r.choice([1, 1, 2]))
    return s


def fx(r):
    s = {0: schritt(vel=96, prob=50)}
    if r.random() < 0.6:
        s[L - 4] = schritt(vel=80, prob=60, note=r.choice([0, 5, 12]))
    return s


# ---------------------------------------------------------------------------------------------------------
# Klänge
# ---------------------------------------------------------------------------------------------------------
# Welche Klänge zu welchem Stil passen (Kennungen aus klang.auswahl); fehlt einer, wird er übersprungen.
KICKS = {
    "Tekk": ["kick/Tekk Hart", "kick/Bounce", "kick/Rumpel", "frei/kick Tek", "frei/kick Zum", "frei/kick Boom", "frei/kick Fat", "frei/kick Haus"],
    "Hardtekk": ["kick/Säge", "kick/Tekk Hart", "frei/kick Tek", "frei/kick Zum", "frei/kick Gas", "frei/kick Heavy Kick"],
    "Techno": ["kick/Rund", "kick/Punch", "kick/Rumpel", "frei/kick Haus", "frei/kick Klub", "frei/kick 808", "frei/kick Sone", "frei/kick Zome", "frei/kick Ada"],
    "Acid": ["kick/Punch", "kick/Rund", "frei/kick Haus", "frei/kick 808", "frei/kick Klub", "frei/kick Pure", "frei/kick Mehackit"],
    "Psy-Bounce": ["kick/Punch", "kick/Bounce", "frei/kick Klub", "frei/kick Tek", "frei/kick Sone", "frei/kick Chip"],
    "Ambient-Techno": ["kick/Weich", "kick/Rund", "frei/kick Pure", "frei/kick Soft Kick", "frei/kick Hollow Kick", "frei/kick 808", "frei/kick Bass Soft"],
}
KICKS["Psytrance"] = [f"frei/kick Psy {i}" for i in (1, 2, 3, 4, 6, 7, 10)] + ["frei/kick Mess Snappy 2", "frei/kick Mess Snappy 5"]
KICKS["Dark Psy"] = [f"frei/kick Psy {i}" for i in (5, 8, 9, 3)] + [f"frei/kick Dunkel {i}" for i in (1, 3)] + ["frei/kick Mess Deep 3", "frei/kick Mess Distorted 1"]
KICKS["Psycore"] = [f"frei/kick Psycore {i}" for i in range(1, 7)] + ["frei/kick Mess Distorted 2", "frei/kick Mess Distorted 3"]
PSY_HATS = [f"frei/hat Psy {i}" for i in range(1, 7)]
PSY_SNARES = [f"frei/snare Psy {i}" for i in range(1, 5)] + ["frei/snare Psycore Clap"]
HATS_ZU = ["hat/Zu", "hat/Zu Hell", "hat/Shaker", "frei/hat Tick", "frei/hat Cymbal Closed", "frei/hat Snap", "frei/hat Tap", "frei/hat Zap",
           "frei/hat Bdu", "frei/hat Gnu", "frei/hat Hier", "frei/hat Len", "frei/hat Raw", "frei/hat Yosh", "frei/hat Perc Hat", "frei/hat Cab"]
HATS_OFFEN = ["hat/Offen", "hat/Offen Hell", "hat/Ride", "frei/hat Cymbal Open", "frei/hat Cymbal Pedal", "frei/hat Gem", "frei/hat Metal",
              "frei/hat Noiz", "frei/hat Psych", "frei/hat Sci", "frei/hat Star", "frei/hat Zild", "frei/hat Zan", "frei/hat Tri", "frei/hat Via"]
SNARES = {"off": ["snare/Snare Hart", "snare/Snare", "frei/snare Hi Snare", "frei/snare Snare Hard", "frei/snare Generic", "frei/snare Zome"],
          "back": ["snare/Clap", "snare/Clap Lang", "snare/Snare", "frei/snare Dolf", "frei/snare Dub", "frei/snare Snap", "frei/snare Snap2",
                   "frei/snare Snare", "frei/snare Filt Snare", "frei/snare Lo Snare", "frei/snare Mid Snare"],
          "rim": ["snare/Rim", "frei/snare Snap", "frei/perc Wood", "frei/perc Tabla Na", "frei/perc Perc Tap 1"]}


def _nimm(r, liste, gruppe=None, zufall=0.0):
    """Einen vorhandenen Klang aus der Liste; mit Wahrscheinlichkeit „zufall“ irgendeinen aus der ganzen Gruppe."""
    da = set(klang.auswahl(gruppe)) if gruppe else None
    alle = [k for g_, _ in klang.GRUPPEN for k in klang.auswahl(g_)]
    gut = [k for k in liste if k in alle]
    if gruppe and da and (not gut or r.random() < zufall):
        return r.choice(sorted(da))
    return r.choice(gut) if gut else klang.NAMEN[0]


def _klaenge(r, projekt, stil):
    d = STILE[stil]
    sp = projekt["spuren"]

    grundton = int(projekt.get("grundton", 0)) % 12
    skala = SKALEN.get(projekt.get("skala")) or SKALEN["Moll"]

    def setz(i, name, kennung=None, rolle=None, **p):
        """rolle: der Klang bekommt den Pegel, der zu seiner Aufgabe passt, und wird – wenn er einen Ton hat – in die Tonart gestimmt"""
        sp[i]["name"] = name
        sp[i]["eigen"] = ""
        sp[i]["p"] = dict(P_STANDARD)
        if kennung:
            p["typ"] = 0
            p["sample"], sp[i]["eigen"] = klang.platz(kennung)
            if rolle:
                p["vol"] = klang.pegel(kennung, rolle) * p.pop("mal", 1.0)
                if rolle == "kick":                    # Kick auf Grundton oder Quinte – höchstens drei Halbtöne weit
                    st = klang.stimmung(kennung, grundton, (0, 7), weit=3.0, sicher=0.6)
                    p.update(tune=st or 0, keyref=grundton, folgt=2 if st is not None else 0)
                elif rolle in ("ton", "fx"):           # Flächen und tonale Effekte genau auf den Grundton
                    st = klang.stimmung(kennung, grundton, (0,))
                    p.update(tune=st or 0, keyref=grundton, folgt=(1 if rolle == "ton" else 2) if st is not None else 0)
                elif rolle == "perc":                  # Trommeln mit Ton auf den nächsten Skalenton
                    st = klang.stimmung(kennung, grundton, tuple(skala), weit=2.0, sicher=0.7)
                    p.update(tune=st or 0, keyref=grundton, folgt=2 if st is not None else 0)
        p.pop("mal", None)
        sp[i]["p"].update(p)

    psy = d.get("psy", 0)
    gute_snares, zu, auf = set(klang.snares()), klang.becken("zu"), klang.becken("offen")

    def passend(liste, erlaubt):
        return [k for k in liste if k in erlaubt] or sorted(erlaubt) or liste

    setz(0, "Kick", _nimm(r, KICKS[stil]), "kick", drive=d["kickdrive"], decay=d.get("kickdecay", 1.0))
    if psy:
        setz(1, "Snare", _nimm(r, passend(PSY_SNARES, gute_snares)), "snare", mal=0.85, rev=0.3 * d["hall"], dly=0.15)
    elif d["snare"] == "rim":
        setz(1, "Rim", _nimm(r, SNARES["rim"]), "snare", mal=0.8, rev=0.5, dly=0.3)
    else:
        # meist ein bewährter Klang für den Stil, manchmal irgendeiner aus allen, die als Snare taugen
        wahl = sorted(gute_snares) if r.random() < 0.25 else passend(SNARES[d["snare"]], gute_snares)
        setz(1, "Snare" if d["snare"] == "off" else "Clap", _nimm(r, wahl), "snare", rev=0.36 * d["hall"])
    setz(2, "Hat", _nimm(r, passend(PSY_HATS, set(zu)) if psy else zu), "hat", pan=-0.15, sc=0.2, cut=0.94, var=0.15 if psy else 0)
    if psy:                                            # Psy: treibende Trommeln statt offener Hat
        setz(3, "Perc", _nimm(r, [f"frei/perc Tribal {i}" for i in range(1, 5)] + [f"frei/perc FM Tom {i}" for i in range(1, 5)]
                              + [f"frei/perc Metall {i}" for i in range(1, 5)] + ["frei/perc Darbuka 2", "frei/perc Rahmentrommel 1"]),
             "perc", pan=0.2, sc=0.2, rev=0.3, dly=0.25, var=0.25)
    elif d["hat"] == "16" or r.random() < 0.5:
        setz(3, "Offen", _nimm(r, auf), "offen", pan=0.2, sc=0.3, rev=0.15, cut=0.94, decay=r.choice([0.3, 0.45, 0.6]))
    else:                                              # statt offener Hat: irgendeine Percussion – Tabla, Conga, Holz, Blip …
        kurz = [k for k in klang.auswahl("perc") if (klang.merkmal(k) or {}).get("lang", 9) <= 0.7]
        setz(3, "Perc", _nimm(r, kurz), "perc", pan=0.2, sc=0.2, rev=0.25, dly=r.choice([0, 0.2]))
    if d["bass"] == "tief":
        setz(4, "Bass", typ=1, wave=2, okt=0, cut=0.5, envmod=0.1, decay=0.8, rel=0.3, sub=0.5, vol=0.85, sc=0.7, drive=0.1)
    elif psy:                                          # kurzer, trockener Roll-Bass – das Herz von Psy
        setz(4, "Bass", typ=1, wave=0, okt=0, cut=r.uniform(0.27, 0.33), res=0.35, envmod=0.5, fdecay=0.12, decay=0.16, rel=0.03,
             sub=0.2, vol=0.85, sc=0.6, drive=0.3 + d["zerre"])
    elif d["bass"] == "roll":
        setz(4, "Bass", typ=1, wave=0, okt=0, cut=0.36, res=0.25, envmod=0.4, fdecay=0.18, decay=0.22, rel=0.05, sub=0.4,
             vol=0.8, sc=0.55, drive=0.25)
    else:
        setz(4, "Bass", typ=1, wave=r.choice([0, 1]), okt=0, cut=0.4, res=0.3, envmod=0.45, fdecay=0.28, decay=0.4, rel=0.08,
             sub=0.6, vol=0.85, sc=0.35, drive=0.3 + d["zerre"])
    setz(5, "Acid", typ=1, wave=r.choice([0, 0, 1]), okt=1, cut=r.uniform(0.3, 0.42), res=r.uniform(0.7, 0.85), envmod=r.uniform(0.45, 0.65),
         fdecay=r.uniform(0.2, 0.4), decay=0.5, rel=0.06, glide=0.25, accent=0.85, drive=0.35 + d["zerre"], vol=0.55, dly=0.3,
         rev=0.12, sc=0.25)
    if psy:
        sp[5]["p"].update(glide=0.35, dly=0.45, rev=0.25, wave=r.choice([0, 1, 1]))
    if psy >= 2:
        setz(6, "Dunkel", _nimm(r, [k for k in klang.auswahl("atmo") if klang.stimmung(k, grundton) is not None] or [], "atmo", 0.0), "ton", mal=0.9, rev=0.5, sc=0.3)
    elif stil == "Ambient-Techno":
        setz(6, "Fläche", typ=1, wave=0, okt=2, chord=r.choice([3, 7, 4]), fat=0.9, cut=0.5, res=0.15, envmod=0.15, fdecay=0.9,
             decay=1.0, rel=0.75, vol=0.42, rev=0.8, dly=0.4, sc=0.5)
    else:
        setz(6, "Stab", typ=1, wave=0, okt=2, chord=r.choice([1, 1, 3, 4]), fat=0.75, cut=r.uniform(0.5, 0.62), res=0.3, envmod=0.35,
             fdecay=0.25, decay=0.28, rel=0.2, vol=0.5, rev=0.45, dly=0.4, sc=0.4, pan=0.1)
    if psy:
        setz(7, "Psy", _nimm(r, [], "psy", 1.0), "fx", rev=0.4, dly=0.45, pan=r.uniform(-0.4, 0.4), var=0.15, fx2=0.5)
        sp[5]["p"]["fx2"] = 0.3
        projekt["g"].update(fx2_art=r.choice([0, 0, 1, 2]), fx2_rate=r.uniform(0.2, 0.6), fx2_tiefe=r.uniform(0.4, 0.8))
    else:
        setz(7, "FX", _nimm(r, ["fx/Crash", "fx/Laser", "fx/Wumms", "fx/Sirene", "perc/Blip", "perc/Handpan"], "fx" if r.random() < 0.6 else "ton", 0.6),
             "fx", rev=0.5, dly=0.35)


def _folge(r, skala):
    """Stufen-Folge für zwei Takte in Vierteltakten: meist Grundton, am Ende ein Schritt weg – das zieht nach vorn."""
    st = SKALEN[skala]
    ziel = r.choice([st[2 % len(st)], st[-1] - 12, st[3 % len(st)], 0, st[4 % len(st)] - 12])
    f = [0] * 8
    if r.random() < 0.8:
        f[6] = f[7] = ziel
    if r.random() < 0.3:
        f[3] = st[-1] - 12
    return f


def erzeugen(stil="Tekk", saat=None, grundton=None, skala=None, projekt=None):
    if stil not in STILE:
        stil = "Tekk"
    saat = random.randrange(1, 10 ** 6) if saat is None else int(saat)
    r = random.Random(f"{stil}/{saat}")
    alt = projekt
    p = neues_projekt()
    p["stil"], p["saat"] = stil, saat
    p["grundton"] = (alt["grundton"] if alt else r.choice([0, 2, 4, 5, 7, 9])) if grundton is None else grundton
    p["skala"] = (alt["skala"] if (alt and not STILE[stil].get("skalen")) else r.choice(STILE[stil].get("skalen") or ["Moll", "Moll", "Phrygisch", "Dorisch"])) if skala is None else skala
    d = STILE[stil]
    p["g"] = dict(G_STANDARD)
    p["g"].update(bpm=r.randint(*d["bpm"]), swing=d["swing"], rev_size=0.45 + 0.5 * d["hall"], drive=d["zerre"] * 0.5,
                  dly_time=r.choice([3, 3, 2, 4]))
    if alt:                                            # Eingang und MIDI-Kanäle gehören zum Aufbau, nicht zum Track
        for k in ("in_gain", "in_dly", "in_rev", "vol"):
            p["g"][k] = alt["g"].get(k, p["g"][k])
    _klaenge(r, p, stil)
    if alt:
        for i in range(NT):
            p["spuren"][i]["p"]["midich"] = alt["spuren"][i]["p"].get("midich", 0)
    sk = p["skala"]
    # Akkordfolge: die Muster stehen auf dem Grundton, die Folge schiebt Bass, Acid und Stabs Takt für Takt weiter
    st_ = SKALEN[sk]
    vorlagen = [[0, 0, 5, 6], [0, 0, 3, 2], [0, 3, 0, 4], [0, 5, 3, 4], [0, 0, 0, 6], [0, 2, 0, 5], [0, 0, 5, 3], [0, 6, 5, 6]]
    grade = r.choice(vorlagen)
    p["akkorde"] = {"stufen": [(_grad(sk, d_ % len(st_)) - (12 if d_ % len(st_) >= 4 else 0)) for d_ in grade] + [0] * 4, "n": 4,
                    "schritte": 32 if d.get("psy") or stil == "Ambient-Techno" else 16}
    _folge(r, sk)
    folge = [0] * 8
    p["folge"] = list(folge)
    for i_ in (4, 5, 6):
        if p["spuren"][i_]["p"]["typ"] >= 0.5:        # Synths folgen immer; Samples nur, wenn sie gestimmt werden konnten
            p["spuren"][i_]["p"]["folgt"] = 1
        p["spuren"][i_]["p"]["keyref"] = p["grundton"]
    teile = {0: kick(r, stil), 1: snare(r, d["snare"]), 2: hat(r, d["hat"]), 3: offen(r, d["hat"]),
             4: bass(r, d["bass"], sk, folge), 5: acid(r, sk, 0.4 + 0.4 * d["acid"]), 6: stab(r, sk, folge, stil), 7: fx(r)}
    if d.get("psy"):
        teile[3] = {i: schritt(vel=r.choice([70, 84, 100]), prob=r.choice([100, 100, 75])) for i in range(L) if euklid(r.choice([5, 7]), 16, r.randint(0, 5))[i % 16] and i % 4}
        teile[7] = {pos: schritt(vel=r.choice([80, 96, 110]), note=r.choice([0, 0, 0, _grad(sk, 2), _grad(sk, 4), _grad(sk, 4) - 12, 12]), prob=r.choice([100, 80, 60]))
                    for pos in r.sample([3, 6, 10, 13, 14, 19, 22, 27, 30], 3 + d["psy"])}
        if d["psy"] >= 2:
            teile[6] = {0: schritt(vel=96)}
        if d["psy"] == 3:
            teile[0] = {i: schritt(vel=120 if i % 4 == 0 else 96) for i in range(L) if i % 4 == 0 or (i % 16 in (14,) and r.random() < 0.7)}
    kick2 = dict(teile[0])
    kick2.pop(L - 2, None)
    # ---- zwölf Muster aus demselben Stoff: vier Grundmuster und acht Variationen; die Reihe D bleibt frei ----
    snare_art = "back" if d["snare"] == "rim" else d["snare"]
    kick_b, snare_b, hat_b = kick(r, stil), snare(r, snare_art), hat(r, "16" if d["hat"] != "16" else "off")
    offen_b = offen(r, "x")
    bass_b = bass(r, {"huepf": "off", "off": "huepf", "roll": "roll", "tief": "tief"}[d["bass"]], sk, [x for x in folge[:4]] + [folge[6]] * 2 + folge[6:])
    acid_b, acid_c = acid(r, sk, 0.5 + 0.3 * d["acid"]), acid(r, sk, 0.75)
    stab_b = stab(r, sk, folge, stil)
    halb = {k: v for k, v in teile[1].items() if k % 8 == 4}
    wirbel = {i: schritt(vel=58 + i * 2, ratch=2 if i >= 28 else 1) for i in range(L) if i >= 24 or (i >= 16 and i % 2 == 0) or i % 4 == 0}
    gipfel_kick = dict(teile[0])
    gipfel_kick.update({L - 3: schritt(vel=92), L - 1: schritt(vel=104)})
    hoch = {k: v[:1] + [v[1] + 12] + v[2:] for k, v in acid_c.items()}
    mit_stab = teile[6] if d["stab"] >= 0.4 or d.get("psy", 0) >= 2 else {}
    plan = [
        ("Intro", {2: teile[2], 3: teile[3], 4: teile[4], 6: teile[6] if d["stab"] > 0.5 else {}}),
        ("Haupt", {0: kick2, 1: teile[1], 2: teile[2], 3: teile[3], 4: teile[4], 6: mit_stab, 7: teile[7]}),
        ("Voll", {0: teile[0], 1: teile[1], 2: teile[2], 3: teile[3], 4: teile[4], 5: teile[5], 6: teile[6], 7: teile[7]}),
        ("Break", {1: halb, 3: teile[3], 5: teile[5] if d["acid"] >= 0.5 else {}, 6: teile[6], 7: {0: schritt(vel=100)}}),
        ("Haupt 2", {0: kick_b, 1: teile[1], 2: hat_b, 3: offen_b, 4: teile[4], 6: stab_b, 7: teile[7]}),
        ("Haupt 3", {0: kick2, 1: snare_b, 2: teile[2], 3: teile[3], 4: bass_b, 5: {k: v for k, v in teile[5].items() if k < 16}, 7: teile[7]}),
        ("Voll 2", {0: teile[0], 1: teile[1], 2: hat_b, 3: teile[3], 4: teile[4], 5: acid_b, 6: teile[6], 7: teile[7]}),
        ("Voll 3", {0: kick_b, 1: snare_b, 2: teile[2], 3: offen_b, 4: bass_b, 5: acid_c, 6: stab_b, 7: teile[7]}),
        ("Gipfel", {0: gipfel_kick, 1: teile[1], 2: hat_b, 3: offen_b, 4: teile[4], 5: hoch, 6: stab_b, 7: {0: schritt(vel=110), 16: schritt(vel=90)}}),
        ("Aufbau", {1: wirbel, 2: teile[2], 5: acid_b, 6: teile[6], 7: {0: schritt(vel=90)}}),
        ("Nackt", {0: kick2, 2: teile[2], 4: teile[4]}),
        ("Outro", {0: kick2, 2: teile[2], 3: teile[3], 6: teile[6]}),
    ]
    p["titel"] = [t for t, _ in plan]
    for nr, (_, spuren) in enumerate(plan):
        m = leeres_muster(L)
        for t, schritte in spuren.items():
            for pos, s in schritte.items():
                m["spuren"][t][pos] = list(s)
        p["muster"][nr] = m
    # eingebaute Bewegungen: das Intro macht den Filter auf, der Aufbau zieht ihn hoch, Voll 3 öffnet die Acid-Linie
    p["muster"][0]["auto"] = {"g:filter": {str(i): round(0.22 + 0.28 * i / (L - 1), 3) for i in range(L)}}
    p["muster"][9]["auto"] = {"g:filter": {**{str(i): round(0.5 + 0.3 * (i / (L - 1)) ** 2, 3) for i in range(L)}}}
    cut0 = p["spuren"][5]["p"]["cut"]
    p["muster"][7]["auto"] = {"p:5:cut": {str(i): round(cut0 + 0.25 * i / (L - 1), 3) for i in range(L)}}
    p["kette"] = [0, 1, 4, 2, 6, 3, 9, 8, 7, 5, 10, 11]
    p["kette_n"] = [2, 2, 2, 2, 2, 1, 2, 2, 2, 2, 1, 2]
    p["akt"] = 1
    p["name"] = f"{stil} {saat}"
    return p


def spur_wuerfeln(projekt, muster_nr, spur, saat=None):
    """Nur die Schritte einer Spur im aktuellen Muster neu erfinden (der Klang bleibt)."""
    r = random.Random(saat if saat is not None else random.randrange(10 ** 9))
    stil = projekt.get("stil") if projekt.get("stil") in STILE else "Tekk"
    d = STILE[stil]
    sk = projekt.get("skala", "Moll")
    if sk not in SKALEN:
        sk = "Moll"
    folge = _folge(r, sk)
    syn = projekt["spuren"][spur]["p"].get("typ", 0) >= 0.5
    if spur == 0:
        s = kick(r, stil)
    elif spur == 1:
        s = snare(r, r.choice([d["snare"], "back"]))
    elif spur == 2:
        s = hat(r, r.choice(["off", "16", d["hat"]]))
    elif spur == 3:
        s = offen(r, "x")
    elif spur == 4:
        s = bass(r, r.choice([d["bass"], "huepf", "roll", "off"]), sk, folge)
    elif spur == 5:
        s = acid(r, sk, r.uniform(0.4, 0.9))
    elif spur == 6:
        s = stab(r, sk, folge, stil)
    else:
        s = fx(r)
    if not syn:
        s = {k: (v if spur >= 4 else v[:1] + [0] + v[2:]) for k, v in s.items()}
    m = projekt["muster"][muster_nr]
    laenge = m["tlen"][spur] or m["len"]
    m["spuren"][spur] = [None] * 64
    for pos, v in s.items():
        if pos < laenge:
            m["spuren"][spur][pos] = list(v)
    if laenge > L:                                     # längere Muster: einfach wiederholen
        for pos in range(L, laenge):
            src = m["spuren"][spur][pos % L]
            m["spuren"][spur][pos] = list(src) if src else None
    return projekt


# ---------------------------------------------------------------------------------------------------------
# Figuren: fertige Rhythmen zum Durchdrehen (Regler „Figur“ im Raster) – so entsteht ein Beat ohne einzelnes Tippen
#   X Akzent · x normal · o leise · . Pause      (ein Takt; längere Muster wiederholen ihn)
# ---------------------------------------------------------------------------------------------------------
FIGUREN = {
    0: [("Vier gerade", "X...x...x...x..."), ("Ende doppelt", "X...x...x...x.x."), ("Hüpfer", "X...x...x..xx..."),
        ("Galopp", "X..xx...x..xx..."), ("Tresillo", "X..x..x.X..x..x."), ("Bruch", "X..x..x...x.x..."),
        ("Stampfer", "X.x.x.x.X.x.x.x."), ("Halbzeit", "X.......x......."), ("Nur die Eins", "X...............")],
    1: [("Backbeat", "....X.......X..."), ("Mit Geist", "....X..o....X..o"), ("Offbeat-Hüpfer", "..x...X...x...X."),
        ("Spät", "....X.......X.xx"), ("Doppelt", "....X..x.x..X..."), ("Marsch", "..x.X.x...x.X.xx"),
        ("Dreier", "...x..x...x..x.."), ("Nur die Drei", "........X.......")],
    2: [("Offbeat", "..x...x...x...x."), ("Sechzehntel", "XoxoXoxoXoxoXoxo"), ("Achtel", "x.x.x.x.x.x.x.x."),
        ("Schieber", "x.xx.xx.x.xx.xx."), ("Lücke auf der Kick", ".xxx.xxx.xxx.xxx"), ("Zischel", "..x..x..x.x...xx"),
        ("Offbeat + Geist", "..xo..x...xo..xo")],
    3: [("Offbeat", "..x...x...x...x."), ("Drei auf acht", "x..x..x.x..x..x."), ("Fünf auf sechzehn", "x..x.x..x..x.x.."),
        ("Sieben auf sechzehn", "x.xx.x.xx.x.x.x."), ("Antwort", "......x.......x."), ("Synkope", ".x..x..x.x..x..."),
        ("Clave", "x..x..x...x.x...")],
    7: [("Auf die Eins", "X..............."), ("Vor der Eins", "..............x."), ("Zwei Rufe", "......x.......o."),
        ("Echo", "x..o..o........."), ("Auftakt", "............x.xx")],
}
FIGUREN_STAB = [[3, 11], [0, 3, 6], [2, 5, 10, 13], [6, 14], [0, 3, 6, 8, 11, 14], [4, 7, 12], [2, 10], [0, 6, 12]]
BASS_ARTEN = [("Offbeat", "off"), ("Hüpfer", "huepf"), ("Rollend", "roll"), ("Tief und lang", "tief")]


def figuren_anzahl(spur, synth):
    if synth:
        return {4: len(BASS_ARTEN) + 8, 6: len(FIGUREN_STAB)}.get(spur, 24)
    return len(FIGUREN.get(spur, FIGUREN[3]))


def figur(projekt, muster_nr, spur, nr):
    """Figur nr in die Spur schreiben. → Name der Figur"""
    m = projekt["muster"][muster_nr]
    laenge = m["tlen"][spur] or m["len"]
    synth = projekt["spuren"][spur]["p"].get("typ", 0) >= 0.5
    sk = projekt.get("skala") if projekt.get("skala") in SKALEN else "Moll"
    folge = projekt.get("folge") or [0] * 8
    nr %= figuren_anzahl(spur, synth)
    if not synth:
        name, bild = FIGUREN.get(spur, FIGUREN[3])[nr]
        s = {i: schritt(vel={"X": 120, "x": 100, "o": 58}[c]) for i, c in enumerate(bild) if c != "."}
        periode = 16
    else:
        periode = L
        r = random.Random(f"figur/{spur}/{nr}")
        if spur == 4 and nr < len(BASS_ARTEN):
            name, art = BASS_ARTEN[nr]
            s = bass(r, art, sk, folge)
        elif spur == 4:
            name = f"Linie {nr - len(BASS_ARTEN) + 1}"
            s = {k: v[:2] + [1] + v[3:] for k, v in acid(r, sk, 0.35).items()}
            for v in s.values():
                v[1] = v[1] % 12 if v[1] < 12 else 12
        elif spur == 6:
            name = f"Stab {nr + 1}"
            s = {t * 16 + p: schritt(vel=[84, 96, 112][(p + t) % 3], note=folge[(t * 16 + p) // 4], laenge=1 + (p % 3 == 0))
                 for t in range(2) for p in FIGUREN_STAB[nr]}
        else:
            name = f"Motiv {nr + 1}"
            s = acid(r, sk, 0.35 + 0.5 * (nr % 6) / 5)
    m["spuren"][spur] = [None] * 64
    for pos in range(laenge):
        v = s.get(pos % periode)
        if v:
            m["spuren"][spur][pos] = list(v)
    return name


def drehen(projekt, muster_nr, spur, d):
    """Die Spur um d Schritte nach rechts (+) oder links (−) schieben."""
    m = projekt["muster"][muster_nr]
    laenge = m["tlen"][spur] or m["len"]
    alt = m["spuren"][spur][:laenge]
    m["spuren"][spur][:laenge] = [alt[(i - d) % laenge] for i in range(laenge)]


def takt_kopieren(projekt, muster_nr, spur):
    """Den ersten Takt der Spur auf alle weiteren Takte legen."""
    m = projekt["muster"][muster_nr]
    laenge = m["tlen"][spur] or m["len"]
    for pos in range(16, laenge):
        q = m["spuren"][spur][pos % 16]
        m["spuren"][spur][pos] = list(q) if q else None


def variation(projekt, quelle, staerke=1, saat=None):
    """Eine veränderte Kopie eines Musters: gleicher Charakter, andere Kleinigkeiten (staerke 1 leicht · 2 deutlich · 3 kräftig)."""
    r = random.Random(saat if saat is not None else random.randrange(10 ** 9))
    alt = projekt["muster"][quelle]
    m = {"len": alt["len"], "tlen": list(alt["tlen"]), "dichte": list(alt.get("dichte") or [100] * NT),
         "auto": {k: dict(v) for k, v in (alt.get("auto") or {}).items()},
         "spuren": [[list(s) if s else None for s in sp] for sp in alt["spuren"]]}
    n = m["len"]
    sk = projekt.get("skala") if projekt.get("skala") in SKALEN else "Moll"

    def syn(t):
        return projekt["spuren"][t]["p"].get("typ", 0) >= 0.5
    kandidaten = []

    def kick_ende():
        sp = m["spuren"][0]
        if any(sp):
            sp[n - 2] = None if sp[n - 2] else schritt(vel=96)
            if staerke > 1:
                sp[n - 5] = None if sp[n - 5] else schritt(vel=88)

    def snare_geist():
        sp = m["spuren"][1]
        if any(sp):
            for pos in r.sample(sorted({n - 1, n - 3, n // 2 - 1, 7 % n}), min(3, staerke)):
                sp[pos] = None if (sp[pos] and sp[pos][0] < 100) else (sp[pos] or schritt(vel=62, prob=80))

    def hat_wirbel():
        sp = m["spuren"][2]
        gesetzt = [i for i in range(n) if sp[i]]
        for i in r.sample(gesetzt, min(len(gesetzt), staerke)):
            sp[i][4] = 1 if sp[i][4] > 1 else r.choice([2, 3])
        frei = [i for i in range(n) if not sp[i] and i % 2] if gesetzt else []
        for i in r.sample(frei, min(len(frei), staerke, 2)):
            sp[i] = schritt(vel=50, prob=70)

    def perc_drehen():
        t = 3
        if any(m["spuren"][t]):
            ln = m["tlen"][t] or n
            a = m["spuren"][t][:ln]
            d = r.choice([1, 2, 3, -1])
            m["spuren"][t][:ln] = [a[(i - d) % ln] for i in range(ln)]

    def bass_ende():
        sp = m["spuren"][4]
        if syn(4):
            d = r.choice([SKALEN[sk][2 % len(SKALEN[sk])], -2, 5, 7, 12])
            for i in range(n - 4 * staerke, n):
                if sp[i]:
                    sp[i][1] += d if i >= n - 4 or r.random() < 0.5 else 0

    def melodie_antwort():
        t = 5
        sp = m["spuren"][t]
        if syn(t) and any(sp):
            neu = acid(random.Random(r.random()), sk, 0.6)
            ab = n - 8 * staerke
            for i in range(max(0, ab), n):
                q = neu.get(i % L)
                sp[i] = list(q) if q else None

    def stab_schieben():
        sp = m["spuren"][6]
        gesetzt = [i for i in range(n) if sp[i]]
        if gesetzt:
            i = r.choice(gesetzt)
            j = (i + r.choice([-1, 1, 2])) % n
            if not sp[j]:
                sp[j], sp[i] = sp[i], None

    kandidaten = [kick_ende, snare_geist, hat_wirbel, perc_drehen, bass_ende, melodie_antwort, stab_schieben]
    for f in r.sample(kandidaten, min(len(kandidaten), 2 + 2 * staerke)):
        f()
    return m
