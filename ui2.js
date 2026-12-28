/* Tekk-Maschine für Android – Oberfläche, Teil 2: Mischer, Muster, Live, Blätter, alle Aktionen, Finger-Ereignisse, Start. */
"use strict";

// ------------------------------------------------------------------------------------------------ Mischer
const BAENKE = [["vol", "Pegel"], ["pan", "Pan"], ["cut", "Filter"], ["dly", "Delay"], ["rev", "Hall"], ["sc", "Pumpen"], ["fx2", "Psy-Effekt"], ["drive", "Zerre"]];
function mischerHTML() {
  const p = T.p, key = T.e.bank, mehr = T.alleAuf || (T.auf || {}).baenke || BAENKE.findIndex((x) => x[0] === key) >= 4;
  let h = `<div class="reihe" style="flex:none">` + BAENKE.slice(0, mehr ? 8 : 4).map(([k, n]) => `<button class="chip klein${k === key ? " an" : ""}" data-a="bank" data-v="${k}">${n}</button>`).join("") +
    `<button class="chip klein" data-a="klapp" data-v="baenke">${mehr ? "weniger" : "mehr …"}</button><span class="platz"></span>
     <button class="chip klein${T.alleAuf || (T.auf || {}).szenen ? " an" : ""}" data-a="klapp" data-v="szenen">Szenen</button></div><div class="pult">`;
  for (let t = 0; t < NT; t++) {
    const sp = p.spuren[t], r = reglerInfo(`p:${t}:${key}`), w = ((r.wert - r.min) / (r.max - r.min)) * 100;
    h += `<div class="zug" style="--f:${FARBEN[t]}"><div class="nm">${esc(sp.name)}</div>
      <div class="fd${key === "pan" ? " mittig" : ""}" data-r="p:${t}:${key}" style="--w:${w.toFixed(1)}%"><i class="pg"></i></div><div class="wt">${esc(r.text(r.wert))}</div>
      <button class="m${sp.p.mute ? " an" : ""}" data-a="stumm" data-v="${t}">M</button><button class="s${T.solo >> t & 1 ? " an" : ""}" data-a="solo" data-v="${t}">S</button></div>`;
  }
  const r = reglerInfo("g:vol"), w = ((r.wert - r.min) / (r.max - r.min)) * 100;
  h += `<div class="zug"><div class="nm" style="color:var(--hell)">Summe</div><div class="fd" data-r="g:vol" style="--w:${w.toFixed(1)}%"><i class="pg"></i><i class="pg" style="right:10px"></i></div>
    <div class="wt">${esc(r.text(r.wert))}</div><button data-a="alleLaut" style="grid-row:span 2;flex:1;max-height:72px">alle<br>laut</button></div></div>`;
  if (T.alleAuf || (T.auf || {}).szenen) {
    h += `<div class="reihe eng" style="flex:none"><button class="chip klein${T.szSpeichern ? " an" : ""}" data-a="szSpeichern">speichern</button>`;
    for (let i = 0; i < 8; i++) h += `<button class="klein platz${p.szenen[i] == null ? "" : " chip an"}" style="padding:0;min-width:0" data-a="szene" data-v="${i}">${i + 1}</button>`;
    h += `</div>`;
  }
  return h;
}
let pegelRef = [];
function mischerTakt(z) {
  if (!pegelRef.length) pegelRef = $$("#mitte .pg");
  for (let i = 0; i < pegelRef.length; i++) {
    const v = z[i < 8 ? 5 + i : 13 + (i - 8)] || 0;
    const el = pegelRef[i];
    el.style.height = Math.min(100, Math.sqrt(v) * 100).toFixed(0) + "%";
    el.classList.toggle("heiss", i >= 8 && z[61] < 0.9);
  }
}

// ------------------------------------------------------------------------------------------------ Muster
/* Die 16 Muster-Plätze mit „Übergang“ und „Variation“ – stehen in der Live-Ansicht direkt neben Filterfeld und Flächen. */
function plaetzeHTML() {
  const p = T.p, wartet = T.z ? T.z[3] | 0 : -1, start = T.spielt ? -1 : startVariation();
  let h = `<div class="plaetze">`;
  for (let i = 0; i < NPAT; i++) {
    const leer = musterLeer(p.muster[i]);
    h += `<button class="${leer ? "leer" : ""}${i === p.akt ? " gew" : ""}${T.spielt && i === T.lauf ? " lauf" : ""}${i === wartet ? " wartet" : ""}${i === start ? " start" : ""}" data-a="muster" data-v="${i}">
      <b>${I().muster_namen[i]}</b><small>${i === start ? "▶ startet hier" : esc((p.titel || [])[i] || (leer ? "frei" : "eigenes"))}</small></button>`;
  }
  return h + `</div><div class="reihe eng mitkette" style="margin-top:6px"><button class="chip platz" data-a="uebergang" style="color:var(--orange)">Übergang → nächstes</button>
    <button class="chip platz" data-a="variation">Variation</button>
    <button class="chip platz" data-a="livePads">${T.e.live_pads !== false ? "Feld ⇄" : "Pads ⇄"}</button>
    ${ketteKnopfHTML("platz")}</div>`;
}
function musterKlappHTML() {                       // was man an Mustern seltener braucht: zugeklappt unter der Live-Ansicht
  const p = T.p, m = M(), ak = p.akkorde;
  let h = "";
  h += klapp("m:bearbeiten", "Muster bearbeiten", () => `<div class="reihe"><button class="chip" data-a="musterKopie">Kopie</button><button class="chip" data-a="musterLeeren">Leeren</button>
    ${Object.keys(m.auto || {}).length ? `<button class="chip" data-a="autoLoeschen">Bewegungen löschen (${Object.keys(m.auto).length})</button>` : ""}</div>`, I().muster_namen[p.akt]);

  h += klapp("m:kette", "Lied-Kette", () => {
    let k = `<div class="reihe"><button class="chip gruen${T.e.lied ? " an" : ""}" data-a="lied">${T.e.lied ? "Lied läuft durch" : "Muster bleibt stehen"}</button>`;
    (p.kette || []).forEach((x, i) => {
      k += `<button class="chip klein${T.e.lied && T.z && (T.z[47] | 0) === i ? " an" : ""}" data-a="ketteTipp" data-v="${i}">${I().muster_namen[x]}<span class="leise"> ×${(p.kette_n || [])[i] || 1}</span></button>`;
    });
    return k + `<button class="chip klein" data-a="vonVorn">⏮ von vorn</button><button class="chip klein" data-a="ketteDazu">＋ ${I().muster_namen[p.akt]}</button>${(p.kette || []).length ? `<button class="chip klein" data-a="ketteWeg">⌫</button>` : ""}</div>
      <div class="leise" style="margin-top:4px">Eintrag antippen = Wiederholungen (1 · 2 · 4 · 8)</div>`;
  }, T.e.lied ? "an" : "aus");

  h += klapp("m:tonart", "Tonart", () => `<div class="reihe">` + I().noten.map((n, i) => `<button class="chip klein${i === (p.grundton | 0) % 12 ? " an" : ""}" style="min-width:44px" data-a="grundton" data-v="${i}">${n}</button>`).join("") + `</div>
    <div class="reihe" style="margin-top:6px">` + Object.keys(I().skalen).map((n) => `<button class="chip klein${n === p.skala ? " an" : ""}" data-a="skala" data-v="${esc(n)}">${esc(n)}</button>`).join("") + `</div>`, tonartText());

  h += klapp("m:akkorde", "Akkordfolge", () => {
    let k = `<div class="reihe"><span class="leise">Akkorde</span>`;
    for (let i = 1; i <= 8; i++) k += `<button class="chip klein${ak.n === i ? " an" : ""}" style="min-width:38px;padding:0" data-a="akkN" data-v="${i}">${i}</button>`;
    k += `</div><div class="reihe" style="margin-top:6px">`;
    for (let i = 0; i < ak.n; i++) {
      k += `<div class="akk"><button data-a="akk" data-v="${i}" data-d="1">▲</button><b${T.spielt && T.z && (T.z[36] | 0) === i ? ' style="color:var(--gruen)"' : ""}>${I().noten[(((p.grundton | 0) + ak.stufen[i]) % 12 + 12) % 12]}</b><button data-a="akk" data-v="${i}" data-d="-1">▼</button></div>`;
    }
    return k + `</div><div class="reihe" style="margin-top:6px"><span class="leise">jeder dauert</span>` +
      I().folge_schritte.map(([n, name]) => `<button class="chip klein${ak.schritte === n ? " an" : ""}" data-a="akkDauer" data-v="${n}">${esc(name)}</button>`).join("") + `</div>`;
  }, ak.stufen.slice(0, ak.n).map((x) => I().noten[(((p.grundton | 0) + x) % 12 + 12) % 12]).join(" "));

  h += klapp("m:fill", "Auto-Fill", () => `<div class="reihe">` + [[0, "aus"], [4, "alle 4 Takte"], [8, "alle 8 Takte"]].map(([n, name]) => `<button class="chip klein${(T.e.autofill | 0) === n ? " an" : ""}" data-a="autofill" data-v="${n}">${name}</button>`).join("") + `</div>`,
    (T.e.autofill | 0) ? "alle " + T.e.autofill + " Takte" : "aus");
  h += klapp("m:akzente", "Akzente in der Lied-Kette", () => `<small>Wirbel, Atemholen oder Echo-Wurf an Wendepunkten – selten, nie zweimal gleich</small><div class="reihe">` +
    [[true, "an"], [false, "aus"]].map(([v, name]) => `<button class="chip klein${(T.e.akzente !== false) === v ? " an" : ""}" data-a="akzente" data-v="${v ? 1 : 0}">${name}</button>`).join("") + `</div>`,
    T.e.akzente !== false ? "an" : "aus");
  return h;
}

let musterStand = "";
function musterTakt(z) {                           // nur umfärben, was sich bewegt – nie das Bild unter dem Finger neu aufbauen
  const start = T.spielt ? -1 : startVariation();
  const stand = [T.spielt, T.lauf, z[3] | 0, z[36] | 0, z[41] | 0, z[47] | 0, start].join();
  if (stand === musterStand) return;
  if (musterStand && musterStand.split(",")[6] !== String(start)) { musterStand = stand; return zeichnen(); }   // „▶ startet hier“ ist umgezogen
  musterStand = stand;
  $$("#mitte .plaetze button").forEach((b, i) => { b.classList.toggle("lauf", T.spielt && i === T.lauf); b.classList.toggle("wartet", i === (z[3] | 0)); });
  $$("#mitte .akk b").forEach((b, i) => { b.style.color = T.spielt && (z[36] | 0) === i ? "var(--gruen)" : ""; });
  $$('#mitte [data-a="ketteTipp"]').forEach((b, i) => b.classList.toggle("an", T.e.lied && T.spielt && (z[47] | 0) === i));
}

// ------------------------------------------------------------------------------------------------ Live
const FLAECHEN = [["fill", "Fill", "#ff9000"], ["build", "Aufbau", "#f5d90a"], ["stutter", "Stotter", "#ff6096"], ["break", "Break", "#e5484d"],
  ["drums", "Drums weg", "#e8b04a"], ["melodie", "Melodie weg", "#e8b04a"], ["echo", "Echo-Wurf", "#b04ad0"], ["sprung", "Springen", "#3dd68c"]];
const XY_ZIELE = [["fres", "Resonanz"], ["dly_fb", "Echos"], ["drive", "Zerre"], ["rev_mix", "Hall"]];
// ------------------------------------------------------------------------------------------------ Pads, Zeitleiste, Wurfkarte
function wurfSt() { const v = +T.e.wurf_echo; return v >= 0.1 && v <= 1 ? v : 1; }   // wie kräftig der Echo-Wurf zupackt (1 = voll)
const PAD_VOREIN = { pad_laut: 1, pad_echo: 0.3, pad_hall: 0.25 };   // Pad-Pegel (1 = 100 %), Anteil der Pads im Echo und im Hall
function padWert(k) { const v = T.e[k]; return v == null || !(v >= 0) ? PAD_VOREIN[k] : Math.min(k === "pad_laut" ? 3 : 1, +v); }
// Stimm-Effekte – wirken nur auf die Pads (wie am Zynthian: REC halten + Regler 1/2)
const STIMM_FX = [["aus", "#a69a8a"], ["Radio", "#ff9000"], ["Rückwärts", "#ff6096"], ["Tief", "#e5484d"], ["Hoch", "#f5d90a"], ["Stotter", "#ff6096"],
  ["Einfrieren", "#ffd98a"], ["Chor", "#b04ad0"], ["Wortsalat", "#3dd68c"]];
/* „FX“ über den Pads: antippen = Effekt an/aus · halten = Einstellungen (welcher Effekt, wie stark) */
function stimmFxWahlNr() {
  if (T.e.stimm_fx_wahl == null) { T.e.stimm_fx_wahl = (T.e.stimm_fx | 0) > 0 ? T.e.stimm_fx | 0 : 1; T.e.stimm_fx = 0; }   // (bis 1.33: FX schaltete durch)
  const v = T.e.stimm_fx_wahl | 0; return v >= 1 && v < STIMM_FX.length ? v : 1;
}
function stimmFx() {
  if (T.e.stimm_fx_an == null) { T.e.stimm_fx_an = !!T.e.stimm_fx_fest; delete T.e.stimm_fx_fest; }   // (bis 1.34: nur solange gedrückt / rastet ein)
  return T.e.stimm_fx_an ? stimmFxWahlNr() : 0;
}
function stimmFxBlatt() {
  const w = stimmFxWahlNr();
  blatt(`<div class="blatt-kopf"><b>Stimm-Effekt für die Pads</b><button data-a="blattZu">Fertig</button></div>
    <p class="leise">„FX“ antippen = Effekt an oder aus · halten = hierher. Einen Effekt antippen schaltet ihn gleich an.</p>
    <div class="reihe">` + STIMM_FX.slice(1).map(([n, f], i) => `<button class="chip${w === i + 1 ? " an" : ""}" style="${w === i + 1 ? `border-color:${f};color:${f}` : ""}" data-a="stimmFxWahl" data-v="${i + 1}">${n}</button>`).join("") + `</div>
    <h3>Stärke</h3><div class="reihe">` + [0.1, 0.3, 0.5, 0.7, 0.9, 1].map((v) => `<button class="chip${Math.abs(stimmFxSt() - v) < 0.03 ? " an" : ""}" data-a="stimmFxStWahl" data-v="${v}">${Math.round(v * 100)} %</button>`).join("") + `</div>
    <div class="reihe" style="margin-top:12px"><button class="chip gruen${T.e.stimm_fx_an ? " an" : ""}" data-a="stimmFxAn">${T.e.stimm_fx_an ? "Effekt ist an – antippen = aus" : "Effekt ist aus – antippen = an"}</button></div>`, "stimmfx");
}
function fxChipZeigen() {                          // ohne alles neu zu zeichnen (der Finger liegt noch drauf)
  const el = document.querySelector("#mitte .padkopf .fxchip");
  if (el) { el.classList.toggle("an", !!stimmFx()); el.classList.toggle("fest", !!stimmFx()); }
}
function stimmFxSt() { const v = T.e.stimm_fx_st; return v == null || !(v >= 0) ? 0.5 : Math.min(1, +v); }
function padSend() { ton({ c: "pad_send", echo: padWert("pad_echo"), hall: padWert("pad_hall") }); ton({ c: "pad_fx", art: stimmFx(), st: stimmFxSt() }); }
/* ---- Pad-Bewertungen (wie am Zynthian, Tekk-Maschine 1.31): jeder Anschlag wird gezählt; Pad 2 s halten = Daumen hoch / Favorit /
   Daumen runter. Daumen runter blendet aus – nie gelöscht (☰ → „Ausgeblendete Pads wieder zeigen“). Favoriten füllen die Bank
   „♥ Favoriten“ (je acht eine Bank), Gemochtes und oft Gespieltes die Bank „★ Lieblinge“. Geht mit „Bewertungen hochladen“ mit. */
const LIEBLINGE = "★ Lieblinge";
const FAVORITEN = "♥ Favoriten";
function padFavoriten() {                          // in der Reihenfolge, in der sie dazukamen – so rutscht auf der Bank nichts herum
  const d = padBew().pads;
  return Object.keys(d).filter((k) => d[k].fav && !d[k].weg).sort((a, b) => (+d[a].fav_zeit || 0) - (+d[b].fav_zeit || 0) || (a < b ? -1 : 1));
}
function favBaenke() { const n = Math.ceil(padFavoriten().length / 8), b = []; for (let i = 0; i < n; i++) b.push(i ? FAVORITEN + " " + (i + 1) : FAVORITEN); return b; }
function favSeite(b) { return b === FAVORITEN ? 0 : (String(b).startsWith(FAVORITEN + " ") && /^\d+$/.test(String(b).slice(FAVORITEN.length + 1)) ? Math.max(0, +String(b).slice(FAVORITEN.length + 1) - 1) : null); }
function padBew() { if (!T.padBew) { T.padBew = lager("tekk.padbew", null); if (!T.padBew || typeof T.padBew.pads !== "object") T.padBew = { pads: {} }; } return T.padBew; }
function padBewSichern() { lagern("tekk.padbew", padBew()); T.padBewGesichert = Date.now(); }
function padBewE(k, name) { const d = padBew().pads; if (!d[k]) d[k] = { n: 0 }; if (name) d[k].name = name; return d[k]; }
function padBewGeaendert() { T.padBewStand = (T.padBewStand | 0) + 1; T.padLieb = null; padBewSichern(); bewertungenBald(); }
function bewertungenBald() { clearTimeout(tagebuchMerken.uhr); tagebuchMerken.uhr = setTimeout(() => { tagebuchMerken.uhr = 0; bewertungenSenden(false); }, 10 * 60 * 1000); }
function padPunkte(e) { return e.weg || e.minus ? -1 : (e.fav ? 15 : 0) + 10 * (e.plus | 0) + 3 * Math.log2(1 + (e.n | 0)); }
function padWeg() { return Object.keys(padBew().pads).filter((k) => padBew().pads[k].weg).sort(); }
function padLieblinge() {                          // die besten acht: mindestens ein Pluspunkt oder fünfmal gespielt
  if (T.padLieb && (T.e.pad_bank === LIEBLINGE || Date.now() - T.padLieb.zeit < 5000)) return T.padLieb.k;
  const d = padBew().pads;
  const k = Object.keys(d).filter((x) => ((d[x].plus | 0) > 0 || d[x].fav || (d[x].n | 0) >= 5) && padPunkte(d[x]) > 0)
    .sort((a, b) => padPunkte(d[b]) - padPunkte(d[a]) || (a < b ? 1 : -1)).slice(0, 8);
  T.padLieb = { k, zeit: Date.now() };
  return k;
}
function padKurz(k) { return String(k).split("/").pop().replace(/^pad (Lesung )?/, ""); }
function padBaenke() {
  if (!T.padBaenke && kernDa()) T.padBaenke = py("pad_baenke");   // (solange der Würfel lädt: die gemerkten Bänke – oder noch keine)
  return favBaenke().concat(padLieblinge().length ? [LIEBLINGE] : [], T.padBaenke || []);
}
function padBank() { const b = T.e.pad_bank || "Stimmen"; return padBaenke().includes(b) ? b : "Stimmen"; }
function padBelegung() {
  const stimmen = T.e.pad_stimmen !== false, lieb = favSeite(padBank()) != null ? padFavoriten() : (padBank() === LIEBLINGE ? padLieblinge() : []);
  const schluessel = padBank() + "|" + ((T.p.grundton | 0) % 12) + "|" + T.p.skala + "|" + stimmen + "|" + (T.padBewStand | 0) + "|" + lieb.join(",");
  if (!kernDa()) return T.pads ? T.pads.bel : [];           // der Würfel lädt noch: die gemerkte Belegung zeigen
  if (!T.pads || T.pads.schluessel !== schluessel) T.pads = { schluessel, bel: py("pad_belegung", padBank(), T.p.grundton | 0, T.p.skala || null, stimmen, padWeg(), lieb) };
  return T.pads.bel;
}
function padBewertBlatt(i) {
  const pd = padBelegung()[i];
  if (!pd || !pd.kennung) return;
  T.padBewPad = { k: pd.kennung, name: pd.name };
  const e = padBew().pads[pd.kennung] || {};
  blatt(`<div class="blatt-kopf"><b>Pad ${i + 1} „${esc(pd.name)}“ · ${e.n | 0}× gespielt</b><button data-a="blattZu">Fertig</button></div>
    <div class="liste bewerten"><button data-a="padBewerten" data-v="plus" style="color:var(--gruen)">+ Daumen hoch ${"★".repeat(e.plus | 0)}</button>
    <button data-a="padBewerten" data-v="fav"${e.fav ? ' class="an"' : ""} style="color:var(--hell)">♥ Favorit${e.fav ? " ✓ (antippen = kein Favorit mehr)" : " → Bank „" + FAVORITEN + "“"}</button>
    <button data-a="padBewerten" data-v="weg" style="color:var(--rot)">− Daumen runter (ausblenden)</button>
    <button data-a="padBewerten" data-v="neutral" class="leise">Bewertung zurücksetzen</button></div>`, "padbew");
}
function verbanntBlatt() {                         // verbannte Klänge (Samples und Synth-Sorten): antippen = wieder zulassen
  const v = py("verbannt_liste");
  const liste = (titel, x) => x.length ? `<div class="leise" style="margin-top:8px">${titel}</div><div class="liste">` +
    x.map(([k, name]) => `<button data-a="klangZulassen" data-v="${esc(k)}">${esc(name)} <small class="leise">wieder zulassen</small></button>`).join("") + `</div>` : "";
  blatt(`<div class="blatt-kopf"><b>Verbannte Klänge</b><button data-a="blattZu">Fertig</button></div>` +
    (v.familien.length ? `<p class="leise">Kommt seltener, weil 3 oder mehr daraus verbannt sind: ${esc(v.familien.join(", "))}</p>` : "") +
    (v.synth.length + v.samples.length ? `<p class="leise">Antippen holt einen Klang zurück.</p>` + liste("Synth-Klänge (Aufgabe · Welle · Klangfarbe · Biss)", v.synth) + liste("Sample-Klänge", v.samples)
      : `<p class="leise">Nichts verbannt. „raus“ auf der Klang-Seite oder in der Wurfkarte verbannt einen Klang.</p>`), "verbannt");
}
function padAusgeblendetBlatt() {
  const w = padWeg();
  blatt(`<div class="blatt-kopf"><b>Ausgeblendete Pads</b><button data-a="blattZu">Fertig</button></div>` +
    (w.length ? `<p class="leise">Antippen holt es zurück.</p><div class="liste">` + w.map((k) => `<button data-a="padZurueck" data-v="${esc(k)}">${esc(padBew().pads[k].name || padKurz(k))} <small class="leise">${esc(padKurz(k))}</small></button>`).join("") + `</div>`
      : `<p class="leise">Nichts ausgeblendet. Ein Pad 2 Sekunden halten = bewerten (Daumen runter blendet aus).</p>`), "padweg");
}
function padSpielen(i) {
  const pd = padBelegung()[i];
  if (!pd || !pd.kennung) return;
  const e = padBewE(pd.kennung, pd.name);                 // zählen – sagt mehr über den Geschmack als jede Beschreibung
  e.n = (e.n | 0) + 1; const d = new Date(); e.zuletzt = d.toISOString().slice(0, 10);
  if (Date.now() - (T.padBewGesichert || 0) > 20000) { padBewSichern(); if (!tagebuchMerken.uhr) bewertungenBald(); }
  klangLaden(pd.slot).then(() => { padSend(); ton({ c: "pad", slot: pd.slot, rate: pd.rate, gain: pd.gain * padWert("pad_laut"), radio: pd.radio == null ? 1 : pd.radio, q: T.spielt ? 1 : 0 }); });
}
function padZeichen(pd) {
  const e = pd.kennung && padBew().pads[pd.kennung];
  if (!e) return "";
  return e.minus ? `<i class="pp minus">–</i>` : (e.plus ? `<i class="pp">${"●".repeat(e.plus)}</i>` : "");
}
function padsHTML() {
  const baenke = padBaenke(), nr = baenke.indexOf(padBank());
  return `<div class="padkopf"><button class="chip klein" data-a="padBankSchritt" data-v="-1" aria-label="vorige Bank">◂</button>` +
    `<button class="padname" data-a="padBankBlatt" aria-label="Bank wählen"><small>Bank</small>&nbsp;${nr + 1}&nbsp;·&nbsp;${esc(padBank())} <small>von ${baenke.length} ▾</small></button>` +
    `<button class="chip klein" data-a="padBankSchritt" data-v="1" aria-label="nächste Bank">▸</button>` +
    `<button class="chip klein fxchip${stimmFx() ? " an fest" : ""}" style="--k:${STIMM_FX[stimmFxWahlNr()][1]}" data-fx="1" aria-label="Stimm-Effekt: antippen an/aus, halten = Einstellungen">FX ${STIMM_FX[stimmFxWahlNr()][0]}` +
    `<i style="width:${Math.round(stimmFxSt() * 100)}%"></i></button></div><div class="padfeld">` +
    padBelegung().map((pd, i) => `<button class="pk${pd.kennung ? "" : " leer"}" style="--k:${FARBEN[pd.farbe]}" data-pad="${i}"><small>${i + 1}</small>${padZeichen(pd)}<b>${esc(pd.name)}</b></button>`).join("") + `</div>`;
}
const STUFE = { 0: 1, 11: 1, 3: 1, 10: 2, 1: 2, 4: 2, 5: 2, 9: 3, 12: 3, 2: 3, 6: 3, 7: 3, 8: 4 };
const STUFE_FARBE = { 1: "#463828", 2: "#785a28", 3: "#b07d26", 4: "#e8b04a" };
function zeitleisteHTML() {                        // das Lied als Zeitleiste: Blöcke so breit, wie sie dauern; der Strich zeigt, wo es steht
  const p = T.p, k = p.kette || [], n = p.kette_n || [];
  if (!T.e.lied || !k.length) return "";
  const dauer = k.map((m, i) => (n[i] || 1) * Math.max(16, p.muster[m].len));
  const ganz = dauer.reduce((a, b) => a + b, 0);
  return `<div class="zeitleiste${T.ketteHaelt ? " haelt" : ""}" id="zeitleiste">` + k.map((m, i) => `<span style="flex:${dauer[i]};background:${STUFE_FARBE[STUFE[m] || 2]};color:${(STUFE[m] || 2) >= 3 ? "#0b0908" : "#f3e9d8"}"
    data-a="ketteSpringen" data-v="${i}">${esc(((p.titel || [])[m] || I().muster_namen[m]).slice(0, 10))}</span>`).join("") + `<i id="zl-strich" data-ganz="${ganz}"></i></div>`;
}
function zeitleisteTakt(z) {
  const st = $("#zl-strich");
  if (!st) return;
  const p = T.p, k = p.kette || [], n = p.kette_n || [], pos = z[47] | 0;   // 47/48: was gerade klingt (41/46 springen schon einen halben Takt vorher weiter)
  if (!T.spielt || pos < 0 || pos >= k.length) { st.style.display = "none"; return; }
  let vorher = 0;
  for (let i = 0; i < pos; i++) vorher += (n[i] || 1) * Math.max(16, p.muster[k[i]].len);
  const ln = Math.max(16, p.muster[k[pos]].len), rest = Math.min(n[pos] || 1, Math.max(1, z[48] | 0));
  // nur, solange wirklich das Muster dieses Eintrags klingt, zählt der Schritt im Muster mit – sonst bleibt der Strich am Blockanfang
  const drin = (z[2] | 0) === k[pos] ? Math.min(ln - 1, (T.pos | 0) % ln) : 0;
  const hier = vorher + ((n[pos] || 1) - rest) * ln + drin;
  st.style.display = "";
  st.style.left = (100 * Math.min(1, hier / +st.dataset.ganz)) + "%";
}
/* Track bewerten (wie Tekk-Maschine 1.31): Instrumente/Klang · Melodie · Struktur/Aufbau – je Daumen hoch/runter. Gespeichert mit
   Stil, Lead-Art, Motiv/Zitat, Liedform, Mastering-Profil und Saat; der Würfel meidet, was in einem Stil mehrfach schlecht war. */
