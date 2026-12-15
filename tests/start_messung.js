#!/usr/bin/env node
/* Start-Messung: wie lange braucht die App je Phase bis zum bedienbaren Bild? Nachbau eines Handys: Chromium ohne
 * Bildschirm, Rechenleistung gedrosselt (Vorgabe 5×), einmal mit leerem Zwischenspeicher (kalt) und danach mit
 * gefülltem (warm, gespeicherter Stand vom ersten Lauf). Das ist KEIN echtes Handy – die Zahlen zeigen Verhältnisse.
 *   start_messung.js <adresse> [drossel] [läufe] [--pruefen]
 * Mit --pruefen gelten großzügige Schwellen (damit der Test im Bau nicht wackelt). */
const pw = (() => { try { return require("playwright"); } catch (e) { return require("/opt/node22/lib/node_modules/playwright"); } })();
const fs = require("fs"), os = require("os"), path = require("path");
const adresse = process.argv[2] || "http://127.0.0.1:8123/index.html";
const drossel = +(process.argv[3] || 5), laeufe = +(process.argv[4] || 3), pruefen = process.argv.includes("--pruefen");

async function lauf(ordner, name) {
  const c = await pw.chromium.launchPersistentContext(ordner, { headless: true, viewport: { width: 412, height: 892 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true,
    args: ["--autoplay-policy=no-user-gesture-required"] });
  const p = c.pages()[0] || await c.newPage();
  const fehler = [];
  p.on("pageerror", (e) => fehler.push(e.message));
  const cdp = await c.newCDPSession(p);
  await cdp.send("Emulation.setCPUThrottlingRate", { rate: drossel });
  const t0 = Date.now();
  await p.goto(adresse, { waitUntil: "commit" });
  await p.waitForFunction("window.tekkBereit || window.tekkFehler", null, { timeout: 300000 });
  const f = await p.evaluate("window.tekkFehler");
  if (f) throw new Error("Start: " + f);
  const m = await p.evaluate("tekkStart.marken");
  m._wand = Date.now() - t0;
  await p.evaluate("window.sichern && window.sichern(true)");
  await p.waitForTimeout(300);
  await c.close();
  if (fehler.length) throw new Error(name + ": " + fehler.join(" | "));
  return m;
}

(async () => {
  const ordner = fs.mkdtempSync(path.join(os.tmpdir(), "tekk-start-"));
  const erg = [];
  for (let i = 0; i < laeufe; i++) erg.push(await lauf(ordner, i ? "warm" : "kalt"));
  fs.rmSync(ordner, { recursive: true, force: true });
  const namen = [...new Set(erg.flatMap((m) => Object.keys(m)))].sort((a, b) => (erg[erg.length - 1][a] || erg[0][a] || 0) - (erg[erg.length - 1][b] || erg[0][b] || 0));
  console.log(`Start-Messung (Nachbau, Drossel ${drossel}×) – ms seit Öffnen der Seite`);
  console.log("Phase".padEnd(16) + erg.map((_, i) => (i ? "warm " + i : "kalt").padStart(9)).join(""));
  for (const n of namen) console.log(n.padEnd(16) + erg.map((m) => String(m[n] == null ? "–" : m[n]).padStart(9)).join(""));
  if (pruefen) {
    const warm = erg[erg.length - 1], kalt = erg[0], schlecht = [];
    const soll = (m, n, grenze, was) => { if (!(m[n] <= grenze)) schlecht.push(`${was}: ${n} = ${m[n]} ms (Grenze ${grenze})`); };
    soll(kalt, "fertig", 90000, "kalt"); soll(warm, "bedienbar", 6000, "warm"); soll(warm, "ton_moeglich", 12000, "warm"); soll(warm, "fertig", 60000, "warm");
    if (schlecht.length) { console.log("✗ " + schlecht.join("\n✗ ")); process.exit(1); }
    console.log("✓ Start-Zeiten innerhalb der Grenzen");
  }
})().catch((e) => { console.error(e); process.exit(1); });
