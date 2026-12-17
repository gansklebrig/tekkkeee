#!/usr/bin/env node
/* Schneller Start (ab 1.57): die Oberfläche steht und spielt, bevor der Würfel (Python) geladen ist.
 *   start_test.js <adresse>
 * Der Test hält den Würfel an (window.tekkWuerfelWarten) und prüft die Zeit davor:
 *   1. allererster Start: ein Track aus dem Bau steht sofort da, Play geht, die Seiten gehen – alles ohne Würfel
 *   2. Bedienung vor dem Würfel führt zu keinem Fehler: Gesperrtes ändert nichts, der Tipp auf den Würfel wird gemerkt und danach ausgeführt
 *   3. zweiter Start: der gespeicherte Stand erscheint vor dem Würfel – derselbe Track, dieselben Befehle wie frisch gerechnet
 *   4. der Zufall läuft nach dem Speicherabbild (zwei Starts würfeln Verschiedenes), api.info() stimmt mit start.js überein
 *   5. Update von 1.56 (nur „tekk.aktuell“ im Speicher, kein gemerkter Stand): Lade-Seite mit Fortschritt, der alte Track kommt wieder
 *   6. gemerkter Stand einer anderen Fassung: Bild sofort, Play wartet auf den Würfel und startet dann
 *   7. ohne Abbild und mit kaputtem Abbild startet die App auf dem alten Weg */
const pw = (() => { try { return require("playwright"); } catch (e) { try { return require("/opt/node22/lib/node_modules/playwright"); } catch (f) { return require("/opt/npm-tools/node_modules/playwright"); } } })();
const adresse = process.argv[2] || "http://127.0.0.1:8123/index.html";
const fehler = [];
let geprueft = 0;
function pruefe(ok, text) { geprueft++; if (!ok) { fehler.push(text); console.log("  ✗ " + text); } }
const HALT = () => { window.tekkWuerfelWarten = new Promise((los) => { window.tekkWuerfelLos = los; }); };
const warte = (p, ms) => p.waitForTimeout(ms);

