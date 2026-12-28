/* Tekk-Maschine für Android – Ton-Faden (AudioWorklet).
 *
 * Hier läuft derselbe Klang-Kern wie auf dem Zynthian (engine.c, als WebAssembly). Diese Datei ist das Gegenstück zu
 * maschine.py: Befehle der Oberfläche annehmen, aufgezeichnete Regler-Bewegungen abspielen, Lied-Kette, Auto-Fill,
 * Übergang und Springen im Takt führen – alles hier im Ton-Faden, damit es auch bei stockendem Bild im Takt bleibt.
 */
const NT = 8, NSTEP = 64, NPAT = 16;
const MASKE_BREAK = 0b00010001;
// Übergangs-Akzente in der Lied-Kette (wie modell.akzent_waehlen am Zynthian): Stufe = wie voll ein Abschnitt ist
const AKZENT_STUFE = { 0: 1, 11: 1, 3: 1, 10: 2, 1: 2, 4: 2, 5: 2, 9: 3, 12: 3, 2: 3, 6: 3, 7: 3, 8: 4 };
const AKZENT_ABSTAND = 40;
const P_DLY = 3;
function akzentWaehlen(von, nach, zufall, zuletzt) {
  const a = AKZENT_STUFE[von] || 2, b = AKZENT_STUFE[nach] || 2;
  let chance, arten;
  if ((von === 9 || von === 12) && b >= 3) { chance = 0.7; arten = ["fill", "luft"]; }
  else if (b - a >= 1) { chance = 0.4; arten = ["fill", "luft", "echo"]; }
  else if (a - b >= 2) { chance = 0.35; arten = ["echo"]; }
  else return null;
  if (zufall >= chance) return null;
  const rest = arten.filter((x) => x !== zuletzt);
  if (rest.length) arten = rest;
  return arten[Math.floor(zufall / chance * arten.length) % arten.length];
}

class TekkTon extends AudioWorkletProcessor {
  constructor(o) {
    super();
    const opt = o.processorOptions;
    this.GI = opt.GI;                                    // Name → Nummer der globalen Regler (wie in engine.c)
    const env = { sinf: Math.sin, cosf: Math.cos, tanf: Math.tan, tanhf: Math.tanh, expf: Math.exp, exp2f: (x) => Math.pow(2, x), log2f: Math.log2, powf: Math.pow, pow: Math.pow };
    this.x = new WebAssembly.Instance(new WebAssembly.Module(opt.wasm), { env }).exports;
    this.ok = this.x.tm_init(sampleRate) > 0;
    this.zeiger = { l: this.x.tw_aus_l(), r: this.x.tw_aus_r(), s: this.x.tw_schritte() };
    this.puffer = null;
    this.samples = new Map();                            // Platz → Zeiger im Kern-Speicher
    this.mips = new Map();                               // Platz → Zeiger der gefilterten Fassungen (halbe, viertel Abtastrate)
    this.plen = new Array(NPAT).fill(16);
    this.auto = new Map();                               // Muster → Map(Ziel → Werte je Schritt)
    this.basis = new Map(); this.autoIst = new Map(); this.autoSoll = new Map();
    this.autoM = -1; this.autoSchritt = -1;
    this.ui = { fill: 0, build: 0, breakmask: 0 };       // was die Finger gerade halten
    this.kette = { an: false, liste: [], n: [], pos: -1, rest: 1, scharf: true, einschub: -1, letzt: -1, fremd: 0 };
    this.autofill = 0; this.autofillAn = false;
    this.akzente = true; this.akzent = null; this.akzentZeit = -1e9; this.akzentZuletzt = null; this.akzentMaske = false;
    this.takt = null;                                    // Befehle, die erst zur nächsten Eins gelten sollen
    // weicher Wechsel beim Würfeln: nichts wird bei voller Lautstärke getauscht – Tops und Melodien blenden aus, auf der Eins
    // kommen Kick und Bass neu, die übrigen Schichten blenden nacheinander ein, das Tempo gleitet
    this.weich = null; this.blende = new Float32Array(8).fill(1); this.tempoMal = 1; this.volK = -1;
    this.ueb = null; this.sprung = null;
    this.letzter = -1; this.schritte = 0;
    this.spitze = new Float32Array(11); this.trig = 0; this.block = 0; this.limmin = 1;
    this.port.onmessage = (e) => { try { this.befehl(e.data); } catch (f) { this.port.postMessage({ fehler: String(f) }); } };
    this.port.postMessage({ bereit: this.ok, rate: sampleRate });
  }

