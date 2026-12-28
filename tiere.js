/* Die kleinen Waldtiere fürs Party-Ruhebild (wie waldtiere.py am Zynthian): Igel, Fuchs, Hase, Eichhörnchen, Eule.
   Warme Farben, kein Blau, Kulleraugen. Jedes Tier in vier Posen (nach links/rechts geneigt × in die Knie/Arme hoch),
   gezeichnet auf eine Leinwand von 120 × 140 Punkten; die Füße stehen unten in der Mitte (60, 136).
     tekkTiere.malen(ctx, name, neigung, hoch)    // neigung -1 | 1, hoch 0 | 1 */
(function () {
  "use strict";
  const AUGE = [30, 22, 18], GLANZ = [255, 250, 240], NASE = [40, 28, 22], BACKE = [236, 150, 140];
  const sin = Math.sin, cos = Math.cos, PI = Math.PI;
  const rgb = (c) => `rgb(${c[0] | 0},${c[1] | 0},${c[2] | 0})`;
  let g;
  function oval(farbe, m, a, b, w) { g.beginPath(); g.ellipse(m[0], m[1], Math.max(0.5, a), Math.max(0.5, b), w || 0, 0, 2 * PI); g.fillStyle = rgb(farbe); g.fill(); }
  function kreis(x, y, r, farbe) { g.beginPath(); g.arc(x, y, Math.max(0.5, r), 0, 2 * PI); g.fillStyle = rgb(farbe); g.fill(); }
  function poly(pts, farbe) { g.beginPath(); g.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length; i++) g.lineTo(pts[i][0], pts[i][1]); g.closePath(); g.fillStyle = rgb(farbe); g.fill(); }
  function linie(a, b, farbe, breite) { g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.strokeStyle = rgb(farbe); g.lineWidth = breite; g.lineCap = "round"; g.stroke(); }
  function bogen(x, y, w, h, a0, a1, farbe, breite) { g.beginPath(); g.ellipse(x + w / 2, y + h / 2, w / 2, h / 2, 0, a0, a1); g.strokeStyle = rgb(farbe); g.lineWidth = breite; g.stroke(); }
  function augen(x, y, abstand, gross) {
    for (const sx of [-1, 1]) { const ax = x + sx * abstand; oval(AUGE, [ax, y], gross * 0.8, gross); kreis(ax + gross * 0.25, y - gross * 0.4, Math.max(1, gross * 0.35), GLANZ); }
  }
  function backen(x, y, abstand) { for (const sx of [-1, 1]) oval(BACKE, [x + sx * abstand, y], 3.6, 2.2); }
  function arme(farbe, pfote, sl, sr, hoch, neigung, laenge, dicke) {
    for (const [sx, sch] of [[-1, sl], [1, sr]]) {
      const w = hoch ? -PI / 2 + sx * 0.55 + 0.25 * neigung : PI / 2 + sx * 0.9;
      const hand = [sch[0] + cos(w) * laenge, sch[1] + sin(w) * laenge];
      linie(sch, hand, farbe, dicke); kreis(hand[0], hand[1], dicke * 0.75, pfote);
    }
  }
  function igel(neigung, hoch) {
    const stachel = [104, 72, 44], stachel2 = [138, 98, 60], fell = [224, 192, 150], fuss = [150, 110, 76];
    const dy = hoch ? 0 : 5, mx = 60 + 3 * neigung, my = 104 + dy;
    for (const sx of [-1, 1]) oval(fuss, [60 + sx * 14, 132], 8, 4);
    const pts = [];
    for (let i = 0; i < 23; i++) { const w = PI * (0.92 + 1.16 * i / 22), r = i % 2 === 0 ? 44 : 33; pts.push([mx + cos(w) * r, my + 4 + sin(w) * r * 0.86]); }
    pts.push([mx + 36, my + 22], [mx - 36, my + 22]);
    poly(pts, stachel); oval(stachel2, [mx, my + 2], 31, 26);
    for (let i = 0; i < 9; i++) { const w = PI * (1.05 + 0.9 * i / 8); linie([mx + cos(w) * 16, my + 4 + sin(w) * 14], [mx + cos(w) * 29, my + 4 + sin(w) * 25], stachel, 3); }
    oval(fell, [mx, my + 14], 24, 20);
    const fx = mx + 2 * neigung, fy = my + 8;
    arme(fuss, NASE, [mx - 24, my + 18], [mx + 24, my + 18], hoch, neigung, 15, 6);
    augen(fx, fy - 2, 9, 4.6); backen(fx, fy + 6, 14);
    oval(fell, [fx, fy + 8], 7, 5); oval(NASE, [fx, fy + 5], 3.4, 2.6);
    bogen(fx - 5, fy + 6, 10, 7, 0.5, PI - 0.5, NASE, 2);
  }
  function fuchs(neigung, hoch) {
    const fell = [228, 112, 40], dunkel = [178, 78, 26], weiss = [248, 236, 218], pfote = [70, 42, 26];
    const dy = hoch ? 0 : 6, kx = 60 + 7 * neigung, w = 0.55 * neigung;
    oval(dunkel, [60 - 22 * neigung + 2, 104 + dy], 12, 27, w);
    oval(fell, [60 - 22 * neigung, 102 + dy], 11, 26, w);
    oval(weiss, [60 - 22 * neigung + sin(w) * 22, 102 + dy - cos(w) * 22], 7, 7);
    for (const sx of [-1, 1]) { linie([60 + sx * 8, 118 + dy], [60 + sx * 10, 134], dunkel, 7); oval(pfote, [60 + sx * 11, 134], 6, 3.5); }
    oval(fell, [60 + 2 * neigung, 106 + dy], 19, 22); oval(weiss, [60 + 2 * neigung, 112 + dy], 11, 15);
    arme(fell, pfote, [46 + 3 * neigung, 94 + dy], [74 + 3 * neigung, 94 + dy], hoch, neigung, 19, 6);
    const hy = 66 + dy;
    for (const sx of [-1, 1]) {
      poly([[kx + sx * 8, hy - 12], [kx + sx * 22, hy - 38], [kx + sx * 25, hy - 8]], fell);
      poly([[kx + sx * 19, hy - 30], [kx + sx * 22, hy - 38], [kx + sx * 24, hy - 27]], pfote);
      poly([[kx + sx * 12, hy - 13], [kx + sx * 20, hy - 30], [kx + sx * 21, hy - 12]], [250, 210, 180]);
    }
    oval(fell, [kx, hy], 24, 19);
    poly([[kx - 23, hy + 2], [kx, hy + 18], [kx + 23, hy + 2], [kx + 10, hy + 6], [kx, hy + 4], [kx - 10, hy + 6]], weiss);
    oval(weiss, [kx, hy + 12], 10, 7);
    augen(kx, hy - 3, 9, 4.8); oval(NASE, [kx, hy + 8], 3.6, 2.6);
    bogen(kx - 5, hy + 9, 10, 6, 0.5, PI - 0.5, NASE, 2);
  }
  function hase(neigung, hoch) {
    const fell = [198, 166, 128], hell = [240, 224, 200], innen = [236, 160, 160], pfote = [226, 206, 178];
    const dy = hoch ? 0 : 6, kx = 60 + 6 * neigung;
    for (const sx of [-1, 1]) oval(pfote, [60 + sx * 12, 132], 10, 5);
    oval(fell, [60 + 2 * neigung, 108 + dy], 20, 23); oval(hell, [60 + 2 * neigung, 114 + dy], 12, 15);
    arme(fell, pfote, [45 + 3 * neigung, 96 + dy], [75 + 3 * neigung, 96 + dy], hoch, neigung, 18, 6);
    const hy = 70 + dy;
    for (const sx of [-1, 1]) {
      const w = sx * (hoch ? 0.18 : 0.42) + 0.12 * neigung, m = [kx + sx * 9 + sin(w) * 22, hy - 16 - cos(w) * 22];
      oval(fell, m, 7, 24, w); oval(innen, [m[0] + sin(w) * 2, m[1] + 2], 3.6, 17, w);
    }
    oval(fell, [kx, hy], 21, 19); oval(hell, [kx, hy + 9], 11, 7);
    augen(kx, hy - 3, 8, 4.8); backen(kx, hy + 5, 13);
    poly([[kx - 3, hy + 4], [kx + 3, hy + 4], [kx, hy + 7]], innen);
    for (const sx of [-1, 1]) { linie([kx + sx * 6, hy + 8], [kx + sx * 18, hy + 6], [150, 128, 100], 1); linie([kx + sx * 6, hy + 9], [kx + sx * 17, hy + 12], [150, 128, 100], 1); }
  }
  function eichhoernchen(neigung, hoch) {
    const fell = [184, 90, 40], dunkel = [140, 64, 28], hell = [240, 208, 164], pfote = [110, 56, 26];
    const dy = hoch ? 0 : 6, kx = 58 + 6 * neigung, sx_ = neigung > 0 ? -1 : 1;
    [[22, 108, 12, 22], [30, 82, 13, 18], [24, 60, 12, 13], [12, 56, 8, 8]].forEach(([ox, oy, a, b], i) => oval(i % 2 ? dunkel : fell, [60 + sx_ * ox, oy + dy], a, b, sx_ * 0.3));
    for (const sx of [-1, 1]) oval(pfote, [58 + sx * 10, 133], 7, 4);
    oval(fell, [58 + 2 * neigung, 110 + dy], 16, 21); oval(hell, [58 + 2 * neigung, 115 + dy], 9, 14);
    arme(fell, pfote, [46 + 3 * neigung, 100 + dy], [70 + 3 * neigung, 100 + dy], hoch, neigung, 15, 5);
    const hy = 76 + dy;
    for (const sx of [-1, 1]) { poly([[kx + sx * 6, hy - 12], [kx + sx * 16, hy - 30], [kx + sx * 18, hy - 8]], fell); linie([kx + sx * 16, hy - 30], [kx + sx * 19, hy - 36], dunkel, 3); }
    oval(fell, [kx, hy], 18, 16); oval(hell, [kx, hy + 7], 9, 6);
    augen(kx, hy - 2, 7, 4.6); backen(kx, hy + 5, 11); oval(NASE, [kx, hy + 4], 2.6, 2);
    if (!hoch) { oval([160, 104, 50], [58 + 2 * neigung, 106 + dy], 5, 5); oval([120, 76, 36], [58 + 2 * neigung, 102 + dy], 5, 2.4); }
  }
  function eule(neigung, hoch) {
    const fell = [132, 92, 56], dunkel = [96, 64, 38], bauch = [206, 170, 120], gesicht = [222, 196, 150], fuss = [226, 160, 60];
    const dy = hoch ? 0 : 3, kx = 60 + 4 * neigung;
    for (const sx of [-1, 1]) oval(dunkel, [60 + sx * 26 + sx * (hoch ? 8 : 0), 104 + dy - (hoch ? 12 : 0)], 9, 24, sx * (hoch ? 1.0 : 0.25));
    oval(fell, [60, 102 + dy], 28, 32); oval(bauch, [60, 112 + dy], 18, 20);
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3 - i % 2; j++) bogen(50 + j * 10 + (i % 2 ? 5 : 0) - 3, 102 + dy + i * 8, 7, 5, PI, 2 * PI, [170, 132, 86], 1);
    const hy = 76 + dy;
    for (const sx of [-1, 1]) poly([[kx + sx * 10, hy - 14], [kx + sx * 22, hy - 30], [kx + sx * 24, hy - 8]], fell);
    oval(fell, [kx, hy], 26, 20);
    for (const sx of [-1, 1]) { oval(gesicht, [kx + sx * 11, hy], 12, 12); kreis(kx + sx * 11, hy, 8, [240, 182, 60]); kreis(kx + sx * 11 + neigung, hy + 1, 5, AUGE); kreis(kx + sx * 11 + 2, hy - 2, 2, GLANZ); }
    poly([[kx - 4, hy + 8], [kx + 4, hy + 8], [kx, hy + 16]], [214, 140, 50]);
    for (const sx of [-1, 1]) for (const k of [-3, 0, 3]) linie([60 + sx * 10 + k, 130 + dy], [60 + sx * 10 + k * 1.6, 136], fuss, 3);
  }
  const TIERE = { igel, fuchs, hase, eichhoernchen, eule };
  window.tekkTiere = {
    LEINWAND: [120, 140], FUSS: [60, 136], NAMEN: Object.keys(TIERE),
    malen(ctx, name, neigung, hoch) { const alt = g; g = ctx; try { TIERE[name](neigung, hoch); } finally { g = alt; } },
  };
})();
