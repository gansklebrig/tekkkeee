#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mess-Abgleich je Genre (ab 1.39): würfelt je Stil mehrere Tracks, rechnet sie am echten Klang-Kern (Lied-Kette, Regie, Mastering
„Auftritt“) und misst, ob sie wie fertig produziert klingen – gegen die Zielkorridore des Stils (abgleich_ziele.py).

Gemessen wird je Track (über die Teile, die nicht leise sind – wie das relative Tor in EBU R128):
  lufs      integrierte Lautheit (ITU-R BS.1770 mit Tor)            tp       True Peak in dBTP (vierfach überabgetastet)
  crest     Spitze gegen Effektivwert in dB                          dyn      Lautheits-Spanne (10. … 95. Perzentil der 3-s-Lautheit, LU)
  Bänder    Anteil an der Summe in dB: sub 20–60 · bass 60–200 · mulm 200–400 · mitten 400–2000 · praesenz 2–5 k ·
            hoehen 5–10 k · luft 10–20 k · schaerfe 6–10 k (Zischeln) · tief = sub + bass (alles unter 200 Hz)
  korr      Stereo-Korrelation (Mittel über 0,4-s-Fenster) und je Band (tief < 120 Hz, mitte 120–2000, hoch > 2 k)
  breite    Seite gegen Mitte in dB, gesamt und je Band
  a_kick / a_bass / a_lead / a_rest / a_drums   Anteil der Spuren an der Mischung in dB (Energie hinter Pegel und Sidechain, vor den Bussen)
  p_kick … p_fx   Pegel je Spur, wenn sie spielt (dBFS: Σx⁴/Σx², Pausen und Ausklänge zählen kaum)
  dc        Gleichanteil · clip  Werte an der Vollaussteuerung · hall  Anteil des Hall-Rückwegs an der Mischung in dB (ab Kern 1.39)

  python3 werkzeug/abgleich.py [--saaten 12] [--sek 72] [--stile Dub,Psytrance] [--aus messung.json] [--prozesse 2]
                               [--mp3 ORDNER --mp3-saat 21 --endung vorher] [--einst raum=0.5,drum_leben=0.5,…] [--ab 21] [--neu]
                               [--art Instrumente]   (Würfel-Art; ohne Angabe „Klassisch“)
                               [--methode bogen] [--zweit immer]   (Spielmethode und zweite Stimme, ab 1.44: dazu p_zweit/a_zweit)

Mit --aus ist der Lauf wiederaufsetzbar: jedes Ergebnis steht sofort in <aus>.teil; ein abgebrochener Lauf macht dort weiter.

