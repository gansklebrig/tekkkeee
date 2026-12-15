#!/usr/bin/env node
/* Synth-Bann am Endzustand und Synth-Helligkeit (ab 1.59, Kern 1.46) – im Handy-Format mit echtem Ton-Faden:
 *   bann_test.js <adresse> [ordner für bildschirmfotos]
 * Meldung vom 15.12.2026: „Die Synth-Töne klingen alle sehr schrill. Ich habe die jetzt alle schon rausgeworfen und trotzdem
 * erscheinen sie noch.“ In seinen Bewertungen: alle 27 Sorten der Aufgabe „Acid“ verbannt – und der nächste Wurf trug wieder eine.
 * 1. Die Bann-Liste überlebt den Neustart der App und kommt im Würfel an (auch über das Speicherabbild: api.nach_abbild liest frisch).
 * 2. Mit seiner Liste: Dark Psy, Psycore, Psytrance, Hi-Tech würfeln die Melodie als Aufnahme statt als Synth – das Track-Blatt
 *    sagt es; im Genre Acid bleibt die Linie, als dunkelste, weichste Fassung. Keine verbannte Sorte in irgendeiner Synth-Stimme
 *    (Spuren, Filterfahrten, zweite Stimme).
 * 3. Der gemerkte Stand von vor dem „raus“ (schneller Start) spielt nach dem Neustart keine verbannte Sorte mehr.
 * 4. „raus“ am laufenden Track: der Bann gilt am ganzen Track, ↶ holt ihn zurück; die vierte Welle (Dreieck) hat eine Kennung,
 *    JavaScript und Python rechnen sie gleich.
 * 5. ☰ → Mastering: „Synth-Helligkeit“ (dunkel … hell, 40 % = Grundwert) – geht an den Klang-Kern und wird gemerkt. */
const pw = (() => { try { return require("playwright"); } catch (e) { return require("/opt/npm-tools/node_modules/playwright"); } })();
const adresse = process.argv[2] || "http://127.0.0.1:8123/index.html", fotos = process.argv[3] || "/tmp/tekk-fotos";
require("fs").mkdirSync(fotos, { recursive: true });
const fehler = [];
let geprueft = 0;
function pruefe(ok, text) { geprueft++; console.log((ok ? "  ✓ " : "  ✗ ") + text); if (!ok) fehler.push(text); }

const NUTZER = [];
for (const w of ["Säge", "Rechteck", "Sinus"]) for (const t of ["dunkel", "warm", "hell"]) for (const b of ["weich", "kernig", "scharf"]) NUTZER.push(`synth/Acid ${w} ${t} ${b}`);

