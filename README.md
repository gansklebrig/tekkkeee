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
- Ab 1.74: **kein Schadsoftware-Alarm mehr beim Installieren** – die App installiert ihr Update nicht mehr selbst (die Berechtigung dafür ließ Play Protect sie wie eine nachladende Schadsoftware aussehen), sondern legt die Fassung in „Downloads“; installiert wird mit einem Tipp vom System, ganz automatisch weiterhin über Obtainium
- Ab 1.73: **Gamepad-Steuerung** – gedacht fürs Anbernic RG353V (Android 11, 640×480), gültig für jedes Pad an USB oder Bluetooth. Derselbe Gedanke wie am Zynthian: antippen = was draufsteht, L2 halten = zweite Belegung (dann steht die Tastenkarte im Bild). Die beiden Sticks sind die vier Drehregler der Ansicht (links 1/2, rechts 3/4, je weiter ausgelenkt desto schneller, Stick drücken = zurück auf den Grundwert). Jede der 17 Tasten ist frei belegbar: ☰ → Gamepad. Dazu ein engeres Bild für kleine Handheld-Bildschirme
- Ab 1.57: **schneller Start** – die Oberfläche steht sofort mit dem zuletzt gespeicherten Track und spielt, der Würfel (Python) lädt dahinter aus einem Speicherabbild; solange läuft unter dem Kopf ein schmaler Lade-Streifen, ein Tipp auf den Würfel wird gemerkt. ☰ → ganz unten steht „Start: Bild … · Play … · Würfel …“ (geht auch in den Bewertungs-Bericht)
- Ab 1.70 (Kern 1.64): **ungerade Phrasen und ein Groove je Charakter** – der lange Bogen darf schief geteilt werden (5+3 hinkender Vordersatz, 3+5 gedehnte Antwort, 6+2, 2+6 und bei 16 Takten Mischungen davon; die Gesamtlänge bleibt 8 bzw. 16 Takte, nur die Stellen, an denen der Satz atmet, wandern – der Schnitt steht in der Wurfkarte). Dazu trägt jede der 14 Persönlichkeiten eine eigene Handschrift im Timing: hinter oder vor dem Schlag, wippende Gegenschläge, gleichmäßig oder ungleich (Zeile „Groove“ in der Wurfkarte). Kick, Bass, Melodie und Stab bleiben genau, die Eins jedes Takts bleibt stehen, höchstens ±20 % eines Sechzehntels. Die Psy-Familie, Psycore und die Wellen grooven nicht mit – sie sitzen mit Absicht auf dem Raster. Gemessen über 18 Stile x 16 Würfe: Vielfalt 42,8 → 44,3 %, Melodie 49,9 → 54,5 %, Groove 23,5 → 26,7 %, „Zwillinge“ 7,6 → 4,4 %, Eingängigkeit unverändert
- Ab 1.64 (Kern 1.57): Dub-Techno nachgeschärft – die Sättigung des Dub-Akkords richtet sich nach dem gewürfelten Akkord selbst (dunkler Klang = mehr Obertöne, etwas offeneres Filter), die Hats stehen 0,8 dB weiter vorn
- Ab 1.63 (Kern 1.56): die **zweite Stimme hat einen eigenen Klang** – ein eigenes Instrument statt des geborgten Melodie-Klangs, nach musikalischen Paarungsregeln je Stil und Art (Antwort gegensätzlich, Gegenstimme lang, Bordun aus der Welt-Familie, Schatten dunkel eine Oktave tiefer, Umspielung perkussiv-tonal, Parallele verwandt); der Klang steht mit Namen auf dem Track-Blatt und ist dort zu bewerten (antippen = gut ⇄ offen, links = raus, nächste Paarung), Pegel 4–8 dB unter der Melodie aus der gemessenen Lautheit beider Klänge. Dazu aus dem Kern: kein Liedteil vor dem ersten Drop ist lauter als der Drop (Intro-Andeutung in der Psy-Familie wieder an), eigene Mess-Korridore je Würfel-Art, Dub-Techno mit mehr Präsenz
- Ab 1.60 (Kern 1.47): Nachtrag – die Synth-Melodie rückt nur noch tiefer, wenn sie dabei nicht in den Bass rutscht; über C6 schließt das Filter der Synth-Stimmen
- Ab 1.59 (Kern 1.46): **verbannte Synth-Sorten kommen in keiner Stimme wieder** (der Bann gilt am fertigen Track; sind für eine Aufgabe alle Sorten verbannt, spielt die Melodie eine Aufnahme statt des Synths – das Track-Blatt sagt es; die Liste bleibt über Updates gültig) · **wärmere Synth-Stimmen** (Resonanz-Spitze gedeckelt, sanfter Höhen-Abfall, neue Welle Dreieck, dunklere Würfel-Bereiche) · Einstellung **Synth-Helligkeit** unter ☰ → Mastering (dunkel … hell, 40 % = Grundwert)
- Ab 1.58 (Kern 1.44): **Melodie-Bögen** (die Melodie als Bogen über 8/16 Takte statt der 4-Takt-Phrase – „Kurz (4 Takte)“ bleibt als zweite Spielmethode für den Direktvergleich) und optionale **zweite Stimme** (aus · im Drop · durchgehend); Knöpfe auf dem Track-Blatt und unter ☰, umschalten am laufenden Track
- Ab 1.56 (Kern 1.43): **eingängigere Melodien** (66 neue Haken, der beste von fünf Hook-Kandidaten je Wurf, Hook im Intro angedeutet), auf dem Track-Blatt die Zeile „Hook … eingängig … %“; **Instrumente vorn** (Aufnahmen als Melodie/Akkord waren 5–13 dB zu leise), Dub-Techno mit Akkord-Puls; „Kurz erklärt“ ergänzt
- Ab 1.55 (Kern 1.39): **Feinschliff – klingt fertig produziert**: ein gemeinsamer Raum je Stil (Vorverzögerung, Hochpass im Rückweg, Ducking durch die Kick), Breite je Rolle (Hats, Flächen, Effekte breit und mono-fest; Mono-Wächter), Leben in den Drums (kein Schlag wie der andere, fest je Saat), Mischregeln aus dem Mess-Abgleich (Kick-Maß, Melodie vorn) und auf den Cent gestimmte Klänge – ☰ → Mastering: „Klänge stimmen“, „Raum“, „Breite“, „Leben in den Drums“
- Ab 1.54 (Kern 1.38): **Kette hält** – breiter Knopf auf „Spielen“ und der Start-Seite: die Variation läuft in Schleife, antippen einer anderen wechselt und bleibt, nochmal = die Kette läuft von dort weiter · **Synth-Klänge bewerten und ausblenden** („Säge · hell · scharf“; „gut“/„raus“ auf der Klang-Seite und in der Wurfkarte, ☰ → „Verbannte Klänge wieder zulassen“) · Unterfamilien mit drei verbannten Klängen kommen seltener, Psycore/Dark Psy mit weniger schrillen Effekten · Dub neu und Klang-Familie „Welt“
- Bewertungen (wie am Zynthian ab 1.31): Pad 2 s halten = Daumen hoch / Favorit / Daumen runter (Bank „♥ Favoriten“ füllt sich selbst, Ausgeblendetes holt ☰ zurück); Wurfkarte mit „Instrumente / Klang“, „Melodie“, „Struktur / Aufbau“ – der Würfel meidet, was in einem Stil mehrfach schlecht war (☰ → „Bewertungen beeinflussen den Würfel“)
- Bauen ohne Tippen: Figuren, Dichte, Drehen, Lebendig, Spur würfeln
- Mischer mit 8 Fadern (Pegel, Pan, Filter, Delay, Hall, Pumpen, Psy-Effekt, Zerre), Stumm, Solo, 8 Stumm-Szenen
- Muster: Kopie, Variation, Lied-Kette, Übergang, Tonart, Akkordfolge, Auto-Fill
- Live: Filterfeld, Fill, Aufbau, Stotter, Break, Drums weg, Melodie weg, Echo-Wurf, Springen
- Projekte speichern und als Datei sichern – im selben Format wie am Zynthian (hin und her tauschbar)
- Ruhebild „Teich mit Soundsystem“ nach einer Weile ohne Berührung (wie am Zynthian; nie · 20 s · 45 s · 1½ min · 3 min) – mit der Gans am Ufer (wahlweise mit Joint) und, sobald Musik läuft, als Party mit tanzenden Waldtieren (ruhig = Stille, Party = Musik; abschaltbar), dazu ab und zu eine Sternschnuppe; „🦆 Ruhebild jetzt zeigen“ im Menü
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

