#!/usr/bin/env node
/* Der Ton reißt nie ab.
 *
 * Zwei Teile:
 *   1. Mischer-Dauerfeuer – sehr viele, sehr schnelle Regler-Bewegungen (ein Wert je Bild, mehrere Finger zugleich, über
 *      beide Anschläge hinaus, in allen acht Bänken, mit stumm/solo, während Musik läuft, beim Würfeln, beim Übergang).
 *      Danach müssen die Grundwerte wieder Ton ergeben, es darf kein krummer Wert (NaN, Unendlich) im Projekt stehen und
 *      der Klang-Kern darf sich nicht in einen Zustand gerechnet haben, aus dem es kein Zurück gibt.
 *   2. Ton-Wächter – die drei Arten, wie der Web-Ton stehen bleiben kann, werden nachgestellt: AudioContext angehalten,
 *      Verbindung zum Ausgang getrennt, Ton-Faden gestorben. Aus jeder muss der Ton VON SELBST zurückkommen, ohne dass
 *      jemand die App neu startet, und der Track muss weiterlaufen.  (Ohne den Wächter aus 1.61 ist Teil 2 rot.)
 *
 *   ton_test.js <adresse>
 */
const pw = (() => { try { return require("playwright"); } catch (e) { return require("/opt/npm-tools/node_modules/playwright"); } })();
const adresse = process.argv[2] || "http://127.0.0.1:8123/index.html";
const fehler = [];
let geprueft = 0;
function pruefe(ok, text) { geprueft++; if (!ok) { fehler.push(text); console.log("  ✗ " + text); } }

let saat = 20261216;
const r01 = () => { saat = (saat * 1103515245 + 12345) & 0x7fffffff; return saat / 0x7fffffff; };
const wahl = (a) => a[Math.min(a.length - 1, Math.floor(r01() * a.length))];

