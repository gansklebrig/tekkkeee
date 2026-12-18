#!/usr/bin/env node
/* Gamepad-Steuerung (ab 1.73) – gedacht fürs Anbernic RG353V, gilt für jedes Pad.
 *   pad_test.js <adresse> [ordner für bildschirmfotos]
 * 1. Das Pad wird erkannt, und ☰ → Gamepad zeigt jede Taste mit beiden Belegungen.
 * 2. Antippen löst aus, was draufsteht (A = Start/Stop, X = würfeln, Steuerkreuz = Ansicht).
 * 3. Die Ebenen-Taste halten: Tastenkarte im Bild und die zweite Belegung gilt; Loslassen stellt alles zurück.
 * 4. Die Sticks sind die vier Regler: auslenken ändert, Stick drücken setzt auf den Grundwert zurück.
 * 5. Umbelegen wirkt sofort, bleibt gespeichert und übersteht einen Neustart der Seite.
 * 6. Ausgeschaltet tut das Pad nichts.
 * 7. Zufall: alle Tasten wild durcheinander – kein Fehler, keine Sackgasse, der Track bleibt heil. */
const pw = (() => { try { return require("playwright"); } catch (e) { return require("/opt/npm-tools/node_modules/playwright"); } })();
const adresse = process.argv[2] || "http://127.0.0.1:8123/index.html";
const fotos = process.argv[3] || "/tmp/tekk-fotos";
require("fs").mkdirSync(fotos, { recursive: true });
const fehler = [];
let geprueft = 0;
function pruefe(ok, text) { geprueft++; if (!ok) { fehler.push(text); console.log("  ✗ " + text); } else console.log("  ✓ " + text); }
const T = (p, a, arg) => p.evaluate(a, arg);
const warte = (p, ms) => p.waitForTimeout(ms);
async function tipp(p, sel) { await p.click(sel); await warte(p, 60); }

async function bereit(p) {
  await p.waitForFunction("window.tekkBereit || window.tekkFehler", null, { timeout: 180000 });
  const f = await p.evaluate("window.tekkFehler");
  if (f) throw new Error("Start: " + f);
  await p.waitForFunction("window.py && T.info && typeof PAD !== 'undefined'", null, { timeout: 180000 });
}

/* Ein erfundenes Pad in die Seite legen: 17 Tasten, 4 Achsen. Die Schleife von pad.js liest es wie ein echtes. */
async function padEinbauen(p) {
  await p.evaluate(() => {
    window.__pad = { id: "Anbernic RG353V (Test)", index: 0, connected: true, mapping: "standard",
      buttons: Array.from({ length: 17 }, () => ({ pressed: false, value: 0 })), axes: [0, 0, 0, 0] };
    navigator.getGamepads = () => [window.__pad];
    window.dispatchEvent(new Event("gamepadconnected"));
    if (typeof padStart === "function") padStart();
  });
  await warte(p, 120);
}
/* Taste drücken und wieder loslassen (oder nur drücken / nur loslassen) */
async function druecken(p, nr, an) {
  await p.evaluate(([n, a]) => { const b = window.__pad.buttons[n]; b.pressed = a; b.value = a ? 1 : 0; }, [nr, !!an]);
  await warte(p, 90);
}
async function taste(p, nr, was) {
  if ((was || "beides") !== "hoch") await druecken(p, nr, true);
  if ((was || "beides") === "beides" || was === "hoch") await druecken(p, nr, false);
}
/* Menü öffnen und den Abschnitt „Gamepad“ sicher aufgeklappt haben (der Zustand wird gemerkt – nicht blind nochmal tippen) */
async function padMenue(p) {
  await tipp(p, '[data-a="menue"]');
  if (await p.locator('[data-a="padBelegBlatt"]').count() === 0) await tipp(p, '[data-a="klapp"][data-v="menue:pad"]');
  await p.waitForSelector('[data-a="padBelegBlatt"]', { timeout: 15000 });
}

async function achse(p, nr, wert, ms) {
  await p.evaluate(([n, v]) => { window.__pad.axes[n] = v; }, [nr, wert]);
  await warte(p, ms || 300);
  await p.evaluate(([n]) => { window.__pad.axes[n] = 0; }, [nr]);
  await warte(p, 80);
}

