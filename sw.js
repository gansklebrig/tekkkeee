/* Tekk-Maschine als Web-App (iPhone, iPad, jeder Browser): dieser Helfer hält die App auf dem Gerät vor.
 *   • beim ersten Öffnen lädt er das Programm (KERN) – danach startet die App auch ohne Netz
 *   • Klänge kommen dazu, sobald sie das erste Mal gebraucht werden
 *   • liegt im Netz eine neue Fassung, lädt er sie im Hintergrund, meldet es der App und räumt die alte Fassung weg
 * VERSION und KERN trägt werkzeug/bauen.py ein. */
const VERSION = "1.54-1.38-74";
const KERN = ["KLAENGE-LIZENZ.md", "api.py", "bild/symbol-180.png", "bild/symbol-192.png", "bild/symbol-512-rand.png", "bild/symbol-512.png", "gans.js", "index.html", "kern.js", "klaenge.json", "manifest.webmanifest", "py/dub.py", "py/generator.py", "py/geschmack.py", "py/klang.py", "py/mastering.py", "py/melodie.py", "py/merkmale.json", "py/modell.py", "py/pads.py", "py/presets.py", "py/regie.py", "py/wechsel.py", "pyodide/pyodide-lock.json", "pyodide/pyodide.asm.mjs", "pyodide/pyodide.asm.wasm", "pyodide/pyodide.js", "pyodide/python_stdlib.zip", "ruhe.js", "stil.css", "tekk.wasm", "tiere.js", "ton.js", "ui.js", "ui2.js"];
const LAGER = "tekk-" + VERSION;

self.addEventListener("install", (e) => {
  e.waitUntil((async () => {
    const lager = await caches.open(LAGER);
    // einzeln und der Reihe nach: bricht das Netz ab, bleibt das schon Geladene liegen und es geht beim nächsten Mal dort weiter
    for (const pfad of KERN) {
      if (await lager.match(pfad)) continue;
      const antwort = await fetch(pfad, { cache: "no-cache" });
      if (!antwort.ok) throw new Error(pfad + ": " + antwort.status);
      await lager.put(pfad, antwort);
    }
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", (e) => {
  e.waitUntil((async () => {
    for (const name of await caches.keys()) if (name.startsWith("tekk-") && name !== LAGER) await caches.delete(name);   // alte Fassungen löschen
    await self.clients.claim();
  })());
});

self.addEventListener("message", (e) => {
  if (e.data === "version" && e.source) e.source.postMessage({ tekkVersion: VERSION });
});

self.addEventListener("fetch", (e) => {
  const anfrage = e.request, adresse = new URL(anfrage.url);
  if (anfrage.method !== "GET" || adresse.origin !== self.location.origin) return;
  e.respondWith((async () => {
    const lager = await caches.open(LAGER);
    const schluessel = anfrage.mode === "navigate" ? "index.html" : anfrage;
    const da = await lager.match(schluessel, { ignoreSearch: true });
    if (da) return da;
    const antwort = await fetch(anfrage);
    if (antwort.ok && antwort.status === 200) lager.put(schluessel, antwort.clone()).catch(() => {});
    return antwort;
  })());
});