(async () => {
  const b = await pw.chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required"] });
  const c = await b.newContext({ viewport: { width: 400, height: 860 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
  const p = await c.newPage();
  p.on("pageerror", (e) => { fehler.push("Fehler: " + e.message); });
  await p.goto(adresse);
  await p.waitForFunction("window.tekkBereit || window.tekkFehler", null, { timeout: 180000 });
  const cdp = await c.newCDPSession(p);
  const touch = (type, punkte) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: punkte });

  /* Mittlerer Spitzenpegel der Summe über eine Zeitspanne – dazu, was sonst noch zählt: läuft der Ton-Faden überhaupt
     (Zahl der Zustands-Meldungen), wie steht der Kontext, wie oft hat sich der Kern selbst geheilt. */
  const pegel = async (ms) => {
    await p.evaluate(() => { window.__sp = 0; window.__n = 0; window.__alt = window.takt; window.takt = (z) => { window.__sp += Math.max(z[13], z[14]); window.__n++; window.__alt(z); }; });
    await p.waitForTimeout(ms);
    return p.evaluate(() => {
      window.takt = window.__alt;
      const krumm = [];
      T.p.spuren.forEach((sp, t) => Object.keys(sp.p).forEach((k) => { if (!(Math.abs(+sp.p[k]) < 1e9)) krumm.push(t + ":" + k + "=" + sp.p[k]); }));
      Object.keys(T.p.g).forEach((k) => { if (!(Math.abs(+T.p.g[k]) < 1e9)) krumm.push("g:" + k + "=" + T.p.g[k]); });
      return { sp: window.__sp / Math.max(1, window.__n), n: window.__n, ctx: ctx.state, spielt: T.spielt, geheilt: T.z ? T.z[40] | 0 : -1, krumm };
    });
  };
  // alle Regler auf ihren Grundwert – wie ein Doppeltipp auf jeden Regler, plus „alle laut“
  const grund = () => p.evaluate(() => {
    const std = I().p_standard, g = I().g_standard;
    for (let t = 0; t < 8; t++) for (const k of Object.keys(I().spur_regler)) if (std[k] != null) spurAendern(t, k, std[k]);
    for (const k of Object.keys(I().global_regler)) if (g[k] != null) globAendern(k, g[k]);
    A.alleLaut();
    for (const k of Object.keys(T.live)) if (T.live[k]) liveSetzen(k, false);
    if (!T.spielt) A.spiel();
  });

  await p.tap("#spiel"); await p.waitForTimeout(800);
  const anfang = await pegel(1200);
  pruefe(anfang.sp > 0.02, `am Anfang kommt kein Ton (${anfang.sp.toFixed(3)})`);

  console.log("— Mischer-Dauerfeuer");
  await p.tap('#leiste [data-v="mischer"]'); await p.waitForTimeout(400);
  const n = await p.locator("#mitte .fd").count();
  pruefe(n >= 9, `der Mischer zeigt nur ${n} Regler`);
  const kasten = [];
  for (let i = 0; i < n; i++) kasten.push(await p.locator("#mitte .fd").nth(i).boundingBox());
  const BAENKE = ["vol", "pan", "cut", "dly", "rev", "sc", "fx2", "drive"];
  for (let runde = 0; runde < BAENKE.length; runde++) {
    const bank = BAENKE[runde];
    await p.evaluate((bk) => { T.e.bank = bk; zeichnen(); }, bank);
    await p.waitForTimeout(120);
    if (runde === 2) await p.evaluate(() => A.wuerfeln()).catch(() => {});        // mitten im Würfeln
    if (runde === 5) await p.evaluate(() => A.uebergang()).catch(() => {});       // mitten im Übergang
    // drei Finger auf drei Reglern, jeder Schritt ein neuer Wert, weit über beide Anschläge hinaus
    const idx = [runde % n, (runde + 3) % n, (runde + 6) % n];
    const punkte = (f) => idx.map((i, j) => { const r = kasten[i]; return { x: r.x + r.width / 2, y: r.y + r.height * (0.5 + 5 * (f(j) - 0.5)), id: j + 1 }; });
    await touch("touchStart", punkte(() => 0.5));
    for (let k = 0; k < 60; k++) {
      await touch("touchMove", punkte((j) => (k % 2 === 0) === (j % 2 === 0) ? -2 : 3));       // abwechselnd an beide Anschläge
      if (k % 20 === 7) await p.evaluate((t) => A.solo({ dataset: { v: String(t) } }), Math.floor(r01() * 8));
      if (k % 20 === 17) await p.evaluate((t) => A.stumm({ dataset: { v: String(t) } }), Math.floor(r01() * 8));
    }
    await touch("touchEnd", []);
    await grund();
    await p.waitForTimeout(900);
    const z = await pegel(1200);
    pruefe(z.n > 10, `Bank „${bank}“: der Ton-Faden meldet nichts mehr (${z.n} Meldungen)`);
    pruefe(z.sp > 0.02, `Bank „${bank}“: nach den Grundwerten kommt kein Ton zurück (${z.sp.toExponential(2)})`);
    pruefe(!z.krumm.length, `Bank „${bank}“: krumme Werte im Projekt: ${z.krumm.slice(0, 4).join(", ")}`);
    pruefe(z.ctx === "running", `Bank „${bank}“: Kontext ${z.ctx}`);
  }
  // ein krummer Wert direkt in die Brücke: er darf weder ankommen noch im Projekt stehen bleiben
  console.log("— krumme Werte an der Grenze");
  await p.evaluate(() => { spurAendern(2, "vol", NaN); spurAendern(3, "cut", ""); globAendern("vol", Infinity); globAendern("drive", undefined); ton({ c: "p", t: 1, k: undefined, v: 0.5 }); ton({ c: "g", k: "vol", v: NaN }); });
  await p.waitForTimeout(600);
  const kr = await pegel(1200);
  pruefe(!kr.krumm.length, `krumme Werte bleiben im Projekt stehen: ${kr.krumm.slice(0, 4).join(", ")}`);
  await grund(); await p.waitForTimeout(600);
  pruefe((await pegel(1200)).sp > 0.02, "nach den krummen Werten kommt kein Ton zurück");

  console.log("— Ton-Wächter: AudioContext angehalten");
  await p.evaluate(() => ctx.suspend());
  await p.waitForTimeout(6000);                       // der Wächter darf hier niemanden brauchen, der etwas antippt
  let w = await pegel(1500);
  pruefe(w.sp > 0.02 && w.ctx === "running", `der Ton kommt nach einem angehaltenen Kontext nicht von selbst zurück (${w.sp.toExponential(2)}, ${w.ctx})`);
  pruefe(w.spielt, "nach dem Wiederanlauf läuft der Track nicht weiter");

  console.log("— Ton-Wächter: Verbindung zum Ausgang getrennt");
  await p.evaluate(() => { window.__verbunden = 0; const a = knoten.connect.bind(knoten); knoten.connect = (z) => { window.__verbunden++; return a(z); }; knoten.disconnect(); });
  await p.waitForTimeout(6000);
  pruefe((await p.evaluate("window.__verbunden")) > 0, "eine getrennte Verbindung zum Ausgang wird nie wieder hergestellt");
  w = await pegel(1200);
  pruefe(w.sp > 0.02, `nach dem Neuverbinden kommt kein Ton (${w.sp.toExponential(2)})`);

  console.log("— Ton-Wächter: Ton-Faden gestorben");
  await p.evaluate(() => { window.__meld = []; const a = window.melde; window.melde = (t, s) => { window.__meld.push(t); return a(t, s); }; });
  // genau das, was der Browser tut, wenn process() wirft: keine Meldungen mehr aus dem Ton-Faden
  await p.evaluate(() => { knoten.port.onmessage = null; });
  await p.waitForTimeout(9000);
  w = await pegel(1500);
  pruefe(w.n > 10, "nach dem Tod des Ton-Fadens kommt kein Zustand mehr (der Ton-Weg wurde nicht neu aufgebaut)");
  pruefe(w.sp > 0.02, `nach dem Tod des Ton-Fadens kommt kein Ton zurück (${w.sp.toExponential(2)})`);
  pruefe(w.spielt, "nach dem Tod des Ton-Fadens läuft der Track nicht weiter");
  pruefe((await p.evaluate("window.__meld.some((t) => /Ton neu gestartet/.test(t))")), "es gab keine Meldung „Ton neu gestartet“");

  await b.close();
  console.log(fehler.length ? `\n${fehler.length} von ${geprueft} Prüfungen schiefgegangen` : `\nTon-Test: ${geprueft} Prüfungen in Ordnung`);
  process.exit(fehler.length ? 1 : 0);
})();