const TRACK_TEILE = [["klang", "Instrumente / Klang"], ["melodie", "Melodie"], ["struktur", "Struktur / Aufbau"]];
function trackUrteil(teil) { const u = T.trackUrteil; return u && u.marke === T.p.name + "|" + T.p.saat ? (u.urteile[teil] | 0) : 0; }
function wuerfelEinfluss() { return T.e.wuerfel_bewertungen !== false; }
/* Melodie-Bögen und zweite Stimme (wie Tekk-Maschine 1.44): Kurz = die 4-Takt-Phrase wie bisher · Bögen = 8/16 Takte.
   Gilt für diesen Track (im Projekt gespeichert) und für neue Würfe; die Ton-Maschine wechselt am Phrasenende. */
const ZWEIT_NAMEN = { aus: "aus", drop: "im Drop", immer: "durchgehend" };
function spielmethode() { return T.p && T.p.spielmethode === "bogen" ? "bogen" : "kurz"; }
function zweitstimme() { return T.p && ZWEIT_NAMEN[T.p.zweitstimme] ? T.p.zweitstimme : "aus"; }
function spielmethodeText() {
  const b = T.p.bogen;
  if (spielmethode() !== "bogen") return "Kurz (4 Takte)";
  if (!b || !b.form) return "Bögen";
  /* ab Kern 1.64: der Schnitt des Bogens – wie viele Takte jede Phrase bekommt (4+4 gerade, 5+3 hinkender Vordersatz …) */
  const sch = (b.schnitt && b.schnitt.length) ? b.schnitt.join("+") : "";
  const wie = b.schnitt_text || "";
  return `Bögen · ${b.form} (${b.takte_haupt || b.takte || 8} Takte${sch && wie ? `, ${sch}: ${wie}` : ""})`;
}
function zweitText() { const z = T.p.zweit; return ZWEIT_NAMEN[zweitstimme()] + (zweitstimme() !== "aus" && z && z.art ? " · " + z.art : ""); }
/* Ihr eigener Klang (ab Tekk-Maschine 1.54): ein zweites Instrument aus dem Klangvorrat statt des geliehenen der Melodie */
function zweitKlangText() {
  const z = T.p && T.p.zweit, k = (z && z.klang) || "";
  if (!z) return "–";
  if (!k) return "wie die Melodie";
  const g = py("geschmack_stand");
  return k.split("/").pop() + (g && g.gut && g.gut[k] ? "  + gut" : "");
}
function zweitKlangHTML() {
  if (zweitstimme() === "aus") return "";
  return `<div class="reihe spielweise" style="margin-top:6px"><span class="leise">Ihr Klang:</span>` +
    `<button class="chip klein gruen" data-a="zweitKlang" data-v="1">gut</button>` +
    `<button class="chip klein rot" data-a="zweitKlang" data-v="0">raus</button>` +
    `</div><div class="leise" id="zweit-klang-text">${esc(zweitKlangText())}</div>`;
}
function spielweiseHTML() {
  return `<div class="reihe spielweise" style="margin-top:8px"><span class="leise">Melodie:</span>` +
    [["kurz", "Kurz (4 Takte)"], ["bogen", "Bögen"]].map(([v, n]) => `<button class="chip${spielmethode() === v ? " an" : ""}" style="min-height:44px" data-a="spielweise" data-k="methode" data-v="${v}">${n}</button>`).join("") +
    `</div><div class="leise" id="bogen-text">${esc(spielmethodeText())}</div>
    <div class="reihe spielweise" style="margin-top:6px"><span class="leise">Zweite Stimme:</span>` +
    Object.entries(ZWEIT_NAMEN).map(([v, n]) => `<button class="chip${zweitstimme() === v ? " an" : ""}" style="min-height:44px" data-a="spielweise" data-k="zweit" data-v="${v}">${n}</button>`).join("") +
    `</div><div class="leise" id="zweit-text">${esc(zweitText())}</div>` + zweitKlangHTML() + extraHTML() + gussHTML() + effekteHTML();
}
/* Aus einem Guss (ab Tekk-Maschine 1.104): der Signatur-Moment vor dem Drop, der B-Teil und – bei „Mehr davon“ – woher der Track kommt */
function gussHTML() {
  let z = [];
  try { z = py("komposition_zeilen", T.p) || []; } catch (e) { /* Würfel noch nicht da */ }
  let v = [];
  try { v = py("verlauf_zeilen", T.p) || []; } catch (e) { /* älterer Würfel */ }
  const vh = v.length ? klapp("w:verlauf", "Melodie-Verlauf", () => `<div class="leise" id="verlauf-text" style="line-height:1.5">${v.map(([t, w]) => `<b>${esc(t)}:</b> ${esc(w)}`).join("<br>")}</div>`, `${T.p.verlauf.boegen.length + 1} Bögen`) : "";
  return vh + (z.length ? `<div class="leise" id="guss-text" style="margin-top:8px">${z.map(([t, w]) => `<b>${esc(t)}:</b> ${esc(w)}`).join("<br>")}</div>` : "");
}
/* Mitgewürfelte Effekte (ab Tekk-Maschine 1.102): wie oft sie spielen und was in diesem Track geplant ist */
function effekteHTML() {
  const st = T.e.effekte || "normal";
  let z = [];
  try { z = py("effekte_zeilen", T.p, st) || []; } catch (e) { /* Würfel noch nicht da */ }
  return `<div class="reihe spielweise" style="margin-top:10px"><span class="leise">Effekte:</span>` +
    ["aus", "selten", "normal", "oft"].map((v) => `<button class="chip${st === v ? " an" : ""}" style="min-height:44px" data-a="regieEinst" data-k="effekte" data-v="${v}">${v}</button>`).join("") + `</div>` +
    (st !== "aus" && z.length ? `<div class="leise" id="effekte-text">${z.map(([t, w]) => `<b>${esc(t)}:</b> ${esc(w)}`).join("<br>")}</div>` : "");
}
/* Extra-Spuren (ab Tekk-Maschine 1.101): vier weitere Instrumente, die sich im Lied abwechseln */
const EXTRA_NAMEN = { aus: "aus", wenig: "wenig", voll: "wechselnd" };
const EXTRA_WEGE = { gross: "Hook, halb so schnell", umkehr: "Hook gespiegelt", echo: "Antwort auf den Hook", gegen: "Gegenmelodie", lied: "eigenes Thema" };
const EXTRA_ROLLEN = { melodie: "Zweite Melodie", figur: "Begleitfigur", halte: "Halteton", perc: "Percussion", akzent: "Akzent" };
function extraStufe() { return T.p && EXTRA_NAMEN[T.p.extras] ? T.p.extras : "aus"; }
function extraHTML() {
  const st = extraStufe(), db = T.p.extra_db | 0, sp = (st !== "aus" && T.p.extra && T.p.extra.spuren) || [];
  return `<div class="reihe spielweise" style="margin-top:6px"><span class="leise">Extra-Spuren:</span>` +
    Object.entries(EXTRA_NAMEN).map(([v, n]) => `<button class="chip${st === v ? " an" : ""}" style="min-height:44px" data-a="spielweise" data-k="extras" data-v="${v}">${n}</button>`).join("") + `</div>` +
    (sp.length ? `<div class="leise" id="extra-text">Weitere Instrumente, die sich im Lied abwechseln. Antippen = an ⇄ aus.</div>` +
      sp.map((x, i) => `<div class="reihe spielweise" style="margin-top:4px"><button class="chip${x.an === 0 ? "" : " an"}" style="min-height:44px;flex:1;text-align:left" data-a="extraSpur" data-i="${i}" data-v="an">` +
        `${esc(EXTRA_ROLLEN[x.rolle] || x.rolle)} · ${esc(String(x.klang || "").split("/").pop())}${EXTRA_WEGE[x.weg] ? `<br><span class="leise">${EXTRA_WEGE[x.weg]}</span>` : ""}</button>` +
        `<button class="chip klein rot" style="min-height:44px" data-a="extraSpur" data-i="${i}" data-v="raus">raus</button></div>`).join("") +
      `<div class="reihe spielweise" style="margin-top:4px"><span class="leise">Lautstärke:</span><button class="chip klein" style="min-height:44px;min-width:44px" data-a="spielweise" data-k="extra_db" data-v="${Math.max(-9, db - 1)}">−</button>` +
      `<button class="chip klein" style="min-height:44px" id="extra-db" data-a="spielweise" data-k="extra_db" data-v="0">${db ? (db > 0 ? "+" : "") + db + " dB" : "wie gemischt"}</button>` +
      `<button class="chip klein" style="min-height:44px;min-width:44px" data-a="spielweise" data-k="extra_db" data-v="${Math.min(6, db + 1)}">+</button></div>` : "");
}
/* Die Charaktere des Würfels (ab Kern 1.59, charakter.py) – ihr Name steht in der Wurfkarte, damit man weiß, was dieser
   Wurf anders macht. Der Text steht hier noch einmal, damit die Karte ohne einen Ruf in den Würfel auskommt. */
const CHARAKTER_TEXT = {
  "Sog": "kreist um wenige Töne und zieht nach unten",
  "Katakombe": "sparsam, finster, viel Platz zwischen den Schlägen",
  "Maschinenraum": "dicht und hypnotisch, alles greift ineinander",
  "Gewitter": "dicht, dunkel und außer sich",
  "Fieber": "schnell, hell und ohne Ruhe",
  "Erzähler": "entwickelt eine Linie von vorn bis hinten",
  "Schimmer": "hell, weich, fast schwebend",
  "Weite": "wenige Töne, viel Raum, langer Atem",
  "Karussell": "dreht sich, hüpft und wechselt ständig die Farbe",
  "Predigt": "dunkel und erzählend, eine Stimme führt",
  "Werkbank": "roh zusammengeschraubt, wiederholt sich gern",
  "Glut": "dunkel und warm, glimmt vor sich hin",
  "Flirren": "hell, dicht und nervös",
  "Scherbe": "scharfkantig, löchrig, unberechenbar",
};
/* Die Groove-Handschrift je Charakter (ab Kern 1.64, charakter.GROOVE): wie dieser Wurf im Takt liegt. Auch hier steht der
   Text noch einmal, damit die Wurfkarte ohne einen Ruf in den Würfel auskommt. */
const GROOVE_TEXT = {
  "Sog": "hinter dem Schlag", "Katakombe": "schleppend", "Maschinenraum": "gerade",
  "Gewitter": "drängend, ungleich", "Fieber": "weit vorn", "Erzähler": "gerade",
  "Schimmer": "hinter dem Schlag, wippend", "Weite": "schleppend", "Karussell": "gerade, wippend",
  "Predigt": "schleppend", "Werkbank": "hinter dem Schlag, ungleich", "Glut": "schleppend, wippend",
  "Flirren": "drängend", "Scherbe": "drängend, wippend, ungleich",
};
const UEBERRASCHUNG_NAMEN = { aus: "aus", selten: "selten", oefter: "öfter" };
function ueberraschungen() { return UEBERRASCHUNG_NAMEN[T.e.ueberraschungen] ? T.e.ueberraschungen : "selten"; }
function wurfkarte() {
  const p = T.p, u = T.uebZuletzt, ausr = p.ausreisser || [];
  const kurz = (sp) => sp.p.typ >= 0.5 ? "Synth: " + synthKennung(sp).slice(6 + synthRolle(sp).length + 1).split(" ").join(" · ") : (sp.eigen ? sp.eigen.split("/").pop() : (T.klaenge.werk[sp.p.sample | 0] || "Werk"));
  const g = py("geschmack_stand");
  const daumen = (t) => {                          // ab 1.54: jeder Klang ist hier bewertbar – auch die Synth-Klänge
    const k = klangKennung(t);
    if (!k) return "";
    return `<button class="chip klein gruen${g.gut[k] ? " an" : ""}" data-a="daumen" data-v="1" data-t="${t}" aria-label="${esc(p.spuren[t].name)}: gut">gut</button><button class="chip klein rot" data-a="daumen" data-v="0" data-t="${t}" aria-label="${esc(p.spuren[t].name)}: raus">raus</button>`;
  };
  let h = `<div class="blatt-kopf"><b>${esc(p.name || "")}${p.hiphop_art ? " · " + esc(p.hiphop_art) : ""}</b><button data-a="blattZu">Fertig</button></div>
    <div class="leise" style="line-height:1.6">${Math.round(p.g.bpm)} BPM · ${esc(tonartText())}<br>Art ${esc(p.art || "")} · Bauart ${esc(p.bau || "Grundform")} · Liedform ${esc(p.form || "–")}${p.melodie && p.melodie.art ? `<br>Hook: ${esc(p.melodie.art)} · „${esc(p.melodie.motiv || "")}“${p.melodie.punkte ? " · eingängig " + Math.round(100 * p.melodie.punkte) + " %" : ""}` : ""}${p.charakter ? `<br>Charakter: <b>${esc(p.charakter)}</b>${CHARAKTER_TEXT[p.charakter] ? " – " + esc(CHARAKTER_TEXT[p.charakter]) : ""}${GROOVE_TEXT[p.charakter] ? `<br>Groove: ${esc(GROOVE_TEXT[p.charakter])}` : ""}` : ""}</div>
    ${p.ueberraschung ? `<div class="leise" style="line-height:1.5;color:#f2a33a">Überraschung: <b>${esc(p.ueberraschung)}</b>${p.ueberraschung_text ? " – " + esc(p.ueberraschung_text) : ""}</div>` : ""}
    ` + ((p.synth_hinweis || []).length ? `<div class="leise synth-hinweis" style="line-height:1.5;color:#f2a33a">${p.synth_hinweis.slice(0, 3).map(esc).join("<br>")}</div>` : "") + spielweiseHTML() + `
    <div class="karte-klaenge bewertbar">` + p.spuren.map((sp, t) => `<div${ausr.includes(sp.name) ? ' class="ausreisser"' : ""}><span>${ausr.includes(sp.name) ? "✦ " : ""}${esc(sp.name)}</span><b>${esc(kurz(sp))}</b><i>${daumen(t)}</i></div>`).join("") + `</div>
    <div class="leise" style="margin-top:4px">„raus“ = kommt nie wieder, die Spur bekommt sofort einen anderen · ☰ → „Verbannte Klänge wieder zulassen“</div>
    <div class="reihe" style="margin-top:10px"><span class="leise">Wurf:</span>
    <button class="chip gruen${wurfUrteil() === true ? " an" : ""}" data-a="wurfUrteil" data-v="1">+ passt</button>
    <button class="chip" style="color:var(--gold2,#ffd98a)" data-a="mehrDavon">★ mehr davon</button>
    <button class="chip rot${wurfUrteil() === false ? " an" : ""}" data-a="wurfUrteil" data-v="0">– nein, neu würfeln</button></div>`;
  h += `<div class="leise" style="margin-top:12px">Track bewerten – ein Tipp je Zeile (nochmal antippen = offen):</div>` +
    TRACK_TEILE.map(([teil, name]) => `<div class="reihe trackurteil" style="margin-top:6px"><span style="flex:1">${name}</span>
      <button class="chip gruen${trackUrteil(teil) === 1 ? " an" : ""}" data-a="trackUrteil" data-t="${teil}" data-v="1" aria-label="${name}: gut">+ gut</button>
      <button class="chip rot${trackUrteil(teil) === -1 ? " an" : ""}" data-a="trackUrteil" data-t="${teil}" data-v="-1" aria-label="${name}: schlecht">− schlecht</button></div>`).join("");
  if (u && u.nach_name === p.name) {
    h += `<div class="reihe" style="margin-top:8px"><span class="leise">Übergang hierher: ${esc(u.name || u.art)}${u.von ? " (aus " + esc(u.von) + ")" : ""}</span>
      <button class="chip gruen${u.bewertet === true ? " an" : ""}" data-a="uebUrteil" data-v="1">+ war gut</button>
      <button class="chip rot${u.bewertet === false ? " an" : ""}" data-a="uebUrteil" data-v="0">– nicht gut</button></div>`;
  }
  blatt(h, "wurfkarte");
}
/* ---- Start-Seite: oben groß, was läuft und was als Nächstes kommt; in der Mitte EIN Hauptknopf (würfeln);
   darunter vier Wege zu den anderen Seiten. Leere Zustände sagen selbst, was zu tun ist. ---- */
