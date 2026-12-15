#!/usr/bin/env node
/* Tekk-Maschine für Android – zieht beim Bauen das Speicherabbild des Würfels (ruft werkzeug/bauen.py auf).
 *   abbild.js <adresse des fertig gebauten Ordners, z. B. http://127.0.0.1:8123/> <ziel: …/py/abbild.bin>
 * Öffnet in Chromium (Playwright) eine leere Seite aus dem Ordner, lädt dort den Würfel über web/wuerfel.js – also genau so, wie
 * ihn die App lädt –, lässt ihn sich warm würfeln und schreibt seinen Speicher gepackt in die Zieldatei. Danach die Gegenprobe:
 * eine zweite, frische Seite lädt das Abbild und muss würfeln können. */
const pw = (() => { try { return require("playwright"); } catch (e) { try { return require("/opt/node22/lib/node_modules/playwright"); } catch (f) { return require("/opt/npm-tools/node_modules/playwright"); } } })();
const fs = require("fs");
const [adresse, ziel] = [process.argv[2], process.argv[3]];
if (!adresse || !ziel) { console.error("Aufruf: abbild.js <adresse> <ziel>"); process.exit(2); }
const LEER = "<!doctype html><meta charset=utf-8><title>Abbild</title><script src=start.js></script><script src=wuerfel.js></script>";

(async () => {
  const browser = await pw.chromium.launch();
  const seite = async () => {
    const p = await (await browser.newContext()).newPage();
    p.on("pageerror", (e) => console.error("Seite:", e.message));
    p.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") console.error("Konsole:", m.text().slice(0, 300)); });
    await p.route("**/abbild-bau.html", (r) => r.fulfill({ contentType: "text/html", body: LEER }));
    await p.goto(adresse + "abbild-bau.html");
    return p;
  };
  // 1. ziehen
  let p = await seite();
  const b64 = await p.evaluate(async () => {
    const bytes = await Wuerfel.abbildMachen({ frei: TEKK_START.klaenge.frei });
    let s = "";
    for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 32768));
    return btoa(s);
  });
  fs.writeFileSync(ziel, Buffer.from(b64, "base64"));
  await p.context().close();
  // 2. Gegenprobe mit frischer Seite: das Abbild laden, zweimal würfeln – es müssen zwei verschiedene Tracks sein (der Zufall läuft)
  p = await seite();
  const probe = await p.evaluate(async () => {
    const w = await Wuerfel.laden({ frei: TEKK_START.klaenge.frei, abbild: true });
    const wurf = () => JSON.parse(w.ruf("wuerfeln", JSON.stringify([null, "Tekk", "Gemischt"])));
    const a = wurf(), b = wurf();
    return { weg: w.weg, fehler: Wuerfel.laden.abbildFehler || "", a: a.saat, b: b.saat, spuren: a.spuren.length, info: JSON.stringify(JSON.parse(w.ruf("info", "[]"))) === JSON.stringify(TEKK_START.info) };
  });
  await browser.close();
  if (probe.weg !== "Abbild") throw new Error("Das Abbild lässt sich nicht laden: " + probe.fehler);
  if (probe.a === probe.b || probe.spuren !== 8) throw new Error("Der Würfel aus dem Abbild würfelt nicht richtig: " + JSON.stringify(probe));
  if (!probe.info) throw new Error("api.info() aus dem Abbild weicht von start.js ab (Bau-Rechner und Pyodide rechnen verschieden)");
  console.log(`Speicherabbild geschrieben und geprüft: ${ziel} (${(fs.statSync(ziel).size / 1e6).toFixed(1)} MB)`);
})().catch((e) => { console.error(String(e && e.stack || e)); process.exit(1); });
