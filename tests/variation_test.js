#!/usr/bin/env node
/* Variationen und Mastering (ab 1.48, wie Tekk-Maschine 1.14) – im Handy-Format mit echtem Ton-Faden:
 *   variation_test.js <adresse> [ordner für bildschirmfotos]
 * Prüft: Variation antippen startet sofort / nur wählen (mit „▶ startet hier“), Play beginnt dort (auch mit Lied-Kette und nach
 * dem Laden), Wechsel-Arten, Variation außerhalb der Kette (einbauen, ab hier neu, einmal) mit ↶, Mastering an/aus und Werte,
 * Eingriffe während des Würfel-Übergangs bleiben (der Übergang bekommt den Stand). */
const pw = (() => { try { return require("playwright"); } catch (e) { return require("/opt/npm-tools/node_modules/playwright"); } })();
const adresse = process.argv[2] || "http://127.0.0.1:8123/index.html", fotos = process.argv[3] || "/tmp/tekk-fotos";
require("fs").mkdirSync(fotos, { recursive: true });
const fehler = [];
let geprueft = 0;
function pruefe(ok, text) { geprueft++; console.log((ok ? "  ✓ " : "  ✗ ") + text); if (!ok) fehler.push(text); }

(async () => {
  const b = await pw.chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required"] });
  try {
    const c = await b.newContext({ viewport: { width: 412, height: 892 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
    const p = await c.newPage();
    p.on("pageerror", (e) => { fehler.push("Fehler: " + e.message); console.log("  ✗ Fehler:", e.message, (e.stack || "").split("\n").slice(1, 3).join(" | ")); });
    p.on("console", (m) => { if (m.type() === "error") { fehler.push("Konsole: " + m.text().slice(0, 200)); console.log("  ✗ Konsole:", m.text().slice(0, 200)); } });
    await p.goto(adresse);
    await p.waitForFunction("window.tekkBereit || window.tekkFehler", null, { timeout: 180000 });
    const T = (x) => p.evaluate(x);
    const warte = (ms) => p.waitForTimeout(ms);
    const laeuft = async (m, ms) => { try { await p.waitForFunction(`T.spielt && T.lauf === ${m}`, null, { timeout: ms || 3000 }); return true; } catch (e) { return false; } };
    const steht = async () => { if (await T("T.spielt")) { await p.click("#spiel"); await p.waitForFunction("!T.spielt", null, { timeout: 3000 }).catch(() => {}); } };
    await p.click('#leiste [data-v="live"]');
    await T(`(() => { T.p.g.bpm = 240; for (const m of T.p.muster) if (!musterLeer(m)) m.len = 16; allesSenden(); })()`);
    await warte(400);
    const gef = await T("T.p.muster.map((m, i) => musterLeer(m) ? -1 : i).filter((i) => i >= 0)");

    console.log("— Variation antippen (ohne Kette)");
    await T("T.e.lied = false; ketteSenden(); T.e.var_tippen = 'sofort'; zeichnen()");
    await p.click(`#mitte .plaetze [data-v="${gef[2]}"]`);
    pruefe(await laeuft(gef[2]), "im Stand antippen: spielt sofort genau diese Variation");
    await steht();
    await T("T.e.var_tippen = 'waehlen'; zeichnen()");
    await p.click(`#mitte .plaetze [data-v="${gef[3]}"]`);
    await warte(400);
    pruefe(!(await T("T.spielt")), "„nur wählen“: bleibt still");
    pruefe(await T(`startVariation() === ${gef[3]} && document.querySelector('#mitte .plaetze [data-v="${gef[3]}"]').classList.contains('start')`), "„▶ startet hier“ steht an der gewählten Variation");
    await p.screenshot({ path: `${fotos}/variation-startet-hier.png` });
    await p.click("#spiel");
    pruefe(await laeuft(gef[3]), "Play beginnt genau dort");

    console.log("— Wechsel bei laufender Musik");
    for (const art of ["sofort", "takt", "phrase"]) {
      await T(`T.e.var_wechsel = '${art}'`);
      await p.waitForFunction("T.spielt && (T.pos % 16) >= 1 && (T.pos % 16) <= 3", null, { timeout: 4000 }).catch(() => {});
      const ziel = await T(`T.lauf === ${gef[0]} ? ${gef[1]} : ${gef[0]}`);
      const t0 = Date.now();
      await p.click(`#mitte .plaetze [data-v="${ziel}"]`);
      await laeuft(ziel, 6000);
      const dt = Date.now() - t0, schritt = 60000 / 240 / 4;
      const ok = art === "sofort" ? dt < 5 * schritt + 300 : dt > 8 * schritt - 150;
      pruefe(ok && await T(`T.lauf === ${ziel}`), `${art}: Wechsel nach ${dt} ms`);
    }
    await T("T.e.var_wechsel = 'takt'");
    await steht();

    console.log("— Lied-Kette: Play bei der gewählten Variation, außerhalb der Kette");
    await T(`(() => { T.p.kette = [${gef[0]}, ${gef[1]}, ${gef[2]}]; T.p.kette_n = [1, 1, 1]; T.e.lied = true; T.ketteHalt = null; T.p.start_var = null; ketteSenden(); zeichnen(); })()`);
    await T("T.e.var_tippen = 'waehlen'");
    await p.click(`#mitte .plaetze [data-v="${gef[1]}"]`);
    await p.click("#spiel");
    pruefe(await laeuft(gef[1]), "Kette an: Play beginnt bei der gewählten Variation");
    pruefe(await laeuft(gef[2], 8000), "… und die Kette läuft von dort weiter");
    await steht();
    const frei = gef.find((m) => ![gef[0], gef[1], gef[2]].includes(m));
    for (const art of ["einbauen", "neu", "einmal"]) {
      await T(`(() => { T.p.kette = [${gef[0]}, ${gef[1]}, ${gef[2]}]; T.p.kette_n = [1, 1, 1]; T.ketteHalt = null; T.p.start_var = null; ketteSenden(); T.e.var_ausserhalb = '${art}'; T.e.var_tippen = 'sofort'; zeichnen(); })()`);
      await p.click("#spiel");
      await laeuft(gef[0]);
      await p.click(`#mitte .plaetze [data-v="${frei}"]`);           // läuft: außerhalb der Kette antippen
      pruefe(await laeuft(frei, 6000), `${art} (laufend): die angetippte Variation spielt`);
      const k = await T("T.p.kette");
      if (art === "einbauen") {
        pruefe(k.length === 4 && k.indexOf(frei) >= 1, `eingebaut: ${JSON.stringify(k)}`);
        pruefe(await T("/eingebaut/.test(document.getElementById('hinweis').textContent)"), "Hinweis „in Kette eingebaut“");
        await p.screenshot({ path: `${fotos}/variation-eingebaut.png` });
      } else if (art === "neu") pruefe(k[0] === gef[0] && k.includes(frei) && k.every((x, i) => i === 0 || x !== k[i - 1]), `ab hier neu: ${JSON.stringify(k)}`);
      else pruefe(JSON.stringify(k) === JSON.stringify([gef[0], gef[1], gef[2]]), "einmal spielen: Kette bleibt");
      if (art !== "einmal") {
        const nach = k[(k.indexOf(frei) + 1) % k.length];
        pruefe(await laeuft(nach, 9000), `danach geht die Kette weiter (${nach})`);
        await T("zurueck()");
        await warte(200);
        pruefe(await T(`JSON.stringify(T.p.kette) === JSON.stringify([${gef[0]}, ${gef[1]}, ${gef[2]}])`), "↶: alte Kette zurück");
      } else pruefe(await p.waitForFunction(`T.lauf !== ${frei}`, null, { timeout: 9000 }).then(() => true).catch(() => false), "danach weiter mit der Kette");
      await steht();
    }

    console.log("— Start-Variation im Projekt");
    await T(`(() => { T.e.var_tippen = 'waehlen'; T.e.lied = false; ketteSenden(); })()`);
    await p.click(`#mitte .plaetze [data-v="${gef[4]}"]`);
    const gepackt = await T("py('packen', T.p)");
    pruefe(gepackt.start_var === gef[4], "start_var wird mitgespeichert");
    await T(`(() => { const q = py('entpacken', ${JSON.stringify(gepackt)}); T.p = q; allesSenden(); zeichnen(); })()`);
    await warte(300);
    await p.click("#spiel");
    pruefe(await laeuft(gef[4]), "nach dem Laden beginnt Play dort");
    await steht();

    console.log("— Mastering");
    await T("window.__log = []; const alt = window.ton; window.ton = (x) => { window.__log.push(x); return alt(x); }");
    await p.click("#mehr");
    await p.click('#blatt [data-v="menue:master"]');
    await p.screenshot({ path: `${fotos}/mastering-menue.png` });
    await p.click('#blatt [data-a="masterWert"][data-v="club"]');
    let w = await T("(window.__log.filter((x) => x.c === 'master').pop() || {}).w || []");
    pruefe(w.some(([i, v]) => i === 1 && v === -9) && w.some(([i, v]) => i === 0 && v === 1), "Lautheit Club (−9 LUFS) geht an den Kern, Mastering an");
    await p.click('#blatt [data-a="masterAn"]');
    w = await T("(window.__log.filter((x) => x.c === 'master').pop() || {}).w || []");
    pruefe(w.some(([i, v]) => i === 0 && v === 0), "Mastering aus");
    await p.click('#blatt [data-a="masterAn"]');
    await p.click('#blatt [data-a="blattZu"]').catch(() => {});

    console.log("— Regie (Fills, Übergänge, Entwicklung – wie Tekk-Maschine 1.15)");
    await T("(() => { T.p = py('wuerfeln', null, 'Techno', 'Klassisch'); T.p.g.bpm = 200; T.e.lied = true; T.e.fills = 'oft'; T.e.entwicklung = 'stark'; allesSenden(); window.__log = []; })()");
    await warte(500);
    await p.click("#spiel");
    await warte(9000);
    const arten = await T("[...new Set(window.__log.map((x) => x.c))]");
    pruefe(arten.includes("regie_versatz") || arten.includes("zusatz") || arten.includes("regie_klang"), `die Regie schickt Befehle an den Kern (${arten.filter((x) => /regie|zusatz/.test(x)).join(", ")})`);
    pruefe(await T("T.spielt && T.z[40] === 0"), "der Kern läuft dabei sauber weiter");
    pruefe(await T("!(T.p.teile || []).length || /\\d\\/\\d/.test(T.regieText || '')"), `Teil-Anzeige im Kopf: „${await T("T.regieText || ''")}“`);
    await p.screenshot({ path: `${fotos}/regie-teil-anzeige.png` });
    await steht();

    console.log("— Eingriff während des Würfel-Übergangs");
    await T("T.e.im_takt = true; T.e.weich = true; T.e.lied = false");
    await p.click("#spiel");
    await warte(600);
    await T("wuerfeln()");
    await p.waitForFunction("T.wechsel", null, { timeout: 8000 }).catch(() => {});
    pruefe(await T("!!T.wechsel"), "Übergang läuft");
    await T("(() => { T.p.spuren[3].p.vol = 0.31; window.__log = []; ton({ c: 'p', t: 3, k: T.PI.vol, v: 0.31 }); geaendert(); })()");
    await p.waitForFunction("!T.wechsel", null, { timeout: 60000 }).catch(() => {});
    await warte(300);
    const letzte = await T("(() => { const l = window.__log.filter((x) => x.c === 'p' && x.t === 3 && x.k === T.PI.vol); return l.length ? +l[l.length - 1].v : null; })()");
    pruefe(await T("!T.wechsel") && letzte != null && Math.abs(letzte - 0.31) < 1e-4, `nach dem Übergang: die Ton-Maschine hat die geänderte Lautstärke (${letzte})`);
    await steht();
  } catch (e) {
    fehler.push("Abbruch: " + (e && e.stack || e));
    console.log(e);
  }
  await b.close();
  console.log(`\n${geprueft} Prüfungen, ${fehler.length} Fehler`);
  process.exit(fehler.length ? 1 : 0);
})();
