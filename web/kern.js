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

function py(name, ...argumente) { return JSON.parse(pyRuf(name, JSON.stringify(argumente))); }
const SOFORT = { sample: 1, sample_weg: 1, trig: 1, los: 1, play: 1, takt: 1 };
function ton(b) {
  if (!knoten) return;
  /* Wartet ein gewürfelter Track noch auf die nächste Eins, reihen sich spätere Änderungen dahinter ein –
     sonst würde der wartende Track sie gleich wieder überschreiben. */
  if (T.taktOffen && !SOFORT[b.c]) knoten.port.postMessage({ c: "takt", befehle: [b] });
  else knoten.port.postMessage(b);
}
function hexBytes(h) { const a = new Uint8Array(h.length >> 1); for (let i = 0; i < a.length; i++) a[i] = parseInt(h.substr(i * 2, 2), 16); return a; }
function wandeln(b) { return b.c === "schritte" ? { c: "schritte", m: b.m, t: b.t, d: hexBytes(b.d) } : (b.c === "zusatz" ? Object.assign({}, b, { d: hexBytes(b.d || "") }) : b); }
function lager(key, standard) { try { const v = localStorage.getItem(key); return v == null ? standard : JSON.parse(v); } catch (e) { return standard; } }
function lagern(key, wert) { try { localStorage.setItem(key, JSON.stringify(wert)); return true; } catch (e) { return false; } }

// ------------------------------------------------------------------------------------------------ Start
async function starten(melden) {
  startMarke("skripte");
  T.e = Object.assign(T.e, lager("tekk.e", {}));
  // Mit welcher Seite die App startet (Menü → „Startseite“); ohne Angabe die Start-Seite
  T.ansicht = ["start", "raster", "klang", "mischer", "live"].includes(T.e.start_seite) ? T.e.start_seite : "start";
  melden("Klänge", 0.05);
  T.klaenge = await (await fetch("klaenge.json")).json();
  T.web = !window.Android && /^https?:$/.test(location.protocol);       // als Web-App im Browser (iPhone, iPad, Rechner) statt in der Android-Hülle
  startMarke("klangliste");
  melden("Klang-Kern", 0.15);
  await tonStarten();
  startMarke("kern_wasm");
  melden("Würfel", 0.3);
  const pyodide = await loadPyodide({ indexURL: "pyodide/" });
  startMarke("pyodide");
  melden("Würfel", 0.7);
  const FS = pyodide.FS;
  for (const o of ["/app", "/app/samples", "/app/samples/frei", "/daten"]) FS.mkdir(o);
  const dateien = ["generator.py", "modell.py", "presets.py", "klang.py", "geschmack.py", "wechsel.py", "pads.py", "mastering.py", "regie.py", "melodie.py", "dub.py", "schliff.py", "ohrwurm.py"];
  const texte = await Promise.all(dateien.map((f) => fetch("py/" + f).then((r) => r.text())));
  dateien.forEach((f, i) => FS.writeFile("/app/" + f, texte[i]));
  FS.writeFile("/app/api.py", await (await fetch("api.py")).text());
  FS.writeFile("/app/samples/merkmale.json", await (await fetch("py/merkmale.json")).text());
  FS.writeFile("/app/samples/stimmung.json", await (await fetch("py/stimmung.json")).text());      // Gegenprobe der Tonhöhen (Kern ab 1.39)
  for (const n of T.klaenge.frei) FS.writeFile("/app/samples/frei/" + n + ".wav", "");   // nur die Namen zählen: daraus wird die Klang-Liste
  FS.writeFile("/daten/geschmack.json", JSON.stringify(lager("tekk.geschmack", { gut: {}, raus: [] })));
  startMarke("py_dateien");
  pyodide.runPython("import sys\nsys.path.insert(0, '/app')\nimport api");
  pyRuf = pyodide.runPython("api.ruf");
  startMarke("py_import");
  T.info = py("info");
  try { py("einfluss", T.e.wuerfel_bewertungen !== false); } catch (e) { /* älterer Würfel ohne den Schalter */ }
  try { py("klaenge_stimmen", T.e.klaenge_stimmen !== false, null); } catch (e) { /* älterer Würfel ohne den Schalter */ }
  T.GI = {}; T.info.G.forEach((n, i) => { T.GI[n] = i; });
  T.PI = {}; T.info.P.forEach((n, i) => { T.PI[n] = i; });
  startMarke("info");
  melden("Klänge", 0.85);
  await Promise.all(T.klaenge.werk.map((_, i) => klangLaden(i)));
  startMarke("klaenge");
  let p = null;
  const alt = lager("tekk.aktuell", null);
  if (alt) { try { p = py("entpacken", alt); } catch (e) { p = null; } }
  if (!p) p = py("wuerfeln", null, T.e.stil, T.e.art);
  T.p = p;
  startMarke("stand");
  await allesSenden();
  startMarke("ton_moeglich");
  melden("Fertig", 1);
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
    knoten.onprocessorerror = () => { if (window.melde) window.melde("Der Ton-Faden ist stehen geblieben – App neu starten", 10); schlecht(new Error("Ton-Faden")); };
  });
  knoten.connect(ctx.destination);
  const wecken = () => { if (ctx.state !== "running") ctx.resume(); };
  document.addEventListener("pointerdown", wecken, true);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) wecken(); });
}

