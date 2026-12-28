# Tekk-Maschine für Android – Anleitung

## Keine Warnung mehr beim Installieren (ab 1.74)

Beim Installieren hat Android bisher gewarnt, die App „könnte schädliche Software enthalten“ – in grellen Farben, mit
Rückfrage. Der Grund war nicht die App selbst, sondern **eine einzige Berechtigung**: die Tekk-Maschine durfte Apps
installieren, weil sie ihr Update selbst eingespielt hat. Genau das ist für Google Play Protect aber das Merkmal einer
Schadsoftware, die weitere Apps nachlädt – und deshalb fiel die Bewertung so hart aus.

**Seit 1.74 fasst die App keine Installation mehr an.** Das Update läuft so:

1. Die App sucht wie gewohnt nach einer neuen Fassung und lädt sie im WLAN schon vorab (auch abgebrochene Downloads gehen
   weiter, wo sie aufgehört haben).
2. Statt selbst zu installieren, legt sie die Fassung als **Tekk-Maschine.apk in „Downloads“** und sagt es dir.
3. Ein Tipp auf die Datei – Android installiert sie selbst. Ältere Installationsdateien räumt die App vorher weg.

Damit bleibt beim Installieren nur noch der normale Hinweis „App aus unbekannter Quelle“ stehen, nicht mehr die Warnung
vor Schadsoftware. **Ganz automatisch geht es weiterhin mit Obtainium**: das darf installieren, ist Google bekannt und
holt sich neue Fassungen von allein.

Die App verlangt jetzt nur noch zwei Berechtigungen: Internet und „ist ein Netz da“. `tests/erlaubnis_test.py` lässt den
Bau fehlschlagen, falls je wieder eine heikle Berechtigung dazukommt.


## Gamepad und Handhelds (ab 1.73)

Die Tekk-Maschine lässt sich jetzt ganz mit Tasten spielen – gedacht fürs **Anbernic RG353V** (Android 11, 3,5 Zoll),
genauso aber mit jedem Pad an USB oder Bluetooth. Sobald ein Pad da ist, meldet sich die App kurz. Touch bleibt, wie es war.

**Der Gedanke ist derselbe wie auf dem Zynthian: antippen = was draufsteht, halten = die Ebene dieser Taste.**

Ab Werk:

| Taste | antippen | mit gehaltenem L2 |
|---|---|---|
| A | Start / Stop | Radio an/aus |
| B | zurück, Blatt schließen | – |
| X | neu würfeln | Würfel-Blatt (Stil und Art) |
| Y | rückgängig | Tempo-Blatt |
| L1 / R1 | Variation zurück / vor | Tempo −1 / +1 |
| L2 | **Ebene halten** | – |
| R2 | Stotter, solange gedrückt | Stimm-Effekt an/aus |
| Steuerkreuz ← → | Ansicht blättern | – |
| Steuerkreuz ↑ ↓ | Spur wechseln | – |
| Select | Wurfkarte | Metronom |
| Start | Menü | – |
| F | Tastenkarte zeigen, solange gedrückt | – |

**Die beiden Sticks sind die vier Drehregler** der Ansicht, in der du gerade bist: links X/Y = Regler 1 und 2,
rechts X/Y = Regler 3 und 4. Sie ändern den Wert, solange der Stick ausgelenkt ist – je weiter, desto schneller, also nichts
springt. **Stick drücken = der Regler zurück auf seinen Grundwert.** In Ruhe wandert nichts von allein (Totzone).

Solange L2 gehalten wird, steht die **Tastenkarte** im Bild und zeigt, was jede Taste gerade tut.

**Alles umbelegbar: ☰ → Gamepad.** Dort steht jede Taste mit beiden Belegungen; antippen öffnet die Liste dessen, was sie
tun kann. „Zurück auf die Werkseinstellung“ stellt die Tabelle oben wieder her. Die Sticks lassen sich getrennt abschalten,
die ganze Gamepad-Steuerung auch.

Auf kleinen Handheld-Bildschirmen (640×480) rücken Kopfzeile und Leiste enger zusammen, damit mehr von der Ansicht bleibt.


## FX nur solange gedrückt (ab 1.34)

- Der Knopf **„FX“** über den Pads schaltet nicht mehr durch: **gedrückt halten = Stimm-Effekt an, loslassen = aus.**
- Der kleine **▾** daneben öffnet die Wahl: welcher Effekt (Radio, Rückwärts, Tief, Hoch, Stotter, Einfrieren, Chor, Wortsalat),
  wie stark, und auf Wunsch **„Rastet ein – bleibt an“** (dann wirkt der Effekt dauerhaft, bis du es wieder ausschaltest).
- Der leuchtende Strich unten im FX-Knopf zeigt die Stärke.

## Noch mehr Feminismus (ab 1.33)

- Vier neue Pad-Bänke **Feminismus 4–7** (aus *Feminism in Greek Literature*, 1923) – im Bank-Menü unter „Feminismus“.

## Pads bewerten (ab 1.32)

- **Ein Pad 2 Sekunden halten** öffnet ein kleines Feld (seit 1.53): **+ Daumen hoch** (bis zu drei Pluspunkte, als goldene
  Punkte oben rechts auf dem Pad), **♥ Favorit** (Bank „♥ Favoriten“, füllt sich von selbst), **− Daumen runter** (ausblenden –
  ein anderer Klang aus derselben Kategorie rückt nach) und **zurücksetzen**. Ein kurzer Tipp spielt wie immer sofort.
- Jeder Anschlag wird unsichtbar mitgezählt. Daraus entsteht von selbst die Bank **„★ Lieblinge“** (vorn im Bank-Menü).
- Nichts wird gelöscht: **☰ → „Ausgeblendete Pads wieder zeigen“** zeigt alles Ausgeblendete, antippen holt es zurück.
- Zähler und Bewertungen gehen mit **„Bewertungen hochladen“** mit – so lässt sich ablesen, welche Samples gefallen.

## Eine Seite zum Spielen (ab 1.4)

Die Muster-Seite gibt es nicht mehr – sie steckt in **Live**. Dort liegt alles gleichzeitig unter den Fingern, ohne zu
blättern: die 16 Muster-Plätze, „Übergang“ und „Variation“, das Filterfeld, die acht Flächen und die vier Regler der
Summe; der Würfel sitzt wie immer oben. Im Querformat stehen die Muster links, Filterfeld und Flächen rechts.
Lied-Kette, Tonart, Akkordfolge, Auto-Fill und „Muster bearbeiten“ liegen zugeklappt darunter.

## Update aus der App (ab 1.2)

**☰ → Update.** Die App sucht beim Öffnen und danach alle 6 Stunden selbst nach einer neuen Version; gibt es eine,
erscheint ein grüner Punkt am ☰ und ein Hinweis. „Jetzt aktualisieren“ lädt und installiert – Android fragt einmal
„Aktualisieren?“ (und beim allerersten Mal, ob die Tekk-Maschine Updates installieren darf). Tracks und Einstellungen bleiben.

- Im WLAN lädt die App die neue Version schon im Hintergrund vor – dann heißt der Knopf **Installation fortsetzen**
  und es wird nichts mehr heruntergeladen. Das gilt auch, wenn eine Installation abgebrochen wurde.
- Bricht ein Download ab, geht er beim nächsten Mal an derselben Stelle weiter (**Download fortsetzen**).
- Jede geladene Datei wird geprüft (Größe und Prüfsumme), bevor sie installiert wird.
- **Update-Einstellungen:** von selbst suchen und vorladen an/aus, und **Aufräumen** – zeigt alte Installationsdateien
  und löscht sie. Nach einem gelungenen Update räumt die App von selbst auf.

Obtainium geht weiterhin; nötig ist es nicht mehr.

## Aufgeräumt (ab 1.1)

Jede Ansicht zeigt nur, was man beim Spielen braucht. Alles Seltenere liegt in Zeilen mit **▸** – antippen klappt sie
auf, nochmal antippen wieder zu; rechts in der Zeile steht der aktuelle Wert. Nach jedem Start ist wieder alles zu.

## Oben: immer da

| | |
|---|---|
| ▶ / ■ | Start und Stop |
| Tempo | antippen: Tempo einstellen, tippen, Swing, Metronom |
| Muster und Tonart | antippen: zur Muster-Ansicht |
| Würfel | ein kompletter neuer Track im gewählten Stil. Läuft Musik, kommt er auf die nächste Eins. Jeder Wurf zieht dazu eine Bauart (Hypnose, Riff, Frage und Antwort, Dreierfigur, Halbzeit …, manchmal zwei gemischt) – derselbe Stil, anders gebaut; sie steht in der Meldung |
| Stil / Art | daneben: Stil und Art wählen, Spuren festhalten |
| ↶ | nimmt den letzten Eingriff zurück (16 Schritte weit) – darum fragt die App nie nach |
| ☰ | Speichern, Laden, fertige Tracks, Datei sichern/laden |

## Raster

- **Tippen** setzt oder löscht einen Schritt. **Wischen** setzt (oder löscht) mehrere in einem Zug.
- **Lange drücken** öffnet den Schritt: Ton, Anschlag (ab 110 = Akzent), Länge, Chance, Versatz, Wirbel, Slide.
  Neue Schritte übernehmen die Werte des zuletzt eingestellten.
- Hochformat: oben alle acht Spuren – auch dort setzt und löscht Tippen einen Schritt (Spurname = Spur wählen) –,
  darunter 16 große Felder für die gewählte Spur. Querformat: alle Spuren direkt im Raster.
- **✎ Halten** (oben rechts im Raster): Bearbeiten wie an einem Step-Sequencer – die Variation wiederholt sich, die
  Lied-Kette wartet (siehe „Neu in 1.51“).
- **Bauen:** Spur würfeln · Figur ◀ ▶ (fertige Rhythmen und Linien) · ⇤ ⇥ drehen · Dichte · Lebendig · Takt 1 → alle.
- Takt 1–4 blättert, „Länge“ stellt das Muster auf 1 bis 4 Takte. Streifen = Schritt mit Chance unter 100 %.

## Klang

Jede Spur ist ein Sample oder ein Synth. „Klang wählen“ öffnet das Regal: oben die Fächer, antippen = hören und
nehmen. Samples werden dabei gepegelt und auf die Tonart gestimmt. **gut** = kommt beim Würfeln öfter, **raus** = kommt
nie wieder (die Spur bekommt sofort einen anderen). Darunter alle Regler der Spur.

Regler: wischen, antippen (springt dorthin) oder doppelt tippen (Grundwert).

## Mischer

Acht Fader und die Summe. Die Reihe oben stellt um, was die Fader regeln: Pegel, Pan, Filter, Delay, Hall, Pumpen,
Psy-Effekt, Zerre. M = stumm, S = solo. Unten acht Stumm-Szenen: „Szene speichern“ und eine Nummer antippen merkt sich,
was gerade stumm ist; die Nummer allein ruft sie ab (bei laufender Musik auf den nächsten Takt).

## Muster

