# -*- coding: utf-8 -*-
"""
Tekk-Maschine – die eingebauten Klänge. Alles wird einmalig berechnet (keine fremden Samples, nichts zu laden)
und als WAV in <daten>/samples/werk abgelegt. Eigene WAVs kommen nach <daten>/samples/eigene.

Gruppen: kick · snare · hat · perc · fx  –  die Reihenfolge in WERK ist die feste Nummer eines Klangs.
"""
import os
import time
import wave

import numpy as np

RATE = 48000
HIER = os.path.dirname(os.path.abspath(__file__))
FREI_ORDNER = os.path.join(HIER, "samples", "frei")     # mitgelieferte freie Klänge (CC0), Dateiname „gruppe Name.wav“
FREI_AB = 48                                            # Sample-Plätze: 0–47 berechnete, 48–4095 freie, ab 4096 eigene (bis 0.74: 2048 – zu eng geworden)
EIGENE_AB = 4096
EIGENE_PLAETZE = 320
GRUPPEN = [("kick", "Kicks"), ("snare", "Snares & Claps"), ("hat", "Hats & Becken"), ("perc", "Percussion"),
           ("bass", "Bass"), ("ton", "Töne"), ("atmo", "Flächen & Dunkles"), ("psy", "Psy"), ("taste", "Tasten"), ("saite", "Saiten"), ("streich", "Streicher"), ("blas", "Bläser"), ("stimme", "Stimmen"),
           ("welt", "Welt"), ("fx", "Effekte"), ("pad", "Sprüche & Hupen")]
# Die Familie „Welt“ (ab 1.35): Trommeln und Instrumente anderer Kulturen. Kein eigener Ordner und kein eigener Namens-Anfang –
# die Klänge behalten ihr Fach (perc, hat, ton, saite, blas, fx) und stehen im Regal zusätzlich unter „Welt“ beisammen.
WELT = ("perc Tabla", "perc Darbuka", "perc Djembe", "perc Udu", "perc Conga", "perc Bongo", "perc Bobobo", "perc Rahmentrommel", "perc Cajon",
        "perc Maultrommel", "perc Gong", "perc Nepal-Glocke", "perc Tumba", "perc Timbales", "perc Guiro", "perc Agogo", "perc Cuica", "perc Schlitztrommel",
        "perc Didgeridoo", "hat Shaker", "hat Cabasa", "hat Fingerzimbel", "hat Schellen", "ton Kalimba", "ton Mbira", "ton Balafon", "ton Handpan",
        "ton Zungentrommel", "ton Klangschale", "saite Sitar", "saite Koto", "saite Dan Tranh", "saite Tanpura", "blas Didgeridoo", "blas Shehnai",
        "blas Panflöte", "blas Okarina", "taste Steeldrum", "fx Ozeantrommel", "fx Gong")


def _t(sek, rate):
    return np.arange(int(rate * sek), dtype=np.float64) / rate


def _env(t, ab, an=0.001):
    return np.minimum(1.0, t / an) * np.exp(-t / ab)


def _hp(x, a):
    """einfacher Hochpass (Differenz zum gleitenden Mittel)"""
    y = np.empty_like(x)
    m = 0.0
    for i in range(len(x)):
        m += (x[i] - m) * a
        y[i] = x[i] - m
    return y


def _lp(x, a):
    y = np.empty_like(x)
    m = 0.0
    for i in range(len(x)):
        m += (x[i] - m) * a
        y[i] = m
    return y


def _bp(x, rate, f, q=2.0):
    """Bandpass (Zustandsvariablen-Filter)"""
    g = np.tan(np.pi * min(f, rate * 0.45) / rate)
    k = 1.0 / q
    a1 = 1.0 / (1.0 + g * (g + k))
    a2 = g * a1
    a3 = g * a2
    ic1 = ic2 = 0.0
    y = np.empty_like(x)
    for i in range(len(x)):
        v3 = x[i] - ic2
        v1 = a1 * ic1 + a2 * v3
        v2 = ic2 + a2 * ic1 + a3 * v3
        ic1 = 2 * v1 - ic1
        ic2 = 2 * v2 - ic2
        y[i] = v1
    return y


