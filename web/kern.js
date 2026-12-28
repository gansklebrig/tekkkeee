/* Tekk-Maschine für Android – Maschinenraum: Start, Würfel (Python), Ton, Klänge laden, Projekt senden, Speichern.
 * Die Oberfläche (ui.js) ruft nur die Funktionen von hier auf. */
"use strict";

const NT = 8, NSTEP = 64, NPAT = 16;
const T = {                                    // alles, was gerade gilt
  p: null,                                     // das Projekt (gleiches Format wie auf dem Zynthian)
  info: null, klaenge: null,
  spur: 0, seite: 0, cur: 0, ansicht: "raster",
  z: null, spielt: false, pos: 0, lauf: 0,
  vorgabe: [100, 0, 1, 100, 1, 0, 0],
  rueck: [], solo: 0, live: {}, figurNr: {}, figurName: {},
  e: { stil: "Tekk", art: "Gemischt", lied: false, folgen: true, autofill: 0, metronom: false, stotter: 0, im_takt: true, weich: true, xy: "fres", halten: false, bank: "vol" },
};
let pyRuf = null, ctx = null, knoten = null, tonBereit = false;
const geladen = new Map();                     // Sample-Platz → { versprechen, zeit }
let ladeZaehler = 0;

function py(name, ...argumente) {
  if (!pyRuf) throw new Error("Der Würfel lädt noch");
  return JSON.parse(pyRuf(name, JSON.stringify(argumente)));
}
const SOFORT = { sample: 1, sample_weg: 1, trig: 1, los: 1, play: 1, takt: 1 };
/* Gürtel und Hosenträger für die Werte, die in den Klang-Kern gehen (ab 1.62). Ein Regler-Wert, der als leerer Text, als NaN
   oder als Unendlich ankäme (Schieber-Ereignis ohne Wert, Komma statt Punkt, Division durch null in einer Normierung,
   dB→linear mit log(0)), vergiftet sonst die Summe – und ein einziges NaN in Filter, Hall oder Begrenzer bleibt NaN.
   Der Kern wirft solche Werte selbst weg (tm_set_p/tm_set_g), ton.js auch; hier ist die dritte Schranke, und nur hier
   lässt sich noch melden, WO es herkam. Verworfen wird einzeln: der Rest des Befehls-Schwalls läuft weiter. */
let krummGemeldet = 0;
function endlich(v) { return typeof v === "number" ? (v === v && v > -1e9 && v < 1e9) : false; }
function tonPruefen(b) {
  if (b.c !== "p" && b.c !== "g") return true;
  const k = b.c === "p" ? b.k : (typeof b.k === "string" ? T.GI[b.k] : b.k);
  const ok = endlich(b.v) && k != null && k === (k | 0) && k >= 0 && (b.c !== "p" || (b.t === (b.t | 0) && b.t >= 0 && b.t < NT));
  if (!ok) {
    console.warn("Krummer Wert für den Klang-Kern – verworfen:", JSON.stringify(b));
    if (Date.now() - krummGemeldet > 5000 && window.melde) { krummGemeldet = Date.now(); window.melde("Ein Regler-Wert war ungültig und wurde übergangen", 2.5); }
  }
  return ok;
}
function ton(b) {
  if (!knoten || !tonPruefen(b)) return;
  /* Wartet ein gewürfelter Track noch auf die nächste Eins, reihen sich spätere Änderungen dahinter ein –
     sonst würde der wartende Track sie gleich wieder überschreiben. */
  if (T.taktOffen && !SOFORT[b.c]) knoten.port.postMessage({ c: "takt", befehle: [b] });
  else knoten.port.postMessage(b);
}
function hexBytes(h) { const a = new Uint8Array(h.length >> 1); for (let i = 0; i < a.length; i++) a[i] = parseInt(h.substr(i * 2, 2), 16); return a; }
function wandeln(b) { return b.c === "schritte" ? { c: "schritte", m: b.m, t: b.t, d: hexBytes(b.d) } : ((b.c === "zusatz" || b.c === "lang") ? Object.assign({}, b, { d: hexBytes(b.d || "") }) : b); }
function lager(key, standard) { try { const v = localStorage.getItem(key); return v == null ? standard : JSON.parse(v); } catch (e) { return standard; } }
function lagern(key, wert) { try { localStorage.setItem(key, JSON.stringify(wert)); return true; } catch (e) { return false; } }

// ------------------------------------------------------------------------------------------------ Start
/* Schneller Start (ab 1.57). Die Oberfläche wartet nicht mehr auf Python:
 *   1. Sofort: Klang-Liste und api.info() liegen fertig in start.js; der zuletzt gemerkte Stand („tekk.schnell“: Track, seine Befehle
 *      für den Klang-Kern, Mastering-Werte) kommt aus dem Speicher des Geräts → das Bild steht, der Klang-Kern (97 KB WebAssembly)
 *      und die Klänge DIESES Tracks laden → Play geht.
 *   2. Dahinter: der Würfel (Python) lädt aus dem Speicherabbild (wuerfel.js). Bis er da ist, gehen Play/Stop und die Seiten;
 *      alles, was den Würfel braucht, ist gesperrt (ui2.js) – ein Tipp auf den Würfel wird gemerkt und danach ausgeführt.
 *   3. Zuletzt, in Ruhe: die übrigen Werk-Klänge.
 * Allererster Start: ein fertig gewürfelter Track aus dem Bau (erst-<n>.json). Erster Start nach einem Update: der gemerkte Track
 * wird gezeigt (wenn es einen gibt), spielbar ist er, sobald der Würfel ihn in die neue Fassung übersetzt hat – solange läuft der
 * Lade-Streifen. Die Zeiten je Phase stehen in tekkStart (☰ → ganz unten „Start: …“ und im Bewertungs-Bericht). */
let kernBereit = false, tonFertig = false;
function kernDa() { return kernBereit; }
function tonDa() { return tonFertig; }