  sicht() {                                              // der Speicher des Kerns kann wachsen – dann sind die alten Fenster ungültig
    const b = this.x.memory.buffer;
    if (this.puffer !== b) {
      this.puffer = b;
      this.f32 = new Float32Array(b);
      this.u8 = new Uint8Array(b);
    }
  }

  // ---- Regler: Grundwert merken (dorthin kehrt eine aufgezeichnete Bewegung zurück) ----
  /* Nummer von Spur und Regler werden hier geprüft (ab 1.62): eine fehlende Regler-Nummer (T.PI[name] undefined) wurde zu
     „p:3:undefined“ und daraus in WebAssembly die Zahl 0 – damit landete ein beliebiger Wert auf Regler 0, dem Pegel. */
  setz(ziel, v) {
    const t = ziel.split(":");
    if (!(v === v && v > -1e9 && v < 1e9)) return;
    if (t[0] === "p") {
      const sp = +t[1], k = +t[2];
      if (!(sp >= 0 && sp < 13 && sp !== 8 && sp === (sp | 0)) || !(k >= 0 && k === (k | 0))) return;
      this.x.tm_set_p(sp, k, (k === this.volK && this.blende[sp] < 1) ? v * this.blende[sp] : v);
    } else {
      const k = +t[1];
      if (!(k >= 0 && k === (k | 0))) return;
      this.x.tm_set_g(k, (k === this.GI.bpm && this.tempoMal !== 1) ? Math.max(40, Math.min(300, v * this.tempoMal)) : v);
    }
  }
  blenden() {                                            // Lautstärken und Tempo neu an den Kern geben (mit Blende und Tempo-Gleiten)
    if (this.volK < 0) return;
    for (let t = 0; t < 8; t++) {
      const ziel = "p:" + t + ":" + this.volK;
      const v = this.autoIst.has(ziel) ? this.autoIst.get(ziel) : this.basis.get(ziel);
      if (v !== undefined) this.setz(ziel, v);
    }
    const b = this.basis.get("g:" + this.GI.bpm);
    if (b !== undefined) this.setz("g:" + this.GI.bpm, b);
  }
  weichAus() {
    if (!this.weich && this.tempoMal === 1 && this.blende.every((v) => v === 1)) return;
    this.weich = null; this.blende.fill(1); this.tempoMal = 1;
    this.blenden();
  }
  grund(ziel, v) {
    if (!(v === v && Math.abs(v) < 1e6)) return;
    this.basis.set(ziel, v);
    if (this.autoIst.has(ziel)) this.autoIst.set(ziel, v);
    this.setz(ziel, v);
  }
  live() {                                               // gehaltene Flächen + Auto-Fill + Übergang ergeben zusammen, was der Kern bekommt
    const u = this.ueb;
    this.x.tm_set_g(this.GI.fill, (this.ui.fill || this.autofillAn || (this.akzent && this.akzent.art === "fill")) ? 1 : 0);
    this.x.tm_set_g(this.GI.build, (this.ui.build || (u && u.stufe < 2) || (this.weich && this.weich.stufe === 0 && this.weich.rest <= 16)) ? 1 : 0);
    this.x.tm_set_g(this.GI.breakmask, this.ui.breakmask | ((u && u.stufe === 1) || this.akzentMaske ? MASKE_BREAK : 0));
  }

  // ---- Übergangs-Akzente: Trommelwirbel, Atemholen (die letzte Viertel ohne Kick und Bass) oder Echo-Wurf ----
  echoWurf(an) {
    for (const t of [1, 2, 3, 5, 6, 7]) {
      const eigen = this.basis.get("p:" + t + ":" + P_DLY) || 0;
      this.setz("p:" + t + ":" + P_DLY, an ? Math.min(1, eigen + 0.65) : eigen);
    }
    const fb = this.basis.get("g:" + this.GI.dly_fb);
    this.setz("g:" + this.GI.dly_fb, an ? 0.86 : (fb === undefined ? 0.45 : fb));
  }
  akzentPlanen(von, nach) {
    if (!this.akzente || this.akzent || currentTime - this.akzentZeit < AKZENT_ABSTAND) return;
    const art = akzentWaehlen(von, nach, Math.random(), this.akzentZuletzt);
    if (!art) return;
    this.akzent = { art, m: von, t: currentTime };
    this.akzentZeit = currentTime; this.akzentZuletzt = art;
    if (art === "echo") this.echoWurf(true);
    this.live();
  }
  akzentLauf(pos) {
    const a = this.akzent;
    if (!a) return;
    if (a.art === "luft" && this.cur === a.m) {
      const soll = pos >= (this.plen[this.cur] || 16) - 4;
      if (soll !== this.akzentMaske) { this.akzentMaske = soll; this.live(); }
    }
    if (this.cur !== a.m || currentTime - a.t > 20) {
      this.akzent = null; this.akzentMaske = false;
      if (a.art === "echo") this.echoWurf(false);
      this.live();
    }
  }

