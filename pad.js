/* Gamepad-Steuerung (ab 1.73)
 *
 * Gedacht für Handhelds mit Android – voran das Anbernic RG353V (3,5 Zoll, 640×480, zwei Sticks, L1/L2/R1/R2) –,
 * funktioniert aber mit jedem Pad an USB oder Bluetooth.
 *
 * Ein Gedanke wie auf dem Zynthian: **antippen = was draufsteht, halten = die Ebene dieser Taste.**
 *   · Jede Taste hat eine erste Belegung (antippen) und eine zweite (Ebenen-Taste halten + Taste).
 *   · Die Ebenen-Taste ist ab Werk L2. Solange sie gehalten wird, steht die Tastenkarte im Bild.
 *   · Die beiden Sticks sind die vier Drehregler: links X/Y = Regler 1/2, rechts X/Y = Regler 3/4.
 *     Sie ändern den Wert so lange, wie der Stick ausgelenkt ist (je weiter, desto schneller) – nicht sprunghaft.
 *   · Stick drücken = der zugehörige Regler zurück auf seinen Grundwert.
 *
 * Jede Taste ist frei belegbar (☰ → Gamepad). Nichts hier darf die Oberfläche blockieren: die Schleife läuft nur,
 * solange ein Pad angemeldet ist, und jeder Schritt steckt in einem try.
 */

/* Die Tasten in der Reihenfolge der Gamepad-Schnittstelle des Browsers. „kurz“ steht in der Tastenkarte. */
const PAD_TASTEN = [
  { nr: 0, name: "A", kurz: "A" }, { nr: 1, name: "B", kurz: "B" }, { nr: 2, name: "X", kurz: "X" }, { nr: 3, name: "Y", kurz: "Y" },
  { nr: 4, name: "L1", kurz: "L1" }, { nr: 5, name: "R1", kurz: "R1" }, { nr: 6, name: "L2", kurz: "L2" }, { nr: 7, name: "R2", kurz: "R2" },
  { nr: 8, name: "Select", kurz: "Sel" }, { nr: 9, name: "Start", kurz: "Start" },
  { nr: 10, name: "Stick links drücken", kurz: "L3" }, { nr: 11, name: "Stick rechts drücken", kurz: "R3" },
  { nr: 12, name: "Steuerkreuz hoch", kurz: "↑" }, { nr: 13, name: "Steuerkreuz runter", kurz: "↓" },
  { nr: 14, name: "Steuerkreuz links", kurz: "←" }, { nr: 15, name: "Steuerkreuz rechts", kurz: "→" },
  { nr: 16, name: "Funktion (F)", kurz: "F" },
];

const PAD_ANSICHTEN = ["start", "raster", "klang", "mischer", "live", "radio"];

