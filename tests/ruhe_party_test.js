#!/usr/bin/env node
/* Ruhebild mit Gans und Party (ruhe.js, gans.js, tiere.js) – im Handy-Format hoch und quer:
 *   ruhe_party_test.js <adresse> <ordner für bildschirmfotos>
 * Prüft: die Gans sitzt sichtbar (mit und ohne Joint, Rauch nur mit), Party nur mit Musik nach der eingestellten Zeit,
 * Rückkehr ohne Musik, „Ruhebild jetzt zeigen“ (genau ein Menüpunkt; mit Musik gleich Party), erste Berührung weckt nur
 * (auch aus der Party), Zeichenzeit, kein Blau, Einstellungen im Menü ☰. */
const pw = (() => { try { return require("playwright"); } catch (e) { return require("/opt/npm-tools/node_modules/playwright"); } })();
const [adresse, fotos] = [process.argv[2] || "http://127.0.0.1:8123/index.html", process.argv[3] || "/tmp/tekk-fotos"];
require("fs").mkdirSync(fotos, { recursive: true });
const fehler = [];
let geprueft = 0;
function pruefe(ok, text) { geprueft++; console.log((ok ? "  ✓ " : "  ✗ ") + text); if (!ok) fehler.push(text); }
const T = (p, a) => p.evaluate(a);
const warte = (p, ms) => p.waitForTimeout(ms);

/* zeichnet n Bilder mit echter Zeit, misst die Zeichenzeit und den Blau-Anteil */
const messen = (p, n) => p.evaluate(async (n) => {
  const c = document.getElementById("ruhe"), g = c.getContext("2d"), rb = tekkRuhe.bild, zeiten = [];
  for (let i = 0; i < n; i++) {
    const t0 = performance.now();
    rb.zeichnen(g, c.width, c.height, performance.now() / 1000, T.z);
    zeiten.push(performance.now() - t0);
    await new Promise((r) => setTimeout(r, 83));
  }
  const d = g.getImageData(0, 0, c.width, c.height).data;
  let blau = 0;
  for (let i = 0; i < d.length; i += 16) if (d[i + 2] > d[i] + 12 && d[i + 2] > d[i + 1] + 12) blau++;
  zeiten.sort((a, b) => a - b);
  return { median: zeiten[zeiten.length >> 1], mittel: zeiten.reduce((a, b) => a + b, 0) / n, max: zeiten[n - 1], blau: blau / (d.length / 16), pf: rb.partyF };
}, n);

/* zählt Federpunkte (die weiße Gans) bzw. eine Tierfarbe in einem Rechteck um einen Skizzen-Punkt */
const farbe = (p, sx, sy, w, h, f, tol) => p.evaluate(([sx, sy, w, h, f, tol]) => {
  const c = document.getElementById("ruhe"), g = c.getContext("2d"), rb = tekkRuhe.bild, [x, y] = rb.P(sx, sy);
  const d = g.getImageData(Math.max(0, x - rb.L(w / 2)), Math.max(0, y - rb.L(h)), Math.max(1, rb.L(w)), Math.max(1, rb.L(h))).data;
  let n = 0;
  for (let i = 0; i < d.length; i += 4) if (Math.abs(d[i] - f[0]) <= tol && Math.abs(d[i + 1] - f[1]) <= tol && Math.abs(d[i + 2] - f[2]) <= tol) n++;
  return n;
}, [sx, sy, w, h, f, tol]);