## Radio (ab 1.72)

Die App würfelt in groben Abständen von selbst den nächsten Track und blendet hinüber (Leiste → **Radio**). Sender als
Stilauswahl mit Namen (fest: Alles · Dark Psy · Psycore · Tekk · Psy · Tekk · Ruhig · Beat; eigene durch Ankreuzen, den
Namen vergibt die App). Wechsel nach Zeit, am Ende des Liedteils (Grundwert) oder nach jedem Ketten-Durchlauf; Tonart und
Tempo halten (für die Handpan), „nur was gefällt“ nach den eigenen Bewertungen. Im Laufen: gut/raus bewerten (Klänge,
Stil + Art, Liedform und Charakter lernen mit), nächster, festhalten, behalten. Der nächste Wurf wird rund eine Minute
vorher gerechnet – `web/radio.js`, Test `tests/radio_test.js`. Gleiche Funktion und gleiche Namen wie in der
Zynthian-Fassung 1.66.

## Aufbau

| Ordner | Inhalt |
|---|---|
| `web/` | die App: `index.html`, `stil.css`, `kern.js` (Start, Ton, Klänge, Speichern), `wuerfel.js` (lädt den Python-Kern, auch aus dem Speicherabbild), `ui.js` + `ui2.js` (Oberfläche), `ton.js` (Ton-Faden), `api.py` (Brücke zum Würfel) |
| `kern/` | Hülle, mit der `engine.c` unverändert als WebAssembly gebaut wird |
| `werkzeug/` | `bauen.py` baut den App-Inhalt nach `dist/www`, `kern_bauen.sh` den Kern, `vorrat.py` rechnet `start.js` und die Tracks für den ersten Start, `abbild.js` zieht das Speicherabbild des Würfels |
| `android/` | die Android-Hülle (eine Activity mit Web-Ansicht, keine Bibliotheken) |
| `tests/` | Code-Prüfung, Kern-Vergleich, die ganze App im Handy-Format durchgespielt, Zufallstest, Bewertungen (`bewertung_test.js`), schneller Start (`start_test.js`, Zeiten: `start_messung.js`) |