/* Was eine Taste tun kann. „tu“ bekommt nichts und gibt nichts zurück; „halt“ (optional) läuft beim Loslassen. */
const PAD_WAHL = [
  { id: "nichts", name: "– nichts –", tu: () => {} },
  { id: "ebene", name: "Ebene halten (zweite Belegung)", tu: () => {} },           // Sonderfall, siehe padTaste()
  { id: "spiel", name: "Start / Stop", tu: () => padRuf("spiel") },
  { id: "wuerfeln", name: "Neu würfeln", tu: () => padRuf("wuerfeln") },
  { id: "rueckgaengig", name: "Rückgängig", tu: () => padRuf("rueckgaengig") },
  { id: "menue", name: "Menü", tu: () => padRuf("menue") },
  { id: "wurfkarte", name: "Wurfkarte", tu: () => padRuf("wurfkarte") },
  { id: "wurfBlatt", name: "Würfel-Blatt (Stil und Art)", tu: () => padRuf("wurfBlatt") },
  { id: "tempoBlatt", name: "Tempo-Blatt", tu: () => padRuf("tempoBlatt") },
  { id: "zu", name: "Zurück / Blatt schließen", tu: () => padZurueck() },
  { id: "ansichtVor", name: "Nächste Ansicht", tu: () => padAnsicht(1) },
  { id: "ansichtZurueck", name: "Vorige Ansicht", tu: () => padAnsicht(-1) },
  { id: "varVor", name: "Nächste Variation", tu: () => padVariation(1) },
  { id: "varZurueck", name: "Vorige Variation", tu: () => padVariation(-1) },
  { id: "spurVor", name: "Nächste Spur", tu: () => padSpur(1) },
  { id: "spurZurueck", name: "Vorige Spur", tu: () => padSpur(-1) },
  { id: "stotter", name: "Stotter (solange gedrückt)", tu: () => padLive("stotter", true), halt: () => padLive("stotter", false) },
  { id: "fx", name: "Stimm-Effekt an / aus", tu: () => padRuf("stimmFxAn") },
  { id: "mehr", name: "Mehr davon (verwandter Track)", tu: () => padRuf("mehrDavon") },
  { id: "metronom", name: "Metronom", tu: () => padRuf("metronom") },
  { id: "radio", name: "Radio an / aus", tu: () => padRuf("radio") },
  { id: "tempoPlus", name: "Tempo +1", tu: () => padTempo(1) },
  { id: "tempoMinus", name: "Tempo −1", tu: () => padTempo(-1) },
  { id: "karte", name: "Tastenkarte zeigen (solange gedrückt)", tu: () => padKarteZeigen(true), halt: () => padKarteZeigen(false) },
];

/* Ab Werk: so liegt es auf dem RG353V am natürlichsten in der Hand. */
const PAD_STANDARD = {
  0: "spiel", 1: "zu", 2: "wuerfeln", 3: "rueckgaengig",
  4: "varZurueck", 5: "varVor", 6: "ebene", 7: "stotter",
  8: "wurfkarte", 9: "menue", 10: "nichts", 11: "nichts",
  12: "spurZurueck", 13: "spurVor", 14: "ansichtZurueck", 15: "ansichtVor", 16: "karte",
};
/* Zweite Ebene (Ebenen-Taste halten + Taste) */
const PAD_STANDARD2 = {
  0: "radio", 1: "nichts", 2: "wurfBlatt", 3: "tempoBlatt",
  4: "tempoMinus", 5: "tempoPlus", 6: "nichts", 7: "fx",
  8: "metronom", 9: "nichts", 10: "nichts", 11: "nichts",
  12: "nichts", 13: "nichts", 14: "nichts", 15: "nichts", 16: "nichts",
};

const PAD = {
  an: true,                      // Gamepad-Steuerung überhaupt eingeschaltet
  da: false,                     // ist gerade ein Pad angemeldet?
  name: "",
  belegung: {}, belegung2: {},
  gedrueckt: {},                 // Tastennummer → true, für die Flanken-Erkennung
  ebene: false,
  karte: false,
  lernt: null,                   // { nr, ebene } – „drücke jetzt die Taste“
  achsen: true,                  // Sticks steuern die Regler
  letzte: 0,
  laeuft: false,
};

function padLaden() {
  const g = lager("tekk.pad", {});
  PAD.an = g.an !== false;
  PAD.achsen = g.achsen !== false;
  PAD.belegung = Object.assign({}, PAD_STANDARD, g.belegung || {});
  PAD.belegung2 = Object.assign({}, PAD_STANDARD2, g.belegung2 || {});
}
function padSichern() {
  lagern("tekk.pad", { an: PAD.an, achsen: PAD.achsen, belegung: PAD.belegung, belegung2: PAD.belegung2 });
}
function padWahl(id) { return PAD_WAHL.find((w) => w.id === id) || PAD_WAHL[0]; }

/* ---------------------------------------------------------------------------------------------------
 * Was die Tasten auslösen
 * ------------------------------------------------------------------------------------------------- */