const SEITEN_NAMEN = { start: "Start", raster: "Raster", klang: "Klang", mischer: "Mischer", live: "Spielen" };
function startStand() {
  const p = T.p, lauf = T.spielt && T.lauf >= 0 ? T.lauf : p.akt, k = p.kette || [], n = p.kette_n || [];
  const name = (i) => ((p.titel || [])[i] || I().muster_namen[i]);
  let naechst = "";
  if (T.e.lied && k.length && !T.ketteHaelt) {
    const kp = T.z ? T.z[41] | 0 : -1;
    if (kp >= 0 && kp + 1 < k.length) naechst = name(k[kp + 1]);
  }
  if (T.e.lied && k.length && T.ketteHaelt) naechst = "bleibt hier (Kette hält)";
  const wartet = T.z ? T.z[3] | 0 : -1;
  if (wartet >= 0) naechst = name(wartet);
  return { lauf, teil: `${I().muster_namen[lauf]} „${name(lauf)}“`, naechst };
}
function startHTML() {
  const p = T.p, st = startStand();
  const leer = !p.muster.some((m) => !musterLeer(m));
  return `<div class="start-seite">
    <div class="start-kopf"><div class="leise klein-gross">${T.spielt ? "LÄUFT GERADE" : "BEREIT"}</div>
      <div class="start-name">${esc(p.datei || p.name || "Neuer Track")}</div>
      <div class="leise">${esc(T.e.stil || "")} · ${esc(tonartText())} · ${Math.round(p.g.bpm)} BPM · Teil ${esc(st.teil)}</div>
      <div class="start-balken"><i id="start-teil"></i></div>
      <div class="leise" id="start-naechst">${st.naechst ? "als Nächstes: " + esc(st.naechst) : (T.spielt ? "" : "▶ oben links startet die Musik")}</div>
      ${leer ? "" : `<div class="reihe" style="justify-content:center;margin-top:8px">${ketteKnopfHTML()}</div>`}</div>
    <button class="start-haupt" data-a="wuerfeln"><svg viewBox="0 0 24 24" width="30" height="30" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="4" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="8" cy="8" r="1.6" fill="currentColor"/><circle cx="12" cy="12" r="1.6" fill="currentColor"/><circle cx="16" cy="16" r="1.6" fill="currentColor"/></svg>
      ${leer ? "Ersten Track würfeln" : "Neuen Track würfeln"}</button>
    <div class="leise" style="text-align:center;margin:6px 0 12px">${leer ? "Noch nichts da – der Würfel baut dir einen ganzen Track im Stil oben rechts." :
      "Gefällt er dir? Dann tippe einen Teil an oder spiele Pads. ↶ holt den vorigen Wurf zurück."}</div>
    <div class="start-wege">
      <button data-a="ansicht" data-v="live"><b>Spielen</b><small>Teile, Pads, Flächen</small></button>
      <button data-a="wurfBlatt"><b>Stil &amp; Tempo</b><small>${esc(T.e.stil || "")} · ${esc(wurfBpmText())}</small></button>
      <button data-a="ansicht" data-v="klang"><b>Klang</b><small>Spuren und Regler</small></button>
      <button data-a="menue"><b>Gespeichert</b><small>${projektListe().length} Tracks · Menü</small></button>
    </div></div>`;
}
function startTakt(z) {
  const b = $("#start-teil");
  if (!b) return;
  const len = Math.max(16, (M() || {}).len || 16);
  b.style.width = (T.spielt ? Math.min(100, ((T.pos | 0) % len) / len * 100) : 0).toFixed(1) + "%";
  const st = startStand(), n = $("#start-naechst");
  if (n && st.naechst && n.dataset.v !== st.naechst) { n.dataset.v = st.naechst; n.textContent = "als Nächstes: " + st.naechst; }
}
/* ---------------------------------------------------------------- Radio (ab 1.72)
   Dieselbe Funktion wie am Zynthian, nur mit dem Finger: oben der laufende Wurf, darunter die Uhr und was als Nächstes
   kommt, dann die fünf Knöpfe zum Bedienen und die Einstellungen. */
function radioHTML() {
  const p = T.p, R = Radio, laeuft = R.an(), z = R.Z;
  const r = R.rest(), voll = Math.max(1, R.minuten() * 60);
  let h = `<div class="karte"><div class="reihe">
    <button class="chip gross ${laeuft ? "gruen an" : ""}" style="flex:1" data-a="radio">${laeuft ? "■ Radio aus" : "▶ Radio an"}</button>
    <button class="chip gross platz" data-a="radioSenderBlatt">Sender: ${esc(R.sender()[1])}</button></div></div>
  <div class="karte" style="margin-top:8px"><b style="color:var(--gold2);font-size:19px">${esc(p.name || "Track")}</b>
    <div class="r-zeile" style="margin-top:6px"><span class="leise">Stil</span><span>${esc(p.stil || "")} · ${esc(p.art || "")}</span></div>
    <div class="r-zeile"><span class="leise">Charakter</span><span>${esc(p.charakter || "–")}</span></div>
    <div class="r-zeile"><span class="leise">Liedform</span><span>${esc(p.form || "–")}</span></div>
    <div class="r-zeile"><span class="leise">Tonart · Tempo</span><span>${esc(tonartText())} · ${Math.round(p.g.bpm)} BPM</span></div></div>
  <div class="karte" style="margin-top:8px"><div class="r-zeile"><span class="leise">nächster Wurf in</span>
      <b id="radio-rest" style="font-size:24px;color:${laeuft ? "var(--glut)" : "var(--leise)"}">${esc(R.restText())}</b></div>
    <div class="start-balken r-balken" style="margin:6px 0"><i id="radio-balken" style="width:${laeuft && r != null ? (Math.max(0, Math.min(1, 1 - r / voll)) * 100).toFixed(1) : 0}%"></i></div>
    <div class="leise">danach</div><div id="radio-naechst">${esc(R.naechsterText())}</div>
    <div class="leise" style="margin-top:6px">${esc(Radio.WANN_TEXT[R.wann()])}</div></div>
  <div class="reihe" style="margin-top:8px">
    <button class="chip gruen platz" data-a="radioGut">+ gut</button>
    <button class="chip rot platz" data-a="radioRaus">− raus</button>
    <button class="chip platz" style="color:var(--orange)" data-a="radioWeiter">▶▶ nächster</button></div>
  <div class="reihe" style="margin-top:6px">
    <button class="chip platz${z.fest ? " an" : ""}" data-a="radioFest">${z.fest ? "▶ freigeben" : "‖ festhalten"}</button>
    <button class="chip platz" data-a="radioBehalten">♥ behalten</button></div>`;
  h += klapp("r:ein", "Einstellungen", () => `<div class="leise">Wechsel alle</div><div class="reihe">` +
    Radio.MINUTEN.map((m) => `<button class="chip klein${R.minuten() === m ? " an" : ""}" data-a="radioMin" data-v="${m}">${m} min</button>`).join("") + `</div>
    <div class="leise" style="margin-top:8px">Gewechselt wird</div><div class="reihe">` +
    Radio.WANN.map((w) => `<button class="chip klein${R.wann() === w ? " an" : ""}" data-a="radioWann" data-v="${w}">${esc(Radio.WANN_TEXT[w])}</button>`).join("") + `</div>
    <div class="reihe" style="margin-top:8px">
      <button class="chip gruen${R.tonartHalten() ? " an" : ""}" data-a="radioTonart">${R.tonartHalten() ? "Tonart hält" : "Tonart wandert"}</button>
      <button class="chip gruen${R.tempoArt() === "halten" ? " an" : ""}" data-a="radioTempo">${R.tempoArt() === "halten" ? "Tempo hält" : "Tempo frei"}</button>
      <button class="chip gruen${R.nurGut() ? " an" : ""}" data-a="radioNurGut">${R.nurGut() ? "nur was gefällt" : "alles spielen"}</button></div>
    <div class="leise" style="margin-top:6px">Tonart halten: Grundton und Leiter bleiben über alle Würfe gleich – dann kannst du eine Stunde Handpan dazu spielen.</div>`,
    `${R.minuten()} min · ${Radio.WANN_TEXT[R.wann()]}`);
  return `<div class="start-seite">${h}</div>`;
}
function radioTakt() {
  const R = Radio, b = $("#radio-rest");
  if (!b) return;
  const t = R.restText();
  if (b.textContent !== t) b.textContent = t;
  const r = R.rest(), voll = Math.max(1, R.minuten() * 60), bal = $("#radio-balken");
  if (bal) bal.style.width = (R.an() && r != null ? (Math.max(0, Math.min(1, 1 - r / voll)) * 100).toFixed(1) : 0) + "%";
  const n = $("#radio-naechst"), nt = R.naechsterText();
  if (n && n.textContent !== nt) n.textContent = nt;
}
window.radioNeu = function () { if (T.ansicht === "radio" && !T.blatt) zeichnen(); else if (T.blatt === "radioSender") blattNeu(); };
function radioSenderBlatt() {
  const R = Radio, jetzt = T.e.radio_sender || "alles";
  T.radioWahl = T.radioWahl || new Set(R.sender()[2]);
  let h = `<div class="blatt-kopf"><b>Radio · Sender</b><button data-a="blattZu">Fertig</button></div><div class="liste">` +
    R.liste().map(([k, name, stile]) => `<div class="zeile2"><button data-a="radioSender" data-v="${esc(k)}" style="${k === jetzt ? "color:var(--gruen)" : ""}">${k === jetzt ? "● " : ""}${esc(name)}<span class="leise"> ${esc(stile.length ? stile.join(", ") : "alle Stile")}</span></button>` +
      (k.startsWith("eigen:") ? `<button data-a="radioSenderWeg" data-v="${esc(k)}" aria-label="Sender entfernen">✕</button>` : "") + `</div>`).join("") + `</div>
    <h3>Eigener Sender</h3><div class="leise">Stile ankreuzen – den Namen vergibt die App.</div><div class="reihe">` +
    (T.info.stile || []).map((st) => `<button class="chip klein${T.radioWahl.has(st) ? " an" : ""}" data-a="radioStil" data-v="${esc(st)}">${esc(st)}</button>`).join("") + `</div>
    <button class="gross" style="width:100%;margin-top:10px;color:var(--gruen)" data-a="radioSenderNeu">＋ Sender aus dieser Auswahl anlegen (${T.radioWahl.size} Stile)</button>`;
  blatt(h, "radioSender");
}
function liveHTML() {
  /* Eine Seite zum Spielen: Muster wechseln, Filterfeld, Flächen und die vier Summen-Regler zugleich im Griff –
     ohne zu blättern. Darunter, zugeklappt, alles Seltenere von beiden früheren Seiten. */
  /* Bühne (wie am Zynthian): neben den Mustern die acht Pads und die vier wichtigsten Flächen – oder, umgeschaltet, das Filterfeld
     mit allen acht Flächen. */
  const pads = T.e.live_pads !== false;
  const flaechen = FLAECHEN.map(([k, n, f]) => `<button class="${T.live[k] ? "an" : ""}" style="--k:${f}" data-h="${k}">${n}</button>`).join("");
  let h = zeitleisteHTML() + `<div class="live"><div class="live-muster">${plaetzeHTML()}</div><div class="live-spiel${pads ? " mitpads" : ""}">` + (pads ? padsHTML() :
    `<div class="xy" id="xy"><span style="left:8px;bottom:6px">◀ Tiefpass</span><span style="right:8px;bottom:6px">Hochpass ▶</span>
    <span style="left:50%;top:6px;transform:translateX(-50%)">▲ ${XY_ZIELE.find((x) => x[0] === T.e.xy)[1]}</span><i></i></div>`) +
    `<div class="flaechen" style="margin-top:6px">${flaechen}</div></div></div>`;
  h += `<div class="zweispaltig" style="margin-top:6px">${rg("g:vol")}${rg("g:dly_fb")}${rg("g:rev_mix")}${rg("g:drive")}</div>`;
  h += klapp("l:feld", "Pads, Flächen, Filterfeld, Stotter", () => `<div class="reihe"><span class="leise">Pad-Bank:</span><button class="chip klein an" data-a="padBankBlatt">${esc(padBank())} ▾ wählen</button>` +
    `</div>` + [["pad_laut", "Pad-Pegel", [0.5, 0.7, 1, 1.4, 2, 2.8]], ["pad_echo", "Pad-Echo", [0, 0.15, 0.3, 0.5, 0.75, 1]], ["pad_hall", "Pad-Hall", [0, 0.15, 0.3, 0.5, 0.75, 1]]].map(([k, n, st]) =>
      `<div class="reihe" style="margin-top:6px"><span class="leise">${n}:</span>` + st.map((v) => `<button class="chip klein${Math.abs(padWert(k) - v) < 0.03 ? " an" : ""}" data-a="padWertWahl" data-k="${k}" data-v="${v}">${Math.round(v * 100)} %</button>`).join("") + `</div>`).join("") + `
    <div class="reihe" style="margin-top:6px"><span class="leise">Stimm-Effekt:</span>` + STIMM_FX.slice(1).map(([n], i) => `<button class="chip klein${stimmFxWahlNr() === i + 1 ? " an" : ""}" data-a="stimmFxWahl" data-v="${i + 1}">${n}</button>`).join("") +
      `<button class="chip klein gruen${T.e.stimm_fx_an ? " an" : ""}" data-a="stimmFxAn">${T.e.stimm_fx_an ? "an" : "aus"}</button></div>
    <div class="reihe" style="margin-top:6px"><span class="leise">Stärke:</span>` + [0.1, 0.3, 0.5, 0.7, 0.9, 1].map((v) => `<button class="chip klein${Math.abs(stimmFxSt() - v) < 0.03 ? " an" : ""}" data-a="stimmFxStWahl" data-v="${v}">${Math.round(v * 100)} %</button>`).join("") + `</div>
    <div class="reihe" style="margin-top:6px"><button class="chip klein${T.e.pad_stimmen !== false ? " an" : ""}" data-a="padStimmen">${T.e.pad_stimmen !== false ? "Pads folgen der Tonart" : "Pads: nicht gestimmt"}</button></div>
    <div class="leise" style="margin:6px 0">Ein Pad feuert seinen Klang auf die nächste Achtel – Ansagen, Sätze, Weisheiten, Hupen, Effekte. Die Bank schaltest du mit ◂ ▸ direkt über den Pads. Pad-Echo und Pad-Hall: wie viel von jedem Pad ins Echo und in den Hall geht. Gestimmte Pads klingen in der Tonart des Tracks. Stimm-Effekte wirken nur auf die Pads: Radio, Rückwärts, Tief (Dämon), Hoch (Kind), Stotter im Takt, Einfrieren (ein Ton bleibt stehen, bis du ein anderes Pad drückst oder ■), Chor in der Tonart, Wortsalat. „FX“ über den Pads antippen = Effekt an oder aus; halten = Effekt und Stärke wählen. Der Effekt wirkt sofort – auch auf einen Satz, der gerade läuft.</div><div class="reihe"><button class="chip klein${T.e.halten ? " an" : ""}" data-a="halten">${T.e.halten ? "Flächen rasten ein" : "Flächen: nur solange gedrückt"}</button></div>
    <div class="reihe" style="margin-top:6px"><span class="leise">Feld nach oben:</span>` +
    XY_ZIELE.map(([k, n]) => `<button class="chip klein${T.e.xy === k ? " an" : ""}" data-a="xyZiel" data-v="${k}">${n}</button>`).join("") + `</div>
    <div class="reihe" style="margin-top:6px"><span class="leise">Stotter:</span>` +
    I().stotter.map(([, n], i) => `<button class="chip klein${(T.e.stotter | 0) === i ? " an" : ""}" data-a="stotter" data-v="${i}">${n}</button>`).join("") + `</div>`,
    padBank() + " · " + (T.e.halten ? "rastet ein · " : "") + XY_ZIELE.find((x) => x[0] === T.e.xy)[1] + " · " + I().stotter[(T.e.stotter | 0) % I().stotter.length][1]);
  h += klapp("l:summe", "Filter, Swing, Pumpen", () => `<div class="zweispaltig">${rg("g:filter")}${rg("g:fres")}${rg("g:swing")}${rg("g:sc_time")}</div>`);
  h += klapp("l:raum", "Delay und Hall", () => `<div class="zweispaltig">${rg("g:dly_time")}${rg("g:dly_mix")}${rg("g:rev_size")}${rg("g:rev_damp")}</div>
    <div class="reihe" style="margin-top:6px"><span class="leise">Echo-Wurf Stärke:</span>` + [0.25, 0.4, 0.55, 0.7, 0.85, 1].map((v) => `<button class="chip klein${Math.abs(wurfSt() - v) < 0.05 ? " an" : ""}" data-a="wurfStaerke" data-v="${v}">${Math.round(v * 100)} %</button>`).join("") + `</div>`);
  h += klapp("l:psy", "Psy-Effekt", () => `<div class="zweispaltig">${rg("g:fx2_art")}${rg("g:fx2_rate")}${rg("g:fx2_tiefe")}${rg("g:fx2_mix")}</div>`, globText("fx2_art", T.p.g.fx2_art));
  h += klapp("l:ton", "Tonhöhe", () => rg("g:transpose"), globText("transpose", T.p.g.transpose));
  return h + musterKlappHTML();
}
function liveSetzen(name, an) {
  if (!!T.live[name] === an) return;
  T.live[name] = an;
  const masken = I().masken;
  if (name === "stutter") ton({ c: "g", k: "stutter", v: an ? I().stotter[(T.e.stotter | 0) % I().stotter.length][0] : 0 });
  else if (name in masken) {
    let maske = 0;
    for (const k in masken) if (T.live[k]) maske |= masken[k];
    ton({ c: "g", k: "breakmask", v: maske });
  } else if (name === "echo") {                    // alles außer Kick und Bass fliegt ins Echo, das Echo trägt lange nach
    for (const t of [1, 2, 3, 5, 6, 7]) { const eigen = +T.p.spuren[t].p.dly || 0; ton({ c: "p", t, k: T.PI.dly, v: an ? Math.min(1, eigen + 0.65 * wurfSt()) : eigen }); }
    const fb = +T.p.g.dly_fb;
    ton({ c: "g", k: "dly_fb", v: an ? Math.max(fb, fb + (0.86 - fb) * wurfSt()) : fb });
  } else if (name === "sprung") {                  // jeden Takt eine andere Variation
    const wahl = [];
    T.p.muster.forEach((m, i) => { if (!musterLeer(m)) wahl.push(i); });
    ton({ c: "sprung", an, von: T.p.akt, wahl });
    T.folgePause = Date.now() + (an ? 1e12 : 400);
  } else ton({ c: "g", k: name, v: an ? 1 : 0 });
  const el = $(`[data-h="${name}"]`);
  if (el) el.classList.toggle("an", an);
}
function liveAus() { for (const k in T.live) if (T.live[k]) liveSetzen(k, false); }
/* Filter-Feld → Wert für den Master-Filter. Die Ton-Maschine rechnet exponentiell (30 Hz · 2^(9,5·x)): nahe der Mitte liegt der Tiefpass
   über 9 kHz und der Hochpass unter 200 Hz – auf dem Handy-Lautsprecher hört man in beiden Bereichen nichts, der Filter „greift nicht“.
   Darum beginnt das Feld gleich neben der Mitte dort, wo es hörbar wird (Tiefpass rund 5 kHz, Hochpass rund 200 Hz),
   und fährt von dort bis ganz zu (rund 160 Hz) bzw. ganz dünn (rund 5 kHz). */
function filterKurve(x) {
  if (Math.abs(x - 0.5) < 0.04) return 0.5;
  const d = Math.min(1, (Math.abs(x - 0.5) - 0.04) / 0.46);               // 0 gleich neben der Mitte … 1 am Rand
  if (x < 0.5) { const lpc = 0.82 - Math.pow(d, 0.85) * 0.57; return (lpc - 0.25) / 0.75 * 0.48; }
  const hpc = 0.28 + Math.pow(d, 0.9) * 0.52; return 0.52 + hpc / 0.8 * 0.48;
}
function xyZug(e, ende) {
  const el = $("#xy");
  if (!el) return;
  const r = el.getBoundingClientRect(), punkt = $("i", el), ziel = I().global_regler[T.e.xy];
  if (ende && !T.e.halten) {
    el.classList.remove("an");
    punkt.style.left = "50%"; punkt.style.top = "90%";
    ton({ c: "g", k: "filter", v: T.p.g.filter }); ton({ c: "g", k: T.e.xy, v: T.p.g[T.e.xy] });
    return;
  }
  if (ende) return;
  const x = grenze((e.clientX - r.left) / r.width, 0, 1), y = grenze(1 - (e.clientY - r.top) / r.height, 0, 1);
  const fx = filterKurve(x), vy = ziel.min + y * (ziel.max - ziel.min);
  el.classList.add("an");
  punkt.style.left = (x * 100).toFixed(1) + "%"; punkt.style.top = ((1 - y) * 100).toFixed(1) + "%";
  if (T.e.halten) { T.p.g.filter = fx; T.p.g[T.e.xy] = vy; geaendert(); }
  ton({ c: "g", k: "filter", v: fx }); ton({ c: "g", k: T.e.xy, v: vy });
}

