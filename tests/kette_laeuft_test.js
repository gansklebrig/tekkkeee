#!/usr/bin/env node
/* Die Lied-Kette friert nie von selbst ein (ab 1.85, wie Tekk-Maschine 1.107) – im Handy-Format mit echtem Ton-Faden:
 *   kette_laeuft_test.js <adresse>
 * Nach jedem Eingriff bei laufender Musik – vor allem mitten im Übergang – muss das Lied weiterlaufen: mindestens drei
 * verschiedene Variationen hintereinander. Nur „Kette hält“ darf sie anhalten. */
const pw = (() => { try { return require("playwright"); } catch (e) { return require("/opt/npm-tools/node_modules/playwright"); } })();
const adresse = process.argv[2] || "http://127.0.0.1:8123/index.html";
const fehler = [];
let geprueft = 0;
function pruefe(ok, text) { geprueft++; console.log((ok ? "  ✓ " : "  ✗ ") + text); if (!ok) fehler.push(text); }

(async () => {
  const b = await pw.chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--autoplay-policy=no-user-gesture-required"] });
  try {
    const c = await b.newContext({ viewport: { width: 412, height: 892 }, hasTouch: true, isMobile: true });
    const p = await c.newPage();
    p.on("pageerror", (e) => { fehler.push("Fehler: " + e.message); console.log("  ✗ Fehler:", e.message); });
    await p.goto(adresse);
    await p.waitForFunction("window.tekkBereit || window.tekkFehler", null, { timeout: 180000 });
    const T = (x) => p.evaluate(x);
    const warte = (ms) => p.waitForTimeout(ms);
    const bis = async (x, ms) => { try { await p.waitForFunction(x, null, { timeout: ms }); return true; } catch (e) { return false; } };
    const kurz = `(() => { T.p.g.bpm = 240; T.p.kette_n = (T.p.kette || []).map(() => 1); for (const m of T.p.muster) if (!musterLeer(m)) m.len = 16; })()`;
    const folge = async (ms) => {
      const f = [], t0 = Date.now();
      while (Date.now() - t0 < ms) { const m = await T("T.spielt ? T.lauf : -1"); if (m >= 0 && f[f.length - 1] !== m) f.push(m); await warte(40); }
      return f;
    };
    const frisch = async () => {
      if (await T("T.spielt")) { await T("A.spiel()"); await bis("!T.spielt", 4000); }
      await T(`(() => { T.e.stil = "Techno"; T.e.lied = true; T.ketteHaelt = false; T.e.im_takt = true; T.e.weich = true; T.e.var_wechsel = "takt"; T.p = py("wuerfeln", null, "Techno", "Klassisch"); T.ketteHalt = null; T.p.start_var = null;
        const v = T.p.muster.map((m, i) => musterLeer(m) ? -1 : i).filter((i) => i >= 0); T.p.kette = v.slice(0, 4); })()`);
      await T(kurz);
      await T("allesSenden()");
      await warte(300);
      await T("A.spiel()");
      await bis("T.spielt && T.z && T.z[41] >= 1", 8000);
    };
    const weiter = async (wie, tun, ruhig) => {
      await frisch();
      await tun();
      if (ruhig) pruefe(await bis(ruhig, 60000), "   (der Übergang ist durch)");
      await T(kurz);
      await T("(() => { T.p.muster.forEach((m, i) => { if (!musterLeer(m)) musterSenden(null, i); }); ton({ c: 'g', k: 'bpm', v: 240 }); ketteSenden(); })()");
      const f = await folge(9000);
      pruefe(new Set(f).size >= 3 && !(await T("T.ketteHaelt")), `${wie}: die Kette läuft weiter (${f.join(" → ")})`);
    };
    const imUebergang = (dann) => async () => {
      await T("T.e.stil = 'Dark Psy'; wuerfeln()");
      pruefe(await bis("T.wechsel", 15000), "   (ein Würfel-Übergang läuft)");
      await warte(900);
      if (dann) await dann();
    };
    const tippen = (inKette) => () => T(`(() => { const k = T.p.kette, weg = k.find((x) => x !== k[0] && x !== k[k.length - 1] && x !== k[(T.ketteWeiter || { pos: 0 }).pos] && x !== T.lauf);
      if (!${inKette}) { T.p.kette = k.filter((x) => x !== weg); T.p.kette_n = T.p.kette.map(() => 1); T.ketteWeiter.pos = Math.min(T.ketteWeiter.pos, T.p.kette.length - 1); }
      variationWaehlen(weg); })()`);
    const ohne = "!T.wechsel && !(T.z && T.z[42] > 0)";

    await weiter("Würfel-Übergang, nichts angefasst", imUebergang(), ohne);
    await weiter("im Würfel-Übergang eine Variation angetippt", imUebergang(tippen(true)), ohne);
    await weiter("im Würfel-Übergang eine Variation außerhalb der Kette angetippt", imUebergang(tippen(false)), ohne);
    await weiter("im Würfel-Übergang die Stimmung gewechselt und neu gewürfelt", imUebergang(async () => { await T("T.e.stil = 'Psycore'; wuerfeln()"); await warte(500); }), ohne);
    await weiter("im Würfel-Übergang neu gewürfelt, dann getippt", imUebergang(async () => { await T("T.e.stil = 'Tekk'; wuerfeln()"); await warte(900); await tippen(true)(); }), ohne);
    await weiter("„Übergang → nächstes“", async () => { await T("A.uebergang()"); await bis("T.z[42] > 0", 2000); }, ohne);
    await weiter("„Übergang → nächstes“ mit anderem Ziel", async () => { await T("A.uebergang()"); await bis("T.z[42] > 0", 2000); await T("variationWaehlen(T.p.kette[3])"); }, ohne);
    await weiter("↶ mitten im Übergang", imUebergang(async () => { await T("zurueck()"); await warte(300); }), ohne);
    await weiter("Kette aus und wieder an", async () => { await T("A.lied()"); await warte(700); await T("A.lied()"); });
    await frisch();
    await T("T.p.muster[T.p.kette[1]].len = 8; musterSenden(null, T.p.kette[1])");
    let f = await folge(8000);
    pruefe(new Set(f).size >= 3, `Variation mit nur acht Schritten: die Kette läuft darüber hinweg (${f.join(" → ")})`);
    await T("ketteHalten(true)");
    await warte(1200);
    f = await folge(5000);
    pruefe(f.length === 1 && await T("T.ketteHaelt"), `„Kette hält“ von Hand hält weiterhin (${f.join(" → ")})`);
  } finally { await b.close(); }
  console.log(fehler.length ? `\n${fehler.length} Fehler (von ${geprueft} Prüfungen):\n - ` + fehler.join("\n - ") : `\nAlles in Ordnung (${geprueft} Prüfungen).`);
  process.exit(fehler.length ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