Ohne Soundkarte, ohne Zynthian. Die Funktionen rechnen() und messen() benutzt auch der Test tests/abgleich_test.py."""
import ctypes
import json
import os
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
sys.path.insert(0, HIER)
TMP = tempfile.mkdtemp(prefix="tekk-abgleich-")
os.environ.setdefault("TM_DATEN", TMP)
os.environ.setdefault("TM_TON_SHM", os.path.join(TMP, "zustand"))
os.environ.setdefault("TM_UI_SOCK", os.path.join(TMP, "ui"))
os.environ.setdefault("TM_TON_SOCK", os.path.join(TMP, "ton"))

import numpy as np  # noqa: E402
try:
    from scipy import signal  # noqa: E402
except ImportError:                                    # (auf dem Gerät fehlt scipy: rechnen() geht trotzdem – auslese.py)
    signal = None

import generator  # noqa: E402
import klang  # noqa: E402
import maschine  # noqa: E402
import modell  # noqa: E402
import mastering  # noqa: E402
import lied_hoerprobe as LH  # noqa: E402

RATE, BLOCK = 48000, 256
BAENDER = [("sub", 20, 60), ("bass", 60, 200), ("mulm", 200, 400), ("mitten", 400, 2000), ("praesenz", 2000, 5000),
           ("hoehen", 5000, 10000), ("luft", 10000, 20000), ("schaerfe", 6000, 10000)]
STEREO_BAENDER = [("tief", 20, 120), ("mitte", 120, 2000), ("hoch", 2000, 20000)]
_WERK = {}
_GELESEN = {}


# ---------------------------------------------------------------------------------------------------------
# Rechnen: ein Track am echten Kern
# ---------------------------------------------------------------------------------------------------------
def _klang_daten(slot, pfad):
    if slot not in _GELESEN:
        _GELESEN[slot] = klang.wav_lesen(pfad, RATE)
    return _GELESEN[slot]


def maschine_fuer(p, lagen=True):
    """Eine frische Maschine (gleiche Saat = gleicher Ton), geladen nur mit den Klängen, die der Track braucht – samt der Lagen
    (weitere Aufnahmen desselben Instruments), so wie die Oberfläche sie lädt."""
    m = maschine.Maschine()
    m.rate, m.block = RATE, BLOCK
    m.kern = maschine.Kern(RATE)
    m.kern.je_block = 1 << 30
    if not _WERK:
        klang.werk_bauen(maschine.DATEN, RATE)
        for i in range(len(klang.NAMEN)):
            _WERK[i] = klang.wav_lesen(klang.pfad(maschine.DATEN, i), RATE)
    for s, d in _WERK.items():
        m.kern.sample_setzen(s, d)
    lg_bef = []
    for t, sp in enumerate(p["spuren"]):
        name = sp.get("eigen") or ""
        if not name.startswith("frei/"):
            continue
        slot = klang.frei_slot(name[5:])
        if slot is None:
            continue
        m.kern.sample_setzen(slot, _klang_daten(slot, klang.frei_pfad(name[5:])))
        ls = []
        for k_, basis, gain in (klang.lagen(name) if lagen else []):
            s_ = klang.frei_slot(k_[5:])
            if s_ is not None:
                m.kern.sample_setzen(s_, _klang_daten(s_, klang.frei_pfad(k_[5:])))
                ls.append((s_, basis, gain))
        if ls:
            lg_bef.append({"c": "lagen", "t": t, "s": [x[0] for x in ls], "b": [x[1] for x in ls], "g": [x[2] for x in ls]})
    slot, zlg = modell.zweit_plaetze(p)                  # der eigene Klang der zweiten Stimme (ab 1.50) und seine Lagen
    if slot >= 0:
        z = p.get("zweit") or {}
        for s_, name in [(slot, str(z.get("klang") or ""))] + [(e[0], n[0]) for e, n in zip(zlg, (z.get("lagen") or []))]:
            if name.startswith("frei/"):
                m.kern.sample_setzen(s_, _klang_daten(s_, klang.frei_pfad(name[5:])))
    for slot, name, lg in (modell.extra_plaetze(p) if hasattr(modell, "extra_plaetze") else []):      # die Extra-Spuren (ab 1.101)
        for s_, k_ in [(slot, name)] + [(e[0], e[1]) for e in lg]:
            if s_ >= 0:
                m.kern.sample_setzen(s_, _klang_daten(s_, klang.frei_pfad(k_[5:])))
    return m, lg_bef


def einstellungen_senden(m, p, einst):
    """Mastering „Auftritt“ samt Raum, Breite und Leben in den Drums – so wie die Oberfläche es schickt (mastering.werte).
    einst: Einstellungen wie im Menü (raum, master_breite, drum_leben, klaenge_stimmen, master_an …)"""
    e = dict({"master_laut": "auftritt"}, **(einst or {}))
    try:
        w = mastering.werte(e, p.get("stil"), 1, p)
    except TypeError:                                   # (ältere Fassung ohne Feinschliff)
        w = mastering.werte(e, p.get("stil"))
    m.befehl({"c": "master", "w": w})


def rechnen(stil, saat, sek=72.0, einst=None, projekt=None, ganz=False, art="Klassisch", methode=None, zweit=None, extras=None):
    """→ (Stereo-Ton [n, 2], Energie je Spur, Projekt, größte Rechenzeit eines Blocks als Anteil, mittlere)
    methode: Spielmethode „kurz“/„bogen“ · zweit: zweite Stimme „aus“/„drop“/„immer“ (ab 1.44; ohne Angabe: wie im Projekt)"""
    p = projekt or generator.erzeugen(stil, saat=saat, art=art)
    if methode:
        p["spielmethode"] = methode
    if zweit:
        p["zweitstimme"] = zweit
    if extras:                                          # Extra-Spuren „aus“/„wenig“/„voll“ (ab 1.101)
        p["extras"] = extras
    if not ganz:
        LH.stauchen(p, sek)
    m, lg = maschine_fuer(p)
    lauf = LH.Lauf(p, None, m=m)
    for b in lg:
        m.befehl(b)
    einstellungen_senden(m, p, einst)
    energie = (ctypes.c_double * 8)()
    hat_zaehler = hasattr(m.kern.lib, "tm_spur_energie")
    x = lauf.rechnen(sek)
    aktiv = (ctypes.c_double * 8)()
    if hat_zaehler:
        m.kern.lib.tm_spur_energie(energie)
        if hasattr(m.kern.lib, "tm_spur_aktiv"):
            m.kern.lib.tm_spur_aktiv(aktiv)
    if hat_zaehler and hasattr(m.kern.lib, "tm_zweit_energie"):       # die zweite Stimme zählt für sich (ab 1.44): Energie, Σx⁴
        zw = (ctypes.c_double * 2)()
        m.kern.lib.tm_zweit_energie(zw)
        energie, aktiv = list(energie) + [zw[0]], list(aktiv) + [zw[1]]
    if hasattr(m.kern.lib, "tm_extra_energie") and hat_zaehler:        # … und jede Extra-Spur (ab 1.101)
        ex = (ctypes.c_double * 8)()
        m.kern.lib.tm_extra_energie(ex)
        energie, aktiv = list(energie) + list(ex)[0::2], list(aktiv) + list(ex)[1::2]
    hall = None
    if hasattr(m.kern.lib, "tm_hall_energie"):
        m.kern.lib.tm_hall_energie.restype = ctypes.c_double
        hall = float(m.kern.lib.tm_hall_energie())
    zeit = np.array(lauf.zeit) / (BLOCK / RATE)
    return x, ((list(energie), list(aktiv)) if hat_zaehler else None), p, float(zeit.max()), float(zeit.mean()), hall


# ---------------------------------------------------------------------------------------------------------
# Messen
# ---------------------------------------------------------------------------------------------------------
def _k_gewichtung(x):
    """ITU-R BS.1770: Höhen-Anhebung und Hochpass (für 48 kHz)"""
    b1 = [1.53512485958697, -2.69169618940638, 1.19839281085285]
    a1 = [1.0, -1.69065929318241, 0.73248077421585]
    b2 = [1.0, -2.0, 1.0]
    a2 = [1.0, -1.99004745483398, 0.99007225036621]
    return signal.lfilter(b2, a2, signal.lfilter(b1, a1, x, axis=0), axis=0)


def lufs(x):
    """Integrierte Lautheit mit Tor (400-ms-Blöcke, 75 % Überlappung, absolut −70, relativ −10 LU) → (LUFS, Spanne in LU, Maske der lauten Blöcke)"""
    k = _k_gewichtung(x.astype(np.float64))
    n, h = int(0.4 * RATE), int(0.1 * RATE)
    q = np.concatenate([[0.0], np.cumsum((k ** 2).sum(axis=1))])
    anf = np.arange(0, len(k) - n, h)
    e = (q[anf + n] - q[anf]) / n
    l_ = -0.691 + 10 * np.log10(e + 1e-12)
    drin = l_ > -70
    if not drin.any():
        return -70.0, 0.0, anf, drin
    grenze = -0.691 + 10 * np.log10(e[drin].mean()) - 10
    drin2 = drin & (l_ > grenze)
    ges = -0.691 + 10 * np.log10(e[drin2].mean() + 1e-12)
    n3 = int(3.0 * RATE)                                      # Spanne: 3-s-Lautheit, 10. bis 95. Perzentil (über dem Tor −20 LU)
    anf3 = np.arange(0, max(1, len(k) - n3), RATE)
    e3 = (q[np.minimum(anf3 + n3, len(k))] - q[anf3]) / n3
    l3 = -0.691 + 10 * np.log10(e3 + 1e-12)
    l3 = l3[l3 > ges - 20]
    spanne = float(np.percentile(l3, 95) - np.percentile(l3, 10)) if len(l3) >= 4 else 0.0
    return float(ges), spanne, anf, drin2


def true_peak(x):
    y = signal.resample_poly(x.astype(np.float64), 4, 1, axis=0)
    return float(20 * np.log10(np.abs(y).max() + 1e-12))


def messen(x, energie=None, hall=None):
    """Alle Messwerte eines Stereo-Tons → dict"""
    x = np.asarray(x, np.float64)
    L, spanne, anf, laut_maske = lufs(x)
    r = {"lufs": round(L, 2), "dyn": round(spanne, 2), "tp": round(true_peak(x), 2)}
    # nur die lauten Teile (über dem Tor) – Intro und Break verfälschen sonst die Balance
    n = int(0.4 * RATE)
    stuecke = [x[a:a + n] for a, d in zip(anf, laut_maske) if d][::4] if laut_maske is not None and laut_maske.any() else [x]
    y = np.concatenate(stuecke) if stuecke else x
    eff = np.sqrt((y ** 2).mean()) + 1e-12
    r["crest"] = round(float(20 * np.log10(np.abs(y).max() / eff)), 2)
    r["dc"] = round(float(np.abs(x.mean(axis=0)).max()), 5)
    r["clip"] = int((np.abs(x) >= 0.999).sum())
    # Spektrum (Welch) der Mitte und beider Seiten
    li, re = y[:, 0], y[:, 1]
    f, pl = signal.welch(li, RATE, nperseg=8192)
    _, pr = signal.welch(re, RATE, nperseg=8192)
    _, plr = signal.csd(li, re, RATE, nperseg=8192)
    ges = (pl + pr)[(f >= 20) & (f < 20000)].sum() + 1e-20
    for name, lo, hi in BAENDER:
        mk = (f >= lo) & (f < hi)
        r[name] = round(float(10 * np.log10((pl + pr)[mk].sum() / ges + 1e-12)), 2)
    r["tief"] = round(float(10 * np.log10(10 ** (r["sub"] / 10) + 10 ** (r["bass"] / 10))), 2)       # alles unter 200 Hz zusammen
    # Stereo: Korrelation als Mittel über 0,4-s-Fenster (stille Fenster zählen nicht) und Seite/Mitte
    ko = []
    for s in stuecke[:400]:
        a, b = s[:, 0], s[:, 1]
        na, nb = np.sqrt((a ** 2).sum()), np.sqrt((b ** 2).sum())
        if na > 1e-6 and nb > 1e-6:
            ko.append(float((a * b).sum() / (na * nb)))
    r["korr"] = round(float(np.mean(ko)) if ko else 1.0, 3)
    r["korr_min"] = round(float(np.percentile(ko, 5)) if ko else 1.0, 3)
    mi, si = 0.5 * (li + re), 0.5 * (li - re)
    r["breite"] = round(float(10 * np.log10(((si ** 2).mean() + 1e-12) / ((mi ** 2).mean() + 1e-12))), 2)
    for name, lo, hi in STEREO_BAENDER:
        mk = (f >= lo) & (f < hi)
        el, er, kr = pl[mk].sum(), pr[mk].sum(), np.real(plr[mk]).sum()
        r["korr_" + name] = round(float(kr / (np.sqrt(el * er) + 1e-20)), 3)
        em, es = el + er + 2 * kr, el + er - 2 * kr
        r["breite_" + name] = round(float(10 * np.log10(max(es, 1e-20) / max(em, 1e-20))), 2)
    if energie:
        aktiv = np.array(energie[1][:8], np.float64)
        e = np.array(energie[0][:8], np.float64) + 1e-9
        if len(energie[0]) > 8:                             # zweite Stimme (ab 1.44): Pegel, wenn sie spielt, und Abstand zur Melodie
            ez, az = float(energie[0][8]), float(energie[1][8])
            r["p_zweit"] = round(float(10 * np.log10((az + 1e-30) / (ez + 1e-9))), 2) if ez > 1e-3 and az > 0 else None
            r["a_zweit"] = round(float(10 * np.log10((ez + 1e-9) / (e.sum() + ez))), 2) if ez > 1e-3 else None
        for i in range(len(energie[0]) - 9):                # Extra-Spuren: Pegel, wenn sie spielen
            ex_, ax_ = float(energie[0][9 + i]), float(energie[1][9 + i])
            r[f"p_extra{i + 1}"] = round(float(10 * np.log10((ax_ + 1e-30) / (ex_ + 1e-9))), 2) if ex_ > 1e-3 and ax_ > 0 else None
        # Pegel je Spur, WENN sie spielt: Σx⁴ / Σx² (Leistung, gewichtet mit der Leistung – Pausen und Ausklänge zählen kaum), in dBFS
        pegel = 10 * np.log10((aktiv + 1e-30) / e)
        for name, t in (("kick", 0), ("snare", 1), ("hat", 2), ("perc", 3), ("bass", 4), ("lead", 5), ("stab", 6), ("fx", 7)):
            r["p_" + name] = round(float(pegel[t]), 2) if e[t] > 1e-3 and aktiv[t] > 0 else None
        ges_e = e.sum()
        for name, spuren in (("kick", (0,)), ("bass", (4,)), ("lead", (5,)), ("rest", (1, 2, 3, 6, 7))):
            r["a_" + name] = round(float(10 * np.log10(e[list(spuren)].sum() / ges_e)), 2)
        r["a_drums"] = round(float(10 * np.log10(e[[1, 2, 3]].sum() / ges_e)), 2)
        if hall is not None:
            r["hall"] = round(float(10 * np.log10((hall + 1e-9) / ges_e)), 2)
    return r


def lautestes_stueck(x, sek=50.0):
    """Der Ausschnitt von „sek“ Sekunden mit der meisten Energie (für die Hörprobe: der volle Teil)"""
    n = int(sek * RATE)
    if len(x) <= n:
        return x
    q = np.concatenate([[0.0], np.cumsum((x ** 2).sum(axis=1))])
    anf = np.arange(0, len(x) - n, RATE // 2)
    a = int(anf[int(np.argmax(q[anf + n] - q[anf]))])
    y = x[a:a + n].copy()
    k = int(0.4 * RATE)
    y[:k] *= np.linspace(0, 1, k)[:, None]
    y[-2 * k:] *= np.linspace(1, 0, 2 * k)[:, None]
    return y


def dateiname(stil):
    return stil.replace(" ", "-").replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").lower()


def mp3_schreiben(pfad_mp3, x):
    wav = pfad_mp3[:-4] + ".wav"
    LH.wav_schreiben(wav, x)
    try:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-b:a", "160k", pfad_mp3], check=True)
        os.remove(wav)
        return pfad_mp3
    except (OSError, subprocess.CalledProcessError):
        return wav


def einst_lesen(text):
    e = {}
    for teil in (text or "").split(","):
        if "=" in teil:
            k, v = teil.split("=", 1)
            try:
                e[k.strip()] = float(v)
            except ValueError:
                e[k.strip()] = v.strip()
    return e


def ein_track(auftrag):
    stil, saat, sek, einst, mp3 = auftrag[:5]
    art = auftrag[5] if len(auftrag) > 5 else "Klassisch"
    methode, zweit = (auftrag[6], auftrag[7]) if len(auftrag) > 7 else (None, None)
    t0 = time.time()
    x, energie, p, last_max, last_mittel, hall = rechnen(stil, saat, sek, einst, art=art, methode=methode, zweit=zweit,
                                                          extras=auftrag[8] if len(auftrag) > 8 else None)
    w = messen(x, energie, hall)
    if methode or zweit:
        w.update(methode=methode or "kurz", zweit=zweit or "aus", zweit_art=(p.get("zweit") or {}).get("art"), zweit_quelle=(p.get("zweit") or {}).get("quelle"),
                 bogen_form=(p.get("bogen") or {}).get("form"))
    w.update(stil=stil, saat=saat, last_max=round(last_max, 3), last=round(last_mittel, 4), form=p.get("form"), art=p.get("art"),
             bau=p.get("bau"), bpm=p["g"]["bpm"], klaenge=[(sp.get("eigen") or sp.get("name") or "") for sp in p["spuren"]],
             synth=[int(sp["p"].get("typ", 0) >= 0.5) for sp in p["spuren"]], dauer=round(time.time() - t0, 1))
    if mp3:
        mp3_schreiben(mp3, lautestes_stueck(x))
    return w


def mittel(zeilen, key):
    v = [z[key] for z in zeilen if key in z and z[key] is not None]
    return float(np.mean(v)) if v else float("nan")


def main():
    a = sys.argv[1:]

    def opt(name, std=None):
        return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else std
    saaten = int(opt("--saaten", 12))
    sek = float(opt("--sek", 72))
    stile = opt("--stile").split(",") if opt("--stile") else generator.STIL_NAMEN
    einst = einst_lesen(opt("--einst"))
    mp3_ordner, mp3_saat, endung = opt("--mp3"), int(opt("--mp3-saat", 21)), opt("--endung", "nachher")
    erste = int(opt("--ab", 21))
    art = opt("--art", "Klassisch")                    # Würfel-Art (Instrumente, Orchester, Verträumt, Dunkel, Minimal, Wild)
    methode, zweit = opt("--methode"), opt("--zweit")  # Spielmethode kurz/bogen · zweite Stimme aus/drop/immer (ab 1.44)
    auftraege = []
    if mp3_ordner:
        os.makedirs(mp3_ordner, exist_ok=True)
    for stil in stile:
        for s in range(erste, erste + saaten):
            mp3 = os.path.join(mp3_ordner, f"{dateiname(stil)}-{endung}.mp3") if (mp3_ordner and s == mp3_saat) else None
            auftraege.append((stil, s, sek, einst, mp3, art, methode, zweit))
    n_proz = int(opt("--prozesse", 2))
    maschine.bauen()                                   # den Kern einmal vorab übersetzen (sonst bauen ihn alle Prozesse zugleich)
    klang.werk_bauen(maschine.DATEN, RATE)
    alle = []
    # wiederaufsetzbar: jedes Ergebnis steht sofort in <aus>.teil (eine Zeile je Track) – bricht der Lauf ab, macht der nächste
    # Aufruf mit denselben Angaben dort weiter (--neu beginnt von vorn)
    teil = (opt("--aus") + ".teil") if opt("--aus") else None
    kopf = json.dumps(dict({"sek": sek, "einst": einst}, **({} if art == "Klassisch" else {"art": art}),
                           **({"methode": methode, "zweit": zweit} if (methode or zweit) else {})), sort_keys=True)
    if teil and "--neu" not in a and os.path.exists(teil):
        with open(teil, encoding="utf-8") as f:
            zeilen = f.read().splitlines()
        if zeilen and zeilen[0] == kopf:
            for z_ in zeilen[1:]:
                try:
                    alle.append(json.loads(z_))
                except ValueError:
                    pass
    fertig = {(w["stil"], w["saat"]) for w in alle}
    auftraege = [au for au in auftraege if (au[0], au[1]) not in fertig or (au[4] and not os.path.exists(au[4]))]
    alle = [w for w in alle if (w["stil"], w["saat"]) not in {(au[0], au[1]) for au in auftraege}]
    if teil:
        with open(teil, "w", encoding="utf-8") as f:
            f.write(kopf + "\n" + "".join(json.dumps(w, ensure_ascii=False) + "\n" for w in alle))
        if alle:
            print(f"{len(alle)} Tracks lagen schon vor, {len(auftraege)} fehlen noch", file=sys.stderr)

    def merken(w):
        alle.append(w)
        if teil:
            with open(teil, "a", encoding="utf-8") as f:
                f.write(json.dumps(w, ensure_ascii=False) + "\n")
    t0 = time.time()
    if n_proz > 1:
        import multiprocessing
        with multiprocessing.Pool(n_proz) as pool:
            for i, w in enumerate(pool.imap(ein_track, auftraege)):
                merken(w)
                print(f"[{i + 1}/{len(auftraege)}] {w['stil']} {w['saat']}: {w['lufs']:.1f} LUFS · Spitze {w['tp']:.1f} · Korr {w['korr']:.2f} · {time.time() - t0:.0f} s",
                      file=sys.stderr, flush=True)
    else:
        for i, au in enumerate(auftraege):
            w = ein_track(au)
            merken(w)
            print(f"[{i + 1}/{len(auftraege)}] {w['stil']} {w['saat']}: {w['lufs']:.1f} LUFS · {time.time() - t0:.0f} s", file=sys.stderr, flush=True)
    reihe = {stil: i for i, stil in enumerate(generator.STIL_NAMEN)}
    alle.sort(key=lambda w: (reihe.get(w["stil"], 99), w["saat"]))
    if opt("--aus"):
        with open(opt("--aus"), "w", encoding="utf-8") as f:
            json.dump(alle, f, ensure_ascii=False, indent=0)
        if teil and os.path.exists(teil):
            os.remove(teil)
    try:
        import abgleich_ziele
        abgleich_ziele.bericht(alle)
    except ImportError:
        pass
    return alle


if __name__ == "__main__":
    main()
