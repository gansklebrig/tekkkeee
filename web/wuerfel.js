/* Tekk-Maschine für Android – Würfel-Lader: bringt den Python-Kern (Würfel, Modell, Regie … mit Pyodide) zum Laufen.
 *
 * Zwei Wege, gleiches Ergebnis:
 *   • Abbild (schnell): py/abbild.bin ist der Speicher eines fertig gestarteten Python mit allen importierten Modulen – beim Bauen in
 *     Chromium gezogen (werkzeug/abbild.js). Laden heißt: WebAssembly übersetzen, Speicher hineinkopieren, fertig. Kein Python-Start,
 *     kein Import, kein Übersetzen der Python-Dateien.
 *   • neu starten (langsam, immer möglich): Pyodide starten, Dateien schreiben, „import api“. Dieser Weg gilt, wenn das Abbild fehlt
 *     (Bau am Rechner ohne Chromium), nicht zur Pyodide-Fassung passt oder sein Laden scheitert.
 * In beiden Fällen kommen die Python-Dateien aus EINER Datei (py/paket.json, erzeugt von werkzeug/bauen.py) – eine Ladeliste gibt es
 * hier nicht: eine neue Python-Datei wird nur in werkzeug/bauen.py (PY_DATEIEN) eingetragen.
 *
 * Wuerfel.laden({ frei, geschmack, abbild, marke, vorher })  →  { ruf, pyodide, weg }     ruf("name", "[json]") → "json"
 * Wuerfel.abbildMachen({ frei })                      →  Uint8Array (gzip)         nur für den Bau */
"use strict";