Bauen und Testen am Rechner (braucht clang mit wasm-ld, ffmpeg, Python mit numpy, Node mit Playwright):

```
npm pack pyodide@314.0.8 && tar xzf pyodide-314.0.8.tgz          # → package/
python3 werkzeug/bauen.py <ordner der tekk-maschine> package --abbild    # --abbild: mit Speicherabbild (braucht Playwright/Chromium)
python3 tests/server.py dist/www 8123 &
node tests/ui_test.js
node tests/start_test.js                                        # schneller Start
node tests/start_messung.js http://127.0.0.1:8123/index.html 5  # Start-Zeiten je Phase, Rechner 5-fach gedrosselt
```

`dist/www` läuft auch einfach im Browser (http://127.0.0.1:8123) – praktisch zum Ausprobieren am Rechner.

Die Versionsnummer steht in `VERSION`; GitHub hängt die Lauf-Nummer an. Der Signaturschlüssel liegt verschlüsselt in
`android/keystore/tekk.jks.enc`, das Kennwort dazu als Secret `secretekk` im Repository.

## Der Ladeweg (schneller Start, ab 1.57)

Früher wartete die Oberfläche, bis Python gestartet, alle Module importiert und alle Werk-Klänge geladen waren. Jetzt:

1. **Sofort das Bild.** `start.js` (vom Bau erzeugt) bringt Fassung, Klang-Liste und `api.info()` fertig mit. Der zuletzt
   gemerkte Stand liegt im Speicher des Geräts (`tekk.schnell`: Track, seine Befehle für den Klang-Kern, Mastering-Werte,
   Pad-Belegung) – die Oberfläche zeichnet sich damit, ohne dass Python läuft. Beim allerersten Start kommt stattdessen
   einer der im Bau fertig gewürfelten Tracks (`erst-<n>.json`).
2. **Dann der Ton.** Klang-Kern (`tekk.wasm`) und nur die Klänge dieses Tracks → Play geht.
3. **Dahinter der Würfel.** `wuerfel.js` lädt `py/abbild.bin` – den gepackten Speicher eines fertig gestarteten Python mit
   allen importierten Modulen, beim Bauen in Chromium gezogen und gegengeprüft (`werkzeug/abbild.js`). Kein Python-Start,
   kein Import, kein Übersetzen. Danach wird der Zufall neu gemischt und der Geschmack frisch gelesen (`api.nach_abbild()`).
   Fehlt das Abbild oder scheitert es, startet Python wie früher (langsamer, sonst gleich; `?ohneabbild` an der Adresse erzwingt das).
   Das Abbild gilt nur in Chromium (Android-Web-Ansicht, Chrome) – dort ist es gezogen und geprüft; Safari und Firefox
   nehmen den alten Weg für den Würfel, Bild und Ton stehen auch dort sofort.
4. **Zuletzt** die übrigen Werk-Klänge, einzeln und mit Pausen.

Bis der Würfel da ist, gehen Play/Stop und die Seiten; alles andere fängt `kernSperre` in `ui2.js` ab (ein Tipp auf den
Würfel wird gemerkt). Nach einem Update gilt der gemerkte Stand nur noch als Bild: spielbar ist der Track, sobald der
Würfel ihn in die neue Fassung übersetzt hat (`tekk.schnell` trägt die Bau-Kennung und die Nummer des letzten Sicherns).

**Eine neue Python-Datei des Kerns eintragen:** nur in `werkzeug/bauen.py` in die Liste `PY_DATEIEN` (Daten-Dateien aus
`samples/`: `DATEN_DATEIEN`). Der Bau packt alles in `py/paket.json`; eine Ladeliste in `web/kern.js` gibt es nicht mehr.
Neue Funktionen der Brücke wie bisher in `web/api.py` (und in `_ERLAUBT`). Wichtig für das Abbild: Module dürfen beim
Import nichts festhalten, was je Start frisch sein muss – eigene `random.Random()`-Würfel auf Modul-Ebene mischt
`api.nach_abbild()` neu, alles andere (Uhrzeit, gelesene Nutzer-Dateien) gehört in Funktionen, nicht in den Import.

Start-Zeiten: ☰ → ganz unten („Start: Bild … · Play … · Würfel …“, darunter alle Phasen in Millisekunden); dieselben Zeilen
stehen im Bewertungs-Bericht. Im Bau misst `tests/start_messung.js` mit gedrosseltem Rechner – ein Nachbau, kein Handy.

## iPhone und iPad: die Web-App

Dieselbe App läuft ohne App Store im Browser und lässt sich wie eine App auf den Home-Bildschirm legen:

1. Einmalig im Repository: **Settings → Pages → „Deploy from a branch“ → Zweig `gh-pages`, Ordner `/ (root)` → Save.**
2. Am iPhone in **Safari** `https://gansklebrig.github.io/tekkkeee/` öffnen, auf „Teilen“ tippen, **„Zum Home-Bildschirm“**.

Danach startet die Tekk-Maschine im Vollbild und auch ohne Netz (Programm und benutzte Klänge liegen auf dem Gerät).
Neue Fassungen lädt sie selbst und räumt die alte weg; im Menü steht der Stand unter „Update“. Jeder Bau des Zweigs
`android` veröffentlicht die Web-App neu (Zweig `gh-pages`). Safari vor iOS 18.4 kann kein Opus – dort kommen dieselben
Klänge als FLAC. Geprüft ist die Web-App im Test nur mit Chromium, nicht auf einem echten iPhone.
