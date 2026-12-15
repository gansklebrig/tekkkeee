#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tekk-Maschine für Android – baut den Ordner dist/www (das, was in der App steckt).

  bauen.py <ordner der Tekk-Maschine (Zynthian)> <ordner mit Pyodide> [--ohne-klaenge]

  • Klang-Kern engine.c → tekk.wasm (unverändert, nur anders übersetzt)
  • Würfel und Projekt-Modell (generator.py, modell.py, presets.py, klang.py, geschmack.py, wechsel.py, pads.py) → py/  (laufen in der App mit Pyodide)
  • alle Klänge → k/<platz>.opus (Opus, mono, 48 kHz – aus 138 MB WAV werden rund 15 MB) und klaenge.json
"""
import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
import tempfile

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIEL = os.environ.get("TEKK_ZIEL") or os.path.join(HIER, "dist", "www")     # die Web-App baut in einen eigenen Ordner (TEKK_ZIEL)
PY_DATEIEN = ["generator.py", "modell.py", "presets.py", "klang.py", "geschmack.py", "wechsel.py", "pads.py", "mastering.py", "regie.py", "melodie.py", "dub.py", "schliff.py", "ohrwurm.py"]
PYODIDE = ["pyodide.js", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]


def opus(quelle, ziel):
    if os.path.exists(ziel) and os.path.getmtime(ziel) >= os.path.getmtime(quelle):
        return
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", quelle, "-t", "30", "-ac", "1", "-ar", "48000", "-c:a", "libopus",
                        "-b:a", "80k", "-vbr", "on", "-application", "audio", "-f", "ogg", ziel + ".neu"], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{quelle}: {r.stderr.strip()[-300:]}")
    os.replace(ziel + ".neu", ziel)


def flac(quelle, ziel):
    """derselbe Klang verlustfrei – für Browser, die Opus nicht entpacken (Safari vor iOS 18.4); nur in der Web-App dabei"""
    if os.path.exists(ziel) and os.path.getmtime(ziel) >= os.path.getmtime(quelle):
        return
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", quelle, "-t", "30", "-ac", "1", "-ar", "48000", "-sample_fmt", "s16", "-c:a", "flac",
                        "-compression_level", "8", "-f", "flac", ziel + ".neu"], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{quelle}: {r.stderr.strip()[-300:]}")
    os.replace(ziel + ".neu", ziel)


def main():
    kern, pyodide = sys.argv[1], sys.argv[2]
    ohne_klaenge = "--ohne-klaenge" in sys.argv
    web = "--web" in sys.argv                            # Web-App (iPhone, iPad, Browser): zusätzlich FLAC-Klänge und der Offline-Helfer
    os.makedirs(ZIEL, exist_ok=True)
    # 1. die Oberfläche
    for f in os.listdir(os.path.join(HIER, "web")):
        if os.path.isfile(os.path.join(HIER, "web", f)):
            shutil.copy2(os.path.join(HIER, "web", f), os.path.join(ZIEL, f))
    shutil.rmtree(os.path.join(ZIEL, "bild"), ignore_errors=True)
    shutil.copytree(os.path.join(HIER, "web", "bild"), os.path.join(ZIEL, "bild"))
    # 2. der Klang-Kern
    subprocess.check_call([os.path.join(HIER, "werkzeug", "kern_bauen.sh"), os.path.join(kern, "engine.c"), os.path.join(ZIEL, "tekk.wasm")])
    # 3. Würfel und Modell
    os.makedirs(os.path.join(ZIEL, "py"), exist_ok=True)
    for f in PY_DATEIEN:
        shutil.copy2(os.path.join(kern, f), os.path.join(ZIEL, "py", f))
    shutil.copy2(os.path.join(kern, "samples", "merkmale.json"), os.path.join(ZIEL, "py", "merkmale.json"))
    shutil.copy2(os.path.join(kern, "samples", "stimmung.json"), os.path.join(ZIEL, "py", "stimmung.json"))     # Gegenprobe der Tonhöhen (Kern ab 1.39)
    shutil.copy2(os.path.join(kern, "samples", "frei", "LIZENZ.md"), os.path.join(ZIEL, "KLAENGE-LIZENZ.md"))
    os.makedirs(os.path.join(ZIEL, "pyodide"), exist_ok=True)
    for f in PYODIDE:
        shutil.copy2(os.path.join(pyodide, f), os.path.join(ZIEL, "pyodide", f))
    with open(os.path.join(kern, "VERSION")) as f:
        kern_version = f.read().strip()
    with open(os.path.join(HIER, "VERSION")) as f:
        version = f.read().strip()
    # 4. die Klänge: Reihenfolge wie klang.frei_liste() – die Stelle in der Liste ist der Sample-Platz
    sys.path.insert(0, kern)
    import klang
    frei = klang.frei_liste()
    auftraege = []
    kz = os.path.join(ZIEL, "k")
    os.makedirs(kz, exist_ok=True)
    if not ohne_klaenge:
        werk = tempfile.mkdtemp(prefix="tekk-werk-")
        klang.werk_bauen(werk, 48000)
        for i in range(len(klang.NAMEN)):
            auftraege.append((klang.pfad(werk, i), os.path.join(kz, f"{i}.opus")))
        for i, name in enumerate(frei):
            auftraege.append((klang.frei_pfad(name), os.path.join(kz, f"{klang.FREI_AB + i}.opus")))
        with concurrent.futures.ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as pool:
            list(pool.map(lambda a: opus(*a), auftraege))
            if web:
                list(pool.map(lambda a: flac(a[0], a[1][:-5] + ".flac"), auftraege))
        soll = {os.path.basename(z) for _, z in auftraege} | ({os.path.basename(z)[:-5] + ".flac" for _, z in auftraege} if web else set())
        for f in os.listdir(kz):                             # Klänge, die es im Werk nicht mehr gibt, fliegen raus
            if f not in soll:
                os.remove(os.path.join(kz, f))
        shutil.rmtree(werk, ignore_errors=True)
    with open(os.path.join(ZIEL, "klaenge.json"), "w", encoding="utf-8") as f:
        json.dump({"werk": klang.NAMEN, "frei": frei, "frei_ab": klang.FREI_AB, "gruppen": klang.GRUPPEN,
                   "version": version, "kern_version": kern_version, "flac": bool(web and not ohne_klaenge)}, f, ensure_ascii=False, separators=(",", ":"))
    # 5. der Offline-Helfer der Web-App: Fassung und die Liste dessen, was zum Starten ohne Netz nötig ist (alles außer den Klängen)
    kern_dateien = sorted(os.path.relpath(os.path.join(w, f), ZIEL).replace(os.sep, "/") for w, _, fs in os.walk(ZIEL) for f in fs
                          if not os.path.relpath(w, ZIEL).startswith("k") and f != "sw.js")
    with open(os.path.join(HIER, "web", "sw.js"), encoding="utf-8") as f:
        sw = f.read()
    with open(os.path.join(ZIEL, "sw.js"), "w", encoding="utf-8") as f:
        f.write(sw.replace("@VERSION@", f"{version}-{kern_version}-{os.environ.get('GITHUB_RUN_NUMBER', 'lokal')}").replace('"@KERN@"', ", ".join(json.dumps(d) for d in kern_dateien)))
    groesse = sum(os.path.getsize(os.path.join(w, f)) for w, _, fs in os.walk(ZIEL) for f in fs)
    print(f"Fertig: {ZIEL} · {len(auftraege)} Klänge · {groesse / 1e6:.1f} MB · App {version}, Kern {kern_version}")


if __name__ == "__main__":
    main()
