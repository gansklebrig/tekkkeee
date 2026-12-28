#!/usr/bin/env node
/* Probehören und „Mehr davon“ (ab 1.82, auslese.js).   auslese_test.js <adresse> [ordner für bildschirmfotos]
 * 1. Der zweite Würfel startet im eigenen Faden und liefert einen Vorrat; die Oberfläche steht dabei nicht.
 * 2. „Würfeln“ nimmt den Sieger; passt der Vorrat nicht mehr (anderer Stil), wird gewürfelt wie immer.
 * 3. „Mehr davon“ bringt einen verwandten Track (gleiches Tempo, gleiche Tonart), auch ohne Worker.
 * 4. Das Radio lässt im Hintergrund rechnen. 5. Ausschalten und „zu wenig Speicher“ gehen. 6. Signatur und B-Teil stehen auf dem Track-Blatt
 *    und kommen am Klang-Kern an. */
const pw = (() => { try { return require("playwright"); } catch (e) { return require("/opt/npm-tools/node_modules/playwright"); } })();
const adresse = process.argv[2] || "http://127.0.0.1:8123/index.html", fotos = process.argv[3] || "/tmp/tekk-fotos";
require("fs").mkdirSync(fotos, { recursive: true });
const fehler = [];
function pruefe(ok, text) { console.log((ok ? "  ✓ " : "  ✗ ") + text); if (!ok) fehler.push(text); }
async function bis(p, a, ms) { try { await p.waitForFunction(a, null, { timeout: ms || 120000 }); return true; } catch (e) { return false; } }

