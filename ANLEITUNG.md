# Tekk-Maschine – Anleitung

## Starten und zurück

- Start: im Mischpult (ZynSimple) über die Programme, oder per SSH `tekk-maschine start`.
  Beim allerersten Start werden einmalig Pakete geladen (Internet nötig), der Klang-Kern gebaut und die Klänge berechnet.
- Zurück: **MENU** → „Mischpult (ZynSimple)“. Dort stehen auch DJ-Pult, Barden Beats und Bard Hero.
- BACK 3 Sekunden halten öffnet das Menü ebenfalls. Das Menü sind acht Kacheln (Projekt · Lied · Klang · Mitspielen · Takt & MIDI · Bühne · Programme · Gerät); eine Kachel öffnet ihre kurze Liste, BACK führt zurück, MENU auf der Kachelseite zeigt alles in einer Liste.
- **Notausgang:** BACK 10 Sekunden am Stück halten bringt dich zurück ins Mischpult – auch wenn die Maschine hängt. Beim nächsten Einschalten startet dann das Mischpult (sonst startet der Zynthian immer im zuletzt offenen Programm).

## Das Bild

| Bereich | Inhalt |
|---|---|
| oben | die gemeinsame Leiste „Was spielt gerade“ (52 px, ab 1.17): Start/Stop · Tempo (antippen = tippen) · Takt-Quelle · Handpan → Streichfett · Tonart · Variation/Lied-Teil · Ton (Pegel, LUFS) · Last · Schloss · Menü |
| Mitte | die gewählte Ansicht |
| rechts | die vier Drehregler – zeigen immer, was sie gerade ändern. Am Display: hoch/runter ziehen, antippen = drücken |
| unten | vier Fenster + Aufnahme |

## Tasten am Zynthian

**Ein Gedanke für alles: antippen = was draufsteht, halten = die Ebene dieser Taste.** Solange eine Ebenen-Taste gehalten
wird, haben die anderen Tasten eine zweite Bedeutung, leuchten in den passenden Farben, und unten im Bild steht die
Tastenkarte: was jede Taste und jeder Regler gerade tut. Loslassen = alles wie vorher. Ist ein Menü, eine Liste, das
Klang-Regal oder die Hilfe offen, gehören nur Pfeile, SEL, BACK, MENU und Regler 1 dem Menü – alle anderen Tasten und
Regler wirken wie auf der zuletzt benutzten Seite (ab 1.20). (MENU → „Tastenkarte immer zeigen“ lässt sie stehen.)

| Antippen | |
|---|---|
| PAD · CTRL · MIXER · ZS3 | Raster · Klang · Mischer · Spielen. **Nochmal antippen = zweite Seite:** PAD Schritt → Bauen → Fein · CTRL nächste Regler-Seite · MIXER Bühnen-Check → MIDI-Weg · ZS3 Lied → **Radio** (ab 1.66). **ALT** antippen = von überall zum Spielen, dort nochmal = Effekt-Pult |
| PLAY · STOP · REC | Start/Stop · Stop · **REC 5 s halten** = Aufnahme an/aus (Noten und Regler-Bewegungen; antippen nimmt nie auf) |
| F1 · F2 · F3 · F4 | Fill · Aufbau · Stotter · Break – solange gehalten |
| TEMPO · MENU | Tempo tippen (halten: Szenen) · Menü |
| Pfeile · SEL · BACK | je nach Ansicht (steht in der Tastenkarte) · zurück zum Raster |

Die **acht Nummern-Tasten** sind die beiden unteren Viererreihen: BACK ↑ SEL F3 = 1–4, ← ↓ → F4 = 5–8.

| Halten | Nummern-Tasten 1–8 | außerdem |
|---|---|---|
| **MIXER** (Stumm-Ebene) | Spur stumm/laut – leuchten in Spurfarbe, stumm = matt | F1 alle laut · F2 Solo |
| **CTRL** (Spur-Ebene) | Spur wählen und anspielen | F1 Klang-Regal · F2 Spur würfeln |
| **ZS3** (Muster-Ebene) | Muster wechseln (im Takt) – grün läuft, gold gewählt, matt leer | F1 Bank A/B ↔ C/D · F2 Variation · PLAY Kette hält ⇄ läuft · TEMPO Übergang · **Regler 3 drücken: Melodie Kurz ⇄ Bögen · Regler 4 drücken: zweite Stimme aus → im Drop → durchgehend** (ab 1.44) |
| **PAD** (Bau-Ebene) | nächste Figur für diese Spur | F1 Regler-Art · F2 Takt 1 → alle · **PLAY ✎ Halten an/aus** |
| **TEMPO** (Szenen-Ebene) | Stumm-Szene abrufen (wechselt auf dem Takt) | F1 Speichern, dann Szene · F2 alle laut |

| **ALT** halten (Schnellgriffe, überall) | |
|---|---|
| Regler 1 · 2 · 3 · 4 | Tempo · Eingang (Handpan) · Filter · Lautstärke (drücken: tippen · Eingang an/aus · Filter Mitte · Lautstärke normal) – Swing steht seit 1.37 im Menü unter „Takt und MIDI“ |
| ← → · ↑ ↓ · SEL | Muster zurück/weiter · Spur hoch/runter · Spur stumm |
| F1 · F2 (halten) · F3 · F4 | Drums weg · Melodie weg · Stotter-Länge · Filter Mitte |
| MENU · BACK · REC | Speichern · Rückgängig · Mitschnitt (REC 5 s halten) |
| PLAY · STOP · TEMPO | von vorn · alles still · Metronom |
| PAD · CTRL · MIXER · ZS3 | Bauen-Regler · Klang-Regal · alle Spuren laut · Variation davon |

Falls die acht Nummern-Tasten an deinem Gerät nicht als zwei Viererreihen liegen: die Liste `NUMMERN` in
`steuerung.py` legt sie fest.

## Die Ansichten

**Raster** – alle 8 Spuren, 16 Schritte. Leeres Feld antippen setzt einen Schritt. Gesetzten Schritt antippen wählt ihn
aus, nochmal antippen löscht ihn. Regler: 1 Ton (drücken: Slide) · 2 Anschlag (drücken: Akzent) · 3 Länge (drücken:
Wirbel ×2–4) · 4 Chance (drücken: löschen). Spurname = wählen und vorhören, M = stumm. Bei langen Mustern blättert
„Takt 1/2“.

**Variationen-Leiste** (oben im Raster, A1 … D4): Grün unterstrichen = spielt gerade. Eine Variation antippen = sie wird
**festgehalten** (Gold mit Schloss): das Raster zeigt und bearbeitet sie, die Musik läuft unverändert weiter. Die
festgehaltene nochmal antippen, „bleibt“ antippen oder **BACK** = das Raster **folgt wieder dem Takt**. ZS3 + Nummer
schaltet auch beim Festhalten die Musik um. **Lang drücken** = kopieren: Ziele antippen (grün mit +), links „ganz“ ⇄
„Spur …“ (nur die gewählte Spur), dann „Einfügen“ oder **SEL**. ✕ oder **BACK** bricht ab; Rückgängig holt alles zurück.

**✎ Halten** (rechts in der Variationen-Leiste, oder **PAD + PLAY**): Bearbeiten wie an einem Step-Sequencer. Die
bearbeitete Variation wiederholt sich, die Lied-Kette wartet, Fills, Übergänge und Entwicklung der Regie und Auto-Fill
ruhen – der Takt läuft weiter, jede Änderung hört man beim nächsten Durchlauf. Eine Variation antippen (oder ZS3 +
Nummer) = dorthin wechseln und dort bleiben. **BACK**, „✎ hält“ antippen oder nochmal PAD + PLAY = aus: die Kette läuft
ab hier weiter.

**Beat bauen ohne Tippen** – im Raster PAD nochmal drücken (oder „Bauen“ antippen). Die Regler gelten dann für die
gewählte Spur: 1 **Figur** dreht durch fertige Rhythmen bzw. Bass-Linien, Motive und Stab-Muster (drücken: Spur leeren) ·
2 **Dichte** dünnt aus, ohne etwas zu löschen – die wichtigsten Schläge bleiben am längsten (drücken: 100 %) ·
3 **Drehen** schiebt die Spur schrittweise (drücken: Takt 1 auf alle Takte kopieren) · 4 **Lebendig** streut kleine
Zufälle ein: mal ein Wirbel, ein leiser Zwischenschlag, ein Oktavsprung (drücken: aus). So entsteht ein Beat in
Sekunden: Spur wählen, Figur drehen, Dichte einstellen, nächste Spur.

**Klang** – oben die Spur, darunter Seiten mit je vier Reglern. „Spur würfeln“ erfindet nur diese Spur neu. Jede Spur
kann Sample oder Synth sein. „Klang wählen“ zeigt alle Klänge zum Durchhören.

**Mischer** – Pegel ziehen, Solo, Stumm, Summe, Eingangspegel. Regler: Pegel · Pan · Hall · Lautstärke.

**Muster** – 16 Plätze; antippen wechselt im Takt. „Würfeln“ baut sofort einen neuen Track im Stil, der daneben steht
(Pfeile blättern, Mitte öffnet die Liste). Jeder Wurf füllt zwölf Muster: Reihe A Intro · Haupt · Voll · Break, Reihe B
Haupt 2 · Haupt 3 · Voll 2 · Voll 3, Reihe C Gipfel · Aufbau · Nackt · Outro; Reihe D bleibt frei für eigene Kopien.
Dazu zieht jeder Wurf eine Bauart (z. B. Hypnose, Frage und Antwort, Dreierfigur – siehe „Bauarten“ am Ende).
Intro, Aufbau und Voll 3 bringen eine Filterfahrt mit (löschbar über „Bewegungen“). „Variation davon“ legt
eine veränderte Kopie auf den nächsten freien Platz (nochmal tippen = stärker: leicht, deutlich, kräftig). „Auto-Fill“
spielt am Ende jedes 4. oder 8. Takts von selbst einen kurzen Wirbel. Kopieren, Leeren,
Rückgängig (12 Schritte), Kette (Reihenfolge der Muster als Lied), Tonart, Metronom, Takt von hier/von außen.
Regler: Tempo · Filter · Echo · Ausdünnen (drücken + drehen schaltet weitere durch).

**Spielen** – seit 0.34 ein Fenster für alles, was früher „Muster“ und „Live“ war (siehe „Spielen: ein Fenster“ weiter unten).
Regler: Filter (drücken: Mitte) · Delay-Echos · Hall-Pegel · Transponieren.

## Lied: Akkorde, Kette, Szenen (Muster-Ansicht, zweite Seite)

**Akkordfolge** – bis zu acht Akkorde, je ½ bis 4 Takte. Die Muster stehen auf dem Grundton; die Folge schiebt alle Spuren,
die „Folgt Akkorden“ eingeschaltet haben (Klang → Seite „Ton“; bei gewürfelten Tracks Bass, Acid und Stabs), und zieht
die Töne dabei in die Skala. Zelle antippen = wählen, nochmal = eine Stufe höher; Regler 1 Akkord · 2 Anzahl ·
3 Dauer. „Folge aus“ = alles bleibt auf dem Grundton. Auch Sample-Spuren können folgen: dann ziehen sie zusätzlich bei
einem Tonart-Wechsel mit (Bass-Töne, Töne und Flächen aus dem Regal tun das von selbst).

**Kette** – das Lied. Drei Wege, sie zu bauen:
- **Antippen:** In der Leiste stehen alle Muster mit Namen. Antippen hängt eines an; dasselbe nochmal antippen spielt es
  einmal öfter.
- **Mitschreiben** (Knopf oder REC auf dieser Seite): Start drücken und die Muster wechseln, wie das Lied laufen soll –
  Reihenfolge und Durchläufe werden notiert. Stop beendet den letzten Abschnitt.
- **Würfeln** legt gleich eine Kette über alle zwölf Muster an.

Einen Eintrag antippen wählt ihn; den gewählten nochmal antippen schaltet die Wiederholungen weiter (1 · 2 · 4 · 8),
Regler 4 stellt sie frei ein. „schieben“ versetzt ihn, „löschen“ nimmt ihn heraus. Mit „Kette: an“ läuft das Lied
durch, auch mitten in der Musik; beim laufenden Eintrag steht, wie oft er noch kommt.

**Stumm-Szenen** – acht gespeicherte Kombinationen aus stummen Spuren. Spuren stumm schalten, „Speichern“, Szene
antippen. Abrufen wechselt genau auf dem nächsten Takt – am schnellsten mit TEMPO halten + Nummern-Taste.

**Übergang** (Muster-Ansicht oder ZS3 halten + TEMPO) – in rund vier Takten zum nächsten Muster: der Aufbau schwillt
an, im letzten Takt setzen Kick und Bass aus, dann kommt das neue Muster mit einem Schlag der FX-Spur. Ein anderes
Muster antippen, während er läuft, ändert nur das Ziel; nochmal „Übergang“ bricht ab.

## Fein-Regler und Effekt-Pult

**Fein** (Raster, PAD dreimal bzw. der Knopf neben „T 1/2“): 1 **Versatz** – der Schritt kommt bis zu einen halben
Schritt früher oder später (das Feld rutscht sichtbar) · 2 Wirbel · 3 Slide · 4 Spurlänge.

**Effekt-Pult** (Live, ALT nochmal): der **Psy-Effekt** – Phaser, Flanger oder Bit-Brecher – mit Tempo, Tiefe und
Pegel; welche Spur hineinschickt, stellt „Psy-Effekt“ unter Klang → Effekte ein (oder das Feld im Pult). Darunter
Delay, Hall und Pump-Zeit als Schieber.

## Vom Handy bedienen

Im selben WLAN `http://<Adresse des Zynthian>:8085` öffnen und einmal die PIN eingeben (MENU → Gerät → Fernbedienung am Handy; die Zynthian-Zentrale verlinkt dorthin, solange die
Tekk-Maschine läuft): Start/Stop, Übergang, Tempo, Muster, Spuren stumm, Szenen, Live-Effekte zum Festhalten, Filter,
Lautstärke, Würfeln. Ganz unten: **WLAN** – Netz wählen und das Passwort mit der Handy-Tastatur eingeben (siehe
„WLAN und Netzwerk“). Sonst kann die Seite nichts am System ändern.

## Regler-Bewegungen aufzeichnen

REC an, Start – dann einen Regler drehen oder einen Schieber ziehen (Filter, Hall, Zerre, jeder Klang-Regler einer Spur).
Die Bewegung wird Schritt für Schritt ins laufende Muster geschrieben und läuft ab der nächsten Runde von selbst mit.
Nochmal drüberdrehen überschreibt sie. Ein Regler, der sich von selbst bewegt, trägt ein `~` im Namen. Ohne REC kann man
jederzeit dazwischengreifen, ohne etwas zu zerstören. Löschen: Muster → „Bewegungen: n ×“. Nach Stop und beim Wechsel
auf ein Muster ohne Bewegung springt alles auf die Regler-Stellung zurück. Tempo lässt sich nicht aufzeichnen.

## Presets, Klänge, Stimmungen

- **Werk-Presets** (MENU → Laden): Hüpfburg (Tekk 172), Sägewerk (Hardtekk 186), Kellerrave (Tekk 165), Säurebad (Acid 168),
  Finsterwald (Dark Psy 160), Zappelwald (Psytrance 146), Nebeltanz (Ambient-Techno 120) – je vier Muster und eine fertige Kette.
- **Klang einer Spur** (Klang → Klang wählen), im Klang-Regal: Fach „Meine Klänge“ (dort auch „＋ speichern“), Fach „Synth“ mit
  16 Klängen ab Werk (Hüpf-Bass, Psy-Bass, Acid 303, Kreischer, Dunkel-Lead, Rave-Stab, Fläche …).
- **Stimmung** (MENU → Stimmung speichern / laden): alle 8 Klänge, Effekte und Tempo – Muster und Tonart
  bleiben. Läuft die Maschine gerade, bleibt auch das Tempo. Die Klänge der Werk-Presets gibt es dort ebenfalls.
- Namen vergibt die Maschine selbst („Rostige Säge“) – es gibt keine Tastatur. **Eigenes löschen** legt Dateien in den
  Ordner `papierkorb`.

## Mit der Band

- **TR-8S gibt den Takt:** Muster → „Takt: von außen (Slave)“. Start/Stop an der TR-8S startet und stoppt die Maschine;
  oben steht dann das erkannte Tempo, „EXT“ leuchtet grün, wenn Clock ankommt.
- **Maschine gibt den Takt:** „Takt: von hier (Master)“ – Clock, Start und Stop gehen an alle MIDI-Ausgänge.
- **Tonart:** Muster → Tonart auf Handpan/Didgeridoo stellen. Bass, Acid und Stabs folgen sofort.
- **Handpan oder Mikrofon durch die Effekte:** MENU → Eingang → Pegel aufdrehen, Hall/Delay nach Geschmack.
- **Externe Synths spielen lassen:** Klang → Seite „Ton“ (Sample-Spuren) bzw. „Mix“ (Synth-Spuren) → „MIDI-Kanal raus“ für die Spur setzen.
- **Keytar/Neotone spielt eine Spur:** Spur wählen und spielen; mit REC landen die Noten im Muster.

## Klänge

Ab Werk sind 490 Klänge dabei, alle gemeinfrei (CC0 – auch für Auftritte und Veröffentlichungen); die Quellen stehen in
`samples/frei/LIZENZ.md`. **Klang → Klang wählen** öffnet das Klang-Regal: links die Fächer (Kicks, Snares & Claps, Hats &
Becken, Percussion, Bass, Töne, Flächen & Dunkles, Psy, Stimmen, Effekte, dazu Synth, Meine Klänge und Eigene vom
Stick), rechts die Klänge. Antippen spielt einen Klang an und legt ihn auf die Spur. Am schnellsten geht es mit den
Reglern: 1 wechselt das Fach, 2 geht Klang für Klang durch und spielt jeden an, 4 blättert seitenweise.

**Passend gemacht:** Jeder Klang ist vermessen (Tonhöhe, Lautheit, Helligkeit, Länge – `samples/merkmale.json`). Der Würfel
nimmt als Hi-Hat und Snare nur Klänge, die dafür taugen (kurz und hell bzw. nicht schrill, kein eigener Pfeifton), gibt
jedem die Lautstärke, die zu seiner Rolle passt, und stimmt alles mit eigenem Ton in die Tonart: Kicks auf Grundton
oder Quinte, Trommeln auf den nächsten Skalenton, Flächen und tonale Effekte auf den Grundton. Im Klang-Regal passiert
dasselbe beim Auswählen („auf D gestimmt (+1,3 Halbtöne)“); „Stimmung“ unter Klang zeigt den Wert und lässt sich
verstellen. Die Synths spielen ohnehin exakt (A = 440 Hz).

Für schnelle, dunkle Sachen: Fach **Psy** (Zaps, Quetscher, Aliens, Blubber, Glitches), **Flächen & Dunkles** (Dröhnen,
Geisterchor, Höhle, Wind, Metall), bei den Kicks „Psy“, „Psycore“ und „Dunkel“, bei den Effekten Aufbau, Abfall, Einschlag
und Sog. Jeder Klang lässt sich im Raster mit Regler 1 in der Tonhöhe spielen.

### Eigene Klänge

**Vom USB-Stick:** Stick anstecken, MENU → „Klänge vom USB-Stick holen“. Ordner durchblättern, einen Klang antippen (er
landet gleich auf der gewählten Spur) oder „Alle Klänge dieses Ordners holen“. Es gehen WAV, MP3, FLAC, AIFF und OGG;
jeder Klang wird auf 30 Sekunden begrenzt, Vorhandenes wird nicht überschrieben. Der Stick wird nur gelesen.

**Von Hand:**

WAV-Dateien (mono oder stereo, beliebige Rate, bis 30 s) nach
`/zynthian/zynthian-my-data/tekkmaschine/samples/eigene` legen. Sie erscheinen in „Klang wählen“ ganz oben.

## Dateien

| Ordner in `/zynthian/zynthian-my-data/tekkmaschine` | Inhalt |
|---|---|
| `klaenge` · `stimmungen` · `papierkorb` | eigene Klänge, Stimmungen, Gelöschtes |
| `projekte` | gespeicherte Projekte (der letzte Stand wird zusätzlich automatisch gesichert) |
| `samples/eigene` · `samples/werk` | eigene und eingebaute Klänge |
| `aufnahmen` | Mitschnitte |

## Updates

MENU → „Nach Updates suchen“. Kanal „Stabil“ bekommt nur Versionen, deren Tests grün sind. Abgebrochene Updates werden
fortgesetzt, alte Dateien räumt „Alte Update-Dateien aufräumen“ weg. Das Repository steht in der Datei `REPO`.

**Nach jedem Update wird von selbst aufgeräumt** (ab 1.52): Gleich nach „Fertig!“ sucht die Maschine nach alten
Installationsdateien und räumt sie weg – und vor dem Laden und Entpacken schafft sie nötigenfalls Platz, statt nur zu
melden, dass er fehlt. Gemacht wird das von der gemeinsamen Bibliothek (ab ZynSimple 11.72, im eigenen Faden – die
Oberfläche wartet nie): Dort stehen auch der Schalter **„Nach Updates aufräumen“** (ab Werk an) und die Regel
„laufende Fassung plus eine vorige bleiben liegen“, für alle Programme gleich. Ist eine ältere Bibliothek installiert,
bleibt alles wie bisher.

## Wenn etwas nicht geht

**„kein Ton!“ oben im Bild:** Der Ton-Server des Zynthian (JACK) war weg. Die Tekk-Maschine stößt ihn alle paar Sekunden
an und kehrt von selbst zum Ton zurück, sobald er wieder da ist. Was passiert ist, steht in `tekkmaschine/ton.log`.

Steht die Oberfläche länger als 6 Sekunden, startet ein Wächter nur sie neu – der Ton läuft weiter, das Projekt ist
gesichert – und schreibt nach `tekkmaschine/haenger.log`, an welcher Stelle sie hing.


`tekk-maschine pruefen` (per SSH) zeigt Pakete, Dienste, JACK, MIDI und das Protokoll.

## Wenn der Ton aussetzt oder neu startet

Die Tekk-Maschine führt ein Protokoll über alles, was dem Ton passiert (Neustarts, Aussetzer, verlorene Verbindung zum
Ton-Server). Lesen: **Einstellungen → Protokoll**, oder am Handy die Fernbedienung öffnen (`http://<zynthian>:8085`) und
ganz unten auf „Protokoll“ tippen – der Text lässt sich dort kopieren. Muss der Ton mitten im Spiel neu starten, spielt
die Maschine danach von selbst weiter.

**Ton-Abriss alle 11½ Minuten (behoben in 0.23):** Die Tekk-Maschine schickte ihr Takt-Signal auch an die USB-Buchse, über
die sich der Zynthian einem Rechner als MIDI-Gerät zeigt. Hängt dort kein Rechner, nimmt sie nichts ab, und der Ton-Server
blieb nach genau 699 Sekunden Spielzeit für einige Sekunden stehen. An diese Buchse wird nun nie mehr gesendet.
Bleibt der Ton doch einmal stehen, steht im Fehlerbericht jetzt, wo: Zustand der Soundkarte, was jeder Faden der
Ton-Maschine und des Ton-Servers gerade tat, und die Meldungen der JACK-Bibliothek.

## Würfeln mit Übergang

Läuft Musik und du würfelst, wandert die Maschine weich zum neuen Track. Der Grundsatz seit 0.27: **kein Klang wird bei
voller Lautstärke ausgetauscht.** Jede Schicht wird erst leiser, wechselt im Leisen und kommt dann wieder; die Kick setzt
einen Takt aus und kommt auf die Eins neu. Das gilt auch aus den leeren Variationen (Intro, Kick & Bass …) heraus.

Welcher Übergang kommt, hängt davon ab, wie weit die beiden Tracks auseinanderliegen:

| Übergang | Ablauf | wann |
|---|---|---|
| **fließend** | Becken und Tonales nacheinander: leiser · tauschen · wiederkommen (die Blenden überlappen), zuletzt die Kick | nah beieinander; auch bei mittlerem Tempo-Abstand |
| **von unten** | Melodie und Fläche gehen, neue Kick und neuer Bass kommen zusammen auf die Eins, dann Becken, zuletzt die Melodie | gleicher Stil, fast gleiches Tempo |
| **Echo-Brücke** | alles bekommt lange Echos und verklingt, in die Fahne hinein taucht der neue Track auf | Dub und Verwandte, kleine Abstände |
| **durch den Nebel** | alles verhallt; erst die neue Fläche, dann Becken und Bass, die Melodie, nach einem Takt Aufbau die Kick | Tempo weit auseinander, von ruhig nach hart und zurück |

- **Tempo:** gleitet mit höchstens rund 4,5 % je Takt – das hört man nicht als Ruck. Liegt das neue Tempo nahe am Doppelten
  oder Halben (80 → 170), gleitet das alte dorthin (80 → 85) und wird am Ende nur doppelt gezählt: derselbe Schlag.
  Ist es weiter weg, wechselt das Tempo, während kein Rhythmus zu hören ist (Brücke).
- **Tonart:** Bass, Melodie und Fläche wechseln gemeinsam, während sie leise sind.
- **Ruhige Stile** (Downtempo, Dub, Dub-Techno, Ambient-Techno, Synthwave, Darkwave) bekommen doppelt so lange Blenden,
  keinen Einschlag und keinen Trommelwirbel; die Kick blendet dort aus und ein.
- **Zupackende Stile:** ein Takt ohne Kick mit Aufbau, dann die neue Kick mit Einschlag auf die Eins.

Würfel-Knopf lang drücken (oder Einstellungen → „Übergang beim Würfeln“): von selbst, immer ein bestimmter weicher – oder
einer der elf alten, harten (alles wechselt auf einen Schlag). Nochmal würfeln mitten im Übergang startet den nächsten.

Im **Live**-Fenster liegt unter den sechs großen Tasten eine Reihe mit allen 16 Mustern/Variationen: antippen schaltet
ab dem nächsten Takt um (grün = spielt, blinkender Rand = kommt gleich).

## Ruhige Stile und echte Instrumente

Drei neue Würfel-Stile: **Downtempo** (84–104 BPM, versetzte Kick, Besen- und Staub-Snares, eine Fläche), **Dub**
(66–80 BPM, One Drop / Steppers, Rimshot, schwerer Bass, Akkord-Schläge mit viel Echo) und **Dub-Techno** (114–124 BPM,
gerade Kick, Rim, Dub-Akkorde im Hall). Statt der Acid-Linie spielt hier ein Instrument eine kleine Melodie mit Frage
und Antwort; der Bass ist meist ein echter (Kontrabass, E-Bass, Sub).

Dazu über 320 neue freie Klänge (jetzt 785, alle CC0, Herkunft in `samples/frei/LIZENZ.md`), im Klang-Regal in den neuen
Fächern **Tasten** (Flügel, Klavier, E-Piano, Rhodes, Wurli, Clavi, Orgeln, Cembalo), **Saiten** (Gitarren, E-Gitarren,
Harfen, Zupfer, Psalter, Dan Tranh) und **Bläser** (Tenor- und Altsax, Okarina, Mundharmonika, Flöten, Didgeridoo);
außerdem Kontrabass und E-Bass, akustische und Lofi-Schlagzeuge, Besen, Cajon, Congas, Bongos, Djembe, Darbuka, warme
Flächen, Chöre, Dub-Sirenen, Knistern, Regen, Vögel. Jeder tonale Klang wird beim Auswählen auf die Tonart gestimmt und
lässt sich über die Noten im Raster spielen.

## Fehlerberichte von selbst an GitHub

Startet der Ton neu, bleibt er stumm, hängt die Oberfläche oder stürzt etwas ab, schreibt die Maschine einen Bericht
(was passiert ist, Protokolle, Last, Temperatur, Meldungen des Ton-Servers, welcher Track gerade lief). Mit Internet
geht er binnen einer Minute in das **private Diagnose-Repository** (Ordner `tekk-maschine/`); ohne Internet wartet er
auf dem Gerät (`berichte/offen`, höchstens 40) und geht bei der nächsten Verbindung raus.

Einrichtung: dieselbe wie bei ZynSimple – Zentrale am Handy → Extras → „Diagnose automatisch hochladen“ (privates
Repository + Token mit „Contents: Read and write“). Ist das dort schon eingerichtet, ist hier nichts mehr zu tun.
Stand und Test: Einstellungen → „Fehlerberichte an GitHub“ (antippen sendet einen Test-Bericht).

## Würfel-Arten

Unter dem Stil sitzt ein kleines Feld mit der **Würfel-Art** – antippen schaltet weiter. Der Stil bestimmt Tempo und
Rhythmus, die Art die Stimmung:

- **Gemischt** – jedes Mal eine andere Art (Instrumente am häufigsten); welche es wurde, steht in der Meldung
- **Klassisch** – Synths wie gehabt: Bass, Acid, Stab
- **Instrumente** – ein echtes Instrument spielt die Melodie (Frage und Antwort statt Acid-Gezwitscher), oft auch die Akkorde, manchmal Handtrommeln
- **Orchester** – echte Orchester-Aufnahmen: Violine, Geigen, Bratschen, Celli, Querflöte, Oboe, Klarinette, Fagott, Horn, Trompete, Posaune spielen Melodie und Akkorde (gestrichen, gezupft oder kurz), dazu Pauke, Gong oder Becken
- **Verträumt** – weiche Instrumente, lange Flächen, viel Hall, unteres Tempo des Stils, helle Tonarten
- **Dunkel** – Phrygisch/Harmonisch/Hijaz, tiefe Flächen, dunkle Instrumente, mehr Druck
- **Minimal** – wenig Spuren, trocken, viel Luft
- **Wild** – oberes Tempo, Wirbel, Zwischenschläge, mehr Zerre

Jetzt 1086 Klänge (1055 freie + 31 Tekk-Klänge), darunter das ganze Kammerorchester aus VSCO 2 CE (CC0) im neuen Fach **Streicher** und bei den Bläsern. Neu dabei: Kawai-Flügel, Pianino, Cembali, Pfeifenorgel-Register, Baritonsax,
Tuba, Saxello, vier E-Bässe, mehr Flöten und Harfen sowie berechnete Instrumente (Flöte, Panflöte, Bläsersatz, Klarinette,
Koto, Nylon-Gitarre, Sitar, Cello, Geige, kurze Streicher, Akkordeon, Celesta, Vibraphon, Marimba, Steeldrum, Spieluhr, Handpan).

## Mehrere Finger, Farbstreifen, F1/F2 im Muster-Fenster

- **Mehrere Finger zugleich:** Jeder Finger hält seine eigene Fläche – zwei Live-Tasten gleichzeitig, Taste halten und dabei
  am Filter ziehen, zwei Schieber auf einmal. (Der Bildschirm des Zynthian V5 meldet mehrere Finger; meldet ein Bildschirm
  nur einen, bleibt alles wie bisher.)
- **Farbstreifen an den Variationen** (Live und Muster): zeigt, wie viel in der Variation los ist –
  grün ruhig · gelb mittel · orange voll · rot Gipfel; je länger/höher der Streifen, desto mehr.
- **Im Muster-Fenster:** F1 = Drums weg, F2 = Melodie weg (halten). Mit **ALT**: F1 = Echo-Wurf (alles außer Kick und Bass
  fliegt ins Echo, beim Loslassen klingen die Fahnen aus), F2 = Springen (jeden Takt eine andere Variation; loslassen
  = zurück zur vorigen). In den anderen Fenstern bleiben F1–F4 Fill, Aufbau, Stotter, Break.

## Festhalten, Daumen, Set-Liste

- **Würfel festhalten:** Im Klang-Fenster unten rechts „fest“ (oder CTRL + REC): diese Spur bleibt beim Würfeln, wie sie ist –
  Klang und Schritte. Ein goldener Riegel am Spur-Reiter zeigt es. Bleibt Bass, Melodie oder Akkord, bleibt auch die Tonleiter.
- **Daumen** (für Sample-Klänge und seit 1.37 auch für Synth-Klänge, abschaltbar unter Einstellungen): „+ gut“ (CTRL + PLAY) = der Würfel nimmt diesen Klang
  öfter. „– raus“ (CTRL + MENU) = er kommt nie wieder, und die Spur bekommt sofort einen passenden anderen.
  „+ gut“ merkt sich den Klang **so, wie du ihn gerade eingestellt hast** (Stimmung, Ausklang, Filter, Lautstärke …):
  würfelt die Maschine ihn später wieder, kommt er mit diesen Einstellungen. Erst einstellen, dann „+ gut“.
  Gespeichert in `geschmack.json`, bleibt bei Updates erhalten.
- **Set-Liste:** ZS3 + MIXER legt den laufenden Track hinein, ZS3 + CTRL spielt den nächsten, ZS3 + PAD den vorigen –
  bei laufender Musik mit Übergang. Ansehen, antippen, entfernen: Menü → Set-Liste.
- **Würfeln per Taste:** ZS3 + REC würfelt, ZS3 + MENU schaltet die Würfel-Art weiter.
- **Übergang wählen:** Würfel-Knopf lang drücken (oder Einstellungen → „Übergang beim Würfeln“): jedes Mal anders,
  ein bestimmter der elf – oder keiner.

## Drehregler belegen

Jeder der vier Drehregler kann mehr als seine Grundbelegung. Zwei Wege:
- **Oben auf sein Feld tippen** öffnet die Auswahl als Liste – antippen legt die Belegung auf diesen Regler.
- **Regler drücken und dabei drehen** schaltet dieselbe Auswahl der Reihe nach durch.

Die Auswahl ist aufs Spielen zugeschnitten: zuerst Effekte und Live-Griffe, Pegel stehen ganz hinten (ab 0.46).

| Gruppe | Regler | drehen | drücken |
|---|---|---|---|
| Effekte | Filter | zu ⇄ offen ⇄ hoch | – |
| | Filter-Resonanz | wie stark der Filter pfeift | zurück auf 25 % |
| | Echo | Pegel und Länge der Echos zusammen | aus ⇄ zwei Drittel |
| | Delay-Zeit | Abstand der Echos (1/16 … 1/2) | – |
| | Hall | Pegel und Raumgröße zusammen | aus ⇄ zwei Drittel |
| | Master-Zerre | Zerre über alles | – |
| | Psy-Effekt: Pegel · Tempo · Tiefe · Art | der zweite Effekt (Phaser, Flanger, Bit-Brecher) | – |
| Live | Effekt | wählt einen Live-Effekt: Stotter, Wirbel, Fill, Aufbau, Break, Drums weg, Melodie weg, Nur Kick und Bass, Becken weg, Bass weg, Kick weg, Echo-Wurf, Hall-Wurf, Tauchen, Steigen, Oktave hoch, Zerre, Strudel, Bandbremse | schaltet ihn ein und aus (er bleibt an, ● im Feld) |
| | Stotter | Länge des Stotterns (1/4 … 1/32) | Stotter ein/aus |
| | Ausdünnen | nimmt Spur um Spur heraus: FX, Stab, Acid, Becken, Hat, Snare, Bass – die Kick bleibt | alles wieder da |
| | Variation | zur nächsten / vorigen Variation, in der etwas steht (wechselt im Takt) | nächste |
| | Transponieren | Halbtöne | zurück auf 0 |
| | Stil | Stil für den nächsten Wurf | würfelt |
| Melodie · Bass · Drums | Melodie-Filter · Bass-Filter · Becken-Filter | schließt den Filter der ganzen Gruppe (Acid, Stab, FX · Bass · Hat, Offen) | wie vorher |
| | Melodie → Echo · Melodie → Hall | schickt die Melodie-Spuren ins Echo / in den Hall | wie vorher |
| | Drums → Echo · Drums → Hall | dasselbe für Kick, Snare, Hat, Offen | wie vorher |
| Gewählte Spur | Filter · Delay · Hall · Ausklang · Stimmung · Zerre | nur die Spur, die gerade gewählt ist | – |
| Pegel und Bauen | Drums · Bass · Melodie leiser/lauter, Pegel der Spur, Lautstärke, Musterlänge, Spurlänge | ganz hinten | – |

Weiterdrehen am Effekt-Regler lässt den laufenden Effekt los; STOP lässt wie immer alles los.
Die Wahl merkt sich die Maschine je Fenster und Regler; ein goldener Punkt im Feld zeigt, dass ein Regler umbelegt ist.
Legt man eine Belegung auf einen zweiten Regler, wird der erste wieder frei. Nur drücken (ohne Drehen) löst die Zweitfunktion aus.
Grundbelegung im Spielen-Fenster: Tempo · Filter · Echo · Ausdünnen. Ein neuer Wurf bringt herausgedrehte Spuren von selbst zurück.
Mit Version 0.46 beginnt die gemerkte Wahl einmal neu (Tempo und Swing stehen nicht mehr zur Wahl – ALT + Regler 1/2 stellt sie überall).

**Musterlänge** = wie viele Schritte das Muster hat, bevor es von vorn beginnt (16, 32, 48 oder 64 = ein bis vier Takte).
**Länge <Spur>** = diese eine Spur beginnt schon früher wieder von vorn (z. B. nach 12 Schritten), während der Rest weiterläuft –
so verschiebt sie sich gegen die anderen und das Muster klingt länger nicht gleich. „wie Muster“ = aus.

## Mehrere Lagen und Mitspielen

- **Mehrere Lagen je Instrument:** Violine, Flügel, Harfe, Horn und rund 300 weitere Klänge gibt es in mehreren Tonhöhen
  aufgenommen. Die Maschine spielt je Ton die Aufnahme, die am nächsten liegt, statt eine einzige weit zu dehnen – das klingt
  natürlicher. Von selbst an; abschalten: Einstellungen → „Instrumente in mehreren Lagen“.
- **Mitspielen (Handpan, Tastatur per MIDI):** Einstellungen → „Mitspielen“. „Gehört“ zeigt die zuletzt gespielten Töne,
  „Tonart daraus“ die erkannte Tonart (tiefster wiederholter Ton = Grundton, engste passende Tonleiter) – antippen stellt den
  Track darauf um. „Tonart folgt der Handpan“ (aus / vorschlagen / automatisch, seit 1.31 – siehe unten) macht das von selbst. Ob die gespielten Noten einen
  Klang der Maschine auslösen, schaltet die Zeile „Gespielte Noten (Handpan, Keytar …) lösen einen Klang der Maschine aus“
  (Standard: aus – nur mithören). Das Tempo kommt wie immer per Tipp auf TEMPO.
- **Tekk hört zu (seit 1.48):** Die Maschine dünnt die Melodie aus, solange du spielst, und antwortet in deinen Pausen
  (Platz machen leicht/mittel/ganz · Antwort Hook/Echo/Frage–Antwort · Pause ab ½/1/2 Takte · Dynamik folgen). Ab Werk aus;
  MENU → „Mitspielen: Tekk hört zu“ oder MIXER halten + REC – siehe „Neu in Version 1.48“.

## Sparsame Updates

Ein Update lädt nur noch, was sich geändert hat: Die Maschine holt die Dateiliste von GitHub, vergleicht sie mit dem
installierten Stand (Prüfsumme je Datei) und lädt nur die geänderten Dateien – die Klänge bleiben, wie sie sind. Meist sind das
ein paar Dutzend Kilobyte statt 110 MB. Unveränderte Dateien werden auf der Karte nicht einmal neu geschrieben. Gibt GitHub die
Liste nicht her oder passt etwas nicht, kommt von selbst wie früher das ganze Paket.

## Den ganzen Wurf bewerten

Im Muster-Fenster sitzen unter dem Würfel zwei kleine Knöpfe: **+ passt** und **– nein** (Tasten: ZS3 halten + Regler 1
bzw. Regler 2 drücken). Das bewertet die Mischung als Ganzes:

- **passt:** jeder Klang dieses Wurfs und die Verbindung Stil + Würfel-Art bekommen einen Pluspunkt – beides kommt öfter.
- **nein (passt nicht):** je ein Minuspunkt, und es wird sofort neu gewürfelt. Kein Klang wird dadurch verbannt – vielleicht passte
  nur die Mischung nicht. Erst viele Bewertungen verschieben die Chancen deutlich (bis ¼ bzw. bis 3-fach).

Einzelne Klänge bewertest du weiter im Klang-Fenster („+ gut“ / „– raus“): das ist die harte Aussage über genau einen Klang.

## Zwei Aufbauten

Der Würfel baut jetzt zwei verschiedene Aufbau-Muster: **Aufbau** (C2) und **Aufbau 2** (D1). Der zweite setzt den ersten fort –
der Wirbel läuft durch und wird immer dichter, die Hats gehen in Sechzehntel, die Linie liegt höher, der Filter zieht von dort
weiter auf, wo der erste aufgehört hat, und ganz am Ende steht ein Atemzug Stille vor dem Einschlag. In der Kette steht nie
zweimal derselbe Aufbau hintereinander: meist beide nacheinander, manchmal nur einer von beiden. D2–D4 bleiben frei.

## Ketten und Tonarten beim Würfeln

- **Jede Kette ist anders:** Der Würfel baut die Lied-Kette jedes Mal neu – nach denselben Regeln (ruhiger Anfang, voller werden,
  einmal durchatmen, Aufbau, Gipfel, Auslaufen), aber mit anderer Reihenfolge, anderen Wiederholungen, manchmal mit zweiter Welle.
  Kein Muster steht zweimal hintereinander.
- **Die Tonart wandert – in Sprüngen, die passen:** Beim Neuwürfeln wechselt die Tonart nur in eine verwandte: Quinte oder Quarte,
  eine Tonart mit denselben Tönen (D Moll → F Dur → A Phrygisch → G Dorisch), dieselbe mit anderer Färbung – oder sie bleibt.
  Der neue Grundton liegt immer in der alten Tonleiter. Abschalten: Einstellungen → „Tonart beim Würfeln: bleibt“. Sie bleibt
  auch von selbst, wenn Bass, Melodie oder Akkord festgehalten sind oder „Tonart folgt von selbst“ (Handpan) an ist.

## Hi-Tech und Psycore

Seit 0.24 sind das zwei getrennte Stile:

- **Hi-Tech** (178–198 BPM): hell, zappelig, verspielt. Kurze, klickende Kicks, ein quietschender Lead, der stottert und in
  Oktaven springt, dazu Laser, Zwitschern, Morse-Blips und Gummi-Töne auf der Effekt-Spur.
- **Psycore** (205–235 BPM): finster, schnell und melodisch. Gerade Kick ohne Vorschlag, darüber ein singender, angezerrter
  Lead mit rasenden Läufen: ein kleines Motiv wandert Schlag für Schlag die Tonleiter hinab oder hinauf. Jeder Track hat drei
  verschiedene Melodien (Voll, Voll 2, Voll 3 – im Gipfel eine Oktave höher) und eine weite, langsame für den Break.
  Intro, Haupt, Haupt 2, Nackt und Outro bleiben ohne Melodie: das sind die leeren, düsteren Schichten mit Grollen, Schreien
  und dunklen Flächen. Tonarten: Harmonisch, Phrygisch, Hijaz, Moll.

Dafür kamen 67 neue, selbst berechnete Klänge dazu (frei, CC0): 8 Hi-Tech-Kicks, 4 weitere Psycore-Kicks, Hats, Snares und
46 Effekte. Jede Psy-Stufe (Psytrance, Dark Psy, Hi-Tech, Psycore) würfelt ihre Effekte jetzt nur noch aus den Familien, die zu
ihr passen.

## Synthwave und Darkwave

Zwei Stile im Klang der Achtziger, beide mit eigener, berechneter Trommel-Maschine (runde Kicks, Snares mit Gate-Hall,
metallische Hats, Toms):

- **Synthwave** (84–116 BPM): Achtel-Bass mit Oktav-Hüpfern oder Galopp, Arpeggio in Sechzehnteln, warme breite Fläche,
  Tom-Lauf ins nächste Muster. Tonarten: Moll, Dorisch, Dur.
- **Darkwave** (104–128 BPM): sturer, hohler Achtel-Bass mit Chor-Schimmer, eine klagende Melodie aus wenigen langen Tönen
  mit viel Echo, dunkle Fläche, dunklere Gate-Snares. Tonarten: Moll, Phrygisch, Harmonisch.

Die Würfel-Arten (Instrumente, Orchester, Verträumt …) gelten auch hier.


## Tasten-Echo

Drückst du eine Taste, erscheint oben in der Leiste für eine gute Sekunde ein kleines Feld in der Farbe der Taste: es nennt,
was dieser Druck hier gerade auslöst („Fill (halten)“, „Drums weg“, „würfeln“ …). Tasten, die im Augenblick nichts tun, zeigen
nichts. Drehst oder drückst du einen Drehregler, glüht der Rand seines Feldes rechts kurz auf.
Abschalten: Einstellungen → „Tasten-Echo“.

## Zurück zum letzten Wurf

**ZS3 + ALT** holt den Track zurück, der vor dem letzten Würfeln lief – bei laufender Musik mit Übergang. Nochmal drücken
wechselt wieder zum neuen Wurf: so lassen sich zwei Würfe gegeneinander hören.
Eine vorgemerkte Variation blinkt im Live-Fenster jetzt als ganzes Feld, bis der Takt wechselt.

## Variationen: jede Stil-Familie nutzt die dreizehn Plätze anders

| Familie | Besonderheiten |
|---|---|
| Tekk, Hardtekk, Techno, Acid, Psy-Bounce | Haupt (ohne Melodie) · Voll · Break · zwei Aufbauten mit Trommelwirbel · Gipfel · Nackt (Kick, Hat, Bass) |
| Psytrance, Dark Psy, Hi-Tech, Psycore | Intro = Raum und Geräusch, der Bass kommt erst mit der Kick · „Kick & Bass“ = das rollende Herz · im Break steht die Melodie allein über der Fläche |
| Downtempo, Dub, Dub-Techno, Ambient-Techno | kein Trommelwirbel: statt „Aufbau“ eine **Schwebe** ohne Kick, die sich füllt · **Riddim** = Kick, Snare, Bass · Break = Bass und Akkorde im Echo · „Alle“ statt Gipfel |
| Hip-Hop | **Strophe** (Trommeln, Bass, Akkorde – Platz für die Stimme) · **Hook** (mit Melodie) · **Pause** (ohne Trommeln) · **Stopp** (alles bricht weg bis auf die Hat, zurück auf der Eins) · **Beat** (Kick, Snare, Hat, Bass) · kein Trommelwirbel, keine Filterfahrt |
| Synthwave, Darkwave | **Strophe** (Bass, Trommeln, Fläche – ohne Melodie) und **Refrain** (mit Arpeggio bzw. Klage) · Intro = Fläche und Arpeggio · Break = Fläche, Melodie, Toms |

Die Namen stehen unter den Variations-Knöpfen. Die Kette folgt derselben Dramaturgie.

**Mehr Abwechslung:** Kick, Snare, Hats, Percussion, Bass, Melodie, Akkord-Rhythmus und Akkordfolge haben jetzt je Stil
mehrere Formen (z. B. Roll-Bass als KBBB, Galopp, Treiber, mit Luft oder mit Wendung am Taktende; Hats als Off-Beat, Kette,
Trab, Achtel). Jeder Track nimmt für seine Melodie einen anderen Ausschnitt der Tonleiter. Der Stil bleibt erkennbar, weil
die tragenden Dinge stehen bleiben: Kick-Raster, Tempo-Bereich, Tonleitern, Klang-Auswahl.

**Psycore** ist seit 0.27 ruhiger: unten rast der Beat (200–228 BPM), darüber trägt eine weite Melodie aus langen, gebundenen
Tönen (Frage, Antwort, eine bewegtere Fassung). Hats nur auf dem Off-Beat, wenig Percussion, zwei Effekt-Schläge statt
sieben. Nur der Gipfel ist dicht (ein rasender Lauf).

## Halte-Tasten F1–F4 frei belegen

Einstellungen → **Halte-Tasten F1–F4 belegen**: drei Sätze – in allen Fenstern, im Muster-Fenster, mit ALT gehalten.
Zur Wahl: Fill, Aufbau, Stotter, Break, Drums weg, Melodie weg, Echo-Wurf, **Hall-Wurf** (alles außer Kick und Bass taucht
in einen großen Hall), Springen, **Tauchen** (Filter zu, solange gehalten) – oder nichts.
Ab Werk: F1–F4 = Fill · Aufbau · Stotter · Break; im Muster-Fenster Drums weg · Melodie weg · Stotter · Break;
mit ALT: Echo-Wurf · Hall-Wurf · Springen · Tauchen.
Loslassen wirkt immer – auch wenn du inzwischen das Fenster gewechselt oder das Menü geöffnet hast (der Aufbau blieb früher
hängen). **STOP** lässt alles los, was gehalten wird. Im Mischer hebt **Alle laut** jedes Stumm und Solo auf.

## Klang-Pack: eigene gekaufte Klänge

Gekaufte Soundpacks dürfen nicht weitergegeben werden – sie stehen deshalb nie im öffentlichen Repo der Tekk-Maschine.
Dort liegt nur ein **Rezept**: aus welcher Datei welche Stelle gebraucht wird, eine Prüfzahl und die Messwerte – kein Ton.

**Die Packs bleiben auf deinem Rechner (ab 0.38, ZynSimple ab 6.57).** Am Rechner die Zentrale öffnen
(`http://<Adresse des Zynthian>:8091`) → System & Updates → **Klang-Pack der Tekk-Maschine**:

- **Pack-Ordner wählen und Klänge holen** – den Ordner wählen, in dem die Packs liegen. Die Seite liest daraus nur die
  Stellen, die das Rezept nennt (rund 115 MB statt 1,4 GB), und schickt sie im eigenen WLAN an den Zynthian. Der prüft
  jedes Stück (stimmt die Prüfzahl nicht, ist es eine andere Fassung der Datei – dann lieber kein Klang als ein falscher),
  schneidet zu und legt 611 Klänge nach `samples/pack` im Daten-Ordner. Die laufende Tekk-Maschine merkt das von selbst.
  Kommt mit einem Update Neues ins Rezept: Ordner einfach nochmal wählen, geschickt wird nur das Fehlende.
- **Pack neu vermessen** – für ein neues Pack oder nach neuen Regeln: Die Seite schickt die Dateien, für die es Regeln gibt,
  nacheinander ganz zum Zynthian. Der sucht die Einsätze, schneidet die Klänge, misst sie und löscht jede Datei sofort
  wieder. Sein Ergebnis (Dateinamen, Schnittstellen, Messwerte, die Namen der Dateien ohne Regel – kein Ton) steht danach in
  `samples/pack_rezept_eigen.json` und als Kopie im Diagnose-Ordner; ist das Hochladen der Diagnose eingerichtet, kommt
  es so bei Claude an, der daran die Regeln verbessern kann, ohne die Packs je zu haben.

Der alte Weg über ein privates GitHub-Repository (Repository und Schlüssel) steht in der Zentrale weiter unten und geht noch,
wird aber nicht mehr gebraucht: Repository und Schlüssel können gelöscht werden, die Klänge auf dem Gerät bleiben.
Dark Psy und Psycore nehmen ihre Effekt-Spur, Percussion und Flächen überwiegend aus dem Pack.
Stand: Einstellungen → Gerät → „Klang-Pack“.


## Bewertungen mitsenden

Jede Bewertung (Klang gut / raus, ganzer Wurf passt / passt nicht) steht mit allem Drumherum in einem Tagebuch
(`geschmack_tagebuch.jsonl` im Daten-Ordner): Stil, Würfel-Art, Tempo, Tonart, die acht Klänge, bei einzelnen Klängen auch
deren Einstellungen. Zehn Minuten nach der letzten Bewertung geht der Stand samt den neuen Einträgen als schlanker Bericht
in dein privates Diagnose-Repository (derselbe Weg wie die Fehlerberichte) – daran lässt sich ablesen, welche Mischungen
dir gefallen, und der Würfel je Stil danach ausrichten.
Abschalten oder sofort senden: Einstellungen → Gerät → „Bewertungen mitsenden“.
`geschmack.json` und das Tagebuch liegen im Daten-Ordner und bleiben bei jedem Update erhalten; neue Klänge kommen
unbewertet in den Pool.

## Update-Bild

Während eines Updates zeigt die Tekk-Maschine ein eigenes Bild: eine herausgeputzte Gans (Zylinder mit Feder, Sonnenbrille,
Goldkette, rosa Plateau-Sohlen) tanzt zwischen zwei Lautsprecher-Türmen, darunter der Fortschritt mit Balken, Prozent und
Klartext. Läuft Musik, tanzt sie im Takt – die Musik spielt beim Laden weiter. Das Bild erscheint auch, wenn das Update von
der Zentrale aus gestartet wurde. Antippen oder BACK blendet es aus; das Update läuft weiter.

## Spielen: ein Fenster statt Muster und Live (ab 0.34)

Es gibt nur noch vier Fenster: **Raster · Klang · Mischer · Spielen**. „Spielen“ (Taste ZS3) hat drei Seiten
(ab 1.66: Spielen → Lied → Radio); ZS3 nochmal antippen blättert weiter, unten zeigen kleine Striche, wo man ist.

**Seite 1 – Spielen**
- Links die 16 Variationen (antippen = wechselt im Takt, vorgemerkte blinkt).
- Rechts das **Filter-Feld** zum Anfassen: quer = Filter (links dumpf, Mitte offen, rechts dünn), hoch = Resonanz.
  **Zweimal kurz antippen = zurück auf offen.** Regler 2 drücken tut dasselbe.
- Darunter klein: was gerade auf **F1–F4** und auf **ALT + F1–F4** liegt. Ein Feld leuchtet, solange der Effekt gehalten
  wird; man kann es auch mit dem Finger halten. Die großen Effekt-Flächen gibt es nicht mehr – dafür sind die Tasten da.
- Unten: Würfeln (lang drücken = Übergang wählen) · Stil · Würfel-Art · passt / nein, darunter „letzter Wurf“, Übergang,
  Variation davon, „Kette läuft / Kette hält“ (seit 1.37; ganz aus: Lied-Seite) und „Lied ▸“.

**Seite 2 – Lied**
- Oben die Kette: Muster antippen = anhängen, darunter das Lied mit Wiederholungen und die Knöpfe zum Schieben und Löschen.
- Darunter eng beieinander **Grundton · Leiter · Akkorde** und die Akkord-Knöpfe.
- Unten die Werkzeuge für das gewählte Muster (kopieren, Variation davon, leeren, Rückgängig) und **Mehr ▸**.

**Mehr** – alles Übrige auf einem Blatt: Stumm-Szenen · Übergang beim Würfeln, Auto-Fill, Bewegungen, Takt, Set-Liste,
Halte-Tasten belegen, Mitschnitt · Delay-Echos, Zerre, Delay- und Hall-Pegel, Stotter-Länge, Delay-Zeit und der Weg zum
**Effekt-Pult**. BACK geht jeweils eine Stufe zurück (Effekt-Pult → Mehr → Lied).

**ALT antippen** springt von überall zur Seite „Spielen“; dort nochmal = Effekt-Pult und zurück. ALT halten bleibt die
Ebene der Schnellgriffe. Im Spielen-Fenster gilt für F1–F4 der Satz „Im Spielen-Fenster“ (ab Werk Drums weg · Melodie weg ·
Stotter · Break), in Raster, Klang und Mischer der andere Satz (Fill · Aufbau · Stotter · Break).
Wo in älteren Abschnitten „Muster-Fenster“ oder „Live-Fenster“ steht, ist heute das Spielen-Fenster gemeint.


## Der Beat bleibt in der Hand – auch im Klang-Regal und in Listen (ab 0.35)

Während das Klang-Regal, das Menü oder eine andere Liste offen ist, gehen jetzt:
- **F1–F4** halten ihre Effekte wie im Fenster dahinter (im Klang-Fenster also Fill · Aufbau · Stotter · Break).
- **ALT halten + F1–F4** = der zweite Satz (Echo-Wurf · Hall-Wurf · Springen · Tauchen), **ALT + ← / →** = voriges / nächstes Muster.
- **ZS3 halten + Nummern-Taste** = Muster wechseln · **MIXER halten + Nummern-Taste** = Spur stumm · **TEMPO halten + Nummern-Taste** = Stumm-Szene.
- **STOP** = alles still, **PLAY** = Start/Stop.

Ohne gehaltene Ebenen-Taste bewegen die Pfeile, SEL und BACK weiter die Liste. Eine Ebenen-Taste nur anzutippen tut in
einer Liste nichts – das Fenster wechselt also nicht versehentlich. Die Tasten leuchten passend dazu.

## Morphen, mehr Halte-Effekte, federndes Filter-Feld (ab 0.36)

**Übergänge, die ineinander laufen.** Zwei neue weiche Übergänge, die jetzt am häufigsten gewählt werden:
- **Morphen** – jede Spur wechselt für sich, zu ihrem eigenen Zeitpunkt. Dazwischen spielen alte und neue Spuren miteinander:
  die neuen Becken über der alten Kick, die neue Melodie über dem alten Bass. Reihenfolge, Abstand (ein bis drei Takte) und die
  Art, wie eine Spur geht und kommt, werden jedes Mal neu gewürfelt: einfache Blende · der Filter der Spur fährt zu und die neue
  öffnet sich wieder · die alte Spur verabschiedet sich mit Echo- und Hall-Fahne. Die Kick wechselt auf einer Eins.
- **Staffel** – dasselbe geordnet: von oben nach unten (Becken → Melodien → Bass → Kick) oder umgekehrt.
- Wechselt die Tonart, tauschen Bass, Melodie und Fläche im selben Moment – sonst lägen zwei Tonarten übereinander.
- Die früheren Übergänge (fließend, von unten, Echo-Brücke, Nebel) gibt es weiter; die Brücken kommen vor allem dann, wenn die
  Tempi sehr weit auseinander liegen. Fest wählen: Würfeln lang drücken oder Lied → Mehr → „Übergang beim Würfeln“.

**Neue Halte-Effekte** (belegen: Lied → Mehr → Halte-Tasten F1–F4):
Nur Kick und Bass · Becken weg · Bass weg · Kick weg · **Wirbel** (Stotter, der beim Halten immer schneller wird: 1/4 → 1/8 →
1/16 → 1/32) · **Steigen** (wird über zwei Takte dünn und scharf – loslassen = Einschlag) · Oktave hoch · Zerre ·
**Strudel** (Psy-Effekt voll auf) · **Bandbremse** (das Tempo läuft aus, loslassen = sofort wieder da; nicht bei Takt von außen).
Alle stellen beim Loslassen den alten Stand wieder her, STOP lässt alle los.

**Filter-Feld.** Ab Werk **federt** es jetzt: loslassen = Filter und Resonanz sofort wieder offen. Der kleine Knopf unten im
Feld schaltet um auf „bleibt stehen“ – dann gilt wie bisher: zweimal kurz antippen = zurück auf offen.

## Übergänge nach Maß: elf weiche Arten, ausgesucht nach dem Track, der kommt (ab 0.39)

Beim Würfeln sucht die Maschine den Übergang jetzt nach dem **folgenden Track** aus, und derselbe kommt nie zweimal
hintereinander. Jede Art würfelt außerdem ihre Einzelheiten (Reihenfolge der Spuren, Längen, wie eine Spur geht und kommt)
jedes Mal neu. Lieber ein paar Takte länger als ein harter Schnitt – die meisten dauern 6 bis 14 Takte.

| Art | Was passiert | Kommt vor allem bei |
|---|---|---|
| **Aufbau und Einschlag** | Melodien verhallen, die Summe wird dünn und scharf, ein Wirbel schwillt an, die Kick setzt aus – auf der Eins steht der neue Track mit allem da | Tekk, Hardtekk, Psytrance, Dark Psy, Hi-Tech, Psycore; aus der Ruhe ins Zupackende |
| **Bass-Tausch** | erst die neuen Becken über dem alten Track, dann wird es dünn, auf der Eins sitzen neue Kick und neuer Bass; Melodie und Fläche folgen | dieselben, wenn das Tempo nah beieinander liegt |
| **Filter-Tunnel** | alles taucht ab ins Dumpfe, dort wechselt Spur um Spur, die Kick bleibt als Puls; dann öffnet sich der Filter über 2–4 Takte | Techno, Acid, Synthwave |
| **Abbau und Neuaufbau** | die Trommeln gehen nacheinander, Bass und Fläche stehen allein im Hall (darunter gleitet das Tempo), dann wächst der neue Track: Fläche, Bass, Kick, Becken, Melodie | Ambient-Techno, Downtempo, Dub, die Wellen; weite Tempo-Wege |
| **Echo-Kaskade** | lange Echos; von oben nach unten wirft sich eine Spur nach der anderen ins Echo und kommt als neue trocken zurück | Dub, Dub-Techno, alles Schwebende |
| **Morphen** · **Staffel** | jede Spur wechselt für sich, gewürfelt oder geordnet (seit 0.36) | überall |
| fließend · von unten · Echo-Brücke · Nebel | die früheren Arten; die Brücken ohne Rhythmus nur noch, wenn die Tempi sehr weit auseinander liegen | selten |

Fest wählen (zum Ausprobieren): Würfeln lang drücken oder Lied → Mehr → „Übergang beim Würfeln“.

## Übergänge, die von der Melodie ausgehen (ab 0.40)

Fünf weitere Arten – jetzt sind es sechzehn weiche. Welche kommt, hängt auch davon ab, wie viel Melodie im alten und im neuen
Track steckt: Hat der neue eine ausgeprägte Melodie, geht sie gern voraus; hatte der alte eine, darf sie nachklingen.

| Art | Was passiert |
|---|---|
| **Vorbote** | Die neue Melodie taucht zuerst auf – leise, fast nur als Echo, noch in der Tonart des alten Tracks. Takt für Takt wird sie klarer. Dann kommen auf einer Eins neuer Bass und neue Kick, die Tonart rückt – und die Melodie ist zu Hause. |
| **Übergabe** | Der neue Track schiebt sich von unten darunter (Becken, Bass, Kick). Die alte Melodie singt noch zwei, drei Takte über dem neuen Fundament, bekommt immer mehr Echo und gibt dann an die neue ab. |
| **Frage und Antwort** | Die neue zweite Stimme kommt dazu; alte Melodie und neue Stimme wechseln sich taktweise ab. Nach vier bis sechs Takten wird aus dem Gespräch der neue Track. |
| **Zerfallen und Zusammensetzen** | Nichts wird ausgeblendet: die alten Muster verlieren Takt für Takt Töne, bis nur ihr Gerüst bleibt; an ihrer Stelle setzen sich die neuen Ton um Ton zusammen. Der Rhythmus läuft durch. |
| **Wirbel** | Kurz und heftig: der letzte Takt zerhackt sich immer schneller (1/4 → 1/8 → 1/16 → 1/32), dann steht der neue Track da. Für Hi-Tech, Psycore, Hardtekk, Tekk. |

Dazu: Beim **Morphen** wechseln manche Spuren jetzt mitten im Takt (auf der „Drei“), und auch bei neuer Tonart dürfen Bass,
Melodie und Fläche einzeln gehen – die Tonart rückt dann mit dem ersten von ihnen. Beim **Aufbau** schweigt manchmal das
letzte Viertel vor der Eins ganz (Atempause), bevor der neue Track einschlägt.
Fehlt für eine Art die nötige Stimme (kein Ton in der Melodie-Spur der laufenden Variation), wird stattdessen gemorpht.

## Mehr Leben in Bass und Stabs, Übergänge Ton um Ton (ab 0.41)

- **Bass:** Bisher spielte der Bass in fast allen Variationen dieselbe Linie (im Schnitt 2 verschiedene je Track). Jetzt gibt es
  je Track rund fünf: im Intro mit Luft (nur die tragenden Töne), in „Haupt 2“ mit Oktav-Sprüngen im zweiten Takt, in „Voll 2“
  und im Gipfel mit einer Wendung am Taktende. Er bleibt dabei auf Grundton und Oktave – die Akkordfolge führt ihn weiter.
- **Stabs:** in „Voll 2“ als Antwort (der zweite Takt setzt eine Achtel später ein), in Intro und Outro gelichtet. Liegende
  Flächen bleiben, wie sie sind.
- **Übergänge:** Beim Morphen kann eine Spur jetzt auch Ton um Ton wechseln (das alte Muster lichtet sich, das neue füllt
  sich); beim Vorboten zeigt die neue Melodie oft erst nur ihre wichtigsten Töne.
- Schon gewürfelte und gespeicherte Tracks ändern sich nicht; neu Gewürfeltes klingt bei gleicher Saat in diesen Variationen anders.

Ab 0.42: Ein laufender Übergang bricht nicht mehr ab, wenn die Oberfläche für einen Augenblick einen falschen Zustand der
Ton-Maschine liest („steht“ statt „läuft“) – erst wenn sie eine Drittelsekunde lang wirklich steht, gilt das als Stop.

## Weite Tempo-Wege ohne Ausblenden (ab 0.43)

Liegen zwei Tracks im Tempo sehr weit auseinander (z. B. Techno 135 → Hardtekk 190), kann das Tempo nicht gleiten. Bisher
blieb dann nur „durch den Nebel“ oder die Echo-Brücke – alles blendet aus, der neue Track blendet ein. Jetzt springt das Tempo
auch in drei anderen Arten, jeweils an einer Stelle, an der man es nicht hört:
- **Aufbau und Einschlag:** das letzte Viertel vor der Eins schweigt alles – dann schlägt der neue Track in seinem Tempo ein.
- **Wirbel:** die Kick setzt ein Achtel vor der Eins aus, dann kommt der neue Track.
- **Abbau und Neuaufbau:** das Tempo wechselt, während nur noch Bass und Fläche im Hall stehen.

Aus- und Einblenden kommt damit auch bei weiten Wegen nur noch etwa bei jedem dritten Wechsel (vorher: immer).
Ob 135 → 190 „weit“ ist, entscheidet der kürzeste Weg: über das halbe oder doppelte Tempo gleitet die Maschine weiterhin.

## Bauarten: derselbe Stil, anders gebaut (ab 0.44)

Jeder Wurf zieht jetzt zusätzlich eine **Bauart**. Sie entscheidet, wie der Track gebaut ist: wer die Melodie trägt, wo Luft
bleibt, wie Trommeln und Bass gehen. Klänge, Tempo und Tonart bleiben die des Stils – nur der Bau ist ein anderer. So klingen
zwei Tracks desselben Stils nicht mehr wie Geschwister. Nach dem Würfeln steht die Bauart in der Meldung
(„Neuer Track: … · Bauart Hypnose · …“); bei der Grundform steht nichts.

| Bauart | Was sie macht |
|---|---|
| Grundform | so, wie der Stil es vorgibt |
| Riff | die Melodie-Linie trägt von Anfang an – schon im Hauptteil, die Akkorde halten sich zurück |
| Hymne | die Akkorde tragen schon im Hauptteil; die Melodie kommt erst in den vollen Teilen dazu |
| Hypnose | ein Takt, der sich dreht: Bass, Melodie und Akkorde wiederholen ihren ersten Takt |
| Frage und Antwort | erster Takt die Melodie, zweiter Takt die Akkorde – sie reden miteinander |
| Luftloch | am Ende jedes zweiten Takts halten alle den Atem an – nur die Kick läuft |
| Trommelfeuer | die Trommeln erzählen: dichte Percussion, die Melodie kommt nur in den vollen Teilen |
| Halbzeit | die Snare schlägt nur halb so oft, die Becken lassen Platz – schwer und weit |
| Erzähler | eine tragende Melodie aus langen Tönen statt der schnellen Linie |
| Lauf | die Melodie rast in Sechzehntel-Figuren die Tonleiter entlang |
| Arpeggio | gebrochene Akkorde statt einer Melodie |
| Weite | wenige, fallende Töne mit viel Platz für das Echo |
| Gesang | eine singende Melodie: Frage im ersten Takt, Antwort im zweiten |
| Anderer Bass | der Bass geht anders als im Stil üblich: rollend, hüpfend oder zwischen den Kicks |
| Bruch | in manchen Teilen bricht die Kick aus dem Vierer aus – ein gebrochener Beat |
| Langer Atem | der Hauptteil ist nackt (Kick, Bass, Becken); erst die vollen Teile bringen Farbe |
| Dreierfigur | die Melodie läuft in Dreier-Schritten gegen den Vierer der Kick – sie verschiebt sich von Schlag zu Schlag |
| Versetzt | die Akkorde sitzen zwischen den Schlägen – kurz, auf dem Offbeat, wie im Dub |
| Keim | die Melodie wächst: erst ein paar Töne im Hauptteil, dann mehr, erst im vollen Teil ist sie ganz da |
| Peitsche | in den vollen Teilen laufen die Becken in Sechzehnteln durch – mit Betonung zwischen den Schlägen |
| Oktavantwort | der zweite Takt antwortet dem ersten eine Oktave höher (oder, wenn sie schon hoch liegt, von unten) |

Welche Bauarten ein Stil ziehen kann (die Grundform kommt etwa bei jedem fünften Wurf):

- **Tekk · Hardtekk · Psy-Bounce:** Riff, Frage und Antwort, Anderer Bass, Hymne, Luftloch, Keim, Hypnose, Trommelfeuer, Langer Atem, Dreierfigur, Versetzt, Peitsche, Erzähler, Bruch, Halbzeit
- **Techno · Acid:** Hypnose, Riff, Frage und Antwort, Anderer Bass, Dreierfigur, Hymne, Langer Atem, Keim, Luftloch, Trommelfeuer, Versetzt, Bruch, Peitsche, Erzähler, Arpeggio
- **Psytrance · Dark Psy · Hi-Tech:** Erzähler, Lauf, Frage und Antwort, Luftloch, Dreierfigur, Riff, Hypnose, Trommelfeuer, Langer Atem, Peitsche, Oktavantwort, Arpeggio
- **Psycore:** Lauf, Frage und Antwort, Luftloch, Trommelfeuer, Peitsche, Hypnose, Langer Atem, Dreierfigur, Oktavantwort, Arpeggio
- **Ambient-Techno · Downtempo · Dub · Dub-Techno:** Arpeggio, Frage und Antwort, Weite, Versetzt, Halbzeit, Hypnose, Bruch, Keim, Oktavantwort, Luftloch, Hymne, Langer Atem
- **Hip-Hop:** Hypnose, Frage und Antwort, Langer Atem, Luftloch, Keim, Halbzeit, Versetzt, Oktavantwort
- **Synthwave · Darkwave:** Gesang, Erzähler, Frage und Antwort, Halbzeit, Hypnose, Oktavantwort, Luftloch, Versetzt, Bruch, Langer Atem, Anderer Bass, Dreierfigur, Weite

**Gemischt:** etwa jeder vierte Wurf zieht zwei Bauarten, die sich nicht in die Quere kommen – je eine aus verschiedenen Gruppen
(woraus die Melodie besteht · wer trägt · wie die Melodie geformt ist · Bass · Akkorde · Trommeln), z. B. „Erzähler + Halbzeit“
oder „Hypnose + Peitsche“. Zusammen mit den einzelnen Bauarten sind das je Stil-Familie rund 45 bis 100 verschiedene Bauweisen.

Die Bauart hat ihren eigenen Würfel. Gespeicherte Tracks ändern sich nicht; neu Gewürfeltes fällt bei gleicher Saat anders aus
als vor 0.44. Die Übergänge kennen die Bauarten nicht eigens – sie richten sich wie bisher nach dem, was im Ziel-Muster spielt.


## Auftritts-Modus und Dauertest (ab 0.45)

Die Tekk-Maschine hält sich jetzt an dieselben zwei Schalter wie die anderen Programme des Zynthian.

**Auftritts-Modus** (eingeschaltet im Mischpult: ⇄ Apps → Auftritts-Modus). Solange er an ist:
- sucht die Tekk-Maschine nicht nach Updates und installiert keine – auch ein schon gefundenes nicht;
- geht nichts von selbst ins Netz: Fehlerberichte und Bewertungen sammeln sich und gehen danach raus, das Klang-Pack wird
  nicht still nachgeholt;
- steht **ganz oben im Menü** (MENU oder BACK 3 s) der rote Eintrag **„Auftritts-Modus ist an – ausschalten“**.

**Dauertest** (gestartet im Mischpult: Einstellungen → System → Dauertest). Er drückt jetzt auch in der Tekk-Maschine wahllos
Tasten und dreht an den Reglern (braucht ZynSimple ab 6.62). Währenddessen sind gesperrt: das Menü, Speichern, Programm
wechseln, Ausschalten, Updates, Mitschnitt und das Bewerten von Würfen und Klängen. Track und Einstellungen sichert der
Dauertest vorher und spielt sie danach zurück. **BACK lange halten beendet ihn.**

## Liedformen: die Kette ist jedes Mal anders gebaut (ab 0.47)

Jeder Wurf zieht jetzt auch eine **Liedform** – sie bestimmt, in welcher Reihenfolge die Variationen in der Kette stehen.
Bisher war es immer derselbe Bogen (Intro, Haupt, Voll, Break, Aufbau, Gipfel, Outro) mit kleinen Abweichungen.

| Liedform | Wie sie geht |
|---|---|
| Bogen | ruhig anfangen, voller werden, einmal durchatmen, Aufbau, Gipfel, auslaufen |
| Kaltstart | kein Intro – es geht mit dem vollen Teil los |
| Langer Anlauf | es dauert, bis es voll wird – der Gipfel kommt spät |
| Zwei Gipfel | zwei Wellen: Aufbau und Gipfel kommen zweimal |
| Wellen | auf und ab: voll, nackt, voll, Break – erst dann der Aufbau |
| Reise | lang und stetig: beide Aufbauten hintereinander, danach bleibt es oben |
| Dauerdruck | kaum Pausen: fast nur volle Teile und zwei Gipfel |
| Tür ins Haus | fängt mit dem Gipfel an, holt dann erst Luft |
| Sitzung | ruhig und lang: der nackte Teil und der Break kommen früh |
| Schleife | kreist um den nackten Teil – wenig Auf und Ab |
| Strophe und Refrain | Strophe, Refrain, Strophe, Refrain, Brücke, Refrain |
| Brücke | die lange Brücke in der Mitte teilt das Lied |
| Ebbe und Flut | füllt sich, läuft leer, füllt sich wieder |

Welche Formen ein Stil ziehen kann:

- **Tekk · Hardtekk · Psy-Bounce:** Bogen, Zwei Gipfel, Kaltstart, Wellen, Langer Anlauf, Tür ins Haus
- **Techno · Acid:** Bogen, Langer Anlauf, Schleife, Wellen, Kaltstart, Zwei Gipfel
- **Psytrance · Dark Psy · Hi-Tech:** Reise, Bogen, Langer Anlauf, Zwei Gipfel, Wellen, Kaltstart
- **Psycore:** Dauerdruck, Bogen, Tür ins Haus, Zwei Gipfel, Kaltstart
- **Ambient-Techno · Downtempo · Dub · Dub-Techno:** Bogen, Sitzung, Ebbe und Flut, Langer Anlauf, Schleife
- **Hip-Hop:** Strophe und Refrain, Brücke, Bogen, Kaltstart, Schleife, Sitzung
- **Synthwave · Darkwave:** Strophe und Refrain, Brücke, Bogen, Zwei Gipfel, Ebbe und Flut, Kaltstart

Die Würfel-Art lenkt mit: **Minimal** und **Verträumt** ziehen meist die ruhigen Formen (Langer Anlauf, Sitzung, Schleife,
Ebbe und Flut, Wellen), **Wild** die drängenden (Dauerdruck, Tür ins Haus, Zwei Gipfel, Kaltstart). Innerhalb einer Form wechseln
Wiederholungen, die Wahl der Haupt- und Voll-Variationen und einzelne Abschnitte. Ist „Lied“ eingeschaltet, steht die Form nach
dem Würfeln in der Meldung. Die Kette lässt sich wie immer im Lied-Fenster umbauen.

**Klang-Fenster (ab 0.47):** die Spur-Reiter oben blitzen auf, wenn auf der Spur gerade ein Ton spielt – so findet man die
Spur, die man korrigieren will, mit dem Auge. Die Namen sind etwas größer.

## Übergänge ohne harte Schnitte (ab 0.48)

Alle sechzehn weichen Übergänge wurden am Klang nachgemessen: wie stark ändert sich der Klang von einer Sekunde zur nächsten –
über das hinaus, was die Tracks von sich aus tun? Vorbote, Übergabe, Frage und Antwort, Ton um Ton, Morphen, Staffel, Kaskade
und Fluss bleiben unter 2 dB. Aufbau, Bass-Tausch, Abbau, Echo-Brücke und Nebel haben einen hörbaren Schnitt (7 bis 25 dB).

- **Die Arten mit Schnitt sind jetzt die Ausnahme** (bei nahem Tempo etwa jeder sechste Wechsel; vorher standen sie bei den zupackenden Stilen ganz oben) – außer das Tempo liegt
  so weit weg, dass es nur dort wechseln kann. Unter „Übergang beim Würfeln“ lässt sich weiterhin jede Art fest einstellen.
- **Aufbau und Wirbel** sind weicher: die Summe wird weniger dünn, die Atempause vor dem Einschlag kommt fast nur noch, wenn das
  Tempo springt, und nach dem Einschlag wachsen Becken und Melodie nach, statt mit allem auf einmal dazustehen.
- **Zerre, Hall, Echo-Pegel, Psy-Effekt und Lautstärke** des neuen Tracks springen nicht mehr auf einen Schlag um: sie gleiten
  über zwei Takte um den Wechsel herum.
- **Tonart beim Würfeln:** sie bleibt jetzt öfter (etwa 4 von 10 Würfen). Wechselt sie, dann meist in eine Tonart mit genau
  denselben Tönen (z. B. D Moll → F Dur → A Phrygisch) – dort reibt beim Übergang kein einziger Ton. Tonarten, in denen ein Ton
  anders ist (Quinte, Quarte), kommen seltener. Wer gar keinen Wechsel will: Menü → „Tonart beim Würfeln: bleibt, wie sie ist“.

## Bewertungen mit Bauart und Liedform (ab 0.49)

Jede Bewertung im Tagebuch (das als Bericht ins Diagnose-Repository geht) enthält jetzt auch die **Bauart** und die **Liedform**
des Wurfs. So lässt sich später ablesen, welche Bauweisen je Stil gefallen. Die Handy-App schreibt dasselbe Tagebuch und kann es
ebenfalls hochladen (dort im Menü unter „Bewertungen hochladen“).
**Abbau-Übergang:** spielt im alten Muster kaum Bass, Melodie oder Fläche (z. B. aus Intro oder Break), halten Kick und Hat den
Puls bis zum Tausch – vorher konnte dort ein Loch entstehen.

## Kein Kratzen bei hoch gespielten Klängen (ab 0.50)

Alle 1146 mitgelieferten Klänge und die Klang-Maschine wurden nachgemessen. Gefunden:

- **Hoch gestimmte Klänge kratzten:** spielt eine Spur einen Klang ab rund +6 Halbtönen über seiner Aufnahme (vor allem Saxofon,
  Mundharmonika, Gitarre, Harfe, Flügel als Melodie), falteten sich seine Höhen ins Hörbare zurück – ein leises, metallisches
  Kratzen. Jetzt liest die Ton-Maschine solche Töne aus einer vorher sauber gefilterten Fassung (halbe bzw. viertel Abtastrate).
  Gemessen: das Zurückgefaltete liegt bei +12 Halbtönen 18 dB leiser als vorher.
- **Der Limiter** auf der Summe greift bei Dub, Downtempo und Ambient-Techno mit viel Sub-Bass um bis zu 4,5 dB – messbar verzerrt
  er dabei nicht; er bleibt, wie er ist.
- **86 Aufnahmen** haben schon in der Original-Datei abgeschnittene Spitzen (am stärksten: Reese 1–3, Bass Hard, Tom Lo Hard,
  Heavy Kick, Snare Hard). Das ist Teil ihres Klangs; wer sie nicht mag: im Klang-Regal 👎 – dann kommen sie nie wieder.

## Tonhöhen aller Klänge nachgemessen (ab 0.51)

Manche Melodien klangen schief, weil die gemessene Tonhöhe ihres Klangs nicht stimmte – vor allem bei Glocken, Glockenspiel,
Kalimba, Röhrenglocken, Xylophon (ihre Teiltöne sind unharmonisch, die Messung griff eine Quarte oder Terz daneben). Jetzt messen
drei Verfahren unabhängig (Autokorrelation, YIN, Harmonik-Summe), es gilt die Tonklasse, auf die sich mindestens zwei einigen;
wo der Original-Dateiname die Note nennt (VCSL), entscheidet sie. Ergebnis über alle 1177 eingebauten Klänge:

- **44 Klänge** lagen in der falschen Tonklasse und sind korrigiert (u. a. Glockenspiel 1+2, Kalimba 1+4, Röhrenglocke 1–3,
  Xylophon 3, Querflöte 4, Klarinette B 4, Kontrabass Pizzicato 1, Cowbell, Tabla, Toms).
- **23 Melodie- und Effektklänge** haben keinen eindeutigen Ton (Bell, Beep, Glockenspiel Konzert, einige Sirenen und Psy-Effekte):
  sie werden nicht mehr als Melodie gestimmt.
- **Klang-Pack:** 14 Pack-Klänge korrigiert, 42 gelten als ohne klaren Ton. Die neuen Messwerte kommen mit dem Update; das Gerät
  schreibt sie beim nächsten Start neben die schon geladenen Pack-Klänge (kein neues Herunterladen nötig).

## Lied-Kette mit echten Phrasen (ab 0.52)

Die gewürfelte Kette lief bisher in rund 30 Takten durch – bei 170 BPM nach knapp einer Minute – und fing dann von vorn an: alle
paar Momente kam ein Aufbau und ein Break. Jetzt laufen die Abschnitte so lange wie in einem fertigen Track, in ganzen
Vier-Takt-Phrasen: Haupt- und Voll-Teile und der Gipfel 8–16 Takte (bei schnellen Stilen bis 32), Break, Nackt, Intro und
Outro 4–8, ein Aufbau 2 Takte. Höchstens ein Break und ein Aufbau je Kette (bei „Zwei Gipfel“ und „Dauerdruck“ manchmal zwei
Aufbauten). Eine Kette dauert so rund 3 Minuten (Dub gut 4). Im Lied-Fenster lässt sich jede Länge wie gewohnt ändern.

## Fertiger Klang: Kick-Sub, kräftigerer Bass, Platz in den Tiefen, Kleber (ab 0.53)

Vorher an allen 15 Stilen gemessen, dann gebaut, dann nachgemessen. Alles wird beim Würfeln je Stil eingestellt:

- **Kick-Sub:** unter die Kick legt die Maschine einen kurzen Sinus auf dem Grundton der Tonart (37–69 Hz), mit kleinem
  Tonhöhen-Fall beim Anschlag – so trägt die Kick auch auf kleinen Boxen. Am stärksten dort, wo die Kicks unten dünn waren
  (Psytrance, Psycore, Hi-Tech, Darkwave, Tekk); bei Techno, Synthwave und Dub-Techno kaum oder gar nicht (die sind schon tief).
  Global-Regler **„Kick-Sub“** (0 = aus).
- **Bass:** Synth-Bässe bekommen mehr Sub und etwas mehr Zerre; hinter der Zerre glättet ein sanfter Tiefpass das Kratzen oben.
  Sample-Bässe der ruhigen Stile bekommen eine Sub-Schicht eine Oktave tiefer (nie im Einklang – das gäbe ein Schweben).
  Bei Tekk, Techno und Synthwave macht der Bass der Kick am Anschlag kurz Platz.
- **Platz in den Tiefen:** Melodie, Fläche und Effekte bekommen einen Hochpass knapp unter ihrem tiefsten Ton (höchstens 180 Hz) –
  ihr Grummeln unten nimmt Kick und Bass nicht mehr die Luft. Ihre Töne selbst bleiben unberührt.
- **Kleber:** ein Bus-Kompressor auf der Summe. Seine Schwelle folgt dem mittleren Pegel des Stücks, er drückt, was darüber
  hinausschießt (2,5 : 1), und hebt den Rest wieder an; danach rundet ein weicher Begrenzer nur die obersten Spitzen.
  Gemessen: rund 1 dB dichter und lauter, kein Zusatz an Höhen (also kein Kratzen). Global-Regler **„Kleber“** (0 = aus).

Gespeicherte Tracks bekommen den Kleber ebenfalls (Standard 0,6), aber keinen Kick-Sub – den bringt erst ein neuer Wurf.

## Lied-Kette läuft beim Würfeln weiter (ab 0.55)

- **Mitten im Lied gewürfelt:** das neue Lied fängt nicht beim Intro an, sondern geht mit derselben Art Abschnitt weiter, an der
  Stelle, die im Lied ähnlich weit hinten liegt – ein voller Teil bleibt ein voller Teil (aus einem Break oder Aufbau geht es in einen vollen Teil), der Gipfel ein
  Gipfel. Gibt es die Variation, die gerade spielt, an so einer Stelle auch im neuen Lied, bleibt sie (der Übergang muss dann
  nicht einmal das Muster wechseln). Lief gerade das Outro, beginnt das neue Lied nach seinem Intro. Während des Übergangs
  ruht die Kette, danach läuft sie weiter. Vorher blieb sie nach einem Wurf stehen.
- **Stop und Play:** Play macht dort weiter, wo das Lied angehalten wurde (am Anfang dieses Abschnitts).
  **Zweimal STOP** (innerhalb von 1,5 Sekunden) setzt das Lied auf den Anfang.
- **Variation gewählt, dann Play** (ab 1.09): Play beginnt bei der gewählten Variation, die Kette läuft von ihrer Stelle aus
  weiter. Zweimal STOP vergisst die Wahl – dann beginnt das Lied wieder vorn.

## Darkwave neu gebaut, keine gehaltenen Töne mehr über Akkordwechsel (ab 0.56)

- **Gehaltene Töne über einen Akkordwechsel:** die Ton-Maschine setzt den Akkord beim Anschlag. Lange Töne von Melodie und
  Fläche klangen deshalb über den Wechsel hinaus im alten Akkord weiter und rieben am Bass. Am häufigsten bei Darkwave
  (rund 60 Stellen in 20 Würfen), seltener bei Psycore, Hardtekk, Synthwave, Dub, Downtempo, Ambient-Techno. Jetzt wird an
  jeder Akkordgrenze neu angeschlagen – in allen Stilen.
- **Darkwave-Melodie:** statt zufällig fallender Einzeltöne ein Motiv aus einem Takt, das im zweiten Takt wiederkehrt und anders
  endet; auf Schlag 1 und 3 immer ein Akkordton. Dazu ein kaltes Achtel-Arpeggio als zweite Stimme; der Gipfel bringt das
  Motiv eine Oktave höher.
- **Darkwave-Intros** beginnen wie die Platten des Genres: die Maschine läuft schon (Kick auf den Vierteln, Hat auf dem „und“,
  Bass) – oder die Kälte (Fläche und Achtel-Arpeggio) – oder der Bass pulst allein mit Fläche. Vorher standen im Intro nur
  zwei, drei verlorene Melodietöne.
**Abbau-Übergang (0.57):** bis zum Tausch halten die Trommeln den Puls, die im alten Muster wirklich spielen (im Break oft nur
Perc und Snare) – und tragen noch einen Takt über den Tausch, bis das Neue da ist. Vorher konnte es aus einem Break heraus
fast still werden.

## Man sieht, wann der Übergang fertig ist (ab 0.58)

Solange ein Würfel-Übergang läuft, füllt sich der Würfel-Knopf im Spielen-Fenster von links (mit Prozent), der Würfel darauf
blinkt, oben im Kopf steht die Art des Übergangs mit den restlichen Takten und einer Leiste, und die Taste ZS3 blinkt orange.
Ist er fertig, ist alles wieder wie vorher.

## Platz für die Melodie und eingängigere Motive (ab 0.59)

Viele Stile waren zu voll, die Melodie ging darin unter. Spielt die Melodie-Spur (Spur 6) mindestens drei Töne, räumt der
Würfel jetzt um sie herum auf: Der Stab spielt höchstens zweimal je Takt und nie genau mit einem Melodie-Ton (lange Flächen
bleiben), der FX-Schlag kommt nur noch am Musteranfang, die Perc höchstens zweimal je Takt und nicht auf Melodie-Tönen. Perc,
Stab und FX bekommen in den treibenden Stilen weniger Echo. Wäre ein Muster dadurch leer oder doppelt, bleibt es wie es war.

In Psytrance, Dark Psy, Hi-Tech, Acid und Hardtekk ist die Melodie jetzt ein kurzes Motiv, das um den Grundton kreist und
nur zwei Farbtöne nutzt. Die betonten Schritte liegen fest, und der Oktavsprung kommt immer an derselben Stelle. Das Motiv
läuft dreimal gleich und wird beim vierten Mal beantwortet. Vorher wählte jeder Schritt frei aus der Tonleiter, darum blieb
nichts im Ohr.

## Hip-Hop, Stile nachgeschärft, 133 neue Klänge (ab 0.60)

**Hip-Hop** ist der 16. Stil. Jeder Wurf zieht eine von drei Spielarten (sie steht in der Meldung nach dem Würfeln):
- **Boom Bap** (86–96 BPM, kräftiger Swing): staubige Kick auf der Eins und versetzt, Snare auf Zwei und Vier mit Geisternoten,
  Hats in geswingten Achteln, gezupfter Bass, gechoppte Akkorde wie aus einer Platte geschnitten, Bläser, Rhodes oder Streicher,
  dazu Scratches.
- **Lo-Fi** (72–88 BPM, viel Swing): weiche Trommeln, Fingerschnipsen, Lo-Fi-E-Piano-Akkorde, die liegen, Knistern oder Regen.
- **Trap** (134–150 BPM im halben Tempo): synkopierte Kick, Clap auf der Drei, Hats mit Wirbeln (Triolen, 32tel), lange
  808-Bässe, die mit der Kick gehen, eine kurze Glocken- oder Flöten-Figur.
Die Akkordfolge kreist um ein, zwei Akkorde. Die Strophe lässt Platz für die Stimme (keine Melodie), die Hook bringt sie.

**Passende Klänge je Stil:** Becken, Percussion und Effekte zog der Würfel bisher aus allen Klängen der Gruppe – so kamen weiche
Rasseln ins Hardtekk und Regen ins Acid. Jetzt hat jede Stil-Familie ihren Klang-Charakter: Tekk, Hardtekk, Techno, Acid und
Psy-Bounce nehmen nur harte, elektronische Hats, Percussion und Effekte; Ambient-Techno nur weiche (Shaker, Holz, Glas, Regen,
Wind); Dub, Hip-Hop und die Wellen haben eigene Listen.

**Stile nachgeschärft:**
- **Hardtekk** ist weniger wahllos: Clap auf Zwei und Vier (vorher eine Snare auf jedem Off-Beat zusätzlich zu Hat und Bass),
  die Kick stampft gerade durch, weniger Stabs, die Lead-Figur wiederholt sich.
- **Dub:** der Skank sitzt immer auf Zwei und Vier (auch „chka-chka“ oder mit blubbernder Orgel) und wird nie mehr ausgedünnt;
  Melodica, Posaune, Trompete, Saxofon oder Orgel singen; Effekte sind Sirene, Federhall und Echo-Tropfen; am Ende mancher Teile
  dreht sich das Echo auf dem Skank (und der Rim) kurz auf – der Echo-Wurf, der in den nächsten Teil hinüberhallt.
- **Ambient-Techno:** statt der quietschenden Acid-Linie spielt ein weiches Instrument (Glocken, Kalimba, Vibraphon, Rhodes,
  Celesta …) wenige Töne mit viel Echo; Fläche und weiche Klänge bleiben unangetastet.
- **Synthwave-Intros** beginnen wie die Platten des Genres: **Nachtfahrt** (Fläche, darunter der Achtel-Bass), **Arpeggio**
  (das ganze Arpeggio über der Fläche), **Maschine** (Kick, Hat auf dem „und“, Bass) oder **Aufgang** (Fläche allein, am Ende
  der Tom-Lauf). Vorher war es ein halbes Arpeggio.

**133 neue Klänge** (jetzt rund 1300, alle frei): die alten Trommel-Maschinen LinnDrum LM-2, Roland CR-78, Roland TR-505 und
Maestro Rhythm King (gemeinfrei, für Synthwave, Darkwave und Hip-Hop) und 62 selbst berechnete: 808-Kicks und 808-Bässe,
Boom-Bap-Kicks und -Snares, Rimshots, Fingerschnipsen, Trap-Claps und -Hats, ein Lo-Fi-E-Piano in fünf Lagen, Lo-Fi-Akkorde
(Moll 7, Moll 9, Moll 11, Dur 7, Sus), Scratches, eine Melodica, Federhall und weiche Glocken. Herkunft in `samples/frei/LIZENZ.md`.


## Ausreißer: selten etwas Verspieltes (ab 0.61)

Ganz selten (in etwa jedem zehnten bis fünfzehnten Wurf) spielt eine Spur einen Klang, der nicht zum Stil gehört: eine
ungewöhnliche Hat, eine fremde Percussion, ein anderes Instrument für die Melodie oder ein überraschender Effekt. Er wird wie
alles andere gestimmt und eingepegelt. Die Meldung nach dem Würfeln nennt ihn („Ausreißer: Perc“), und er steht auch in den
Bewertungen. So lässt sich später sehen, welche Ausreißer gefallen.
Dazu passen jetzt auch die harten Klänge der alten Maschinen zu Tekk, Techno und Acid: Kuhglocken, Claves, Rims, Metall-Hats.

## Lebendigkeit, Groove, Stimmen, kürzere Breaks, Akzente (ab 0.62)

**Lebendigkeit:** Jede Spur atmet langsam über 16 bis 32 Takte: der Filter der Synths, wie viel Echo und Hall die Spuren
bekommen, die Stereo-Lage von Becken, Percussion und Effekten. Kick und Bass bleiben stehen. Die Bewegung hängt an der Stelle
im Lied, nicht an der Uhr. Stärke im Effekt-Pult unter **Lebendigkeit** (0 = aus); der Würfel stellt sie je Stil ein
(ruhige Stile mehr, Psy und Tekk weniger). Ältere Projekte bleiben bei 0, also unverändert.

**Groove:** Snare, Becken und Percussion sitzen nicht mehr starr im Raster. Jede Stil-Familie hat ihr Gefühl, fest je Stelle im
Schlag (wie ein Schlagzeuger, der immer gleich spielt): im Boom Bap und Lo-Fi liegt die Snare hinten und die Achtel-Hats auf
dem „und“ später, im Dub und Downtempo ist alles entspannt, bei Tekk und Techno schieben die Off-Beat-Hats leicht nach vorn,
Psy bleibt auf dem Raster. Dazu wechselt die Anschlagstärke der Becken leicht.

**Stimmen:** 73 neue Stimm-Klänge im Fach Stimme: gesungene Töne eines Sängers (D2 bis G#3, als spielbares Instrument in
Lagen), gesungene Vokale, Rufe vor dem Drop („Are You Ready“, „Drop The Bass“, „Here We Go“, „Lets Go“ …), Ausrufe und Zahlen,
Growls und 24 selbst berechnete Vocal-Chop-Silben (Da, Ya, Na, Ah, Oh, Eh, Uh, Wa in drei Lagen).
- **Vocal-Chop:** In manchen Würfen singt statt der Melodie eine gestimmte Silbe kurze, rhythmische Figuren aus Akkordtönen
  (die Spur heißt dann „Chop“) – am häufigsten bei Hip-Hop, Tekk und Techno.
- **Ruf vor dem Drop:** In manchen Würfen ruft eine Stimme am Ende der Aufbauten (und im Stopp beim Hip-Hop), genau so, dass der
  Ruf kurz vor der Eins endet, auf der es losgeht (die Spur heißt dann „Ruf“; sonst schweigt sie).

**Kürzere Breaks:** Ein Break dauert in der Lied-Kette jetzt 2 bis 4 Takte (vorher 4 bis 8). Wird mitten im Break oder Aufbau
gewürfelt, geht das neue Lied nach dem Übergang in einem vollen Teil weiter statt erst noch einmal im Break.

**Akzente in der Lied-Kette (zum Ausprobieren):** An Wendepunkten – wenn ein Teil deutlich voller wird oder nach einem Aufbau –
kommt manchmal ein Akzent: ein **Trommelwirbel** im letzten halben Takt, ein **Atemholen** (die letzte Viertel ohne Kick und
Bass) oder, wenn es in einen ruhigen Teil geht, ein **Echo-Wurf**. Nie zweimal dieselbe Art hintereinander, höchstens einer in
40 Sekunden, bei gleich vollen Teilen nie. Abschalten: Einstellungen → „Akzente in der Lied-Kette“.

## Bühne mit Pads, Wurfkarte, Lied als Zeitleiste (ab 0.63)

**Bühne** (Spielen → „Bühne ▸“; ZS3 oder BACK = zurück zum Spielen): links die 16 Variationen, rechts **acht Pads**,
darunter F1–F4 zum Festhalten und das Würfeln mit + passt / − nein. Ein Pad feuert einen Klang ab – auf die nächste Achtel,
damit er im Takt sitzt (läuft nichts, sofort). Gestimmte Pads (Vocal-Chops, Chor) klingen in der Tonart des Tracks.
- **Bänke (ab 0.64 zwölf Stück):** Stimmen (das Beste gemischt), Ansagen, Ansager, Sätze, Sätze 2, Weisheiten, Weisheiten 2,
  Chops, Hupen, Effekte, Laser, Ork-Rufe – siehe „Sprüche statt Schreie“ weiter unten.
  „Bank ▸“ schaltet weiter, „Pad-Pegel“ macht alle Pads lauter oder leiser (50 bis 280 %).
- **Mit den Tasten, von überall:** **REC halten** = Pad-Ebene: die acht Nummern-Tasten spielen Pad 1–8, F1 = nächste Bank, F2 = vorige Bank. Dazu die Drehregler: **REC + Regler 1** = Stimm-Effekt wählen, **REC + Regler 2** = seine Stärke, **REC + Regler 3** = Bank durchdrehen (drücken = Liste aller Bänke), **REC + Regler 4** = Pad-Pegel (ab 0.72).
  REC 5 s halten ist die Aufnahme (auf der Lied-Seite: Kette mitschreiben) – ab 1.17, antippen nimmt nicht mehr auf. Die Pads gehen auch, während eine
  Liste oder das Klang-Regal offen ist. STOP macht auch die Pads still.

**Wurfkarte:** Tipp oben auf den Namen des Wurfs (über der Tonart) öffnet die Wurfkarte: Tempo, Tonart, Art, Bauart, Liedform,
alle acht Klänge (der Ausreißer mit ✦), dazu **Wurf passt / passt nicht** und – wenn der Track mit einem Übergang kam –
**Übergang war gut / nicht gut**. Die Übergangs-Bewertung steht im Tagebuch (mit der Art des Übergangs und woher er kam) und
wird mit den anderen Bewertungen hochgeladen. So entsteht ein Meinungsbild, welche Übergänge gefallen.

**Lied als Zeitleiste:** Auf der Lied-Seite steht die Kette oben als Zeitleiste: jeder Abschnitt so breit, wie er dauert,
in der Farbe, wie voll er ist (dunkel = Intro/Break/Outro … hell = Gipfel); ein heller Strich zeigt, wo das Lied gerade steht.
Auf der Bühne läuft dieselbe Leiste schmal unten mit, wenn die Kette an ist.

## Sprüche statt Schreie (ab 0.64)

Die geschrienen Rufe waren nicht jedermanns Sache. Jetzt gibt es ein neues Klang-Fach **„Sprüche & Hupen“** mit 104 Klängen,
und die Pads haben zwölf Bänke zum Durchschalten (Bühne → „Bank ▸“, oder **REC halten + F1 / F2** = nächste / vorige Bank):

| Bank | Was drin ist |
|---|---|
| Stimmen | das Beste gemischt: Go!, Ready?, Level Up, Fight!, 3 2 1 Go, „Neues Zeitalter“, „Alles ist Schwingung“, Lufthorn |
| Ansagen · Ansager | echte Sprecher (Mann, Frau, Kampfspiel-Ansager), englisch: Ready?, Go!, Power Up, Final Round, Fight!, Combo, Winner … |
| Sätze · Sätze 2 | echte Sprecherin, deutsch: „Für die Menschheit beginnt ein neues Zeitalter“, „Wir können wieder atmen!“, „Um Mitternacht ist das Treiben beendet“, „Nein, du Genie!“ … |
| Weisheiten · Weisheiten 2 | „Alles ist Schwingung“, „Atme ein, atme aus“, „Zeit ist eine Illusion“ … – das ist eine **Computerstimme** (tiefer gelegt, mit Hall), keine Aufnahme |
| Chops | die gestimmten Silben und der Chor (klingen in der Tonart des Tracks) |
| Hupen | Lufthorn (lang, dreifach, kurz, tief), Trillerpfeife, Alarm, Sub-Drop |
| Effekte · Laser | Scratch, Einschlag, Sirene … · Laser, Phaser, Power-Up, Zap, Explosion |
| Ork-Rufe | die alten geschrienen Rufe – wer es hart mag |

- **Vor dem Drop** spricht der Würfel jetzt eine Ansage („Ready?“, „Go!“, „3 2 1 Go“ …), bei Psy manchmal auch einen Satz oder
  eine Weisheit. Geschrien wird nur noch bei Core und Dark Psy.
- Alle neuen Klänge lassen sich auch auf eine Spur legen: Klang-Regal → Fach „Sprüche & Hupen“.
- Echten Sprechgesang (Rap) gibt es nicht frei verwendbar – der fehlt deshalb. Woher jeder Klang stammt, steht in
  `samples/frei/LIZENZ.md` (alles gemeinfrei).

**Stil-Wahl auf einer Seite (ab 0.64):** Die Liste „Stil für den Würfel“ zeigt alle Musikrichtungen in zwei Spalten – nichts
blättert mehr. ↑ ↓ oder der Regler gehen der Reihe nach durch, ← → springen in die andere Spalte, SEL oder Antippen nimmt den Stil.

**Echo-Wurf und Hall-Wurf: Stärke (ab 0.64):** MENU → „Echo-Wurf: Stärke“ und „Hall-Wurf: Stärke“, je 25 % (dezent) bis 100 %
(voll, wie bisher). Das gilt für die gehaltenen Würfe (ALT + F1 / F2) und für den Echo-Wurf als Akzent in der Lied-Kette.
Wie laut Hall und Echo überhaupt sind, stellst du wie bisher auf dem Blatt „Mehr“ ein: „Hall-Pegel“, „Delay-Pegel“ und
„Delay-Echos“ (wie lange das Echo nachklingt); wie viel einer einzelnen Spur hineingeht, im Klang-Fenster bei der Spur.

**Pads lauter und einstellbar (ab 0.65):** Die Pads waren zu leise – sie stehen jetzt gut doppelt so laut im Mix (knapp unter
der Kick). Dazu drei Einstellungen unter MENU:
- **Pads: Pegel** – 50, 70, 100, 140, 200, 280 % (auch der Knopf „Pad-Pegel“ auf der Bühne schaltet diese Stufen durch),
- **Pads: Echo-Anteil** – wie viel von jedem Pad ins Echo geht (0 bis 100 %, bisher fest 30 %),
- **Pads: Hall-Anteil** – wie viel in den Hall geht (0 bis 100 %, bisher fest 25 %).

**Zeitleiste der Kette stimmt jetzt (ab 0.65):** Der Strich in der Lied-Zeitleiste sprang im letzten halben Takt eines Abschnitts
schon in den nächsten (oder einen Durchlauf weiter) und auf der Eins wieder zurück – die Kette merkt dort das nächste Muster vor,
und die Anzeige hat das Vorgemerkte gezeigt. Jetzt zeigen Strich, grüner Block und „noch N“ immer das, was gerade wirklich klingt.

**Pads passen zur Tonart (ab 0.66):** MENU → „Pads: zur Tonart stimmen“ (an). Wechselt die Tonart, stimmen sich die Pads neu.
- **Effekte mit klarem Ton** (Lufthorn, Trillerpfeife, Alarm, manche Laser) rücken auf den Grundton oder die Quinte – je nachdem,
  was näher liegt.
- **Gesprochenes** (Ansagen, Sätze, Weisheiten) wird höchstens einen Halbton verschoben, auf den nächsten Ton der Tonleiter. Das
  sind höchstens 6 % Tempo – die Stimme klingt wie vorher, sitzt aber nicht mehr quer zur Musik.
- Geräusche ohne klaren Ton (Scratch, Explosion, Einschlag, Sub-Drop) bleiben, wie sie sind. Die Chops folgten der Tonart schon immer.

## Mikro auf die Pads und Singen mit Stimm-Korrektur (ab 0.67)

Ein Mikrofon am Eingang des Zynthian (direkt, über einen kleinen Vorverstärker oder über einen Ausgang des Band-Mischers)
kann jetzt aufnehmen – und die Aufnahme liegt sofort auf den Pads.

**Aufnehmen:** auf der Bühne **● Mikro** antippen oder **REC halten + PLAY 5 s halten** (ab 1.17). Sprechen, rufen, singen – nochmal antippen
(bzw. REC + PLAY 5 s) = fertig. Höchstens 60 Sekunden, dann endet die Aufnahme von selbst. Ein, zwei Sekunden später:
- Stille vorn und hinten ist weg, Brummen und Trittschall sind herausgefiltert, alles ist laut gemacht.
- Es gibt eine **neue Bank** (Name wie „● Rauchige Stimme“, hinten an der Bank-Liste): **Pad 1 = die ganze Aufnahme**,
  **Pad 2–8 = sieben Stücke**, geschnitten an den Pausen. Sind es weniger Pausen, wird an den leisesten Stellen geteilt
  (meist zwischen Silben); ein einzelnes kurzes Wort ergibt entsprechend weniger Stücke.
- Die Pads der Aufnahme folgen wie alle Pads der Tonart (Stimme höchstens einen Halbton), Pegel, Echo und Hall gelten auch.

**Sammeln statt zerteilen:** MENU → „Aufnahme auf die Pads“ umstellen auf „sammeln“. Dann landet jede Aufnahme ganz auf dem
nächsten freien Pad der Sammel-Bank; sind alle acht voll, beginnt eine neue. So wächst ein Sammelsurium an Rufen und Sätzen.

**Aufräumen:** Ist eine Aufnahme-Bank gewählt, steht im MENU „Aufnahme-Bank … löschen“ – sie wandert in den Ordner
„papierkorb“. „Gelöschte Aufnahme-Bank zurückholen“ holt sie wieder. Die Aufnahmen liegen in `samples/mikro` im Daten-Ordner
und werden von Updates nie angefasst.

**Singen mit Stimm-Korrektur („Autotune“):** MENU → Abschnitt „Eingang“ → **Stimme stimmen** (0 bis 100 %). Die Maschine
erkennt den gesungenen Ton und schiebt ihn sanft auf den nächsten Ton der Tonleiter des Tracks.
- 20–40 % = leichtes, natürliches Nachhelfen; 100 % = hart auf den Ton (der bekannte Roboter-Effekt).
- Die Stimme läuft dabei rund 16 ms verzögert – zum Singen noch gut, auf 0 % ist sie wie bisher unverzögert.
- Hall und Echo für die Stimme: dieselben Einstellungen „Eingang→Hall“ und „Eingang→Delay“ wie für die Handpan;
  „Eingang direkt hören“ muss an sein. Der Eingang muss über „Eingang“ aufgedreht sein, sonst hört man nichts.
- Am besten mit einer Stimme allein – ein Akkord oder die Handpan im selben Eingang verwirrt die Ton-Erkennung.

## Philosophie auf den Pads (ab 0.68)

Zehn neue Pad-Bänke mit echten Lesungen (LibriVox, gemeinfrei) – zum Durchschalten wie die anderen Bänke:

| Bank | Was drin ist |
|---|---|
| Heraklit · Heraklit 2 | englisch: „Into the same river you could not step twice“, „The hidden harmony is better than the visible“, „War is the father and king of all“, „In change is rest“ … |
| Griechen · Griechen 2 | Pythagoreer („The whole heavens were harmony and number“, „…the motion of the seven stars to be rhythm and melody“), Anaxagoras, Parmenides, Heraklit |
| Nietzsche · Nietzsche 2 | Jenseits von Gut und Böse, englisch: „He who fights with monsters…“, „…the abyss will also gaze into thee“, „By means of music the very passions enjoy themselves“ … |
| Hume (ab 0.69) | Hume-Zitate aus James Orrs Buch über ihn: „Does it contain any abstract reasoning …? No. … Commit it then to the flames“, „The mind is a kind of theatre“, „I never can catch myself at any time without a perception“ … |

- Jeder Satz ist an den Atempausen geschnitten, beginnt und endet also sauber. Die Sätze sind länger als die Ansagen
  (meist 3–9 Sekunden) – gut über einem Break oder als Teppich mit etwas Pad-Hall.
- Sie folgen wie alles Gesprochene höchstens einen Halbton der Tonart.
- Woher jeder Satz stammt (Lesung, Minute, Wortlaut), steht in `samples/frei/LIZENZ.md`.

## USB-Mikro einstecken genügt (ab 0.70)

Ein USB-Mikro (oder USB-Headset, kleines USB-Interface mit Mikro) einfach in den Zynthian stecken – auch während die Musik läuft.
Nach zwei, drei Sekunden steht oben „USB-Mikro erkannt“ und kurz danach „bereit – liegt auf dem Eingang“. Dann geht alles,
was mit dem Eingang geht: Mikro auf die Pads (● Mikro / REC + PLAY), Stimme stimmen, Hall und Echo.

- **Ist der Eingang zugedreht**, wird er beim ersten Einstecken von selbst auf 100 % gestellt (und „Eingang direkt hören“ an).
- **Handpan und Mikro zugleich:** Standard ist „beide“ – Zynthian-Eingang und USB-Mikro landen zusammen auf dem Eingang.
  MENU → „USB-Mikro allein“ hängt den Eingang des Zynthian ab, solange ein USB-Mikro steckt (gut zum Singen mit Stimm-Korrektur).
- **Viele USB-Mikros starten leise oder stumm.** Beim Einstecken wird ihr Aufnahme-Regler einmal auf 80 % gestellt und
  eingeschaltet. Zu leise oder verzerrt: MENU → „Aufnahme-Pegel am USB-Mikro“ (10–100 %).
- **Mehrere USB-Mikros** gehen gleichzeitig. Jedes steht im Menü (● läuft · … startet · ✗ geht nicht) und lässt sich dort
  einzeln abschalten; „USB-Mikros erkennen“ schaltet das Ganze ab.
- Nicht als Mikro genommen werden die eigene Soundkarte des Zynthian und USB-Geräte, die nichts aufnehmen (etwa das DJ-Pult).

**Damit es mit möglichst allen Mikros geht:** Die Maschine liest aus, was das Mikro kann (Abtastrate, Kanäle) und nimmt
48 kHz, sonst 44,1 kHz, sonst die höchste mögliche; Mono, Stereo und Mikros mit 4 Kanälen gehen. Startet das Mikro damit
nicht, probiert sie der Reihe nach andere Einstellungen (größerer Puffer, andere Rate, Umrechnung durch ALSA, anderes
Hilfsprogramm). Reißt die Verbindung ab, wird sie von selbst neu aufgebaut.

**Das Hilfsprogramm** (zita-ajbridge) wird beim Update auf 0.70 gleich mitgeladen. Fehlt es trotzdem, steht im Menü beim
Mikro „Hilfsprogramm fehlt“ – dann „USB-Mikro: Hilfsprogramm laden“ antippen (Internet nötig) und das Mikro neu einstecken.
Nicht im Auftritts-Modus.

## Mehr Sprüche und Bank-Nummern (ab 0.71)

- **Bank-Nummern:** der Knopf auf der Bühne zeigt jetzt „Bank 8/27 · Tao ▸“ (Nummer / wie viele es gibt · Name), ebenso die
  Meldung beim Weiterschalten und die Tastenkarte (REC halten). Eigene Mikro-Bänke zählen hinten mit.
- **Tao 4 · Tao 5:** sechzehn weitere Sätze aus dem Tao Te King (deutsch): „Der Sinn ist immer strömend“, „Schaffe Leere bis
  zum Höchsten“, „Rennen und Jagen machen der Menschen Herzen toll“, „Der Sinn ist ewig ohne Machen, und nichts bleibt ungemacht“ …
- **Trash · Trash 2 · Trash 3:** vierundzwanzig herrlich sinnlose deutsche Sätze, ernst vorgelesen (echte Aufnahmen, frei
  nutzbar): „Wie entsorgt man fach- und umweltgerecht sein Getriebeöl?“, „Die Stadt Essen wollte nicht mehr den Tanz
  subventionieren.“, „Der Samen keimt verzögert-epigäisch.“, „Frau Oomen-Ruijten, bitte!“ …
- **Stärke von Echo-Wurf und Hall-Wurf leichter zu finden:** im Effekt-Pult (Spielen → Lied → Mehr → „Effekt-Pult ▸“, oder
  ALT zweimal antippen) unten zwei Knöpfe „Echo-Wurf 100 %“ und „Hall-Wurf 100 %“ – antippen = nächste Stufe (25, 40, 55,
  70, 85, 100 %, dann wieder von vorn). Im MENU stehen sie jetzt unter der eigenen Überschrift „Pads und Effekt-Würfe“.

## Stimm-Effekte auf den Pads und viel mehr Sätze (ab 0.72)

- **Stimm-Effekte – wirken nur auf die Pads, nicht auf die Musik:** Radio (dünn und angezerrt wie aus dem Telefon),
  Rückwärts, Tief (Dämon), Hoch (Kind), Stotter (der Anfang wiederholt sich im Takt), Einfrieren (ein Stück Stimme bleibt als
  schwebende Fläche stehen, bis du ein anderes Pad drückst oder STOP), Chor (Terz und Quinte aus der Tonart dazu, stark: auch eine
  Oktave tiefer) und Wortsalat (springt auf jede Achtel an eine andere Stelle des Satzes).
  - **REC halten + Regler 1** = Effekt wählen (dreht rund), **Regler 1 drücken** = aus / wieder der letzte.
  - **REC halten + Regler 2** = Stärke (drücken = 50 %). Radio, Tief und Hoch wirken auch auf schon klingende Pads – man kann fahren.
  - **REC halten + Regler 3** = Pad-Bank durchdrehen, **drücken** = Liste aller Bänke auf einer Seite. **Regler 4** = Pad-Pegel.
  - Auf der Bühne zeigt der Knopf **„FX …“** unter den Pads den Effekt (ein Strich unten = Stärke); antippen = nächster Effekt.
  - Im MENU unter „Pads und Effekt-Würfe“: Stimm-Effekt, Stärke und „Pad-Bank wählen ▸“.
  Nichts Altes wurde umbelegt (seit 1.17 gilt: REC 5 s halten nimmt auf), REC + Nummer spielt die Pads, REC + F1/F2 blättert die Bänke.
- **50 Pad-Bänke statt 27** (gern später wieder ausdünnen):
  - **Tao 6 – Tao 13:** 64 weitere Sätze aus dem Tao Te King: „Ein guter Wanderer lässt keine Spur zurück“, „Der Mensch
    richtet sich nach der Erde … der Sinn richtet sich nach sich selber“, „Alles Große auf Erden beginnt stets als Kleines“ …
  - **Griechen 3 – 7:** Heraklit, Parmenides, Thales, Xenophanes, Empedokles, Anaxagoras, Zenon (englisch): „God is day and
    night, winter and summer“, „How can one escape that which never sets?“, „Self-control is the highest virtue“ …
  - **Nietzsche 3 – 7:** „Supposing that truth is a woman – what then?“, „Life itself is will to power“, „Everything that is
    profound loves the mask“, „God is disproved, but not the devil“, „We sail away right over morality“ …
  - **Trash 4 – 8:** „Teilweise gehen die Tracks in die Chill-Out-Schiene über“, „Aus sorgfältig ausgeführten repetitiven
    Gesten entsteht ein virtuoser Gesamteindruck“, „Die Milch wird mit Vakuum rhythmisch ausgesaugt“ …
- **Bank-Leiste auf der Bühne:** unter den Pads stehen jetzt vier Kategorien nebeneinander (Stimmen · Sätze · Tao · Griechen ·
  Nietzsche · Hume · Trash · Effekte · ● Eigene – die Leiste wandert mit). Kategorie antippen = dorthin, wo du zuletzt warst;
  nochmal antippen = nächste Bank darin („3/13“ zeigt, welche). **◂ / ▸** an den Enden = vorige / nächste Bank.
- **Bühnen-Layouts zum Ausprobieren** (MENU → „Pads und Effekt-Würfe“ → „Bühnen-Layout“, Regler drehen): **Standard** (wie oben,
  mit FX-Knopf – bleibt eingestellt, bis du es änderst), **B · Pads mit Wellen und Stimm-Effekten** (Kategorie-Reiter über den Pads,
  jedes Pad zeigt sein Wellenbild und läuft beim Spielen mit, rechts die acht Effekte als Bildzeichen mit Stärke-Balken zum
  Antippen oder Ziehen, Würfeln in kleinen Teilen), **A · Bank-Regal** (Reiter und darunter die Bänke der Kategorie als Punkte)
  und **C · Lied im Blick** (die Lied-Kette über die ganze Breite, „→ Gipfel in 3 Takten“ und kleine Pegel für Drums, Bass,
  Melodie und Pads).

## 25 neue Pad-Bänke: Unsinn, Paradox, Trance, Weisheit, Balladen (ab 0.73)

Jetzt 75 Bänke. In der Bank-Leiste gibt es dafür fünf neue Kategorien (Stimmen · Sätze · Tao · Griechen · Nietzsche · Hume ·
Unsinn · Paradox · Trance · Weisheit · Balladen · Trash · Effekte). Alles echte LibriVox-Aufnahmen, gemeinfrei, englisch:

- **Unsinn – Carroll 1–7:** Lewis Carroll, „Rhyme? and Reason?“ mit der Jagd nach dem Snark: „What I tell you three times is
  true“, „X squared plus seven X plus fifty-three equals eleven over three“, „He had wholly forgotten his name“, „No cheese is
  made of chalk“, „For the Snark was a Boojum, you see“ …
- **Unsinn – Miller 1–3:** Alice Duer Miller, Spottverse von 1915: „Because pockets are not a natural right“, „No one knows what
  we oppose, and we hope they never will“, „Her husband's doomed – hooray, hooray!“ …
- **Paradox – Chesterton 1–5:** G. K. Chesterton: „It is only those who have ordinary views who have extraordinary visions“,
  „I trust, most admirable of beetroots, that you are as well as you look“, „I have myself a poetical enthusiasm for pigs“ …
- **Trance – Hypnose 1–2:** aus einem Hypnose-Buch von 1903: „The world existed for me only in the tones of the mighty chord“,
  „I had a sensation as though I were expanding“, „Then all consciousness was lost“ …
- **Weisheit – Adler 1–3, Warfield 1–2:** „Live as if this hour were thy last“, „Mend your virtues, and your vices will take
  care of themselves“, „Let nothing pass by you without sucking the honey from it“ …
- **Balladen 1–3:** gesungen und gesprochen – Tom o' Bedlam („With a burning spear and a horse of air, to the wilderness I
  wander“), „Yo ho ho“, „Twinkydoodle dum“, die drei Raben …

## Feminismus, Menschlich und ein Bank-Menü (ab 0.74)

- **Feminismus 1–3:** 24 weitere Verse von Alice Duer Miller (1915), diesmal die spitzesten gegen das Patriarchat: „A feminist,
  my daughter, is any woman now who cares to think about her own affairs as men don't think she oughter“, „When a benefit is
  suggested for women, the question is: will it benefit men?“, „They gave a pardoned crook a vote, but hadn't one for me“,
  „As soon as men want their jobs back again“, „The nonsense talked by men“ …
- **Menschlich 1–4** (neue Kategorie): 32 Sätze für Gleichheit, Menschenwürde und gegen starre Rollen aus allen
  hochgeladenen Lesungen – Tao („Wer seine Mannheit kennt und seine Weibheit wahrt, der ist die Schlucht der Welt“, „Das
  Weiche siegt über das Harte“, „Darum gibt es für ihn keine verworfenen Menschen“), Felix Adler („Every human being possesses
  indefeasible worth“, „The rights of the few“, „Who is fit to act as judge of another?“) und Chesterton („A child does not
  despise the real tree for being different from his drawing“). Ausdrücklich queere Stellen gibt es in diesen Büchern
  (1883–1923) nicht.
- **Doppelt so viel Platz für Klänge:** mit über 2000 mitgelieferten Klängen war die alte Grenze (2000 Plätze) erreicht – ab
  0.74 passen 4048 hinein, dahinter wie bisher die eigenen Klänge und die Mikro-Aufnahmen.
- Die Miller-Bänke 1–3 stehen jetzt ebenfalls in der neuen Kategorie **Feminismus** (vorher „Unsinn“).
- Bei vielen Kategorien zeigen die Reiter in den Layouts A und B nur so viele, wie lesbar passen; ◂ ▸ an den Enden springen zur
  vorigen / nächsten Kategorie.
- **Bank-Menü:** in der Bank-Leiste der Bühne die gerade aktive Kategorie (die mit „3/13“) antippen = Menü mit allen
  Überbegriffen; einen antippen = seine Bänke, eine Bank antippen = laden. Dasselbe mit REC halten + Regler 3 drücken.
  (Andere Kategorie antippen springt wie bisher direkt hinein; ◂ ▸ = vorige / nächste Bank.)

## Entschlackte Bank-Listen (ab 0.75)

- In den Bank-Listen (Bank-Menü, „Alle Gruppen auf einer Seite“) steht jede Gruppe nur noch einmal: „Tao · 3/13 ▸“ statt Tao,
  Tao 2 … Tao 13. Antippen öffnet die Bänke der Gruppe; Gruppen mit nur einer Bank (Hume, Stimmen …) werden gleich geladen.
- Am Handy genauso: im Bank-Menü je Gruppe ein Feld, antippen zeigt darunter die Nummern 1, 2, 3 … zum Laden.

## Pads bewerten (ab 0.76)

- **Pad 2 Sekunden halten** (Finger auf dem Pad oder REC halten + Nummer-Taste lange drücken) öffnet ein kleines Feld:
  **+ mag ich** (bis zu drei Pluspunkte, als goldene Punkte oben rechts auf dem Pad), **– eher nicht**
  (seit 1.31 heißt das Blatt: **+ Daumen hoch · ♥ Favorit · − Daumen runter**, siehe „Neu in Version 1.31“),
  **Ausblenden** (an seine Stelle rückt ein anderer Klang aus derselben Kategorie) und **Bewertung zurücksetzen**.
- Jeder Anschlag wird unsichtbar mitgezählt. Daraus entsteht von selbst die Bank **„★ Lieblinge“** (ganz vorn in der Bank-Leiste):
  die Pads mit Pluspunkten und die oft gespielten. Solange man auf dieser Bank spielt, rutscht nichts herum.
- Ausgeblendetes wird nie gelöscht: **MENU → „Ausgeblendete Pads“** zeigt alles, antippen holt es zurück.
- Zähler und Bewertungen gehen mit den anderen Bewertungen ins private Diagnose-Repository (abschaltbar wie bisher) –
  so lässt sich ablesen, welche Art von Samples gefällt.

## Noch mehr Feminismus (ab 0.77)

- Vier neue Bänke **Feminismus 4–7** aus Frederick Adam Wright, *Feminism in Greek Literature* (1923, LibriVox):
  „Women are different from men, but they are not inferior“, „Women shall never be slaves“, „Men and women dancing hand in hand“,
  „this superiority is a mere figment of your imagination“ … – 32 neue Pads, jetzt 86 Bänke. Im Bank-Menü unter „Feminismus“.

## Variationen im Raster festhalten und kopieren (ab 0.78)

- Oben im Raster stehen alle 16 Variationen. Antippen hält eine fest (bearbeiten, während die Musik woanders weiterläuft),
  nochmal antippen oder BACK = wieder dem Takt folgen. Lang drücken kopiert eine Variation – ganz oder nur die gewählte
  Spur – auf beliebig viele andere. Die Schlagzahlen über dem Raster sind dafür weggefallen.

## Die Gans tanzt schöner (ab 0.79)

- Im Update-Bild sitzen die Flügel jetzt an der Schulter und zeigen nach hinten. Im Takt reißt die Gans abwechselnd einen Flügel hoch und fächert die Schwungfedern auf; der Schwanz wackelt auf dem Schlag.

## Aussetzer zählen nur, wenn man sie hört (ab 0.80)

- JACK meldet jeden Aussetzer im ganzen Ton-Server, auch die beim Verbinden der Anschlüsse direkt nach dem Start. Darum
  stand bisher nach jedem Start „1–4 Aussetzer“ im Protokoll, obwohl noch gar nichts spielte. Jetzt zählt die Anzeige nur
  Aussetzer, während etwas klingt (Muster läuft, Pads oder Eingang). Die stillen stehen gesammelt und selten im
  Protokoll (`ton.log`, Zeile „still: …“), damit man sie trotzdem sieht.

## Dubstep, Glitch-Hop, Downtempo satter, Tao entfernt (ab 0.81)

- **Dubstep** (138–142 BPM): halbes Tempo – Snare auf der Drei, die Kick versetzt dazwischen, Hats mit Triolen-Wirbeln. Der Bass
  ist meist ein Synth mit **Wobble**: ein Filter im Takt, dessen Rate von Ton zu Ton wechselt (⅛, Triolen, ⅟₁₆ …), manchmal
  ein Growl- oder Reese-Bass. Dazu dunkle, breite Flächen, Glocken oder lange Töne, Riser, Impacts, Sub-Drops und „Yoi“.
- **Glitch-Hop** (100–112 BPM): Hip-Hop-Groove, aber zerhackt – Snare-Stotter am Taktende, Hat-Wirbel mit Lücken, Blips als
  Percussion, ein hüpfender, sprechender Bass mit Oktavsprüngen, Chip-Arpeggios oder Rhodes, Stotter-Effekte.
- **Wobble** gibt es als neuen Regler je Spur (Synth): 0 = aus, 1 = ½, 2 = ¼, 3 = ⅛, 4 = ⅛-Triole, 5 = ⅟₁₆, 6 = ⅟₁₆-Triole,
  7 = ⅟₃₂. Er lässt sich aufzeichnen wie jeder Regler.
- **Downtempo satter:** runde Kicks mit Sub-Schwanz, dicke Schicht-Snares, immer ein Bass (warmer Sample- oder Synth-Bass mit
  Sub), breite Flächen, weniger Hall und weniger Pumpen, ein Hauch Band-Sättigung. Gemessen gut 3–7 dB voller als vorher.
- **69 neue Klänge** (alle selbst berechnet, CC0): Dubstep-Kicks, -Snares, -Claps, -Hats, Riser, Impacts, Sub-Drops, Growl-
  und Reese-Bässe, dunkle Flächen, Glitch-Kicks, -Snares, Bit-Hats, Blips, Stotter, Talk-Bass, Chip-Töne, satte Kicks,
  Snares, Bässe und Flächen.
- **Die Tao-Bänke sind entfernt** (alle 107 Sätze aus dem Tao Te King). War eine Tao-Bank gewählt, steht jetzt „Stimmen“ da.

## Stimm-Effekte überarbeitet, FX-Knopf an/aus, Bank-Menü direkt (ab 0.82)

- **Die Stimm-Effekte wirken jetzt sofort** – auch auf einen Satz, der gerade läuft (vorher erst beim nächsten Anschlag; deshalb
  schien manchmal gar nichts zu passieren). Rückwärts dreht den laufenden Satz um, Stotter wiederholt das Stück, das gerade
  klingt, Einfrieren hält die Stelle fest, Chor setzt Terz und Quinte an derselben Stelle dazu, Wortsalat springt los.
- **Radio** klingt jetzt wirklich nach Radio/Telefon: nur das Band um 450–2800 Hz (je stärker, desto enger), steil gefiltert,
  angezerrt – Tiefen und Höhen sind weg (vorher ließ es fast alles durch).
- **FX-Knopf auf der Bühne:** antippen = Effekt an/aus (der zuletzt gewählte) · halten = Einstellungen: Effekt wählen (antippen
  schaltet ihn gleich an), Stärke drehen, aus.
- **Bank-Menü:** einen Überbegriff antippen = gleich in seine erste Bank; weiter mit ◂ ▸ über den Pads. „Alle Gruppen auf einer
  Seite“ zeigt die Bänke weiter einzeln.

## Pads kurz und gleich laut (ab 0.83, Schnitt verfeinert in 0.84)

- **Kurze Aussagen statt langer Sätze:** jeder Lesungs-Pad ist jetzt der kurze Teilsatz, in dem sein Stichwort steht – eine
  Aussage, die für sich steht („live as if this hour were thy last“, „it comes and goes“), meist 2–3 Sekunden. Nie mehrere Sätze;
  ganz kurze Sätze bleiben ganz. Geschnitten wird in der Atempause, Anfang und Ende dort, wo es still ist – ohne Einatmen,
  ohne Nachgeräusch, mit weichen Blenden. Von 417 Lesungen sind nur noch 24 länger als 3,5 s.
- **Gleich laut:** jeder Pad wird nach seiner gemessenen, gefühlten Lautheit eingestellt (wie im Rundfunk: Mittel über den ganzen
  Klang, leise Pausen zählen nicht) – nicht mehr nach seiner lautesten Stelle. Sätze, Ansagen, Rufe und Hupen stehen damit
  gleich laut (gemessen: unter 1 dB Streuung) – auch schon in den Dateien selbst (−20 LUFS), also auch beim Vorhören. Auch die Stimm-Effekte machen nicht mehr lauter oder leiser (Chor −2 dB,
  Radio +1,3 dB ausgeglichen); Einfrieren hält immer eine klingende Stelle fest, nie eine Pause.
- **Tao ganz entfernt:** auch die elf Tao-Sätze aus den „Menschlich“-Bänken sind weg (jetzt drei Menschlich-Bänke).

## Arrangeur: Variationen passen zueinander, Übergänge sanfter (ab 0.85)

- **Ein Stück, ein Motiv:** Melodie, Akkorde/Stabs und Percussion kommen in allen Variationen aus derselben Figur – Voll 2 ist
  die Antwort darauf (der erste Takt bleibt, das Ende anders), Voll 3 eine kleine Abwandlung, der Gipfel eine Lage höher,
  der Aufbau nimmt den ersten Takt zweimal, der Break dehnt die Töne. Vorher kamen dort neu gewürfelte, fremde Linien.
- **Energie je Teil:** Intro, Break und Outro sind ruhig, Haupt-Teile mittel, Voll-Teile dicht, der Gipfel am dichtesten – je
  Stil-Familie mit eigenen Grenzen (Downtempo bleibt luftig, Psy darf rollen). Zu viel wird ausgedünnt, nicht gelöscht:
  erst die Percussion, dann die Stabs, die schwachen Töne zuerst, die Eins jedes Takts bleibt.
- **Effekte** (Becken, Impacts …) nur noch als Einschlag auf der Eins, wo ein Teil beginnt – nicht mehr alle zwei Takte und nie
  mitten im Muster (Psy, Psycore und Glitch-Hop behalten ihre Effekt-Schläge im Takt).
- **Würfeln bei laufender Musik:** der alte Track springt nicht mehr sofort in eine andere Variation. Der Übergang läuft auf
  der Variation, die gerade spielt; erst danach geht es an die passende Stelle des neuen Lieds.
- **Musterwechsel** greifen jetzt immer am Ende des laufenden Musters (bei langen Mustern spätestens nach zwei Takten) – nie
  mitten in die Figur.
- **Kein Geschrei von selbst:** die geschrienen Ork-Rufe, Growls und Psy-Schreie kommen nicht mehr zufällig in einen Track (auch
  nicht als Ruf vor dem Drop – da sprechen jetzt immer Ansagen). Als Pads gibt es sie weiter.


## Tempo-Ziel beim Würfeln (ab 0.86)

- Im Stil-Menü (ganz unten) und im Menü unter „Tempo beim Würfeln“: **frei** (jeder Stil würfelt sein eigenes Tempo, wie
  bisher) · **bleibt wie jetzt** (der neue Track übernimmt das laufende Tempo) · **fest** 60–280 BPM (drehen stellt ein).
  Antippen schaltet zwischen frei und dem zuletzt gewählten festen Ziel um. Praktisch, wenn die Band ein Tempo hat.


## Würfeln fürs Tempo-Ziel (ab 0.87)

- Mit Tempo-Ziel wird der Track **für dieses Tempo gerechnet**, nicht nur schneller oder langsamer abgespielt. Etwa alle 12 BPM
  Abstand zum eigenen Tempo des Stils ändert sich der Aufbau eine Stufe:
  - **schneller:** weniger Sechzehntel in Hats, Bass und Melodie, keine Wirbel, kein Swing, die Kick wird kürzer, weniger Hall,
    Akkorde halten zwei Takte. Die Melodie behält ihr Achtel-Gerüst und klingt länger – sie bleibt mitsummbar.
  - **langsamer:** leise Zwischen-Hats, etwas mehr Swing, ein kleiner Hat-Wirbel, längere Bass- und Melodietöne, Akkorde
    wechseln öfter.
- Das Ziel geht jetzt bis **280 BPM** – z. B. Hardtekk, Psycore oder Hi-Tech als Party-Brett.

## Keine Samples und Rufe mehr von selbst (ab 0.88)

- Gewürfelte Tracks bringen **keine Stimmen- und Sprach-Samples** mehr mit: kein Ruf vor dem Drop, keine Vocal-Chops als
  Melodie, keine Ansagen, kein Gesang, keine Roboter- oder Telefonstimmen. Sie waren zu oft und nervten.
- Samples spielst du nur noch **von Hand über die Pads**. Gesummte Vokale („Ah dunkel“ …) dürfen weiter als Fläche
  vorkommen – die klingen wie ein Instrument.

## Hilfs-Anzeigen: Wegweiser und Tastenspiegel (ab 0.89)

Menü → Anzeige → **Hilfs-Anzeige** (drehen). Die bisherige Ansicht bleibt der Normalfall („aus“).
- **Wegweiser (für live):** Unten steht in einer Zeile, was die wichtigsten Tasten gerade tun (z. B. „SEL Track würfeln ·
  PLAY Start/Stop · LEFT Muster ←“). Die Ansichts-Knöpfe darunter werden flacher. Hältst du eine Taste 1 s, erklärt eine
  Blase, was sie tut.
- **Tastenspiegel (zum Lernen):** Rechts ein Abbild aller 20 Tasten in ihren LED-Farben mit Kurzwort; eine gedrückte Taste
  ist umrandet. Die vier Regler stehen darunter als 2 × 2, die Ansicht wird etwas schmaler.
Beides liest dieselbe Quelle wie die Tasten-LEDs – es stimmt also immer mit dem Licht überein.

## Listen schnell durchrollen (ab 0.90)

In jeder Liste – Menü, Laden, Klang-Regal, Pad-Bänke, Stil-Wahl, Set-Liste und alle anderen – kannst du **▲/▼ gedrückt
halten**, um immer schneller zu rollen:
- kurz getippt = ein Eintrag weiter (wie bisher);
- ab 0,4 s gehalten etwa 9 Einträge je Sekunde, ab 1,5 s etwa 18, ab 3 s etwa 55, ab 5 s etwa 180.
- **Loslassen hält sofort an**, jede andere Taste ebenso.
- Am Anfang und am Ende der Liste bleibt die Wahl stehen – beim Schnellrollen springt sie nicht auf die andere Seite.
  (Einzeln getippt geht es am Ende wie bisher wieder nach oben.)
Die Drehregler und alle Ansichten außerhalb von Listen bleiben, wie sie waren.

## WLAN und Netzwerk (ab 0.91)

Weil die Tekk-Maschine im Vollbild statt der Zynthian-Oberfläche läuft, gibt es das WLAN jetzt hier:
**MENU → Gerät → WLAN und Netzwerk**. Die Zeile zeigt das aktuelle Netz, das Signal und die IP-Adresse.
Antippen öffnet die WLAN-Liste (BACK = zurück ins Menü):
- ganz oben **LAN** (ab 0.97): „LAN: verbunden · IP … · Mbit/s“ oder „kein Kabel“ – ändert sich von selbst, sobald ein
  Netzwerkkabel steckt oder gezogen wird; die Menü-Zeile zeigt dann vorn „LAN <IP>“. Eingerichtet wird das LAN von
  ZynSimple (verbindet von selbst, LAN vor WLAN, das WLAN bleibt verbunden);
- darunter: **verbunden mit …** und groß die **IP-Adresse** (am Handy geht `zynthian.local` oft nicht – nimm die Zahl);
- **↻ Suchen**, darunter die Netze in der Nähe: Signal-Balken, Schloss = Passwort nötig, **✓ gespeichert**, **● verbunden**.
  Gespeicherte stehen oben, dann nach Signal.
- Gespeichertes oder offenes Netz antippen = verbinden. Neues Netz mit Schloss = Passwort eingeben.

**Passwort:** es geht eine Bildschirm-Tastatur auf (QWERTZ, ab 0.95) – einfach mit dem Finger tippen. **⇧** = nächster
Buchstabe groß (zweimal schnell = Feststellen), **123** und **#+=** = Ziffern und Sonderzeichen, **⌫** löscht,
**✓ Verbinden** wird grün, sobald 8 Zeichen da sind; das Auge zeigt/verbirgt das Passwort. Ohne Finger: Regler 1 wählt
die Taste, Regler 2 (oder ▲/▼) die Reihe, **SEL** oder Regler drücken tippt sie, **←** löscht, **→** verbindet.

**Leichter am Handy:** Fernbedienung öffnen (`http://<IP>:8085`) → ganz unten **WLAN** → Netz wählen und das Passwort
mit der Handy-Tastatur eingeben. Das geht, wenn das Handy schon im selben Netz ist oder im Hotspot des Zynthian.

Gut zu wissen:
- Während verbunden wird, steht „verbindet …“ da; danach „verbunden ✓ IP …“ oder „Passwort falsch“ / „Netz nicht
  erreichbar“. Musik und Bedienung laufen dabei weiter.
- Klappt es nicht, geht der Zynthian von selbst zurück ins vorige Netz. Das gerade genutzte Netz wird nie gelöscht.
- Ein erfolgreich verbundenes Netz verbindet sich künftig von selbst, mit höchster Priorität, und gibt nach
  Fehlversuchen nicht auf.
- Passwörter landen nie im Protokoll. Firmen-Netze mit Anmeldung (802.1X) und alte WEP-Netze gehen nicht.
- Nach einem Wechsel ist die Fernbedienung nur noch im neuen Netz erreichbar, eventuell unter neuer Adresse.
## Neu in Version 0.92: Ruhebild „Teich mit Soundsystem“

Bleibt die Maschine eine Weile unberührt, zeigt sie eine Nacht am Teich: hinter dem Wasser eine Boxenwand über die ganze
Breite – in der Mitte ein riesiger Sub mit Topteil und Discokugel, ringsum verschieden hohe Stapel (bei jedem Start ein
wenig anders zusammengestellt), eingewachsen in Gras, Schilf und Efeu, mit Lichterkette, Topfpflanze, Kerze mit Falter und
ein paar Aufklebern. Vorn schwimmt die Ente aus dem Mischpult, am Rand sitzt ein Frosch, Glühwürmchen schweben.
- **Ohne Musik** schläft das Soundsystem (nur die kleine Bernstein-Lampe glimmt); Sterne funkeln, die Kerze flackert, der
  Frosch blinzelt und hüpft selten ins Wasser, die Ente taucht ab und zu den Kopf ein.
- **Mit Musik** richtet sich alles nach der echten Lautstärke: leise Musik lässt die Membranen nur zucken, laute pumpt sie
  im Takt; das Wasser kräuselt sich, die Lichterkette pulsiert, die Discokugel wirft Lichtpunkte, ab und zu treibt eine
  kleine Note zum Teich. Nie wild – es bleibt ein Ruhebild.
- **Tastenlicht:** ein weiches Licht wandert über die Tasten, die Nachbarn glimmen mit; bei Musik pulsiert es dezent im Takt.
- **Zurück:** die erste Taste, Reglerdrehung oder Berührung holt nur das Pult zurück und löst nichts aus (auch PLAY oder
  STOP nicht). Die Musik läuft dabei ungestört weiter.
- **Einstellen:** Menü → Anzeige → „Ruhebild nach“ (drehen): nie · 20 s · 45 s · 1½ min · 3 min. Standard 45 s – wie im Mischpult.
- Das Bild ist sparsam gebaut (Hintergrund einmal vorgezeichnet, etwa 10 Bilder je Sekunde) und darf auch im
  Auftritts-Modus laufen. Am Beamer (1280×720) wird es mitskaliert.

## Radio-Effekt gleich laut (ab 0.93)

- Der Stimm-Effekt **Radio** ist jetzt so laut wie der Satz ohne Effekt – egal wie stark der Effekt steht und wie laut der
  Satz eingepegelt ist. Vorher war er bei den seit 0.83 gleich laut gemachten Pads bis zu 8 dB lauter.
- Die Zerre im Radio klingt immer gleich (sie hängt nicht mehr davon ab, wie laut der Satz ist).
- **Tiefe Stimmen** verlieren im schmalen Radio-Band viel mehr als helle; das wird je Pad gemessen und ausgeglichen –
  eine tiefe Männerstimme ist im Radio nicht mehr 10 dB leiser.
- Damit sind die Tests wieder grün und alle Verbesserungen seit 0.83 (Arrangeur, Tempo-Ziel, keine Rufe von selbst, WLAN,
  Ruhebild …) kommen jetzt auch im Update-Kanal „Stabil“ an.

## Neu in Version 0.94: Die Gans im Ruhebild – und die Party

- **Die Gans sitzt am Teich.** Die herausgeputzte Gans aus dem Update-Bild (Zylinder, Goldkette, Plateau-Schuhe) sitzt
  im Ruhebild gemütlich am rechten Ufer, zurückgelehnt, die Beine ausgestreckt, die Sonnenbrille auf den Hut geschoben.
  Sie schaut in der Gegend herum (geradeaus, hinauf zum Mond, über die Schulter, döst ein bisschen) und blinzelt.
  Dazu raucht sie einen kleinen Joint: die Spitze glimmt, ab und zu nimmt sie einen Zug (die Glut leuchtet auf) und atmet
  ein paar Rauchkringel aus. **Menü → Anzeige → „Gans im Ruhebild“: mit Joint · ohne** (Standard: mit) – z. B. vor Publikum.
- **Party:** Wurde lange nichts gedrückt *und* läuft Musik, wird das Ruhebild zur Party: die ganze Boxenwand schallert –
  die Membranen pumpen kräftig im Takt, die Stapel wackeln leicht, der Riese schickt Druckringe, die Discokugel wirft
  viele Lichtpunkte bis aufs Wasser, die Lichterkette läuft im Takt, zwei Lichtkegel (Gold und Rosa) schwenken. Die Gans
  steht auf, hüpft in die Mitte und tanzt ihren Tanz aus dem Update-Bild. Fuchs und Hase kommen von links, Igel und
  Eichhörnchen von rechts und tanzen mit, eine Eule landet oben auf der äußersten Box und schlägt mit den Flügeln, der Frosch
  hüpft im Takt. Alles im Takt der Maschine und nach der echten Lautstärke.
- **Hört die Musik auf,** beruhigt sich die Szene in ein paar Sekunden: die Tiere gehen, die Gans setzt sich wieder hin
  (und raucht weiter). Startet die Musik wieder, geht die Party wieder los.
- *(Seit 1.50 kommt die Party sofort, sobald Musik läuft – siehe „Neu in Version 1.50“.)*
- **Einstellen (bis 1.49):** Menü → Anzeige → **„Party-Ruhebild nach“: nie · 2 min · 5 min · 10 min · 20 min** (Zeit ohne Eingabe,
  zählt nur, wenn Musik läuft; Standard 5 min). „Ruhebild nach“ bleibt wie bisher.
- **Ruhebild jetzt zeigen:** Menü → Anzeige → „Ruhebild jetzt zeigen“ zeigt es sofort. Läuft Musik, kommt gleich die
  Party, sonst das ruhige Bild (das danach wie gewohnt je nach Musik wechselt). Dasselbe gibt es als Hotkey: Menü →
  „Halte-Tasten F1–F4 belegen“ → „Ruhebild zeigen“ – es kommt beim Loslassen der Taste.
- **Zurück:** wie immer – die erste Taste, Reglerdrehung oder Berührung holt nur das Pult zurück und löst nichts aus,
  auch aus der Party. Beim nächsten Mal beginnt das Ruhebild wieder ruhig.
- **Tastenlicht in der Party:** ein kräftiges Lauflicht, genau im Takt – jeder Schlag eine Reihe weiter und eine Farbe
  weiter (Gold, Orange, Rosa, Rot, Gelb), auf dem Schlag blitzt die Reihe auf, auf der Eins alle kurz. Kein Blau.
- **Leistung:** Gans und Tiere sind fertige kleine Bildchen (je Haltung eines), die im ruhigen Bild nach und nach
  vorbereitet und dann nur noch verschoben werden; in der Party werden nur die Stapel neu aufgelegt, die gerade wackeln.
  Höchstens 12 Bilder je Sekunde, im Faden der Oberfläche – der Ton-Kern ist ein eigener Prozess und merkt nichts.
  Gemessen am Testrechner: etwa 2 ms je Bild (800×480) und 3 ms (1280×720); ein Ton-Test mit echtem Kern an JACK
  (`tests/ruhebild_ton_test.py`) zählt die Aussetzer ohne, mit ruhigem und mit Party-Ruhebild.

## Neu in Version 0.95: Bildschirm-Tastatur fürs WLAN-Passwort

- Statt der Zeichenwahl mit den Drehreglern geht beim Passwort eine **Bildschirm-Tastatur** auf: QWERTZ, fingergroße
  Tasten (gut 7 × 7 mm am Display, am Beamer mitskaliert), **⇧** (einmal = nächster Buchstabe groß, zweimal schnell =
  Feststellen), **123** und **#+=** für Ziffern und alle Sonderzeichen, die ein WLAN-Passwort haben darf, **⌫**,
  **Leertaste**, **✓ Verbinden** (grün ab 8 Zeichen) und das Auge. Die getippte Taste springt kurz hoch, wie am Handy.
- Die Drehregler bleiben als Zusatz: Regler 1 wählt die Taste (goldener Rand), Regler 2 oder ▲/▼ die Reihe, SEL oder
  Regler drücken tippt sie, ← löscht, → verbindet, Regler 2 drücken = Auge, BACK = zurück zur WLAN-Liste. Die Tasten
  leuchten passend (Tastenkarte), PLAY, STOP und F1–F4 wirken weiter.

## Melodien singen, Psycore trägt (ab 0.96)

- **Melodien der echten Instrumente** (Downtempo, Dub, Hip-Hop und jeder Wurf mit „Instrumente“ oder „Orchester“): sie laufen
  jetzt meist in Schritten statt wild zu springen, auf den Schlägen 1 und 3 stehen Akkordtöne, und ein **Rhythmus-Haken mit
  Synkopen** kehrt im zweiten Takt wieder. Der erste Takt fragt (endet offen), der zweite antwortet – mal mit gleichem Anfang
  und Schluss auf dem Grundton, mal als Sequenz eine Stufe tiefer, mal als Echo mit Pause. Mitsummbar statt zufällig.
- **Psycore:** die tragende Melodie wiederholt ihren Rhythmus im zweiten Takt und kommt dort zur Ruhe – sie bleibt im Ohr.
  Nur noch der **Gipfel** darf rasen, alle anderen Teile tragen mit langen Tönen (die Bauart „Lauf“ gibt es dort nicht mehr,
  dafür öfter „Erzähler“). Auch der zweite Hauptteil bekommt die Melodie in langen Tönen; düster und leer bleiben nur der
  erste Hauptteil und „Kick & Bass“.
- **Akkordfolgen je Genre:** Psy in Phrygisch/Hijaz reibt mit der kleinen Sekunde (bII), in harmonisch Moll zieht die
  Dur-Dominante zurück; Synthwave/Darkwave nehmen i–VI–III–VII und Verwandte (in Dur I–V–vi–IV); Downtempo in Dorisch i–IV,
  sonst weite Wege wie i–VI–iv–v.
- Acid-Linien springen etwas seltener wild – meist geht es zum näheren Ton.

## Neu in Version 0.98: Frage und Antwort, satteres Downtempo, Anschlag mit Leben

- **Frage und Antwort:** Wo die Melodie Luft holt (mindestens ein Viertel Pause), antwortet eine zweite Stimme – das
  Arpeggio oder der Stab mit den letzten Melodietönen rückwärts, leiser; oder der Bass mit einem Durchgangston zum
  nächsten Akkord. Nie auf einem Melodieton, höchstens eine Antwort je Takt, manchmal bleibt die Pause bewusst leer.
  Dub und Dub-Techno: der Skank bleibt der Puls, dort antwortet nur der Bass. Psycore bleibt luftig, der Gipfel bekommt nichts dazu.
- **Downtempo satter:** eine zweite Flächen-Schicht (derselbe Klang eine Oktave höher, leiser, auf der anderen Seite des
  Panoramas, unten ausgedünnt) macht das Bild breit, ohne den Bass zuzudecken. Die Fläche liegt bis zum nächsten Akkord,
  der Bass klingt länger und etwas dunkler – wärmer. Intro, Riddim und Outro bleiben schlank. (Die FX-Spur trägt bei
  Downtempo jetzt diese Schicht.)
- **Anschlag mit Leben – ohne Swing:** leise Ghost-Notes zwischen den Hi-Hats (nicht bei Psy, Psycore und Trap), bei
  Downtempo, Dub und Hip-Hop eine leise Snare nach dem Backbeat, die Eins jedes Takts minimal kräftiger, stur gleich
  laute Achtel-Hats (Synthwave/Darkwave) im Wechsel betont, vor jedem Musterende ein kleiner Schub in den Hats.
  Das Swing-Verhalten ist unverändert.

## Neu in Version 0.99: Ruhe fürs WLAN, sanfteres Speichern, genauere Ton-Fehlersuche

- **Solange eine Verbindung besteht (WLAN oder LAN), sucht nichts von selbst nach anderen Netzen und verbindet nichts
  von selbst.** Die WLAN-Seite zeigt beim Öffnen die Netze, die das Gerät schon kennt; der Funk sucht wirklich nur auf
  **↻ Suchen** (oder „Suchen“ am Handy) – oder wenn gar keine Verbindung besteht. Ein WLAN-Scan kann auf dem Pi
  (WLAN-Chip am selben Bus wie die Karte) Ton-Aussetzer machen. Der Wert „WLAN und Netzwerk“ im Menü fragt den
  Netzwerk-Dienst höchstens einmal pro Minute, sonst gilt der gemerkte Stand.
- **Speichern sanfter:** der Zwischenstand (`aktuell.json`) wird weiter alle paar Sekunden geschrieben, aber nur noch
  höchstens alle 30 s auf die Karte *gezwungen* (das dauerte auf der vollen Karte 2–6 s und hielt alle anderen
  Schreibzugriffe mit auf). Dazwischen schreibt der Kernel ihn von selbst binnen ~30 s. Beim Beenden, vor einem
  Programmwechsel und vor einem Update wird der letzte Stand immer sofort sicher gespeichert. Der Schreib-Faden läuft
  mit der niedrigsten Platten-Priorität.
- **Ton-Fehlersuche:** die „eng“-Zeile in `ton.log` sagt jetzt auch, wie spät der Ton-Rückruf drankam
  („Einstieg bis 90 % spät (4× nach der Blockmitte)“). Ist der Einstieg spät, der Block selbst aber kurz, liegt die
  Ursache eines Aussetzers *vor* der Tekk-Maschine (anderes Programm, System, Karte, WLAN) – nicht in ihrem Klang-Kern.
  Der „längste Block“ gilt jetzt für die ganze Zeit seit der letzten Zeile (vorher nur die letzten 5 s).

## Neu in Version 1.0: Die Gans sitzt näher am Teich

- **Die Gans im Ruhebild ist etwas größer (gut ein Viertel) und sitzt jetzt direkt am rechten Teichufer**, ein Stück
  weiter zur Mitte, die Plateau-Schuhe knapp am Wasserrand. Die Ente schwimmt vorn an ihr vorbei. Kopfhaltungen,
  Blinzeln, Rauchkringel und der Joint (Menü → Anzeige → „Gans im Ruhebild“: mit Joint · ohne) bleiben wie gehabt.
- **Party:** Sie hüpft wie bisher zur Mitte vor den Riesen und wird dabei passend kleiner (sie steht dort weiter
  hinten); hört die Musik auf, hüpft sie zurück, wächst wieder und setzt sich an ihren neuen Platz am Ufer.
- Der violette Hut der Gans ist eine Spur wärmer (mehr Pflaume als Lila) – damit nichts ins Bläuliche geht.

## Neu in Version 1.01: G wie Gans

- Der Goldanhänger der tanzenden Gans (Update-Bild und Party im Ruhebild) trägt jetzt ein großes **G** statt des T – und auch die sitzende Gans im Ruhebild hat jetzt ihr G am Anhänger.

## Neu in Version 1.02: Bluetooth

- **Musik zusätzlich über Bluetooth** – an einen Bluetooth-Lautsprecher, eine Anlage oder Kopfhörer. Menü → **Gerät** →
  **🎧 Bluetooth** (direkt unter „WLAN und Netzwerk“); der Wert in der Zeile zeigt, ob die Musik gerade auch dort läuft.
  Die eigentliche Arbeit macht ZynSimple (ab Version 10.0): alles, was an den Kabelausgang geht, kommt zusätzlich aufs
  Bluetooth-Gerät – auch in allen anderen Programmen. Ist ZynSimple älter, steht dort „Bluetooth: braucht ZynSimple 10.0“
  und die Zeile tut nichts (erst das Mischpult aktualisieren).
- **Die Bluetooth-Seite:** oben der Stand (Gerät, verbunden, Musik über Bluetooth an/aus), dann
  - **🔍 Geräte suchen** – sucht gut 8 s nach Geräten in der Nähe (Gerät vorher einschalten und in den Kopplungs-Modus
    bringen, meist die Bluetooth-Taste lange drücken),
  - **▶ Musik auch über Bluetooth** (verbindet mit dem zuletzt gewählten Gerät) bzw. **■ Trennen** (Musik nur noch über
    den Kabelausgang; das Gerät bleibt gemerkt),
  - **⚙ Bluetooth-Ton einrichten** – nur, solange die nötigen Pakete fehlen; einmalig, braucht Internet und ein paar
    Minuten, die Musik läuft dabei weiter. Im Auftritts-Modus wird nichts installiert, der Eintrag fehlt dann.
  - darunter die **Geräte**: antippen = koppeln und verbinden, danach geht die Musik auch dorthin. Gekoppelte Geräte
    stehen weiter unten noch einmal unter „vergessen“ – das braucht **zweimal Tippen** („Nochmal tippen = vergessen“).
- **Achtung Verzögerung:** Bluetooth hinkt etwa 0,2 s hinterher – zum Hören und für die Anlage gut, **zum Live-Spielen
  den Kabelausgang nehmen**.
- Alles läuft im Hintergrund mit Zeitgrenze (Suchen ~15 s, Verbinden bis 70 s, Einrichten bis 20 min); die Seite zeigt
  „sucht …“ bzw. „verbindet …“, die Oberfläche und der Ton warten nie. Während eines Dauertests ist Bluetooth gesperrt
  (wie das WLAN).
- **Tasten:** ▲ ▼ wählen, SEL tippt an (matt, solange etwas läuft), BACK zurück ins Menü auf die Bluetooth-Zeile,
  ← → sind aus. PLAY, STOP, F1–F4 und die Ebenen bleiben wie in jeder Liste in der Hand.

## Neu in Version 1.03: kein Hänger, wenn die Karte langsam ist

- Am 4.12. stand die Oberfläche kurz nach einem Update 6 s still und wurde vom Wächter neu gestartet: Gleichzeitig
  installierte ZynSimple sein Update, die SD-Karte brauchte 27 s für eine kleine Datei – und das Ruhebild wurde genau
  da zum ersten Mal von der Karte geladen, im Hauptfaden.
- Jetzt lädt ein Hintergrund-Faden gleich beim Start alles, was später gebraucht wird (Ruhebild, Gans, Waldtiere). Ist
  er noch nicht fertig, kommt das Ruhebild einfach einen Moment später.
- Auch die Wellenbilder der Pads werden im Hintergrund gelesen – die Oberfläche wartet nie auf die Karte.
- Updates installieren sich jetzt „leise“ (niedrigste Priorität beim Schreiben auf die Karte und bei der Rechenzeit) –
  läuft dabei Musik, merkt man davon nichts.

## Neu in Version 1.04: Handpan und MIDI-Thru

Bei einer Vorführung lösten die Töne der Handpan an der DIN-Buchse wahllos und viel zu laut die gerade gewählte Spur der
Maschine aus, und beim Synth am DIN-Ausgang (Streichfett) kam gar nichts an – Thru gab es nicht. Das ist jetzt anders:

- **Handpan nur mithören.** Gespielte Noten (Handpan, Keytar …) lösen keinen Klang der Maschine mehr aus. „Gehört“ zeigt
  die Töne weiter, „Tonart daraus“ und „Tonart folgt von selbst“ funktionieren wie bisher. Wer doch wieder mit der Handpan
  eine Spur spielen will: Menü → Mitspielen → „Gespielte Noten (Handpan, Keytar …) lösen einen Klang der Maschine aus“ auf „an“.
- **MIDI-Thru, Standard an.** Was an den MIDI-Eingängen ankommt (Note an/aus, Aftertouch, Regler, Programmwechsel,
  Pitchbend), geht unverändert an die Ausgänge weiter: Handpan an der DIN-Buchse → Synth am DIN-Ausgang, und auch an
  angeschlossene USB-Synths. Takt, Start/Stop und SysEx gehen nicht weiter (den Takt schickt die Maschine selbst, wenn
  eingestellt). Nie zurück an das Gerät, von dem es kam, und nie an ein Gerät, das selbst Noten spielt – so entstehen keine
  Schleifen. An der DIN-Buchse geht es gleich beim Lesen wieder hinaus, ohne Umweg über den Ton – so kurz wie möglich.
  Abschalten: Menü → Takt und MIDI → „MIDI-Thru“.
- **Die Tekk-Maschine schickt ihre Spuren nicht nach außen** (sonst landen sie zwischen den Handpan-Tönen auf dem Synth).
  „Noten der Maschine nach außen senden“ ist jetzt aus. Beim ersten Start von 1.04 wird das einmal umgestellt (dazu „nur mithören“); danach gilt, was man einstellt.
  Schaltet man es wieder ein, gehen die Spur-Noten trotzdem nie an ein USB-Gerät, das selbst Noten spielt (Handpan, Keytar,
  Controller – zählt, wenn in den letzten 5 Minuten Noten von dort kamen). Der Takt nach außen (Clock) bleibt, wie er war.
- **Vor dem Auftritt nachsehen (2 Sekunden):** Menü → „Takt und MIDI“ oder „Mitspielen“. Die Zeile „MIDI-Thru“ zeigt
  „an · zuletzt weitergeleitet: D3 vor 2 s“ – einmal die Handpan anschlagen, dann muss dort die Note stehen. Steht
  „noch nichts angekommen“, kommt an den Eingängen nichts an (Kabel, Handpan-MIDI). „DIN-Eingang“ zeigt, wie die Buchse
  gelesen wird: „DIN-Buchse direkt · 31250 Baud“ oder „über JACK“.
- Die DIN-Buchse läuft jetzt auch ohne das Overlay „midi-uart“ mit den richtigen 31250 Baud (vorher fiel sie still auf
  38400 zurück, weil `stty` 31250 nicht kennt). Welche Baudrate gilt, steht in der Zeile „DIN-Eingang“ und im Protokoll.
- Beim Start der Ton-Maschine gilt bis zum Eintreffen der Einstellungen ebenfalls: nur mithören, keine Noten nach außen.
- Running Status (Statusbyte nur einmal, wie es viele Geräte senden) wird richtig gelesen; was weitergeht, hat immer ein
  vollständiges Statusbyte, und Weitergeleitetes und eigene Nachrichten mischen sich nie mitten in einer Nachricht.

## Neu in Version 1.05: Was geht wirklich an die DIN-Buchse hinaus?

Am Streichfett kam auf der Bühne über die DIN-Buchse gar nichts an. Gründe, die im Code gefunden und behoben sind:

- **Falsche Baudrate.** Ohne das Overlay „midi-uart“ braucht die Buchse 31250 Baud. `stty` kennt diese Zahl nicht, und bis
  1.04 fiel die Maschine dann still auf 38400 Baud zurück – der Synth bekam nur Kauderwelsch. Jetzt wird 31250 direkt
  gesetzt (termios2); mit dem Overlay bleibt es bei 38400 (das Overlay macht daraus 31250 an der Buchse).
- **Ein Schreibfehler hielt den Ausgang für immer an.** Ging das Schreiben einmal schief, blieb der Schreib-Faden stehen,
  und bis zum Neustart ging nichts mehr hinaus. Jetzt wird die Buchse geschlossen, der Grund protokolliert und nach 2 s
  neu geöffnet.
- **Zwei Programme an einer Buchse.** Hat ein anderes Programm (z. B. ttymidi) die Buchse offen, teilen sich beide die
  Bytes zufällig – Noten kämen zerstückelt an. Die Maschine öffnet sie dann nicht selbst und zeigt, wer sie hat.
- Die Spuren der Maschine hatten außerdem keinen MIDI-Kanal (Spur → Ton → „MIDI-Kanal raus“ steht von Haus aus auf „aus“) –
  auch deshalb ging von ihr nichts hinaus. Für die Handpan am Synth ist das egal: das macht jetzt MIDI-Thru.

**Im Menü sehen (Takt und MIDI oder Mitspielen), Zeile „DIN-Buchse“:**
„DIN-Buchse direkt · 31250 Baud · zuletzt an DIN-Ausgang geschrieben vor 2 s“ – nach einem Handpan-Schlag muss dort eine
kleine Zahl stehen. „an den DIN-Ausgang noch nichts geschrieben“ heißt: es kam nichts an oder Thru ist aus. „belegt von …“
nennt das Programm, das die Buchse festhält; „über JACK“ heißt, ein anderes Programm (ttymidi) liest sie für alle.

## Neu in Version 1.06: die DIN-Buchse gehört der Tekk-Maschine

- Auf dem Zynthian liest immer der Dienst „ttymidi“ die DIN-Buchse mit. Zwei Leser an einer Buchse teilen sich die Bytes
  zufällig – Noten kamen zerstückelt an, am Ausgang ging nichts sauber hinaus. Ab ZynSimple 10.6 hält ZynSimple „ttymidi“
  an, solange die Tekk-Maschine (oder Barden Beats, DJ-Pult) vorne ist, und startet es für das Mischpult wieder.
- Die Tekk-Maschine schaut jetzt alle 3 s (statt 10 s), ob die Buchse frei ist – direkt nach dem Start dauert es also nur
  einen Moment, bis „DIN-Buchse direkt“ im Menü steht.

## Neu in Version 1.07: MIDI-Kanäle frei wählbar

Alle MIDI-Kanäle stehen im Menü (MENU) im Abschnitt **„Takt und MIDI“** – Zeile wählen, mit dem Drehregler oder
← / → drehen; der Wert gilt sofort und bleibt nach dem Neustart.

- **„MIDI-Thru: Kanal rein“** – „alle“ (Voreinstellung) oder Kanal 1–16: nur Nachrichten dieses Kanals werden
  weitergeleitet. Die Maschine selbst hört trotzdem alles (Gehört, Tonart).
- **„MIDI-Thru: Kanal raus“** – „wie gekommen“ (Voreinstellung) oder Kanal 1–16: beim Weiterleiten wird der Kanal auf
  diesen umgeschrieben (Note an/aus, CC, Pitchbend, Programm, Druck). Das geschieht ohne Umweg gleich beim Lesen, also
  ohne spürbare Verzögerung, und jede Nachricht geht mit vollständigem Statusbyte hinaus.
- Wird ein Kanal umgestellt, während eine Note klingt, geht ihr „Note aus“ trotzdem dorthin, wo ihr „Note an“ hinging –
  am Synth bleibt kein Ton hängen.
- Gilt für beide Wege: DIN-Buchse direkt (Handpan rein → Streichfett raus) und über JACK (USB-Geräte).
- Die Zeile „MIDI-Thru“ zeigt den Kanal mit: „an · zuletzt weitergeleitet: A3 (Kanal 1 → 5) vor 2 s“.
- **„Gespielte Noten: MIDI-Kanal“** (früher „MIDI-Kanal für gespielte Noten“) – worauf die Maschine selbst hört, „alle“
  oder 1–16. Unabhängig vom Thru.
- Die Kanäle der Spuren nach außen gibt es schon: Klang → Seite „Ton“ (Sample-Spuren) bzw. „Mix“ (Synth-Spuren) →
  „MIDI-Kanal raus“, aus oder 1–16 (dazu „Noten der Maschine nach außen senden“ einschalten).
- Takt (Clock, Start, Stop) hat keinen Kanal und geht wie bisher hinaus.

**Beispiel – Handpan auf Kanal 1, Streichfett hört auf Kanal 5:** MENU → „Takt und MIDI“ → „MIDI-Thru: Kanal rein“ auf
„Kanal 1“ (oder „alle“ lassen), „MIDI-Thru: Kanal raus“ auf „Kanal 5“. Nach einem Schlag auf die Handpan steht in der
Zeile „MIDI-Thru“: „(Kanal 1 → 5)“.

## Neu in Version 1.08: Mikro-Gain, Autotune zum Zuschalten, Aufnahmen selbst schneiden, eigene Pad-Bänke

Alles steht im MENU – Abschnitte **„Mikro auf die Pads“** und **„Eingang (Handpan, Mikrofon, Instrument)“**.

**Mikro-Gain** (wie in Barden Beats): für den Fall, dass vor dem Zynthian schon ein Lautstärkeregler sitzt (Mischer,
Interface) und das Mikro zu leise ankommt.
- MENU → Eingang → **„Mikro-Gain“**: −12 … +30 dB in 1-dB-Schritten (schnell gedreht 3 dB), Voreinstellung 0 dB. Gilt
  sofort und bleibt nach dem Neustart.
- Er sitzt gleich am Eingang, **vor allem anderen**: vor Autotune, Hall, Echo und dem Regler „Eingang“ (der bleibt die
  Lautstärke im Mix).
- Darunter **„Pegel am Eingang“**: Balken grün bis −12 dB, gelb bis −3 dB, rot darüber. Er zeigt den Pegel nach dem Gain –
  auch, wenn „Eingang“ zugedreht ist (so lässt sich einpegeln, ohne dass etwas zu hören ist).
- **Übersteuert** es, steht beim Gain „übersteuert!“, und oben kommt höchstens alle 8 s ein Hinweis: mit Gain über 0 dB
  „Mikro-Gain runter“, bei 0 dB „schon vor dem Zynthian zu laut – am Mischer/Interface leiser“. Über −1 dB wird weich
  begrenzt, damit auch +30 dB nie hart verzerren oder knallen.
- Aufnahmen für die Pads nehmen weiter den unveränderten Eingang (sie werden ohnehin auf gleiche Lautheit gebracht).

**Autotune zum Zuschalten:** MENU → Eingang → **„Autotune“** an/aus (antippen oder drehen). „An“ holt die zuletzt benutzte
Stärke zurück; die Stärke selbst ist die Zeile „Stimme stimmen“ darunter (bis gut 40 % weich und natürlich, 100 % hart =
Roboter). Korrigiert wird auf **Tonart und Leiter des Tracks** – folgt die Tonart der Handpan („Tonart folgt von selbst“),
folgt die Korrektur mit. Das läuft im Klang-Kern in Echtzeit (Tonhöhe per YIN, Verschiebung mit zwei überblendeten
Lese-Köpfen, rund 16 ms Verzögerung) – das gab es als „Stimme stimmen“ schon seit 0.67, neu ist der Schalter und der Hotkey.
- **Hotkey:** MENU → Anzeige → „Halte-Tasten F1–F4 belegen“ → **„Autotune hart (Robot, solange gehalten)“**: Taste halten =
  100 %, loslassen = wie vorher.
- Geprüft im Test: ein Sinus mit 445 Hz kommt in A-Moll als 440 Hz heraus.

**Aufnehmen und selbst schneiden:**
- Aufnehmen wie bisher: **● Aufnehmen** im MENU oder auf der Bühne, **REC halten + PLAY** – oder neu als Hotkey
  **„Mikro aufnehmen (solange gehalten)“** auf F1–F4: halten = aufnehmen, loslassen = fertig.
- **„Aufnehmen von“**: Mikro / Eingang (wie bisher) oder **Gesamt-Ausgang** (was die Maschine gerade spielt).
- **„Aufnahme auf die Pads“** hat eine dritte Art: **„selbst schneiden“**. Dann geht nach der Aufnahme der **Schnitt** auf.
  Egal, welche Art eingestellt ist: **„Letzte Aufnahme schneiden ▸“** öffnet die letzte Aufnahme jederzeit im Schnitt.
- **Der Schnitt:** oben das Wellenbild (grün = Anfang, rot = Ende; antippen oder ziehen setzt die nähere Marke). Die Stille
  vorn und hinten ist schon weg. Die Drehregler sind hier fest belegt: **Regler 1 = Anfang**, **Regler 2 = Ende** (10 ms je
  Raste, schnell gedreht 50 ms), **Regler 3 = Pad** (1–8; „frei“ oder „ersetzt …“), **Regler 4 = Bank** (eigene Bänke oder
  „+ neue Bank“). Zeilen: **▶ Vorhören**, **Stille vorn und hinten abschneiden**, **✓ Auf das Pad legen**, „Zerteilen wie
  bisher“, „Verwerfen“. BACK = zurück ohne Speichern.
- Gespeichert wird als WAV im Daten-Ordner (`samples/mikro/…`, nie im Programm-Ordner), Brummen und Trittschall gefiltert,
  weich ein- und ausgeblendet und gemessen wie alle Pad-Klänge – so steht der neue Pad gleich laut wie die anderen und
  folgt der Tonart. Lag auf dem Pad schon etwas, wandert das in den Ordner `papierkorb`.

**Eigene Pad-Bänke:**
- **„Neue leere Bank anlegen“** – den Namen würfelt die Maschine („Rostige Säge“, „Rauchige Stimme“ …), keine Texteingabe.
- Ist eine eigene Bank gewählt: **„Bank … umbenennen“** gibt ihr einen neuen Würfel-Namen (die Pads bleiben drauf), und
  **„Bank … löschen“** braucht **nochmal tippen** (innerhalb von 4 s) – sie wandert in den Papierkorb,
  „Gelöschte Aufnahme-Bank zurückholen“ holt sie wieder.
- Eigene Bänke stehen bei den Pad-Bänken wie die mitgelieferten (● vorn, Reiter „● Eigene“). Updates fassen sie nie an.
- Während des Dauertests sind Speichern, Anlegen, Umbenennen und Löschen gesperrt.

## Neu in Version 1.09: Eingreifen während des Übergangs, Variation startet die Musik

- **Während des Würfel-Übergangs eingreifen:** Lautstärken, Stumm, Solo, Klang, Filter, Effekte, Tempo, Tonart und die
  Variation lassen sich schon ändern, während der neue Track noch hereinkommt – und am Ende des Übergangs springt nichts
  mehr zurück. Was der Übergang selbst blendet (Lautstärke, Filter, Hall …), läuft relativ zu deinem Wert weiter:
  drehst du eine Spur leiser, kommt sie leiser herein. Stellst du das Tempo selbst, gleitet es nicht mehr zum Würfel-Tempo.
  Gehaltene Live-Effekte (Tauchen, Zerre, Strudel, Hall- und Echo-Wurf, Oktave hoch, Break, Aufbau, Stotter) bleiben auch
  über das Ende des Übergangs gehalten. Eine mitten im Übergang gewählte Variation bleibt danach stehen.
- **Variation antippen startet die Musik:** steht die Musik, startet ein Tipp auf eine Variation (Spielen-, Live-, Muster-Fenster,
  ZS3 + Nummer, Handy) sofort genau diese Variation. Läuft sie, wechselt sie wie bisher im Takt.
- **Play beginnt bei der gewählten Variation:** wer eine Variation wählt (auch mit Pfeilen oder Regler, die nur vormerken)
  und dann Play drückt, hört genau diese – nicht mehr den Anfang der Kette. Ist „Lied“ an, läuft die Kette ab der Stelle
  dieser Variation weiter; steht sie gar nicht in der Kette, spielt sie einmal, dann folgt das nächste Ketten-Element
  (das erste mit einer höheren Variation). **Zurück zum Ketten-Anfang: zweimal STOP** (innerhalb von 1,5 Sekunden).
- Die Handy-Fernbedienung verhält sich genauso (Muster antippen, Start, Stop).

## Neu in Version 1.10: Mastering – klingt wie fertig produziert

Die Summe läuft jetzt durch eine **Mastering-Kette** im Klang-Kern, wie sie ein fertig gemastertes Stück bekommt. Was man hört:
**Bass und Kick sitzen fester und tragen**, der Bass ist durch zusätzliche Obertöne auch auf kleinen Boxen und am Handy zu
hören, Melodien und Flächen stehen breiter und klarer darüber (die Kick schiebt Bass und Musik ganz leicht zur Seite), oben
ist mehr „Luft“, und alles klebt zusammen, ohne zu pumpen. Die Lautstärke bleibt von Track zu Track und von Stil zu Stil
gleich – kein Track ist plötzlich viel lauter oder leiser als der vorige.

**Einstellen:** MENU → **„Mastering – klingt wie fertig produziert“** (gleich unter „Andere Programme“):
- **Mastering** an/aus (antippen oder drehen) – Standard: **an**. Das Umschalten blendet weich über, nichts knackt.
- **Lautheit:** **Auftritt −12 LUFS** (Standard) · **Zuhause −14** (wie Streaming-Dienste) · **Club −9** (laut und dicht).
- **Wärme** (drehen): mehr Band-Sättigung, mehr Bass-Obertöne, etwas weichere Höhen.
- **Breite** (drehen): Stereo-Breite über 200 Hz. Der Bass bleibt immer mono (unter 120 Hz) – wichtig für PA und Club.
- **Profil:** „automatisch“ nimmt das Profil des Stils (z. B. Dub warm mit viel Band und weitem Raum, Psycore/Dark Psy straff
  mit kräftigem Kick-Ducking und hellen Höhen, Downtempo satt und weich, Hi-Tech/Hardtekk hart und laut, Ambient-Techno und
  Dub-Techno ohne Ducking). Drehen wählt ein festes Profil. Beim Würfeln in einen anderen Stil gleitet der Klang über ein
  paar Sekunden ins neue Profil – kein Sprung.
- **Jetzt:** Lautheit (LUFS, letzte 3 s), höchste Spitze, wie viel Kleber und Begrenzer gerade regeln.
- Klein in der **Mischer-Ansicht** unter „Summe“: Lautheit und Regelung. Auf dem **Handy** (Fernbedienung) gibt es dieselben
  Schalter: an/aus, Lautheit, Wärme, Breite.

**Am Band-Mischer: Profil „Auftritt“ (−12 LUFS) lassen.** Das ist mit Absicht etwas leiser als ohne Mastering (bisher lief
die Summe bei rund −8 LUFS fast am Anschlag) – so bleibt am externen Mischer Reserve, nichts verzerrt im Kanalzug, und die
Spitzen liegen sicher unter −1 dBTP. Den Kanal am Mischer einmal etwas höher ziehen, fertig. „Club −9“ nur, wenn die
Tekk-Maschine allein direkt an der Anlage hängt.

Die Kette (für Neugierige): Bus-Gruppen Drums · Bass · Musik · FX (Bass unter 120 Hz mono, leichtes Ducking durch die Kick)
→ EQ (Schutz-Hochpass 27 Hz, Low-Shelf, Kerbe gegen Matsch bei 300 Hz, Luft bei 10 kHz) → Kleber (RMS-Bus-Kompressor 2 : 1,
wenige dB) → drei Bänder (Linkwitz-Riley-Weiche bei 180 Hz und 3 kHz) mit eigener Dynamik → Band/Röhre (zweifach
überabgetastet) → Stereo-Breite (M/S) → Begrenzer mit 1,5 ms Vorschau, Decke −1 dBTP → langsame Lautheits-Regelung (misst
nach EBU R128). Rund 2 ms Laufzeit, immer gleich. Wird die Rechenlast hoch (über 65 %), schaltet die Maschine von selbst auf
eine einfachere Stufe (ohne Überabtastung und ohne drei Bänder) und nach 30 s Ruhe wieder zurück – auch das blendet über.

## Neu in Version 1.11: Begrenzer mit echter True-Peak-Erkennung

Der Mastering-Begrenzer schätzt die Spitzen zwischen den Abtastwerten jetzt genauer (vierfach überabgetastet, 16 Abgriffe je
Phase) und hat mehr Reserve: Decke −1,4 dBTP. Gemessen über alle 18 Stile mit je 5 Würfen bei „Club −9“: höchstens −1,3 dBTP.
Er sitzt jetzt hinter dem Ein-/Ausschalten – auch ausgeschaltet und beim Umschalten bleibt alles unter −1 dBTP. Ganz oben
(über 20 kHz) wird vor dem Begrenzer sanft abgeschnitten; das hört man nicht, es verhindert aber falsch geschätzte Spitzen.

## Neu in Version 1.12: Genres mit eigener Handschrift, Dub neu

Jeder Würfel-Stil hat jetzt ein Profil: was ihn sofort erkennbar macht (Pflicht), was er nie tut (Verbote) und eigene
Würfelregeln. Keine Würfel-Art (Instrumente, Orchester, Verträumt …) und keine Bauart nimmt einem Stil mehr sein
Erkennungszeichen. Alles im Einzelnen: [GENRES.md](GENRES.md).

**Dub – von Grund auf neu.** Ein Riddim und ein Mischpult, das ihn zerlegt:

- je Wurf eine Spielart: **One Drop** (die Eins bleibt leer, Kick und Rim auf der Drei), **Rockers** (Kick auf Eins und
  Drei) oder **Steppers** (Kick auf jeder Viertel) – die Rim schlägt immer auf der Drei, 66–80 BPM;
- der **Bass ist die Leitstimme**: tief, rund, trocken, eine zweitaktige Figur mit Pausen;
- **Skank** auf Zwei und Vier (oder auf jedem „und“), dazu die **Orgel-Bubble**; **Melodica oder Bläser** sparsam;
- das **Mischpult spielt mit**: Echo-Würfe auf Skank, Rim und Melodica, Federhall-Schläge, Echo-Fahnen, Filterfahrten,
  Sirene und Feder am Ende der Phrasen;
- die Variationen heißen und klingen wie **Dub-Versionen**: Riddim, Vokal, Version (der Skank fällt heraus und kommt im Echo
  wieder), Version 2 (ohne Kick), **Echo-Loch** (alles bricht weg, nur die Echo-Fahne klingt), Hall-Fahne, Drum & Bass,
  Filter-Fahrt; neue Liedform „**Platte und Version**“ (erst die Platte mit Melodie, dann die zerlegte B-Seite).

**Die anderen Stile, was man hört:**

- **Tekk** hüpft immer (Kick mit Vorschlägen), **Hardtekk** stampft gerade mit verzerrter Kick; beide spielen einen rauen
  Rechteck-Lead statt der Quietsch-Linie.
- **Techno** (128–136): tiefer Off-Beat-Bass, der nachklingt („Rumpeln“), eine trockene Sequenz ohne Gleiten.
- **Acid** (136–144): die 303 ist immer da und gleitet – Instrumente kommen auf die Akkord-Spur.
- **Psy-Bounce** (146–152): eigener Bounce-Bass „K–B–B“ und Psy-Effekt; **Psytrance** (140–146) rollt KBBB und ist heller,
  **Dark Psy** (150–164) bleibt immer in dunklen Tonleitern.
- **Synthwave** (86–108): Oktav-Bass, nie dunkle Tonleitern; **Darkwave** (112–132): sturer Achtel-Bass, nie Dur.
- **Dubstep**: immer der Wobble-Bass, keine Hat-Wirbel mehr (die gehören dem Trap).
- **Ambient-Techno**: die Flächen liegen immer lang, nichts kratzt. **Glitch-Hop**: Snare-Stotter in jedem vollen Teil.
- **Für alle:** Melodien bleiben ein Motiv mit klarer Kontur (ein wilder Sprung wird eine Oktave näher geklappt), nie zwei
  dichte Leadstimmen im selben Register; der Bass ist trocken und mittig (kein Hall, kein Echo auf dem Sub) und bekommt Sub
  und etwas Sättigung, damit man ihn auch auf kleinen Boxen hört; Synth-Melodien klingen breiter.
- Jeder Stil nennt im Feld `mastering` sein Mastering-Profil (Dub, Straff, Hart, Satt, Weit, Welle, Beat, Druck) – die Summen-Kette (ab 1.10) liest es.

Ein Test würfelt je Stil 40 Tracks und prüft, dass ein einfacher Klassifikator den Stil zu mindestens 90 % erkennt (gemessen:
99 %, vorher 88 %), jede Pflicht in 95 % der Würfe gilt und kein Verbot je gebrochen wird. Messen am eigenen Rechner:
`python3 werkzeug/genre_messen.py` (Unterscheidbarkeit) und `python3 werkzeug/genre_klang.py` (Bass-Fülle am echten Klang).

## Neu in Version 1.13: Speichern und Laden ändert nichts mehr

Ein Schritt, den man im Raster mit **SEL** setzte (statt das Feld anzutippen), bekam bisher nur 6 von 7 Werten – der
Versatz (Fein-Seite, „früher/später“) fehlte. Auf einer Drum-Spur ging dabei außerdem der Versatz der Vorgabe verloren,
während Antippen ihn übernahm. Zu hören war das nicht (der Klang-Kern ergänzt fehlende Werte mit 0), aber nach Speichern
und Laden sah das Projekt anders aus als vorher. Jetzt entsteht jeder neue Schritt an einer Stelle mit allen 7 Werten,
SEL und Antippen setzen genau denselben Schritt, und kein kurzer Schritt kommt mehr ins Projekt.

Verloren ging nichts, was man hört oder eingestellt hat: Mastering-Einstellungen, Pad-Bänke, das Feld `mastering` des
Stils, Variationen, Kette, Akkorde, Szenen und Regler-Bewegungen kommen beim Laden vollständig zurück. Die von Hand
gewählte Start-Variation gilt (wie bisher gewollt) nur bis zum nächsten Track und wird nicht gespeichert.

Neuer Test `tests/rundlauf_test.py` (läuft bei jedem Hochladen): würfelt Projekte aller Stile und Würfel-Arten, bearbeitet
die Hälfte wie am Gerät (Variationen, Fein-Werte, Kette, Akkorde, Szenen, Bewegungen), speichert, lädt, speichert nochmal
und vergleicht alles. Der Zufallstest vergleicht beim Speichern jetzt das ganze Projekt, nicht nur die Muster.

## Neu in Version 1.14: Variationen – sofort spielen, Play-Start im Blick, Einbauen in die Kette

Drei neue Zeilen im Menü, Abschnitt **„Wiedergabe: Variationen“** (direkt unter „Takt und MIDI“). Drehen oder antippen
ändert den Wert, er gilt sofort und bleibt gespeichert.

| Zeile | Werte (Standard fett) | was passiert |
|---|---|---|
| Variation antippen | **spielt sofort** · nur wählen | Steht die Musik, startet ein Tipp auf eine Variation sie ohne Wartezeit und ohne Vorzähler. Mit „nur wählen“ bleibt es still – das nächste Play beginnt dort. |
| Wechsel bei laufender Musik | sofort · nächster Schlag · **nächster Takt** · Ende der Phrase | Wann eine angetippte Variation bei laufender Musik übernimmt. „sofort“ springt beim nächsten Sechzehntel und bleibt an derselben Stelle im Takt (phasenrichtig, nichts wird abgeschnitten, kein Knacks); „nächster Schlag“ ebenso auf der nächsten Viertel; „Ende der Phrase“ ist das alte Verhalten (Ende des Musters, höchstens zwei Takte). Die Lied-Kette selbst wechselt immer am Ende der Phrase. |
| Variation außerhalb der Kette | **einbauen** · Kette ab hier neu würfeln · einmal spielen | Was mit einer angetippten Variation passiert, die (bei „Kette: an“) nicht in der Lied-Kette steht – siehe unten. |
| Play startet bei | (Anzeige) | welche Variation das nächste Play spielt |

**Play beginnt genau bei der gewählten Variation** – egal ob PLAY-Taste, Start-Knopf im Bild, Handy, nach Stop, nach dem
Laden eines Projekts oder nach dem Würfeln. Solange die Musik steht, zeigt das Bild das an: oben neben dem Musternamen
steht **„▶ startet hier“**, und die Variation ist im Spielen-, Bühnen- und Raster-Fenster grün umrandet mit einem kleinen
▶ (auch auf der Handy-Seite). Die gewählte Start-Variation wird jetzt **mit dem Projekt gespeichert** (Feld `start_var`):
lädt man es, beginnt Play wieder dort. Zweimal STOP stellt wie bisher auf den Anfang der Kette zurück.

**Takt von außen (TR-8S):** Play – auch über eine angetippte Variation – setzt am nächsten Taktanfang der fremden Clock ein
(gezählt ab ihrem Start). Bis dahin blinkt oben **„wartet auf Takt“**. Hat die Maschine den Start der fremden Clock nicht
mitbekommen, setzt sie beim nächsten Clock-Schritt ein. Startet die TR-8S selbst, läuft die Maschine wie bisher sofort mit.

**Variation außerhalb der Kette**
- **einbauen** (Standard): Die Variation wird in die Kette eingefügt. Läuft die Musik, kommt sie direkt hinter die gerade
  gespielte Stelle – danach geht es mit dem alten Rest weiter. Steht die Musik mitten im Lied, kommt sie vor die Stelle, an
  der Play weitermacht. Sonst sucht die Maschine die Stelle, deren Energie am besten passt (zwischen zwei Teilen, deren
  mittlere Stärke der Variation am nächsten ist – Intro 1 … Gipfel 4; nie vor das Intro, nie hinter das Outro). Sie läuft
  so oft wie andere Teile derselben Rolle. Ist die Kette schon 24 Einträge lang, ersetzt sie statt dessen den ähnlichsten
  Teil in der Nähe (gleiche Rolle, ähnliche Stärke).
- **Kette ab hier neu würfeln:** Der Anfang bis hierher bleibt, dann kommt diese Variation, dahinter ein neuer Rest nach den
  Ketten-Regeln des Stils (Liedform, Aufbau und Break nur einmal, Längen in Phrasen) – er setzt an der Stelle an, die zur
  Rolle der Variation passt.
- **einmal spielen:** wie bisher – sie läuft einmal, dann folgt das nächste Ketten-Element.

Nach „einbauen“ und „neu würfeln“ steht oben kurz ein Hinweis, z. B. „B4 in Kette eingebaut ↶“. **Hinweis antippen = rückgängig**
(die Kette ist wieder wie vorher); auch das normale Rückgängig (Menü, ALT + BACK) holt die alte Kette zurück. Läuft die
Musik und ist die Kette an, macht die Kette nach einer angetippten Variation jetzt immer von deren Stelle aus weiter
(vorher hielt sie an).

Neuer Test `tests/variation_test.py`: Wechsel-Arten im Klang-Kern (auf den Schritt genau), Clock von außen (Warten auf den
Taktanfang, Start von außen), alle Einstellungen im Stand und laufend, Play auf allen Wegen, Speichern/Laden der
Start-Variation, Einbauen/Neu/Einmal mit Rückgängig und ein Zufallstest.
## Neu in Version 1.15: Klingt wie ein fertiges Lied

Ein gewürfelter Track läuft jetzt wie ein fertiges Stück: mit Teilen, die sich aufbauen und entladen, mit Fills an den
Phrasengrenzen, mit Übergängen zwischen den Teilen und mit Klängen, die innerhalb eines Teils langsam wandern. Alles im
Einzelnen (je Stil): [GENRES.md](GENRES.md), Abschnitt „Für alle Stile: wie ein fertiges Lied“.

**Was man hört:**

- **Zwei Takte mit Plan.** Jede Variation ist zwei Takte lang, und der zweite antwortet dem ersten: die Melodie fragt im ersten
  Takt (endet offen) und schließt im zweiten (Grundton oder Terz), der Bass nimmt am Ende einen Durchgang zum Grundton, die
  Trommeln setzen am Ende von Takt 2 eine kleine Abwandlung (Ghost-Snare, offene Hat, Kick-Vorschlag). Techno bleibt dabei
  minimal, Psy lässt den Bass rollen und wandelt Lead und Effekte ab, im Dub gehört der zweite Takt dem Echo.
  Im Raster stehen die zwei Takte auf zwei Seiten zu je 16 Schritten: der Knopf „T 1/2“ links oben blättert (antippen), beim
  Spielen läuft die Seite mit („Raster läuft bei langen Mustern mit“).
- **Fills** an den Phrasengrenzen: kleine (ein Schlag) alle 4 Takte, größere alle 8, große alle 16 (Psy, Techno, Dub-Techno,
  Ambient-Techno, Dubstep: 8/16/32) – Snare-Wirbel, Snare-Rolls, Tom-Läufe, Pausen vor dem Einsatz, Kick-Aussetzer, Becken auf
  die Eins, Rückwärts-Becken, im Dub Echo-Würfe und Rim-Läufe, im Glitch-Hop Stotter. Je Stil ein eigener Vorrat, nie zweimal
  derselbe hintereinander. Sie spielen nur mit – die gespeicherte Variation bleibt, wie sie ist (auch beim Speichern).
- **Liedformen mit Spannungskurve:** Intro, Aufbau, Drop, Breakdown, zweiter Aufbau, zweiter Drop, Outro – oder Strophe,
  Refrain, Bridge (Downtempo, Synthwave, Darkwave), Strophe und Hook (Hip-Hop), Platte und Version (Dub), Build-Drop-Switch
  (Dubstep), Flächen-Aufbau ohne harten Drop (Ambient-Techno), Doppel-Drop (Psy). Teile von 8, 16 oder 32 Takten; je Stil vier
  oder fünf Formen. Die Würfel-Art (Stimmung) wählt mit und dehnt die Teile (Verträumt: lange Intros und Breakdowns, Wild: kurze
  Intros, lange Drops). Dieselbe Form kommt nicht zweimal hintereinander.
- **Oben in der Statusleiste** steht, welcher Teil gerade läuft und was kommt: „Aufbau 2/4“ und darunter „Drop in 8 Takten“
  (die Zahl zählt Phrasen zu vier Takten). Nur, wenn „Lied“ an ist.
- **Übergänge zwischen den Teilen:** in den Drop Riser, Rauschfahne und Snare-Build mit steigender Dichte, der Filter öffnet
  über den ganzen Aufbau, ein Atemzug Stille, dann der Einschlag; in den Breakdown Hall-Fahne, Rauschfahne abwärts oder
  Bandstopp; dazu Rückwärts-Becken und Becken. Alles wird im Klang-Kern gerechnet (keine Aufnahmen, keine Stimmen) und läuft
  durch das Mastering – der Begrenzer hält die Decke.
- **Langsame Entwicklung:** innerhalb eines Teils wandern über 8–32 Takte Filter, Hall und Echo, die Becken und die Percussion
  kommen nach und nach, Flächen werden lauter oder leiser, die Becken wandern im Panorama, die Resonanz steigt im Aufbau.
  Kick und Bass bleiben unberührt. **Eingreifen geht immer:** die Entwicklung ist ein Versatz auf deinen Regler – drehst du den
  Filter oder den Hall einer Spur, ist das die neue Grundlage, nichts springt zurück.
- **Gehaltene Melodien:** im Breakdown und in den ruhigen Teilen singt die Melodie lange Töne über zwei bis acht Schläge, mit
  Haltebögen über die Taktgrenze, gebunden (Synths gleiten), mit längerem Ausklang und einem Filter, der langsam öffnet – der
  Drop bleibt rhythmisch. Besonders bei Ambient-Techno, Downtempo, Dub-Techno, in Psy-Breakdowns und Synthwave-Refrains.
  Manchmal spielt darunter eine Gegenmelodie aus kurzen Tönen. Neuer Regler im Klang-Fenster (Synth, letzte Seite „Hülle“):
  **Filter-Anstieg** – wie langsam die Filter-Hüllkurve öffnet (sofort … 1,6 s).

**Einstellen:** MENU → „Klingt wie ein fertiges Lied“ (gleich unter dem Mastering). Drehen oder antippen schaltet weiter,
es gilt sofort:

| Zeile | Werte | Standard |
|---|---|---|
| Fills an den Phrasengrenzen | aus · selten · normal · oft | **normal** |
| Fill-Größe | klein · gemischt · groß | **gemischt** |
| Übergänge zwischen Liedteilen | aus · dezent · normal · viel | **normal** |
| Entwicklung innerhalb der Teile | aus · sanft · stark | **sanft** |

Fills spielen auch, wenn du eine Variation in der Schleife laufen lässt (ohne „Lied“); Übergänge, Entwicklung und die
Anzeige gibt es nur mit „Lied“ (die Kette weiß, welcher Teil läuft). Während eines Würfel-Übergangs ruht die Regie. Sind
die Übergänge an, übernehmen sie die alten „Akzente in der Lied-Kette“.

Gemessen (`tests/lied_test.py`, bei jedem Hochladen): Anteil der Phrasengrenzen mit Fill (selten ≈ 10 %, normal ≈ 50 %,
oft ≈ 75 %), nie zweimal derselbe Fill, die Energie jeder Form Takt für Takt (steigt im Aufbau, fällt im Breakdown), der zweite
Takt antwortet (anders, aber verwandt), Anteil gehaltener Töne, Begrenzer mit allen Übergängen unter −1 dBTP, Rechenlast.
Hörproben eines ganzen Lieds: `python3 werkzeug/lied_hoerprobe.py [Ordner] [Sekunden] [Stile]`.

Für die Handy-Fassung und für „Kette ab hier neu“: `generator.liedform(stil, stimmung, ab_position, projekt=…)` schreibt eine
Liedform aus (Kette, Wiederholungen, zu jedem Eintrag sein Teil, die Teile mit Rolle und Energie); ab `ab_position` geht es mit
einer neu gewürfelten Form weiter, davor bleibt alles. Die Regie (`regie.py`) ist reine Logik ohne Bildschirm.

## Neu in Version 1.16: Würfel, Play und Stop im Ruhebild

Im Ruhebild („Teich mit Soundsystem“, auch in der Party) stehen jetzt drei kleine Flächen in den Glut-Farben: **Play und
Stop oben links, der Würfel oben rechts**. Sie wirken, **ohne das Ruhebild zu beenden** – die Animation läuft weiter:
- **Würfel** antippen würfelt einen neuen Track wie der Würfel-Knopf (läuft die Musik, mit dem üblichen Übergang). Der Würfel
  dreht sich und leuchtet kurz auf; ein schneller zweiter Tipp innerhalb einer Sekunde würfelt nicht noch einmal.
- **Play** startet die Musik (bei der Variation, die „▶ startet hier“ zeigte), **Stop** hält sie an. Was gerade nichts tun
  würde, ist gedimmt: Play, solange Musik läuft, Stop, solange sie steht.
- Die drei Flächen sind auch zu sehen, wenn keine Musik läuft – so kann man aus dem Ruhebild heraus loslegen.

Alles andere bleibt: ein Tipp irgendwo sonst, jede Taste und jeder Drehregler holen wie bisher nur das Pult zurück (die
Tasten leuchten im Ruhebild weiter über karte()).

## Neu in Version 1.17: gemeinsame Bibliothek, EIN MIDI-Weg, Bühnen-Check, REC 5 s halten

Die Tekk-Maschine nutzt jetzt die gemeinsame Bibliothek aller Zynthian-Apps (**zyngemeinsam**, API 2, kommt mit ZynSimple).
Was dort verbessert wird, gilt sofort in jedem Programm. Eine Ersatzkopie (Stand ZynSimple 10.89) liegt bei; geladen wird
immer die neuere der beiden. Fehlt die Bibliothek oder ist sie zu alt, läuft alles auf dem eigenen Weg wie bis 1.16 weiter.
Welche gilt: MENU → „Takt und MIDI“ → „Gemeinsame Bibliothek“.

**EIN MIDI-Weg für alle Programme.** Takt-Quelle, Thru (Handpan → Streichfett), Kanal rein, Kanal raus und die Kanäle der
Geräte stehen in einer Datei (`/zynthian/zynthian-my-data/midi-weg.json`) – stellt man sie hier um, gilt das auch im Mischpult,
in Barden Beats und Bard Hero, und umgekehrt. Beim ersten Start werden die bisherigen Einstellungen einmal übernommen.
- MENU → **„Takt und MIDI“**: die Zeilen des MIDI-Wegs („Takt kommt von“, „Thru Handpan → Streichfett“, „Thru Handpan: Kanal rein“,
  „Streichfett: Kanal raus“, Kanal je Gerät mit „erkennt beim ersten Ton“, „… spielt in der App mit“). Die alten Zeilen
  „MIDI-Thru“, „Kanal rein“, „Kanal raus“ und „Takt nach außen senden“ sind weg.
- **Takt:** „extern“ = die Maschine folgt der Clock (Slave, EXT), „dieser App“ = sie führt und schickt Clock/Start/Stop (Master),
  „aus“ = eigener Takt ohne Senden. **Keine Taste schaltet die Takt-Quelle um** – nur das Menü, die Seite MIDI-Weg und der
  Bühnen-Check (auch der Knopf „Takt“ auf „Mehr“ öffnet jetzt die Seite MIDI-Weg).
- Note aus nimmt weiter immer den Weg seines Note an (kein hängender Ton am Synth beim Umstellen).
- Die DIN-Buchse liest jetzt der gemeinsame **DinLeser** (Geschwindigkeit: mit Overlay 38400 = 31250 an der Buchse, sonst echte
  31250 – nie still falsch; wartet, solange ttymidi die Buchse hat; öffnet nach Fehlern neu). Gemessen: das Thru ist genauso
  schnell wie vorher (am Pseudo-Terminal 0,61 ms gegen 0,61 ms, `tests/midi_gemeinsam_test.py`).

**Die Leiste oben** ist dieselbe wie in jeder App (52 statt 40 px – der Inhalt rückt ein Stück nach unten, unten sind die
Fenster-Knöpfe flacher):

| Feld | zeigt | antippen |
|---|---|---|
| ▶ / ■ | läuft / steht; roter Punkt = Aufnahme läuft | Start/Stop |
| Tempo | BPM (bei Clock von außen das gemessene) | Tempo tippen |
| Takt | „App führt“ (gold) · „TR-8S · Takt kommt“ (grün) · „TR-8S? · kein Takt!“ (rot) | Seite MIDI-Weg |
| MIDI | ● Handpan → ● Streichfett: grün = eben gespielt, gold = vor Kurzem, rot = gespielt, aber am Ziel kam nichts an | Seite MIDI-Weg |
| Tonart | Tonart groß, darunter der Name des Wurfs | Wurfkarte |
| Variation | „A3 ▶ startet hier“ / „A3 → B1“, darunter der Lied-Teil („Aufbau 2/4 · Drop in 8 Takten“), der Übergang oder die Takt-Punkte | – |
| Ton | Pegel als Balken, darunter die Lautheit des Masterings (LUFS) oder die Aussetzer. **Ton weg: „KEIN TON“ groß und rot** | Mischer |
| Last | CPU in % und Temperatur | – |
| Schloss | Auftritts-Modus (violett = an) | sagt, wo man ihn schaltet |

**MIXER nochmal = Bühnen-Check, nochmal = MIDI-Weg, nochmal = Mischer.**
- **Bühnen-Check** prüft die ganze Kette echt am Gerät und startet beim Öffnen von selbst: Handpan kommt an (schlag sie an –
  der Kanal wird dabei erkannt) · Testnote C3 an den Streichfett-Kanal (**F1 = klingt, F2 = klingt nicht**; ohne Antwort nach
  20 s gelb, sperrt nichts) · Takt 3 s zählen · Testton 1 s leise (−20 dB) am Ausgang und gemessen · Eingang · USB-Geräte ·
  Rechner · Speicher · am Ende Auftritts-Modus an. Oben ein Urteil (grün/rot), unten „WAS TUN“ in einem Satz.
  **PLAY = nochmal prüfen** · **SEL** = „die Tekk-Maschine führt“, wenn der Takt fehlt · BACK = zum Mischer.
- **MIDI-Weg** als Bild: Geräte links, die Tekk-Maschine in der Mitte (wer mitspielt, woher der Takt kommt), Ziele rechts, Linien
  (Glut = Thru, Violett = spielt mit, Gelb = Takt), Lämpchen je Gerät. ▲ ▼ = Gerät wählen, ← → = sein Kanal (alle · erkennen ·
  1–16), SEL = Thru an/aus, BACK = zum Mischer. Regler: 1 Thru Kanal rein · 2 Kanal raus · 3 Kanal des gewählten Geräts ·
  4 Takt kommt von – **drücken = Grundwert** (alle · wie gekommen · alle · extern), halten + drehen = umbelegen wie überall.
  Antippen: ein Gerät = wählen (nochmal = Kanal weiter), ein Ziel = Kanal raus weiter, die Thru-Beschriftung = an/aus,
  unten in der Mitte = Takt weiter.

**Aufnahmen nur nach 5 s Halten (gilt jetzt in allen Programmen).** Ein einfacher Druck startet oder stoppt nie eine Aufnahme:

| Aufnahme | so |
|---|---|
| Noten und Regler-Bewegungen ins Muster (auf der Lied-Seite: Kette mitschreiben) | **REC 5 s halten** |
| Mitschnitt (WAV) | **ALT halten + REC 5 s halten** |
| Mikro auf die Pads | **REC halten + PLAY 5 s halten** |

Während des Haltens steht oben „weiter halten → Aufnahme starten (3 s)“ mit einem Balken, und REC füllt sich von matt nach
hellrot. Loslassen oder eine andere Taste vorher bricht ab, ohne dass etwas passiert. Solange eine Aufnahme läuft, pulsiert REC
rot. REC kurz antippen sagt nur, wie es geht; REC halten + Nummern-Taste spielt weiter die Pads (das bricht das Aufnahme-Halten ab).
Die F-Halte-Tasten (z. B. „Mikro-Aufnahme“ auf F1–F4) bleiben, wie sie sind; die Knöpfe im Bild („Aufn.“, „Mitschnitt“,
„● Mikro“) ebenfalls.

**Was sonst aus der Bibliothek kommt:**
- **Tasten:** karte() erbt die gemeinsame Grund-Karte (gleiche Taste = gleiche Wirkung in jeder App); wo die Tekk-Maschine eine
  feste Taste anders belegt (Ebenen, Listen, Bühnen-Check), steht das als Ausnahme. Alle bisherigen Zustände leuchten wie vorher,
  auch die Flächen im Ruhebild. Der Tasten-Helfer ist jetzt `python3 -m zyngemeinsam.tasten` (sonst wie bisher `tasten.py`).
- **Auftritts-Modus und Dauertest** über `zyngemeinsam.auftritt` – derselbe Eintrag „Auftritts-Modus ist an – ausschalten“ oben im
  Menü; gesperrt sind Updates auch bei „Updates für heute sperren“. Solange Musik läuft, meldet die Maschine das (Analyse und
  Stems der anderen Programme ruhen dann).
- **Updates** über den gemeinsamen Updater (sparsam: nur Geändertes, sonst das ganze Paket; beachtet die Sperre). Das Update-Bild
  mit der tanzenden Gans bleibt.
- **WLAN/LAN** über `zyngemeinsam.netz`, **Bluetooth** über `zyngemeinsam.bluetooth` (braucht nicht mehr ZynSimples dj/bluetooth.py).

Tests (bei jedem Hochladen): `tests/midi_gemeinsam_test.py` (DinLeser, Thru-Latenz gegen 1.16, Testton, Rückfall ohne
Bibliothek), `tests/gemeinsam2_test.py` (API-2-Test der Bibliothek gegen die Ersatzkopie), Zufallstest ohne Bibliothek,
`tests/ui_test.py` (Leiste, Bühnen-Check, MIDI-Weg mit Bildschirmfotos, keine Taste schaltet den Takt, REC 4,9 s nein – 5 s ja).

## Neu in Version 1.18: nie still, solange Musik läuft

Dub hatte seit 1.12 Stellen, an denen es für 300 ms und mehr fast ganz still wurde (Echo-Loch, Version ohne Kick, Drop-outs –
z. B. Dub, Saat 2, Variation A2: Spitze 0,0025). Auch Übergänge, die von Dub kamen, und einzelne Intros und Breaks in Psy-Bounce,
Hip-Hop, Glitch-Hop und Dubstep fielen kurz ins Nichts. Auf der Bühne klingt das wie ein abreißender Ton. Jetzt:

- **Lückenfahne im Klang-Kern:** ein eigener langer Nachhall hört immer mit. Fällt die Summe länger als 30 ms unter −36 dBFS,
  blendet sein Ausklang ein und hält die Lücke bei rund −33 dBFS – eine Hall-Fahne aus dem, was eben spielte, an derselben Stelle
  im Panorama. Kommt die Musik zurück, ist sie nach gut 0,1 s weg. Gewollte Lücken bleiben Lücken, nur nie mehr tot.
  Bei Stop kommt sie nicht (danach darf es still sein).
- Die Pause im Fill „Pause und Becken“ ist höchstens noch einen Schlag lang (die Stille vor dem Drop war es schon).
- Gemessen (`tests/stille_test.py`, bei jedem Hochladen): alle 18 Stile, mehrere Saaten, jede Variation allein, ganze Lieder mit
  Kette, Fills („oft“) und Übergängen („viel“) – kein Fenster von 300 ms unter −45 dBFS RMS; das leiseste lag bei rund −39 dBFS.
  Die Genre-Identität (Dub mit Echo-Würfen und Version) bleibt, wie sie war.
- **Ton-Neustart durch Musikpausen gibt es nicht:** die Oberfläche startet die Ton-Maschine nur neu, wenn deren Zähler steht (sie
  antwortet nicht mehr) – nie wegen leiser Musik. Die Wache von ZynSimple zählt nur Aussetzer und misst keinen Pegel. Eine Lücke
  löst also weder „KEIN TON“ noch einen Fehlerbericht aus („KEIN TON“ heißt: der Ton-Server fehlt).

## Neu in Version 1.19: Aufnahme auch per Touch und im Menü nur nach 5 s Halten

Die Regel „Aufnahme starten oder stoppen nur nach 5 s Halten, nie per einfachem Druck“ galt bisher nur für die Tasten (REC,
ALT + REC, REC + PLAY). Jetzt gilt sie überall:

- **Touch-Knöpfe:** „Aufn.“ (unten rechts), „Mitschnitt“ (Spielen → Mehr und Effekt-Pult), „mitschreiben“ (Spielen → Lied)
  und „● Mikro“ (auf jeder Bühne) schalten erst, wenn der Finger 5 s am Stück draufbleibt. Unten im Knopf füllt sich ein roter
  Balken, oben steht dasselbe Banner wie bei REC („weiter halten → Aufnahme starten (3 s)“), die REC-Taste füllt sich mit.
  Loslassen, den Finger aus dem Knopf ziehen oder eine Taste drücken bricht ab – dann passiert nichts.
- **Menü:** „● Aufnehmen“ (Mikro auf die Pads) braucht SEL (oder Regler drücken) 5 s gehalten – oder die Zeile 5 s angetippt
  halten. Die SEL-Taste füllt sich rot, in der Zeile läuft der Balken. Danach schließt sich das Menü.
- Die F-Halte-Hotkeys (z. B. „Mikro aufnehmen“ auf F1–F4) bleiben, wie sie sind: sie wirken nur, solange man sie hält.
- Die Handy-Fernbedienung hat keine Aufnahme-Knöpfe – dort gibt es nichts umzustellen.
- **Gemeinsame Bibliothek:** Die Tekk-Maschine nimmt jetzt wirklich `zyngemeinsam.tasten.HalteTaste`, wenn die Bibliothek da
  ist (bis 1.18 verlangte sie eine Funktion, die dort anders heißt, und lief darum immer über den eigenen Rückfall). Die
  mitgelieferte Ersatzkopie ist auf dem Stand von ZynSimple 10.98.
- Geprüft bei jedem Hochladen (`tests/aufnahme_halten_test.py`, mit und ohne Bibliothek): antippen nichts, 4,9 s nichts,
  5 s schaltet, Wegziehen und zu frühes Loslassen brechen ab, kein einfacher Tipp irgendwo startet eine Aufnahme.

## Neu in Version 1.20: Hotkeys und Drehregler gelten auch, während ein Menü offen ist

Ist das Menü, eine Liste, das Klang-Regal, die Hilfe oder eine Einstellungsseite offen, gelten weiter die Hotkeys und
Drehregler der **zuletzt benutzten Seite** (Fenster und Seite bleiben gemerkt). Dem Menü gehören nur die Tasten, die man
dort braucht:

| Gehört dem Menü (ohne gehaltene Ebenen-Taste) | |
|---|---|
| ▲ ▼ ◀ ▶ · SEL | blättern, Wert ändern, auswählen |
| BACK | kurz = eine Ebene zurück · 3 s = System-Menü · 10 s = Notausgang (alles unverändert) |
| MENU | schließt |
| **Regler 1** | blättert bzw. ändert den Wert der Zeile, drücken = auswählen |

**Alles andere wirkt wie auf der letzten Seite:** F1–F4 (halten), ALT + …, PLAY, STOP, TEMPO (tippen; halten = Szenen),
REC (5 s halten = Aufnahme, wie immer), Ebenen-Taste + Nummern-Taste, Regler 2–4 (drehen, drücken = Grundwert,
gedrückt drehen = belegen) und gehaltene Live-Effekte.

- Wird eine Ebenen-Taste gehalten, gehören auch Pfeile, SEL, BACK und MENU der Ebene (z. B. MIXER + BACK = Spur 1 stumm,
  ALT + BACK = Rückgängig, ALT + MENU = Speichern) – genau wie auf der Seite. Loslassen = wieder Menü.
- Mit gehaltenem **ALT** oder **REC** sind auch Drehen und Drücken von Regler 1 die Schnellregler der Ebene (ALT + Regler 1 =
  Tempo); mit gehaltenem **ZS3** ist Regler 1 drücken „Wurf gut“. Sonst blättert Regler 1 immer im Menü.
- Eine Fenster-Taste (PAD, CTRL, MIXER, ZS3, ALT) nur **antippen** wechselt im Menü nicht das Fenster – halten öffnet ihre
  Ebene wie immer.
- **Ausnahmen mit mehr Reglern:** Klang-Regal Regler 1 + 2 (Fach · Klang für Klang), Passwort-Tastatur Regler 1 + 2
  (Taste · Reihe), Schnitt alle vier (Anfang · Ende · Pad · Bank). Die Hilfe braucht keinen Regler; Pfeile, SEL, BACK und
  MENU schließen sie.
- **Licht und Tastenkarte** zeigen genau diese Mischung: Pfeile gold, SEL grün, BACK rot fürs Menü, alle anderen Tasten
  leuchten wie auf der letzten Seite (das letzte Fenster bleibt gold). Ebenen-Taste halten zeigt die Tastenkarte auch über
  dem Menü. Das **Tasten-Echo** erscheint im Menü für jede durchgereichte Taste (nicht fürs Blättern).
- Gemeinsame Bibliothek: Die Mischung entsteht über `zyngemeinsam.tasten.menue_durchreichen(karte_letzte_seite,
  menue_tasten)`, sobald ZynSimple sie mitbringt; bis dahin der eigene Rückfall in `zg.py` mit derselben Bedeutung
  (Karte der Seite als Grundlage, Menü-Tasten darüber).
- Geprüft bei jedem Hochladen (`tests/ui_test.py`): Menü offen → F1, PLAY, Regler 3, ALT + F2 wirken wie auf der Seite;
  Pfeile, SEL, BACK, Regler 1 bedienen das Menü; Fenster-Taste antippen wechselt nichts; REC 5 s gilt; LEDs und
  Tastenkarte stimmen für jede Ansicht und Ebene.

## Neu in Version 1.21: gemeinsame Bibliothek 11.00

- Die mitgelieferte Ersatzkopie von `zyngemeinsam` ist auf dem Stand von ZynSimple 11.00: Im Dauertest schaltet der
  Bühnen-Check am Ende den Auftritts-Modus nicht mehr ein. Die Testvorlage `tests/zyngemeinsam/gemeinsam2_test.py.vorlage`
  ist mit erneuert.

## Neu in Version 1.22: Ruhebild – die Ente schwimmt ohne Sprünge

Im Mischpult sprang die Ente im Ruhebild zentimeterweit (ZynSimple 11.02 behebt das dort). Geprüft, ob die Tekk-Maschine
dasselbe Problem hat: Im normalen Lauf nicht (10 Bilder/s, gleichmäßig, Ente ≤ 2,2 px je Bild auf 800 × 480, ≤ 3,3 px auf
1280 × 720) – aber ihre Lage kam ebenfalls streng aus der Uhr. Nach einem Hänger von 2 s (Last, X-Server) stand sie
54 px weiter. Jetzt:
- **Weiche Uhr:** Bewegung kommt weiter aus der echten Zeit, aber je Bild höchstens 0,14 s vor; verpasste Zeit wird mit
  höchstens 1,5-facher Geschwindigkeit nachgeholt, mehr als 4 s Rückstand gar nicht (nach 12 s ohne Bild geht es bei der
  echten Zeit weiter). Takt und Lautstärke (Membranen, Party, Noten) bleiben auf der echten Zeit.
- **Die Ente schwimmt etwas gemächlicher** (passend zu 10 Bildern/s): ≤ 1,7 px je Bild auf 800 × 480, ≤ 2,5 px auf 1280 × 720,
  nach einem 2-s-Hänger höchstens 3,5 px. Sie **wendet weich** (dreht sich durch, statt umzuklappen).
- **Bugwelle:** die kleinen V stehen an festen Stellen und gehen dort auf (vorher sprangen sie von Bild zu Bild mit).
- Last je Bild unverändert (Ruhebild 800 × 480: ~6–8 ms auf dem PC, 10 Bilder/s).
- Test: `tests/ruhebild_test.py` – simulierte Uhr mit verspäteten Bildern (0,3 / 2 / 6 s): Ente höchstens 4 px je Bild,
  danach wieder im Gleichschritt, Last je Bild.

## Neu in Version 1.23 – Das Ruhebild bleibt für immer an

Nach längerer Zeit ohne Eingabe konnte das Bild schwarz werden. Die Hauptursache lag im Mischpult (das Energiesparen des
Zynthian, ab Werk nach 10 Minuten: Bildschirm, Hintergrundlicht und Prozessor herunter) – das stellt ZynSimple ab 11.03
ab. In der Tekk-Maschine:
- `sitzung.sh` schaltet wie bisher Bildschirmschoner und DPMS aus (`xset s off -dpms s noblank`) und jetzt zusätzlich
  das **Hintergrundlicht an** – es konnte aus dem Energiesparen des Mischpults heraus aus geblieben sein.
- Die ZynSimple-Wache prüft jede Minute in jedem Programm nach (Schoner, DPMS, Licht, Prozessor) und schreibt eine Zeile
  `BILD …` ins Protokoll, falls etwas das Bild ausgeschaltet hatte.
- Das Ruhebild selbst hat keine Ablaufzeit: es endet nur durch eine Eingabe oder für das Update-Bild.

Test: `tests/bild_an_test.py` (Sitzung setzt xset und Licht, kein Programmteil schaltet das Bild ab, Ruhebild ohne
Ablaufzeit).

## Neu in Version 1.24 – Lautstärke wirkt wirklich, Bühnen-Check nur im Menü

- **Fehler:** Die Gesamt-Lautstärke war schon bei wenigen Prozent so laut wie jedes andere Instrument.
  - Ursache: Sie wirkte *vor* dem Mastering. Das gleicht die Lautheit selbst aus, um bis zu +24 dB. Eine leise
    gedrehte Maschine wurde also wieder auf volle Ziel-Lautheit hochgezogen.
  - Jetzt wirkt die Lautstärke unterhalb des Grundwerts (80) erst **ganz am Ende**, hinter Mastering und Begrenzer.
    4 % ist damit rund 26 dB leiser als 80 % (geprüft im Mastering-Test). Über 80 bleibt alles wie bisher.
- **MIXER** schaltet nur noch zwischen **Mischer** und **MIDI-Weg** um. Der **Bühnen-Check** spielt einen Testton
  und startet darum nie mehr per Taste. Er liegt nur noch im Menü: „Bühnen-Check ▸ (spielt einen Testton)“.

## Neu in Version 1.25 – Aufnahme nur mit ADMIN + REC

- **Eine Aufnahme startet oder stoppt nur noch, wenn ADMIN und REC zusammen 5 Sekunden gehalten werden.** ADMIN ist
  die Taste oben links (Aufdruck „OPT / ADMIN“, sonst MENU). Das gilt in allen Programmen gleich.
  - Die Reihenfolge ist egal: ADMIN zuerst (das Menü geht dann gleich wieder zu) oder REC zuerst und ADMIN dazu (ein
    offenes Menü bleibt offen).
  - Wer eine der beiden Tasten vor Ablauf der 5 s loslässt, bricht ab. Es passiert nichts.
  - REC allein bleibt die Pad-Ebene (REC + Nummern-Taste usw.) und nimmt nie auf. Hältst du REC lange allein, steht
    der Hinweis „ADMIN + REC zusammen 5 s halten“.
- Mitschnitt (ALT + REC), Mikro-Aufnahme (REC + PLAY) und die Aufnahme-Knöpfe im Bild bleiben wie bisher: 5 s halten.

## Neu in Version 1.26 – MIDI-Weg und Bühnen-Check nur noch im Menü

- **MIXER** führt immer zum Mischer. Der MIDI-Weg kommt nicht mehr per Taste.
- **MENU → ganz oben, Abschnitt „Bühne“**: dort stehen jetzt gut sichtbar
  - **🔀 MIDI-Weg ▸** (Takt, Thru, Kanäle als Bild) und
  - **✓ Bühnen-Check ▸** (spielt einen Testton).
- Aus beiden Seiten geht es mit MIXER oder BACK zurück zum Mischer.

## Neu in Version 1.27 – ✎ Halten: im Raster live umbauen

Wie an einem Step-Sequencer (z. B. TR-8S): die Maschine bleibt in der Variation, die du gerade bearbeitest.

- **Einschalten:** im Raster rechts in der Variationen-Leiste **„✎ Halten“** antippen – oder **PAD halten + PLAY**.
  Auch im Menü unter „Wiedergabe: Variationen“.
- **Solange es an ist:**
  - Die bearbeitete Variation wiederholt sich. Der Takt läuft weiter.
  - Die Lied-Kette wartet. Fills, Übergänge und Entwicklung („Klingt wie ein fertiges Lied“) und Auto-Fill ruhen.
    So hörst du genau das, was im Raster steht.
  - Jede Änderung (Schritt setzen oder löschen, Feinwerte, Spur leeren, Figuren) klingt beim nächsten Durchlauf und
    wird mit dem Projekt gespeichert.
  - Eine andere Variation antippen (oder ZS3 + Nummer) = dorthin wechseln und dort bleiben.
  - Kopieren wie gewohnt: Variation lang drücken, Ziele antippen, Einfügen. Rückgängig: ALT + BACK.
- **Ausschalten:** **BACK** im Raster, „✎ hält“ antippen oder nochmal PAD + PLAY. Die Lied-Kette läuft ab hier weiter.
  Steht die Variation nicht in der Kette, spielt sie zu Ende, dann kommt der nächste Eintrag.
- War eine Variation festgehalten (Gold mit Schloss), wird sie mit ✎ Halten zur gespielten.
- Die Handy-App (ab 1.51) hat denselben Schalter „✎ Halten“ im Raster und verhält sich gleich.

## Neu in Version 1.28 – Rausch & Visionen: 80 neue Sätze für die Pads

Eine neue Pad-Kategorie **„Rausch & Visionen“** mit 80 kurzen, für sich stehenden Sätzen über Drogen, Rausch, Euphorie,
Bewusstsein, Träume und Wahrnehmung – echte englische Lesungen von LibriVox (gemeinfrei), zum Einwerfen über den Beat.

- **Wo:** Spielen → über den Pads der Reiter **„Rausch & Visionen“** (in engen Leisten kurz „Rausch“). Antippen = in die
  Kategorie, nochmal = nächste Bank darin. Auch im Bank-Menü als Überbegriff, und im Klang-Regal unter „Sprüche & Hupen“.
- **Zehn Bänke zu je acht Pads:**
  - **Rausch 1–3:** „A drug is a kind of magic wand“, „There is always soma, delicious soma“, „Hedonism is the law of the
    land“, „How can we sink when we can fly?“, „Better than you can imagine“, „Drug as contemptible anodyne, drug as
    gateway to higher reality“ …
  - **Visionen 1–5:** „One big dream, one big mind asleep and dreaming all the time“, „It was strange being integrated“,
    „Great universes stretched on and on without end“, „If this was death, it was actually a pleasurable experience“,
    „There are colors that we cannot see“, „Whether the events of that night were of reality or illusion, I shall never
    ascertain“ …
  - **Opium 1–2** (aus „Drugging a Nation“, 1908): „What was it that drove me into the habitual use of opium?“ –
    „Misery. Blank desolation. Settled and abiding darkness.“, „He becomes frantic for opium“, „Six truths cannot overtake
    one lie“ …
- **Wie die anderen Lesungs-Pads geschnitten:** meist 2–4 Sekunden, einzelne starke Sätze bis gut 7 s (keiner über 8,5 s);
  immer nur ein Satz, in der Atempause geschnitten – ohne Einatmer, ohne Nachgeräusch; jeder Schnitt wurde ein zweites Mal
  abgeschrieben, damit kein Wort fehlt. Alle stehen gleich laut wie die übrigen Pads (−20 LUFS in der Datei).
- **Nur auf den Pads:** wie alles Gesprochene kommen sie nie von selbst in einen gewürfelten Track.
- **Woher:** Robert Silverberg „Drug Themes in Science Fiction“ (1974), Samuel Merwin „Drugging a Nation“ (1908),
  C. C. MacApp „The Drug“ (1961), Clare Winger Harris „The Diabolical Drug“ (1929), A. W. Kapfer „The Phantom Drug“ (1926),
  H. P. Lovecraft „The Moon-Bog“ und „The Rats in the Walls“, Bram Stoker „Dracula's Guest“, Ambrose Bierce „The Damned
  Thing“, E. Thayles Emmons „Two Hours of Death“, Galen C. Colin „Teeth“. Jeder Satz mit Wortlaut, Stelle und Sprecher
  steht in `samples/frei/LIZENZ.md`; das Rezept in `werkzeug/rausch.json` (gebaut mit `werkzeug/rausch_bauen.py`).
- Die Handy-App bekommt die neuen Bänke mit ihrem nächsten Bau (sie holt Klänge und Bänke vom Zweig `main`).

## Neu in Version 1.29 – Melodien mit Grund

Kick und Bass saßen schon immer gut – die Melodie wirkte aber oft wahllos dazwischen, am deutlichsten bei Psytrance, Dark Psy und
Psycore. Der Würfel hat dafür eine eigene **Melodie-Engine** bekommen (gilt für alle Stile, Kick, Bass und alle anderen Spuren eines
Wurfs bleiben, wie sie waren):

- **Jede Note hat einen Grund.** Auf jedem Viertel liegt ein Ton des Akkords, der gerade klingt; dazwischen nur Durchgänge,
  Wechselnoten und Vorhalte, die sich gleich auflösen. Kein Halbton gegen den Bass auf einem Schlag. Über dem rollenden Psy-Bass
  sitzt die Melodie zwischen den Bass-Akzenten oder genau mit ihnen – nie zufällig auf einer Bass-Nebennote.
- **Die Melodie geht mit den Akkorden mit – in der Leiter.** Neuer Wert beim Regler *Folgt* (Klang-Ansicht, Seite „Ton“):
  **„Akkord in der Leiter“**. Die Terz bleibt Terz, die Quinte bleibt Quinte, auch wenn der Akkord wechselt. Gewürfelte Melodien
  stehen von selbst darauf. (Früher wurde die Melodie parallel verschoben und abgerundet – daraus wurde manchmal eine Sekunde gegen
  den Bass.)
- **Phrasen über vier Takte.** Die Melodie-Spur ist jetzt 64 Schritte lang (im Raster: *Länge Melodie 64*) und läuft über zwei
  Durchläufe des Musters: Frage – Antwort, Takt 2 bleibt offen, Takt 4 kommt nach Hause. Am Ende jeder Hälfte holt sie Luft, dort
  antwortet der Bass.
- **Ein Motiv, das wiederkommt.** Über 130 eigene Motive je Stil-Familie; der Hook des Drops kehrt in allen Teilen wieder:
  im Hauptteil nur der Ruf, im Drop der ganze Hook, im Breakdown gehalten, im Aufbau steigend, im Gipfel eine Lage höher oder dichter.
- **Lead-Arten je Stil**, mit passendem Klang: Psytrance Rolling-Arp, Acid-Riff mit Slides, Ruf mit Pitchbend, Oktav-Hook,
  Echo-Antwort, Gate-Pad · Dark Psy dunkle Stabs mit Halbton-Reibung, chromatische Klettermotive, rückwärts anschwellende Töne ·
  Psycore tragende lange Töne – im Gipfel die Raserei in Sechzehnteln mit wandernden Akzenten, aber man hört die Linie darin ·
  Hi-Tech Zwitscher-Motive · Techno hypnotische Ein-bis-drei-Ton-Sequenzen · Tekk/Hardtekk Hupen- und Lead-Hooks · Dub Melodica-Phrasen
  · Downtempo/Ambient gehaltene, singbare Linien und Glocken · Synthwave Lead mit Hook und Arpeggio · Darkwave Klage und kaltes
  Arpeggio · Hip-Hop Loop-Motive und Glocken. Die ganze Liste steht in `GENRES.md`.
- **Zitat-Würfe (selten, etwa jeder 25. Wurf):** der Hook ist eine Abwandlung einer gemeinfreien Melodie – Grieg „In der Halle des
  Bergkönigs“, Dies irae, Bachs Toccata d-Moll, Korobeiniki, „Für Elise“, Greensleeves, Satie, Sakura … in die Tonart des Tracks
  übertragen und im Stil gespielt. Nach dem Würfeln steht unten „Zitat: …“, auf der Wurfkarte (Menü) die Herkunft.
- Nach dem Würfeln steht außerdem die **Lead-Art** in der Meldung („Melodie: Rolling-Arp“), auf der Wurfkarte Lead-Art und Motiv.
- **Spur würfeln** und der **Figur-Regler** der Melodie nehmen jetzt Motive aus der Bibliothek (mit Namen), **Variation** baut den
  letzten Takt als neue Antwort.

Am Gerät ändert sich an der Bedienung nichts. Messen ohne Ton: `python3 werkzeug/melodie_messen.py`.

## Neu in Version 1.30 – Rausch & Visionen: 32 weitere Sätze

Die Pad-Kategorie **„Rausch & Visionen“** hat jetzt **112 Sätze auf 14 Bänken** (vorher 80 auf 10). Neu sind vier Bänke zu je
acht Pads, wieder echte englische LibriVox-Lesungen (gemeinfrei), aus den Sammlungen „Short Science Fiction Collection“ 065
und 108:

- **Rausch 4** (Rausch, Halluzination, Betäubung): „Complete visual and auditory hallucinations.“, „Only an illusion. But it
  seems strangely real.“, „My brain was melting.“, „No wonder you live on sleeping pills.“, „You don't feel so much pain
  now because of the morphine I gave you.“ …
- **Visionen 6** (Traum und Wirklichkeit): „But this is the final reality, and yours is but a dream.“, „We'll give you back
  the dream.“, „I was utterly weary of earth, and I looked at the stars and dreamed.“, „She had just escaped from a reality
  she could no longer bear.“ …
- **Visionen 7** (Bewusstsein, Tod, Erwachen): „This isn't me, this is my brain walking around in a jumble of artificial
  flesh.“, „For in death there is life.“, „Now he awakens.“, „What happens when you strip a man of everything he believes
  in?“ …
- **Visionen 8** (Kosmos): „There is only one galaxy that we inhabit, only one universe.“, „Out of the infinite darkness,
  light. Light and warmth and comfort.“, „Actually, there is no emptiness in the atom.“, „You have nothing to lose but
  your chains.“ …

Geschnitten und geprüft wie in 1.28: meist 1–5 Sekunden (keiner über 5,5 s), ein Satz je Pad, in der Atempause geschnitten,
ohne Einatmer; jeder fertige Schnitt wurde ein zweites Mal abgeschrieben und mit dem Wortlaut verglichen; alle auf −20 LUFS.
Wie alles Gesprochene kommen sie nie von selbst in einen Wurf.

**Woher:** James Causey „Exploiter's End“ (1953), Ben Bova „The Next Logical Step“ (1962), Lester del Rey „Earthbound“
(1963), Alexander Blade „Zero Hour“ (1956), James R. Hall „Am I Still There?“ (1963), Harry Harrison „Down to Earth“ (1963),
Andre Norton „The Gifts of Asti“ (1948), Mary Shelley „Roger Dodsworth: The Reanimated Englishman“ (1826), H. Beam Piper
„The Answer“ (1959) und „Genesis“ (1951), Nelson S. Bond „Phantom Out of Time“ (1943), Arthur G. Stangland „The House from
Nowhere“ (1953), William Morrison „Shipping Clerk“ (1952). Wortlaut, Stelle, Werk und Sprecher jedes Satzes stehen in
`samples/frei/LIZENZ.md`, das Rezept in `werkzeug/rausch.json`. Die Handy-App bekommt die Bänke mit ihrem nächsten Bau.

## Neu in Version 1.31 – Tonart folgt der Handpan · Pads und Track bewerten

### Tonart folgt der Handpan (einschaltbar, Standard: aus)

Die Maschine hört die Handpan über MIDI mit (wie bisher nur mithören, kein eigener Klang) und liest daraus **Grundton und
Leiter**: der tiefe „Ding“ (tiefster Ton, der wiederkommt) und wie oft ein Ton gespielt wird, ergeben den Grundton; der
Tonvorrat sucht sich die passende Leiter der Maschine (Moll, Phrygisch, Dorisch, Harmonisch, Hijaz, Pentatonik, Dur).
D Kurd, Celtic Minor und Integral werden zu D Moll, Hijaz zu Hijaz, Harmonisch-Moll zu Harmonisch. Gesammelt wird über die
letzten 90 Sekunden. Entschieden wird erst ab **fünf verschiedenen Tönen und zehn Anschlägen**, und eine neue Tonart muss
sich **sechs Sekunden und sechs Noten** lang halten – einzelne fremde Töne lassen nichts springen. Ist im MIDI-Weg ein
Kanal für die Handpan eingestellt, zählen nur ihre Noten.

Einstellungen → **Mitspielen**:

| Zeile | Standard | Werte |
|---|---|---|
| Tonart folgt der Handpan | aus | aus · vorschlagen · automatisch (drehen) |
| … auch laufenden Track anpassen | aus | an · aus (wirkt nur bei „automatisch“) |
| Handpan erkannt | – | zeigt z. B. „D Kurd (Moll) · sicher 86 %“; antippen = jetzt übernehmen |

- **aus:** nichts geschieht, die Maschine hört nicht mit.
- **vorschlagen:** oben in der Leiste (dort, wo sonst die MIDI-Lämpchen stehen) erscheint dezent
  **„Handpan: D Kurd – übernehmen?“**. Antippen stellt den Track um – kein Fenster, keine Rückfrage. Rückgängig nimmt es
  zurück; dieselbe Tonart wird danach nicht nochmal angeboten.
- **automatisch:** der **nächste Wurf** nimmt Grundton und Leiter der Handpan von selbst (die Leiste zeigt kurz „Tonart von
  der Handpan: …“). Der laufende Track bleibt, wie er ist – außer „… auch laufenden Track anpassen“ ist an: dann zieht er
  **am Phrasenende** (wenn das Muster von vorn beginnt) mit; Rückgängig nimmt es zurück, und dieselbe Tonart kommt danach
  nicht von selbst wieder.
- **Die Regeln der Stile bleiben:** erlaubt ein Stil die Leiter der Handpan nicht (Dark Psy kennt nur dunkle Leitern), nimmt
  der Würfel die nächstliegende erlaubte und sagt es: „Handpan: D Kurd (Moll) – Dark Psy erlaubt das nicht: D Phrygisch“.
  Der Grundton bleibt immer der der Handpan. Eine festgehaltene Bass-, Acid- oder Stab-Spur geht vor (die Tonart bleibt).
- Wer den alten Schalter „Tonart folgt von selbst“ an hatte, hat jetzt „automatisch“ mit „laufenden Track anpassen“.
- Keine neue Taste, kein neues Licht: alles liegt im Menü und in der Leiste.

### Pads bewerten: Daumen hoch · Favorit · Daumen runter

Ein kurzer Tipp spielt das Pad wie immer sofort. **Pad 2 s gedrückt halten** (am Zynthian auch **REC halten + Nummern-Taste
2 s**) öffnet das Bewertungsblatt; es schließt nach der Wahl oder mit BACK:

- **+ Daumen hoch** – wird gemerkt (bis zu drei Sterne); das Pad rückt in „★ Lieblinge“ nach vorn.
- **♥ Favorit** – das Pad kommt in die Bank **„♥ Favoriten“**, die sich von selbst füllt (ganz vorn, eigener Reiter; ab neun
  Favoriten gibt es „♥ Favoriten 2“ …). Nochmal antippen = kein Favorit mehr.
- **− Daumen runter** – der Satz fällt aus den Bänken (ausgeblendet, nie gelöscht; ein anderer rückt nach). Zurückholen:
  Einstellungen → Pads → **„Ausgeblendete Pads wieder zeigen“**.
- **Bewertung zurücksetzen.**

(Die Stimm-Effekte liegen weiter auf REC halten + Regler 1/2 – das Halten eines Pads kommt ihnen nicht in die Quere.)

### Track bewerten (Wurfkarte)

Tipp auf den Namen oben → Wurfkarte. Unter den Angaben stehen drei Zeilen: **Instrumente / Klang**, **Melodie**,
**Struktur / Aufbau**. Ein Tipp je Zeile wechselt **gut → schlecht → offen** (drehen: rechts gut, links schlecht); die Karte
bleibt offen. Die Bewertung des ganzen Wurfs und des Übergangs steht wie bisher darunter.

Gespeichert wird jede Bewertung mit Stil, Lead-Art, Motiv/Zitat, Liedform, Mastering-Profil und Saat
(`geschmack_tagebuch.jsonl`, Stand in `geschmack.json`, Pads in `pad_bewertung.json` – alles im Daten-Ordner, übersteht
Updates). Ist „Bewertungen mitsenden“ an (Standard), geht das zehn Minuten nach der letzten Bewertung mit dem
Bewertungs-Bericht ins private Diagnose-Repository – derselbe Weg wie die Übergangs-Bewertung; im Auftritts-Modus nie von selbst.

**Der Würfel lernt daraus – dezent** (Einstellungen → Pads und Effekt-Würfe → „Bewertungen beeinflussen den Würfel“,
Standard an): eine Lead-Art oder Liedform, die in einem Stil **mehrfach** schlecht bewertet wurde (ab zwei Minuspunkten),
kommt dort deutlich seltener, gut Bewertetes etwas öfter (höchstens 1,5-fach); „Klang“ gibt den Klängen des Wurfs einen
halben Plus- oder Minuspunkt. Einmal schlecht ändert nichts. Aus = der Würfel rollt, als gäbe es keine Punkte (ausdrücklich
verbannte Klänge bleiben draußen).

Tests: `tests/tonart_handpan_test.py`, `tests/bewertung_test.py`.

## Neu in Version 1.32 – Fehlersuche: was auf der Bühne schiefgehen kann

Eine gezielte Suche nach Fehlermöglichkeiten (Karte voll, Gerät aus- und eingesteckt, beschädigte Dateien, Fehler mitten
im Spiel). Gefunden und behoben – man merkt davon nur, dass diese Dinge nicht mehr passieren:

- **MIDI-Gerät kurz weg (Kabel gewackelt, aus- und eingeschaltet):** sein Eingang wird wieder verbunden. Bisher kam danach
  kein Takt der TR-8S und keine Note der Handpan mehr an, bis die Ton-Maschine neu startete (der Ausgang ging schon immer).
- **Mitschnitt und volle Karte:** ist die Karte voll oder steht sie, hört der Mitschnitt auf und sagt es („Mitschnitt
  abgebrochen – die Karte ist voll“); Anzeige und REC-Licht gehen aus. Bisher stand weiter „läuft“ da, und beim Beenden
  blieb die Ton-Maschine für alle Befehle taub (Play, Stop, Regler – der Ton lief, ließ sich aber nicht mehr bedienen).
  Startet der Ton mitten im Mitschnitt neu, nimmt er von selbst in einer neuen Datei weiter auf.
- **Ein Fehler in der Oberfläche beendet nicht mehr die Musik.** Bisher endete bei jedem unerwarteten Fehler die Oberfläche
  und mit ihr der Ton. Jetzt wird er abgefangen: Menü zu, gehaltene Effekte los, oben steht eine Meldung, ein Bericht geht
  hinaus – die Musik läuft weiter. Nur wenn es dreimal in 20 Sekunden passiert, endet das Programm wie bisher.
- **Notstart:** kam die Tekk-Maschine zweimal hintereinander nicht hoch (jeder Start endete im Mischpult), legt der dritte
  Start Einstellungen und letzten Stand beiseite (`einstellungen.beschaedigt.json`, `aktuell.beschaedigt.json` im
  Daten-Ordner – nichts wird gelöscht) und beginnt mit den Grundwerten. Ein beschädigter letzter Stand allein wird genauso
  beiseitegelegt; verbogene Werte in Projekt-Dateien fallen auf den Grundwert zurück.
- **Sehr hohe Töne** (Oktave, Stimmung und Transponieren ganz oben, dazu eine hohe Note): die Synth-Spur gab dann riesige
  Werte in die Summe – lautes Krachen, bis der Ton ausklang. Die Tonhöhe ist jetzt bei 9,6 kHz gedeckelt.
- **Menü stockt nicht mehr im Abschnitt Update:** die Zeilen „Alte Update-Dateien aufräumen“, „Fehlerberichte“ und
  „Klang-Pack“ lasen bei jedem Bild die Karte; lag eine Update-Datei herum, wurde sie bei jedem Bild ganz geprüft – das Menü
  ruckelte, Lied-Kette und Regie kamen zu spät. Die Werte kommen jetzt aus dem Hintergrund; auch das Aufräumen selbst.
- Der Klang-Kern prüft nach jedem Block auch seine inneren Zustände (nicht nur den Ausgang) und setzt sich bei einem
  Rechenfehler zurück; ein kaputter Wert am Eingang (NaN von einem defekten Gerät) kommt nicht mehr in die Summe.

Test: `tests/robust_test.py`; der Härtetest des Klang-Kerns (`tests/kernfuzz.c`) spielt jetzt auch Pads mit allen Stimm-Effekten,
tauscht Klänge im Lauf, schickt kaputte Eingangswerte und prüft die inneren Zustände.

## Neu in Version 1.33 – Fehlersuche, zweiter Teil

- **„Speichern“ wartet nicht mehr auf die Karte.** Der Track geht über denselben Schreib-Faden wie der Zwischenstand; bisher
  schrieb „Speichern“ im Faden der Oberfläche (eine müde Karte hielt das Bild sekundenlang an, über 6 s startete der Wächter
  die Oberfläche neu). Ist die Karte voll, steht das jetzt oben im Bild („Speichern ging nicht … – die Karte ist voll“) –
  auch für den Zwischenstand, Klänge und Stimmungen; vorher merkte man es erst nach dem Ausschalten.
- **Tasten-Helfer:** endet das kleine Programm, das Tasten, Drehregler und Lichter bedient, wird es neu gestartet. Bisher
  blieben dann alle Tasten tot, bis die Tekk-Maschine neu startete.
- **Beschädigte Update-Datei:** bestimmte Schäden ließen die Update-Suche für immer auf „sucht …“ stehen; jetzt gilt jede
  solche Datei als beschädigt und lässt sich mit „Alte Update-Dateien aufräumen“ entfernen.
- Dauerbetrieb: zwei Zähler im Klang-Kern laufen nicht mehr über (einer davon nach gut zwei Tagen mit „Stimme stimmen“).
- Lassen sich die eingebauten Klänge nicht bauen (Karte voll), lädt die Ton-Maschine die, die schon da sind, und sagt es.

Test: `tests/robust_test.py` (Speichern bei stehender und voller Karte, Tasten-Helfer, 401 verbogene Update-Dateien).

## Neu in Version 1.34 – Fehlersuche, dritter Teil

- **Begrenzer:** die Hall-Fahne, die Lücken füllt („nie still“), kam hinter dem Begrenzer dazu. Kehrte die Musik laut zurück,
  während sie noch ausklang, lag die Summe kurz bei −0,6 dBFS statt höchstens −1. Die Fahne bekommt jetzt nur den Platz, der
  unter der Decke frei ist.
- Wechsel der Pad-Bank und Tausch von Klängen: der alte Klang wird nicht mehr im Ton-Rückruf freigegeben (acht Speicherblöcke
  von mehreren MB in einem Block – ein möglicher Knackser bei hoher Last).
- Scheitert ein Würfel-Übergang an einem Fehler, wird er abgebrochen und der Track neu geschickt (statt dreimal zu scheitern
  und die Oberfläche zu beenden).
- Bewertungs-Tagebuch: mehrere Bewertungen kurz hintereinander stehen jetzt immer in ihrer Reihenfolge in der Datei.

Der Zufallstest läuft bei jedem Hochladen jetzt mit neun Saaten (vorher einer), der Härtetest des Klang-Kerns prüft bei
echten Werten jeden Ausgabewert gegen die Decke von −1 dBFS.

## Neu in Version 1.35: Dub neu

Der Dub ist von Grund auf neu gebaut (`dub.py`) – nach einer Analyse dessen, wie Dub gemacht wird (ausführlich in `GENRES.md`
unter „Dub“). Dazu kommt die Klang-Familie **Welt**: Trommeln und Instrumente anderer Kulturen.

**Warum der alte Dub schlecht klang** (gemessen an 20 Würfen und zwei Hörproben):

| | bis 1.34 | ab 1.35 |
|---|---|---|
| Tempo | 66–80 BPM – das Dub-Raster in **halbem Tempo** | 124–150 BPM (gefühlt halb: 62–75) |
| Abstand von Skank zu Skank im Riddim | im Mittel 2,4 s | 0,7 s |
| Abstand von Drei zu Drei (Rim) | 3,9 s | 1,8 s |
| Anschläge je Sekunde im Riddim | 7 | 16 |
| Bass | gewürfelte Stufen auf neun Rhythmen, danach von vier weiteren Würfel-Stufen verändert | 22 ausgeschriebene Riddims, Ton für Ton unangetastet |
| Bass-Pause im Riddim | 36 % | 31 % (jeder Riddim mindestens 28 %) |
| Timing | nur Rim (+18 ms) und Hat (+8 ms) liegen hinten; Skank und Bass starr | Rim +13 ms, Skank +9 ms, Bass +5 ms, Hat +5 ms (Mittel; Roots mehr, Digital fast nichts), Kick sitzt |
| Skank-Klang | ein einzelner Ton oder Synth-Akkord | Moll-Dreiklang aus echten Aufnahmen (Klavier, Orgel, Gitarre) |
| Echo-Würfe | in 9 von 13 Variationen – alle zwei Takte, 72 % der Liedzeit | nur am Phrasenende und in den Löchern; Riddim, Vokal, Drum & Bass trocken |
| Echo | sauber, jede Wiederholung gleich hell | Bandecho: dunkler, gesättigt, leicht schwankend |
| Übergänge | Becken, Rückwärts-Becken, Rauschfahne | ein Schlag Stille, Bandstopp, Hall-Fahne |
| Liedlänge | 3,0–4,4 min | 2,6–3,9 min (gleich viele Phrasen, doppelt so schnell gezählt) |

**Was du hörst**

- **Vier Spielarten** – der Würfel nimmt je Wurf eine: **Roots** (One Drop/Rockers, E-Bass, Klavier-Orgel-Skank, Orgel-Bubble,
  Melodica oder Bläser), **Steppers** (Kick auf jeder Viertel, Sub-Bass, Sirene), **Ethno-Dub** (Handtrommeln, Shaker, Sitar,
  Shehnai, Flöten, Kalimba, Handpan – oft mit Didgeridoo- oder Tanpura-Bordun) und **Digital** (Trommelmaschine, pulsender
  Synth-Bass).
- **Riddims mit Namen** (Steinweg, Tiefer Fluss, Zion-Tor, Karawane …): Bass, Trommel-Spielweise, Skank und Akkorde gehören
  zusammen und bleiben das ganze Stück. „Spur würfeln“ auf dem Bass gibt die Figur eines anderen Riddims über denselben Akkorden.
- **Das Mischpult spielt in Phrasen** von acht oder sechzehn Takten: Riddim, am Ende zwei Takte „Version“ – die Trommeln setzen auf der letzten Drei
  aus, die Rim schlägt in den Federhall, der letzte Skank fliegt ins Bandecho. Mit Melodie genauso: ihr letzter Ton fliegt.
  Dazwischen Echo-Loch, Drum & Bass, Hall-Fahne und Filter-Fahrt.
- **Bandecho** ist eine neue Echo-Art des Klang-Kerns (Einstellung „Echo-Art“: Digital · Bandecho). Der Dub stellt sie von
  selbst ein; alle anderen Stile bleiben beim bisherigen Echo. Du kannst sie in jedem Projekt umstellen.
- **Pausen:** in den Löchern trägt die Echo-Fahne – der Ton reißt nicht ab, ohne dass alles im Dauer-Hall schwimmt.

**Klang-Familie „Welt“** – im Klang-Regal ein eigenes Fach, in dem alles beisammen steht (die Klänge bleiben auch in ihren
alten Fächern): Tabla, Darbuka, Djembe, Udu, Conga, Bongo, Rahmentrommel, Cajon, Maultrommel, Gong, Nepal-Glocken, Shaker,
Fingerzimbel, Kalimba, Mbira, Balafon, Handpan, Zungentrommel, Klangschale, Sitar, Koto, Dan Tranh, Tanpura, Didgeridoo,
Shehnai, Panflöte, Okarina, Steeldrum, Ozeantrommel. Neu dazugekommen sind 52 Klänge (rund 10 MB): echte Aufnahmen aus der
Versilian Community Sample Library (Didgeridoo-Phrasen und -Bordun, Rahmentrommel mit der Hand, Darbuka leise, Nepal-Glocken,
Fingerzimbel, Gong, Ozeantrommel) und von Dr. Narayan Bhagawan Raikar (Sitar, Shehnai) – alles CC0, Herkunft in
`samples/frei/LIZENZ.md`. Für Klangschale, Zungentrommel, Udu, Tanpura und Maultrommel gab es keine frei nutzbare Aufnahme; sie
sind berechnet (und so in der Lizenzdatei gekennzeichnet). Die Welt-Klänge spielen im Ethno-Dub und – als Percussion, Melodie
oder Effekt – auch in Downtempo und Ambient-Techno mit.

**Für die Handy-Fassung** (Zweig `android`, wird dort nachgezogen): die neue Datei `dub.py` gehört in die Dateilisten
(`werkzeug/bauen.py` `PY_DATEIEN` und `web/kern.js`) – solange sie fehlt, würfelt „Dub“ dort als Dub-Techno statt abzustürzen;
der Klang-Kern hat einen neuen globalen Regler `dly_art` (Nummer 51, hinter `in_vor`); die neuen Klänge kommen mit `samples/frei`.

## Neu in Version 1.36 – Probe mitschreiben: die Tekk-Maschine schreibt mit

Im Mischpult, im DJ-Pult und in der Zentrale gibt es seit ZynSimple 11.61 den Schalter **„Probe mitschreiben“**: bei einer
echten Probe schreibt der Zynthian mit, was gespielt und was weitergeleitet wird, und sagt danach am Gerät, wo die Kette
hakt. Bisher schwieg die Tekk-Maschine dabei. Jetzt schreibt sie mit, **solange eine Probe läuft** – in dieselbe
Mitschrift. Es wird kein Ton aufgenommen.

**Schalter:** MENU → Abschnitt **„Takt und MIDI“** → Zeile **„Probe mitschreiben“**. Ein Tipp (oder SEL) schaltet, ohne
Rückfrage; die Zeile zeigt „aus“ oder „läuft seit 19:02 (12:40) · noch höchstens 107 min“. Es ist derselbe Schalter wie
im Mischpult (MIDI-Weg, ⇄ Apps, PAD dreimal) und in der Zentrale: eine Marke fürs ganze Gerät, sie übersteht
Programmwechsel und Neustart und endet nach höchstens 2 Stunden von selbst. Keine neue Taste, kein neues Licht.

**Was mitgeschrieben wird:**

| Was | Im Bericht |
|---|---|
| MIDI-Eingang | Noten je Anschluss und Kanal, erste/letzte Note, Clock da oder nicht, Tempo |
| Weitergabe (Thru) | was an die DIN-Buchse und an USB-Geräte hinausging, Zahl der weitergeleiteten Nachrichten |
| Ton | JACK da oder weg, Lücken (Aussetzer), Pegel-Spitze der Summe, Last |
| Bedienung | Tasten mit dem, was sie gerade tun („PLAY · Start (raster)“), Regler, Tipps aufs Bild – höchstens 40 Zeilen je Minute |
| Musik | Würfe, Stil, Tonart, Projekt, Fenster, spielt/steht, Takt-Quelle, jede Meldung oben im Bild |
| Fehler | „Fehler abgefangen“, „MIDI-Eingang wieder verbunden“, „JACK hat die Verbindung beendet“, „eng: …“ (das Ton-Protokoll) |

**Wo man es liest:** im Mischpult auf der Seite **Probe-Bericht** (PAD dreimal) und in der **Zentrale** (MIDI-Weg → Probe),
ab ZynSimple 11.65 mit einer eigenen Zeile im Klartext, zum Beispiel
„✓ Tekk: Handpan-Noten kamen an: 212 auf Kanal 1 · Clock von TR-8S: ja, 124 BPM · weitergegeben an DIN: 212 Noten ·
Ton: JACK da, 0 Lücken, Spitze −6 dB“. Im ganzen Bericht steht vor jeder Zeile, wer sie schrieb: `[Tekk-Maschine]`
(Oberfläche) oder `[Tekk-Maschine/Ton]` (Ton-Maschine).

**Auftrittssicher:** Geschrieben wird nur in einem eigenen Faden der gemeinsamen Bibliothek (höchstens alle 2 s eine
kleine Zeile, je Minute eine Zusammenfassung) – nie im Ton-Rückruf, nie im Faden der Oberfläche; dort wird nur im
Arbeitsspeicher gezählt. Steht die Karte, läuft alles weiter. **Ohne laufende Probe** ändert sich nichts: kein Zählen,
keine Datei; der Faden schaut nur alle 5 s, ob eine Probe begonnen hat. Ohne die gemeinsame Bibliothek ab ZynSimple
11.61 (nur Ersatzkopie oder eigener Weg) gibt es die Menüzeile nicht, und alles ist wie in 1.35. Im Dauertest ist der
Schalter gesperrt.

Technik: `mitschrift.py` (Oberfläche und Ton-Maschine), `zg.probe`. Test: `tests/probe_test.py` gegen die Bibliothek,
wie sie am Gerät installiert ist (`tests/zyngemeinsam/aktuell`, unveränderte Kopie aus ZynSimple 11.65).

## Neu in Version 1.37: Eingang (Handpan) hörbar · Kette hält · Synth-Klänge bewerten

### Eingang (Handpan) – an/aus, Lautstärke, Pegel

Vom Gerät gemeldet: „Die MIDI-Signale der Handpan werden weitergeleitet, aber ich konnte die Handpan nicht hören und es gab
keinen Lautstärkeregler dafür.“ **Ursache:** Der Pegel „Eingang“ stand in jedem Projekt ab Werk auf 0 und war nur eine Zeile
weit unten im Menü; dazu kann der Eingang der Soundkarte selbst zu sein (Zynthian V5: „ADC Left/Right Input“ = „No Select“) –
das hat die Tekk-Maschine bisher nie geprüft.

- **Wo:** **MENU**, ganz oben der Abschnitt **„Eingang (Handpan)“**: *hören an/aus* · *Lautstärke Eingang* · *Pegel am Eingang*
  (Balken: man sieht, ob überhaupt etwas ankommt – auch wenn der Eingang aus ist) · *Eingang→Hall* · *Eingang→Delay* ·
  *Soundkarten-Eingang* (antippen = prüfen und öffnen).
- **Schnellgriff:** **ALT halten + Regler 2** drehen = Lautstärke (aus 0 herausdrehen schaltet ein, auf 0 drehen schaltet aus),
  **drücken = an/aus** – eingeschaltet wird dabei mit dem Grundwert 100 %. Die Tastenkarte (ALT gehalten) zeigt den Stand.
- **Auf jeden Drehregler legbar:** Regler drücken + drehen (oder oben auf sein Feld tippen) → Fach „Eingang (Handpan)“ mit
  „Eingang (Handpan)“, „Eingang→Hall“ und „Eingang→Delay“.
- **Beim Einschalten** prüft die Maschine im Hintergrund die Soundkarte und öffnet den Eingang, wenn er zu ist (über die
  gemeinsame Bibliothek des Mischpults, wie dort „Eingang öffnen“). Die Meldung sagt, was geändert wurde. Findet sie keinen
  Eingangsregler oder bleibt es sechs Sekunden still, steht das im Klartext da („Kabel in der Eingangs-Klinke? Handpan laut
  genug?“). Nichts davon hält das Bild oder den Ton auf.
- **Ab Werk aus** – kein Rauschen und keine Rückkopplung ungefragt. An/aus und Lautstärke gehören jetzt **dem Gerät, nicht dem
  Projekt**: sie bleiben über Würfeln, Laden und Neustart. Wer den Eingang vorher aufgedreht hatte, behält ihn.
- **Übersteuert nicht:** Lautstärke bis 200 %; der Klang-Kern begrenzt den Eingang zusätzlich weich, bevor er in die Summe geht –
  auch mit +30 dB Mikro-Gain treibt er den Begrenzer am Ausgang nicht.
- Mikro-Gain, Autotune und „Eingang direkt hören“ stehen weiter unten unter „Mikrofon am Eingang“. Einschalten stellt
  „direkt hören“ an. **Swing** ist von ALT + Regler 2 ins Menü gezogen („Takt und MIDI“ → Swing); „Spur würfeln“ bleibt auf CTRL + F2.

### Kette hält

„Nur die Kette pausieren: das Lied läuft an der gewählten Variation weiter, schaltet aber nicht von selbst weiter.“

- **ZS3 halten + PLAY** oder der Knopf **„Kette läuft“** im Spielen-Fenster: die Kette **hält** – die laufende Variation
  wiederholt sich. Der Knopf heißt dann „Kette hält“ (gelb), PLAY leuchtet in der ZS3-Ebene gelb, oben in der Leiste steht „Kette hält“.
- Eine **andere Variation wählen** (antippen, ZS3 + Nummer) wechselt wie immer im Takt dorthin – und bleibt dort.
- **Nochmal** = die Kette läuft von dieser Stelle weiter.
- Fills und Entwicklung spielen in der gehaltenen Variation weiter, Übergänge zum nächsten Teil nicht.
- Würfeln löst das Halten (der neue Track läuft als Kette). Ist die Kette ganz aus, schaltet derselbe Griff sie ein;
  ganz ausschalten geht auf der Lied-Seite („Kette: an/aus“).

### Synth-Klänge bewerten und ausblenden

- Jeder Synth-Klang hat jetzt einen Namen aus dem, was man hört: **Aufgabe · Welle · Klangfarbe · Biss**, zum Beispiel
  „Acid · Säge · hell · scharf“ (Klangfarbe = wie weit das Filter offen ist: dunkel/warm/hell; Biss = Resonanz: weich/kernig/scharf).
- **„+ gut“ / „– raus“** gehen damit auch auf Synth-Spuren: CTRL + PLAY / CTRL + MENU, die Daumen im Klang-Fenster und – neu –
  in der **Wurfkarte** unter „Klänge“ (antippen = gut ⇄ offen, nach links drehen = raus; das gilt dort jetzt für alle Klänge).
- **„raus“ tauscht sofort:** die Spur bekommt die nächstgelegene Sorte (erst weniger Biss, dann dunkler, zuletzt eine andere
  Welle), die Noten bleiben. Der Würfel nimmt die verbannte Sorte nie wieder. „gut“ merkt sich Filter, Hüllkurve und Fett von
  jetzt; der Würfel nimmt die Sorte für diese Aufgabe öfter.
- **Wieder zulassen:** MENU → „Verbannte Klänge wieder zulassen ▸“ – eine Liste aller verbannten Samples und Synth-Sorten,
  antippen holt einen zurück.
- Im Bewertungs-Tagebuch steht statt „synth“ jetzt die Kennung („synth/Acid Säge hell scharf“).
- **Ganze Sorten:** Sind aus einer Klang-Unterfamilie (gleicher Name ohne Nummer, z. B. „psy Alien“) drei oder mehr verbannt,
  kommen ihre übrigen Klänge nur noch ein Viertel so oft (nicht verboten). Abschaltbar mit „Bewertungen beeinflussen den Würfel“.
- **Psycore und Dark Psy:** die schrillsten Effekte (Alien, Kreisch, Kettensäge, Quetscher) kommen auf der Effekt-Spur halb so
  oft, dafür mehr Blubber, Tropfen und Zap – siehe GENRES.md.

**Für die Handy-Fassung:** `geschmack.py` und `generator.py` bringen Kennung, Ausweichen und Unterfamilien mit; die Oberfläche
(`web/`) braucht die Knöpfe. Der Kern begrenzt den Eingang jetzt auch nach dem Pegel (am Handy ohne Wirkung, dort gibt es keinen Eingang).

## Neu in Version 1.38

Nur ein Test berichtigt (er las das Bewertungs-Tagebuch, bevor die Zeile geschrieben war) – am Gerät ändert sich gegenüber
1.37 nichts.

## Neu in Version 1.39 – Feinschliff: klingt fertig produziert

Viele Würfe klangen schon gut – es fehlte das letzte bisschen, das eine Produktion von einer Skizze trennt. 1.39 bringt es in
fünf Teilen. Alles ist **ab Werk an**; einstellen lässt es sich unter **MENU → „Klang – der Feinschliff“** (gleich unter dem
Mastering). Drehen ändert, **drücken (SEL, Regler oder antippen) stellt den Grundwert wieder her**.

| Zeile | Grundwert | Bereich | was sie tut |
|---|---|---|---|
| **Klänge stimmen** | an | an / aus | jeder Klang mit klarem Ton liegt auf den Cent in der Tonart |
| **Raum** | mittel · 50 % | aus … viel (5-%-Schritte) | Anteil des gemeinsamen Halls; 50 % = wie gemischt, 100 % = +4 dB |
| **Breite** | mittel · 50 % | schmal … viel | Hats, Flächen, Effekte breit – Bass, Kick, Melodie mittig |
| **Leben in den Drums** | mittel · 50 % | aus … viel | kein Schlag wie der andere (fest je Saat) |

Die vier stehen auch auf der Handy-Fernbedienung (Mastering) und in der Handy-App (☰).

### 1. Klänge stimmen

- Jeder mitgelieferte Klang mit klarem Ton hat eine **gemessene Tonhöhe** (`samples/merkmale.json`, Felder „ton“ und „sicher“).
  Neu ist die **Gegenprobe** (`werkzeug/stimmung_pruefen.py` → `samples/stimmung.json`: Note, Cent-Abweichung, Sicherheit, Urteil):
  eine zweite, unabhängige Messung (YIN über den *stabilen* Teil des Klangs plus Autokorrelation, `stimmen.py`). 687 von 1459
  tonalen Klängen sind von beiden bestätigt (im Mittel 3 Cent auseinander), **256 wurden verfeinert** (41 davon um 10 Cent und
  mehr: gezupfte und geschlagene Töne liegen direkt nach dem Anschlag höher als im Ausklang – sie wurden bisher zu tief
  gestimmt), **20 mit widersprüchlicher Messung werden nicht mehr gestimmt** (lieber unberührt als falsch).
- **Beim Würfeln und im Klang-Regal** wird wie bisher gestimmt: Melodie, Bass, Flächen auf den Grundton (in ganzen Lagen, auf den
  Cent), Trommeln mit Ton auf den nächsten Leiterton, **die Kick auf Grundton oder Quinte – höchstens 3 Halbtöne weit**, sonst
  bleibt sie.
- **Eigene Aufnahmen und Pack-Klänge ohne Messwerte** misst jetzt ein **Hintergrund-Faden** auf dem Gerät (er wartet, solange
  Musik läuft oder der Auftritts-Modus an ist, und hält nichts auf) und merkt sie sich in `stimmung.json` im Daten-Ordner. Legt
  man eine eigene Aufnahme mit klarem Ton auf eine Spur, wird sie in die Tonart gestimmt („auf D gestimmt (−3,00 Halbtöne)“).
  Unsichere Messungen gelten als „nicht tonal“ – solche Klänge werden nie angefasst.
- **Schalter aus:** Melodie-Klänge werden nur noch in ganzen Halbtönen in die Tonart gesetzt (ohne Cent-Korrektur), Kicks, Toms
  und Percussion bleiben, wie sie aufgenommen sind. Das Umschalten wirkt sofort auf den laufenden Track.

### 2. Ein gemeinsamer Raum

Der Hall war schon da (ein Send je Spur, Kick und Bass trocken). Neu im Klang-Kern – ohne zweiten Hall, fast ohne Rechenzeit:

- **Hochpass im Rückweg** (je Stil 170–360 Hz): kein Mulm mehr aus dem Hall.
- **Vorverzögerung** (8–34 ms): der Anschlag bleibt vorn, der Raum kommt danach – größere Räume, ohne dass es schwimmt.
- **Diffusion** (zwei Allpässe vor dem Hall): die Fahne von Snare und Percussion wird dicht statt zu flattern.
- **Ducking durch die Kick** (20–60 %): der Raum atmet mit dem Beat.
- **Die Hats bekommen ihren kleinen Anteil** (4–12 %) – sie standen bisher ganz trocken neben dem Raum der anderen.
- **Dämpfung je Stil** (Psy hell, Dub-Techno und Downtempo dunkel).

### 3. Bass und Breite

- Unter 120 Hz war die Summe schon mono (Bus und Mastering) – das bleibt und wird im Test geprüft.
- Neu: **Breite je Rolle**. Was Hats, Percussion, Flächen/Akkorde und Effekte in den Breiten-Weg geben, kommt 11 ms später und
  verwischt **nur auf die Seite** (links plus, rechts minus). In Mono hebt sich das genau auf – die Mono-Summe ist Wert für Wert
  dieselbe wie ohne Breite. Kick und Bass nie, Snare und Melodie kaum; die Melodie steht jetzt auch im Panorama mittig.
- Neu: **Mono-Wächter** im Mastering. Kommt so viel Hall, Echo und Breite zusammen, dass die Seite die Mitte einholt (Stereo-
  Korrelation unter etwa 0,3), nimmt er die Seite weich zurück. Ambient-Techno, Synthwave und Darkwave hatten vorher Stellen
  mit *negativer* Korrelation (in Mono löschte sich dort etwas aus) – jetzt nicht mehr.

### 4. Mess-Abgleich je Genre

`python3 werkzeug/abgleich.py` würfelt je Stil 12 Tracks, rechnet sie am echten Kern (Lied-Kette, Regie, Mastering „Auftritt“)
und misst Lautheit (LUFS), True Peak, Crest, Lautheits-Spanne, sieben Bänder plus Schärfe, Stereo-Korrelation und Breite je
Band, den Anteil und den Pegel jeder Spur, Gleichanteil und Clipping – gegen die **Zielkorridore je Stil**
(`werkzeug/abgleich_ziele.py`, begründet in GENRES.md). Was dabei herauskam, ist jetzt Würfel-Regel (`schliff.py`):

- **Die Kick hat ein Maß.** Die Kicks eines Stils lagen bis zu 7 dB auseinander; eine lange 808 oder eine reine Sub-Kick war bis
  zu 90 % der Energie, das Mastering zog alles andere um 15 dB herunter („nur Wumms, darüber dünn“). Jetzt: Nenn-Pegel je Stil
  (± 1,5 dB), ein Ausklang, der in den Takt passt, eine Obergrenze für die Tiefbass-Energie und etwas Sättigung für reine
  Sub-Kicks (in Dub, Downtempo und Hip-Hop bleibt die tiefe Kick, wie sie ist).
- **Die Melodie steht vorn.** In Downtempo, Ambient-Techno, Dub-Techno, Glitch-Hop, Dubstep und Synthwave lag sie 9–18 dB unter
  der Kick – jetzt je Stil dort, wo sie hingehört (Tabelle in GENRES.md). Die Dub-Techno-Akkorde und die zweite Flächen-Schicht im
  Downtempo sind hörbar statt nur gerechnet; die 303 im Acid ist der Star.
- **Hats** in den dumpfen Stilen 1–3,5 dB lauter – die Höhen kommen aus der Mischung, nicht aus dem Summen-EQ.
- **Ein lang stehender Bass** (808, Sub) tritt etwas zurück, ein gezupfter (Kontrabass, E-Bass) kommt vor.
- **Unten gehört der Platz Kick und Bass:** Flächen und Effekte bekommen einen Hochpass (85 bzw. 110 Hz) – ein Dröhnen oder
  Grollen legte sonst einen dritten Sub unter die Mischung.
- **Platz im Spektrum:** liegt eine helle Fläche im Bereich der Melodie, wird sie etwas dunkler und tritt 2 dB zurück.
- Was der Nutzer als „gut“ mit eigenen Einstellungen gemerkt hat, bleibt, wie er es wollte; Effekte werden nie hochgezogen.

Ein Test in der CI (`tests/abgleich_test.py`) prüft je Stil zwei Saaten gegen die Korridore.

### 5. Leben in den Drums

- Groove und Ghost-Notes je Stil-Familie gab es schon (zurückgelehnt in Dub, Downtempo, Hip-Hop; Psy als Maschine).
- Neu im Kern: **kein Schlag klingt wie der andere.** Snare, Hats und Percussion bekommen je Anschlag ein paar Cent Tonhöhe
  (Hats ± 14), einen Hauch Klangfarbe, ± 0,7 dB Pegel und einen um Bruchteile einer Millisekunde versetzten Anfang – wie ein
  Sampler mit mehreren Aufnahmen je Schlag (Round-Robin). Dazu je Stil ein kleiner **Timing-Verzug** (Psy, Hardtekk 0–0,3 ms;
  Dub, Hip-Hop bis 5 ms). Die Kick und alles Tonale bleiben genau.
- **Kein echter Zufall:** die Werte hängen nur an Saat, Spur und Schritt – dieselbe Saat klingt bei jedem Abspielen Wert für
  Wert gleich.

### Was sich sonst ändert

- Alte Projekte laden wie bisher. Raum, Breite und Leben wirken auch auf sie (sie stehen im Kern, nicht im Projekt); die
  Mischregeln gelten für neue Würfe. **Dieselbe Saat klingt anders als in 1.38** (anders gemischt, dieselben Noten und Klänge).
- Rechenlast des Kerns: rund 4 % mehr (am PC gemessen, sechs Stile, Muster „Voll“: im Median 127 → 133 µs je Block von 5333 µs). Am
  Zynthian selbst ist das noch nicht gemessen – die Last-Anzeige oben im Bild zeigt es.
- Der Begrenzer hält eine Spur mehr Reserve (Decke intern −1,46 statt −1,41 dBTP, Tiefpass davor bei 19 statt 20 kHz): die helleren
  Mischungen haben mehr Anteile dicht an der Nyquist-Grenze, dort schätzt er die Zwischenwerte knapper. −1 dBTP gilt weiter.
- Ein frisch gestarteter Kern beginnt immer im selben Zustand (auch Lückenfahne, Bandecho, Pads) – gleiche Saat = Wert für Wert
  derselbe Ton, auch in Werkzeugen und Tests mit mehreren Kernen in einem Prozess.
- **Für die Handy-Fassung:** neu sind `schliff.py` und `stimmen.py` (Dateiliste und Ladeliste) und `samples/stimmung.json`;
  `mastering.werte()` nimmt das Projekt als viertes Argument (Saat, Raum des Stils); die vier Einstellungen brauchen Zeilen in ☰.

## Neu in Version 1.40 – Eingängigkeit: Haken mit Gesicht

Der Würfel sucht sich jetzt den eingängigsten von fünf Hooks aus – und der Hook zieht sich durch das ganze Lied.

- **Was vorher fehlte:** Töne und Harmonie stimmten (seit 1.29), aber viele Motive liefen in gleichmäßigen Achteln über den
  Dreiklang – ohne rhythmisches Gesicht. Manche Lead-Art dampfte ein Motiv auf einen Ton je Takt ein. Und der Hook tauchte erst
  im Drop auf.
- **66 neue Haken** in der Bibliothek (alle eigen): Tonwiederholung, lang–kurz, Vorgriff, Lücke – meist zwei Takte als Frage und
  Antwort mit einem Höhepunkt. Namen wie „Kirmes“, „Mitsing“, „Fragezeichen“, „Leuchtkäfer“, „Kingston-Gruß“ (Liste in GENRES.md).
- **Der beste von fünf:** je Track würfelt die Melodie-Engine fünf Kandidaten und nimmt den mit der höchsten **Eingängigkeit**
  (acht Messwerte: Rhythmus kehrt wieder, Rhythmus-Profil, Akkordtöne auf den Vierteln, Kontur, Höhepunkt, Atem, Frage/Antwort,
  der Kopf kehrt wieder). Fest je Saat – gleiche Saat = gleicher Track.
- **Wo man es sieht:** MENU → Track-Blatt, Zeile „Melodie“: Lead-Art · Name des Hooks · Eingängigkeit in Prozent. Der Wert steht
  auch im Bewertungs-Tagebuch (`eingaengig`) – deine Urteile „gut/schlecht“ eichen damit die Messung.
- **Der Hook im Lied:** das Intro deutet ihn leise an (nur der Kopf; nicht im Dub) · der Breakdown hält seine tragenden Töne auf
  seinen Einsätzen · der Rolling-Arp hat ein Gate über den ganzen Takt (drei-drei-zwei) · die tragende Linie atmet am Ende jeder
  Zwei-Takt-Hälfte (Psycore bleibt gebunden, wie gehabt).
- **Bedienung:** nichts Neues zu lernen – keine neue Taste, kein neuer Regler, keine Einstellung.
- **Fernbedienung am Handy (Port 8085):** zwei neue Knöpfe unter „Stumm-Szenen“ – **Kette hält ⟳ / Kette läuft** (wie ZS3 + PLAY)
  und **Eingang (Handpan): an/aus** (dieselbe Einstellung wie am Gerät).
- **Dieselbe Saat klingt anders als in 1.39:** dieselben Klänge, dieselbe Harmonie und Liedform, aber eine andere (bessere) Melodie.
  Alte Projekte laden unverändert (ihre Noten stehen im Projekt).
- **Rechenlast:** nur beim Würfeln (fünf Kandidaten statt einem: am PC 45 → 58 ms je Wurf), nichts im Ton-Kern.
- **Messen:** `python3 werkzeug/ohrwurm_messen.py [Würfe] [--art Instrumente] [--repo ÄLTERER_STAND]`, Test `tests/ohrwurm_test.py`.
  `werkzeug/abgleich.py` kennt jetzt `--art` (Würfel-Art).
- **Für die Handy-Fassung:** neu ist `ohrwurm.py` (Dateiliste und Ladeliste); fehlt die Datei, würfelt die Engine wie bis 1.39.

### Warum es nicht beliebig eingängiger geht

- **Kein Gesang, kein Text.** Die stärksten Ohrwürmer hängen an Stimme und Worten. Gesang kommt nie automatisch in gewürfelte
  Tracks (so gewollt) – der Hook muss allein mit Tonhöhe und Rhythmus auskommen.
- **Regeln statt Gehör.** Der Würfel setzt Handwerk um (Wiederholung, Gestalt, Auflösung) und misst es. Ob eine Melodie *berührt*,
  kann er nicht hören – dafür bräuchte es ein gelerntes Modell (viel größer, als ein Zynthian im Auftritt rechnen sollte) oder
  dein Urteil. Darum zählt die Bewertung auf dem Track-Blatt: sie ist das einzige echte Ohr im System.
- **16 Schritte je Takt, ein Ton zur Zeit.** Keine Triolen, kein Vorschlag zwischen den Schritten, keine zweite Lead-Stimme – das
  Raster des Sequenzers begrenzt, wie „gespielt“ eine Linie klingen kann.
- **Vier Takte, dann von vorn.** Ein produziertes Lied entwickelt seine Melodie über 16 oder 32 Takte; hier variieren die Teile
  denselben Vier-Takter. Das ist für Techno und Psy stilgerecht, für Downtempo und Dub wäre mehr drin.
- **Der Klang trägt die halbe Miete.** Ein Hook wirkt mit dem richtigen Lead-Klang; die Maschine wählt aus dem Vorrat (Synth des
  Kerns, freie Aufnahmen) – ein eigens gebauter Lead-Patch je Track entsteht nicht.

## Neu in Version 1.41 – Genres geschärft: Instrumente vorn, Dub-Techno mit Puls

- **Instrumente, Orchester, Verträumt:** spielt eine Aufnahme die Melodie oder die Akkorde, steht sie jetzt hörbar vorn. Bis 1.40
  lag sie in Tekk, Techno und den Psy-Stilen 5–13 dB unter dem Ziel – der Hook war kaum zu hören, die Mischung bestand aus Kick
  und Bass. Gefunden durch die erste Messung dieser Würfel-Arten (432 Tracks; 204 → 174 außerhalb der Korridore).
- **Dub-Techno:** der Akkord schlägt in jedem Takt mindestens zweimal neben dem Schlag (elf Figuren), ein Schlag betont – so
  schaukelt er sich mit dem Echo auf. Bass nur tief und rund, mit etwas Sättigung; keine Solo-Bläser als Melodie.
- **Ambient-Techno:** Flächen-Aufnahmen 6 dB, Melodie-Aufnahmen 2 dB weiter vorn; eine Fläche ist nie eine kurz angerissene Aufnahme.
- **Techno:** etwas weniger basslastig (Bass 1 dB zurück, Hats, Melodie und Stab 1 dB vor).
- **Hi-Tech:** der Rolling-Arp kommt seltener (von dir zweimal schlecht bewertet).
- **Echo-Antwort** nimmt nur noch rhythmische Motive (aus langen Tönen blieb sonst ein Zwei-Ton-Signal).
- **Korrigiert aus 1.40:** die Intro-Andeutung des Hooks hängt nicht mehr an der Liedform (gleiche Saat = gleiche Muster in jeder
  Form), ist nie dichter, als das Intro erlaubt (höchstens vier Töne), und entfällt in Synthwave und Darkwave. 1.40 kam deshalb
  nie auf „Stabil“.
- **Dieselbe Saat klingt anders als in 1.40**, wo eine Aufnahme Melodie oder Akkorde spielt (anders gemischt), und im Dub-Techno
  (andere Akkordfigur, andere Klänge). Alte Projekte laden unverändert. Keine neue Bedienung, keine Rechenlast im Kern.
- Einzelheiten und Zahlen: GENRES.md („Instrumente vorn“ und je Stil „Geschärft in 1.41“).

## Neu in Version 1.42

- **Hi-Tech ohne Intro-Andeutung:** die Nachmessung der Würfel-Art Klassisch zeigte, dass der angedeutete Hook im Hi-Tech-Intro den
  ganzen Track 0,5 LU lauter und die Lautheits-Spanne 2,5 LU größer machte (6 von 12 Würfen knapp über dem Lautheits-Fenster).
  In Psytrance und Tekk ändert die Andeutung nichts an der Lautheit (gegengemessen) – dort bleibt sie.

## Neu in Version 1.43

- **Psy-Familie ohne Intro-Andeutung** (Psytrance, Dark Psy, Psycore, Psy-Bounce – Hi-Tech schon seit 1.42): in einzelnen Würfen
  war das Intro mit dem angedeuteten Hook 6–8 dB lauter als der Drop (gemessen an Psycore und Dark Psy). Die Intros dieser Stile
  sind für eine leere Melodie-Spur gebaut; sie bleiben, wie sie bis 1.39 waren. Die Andeutung gibt es weiter in Tekk, Hardtekk,
  Techno, Acid, Ambient-Techno, Downtempo, Dub-Techno, Hip-Hop, Dubstep und Glitch-Hop (dort Lautheit unverändert).

## Neu in Version 1.44 – Melodie-Bögen und zweite Stimme

Bis 1.43 spielte die Melodie jeder Variation eine Phrase über vier Takte – dann von vorn. Jetzt gibt es eine zweite
**Spielmethode**: die Melodie als **Bogen über 8 oder 16 Takte**. Und – getrennt davon wählbar – eine **zweite Stimme**.
Beides lässt sich am laufenden Track umschalten; die alte Spielweise bleibt Ton für Ton erhalten.

### Melodie-Bögen: „Kurz (4 Takte)“ oder „Bögen“

- **Kurz (4 Takte)** ist genau das Verhalten von 1.43: dieselbe Saat gibt Note für Note denselben Track (ein Test hält das an
  216 Würfen fest).
- **Bögen** (Grundwert für neue Würfe): aus der 4-Takt-Phrase jeder Variation wird eine lange Linie –
  - **Periode:** der Vordersatz endet offen (Quinte oder Sekunde), der Nachsatz schließt auf dem Grundton. In Intro, Breakdown
    und Groove bleibt die Frage offen – die Antwort bringt der Drop.
  - **Entwicklung:** Hook → Hook variiert → Steigerung (eine Akkord-Sprosse höher, Durchgänge) → Entspannung (nur die
    Gerüsttöne, lang). Der Hook selbst steht fast immer wörtlich im Bogen.
  - **ein Höhepunkt** je Bogen (ein einziger höchster Ton, bei etwa zwei Dritteln), **Atempausen** zwischen den Halbsätzen,
    und die Anschläge werden zum Höhepunkt kräftiger und danach wieder leichter.
  - Die **Regie** führt den Filter der Melodie mit (öffnet sich zum Höhepunkt), einen Hauch Pegel und am Ende etwas mehr Hall
    – nur wenn „Entwicklung innerhalb der Teile“ nicht aus ist.
- **Dieselbe Saat = derselbe Track in beiden Methoden:** Stil, Tempo, Tonart, Klänge, Trommeln, Bass, Akkordfolge und Liedform
  sind gleich – nur die Gestaltung der Melodie unterscheidet sich. Beide Fassungen stehen im Projekt.
- **Länge je Stil:** Ambient-Techno, Downtempo, Dub, Dub-Techno, Synthwave, Darkwave 16 Takte · Tekk, Hardtekk, Techno, Acid,
  Psy-Bounce 8 Takte · Psytrance, Dark Psy, Psycore, Hi-Tech 8 oder 16 (gewürfelt) · Hip-Hop, Dubstep, Glitch-Hop 8 Takte als
  Ruf und Antwort. Ein Bogen wird nie mitten abgeschnitten: steht eine Variation in der Lied-Kette nur für 8 Takte, ist ihr
  Bogen 8 Takte lang; für weniger als 6 Takte bleibt die kurze Phrase. Aufbauten und Outro behalten ihre eigene Dramaturgie.
- **Formen** (je Saat gewürfelt, die Wurfkarte nennt sie): Welle · Aufstieg · Gipfel und Abstieg · Antwort im Drop · Atem ·
  Ruf und Echo · Schichtung · Lead-Verlauf · Sog · Frage und Antwort · Steigerung · Treppe · Ruf und Antwort · Doppelruf.
  Was sie tun, steht in GENRES.md („Melodie-Bögen“).
- **Der beste von fünf** gilt jetzt für den ganzen Bogen (Handwerk je Phrase, Wiederkehr des Hooks, Höhepunkt, Periode, Atem,
  Verlauf).
- **„Kette hält“** (ZS3 + PLAY) wiederholt den ganzen Bogen; eine von Hand gewählte Variation spielt ihren Bogen, solange sie läuft.
- **Melodie von Hand geändert** (Raster, Spur würfeln, Figur): diese Variation spielt wieder genau ihr Muster, ihr Bogen
  ruht. Einmal Kurz ⇄ Bögen umschalten rechnet die Bögen neu – zur geänderten Melodie.

### Zweite Stimme: aus · im Drop · durchgehend

Eine leise Begleitstimme zur Melodie (Grundwert: **im Drop** – nur in Voll, Voll 2, Voll 3 und Gipfel). Sie funktioniert in
„Kurz“ wie in „Bögen“. Je Stil gewürfelt, fest je Saat, in der Wurfkarte benannt:

| Art | was sie tut |
|---|---|
| **Antwort** | füllt die Atempausen des Hooks: zwei, drei Töne im Rhythmus seines Kopfs, tiefer; blieb die Melodie offen, löst sie auf |
| **Parallele** | Terz oder Sexte unter der Melodie, in der Leiter (nie in der Psy-Familie) |
| **Gegenstimme** | lange Töne in Gegenbewegung: steigt die Melodie, sinkt sie |
| **Schatten** | die tragenden Töne der Melodie eine Oktave tiefer, weich |
| **Bordun** | Orgelpunkt: der Grundton der Tonart liegt (folgt den Akkorden nicht) – passt zu Didgeridoo und Handpan |
| **Umspielung** | gebrochene Akkordtöne auf den „Und“-Zählzeiten unter langen Tönen |

Sie liegt immer **unter** dem klingenden Melodieton (keine Stimmkreuzung) oder spielt in seinen Pausen, hat auf den schweren
Zeiten keine Sekunde gegen die Melodie und keinen Halbton gegen den Bass, steht rund 6 dB unter der Melodie, leicht seitlich
und etwas dunkler. Sie schweigt, wenn die Melodie schweigt (Spur stumm, „Melodie weg“, Break, Fill).

**Technik:** Alle acht Spuren sind vergeben. Die zweite Stimme ist darum eine neunte, unsichtbare Stimme im Klang-Kern: sie
leiht sich den Klang der Melodie-Spur (mit anderer Welle bzw. dunkler) – oder, wenn Melodie und Akkord-Spur beide Synths sind,
für Gegenstimme, Bordun und Umspielung den Klang der Akkord-Spur als Einzelton. Keine Spur wird geopfert, das Raster bleibt,
wie es ist. Im Raster ist sie nicht zu sehen und nicht von Hand zu ändern.

### Wo man umschaltet

| | Melodie-Bögen | Zweite Stimme |
|---|---|---|
| **Am schnellsten** | **ZS3 halten + Regler 3 drücken** (Kurz ⇄ Bögen) | **ZS3 halten + Regler 4 drücken** (aus → im Drop → durchgehend) |
| Wurfkarte (Tipp auf den Namen oben) | Zeile „Melodie-Bögen“ antippen | Zeile „Zweite Stimme“ antippen |
| MENU → „Melodie: Bögen und zweite Stimme“ | Zeile „Melodie-Bögen“ | Zeile „Zweite Stimme“ |

Die Wahl gilt **für den laufenden Track** (sie wird mit dem Projekt gespeichert) **und für alle neuen Würfe**. Am laufenden
Track wechselt der Kern **am Phrasenende** (spätestens nach vier Takten, taktgenau, klingende Töne laufen aus – nichts reißt
ab). **Rückgängig** (ALT + BACK) holt den Stand davor zurück. Die Tastenkarte (ZS3 gehalten) zeigt an Regler 3 und 4, wohin
der nächste Druck schaltet.

| Einstellung | Grundwert | Werte |
|---|---|---|
| Melodie-Bögen | Bögen | Kurz (4 Takte) · Bögen |
| Zweite Stimme | im Drop | aus · im Drop · durchgehend |

### Der Direktvergleich (A/B)

1. Einen Track würfeln und laufen lassen (am besten mit Lied-Kette, damit Drop und Breakdown kommen).
2. **ZS3 halten + Regler 3 drücken:** oben steht „Melodie: Kurz (4 Takte) – ab dem Phrasenende“. Nach höchstens vier Takten
   spielt derselbe Track seine kurze Phrase. Nochmal drücken: „Bögen · Welle (16 Takte)“. So oft hin und her, wie du willst –
   alles andere am Track bleibt gleich.
3. Für einen ganzen Bogen im Vergleich: **ZS3 + PLAY** („Kette hält“) auf dem vollen Teil, 16 Takte hören, umschalten, wieder
   16 Takte hören.
4. Dasselbe mit der zweiten Stimme: **ZS3 halten + Regler 4 drücken**.

**Wenn du selbst Handpan dazu spielst** und es zu voll wird: ZS3 + Regler 4 bis „aus“ und ZS3 + Regler 3 auf „Kurz“ – zwei
Griffe, kein Menü. (Der Bordun und die Gegenstimme lassen am meisten Platz, die Parallele am wenigsten.)

### Was bleibt, was sich ändert

- **Alte Projekte laden unverändert** (= Kurz, zweite Stimme aus). Umschalten rüstet Bögen und zweite Stimme nach.
- **Rechenlast:** Bögen kosten im Kern nichts; die zweite Stimme ist eine weitere Synth- bzw. Sample-Stimme (gemessen am
  ganzen Track unter einem halben Prozentpunkt).
- **Mischung:** im Mess-Abgleich (90 Tracks je Fassung) bleibt die Zahl der Tracks außerhalb der Korridore gleich (12 mit
  „Kurz“, 11 mit „Bögen“, 12 mit „Bögen“ und zweiter Stimme durchgehend). Die Melodie hat in „Bögen“ wegen der Atempausen
  einen etwas kleineren Anteil an der Mischung (im Mittel 0,4 dB), ist aber gleich laut, wenn sie spielt.
- **Grenzen:** Die Akkordfolge ist in beiden Methoden dieselbe (sie läuft weiter über ihre vier oder acht Takte) – der Bogen
  entwickelt die Melodie, nicht die Harmonie. Die zweite Stimme hat keinen eigenen Klang-Regler; ihr Pegel hängt am Klang und
  liegt gemessen meist 4–8 dB unter der Melodie (70 von 90 Würfen, Mittel 6,5 dB), in einzelnen Würfen weniger oder mehr.
- Werkzeug für Hörproben: `python3 werkzeug/bogen_hoerprobe.py ORDNER` (je Stil derselbe Track als Kurz, Bögen, Bögen mit
  zweiter Stimme) · Messung: `werkzeug/abgleich.py --methode bogen --zweit immer`.

## Neu in Version 1.45

- *(Berichtigung, nachgetragen in 1.56: Hier stand, das Hörproben-Werkzeug `werkzeug/bogen_hoerprobe.py` schreibe die
  Bogen-Messung „jetzt“ unter eigenem Namen in `messwerte.json`. Das war schon vorher so und gehörte nicht in die Liste der
  Neuerungen – es ist ein Entwickler-Werkzeug und am Klang und an der Bedienung ändert es ohnehin nichts.)*
- Der Test „Kurz = 1.43 Note für Note“ vergleicht die Anzeige-Zahl „eingängig … %“ nicht mehr mit: sie ist eine gerundete
  Summe und fällt je nach Python-Fassung in der zweiten Stelle anders aus (ein Wurf von 216 – schon in 1.43). Die Noten sind
  unter Python 3.11 und 3.13 gleich; die Prüfsummen stammen jetzt direkt aus dem Stand 1.43.
- 1.44 selbst kam deshalb nicht auf „Stabil“ – mit 1.45 kommen Bögen und zweite Stimme auch dort an.

## Neu in Version 1.46 – Verbannte Synth-Sorten kommen wirklich nicht wieder · wärmere Synths · Synth-Helligkeit

Vom Handy gemeldet (Dark Psy): „Die ganzen Synth-Töne, so was wie die Säge, klingen alle immer sehr schrill und eher unpassend.
Ich habe die jetzt alle schon rausgeworfen und trotzdem erscheinen sie noch.“

### Der Fehler: „raus“ galt nicht am fertigen Track

Belegt an den Bewertungen vom 15.12.2026: in 90 Sekunden alle 27 Sorten der Aufgabe „Acid“ verbannt (eine nach der anderen,
jedes „raus“ tauschte auf die nächste) – und der Wurf acht Minuten später trug wieder „Acid · Säge · dunkel · scharf“.
Nachgestellt mit 200 Würfen je Stil:

| Bann-Liste | bis 1.45: Würfe mit einer verbannten Sorte | ab 1.46 |
|---|---|---|
| seine 27 Sorten „Acid“ | **jeder** Wurf mit Synth-Melodie: Dark Psy 108 von 108, Psycore 109/109, Psytrance 108/108, Hi-Tech 200/200, Psy-Bounce 97/97, Acid 200/200 | 0 |
| nur alles Helle und Scharfe | fest im Track 0 – aber hörbar wieder da über Filterfahrt, Regie, zweite Stimme oder knapp unter der Schwelle: Hi-Tech 200/200, Acid 197/200, Psy-Bounce 137, Psytrance 92, Dark Psy 90, Psycore 68 | 0 |

Vier Ursachen:

1. **Alle Sorten einer Aufgabe verbannt → der Würfel nahm still die gewürfelte, also eine verbannte.** Jetzt: die Melodie
   bekommt **eine Aufnahme statt des Synths** (ein Instrument wie bei der Würfel-Art „Instrumente“). Nur das Genre Acid behält
   seine Linie – als **dunkelste, weichste Fassung** (Dreieck, dunkel, weich, wenig Zerre). Beides steht in der **Wurfkarte**.
   Eine Aufgabe gilt schon als ganz verbannt, wenn 18 ihrer Sorten hinausgeworfen sind – wer eine nach der anderen verbannt,
   will dort keinen Synth.
2. **Der Bann wurde nur einmal geprüft, direkt nach der Klangwahl.** Danach fuhren die Filterfahrt in „Voll 3“ (+25 %), die
   Regie (Resonanz +18 % im Aufbau, Filter-Welle im Drop), der Bogen und die zweite Stimme (andere Welle) eine erlaubte Sorte
   hörbar in eine verbannte. Jetzt läuft die Prüfung **am fertigen Track** – nach Schliff, Bogen und zweiter Stimme – und bei
   jedem „raus“, beim Festhalten, beim Umschalten Kurz ⇄ Bögen und beim Start mit dem gemerkten Stand. Filterfahrten werden
   gedeckelt, die Regie bekommt je Stimme einen Spielraum, die zweite Stimme nimmt notfalls die Welle der Melodie.
3. **Schwellen:** Filter 51 % hieß „warm“, klang aber wie das verbannte „hell“ (ab 52 %). Jetzt hält der Klang Abstand zu einer
   Schwelle, hinter der Verbanntes liegt.
4. **Nur die genaue Kennung zählte.** Jetzt gibt es – wie bei den Unterfamilien der Samples – **Richtungen**: drei verbannte
   Sorten „Säge … hell …“ (egal in welcher Aufgabe) → Säge kommt nirgends mehr hell; drei verbannte „… scharf“ → nichts
   Scharfes mehr; sechs von neun Sorten einer Welle in einer Aufgabe → dort die ganze Welle. Der Bass ist ausgenommen (für ihn
   zählen nur seine eigenen Urteile), ausdrücklich gute Sorten bleiben. Richtungen gelten nur mit „Bewertungen beeinflussen den
   Würfel“; ausdrücklich Verbanntes bleibt immer draußen.

Die Bann-Liste wurde richtig gespeichert und geladen (auch am Handy über den schnellen Start) und gilt in allen Stilen – daran
lag es nicht. Nicht angefasst werden von Hand gespeicherte Projekte („Laden“) und Klänge, die man selbst aus dem Regal nimmt
oder am Regler einstellt: das ist eine eigene Entscheidung. Während eines Würfel-Übergangs gleitet der Filter des alten Tracks
noch ein paar Takte aus.

### Warum die Synths schrill waren – gemessen

Jede Synth-Stimme einzeln am Klang-Kern (`werkzeug/synth_messen.py`, sechs Saaten je Stil):

- **Nicht die Oszillatoren:** Säge und Rechteck sind bandbegrenzt (PolyBLEP); neben den Obertönen liegen −46 dB (C4) bis −36 dB
  (C7). Auch die Zerre hinter dem Filter erzeugt bei gehaltenem Ton kein hörbares Aliasing (−64 dB).
- **Das Filter:** Resonanz bis 97 % plus Akzent ergab eine Spitze von **+28 dB**, die mit der Filter-Hüllkurve (Hub bis 75 %)
  bei jedem Anschlag durch 2–6 kHz fuhr – und dahinter die Zerre (bis 55 %) samt Begrenzer, die aus der Spitze Obertöne machen.
- **Die Lage:** die Figuren (Oktavsprünge, Wirbel) reichten bis D7 (MIDI 98), 95 % der Töne lagen in einzelnen Würfen bis A6.
- **Die Würfel-Bereiche:** in Psycore, Psytrance und Tekk war die Hälfte der Melodien „hell“; der Anteil 2–5 kHz an der Stimme
  lag bei −10 bis −15 dB.

### Was sich geändert hat

**Im Kern** (alle Synth-Stimmen, der Bass bleibt Wert für Wert gleich):
- **Resonanz gedeckelt:** unter ~1 kHz darf sie beißen (+14 dB über dem Durchlass), je weiter das Filter offen ist, desto
  weniger (ab ~8 kHz +3 dB).
- **Höhen-Abfall** hinter Filter und Zerre: 6 dB je Oktave ab 6,5 kHz.
- **Lage:** über C5 wird jede Synth-Stimme je Oktave 1,5 dB leiser; das Filter der Melodie geht ein Stück mit der Tonhöhe mit.
- **Neue Welle „Dreieck“** (vierte neben Säge, Rechteck, Sinus): weich, mit der leicht verstimmten Säge daneben („Fett“) als
  Mischform. Kennungen heißen dann z. B. „Acid · Dreieck · warm · weich“.
- Rechenlast: ein einpoliges Filter und ein paar Rechnungen je Synth-Stimme mehr – gemessen kein Unterschied (die Synth-Spuren
  allein brauchen vorher wie nachher rund 2 % der Echtzeit; die Messung streut stärker als die Änderung). Nichts davon wartet
  oder holt Speicher.

**Im Würfel:** Filter-Bereiche der Synth-Melodien tiefer, weniger Resonanz und Hüllkurven-Hub, weniger Zerre; „hell + scharf“
kommt in Dark Psy, Psycore, Psytrance und Hi-Tech nicht mehr vor; in Dark Psy und Psycore singt oft das Dreieck („Tragend“ und
„Ruf“ bleiben, mit weichem Klang); Stabs etwas dunkler; die Filterfahrt in „Voll 3“ öffnet 15 statt 25 %; eine sehr hoch
liegende Melodie rückt eine Oktave tiefer (genauer ab 1.47, siehe dort). Damit die dunklere Melodie hörbar bleibt, hebt der Feinschliff ihren
Pegel leicht (bis 2 dB), nicht ihre Helligkeit. **Die Noten jedes Wurfs sind dieselben wie in 1.45** (216 Würfe im Test).

| Synth-Melodie (einzeln, Mittel aus 6 Saaten) | Schwerpunkt | Anteil 2–5 kHz | Anteil 5–10 kHz |
|---|---|---|---|
| Dark Psy | 718 → 593 Hz | −14,9 → −17,9 dB | −23,5 → −29,8 dB |
| Psycore | 925 → 722 Hz | −12,6 → −16,6 dB | −21,9 → −28,6 dB |
| Psytrance | 927 → 631 Hz | −12,2 → −16,1 dB | −20,9 → −28,2 dB |
| Hi-Tech | 1140 → 679 Hz | −10,5 → −15,1 dB | −17,3 → −25,8 dB |
| Tekk | 708 → 556 Hz | −13,7 → −16,4 dB | −21,4 → −27,2 dB |
| Acid | 883 → 638 Hz | −12,4 → −15,9 dB | −18,6 → −26,9 dB |

### Synth-Helligkeit – selbst nachregeln

**ADMIN → Mastering → „Klang – der Feinschliff“ → „Synth-Helligkeit“**: drehen = dunkler … heller (0 … 100 % in 5-%-Schritten),
**drücken = Grundwert 40 %**. Wirkt sofort und gleitend auf alle Synth-Stimmen (Filter und Höhen-Abfall; der Bass folgt halb),
gilt fürs Gerät, nicht fürs Projekt. Ganz dunkel schließt die Filter um gut eine Oktave, ganz hell öffnet sie um zwei – wer den
Klang von 1.45 vermisst, dreht Richtung 70–80 %.

| Einstellung | Grundwert | Bereich | Schritt | Wo |
|---|---|---|---|---|
| Synth-Helligkeit | 40 % | 0 … 100 % | 5 % | ADMIN → Mastering → Feinschliff (Handy: ☰ → Mastering) |

Nur gemessen, nicht gehört: alle Werte oben stammen aus der Rechnung am Kern. Hörproben vorher/nachher gleicher Saat liegen
bei der Entwicklung (`synth-hoerproben`).

## Neu in Version 1.47 – Nachtrag zu 1.46 (Lage der Synth-Melodie, endgültige Messwerte)

- **Lage vorsichtiger:** 1.46 rückte eine Synth-Melodie eine Oktave tiefer, sobald ihr Gerüst über C6 reichte. Im breiten
  Mess-Abgleich (72 Tracks) lag dadurch eine Melodie zu tief (Psytrance, Saat 24: Mitte bei G4, die tiefen Töne am Bass – zu
  viel 200–400 Hz). Jetzt entscheidet allein die fertige Linie: tiefer nur, wenn 95 % ihrer Töne sonst über D6 lägen **und**
  ihre Mitte danach nicht unter Gis4 fällt **und** ihre tiefen Töne klar über dem Bass bleiben. Weit gespannte Linien bleiben
  oben. Würfe, deren Melodie über E6 reicht: Hi-Tech 40 % → 20 %, Psycore 45 % → 38 %, Dark Psy 12 % → 8 %, Psytrance 10 % → 7 %.
- **Dafür im Kern:** über C6 schließt das Filter jeder Synth-Stimme wieder ein Stück (zusätzlich zu den 1,5 dB je Oktave
  weniger Pegel über C5) – ganz oben klingt nichts mehr grell.
- **Endgültige Messwerte der Synth-Melodie** (einzeln am Kern, Mittel aus sechs Saaten, 1.45 → 1.47):

| Stil | Schwerpunkt | Anteil 2–5 kHz | Anteil 5–10 kHz |
|---|---|---|---|
| Dark Psy | 718 → 593 Hz | −14,9 → −17,9 dB | −23,5 → −29,8 dB |
| Psycore | 925 → 720 Hz | −12,6 → −16,6 dB | −21,9 → −28,7 dB |
| Psytrance | 927 → 745 Hz | −12,2 → −15,0 dB | −20,9 → −27,1 dB |
| Hi-Tech | 1140 → 832 Hz | −10,5 → −13,7 dB | −17,3 → −24,6 dB |
| Tekk | 708 → 605 Hz | −13,7 → −15,9 dB | −21,4 → −26,7 dB |
| Acid | 883 → 637 Hz | −12,4 → −15,9 dB | −18,6 → −26,9 dB |

- **Summe:** Mess-Abgleich über 72 Tracks (alle 18 Stile, vier Saaten) – Tracks mit Ausreißern 7 → 7 (Hardtekk 23 ist keiner
  mehr, Psytrance 24 neu und knapp: Mitten 0,1 dB über, Luft 0,5 dB unter dem Korridor). Die Präsenz (2–5 kHz) der Summe
  liegt in den Synth-Stilen 0,3–2,8 dB tiefer (am meisten in Psytrance), die Lautheit bleibt (−11,6 … −12,0 LUFS).
- Bann und Bedienung wie in 1.46 beschrieben. Mit 1.47 kommt beides auch im Kanal „Stabil“ an (1.46 trug eine
  Workflow-Änderung und wurde deshalb nicht automatisch dorthin gestellt).

## Neu in Version 1.48 – Mitspielen: „Tekk hört zu“

Die Tekk-Maschine hört deiner Handpan zu: Sie dünnt die Melodie aus, sobald du spielst, und antwortet in deinen Pausen.
Gedacht für die Bühne – die Neotone schickt ihre Noten über die DIN-Buchse, die TR-8S gibt den Takt. **Ab Werk aus** (du
entscheidest); nur am Zynthian, denn nur dort kommen MIDI-Noten an.

**Einschalten:** MENU → Abschnitt „Mitspielen: Tekk hört zu“ – oder **MIXER halten + REC** (die Taste leuchtet grün,
solange es an ist, und sagt, wie stark Platz gemacht wird). In der Leiste steht dann klein „hört zu · du spielst“ bzw.
„hört zu · antwortet“ oder „hört zu · Pause“ – kein Dialog, keine Rückfrage.

**1. Erkennen.** Aus deinen Anschlägen entsteht eine geglättete Spielaktivität (Anschläge je Takt, Anschlagstärke).
Daraus „du spielst“ / „Pause“ mit Hysterese, alles taktbezogen: Zum Einsetzen genügen zwei Anschläge in einem
Dreiviertel-Takt (oder ein Akzent), zum Aufhören eine ganze Pause – **„Pause ab“** ½ · 1 · 2 Takte. Ein einzelner Ton
zwischendurch ändert nichts; ein kurzer Wirbel zählt als Spiel und ist danach gleich wieder vorbei. Gilt im MIDI-Weg ein
„Kanal rein“, zählt nur dieser Kanal (die Keytar auf einem anderen Kanal stört nicht). Kommen keine Noten, passiert nichts
– das Menü sagt „keine Handpan-Noten gesehen“.

**2. Platz machen** (weich, taktgenau, nie abrupt – hinein über einen Takt, wieder heraus über zwei):

| Stärke | Melodie-Spur | zweite Stimme |
|---|---|---|
| leicht | −5 dB, Filter etwas zu | aus |
| mittel | −6 dB, Filter zu, **ausgedünnt** (nur noch Hook-Kopf und lange Töne statt Läufe) | aus |
| ganz | pausiert (Pegel 0) – Akkord/Fläche, Drums und Bass laufen weiter | aus |

Dazu wird der Bereich deiner Handpan frei: Akkord/Fläche −1,4 dB und etwas dunkler, die Effekt-Spur (Stab-/Effekt-Würfe)
−2,5 dB und ausgedünnt. Alles läuft über die Versätze der Regie – kein Ton wird abgeschnitten, es kommen nur keine neuen
dazu, und klingende Töne laufen aus.

**3. Antworten** in deinen Pausen – immer auf der Eins des nächsten Takts, höchstens 1–2 Takte (nie länger als deine
Phrase), als Zusatzmuster auf der Melodie-Spur; deine gespeicherte Variation bleibt unangetastet:

- **Hook** – der Kopf des Track-Hooks kommt zurück.
- **Echo** – die Tekk greift dein zuletzt gespieltes Motiv auf: deine letzten 3–8 Töne, aufs Sechzehntel-Raster
  quantisiert, in die Leiter des Tracks gelegt, in die Lage der Melodie gebracht und **variiert** (Umkehrung · Sequenz ·
  ausgedünnt, der Reihe nach) – nie eine stumpfe Wiederholung.
- **Frage–Antwort** – du fragst, die Tekk antwortet mit dem Nachsatz des Bogens und **endet auf dem Grundton**.

Setzt du wieder ein, hört die Antwort sofort auf, neue Töne zu setzen (Ausklang, kein Abschneiden), und der Platz wird
wieder gemacht. Liegt im nächsten Takt schon ein Fill oder ein Snare-Build, wartet die Antwort eine Taktgrenze.

**4. Dynamik folgen** (an/aus, ab Werk aus): Spielst du dicht und kräftig, gehen Becken und Percussion und das
Master-Filter einen Hauch auf; spielst du leise und spärlich, wieder zurück – sehr behutsam (höchstens ±0,5 dB, Filter nur
ein Stück). Die Liedform bleibt unberührt.

**5. Takt.** Normalerweise kommt die Clock von der TR-8S – daran ändert sich nichts. Kommt **keine** Clock und **steht**
die Musik, schlägt die Maschine das Tempo deines Spiels vor: „Handpan: ~96 BPM – übernehmen?“ in der Leiste (und als
Menüzeile). Nur antippen übernimmt – von selbst ändert die Maschine das laufende Tempo nie, und die Takt-Quelle wird nach
wie vor allein im MIDI-Weg umgestellt. Gerechnet wie in ZynSimple: Phasen-Kohärenz auf Viertel, Achtel und Sechzehntel,
Halbtempo-Regel, Einrasten erst bei zweimal demselben Ergebnis; freies Spiel ohne Puls ergibt keinen Vorschlag.

**Auftrittssicher.** Im Ton-Rückruf passiert nichts: Die Anschläge kommen über denselben Weg wie das Gehör (begrenzte
Warteschlange), gerechnet wird im Oberflächen-Faden (gemessen 8 µs je Bild = 0,03 % eines Bildes), die Antwort-Noten
werden vorab gebaut und als fertige Schritte geschickt. Im Kern ist kein Mehraufwand messbar. Geht in der Erkennung etwas
schief, spielt die Maschine einfach normal weiter. Ist „hört zu“ aus, verhält sich alles exakt wie bisher – kein einziger
Befehl geht an den Kern. Läuft eine Probe („Probe mitschreiben“), stehen in der Mitschrift Zeilen wie
„hört zu: du spielst“, „hört zu: Pause“ und „hört zu: Antwort Echo (Umkehrung)“.

**Gemessen** (`werkzeug/hoert_hoerprobe.py`, zwei Tracks in D, 90 s, künstlicher Handpan-Part mit zwei Takten Phrase und
zwei Takten Pause; Anteil der Melodie-Spur im Ton, während er spielt, gegenüber „hört zu aus“):

| Stil | Platz machen „mittel“ | Platz machen „ganz“ |
|---|---|---|
| Ambient-Techno (121 BPM) | −2,3 dB | −17,5 dB |
| Downtempo (99 BPM) | −8,2 dB | −29,3 dB |

Bei „mittel“ hängt es davon ab, wie viel die Melodie **hält**: lange Töne laufen weiter (so ist „ausgedünnt“ gemeint),
nur die Läufe fallen weg. Die Ambient-Techno-Melodie dieses Wurfs liegt viel in langen Tönen, darum bleibt dort mehr
stehen. Wer durchgehend mehr Platz braucht, nimmt „ganz“. Der gesendete Pegel-Versatz ändert sich je Bild um höchstens
0,013 (von 1,0) und gleitet im Kern zusätzlich über 0,3 s; die Hüllkurve des Tons springt nicht stärker als ohne
Zuhörer – also kein Knackser.

## Neu in Version 1.49 – Warum Intros lauter waren als der Drop (und die Intro-Andeutung kommt zurück)

Seit 1.42/1.43 war die **Intro-Andeutung des Hooks** in der Psy-Familie und in Hi-Tech abgeschaltet: in einzelnen Würfen war das
Intro 6–8 dB lauter als der Drop. Die Ursache war damals nicht aufgeklärt, nur umgangen. Jetzt ist sie gefunden – sie lag gar
nicht in der Melodie, sondern in der **Lautheits-Regelung des Masterings** (engine.c). Drei Dinge zusammen:

1. **Die Nachregelung „korr“ las das Einschwingen als Verlust.** Sie soll zurückholen, was die Kette (EQ, Sättigung, Kleber,
   Begrenzer) an Lautheit wegnimmt, und misst dafür den Abstand der Kurzzeit-Lautheit am Ausgang zum Ziel. Am Anfang eines
   Tracks ist der Ausgang aber nur deshalb leise, **weil die Verstärkung noch steigt**. Gemessen (Psycore, Saat 29): zwischen
   Sekunde 3 und 8 wuchs `korr` von 0 auf **+5,4 dB**, während der Begrenzer nachweislich **0,0 dB** wegnahm – es gab nichts
   zurückzuholen. Jetzt rechnet `korr` nur, wenn die Verstärkung über die letzten 3 s um weniger als 1,5 dB gewandert ist
   (so weit zurück, wie die Kurzzeit-Lautheit reicht). Im Beharrungszustand ändert sich dadurch nichts.
2. **Die lange Eingangs-Lautheit folgte einem Intro, das sich aufbaut, erst nach 8 s.** Jetzt folgt sie nach oben schnell
   (rund 2 s), nach unten langsam (rund 12 s): wird es lauter, geht die Verstärkung sofort zurück; wird es leiser, bleibt ein
   leiser Teil leise. Das ist die übliche Richtung bei einer Lautheits-Regelung – vorher war beides gleich schnell.
3. **Die Verstärkung hob eine fast leere Spur um über 20 dB an.** Gemessen (Dark Psy/Instrumente, Saat 24): in den ersten
   9 Sekunden stand sie bei **+22 dB**, weil das Intro aus einem einzelnen Klang bestand; beim ersten vollen Takt lief das
   Intro dann in den Begrenzer. Jetzt hebt sie höchstens so weit an, dass eine Summe von −24 dBFS das Ziel gerade erreicht
   (bei „Auftritt“ also +12 dB), und sie geht schnell herunter (0,8 dB je 100 ms), aber langsam herauf (0,2 dB). Was leiser ist
   als −24 dBFS – ein Intro aus einem Klang, eine fast stumm geschaltete Bühne – bleibt entsprechend leise.

**Gemessen** (90 s je Wurf, Lautheit je Liedteil, `werkzeug/teil_lautheit.py`):

| Wurf | Intro gegen den ersten Drop, vorher | nachher |
|---|---|---|
| Psycore Saat 29, ohne Andeutung | +0,64 LU (kurz +2,71) | −1,01 LU (kurz +0,64) |
| Psycore Saat 29, mit Andeutung | **+4,31 LU (kurz +7,16)** | −0,67 LU (kurz −0,22) |
| Dark Psy/Instrumente Saat 24, mit Andeutung | +1,37 LU (kurz +5,59) | −0,54 LU (kurz −0,65) |

Über 36 Würfe (12 Stile, drei Saaten) war vorher in **25** ein Teil vor dem ersten Drop lauter als der Drop, nachher nur noch in
**10** – und dort höchstens um 1,3 LU, meist um Hundertstel (Ambient-Techno „Schwebe“ 1,31 · Techno „Hypnose“ 0,63 · der Rest
unter 0,6 LU). Der schlimmste Fall ging von +2,20 auf +1,31 LU zurück, und das **mit** wieder eingeschalteter Intro-Andeutung.
Die Lautheit der Tracks bleibt, wo sie war (−12,1 … −12,3 LUFS, Ziel −12 ±1; Mess-Abgleich aller 18 Stile ohne neuen Ausreißer),
der Begrenzer bleibt unter −1 dBTP (höchster Wert −1,27).

- **Die Intro-Andeutung gibt es wieder in der ganzen Psy-Familie** (Psytrance, Dark Psy, Psycore, Hi-Tech, Psy-Bounce) – leise
  und nur mit dem Kopf des Hooks, wie überall. Ohne Andeutung bleiben weiter Dub (dort gehört das Intro dem Riddim) und die
  Wellen (Synthwave, Darkwave – sie beginnen mit der ganzen Linie oder gar nicht).
- **Neuer Test `tests/liedteil_test.py`:** „kein Liedteil vor dem ersten Drop ist lauter als der Drop“ über alle Stile mit
  Drop-Liedformen (Kurzzeit-Lautheit je Teil, wenige Saaten, gut eine Minute). Damit kann die Umgehung nicht wiederkommen.
- **Neues Werkzeug `werkzeug/teil_lautheit.py`:** misst Intro, Aufbau, Drop, Breakdown, Groove und Outro einzeln – mit
  `--verlauf` auch den Verlauf von Lautheit, Begrenzer und Verstärkung über das Lied.

## Neu in Version 1.50 – Ruhebild: ruhig = Stille, Party = Musik · Sternschnuppen

- **Entweder – oder.** Das Ruhebild zeigt jetzt auf einen Blick, ob Musik läuft: **steht die Musik, kommt das ruhige Bild**
  (die Gans sitzt am Teich, das Soundsystem schläft), **läuft Musik, kommt gleich die Party** (die Gans tanzt mit den
  Waldtieren, die Boxen pumpen) – nicht mehr erst nach 5 Minuten. Startet oder stoppt die Musik, während das Ruhebild zu
  sehen ist, wechselt die Szene weich hinüber (gut 2 s).
- **Würfeln im Ruhebild** (oder eine Variation laden) beendet die Party nicht mehr: kurze Lücken bis 2,5 s ohne Takt werden
  überbrückt, und ein Tipp auf Würfel, Play oder Stop zählt nicht als „Eingabe“. Nur **STOP** macht die Szene sofort ruhig.
- **Sternschnuppen:** hin und wieder (etwa alle 10–25 s, in der Party öfter) zieht eine Sternschnuppe schräg über den Himmel
  und verglüht, bevor sie die Boxen erreicht. Warm, kein Blau; sie kostet nur ein paar Linien, solange sie fliegt.
- **Einstellen:** Menü → Anzeige → **„Party im Ruhebild“: sobald Musik läuft · nie (nur ruhiges Bild)** – Standard: sobald
  Musik läuft. Die frühere Einstellung „Party-Ruhebild nach“ entfällt. „Ruhebild nach“ und „Gans im Ruhebild“ bleiben.
- Die Handy-Fassung macht es genauso.

## Neu in Version 1.53 – Absturz beim Antippen einer Variation behoben

- Lief ein Lied mit Kette und war die Kette inzwischen kürzer geworden als die Stelle, an der sie stand, stürzte die
  Oberfläche beim Antippen einer Variation ab (der Ton lief weiter, der Wächter startete die Oberfläche neu). Jetzt geht es
  einfach an der nächsten passenden Stelle der Kette weiter. Gefunden vom Zufallstest.

## Neu in Version 1.54 – Die zweite Stimme bekommt einen eigenen Klang

Seit 1.44 gibt es die zweite Stimme (Antwort, Parallele, Gegenstimme, Schatten, Bordun, Umspielung). Sie spielt über eine
neunte, unsichtbare Stimme im Klang-Kern – und **lieh** sich bis 1.49 den Klang der Melodie-Spur: bei einem Synth mit einer
anderen Welle, bei einer Aufnahme dasselbe Instrument eine Oktave tiefer. Wer alle Synth-Sorten der Melodie verbannt hat, hörte
darum fast immer „dasselbe Instrument tiefer“ – zwei Stimmen, aber nur eine Farbe.

**Jetzt bekommt sie ein eigenes Instrument** aus dem Klangvorrat, auf einem eigenen Sample-Platz im Kern, gewählt nach
musikalischen Paarungs-Regeln je Stil und Art:

| Art | wer antwortet | Regel |
|---|---|---|
| **Antwort** | ein kontrastierendes Instrument | gezupft antwortet auf gestrichen oder geblasen – und umgekehrt |
| **Gegenstimme** | ein lang klingendes Instrument | Streicher, Bläser oder Fläche gegen einen kurzen Lead |
| **Bordun** | die Welt-Familie | Didgeridoo, Tanpura, Sitar, gestrichener Kontrabass, Orgelpedal, tiefe Streicher, Klangschale |
| **Schatten** | ein dunkles Instrument | Helligkeit unter 2 kHz, unter der Melodie |
| **Umspielung** | etwas Perkussiv-Tonales | Kalimba, Vibraphon, Marimba, Harfe, Glocken, Celesta, Gezupftes |
| **Parallele** | ein verwandtes Instrument | dieselbe Familie, ein anderes Mitglied |

Dazu gelten für jede Art: nie zwei Instrumente im selben Register mit derselben Hüllkurve (sie verschmelzen zu Matsch), nie
etwas Schrilles (Helligkeit höchstens 6,5 kHz), nie über der Melodie, **nie Gesang oder Sprache** – und Geschmack und Bann
gelten wie überall. Die kuratierten Listen je Stil stehen in GENRES.md („Die zweite Stimme und ihr eigener Klang“).

- **Im Kern:** `tm_zweit_klang` gibt der neunten Stimme einen eigenen Sample-Platz, eine eigene Grundstimmung
  (`samples/stimmung.json`), einen eigenen Ausklang, einen eigenen Pegel und eigene Lagen (weitere Aufnahmen desselben
  Instruments). Es sind nur Zahlen – nichts wartet, nichts fordert Speicher an. Geladen wird wie jeder andere Klang im eigenen
  Faden; ein Tausch reißt den Ton nie ab, denn eine klingende Stimme hat ihren Platz schon gemerkt und läuft darauf aus.
- **Register:** Ihre Linie steht in Halbtönen über dem Grundton. Damit das trägt, wird die Oktavlage ihres Klangs an die der
  Melodie angeglichen (ein Cello mit Grundton C4 unter einer Flöte mit C6 klänge sonst zwei Oktaven zu tief) und danach so weit
  angehoben, dass kein Ton unter 131 Hz rutscht – dort schneidet der Hochpass des Kerns, der unten Platz für Kick und Bass hält.
- **Pegel:** Er kommt jetzt aus der **gemessenen** Lautheit beider Klänge statt aus festen Werten je Art. Dabei zählt nicht nur,
  wie laut ein Klang insgesamt ist („ew“), sondern wie laut er **in der Tondauer ist, die wirklich gespielt wird**: ein
  gestrichenes Cello schwingt langsam ein und liegt über die ersten 0,3 s 8 dB unter seinem Gesamtwert, Geigen sogar 16 dB – ein
  E-Piano dagegen 2 dB darüber. Dafür steht in `samples/merkmale.json` ein neuer Messwert **`ea`** (Pegel über die ersten 0,3 s,
  gebaut von `werkzeug/energie_messen.py`). Melodie und zweite Stimme werden mit derselben Rechnung vorhergesagt – so hebt sich
  auf, was beide gleichermaßen verändert (Filter, Sidechain, Hochpass, Lage).
- **Gemessen** (`werkzeug/abgleich.py --zweit immer`, 144 Würfe: 18 Stile × 5 Saaten als „Instrumente“ und × 3 als „Klassisch“,
  Abstand `p_lead − p_zweit`):

  | Art | Ziel | Median | Spanne |
  |---|---|---|---|
  | Antwort | 6,0 dB | 6,5 / 7,7 | −1,9 … 15,2 |
  | Gegenstimme | 6,0 dB | 6,1 / 5,3 | −0,8 … 10,7 |
  | Schatten | 6,5 dB | 6,6 / 7,7 | −0,2 … 13,4 |
  | Bordun | 7,0 dB | 6,9 / 7,3 | 4,6 … 13,4 |
  | Umspielung | 6,0 dB | 6,0 / 6,0 | 4,4 … 8,3 |
  | Parallele | 6,5 dB | 5,2 / 7,3 | 4,3 … 8,1 |

  Der Median jeder Art trifft ihr Ziel auf ±1,7 dB. In das enge Fenster 4–8 dB fallen **56 %** der Würfe; die Streuung um den
  Median beträgt 2,7 dB (ein Sigma), 90 % liegen innerhalb von ±5,4 dB. Das **Ziel von 90 % im Fenster 4–8 dB ist damit nicht
  erreicht** – ehrlich gesagt: mit einem eigenen Instrument ist es enger nicht zu schaffen, solange der Pegel vorhergesagt und
  nicht gemessen wird. Die geliehene Fassung bis 1.49 traf dasselbe Fenster zu 72 % (Streuung 1,6 dB) – aber nur, weil sie
  denselben Klang spielte wie die Melodie und sich dadurch jeder Fehler von selbst aufhob. Was davon übrig ist, hängt am
  einzelnen Wurf (Lage, Tondauer, Zusammenspiel mit dem Stil), nicht mehr am Instrument: die Abweichung je Instrumenten-Familie
  liegt bei höchstens ±1,8 dB.
- **Bewerten und tauschen:** Der Klang der zweiten Stimme steht auf dem Track-Blatt unter „Zweite Stimme“ in einer eigenen
  Zeile. Antippen = gut ⇄ offen, nach links drehen = **raus** – dann wechselt sie sofort auf die nächste passende Paarung
  (die Linie bleibt, nur die Farbe wechselt). Im Bewertungs-Tagebuch steht sie als neunter Eintrag im Feld `klaenge` und
  zusätzlich unter `zweit`; ältere Einträge haben dort acht Einträge und bleiben lesbar.
- **Ältere Projekte** behalten ihr altes Verhalten: ein gespeicherter Track, dessen zweite Stimme sich den Klang der Melodie
  leiht, klingt genau wie vorher – es wird nichts still nachgerüstet. Auf dem Track-Blatt steht dort „wie die Melodie“; ein Dreh
  nach links gibt ihr auf Wunsch einen eigenen Klang (mit Rückgängig). Neu gewürfelt wird sie ohnehin neu besetzt.
- **Unverändert:** „Zweite Stimme aus“ klingt Wert für Wert wie bisher, und „Kurz (4 Takte)“ bleibt Ton für Ton das Verhalten
  von 1.43 (für die Psy-Familie seit 1.49 mit der wieder eingeschalteten Intro-Andeutung – sonst Wurf für Wurf dieselbe
  Referenz, `tests/kurz_referenz.json`).

**Auch neu in 1.54 – die Fernbedienung kennt mehr:** Auf der Handy-Seite (`http://<zynthian>:8085`) stehen jetzt auch
**Kurz ⇄ Bögen**, die **zweite Stimme** (aus · im Drop · durchgehend, mit ihrer Art und ihrem Klang) und die
**Synth-Helligkeit** – bisher musste man dafür ans Gerät.

## Neu in Version 1.56 – Die Würfel-Arten gemessen: eigene Korridore je Art · Dub-Techno nicht mehr dumpf

Die Würfel-Arten **Instrumente, Orchester, Verträumt, Dunkel, Minimal und Wild** lagen im Mess-Abgleich weit öfter außerhalb der
Zielkorridore als „Klassisch“. Gemessen wurde neu: 432 Tracks (alle 18 Stile × 4 Saaten × 6 Arten) plus 72 in Klassisch,
`werkzeug/abgleich.py --art …`. Ausgangsstand (am Stand 1.55 nachgemessen): **189 von 432** außerhalb – Instrumente 32,
Orchester 31, Verträumt 42, Dunkel 31, Minimal 34, Wild 19. Jetzt: **99 von 432** – Instrumente 17, Orchester 12, Verträumt 21,
Dunkel 23, Minimal 9, Wild 17. „Klassisch“ bleibt bei 7 von 72 (vorher 11).

Dabei ist streng getrennt, was Musik und was Messlatte ist:

**Musik besser gemacht**

- **Aufnahmen als Melodie werden nach ihrer gemessenen Energie gepegelt, nicht nach einem Mittelwert.** Der feste Ausgleich je
  Stil rechnete mit einer durchschnittlichen Aufnahme; Aufnahmen streuen aber stark. Ein Balafon, eine Kalimba oder eine
  Querflöte tragen viel weniger in die Mischung als eine Fläche. Gemessen stand die Melodie in 23 von 504 Tracks mehr als
  1,5 dB und bis zu **9,7 dB** zu leise. Jetzt wird zusätzlich der Weg über die gemessene Lautheit genau dieses Klangs gegangen
  (über seine wirklich gespielte Tondauer, mit dem neuen Messwert `ea`): wo er sagt, die Spur liege unter dem Ziel des Stils,
  wird sie dorthin gehoben – bis zu +12 dB. Leiser wird dadurch nie etwas.
- **Boden für die Melodie:** mehr als 11,5 dB unter der Kick darf sie nicht stehen – darunter ist sie keine Melodie mehr.
- **Dub-Techno klingt nicht mehr dumpf** (Ausreißer **3 von 12 → 2 von 12**): der gefilterte Akkord ist der Kern des Stils und
  bekommt jetzt Sättigung (Obertöne zwischen 800 Hz und 3 kHz) und ein etwas offeneres Filter; der Hall-Rückweg ist weniger
  gedämpft (0,60 → 0,48), damit die Fahne des Akkords nicht zu Mulm wird; die Hats behalten ihr oberes Ende. Gemessen über
  12 Saaten: Präsenz −24,2 → **−22,6 dB** (schlechtester Wurf −30,9 → −29,8), untere Mitten −13,3 → **−12,3 dB**, Lautheit
  unverändert (−12,1 LUFS). Dunkel, tief und weit bleibt der Stil – „hohl in den unteren Mitten“ (Saat 31: −20,6 → −18,1 dB) ist
  weg. Ein Wurf kippt dafür auf die andere Seite (Saat 28: etwas zu wenig Tiefes), und Saat 22 bleibt mit 0,5 dB knapp unter der
  Präsenz-Grenze – das Ziel „höchstens einer von zwölf“ ist also knapp verfehlt.

**Messlatte angepasst (und warum)**

- **Eigene Korridore je Würfel-Art** (`werkzeug/abgleich_ziele.ART`). Die Verschiebungen sind nicht gewählt, damit Ausreißer
  verschwinden, sondern **gemessen**: es ist der Median der Abweichung derselben Saat desselben Stils zwischen der Art und
  „Klassisch“, auf halbe dB gerundet. Die Breite bleibt, nur die Mitte wandert. So wird in jeder Art derselbe Anteil an Würfen
  beanstandet wie in Klassisch. Beispiele: Orchester trägt 1,0 dB weniger untere Mitten (Streicher und Bläser verteilen ihre
  Energie breiter), Verträumt 0,5 dB mehr Präsenz (Celesta, Spieluhr, Glockenspiel), Dunkel 2,0 dB weniger Luft, Minimal
  3,0 dB weniger Mitten und 1,0 dB mehr Sub (weniger Spuren, mehr Pause).
- **„a_lead“ ist für Aufnahmen das falsche Maß.** Der Messwert ist der ENERGIE-Anteil der Melodie – und der hängt nicht nur an
  ihrem Pegel, sondern auch daran, wie dicht und wie lang sie spielt. Eine Kalimba mit wenigen kurzen Tönen trägt wenig Energie,
  auch wenn ihr Pegel genau dort steht, wo der Feinschliff ihn haben will (Darkwave/Instrumente Saat 23, ton Balafon: `a_lead`
  9,7 dB unter dem Korridor, der Pegel aber auf 1 dB am Ziel – und derselbe Fall ist der alte „Tekk 24“-Ausreißer: dort spielt
  die Melodie in 4 von 13 Variationen gar nicht). An seine Stelle tritt der neue Messwert **`lead_kick`**: der Abstand des
  Melodie-Pegels zur Kick. Der hängt nicht an der Dichte und beanstandet genau das, was man hört – eine Melodie im Keller.
- **Lautheits-Spanne `dyn` 1,5 LU weiter:** seit 1.49 regelt die Lautheits-Regelung leise Teile nicht mehr hoch, derselbe Track
  misst dadurch rund 1 LU mehr Spanne (gemessen: im Mittel +1,0 LU, bis +4,7 bei einem Dub mit langem Intro) – und trifft dafür
  die Ziel-Lautheit genauer (−12,1 … −12,5 statt −10,9 … −12,1 LUFS). Das ist gewollt.
- **Präsenz-Korridore 1,5 dB breiter:** sie waren nur knapp breiter als die natürliche Streuung des Würfels selbst (in Klassisch
  streuen die Würfe eines Stils um 7,6 dB, der Korridor war 9,0 dB breit) – die äußersten Würfe lagen damit immer auf der
  Grenze. Ein echter Präsenz-Fehler liegt 3–5 dB daneben, nicht 0,3.

**Was offen bleibt:** Der Rest verteilt sich auf viele kleine Abweichungen (Präsenz 31, Höhen 23, Luft 11, untere Mitten 17 …)
ohne eine gemeinsame Ursache; nur noch **31 von 504** Tracks weichen überhaupt um mehr als 1,5 dB ab (vorher 49). „Wild“ ist mit
17 von 72 fast unverändert – dort lag schon vorher wenig im Argen, und der Stil ist dem Besitzer ohnehin der liebste nicht.
Der Pegel der Spuren hängt weiterhin nur am Klang und an seinen Reglern, nie am Muster: dieselbe Saat klingt in jeder Bauart
gleich (tests/kern_test.py).

## Neu in Version 1.57 – Dub-Techno: nur noch ein Wurf von zwölf außerhalb

Nachtrag zu 1.56. Zwei Würfe von zwölf lagen noch knapp daneben; beide sind an der Ursache angegangen, nicht am Maßstab:

- **Die Sättigung des Akkords richtet sich nach dem gewürfelten Akkord selbst.** In 1.56 bekam jeder Dub-Akkord dieselbe
  Sättigung. Liegt der gemessene Schwerpunkt des Klangs aber unter 550 Hz (`samples/merkmale.json`, Wert „hell“), reicht das
  nicht: Saat 22 zog lauter dunkle Klänge (Kick „Samt“, Tom, Kalimba, Akkord 2) und landete mit der Präsenz bei −29,8 dB,
  0,5 dB unter dem Korridor. Ein dunkler Akkord bekommt jetzt mehr Obertöne (0,44 statt 0,30) und ein etwas offeneres Filter
  (0,96 statt 0,93) – ein heller bleibt, wie er war. Saat 22 liegt damit bei −29,1 dB, im Korridor.
- **Die Hats stehen 0,8 dB weiter vorn** (−13,0 → −12,2 dB gegen die Kick). Das Luft-Band lag in mehreren Würfen genau auf der
  unteren Kante (Saat 23: −35,9 dB bei einem Korridor ab −36,0); eine kleine Änderung an der Musik war ehrlicher, als die Kante
  zu verschieben. Der Stil bleibt dunkel – es geht um das oberste Band, nicht um helle Hats.

Gemessen über dieselben 12 Saaten (`werkzeug/abgleich.py --stile Dub-Techno`): **Ausreißer 2 → 1 von 12**, Lautheit unverändert
(−12,0 LUFS), Spitze −1,5 dBTP.

**Was offen bleibt:** Saat 28 liegt mit „tief“ (alles unter 200 Hz) bei −3,7 dB statt −3,0 … −0,4. Dort würfelt der Stil einen
gezupften E-Bass („E-Bass S“), der unter 60 Hz nichts mitbringt. Der Klang-Kern hat dafür eine Sub-Schicht unter einem
Sample-Bass (ein Sinus, der der Hüllkurve der Aufnahme folgt) – sie ist **wirkungslos**: mit dem Bass allein gemessen ist das
Ergebnis mit Sub 0 und Sub 0,9 auf zwei Nachkommastellen identisch (Sub-Band −26,67 dB in beiden Fällen). Das ist ein eigener
Fehler im Klang-Kern und gehört in ein eigenes Paket; der Bass-Klang bleibt bis dahin, wie er ist.

## Neu in Version 1.58 – Vielfalt messen: warum zwei Würfe desselben Stils so ähnlich klingen

Nach längerem Hören von Dark Psy: „Man erkennt direkt, dass oft eine sehr ähnliche Melodie erwürfelt wird und fast jeder
Aufbau genau gleich klingt.“ Bevor daran etwas geändert wird, ist es gemessen – raten hilft hier nicht.

**Das Werkzeug:** `python3 werkzeug/vielfalt.py [Würfe je Stil] [--stile "Dark Psy,Psycore"] [--json datei]
[--vergleich datei] [--geschmack datei] [--kandidaten 5] [--fortsetzen ordner] [--kurz]`

Es würfelt je Stil N Tracks (Saat 1 … N, Würfel-Art gemischt wie im Betrieb) und vergleicht sie **paarweise** in fünf
Dimensionen – jede 0 (gleich) bis 1 (völlig verschieden):

| Dimension | was verglichen wird |
|---|---|
| **melodie** | Motiv-Rhythmus (Einsätze des Hooks) · Tonhöhen-Kontur · Intervall-Verteilung · Tonumfang · Dichte · Hook-Position · Register · Phrasenlänge · Motiv · Lead-Art · Phrasen-Form |
| **aufbau** | Liedform · Reihenfolge der Teile · ihre Längen · wo der erste Drop liegt · Zahl der Breaks und Drops · Gesamtlänge · erster Teil · Fills · Übergänge |
| **besetzung** | Klänge und Klangfamilien aller acht Spuren und der zweiten Stimme · Klang der Melodie · Art der zweiten Stimme · Würfel-Art · Bauart · Effekt-Anteil |
| **groove** | Tempo · Swing · Kick-, Hat- und Bass-Einsätze |
| **klang** | geschätzter Spektral-Schwerpunkt · Dynamik (Energie-Spanne der Teile) · Mastering-Profil · Leiter |

Daraus je Stil die Kennzahl **vielfalt** (das Mittel der fünf) und **zwillinge** (wie oft zwei Würfe näher als 0,35
beieinanderliegen). Wichtiger als die Zahl ist die Liste **„was ist in fast jedem Wurf gleich“**: je Merkmal der häufigste
Wert und wie oft er vorkommt – und für Merkmale mit vielen Werten, wie viel die **drei häufigsten** zusammen abdecken.

Nichts davon braucht Ton: nur der Würfel, rund 70 ms je Wurf. 40 Dark-Psy-Würfe samt allen Paaren dauern unter drei Sekunden.

### Was die erste Messung zeigt (40 Würfe Dark Psy, 20 je anderem Stil, Stand 1.57)

| Stil | melodie | aufbau | besetzung | groove | klang | **vielfalt** | zwillinge |
|---|---|---|---|---|---|---|---|
| Dark Psy | 53,0 % | 43,7 % | 65,1 % | 16,6 % | 17,8 % | **39,2 %** | 23,5 % |
| Psycore | 41,3 % | 45,9 % | 64,1 % | 20,2 % | 19,7 % | **38,2 %** | 28,4 % |
| Psytrance | 53,9 % | 41,9 % | 63,9 % | 14,5 % | 22,0 % | **39,3 %** | 27,9 % |
| Hi-Tech | 50,3 % | 46,9 % | 59,5 % | 17,8 % | 18,0 % | **38,5 %** | 27,9 % |
| Tekk | 40,8 % | 39,4 % | 69,3 % | 23,5 % | 16,6 % | **37,9 %** | 30,0 % |
| Ambient-Techno | 40,1 % | 38,7 % | 72,2 % | 25,4 % | 20,3 % | **39,3 %** | 21,6 % |
| Downtempo | 39,5 % | 38,6 % | 73,1 % | 34,7 % | 18,9 % | **41,0 %** | 11,6 % |
| Acid | 36,9 % | 42,6 % | 63,6 % | 16,8 % | 19,8 % | **36,0 %** | 40,5 % |
| Darkwave | 38,0 % | 28,8 % | 68,6 % | 23,7 % | 18,4 % | **35,5 %** | 43,7 % |
| Dub-Techno | 39,1 % | 36,8 % | 67,6 % | 23,7 % | 13,6 % | **36,2 %** | 41,1 % |

Was in Dark Psy in fast jedem der 40 Würfe gleich ist:

- 40 von 40: dasselbe **Mastering-Profil** (das gehört zum Stil – kein Mangel)
- **38 von 40: die Melodie beginnt auf der Eins** · **33 von 40: sie beginnt auf dem Grundton**
- 33 von 40: der Track fängt mit einem **Intro** an · 33 von 40: genau **ein Breakdown**
- 32 von 40: **dasselbe Kick-Muster** (gerade Viertel)
- 40 von 40: **dieselbe Hat-Familie**, 40 von 40 **dieselbe Synth-Sorte für den Bass** („Bass Säge dunkel kernig“), nur
  2 Snare- und 4 Kick-Familien
- die drei häufigsten **Liedformen** decken 82,5 %, die drei häufigsten **Reihenfolgen der Teile** ebenfalls 82,5 %, die drei
  häufigsten **Lead-Arten** 77,5 %

Dagegen ist der **Hook-Rhythmus** selbst erstaunlich beweglich: 33 verschiedene in 40 Würfen, die drei häufigsten decken nur
20 %. Die Ähnlichkeit kommt also nicht daher, dass derselbe Rhythmus gewürfelt wird, sondern daher, dass **jede** Melodie auf
der Eins und auf dem Grundton anfängt, im selben Register liegt, dieselbe Lead-Art hat – und darunter dieselbe Kick, dieselbe
Hat und derselbe Bass-Klang laufen.

## Neu in Version 1.59 – Vielfalt: zwei Würfe desselben Stils klingen verschieden

„Es hört sich jetzt schon ziemlich gut an. Man erkennt jedoch direkt, dass oft eine sehr ähnliche Melodie erwürfelt wird und
fast jeder Aufbau genau gleich klingt.“ – Die Messung aus 1.58 (`werkzeug/vielfalt.py`) sagt, woran das lag; 1.59 setzt genau
dort an. **Ohne die gewonnene Qualität aufzugeben:** Eingängigkeit, Zielkorridore, Lautheit der Liedteile und alle Pflichten
und Verbote der Stile bleiben, wie sie waren (Zahlen unten).

### Was die Messung ergab – die sechs Verdächtigen, einzeln geprüft

| Verdacht | Ergebnis |
|---|---|
| **1. „Der beste von fünf“ frisst die Vielfalt** | **bestätigt, aber klein.** Mit einem Kandidaten statt fünf: 16 statt 15 verschiedene Motive und 36 statt 33 Hook-Rhythmen in 40 Dark-Psy-Würfen, Melodie-Abstand 54,4 statt 53,0 % – dafür Eingängigkeit 83 statt 90 %. Mit zwölf Kandidaten und reinem Maximum: nur noch 11 Motive und 28 Hook-Rhythmen. Wer eine Kennzahl maximiert, landet wirklich bei derselben Gestalt – nur kostete das hier 1,4 Punkte Vielfalt, nicht 15. |
| **2. Die eigenen Bewertungen verengen zusätzlich** | **bestätigt, klein.** Mit seiner `geschmack.json` (59 gute, 14 schlechte Würfe, 60 verbannte Klänge): Vielfalt 39,2 → 38,6 %, „Zwillinge“ 23,5 → 26,5 %. Die Verengung kommt **nicht** von den Track-Bewertungen (Lead-Art, Liedform) – die sind in seiner Datei alle leer, `geschmack.track_gewicht` war also bisher wirkungslos –, sondern von der Gewichtung der Würfel-Arten (Dark Psy + Instrumente steht auf +5, also dem Höchstwert ×3) und von den Punkten je Klang. |
| **3. Die Korridore aus der Mess-Arbeit vereinheitlichen** | **widerlegt.** `werkzeug/abgleich_ziele.py` wird vom Würfel überhaupt nicht gelesen (nur vom Messwerkzeug und vom Test). Und mit abgeschaltetem Feinschliff (`schliff.fertig`) haben **20 von 20** Würfen exakt dieselbe Besetzung, dieselbe Melodie, dieselbe Teil-Folge, dasselbe Tempo und dieselbe Kick: der Feinschliff stellt Pegel und Raum, er wählt nichts aus. |
| **4. Zu wenige Liedformen, immer dieselbe Reihenfolge, immer dieselbe Stelle für den ersten Drop** | **bestätigt – und der größte Einzelgrund beim Aufbau.** Vier Formen je Stil, vier Reihenfolgen der Teile; die drei häufigsten deckten 82,5 %. Der erste Drop lag in Dark Psy nur auf Takt 24, 48, 56 oder 88 – nie sofort, nie nach vier Takten, nie erst am Schluss. |
| **5. Der erreichbare Hook-Vorrat ist viel kleiner als 130 Motive** | **bestätigt.** Dark Psy griff auf **eine** Familie zu (20 Motive), und je Lead-Art blieben 3 bis 15 übrig: „Ruf“ und „Rolling-Arp“ hatten **drei** Motive zur Wahl, weil die dunkle Familie fast nur Stabs und Chromatik kannte und keinen einzigen singbaren Haken. |
| **6. Immer dieselben Klangfamilien je Stil** | **bestätigt – und der größte Einzelgrund bei der Besetzung.** In 40 Dark-Psy-Würfen: **eine** Hat-Familie (40/40), **eine** Synth-Sorte für den Bass (40/40: „Bass Säge dunkel kernig“ – Welle fest, Filter immer „dunkel“, Resonanz fest „kernig“), zwei Snare-Familien, vier Kick-Familien. Dagegen 29 verschiedene Melodie-Klänge – vorn war es bunt, unten herum war es immer dasselbe. |

Dazu kam ein Befund, der in keinem der sechs Verdächtigen stand und sich als der wichtigste für die **Melodie** erwies:

- **In 38 von 40 Würfen begann die Melodie auf der Eins, in 33 von 40 auf dem Grundton.** Der Hook-*Rhythmus* dagegen war
  beweglich (33 verschiedene in 40 Würfen, die drei häufigsten deckten nur 20 %). Zwei Würfe glichen einander also nicht, weil
  derselbe Rhythmus gewürfelt wurde, sondern weil **jede** Melodie an derselben Stelle und auf demselben Ton anfing, im selben
  Register lag und dieselbe Lead-Art hatte.
- **Und:** In den Würfel-Arten mit Aufnahme (Instrumente, Orchester, Verträumt, Dunkel, Minimal, Wild – zusammen rund 84 % der
  Würfe) blieben in Dark Psy nur **drei** Lead-Arten übrig, weil alle anderen als „nur für Synth“ galten.

### Was gebaut wurde

**1. Track-Charakter (`charakter.py`) – jeder Wurf bekommt eine Persönlichkeit.** Fünf Achsen, je −1 … +1: *sparsam ↔ dicht* ·
*hypnotisch ↔ erzählend* · *dunkel ↔ schimmernd* · *ruhig ↔ wild* · *roh ↔ poliert*. Vierzehn benannte Charaktere – **Sog**
(kreist um wenige Töne und zieht nach unten) · **Katakombe** (sparsam, finster, viel Platz) · **Maschinenraum** (dicht und
hypnotisch) · **Gewitter** (dicht, dunkel, außer sich) · **Fieber** (schnell, hell, ohne Ruhe) · **Erzähler** · **Schimmer** ·
**Weite** (wenige Töne, viel Raum) · **Karussell** · **Predigt** · **Werkbank** (roh zusammengeschraubt) · **Glut** ·
**Flirren** · **Scherbe** (scharfkantig, löchrig). Jeder Stil kennt nur die, die zu ihm passen; keiner über 25 % Gewicht; nie
derselbe wie in den letzten zwei Würfen.

Der Charakter stellt: **Melodie-Dichte** (×0,6 … ×1,4 auf die erlaubten Töne je Platz) · **wie voll die ruhigen Teile sind**
(Arrangeur) · **Tempo innerhalb der Spanne des Stils** (wild oben, ruhig unten) · **Liedform** (wild zieht an den drängenden,
ruhig an den ruhigen, erzählend an denen mit vielen Teilen) · **Bogenlänge** (erzählend lieber 16 Takte, hypnotisch 8) ·
**Fill-Häufigkeit** · **Filterlage aller tonalen Stimmen** (±0,055) · **Sättigung** · **Hall- und Echo-Anteil** · **wie sehr
die Drums leben** · **wie oft der Haken nicht auf der Eins beginnt** · **Pausen als Gestaltmittel**. Er steht in der
**Wurfkarte** unter „Charakter“, mit einem Satz dazu.

Nebenwirkung mit Absicht: weil die Filterlage mitwandert, trägt ein Wurf auch eine andere **Synth-Sorte**. Zusammen mit dem
Punkt 2 unten wurde aus **einer** Bass-Sorte in 40 Würfen **elf**.

**2. Der rollende Psy-Bass darf seine Farbe wechseln.** Er bleibt, was er ist – kurz, trocken, tief, mit dem Kick-Pumpen –,
aber Welle (meist Säge, manchmal Rechteck), Filter (0,24 … 0,42 statt 0,27 … 0,33) und Resonanz (fünf Stufen statt einer)
werden gewürfelt. Dark Psy: 11 Sorten statt 1 · Psytrance 11 · Hi-Tech 10 · Psycore 6.

**3. Mehr Material für die Melodie.**

- **210 neue Haken, je Familie ein Dutzend wirklich verschiedene Rhythmus-Gestalten** (aus 130 Motiven wurden 340): Dreier-
  Gruppen (3-3-2) · Auftakt · punktiert (lang–kurz) · nur Offbeat · Pochen auf einem Ton · Pendel aus zwei Tönen über acht
  Takte · Lücke in der Mitte · Bindung über die Taktgrenze · wachsende Dichte · spiegelbildlicher Rhythmus · später Einsatz ·
  zwei kurze und eine lange. Dazu acht neue **lange und singbare** Haken für Dark Psy – der Stil kannte bis 1.58 drei lange und
  keinen einzigen singbaren, darum hatten „Ruf“ und „Rolling-Arp“ dort nur drei Motive zur Wahl (jetzt zwölf).
- **Motiv-Verwandlungen als Bausteine der Phrasen**: **K** Krebs (der Takt rückwärts) · **L** ausgedünnt (nur die Viertel,
  dafür länger) · **V** verziert (Nebennote vor dem gehaltenen Ton) · **R** nur der Rhythmus auf einem Ton · **D** Diminution
  (zweimal halb so lang) · **G** Augmentation (doppelt so lang) · **W** um ein Achtel versetzt · **P** ein ganzer Takt Pause ·
  **T** Sequenz abwärts – zusätzlich zu A, B, C, A', B', S (Sequenz aufwärts) und U (Umkehrung). Aus drei bis vier
  Phrasen-Formen je Familie wurden neun bis zwölf.
- **Lage und Einsatz des Hakens**: Er beginnt auf dem **Grundton (50 %), der Terz (30 %) oder der Quinte (20 %)** und setzt auf
  der **Eins**, im **Auftakt** (zwei bis vier Sechzehntel davor), **nach der Eins** oder **synkopiert** ein – wie oft etwas
  anderes als die Eins kommt, sagt der Charakter. Ergebnis: „beginnt auf dem Grundton“ ist aus der Liste der immer gleichen
  Dinge verschwunden, „beginnt auf der Eins“ von 38 auf 31 von 40 gefallen.
- **Mehr Lead-Arten je Stil, und flachere Gewichte.** Jeder Stil hat jetzt mindestens vier, die auch eine **Aufnahme** spielen
  kann: „Kletterer“ und „Hypno“ zählen dazu (ein chromatisches Klettermotiv und eine Sequenz aus ein bis drei Tönen kann jedes
  Instrument spielen); Dark Psy bekam „Oktav-Hook“ und „Tragend“ dazu, Psycore „Klage“ und „Oktav-Hook“, Hi-Tech „Lead-Hook“
  und „Tragend“, Techno „Loop-Motiv“ und „Stab-Reibung“. Die drei häufigsten Lead-Arten decken in Dark Psy jetzt 60 statt
  77,5 % (acht verschiedene in 40 Würfen statt sechs). Dazu: **dieselbe Lead-Art kommt nicht gleich wieder** (×0,12 direkt
  danach, ×0,5 in den letzten drei Würfen).

**4. Auswahl mit Abstand statt Maximum (`ohrwurm.waehlen`, `gedaechtnis.py`).** Die Engine würfelt **24** Hook-Kandidaten statt
fünf. In die engere Wahl kommt, wer eine **Mindest-Güte** erreicht (0,78) und höchstens 0,045 unter dem besten liegt – und
dessen Rhythmus wiederkehrt und dessen Kopf zurückkommt (die Wiedererkennung ist nicht verhandelbar). Aus dieser Wahl gewinnt
der, der sich vom **Gedächtnis der letzten zwölf Würfe** dieses Stils am stärksten unterscheidet (Hook-Einsätze, Kontur, Motiv,
Lead-Art, Lage, Einsatz). Gemessen über sechs Stile: mit zwölf Kandidaten und einem weichen Fenster lag die Eingängigkeit bei
90,8 %, mit 24 Kandidaten und einem engen bei **93,0 %** – bei **gleicher** Vielfalt. Die Vielfalt kommt also nicht aus einer
weichen Auswahl, sondern aus mehr Material; die Auswahl darf streng bleiben. Ein Wurf kostet weiterhin rund 90 ms.

Das **Gedächtnis** liegt als `gedaechtnis.json` im Daten-Ordner (die letzten zwölf Würfe je Stil, winzig). Der Würfel **liest**
es nur; geschrieben wird es allein dort, wo wirklich gewürfelt wird – in der Oberfläche, nachdem ein Wurf auf dem Tisch liegt.
Dadurch gilt weiterhin: **gleiche Saat = gleicher Track**, und ein altes Projekt lädt unverändert. Zwei Würfel-Drücke
hintereinander geben trotzdem verschiedene Tracks. MENU → „Vielfalt: Gedächtnis der letzten Würfe leeren“.

**5. Mehr Liedformen, mehr Reihenfolgen, mehr Proportionen.** Aus vier Formen je Stil wurden **zehn bis sechzehn**. Neu in
jedem Stil (mit dem Namen, den der Stil für seinen vollen Teil benutzt – „Drop“, „Höhepunkt“, „Refrain“, „Hook“):

| Form | was man hört |
|---|---|
| **Sofort voll** | kein Intro, kein Aufbau – es geht sofort voll los, Luft kommt erst später |
| **Falscher Drop** | der erste Drop bricht nach der halben Zeit ab – der ganze kommt erst nach dem Breakdown |
| **Später Drop** | zwei Drittel Groove, dann erst der Drop |
| **Zwei Gipfel** | zwei Höhepunkte, dazwischen Luft zum Atmen |
| **Treppe** | drei Drops, jeder größer als der davor |
| **Mini-Drop** | ein sehr langer Aufbau, ein halber Drop – und dann der doppelte |
| **Spiegel** | gleichmäßig gebaut: in der Mitte der Breakdown, außen die Drops |
| **Tunnel** | ein langer Tunnel und ein einziger großer Drop, kein Breakdown |
| **Dreisatz** | drei gleich lange Blöcke, jeder mit eigenem Drop |
| **Flucht** | lauter kurze Teile, es bleibt nie lange stehen |
| **Durchlauf** (nur die Ruhigen) | ein durchlaufendes Stück: kein Drop, kein Breakdown – es verändert sich nur langsam |
| **Insel** (nur die Ruhigen, und Dub) | in der Mitte eine Ambient-Insel: alles tritt zurück |

Der **erste Drop** liegt dadurch je Stil an mindestens sechs (meist zehn bis dreizehn) verschiedenen Stellen statt an vier. Die
drei häufigsten Reihenfolgen der Teile decken in Dark Psy 42,5 statt 82,5 % – zwölf verschiedene in 40 Würfen statt vier. Dub
bekommt eigene zusätzliche Folgen (seine Variationen sind Mischpult-Zustände, keine Liedteile).

**6. Überraschungen (`ueberraschung.py`) – das „Lächeln“.** Etwa jeder sechste Wurf bekommt **ein** seltenes, gut gebautes
Ereignis, und es steht mit Namen in der **Wurfkarte**:

| Überraschung | was man hört |
|---|---|
| **Loch vor dem Drop** | ein Takt bricht alles weg bis auf die Fläche, dann fällt der Drop hinein |
| **Kick aus** | die Kick setzt zwei Takte aus, alles andere läuft weiter |
| **Halbtempo** | die Trommeln spielen zwei Takte halb so schnell, die Melodie bleibt |
| **Taktart** | vier Durchläufe in Dreivierteln, dann geht es wieder gerade weiter |
| **Mediante** | ein überraschender Akkord-Wechsel im zweiten Drop (alles rückt um eine Terz) |
| **Melodie allein** | die Melodie kommt einmal eine Oktave höher und ganz allein |
| **Rückwärts** | zwei Takte laufen von hinten nach vorn |
| **Stotter-Fill** | der Takt vor dem Drop stottert auf der Stelle (nie auf den Hats – Hat-Wirbel gehören dem Trap) |
| **Nur Percussion** | zwei Takte nur Percussion, alles Tonale tritt weg |

Regeln, an die sich jede hält: **taktgenau** auf einer Taktgrenze der Lied-Kette · **nie lauter als der Drop** (sie nimmt weg
oder verschiebt, sie legt nie eine Spur dazu – `tests/liedteil_test.py` bleibt grün) · **sie sprengt den Stil nicht** (je
Überraschung eine Liste der Stile; Dub bekommt keine, dort ist die Kette eine genaue Folge) · **eine je Wurf** · **regelbar**:
MENU → „Überraschungen: aus · selten (etwa jeder sechste Wurf) · öfter (etwa jeder dritte)“, ab Werk „selten“. Der Takt vor
dem Drop ist bewusst **kein** ganz stiller: „Nie still, solange Musik läuft“ (`tests/stille_test.py` – kein Fenster von 300 ms
unter −45 dBFS) ist eine Auftritts-Regel, und ein ganzer Takt dauert bei 170 BPM 1,4 Sekunden. Trommeln, Bass und Melodie
brechen weg, die Fläche bleibt 20 % leiser stehen – auf der Bühne ist das ein Loch, aber nie eine tote Anlage. Technisch
belegt sie den Variations-Platz **D2** und bekommt dort einen Namen („Stille“, „Halbtempo“, „Mediante“ …) – man kann sie also
auch von Hand antippen. **D3 und D4 bleiben frei** für eigene Kopien.

**7. Geschmack feiner.** „Gut“ hebt an, schließt aber nichts aus: dieselbe **Lead-Art** kommt nach einem Wurf nur noch ein
Achtel so oft, dieselbe **Liedform** gar nicht in den nächsten drei Würfen (das gab es schon), derselbe **Charakter** nicht in
den nächsten zwei, dieselbe **Art der zweiten Stimme** nur ein Fünftel so oft. Und wenn die gewürfelte Art der zweiten Stimme
beim Hook nichts trägt, kam bis 1.58 immer die schwerste des Stils – in Dark Psy landete darum jeder zweite Wurf beim
„Schatten“; jetzt würfelt die Maschine auch die Reihenfolge der Ausweichmöglichkeiten.

### Gemessen: vorher → nachher

`python3 werkzeug/vielfalt.py 40 --stile "Dark Psy"` bzw. `20` für die anderen. „vielfalt“ = mittlerer Abstand zweier zufälliger
Würfe über fünf Dimensionen, „zwillinge“ = wie oft zwei Würfe näher als 0,35 beieinanderliegen, „eingängig“ = `ohrwurm`.

| Stil | melodie | aufbau | besetzung | groove | klang | **vielfalt** | **zwillinge** | eingängig |
|---|---|---|---|---|---|---|---|---|
| Dark Psy (40) | 53 → **57** | 44 → **53** | 65 → **66** | 17 → 15 | 18 → 17 | 39 → **42** | 23 → **11** | 90 → **92** |
| Psycore | 41 → **53** | 46 → **56** | 64 → **67** | 20 → 20 | 20 → 20 | 38 → **43** | 28 → **5** | 88 → **90** |
| Psytrance | 54 → **56** | 42 → **54** | 64 → **70** | 15 → 13 | 22 → 22 | 39 → **43** | 28 → **3** | 92 → **94** |
| Hi-Tech | 50 → **58** | 47 → **55** | 59 → **65** | 18 → 17 | 18 → 18 | 39 → **43** | 28 → **9** | 95 → 94 |
| Tekk | 41 → **49** | 39 → **53** | 69 → **71** | 24 → 24 | 17 → 17 | 38 → **43** | 30 → **4** | 93 → 92 |
| Ambient-Techno | 40 → **48** | 39 → **50** | 72 → **75** | 25 → 26 | 20 → **22** | 39 → **44** | 22 → **4** | 91 → 91 |
| Downtempo | 39 → **47** | 39 → **50** | 73 → **74** | 35 → 34 | 19 → **21** | 41 → **45** | 12 → **2** | 93 → 91 |
| Techno | 40 → **49** | 39 → **49** | 71 → **73** | 21 → 21 | 20 → 20 | 38 → **42** | 34 → **9** | 91 → **94** |
| Acid | 37 → **45** | 43 → **57** | 64 → **68** | 17 → 18 | 20 → 20 | 36 → **41** | 41 → **12** | 95 → **96** |
| Psy-Bounce | 48 → **52** | 39 → **51** | 70 → 69 | 17 → 17 | 19 → 19 | 39 → **42** | 24 → **8** | 94 → **95** |
| Hardtekk | 44 → **48** | 44 → **51** | 71 → **73** | 17 → 18 | 19 → 19 | 39 → **42** | 23 → **7** | 92 → **94** |
| Dub | 35 → **47** | 38 → **42** | 62 → 62 | 36 → 36 | 21 → **23** | 38 → **42** | 26 → **11** | 96 → 94 |
| Dub-Techno | 39 → **50** | 37 → **51** | 68 → **69** | 24 → 23 | 14 → **17** | 36 → **42** | 41 → **9** | 90 → 90 |
| Synthwave | 30 → **45** | 33 → **49** | 70 → 70 | 26 → 25 | 22 → 22 | 36 → **42** | 38 → **11** | 95 → 92 |
| Darkwave | 38 → **48** | 29 → **50** | 69 → **72** | 24 → 23 | 18 → **19** | 35 → **42** | 44 → **9** | 93 → **94** |
| Hip-Hop | 37 → **46** | 33 → **50** | 73 → **74** | 44 → 44 | 22 → 22 | 42 → **47** | 12 → **2** | 95 → 94 |
| Dubstep | 40 → **47** | 41 → **50** | 64 → 64 | 34 → 34 | 18 → 18 | 39 → **43** | 23 → **7** | 94 → 94 |
| Glitch-Hop | 37 → **46** | 41 → **51** | 71 → 71 | 35 → 35 | 21 → 21 | 41 → **45** | 18 → **2** | 92 → 92 |
| **Mittel** | 40 → **49** | 39 → **51** | 68 → **69** | 25 → 25 | 19 → **20** | **38,5 → 43,3** | **28 → 7** | **92,7 → 92,9** |

**Was in fast jedem Dark-Psy-Wurf gleich war (40 Würfe) – vorher 14 Dinge, nachher 9:**

| vorher | nachher |
|---|---|
| 40/40 Mastering „Straff“ · 40/40 kein Charakter · 40/40 keine Überraschung | 40/40 Mastering „Straff“ (das gehört zum Stil) · 33/40 keine Überraschung (sechs verschiedene) |
| **38/40 die Melodie beginnt auf der Eins** | **31/40** |
| **33/40 die Melodie beginnt auf dem Grundton** | **aus der Liste verschwunden** |
| 33/40 der Track fängt mit einem Intro an | 29/40 (drei verschiedene) |
| 33/40 genau ein Breakdown | 22/40 (drei verschiedene) |
| 32/40 dasselbe Kick-Muster | 32/40 (bleibt – die gerade Kick ist Pflicht des Stils) |
| 28/40 dieselbe Bass-Figur | 26/40 (zwölf verschiedene) |
| 24/40 dieselbe Phrasenlänge | 21/40 |
| 21/40 Phrygisch | 21/40 (das gehört zum Stil) |
| 20/40 acht Teile · 20/40 zwei Drops · 20/40 zweite Stimme „Schatten“ | **alle drei aus der Liste verschwunden** |

**Und wie viel die drei häufigsten Werte je Merkmal abdecken:**

| Merkmal | vorher | nachher |
|---|---|---|
| Liedform | 82,5 % (4 verschiedene) | **37,5 %** (13) |
| Reihenfolge der Teile | 82,5 % (4) | **42,5 %** (12) |
| Lead-Art | 77,5 % (6) | **60,0 %** (8) |
| Motiv | 42,5 % (15) | **25,0 %** (22) |
| Klang der Melodie | 22,5 % (29) | 27,5 % (28) |
| Hook-Rhythmus | 20,0 % (33) | **17,5 %** (35) |
| Tonhöhen-Kontur | 22,5 % (31) | **15,0 %** (37) |

### Die Qualität hält

- **Eingängigkeit** (`tests/ohrwurm_test.py`): im Mittel über alle Stile 92,7 → **92,9 %**; je Stil weiter ≥ 0,84 im Mittel und
  ≥ 0,6 im schwächsten Wurf.
- **Melodie-Engine** (`tests/melodie_test.py`): Akkordtöne auf den Vierteln, begründete Noten, Groove-Bezug, Motiv-Wiederholung,
  Haupt-Motiv in den Variationen, Halbton gegen den Bass – alles grün. Zwei Dinge mussten dafür nachgezogen werden:
  * **Reibung gegen den Bass** (Synthwave 2,3 %, Hip-Hop 1,6 %, Glitch-Hop 1,3 % statt höchstens 1 %): Seit der Haken nicht
    mehr immer auf der Eins beginnt, klang ein Ton öfter über eine **Akkordgrenze** hinaus – und `an_akkorden_teilen` schlägt
    ihn dort neu an, mitten in einem anderen Akkord. `melodie.richten` prüft jetzt auch diese Stelle. Dazu rechnet es mit
    demselben Bass wie die Messung („der klingende Bass“ ist dort auch der zuletzt angeschlagene) und richtet nach dem
    Kontur-Ausgleich noch einmal.
  * **Psycore bleibt luftig**: Weil die Melodien mehr Pausen als Gestaltmittel nutzen, hätte der Bass in jeder Lücke geantwortet
    (65 Antwort-Töne in 12 Würfen statt höchstens 48). Neue Grenze `generator.ANTWORT_HOECHSTENS` – in Psycore höchstens vier
    Antwort-Töne im ganzen Wurf.
- **Phrasen-Formen in den sparsamen Familien**: In `techno`, `ruhig` und `welle` hat jede Form die Gestalt **„A ? A ?“** –
  Takt 1 und Takt 3 sind immer das Motiv. Ohne diese Regel verfehlten Downtempo, Dub-Techno und Synthwave die Pflicht „die
  Melodie ist ein Motiv“ (`tests/genre_identitaet_test.py`).
- **Genre-Identität**: Der Klassifikator erkennt 98,9 % der Würfe richtig; jede Pflicht gilt, kein Verbot wird gebrochen.
- **Lautheit der Liedteile** (`tests/liedteil_test.py`): kein Teil vor dem ersten Drop lauter als der Drop (21 Würfe, 0 Ausreißer).
- **Zielkorridore je Stil und Art** (`werkzeug/abgleich.py`): siehe „Was offen bleibt“ unten.
- **Gleiche Saat = gleicher Track**, alte Projekte laden unverändert, Synth-Bann gilt am Endzustand, kein Gesang automatisch,
  keine Melodien geschützter Songs. Rechenlast im Klang-Kern unverändert (die Vielfalt steckt im Würfel, nicht im Ton).

### Neue und geänderte Dateien

`charakter.py` (neu) · `gedaechtnis.py` (neu) · `ueberraschung.py` (neu) · `werkzeug/vielfalt.py` (aus 1.58) ·
`generator.py` (Charakter, Liedformen, Psy-Bass, Antwort-Grenze) · `melodie.py` (Haken, Verwandlungen, Lage und Einsatz,
Lead-Arten, Richten) · `ohrwurm.py` (Auswahl mit Abstand) · `bogen.py` (Bogenlänge nach Charakter) · `zweit.py` (Gedächtnis,
gewürfelte Ausweich-Reihenfolge) · `tekk.py` (Wurfkarte, Einstellung, Gedächtnis beim Würfeln) · `modell.py` (die neuen Felder
im Projekt).

### Die Prüfsummen von „Kurz = 1.43“ sind neu geschrieben

`tests/kurz_referenz.json` hält fest, dass die Spielmethode „Kurz“ Note für Note den Track von 1.43 gibt. Der Würfel hat sich in
1.59 **mit Absicht** geändert – die Referenz ist mit `python3 tests/bogen_test.py --referenz` neu geschrieben. Ein Projekt, das
mit einer älteren Fassung gewürfelt wurde, klingt unverändert: es bringt seine Muster mit.

**Warum der falsche Drop die halbe Zeit dauert und nicht vier Takte.** Zuerst waren es vier Takte, dann acht. Beide Male
verfehlte Dark Psy Saat 29 die Regel „kein Liedteil vor dem ersten Drop ist lauter als der Drop“ (`tests/liedteil_test.py`:
+1,41 bzw. +0,78 LU, erlaubt sind +0,6): Der Aufbau davor ist eine sich aufbauende Rauschfahne, und ein sehr kurzer Drop
misst integriert weniger als sie. Mit einem halb so langen Drop wie sonst (16 statt 32 Takte) ist der Abbruch immer noch
deutlich zu hören – und die Bühnen-Regel hält. Dasselbe gilt für „Mini-Drop“.

## Neu in Version 1.60 – Nachtrag zu 1.59: zwei Tests, die am neuen Würfel hängen blieben

- **Mastering, „Club −9“:** Der Test rechnete 30 Sekunden und maß ab Sekunde 12. Die lange Eingangs-Lautheit folgt nach oben
  bewusst langsam (ab 1.49, damit ein leiser Teil leise bleibt) – bei einem **sparsamen, hypnotischen** Track, wie ihn der
  Charakter „Sog“ seit 1.59 mit Absicht würfelt, braucht sie länger. Gemessen an Techno Saat 8 (Charakter „Sog“, 130 BPM):
  ab Sekunde 12 erst −10,0 LUFS, ab Sekunde 25 schon −9,7; alle anderen geprüften Tracks (Techno 5, Tekk 8, Dark Psy 8) liegen
  von Anfang an auf −9,0 ± 0,15, und der True Peak bleibt überall bei −1,4 dBTP, also unter der Decke. Der Test rechnet jetzt
  42 Sekunden und misst ab Sekunde 24 – er prüft damit das Ergebnis statt des Einschwingens. Am Klang-Kern ändert sich nichts.
- **Bewertungen, „viermal gut kommt leicht öfter“:** Dieser Test war schon in 1.58 rot – also vor jeder Würfel-Änderung. Er
  zählt, wie oft eine selten gewürfelte Lead-Art nach vier guten Bewertungen vorkommt, und verlangte „höchstens doppelt so oft
  plus drei“. Seit jeder Stil mehr Lead-Arten mit flacheren Gewichten hat (1.59), ist die Zahl je Art kleiner und streut
  stärker. Entscheidend ist der Faktor, und der bleibt bei ×1,5 gedeckelt; die Grenze steht jetzt bei „dreifach plus drei“.
- **`tests/ui_test.py`, „Springen wechselt jeden Takt die Variation“:** wartet nicht mehr acht Sekunden nach der Uhr, sondern
  auf sechs Takte, die der Klang-Kern wirklich gespielt hat (harte Grenze 60 s). Auf einem langsamen Läufer vergingen in acht
  Sekunden weniger als drei Takte – der Test wurde sporadisch rot, obwohl das Springen tat, was es soll.

## Neu in Version 1.61 – Nachtrag zu 1.59: die Zielkorridore halten wieder

Der Mess-Abgleich (`tests/abgleich_test.py`, zwei Saaten je Stil gegen die Zielkorridore) war nach 1.59 rot. Zwei Ursachen,
beide an der Wurzel angegangen – und beide sind dieselbe Art von Befund wie 1.56 („Instrumente vorn“):

- **„Melodie zu leise“ (Psytrance Saat 21: `a_lead` −14,0 dB, Korridor ab −13,0).** Ein Haken mit Pausen trägt bei gleichem
  Pegel weniger Energie in die Mischung als einer, der durchläuft – und seit 1.59 würfelt der Charakter sparsame Melodien mit
  Absicht. Genau dieses Argument steht seit 1.56 in GENRES.md für Aufnahmen; jetzt gilt es auch für den Synth.
  Neu: `schliff.lead_dichte_ausgleich` – liegt die Melodie im vollen Teil unter sechs Anschlägen je Takt, bekommt sie bis zu
  **1,5 dB** dazu (nie weniger, nie mehr). Der Pegel gegen die Kick bleibt damit, wo der Stil ihn haben will.
- **„zu wenig Sub“ (Dark Psy Saat 27: `sub` −15,4 dB, Korridor ab −12,5).** 1.59 ließ den rollenden Psy-Bass auch als
  **Rechteck** würfeln, damit seine Farbe wechselt. Ein kurzes, helles Rechteck bringt aber zu wenig Grundton mit – auch mit
  mehr Sub und ohne scharfe Resonanz blieb das Band 2,9 dB unter dem Korridor. Die Welle bleibt deshalb die **Säge**; die Farbe
  wechselt über Filter (0,24 … 0,42 statt 0,27 … 0,33) und Resonanz (fünf Stufen bis „kernig“ statt einer festen). Das sind
  **vier Sorten statt der einen** bis 1.58 („Säge dunkel/warm × weich/kernig“) – gemessen in 40 Dark-Psy-Würfen alle vier.
  Dazu hängt der Sub jetzt am Filter: je heller es steht, desto mehr Sub (bis 0,5), damit der Grundton nicht mit dem Filter
  mitgeht. Eine **scharfe Resonanz** bekommt der Bass nicht mehr – sie macht eine Spitze in den Mitten und frisst den Grundton.

Gemessen über sieben Stile und sechs Saaten (`werkzeug/abgleich.py --saaten 6`): Würfe außerhalb der Korridore vorher (1.58)
7 von 42, nach 1.59 12 von 42, jetzt wieder 7 von 42. Lautheit, True Peak und Korrelation lagen die ganze Zeit unverändert
(−12,2 ± 0,3 LUFS, Spitze ≤ −1,3 dBTP).

### Die Entscheidung dahinter: Korridore halten, Charakter-Spannen bleiben

Der Track-Charakter verschiebt Messwerte – das ist seine Aufgabe. Damit stand die Wahl: **die Korridore weiten**, bis sie die
Charakter-Spannen abdecken, oder **die Spannen begrenzen**, bis die Korridore halten. Beides wäre vertretbar gewesen; dies ist
die Entscheidung und ihre Begründung:

1. **Zuerst gemessen, ob die Spannen überhaupt die Ursache sind.** Mit ±0,03 statt ±0,055 Filterlage und ±28 statt ±42 %
   Melodie-Dichte waren es **genau dieselben 12 Ausreißer von 42**. Die Verschiebung kommt also nicht vom Färben, sondern vom
   **anderen Material** (andere Liedformen, Motive, Lead-Arten, Instrumente). Eine Begrenzung der Spannen hätte Vielfalt
   gekostet, ohne einen einzigen Ausreißer zu verhindern – sie wäre reine Selbstberuhigung gewesen. Die Spannen bleiben daher,
   wie sie sind (±0,045 Filterlage, ±34 % Melodie-Dichte, ±25 % Spuren).
2. **Kein Korridor wurde geweitet.** Die beiden Ausreißer, die der Test wirklich anschlägt, sind an der Ursache behoben: eine
   sparsame Melodie bekommt den Pegel, der ihr zusteht (`lead_dichte_ausgleich`), und der rollende Psy-Bass behält die Welle,
   die seinen Grundton trägt. Das sind Mischungs- und Klangregeln, keine verschobenen Messlatten.
3. **Was wirklich zählt, stimmt unverändert:** Lautheit −12,2 ± 0,3 LUFS, True Peak ≤ −1,3 dBTP, kein Liedteil vor dem ersten
   Drop lauter als der Drop, Korrelation im Plus, Pflicht und Verbote jedes Stils.

Ehrlich dazugesagt: Die **Zahl** der Würfe, die 0,2 bis 2,2 dB neben einem Korridor liegen, ist mit 1.59 nicht kleiner
geworden – sie ist nur wieder so groß wie vorher. Die Korridore sind an „Klassisch“ gemessen und beschreiben einen
*durchschnittlichen* Wurf des Stils; ein Stil, der absichtlich auch sparsame und dichte Würfe kennt, streut darum breiter.
Wer das eines Tages sauber haben will, misst die Korridore je **Charakter** nach – so, wie es 1.56 für die Würfel-Arten
gemacht hat.

## Neu in Version 1.62 – Nachtrag: ein geteiltes Stück Unsinn im Zufallstest

`tests/robust_test.py` verbiegt 1500-mal ein gutes Projekt und prüft, dass die Maschine jede beschädigte Datei abweist. Das
Stück Unsinn, das es einsetzt, kam aus einer festen Liste – und in dieser Liste stehen auch **Listen und Verzeichnisse**.
Landete dasselbe Objekt an zwei Stellen des Baums, konnte das Verbiegen daraus einen **Ring** bauen (es steigt ja in Listen und
Verzeichnisse hinab), und `json.dump` brach mit „Circular reference detected“ ab – ein Fall, den es als Datei nie gibt. Seit
1.59 hat ein Projekt ein paar Felder mehr (Charakter, Überraschung), und damit trat es wirklich auf. Jedes Stück Unsinn ist
jetzt eine eigene Kopie.

## Neu in Version 1.63 – „Durchlauf“ bekommt volle Variationen

Die neue Liedform **„Durchlauf“** (ein durchlaufendes Stück ohne Drop, für die ruhigen Stile – siehe 1.59) stellte ihre Kette
aus Halb- und Nebenvariationen zusammen. Bei Ambient-Techno konnte das ein ganzes Lied ergeben, in dessen **Kette keine
einzige Melodie-Note** steht: die Melodie liegt in den vollen Variationen, und die kamen in dieser Form nicht vor. Hörbar war
das als ein Stück, das nur atmet und nie singt – und `tests/mitspiel_test.py` fiel darüber (der Mitspiel-Modus fand nichts, auf
das er antworten konnte). „Durchlauf“ hat jetzt volle Variationen in der Kette. Geprüft über **alle Stile x alle Formen x vier
Saaten**: kein Lied mehr ohne eine Melodie in der Kette.

Dazu zwei Kleinigkeiten:

* `generator.erzeugen(..., charakter="Erzähler")` nagelt den Charakter fest. Tests, die einen bestimmten Track brauchen
  (mitspiel_test), hängen sonst daran, welchen Charakter die Saat gerade würfelt – und der ändert sich, sobald die Liste der
  Charaktere je Stil wächst.
* `tests/kurz_referenz.json` (die Note-für-Note-Referenz von `bogen_test`) ist neu erzeugt, weil sich mit der Form auch die
  Melodien geändert haben.


## Neu in Version 1.64 – ungerade Phrasen und ein Groove je Charakter

Zwei Dinge, die auffielen, nachdem eine Weile Dark Psy gelaufen war: die Melodien ähnelten sich, und **jeder Aufbau klang
gleich**. Gemessen stimmte das auch – und zwar aus zwei Gründen, die beide mit dem Raster zu tun hatten.

**1. Der Bogen darf ungerade geteilt werden.** Bis 1.63 bestand jeder lange Bogen aus gleich langen Viertaktern: 8 Takte
= 4 + 4, 16 Takte = 4 + 4 + 4 + 4. Die Frage lag damit in **jedem** Wurf auf Takt 4 und die Antwort auf Takt 8 – nach zwei
Würfen weiß das Ohr, wann der Satz zu Ende ist. Jetzt würfelt die Maschine auch schiefe Schnitte:

| Schnitt | wie es heißt | wie es klingt |
|---|---|---|
| 4+4 bzw. 4+4+4+4 | gerade | wie bisher |
| 5+3 | hinkender Vordersatz | der erste Satz zieht sich, die Antwort kommt überraschend früh |
| 3+5 | gedehnte Antwort | der Ruf ist kurz, die Antwort lässt auf sich warten |
| 6+2 | später Schluss | langer Atem, dann ein knapper Schluss |
| 2+6 | kurzer Ruf, lange Antwort | ein Zuruf, dann eine ganze Erzählung |
| 5+3+5+3 | zweimal hinkend | der ganze Bogen humpelt – mit Absicht |

Die **Gesamtlänge bleibt 8 bzw. 16 Takte**, der Bogen passt also weiter in jeden Liedteil und läuft nie gegen die Lied-Kette;
nur die Stellen, an denen er atmet, wandern. Gekürzte Phrasen behalten ihren Schluss (er rückt einen Takt vor), gedehnte
bekommen ein Echo des Hook-Kopfs, eine Oktave tiefer und leiser, und schließen erst danach. Welcher Schnitt fällt, bestimmen
der Stil (Glitch-Hop und die Psy-Familie teilen am liebsten schief, Techno und Dub-Techno am seltensten) **und der Charakter**:
„Sog“ und „Maschinenraum“ bleiben im Raster, „Karussell“, „Fieber“ und „Erzähler“ teilen schief. Der Schnitt steht in der
Wurfkarte unter „Bögen“ – zum Beispiel *Bögen · Welle (16 Takte, 5+3+4+4: hinkender Vordersatz)*.

**2. Jeder Charakter hat jetzt auch einen Groove.** Bis 1.63 lag das Timing allein an der Stil-Familie: zwei Dark-Psy-Würfe
hatten dieselbe Kick, dieselbe Hat **und** dasselbe Timing, egal welchen Charakter sie trugen – „Glut“ (glimmt vor sich hin)
und „Fieber“ (ohne Ruhe) spielten gleich genau. Jede der 14 Persönlichkeiten trägt nun eine eigene Handschrift: sie sitzt
hinter oder vor dem Schlag, lässt die Gegenschläge wippen und legt jeden Schlag ein wenig anders. In der Wurfkarte steht sie
als eigene Zeile „Groove“ – *schleppend, wippend* für Glut, *weit vorn* für Fieber, *gerade* für Maschinenraum.

Dabei gilt:

* Die **Kick bleibt immer genau** auf dem Raster, ebenso Bass, Melodie und Stab. Nur Snare, Hats und Percussion grooven – der
  Puls des Stils darf nicht verschwimmen, und die Seitenkette der Mischung hängt an der Kick.
* Die **Eins jedes Takts** bleibt stehen, Akzente rücken nur halb so weit.
* Mehr als **±16 % eines Sechzehntels** gibt es nie (bei 170 BPM rund 14 ms), und auf einen schon belegten Nachbarschritt zu nur ein Bruchteil davon – es soll ein Gefühl sein, kein hörbarer Fehler.
* Am **Swing des Stils** wird nicht gedreht: die Handschrift-Regeln der Genres („Swing“, „kein Swing“) bleiben unberührt.
* **Maschine bleibt Maschine.** Die Psy-Familie, Psycore und die Wellen (Synthwave, Darkwave) sitzen mit Absicht auf dem
  Raster – dort lebt nur die Anschlagstärke. Der Charakter rührt ihr Timing nicht an; ein Psytrance, dessen Hats wippen,
  wäre keins mehr. Seine Vielfalt bringt er dort über Bogen-Schnitt, Melodie, Besetzung und Überraschungen ein. Es
  grooven Tekk, Hardtekk, Techno, Acid, die ruhigen Stile, Dub und die Hip-Hop-Familie.
* Die Streuung liegt **fest je Saat und Schritt** – wie ein Schlagzeuger, der immer gleich spielt, nicht wie ein Zufall je
  Durchlauf. Dieselbe Saat gibt denselben Track.

**Was es gebracht hat.** Gemessen über 18 Stile x 16 Würfe (`werkzeug/vielfalt.py`, mit demselben erweiterten Werkzeug für
beide Stände):

| | 1.63 | 1.64 |
|---|---|---|
| Vielfalt insgesamt | 42,8 % | **44,3 %** |
| davon Melodie | 49,9 % | **54,5 %** |
| davon Groove | 23,5 % | **26,7 %** |
| Zwillinge (zwei fast gleiche Würfe) | 7,6 % | **4,4 %** |
| Eingängigkeit | 93,1 % | 93,1 % |

Bei Dark Psy – dem Stil, der den Anstoß gab – fielen die Zwillinge von 10,8 auf 6,7 %, die Melodie-Vielfalt stieg von 56,7 auf
62,3 %. Die Eingängigkeit blieb Wert für Wert gleich: die Bögen wurden verschiedener, nicht beliebiger.

**Das Messwerkzeug sah bis jetzt die halbe Wahrheit.** `werkzeug/vielfalt.py` verglich die kurze Phrase des Musters – im
Betrieb steht die Spielmethode aber auf „Bögen“, gehört wird also der **Bogen**. Zwei Würfe mit demselben Hook, aber
verschieden geschnittenen Bögen galten darum als gleich, und vom Timing sah die Messung gar nichts. Beides misst sie jetzt
(Rhythmus und Kontur der wirklich gespielten Linie, dazu das Versatz-Bild der Trommelspuren). Die Zahlen oben sind mit dem
erweiterten Werkzeug für **beide** Stände erhoben, sind also vergleichbar.

**Zur Note-für-Note-Referenz.** `tests/kurz_referenz.json` ist neu gezogen, weil der Groove des Charakters am Track den
**Versatz** ändert. Nachgeprüft über alle 18 Stile x 6 Saaten: mit auf null gesetztem Versatz ist der Track in 108 von 108
Würfen Wert für Wert derselbe wie in 1.63; der Versatz selbst wandert im Mittel um 3,9 % und höchstens 15 % eines
Sechzehntels. Anschläge, Töne, Längen, Chance, Wirbel und Bindung sind unverändert. Der Mess-Abgleich je Genre
(`tests/abgleich_test.py`) bleibt grün – Lautheit, Spitze, Bänder und Korrelation ändern sich durch das Timing nicht.

## Neu in Version 1.66 – das Radio

Die Maschine spielt jetzt von allein weiter: **ein Wurf läuft, in groben Abständen würfelt sie den nächsten und blendet
hinüber** – mit denselben Übergängen wie beim Würfeln von Hand (Vorbote, Morph, Tunnel, Kaskade, Puzzle …). Eine Stunde
Musik, ohne eine Taste anzufassen – gedacht zum Dazuspielen auf der Handpan.

**Wo es sitzt:** Fenster *Spielen* → ZS3 noch zweimal antippen (Spielen → Lied → **Radio**), oder auf der Lied-Seite der
Knopf **„Radio ▸“**, oder MENU → Abschnitt *Radio*.

**Sender** – eine Stilauswahl mit Namen. Fest dabei: *Alles*, **Dark Psy · Psycore · Tekk**, *Psy*, *Tekk*, *Ruhig*,
*Beat*. Eigene legst du an, ohne etwas zu tippen: in der Senderliste die Stile ankreuzen und unten
**„＋ Sender aus dieser Auswahl anlegen“** – den Namen vergibt die App (z. B. „Dark Psy · Psycore“). Drehen auf einem
eigenen Sender entfernt ihn wieder.

**Wann gewechselt wird** (MENU → Radio, oder Regler 3 auf der Radio-Seite):

| Einstellung | Grundwert | Bedeutung |
|---|---|---|
| Wechsel alle | 5 min | 3 · 5 · 8 · 12 · 20 Minuten |
| Gewechselt wird | am Ende des Liedteils | *am Ende des Liedteils* (die Zeit läuft ab, gewechselt wird erst, wenn der Teil zu Ende ist – so sitzt es musikalisch) · *genau nach der Zeit* · *nach jedem Ketten-Durchlauf* |
| Tonart halten | an | Grundton und Leiter bleiben über alle Würfe gleich – dann kannst du eine Stunde Handpan dazu spielen. (Steht „Tonart folgt der Handpan: automatisch“, hört die Maschine weiter auf die Handpan.) |
| Tempo | bleibt wie jetzt | oder *jeder Wurf bringt sein eigenes* – der Übergang zieht das Tempo dann sauber mit |
| Nur spielen, was gefällt | aus | es werden nur Würfe gespielt, deren Klänge, Art, Liedform und Charakter du gut bewertet hast (verbannte Klänge kommen nie) |

**Bedienen, während es läuft** (alles per Finger *und* per Taste):

| Taste | Knopf | Was passiert |
|---|---|---|
| ↑ | **+ gut** | Dieser Wurf gefällt: seine Klänge, Stil + Würfel-Art, **Liedform** und **Charakter** kommen danach öfter |
| ↓ | **− raus** | gefällt nicht: kommt seltener – und es wird sofort weitergeschaltet |
| SEL | **▶▶ nächster** | sofort auf den nächsten Wurf (ist das Radio aus, schaltet SEL es an) |
| ← | **‖ festhalten** | der laufende Wurf bleibt – das Radio schaltet nicht weiter, bis du ihn freigibst |
| → | **♥ behalten** | der laufende Wurf geht in die **Set-Liste** und ist damit gesichert |
| BACK | ◂ Lied | zurück zum Spielen – das Radio läuft weiter |

Regler auf der Radio-Seite: **1 Sender · 2 Wechsel alle · 3 Gewechselt wird · 4 Nur was gefällt** (drücken = Grundwert).

**Langspur mitschneiden:** auf der Radio-Seite der Knopf **„● Langspur mitschneiden“** – wie jede Aufnahme erst nach
**ADMIN halten + 5 s** auf dem Knopf. Der Mitschnitt läuft über alle Würfe und Übergänge hinweg weiter; eine ganze
Radio-Stunde landet in einer Datei.

**Warum nichts stockt:** Ein Wurf zu rechnen dauert mehrere Sekunden – das darf man nie hören. Darum rechnet ein
Hintergrund-Faden den **nächsten Wurf schon rund eine Minute vorher fertig**; beim Wechsel wird er nur noch
hinübergeblendet (wenige Millisekunden). Geht beim Würfeln etwas schief, läuft der laufende Track einfach weiter und
das Radio versucht es beim nächsten Mal erneut. Im Dauertest und im Auftritts-Modus ändert das Radio nichts an diesen
Regeln: es schaltet weiter, sucht aber keine Updates und lädt nichts.

## Neu in Version 1.65 – der Groove weicht anderen Schlägen aus

Der CI-Lauf von 1.64 ist an der Ton-Fehler-Suche hängengeblieben, darum hat der Zynthian 1.64 nie bekommen (`stabil` blieb
auf 1.63). Ein einziger Fall fiel durch: *Dub-Techno → Dub aus „Intro“ (kaskade)* – der größte Sprung zwischen zwei Abtastwerten
stieg von 0,85 auf 0,91. Nachgestellt: es lag am Groove des Charakters. Während eines Übergangs laufen zwei Tracks
gleichzeitig; ein Hat, den der Charakter nach hinten schiebt, fiel dort mit einem anderen Schlag zusammen, und beide Wellen
addierten sich zu einer Kante, die die Fehlersuche zu Recht als möglichen Knacks zählt.

Zwei Dinge dagegen, beide klein:

* **Kein Schritt wandert mehr auf einen anderen Schlag zu.** Trägt der Nachbarschritt in der Richtung, in die ein Hat
  rutschen soll, schon eine Kick, Snare, Hat oder Percussion, geht er nur halb so weit und höchstens 40 % des erlaubten
  Wegs. Musikalisch ist das ohnehin richtig: ein Groove lebt davon, dass die Schläge auseinander liegen, nicht davon, dass
  sie aufeinander fallen.
* **Der größte Versatz ist von ±20 auf ±16 % eines Sechzehntels gesunken** (bei 170 BPM rund 14 ms). Gemessen wurde der
  Versatz ohnehin nie weiter als ±15 % – die Handschrift bleibt also, wie sie war, es fehlt nur die Spitze, die niemand
  gebraucht hat.

Sonst ist alles wie in 1.64. Gemessen bleibt es dabei, nur minimal verschoben, weil die Schläge etwas weniger weit gehen.



## Neu in Version 1.67 – der Bass-Bogen und die Textur-Schicht

Zwei Dinge, die vor allem bei **Dark Psy, Psycore und Hi-Tech** den Unterschied machen – dort, wo der Bass die eigentliche
Hauptstimme ist und die Tiefe aus einer Schicht kommt, die nie stehen bleibt.

### Der Bass-Bogen: die Bassfigur entwickelt sich über das ganze Lied

Bis 1.65 hatte ein Wurf **eine** Bassfigur. Die dreizehn Variationen bekamen davon nur kleine Abwandlungen – eine Wendung am
Taktende, ein paar Oktavsprünge, im Intro jeder zweite Ton. *Welche* Sechzehntel besetzt sind, welche Stufen der Tonleiter
der Bass greift und wie lang seine Töne sind, war vom Intro bis zum Outro dasselbe. Seit 1.44 hat die Melodie einen Bogen
über das ganze Lied; der Bass hatte keinen.

Jetzt hat er einen. Je Wurf wird eine **Bogen-Form** gewürfelt (sie steht in der Wurfkarte unter „Bass-Bogen“):

| Form | was sie tut |
|---|---|
| **Sog von unten** | knapp im Intro, Stufe für Stufe dichter, im Drop die volle Rolle |
| **Zwei Herzen** | der zweite Durchlauf hat eine andere Figur als der erste |
| **Treppe** | jeder Teil eine Stufe dichter, das Outro fällt zurück |
| **Pumpe** | voll und ausgedünnt im Wechsel – der Bass atmet mit dem Lied |
| **Maschine** | durchgehend dicht – nur Intro, Break und Outro weichen ab |
| **Welle** | schwillt an und ebbt wieder ab, zweimal über das Lied |
| **Triolen-Sog** | der zweite Durchlauf kippt in Triolen (Hi-Tech, Psycore) |

Die Form sagt je Stelle im Lied, welche **Stufe** der Figur dort spielt: *knapp · mit Lücke · atmend · voll · trocken ·
gezogen · rollend · treibend · mit Oktaven · mit Wendung · Triolen · weg*. Das ist nicht dasselbe wie lauter und leiser –
die Figur selbst ändert sich:

* **mit Lücke** – in jeder zweiten Viertel fällt das mittlere Sechzehntel weg: aus „K–BBB“ wird „K–B B“. Es hüpft, statt zu
  rollen.
* **knapp** – bei einer rollenden Figur fällt jede zweite Viertel ganz weg (die Rolle bleibt eine Rolle, sie setzt nur
  seltener an), sonst bleiben nur die tragenden Töne.
* **rollend** – jedes freie Sechzehntel zwischen den Kicks bekommt einen Ton. Bei einem Off-Beat-Bass (Tekk, Techno) heißt
  das etwas anderes: dort kommt nur in jeder zweiten Viertel ein Nachschlag dazu – ein Off-Beat-Bass bleibt ein
  Off-Beat-Bass.
* **treibend** – die Betonung wandert auf das letzte Sechzehntel der Viertel: es drängt in die nächste Kick.
* **Triolen** – die Rollentöne stehen auf dem Triolen-Raster (Versatz ±33 % eines Sechzehntels). Das Raster der Maschine
  bleibt unberührt; nur der Versatz des Schritts sagt, wann der Ton wirklich klingt. Das ist der „Triolen-Bass“ aus dem
  Hi-Tech.
* **trocken / gezogen** – die Länge der Töne: kurz abgeschnitten oder bis kurz vor die nächste Kick gezogen.

**Die Kick behält ihren Platz.** Kein Basston sitzt auf einem tragenden Kick-Schlag, und keiner klingt noch, wenn die
nächste Viertel-Kick kommt (in 1.65 kamen sich beide in acht von rund 6700 Tönen ins Gehege, jetzt in keinem). Seitenkette,
Pegel und Filter des Basses rührt der Bogen nicht an – er schreibt nur Noten.

**Eine eigene Filterfahrt je Teil.** Der Bass bekommt dieselbe Behandlung wie die Melodie seit 1.44, nur mit eigener Kurve:
im **Intro** geht das Filter über den Teil auf (der Bass schält sich heraus), im **Aufbau** fährt es weiter auf und die
Resonanz kommt dazu, im **Drop** wandert es in einer langsamen Welle (bei Dark Psy und Hi-Tech das halbe Genre), im
**Breakdown** und im **Outro** zieht es zu. Je Stil verschieden stark (Psy ganz, die ruhigen Stile flach), der Charakter
zieht mit, und es dreht den Bass nie ganz zu.

**Die Handschrift des Stils geht vor.** Nach dem Bogen prüft der Würfel die Bass-Pflichten des Stils nach („rollender Bass
(KBBB)“, „Off-Beat-Bass“, „treibender Achtel-Bass“); ist eine verletzt, werden die kühnsten Stellen der Reihe nach
zurückgenommen, bis sie wieder stimmt. **Dub** bleibt außen vor: dort ist der Bass Ton für Ton ein Riddim aus der Sammlung.

### Die Textur-Schicht: etwas, das nie stehen bleibt

Was Dark Psy „tief“ macht, ist eine Schicht unter und zwischen den Stimmen: Rauschen, Granulares, Atmosphäre, rückwärts
laufende Reste, langsam wandernde Resonanzen. Flächen und Effekte gab es schon – aber die spielen Muster und wiederholen
sich alle zwei Takte.

Die neue Schicht wiederholt sich nicht. Über acht Minuten gleicht kein Abschnitt einem früheren: ihre Bewegung ist eine
Summe von Schwingungen, deren Dauern paarweise in keinem einfachen Verhältnis stehen (23 bis 307 Sekunden, je Wurf
gewürfelt und noch einmal um einen krummen Faktor gedehnt). Sie ist **leise** (höchstens rund 30 dB unter der Summe),
trägt nie den Takt, und unter 170–260 Hz gehört der Platz weiter Kick und Bass.

* **Je Stil verschieden stark:** Dark Psy, Psycore und Hi-Tech viel · Psytrance und Dub-Techno mittel · Techno, Tekk und
  Hardtekk wenig. Die ruhigen Stile bekommen eine andere Art: weich und langsam statt körnig und wandernd.
* **Der Charakter zieht mit:** „Katakombe“ und „Sog“ (sparsam, finster) bekommen viel davon, „Maschinenraum“ und „Fieber“
  (dicht, hell) fast nichts – aber nur zu vier Zehnteln, damit der Stil die Hauptsache bleibt.
* **Im Break deutlicher als im Drop:** im Drop steht sie hinter der Musik, im Breakdown füllt sie den Raum.
* In der Wurfkarte steht sie unter „Textur-Schicht“ (Art und Stärke).

**Wo sie sitzt – und warum dort.** Nicht auf einer Spur: alle acht sind vergeben, und eine neunte geht nicht (acht
Nummern-Tasten, acht Bits je Stumm-Maske, Projekt-Format). Auch nicht auf der neunten, unsichtbaren Stimme: die gehört
seit 1.44 der zweiten Stimme – und sie ist eine Schritt-Stimme, die sich damit genauso wiederholen würde. Sie sitzt als
**eigener Weg im Klang-Kern** (`engine.c`, `tm_textur`): Rauschen durch drei langsam wandernde Resonanzen, dazu rückwärts
gelesene Körner aus der Mischung selbst. *Wie* sie sich bewegt, entscheidet der Kern nicht – das rechnet `textur.py` und
schickt es viermal je Sekunde; so gibt es für die Bewegung eine einzige Quelle, sie ist ohne Ton prüfbar, und dieselbe Saat
gibt dieselbe Schicht. Der Weg läuft nur, wenn er eingeschaltet ist, und kostet im Leerlauf nichts.

### Gemessen

`werkzeug/vielfalt.py 20` über 18 Stile, **vorher und nachher mit demselben Werkzeug** (es misst seit 1.67 auch die
Bassfigur-Entwicklung und die Textur-Schicht):

| | Vielfalt | Zwillinge | Eingängigkeit |
|---|---|---|---|
| **Dark Psy** | 41,2 % → **44,8 %** | 12,1 % → **6,3 %** | 91,5 % → 91,5 % |
| **Psycore** | 42,1 % → **45,9 %** | 6,8 % → **1,6 %** | 89,5 % → 89,5 % |
| **Hi-Tech** | 41,6 % → **45,2 %** | 8,9 % → **1,1 %** | 94,0 % → 94,0 % |
| über alle 18 Stile | 42,0 % → **45,0 %** | 8,2 % → **3,8 %** | 93,0 % → 93,0 % |

Die Eingängigkeit bleibt Wert für Wert gleich – an der Melodie ändert 1.67 nichts.

## Neu in Version 1.68 – der Aufbau wird gewürfelt, nicht abgelesen

Bis hierher war eine Liedform eine **Liste mit festen Längen**: „Drop:V16 V16" waren immer 32 Takte. Zwei Würfe derselben Form
hatten darum Takt für Takt denselben Aufbau – derselbe Drop an derselben Stelle, gleich lang. Nur die Stimmung dehnte alles um
einen festen Faktor. Drei Dinge ändern das.

**1. Jeder Teil bekommt seine Länge gewürfelt.** Ein Intro kann halb so lang sein wie sonst oder doppelt, ein Drop sich
ziehen, ein Breakdown kurz abreißen. Damit das nicht quer zur Lied-Kette und zu den Bögen läuft, muss das Ergebnis auf dem
Raster der üblichen Teil-Längen landen – 4, 8, 12, 16, 24, 32 oder 48 Takte. Passt ein gewürfelter Faktor nicht aufs Raster,
gilt er nicht und der nächste wird versucht. Aufbauten bleiben unangetastet, die sind immer genau ein Durchlauf. Damit ein
Lied nicht aus dem Ruder läuft, zieht es sich von selbst zusammen, wenn es schon zu lang geworden ist. Der Charakter zieht mit:
erzählende Charaktere bekommen längere Teile, knappe kürzere.

Gemessen über 18 Stile: dieselbe Form wird jetzt im Mittel in **4,1 verschiedenen Längen** gebaut statt immer gleich; die
Lieder liegen zwischen 66 und 204 Takten.

**2. Halbzeit.** Mitten im Lauf fallen die **Trommeln auf halbe Zeit**, während das Tempo bleibt: die Kick steht nur noch auf
jedem zweiten Viertel, Snare und Hats entsprechend – Bass, Melodie und alles Tonale laufen in ihrem Raster weiter. Das Stück
sackt in sich zusammen, ohne langsamer zu werden, und reißt danach umso heftiger auf. Über das **Tempo** geht das ausdrücklich
nicht: auf der Bühne kommt der Takt von der TR-8S, da lässt sich die Geschwindigkeit nicht für einen Teil halbieren. Deshalb
ein eigenes Muster – es kommt aus dem Haupt-Vorrat (A2, B1 oder B2), damit die freien Plätze D3 und D4 zum Kopieren frei
bleiben und D2 der Überraschung gehört.

In **Tekk und Psytrance** bleibt dabei die **Snare stehen, wo sie war**: dort verbietet das Genre die Snare auf der Drei
(in Tekk gehört der Clap auf Zwei und Vier, in Psytrance auf die Off-Beats), und eine Halbzeit mit halbierter Snare klingt
auf der Stelle nach einem anderen Stil. Kick, Hats und Percussion gehen trotzdem auf halbe Zeit – der Teppich wird weit,
die Snare treibt weiter. In allen anderen Stilen geht die ganze Trommelgruppe mit.

**3. Das Loch.** Der Breakdown trug nie eine Kick; hier fallen zusätzlich **Hats und Percussion** weg. Übrig bleiben Fläche,
Stab und FX – das Loch, auf das ein Dark-Psy-Satz zuläuft, und aus dem der Gipfel kommt.

Dazu drei neue Liedformen in den härteren Familien (die ruhigen Stile bekommen sie nicht – in einem Ambient-Techno-Stück
hätte ein Einbruch auf halbe Zeit nichts, in das er einbrechen könnte; Synthwave und Darkwave zählen hier nicht als ruhig,
dort gehört beides zum Genre):

| Form | was passiert |
|---|---|
| **Einbruch** | Nach dem ersten Drop fallen die Trommeln auf halbe Zeit, dann Aufbau und doppelter Drop |
| **Das Loch** | Nach dem Drop fällt alles weg – kein Kick, keine Hats, nur Fläche und FX – und dann der Gipfel |
| **Schleppe** | Zweimal Halbzeit: der Track schleppt sich hin, bevor er wirklich losgeht |

Beides steht in der Wurfkarte unter „Besonderes".

**Wichtig dabei:** Ob ein Wurf eine Halbzeit und ein Loch hat, entscheidet der **Wurf**, nicht die Liedform – gewürfelt wird es,
bevor die Form feststeht. Das muss so sein, weil in dieser Maschine die dreizehn Muster das Material sind und die Form sie nur
anordnet: wechselst du die Form oder würfelst die Kette ab einer Stelle neu, dürfen sich deine Muster nicht unter der Hand
verändern. Die Form wird danach so gewählt, dass sie zu dem passt, was dieser Wurf mitbringt – eine Form mit Halbzeit kommt
nur, wenn es auch einen Halbzeit-Platz gibt, und dann bevorzugt, damit das Besondere nicht ungehört bleibt. „Kette ab hier
neu" kann beides weiter benutzen, ohne ein Muster anzufassen.

Gemessen über 18 Stile × 40 Würfe: rund 4 % der Würfe bekommen eine Halbzeit, rund 2 % ein Loch – selten genug, dass es
überrascht.

## Neu in Version 1.69 – der Bass-Bogen hält sich an die Handschrift der ruhigen Stile

Der CI-Lauf von 1.67 war rot: vier Genre-Prüfungen fielen, alle am Bass, alle in den ruhigen Stilen und den Wellen.

* *Downtempo: der Bass klingt länger und wärmer* – die Stufen „trocken" und „knapp" nahmen den Basstönen ihre Länge (gemessen
  2,5 statt der verlangten 3,0 Schritte im Mittel).
* *Synthwave: groove ≥ 95 %* und *keine Zufallstreffer zwischen den Bass-Tönen* (Synthwave und Darkwave) – die Stufen
  „rollend", „treibend" und „Triolen" setzten Töne zwischen die Bass-Töne. Genau davon leben diese Stile nicht: dort sitzt der
  Bass auf dem Raster, und dazwischen liegt nichts.

Behoben an der Wurzel, nicht an der Prüfung: jede Stil-Familie hat jetzt Stufen, die sie **nicht** bekommt
(`bassbogen.STUFEN_TABU`). Eine verbotene Stufe fällt nicht weg, sondern wird durch die nächstmildere ersetzt – der Bogen
behält damit seine Gestalt, nur eben in der Sprache des Stils. Dazu gilt in der ruhigen Familie: wo ein Basston schon vor dem
Bogen stand, behält er mindestens seine alte Länge – aber nie so lang, dass er in die nächste tragende Kick klingt. Diese
Regel bleibt die härtere.

Nachgeprüft über alle 18 Stile × 3 Saaten: ohne die Bass-Spur ist der Track in 54 von 54 Würfen Wert für Wert derselbe wie in
1.68. Die Bass-Spur selbst ändert sich in 15 Würfen – und zwar ausschließlich in Ambient-Techno, Downtempo, Dub-Techno,
Synthwave und Darkwave, also genau dort, wo die Prüfungen fielen. In Dark Psy, Psycore, Hi-Tech, Tekk und Techno bleibt der
Bass-Bogen, wie er in 1.67 gebaut wurde.

## Neu in Version 1.97 – ein Stil-Name, der nicht stimmt, fällt jetzt auf

Ein Fehler, der nur beim Messen auffiel, aber dort viel Schaden anrichtete: Wer dem Würfel einen Stil-Namen gab, den er nicht
kannte, bekam still einen **Tekk**-Wurf. Die Hörproben-Werkzeuge schreiben ihre Dateien klein und mit Bindestrich
(„dark-psy.mp3") – gibt man genau diese Namen wieder herein, kamen drei Dateien mit drei Namen, aber demselben Tekk-Wurf
heraus. Gemerkt habe ich es erst, als bei einem Stapel Hörproben alle sechs Stile dieselbe Liedform zeigten, Dub inklusive,
das diese Form gar nicht kennt.

- `generator.stil_finden` löst jetzt „dark-psy", „ambient_techno", „HI-TECH" und „dub techno" richtig auf.
- Die drei Hörproben-Werkzeuge brechen bei einem wirklich unbekannten Namen mit Fehlermeldung ab, statt leise etwas anderes
  zu würfeln.

Am Gerät ändert sich nichts – dort kommen die Namen aus der eigenen Liste.

Dazu zwei kleinere Berichtigungen:

- **Eine Tonleiter, die es nicht gibt, bricht keinen Wurf mehr ab.** Vorher gab es mitten im Würfeln einen Fehler; jetzt würfelt
  das Stück seine Leiter selbst, und „moll“ findet auch „Moll“.

## Neu in Version 1.107 – die Kette friert nicht mehr ein

Anlass: „wenn man während einem Übergang Tasten drückt oder die Stimmung ändert, friert die Kette danach ein“.

**Ist die Kette an, läuft sie.** Früher blieb das Lied in einer Variation hängen, wenn du mitten im Übergang eine Variation angetippt hattest,
nach „Übergang → nächstes“, nach Rückgängig, nach dem Umsortieren der Kette und nach dem Einschalten der Kette. Jetzt geht es immer von
dem weiter, was gerade klingt: Die gewählte Variation spielt zu Ende, dann kommt der nächste Abschnitt.

Anhalten kannst du die Kette weiterhin mit Absicht: „Kette hält“ (ZS3 + PLAY) oder „✎ Halten“. „Kette an“ gilt jetzt sofort, nicht erst
beim nächsten Start.

## Neu in Version 1.105 – längere Lieder, Melodien mit Verlauf

Anlass: „noch längere und ausgefeiltere Ketten und Melodien entwickeln“.

**Längere Lieder.** Ein Wurf dauert jetzt meist vier bis sechs Minuten statt zwei bis vier. Hinter dem ersten Drop kommen weitere Runden
dazu, jede mit eigenem Weg (Breakdown, Umweg im Groove, direkter Anlauf …) und eigenem Drop. Der letzte Drop bleibt der Höhepunkt. Es gilt
weiter: nie dieselbe Variation zweimal hintereinander, jeder Aufbau genau einmal, nie zwei Aufbauten nacheinander. Eine Lied-Kette darf
jetzt 32 Abschnitte haben, auch von Hand gebaut. Einstellung im Menü: **Liedlänge** kurz (wie bisher) · lang · episch (rund sechs bis neun
Minuten). Dub behält seine eigene Form, und Formen ganz ohne Drop bleiben so lang wie bisher.

**Melodie-Verlauf.** Bisher gehörte zu jeder Variation ein Melodiebogen, der sich wörtlich wiederholte. Jetzt erzählt die Melodie durch das
ganze Lied:

| Bogen | was passiert |
|---|---|
| **Vorstellung** | der Hook, wie er ist – am Anfang des ersten und des letzten Drops |
| **Schmuck** | derselbe Hook mit kleinen Wechselnoten in seinen Lücken |
| **Sequenz** | der Kopf des Hooks steigt Takt für Takt |
| **Spiegel** | was stieg, fällt – die Antwort bleibt |
| **Weite** | der Anfang des Hooks halb so schnell |
| **Kontrast** | ein Gegengedanke aus seinem Rhythmus, danach der Hook |
| **Reprise** | der Hook kehrt zurück und steigt über sich hinaus |
| **Krönung** | der höchste Bogen, ganz am Ende |

Im Drop kommt nach jeder Verarbeitung der Hook zurück, damit man ihn behält. Zweite Stimme und zweite Melodie haben zu jedem Bogen ihre
eigene Linie. Was wo spielt, zeigt die Wurfkarte unter „Melodie-Verlauf“. Ausschalten: Menü, „Klingt wie ein fertiges Lied“. Er gilt mit
Lied-Kette und Melodie-Bögen. Baust du live eine Variation ein, behalten alle anderen Abschnitte ihre Melodie.

Gespeicherte Projekte klingen wie vorher.

**Dazu in 1.106:** Überraschungen (Halbtempo, Rückwärts, Melodie allein …) kommen in langen Liedern so oft vor wie in kurzen. Und im Tekk
hüpft die Kick auch in den zusätzlichen Runden. „Kommt nie wieder“ bei einem Klang hält das Bild nicht mehr an.

## Neu in Version 1.104 – aus einem Guss, Probehören, Mehr davon

Ziel: Ein Wurf soll wie ein komponierter und fertig produzierter Track wirken – und jeder anders.

**Aus einem Guss.** Der Kopf des Hooks ist jetzt das Motiv des ganzen Tracks. Die Begleitfigur entsteht daraus, ein Teil der größeren
Fills spricht es auf den Trommeln, und manchmal antwortet der Bass am Ende einer Phrase damit.

**Signatur-Moment.** Jeder Track hat einen eigenen Augenblick direkt vor dem Drop, und er kehrt vor jedem Drop wieder: ein Ruf (der Kopf
des Hooks allein), ein Unisono-Schlag, ein Trommel-Ruf, Stottern, Band-Stopp, Rückwärts-Sog, ein Loch mit letztem Ruf oder eine
Hochpass-Fahrt ohne Kick.

**B-Teil.** Der letzte Drop bekommt andere Akkorde, bei langen Drops ab der Hälfte. Hook, Bass und Extra-Spuren gehen mit. Den B-Teil gibt
es nur, wenn er zu Melodie und Bass passt: in rund zwei von drei Tracks. Dub behält seine eigene Form.

**Probehören.** Während ein Track läuft, entstehen im Hintergrund acht neue. Bewertet werden Dramaturgie, Hook, Thema, Neuheit
gegenüber den letzten Würfen und deine Bewertungen. In die besten drei hört die Maschine hinein: Geht der Drop auf, stimmen Bässe und
Höhen? „Würfeln“ und das Radio nehmen den besten. Wer vorher würfelt, bekommt den bis dahin besten oder einen ganz normalen Wurf.

- Es rechnet ein eigener Prozess mit der niedrigsten Priorität, frühestens acht Sekunden nach einem Wurf.
- Er wartet bei hoher Last und ruht im Auftritts-Modus. Gibt es währenddessen einen Aussetzer, bleibt er bis zum Neustart aus.
- Mit festgehaltenen Spuren wird gewürfelt wie bisher.

**Mehr davon.** Gefällt ein Track, holt „★ Mehr davon“ in der Wurfkarte einen verwandten: gleicher Groove mit neuer Melodie, gleiche
Melodie mit neuem Groove oder gleiche Klänge mit neuen Noten. Tempo, Tonart und Charakter bleiben. Kürzer geht es mit ZS3 + Regler 1
drücken: einmal = gut, nochmal = Mehr davon. Lead-Art und Liedform des Tracks kommen danach öfter.

Alles steht in der Wurfkarte unter „Aus einem Guss“. Ausschalten lässt es sich einzeln im Menü unter „Klingt wie ein fertiges Lied“
(Motiv-Fills, Signatur-Moment, B-Teil, Probehören). Gespeicherte Projekte klingen wie vorher.

## Neu in Version 1.103 – die zweite Melodie ist jetzt ein Thema

Anlass: „Manchmal ist die zweite Melodie etwas wahllos wirkend gewesen“. Gemessen stimmte das: Sie entschied in jedem Takt neu, wie
dicht sie spielt, und nur 30–43 % ihrer Töne kehrten nach vier Takten wieder. Jetzt gibt es je Track **ein** Thema über vier Takte.

- **Es passt zum Hook,** denn es entsteht aus ihm oder für ihn, auf einem von fünf Wegen: der Hook halb so schnell, der Hook
  gespiegelt, eine Antwort auf den Hook, eine Gegenmelodie in seinen Lücken oder ein eigenes Thema. Den Weg zeigt die Wurfkarte.
- **Der beste von 60 Entwürfen** gewinnt: keine Reibung mit Hook und Bass, schrittweise geführt, drei bis sechs verschiedene
  Töne, Halt auf den schweren Zeiten, ein klarer Schluss. Unter den guten entscheidet der Würfel, darum bleibt es vielfältig.
- **Es kehrt wörtlich wieder** (rund 99 % der Töne) und ist in allen Drops dasselbe. Große Sprünge sind selten (6 statt 15 %).
- **Der letzte Breakdown stellt es allein vor.** Kommt es im letzten Drop zurück, kennt man es schon.
- Dark Psy, Psycore und Tekk: weniger Töne und ein engerer Tonraum als in den Beat-Stilen, damit es trägt statt zu drängeln.

Die acht Spuren, alle anderen Extra-Spuren und die Effekte bleiben je Saat gleich. Gespeicherte Projekte behalten ihre alte zweite Melodie.

## Neu in Version 1.102 – Effekte werden mitgewürfelt

Anlass: „die Effektslider automatisieren, sodass die auch mitgerollt werden … starker Hall, in anderen ein Stottern“. Dieselbe
Variation klingt jetzt nicht mehr jedes Mal gleich: An passenden Stellen bekommt eine Spur oder eine kleine Gruppe einen Effekt.

| Effekt | typisch auf |
|---|---|
| **starker Hall · Echo** | Melodie, Snare, Akkorde, Percussion – meist am Ende einer Vier-Takt-Phrase |
| **Stottern · Rückwärts** | Melodie, Drums, Hats – ein halber bis ganzer Takt, wiederholt oder umgedreht |
| **Hochpass-Fahrt · Filter zu und auf** | Drums, Bass, Melodie mit Akkorden oder alles außer der Kick |
| **Gate** | Akkorde und Flächen, im Takt zerhackt |
| **Lo-Fi** | Drums und Percussion |

Jeder Stil hat seine Auswahl (Dub viel Echo, Hi-Tech und Glitch-Hop viel Stottern, die Ruhigen Hall), und jedes Lied nimmt sich daraus
zwei, drei Lieblingseffekte. Es läuft immer nur einer. Die Kick bleibt frei, der Bass bekommt nie Hall oder Echo, und im Aufbau
und in den letzten Takten vor einem Übergang ist Ruhe.

**Häufigkeit:** aus · selten (3–4 je Lied) · **normal** (6–7) · oft (11–12). Einstellen in der **Wurfkarte** (Tipp auf den Namen oben)
unter „Mitgewürfelte Effekte“; dort steht auch, was in welchem Teil geplant ist. Oder im **MENU** bei „Klingt wie ein fertiges Lied“.
Es gilt sofort, ohne neu zu würfeln. Effekte spielen nur, wenn die Lied-Kette läuft. Ältere Projekte haben keine.

Die Noten sind dieselben wie in 1.101. Lautheit und Spitzen bleiben gleich (gemessen in allen 18 Stilen). Technik: `effekte.py` und
`engine.c` (tm_fx), Prüfung in `tests/effekte_test.py`.

## Neu in Version 1.101 – Extra-Spuren: vier weitere Instrumente je Track

Anlass: „noch mehr Instrumente gleichzeitig, potenziell zwei Melodien … dass es noch mehr wie fertige Songs klingt“. Jeder Track
bekommt vier zusätzliche Spuren mit eigenem Instrument und einen Plan, wann welche spielt:

| Spur | was sie tut |
|---|---|
| **Zweite Melodie** | ein eigenes Thema. Spielt der Hook dicht, singt sie lange Töne dazu; lässt er Platz, antwortet sie. Im Breakdown steht sie auch allein |
| **Begleitfigur** | eine kurze gezupfte Figur aus Akkordtönen (Kalimba, Koto, Harfe, Clavi …) |
| **Percussion** | Handtrommeln, Holz, Shaker, Kuhglocke in den Lücken der eigenen Percussion |
| **Halteton** oder **Akzent** | ein langer Ton, der mit den Akkorden wandert – oder ein einzelner Schlag an der großen Phrase (Gong, Glocke, Bläser) |

**Damit es nicht voll wird,** spielen nie alle vier. Höchstens zwei zugleich, im letzten Drop drei; in Psycore, Hi-Tech, Hardtekk und
Dub nur eine und im letzten Drop zwei. Im Aufbau schweigen alle, damit der Drop größer wirkt. Der letzte Drop hat immer andere
Gäste als der erste, und lange Teile bekommen auf halber Strecke Zuwachs. Spielt die zweite Melodie, pausiert die zweite Stimme.

**Bedienen:**

- **Wurfkarte** (Tipp auf den Namen oben) → „Extra-Spuren“. Dort steht jedes Instrument und der Plan je Liedteil, ▸ zeigt, wer
  gerade spielt. Antippen = an ⇄ aus. Nach links drehen = dieses Instrument kommt nie wieder, sofort ein anderes. Nach rechts
  drehen = nur weiterblättern.
- **MENU → Melodie:** „Extra-Spuren“ aus · wenig (höchstens eine) · wechselnd (Grundwert), dazu ihre Lautstärke (−9 … +6 dB).
- „Melodie weg“, „Drums weg“, Break, Solo und Stummschalten wirken auch auf sie: Die zweite Melodie schweigt mit der Melodie, die
  Percussion mit der Percussion. „Tekk hört zu“ nimmt zweite Melodie und Begleitfigur zurück, sobald du Handpan spielst.
- Ältere Projekte klingen wie immer. Wer die Extra-Spuren dort einschaltet, bekommt sie dazu.

**Weniger schrill und weniger knatschig:**

- **Keine Synth-Melodie steigt mehr über D6.** Die alte Grenze prüfte nur die kurzen Muster; gespielt werden aber die langen
  Bögen, und die stiegen weiter. In Psycore lagen 15 % aller gespielten Töne über C6 und 266 Töne (in 60 Würfen) über C7, jetzt sind
  es 1,5 % und keiner. Der Klang-Schwerpunkt der Melodie sinkt im Mittel von 798 auf 645 Hz. Das gilt in allen Stilen.
- **Psycore:** weniger Gleiten zwischen den Tönen und eine kürzere Filterfahrt. Zusammen ergab das ein quengelndes „Wäh“.

**Behoben:** Die **zweite Stimme** war seit 1.54 nach jedem Würfeln bei laufender Musik stumm, weil ihr Klang im Übergang nicht
geladen wurde. Zu hören war sie nur nach einem Neustart oder nach dem Laden eines Projekts. Jetzt lädt ihr Klang schon zu Beginn
des Übergangs.

**Gemessen** (18 Stile, je vier Würfe, jeder mit und ohne Extra-Spuren): Gesamtlautheit gleich (+0,01 LU), höchste Spitze
−1,3 dBTP, Rechenlast 3,2 statt 3,1 %. Der Würfel der acht Spuren ist unverändert – nur einzelne hohe Melodietöne liegen eine Oktave
tiefer. Technik: `extra.py` und `engine.c` (E.t[XW …]), Instrumente je Stil in GENRES.md, Prüfung in `tests/extra_test.py`.

## Neu in Version 1.100 – nichts kratzt mehr

(Nach 1.99 kommt 1.100, dann 1.101.) Anlass: „einer der Effekttöne hat sich kratzig angehört“. Alle rund 2.170 Klänge und die Mischung
aller 18 Stile sind auf Übersteuerung nachgemessen.

- **Gefunden bei den Klängen:** Die vier Dub-Sirenen und die acht Quetscher waren hart abgeschnitten (bis zu 148 harte Kanten je
  Sekunde, jetzt keine). Sie sind neu gerechnet: dieselben Töne und Verläufe, aber runde Kuppen. Zaps, Aliens, Kreischer und Laser
  haben keine schrägen Spiegelfrequenzen mehr, die eingebaute Sirene ist runder, der Anschlag von „E-Bass kurz 2“ ist repariert.
- **Mischung und Ausgang waren sauber:** höchste Spitze −1,4 dBTP, der Begrenzer greift nur bei einzelnen Spitzen. Das gilt auch
  mit Pads, Fill, Aufbau und Stotter gleichzeitig.
- `tests/uebersteuerung_test.py` prüft beides ab jetzt vor jeder Veröffentlichung.

Die gewürfelten Noten sind dieselben wie in 1.99.

## Neu in Version 1.99 – PIN fürs Handy, ruhigere Anzeige, ein Aufbau statt zwei

- **Fernbedienung am Handy mit PIN.** Bisher konnte jeder im selben WLAN mitsteuern, auch die Musik stoppen. Jetzt fragt die
  Seite einmal nach einer vierstelligen PIN und merkt sie sich auf diesem Handy. Sie steht am Gerät unter **MENU → Gerät →
  Fernbedienung am Handy**. Regler drehen stellt um: mit PIN · ohne PIN · aus. Nach fünf falschen Versuchen macht dieses Handy
  30 Sekunden Pause, die anderen nicht.
- **Meldungen verdecken nichts Wichtiges mehr.** Sie stehen oben zwischen Takt-Quelle und Variation. Start, Tempo, Variation und
  „KEIN TON“ bleiben sichtbar. Lange Meldungen brechen um, statt abgeschnitten zu werden.
- **Weniger „…“.** Passt eine Beschriftung nicht, wird sie erst etwas kleiner und nur im Notfall gekürzt („App führt“ statt
  „App Füh…“). Der Radio-Knopf auf der Lied-Seite liegt nicht mehr über D3 und D4.
- **Dubstep: nie zwei Aufbauten hintereinander.** 11 von 60 Würfen hatten das noch, weil Dubstep als einziger Stil den alten
  zweistufigen Aufbau behalten hatte. Alle anderen Stile würfeln Note für Note wie in 1.98.
- **Bühnen-Seite:** Sie fiel aus, wenn die Lied-Kette mit einer selbst angelegten Variation ohne Namen begann. Auch das Bewerten
  einer solchen Variation geht jetzt.

## Neu in Version 1.98 – drei Angaben, die nicht stimmten

Nichts davon ändert einen Ton. Es sind drei Stellen, an denen die App etwas anderes anzeigte, als sie gebaut hatte:

- **Die Bogenlänge auf der Wurfkarte.** Stand dort „Bögen · Steigerung (16 Takte, 4+4: gerade)“, widersprachen sich Länge und
  Schnitt: Gebaut waren acht Takte, angezeigt sechzehn. Der Bogen wird nämlich auf den kürzesten Liedteil gekürzt, in dem die
  Variation vorkommt – angezeigt wurde aber, was der Stil sich gewünscht hatte. Betraf 23 von 216 Würfen. Jetzt steht die
  gebaute Länge daneben (im Projekt „takte_haupt“), der Wunsch des Stils bleibt als Obergrenze erhalten.
- **Zwei Teile mit demselben Namen.** In den Liedformen stehen Platzhalter für die Namen des Stils. Nennt ein Stil Drop und
  Gipfel gleich – Ambient-Techno sagt zu beiden „Höhepunkt“ –, standen zwei Teile gleich in der Liste (10 von 216 Würfen).
  Jetzt bekommt der zweite eine Nummer, wie bei „Schwebe 2“.
- **Die Takte je Teil.** Gekürzt wird an mehreren Stellen (kurzer Vorlauf, Intro, „erster voller Teil nicht zu spät“). Wo das
  Mitziehen fehlte, zeigte die Teil-Liste eine andere Länge als die Kette wirklich spielt (36 von 216 Würfen, meist zwei
  Takte) – und die Regie rechnete mit der falschen Lage. Die Längen kommen jetzt am Ende aus der fertigen Kette.

## Neu in Version 1.96 – alle Schwingungsformen gleich laut

Eine Messung, die lange offen war: Wie laut ist eigentlich jede der 36 Synth-Sorten (Welle × Klangfarbe × Biss)? Nachgemessen
durch den Kern, je fünf Sekunden Melodie allein, liegen sie **3,4 dB** auseinander – und das fast ganz an der Welle:
Rechteck im Mittel −12,4 dB, Sinus −13,3, Dreieck −14,0, Säge −14,5. Die Normierung im Kern gleicht die Obertöne aus, nicht
die wirkliche Lautstärke. Ein Wurf mit Säge-Lead war damit leiser als derselbe Wurf mit Rechteck-Lead, ohne dass das jemand
so gewollt hätte.

Jetzt bekommt jede Welle ihren Ausgleich (Säge +0,9 dB, Dreieck +0,5, Sinus −0,2, Rechteck −1,1). Die Summe bleibt gleich,
der Würfel wird fair: Welche Welle kommt, entscheidet über die Farbe – nicht mehr über die Lautstärke.

## Neu in Version 1.95 – eine Steigerung zum Schluss

- **Neue Überraschung „Schluss höher".** Der letzte Drop steht einen Ganzton oder eine kleine Terz höher als der Rest –
  die Geste, mit der viele Stücke ihr Ende herausheben. Bass, Melodie und Akkorde rücken mit, die Trommeln bleiben, wo sie
  sind. Wie alle Überraschungen kommt sie selten (gemessen in 5 von 216 Würfen) und steht mit Namen auf dem Track-Blatt.
- **Die Textur-Schicht wechselt die Farbe.** Bisher hatte jeder Stil genau eine Art („karg", „weit", „fein") – in Tekk war
  sie in 16 von 20 Würfen dieselbe. Jetzt nimmt etwa jeder vierte Wurf die Nachbar-Art. Wie **viel** Textur ein Stil hat,
  bleibt unverändert: Die geborgte Art ändert die Farbe, nicht die Lautstärke.
- **„Melodie allein" nimmt dem Drop nicht mehr den Pegel.** Der eine Takt, in dem die Melodie eine Oktave höher und ganz
  allein steht, gehört jetzt zum Teil danach und spielt etwas leiser. Vorher zog er die Lautheit des Drops herunter, in den
  er eingefügt war – in einem Downtempo-Wurf lag die Strophe dadurch über ihrem Refrain.
- **Behoben:** Die Kürzer aus 1.94 (Intro-Länge, erster voller Teil) konnten einen Teil ohne Melodie unter acht Takte
  drücken. Ein stummer Teil braucht Länge, sonst wirkt er wie ein Aussetzer statt wie Absicht.
- **Behoben:** „Nur Percussion" konnte einen **leeren** Takt in die Kette legen – nämlich dann, wenn die Vorlage weder
  Trommeln noch Percussion trug. Jetzt kommt kein leerer Takt mehr in die Kette, und zwar bei keiner Überraschung.

## Neu in Version 1.94 – das Thema trägt durch das ganze Lied

Drei kleine Sachen, die zusammen dafür sorgen, dass ein Wurf mehr nach **einem Stück** klingt und weniger nach mehreren
Ideen hintereinander:

- **Die dritte Haupt-Variation trägt wieder das Thema.** Sie soll dünner spielen als die Hook – bis jetzt blieb dafür nur die
  erste Hälfte jedes Takts stehen, und in der zweiten war das Thema weg. Jetzt bleibt je Schlag der erste Ton: ebenso dünn,
  aber über den ganzen Takt. Gemessen trug dieser Platz das Thema in Synthwave vorher in 8 von 12 Würfen nicht mehr, jetzt
  nur noch in einem.
- **Die zweite Hälfte des Aufbaus springt eine Oktave hoch** statt zwei Akkord-Sprossen. Vorher wurde aus dem Grundton die
  Quinte, und man hörte das Thema im Aufbau nicht mehr. Eine Oktave ist dieselbe Note, nur höher – und genau die Geste, die
  ein Aufbau ohnehin macht.
- **Vor dem Aufbau bleibt der Atemzug.** Die nackte Variation davor läuft jetzt zwei Durchläufe statt einen und fällt nie
  ganz weg. Mit nur einem fehlte dem Track die Stelle, an der wenig los ist – in Dubstep rutschte dadurch sogar die
  Klangbalance aus dem Korridor des Genres.

- **Jeder Stil würfelt mehr Lead-Arten.** Die Lead-Art – ob die Melodie als Rolling-Arp, als Hupe, als Glockenspiel oder als
  Ruf gespielt wird – prägt den Klang eines Tracks mehr als alles andere. Bisher deckten in zwölf von achtzehn Stilen drei
  Arten über 80 % der Würfe ab: Acid kannte überhaupt nur drei, Glitch-Hop deckte 94 %, Tekk 86 %. Jetzt hat jeder Stil
  sechs oder sieben, und die Gewichte sind flacher. Dazugekommen ist nur, was zum Genre gehört – Acid bekommt den
  Rolling-Arp und die Echo-Antwort (beides gehört zur 303), Tekk und Hardtekk den Ruf, Synthwave den Oktav-Hook.
- **Hi-Techs Melodien liegen wieder richtig.** Durch den langen Aufbau aus 1.93 rutschten sie über die Lage, die der Stil
  verträgt. Jetzt hebt ein Aufbau seine zweite Hälfte nur, wenn die Linie nicht ohnehin schon oben liegt.
- **Kein Intro dauert länger als 24 Sekunden.** Die Länge stand in Takten (4 bis 32), und je nach Tempo wurden daraus bis zu
  **61 Sekunden**, bevor der Track überhaupt anfing. Jetzt zählt die Zeit, nicht die Takte.
- **Der erste volle Teil kommt in den ersten 45 % des Stücks.** Einzelne Würfe warteten bis über die Hälfte – Downtempo
  brachte ihn einmal erst nach 205 von 289 Sekunden. Ein Stück, dessen Hauptteil im letzten Drittel anfängt, wirkt wie zwei
  Stücke hintereinander.
- **Die Melodie steht richtig im Mix, egal welche Lead-Art gewürfelt wird.** Eine Echo-Antwort spielt kurz und lässt dann
  Raum – gemessen trug sie 14 dB weniger zur Mischung bei als eine Hupe. Wer seltener spielt, steht jetzt lauter. In
  Downtempo und Glitch-Hop, deren Genres eine deutlich hörbare Melodie verlangen, kommt die Echo-Antwort gar nicht vor.
- **Zitate bleiben auch mit Glocken erkennbar.** Glocken lassen dicht beieinander liegende Töne weg – bei „Für Elise" fiel
  damit fast die Hälfte der Einsätze weg. Die Töne eines Zitats bleiben jetzt stehen.

Außerdem misst das Werkzeug, das die „Lied-Qualität" prüft, den Energieverlauf jetzt **Takt für Takt** statt je Abschnitt.
Vorher bekam ein Abschnitt aus einem einzigen Eintrag nur einen Messpunkt in der Mitte – ein Aufbau, der über vier Takte in
sich steigt (seit 1.93 der Normalfall), sah damit aus, als stiege er gar nicht. Gemessen steigt die „Lied-Qualität" dadurch
von 95,4 auf 96,1 % – nicht weil die Musik anders wäre, sondern weil die Messung jetzt stimmt.

## Neu in Version 1.93 – der Aufbau ist vier Takte lang

Dieselbe Meldung wie in 1.92, nur an der Wurzel gepackt: „zweimal nacheinander den gleichen Aufbaumoment, das klingt falsch."
1.92 hat dafür gesorgt, dass der Wirbel vom ersten Takt an läuft. Geblieben war die eigentliche Ursache – das Aufbau-Muster
selbst war **zwei Takte** lang, ein Aufbau-Teil aber sechs bis zehn. Also lief dasselbe Muster vier- bis fünfmal durch.

Jetzt trägt der Aufbau **vier Takte**:

- Der Snare-Wirbel steigt über alle vier Takte durch – vom halben Raster auf jeden Schritt, der Anschlag von 46 auf 122, die
  Ratschen zum Schluss.
- Die Melodie steigt über vier Takte: Takt 1 die Figur, Takt 2 eine Sprosse höher, Takt 3 und 4 zwei darüber und dichter.
  Von allen Rollen war der Aufbau die einzige, deren Melodie nur zwei Takte lang war; Hook, Gipfel und die gehaltenen Rollen
  laufen längst über vier.
- Hi-Hats, Linie und Fläche tragen ihr Bett zweimal, die Filterfahrt läuft über die ganze Länge.
- Der Baustein direkt vor dem Aufbau läuft nur noch **einen** Durchlauf – und entfällt ganz, wenn er dichter wäre als der
  Aufbau selbst. So steigt der ganze Teil durch, statt in der Mitte abzufallen.
- Über das Muster liegt eine Rampe (0,72 → 1,15): Die erste Hälfte tritt zurück, die zweite drängt. Ohne sie wäre der Aufbau
  im Schnitt lauter gewesen als der Drop, auf den er zuläuft.
- Zwei Behelfe von früher sind damit aus: der zweistufige Aufbau (1.80) und die zwei Wirbel-Blöcke (1.92). Beide waren nur
  dazu da, den kurzen Aufbau zu strecken; an ihrer Naht brach die Energie ein.

Nachgemessen über alle 422 Aufbau-Teile der 301 Liedformen: Vorher war der Teil in **408** Fällen länger als das Muster –
meist acht oder zehn Takte bei zwei Takten Muster. Jetzt sind **325** der 422 Teile genau vier Takte lang, also ein einziger
Durchlauf. Länger sind nur noch 83, und das mit Absicht: die langen Steigerungen von Formen wie „Treppe" und „Mauer", über
die die Regie ihre Riser und Filterfahrten zieht. Mehr als vier Takte kann ein Muster nicht tragen – das ist die Grenze des
Datenmodells.

Eine Ausnahme: **Dubstep** bleibt bei zwei Takten. Dort ist der Aufbau von Haus aus fast leer – zwei Snare-Schläge, ein paar
Hi-Hats, kein Bass, keine Kick. Vier Takte davon verschieben die Klangbalance des ganzen Tracks hörbar in die Höhen, und
Dubsteps Korridor ist der engste von allen. Gemeldet hattest du den doppelten Aufbaumoment ohnehin für Tekk, Dark Psy und
Psycore – dort gilt der lange Aufbau.

Nebenbei aufgefallen und mitgenommen: Darkwaves Bass hüpfte in Oktaven. Das ist Synthwaves Handschrift, nicht Darkwaves – die
beiden teilten sich die Bass-Bogen-Formen. Darkwave bleibt jetzt tief und lang, wie es sein Genre verlangt.

## Neu in Version 1.92 – der Aufbau baut vom ersten Takt an auf

Gemeldet: „Manchmal kommen zwei Aufbauten genau nacheinander, oder dieser Aufbautakt läuft zweimal … da soll dann entweder
ein längerer oder ein kurzer passieren, aber zweimal nacheinander den gleichen Aufbaumoment, das klingt falsch." Aufgefallen
in Tekk, Dark Psy und Psycore.

Nachgemessen stimmt das genau: Ein Aufbau-Teil ist in diesen Stilen **acht Takte** lang, die Muster sind aber **zwei**. Der
Snare-Wirbel setzte erst **zwei bis vier Takte** vor dem Drop ein. Die vier bis sechs Takte davor liefen damit als blanker
Groove durch – also zwei- bis dreimal derselbe Takt, mit nichts als einer Filterfahrt darüber.

Verlängern ließ sich der vorhandene Wirbel nicht: Die Zusatz-Schicht des Kerns fasst 64 Schritte, also genau vier Takte.
Darum kommt jetzt ein **zweiter, früherer und leiserer Wirbel** davor (55 % der Lautstärke) – zusammen eine durchgehende
Steigerung über den ganzen Aufbau, und jeder Block bleibt für sich unter der Grenze. Wo ein Bündel gar keinen Wirbel hat
(„aufbau_techno", „aufbau_kurz", „aufbau_band", „aufbau_sanft"), reicht stattdessen der **Riser** über den ganzen Teil; der
ist ein Klang und hat keine Längenbegrenzung.

Ab wie vielen Takten vor dem Drop etwas anschwillt, bei acht Takten Aufbau:

    vorher    Tekk 2–7 · Dark Psy 4–7 · Psycore 4–7 · Techno 2–7
    nachher   alle harten Stile 7 von 7 Takten · die ruhigen 4–7 (dort soll es sanft bleiben)

**Was damit nicht behoben ist:** Der Grund für die Wiederholung bleibt, dass die Aufbau-Muster zwei Takte lang sind. Jetzt
hört man sie nicht mehr als Wiederholung, weil über ihnen durchgehend etwas steigt – aber die saubere Lösung wäre ein
vier Takte langes Aufbau-Muster. Das steht als Nächstes an.

## Neu in Version 1.91 – in den Drop geht es nie ohne Steigerung

Ein Aufbau muss aufbauen. Gemessen tat er das nicht immer: Zwei der Übergangs-Bündel tragen **nichts Anschwellendes** –
„aufbau_stopp“ (nur Stille und ein Becken) und „weiter_rueck“ (nur ein Rückwärts-Becken). Als Wirkung sind beide richtig, der
Beat setzt vor dem Drop aus. Aber ohne etwas, das über die Takte davor anschwillt, hört man im Aufbau nur dasselbe Muster noch
einmal: Ein Aufbau-Teil ist 6 bis 10 Takte lang und aus 2-Takt-Mustern gebaut, der Vorlauf läuft also dreimal gleich.

Wie oft es gar nichts Steigendes gab, über 20 Übergänge je Stil:

    Hip-Hop 20 von 20 ohne · Downtempo 20 · Ambient-Techno 20 · Dub-Techno 20 · Dub 20
    Techno 14 von 20 ohne · Glitch-Hop 17 von 20 ohne
    Tekk, Hardtekk, Psy-Bounce, Psytrance, Hi-Tech: keiner ohne

Jetzt bekommt jeder Übergang in einen Drop, der von sich aus nichts Steigendes hat, ein Rauschen dazu, das über die letzten
zwei bis vier Takte anschwillt – leise genug (halbe Stärke), dass die Stille davor weiter wirkt. Alle 18 Stile: 20 von 20.

**Noch offen, und der Vollständigkeit halber hier festgehalten:** Der eigentliche Grund für den wiederholten Takt bleibt, dass
die Aufbau-Muster **zwei Takte** lang sind, der Aufbau-Teil aber sechs bis zehn. Zwei Auswege wurden gemessen und verworfen:
Den Vorlauf nur einmal laufen zu lassen nimmt dem Stück vier Takte je Aufbau – danach steigt der Aufbau in mehreren Formen
nicht mehr, und Dub-Techno verliert seine durchlaufende Viertel-Kick, weil sich das Zeitbudget verschiebt. Den Vorlauf aus
verschiedenen Mustern zu bauen lässt die Dichte in 45 % statt 26 % der Aufbauten mittendrin abfallen. Der saubere Weg wäre ein
**längeres Aufbau-Muster** (vier oder sechs Takte statt zwei); das ist ein Eingriff in den Musterbau und steht noch aus.

## Neu in Version 1.90 – eine Sicherung gegen schiefe Maßstäbe

Kein Klang, sondern ein neuer Test: `tests/liedgefuehl_test.py`. Er misst das Lied-Gefühl über 252 Würfe und prüft dreierlei –
**keine Liedform** fällt bei einem Maß unter 60 %, **kein Stil** unter 80 %, und die drei Bauformen, an denen die Maße in 1.84
und 1.85 gescheitert sind, werden ausdrücklich einzeln nachgerechnet (Formen, die sofort voll anfangen · Formen mit einem
einzigen langen Drop · Formen ganz ohne Drop).

Der Grund steht in 1.84: Fünf der sechs Maße hatten gemessen, was die Formel hergab, und jedes bestrafte dabei eine Bauform,
die völlig in Ordnung ist. Zwei Wellen Arbeit liefen deshalb in die falsche Richtung, während der eine echte Fehler daneben
unsichtbar blieb. Damit das nicht wieder passiert, klingelt es jetzt automatisch: Fällt **eine** Liedform bei **einem** Maß
systematisch durch, stimmt entweder die Form nicht – oder das Maß.

Gegengeprobe: Mit dem Maßstab von 1.83 schlägt der Test bei 18 Form-Maß-Paaren und 47 Stil-Maß-Paaren an, darunter genau die
Fälle, die damals von Hand gefunden werden mussten („Sofort voll“ beim Kontrast 40 %, beim Rahmen 56 %, der Kontrast in allen
18 Stilen zwischen 47 und 61 %). Mit dem heutigen Maßstab ist er grün, und er läuft in 40 Sekunden – er steht darum ab sofort
in der CI.

## Neu in Version 1.89 – ein Techno-Wurf bleibt ein Techno-Wurf

Das Werkzeug `werkzeug/genre_messen.py` prüft nicht nur, ob sich die Stile unterscheiden (98,8 % werden richtig erkannt), sondern
auch, ob jeder Wurf die **Pflichten seines Genres** erfüllt. Dabei fielen vierzehn Würfe von 252 durch – und zwei davon waren
echte Brüche:

- **Techno** und **Acid** verlangen die durchlaufende Viertel-Kick (`kick_vier ≥ 0,6`). Die Bauart **„Bruch"** („in manchen
  Teilen bricht die Kick aus dem Vierer aus") nahm aber gleich **drei** der dreizehn Variationen aus dem Vierer – „Haupt 2",
  „Haupt 3" und „Voll 3". Gemessen fiel `kick_vier` damit auf 0,574, und der Wurf war kein Acid und kein Techno mehr.
  In den zehn Stilen, deren Genre den geraden Vierer verlangt, bleibt „Haupt 3" jetzt gerade; der gebrochene Beat steht weiter
  in „Haupt 2" und „Voll 3". Techno und Acid haben damit **null** Verstöße.

Die übrigen zwölf Fälle sind Grenzgänger und bleiben, wie sie sind: Hi-Techs Snare sitzt in zwei Würfen zu 47 % statt 50 % auf
den Off-Beats (die Schläge liegen richtig, nur ein Schluss-Wirbel verwässert die Quote), und in Synthwave bzw. Darkwave kommt
der Achtel-Bass über alle Variationen gemittelt auf 3,9 bzw. 3,3 statt 4 Schläge je Takt, weil Intro und Break ihn mit Absicht
ausdünnen. Dort an den Bassfiguren zu drehen, würde auf dünner Beweislage mehr kaputtmachen als heilen.

## Neu in Version 1.88 – die Melodie atmet nicht mehr in jedem Wurf gleich

Seit 1.46 spannt die Engine über jeden Wurf einen **Melodie-Bogen**: Die Linie entwickelt sich über mehrere Takte, statt eine
Phrase nur zu wiederholen. Wie lang dieser Bogen ist, stand je Stil fest – ruhige Stile 16 Takte, Tekk, Techno, Acid, Hip-Hop,
Dubstep, Glitch-Hop und Psy-Bounce 8. Nur die Psy-Familie und Hi-Tech kannten beide Längen, und genau dort ließ sich messen, was
das ausmacht: Phrasenlängen-Vielfalt 53 % gegen **0 %** in den anderen vierzehn Stilen. Anders gesagt: In jedem Techno-Wurf
atmete die Melodie auf demselben Raster.

Jetzt kennt jeder Stil beide Längen, und welche ein Wurf nimmt, entscheidet sein Track-Charakter – „erzählend“ nimmt den langen
Bogen, „hypnotisch“ den kurzen. Das ist dieselbe Mechanik, die seit 1.59 in der Psy-Familie läuft, nur jetzt überall. Beide
Längen sind in all diesen Genres gewöhnlich: Techno und Tekk leben von Linien, die sich über 16 Takte entwickeln, und eine
Ambient-Fläche darf auch ein kurzes Motiv tragen.

Gemessen über zwölf Würfe je Stil: Melodie-Vielfalt **52 % → 58 %** (Hip-Hop 53 → 58, Dub 52 → 57, Tekk 54 → 59, Techno 51 → 57),
Vielfalt insgesamt **49 % → 51 %**. Die Eingängigkeit bleibt Zahl für Zahl dieselbe – der Hook kehrt genauso oft wieder, er
entwickelt sich nur über eine andere Spanne.

## Neu in Version 1.87 – kein Wurf klingt mehr wie der nächste

Das zweite Ziel neben dem fertigen Song-Gefühl: **nicht eintönig werden.** Drei Dinge waren in *jedem* Wurf eines Stils
buchstäblich derselbe Wert – gemessen null Prozent Unterschied:

- **Der Swing.** Techno immer 0,04, Acid immer 0,06, Ambient-Techno immer 0,08. Nur Dub streute schon (0,04 … 0,14), weil sein
  Mischpult ihn selbst würfelt – und das ist hörbar: Zwei Dub-Würfe haben ein eigenes Zeitgefühl, zwei Techno-Würfe lagen auf
  dem Sechzehntel exakt gleich. Jetzt streut er ±35 %, begrenzt durch das, was das Genre verlangt. „Kein Swing“ bleibt kein
  Swing: Tekk, Psy, die Wellen und Dubstep rühren wir nicht an, und wer ohnehin fast gerade spielt (Trap), wird nur gerader.
- **Das Timing in Synthwave und Darkwave.** Seit 1.64 schreibt der Track-Charakter eine Groove-Handschrift – er sitzt hinter
  oder vor dem Schlag, lässt die Gegenschläge wippen, legt jeden Schlag etwas anders. Die Wellen waren davon ausgenommen
  („Maschine bleibt Maschine“), und so lagen alle ihre Würfe auf demselben Sechzehntel: Timing-Vielfalt 0 % gegen 40–59 % in
  allen anderen zugelassenen Familien, und mit 21 % die schlechteste Groove-Vielfalt aller 18 Stile. Eine LinnDrum hat aber
  einen Shuffle-Regler. Sie bekommen jetzt die **halbe** Handschrift – 8 von 10 Würfen haben ein eigenes Zeitgefühl, und eng
  bleibt es trotzdem. Die Psy-Familie und der Core bleiben außen vor: Der rollende Sechzehntel-Bass muss aufs Raster.
- **Das Mastering.** Jeder Stil hat genau ein Profil, und damit bekam jeder Wurf desselben Stils exakt dieselben neun Werte.
  Ein Mastering-Ingenieur wechselt zwar nicht je Stück die Philosophie, aber seine Einstellungen sind nie zweimal dieselben.
  Jeder Wurf dreht jetzt fest nach seiner Saat an Tiefe, Luft, Kleber, Sättigung und Breite – in Grenzen, die das Profil nicht
  verlassen. Der Mess-Abgleich bestätigt es: Alle 18 Stile bleiben in ihren Klang-Korridoren.

Gemessen über zwölf Würfe je Stil: Klang-Vielfalt **26 % → 37 %**, Vielfalt insgesamt **47 % → 49 %**, und **Zwillinge** (zwei
Würfe, die einander zu ähnlich sind) in 13 von 18 Stilen auf **null**, nirgends über 1,5 % – vorher bis 4,5 %. Die
Eingängigkeit bleibt unverändert bei 93 %.

Was sich hier **nicht** heben lässt und auch nicht soll: In der Psy-Familie sind Kick und Bassfigur von Wurf zu Wurf fast
gleich (0–11 %) – die durchlaufende Vierteln-Kick und der rollende Sechzehntel-Bass *sind* das Genre. Daran zu drehen hieße,
Psytrance zu etwas anderem zu machen.
## Neu in Version 1.86 – der Tasten-Helfer rechnet nur, wenn du bedienst

- Tasten und Regler werden nur noch alle 4 ms abgefragt, solange du bedienst (und ½ s danach), sonst alle 10 ms. Vorher
  immer 4 ms – das kostete ~4 % eines Kerns, auch wenn niemand etwas anfasste. Ein erster Tastendruck kommt höchstens
  6 ms später an, Reglerschritte gehen nicht verloren, das Tastenlicht bleibt bei ~60 Bildern/s. (Am Zynthian kommt
  der Helfer aus der gemeinsamen Bibliothek von ZynSimple, die das ab 11.80 genauso macht; diese Fassung ist der Rückfall.)

## Neu in Version 1.85 – der „Durchlauf“ füllt sich wirklich

In den ruhigen Stilen (Ambient-Techno, Dub-Techno, Downtempo) gibt es die Liedform **„Durchlauf“**: kein Drop, kein
Breakdown – ein Stück, das sich nur langsam füllt und wieder leer läuft. So war sie gedacht; so klang sie nicht. Gemessen sägte
die Energie, statt zu steigen:

    vorher    Intro 1,5 → 7,7 → 8,7 → 3,7 → 10,5 → 5,5 → 9,6 → Outro 1,2      (sechs Sprünge ohne Richtung)
    nachher   Intro 1,4 → 3,6 → 7,0 → 7,6 → 7,7 → 10,0 → 8,6 → Outro 1,2      (ein Bogen)

Grund: Die Form war aus Bausteinen in fester Reihenfolge gebaut (Groove, Groove · nackt, voll · Groove, voll), und welche
Variation hinter „Groove“ oder „voll“ steckt, würfelt jeder Wurf anders aus. Weil die **nackte** Variation mitten im Stück
stand, fiel es in seiner Mitte in sich zusammen. Die Buchstaben umzustellen half nur in der Hälfte der Fälle, denn nicht jede
Groove-Variation ist dünner als jede volle. Jetzt wird mit der **wirklichen Dichte** sortiert (Anschläge je Takt über alle
Spuren): Intro und Outro bleiben, wo sie sind, die Mitte steigt bis zum dichtesten Augenblick und nimmt danach wieder ab.

Dub hat eine eigene Form desselben Namens, die aus Mischpult-Zuständen baut – Riddim, Version, Vokal, Drum & Bass, Riddim,
Vokal. Dort **ist** die Reihenfolge die Aussage, und sie bleibt unangetastet.

Dazu drei weitere Berichtigungen am Maßstab aus 1.84, alle vom selben Schlag: Eine Form ohne Drop wurde am „Anstieg in den
Drop“ gemessen (zwangsläufig null) und daran, ob „der lauteste Augenblick ein Drop ist“ (unmöglich) – sie wird jetzt an ihrem
eigenen Bogen gemessen. Und der Pegel eines Teils wird nach **Takten gewogen**: Am Ende eines Höhepunkts steht oft ein
einrundiger Atemzug, in dem nur die Melodie stehen bleibt (gemessen Energie 4 nach 128 Takten bei 28). Nahm man den als Pegel
des Teils, war der Sprung in den Breakdown rechnerisch winzig, obwohl man ihn deutlich hört.

Dub-Techno war damit das schwächste Genre (88,5 %) und steht jetzt bei 93,0 %; im Mittel 96,1 %.

## Neu in Version 1.84 – die Messlatte war schief

Keine Änderung am Klang, sondern am **Maßstab**. Seit 1.76 misst `werkzeug/liedgefuehl.py`, wie weit ein Wurf die Dramaturgie
eines fertig produzierten Stücks hat. Drei seiner Zahlen haben gemessen, was die Formel hergab, und nicht, was man hört:

- **Kontrast** stand bei 55 % und war das schwächste Maß. Gerechnet wurde der *mittlere* Energie-Sprung an den Teil-Grenzen
  geteilt durch die *größte* Spanne des Stücks. Bei sieben Teilen kann ein Mittelwert die Spanne gar nicht erreichen – die Zahl
  konnte nie gut werden. Schlimmer: Sie bestrafte genau die weichen Übergänge, die eine Produktion braucht. Ein Aufbau soll dort
  anfangen, wo der Breakdown aufgehört hat; gemessen war das ein „unhörbarer“ Teilwechsel. Jetzt wird je Grenze gegen die
  Absicht gemessen: in den Drop deutlich hoch, aus dem Drop in den Breakdown deutlich herunter, in einen Aufbau gerade **nicht**
  springen (dafür in sich steigen), sonst eine hörbare Änderung. Ergebnis: 95 %. Gemessen lagen 95 % aller Teil-Grenzen schon
  vorher über einem Siebtel der Spanne – der Kontrast war nie das Problem.
- **Thema** stand bei 69 % und zählte zwei Dinge zusammen, die nichts miteinander zu tun haben: fremde Melodien und **Stille**.
  Die mit Abstand häufigste stumme Stelle ist aber die „nackte“ Variation, in der ein Stück bewusst auf Beat und Bass
  zurückgeht, dazu das Outro – 44 bis 112 Takte je Stil, und beides gewollt. Außerdem fielen die beiden klassischen Arten
  durch, ein Thema zu variieren: **verdichten** (der Gipfel spielt die Linie in Sechzehnteln aus – von 60 Tönen sitzen dann nur
  15 auf Einsätzen des Hooks) und **versetzen** (liegt der Hook tief, hebt die Gipfel-Rolle ihn um eine Quinte – danach stimmt
  keine einzige Tonklasse mehr, gehört ist es dasselbe Thema). Jetzt wird gefragt, wie viel **vom Thema** man wiederhört, auf
  seinen Schlägen und in jeder Lage – und getrennt davon, wie viel der Zeit überhaupt eine Melodie trägt (neues Maß
  „Präsenz“). Ergebnis: Zusammenhalt 94 %, Präsenz 75 %.
- **Bogen** gab jedem Stück, das mit Absicht sofort voll anfängt, eine Null für den Anstieg – vor dem ersten Drop liegt ja
  nichts, aus dem er steigen könnte. Sechs Liedformen sind genau so gebaut („Sofort voll“, „Kaltstart“, „Flucht“,
  „Dauerfeuer“, „Tür ins Haus“, „Sturm“), zusammen 37 von 216 Würfen. Bei ihnen zählt jetzt der Anstieg aus dem Tal nach dem
  ersten Drop in den nächsten.

- **Gipfel und Rahmen** haben dieselben Formen zweimal bestraft: „Sofort voll“ bekam für seinen lautesten Augenblick 0,60 statt
  1,00, weil der nicht hinten liegt, und für den fehlenden Anlauf nur die halbe Rahmen-Note – obwohl der lauteste Augenblick
  sehr wohl ein Drop ist und das Outro sauber ausdünnt (1,4 gegen 29,9). Bei diesen Formen zählt jetzt statt der Lage, dass der
  **letzte** Drop den ersten erreicht, und statt des Anlaufs nur das Ende.
- Beim **Bogen** kam noch ein zweiter Fehler dazu: Formen mit einem einzigen langen Drop am Ende („Tunnel“, „Später Drop“,
  „Schleppe“, „Nebelbank“) wurden für ein fehlendes Tal *zwischen zwei Drops* bestraft – ein Drittel der Note für eine ganz
  gewöhnliche Bauform. Das Tal zählt jetzt nur, wenn es zwei Drops gibt. Und aufeinanderfolgende Drop-Einträge sind **ein**
  Drop: sonst wird der zweite Eintrag desselben Drops als „nächster Drop“ genommen und die Null bleibt stehen.

Das Lied-Gefühl steht damit bei 95,8 % statt 81,8 % – nicht, weil die Musik besser geworden wäre, sondern weil vorher Falsches
gemessen wurde. Wichtiger ist, was jetzt sichtbar wird: Die Würfe sind dramaturgisch in Ordnung, und es bleiben drei klar
benannte Stellen – **Dub-Techno** (88,5 %, das einzige Genre unter 92: Bogen 81 %, Kontrast 81 %, Gipfel 86 %), die Form
**„Tür ins Haus“ in Psycore**, deren letzter Drop ein Viertel schwächer ist als ihr erster, und die **Präsenz in Dub** (43 %),
wo das Thema auf einer anderen Spur läuft als dort, wo gemessen wird. Daran geht die Arbeit weiter.

## Neu in Version 1.83 – eine Aufnahme steht vorn, aber nicht über dem Genre

Seit 1.41 bekommen Aufnahmen als Melodie einen festen Zuschlag je Stil (in Ambient-Techno 11 dB) – damals stand die Melodie
gemessen oft zu leise, und seit 1.55 wird sie zusätzlich auf das Ziel des Stils **gehoben**, wenn der gemessene Klang sagt, dass
sie darunter liegt. Nur nach unten gab es nie eine Grenze. Aufnahmen streuen aber stark: Trägt ein Klang mehr Energie als der
Durchschnitt, landet die Melodie weit über dem Ziel.

Gemessen an Ambient-Techno Saat 27: Dort stand ein Vibraphon am Ende **6,6 dB über dem Ziel** des Stils (−14,7 statt −21,3 dB
gegen die Kick) und trug allein 9,5 dB des Präsenzbands (2–5 kHz). Der ganze Wurf lag mit praesenz −15,0 dB außerhalb seines
Korridors (−27,75 … −16,25) – und weil der Mess-Abgleich damit rot war, kam seit 1.74 **nichts mehr auf „Stabil“ und also
nichts mehr aufs Gerät**.

Jetzt gibt es einen Deckel: Eine Aufnahme darf höchstens **drei dB über dem Ziel ihres Stils** liegen. Gehoben wird weiter so
weit wie nötig – der Deckel wirkt nur nach oben. Derselbe Wurf liegt danach bei praesenz −17,1 dB und in allen Korridoren
seines Genres, die Melodie bei −14,0 dB gegen die Kick (erlaubt bis −21,0).

Der Mess-Abgleich über alle 18 Stile ist damit zum ersten Mal seit 1.73 wieder vollständig grün.

## Neu in Version 1.82 – vier neue Liedformen für Dub

Dub war der einzige Stil mit nur **elf** Liedformen – alle anderen haben 16 oder 17. Gemessen kamen von 24 Würfen nur neun
verschiedene Formen heraus, und mit 14,5 % Zwillingen (fast gleiche Würfe) stand Dub von allen Stilen am schlechtesten da.

Vier neue, in der Sprache des Genres gebaut – nicht aus der EDM-Schublade:

| Form | was sie macht |
|---|---|
| **Showcase** | wie die Showcase-Platte: erst der Gesangs-Schnitt, dann seine Version – zweimal im Wechsel |
| **Steppers** | durchlaufender Steppers-Riddim, ein langes Echo-Loch in der Mitte |
| **Dub-Out** | mittendrin fällt alles weg: sechzehn Takte nur Trommeln, Bass und Echo |
| **Rewind** | einmal kurz voll, Hall-Fahne, und zurück auf Anfang – der Rewind |

Gemessen über 24 Würfe: verschiedene Formen 9 → 14, Vielfalt im Aufbau 42,7 → 45,5 %, Vielfalt insgesamt 40,7 → 42,7 %,
Zwillinge 14,5 → 11,2 %.

## Neu in Version 1.81 – die Melodie steht nicht mehr im Mulm

Zwei Korrekturen am Platz der Melodie im Spektrum – beide aus dem Mess-Abgleich, der seit 1.74 rot war und damit nichts mehr
auf „Stabil“ (und also aufs Gerät) gelassen hat.

**1. Keine Melodie liegt tief, wenn oben Platz ist.** Die Maschine rückt eine Synth-Melodie seit 1.46 herunter, wenn sie zu
hoch liegt – aber nie herauf, wenn sie zu tief liegt. Gemessen lagen 7 von 132 Würfen mit ihrer Mitte unter Gis4, obwohl noch
eine ganze Oktave Luft nach oben war. Dort steht der Grundton der Linie im **Mulm-Band** (200–400 Hz), genau dort, wo Kick und
Bass ihre Obertöne haben. Jetzt gilt dieselbe Grenze in beide Richtungen. Schrilller wird dadurch nichts: Die Zahl der Würfe,
deren oberste Töne über C6 liegen, bleibt unverändert bei 17 – gehoben wird nur, wo oben wirklich Platz ist.

**2. Wer unten bleiben muss, tritt zurück.** Bleibt für die Oktave kein Platz, kann die Linie trotzdem im Mulm-Band stehen.
Gemessen an Psy-Bounce Saat 27: Dort trug die Melodie **allein 9,2 dB** dieses Bandes, und der ganze Wurf lag mit mulm −4,4 dB
außerhalb seines Korridors (erlaubt bis −5,5). Solche Melodien spielen jetzt drei dB leiser.

Die Regel greift eng – gemessen in 12 von 216 Würfen. Denn nicht jede tiefe Melodie mulmt:

| Wurf | Klang | mulm |
|---|---|---|
| Psy-Bounce 27 | Pulswelle, verstimmt, wenig Resonanz | −4,4 dB → fällt durch |
| Acid 21 | Säge mit viel Resonanz, Filter weit unten | −12,0 dB → völlig sauber |

Der Unterschied ist die Resonanz: Sie hebt den Filterpunkt heraus, und der liegt über dem Grundton. Eine verstimmte Pulswelle
trägt ihre Energie dagegen im Grundton – also genau im Band. Nur dort greift die Regel. Psy-Bounce Saat 27 liegt danach bei
mulm −5,8 dB und ist in **allen** Korridoren seines Genres; der Abstand der Melodie zur Kick (−6,1 dB) bleibt weit über der
Grenze des Stils (−12,5 dB).

## Neu in Version 1.80 – der Aufbau kommt in zwei Stufen

Bis 1.79 war **jeder** Aufbau genau zwei Takte lang: Alle 379 Aufbau-Bausteine aller 594 Liedformen standen auf zwei Takten.
Gemessen waren Aufbau-Teile zwar 8 bis 9 Takte lang – aber nur 1,9 davon waren wirklich Aufbau, die übrigen sechs trug eine
nackte Variation davor. Zwei Takte sind für das, was man vor einem Drop erwartet, zu kurz.

Jetzt kann der Aufbau **zweistufig** sein: Hinter die eine Aufbau-Variation kommt die andere – erst die dünnere Stufe, dann die
dichtere. Weil die beiden Plätze verschiedene Muster tragen (und die Melodie auf dem zweiten höher steht, siehe 1.76),
wiederholt sich dabei nichts; jeder Platz läuft weiter genau einen Durchlauf.

Wie oft, sagt die Stil-Familie: Techno 70 %, die Wellen 65 %, die ruhigen Stile 60 %, Tekk 50 %, Psy 45 %, Hip-Hop 45 %,
Psycore 40 % – Dub nie (dort baut der Riddim nicht auf). Dazu zwei Bedingungen, damit die Kurve gerade bleibt: Die zweite Stufe
kommt nur, wenn der Aufbau der letzte Baustein seines Teils ist (er führt dann unmittelbar in den Drop), und nur, wenn sie
mindestens so dicht ist wie das, was im selben Teil davor lief.

Gemessen über 12 Würfe je Stil: Aufbau-Takte je Aufbau-Teil 1,91 → **2,55**; 101 von 297 Aufbau-Teilen sind zweistufig. An den
Mustern ändert sich dabei **nichts** – nur die Lied-Kette wird etwas länger (10,90 → 11,31 Einträge).

## Neu in Version 1.79 – jeder Wurf atmet anders

Bis 1.78 hatte **jeder** Wurf dieselbe Dynamik: Die Energie der Liedteile kam allein aus der Liedform (Intro 0,25 · Groove 0,7 ·
Drop 1,0 · Breakdown 0,3), und wie weit die Regie je Teil ausschlug – Filterfahrten, Dichte der Becken, Raum – hing allein am
Stil. Gemessen lag die Dynamik-Spanne in fast jedem Wurf bei genau 0,80 (`werkzeug/vielfalt.py`, Merkmal „dynamik“). Zwei Würfe
desselben Stils unterschieden sich in Melodie, Aufbau und Besetzung – aber nie darin, **wie** sie atmen.

Jetzt entscheidet der Track-Charakter mit (neuer Regler `entw`, 0,55 … 1,45):

| Charakter | wie er atmet |
|---|---|
| Erzähler (1,32), Weite (1,17), Gewitter (1,10) | weite Fahrten: das Intro schält sich heraus, der Aufbau zieht das Filter weit auf, der Break fällt tief |
| Katakombe (0,86), Werkbank (0,75), Maschinenraum (0,67) | flach und hypnotisch: der Groove steht, die Teile unterscheiden sich eher im Material als in der Lautstärke |

Dieselbe Zahl wirkt an zwei Stellen: Sie spreizt die Energie der Liedteile um ihre Mitte (Wurfkarte und Lied-Anzeige zeigen das)
und sie skaliert im Betrieb die Regie (`regie._versatz`). Die Einstellung „Entwicklung: aus · sanft · stark“ bleibt die
Obergrenze – gedeckelt, damit „sanft“ nie weiter ausschlägt als „stark“.

Gemessen über 24 Würfe je Stil (`werkzeug/vielfalt.py`):

| | 1.78 | 1.79 |
|---|---|---|
| Vielfalt im **Klang** (Spektrum und Dynamik) | 20,9 % | **27,1 %** |
| Vielfalt insgesamt | 45,4 % | 46,7 % |
| Zwillinge (fast gleiche Würfe) | 3,0 % | **2,1 %** |
| Eingängigkeit | 93,1 % | 93,1 % |

Am deutlichsten bei Dub (Zwillinge 14 → 9 %) und Acid (7 → 5 %). Melodie, Aufbau, Besetzung und Groove bleiben Wert für Wert,
wie sie waren – hier wurde nichts umgewürfelt, nur die Dramaturgie je Wurf verschieden tief gelegt.

## Neu in Version 1.78 – das Thema trägt durch das ganze Lied

Ein fertig produziertes Stück bringt sein Thema immer wieder – man erkennt es im Groove wieder, hört es im Aufbau kommen und
im Break nachklingen. Gemessen lief das Thema bis 1.77 nur über **57 %** der gespielten Takte; jetzt sind es **69 %**
(`werkzeug/liedgefuehl.py`, Maß „thema“).

Der Grund war eine alte Verkettung: Die Melodie-Engine bespielte nur Variationen, in denen vorher schon Noten lagen. Für die
beiden **Haupt-Groove-Plätze** (1 und 4) hatte der Würfel aber meist keine gelegt – gemessen standen sie in 12 von 12 Würfen
bei Dark Psy, Techno, Dub und Darkwave ganz leer, obwohl die Rollen-Tabelle der Engine für sie ausdrücklich „Keim“ vorsieht.
Über weite Strecken lief also Bass und Schlagzeug, und das Thema kam nur in Drop, Gipfel und Aufbau vor.

Jetzt tragen diese Plätze den **Keim des Hooks**: Takt 1 und 3 des Themas, also die Hälfte – deutlich unter dem Drop. Wie dicht
er sein darf, hängt von der Stil-Familie ab:

| Familie | Anschläge je Takt |
|---|---|
| ruhige Stile (Ambient-Techno, Downtempo, Dub-Techno) | 2 – dort trägt die Fläche |
| Hip-Hop, Dubstep, Glitch-Hop | 6 – ihre Hooks sind kurz, ein kürzerer Keim gehört nicht mehr zum Motiv; dort bleibt außerdem die **erste Strophe** ganz frei (sie gehört der Stimme), nur die zweite trägt den Keim |
| alle anderen | 4 |

Dazu spielt der Keim 15 % leiser als eine volle Melodie: In einer Strophe sitzt der Lead hinten. **Dub bleibt außen vor** –
dort ist der Riddim Ton für Ton aus der Sammlung, und daran rührt niemand.

Eine Folge davon musste nachgezogen werden: In den **ruhigen Stilen antwortet der Bass jetzt nur noch in den vollen Teilen**.
Sonst hätte er in jeder Melodie-Pause der neuen Keime einen kurzen Durchgang gespielt – und Downtempo lebt davon, dass der Bass
lang und warm steht (gemessen: der Bass klang dadurch 3,30 statt 3,26 Schritte lang; die Prüfung verlangt einen halben Schritt
Abstand zum Stand ohne Sättigung). Das Arpeggio darf dort weiter antworten.

Was dabei **nicht** passiert ist: ganze Liedteile ohne Melodie gibt es weiter (GENRES.md „Teile ohne Melodie“) – das ist der
Sog von Dark Psy, und er bleibt. Hier ging es um die Muster, nicht um die Regie.

Gemessen über 12 Würfe je Stil, Anteil der gespielten Takte mit hörbarem Thema:

| | 1.77 | 1.78 |
|---|---|---|
| Techno | 55 % | 77 % |
| Downtempo | 63 % | 79 % |
| Dark Psy | 47 % | 62 % |
| Psycore | 48 % | 58 % |
| Synthwave | 43 % | 60 % |
| Hip-Hop | 69 % | 79 % |
| Dub (unberührt) | 38 % | 38 % |

Die Vielfalt bleibt, wo sie war (`werkzeug/vielfalt.py`: 45,4 %, Zwillinge 3,0 % – Wert für Wert wie vorher), und der
Mess-Abgleich je Genre ist unverändert.
## Neu in Version 1.77 – „Ruhebild zeigen“ schließt kein frisch geöffnetes Menü mehr

- „Ruhebild jetzt zeigen“ (Menüzeile oder F-Taste) merkte sich den Wunsch bis zu 6 s. Hast du in der Zeit schon wieder
  etwas gedrückt (z. B. MENU), kam das Ruhebild trotzdem noch und schloss das eben geöffnete Menü. Jetzt heißt jede neue
  Taste oder Reglerdrehung: doch nicht – das Ruhebild bleibt weg. (Gefunden vom Zufallstest.)

## Neu in Version 1.76 – der Aufbau teast den Hook

Vorher lief im Aufbau etwas, das sonst nirgends im Lied vorkam: eine halbe Zelle des Motivs, viermal versetzt – oder, auf dem
zweiten Aufbau-Platz, eine reine Tonleiter-Treppe. Gemessen war das Thema in **14 %** der Aufbau-Variationen wiederzuerkennen,
im Drop dagegen in **91 %**. Genau daran merkt man, ob ein Stück fertig produziert ist: Ein Aufbau, der das Thema andeutet,
macht Lust auf den Drop; ein Aufbau mit fremdem Material ist nur Lärm, der lauter wird.

Jetzt steht im Aufbau

* im **ersten Takt ein ganzer Takt des Hooks unverändert** – gleiche Einsätze, gleiche Tonschritte, und vor allem an
  derselben Stelle im Takt (ein Auftakt bleibt ein Auftakt),
* im **zweiten Takt derselbe Takt eine Akkord-Sprosse höher** und dichter – er steigt also durch den Akkord, statt diatonisch
  zu rutschen (aus einer Quinte wurde so früher eine Septime),
* auf dem zweiten Aufbau-Platz: erst der Hook-Takt, dann die steigende Treppe zum Drop – damit bleiben die beiden Aufbauten
  hörbar verschieden, gehören aber beide zum selben Stück.

Der Aufbau behält dabei die **Figur des Leads**: ein Oktav-Hook bleibt ein Oktav-Hook, Acid bleibt Acid. Vorher wurde er dort
auf „Motiv“ gestellt – er spielte dann zwar die Töne des Hooks, aber in einer anderen Gestalt, und wiederzuerkennen war das
nicht. Die letzten zwei Schritte bleiben frei; dort sitzt der Einschlag.

Gemessen (12 Stile × 10 Würfe, Hook-Erkennung wie in `melodie._hook_da`):

| Variation | 1.75 | 1.76 |
|---|---|---|
| Drop | 91 % | 91 % |
| Gipfel | 80 % | 80 % |
| Hauptteil | 66 % | 66 % |
| **Aufbau** | **14 %** | **59 %** |
| Breakdown | 23 % | 23 % |

Am Breakdown wurde nichts geändert: Die strenge Hook-Messung kommt dort nicht über 23 %, weil eine Ausdünnung zwangsläufig
andere Tonschritte hat. Misst man, was der Breakdown wirklich tut – spielt er die Töne des Hooks an den Stellen des Hooks? –,
sind es **75 %**. Der Breakdown trägt das Thema also längst; eine „Verbesserung“ hätte nur die Dichte erhöht und damit den
Abstand zum Drop verkleinert.

**Was sich sonst nicht geändert hat:** Stellt man das Zitat still (`melodie.AUFBAU_ZITAT = False`), sind **216 von 216**
Referenz-Würfen Wert für Wert die von 1.75 (die Noten sind dort dieselben wie in 1.74) – es gibt keine zweite Ursache. In 195 der 216 Würfe sind allein die beiden
Aufbau-Plätze anders. In den übrigen 21 wirkt die neue Linie auf die Stimmen, die sie lesen: Der Raster-Nachzug zieht ein
ganzes Sechzehntel aller Variationen aufs Bass-Raster, wenn die neue Linie auf eine Bass-Nebennote fällt, und Hats und
Percussion weichen dem neuen Nachbarn aus. Kette, Längen, Akkorde, Tonart, Tempo, Liedform, Lead-Art und Motiv sind in allen
216 Würfen unverändert.

## Neu in Version 1.75 – weniger Rechenlast fürs Bild, solange nur die Musik läuft

- Spielt die Musik und niemand bedient, zeichnet die Oberfläche 20 statt 30 Bilder pro Sekunde. Sobald du eine Taste,
  einen Regler oder das Bild berührst (und 3 s danach), sind es wieder 30. Ohne Musik und ohne Bedienung bleiben es 8.
  Die Wache am Zynthian maß rund 16 % eines Kerns allein fürs Zeichnen – die Rechenzeit gehört jetzt eher dem Ton.
- Die Tests passen wieder zum Kachel-Menü aus 1.74 und zur „Überraschung“, die manchmal eine vierzehnte Variation anlegt
  (deshalb war 1.74 nicht auf „Stabil“ gekommen – mit 1.75 kommen beide Fassungen aufs Gerät).

## Neu in Version 1.74 – das Menü in acht Kacheln

Das Menü war eine einzige Liste: sechzehn Überschriften, weit über hundert Zeilen, und zum Finden hieß es scrollen, scrollen,
scrollen. Jetzt öffnet **MENU eine Seite mit acht Kacheln** – jede mit einem Symbol, ihrem Namen und der Zahl der
Einstellungen, die darin stecken:

| Kachel | Was drin liegt |
|---|---|
| **Projekt** | Speichern, Laden, Rückgängig, Set-Liste, Lieblinge |
| **Lied** | Variationen, Melodie und Bögen, Radio, Mastering |
| **Klang** | Feinschliff, Pads und Effekt-Würfe, Klang-Regal, Mikro auf die Pads |
| **Mitspielen** | Handpan und Tastatur per MIDI, „Tekk hört zu“, Mikrofon am Eingang, USB-Mikro |
| **Takt & MIDI** | Takt-Quelle, MIDI-Wege, Probe mitschreiben |
| **Bühne** | Bühnen-Einstellungen, Bühnen-Check, Ruhebild, Anzeige |
| **Programme** | Mischpult, DJ-Pult, Barden Beats, Bard Hero |
| **Gerät** | Update, WLAN und Bluetooth, Protokoll, Neu starten, Ausschalten |

**Genau eine Ebene tief.** Eine Kachel antippen (oder mit den Pfeilen hingehen und SEL) öffnet die kurze Liste dieser
Kategorie – die längste hat ein Viertel dessen, was vorher in einer Liste stand. **BACK** führt zurück zu den Kacheln,
**BACK noch einmal** schließt das Menü. Kommst du wieder, steht die zuletzt geöffnete Kachel schon vorn.

**Der Eingang bleibt in Sichtweite.** Über den Kacheln und über jeder Kategorie steht ein schmaler Streifen: Eingang
(Handpan) an oder aus, Lautstärke und der Pegel als Balken. Antippen schaltet den Eingang – dafür musst du nirgends hin.

**Ein Punkt auf der Kachel** sagt, dass dort etwas wartet oder läuft: ein neues Update oder der Auftritts-Modus (Gerät),
das Radio (Lied), ein offener Eingang oder „Tekk hört zu“ (Mitspielen).

**Wer lieber blättert:** auf der Kachelseite noch einmal **MENU** zeigt weiterhin alles in einer einzigen Liste, genau wie
bis 1.73 – mit allen Überschriften, in derselben Reihenfolge.

## Neu in Version 1.73 – kein Hänger beim Würfeln mehr

Ein ernster Fehler aus 1.71: In den Leitern mit fünf, sechs oder zwölf Tönen (Pentatonik, **Ganzton**, Chromatisch) blieb die
Umrechnung von Stufe zu Ton in der Tiefe stehen – ab einer bestimmten Lage kam immer derselbe Ton heraus. Die zweite Stimme
sucht aber den Grundton **unter** der Melodie, indem sie Stufe für Stufe tiefer geht, bis sie unter ihr liegt. Blieb der Ton
stehen, kam diese Suche nie ans Ende: **die Maschine blieb beim Würfeln stehen**, ohne Fehlermeldung, bis man sie neu startet.

Getroffen hat es jeden Wurf in Ganzton mit tiefer Melodie – etwa jeden zwanzigsten in Techno, Hi-Tech und Acid.

Jetzt sucht die Umrechnung ihre Kandidaten um die jeweilige Lage herum statt in einem festen Bereich; damit ist jede Stufe in
jeder Lage eindeutig, und sieben Stufen sind überall genau eine Oktave. Zusätzlich hat die Suche in der zweiten Stimme ein
Sicherheitsnetz bekommen: sie endet auf jeden Fall. Geprüft wird beides in `tests/modi_test.py`.

## Neu in Version 1.72 – der Aufbau bleibt unter dem Drop

Im Aufbau fällt die Kick weg und oft auch der Bass – dafür läuft die Linie durch, meist in Sechzehnteln und eine Lage höher.
Genau dort hört das Ohr am empfindlichsten hin, und so kam es vor, dass der **Aufbau der lauteste Augenblick des Liedes war** –
lauter als der Drop, auf den er zuläuft. Der Drop fiel dann in ein Loch, statt einzuschlagen.

Neu vergleicht die Maschine zum Schluss jedes Wurfs die Linie im Aufbau mit der in den vollen Variationen. Läuft sie dort
deutlich dichter, spielt sie leiser (etwa ein Viertel zurück). Noten, Lagen und Zeiten bleiben dabei unberührt – nur die
Anschlagstärke geht zurück. Die Linie bleibt hell und drängend, aber der Drop ist wieder der lauteste Augenblick.

Gemessen am Beispiel Psytrance, Saat 21: der Aufbau lag kurzzeitig 1,5 dB **über** dem Drop, jetzt 0,7 dB darunter.

## Neu in Version 1.71 – mehr Tonleitern, und die Melodie darf auch mal ganz schweigen

**Vier neue Leitern.** Der Würfel kannte Moll, Phrygisch, Dorisch, Harmonisch Moll, Dur, Pentatonik und Hijaz. Dazu kommen:

* **Lokrisch** (0 1 3 5 6 8 10) – verminderte Quinte, kein tragender Grundton-Akkord: der Boden fehlt. Überall selten, nur in
  den harten Stilen (Hardtekk, Dark Psy, Hi-Tech, Psycore, Dubstep) und nirgends über 12 % der Würfe.
* **Doppelharmonisch** (0 1 4 5 7 8 11, byzantinisch) – **zwei** übermäßige Sekunden, das Finsterste, was noch singt.
* **Ganzton** (0 2 4 6 8 10) – sechs Töne, kein Halbton, kein Zug zum Grundton: schwebend. Der Dreiklang darüber ist der
  übermäßige (0 4 8).
* **Mixolydisch** (0 2 4 5 7 9 10) – stand schon in zwei Stil-Listen, gab es aber gar nicht; es fiel still weg.

**Phrygisch-Dominant** heißt im Bild jetzt so: die Leiter gab es schon als „Hijaz“ (derselbe Tonvorrat, derselbe
gespeicherte Name), aber niemand erkannte sie unter diesem Namen. Ebenso heißt „Harmonisch“ im Bild „Harmonisch Moll“.

**Die Tonart bleibt heilig.** Der **Grundton ändert sich nicht** – er kommt vom Wurf oder von der Handpan. Gewürfelt wird nur
der Modus darüber. **Statusleiste und Wurfkarte nennen ihn mit:** „Fis Phrygisch-Dominant“ statt nur „Fis Moll“.

**Welche Leiter ein Stil würfelt, steht jetzt als Gewichtstabelle im Repo** (`generator.LEITER_FAMILIE` je Stil-Familie,
`LEITER_STIL` je Stil; die ganze Tabelle steht in GENRES.md). Dark Psy würfelt nur noch dunkle Leitern – Phrygisch 30 %,
Phrygisch-Dominant 23 %, Harmonisch Moll 21 %, Doppelharmonisch 17 %, Lokrisch 9 %; Moll und Dorisch gibt es dort nicht mehr.
Psycore und Hi-Tech ähnlich. Die ruhigen Stile, Synthwave und Dub bleiben bei Moll und Dorisch. Die Verbote und Pflichten der
Genres gelten unverändert: Synthwave wird nie dunkel, Darkwave bleibt „Moll oder dunkler“, Dub braucht einen Moll-Dreiklang
auf dem Grundton (der Skank *ist* einer).

**Der Charakter zieht mit.** Wie „bogen_schief“ den Schnitt des Bogens zieht, zieht der neue Regler **„leiter_dunkel“** an der
Leiter: „Katakombe“, „Gewitter“ und „Scherbe“ greifen eher zu Lokrisch und Doppelharmonisch, „Schimmer“ und „Weite“ bleiben
bei Moll und Dorisch. Gemessen über 40 Saaten Dark Psy: Finsternis 0,68 (Katakombe) gegen 0,55 (Schimmer).

**Die Melodie darf ganz aussetzen.** Bei Dark Psy läuft oft über 16 bis 32 Takte überhaupt keine Melodie – nur Bass, Drums und
Atmosphäre, und genau das macht den Sog. Bisher spielte in jedem vollen Teil eine Melodie. Jetzt lässt ein ganzer Liedteil sie
weg – **stumm**, nicht leise: Pegel *und* Dichte der Melodie-Spur gehen auf 0, die zweite Stimme schweigt mit.

* nie im **Drop** und nie im **Aufbau** (dort ist die Melodie die Spannung), nie im Intro, nie im Outro
* also im **Hauptteil** und im **Breakdown**, und dort lieber im zweiten Durchlauf als gleich beim ersten Mal
* nie zwei Teile hintereinander, nie unter acht Takten, und **nie so, dass ein Wurf ganz ohne Melodie bliebe**
* wie oft, sagen Stil und Charakter (Dark Psy 60 %, Psycore 55 %, Hi-Tech 40 %, Tekk 22 %, Synthwave 12 % je möglichem Teil,
  mal dem Charakter-Regler „mel_pause“). Gemessen über 40 Saaten Dark Psy: „Katakombe“ 22 Würfe mit stummem Teil, „Fieber“ 4.

Die **Wurfkarte** hat dafür die Zeile „Teile ohne Melodie“; in der Lied-Anzeige steht „· ohne Melodie“ hinter dem Teil.

**Gemessen** (`werkzeug/vielfalt.py 48`, 18 Stile × 48 Würfe, vorher und nachher mit **demselben** Werkzeug – die Leiter ist
dort schon seit 1.58 ein Merkmal):

| | 1.69 | 1.70 |
|---|---|---|
| vielfalt (höher = verschiedener) | 44,83 % | **45,29 %** |
| zwillinge (niedriger = besser) | 4,07 % | **3,40 %** |
| melodie | 54,31 % | 54,29 % |
| eingaengig (darf nicht fallen) | 92,91 % | 92,87 % |

Die Vielfalt steigt in 17 von 18 Stilen (nur Acid gibt ein Zehntel ab), die „Zwillinge“ (Paare, die sich kaum unterscheiden)
gehen von 4,1 % auf 3,4 % zurück – am stärksten dort, wo es am meisten wehtat: Dark Psy 4,1 → 2,0 %,
Hi-Tech 4,7 → 3,7 %, Tekk 2,9 → 2,1 %. Die Eingängigkeit steht praktisch still: 92,91 → 92,88 %, also **vier Hundertstel
Prozentpunkte** weniger – ein Fünfzigstel dessen, was ein einziger anderer Wurf ausmacht, und ein Hundertstel des Abstands
zwischen dem eingängigsten und dem sperrigsten Stil (95,2 Acid … 89,7 Dub-Techno). Das Ziel war verschiedener, nicht
beliebiger – und beliebiger ist es messbar nicht geworden. Die Kennzahl „melodie“ bewegt sich kaum, und das ist richtig so:
sie misst Kontur, Intervalle und Rhythmus **in Stufen**, und die ändern sich nicht, wenn dieselbe Stufenfolge in einer anderen
Leiter klingt. Was sich ändert, steht in „klang“ (dort zählt die Leiter) und in der Vielfalt.

**Nebenbei behoben: die Melodie zieht nach dem Bass-Bogen wieder aufs Raster.** Seit 1.67 schreibt der Bass-Bogen die
Bassfigur um – **nachdem** die Melodie schon gegen die alte Figur gerichtet war. Einzelne Melodie-Noten landeten dadurch auf
einer Bass-Nebennote („Zufallstreffer zwischen den Bass-Tönen“, in einzelnen Würfen bis 13 % der Noten). Jetzt rücken diese
Noten danach aufs Achtel daneben (`melodie.raster_nachziehen`) – und zwar nie einzeln, sondern immer ein ganzes Sechzehntel
des Takts über alle Variationen zugleich, damit das Motiv seine Treue behält. Über die 108 Referenz-Würfe zusammen sind das
100 Noten, im Mittel eine je Wurf. Gemessen sinken die Zufallstreffer: Downtempo 2,4 → 0,4 %, Techno 2,5 → 1,3 %,
Hardtekk 2,1 → 0,7 %, Tekk 2,1 → 1,6 % (Grenze 2 %, `tests/melodie_test.py`).

**Was sich sonst nicht geändert hat:** Schaltet man beides ab – die Leiter von 1.70 erzwungen und den Raster-Nachzug auf
„tut nichts“ –, sind **216 von 216** Referenz-Würfen (`tests/kurz_referenz.json`) Wert für Wert die von 1.70. Es gibt also
keine dritte Ursache. Dafür zieht der Würfel an der alten Stelle weiter genau so, wie er es bis 1.70 tat
(`generator._leiter_alt_ziehen`) – das Ergebnis wird weggeworfen, die Leiter kommt aus einem eigenen Würfel.

## Neu in Version 1.70 – jede Kick hat einen Charakter

Bei Tekk und Hardtekk **ist** die Kick das Genre, und bei Dark Psy entscheidet sie über den Sog. Bis 1.69 wurden je Wurf aber
nur das Sample und die Stimmung gewürfelt – Ausklang, Zerre, Sub, Fett, Nachklang und Akzent standen je Stil **fest**. Zwei
Würfe desselben Stils hatten damit dieselbe Kick, nur mit einem anderen Sample darunter.

Jetzt bekommt jeder Wurf einen benannten Kick-Charakter, der an genau diesen Reglern dreht:

| | wie sie klingt |
|---|---|
| **Brett** | lang und breit, mit Sub darunter |
| **Nagel** | kurz und hart, viel Klick |
| **Pumpe** | weich und tief, sie pumpt mehr als sie schlägt |
| **Knüppel** | verzerrt und fett, mitten ins Gesicht |
| **Trocken** | trocken, ohne Nachklang |
| **Rund** | rund und satt, nichts sticht heraus |
| **Spitz** | spitz und schnell – macht Platz für den Bass |
| **Tief** | tief und lang, sie trägt den Raum |

Jede Stil-Familie greift zu ihren eigenen: Tekk zu Brett, Knüppel und Nagel, Psy zu Spitz und Trocken, die ruhigen Stile und
Dub zu Tief, Rund und Pumpe. Der Charakter setzt dabei keine festen Werte, sondern dreht an dem, was der Stil vorgibt – die
Handschrift bleibt, sie bekommt nur eine Ausprägung. Er steht in der Wurfkarte unter „Kick".

Zwei Dinge daran, die so sein müssen:

* Der Charakter läuft **nach dem Feinschliff**. Der setzt den Ausklang so, dass die Kick nicht länger klingt als ihr Platz im
  Takt – diese Grenze ist hart und gilt weiter. Der Ausklang wird darum nur gekürzt, nie verlängert; das „lange" Gefühl macht
  der Nachklang. (Die erste Fassung drehte vor dem Feinschliff und hob den Ausklang von 0,35 auf 0,82 – gemessen fiel Dark Psy
  dadurch auf −29,1 dB Höhen, weil die Kick den ganzen Raum zudeckte.)
* Bei Psy und Psycore wirkt er etwas zurückhaltender: dort trägt die Kick fast die ganze Tiefe, und der Korridor des Genres
  ist eng.

**Dazu eine Korrektur am gewürfelten Aufbau aus 1.68:** In den ruhigen Stilen, den Wellen und Dub wird ein voller Teil nie
mehr **länger** gewürfelt, nur kürzer. Gemessen (Ambient-Techno Saat 27): ein Höhepunkt von 32 statt 16 Takten hebt die
Präsenz um 1,3 dB und schiebt den Stil aus seinem Korridor – und ein Ambient-Techno-Stück, das 32 Takte am Stück voll
dasteht, ist keins mehr. Alle anderen Teile werden dort weiter ganz normal gewürfelt.

Nachgeprüft über alle 18 Stile × 3 Saaten: **kein einziges Muster und kein globaler Wert** ändert sich durch 1.70. Geändert
haben sich nur die Regler der Kick-Spur und – in Ambient-Techno, Downtempo, Dub-Techno, Synthwave und Darkwave – der Aufbau.
Der Mess-Abgleich je Genre ist über alle 18 Stile grün.