  befehl(b) {
    const x = this.x, c = b.c;
    if (c === "g") {
      const k = typeof b.k === "string" ? this.GI[b.k] : b.k;
      if (k === undefined) return;
      if (k === this.GI.fill || k === this.GI.build || k === this.GI.breakmask) {
        this.ui[k === this.GI.fill ? "fill" : (k === this.GI.build ? "build" : "breakmask")] = +b.v;
        this.live();
      } else this.grund("g:" + k, +b.v);
    } else if (c === "p") this.grund("p:" + b.t + ":" + b.k, +b.v);
    else if (c === "auto") {
      const ziel = b.z.join(":");
      if (b.d == null) { const m = this.auto.get(b.m); if (m) m.delete(ziel); }
      else {
        if (!this.auto.has(b.m)) this.auto.set(b.m, new Map());
        this.auto.get(b.m).set(ziel, b.d.slice(0, NSTEP).map((v) => (v == null || v !== v || Math.abs(v) > 1e6) ? null : +v));
      }
    } else if (c === "auto_leer") this.auto.delete(b.m);
    else if (c === "schritte") {
      if (b.d.length !== 7 * NSTEP) return;
      this.sicht();
      this.u8.set(b.d, this.zeiger.s);
      x.tw_schritte_setzen(b.m, b.t);
    } else if (c === "len") { x.tm_set_len(b.m, b.v); if (b.m >= 0 && b.m < NPAT) this.plen[b.m] = b.v; }
    else if (c === "tlen") x.tm_set_tlen(b.m, b.t, b.v);
    else if (c === "lang") {                             // langer Bogen (st 0) / zweite Stimme (st 1) einer Variation (Kern ab Tekk-Maschine 1.44)
      const n = b.n | 0, d = b.d || [];
      if (!x.tw_lang_setzen || n < 0 || n > 256 || d.length !== 7 * n) return;
      this.sicht();
      if (n) this.u8.set(d, x.tw_lang());
      x.tw_lang_setzen(b.m | 0, b.st | 0, n);
      if (b.gleich && x.tm_lang_gleich) x.tm_lang_gleich();   // neuer Stand: sofort – sonst übernimmt der Kern am Phrasenende
    } else if (c === "zweit") {
      const z = (v, s) => (v == null || v !== v) ? s : +v;
      if (x.tm_zweit) x.tm_zweit(b.an ? 1 : 0, b.quelle === 6 ? 6 : 5, z(b.gain, 0.5), z(b.pan, 0), z(b.okt, 0), z(b.cut, 0), z(b.hall, 0), z(b.echo, 0), b.frei ? 1 : 0, b.welle == null ? -1 : b.welle | 0);
    } else if (c === "extra") { if (x.tm_extra) x.tm_extra(b.i | 0, b.leit == null ? 5 : b.leit | 0);      // Extra-Spuren (Kern ab 1.101)
    } else if (c === "extra_maske") { if (x.tm_extra_maske) x.tm_extra_maske(b.maske & 255, b.gleich ? 1 : 0);
    } else if (c === "lagen") {
      if (!x.tw_lagen || !(b.t > 8 && b.t < 13)) return;   // (die acht Spuren spielen am Handy einlagig – so bleibt der Start schnell)
      const sl = b.s || [], ba = b.b || [], ga = b.g || [], n = Math.min(8, sl.length, ba.length, ga.length);
      const si = new Int32Array(x.memory.buffer, x.tw_zweit_slots(), 8), bi = new Float32Array(x.memory.buffer, x.tw_zweit_basis(), 8);
      const gi = new Float32Array(x.memory.buffer, x.tw_zweit_gain(), 8);
      for (let i = 0; i < n; i++) { si[i] = sl[i] | 0; bi[i] = +ba[i] || 0; gi[i] = +ga[i] || 1; }
      x.tw_lagen(b.t | 0, n);
    } else if (c === "fx") {                              // mitgewürfelter Effekt auf einer Spur-Gruppe (Kern ab 1.102, effekte.py)
      if (x.tm_fx) x.tm_fx(b.maske & 254, b.art | 0, b.ab | 0, b.dauer | 0, Math.max(0, Math.min(1, +b.st || 0)), b.rate | 0);
    } else if (c === "folge_b") {                          // B-Teil: andere Akkorde ab dem nächsten Takt (Kern ab 1.104, komposition.py)
      const f = b.f || [];
      if (x.tm_folge_b) x.tm_folge_b(b.n | 0, b.st == null ? 16 : b.st | 0, f[0] | 0, f[1] | 0, f[2] | 0, f[3] | 0);
    } else if (c === "fx_aus") { if (x.tm_fx_aus) x.tm_fx_aus();
    } else if (c === "textur") {                         // die Textur-Schicht (Kern ab 1.67, am Handy ab App 1.80) – Grenzen wie maschine.py
      const g = (v, a, e, s) => { v = +v; return v === v ? Math.max(a, Math.min(e, v)) : s; }, l = (b.lagen || []).concat([0.3, 0.5, 0.7]);
      if (x.tm_textur) x.tm_textur(b.an ? 1 : 0, g(b.vol, 0, 0.2, 0), g(b.farbe, 0.02, 0.98, 0.45), g(b.korn, 0, 1, 0.3), g(b.hall, 0, 1, 0.5),
        g(b.breite, 0, 1, 0.6), g(l[0], 0.02, 0.98, 0.3), g(l[1], 0.02, 0.98, 0.5), g(l[2], 0.02, 0.98, 0.7), g(b.tief, 20, 2000, 220));
    } else if (c === "textur_aus") { if (x.tm_textur_aus) x.tm_textur_aus();
    } else if (c === "zweit_klang") {                    // eigener Klang der zweiten Stimme (Kern ab Tekk-Maschine 1.54)
      if (!x.tw_zweit_klang) return;
      const z = (v, s) => (v == null || v !== v) ? s : +v;
      const sl = b.s || [], ba = b.b || [], ga = b.g || [];
      const n = Math.min(8, sl.length, ba.length, ga.length);
      const si = new Int32Array(x.memory.buffer, x.tw_zweit_slots(), 8);
      const bi = new Float32Array(x.memory.buffer, x.tw_zweit_basis(), 8);
      const gi = new Float32Array(x.memory.buffer, x.tw_zweit_gain(), 8);
      for (let i = 0; i < n; i++) { si[i] = sl[i] | 0; bi[i] = z(ba[i], 0); gi[i] = z(ga[i], 1); }
      x.tw_zweit_klang(b.slot == null ? -1 : b.slot | 0, z(b.tune, 0), z(b.keyref, 0), z(b.decay, 0.6), z(b.rel, 0.25), z(b.vol, 1) || 1, n);
    }
    else if (c === "play") {
      if (b.an) {
        this.kette.pos = -1; this.kette.einschub = -1;
        if (this.kette.an && this.kette.liste.length) {
          const p0 = b.pos > 0 && b.pos < this.kette.liste.length ? b.pos | 0 : 0;   // (Play nach Stop oder gewählte Variation: dort weiter)
          this.kette.pos = p0; this.kette.rest = this.kette.n[p0] || 1; this.kette.scharf = true;
          if (b.einschub != null && b.einschub >= 0 && b.einschub < NPAT) {        // gewählte Variation außerhalb der Kette: einmal, dann p0
            this.kette.einschub = b.einschub | 0; x.tm_queue(this.kette.einschub);
          } else x.tm_queue(this.kette.liste[p0]);
        } else if (b.m != null && b.m >= 0 && b.m < NPAT) x.tm_queue(b.m | 0);    // ohne Kette: genau die gewählte Variation
        this.kette.vor = null;
        this.letzter = -1; this.schritte = 0;
      } else {
        this.takt_anwenden(); this.weichAus(); this.ueb = null; this.sprung = null; this.autofillAn = false;
        if (this.akzent && this.akzent.art === "echo") this.echoWurf(false);
        this.akzent = null; this.akzentMaske = false; this.live();
      }
      x.tm_play(b.an ? 1 : 0);
    } else if (c === "muster") {
      // art: wann ein Wechsel von Hand greift (0 sofort · 1 Schlag · 2 Takt · 3 Phrase) – braucht den Kern ab Tekk-Maschine 1.14
      if (b.art != null && !b.kette && x.tm_queue_art) x.tm_queue_art(b.m, b.art | 0); else x.tm_queue(b.m);
      const k = this.kette;
      if (b.kpos != null && k.an && b.kpos >= 0 && b.kpos < k.liste.length) {   // die Lied-Kette läuft von hier weiter
        k.pos = b.kpos | 0; k.rest = Math.max(1, b.krest | 0 || 1); k.scharf = false; k.vor = null;
        k.einschub = b.einschub != null && b.einschub >= 0 ? b.einschub | 0 : -1;
      } else if (!b.kette) k.pos = -1;
    } else if (c === "zusatz") {                        // Regie: Fill als Zusatzmuster (Kern ab Tekk-Maschine 1.15)
      if (x.tw_zusatz && b.d && b.d.length === 7 * NSTEP * 8) { this.sicht(); this.u8.set(b.d, x.tw_zusatz()); x.tw_zusatz_setzen(b.maske & 255, (b.stumm | 0) & 255, Math.max(0, Math.min(64, b.ab | 0)), Math.max(1, Math.min(64, b.len == null ? 16 : b.len | 0))); }
    } else if (c === "zusatz_aus") { if (x.tm_zusatz_aus) x.tm_zusatz_aus(); }
    else if (c === "regie_versatz") {
      if (x.tm_regie_versatz) for (const [t, art, v] of (b.w || []).slice(0, 80)) if (Math.abs(+v) < 10) x.tm_regie_versatz(t | 0, art | 0, +v);
    } else if (c === "regie_klang") {
      if (x.tm_regie_klang) x.tm_regie_klang(b.art | 0, Math.max(0, Math.min(256, b.ab | 0)), Math.max(1, Math.min(512, b.dauer == null ? 16 : b.dauer | 0)), Math.max(0, Math.min(1.5, b.st == null ? 1 : +b.st)));
    } else if (c === "regie_aus") { if (x.tm_regie_aus) x.tm_regie_aus(); }
    else if (c === "master") {                         // Mastering-Werte (Kern ab Tekk-Maschine 1.10)
      if (x.tm_master) for (const [id, v] of b.w || []) x.tm_master(id | 0, +v);
    }
    else if (c === "trig") x.tm_trigger(b.t, b.n || 0, b.v == null ? 110 : b.v);
    else if (c === "los") x.tm_release(b.t);
    else if (c === "szene") x.tm_szene(b.v & 255);
    else if (c === "sample") {
      const n = b.d.length, p = x.tw_sample_platz(n);
      if (!p) return this.port.postMessage({ fehler: "Zu wenig Speicher für den Klang" });
      this.sicht();
      this.f32.set(b.d, p >> 2);
      this.f32.fill(0, (p >> 2) + n, (p >> 2) + n + 4);
      const alt = this.samples.get(b.slot);
      x.tm_set_sample(b.slot, p, n + 1);
      if (alt) x.tw_sample_frei(alt);
      this.samples.set(b.slot, p);
      // gefilterte Fassungen für hoch gestimmte Töne (wenn die Ton-Maschine sie kennt)
      for (const q of this.mips.get(b.slot) || []) x.tw_sample_frei(q);
      this.mips.delete(b.slot);
      if (x.tm_set_mip) {
        const neu = [];
        [b.h1, b.h2].forEach((h, stufe) => {
          if (!h) return;
          const q = x.tw_sample_platz(h.length);
          if (!q) return;
          this.sicht();
          this.f32.set(h, q >> 2);
          this.f32.fill(0, (q >> 2) + h.length, (q >> 2) + h.length + 4);
          x.tm_set_mip(b.slot, stufe, q, h.length);
          neu.push(q);
        });
        this.mips.set(b.slot, neu);
      }
      if (b.trig != null) x.tm_trigger(b.trig, b.n || 0, 110);
      this.port.postMessage({ geladen: b.slot });
    } else if (c === "sample_weg") {
      const alt = this.samples.get(b.slot);
      if (alt) { x.tm_set_sample(b.slot, 0, 0); x.tw_sample_frei(alt); this.samples.delete(b.slot); }
      for (const q of this.mips.get(b.slot) || []) x.tw_sample_frei(q);
      this.mips.delete(b.slot);
    } else if (c === "takt") {                           // ein ganzer neuer Track: erst zur nächsten Eins umschalten
      this.takt = (this.takt || []).concat(b.befehle);
      if (!this.spielt) { this.takt_anwenden(); this.weichAus(); }
      else if (b.weich && b.vol != null) {               // erst ausblenden (mindestens einen halben Takt), dann auf der Eins tauschen
        this.volK = b.vol;
        let rest = 16 - this.pos % 16;
        if (rest < 8) rest += 16;
        this.weich = { stufe: 0, rest, von: rest, start: Array.from(this.blende) };
        this.live();
      } else if (b.weich === false && this.weich && this.weich.stufe === 0) this.weichAus();
    } else if (c === "kette") {
      const k = this.kette;
      k.an = !!b.an; k.liste = b.liste || []; k.n = b.n || [];
      if (!k.an || !k.liste.length) k.pos = -1; else if (k.pos >= k.liste.length) k.pos = 0;
      if (b.pos == null) k.einschub = -1;
      if (k.an && b.pos != null && b.pos >= 0 && b.pos < k.liste.length) { k.pos = b.pos | 0; k.rest = Math.max(1, b.rest | 0 || 1); k.scharf = false; }   // (neu gewürfelt: hier geht das Lied weiter)
    } else if (c === "autofill") this.autofill = b.n | 0;
    else if (c === "akzente") this.akzente = !!b.an;
    else if (c === "pad") {
      if (b.radio != null && x.tm_pad_radio) x.tm_pad_radio(+b.radio);   // Radio-Ausgleich dieses Klangs (Kern ab 0.93)
      x.tm_pad(b.slot | 0, +b.rate || 1, b.gain == null ? 0.8 : +b.gain, b.q ? 1 : 0);
    } else if (c === "pad_stop") x.tm_pad_stop();
    else if (c === "pad_fx") x.tm_pad_fx(b.art | 0, b.st == null ? 0.5 : +b.st);
    else if (c === "pad_send") x.tm_pad_send(b.echo == null ? 0.3 : +b.echo, b.hall == null ? 0.25 : +b.hall);
    else if (c === "sprung") {
      if (b.an && !this.sprung) { this.sprung = { von: b.von, wahl: b.wahl || [], scharf: false }; this.springen(); }
      else if (!b.an && this.sprung) { x.tm_queue(this.sprung.von); this.sprung = null; }
    } else if (c === "uebergang") {
      if (this.ueb) { this.ueb = null; this.live(); }
      else if (this.spielt) { this.ueb = { ziel: b.ziel, stufe: 0, vor: (16 - this.pos % 16) + 32, ende: (16 - this.pos % 16) + 48 }; this.live(); }
    } else if (c === "ueb_ziel") { if (this.ueb && this.ueb.stufe === 0) this.ueb.ziel = b.ziel; }
  }

