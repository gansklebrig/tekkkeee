/* Tekk-Maschine für Android – Radio (ab 1.72, wie am Zynthian ab 1.66).
 *
 * Die App spielt einen Wurf und würfelt in groben Abständen von selbst den nächsten – hinüber geht es mit denselben
 * Übergängen wie beim Würfeln von Hand (wechsel.py im Würfel). Eine Stunde Musik zum Dazuspielen, ohne etwas anzufassen.
 *
 *   Zeitgeber    – Radio.takt(z) läuft im Bildtakt mit (kein eigener Zeitgeber, kein Faden). Er entscheidet nur, WANN
 *                  gewechselt wird: nach Zeit, am Ende des laufenden Liedteils (Grundwert) oder nach einem vollen
 *                  Ketten-Durchlauf.
 *   Vorbereiten  – ein Wurf zu rechnen dauert mehrere Sekunden. Python läuft hier im selben Faden wie die Oberfläche,
 *                  einen Hintergrund-Faden gibt es nicht; deshalb wird der nächste Wurf VORLAUF_S vor dem Wechsel
 *                  gerechnet – zu einem Zeitpunkt, den wir selbst wählen, und nie im Augenblick des Übergangs. Der Ton
 *                  läuft dabei weiter: er wird im AudioWorklet gerechnet, nicht hier. Scheitert der Wurf, spielt der
 *                  laufende Track einfach weiter und es wird beim nächsten Mal erneut versucht.
 *   Sender       – eine Stilauswahl mit Namen. Feste und eigene (Stile ankreuzen, den Namen vergibt die App).
 *
 * Einstellungen liegen wie alles andere in T.e (radio_sender, radio_min, radio_wann, radio_tonart, radio_tempo,
 * radio_nur_gut, radio_eigene) und sind mit der Zynthian-Fassung namensgleich.
 */
"use strict";

