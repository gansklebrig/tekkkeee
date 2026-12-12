#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Klänge stimmen (ab 1.39): die Tonhöhen-Messung (stimmen.py), der Weg am Gerät (Hintergrund-Faden, Zwischenspeicher), der
Schalter „Klänge stimmen“, die Tabelle der Gegenprobe – und ob gewürfelte Tracks wirklich auf den Cent in der Tonart liegen.

  python3 tests/stimmen_test.py"""
import json
import os
import sys
import tempfile
import time
import wave

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
sys.path.insert(0, WURZEL)
TMP = tempfile.mkdtemp(prefix="tm-stimmen-")
os.environ["TM_DATEN"] = TMP
os.environ.update(TM_TON_SHM=TMP + "/zustand", TM_UI_SOCK=TMP + "/ui", TM_TON_SOCK=TMP + "/ton")

import numpy as np  # noqa: E402

import generator  # noqa: E402
import klang  # noqa: E402
import modell as M  # noqa: E402
import schliff  # noqa: E402
import stimmen  # noqa: E402

SR = 48000
fehler = []


def pruefe(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text)
    if not ok:
        fehler.append(text)


def ton(midi, sek=1.2, teiltoene=(1.0, 0.5, 0.3, 0.2), ab=0.5, rate=SR):
    t = np.arange(int(sek * rate)) / rate
    f = 440.0 * 2 ** ((midi - 69) / 12)
    x = sum(a * np.sin(2 * np.pi * f * (i + 1) * t) for i, a in enumerate(teiltoene))
    return (x * np.minimum(1, t / 0.004) * np.exp(-t / ab) * 0.4).astype(np.float64)


def wav(pfad, x, rate=SR):
    with wave.open(pfad, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def klasse(a, b):
    return (a - b + 6) % 12 - 6


print("Messung: bekannte Töne auf wenige Cent genau, Rauschen und Klicks gelten als nicht tonal")
for midi in (33.0, 40.37, 52.0, 59.83, 64.12, 71.5, 80.25):
    m, s = stimmen.tonhoehe(ton(midi), SR)
    pruefe(m is not None and abs(m - midi) < 0.05 and s >= 0.6, f"Ton {midi}: gemessen {m} (sicher {s})")
m, s = stimmen.tonhoehe(ton(45.3, rate=44100), 44100)
pruefe(m is not None and abs(m - 45.3) < 0.05, f"andere Abtastrate (44,1 kHz): {m}")
rausch = np.random.default_rng(3).standard_normal(SR) * np.exp(-np.arange(SR) / (0.2 * SR)) * 0.3
m, s = stimmen.tonhoehe(rausch, SR)
pruefe(m is None or s < 0.6, f"Rauschen ist nicht tonal (sicher {s})")
klick = np.zeros(SR // 4)
klick[:40] = 0.8
m, s = stimmen.tonhoehe(klick, SR)
pruefe(m is None or s < 0.6, f"ein Klick ist nicht tonal (sicher {s})")
m, s = stimmen.tonhoehe(np.zeros(SR), SR)
pruefe(m is None, "Stille ist nicht tonal")
# Glocke mit unharmonischen Teiltönen: lieber „unsicher“ als ein falscher Ton
t_ = np.arange(SR) / SR
glocke = sum(a * np.sin(2 * np.pi * f * t_) for f, a in ((523.0, 0.5), (1193.0, 0.5), (1711.0, 0.45), (2377.0, 0.4))) * np.exp(-t_ / 0.4) * 0.3
m, s = stimmen.tonhoehe(glocke, SR)
pruefe(m is None or s < 0.6 or abs(klasse(m, 72.0)) < 0.5, f"unharmonische Glocke: unsicher oder der tiefste Teilton ({m}, sicher {s})")
note, cent = stimmen.beschreiben(57.25)
pruefe((note, cent) == ("A3", 25), f"Beschreibung: 57,25 → {note} {cent:+d} Cent")

print("Gerät: eigene Aufnahmen werden im Hintergrund gemessen und im Daten-Ordner gemerkt")
eig = klang.eigene_ordner(TMP)
os.makedirs(eig, exist_ok=True)
wav(os.path.join(eig, "Meine Flöte.wav"), ton(62.31))
wav(os.path.join(eig, "Mein Bass.wav"), ton(37.82, teiltoene=(1.0, 0.6, 0.2), rate=44100), 44100)
wav(os.path.join(eig, "Geraschel.wav"), rausch)
with open(os.path.join(eig, "Kaputt.wav"), "wb") as f:
    f.write(b"RIFF kein WAV")
t0 = time.time()
faden = stimmen.starten(TMP)
pruefe(time.time() - t0 < 0.2, f"der Start kehrt sofort zurück ({(time.time() - t0) * 1000:.0f} ms) – nichts blockiert")
pruefe(faden.daemon and faden.name == "tm-stimmen", "eigener Hintergrund-Faden (nie der Ton-Rückruf)")
faden.join(30)
pruefe(not faden.is_alive(), "der Lauf endet von selbst")
try:
    with open(os.path.join(TMP, "stimmung.json"), encoding="utf-8") as f:
        cache = json.load(f)
except (OSError, ValueError):
    cache = {}
pruefe(set(cache) == {"Meine Flöte.wav", "Mein Bass.wav", "Geraschel.wav", "Kaputt.wav"}, f"Zwischenspeicher im Daten-Ordner: {sorted(cache)}")
pruefe(abs((cache.get("Meine Flöte.wav") or {}).get("ton", 0) - 62.31) < 0.05, "die Flöte ist auf den Cent gemessen")
pruefe(abs((cache.get("Mein Bass.wav") or {}).get("ton", 0) - 37.82) < 0.05, "der Bass (44,1 kHz) ebenso")
pruefe((cache.get("Geraschel.wav") or {}).get("sicher", 1) < 0.6 and (cache.get("Kaputt.wav") or {}).get("ton", 1) is None, "Geraschel und kaputte Datei: nicht tonal, kein Absturz")
m = klang.merkmal("Meine Flöte.wav")
pruefe(bool(m) and abs(m["ton"] - 62.31) < 0.05 and m["sicher"] >= 0.6, "die Klang-Verwaltung kennt den gemessenen Ton")
pruefe(klang.stimmung("Geraschel.wav", 0) is None, "ein nicht tonaler Klang wird nie gestimmt")
pruefe(stimmen.messen_lauf(TMP) == 0, "zweiter Lauf: nichts neu zu messen (der Zwischenspeicher gilt)")
wav(os.path.join(eig, "Meine Flöte.wav"), ton(65.0, sek=1.0))
pruefe(stimmen.messen_lauf(TMP) == 1 and abs(klang.merkmal("Meine Flöte.wav")["ton"] - 65.0) < 0.05, "geänderte Datei: wird neu gemessen")
os.remove(os.path.join(eig, "Geraschel.wav"))
stimmen.messen_lauf(TMP)
pruefe(klang.merkmal("Geraschel.wav") is None, "gelöschte Aufnahme: ihr Messwert geht mit")
wartet = {"n": 0}


def spielt():
    wartet["n"] += 1
    return wartet["n"] < 3


wav(os.path.join(eig, "Neu.wav"), ton(50.0, sek=0.8))
t0 = time.time()
stimmen.messen_lauf(TMP, spielt)
pruefe(wartet["n"] >= 3 and time.time() - t0 >= 1.9, "solange Musik läuft, wartet der Lauf")
sp = {"p": dict(M.P_STANDARD), "eigen": "Meine Flöte.wav"}
st = stimmen.eigen_einpassen(sp, "Meine Flöte.wav", 2)                    # Tonart D
pruefe(st is not None and abs(klasse(65.0 + st, 2)) < 0.03 and sp["p"]["folgt"] == 1, f"eigene Aufnahme von Hand gewählt: auf D gestimmt ({st:+.2f})")
sp2 = {"p": dict(M.P_STANDARD), "eigen": "Meine Flöte.wav"}
pruefe(stimmen.eigen_einpassen(sp2, "Meine Flöte.wav", 2, an=False) is None and sp2["p"]["tune"] == 0, "„Klänge stimmen“ aus: die Aufnahme bleibt unberührt")
pruefe(stimmen.eigen_einpassen(sp2, "Kaputt.wav", 2) is None, "nicht tonal: bleibt unberührt")

print("Tabelle der mitgelieferten Klänge (samples/merkmale.json + Gegenprobe samples/stimmung.json)")
with open(os.path.join(WURZEL, "samples", "stimmung.json"), encoding="utf-8") as f:
    tab = json.load(f)
kl = tab["klaenge"]
pruefe(len(kl) > 1000 and tab["zahl"]["ok"] > 500, f"{len(kl)} tonale Klänge in der Tabelle, {tab['zahl']['ok']} von zwei unabhängigen Messungen bestätigt")
pruefe(all(isinstance(v, list) and -50 <= v[1] <= 50 and v[3] in ("ok", "bekannt", "allein", "unsicher") for v in kl.values()), "jede Zeile: Note, Cent (−50 … +50), Sicherheit, Urteil")
pruefe(all((klang.merkmal(k) or {}).get("ton") is not None for k in kl), "jeder Klang der Tabelle steht mit Ton in merkmale.json")
unsicher = [k for k, v in kl.items() if v[3] == "unsicher"]
pruefe(0 < len(unsicher) < 0.03 * len(kl) and all(klang.stimmung(k, g) is None for k in unsicher for g in (0, 5)), f"{len(unsicher)} Klänge mit widersprüchlicher Messung werden nicht gestimmt")
# Stichprobe: die Messung dieser Datei bestätigt die Tabelle
r = np.random.default_rng(5)
ok_kl = sorted(k for k, v in kl.items() if v[3] == "ok" and k.startswith("frei/"))
abw = []
for k in r.choice(ok_kl, 40, replace=False):
    x = klang.wav_lesen(klang.frei_pfad(k[5:]), SR)
    m2, s2 = stimmen.tonhoehe(x[:-2], SR)
    if m2 is not None:
        abw.append(abs(klasse(m2, klang.merkmal(k)["ton"])) * 100)
pruefe(len(abw) >= 36 and np.percentile(abw, 90) < 30, f"Stichprobe von 40 bestätigten Klängen: Abweichung im Mittel {np.mean(abw):.1f} Cent, 90 % unter {np.percentile(abw, 90):.1f} Cent")

print("Gewürfelte Tracks: jeder gestimmte Klang liegt auf den Cent in der Tonart")
klang.STIMMEN = True
gestimmt = kicks = n_tonal = 0
schlecht = []
for stil in generator.STIL_NAMEN:
    for saat in (3, 4):
        p = generator.erzeugen(stil, saat=saat)
        g = int(p["grundton"]) % 12
        sk = M.SKALEN.get(p.get("skala")) or M.SKALEN["Moll"]
        for t, sp_ in enumerate(p["spuren"]):
            q = sp_["p"]
            k = schliff._kennung(sp_)
            m = klang.merkmal(k) if k else None
            if not m or m.get("ton") is None or not q.get("folgt"):
                continue
            liegt = klasse(m["ton"] + float(q.get("tune", 0)), g)           # Halbtöne über dem Grundton
            ziele = (0, 7, -5) if t == 0 else tuple(sk) + tuple(s - 12 for s in sk)
            d = min(abs(klasse(liegt, z)) for z in ziele)
            gestimmt += 1
            kicks += t == 0
            n_tonal += t in (4, 5, 6)
            if d > 0.021:
                schlecht.append((stil, saat, t, k, round(d * 100)))
            if t == 0 and abs(float(q.get("tune", 0))) > 3.001:
                schlecht.append((stil, saat, t, k, "Kick weiter als 3 Halbtöne"))
pruefe(gestimmt > 80 and kicks >= 8 and n_tonal > 30, f"{gestimmt} gestimmte Klänge in {2 * len(generator.STIL_NAMEN)} Würfen (davon {kicks} Kicks, {n_tonal} Bass/Melodie/Fläche)")
pruefe(not schlecht, f"alle höchstens 2 Cent neben dem Ziel (Kick: Grundton oder Quinte, höchstens 3 Halbtöne) {schlecht[:4]}")

print("Schalter „Klänge stimmen“")
bass = next(k for k in ok_kl if k.startswith("frei/bass ") and abs(kl[k][1]) >= 8)
kick = next((k for k in sorted(kl) if k.startswith("frei/kick ") and kl[k][3] != "unsicher" and klang.stimmung(k, 0, (0, 7), weit=3.0, sicher=0.6) is not None), None)
an_b = klang.stimmung(bass, 0)
klang.STIMMEN = False
aus_b = klang.stimmung(bass, 0)
pruefe(aus_b is not None and aus_b == round(aus_b) and abs(an_b - aus_b) <= 0.5 and an_b != aus_b, f"aus: Melodie-Klänge nur in ganzen Halbtönen ({bass}: an {an_b:+.2f}, aus {aus_b:+.0f})")
pruefe(kick is not None and klang.stimmung(kick, 0, (0, 7), weit=3.0, sicher=0.6) is None, "aus: Kicks bleiben, wie sie aufgenommen sind")
p_aus = generator.erzeugen("Downtempo", saat=3)
klang.STIMMEN = True
p_an = generator.erzeugen("Downtempo", saat=3)
pruefe(json.dumps([s_["eigen"] for s_ in p_an["spuren"]]) == json.dumps([s_["eigen"] for s_ in p_aus["spuren"]]), "der Schalter ändert nur die Stimmung, nicht den Wurf")
klang.STIMMEN = False
weg = schliff.stimmung_neu(p_an)
klang.STIMMEN = True
hin = schliff.stimmung_neu(p_an)
pruefe(len(weg) >= 1 and {t for t, _ in weg} == {t for t, _ in hin}, f"umschalten wirkt sofort auf den laufenden Track ({len(weg)} Spuren neu gestimmt, zurück ebenso)")
pruefe(all(abs(a[1] - b[1]) <= 3.0 for a, b in zip(sorted(weg), sorted(hin))), "… und bleibt dabei in der Nähe (kein Sprung in eine andere Lage)")

print("Am Kern: ein gestimmter Klang klingt wirklich auf dem Ziel-Ton")
import maschine  # noqa: E402


def am_kern(x, tune):
    k_ = maschine.Kern(SR)
    k_.sample_setzen(60, np.concatenate([x, np.zeros(2)]).astype(np.float32))
    for pi_, v in (("typ", 0), ("sample", 60), ("tune", tune), ("vol", 0.8), ("rev", 0), ("dly", 0), ("decay", 1.0), ("cut", 1.0)):
        k_.befehl(k_.lib.tm_set_p, 4, M.PI[pi_], float(v))
    k_.befehl(k_.lib.tm_trigger, 4, 0, 110)
    a, b = np.zeros(256, np.float32), np.zeros(256, np.float32)
    aus = []
    for _ in range(int(1.0 * SR / 256)):
        k_.block(256, None, None, a, b, [])
        aus.append((a + b) / 2)
    return stimmen.tonhoehe(np.concatenate(aus).astype(np.float64), SR)[0]


for quelle, ziel in ((61.37, 4), (47.8, 9), (70.52, 0)):                   # eine verstimmte Aufnahme → auf E, A, C
    st = (ziel - quelle + 6) % 12 - 6
    m3 = am_kern(ton(quelle), round(st, 2))
    pruefe(m3 is not None and abs(klasse(m3, ziel)) < 0.03, f"Aufnahme auf {quelle} um {st:+.2f} Halbtöne gestimmt klingt auf {M.NOTEN[ziel]} ({klasse(m3 or 0, ziel) * 100:+.1f} Cent)")
echt = None
for k in ok_kl:                                                            # ein echter Bass, dessen Ton über die ganze Länge steht
    if k.startswith(("frei/bass ", "frei/saite ", "frei/taste ")):
        x = klang.wav_lesen(klang.frei_pfad(k[5:]), SR)[:-2].astype(np.float64)
        m2, s2 = stimmen.tonhoehe(x, SR)
        if m2 is not None and s2 >= 0.9 and abs(klasse(m2, klang.merkmal(k)["ton"])) < 0.03:
            echt = (k, x)
            break
pruefe(echt is not None, "ein echter Klang mit stehendem Ton für die Probe am Kern")
if echt:
    m3 = am_kern(echt[1], klang.stimmung(echt[0], 4))
    pruefe(m3 is not None and abs(klasse(m3, 4)) < 0.06, f"{echt[0]} gestimmt klingt auf E (Abweichung {klasse(m3 or 0, 4) * 100:+.1f} Cent)")

print()
if fehler:
    print(f"{len(fehler)} Fehler:")
    for f_ in fehler:
        print("  –", f_)
    sys.exit(1)
print("Alles in Ordnung.")