  takt_anwenden() {
    const liste = this.takt;
    this.takt = null;
    if (!liste) return;
    for (const b of liste) this.befehl(b);
    this.port.postMessage({ taktFertig: true });
  }
  springen() {
    const w = this.sprung.wahl.filter((m) => m !== this.cur);
    if (w.length) this.x.tm_queue(w[Math.floor(Math.random() * w.length)]);
  }

  // ---- einmal je Schritt des Musters ----
  schritt(pos) {
    this.schritte++;
    const w = this.weich;
    if (w && w.stufe === 0) {                            // ausblenden: Tops und Melodien werden leiser, Kick und Bass tragen weiter
      w.rest--;
      const a = Math.max(0, w.rest / w.von);
      for (const t of [2, 3, 4, 5, 6, 7]) this.blende[t] = w.start[t] * a * a;
      this.blenden();
      if (w.rest === 16) this.live();                    // im letzten Takt schwillt der Aufbau an
    } else if (w) {                                      // einblenden: erst die Tops (ein Takt), dann die Melodien (zweiter Takt); das Tempo gleitet
      w.i++;
      const tops = Math.min(1, w.i / 16), tonal = Math.max(0, Math.min(1, (w.i - 12) / 20));
      for (const t of [2, 3, 7]) this.blende[t] = tops * tops;
      for (const t of [4, 5, 6]) this.blende[t] = tonal * tonal;
      this.tempoMal = w.i >= w.gleiten ? 1 : Math.exp(w.ln * (1 - w.i / w.gleiten));
      if (w.i >= Math.max(32, w.gleiten)) { this.weich = null; this.blende.fill(1); this.tempoMal = 1; }
      this.blenden();
    }
    if (this.takt && pos % 16 === 15 && !(w && w.stufe === 0 && w.rest > 1)) {
      const alt = this.basis.get("g:" + this.GI.bpm) * this.tempoMal;
      this.takt_anwenden();
      if (w && w.stufe === 0) {                          // getauscht wird bei Lautstärke null; Kick und Bass kommen auf der Eins neu
        const neu = this.basis.get("g:" + this.GI.bpm);
        let ln = (alt > 0 && neu > 0) ? Math.log(alt / neu) : 0;
        if (Math.abs(ln) > 0.24) ln = 0;                 // zu weit auseinander: das Tempo springt auf der Eins (nur Kick und Bass sind dann zu hören)
        this.weich = { stufe: 1, i: 0, ln, gleiten: Math.max(1, Math.ceil(Math.abs(ln) / 0.045) * 16) };
        for (const t of [2, 3, 4, 5, 6, 7]) this.blende[t] = 0;
        this.tempoMal = Math.exp(ln);
        this.blenden();
        this.live();
      }
    }
    const u = this.ueb;
    if (u) {                                             // Übergang: Aufbau schwillt an · letzter Takt ohne Kick und Bass · Einschlag
      u.vor--; u.ende--;
      if (u.stufe === 0 && u.vor <= 0) { u.stufe = 1; this.x.tm_queue(u.ziel); this.kette.pos = -1; this.live(); }
      else if (u.ende <= 0) { this.ueb = null; this.live(); this.x.tm_trigger(7, 0, 120); }
    }
    const s = this.sprung;
    if (s) {
      if (pos % 16 >= 8) s.scharf = true;
      else if (s.scharf) { s.scharf = false; this.springen(); }
    }
  }