// ------------------------------------------------------------------------------------------------ Blätter
function blatt(html, name, voll) {
  const b = $("#blatt");
  b.className = voll ? "voll" : "";
  b.innerHTML = html;
  $("#blatt-grund").hidden = false;
  T.blatt = name;
}
// Bank-Menü: oben die Überbegriffe (Tao, Griechen, Feminismus …), darunter die Bänke des gewählten – antippen = laden
function padKategorien() {
  if (!T.padKats) { try { T.padKats = py("pad_kategorien"); } catch (e) { return [["Alle", padBaenke()]]; } }
  const fav = favBaenke();
  return (fav.length ? [[FAVORITEN, fav]] : []).concat(padLieblinge().length ? [[LIEBLINGE, [LIEBLINGE]]] : [], T.padKats);
}
function padGruppe(b) { return String(b).replace(/\s+\d+$/, ""); }
function padBankBlatt() {
  const kats = padKategorien(), b = padBank();
  const hier = (kats.find(([, bs]) => bs.includes(b)) || kats[0])[0];
  const kat = T.padKat && kats.some(([k]) => k === T.padKat) ? T.padKat : hier;
  const baenke = (kats.find(([k]) => k === kat) || kats[0])[1];
  const gruppen = [];                                  // je Gruppe (Tao, Griechen, Carroll …) nur ein Feld
  for (const x of baenke) { const g = padGruppe(x); const f = gruppen.find(([n]) => n === g); if (f) f[1].push(x); else gruppen.push([g, [x]]); }
  const offen = T.padGruppe && gruppen.some(([g]) => g === T.padGruppe) ? T.padGruppe : (gruppen.length === 1 ? gruppen[0][0] : null);
  let h = `<div class="blatt-kopf"><b>Pad-Bank wählen</b><button data-a="blattZu">Fertig</button></div>
    <div class="reihe katreihe">` + kats.map(([k, bs]) => `<button class="chip${k === kat ? " an" : ""}${k === hier ? " hier" : ""}" data-a="padKatWahl" data-v="${esc(k)}">${esc(k)} <small>${bs.length}</small></button>`).join("") + `</div><div class="bankwahl">`;
  for (const [g, bs] of gruppen) {
    const drin = bs.includes(b);
    h += `<button class="chip${drin ? " an" : ""}${g === offen ? " offen" : ""}" data-a="${bs.length === 1 ? "padBankLaden" : "padGruppeWahl"}" data-v="${esc(bs.length === 1 ? bs[0] : g)}">${esc(g)}` +
      `${bs.length > 1 ? ` <small>${drin ? bs.indexOf(b) + 1 + "/" : ""}${bs.length} ${g === offen ? "▾" : "▸"}</small>` : ""}</button>`;
    if (g === offen && bs.length > 1) h += `<div class="nummern">` + bs.map((x, i) => `<button class="chip${x === b ? " an" : ""}" data-a="padBankLaden" data-v="${esc(x)}">${i + 1}</button>`).join("") + `</div>`;
  }
  blatt(h + `</div>`, "padbank");
}
function blattZu() {
  if (!T.blatt) return false;
  $("#blatt-grund").hidden = true;
  $("#blatt").innerHTML = "";
  T.blatt = null;
  if (T.schmutzig) { T.schmutzig = false; zeichnen(); }
  return true;
}
function wurfBlatt() {
  const p = T.p, fest = (p.fest || []).map((t) => p.spuren[t].name).join(", ");
  let h = `<div class="blatt-kopf"><b>Würfel</b><button data-a="blattZu">Fertig</button></div><div class="reihe">` +
    I().stile.map((s) => `<button class="chip${s === T.e.stil ? " an" : ""}" data-a="stil" data-v="${esc(s)}">${esc(s)}</button>`).join("") + `</div>
    <button class="gross" style="width:100%;margin:12px 0 6px;color:var(--orange);border-color:#7a4a10;background:#2c1c08" data-a="wuerfeln">Würfeln · ${esc(T.e.stil)}</button>
    <div class="reihe" style="margin-bottom:6px"><span class="leise">Dieser Wurf:</span>
    <button class="chip gruen${wurfUrteil() === true ? " an" : ""}" data-a="wurfUrteil" data-v="1">+ passt</button>
    <button class="chip" style="color:var(--gold2,#ffd98a)" data-a="mehrDavon">★ mehr davon</button>
    <button class="chip rot${wurfUrteil() === false ? " an" : ""}" data-a="wurfUrteil" data-v="0">– nein, neu würfeln</button></div>`;
  const wb = wurfBpm(), bpmFest = T.e.wurf_bpm_fest || Math.round(T.p.g.bpm);
  h += klapp("w:bpm", "Tempo-Ziel", () => `<div class="reihe">
    <button class="chip${wb === 0 ? " an" : ""}" data-a="wurfBpm" data-v="0">frei</button>
    <button class="chip${wb === -1 ? " an" : ""}" data-a="wurfBpm" data-v="-1">wie jetzt</button>
    <button class="chip${wb > 0 ? " an" : ""}" data-a="wurfBpm" data-v="${bpmFest}">${bpmFest} BPM</button></div>
    <div class="reihe eng" style="margin-top:6px"><button class="platz" data-a="wurfBpmSchritt" data-v="-5">−5</button><button class="platz" data-a="wurfBpmSchritt" data-v="-1">−1</button>
    <button class="platz" data-a="wurfBpmSchritt" data-v="1">+1</button><button class="platz" data-a="wurfBpmSchritt" data-v="5">+5</button></div>
    <div class="leise" style="margin-top:4px">Frei: jeder Stil würfelt sein eigenes Tempo. Mit Ziel kommt jeder Wurf in diesem Tempo – praktisch, wenn die Band ein Tempo hat.</div>`,
    wurfBpmText());
  h += klapp("w:art", "Art", () => `<div class="reihe">` + I().arten.map((s) => `<button class="chip${s === T.e.art ? " an" : ""}" data-a="art" data-v="${esc(s)}">${esc(s)}</button>`).join("") + `</div>
    <div class="leise" style="margin-top:6px">${esc(I().arten_text[T.e.art] || "")}</div>`, T.e.art);
  h += klapp("w:fest", "Spuren festhalten", () => `<div class="reihe">` +
    p.spuren.map((sp, t) => `<button class="chip klein${(p.fest || []).includes(t) ? " an" : ""}" style="border-bottom:3px solid ${FARBEN[t]}" data-a="fest" data-v="${t}">${esc(sp.name)}</button>`).join("") + `</div>
    <div class="leise" style="margin-top:4px">Diese Spuren bleiben beim Würfeln, wie sie sind.</div>`, fest || "keine");
  const weich = T.e.weich !== false;
  h += klapp("w:takt", "Wechsel bei laufender Musik", () => `<div class="reihe"><button class="chip gruen${T.e.im_takt ? " an" : ""}" data-a="imTakt">${T.e.im_takt ? "auf die nächste Eins" : "sofort umschalten"}</button>
    <button class="chip gruen${weich && T.e.im_takt ? " an" : ""}" data-a="weich">${weich ? "weicher Übergang" : "harter Schnitt"}</button></div>
    <div class="leise" style="margin-top:4px">Weich: wie am Zynthian – die App sucht einen passenden Übergang aus (Morphen, Staffel, Vorbote, Übergabe, Ton um Ton …) und wandert in ein paar Takten hinüber; nichts wird bei voller Lautstärke getauscht, das Tempo gleitet.</div>`,
    !T.e.im_takt ? "sofort" : (weich ? "weich, auf die nächste Eins" : "hart, auf die nächste Eins"));
  blatt(h, "wurf");
}
function tempoBlatt() {
  blatt(`<div class="blatt-kopf"><b>Tempo</b><button data-a="blattZu">Fertig</button></div>
    <div class="bpm" id="bpm-gross">${Math.round(T.p.g.bpm)}</div>
    <div class="reihe eng"><button class="platz" data-a="bpm" data-v="-5">−5</button><button class="platz" data-a="bpm" data-v="-1">−1</button><button class="platz" data-a="bpm" data-v="1">+1</button><button class="platz" data-a="bpm" data-v="5">+5</button></div>
    ${rg("g:bpm")}${rg("g:swing")}
    <button class="tipp" data-a="tippen" style="margin-top:6px">Tempo tippen</button>
    <div class="reihe" style="margin-top:8px"><button class="chip gruen${T.e.metronom ? " an" : ""}" data-a="metronom">Metronom</button></div>`, "tempo");
}
function menue() {
  const p = T.p, liste = projektListe(), korb = lager("tekk.papierkorb", []);
  let h = `<div class="blatt-kopf"><b>${esc(p.datei || p.name || "Track")}</b><button data-a="blattZu">Fertig</button></div>
    <div class="reihe"><button class="chip platz gross" data-a="speichern">Speichern</button><button class="chip platz gross" data-a="speichernNeu">Als neues speichern</button></div>`;
  if (liste.length) {
    h += `<h3>Gespeichert</h3><div class="liste">` + liste.map((x) => `<div class="zeile2"><button data-a="laden" data-v="${esc(x.name)}">${esc(x.name)}</button><button data-a="loeschen" data-v="${esc(x.name)}" aria-label="Löschen">✕</button></div>`).join("") + `</div>`;
  }
  if (korb.length) h += `<div class="liste"><button data-a="zurueckholen" class="leise">Gelöschtes zurückholen (${korb.length})</button></div>`;
  h += updateHTML();
  h += `<div class="liste"><button data-a="padAusgeblendet" class="leise">Ausgeblendete Pads wieder zeigen (${padWeg().length}) · Pad 2 s halten = bewerten</button>
    <button data-a="verbannt" class="leise">Verbannte Klänge wieder zulassen (${(lager("tekk.geschmack", {}).raus || []).length}) · Samples und Synth-Klänge</button></div>`;
  h += `<div class="reihe" style="margin-top:8px"><button class="chip gruen${wuerfelEinfluss() ? " an" : ""}" data-a="wuerfelEinfluss">Bewertungen beeinflussen den Würfel</button></div>`;
  // (Der Titel bleibt kurz: .klapp-kopf span steht auf flex:none – ein langer Titel macht das ganze Blatt breiter,
  //  und tests/bann_test.js prüft „das Blatt ragt nicht seitlich hinaus“.)
  h += klapp("menue:vielfalt", "Vielfalt und Überraschungen", () =>
    `<div class="leise" style="line-height:1.5">Jeder Wurf bekommt einen <b>Charakter</b> (Sog, Katakombe, Maschinenraum, Gewitter, Fieber, Erzähler, Schimmer, Weite, Karussell, Predigt, Werkbank, Glut, Flirren, Scherbe) – er steuert Melodie-Dichte, Besetzung, Liedform, Tempo in der Spanne des Stils, Fills, Effekt-Anteil und (ab Kern 1.64) den <b>Groove</b>: Snare, Hats und Percussion liegen je nach Charakter hinter oder vor dem Schlag, die Gegenschläge dürfen wippen. Kick, Bass und Melodie bleiben genau. Beides steht in der Wurfkarte.</div>
    <div class="reihe" style="margin-top:8px"><span class="leise">Überraschungen:</span>` +
    [["aus", "aus"], ["selten", "selten"], ["oefter", "öfter"]].map(([v, n]) =>
      `<button class="chip klein${ueberraschungen() === v ? " an" : ""}" data-a="ueberraschungen" data-v="${v}">${n}</button>`).join("") + `</div>
    <div class="leise" style="margin-top:4px;line-height:1.5">„selten“ = etwa jeder sechste Wurf, „öfter“ = etwa jeder dritte. Ein Takt Loch vor dem Drop · Kick aus · Halbtempo · Taktart-Wechsel · Mediante · Melodie allein eine Oktave höher · Rückwärts-Teil · Stotter-Fill · nur Percussion. Immer taktgenau, nie lauter als der Drop, höchstens eine je Wurf – sie steht in der Wurfkarte und liegt auf der Variation D2.</div>
    <div class="liste" style="margin-top:8px"><button data-a="gedaechtnisLeeren" class="leise">Gedächtnis der letzten Würfe leeren (der Würfel meidet, was zuletzt kam)</button></div>`,
    UEBERRASCHUNG_NAMEN[ueberraschungen()]);
  h += klapp("menue:laenge", "Liedlänge", () => `<div class="reihe">` + py("liedlaenge")[1].map(([v, n]) => `<button class="chip klein${(T.e.lied_laenge || "lang") === v ? " an" : ""}" data-a="liedLaenge" data-v="${v}">${esc(n)}</button>`).join("") +
    `</div><div class="leise" style="margin-top:4px">Gilt ab dem nächsten Wurf. Lange Lieder bekommen weitere Runden mit eigenem Drop.</div>`, T.e.lied_laenge || "lang");
  h += klapp("menue:probe", "Probehören", () => `<div class="reihe"><button class="chip gruen${Auslese.an() ? " an" : ""}" data-a="probehoeren">Der nächste Wurf ist der beste aus mehreren</button></div>
    <div class="leise" style="margin-top:4px;line-height:1.5">Während ein Track läuft, entstehen im Hintergrund ${Auslese.ANZAHL} neue. Dramaturgie, Hook, Thema, Neuheit und deine Bewertungen entscheiden, welcher gespielt wird. Jetzt: ${esc(Auslese.text())}.</div>`,
    Auslese.an() ? (Auslese.Z.aus ? "geht hier nicht" : "an") : "aus");
  h += klapp("menue:pad", "Gamepad", padBlattHTML, PAD.an ? (PAD.da ? "erkannt" : "an") : "aus");
  h += klapp("menue:melodie", "Melodie: Bögen und zweite Stimme", () => spielweiseHTML() +
    `<div class="leise" style="margin-top:6px;line-height:1.5">Direktvergleich: am laufenden Track umschalten – derselbe Track, nur die Melodie ist anders gestaltet; gewechselt wird am Phrasenende. Gilt auch für neue Würfe. Dieselben Knöpfe stehen im Track-Blatt (auf den Namen oben tippen).</div>`,
    (spielmethode() === "bogen" ? "Bögen" : "Kurz") + " · 2. Stimme " + ZWEIT_NAMEN[zweitstimme()]);
  h += klapp("menue:teilen", "Bewertungen hochladen", teilenHTML, teilenKurz());
  h += klapp("menue:werk", "Fertige Tracks", () => `<div class="reihe">` + I().werk.map((n) => `<button class="chip" data-a="werk" data-v="${esc(n)}">${esc(n)}</button>`).join("") + `</div>`, I().werk.length + " Stück");
  h += `<div class="reihe" style="margin-top:8px"><span class="leise">App startet mit:</span>` + Object.entries(SEITEN_NAMEN).map(([k, n]) =>
    `<button class="chip klein${(T.e.start_seite || "start") === k ? " an" : ""}" data-a="startSeite" data-v="${k}">${n}</button>`).join("") + `</div>`;
  if (window.tekkRuhe) h += `<div class="reihe" style="margin-top:8px"><span class="leise">Ruhebild nach:</span>` + tekkRuhe.STUFEN.map((s) =>
    `<button class="chip klein${tekkRuhe.text() === tekkRuhe.NAMEN[s] ? " an" : ""}" data-a="ruheNach" data-v="${s}">${tekkRuhe.NAMEN[s]}</button>`).join("") + `</div>` +
    `<div class="reihe"><span class="leise">Party im Ruhebild:</span>` + [[1, "sobald Musik läuft"], [0, "nie"]].map(([v, n]) =>
    `<button class="chip klein${tekkRuhe.partyMusik() === !!v ? " an" : ""}" data-a="partyMusik" data-v="${v}">${n}</button>`).join("") + `</div>` +
    `<div class="reihe"><span class="leise">Gans:</span>` + [[1, "mit Joint"], [0, "ohne"]].map(([v, n]) =>
    `<button class="chip klein${tekkRuhe.joint() === !!v ? " an" : ""}" data-a="gansJoint" data-v="${v}">${n}</button>`).join("") +
    `<button class="chip" data-a="ruheJetzt">🦆 Ruhebild jetzt zeigen</button></div>`;
  h += klapp("menue:variationen", "Wiedergabe: Variationen", () => Object.entries(VAR_EINST).map(([k, [titel, werte]]) =>
    `<div class="reihe"><span class="leise">${titel}:</span>` + werte.map(([v, n]) =>
      `<button class="chip klein${varEinst(k) === v ? " an" : ""}" data-a="varEinst" data-k="${k}" data-v="${v}">${n}</button>`).join("") + `</div>`).join("") +
    `<div class="leise" style="margin-top:4px">Play startet bei: ▶ ${I().muster_namen[startVariation()]}</div>`, VAR_EINST.var_tippen[1].find((x) => x[0] === varEinst("var_tippen"))[1]);
  h += klapp("menue:regie", "Klingt wie ein fertiges Lied", () => { const ri = T.regieInfo || (T.regieInfo = py("regie_info"));
    return Object.entries(ri).map(([k, [titel, werte]]) => `<div class="reihe"><span class="leise">${esc(titel)}:</span>` + werte.map(([v, n]) =>
      `<button class="chip klein${(T.e[k] || { fills: "normal", fill_groesse: "gemischt", uebergaenge: "normal", entwicklung: "sanft", effekte: "normal", signatur: "an", b_teil: "an", motiv_fills: "an", verlauf: "an" }[k]) === v ? " an" : ""}" data-a="regieEinst" data-k="${k}" data-v="${esc(v)}" title="${esc(n)}">${esc(v)}</button>`).join("") + `</div>`).join(""); });
  h += klapp("menue:master", "Mastering – klingt wie fertig produziert", masterHTML, T.e.master_an !== false ? "an" : "aus");
  h += klapp("menue:mehr", "Leeres Projekt, Dateien, Anzeige", () => `<div class="reihe"><button class="chip" data-a="neu">Neu (leer)</button>
    <button class="chip" data-a="exportieren">Als Datei sichern</button><button class="chip" data-a="importieren">Datei laden</button>
    <button class="chip gruen${T.e.folgen ? " an" : ""}" data-a="folgen">Raster folgt dem Takt</button></div>`);
  h += klapp("menue:hilfe", "Kurz erklärt", () => `<div class="leise" style="line-height:1.5">
    <b>Würfel</b> oben = kompletter neuer Track im gewählten Stil (daneben wählen). <b>Raster:</b> tippen setzt oder löscht einen Schritt, wischen setzt mehrere, lange drücken stellt ihn fein ein.
    <b>Klang:</b> jede Spur ist Sample oder Synth – „Klang wählen“ öffnet das Regal, antippen = hören und nehmen. <b>Live:</b> alles zum Spielen auf einer Seite – 16 Muster-Plätze (antippen wechselt im Takt), das große Feld ist der Filter, Flächen festhalten. <b>↶</b> nimmt den letzten Eingriff zurück. Regler: wischen, antippen oder doppelt tippen (= Grundwert).
    <b>Kette hält</b> (Seite Spielen): die laufende Variation wiederholt sich, nochmal tippen = die Kette läuft von dort weiter. <b>Melodie-Bögen und zweite Stimme</b> (Track-Blatt oder ☰): „Kurz“ = die 4-Takt-Phrase wie bisher, „Bögen“ = die Melodie über 8/16 Takte; am laufenden Track umschalten, gewechselt wird am Phrasenende. <b>Track-Blatt</b> (auf den Namen tippen): Klänge mit „gut/raus“ bewerten, den Wurf und Klang · Melodie · Struktur beurteilen – dort steht auch der <b>Hook</b> (Lead-Art, Name, Eingängigkeit in Prozent). Der Würfel lernt aus den Urteilen. <b>Feinschliff</b> (☰ → Mastering): Raum, Breite und Leben in den Drums, 50 % = Grundwert – und die <b>Synth-Helligkeit</b> (alle Synth-Stimmen dunkler … heller, 40 % = Grundwert). Verbannte Synth-Sorten kommen in keiner Stimme wieder; sind für eine Aufgabe alle verbannt, spielt dort eine Aufnahme.
    Zeilen mit ▸ klappen auf, was man seltener braucht. „Als Datei sichern“ schreibt dasselbe Format wie die Tekk-Maschine auf dem Zynthian.</div>`);
  h += `<div class="leise" style="margin-top:12px">Tekk-Maschine für Android ${esc(T.klaenge.version)} · Würfel und Klang-Kern der Zynthian-Version ${esc(T.klaenge.kern_version)} · ${T.klaenge.frei.length + T.klaenge.werk.length} Klänge (alle CC0)</div>
    <div class="startzeit">${esc(startText())}<br>${esc(startPhasen())}</div>`;
  blatt(h, "menue");
}
/* ---- Mastering (wie Tekk-Maschine 1.10): an/aus, Lautheit, Wärme, Breite, Profil – die Werte rechnet mastering.py ---- */
function masterHTML() {
  const mi = T.masterInfo || (T.masterInfo = py("master_info")), e = T.e;
  const laut = mi.lautheit.some((x) => x[0] === e.master_laut) ? e.master_laut : "auftritt";
  const prof = mi.profile.includes(e.master_profil) ? e.master_profil : "auto", auto = py("master_profil", T.p.stil || "");
  const stufen = (k, std) => [0, 0.25, 0.5, 0.75, 1].map((v) => `<button class="chip klein${Math.abs((e[k] == null ? std : +e[k]) - v) < 0.01 ? " an" : ""}" data-a="masterWert" data-k="${k}" data-v="${v}">${Math.round(v * 100)} %</button>`).join("");
  return `<div class="reihe"><button class="chip gruen${e.master_an !== false ? " an" : ""}" data-a="masterAn">${e.master_an !== false ? "Mastering an" : "Mastering aus"}</button>
      <button class="chip${e.master_einfach ? " an" : ""}" data-a="masterEinfach">Einfache Stufe (spart Akku)</button></div>
    <div class="reihe"><span class="leise">Lautheit:</span>` + mi.lautheit.map(([k, n, v]) => `<button class="chip klein${laut === k ? " an" : ""}" data-a="masterWert" data-k="master_laut" data-v="${k}">${n} ${String(v).replace("-", "−")} LUFS</button>`).join("") + `</div>
    <div class="reihe"><span class="leise">Wärme:</span>${stufen("master_waerme", 0.5)}</div>
    <div class="reihe"><span class="leise">Breite:</span>${stufen("master_breite", 0.5)}</div>
    <div class="leise" style="margin:8px 0 2px">Klang – der Feinschliff (ab 1.55; 50 % = Grundwert)</div>
    <div class="reihe"><button class="chip gruen${e.klaenge_stimmen !== false ? " an" : ""}" data-a="klaengeStimmen">${e.klaenge_stimmen !== false ? "Klänge stimmen: an" : "Klänge stimmen: aus"}</button></div>
    <div class="reihe"><span class="leise">Raum:</span>${stufen("raum", 0.5).replace(">0 %<", ">aus<")}</div>
    <div class="reihe"><span class="leise">Leben in den Drums:</span>${stufen("drum_leben", 0.5).replace(">0 %<", ">aus<")}</div>
    <div class="reihe" id="synth-hell"><span class="leise">Synth-Helligkeit:</span>${[0, 0.2, 0.4, 0.6, 0.8, 1].map((v) => `<button class="chip klein${Math.abs((e.synth_hell == null ? 0.4 : +e.synth_hell) - v) < 0.01 ? " an" : ""}" data-a="masterWert" data-k="synth_hell" data-v="${v}">${v === 0 ? "dunkel" : v === 1 ? "hell" : Math.round(v * 100) + " %" + (v === 0.4 ? " · Grundwert" : "")}</button>`).join("")}</div>
    <div class="leise" style="line-height:1.4">Raum = ein gemeinsamer Hall je Stil · Breite = Hats, Flächen, Effekte breit, Bass, Kick, Melodie mittig · Leben = kein Schlag wie der andere (fest je Saat) · Synth-Helligkeit = alle Synth-Stimmen dunkler oder heller (Filter und Höhen; 40 % = Grundwert, wärmer als bis 1.58).</div>
    <div class="reihe"><span class="leise">Profil:</span><button class="chip klein${prof === "auto" ? " an" : ""}" data-a="masterWert" data-k="master_profil" data-v="auto">automatisch (${esc(auto)})</button>` +
    mi.profile.map((n) => `<button class="chip klein${prof === n ? " an" : ""}" data-a="masterWert" data-k="master_profil" data-v="${esc(n)}" title="${esc(mi.profil_text[n] || "")}">${esc(n)}</button>`).join("") + `</div>`;
}
/* ---- Bewertungen hochladen: jede Bewertung (Wurf passt / passt nicht, Klang gut / raus) steht mit Stil, Art, Bauart, Liedform, Tempo,
   Tonart und Klängen im Tagebuch auf dem Gerät. Ist ein GitHub-Repository mit Schlüssel eingetragen, lädt die App das Tagebuch dorthin –
   zehn Minuten nach der letzten Bewertung oder wenn die App in den Hintergrund geht. Der Schlüssel bleibt auf diesem Gerät. ---- */
