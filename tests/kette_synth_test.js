#!/usr/bin/env node
/* Kette hält und Synth-Klänge bewerten (ab 1.54, wie Tekk-Maschine 1.37) – im Handy-Format mit echtem Ton-Faden:
 *   kette_synth_test.js <adresse> [ordner für bildschirmfotos]
 * 1. Kette hält: der Knopf steht gut sichtbar auf „Spielen“ und auf der Start-Seite. Antippen: die laufende Variation
 *    wiederholt sich (der Takt läuft weiter); eine andere antippen wechselt dorthin und bleibt dort; nochmal antippen: die Kette
 *    läuft von dort weiter. Stop und Play bleiben bei der gehaltenen Variation; die Regie bekommt keine Lied-Lage (keine
 *    Übergänge), ruht aber nicht; Würfeln löst das Halten; bei „Kette aus“ schaltet der Knopf die Kette ein.
 * 2. Synth-Klänge: Kennung wie am Zynthian (JavaScript und Python rechnen gleich); „gut“ / „raus“ auf der Klang-Seite und in
 *    der Wurfkarte; „raus“ tauscht sofort auf eine andere Sorte, die Noten bleiben, der Würfel meidet sie; Tagebuch mit
 *    Kennung; ☰ → „Verbannte Klänge wieder zulassen“ holt Synth-Sorten und Samples zurück.
 * 3. Unterfamilie und Psy: drei verbannte „psy Alien“ → die Unterfamilie steht als „kommt seltener“ im Blatt; Dub würfelt
 *    mit dub.py (Riddim), die Welt-Klänge sind im Regal. */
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
    /* welche Variationen in dieser Zeit liefen (der Reihe nach) und wie viele Schritte der Takt weiterging */
    const gespielt = (ms) => p.evaluate((ms) => new Promise((fertig) => {
      const folge = []; let schritte = 0, letzter = -1; const t0 = Date.now();
      const tick = () => {
        if (T.spielt) { if (folge[folge.length - 1] !== T.lauf) folge.push(T.lauf); if ((T.pos | 0) !== letzter) { letzter = T.pos | 0; schritte++; } }
        if (Date.now() - t0 < ms) setTimeout(tick, 15); else fertig({ folge, schritte });
      };
      tick();
    }), ms);
    const knopf = '#mitte [data-a="ketteHalten"]';

    await p.click('#leiste [data-v="live"]');
    await T(`(() => { T.p.g.bpm = 240; for (const m of T.p.muster) if (!musterLeer(m)) m.len = 16; allesSenden(); })()`);
    await warte(400);
    const gef = await T("T.p.muster.map((m, i) => musterLeer(m) ? -1 : i).filter((i) => i >= 0)");
    const kette = gef.slice(0, 4);

    console.log("— Kette hält");
    await T(`(() => { T.p.kette = ${JSON.stringify(kette)}; T.p.kette_n = [1, 1, 1, 1]; T.e.lied = true; T.e.var_tippen = 'sofort'; T.e.var_wechsel = 'takt'; T.ketteHalt = null; T.p.start_var = null; ketteSenden(); zeichnen(); })()`);
    pruefe(await p.isVisible(knopf) && /Kette läuft/.test(await p.textContent(knopf)), "Spielen-Seite: Knopf „Kette läuft“ ist da");
    const maß = await p.evaluate((s) => { const r = document.querySelector(s).getBoundingClientRect(); return [r.width, r.height]; }, knopf);
    pruefe(maß[1] >= 40 && maß[0] >= 60, `der Knopf ist groß genug für den Finger (${Math.round(maß[0])} × ${Math.round(maß[1])} px)`);
    await p.click("#spiel");
    await laeuft(kette[0]);
    let g = await gespielt(2600);
    pruefe(g.folge.length >= 2, `ohne Halten läuft die Kette weiter (${g.folge.join(" → ")})`);
    await p.click(knopf);
    pruefe(await T("T.ketteHaelt === true && T.e.lied === true"), "antippen: Kette hält (die Kette selbst bleibt an)");
    pruefe(/Kette hält/.test(await p.textContent(knopf)) && await p.evaluate((s) => document.querySelector(s).classList.contains("haelt"), knopf), "der Knopf zeigt „⏸ Kette hält“ und leuchtet");
    pruefe(/Kette hält/.test(await p.textContent("#lage small")), "oben in der Leiste steht „Kette hält“");
    await warte(700);                                                // ein schon vorgemerkter Wechsel darf noch ankommen
    const m0 = await T("T.lauf");
    g = await gespielt(3000);
    pruefe(g.folge.length === 1 && g.folge[0] === m0 && g.schritte > 16, `die Variation wiederholt sich, der Takt läuft (${g.schritte} Schritte, ${g.folge.join(" → ")})`);
    await p.screenshot({ path: `${fotos}/kette-haelt.png` });
    const farbe = await p.evaluate((s) => getComputedStyle(document.querySelector(s)).color, knopf);
    const rgb = (farbe.match(/\d+/g) || []).map(Number);
    pruefe(!(rgb[2] > rgb[0] + 30 && rgb[2] > rgb[1] + 30), `kein Blau (${farbe})`);
    // Regie: weiter aktiv, aber ohne Lied-Lage
    const regie = await p.evaluate(() => new Promise((fertig) => {
      const alt = window.py, rufe = [];
      window.py = function (name) { if (name === "regie_tick") rufe.push([arguments[3], arguments[4]]); return alt.apply(this, arguments); };
      setTimeout(() => { window.py = alt; fertig(rufe); }, 900);
    }));
    pruefe(regie.length === 0 || regie.every(([lied, pausiert]) => lied === null && pausiert === false), `Regie: läuft weiter, ohne Lied-Lage (${regie.length} Aufrufe)`);
    const ziel = kette.find((m) => m !== m0);
    await p.click(`#mitte .plaetze [data-v="${ziel}"]`);
    pruefe(await laeuft(ziel, 6000), "eine andere Variation antippen: wechselt dorthin");
    g = await gespielt(3000);
    pruefe(g.folge.length === 1 && g.folge[0] === ziel && await T("T.ketteHaelt"), `… und bleibt dort (${g.folge.join(" → ")})`);
    await p.click("#spiel"); await p.waitForFunction("!T.spielt", null, { timeout: 3000 }).catch(() => {});
    await p.click("#spiel");
    pruefe(await laeuft(ziel, 4000), "Stop und Play: beginnt bei der gehaltenen Variation");
    g = await gespielt(2000);
    pruefe(g.folge.length === 1 && g.folge[0] === ziel, "… und hält weiter");
    await p.click(knopf);
    pruefe(await T("T.ketteHaelt === false") && /Kette läuft/.test(await p.textContent(knopf)), "nochmal antippen: Kette läuft");
    g = await gespielt(3200);
    const i = kette.indexOf(ziel);
    pruefe(g.folge.length >= 3 && g.folge[0] === ziel && g.folge[1] === kette[(i + 1) % kette.length], `die Kette läuft von dort in ihrer Reihenfolge weiter (${g.folge.join(" → ")}, Kette ${kette.join(" ")})`);
    await steht();
    // Start-Seite
    await T("T.ansicht = 'start'; zeichnen()");
    pruefe(await p.isVisible(knopf), "Start-Seite: derselbe Knopf");
    await p.click(knopf);
    pruefe(await T("T.ketteHaelt === true") && /bleibt hier/.test(await p.textContent("#start-naechst")), "Start-Seite: „als Nächstes: bleibt hier (Kette hält)“");
    await p.screenshot({ path: `${fotos}/kette-haelt-start.png` });
    await p.click(knopf);
    // Kette aus → der Knopf schaltet sie ein
    await T("T.e.lied = false; T.ketteHaelt = false; ketteSenden(); zeichnen()");
    pruefe(/Kette: aus/.test(await p.textContent(knopf)), "Kette aus: der Knopf sagt es");
    await p.click(knopf);
    pruefe(await T("T.e.lied === true && !T.ketteHaelt"), "… und schaltet sie ein");
    // Würfeln löst das Halten
    await p.click(knopf);
    pruefe(await T("T.ketteHaelt === true"), "wieder halten");
    await T("T.e.stil = 'Acid'; T.e.art = 'Klassisch'");
    await T("wuerfeln()");
    await p.waitForFunction("T.p.stil === 'Acid'", null, { timeout: 30000 });
    pruefe(await T("T.ketteHaelt === false"), "Würfeln: der neue Track läuft wieder als Kette");
    await steht();

    console.log("— Synth-Klänge bewerten");
    await warte(300);
    const spur = await T("T.p.spuren.findIndex((sp, t) => sp.p.typ >= 0.5 && t >= 5)");
    pruefe(spur >= 0, `Acid hat eine Synth-Melodie (Spur ${spur + 1})`);
    const gleich = await T("T.p.spuren.every((sp, t) => (sp.p.typ >= 0.5 ? synthKennung(sp) : null) === (sp.p.typ >= 0.5 ? py('spur_kennung', T.p, t) : null))");
    pruefe(gleich, "Kennung: JavaScript und Python (geschmack.py) rechnen gleich");
    const proben = await T(`[[0, 0.2, 0.1], [1, 0.36, 0.3], [2, 0.5199, 0.5999], [0, 0.52, 0.6], [1, 1, 0.97], [0, 0.359, 0.299]].map(([w, c, r]) => {
      const p_ = JSON.parse(JSON.stringify(T.p)); Object.assign(p_.spuren[${spur}].p, { wave: w, cut: c, res: r }); return synthKennung(p_.spuren[${spur}]) === py("spur_kennung", p_, ${spur}); }).every(Boolean)`);
    pruefe(proben, "… auch genau an den Stufen-Grenzen");
    await p.click('#leiste [data-v="klang"]');
    await T(`T.spur = ${spur}; zeichnen()`);
    const k0 = await T(`klangKennung(${spur})`);
    pruefe(/^synth\/.+ (Säge|Rechteck|Sinus|Dreieck) (dunkel|warm|hell) (weich|kernig|scharf)$/.test(k0), `Kennung: ${k0}`);
    pruefe(await p.isVisible('#mitte [data-a="daumen"][data-v="1"]') && await p.isVisible('#mitte [data-a="daumen"][data-v="0"]'), "Klang-Seite: „gut“ und „raus“ gibt es jetzt auch auf der Synth-Spur");
    pruefe((await p.textContent("#mitte .klangname")).includes(" · "), `Klang-Seite zeigt die Sorte („${(await p.textContent("#mitte .klangname")).trim()}“)`);
    await p.click('#mitte [data-a="daumen"][data-v="1"]');
    pruefe(await T(`py("urteil", ${JSON.stringify(k0)})`) === "gut" && await p.evaluate(() => document.querySelector('#mitte [data-a="daumen"][data-v="1"]').classList.contains("an")), "„gut“: gemerkt, der Knopf leuchtet");
    await p.click('#mitte [data-a="daumen"][data-v="1"]');
    pruefe(await T(`py("urteil", ${JSON.stringify(k0)})`) === "", "nochmal: zurückgenommen");
    const noten = await T(`JSON.stringify(T.p.muster.map((m) => m.spuren[${spur}]))`);
    await p.click('#mitte [data-a="daumen"][data-v="0"]');
    const k1 = await T(`klangKennung(${spur})`);
    pruefe(await T(`py("urteil", ${JSON.stringify(k0)})`) === "raus" && k1 !== k0 && k1.startsWith("synth/"), `„raus“: sofort eine andere Sorte (${k0} → ${k1})`);
    pruefe(await T(`JSON.stringify(T.p.muster.map((m) => m.spuren[${spur}]))`) === noten && await T(`T.p.spuren[${spur}].p.typ`) >= 0.5, "die Noten bleiben, die Spur bleibt ein Synth");
    const tb = await T(`(lager("tekk.tagebuch", []) || []).map((z) => typeof z === "string" ? JSON.parse(z) : z)`).catch(() => []);
    const zeile = (tb || []).filter((z) => z && z.was === "klang raus").pop();
    pruefe(!!zeile && zeile.kennung === k0 && (zeile.klaenge || []).includes(k0) && !(zeile.klaenge || []).includes("synth"), "Tagebuch: „klang raus“ mit der Synth-Kennung, im Feld klaenge steht sie statt „synth“");
    // der Würfel meidet die verbannte Sorte
    const gemieden = await T(`(() => { for (let s = 300; s < 320; s++) { const q = py("wuerfeln", null, "Acid", "Klassisch"); if (q && q.spuren && q.spuren.some((sp) => sp.p.typ >= 0.5 && synthKennung(sp) === ${JSON.stringify(k0)})) return false; } return true; })()`).catch((e) => "fehler: " + e.message);
    pruefe(gemieden === true, `20 Acid-Würfe: die verbannte Sorte kommt nicht mehr (${gemieden})`);
    // Wurfkarte
    await T("wurfkarte()");
    pruefe(await p.isVisible(`#blatt [data-a="daumen"][data-t="${spur}"][data-v="1"]`) && await p.isVisible(`#blatt [data-a="daumen"][data-t="0"][data-v="0"]`), "Wurfkarte: jede Klang-Zeile hat „gut“ und „raus“");
    pruefe((await p.textContent("#blatt .karte-klaenge")).includes("Synth: "), "Wurfkarte nennt die Synth-Sorte");
    await p.screenshot({ path: `${fotos}/wurfkarte-synth.png` });
    await p.click(`#blatt [data-a="daumen"][data-t="${spur}"][data-v="1"]`);
    pruefe(await T(`py("urteil", ${JSON.stringify(k1)})`) === "gut" && await p.evaluate((s) => document.querySelector(s).classList.contains("an"), `#blatt [data-a="daumen"][data-t="${spur}"][data-v="1"]`), "Wurfkarte „gut“ auf der Synth-Zeile");
    await p.click(`#blatt [data-a="daumen"][data-t="${spur}"][data-v="0"]`);
    const k2 = await T(`klangKennung(${spur})`);
    pruefe(await T(`py("urteil", ${JSON.stringify(k1)})`) === "raus" && ![k0, k1].includes(k2) && await p.isVisible("#blatt .karte-klaenge"), `Wurfkarte „raus“: getauscht, die Karte bleibt offen (jetzt ${k2})`);
    const breite = await p.evaluate(() => { const b = document.querySelector("#blatt"); return b.scrollWidth <= b.clientWidth + 1; });
    pruefe(breite, "Wurfkarte: nichts ragt seitlich hinaus");
    await p.click('#blatt [data-a="blattZu"]');

    console.log("— Verbannte Klänge wieder zulassen, Unterfamilie");
    const alien = await T(`T.klaenge.frei.filter((n) => /^psy Alien \\d+$/.test(n)).slice(0, 3).map((n) => "frei/" + n)`);
    pruefe(alien.length === 3, `drei „psy Alien“ im Bau (${alien.join(", ")})`);
    // drei Aliens verbannen – über die Spur 8 (FX), wie es am Gerät passiert
    for (const a of alien) {
      await T(`(() => { const r = py("klang_nehmen", T.p, 7, ${JSON.stringify(a)}); T.p.spuren[7] = r.spur; T.spur = 7; zeichnen(); })()`);
      await p.click('#leiste [data-v="klang"]');
      await p.click('#mitte [data-a="daumen"][data-v="0"]');
      await warte(50);
    }
    pruefe(await T(`${JSON.stringify(alien)}.every((a) => py("urteil", a) === "raus")`), "drei „psy Alien“ verbannt");
    await T("A.menue()");
    await warte(100);
    pruefe(/Verbannte Klänge wieder zulassen \(5\)/.test(await p.textContent('#blatt [data-a="verbannt"]')), `☰: „Verbannte Klänge wieder zulassen (5)“ („${(await p.textContent('#blatt [data-a="verbannt"]')).trim().slice(0, 50)}“)`);
    await p.click('#blatt [data-a="verbannt"]');
    const text = await p.textContent("#blatt");
    pruefe(text.includes("psy Alien") && text.includes("Kommt seltener") && text.includes(k0.slice(6).split(" ").slice(-3).join(" · ")), "Blatt: Synth-Sorten, Samples und die gemiedene Unterfamilie „psy Alien“");
    await p.screenshot({ path: `${fotos}/verbannt.png` });
    await p.click(`#blatt [data-a="klangZulassen"][data-v="${k0}"]`);
    pruefe(await T(`py("urteil", ${JSON.stringify(k0)})`) === "" && !(await p.isVisible(`#blatt [data-a="klangZulassen"][data-v="${k0}"]`)), "antippen: wieder zugelassen, das Blatt bleibt offen");
    pruefe(await T(`(lager("tekk.geschmack", {}).raus || []).length`) === 4, "… und es ist gespeichert");
    await p.click('#blatt [data-a="blattZu"]');
    // Einfluss aus: Unterfamilie zählt nicht mehr
    await T(`py("einfluss", false)`);
    pruefe((await T(`py("verbannt_liste").familien.length`)) === 0, "Schalter „Bewertungen beeinflussen den Würfel“ aus: keine gemiedene Unterfamilie");
    await T(`py("einfluss", true)`);

    console.log("— Kern 1.35+: Dub mit dub.py, Welt-Klänge");
    const dub = await T(`(() => { const q = py("wuerfeln", null, "Dub", "Klassisch"); return [q.stil, !!(q.akkorde && q.akkorde.fest), Math.round(q.g.bpm)]; })()`).catch((e) => ["fehler: " + e.message]);
    pruefe(dub[0] === "Dub" && dub[1] === true && dub[2] >= 124 && dub[2] <= 150, `Dub würfelt als Riddim (dub.py geladen): ${JSON.stringify(dub)}`);
    const welt = await T(`[(I().faecher || []).some((f) => f.titel === "Welt"), T.klaenge.frei.filter((n) => /Sitar|Shehnai|Didgeridoo|Tanpura|Klangschale/.test(n)).length]`);
    pruefe(welt[0] && welt[1] >= 5, `Klang-Familie „Welt“ im Regal, ${welt[1]} Sitar/Shehnai/Didgeridoo/Tanpura/Klangschale-Klänge im Bau`);
  } finally { await b.close(); }
  console.log(fehler.length ? `\n${fehler.length} Fehler (von ${geprueft} Prüfungen):\n - ` + fehler.join("\n - ") : `\nAlles in Ordnung (${geprueft} Prüfungen).`);
  process.exit(fehler.length ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
