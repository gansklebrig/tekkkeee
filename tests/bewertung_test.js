#!/usr/bin/env node
/* Bewertungen (ab 1.53, wie Tekk-Maschine 1.31) – Pad-Sätze und der Track auf der Wurfkarte.
 *   bewertung_test.js <adresse> [ordner für bildschirmfotos]
 * 1. Pad: kurzer Tipp spielt sofort (kein Blatt); 2 s halten öffnet das Blatt mit Daumen hoch / Favorit / Daumen runter;
 *    „Fertig“ schließt ohne Bewertung.
 * 2. Favorit füllt die Bank „♥ Favoriten“ von selbst (vorn, eigener Reiter; ab neun eine zweite); nochmal = kein Favorit mehr.
 *    Daumen runter blendet aus (☰ → „Ausgeblendete Pads wieder zeigen“ holt zurück) und nimmt aus den Favoriten.
 * 3. Wurfkarte: Instrumente/Klang · Melodie · Struktur/Aufbau – ein Tipp je Zeile; gemerkt je Stil mit Lead-Art, Motiv/Zitat,
 *    Liedform, Mastering-Profil und Saat (Tagebuch); nochmal antippen nimmt zurück.
 * 4. Würfel: eine mehrfach schlecht bewertete Lead-Art kommt in ihrem Stil seltener; Schalter „Bewertungen beeinflussen den Würfel“.
 * 5. Der Bewertungs-Bericht enthält Track-Bewertungen und Favoriten; nach dem Neuladen der Seite ist alles noch da.
 * 6. Zufall: Blätter und Knöpfe durcheinander – kein Fehler. */
const pw = (() => { try { return require("playwright"); } catch (e) { return require("/opt/npm-tools/node_modules/playwright"); } })();
const adresse = process.argv[2] || "http://127.0.0.1:8123/index.html";
const fotos = process.argv[3] || "/tmp/tekk-fotos";
require("fs").mkdirSync(fotos, { recursive: true });
const fehler = [];
let geprueft = 0;
function pruefe(ok, text) { geprueft++; if (!ok) { fehler.push(text); console.log("  ✗ " + text); } }
const T = (p, a, arg) => p.evaluate(a, arg);
const warte = (p, ms) => p.waitForTimeout(ms);
async function tipp(p, sel) { await p.click(sel); await warte(p, 30); }

async function bereit(p) {
  await p.waitForFunction("window.tekkBereit || window.tekkFehler", null, { timeout: 180000 });
  const f = await p.evaluate("window.tekkFehler");
  if (f) throw new Error("Start: " + f);
}