16 Plätze (A1–D4). Antippen wechselt im Takt. Ein gewürfelter Track füllt A1–C4 (Intro, Haupt, Voll, Break und acht
Variationen), D bleibt frei für Kopien und Variationen.

- **Übergang → nächstes:** rund vier Takte Aufbau, im letzten Takt ohne Kick und Bass, dann Einschlag.
- **Lied-Kette:** Muster der Reihe nach, mit Wiederholungen. Gilt sofort, auch mitten in der Musik.
- **Tonart** und **Akkordfolge:** alle Melodien ziehen mit.
- **Auto-Fill:** alle 4 oder 8 Takte ein Wirbel.

## Live

Das große Feld ist der Filter (links Tiefpass, Mitte offen, rechts Hochpass), nach oben Resonanz, Echos, Zerre oder
Hall. Die Flächen wirken, solange der Finger drauf ist – oder rasten ein („rastet ein“). Mehrere Finger zugleich gehen.

## Bühne mit Pads, Wurfkarte, Lied als Zeitleiste (ab 1.21)

Wie am Zynthian (0.63):
- **Spielen** ist jetzt die Bühne: neben den Mustern acht **Pads** (Stimmen, Rufe vor dem Drop, Effekte – auf die nächste Achtel,
  gestimmte Pads in der Tonart) und darunter Fill, Aufbau, Stotter, Break. **Feld ⇄** schaltet auf Filterfeld und alle acht
  Flächen um, **Pads ⇄** zurück. Pegel der Pads: zugeklappt unter „Pads, Flächen, Filterfeld, Stotter“.
- **Bank durchschalten (ab 1.22):** direkt über den Pads steht die Bank mit **◂** und **▸** – zwölf Bänke: Stimmen (das Beste
  gemischt), Ansagen, Ansager, Sätze, Sätze 2, Weisheiten, Weisheiten 2, Chops, Hupen (Lufthorn, Trillerpfeife, Alarm, Sub-Drop),
  Effekte, Laser, Ork-Rufe (die alten geschrienen). Die Weisheiten spricht eine Computerstimme, alles andere sind echte Aufnahmen
  oder berechnete Klänge. Vor dem Drop sagt der Würfel jetzt „Ready?“, „Go!“ und Ähnliches, geschrien wird nur noch bei Core und Dark Psy.
- **Pads lauter und einstellbar (ab 1.23):** die Pads stehen gut doppelt so laut im Mix. Unter „Pads, Flächen, Filterfeld, Stotter“:
  **Pad-Pegel** (50 bis 280 %), **Pad-Echo** und **Pad-Hall** (wie viel von jedem Pad ins Echo und in den Hall geht, 0 bis 100 %).
- **Beide Reihen Flächen auch bei den Pads (ab 1.23):** unter den Pads stehen wieder alle acht Flächen, wie unter dem Filterfeld.
- **Zeitleiste der Kette stimmt (ab 1.23):** der Strich sprang im letzten halben Takt schon in den nächsten Abschnitt und auf der Eins
  zurück. Jetzt zeigt er immer das, was gerade wirklich klingt.
- **Pads passen zur Tonart (ab 1.24):** Lufthorn, Pfeife, Alarm und andere Effekte mit klarem Ton rücken auf Grundton oder Quinte;
  Gesprochenes wird höchstens einen Halbton verschoben (klingt wie vorher, sitzt aber nicht quer). Abschalten: „Pads folgen der
  Tonart“ unter „Pads, Flächen, Filterfeld, Stotter“.
- **Philosophie auf den Pads (ab 1.25):** neun neue Bänke mit echten Lesungen (LibriVox, gemeinfrei): Tao, Tao 2, Tao 3
  (Tao Te King, deutsch), Heraklit, Heraklit 2, Griechen, Griechen 2 (Pythagoreer, Anaxagoras, Parmenides), Nietzsche,
  Nietzsche 2 (Jenseits von Gut und Böse, englisch), ab 1.26 auch Hume. Mit ◂ ▸ über den Pads durchschalten.
- Mikro-Aufnahme und Stimm-Korrektur gibt es vorerst nur am Zynthian (die Handy-App hat noch keinen Audio-Eingang).
- **Mehr Bänke, mit Nummern (ab 1.27):** über den Pads steht „Bank 8 · Tao von 27“, in der Liste der Bänke hat jede ihre
  Nummer. Neu: Tao 4 und Tao 5 (noch mehr Tao Te King, deutsch) und Trash, Trash 2, Trash 3 – herrlich sinnlose deutsche
  Sätze, ernst vorgelesen („Wie entsorgt man fach- und umweltgerecht sein Getriebeöl?“, „Gössner ist parteilos.“).
- **Entschlacktes Bank-Menü (ab 1.31):** je Gruppe nur noch ein Feld („Tao 3/13“); antippen zeigt darunter die Nummern
  1, 2, 3 … zum Laden. Unter „Pads, Flächen, Filterfeld, Stotter“ öffnet „… ▾ wählen“ dasselbe Menü.
- **Bank-Menü und 82 Bänke (ab 1.30):** den Bank-Namen über den Pads antippen öffnet ein Menü: oben alle Überbegriffe (Tao,
  Griechen, Feminismus, Menschlich, Unsinn, Trance …), darunter deren Bänke – antippen lädt die Bank. ◂ ▸ blättern weiter
  Bank für Bank. Neu: Feminismus 1–3 und Menschlich 1–4.
- **75 Pad-Bänke (ab 1.29):** 25 neue Bänke – Carroll 1–7 und Miller 1–3 (Unsinn), Chesterton 1–5 (Paradoxe), Hypnose 1–2
  (Trance), Adler 1–3 und Warfield 1–2 (Weisheiten), Balladen 1–3 (gesungen und gesprochen). Mit ◂ ▸ über den Pads durchschalten
  oder in der Liste unter „Pads, Flächen, Filterfeld, Stotter“ direkt wählen.
- **Stimm-Effekte und viel mehr Sätze (ab 1.28):** über den Pads schaltet **„FX …“** die Stimm-Effekte durch – Radio, Rückwärts,
  Tief, Hoch, Stotter, Einfrieren, Chor, Wortsalat; sie wirken nur auf die Pads. Unter „Pads, Flächen, Filterfeld, Stotter“ alle
  Effekte zum Antippen und ihre Stärke. Dazu 23 neue Bänke (jetzt 50): Tao 6–13, Griechen 3–7, Nietzsche 3–7, Trash 4–8.
- **Echo-Wurf Stärke (ab 1.22):** unter „Delay und Hall“ – 25 % (dezent) bis 100 % (voll).
- **Wurfkarte:** Tipp oben auf den Namen (Muster · Tonart · Wurf) zeigt alles über den Wurf – Tempo, Tonart, Art, Bauart, Liedform,
  alle Klänge (Ausreißer mit ✦) – mit **Wurf passt / nein** und, wenn der Track mit einem Übergang kam, **Übergang war gut /
  nicht gut**. Das landet im Tagebuch und wird mit den Bewertungen hochgeladen.
- **Lied als Zeitleiste:** Ist die Lied-Kette an, steht das Lied oben als Zeitleiste – jeder Abschnitt so breit, wie er dauert,
  ein heller Strich zeigt, wo es steht. Antippen springt zu diesem Abschnitt.

## Lebendigkeit, Groove, Stimmen, kürzere Breaks, Akzente (ab 1.20)

Wie am Zynthian (0.62): Die Spuren atmen langsam über 16–32 Takte (Effekt-Pult → Lebendigkeit), Snare und Becken haben je Stil
einen eigenen Groove, 73 Stimmen (gesungene Töne, Rufe vor dem Drop, Vocal-Chops) kommen in manchen Würfen als „Chop“ oder
„Ruf“ vor, Breaks dauern nur noch 2–4 Takte, und an Wendepunkten der Lied-Kette kommt manchmal ein Trommelwirbel, ein
Atemholen oder ein Echo-Wurf (abschaltbar unter Muster → „Akzente in der Lied-Kette“).

## Ausreißer (ab 1.19)

Wie am Zynthian (0.61): ganz selten spielt eine Spur einen verspielten Klang, der nicht zum Stil gehört. Die Meldung nach dem
Würfeln nennt ihn („Ausreißer: Perc“), und er steht in den Bewertungen.

## Hip-Hop und nachgeschärfte Stile (ab 1.18)

Wie am Zynthian (0.60):
- Neuer Stil **Hip-Hop** in drei Spielarten – Boom Bap, Lo-Fi und Trap (die Spielart steht in der Meldung nach dem Würfeln).
- Jeder Stil nimmt nur noch Klänge, die zu ihm passen (keine weichen Rasseln im Hardtekk, kein Regen im Acid).
- Hardtekk mit Clap auf Zwei und Vier und gerader Kick, Dub mit festem Skank, Melodica und Echo-Würfen, Ambient-Techno mit
  einem weichen Instrument statt der Acid-Linie, Synthwave mit Intros wie im Genre.
- 133 neue freie Klänge: LinnDrum, CR-78, TR-505, Rhythm King, 808, Boom-Bap-Trommeln, Lo-Fi-E-Piano und -Akkorde, Melodica.

## Übergang sichtbar, Platz für die Melodie (ab 1.17)

- Solange ein Würfel-Übergang läuft, blinkt der Würfel-Knopf und füllt sich mit einer Leiste (mit Prozent).
- Wie am Zynthian (0.57–0.59): Stab, FX und Perc machen der Melodie Platz statt sie zuzudecken, und in Psytrance, Dark Psy,
  Hi-Tech, Acid und Hardtekk ist die Melodie ein kurzes, wiederkehrendes Motiv um den Grundton (eingängiger).

## Lied-Kette läuft beim Würfeln weiter, Darkwave neu (ab 1.16, Abbau-Übergang ohne Loch ab 1.17)

- Mitten im Lied gewürfelt: das neue Lied geht mit derselben Art Abschnitt weiter (voll bleibt voll, Break bleibt Break), an
  ähnlich weit hinten liegender Stelle – und läuft nach dem Übergang weiter. Vorher blieb die Kette stehen.
- ▶ nach ■ macht dort weiter, wo das Lied stand. Von vorn: Live → Lied-Kette → **⏮ von vorn**.
- Darkwave mit Motiv, kaltem Arpeggio und Intros wie im Genre; lange Töne werden an jedem Akkordwechsel neu angeschlagen
  (vorher rieben sie am Bass) – wie am Zynthian (0.55/0.56).

## Fertiger Klang, richtige Tonhöhen, längere Lieder (ab 1.15)

Wie am Zynthian (0.51–0.54): alle Klänge in der richtigen Tonart (44 lagen daneben, vor allem Glocken und Kalimba), die Lied-Kette
läuft in echten Phrasen (rund 3 Minuten, höchstens ein Aufbau und ein Break), und jeder Wurf bekommt Kick-Sub, kräftigeren Bass,
Platz in den Tiefen und einen Bus-Kompressor auf der Summe.

## Kein Kratzen bei hoch gespielten Klängen (ab 1.14)