def _kick(rate, f0, f1, fall, laenge, ab, drive=1.0, klick=0.3, knurr=0.0, seed=1):
    t = _t(laenge, rate)
    f = f1 + (f0 - f1) * np.exp(-t / fall)
    ph = 2 * np.pi * np.cumsum(f) / rate
    x = np.sin(ph) * _env(t, ab, 0.0005)
    if knurr:
        x += knurr * np.sin(ph * 2.0) * _env(t, ab * 0.6)
    z = np.random.default_rng(seed).standard_normal(len(t))
    x += klick * z * np.exp(-t / 0.003)
    x = np.tanh(x * drive) / np.tanh(min(drive, 3.0))
    x *= 0.25 + 0.75 * np.exp(-t / (ab * 0.8))               # auch verzerrt muss die Kick abklingen, sonst hüpft nichts
    x[-200:] *= np.linspace(1, 0, 200)
    return x


def _rausch(rate, laenge, seed):
    return np.random.default_rng(seed).standard_normal(int(rate * laenge))


def _snare(rate, ton, ab_ton, ab_r, farbe, seed):
    t = _t(0.32, rate)
    z = _rausch(rate, 0.32, seed)
    r = _bp(z, rate, farbe, 0.8) * _env(t, ab_r)
    f = ton * (1 + 0.5 * np.exp(-t / 0.012))
    k = np.sin(2 * np.pi * np.cumsum(f) / rate) * _env(t, ab_ton)
    return np.tanh((0.9 * r + 0.7 * k) * 1.6)


def _clap(rate, seed, ab=0.09):
    t = _t(0.35, rate)
    z = _bp(_rausch(rate, 0.35, seed), rate, 1300, 1.2)
    e = np.zeros(len(t))
    for d in (0.0, 0.011, 0.021, 0.032):
        m = t >= d
        e[m] = np.maximum(e[m], np.exp(-(t[m] - d) / (0.006 if d < 0.03 else ab)))
    return np.tanh(z * e * 2.6)


def _hat(rate, laenge, ab, hell, seed):
    t = _t(laenge, rate)
    x = np.zeros(len(t))
    for f in (2057.0, 3113.0, 4129.0, 5381.0, 6547.0, 8011.0):
        x += np.sign(np.sin(2 * np.pi * f * hell * t))
    x = x / 6 + 0.5 * _rausch(rate, laenge, seed)[:len(t)]
    x = _hp(_hp(x, 0.55), 0.5)
    return np.tanh(x * _env(t, ab, 0.0005) * 1.5)


def _ton_perc(rate, f, ab, fall=0.0, ober=0.0, laenge=0.3):
    t = _t(laenge, rate)
    fr = f * (1 + fall * np.exp(-t / 0.02))
    ph = 2 * np.pi * np.cumsum(fr) / rate
    return (np.sin(ph) + ober * np.sin(ph * 1.504)) * _env(t, ab) / (1 + ober)