const Radio = (() => {
  const VORLAUF_S = 50;                              // so lange vor dem Wechsel wird der nächste Wurf gerechnet
  const SPAET_S = 90;                                // so lange darf auf die musikalisch passende Stelle gewartet werden
  const MINUTEN = [3, 5, 8, 12, 20];
  const WANN = ["teil", "zeit", "kette"];
  const WANN_TEXT = { teil: "am Ende des Liedteils", zeit: "genau nach der Zeit", kette: "nach jedem Ketten-Durchlauf" };
  const TEMPO_TEXT = { halten: "bleibt wie jetzt", frei: "jeder Wurf bringt sein eigenes" };
  const SENDER = [
    ["alles", "Alles", []],
    ["darkpsy", "Dark Psy · Psycore · Tekk", ["Dark Psy", "Psycore", "Tekk"]],
    ["psy", "Psy", ["Psytrance", "Psy-Bounce", "Dark Psy", "Psycore", "Hi-Tech"]],
    ["tekk", "Tekk", ["Tekk", "Hardtekk", "Techno", "Acid"]],
    ["ruhig", "Ruhig", ["Ambient-Techno", "Downtempo", "Dub", "Dub-Techno", "Synthwave", "Darkwave"]],
    ["beat", "Beat", ["Hip-Hop", "Dubstep", "Glitch-Hop"]],
  ];

  const Z = { an: false, seit: 0, faellig: 0, faelligSeit: null, fest: false, naechster: null, rechnet: false,
              wuerfe: 0, ketteRunden: 0, kettePos: -1, fehler: 0, letzterStil: "", gen: 0 };

  // ---------------------------------------------------------------- Einstellungen
  function minuten() { const v = T.e.radio_min | 0; return MINUTEN.includes(v) ? v : 5; }
  function wann() { return WANN.includes(T.e.radio_wann) ? T.e.radio_wann : "teil"; }
  function tempoArt() { return T.e.radio_tempo === "frei" ? "frei" : "halten"; }
  function tonartHalten() { return T.e.radio_tonart !== false; }
  function nurGut() { return !!T.e.radio_nur_gut; }

  // ---------------------------------------------------------------- Sender
  function eigene() {
    return (T.e.radio_eigene || []).filter((x) => x && x.name && Array.isArray(x.stile))
      .slice(0, 12).map((x) => ["eigen:" + x.name, String(x.name), x.stile.map(String)]);
  }
  function liste() { return SENDER.concat(eigene()); }
  function sender(k) {
    const s = k == null ? (T.e.radio_sender || "alles") : k;
    return liste().find((x) => x[0] === s) || SENDER[0];
  }
  function senderWeiter(d) {
    const alle = liste();
    let i = alle.findIndex((x) => x[0] === (T.e.radio_sender || "alles"));
    if (i < 0) i = 0;
    T.e.radio_sender = alle[(i + (d > 0 ? 1 : alle.length - 1)) % alle.length][0];
    neuVorbereiten();
    return sender();
  }
  function stileDesSenders(k) {
    const alle = (T.info && T.info.stile) || [];
    const st = sender(k)[2].filter((s) => alle.includes(s));
    return st.length ? st : alle.slice();
  }
  function nameErfinden(stile) {
    let name = stile.slice(0, 3).join(" · ") + (stile.length > 3 ? " …" : "");
    if (!name) name = "Sender";
    const namen = liste().map((x) => x[1]);
    if (!namen.includes(name)) return name;
    for (let i = 2; i < 40; i++) if (!namen.includes(name + " " + i)) return name + " " + i;
    return name + " " + (Date.now() % 1000);
  }
  function senderAnlegen(stile) {
    stile = (stile || []).filter(Boolean);
    if (!stile.length) return null;
    const gleich = eigene().find((x) => x[2].slice().sort().join("|") === stile.slice().sort().join("|"));
    if (gleich) { T.e.radio_sender = gleich[0]; return gleich; }   // gibt es schon: wiederfinden statt doppelt anlegen
    const name = nameErfinden(stile);
    T.e.radio_eigene = (T.e.radio_eigene || []).slice(0, 11).concat([{ name, stile: stile.slice() }]);
    T.e.radio_sender = "eigen:" + name;
    return ["eigen:" + name, name, stile.slice()];
  }
  function senderLoeschen(k) {
    if (!String(k).startsWith("eigen:")) return false;
    const name = String(k).slice(6);
    T.e.radio_eigene = (T.e.radio_eigene || []).filter((x) => !(x && x.name === name));
    if (T.e.radio_sender === k) T.e.radio_sender = "alles";
    return true;
  }

  // ---------------------------------------------------------------- An, aus, festhalten
  function an() { return !!Z.an; }

  /* Der Zeitgeber hängt am Bildtakt des Klang-Kerns (window.takt). Steht der Ton-Faden einmal still – die Seite lag im
     Hintergrund, der Browser hat den AudioContext angehalten –, liefe die Uhr des Radios nicht weiter. Darum einmal je
     Sekunde ein zweiter, sehr billiger Anstoß; er läuft nur, solange das Radio an ist. */
  let uhr = null;
  function uhrAn() { if (uhr == null) uhr = setInterval(() => { try { takt(T.z); } catch (e) { console.warn("Radio:", e); } }, 1000); }
  function uhrAus() { if (uhr != null) { clearInterval(uhr); uhr = null; } }

  function starten(stumm) {
    Z.an = true; Z.fest = false; Z.faelligSeit = null; Z.ketteRunden = 0;
    Z.seit = Date.now() / 1000;
    Z.faellig = Z.seit + minuten() * 60;
    Z.kettePos = T.z ? (T.z[47] | 0) : -1;
    Z.letzterStil = (T.p && T.p.stil) || "";
    uhrAn();
    vorbereiten();
    if (!stumm && window.melde) melde(`Radio an · Sender ${sender()[1]} · neuer Wurf ${WANN_TEXT[wann()]}` + (wann() !== "kette" ? ` (alle ${minuten()} min)` : ""), 4);
  }
  function aus(stumm) {
    Z.an = false; Z.naechster = null; Z.faelligSeit = null; Z.fest = false;
    uhrAus();
    if (!stumm && window.melde) melde("Radio aus – der laufende Track bleibt", 2.5);
  }
  function umschalten() { if (an()) aus(); else starten(); if (window.radioNeu) radioNeu(); }
  function festhalten() {
    Z.fest = !Z.fest;
    if (!Z.fest) { Z.seit = Date.now() / 1000; Z.faellig = Z.seit + minuten() * 60; Z.faelligSeit = null; }
    if (window.melde) melde(Z.fest ? "Wurf festgehalten – das Radio schaltet nicht weiter" : "Wurf freigegeben – das Radio läuft weiter", 2.5);
    if (window.radioNeu) radioNeu();
  }
  function rest() {
    if (!Z.an || Z.fest || wann() === "kette") return null;
    return Math.max(0, Z.faellig - Date.now() / 1000);
  }
  function restText() {
    if (!Z.an) return "aus";
    if (Z.fest) return "festgehalten";
    if (wann() === "kette") return "am Ende des Durchlaufs";
    if (Z.faelligSeit != null) return "gleich – am Ende des Liedteils";
    const r = rest();
    return r == null ? "–" : `${Math.floor(r / 60)}:${String(Math.floor(r % 60)).padStart(2, "0")}`;
  }
  function naechsterText() {
    if (Z.naechster) { const n = Z.naechster; return `${n.name} · ${n.stil} · ${n.art} · ${Math.round(n.bpm)} BPM · ${n.tonart}`; }
    return Z.rechnet ? "wird vorbereitet …" : "kommt gleich";
  }

  // ---------------------------------------------------------------- Vorbereiten
  function stilWaehlen() {
    const st = stileDesSenders();
    const frei = st.filter((s) => s !== Z.letzterStil);
    const w = frei.length ? frei : st;
    return w[Math.floor(Math.random() * w.length)];
  }
  function neuVorbereiten() { Z.gen++; Z.naechster = null; if (Z.an) vorbereiten(); }

  function vorbereiten(zwingen) {
    if (Z.rechnet || (Z.naechster && !zwingen)) return;
    if (!window.py || !T.p || !T.info) return;
    Z.rechnet = true;
    const gen = Z.gen;
    if (window.radioNeu) radioNeu();
    // erst das nächste Bild abwarten (damit „wird vorbereitet …“ wirklich zu sehen ist), dann rechnen
    setTimeout(async () => {
      try {
        if (!(await auslesen(gen))) bauen(gen);
      } catch (e) {
        console.warn("Radio: Wurf gescheitert:", e);
        Z.naechster = null; Z.fehler++;
      } finally {
        Z.rechnet = false;
        if (window.radioNeu) radioNeu();
      }
    }, 60);
  }

  /* Probehören (ab 1.82): Der zweite Würfel im eigenen Faden sucht den besten aus mehreren – hier steht nichts. → gelungen? */
  async function auslesen(gen) {
    if (!window.Auslese || !Auslese.an() || !Auslese.kann()) return false;
    const { alt, stil, art, grundton, skala, bpm } = vorgaben();
    const b = await Auslese.rechnen(Auslese.auftrag(stil, art, bpm || 0, grundton, skala), alt);
    if (!b) return false;
    if (gen !== Z.gen) { if (Z.an) setTimeout(() => vorbereiten(), 100); return true; }
    if (nurGut() && b.werte.geschmack < 0.5) return false;
    ablegen(b.projekt, stil, art, grundton, skala);
    return true;
  }
  function ablegen(p, stil, art, grundton, skala) {
    Z.naechster = { projekt: p, stil, art, grundton, skala, name: p.name || "Track", bpm: +p.g.bpm,
                    tonart: (T.info.noten[(p.grundton | 0) % 12] + " " + (p.skala || "Moll")),
                    charakter: p.charakter || "", form: p.form || "" };
    Z.fehler = 0;
  }
  function vorgaben() {
    const alt = T.p, stil = stilWaehlen();
    const art = T.e.art || "Gemischt";
    let grundton = null, skala = null;
    if (tonartHalten()) { grundton = alt.grundton | 0; skala = alt.skala || null; }
    else {
      try { const t = py("naechste_tonart", alt.grundton | 0, alt.skala || "Moll", stil, art); grundton = t[0]; skala = t[1]; }
      catch (e) { grundton = null; skala = null; }
    }
    const bpm = tempoArt() === "halten" ? +alt.g.bpm : (wurfBpmZiel(alt) || 0);
    return { alt, stil, art, grundton, skala, bpm };
  }
  function bauen(gen) {
    const { alt, stil, art, grundton, skala, bpm } = vorgaben();
    let p = null, bestes = null;
    const versuche = nurGut() ? 3 : 1;
    for (let i = 0; i < versuche; i++) {
      p = py("wuerfeln", alt, stil, art, bpm || 0, T.e.melodie_boegen || "bogen", T.e.zweite_stimme || "drop", grundton, skala, T.e.extra_spuren || "voll", T.e.extra_db | 0);
      if (!nurGut()) break;
      let w = 0;
      try { w = +py("radio_punkte", p); } catch (e) { w = 0; }
      if (!bestes || w > bestes[1]) bestes = [p, w];
      if (w >= 0) { bestes = [p, w]; break; }
    }
    if (bestes) p = bestes[0];
    if (gen !== Z.gen) return;                       // inzwischen hat sich die Vorgabe geändert: dieser Wurf zählt nicht mehr
    ablegen(p, stil, art, grundton, skala);
  }

  // ---------------------------------------------------------------- Zeitgeber
  function stellePasst(z, spaet) {
    if (spaet) return true;
    if (!z || z[0] < 0.5) return true;               // es läuft nichts: sofort
    const s = (z[1] | 0) % 16;
    if (s < 12 || s > 13) return false;              // kurz vor der Eins – genau da setzt auch der Übergang an
    if (T.e.lied && (T.p.kette || []).length && (z[47] | 0) >= 0) return (z[48] | 0) <= 1;
    return (z[18] | 0) % 4 === 3;                    // ohne Lied: am Ende der Vierer-Phrase
  }

  function ketteRunde(z) {
    const pos = z ? (z[47] | 0) : -1, alt = Z.kettePos;
    Z.kettePos = pos;
    return pos === 0 && alt > 0;
  }

  function neuZaehlen() {
    Z.seit = Date.now() / 1000;
    Z.faellig = Z.seit + minuten() * 60;
    Z.faelligSeit = null;
    Z.ketteRunden = 0;
    Z.kettePos = T.z ? (T.z[47] | 0) : -1;
  }

  function takt(z) {
    if (!Z.an) return false;
    const jetzt = Date.now() / 1000;
    if (wann() === "kette" && ketteRunde(z)) Z.ketteRunden++;
    if (Z.fest) return false;
    if (T.wechsel || T.sprungAn || T.bearbeiten) return false;      // ein Übergang läuft noch: der nächste wartet
    let faellig;
    if (wann() === "kette") {
      faellig = Z.ketteRunden >= 1 && !!(T.e.lied && (T.p.kette || []).length);
      if (!faellig && jetzt - Z.seit > Math.max(minuten() * 60, 180) * 2) faellig = true;   // kein Lied, keine Kette: keine Sackgasse
    } else faellig = jetzt >= Z.faellig;
    if (jetzt >= Z.faellig - VORLAUF_S || faellig) vorbereiten();
    if (!faellig) return false;
    if (Z.faelligSeit == null) Z.faelligSeit = jetzt;
    const spaet = (jetzt - Z.faelligSeit) > SPAET_S || wann() === "zeit";
    if (!Z.naechster) {
      if (Z.rechnet) return false;
      if (spaet && Z.fehler >= 3) neuZaehlen();
      vorbereiten();
      return false;
    }
    if (!stellePasst(z, spaet)) return false;
    schalten();
    return true;
  }

  function schalten() {
    let n = Z.naechster;
    Z.naechster = null;
    if (!n && !Z.rechnet) {                          // noch keiner fertig (gleich weitergeschaltet): einen rechnen, dann hinüber
      try { bauen(Z.gen); n = Z.naechster; Z.naechster = null; } catch (e) { console.warn("Radio: Wurf gescheitert:", e); Z.fehler++; }
    }
    if (n) Z.letzterStil = n.stil;
    Promise.resolve()
      .then(() => wuerfeln(n || undefined))
      .then(() => { Z.wuerfe++; Z.fehler = 0; })
      .catch((e) => { console.warn("Radio: Wechsel gescheitert:", e); Z.fehler++; })
      .then(() => { neuZaehlen(); vorbereiten(); if (window.radioNeu) radioNeu(); });
    neuZaehlen();
  }

  function weiter() {
    if (!an()) return starten();
    Z.fest = false;
    schalten();
    if (window.melde) melde("Nächster Wurf …", 2);
  }

  // ---------------------------------------------------------------- Bewerten (hängt sich ins Geschmackssystem)
  function bewerten(gut) {
    try {
      const a = py("radio_bewerten", T.p, !!gut);
      if (a && a.geschmack && window.lagern) lagern("tekk.geschmack", a.geschmack);
      if (a && window.tagebuchMerken) tagebuchMerken(a.eintrag);
      if (window.melde) melde(a && a.text ? a.text : (gut ? "Gut – gemerkt" : "Raus – gemerkt"), 3);
    } catch (e) {
      console.warn("Radio bewerten:", e);
    }
    T.wurfUrteil = { marke: T.p.name + "|" + T.p.saat, gut: !!gut };
    if (!gut) { Z.fest = false; schalten(); }
    if (window.radioNeu) radioNeu();
  }

  function stand() {
    return { an: Z.an, fest: Z.fest, sender: sender()[1], rest: rest(), restText: restText(), naechster: naechsterText(),
             wuerfe: Z.wuerfe, wann: wann(), minuten: minuten(), tonart: tonartHalten(), tempo: tempoArt(), nurGut: nurGut() };
  }

  return { SENDER, MINUTEN, WANN, WANN_TEXT, TEMPO_TEXT, Z, an, starten, aus, umschalten, festhalten, weiter, takt,
           schalten, bewerten, vorbereiten, neuVorbereiten, rest, restText, naechsterText, stand,
           liste, eigene, sender, senderWeiter, senderAnlegen, senderLoeschen, stileDesSenders, stilWaehlen,
           minuten, wann, tempoArt, tonartHalten, nurGut, nameErfinden };
})();
window.Radio = Radio;
