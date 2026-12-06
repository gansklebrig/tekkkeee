#!/usr/bin/env node
/* Mehrere Finger zugleich – mit echten Touch-Ereignissen (nicht mit der Maus): Filter-Feld halten und dabei Flächen halten,
 * Muster wechseln und Knöpfe drücken. Der Browser liefert „click“ nur für den ersten Finger; die App muss jeden Finger selbst führen.
 *   finger_test.js <adresse> */
const pw = (() => { try { return require("playwright"); } catch (e) { return require("/opt/npm-tools/node_modules/playwright"); } })();
const adresse = process.argv[2] || "http://127.0.0.1:8123/index.html";
const fehler = [];
let geprueft = 0;
function pruefe(ok, text) { geprueft++; if (!ok) { fehler.push(text); console.log("  ✗ " + text); } }

(async () => {
  const b = await pw.chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required"] });
  const c = await b.newContext({ viewport: { width: 400, height: 860 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
  const p = await c.newPage();
  p.on("pageerror", (e) => { fehler.push("Fehler: " + e.message); });
  p.on("console", (m) => { if (m.type() === "error") fehler.push("Konsole: " + m.text().slice(0, 200)); });
  await p.goto(adresse);
  await p.waitForFunction("window.tekkBereit || window.tekkFehler", null, { timeout: 180000 });
  const cdp = await c.newCDPSession(p);
  const touch = (type, punkte) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: punkte });
  const box = async (sel, i) => { const r = await p.locator(sel).nth(i || 0).boundingBox(); return { x: r.x + r.width / 2, y: r.y + r.height / 2, r }; };
  const pegel = async (ms) => {
    await p.evaluate(() => { window.__sp = 0; window.__n = 0; window.__alt = window.takt; window.takt = (z) => { window.__sp += Math.max(z[13], z[14]); window.__n++; window.__alt(z); }; });
    await p.waitForTimeout(ms);
    return p.evaluate(() => { window.takt = window.__alt; return window.__sp / Math.max(1, window.__n); });
  };
  await p.tap("#spiel"); await p.waitForTimeout(400);
  await p.tap('#leiste [data-v="live"]'); await p.waitForTimeout(300);
  // (Mastering aus: seine Lautheits-Regelung gleicht den leiseren, dumpferen Klang absichtlich aus – hier zählt nur der Filter)
  await p.evaluate(() => { T.e.live_pads = false; T.e.master_an = false; masterSenden(); zeichnen(); }); await p.waitForTimeout(100);
  await p.evaluate(() => { window.__log = []; const alt = window.ton; window.ton = (x) => { window.__log.push(JSON.stringify(x)); return alt(x); }; });
  const xy = await box("#xy"), f1 = await box("#mitte [data-h]", 0), f2 = await box("#mitte [data-h]", 2);

  console.log("— Filter-Feld mit einem Finger");
  const offen = await pegel(1200);
  await touch("touchStart", [{ x: xy.r.x + 6, y: xy.y + 40, id: 1 }]);
  await touch("touchMove", [{ x: xy.r.x + 8, y: xy.y + 40, id: 1 }]);
  await p.waitForTimeout(250);
  const dumpf = await pegel(1200);
  // (gemessen wird die Spitze: bei Tracks mit kräftigem Sub-Bass sinkt sie mit dem Tiefpass nur um gut 10 %)
  pruefe(dumpf < offen * 0.92, `Filter-Feld ganz links macht den Klang nicht dumpfer (${offen.toFixed(3)} → ${dumpf.toFixed(3)})`);
  await touch("touchEnd", []);
  await p.waitForTimeout(250);
  pruefe((await pegel(1000)) > offen * 0.85, "nach dem Loslassen ist der Filter nicht wieder offen");

  console.log("— Filter-Feld + zwei Flächen + Muster-Platz");
  await p.evaluate("window.__log.length = 0");
  await touch("touchStart", [{ x: xy.x - 100, y: xy.y, id: 1 }]);
  await touch("touchStart", [{ x: xy.x - 100, y: xy.y, id: 1 }, { x: f1.x, y: f1.y, id: 2 }]);
  await touch("touchStart", [{ x: xy.x - 100, y: xy.y, id: 1 }, { x: f1.x, y: f1.y, id: 2 }, { x: f2.x, y: f2.y, id: 3 }]);
  await p.waitForTimeout(80);
  const live = await p.evaluate("T.live");
  pruefe(live.fill && live.stutter, "zwei Flächen zugleich neben dem Filter-Feld: " + JSON.stringify(live));
  for (let i = 0; i < 5; i++) { await touch("touchMove", [{ x: xy.x - 100 + i * 20, y: xy.y - i * 8, id: 1 }, { x: f1.x, y: f1.y, id: 2 }, { x: f2.x, y: f2.y, id: 3 }]); await p.waitForTimeout(30); }
  pruefe((await p.evaluate("window.__log.filter(s => s.includes('filter')).length")) >= 5, "das Filter-Feld folgt dem ersten Finger nicht, während zwei Flächen gehalten werden");
  const ziel = (await p.evaluate("T.p.akt")) === 3 ? 1 : 3, pad = await box("#mitte .plaetze button", ziel);
  await touch("touchStart", [{ x: xy.x, y: xy.y, id: 1 }, { x: f1.x, y: f1.y, id: 2 }, { x: f2.x, y: f2.y, id: 3 }, { x: pad.x, y: pad.y, id: 4 }]);
  await p.waitForTimeout(60);
  await touch("touchEnd", []);
  await p.waitForTimeout(200);
  pruefe((await p.evaluate("T.p.akt")) === ziel, "ein Knopf (Muster-Platz) reagiert nicht auf den vierten Finger");
  const los = await p.evaluate("T.live");
  pruefe(!los.fill && !los.stutter, "nach dem Loslassen hängt eine Fläche: " + JSON.stringify(los));

  console.log("— Blätter öffnen und schließen mit dem Finger");
  for (const [knopf, name] of [["#mehr", "Menü"], ["#stil", "Würfel-Blatt"], ["#tempo", "Tempo-Blatt"]]) {
    await p.tap(knopf);
    await p.waitForTimeout(700);
    pruefe(await p.evaluate("!!T.blatt && !document.querySelector('#blatt-grund').hidden"), name + ": bleibt nach dem Antippen nicht offen");
    await p.tap('#blatt [data-a="blattZu"]');
    await p.waitForTimeout(700);
    pruefe(await p.evaluate("!T.blatt"), name + ": „Fertig“ schließt nicht");
  }
  await p.tap("#mehr");
  await p.waitForTimeout(700);
  await p.touchscreen.tap(200, 30);
  await p.waitForTimeout(300);
  pruefe(await p.evaluate("!T.blatt"), "neben das Blatt tippen schließt es nicht");

  console.log("— zwei Regler zugleich");
  await p.tap('#leiste [data-v="mischer"]'); await p.waitForTimeout(300);
  const n = await p.evaluate("document.querySelectorAll('#mitte .fd').length");
  if (n >= 2) {
    const a = await box("#mitte .fd", 0), d = await box("#mitte .fd", 1);
    const vor = await p.evaluate("[T.p.spuren[0].p.vol, T.p.spuren[1].p.vol]");
    await touch("touchStart", [{ x: a.x, y: a.y, id: 1 }]);
    await touch("touchStart", [{ x: a.x, y: a.y, id: 1 }, { x: d.x, y: d.y, id: 2 }]);
    for (let i = 1; i <= 5; i++) { await touch("touchMove", [{ x: a.x, y: a.y + i * 6, id: 1 }, { x: d.x, y: d.y + i * 6, id: 2 }]); await p.waitForTimeout(30); }
    await touch("touchEnd", []);
    await p.waitForTimeout(100);
    const nach = await p.evaluate("[T.p.spuren[0].p.vol, T.p.spuren[1].p.vol]");
    pruefe(nach[0] < vor[0] && nach[1] < vor[1], `zwei Fader zugleich: ${JSON.stringify(vor)} → ${JSON.stringify(nach)}`);
  }
  await b.close();
  console.log(`\n${geprueft} Prüfungen, ${fehler.length} Fehler`);
  if (fehler.length) { console.log(fehler.map((f) => " - " + f).join("\n")); process.exit(1); }
})().catch((e) => { console.log("ABBRUCH", e.message); process.exit(1); });