function schnellLesen() {
  const s = lager("tekk.schnell", null);
  if (!s || !s.p || !Array.isArray(s.p.spuren) || s.p.spuren.length !== NT || !Array.isArray(s.p.muster)) return null;
  s.voll = s.bau === T.bau && s.nr != null && s.nr === lager("tekk.aktuell.nr", null) && Array.isArray(s.befehle);
  return s;
}
async function erstHolen() {                       // allererster Start: einer der fertig gewürfelten Tracks aus dem Bau
  const n = window.TEKK_START.erst | 0;
  if (!n) return null;
  try {
    const r = await fetch("erst-" + Math.floor(Math.random() * n) + ".json");
    if (!r.ok) return null;
    const s = await r.json();
    s.voll = Array.isArray(s.befehle);
    return s;
  } catch (e) { return null; }
}
/* Den gemerkten Stand an den Klang-Kern schicken – dasselbe wie allesSenden(), nur mit den gemerkten Befehlen statt mit Python. */
async function schnellSenden(s) {
  const p = T.p;
  await Promise.all(p.spuren.map((_, t) => spurKlangLaden(t)).concat([zweitKlangLaden()]));
  s.befehle.map(wandeln).concat(einstBefehle()).forEach(ton);
  ton({ c: "muster", m: p.akt, kette: true });
  if (s.master) { T.masterW = s.master; ton({ c: "master", w: s.master }); }
}

async function starten(melden, zeigen) {
  startMarke("skripte");
  const S = window.TEKK_START, st = window.tekkStart;
  T.e = Object.assign(T.e, lager("tekk.e", {}));
  // Mit welcher Seite die App startet (Menü → „Startseite“); ohne Angabe die Start-Seite
  T.ansicht = ["start", "raster", "klang", "mischer", "live"].includes(T.e.start_seite) ? T.e.start_seite : "start";
  T.klaenge = S.klaenge; T.info = S.info; T.bau = S.bau;
  T.GI = {}; T.info.G.forEach((n, i) => { T.GI[n] = i; });
  T.PI = {}; T.info.P.forEach((n, i) => { T.PI[n] = i; });
  T.web = !window.Android && /^https?:$/.test(location.protocol);       // als Web-App im Browser (iPhone, iPad, Rechner) statt in der Android-Hülle
  startMarke("klangliste");
  // Der gemerkte Stand: sofort das Bild
  let schnell = schnellLesen();
  const gepackt = lager("tekk.aktuell", null);
  const erstV = !schnell && !gepackt ? erstHolen() : null;
  /* Der Klang-Kern zuerst, der Würfel dahinter: er beginnt erst zu laden, wenn das Bild steht und Play geht (tonLos) –
     sonst bremst er genau das aus (gemessen: rund eine Sekunde später „Play geht“, ohne dass der Würfel früher da wäre). */
  let tonLos;
  const vorher = new Promise((weiter) => { tonLos = weiter; });
  /* Das Abbild wurde in Chromium gezogen und ist nur dort geprüft (Android-Web-Ansicht, Chrome). Safari und Firefox starten
     Python lieber wie früher – das Bild und der Ton stehen auch dort sofort. */
  const mitAbbild = !!S.abbild && /Chrome\/\d+/.test(navigator.userAgent) && !/[?&]ohneabbild/.test(location.search);
  const anteile = { py_abbild: 0.45, py_wasm: 0.6, pyodide: 0.75, py_dateien: 0.82, py_import: 0.9 };
  const fort = (name) => { startMarke(name); if (anteile[name]) { melden("Würfel", anteile[name]); if (window.kernFortschritt) window.kernFortschritt(anteile[name]); } };
  const wuerfelV = Wuerfel.laden({ frei: T.klaenge.frei, geschmack: lager("tekk.geschmack", { gut: {}, raus: [] }), abbild: mitAbbild, marke: fort, vorher });
  wuerfelV.catch(() => {});
  const tonV = tonStarten().then(() => startMarke("kern_wasm"));
  tonV.catch(() => {});
  melden("Würfel", 0.2);
  if (erstV) schnell = await erstV;
  st.weg = !schnell ? "ohne gemerkten Stand" : (schnell.bau === undefined ? "erster Start" : (schnell.voll ? "gemerkter Stand" : "gemerkter Stand, andere Fassung"));
  if (schnell) {
    T.p = schnell.p;
    T.aendNr = 1;
    if (schnell.ui) { T.padBaenke = schnell.ui.padBaenke || null; T.padKats = schnell.ui.padKats || null; T.pads = schnell.ui.pads || null; }
    startMarke("stand");
    if (!zeigen()) { T.p = null; schnell = null; st.weg += " (ließ sich nicht zeichnen)"; }
  }
  if (schnell && schnell.voll) {
    try {
      await tonV;
      await schnellSenden(schnell);
      tonFertig = true;
      startMarke("ton_moeglich");
      if (window.tonBereitMelden) window.tonBereitMelden();
    } finally { tonLos(); }
  } else {
    tonV.then(tonLos, tonLos);                     // (ohne spielbaren Stand: der Würfel gleich nach dem Klang-Kern)
  }
  // Der Würfel ist da
  const w = await wuerfelV;
  await tonV;
  pyRuf = w.ruf;
  st.wuerfel = w.weg + (Wuerfel.laden.abbildFehler ? " (Abbild: " + Wuerfel.laden.abbildFehler + ")" : "");
  try { py("einfluss", T.e.wuerfel_bewertungen !== false); } catch (e) { /* älterer Würfel ohne den Schalter */ }
  try { py("liedlaenge", T.e.lied_laenge || "lang"); } catch (e) { /* älterer Würfel: eine Länge */ }
  try { py("ueberraschungen", T.e.ueberraschungen || "selten"); } catch (e) { /* älterer Würfel ohne Überraschungen */ }
  try { py("klaenge_stimmen", T.e.klaenge_stimmen !== false, null); } catch (e) { /* älterer Würfel ohne den Schalter */ }
  startMarke("wuerfel_da");
  if (!(schnell && schnell.voll)) {
    melden("Klänge", 0.95);
    let p = null;
    if (gepackt) { try { p = py("entpacken", gepackt); } catch (e) { p = null; } }
    if (p) { try { p = py("bann_pruefen", p).p || p; } catch (e) { /* Würfel vor 1.46 */ } }      // der gemerkte Stand spielt keine inzwischen verbannte Synth-Sorte
    if (!p) p = py("wuerfeln", null, T.e.stil, T.e.art, 0, T.e.melodie_boegen || "bogen", T.e.zweite_stimme || "drop", null, null, T.e.extra_spuren || "voll", T.e.extra_db | 0);
    T.p = p;
    startMarke("stand");
    await allesSenden();
    tonFertig = true;
    startMarke("ton_moeglich");
    if (!schnell) zeigen();
    if (window.tonBereitMelden) window.tonBereitMelden();
  }
  if (schnell && schnell.voll) bannPruefen();      // der schnell gestartete Stand (auch der vorgewürfelte Erst-Track) kennt die Bann-Liste noch nicht
  kernBereit = true;
  startMarke("bedienbar_ganz");
  melden("Fertig", 1);
  schnellFaellig = true;
  setTimeout(schnellSichern, 1500);                // den Stand für den nächsten Start merken (auch nach einem Update gleich wieder schnell)
  werkNachladen();
}

