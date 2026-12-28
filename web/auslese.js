/* Tekk-Maschine für Android – Probehören und „Mehr davon“ (ab 1.82, Kern 1.104: auslese.py).
 *
 * Während ein Track läuft, würfelt ein zweiter Würfel in einem eigenen Faden (Worker) mehrere Tracks und bewertet sie nach Noten:
 * Dramaturgie, Hook, Thema, Neuheit, Geschmack. „Würfeln“ und das Radio nehmen den besten. Oberfläche und Ton merken davon nichts,
 * im Gegenteil: Der fertige Wurf kommt ohne Wartezeit. Hineingehört wie am Zynthian wird hier nicht (das bräuchte einen zweiten
 * Klang-Kern samt Klängen). Geräte mit wenig Speicher (unter 4 GB) würfeln wie bisher.
 *
 * Diese Datei läuft zweimal: auf der Seite (Auslese.…) und im Worker (unten). */
"use strict";

if (typeof document === "undefined") {
  /* ---------------------------------------------------------------- im Worker */
  self.window = self;
  /* Pyodide verlangt einen Modul-Worker: darum import() statt importScripts() */
  let ruf = null, bereit = null, dran = 0;
  const py = (name, ...a) => JSON.parse(ruf(name, JSON.stringify(a)));
  const pause = () => new Promise((w) => setTimeout(w, 0));
  self.onmessage = async (ev) => {
    const b = ev.data || {};
    if (b.los) {
      bereit = import("./wuerfel.js").then(() => self.Wuerfel.laden({ frei: b.los.frei, geschmack: b.los.geschmack, abbild: b.los.abbild })).then((w) => { ruf = w.ruf; });
      return bereit.then(() => self.postMessage({ da: true }), (e) => self.postMessage({ kaputt: String(e && e.message || e) }));
    }
    if (b.halt) { dran = 0; return; }
    if (!b.nr) return;
    dran = b.nr;
    try {
      await bereit;
      py("auslese_vorbereiten", b.geschmack, b.einfluss, b.menge, b.alt, b.laenge);
      const liste = [];
      for (let i = 0; i < b.anzahl && dran === b.nr; i++) {
        await pause();                                    // (neue Aufträge und „halt“ hereinlassen)
        if (dran !== b.nr) return;
        let k = null;
        try { k = py("auslese_kandidat", b.auftrag, b.alt, !!b.mehr); } catch (e) { continue; }
        liste.push(k);
        const best = Math.max(...liste.map((x) => x.werte.punkte));
        const gut = liste.filter((x) => x.werte.punkte >= best - 0.02);   // unter fast gleich guten entscheidet der Würfel
        if (k.werte.punkte >= best || i === b.anzahl - 1) self.postMessage({ nr: b.nr, bestes: i === b.anzahl - 1 ? gut[Math.floor(Math.random() * gut.length)] : k, von: liste.length });
      }
      if (dran === b.nr) self.postMessage({ nr: b.nr, fertig: true, von: liste.length });
    } catch (e) { self.postMessage({ nr: b.nr, fertig: true, fehler: String(e && e.message || e) }); }
  };
} else {
  /* ---------------------------------------------------------------- auf der Seite */
  window.Auslese = (() => {
    const ANZAHL = 6, RUHE_MS = 6000;
    const Z = { werk: null, da: false, aus: "", nr: 0, auftrag: null, bestes: null, schluessel: "", von: 0, laeuft: false, seit: Date.now(), mehr: false };

    function an() { return T.e.probehoeren !== "aus"; }
    function kann() {
      if (Z.aus) return false;
      if (typeof Worker === "undefined") { Z.aus = "geht in diesem Browser nicht"; return false; }
      if (window.tekkAusleseTest !== true && (navigator.deviceMemory || 4) < 4) { Z.aus = "dieses Gerät hat zu wenig Speicher dafür"; return false; }
      return true;
    }
    function starten() {
      if (Z.werk) return;
      const st = window.TEKK_START || {};
      Z.werk = new Worker("auslese.js", { type: "module" });
      Z.werk.onmessage = (ev) => {
        const b = ev.data || {};
        if (b.da) { Z.da = true; return; }
        if (b.kaputt) { scheitern(b.kaputt); return; }
        const a = Z.auftrag;
        if (!a || b.nr !== a.nr) return;
        if (b.bestes) { a.bestes = b.bestes; a.von = b.von; }
        if (b.fertig) { Z.auftrag = null; Z.laeuft = false; a.gut(a.bestes || null); } else if (a.zwischen) a.zwischen(a);
      };
      Z.werk.onerror = (e) => scheitern(e && e.message);
      Z.werk.postMessage({ los: { frei: T.klaenge.frei, geschmack: lager("tekk.geschmack", { gut: {}, raus: [] }),
                                  abbild: !!st.abbild && /Chrome\/\d+/.test(navigator.userAgent) } });
    }
    function scheitern(warum) {
      console.warn("Probehören:", warum);
      Z.aus = "geht auf diesem Gerät nicht";
      if (Z.werk) { Z.werk.terminate(); Z.werk = null; }
      const a = Z.auftrag;
      Z.auftrag = null; Z.laeuft = false; Z.da = false;
      if (a) a.gut(null);
    }
    /* Einen Auftrag rechnen lassen → Promise auf {projekt, werte} oder null. Ein neuer Auftrag löst den alten ab. */
    function rechnen(auftrag, alt, opt) {
      opt = opt || {};
      if (!kann()) return Promise.resolve(null);
      starten();
      if (Z.auftrag) { const a = Z.auftrag; Z.auftrag = null; a.gut(null); }
      const nr = ++Z.nr;
      Z.laeuft = true;
      return new Promise((gut) => {
        Z.auftrag = { nr, gut, bestes: null, von: 0, zwischen: opt.zwischen };
        Z.werk.postMessage({ nr, auftrag, alt, mehr: !!opt.mehr, anzahl: opt.anzahl || ANZAHL, geschmack: lager("tekk.geschmack", { gut: {}, raus: [] }),
                             einfluss: T.e.wuerfel_bewertungen !== false, menge: T.e.ueberraschungen || "selten", laenge: T.e.lied_laenge || "lang" });
        setTimeout(() => { if (Z.auftrag && Z.auftrag.nr === nr) { const a = Z.auftrag; Z.auftrag = null; Z.laeuft = false; if (Z.werk) Z.werk.postMessage({ halt: 1 }); a.gut(a.bestes); } }, 60000);
      });
    }
    function auftrag(stil, art, bpm, grundton, skala) {
      return { stil, art, bpm: bpm || 0, methode: T.e.melodie_boegen || "bogen", zweit: T.e.zweite_stimme || "drop", grundton, skala,
               extras: T.e.extra_spuren || "voll", extra_db: T.e.extra_db | 0 };
    }
    function schluesselJetzt() {
      const p = T.p, g = lager("tekk.geschmack", {});
      return [p.name, p.saat, p.grundton, p.skala, T.e.stil, T.e.art, wurfBpmZiel(p) || 0, T.e.melodie_boegen, T.e.zweite_stimme, T.e.extra_spuren, T.e.extra_db,
              T.e.ueberraschungen, T.e.lied_laenge, T.e.wuerfel_bewertungen, (g.raus || []).length].join("|");
    }
    /* einmal je Sekunde: Lohnt sich ein Vorrat? */
    function takt() {
      if (!an() || !T.p || !window.kernDa || !kernDa() || Z.laeuft || Z.mehr || document.hidden || Date.now() - Z.seit < RUHE_MS) return;
      if ((window.Radio && Radio.an()) || T.wechsel || (T.p.fest || []).length || !kann()) return;
      const s = schluesselJetzt();
      if (Z.schluessel === s) return;
      Z.schluessel = s; Z.bestes = null; Z.von = 0;
      rechnen(auftrag(T.e.stil, T.e.art, wurfBpmZiel(T.p)), T.p, { zwischen: (a) => { if (Z.schluessel === s) { Z.bestes = a.bestes; Z.von = a.von; } } })
        .then((b) => { if (b && Z.schluessel === s) { Z.bestes = b; Z.von = ANZAHL; } });
    }
    /* Der Sieger für diesen Wurf – oder null: dann wird gewürfelt wie immer */
    function nehmen() {
      Z.seit = Date.now();
      const b = Z.bestes, s = Z.schluessel;
      Z.bestes = null; Z.schluessel = "";
      if (!an() || !b || (T.p.fest || []).length || s !== schluesselJetzt()) return null;
      return { projekt: b.projekt };
    }
    function text() {
      if (!an()) return "aus – jeder Wurf wird gespielt";
      if (Z.aus) return Z.aus;
      return Z.bestes ? `der nächste steht bereit (bester von ${Z.von})` : Z.laeuft ? "hört gerade" : "der nächste Wurf ist der beste aus " + ANZAHL;
    }
    async function mehr() {
      if (Z.mehr || !T.p) return melde("Verwandter Track entsteht schon …", 1.5);
      Z.mehr = true; Z.bestes = null; Z.schluessel = "";
      const vater = T.p, marke = vater.name + "|" + vater.saat;
      melde("Mehr davon: ein verwandter Track entsteht …", 4);
      try {
        if (Z.gemerkt !== marke) {
          Z.gemerkt = marke;
          try { const r = py("mehr_merken", vater); if (r.geschmack) lagern("tekk.geschmack", r.geschmack); if (window.tagebuchMerken) tagebuchMerken(r.eintrag); } catch (e) { console.warn("Mehr davon:", e); }
        }
        const a = auftrag(vater.stil, vater.art, 0);
        let b = await rechnen(a, vater, { mehr: true, anzahl: 3 });
        if (!b) { await new Promise((w) => setTimeout(w, 60)); b = py("auslese_kandidat", a, vater, true); }     // ohne Worker: hier, einer
        if (!T.p || T.p.name + "|" + T.p.saat !== marke) return;       // inzwischen läuft etwas anderes
        await wuerfeln({ projekt: b.projekt });
        melde("Verwandt: " + (b.projekt.erbe || ""), 5);
      } catch (e) { console.warn("Mehr davon:", e); melde("Das hat nicht geklappt – der Track läuft weiter", 3); } finally { Z.mehr = false; Z.seit = Date.now(); }
    }
    setInterval(() => { try { takt(); } catch (e) { console.warn("Probehören:", e); } }, 1000);
    return { Z, ANZAHL, an, kann, rechnen, auftrag, takt, nehmen, text, mehr };
  })();
}
