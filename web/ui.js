/* Tekk-Maschine für Android – Oberfläche, Teil 1: Bausteine, Regler, Raster, Klang.
 * Alles für Finger: antippen, wischen (mehrere Schritte in einem Zug setzen), lange drücken (Schritt fein einstellen). */
"use strict";

const $ = (s, el) => (el || document).querySelector(s);
const $$ = (s, el) => [...(el || document).querySelectorAll(s)];
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const FARBEN = ["#e5484d", "#ff9000", "#f5d90a", "#ffd98a", "#3dd68c", "#aadc3c", "#b04ad0", "#ff6096"];
const grenze = (v, a, b) => Math.max(a, Math.min(b, v));
const pz = (v) => String(Math.round(v * 100));
const I = () => T.info;
const M = () => T.p.muster[T.p.akt];
const istSynth = (t) => T.p.spuren[t == null ? T.spur : t].p.typ >= 0.5;
const laenge = (t) => M().tlen[t == null ? T.spur : t] || M().len;
const musterLeer = (m) => !m.spuren.some((sp) => sp.some((s) => s));
const leeresMuster = (len) => ({ len: len || 16, tlen: new Array(NT).fill(0), dichte: new Array(NT).fill(100), auto: {}, spuren: Array.from({ length: NT }, () => new Array(NSTEP).fill(null)) });
const kopie = (x) => JSON.parse(JSON.stringify(x));

/* Zuklappbarer Bereich: zu sieht man nur die Überschrift (und den aktuellen Wert) – so bleibt jede Ansicht beim Spielen übersichtlich.
   Nach jedem Start ist wieder alles zu. */
function klapp(id, titel, inhalt, wert) {
  const auf = T.alleAuf || (T.auf || {})[id];
  return `<div class="klapp${auf ? " auf" : ""}"><button class="klapp-kopf" data-a="klapp" data-v="${id}"><span>${esc(titel)}</span><small>${esc(wert || "")}</small><i>${auf ? "▾" : "▸"}</i></button>` +
    (auf ? `<div class="klapp-inhalt">${inhalt()}</div>` : "") + `</div>`;
}

let hinweisZeit = null;
function melde(text, sek) {
  const h = $("#hinweis");
  h.textContent = text;
  h.classList.add("an");
  clearTimeout(hinweisZeit);
  hinweisZeit = setTimeout(() => h.classList.remove("an"), (sek || 2.5) * 1000);
}
window.melde = melde;

// ------------------------------------------------------------------------------------------------ Texte der Regler
function spurText(k, v) {
  switch (k) {
    case "pan": return Math.abs(v) < 0.03 ? "Mitte" : (v < 0 ? "L" + Math.round(-v * 100) : "R" + Math.round(v * 100));
    case "decay": return v >= 0.99 ? "voll" : pz(v);
    case "tune": return Math.abs(v - Math.round(v)) < 0.005 ? (v >= 0 ? "+" : "") + Math.round(v) : (v >= 0 ? "+" : "") + v.toFixed(2);
    case "okt": return (v >= 0 ? "+" : "") + Math.round(v);
    case "wave": return I().wellen[v | 0];
    case "chord": return I().akkorde[v | 0];
    case "folgt": return ["nein", "Akkord + Tonart", "nur Tonart", "Akkord in der Leiter"][v | 0];
    case "midich": return v < 1 ? "aus" : String(v | 0);
    default: return pz(v);
  }
}
function globText(k, v) {
  switch (k) {
    case "bpm": return v.toFixed(0);
    case "swing": return (50 + v * 50).toFixed(0) + " %";
    case "filter": return Math.abs(v - 0.5) < 0.025 ? "offen" : (v < 0.5 ? "Tiefpass " + Math.round((0.5 - v) * 200) : "Hochpass " + Math.round((v - 0.5) * 200));
    case "dly_time": return I().dly_zeiten[grenze(v | 0, 0, I().dly_zeiten.length - 1)][1];
    case "transpose": return (v >= 0 ? "+" : "") + Math.round(v);
    case "fx2_art": return I().fx2_arten[v | 0];
    default: return pz(v);
  }
}
function tonartText() { return I().noten[(T.p.grundton | 0) % 12] + " " + (T.p.skala || "Moll"); }
function notenName(note, t) {
  t = t == null ? T.spur : t;
  if (!istSynth(t)) return note ? (note > 0 ? "+" : "") + note : "";
  const m = 36 + ((T.p.grundton | 0) % 12) + note;
  return I().noten[((m % 12) + 12) % 12] + (Math.floor(m / 12) - 1 + (T.p.spuren[t].p.okt | 0));
}
function klangName(t) {
  const sp = T.p.spuren[t];
  if (sp.p.typ >= 0.5) return synthKennung(sp).slice(6 + synthRolle(sp).length + 1).split(" ").join(" · ");   // „Säge · hell · scharf“
  const e = sp.eigen || "";
  if (e.startsWith("frei/")) return e.slice(5).split(" ").slice(1).join(" ");
  if (e) return e.replace(/\.wav$/i, "") + " (fehlt)";
  return (I().werk_klaenge[sp.p.sample | 0] || "?").split("/")[1];
}
/* Synth-Klänge haben ab 1.54 eine Kennung wie am Zynthian (geschmack.py, Tekk-Maschine 1.37): Aufgabe · Welle · Klangfarbe
   (Filter: unter 36 % dunkel · unter 52 % warm · sonst hell) · Biss (Resonanz: unter 30 % weich · unter 60 % kernig · sonst scharf).
   Dieselbe Rechnung wie dort – der Test vergleicht beide. */
