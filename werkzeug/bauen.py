#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tekk-Maschine für Android – baut den Ordner dist/www (das, was in der App steckt).

  bauen.py <ordner der Tekk-Maschine (Zynthian)> <ordner mit Pyodide> [--ohne-klaenge] [--web] [--abbild | --abbild-pflicht]

  • Klang-Kern engine.c → tekk.wasm (unverändert, nur anders übersetzt)
  • Würfel und Projekt-Modell (generator.py, modell.py, presets.py, klang.py, geschmack.py, wechsel.py, pads.py) → py/  (laufen in der App mit Pyodide)
  • alle Klänge → k/<platz>.opus (Opus, mono, 48 kHz – aus 138 MB WAV werden rund 15 MB) und klaenge.json

Der Ladeweg der App (ab 1.57, „schneller Start“) – was hier dafür entsteht:
  • py/paket.json   ALLE Python-Dateien des Würfels (PY_DATEIEN + web/api.py) und die Daten-Dateien (DATEN_DATEIEN) in EINER Datei.
                    Eine neue Python-Datei des Kerns wird NUR HIER in PY_DATEIEN eingetragen – eine Ladeliste in web/kern.js gibt es nicht mehr.
  • start.js        Fassung, Klang-Liste und api.info() fertig gerechnet: die Oberfläche steht, bevor Python geladen ist.
  • erst-<n>.json   ein paar fertig gewürfelte Tracks für den allerersten Start (werkzeug/vorrat.py).
  • py/abbild.bin    Speicherabbild des fertig gestarteten Python-Kerns (werkzeug/abbild.js, braucht Node mit Playwright/Chromium):
                    die App lädt es statt Python neu zu starten und alle Module zu importieren. Fehlt es oder passt es nicht,
                    startet die App den Würfel auf dem alten Weg (langsamer, sonst gleich).
