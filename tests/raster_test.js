#!/usr/bin/env node
/* Raster und „✎ Halten“ (ab 1.51) – mit echtem Finger (Touch) und mit der Maus, mit echtem Ton-Faden.
 *   raster_test.js <adresse> [ordner für bildschirmfotos]
 * 1. Raster tippen: Schritt an → nochmal → aus, in verschiedenen Spuren, auf beiden Takten eines 2-Takt-Musters, im Stand und
 *    während Musik läuft, hoch und quer, oben im Raster und auf den großen Feldern – und der Klang-Kern bekommt jede Änderung.
 * 2. Hörbar: alle Kick-Schritte per Finger weg → die Kick schweigt; einen setzen → sie klingt wieder.
 * 3. Während eines Würfel-Übergangs gesetzte/gelöschte Schritte gehen nicht verloren (früher schickte der Übergang die alten).
 * 4. ✎ Halten: die Variation wiederholt sich, die Lied-Kette steht, die Regie schickt nichts, der Takt läuft;
 *    andere Variation wählen = dort bleiben; aus = die Kette läuft ab hier weiter; Play im Halten startet die bearbeitete.
 * 5. Variation kopieren → einfügen (ganz und nur eine Spur), Rückgängig.
 * 6. Gespeichert: nach dem Neuladen der Seite ist alles noch da. */
const pw = (() => { try { return require("playwright"); } catch (e) { return require("/opt/npm-tools/node_modules/playwright"); } })();
const adresse = process.argv[2] || "http://127.0.0.1:8123/index.html";
const fotos = process.argv[3] || "/tmp/tekk-fotos";
require("fs").mkdirSync(fotos, { recursive: true });
const fehler = [], NT_ = 8;
let geprueft = 0;
function pruefe(ok, text) { geprueft++; if (!ok) { fehler.push(text); console.log("  ✗ " + text); } }

