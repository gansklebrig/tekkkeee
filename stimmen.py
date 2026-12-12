# -*- coding: utf-8 -*-
"""
Tekk-Maschine – Klänge stimmen (ab 1.39): jeder tonale Klang hat eine gemessene Grundtonhöhe; beim Würfeln und beim Wählen von
Hand wird er auf den Cent genau in die Tonart gestimmt.

  • Die mitgelieferten Klänge sind einmalig vermessen (samples/merkmale.json, Felder „ton“ und „sicher“ – gebaut von
    werkzeug/klang_messen.py, gegengeprüft von werkzeug/stimmung_pruefen.py mit der Messung aus dieser Datei).
  • Klänge, die erst am Gerät liegen (eigene Aufnahmen unter samples/eigene, Klang-Pack ohne mitgelieferte Messwerte), misst ein
    Hintergrund-Faden und merkt sie sich in <daten>/stimmung.json. Er läuft nie im Ton-Rückruf und hält nichts auf: eine Datei
    nach der anderen, mit Pausen, und nur solange nichts spielt.
  • Unsichere Messungen gelten als „nicht tonal“ – solche Klänge werden nie angefasst.

Die Messung: YIN (kumulierte mittlere Differenz) über den stabilen Teil des Klangs (hinter dem Anschlag, solange er trägt), viele
Fenster, der häufigste Ton gewinnt; eine zweite Meinung aus der Autokorrelation muss dieselbe Tonklasse nennen. Nur numpy.
"""
import json
import os
import threading
import time
import wave

import numpy as np

RATE = 48000
SICHER_AB = 0.6                      # ab hier gilt ein am Gerät gemessener Klang als tonal
NOTEN = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "H"]
_cache = {}                          # kennung → {"ton", "sicher", "sig"}
_cache_pfad = None
_faden = None
_sperre = threading.Lock()
status = {"gesamt": 0, "fertig": 0, "tonal": 0, "laeuft": False}


# ---------------------------------------------------------------------------------------------------------
# Messung
# ---------------------------------------------------------------------------------------------------------
def _yin_fenster(teil, n, lo, hi):
    """Ein YIN-Fenster → (Periode in Werten mit Nachkomma, Güte 0…1) oder None"""
    a = teil[:n]
    taus = np.arange(1, hi + 1)
    kum = np.concatenate([[0.0], np.cumsum(teil * teil)])
    m = 1 << int(np.ceil(np.log2(len(teil) + n)))
    kor = np.fft.irfft(np.fft.rfft(teil, m) * np.conj(np.fft.rfft(a, m)), m)[:hi + 1]
    d = np.empty(hi + 1)
    d[0] = 0.0
    d[1:] = (a * a).sum() + (kum[taus + n] - kum[taus]) - 2.0 * kor[1:]
    cm = np.ones(hi + 1)
    cm[1:] = d[1:] * taus / np.maximum(np.cumsum(d[1:]), 1e-12)
    unter = np.nonzero(cm[lo:hi] < 0.12)[0]
    if len(unter):
        t = lo + int(unter[0])
        while t + 1 < hi and cm[t + 1] < cm[t]:
            t += 1
    else:
        t = lo + int(np.argmin(cm[lo:hi]))
        if cm[t] > 0.35:
            return None
    tt = float(t)
    if 1 <= t < hi:
        x0, x1, x2 = cm[t - 1], cm[t], cm[t + 1]
        nenner = x0 - 2 * x1 + x2
        if nenner:
            tt += 0.5 * (x0 - x2) / nenner
    return tt, float(1.0 - cm[t])


def _autokorrelation(x, rate, fmin, fmax):
    """Zweite Meinung: stärkste Periode der Autokorrelation im stabilen Teil → MIDI-Zahl oder None"""
    n = min(len(x), 8192)
    teil = x[:n] * np.hanning(n)
    ak = np.fft.irfft(np.abs(np.fft.rfft(teil, 2 * n)) ** 2)[:n]
    if ak[0] <= 0:
        return None
    ak = ak / ak[0]
    lo, hi = max(2, int(rate / fmax)), min(n - 2, int(rate / fmin))
    if hi <= lo + 2:
        return None
    tal = np.nonzero(ak[lo:hi] < 0.3)[0]
    ab = lo + int(tal[0]) if len(tal) else lo
    if ab >= hi - 2:
        return None
    i = ab + int(np.argmax(ak[ab:hi]))
    gut = ak[i]
    for teiler in (4, 3, 2):                          # die kürzeste Periode, die fast so gut ist (gegen Oktavfehler nach unten)
        j = int(round(i / teiler))
        if j > ab and ak[j] > 0.9 * gut:
            i = j
            break
    if gut < 0.3:
        return None
    return float(69 + 12 * np.log2(rate / i / 440.0))