/* Die Werk-Klänge (die 31 eingebauten) gehören nicht mehr zum Start: sie kommen danach einzeln und mit Pausen – läuft Musik,
   mit längeren, damit die Oberfläche nicht ruckelt. Der Ton selbst hängt nicht daran (eigener Faden, eigene Klänge schon geladen). */
async function werkNachladen() {
  for (let i = 0; i < T.klaenge.werk.length; i++) {
    if (geladen.has(i)) continue;
    await new Promise((weiter) => setTimeout(weiter, T.spielt ? 450 : 120));
    try { await klangLaden(i); } catch (e) { /* gemeldet wird in klangLaden */ }
  }
  startMarke("klaenge_alle");
}

// Klang laden: Opus – und wo der Browser Opus nicht entpacken kann (Safari vor iOS 18.4), derselbe Klang als FLAC (nur in der Web-App dabei)
let ohneOpus = false;
async function klangHolen(slot) {
  const holen = async (endung) => {
    const r = await fetch("k/" + slot + endung);
    if (!r.ok) throw new Error("Klang " + slot + endung + ": " + r.status);
    return ctx.decodeAudioData(await r.arrayBuffer());
  };
  if (!ohneOpus) {
    try { return await holen(".opus"); } catch (e) { if (!(T.klaenge && T.klaenge.flac)) throw e; ohneOpus = true; }
  }
  return holen(".flac");
}

let weckerDa = false;
async function tonStarten() {
  const AC = window.AudioContext || window.webkitAudioContext;
  try { ctx = new AC({ sampleRate: 48000, latencyHint: "interactive" }); } catch (e) { ctx = new AC(); }
  try { if (navigator.audioSession) navigator.audioSession.type = "playback"; } catch (e) { /* iPhone: Ton auch bei „Stumm“-Schalter – wo es das nicht gibt, egal */ }
  const wasm = await (await fetch("tekk.wasm")).arrayBuffer();
  await ctx.audioWorklet.addModule("ton.js");
  const GI = {};
  ["bpm", "swing", "vol", "dly_time", "dly_fb", "dly_mix", "rev_size", "rev_mix", "rev_damp", "filter", "fres", "drive", "sc_time", "in_gain", "in_dly",
    "in_rev", "clock_src", "clock_out", "stutter", "breakmask", "fill", "build", "root", "metro", "in_mon", "midi_track", "midi_ch", "transpose", "rec",
    "solomask", "notes_out", "scale", "folge_n", "folge_steps", "fx2_art", "fx2_rate", "fx2_tiefe", "fx2_mix", "f0", "f1", "f2", "f3", "f4", "f5", "f6", "f7"]
    .forEach((n, i) => { GI[n] = i; });
  knoten = new AudioWorkletNode(ctx, "tekk-ton", { numberOfInputs: 0, numberOfOutputs: 1, outputChannelCount: [2], processorOptions: { wasm, GI } });
  await new Promise((gut, schlecht) => {
    knoten.port.onmessage = (e) => {
      const d = e.data;
      if (d instanceof Float32Array) return zustand(d);
      if (d.taktFertig) { T.taktOffen = false; return; }
      if (d.geladen !== undefined) return;
      if (d.bereit !== undefined) { tonBereit = d.bereit; T.rate = d.rate; return d.bereit ? gut() : schlecht(new Error("Der Klang-Kern startet nicht")); }
      if (d.fehler && window.melde) window.melde("Ton: " + d.fehler, 4);
    };
    /* Wirft der Ton-Rückruf eine Ausnahme, stellt der Browser den Worklet still – für immer. Bis 1.60 stand hier nur
       „App neu starten“; jetzt baut der Wächter den Ton-Weg selbst neu auf (die Grundregel: der Ton reißt nie ab). */
    knoten.onprocessorerror = () => { tonHinueber("Ton-Faden gestorben"); schlecht(new Error("Ton-Faden")); };
  });
  knoten.connect(ctx.destination);
  tonLebt = performance.now();
  if (!weckerDa) {
    weckerDa = true;
    const wecken = () => { if (ctx && ctx.state !== "running") { try { ctx.resume(); } catch (e) { /* egal */ } } };
    document.addEventListener("pointerdown", wecken, true);
    document.addEventListener("visibilitychange", () => { if (!document.hidden) wecken(); });
    setInterval(tonWache, 500);
  }
}

/* ---------------------------------------------------------------- Ton-Wächter (ab 1.62)
   Die Grundregel lautet: der Ton reißt nie ab. Es gibt aber drei Arten, wie der Web-Ton stehen bleiben kann, ohne dass die
   Oberfläche etwas merkt – und aus keiner kam man bis 1.61 ohne App-Neustart zurück:
     • der AudioContext wird angehalten (das System nimmt den Ton weg, Anruf, Kopfhörer, Doze) und resume() greift nicht,
     • der Ton-Faden (AudioWorklet) stirbt an einer Ausnahme im Rückruf – der Browser stellt ihn dauerhaft still,
     • die Verbindung zum Ausgang ist weg.
   Der Worklet meldet seinen Zustand rund 37-mal je Sekunde. Bleibt diese Meldung länger als 1,5 s aus, obwohl der Ton
   bereit ist, dann läuft der Rückruf nicht mehr: erst sanft wecken (resume + neu verbinden), und hilft das binnen 1,2 s
   nicht, den ganzen Ton-Weg neu aufbauen – mit demselben Track, an derselben Stelle, und mit Play wieder an. */
let tonLebt = 0, tonHeilt = false, tonHeilZeit = 0, tonHeilungen = 0;
/* Sollte gerade etwas zu hören sein? (Play läuft, die Summe ist aufgedreht und mindestens eine Spur ist weder stumm
   noch vom Solo ausgeblendet und hat Pegel.) Nur dann heißt „kein Pegel“ auch wirklich „kaputt“ – wer alles stumm
   schaltet, soll keinen Neustart des Ton-Wegs bekommen. */