const TEILEN_REPO = "gansklebrig/tekkdiagnose";
function teilen() {
  const s = lager("tekk.teilen", {});
  if (!s.id) { s.id = Math.random().toString(36).slice(2, 8); lagern("tekk.teilen", s); }
  return Object.assign({ repo: TEILEN_REPO, token: "", an: true, gesendet: 0, stand: "" }, s);
}
function tagebuch() { return lager("tekk.tagebuch", []); }
function tagebuchMerken(e) {
  if (!e) return;
  const liste = tagebuch(), s = teilen();
  liste.push(e);
  if (liste.length > 3000) { const weg = liste.length - 3000; liste.splice(0, weg); s.gesendet = Math.max(0, s.gesendet - weg); lagern("tekk.teilen", s); }
  lagern("tekk.tagebuch", liste);
  clearTimeout(tagebuchMerken.uhr);
  tagebuchMerken.uhr = setTimeout(() => { tagebuchMerken.uhr = 0; bewertungenSenden(false); }, 10 * 60 * 1000);
}
function teilenKurz() {
  const s = teilen(), offen = tagebuch().length - s.gesendet;
  return !s.token ? "nicht eingerichtet" : !s.an ? "aus" : offen > 0 ? offen + " warten" : "alles gesendet";
}
function teilenHTML() {
  const s = teilen(), n = tagebuch().length;
  return `<div class="leise" style="line-height:1.5;margin-bottom:8px">Jede Bewertung (Wurf passt / passt nicht, Klang gut / raus) wird mit Stil, Art, Bauart, Tempo, Tonart und Klängen notiert –
    ${n} bisher. Mit Repository und Schlüssel lädt die App sie von selbst nach GitHub, damit der Würfel danach ausgerichtet werden kann. Der Schlüssel bleibt auf diesem Gerät.</div>
    <label class="leise">Repository<input id="teilen-repo" class="feld" value="${esc(s.repo)}" autocapitalize="off" autocomplete="off" spellcheck="false"></label>
    <label class="leise">Schlüssel (GitHub-Token, „Contents: Read and write“ für dieses Repository)<input id="teilen-token" class="feld" type="password" value="${esc(s.token)}" autocomplete="off" placeholder="github_pat_…"></label>
    <div class="reihe" style="margin-top:8px"><button class="chip gruen${s.an ? " an" : ""}" data-a="teilenAn">Von selbst hochladen</button>
    <button class="chip" data-a="teilenJetzt">Jetzt hochladen</button></div>
    <div class="leise" id="teilen-stand" style="margin-top:6px">${esc(s.stand || (s.token ? "" : "Noch kein Schlüssel eingetragen – es wird nichts hochgeladen."))}</div>`;
}
function teilenLesen() {
  const s = teilen(), r = $("#teilen-repo"), k = $("#teilen-token");
  if (r) s.repo = r.value.trim().replace(/^https?:\/\/github\.com\//, "").replace(/\.git$|\/$/g, "") || TEILEN_REPO;
  if (k) s.token = k.value.trim();
  lagern("tekk.teilen", s);
  return s;
}
function b64(text) { const b = new TextEncoder().encode(text); let s = ""; for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000)); return btoa(s); }
function padBericht() {                          // Pads: wie oft gespielt, Pluspunkte, ausgeblendet – die meistgemochten zuerst
  const d = padBew().pads, ks = Object.keys(d).sort((a, b) => padPunkte(d[b]) - padPunkte(d[a]) || (d[b].n | 0) - (d[a].n | 0));
  return [`--- Pads: ${ks.length} bewertet oder gespielt, ${ks.reduce((a, k) => a + (d[k].n | 0), 0)} Anschläge insgesamt ---`].concat(ks.map((k) => {
    const e = d[k], m = "+".repeat(e.plus | 0) + (e.fav ? " FAVORIT" : "") + (e.minus ? " eher nicht" : "") + (e.weg ? " AUSGEBLENDET" : "");
    return `${String(e.n | 0).padStart(5)}×  ${k}  (${e.name || ""})${m ? "  " + m : ""}  zuletzt ${e.zuletzt || "–"}`;
  })).join("\n");
}
async function bewertungenSenden(vonHand) {
  const s = $("#teilen-repo") ? teilenLesen() : teilen(), liste = tagebuch();
  const sagen = (text) => { s.stand = text; lagern("tekk.teilen", s); const el = $("#teilen-stand"); if (el) el.textContent = text; if (vonHand) melde(text, 4); };
  if (!s.token) return vonHand && sagen("Erst Repository und Schlüssel eintragen");
  if (!s.an && !vonHand) return;
  if (bewertungenSenden.laeuft) return;
  const padSumme = Object.values(padBew().pads).reduce((a, e) => a + (e.n | 0), 0) + 1000 * (T.padBewStand | 0);
  if (liste.length <= s.gesendet && padSumme === (s.pads | 0) && !vonHand) return;
  bewertungenSenden.laeuft = true;
  try {
    const neu = liste.slice(s.gesendet), jetzt = new Date(), z = (n) => String(n).padStart(2, "0");
    const zeit = `${jetzt.getFullYear()}-${z(jetzt.getMonth() + 1)}-${z(jetzt.getDate())}_${z(jetzt.getHours())}-${z(jetzt.getMinutes())}-${z(jetzt.getSeconds())}`;
    const g = lager("tekk.geschmack", {});
    const text = [`Tekk-Maschine Handy ${T.klaenge.version} (Kern ${T.klaenge.kern_version}) · bewertungen`, zeit.replace("_", " "),
      `Gerät ${s.id} · ${T.web ? "Web-App" : "Android-App"}`, startText(), "Start-Phasen (ms): " + startPhasen(), "",
      "Bewertungen der Tekk-Maschine (gut/raus je Klang, Punkte aus bewerteten Würfen, Stil+Art, Track: Klang/Melodie/Struktur)", "",
      "--- Stand (geschmack.json) ---", JSON.stringify({ gut: g.gut, raus: g.raus, punkte: g.punkte, arten: g.arten, wuerfe: g.wuerfe, track: g.track }), "",
      `--- Tagebuch: ${neu.length} neue Einträge (von ${liste.length}) ---`].concat(neu.map((e) => JSON.stringify(e)), ["", padBericht()]).join("\n");
    const name = `${zeit}_bewertungen_${s.id}.txt`;
    const r = await fetch(`https://api.github.com/repos/${s.repo}/contents/tekk-handy/${name}`, { method: "PUT",
      headers: { Authorization: "Bearer " + s.token, Accept: "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json" },
      body: JSON.stringify({ message: "Tekk-Maschine Handy: " + name, content: b64(text) }) });
    if (r.ok || r.status === 422) { s.gesendet = liste.length; s.pads = padSumme; sagen(`${neu.length} Bewertungen hochgeladen (${z(jetzt.getHours())}:${z(jetzt.getMinutes())} Uhr)`); }
    else sagen({ 401: "Schlüssel falsch oder abgelaufen", 403: "Schlüssel darf nicht schreiben (Contents: Read and write?)", 404: "Repository nicht gefunden – oder der Schlüssel gilt nicht dafür" }[r.status] || "GitHub antwortet mit Fehler " + r.status);
  } catch (e) { sagen("Kein Internet – die Bewertungen bleiben auf dem Gerät und gehen später mit"); }
  bewertungenSenden.laeuft = false;
  if (T.blatt === "menue" && !$("#teilen-repo")) blattNeu();
}
document.addEventListener("change", (e) => { if (e.target && /^teilen-/.test(e.target.id || "")) teilenLesen(); });
document.addEventListener("visibilitychange", () => { if (document.hidden) { if (T.padBew) padBewSichern(); bewertungenSenden(false); } });
setTimeout(() => bewertungenSenden(false), 20000);        // was beim letzten Mal liegen blieb

// ---- Update aus der App (nur in der Android-App; den Stand liefert die Hülle) ----
function updateStand() {
  if (!(window.Android && Android.updateStand)) return null;
  try { T.upd = JSON.parse(Android.updateStand()); } catch (e) { T.upd = null; }
  return T.upd;
}
function mb(bytes) { return (bytes / 1048576).toFixed(bytes < 10485760 ? 1 : 0).replace(".", ",") + " MB"; }
// ---- Web-App (iPhone, iPad, Browser): der Helfer sw.js lädt neue Fassungen selbst und räumt die alte weg ----
const webApp = { reg: null, stand: "", neu: false };
function webAppStarten() {
  if (!T.web || !("serviceWorker" in navigator) || location.protocol !== "https:" && location.hostname !== "127.0.0.1" && location.hostname !== "localhost") return;
  const hatte = !!navigator.serviceWorker.controller;
  navigator.serviceWorker.register("sw.js").then((reg) => {
    webApp.reg = reg;
    reg.addEventListener("updatefound", () => { if (hatte) { webApp.stand = "Neue Fassung wird geladen …"; blattAuffrischen(); } });
    setInterval(() => reg.update().catch(() => {}), 6 * 3600 * 1000);
  }).catch((e) => { webApp.stand = "Offline-Speicher nicht verfügbar: " + (e && e.message || e); });
  navigator.serviceWorker.addEventListener("controllerchange", () => {
    if (!hatte) {
      /* Erster Start: die Klänge, die schon geladen wurden, bevor der Helfer übernommen hat, noch einmal durch ihn holen –
         erst damit liegen sie im Speicher der App und der nächste Start klappt auch ohne Netz. */
      Promise.all([...geladen.keys()].map((slot) => fetch("k/" + slot + (ohneOpus ? ".flac" : ".opus")).catch(() => {})))
        .then(() => { webApp.stand = "Auf dem Gerät gespeichert – läuft jetzt auch ohne Netz"; blattAuffrischen(); });
      webApp.stand = "Wird auf dem Gerät gespeichert …";
      return;
    }
    webApp.neu = true;
    webApp.stand = "Neue Fassung ist da";
    if (!T.spielt) location.reload(); else melde("Update geladen – aktiv beim nächsten Start (oder im Menü: „Jetzt neu starten“)", 5);
    blattAuffrischen();
  });
}
function blattAuffrischen() { if (T.blatt === "menue") blattNeu(); }
function webUpdateHTML() {
  const v = T.klaenge ? T.klaenge.version : "?";
  const iphone = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  const daheim = window.matchMedia("(display-mode: standalone)").matches || navigator.standalone;
  let h = `<h3>Update</h3><div class="karte"><div style="margin-bottom:8px">Version ${esc(v)} · Web-App – aktualisiert sich selbst` +
    (webApp.stand ? `<br><span style="color:var(--${webApp.neu ? "gruen" : "leise"})">${esc(webApp.stand)}</span>` : "") + `</div>` +
    (webApp.neu ? `<button class="gross" style="width:100%;border-color:var(--gruen);color:var(--gruen)" data-a="webNeu">Jetzt neu starten</button>`
      : `<button class="chip" data-a="webSuchen">Nach Update suchen</button>`) + `</div>`;
  if (!daheim) h += `<div class="karte"><b>Als App auf den Home-Bildschirm</b><div class="leise" style="margin-top:4px">` +
    (iphone ? "In Safari unten auf „Teilen“ tippen, dann „Zum Home-Bildschirm“. Danach startet die Tekk-Maschine im Vollbild und auch ohne Netz."
      : "Im Browser-Menü „App installieren“ oder „Zum Startbildschirm hinzufügen“ wählen.") + `</div></div>`;
  return h;
}
function updateHTML() {
  if (T.web && !window.Android) return webUpdateHTML();
  const u = updateStand();
  if (!u) return "";
  let knopf, text;
  if (u.laeuft) {
    const p = u.fortschritt >= 0 ? Math.round(u.fortschritt * 100) : -1;
    text = esc(u.laeuft) + (p >= 0 ? ` ${p} %` : "");
    knopf = `<div class="balken"><i id="upd-balken" style="width:${p >= 0 ? p : 100}%"></i></div>`;
  } else if (u.neu) {
    text = `<b style="color:var(--gruen)">Version ${esc(u.neu)} ist da</b> · installiert ist ${esc(u.installiert)}`;
    const was = u.liegt ? "Liegt in Downloads – dort antippen" : u.bereit ? "Bereitlegen" : u.angefangen
      ? `Download fortsetzen (${u.groesse > 0 ? Math.round(u.angefangen / u.groesse * 100) + " %" : mb(u.angefangen)})`
      : "Neue Fassung holen" + (u.groesse > 0 ? ` (${mb(u.groesse)})` : "");
    knopf = u.liegt
      ? `<button class="gross" style="width:100%;border-color:var(--gruen);color:var(--gruen)" data-a="downloadsOeffnen">Downloads öffnen</button>
         <div class="leise" style="margin-top:4px">Die neue Fassung liegt als <b>Tekk-Maschine.apk</b> in „Downloads“. Einmal antippen, und Android installiert sie – die App selbst installiert nichts, damit keine Warnung kommt.</div>`
      : `<button class="gross" style="width:100%;border-color:var(--gruen);color:var(--gruen)" data-a="updateStarten">${was}</button>` +
        (u.bereit ? `<div class="leise" style="margin-top:4px">Schon fertig geladen – es wird nichts mehr heruntergeladen.</div>` : "") +
        `<div class="leise" style="margin-top:4px">Die Fassung wird in „Downloads“ gelegt; installiert wird sie mit einem Tipp vom System. Ganz automatisch geht es mit Obtainium.</div>`;
  } else {
    text = `Version ${esc(u.installiert)} · ` + (u.gesucht ? "aktuell" : "noch nicht gesucht");
    knopf = `<button class="chip" data-a="updateSuchen">Nach Update suchen</button>`;
  }
  let h = `<h3>Update</h3><div class="karte"><div id="upd-text" style="margin-bottom:8px">${text}</div>${knopf}` +
    (u.fehler ? `<div style="color:var(--rot);margin-top:6px">${esc(u.fehler)}</div>` : "") + `</div>`;
  h += klapp("menue:update", "Update-Einstellungen", () =>
    (u.neuerungen ? `<div class="leise" style="white-space:pre-wrap;margin-bottom:8px">${esc(u.neuerungen.slice(0, 1200))}</div>` : "") +
    `<div class="reihe"><button class="chip gruen${u.auto ? " an" : ""}" data-a="updateEin" data-v="auto">sucht von selbst</button>
      <button class="chip gruen${u.vorladen ? " an" : ""}" data-a="updateEin" data-v="vorladen">lädt im WLAN schon vor</button>
      ${u.neu ? `<button class="chip" data-a="updateSuchen">Nochmal suchen</button>` : ""}</div>
    <div class="reihe" style="margin-top:8px">${u.reste ? `<button class="chip" data-a="updateAufraeumen">Aufräumen: ${u.reste} alte Installationsdatei${u.reste > 1 ? "en" : ""} · ${mb(u.resteBytes)}</button>` : `<span class="leise">Keine alten Installationsdateien auf dem Gerät.</span>`}</div>
    <div class="leise" style="margin-top:6px">Gespeicherte Tracks und Einstellungen bleiben bei jedem Update erhalten.</div>`,
    u.reste ? u.reste + " alte Datei" + (u.reste > 1 ? "en" : "") : "");
  return h;
}
let updGemeldet = "";
window.tekkUpdate = function (u) {                // die Hülle meldet jede Änderung (Suche fertig, Fortschritt, Fehler)
  const alt = T.upd || {};
  T.upd = u;
  $("#mehr").classList.toggle("neu", !!u.neu);
  if (u.neu && u.neu !== updGemeldet && !u.laeuft) { updGemeldet = u.neu; if (T.p && T.blatt !== "menue") melde(`Version ${u.neu} ist da – ☰ → Update`, 4); }
  if (T.blatt !== "menue") return;
  const b = $("#upd-balken");
  if (b && u.laeuft && alt.laeuft === u.laeuft) {   // nur der Balken bewegt sich: nichts neu aufbauen
    b.style.width = (u.fortschritt >= 0 ? Math.round(u.fortschritt * 100) : 100) + "%";
    $("#upd-text").textContent = u.laeuft + (u.fortschritt >= 0 ? ` ${Math.round(u.fortschritt * 100)} %` : "");
  } else blattNeu();
};

function bauenBlatt() {
  blatt(`<div class="blatt-kopf"><b style="color:${FARBEN[T.spur]}">Bauen · ${esc(T.p.spuren[T.spur].name)}</b><button data-a="blattZu">Fertig</button></div>${bauenHTML()}`, "bauen");
}
function blattNeu() {                              // offenes Blatt mit frischen Werten neu aufbauen
  const f = { wurf: wurfBlatt, tempo: tempoBlatt, menue, schritt: schrittBlatt, bauen: bauenBlatt, regal: () => regalBlatt(T.regalFach) }[T.blatt];
  if (f) { const s = $("#blatt").scrollTop; f(); $("#blatt").scrollTop = s; }
}

// ------------------------------------------------------------------------------------------------ Zeichnen
function kopfZeichnen() {
  const p = T.p;
  $("#tempo b").textContent = Math.round(p.g.bpm);
  $("#lage b").textContent = I().muster_namen[p.akt] + " " + ((p.titel || [])[p.akt] || "");
  // läuft das Lied mit Liedteilen: „Aufbau 2/4 – Drop in 8 Takten“ (Regie), sonst Tonart und Name
  $("#lage small").textContent = T.ketteHaelt && T.e.lied ? "⏸ Kette hält · " + tonartText() : (T.spielt && T.regieText ? T.regieText : tonartText() + " · " + (p.datei || p.name || ""));
  $("#stil b").textContent = T.e.stil;
  $("#stil small").textContent = T.e.art;
  $("#spiel").classList.toggle("an", T.spielt);
  const g = $("#bpm-gross");
  if (g) g.textContent = Math.round(p.g.bpm);
}
window.kopfZeichnen = kopfZeichnen;
function zeichnen() {
  if (!T.p || !T.info) return;
  if (T.ansicht === "muster") T.ansicht = "live";     // die Muster wohnen jetzt auf der Live-Seite
  const mitte = $("#mitte"), a = T.ansicht, s = mitte.scrollTop;
  T.spur = grenze(T.spur, 0, NT - 1);
  T.seite = grenze(T.seite, 0, ((M().len - 1) / 16) | 0);
  T.cur = grenze(T.cur, 0, laenge() - 1);
  mitte.className = (a === "raster" || a === "mischer" ? "fest " : "") + (breit() ? "breit" : "schmal");
  mitte.innerHTML = { start: startHTML, raster: rasterHTML, klang: klangHTML, mischer: mischerHTML, live: liveHTML, radio: radioHTML }[a]();
  mitte.scrollTop = s;
  pegelRef = [];
  if (a === "raster") rasterBinden();
  musterStand = "";
  $$("#leiste button").forEach((b) => b.classList.toggle("an", b.dataset.v === a));
  kopfZeichnen();
  T.gezeichnet = { lauf: T.lauf, wartet: T.z ? T.z[3] | 0 : -1, spielt: T.spielt, seg: T.z ? T.z[36] | 0 : 0, kpos: T.z ? T.z[41] | 0 : -1 };
}
window.zeichnen = zeichnen;

let schlagAlt = -1;
window.takt = function (z) {                       // rund 37-mal je Sekunde: nur anfassen, was sich bewegt
  if (!T.p || !T.info) return;
  const g = T.gezeichnet || {};
  if (T.spielt !== g.spielt) { $("#spiel").classList.toggle("an", T.spielt); }
  // die Maschine hat von selbst gewechselt (Lied-Kette, Übergang, Springen): das Bild folgt
  if (T.spielt && (z[3] | 0) < 0 && T.lauf !== T.p.akt && z[43] < 0.5 && Date.now() > (T.folgePause || 0) && T.lauf >= 0 && T.lauf < NPAT) {
    T.p.akt = T.lauf;
    zeichnen();
  }
  const schlag = T.spielt ? (T.pos >> 2) : -1;
  if (schlag !== schlagAlt) { schlagAlt = schlag; $("#tempo").classList.toggle("schlag", T.spielt && (T.pos & 4) === 0); }
  if (T.ansicht === "raster") {
    if (T.e.folgen && T.spielt && T.lauf === T.p.akt && !mal && !T.blatt && Date.now() - (T.beruehrt || 0) > 3500) {
      const s = Math.min((T.pos / 16) | 0, ((M().len - 1) / 16) | 0);
      if (s !== T.seite) { T.seite = s; zeichnen(); }
    }
    rasterTakt(z);
  } else if (T.ansicht === "mischer") mischerTakt(z);
  else if (T.ansicht === "klang") spurenTakt(z);
  else if (T.ansicht === "live") { musterTakt(z); zeitleisteTakt(z); }
  else if (T.ansicht === "start") startTakt(z);
  else if (T.ansicht === "radio") radioTakt(z);
  if (window.Radio && Radio.Z.an) {                // Radio: Uhr prüfen, rechtzeitig vorbereiten, zur passenden Stelle wechseln
    try { Radio.takt(z); } catch (e) { console.warn("Radio:", e); }
  }
  g.spielt = T.spielt;
};