(async () => {
  const b = await pw.chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required"] });
  const c = await b.newContext({ viewport: { width: 400, height: 860 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
  const p = await c.newPage();
  p.on("pageerror", (e) => { fehler.push("Fehler: " + e.message); console.log("  ✗ Fehler:", e.message); });
  p.on("console", (m) => { if (m.type() === "error" && !/api\.github\.com|Failed to load resource/.test(m.text())) { fehler.push("Konsole: " + m.text().slice(0, 200)); console.log("  ✗ Konsole:", m.text().slice(0, 200)); } });
  const hochgeladen = [];
  await p.route("**/api.github.com/**", async (r) => {
    try { hochgeladen.push(Buffer.from(JSON.parse(r.request().postData() || "{}").content || "", "base64").toString("utf-8")); } catch (e) { hochgeladen.push(""); }
    await r.fulfill({ status: 201, contentType: "application/json", body: "{}" });
  });
  await p.goto(adresse);
  await bereit(p);

  console.log("1. Pad: kurzer Tipp spielt, Halten öffnet das Blatt");
  await p.evaluate(() => { T.e.pad_bank = "Stimmen"; });
  await tipp(p, '#leiste [data-v="live"]');
  pruefe((await p.$$("#mitte .padfeld .pk")).length === 8, "Spielen-Seite: keine acht Pads");
  await p.evaluate(() => { window.__pads = []; window.__ton = window.ton; window.ton = (x) => { if (x.c === "pad") window.__pads.push(x); return window.__ton(x); }; });
  await p.dispatchEvent("#mitte .padfeld .pk >> nth=0", "pointerdown", { pointerId: 9, isPrimary: true });
  await p.waitForFunction("window.__pads.length > 0", null, { timeout: 4000 }).catch(() => {});
  await p.dispatchEvent("#mitte", "pointerup", { pointerId: 9, isPrimary: true });
  await warte(p, 2300);
  pruefe(await T(p, "window.__pads.length === 1 && T.blatt !== 'padbew'"), "kurzer Tipp: das Pad spielt nicht sofort – oder das Bewertungsblatt geht auf");
  const k1 = await T(p, "padBelegung()[0].kennung");
  await p.dispatchEvent("#mitte .padfeld .pk >> nth=0", "pointerdown", { pointerId: 10, isPrimary: true });
  await warte(p, 1000);
  pruefe(await T(p, "T.blatt !== 'padbew' && window.__pads.length === 2"), "nach 1 s darf das Blatt noch nicht offen sein (und das Pad spielt gleich beim Drücken)");
  await p.waitForFunction("T.blatt === 'padbew'", null, { timeout: 4000 }).catch(() => {});
  pruefe(await T(p, "T.blatt === 'padbew'"), "Pad 2 s halten öffnet das Bewertungsblatt nicht");
  await p.dispatchEvent("#blatt", "pointerup", { pointerId: 10, isPrimary: true });
  const knoepfe = await T(p, "[...document.querySelectorAll('#blatt [data-a=\"padBewerten\"]')].map((x) => x.dataset.v + ':' + x.textContent.trim())");
  pruefe(knoepfe.length === 4 && /^plus:.*Daumen hoch/.test(knoepfe[0]) && /^fav:.*Favorit/.test(knoepfe[1]) && /^weg:.*Daumen runter/.test(knoepfe[2]),
    "das Blatt zeigt nicht Daumen hoch / Favorit / Daumen runter: " + JSON.stringify(knoepfe));
  await p.screenshot({ path: `${fotos}/bewertung-01-blatt.png` });
  await tipp(p, '#blatt [data-a="blattZu"]');
  pruefe(await T(p, `!T.blatt && !(padBew().pads[${JSON.stringify(k1)}] || {}).fav && !(padBew().pads[${JSON.stringify(k1)}] || {}).plus`), "„Fertig“ schließt das Blatt nicht ohne Bewertung");
  await p.evaluate(() => padBewertBlatt(2));
  const k3 = await T(p, "padBelegung()[2].kennung");
  await tipp(p, '#blatt [data-a="padBewerten"][data-v="plus"]');
  pruefe(await T(p, `!T.blatt && padBew().pads[${JSON.stringify(k3)}].plus === 1`), "Daumen hoch wird nicht gemerkt (oder das Blatt bleibt offen)");

  console.log("2. Favoriten-Bank · Daumen runter blendet aus");
  pruefe(await T(p, "!padBaenke().some((x) => favSeite(x) != null)"), "ohne Favoriten darf es keine Favoriten-Bank geben");
  await p.evaluate(() => padBewertBlatt(0));
  await tipp(p, '#blatt [data-a="padBewerten"][data-v="fav"]');
  pruefe(await T(p, `!T.blatt && padBew().pads[${JSON.stringify(k1)}].fav === true && padBaenke()[0] === FAVORITEN && padKategorien()[0][0] === FAVORITEN`),
    "Favorit: die Bank „♥ Favoriten“ fehlt (vorn, eigener Reiter)");
  await p.evaluate(() => { T.e.pad_bank = FAVORITEN; zeichnen(); });
  pruefe(await T(p, `padBelegung()[0].kennung === ${JSON.stringify(k1)} && padBelegung().slice(1).every((x) => !x.kennung)`), "die Favoriten-Bank enthält nicht genau den Favoriten");
  await p.evaluate(() => { window.__pads = []; });
  await p.dispatchEvent("#mitte .padfeld .pk >> nth=0", "pointerdown", { pointerId: 14, isPrimary: true });
  await p.waitForFunction("window.__pads.length > 0", null, { timeout: 4000 }).catch(() => {});
  await p.dispatchEvent("#mitte", "pointerup", { pointerId: 14, isPrimary: true });
  pruefe(await T(p, "window.__pads.length === 1 && window.__pads[0].slot === padBelegung()[0].slot"), "der Favorit spielt nicht von der Favoriten-Bank");
  await p.screenshot({ path: `${fotos}/bewertung-02-favoriten.png` });
  await p.evaluate(() => {                                 // neun weitere Favoriten aus zwei Bänken
    T.e.pad_bank = "Stimmen";
    for (let i = 1; i < 8; i++) { padBewertBlatt(i); A.padBewerten({ dataset: { v: "fav" } }); }
    T.e.pad_bank = T.padBaenke[1];
    for (let i = 0; i < 2; i++) { padBewertBlatt(i); A.padBewerten({ dataset: { v: "fav" } }); }
  });
  pruefe(await T(p, "padFavoriten().length === 10 && favBaenke().join('|') === FAVORITEN + '|' + FAVORITEN + ' 2'"), "zehn Favoriten ergeben nicht zwei Bänke: " + JSON.stringify(await T(p, "favBaenke()")));
  await p.evaluate(() => { T.e.pad_bank = FAVORITEN + " 2"; zeichnen(); });
  pruefe(await T(p, "padBank() === FAVORITEN + ' 2' && padBelegung().filter((x) => x.kennung).length === 2"), "die zweite Favoriten-Bank zeigt nicht die übrigen zwei");
  await p.evaluate(() => { T.e.pad_bank = FAVORITEN; zeichnen(); padBewertBlatt(0); });
  pruefe(await T(p, "/✓/.test(document.querySelector('#blatt [data-v=\"fav\"]').textContent)"), "im Blatt eines Favoriten fehlt der Haken");
  await tipp(p, '#blatt [data-a="padBewerten"][data-v="fav"]');
  pruefe(await T(p, `!padBew().pads[${JSON.stringify(k1)}].fav && padFavoriten().length === 9`), "Favorit nochmal antippen nimmt ihn nicht zurück");
  const kweg = await T(p, "padBelegung()[0].kennung");
  await p.evaluate(() => padBewertBlatt(0));
  await tipp(p, '#blatt [data-a="padBewerten"][data-v="weg"]');
  pruefe(await T(p, `padWeg().includes(${JSON.stringify(kweg)}) && !padFavoriten().includes(${JSON.stringify(kweg)}) && padFavoriten().length === 8 && favBaenke().length === 1`),
    "Daumen runter nimmt den Satz nicht aus Bänken und Favoriten");
  await p.evaluate(() => { T.e.pad_bank = "Stimmen"; zeichnen(); });
  pruefe(await T(p, `padBelegung().every((x) => x.kennung !== ${JSON.stringify(kweg)}) && padBelegung().every((x) => x.kennung)`), "für den ausgeblendeten Satz rückt kein anderer nach");
  await tipp(p, "#mehr");
  pruefe(await T(p, "[...document.querySelectorAll('#blatt [data-a=\"padAusgeblendet\"]')].some((x) => /Ausgeblendete Pads wieder zeigen \\(1\\)/.test(x.textContent))"), "☰: „Ausgeblendete Pads wieder zeigen (1)“ fehlt");
  pruefe(await T(p, "!!document.querySelector('#blatt [data-a=\"wuerfelEinfluss\"].an')"), "☰: Schalter „Bewertungen beeinflussen den Würfel“ fehlt oder ist nicht an (Standard)");
  await p.screenshot({ path: `${fotos}/bewertung-03-menue.png` });
  await p.evaluate(() => padAusgeblendetBlatt());
  await tipp(p, '#blatt [data-a="padZurueck"]');
  pruefe(await T(p, "!padWeg().length"), "Ausgeblendetes lässt sich nicht zurückholen");
  await p.evaluate(() => blattZu());

  console.log("3. Wurfkarte: Track bewerten");
  await p.evaluate(() => { T.p = py("wuerfeln", {}, "Psytrance", "Klassisch", 0); T.trackUrteil = null; zeichnen(); wurfkarte(); });
  const lead = await T(p, "T.p.melodie.art"), form = await T(p, "T.p.form");
  pruefe(await T(p, "document.querySelectorAll('#blatt [data-a=\"trackUrteil\"]').length === 6 && !!document.querySelector('#blatt [data-a=\"wurfUrteil\"]')"),
    "die Wurfkarte hat nicht die drei Bewertungs-Zeilen (neben der Bewertung des ganzen Wurfs)");
  const vorTb = await T(p, "tagebuch().length");
  await tipp(p, '#blatt [data-a="trackUrteil"][data-t="melodie"][data-v="1"]');
  pruefe(await T(p, `T.blatt === 'wurfkarte' && trackUrteil("melodie") === 1 && lager("tekk.geschmack", {}).track.melodie["Psytrance/" + ${JSON.stringify(lead)}] === 1 &&
    document.querySelector('#blatt [data-t="melodie"][data-v="1"]').classList.contains("an")`), "Melodie gut: nicht gemerkt, Knopf leuchtet nicht oder die Karte schließt");
  await tipp(p, '#blatt [data-a="trackUrteil"][data-t="melodie"][data-v="-1"]');
  pruefe(await T(p, `trackUrteil("melodie") === -1 && lager("tekk.geschmack", {}).track.melodie["Psytrance/" + ${JSON.stringify(lead)}] === -1 &&
    !document.querySelector('#blatt [data-t="melodie"][data-v="1"]').classList.contains("an") && document.querySelector('#blatt [data-t="melodie"][data-v="-1"]').classList.contains("an")`),
    "Melodie schlecht: die erste Meinung wird nicht zurückgenommen");
  const letzter = await T(p, "tagebuch()[tagebuch().length - 1]");
  pruefe(letzter && letzter.was === "track melodie schlecht" && letzter.stil === "Psytrance" && letzter.lead === lead && letzter.form === form && "motiv" in letzter && "zitat" in letzter &&
    !!letzter.mastering && letzter.saat === (await T(p, "T.p.saat")), "Tagebuch ohne Stil, Lead-Art, Motiv/Zitat, Liedform, Mastering-Profil, Saat: " + JSON.stringify(letzter).slice(0, 300));
  await tipp(p, '#blatt [data-a="trackUrteil"][data-t="melodie"][data-v="-1"]');
  pruefe(await T(p, `trackUrteil("melodie") === 0 && !(("Psytrance/" + ${JSON.stringify(lead)}) in lager("tekk.geschmack", {}).track.melodie)`), "nochmal antippen nimmt die Bewertung nicht zurück");
  await tipp(p, '#blatt [data-a="trackUrteil"][data-t="struktur"][data-v="1"]');
  await tipp(p, '#blatt [data-a="trackUrteil"][data-t="klang"][data-v="-1"]');
  pruefe(await T(p, `lager("tekk.geschmack", {}).track.struktur["Psytrance/" + ${JSON.stringify(form)}] === 1 && Object.values(lager("tekk.geschmack", {}).punkte).some((x) => x === -0.5)`),
    "Struktur gut / Klang schlecht kommen nicht im Stand an");
  pruefe(await T(p, "tagebuch().length") === vorTb + 5, "nicht jede Änderung steht im Tagebuch");
  await p.screenshot({ path: `${fotos}/bewertung-04-wurfkarte.png` });
  await p.evaluate(() => { blattZu(); wurfkarte(); });
  pruefe(await T(p, "document.querySelector('#blatt [data-t=\"struktur\"][data-v=\"1\"]').classList.contains('an')"), "die Wurfkarte zeigt die Bewertung beim nächsten Öffnen nicht wieder");
  await p.evaluate(() => blattZu());

  console.log("4. Würfel-Gewichtung");
  const zaehlen = (n) => T(p, (n) => { const z = {}; for (let i = 0; i < n; i++) { const q = py("wuerfeln", {}, "Psytrance", "Klassisch", 0); const a = (q.melodie || {}).art || "–"; z[a] = (z[a] || 0) + 1; } return z; }, n);
  const ohne = await zaehlen(48);
  const oft = Object.keys(ohne).sort((a, x) => ohne[x] - ohne[a])[0];
  await T(p, (oft) => {                                   // diese Lead-Art dreimal schlecht bewerten (an drei Würfen, die sie haben)
    let n = 0;
    for (let i = 0; i < 200 && n < 3; i++) { const q = py("wuerfeln", {}, "Psytrance", "Klassisch", 0); if ((q.melodie || {}).art === oft) { const r = py("track_bewerten", q, "melodie", 0, -1); lagern("tekk.geschmack", r.geschmack); n++; } }
  }, oft);
  pruefe(await T(p, (oft) => lager("tekk.geschmack", {}).track.melodie["Psytrance/" + oft] === -3, oft), "drei schlechte Bewertungen zählen nicht zusammen");
  const mit = await zaehlen(48);
  pruefe((mit[oft] || 0) < ohne[oft] && (mit[oft] || 0) <= ohne[oft] * 0.6, `dreimal schlecht: „${oft}“ kommt in Psytrance nicht seltener (${ohne[oft]} → ${mit[oft] || 0} von 48)`);
  console.log(`   „${oft}“: ${ohne[oft]} → ${mit[oft] || 0} von 48 Würfen`);
  await tipp(p, "#mehr");
  await tipp(p, '#blatt [data-a="wuerfelEinfluss"]');
  pruefe(await T(p, "T.e.wuerfel_bewertungen === false && !document.querySelector('#blatt [data-a=\"wuerfelEinfluss\"]').classList.contains('an')"), "der Schalter „Bewertungen beeinflussen den Würfel“ schaltet nicht aus");
  const aus = await zaehlen(48);
  pruefe((aus[oft] || 0) > (mit[oft] || 0), `Schalter aus: „${oft}“ kommt nicht wieder so oft wie ohne Bewertungen (${aus[oft] || 0} gegen ${mit[oft] || 0} mit Einfluss)`);
  await tipp(p, '#blatt [data-a="wuerfelEinfluss"]');
  pruefe(await T(p, "T.e.wuerfel_bewertungen === true"), "der Schalter schaltet nicht wieder ein");
  await p.evaluate(() => blattZu());

  console.log("5. Bericht und Neuladen");
  await p.evaluate(() => { const s = teilen(); s.token = "test"; s.repo = "x/y"; s.an = true; lagern("tekk.teilen", s); return bewertungenSenden(true); });
  await warte(p, 400);
  pruefe(hochgeladen.length >= 1 && /"track":\{/.test(hochgeladen[hochgeladen.length - 1]) && /track melodie schlecht/.test(hochgeladen[hochgeladen.length - 1]) && / FAVORIT/.test(hochgeladen[hochgeladen.length - 1]),
    "der Bewertungs-Bericht enthält nicht Track-Bewertungen und Favoriten");
  await p.evaluate(() => { padBewSichern(); sichern(); });
  await p.reload();
  await bereit(p);
  pruefe(await T(p, (oft) => padFavoriten().length === 8 && padBaenke()[0] === FAVORITEN && lager("tekk.geschmack", {}).track.melodie["Psytrance/" + oft] === -3 && T.e.wuerfel_bewertungen === true, oft),
    "nach dem Neuladen fehlen Favoriten oder Track-Bewertungen");
  pruefe(await T(p, (oft) => py("geschmack_stand").track.melodie["Psytrance/" + oft] === -3, oft), "der Würfel kennt die Track-Bewertungen nach dem Neuladen nicht mehr");

  console.log("6. Zufall");
  await tipp(p, '#leiste [data-v="live"]');
  let saat = 5;
  const zufall = () => { saat = (saat * 1103515245 + 12345) & 0x7fffffff; return saat / 0x7fffffff; };
  for (let i = 0; i < 120; i++) {
    const w = zufall();
    if (w < 0.25) await p.evaluate((n) => padBewertBlatt(n), Math.floor(zufall() * 8));
    else if (w < 0.45) await p.evaluate(() => wurfkarte());
    else if (w < 0.8) {
      const n = await p.locator("#blatt button").count();
      if (n) { const k = p.locator("#blatt button").nth(Math.floor(zufall() * n)); if (await k.getAttribute("data-a") !== "wurfUrteil" || zufall() < 0.3) await k.click({ timeout: 2000 }).catch(() => {}); }
    } else if (w < 0.9) await p.evaluate(() => { const bs = padBaenke(); T.e.pad_bank = bs[Math.floor(Math.random() * bs.length)]; zeichnen(); });
    else await p.evaluate(() => blattZu());
    await warte(p, 20);
    if (!(await T(p, "padBelegung().length === 8 && padBaenke().includes(padBank())"))) { pruefe(false, "Zufall Schritt " + i + ": Bank ungültig"); break; }
  }
  pruefe(true, "");
  await b.close();
  console.log(`\n${geprueft} Prüfungen, ${fehler.length} Fehler`);
  if (fehler.length) { console.log(fehler.map((f) => "  - " + f).join("\n")); process.exit(1); }
})().catch((e) => { console.error(e); process.exit(1); });