function sollteKlingen() {
  if (!T.spielt || !T.p || !(T.p.g.vol > 0)) return false;
  const solo = T.solo | 0;
  return T.p.spuren.some((sp, t) => !sp.p.mute && sp.p.vol > 0 && (!solo || (solo >> t & 1)));
}
let wacheZaehler = 0, stillSeit = 0, stillVersucht = 0;
function tonWache() {
  if (!tonFertig || tonHeilt || !ctx || !knoten) return;
  /* Zweiter Fall: der Ton-Faden lebt und meldet, aber aus dem Kern kommt kein einziger Pegel, obwohl etwas klingen müsste.
     Erst noch einmal den ganzen Track hinschicken (das kostet keine Lücke), und hilft auch das nicht, den Ton-Weg neu. */
  if (T.z && performance.now() - tonLebt < 1500) {
    if (!sollteKlingen() || T.z[13] > 0 || T.z[14] > 0) { stillSeit = 0; stillVersucht = 0; }
    else if (!stillSeit) stillSeit = performance.now();
    else if (performance.now() - stillSeit > 2500) {
      stillSeit = performance.now();
      if (!stillVersucht++ && pyRuf && kernBereit) { console.warn("Ton-Wächter: kein Pegel, obwohl etwas klingen müsste – Track noch einmal hin"); allesSenden().catch(() => {}); }
      else if (stillVersucht > 1) { stillSeit = 0; stillVersucht = 0; tonHinueber("Kern bleibt still"); }
    }
  }
  /* Eine abgerissene Verbindung zum Ausgang meldet der Worklet nicht – er rechnet weiter und schickt weiter Pegel.
     Darum alle 4 s einfach noch einmal verbinden: eine schon bestehende Verbindung ändert das nicht (Web-Audio zählt
     ein Paar nur einmal), eine verlorene ist damit wieder da. */
  if (++wacheZaehler % 8 === 0) { try { knoten.connect(ctx.destination); } catch (e) { /* egal */ } }
  if (performance.now() - tonLebt < 1500) return;
  tonHinueber(ctx.state !== "running" ? "Ton angehalten (" + ctx.state + ")" : "kein Pegel vom Ton-Faden");
}
function tonHinueber(grund) {
  if (tonHeilt || !tonFertig) return;
  if (performance.now() - tonHeilZeit < 8000) return;            // nicht im Kreis: höchstens alle 8 s ein Versuch
  tonHeilt = true; tonHeilZeit = performance.now();
  console.warn("Ton-Wächter:", grund);
  tonRetten(grund).catch((e) => { console.warn("Ton-Wächter:", e); if (window.melde) window.melde("Der Ton lässt sich nicht neu starten – bitte die App neu starten", 10); })
    .then(() => { tonHeilt = false; tonHeilZeit = performance.now(); });
}
async function tonRetten(grund) {
  // 1. sanft: anhalten aufheben und neu verbinden – das genügt, wenn nur der Kontext schlief
  try { if (ctx.state !== "running") await ctx.resume(); } catch (e) { /* egal */ }
  try { knoten.connect(ctx.destination); } catch (e) { /* schon verbunden: egal */ }
  await new Promise((w) => setTimeout(w, 1200));
  if (performance.now() - tonLebt < 1200) {                      // der Pegel ist zurück
    tonHeilungen++;
    if (window.melde) window.melde("Ton neu gestartet", 2.5);
    console.warn("Ton-Wächter: Ton war angehalten und läuft wieder (" + grund + ")");
    return;
  }
  // 2. hart: ganzer Ton-Weg neu – neuer Kontext, neuer Ton-Faden, Klänge und Track noch einmal hin
  const spielte = T.spielt, pos = T.lauf;
  const alt = ctx, altK = knoten;
  try { altK.port.onmessage = null; altK.onprocessorerror = null; altK.disconnect(); } catch (e) { /* egal */ }
  knoten = null; tonFertig = false; T.taktOffen = false;
  geladen.clear();                                               // die Klänge lagen im Speicher des alten Kerns
  try { await alt.close(); } catch (e) { /* egal */ }
  await tonStarten();
  const s = schnellLesen();
  if (pyRuf && kernBereit) await allesSenden();
  else if (s && s.voll) await schnellSenden(s);                  // Würfel noch nicht da: der gemerkte Stand reicht zum Weiterspielen
  tonFertig = true;
  if (spielte) ton({ c: "play", an: 1, m: pos });               // derselbe Track, dieselbe Variation – der Track läuft weiter
  tonHeilungen++;
  if (window.melde) window.melde("Ton neu gestartet", 3);
  if (window.zeichnen) window.zeichnen();
  console.warn("Ton-Wächter: Ton-Weg neu aufgebaut (" + grund + "), Nr. " + tonHeilungen);
}
window.tekkTonStand = () => ({ heilungen: tonHeilungen, lebt: Math.round(performance.now() - tonLebt), ctx: ctx ? ctx.state : "–" });

let huelleWeiss = false;
window.tekkStopp = () => { if (T.spielt) A.spiel(); };      // „Stopp“ in der Benachrichtigung = derselbe Weg wie der Knopf (A steht in ui2.js)
function zustand(z) {
  T.z = z;
  tonLebt = performance.now();                   // Lebenszeichen des Ton-Fadens (siehe tonWache)
  T.spielt = z[0] > 0.5;
  if (T.spielt !== huelleWeiss) {                // die Android-Hülle hält die App im Hintergrund wach, solange Musik läuft (ab 1.79)
    huelleWeiss = T.spielt;
    try { if (window.Android && Android.spielt) Android.spielt(huelleWeiss); } catch (e) { /* Browser, ältere Hülle */ }
  }
  T.pos = z[1] | 0;
  T.lauf = z[2] | 0;
  if (T.wechsel) wechselSchritt(z);
  regieSchritt(z);
  if (window.takt) window.takt(z);
}