// ------------------------------------------------------------------------------------------------ Aktionen
function naechstesMuster() {
  const p = T.p;
  if (T.e.lied && (p.kette || []).length && T.z && T.z[41] >= 0) return p.kette[((T.z[41] | 0) + 1) % p.kette.length];
  for (let i = 1; i <= NPAT; i++) { const m = (p.akt + i) % NPAT; if (!musterLeer(p.muster[m])) return m; }
  return p.akt;
}
function freierPlatz() {
  const p = T.p;
  for (let i = 1; i < NPAT; i++) { const m = (p.akt + i) % NPAT; if (musterLeer(p.muster[m])) return m; }
  return -1;
}
function musterWahl(m, mehr) {
  if (T.z && T.z[42] === 1 && T.spielt) { ton({ c: "ueb_ziel", ziel: m }); return melde("Ziel des Übergangs: " + I().muster_namen[m], 2); }
  T.p.akt = m;
  T.folgePause = Date.now() + 400;
  if (!T.spielt) T.p.start_var = musterLeer(T.p.muster[m]) ? null : m;     // Play beginnt hier (wird mit dem Projekt gespeichert)
  if (T.wechsel) py("wechsel_variation", m);                                // mitten im Würfel-Übergang gewählt: dabei bleibt es
  ton(Object.assign({ c: "muster", m }, mehr || {}));
  geaendert();
  zeichnen();
}
/* ---- Variationen (wie Tekk-Maschine 1.14): antippen, Wechsel-Art, Play-Start, Variation außerhalb der Kette ---- */
const WECHSEL_ARTEN = { sofort: 0, schlag: 1, takt: 2, phrase: 3 };
const VAR_EINST = {
  var_tippen: ["Variation antippen", [["sofort", "spielt sofort"], ["waehlen", "nur wählen"]]],
  var_wechsel: ["Wechsel bei laufender Musik", [["sofort", "sofort"], ["schlag", "nächster Schlag"], ["takt", "nächster Takt"], ["phrase", "Ende der Phrase"]]],
  var_ausserhalb: ["Variation außerhalb der Kette", [["einbauen", "einbauen"], ["neu", "Kette ab hier neu"], ["einmal", "einmal spielen"]]],
};
function varEinst(k) { const w = VAR_EINST[k][1].map((x) => x[0]); return w.includes(T.e[k]) ? T.e[k] : { var_tippen: "sofort", var_wechsel: "takt", var_ausserhalb: "einbauen" }[k]; }
function ketteMarke() { return (T.p.name || "") + "|" + T.p.saat + "|" + JSON.stringify(T.p.kette || []); }
function haltPos() { const k = T.p.kette || []; return T.e.lied && T.ketteHalt && T.ketteHalt.marke === ketteMarke() && T.ketteHalt.pos > 0 && T.ketteHalt.pos < k.length ? T.ketteHalt.pos : 0; }
function startVariation() {                       // womit das nächste Play beginnt – dieselbe Rechnung wie in A.spiel
  const p = T.p, k = p.kette || [];
  let vs = p.start_var;
  if (!Number.isInteger(vs) || !p.muster[vs] || musterLeer(p.muster[vs])) vs = null;
  if (T.e.lied && k.length) return vs != null ? vs : k[haltPos()];
  return vs != null ? vs : p.akt;
}
/* Variation m steht nicht in der Kette: einbauen / ab hier neu würfeln (mit ↶) – oder null (einmal spielen) → neue Stelle von m */
function ausserhalb(m, nach, halt) {
  const art = varEinst("var_ausserhalb"), p = T.p;
  if (art === "einmal" || !(p.kette || []).length) return null;
  merken();
  const name = I().muster_namen[m];
  let stelle;
  if (art === "neu") {
    const vorn = nach != null ? nach + 1 : (halt > 0 ? halt : py("kette_einbauen", p, m, null, null)[2]);
    [p.kette, p.kette_n] = py("kette_ab_hier", p, vorn, m, Math.floor(Math.random() * 1e9));
    stelle = Math.min(vorn, p.kette.length - 1);
    melde(`${name}: Kette ab hier neu gewürfelt · ↶ nimmt es zurück`, 4);
  } else {
    let ersetzt;
    [p.kette, p.kette_n, stelle, ersetzt] = py("kette_einbauen", p, m, nach, halt > 0 ? halt : null);
    melde(`${name} in Kette eingebaut${ersetzt ? " (statt eines ähnlichen Teils)" : ""} · ↶ nimmt es zurück`, 4);
  }
  T.ketteHalt = null;
  ketteSenden();
  geaendert();
  return stelle;
}
function variationWaehlen(m) {
  if (T.bearbeiten) return bearbeitenVariation(m);
  const p = T.p, leer = musterLeer(p.muster[m]);
  if (!T.spielt || leer || T.wechsel || (T.z && T.z[42])) {
    musterWahl(m);
    if (!T.spielt && !leer) { if (varEinst("var_tippen") === "sofort") A.spiel(); else melde(`${I().muster_namen[m]} gewählt – Play startet hier`, 1.5); }
    else if (T.spielt && T.wechsel && !leer && ketteAn() && (p.kette || []).length) melde(`${I().muster_namen[m]} – nach dem Übergang läuft das Lied von hier weiter`, 2.5);
    return;
  }
  const art = WECHSEL_ARTEN[varEinst("var_wechsel")], k = p.kette || [];
  const pos = T.z ? T.z[41] | 0 : -1;
  if (!(T.e.lied && k.length && pos >= 0 && pos < k.length)) return musterWahl(m, { art });
  const stellen = k.map((x, i) => (x === m ? i : -1)).filter((i) => i >= 0);
  if (stellen.length) {                            // steht in der Kette: von ihrer (nächsten) Stelle aus weiter
    const q = k[pos] === m ? pos : (stellen.find((i) => i > pos) ?? stellen[0]);
    return musterWahl(m, { art, kpos: q, krest: (p.kette_n || [])[q] || 1 });
  }
  const q = ausserhalb(m, pos, null);
  if (q == null) return musterWahl(m, { art, kpos: (pos + 1) % k.length, krest: (p.kette_n || [])[(pos + 1) % k.length] || 1, einschub: m });
  musterWahl(m, { art, kpos: q, krest: (p.kette_n || [])[q] || 1 });
}
/* ---- ✎ Halten: Bearbeiten wie an einem Step-Sequencer (TR-8S) – wie „✎ Halten“ am Zynthian (Tekk-Maschine 1.27) ----
   An: die Wiedergabe wiederholt die bearbeitete Variation, die Lied-Kette steht, Regie und Auto-Fill ruhen, der Takt läuft weiter.
   Eine andere Variation wählen = dort weiter bearbeiten (und hören). Aus: die Kette läuft ab hier weiter. */
/* Die Kette läuft von der gerade klingenden Variation aus weiter (nach ✎ Halten und nach „Kette hält“). alt = wo das Lied stand. */
function ketteAbHier(alt) {
  const p = T.p, k = p.kette || [];
  if (!(ketteAn() && k.length && T.spielt)) return;
  const m = T.lauf >= 0 && T.lauf < NPAT ? T.lauf : p.akt;
  alt = alt >= 0 && alt < k.length ? alt : 0;
  const stellen = k.map((x, i) => (x === m ? i : -1)).filter((i) => i >= 0);
  if (stellen.length) ton({ c: "kette", an: true, liste: k, n: p.kette_n || [], pos: stellen.find((i) => i >= alt) ?? stellen[0], rest: 1 });
  else {                                                             // nicht in der Kette: zu Ende spielen, dann der nächste Eintrag
    const nx = (alt + 1) % k.length;
    ton({ c: "muster", m, kpos: nx, krest: (p.kette_n || [])[nx] || 1, einschub: m });
  }
}
/* ---- Kette hält (ab 1.54): „nur die Kette pausieren – das Lied läuft an der gewählten Variation weiter, schaltet aber nicht von
   selbst weiter“. An: die laufende Variation wiederholt sich; eine andere antippen wechselt im Takt dorthin und bleibt dort.
   Nochmal: die Kette läuft von dort weiter. Die Regie spielt weiter Fills und Entwicklung, aber keine Übergänge. Ist die Kette
   aus oder leer, schaltet der Knopf sie ein. ---- */
function ketteHalten(an) {
  const p = T.p, k = p.kette || [];
  if (!T.e.lied) { T.ketteHaelt = false; return A.lied(); }
  if (!k.length) { T.ketteHaelt = false; return melde("Die Lied-Kette ist leer – es bleibt ohnehin bei dieser Variation", 2.5); }
  if (T.bearbeiten) return melde("✎ Halten ist an – die Variation wiederholt sich schon", 2.5);
  an = an == null ? !T.ketteHaelt : !!an;
  if (an === !!T.ketteHaelt) return;
  const lauf = T.spielt && T.lauf >= 0 && T.lauf < NPAT ? T.lauf : p.akt, wartet = T.spielt && T.z ? T.z[3] | 0 : -1;
  const name = I().muster_namen[wartet >= 0 && wartet < NPAT ? wartet : lauf];
  if (an) {
    T.ketteHaeltPos = T.z && T.z[41] >= 0 ? T.z[41] | 0 : haltPos();   // wo das Lied stand
    T.ketteHaelt = true;
    ketteSenden();
    melde(`Kette hält: ${name} läuft in Schleife · nochmal tippen = die Kette läuft von hier weiter`, 3);
  } else {
    T.ketteHaelt = false;
    ketteSenden();
    ketteAbHier(T.ketteHaeltPos);
    melde(`Kette läuft weiter ab ${name}`, 2);
  }
  zeichnen();
}
function ketteKnopfHTML(klasse) {                  // gut sichtbar auf „Spielen“ und auf der Start-Seite
  const k = T.p.kette || [];
  if (!T.e.lied || !k.length) return `<button class="chip ${klasse || ""} kette-knopf" data-a="ketteHalten" title="Lied-Kette einschalten">Kette: aus</button>`;
  return `<button class="chip ${klasse || ""} kette-knopf${T.ketteHaelt ? " haelt" : ""}" data-a="ketteHalten" aria-pressed="${T.ketteHaelt ? "true" : "false"}"
    title="Kette anhalten: die Variation wiederholt sich">${T.ketteHaelt ? "⏸ Kette hält" : "▶▶ Kette läuft"}</button>`;
}
function bearbeitenSchalten(an) {
  an = an == null ? !T.bearbeiten : !!an;
  if (an === !!T.bearbeiten) return;
  const p = T.p, k = p.kette || [], name = I().muster_namen[p.akt];
  if (an) {
    T.bearbeiten = true;
    T.kopie = null;
    T.bearbeitenKette = T.z && T.z[41] >= 0 ? T.z[41] | 0 : -1;       // wo das Lied stand
    if (T.wechsel) { wechselAbbrechen(); allesSenden(); }              // ein laufender Würfel-Übergang ist sofort fertig
    einstBefehle().forEach(ton);                                       // Kette aus, Auto-Fill aus (die Regie ruht von selbst)
    if (T.spielt && T.lauf !== p.akt && !musterLeer(p.muster[p.akt])) ton({ c: "muster", m: p.akt, art: WECHSEL_ARTEN[varEinst("var_wechsel")] });
    T.folgePause = Date.now() + 400;
    melde(`✎ Halten: ${name} wiederholt sich – Kette, Fills und Übergänge warten`, 3);
  } else {
    T.bearbeiten = false;
    T.kopie = null;
    einstBefehle().forEach(ton);
    ketteAbHier(T.bearbeitenKette);                                   // die Kette läuft ab hier weiter
    melde(ketteAn() && k.length ? "✎ Halten aus – die Lied-Kette läuft ab hier weiter" : "✎ Halten aus", 2.5);
  }
  zeichnen();
}
function bearbeitenVariation(m) {
  if (T.kopie) return kopieZiel(m);
  const p = T.p;
  if (m === p.akt && T.spielt && T.lauf === m) return;
  musterWahl(m, T.spielt ? { art: WECHSEL_ARTEN[varEinst("var_wechsel")] } : null);
  if (!T.spielt && !musterLeer(p.muster[m]) && varEinst("var_tippen") === "sofort") A.spiel();
}
/* Variation kopieren (wie am Zynthian): Quelle ist die bearbeitete, Ziele antippen, „Einfügen“ – ganz oder nur die gewählte Spur */
function kopieStart() { T.kopie = { quelle: T.p.akt, ziele: [], nurSpur: false }; melde(`${I().muster_namen[T.p.akt]} kopieren: Ziele antippen, dann Einfügen`, 3); zeichnen(); }
function kopieZiel(m) {
  const k = T.kopie;
  if (!k) return;
  if (m === k.quelle) { T.kopie = null; melde("Kopieren abgebrochen", 1.5); return zeichnen(); }
  k.ziele = k.ziele.includes(m) ? k.ziele.filter((x) => x !== m) : k.ziele.concat([m]);
  zeichnen();
}
function kopieEinfuegen() {
  const k = T.kopie;
  if (!k) return;
  if (!k.ziele.length) return melde("Erst Ziele antippen – oder ✕ zum Abbrechen", 2);
  merken();
  const p = T.p, q = p.muster[k.quelle], t = T.spur;
  for (const z of k.ziele) {
    const ziel = p.muster[z];
    if (k.nurSpur) {
      ziel.spuren[t] = kopie(q.spuren[t]);
      const tl = q.tlen[t] || q.len;
      ziel.tlen[t] = tl === ziel.len ? 0 : tl;
      if (q.dichte && ziel.dichte) ziel.dichte[t] = q.dichte[t];
    } else p.muster[z] = kopie(q);
    musterSenden(null, z);
  }
  const n = k.ziele.length;
  T.kopie = null;
  melde(`${k.nurSpur ? "Spur " + p.spuren[t].name : "Ganze Variation"} auf ${n} ${n === 1 ? "Variation" : "Variationen"} kopiert – ↶ holt es zurück`, 3);
  zeichnen();
}
function wurfUrteil() { const u = T.wurfUrteil; return u && u.marke === T.p.name + "|" + T.p.saat ? u.gut : null; }
let wurfLaeuft = false;
/* Tempo beim Würfeln: 0 = frei (je nach Stil) · -1 = bleibt wie jetzt · sonst fest 60–280 BPM */
function wurfBpm() { const v = T.e.wurf_bpm | 0; return v === -1 || (v >= 60 && v <= 280) ? v : 0; }
function wurfBpmZiel(alt) { const v = wurfBpm(); return v === -1 ? (alt && alt.g ? +alt.g.bpm : null) : (v > 0 ? v : null); }
function wurfBpmText() { const v = wurfBpm(); return v === 0 ? "frei (je nach Stil)" : v === -1 ? "bleibt wie jetzt" : v + " BPM"; }
async function wuerfeln(fertig) {
  /* fertig: ein vom Radio schon fertig gerechneter Wurf – dann wird hier nicht mehr gewürfelt, nur noch hinübergeblendet. */
  if (wurfLaeuft) return;
  wurfLaeuft = true;
  try {
    merken();
    const war = T.spielt, alt = T.p;
    T.ketteHaelt = false;                        // neuer Track: die Kette läuft wieder
    if (!(fertig && fertig.projekt) && window.Auslese) fertig = Auslese.nehmen();      // Probehören: der beste aus mehreren steht schon bereit
    $("#wurf").classList.remove("dreht"); void $("#wurf").offsetWidth; $("#wurf").classList.add("dreht");
    const zielBpm = wurfBpmZiel(alt);                 // Tempo-Ziel: der Track wird gleich für dieses Tempo gerechnet (sonst frei je nach Stil)
    T.p = (fertig && fertig.projekt) ? fertig.projekt
      : py("wuerfeln", T.p, T.e.stil, T.e.art, zielBpm || 0, T.e.melodie_boegen || "bogen", T.e.zweite_stimme || "drop", null, null, T.e.extra_spuren || "voll", T.e.extra_db | 0);
    if (fertig && fertig.projekt && alt) {        // was am Aufbau hängt (Lautstärke, Eingang, MIDI-Kanäle), gilt so, wie es jetzt steht
      for (const k of ["in_gain", "in_dly", "in_rev", "in_tune", "vol"]) if (alt.g[k] != null) T.p.g[k] = alt.g[k];
      T.p.spuren.forEach((sp, t) => { sp.p.midich = (alt.spuren[t] && alt.spuren[t].p.midich) || 0; });
    }
    // (Kern ab 1.59) Jetzt liegt der Wurf auf dem Tisch: der nächste soll anders werden. Nur hier – der Würfel selbst schreibt
    // nie ins Gedächtnis, damit „gleiche Saat = gleicher Track“ gilt und alte Projekte unverändert laden.
    try { py("gedaechtnis_merken", T.p); } catch (e) { /* älterer Würfel: kein Gedächtnis */ }
    T.cur = 0; T.seite = 0; T.figurNr = {}; T.figurName = {};
    liveAus();
    const weich = war && T.e.im_takt && T.e.weich !== false;
    let geplant = false;
    if (weich) geplant = await wechselStarten(alt);          // wie am Zynthian: in ein paar Takten hinüberwandern
    else await allesSenden(T.e.im_takt && war);
    const p = T.p;
    melde(`Neuer Track: ${p.name}${p.hiphop_art ? " (" + p.hiphop_art + ")" : ""} · ${p.art || ""}${p.bau && p.bau !== "Grundform" ? " · Bauart " + p.bau : ""}${p.ausreisser && p.ausreisser.length ? " · Ausreißer: " + p.ausreisser.join(", ") : ""} · ${Math.round(p.g.bpm)} BPM · ${tonartText()}` +
      (geplant ? ` – Übergang: ${T.wechselArt || "weich"}` : (war && T.e.im_takt && !weich ? " – ab der nächsten Eins" : "")), 5);
    blattNeu();
  } finally { wurfLaeuft = false; }
}
function tippen() {
  const jetzt = performance.now();
  T.tipps = (T.tipps || []).filter((t) => jetzt - t < 2500).concat([jetzt]);
  if (T.tipps.length >= 3) {
    const d = (T.tipps[T.tipps.length - 1] - T.tipps[0]) / (T.tipps.length - 1) / 1000;
    globAendern("bpm", 60 / d);
    kopfZeichnen(); blattNeu();
  } else melde("Tempo tippen … weiter", 1.5);
}

