#!/usr/bin/env node
/* Die App ohne Bildschirm durchspielen – im Format eines Handys (hoch und quer), mit echtem Ton-Faden.
 *   ui_test.js <adresse> <ordner für bildschirmfotos> [zufalls-schritte] [saat]
 * Prüft: Start, alle Stile würfeln (mit hörbarem Pegel), Schritte tippen/wischen/lange drücken, Regler, Klang-Regal,
 * Mischer, Muster, Lied-Kette, Übergang, Live-Flächen, Speichern/Laden/Datei, Rückgängig – und danach ein Zufallstest:
 * tausende zufällige Finger-Eingaben dürfen nichts zum Absturz bringen, der Ton muss weiterlaufen. */
const pw = (() => { try { return require("playwright"); } catch (e) { return require("/opt/npm-tools/node_modules/playwright"); } })();
const [adresse, fotos, zufallN, saatArg] = [process.argv[2] || "http://127.0.0.1:8123/index.html", process.argv[3] || "/tmp/tekk-fotos", +(process.argv[4] || 1500), +(process.argv[5] || 7)];
require("fs").mkdirSync(fotos, { recursive: true });

let saat = saatArg;
const zufall = () => { saat = (saat * 1103515245 + 12345) & 0x7fffffff; return saat / 0x7fffffff; };
let window_probe401 = false;                                   // (der absichtlich abgelehnte Schlüssel im Test der Bewertungen)
const fehler = [];
let geprueft = 0;
function pruefe(ok, text) { geprueft++; if (!ok) { fehler.push(text); console.log("  ✗ " + text); } }