// ------------------------------------------------------------------------------------------------ Klänge
function klangLaden(slot, anspielen) {
  let g = geladen.get(slot);
  if (g) {
    g.zeit = ++ladeZaehler;
    if (anspielen != null) g.versprechen.then(() => ton({ c: "trig", t: anspielen, n: 0, v: 110 }));
    return g.versprechen;
  }
  const versprechen = (async () => {
    const puffer = await klangHolen(slot);
    let d = puffer.getChannelData(0);
    const max = Math.floor(puffer.sampleRate * 30);
    if (d.length > max) d = d.subarray(0, max);
    d = new Float32Array(d);
    const g2 = geladen.get(slot);
    if (g2) g2.bytes = d.length * 4;
    const [h1, h2] = oktaven(d);
    if (g2) g2.bytes += ((h1 ? h1.length : 0) + (h2 ? h2.length : 0)) * 4;
    const b = { c: "sample", slot, d, h1, h2 };
    if (anspielen != null) b.trig = anspielen;
    knoten.port.postMessage(b, [d.buffer].concat(h1 ? [h1.buffer] : [], h2 ? [h2.buffer] : []));
  })().catch((e) => { geladen.delete(slot); if (window.melde) window.melde("Ein Klang lässt sich nicht laden (" + slot + ")", 3); throw e; });
  geladen.set(slot, { versprechen, zeit: ++ladeZaehler, bytes: 0 });
  aufraeumen();
  return versprechen;
}

/* Für hoch gestimmte Töne: dieselbe Aufnahme mit halber und viertel Abtastrate, vorher tiefpass-gefiltert (Halbband, 47 Abgriffe,
   Blackman) – dieselben Zahlen wie klang.py am Zynthian. Die Ton-Maschine liest ab rund +6 Halbtönen daraus, sonst kratzt es. */
const HALBBAND = (() => {
  const n = 47, h = new Float64Array(n);
  let s = 0;
  for (let i = 0; i < n; i++) {
    const k = i - (n - 1) / 2, w = 0.42 - 0.5 * Math.cos(2 * Math.PI * i / (n - 1)) + 0.08 * Math.cos(4 * Math.PI * i / (n - 1));
    h[i] = (k === 0 ? 0.5 : Math.sin(Math.PI * 0.5 * k) / (Math.PI * k)) * w; s += h[i];
  }
  for (let i = 0; i < n; i++) h[i] /= s;
  return h;
})();
function halbieren(x, n) {
  if (n < 64) return null;
  const m = n >> 1, y = new Float32Array(m), h = HALBBAND;
  for (let j = 0; j < m; j++) {
    let a = 0;
    const c = 2 * j - 23;
    const von = Math.max(0, -c), bis = Math.min(47, n - c);
    for (let i = von; i < bis; i++) a += x[c + i] * h[i];
    y[j] = a;
  }
  return y;
}
function oktaven(d) { const h1 = halbieren(d, d.length); return [h1, h1 ? halbieren(h1, h1.length) : null]; }

function aufraeumen() {                          // beim Stöbern im Regal sammeln sich Klänge an: die ältesten unbenutzten wieder freigeben
  let summe = 0;
  for (const g of geladen.values()) summe += g.bytes;
  if (geladen.size <= 72 && summe <= 96e6) return;
  const gebraucht = new Set(T.klaenge.werk.map((_, i) => i));
  if (T.p) T.p.spuren.forEach((sp) => gebraucht.add(sp.p.sample | 0));
  for (const s of zweitPlaetze()) gebraucht.add(s);     // der eigene Klang der zweiten Stimme bleibt geladen
  const alt = [...geladen.entries()].filter(([s]) => !gebraucht.has(s)).sort((a, b) => a[1].zeit - b[1].zeit);
  for (const [slot, g] of alt) {
    if (geladen.size <= 56 && summe <= 72e6) break;
    summe -= g.bytes;
    geladen.delete(slot);
    ton({ c: "sample_weg", slot });
  }
}

function spurPlatz(t) {
  /* Spur mit mitgeliefertem Klang („frei/kick Tek“): der Platz ergibt sich aus dem Namen (die Liste kann mit neuen Versionen wachsen) */
  const sp = T.p.spuren[t], name = sp.eigen || "";
  if (name.startsWith("frei/")) {
    const i = T.klaenge.frei.indexOf(name.slice(5));
    if (i < 0) { sp.eigen = ""; sp.p.sample = 0; } else sp.p.sample = T.klaenge.frei_ab + i;
  } else if (name) sp.p.sample = 0;               // eigene WAV vom Zynthian: gibt es am Handy nicht
  else if (!(sp.p.sample >= 0 && sp.p.sample < T.klaenge.werk.length)) sp.p.sample = 0;
  return sp.p.sample | 0;
}

/* Eigener Klang der zweiten Stimme (ab Tekk-Maschine 1.54): sein Sample-Platz und die seiner Lagen – wie bei einer Spur aus
   dem Namen gerechnet, damit die Liste mit neuen Versionen wachsen darf. */
function zweitPlaetze() { return zweitePlaetze().concat(extraPlaetze()); }
/* … und die der Extra-Spuren (ab Tekk-Maschine 1.101) */
function extraPlaetze() {
  const x = T.p && T.p.extra, raus = [];
  if (!x || !Array.isArray(x.spuren) || !T.p.extras || T.p.extras === "aus") return raus;
  const platz = (n) => { const i = String(n || "").startsWith("frei/") ? T.klaenge.frei.indexOf(n.slice(5)) : -1; if (i >= 0) raus.push(T.klaenge.frei_ab + i); };
  for (const sp of x.spuren) { platz(sp.klang); for (const e of (sp.lagen || [])) platz(e && e[0]); }
  return raus;
}
function zweitePlaetze() {
  const z = T.p && T.p.zweit, name = (z && z.klang) || "";
  if (!name.startsWith("frei/")) return [];
  const i = T.klaenge.frei.indexOf(name.slice(5));
  if (i < 0) return [];
  const raus = [T.klaenge.frei_ab + i];
  for (const e of (z.lagen || [])) {
    const n2 = String((e && e[0]) || "");
    if (!n2.startsWith("frei/")) continue;
    const j = T.klaenge.frei.indexOf(n2.slice(5));
    if (j >= 0) raus.push(T.klaenge.frei_ab + j);
  }
  return raus;
}

function zweitKlangLaden() {
  return Promise.all(zweitPlaetze().map((s) => klangLaden(s).catch(() => {})));
}