/* Eine Aktion der Oberfläche auslösen – möglichst über den echten Knopf, damit alles genau so läuft wie beim Tippen. */
function padRuf(name, wert) {
  const el = document.querySelector(`[data-a="${name}"]` + (wert == null ? "" : `[data-v="${wert}"]`));
  if (el) { el.click(); return; }
  const f = A[name];
  if (f) f({ dataset: wert == null ? {} : { v: String(wert) } }, null);
}

function padZurueck() {
  if (PAD.karte) { padKarteZeigen(false); return; }
  if (!$("#blatt-grund").hidden) { padRuf("blattZu"); return; }
  melde("Schon ganz vorn", 1.2);
}

function padAnsicht(richtung) {
  const i = Math.max(0, PAD_ANSICHTEN.indexOf(T.ansicht));
  const neu = PAD_ANSICHTEN[(i + richtung + PAD_ANSICHTEN.length) % PAD_ANSICHTEN.length];
  padRuf("ansicht", neu);
}

function padVariation(richtung) {
  try {
    const n = (T.p && T.p.muster || []).length || 16;
    const neu = ((T.p.akt == null ? 0 : T.p.akt) + richtung + n) % n;
    padRuf("muster", neu);
    melde((I().muster_namen || [])[neu] || "Variation " + (neu + 1), 1.2);
  } catch (e) { /* kein Track geladen */ }
}

function padSpur(richtung) {
  try {
    const n = (T.p && T.p.spuren || []).length || 8;
    const neu = ((T.spur == null ? 0 : T.spur) + richtung + n) % n;
    padRuf("spur", neu);
  } catch (e) { /* kein Track geladen */ }
}

function padLive(name, an) {
  try { if (typeof liveSetzen === "function") liveSetzen(name, an); else padRuf(name); } catch (e) { /* nicht in dieser Ansicht */ }
}

function padTempo(d) {
  try {
    const r = reglerInfo("g:bpm");
    if (r) { r.setz(grenze(r.wert + d, r.min, r.max)); kopfZeichnen(); }
  } catch (e) { /* kein Track */ }
}

/* ---------------------------------------------------------------------------------------------------
 * Die Sticks als die vier Drehregler
 * ------------------------------------------------------------------------------------------------- */

/* Die vier Regler der aktuellen Ansicht: die ersten vier, die im Bild stehen – sie zeigen selbst, was sie ändern. */
function padRegler() {
  const els = Array.from(document.querySelectorAll("#mitte .rg, #mitte .fd")).slice(0, 4);
  return els.map((el) => el.dataset.r);
}

function padAchse(nr, auslenkung, dt) {
  const ids = padRegler();
  const id = ids[nr];
  if (!id) return;
  const r = reglerInfo(id);
  if (!r) return;
  const spanne = r.max - r.min;
  const tempo = spanne * 0.6;                                   // volle Auslenkung: 60 % der Spanne je Sekunde
  const roh = r.wert + auslenkung * tempo * dt;
  const schritt = r.schritt || (spanne > 20 ? 1 : 0.01);
  const neu = grenze(Math.round(roh / schritt) * schritt, r.min, r.max);
  if (Math.abs(neu - r.wert) >= schritt * 0.5) {
    r.setz(neu);
    if (r.nach) r.nach();
    PAD.reglerName = r.name + ": " + r.text(neu);
    padReglerZeigen();
  }
}

/* Regler auf den Grundwert (Stick drücken) */
function padReglerZurueck(nr) {
  const id = padRegler()[nr];
  if (!id) return;
  const r = reglerInfo(id);
  if (!r || r.std == null) return;
  r.setz(r.std);
  if (r.nach) r.nach();
  melde(r.name + " zurück auf " + r.text(r.std), 1.4);
}

let padReglerUhr = null;
function padReglerZeigen() {
  const el = $("#padwert");
  if (!el) return;
  el.textContent = PAD.reglerName || "";
  el.hidden = false;
  clearTimeout(padReglerUhr);
  padReglerUhr = setTimeout(() => { el.hidden = true; }, 900);
}

/* ---------------------------------------------------------------------------------------------------
 * Tastenkarte
 * ------------------------------------------------------------------------------------------------- */

