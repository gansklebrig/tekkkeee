/* Ruhebild „Teich mit Soundsystem“ – dasselbe Bild wie in der Tekk-Maschine am Zynthian (ruhebild.py), hier als Canvas.
   Nach einer Weile ohne Berührung (☰ → „Ruhebild nach“: nie · 20 s · 45 s · 1½ min · 3 min, Standard 45 s) zeigt die App eine
   Nacht am Teich: Boxenwand über die ganze Breite mit riesigem Sub, Topteil und Discokugel in der Mitte, ringsum verschieden hohe
   Stapel (bei jedem Start neu gewürfelt), Lichterkette, Topfpflanze, Kerze mit Falter, Aufkleber (Herz, Stern, ein dezentes „161“),
   Gras, Schilf, Efeu; vorn die Ente aus dem Mischpult, ein Frosch, Glühwürmchen, Seerosen, eine Bernstein-Lampe.
   Ohne Musik schläft das Soundsystem, mit Musik richtet sich alles nach der echten Lautstärke des Web-Tons (Summen-Spitze z[13]/z[14])
   und dem Takt (z[1], z[4]). Sparsam: Hintergrund einmal vorgezeichnet, etwa 10 Bilder je Sekunde.
   Die erste Berührung holt nur die App zurück und löst nichts aus; die Musik läuft ungestört weiter. Kein Blau.
   Seit 1.43 (wie Tekk-Maschine 0.94, ab 1.46 größer und direkt am Wasser): am rechten Teichufer sitzt die Gans aus dem Ladebild, schaut herum, blinzelt und raucht
   (☰ → „Gans: mit Joint · ohne“). Seit 1.61 (wie Tekk-Maschine 1.50): sobald Musik läuft, wird es zur Party, ohne Musik bleibt
   es ruhig – so zeigt das Ruhebild auf einen Blick, ob Musik läuft (☰ → „Party im Ruhebild: sobald Musik läuft · nie“). Kurze
   Lücken (Würfeln) beenden die Party nicht, nur Stop. Hin und wieder fliegt eine Sternschnuppe über den Himmel. Party: die Boxenwand schallert, die Gans tanzt in der Mitte, Fuchs, Hase, Igel, Eichhörnchen, Eule und Frosch
   tanzen mit. Gans und Tiere sind fertige Bildchen (tiere.js, gans.js), die nur verschoben werden; höchstens 12 Bilder/s. */