"""
import concurrent.futures
import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIEL = os.environ.get("TEKK_ZIEL") or os.path.join(HIER, "dist", "www")     # die Web-App baut in einen eigenen Ordner (TEKK_ZIEL)
ERST_TRACKS = 4                                             # fertig gewürfelte Tracks für den allerersten Start
PY_DATEIEN = ["generator.py", "modell.py", "presets.py", "klang.py", "geschmack.py", "wechsel.py", "pads.py", "mastering.py", "regie.py", "melodie.py", "dub.py", "schliff.py", "ohrwurm.py", "bogen.py", "zweit.py",
              # ab Kern 1.59: Vielfalt – Track-Charakter, Gedächtnis der letzten Würfe, Überraschungen
              "charakter.py", "gedaechtnis.py", "ueberraschung.py",
              # ab App 1.80: Bass-Bogen und Textur-Schicht (im Kern seit 1.67, hier bis 1.79 vergessen) und die Extra-Spuren (Kern 1.101)
              "bassbogen.py", "genres.py", "textur.py", "extra.py", "effekte.py",
              # ab App 1.82: Motiv, Signatur, B-Teil · Probehören und „Mehr davon“ (radio.py nur wegen der Geschmacks-Punkte)
              "komposition.py", "auslese.py", "radio.py", "werkzeug/liedgefuehl.py", "verlauf.py"]
# Diese Module gehören zur Oberfläche des Zynthian – fehlt etwas anderes, bricht der Bau ab (siehe fehlende_module)
OHNE_MODUL = {"zg", "zyngemeinsam", "stimmen"}                # (stimmen.py vermisst Klänge, die nur am Gerät liegen)
DATEN_DATEIEN = ["merkmale.json", "stimmung.json"]         # aus <kern>/samples – landen im Würfel unter /app/samples
PYODIDE = ["pyodide.js", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]


def fehlende_module(kern):
    """Module des Würfels, die eine mitgenommene Datei einbindet, die aber selbst nicht mitkommen. Der Würfel fängt so etwas still
    ab („except ImportError“) – darum fehlten der Bass-Bogen und die Textur-Schicht am Handy von 1.67 bis 1.79, ohne dass es auffiel."""
    fehlt = set()
    for f in PY_DATEIEN:
        with open(os.path.join(kern, f), encoding="utf-8") as d:
            for n in ast.walk(ast.parse(d.read())):
                namen = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) and n.module else []
                for m in namen:
                    m = m.split(".")[0]
                    if os.path.exists(os.path.join(kern, m + ".py")) and m + ".py" not in PY_DATEIEN and m not in OHNE_MODUL:
                        fehlt.add(f"{f} → {m}")
    return sorted(fehlt)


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


def abbild_bauen():
    """startet einen kleinen Webserver auf dem fertigen Ordner und lässt werkzeug/abbild.js (Chromium) das Speicherabbild ziehen"""
    ziel = os.path.join(ZIEL, "py", "abbild.bin")
    if os.path.exists(ziel):
        os.remove(ziel)
    server = subprocess.Popen([sys.executable, os.path.join(HIER, "tests", "server.py"), ZIEL, "0"], stdout=subprocess.PIPE, text=True)
    try:
        port = int(server.stdout.readline().strip())
        subprocess.check_call(["node", os.path.join(HIER, "werkzeug", "abbild.js"), f"http://127.0.0.1:{port}/", ziel], timeout=900)
    finally:
        server.terminate()
    print(f"Speicherabbild: {os.path.getsize(ziel) / 1e6:.1f} MB (gepackt)")


def main():
    kern, pyodide = sys.argv[1], sys.argv[2]
    ohne_klaenge = "--ohne-klaenge" in sys.argv
    abbild_pflicht = "--abbild-pflicht" in sys.argv      # im Bau auf GitHub: ohne Abbild kein Bau
    abbild = abbild_pflicht or "--abbild" in sys.argv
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
    #    alles in EINER Datei (py/paket.json): ein Abruf statt sechzehn – die App schreibt daraus das Dateisystem des Würfels
    shutil.rmtree(os.path.join(ZIEL, "py"), ignore_errors=True)
    os.makedirs(os.path.join(ZIEL, "py"), exist_ok=True)
    paket = {}
    fehlt = fehlende_module(kern)
    if fehlt:
        raise SystemExit("Würfel unvollständig – in PY_DATEIEN aufnehmen (oder in OHNE_MODUL begründen): " + ", ".join(fehlt))
    for f in PY_DATEIEN:
        with open(os.path.join(kern, f), encoding="utf-8") as d:
            paket["/app/" + os.path.basename(f)] = d.read()
    with open(os.path.join(HIER, "web", "api.py"), encoding="utf-8") as d:
        paket["/app/api.py"] = d.read()
    for f in DATEN_DATEIEN:                                  # merkmale.json, stimmung.json (Gegenprobe der Tonhöhen, Kern ab 1.39)
        with open(os.path.join(kern, "samples", f), encoding="utf-8") as d:
            paket["/app/samples/" + f] = d.read()
    with open(os.path.join(ZIEL, "py", "paket.json"), "w", encoding="utf-8") as f:
        json.dump(paket, f, ensure_ascii=False, separators=(",", ":"))
    if os.path.exists(os.path.join(ZIEL, "api.py")):
        os.remove(os.path.join(ZIEL, "api.py"))              # (steckt im Paket)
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
    klaenge = {"werk": klang.NAMEN, "frei": frei, "frei_ab": klang.FREI_AB, "gruppen": klang.GRUPPEN,
               "version": version, "kern_version": kern_version, "flac": bool(web and not ohne_klaenge)}
    with open(os.path.join(ZIEL, "klaenge.json"), "w", encoding="utf-8") as f:
        json.dump(klaenge, f, ensure_ascii=False, separators=(",", ":"))
    # 4b. schneller Start: Fassung, Klang-Liste und api.info() fertig gerechnet (start.js) und ein Vorrat gewürfelter Tracks
    #     für den allerersten Start (erst-<n>.json) – gerechnet vom selben Würfel, nur mit dem Python des Bau-Rechners
    for f in os.listdir(ZIEL):
        if f.startswith("erst-") and f.endswith(".json"):
            os.remove(os.path.join(ZIEL, f))
    vorrat = json.loads(subprocess.check_output([sys.executable, os.path.join(HIER, "werkzeug", "vorrat.py"), kern, os.path.join(HIER, "web"), str(ERST_TRACKS)],
                                                timeout=600))
    for i, t in enumerate(vorrat["tracks"]):
        with open(os.path.join(ZIEL, f"erst-{i}.json"), "w", encoding="utf-8") as f:
            json.dump(t, f, ensure_ascii=False, separators=(",", ":"))
    # die Bau-Kennung: an ihr hängen alle Zwischenspeicher der App (gemerkter Stand für den schnellen Start) – neuer Bau, neuer Stand
    bau = f"{version}-{kern_version}-{os.environ.get('GITHUB_RUN_NUMBER') or 'lokal' + format(int(time.time()), 'x')}"
    with open(os.path.join(ZIEL, "start.js"), "w", encoding="utf-8") as f:
        f.write("/* erzeugt von werkzeug/bauen.py – nicht von Hand ändern */\nwindow.TEKK_START = "
                + json.dumps({"bau": bau, "erst": len(vorrat["tracks"]), "abbild": False, "klaenge": klaenge, "info": vorrat["info"]},
                             ensure_ascii=True, separators=(",", ":")).replace("</", "<\\/") + ";\n")
    # 4c. Speicherabbild des fertig gestarteten Würfels (py/abbild.bin) – in Chromium erzeugt, wie ihn die App später lädt
    if abbild:
        try:
            abbild_bauen()
            with open(os.path.join(ZIEL, "start.js"), encoding="utf-8") as f:
                js = f.read()
            with open(os.path.join(ZIEL, "start.js"), "w", encoding="utf-8") as f:
                f.write(js.replace('"abbild":false', '"abbild":true', 1))
        except Exception as e:                               # noqa: BLE001 – ohne Abbild läuft die App auch, nur der Würfel lädt länger
            if abbild_pflicht:
                raise
            print(f"Hinweis: kein Speicherabbild ({e}) – die App startet den Würfel auf dem langsamen Weg.")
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