Wie am Zynthian (0.50): spielt eine Spur einen Klang ab rund +6 Halbtönen über seiner Aufnahme, liest die Ton-Maschine aus einer
vorher sauber gefilterten Fassung. Vorher falteten sich die Höhen zurück – ein leises, metallisches Kratzen bei hoch gespielten
Saxofonen, Gitarren, Harfen. Im Abbau-Übergang halten Kick und Hat den Puls, wenn im alten Muster kaum Tonales spielt.

## Bewertungen hochladen (ab 1.13)

Jede Bewertung – Wurf „passt“ / „nein“, Klang 👍 / 👎 – wird mit Stil, Art, Bauart, Liedform, Tempo, Tonart und allen Klängen im
Tagebuch auf dem Handy notiert (wie am Zynthian). Menü → **Bewertungen hochladen**: Repository (vorbelegt) und einen GitHub-Schlüssel
eintragen, dann lädt die App das Tagebuch von selbst hoch – zehn Minuten nach der letzten Bewertung oder wenn die App in den
Hintergrund geht. Ohne Schlüssel geht nichts ins Netz. Der Schlüssel bleibt auf dem Handy; er braucht nur „Contents: Read and write“
für dieses eine Repository. Die Berichte liegen dort im Ordner `tekk-handy/`, jeder mit einer kurzen Geräte-Kennung im Namen.

**Filter-Feld (ab 1.13):** gleich neben der Mitte setzt der Filter jetzt hörbar ein (Tiefpass ab rund 5 kHz, Hochpass ab rund
200 Hz). Vorher lag die erste Hälfte des Wegs in Bereichen, die ein Handy-Lautsprecher gar nicht wiedergibt – der Filter wirkte schwach.

## Übergänge beim Würfeln (ab 1.12)

Läuft Musik und steht „weicher Übergang“ an (Würfel-Blatt → „Wechsel bei laufender Musik“), wandert die App jetzt genauso
hinüber wie die Tekk-Maschine am Zynthian – es ist dieselbe Programmdatei. Sie sucht je nach Stil, Tempo-Abstand und Melodie
einen von sechzehn Übergängen aus (Morphen, Staffel, Vorbote, Übergabe, Frage und Antwort, Ton um Ton, Kaskade, Fluss …);
die Arten mit hörbarem Schnitt (Aufbau, Bass-Tausch, Nebel …) kommen selten. Nichts wird bei voller Lautstärke getauscht,
das Tempo gleitet, Zerre, Hall und Echo des neuen Tracks gleiten mit. Welcher Übergang läuft, steht in der Meldung.
Stop bricht ihn ab – der neue Track steht dann sofort komplett da. Während des Übergangs ruht die Lied-Kette.

Im Klang-Fenster blitzen die Spur-Knöpfe auf, wenn auf der Spur gerade ein Ton spielt.

## Projekte

Der Stand wird laufend gesichert; nach dem Schließen geht es dort weiter. „Speichern“ legt einen benannten Track an
(die Namen vergibt die App). „Als Datei sichern“ schreibt eine `.json`-Datei im Format der Tekk-Maschine des Zynthian –
dort in den Ordner `tekkmaschine/projekte` gelegt, lässt sie sich laden; umgekehrt genauso mit „Datei laden“.
Gelöschtes lässt sich zurückholen.

## Neu in 1.35

- **Dubstep und Glitch-Hop** als neue Stile (mit Wobble-Bass), **Downtempo satter** – Würfel und Klang-Kern der Zynthian-Version 0.84.
- **FX über den Pads:** antippen = Effekt an/aus · halten = Effekt und Stärke wählen. Die Effekte wirken sofort, auch auf einen Satz,
  der gerade läuft; Radio klingt jetzt wirklich nach Radio.
- **Bank wählen:** einen Überbegriff antippen = gleich in seine erste Bank, weiter mit ◂ ▸ über den Pads.
- **Pads kurz und gleich laut:** die Lesungen sind kurze Teilsätze (meist 2–3 s), alle Pads stehen auf gleicher Lautheit.
- **Tao entfernt.**

## Neu in 1.36

- Würfel und Klang-Kern der Zynthian-Version 0.85: die Variationen eines Lieds kommen aus einem Motiv, die Dichte richtet sich
  nach dem Teil, Effekte nur als Einschlag auf der Eins; beim Würfeln springt der alte Track nicht mehr sofort in eine andere
  Variation, Musterwechsel greifen am Ende des Musters; kein Geschrei mehr von selbst im Track.

## Neu in 1.37

- **Neues Ladebild:** dieselbe tanzende Gans wie beim Update am Zynthian – zwischen zwei Lautsprecher-Türmen, mit Lichtkegeln und
  Tanzfläche. Der Balken bleibt nie stehen: zwischen zwei echten Schritten kriecht er langsam weiter, ein Glanz läuft durch,
  die Prozentzahl zählt mit.

## Neu in 1.42

- **Ruhebild „Teich mit Soundsystem“** – dasselbe Bild wie an der Tekk-Maschine am Zynthian: Nach einer Weile ohne Berührung
  zeigt die App eine Nacht am Teich mit einer Boxenwand (riesiger Sub mit Discokugel in der Mitte, ringsum verschieden hohe
  Stapel – bei jedem Start ein wenig anders), Lichterkette, Kerze mit Falter, Efeu und Schilf; vorn schwimmt die Ente, am Rand
  sitzt ein Frosch, Glühwürmchen schweben.
- Ohne Musik schläft das Soundsystem; mit Musik bewegt sich alles nach der echten Lautstärke der App: leise = die Membranen
  zucken nur, laut = sie pumpen im Takt, das Wasser kräuselt sich, die Lichterkette pulsiert.
- **Die erste Berührung holt nur die App zurück** und löst nichts aus – die Musik läuft ungestört weiter.
- Einstellen: Menü (☰) → „Ruhebild nach: nie · 20 s · 45 s · 1½ min · 3 min“ (Standard 45 s). Hoch und quer.

## Neu in 1.41

- **Start-Seite:** oben groß, was läuft (Name, Stil, Tonart, Tempo, Teil, was als Nächstes kommt), in der Mitte ein
  Hauptknopf „Neuen Track würfeln“, darunter vier Wege: Spielen, Stil & Tempo, Klang, Gespeichert. Leere Zustände
  sagen selbst, was zu tun ist. In der Leiste unten ganz links: „Start“.
- **Mit welcher Seite die App startet:** Menü (☰) → „App startet mit: Start · Raster · Klang · Mischer · Spielen“.

## Neu in 1.40

- Gewürfelte Tracks bringen keine Gesangs- und Sprechsamples mehr von selbst mit (Rufe, Vocal-Chops, Ansagen) –
  die spielst du nur noch von Hand über die Pads. Sonst klingt alles wie bisher (Kern 0.88).

## Neu in 1.39

- **Tempo-Ziel bis 280 BPM**, und der Wurf wird für das Ziel gerechnet: schneller = luftiger (weniger Sechzehntel, keine Wirbel,
  längere Melodietöne), langsamer = mehr Bewegung (leise Zwischen-Hats, etwas Swing). Etwa alle 12 BPM eine Stufe.
- **Ladebild läuft flüssig weiter**, auch wenn die App beim Laden gerade schwer beschäftigt ist: Gans, Balken und Text zeichnet
  ein eigener Faden.

## Neu in 1.38

- **Tempo-Ziel beim Würfeln** (Würfel-Blatt → „Tempo-Ziel“): frei (jeder Stil sein Tempo) · wie jetzt · fest, mit −5 −1 +1 +5.

## Neu in 1.43

- **Die Gans im Ruhebild** (wie an der Tekk-Maschine 0.94): Die Gans aus dem Ladebild sitzt gemütlich am rechten Ufer,
  zurückgelehnt, mit Plateau-Schuhen und der Sonnenbrille auf dem Zylinder. Sie schaut herum, blinzelt und raucht einen
  kleinen Joint (die Glut leuchtet, ab und zu ein Zug und ein paar Rauchkringel). Menü (☰) → „Gans: mit Joint · ohne“.
- **Party:** Läuft lange Musik, ohne dass du das Handy berührst, wird das Ruhebild zur Party: die Boxenwand schallert und
  wackelt, Discokugel und Lichterkette drehen auf, zwei Lichtkegel schwenken, die Gans tanzt in der Mitte, Fuchs, Hase,
  Igel, Eichhörnchen und eine Eule tanzen mit, der Frosch hüpft im Takt. Hört die Musik auf, wird es wieder ruhig.
  Menü (☰) → „Party-Ruhebild nach: nie · 2 min · 5 min · 10 min · 20 min“ (Standard 5 min, zählt nur mit Musik).
- **🦆 Ruhebild jetzt zeigen** im Menü (☰): zeigt es sofort – läuft Musik, gleich als Party.
- Wie immer: die erste Berührung holt nur die App zurück und löst nichts aus.


## Neu in 1.44

- **Melodien singen** (Kern 0.96, wie an der Tekk-Maschine): die Melodien der echten Instrumente laufen meist in Schritten,
  mit Akkordtönen auf den Schlägen und einem Rhythmus-Haken, der im zweiten Takt wiederkehrt – Frage und Antwort.
  Psycore trägt mit langen Tönen, nur der Gipfel rast. Akkordfolgen je Genre (Psy mit der kleinen Sekunde, Synthwave
  i–VI–III–VII, Downtempo dorisch i–IV).
- **Radio-Effekt gleich laut** wie ohne (Kern 0.93), tiefe Stimmen werden im Radio ausgeglichen.

## Neu in 1.45

- **Frage und Antwort** (Kern 0.98, wie an der Tekk-Maschine): wo die Melodie Luft holt, antwortet das Arpeggio oder der
  Bass mit einer kurzen Figur – nie auf einem Melodieton, höchstens einmal je Takt. Psycore bleibt luftig.
- **Downtempo satter:** eine zweite Flächen-Schicht eine Oktave höher auf der anderen Seite, die Fläche liegt bis zum
  nächsten Akkord, der Bass klingt länger und wärmer.
- **Anschlag mit Leben, ohne Swing:** leise Ghost-Notes zwischen den Hi-Hats, eine leise Snare nach dem Backbeat
  (Downtempo, Dub, Hip-Hop), leichte Akzente und ein kleiner Schub vor jedem Musterende.

## Neu in 1.46

- **Die Gans im Ruhebild sitzt näher am Teich** (wie Tekk-Maschine 1.0): gut ein Viertel größer, direkt am rechten
  Teichufer, ein Stück weiter zur Mitte, die Plateau-Schuhe knapp am Wasserrand; die Ente schwimmt vorn vorbei.
  In der Party hüpft sie zur Mitte und wird dabei passend kleiner, danach wächst sie wieder und setzt sich ans Ufer.
  Der Hut ist eine Spur wärmer violett.

## Neu in 1.47

- **G wie Gans:** Der Goldanhänger der Gans trägt jetzt ein großes G (wie Tekk-Maschine 1.01) – bei der tanzenden Gans
  statt des T, und auch die sitzende Gans im Ruhebild hat ihr G bekommen.

## Neu in 1.48 (Kern der Tekk-Maschine 1.14)

