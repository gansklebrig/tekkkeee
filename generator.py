# -*- coding: utf-8 -*-
"""
Tekk-Maschine – der Würfel: baut aus Stil + Saat einen kompletten, tanzbaren Track (Klänge und vier Muster).

  A1 Intro   Hats, Percussion, Bass – noch ohne Kick
  A2 Haupt   alles, was schiebt
  A3 Voll    Haupt + Acid-Linie, zweiter Takt variiert
  A4 Break   ohne Kick und Bass – Fläche, Stabs, Luft holen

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
}
STIL_NAMEN = list(STILE)
MUSTER_TITEL = ["Intro", "Haupt", "Voll", "Break"]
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
    alle = [k for g_ in ("kick", "snare", "hat", "perc", "bass", "ton", "fx") for k in klang.auswahl(g_)]
    gut = [k for k in liste if k in alle]
    if gruppe and da and (not gut or r.random() < zufall):
        return r.choice(sorted(da))
    return r.choice(gut) if gut else klang.NAMEN[0]


def _klaenge(r, projekt, stil):
    d = STILE[stil]
    sp = projekt["spuren"]

    def setz(i, name, kennung=None, **p):
        sp[i]["name"] = name
        sp[i]["eigen"] = ""
        sp[i]["p"] = dict(P_STANDARD)
        if kennung:
            p["typ"] = 0
            p["sample"], sp[i]["eigen"] = klang.platz(kennung)
        sp[i]["p"].update(p)

    setz(0, "Kick", _nimm(r, KICKS[stil]), vol=1.0, drive=d["kickdrive"], decay=d.get("kickdecay", 1.0))
    if d["snare"] == "rim":
        setz(1, "Rim", _nimm(r, SNARES["rim"]), vol=0.6, rev=0.5, dly=0.3)
    else:
        setz(1, "Snare" if d["snare"] == "off" else "Clap", _nimm(r, SNARES[d["snare"]], "snare", 0.15), vol=0.72, rev=0.36 * d["hall"])
    setz(2, "Hat", _nimm(r, HATS_ZU), vol=0.5, pan=-0.15, sc=0.2, decay=r.choice([1.0, 1.0, 0.25, 0.15]))
    if d["hat"] == "16" or r.random() < 0.5:
        setz(3, "Offen", _nimm(r, HATS_OFFEN), vol=0.42, pan=0.2, sc=0.3, rev=0.15, decay=r.choice([0.3, 0.45, 1.0]))
    else:                                              # statt offener Hat: irgendeine Percussion – Tabla, Conga, Holz, Blip …
        setz(3, "Perc", _nimm(r, [], "perc", 1.0), vol=0.5, pan=0.2, sc=0.2, rev=0.25, dly=r.choice([0, 0.2]))
    if d["bass"] == "tief":
        setz(4, "Bass", typ=1, wave=2, okt=0, cut=0.5, envmod=0.1, decay=0.8, rel=0.3, sub=0.5, vol=0.85, sc=0.7, drive=0.1)
    elif d["bass"] == "roll":
        setz(4, "Bass", typ=1, wave=0, okt=0, cut=0.36, res=0.25, envmod=0.4, fdecay=0.18, decay=0.22, rel=0.05, sub=0.4,
             vol=0.8, sc=0.55, drive=0.25)
    else:
        setz(4, "Bass", typ=1, wave=r.choice([0, 1]), okt=0, cut=0.4, res=0.3, envmod=0.45, fdecay=0.28, decay=0.4, rel=0.08,
             sub=0.6, vol=0.85, sc=0.35, drive=0.3 + d["zerre"])
    setz(5, "Acid", typ=1, wave=r.choice([0, 0, 1]), okt=1, cut=r.uniform(0.3, 0.42), res=r.uniform(0.7, 0.85), envmod=r.uniform(0.45, 0.65),
         fdecay=r.uniform(0.2, 0.4), decay=0.5, rel=0.06, glide=0.25, accent=0.85, drive=0.35 + d["zerre"], vol=0.55, dly=0.3,
         rev=0.12, sc=0.25)
    if stil == "Ambient-Techno":
        setz(6, "Fläche", typ=1, wave=0, okt=2, chord=r.choice([3, 7, 4]), fat=0.9, cut=0.5, res=0.15, envmod=0.15, fdecay=0.9,
             decay=1.0, rel=0.75, vol=0.42, rev=0.8, dly=0.4, sc=0.5)
    else:
        setz(6, "Stab", typ=1, wave=0, okt=2, chord=r.choice([1, 1, 3, 4]), fat=0.75, cut=r.uniform(0.5, 0.62), res=0.3, envmod=0.35,
             fdecay=0.25, decay=0.28, rel=0.2, vol=0.5, rev=0.45, dly=0.4, sc=0.4, pan=0.1)
    setz(7, "FX", _nimm(r, ["fx/Crash", "fx/Laser", "fx/Wumms", "fx/Sirene", "perc/Blip", "perc/Handpan"], "fx" if r.random() < 0.6 else "ton", 0.6),
         vol=0.5, rev=0.5, dly=0.35)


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
    p["skala"] = (alt["skala"] if alt else r.choice(["Moll", "Moll", "Phrygisch", "Dorisch"])) if skala is None else skala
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
    folge = _folge(r, sk)
    teile = {0: kick(r, stil), 1: snare(r, d["snare"]), 2: hat(r, d["hat"]), 3: offen(r, d["hat"]),
             4: bass(r, d["bass"], sk, folge), 5: acid(r, sk, 0.4 + 0.4 * d["acid"]), 6: stab(r, sk, folge, stil), 7: fx(r)}
    kick2 = dict(teile[0])
    kick2.pop(L - 2, None)
    plan = [  # welche Spuren in welchem Muster
        {2: teile[2], 3: teile[3], 4: teile[4], 6: teile[6] if d["stab"] > 0.5 else {}},
        {0: kick2, 1: teile[1], 2: teile[2], 3: teile[3], 4: teile[4], 6: teile[6] if d["stab"] >= 0.4 else {}, 7: teile[7]},
        {0: teile[0], 1: teile[1], 2: teile[2], 3: teile[3], 4: teile[4], 5: teile[5], 6: teile[6], 7: teile[7]},
        {1: {k: v for k, v in teile[1].items() if k % 8 == 4}, 3: teile[3], 5: teile[5] if d["acid"] >= 0.5 else {}, 6: teile[6],
         7: {0: schritt(vel=100)}},
    ]
    for nr, spuren in enumerate(plan):
        m = leeres_muster(L)
        for t, schritte in spuren.items():
            for pos, s in schritte.items():
                m["spuren"][t][pos] = list(s)
        p["muster"][nr] = m
    p["kette"] = [0, 1, 1, 2, 2, 3, 2, 2]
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
