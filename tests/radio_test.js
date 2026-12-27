#!/usr/bin/env node
/* Radio (ab 1.72, wie Tekk-Maschine 1.66) – die App würfelt in groben Abständen von selbst weiter.
 *   radio_test.js <adresse> [ordner für bildschirmfotos]
 * 1. Die Radio-Seite ist über die Leiste erreichbar und zeigt den laufenden Wurf, die Uhr und was als Nächstes kommt.
 * 2. Radio an: der nächste Wurf wird im Voraus fertig gerechnet (nicht erst beim Wechsel).
 * 3. Der Wechsel kommt zur gesetzten Zeit; danach läuft die Uhr neu und der übernächste wird vorbereitet.
 * 4. „Tonart halten“ hält wirklich – über mehrere Würfe bleiben Grundton und Leiter gleich. Tempo ebenso.
 * 5. Geht das Würfeln schief, läuft der laufende Track weiter und das Radio bleibt an.
 * 6. Sender: feste da, eigene aus der angekreuzten Auswahl (Namen vergibt die App), wiederfindbar, entfernbar.
 * 7. Bewerten hängt sich ins vorhandene Geschmackssystem (Klänge, Stil + Art, Liedform, Charakter).
 * 8. Zufall: Knöpfe der Radio-Seite durcheinander – kein Fehler, keine Sackgasse, der Ton läuft weiter. */
const pw = (() => { try { return require("playwright"); } catch (e) { return require("/opt/npm-tools/node_modules/playwright"); } })();
const adresse = process.argv[2] || "http://127.0.0.1:8123/index.html";
const fotos = process.argv[3] || "/tmp/tekk-fotos";
require("fs").mkdirSync(fotos, { recursive: true });
const fehler = [];
let geprueft = 0;
function pruefe(ok, text) { geprueft++; if (!ok) { fehler.push(text); console.log("  ✗ " + text); } else console.log("  ✓ " + text); }
/* T(p, "ausdruck") wertet einen Ausdruck in der Seite aus. Vorsicht: Playwright RUFT eine als Zeichenkette
   übergebene Pfeilfunktion nicht auf – alles, was etwas tun soll, geht als echte Funktion an p.evaluate. */
const T = (p, a, arg) => p.evaluate(a, arg);
const warte = (p, ms) => p.waitForTimeout(ms);
async function tipp(p, sel) { await p.click(sel); await warte(p, 60); }

async function bereit(p) {
  await p.waitForFunction("window.tekkBereit || window.tekkFehler", null, { timeout: 180000 });
  const f = await p.evaluate("window.tekkFehler");
  if (f) throw new Error("Start: " + f);
  await p.waitForFunction("window.py && window.Radio && T.info", null, { timeout: 180000 });
}

async function wartenAuf(p, ausdruck, ms) {
  try { await p.waitForFunction(ausdruck, null, { timeout: ms || 120000 }); return true; } catch (e) { return false; }
}