function spurKlangLaden(t, anspielen) {
  const sp = T.p.spuren[t];
  if (sp.p.typ >= 0.5) { if (anspielen) vorhoeren(t); return Promise.resolve(); }
  return klangLaden(spurPlatz(t), anspielen ? t : null).catch(() => {});
}

let vorhoerAus = null;
function vorhoeren(t, note) {
  const syn = T.p.spuren[t].p.typ >= 0.5;
  ton({ c: "trig", t, n: note == null ? (syn ? T.vorgabe[1] : 0) : note, v: 110 });
  if (syn) { clearTimeout(vorhoerAus); vorhoerAus = setTimeout(() => ton({ c: "los", t }), 260); }
}

// ------------------------------------------------------------------------------------------------ zur Ton-Maschine
function einstBefehle() {
  return [{ c: "g", k: "metro", v: T.e.metronom ? 1 : 0 }, { c: "g", k: "solomask", v: T.solo },
    { c: "kette", an: ketteAn(), liste: T.p.kette || [], n: T.p.kette_n || [] }, { c: "autofill", n: T.bearbeiten ? 0 : T.e.autofill | 0 },
    { c: "akzente", an: T.e.akzente !== false && !regieAn() && !T.bearbeiten }];   // (die Regie macht dann die Übergänge zwischen den Teilen)
}
/* „✎ Halten“ (Bearbeiten wie an einem Step-Sequencer): solange es an ist, wiederholt die Wiedergabe die bearbeitete Variation –
   die Lied-Kette, Auto-Fill und die Regie (Fills, Übergänge, Entwicklung) ruhen, der Takt läuft weiter. */
/* „Kette hält“ (ab 1.54, wie Tekk-Maschine 1.37): die Lied-Kette wartet, die laufende Variation wiederholt sich – Fills und
   Entwicklung der Regie spielen weiter, nur weitergeschaltet wird nicht. */
function ketteAn() { return !!T.e.lied && !T.bearbeiten && !T.ketteHaelt; }

async function allesSenden(imTakt) {
  const p = T.p;
  wechselAbbrechen();                            // was jetzt kommt, ersetzt alles – ein laufender Übergang ist damit erledigt
  await Promise.all(p.spuren.map((_, t) => spurKlangLaden(t)).concat([zweitKlangLaden()]));
  if (p !== T.p) return;                         // inzwischen wurde schon wieder gewürfelt
  const liste = py("befehle", p).map(wandeln).concat(einstBefehle());
  if (imTakt && T.spielt) {
    let m = T.lauf;                              // läuft gerade eine Variation, die es im neuen Track nicht gibt: auf eine gefüllte wechseln
    const leer = py("muster_leer_liste", p);
    if (leer[m]) m = leer[p.akt] ? Math.max(0, leer.indexOf(false)) : p.akt;
    p.akt = m;
    liste.push({ c: "muster", m, kette: true });
    ton({ c: "takt", befehle: liste, weich: T.e.weich !== false, vol: T.PI.vol });
    T.taktOffen = true;
  } else {
    liste.forEach(ton);
    ton({ c: "muster", m: p.akt, kette: true });
  }
  masterSenden();
  T.seite = Math.min(T.seite, ((p.muster[p.akt].len - 1) / 16) | 0);
  geaendert();
  if (window.zeichnen) window.zeichnen();
}

/* Weicher Übergang beim Würfeln – derselbe Plan wie auf dem Zynthian (wechsel.py läuft im Würfel-Kern mit). Die Ton-Maschine meldet
   rund 37-mal je Sekunde ihren Stand; mit jedem Stand fährt der Übergang seine Blenden weiter und schickt vor jeder Eins, was fällig ist. */
function wechselAntwort(a) {
  a.befehle.map(wandeln).forEach(ton);
  wuerfelFort(a.laeuft ? a.fort : null);
  if (a.text && window.melde) window.melde(a.text, 5);
  if (T.wechsel && !a.laeuft) wechselFertig(a.alles);
}
function wechselSchritt(z) {
  // hat der Nutzer inzwischen etwas am neuen Track geändert, bekommt der Übergang den Stand (sonst würde er es am Ende zurückdrehen)
  // (auch die Schritte: der Übergang schickt die Spuren des neuen Tracks Etappe für Etappe – ohne sie überschrieb er,
  //  was man im Raster während des Übergangs gesetzt oder gelöscht hatte, und es kam nie im Klang-Kern an)
  /* Solange ein Finger an einem Regler zieht, geht der Stand NICHT mit (ab 1.62): sonst wanderte bei jeder Finger-Bewegung
     der ganze Track durch JSON in den Würfel – 37-mal je Sekunde, je Finger. Das hat auf dem Handy den Haupt-Faden
     sekundenlang belegt. Losgelassen wird einmal nachgereicht (T.aendNr bleibt ungleich, also kommt es im nächsten Takt). */
  let stand = null;
  if (T.aendNr !== T.wechselNr && !(window.reglerZieht && window.reglerZieht())) { T.wechselNr = T.aendNr; stand = { g: T.p.g, p: T.p.spuren.map((sp) => sp.p), mu: T.p.muster }; }
  try { wechselAntwort(py("wechsel_schritt", Array.from(z.subarray(0, 8)), stand)); }
  catch (e) { wechselFertig(true); if (window.melde) window.melde("Übergang abgebrochen: " + e, 4); }
}
/* Solange der Übergang läuft, füllt sich der Würfel oben von links und blinkt – danach ist er wieder normal. */
function wuerfelFort(anteil) {
  const w = document.getElementById("wurf");
  if (!w) return;
  if (anteil == null) { w.style.background = ""; w.classList.remove("uebergang"); return; }
  const p = Math.round(Math.max(0.02, Math.min(1, anteil)) * 100);
  w.style.background = `linear-gradient(90deg, rgba(242,163,58,.55) ${p}%, transparent ${p}%)`;
  w.classList.add("uebergang");
}
function wechselFertig(alles) {
  T.wechsel = false;
  wuerfelFort(null);
  if (alles) return allesSenden();               // abgebrochen (Stop): der neue Track steht sofort komplett da
  einstBefehle().forEach(ton);                   // Lied-Kette, Metronom, Solo: wieder so, wie sie eingestellt sind
  masterSenden();                                // (Mastering-Profil des neuen Stils)
  if (T.ketteWeiter && ketteAn()) ton({ c: "kette", an: true, liste: T.p.kette || [], n: T.p.kette_n || [], pos: T.ketteWeiter.pos, rest: T.ketteWeiter.rest });
  T.ketteWeiter = null;
  geaendert();
}
async function wechselStarten(alt) {
  /* alt = der Track, der noch klingt; T.p = der neue. Erst alle neuen Klänge laden (die alten bleiben), dann planen. */
  const p = T.p;
  await Promise.all(p.spuren.map((_, t) => spurKlangLaden(t)).concat([zweitKlangLaden()]));
  if (p !== T.p) return false;                   // inzwischen wurde schon wieder gewürfelt
  if (!T.spielt || !T.z) { await allesSenden(); return false; }
  const ziel = ketteWeiter(alt, p);
  ton({ c: "kette", an: false, liste: [], n: [] });    // die Lied-Kette schweigt, solange der Übergang die Muster führt
  T.wechsel = true;
  try {
    const a = py("wechsel_start", alt, p, Array.from(T.z.subarray(0, 8)), T.e.stotter | 0, null, ziel);
    p.akt = a.akt;
    wechselAntwort(a);
    T.wechselArt = a.art;
    T.uebZuletzt = { art: a.art_key, name: a.art, von: alt.stil || "", von_name: alt.name || "", nach: p.stil || "", nach_name: p.name || "" };   // für die Wurfkarte
  } catch (e) { T.wechsel = false; await allesSenden(); return false; }
  T.seite = Math.min(T.seite, ((p.muster[p.akt].len - 1) / 16) | 0);
  geaendert();
  if (window.zeichnen) window.zeichnen();
  return true;
}
/* Lied-Kette beim Würfeln: das neue Lied geht an der passenden Stelle weiter (wie am Zynthian) → Muster, auf das es hinübergeht */
function ketteWeiter(alt, p) {
  const stand = T.ketteWeiter ? T.ketteWeiter.pos : T.z ? T.z[41] | 0 : -1;   // (mitten im Übergang neu gewürfelt: die Kette schweigt gerade)
  T.ketteWeiter = null;
  T.ketteHaelt = false;                          // neuer Track: die Kette läuft wieder
  if (!T.e.lied || !(p.kette || []).length || !T.z) return null;
  const [pos, m] = py("kette_anschluss", alt.kette || [], stand, p.kette, T.z[2] | 0);
  if (pos < 0) return null;
  const n = (p.kette_n || [])[pos] || 1;
  T.ketteWeiter = { pos, rest: n > 2 ? n - 2 : n };
  T.ketteHalt = null;
  return m;
}
function wechselAbbrechen() { if (T.wechsel) { T.wechsel = false; py("wechsel_ende"); } }