async function ablauf(p, name) {
  console.log(`— ${name}`);
  const schlafen = (alter) => p.evaluate((alter) => { window.TEKK_RUHE_TEST = true; tekkRuhe.letzteEingabe = performance.now() - alter * 1000; tekkRuhe.pruefen(); return tekkRuhe.an; }, alter);
  const zurueck = () => p.evaluate(() => { while (window.tekkZurueck()); });
  const musik = async (an) => { if (!!(await T(p, "T.spielt")) !== an) await p.click("#spiel"); await warte(p, 700); };
  await zurueck();
  pruefe(await T(p, "(() => { delete T.e.party_musik; delete T.e.gans_joint; return tekkRuhe.partyMusik() && tekkRuhe.joint(); })()"), "Standard: Party sobald Musik läuft, Gans mit Joint");
  // ruhig, Gans mit Joint
  await musik(false);
  pruefe(await schlafen(1000), "Ruhebild erscheint");
  await T(p, "tekkRuhe.bild.t0 = performance.now() / 1000 - (17 * 2 + 9.4)");   // gleich ein Zug am Joint und Kringel
  let m = await messen(p, 40);
  pruefe(m.pf === 0 && !(await T(p, "tekkRuhe.bild.partySoll")), "ohne Musik keine Party (auch nach langer Zeit)");
  const sitzX = await T(p, "Math.min(322, (tekkRuhe.bild.W - tekkRuhe.bild.x0) / tekkRuhe.bild.k - 34)");
  const feder = await farbe(p, sitzX, 196, 40, 70, [246, 241, 230], 14);
  pruefe(feder > 200, `die Gans sitzt sichtbar am Ufer (${feder} Federpunkte)`);
  pruefe(await T(p, "tekkRuhe.bild.rauch.length > 0"), "Joint glimmt, Rauch steigt auf");
  pruefe(m.blau < 0.0005, "ruhig: kein Blau");
  console.log(`  ruhig: ${m.median.toFixed(1)} ms je Bild (Median), Mittel ${m.mittel.toFixed(1)}, höchstens ${m.max.toFixed(1)}`);
  await p.screenshot({ path: `${fotos}/${name}-ruhebild-gans.png` });
  // ohne Joint
  await T(p, "T.e.gans_joint = false, tekkRuhe.pruefen(), tekkRuhe.bild.rauch = []");
  await messen(p, 12);
  pruefe(await T(p, "!tekkRuhe.bild.joint && tekkRuhe.bild.rauch.length === 0"), "„ohne“: kein Joint, kein Rauch");
  await p.screenshot({ path: `${fotos}/${name}-ruhebild-gans-ohne.png` });
  await T(p, "T.e.gans_joint = true");
  // erste Berührung weckt nur
  await p.touchscreen.tap(30, p.viewportSize().height - 30);   // (oben links liegen jetzt Play und Stop)
  await warte(p, 300);
  pruefe(await T(p, "!tekkRuhe.an"), "erste Berührung holt zurück");
  // ab 1.61: Party, sobald Musik läuft
  await musik(true);
  await schlafen(46);
  m = await messen(p, 60);
  pruefe(m.pf === 1, `mit Musik gleich nach dem Einschlafen: Party (${m.pf.toFixed(2)})`);
  pruefe(m.blau < 0.0005, "Party: kein Blau");
  pruefe(m.median < 15, `Party: ${m.median.toFixed(1)} ms je Bild (Median; Mittel ${m.mittel.toFixed(1)}, höchstens ${m.max.toFixed(1)}; Grenze 15 ms)`);
  console.log(`  Party: ${m.median.toFixed(1)} ms je Bild (Median), Mittel ${m.mittel.toFixed(1)}, höchstens ${m.max.toFixed(1)}`);
  pruefe(await farbe(p, 190, 194, 60, 70, [246, 241, 230], 14) > 200, "die Gans tanzt in der Mitte");
  for (const [tier, x, f] of [["fuchs", 100, [228, 112, 40]], ["hase", 136, [198, 166, 128]], ["igel", 246, [224, 192, 150]], ["eichhoernchen", 280, [184, 90, 40]]])
    pruefe(await farbe(p, x, 190, 24, 36, f, 18) > 10, `${tier} tanzt mit`);
  await p.screenshot({ path: `${fotos}/${name}-ruhebild-party.png` });
  // erste Berührung in der Party: weckt nur, Musik läuft weiter
  // (über dem Würfel-Knopf der App – Play/Stop oben links und der Würfel oben rechts sind jetzt Flächen des Ruhebilds)
  const knopf = await p.locator("#wurf").boundingBox(), name1 = await T(p, "T.p.name + '|' + T.p.saat");
  await p.touchscreen.tap(knopf.x + knopf.width / 2, knopf.y + knopf.height / 2);
  await warte(p, 400);
  pruefe(await T(p, "!tekkRuhe.an && T.spielt === true") && name1 === await T(p, "T.p.name + '|' + T.p.saat"), "erste Berührung in der Party weckt nur (würfelt nicht, Start/Stop bleibt)");
  // Musik aus → wird wieder ruhig
  await schlafen(200);
  await messen(p, 40);
  pruefe(await T(p, "tekkRuhe.bild.party()"), "Party wieder da");
  await p.evaluate(() => { T.stopZeit = Date.now(); ton({ c: "play", an: 0 }); });
  await warte(p, 500);
  await T(p, "tekkRuhe.pruefen()");
  m = await messen(p, 45);
  pruefe(m.pf === 0 && (await T(p, "tekkRuhe.an")), "Musik aus → die Szene beruhigt sich, das Ruhebild bleibt");
  await p.touchscreen.tap(30, p.viewportSize().height - 30);   // (oben links liegen jetzt Play und Stop)
  await warte(p, 300);
  // Menü: ein Eintrag „Ruhebild jetzt zeigen“ – mit Musik gleich Party, sonst ruhig
  await zurueck();
  await p.click("#mehr");
  await warte(p, 200);
  pruefe(await p.locator('#blatt [data-a="ruheJetzt"]').count() === 1, "Menü: genau ein „🦆 Ruhebild jetzt zeigen“");
  pruefe(await p.locator('#blatt [data-a="partyMusik"]').count() === 2, "Menü: „Party im Ruhebild“ sobald Musik läuft · nie");
  pruefe(await p.locator('#blatt [data-a="gansJoint"]').count() === 2, "Menü: „Gans: mit Joint · ohne“");
  await p.click('#blatt [data-a="partyMusik"][data-v="0"]');
  pruefe(await T(p, "T.e.party_musik === false && JSON.parse(localStorage.getItem('tekk.e')).party_musik === false && !tekkRuhe.partyMusik()"), "„Party: nie“ wird gespeichert");
  await p.click('#blatt [data-a="partyMusik"][data-v="1"]');
  pruefe(await T(p, "T.e.party_musik === true"), "„sobald Musik läuft“ wird gespeichert");
  await p.click('#blatt [data-a="gansJoint"][data-v="0"]');
  pruefe(await T(p, "T.e.gans_joint === false && !tekkRuhe.joint()"), "„ohne“ wird gespeichert");
  await p.click('#blatt [data-a="gansJoint"][data-v="1"]');
  await p.click('#blatt [data-a="ruheJetzt"]');
  await warte(p, 300);
  pruefe(await T(p, "tekkRuhe.an && !document.getElementById('ruhe').hidden"), "„Ruhebild jetzt zeigen“ ohne Musik: das Ruhebild kommt");
  m = await messen(p, 20);
  pruefe(m.pf === 0, "… ruhig, weil keine Musik läuft");
  await p.touchscreen.tap(30, p.viewportSize().height - 30);   // (oben links liegen jetzt Play und Stop)
  await warte(p, 300);
  await musik(true);
  await zurueck();
  await p.click("#mehr");
  await warte(p, 200);
  await p.click('#blatt [data-a="ruheJetzt"]');
  await warte(p, 300);
  pruefe(await T(p, "tekkRuhe.an && !T.blatt"), "„Ruhebild jetzt zeigen“ mit Musik: das Ruhebild kommt, das Menü ist zu");
  m = await messen(p, 40);
  pruefe(m.pf === 1, "… gleich als Party");
  const vp = p.viewportSize();
  await p.touchscreen.tap(vp.width / 2, vp.height - 40);
  await warte(p, 300);
  pruefe(await T(p, "!tekkRuhe.an && T.spielt === true"), "erste Berührung weckt nur");
  // Würfel, Play, Stop im Ruhebild: wirken, ohne es zu beenden (wie Tekk-Maschine 1.16)
  const mitte = (n) => p.evaluate((n) => { const [x, y, w, h] = tekkRuhe.flaechen()[n]; return [x + w / 2, y + h / 2]; }, n);
  await musik(false);
  pruefe(await schlafen(1000), "Ruhebild (Musik steht)");
  let [x, y] = await mitte("play");
  await p.touchscreen.tap(x, y);
  await p.waitForFunction("T.spielt", null, { timeout: 3000 }).catch(() => {});
  pruefe(await T(p, "tekkRuhe.an && T.spielt"), "Play im Ruhebild startet die Musik, das Ruhebild bleibt");
  const name0 = await T(p, "T.p.name + '|' + T.p.saat");
  [x, y] = await mitte("wuerfel");
  await p.touchscreen.tap(x, y);
  await warte(p, 120);
  await p.touchscreen.tap(x, y);                                // schneller Doppeltipp
  await p.waitForFunction("!wurfLaeuft", null, { timeout: 10000 }).catch(() => {});
  await warte(p, 400);
  pruefe(await T(p, "tekkRuhe.an") && (await T(p, "T.p.name + '|' + T.p.saat")) !== name0, "Würfel im Ruhebild: neuer Track, das Ruhebild bleibt");
  await T(p, "tekkRuhe.pruefen()");
  m = await messen(p, 30);
  pruefe(m.pf > 0.6 && (await T(p, "T.spielt")), `nach dem Würfeln im Ruhebild bleibt die Party (${m.pf.toFixed(2)})`);
  // Sternschnuppe (ab 1.61): eine erzwingen und sehen, dass sie gezeichnet wird und nicht in die Boxen fällt
  const sch = await p.evaluate(async () => {
    const c = document.getElementById("ruhe"), g = c.getContext("2d"), rb = tekkRuhe.bild, n0 = rb.schnuppen;
    rb.schnuppeNaechst = 0; rb.schnuppe = null;
    let tief = -999, gesehen = false;
    for (let i = 0; i < 14; i++) {
      rb.zeichnen(g, c.width, c.height, performance.now() / 1000, T.z);
      if (rb.schnuppe) {
        gesehen = true;
        const [, x, y, dx, dy] = rb.schnuppe;
        const unter = rb.spitzen.filter(([sx]) => sx > Math.min(x, x + dx) - 30 && sx < Math.max(x, x + dx) + 30).map(([, sy]) => sy);
        tief = Math.max(tief, y + dy - Math.min(60, ...unter));
      }
      await new Promise((r) => setTimeout(r, 83));
    }
    return { neu: rb.schnuppen - n0, gesehen, tief };
  });
  pruefe(sch.neu >= 1 && sch.gesehen && sch.tief < 0, `Sternschnuppe fliegt und verglüht über den Boxen (Abstand ${(-sch.tief).toFixed(0)})`);
  pruefe(await T(p, "T.rueck.length") >= 1 && await T(p, "performance.now() - tekkRuhe.wurfZeit > 100"), "Doppeltipp würfelt nicht zweimal");
  await p.screenshot({ path: `${fotos}/${name}-ruhebild-knoepfe.png` });
  [x, y] = await mitte("stop");
  await p.touchscreen.tap(x, y);
  await p.waitForFunction("!T.spielt", null, { timeout: 3000 }).catch(() => {});
  pruefe(await T(p, "tekkRuhe.an && !T.spielt"), "Stop im Ruhebild hält an, das Ruhebild bleibt");
  await p.touchscreen.tap(vp.width / 2, vp.height / 2);
  await warte(p, 300);
  pruefe(await T(p, "!tekkRuhe.an"), "ein Tipp daneben beendet das Ruhebild");
  await schlafen(1000);
  await p.keyboard.press("a");
  await warte(p, 200);
  pruefe(await T(p, "!tekkRuhe.an"), "eine Taste beendet es");
  await musik(false);
  await p.evaluate(() => { T.e.party_musik = true; T.e.gans_joint = true; lagern("tekk.e", T.e); window.TEKK_RUHE_TEST = false; });
}