(async () => {
  const b = await pw.chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required"] });
  // Bildschirm wie das RG353V: 640×480, kein Touch-Handy-Format
  const c = await b.newContext({ viewport: { width: 640, height: 480 }, deviceScaleFactor: 1, hasTouch: true });
  const p = await c.newPage();
  p.on("pageerror", (e) => { fehler.push("Fehler: " + e.message); console.log("  ✗ Fehler:", e.message); });
  p.on("console", (m) => { if (m.type() === "error" && !/api\.github\.com|Failed to load resource/.test(m.text())) { fehler.push("Konsole: " + m.text().slice(0, 200)); console.log("  ✗ Konsole:", m.text().slice(0, 200)); } });
  await p.route("**/api.github.com/**", (r) => r.fulfill({ status: 201, contentType: "application/json", body: "{}" }));
  await p.goto(adresse);
  await bereit(p);
  await padEinbauen(p);

  console.log("1. Erkannt und einstellbar");
  pruefe(await T(p, "PAD.da === true"), "das Pad ist angemeldet");
  await padMenue(p);
  pruefe(await p.locator('[data-a="padBelegBlatt"]').count() === 34, "jede der 17 Tasten hat zwei Belegungen (antippen und mit Ebene)");
  pruefe(await p.locator('[data-a="padEin"]').count() === 1 && await p.locator('[data-a="padStandard"]').count() === 1,
    "Gamepad-Steuerung lässt sich abschalten und auf die Werkseinstellung zurücksetzen");
  pruefe(await T(p, "$('#blatt').getBoundingClientRect().right <= innerWidth + 1"), "das Blatt ragt nicht seitlich hinaus");
  await p.screenshot({ path: fotos + "/pad-einstellungen.png" });
  await tipp(p, '[data-a="blattZu"]');

  console.log("2. Antippen löst aus, was draufsteht");
  const vorher = await T(p, "T.p.saat");
  await taste(p, 2);                                   // X = würfeln
  pruefe(await p.waitForFunction("T.p.saat !== " + vorher, null, { timeout: 90000 }).then(() => true, () => false),
    "X würfelt einen neuen Track");
  const ans = await T(p, "T.ansicht");
  await taste(p, 15);                                  // Steuerkreuz rechts = nächste Ansicht
  pruefe(await T(p, "T.ansicht") !== ans, "Steuerkreuz rechts blättert zur nächsten Ansicht");
  await taste(p, 14);
  pruefe(await T(p, "T.ansicht") === ans, "Steuerkreuz links wieder zurück");
  const v0 = await T(p, "T.p.akt");
  await taste(p, 5);                                   // R1 = nächste Variation
  pruefe(await T(p, "T.p.akt") !== v0, "R1 schaltet auf die nächste Variation");
  await taste(p, 4);
  pruefe(await T(p, "T.p.akt") === v0, "L1 wieder zurück");

  console.log("3. Die Ebene");
  await taste(p, 6, "runter");                         // L2 gedrückt halten
  pruefe(await T(p, "PAD.ebene === true"), "die Ebenen-Taste ist erkannt");
  pruefe(await T(p, "!$('#padkarte').hidden && $('#padkarte').textContent.length > 10"), "die Tastenkarte steht im Bild");
  await p.screenshot({ path: fotos + "/pad-tastenkarte.png" });
  const bpm0 = await T(p, "T.p.g.bpm");
  await taste(p, 5);                                   // L2 + R1 = Tempo +1
  pruefe(await T(p, "T.p.g.bpm") === bpm0 + 1, "mit gehaltener Ebene macht R1 das Tempo um 1 schneller");
  await taste(p, 6, "hoch");
  pruefe(await T(p, "PAD.ebene === false && $('#padkarte').hidden"), "Loslassen beendet die Ebene und blendet die Karte aus");
  await taste(p, 5);
  pruefe(await T(p, "T.p.akt") !== v0, "ohne Ebene schaltet R1 wieder die Variation");
  await taste(p, 4);

  console.log("4. Die Sticks sind die vier Regler");
  await tipp(p, '#leiste [data-v="mischer"]');
  let ids = await T(p, "padRegler()");
  if (!ids.length) { await tipp(p, '#leiste [data-v="klang"]'); ids = await T(p, "padRegler()"); }
  pruefe(Array.isArray(ids) && ids.length > 0 && ids[0], "die Ansicht liefert Regler für die Sticks");
  // erst in die Mitte stellen, damit nach oben und nach unten beides möglich ist
  await p.evaluate(() => { const r = reglerInfo(padRegler()[0]); r.setz(Math.round((r.min + r.max) / 2)); });
  await warte(p, 120);
  const w0 = await T(p, "reglerInfo(padRegler()[0]).wert");
  await achse(p, 0, 1.0, 400);
  const w1 = await T(p, "reglerInfo(padRegler()[0]).wert");
  pruefe(w1 > w0, `der linke Stick nach rechts dreht Regler 1 hoch (${w0} → ${w1})`);
  await achse(p, 0, -1.0, 900);
  const w2 = await T(p, "reglerInfo(padRegler()[0]).wert");
  const gr = await T(p, "reglerInfo(padRegler()[0]).min");
  pruefe(w2 < w1 && w2 >= gr, `nach links wieder herunter und nie unter die Grenze (${w2} ≥ ${gr})`);
  await taste(p, 10);                                  // Stick links drücken
  const std = await T(p, "reglerInfo(padRegler()[0]).std");
  pruefe(await T(p, "reglerInfo(padRegler()[0]).wert") === std, "Stick drücken setzt den Regler auf den Grundwert");
  pruefe(await T(p, "(() => { const v0 = reglerInfo(padRegler()[0]).wert; return new Promise(r => setTimeout(() => r(reglerInfo(padRegler()[0]).wert === v0), 300)); })()"),
    "in Ruhe wandert kein Regler von allein (Totzone)");

  console.log("5. Umbelegen");
  await padMenue(p);
  await tipp(p, '[data-a="padBelegBlatt"][data-v="1"]');       // Taste B
  pruefe(await p.locator('[data-a="padBelegen"]').count() > 10, "das Blatt zeigt, was die Taste tun kann");
  await tipp(p, '[data-a="padBelegen"][data-v="1:1:wuerfeln"]');
  pruefe(await T(p, "PAD.belegung[1] === 'wuerfeln'"), "B ist jetzt „Neu würfeln“");
  pruefe(await T(p, "(lager('tekk.pad', {}).belegung || {})['1'] === 'wuerfeln'"), "die Belegung ist gespeichert");
  await tipp(p, '[data-a="blattZu"]');
  const saat2 = await T(p, "T.p.saat");
  await taste(p, 1);
  pruefe(await p.waitForFunction("T.p.saat !== " + saat2, null, { timeout: 90000 }).then(() => true, () => false), "B würfelt jetzt wirklich");
  await p.reload();
  await bereit(p);
  await padEinbauen(p);
  pruefe(await T(p, "PAD.belegung[1] === 'wuerfeln'"), "nach dem Neustart der Seite gilt die eigene Belegung weiter");
  await p.evaluate(() => { A.padStandard(); });
  pruefe(await T(p, "PAD.belegung[1] === 'zu'"), "die Werkseinstellung kommt zurück");
  await p.evaluate(() => { if (!$('#blatt-grund').hidden) A.blattZu(); });

  console.log("6. Abgeschaltet tut es nichts");
  await p.evaluate(() => { PAD.an = false; padSichern(); });
  const saat3 = await T(p, "T.p.saat");
  await taste(p, 2);
  await warte(p, 400);
  pruefe(await T(p, "T.p.saat") === saat3, "mit abgeschalteter Gamepad-Steuerung passiert nichts");
  await p.evaluate(() => { PAD.an = true; padSichern(); padStart(); });

  console.log("7. Zufall: alles durcheinander");
  const vor = await T(p, "T.p.muster.length");
  for (let i = 0; i < 120; i++) {
    const nr = Math.floor(Math.random() * 17);
    await p.evaluate(([n]) => {
      const b = window.__pad.buttons[n];
      b.pressed = !b.pressed; b.value = b.pressed ? 1 : 0;
      window.__pad.axes[Math.floor(Math.random() * 4)] = Math.random() * 2 - 1;
    }, [nr]);
    await warte(p, 25);
  }
  await p.evaluate(() => {
    window.__pad.buttons.forEach((b) => { b.pressed = false; b.value = 0; });
    window.__pad.axes = [0, 0, 0, 0];
  });
  await warte(p, 300);
  pruefe(await T(p, "T.p && T.p.muster.length === " + vor), "der Track ist heil geblieben");
  pruefe(await T(p, "!document.body.classList.contains('kaputt')") && await T(p, "typeof T.p.akt === 'number'"), "keine Sackgasse");
  await p.screenshot({ path: fotos + "/pad-zufall.png" });

  await b.close();
  console.log(`\n${geprueft} Prüfungen, ${fehler.length} Fehler`);
  if (fehler.length) { console.log(fehler.map((f) => "  - " + f).join("\n")); process.exit(1); }
  console.log("Gamepad: alles in Ordnung");
})().catch((e) => { console.log("✗ " + (e && e.stack || e)); process.exit(1); });
