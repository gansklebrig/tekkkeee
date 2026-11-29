#!/usr/bin/env node
/* Die Web-App (iPhone, iPad, Browser): läuft sie nach dem ersten Laden ohne Netz, und spielt sie auch dort, wo der Browser
 * kein Opus entpacken kann (dann kommen dieselben Klänge als FLAC)?
 *   web_test.js <adresse> [chromium|webkit] */
const pw = (() => { try { return require("playwright"); } catch (e) { return require("/opt/npm-tools/node_modules/playwright"); } })();
const adresse = process.argv[2] || "http://127.0.0.1:8124/index.html";
const art = process.argv[3] || "chromium";
const fehler = [];
let geprueft = 0;
function pruefe(ok, text) { geprueft++; console.log((ok ? "  ✓ " : "  ✗ ") + text); if (!ok) fehler.push(text); }

async function pegel(p, ms) {
  await p.evaluate(() => { window.__sp = 0; window.__n = 0; window.__alt = window.takt; window.takt = (z) => { window.__sp += Math.max(z[13], z[14]); window.__n++; window.__alt(z); }; });
  await p.waitForTimeout(ms);
  return p.evaluate(() => { window.takt = window.__alt; return window.__sp / Math.max(1, window.__n); });
}
async function bereit(p) {
  await p.waitForFunction("window.tekkBereit || window.tekkFehler", null, { timeout: 240000 });
  const f = await p.evaluate("window.tekkFehler || ''");
  if (f) throw new Error("Start: " + f.slice(0, 300));
}

(async () => {
  const b = await pw[art].launch(art === "chromium" ? { args: ["--autoplay-policy=no-user-gesture-required"] } : {});
  const neu = async () => {
    const c = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, hasTouch: true, isMobile: art === "chromium" });
    const p = await c.newPage();
    p.on("pageerror", (e) => fehler.push("Fehler: " + e.message));
    return { c, p };
  };

  console.log(`— ${art}: erster Start, danach ohne Netz`);
  let { c, p } = await neu();
  await p.goto(adresse);
  await bereit(p);
  pruefe(await p.evaluate("T.web === true"), "die Seite erkennt sich als Web-App");
  await p.locator("#spiel").tap();
  await p.waitForTimeout(600);
  pruefe((await pegel(p, 1500)) > 0.02, "spielt nach dem ersten Laden");
  await p.waitForFunction("navigator.serviceWorker && navigator.serviceWorker.controller", null, { timeout: 120000 }).catch(() => {});
  pruefe(await p.evaluate("!!(navigator.serviceWorker && navigator.serviceWorker.controller)"), "der Offline-Helfer hat übernommen");
  const lager = await p.evaluate("caches.keys()");
  pruefe(lager.length === 1 && lager[0].startsWith("tekk-"), "genau ein Speicher für die App: " + lager.join(", "));
  await p.locator("#mehr").tap();
  await p.waitForTimeout(300);
  pruefe((await p.locator("#blatt").innerText()).includes("aktualisiert sich selbst"), "im Menü steht der Update-Stand der Web-App");
  await c.setOffline(true);
  await p.reload();
  await bereit(p);
  await p.locator("#spiel").tap();
  await p.waitForTimeout(600);
  pruefe((await pegel(p, 1500)) > 0.02, "ohne Netz: startet und spielt (Programm und benutzte Klänge liegen auf dem Gerät)");
  await c.close();

  console.log(`— ${art}: Browser ohne Opus`);
  ({ c, p } = await neu());
  await c.route("**/k/*.opus", (r) => r.fulfill({ status: 200, contentType: "audio/ogg", body: Buffer.from("kein Opus") }));
  await p.goto(adresse);
  await bereit(p);
  await p.locator("#spiel").tap();
  await p.waitForTimeout(800);
  pruefe((await pegel(p, 1500)) > 0.02, "kann der Browser kein Opus, kommen die Klänge als FLAC");
  await b.close();
  console.log(`\n${geprueft} Prüfungen, ${fehler.length} Fehler`);
  if (fehler.length) { console.log(fehler.map((f) => " - " + f).join("\n")); process.exit(1); }
})().catch((e) => { console.log("ABBRUCH", e.message); process.exit(1); });