- **Variation antippen spielt sofort:** steht die Musik, startet ein Tipp auf einen Muster-Platz (Spielen-Seite) genau diese
  Variation – ohne Wartezeit. Wer lieber erst wählt: ☰ → „Wiedergabe: Variationen“ → „nur wählen“; dann zeigt der Platz
  **„▶ startet hier“** und Play beginnt dort.
- **Play beginnt genau bei der gewählten Variation** – auch mit Lied-Kette (sie läuft von dort weiter), nach Stop und nach dem
  Laden (die Start-Variation wird mit dem Track gespeichert). „⏮ von vorn“ unter Lied-Kette stellt auf den Anfang zurück.
- **Wechsel bei laufender Musik** (☰ → Wiedergabe: Variationen): sofort (an derselben Stelle im Takt) · nächster Schlag ·
  **nächster Takt** (Standard) · Ende der Phrase.
- **Variation außerhalb der Kette:** **einbauen** (Standard – sie kommt an die passende Stelle der Lied-Kette, beim Spielen direkt
  hinter die laufende) · Kette ab hier neu würfeln · einmal spielen. ↶ oben nimmt Einbauen und Neu-Würfeln zurück.
- **Mastering** wie an der Tekk-Maschine (☰ → Mastering): an/aus, Lautheit (Auftritt −12 · Zuhause −14 · Club −9 LUFS), Wärme,
  Breite, Profil (automatisch je Stil). „Einfache Stufe“ spart Akku.
- **Eingreifen während des Würfel-Übergangs bleibt:** Lautstärke, Stumm, Klang, Filter, Tempo – am Ende springt nichts zurück;
  eine mitten im Übergang gewählte Variation bleibt.
- Kern und Würfel der Tekk-Maschine 1.14: Genres mit eigener Handschrift (1.12), Mastering-Begrenzer mit True-Peak (1.11),
  volle Schritte beim Speichern (1.13).
- Bewusst nicht auf dem Handy: Mikro-Eingang mit Gain und Autotune, Aufnahmen schneiden und eigene Pad-Bänke aus Aufnahmen
  (die App hat keinen Audio-Eingang).

## Neu in 1.49 (Kern der Tekk-Maschine 1.16)

- **Würfel, Play und Stop im Ruhebild** (wie Tekk-Maschine 1.16): Play und Stop oben links, der Würfel oben rechts, in den
  Glut-Farben. Sie wirken, ohne das Ruhebild zu beenden – der Würfel dreht sich kurz, ein schneller zweiter Tipp würfelt nicht
  noch einmal; Play ist gedimmt, solange Musik läuft, Stop, solange sie steht. Auch ohne Musik zu sehen (Play startet).
  Jeder Tipp woanders und jede Taste holen wie bisher nur die App zurück.
- **Klingt wie ein fertiges Lied** (Regie der Tekk-Maschine 1.15, dieselbe Datei läuft mit): Fills an den Phrasengrenzen,
  Übergänge zwischen den Liedteilen (Riser, Einschlag, Hall-Fahne …), langsame Entwicklung innerhalb der Teile, Liedformen je
  Stil und Stimmung, zweiter Takt mit Plan, gehaltene Melodien. Einstellbar unter ☰ → „Klingt wie ein fertiges Lied“ (Fills,
  Fill-Größe, Übergänge, Entwicklung). Oben im Kopf steht beim Spielen, wo das Lied ist („Aufbau 2/4 – Drop in 8 Takten“);
  die Klang-Seite „Hülle“ hat den neuen Regler „Filter-Anstieg“.

## Neu in 1.50 (Kern der Tekk-Maschine 1.18)

- **Nie still, solange Musik läuft** (Klang-Kern der Tekk-Maschine 1.18, unverändert übernommen): Fällt die Summe länger als
  30 ms unter −36 dBFS – Dub-Lücken, Drop-outs, Übergänge –, hält eine Hall-Fahne aus dem eben Gespielten die Lücke hörbar
  (rund −33 dBFS); kommt die Musik zurück, ist sie nach gut 0,1 s weg. Bei Stop bleibt es still.
- **Pause-Fill höchstens ein Schlag** (Regie der Tekk-Maschine 1.18, dieselbe Datei läuft mit).
- Der Kern-Vergleich (WebAssembly gegen den C-Kern des Zynthian) ist für Tekk, Dark Psy, Dub, Acid und Techno mit Mastering
  grün; der Kern meldet die Lückenfahne über `tm_luecke_pegel` (neu exportiert).
- Die Aufnahme-Regel des Zynthian (Aufnahme nur nach 5 s Halten, Tekk-Maschine 1.19) betrifft die Handy-Fassung nicht: sie
  hat keine Aufnahme-Knöpfe (kein Audio-Eingang, kein Mitschnitt).

## Neu in 1.51 (Kern der Tekk-Maschine 1.27)

- **Fehler behoben: Punkte im Raster kamen nicht an.**
  - Was passierte: Nach dem Würfeln läuft bei Musik ein weicher Übergang über mehrere Takte. Er schickt die Spuren des
    neuen Tracks Takt für Takt an den Klang-Kern – aus einer eigenen Kopie. Was du in dieser Zeit im Raster gesetzt oder
    gelöscht hast, stand zwar im Bild, wurde aber vom Übergang mit den alten Schritten überschrieben. Danach spielte der
    Kern etwas anderes, als im Raster stand – der Beat ließ sich nicht selbst zusammenbauen.
  - Jetzt bekommt der Übergang jede Änderung aus dem Raster mit. Ein Test prüft nach jedem Übergang, dass der Kern genau
    das spielt, was im Raster steht.
  - Im Hochformat setzen jetzt auch die kleinen Kästchen oben einen Schritt (vorher wählten sie nur die Spur, und der
    Tipp blieb ohne Punkt). Die Spur wählst du mit ihrem Namen links.
  - Wer im Raster tippt, dem springt die Takt-Seite nicht mehr weg (vorher zählten nur manche Tipps).
- **✎ Halten – Bearbeiten wie an einem Step-Sequencer** (wie an der TR-8S; dasselbe gibt es am Zynthian ab 1.27):
  - Oben im Raster „✎ Halten“ antippen. Die Variation, die du bearbeitest, wiederholt sich. Der Takt läuft weiter.
  - Die Lied-Kette wartet. Fills, Übergänge und Entwicklung („Klingt wie ein fertiges Lied“) und Auto-Fill ruhen.
    Du hörst genau das, was im Raster steht – jede Änderung beim nächsten Durchlauf. Alles wird im Projekt gespeichert.
  - Darunter (quer: daneben) stehen die Variationen: antippen = dorthin wechseln und dort bleiben.
  - Werkzeuge: **Spur leeren** · **⧉ Kopieren** (Ziele antippen, „ganze Variation“ oder „nur diese Spur“, dann
    „Einfügen“; ✕ bricht ab) · **Seite folgt** (die Takt-Seite läuft beim Abspielen mit oder bleibt stehen).
    Rückgängig wie immer mit ↶ oben. Schritt lange drücken = Feinwerte (Anschlag, Versatz …).
  - Play im Halten beginnt bei der bearbeiteten Variation.
  - Nochmal „✎ Halten“ antippen = aus: die Lied-Kette läuft ab hier weiter. Steht die Variation nicht in der Kette,
    spielt sie zu Ende, dann kommt der nächste Eintrag.
- Neuer Test `tests/raster_test.js`: Raster tippen mit Finger und Maus, mehrere Spuren, beide Takte, mit und ohne Musik,
  hörbar (Kick weg = still), Eingriffe im Würfel-Übergang, ✎ Halten, Kopieren/Einfügen, Rückgängig, Speichern.

## Neu in 1.52 (Kern der Tekk-Maschine 1.30)

Alles, was am Zynthian seit 1.27 dazukam, ist jetzt auch in der App:

- **Melodie-Engine** (Tekk-Maschine 1.29): Gewürfelte Melodien haben jetzt einen Grund. Auf jedem Viertel liegt ein Ton des
  Akkords, dazwischen nur Durchgänge und Vorhalte, die sich auflösen; kein Halbton gegen den Bass auf einem Schlag.
  - Die Melodie-Spur ist 64 Schritte lang und läuft über vier Takte: Frage – Antwort. Ein Motiv kommt in allen Teilen wieder.
  - Lead-Arten je Stil (Rolling-Arp, Acid-Riff, Echo-Antwort, Hupen-Hook, Melodica …); die Meldung nach dem Würfeln nennt sie.
  - Neuer Wert beim Regler **Folgt** (Klang → Spur → Ton): **„Akkord in der Leiter“** – die Melodie wandert Stufe für Stufe
    mit dem Akkord. Gewürfelte Melodien stehen von selbst darauf.
  - Ein Test vergleicht bei jedem Bau den Ton des App-Kerns mit dem des Zynthian-Kerns – mit diesen neuen Melodien.
- **„Rausch & Visionen“** (Tekk-Maschine 1.28 und 1.30): Spielen → Bank-Name über den Pads antippen → Überbegriff
  **„Rausch & Visionen“**. 112 kurze englische Sätze über Drogen, Rausch, Euphorie, Bewusstsein und Visionen, echte
  LibriVox-Lesungen (gemeinfrei), auf 14 Bänken: Rausch 1–4, Visionen 1–8, Opium 1–2. Mit ◂ ▸ blätterst du durch die Bänke.
  Alle gleich laut; wie alles Gesprochene kommen sie nie von selbst in einen Wurf. Werk und Sprecher
  jedes Satzes stehen in der Lizenz-Datei der Klänge (`KLAENGE-LIZENZ.md`).
- Der Test `ui_test.js` öffnet jetzt auch den Reiter „Rausch & Visionen“, lädt die Bänke Rausch 4 und Visionen 8 und spielt dort
  ein Pad an.

## Neu in 1.53 (Kern der Tekk-Maschine 1.31)

- **Pads bewerten – Daumen hoch · Favorit · Daumen runter.** Ein kurzer Tipp spielt das Pad wie immer sofort. **Pad
  2 Sekunden halten** öffnet das Bewertungsblatt; es schließt nach der Wahl oder mit „Fertig“:
  - **+ Daumen hoch** – wird gemerkt (bis zu drei Sterne), das Pad rückt in „★ Lieblinge“ nach vorn.
  - **♥ Favorit** – das Pad kommt in die Bank **„♥ Favoriten“**. Sie füllt sich von selbst und steht ganz vorn (eigener
    Überbegriff im Bank-Menü; ab neun Favoriten gibt es „♥ Favoriten 2“). Nochmal antippen = kein Favorit mehr.
  - **− Daumen runter** – der Satz fällt aus den Bänken (ausgeblendet, nie gelöscht; ein anderer rückt nach).
    Zurückholen: ☰ → **„Ausgeblendete Pads wieder zeigen“**.
- **Track bewerten.** Tipp auf den Namen oben öffnet die Wurfkarte. Neu sind drei Zeilen: **Instrumente / Klang**,
  **Melodie**, **Struktur / Aufbau** – je „+ gut“ oder „− schlecht“, ein Tipp je Zeile (denselben Knopf nochmal = wieder
  offen). Die Karte bleibt dabei offen. Die Bewertung des ganzen Wurfs und des Übergangs steht wie bisher daneben.
