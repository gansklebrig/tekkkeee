#!/usr/bin/env python3
"""Bezug für den Kern-Vergleich: derselbe Track einmal durch den echten C-Kern (gcc, wie auf dem Zynthian).
   kern_bezug.py <ordner der Tekk-Maschine> <ausgabe-ordner> <stil> <saat> [master]   (master: mit Mastering wie in der App)
Schreibt befehle.json (Befehle + Klänge als Pfade zu rohen float32-Dateien) und bezug.f32 (Stereo, 128er-Blöcke)."""
import ctypes, json, os, subprocess, sys
import numpy as np

kern, aus, stil, saat = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
sys.path.insert(0, kern)
os.makedirs(aus, exist_ok=True)
import generator, klang, modell as M

lib_pfad = os.path.join(aus, "libtekk.so")
subprocess.check_call(["gcc", "-O2", "-fPIC", "-shared", "-o", lib_pfad, os.path.join(kern, "engine.c"), "-lm"])
L = ctypes.CDLL(lib_pfad)
L.tm_init.argtypes = [ctypes.c_double]
L.tm_set_g.argtypes = [ctypes.c_int, ctypes.c_float]
L.tm_set_p.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_float]
L.tm_set_steps.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_char_p]
L.tm_set_sample.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
L.tm_process.argtypes = [ctypes.c_int] + [ctypes.c_void_p] * 5 + [ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
RATE = 48000
L.tm_init(float(RATE))

p = generator.erzeugen(stil, saat=saat, art="Klassisch")
p["akt"] = 2                                           # „Voll“: alle Spuren spielen
BOGEN = "bogen" in sys.argv[5:]                        # Spielmethode „Bögen“ mit zweiter Stimme durchgehend (Kern ab 1.44)
if BOGEN:
    p["spielmethode"], p["zweitstimme"] = "bogen", "immer"
EXTRA = "extra" in sys.argv[5:]                        # alle vier Extra-Spuren und die Textur-Schicht (Kern ab 1.101)
if EXTRA:
    p["extras"] = "voll"
werk = os.path.join(aus, "werk")
klang.werk_bauen(werk, RATE)
klaenge, halten = [], []
for t, sp in enumerate(p["spuren"]):
    if sp["p"]["typ"] >= 0.5:
        continue
    slot = int(sp["p"]["sample"])
    pfad = klang.frei_pfad(sp["eigen"][5:]) if sp.get("eigen", "").startswith("frei/") else klang.pfad(werk, slot)
    d = klang.wav_lesen(pfad, RATE)
    halten.append(d)
    roh = os.path.join(aus, f"klang{slot}.f32")
    d[:-2].tofile(roh)
    klaenge.append({"slot": slot, "datei": roh})
for slot, name, lagen in (M.extra_plaetze(p) if EXTRA else []):
    for s_, n_ in [(slot, name)] + [(e[0], e[1]) for e in lagen]:
        d = klang.wav_lesen(klang.frei_pfad(n_[5:]), RATE)
        halten.append(d)
        roh = os.path.join(aus, f"klang{s_}.f32")
        d[:-2].tofile(roh)
        klaenge.append({"slot": s_, "datei": roh})
for k_, d in zip(klaenge, halten):
    L.tm_set_sample(k_["slot"], d.ctypes.data, len(d) - 1)
befehle = [b for b in M.befehle(p) if b["c"] not in ("auto", "auto_leer")]
if not EXTRA:                          # (die acht Spuren spielen am Handy einlagig – Lagen gibt es dort nur für die Extra-Spuren)
    befehle = [b for b in befehle if b["c"] != "lagen"]
else:
    L.tm_set_lagen.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
    L.tm_textur.argtypes = [ctypes.c_int] + [ctypes.c_float] * 9
    import textur
    befehle.append({"c": "extra_maske", "maske": 15, "gleich": 1})
    if hasattr(L, "tm_fx"):                                 # Effekte je Spur (Kern ab 1.102): je Gruppe ein anderer
        L.tm_fx.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_float, ctypes.c_int]
        for maske, art in ((32, 5), (64, 7), (4, 8), (2, 1), (8, 6), (16, 3), (128, 2)):
            befehle.append({"c": "fx", "maske": maske, "art": art, "ab": 8, "dauer": 48, "st": 0.9, "rate": 2})
    befehle.append(dict(textur.befehl(p["textur"], 12.0, "drop", 0.5), tief=float(p["textur"].get("tief", 220.0))))
if "master" in sys.argv[5:]:           # Mastering-Kette (Kern ab 1.10) – dieselben Werte, die die App schickt
    import mastering
    L.tm_master.argtypes = [ctypes.c_int, ctypes.c_float]
    befehle.append({"c": "master", "w": mastering.werte({}, stil, 1)})