function musterSenden(spuren, m) {
  m = m == null ? T.p.akt : m;
  py("befehle_muster", T.p, m, spuren == null ? null : spuren).map(wandeln).forEach(ton);
  geaendert();
}
function spurSenden(t) { py("befehle_spur", T.p, t).forEach(ton); geaendert(); }
/* Ab 1.59 (Kern 1.46): Der Synth-Bann gilt am fertigen Track. Der Würfel prüft jeden Wurf selbst; hier kommt alles vorbei, was nicht
   frisch gewürfelt ist – der gemerkte Stand beim Start, eine geladene Datei. Ohne Synth-Urteile ändert sich nichts. */
function bannPruefen(leise) {
  let a;
  try { a = py("bann_pruefen", T.p); } catch (e) { return false; }       // (Würfel vor 1.46)
  if (!a || !a.befehle || !a.befehle.length) return false;
  T.p = a.p;
  a.befehle.map(wandeln).forEach(ton);
  geaendert();
  if (a.text && !leise) melde(a.text, 3);
  return true;
}
/* Mastering: der Kern hat es ab Werk aus – die Werte (Profil je Stil, Lautheit, Wärme, Breite) rechnet mastering.py wie am Zynthian.
   Ab 1.55 (Kern 1.39) gehen der Feinschliff mit: Raum, Breite je Rolle und „Leben in den Drums“ – samt Saat und Stil des Tracks. */
function masterSenden() {
  try {
    const w = py("master_werte", { master_an: T.e.master_an !== false, master_laut: T.e.master_laut, master_waerme: T.e.master_waerme,
      master_breite: T.e.master_breite, master_profil: T.e.master_profil, raum: T.e.raum, drum_leben: T.e.drum_leben, synth_hell: T.e.synth_hell },
      T.p.stil || "", T.e.master_einfach ? 0 : 1, { saat: T.p.saat || 0, hiphop_art: T.p.hiphop_art || "" });
    T.masterW = w;
    ton({ c: "master", w });
  } catch (e) { /* ohne Mastering geht es auch */ }
}
/* Die Regie (Tekk-Maschine 1.15, regie.py läuft unverändert mit): Fills an den Phrasengrenzen, Übergänge zwischen den Liedteilen,
   langsame Entwicklung – plant einen Takt im Voraus. Rund 9-mal je Sekunde reicht; den Track bekommt sie nur, wenn er sich geändert hat. */
let regieZaehler = 0;
function regieSchritt(z) {
  if (!pyRuf || !T.p || (regieZaehler++ & 3)) return;
  try {
    const stand = (T.regieNr !== T.aendNr && !(window.reglerZieht && window.reglerZieht())) ? (T.regieNr = T.aendNr, T.p) : null;   // (am Regler: erst beim Loslassen – siehe wechselSchritt)
    const lied = ketteAn() && (T.p.kette || []).length && z[47] >= 0 ? [z[47] | 0, Math.max(1, z[48] | 0)] : null;
    const e = { fills: T.e.fills, fill_groesse: T.e.fill_groesse, uebergaenge: T.e.uebergaenge, entwicklung: T.e.entwicklung, effekte: T.e.effekte || "normal",
                signatur: T.e.signatur || "an", b_teil: T.e.b_teil || "an", verlauf: T.e.verlauf || "an", motiv_fills: T.e.motiv_fills || "an" };
    const a = py("regie_tick", stand, [z[0], z[1], z[2], z[18], z[51] || 0], lied, !!(T.wechsel || z[42] || T.sprungAn || T.bearbeiten), e, performance.now() / 1000);
    if (!a || !Array.isArray(a.befehle)) return;     // (noch kein Track bei der Regie: nichts zu tun)
    a.befehle.map(wandeln).forEach(ton);
    if (a.text !== (T.regieText || "")) { T.regieText = a.text; if (window.kopfZeichnen) window.kopfZeichnen(); }
  } catch (f) { if (!regieSchritt.gemeldet) { regieSchritt.gemeldet = true; console.warn("Regie:", f); } }
}
function regieAn() { return T.e.uebergaenge !== "aus" && !!(T.p && (T.p.teile || []).length); }
function ketteSenden() { ton({ c: "kette", an: ketteAn(), liste: T.p.kette || [], n: T.p.kette_n || [] }); }

