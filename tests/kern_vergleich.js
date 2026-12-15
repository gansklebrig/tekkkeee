#!/usr/bin/env node
/* Kern-Vergleich: spielt denselben Track durch den WebAssembly-Kern – und zwar durch die echte ton.js der App – und
   vergleicht den Ton mit dem des C-Kerns (kern_bezug.py).   kern_vergleich.js <dist/www> <bezug-ordner> */
const fs = require("fs"), path = require("path");
const [www, bezug] = process.argv.slice(2);
const auftrag = JSON.parse(fs.readFileSync(path.join(bezug, "befehle.json"), "utf8"));
let Klasse = null;
const nachrichten = [];
global.sampleRate = 48000;
global.AudioWorkletProcessor = class { constructor() { this.port = { postMessage: (m) => nachrichten.push(m), onmessage: null }; } };
global.registerProcessor = (_n, k) => { Klasse = k; };
new Function(fs.readFileSync(path.join(www, "ton.js"), "utf8"))();
const GI = {};
auftrag.G.forEach((n, i) => { GI[n] = i; });
const wasm = fs.readFileSync(path.join(www, "tekk.wasm"));
const p = new Klasse({ processorOptions: { wasm: wasm.buffer.slice(wasm.byteOffset, wasm.byteOffset + wasm.byteLength), GI } });
const sende = (b) => p.port.onmessage({ data: b });
const hex = (h) => Uint8Array.from(h.match(/../g).map((x) => parseInt(x, 16)));
for (const k of auftrag.klaenge) {
  const roh = fs.readFileSync(k.datei);
  sende({ c: "sample", slot: k.slot, d: new Float32Array(roh.buffer.slice(roh.byteOffset, roh.byteOffset + roh.byteLength)) });
}
for (const b of auftrag.befehle) sende(b.c === "schritte" ? { ...b, d: hex(b.d) } : (b.c === "lang" ? { ...b, d: b.d ? hex(b.d) : new Uint8Array(0) } : b));
sende({ c: "muster", m: 2 });
sende({ c: "play", an: 1 });
const fehler = nachrichten.filter((m) => m && m.fehler);
if (fehler.length) { console.error("Fehler aus dem Ton-Faden:", fehler); process.exit(1); }
const soll = new Float32Array(fs.readFileSync(path.join(bezug, "bezug.f32")).buffer.slice(0));
const l = new Float32Array(128), r = new Float32Array(128);
let sq = 0, sqd = 0, maxd = 0, spitze = 0;
for (let i = 0; i < auftrag.bloecke; i++) {
  p.process([], [[l, r]]);
  for (let j = 0; j < 128; j++) {
    const a = soll[(i * 128 + j) * 2], b = soll[(i * 128 + j) * 2 + 1];
    const dl = l[j] - a, dr = r[j] - b;
    sq += a * a + b * b; sqd += dl * dl + dr * dr;
    maxd = Math.max(maxd, Math.abs(dl), Math.abs(dr)); spitze = Math.max(spitze, Math.abs(l[j]), Math.abs(r[j]));
  }
}
const n = auftrag.bloecke * 256, rms = Math.sqrt(sq / n), rmsd = Math.sqrt(sqd / n);
const db = 20 * Math.log10(rmsd / rms + 1e-12);
console.log(`${auftrag.name}: Spitze ${spitze.toFixed(3)} · RMS ${rms.toFixed(4)} · Abweichung ${db.toFixed(1)} dB (größte ${maxd.toExponential(2)})`);
if (!(rms > 0.01) || !(db < -40)) { console.error("Der WebAssembly-Kern klingt anders als der C-Kern!"); process.exit(1); }