const SYNTH_TON = ["dunkel", "warm", "hell"], SYNTH_BISS = ["weich", "kernig", "scharf"];
function synthRolle(sp) { return String(sp.name || "Synth").replace(/\//g, " ").split(/\s+/).filter(Boolean).join(" ") || "Synth"; }
function synthKennung(sp) {
  const w = grenze(Math.trunc(+sp.p.wave || 0), 0, I().wellen.length - 1), c = +sp.p.cut, r = +sp.p.res;      // (ab Kern 1.46 vier Wellen: dazu das Dreieck)
  return `synth/${synthRolle(sp)} ${I().wellen[w]} ${SYNTH_TON[c < 0.36 ? 0 : c < 0.52 ? 1 : 2]} ${SYNTH_BISS[r < 0.30 ? 0 : r < 0.60 ? 1 : 2]}`;
}
function klangLesbar(k) {                         // „synth/Acid Säge hell scharf“ → „Acid · Säge · hell · scharf“ · „frei/psy Alien 3“ → „psy Alien 3“
  const s = String(k || "");
  if (s.startsWith("synth/")) { const t = s.slice(6).split(" "); if (t.length >= 4) return t.slice(0, -3).join(" ") + " · " + t.slice(-3).join(" · "); }
  return s.split("/").slice(1).join("/") || s;
}
function klangKennung(t) {
  const sp = T.p.spuren[t];
  if (sp.p.typ >= 0.5) return synthKennung(sp);
  if ((sp.eigen || "").startsWith("frei/")) return sp.eigen;
  return sp.eigen ? null : I().werk_klaenge[sp.p.sample | 0];
}

// ------------------------------------------------------------------------------------------------ Regler ändern
/* Ein Regler-Wert verlässt diese Funktion immer als endliche Zahl im erlaubten Bereich (ab 1.62 auch dann, wenn etwas
   Krummes hereinkommt: ein Schieber-Ereignis ohne Wert, ein Text mit Komma statt Punkt, eine Division durch null in einer
   Normierung). Vorher kam NaN hier durch – Math.max/Math.min reichen NaN weiter und (+"NaN") bleibt NaN – und stand danach
   im Projekt. Krumm heißt jetzt: der Grundwert, sonst die Mitte des Bereichs; nie NaN, nie Unendlich. */
function rund(v, r, std) {
  v = +v;
  if (!(v === v && v > -1e9 && v < 1e9)) v = (std === +std && std != null) ? +std : (r.min + r.max) / 2;
  const s = r.schritt > 0 ? r.schritt : 0.01;
  return +(grenze(Math.round(v / s) * s, r.min, r.max)).toFixed(4);
}
function spurAendern(t, key, v) {
  const p = T.p.spuren[t].p;
  v = rund(v, I().spur_regler[key], I().p_standard[key]);
  if (key === "folgt" && v >= 0.5 && p.folgt < 0.5) {       // ab jetzt zieht die Spur bei Tonart-Wechseln mit – Bezug ist die jetzige Tonart
    p.keyref = (T.p.grundton | 0) % 12;
    ton({ c: "p", t, k: T.PI.keyref, v: p.keyref });
  }
  p[key] = v;
  ton({ c: "p", t, k: T.PI[key], v });
  geaendert();
  return v;
}
function globAendern(key, v) {
  v = rund(v, I().global_regler[key], I().g_standard[key]);
  T.p.g[key] = v;
  ton({ c: "g", k: key, v: key === "dly_time" ? I().dly_zeiten[v | 0][0] : v });
  geaendert();
  return v;
}

/* Ein Regler im Bild trägt data-r:  p:cut (gewählte Spur) · p:3:vol (Spur 3) · g:filter · s:vel (gewählter Schritt) · x:dichte …
   Der Stand, den ein Regler anzeigt, geht beim Ziehen als Anfangswert in die Rechnung ein (siehe ui2.js). Fehlt er im Projekt
   oder ist er krumm, käme sonst NaN heraus und stünde danach im Projekt – darum hier schon der Grundwert (ab 1.62). */
function reglerWert(v, std, r) { v = +v; return (v === v && v > -1e9 && v < 1e9) ? v : (std === +std && std != null ? +std : (r.min + r.max) / 2); }
function reglerInfo(id) {
  const t = id.split(":");
  if (t[0] === "p") {
    const spur = t.length === 3 ? +t[1] : T.spur, key = t[t.length - 1], r = I().spur_regler[key];
    const std = I().p_standard[key];
    return { name: r.name, min: r.min, max: r.max, schritt: r.schritt, wert: reglerWert(T.p.spuren[spur].p[key], std, r), std, text: (v) => spurText(key, v),
      setz: (v) => spurAendern(spur, key, v), mitte: key === "pan" };
  }
  if (t[0] === "g") {
    const key = t[1], r = I().global_regler[key], std = I().g_standard[key];
    return { name: r.name, min: r.min, max: r.max, schritt: r.schritt, wert: reglerWert(T.p.g[key], std, r), std, text: (v) => globText(key, v), setz: (v) => globAendern(key, v),
      mitte: key === "filter" || key === "transpose", nach: key === "bpm" ? kopfZeichnen : null };
  }
  if (t[0] === "s") {
    const F = { vel: [0, 1, 127, 1, "Anschlag", 100], len: [2, 1, 32, 1, "Länge", 1], prob: [3, 0, 100, 5, "Chance", 100], mt: [6, -50, 50, 5, "Versatz", 0] }[t[1]];
    const s = M().spuren[T.spur][T.cur] || T.vorgabe;
    const text = { vel: (v) => v + (v >= 110 ? " · Akzent" : ""), len: (v) => v + (v === 1 ? " Schritt" : " Schritte"), prob: (v) => v + " %",
      mt: (v) => (v === 0 ? "genau" : (v < 0 ? "früher " + -v : "später " + v) + " %") }[t[1]];
    return { name: F[4], min: F[1], max: F[2], schritt: F[3], wert: s[F[0]], std: F[5], text, mitte: t[1] === "mt", setz: (v) => { v = grenze(Math.round(v / F[3]) * F[3], F[1], F[2]); schrittFeld(F[0], v); return v; } };
  }
  if (id === "x:dichte") {
    const m = M();
    return { name: "Dichte", min: 5, max: 100, schritt: 5, wert: (m.dichte || [])[T.spur] == null ? 100 : m.dichte[T.spur], std: 100, text: (v) => v + " %",
      setz: (v) => { v = grenze(Math.round(v / 5) * 5, 5, 100); if (!m.dichte) m.dichte = new Array(NT).fill(100); m.dichte[T.spur] = v; musterSenden([T.spur]); rasterZellen(); return v; } };
  }
  if (id === "x:tlen") {
    const m = M();
    return { name: "Spurlänge", min: 1, max: 64, schritt: 1, wert: m.tlen[T.spur] || m.len, std: m.len, text: (v) => (v === m.len ? "wie Muster" : v + " Schritte"),
      setz: (v) => { v = grenze(Math.round(v), 1, 64); m.tlen[T.spur] = v === m.len ? 0 : v; T.cur = Math.min(T.cur, v - 1); musterSenden([T.spur]); rasterZellen(); return v; } };
  }
  return null;
}
function rg(id, name) {
  const r = reglerInfo(id), w = ((r.wert - r.min) / (r.max - r.min)) * 100;
  return `<div class="rg${r.mitte ? " mitte" : ""}" data-r="${id}" style="--w:${w.toFixed(1)}%"><span>${esc(name || r.name)}</span><span class="rw">${esc(r.text(r.wert))}</span></div>`;
}
function reglerZeigen(el, r, v) {
  el.style.setProperty("--w", (((v - r.min) / (r.max - r.min)) * 100).toFixed(1) + "%");
  const w = $(".rw", el) || (el.parentNode && $(".wt", el.parentNode));
  if (w) w.textContent = r.text(v);
}

// ------------------------------------------------------------------------------------------------ Schritte
const RANG = {};
[0, 8, 4, 12, 2, 10, 6, 14, 3, 11, 7, 15, 1, 9, 5, 13].forEach((p, i) => { RANG[p] = i; });
function dichteMaske(m, t) {                       // welche gesetzten Schritte bei der eingestellten Dichte klingen (wie modell.dichte_maske)
  const d = (m.dichte || [])[t] == null ? 100 : m.dichte[t], sp = m.spuren[t];
  const gesetzt = [];
  sp.forEach((s, i) => { if (s) gesetzt.push(i); });
  if (d >= 100 || !gesetzt.length) return new Set(gesetzt);
  const rang = (i) => RANG[i % 16] - (sp[i][0] >= 110 ? 6 : 0);
  gesetzt.sort((a, b) => rang(a) - rang(b) || a - b);
  return new Set(gesetzt.slice(0, Math.max(1, Math.ceil((gesetzt.length * d) / 100))));
}
const SCHRITT_STD = [100, 0, 1, 100, 1, 0, 0];
function schrittSetzen(t, pos, s) {
  // nie ein kurzer Schritt im Projekt (wie Tekk-Maschine 1.13: sonst ändert Speichern/Laden ihn)
  M().spuren[t][pos] = s ? s.concat(SCHRITT_STD.slice(s.length)).slice(0, 7) : s;
  musterSenden([t]);
}
function neuerSchritt(t) {
  const s = T.vorgabe.slice();
  if (!istSynth(t)) { s[1] = 0; s[2] = 1; s[5] = 0; }
  return s;
}
function schrittFeld(feld, v) {
  const m = M();
  let s = m.spuren[T.spur][T.cur];
  if (!s) s = neuerSchritt(T.spur);
  s[feld] = v;
  T.vorgabe = s.slice();
  schrittSetzen(T.spur, T.cur, s);
  rasterZellen();
}

// ------------------------------------------------------------------------------------------------ Raster
function breit() { return window.innerWidth >= 560; }
function zelleKlassen(m, t, pos, maske) {
  const s = m.spuren[t][pos], ln = m.tlen[t] || m.len;
  let k = pos % 4 === 0 ? " vier" : "";
  if (pos >= ln) k += " weg";
  if (s) {
    k += " an";
    if (s[0] >= 110) k += " akz";
    if (s[3] < 100) k += " chance";
    if (s[4] > 1) k += " wirbel";
    if (!maske.has(pos)) k += " matt";
  }
  if (t === T.spur && pos === T.cur && s) k += " gew";
  return k;
}
function bauenHTML() {
  const key = T.p.akt + ":" + T.spur, m = M();
  return `<div class="reihe eng">
      <button class="klein" data-a="spurWuerfeln" style="color:var(--orange)">Spur würfeln</button>
      <button class="klein" data-a="figur" data-v="-1">◀</button><div class="figur">${esc(T.figurName[key] || "Figur")}</div><button class="klein" data-a="figur" data-v="1">▶</button>
    </div>` + klapp("bauen", "Mehr für diese Spur und dieses Muster", () => `<div class="zweispaltig">${rg("x:dichte")}${rg("p:var")}</div>
    <div class="reihe eng"><button class="klein platz" data-a="drehen" data-v="-1">⇤ schieben</button><button class="klein platz" data-a="drehen" data-v="1">schieben ⇥</button>
      <button class="klein platz" data-a="schrittBlatt">Schritt fein</button></div>
    <div class="reihe eng" style="margin-top:6px"><button class="klein platz" data-a="taktKopieren">Takt 1 → alle</button><button class="klein platz" data-a="spurLeeren">Spur leeren</button></div>
    ${rg("x:tlen")}
    <div class="reihe" style="margin-top:6px"><span class="leise">Muster-Länge in Takten</span>` +
    [1, 2, 3, 4].map((i) => `<button class="chip klein${m.len === i * 16 ? " an" : ""}" data-a="musterLaenge" data-v="${i * 16}">${i}</button>`).join("") + `</div>`);
}
/* ✎ Halten (Bearbeiten wie an einem Step-Sequencer): die Variationen zum Wechseln und die Werkzeuge fürs Umbauen.
   Im Kopiermodus: Quelle orange, Ziele grün, dazu ✕ · ganz/Spur · Einfügen. */
function halteVariationenHTML() {
  const p = T.p, k = T.kopie, spielt = T.spielt ? T.lauf : -1;
  let h = `<div class="halte-vars">`;
  for (let i = 0; i < NPAT; i++) {
    const leer = musterLeer(p.muster[i]);
    if (leer && i !== p.akt && !(k && k.ziele.includes(i))) continue;
    let kl = leer ? " leer" : "";
    if (k) kl += i === k.quelle ? " quelle" : (k.ziele.includes(i) ? " ziel" : "");
    else if (i === p.akt) kl += " an";
    if (i === spielt) kl += " lauf";
    h += `<button class="hv${kl}" data-a="halteVar" data-v="${i}">${esc(I().muster_namen[i])}</button>`;
  }
  if (k) {                                          // als Ziel taugen auch freie Plätze
    const frei = [];
    for (let i = 0; i < NPAT; i++) if (musterLeer(p.muster[i]) && i !== p.akt && !k.ziele.includes(i)) frei.push(i);
    h += frei.map((i) => `<button class="hv leer" data-a="halteVar" data-v="${i}">${esc(I().muster_namen[i])}</button>`).join("");
  }
  return h + `</div>`;
}
function halteWerkzeugHTML() {
  const k = T.kopie;
  if (k) return `<div class="reihe eng halte-werk"><button class="chip klein rot an" data-a="kopieAbbrechen" aria-label="Kopieren abbrechen">✕</button>
      <button class="chip klein${k.nurSpur ? " an" : ""}" data-a="kopieArt">${k.nurSpur ? "nur " + esc(T.p.spuren[T.spur].name) : "ganze Variation"}</button>
      <button class="chip klein gruen${k.ziele.length ? " an" : ""}" data-a="kopieEinfuegen">Einfügen${k.ziele.length ? " " + k.ziele.length : " …"}</button></div>`;
  return `<div class="reihe eng halte-werk"><button class="chip klein" data-a="spurLeeren">Spur leeren</button>
      <button class="chip klein" data-a="kopieStart">⧉ Kopieren</button>
      <button class="chip klein gruen${T.e.folgen ? " an" : ""}" data-a="seiteFolgt">Seite folgt</button></div>`;
}
function rasterHTML() {
  const p = T.p, m = M(), seiten = Math.ceil(m.len / 16), b = breit(), hb = !!T.bearbeiten;
  let h = `<div class="reihe raster-kopf"><span class="leise">Takt</span>`;
  for (let i = 0; i < seiten; i++) h += `<button class="chip klein${i === T.seite ? " an" : ""}" data-a="seite" data-v="${i}">${i + 1}</button>`;
  if (hb && b) h += halteVariationenHTML() + halteWerkzeugHTML();
  else h += `<span class="platz"></span>`;
  h += `<button class="chip klein halte${hb ? " an" : ""}" data-a="bearbeiten" title="Bearbeiten: hier bleiben">✎ Halten</button>`;
  if (b && !hb) h += `<button class="chip klein" data-a="bauenBlatt">Bauen</button>`;
  h += `</div>`;
  if (hb && !b) h += `<div class="reihe raster-kopf">${halteVariationenHTML()}</div>`;
  h += `<div class="raster-zeilen">`;
  for (let t = 0; t < NT; t++) {
    const sp = p.spuren[t], maske = dichteMaske(m, t);
    h += `<div class="zeile${t === T.spur ? " gew" : ""}${sp.p.mute ? " stumm" : ""}" style="--f:${FARBEN[t]}">
      <button class="sn" data-a="spur" data-v="${t}">${esc(sp.name)}</button><div class="zellen" data-t="${t}">`;
    for (let i = 0; i < 16; i++) { const pos = T.seite * 16 + i; h += `<i class="z${zelleKlassen(m, t, pos, maske)}" data-p="${pos}"></i>`; }
    h += `</div><button class="sm${sp.p.mute ? " an" : ""}" data-a="stumm" data-v="${t}">M</button></div>`;
  }
  h += `</div>`;
  if (!b) {
    const t = T.spur, maske = dichteMaske(m, t);
    h += `<div class="raster-fuss"><div class="pads" data-t="${t}" style="--f:${FARBEN[t]}">`;
    for (let i = 0; i < 16; i++) {
      const pos = T.seite * 16 + i, s = m.spuren[t][pos];
      h += `<button class="pad${zelleKlassen(m, t, pos, maske)}" data-p="${pos}"><b>${s ? esc(notenName(s[1], t)) : ""}</b><small>${pos + 1}</small></button>`;
    }
    h += `</div><div style="margin-top:6px">${hb ? halteWerkzeugHTML() : bauenHTML()}</div></div>`;
  }
  return h;
}
let zellenRef = [], padRef = [], nameRef = [], laufAlt = [];
function rasterBinden() {
  zellenRef = $$("#mitte .zellen").map((z) => [...z.children]);
  padRef = $$("#mitte .pad");
  nameRef = $$("#mitte .zeile .sn");
  laufAlt = [];
}
function rasterZellen() {                          // nur die Kästchen neu färben (billig, nach jedem Tippen)
  if (T.ansicht !== "raster") return;
  const m = M();
  for (let t = 0; t < NT && t < zellenRef.length; t++) {
    const maske = dichteMaske(m, t);
    zellenRef[t].forEach((el, i) => { el.className = "z" + zelleKlassen(m, t, T.seite * 16 + i, maske); });
    if (t === T.spur) padRef.forEach((el, i) => {
      const pos = T.seite * 16 + i, s = m.spuren[t][pos];
      el.className = "pad" + zelleKlassen(m, t, pos, maske);
      el.firstChild.textContent = s ? notenName(s[1], t) : "";
    });
  }
  laufAlt = [];
}
function rasterTakt(z) {
  for (let t = 0; t < NT && t < nameRef.length; t++) nameRef[t].style.setProperty("--pk", Math.min(1, z[5 + t] * 1.6).toFixed(2));
  const zeigt = T.spielt && T.lauf === T.p.akt;
  for (let t = 0; t < NT && t < zellenRef.length; t++) {
    const i = zeigt ? (z[52 + t] | 0) - T.seite * 16 : -1;
    if (laufAlt[t] === i) continue;
    const alt = laufAlt[t];
    if (alt >= 0 && alt < 16) { zellenRef[t][alt].classList.remove("lauf"); if (t === T.spur && padRef[alt]) padRef[alt].classList.remove("lauf"); }
    if (i >= 0 && i < 16) { zellenRef[t][i].classList.add("lauf"); if (t === T.spur && padRef[i]) padRef[i].classList.add("lauf"); }
    laufAlt[t] = i;
  }
}

/* Finger im Raster: tippen = Schritt setzen/löschen · wischen = mehrere in einem Zug · lange drücken = fein einstellen
   (oben im Raster jede Spur, im Hochformat zusätzlich die großen Felder der gewählten Spur unten) */
let mal = null;
function malStart(e) {
  const feld = e.target.closest(".z, .pad"), kasten = feld && feld.parentNode;
  if (!feld || !kasten || kasten.dataset.t == null) return false;
  // (auch im Hochformat setzen die Kästchen oben Schritte – vorher wählten sie dort nur die Spur, und der Tipp blieb ohne Punkt)
  const t = +kasten.dataset.t;
  const pos = +feld.dataset.p;
  mal = { t, kasten, id: e.pointerId, start: pos, setzen: !M().spuren[t][pos], gemalt: false, lang: false, x: e.clientX, y: e.clientY };
  mal.zeit = setTimeout(() => { if (mal && !mal.gemalt) { mal.lang = true; langDruck(t, pos); } }, 420);
  try { kasten.setPointerCapture(e.pointerId); } catch (f) { /* egal */ }
  T.beruehrt = Date.now();
  return true;
}
function malZug(e) {
  if (!mal || e.pointerId !== mal.id || mal.lang) return;
  const el = document.elementFromPoint(e.clientX, e.clientY), feld = el && el.closest(".z, .pad");
  if (!feld || feld.parentNode !== mal.kasten) return;
  const pos = +feld.dataset.p;
  if (!mal.gemalt) {
    if (pos === mal.start) return;
    mal.gemalt = true;
    clearTimeout(mal.zeit);
    merken();
    malFeld(mal.start);
  }
  malFeld(pos);
}
function malFeld(pos) {
  const sp = M().spuren[mal.t];
  if (pos >= laenge(mal.t) || !!sp[pos] === mal.setzen) return;
  sp[pos] = mal.setzen ? neuerSchritt(mal.t) : null;
  if (mal.setzen) T.cur = pos;
  mal.schmutzig = true;
  rasterZellen();
}
function malEnde(e) {
  if (!mal || e.pointerId !== mal.id) return;
  clearTimeout(mal.zeit);
  const m = mal;
  mal = null;
  if (m.lang) return;
  if (m.gemalt) { if (m.schmutzig) musterSenden([m.t]); return; }
  if (e.type === "pointercancel") return;
  feldTipp(m.t, m.start);
}
function feldTipp(t, pos) {
  if (pos >= laenge(t)) return;
  merken();
  const andere = t !== T.spur;
  if (andere) spurWahl(t, false, true);
  const s = M().spuren[t][pos];
  if (s) schrittSetzen(t, pos, null);
  else {
    T.cur = pos;
    schrittSetzen(t, pos, neuerSchritt(t));
    if (!T.spielt) spurKlangLaden(t).then(() => vorhoeren(t, (M().spuren[t][pos] || [0, 0])[1]));
  }
  if (andere) zeichnen(); else rasterZellen();
}
function langDruck(t, pos) {
  if (pos >= laenge(t)) return;
  const andere = t !== T.spur;
  if (andere) spurWahl(t, false, true);
  T.cur = pos;
  if (!M().spuren[t][pos]) { merken(); schrittSetzen(t, pos, neuerSchritt(t)); }
  else T.vorgabe = M().spuren[t][pos].slice();
  if (andere) zeichnen(); else rasterZellen();
  schrittBlatt();
}

function spurWahl(t, hoeren, still) {
  T.spur = t;
  T.cur = Math.min(T.cur, laenge(t) - 1);
  if (hoeren) spurKlangLaden(t, true);
  if (!still) zeichnen();
}

function schrittBlatt() {
  const t = T.spur, sp = T.p.spuren[t], s = M().spuren[t][T.cur];
  if (!s) return melde("Erst einen Schritt setzen – dann lange darauf drücken", 3);
  let h = `<div class="blatt-kopf"><b style="color:${FARBEN[t]}">${esc(sp.name)} · Schritt ${T.cur + 1}</b>
    <button data-a="schrittWeiter" data-v="-1">◀</button><button data-a="schrittWeiter" data-v="1">▶</button><button data-a="blattZu">Fertig</button></div>`;
  if (istSynth(t)) {
    const st = I().skalen[T.p.skala] || I().skalen.Moll;
    h += `<h3>Ton</h3><div class="toene">`;
    for (let o = 1; o >= -1; o--) for (const x of st) { const n = o * 12 + x; h += `<button class="${s[1] === n ? "an" : ""}" data-a="schrittTon" data-v="${n}">${esc(notenName(n, t))}</button>`; }
    h += `</div>`;
  } else {
    h += `<h3>Tonhöhe</h3><div class="reihe eng"><button data-a="schrittTonRel" data-v="-12">−12</button><button data-a="schrittTonRel" data-v="-1">−1</button>
      <div class="figur" style="font-size:18px">${s[1] > 0 ? "+" : ""}${s[1]}</div><button data-a="schrittTonRel" data-v="1">+1</button><button data-a="schrittTonRel" data-v="12">+12</button></div>`;
  }
  h += rg("s:vel") + rg("s:len") + rg("s:prob") + rg("s:mt");
  h += `<div class="reihe" style="margin-top:6px"><span class="leise">Wirbel</span>`;
  for (let i = 1; i <= 4; i++) h += `<button class="chip${s[4] === i ? " an" : ""}" data-a="schrittWirbel" data-v="${i}">${i === 1 ? "aus" : i + "×"}</button>`;
  if (istSynth(t)) h += `<button class="chip${s[5] ? " an" : ""}" data-a="schrittSlide">Slide</button>`;
  h += `<span class="platz"></span><button class="chip rot an" data-a="schrittLoeschen">Löschen</button></div>`;
  blatt(h, "schritt");
}

// ------------------------------------------------------------------------------------------------ Klang
function spurenHTML() {
  return `<div class="spuren">` + T.p.spuren.map((sp, t) => `<button class="${t === T.spur ? "an" : ""}" style="--f:${FARBEN[t]}" data-a="spur" data-v="${t}" data-hoeren="1">${esc(sp.name)}</button>`).join("") + `</div>`;
}
/* Die Spur-Knöpfe im Klang-Fenster blitzen auf, wenn auf der Spur gerade ein Ton spielt – so findet man die richtige Spur mit dem Auge. */
const spurGlut = new Float32Array(8);
function spurenTakt(z) {
  const k = document.querySelectorAll(".spuren button");
  for (let t = 0; t < k.length && t < 8; t++) {
    const pegel = Math.min(1, z[5 + t] * 1.8);
    spurGlut[t] = pegel > spurGlut[t] ? pegel : spurGlut[t] * 0.82;
    const g = spurGlut[t] > 0.04 ? spurGlut[t] : 0;
    k[t].style.boxShadow = g ? `inset 0 0 0 2px color-mix(in srgb, var(--f) ${Math.round(45 + 55 * g)}%, #fff ${Math.round(40 * g)}%)` : "";
    k[t].style.background = g && !k[t].classList.contains("an") ? `color-mix(in srgb, var(--f) ${Math.round(12 + 50 * g)}%, #1a1410)` : "";
  }
}
function klangHTML() {
  const t = T.spur, sp = T.p.spuren[t], syn = istSynth(t), k = klangKennung(t), urteil = k && kernDa() ? py("urteil", k) : "";   // (solange der Würfel lädt: ohne Urteil – es wird gleich neu gezeichnet)
  let h = spurenHTML();
  h += `<div class="karte" style="margin-top:8px"><div class="reihe"><div class="platz"><div class="leise">${syn ? "Synth" : "Sample"}</div><div class="klangname">${esc(klangName(t))}</div></div>
    <button class="gross" data-a="hoeren" style="width:64px;color:var(--gruen)">▶</button></div>
    <div class="reihe" style="margin-top:8px"><button class="platz" data-a="regal" style="border-color:var(--gold);color:var(--hell)">Klang wählen</button>
    ${k ? `<button class="chip gruen${urteil === "gut" ? " an" : ""}" data-a="daumen" data-v="1" aria-label="Klang gut">gut</button><button class="chip rot" data-a="daumen" data-v="0" aria-label="Klang raus">raus</button>` : ""}</div></div>`;
  // immer da: die vier Regler, die man am häufigsten anfasst – alles Weitere zugeklappt darunter
  const vorn = syn ? ["cut", "res", "envmod", "vol"] : ["vol", "tune", "decay", "cut"];
  h += `<div class="zweispaltig" style="margin-top:8px">` + vorn.map((key) => rg("p:" + key)).join("") + `</div>`;
  for (const [titel, keys] of (syn ? I().seiten_synth : I().seiten_sample)) {
    const rest = keys.filter((key) => !vorn.includes(key));
    if (rest.length) h += klapp("klang:" + titel, titel, () => `<div class="zweispaltig">` + rest.map((key) => rg("p:" + key)).join("") + `</div>`, rest.map((key) => I().spur_regler[key].name).join(" · "));
  }
  const fest = (T.p.fest || []).includes(t);
  h += klapp("klang:mehr", "Spur", () => `<div class="reihe"><button class="chip" data-a="typWechsel">${syn ? "zu Sample machen" : "zu Synth machen"}</button>
    <button class="chip${fest ? " an" : ""}" data-a="fest" data-v="${t}">${fest ? "bleibt beim Würfeln" : "wird mitgewürfelt"}</button>
    <button class="chip" data-a="spurWuerfeln" style="color:var(--orange)">Linie neu würfeln</button></div>`, syn ? "Synth" : "Sample");
  return h;
}

function regalBlatt(fach) {
  const t = T.spur, f = I().faecher;
  if (fach == null) {
    const jetzt = klangKennung(t);
    fach = f.findIndex((x) => jetzt && x.klaenge.some((k) => k[1] === jetzt));
    if (fach < 0) fach = Math.max(0, f.findIndex((x) => x.titel === ["Kicks", "Snares & Claps", "Hats & Becken", "Percussion", "Bass", "Synth", "Synth", "Effekte"][t]));
    T.regalGemerkt = false;
  }
  T.regalFach = fach;
  const jetzt = klangKennung(t), g = py("geschmack_stand");
  let h = `<div class="blatt-kopf"><b style="color:${FARBEN[t]}">Klang für ${esc(T.p.spuren[t].name)}</b><button data-a="blattZu">Fertig</button></div><div class="faecher">`;
  f.forEach((x, i) => { h += `<button class="chip klein${i === fach ? " an" : ""}" data-a="regalFach" data-v="${i}">${esc(x.titel)}</button>`; });
  h += `</div><div class="regal">`;
  for (const [kurz, kennung] of f[fach].klaenge) {
    const kl = (kennung === jetzt ? " an" : "") + (g.gut[kennung] ? " gut" : "") + (g.raus.includes(kennung) ? " raus" : "");
    h += `<button class="${kl}" data-a="klangNehmen" data-v="${esc(kennung)}">${esc(kurz)}</button>`;
  }
  h += `</div>`;
  blatt(h, "regal", true);
  const an = $("#blatt .faecher .an");
  if (an) an.scrollIntoView({ inline: "center", block: "nearest" });
}
function klangNehmen(kennung, knopf) {
  const t = T.spur;
  if (!T.regalGemerkt) { merken(); T.regalGemerkt = true; }
  const r = py("klang_nehmen", T.p, t, kennung);
  T.p.spuren[t] = r.spur;
  spurPlatz(t);
  spurSenden(t);
  spurKlangLaden(t, true);
  $$("#blatt .regal .an").forEach((el) => el.classList.remove("an"));
  if (knopf) knopf.classList.add("an");
  if (r.st != null && Math.abs(r.st) >= 0.05) melde(`auf ${I().noten[(T.p.grundton | 0) % 12]} gestimmt (${r.st > 0 ? "+" : ""}${r.st.toFixed(1)} Halbtöne)`, 1.5);
  T.schmutzig = true;
}
