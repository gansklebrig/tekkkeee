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
    L.tm_set_sample(slot, d.ctypes.data, len(d) - 1)
befehle = [b for b in M.befehle(p) if b["c"] not in ("auto", "auto_leer")]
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