def tonhoehe(x, rate=RATE, fmin=28.0, fmax=1800.0):
    """Grundton eines Klangs → (MIDI-Zahl mit Nachkomma oder None, Sicherheit 0…1).
    Gemessen wird der stabile Teil: hinter dem Anschlag (ab 30 ms nach der Spitze der Hüllkurve) und nur solange der Klang noch
    mindestens ein Zehntel seiner Spitze hat. Unter 0,6 gilt der Klang als nicht tonal."""
    x = np.asarray(x, dtype=np.float64)
    if x.ndim > 1:
        x = x.mean(axis=1)
    if len(x) < int(0.05 * rate):
        return None, 0.0
    x = x[:int(4.0 * rate)]
    x = x - x.mean()
    spitze = float(np.abs(x).max())
    if spitze < 1e-4:
        return None, 0.0
    n = 2048 if rate <= 50000 else 4096
    lo, hi = max(2, int(rate / fmax)), int(rate / fmin)
    schritt = int(0.012 * rate)
    huell = np.sqrt(np.convolve(x * x, np.ones(schritt) / schritt, mode="same"))
    anfang = min(int(np.argmax(huell)) + int(0.03 * rate), max(0, len(x) - (n + hi) - 1))
    werte, guete, gewicht = [], [], []
    for start in range(anfang, len(x) - (n + hi), schritt):
        pegel = huell[start + n // 2]
        if pegel < 0.1 * huell.max():
            if werte:
                break
            continue
        f = _yin_fenster(x[start:start + n + hi], n, lo, hi)
        if f is None:
            continue
        werte.append(69 + 12 * np.log2(rate / f[0] / 440.0))
        guete.append(f[1])
        gewicht.append(pegel)
        if len(werte) >= 60:
            break
    if len(werte) < 3:
        return None, 0.0
    w, g, gw = np.array(werte), np.array(guete), np.array(gewicht)
    # der häufigste Ton (auf Viertelton-Raster gezählt, nach Pegel gewichtet), dann der Median der Fenster in seiner Nähe
    raster = np.round(w * 2).astype(int)
    kand = {}
    for r_, p_ in zip(raster, gw):
        kand[r_] = kand.get(r_, 0.0) + p_
    mitte = max(kand, key=kand.get) / 2.0
    nah = np.abs(w - mitte) < 0.6
    if nah.sum() < 3:
        return None, 0.0
    ton = float(np.median(w[nah]))
    streuung = float(np.std(w[nah]))
    sicher = float(gw[nah].sum() / gw.sum()) * float(np.mean(g[nah])) * (1.0 - min(0.5, streuung))
    ak = _autokorrelation(x[anfang:], rate, fmin, fmax)
    if ak is None or abs((ak - ton + 6) % 12 - 6) > 0.6:       # die zweite Meinung nennt eine andere Tonklasse (oder keine): unsicher
        sicher = min(sicher, 0.45)
    return ton, round(max(0.0, min(1.0, sicher)), 3)


def beschreiben(ton):
    """MIDI-Zahl → (Notenname mit Oktave, Abweichung in Cent −50 … +50)"""
    n = int(round(ton))
    return f"{NOTEN[n % 12]}{n // 12 - 1}", int(round((ton - n) * 100))


def wav_lesen(pfad, max_sek=4.0):
    """→ (Mono-Ton als float64, Abtastrate) – oder (None, 0), wenn die Datei nicht lesbar ist. Liest nur den Anfang."""
    try:
        with wave.open(pfad, "rb") as w:
            kan, breite, rate = w.getnchannels(), w.getsampwidth(), w.getframerate()
            roh = w.readframes(min(w.getnframes(), int(max_sek * rate)))
    except (OSError, wave.Error, EOFError, ValueError):
        return None, 0
    if breite == 2:
        x = np.frombuffer(roh, "<i2").astype(np.float64) / 32768.0
    elif breite == 3:
        b = np.frombuffer(roh, np.uint8).reshape(-1, 3).astype(np.int32)
        x = ((b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)) - ((b[:, 2] & 0x80) << 17)).astype(np.float64) / 8388608.0
    elif breite == 4:
        x = np.frombuffer(roh, "<i4").astype(np.float64) / 2147483648.0
    elif breite == 1:
        x = (np.frombuffer(roh, np.uint8).astype(np.float64) - 128.0) / 128.0
    else:
        return None, 0
    if kan > 1:
        x = x[:len(x) // kan * kan].reshape(-1, kan).mean(axis=1)
    return x, rate


def datei_messen(pfad):
    """→ {"ton": MIDI-Zahl oder None, "sicher": 0…1}"""
    x, rate = wav_lesen(pfad)
    if x is None or rate < 8000:
        return {"ton": None, "sicher": 0.0}
    ton, sicher = tonhoehe(x, rate)
    if ton is None or not np.isfinite(ton):
        return {"ton": None, "sicher": 0.0}
    return {"ton": round(ton, 2), "sicher": sicher}


# ---------------------------------------------------------------------------------------------------------
# Gerät: Hintergrund-Faden und Zwischenspeicher im Daten-Ordner
# ---------------------------------------------------------------------------------------------------------
def _sig(pfad):
    try:
        st = os.stat(pfad)
        return f"{st.st_size}/{int(st.st_mtime)}"
    except OSError:
        return ""


def cache_laden(daten):
    """Den Zwischenspeicher lesen (schnell, eine kleine Datei) – fehlt er oder ist er kaputt, beginnt er leer."""
    global _cache_pfad
    _cache_pfad = os.path.join(daten, "stimmung.json")
    try:
        with open(_cache_pfad, encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict):
            with _sperre:
                _cache.clear()
                _cache.update({k: v for k, v in d.items() if isinstance(v, dict)})
    except (OSError, ValueError):
        pass
    _klang_melden()


def _cache_schreiben():
    if not _cache_pfad:
        return
    try:
        with _sperre:
            text = json.dumps(_cache, ensure_ascii=False, sort_keys=True)
        with open(_cache_pfad + ".neu", "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(_cache_pfad + ".neu", _cache_pfad)
    except OSError:
        pass


def _klang_melden():
    """Die am Gerät gemessenen Werte der Klang-Verwaltung geben (klang.merkmal fragt sie nach den mitgelieferten)."""
    try:
        import klang
        with _sperre:
            klang.geraet_merkmale({k: {"ton": v.get("ton"), "sicher": v.get("sicher", 0.0)} for k, v in _cache.items()})
    except Exception:
        pass


def _zu_messen(daten):
    """[(Kennung, Pfad)] – eigene Aufnahmen (Kennung = Dateiname) und Pack-Klänge, zu denen keine Messwerte mitkamen."""
    import klang
    raus = []
    for n in klang.eigene_liste(daten):
        raus.append((n, os.path.join(klang.eigene_ordner(daten), n)))
    try:
        mit = klang.mitgeliefert()
        for f in sorted(os.listdir(klang.pack_ordner())):
            if f.endswith(".wav") and ("frei/" + f[:-4]) not in mit:
                raus.append(("frei/" + f[:-4], os.path.join(klang.pack_ordner(), f)))
    except OSError:
        pass
    return raus


def messen_lauf(daten, spielt=None, pause=0.05, hoechstens=None):
    """Alles Ungemessene messen (im Hintergrund-Faden). spielt(): True, solange Musik läuft – dann wartet der Lauf.
    → Zahl der neu gemessenen Klänge"""
    liste = _zu_messen(daten)
    status.update(gesamt=len(liste), fertig=0, laeuft=True)
    neu = 0
    behalten = set()
    for kennung, pfad in liste:
        behalten.add(kennung)
        sig = _sig(pfad)
        with _sperre:
            alt = _cache.get(kennung)
        if alt and alt.get("sig") == sig:
            status["fertig"] += 1
            continue
        while spielt is not None and spielt():
            time.sleep(1.0)
        try:
            m = datei_messen(pfad)
        except Exception:
            m = {"ton": None, "sicher": 0.0}
        m["sig"] = sig
        with _sperre:
            _cache[kennung] = m
        neu += 1
        status["fertig"] += 1
        if neu % 20 == 0:
            _cache_schreiben()
        if hoechstens and neu >= hoechstens:
            break
        time.sleep(pause)
    with _sperre:
        for k in [k for k in _cache if k not in behalten] if not hoechstens else []:
            del _cache[k]                              # gelöschte Aufnahmen: auch ihr Messwert geht
        status["tonal"] = sum(1 for v in _cache.values() if v.get("ton") is not None and v.get("sicher", 0) >= SICHER_AB)
    if neu:
        _cache_schreiben()
    _klang_melden()
    status["laeuft"] = False
    return neu


def starten(daten, spielt=None):
    """Den Hintergrund-Faden starten (kehrt sofort zurück; läuft schon einer, passiert nichts)."""
    global _faden
    if _faden is not None and _faden.is_alive():
        return _faden

    def lauf():
        try:
            cache_laden(daten)
            time.sleep(3.0)                            # erst die Oberfläche hochkommen lassen
            messen_lauf(daten, spielt)
        except Exception:
            status["laeuft"] = False
    _faden = threading.Thread(target=lauf, daemon=True, name="tm-stimmen")
    _faden.start()
    return _faden


def eigen_einpassen(spur, name, grundton, an=True):
    """Eine eigene Aufnahme (von Hand gewählt) in die Tonart stimmen, wenn sie einen klaren Ton hat.
    → Halbtöne oder None (nicht tonal, noch nicht gemessen oder „Klänge stimmen“ aus – dann bleibt die Spur unberührt)"""
    with _sperre:
        m = _cache.get(name)
    if not an or not m or m.get("ton") is None or m.get("sicher", 0) < SICHER_AB:
        return None
    d = (int(grundton) % 12 - float(m["ton"]) + 6) % 12 - 6
    spur["p"].update(tune=round(d, 2), keyref=int(grundton) % 12, folgt=1, grund=round(float(m["ton"]), 2))
    return round(d, 2)


def text():
    """Für die Menüzeile: „an · 12 eigene Klänge gemessen, 7 mit klarem Ton“"""
    if status["laeuft"] and status["gesamt"]:
        return f"misst … {status['fertig']}/{status['gesamt']}"
    with _sperre:
        n = len(_cache)
    return f"{n} eigene Klänge gemessen, {status['tonal']} mit klarem Ton" if n else ""