function zustand(z) {
  T.z = z;
  T.spielt = z[0] > 0.5;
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
  await Promise.all(p.spuren.map((_, t) => spurKlangLaden(t)));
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
  let stand = null;
  if (T.aendNr !== T.wechselNr) { T.wechselNr = T.aendNr; stand = { g: T.p.g, p: T.p.spuren.map((sp) => sp.p), mu: T.p.muster }; }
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
  await Promise.all(p.spuren.map((_, t) => spurKlangLaden(t)));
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
  T.ketteWeiter = null;
  T.ketteHaelt = false;                          // neuer Track: die Kette läuft wieder
  if (!T.e.lied || !(p.kette || []).length || !T.z) return null;
  const [pos, m] = py("kette_anschluss", alt.kette || [], T.z[41] | 0, p.kette, T.z[2] | 0);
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
/* Mastering: der Kern hat es ab Werk aus – die Werte (Profil je Stil, Lautheit, Wärme, Breite) rechnet mastering.py wie am Zynthian.
   Ab 1.55 (Kern 1.39) gehen der Feinschliff mit: Raum, Breite je Rolle und „Leben in den Drums“ – samt Saat und Stil des Tracks. */
function masterSenden() {
  try {
    const w = py("master_werte", { master_an: T.e.master_an !== false, master_laut: T.e.master_laut, master_waerme: T.e.master_waerme,
      master_breite: T.e.master_breite, master_profil: T.e.master_profil, raum: T.e.raum, drum_leben: T.e.drum_leben },
      T.p.stil || "", T.e.master_einfach ? 0 : 1, { saat: T.p.saat || 0, hiphop_art: T.p.hiphop_art || "" });
    ton({ c: "master", w });
  } catch (e) { /* ohne Mastering geht es auch */ }
}
/* Die Regie (Tekk-Maschine 1.15, regie.py läuft unverändert mit): Fills an den Phrasengrenzen, Übergänge zwischen den Liedteilen,
   langsame Entwicklung – plant einen Takt im Voraus. Rund 9-mal je Sekunde reicht; den Track bekommt sie nur, wenn er sich geändert hat. */
let regieZaehler = 0;
function regieSchritt(z) {
  if (!pyRuf || !T.p || (regieZaehler++ & 3)) return;
  try {
    const stand = T.regieNr !== T.aendNr ? (T.regieNr = T.aendNr, T.p) : null;
    const lied = ketteAn() && (T.p.kette || []).length && z[47] >= 0 ? [z[47] | 0, Math.max(1, z[48] | 0)] : null;
    const e = { fills: T.e.fills, fill_groesse: T.e.fill_groesse, uebergaenge: T.e.uebergaenge, entwicklung: T.e.entwicklung };
    const a = py("regie_tick", stand, [z[0], z[1], z[2], z[18]], lied, !!(T.wechsel || z[42] || T.sprungAn || T.bearbeiten), e, performance.now() / 1000);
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
function sichern() {
  clearTimeout(sicherZeit);
  if (T.p && pyRuf) lagern("tekk.aktuell", py("packen", T.p));
  lagern("tekk.e", T.e);
}
window.addEventListener("pagehide", sichern);
document.addEventListener("visibilitychange", () => { if (document.hidden) sichern(); });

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