(async () => {
  const b = await pw.chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required"] });
  const c = await b.newContext({ viewport: { width: 400, height: 860 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
  const p = await c.newPage();
  p.on("pageerror", (e) => { fehler.push("Fehler: " + e.message); console.log("  ✗ Fehler:", e.message); });
  p.on("console", (m) => { if (m.type() === "error" && !/api\.github\.com|Failed to load resource/.test(m.text())) { fehler.push("Konsole: " + m.text().slice(0, 200)); console.log("  ✗ Konsole:", m.text().slice(0, 200)); } });
  await p.route("**/api.github.com/**", (r) => r.fulfill({ status: 201, contentType: "application/json", body: "{}" }));
  await p.goto(adresse);
  await bereit(p);
  await p.evaluate(() => { T.e.probehoeren = "aus"; });       // (der zweite Würfel hat seinen eigenen Test: auslese_test.js)

  console.log("1. Die Radio-Seite");
  pruefe(await p.locator('#leiste [data-v="radio"]').count() === 1, "die Leiste hat einen Knopf „Radio“");
  await tipp(p, '#leiste [data-v="radio"]');
  pruefe(await T(p, "T.ansicht === 'radio'"), "die Radio-Seite ist offen");
  pruefe(await p.locator('[data-a="radioWeiter"]').count() === 1 && await p.locator('[data-a="radioGut"]').count() === 1
    && await p.locator('[data-a="radioRaus"]').count() === 1 && await p.locator('[data-a="radioFest"]').count() === 1
    && await p.locator('[data-a="radioBehalten"]').count() === 1, "gut, raus, nächster, festhalten und behalten sind da");
  pruefe(await T(p, "$('#radio-rest') && $('#radio-rest').textContent === 'aus'"), "aus heißt aus");
  await p.screenshot({ path: fotos + "/radio-aus.png" });

  console.log("2. Radio an – der nächste Wurf wird im Voraus gerechnet");
  await p.evaluate(() => { T.e.radio_min = 3; T.e.radio_wann = "zeit"; T.e.radio_tonart = true; T.e.radio_tempo = "halten"; });
  await tipp(p, '[data-a="radio"]');
  pruefe(await T(p, "Radio.an()"), "Radio ist an");
  pruefe(await T(p, "Radio.Z.faellig > Date.now() / 1000 + 170"), "der Wechsel steht in drei Minuten an");
  pruefe(await wartenAuf(p, "Radio.Z.naechster != null", 180000), "der nächste Wurf steht fertig bereit, bevor er dran ist");
  pruefe(await T(p, "!!(Radio.Z.naechster.name && Radio.Z.naechster.projekt && Radio.Z.naechster.projekt.stil)"), "er hat Namen, Stil und ein fertiges Projekt");
  await p.screenshot({ path: fotos + "/radio-an.png" });

  console.log("3. Der Wechsel kommt zur Zeit");
  const saat0 = await T(p, "T.p.saat");
  await p.evaluate(() => { Radio.Z.faellig = Date.now() / 1000 - 1; });   // die Uhr vorstellen statt drei Minuten zu warten
  pruefe(await wartenAuf(p, `T.p.saat !== ${saat0}`, 60000), "fällig: es wurde auf den vorbereiteten Wurf gewechselt");
  pruefe(await wartenAuf(p, "Radio.Z.wuerfe >= 1 && Radio.Z.faellig > Date.now() / 1000 + 170", 30000), "die Uhr läuft für den nächsten Wurf neu");
  pruefe(await wartenAuf(p, "Radio.Z.naechster != null", 180000), "der übernächste wird gleich wieder vorbereitet");

  console.log("4. Tonart und Tempo halten");
  const ton0 = await T(p, "[T.p.grundton, T.p.skala, Math.round(T.p.g.bpm)]");
  let gleich = true;
  for (let i = 0; i < 3; i++) {
    await wartenAuf(p, "Radio.Z.naechster != null", 180000);
    const s = await T(p, "T.p.saat");
    await p.evaluate(() => { Radio.Z.faellig = Date.now() / 1000 - 1; });
    await wartenAuf(p, `T.p.saat !== ${s}`, 60000);
    const t = await T(p, "[T.p.grundton, T.p.skala, Math.round(T.p.g.bpm)]");
    gleich = gleich && t[0] === ton0[0] && t[1] === ton0[1] && Math.abs(t[2] - ton0[2]) <= 1;
  }
  pruefe(gleich, "drei Würfe später immer noch dieselbe Tonart und dasselbe Tempo");
  let gewandert = false;
  await p.evaluate(() => { T.e.radio_tonart = false; });
  for (let i = 0; i < 5 && !gewandert; i++) {
    await p.evaluate(() => Radio.neuVorbereiten());
    await wartenAuf(p, "Radio.Z.naechster != null", 180000);
    gewandert = await T(p, "Radio.Z.naechster.grundton !== (T.p.grundton | 0) || Radio.Z.naechster.skala !== T.p.skala");
  }
  pruefe(gewandert, "ausgeschaltet wandert die Tonart wieder");
  await p.evaluate(() => { T.e.radio_tonart = true; Radio.neuVorbereiten(); });

  console.log("5. Ein Fehler beim Würfeln lässt die Musik weiterlaufen");
  await wartenAuf(p, "!Radio.Z.rechnet", 180000);
  await p.evaluate(() => {
    window._py = window.py;
    window.py = (n, ...a) => { if (n === "wuerfeln") throw new Error("Würfel kaputt"); return window._py(n, ...a); };
    Radio.Z.naechster = null; Radio.Z.fehler = 0; Radio.vorbereiten();
  });
  await wartenAuf(p, "!Radio.Z.rechnet && Radio.Z.fehler >= 1", 60000);
  const name5 = await T(p, "T.p.name");
  await p.evaluate(() => { Radio.Z.faellig = Date.now() / 1000 - 1; });
  await warte(p, 2500);
  pruefe(await T(p, `T.p.name === ${JSON.stringify(name5)}`), "der laufende Track spielt einfach weiter");
  pruefe(await T(p, "Radio.an() && Radio.Z.fehler >= 1"), "das Radio bleibt an und merkt sich den Fehlschlag");
  await p.evaluate(() => { window.py = window._py; Radio.Z.fehler = 0; Radio.Z.naechster = null; Radio.vorbereiten(); });
  pruefe(await wartenAuf(p, "Radio.Z.naechster != null", 180000), "beim nächsten Mal klappt es wieder");

  console.log("6. Sender");
  await p.evaluate(() => { Radio.aus(true); T.e.radio_eigene = []; T.e.radio_sender = "alles"; });
  pruefe(await T(p, "Radio.SENDER[1][0] === 'darkpsy' && Radio.SENDER[1][2].join() === 'Dark Psy,Psycore,Tekk'"),
    "Dark Psy · Psycore · Tekk ist ein eigener fester Sender");
  pruefe(await T(p, "Radio.SENDER.every(([k, n, st]) => st.every((s) => T.info.stile.includes(s)))"), "jeder feste Sender kennt nur Stile, die es gibt");
  await tipp(p, '[data-a="radioSenderBlatt"]');
  pruefe(await T(p, "T.blatt === 'radioSender'"), "die Senderliste geht auf");
  await p.screenshot({ path: fotos + "/radio-sender.png" });
  await p.click('#blatt [data-a="radioStil"][data-v="Dark Psy"]'); await warte(p, 40);
  await p.click('#blatt [data-a="radioStil"][data-v="Psycore"]'); await warte(p, 40);
  await tipp(p, '#blatt [data-a="radioSenderNeu"]');
  pruefe(await T(p, "Radio.eigene().length === 1 && !!Radio.sender()[1]"), "eigener Sender angelegt – den Namen vergibt die App");
  pruefe(await p.evaluate(() => { Radio.senderAnlegen(["Psycore", "Dark Psy"]); return Radio.eigene().length === 1; }),
    "dieselbe Auswahl noch einmal legt keinen zweiten an, sondern findet ihn wieder");
  pruefe(await p.evaluate(() => Radio.senderAnlegen([]) === null), "ohne angekreuzte Stile wird nichts angelegt");
  pruefe(await p.evaluate(() => { const st = Radio.stileDesSenders(); return st.length === 2 && st.includes("Dark Psy") && st.includes("Psycore"); }),
    "aus diesem Sender kommen nur seine Stile");
  pruefe(await p.evaluate(() => { for (let i = 0; i < 30; i++) if (!["Dark Psy", "Psycore"].includes(Radio.stilWaehlen())) return false; return true; }),
    "30 Würfe aus dem Sender bleiben in seinen Stilen");
  await p.click('#blatt [data-a="radioSenderWeg"]').catch(() => {}); await warte(p, 60);
  pruefe(await T(p, "Radio.eigene().length === 0 && T.e.radio_sender === 'alles'"), "eigener Sender wieder entfernt");
  await p.evaluate(() => blattZu());
  await warte(p, 150);

  console.log("7. Bewerten hängt sich ins Geschmackssystem");
  // Erst die Brücke selbst: eine neue Funktion in api.py wirkt nur, wenn sie auch in _ERLAUBT steht
  const rufe = { naechste_tonart: [0, "Moll", "Tekk", "Klassisch"], radio_punkte: ["@p"], radio_bewerten: ["@p", true] };
  for (const n of Object.keys(rufe)) {
    const ok = await p.evaluate(([n, args]) => {
      try { py(n, ...args.map((a) => (a === "@p" ? T.p : a))); return true; } catch (e) { return String(e); }
    }, [n, rufe[n]]);
    pruefe(ok === true, ok === true ? `die Brücke kennt „${n}“`
      : `die Brücke kennt „${n}“ nicht – in api.py in _ERLAUBT eintragen (${ok})`);
  }
  const vor = await p.evaluate(() => [T.p.stil, T.p.charakter || "", T.p.form || "", py("geschmack_stand")]);
  await tipp(p, '[data-a="radioGut"]');
  const nach = await p.evaluate(() => py("geschmack_stand"));
  pruefe(JSON.stringify(nach.arten) !== JSON.stringify(vor[3].arten), "„gut“: Stil + Würfel-Art sind gemerkt");
  pruefe(!vor[1] || (nach.charakter && nach.charakter[vor[0] + "/" + vor[1]] > 0), "… und der Track-Charakter dieses Wurfs");
  pruefe(!vor[2] || (nach.track && nach.track.struktur && nach.track.struktur[vor[0] + "/" + vor[2]] > 0), "… und seine Liedform");
  pruefe(await p.evaluate(() => JSON.stringify(lager("tekk.geschmack", {})) === JSON.stringify(py("geschmack_stand"))),
    "der Stand ist auch auf dem Gerät gesichert");

  console.log("8. Zufall auf der Radio-Seite");
  await p.evaluate(() => { T.e.radio_min = 3; Radio.starten(true); });
  let saat = 11;
  const zufall = () => { saat = (saat * 1103515245 + 12345) & 0x7fffffff; return saat / 0x7fffffff; };
  const knoepfe = ["radio", "radioWeiter", "radioFest", "radioGut", "radioMin", "radioWann", "radioTonart", "radioTempo", "radioNurGut", "radioSenderBlatt"];
  for (let i = 0; i < 90; i++) {
    const w = zufall();
    if (w < 0.1) await p.evaluate(() => blattZu());
    else {
      const a = knoepfe[Math.floor(zufall() * knoepfe.length)];
      const k = p.locator(`[data-a="${a}"]`).first();
      if (await k.count()) await k.click({ timeout: 2000 }).catch(() => {});
    }
    if (zufall() < 0.2) await p.evaluate(() => { Radio.Z.faellig = Date.now() / 1000 - 1; });
    await warte(p, 30);
    if (!(await T(p, "!!(T.p && T.p.muster && T.p.muster.length === 16 && T.info)"))) { pruefe(false, "Zufall Schritt " + i + ": das Projekt ist kaputt"); break; }
  }
  pruefe(await T(p, "!!(T.p && T.p.name) && typeof Radio.restText() === 'string'"), "90 wahllose Eingaben auf der Radio-Seite – kein Absturz, keine Sackgasse");
  pruefe(await p.evaluate(() => { const s = Radio.stand(); return typeof s.an === "boolean" && typeof s.sender === "string"; }), "der Stand lässt sich jederzeit ablesen");
  await p.evaluate(() => { Radio.aus(true); });
  pruefe(await T(p, "!Radio.an() && !!T.p.name"), "Radio aus – der laufende Track bleibt");
  await p.screenshot({ path: fotos + "/radio-ende.png" });

  await b.close();
  console.log(`\n${geprueft} Prüfungen, ${fehler.length} Fehler`);
  if (fehler.length) { console.log(fehler.map((f) => "  - " + f).join("\n")); process.exit(1); }
})().catch((e) => { console.error(e); process.exit(1); });