const A = {
  klapp(el) { T.auf = T.auf || {}; T.auf[el.dataset.v] = !T.auf[el.dataset.v]; if (T.blatt) blattNeu(); else zeichnen(); },
  spiel() {
    const marke = (T.p.name || "") + "|" + T.p.saat + "|" + JSON.stringify(T.p.kette || []);
    if (T.spielt) {
      if (T.e.lied && T.z && T.z[41] > 0) T.ketteHalt = { marke, pos: T.z[41] | 0 };     // wo das Lied stand: Play macht dort weiter
      T.stopZeit = Date.now();
      ton({ c: "play", an: 0 }); ton({ c: "pad_stop" }); liveAus();
      return;
    }
    if (T.bearbeiten || (T.ketteHaelt && T.e.lied)) {   // ✎ Halten / Kette hält: genau die gewählte Variation, ohne Kette
      T.p.start_var = null;
      return ton({ c: "play", an: 1, m: T.p.akt });
    }
    const p = T.p, k = p.kette || [], vs = startVariation(), halt = haltPos();
    p.start_var = null;                          // verbraucht – ab jetzt zählt, wo das Lied steht
    if (T.e.lied && k.length) {
      if (vs === k[halt]) {
        if (halt > 0) melde("Lied geht weiter, wo es stand · „von vorn“ unter Lied-Kette", 2.5);
        return ton({ c: "play", an: 1, pos: halt });
      }
      let stellen = k.map((x, i) => (x === vs ? i : -1)).filter((i) => i >= 0);
      const drin = stellen.length > 0;
      if (!drin) { const q = ausserhalb(vs, null, halt); if (q != null) stellen = [q]; }
      if (stellen.length) {                        // gewählte Variation: dort beginnen, die Kette läuft von dort weiter
        const q = stellen.find((i) => i >= halt) ?? stellen[0];
        if (drin) melde(`Lied beginnt bei ${I().muster_namen[vs]} und läuft von dort weiter`, 2.5);
        return ton({ c: "play", an: 1, pos: q });
      }
      const nach = Math.max(0, k.findIndex((x) => x > vs));     // einmal spielen, dann das nächste Ketten-Element
      melde(`Lied beginnt bei ${I().muster_namen[vs]}, danach geht die Kette weiter`, 2.5);
      return ton({ c: "play", an: 1, pos: nach, einschub: vs });
    }
    ton({ c: "play", an: 1, m: vs });
  },
  padBankBlatt() { T.padKat = null; T.padGruppe = null; padBankBlatt(); },
  padKatWahl(el) {                                   // Überbegriff antippen: gleich in die erste Bank – weiter mit ◂ ▸ über den Pads
    const k = el.dataset.v, bs = (padKategorien().find(([n]) => n === k) || [k, []])[1];
    if (!bs.length) return;
    T.e.pad_bank = bs[0]; T.padKat = null; T.padGruppe = null; geaendert(); blattZu(); zeichnen();
  },
  padGruppeWahl(el) { T.padGruppe = T.padGruppe === el.dataset.v ? null : el.dataset.v; padBankBlatt(); },
  padBankLaden(el) { T.e.pad_bank = el.dataset.v; T.padKat = null; T.padGruppe = null; geaendert(); blattZu(); zeichnen(); },
  padBewerten(el) {
    const p = T.padBewPad; if (!p) return;
    const e = padBewE(p.k, p.name), was = el.dataset.v;
    if (was === "plus") { e.plus = Math.min(3, (e.plus | 0) + 1); delete e.minus; }
    else if (was === "fav") {                       // Favorit an/aus – ein Favorit ist nie ausgeblendet
      if (e.fav) { delete e.fav; delete e.fav_zeit; } else { e.fav = true; e.fav_zeit = Math.round(Date.now() / 10) / 100; delete e.weg; delete e.minus; }
    } else if (was === "weg") { e.weg = true; delete e.fav; delete e.fav_zeit; }
    else { delete e.plus; delete e.minus; delete e.weg; delete e.fav; delete e.fav_zeit; }
    padBewGeaendert(); blattZu(); zeichnen();
    melde({ plus: `„${p.name}“: Daumen hoch ${"★".repeat(e.plus | 0)} – gemerkt`, fav: e.fav ? `„${p.name}“ ist Favorit – Bank „${FAVORITEN}“` : `„${p.name}“ ist kein Favorit mehr`,
      weg: `„${p.name}“: Daumen runter – ausgeblendet · ☰ → „Ausgeblendete Pads wieder zeigen“ holt es zurück`, neutral: `„${p.name}“: zurückgesetzt` }[was], 2.5);
  },
  padAusgeblendet() { padAusgeblendetBlatt(); },
  verbannt() { verbanntBlatt(); },
  klangZulassen(el) {
    const r = py("klang_zulassen", T.p, el.dataset.v);
    tagebuchMerken(r.eintrag);
    if (r.geschmack) lagern("tekk.geschmack", r.geschmack);
    verbanntBlatt();
    melde(r.text, 2);
  },
  padZurueck(el) { const e = padBew().pads[el.dataset.v]; if (e) delete e.weg; padBewGeaendert(); padAusgeblendetBlatt(); zeichnen(); melde("wieder da", 1.2); },
  padBankWahl(el) { T.e.pad_bank = el.dataset.v; geaendert(); zeichnen(); },
  padBankSchritt(el) {                               // Bank vor/zurück – direkt über den Pads
    const b = padBaenke();
    T.e.pad_bank = b[(b.indexOf(padBank()) + (+el.dataset.v || 1) + b.length) % b.length];
    geaendert(); zeichnen();
  },
  wurfStaerke(el) { T.e.wurf_echo = +el.dataset.v; geaendert(); zeichnen(); },
  stimmFxBlatt() { stimmFxBlatt(); },
  wurfBpm(el) { const v = +el.dataset.v | 0; T.e.wurf_bpm = v; if (v > 0) T.e.wurf_bpm_fest = v; geaendert(); wurfBlatt(); },
  wurfBpmSchritt(el) {
    const v = Math.max(60, Math.min(280, (T.e.wurf_bpm_fest || Math.round(T.p.g.bpm)) + (+el.dataset.v | 0)));
    T.e.wurf_bpm_fest = v; T.e.wurf_bpm = v; geaendert(); wurfBlatt();
  },
  stimmFxWahl(el) { T.e.stimm_fx_wahl = +el.dataset.v || 1; T.e.stimm_fx_an = true; padSend(); geaendert(); zeichnen(); if (T.blatt === "stimmfx") stimmFxBlatt(); },
  stimmFxStWahl(el) { T.e.stimm_fx_st = +el.dataset.v; padSend(); geaendert(); zeichnen(); if (T.blatt === "stimmfx") stimmFxBlatt(); },
  stimmFxAn() { stimmFx(); T.e.stimm_fx_an = !T.e.stimm_fx_an; padSend(); geaendert(); zeichnen(); if (T.blatt === "stimmfx") stimmFxBlatt(); },
  padStimmen() { T.e.pad_stimmen = T.e.pad_stimmen === false; geaendert(); zeichnen(); },
  padWertWahl(el) { T.e[el.dataset.k] = +el.dataset.v; padSend(); geaendert(); zeichnen(); },
  livePads() { T.e.live_pads = T.e.live_pads === false; geaendert(); zeichnen(); },
  wurfkarte() { wurfkarte(); },
  uebUrteil(el) {
    const u = T.uebZuletzt, gut = el.dataset.v === "1";
    if (!u || u.bewertet === gut) return;
    u.bewertet = gut;
    tagebuchMerken(py("uebergang_bewerten", T.p, gut, u));
    melde(`Übergang „${u.name || u.art}“: ` + (gut ? "gut – gemerkt" : "nicht gut – gemerkt"), 2);
    blattZu();
  },
  ketteSpringen(el) { const i = +el.dataset.v, m = (T.p.kette || [])[i]; if (m != null) { musterWahl(m); ton({ c: "kette", an: ketteAn(), liste: T.p.kette, n: T.p.kette_n || [], pos: i, rest: (T.p.kette_n || [])[i] || 1 }); } },
  vonVorn() { T.ketteHalt = null; T.p.start_var = null; ton({ c: "play", an: 1, pos: 0 }); melde("Lied von vorn", 1.5); },
  ansicht(el) { blattZu(); T.ansicht = el.dataset.v; $("#mitte").scrollTop = 0; zeichnen(); $("#mitte").scrollTop = 0; },
  partyMusik(el) { T.e.party_musik = el.dataset.v === "1"; lagern("tekk.e", T.e); melde(T.e.party_musik ? "Ruhebild: Party, sobald Musik läuft – ohne Musik ruhig" : "Keine Party im Ruhebild (immer ruhig)", 2); menue(); },
  gansJoint(el) { T.e.gans_joint = el.dataset.v === "1"; lagern("tekk.e", T.e); menue(); },
  ruheJetzt() { tekkRuhe.jetzt(); },
  ruheNach(el) { T.e.ruhebild = +el.dataset.v; lagern("tekk.e", T.e); melde(+el.dataset.v ? `Ruhebild nach ${tekkRuhe.NAMEN[+el.dataset.v]} ohne Berührung` : "Kein Ruhebild", 2); menue(); },
  startSeite(el) { T.e.start_seite = el.dataset.v; lagern("tekk.e", T.e); melde(`Die App startet ab jetzt mit „${SEITEN_NAMEN[el.dataset.v]}“`, 2); menue(); },
  wuerfeln,
  ueberraschungen(v) {
    T.e.ueberraschungen = UEBERRASCHUNG_NAMEN[v] ? v : "selten";
    lager("tekk.e", T.e, true);
    try { py("ueberraschungen", ueberraschungen()); } catch (e) { /* älterer Würfel: kennt sie noch nicht */ }
    melde("Überraschungen: " + UEBERRASCHUNG_NAMEN[ueberraschungen()], 2);
    blattNeu();
  },
  gedaechtnisLeeren() {
    try { py("gedaechtnis_leeren"); } catch (e) { /* älterer Würfel: kein Gedächtnis */ }
    melde("Gedächtnis der letzten Würfe geleert", 2);
  },
  wurfBlatt, tempoBlatt, menue, bauenBlatt, schrittBlatt, blattZu,
  rueckgaengig() { if (zurueck()) { melde("Zurückgenommen", 1.5); blattNeu(); } else melde("Nichts zum Zurücknehmen", 1.5); },
  // ---- Radio (ab 1.72) ----
  radio() { Radio.umschalten(); geaendert(); },
  radioWeiter() { Radio.weiter(); },
  radioFest() { Radio.festhalten(); },
  radioGut() { Radio.bewerten(true); },
  radioRaus() { Radio.bewerten(false); },
  radioBehalten() { A.speichernNeu(); },               // der laufende Wurf wird gesichert (wie „Als neues speichern“)
  radioMin(el) { T.e.radio_min = +el.dataset.v | 0; geaendert(); if (Radio.an()) Radio.Z.faellig = Date.now() / 1000 + Radio.minuten() * 60; zeichnen(); },
  radioWann(el) { T.e.radio_wann = el.dataset.v; geaendert(); if (Radio.an()) { Radio.Z.faellig = Date.now() / 1000 + Radio.minuten() * 60; Radio.Z.faelligSeit = null; } zeichnen(); },
  radioTonart() { T.e.radio_tonart = !Radio.tonartHalten(); geaendert(); Radio.neuVorbereiten(); zeichnen(); },
  radioTempo() { T.e.radio_tempo = Radio.tempoArt() === "halten" ? "frei" : "halten"; geaendert(); Radio.neuVorbereiten(); zeichnen(); },
  radioNurGut() { T.e.radio_nur_gut = !Radio.nurGut(); geaendert(); Radio.neuVorbereiten(); zeichnen(); },
  radioSenderBlatt() { T.radioWahl = null; radioSenderBlatt(); },
  radioSender(el) { T.e.radio_sender = el.dataset.v; geaendert(); Radio.neuVorbereiten(); melde("Sender " + Radio.sender()[1], 2); T.radioWahl = null; radioSenderBlatt(); },
  radioSenderWeg(el) { Radio.senderLoeschen(el.dataset.v); geaendert(); melde("Sender entfernt", 2); radioSenderBlatt(); },
  radioStil(el) {
    T.radioWahl = T.radioWahl || new Set(Radio.sender()[2]);
    const st = el.dataset.v;
    if (T.radioWahl.has(st)) T.radioWahl.delete(st); else T.radioWahl.add(st);
    radioSenderBlatt();
  },
  radioSenderNeu() {
    const r = Radio.senderAnlegen([...(T.radioWahl || [])].filter((s) => (T.info.stile || []).includes(s)));
    if (!r) return melde("Erst Stile ankreuzen, dann den Sender anlegen", 3);
    geaendert(); Radio.neuVorbereiten();
    melde(`Sender „${r[1]}“ angelegt – er steht jetzt in der Liste`, 4);
    radioSenderBlatt();
  },
  stil(el) { T.e.stil = el.dataset.v; geaendert(); kopfZeichnen(); blattNeu(); },
  art(el) { T.e.art = el.dataset.v; geaendert(); kopfZeichnen(); blattNeu(); },
  imTakt() { T.e.im_takt = !T.e.im_takt; geaendert(); blattNeu(); },
  weich() { T.e.weich = T.e.weich === false; geaendert(); blattNeu(); },
  trackUrteil(el) {
    const teil = el.dataset.t, alt = trackUrteil(teil), neu = alt === +el.dataset.v ? 0 : +el.dataset.v;
    let r;
    try { r = py("track_bewerten", T.p, teil, alt, neu); } catch (e) { return melde("Das kann der Würfel dieser Fassung noch nicht", 2); }
    if (r.geschmack) lagern("tekk.geschmack", r.geschmack);
    tagebuchMerken(r.eintrag);
    if (!T.trackUrteil || T.trackUrteil.marke !== T.p.name + "|" + T.p.saat) T.trackUrteil = { marke: T.p.name + "|" + T.p.saat, urteile: {} };
    T.trackUrteil.urteile[teil] = neu;
    melde(r.text, 1.5);
    el.parentElement.querySelectorAll("button").forEach((b) => b.classList.toggle("an", +b.dataset.v === neu));   // nur die zwei Knöpfe ändern sich
  },
  wuerfelEinfluss() {
    T.e.wuerfel_bewertungen = !wuerfelEinfluss();
    try { py("einfluss", wuerfelEinfluss()); } catch (e) { /* älterer Würfel: kennt den Schalter noch nicht */ }
    lagern("tekk.e", T.e); blattNeu();
    melde(wuerfelEinfluss() ? "Bewertungen beeinflussen den Würfel" : "Der Würfel rollt ohne Bewertungen", 2);
  },
  teilenAn() { const s = teilenLesen(); s.an = !s.an; lagern("tekk.teilen", s); blattNeu(); },
  teilenJetzt() { bewertungenSenden(true); },
  liedLaenge(el) { T.e.lied_laenge = el.dataset.v; try { py("liedlaenge", el.dataset.v); } catch (e) { /* älterer Würfel */ } geaendert(); blattNeu(); melde("Liedlänge: " + el.dataset.v + " – ab dem nächsten Wurf", 2); },
  mehrDavon() { blattZu(); return Auslese.mehr(); },
  probehoeren() { T.e.probehoeren = Auslese.an() ? "aus" : "an"; geaendert(); blattNeu(); melde("Probehören: " + Auslese.text(), 2.5); },
  wurfUrteil(el) {
    const gut = el.dataset.v === "1", vorher = wurfUrteil();
    if (vorher === gut) return gut ? A.mehrDavon() : melde("Dieser Wurf ist schon bewertet", 1.5);     // nochmal + = Mehr davon
    const r = py("wurf_bewerten", T.p, gut, vorher);
    if (r.geschmack) lagern("tekk.geschmack", r.geschmack);
    tagebuchMerken(r.eintrag);
    T.wurfUrteil = { marke: T.p.name + "|" + T.p.saat, gut };
    melde(r.text, 3);
    if (gut) blattNeu(); else wuerfeln();
  },
  fest(el) {
    const t = +el.dataset.v, fest = new Set(T.p.fest || []);
    if (fest.has(t)) fest.delete(t); else fest.add(t);
    T.p.fest = [...fest].sort();
    geaendert();
    melde(T.p.spuren[t].name + (fest.has(t) ? " bleibt beim Würfeln" : " wird wieder mitgewürfelt"), 2);
    if (T.blatt) blattNeu(); else zeichnen();
  },
  // ---- Raster ----
  spur(el) { spurWahl(+el.dataset.v, el.dataset.hoeren ? true : !T.spielt); T.beruehrt = Date.now(); },
  seite(el) { T.seite = +el.dataset.v; T.beruehrt = Date.now(); zeichnen(); },
  stumm(el) { const t = +el.dataset.v, p = T.p.spuren[t].p; p.mute = p.mute ? 0 : 1; ton({ c: "p", t, k: T.PI.mute, v: p.mute }); geaendert(); zeichnen(); },
  solo(el) { T.solo ^= 1 << +el.dataset.v; ton({ c: "g", k: "solomask", v: T.solo }); zeichnen(); },
  alleLaut() { T.solo = 0; ton({ c: "g", k: "solomask", v: 0 }); T.p.spuren.forEach((sp, t) => { sp.p.mute = 0; ton({ c: "p", t, k: T.PI.mute, v: 0 }); }); geaendert(); zeichnen(); },
  musterLaenge(el) {
    const m = M(), neu = +el.dataset.v, alt = m.len;
    if (neu === alt) return;
    merken();
    if (neu > alt) for (const sp of m.spuren) for (let pos = alt; pos < neu; pos++) if (!sp[pos] && sp[pos % alt]) sp[pos] = sp[pos % alt].slice();   // beim Verlängern den Anfang wiederholen
    m.len = neu;
    musterSenden();
    zeichnen();
    blattNeu();
  },
  spurWuerfeln() { merken(); M().spuren[T.spur] = py("spur_wuerfeln", T.p, T.p.akt, T.spur); musterSenden([T.spur]); melde(T.p.spuren[T.spur].name + " neu gewürfelt", 1.5); neuZeigen(); },
  figur(el) {
    merken();
    const key = T.p.akt + ":" + T.spur, d = +el.dataset.v, n = py("figuren_anzahl", T.spur, istSynth());
    T.figurNr[key] = ((T.figurNr[key] == null ? (d > 0 ? -1 : 0) : T.figurNr[key]) + d + n) % n;
    const r = py("figur", T.p, T.p.akt, T.spur, T.figurNr[key]);
    M().spuren[T.spur] = r.spur; T.figurName[key] = r.name;
    musterSenden([T.spur]);
    neuZeigen();
  },
  drehen(el) { merken(); M().spuren[T.spur] = py("drehen", T.p, T.p.akt, T.spur, +el.dataset.v); musterSenden([T.spur]); neuZeigen(); },
  taktKopieren() { merken(); M().spuren[T.spur] = py("takt_kopieren", T.p, T.p.akt, T.spur); musterSenden([T.spur]); melde("Takt 1 auf alle Takte kopiert", 1.5); neuZeigen(); },
  bearbeiten() { bearbeitenSchalten(); },
  ketteHalten() { ketteHalten(); },
  halteVar(el) { bearbeitenVariation(+el.dataset.v); },
  kopieStart() { kopieStart(); },
  kopieArt() { if (T.kopie) { T.kopie.nurSpur = !T.kopie.nurSpur; zeichnen(); } },
  kopieAbbrechen() { if (T.kopie) { T.kopie = null; melde("Kopieren abgebrochen", 1.5); zeichnen(); } },
  kopieEinfuegen() { kopieEinfuegen(); },
  seiteFolgt() { T.e.folgen = !T.e.folgen; geaendert(); melde(T.e.folgen ? "Taktseite folgt dem Abspielen" : "Taktseite bleibt stehen", 1.5); zeichnen(); },
  spurLeeren() { merken(); M().spuren[T.spur] = new Array(NSTEP).fill(null); musterSenden([T.spur]); melde(T.p.spuren[T.spur].name + " geleert (↶ holt sie zurück)"); neuZeigen(); },
  // ---- Schritt ----
  schrittTon(el) { schrittFeld(1, +el.dataset.v); vorhoeren(T.spur, +el.dataset.v); blattNeu(); },
  schrittTonRel(el) { const s = M().spuren[T.spur][T.cur]; const n = grenze((s ? s[1] : 0) + +el.dataset.v, -48, 48); schrittFeld(1, n); vorhoeren(T.spur, n); blattNeu(); },
  schrittWirbel(el) { schrittFeld(4, +el.dataset.v); blattNeu(); },
  schrittSlide() { const s = M().spuren[T.spur][T.cur]; schrittFeld(5, s && s[5] ? 0 : 1); blattNeu(); },
  schrittLoeschen() { merken(); schrittSetzen(T.spur, T.cur, null); T.schmutzig = true; blattZu(); },
  schrittWeiter(el) {
    const sp = M().spuren[T.spur], ln = laenge(), d = +el.dataset.v;
    for (let i = 1; i <= ln; i++) { const pos = (T.cur + d * i + ln * 64) % ln; if (sp[pos]) { T.cur = pos; break; } }
    T.seite = (T.cur / 16) | 0;
    T.vorgabe = (sp[T.cur] || T.vorgabe).slice();
    zeichnen(); schrittBlatt();
  },
  // ---- Klang ----
  hoeren() { spurKlangLaden(T.spur, true); },
  regal() { regalBlatt(); },
  regalFach(el) { regalBlatt(+el.dataset.v); },
  klangNehmen(el) { klangNehmen(el.dataset.v, el); },
  typWechsel() {
    merken();
    const t = T.spur, p = T.p.spuren[t].p;
    p.typ = p.typ >= 0.5 ? 0 : 1;
    if (p.typ && p.cut > 0.9) Object.assign(p, { cut: 0.5, envmod: 0.4, decay: 0.4 });
    spurPlatz(t); spurSenden(t); spurKlangLaden(t, true);
    melde("Diese Spur ist jetzt ein " + (p.typ ? "Synth" : "Sample"), 1.5);
    zeichnen();
  },
  daumen(el) {
    const hoch = el.dataset.v === "1", t = el.dataset.t != null ? +el.dataset.t : T.spur, inKarte = el.dataset.t != null;
    if (!hoch) merken();
    const r = hoch ? py("daumen_hoch", T.p, t) : py("daumen_runter", T.p, t, T.e.stil);
    tagebuchMerken(r.eintrag);
    if (r.geschmack) lagern("tekk.geschmack", r.geschmack);
    if (r.spur) { T.p.spuren[t] = r.spur; spurPlatz(t); spurSenden(t); spurKlangLaden(t, !T.spielt && !inKarte); geaendert(); }
    if (r.p) { T.p = r.p; (r.befehle || []).map(wandeln).forEach(ton); geaendert(); }      // Synth-Sorte verbannt (Kern ab 1.46): der Bann gilt am ganzen Track
    melde(r.text + (r.spur || r.p ? " (↶ holt ihn zurück)" : ""), 3.5);
    if (inKarte) wurfkarte();
    zeichnen();
  },
  zweitKlang(el) {
    const gut = el.dataset.v === "1";
    if (!gut) merken();
    const r = py("zweit_klang_bewerten", T.p, gut, T.e.stil);
    tagebuchMerken(r.eintrag);
    if (r.geschmack) lagern("tekk.geschmack", r.geschmack);
    if (r.p) { T.p = r.p; (r.befehle || []).map(wandeln).forEach(ton); zweitKlangLaden(); geaendert(); }
    melde(r.text + (r.p ? " (↶ holt ihn zurück)" : ""), 3.5);
    zeichnen();
  },
  // ---- Mischer ----
  bank(el) { T.e.bank = el.dataset.v; geaendert(); zeichnen(); },
  szSpeichern() { T.szSpeichern = !T.szSpeichern; if (T.szSpeichern) melde("Jetzt eine Szene antippen – sie merkt sich, was gerade stumm ist", 3); zeichnen(); },
  szene(el) {
    const i = +el.dataset.v, p = T.p;
    if (T.szSpeichern) {
      p.szenen[i] = p.spuren.reduce((a, sp, t) => a | (sp.p.mute ? 1 << t : 0), 0);
      T.szSpeichern = false;
      geaendert();
      melde(`Szene ${i + 1} gespeichert`, 2);
    } else if (p.szenen[i] == null) return melde(`Szene ${i + 1} ist leer – erst Spuren stumm schalten, dann „Szene speichern“ und die Nummer antippen`, 4);
    else {
      p.spuren.forEach((sp, t) => { sp.p.mute = p.szenen[i] >> t & 1; });
      ton({ c: "szene", v: p.szenen[i] });
      geaendert();
      melde(`Szene ${i + 1}` + (T.spielt ? " – ab dem nächsten Takt" : ""), 1.5);
    }
    zeichnen();
  },
  // ---- Muster ----
  muster(el) { variationWaehlen(+el.dataset.v); },
  masterAn() { T.e.master_an = T.e.master_an === false; masterSenden(); geaendert(); blattNeu(); },
  klaengeStimmen() {                               // an/aus – wirkt sofort auf den laufenden Track (Stimmung der Sample-Spuren) und auf den nächsten Wurf
    T.e.klaenge_stimmen = T.e.klaenge_stimmen === false;
    try { py("klaenge_stimmen", T.e.klaenge_stimmen, T.p).forEach(([t, v]) => { T.p.spuren[t].p.tune = v; ton({ c: "p", t, k: T.PI.tune, v }); }); } catch (e) { /* älterer Würfel */ }
    geaendert(); blattNeu();
  },
  masterEinfach() { T.e.master_einfach = !T.e.master_einfach; masterSenden(); geaendert(); blattNeu(); },
  masterWert(el) { const k = el.dataset.k, v = el.dataset.v; T.e[k] = /^[0-9.]+$/.test(v) ? +v : v; masterSenden(); geaendert(); blattNeu(); },
  spielweise(el) {
    merken();
    const k = el.dataset.k, v = el.dataset.v;
    if (k === "methode") T.e.melodie_boegen = v; else if (k === "extras") T.e.extra_spuren = v; else if (k === "extra_db") T.e.extra_db = v | 0; else T.e.zweite_stimme = v;
    const a = py("spielweise", T.p, k === "methode" ? v : null, k === "zweit" ? v : null, k === "extras" ? v : null, k === "extra_db" ? v | 0 : null);
    T.p = a.p;
    a.befehle.map(wandeln).forEach(ton);
    zweitKlangLaden();
    if (k !== "extra_db") melde((k === "methode" ? "Melodie: " + spielmethodeText() : k === "extras" ? "Extra-Spuren: " + EXTRA_NAMEN[extraStufe()] : "Zweite Stimme: " + zweitText()) +
      (T.spielt ? (k === "extras" ? " – ab dem nächsten Takt" : " – ab dem Phrasenende") : ""), 2.5);
    geaendert();
    if (T.blatt === "wurfkarte") { const s = $("#blatt").scrollTop; wurfkarte(); $("#blatt").scrollTop = s; } else blattNeu();
  },
  extraSpur(el) {                                  // Extra-Spur an ⇄ aus · „raus“ = dieses Instrument nie wieder, sofort ein anderes
    merken();
    const r = py("extra_spur", T.p, +el.dataset.i, el.dataset.v);
    if (r.eintrag) tagebuchMerken(r.eintrag);
    if (r.geschmack) lagern("tekk.geschmack", r.geschmack);
    if (r.p) { T.p = r.p; (r.befehle || []).map(wandeln).forEach(ton); zweitKlangLaden(); geaendert(); }
    melde(r.text, 3);
    if (T.blatt === "wurfkarte") { const s = $("#blatt").scrollTop; wurfkarte(); $("#blatt").scrollTop = s; } else blattNeu();
  },
  regieEinst(el) { T.e[el.dataset.k] = el.dataset.v; if (el.dataset.k === "effekte" && el.dataset.v === "aus") ton({ c: "fx_aus" }); einstBefehle().forEach(ton); geaendert(); if (T.blatt === "wurfkarte") { const o = $("#blatt").scrollTop; wurfkarte(); $("#blatt").scrollTop = o; } else blattNeu(); },
  varEinst(el) { T.e[el.dataset.k] = el.dataset.v; geaendert(); blattNeu(); },
  musterKopie() {
    const frei = freierPlatz();
    if (frei < 0) return melde("Kein freier Platz – erst ein Muster leeren");
    merken();
    T.p.muster[frei] = kopie(M());
    musterSenden(null, frei);
    musterWahl(frei);
    melde(`Kopie liegt auf ${I().muster_namen[frei]}` + (T.spielt ? " – wird ab dem nächsten Takt gespielt" : ""));
  },
  variation() {
    const frei = freierPlatz();
    if (frei < 0) return melde("Kein freier Platz – erst ein Muster leeren");
    merken();
    T.varStaerke = ((T.varStaerke || 0) % 3) + 1;
    T.p.muster[frei] = py("variation", T.p, T.p.akt, T.varStaerke);
    musterSenden(null, frei);
    musterWahl(frei);
    melde(`Variation (${["leicht", "deutlich", "kräftig"][T.varStaerke - 1]}) liegt auf ${I().muster_namen[frei]} – nochmal tippen = stärker`, 4);
  },
  musterLeeren() { merken(); T.p.muster[T.p.akt] = leeresMuster(M().len); musterSenden(); melde("Muster geleert (↶ holt es zurück)"); zeichnen(); },
  autoLoeschen() { merken(); M().auto = {}; musterSenden(); melde("Aufgezeichnete Regler-Bewegungen dieses Musters gelöscht", 2.5); zeichnen(); },
  uebergang() {
    if (!T.spielt) return melde("Der Übergang braucht laufende Musik");
    if (T.z && T.z[42] > 0) { ton({ c: "uebergang" }); return melde("Übergang abgebrochen", 1.5); }
    const ziel = naechstesMuster();
    ton({ c: "uebergang", ziel });
    melde(`Übergang → ${I().muster_namen[ziel]} (anderes Muster antippen ändert das Ziel)`, 4);
  },
  lied() { T.e.lied = !T.e.lied; T.ketteHaelt = false; ketteSenden(); geaendert(); melde(T.e.lied ? (T.spielt ? "Lied-Kette an – das Lied läuft ab hier weiter" : "Lied-Kette an") : "Lied-Kette aus", 2); zeichnen(); },
  ketteDazu() { const p = T.p; p.kette = (p.kette || []).concat([p.akt]).slice(0, 32); p.kette_n = (p.kette_n || []).concat([2]).slice(0, 32); ketteSenden(); geaendert(); zeichnen(); },
  ketteTipp(el) { const p = T.p, i = +el.dataset.v, n = (p.kette_n || [])[i] || 1; p.kette_n[i] = { 1: 2, 2: 4, 4: 8 }[n] || 1; ketteSenden(); geaendert(); zeichnen(); },
  ketteWeg() { const p = T.p; merken(); p.kette.pop(); p.kette_n.length = p.kette.length; ketteSenden(); geaendert(); zeichnen(); },
  grundton(el) { tonartSetzen(+el.dataset.v, T.p.skala); },
  skala(el) { tonartSetzen(T.p.grundton, el.dataset.v); },
  akkN(el) { T.p.akkorde.n = +el.dataset.v; akkordeSenden(); },
  akk(el) {
    const ak = T.p.akkorde, i = +el.dataset.v;
    ak.stufen[i] = grenze(py("skala_schritt", ak.stufen[i], T.p.skala, +el.dataset.d), -24, 24);
    akkordeSenden();
  },
  akkDauer(el) { T.p.akkorde.schritte = +el.dataset.v; akkordeSenden(); },
  autofill(el) { T.e.autofill = +el.dataset.v; ton({ c: "autofill", n: T.e.autofill }); geaendert(); zeichnen(); },
  akzente(el) { T.e.akzente = el.dataset.v === "1"; ton({ c: "akzente", an: T.e.akzente }); geaendert(); zeichnen(); },
  // ---- Live ----
  xyZiel(el) { T.e.xy = el.dataset.v; geaendert(); zeichnen(); },
  halten() { T.e.halten = !T.e.halten; if (!T.e.halten) liveAus(); geaendert(); zeichnen(); },
  stotter(el) { T.e.stotter = +el.dataset.v; geaendert(); zeichnen(); },
  // ---- Tempo ----
  bpm(el) { globAendern("bpm", T.p.g.bpm + +el.dataset.v); kopfZeichnen(); blattNeu(); },
  tippen,
  metronom() { T.e.metronom = !T.e.metronom; ton({ c: "g", k: "metro", v: T.e.metronom ? 1 : 0 }); geaendert(); blattNeu(); },
  // ---- Menü ----
  speichern() { const n = projektSpeichern(false); melde(n ? `Gespeichert als „${n}“` : "Speichern geht nicht – der Speicher der App ist voll", 3); kopfZeichnen(); blattNeu(); },
  speichernNeu() { const n = projektSpeichern(true); melde(n ? `Gespeichert als „${n}“` : "Speichern geht nicht – der Speicher der App ist voll", 3); kopfZeichnen(); blattNeu(); },
  neu() { merken(); T.p = py("neu"); T.cur = T.seite = 0; allesSenden(); melde("Leeres Projekt (↶ holt das alte zurück)", 3); blattZu(); },
  laden(el) { if (projektLaden(el.dataset.v)) { melde(`„${el.dataset.v}“ geladen`); blattZu(); } },
  loeschen(el) { projektLoeschen(el.dataset.v); melde("Gelöscht – „Gelöschtes zurückholen“ bringt es wieder", 3); blattNeu(); },
  zurueckholen() { const n = projektZurueckholen(); if (n) melde(`„${n}“ ist wieder da`); blattNeu(); },
  werk(el) { merken(); T.p = py("werk", el.dataset.v); T.cur = T.seite = 0; allesSenden(T.e.im_takt && T.spielt); melde(`„${el.dataset.v}“ · ${Math.round(T.p.g.bpm)} BPM · ${tonartText()}`, 3); blattZu(); },
  folgen() { T.e.folgen = !T.e.folgen; geaendert(); blattNeu(); },
  webSuchen() {
    if (!webApp.reg) return melde("Der Offline-Speicher ist in diesem Browser nicht verfügbar", 3);
    webApp.stand = "Suche …"; blattNeu();
    webApp.reg.update().then(() => { if (!webApp.neu && !webApp.reg.installing) { webApp.stand = "aktuell"; blattAuffrischen(); } })
      .catch(() => { webApp.stand = "Kein Netz – die App läuft trotzdem"; blattAuffrischen(); });
  },
  webNeu() { location.reload(); },
  updateSuchen() { Android.updateSuchen(); },
  updateStarten() { Android.updateStarten(); },
  downloadsOeffnen() { if (Android.downloadsOeffnen) Android.downloadsOeffnen(); else melde("Bitte in „Downloads“ nachsehen", 3); },
  updateAufraeumen() { Android.updateAufraeumen(); melde("Alte Installationsdateien gelöscht", 2); },
  updateEin(el) { const u = T.upd || {}; Android.updateEinstellen(el.dataset.v, !u[el.dataset.v]); },
  exportieren() {
    const text = projektText(), name = (T.p.datei || T.p.name || "Tekk").replace(/[\\/:*?"<>|]/g, " ") + ".json";
    if (window.Android && Android.speichern) return Android.speichern(name, text);
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: "application/json" }));
    a.download = name;
    a.click();
  },
  importieren() { if (window.Android && Android.oeffnen) Android.oeffnen(); else $("#datei").click(); },
};
function neuZeigen() { if (T.ansicht === "raster") { rasterZellen(); if (T.blatt) blattNeu(); else if (!breit()) zeichnen(); } else zeichnen(); }
function tonartSetzen(grundton, skala) {
  merken();
  const r = py("tonart", T.p, grundton, skala);
  T.p.grundton = r.grundton; T.p.skala = r.skala;
  for (const mi in r.muster) T.p.muster[+mi] = r.muster[mi];
  allesSenden();
  melde("Tonart " + tonartText(), 1.5);
}
function akkordeSenden() { py("befehle_akkorde", T.p).forEach(ton); geaendert(); zeichnen(); }