async function seite(b, breite, hoehe) {
  const c = await b.newContext({ viewport: { width: breite, height: hoehe }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
  const p = await c.newPage();
  p.on("pageerror", (e) => { fehler.push("Fehler: " + e.message); console.log("  ✗ Fehler:", e.message); });
  p.on("console", (m) => { if (m.type() === "error" || (m.type() === "warning" && /Regie/.test(m.text()))) { fehler.push("Konsole: " + m.text().slice(0, 200)); console.log("  ✗ Konsole:", m.text().slice(0, 200)); } });
  await p.goto(adresse);
  await p.waitForFunction("window.tekkBereit || window.tekkFehler", null, { timeout: 180000 });
  const f = await p.evaluate("window.tekkFehler");
  if (f) throw new Error("Start: " + f);
  // was an den Klang-Kern geht, mitschreiben (Schritte: Muster, Spur, an/aus je Schritt)
  await p.evaluate(() => {
    window.__k = [];
    const alt = window.ton;
    window.ton = (x) => {
      if (x.c === "schritte") window.__k.push({ c: "schritte", m: x.m, t: x.t, an: Array.from({ length: 64 }, (_, i) => x.d[i * 7] & 1) });
      else if (x.c === "takt") for (const y of x.befehle || []) { if (y.c === "schritte") window.__k.push({ c: "schritte", m: y.m, t: y.t, an: Array.from({ length: 64 }, (_, i) => y.d[i * 7] & 1) }); }
      else window.__k.push({ c: x.c, an: x.an, m: x.m });
      return alt(x);
    };
  });
  return { c, p };
}
const T = (p, a, arg) => p.evaluate(a, arg);
const warte = (p, ms) => p.waitForTimeout(ms);
async function mitte(p, sel, i) { const b = await p.locator(sel).nth(i || 0).boundingBox(); return b && { x: b.x + b.width / 2, y: b.y + b.height / 2 }; }
async function tippen(p, sel, i, art) {
  const m = await mitte(p, sel, i);
  if (!m) return false;
  if (art === "maus") await p.mouse.click(m.x, m.y); else await p.touchscreen.tap(m.x, m.y);
  await warte(p, 90);
  return true;
}
async function pegel(p, t, ms) {
  await p.evaluate((t) => { window.__m = 0; window.__alt = window.takt; window.takt = (z) => { window.__m = Math.max(window.__m, z[5 + t]); window.__alt(z); }; }, t);
  await warte(p, ms);
  return p.evaluate(() => { window.takt = window.__alt; return window.__m; });
}
// der letzte Stand dieser Spur, den der Kern bekommen hat
const kernSchritt = (p, m, t, pos) => p.evaluate(([m, t, pos]) => { const k = window.__k.filter((x) => x.c === "schritte" && x.m === m && x.t === t); return k.length ? k[k.length - 1].an[pos] : -1; }, [m, t, pos]);

async function zweiTakte(p) {          // ein gefülltes 2-Takt-Muster, Folgen aus (sonst wechselt die Seite mit dem Takt)
  await p.evaluate(() => {
    T.e.folgen = false;
    const m = M();
    if (m.len !== 32) { m.len = 32; musterSenden(null); }
    zeichnen();
  });
}

async function rasterTippen(p, name, hoch) {
  console.log(`— ${name}: Raster tippen`);
  await p.click('#leiste [data-v="raster"]');
  await zweiTakte(p);
  for (const spielt of [false, true]) {
    if (spielt !== (await T(p, "T.spielt"))) { await p.click("#spiel"); await warte(p, 600); }
    for (const art of ["finger", "maus"]) {
      for (const t of [0, 2, 5]) {
        for (const s of [0, 1]) {
          await p.evaluate(([t, s]) => { T.spur = t; T.seite = s; T.beruehrt = Date.now(); zeichnen(); }, [t, s]);
          // oben im Raster (jede Spur) – und im Hochformat auch die großen Felder der gewählten Spur
          for (const [sel, i] of [[`#mitte .zellen[data-t="${t}"] .z`, 3 + t], ...(hoch ? [["#mitte .pad", 6 + s]] : [])]) {
            const pos = s * 16 + i, m = await T(p, "T.p.akt"), wo = `${spielt ? "läuft" : "steht"}, ${art}, Spur ${t}, Takt ${s + 1}, ${sel.includes(".pad") ? "Feld unten" : "Raster oben"}, Schritt ${pos + 1}`;
            if (await T(p, ([t, pos]) => !!M().spuren[t][pos], [t, pos])) { await tippen(p, sel, i, art); }      // erst frei machen
            const vor = await T(p, ([t, pos]) => !!M().spuren[t][pos], [t, pos]);
            await tippen(p, sel, i, art);
            pruefe(!vor && await T(p, ([t, pos]) => !!M().spuren[t][pos], [t, pos]), `${wo}: Tippen setzt keinen Schritt`);
            pruefe(await kernSchritt(p, m, t, pos) === 1, `${wo}: der Klang-Kern bekommt den neuen Schritt nicht`);
            pruefe(await T(p, ([sel, i]) => document.querySelectorAll(sel)[i].classList.contains("an"), [sel, i]), `${wo}: der Punkt ist im Bild nicht zu sehen`);
            await tippen(p, sel, i, art);
            pruefe(!(await T(p, ([t, pos]) => !!M().spuren[t][pos], [t, pos])), `${wo}: nochmal Tippen löscht den Schritt nicht`);
            pruefe(await kernSchritt(p, m, t, pos) === 0, `${wo}: der Klang-Kern bekommt das Löschen nicht`);
            pruefe(!(await T(p, ([sel, i]) => document.querySelectorAll(sel)[i].classList.contains("an"), [sel, i])), `${wo}: der Punkt bleibt im Bild`);
          }
        }
      }
    }
  }
  if (hoch) await p.screenshot({ path: `${fotos}/raster-hoch-tippen.png` });
}

async function hoerbar(p) {
  console.log("— hörbar: Kick per Finger leeren und wieder setzen");
  // (ohne Regie: ihre Fills dürfen mit Absicht auch auf der Kick-Spur etwas spielen – hier zählt nur, was das Raster schickt)
  await p.evaluate(() => { T.spur = 0; T.seite = 0; T.e.lied = false; T.e.fills = "aus"; T.e.uebergaenge = "aus"; T.e.entwicklung = "aus"; einstBefehle().forEach(ton); zeichnen(); });
  if (!(await T(p, "T.spielt"))) { await p.click("#spiel"); await warte(p, 600); }
  await p.evaluate(() => { if (T.lauf !== T.p.akt) { ton({ c: "muster", m: T.p.akt, art: 0 }); } });
  await warte(p, 800);
  // erst ein paar Kick-Schritte setzen (falls die Variation keine hat)
  for (const i of [0, 4, 8, 12]) if (!(await T(p, (i) => !!M().spuren[0][i], i))) await tippen(p, '#mitte .zellen[data-t="0"] .z', i, "finger");
  const laut = await pegel(p, 0, 2500);
  pruefe(laut > 0.05, `Kick ist vor dem Leeren nicht zu hören (${laut.toFixed(3)})`);
  const len = await T(p, "M().len");
  for (let s = 0; s * 16 < len; s++) {
    await p.evaluate((s) => { T.seite = s; T.beruehrt = Date.now(); zeichnen(); }, s);
    for (let i = 0; i < 16; i++) if (await T(p, (pos) => !!M().spuren[0][pos], s * 16 + i)) await tippen(p, '#mitte .zellen[data-t="0"] .z', i, "finger");
  }
  pruefe(await T(p, "M().spuren[0].every((x) => !x)"), "Kick-Spur ist nach dem Wegtippen nicht leer");
  await warte(p, 500);
  const still = await pegel(p, 0, 2500);
  pruefe(still < 0.03, `Kick klingt nach dem Wegtippen aller Schritte weiter (${still.toFixed(3)}) – der Kern hat es nicht bekommen`);
  await p.evaluate(() => { T.seite = 0; zeichnen(); });
  await tippen(p, '#mitte .zellen[data-t="0"] .z', 0, "finger");
  await tippen(p, '#mitte .zellen[data-t="0"] .z', 8, "finger");
  const wieder = await pegel(p, 0, 2500);
  pruefe(wieder > 0.05, `gesetzte Kick ist nicht zu hören (${wieder.toFixed(3)})`);
}

async function imUebergang(p) {
  console.log("— Würfel-Übergang: Eingriffe im Raster bleiben");
  await p.evaluate(() => { T.e.im_takt = true; T.e.weich = true; T.e.folgen = false; T.spur = 0; T.seite = 0; zeichnen(); });
  if (!(await T(p, "T.spielt"))) { await p.click("#spiel"); await warte(p, 600); }
  await p.click("#wurf");
  await p.waitForFunction("T.wechsel === true", null, { timeout: 20000 }).catch(() => {});
  pruefe(await T(p, "T.wechsel === true"), "Würfel-Übergang startet nicht");
  await warte(p, 400);
  // im Übergang immer wieder Schritte setzen und löschen – in allen Spuren, über den ganzen Übergang verteilt
  // (gleich am Anfang, je Spur einmal – danach schickt der Übergang die Spuren noch Etappe für Etappe; früher waren das die alten)
  let n = 0;
  for (let t = 0; t < NT_ && await T(p, "T.wechsel"); t++) {
    await p.evaluate(() => { T.seite = 0; T.beruehrt = Date.now(); });
    if (await tippen(p, `#mitte .zellen[data-t="${t}"] .z`, (t * 5 + 3) % 16, "finger")) n++;
  }
  pruefe(n === NT_, `(Test) der Übergang war zu schnell vorbei (${n} Tipps)`);
  await p.waitForFunction("!T.wechsel", null, { timeout: 90000 }).catch(() => {});
  pruefe(!(await T(p, "T.wechsel")), "Würfel-Übergang wird nicht fertig");
  await warte(p, 300);
  // was zuletzt an den Kern ging, muss dem Raster entsprechen – in jeder Spur jeder gefüllten Variation
  const falsch = await p.evaluate(() => {
    const raus = [];
    T.p.muster.forEach((mu, m) => {
      if (musterLeer(mu)) return;
      for (let t = 0; t < NT; t++) {
        const k = window.__k.filter((x) => x.c === "schritte" && x.m === m && x.t === t).pop();
        if (!k) continue;
        const maske = dichteMaske(mu, t);
        for (let i = 0; i < NSTEP; i++) if (k.an[i] !== (mu.spuren[t][i] && maske.has(i) ? 1 : 0)) { raus.push(`${I().muster_namen[m]} Spur ${t + 1} Schritt ${i + 1}`); break; }
      }
    });
    return raus;
  });
  pruefe(falsch.length === 0, `nach dem Übergang spielt der Kern andere Schritte als im Raster: ${falsch.slice(0, 6).join(", ")}`);
}

async function halten(p, name) {
  console.log(`— ${name}: ✎ Halten`);
  if (await T(p, "T.spielt")) { await p.click("#spiel"); await warte(p, 300); }
  // ein Lied mit Kette, kurze Muster (die Kette zählt schnell), Regie an
  await p.evaluate(() => {
    const p_ = T.p, gef = p_.muster.map((m, i) => (musterLeer(m) ? -1 : i)).filter((i) => i >= 0);
    for (const i of gef) p_.muster[i].len = 16;
    p_.kette = gef.slice(0, 4); p_.kette_n = [1, 1, 1, 1];
    p_.g.bpm = 240; T.e.lied = true; T.e.folgen = true; T.e.uebergaenge = "viel"; T.e.fills = "oft"; T.e.var_tippen = "sofort"; T.e.var_wechsel = "sofort";
    allesSenden();
  });
  await warte(p, 300);
  await p.click('#leiste [data-v="raster"]');
  await p.click("#spiel");
  await p.waitForFunction("T.spielt && T.z[41] >= 0", null, { timeout: 8000 }).catch(() => {});
  pruefe(await T(p, "T.z[41] >= 0"), "Lied-Kette läuft nicht (Vorbereitung)");
  await warte(p, 300);
  const knopf = '#mitte [data-a="bearbeiten"]';
  pruefe(await p.locator(knopf).count() === 1, "„✎ Halten“ ist im Raster nicht zu sehen");
  const kb = await p.locator(knopf).boundingBox();
  pruefe(kb && kb.height >= 34, "„✎ Halten“ ist zu klein für den Finger");
  await tippen(p, knopf, 0, "finger");
  pruefe(await T(p, "T.bearbeiten === true"), "„✎ Halten“ schaltet nicht ein");
  pruefe(await p.locator("#mitte .halte-vars .hv").count() >= 2, "im Halten fehlen die Variationen zum Wechseln");
  await p.screenshot({ path: `${fotos}/raster-${name}-halten.png` });
  const m = await T(p, "T.p.akt");
  await p.waitForFunction((m) => T.lauf === m, m, { timeout: 4000 }).catch(() => {});
  // drei Durchläufe (bei 240 BPM je 1 s): die Variation wiederholt sich, die Kette steht, der Takt läuft, die Regie schickt nichts
  await p.evaluate(() => { window.__k.length = 0; window.__laeufe = new Set(); window.__schritte = 0; window.__alt2 = window.takt; let s0 = -1; window.takt = (z) => { window.__laeufe.add(z[2] | 0); if ((z[1] | 0) !== s0) { s0 = z[1] | 0; window.__schritte++; } window.__alt2(z); }; });
  await warte(p, 3500);
  const r = await p.evaluate(() => { window.takt = window.__alt2; return { laeufe: [...window.__laeufe], schritte: window.__schritte, regie: window.__k.filter((x) => /^(zusatz|regie_klang|regie_versatz)$/.test(x.c)).length, kette: window.__k.filter((x) => x.c === "kette" && x.an).length }; });
  pruefe(r.laeufe.length === 1 && r.laeufe[0] === m, `✎ Halten: die Variation wiederholt sich nicht (gespielt: ${r.laeufe.join(", ")}, gehalten: ${m})`);
  pruefe(r.schritte > 20, `✎ Halten: der Takt läuft nicht weiter (${r.schritte} Schritte)`);
  pruefe(r.regie === 0, `✎ Halten: die Regie schickt trotzdem Fills/Übergänge (${r.regie})`);
  pruefe(r.kette === 0, "✎ Halten: die Lied-Kette wurde wieder eingeschaltet");
  // im Halten bauen: Schritt setzen ist sofort beim Kern
  await p.evaluate(() => { T.spur = 1; T.seite = 0; zeichnen(); });
  const vor = await T(p, "!!M().spuren[1][2]");
  await tippen(p, '#mitte .zellen[data-t="1"] .z', 2, "finger");
  pruefe(await T(p, "!!M().spuren[1][2]") === !vor && await kernSchritt(p, m, 1, 2) === (vor ? 0 : 1), "✎ Halten: Schritt tippen kommt nicht beim Kern an");
  // andere Variation wählen: dort bleiben
  const ziel = await T(p, (m) => T.p.muster.findIndex((x, i) => i !== m && !musterLeer(x)), m);
  await p.locator(`#mitte .halte-vars [data-v="${ziel}"]`).scrollIntoViewIfNeeded();
  await tippen(p, `#mitte .halte-vars [data-v="${ziel}"]`, 0, "finger");
  pruefe(await T(p, "T.p.akt") === ziel && await T(p, "T.bearbeiten"), "✎ Halten: andere Variation wählen wechselt nicht (oder beendet das Halten)");
  await p.waitForFunction((z) => T.lauf === z, ziel, { timeout: 4000 }).catch(() => {});
  await p.evaluate(() => { window.__laeufe = new Set(); window.__alt2 = window.takt; window.takt = (z) => { window.__laeufe.add(z[2] | 0); window.__alt2(z); }; });
  await warte(p, 2500);
  const l2 = await p.evaluate(() => { window.takt = window.__alt2; return [...window.__laeufe]; });
  pruefe(l2.length === 1 && l2[0] === ziel, `✎ Halten: die neu gewählte Variation wiederholt sich nicht (gespielt: ${l2.join(", ")})`);
  // Stop und Play im Halten: beginnt bei der bearbeiteten
  await p.click("#spiel"); await warte(p, 300);
  await p.click("#spiel");
  await p.waitForFunction((z) => T.spielt && T.lauf === z, ziel, { timeout: 4000 }).catch(() => {});
  pruefe(await T(p, "T.lauf") === ziel, "✎ Halten: Play beginnt nicht bei der bearbeiteten Variation");
  // aus: die Kette läuft ab hier weiter
  await tippen(p, knopf, 0, "finger");
  pruefe(await T(p, "T.bearbeiten") === false, "„✎ Halten“ schaltet nicht aus");
  await p.evaluate(() => { window.__laeufe = []; window.__alt2 = window.takt; window.takt = (z) => { const l = z[2] | 0; if (window.__laeufe[window.__laeufe.length - 1] !== l) window.__laeufe.push(l); window.__alt2(z); }; });
  await warte(p, 4500);
  const l3 = await p.evaluate(() => { window.takt = window.__alt2; return window.__laeufe; });
  pruefe(l3.length >= 2, `nach „✎ Halten“ aus läuft die Kette nicht weiter (gespielt: ${l3.join(", ")})`);
  await p.click("#spiel"); await warte(p, 300);
}

async function kopieren(p) {
  console.log("— Kopieren, Einfügen, Rückgängig");
  await p.evaluate(() => { bearbeitenSchalten(true); });
  const q = await T(p, "T.p.akt");
  const frei = await T(p, "T.p.muster.findIndex((m) => musterLeer(m))");
  pruefe(frei >= 0, "(Test) kein freier Platz");
  await tippen(p, '#mitte [data-a="kopieStart"]', 0, "finger");
  pruefe(await T(p, "!!T.kopie"), "⧉ Kopieren startet nicht");
  await p.locator(`#mitte .halte-vars [data-v="${frei}"]`).scrollIntoViewIfNeeded();
  await tippen(p, `#mitte .halte-vars [data-v="${frei}"]`, 0, "finger");
  pruefe(await T(p, (f) => T.kopie && T.kopie.ziele.includes(f), frei), "Ziel antippen merkt es nicht vor");
  await p.screenshot({ path: `${fotos}/raster-kopieren.png` });
  await tippen(p, '#mitte [data-a="kopieEinfuegen"]', 0, "finger");
  pruefe(await T(p, ([q, f]) => JSON.stringify(T.p.muster[q]) === JSON.stringify(T.p.muster[f]), [q, frei]), "Einfügen kopiert die Variation nicht");
  pruefe(await T(p, (f) => window.__k.some((x) => x.c === "schritte" && x.m === f), frei), "die eingefügte Variation kommt nicht beim Kern an");
  await tippen(p, "#rueck", 0, "finger");
  await warte(p, 300);
  pruefe(await T(p, (f) => musterLeer(T.p.muster[f]), frei), "Rückgängig holt den Platz nicht zurück");
  // nur eine Spur
  await p.evaluate(() => { T.spur = 0; zeichnen(); });
  const ziel = await T(p, (q) => T.p.muster.findIndex((m, i) => i !== q && !musterLeer(m)), q);
  const andereVor = await T(p, (z) => JSON.stringify(T.p.muster[z].spuren[3]), ziel);
  await tippen(p, '#mitte [data-a="kopieStart"]', 0, "finger");
  await tippen(p, '#mitte [data-a="kopieArt"]', 0, "finger");
  await p.locator(`#mitte .halte-vars [data-v="${ziel}"]`).scrollIntoViewIfNeeded();
  await warte(p, 700);                              // (ein Mausklick direkt nach einem Fingertipp zählt in der App absichtlich nicht doppelt)
  await tippen(p, `#mitte .halte-vars [data-v="${ziel}"]`, 0, "maus");
  await tippen(p, '#mitte [data-a="kopieEinfuegen"]', 0, "finger");
  pruefe(await T(p, ([q, z]) => JSON.stringify(T.p.muster[q].spuren[0]) === JSON.stringify(T.p.muster[z].spuren[0]), [q, ziel]), "nur Spur: die Spur wird nicht kopiert");
  pruefe(await T(p, (z) => JSON.stringify(T.p.muster[z].spuren[3]), ziel) === andereVor, "nur Spur: andere Spuren wurden mit überschrieben");
  // Spur leeren und Rückgängig
  const kickVor = await T(p, "JSON.stringify(M().spuren[0])");
  await tippen(p, '#mitte [data-a="spurLeeren"]', 0, "finger");
  pruefe(await T(p, "M().spuren[0].every((x) => !x)"), "Spur leeren wirkt nicht");
  await tippen(p, "#rueck", 0, "finger");
  await warte(p, 300);
  pruefe(await T(p, "JSON.stringify(M().spuren[0])") === kickVor, "Rückgängig nach Spur leeren holt die Spur nicht zurück");
}

(async () => {
  const b = await pw.chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required"] });
  {
    const { c, p } = await seite(b, 412, 780);
    await rasterTippen(p, "hoch", true);
    await hoerbar(p);
    await imUebergang(p);
    await halten(p, "hoch");
    await kopieren(p);
    // gespeichert: ein Schritt, dann neu laden
    await p.evaluate(() => { bearbeitenSchalten(false); T.spur = 6; T.seite = 0; M().spuren[6][13] = null; zeichnen(); });
    await tippen(p, '#mitte .zellen[data-t="6"] .z', 13, "finger");
    const stand = await T(p, "JSON.stringify(T.p.muster)");
    await p.evaluate("sichern()");
    await p.reload();
    await p.waitForFunction("window.tekkBereit || window.tekkFehler", null, { timeout: 180000 });
    pruefe(await T(p, "JSON.stringify(T.p.muster)") === stand, "nach dem Neuladen fehlt, was im Raster gebaut wurde");
    await c.close();
  }
  {
    const { c, p } = await seite(b, 860, 400);
    await rasterTippen(p, "quer", false);
    await halten(p, "quer");
    await c.close();
  }
  await b.close();
  console.log(`\n${geprueft} Prüfungen, ${fehler.length} Fehler`);
  if (fehler.length) { console.log(fehler.map((f) => "  - " + f).join("\n")); process.exit(1); }
})().catch((e) => { console.error(e); process.exit(1); });