(async () => {
  const b = await pw.chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required"] });
  try {
    const c = await b.newContext({ viewport: { width: 412, height: 892 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
    const p = await c.newPage();
    p.on("pageerror", (e) => { fehler.push("Fehler: " + e.message); console.log("  ✗ Fehler:", e.message, (e.stack || "").split("\n").slice(1, 3).join(" | ")); });
    p.on("console", (m) => { if (m.type() === "error") { fehler.push("Konsole: " + m.text().slice(0, 200)); console.log("  ✗ Konsole:", m.text().slice(0, 200)); } });
    const T = (x) => p.evaluate(x);
    const warte = (ms) => p.waitForTimeout(ms);
    const bereit = async () => { await p.waitForFunction("window.tekkBereit || window.tekkFehler", null, { timeout: 180000 }); await p.waitForFunction("typeof kernDa === 'function' && kernDa()", null, { timeout: 180000 }); };
    await p.goto(adresse);
    await bereit();
    /* alle Synth-Stimmen des Tracks so, wie sie klingen können: fest, hellste Stelle einer Filterfahrt, zweite Stimme */
    const STIMMEN = `(q) => { const aus = [];
      q.spuren.forEach((sp, t) => { if (sp.p.typ < 0.5) return; aus.push(py("spur_kennung", q, t));
        q.muster.forEach((m) => { for (const was of ["cut", "res"]) { const f = (m.auto || {})["p:" + t + ":" + was]; if (f && Object.keys(f).length) { const k = JSON.parse(JSON.stringify(sp)); k.p[was] = Math.max(...Object.values(f)); aus.push(synthKennung(k)); } } }); });
      const z = q.zweit; if (z && (z.kurz || z.bogen)) { const sp = q.spuren[z.quelle === 6 ? 6 : 5]; if (sp.p.typ >= 0.5) { const k = JSON.parse(JSON.stringify(sp)); if (z.welle >= 0) k.p.wave = z.welle; k.p.cut = +k.p.cut + (+z.cut || 0); aus.push(synthKennung(k)); } }
      return aus; }`;

    console.log("— Der gemerkte Stand von vor dem „raus“");
    // ein Dark-Psy-Track mit Synth-Melodie, gewürfelt ohne Urteile – er wird der Stand für den schnellen Start
    const alt = await T(`(() => { for (let i = 0; i < 40; i++) { const q = py("wuerfeln", null, "Dark Psy", "Klassisch"); if (q.spuren[5].p.typ >= 0.5 && q.spuren[5].name === "Acid") { T.p = q; return synthKennung(q.spuren[5]); } } return null; })()`);
    pruefe(!!alt && alt.startsWith("synth/Acid "), `Dark Psy ohne Urteile: Synth-Melodie (${alt})`);
    await T("allesSenden()");
    await warte(300);
    await T("(() => { geaendert(); sichern(true); })()");
    pruefe(await T(`(() => { const s = lager("tekk.schnell", null); return !!s && s.p.spuren[5].p.typ >= 0.5; })()`), "der Stand ist für den schnellen Start gemerkt (mit der Synth-Melodie)");
    // jetzt seine Liste: alle 27 Sorten der Aufgabe „Acid“ verbannt – dann die App neu starten
    await T(`lagern("tekk.geschmack", { gut: {}, raus: ${JSON.stringify(NUTZER)} })`);
    await p.reload();
    await bereit();

    console.log("— Die Bann-Liste nach dem Neustart");
    pruefe(await T(`py("geschmack_stand").raus.length`) === 27, "alle 27 verbannten Sorten sind nach dem Neustart im Würfel angekommen");
    pruefe(/Verbannte Klänge wieder zulassen \(27\)/.test(await (async () => { await T("A.menue()"); await warte(100); const t = await p.textContent('#blatt [data-a="verbannt"]'); await p.click('#blatt [data-a="blattZu"]'); return t; })()), "☰ zeigt sie: „Verbannte Klänge wieder zulassen (27)“");
    const nachStart = await T(`(${STIMMEN})(T.p)`);
    pruefe(await T("T.p.stil") === "Dark Psy" && nachStart.every((k) => !NUTZER.includes(k)),
      `der gemerkte Track spielt nach dem Neustart keine verbannte Sorte mehr (jetzt: ${nachStart.filter((k) => k && k.startsWith("synth/Acid")).join(", ") || "keine Acid-Stimme"})`);
    pruefe(await T(`T.p.muster.some((m) => m.spuren[5].some((s) => s))`), "… die Melodie selbst ist geblieben (Noten)");

    console.log("— Würfeln mit seiner Liste");
    for (const stil of ["Dark Psy", "Psycore", "Psytrance", "Hi-Tech"]) {
      const r = await T(`(() => { let aufnahme = 0, hinweis = 0, verbannt = 0, n = 6; const raus = ${JSON.stringify(NUTZER)};
        for (let i = 0; i < n; i++) { const q = py("wuerfeln", null, ${JSON.stringify(stil)}, "Klassisch", 0, i % 2 ? "kurz" : "bogen", i % 3 ? "immer" : "aus");
          if (q.spuren[5].p.typ < 0.5) aufnahme++; if ((q.synth_hinweis || []).some((h) => h.includes("Aufnahme statt"))) hinweis++;
          if ((${STIMMEN})(q).some((k) => raus.includes(k))) verbannt++; }
        return [n, aufnahme, hinweis, verbannt]; })()`);
      pruefe(r[1] === r[0] && r[2] === r[0] && r[3] === 0, `${stil}: ${r[1]} von ${r[0]} Würfen spielen die Melodie als Aufnahme statt als Synth, verbannte Sorten: ${r[3]}`);
    }
    const acid = await T(`(() => { const raus = ${JSON.stringify(NUTZER)}, sorten = {}; let verbannt = 0;
      for (let i = 0; i < 6; i++) { const q = py("wuerfeln", null, "Acid", "Klassisch", 0, i % 2 ? "kurz" : "bogen", "immer"); sorten[py("spur_kennung", q, 5)] = 1;
        if ((${STIMMEN})(q).some((k) => raus.includes(k))) verbannt++; }
      return [Object.keys(sorten), verbannt]; })()`);
    pruefe(acid[0].length === 1 && acid[0][0] === "synth/Acid Dreieck dunkel weich" && acid[1] === 0, `Genre Acid behält die Linie in der dunkelsten, weichsten Fassung (${acid[0].join(", ")}), verbannte Sorten: ${acid[1]}`);
    // das Track-Blatt sagt es
    await T(`(() => { T.p = py("wuerfeln", null, "Dark Psy", "Klassisch", 0, "bogen", "drop"); return allesSenden(); })()`);
    await warte(300);
    await T("wurfkarte()");
    await warte(100);
    pruefe(await p.isVisible("#blatt .synth-hinweis") && /Aufnahme statt/.test(await p.textContent("#blatt .synth-hinweis")), `Track-Blatt: „${((await p.textContent("#blatt .synth-hinweis").catch(() => "")) || "").trim().slice(0, 70)}“`);
    await p.screenshot({ path: `${fotos}/bann-trackblatt.png` });
    await p.click('#blatt [data-a="blattZu"]');

    console.log("— „raus“ am laufenden Track, Dreieck");
    await T(`lagern("tekk.geschmack", { gut: {}, raus: [] })`);
    await p.reload();
    await bereit();
    pruefe(await T(`py("geschmack_stand").raus.length`) === 0, "Liste geleert, neu gestartet: der Würfel weiß es");
    await T(`(() => { for (let i = 0; i < 20; i++) { const q = py("wuerfeln", null, "Acid", "Klassisch", 0, "bogen", "immer"); if (q.spuren[5].p.typ >= 0.5) { T.p = q; break; } } T.spur = 5; return allesSenden(); })()`);
    await warte(300);
    const k0 = await T("klangKennung(5)");
    const noten = await T("JSON.stringify(T.p.muster.map((m) => m.spuren[5]))");
    await p.click('#leiste [data-v="klang"]');
    await p.click('#mitte [data-a="daumen"][data-v="0"]');
    await warte(150);
    const k1 = await T("klangKennung(5)");
    const stimmen1 = await T(`(${STIMMEN})(T.p)`);
    pruefe(k1 !== k0 && k1.startsWith("synth/") && !stimmen1.includes(k0), `„raus“: ${k0} → ${k1} – auch Filterfahrten und zweite Stimme sind frei davon`);
    pruefe(await T("JSON.stringify(T.p.muster.map((m) => m.spuren[5]))") === noten, "die Noten bleiben");
    await T("A.rueckgaengig()");
    const gleich = await T(`[0, 1, 2, 3].map((w) => [0.2, 0.45, 0.7].map((cc) => [0.1, 0.45, 0.8].map((r) => { const q = JSON.parse(JSON.stringify(T.p)); Object.assign(q.spuren[5].p, { typ: 1, wave: w, cut: cc, res: r }); return synthKennung(q.spuren[5]) === py("spur_kennung", q, 5); }))).flat(2).every(Boolean)`);
    pruefe(gleich === true && (await T("I().wellen")).length === 4 && (await T("I().wellen[3]")) === "Dreieck", "vier Wellen (neu: Dreieck) – JavaScript und Python rechnen die Kennung gleich");

    console.log("— Synth-Helligkeit");
    await T("A.menue()");
    await warte(100);
    if (!(await p.isVisible("#synth-hell"))) { await p.click('#blatt [data-a="klapp"][data-v="menue:master"]'); await warte(150); }
    pruefe(await p.isVisible("#synth-hell"), "☰ → Mastering: die Zeile „Synth-Helligkeit“ ist da");
    pruefe(/an/.test(await p.getAttribute('#synth-hell [data-v="0.4"]', "class")) && /Grundwert/.test(await p.textContent('#synth-hell [data-v="0.4"]')), "Grundwert 40 % ist gewählt");
    const mass = await p.evaluate(() => [...document.querySelectorAll("#synth-hell button")].map((x) => x.getBoundingClientRect().height));
    pruefe(mass.length === 6 && Math.min(...mass) >= 30, `sechs Stufen von „dunkel“ bis „hell“ (Knöpfe ${Math.round(Math.min(...mass))} px hoch)`);
    await p.click('#synth-hell [data-v="0"]');
    await warte(150);
    pruefe(await T("T.e.synth_hell") === 0 && await T("(T.masterW || []).some((x) => x[0] === 25 && x[1] === 0)"), "„dunkel“ antippen: gemerkt, und der Wert geht mit dem Mastering an den Klang-Kern (Nummer 25)");
    pruefe(/an/.test(await p.getAttribute('#synth-hell [data-v="0"]', "class")), "… die Stufe leuchtet, das Blatt bleibt offen");
    await p.screenshot({ path: `${fotos}/synth-helligkeit.png` });
    await p.click('#synth-hell [data-v="0.4"]');
    await warte(150);
    pruefe(await T("T.e.synth_hell") === 0.4 && await T("(T.masterW || []).some((x) => x[0] === 25 && Math.abs(x[1] - 0.4) < 1e-6)"), "zurück auf den Grundwert");
    const breite = await p.evaluate(() => { const b_ = document.querySelector("#blatt"); return b_.scrollWidth <= b_.clientWidth + 1; });
    pruefe(breite, "das Blatt ragt nicht seitlich hinaus");
  } finally { await b.close(); }
  console.log(fehler.length ? `\n${fehler.length} Fehler (von ${geprueft} Prüfungen):\n - ` + fehler.join("\n - ") : `\nAlles in Ordnung (${geprueft} Prüfungen).`);
  process.exit(fehler.length ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
