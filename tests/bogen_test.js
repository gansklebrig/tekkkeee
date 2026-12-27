#!/usr/bin/env node
/* Melodie-Bögen und zweite Stimme (ab 1.58, wie Tekk-Maschine 1.44) – im Handy-Format mit echtem Ton-Faden:
 *   bogen_test.js <adresse> [ordner für bildschirmfotos]
 * 1. Ein neuer Wurf spielt „Bögen“ mit zweiter Stimme „im Drop“; Bogen und zweite Stimme stehen im Track.
 * 2. Track-Blatt (auf den Namen oben tippen): Knöpfe „Kurz (4 Takte) · Bögen“ und „aus · im Drop · durchgehend“, groß genug
 *    für den Finger; darunter steht Form und Art.
 * 3. Am laufenden Track: die Ton-Maschine wechselt am Phrasenende (sie meldet die Stelle im Bogen) und spielt durch.
 * 4. ☰ → „Melodie: Bögen und zweite Stimme“ hat dieselben Knöpfe; die Wahl gilt für den nächsten Wurf.
 * 5. Ein älterer Track (ohne die Angaben) spielt „Kurz“ ohne zweite Stimme; Umschalten rüstet nach. Zurück holt den Stand davor. */
const pw = (() => { try { return require("playwright"); } catch (e) { return require("/opt/npm-tools/node_modules/playwright"); } })();
const adresse = process.argv[2] || "http://127.0.0.1:8123/index.html", fotos = process.argv[3] || "/tmp/tekk-fotos";
require("fs").mkdirSync(fotos, { recursive: true });
const fehler = [];
function pruefe(ok, text) { console.log((ok ? "  ✓ " : "  ✗ ") + text); if (!ok) fehler.push(text); }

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
    const bis = async (ausdruck, ms) => { try { await p.waitForFunction(ausdruck, null, { timeout: ms || 6000 }); return true; } catch (e) { return false; } };
    const chip = (k, v) => `#blatt [data-a="spielweise"][data-k="${k}"][data-v="${v}"]`;

    console.log("— Neuer Wurf");
    pruefe(await T("T.p.spielmethode === 'bogen' && T.p.zweitstimme === 'drop'"), "der erste Track spielt „Bögen“ mit zweiter Stimme „im Drop“");
    pruefe(await T("!!(T.p.bogen && Object.keys(T.p.bogen.muster).length && T.p.zweit && T.p.zweit.art && Object.keys(T.p.zweit.kurz).length)"), "Bogen und zweite Stimme stehen im Track");

    console.log("— Extra-Spuren (Kern 1.101)");
    pruefe(await T("T.p.extras === 'voll' && T.p.extra && T.p.extra.spuren.length === 4 && T.p.extra.plan.length === T.p.teile.length"), "der neue Track hat vier Extra-Spuren und einen Plan für jeden Liedteil");
    pruefe(await T("!!(T.p.textur && T.p.textur.vol > 0 && T.p.bassbogen)"), "Bass-Bogen und Textur-Schicht sind dabei (bis App 1.79 fehlten sie am Handy)");
    pruefe(await T("extraPlaetze().length >= 4 && extraPlaetze().every((s) => s >= T.klaenge.frei_ab)"), "ihre Klänge stehen im Vorrat");
    await p.click("#lage");
    await p.waitForSelector('#blatt [data-a="extraSpur"][data-v="an"]');
    pruefe(await p.locator('#blatt [data-a="extraSpur"][data-v="an"]').count() === 4, "auf dem Track-Blatt steht jede mit ihrem Instrument");
    await p.click('#blatt [data-a="extraSpur"][data-v="an"][data-i="0"]');
    pruefe(await T("T.p.extra.spuren[0].an === 0"), "antippen schaltet sie aus");
    const klangAlt = await T("T.p.extra.spuren[1].klang");
    await p.click('#blatt [data-a="extraSpur"][data-v="raus"][data-i="1"]');
    pruefe(await T("T.p.extra.spuren[1].klang") !== klangAlt, "„raus“ gibt sofort ein anderes Instrument");
    await p.click(chip("extras", "aus"));
    pruefe(await T("T.p.extras === 'aus' && T.e.extra_spuren === 'aus' && extraPlaetze().length === 0"), "„aus“ gilt für diesen Track und die nächsten");
    await p.click(chip("extras", "voll"));
    await p.click('#blatt [data-a="regieEinst"][data-k="effekte"][data-v="oft"]');
    pruefe(await T("T.e.effekte === 'oft' && Array.isArray(T.p.effekte) && T.p.effekte.length === T.p.teile.length") && await p.isVisible("#effekte-text"), "Effekte: Häufigkeit wählbar, der Plan steht darunter");
    if (fotos) await p.screenshot({ path: fotos + "/extra-spuren.png" });
    await p.evaluate(() => { const z = document.querySelector('#blatt [data-a="blattZu"]'); if (z) z.click(); });
    await warte(400);

    console.log("— Track-Blatt");
    await p.click("#lage");
    await p.waitForSelector(chip("methode", "kurz"));
    pruefe(await p.isVisible(chip("methode", "bogen")) && await p.isVisible(chip("zweit", "aus")) && await p.isVisible(chip("zweit", "drop")) && await p.isVisible(chip("zweit", "immer")),
      "Knöpfe: Kurz (4 Takte) · Bögen und aus · im Drop · durchgehend");
    const hoehe = await p.evaluate((s) => Math.min(...[...document.querySelectorAll(s)].map((e) => e.getBoundingClientRect().height)), '#blatt [data-a="spielweise"]');
    pruefe(hoehe >= 40, `groß genug für den Finger (${Math.round(hoehe)} px hoch)`);
    /* ab Kern 1.64 steht der Schnitt dabei: „Bögen · Welle (16 Takte, 5+3+4+4: hinkender Vordersatz)“ – bei geradem Schnitt
       ebenso, nur mit „gerade“. Ein Bogen ohne Schnitt-Angabe (ältere Projekte) zeigt weiter nur die Länge. */
    pruefe(/Bögen · .+ \((4|8|16) Takte(, [2-6](\+[2-6])+: .+)?\)/.test(await p.textContent("#bogen-text")) && /im Drop · \S+/.test(await p.textContent("#zweit-text")),
      `darunter Form und Art: „${await p.textContent("#bogen-text")}“ · „${await p.textContent("#zweit-text")}“`);
    /* „takte“ ist der Wunsch des Stils (die Obergrenze), „takte_haupt“ (ab Kern 1.97) die Länge, die der Bogen des Hauptteils
   wirklich bekommen hat – der Schnitt gehört zu dieser. */
    pruefe(await T("!T.p.bogen.schnitt || (T.p.bogen.schnitt.reduce((a, b) => a + b, 0) === (T.p.bogen.takte_haupt || T.p.bogen.takte || 8) && T.p.bogen.schnitt.every((t) => t >= 2 && t <= 6))"),
      "der Schnitt ergibt zusammen die Bogenlänge, jede Phrase zwei bis sechs Takte");
    pruefe(await T("!T.p.charakter || /Groove: \\S/.test(document.querySelector('#blatt').textContent)"),
      "die Wurfkarte nennt die Groove-Handschrift des Charakters");
    await p.screenshot({ path: fotos + "/bogen-trackblatt.png" });
    await p.click(chip("methode", "kurz"));
    pruefe(await bis("T.p.spielmethode === 'kurz' && T.e.melodie_boegen === 'kurz' && /Kurz \\(4 Takte\\)/.test(document.querySelector('#bogen-text').textContent)"), "antippen: Kurz (4 Takte) – im Track und als Einstellung");
    await p.click(chip("zweit", "immer"));
    pruefe(await T("T.p.zweitstimme === 'immer' && T.e.zweite_stimme === 'immer'"), "zweite Stimme: durchgehend");
    await p.click(chip("zweit", "aus"));
    pruefe(await bis("T.p.zweitstimme === 'aus' && document.querySelector('#zweit-text').textContent.trim() === 'aus'"), "… und aus – zwei Tipps, kein Menü");
    await p.click(chip("methode", "bogen"));
    await p.click(chip("zweit", "drop"));
    await p.click('#blatt [data-a="blattZu"]');

    console.log("— Am laufenden Track");
    await T(`(() => { T.p.g.bpm = 300; T.e.lied = false; T.p.akt = 2; allesSenden(); })()`);
    await warte(500);
    await T("ton({ c: 'muster', m: 2 })");
    await p.click("#spiel");
    pruefe(await bis("T.spielt && T.lauf === 2 && T.z && T.z[51] >= 1", 8000), "der volle Teil spielt seinen Bogen (die Ton-Maschine meldet die Stelle)");
    await p.click("#lage");
    await p.waitForSelector(chip("methode", "kurz"));
    await p.click(chip("methode", "kurz"));
    pruefe(await bis("T.spielt && T.z[51] === 0", 8000), "„Kurz“ gilt nach spätestens vier Takten – es spielt durch");
    await p.click(chip("methode", "bogen"));
    pruefe(await bis("T.spielt && T.z[51] >= 1", 8000), "… und zurück auf „Bögen“ ebenso (Direktvergleich)");
    await p.click(chip("zweit", "immer"));
    await warte(1500);
    pruefe(await T("T.spielt && T.p.zweitstimme === 'immer'"), "zweite Stimme durchgehend: es spielt weiter");
    await p.click('#blatt [data-a="blattZu"]');
    await p.click("#spiel");
    await bis("!T.spielt", 3000);

    console.log("— ☰ und nächster Wurf");
    await p.click("#mehr");
    const klappe = '#blatt [data-a="klapp"][data-v="menue:melodie"]';
    await p.waitForSelector(klappe);
    pruefe(/Melodie: Bögen und zweite Stimme/.test(await p.textContent(klappe)), "☰ hat den Bereich „Melodie: Bögen und zweite Stimme“ (zeigt den Stand: " + (await p.textContent(klappe + " small")) + ")");
    if (!(await p.isVisible(chip("methode", "kurz")))) await p.click(klappe);
    pruefe(await p.isVisible(chip("methode", "kurz")) && await p.isVisible(chip("zweit", "aus")), "… mit denselben Knöpfen");
    await T(`(() => { T.e.melodie_boegen = 'kurz'; T.e.zweite_stimme = 'aus'; })()`);
    await p.click('#blatt [data-a="blattZu"]');
    await T("wuerfeln()");
    await bis("T.p.spielmethode === 'kurz'", 8000);
    pruefe(await T("T.p.spielmethode === 'kurz' && T.p.zweitstimme === 'aus' && Object.keys(T.p.bogen.muster).length > 0"), "die Wahl gilt für den nächsten Wurf (Kurz, aus) – der Bogen liegt trotzdem bereit");

    console.log("— Älterer Track, Zurück");
    await T(`(() => { for (const k of ['spielmethode', 'zweitstimme', 'bogen', 'zweit']) delete T.p[k]; T.p = py('entpacken', py('packen', T.p)); allesSenden(); })()`);
    await warte(400);
    pruefe(await T("spielmethode() === 'kurz' && zweitstimme() === 'aus' && !T.p.bogen"), "ohne die Angaben: Kurz, zweite Stimme aus");
    await p.click("#lage");
    await p.waitForSelector(chip("methode", "bogen"));
    await p.click(chip("methode", "bogen"));
    pruefe(await T("T.p.spielmethode === 'bogen' && Object.keys(T.p.bogen.muster).length > 0 && !!T.p.zweit.art"), "Umschalten rüstet Bogen und zweite Stimme nach");
    await p.click('#blatt [data-a="blattZu"]');
    pruefe(await T("zurueck() && spielmethode() === 'kurz'"), "Zurück holt den Stand davor");
    await p.screenshot({ path: fotos + "/bogen-ende.png" });
  } finally { await b.close(); }
  console.log(fehler.length ? `\n${fehler.length} Fehler` : "\nAlles in Ordnung.");
  process.exit(fehler.length ? 1 : 0);
})();