// ------------------------------------------------------------------------------------------------ merken, sichern, Projekte
function merken() {
  T.rueck.push(JSON.stringify(T.p));
  if (T.rueck.length > 16) T.rueck.shift();
}
function zurueck() {
  const s = T.rueck.pop();
  if (!s) return false;
  T.p = JSON.parse(s);
  allesSenden();
  return true;
}
let sicherZeit = null;
function geaendert() {
  T.aendNr = (T.aendNr | 0) + 1;
  clearTimeout(sicherZeit);
  sicherZeit = setTimeout(sichern, 1200);
}
/* gruendlich = auch gleich den Stand für den schnellen Start merken (App geht in den Hintergrund / wird beendet). Sonst kommt der
   ein paar Sekunden nach der letzten Änderung, wenn gerade Ruhe ist – er kostet etwas Rechenzeit (alle Befehle des Tracks). */
let schnellFaellig = false, schnellZeit = null;
function sichern(gruendlich) {
  clearTimeout(sicherZeit);
  if (T.p && pyRuf && kernBereit) {
    try {                                          // (ab 1.62: ein Fehler beim Packen darf den Rest des Sicherns nicht mitnehmen)
      lagern("tekk.aktuell", py("packen", T.p));
      T.sicherNr = Date.now() + ":" + T.aendNr;
      lagern("tekk.aktuell.nr", T.sicherNr);       // der Stand für den schnellen Start gilt nur, wenn er dieselbe Nummer trägt
      schnellFaellig = true;
    } catch (e) { console.warn("Sichern:", e); }
  }
  lagern("tekk.e", T.e);
  clearTimeout(schnellZeit);
  if (gruendlich === true) schnellSichern();
  else if (schnellFaellig) schnellZeit = setTimeout(schnellSichern, T.spielt ? 6000 : 2500);
}
function schnellSichern() {
  clearTimeout(schnellZeit);
  if (!schnellFaellig || !T.p || !pyRuf || !kernBereit) return;
  if (T.wechsel || T.taktOffen) { schnellZeit = setTimeout(schnellSichern, 4000); return; }     // mitten im Übergang: gleich nochmal
  try {
    if (T.sicherNr == null) { lagern("tekk.aktuell", py("packen", T.p)); T.sicherNr = Date.now() + ":" + T.aendNr; lagern("tekk.aktuell.nr", T.sicherNr); }
    const ok = lagern("tekk.schnell", { bau: T.bau, nr: T.sicherNr, p: T.p, befehle: py("befehle", T.p), master: T.masterW || null,
      ui: { padBaenke: T.padBaenke || null, padKats: T.padKats || null, pads: T.pads || null } });
    if (!ok) { try { localStorage.removeItem("tekk.schnell"); } catch (e) { /* egal */ } }       // Speicher voll: lieber kein schneller Start als ein alter Stand
    schnellFaellig = false;
  } catch (e) { console.warn("Stand für den schnellen Start:", e); }
}
window.addEventListener("pagehide", () => sichern(true));
document.addEventListener("visibilitychange", () => { if (document.hidden) sichern(true); });

const ADJ = ["Rostige", "Wilde", "Dunkle", "Goldene", "Schräge", "Fette", "Heiße", "Tanzende", "Glühende", "Wackelnde", "Tiefe", "Freche"];
const NOMEN = ["Säge", "Wumme", "Glut", "Hummel", "Lawine", "Nacht", "Walze", "Welle", "Kralle", "Trommel", "Höhle", "Sirene"];
function projektListe() { return lager("tekk.projekte", []); }       // [{name, zeit}] – der Inhalt liegt je Projekt einzeln
function projektSpeichern(neu) {
  const p = T.p, liste = projektListe();
  if (neu || !p.datei) {
    const da = new Set(liste.map((x) => x.name));
    let n = "";
    for (let i = 0; i < 300 && (!n || da.has(n)); i++) n = (p.stil || "Track") + " · " + ADJ[Math.floor(Math.random() * ADJ.length)] + " " + NOMEN[Math.floor(Math.random() * NOMEN.length)];
    p.datei = n;
  }
  p.name = p.datei;
  if (!lagern("tekk.projekt." + p.datei, py("packen", p))) return null;
  lagern("tekk.projekte", [{ name: p.datei, zeit: Date.now() }].concat(liste.filter((x) => x.name !== p.datei)));
  return p.datei;
}
function projektLaden(name) {
  const roh = lager("tekk.projekt." + name, null);
  if (!roh) return false;
  merken();
  T.p = py("entpacken", roh);
  T.p.datei = name;
  allesSenden();
  return true;
}
function projektLoeschen(name) {                 // nicht wirklich weg: wandert in den Papierkorb (die letzten 8)
  const roh = lager("tekk.projekt." + name, null);
  const korb = lager("tekk.papierkorb", []);
  if (roh) korb.unshift({ name, roh });
  lagern("tekk.papierkorb", korb.slice(0, 8));
  try { localStorage.removeItem("tekk.projekt." + name); } catch (e) { /* egal */ }
  lagern("tekk.projekte", projektListe().filter((x) => x.name !== name));
}
function projektZurueckholen() {
  const korb = lager("tekk.papierkorb", []);
  const x = korb.shift();
  if (!x) return null;
  lagern("tekk.papierkorb", korb);
  lagern("tekk.projekt." + x.name, x.roh);
  lagern("tekk.projekte", [{ name: x.name, zeit: Date.now() }].concat(projektListe().filter((y) => y.name !== x.name)));
  return x.name;
}
function projektText() { return JSON.stringify(py("packen", T.p)); }
function projektAusText(text) {
  const p = py("entpacken", JSON.parse(text));
  merken();
  T.p = p;
  delete T.p.datei;
  allesSenden();
}