def _alle(rate):
    s = {}
    # ---- Kicks ----
    s["kick/Tekk Hart"] = _kick(rate, 320, 52, 0.035, 0.42, 0.20, drive=4.5, klick=0.5, knurr=0.3)
    s["kick/Bounce"] = _kick(rate, 260, 46, 0.06, 0.48, 0.24, drive=2.6, klick=0.3)
    s["kick/Rund"] = _kick(rate, 180, 48, 0.03, 0.40, 0.16, drive=1.4, klick=0.2)
    s["kick/Punch"] = _kick(rate, 400, 58, 0.018, 0.30, 0.11, drive=2.2, klick=0.6)
    s["kick/Rumpel"] = _kick(rate, 220, 41, 0.05, 0.75, 0.42, drive=3.4, klick=0.25, knurr=0.4)
    s["kick/Säge"] = _kick(rate, 500, 55, 0.045, 0.50, 0.26, drive=9.0, klick=0.7, knurr=0.6)
    s["kick/Weich"] = _kick(rate, 120, 44, 0.04, 0.50, 0.22, drive=1.0, klick=0.05)
    # ---- Snares und Claps ----
    s["snare/Clap"] = _clap(rate, 5)
    s["snare/Clap Lang"] = _clap(rate, 6, ab=0.16)
    s["snare/Snare"] = _snare(rate, 190, 0.06, 0.10, 2400, 7)
    s["snare/Snare Hart"] = _snare(rate, 230, 0.04, 0.07, 3600, 8)
    s["snare/Rim"] = _ton_perc(rate, 1700, 0.012, ober=0.8, laenge=0.08) * 0.9
    # ---- Hats ----
    s["hat/Zu"] = _hat(rate, 0.09, 0.022, 1.0, 11)
    s["hat/Zu Hell"] = _hat(rate, 0.07, 0.014, 1.35, 12)
    s["hat/Offen"] = _hat(rate, 0.42, 0.16, 1.0, 13)
    s["hat/Offen Hell"] = _hat(rate, 0.32, 0.10, 1.3, 14)
    s["hat/Ride"] = _hat(rate, 0.8, 0.35, 0.72, 15) * 0.8
    s["hat/Shaker"] = _hp(_rausch(rate, 0.11, 16), 0.6) * np.minimum(1, _t(0.11, rate) / 0.02) * np.exp(-_t(0.11, rate) / 0.03) * 0.6
    # ---- Percussion ----
    s["perc/Tom Tief"] = _ton_perc(rate, 95, 0.16, fall=0.7, laenge=0.45)
    s["perc/Tom Hoch"] = _ton_perc(rate, 170, 0.11, fall=0.6, laenge=0.32)
    s["perc/Conga"] = _ton_perc(rate, 310, 0.07, fall=0.15, ober=0.3, laenge=0.22)
    s["perc/Kuhglocke"] = np.tanh((np.sign(np.sin(2 * np.pi * 545 * _t(0.3, rate))) + np.sign(np.sin(2 * np.pi * 815 * _t(0.3, rate))))
                                  * _env(_t(0.3, rate), 0.07) * 0.6)
    s["perc/Holz"] = _ton_perc(rate, 880, 0.03, ober=0.5, laenge=0.12)
    s["perc/Blip"] = _ton_perc(rate, 1320, 0.05, fall=1.5, laenge=0.15) * 0.8
    s["perc/Handpan"] = (lambda t: (np.sin(2 * np.pi * 220 * t) + 0.5 * np.sin(2 * np.pi * 440 * t) * np.exp(-t / 0.3)
                                    + 0.35 * np.sin(2 * np.pi * 660 * t) * np.exp(-t / 0.2)) * _env(t, 0.5, 0.003) / 1.6)(_t(1.4, rate))
    # ---- Effekte ----
    t = _t(1.6, rate)
    s["fx/Crash"] = _hp(_rausch(rate, 1.6, 21), 0.4) * _env(t, 0.45) * 0.8
    t = _t(0.35, rate)
    s["fx/Laser"] = np.sin(2 * np.pi * np.cumsum(3200 * np.exp(-t / 0.05) + 120) / rate) * _env(t, 0.12)
    t = _t(1.5, rate)
    s["fx/Rückwärts"] = _hp(_rausch(rate, 1.5, 22), 0.3) * (t / t[-1]) ** 3 * 0.7
    t = _t(0.5, rate)
    s["fx/Sirene"] = np.tanh(3.0 * np.sin(2 * np.pi * np.cumsum(700 + 500 * np.sin(2 * np.pi * 7 * t)) / rate)) * _env(t, 0.25, 0.01) * 0.5
    t = _t(0.9, rate)
    s["fx/Wumms"] = np.tanh(np.sin(2 * np.pi * np.cumsum(38 + 90 * np.exp(-t / 0.12)) / rate) * 3) * _env(t, 0.4) \
        + 0.3 * _lp(_rausch(rate, 0.9, 23), 0.05) * _env(t, 0.3)
    t = _t(0.25, rate)
    s["fx/Stimme"] = (_bp(np.sign(np.sin(2 * np.pi * 150 * t)), rate, 800, 6) + _bp(np.sign(np.sin(2 * np.pi * 150 * t)), rate, 1200, 6)) \
        * _env(t, 0.1, 0.01) * 0.7
    return s


NAMEN = ["kick/Tekk Hart", "kick/Bounce", "kick/Rund", "kick/Punch", "kick/Rumpel", "kick/Säge", "kick/Weich",
         "snare/Clap", "snare/Clap Lang", "snare/Snare", "snare/Snare Hart", "snare/Rim",
         "hat/Zu", "hat/Zu Hell", "hat/Offen", "hat/Offen Hell", "hat/Ride", "hat/Shaker",
         "perc/Tom Tief", "perc/Tom Hoch", "perc/Conga", "perc/Kuhglocke", "perc/Holz", "perc/Blip", "perc/Handpan",
         "fx/Crash", "fx/Laser", "fx/Rückwärts", "fx/Sirene", "fx/Wumms", "fx/Stimme"]
