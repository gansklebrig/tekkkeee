# Tekk-Maschine

Groovebox für den Zynthian V5: Schritt-Raster, eigene Klänge, ein Würfel für komplette tanzbare Tracks – läuft allein
im Vollbild, ohne Rechner.

- 8 Spuren (jede Sample oder Synth), 16 Muster mit bis zu 64 Schritten, eigene Länge je Spur
- je Schritt: Ton, Anschlag/Akzent, Länge, Slide, Wirbel (Ratchet), Chance
- 211 Klänge ab Werk: 31 berechnete (Tekk-Kicks, Claps, Hats …) und 180 freie Aufnahmen (CC0, gemeinfrei – Kicks, Snares,
  Hats, Tabla, Percussion, Bass-Töne, Flächen, Effekte; Nachweis in `samples/frei/LIZENZ.md`), eigene WAVs dazu
- Synth mit Filter-Hüllkurve, Slide, Sub, Akkorden – von Hüpf-Bass über Acid bis Fläche
- Würfel: Tekk, Hardtekk, Techno, Acid, Psy-Bounce, Ambient-Techno – je Track vier Muster (Intro, Haupt, Voll, Break)
- Beat bauen mit vier Reglern: Figur (80 fertige Rhythmen und Linien) · Dichte · Drehen · Lebendig; Variation und Auto-Fill
- 5 Werk-Presets mit Tekk-Klang, 14 Synth-Klänge; eigene Klänge und Stimmungen speichern, laden, löschen
- Regler-Bewegungen aufzeichnen (Automation je Muster), Klänge vom USB-Stick holen
- Live: Fill, Aufbau, Stotter, Break zum Festhalten (F1–F4), Filter, Delay, Hall, Zerre, Pumpen (Sidechain)
- MIDI-Clock als Master oder Slave, Noten rein (spielen, aufnehmen) und raus (Kanal je Spur)
- Audio-Eingang (Handpan, Mikrofon, Instrument) mit Hall und Delay, Mitschnitt als WAV
- Tonart frei wählbar – alle Melodien ziehen mit
- Verlinkt mit Mischpult (ZynSimple), DJ-Pult, Barden Beats und Bard Hero; Updates von GitHub mit einem Tipp

## Installieren (per SSH auf dem Zynthian, mit Internet)

```
curl -sL https://github.com/gansklebrig/tekkkeee/archive/refs/heads/main.tar.gz | tar xz -C /root && bash /root/tekkkeee-main/install.sh && tekk-maschine start
```

Anleitung: [ANLEITUNG.md](ANLEITUNG.md) · Das GitHub-Repository für Updates steht in der Datei `REPO`.