async function seite(browser, name, breite, hoehe) {
  const c = await browser.newContext({ viewport: { width: breite, height: hoehe }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
  const p = await c.newPage();
  p.on("console", (m) => { if (m.type() === "error" && !(window_probe401 && /status of 401/.test(m.text()))) { fehler.push(`[${name}] Konsole: ${m.text().slice(0, 300)}`); console.log("  ✗ Konsole:", m.text().slice(0, 300)); } });
  p.on("pageerror", (e) => { fehler.push(`[${name}] Fehler: ${e.message}`); console.log("  ✗ Fehler:", e.message, (e.stack || "").split("\n").slice(1, 3).join(" | ")); });
  await p.goto(adresse);                                         // frischer Kontext = leerer Speicher
  await p.waitForFunction("window.tekkBereit || window.tekkFehler", null, { timeout: 180000 });
  const f = await p.evaluate("window.tekkFehler");
  if (f) throw new Error("Start: " + f);
  return p;
}
const T = (p, ausdruck) => p.evaluate(ausdruck);
const warte = (p, ms) => p.waitForTimeout(ms);
async function tipp(p, sel) { await p.click(sel); await warte(p, 30); }
async function ansicht(p, a) { await tipp(p, `#leiste [data-v="${a}"]`); }
async function mitte(p, sel, i) { const b = await p.locator(sel).nth(i || 0).boundingBox(); return { x: b.x + b.width / 2, y: b.y + b.height / 2, b }; }
async function ziehen(p, von, nach, schritte) {
  await p.mouse.move(von.x, von.y); await p.mouse.down();
  for (let i = 1; i <= (schritte || 6); i++) await p.mouse.move(von.x + (nach.x - von.x) * i / (schritte || 6), von.y + (nach.y - von.y) * i / (schritte || 6));
  await p.mouse.up();
}
async function pegel(p, ms) {                                    // größter Summenpegel über eine Weile
  await p.evaluate(() => { window.__sp = 0; window.__alt = window.takt; window.takt = (z) => { window.__sp = Math.max(window.__sp, z[13], z[14]); window.__alt(z); }; });
  await warte(p, ms);
  return p.evaluate(() => { window.takt = window.__alt; return window.__sp; });
}

async function ablauf(p, name) {
  const hoch = name === "hoch";
  console.log(`— ${name}: Start`);
  pruefe(await T(p, "ctx.state") === "running", "Ton läuft nicht");
  pruefe(await T(p, "T.rate") === 48000, "falsche Rate");
  pruefe(await T(p, "T.info.stile.length") >= 15, "es fehlen Stile");
  pruefe(await T(p, "T.klaenge.frei.length") > 1000, "es fehlen Klänge");
  // Start-Seite: die App beginnt dort (einstellbar); ein Hauptknopf, vier Wege
  pruefe(await T(p, "T.ansicht") === "start", "Die App startet nicht mit der Start-Seite");
  pruefe(await p.locator("#mitte .start-haupt").count() === 1 && await p.locator("#mitte .start-wege button").count() === 4, "Start-Seite: Hauptknopf oder Wege fehlen");
  await p.screenshot({ path: `${fotos}/${name}-00-start.png` });
  await tipp(p, '#mitte .start-wege [data-v="live"]');
  pruefe(await T(p, "T.ansicht") === "live", "Start-Seite: „Spielen“ führt nicht zur Spielen-Seite");
  await tipp(p, "#mehr");
  await tipp(p, '#blatt [data-a="startSeite"][data-v="raster"]');
  pruefe(await T(p, "T.e.start_seite === 'raster' && JSON.parse(localStorage.getItem('tekk.e')).start_seite === 'raster'"), "Startseite lässt sich nicht einstellen");
  await p.evaluate(() => { T.e.start_seite = "start"; lagern("tekk.e", T.e); blattZu(); });
  await ansicht(p, "raster");
  await p.screenshot({ path: `${fotos}/${name}-01-raster.png` });

  // ---- aufgeräumt: im Normalfall ist nur das Nötige zu sehen, der Rest liegt in zugeklappten Bereichen ----
  // (Reihenfolge zählt: die Runde endet auf „live“, denn die Prüfungen gleich darunter messen das Spielen-Fenster)
  const grenzen = { start: 8, raster: hoch ? 23 : 21, klang: 22, mischer: 36, radio: 10, live: 39 };   // radio: an/aus, Sender, fünf Knöpfe, Einstellungen (zugeklappt) · live: + Pad-Bank ◂ ▸, Bank-Name (öffnet das Bank-Menü) und der Stimm-Effekt-Knopf „FX“ (gewünscht: Bänke direkt an den Pads durchschalten) · raster: + „✎ Halten“ (gewünscht: gut sichtbar im Raster)
  for (const a of Object.keys(grenzen)) {
    await ansicht(p, a);
    const n = await p.locator("#mitte [data-a]:visible, #mitte .rg:visible").count();
    pruefe(n <= grenzen[a], `Ansicht ${a}: ${n} Bedienelemente auf einmal – das ist zu viel (höchstens ${grenzen[a]})`);
    await p.screenshot({ path: `${fotos}/${name}-00-${a}.png` });
  }
  // Live: Muster, Filterfeld, Flächen und die vier Regler passen zusammen auf den Bildschirm – ohne zu blättern
  const passt = await p.evaluate(() => {
    const m = document.querySelector("#mitte").getBoundingClientRect();
    const teile = [...document.querySelectorAll("#mitte .plaetze button, #mitte #xy, #mitte .pk, #mitte [data-h], #mitte [data-a='uebergang'], #mitte > .zweispaltig .rg")];
    return { n: teile.length, unten: Math.max(...teile.map((e) => e.getBoundingClientRect().bottom)) - m.bottom };
  });
  pruefe(passt.n === 16 + 8 + 8 + 1 + 4 && passt.unten <= 0, `Live (Bühne): nicht alles auf einen Blick (${passt.n} Teile, ${Math.round(passt.unten)} px zu tief)`);
  await p.evaluate(() => { T.e.live_pads = false; zeichnen(); });
  const passt2 = await p.evaluate(() => {
    const m = document.querySelector("#mitte").getBoundingClientRect();
    const teile = [...document.querySelectorAll("#mitte .plaetze button, #mitte #xy, #mitte [data-h], #mitte [data-a='uebergang'], #mitte > .zweispaltig .rg")];
    return { n: teile.length, unten: Math.max(...teile.map((e) => e.getBoundingClientRect().bottom)) - m.bottom };
  });
  pruefe(passt2.n === 16 + 1 + 8 + 1 + 4 && passt2.unten <= 0, `Live (Feld): nicht alles auf einen Blick (${passt2.n} Teile, ${Math.round(passt2.unten)} px zu tief)`);
  await p.evaluate(() => { T.e.live_pads = true; zeichnen(); });
  const leiste = await p.locator("#leiste button").evaluateAll((bs) => bs.map((b) => b.dataset.v));
  pruefe(leiste.join() === "start,raster,klang,mischer,live,radio",
    `Die Leiste soll genau Start, Raster, Klang, Mischer, Spielen und Radio zeigen – keine eigene Muster-Seite (${leiste.join(", ")})`);
  await tipp(p, '#mitte [data-a="klapp"] >> nth=0');
  pruefe(await p.locator("#mitte .klapp.auf").count() === 1, "Ein zugeklappter Bereich geht nicht auf");
  await tipp(p, '#mitte .klapp.auf [data-a="klapp"]');
  pruefe(await p.locator("#mitte .klapp.auf").count() === 0, "Ein Bereich klappt nicht wieder zu");
  await p.evaluate(() => { T.alleAuf = true; });                 // ab hier alles offen: jede Funktion wird geprüft
  await ansicht(p, "raster");

  // ---- der Klang startet ohne Verzögerung (Opus wird richtig beschnitten) ----
  const start = await p.evaluate(async () => {
    const b = await ctx.decodeAudioData(await (await fetch("k/0.opus")).arrayBuffer());
    const d = b.getChannelData(0);
    let i = 0; while (i < d.length && Math.abs(d[i]) < 0.05) i++;
    return { i, n: d.length, rate: b.sampleRate };
  });
  pruefe(start.i < 96 && start.n > 4000, `Kick beginnt erst bei Abtastwert ${start.i}`);

  // ---- alle Stile würfeln, spielen, hören ----
  console.log(`— ${name}: Stile würfeln`);
  await tipp(p, "#spiel");
  await warte(p, 300);
  pruefe(await T(p, "T.spielt"), "Start-Taste startet nicht");
  const stile = await T(p, "T.info.stile"), arten = await T(p, "T.info.arten");
  for (let i = 0; i < stile.length; i++) {
    await p.evaluate(([s, a]) => { T.e.stil = s; T.e.art = a; T.e.im_takt = false; }, [stile[i], arten[i % arten.length]]);
    await tipp(p, "#wurf");
    await p.waitForFunction("!wurfLaeuft");
    const sp = await pegel(p, 700);
    const lage = await p.evaluate(() => ({ stil: T.p.stil, bpm: T.p.g.bpm, heil: T.z[40], spielt: T.spielt, klaenge: T.z[44] }));
    pruefe(lage.stil === stile[i], `Stil ${stile[i]} nicht gewürfelt`);
    pruefe(sp > 0.02, `${stile[i]}: kein Ton (Pegel ${sp.toFixed(4)})`);
    pruefe(sp <= 1.0001, `${stile[i]}: übersteuert`);
    pruefe(lage.heil === 0, `${stile[i]}: der Kern musste sich zurücksetzen`);
    pruefe(lage.spielt, `${stile[i]}: Musik steht`);
  }
  // Würfeln im Takt: der neue Track gilt erst zur nächsten Eins
  await p.evaluate(() => { T.e.im_takt = true; T.e.stil = "Tekk"; T.e.art = "Klassisch"; });
  const altName = await T(p, "T.p.name");
  await tipp(p, "#wurf");
  await p.waitForFunction("!wurfLaeuft");
  pruefe(await T(p, "T.p.name") !== altName, "Würfel im Takt: kein neuer Track");
  await p.waitForFunction("T.z[43] < 0.5", null, { timeout: 8000 }).catch(() => pruefe(false, "Würfel im Takt wurde nie angewendet"));
  pruefe((await pegel(p, 600)) > 0.02, "nach dem Würfeln im Takt kein Ton");
  // weicher Wechsel: es wird nie still, nichts übersteuert, und am Ende sind alle Schichten wieder da
  for (const ziel of ["Hardtekk", "Dub", "Psycore"]) {
    await p.evaluate((s) => { T.e.im_takt = true; T.e.weich = true; T.e.stil = s; T.e.art = "Klassisch"; }, ziel);
    await tipp(p, "#wurf");
    await p.waitForFunction("!wurfLaeuft");
    let gesehen = 0, leise = 1, laut = 0, blinkt = false;
    const art = await T(p, "T.wechselArt");
    for (let i = 0; i < 260; i++) {                               // der Übergang des Zynthian: je nach Art 4 bis 20 Takte
      const sp = await pegel(p, 300);
      const st = (await T(p, "T.wechsel")) ? 1 : 0;
      if (st) blinkt = blinkt || await p.evaluate(() => document.getElementById("wurf").classList.contains("uebergang"));
      gesehen = Math.max(gesehen, st);
      leise = Math.min(leise, sp); laut = Math.max(laut, sp);
      if (st === 0) break;
    }
    // Nebel/Echo sind eine Brücke durch die Stille; seit Kern 1.12 hat Dub selbst Einbrüche (Dub-Mischer: nur noch Echo-Fahnen) –
    // kommt der Übergang von Dub, darf es dort kurz so leise sein wie im Dub selbst
    const bruecke = /Nebel|Echo/.test(art || "");
    const vonDub = ziel === "Psycore";              // (die Reihe ist Hardtekk → Dub → Psycore)
    pruefe(gesehen >= 1 && !!art, `weicher Wechsel nach ${ziel}: lief gar nicht (${art})`);
    pruefe(!(await T(p, "T.wechsel")), `weicher Wechsel nach ${ziel} (${art}): wird nicht fertig`);
    pruefe(blinkt && !(await p.evaluate(() => document.getElementById("wurf").classList.contains("uebergang"))), `weicher Wechsel nach ${ziel}: der Würfel zeigt den Übergang nicht an (oder hört nicht auf)`);
    if (vonDub) pruefe(laut > 0.05, `weicher Wechsel nach ${ziel} (${art}): gar nicht zu hören (${laut.toFixed(4)})`);
    else pruefe(leise > (bruecke ? 0.0005 : 0.01), `weicher Wechsel nach ${ziel} (${art}): zwischendurch still (${leise.toFixed(4)})`);
    pruefe(laut <= 1.0001, `weicher Wechsel nach ${ziel} (${art}): übersteuert`);
    pruefe((await pegel(p, 900)) > 0.02 && (await T(p, "T.p.stil")) === ziel, `weicher Wechsel nach ${ziel} (${art}): danach kein Ton`);
    pruefe((await T(p, "T.z[0]")) > 0.5, `weicher Wechsel nach ${ziel}: läuft danach nicht weiter`);
    console.log(`   Übergang nach ${ziel}: ${art} · leiseste Stelle ${leise.toFixed(3)}, lauteste ${laut.toFixed(2)}`);
  }
  // Lied-Kette: mitten im Lied würfeln → das neue Lied geht an passender Stelle weiter (nicht beim Intro), danach läuft die Kette
  {
    await p.evaluate(() => { T.e.lied = true; T.e.im_takt = true; T.e.weich = true; T.e.stil = "Tekk"; ketteSenden(); });
    await p.evaluate(() => ton({ c: "kette", an: true, liste: T.p.kette, n: T.p.kette.map(() => 1), pos: 2, rest: 1 }));
    await warte(p, 400);
    await tipp(p, "#wurf");
    await p.waitForFunction("!wurfLaeuft");
    const weiter = await p.evaluate(() => T.ketteWeiter && T.ketteWeiter.pos);
    const dort = await p.evaluate(() => T.ketteWeiter ? T.p.kette[T.ketteWeiter.pos] : -1);   // (bei „Kaltstart“ steht ein voller Teil vorn – das ist richtig)
    pruefe(weiter != null && dort > 0, "Lied-Kette: nach dem Wurf beginnt das neue Lied beim Intro statt an passender Stelle (" + weiter + ", Muster " + dort + ")");
    await p.waitForFunction("!T.wechsel", null, { timeout: 90000 }).catch(() => pruefe(false, "Lied-Kette: der Übergang wird nicht fertig"));
    await warte(p, 300);
    pruefe((await T(p, "T.z[41]")) === weiter, "Lied-Kette: nach dem Übergang steht die Kette nicht an der neuen Stelle (" + (await T(p, "T.z[41]")) + " statt " + weiter + ")");
    await p.evaluate(() => { T.p.kette_n = T.p.kette.map(() => 1); ton({ c: "kette", an: true, liste: T.p.kette, n: T.p.kette_n, pos: T.z[41] | 0, rest: 1 }); });
    const vor = await T(p, "T.z[41]");
    await p.waitForFunction((v) => (T.z[41] | 0) !== v, vor, { timeout: 15000 }).catch(() => {});
    pruefe((await T(p, "T.z[41]")) === (vor + 1) % (await T(p, "T.p.kette.length")), "Lied-Kette: läuft nach dem Wurf nicht weiter");
    const stand = await T(p, "T.z[41] | 0");
    await tipp(p, "#spiel");
    await warte(p, 300);
    await tipp(p, "#spiel");
    await warte(p, 300);
    pruefe((await T(p, "T.z[41]")) === stand, `Lied-Kette: Play nach Stop fängt nicht dort an, wo das Lied stand (${await T(p, "T.z[41]")} statt ${stand})`);
    await p.evaluate(() => { T.e.lied = false; ketteSenden(); });
  }
  // mitten im Übergang Stop: der neue Track steht komplett da, nichts bleibt hängen
  await p.evaluate(() => { T.e.stil = "Tekk"; });
  await tipp(p, "#wurf");
  await p.waitForFunction("!wurfLaeuft");
  await warte(p, 1500);
  const mitten = await T(p, "T.wechsel");
  await tipp(p, "#spiel");
  await p.waitForFunction("!T.wechsel", null, { timeout: 5000 }).catch(() => pruefe(false, "Stop mitten im Übergang: der Übergang endet nicht"));
  await warte(p, 400);
  await tipp(p, "#spiel");
  pruefe(mitten && (await pegel(p, 1200)) > 0.02, "Stop mitten im Übergang: danach spielt der neue Track nicht");
  // die Spur-Knöpfe im Klang-Fenster blitzen mit dem Ton
  await ansicht(p, "klang");
  let blitz = 0;
  for (let i = 0; i < 12 && !blitz; i++) { await warte(p, 120); blitz = await p.evaluate(() => [...document.querySelectorAll(".spuren button")].filter((b) => b.style.boxShadow).length); }
  pruefe(blitz >= 1, "Klang-Fenster: die Spur-Knöpfe blitzen nicht auf, obwohl Musik läuft");
  await ansicht(p, "raster");
  await tipp(p, "#stil");
  await tipp(p, '#blatt [data-a="wurfUrteil"][data-v="1"]');
  pruefe(await T(p, "T.wurfUrteil && T.wurfUrteil.gut === true && wurfUrteil() === true"), "„passt“ merkt sich den Wurf nicht");
  pruefe(await T(p, "Object.keys(lager('tekk.geschmack', {})).length > 0"), "die Bewertung des Wurfs wird nicht aufgehoben");
  await tipp(p, '#blatt [data-a="blattZu"]');
  // Pads auf der Live-Seite, Wurfkarte mit Übergangs-Bewertung, Zeitleiste
  await ansicht(p, "live");
  pruefe((await p.$$("#mitte .padfeld .pk")).length === 8, "Live-Seite: keine acht Pads");
  await p.evaluate(() => { window.__pads = []; window.__ton = window.ton; window.ton = (b) => { if (b.c === "pad") window.__pads.push(b); return window.__ton(b); }; });
  await p.dispatchEvent("#mitte .padfeld .pk >> nth=0", "pointerdown", { pointerId: 9, isPrimary: true });
  await p.waitForFunction("window.__pads.length > 0", null, { timeout: 4000 }).catch(() => {});
  await p.dispatchEvent("#mitte", "pointerup", { pointerId: 9, isPrimary: true });
  pruefe(await T(p, "window.__pads.length === 1 && window.__pads[0].slot === padBelegung()[0].slot"), "Pad 1 antippen spielt seinen Klang nicht");
  // Bank durchschalten: direkt über den Pads, vor und zurück, jede Bank mit acht vorhandenen Klängen
  const bank0 = await T(p, "padBank()"), bankZahl = await T(p, "T.padBaenke.length");
  pruefe(bankZahl >= 10, "weniger als zehn Pad-Bänke: " + bankZahl);
  for (let i = 0; i < bankZahl; i++) {
    pruefe(await T(p, "padBelegung().length === 8 && padBelegung().every((x) => x.kennung)"), "Pad-Bank mit fehlendem Klang: " + (await T(p, "padBank()")));
    await tipp(p, '#mitte .padkopf [aria-label="nächste Bank"]');
  }
  pruefe((await T(p, "padBank()")) === bank0, "Bank ▸ kommt nach einer Runde nicht wieder vorn an");
  await tipp(p, '#mitte .padkopf [aria-label="vorige Bank"]');
  pruefe((await T(p, "padBank()")) === (await T(p, "T.padBaenke[T.padBaenke.length - 1]")), "Bank ◂ geht nicht zurück");
  await tipp(p, '#mitte .padkopf [aria-label="nächste Bank"]');
  // Bank-Menü: Bank-Name antippen → Überbegriffe → Bank laden
  await tipp(p, '#mitte .padkopf [aria-label="Bank wählen"]');
  pruefe(await T(p, "T.blatt === 'padbank' && document.querySelectorAll('#blatt .katreihe .chip').length >= 5"), "Bank-Name antippen öffnet kein Menü mit den Überbegriffen");
  await p.screenshot({ path: `${fotos}/${name}-08b-bankmenue.png` });
  await tipp(p, '#blatt .katreihe [data-v="Nietzsche"]');
  pruefe(await T(p, "T.e.pad_bank === padKategorien().find(([k]) => k === 'Nietzsche')[1][0] && !T.blatt"), "Überbegriff antippen springt nicht gleich in seine erste Bank");
  await tipp(p, '#mitte .padkopf [aria-label="nächste Bank"]');
  pruefe(await T(p, "T.e.pad_bank === padKategorien().find(([k]) => k === 'Nietzsche')[1][1]"), "◂ ▸ schaltet danach nicht durch die Seiten der Kategorie");
  pruefe(await T(p, "!padBaenke().some((b) => /^Tao/.test(b))"), "Tao-Bänke sind noch da");
  // „Rausch & Visionen“ (Tekk-Maschine 1.28, ab 1.30 mit Rausch 4 und Visionen 6–8): Reiter im Bank-Menü, Bänke voll, Pads spielen
  await tipp(p, '#mitte .padkopf [aria-label="Bank wählen"]');
  pruefe(await T(p, "!!document.querySelector('#blatt .katreihe [data-v=\"Rausch & Visionen\"]')"), "Reiter „Rausch & Visionen“ fehlt im Bank-Menü");
  await tipp(p, '#blatt .katreihe [data-v="Rausch & Visionen"]');
  pruefe(await T(p, "(() => { const k = padKategorien().find(([n]) => n === 'Rausch & Visionen'); return !!k && k[1].length >= 14 && ['Rausch 4', 'Visionen 6', 'Visionen 7', 'Visionen 8', 'Opium 2'].every((b) => k[1].includes(b)) && T.e.pad_bank === k[1][0] && !T.blatt; })()"),
    "„Rausch & Visionen“ antippen springt nicht in die erste Rausch-Bank oder Bänke fehlen: " + JSON.stringify(await T(p, "(padKategorien().find(([n]) => n === 'Rausch & Visionen') || [])[1]")));
  for (const rb of ["Rausch 4", "Visionen 8"]) {
    await p.evaluate((b) => { T.e.pad_bank = b; zeichnen(); }, rb);
    pruefe(await T(p, "padBelegung().length === 8 && padBelegung().every((x) => x.kennung && /^frei\\/pad Lesung /.test(x.kennung) && x.slot >= 0)"), "Rausch-Bank ohne ihre acht Sätze: " + rb);
    await p.evaluate(() => { window.__pads = []; });
    await p.dispatchEvent("#mitte .padfeld .pk >> nth=4", "pointerdown", { pointerId: 13, isPrimary: true });
    await p.waitForFunction("window.__pads.length > 0", null, { timeout: 4000 }).catch(() => {});
    await p.dispatchEvent("#mitte", "pointerup", { pointerId: 13, isPrimary: true });
    pruefe(await T(p, "window.__pads.length === 1 && window.__pads[0].slot === padBelegung()[4].slot"), "Pad 5 in „" + rb + "“ spielt seinen Satz nicht");
  }
  await p.screenshot({ path: `${fotos}/${name}-08d-rausch.png` });
  // Melodie-Engine (Tekk-Maschine 1.29, melodie.py): der Würfel der App nimmt sie – Lead-Art gesetzt, Melodie-Spur „Akkord in der Leiter“ (Folgt = 3), 64 Schritte
  pruefe(await T(p, "(() => { const q = py('wuerfeln', {}, 'Psytrance', 'Klassisch', 0); return !!(q.melodie && q.melodie.art) && q.spuren[5].p.folgt === 3 && q.muster.some((m) => m && (m.tlen || [])[5] === 64); })()"),
    "Melodie-Engine (melodie.py) fehlt im Würfel der App – Würfe haben die alten Melodien");
  // Pad-Bewertungen: zählen, 2 s halten = Bewertungsfeld, + gibt einen Punkt, Ausblenden lässt ein anderes nachrücken, ☰ holt es zurück
  const k3 = await T(p, "padBelegung()[2].kennung"), n3 = await T(p, "(padBew().pads[padBelegung()[2].kennung] || {}).n | 0");
  await p.dispatchEvent("#mitte .padfeld .pk >> nth=2", "pointerdown", { pointerId: 11, isPrimary: true });
  await p.waitForFunction("T.blatt === 'padbew'", null, { timeout: 4000 }).catch(() => {});
  pruefe(await T(p, `T.blatt === 'padbew' && padBew().pads[${JSON.stringify(k3)}].n === ${n3 + 1}`), "Pad 2 s halten öffnet kein Bewertungsfeld oder zählt den Anschlag nicht");
  await p.dispatchEvent("#blatt", "pointerup", { pointerId: 11, isPrimary: true });
  await p.screenshot({ path: `${fotos}/${name}-08c-pad-bewerten.png` });
  await tipp(p, '#blatt [data-a="padBewerten"][data-v="plus"]');
  pruefe(await T(p, `padBew().pads[${JSON.stringify(k3)}].plus === 1 && !T.blatt && document.querySelectorAll('#mitte .pk .pp').length === 1`), "„+ mag ich“ gibt keinen Pluspunkt oder der Punkt fehlt auf dem Pad");
  pruefe(await T(p, "padBaenke()[0] === LIEBLINGE && padKategorien()[0][0] === LIEBLINGE"), "mit einem Pluspunkt fehlt die Bank „★ Lieblinge“");
  await p.dispatchEvent("#mitte .padfeld .pk >> nth=1", "pointerdown", { pointerId: 12, isPrimary: true });
  await p.dispatchEvent("#mitte", "pointerup", { pointerId: 12, isPrimary: true });
  await warte(p, 2300);
  pruefe(await T(p, "T.blatt !== 'padbew'"), "kurz angetippt: das Bewertungsfeld darf nicht aufgehen");
  const k2 = await T(p, "padBelegung()[1].kennung");
  await p.evaluate(() => padBewertBlatt(1));
  await tipp(p, '#blatt [data-a="padBewerten"][data-v="weg"]');
  pruefe(await T(p, `padWeg().includes(${JSON.stringify(k2)}) && padBelegung()[1].kennung && padBelegung()[1].kennung !== ${JSON.stringify(k2)}`), "Ausblenden: kein anderer Klang rückt nach");
  await p.evaluate(() => padAusgeblendetBlatt());
  await p.screenshot({ path: `${fotos}/${name}-08d-ausgeblendet.png` });
  await tipp(p, '#blatt [data-a="padZurueck"]');
  pruefe(await T(p, `!padWeg().length && padBelegung()[1].kennung === ${JSON.stringify(k2)}`), "Ausgeblendetes lässt sich nicht zurückholen");
  await p.evaluate(() => { blattZu(); T.e.pad_bank = LIEBLINGE; zeichnen(); });
  pruefe(await T(p, `padBelegung()[0].kennung === ${JSON.stringify(k3)} && padBericht().includes("--- Pads:")`), "Lieblinge-Bank spielt nicht das gemochte Pad oder der Bericht fehlt");
  await p.screenshot({ path: `${fotos}/${name}-08e-lieblinge.png` });
  await p.evaluate(() => { T.e.pad_bank = "Nietzsche 3"; zeichnen(); });
  // Stimm-Effekte: „FX“ antippen = an/aus, halten = Einstellungen (Effekt und Stärke)
  const FX = '#mitte .padkopf .fxchip';
  await p.evaluate(() => { window.__fx = []; const alt = window.ton; window.ton = (b) => { if (b && b.c === "pad_fx") window.__fx.push(b); return alt(b); }; T.e.stimm_fx_wahl = 3; T.e.stimm_fx_an = false; zeichnen(); });
  await p.dispatchEvent(FX, "pointerdown", { pointerId: 21, isPrimary: true });
  await p.dispatchEvent("#mitte", "pointerup", { pointerId: 21, isPrimary: true });
  pruefe(await T(p, "stimmFx() === 3 && window.__fx[window.__fx.length - 1].art === 3 && document.querySelector('#mitte .fxchip').classList.contains('an')"), "„FX“ antippen: der Effekt (Tief) geht nicht an");
  await p.screenshot({ path: `${fotos}/${name}-09-stimmeffekt.png` });
  await p.dispatchEvent(FX, "pointerdown", { pointerId: 22, isPrimary: true });
  await p.dispatchEvent("#mitte", "pointerup", { pointerId: 22, isPrimary: true });
  pruefe(await T(p, "stimmFx() === 0 && window.__fx[window.__fx.length - 1].art === 0"), "„FX“ nochmal antippen: der Effekt bleibt an");
  await p.dispatchEvent(FX, "pointerdown", { pointerId: 23, isPrimary: true });
  await warte(p, 700);
  pruefe(await T(p, "T.blatt === 'stimmfx' && stimmFx() === 0"), "„FX“ halten öffnet keine Effekt-Einstellungen (oder schaltet dabei um)");
  await p.dispatchEvent("#blatt", "pointerup", { pointerId: 23, isPrimary: true });
  await p.screenshot({ path: `${fotos}/${name}-09b-stimmeffekt-wahl.png` });
  await tipp(p, '#blatt [data-a="stimmFxWahl"][data-v="1"]');
  pruefe(await T(p, "T.e.stimm_fx_wahl === 1 && stimmFx() === 1"), "Effekt antippen schaltet ihn nicht gleich an");
  await tipp(p, '#blatt [data-a="stimmFxAn"]');
  pruefe(await T(p, "stimmFx() === 0"), "„Effekt ist an – antippen = aus“ schaltet nicht aus");
  await p.evaluate(() => blattZu());
  await p.evaluate(() => { T.e.stimm_fx_an = false; padSend(); });
  await p.evaluate(() => { window.ton = window.__ton; T.uebZuletzt = { art: "filter", name: "Filterfahrt", von: "Tekk", von_name: "x", nach: T.p.stil, nach_name: T.p.name }; });
  await tipp(p, "#lage");
  pruefe(!!(await p.$('#blatt [data-a="uebUrteil"]')), "Tipp auf den Namen oben öffnet keine Wurfkarte mit Übergangs-Bewertung");
  const vorTb = await T(p, "tagebuch().length");
  await tipp(p, '#blatt [data-a="uebUrteil"][data-v="1"]');
  pruefe(await T(p, `tagebuch().length === ${vorTb} + 1 && tagebuch()[tagebuch().length - 1].was === "übergang gut" && tagebuch()[tagebuch().length - 1].uebergang === "filter"`),
    "„Übergang war gut“ steht nicht im Tagebuch");
  await p.evaluate(() => { T.e.lied = true; ketteSenden(); zeichnen(); });
  pruefe(!!(await p.$("#zeitleiste")) && (await p.$$("#zeitleiste span")).length === (await T(p, "(T.p.kette || []).length")), "Lied an: keine Zeitleiste mit allen Abschnitten");
  await p.screenshot({ path: `${fotos}/${name}-live-pads.png` });
  await p.evaluate(() => { T.e.lied = false; ketteSenden(); zeichnen(); });
  await tipp(p, "#spiel");
  await warte(p, 200);
  pruefe(!(await T(p, "T.spielt")), "Stop hält nicht an");

  // ---- Raster: tippen, wischen, lange drücken ----
  console.log(`— ${name}: Raster`);
  await ansicht(p, "raster");
  await p.evaluate(() => { A.neu(); });
  await p.waitForFunction("T.p.name === 'Neu'");
  await warte(p, 200);
  const feld = hoch ? "#mitte .pad" : '#mitte .zellen[data-t="0"] .z';
  await tipp(p, `${feld} >> nth=0`);
  await tipp(p, `${feld} >> nth=4`);
  pruefe(await T(p, "!!T.p.muster[T.p.akt].spuren[0][0] && !!T.p.muster[T.p.akt].spuren[0][4]"), "Tippen setzt keinen Schritt");
  await tipp(p, `${feld} >> nth=4`);
  pruefe(await T(p, "T.p.muster[T.p.akt].spuren[0][4] === null"), "Tippen löscht den Schritt nicht");
  const a = await mitte(p, feld, 8), b = await mitte(p, feld, 11);
  await ziehen(p, a, b, 8);
  pruefe(await T(p, "[8,9,10,11].every(i => T.p.muster[T.p.akt].spuren[0][i])"), "Wischen setzt nicht mehrere Schritte");
  await ziehen(p, b, a, 8);
  pruefe(await T(p, "[8,9,10,11].every(i => !T.p.muster[T.p.akt].spuren[0][i])"), "Wischen löscht nicht mehrere Schritte");
  const c = await mitte(p, feld, 0);
  await p.mouse.move(c.x, c.y); await p.mouse.down(); await warte(p, 600); await p.mouse.up();
  pruefe(await T(p, "T.blatt") === "schritt", "Lange drücken öffnet den Schritt nicht");
  const r1 = await mitte(p, '#blatt [data-r="s:vel"]');
  await ziehen(p, { x: r1.b.x + 20, y: r1.y }, { x: r1.b.x + r1.b.width - 4, y: r1.y });
  pruefe(await T(p, "T.p.muster[T.p.akt].spuren[0][0][0]") >= 120, "Anschlag-Regler wirkt nicht");
  await tipp(p, '#blatt [data-a="schrittWirbel"][data-v="3"]');
  pruefe(await T(p, "T.p.muster[T.p.akt].spuren[0][0][4]") === 3, "Wirbel wirkt nicht");
  await p.screenshot({ path: `${fotos}/${name}-02-schritt.png` });
  await tipp(p, '#blatt [data-a="blattZu"]');
  // Synth-Spur: Ton wählen
  await tipp(p, '#mitte .sn[data-v="5"]');
  const feld5 = hoch ? "#mitte .pad" : '#mitte .zellen[data-t="5"] .z';
  const d = await mitte(p, feld5, 2);
  await p.mouse.move(d.x, d.y); await p.mouse.down(); await warte(p, 600); await p.mouse.up();
  pruefe(await T(p, "T.blatt") === "schritt" && await T(p, "T.spur") === 5, "Schritt-Blatt der Synth-Spur fehlt");
  await tipp(p, "#blatt .toene button >> nth=3");
  pruefe(await T(p, "T.p.muster[T.p.akt].spuren[5][2][1]") !== 0, "Ton wählen wirkt nicht");
  await tipp(p, '#blatt [data-a="blattZu"]');
  // Bauen: Figur, Drehen, Dichte, Spur würfeln
  if (!hoch) await tipp(p, '[data-a="bauenBlatt"]');
  await tipp(p, '[data-a="figur"][data-v="1"] >> nth=0');
  pruefe(await T(p, "T.p.muster[T.p.akt].spuren[5].some(s => s)"), "Figur schreibt nichts");
  await tipp(p, '[data-a="spurWuerfeln"] >> nth=0');
  await tipp(p, '[data-a="drehen"][data-v="1"] >> nth=0');
  await tipp(p, '[data-a="taktKopieren"] >> nth=0');
  if (!hoch) await tipp(p, '#blatt [data-a="blattZu"]');
  const laengeTipp = async (n) => {                             // quer liegt die Länge im Blatt „Bauen“
    if (!hoch) await tipp(p, '[data-a="bauenBlatt"]');
    await tipp(p, `[data-a="musterLaenge"][data-v="${n}"]`);
    if (!hoch) await tipp(p, '#blatt [data-a="blattZu"]');
  };
  await laengeTipp(64);
  pruefe(await T(p, "T.p.muster[T.p.akt].len") === 64, "Länge ändern wirkt nicht");
  await tipp(p, '[data-a="seite"][data-v="3"]');
  await laengeTipp(32);
  pruefe(await T(p, "T.seite") <= 1, "Seite bleibt hinter dem Musterende stehen");
  await tipp(p, "#rueck");
  await warte(p, 200);
  pruefe(await T(p, "T.p.muster[T.p.akt].len") === 64, "Rückgängig holt die Länge nicht zurück");

  // ---- Klang: Regal, Synth, Regler ----
  console.log(`— ${name}: Klang`);
  await p.evaluate(() => { A.werk({ dataset: { v: "Hüpfburg" } }); });
  await p.waitForFunction("T.p.name === 'Hüpfburg'");
  await warte(p, 300);
  await ansicht(p, "klang");
  await tipp(p, '#mitte .spuren [data-v="1"]');
  await tipp(p, '[data-a="regal"]');
  pruefe(await T(p, "T.blatt") === "regal", "Regal öffnet nicht");
  const faecher = await T(p, "T.info.faecher.length");
  for (let i = 0; i < faecher; i++) {
    await tipp(p, `#blatt [data-a="regalFach"][data-v="${i}"]`);
    const n = await p.locator("#blatt .regal button").count();
    await tipp(p, `#blatt .regal button >> nth=${Math.floor(zufall() * n)}`);
    await warte(p, 120);
  }
  await p.screenshot({ path: `${fotos}/${name}-03-regal.png` });
  await tipp(p, '#blatt [data-a="blattZu"]');
  pruefe(await T(p, "T.p.spuren[1].p.typ") === 0 && /^(fx\/|frei\/fx |frei\/pad )/.test(await T(p, "klangKennung(1)")), "Klang aus dem Regal nicht übernommen");
  await tipp(p, '[data-a="regal"]');
  await tipp(p, '#blatt [data-a="regalFach"][data-v="0"]');
  await tipp(p, "#blatt .regal button >> nth=4");
  await tipp(p, '#blatt [data-a="blattZu"]');
  pruefe(await T(p, "T.p.spuren[1].p.typ") === 1, "Synth-Klang nicht übernommen");
  const r2 = await mitte(p, '#mitte [data-r="p:cut"]');
  await ziehen(p, { x: r2.b.x + 10, y: r2.y }, { x: r2.b.x + r2.b.width * 0.9, y: r2.y });
  pruefe(Math.abs(await T(p, "T.p.spuren[1].p.cut") - 0.9) < 0.06, "Filter-Regler wirkt nicht");
  await p.mouse.click(r2.b.x + r2.b.width * 0.25, r2.y);
  pruefe(Math.abs(await T(p, "T.p.spuren[1].p.cut") - 0.25) < 0.04, "Antippen des Reglers wirkt nicht");
  await tipp(p, '[data-a="typWechsel"]');
  await tipp(p, '[data-a="typWechsel"]');
  await p.screenshot({ path: `${fotos}/${name}-04-klang.png` });
  await tipp(p, '#mitte .spuren [data-v="2"]');
  const altHat = await T(p, "T.p.spuren[2].eigen || T.p.spuren[2].p.sample");
  await tipp(p, '[data-a="daumen"][data-v="0"]');
  pruefe(await T(p, "T.p.spuren[2].eigen || T.p.spuren[2].p.sample") !== altHat, "„raus“ tauscht den Klang nicht");
  pruefe(await T(p, "lager('tekk.geschmack', {raus: []}).raus.length") === 1, "Bewertung wird nicht aufgehoben");

  // ---- Mischer ----
  console.log(`— ${name}: Mischer`);
  await ansicht(p, "mischer");
  const f1 = await mitte(p, '#mitte [data-r="p:0:vol"]');
  await ziehen(p, { x: f1.x, y: f1.y }, { x: f1.x, y: f1.b.y + f1.b.height + 60 });
  pruefe(await T(p, "T.p.spuren[0].p.vol") < 0.2, "Fader wirkt nicht");
  await tipp(p, '#mitte [data-a="stumm"][data-v="3"]');
  await tipp(p, '#mitte [data-a="solo"][data-v="4"]');
  pruefe(await T(p, "T.p.spuren[3].p.mute") === 1 && await T(p, "T.solo") === 16, "Stumm/Solo wirken nicht");
  await tipp(p, '[data-a="szSpeichern"]');
  await tipp(p, '[data-a="szene"][data-v="2"]');
  pruefe(await T(p, "T.p.szenen[2]") === 8, "Szene nicht gespeichert");
  await tipp(p, '[data-a="alleLaut"]');
  await tipp(p, '[data-a="szene"][data-v="2"]');
  pruefe(await T(p, "T.p.spuren[3].p.mute") === 1, "Szene nicht abgerufen");
  for (const k of ["pan", "cut", "dly", "rev", "sc", "fx2", "drive", "vol"]) await tipp(p, `[data-a="bank"][data-v="${k}"]`);
  await tipp(p, '[data-a="alleLaut"]');
  await p.screenshot({ path: `${fotos}/${name}-05-mischer.png` });

  // ---- Muster, Lied-Kette, Übergang ----
  console.log(`— ${name}: Muster`);
  await ansicht(p, "live");
  await tipp(p, "#spiel");
  await warte(p, 300);
  await tipp(p, '#mitte [data-a="muster"][data-v="2"]');
  pruefe(await T(p, "T.p.akt") === 2, "Muster nicht gewählt");
  await p.waitForFunction("T.lauf === 2", null, { timeout: 6000 }).catch(() => pruefe(false, "Muster wechselt nicht im Takt"));
  await tipp(p, '[data-a="musterKopie"]');
  await tipp(p, '[data-a="variation"]');
  pruefe(await T(p, "T.p.muster.filter(m => m.spuren.some(s => s.some(x => x))).length") === 10, "Kopie/Variation legen nichts an");
  await tipp(p, '[data-a="grundton"][data-v="7"]');
  await tipp(p, '[data-a="skala"][data-v="Phrygisch"]');
  await warte(p, 200);
  pruefe(await T(p, "T.p.grundton") === 7 && await T(p, "T.p.skala") === "Phrygisch", "Tonart wirkt nicht");
  await tipp(p, '[data-a="akkN"][data-v="3"]');
  await tipp(p, '[data-a="akk"][data-v="1"][data-d="1"]');
  pruefe(await T(p, "T.p.akkorde.n") === 3 && await T(p, "T.p.akkorde.stufen[1]") !== 0, "Akkordfolge wirkt nicht");
  await tipp(p, '[data-a="uebergang"]');
  await warte(p, 150);
  pruefe(await T(p, "T.z[42]") > 0, "Übergang startet nicht");
  await tipp(p, '[data-a="uebergang"]');
  await warte(p, 150);
  pruefe(await T(p, "T.z[42]") === 0, "Übergang bricht nicht ab");
  await tipp(p, "#spiel");
  await warte(p, 150);
  // Lied-Kette: zwei kurze Einträge, die Maschine geht von selbst weiter
  await p.evaluate(() => { T.p.kette = [0, 1]; T.p.kette_n = [1, 1]; T.p.g.bpm = 240; ton({ c: "g", k: "bpm", v: 240 }); });
  await tipp(p, '[data-a="lied"]');
  await tipp(p, "#spiel");
  await p.waitForFunction("T.lauf === 0 && T.spielt", null, { timeout: 3000 }).catch(() => pruefe(false, "Lied-Kette beginnt nicht vorn"));
  await p.waitForFunction("T.lauf === 1", null, { timeout: 12000 }).catch(() => pruefe(false, "Lied-Kette geht nicht weiter"));
  pruefe(await T(p, "T.p.akt") === 1 || (await warte(p, 200), await T(p, "T.p.akt")) === 1, "das Bild folgt der Lied-Kette nicht");
  await p.screenshot({ path: `${fotos}/${name}-06-muster.png` });
  await tipp(p, '[data-a="lied"]');

  // ---- Live ----
  console.log(`— ${name}: Live`);
  await ansicht(p, "live");
  await p.evaluate(() => { T.e.live_pads = false; zeichnen(); });   // (Filterfeld und alle acht Flächen)
  for (const k of ["fill", "build", "stutter", "break", "drums", "melodie", "echo", "sprung"]) {
    const m = await mitte(p, `[data-h="${k}"]`);
    await p.mouse.move(m.x, m.y); await p.mouse.down(); await warte(p, 120);
    pruefe(await T(p, `!!T.live["${k}"]`), `Fläche ${k} hält nicht`);
    await p.mouse.up(); await warte(p, 40);
    pruefe(!(await T(p, `!!T.live["${k}"]`)), `Fläche ${k} lässt nicht los`);
  }
  const xy = await mitte(p, "#xy");
  await ziehen(p, { x: xy.b.x + 20, y: xy.y }, { x: xy.b.x + xy.b.width - 20, y: xy.b.y + 20 }, 10);
  pruefe(await T(p, "T.p.g.filter") === 0.5, "Das Filterfeld verstellt den Grundwert, obwohl nichts einrastet");
  await tipp(p, '[data-a="halten"]');
  await tipp(p, '[data-h="fill"]');
  pruefe(await T(p, "!!T.live.fill"), "Einrasten wirkt nicht");
  await tipp(p, '[data-a="halten"]');
  pruefe(!(await T(p, "!!T.live.fill")), "Einrasten lässt nicht los");
  const r3 = await mitte(p, '#mitte [data-r="g:dly_fb"]');
  await ziehen(p, { x: r3.b.x + 10, y: r3.y }, { x: r3.b.x + r3.b.width * 0.5, y: r3.y });
  pruefe(Math.abs(await T(p, "T.p.g.dly_fb") - 0.46) < 0.05, "Delay-Regler wirkt nicht");
  await p.screenshot({ path: `${fotos}/${name}-07-live.png` });
  pruefe((await pegel(p, 500)) > 0.02, "kein Ton mehr nach den Live-Flächen");
  await tipp(p, "#spiel");

  // ---- Tempo, Würfel-Blatt, Menü: Speichern, Laden, Löschen, Datei ----
  console.log(`— ${name}: Blätter`);
  await tipp(p, "#tempo");
  await tipp(p, '#blatt [data-a="bpm"][data-v="5"]');
  for (let i = 0; i < 4; i++) { await tipp(p, '#blatt [data-a="tippen"]'); await warte(p, 400); }
  const bpm = await T(p, "T.p.g.bpm");
  pruefe(bpm > 120 && bpm < 150, `Tempo tippen ergibt ${bpm}`);
  await tipp(p, '#blatt [data-a="metronom"]');
  await tipp(p, '#blatt [data-a="metronom"]');
  await tipp(p, '#blatt [data-a="blattZu"]');
  await tipp(p, "#stil");
  await tipp(p, '#blatt [data-a="stil"][data-v="Dub"]');
  await tipp(p, '#blatt [data-a="art"][data-v="Orchester"]');
  await tipp(p, '#blatt [data-a="fest"][data-v="0"]');
  await p.screenshot({ path: `${fotos}/${name}-08-wuerfel.png` });
  const kick = await T(p, "JSON.stringify(T.p.spuren[0])");
  await tipp(p, '#blatt [data-a="wuerfeln"]');
  await p.waitForFunction("!wurfLaeuft");
  pruefe(await T(p, "T.p.stil") === "Dub", "Würfeln aus dem Blatt wirkt nicht");
  pruefe(await T(p, "JSON.stringify(T.p.spuren[0])") === kick, "Festgehaltene Spur wurde mitgewürfelt");
  // Tempo-Ziel: frei → Dub würfelt sein Tempo; Ziel 111 → jeder Wurf in 111 BPM
  await p.evaluate(() => { T.e.wurf_bpm = 111; T.e.wurf_bpm_fest = 111; wurfBlatt(); });
  pruefe(await T(p, "wurfBpmText() === '111 BPM' && !!document.querySelector('#blatt [data-a=\"wurfBpm\"]') || wurfBpmText() === '111 BPM'"), "Tempo-Ziel fehlt im Würfel-Blatt");
  await tipp(p, '#blatt [data-a="wuerfeln"]');
  await p.waitForFunction("!wurfLaeuft");
  pruefe(await T(p, "T.p.g.bpm === 111"), "Mit Tempo-Ziel 111 kommt der Wurf nicht in 111 BPM");
  await p.evaluate(() => { T.e.wurf_bpm = 280; T.e.wurf_bpm_fest = 280; wurfBlatt(); });
  await tipp(p, '#blatt [data-a="wuerfeln"]');
  await p.waitForFunction("!wurfLaeuft");
  pruefe(await T(p, "T.p.g.bpm === 280 && T.p.tempo_stufe > 0"), "Ziel 280: Wurf nicht für 280 BPM gerechnet");
  pruefe(await T(p, "window.gansWerk === null || window.gansWerk === undefined || typeof window.gansWerk === 'object'"), "Ladebild-Faden");
  await p.evaluate(() => { T.e.wurf_bpm = 0; wurfBlatt(); });
  await tipp(p, '#blatt [data-a="blattZu"]');
  await tipp(p, "#mehr");
  await tipp(p, '#blatt [data-a="speichern"]');
  const datei = await T(p, "T.p.datei");
  pruefe(!!datei && (await T(p, "projektListe().length")) === 1, "Speichern legt nichts an");
  await p.screenshot({ path: `${fotos}/${name}-09-menue.png` });
  await tipp(p, '#blatt [data-a="neu"]');
  await tipp(p, "#mehr");
  await tipp(p, '#blatt [data-a="laden"]');
  await warte(p, 300);
  pruefe(await T(p, "T.p.stil") === "Dub" && await T(p, "T.p.datei") === datei, "Laden holt das Projekt nicht zurück");
  await tipp(p, "#mehr");
  await tipp(p, '#blatt [data-a="loeschen"]');
  pruefe((await T(p, "projektListe().length")) === 0, "Löschen wirkt nicht");
  await tipp(p, '#blatt [data-a="zurueckholen"]');
  pruefe((await T(p, "projektListe().length")) === 1, "Zurückholen wirkt nicht");
  await tipp(p, '#blatt [data-a="blattZu"]');
  // ---- Bewertungen hochladen: Tagebuch auf dem Gerät, mit Repository + Schlüssel geht es nach GitHub (hier: abgefangen) ----
  {
    const hoch = [];
    let antwort = 201;
    await p.route("https://api.github.com/**", (r) => { hoch.push({ url: r.request().url(), art: r.request().method(), kopf: r.request().headers(), daten: r.request().postDataJSON() }); r.fulfill({ status: antwort, contentType: "application/json", body: "{}" }); });
    const vorher = await T(p, "tagebuch().length");
    await tipp(p, "#stil");
    await tipp(p, '#blatt [data-a="wurfUrteil"][data-v="1"]');
    await tipp(p, '#blatt [data-a="blattZu"]');
    const e = await T(p, "tagebuch().slice(-1)[0]");
    // (ab 1.63: hinter den acht Spuren steht ein neunter Eintrag – der eigene Klang der zweiten Stimme, „“ wenn sie keinen hat)
    pruefe((await T(p, "tagebuch().length")) === vorher + 1 && e.was === "wurf gut" && e.stil === "Dub" && "bau" in e && "form" in e
      && e.klaenge.length === 9 && "zweit" in e,
      "Bewertung steht nicht mit Stil, Bauart, Liedform und Klängen im Tagebuch: " + JSON.stringify(e).slice(0, 160));
    await p.evaluate(() => bewertungenSenden(false));
    await warte(p, 300);
    pruefe(hoch.length === 0, "Ohne Schlüssel wurde trotzdem etwas hochgeladen");
    await tipp(p, "#mehr");
    await tipp(p, '#blatt [data-a="klapp"][data-v="menue:teilen"]');
    pruefe((await p.locator("#teilen-repo").inputValue()) === "gansklebrig/tekkdiagnose", "Das Repository ist nicht vorbelegt");
    await p.locator("#teilen-token").fill("github_pat_PROBE");
    await p.locator("#teilen-token").dispatchEvent("change");
    await p.screenshot({ path: `${fotos}/${name}-09b-bewertungen.png` });
    await tipp(p, '#blatt [data-a="teilenJetzt"]');
    await warte(p, 500);
    const h = hoch[0] || { url: "", kopf: {}, daten: {} };
    const text = Buffer.from((h.daten || {}).content || "", "base64").toString("utf8");
    pruefe(hoch.length === 1 && h.art === "PUT" && /repos\/gansklebrig\/tekkdiagnose\/contents\/tekk-handy\/.*_bewertungen_[a-z0-9]+\.txt$/.test(h.url) && h.kopf.authorization === "Bearer github_pat_PROBE",
      "Hochladen: falsche Adresse oder falscher Schlüssel: " + h.url);
    pruefe(text.includes('"was":"wurf gut"') && text.includes("--- Stand (geschmack.json) ---") && text.includes('"bau"') && !text.includes("github_pat"), "Hochladen: im Bericht fehlen die Bewertungen");
    pruefe((await T(p, "teilen().gesendet")) === vorher + 1 && /hochgeladen/.test(await p.locator("#teilen-stand").innerText()), "Hochladen: der Stand wird nicht gemerkt");
    await tipp(p, '#blatt [data-a="teilenJetzt"]');
    await warte(p, 400);
    antwort = 401;
    window_probe401 = true;
    await p.evaluate(() => tagebuchMerken({ zeit: "probe", was: "klang gut" }));
    await tipp(p, '#blatt [data-a="teilenJetzt"]');
    await warte(p, 500);
    pruefe(/Schlüssel falsch/.test(await p.locator("#teilen-stand").innerText()) && (await T(p, "teilen().gesendet")) === vorher + 1, "Hochladen: ein abgelehnter Schlüssel wird nicht gemeldet – oder die Bewertungen gelten trotzdem als gesendet");
    await p.evaluate(() => { const s = teilen(); s.token = ""; s.stand = ""; lagern("tekk.teilen", s); });
    await p.unroute("https://api.github.com/**");
    window_probe401 = false;
    await tipp(p, '#blatt [data-a="blattZu"]');
  }
  const text = await T(p, "projektText()");
  pruefe(JSON.parse(text).muster.length === 16, "Datei-Format stimmt nicht");
  await p.evaluate(() => A.neu());
  await p.evaluate((t) => window.tekkImport(t), text);
  await warte(p, 300);
  pruefe(await T(p, "T.p.stil") === "Dub", "Datei laden wirkt nicht");
  await p.evaluate(() => window.tekkImport("{kaputt"));
  pruefe(await T(p, "T.p.stil") === "Dub", "Eine kaputte Datei zerstört das Projekt");
  // ---- Update aus der App (die Android-Hülle ist hier nachgestellt) ----
  await p.evaluate(() => {
    const st = { installiert: "1.2.7", neu: "", neuerungen: "", groesse: -1, bereit: false, angefangen: 0, laeuft: "", fortschritt: -1, fehler: "", reste: 0, resteBytes: 0, auto: true, vorladen: true, gesucht: 1, liegt: false };
    window.__upd = st; window.__rufe = [];
    window.Android = { updateStand: () => JSON.stringify(st), updateSuchen: () => __rufe.push("suchen"), updateStarten: () => __rufe.push("starten"), downloadsOeffnen: () => __rufe.push("downloads"),
      updateAufraeumen: () => { __rufe.push("aufraeumen"); st.reste = 0; }, updateEinstellen: (w, an) => { st[w] = an; window.tekkUpdate(st); } };
  });
  await tipp(p, "#mehr");
  pruefe((await p.locator("#blatt").innerText()).includes("Version 1.2.7 · aktuell"), "Update: zeigt die installierte Version nicht");
  await tipp(p, '#blatt [data-a="updateSuchen"]');
  await p.evaluate(() => { Object.assign(__upd, { neu: "1.2.9", groesse: 26214400, reste: 2, resteBytes: 31457280 }); window.tekkUpdate(__upd); });
  pruefe((await p.locator("#blatt").innerText()).includes("Version 1.2.9 ist da") && await p.locator('#blatt [data-a="updateStarten"]').innerText() === "Neue Fassung holen (25 MB)", "Update: neue Version wird nicht angeboten");
  pruefe(await p.locator("#mehr.neu").count() === 1, "Update: kein Punkt am Menü-Knopf");
  await p.evaluate(() => { Object.assign(__upd, { angefangen: 13107200 }); window.tekkUpdate(__upd); });
  pruefe(await p.locator('#blatt [data-a="updateStarten"]').innerText() === "Download fortsetzen (50 %)", "Update: abgebrochener Download wird nicht erkannt");
  await p.evaluate(() => { Object.assign(__upd, { angefangen: 0, bereit: true }); window.tekkUpdate(__upd); });
  pruefe(await p.locator('#blatt [data-a="updateStarten"]').innerText() === "Bereitlegen", "Update: fertig geladene Version wird nicht zum Bereitlegen angeboten");
  // ab 1.74: die App installiert nichts mehr selbst – sie legt die Fassung in „Downloads“, dort wird sie angetippt
  await p.evaluate(() => { Object.assign(__upd, { liegt: true }); window.tekkUpdate(__upd); });
  pruefe(await p.locator('#blatt [data-a="downloadsOeffnen"]').innerText() === "Downloads öffnen"
    && (await p.locator("#blatt").innerText()).includes("in „Downloads“"), "Update: bereitgelegte Fassung wird nicht gezeigt");
  pruefe(await p.locator('#blatt [data-a="updateStarten"]').count() === 0, "Update: es wird noch selbst installiert");
  await p.evaluate(() => { Object.assign(__upd, { liegt: false, bereit: true }); window.tekkUpdate(__upd); });
  await tipp(p, '#blatt [data-a="updateStarten"]');
  await p.evaluate(() => { Object.assign(__upd, { laeuft: "Wird geladen …", fortschritt: 0.4 }); window.tekkUpdate(__upd); __upd.fortschritt = 0.6; window.tekkUpdate(__upd); });
  pruefe(await p.locator("#upd-balken").evaluate((el) => el.style.width) === "60%", "Update: der Fortschritt bewegt sich nicht");
  await p.evaluate(() => { Object.assign(__upd, { laeuft: "", fortschritt: -1, fehler: "Download unterbrochen" }); window.tekkUpdate(__upd); });
  pruefe((await p.locator("#blatt").innerText()).includes("Download unterbrochen"), "Update: Fehler wird nicht gezeigt");
  await p.evaluate(() => { T.alleAuf = true; blattNeu(); });
  await tipp(p, '#blatt [data-a="updateAufraeumen"]');
  await tipp(p, '#blatt [data-a="updateEin"][data-v="vorladen"]');
  pruefe(await T(p, "__rufe.join()") === "suchen,starten,aufraeumen" && await T(p, "__upd.vorladen") === false, "Update: Knöpfe erreichen die Hülle nicht");
  await p.evaluate(() => { delete window.Android; T.upd = null; });
  await tipp(p, '#blatt [data-a="blattZu"]');
  // Zurück-Taste des Handys
  await tipp(p, "#mehr");
  pruefe(await T(p, "window.tekkZurueck()") === true && await T(p, "T.blatt") === null, "Zurück schließt das Blatt nicht");
  await ansicht(p, "live");
  pruefe(await T(p, "window.tekkZurueck()") === true && await T(p, "T.ansicht") === "raster", "Zurück führt nicht zum Raster");
  pruefe(await T(p, "window.tekkZurueck()") === false, "Zurück im Raster muss die App verlassen dürfen");

  // ---- der Stand überlebt einen Neustart ----
  await p.evaluate(() => sichern());
  const vorher = await T(p, "JSON.stringify(py('packen', T.p))");
  await p.reload();
  await p.waitForFunction("window.tekkBereit || window.tekkFehler", null, { timeout: 180000 });
  pruefe(await T(p, "JSON.stringify(py('packen', T.p))") === vorher, "Nach dem Neustart ist der Track nicht derselbe");
}

async function zufallstest(p, name, n) {
  console.log(`— ${name}: Zufallstest (${n} Eingaben)`);
  await p.evaluate(() => { T.alleAuf = false; T.auf = {}; });    // wie im Alltag: zugeklappt, der Zufall klappt selbst auf
  const groesse = p.viewportSize();
  await tipp(p, "#spiel");
  for (let i = 0; i < n; i++) {
    const w = zufall();
    try {
      if (w < 0.08) await ansicht(p, ["raster", "klang", "mischer", "live", "radio"][Math.floor(zufall() * 5)]);
      else if (w < 0.6) {                                        // irgendeinen sichtbaren Knopf, Regler oder ein Kästchen antippen
        const ziele = await p.$$("[data-a]:visible, .z:visible, .pad:visible, .rg:visible, [data-h]:visible");
        if (ziele.length) {
          const el = ziele[Math.floor(zufall() * ziele.length)];
          const a = await el.getAttribute("data-a");
          if (a === "exportieren" || a === "importieren") continue;
          await el.click({ timeout: 1500, force: true, position: undefined }).catch(() => {});
        }
      } else if (w < 0.85) {                                     // irgendwo ziehen (Regler, Fader, Raster, Filterfeld)
        const a = { x: 10 + zufall() * (groesse.width - 20), y: 60 + zufall() * (groesse.height - 130) };
        const b = { x: grenze(a.x + (zufall() - 0.5) * 300, 2, groesse.width - 2), y: grenze(a.y + (zufall() - 0.5) * 200, 2, groesse.height - 2) };
        await ziehen(p, a, b, 4);
      } else if (w < 0.92) {                                     // lange drücken
        const a = { x: 10 + zufall() * (groesse.width - 20), y: 60 + zufall() * (groesse.height - 130) };
        await p.mouse.move(a.x, a.y); await p.mouse.down(); await warte(p, 450); await p.mouse.up();
      } else if (w < 0.96) await p.evaluate(() => window.tekkZurueck());
      else await tipp(p, zufall() < 0.5 ? "#wurf" : "#rueck").catch(() => {});
    } catch (e) { if (!/Timeout|not visible|detached|intercepts/.test(String(e))) throw e; }
    if (i % 250 === 249) {
      await p.waitForFunction("!wurfLaeuft", null, { timeout: 20000 });
      const lage = await p.evaluate(() => ({ ctx: ctx.state, heil: T.z[40], ok: !!(T.p && T.p.muster.length === 16 && T.p.spuren.length === 8), klaenge: T.z[44], zeit: ctx.currentTime }));
      pruefe(lage.ctx === "running" && lage.ok, `Zufallstest (${i + 1}): die App steht nicht mehr richtig (${JSON.stringify(lage)})`);
      pruefe(lage.heil === 0, `Zufallstest (${i + 1}): der Kern musste sich zurücksetzen`);
      pruefe(lage.klaenge <= 120, `Zufallstest (${i + 1}): ${lage.klaenge} Klänge im Speicher – das Aufräumen greift nicht`);
    }
  }
  // danach muss alles noch gehen: Blatt zu, würfeln, spielen, Ton da
  await p.evaluate(() => { while (window.tekkZurueck()); T.e.stil = "Tekk"; T.e.art = "Klassisch"; T.e.im_takt = false; T.e.halten = false; liveAus(); T.solo = 0; });
  await p.waitForFunction("!wurfLaeuft", null, { timeout: 20000 });
  await tipp(p, "#wurf");
  await p.waitForFunction("!wurfLaeuft", null, { timeout: 20000 });
  if (!(await T(p, "T.spielt"))) await tipp(p, "#spiel");
  await p.evaluate(() => { ton({ c: "g", k: "vol", v: 0.8 }); ton({ c: "g", k: "solomask", v: 0 }); });
  const sp = await pegel(p, 900);
  pruefe(sp > 0.02, `nach dem Zufallstest kein Ton (Pegel ${sp.toFixed(4)})`);
  await p.screenshot({ path: `${fotos}/${name}-10-nach-zufall.png` });
}
const grenze = (v, a, b) => Math.max(a, Math.min(b, v));

/* Ruhebild „Teich mit Soundsystem“ (ruhe.js): erscheint nach der eingestellten Zeit, zeichnet mit und ohne Musik (Bildschirmfotos),
   misst die Zeichenzeit, kein Blau, die erste Berührung holt nur zurück, Einstellung im Menü, Zufall ohne Sackgasse. */
async function ruhebild(p, name) {
  console.log(`— ${name}: Ruhebild`);
  const einschlafen = () => p.evaluate(() => { window.TEKK_RUHE_TEST = true; tekkRuhe.letzteEingabe = performance.now() - 1e6; tekkRuhe.pruefen(); return tekkRuhe.an; });
  await p.evaluate(() => { while (window.tekkZurueck()); });
  pruefe(await T(p, "(() => { const v = T.e.ruhebild; delete T.e.ruhebild; const ok = tekkRuhe.text() === '45 s' && tekkRuhe.sek() === 0; T.e.ruhebild = 20; return ok; })()"), "Ruhebild: Standard ist nicht 45 s");
  pruefe(await T(p, "tekkRuhe.letzteEingabe = performance.now() - 1e6, tekkRuhe.pruefen(), !tekkRuhe.an"), "Ruhebild: in automatischen Tests nur auf Wunsch");
  if (!(await T(p, "T.spielt"))) await tipp(p, "#spiel");
  await warte(p, 600);
  pruefe(await einschlafen(), "Ruhebild erscheint nicht nach der Zeit ohne Berührung");
  await warte(p, 1500);
  pruefe(await T(p, "!document.getElementById('ruhe').hidden && document.getElementById('ruhe').width > 100"), "Ruhebild ist nicht zu sehen");
  pruefe(await T(p, "tekkRuhe.bild.pegel > 0.05"), "Ruhebild hört die Musik nicht (Pegel aus dem Web-Ton)");
  await p.screenshot({ path: `${fotos}/${name}-11-ruhebild-musik.png` });
  const mess = await p.evaluate(() => {
    const c = document.getElementById("ruhe"), g = c.getContext("2d"), rb = tekkRuhe.bild;
    const t0 = performance.now();
    for (let i = 0; i < 30; i++) rb.zeichnen(g, c.width, c.height, performance.now() / 1000 + i * 0.1, T.z);
    const ms = (performance.now() - t0) / 30;
    const d = g.getImageData(0, 0, c.width, c.height).data;
    let blau = 0;
    for (let i = 0; i < d.length; i += 16) if (d[i + 2] > d[i] + 12 && d[i + 2] > d[i + 1] + 12) blau++;
    return { ms, blau: blau / (d.length / 16) };
  });
  pruefe(mess.ms < 40, `Ruhebild: ${mess.ms.toFixed(1)} ms je Bild (Grenze 40 ms)`);
  console.log(`  Ruhebild: ${mess.ms.toFixed(1)} ms je Bild, Blau-Anteil ${mess.blau}`);
  pruefe(mess.blau < 0.0005, "Ruhebild enthält Blau");
  // erste Berührung: genau auf den Start/Stop-Knopf – darf nur wecken
  // (über dem Würfel-Knopf der App: über Start/Stop liegen im Ruhebild jetzt dessen eigene Play/Stop-Flächen, ab 1.49)
  const knopf = await mitte(p, "#spiel"), wurfK = await mitte(p, "#wurf");
  const vor = await T(p, "JSON.stringify([T.spielt, T.ansicht, !!T.blatt, T.p.name, T.p.saat])");
  await p.mouse.click(wurfK.x, wurfK.y);
  await warte(p, 400);
  pruefe(await T(p, "!tekkRuhe.an && document.getElementById('ruhe').hidden"), "Ruhebild: die erste Berührung holt nicht zurück");
  pruefe(await T(p, "JSON.stringify([T.spielt, T.ansicht, !!T.blatt, T.p.name, T.p.saat])") === vor, "Ruhebild: die erste Berührung hat etwas ausgelöst");
  await p.touchscreen.tap(knopf.x, knopf.y);
  await warte(p, 300);
  pruefe(await T(p, "T.spielt") === false, "nach dem Wecken wirkt der Knopf wieder");
  await warte(p, 400);
  await einschlafen();
  const name2 = await T(p, "T.p.name + '|' + T.p.saat");
  await p.touchscreen.tap(wurfK.x, wurfK.y);
  await warte(p, 300);
  pruefe(await T(p, "!tekkRuhe.an && T.spielt === false") && name2 === await T(p, "T.p.name + '|' + T.p.saat"), "Ruhebild: Fingertipp weckt nicht oder löst etwas aus");
  await einschlafen();
  await warte(p, 1200);
  await p.screenshot({ path: `${fotos}/${name}-12-ruhebild-still.png` });
  await p.mouse.click(30, p.viewportSize().height - 30);   // (oben links liegen im Ruhebild Play und Stop)
  await warte(p, 200);
  // Einstellung im Menü
  await tipp(p, "#mehr");
  pruefe(await p.locator('#blatt [data-a="ruheNach"]').count() === 5, "Menü: „Ruhebild nach“ fehlt");
  await tipp(p, '#blatt [data-a="ruheNach"][data-v="0"]');
  pruefe(await T(p, "T.e.ruhebild === 0 && JSON.parse(localStorage.getItem('tekk.e')).ruhebild === 0"), "Ruhebild „nie“ wird nicht gespeichert");
  await p.evaluate(() => { while (window.tekkZurueck()); });
  pruefe(!(await einschlafen()), "Ruhebild „nie“: es kommt trotzdem");
  await tipp(p, "#mehr");
  await tipp(p, '#blatt [data-a="ruheNach"][data-v="90"]');
  pruefe(await T(p, "tekkRuhe.text() === '1½ min'"), "Ruhebild 1½ min lässt sich nicht wählen");
  await p.evaluate(() => { while (window.tekkZurueck()); });
  // Zufall: kommt und geht, nie eine Sackgasse
  let sack = 0;
  const g = p.viewportSize();
  for (let i = 0; i < 25; i++) {
    await einschlafen();
    const x = 5 + zufall() * (g.width - 10), y = 5 + zufall() * (g.height - 10);
    const w = zufall();
    if (w < 0.5) await p.touchscreen.tap(x, y); else if (w < 0.8) await p.mouse.click(x, y); else await ziehen(p, { x, y }, { x: x / 2, y: y / 2 }, 3);
    await warte(p, 60);
    if (await T(p, `tekkRuhe.an && !tekkRuhe.treffer(${x}, ${y})`)) sack++;   // (Würfel, Play, Stop lassen das Ruhebild mit Absicht stehen)
    if (await T(p, "tekkRuhe.an")) await p.mouse.click(g.width / 2, g.height - 30);
    await warte(p, 60);
    await p.evaluate(() => { while (window.tekkZurueck()); });
  }
  pruefe(sack === 0, `Ruhebild: ${sack} Sackgassen im Zufall`);
  await p.evaluate(() => { T.e.ruhebild = 45; lagern("tekk.e", T.e); window.TEKK_RUHE_TEST = false; });
}

(async () => {
  const browser = await pw.chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required"] });
  try {
    for (const [name, b, h] of [["hoch", 412, 892], ["quer", 892, 412]]) {
      const p = await seite(browser, name, b, h);
      await ablauf(p, name);
      await zufallstest(p, name, zufallN);
      await ruhebild(p, name);
      await p.context().close();
    }
  } catch (e) {
    fehler.push("Abbruch: " + (e && e.stack || e));
    console.log(e);
  }
  await browser.close();
  console.log(`\n${geprueft} Prüfungen, ${fehler.length} Fehler`);
  for (const f of fehler) console.log(" - " + f);
  process.exit(fehler.length ? 1 : 0);
})();