- **Was gespeichert wird:** jede Bewertung mit Stil, Lead-Art, Motiv/Zitat, Liedform, Mastering-Profil und Saat – auf dem
  Gerät, übersteht Updates. Ist „Bewertungen hochladen“ eingerichtet, geht alles (auch Favoriten und Ausgeblendetes) wie
  bisher mit dem Bewertungs-Bericht ins private Repository.
- **Der Würfel lernt daraus – dezent.** Eine Lead-Art oder Liedform, die in einem Stil mehrfach schlecht bewertet wurde
  (ab zwei Minuspunkten), kommt dort deutlich seltener, gut Bewertetes etwas öfter; einmal schlecht ändert nichts.
  Abschalten: ☰ → **„Bewertungen beeinflussen den Würfel“** (Standard: an).
- **Nicht in der App:** „Tonart folgt der Handpan“ (Tekk-Maschine 1.31) – die App hat keinen MIDI-Eingang und hört
  deshalb keine Handpan. Die Tonart stellst du wie bisher von Hand ein.
- Neuer Test `bewertung_test.js` (Halten/kurzer Tipp, Favoriten-Bank, Ausblenden, Wurfkarte, Würfel-Gewichtung, Bericht,
  Neuladen, Zufall).

## Neu in 1.54 (Kern der Tekk-Maschine 1.38)

- **Kette hält.** „Nur die Kette pausieren: das Lied läuft an der gewählten Variation weiter, schaltet aber nicht von selbst
  weiter.“ Auf **Spielen** steht unter den Variationen ein breiter Knopf **„▶▶ Kette läuft“** (derselbe auch auf der
  Start-Seite). Antippen = **„⏸ Kette hält“** (gelb): die laufende Variation wiederholt sich, oben in der Leiste steht
  „Kette hält“, die Zeitleiste wird blass. Eine **andere Variation antippen** wechselt wie immer im Takt dorthin – und
  bleibt dort. **Nochmal antippen** = die Kette läuft von dieser Stelle weiter. Fills und Entwicklung spielen in der
  gehaltenen Variation weiter, Übergänge zum nächsten Teil nicht. Stop und Play bleiben bei der gehaltenen Variation;
  Würfeln löst das Halten. Ist die Lied-Kette ganz aus, heißt der Knopf „Kette: aus“ und schaltet sie ein.
- **Synth-Klänge bewerten und ausblenden.** Jeder Synth-Klang hat jetzt einen Namen aus dem, was man hört:
  **Welle · Klangfarbe · Biss**, zum Beispiel „Säge · hell · scharf“ (Klangfarbe = wie weit das Filter offen ist:
  dunkel/warm/hell · Biss = Resonanz: weich/kernig/scharf). Auf der **Klang-Seite** gibt es „gut“ und „raus“ nun auch
  auf Synth-Spuren, und in der **Wurfkarte** (Tipp auf den Namen oben) hat jede Klang-Zeile beide Knöpfe.
  **„raus“ tauscht sofort** auf die nächstgelegene Sorte (erst weniger Biss, dann dunkler, zuletzt eine andere Welle), die
  Noten bleiben, ↶ holt den alten zurück; der Würfel nimmt die verbannte Sorte nie wieder. „gut“ merkt sich Filter,
  Hüllkurve und Fett von jetzt, der Würfel nimmt die Sorte für diese Aufgabe öfter.
- **Wieder zulassen:** ☰ → **„Verbannte Klänge wieder zulassen“** (gleich unter „Ausgeblendete Pads wieder zeigen“) –
  alle verbannten Samples und Synth-Sorten, antippen holt einen zurück.
- **Ganze Sorten kommen seltener.** Sind aus einer Klang-Unterfamilie (gleicher Name ohne Nummer, z. B. „psy Alien“) drei
  oder mehr verbannt, kommen ihre übrigen Klänge nur noch ein Viertel so oft (nicht verboten; das Blatt „Verbannte
  Klänge“ nennt sie). Abschalten: ☰ → „Bewertungen beeinflussen den Würfel“.
- **Psycore und Dark Psy ruhiger:** die schrillsten Effekte (Alien, Kreisch, Kettensäge, Quetscher) kommen auf der
  Effekt-Spur halb so oft, dafür mehr Blubber, Tropfen und Zap. Anlass waren die Bewertungen vom 10./11.12.: 21-mal
  „klang raus“, fast nur auf diese Effekte.
- **Im Bewertungs-Tagebuch** steht für Synth-Spuren statt „synth“ jetzt die Kennung („synth/Acid Säge hell scharf“).
- **Kern 1.38** (vorher 1.31) – damit neu in der App: **Dub neu** (22 ausgeschriebene Riddims in vier Spielarten, Skank
  als Akkord, Echo-Würfe, Bandecho; die Datei `dub.py` ist jetzt im Bau), die **Klang-Familie „Welt“** im Regal mit
  52 neuen Klängen (Sitar, Shehnai, Didgeridoo, Rahmentrommel, Nepal-Glocken, Gong, Tanpura, Klangschale …), die
  Fehlerbehebungen aus 1.32–1.35.
- **Nicht in der App:** „Eingang (Handpan)“ aus Tekk-Maschine 1.37 – die App hat keinen Audio-Eingang.
- Neuer Test `kette_synth_test.js` (Kette hält, Synth-Kennung in JavaScript und Python gleich, gut/raus, Wurfkarte,
  wieder zulassen, Unterfamilie, Dub mit `dub.py`, Welt-Klänge im Bau).

## Neu in 1.55 (Kern der Tekk-Maschine 1.39)

- **Feinschliff – klingt fertig produziert.** Der Würfel und der Klang-Kern der Tekk-Maschine 1.39 laufen unverändert mit:
  - **Ein gemeinsamer Raum** je Stil: der Hall bekommt eine Vorverzögerung, einen Hochpass im Rückweg (kein Mulm) und weicht
    der Kick aus; auch die Hats stehen jetzt ein wenig im Raum.
  - **Breite je Rolle:** Hats, Flächen und Effekte breit, Bass, Kick und Melodie mittig – in Mono ändert sich nichts; ein
    Mono-Wächter hält die Summe mono-fest (wichtig am Handy-Lautsprecher und an Bluetooth-Boxen).
  - **Leben in den Drums:** kein Schlag von Snare, Hats und Percussion klingt wie der andere (ein paar Cent, ein Hauch Farbe und
    Pegel) – fest je Saat, derselbe Wurf klingt immer gleich.
  - **Mischung je Stil:** die Kick hat ein Maß (keine Würfe mehr, die nur aus Wumms bestehen), die Melodie steht vorn –
    vor allem in Downtempo, Ambient-Techno, Dub-Techno, Glitch-Hop, Dubstep, Synthwave und Acid.
  - **Klänge stimmen:** jeder Klang mit klarem Ton liegt auf den Cent in der Tonart (256 Klänge neu verfeinert).
- **Einstellen:** ☰ → **Mastering** → „Klang – der Feinschliff“: **Klänge stimmen** (an/aus, wirkt sofort), **Raum** und **Leben in
  den Drums** (aus · 25 · 50 · 75 · 100 %, 50 % = Grundwert); die **Breite** darüber stellt jetzt auch die Breite je Rolle.
- **Dieselbe Saat klingt anders als in 1.54** (anders gemischt – Noten und Klänge sind dieselben). Gespeicherte Tracks laden
  wie bisher; Raum, Breite und Leben wirken auch auf sie.
- **Nicht in der App:** das Vermessen eigener Aufnahmen im Hintergrund (die App hat keine eigenen Klänge).
- Rechenlast des Kerns: rund 4 % mehr (am PC gemessen) – eine Sparstufe war dafür nicht nötig; „Einfache Stufe (spart Akku)“
  gibt es weiter.

## Neu in 1.56 (Kern der Tekk-Maschine 1.43)

- **Eingängigere Melodien:** 66 neue Haken mit eigenem Rhythmus; je Wurf fünf Hook-Kandidaten, der eingängigste gewinnt (fest je
  Saat). Der Hook zieht sich durchs Lied: das Intro deutet ihn an (nicht in der Psy-Familie, im Dub und in den Wellen), der Breakdown hält seine Töne.
- **Track-Blatt** (auf den Namen tippen): neue Zeile „Hook: Lead-Art · Name · eingängig … %“. Der Wert steht auch in den
  Bewertungen, die die App meldet – deine Urteile eichen die Messung.
- **Instrumente vorn:** in den Würfel-Arten Instrumente, Orchester und Verträumt stand eine Aufnahme als Melodie oder Akkord
  bisher 5–13 dB zu leise – jetzt ist sie zu hören.
- **Dub-Techno** mit Akkord-Puls und eigenen Klängen, Ambient-Techno mit Fläche und Melodie weiter vorn, Techno etwas weniger
  basslastig, Hi-Tech seltener mit Rolling-Arp.
- **„Kurz erklärt“** (☰) nennt jetzt auch Kette hält, das Track-Blatt mit Bewertungen und den Feinschliff.
- Für den Bau: neu ist `ohrwurm.py` (Dateiliste in `werkzeug/bauen.py`, Ladeliste in `web/kern.js`).
- Dieselbe Saat klingt anders als in 1.55 (andere Melodie, anders gemischt). Gespeicherte Projekte bleiben, wie sie sind.

## Neu in 1.57 – die App geht schnell auf

- **Sofort da:** Nach dem Antippen steht gleich die Oberfläche mit dem Track vom letzten Mal – ▶ geht nach etwa einer
  Sekunde. Die Lade-Seite mit der Gans kommt nur noch beim ersten Start nach einem Update von einer älteren Fassung.
- **Der Würfel lädt dahinter:** Unter der oberen Leiste läuft kurz ein schmaler Streifen „Würfel lädt …“. Solange gehen
  ▶/■ und die fünf Seiten unten; alles andere wartet. Wer in der Zeit schon auf den Würfel tippt: der neue Track kommt,
  sobald der Würfel bereit ist (der Würfel blinkt so lange).
- **Wie schnell war es?** Menü (☰) → ganz nach unten: „Start: Bild … · Play … · Würfel …“. Diese Zeile geht auch mit, wenn
  Bewertungen hochgeladen werden – so sieht man, wie schnell die App auf dem echten Handy startet.
## Neu in 1.58 (Kern der Tekk-Maschine 1.44)

- **Melodie-Bögen:** eine zweite Spielmethode für die Melodie. **Kurz (4 Takte)** ist die Phrase wie bisher (Ton für Ton wie
  Kern 1.43), **Bögen** macht daraus eine Linie über 8 oder 16 Takte: Frage und Antwort, der Hook wird entwickelt (variiert,
  gesteigert, entspannt), ein Höhepunkt, Atempausen, der Filter der Melodie geht mit. Ruhige Stile 16 Takte, Tekk/Techno/Acid 8,
  Psy 8 oder 16, Hip-Hop/Dubstep/Glitch-Hop 8 als Ruf und Antwort; je Saat eine von 14 Formen (Welle, Aufstieg, Gipfel und
  Abstieg …). **Dieselbe Saat = derselbe Track in beiden Methoden** – nur die Melodie ist anders gestaltet.