(async () => {
  const browser = await pw.chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required"] });
  try {
    for (const [name, b, h] of [["hoch", 412, 892], ["quer", 892, 412]]) {
      const c = await browser.newContext({ viewport: { width: b, height: h }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
      const p = await c.newPage();
      p.on("pageerror", (e) => { fehler.push(`[${name}] Fehler: ${e.message}`); console.log("  ✗ Fehler:", e.message); });
      p.on("console", (m) => { if (m.type() === "error" || /Ruhebild:/.test(m.text())) { fehler.push(`[${name}] Konsole: ${m.text().slice(0, 300)}`); console.log("  ✗ Konsole:", m.text().slice(0, 300)); } });
      await p.goto(adresse);
      await p.waitForFunction("window.tekkBereit || window.tekkFehler", null, { timeout: 180000 });
      if (await p.evaluate("window.tekkFehler")) throw new Error("Start: " + (await p.evaluate("window.tekkFehler")));
      await ablauf(p, name);
      await c.close();
    }
  } catch (e) {
    fehler.push("Abbruch: " + (e && e.stack || e));
    console.log(e);
  }
  await browser.close();
  console.log(`\n${geprueft} Prüfungen, ${fehler.length} Fehler`);
  process.exit(fehler.length ? 1 : 0);
})();