for b in befehle:
    c = b["c"]
    if c == "g":
        L.tm_set_g(M.GI[b["k"]], float(b["v"]))
    elif c == "p":
        L.tm_set_p(b["t"], b["k"], float(b["v"]))
    elif c == "schritte":
        L.tm_set_steps(b["m"], b["t"], bytes.fromhex(b["d"]))
    elif c == "len":
        L.tm_set_len(b["m"], b["v"])
    elif c == "tlen":
        L.tm_set_tlen(b["m"], b["t"], b["v"])
    elif c == "master":
        for i_, v_ in b["w"]:
            L.tm_master(int(i_), float(v_))
    elif c == "lang" and hasattr(L, "tm_set_lang"):
        L.tm_set_lang.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_char_p]
        L.tm_set_lang(b["m"], b["st"], b["n"], bytes.fromhex(b["d"]) if b["n"] else None)
    elif c == "zweit" and hasattr(L, "tm_zweit"):
        L.tm_zweit.argtypes = [ctypes.c_int, ctypes.c_int] + [ctypes.c_float] * 6 + [ctypes.c_int, ctypes.c_int]
        L.tm_zweit(int(b["an"]), int(b["quelle"]), float(b["gain"]), float(b["pan"]), float(b["okt"]), float(b["cut"]), float(b["hall"]), float(b["echo"]), int(b["frei"]), int(b["welle"]))
    elif c == "extra" and hasattr(L, "tm_extra"):                # Extra-Spuren (Kern ab 1.101)
        L.tm_extra(int(b["i"]), int(b["leit"]))
    elif c == "lagen":
        sl, ba, ga = [int(x) for x in b["s"]][:8], [float(x) for x in b["b"]][:8], [float(x) for x in b["g"]][:8]
        cs, cb, cg = (ctypes.c_int * 8)(*sl), (ctypes.c_float * 8)(*ba), (ctypes.c_float * 8)(*ga)
        L.tm_set_lagen(int(b["t"]), len(sl), ctypes.addressof(cs), ctypes.addressof(cb), ctypes.addressof(cg))
    elif c == "fx":
        L.tm_fx(b["maske"], b["art"], b["ab"], b["dauer"], b["st"], b["rate"])
    elif c == "textur":
        L.tm_textur(int(b["an"]), *[float(b[k]) for k in ("vol", "farbe", "korn", "hall", "breite")], *[float(x) for x in b["lagen"]], float(b["tief"]))
    elif c == "extra_maske" and hasattr(L, "tm_extra_maske"):
        L.tm_extra_maske(int(b["maske"]), int(b.get("gleich") or 0))
    elif c == "zweit_klang" and hasattr(L, "tm_zweit_klang"):   # eigener Klang der zweiten Stimme (Kern ab 1.54)
        L.tm_zweit_klang.argtypes = ([ctypes.c_int] + [ctypes.c_float] * 5 + [ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p])
        sl = [int(x) for x in (b.get("s") or [])][:8]
        ba = [float(x) for x in (b.get("b") or [])][:8]
        ga = [float(x) for x in (b.get("g") or [])][:8]
        n_ = min(len(sl), len(ba), len(ga))
        cs, cb, cg = (ctypes.c_int * 8)(*sl[:n_]), (ctypes.c_float * 8)(*ba[:n_]), (ctypes.c_float * 8)(*ga[:n_])
        L.tm_zweit_klang(int(b["slot"]), float(b["tune"]), float(b["keyref"]), float(b["decay"]), float(b["rel"]), float(b["vol"]) or 1.0,
                         n_, ctypes.addressof(cs), ctypes.addressof(cb), ctypes.addressof(cg))
if BOGEN:
    assert any(b["c"] == "lang" and b["st"] == 0 and b["n"] >= 128 and b["m"] == 2 for b in befehle), "kein Bogen im vollen Teil"
    assert any(b["c"] == "lang" and b["st"] == 1 and b["n"] > 0 and b["m"] == 2 for b in befehle), "keine zweite Stimme im vollen Teil"
L.tm_queue(2)
L.tm_play(1)
n, bloecke = 128, int(RATE * 6 / 128)
l, r = np.zeros(n, np.float32), np.zeros(n, np.float32)
mo = (ctypes.c_uint8 * (8 * 256))()
nmo = ctypes.c_int(0)
raus = np.zeros((bloecke * n, 2), np.float32)
for i in range(bloecke):
    nmo.value = 0
    L.tm_process(n, None, None, l.ctypes.data, r.ctypes.data, None, 0, ctypes.addressof(mo), ctypes.addressof(nmo), 256)
    raus[i * n:(i + 1) * n, 0], raus[i * n:(i + 1) * n, 1] = l, r
raus.tofile(os.path.join(aus, "bezug.f32"))
with open(os.path.join(aus, "befehle.json"), "w") as f:
    json.dump({"befehle": befehle, "klaenge": klaenge, "bloecke": bloecke, "G": M.G, "name": p["name"]}, f)
print(f"Bezug: {p['name']} · {bloecke} Blöcke · Spitze {float(np.abs(raus).max()):.3f} · RMS {float(np.sqrt((raus ** 2).mean())):.4f}")
