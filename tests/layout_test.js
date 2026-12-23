#!/usr/bin/env node
/* Passt jedes Fenster auf jeden Bildschirm? (ab 1.78)
 *   layout_test.js <adresse>
 * Öffnet alle sechs Seiten in sieben Größen und prüft: nichts Antippbares ragt seitlich hinaus, keine zwei Knöpfe liegen
 * übereinander. Anlass: Auf dem Anbernic RG353V (640×480) lagen in „Spielen“ die Pads über den Variationen – getestet wurde
 * bis dahin nur 412×892 und 892×412. Die feste Leiste unten zählt nicht mit, darunter rollt der Inhalt durch. */
const pw = (() => { try { return require("playwright"); } catch (e) { return require("/opt/npm-tools/node_modules/playwright"); } })();
const adresse = process.argv[2] || "http://127.0.0.1:8123/index.html";
const GROESSEN = [["klein", 360, 772], ["OnePlus 6T", 412, 892], ["Xperia 1 VI", 384, 896], ["Xperia quer", 896, 384], ["OnePlus quer", 892, 412],
  ["Anbernic RG353V", 640, 480], ["sehr schmal", 320, 640]];
const SEITEN = ["Start", "Raster", "Klang", "Mischer", "Spielen", "Radio"];

const messen = () => {
  const leiste = document.querySelector("#leiste");
  const v = [...document.querySelectorAll("button,[data-a]")].filter((e) => {
    const r = e.getBoundingClientRect();
    return !leiste.contains(e) && r.width > 4 && r.height > 4 && r.top < innerHeight && r.bottom > 0 && getComputedStyle(e).visibility !== "hidden";
  });
  const name = (e) => (e.textContent || e.id).trim().slice(0, 14);
  const raus = v.filter((e) => { const r = e.getBoundingClientRect(); return r.right > innerWidth + 1 || r.left < -1; }).map(name);
  const quer = [];
  for (let i = 0; i < v.length; i++) for (let j = i + 1; j < v.length; j++) {
    if (v[i].contains(v[j]) || v[j].contains(v[i])) continue;
    const a = v[i].getBoundingClientRect(), b = v[j].getBoundingClientRect();
    if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 6 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 6) quer.push(name(v[i]) + " / " + name(v[j]));
  }
  return { knoepfe: v.length, raus, quer };
};

(async () => {
  const fehler = [];
  const browser = await pw.chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
  for (const [geraet, b, h] of GROESSEN) {
    const c = await browser.newContext({ viewport: { width: b, height: h }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
    const p = await c.newPage();
    await p.goto(adresse);
    await p.waitForFunction("window.tekkBereit || window.tekkFehler", null, { timeout: 180000 });
    let gut = 0;
    for (const s of SEITEN) {
      let da = false;
      for (const e of await p.$$("#leiste button")) if ((await e.textContent()).trim() === s) { await e.click(); da = true; break; }
      await p.waitForTimeout(350);
      const an = await p.evaluate(() => (document.querySelector("#leiste button.an") || { textContent: "" }).textContent.trim());
      const m = await p.evaluate(messen);
      if (!da || an !== s || m.knoepfe < 5) { fehler.push(`${geraet} · ${s}: Seite nicht geöffnet (an: „${an}“, ${m.knoepfe} Knöpfe)`); continue; }
      if (m.raus.length) fehler.push(`${geraet} · ${s}: ragt hinaus – ${m.raus.slice(0, 5).join(", ")}`);
      if (m.quer.length) fehler.push(`${geraet} · ${s}: ${m.quer.length}× übereinander – ${m.quer.slice(0, 3).join(", ")}`);
      if (!m.raus.length && !m.quer.length) gut++;
    }
    console.log(`  ${gut === SEITEN.length ? "✓" : "✗"} ${geraet} (${b}×${h}): ${gut} von ${SEITEN.length} Seiten in Ordnung`);
    await c.close();
  }
  await browser.close();
  for (const f of fehler) console.log(" - " + f);
  console.log(fehler.length ? `${fehler.length} Fehler` : "Alles in Ordnung.");
  process.exit(fehler.length ? 1 : 0);
})();