WERK_VERSION = "3"   # 3: fx/Sirene mit runden Kanten


def nummer(name):
    return NAMEN.index(name)


def wav_schreiben(pfad, x, rate):
    x = np.asarray(x, dtype=np.float64)
    spitze = float(np.max(np.abs(x))) or 1.0
    d = (x / spitze * 0.89 * 32767).astype("<i2")
    with wave.open(pfad + ".neu", "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(d.tobytes())
    os.replace(pfad + ".neu", pfad)


def wav_lesen(pfad, rate, max_sek=30.0):
    """WAV (8/16/24/32 Bit, beliebig viele Kanäle) → float32 mono in der Rate der Maschine."""
    with wave.open(pfad) as w:
        ch, br, r = w.getnchannels(), w.getsampwidth(), w.getframerate()
        roh = w.readframes(min(w.getnframes(), int(r * max_sek)))
    if br == 1:
        a = (np.frombuffer(roh, dtype=np.uint8).astype(np.float32) - 128) / 128
    elif br == 2:
        a = np.frombuffer(roh, dtype="<i2").astype(np.float32) / 32768
    elif br == 3:
        b = np.frombuffer(roh, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        a = ((b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)) << 8 >> 8).astype(np.float32) / 8388608
    elif br == 4:
        a = np.frombuffer(roh, dtype="<i4").astype(np.float32) / 2147483648
    else:
        raise ValueError("unbekanntes WAV-Format")
    a = a[:len(a) // ch * ch].reshape(-1, ch).mean(axis=1)
    if r != rate and len(a) > 1:
        n = int(len(a) * rate / r)
        # in Häppchen umrechnen und dazwischen kurz abgeben: in der Ton-Maschine darf das Laden den Ton-Faden nie aufhalten
        x = np.arange(len(a))
        raus = np.empty(n, np.float32)
        schritt = (len(a) - 1) / max(1, n - 1)
        for i in range(0, n, 8192):
            raus[i:i + 8192] = np.interp(np.arange(i, min(n, i + 8192)) * schritt, x, a)
            time.sleep(0)
        a = raus
    a = np.concatenate([a, np.zeros(2)]).astype(np.float32)
    return np.ascontiguousarray(a)


def werk_ordner(daten):
    return os.path.join(daten, "samples", "werk")


def eigene_ordner(daten):
    return os.path.join(daten, "samples", "eigene")


# Für hoch gestimmte Töne: Fassungen mit halber und viertel Abtastrate, vorher sauber tiefpass-gefiltert (Halbband, 47 Abgriffe,
# Blackman-Fenster). Die Ton-Maschine liest ab rund +6 Halbtönen aus ihnen – sonst falten sich die Höhen zurück und es kratzt.
# Dieselben Zahlen stehen in der Handy-App (kern.js: halbieren).
def _halbband():
    import numpy as np
    n = 47
    i = np.arange(n)
    k = i - (n - 1) / 2
    w = 0.42 - 0.5 * np.cos(2 * np.pi * i / (n - 1)) + 0.08 * np.cos(4 * np.pi * i / (n - 1))
    h = np.where(k == 0, 0.5, np.sin(np.pi * 0.5 * k) / (np.pi * np.where(k == 0, 1, k))) * w
    return (h / h.sum()).astype(np.float64)


def halbieren(x):
    """→ dieselbe Aufnahme mit halber Abtastrate (float32, mit vier Nullen dahinter wie der Klang selbst)"""
    import numpy as np
    x = np.asarray(x, dtype=np.float64)
    if len(x) < 64:
        return None
    y = np.convolve(x, _halbband())[23:23 + len(x)][::2]
    return np.concatenate([y, np.zeros(4)]).astype(np.float32)


def oktaven(x):
    """→ (halbe, viertel) Abtastrate – oder (None, None) bei sehr kurzen Klängen"""
    h1 = halbieren(x)
    h2 = halbieren(h1[:-4]) if h1 is not None else None
    return h1, h2


def werk_bauen(daten, rate=RATE, melden=None):
    """Legt die eingebauten Klänge an, falls sie fehlen (oder für eine andere Rate/Version gebaut wurden)."""
    ziel = werk_ordner(daten)
    os.makedirs(ziel, exist_ok=True)
    os.makedirs(eigene_ordner(daten), exist_ok=True)
    marke = os.path.join(ziel, ".stand")
    soll = f"{WERK_VERSION} {rate}"
    try:
        with open(marke) as f:
            if f.read().strip() == soll and all(os.path.isfile(pfad(daten, i)) for i in range(len(NAMEN))):
                return False
    except OSError:
        pass
    klaenge = _alle(rate)
    for i, name in enumerate(NAMEN):
        if melden:
            melden(i / len(NAMEN), name.split("/")[1])
        wav_schreiben(pfad(daten, i), klaenge[name], rate)
    with open(marke, "w") as f:
        f.write(soll)
    return True


def pfad(daten, nr):
    g, n = NAMEN[nr].split("/")
    return os.path.join(werk_ordner(daten), f"{nr:02d} {g} {n}.wav")


def eigene_liste(daten):
    o = eigene_ordner(daten)
    try:
        return sorted((f for f in os.listdir(o) if f.lower().endswith(".wav")), key=str.lower)[:300]
    except OSError:
        return []



_frei = None
_werk_frei = set()


def pack_ordner():
    """Klänge aus gekauften Packs: liegen nur auf diesem Gerät (pack.py baut sie aus dem privaten Repo des Besitzers) –
    sie verhalten sich wie die freien Klänge, stehen aber nie im öffentlichen Repo."""
    return os.path.join(os.environ.get("TM_DATEN", "/zynthian/zynthian-my-data/tekkmaschine"), "samples", "pack")


def frei_liste():
    """Namen der freien Klänge („kick Tek“), sortiert – ihre Stelle bestimmt den Sample-Platz.
    Erst die mitgelieferten, dahinter die aus dem Pack: so behalten die mitgelieferten immer ihren Platz."""
    global _frei, _werk_frei
    if _frei is None:
        try:
            werk = sorted(f[:-4] for f in os.listdir(FREI_ORDNER) if f.endswith(".wav"))[:EIGENE_AB - FREI_AB]
        except OSError:
            werk = []
        try:
            da = set(werk)
            pack = sorted(f[:-4] for f in os.listdir(pack_ordner()) if f.endswith(".wav") and f[:-4] not in da)
        except OSError:
            pack = []
        _werk_frei = set(werk)
        _frei = (werk + pack)[:EIGENE_AB - FREI_AB]
    return _frei


def neu_lesen():
    """Nach dem Holen eines Packs: Listen und Messwerte frisch einlesen."""
    global _frei, _merkmale
    _frei = _merkmale = None


def pack_da():
    frei_liste()
    return len(_frei) - len(_werk_frei)


def frei_pfad(name):
    frei_liste()
    return os.path.join(FREI_ORDNER if name in _werk_frei else pack_ordner(), name + ".wav")


def frei_slot(name):
    try:
        return FREI_AB + frei_liste().index(name)
    except ValueError:
        return None


def auswahl(gruppe):
    """Alle Klänge einer Gruppe als Kennung: „kick/Tekk Hart“ (berechnet) oder „frei/kick Tek“ (mitgeliefert)."""
    if gruppe == "welt":
        return ["frei/" + n for n in frei_liste() if n.startswith(WELT)]
    return [n for n in NAMEN if n.startswith(gruppe + "/")] + ["frei/" + n for n in frei_liste() if n.startswith(gruppe + " ")]


def platz(kennung):
    """Kennung → (Sample-Platz, Eintrag für spur["eigen"])"""
    if kennung.startswith("frei/"):
        s = frei_slot(kennung[5:])
        if s is not None:
            return s, kennung
        return 0, ""
    return NAMEN.index(kennung), ""



# ---------------------------------------------------------------------------------------------------------
# Vermessene Klänge (samples/merkmale.json, gebaut von werkzeug/klang_messen.py): danach wird gewählt, gepegelt, gestimmt
# ---------------------------------------------------------------------------------------------------------
_merkmale = None
_geraet = {}                                            # am Gerät gemessene Tonhöhen (stimmen.py): eigene Aufnahmen, Pack-Klänge ohne Messwerte
_gegenprobe = None                                      # samples/stimmung.json: Gegenprobe der Tonhöhen (werkzeug/stimmung_pruefen.py)
STIMMEN = True                                          # Einstellung „Klänge stimmen“ (mastering.py setzt sie aus den Einstellungen)


def geraet_merkmale(d):
    """Die am Gerät gemessenen Tonhöhen übernehmen (Kennung → {"ton", "sicher"}) – sie gelten nur, wo nichts mitgeliefert ist."""
    global _geraet
    _geraet = dict(d or {})


def mitgeliefert():
    """Kennungen, zu denen Messwerte mitkamen (Repo und Pack-Rezept)"""
    merkmal("")
    return set(_merkmale or ())


def gegenprobe(kennung):
    """Was die Gegenprobe zu diesem Klang sagt: "ok" (zwei unabhängige Messungen einig), "unsicher" (uneinig – wird nicht gestimmt)
    oder None (nicht tonal oder nicht geprüft)."""
    global _gegenprobe
    if _gegenprobe is None:
        try:
            import json
            with open(os.path.join(HIER, "samples", "stimmung.json"), encoding="utf-8") as f:
                _gegenprobe = json.load(f).get("klaenge", {})
        except (OSError, ValueError, AttributeError):
            _gegenprobe = {}
    e = _gegenprobe.get(kennung)
    return e[3] if isinstance(e, list) and len(e) > 3 else None


ROLLE_DB = {"kick": 0.0, "snare": -4.5, "hat": -10.5, "offen": -12.0, "perc": -8.0, "fx": -9.0, "ton": -8.0}
KICK_BEZUG = -10.0                                      # so laut ist eine typische Kick bei Pegel 1,0


def merkmal(kennung):
    global _merkmale
    if _merkmale is None:
        try:
            import json
            with open(os.path.join(HIER, "samples", "merkmale.json"), encoding="utf-8") as f:
                _merkmale = json.load(f)
        except (OSError, ValueError):
            _merkmale = {}
        try:                                                # Messwerte der Pack-Klänge (kommen mit dem Rezept)
            import json
            with open(os.path.join(pack_ordner(), "merkmale.json"), encoding="utf-8") as f:
                for k_, v_ in json.load(f).items():
                    _merkmale.setdefault(k_, v_)
        except (OSError, ValueError):
            pass
    m = _merkmale.get(kennung)
    if m is None and kennung in _geraet:                    # nur am Gerät gemessen: Tonhöhe ja, Pegel und Farbe unbekannt
        g = _geraet[kennung]
        return {"ton": g.get("ton"), "sicher": g.get("sicher", 0.0) if g.get("sicher", 0.0) >= 0.6 else 0.0, "laut": -12.0, "hell": 1500, "lang": 0.5, "flach": 0.0, "geraet": True}
    return m


def becken(art):
    """Hats, die sich für die Rolle eignen: „zu“ = kurz, hell, ohne eigenen Ton · „offen“ = länger, hell, ohne eigenen Ton"""
    raus = []
    for k in auswahl("hat"):
        m = merkmal(k)
        if not m or m["sicher"] > 0.35:
            continue
        if art == "zu" and 0.02 <= m["lang"] <= 0.2 and m["hell"] >= 5000:
            raus.append(k)
        elif art == "offen" and 0.2 < m["lang"] <= 1.0 and m["hell"] >= 4500:
            raus.append(k)
    return raus


def snares():
    """Snares und Claps ohne Ausreißer: nicht zu kurz, nicht zu lang, weder dumpf noch schrill, kein Pfeifton"""
    return [k for k in auswahl("snare") if (merkmal(k) or {}).get("sicher", 1) <= 0.6 and 0.08 <= merkmal(k)["lang"] <= 0.45 and 1500 <= merkmal(k)["hell"] <= 6500]


LAGEN_GRUPPEN = ("taste", "saite", "streich", "blas", "bass", "ton", "stimme")


def lagen(kennung, hoechstens=7):
    """Weitere Aufnahmen desselben Instruments („frei/streich Violine 1…6“): [(Kennung, Halbtöne über diesem Klang, Pegel-Ausgleich)].
    Nur wenn die Familie verlässlich vermessen ist und die Töne mit der Nummer steigen – sonst lieber keine Lagen."""
    if not kennung.startswith("frei/"):
        return []
    name = kennung[5:]
    teile = name.rsplit(" ", 1)
    if len(teile) != 2 or not teile[1].isdigit() or name.split(" ")[0] not in LAGEN_GRUPPEN:
        return []
    ich = merkmal(kennung)
    if not ich or ich["ton"] is None or ich["sicher"] < 0.55:
        return []
    familie = []
    for n in frei_liste():
        t_ = n.rsplit(" ", 1)
        if len(t_) == 2 and t_[0] == teile[0] and t_[1].isdigit():
            m = merkmal("frei/" + n)
            if not m or m["ton"] is None or m["sicher"] < 0.55:
                return []                                   # ein unsicheres Mitglied: die ganze Familie bleibt einlagig
            familie.append((int(t_[1]), "frei/" + n, m))
    familie.sort()
    toene = [m["ton"] for _, _, m in familie]
    if len(familie) < 2 or any(b_ - a_ < 1.5 for a_, b_ in zip(toene, toene[1:])) or toene[-1] - toene[0] > 62:
        return []
    raus = [(k_, round(m["ton"] - ich["ton"], 2), round(max(0.5, min(2.0, 10 ** ((ich["laut"] - m["laut"]) / 20.0))), 3))
            for _, k_, m in familie if k_ != kennung]
    raus.sort(key=lambda e: abs(e[1]))
    return raus[:hoechstens]


def rauschig(kennung):
    """Ist der Klang vor allem Rauschen (kein klarer Ton, breites oder helles Spektrum)?"""
    m = merkmal(kennung)
    return bool(m) and ((m["sicher"] < 0.3 and (m["flach"] > 0.06 or m["hell"] > 3500)) or (m["sicher"] < 0.25 and m["lang"] >= 2.0 and m["ton"] is None))


def pegel(kennung, rolle, grenzen=(0.2, 1.2)):
    """Pegel, mit dem der Klang in seiner Rolle gleich laut wirkt wie jeder andere an dieser Stelle."""
    m = merkmal(kennung)
    if not m:
        return {"kick": 1.0, "snare": 0.7, "hat": 0.5, "offen": 0.45, "perc": 0.5, "fx": 0.5, "ton": 0.5}[rolle]
    v = 10 ** ((KICK_BEZUG + ROLLE_DB[rolle] - m["laut"]) / 20.0)
    if rolle == "kick":
        grenzen = (0.6, 1.2)
    if rolle == "fx":
        # Effekte nie hochziehen – und Rauschen (Regen, Knistern, Crash, Rückwärts-Becken, Aufbauten) nur als leiser Hintergrund:
        # gleich laut gepegelt wie ein Instrument, deckt breites Rauschen alles zu
        grenzen = (0.1, 0.6)
        if rauschig(kennung):
            v *= 0.3 if m["lang"] >= 1.0 else 0.55
            grenzen = (0.06, 0.3 if m["lang"] >= 1.0 else 0.45)
    return round(max(grenzen[0], min(grenzen[1], v)), 3)


def stimmung(kennung, grundton, ziele=(0,), weit=6.0, sicher=0.55):
    """Um wie viele Halbtöne (mit Nachkomma) muss der Klang verschoben werden, damit sein Ton auf dem Grundton der
    Tonart liegt (oder auf einem der „ziele“ = Halbtöne über dem Grundton)? None, wenn er keinen klaren Ton hat."""
    m = merkmal(kennung)
    if not m or m["ton"] is None or m["sicher"] < sicher or gegenprobe(kennung) == "unsicher":
        return None
    if not STIMMEN:
        # „Klänge stimmen“ aus: Melodie-Instrumente werden nur in ganzen Halbtönen in die Tonart gesetzt (ohne Cent-Korrektur –
        # sonst könnten sie gar keine Melodie spielen); Kicks, Toms und Percussion bleiben, wie sie aufgenommen sind
        if weit < 6.0 or tuple(ziele) != (0,):
            return None
    beste = None
    for z in ziele:
        d = ((grundton + z) - m["ton"] + 6) % 12 - 6          # kürzester Weg zur Zielklasse
        if beste is None or abs(d) < abs(beste):
            beste = d
    if not STIMMEN:
        beste = float(round(beste))
    return round(beste, 2) if abs(beste) <= weit else None


if __name__ == "__main__":                              # eigener Prozess, damit der Ton währenddessen nicht stockt
    import sys
    werk_bauen(sys.argv[1], int(sys.argv[2]), lambda a, n: print(f"W {a:.2f} {n}", flush=True))
