/* Ladebild der App – dieselbe tanzende Gans wie im Update-Bild der Tekk-Maschine am Zynthian (gans.py): Zylinder, Sonnenbrille,
   Goldkette, zwei Lautsprecher-Türme, Lichtkegel, Tanzfläche, aufsteigende Noten. Alles gezeichnet, keine Bilddatei.
   Dazu ein Fortschrittsbalken, der nie stehen bleibt: zwischen zwei echten Schritten kriecht er langsam weiter (nie über das,
   was als Nächstes wirklich kommt), und ein Glanz läuft durch. */
(function () {
  const BG = [11, 9, 8], KARTE2 = [34, 27, 21], LINIE = [58, 46, 36];
  const GOLD = [232, 176, 74], GOLD2 = [255, 217, 138], GLUT = [242, 163, 58], ROSA = [255, 96, 150], VIOLETT = [198, 74, 204], ORANGE = [255, 144, 0];
  const FEDER = [246, 241, 230], FEDER2 = [226, 217, 200], FEDER3 = [203, 192, 172], SCHNABEL = [255, 150, 30], SCHNABEL2 = [214, 110, 16];
  const rgb = (c, a) => a == null ? `rgb(${c[0] | 0},${c[1] | 0},${c[2] | 0})` : `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
  const mix = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
  let g;

  function poly(pts, farbe, rand, breite) {
    g.beginPath(); g.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) g.lineTo(pts[i][0], pts[i][1]);
    g.closePath();
    if (farbe) { g.fillStyle = rgb(farbe); g.fill(); }
    if (rand) { g.strokeStyle = rgb(rand); g.lineWidth = breite || 1; g.stroke(); }
  }
  function kreis(x, y, r, farbe, rand, breite) {
    g.beginPath(); g.arc(x, y, Math.max(0.5, r), 0, Math.PI * 2);
    if (farbe) { g.fillStyle = rgb(farbe); g.fill(); }
    if (rand) { g.strokeStyle = rgb(rand); g.lineWidth = breite || 1; g.stroke(); }
  }
  function linie(a, b, farbe, breite) { g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.strokeStyle = rgb(farbe); g.lineWidth = breite; g.lineCap = "round"; g.stroke(); }
  function ellipse(farbe, m, a, b, w) { g.beginPath(); g.ellipse(m[0], m[1], a, b, w || 0, 0, Math.PI * 2); g.fillStyle = rgb(farbe); g.fill(); }
  function dreh(pts, m, w) { const c = Math.cos(w), s = Math.sin(w); return pts.map(([x, y]) => [m[0] + x * c - y * s, m[1] + x * s + y * c]); }
  function rund(x, y, w, h, r, farbe, rand, breite) {
    g.beginPath(); g.roundRect ? g.roundRect(x, y, w, h, r) : g.rect(x, y, w, h);
    if (farbe) { g.fillStyle = rgb(farbe); g.fill(); }
    if (rand) { g.strokeStyle = rgb(rand); g.lineWidth = breite || 1; g.stroke(); }
  }

  function box(x, puls, zeit, seite) {
    const r = { x, y: 150, w: 132, h: 268 }, cx = x + 66;
    rund(x + 5, 156, 132, 268, 10, [18, 14, 11]);
    rund(x, 150, 132, 268, 10, KARTE2, GOLD, 2);
    [[r.y + 196, 50], [r.y + 92, 38]].forEach(([cy, rad], i) => {
      const hub = puls * (i === 0 ? 5 : 3);
      kreis(cx, cy, rad + 6, [14, 11, 9], LINIE, 2);
      kreis(cx, cy, rad + hub, [46, 37, 29]);
      kreis(cx, cy, rad * 0.62 + hub, null, [70, 56, 42], 2);
      kreis(cx, cy, rad * 0.3 + hub * 0.6, i === 0 ? GOLD : GLUT);
      kreis(cx - rad * 0.1, cy - rad * 0.1, Math.max(2, rad * 0.09), GOLD2);
    });
    kreis(cx, r.y + 28, 13, [14, 11, 9]);
    kreis(cx, r.y + 28, 6 + puls * 2, ROSA);
    for (const sx of [x + 12, x + 120]) for (const sy of [r.y + 12, r.y + 256]) kreis(sx, sy, 3, LINIE);
    for (let k = 0; k < 3; k++) {                                   // Schall-Ringe zur Bühnenmitte hin
      const ph = (zeit * 0.9 + k / 3) % 1, rad = 60 + ph * 120, hell = Math.max(0, 1 - ph) * (0.5 + 0.5 * puls);
      const mx = seite < 0 ? x + 138 : x - 6, my = r.y + 196;
      g.beginPath();
      if (seite < 0) g.arc(mx, my, rad, -0.7, 0.7); else g.arc(mx, my, rad, Math.PI - 0.7, Math.PI + 0.7);
      g.strokeStyle = rgb(mix(BG, GOLD, hell * 0.75)); g.lineWidth = 3; g.stroke();
    }
  }

  function fluegel(schulter, winkel, laenge, offen, hinten) {
    const [f1, f2, f3] = hinten ? [FEDER3, [184, 172, 152], [160, 148, 128]] : [FEDER, FEDER2, FEDER3];
    const rand = hinten ? [150, 138, 118] : [178, 166, 146];
    const c = Math.cos(winkel), si = Math.sin(winkel);
    let qx = si, qy = -c;
    if (qy < 0) { qx = -qx; qy = -qy; }
    const p = (u, v) => [schulter[0] + c * u + qx * v, schulter[1] + si * u + qy * v];
    const breit = 1 + 0.5 * offen;
    for (let k = 6; k >= 0; k--) {
      const u0 = laenge * (0.30 + 0.10 * k), lang = laenge * (0.30 + 0.045 * k) * (1 + 0.25 * offen), basis = p(u0, 4 * breit);
      const ab = (0.95 - 0.13 * k) * (0.55 + 0.45 * offen);
      const rx = c * Math.cos(ab) + qx * Math.sin(ab), ry = si * Math.cos(ab) + qy * Math.sin(ab);
      const spitze = [basis[0] + rx * lang, basis[1] + ry * lang];
      ellipse(k % 2 ? f3 : f2, [(basis[0] + spitze[0]) / 2, (basis[1] + spitze[1]) / 2], lang / 2 + 3, 7, Math.atan2(ry, rx));
      linie(basis, spitze, rand, 1);
    }
    poly([p(0, -11), p(laenge * 0.25, -14), p(laenge * 0.55, -12), p(laenge * 0.86, -5), p(laenge, 2), p(laenge * 0.86, 10 * breit),
      p(laenge * 0.70, 17 * breit), p(laenge * 0.52, 22 * breit), p(laenge * 0.34, 24 * breit), p(laenge * 0.16, 20 * breit), p(0, 12)], f1, rand, 1);
    for (let k = 0; k < 4; k++) { const a = p(laenge * (0.14 + 0.17 * k), 4); ellipse(f2, [a[0] + qx * 6, a[1] + qy * 6], 12, 6, winkel + 0.5 * (qy > 0 ? 1 : -1)); }
    g.beginPath(); [p(laenge * 0.08, 6), p(laenge * 0.35, 10), p(laenge * 0.62, 9), p(laenge * 0.85, 4)].forEach((q, i) => i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1]));
    g.strokeStyle = rgb(rand); g.lineWidth = 1; g.stroke();
    kreis(schulter[0], schulter[1] + 1, 13, f1);
  }

  function gans(zeit, puls, phase) {
    const wiegen = Math.sin(phase * 2 * Math.PI), cx = 400 + 10 * wiegen, cy = 300 - 9 * puls, boden = 414;
    ellipse([20, 16, 13], [400 + 6 * wiegen, boden + 6], 92 - 8 * puls, 11);
    for (const seite of [-1, 1]) {                                  // Beine: eines stampft, eines hebt sich – rosa Plateau-Sohlen
      const heben = Math.max(0, seite * wiegen) * 22, huefte = [cx + seite * 22, cy + 52];
      const knie = [huefte[0] + seite * 8 + 6 * wiegen, huefte[1] + 26 - heben * 0.4], fuss = [400 + seite * 34 + 4 * wiegen, boden - heben];
      linie(huefte, knie, SCHNABEL2, 9); linie(knie, fuss, SCHNABEL, 8);
      poly([[fuss[0] - 6, fuss[1] - 4], [fuss[0] + 30, fuss[1] + 4], [fuss[0] + 16, fuss[1] + 7], [fuss[0] + 24, fuss[1] + 12], [fuss[0] + 6, fuss[1] + 9], [fuss[0] - 8, fuss[1] + 12]], SCHNABEL);
      rund(fuss[0] - 10, fuss[1] + 10, 42, 6, 3, ROSA);
    }
    const neig = 0.10 * wiegen, hubV = Math.pow(Math.max(0, wiegen), 0.7), hubH = Math.pow(Math.max(0, -wiegen), 0.7);
    const schulter = [cx + 18 + 3 * wiegen, cy - 22];
    fluegel([schulter[0] + 10, schulter[1] - 6], Math.PI + 0.15 + 1.2 * hubH + 0.12 * puls, 104, hubH, true);
    const wackel = 0.25 * puls * (wiegen > 0 ? 1 : -1);
    [0.55, 0.30, 0.05].forEach((w, k) => { const a = Math.PI + 0.35 + w + neig + wackel; ellipse([FEDER3, FEDER2, FEDER][k], [cx - 66 + 22 * Math.cos(a), cy - 2 + k * 6 + 22 * Math.sin(a)], 30, 9, a); });
    ellipse(FEDER3, [cx + 2, cy + 12], 84, 60, neig); ellipse(FEDER, [cx, cy + 4], 84, 58, neig); ellipse(FEDER2, [cx - 6, cy + 28], 62, 30, neig);
    fluegel(schulter, Math.PI - 0.12 + 1.3 * hubV + 0.12 * puls, 112, hubV, false);
    const kopf = [cx + 66 - 16 * wiegen, cy - 122 + 10 * puls], hf = [cx + 46, cy - 34], hm = [cx + 86 + 8 * wiegen, cy - 76], pk = [];
    for (let i = 0; i < 15; i++) { const u = i / 14; pk.push([(1 - u) ** 2 * hf[0] + 2 * (1 - u) * u * hm[0] + u * u * kopf[0], (1 - u) ** 2 * hf[1] + 2 * (1 - u) * u * hm[1] + u * u * kopf[1], 24 - 9 * u]); }
    for (const [x, y, r] of pk) kreis(x + 2, y + 2, r, FEDER3);
    for (const [x, y, r] of pk) kreis(x, y, r, FEDER);
    const kt = pk[2];                                               // Goldkette mit Anhänger
    for (let k = 0; k < 9; k++) { const w = Math.PI * (0.1 + 0.8 * k / 8); kreis(kt[0] - 26 * Math.cos(w) + 2, kt[1] + 6 + 20 * Math.sin(w) + 3 * puls, 4, k % 2 ? GOLD : GOLD2); }
    const anh = [kt[0] + 2 + 4 * wiegen, kt[1] + 34 + 5 * puls];
    kreis(anh[0], anh[1], 11, GOLD, [120, 84, 20], 2);
    g.save(); g.fillStyle = rgb([60, 40, 8]); g.font = "bold 13px system-ui, sans-serif"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("G", anh[0], anh[1] + 1); g.restore();
    kreis(kopf[0] + 2, kopf[1] + 2, 25, FEDER3); kreis(kopf[0], kopf[1], 25, FEDER);
    const auf = 5 + 9 * puls;                                       // der Schnabel schnattert mit
    poly([[kopf[0] + 17, kopf[1] - 8], [kopf[0] + 62, kopf[1] - 1 - auf * 0.3], [kopf[0] + 18, kopf[1] + 5]], SCHNABEL);
    poly([[kopf[0] + 16, kopf[1] + 6], [kopf[0] + 52, kopf[1] + 4 + auf], [kopf[0] + 14, kopf[1] + 14]], SCHNABEL2);
    kreis(kopf[0] + 34, kopf[1] - 4, 2, [120, 60, 8]);
    rund(kopf[0] - 12, kopf[1] - 14, 34, 17, 7, [22, 17, 14], GOLD, 2);  // Sonnenbrille
    linie([kopf[0] - 6, kopf[1] - 9], [kopf[0] + 3, kopf[1] - 10], ROSA, 2);
    linie([kopf[0] - 12, kopf[1] - 8], [kopf[0] - 24, kopf[1] - 5], GOLD, 2);
    const hutW = -0.22 - 0.08 * wiegen, hmp = [kopf[0] - 4, kopf[1] - 24 - 3 * puls];   // Zylinder, schief aufgesetzt
    poly(dreh([[-27, 0], [27, 0], [27, -5], [-27, -5]], hmp, hutW), [92, 36, 112]);
    poly(dreh([[-17, -5], [17, -5], [19, -37], [-19, -37]], hmp, hutW), VIOLETT);
    poly(dreh([[-17, -5], [17, -5], [17.5, -12], [-17.5, -12]], hmp, hutW), GOLD);
    poly(dreh([[15, -12], [26, -40], [34, -46], [30, -34], [20, -10]], hmp, hutW + 0.1 * Math.sin(zeit * 6)), ROSA);
  }

  function buehne(zeit) {
    const viertel = zeit * 124 / 60, puls = Math.exp(-5 * (viertel % 1)), phase = (viertel % 2) / 2;
    g.fillStyle = rgb(BG); g.fillRect(-400, 0, 1600, 480);
    [ROSA, GOLD, VIOLETT, ORANGE].forEach((f, i) => {               // Lichtkegel von oben, langsam schwenkend
      const qx = 130 + i * 180, w = Math.sin(zeit * (0.5 + 0.13 * i) + i * 1.7) * 0.45, zx = qx + Math.sin(w) * 520;
      g.beginPath(); g.moveTo(qx, -20); g.lineTo(zx - 70, 480); g.lineTo(zx + 70, 480); g.closePath();
      g.fillStyle = rgb(f, (16 + 14 * puls) / 255); g.fill();
    });
    g.fillStyle = rgb([17, 14, 11]); g.fillRect(-400, 418, 1600, 62);
    linie([-400, 418], [1200, 418], LINIE, 2);
    for (let i = 0; i < 9; i++) {                                   // Tanzflächen-Kacheln, die im Takt aufleuchten
      const an = ((viertel | 0) + i) % 3 === 0, farbe = an ? [GOLD, ROSA, VIOLETT][i % 3].map((c) => c * (0.25 + 0.2 * puls)) : [22, 18, 14];
      poly([[238 + i * 36, 420], [270 + i * 36, 420], [262 + i * 40 - 16, 436], [226 + i * 40 - 16, 436]], farbe);
    }
    box(34, puls, zeit, -1); box(800 - 34 - 132, puls, zeit, 1);
    gans(zeit, puls, phase);
    for (let i = 0; i < 10; i++) {                                  // Noten und Glitzer steigen auf
      const ph = (zeit * (0.16 + 0.02 * (i % 4)) + i * 0.37) % 1, x = 210 + (i * 97) % 380 + 14 * Math.sin(zeit * 2 + i), y = 400 - ph * 300;
      const f = mix(BG, [GOLD2, ROSA, GLUT][i % 3], 1 - ph);
      if (i % 2) poly([[x, y - 5], [x + 4, y], [x, y + 5], [x - 4, y]], f);
      else { kreis(x, y, 4, f); linie([x + 3, y], [x + 3, y - 13], f, 2); linie([x + 3, y - 13], [x + 9, y - 10], f, 2); }
    }
  }

  /* Die Gans im Ruhebild (wie gans.sitzend am Zynthian): sitzt gemütlich, zurückgelehnt, Beine mit Plateau-Schuhen ausgestreckt,
     Sonnenbrille auf den Zylinder geschoben; vier Kopf-Haltungen, Blinzeln, wahlweise ein kleiner Joint im Schnabelwinkel.
     → { glut, mund } in den Maßen der 800×480-Bühne (glut = null ohne Joint). */
  const KOPF_POSEN = [[[466, 208], 1, 0.0, 0.45], [[452, 200], 1, -0.42, 0.35], [[446, 210], -1, 0.08, 0.45], [[472, 220], 1, 0.22, 0.7]];
  const JOINT = [238, 228, 204], JOINT2 = [206, 170, 118];
  function amKopf(m, dx, dy, richtung, w) { const c = Math.cos(w), s = Math.sin(w); return [m[0] + richtung * (dx * c - dy * s), m[1] + dx * s + dy * c]; }
  function sitzend(pose, blinzeln, joint) {
    const [mitte, richtung, neig, lid] = KOPF_POSEN[pose % KOPF_POSEN.length], cx = 384, cy = 340;
    ellipse([20, 16, 13], [410, 404], 120, 12);
    [0.55, 0.30, 0.05].forEach((w, k) => { const a = Math.PI + 0.15 + w; ellipse([FEDER3, FEDER2, FEDER][k], [cx - 74 + 22 * Math.cos(a), cy + 22 + k * 6 + 22 * Math.sin(a)], 30, 9, a); });
    [[[436, 384], [520, 392]], [[424, 372], [512, 374]]].forEach(([h, f], i) => {
      linie(h, f, i ? SCHNABEL : SCHNABEL2, 10);
      const [fx, fy] = f;
      poly([[fx - 4, fy + 4], [fx + 4, fy - 30], [fx + 12, fy - 20], [fx + 16, fy - 32], [fx + 18, fy - 14], [fx + 10, fy + 6]], SCHNABEL);
      poly([[fx - 4, fy + 4], [fx + 4, fy - 30], [fx + 6, fy - 2]], SCHNABEL2);
      rund(fx + 14, fy - 32, 7, 40, 3, ROSA);
    });
    ellipse(FEDER3, [cx + 3, cy + 14], 88, 56, -0.30); ellipse(FEDER, [cx, cy + 6], 88, 54, -0.30); ellipse(FEDER2, [cx + 6, cy + 30], 64, 26, -0.30);
    fluegel([cx + 4, cy - 14], Math.PI - 0.32, 104, 0, false);
    const hf = [cx + 54, cy - 30], bg = [cx + 92 - (richtung < 0 ? 10 : 0), cy - 82], pk = [];
    for (let i = 0; i < 15; i++) { const u = i / 14; pk.push([(1 - u) ** 2 * hf[0] + 2 * (1 - u) * u * bg[0] + u * u * mitte[0], (1 - u) ** 2 * hf[1] + 2 * (1 - u) * u * bg[1] + u * u * mitte[1], 25 - 9 * u]); }
    for (const [x, y, r] of pk) kreis(x + 2, y + 2, r, FEDER3);
    for (const [x, y, r] of pk) kreis(x, y, r, FEDER);
    const kt = pk[2];
    for (let k = 0; k < 9; k++) { const w = Math.PI * (0.1 + 0.8 * k / 8); kreis(kt[0] - 26 * Math.cos(w) + 2, kt[1] + 6 + 20 * Math.sin(w), 4, k % 2 ? GOLD : GOLD2); }
    kreis(kt[0] + 2, kt[1] + 33, 10, GOLD, [120, 84, 20], 2);
    g.save(); g.fillStyle = rgb([60, 40, 8]); g.font = "bold 12px system-ui, sans-serif"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("G", kt[0] + 2, kt[1] + 34); g.restore();
    kreis(mitte[0] + 2, mitte[1] + 2, 25, FEDER3); kreis(mitte[0], mitte[1], 25, FEDER);
    const K = (dx, dy) => amKopf(mitte, dx, dy, richtung, neig);
    poly([K(14, 5), K(46, 5), K(13, 12)], SCHNABEL2);
    poly([K(15, -7), K(56, 0), K(16, 5)], SCHNABEL);
    const nl = K(32, -3); kreis(nl[0], nl[1], 2, [120, 60, 8]);
    const bk = K(4, 9); ellipse([236, 160, 150], bk, 7, 4);
    const [ax, ay] = K(6, -6);
    if (blinzeln) { g.beginPath(); g.ellipse(ax, ay - 1, 7, 5, 0, 0.3, Math.PI - 0.3); g.strokeStyle = rgb([60, 46, 36]); g.lineWidth = 3; g.stroke(); }
    else {
      kreis(ax, ay, 7, [250, 246, 236]); kreis(ax + richtung * 1.5, ay + 1, 5, [34, 24, 18]); kreis(ax + richtung * 3, ay - 1, 2, [255, 255, 250]);
      const h = 14 * lid;
      if (h > 0) { g.fillStyle = rgb(FEDER2); g.fillRect(ax - 8, ay - 8, 16, h); linie([ax - 7, ay - 8 + h], [ax + 7, ay - 8 + h], [150, 132, 112], 2); }
    }
    const hutW = neig - 0.30 * richtung, hm = K(-6, -24);
    poly(dreh([[-27, 0], [27, 0], [27, -5], [-27, -5]], hm, hutW), [92, 36, 112]);
    poly(dreh([[-17, -5], [17, -5], [19, -37], [-19, -37]], hm, hutW), VIOLETT);
    poly(dreh([[-17, -5], [17, -5], [17.5, -12], [-17.5, -12]], hm, hutW), GOLD);
    poly(dreh([[15, -12], [26, -40], [34, -46], [30, -34], [20, -10]], hm, hutW), ROSA);
    poly(dreh([[-16, -14], [18, -14], [18, -2], [-16, -2]], hm, hutW), [22, 17, 14], GOLD, 2);
    const gl = dreh([[-10, -10], [-2, -11]], hm, hutW); linie(gl[0], gl[1], ROSA, 2);
    const aus = { glut: null, mund: K(30, 6) };
    if (joint) {
      const wurzel = K(28, 6), spitze = K(28 + 34 * Math.cos(0.38), 6 + 34 * Math.sin(0.38)), w = neig + 0.38;
      const qx = -Math.sin(w) * richtung, qy = Math.cos(w), dx = (spitze[0] - wurzel[0]) / 34, dy = (spitze[1] - wurzel[1]) / 34;
      poly([[wurzel[0] - qx * 2.5, wurzel[1] - qy * 2.5], [spitze[0] - qx * 3.5, spitze[1] - qy * 3.5], [spitze[0] + qx * 3.5, spitze[1] + qy * 3.5], [wurzel[0] + qx * 2.5, wurzel[1] + qy * 2.5]], JOINT);
      linie(wurzel, [wurzel[0] + dx * 8, wurzel[1] + dy * 8], JOINT2, 6);
      kreis(spitze[0], spitze[1], 4, [120, 100, 80]);
      aus.glut = spitze;
    }
    return aus;
  }
  // für das Ruhebild (ruhe.js): auf einen fremden Zeichen-Zusammenhang malen, in den Maßen der 800×480-Bühne
  const wurzel = typeof window !== "undefined" ? window : self;
  wurzel.tekkGans = {
    SITZ: { x: 262, y: 112, w: 312, h: 306, boden: 404 }, TANZ: { x: 250, y: 76, w: 320, h: 370, boden: 430 }, POSEN: KOPF_POSEN.length, JOINT,
    sitz(ctx, pose, blinzeln, joint) { const alt = g; g = ctx; try { return sitzend(pose, blinzeln, joint); } finally { g = alt; } },
    tanz(ctx, zeit, puls, phase) { const alt = g; g = ctx; try { gans(zeit, puls, phase); } finally { g = alt; } },
  };

  /* Fortschritt, der nie steht: echt gemeldete Schritte springen sofort, dazwischen kriecht er auf das nächste Ziel zu –
     immer langsamer (so wie beim Zynthian-Update), aber nie ganz bis hin.
     Wichtig: Während Python und die Klänge laden, ist der Haupt-Faden der Seite oft sekundenlang belegt – dort stünde alles still.
     Darum läuft die Bühne samt Balken, Prozent und Text in einem eigenen Faden (Worker mit OffscreenCanvas); die Seite schickt ihm
     nur die echten Schritte. Kann das Gerät das nicht, zeichnet die Seite selbst wie bisher. */
  const stand = { echt: 0, zeig: 0, text: "startet", fehler: false, t: 0 };
  const FUSS = 130;                                                  // Platz unter der Bühne für Balken und Text (nur im eigenen Faden)

  function balken(t) {
    const ziel = Math.min(0.985, stand.echt + (1 - stand.echt) * 0.45);
    const dt = Math.min(0.1, (t - (stand.t || t)) / 1000); stand.t = t;
    stand.zeig = Math.max(stand.echt, stand.zeig + (ziel - stand.zeig) * dt * 0.22);
  }

  function fuss(t) {                                                 // Balken, Prozent und Text, unter die Bühne gezeichnet
    const x = 190, y = 500, w = 360, h = 16;
    rund(x, y, w, h, 8, KARTE2, LINIE, 1.5);
    const bw = Math.max(h, w * stand.zeig);
    g.save(); g.beginPath(); g.roundRect ? g.roundRect(x, y, bw, h, 8) : g.rect(x, y, bw, h); g.clip();
    const lg = g.createLinearGradient(x, 0, x + w, 0); lg.addColorStop(0, rgb(GLUT)); lg.addColorStop(1, rgb(GOLD2));
    g.fillStyle = lg; g.fillRect(x, y, bw, h);
    const gx = x - 140 + ((t / 1600) % 1) * (w + 280);               // der Glanz läuft durch
    const gl = g.createLinearGradient(gx, 0, gx + 140, 0);
    gl.addColorStop(0, "rgba(255,240,200,0)"); gl.addColorStop(0.5, "rgba(255,240,200,0.55)"); gl.addColorStop(1, "rgba(255,240,200,0)");
    g.fillStyle = gl; g.fillRect(x, y, bw, h);
    g.fillStyle = "rgba(255,217,138,0.5)"; g.fillRect(x + 4, y + 4, bw - 8, 3);
    g.restore();
    g.font = "bold 20px sans-serif"; g.textBaseline = "middle"; g.textAlign = "left"; g.fillStyle = rgb(GOLD2);
    g.fillText(Math.floor(stand.zeig * 100) + " %", x + w + 14, y + h / 2 + 1);
    if (!stand.fehler) {
      g.font = "19px sans-serif"; g.textAlign = "center"; g.fillStyle = "rgb(243,233,216)";
      g.fillText(stand.text + " " + ".".repeat(1 + ((t / 400) | 0) % 3), 400, y + 56);
    }
  }

  function bild(t, w, h, dpr, mitFuss) {
    const hoehe = 480 + (mitFuss ? FUSS : 0);
    const sk = Math.min(w / 560, h / hoehe);                         // im Hochformat dürfen die Türme am Rand angeschnitten sein
    g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = rgb(BG); g.fillRect(0, 0, w * dpr, h * dpr);
    g.setTransform(dpr * sk, 0, 0, dpr * sk, dpr * (w / 2 - 400 * sk), dpr * (h - hoehe * sk) / 2);
    g.save(); g.beginPath(); g.rect(-400, -100, 1600, 580); g.clip(); buehne(t / 1000); g.restore();
    balken(t);
    if (mitFuss) fuss(t);
  }

  // ---- im eigenen Faden ----
  if (typeof window === "undefined") {
    let fl = null, gr = { w: 1, h: 1, dpr: 1 }, an = true, bilder = 0;
    self.onmessage = (ev) => {
      const m = ev.data || {};
      if (m.leinwand) { fl = m.leinwand; g = fl.getContext("2d"); }
      if (m.groesse) { gr = m.groesse; if (fl) { fl.width = Math.max(1, Math.round(gr.w * gr.dpr)); fl.height = Math.max(1, Math.round(gr.h * gr.dpr)); } }
      if (m.anteil != null && m.anteil > stand.echt) stand.echt = m.anteil;
      if (m.text != null) stand.text = m.text;
      if (m.fehler) stand.fehler = true;
      if (m.ende) an = false;
      if (m.frage) self.postMessage({ bilder });                     // für die Tests: wie viele Bilder gezeichnet wurden
    };
    const t0 = performance.now();
    const schritt = () => {                                          // eigener Takt (rAF gibt es nicht in jedem Worker)
      if (!an) return;
      if (fl) { try { bild(performance.now() - t0, gr.w, gr.h, gr.dpr, true); bilder++; } catch (e) { /* weiterzeichnen */ } }
      setTimeout(schritt, 33);
    };
    schritt();
    return;
  }

  // ---- auf der Seite ----
  /* Schneller Start (ab 1.57): steht ein gemerkter Stand bereit, zeigt die App sofort die Oberfläche – die Gans tanzt dann gar
     nicht erst los (window.gansSpaeter holt sie nach, falls der schnelle Weg doch nicht geht). */
  if (window.tekkStart && window.tekkStart.sofort && !window.tekkStart.gansLos) { window.gansSpaeter = () => { window.tekkStart.gansLos = true; aufDerSeite(); }; return; }
  aufDerSeite();
  function aufDerSeite() {
  const fl = document.getElementById("start-gans");
  let werk = null;
  try {
    if (fl && fl.transferControlToOffscreen && typeof Worker !== "undefined" && typeof OffscreenCanvas !== "undefined") {
      werk = new Worker("gans.js");
      const off = fl.transferControlToOffscreen();
      werk.postMessage({ leinwand: off }, [off]);
      document.getElementById("start").classList.add("werk");
    }
  } catch (e) { werk = null; }
  const groesse = () => { if (werk && fl.isConnected) werk.postMessage({ groesse: { w: fl.clientWidth, h: fl.clientHeight, dpr: window.devicePixelRatio || 1 } }); };
  window.gansFortschritt = (text, anteil) => {
    if (anteil > stand.echt) stand.echt = anteil;
    stand.text = text;
    if (werk) werk.postMessage({ text, anteil });
  };
  window.gansFehler = () => {                                         // die Fehlermeldung steht wieder als Text unter der Gans
    stand.fehler = true;
    if (werk) werk.postMessage({ fehler: true });
    const st = document.getElementById("start"); if (st) st.classList.remove("werk");
  };
  window.gansWerk = werk;
  if (werk) {
    groesse(); window.addEventListener("resize", groesse);
    const wache = setInterval(() => { if (!fl.isConnected || !document.getElementById("start") || document.getElementById("start").hidden) { werk.postMessage({ ende: true }); clearInterval(wache); setTimeout(() => werk.terminate(), 200); } }, 1000);
    return;
  }

  function lauf(t) {
    if (!fl || !fl.isConnected) return;
    const dpr = window.devicePixelRatio || 1, w = fl.clientWidth, h = fl.clientHeight;
    if (fl.width !== Math.round(w * dpr) || fl.height !== Math.round(h * dpr)) { fl.width = Math.round(w * dpr); fl.height = Math.round(h * dpr); }
    g = fl.getContext("2d");
    bild(t, w, h, dpr, false);
    const b = document.getElementById("start-stand");
    if (b) b.style.width = (stand.zeig * 100).toFixed(1) + "%";
    const pz = document.getElementById("start-prozent");
    if (pz) pz.textContent = Math.floor(stand.zeig * 100) + " %";
    const tx = document.getElementById("start-text");
    if (tx && !tx.dataset.fehler) tx.textContent = stand.text + " " + ".".repeat(1 + ((t / 400) | 0) % 3);
    requestAnimationFrame(lauf);
  }
  requestAnimationFrame(lauf);
  }
})();
