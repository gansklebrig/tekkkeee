# Tekk-Maschine für Android

Die Groovebox vom Zynthian als Handy-App: Schritt-Raster, 8 Spuren (Sample oder Synth), 16 Muster, der Würfel für
komplette tanzbare Tracks – alles mit dem Finger statt mit Tasten und Drehreglern.

**Es ist dieselbe Maschine.** Klang-Kern (`engine.c`), Würfel (`generator.py`), Presets und Projekt-Modell kommen
unverändert aus der Tekk-Maschine des Zynthian (Zweig `main` von gansklebrig/tekkkeee) und werden beim Bauen nur anders
übersetzt: der Kern nach WebAssembly, der Würfel läuft mit Pyodide. Ein Test vergleicht bei jedem Bau den Ton des
WebAssembly-Kerns mit dem des C-Kerns – sie müssen gleich klingen. Was am Zynthian besser wird, steckt beim nächsten
Bau auch in der App.

- alle 15 Würfel-Stile und 8 Arten, Würfeln bei laufender Musik mit weichem Übergang (Tops und Melodien blenden aus, auf der Eins kommen Kick und Bass neu, der Rest blendet ein, das Tempo gleitet), ganze Würfe bewerten („passt“ / „nein“), Spuren festhalten
- alle 1086 Klänge (CC0) im Regal, 16 Synth-Klänge, 7 fertige Tracks; „gut“/„raus“ lenkt den Würfel („gut“ merkt den Klang mit seinen aktuellen Einstellungen)
- Raster: tippen · wischen (mehrere Schritte in einem Zug) · lange drücken (Ton, Anschlag, Länge, Chance, Wirbel, Slide, Versatz)
- Melodie-Engine (wie am Zynthian ab 1.29): jede Note mit Grund, Phrasen über vier Takte (Melodie-Spur 64 Schritte), Motive, die wiederkommen, Lead-Arten je Stil; neuer Wert „Akkord in der Leiter“ beim Regler *Folgt*
- Pads mit vielen Bänken, darunter der Reiter „Rausch & Visionen“: 112 kurze Sätze über Drogen, Rausch, Bewusstsein und Visionen aus LibriVox-Lesungen (14 Bänke, wie am Zynthian ab 1.30)
- ✎ Halten im Raster: Bearbeiten wie an einem Step-Sequencer – die Variation wiederholt sich, Lied-Kette und Regie warten; Variationen wechseln, Spur leeren, Variation kopieren/einfügen, Seite folgt (wie am Zynthian ab 1.27)
- Ab 1.56 (Kern 1.41): **eingängigere Melodien** (66 neue Haken, der beste von fünf Hook-Kandidaten je Wurf, Hook im Intro angedeutet), auf dem Track-Blatt die Zeile „Hook … eingängig … %“; **Instrumente vorn** (Aufnahmen als Melodie/Akkord waren 5–13 dB zu leise), Dub-Techno mit Akkord-Puls; „Kurz erklärt“ ergänzt
- Ab 1.55 (Kern 1.39): **Feinschliff – klingt fertig produziert**: ein gemeinsamer Raum je Stil (Vorverzögerung, Hochpass im Rückweg, Ducking durch die Kick), Breite je Rolle (Hats, Flächen, Effekte breit und mono-fest; Mono-Wächter), Leben in den Drums (kein Schlag wie der andere, fest je Saat), Mischregeln aus dem Mess-Abgleich (Kick-Maß, Melodie vorn) und auf den Cent gestimmte Klänge – ☰ → Mastering: „Klänge stimmen“, „Raum“, „Breite“, „Leben in den Drums“
- Ab 1.54 (Kern 1.38): **Kette hält** – breiter Knopf auf „Spielen“ und der Start-Seite: die Variation läuft in Schleife, antippen einer anderen wechselt und bleibt, nochmal = die Kette läuft von dort weiter · **Synth-Klänge bewerten und ausblenden** („Säge · hell · scharf“; „gut“/„raus“ auf der Klang-Seite und in der Wurfkarte, ☰ → „Verbannte Klänge wieder zulassen“) · Unterfamilien mit drei verbannten Klängen kommen seltener, Psycore/Dark Psy mit weniger schrillen Effekten · Dub neu und Klang-Familie „Welt“
- Bewertungen (wie am Zynthian ab 1.31): Pad 2 s halten = Daumen hoch / Favorit / Daumen runter (Bank „♥ Favoriten“ füllt sich selbst, Ausgeblendetes holt ☰ zurück); Wurfkarte mit „Instrumente / Klang“, „Melodie“, „Struktur / Aufbau“ – der Würfel meidet, was in einem Stil mehrfach schlecht war (☰ → „Bewertungen beeinflussen den Würfel“)
- Bauen ohne Tippen: Figuren, Dichte, Drehen, Lebendig, Spur würfeln
- Mischer mit 8 Fadern (Pegel, Pan, Filter, Delay, Hall, Pumpen, Psy-Effekt, Zerre), Stumm, Solo, 8 Stumm-Szenen
- Muster: Kopie, Variation, Lied-Kette, Übergang, Tonart, Akkordfolge, Auto-Fill
- Live: Filterfeld, Fill, Aufbau, Stotter, Break, Drums weg, Melodie weg, Echo-Wurf, Springen
- Projekte speichern und als Datei sichern – im selben Format wie am Zynthian (hin und her tauschbar)
- Ruhebild „Teich mit Soundsystem“ nach einer Weile ohne Berührung (wie am Zynthian; nie · 20 s · 45 s · 1½ min · 3 min) – mit der Gans am Ufer (wahlweise mit Joint) und, wenn lange Musik läuft, als Party mit tanzenden Waldtieren (nie · 2 · 5 · 10 · 20 min); „🦆 Ruhebild jetzt zeigen“ im Menü
- nie still, solange Musik läuft: die Lückenfahne des Klang-Kerns (Tekk-Maschine 1.18) hält Dub-Lücken und Drop-outs hörbar
- läuft ohne Internet, hoch und quer