(function () {
  "use strict";
  const SB = 380, SH = 250, BODEN = 171;
  const HIMMEL = [11, 9, 8], KAB = [36, 32, 27], RAND = [58, 46, 36], SCHWARZ = [11, 9, 8], KAPPE = [42, 34, 27];
  const GOLD = [232, 176, 74], GOLD2 = [255, 217, 138], CHAMP = [243, 233, 216], GLUT = [242, 163, 58];
  const ROSA = [255, 96, 150], ORANGE = [255, 144, 0], GELB = [245, 217, 10], GRUEN = [61, 214, 140];
  const ERDE = [26, 20, 15], WASSER = [31, 42, 28], WASSER_RAND = [27, 26, 18], WASSER_LINIE = [47, 61, 41];
  const BLATT = [59, 85, 48], BLATT2 = [47, 61, 41], BLATT3 = [77, 107, 58], HALM = [90, 74, 42], KOLBEN = [122, 74, 36];
  const FROSCH = [77, 138, 58], FROSCH2 = [59, 106, 44], MOND = [232, 214, 168];
  const ENTE = [232, 220, 188], ENTE2 = [214, 199, 159], SCHNABEL = [231, 154, 58], SEEROSE = [231, 163, 180], SEEROSE_MITTE = [240, 208, 112];
  const KETTE = [GOLD, ROSA, ORANGE, GELB, GRUEN];
  // die Gans und die Waldtiere (in Skizzen-Maßen)
  // sitzend etwas größer (näher am Betrachter), direkt am rechten Teichufer, die Schuhe knapp am Wasserrand
  const GANS_HOEHE = 64, GANS_SITZ_HOEHE = 82, GANS_SITZ = [296, 199], GANS_TANZ = [190, 194], TANZ_BILDER = 16;
  const TIER_PLAETZE = [["fuchs", 100, 190, 30, -30, 0], ["hase", 136, 189, 32, -30, 0.18], ["igel", 246, 190, 17, 410, 0.08],
    ["eichhoernchen", 280, 190, 27, 410, 0.26], ["eule", 0, 0, 22, 0, 0.3]];
  const TIER_HOEHE = { fuchs: 110, hase: 130, igel: 68, eichhoernchen: 96, eule: 92 };     // Höhe des Tiers auf seiner 120×140-Leinwand
  const KEGEL = [[70, [255, 190, 90]], [310, [255, 96, 150]]];
  const RAUCH = [178, 168, 152];
  const rgb = (c, a) => a == null ? `rgb(${c[0] | 0},${c[1] | 0},${c[2] | 0})` : `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
  const mix = (a, b, t) => { t = Math.max(0, Math.min(1, t)); return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]; };
  const sin = Math.sin, cos = Math.cos, PI = Math.PI;

  function zufall(saat) {                         // kleiner Zufall mit Saat (mulberry32)
    let a = saat >>> 0;
    const f = () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    f.uni = (x, y) => x + (y - x) * f();
    f.int = (x, y) => x + Math.floor(f() * (y - x + 1));
    f.wahl = (l) => l[Math.floor(f() * l.length)];
    return f;
  }

  // ---------------------------------------------------------------- Boxenwand würfeln (der Riese steht immer in der Mitte)
  const RIESE = { x: 128, w: 124, teile: [["riese", 96], ["mhm", 30, 6], ["horn", 14, 30]], riese: true };
  const hoehe = (teile) => teile.reduce((s, t) => s + t[1] + 1.5, 0);
  function seitenstapel(r, aussen) {
    for (let i = 0; i < 40; i++) {
      let teile;
      if (aussen) {
        teile = [["sub", r.wahl([30, 34, 36, 40])]];
        for (let k = r.int(2, 4); k > 0; k--) teile.push(["line", 10]);
        teile = teile.concat(r.wahl([[["mid", 18], ["horn", 12]], [["horn", 12]], [["mid", 16]], [["line", 10], ["horn", 12]]]));
      } else {
        teile = r.wahl([[["sub", 44], ["sub", 44]], [["sub2", 30], ["sub", 44]], [["sub", 44], ["sub2", 30]], [["sub2", 30], ["sub2", 30]], [["sub", 48]], [["sub", 40], ["sub2", 28], ["sub", 40]]]).slice();
        teile = teile.concat(r.wahl([[["mid", 22], ["horn", 14]], [["mid", 20], ["horn", 12, 3]], [["horn", 14], ["mid", 18, 6]], [["mid", 20]], [["line", 10], ["line", 10], ["horn", 12]], [["mid", 18], ["mid", 18, 4], ["horn", 12, 6]]]));
      }
      const h = hoehe(teile);
      if (h >= 64 && h <= 136) return teile;
    }
    return [["sub", 44], ["mid", 20], ["horn", 12]];
  }
  function wandWuerfeln(r) {
    const stapel = [];
    for (const seite of [-1, 1]) {
      const aussen = r.int(30, 36), rest = 116 - aussen, a = r.int(38, rest - 38);
      const breiten = seite < 0 ? [aussen, a, rest - a] : [rest - a, a, aussen];
      const reihe = [], hoehen = [];
      breiten.forEach((w, i) => {
        const istAussen = (seite < 0 && i === 0) || (seite > 0 && i === 2);
        let teile;
        for (let k = 0; k < 12; k++) { teile = seitenstapel(r, istAussen); if (!hoehen.length || Math.abs(hoehe(teile) - hoehen[hoehen.length - 1]) >= 9) break; }
        hoehen.push(hoehe(teile)); reihe.push([w, teile]);
      });
      let x = seite < 0 ? 6 : 254;
      for (const [w, teile] of reihe) { stapel.push({ x, w, teile }); x += w + 2; }
      if (seite < 0) stapel.push(RIESE);
    }
    return stapel;
  }

  // ---------------------------------------------------------------- das Bild
  class Ruhebild {
    constructor(saat) {
      this.saat = saat == null ? (Date.now() & 0xffffff) : saat;
      const r = this.r = zufall(this.saat);
      this.stapel = wandWuerfeln(r);
      this.t0 = performance.now() / 1000;
      this.pegel = 0; this.puls = 0; this.schritt = -1; this.schrittZeit = 0; this.letzt = null;
      this.noten = []; this.notenSchlag = -1; this.spritzer = []; this.spur = [];
      this.enteTauch = 0; this.enteTauchNaechst = 14 + r.uni(0, 12); this.enteGespritzt = null;
      this.froschSprung = null; this.froschNaechst = 35 + r.uni(0, 30); this.froschGespritzt = null;
      this.joint = true; this.gansPose = 0; this.gansPoseBis = 6; this.rauch = []; this.rauchNaechst = 0; this.ausgeatmet = -1;
      this.partySoll = false; this.partyF = 0; this.partyRichtung = 0; this.viertel = 0; this.bildZeit = null;
      this.spielte = -99;                                      // wann zuletzt Musik lief (kurze Lücken beenden die Party nicht)
      this.schnuppe = null; this.schnuppeNaechst = 5 + r.uni(0, 8); this.schnuppen = 0;   // Sternschnuppen (ab 1.61)
      this.bilder = new Map(); this.zeiten = []; this.versatz = [];
      this.key = "";
      this.rezept(r);
    }
    rezept(r) {
      this.kisten = []; this.treiber = []; this.spitzen = []; this.treiberStapel = [];
      for (const st of this.stapel) {
        let y = BODEN;
        for (const t of st.teile) {
          const art = t[0], h = t[1], ein = t[2] || 0, xx = st.x + ein, ww = st.w - 2 * ein;
          y -= h;
          this.kisten.push([art, xx, y, ww, h]);
          const cx = xx + ww / 2, cy = y + h / 2;
          if (art === "sub" || art === "riese" || art === "mid") this.treiber.push([cx, cy, Math.min(ww, h) / 2 - (art === "riese" ? 5 : art === "sub" ? 4 : 3), art]);
          else if (art === "sub2") { const rr = Math.min(ww / 2, h) / 2 - 3; this.treiber.push([xx + ww / 4, cy, rr, "sub"], [xx + 3 * ww / 4, cy, rr, "sub"]); }
          else if (art === "line") { const n = Math.max(1, Math.floor(ww / 11)); for (let i = 0; i < n; i++) this.treiber.push([xx + ww * (i + 0.5) / n, cy, Math.min(ww / n, h) / 2 - 1.5, "line"]); }
          else if (art === "mhm") { const rr = h / 2 - 3; this.treiber.push([xx + rr + 4, cy, rr, "mid"], [xx + ww - rr - 4, cy, rr, "mid"]); }
          y -= 1.5;
        }
        while (this.treiberStapel.length < this.treiber.length) this.treiberStapel.push(this.spitzen.length);
        this.spitzen.push([st.x + st.w / 2, y + 1.5]);
      }
      this.rieseI = this.stapel.indexOf(RIESE);
      this.sterne = [];
      for (let i = 0; i < 20; i++) {
        const x = r.uni(8, 372);
        let oben = Math.min(80, ...this.spitzen.filter(([sx]) => Math.abs(sx - x) < 30).map(([, sy]) => sy));
        if (x > 330 && x < 368) oben = Math.min(oben, 60);
        let y = r.uni(4, Math.max(6, oben - 10));
        if (x > 336 && x < 366 && y < 28) y = r.uni(30, Math.max(31, oben - 8));
        this.sterne.push([x, y, r.wahl([0.7, 0.9, 1.1, 1.3]), r.uni(2.5, 6.5), r.uni(0, 6.3)]);
      }
      this.boegen = []; this.lampen = [];
      let k = 0;
      for (let i = 0; i + 1 < this.spitzen.length; i++) {
        const [x1, y1] = this.spitzen[i], [x2, y2] = this.spitzen[i + 1], mx = (x1 + x2) / 2, my = Math.max(y1, y2) + 12;
        this.boegen.push([x1, y1, mx, my, x2, y2]);
        for (const t of [0.25, 0.5, 0.75]) {
          this.lampen.push([(1 - t) ** 2 * x1 + 2 * t * (1 - t) * mx + t * t * x2, (1 - t) ** 2 * y1 + 2 * t * (1 - t) * my + t * t * y2 + 1.6, KETTE[k % KETTE.length], r.uni(0, 6.3)]);
          k++;
        }
      }
      this.kugel = this.spitzen[this.rieseI]; this.pflanze = this.spitzen[1]; this.kerze = this.spitzen[this.spitzen.length - 2];
      this.herz = [this.stapel[1].x + 5 + r.uni(0, 4), BODEN - 38 - r.uni(0, 8)];
      this.stern = [RIESE.x + 9, 84];
      this.zahl = [this.stapel[this.rieseI + 1].x + 3, BODEN - 42 - r.uni(0, 6)];
      this.lampe = [RIESE.x + RIESE.w - 6, BODEN - 5];
      this.gluehw = [[90, 190], [240, 186], [320, 196], [30, 160], [205, 180], [350, 150], [120, 150], [160, 205], [290, 162]].map(([x, y]) => [x, y, r.uni(0.3, 0.7), r.uni(0, 6.3), r.uni(2, 4)]);
      this.blaetter = [[105, 221, 14, 4.5, false, 0.4], [275, 222, 12, 4, true, 2.1], [150, 230, 9, 3, false, 4.0], [232, 233, 10, 3.2, false, 5.1], [318, 213, 8, 2.6, false, 1.2]];
      this.halme = [];
      for (let x0 = 5; x0 < 380; x0 += 14) if (r() < 0.7) this.halme.push([x0 + r.uni(-3, 3), r.uni(16, 34), r.uni(-4, 4), r.wahl([BLATT, BLATT2, BLATT3, HALM]), r.uni(0, 6.3)]);
      this.kolben = [[38, 40], [112, 30], [268, 34], [334, 46]];
    }

    // Skizze → Bildpunkte. Quer: ganz hinein (Ränder mit Himmel und Ufer gefüllt). Hoch: größer, Ufer unten, oben viel Himmel.
    lage(W, H) {
      const k = W > H ? Math.min(W / SB, H / SH) : Math.min(H / SH, W / SB * 1.3);   // hoch: etwas größer, der Frosch bleibt am Rand im Bild
      this.k = k; this.x0 = (W - SB * k) / 2; this.y0 = W > H ? (H - SH * k) / 2 : H - SH * k;
      this.W = W; this.H = H;
    }
    P(x, y) { return [this.x0 + x * this.k, this.y0 + y * this.k]; }
    L(v) { return v * this.k; }

    // ---------------------------------------------------------------- einmal vorzeichnen
    aufbauen(W, H) {
      this.lage(W, H);
      const hinten = this.hinten = document.createElement("canvas");
      hinten.width = W; hinten.height = H;
      const g = hinten.getContext("2d");
      g.fillStyle = rgb(HIMMEL); g.fillRect(0, 0, W, H);
      // Hochformat: zusätzlicher Himmel oberhalb der Skizze bekommt eigene Sterne
      this.extraSterne = [];
      const rz = zufall(this.saat + 9), ufer = this.P(0, BODEN - 2)[1];
      if (this.y0 > 20) for (let i = 0; i < 26; i++) this.extraSterne.push([rz.uni(6, W - 6), rz.uni(6, this.y0 + this.L(10)), rz.wahl([0.8, 1.0, 1.3]), rz.uni(2.5, 6.5), rz.uni(0, 6.3)]);
      if (this.x0 > 20) for (const seite of [0, 1]) for (let i = 0; i < 10; i++)          // quer: auch neben der Wand ist Himmel
        this.extraSterne.push([seite ? rz.uni(W - this.x0 + 6, W - 6) : rz.uni(6, this.x0 - 6), rz.uni(this.y0 + 4, ufer * 0.75), rz.wahl([0.8, 1.0, 1.3]), rz.uni(2.5, 6.5), rz.uni(0, 6.3)]);
      // Mond (Sichel) – im Hochformat in die sichtbare Ecke
      let [mx, my] = this.P(352, 16);
      if (mx > W - this.L(14) || this.y0 > 40) { mx = Math.min(mx, W - this.L(16)); my = this.y0 > 40 ? Math.max(this.L(20), this.y0 * 0.35) : my; }
      this.mond = [mx, my];
      leuchten(g, MOND, mx, my, this.L(17), 0.22);
      kreis(g, mx, my, this.L(8), MOND);
      kreis(g, mx + this.L(4), my - this.L(2), this.L(6.5), HIMMEL);
      const leer = this.leer = document.createElement("canvas");               // Party: Himmel ohne Boxen (zum Wackeln)
      leer.width = W; leer.height = H;
      const gl = leer.getContext("2d");
      gl.drawImage(hinten, 0, 0);
      for (const [art, x, y, w, h] of this.kisten) this.kiste(g, art, x, y, w, h);
      for (const [cx, cy, r, art] of this.treiber) this.membran(g, cx, cy, r, 0, art, true);
      g.strokeStyle = rgb([90, 74, 54]); g.lineWidth = Math.max(1, this.L(0.8));
      gl.strokeStyle = g.strokeStyle; gl.lineWidth = g.lineWidth;
      for (const [x1, y1, mx_, my_, x2, y2] of this.boegen) {
        const a = this.P(x1, y1), m = this.P(mx_, my_), b = this.P(x2, y2);
        for (const c of [g, gl]) { c.beginPath(); c.moveTo(a[0], a[1]); c.quadraticCurveTo(m[0], m[1], b[0], b[1]); c.stroke(); }
      }
      const [kx, ky] = this.kugel;
      linie(g, this.P(kx, ky), this.P(kx, ky - 6), [90, 74, 54], Math.max(1, this.L(0.8)));
      const [px, py] = this.pflanze;
      poly(g, [this.P(px - 5, py), this.P(px + 5, py), this.P(px + 4, py - 7), this.P(px - 4, py - 7)], [160, 82, 45]);
      linie(g, this.P(px - 4.6, py - 6), this.P(px + 4.6, py - 6), [120, 60, 32], Math.max(1, this.L(1)));
      for (const pfad of [[[px, py - 7], [px - 4, py - 12], [px - 5, py - 16], [px - 3, py - 19]], [[px, py - 7], [px + 3.5, py - 11], [px + 5, py - 16], [px + 4, py - 20]], [[px, py - 7], [px, py - 12], [px, py - 17]]])
        linien(g, pfad.map((q) => this.P(q[0], q[1])), [61, 160, 100], Math.max(2, this.L(1.4)));
      for (const q of [[px - 3, py - 19], [px + 4, py - 20], [px, py - 17], [px - 4.5, py - 13]]) this.oval(g, [77, 170, 110], q[0], q[1], 1.8, 1.1);
      const [cx, cy] = this.kerze, a = this.P(cx - 2.5, cy - 9);
      g.fillStyle = rgb(CHAMP); g.fillRect(a[0], a[1], this.L(5), this.L(9));
      g.fillStyle = rgb([200, 190, 170]); g.fillRect(a[0], a[1], this.L(5), Math.max(1, this.L(1.2)));
      this.herzMalen(g, this.herz[0], this.herz[1], 3.2, ROSA);
      this.sternMalen(g, this.stern[0], this.stern[1], 4, GELB);
      this.zahlMalen(g);
      // vorn: Ufer, Bewuchs, Efeu, Teich
      const vorn = this.vorn = document.createElement("canvas");
      vorn.width = W; vorn.height = H;
      const v = vorn.getContext("2d");
      const boden = this.P(0, BODEN)[1];
      v.fillStyle = rgb(ERDE); v.fillRect(0, boden, W, H - boden);
      linie(v, [0, boden], [W, boden], RAND, Math.max(1, this.L(1)));
      this.efeu(v); this.bewuchs(v);
      const [tx, ty] = this.P(190, 214), rx = this.L(150), ry = this.L(24);
      ell(v, WASSER_RAND, tx, ty, rx + this.L(4), ry + this.L(3));
      ell(v, WASSER, tx, ty, rx, ry);
      v.beginPath(); v.ellipse(tx, ty, rx * 0.64, ry * 0.54, 0, 0, 2 * PI); v.strokeStyle = rgb(WASSER_LINIE); v.lineWidth = 1; v.stroke();
      this.teich = [tx, ty, rx, ry];
      for (const x of [6, 44, 70, 320, 342, 376]) this.oval(v, [34, 27, 21], x, 244, 9, 4);
      this.stapelRect = this.stapel.map((st, i) => {
        const a = this.P(st.x - 1, this.spitzen[i][1] - 24), b = this.P(st.x + st.w + 1, BODEN + 0.5);
        return [Math.max(0, Math.floor(a[0])), Math.max(0, Math.floor(a[1])), Math.ceil(b[0] - Math.max(0, a[0])), Math.ceil(b[1] - Math.max(0, a[1]))];
      });
      this.versatz = this.stapel.map(() => [0, 0]);
      this.bilder = new Map(); this.vorratListe = null;
      this.key = W + "x" + H;
    }
    oval(g, farbe, x, y, a, b, rand) {
      const p = this.P(x, y);
      g.beginPath(); g.ellipse(p[0], p[1], Math.max(0.5, this.L(a)), Math.max(0.5, this.L(b)), 0, 0, 2 * PI);
      if (rand) { g.strokeStyle = rgb(farbe); g.lineWidth = 1; g.stroke(); } else { g.fillStyle = rgb(farbe); g.fill(); }
    }
    kiste(g, art, x, y, w, h) {
      const a = this.P(x, y), wd = this.L(w), hd = this.L(h), rr = this.L(2);
      g.beginPath(); g.roundRect ? g.roundRect(a[0], a[1], wd, hd, rr) : g.rect(a[0], a[1], wd, hd);
      g.fillStyle = rgb(KAB); g.fill(); g.strokeStyle = rgb(RAND); g.lineWidth = Math.max(1, this.L(0.6)); g.stroke();
      if (wd > this.L(14) && hd > this.L(9)) for (const [qx, qy] of [[2.2, 2.2], [w - 2.2, 2.2], [2.2, h - 2.2], [w - 2.2, h - 2.2]]) kreis(g, a[0] + this.L(qx), a[1] + this.L(qy), Math.max(1, this.L(0.7)), RAND);
      if (art === "horn" || art === "mhm") {
        let hx = x, hw = w;
        if (art === "mhm") { const r = h / 2 - 3; hx = x + 2 * r + 8; hw = w - 4 * r - 16; }
        const pts = [this.P(hx + 3, y + 2), this.P(hx + hw - 3, y + 2), this.P(hx + hw - hw * 0.22, y + h - 2), this.P(hx + hw * 0.22, y + h - 2)];
        poly(g, pts, SCHWARZ, GOLD, Math.max(1, this.L(0.6)));
        linie(g, this.P(hx + hw * 0.4, y + h - 2.5), this.P(hx + hw * 0.6, y + h - 2.5), [70, 52, 26], Math.max(1, this.L(0.6)));
      }
    }
    membran(g, cx, cy, r, hub, art, ruhe, d) {
      let [x, y] = this.P(cx, cy);
      const R = this.L(r);
      if (d) { x += d[0]; y += d[1]; }
      if (ruhe) kreis(g, x, y, R, SCHWARZ, RAND, Math.max(1, this.L(0.6)));
      else kreis(g, x, y, Math.max(1, R - this.L(0.7)), SCHWARZ);
      const ring = R * 0.66 * (1 + 0.16 * hub), kappe = Math.max(1.5, R * 0.27 * (1 + 0.3 * hub));
      kreis(g, x, y, Math.max(1, ring), null, hub > 0.05 ? mix(GOLD, GOLD2, hub) : GOLD, Math.max(1, this.L(0.6)));
      kreis(g, x, y, kappe, mix(KAPPE, [70, 56, 42], hub));
      if (R > this.L(6)) kreis(g, x - kappe * 0.3, y - kappe * 0.3, Math.max(1, kappe * 0.28), mix(KAPPE, GOLD, 0.25 + 0.4 * hub));
    }
    herzMalen(g, x, y, gr, farbe) {
      const pts = [];
      for (let i = 0; i < 24; i++) {
        const a = i / 24 * 2 * PI, hx = 16 * sin(a) ** 3, hy = -(13 * cos(a) - 5 * cos(2 * a) - 2 * cos(3 * a) - cos(4 * a));
        pts.push(this.P(x + hx / 16 * gr, y + hy / 16 * gr));
      }
      poly(g, pts, farbe);
    }
    sternMalen(g, x, y, gr, farbe) {
      const pts = [];
      for (let i = 0; i < 10; i++) { const a = -PI / 2 + i * PI / 5, rr = i % 2 ? gr * 0.42 : gr; pts.push(this.P(x + cos(a) * rr, y + sin(a) * rr)); }
      poly(g, pts, farbe);
    }
    zahlMalen(g) {                                  // dezentes, verblichenes „161“ – klein, schräg aufgeklebt
      const [x, y] = this.zahl, p = this.P(x, y), w = this.L(15), h = this.L(7);
      g.save(); g.translate(p[0], p[1] + h * 0.5); g.rotate(-6 * PI / 180);
      g.beginPath(); g.roundRect ? g.roundRect(0, -h / 2, w, h, this.L(1)) : g.rect(0, -h / 2, w, h); g.fillStyle = rgb([50, 41, 33]); g.fill();
      g.fillStyle = rgb([112, 102, 88]); g.font = `${Math.max(7, h * 0.85)}px system-ui, sans-serif`; g.textAlign = "center"; g.textBaseline = "middle";
      g.fillText("161", w / 2, 0.5);
      g.restore();
    }
    efeu(g) {
      const r = zufall(this.saat + 3);
      const ziele = [[7, this.spitzen[0][1] + 8, 1], [373, this.spitzen[this.spitzen.length - 1][1] + 8, -1], [RIESE.x + 2, 118, 1], [RIESE.x + RIESE.w - 2, 132, -1]];
      for (const [x, y1, sg] of ziele) {
        let y = BODEN; const pts = [this.P(x, BODEN)], bl = [];
        while (y > y1) {
          y -= 8; const dx = r.uni(-3, 3);
          pts.push(this.P(x + sg * 2 + dx, y + 4), this.P(x + dx, y));
          bl.push([x + dx + sg * 3, y, BLATT], [x + dx - sg * 2, y + 4, BLATT3]);
        }
        linien(g, pts, BLATT2, Math.max(1, this.L(0.8)));
        for (const [bx, by, f] of bl) this.oval(g, f, bx, by, f === BLATT ? 2.6 : 2.2, f === BLATT ? 1.6 : 1.4);
      }
    }
    bewuchs(g) {
      const r = zufall(this.saat + 5);
      for (const [x, y, a, b, f] of [[160, 176, 16, 9, BLATT2], [170, 172, 10, 7, BLATT], [151, 173, 8, 6, BLATT], [300, 177, 13, 7, BLATT2], [292, 173, 8, 6, BLATT], [72, 177, 11, 6, BLATT2], [222, 176, 9, 5, BLATT2], [352, 176, 7, 5, BLATT2]])
        this.oval(g, f, x, y, a, b);
      for (let x0 = 3; x0 < 380; x0 += 4) {
        if (r() < 0.7) {
          const h = r.uni(5, 16), lean = r.uni(-4, 4), f = r.wahl([BLATT, BLATT2, BLATT3, HALM]);
          linien(g, [this.P(x0, 178), this.P(x0 + lean / 2, 178 - h / 2), this.P(x0 + lean, 178 - h)], f, Math.max(1, this.L(1.4)));
        }
      }
      for (const x0 of [12, 20, 26, 34, 348, 356, 364, 372]) linie(g, this.P(x0, 238), this.P(x0 + r.uni(-2, 2), 206), HALM, Math.max(1, this.L(1.2)));
    }

    // ---------------------------------------------------------------- Takt und Lautstärke aus dem Web-Ton
    hoeren(z, jetzt) {
      const dt = this.letzt == null ? 0.1 : Math.max(0, Math.min(0.5, jetzt - this.letzt));
      this.letzt = jetzt;
      const spitze = z ? Math.max(z[13], z[14]) : 0;
      const db = 20 * Math.log10(Math.max(1e-6, spitze)), roh = Math.max(0, Math.min(1, (db + 48) / 44));
      if (roh > this.pegel) this.pegel += (roh - this.pegel) * Math.min(1, dt * 10);
      else this.pegel = Math.max(roh, this.pegel - dt * 0.6);
      const spielt = !!(z && z[0] > 0.5);
      let puls = 0, schlag = -1;
      if (spielt) {
        const st = z[1] | 0;
        if (st !== this.schritt) { this.schritt = st; this.schrittZeit = jetzt; }
        const bpm = Math.max(40, Math.min(300, z[4] || 120));
        const pos = (st + Math.min(1, (jetzt - this.schrittZeit) * bpm * 4 / 60)) / 4;
        puls = (1 - (pos % 1)) ** 2.2;
        schlag = Math.floor(pos) + (z[18] | 0) * 4;
        this.viertel = schlag + (pos % 1);
      } else {
        this.schritt = -1;
        this.viertel = (jetzt - this.t0) * 2;
        if (this.pegel > 0.05) puls = 0.5 + 0.5 * sin(jetzt * 5);
      }
      return [this.pegel, puls * this.pegel, schlag, spielt];
    }

    // ---------------------------------------------------------------- je Bild
    zeichnen(g, W, H, jetzt, z) {
      const tm = performance.now();
      if (this.key !== W + "x" + H) this.aufbauen(W, H);
      const t = jetzt - this.t0, dt = this.bildZeit == null ? 0.1 : Math.max(0, Math.min(0.5, jetzt - this.bildZeit));
      this.bildZeit = jetzt;
      const [pegel, puls, schlag, spielt] = this.hoeren(z, jetzt);
      this.puls = puls;
      const musik = pegel > 0.03;
      const alt = this.partyF;
      if (spielt) this.spielte = jetzt;
      this.partyF = this.partySoll && (spielt || jetzt - this.spielte < 2.5) ? Math.min(1, alt + dt / 1.8) : Math.max(0, alt - dt / 2.6);
      this.partyRichtung = Math.sign(this.partyF - alt);
      const pf = this.partyF;
      this.vorrat();
      g.globalCompositeOperation = "source-over";
      g.drawImage(this.hinten, 0, 0);
      if (pf > 0) {                                   // Party: nur die Stapel neu auflegen, die gerade wackeln
        this.wackeln(pf);
        this.stapelRect.forEach(([x, y, w, h], i) => {
          const [dx, dy] = this.versatz[i];
          if (dx || dy) { g.drawImage(this.leer, x, y, w, h, x, y, w, h); g.drawImage(this.hinten, x, y, w, h, x + dx, y + dy, w, h); }
        });
      } else this.versatz = this.stapel.map(() => [0, 0]);
      this.sterneMalen(g, t);
      this.schnuppeMalen(g, t, pf);
      if (musik) { this.membranen(g, puls, pegel, pf); this.kugelLicht(g, t, puls, pegel, pf); }
      this.kugelMalen(g, t, musik);
      this.lichterkette(g, t, puls, pegel, musik, pf);
      this.kerzeMalen(g, t);
      const lp = this.P(this.lampe[0], this.lampe[1]), dl = this.versatz[this.rieseI];
      lp[0] += dl[0]; lp[1] += dl[1];
      leuchten(g, [255, 150, 30], lp[0], lp[1], this.L(5), 0.55 + 0.15 * sin(t * 1.3));
      kreis(g, lp[0], lp[1], Math.max(1, this.L(1.8)), mix([120, 60, 10], [255, 170, 60], 0.6 + 0.3 * sin(t * 1.3)));
      if (pf > 0.35) this.kegel(g, t, pf);
      g.drawImage(this.vorn, 0, 0);
      if (pf > 0) this.tiere(g, pf);
      this.halmeMalen(g, t, pegel);
      this.gans(g, t, jetzt, pf);
      this.wasser(g, t, puls, pegel, musik);
      this.blaetterMalen(g, t);
      this.spritzerMalen(g, jetzt);
      this.ente(g, t, jetzt);
      this.frosch(g, t, jetzt, puls, musik);
      this.schilf(g, t);
      this.notenMalen(g, jetzt, schlag, spielt, pegel);
      this.rauchMalen(g, jetzt);
      this.gluehwuermchen(g, t, pegel);
      this.zeiten.push(performance.now() - tm);
      if (this.zeiten.length > 50) this.zeiten.shift();
    }
    party() { return this.partyF > 0; }
    takt() { const ph = ((this.viertel % 1) + 1) % 1; return [ph, Math.exp(-5 * ph)]; }
    wackeln(pf) {
      const p = this.takt()[1], n = Math.floor(this.viertel);
      this.versatz = this.stapel.map((_, i) => {
        if (i === this.rieseI) return [0, -Math.round(this.L(1) * p * pf)];
        const sg = (i + n) % 2 ? 1 : -1;
        return [Math.round(this.L(0.9) * p * pf * sg), -Math.round(this.L(0.7) * p * pf * ((i + n) % 2))];
      });
    }
    // ---------------------------------------------------------------- fertige Bildchen (je Bild höchstens eines neu)
    bild(key, bauen) { let b = this.bilder.get(key); if (!b) { b = bauen(); this.bilder.set(key, b); } return b; }
    vorrat() {
      if (!window.tekkGans || !window.tekkTiere) return;
      if (!this.vorratListe || this.vorratJoint !== this.joint) {
        this.vorratJoint = this.joint;
        const l = [];
        for (let p = 0; p < tekkGans.POSEN; p++) for (const bl of [false, true]) l.push(["sitz", p, bl, this.joint]);
        for (let i = 0; i < TANZ_BILDER; i++) l.push(["tanz", i]);
        for (const [n] of TIER_PLAETZE) for (const ne of [-1, 1]) for (const ho of [0, 1]) l.push(["tier", n, ne, ho]);
        this.vorratListe = l;
      }
      for (const k of this.vorratListe) { const key = k.join(":"); if (!this.bilder.has(key)) { this.bauen(k); return; } }
    }
    bauen(k) { return this.bild(k.join(":"), () => k[0] === "sitz" ? this.bauSitz(k[1], k[2], k[3]) : k[0] === "tanz" ? this.bauTanz(k[1]) : this.bauTier(k[1], k[2], k[3])); }
    gansMass(hoehe = GANS_HOEHE) { return hoehe * this.k / tekkGans.SITZ.h; }
    bauSitz(pose, blinzeln, joint) {
      const r = tekkGans.SITZ, m = this.gansMass(GANS_SITZ_HOEHE), c = document.createElement("canvas");
      c.width = Math.ceil(r.w * m); c.height = Math.ceil(r.h * m);
      const x = c.getContext("2d");
      x.setTransform(-m, 0, 0, m, c.width + r.x * m, -r.y * m);       // gespiegelt: sie schaut zur Mitte
      const a = tekkGans.sitz(x, pose, blinzeln, joint);
      const ort = (q) => q ? [c.width - (q[0] - r.x) * m, (q[1] - r.y) * m] : null;
      return { c, anker: ort([400, r.boden]), glut: ort(a.glut), mund: ort(a.mund) };
    }
    bauTanz(i) {
      const r = tekkGans.TANZ, m = this.gansMass(), c = document.createElement("canvas"), ph = (i + 0.5) / TANZ_BILDER;
      c.width = Math.ceil(r.w * m); c.height = Math.ceil(r.h * m);
      const x = c.getContext("2d");
      x.setTransform(m, 0, 0, m, -r.x * m, -r.y * m);
      tekkGans.tanz(x, i * 0.37, Math.exp(-5 * ((ph * 2) % 1)), ph);
      return { c, anker: [(400 - r.x) * m, (r.boden - r.y) * m] };
    }
    bauTier(name, neigung, hoch) {
      const hoehe = TIER_PLAETZE.find((t) => t[0] === name)[3], m = hoehe * this.k / TIER_HOEHE[name], [lw, lh] = tekkTiere.LEINWAND;
      const c = document.createElement("canvas");
      c.width = Math.ceil(lw * m); c.height = Math.ceil(lh * m);
      const x = c.getContext("2d");
      x.setTransform(m, 0, 0, m, 0, 0);
      tekkTiere.malen(x, name, neigung, hoch);
      return { c, anker: [tekkTiere.FUSS[0] * m, tekkTiere.FUSS[1] * m] };
    }
    kegel(g, t, pf) {                                  // zwei Lichtkegel von oben (Gold, Rosa), schwenken langsam
      const p = this.takt()[1];
      g.globalCompositeOperation = "lighter";
      KEGEL.forEach(([qx, farbe], k) => {
        const w = (-0.42 + 0.84 * (0.5 + 0.5 * sin(t * (0.45 + 0.12 * k) + k * 2.1))), q = this.P(qx, -8), lang = this.L(205), br = this.L(30);
        const m = [q[0] + sin(w) * lang, q[1] + cos(w) * lang], ex = cos(w), ey = -sin(w);
        for (const [b, a] of [[1, 0.05], [0.7, 0.05], [0.42, 0.06]]) {
          g.beginPath(); g.moveTo(q[0], q[1]); g.lineTo(m[0] - ex * br * b, m[1] - ey * br * b); g.lineTo(m[0] + ex * br * b, m[1] + ey * br * b); g.closePath();
          g.fillStyle = rgb(farbe, a * (pf > 0.8 && p > 0.5 ? 2 : 1) * pf); g.fill();
        }
      });
      g.globalCompositeOperation = "source-over";
    }
    // ---------------------------------------------------------------- die Gans
    gans(g, t, jetzt, pf) {
      if (!window.tekkGans) return;
      const sitz = this.P(Math.min(GANS_SITZ[0], (this.W - this.x0) / this.k - 44), GANS_SITZ[1]);   // hoch: nicht über den Rand
      if (pf <= 0) { this.gansRuhig(g, t, jetzt, sitz); return; }
      const mitte = this.P(GANS_TANZ[0], GANS_TANZ[1]);
      let weg = Math.min(1, pf * 1.5); weg = weg * weg * (3 - 2 * weg);
      const x = sitz[0] + (mitte[0] - sitz[0]) * weg;
      let y = sitz[1] + (mitte[1] - sitz[1]) * weg;
      if (weg > 0 && weg < 1) y -= this.L(3) * Math.abs(sin(PI * this.viertel));
      const i = Math.floor(((this.viertel % 2 + 2) % 2) / 2 * TANZ_BILDER) % TANZ_BILDER;
      const b = this.bauen(["tanz", i]);
      const f = weg < 1 ? 1 + (GANS_SITZ_HOEHE / GANS_HOEHE - 1) * (1 - weg) : 1;   // vorn am Ufer ist sie größer
      const bw = b.c.width * f, bh = b.c.height * f, ax = b.anker[0] * f, ay = b.anker[1] * f;
      if (weg < 1 && this.partyRichtung > 0) {           // auf dem Weg zur Mitte schaut sie nach links
        g.save(); g.translate(x, 0); g.scale(-1, 1); g.drawImage(b.c, -ax, y - ay, bw, bh); g.restore();
      } else g.drawImage(b.c, x - ax, y - ay, bw, bh);
    }
    gansRuhig(g, t, jetzt, sitz) {
      const zug = this.joint ? t % 17 : 99;
      if (t > this.gansPoseBis) { this.gansPose = this.r.wahl([0, 0, 0, 1, 1, 2, 2, 3]); this.gansPoseBis = t + this.r.uni(4, 9); }
      const pose = zug > 9 && zug < 12.5 ? 0 : this.gansPose, blinzeln = (t % 4.3) < 0.16 && pose !== 3;
      const b = this.bauen(["sitz", pose, blinzeln, this.joint]);
      const x0 = sitz[0] - b.anker[0], y0 = sitz[1] - b.anker[1];
      g.drawImage(b.c, x0, y0);
      if (!this.joint || !b.glut) return;
      const gx = x0 + b.glut[0], gy = y0 + b.glut[1];
      const zieht = zug > 9.6 && zug < 11 ? Math.max(0, sin((zug - 9.6) / 1.4 * PI)) : 0, h = Math.min(1, 0.7 + 0.15 * sin(t * 3.1) + 0.3 * zieht);
      leuchten(g, [255, 110, 20], gx, gy, this.L(3.2 + 2.4 * zieht), h);
      kreis(g, gx, gy, Math.max(1.5, this.L(0.9)), mix([200, 60, 20], [255, 220, 120], h - 0.3 + 0.3 * zieht));
      if (jetzt > this.rauchNaechst && this.rauch.length < 14) { this.rauchNaechst = jetzt + 0.5; this.rauch.push([gx, gy - this.L(0.8), jetzt, 0.5, this.r.uni(-1, 1)]); }
      const runde = Math.floor(t / 17);
      if (zug > 11.8 && this.ausgeatmet !== runde && b.mund) {
        this.ausgeatmet = runde;
        const mx = x0 + b.mund[0], my = y0 + b.mund[1];
        for (let k = 0; k < 3; k++) this.rauch.push([mx - this.L(2) * k, my - this.L(1) * k, jetzt + 0.35 * k, 1, this.r.uni(-1, 1)]);
      }
    }
    rauchMalen(g, jetzt) {
      this.rauch = this.rauch.filter(([x, y, geb, gr, drift]) => {
        const alter = jetzt - geb;
        if (alter > 4) return false;
        if (alter < 0) return true;
        const f = alter / 4, rx = x + drift * this.L(3) * alter + this.L(1.5) * sin(alter * 1.7 + drift * 3), ry = y - this.L(4.5) * alter;
        const r = Math.max(1.5, this.L((0.9 + 2.6 * f) * (gr >= 1 ? 1.6 : 1))), a = (1 - f) * (gr >= 1 ? 0.75 : 0.55);
        g.beginPath(); g.arc(rx, ry, r, 0, 2 * PI);
        if (gr >= 1) { g.strokeStyle = rgb(RAUCH, a); g.lineWidth = Math.max(1, r / 3); g.stroke(); }
        else { g.fillStyle = rgb(RAUCH, a * 0.6); g.fill(); }
        return true;
      });
    }
    // ---------------------------------------------------------------- die Waldtiere tanzen mit
    tiere(g, pf) {
      if (!window.tekkTiere) return;
      const [ph] = this.takt(), neigung = Math.floor(this.viertel) % 2 ? 1 : -1, hoch = ph < 0.28 ? 0 : 1;
      const sprung = this.L(2.6) * sin(PI * Math.min(1, Math.max(0, (ph - 0.25) / 0.75)));
      for (const [name, x, y, , von, spaet] of TIER_PLAETZE) {
        let f = Math.max(0, Math.min(1, (pf - spaet) / (1 - spaet)));
        if (f <= 0) continue;
        f = f * f * (3 - 2 * f);
        let px, py, hop = sprung;
        if (name === "eule") {                           // die Eule landet oben auf dem äußersten Stapel rechts
          let ei = this.spitzen.length - 1;
          if (this.P(this.spitzen[ei][0] + 10, 0)[0] > this.W) ei = this.rieseI + 1;        // hoch: der äußere Stapel ist abgeschnitten
          const [sx, sy] = this.spitzen[ei], d = this.versatz[ei], z = this.P(sx, sy), st = this.P(400, -20);
          px = st[0] + (z[0] - st[0]) * f + d[0]; py = st[1] + (z[1] - st[1]) * f + d[1] - this.L(6) * sin(PI * f); hop = 0;
        } else { const z = this.P(x, y), st = this.P(von, y); px = st[0] + (z[0] - st[0]) * f; py = z[1]; }
        const b = this.bauen(["tier", name, neigung, hoch]);
        g.drawImage(b.c, px - b.anker[0], py - b.anker[1] - hop);
      }
    }
    /* hin und wieder eine Sternschnuppe: schräg nach unten über den Himmel, verglüht, bevor sie eine Box erreicht */
    schnuppeMalen(g, t, pf) {
      if (!this.schnuppe) {
        if (t < this.schnuppeNaechst) return;
        const rechts = Math.random() < 0.5, weit = 80 + Math.random() * 60;
        const x = rechts ? 10 + Math.random() * (360 - weit) : 10 + weit + Math.random() * (360 - weit), xe = x + (rechts ? weit : -weit);
        const unter = this.spitzen.filter(([sx]) => sx > Math.min(x, xe) - 30 && sx < Math.max(x, xe) + 30).map(([, sy]) => sy);
        const oben = Math.min(60, ...unter) - 6;
        const y = 3 + Math.random() * Math.max(0.5, Math.min(16, oben - 8) - 3);
        const dy = Math.max(1, Math.min(weit * (0.3 + 0.2 * Math.random()), oben - y));
        this.schnuppe = [t, x, y, xe - x, dy, 1 + Math.random() * 0.5];
        this.schnuppen++;
        this.schnuppeNaechst = t + (pf > 0.5 ? 4 + Math.random() * 7 : 9 + Math.random() * 15);
      }
      const [t0, x, y, dx, dy, dauer] = this.schnuppe, u = (t - t0) / dauer;
      if (u >= 1 || u < 0) { this.schnuppe = null; return; }
      const hell = Math.min(1, u * 6) * Math.min(1, (1 - u) / 0.45), kopf = u ** 0.8, schweif = 0.38, teile = 8;
      for (let i = 0; i < teile; i++) {
        const a = Math.max(0, kopf - schweif * (i + 1) / teile), b = Math.max(0, kopf - schweif * i / teile);
        if (b <= a) continue;
        const h = hell * (1 - i / teile) ** 1.4;
        linie(g, this.P(x + dx * a, y + dy * a), this.P(x + dx * b, y + dy * b), mix(HIMMEL, [255, 236, 190], h), i < 3 ? Math.max(1, this.L(1.5)) : Math.max(1, this.L(0.7)));
      }
      if (hell > 0.15) {
        const k = this.P(x + dx * kopf, y + dy * kopf);
        leuchten(g, [255, 220, 150], k[0], k[1], this.L(5), 0.75 * hell);
        kreis(g, k[0], k[1], Math.max(1, this.L(1.2)), mix(HIMMEL, [255, 248, 225], hell));
      }
    }
    sterneMalen(g, t) {
      for (const [x, y, r, d, ph] of this.sterne) { const p = this.P(x, y); kreis(g, p[0], p[1], Math.max(0.8, this.L(r)), mix(HIMMEL, MOND, 0.25 + 0.65 * (0.5 + 0.5 * sin(t * 2 * PI / d + ph)))); }
      for (const [x, y, r, d, ph] of this.extraSterne) kreis(g, x, y, Math.max(0.8, this.L(r)), mix(HIMMEL, MOND, 0.25 + 0.65 * (0.5 + 0.5 * sin(t * 2 * PI / d + ph))));
    }
    membranen(g, puls, pegel, pf) {
      const st = { riese: 1, sub: 0.8, mid: 0.35, line: 0.25 };
      if (pf > 0) puls = Math.max(puls, this.takt()[1] * pf);
      this.treiber.forEach(([cx, cy, r, art], i) => this.membran(g, cx, cy, r, puls * st[art] * (0.35 + 0.65 * pegel) * (1 + 1.3 * pf), art, false, this.versatz[this.treiberStapel[i]]));
      if (pf > 0.2) {                                    // Party: der Riese schickt Druckringe
        const [cx, cy, r] = this.treiber.find((d) => d[3] === "riese"), [ph] = this.takt(), [x, y] = this.P(cx, cy);
        kreis(g, x, y, this.L(r) * (1.02 + 0.5 * ph), null, mix(KAB, GOLD, 0.55 * (1 - ph) * pf), Math.max(1, this.L(0.8)));
      }
    }
    kugelMalen(g, t, musik) {
      const [kx, ky] = this.kugel, d = this.versatz[this.rieseI] || [0, 0], p0 = this.P(kx, ky - 10), x = p0[0] + d[0], y = p0[1] + d[1], R = this.L(4.5);
      kreis(g, x, y, R, [166, 154, 138]);
      const dreh = t * (musik ? 1.6 : 0.25);
      for (let i = 0; i < 6; i++) {
        const a = dreh + i * PI / 3, fx = x + cos(a) * R * 0.6;
        if (sin(a) > 0) for (const j of [-1, 0, 1]) kreis(g, fx, y + j * R * 0.5, Math.max(1, R * 0.18), (i + j) % 2 ? [210, 198, 178] : [120, 110, 98]);
      }
      kreis(g, x, y, R, null, [90, 74, 54], 1);
    }
    kugelLicht(g, t, puls, pegel, pf) {
      const farben = [GOLD2, ROSA, CHAMP, GLUT], n = 6 + Math.round(12 * (pf || 0));
      if (pf > 0) puls = Math.max(puls, this.takt()[1] * pf);
      for (let i = 0; i < n; i++) {
        const a = t * (0.35 + 0.25 * (pf || 0)) + i * (i < 6 ? 1.047 : 0.83);
        const x = 190 + cos(a) * (70 + 40 * sin(i * 1.7) + (i >= 6 ? 60 : 0)), y = 92 + sin(a * 1.3 + i) * (i < 6 ? 34 : 70), p = this.P(x, y);
        leuchten(g, farben[i % 4], p[0], p[1], this.L(5.5 + 1.5 * (pf || 0)), 0.3 + 0.6 * puls + 0.2 * pegel);
        kreis(g, p[0], p[1], Math.max(1, this.L(0.8)), mix(KAB, farben[i % 4], 0.3 + 0.5 * puls));
      }
    }
    lichterkette(g, t, puls, pegel, musik, pf) {
      const n = Math.floor(this.viertel), p2 = this.takt()[1];
      this.lampen.forEach(([x, y, farbe, ph], i) => {
        const h = pf > 0.3 ? 0.3 + 0.7 * ((i + n) % 3 === 0 ? 1 : 0.35) * (0.45 + 0.55 * p2) : musik ? 0.35 + 0.65 * (i % 2 === 0 ? puls : puls * 0.7 + 0.3 * pegel) : 0.5 + 0.1 * sin(t * 0.6 + ph);
        const p = this.P(x, y);
        leuchten(g, farbe, p[0], p[1], this.L(4.5), h * 0.7);
        kreis(g, p[0], p[1], Math.max(1, this.L(1.7)), mix(HIMMEL, farbe, 0.35 + 0.65 * h));
      });
    }
    kerzeMalen(g, t) {
      const dk = this.versatz[this.stapel.length - 2] || [0, 0], kx = this.kerze[0] + dk[0] / this.k, ky = this.kerze[1] + dk[1] / this.k, fl = 1 + 0.12 * sin(t * 9.1) + 0.08 * sin(t * 13.7 + 1), neig = 0.6 * sin(t * 2.3);
      const lp = this.P(kx, ky - 11);
      leuchten(g, [255, 150, 40], lp[0], lp[1], this.L(7), 0.45 * fl);
      poly(g, [this.P(kx + neig, ky - 9 - 5 * fl), this.P(kx + 1.8, ky - 11), this.P(kx, ky - 9), this.P(kx - 1.8, ky - 11)], ORANGE);
      const gp = this.P(kx, ky - 10.6); kreis(g, gp[0], gp[1], Math.max(1, this.L(0.9)), GELB);
      const a = t * 1.7, fx = kx + cos(a) * 7, fy = ky - 14 + sin(a * 2) * 3, flug = Math.abs(sin(t * 18)) * 2.2 + 0.6;
      for (const sg of [-1, 1]) poly(g, [this.P(fx, fy), this.P(fx + sg * 3, fy - flug), this.P(fx + sg * 3.2, fy + 1.2)], [166, 154, 138]);
      const fp = this.P(fx, fy); kreis(g, fp[0], fp[1], Math.max(1, this.L(0.6)), [120, 110, 98]);
    }
    halmeMalen(g, t, pegel) {
      const d = Math.max(1, this.L(1.5));
      for (const [x0, h, lean, f, ph] of this.halme) {
        const w = lean + 1.6 * sin(t * 0.8 + ph) + 1.2 * pegel * sin(t * 3 + ph);
        linien(g, [this.P(x0, 178), this.P(x0 + w * 0.4, 178 - h / 2), this.P(x0 + w, 178 - h)], f, d);
      }
      for (const [x, h] of this.kolben) {
        const w = 1.2 * sin(t * 0.7 + x);
        linie(g, this.P(x, 180), this.P(x + w, 180 - h), HALM, Math.max(1, this.L(1.2)));
        const k = this.P(x + w - 1.6, 180 - h - 2);
        g.beginPath(); g.roundRect ? g.roundRect(k[0], k[1], this.L(4.2), this.L(10), this.L(2)) : g.rect(k[0], k[1], this.L(4.2), this.L(10)); g.fillStyle = rgb(KOLBEN); g.fill();
      }
    }
    wasser(g, t, puls, pegel, musik) {
      const [tx, ty, rx, ry] = this.teich, mx = this.P(352, 0)[0], spx = tx + (mx - tx) * 0.7;
      ell(g, mix(WASSER, MOND, 0.22 + 0.06 * sin(t * 0.8)), spx, ty - ry * 0.62 + this.L(1.5), this.L(7), this.L(1.5));
      for (let k = 0; k < 4; k++) {
        const yy = ty - ry * 0.25 + k * ry * 0.22, x0 = tx - rx * (0.55 - 0.08 * k) + this.L(6) * sin(t * 0.4 + k);
        linie(g, [x0, yy], [x0 + rx * 0.3, yy], mix(WASSER, [90, 106, 70], 0.35), 1);
      }
      if (musik) {
        const amp = this.L(0.3 + 1.2 * puls);
        for (let k = 0; k < 3; k++) {
          const yy = ty - ry * (0.74 - k * 0.15), br = rx * (0.55 + 0.12 * k), pts = [];
          for (let i = 0; i <= 30; i++) pts.push([tx - br + 2 * br * i / 30, yy + amp * sin(i * 0.7 - t * 4 + k * 1.3) * sin(PI * i / 30)]);
          linien(g, pts, mix(WASSER, [120, 130, 86], 0.2 + 0.45 * puls * (1 - k * 0.25)), 1);
        }
      }
    }
    blaetterMalen(g, t) {
      for (const [x, y, a, b, bluete, ph] of this.blaetter) {
        const xx = x + 3 * sin(t * 0.07 + ph), yy = y + 0.6 * sin(t * 0.3 + ph);
        this.oval(g, [44, 66, 36], xx, yy, a, b);
        this.oval(g, BLATT, xx, yy, a, b, true);
        poly(g, [this.P(xx, yy), this.P(xx + a, yy - b * 0.5), this.P(xx + a, yy + b * 0.2)], WASSER);
        if (bluete) {
          for (let w = 0; w < 5; w++) { const an = w * 1.256 + t * 0.05; this.oval(g, SEEROSE, xx + cos(an) * 1.8, yy - 2.5 + sin(an) * 0.9, 1.9, 1.3); }
          const m = this.P(xx, yy - 2.7); kreis(g, m[0], m[1], Math.max(1, this.L(1)), SEEROSE_MITTE);
        }
      }
    }
    spritzerMalen(g, jetzt) {
      this.spritzer = this.spritzer.filter(([x, y, geb, gr]) => {
        const alter = (jetzt - geb) / 2.2;
        if (alter < 0 || alter >= 1) return false;
        for (let k = 0; k < 2; k++) { const a2 = alter - k * 0.25; if (a2 > 0) { const r = gr * (2 + a2 * 10); this.oval(g, mix([120, 130, 86], WASSER, a2), x, y, r, r * 0.3, true); } }
        return true;
      });
    }
    ente(g, t, jetzt) {                            // die Ente aus dem Mischpult: schwimmt hin und her, wippt, taucht ab und zu den Kopf ein
      const [tx, ty, rx, ry] = this.teich, u = this.k / (480 / SH);   // Maße wie im Mischpult (800×480-Pixel)
      const ex = tx + sin(t * 0.11) * rx * 0.62, k_ = cos(t * 0.11) >= 0 ? 1 : -1, ey = ty - ry * 0.1 + 2 * u * sin(t * 1.7);
      if (t > this.enteTauchNaechst) { this.enteTauch = t; this.enteTauchNaechst = t + 22 + this.r.uni(0, 26); }
      const tauch = t - this.enteTauch, tief = this.enteTauch > 0 && tauch >= 0 && tauch < 1.8 ? sin(tauch / 1.8 * PI) : 0;
      if (tauch > 0.5 && tauch < 1.8 && this.enteGespritzt !== this.enteTauch) {
        this.enteGespritzt = this.enteTauch;
        this.spritzer.push([(ex - this.x0) / this.k + k_ * 16 * u / this.k, (ey - this.y0) / this.k + 2, jetzt, 0.6]);
      }
      this.spur.push([ex - k_ * 24 * u, ey + 6 * u, jetzt]);
      this.spur = this.spur.filter((p) => jetzt - p[2] < 3).slice(-40);
      for (let i = 0; i < this.spur.length; i += 4) {
        const [px, py, tt] = this.spur[i], alt = (jetzt - tt) / 3, br = (6 + alt * 26) * u;
        linien(g, [[px - k_ * br, py + alt * 3 * u], [px, py], [px - k_ * br, py - alt * u]], mix([90, 106, 70], WASSER, alt), 1);
      }
      const E = (dx, dy) => [ex + dx * u, ey + dy * u];
      const oval = (farbe, x1, y1, x2, y2) => { const a = E(x1, y1), b = E(x2, y2); ell(g, farbe, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, Math.abs(b[0] - a[0]) / 2, Math.abs(b[1] - a[1]) / 2); };
      oval([22, 32, 22], -24, 4, 24, 10);                                                          // Spiegelung
      oval(ENTE, -22, -14, 20, 8);                                                                 // Körper
      poly(g, [E(-k_ * 22, -6), E(-k_ * 30, -14 - 8 * tief), E(-k_ * 18, -2)], ENTE);                // Schwanz
      oval(ENTE2, -k_ * 6 - 8, -10, -k_ * 6 + 10, -1);                                             // Flügel
      const hx = k_ * (16 + 6 * tief), hy = -22 + 1.5 * sin(t * 0.9) + 24 * tief;
      if (tief < 0.7) {
        oval(ENTE, hx - 9, hy - 9, hx + 9, hy + 9);                                                // Kopf
        poly(g, [E(hx + k_ * 7, hy - 1), E(hx + k_ * 17, hy + 2), E(hx + k_ * 7, hy + 4)], SCHNABEL); // Schnabel
        oval([26, 20, 16], hx + k_ * 3 - 1.6, hy - 4, hx + k_ * 3 + 1.6, hy - 1);                  // Auge
        oval([231, 150, 150], hx + k_ - 2.2, hy + 1, hx + k_ + 2.2, hy + 3.4);                     // Bäckchen
        if (tief > 0.15) linie(g, E(hx - 10, 6), E(hx + 10, 6), WASSER_LINIE, 1);
      } else oval(ENTE, hx - 9, 2, hx + 9, 8);
    }
    frosch(g, t, jetzt, puls, musik) {
      let fx = 58, fy = 206, imWasser = false;
      if (this.partyF > 0 && this.froschSprung == null) fy -= 5 * this.partyF * sin(PI * this.takt()[0]);   // Party: hüpft im Takt
      if (t > this.froschNaechst && this.froschSprung == null) this.froschSprung = t;
      if (this.froschSprung != null) {
        const st = t - this.froschSprung, zx = 82, zy = 214;
        if (st < 0.6) { const f = st / 0.6; fx = fx + (zx - fx) * f; fy = fy + (zy - fy) * f - 14 * sin(f * PI); }
        else if (st < 3.8) {
          if (this.froschGespritzt !== this.froschSprung) { this.froschGespritzt = this.froschSprung; this.spritzer.push([zx, zy + 2, jetzt, 0.9]); }
          fx = zx; fy = zy; imWasser = true;
        } else if (st < 4.4) { const f = (st - 3.8) / 0.6; fx = zx + (fx - zx) * f; fy = zy + (fy - zy) * f - 12 * sin(f * PI); }
        else { this.froschSprung = null; this.froschNaechst = t + 45 + this.r.uni(0, 50); }
      }
      const nick = musik ? 1.2 * puls : 0;
      const pk = (x, y, r, f) => { const p = this.P(x, y); kreis(g, p[0], p[1], Math.max(1, this.L(r)), f); };
      if (imWasser) { for (const sx of [-3.5, 3.5]) { pk(fx + sx, fy - 1, 2.1, FROSCH); pk(fx + sx, fy - 1.3, 0.9, HIMMEL); } return; }
      this.oval(g, FROSCH2, fx - 6, fy + 3, 3, 1.4); this.oval(g, FROSCH2, fx + 6, fy + 3, 3, 1.4);
      this.oval(g, FROSCH, fx, fy + nick * 0.3, 7, 4.5);
      this.oval(g, [110, 160, 80], fx, fy + 1.6 + nick * 0.3, 4, 2);
      const blinzeln = (t % 6.1) < 0.18;
      for (const sx of [-3.5, 3.5]) {
        pk(fx + sx, fy - 4 + nick, 2.3, FROSCH);
        if (blinzeln) linie(g, this.P(fx + sx - 1.2, fy - 4.2 + nick), this.P(fx + sx + 1.2, fy - 4.2 + nick), HIMMEL, 1);
        else { pk(fx + sx, fy - 4.3 + nick, 1, HIMMEL); pk(fx + sx - 0.4, fy - 4.8 + nick, 0.35, CHAMP); }
      }
      linien(g, [this.P(fx - 3, fy - 0.5 + nick), this.P(fx, fy + 1.2 + nick), this.P(fx + 3, fy - 0.5 + nick)], BLATT2, 1);
      this.oval(g, [200, 120, 110], fx - 4.6, fy + nick * 0.5, 1.1, 0.6); this.oval(g, [200, 120, 110], fx + 4.6, fy + nick * 0.5, 1.1, 0.6);
    }
    schilf(g, t) {
      for (const seite of [-1, 1]) for (let k = 0; k < 6; k++) {
        const x = 190 + seite * (150 + k * 4.2), h = 26 + 7 * ((k * 37) % 5), w = 2 * sin(t * 0.9 + k * 0.7 + seite);
        linie(g, this.P(x, 236), this.P(x + w, 236 - h), [74, 68, 38], Math.max(1, this.L(1.1)));
        if (k % 2 === 0) { const p = this.P(x + w - 1.4, 236 - h - 2); g.fillStyle = rgb([90, 58, 28]); g.fillRect(p[0], p[1], this.L(2.8), this.L(8)); }
      }
    }
    notenMalen(g, jetzt, schlag, spielt, pegel) {
      if (spielt && pegel > 0.08 && schlag >= 0 && schlag !== this.notenSchlag && schlag % 4 === 0) {
        this.notenSchlag = schlag;
        if (this.noten.length < 3 && this.r() < 0.35 + 0.3 * pegel) {
          const [cx, cy, r] = this.r.wahl(this.treiber.filter((d) => d[3] === "sub" || d[3] === "riese"));
          this.noten.push([cx, cy - r * 0.3, this.r.uni(-4, 4), this.r.uni(7, 11), jetzt]);
        }
      }
      this.noten = this.noten.filter((n) => {
        const alter = jetzt - n[4];
        if (alter > 5) return false;
        const x = n[0] + n[2] * alter + 3 * sin(alter * 2.2), y = n[1] + n[3] * alter, h = Math.min(1, alter * 2) * Math.max(0, 1 - alter / 5), f = mix(HIMMEL, GOLD2, 0.85 * h);
        this.oval(g, f, x, y, 1.5, 1.1);
        linien(g, [this.P(x + 1.3, y), this.P(x + 1.3, y - 5), this.P(x + 3.3, y - 3.6)], f, Math.max(1, this.L(0.7)));
        return true;
      });
    }
    gluehwuermchen(g, t, pegel) {
      const tempo = 1 + 0.8 * pegel;
      for (const [x, y, sp, ph, d] of this.gluehw) {
        const xx = x + 9 * sin(t * 0.21 * tempo * (1 + sp) + ph) + 3 * sin(t * 0.9 * tempo + ph * 2), yy = y + 5 * sin(t * 0.17 * tempo * (1 + sp) + ph * 1.7);
        const h = Math.min(1, (0.3 + 0.7 * (0.5 + 0.5 * sin(t * 2 * PI / d * tempo + ph))) * (0.8 + 0.4 * pegel)), p = this.P(xx, yy);
        leuchten(g, GELB, p[0], p[1], this.L(5), 0.8 * h);
        kreis(g, p[0], p[1], Math.max(1, this.L(1)), mix([60, 50, 10], [255, 240, 150], h));
      }
    }
  }

  // ---------------------------------------------------------------- Zeichen-Helfer
  function kreis(g, x, y, r, farbe, rand, breite) {
    g.beginPath(); g.arc(x, y, Math.max(0.5, r), 0, 2 * PI);
    if (farbe) { g.fillStyle = rgb(farbe); g.fill(); }
    if (rand) { g.strokeStyle = rgb(rand); g.lineWidth = breite || 1; g.stroke(); }
  }
  function ell(g, farbe, x, y, a, b) { g.beginPath(); g.ellipse(x, y, Math.max(0.5, a), Math.max(0.5, b), 0, 0, 2 * PI); g.fillStyle = rgb(farbe); g.fill(); }
  function poly(g, pts, farbe, rand, breite) {
    g.beginPath(); g.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) g.lineTo(pts[i][0], pts[i][1]);
    g.closePath();
    if (farbe) { g.fillStyle = rgb(farbe); g.fill(); }
    if (rand) { g.strokeStyle = rgb(rand); g.lineWidth = breite || 1; g.stroke(); }
  }
  function linie(g, a, b, farbe, breite) { g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.strokeStyle = rgb(farbe); g.lineWidth = breite; g.lineCap = "round"; g.stroke(); }
  function linien(g, pts, farbe, breite) {
    g.beginPath(); g.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) g.lineTo(pts[i][0], pts[i][1]);
    g.strokeStyle = rgb(farbe); g.lineWidth = breite; g.lineCap = "round"; g.lineJoin = "round"; g.stroke();
  }
  function leuchten(g, farbe, x, y, r, st) {            // weicher Lichthof, additiv
    if (st <= 0.04) return;
    const v = g.createRadialGradient(x, y, 0, x, y, r);
    v.addColorStop(0, rgb(farbe, Math.min(1, st)));
    v.addColorStop(1, rgb(farbe, 0));
    const alt = g.globalCompositeOperation;
    g.globalCompositeOperation = "lighter";
    g.fillStyle = v; g.fillRect(x - r, y - r, 2 * r, 2 * r);
    g.globalCompositeOperation = alt;
  }

  // ---------------------------------------------------------------- Ablauf in der App
  const STUFEN = [0, 20, 45, 90, 180];
  const NAMEN = { 0: "nie", 20: "20 s", 45: "45 s", 90: "1½ min", 180: "3 min" };
  const R = window.tekkRuhe = {
    an: false, bild: null, letzteEingabe: performance.now(), geschluckt: new Set(), klickBis: 0, uhr: 0, canvas: null, spielteDatum: 0,
    STUFEN, NAMEN,
    /* ab 1.61: Party, sobald Musik läuft (☰ → „Party im Ruhebild“: sobald Musik läuft · nie) */
    partyMusik() { return !(typeof T !== "undefined" && T.e && T.e.party_musik === false); },
    partyText() { return R.partyMusik() ? "sobald Musik läuft" : "nie"; },
    joint() { return !(typeof T !== "undefined" && T.e && T.e.gans_joint === false); },
    spielt() { return typeof T !== "undefined" && !!(T.z && T.z[0] > 0.5); },
    /* Party, sobald Musik läuft – ohne Musik ruhig. Kurze Lücken (Würfeln, Variation laden) überbrückt (2,5 s); mit Stop
       angehalten (T.stopZeit) wird es gleich ruhig. */
    party() {
      if (!R.partyMusik()) return false;
      if (R.spielt()) { R.spielteDatum = Date.now(); return true; }
      if (typeof T !== "undefined" && T.stopZeit && T.stopZeit >= R.spielteDatum - 300) return false;
      return Date.now() - R.spielteDatum < 2500;
    },
    /* ☰ → „Ruhebild jetzt zeigen“: läuft Musik, Party, sonst ruhig */
    jetzt() {
      if (typeof window.tekkZurueck === "function") { let n = 0; while (window.tekkZurueck() && n++ < 20); }
      R.zeigen();
    },
    sek() {
      if (navigator.webdriver && !window.TEKK_RUHE_TEST) return 0;          // in den automatischen Tests nur auf Wunsch
      const e = typeof T !== "undefined" && T.e ? T.e.ruhebild : undefined;
      const v = e == null ? 45 : +e;
      return STUFEN.includes(v) ? v : 45;
    },
    text() { const e = typeof T !== "undefined" && T.e ? T.e.ruhebild : undefined; return NAMEN[e == null ? 45 : e] || "45 s"; },
    pruefen() {
      if (R.an) { if (R.bild) { R.bild.joint = R.joint(); R.bild.partySoll = R.party(); } return; }
      const s = R.sek();
      if (!s || !window.tekkBereit || document.hidden || R.geschluckt.size) return;
      if (document.getElementById("start")) return;
      if ((performance.now() - R.letzteEingabe) / 1000 < s) return;
      R.zeigen();
    },
    zeigen() {
      if (!R.canvas) {
        const c = R.canvas = document.createElement("canvas");
        c.id = "ruhe";
        c.setAttribute("aria-label", "Ruhebild – antippen holt die App zurück");
        document.body.appendChild(c);
      }
      if (!R.bild) R.bild = new Ruhebild();
      R.bild.joint = R.joint(); R.bild.partySoll = R.party();
      R.an = true;
      R.canvas.hidden = false;
      R.groesse();
      R.lauf();
    },
    groesse() {
      const c = R.canvas, d = Math.min(2, window.devicePixelRatio || 1);
      const W = Math.round(window.innerWidth * d), H = Math.round(window.innerHeight * d);
      if (c.width !== W || c.height !== H) { c.width = W; c.height = H; }
    },
    lauf() {                                      // etwa 10 Bilder je Sekunde; nur solange das Bild zu sehen ist
      clearTimeout(R.uhr);
      if (!R.an) return;
      requestAnimationFrame(() => {
        if (!R.an) return;
        R.groesse();
        const g = R.canvas.getContext("2d");
        try { R.bild.zeichnen(g, R.canvas.width, R.canvas.height, performance.now() / 1000, typeof T !== "undefined" && T.z); } catch (f) { console.warn("Ruhebild:", f); }
        try { R.knoepfeZeichnen(g); } catch (f) { console.warn("Ruhebild-Knöpfe:", f); }
        R.uhr = setTimeout(R.lauf, R.bild.party() ? 83 : 100);   // ruhig 10, Party 12 Bilder je Sekunde
      });
    },
    /* ---- Würfel, Play, Stop: die einzigen Flächen, die etwas tun, ohne das Ruhebild zu beenden (wie Tekk-Maschine 1.16) ---- */
    knoepfe: new Map(), wurfZeit: -1e9,
    flaechen() {                                  // in CSS-Pixeln: Play und Stop oben links, der Würfel oben rechts
      const g = 52, w = window.innerWidth;
      return { play: [12, 12, g, g], stop: [12 + g + 10, 12, g, g], wuerfel: [w - 12 - 64, 12, 64, 64] };
    },
    treffer(x, y) {
      for (const [n, [a, b, c, d]] of Object.entries(R.flaechen())) if (x >= a && x <= a + c && y >= b && y <= b + d) return n;
      return null;
    },
    knopf(name) {
      const spielt = typeof T !== "undefined" && T.spielt;
      if (name === "wuerfel") {
        const jetzt = performance.now();
        if (jetzt - R.wurfZeit < 1000) return;      // schneller Doppeltipp würfelt nicht zweimal
        R.wurfZeit = jetzt;
        if (typeof wuerfeln === "function") wuerfeln();
      } else if (name === "play" && !spielt && typeof A !== "undefined") A.spiel();
      else if (name === "stop" && spielt && typeof A !== "undefined") A.spiel();
    },
    knoepfeZeichnen(g) {
      const d = Math.min(2, window.devicePixelRatio || 1), spielt = typeof T !== "undefined" && !!T.spielt, t = performance.now();
      for (const [name, [x0, y0, w0, h0]] of Object.entries(R.flaechen())) {
        const x = x0 * d, y = y0 * d, w = w0 * d, h = h0 * d, cx = x + w / 2, cy = y + h / 2;
        const aktiv = name === "wuerfel" || (name === "play" && !spielt) || (name === "stop" && spielt);
        const alter = (t - R.wurfZeit) / 800, glut = name === "wuerfel" && alter < 1;
        g.save();
        g.beginPath(); g.roundRect(x, y, w, h, w / 3);
        g.fillStyle = glut ? "rgba(60,34,14,.8)" : `rgba(24,16,10,${aktiv ? 0.55 : 0.35})`; g.fill();
        g.lineWidth = 2 * d; g.strokeStyle = glut ? "rgba(255,196,92,.95)" : (aktiv ? "rgba(242,163,58,.8)" : "rgba(120,84,40,.45)"); g.stroke();
        const farbe = glut ? "rgb(255,217,138)" : (aktiv ? "rgb(242,163,58)" : "rgb(120,90,52)");
        g.fillStyle = farbe;
        if (name === "play") { const r = w * 0.2; g.beginPath(); g.moveTo(cx - r * 0.7, cy - r); g.lineTo(cx - r * 0.7, cy + r); g.lineTo(cx + r, cy); g.closePath(); g.fill(); }
        else if (name === "stop") { const r = w * 0.17; g.beginPath(); g.roundRect(cx - r, cy - r, 2 * r, 2 * r, 2 * d); g.fill(); }
        else {
          g.translate(cx, cy);
          if (glut) g.rotate(alter * 2 * PI);         // kurze Drehung als Rückmeldung
          const r = w * 0.26;
          g.lineWidth = 2.2 * d; g.strokeStyle = farbe;
          g.beginPath(); g.roundRect(-r, -r, 2 * r, 2 * r, r * 0.3); g.stroke();
          for (const [a, b] of [[-0.5, -0.5], [0.5, 0.5], [0.5, -0.5], [-0.5, 0.5], [0, 0]]) { g.beginPath(); g.arc(a * r, b * r, r * 0.15, 0, 2 * PI); g.fill(); }
        }
        g.restore();
      }
    },
    wecken() {
      R.an = false;
      if (R.bild) { R.bild.partySoll = false; R.bild.partyF = 0; }   // beim nächsten Mal beginnt es wieder ruhig
      clearTimeout(R.uhr);
      if (R.canvas) R.canvas.hidden = true;
      R.letzteEingabe = performance.now();
    },
  };
  window.Ruhebild = Ruhebild;

  // Eingaben: jede setzt die Uhr zurück; im Ruhebild weckt die erste Berührung nur (auch ihr Loslassen und der Klick danach tun nichts)
  const schluck = (e) => { e.preventDefault(); e.stopPropagation(); e.stopImmediatePropagation(); };
  window.addEventListener("pointerdown", (e) => {
    R.letzteEingabe = performance.now();
    if (R.an) {
      R.geschluckt.add(e.pointerId); schluck(e);
      const n = R.treffer(e.clientX, e.clientY);    // Würfel, Play, Stop: wirken sofort, das Ruhebild bleibt
      if (n) { R.knoepfe.set(e.pointerId, n); R.knopf(n); }
    }
  }, true);
  for (const art of ["pointermove", "pointerup", "pointercancel"]) {
    window.addEventListener(art, (e) => {
      if (!R.geschluckt.has(e.pointerId)) { if (art !== "pointermove" || e.buttons) R.letzteEingabe = performance.now(); return; }
      schluck(e);
      if (art !== "pointermove") {
        R.geschluckt.delete(e.pointerId);
        R.klickBis = performance.now() + 600;
        if (R.knoepfe.has(e.pointerId)) R.knoepfe.delete(e.pointerId);
        else R.wecken();
      }
    }, true);
  }
  window.addEventListener("click", (e) => { if (R.an || performance.now() < R.klickBis) { schluck(e); R.klickBis = 0; } }, true);
  for (const art of ["keydown", "wheel"]) window.addEventListener(art, (e) => { R.letzteEingabe = performance.now(); if (R.an) { schluck(e); R.wecken(); } }, { capture: true, passive: false });
  document.addEventListener("visibilitychange", () => { if (!document.hidden) R.letzteEingabe = performance.now(); });
  window.addEventListener("resize", () => { if (R.an) R.groesse(); });
  setInterval(R.pruefen, 1000);
})();