  // ---- aufgezeichnete Regler-Bewegungen (wie maschine.py _auto) ----
  autoLauf(spielt, m, schritt) {
    if (!spielt || m !== this.autoM) {
      for (const ziel of this.autoSoll.keys()) {
        const bahn = this.auto.get(m);
        if (this.basis.has(ziel) && (!spielt || !(bahn && bahn.has(ziel)))) { this.setz(ziel, this.basis.get(ziel)); this.autoIst.delete(ziel); }
      }
      for (const ziel of [...this.autoSoll.keys()]) if (!this.autoIst.has(ziel)) this.autoSoll.delete(ziel);
      this.autoM = spielt ? m : -1;
      this.autoSchritt = -1;
      if (!spielt) return;
    }
    const bahnen = this.auto.get(m);
    if (!bahnen || !bahnen.size) return;
    if (schritt !== this.autoSchritt) {
      this.autoSchritt = schritt;
      for (const [ziel, werte] of bahnen) {
        const v = schritt < werte.length ? werte[schritt] : null;
        if (v != null) {
          this.autoSoll.set(ziel, v);
          if (!this.autoIst.has(ziel)) this.autoIst.set(ziel, this.basis.has(ziel) ? this.basis.get(ziel) : v);
        }
      }
    }
    for (const [ziel, soll] of this.autoSoll) {
      let ist = this.autoIst.get(ziel);
      if (ist === undefined || ist === soll) continue;
      ist += (soll - ist) * 0.3;
      if (Math.abs(soll - ist) < 1e-3) ist = soll;
      this.autoIst.set(ziel, ist);
      this.setz(ziel, ist);
    }
  }