function padKarteZeigen(an) {
  PAD.karte = !!an;
  const el = $("#padkarte");
  if (!el) return;
  if (!an) { el.hidden = true; return; }
  const b = PAD.ebene ? PAD.belegung2 : PAD.belegung;
  const zeile = (nrs) => `<div class="padk-reihe">` + nrs.map((nr) => {
    const w = padWahl(b[nr]);
    const t = PAD_TASTEN[nr];
    return `<div class="padk${w.id === "nichts" ? " aus" : ""}"><b>${esc(t.kurz)}</b><span>${esc(w.id === "nichts" ? "" : w.name)}</span></div>`;
  }).join("") + `</div>`;
  el.innerHTML = `<div class="padk-kopf">${PAD.ebene ? "Zweite Ebene" : "Tasten"}</div>` +
    zeile([4, 6, 7, 5]) + zeile([3, 2, 1, 0]) + zeile([12, 13, 14, 15]) + zeile([8, 9, 16]);
  el.hidden = false;
}

/* ---------------------------------------------------------------------------------------------------
 * Tasten lesen
 * ------------------------------------------------------------------------------------------------- */

function padTaste(nr, runter) {
  const erste = PAD.belegung[nr], zweite = PAD.belegung2[nr];
  if (erste === "ebene") {                                     // die Ebenen-Taste selbst
    PAD.ebene = runter;
    padKarteZeigen(runter);
    return;
  }
  const id = PAD.ebene && zweite && zweite !== "nichts" ? zweite : erste;
  const w = padWahl(id);
  try {
    if (runter) w.tu(); else if (w.halt) w.halt();
  } catch (e) { console.error(e); }
}

function padSchritt() {
  if (!PAD.laeuft) return;
  requestAnimationFrame(padSchritt);
  if (!PAD.an) return;
  let pads = [];
  try { pads = navigator.getGamepads ? Array.from(navigator.getGamepads()).filter(Boolean) : []; } catch (e) { return; }
  const p = pads[0];
  if (!p) { PAD.da = false; return; }
  PAD.da = true;
  const jetzt = performance.now();
  const dt = Math.min(0.1, (jetzt - (PAD.letzte || jetzt)) / 1000);
  PAD.letzte = jetzt;
  // Tasten
  for (let i = 0; i < p.buttons.length && i < PAD_TASTEN.length; i++) {
    const gedrueckt = !!(p.buttons[i] && (p.buttons[i].pressed || p.buttons[i].value > 0.5));
    if (gedrueckt !== !!PAD.gedrueckt[i]) {
      PAD.gedrueckt[i] = gedrueckt;
      if (i === 10 && gedrueckt) { padReglerZurueck(0); continue; }     // Stick links drücken
      if (i === 11 && gedrueckt) { padReglerZurueck(2); continue; }     // Stick rechts drücken
      padTaste(i, gedrueckt);
    }
  }
  // Sticks → Regler (Totzone, damit nichts von allein wandert)
  if (PAD.achsen && T.p && $("#blatt-grund").hidden) {
    for (let a = 0; a < 4 && a < p.axes.length; a++) {
      const v = p.axes[a] || 0;
      if (Math.abs(v) > 0.22) padAchse(a, (v > 0 ? v - 0.22 : v + 0.22) / 0.78, dt);
    }
  }
}

function padStart() {
  if (PAD.laeuft) return;
  PAD.laeuft = true;
  PAD.letzte = performance.now();
  requestAnimationFrame(padSchritt);
}

window.addEventListener("gamepadconnected", (e) => {
  try {
    PAD.name = (e.gamepad && e.gamepad.id || "Gamepad").slice(0, 40);
    PAD.da = true;
    padStart();
    if (PAD.an) melde("Gamepad da: " + PAD.name + " · F halten zeigt die Tasten", 3);
  } catch (fehler) { console.error(fehler); }
});
window.addEventListener("gamepaddisconnected", () => { PAD.da = false; });