- **Zweite Stimme** (aus · im Drop · durchgehend): eine leise Begleitstimme – Antwort, Parallele, Gegenstimme, Schatten, Bordun
  oder Umspielung, je Stil gewürfelt. Immer unter der Melodie, rund 6 dB leiser, leicht seitlich.
- **Umschalten:** auf dem **Track-Blatt** (auf den Namen oben tippen) die Knöpfe „Kurz (4 Takte) · Bögen“ und „aus · im Drop ·
  durchgehend“; dieselben unter **☰ → Melodie: Bögen und zweite Stimme**. Gilt für den laufenden Track (mit ihm gespeichert)
  und für neue Würfe. Grundwert: Bögen, zweite Stimme im Drop.
- **Direktvergleich:** Track laufen lassen, Track-Blatt öffnen, zwischen „Kurz“ und „Bögen“ hin und her tippen – gewechselt wird
  am Phrasenende (spätestens nach vier Takten), nichts reißt ab. Für einen ganzen Bogen: auf „Spielen“ „Kette hält“ antippen,
  16 Takte hören, umschalten. „Zurück“ holt den Stand davor.
- **Wenn es zu voll wird** (du spielst selbst dazu): Track-Blatt → zweite Stimme „aus“ und „Kurz“ – zwei Tipps.
- Ältere gespeicherte Tracks spielen „Kurz“ ohne zweite Stimme; Umschalten rüstet beides nach.
- Für den Bau: neu sind `bogen.py` und `zweit.py` (in `PY_DATEIEN`, `werkzeug/bauen.py`); die Hülle
  reicht `tm_set_lang`/`tm_zweit` durch (`kern/huelle.c`, `werkzeug/kern_bauen.sh`), `web/ton.js` kennt die Befehle „lang“ und
  „zweit“. Der Kern-Vergleich prüft zwei Tracks mit Bogen und zweiter Stimme (WebAssembly gegen C), `tests/bogen_test.js` die Bedienung.

## Neu in 1.59 (Kern der Tekk-Maschine 1.46) – verbannte Synth-Sorten kommen wirklich nicht wieder, wärmere Synths

Gemeldet: „Die ganzen Synth-Töne, so was wie die Säge, klingen alle immer sehr schrill. Ich habe die jetzt alle schon
rausgeworfen und trotzdem erscheinen sie noch.“

**Der Fehler.** In den Bewertungen stand es schwarz auf weiß: alle 27 Sorten der Aufgabe „Acid“ (so heißt die Melodie-Spur in
Dark Psy, Psycore, Psytrance, Hi-Tech) waren verbannt – und der nächste Wurf trug wieder eine davon. Waren für eine Aufgabe
alle Sorten verbannt, nahm der Würfel still die gewürfelte. Dazu fuhren Filterfahrt, Regie und zweite Stimme eine erlaubte
Sorte hörbar in eine verbannte, und knapp unter einer Schwelle („warm“ mit 51 % Filter) klang es wie das verbannte „hell“.

**Jetzt:**
- Der Bann gilt am **fertigen Track** – in jeder Synth-Stimme, auch in Filterfahrten, in dem, was die Regie fährt, und in der
  zweiten Stimme. Nachgestellt mit deiner Liste: vorher trug **jeder** Wurf mit Synth-Melodie eine verbannte Sorte (Dark Psy 108
  von 108), jetzt keiner.
- Sind für eine Aufgabe alle Sorten verbannt, spielt die Melodie **eine Aufnahme statt des Synths** (ein echtes Instrument).
  Nur im Genre Acid bleibt die Linie – als dunkelste, weichste Fassung. Das **Track-Blatt** sagt es in einer Zeile.
- Wer mehrere schrille Sorten verbannt (drei „… hell …“ einer Welle oder drei „… scharf“), bekommt die ganze Richtung nicht
  mehr – auch nicht unter knapp anderem Namen. Der Bass ist davon ausgenommen.
- **Deine Bann-Liste bleibt nach dem Update gültig** und gilt sofort: auch der Track, der beim Öffnen der App dasteht, spielt
  keine verbannte Sorte mehr. „raus“ am laufenden Track prüft den ganzen Track; ↶ holt den Klang zurück.

**Wärmere Synths.** Gemessen saß das Schrille im Filter (eine Resonanz-Spitze bis +28 dB, die bei jedem Anschlag durch
2–6 kHz fuhr, dahinter die Zerre) und in der Lage (Töne bis D7). Der Kern deckelt die Spitze, dämpft die Höhen der
Synth-Stimmen sanft und spielt hohe Lagen leiser; der Würfel stellt die Filter tiefer, nimmt weniger Resonanz und Zerre und
in Dark Psy und Psycore oft die neue weiche Welle **Dreieck**. Der Anteil 2–5 kHz der Synth-Melodie liegt 3–5 dB tiefer, der
über 5 kHz 6–9 dB. Die Noten jedes Wurfs sind dieselben wie vorher.

**Synth-Helligkeit:** ☰ → **Mastering** → unter „Klang – der Feinschliff“ die Zeile **Synth-Helligkeit**: *dunkel · 20 % ·
40 % (Grundwert) · 60 % · 80 % · hell*. Ein Tipp stellt alle Synth-Stimmen dunkler oder heller – sofort, auch während die
Musik läuft. Wer den alten Klang vermisst, tippt 60–80 %.

## Neu in 1.60 (Kern der Tekk-Maschine 1.47)

Nachtrag zu 1.59: Eine Synth-Melodie rückt nur noch dann eine Oktave tiefer, wenn sie danach eine Melodie bleibt (Mitte nicht
unter Gis4, klar über dem Bass) – in 1.59 lag sie in einzelnen Würfen zu tief und wurde dort mulmig. Dafür schließt der
Klang-Kern das Filter jeder Synth-Stimme über C6 wieder ein Stück: ganz oben klingt nichts mehr grell. Bann-Liste,
„Aufnahme statt Synth“ und die Einstellung **Synth-Helligkeit** (☰ → Mastering) wie in 1.59.

## Neu in 1.61 (Kern der Tekk-Maschine 1.50) – Ruhebild: ruhig = Stille, Party = Musik · Sternschnuppen

- **Entweder – oder:** Steht die Musik, zeigt das Ruhebild die ruhige Szene (die Gans sitzt am Teich), **läuft Musik,
  kommt gleich die Party** (die Gans tanzt mit den Waldtieren) – nicht mehr erst nach Minuten. Startet oder stoppt die Musik,
  während das Ruhebild zu sehen ist, wechselt die Szene weich hinüber. So sieht man auf einen Blick, ob Musik läuft.
- **Würfeln im Ruhebild** beendet die Party nicht: kurze Lücken (bis 2,5 s) werden überbrückt; nur Stop macht es gleich ruhig.
- **Sternschnuppen:** hin und wieder zieht eine über den Himmel und verglüht vor den Boxen (in der Party öfter).
- **☰ → „Party im Ruhebild“: sobald Musik läuft · nie** (Standard: sobald Musik läuft). „Party-Ruhebild nach“ entfällt.
- Wie in der Tekk-Maschine am Zynthian (1.50).


## Neu in 1.63 (Kern der Tekk-Maschine 1.56) – die zweite Stimme bekommt einen eigenen Klang

- **Eigener Klang:** Die zweite Stimme (☰ oder Track-Blatt: *aus · im Drop · durchgehend*) borgt sich nicht mehr den Klang
  der Melodie, sondern spielt ein **eigenes Instrument**. Welches, entscheiden musikalische Paarungsregeln je Stil und Art:
  *Antwort* antwortet mit einem gegensätzlichen Instrument (Gezupftes auf Gestrichenes und umgekehrt), *Gegenstimme* hält
  lang gegen eine kurze Melodie (Streicher, Bläser, Fläche), *Bordun* brummt aus der Welt-Familie (Didgeridoo, Tanpura,
  tiefe Streicher), *Schatten* nimmt ein dunkles Instrument eine Oktave tiefer, *Umspielung* etwas Perkussiv-Tonales
  (Kalimba, Vibraphon, Harfe, Glocken), *Parallele* ein verwandtes. Nie zwei gleiche Lagen mit gleicher Hüllkurve, nie
  schrill, nie Gesang oder Sprache.
- **Auf dem Track-Blatt steht ihr Klang mit Namen** und ist dort zu bewerten: antippen = *gut* ⇄ *offen*, nach links =
  *raus* – dann wechselt die zweite Stimme sofort zur nächsten passenden Paarung. Verbannte Klänge und der Synth-Bann
  gelten auch für sie.
- **Pegel:** Die zweite Stimme liegt 4–8 dB unter der Melodie, gerechnet aus der gemessenen Lautheit *beider* Klänge statt
  aus festen Werten. Panorama und Filter wie bisher.
- Im Bewertungs-Bericht steht der eigene Klang mit (neunter Eintrag bei „Klänge“, dazu die Zeile „zweit“); ältere Berichte
  bleiben lesbar.
- Dazu aus dem Kern: **Intro nie lauter als der Drop** (die Lautheits-Regelung hielt den Aufbau vor dem ersten Drop für
  einen Verlust und drehte auf – behoben, die *Intro-Andeutung* des Hooks ist in der Psy-Familie wieder an),
  **eigene Mess-Korridore je Würfel-Art** (Instrumente, Orchester, Verträumt, Dunkel, Minimal, Wild klingen nach ihrer Art
  und werden nicht mehr an Synth-Klassisch gemessen) und **Dub-Techno mit mehr Präsenz** im gefilterten Akkord.

## Neu in 1.64 (Kern der Tekk-Maschine 1.57)

Nachtrag zu 1.63: **Dub-Techno** klingt oben offener. Die Sättigung des Dub-Akkords richtet sich jetzt nach dem gewürfelten
Akkord selbst – ist er dunkel, bekommt er mehr Obertöne und ein etwas offeneres Filter; ein heller Akkord bleibt, wie er war.
Dazu stehen die **Hats 0,8 dB weiter vorn**. Dunkel, tief und weit bleibt der Stil. (Gemessen am Zynthian: Würfe außerhalb der
Zielkorridore 2 → 1 von 12.)

## Neu in Fassung 1.68 (Kern 1.62) – Vielfalt: zwei Würfe desselben Stils klingen verschieden

Der Würfel ist derselbe wie am Zynthian (Kern 1.59/1.60) – was dort neu ist, ist auch hier neu. Das Wichtigste:

- **Track-Charakter**: Jeder Wurf bekommt eine Persönlichkeit – **Sog · Katakombe · Maschinenraum · Gewitter · Fieber ·
  Erzähler · Schimmer · Weite · Karussell · Predigt · Werkbank · Glut · Flirren · Scherbe**. Sie steuert Melodie-Dichte,
  Besetzung, Liedform, Tempo innerhalb der Spanne des Stils, Bogenlänge, Fill-Häufigkeit, Filterlage, Sättigung und
  Effekt-Anteil. Der Name steht in der **Wurfkarte** (oben auf den Track-Namen tippen), mit einem Satz dazu.