  /* Ist die Kette an, läuft sie auch (ab 1.85, wie Tekk-Maschine 1.107). Weitergeschaltet wird nur, wenn die laufende Variation zur
     Stelle der Kette passt. Nach einem Eingriff im Übergang, „Übergang → nächstes“, Rückgängig oder dem Einschalten der Kette passte
     sie nicht mehr – dann wiederholte sich eine Variation endlos. Jetzt geht das Lied von dem weiter, was gerade klingt.
     Bei „Kette hält“, ✎ Halten und während des Würfel-Übergangs ist k.an aus: dann bleibt alles, wie es ist. */
  ketteEinklinken(wartet, n) {
    const k = this.kette, l = k.liste.length;
    if (k.pos >= 0) k.letzt = k.pos;
    if (!k.an || !l || wartet >= 0 || this.ueb || this.sprung || this.takt ||
        (k.pos >= 0 && this.cur === (k.einschub >= 0 ? k.einschub : k.liste[k.pos % l]))) { k.fremd = 0; return; }
    k.fremd += n;
    if (k.fremd < sampleRate * 0.4) return;              // (ein Wechsel ist vielleicht noch unterwegs)
    k.fremd = 0;
    const alt = k.letzt < l ? k.letzt : -1, da = [];
    k.liste.forEach((m, i) => { if (m === this.cur) da.push(i); });
    if (da.length) { k.pos = da.includes(alt) ? alt : (da.find((i) => i > alt) ?? da[0]); k.einschub = -1; }   // von ihrer (nächsten) Stelle aus weiter
    else { k.pos = (alt + 1) % l; k.einschub = this.cur; }                                                      // nicht in der Kette: zu Ende spielen, dann weiter
    k.rest = k.n[k.pos] || 1; k.scharf = false; k.vor = null;
  }