/* ---------------------------------------------------------------------------------------------------
 * Einstellungen (☰ → Gamepad)
 * ------------------------------------------------------------------------------------------------- */

function padBlattHTML() {
  const knopf = (nr, ebene) => {
    const b = ebene ? PAD.belegung2 : PAD.belegung;
    const w = padWahl(b[nr]);
    return `<button class="chip klein platz${w.id === "nichts" ? " leise" : ""}" data-a="padBelegBlatt" data-v="${nr}${ebene ? ":2" : ""}">${esc(w.name)}</button>`;
  };
  let h = `<div class="reihe"><button class="chip gruen${PAD.an ? " an" : ""}" data-a="padEin">Gamepad-Steuerung</button>
    <button class="chip gruen${PAD.achsen ? " an" : ""}" data-a="padAchsen">Sticks sind die vier Regler</button></div>
    <div class="leise" style="margin-top:6px;line-height:1.5">${PAD.da ? "Erkannt: <b>" + esc(PAD.name) + "</b>" : "Noch kein Pad erkannt – eine Taste drücken, dann erscheint es hier."}
    · Antippen = was draufsteht, <b>Ebenen-Taste halten</b> (ab Werk L2) = zweite Belegung, <b>F halten</b> zeigt die Tastenkarte.
    Die Sticks sind die vier Regler der Ansicht (links 1/2, rechts 3/4), Stick drücken = zurück auf den Grundwert.</div>
    <div class="reihe eng" style="margin-top:8px"><span class="leise platz">Taste</span><span class="leise platz">antippen</span><span class="leise platz">mit Ebene</span></div>`;
  h += `<div class="liste">` + PAD_TASTEN.map((t) =>
    `<div class="reihe eng padzeile"><span class="platz leise">${esc(t.name)}</span>${knopf(t.nr, false)}${knopf(t.nr, true)}</div>`).join("") + `</div>`;
  h += `<div class="reihe" style="margin-top:8px"><button class="chip" data-a="padStandard">Zurück auf die Werkseinstellung</button></div>`;
  return h;
}

/* Blatt: welche Aktion soll auf diese Taste? */
function padBelegBlatt(nr, ebene) {
  const b = ebene ? PAD.belegung2 : PAD.belegung;
  const t = PAD_TASTEN[nr];
  blatt(`<div class="blatt-kopf"><b>${esc(t.name)}${ebene ? " (mit Ebene)" : ""}</b><button data-a="blattZu">Fertig</button></div>
    <div class="liste">` + PAD_WAHL.map((w) =>
    `<div class="zeile2"><button data-a="padBelegen" data-v="${nr}:${ebene ? 2 : 1}:${w.id}"${b[nr] === w.id ? ' style="color:var(--gruen)"' : ""}>${esc(w.name)}${b[nr] === w.id ? " ✓" : ""}</button></div>`).join("") +
    `</div>`, "padbeleg");
}

Object.assign(A, {
  padEin() { PAD.an = !PAD.an; padSichern(); if (PAD.an) padStart(); blattNeu(); },
  padAchsen() { PAD.achsen = !PAD.achsen; padSichern(); blattNeu(); },
  padStandard() {
    PAD.belegung = Object.assign({}, PAD_STANDARD);
    PAD.belegung2 = Object.assign({}, PAD_STANDARD2);
    padSichern(); blattNeu(); melde("Tasten wieder wie ab Werk", 1.5);
  },
  padBelegBlatt(el) {
    const [nr, zwei] = String(el.dataset.v).split(":");
    padBelegBlatt(+nr, !!zwei);
  },
  padBelegen(el) {
    const [nr, ebene, id] = String(el.dataset.v).split(":");
    (ebene === "2" ? PAD.belegung2 : PAD.belegung)[+nr] = id;
    padSichern();
    padRuf("menue");                                // zurück ins Menü, der Abschnitt bleibt offen
  },
});

padLaden();
if (PAD.an) padStart();                           // auch ohne „gamepadconnected“: manche Hüllen melden das Pad nicht