- **Überraschungen**: Etwa jeder sechste Wurf bekommt ein seltenes, gut gebautes Ereignis – ein Takt Loch vor dem Drop, die
  Kick setzt zwei Takte aus, ein Halbtempo-Teil, ein Taktart-Wechsel, eine Mediante im zweiten Drop, die Melodie einmal eine
  Oktave höher und ganz allein, zwei Takte rückwärts, ein Stotter-Fill, zwei Takte nur Percussion. Es steht in der Wurfkarte
  und liegt auf der Variation **D2** – man kann es also auch von Hand antippen. Einstellbar unter **☰ → „Vielfalt und
  Überraschungen“**: *aus · selten (jeder sechste Wurf) · öfter (jeder dritte)*, ab Werk „selten“.
- **Gedächtnis der letzten Würfe**: Der Würfel meidet, was zuletzt kam (Charakter, Liedform, Lead-Art, Hook, zweite Stimme) –
  die letzten zwölf Würfe je Stil. Zwei Würfel-Drücke hintereinander geben dadurch deutlich verschiedene Tracks. Zurücksetzen
  unter ☰ → „Gedächtnis der letzten Würfe leeren“.
- **Mehr Material**: 340 statt 130 Motive (je Familie ein Dutzend neuer Rhythmus-Gestalten), zehn bis sechzehn Liedformen je
  Stil statt vier (mit ganz verschiedenen Stellen für den ersten Drop), mehr Lead-Arten je Stil, und der Haken beginnt nicht
  mehr immer auf der Eins und auf dem Grundton.

Gemessen über 18 Stile (`werkzeug/vielfalt.py` am Zynthian): Vielfalt 38,5 → 43,3 %, „Zwillinge“ (zwei Würfe, die einander
sehr ähneln) 28 → 7 %, Eingängigkeit unverändert (92,7 → 92,9 %).

**Nachtrag in 1.67:** `tests/start_test.js` hat sich in ein Rennen gesetzt. Der Stand für den schnellen Start gilt nur, wenn
seine Nummer noch zu `tekk.aktuell.nr` passt; ein selbsttätiges Sichern (es läuft ja Musik) dreht die Nummer weiter, während
der Schnell-Stand erst nach seiner Wartezeit nachzieht. Trifft der Test genau dieses Fenster, startet die App beim nächsten Mal
auf dem Weg „gemerkter Stand, andere Fassung“ und wartet auf den Würfel – richtig so, aber der Test wartete dann 30 Sekunden
auf einen Ton, der erst nach dem Würfel kommen kann. Er wartet jetzt, bis beide Nummern wieder gleich sind, und sagt bei einem
Hänger, woran es lag (Weg, Marken, Stand, Audio-Zustand) statt nur „Timeout“.

**Nachtrag in 1.68:** Der Titel der neuen Menü-Klappe war zu lang. Die Titel stehen in einer Zeile, die nicht umbricht
(`.klapp-kopf span { flex: none }`) – ein langer Titel macht das ganze Blatt breiter, und `tests/bann_test.js` prüft „das
Blatt ragt nicht seitlich hinaus“. Sie heißt jetzt **„Vielfalt und Überraschungen“**.

**Nachtrag in 1.69 (Kern 1.63):** Zwei Dinge.

1. Der Würfel ist jetzt Kern 1.63: die Liedform „Durchlauf“ (das durchlaufende Stück ohne Drop) hatte Ketten-Einträge ohne
   eine einzige Melodie – bei Ambient-Techno konnte ein ganzes Lied herauskommen, das nur atmet und nie singt. Behoben.
2. `tests/start_test.js`, Schritt 3 („zweiter Start“), ging auf dem Läufer von GitHub reihum rot, hier nie. Grund: Beim
   Schließen sichert die App über `pagehide` noch einmal – richtig so, die App wird ja beendet. Dieses letzte Sichern
   schreibt zwei Dinge (`tekk.aktuell.nr` und `tekk.schnell`); bricht es dazwischen ab, gilt der gemerkte Stand nicht mehr
   als vollständig und die App startet beim nächsten Mal auf dem Weg „gemerkter Stand, andere Fassung“: Bild sofort, Ton
   erst mit dem Würfel. Das ist das gewollte Verhalten und hat einen eigenen Schritt (6.). Schritt 3. will dagegen den
   **vollständigen** Stand prüfen – er legt den Stand, den er vorher selbst geprüft hat, jetzt vor dem zweiten Start in den
   Speicher und schreibt in die Ausgabe, wenn die App beim Schließen noch etwas geändert hat. Dazu sagt die Wartefunktion bei
   einem Hänger, welches Feld nicht passte (Bau-Nummer, Stand-Nummer, Befehle), statt nur „Timeout“.

## Neu in Fassung 1.70 (Kern 1.64) – ungerade Phrasen und ein Groove je Charakter

Zwei Dinge, die nach einer längeren Hörprobe Dark Psy auffielen: die Melodien ähnelten sich, und fast jeder Aufbau klang
gleich. Beides lag am Raster.

**Der Bogen darf ungerade geteilt werden.** Bis Kern 1.63 bestand jeder lange Bogen aus gleich langen Viertaktern (8 Takte
= 4+4, 16 Takte = 4+4+4+4) – die Frage lag damit in jedem Wurf auf Takt 4, die Antwort auf Takt 8. Jetzt kommen auch schiefe
Schnitte: **5+3** (hinkender Vordersatz), **3+5** (gedehnte Antwort), **6+2** (später Schluss), **2+6** (kurzer Ruf, lange
Antwort) und bei 16 Takten mehrere Mischungen davon. Die Gesamtlänge bleibt 8 bzw. 16 Takte – nur die Stellen, an denen der
Satz atmet, wandern. Welcher Schnitt fällt, bestimmen der Stil und der Charakter; er steht in der Wurfkarte unter „Bögen“,
zum Beispiel *Bögen · Welle (16 Takte, 5+3+4+4: hinkender Vordersatz)*.

**Jeder Charakter hat jetzt auch einen Groove.** Bis Kern 1.63 lag das Timing allein am Stil: „Glut“ (glimmt vor sich hin) und
„Fieber“ (ohne Ruhe) spielten gleich genau. Jetzt sitzt jede der 14 Persönlichkeiten hinter oder vor dem Schlag, lässt die
Gegenschläge wippen und legt jeden Schlag ein wenig anders. In der Wurfkarte steht das als eigene Zeile **Groove** –
*schleppend, wippend* für Glut, *weit vorn* für Fieber, *gerade* für Maschinenraum. Die **Kick bleibt immer genau**, ebenso
Bass, Melodie und Stab; die Eins jedes Takts bleibt stehen; mehr als ±20 % eines Sechzehntels gibt es nie. Die Psy-Familie,
Psycore und die Wellen (Synthwave, Darkwave) grooven gar nicht – sie sitzen mit Absicht auf dem Raster; dort bringt der
Charakter seine Vielfalt über den Bogen-Schnitt, die Melodie und die Besetzung ein.

Gemessen über 18 Stile x 16 Würfe: Vielfalt 42,8 → 44,3 %, Melodie 49,9 → 54,5 %, Groove 23,5 → 26,7 %, „Zwillinge“ (zwei
fast gleiche Würfe) 7,6 → 4,4 % – die Eingängigkeit blieb unverändert bei 93,1 %. Die Bögen wurden verschiedener, nicht
beliebiger.

## Neu in Fassung 1.72 (Kern 1.66) – das Radio

Die App spielt jetzt von allein weiter: **ein Wurf läuft, in groben Abständen würfelt sie den nächsten und blendet
hinüber** – mit denselben Übergängen wie beim Würfeln von Hand. Eine Stunde Musik, ohne das Handy anzufassen; gedacht
zum Dazuspielen auf der Handpan.

**Wo es sitzt:** unten in der Leiste der neue Knopf **Radio**.

**Sender** – eine Stilauswahl mit Namen. Fest dabei: *Alles*, **Dark Psy · Psycore · Tekk**, *Psy*, *Tekk*, *Ruhig*,
*Beat*. Eigene legst du an, ohne zu tippen: oben rechts auf *Sender*, dann unten die Stile ankreuzen und
**„＋ Sender aus dieser Auswahl anlegen“** – den Namen vergibt die App (z. B. „Dark Psy · Psycore“). Das ✕ neben einem
eigenen Sender entfernt ihn wieder.

**Einstellungen** (auf der Radio-Seite unter „Einstellungen“):

| Einstellung | Grundwert | Bedeutung |
|---|---|---|
| Wechsel alle | 5 min | 3 · 5 · 8 · 12 · 20 Minuten |
| Gewechselt wird | am Ende des Liedteils | *am Ende des Liedteils* (die Zeit läuft ab, gewechselt wird erst, wenn der Teil zu Ende ist) · *genau nach der Zeit* · *nach jedem Ketten-Durchlauf* |
| Tonart hält | an | Grundton und Leiter bleiben über alle Würfe gleich – dann kannst du eine Stunde Handpan dazu spielen |
| Tempo hält | an | oder jeder Wurf bringt sein eigenes |
| nur was gefällt | aus | nur Würfe, deren Klänge, Art, Liedform und Charakter du gut bewertet hast |

**Während es läuft:** **+ gut** (Klänge, Stil + Art, **Liedform** und **Charakter** kommen danach öfter) · **− raus**
(kommt seltener – und es wird sofort weitergeschaltet) · **▶▶ nächster** · **‖ festhalten** (der laufende Wurf bleibt) ·
**♥ behalten** (der Wurf wird als eigener Track gespeichert).

**Warum der Ton nicht stockt:** Ein Wurf zu rechnen dauert mehrere Sekunden. Darum rechnet die App den **nächsten Wurf
rund eine Minute vorher** fertig und legt ihn beiseite; beim Wechsel wird er nur noch hinübergeblendet. Der Klang-Kern
rechnet ohnehin in einem eigenen Faden – er läuft weiter, auch während gewürfelt wird. Geht das Würfeln schief, spielt
der laufende Track einfach weiter und das Radio versucht es beim nächsten Mal erneut.

Alles genau wie am Zynthian (Tekk-Maschine 1.66) – dieselben Sender, dieselben Einstellungen, dieselben Namen.

## Neu in Fassung 1.85 (Kern 1.107) – die Kette friert nicht mehr ein

- **Ist die Kette an, läuft sie.** Bisher blieb das Lied hängen, wenn du mitten im Übergang eine Variation angetippt hattest, nach
  „Übergang → nächstes“, nach ↶ und nach dem Einschalten der Kette. Jetzt spielt die gewählte Variation zu Ende, dann geht das Lied weiter.
- Mit Absicht anhalten geht weiter wie gewohnt: „Kette hält“ oder „✎ Halten“.

## Neu in Fassung 1.84 (Kern 1.106) – Überraschungen auch in langen Liedern