const Wuerfel = (() => {
  const ORDNER = "pyodide/";
  let skript = null;

  function skriptLaden() {                               // pyodide.js erst holen, wenn der Würfel wirklich geladen wird (nicht mehr in index.html)
    if (window.loadPyodide) return Promise.resolve();
    if (typeof document === "undefined") return import("./" + ORDNER + "pyodide.js");      // im Worker (auslese.js)
    return skript || (skript = new Promise((gut, schlecht) => {
      const s = document.createElement("script");
      s.src = ORDNER + "pyodide.js";
      s.onload = () => gut();
      s.onerror = () => schlecht(new Error("pyodide.js lässt sich nicht laden"));
      document.head.appendChild(s);
    }));
  }

  async function paketHolen() {
    const r = await fetch("py/paket.json");
    if (!r.ok) throw new Error("py/paket.json: " + r.status);
    return r.json();
  }

  /* Das Dateisystem des Würfels: Python-Dateien, Daten, die Namen der Klänge (nur die Namen zählen: daraus wird die Klang-Liste)
     und der Geschmack. Ein Abbild enthält nur den Speicher von Python, nicht die Dateien – sie werden auf beiden Wegen geschrieben. */
  function dateien(pyodide, paket, frei, geschmack) {
    const FS = pyodide.FS;
    for (const o of ["/app", "/app/samples", "/app/samples/frei", "/daten"]) { try { FS.mkdir(o); } catch (e) { /* gibt es schon */ } }
    for (const pfad in paket) FS.writeFile(pfad, paket[pfad]);
    for (const n of frei) FS.writeFile("/app/samples/frei/" + n + ".wav", "");
    FS.writeFile("/daten/geschmack.json", JSON.stringify(geschmack || { gut: {}, raus: [] }));
  }

  async function entpacken(antwort) {                    // gzip → Bytes (läuft im Browser nebenher, nicht im Haupt-Faden)
    if (typeof DecompressionStream !== "function") throw new Error("dieser Browser kann nicht entpacken");
    return new Uint8Array(await new Response(antwort.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer());
  }

  async function ausAbbild(o, paketV) {
    /* Gemessen (Nachbau mit gedrosseltem Rechner): Schon das Holen und Entpacken des Abbilds nebenher verzögerte „Play geht“ um
       rund eine Sekunde, ohne dass der Würfel früher fertig wurde. Deshalb streng der Reihe nach – erst Bild und Ton (o.vorher),
       dann der Würfel. */
    const bildV = fetch("py/abbild.bin").then((antwort) => { if (!antwort.ok) throw new Error("py/abbild.bin: " + antwort.status); return entpacken(antwort); });
    bildV.catch(() => {});
    const modulV = import("./" + ORDNER + "pyodide.asm.mjs");
    await skriptLaden();
    const bild = await bildV;
    o.marke("py_abbild");
    const machen = (await modulV).default;
    const pyodide = await loadPyodide({
      indexURL: ORDNER, _loadSnapshot: bild,
      createPyodideModule: async (einst) => {
        const m = await machen(einst);
        o.marke("py_wasm");
        /* Das Abbild ist größer als der Anfangsspeicher von Pyodide (Python war beim Abbild schon gewachsen): vor dem Hineinkopieren
           den Speicher vergrößern – Pyodide 314 tut das nicht selbst. */
        if (m.HEAP8.length < bild.length) {
          if (m.growMemory) m.growMemory(bild.length); else if (m._emscripten_resize_heap) m._emscripten_resize_heap(bild.length);
          if (m.HEAP8.length < bild.length) throw new Error("Speicher für das Abbild lässt sich nicht vergrößern");
        }
        return m;
      },
    });
    o.marke("pyodide");
    dateien(pyodide, await paketV, o.frei, o.geschmack);
    o.marke("py_dateien");
    const ruf = pyodide.runPython("import sys\nimport api\napi.nach_abbild()\napi.ruf");
    if (JSON.parse(ruf("abbild_probe", "[]")) !== "tekk") throw new Error("das Abbild antwortet nicht");
    o.marke("py_import");
    return { ruf, pyodide, weg: "Abbild" };
  }

  async function neuStarten(o, paketV, zumAbbild) {
    await skriptLaden();
    const pyodide = await loadPyodide(zumAbbild ? { indexURL: ORDNER, _makeSnapshot: true } : { indexURL: ORDNER });
    o.marke("pyodide");
    dateien(pyodide, await paketV, o.frei, o.geschmack);
    o.marke("py_dateien");
    pyodide.runPython("import sys\nsys.path.insert(0, '/app')\nimport api");
    const ruf = zumAbbild ? null : pyodide.runPython("api.ruf");
    o.marke("py_import");
    return { ruf, pyodide, weg: "neu gestartet" };
  }

  async function laden(o) {
    o = Object.assign({ frei: [], geschmack: null, abbild: true, marke: () => {}, vorher: null }, o);
    await o.vorher;                                      // erst das Bild und der Ton, dann der Würfel
    if (window.tekkWuerfelWarten) await window.tekkWuerfelWarten;     // (nur für die Tests: den Würfel anhalten, um die Zeit davor zu prüfen)
    o.marke("py_los");
    const paketV = paketHolen();
    paketV.catch(() => {});                              // (der Fehler kommt dort an, wo das Paket gebraucht wird)
    if (o.abbild) {
      try { return await ausAbbild(o, paketV); }
      catch (e) { console.warn("Würfel: das Speicherabbild geht nicht (" + (e && e.message || e) + ") – Python startet neu"); laden.abbildFehler = String(e && e.message || e); }
    }
    return neuStarten(o, paketV, false);
  }

  /* Nur für den Bau (werkzeug/abbild.js): Python frisch starten, alles importieren, einmal warm würfeln (füllt die Tabellen des
     Würfels), aufräumen und den Speicher als gzip zurückgeben. */
  async function abbildMachen(o) {
    o = Object.assign({ frei: [], geschmack: null, marke: () => {} }, o);
    const { pyodide } = await neuStarten(o, paketHolen(), true);
    pyodide.runPython("api.vor_abbild()");
    const roh = pyodide.makeMemorySnapshot();
    const gepackt = new Response(new Blob([roh]).stream().pipeThrough(new CompressionStream("gzip")));
    return new Uint8Array(await gepackt.arrayBuffer());
  }

  return { laden, abbildMachen };
})();
globalThis.Wuerfel = Wuerfel;                              // (der Worker lädt diese Datei als Modul – dort wäre es sonst nicht zu sehen)