Noch nicht in der Handy-Version: MIDI (Clock, Noten – deshalb auch kein „wartet auf Takt“ und keine „Tonart folgt der
Handpan“ aus Tekk-Maschine 1.31: ohne MIDI-Eingang hört die App keine Handpan), Audio-Eingang (damit auch „Eingang (Handpan)“ aus Tekk-Maschine 1.37,
Mikro-Gain, Autotune, Aufnahmen schneiden und eigene Pad-Bänke aus Aufnahmen, Tekk-Maschine 1.08), Mitschnitt, eigene
WAV-Klänge, Aufzeichnen von Regler-Bewegungen (abgespielt werden sie), Set-Liste, Stimmungen.

## Installieren und Updates

Jeder Bau landet als Release mit der Datei **Tekk-Maschine.apk**. Die App aktualisiert sich selbst (☰ → Update): sie
sucht von allein, lädt im WLAN vor, setzt abgebrochene Downloads und Installationen fort und räumt alte
Installationsdateien weg (`Aktualisierer.java`). Obtainium geht ebenfalls. Gespeicherte Tracks bleiben erhalten.

## Aufbau

| Ordner | Inhalt |
|---|---|
| `web/` | die App: `index.html`, `stil.css`, `kern.js` (Start, Ton, Klänge, Speichern), `ui.js` + `ui2.js` (Oberfläche), `ton.js` (Ton-Faden), `api.py` (Brücke zum Würfel) |
| `kern/` | Hülle, mit der `engine.c` unverändert als WebAssembly gebaut wird |
| `werkzeug/` | `bauen.py` baut den App-Inhalt nach `dist/www`, `kern_bauen.sh` den Kern |
| `android/` | die Android-Hülle (eine Activity mit Web-Ansicht, keine Bibliotheken) |
| `tests/` | Code-Prüfung, Kern-Vergleich, die ganze App im Handy-Format durchgespielt, Zufallstest, Bewertungen (`bewertung_test.js`) |

Bauen und Testen am Rechner (braucht clang mit wasm-ld, ffmpeg, Python mit numpy, Node mit Playwright):

```
npm pack pyodide@314.0.8 && tar xzf pyodide-314.0.8.tgz          # → package/
python3 werkzeug/bauen.py <ordner der tekk-maschine> package
python3 tests/server.py dist/www 8123 &
node tests/ui_test.js
```

`dist/www` läuft auch einfach im Browser (http://127.0.0.1:8123) – praktisch zum Ausprobieren am Rechner.

Die Versionsnummer steht in `VERSION`; GitHub hängt die Lauf-Nummer an. Der Signaturschlüssel liegt verschlüsselt in
`android/keystore/tekk.jks.enc`, das Kennwort dazu als Secret `secretekk` im Repository.

## iPhone und iPad: die Web-App

Dieselbe App läuft ohne App Store im Browser und lässt sich wie eine App auf den Home-Bildschirm legen:

1. Einmalig im Repository: **Settings → Pages → „Deploy from a branch“ → Zweig `gh-pages`, Ordner `/ (root)` → Save.**
2. Am iPhone in **Safari** `https://gansklebrig.github.io/tekkkeee/` öffnen, auf „Teilen“ tippen, **„Zum Home-Bildschirm“**.

Danach startet die Tekk-Maschine im Vollbild und auch ohne Netz (Programm und benutzte Klänge liegen auf dem Gerät).
Neue Fassungen lädt sie selbst und räumt die alte weg; im Menü steht der Stand unter „Update“. Jeder Bau des Zweigs
`android` veröffentlicht die Web-App neu (Zweig `gh-pages`). Safari vor iOS 18.4 kann kein Opus – dort kommen dieselben
Klänge als FLAC. Geprüft ist die Web-App im Test nur mit Chromium, nicht auf einem echten iPhone.