  process(_ein, aus) {
    const o = aus[0];
    if (!this.ok || !o || !o[0]) return true;
    const n = o[0].length, x = this.x;
    x.tw_block(n, 0, 0);
    this.sicht();
    const l = this.zeiger.l >> 2, r = this.zeiger.r >> 2;
    o[0].set(this.f32.subarray(l, l + n));
    if (o[1]) o[1].set(this.f32.subarray(r, r + n));
    const zp = x.tw_zustand() >> 2;
    this.sicht();
    const z = this.f32.subarray(zp, zp + 64);
    const spielt = z[0] > 0.5, pos = z[1] | 0;
    this.spielt = spielt; this.cur = z[2] | 0; this.pos = pos;
    for (let i = 0; i < 11; i++) if (z[5 + i] > this.spitze[i]) this.spitze[i] = z[5 + i];
    this.trig |= z[16];
    if (z[61] < this.limmin) this.limmin = z[61];
    if (spielt) {
      if (pos !== this.letzter) { this.letzter = pos; this.schritt(pos); }
      this.ketteEinklinken(z[3], n);
      const k = this.kette;                              // Lied-Kette: im letzten halben Takt das nächste Muster vormerken
      if (k.an && k.pos >= 0 && k.liste.length && z[3] < 0 && !this.ueb && !this.sprung) {
        const ln = this.plen[this.cur] || 16;
        if (pos < Math.max(ln - 8, ln >> 1)) { k.scharf = true; k.vor = null; }
        else if (k.scharf && k.einschub >= 0 && this.cur === k.einschub) {     // die gewählte Variation (nicht in der Kette) ist einmal durch
          k.scharf = false; k.einschub = -1;
          k.rest = k.n[k.pos % k.liste.length] || 1;
          const nx = k.liste[k.pos % k.liste.length];
          if (nx !== this.cur) { x.tm_queue(nx); this.akzentPlanen(this.cur, nx); }
        }
        else if (k.scharf && k.einschub < 0 && this.cur === k.liste[k.pos % k.liste.length]) {
          k.scharf = false;
          k.vor = [k.pos, k.rest];                         // für die Anzeige: bis zur Eins läuft noch dieser Eintrag, dieser Durchlauf
          if (--k.rest <= 0) {
            k.pos = (k.pos + 1) % k.liste.length;
            k.rest = k.n[k.pos] || 1;
            if (k.liste[k.pos] !== this.cur) { x.tm_queue(k.liste[k.pos]); this.akzentPlanen(this.cur, k.liste[k.pos]); }
          }
          k.vor.push(k.pos, k.rest);
        }
      }
      this.akzentLauf(pos);
      const soll = !!(this.autofill && (z[18] | 0) % this.autofill === this.autofill - 1 && pos % 16 >= 12);
      if (soll !== this.autofillAn) { this.autofillAn = soll; this.live(); }
    }
    if (this.auto.size || this.autoSoll.size) this.autoLauf(spielt, this.cur, pos);
    if (++this.block % 10 === 0) {                       // rund 37-mal je Sekunde reicht für die Anzeige
      const raus = new Float32Array(64);
      raus.set(z);
      for (let i = 0; i < 11; i++) { raus[5 + i] = this.spitze[i]; this.spitze[i] = 0; }
      raus[16] = this.trig; this.trig = 0;
      raus[61] = this.limmin; this.limmin = 1;
      { const k = this.kette, v = k.vor && k.vor[2] === k.pos && k.vor[3] === k.rest ? k.vor : null;   // Anzeige: was gerade wirklich klingt (nicht das Vorgemerkte)
        raus[47] = v ? v[0] : k.pos; raus[48] = v ? v[1] : k.rest; }
      raus[41] = this.kette.pos; raus[42] = this.ueb ? 1 + this.ueb.stufe : 0; raus[43] = this.takt ? 1 : 0; raus[44] = this.samples.size; raus[45] = this.weich ? 1 + this.weich.stufe : 0; raus[46] = this.kette.rest;
      this.port.postMessage(raus);
    }
    return true;
  }
}

registerProcessor("tekk-ton", TekkTon);