async function kontext(browser, name) {
  const c = await browser.newContext({ viewport: { width: 412, height: 892 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
  c.name = name;
  return c;
}
async function seite(c, halten, pfad, speicher) {
  const p = await c.newPage();
  p.on("console", (m) => { if (m.type() === "error") { fehler.push(`[${c.name}] Konsole: ${m.text().slice(0, 300)}`); console.log("  ✗ Konsole:", m.text().slice(0, 300)); } });
  p.on("pageerror", (e) => { fehler.push(`[${c.name}] Fehler: ${e.message}`); console.log("  ✗ Fehler:", e.message); });
  if (halten) await p.addInitScript(HALT);
  // „speicher“ legt den gemerkten Stand vor dem Start in den Speicher des Geräts – genau den, den dieser Test geprüft hat
  if (speicher) await p.addInitScript((e) => { try { for (const [k, v] of e) { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); } } catch (f) { /* ohne Speicher */ } }, speicher);
  await p.goto(pfad || adresse);
  return p;
}
/* Warten, bis der Ton möglich ist – und wenn nicht, sagen, woran es lag (ab 1.66). Vorher war ein Hänger hier nur ein
   „Timeout 30000ms exceeded“ ohne jeden Hinweis; auf dem Läufer von GitHub trat er auf, auf dem Entwicklungsrechner nie. */
async function warteTon(p, wo, ms) {
  try {
    await p.waitForFunction("tekkStart.marken.ton_moeglich != null", null, { timeout: ms || 30000 });
  } catch (e) {
    let lage = "(nichts zu holen)";
    try {
      // (T, ctx und geladen stehen im Skript-Bereich, nicht am window – darum ohne „window.“ lesen)
      lage = JSON.stringify(await p.evaluate(() => ({
        weg: window.tekkStart && tekkStart.weg, marken: window.tekkStart && tekkStart.marken,
        bau: typeof T === "undefined" ? "kein T" : String(T.bau),
        voll: (() => { try { const s_ = schnellLesen(); return s_ ? { voll: !!s_.voll, bau_gleich: s_.bau === T.bau, nr_gleich: s_.nr === lager("tekk.aktuell.nr", null), befehle: Array.isArray(s_.befehle) } : "kein Stand"; } catch (f) { return "(" + f.message + ")"; } })(),
        stand: (() => { try { const x = JSON.parse(localStorage.getItem("tekk.schnell") || "null"); return x && { bau: x.bau, nr: x.nr, befehle: Array.isArray(x.befehle) && x.befehle.length, stil: x.p && x.p.stil, saat: x.p && x.p.saat, charakter: x.p && x.p.charakter, ueberraschung: x.p && x.p.ueberraschung, laengen: x.p && x.p.muster && x.p.muster.map((m) => m.len).join(",") }; } catch (f) { return "kaputt"; } })(),
        nr_aktuell: localStorage.getItem("tekk.aktuell.nr"), ctx: typeof ctx === "undefined" ? "kein ctx" : ctx.state,
        kern: typeof kernDa === "function" && kernDa(), hinweis: (document.getElementById("hinweis") || {}).textContent,
      })));
    } catch (f) { lage = "(" + f.message + ")"; }
    pruefe(false, `${wo}: der Ton wurde nicht möglich – ${lage}`);
    throw e;
  }
}

async function fertig(p) {
  await p.waitForFunction("window.tekkBereit || window.tekkFehler", null, { timeout: 180000 });
  const f = await p.evaluate("window.tekkFehler");
  if (f) throw new Error("Start: " + f);
}
async function pegel(p, ms) {
  await p.evaluate(() => { window.__sp = 0; window.__alt = window.takt; window.takt = (z) => { window.__sp = Math.max(window.__sp, z[13], z[14]); window.__alt(z); }; });
  await warte(p, ms);
  return p.evaluate(() => { window.takt = window.__alt; return window.__sp; });
}

(async () => {
  const browser = await pw.chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required"] });
  const mitAbbild = async (p) => p.evaluate("!!TEKK_START.abbild");

  // ---------------------------------------------------------------- 1. allererster Start, Würfel angehalten
  console.log("— allererster Start (Würfel angehalten)");
  let c = await kontext(browser, "erst");
  let p = await seite(c, true);
  await warteTon(p, "erster Start");
  pruefe(await p.evaluate("!kernDa() && !window.tekkBereit && tonDa()"), "erster Start: Ton sollte bereit sein, der Würfel noch nicht");
  pruefe(await p.evaluate("tekkStart.weg") === "erster Start", "erster Start: falscher Weg – " + await p.evaluate("tekkStart.weg"));
  pruefe(await p.evaluate("!!T.p && T.p.spuren.length === 8 && !document.getElementById('start')"), "erster Start: kein Track oder die Lade-Seite steht noch");
  pruefe(await p.evaluate("tekkStart.marken.bild <= tekkStart.marken.ton_moeglich && tekkStart.marken.py_import == null"), "erster Start: das Bild kam nicht vor Ton und Würfel");
  pruefe(await p.locator("#mitte .start-haupt").count() === 1 && await p.locator("#kernlade").isVisible(), "erster Start: Start-Seite oder Lade-Streifen fehlt");
  const bildMs = await p.evaluate("tekkStart.marken.bild"), tonMs = await p.evaluate("tekkStart.marken.ton_moeglich");
  console.log(`  Bild nach ${bildMs} ms, Play möglich nach ${tonMs} ms (ungedrosselt)`);

  // ---------------------------------------------------------------- 2. Bedienung vor dem Würfel
  console.log("— Bedienung, bevor der Würfel da ist");
  await p.click("#spiel");
  await warte(p, 400);
  pruefe(await p.evaluate("T.spielt"), "vor dem Würfel: Play startet die Musik nicht");
  pruefe(await pegel(p, 1500) > 0.01, "vor dem Würfel: es ist nichts zu hören");
  const vorher = await p.evaluate("JSON.stringify(T.p)");
  for (const a of ["raster", "klang", "mischer", "live", "radio", "start"]) {
    await p.click(`#leiste [data-v="${a}"]`);
    await warte(p, 60);
    pruefe(await p.evaluate("T.ansicht") === a && await p.locator("#mitte > *").count() > 0, `vor dem Würfel: Seite „${a}“ lässt sich nicht zeigen`);
  }
  await p.click('#leiste [data-v="raster"]');
  const feld = await p.locator("#mitte").boundingBox();
  for (let i = 0; i < 12; i++) await p.mouse.click(feld.x + 20 + (i * 53) % (feld.width - 40), feld.y + 30 + (i * 97) % (feld.height - 60));   // Schritte, Spuren, Knöpfe
  await p.mouse.move(feld.x + 60, feld.y + 200); await p.mouse.down(); await p.mouse.move(feld.x + 260, feld.y + 220, { steps: 5 }); await p.mouse.up();   // wischen
  await p.click('#leiste [data-v="mischer"]');
  await p.mouse.move(feld.x + 40, feld.y + 300); await p.mouse.down(); await p.mouse.move(feld.x + 40, feld.y + 120, { steps: 5 }); await p.mouse.up();    // Fader ziehen
  await p.click('#leiste [data-v="live"]');
  for (let i = 0; i < 8; i++) await p.mouse.click(feld.x + 30 + (i * 71) % (feld.width - 60), feld.y + 40 + (i * 131) % (feld.height - 80));   // Pads, Flächen, Filterfeld
  await p.click("#mehr"); await p.click("#rueck"); await p.click("#tempo"); await p.click("#stil"); await p.click("#lage");
  pruefe(await p.evaluate("document.getElementById('blatt-grund').hidden"), "vor dem Würfel: ein Blatt ging auf (Menü & Co. sollten warten)");
  pruefe(await p.evaluate("JSON.stringify(T.p)") === vorher, "vor dem Würfel: gesperrte Bedienung hat den Track verändert");
  pruefe(await p.evaluate("T.spielt"), "vor dem Würfel: die Musik blieb bei der Bedienung stehen");
  pruefe(/lädt noch/.test(await p.locator("#hinweis").textContent()), "vor dem Würfel: kein Hinweis „lädt noch“");
  await p.click("#wurf");
  pruefe(await p.evaluate("T.wurfWartet === true && document.body.classList.contains('wurf-wartet')"), "vor dem Würfel: der Tipp auf den Würfel wurde nicht gemerkt");
  pruefe(await p.evaluate("JSON.stringify(T.p)") === vorher, "vor dem Würfel: es wurde schon gewürfelt?");
  const saatErst = await p.evaluate("T.p.saat");
  await p.evaluate("window.tekkWuerfelLos()");
  await fertig(p);
  await warte(p, 1500);
  pruefe(await p.evaluate("kernDa() && !document.body.classList.contains('kernfehlt') && !document.getElementById('kernlade')"), "nach dem Würfel: Sperre oder Lade-Streifen sind noch da");
  pruefe(await p.evaluate("T.p.saat") !== saatErst, "nach dem Würfel: der gemerkte Wurf wurde nicht ausgeführt");
  pruefe(await p.evaluate("T.spielt") && await pegel(p, 1500) > 0.01, "nach dem Würfel: die Musik läuft nicht weiter");
  if (await mitAbbild(p)) pruefe(await p.evaluate("tekkStart.wuerfel") === "Abbild", "der Würfel kam nicht aus dem Speicherabbild: " + await p.evaluate("tekkStart.wuerfel"));
  else console.log("  (dieser Bau hat kein Speicherabbild – der Würfel startet neu)");
  pruefe(await p.evaluate("JSON.stringify(py('info')) === JSON.stringify(TEKK_START.info)"), "api.info() im Handy weicht von start.js ab");
  await p.click("#mehr");
  pruefe(/Start: Bild \d/.test(await p.locator("#blatt .startzeit").textContent()), "Menü: die Zeile „Start: …“ fehlt");
  await p.evaluate("blattZu()");
  await p.click("#spiel");                                                  // Stop
  await warte(p, 3000);                                                     // (ein weicher Übergang darf ausklingen)
  await p.evaluate("wechselAbbrechen(); sichern(true)");
  // Der Stand für den schnellen Start gilt nur, wenn seine Nummer noch zu „tekk.aktuell.nr“ passt. Ein selbsttätiges Sichern
  // (es läuft Musik) kann die Nummer danach weiterdrehen, während der Schnell-Stand erst nach seiner Wartezeit nachzieht –
  // dann startet die App beim nächsten Mal auf dem Weg „gemerkter Stand, andere Fassung“ und wartet auf den Würfel. Das ist
  // richtig so; der Test darf sich aber nicht in dieses Rennen setzen, sondern wartet, bis beide Nummern wieder gleich sind.
  for (let i = 0; i < 25; i++) {
    if (await p.evaluate("(() => { const s = schnellLesen(); return !!(s && s.voll); })()")) break;
    await warte(p, 200);
    await p.evaluate("sichern(true)");
  }
  pruefe(await p.evaluate("(() => { const s = schnellLesen(); return !!(s && s.voll); })()"),
         "der gemerkte Stand gilt nicht als vollständig – " + await p.evaluate("(() => { const s = schnellLesen(); return JSON.stringify(s ? { bau: s.bau, T_bau: T.bau, nr: s.nr, nr_aktuell: lager('tekk.aktuell.nr', null), befehle: Array.isArray(s.befehle) } : 'kein Stand'); })()"));
  const gemerkt = await p.evaluate("({ saat: T.p.saat, name: T.p.name, p: JSON.stringify(T.p), schnell: !!localStorage.getItem('tekk.schnell'), nr: lager('tekk.schnell', {}).nr === lager('tekk.aktuell.nr', 0) })");
  pruefe(gemerkt.schnell && gemerkt.nr, "der Stand für den schnellen Start wurde nicht gemerkt");
  const gepackt = await p.evaluate("localStorage.getItem('tekk.aktuell')"), einst = await p.evaluate("localStorage.getItem('tekk.e')");
  /* Genau diesen geprüften Stand bekommt der zweite Start zu sehen. Beim Schließen sichert die App über „pagehide“ noch einmal
     (richtig so: die App wird beendet). Auf dem Läufer von GitHub kann dieses letzte Sichern mitten im Schreiben abbrechen –
     dann trägt „tekk.schnell“ noch die alte Nummer, „tekk.aktuell.nr“ schon die neue, und die App startet beim nächsten Mal
     auf dem Weg „gemerkter Stand, andere Fassung“: Bild sofort, Ton erst mit dem Würfel. Das ist das richtige Verhalten und
     hat einen eigenen Schritt (6.); Schritt 3. soll den vollständigen Stand prüfen und darf sich nicht in dieses Rennen setzen. */
  const stand3 = await p.evaluate("['tekk.schnell', 'tekk.aktuell', 'tekk.aktuell.nr', 'tekk.e'].map((k) => [k, localStorage.getItem(k)])");
  await p.close();
  try {
    const o = ((await c.storageState()).origins || []).find((x) => x.localStorage) || { localStorage: [] };
    const nach = new Map(o.localStorage.map((x) => [x.name, x.value]));
    const anders = stand3.filter(([k, v]) => (nach.get(k) || null) !== v).map(([k]) => k);
    if (anders.length) console.log("  (beim Schließen hat die App noch einmal gesichert: " + anders.join(", ") + " – der Test nimmt den geprüften Stand)");
  } catch (e) { /* storageState kann der Browser verweigern – dann einfach zurückschreiben */ }

  // ---------------------------------------------------------------- 3. zweiter Start: der gespeicherte Stand vor dem Würfel
  console.log("— zweiter Start (Würfel angehalten)");
  p = await seite(c, true, null, stand3);
  await warteTon(p, "zweiter Start");
  pruefe(await p.evaluate("tekkStart.weg") === "gemerkter Stand", "zweiter Start: falscher Weg – " + await p.evaluate("tekkStart.weg"));
  pruefe(await p.evaluate("!kernDa() && tekkStart.marken.py_import == null"), "zweiter Start: der Würfel war schon da?");
  pruefe(await p.evaluate("JSON.stringify(T.p)") === gemerkt.p, "zweiter Start: es erscheint nicht der gespeicherte Track");
  pruefe(await p.evaluate("!document.getElementById('start') && document.querySelector('#lage small').textContent.length > 3"), "zweiter Start: das Bild steht nicht");
  pruefe(await p.evaluate("tekkStart.sofort === true && !window.gansWerk"), "zweiter Start: die Lade-Seite mit der Gans lief trotzdem an");
  console.log(`  Bild nach ${await p.evaluate("tekkStart.marken.bild")} ms, Play möglich nach ${await p.evaluate("tekkStart.marken.ton_moeglich")} ms (ungedrosselt)`);
  await p.click("#spiel");
  await warte(p, 300);
  pruefe(await p.evaluate("T.spielt") && await pegel(p, 1500) > 0.01, "zweiter Start: Play vor dem Würfel bleibt stumm");
  await p.click('#leiste [data-v="live"]');
  pruefe(await p.locator("#mitte [data-pad]").count() > 0, "zweiter Start: die Pads fehlen vor dem Würfel (gemerkte Belegung)");
  await p.evaluate("window.tekkWuerfelLos()");
  await fertig(p);
  pruefe(await p.evaluate("T.p.saat") === gemerkt.saat && await p.evaluate("T.spielt"), "zweiter Start: nach dem Würfel ist der Track ein anderer oder die Musik steht");
  pruefe(await p.evaluate("JSON.stringify(py('befehle', T.p)) === JSON.stringify(lager('tekk.schnell', {}).befehle)"), "zweiter Start: die gemerkten Befehle sind nicht die des Tracks");
  pruefe(await p.evaluate("JSON.stringify(py('entpacken', lager('tekk.aktuell', null)).muster) === JSON.stringify(T.p.muster)"), "zweiter Start: gemerkter und gespeicherter Track sind verschieden");
  await warte(p, 2500);                                                     // die Regie arbeitet jetzt mit – ohne Fehler
  await p.click("#spiel");
  const saatA = await p.evaluate("py('wuerfeln', null, 'Tekk', 'Gemischt').saat");
  await c.close();

  // ---------------------------------------------------------------- 4. der Zufall läuft: ein frischer Start würfelt anders
  console.log("— Zufall nach dem Abbild");
  c = await kontext(browser, "zufall");
  p = await seite(c, false);
  await fertig(p);
  const saatB = await p.evaluate("py('wuerfeln', null, 'Tekk', 'Gemischt').saat");
  pruefe(saatA !== saatB, `zwei Starts würfeln dasselbe (Saat ${saatA}) – der Zufall steht im Abbild still`);
  await p.waitForFunction("tekkStart.marken.klaenge_alle != null", null, { timeout: 60000 });
  pruefe(await p.evaluate("T.klaenge.werk.every((_, i) => geladen.has(i))"), "die Werk-Klänge wurden nicht nachgeladen");
  await c.close();

  // ---------------------------------------------------------------- 5. Update von 1.56: nur der alte Speicher, kein gemerkter Stand
  console.log("— Update von 1.56 (alter Speicher ohne gemerkten Stand)");
  c = await kontext(browser, "update");
  await c.addInitScript(([a, e]) => { if (!localStorage.getItem("test.einmal")) { localStorage.clear(); localStorage.setItem("test.einmal", "1"); localStorage.setItem("tekk.aktuell", a); localStorage.setItem("tekk.e", e); } }, [gepackt, einst]);
  p = await seite(c, true);
  await warte(p, 1200);
  pruefe(await p.evaluate("!T.p && !!document.getElementById('start') && getComputedStyle(document.getElementById('start')).display !== 'none'"), "Update: die Lade-Seite fehlt");
  pruefe(await p.evaluate("tekkStart.sofort === false"), "Update: der schnelle Weg ohne gemerkten Stand?");
  await p.evaluate("window.tekkWuerfelLos()");
  await p.waitForFunction("tekkStart.marken.py_wasm != null || tekkStart.marken.pyodide != null", null, { timeout: 60000 });
  pruefe(parseFloat(await p.evaluate("document.getElementById('start-stand') ? document.getElementById('start-stand').style.width || '0' : '100'")) > 0 || await p.evaluate("!!window.gansWerk || !document.getElementById('start')"), "Update: die Lade-Seite zeigt keinen Fortschritt");
  await fertig(p);
  pruefe(await p.evaluate("T.p.saat") === gemerkt.saat && await p.evaluate("T.p.name") === gemerkt.name, "Update: der gespeicherte Track kam nicht wieder");
  pruefe(await p.evaluate("!document.getElementById('start')"), "Update: die Lade-Seite steht noch");
  await p.click("#spiel"); await warte(p, 300);
  pruefe(await p.evaluate("T.spielt") && await pegel(p, 1200) > 0.01, "Update: der Track spielt nicht");
  await p.click("#spiel");
  await warte(p, 2200);                                                     // (der Stand für den schnellen Start wird gleich nach dem Start gemerkt)
  pruefe(await p.evaluate("lager('tekk.schnell', {}).bau === T.bau"), "Update: nach dem ersten Start ist kein Stand für den schnellen Start gemerkt");

  // ---------------------------------------------------------------- 6. gemerkter Stand einer anderen Fassung
  console.log("— gemerkter Stand einer anderen Fassung");
  await p.evaluate("(() => { sichern(true); sichern = () => {}; schnellSichern = () => {}; const s = lager('tekk.schnell', null); s.bau = 'alt-1'; lagern('tekk.schnell', s); })()");
  await p.close();
  p = await seite(c, true);
  await p.waitForFunction("tekkStart.marken.bild != null", null, { timeout: 30000 });
  pruefe(await p.evaluate("tekkStart.weg") === "gemerkter Stand, andere Fassung", "andere Fassung: falscher Weg – " + await p.evaluate("tekkStart.weg"));
  pruefe(await p.evaluate("!!T.p && !tonDa() && !kernDa() && !document.getElementById('start')"), "andere Fassung: das Bild sollte stehen, Ton und Würfel noch nicht");
  await p.click("#spiel");
  pruefe(await p.evaluate("!T.spielt && T.spielWartet === true && document.getElementById('spiel').classList.contains('wartet')"), "andere Fassung: Play wurde nicht gemerkt");
  await p.evaluate("window.tekkWuerfelLos()");
  await fertig(p);
  await warte(p, 500);
  pruefe(await p.evaluate("T.spielt && T.p.saat") === gemerkt.saat && await pegel(p, 1200) > 0.01, "andere Fassung: das gemerkte Play startete nicht (oder ein anderer Track)");
  await c.close();

  // ---------------------------------------------------------------- 7. ohne Abbild / kaputtes Abbild: der alte Weg
  console.log("— ohne Speicherabbild und mit kaputtem Abbild");
  c = await kontext(browser, "ohne");
  p = await seite(c, false, adresse + "?ohneabbild");
  await fertig(p);
  pruefe(await p.evaluate("tekkStart.wuerfel") === "neu gestartet" && await p.evaluate("py('wuerfeln', null, 'Dub', 'Gemischt').spuren.length") === 8, "ohne Abbild: der Würfel startet nicht auf dem alten Weg");
  await c.close();
  c = await kontext(browser, "kaputt");
  p = await c.newPage();
  const meldungen = [];
  p.on("pageerror", (e) => meldungen.push(e.message));
  await p.route("**/py/abbild.bin", (r) => r.fulfill({ contentType: "application/octet-stream", body: Buffer.from("das ist kein Abbild") }));
  await p.goto(adresse);
  await fertig(p);
  pruefe(/^neu gestartet/.test(await p.evaluate("tekkStart.wuerfel")) && meldungen.length === 0, "kaputtes Abbild: die App fängt es nicht ab – " + await p.evaluate("tekkStart.wuerfel") + " " + meldungen.join(" | "));
  pruefe(await p.evaluate("py('wuerfeln', null, 'Tekk', 'Gemischt').spuren.length") === 8, "kaputtes Abbild: der Würfel würfelt nicht");
  await c.close();

  await browser.close();
  console.log(fehler.length ? `\n${fehler.length} Fehler bei ${geprueft} Prüfungen` : `\n✓ Schneller Start: ${geprueft} Prüfungen in Ordnung`);
  process.exit(fehler.length ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