- **Überraschungen** (Halbtempo, Rückwärts, Melodie allein …) fielen in 1.83 in langen Liedern oft aus. Jetzt kommen sie so oft vor wie in kurzen.
- **Tekk:** Die Kick hüpft auch in den zusätzlichen Runden.

## Neu in Fassung 1.83 (Kern 1.105) – längere Lieder, Melodien mit Verlauf

- **Längere Lieder:** meist vier bis sechs Minuten, mit weiteren Runden und eigenen Drops. ☰ → **Liedlänge**: kurz · lang · episch.
- **Melodie-Verlauf:** Die Melodie wiederholt sich kaum noch wörtlich. Der Hook wird vorgestellt, geschmückt, gespiegelt, gesteigert und
  kehrt dazwischen zurück. Was in welchem Liedteil passiert, steht auf dem Track-Blatt unter „Melodie-Verlauf“. Aus und an unter
  ☰ → „Klingt wie ein fertiges Lied“.

## Neu in Fassung 1.82 (Kern 1.104) – aus einem Guss, Probehören, Mehr davon

- **Aus einem Guss:** Begleitfigur, manche Fills und Bass-Antworten entstehen aus dem Kopf des Hooks. Vor jedem Drop kommt der eigene
  **Signatur-Moment** des Tracks, und der letzte Drop bekommt oft andere Akkorde (**B-Teil**). Beides steht auf dem Track-Blatt.
- **Probehören:** Während ein Track läuft, entstehen im Hintergrund sechs neue, gespielt wird der beste. Bewertet wird nach Noten und deinen
  Bewertungen. Der Wurf ist dann ohne Wartezeit da, auch im Radio. Aus und an: ☰ → Probehören. Geräte mit weniger als 4 GB Speicher
  (zum Beispiel der RG353V) würfeln wie bisher.
- **★ mehr davon** (Würfel-Blatt und Track-Blatt, oder zweimal „+ passt“): ein verwandter Track mit gleichem Tempo und gleicher Tonart. Für
  das Gamepad gibt es die Funktion zum Belegen.
- Motiv-Fills, Signatur-Moment und B-Teil lassen sich unter ☰ → „Klingt wie ein fertiges Lied“ einzeln abschalten.

## Neu in Fassung 1.81 (Kern 1.103) – die zweite Melodie ist ein Thema

- Die zweite Melodie wirkte manchmal wahllos. Jetzt hat jeder Track **ein** festes Thema über vier Takte, das aus dem Hook entsteht
  oder zu ihm passt und in jedem Drop wiederkehrt. Der letzte Breakdown stellt es allein vor. Wie es entstanden ist, steht auf dem
  Track-Blatt unter dem Instrument.

## Neu in Fassung 1.80 (Kern 1.102) – vier Extra-Instrumente, mitgewürfelte Effekte, tieferer Klang

- **Extra-Spuren:** Zu jedem Track gehören jetzt vier weitere Instrumente, die sich im Lied abwechseln: eine zweite Melodie, eine
  Begleitfigur, Percussion und dazu ein Halteton oder ein Akzent. Nie spielen alle zugleich, vor dem Drop wird es leer, am letzten
  Drop am dichtesten. Tipp auf den Namen oben → „Extra-Spuren“: jedes Instrument an/aus, „raus“ (kommt nie wieder), Lautstärke.
- **Mitgewürfelte Effekte:** Starker Hall, Echo, Stottern, Rückwärts, Gate, Filterfahrten und Lo-Fi kommen an passenden Stellen auf
  einzelne Spuren oder kleine Gruppen, nie auf die Kick. Tipp auf den Namen oben → „Effekte“: aus · selten · normal · oft.
- **Bass-Bogen und Textur-Schicht sind jetzt auch am Handy.** Am Zynthian gibt es beides seit 1.67: Die Bassfigur entwickelt sich
  über das Lied, und eine leise, sich nie wiederholende Schicht macht Dark Psy und Psycore tiefer. In der Handy-App fehlte es bis
  1.79, weil die beiden Dateien nicht mit eingepackt waren. Der Bau bricht jetzt ab, wenn dem Würfel etwas fehlt.
- **Weniger schrill:** Keine Synth-Melodie steigt mehr über D6, Psycore gleitet weniger zwischen den Tönen.

## Neu in Fassung 1.79 (Kern 1.100) – spielt weiter, ist lauter, kratzt nicht

- **Die Musik läuft weiter, wenn du die App verlässt** – auch bei dunklem Bildschirm. Neuere Android-Versionen frieren eine
  verlassene App nach kurzer Zeit ein; jetzt hält ein kleiner Dienst sie wach, solange Musik läuft. Steht die Musik 20 Sekunden,
  geht er von selbst aus.
- **Kein Musikplayer:** Die App meldet sich weiter nicht als Player an. Hörbuch, Podcast und Tekk-Maschine laufen nebeneinander.
- Je nach Handy steht oben eine stille Benachrichtigung „Tekk-Maschine spielt“ mit einem Stopp-Knopf. Wischst du die App aus der
  Liste der offenen Apps, ist auch die Musik aus.
- **Rund 26 % lauter** (2 dB): „Auftritt“ steht jetzt bei −10 LUFS, „Zuhause“ bei −12, „Club“ bei −8.
- **Kratzige Effekte sind neu gebaut:** Dub-Sirenen, Quetscher, Laser, Zaps und mehr.
- `tests/hintergrund_test.py` prüft das Weiterspielen auf einem echten Android im Emulator.

## Neu in Fassung 1.78 (Kern 1.99) – „Spielen“ passt auf den Anbernic

- **Anbernic RG353V (640×480):** Im Fenster „Spielen“ lagen die Pads über den Variationen. Jetzt stehen links die Variationen
  und rechts die Pads in zwei Reihen zu vier.
- **Schmale Handys (360 px):** Die vierte Spalte ragt nicht mehr über den Rand.
- **Dubstep:** nie mehr zwei Aufbauten direkt hintereinander.
- `tests/layout_test.js` prüft ab jetzt bei jedem Bau alle sechs Fenster in sieben Bildschirmgrößen.

## Neu in Fassung 1.76 (Kern 1.96) – der Aufbau ist vier Takte lang

Wieder nur eines, dafür sieben Kern-Versionen: derselbe Würfel wie der Zynthian. An der Bedienung ändert sich nichts.

**Was anders klingt**

- **Der Aufbau wiederholt sich nicht mehr.** Sein Muster war zwei Takte lang, ein Aufbau-Teil aber sechs bis zehn – also lief
  derselbe Aufbaumoment vier- bis fünfmal hintereinander. Jetzt trägt der Aufbau vier Takte: Der Wirbel steigt über die ganze
  Länge durch, die Melodie steigt mit, und der Baustein davor läuft nur noch einen Durchlauf. Gemessen über alle 422
  Aufbau-Teile: vorher war der Teil in 408 Fällen länger als sein Muster, jetzt sind 325 von 422 genau vier Takte lang.
- **Das Thema trägt weiter durch.** Die dritte Haupt-Variation verlor es in der zweiten Takthälfte (in Synthwave in 8 von 12
  Würfen), und im Aufbau ging es durch die Versetzung verloren. Beides behoben.
- **Jeder Stil würfelt mehr Lead-Arten.** Acid kannte überhaupt nur drei, Glitch-Hop deckte mit dreien 94 % der Würfe ab.
  Jetzt hat jeder Stil sechs oder sieben – und die Lead-Art prägt den Klang eines Tracks mehr als alles andere.
- **Die Melodie sitzt im Mix**, egal welche Lead-Art kommt: Gemessen lagen die Arten 14 dB auseinander. Dazu gleicht die App
  jetzt auch die Schwingungsformen aus (ein Säge-Lead war 2 dB leiser als ein Rechteck-Lead).
- **Kein Intro über 24 Sekunden** mehr (vorher bis zu 61), und der erste volle Teil kommt in den ersten 45 % des Stücks.
- **Neu: „Schluss höher"** – in seltenen Würfen steht der letzte Drop einen Ganzton höher, der Bass bleibt liegen.
- **Die Textur-Schicht wechselt die Farbe:** Jeder vierte Wurf nimmt die Nachbar-Art, bei gleicher Lautstärke.

## Neu in Fassung 1.75 (Kern 1.89) – fertig produziert, und kein Wurf wie der nächste

Diese Fassung bringt nur eines, dafür vierzehn Kern-Versionen davon: denselben Würfel wie der Zynthian. Am Handy ändert sich
nichts an der Bedienung – es klingt anders.

**Was jetzt nach einem gebauten Stück klingt**

- Der **Aufbau teast den Hook**: Dort lief vorher Material, das sonst nirgends im Lied vorkommt (erkennbar in 14 % der
  Aufbauten, jetzt in 59 %). Jetzt steht ein ganzer Takt des Hooks drin, der zweite eine Akkord-Sprosse höher.
- Das **Thema trägt durch das ganze Lied**: Die beiden Haupt-Groove-Stellen standen in jedem Wurf leer; jetzt tragen sie den
  Keim des Hooks, dünn und etwas leiser.
- Der **Aufbau kommt in zwei Stufen** statt immer in zwei Takten.
- Die **durchlaufende Form** in den ruhigen Stilen füllt sich jetzt wirklich, statt zwischen dünn und voll zu sägen.
- Die **Melodie steht nicht mehr im Mulm** (200–400 Hz), und eine Aufnahme als Melodie steht nicht mehr über dem, was ihr
  Genre verträgt.
- **Dub** hat vier neue Liedformen (Showcase, Steppers, Dub-Out, Rewind).

**Was dafür sorgt, dass zwei Würfe nicht gleich klingen**

- Der **Swing** war in jedem Wurf eines Stils derselbe Wert – er streut jetzt, soweit das Genre es erlaubt.
- In **Synthwave und Darkwave** lag das Timing in jedem Wurf auf demselben Sechzehntel; jetzt sitzt der Track-Charakter leicht
  hinter oder vor dem Schlag.
- Das **Mastering** hat je Wurf eine eigene Handschrift (Tiefe, Luft, Kleber, Sättigung, Breite) – im Klang-Korridor des Genres.
- Die **Melodie atmet** über 8 **oder** 16 Takte, je nach Charakter. Vorher stand die Länge je Stil fest.
- Jeder Wurf **atmet unterschiedlich weit**: Wie stark die Energie zwischen den Teilen schwankt, hängt jetzt am Charakter.

Gemessen über zwölf Würfe je Stil: Vielfalt 45 → 51 %, Klang-Vielfalt 21 → 37 %, und zwei Würfe, die einander zu ähnlich sind,
gibt es in 13 von 18 Stilen gar nicht mehr. Die Eingängigkeit bleibt bei 93 % – der Hook kehrt genauso oft wieder.

Dazu bleibt ein Techno-Wurf ein Techno-Wurf: Die Bauart „Bruch“ nahm bisher drei der dreizehn Variationen aus der
durchlaufenden Viertel-Kick – in Techno und Acid war das ein Genre-Bruch. Jetzt bricht sie nur noch zwei.