window.tekkImport = function (text) {             // die Android-Hülle reicht eine geöffnete Datei herein
  if (!kernDa()) return melde("Einen Moment – der Würfel lädt noch", 2.5);
  try { projektAusText(text); melde("Projekt geladen"); blattZu(); } catch (e) { melde("Das ist kein Projekt der Tekk-Maschine", 3); }
};
window.tekkGesichert = function (ok) { melde(ok ? "Datei gesichert" : "Die Datei ließ sich nicht schreiben", 2.5); };
window.tekkZurueck = function () {                // Zurück-Taste des Handys: Blatt zu, sonst zum Raster; erst dann verlässt sie die App
  if (blattZu()) return true;
  if (T.ansicht !== "raster") { T.ansicht = "raster"; zeichnen(); return true; }
  return false;
};

// ------------------------------------------------------------------------------------------------ Finger
// Jeder Finger wird für sich geführt (Map: Finger → was er gerade tut). So gehen mehrere Dinge zugleich: Filter-Feld halten
// und dabei Muster wechseln, zwei Regler ziehen, Flächen halten und würfeln. Auch Knöpfe ([data-a]) lösen hier beim Loslassen
// aus – ein „click“ gibt es vom Browser nur für den ersten Finger; der zweite bliebe sonst ohne Wirkung.
let letzterTipp = { el: null, zeit: 0 }, fingerTipp = 0;
const zuege = new Map();                           // Finger → Zug (Filter-Feld, Regler) oder angetippter Knopf
const gehalten = new Map();                        // Finger → gehaltene Live-Fläche
const padHalt = { id: null, uhr: 0 };              // Finger auf einem Pad: nach 2 s geht das Bewertungsfeld auf
/* Zieht gerade ein Finger an einem Regler? Regie und Übergang holen sich den ganzen Track dann nicht bei jeder Bewegung
   (kern.js) – das hat auf dem Handy den Haupt-Faden belegt. Abgeleitet statt gezählt: ein verlorener Finger (Loslassen kam
   nie an, zuege wird dann irgendwann geleert) kann die Antwort nicht dauerhaft auf „ja“ stehen lassen. */
window.reglerZieht = function () {
  const jetzt = Date.now();
  for (const z of zuege.values()) if (z.r && jetzt - z.zeit < 3000) return true;
  return false;
};
/* Schneller Start: die Oberfläche steht, bevor der Würfel (Python) geladen ist. Bis dahin gehen Play/Stop und die Seiten; alles
   andere wird hier – ganz vorn, bevor irgendein anderer Teil die Berührung sieht – abgefangen. Ein Tipp auf den Würfel wird
   gemerkt und ausgeführt, sobald er da ist; Play wartet, bis der Klang-Kern die Klänge des Tracks hat. */
const OHNE_KERN = { spiel: 1, ansicht: 1 };
let sperrHinweis = 0;
function kernSperre(e) {
  if (kernDa() || !T.p) return;
  const el = e.target && e.target.closest ? e.target.closest("[data-a]") : null, a = el ? el.dataset.a : "";
  if (OHNE_KERN[a]) return;
  e.stopImmediatePropagation();
  if (e.type !== "pointerdown") return;
  try { if (ctx && ctx.state !== "running") ctx.resume(); } catch (f) { /* egal */ }
  if (a === "wuerfeln") { T.wurfWartet = true; document.body.classList.add("wurf-wartet"); melde("Der Würfel lädt noch – der neue Track kommt gleich", 3); return; }
  if (Date.now() - sperrHinweis > 1500) { sperrHinweis = Date.now(); melde("Einen Moment – der Würfel lädt noch. Play und die Seiten gehen schon.", 2.5); }
}
for (const art of ["pointerdown", "pointermove", "pointerup", "pointercancel", "click"]) window.addEventListener(art, kernSperre, true);
window.kernFortschritt = (anteil) => { const b = $("#kernlade i"); if (b) b.style.width = Math.round(anteil * 100) + "%"; };
window.tonBereitMelden = () => {                   // der Klang-Kern hat den Track: ein gemerktes Play jetzt ausführen
  startMarke("bedienbar");
  if (T.spielWartet) { T.spielWartet = false; $("#spiel").classList.remove("wartet"); A.spiel(); }
};
function aktion(el, e) {
  const f = A[el.dataset.a];
  if (!f) return;
  if (el.dataset.a === "spiel" && !tonDa()) {       // Play, bevor der Klang-Kern bereit ist: merken (nochmal tippen = doch nicht)
    T.spielWartet = !T.spielWartet;
    $("#spiel").classList.toggle("wartet", T.spielWartet);
    return;
  }
  try { f(el, e); } catch (fehler) { console.error(fehler); melde("Das ging schief: " + (fehler && fehler.message || fehler), 4); }
}
document.addEventListener("pointerdown", (e) => {
  if (!T.p) return;
  const fx = e.target.closest("[data-fx]");
  if (fx) {                                        // FX: antippen = an/aus (beim Loslassen) · 0,5 s halten = Einstellungen
    T.fxDruck = { id: e.pointerId, uhr: setTimeout(() => { T.fxDruck = null; stimmFxBlatt(); }, 500) };
    return;
  }
  const pd = e.target.closest("[data-pad]");
  if (pd) {                                        // Pads: schon beim Berühren, nicht erst beim Loslassen; 2 s halten = bewerten
    padSpielen(+pd.dataset.pad);
    clearTimeout(padHalt.uhr);
    padHalt.id = e.pointerId;
    padHalt.uhr = setTimeout(() => { padHalt.id = null; padBewertBlatt(+pd.dataset.pad); }, 2000);
    pd.classList.add("blitz"); setTimeout(() => pd.classList.remove("blitz"), 200);
    return;
  }
  if (T.ansicht === "raster" && e.target.closest("#mitte")) T.beruehrt = Date.now();   // wer im Raster tippt, dem springt die Seite nicht weg
  if (zuege.size > 12) zuege.clear();              // verlorene Finger (Loslassen kam nie an) nicht ewig mitschleppen
  const h = e.target.closest("[data-h]");
  if (h) {
    const name = h.dataset.h;
    if (T.e.halten) liveSetzen(name, !T.live[name]);
    else { gehalten.set(e.pointerId, name); liveSetzen(name, true); }
    return;
  }
  if (e.target.closest("#xy")) { zuege.set(e.pointerId, { xy: true }); xyZug(e); return; }
  if (malStart(e)) return;
  const el = e.target.closest(".rg, .fd");
  if (el) {
    const r = reglerInfo(el.dataset.r);
    if (!r) return;
    const zug = { el, r, x: e.clientX, y: e.clientY, zeit: Date.now(), senk: el.classList.contains("fd"), aktiv: false, start: r.wert, kasten: el.getBoundingClientRect() };
    zuege.set(e.pointerId, zug);
    if (zug.senk) { zug.aktiv = true; el.classList.add("zieht"); }
    return;
  }
  const k = e.pointerType !== "mouse" && e.target.id !== "blatt-grund" && e.target.closest("[data-a]");
  if (k) zuege.set(e.pointerId, { knopf: k, x: e.clientX, y: e.clientY });
});
document.addEventListener("pointermove", (e) => {
  if (mal && e.pointerId === mal.id) return malZug(e);
  const zug = zuege.get(e.pointerId);
  if (!zug) return;
  if (zug.xy) return xyZug(e);
  if (zug.knopf) { if (Math.abs(e.clientX - zug.x) > 12 || Math.abs(e.clientY - zug.y) > 12) zuege.delete(e.pointerId); return; }   // gewischt (Blatt rollen): kein Tipp
  const r = zug.r, dx = e.clientX - zug.x, dy = e.clientY - zug.y;
  if (zug.senk) {
    const v = r.setz(zug.start + (-dy / Math.max(60, zug.kasten.height)) * (r.max - r.min));
    return reglerZeigen(zug.el, r, v);
  }
  if (!zug.aktiv) {
    if (Math.abs(dx) < 8 || Math.abs(dx) < Math.abs(dy)) return;
    zug.aktiv = true;
    zug.el.classList.add("zieht");
    try { zug.el.setPointerCapture(e.pointerId); } catch (f) { /* egal */ }
  }
  const v = r.setz(r.min + grenze((e.clientX - zug.kasten.left) / zug.kasten.width, 0, 1) * (r.max - r.min));
  reglerZeigen(zug.el, r, v);
  if (r.nach) r.nach();
});
function fingerWeg(e) {
  if (T.fxDruck && T.fxDruck.id === e.pointerId) {           // kurz getippt: an/aus
    clearTimeout(T.fxDruck.uhr); T.fxDruck = null;
    if (e.type !== "pointercancel") { stimmFx(); T.e.stimm_fx_an = !T.e.stimm_fx_an; padSend(); geaendert(); fxChipZeigen(); }
  }
  if (padHalt.id === e.pointerId) { clearTimeout(padHalt.uhr); padHalt.id = null; }
  if (gehalten.has(e.pointerId)) { liveSetzen(gehalten.get(e.pointerId), false); gehalten.delete(e.pointerId); }
  if (mal && e.pointerId === mal.id) return malEnde(e);
  const z = zuege.get(e.pointerId);
  if (!z) return;
  zuege.delete(e.pointerId);
  if (z.xy) { if (![...zuege.values()].some((x) => x.xy)) xyZug(e, true); return; }
  if (z.knopf) {
    if (e.type !== "pointerup" || !T.p) return;
    const el = z.knopf.isConnected ? z.knopf : null;           // (wurde inzwischen neu gezeichnet: der Knopf an derselben Stelle)
    const ziel = el || (document.elementFromPoint(e.clientX, e.clientY) || document.body).closest("[data-a]");
    if (!ziel || (!el && ziel.dataset.a !== z.knopf.dataset.a)) return;
    fingerTipp = Date.now();
    return aktion(ziel, e);
  }
  z.el.classList.remove("zieht");
  const r = z.r;
  if (!z.senk && !z.aktiv && e.type === "pointerup" && Math.abs(e.clientX - z.x) < 8 && Math.abs(e.clientY - z.y) < 8) {
    const jetzt = Date.now(), doppelt = letzterTipp.id === z.el.dataset.r && jetzt - letzterTipp.zeit < 350;
    letzterTipp = { id: z.el.dataset.r, zeit: jetzt };
    const v = r.setz(doppelt && r.std != null ? r.std : r.min + grenze((e.clientX - z.kasten.left) / z.kasten.width, 0, 1) * (r.max - r.min));
    reglerZeigen(z.el, r, v);
    if (r.nach) r.nach();
  } else if (z.senk && Math.abs(e.clientY - z.y) < 5) {
    const jetzt = Date.now(), doppelt = letzterTipp.id === z.el.dataset.r && jetzt - letzterTipp.zeit < 350;
    letzterTipp = { id: z.el.dataset.r, zeit: jetzt };
    if (doppelt && r.std != null) reglerZeigen(z.el, r, r.setz(r.std));
  }
}
document.addEventListener("pointerup", fingerWeg);
document.addEventListener("pointercancel", fingerWeg);
document.addEventListener("click", (e) => {
  if (!T.p) return;
  if (Date.now() - fingerTipp < 600) return;       // diesen Tipp hat der Finger oben schon ausgelöst (er darf ein eben geöffnetes Blatt nicht gleich wieder schließen)
  if (e.target.id === "blatt-grund") return void blattZu();
  const el = e.target.closest("[data-a]");
  if (el) aktion(el, e);
});
document.addEventListener("contextmenu", (e) => e.preventDefault());
window.addEventListener("resize", () => { if (T.p) zeichnen(); });
$("#datei").addEventListener("change", (e) => {
  const f = e.target.files[0];
  if (f) f.text().then(window.tekkImport);
  e.target.value = "";
});

// ------------------------------------------------------------------------------------------------ Start
/* Das erste Bild: sobald ein Track da ist (gemerkter Stand – lange vor dem Würfel – oder, ohne ihn, nach dem Laden). */
function ersteAnsicht() {
  try { zeichnen(); } catch (e) { console.warn("Der gemerkte Stand lässt sich nicht zeichnen:", e); if (window.gansSpaeter) window.gansSpaeter(); document.documentElement.classList.remove("sofort"); return false; }
  const s = $("#start");
  if (s) s.remove();
  startMarke("bild");
  if (!kernDa()) { document.body.classList.add("kernfehlt"); $("#kernlade").hidden = false; }
  return true;
}
function startText() {                             // „Start: Bild 0,4 s · Play 0,9 s · Würfel 2,7 s …“ – fürs Menü (ganz unten) und den Bericht
  const st = window.tekkStart || { marken: {} }, m = st.marken, s = (n) => (m[n] == null ? "–" : (m[n] / 1000).toFixed(1).replace(".", ",") + " s");
  const h = st.huelle ? ` · Hülle ${((st.huelle.prozess || 0) / 1000).toFixed(1).replace(".", ",")} s vor der Seite` : "";
  return `Start: Bild ${s("bild")} · Play ${s("ton_moeglich")} · Würfel ${s("wuerfel_da")} · alle Klänge ${s("klaenge_alle")}${h} · ${st.weg || "?"} · Würfel: ${st.wuerfel || "lädt"}`;
}
function startPhasen() {                           // alle Marken der Reihe nach, in Millisekunden seit dem Öffnen der Seite
  const m = (window.tekkStart || { marken: {} }).marken;
  return Object.keys(m).sort((a, b) => m[a] - m[b]).map((n) => n + " " + m[n]).join(" · ");
}
window.startText = startText;
starten((text, anteil) => {
  if (!$("#start")) return;                          // (die Lade-Seite ist schon weg: den Fortschritt zeigt der Streifen)
  if (window.gansFortschritt) window.gansFortschritt(text, anteil);           // Gans und Balken zeichnet gans.js
  else { $("#start-text").textContent = text + " …"; $("#start-stand").style.width = Math.round(anteil * 100) + "%"; }
}, ersteAnsicht).then(() => {
  document.body.classList.remove("kernfehlt", "wurf-wartet");
  const streifen = $("#kernlade");
  if (streifen) { streifen.classList.add("fertig"); setTimeout(() => streifen.remove(), 400); }
  if ($("#start")) ersteAnsicht(); else zeichnen();   // jetzt mit allem, was der Würfel weiß (Urteile, Pads)
  startMarke("fertig");
  window.tekkBereit = true;
  if (T.wurfWartet) { T.wurfWartet = false; A.wuerfeln(); }   // der gemerkte Tipp auf den Würfel
  webAppStarten();
  const u = updateStand();
  if (u) window.tekkUpdate(u);
}).catch((e) => {
  console.error(e);
  window.tekkFehler = String(e && e.stack || e);
  const text = "Die Tekk-Maschine startet nicht: " + (e && e.message || e) + " – hilft meist: im Play Store „Android System WebView“ (und Chrome) aktualisieren.";
  if (!$("#start")) { const sp = $("#kernlade span"); if (sp) sp.textContent = "Der Würfel startet nicht"; return melde(text, 30); }
  $("#start-text").dataset.fehler = "1";
  if (window.gansFehler) window.gansFehler();
  $("#start-text").textContent = text;
});