(async () => {
  const b = await pw.chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required"], ...(process.env.CHROME ? { executablePath: process.env.CHROME } : {}) });
  const c = await b.newContext({ viewport: { width: 400, height: 860 }, hasTouch: true, isMobile: true });
  const p = await c.newPage();
  p.on("console", (m) => { if (m.type() === "warning" && /Probeh/.test(m.text())) console.log("   ", m.text()); });
  p.on("pageerror", (e) => pruefe(false, "Fehler: " + e.message));
  await p.addInitScript(() => { window.tekkAusleseTest = true; });
  await p.goto(adresse);
  await p.waitForFunction("window.tekkBereit || window.tekkFehler", null, { timeout: 180000 });
  await p.waitForFunction("window.py && window.Auslese && T.info && kernDa()", null, { timeout: 180000 });

  console.log("1. Vorrat");
  await p.evaluate(() => { window.pausen = []; let z = performance.now(); setInterval(() => { const j = performance.now(); window.pausen.push(j - z); z = j; }, 20); });
  pruefe(await bis(p, "Auslese.Z.bestes && !Auslese.Z.laeuft"), "der Vorrat steht bereit: " + await p.evaluate("Auslese.text()"));
  const laengste = await p.evaluate("Math.max(...pausen)");
  pruefe(laengste < 700, `die Oberfläche steht nicht (längste Pause ${Math.round(laengste)} ms)`);
  const w = await p.evaluate("Auslese.Z.bestes.werte");
  pruefe(["lied", "hook", "thema", "neu", "geschmack", "punkte"].every((k) => w[k] >= 0 && w[k] <= 1), JSON.stringify(w));

  console.log("2. Würfeln");
  const soll = await p.evaluate("Auslese.Z.bestes.projekt.name");
  await p.evaluate(() => wuerfeln());
  pruefe(await p.evaluate("T.p.name") === soll, "Würfeln nimmt den Sieger");
  pruefe(await bis(p, "Auslese.Z.bestes && !Auslese.Z.laeuft"), "danach entsteht der nächste");
  const alt = await p.evaluate("Auslese.Z.bestes.projekt.name");
  await p.evaluate(() => { T.e.stil = "Dark Psy"; return wuerfeln(); });
  pruefe(await p.evaluate(`T.p.stil === "Dark Psy" && T.p.name !== ${JSON.stringify(alt)}`), "anderer Stil: der alte Vorrat gilt nicht");

  console.log("3. Mehr davon");
  const v = await p.evaluate("[T.p.name, T.p.g.bpm, T.p.grundton, T.p.skala]");
  await p.evaluate(() => Auslese.mehr());
  const k = await p.evaluate("[T.p.erbe || '', T.p.g.bpm, T.p.grundton, T.p.skala]");
  pruefe(k[0].includes(v[0]) && k.slice(1).join() === v.slice(1).join(), "verwandter Track: " + k[0]);
  await p.evaluate(() => wurfkarte());
  const t = await p.evaluate(() => (document.querySelector("#guss-text") || {}).innerText || "");
  pruefe(/Signatur/.test(t) && /B-Teil/.test(t) && /Verwandt/.test(t), "das Track-Blatt zeigt Signatur, B-Teil und Verwandtschaft");
  await p.screenshot({ path: fotos + "/auslese-blatt.png" });
  await p.evaluate(() => { Auslese.Z.aus = "Test"; });
  const v2 = await p.evaluate("T.p.name");
  await p.evaluate(() => Auslese.mehr());
  pruefe((await p.evaluate("T.p.erbe")).includes(v2), "geht auch ohne den zweiten Würfel");
  await p.evaluate(() => { Auslese.Z.aus = ""; });

  console.log("4. Radio");
  await p.evaluate(() => { window.pausen.length = 0; Radio.starten(true); });
  pruefe(await bis(p, "Radio.Z.naechster"), "der nächste Wurf ist vorbereitet");
  const r = await p.evaluate("[Math.max(...pausen), Radio.Z.naechster.projekt.grundton === T.p.grundton]");
  pruefe(r[0] < 700 && r[1], `im Hintergrund, in der gleichen Tonart (längste Pause ${Math.round(r[0])} ms)`);
  await p.evaluate(() => Radio.aus(true));

  console.log("5. Ausschalten");
  await p.evaluate(() => { T.e.probehoeren = "aus"; });
  pruefe(await p.evaluate("Auslese.nehmen() === null && /^aus/.test(Auslese.text())"), "aus heißt aus");
  await p.evaluate(() => { T.e.probehoeren = "an"; });

  console.log("5b. Liedlänge und Melodie-Verlauf (ab 1.83)");
  const l = await p.evaluate(() => { const n = (x) => x.kette.length, r = {};
    for (const v of ["kurz", "episch", "lang"]) { py("liedlaenge", v); let s = 0; for (let i = 0; i < 6; i++) s += n(py("wuerfeln", null, "Tekk", "Klassisch")); r[v] = s / 6; }
    T.p = py("wuerfeln", null, "Tekk", "Klassisch"); r.zeilen = py("verlauf_zeilen", T.p).length; r.boegen = T.p.verlauf.boegen.length; return r; });
  pruefe(l.kurz < l.lang && l.lang < l.episch, `Abschnitte je Lied: kurz ${l.kurz.toFixed(1)} · lang ${l.lang.toFixed(1)} · episch ${l.episch.toFixed(1)}`);
  pruefe(l.zeilen >= 3 && l.boegen >= 3, `Melodie-Verlauf: ${l.boegen} Bögen in ${l.zeilen} Liedteilen`);
  await p.evaluate(() => { T.auf = Object.assign(T.auf || {}, { "w:verlauf": true, "menue:laenge": true }); wurfkarte(); });
  pruefe(/Vorstellung/.test(await p.evaluate(() => (document.querySelector("#verlauf-text") || {}).innerText || "")), "das Track-Blatt zeigt ihn");
  await p.evaluate(() => menue());
  pruefe(await p.evaluate(() => document.querySelectorAll('[data-a="liedLaenge"]').length) === 3, "Liedlänge steht im Menü");

  console.log("6. Regie");
  const bef = await p.evaluate(() => {
    let q = null;
    for (let i = 0; i < 30 && !(q && q.b_teil && q.signatur); i++) q = py("wuerfeln", null, "Tekk", "Klassisch");
    const raus = [], kette = q.kette;
    let nr = 0;
    kette.forEach((m, i) => { const tp = Math.max(1, Math.round(q.muster[m].len / 16));
      for (let d = 0; d < q.kette_n[i]; d++) for (let t = 0; t < tp; t++) {
        const a = py("regie_tick", nr ? null : q, [1, t * 16 + 2, m, t + 100 * nr, 0], [i, q.kette_n[i] - d], false, { signatur: "an", b_teil: "an" }, nr * 1.5);
        raus.push(...a.befehle.map((x) => x.c + ":" + (x.n || 0))); nr++;
      } });
    raus.map((x) => 0);
    ton({ c: "folge_b", n: 4, st: 16, f: [0, 5, 3, 7] }); ton({ c: "folge_b", n: 0 });
    return raus;
  });
  pruefe(bef.includes("folge_b:4") && bef.includes("zusatz:0"), "Signatur und B-Teil kommen aus der Regie");
  console.log(fehler.length ? fehler.length + " FEHLER" : "Probehören: alles in Ordnung");
  await b.close();
  process.exit(fehler.length ? 1 : 0);
})().catch((e) => { console.log("ABBRUCH", e); process.exit(1); });
