# Genres mit eigener Handschrift

Jeder Stil des Würfels hat ein **Profil**: was ihn sofort erkennbar macht (**Pflicht**), was er nie tut (**Verbote**, damit er
sich von seinen Nachbarn abhebt), welche **Spielarten und Bauarten** er kennt, seine **Ketten-Folgen**, seine **Effekte**,
seine **Klänge** und welche **Übergänge** zu ihm passen. Seit Version 1.12 setzt der Würfel das als letzten Schritt durch
(„Handschrift“): keine Würfel-Art (Instrumente, Orchester, Verträumt …) und keine Bauart darf einem Stil sein Erkennungszeichen
nehmen.

Ein Test (`tests/genre_identitaet_test.py`) würfelt je Stil 40 Tracks mit gemischten Würfel-Arten und prüft:

- Ein einfacher Klassifikator (nächster Schwerpunkt) erkennt aus den Merkmalen der Würfe den Stil zu mindestens 90 %.
- Jede Pflicht gilt in mindestens 95 % der Würfe, kein Verbot wird je gebrochen.

Die Merkmale stehen in `genres.py` (Tempo, wo Kick und Snare sitzen, Off-Beat-Anteil, Swing, Bass-Rhythmus und Pausen,
Akkord-Dichte und -Lage, Hall und Echo, Mischpult-Bewegungen, Klang der Melodie …), gemessen über die Variationen der
Lied-Kette, so oft gewichtet, wie sie gespielt werden. Messen ohne Test: `python3 werkzeug/genre_messen.py`, Bass-Fülle am
echten Klang: `python3 werkzeug/genre_klang.py`.

Seit 1.59 hat jeder Stil **zehn bis sechzehn Liedformen** statt vier; seit 1.68 kommen in den härteren Familien drei dazu (Einbruch, Das Loch, Schleppe), dort sind es siebzehn. Zu seinen eigenen Formen kommen in jedem Stil (mit dem
Namen, den er für seinen vollen Teil benutzt – „Drop“, „Höhepunkt“, „Refrain“, „Hook“): **Sofort voll** (kein Intro, kein
Aufbau) · **Falscher Drop** (der erste bricht nach der halben Zeit ab) · **Später Drop** (zwei Drittel Groove) · **Zwei Gipfel** ·
**Treppe** (drei Drops, jeder größer) · **Mini-Drop** (sehr langer Aufbau, halber Drop, dann der doppelte) · **Spiegel** ·
**Tunnel** (ein langer Tunnel, ein Drop, kein Breakdown) · **Dreisatz** · **Flucht** (lauter kurze Teile); die ruhigen Stile
dazu **Durchlauf** (kein Drop, kein Breakdown) und **Insel** (in der Mitte eine Ambient-Insel). Dadurch liegt der **erste Drop**
je Stil an mindestens sechs (meist zehn bis dreizehn) verschiedenen Stellen statt an vier. Dub bekommt eigene zusätzliche
Folgen, weil seine Variationen Mischpult-Zustände sind.

Das Feld **Mastering** nennt das Profil der Summen-Kette im Ton-Kern (EQ, Kompressor, Sättigung, Begrenzer – siehe `mastering.py`);
es steht im Würfel unter `STILE[stil]["mastering"]` und in jedem Projekt unter `p["mastering"]`.

## Für alle Stile: Feinschliff (ab 1.39)

Jeder Stil hat am Ende seines Abschnitts den Absatz **„Mischung · Raum · Breite · Timing“**. Die Zahlen stehen in `schliff.py`
(`ZIEL`, `RAUM`), geprüft wird mit `python3 werkzeug/abgleich.py` gegen die Zielkorridore in `werkzeug/abgleich_ziele.py`.

- **Mischung:** der Pegel jeder Rolle steht im Verhältnis zur Kick dort, wo der Stil sie braucht (dB gegen die Kick, gemessen
  als Pegel der Spur, wenn sie spielt). Die Kick selbst liegt auf dem Nenn-Pegel ihres Stils, klingt nicht länger als ihr Platz
  im Takt und bringt nie mehr Tiefbass-Energie mit, als die Mischung trägt. Unter Fläche und Effekten bleibt der Platz von Kick
  und Bass frei (Hochpass 85 bzw. 110 Hz).
- **Raum:** ein gemeinsamer Hall je Stil – Kick und Bass trocken, Hats ein wenig, Snare und Percussion etwas, Melodie, Flächen
  und Effekte mehr. Vorverzögerung (der Anschlag bleibt vorn), Hochpass im Rückweg (kein Mulm), Ducking durch die Kick, Dämpfung.
- **Breite:** unter 120 Hz mono; Hats/Percussion, Fläche/Akkorde und Effekte bekommen eine dekorrelierte Seite, die sich in Mono
  genau aufhebt; Kick, Bass mittig, Snare und Melodie fast. Ein Mono-Wächter hält die Stereo-Korrelation im Plus.
- **Timing:** „Leben in den Drums“ – jeder Schlag von Snare, Hats und Percussion ein wenig anders (Tonhöhe, Farbe, Pegel,
  Anfang), dazu je Stil ein Verzug von 0 bis 5 ms. Fest je Saat. Groove, Swing, Ghost-Notes und Akzente der Stil-Familie
  (Abschnitt „wie ein fertiges Lied“) bleiben.

**Zielkorridore** (Anteil an der Summe in dB, Mittel über die lauten Teile; „tief“ = alles unter 200 Hz):

| Stil | tief | Präsenz 2–5 k | Höhen 5–10 k | Luft 10–20 k | Spanne (LU) | warum |
|---|---|---|---|---|---|---|
| Tekk | −3,0 … −0,6 | −22,0 … −14,5 | −26,5 … −18,0 | −30,5 … −21,0 | 1,5 … 6,5 | laut und dicht, klare Hats |
| Hardtekk | −3,0 … −0,6 | −21,5 … −14,5 | −26,0 … −17,5 | −29,0 … −20,0 | 1,5 … 6,5 | laut und dicht |
| Techno | −3,0 … −0,5 | −25,0 … −15,0 | −28,5 … −19,5 | −32,0 … −22,5 | 1,5 … 6,5 | dunkel, voller Bass |
| Acid | −3,0 … −0,5 | −23,0 … −12,5 | −27,0 … −16,5 | −31,0 … −20,0 | 1,5 … 6,0 | die 303 in den Mitten |
| Psy-Bounce | −3,5 … −0,7 | −21,0 … −14,0 | −26,0 … −18,0 | −30,5 … −21,5 | 2,0 … 7,5 | hüpfender Bass, klare Lead |
| Ambient-Techno | −4,5 … −1,0 | −27,0 … −17,0 | −34,0 … −22,0 | −36,0 … −25,0 | 1,5 … 7,0 | breit, dynamisch, weiche Höhen |
| Psytrance | −4,5 … −0,9 | −21,5 … −13,0 | −25,5 … −18,5 | −29,0 … −22,0 | 3,5 … 9,0 | straffer Sub (zusätzlich Sub −12 … −4), Präsenz |
| Dark Psy | −4,5 … −0,9 | −22,5 … −15,0 | −27,5 … −18,5 | −30,5 … −22,0 | 2,5 … 9,0 | wie Psytrance, dunkler |
| Hi-Tech | −4,5 … −1,2 | −18,5 … −11,0 | −23,5 … −16,0 | −26,5 … −19,5 | 2,5 … 9,0 | hell und schnell |
| Psycore | −4,0 … −0,5 | −23,0 … −14,0 | −27,0 … −18,5 | −31,0 … −21,5 | 2,5 … 8,0 | dunkel, die Melodie trägt |
| Downtempo | −3,5 … −0,5 | −24,5 … −15,5 | −31,0 … −20,0 | −37,0 … −24,5 | 1,0 … 6,0 | warm, Melodie vorn, weiche Höhen |
| Dub | −4,5 … −0,5 | −27,0 … −14,0 | −36,0 … −17,0 | −41,0 … −24,0 | 0,8 … 6,5 | tiefer warmer Bass, gedämpfte Höhen, viel Raum |
| Dub-Techno | −3,0 … −0,4 | −28,5 … −16,0 | −33,5 … −20,0 | −36,0 … −24,0 | 1,0 … 5,5 | tief und dunkel |
| Synthwave | −4,5 … −1,2 | −21,0 … −14,0 | −25,5 … −17,0 | −27,5 … −20,0 | 1,5 … 6,0 | hell und breit |
| Darkwave | −4,5 … −1,2 | −25,0 … −13,5 | −29,5 … −19,0 | −31,0 … −22,5 | 1,5 … 6,0 | kalt und weit |
| Hip-Hop | −5,0 … −0,4 | −28,0 … −11,0 | −33,0 … −14,0 | −39,5 … −22,0 | 1,5 … 8,5 | drei Spielarten – darum weit |
| Dubstep | −3,5 … −0,6 | −21,5 … −15,5 | −31,0 … −20,5 | −38,0 … −24,5 | 2,0 … 9,0 | Wobble-Bass und Snare vorn |
| Glitch-Hop | −3,5 … −0,7 | −21,0 … −9,5 | −24,0 … −13,5 | −32,5 … −19,5 | 2,0 … 8,5 | knackig und hell |

Für alle: −12 LUFS (± 1), nie über −1 dBTP, kein Gleichanteil, Seite unter 120 Hz mindestens 25 dB unter der Mitte,
Korrelation im Mittel ≥ 0,35, die Kick höchstens drei Viertel der Mischung, Schärfe (6–10 kHz) höchstens −16 dB.

## Für alle Stile: Instrumente vorn (ab 1.41)

Die Würfel-Arten Instrumente, Orchester, Verträumt, Dunkel, Minimal und Wild waren bis 1.40 nie gemessen (`werkzeug/abgleich.py
--art …`). Die erste Messung (4 Saaten je Stil und Art, 432 Tracks) zeigte: 204 außerhalb der Korridore – fast immer „Melodie zu
leise“ und „zu basslastig“. Ursache: wo „Klassisch“ einen Synth hat, spielt dort eine Aufnahme – und sie bekam den Pegel-Ausgleich
des Synths. Die Melodie lag 5–11 dB, der Akkord/die Fläche 7–13 dB unter dem Ziel des Stils (Tekk, Hardtekk, Techno, Psy-Bounce,
Psytrance, Dark Psy, Psycore; Akkorde auch Acid, Ambient-Techno, Synthwave, Darkwave, Glitch-Hop).

- **Nachtrag je Stil** (`schliff.SAMPLE_NACH`): Melodie-Aufnahmen +2 … +6,5 dB, Akkord-/Flächen-Aufnahmen +2 … +6 dB – bewusst
  nicht ganz auf das Synth-Ziel (ein Instrument trägt breiter und länger).
- **Eine Fläche ist nie eine kurz angerissene Aufnahme** („… kurz“, Pizzicato) – vorher konnte im Orchester eine kurze Posaune die
  Fläche spielen.
- Ergebnis derselben Messung: 174 statt 204 Ausreißer; die Melodie-Aufnahme steht in Tekk bei −8 statt −15 dB gegen die Kick, in
  Psytrance bei −9 statt −13, in Dark Psy bei −7 statt −12. Der Rest liegt meist 1–3 dB neben einem Korridor, der für Synths gebaut
  ist – das ist Absicht, nicht nachgeregelt.

## Für alle Stile: Die zweite Stimme und ihr eigener Klang (ab 1.54)

Die zweite Stimme (zweit.py) spielt seit 1.44 über eine neunte, unsichtbare Stimme im Kern. Bis 1.49 **lieh** sie sich den Klang
der Melodie-Spur: bei einem Synth mit anderer Welle, bei einer Aufnahme dasselbe Instrument eine Oktave tiefer. Wer alle
Synth-Sorten der Melodie verbannt hat, bekam darum fast immer „dasselbe Instrument tiefer“ – zwei Stimmen, eine Farbe.

Ab 1.54 bekommt sie **ein eigenes Instrument** aus dem Klangvorrat, auf einem eigenen Sample-Platz im Kern
(`engine.c: tm_zweit_klang`), gewählt nach musikalischen Paarungs-Regeln je Stil und Art.

### Die Paarungs-Regeln (je Art der zweiten Stimme)

| Art | wer antwortet | Regel |
|---|---|---|
| **Antwort** | ein kontrastierendes Instrument | gezupft antwortet auf gestrichen oder geblasen – und umgekehrt |
| **Gegenstimme** | ein lang klingendes Instrument | Streicher, Bläser oder Fläche gegen einen kurzen Lead (gehalten, Ausklang ≥ 0,8 s) |
| **Bordun** | die Welt-Familie | Didgeridoo, Tanpura, Sitar (Raga), gestrichener Kontrabass, Orgelpedal, tiefe Streicher, Klangschale |
| **Schatten** | ein dunkles Instrument | Helligkeit unter 2 kHz, eine Oktave unter der Melodie (die Linie liegt ohnehin tiefer) |
| **Umspielung** | etwas Perkussiv-Tonales | Kalimba, Vibraphon, Marimba, Harfe, Glocken, Celesta, Gezupftes |
| **Parallele** | ein verwandtes Instrument | dieselbe Familie, ein anderes Mitglied (nur hier darf es dieselbe sein) |

Dazu gelten für jede Art:

- **Nie zwei Instrumente im selben Register mit derselben Hüllkurve** – gleiche Spielweise, weniger als sieben Halbtöne
  Abstand in der Lage und ein Ausklang innerhalb des halben bis doppelten der Melodie: sie verschmelzen zu Matsch.
- **Nie schrill:** Helligkeit höchstens 6,5 kHz. Warm und organisch, nicht stechend.
- **Nie über der Melodie:** der Grundton des Instruments liegt höchstens zwei Halbtöne über dem der Melodie. Die Lage muss
  stimmbar sein (`samples/stimmung.json`) und in den Bereich der Art fallen (Bordun 26–62, Schatten 30–66, sonst 40–78).
- **Nie Gesang oder Sprache** – nie automatisch, auch nicht als zweite Stimme (Stimmen-Chops, Ansagen, Lesungen, Rufe).
  Ebenso keine Trommeln, Hats, Geräusche und Psy-Effekte (außer Bass-Instrumenten für Bordun und Schatten).
- **Geschmack und Bann gelten** (`geschmack.filtern`): Verbanntes kommt nie, Gutes öfter, gemiedene Unterfamilien selten.
  Ein Synth als zweite Stimme bleibt möglich – aber nur, wenn sich kein Instrument findet; dann wie bis 1.49 über die Welle.
- **Höchstens zwei Aufnahmen desselben Instruments** in der Kandidaten-Liste, damit „raus“ wirklich die Farbe wechselt.

### Kuratierte Listen je Stil (`zweit.STIL_KLANG`)

Erst wird aus der Liste des Stils gezogen (was zu seinem Klangbild gehört), dann aus dem ganzen Vorrat der Art.

- **Psy-Familie** – dunkel und organisch, die Welt-Familie trägt: Psytrance Didgeridoo, Tanpura, Sitar, Celli, Kalimba,
  Bassflöte, Streicher weich · Dark Psy Didgeridoo (auch der Bordun), Tanpura, Celli (auch Tremolo), Drone, Klangschale ·
  Psycore Didgeridoo, Celli (auch Tremolo), Tanpura, gestrichener Kontrabass, Dröhnen · Hi-Tech Kalimba, Mbira, Koto,
  Didgeridoo, Celli, Vibraphon weich · Psy-Bounce E-Gitarre, Kalimba, Celli, Tenorsax kurz, Rhodes
- **Tekk, Hardtekk, Techno, Acid** – E-Gitarre, E-Bass, Tenorsax kurz, Geigen Tremolo, E-Piano, Rhodes, Celli, Marimba,
  Truhenorgel, Nylon
- **Die Ruhigen** – Ambient-Techno Streicher weich, Fläche warm, Truhenorgel, Klangschale, Handpan, Tanpura, Celli Tremolo ·
  Dub-Techno Fläche warm, Streicher weich, Truhenorgel, Orgelpedal, Celli, Klangschale · Downtempo Rhodes, E-Piano, Nylon,
  Vibraphon, Tenorsax kurz, Harfe, Geigen Tremolo · Dub Melodica, Posaune, E-Bass, Truhenorgel, Tenorsax kurz, E-Gitarre
- **Die Wellen** – Synthwave E-Piano, Celli, Horn, Fläche warm, Glockenspiel · Darkwave Celli (auch Tremolo), E-Piano, Horn, Chor
- **Beat-Familie** – Hip-Hop, Dubstep, Glitch-Hop: Rhodes, E-Bass, Vibraphon, Harfe, Wurli, Nylon, Kalimba, Celli

### Pegel

Ihr Pegel wird aus der **gemessenen** Lautheit beider Klänge gerechnet (`schliff.zweit_pegel`), nicht mehr aus festen Werten je
Art: Ziel-Pegel der Melodie im Stil (Kick + `schliff.ZIEL`) minus der Abstand der Art (`ZWEIT_UNTER`, 6–7 dB), davon abgezogen,
was ihr eigener Klang bei vollem Anschlag misst (`klang.merkmal` „ew“), sein Rollen-Pegel und ihre wirkliche Anschlagstärke
(der Kern rechnet bei Samples mit (vel/127)²). Dadurch streut der Abstand nicht mehr mit dem gewürfelten Instrument.

Gemessen (144 Würfe): der Median jeder Art trifft ihr Ziel auf ±1,7 dB, 56 % der Würfe liegen im Fenster 4–8 dB, die Streuung
um den Median beträgt 2,7 dB. Je Instrumenten-Familie bleibt höchstens ±1,8 dB – der Rest hängt am einzelnen Wurf.

### Bedienung

Der Klang der zweiten Stimme steht in der **Wurfkarte** unter „Zweite Stimme“ und auf dem Track-Blatt. Antippen = gut ⇄ offen,
nach links drehen = **raus** – dann wechselt sie sofort auf die nächste passende Paarung (die Linie bleibt, nur die Farbe
wechselt). Im Bewertungs-Tagebuch steht sie als neunter Eintrag im Feld `klaenge` und zusätzlich unter `zweit`; ältere
Einträge haben dort acht Einträge und bleiben lesbar.

## Für alle Stile: Die Würfel-Arten haben eigene Korridore (ab 1.56)

Die Zielkorridore des Mess-Abgleichs sind an „Klassisch“ gemessen – dort spielt in den meisten Stilen ein Synth die Melodie. In
den Würfel-Arten Instrumente, Orchester, Verträumt, Dunkel, Minimal und Wild spielt dort eine Aufnahme, und die klingt messbar
anders. Die Verschiebungen je Art (`werkzeug/abgleich_ziele.ART`) sind der gemessene Median der Abweichung derselben Saat
desselben Stils gegen „Klassisch“ (432 Tracks): Orchester −1,0 dB untere Mitten und Mitten (Streicher und Bläser verteilen ihre
Energie breiter), Instrumente −0,5 dB untere Mitten und +0,5 dB Höhen/Luft (Saiten, Tasten, Glocken), Verträumt +0,5 dB Präsenz
und Höhen (Celesta, Spieluhr, Glockenspiel), Dunkel −1,0 dB Höhen und −2,0 dB Luft, Minimal −3,0 dB Mitten, −1,5 dB Präsenz und
untere Mitten, dafür +1,0 dB Sub und +0,5 dB Bass und Tiefes (weniger Spuren, mehr Pause), Wild −0,5 dB Luft.

Dazu: Der **Energie-Anteil der Melodie** („a_lead“) ist für eine Aufnahme kein brauchbares Maß – er hängt auch daran, wie dicht
und wie lang sie spielt. Eine Kalimba mit wenigen kurzen Tönen trägt wenig Energie, auch wenn ihr Pegel stimmt. An seiner Stelle
steht der **Pegel-Abstand der Melodie zur Kick** („lead_kick“, höchstens 14 dB darunter) – der hängt nicht an der Dichte.

## Für alle Stile: Vielfalt (ab 1.59)

Zwei Würfe desselben Stils sollen sich deutlich unterscheiden – in Melodie, Aufbau und Charakter –, ohne den Stil zu verlassen.
Gemessen wird das mit `python3 werkzeug/vielfalt.py` (fünf Dimensionen, paarweise Abstände, dazu die Liste „was ist in fast
jedem Wurf gleich“). Pflicht und Verbote der Stile gehen immer vor.

### Track-Charakter (`charakter.py`)

Jeder Wurf bekommt eine **Persönlichkeit** – einen Punkt in fünf Achsen (je −1 … +1): *sparsam ↔ dicht* ·
*hypnotisch ↔ erzählend* · *dunkel ↔ schimmernd* · *ruhig ↔ wild* · *roh ↔ poliert*. Sie steht in der Wurfkarte.

| Charakter | was er macht |
|---|---|
| **Sog** | kreist um wenige Töne und zieht nach unten |
| **Katakombe** | sparsam, finster, viel Platz zwischen den Schlägen |
| **Maschinenraum** | dicht und hypnotisch, alles greift ineinander |
| **Gewitter** | dicht, dunkel und außer sich |
| **Fieber** | schnell, hell und ohne Ruhe |
| **Erzähler** | entwickelt eine Linie von vorn bis hinten |
| **Schimmer** | hell, weich, fast schwebend |
| **Weite** | wenige Töne, viel Raum, langer Atem |
| **Karussell** | dreht sich, hüpft und wechselt ständig die Farbe |
| **Predigt** | dunkel und erzählend, eine Stimme führt |
| **Werkbank** | roh zusammengeschraubt, wiederholt sich gern |
| **Glut** | dunkel und warm, glimmt vor sich hin |
| **Flirren** | hell, dicht und nervös |
| **Scherbe** | scharfkantig, löchrig, unberechenbar |

Je Stil gilt eine eigene Liste mit Gewichten (keiner über 25 %), und nie kommt derselbe wie in den letzten zwei Würfen. Der
Charakter stellt: Melodie-Dichte · wie voll die ruhigen Teile sind · Tempo innerhalb der Spanne des Stils · die Gewichtung der
Liedformen (ruhig ↔ drängend, wenige ↔ viele Teile) · Bogenlänge · **wie gern der Bogen ungerade geteilt wird** (ab 1.64,
siehe unten) · Fill-Häufigkeit · Filterlage der tonalen Stimmen (±0,055, und damit auch die Synth-Sorte) · Sättigung · Hall-
und Echo-Anteil · wie sehr die Drums leben · wie oft der Haken nicht auf der Eins beginnt · Pausen als Gestaltmittel.

### Groove je Charakter (ab 1.64, `charakter.GROOVE` → `generator._charakter_groove`)

Neben den fünf Achsen trägt jeder Charakter eine **Handschrift im Timing** – sie steht ausdrücklich in der Tabelle und wird
nicht aus den Achsen gerechnet („hüpft“ ist etwas anderes als „dicht und hell“, und ein roher Track muss nicht schleppen):

| | von … bis | was es bewirkt |
|---|---|---|
| **zug** | −1 schleppend … +1 drängend | Snare, Hats und Percussion liegen hinter oder vor dem Schlag |
| **wippe** | 0 gerade … 1 | die Gegenschläge rücken nach hinten – Bounce, ohne am Swing zu drehen |
| **streu** | 0 wie gestanzt … 1 | jeder Schlag liegt ein wenig anders (fest je Saat und Schritt) |

Es grooven nur die Familien, die auch in `_groove` ein eigenes Timing bekommen (tekk, techno, ruhig, dub, hiphop). **Psy,
Psycore und die Wellen bleiben Maschine** – dort lebt nur die Anschlagstärke, und daran ändert der Charakter nichts
(`tests/kern_test.py`: „Groove: Psy bleibt auf dem Raster“). Geschrieben wird der **Versatz je Schritt** (Feld 7, % eines
Sechzehntels; der Kern plant frühe Schläge vom Schritt davor aus ein). Dabei gilt ausnahmslos: die **Kick** bleibt genau auf dem Raster, ebenso Bass, Melodie und Stab; die **Eins jedes
Takts** bleibt stehen; Akzente rücken nur halb so weit; und mehr als **±16 %** eines Sechzehntels gibt es nie, bei einem schon belegten Nachbarschritt nur ein Bruchteil davon. Am **Swing des
Stils** wird nicht gedreht – die Handschrift-Regeln oben („Swing“, „kein Swing“) bleiben damit unberührt. Die Handschrift
steht in der Wurfkarte in der Zeile „Groove“.

### Der Kick-Charakter (ab 1.70, `generator.KICK_ARTEN`)

Acht benannte Ausprägungen – Brett · Nagel · Pumpe · Knüppel · Trocken · Rund · Spitz · Tief – je Familie verschieden
gewichtet (`KICK_VORRAT`). Sie drehen an Ausklang, Zerre, Sub, Fett, Nachklang und Akzent der Kick-Spur, als Faktor bzw.
Zuschlag auf das, was der Stil vorgibt, nicht als fester Wert. Zwei Regeln: der Charakter läuft **nach** dem Feinschliff
(dessen Ausklang-Grenze ist hart, der Ausklang wird darum nur gekürzt), und bei Psy und Psycore wirkt er zurückhaltender
(`KICK_STAERKE`) – dort trägt die Kick fast die ganze Tiefe des Tracks.

### Gewürfelter Aufbau, Halbzeit und Loch (ab 1.68)

Die **Länge jedes Liedteils** wird je Wurf gewürfelt (`generator.LAENGE_WUERFEL`), muss aber auf dem Raster der üblichen
Teil-Längen landen (`generator.TEIL_LAENGEN` = 4/8/12/16/24/32/48 Takte) – sonst liefe sie quer zur Lied-Kette und zu den
Bögen. Wie gern eine Rolle gedehnt wird, steht je Rolle in der Tabelle (ein Drop wird eher länger, ein Intro auch mal halb so
lang); der Charakter zieht über `form_lang` mit, und ein Lied, das schon zu lang geworden ist, zieht sich von selbst wieder
zusammen. In den ruhigen Stilen, den Wellen und Dub wird ein **voller Teil nie länger** gewürfelt, nur kürzer
(`DROP_NICHT_LAENGER`, ab 1.70) – dort hebt ein doppelt so langer Höhepunkt die Präsenz über den Korridor des Genres, und
musikalisch ist er dort ohnehin falsch.

Dazu zwei Bausteine in den Formen der härteren Familien:

| Zeichen | Teil | was es ist |
|---|---|---|
| `T` | Halbzeit | Die Trommeln (Spuren 0 – 3) spielen halb so schnell, **das Tempo bleibt**. Jeder Trommelschlag rückt auf die doppelte Stelle, was darüber hinausragt, fällt weg; **Der Aufbau bleibt unter dem Drop (ab 1.72).** Läuft die Linie in einer Aufbau-Variation deutlich dichter als im Schnitt
der vollen Variationen, spielt sie leiser (`generator.aufbau_zaehmen`, Faktor `AUFBAU_LINIE_LEISER`). Eine durchlaufende helle
Linie ist sonst lauter als ein Drop aus Kick, Bass und ein paar Linientönen – und der Drop soll der lauteste Augenblick sein.

Bass, Melodie und Stab laufen in ihrem Raster weiter. In **Tekk und Psytrance** bleibt die **Snare** im Raster stehen (Verbot „Halbtakt-Snare“, `generator.HALBZEIT_SNARE_BLEIBT`); nur Kick, Hats und Percussion gehen dort auf halbe Zeit. Umgesetzt als **eigenes Muster** und ausdrücklich nicht über das Tempo: auf der Bühne kommt der Takt von der TR-8S, da lässt sich die Geschwindigkeit nicht für einen Teil halbieren. Der Platz kommt aus dem Haupt-Vorrat (1, 4 oder 5), damit D3 und D4 zum Kopieren frei bleiben und D2 der Überraschung gehört. |
| `L` | Loch | Der Break (Platz 3) trägt ohnehin keine Kick; hier fallen zusätzlich Hats und Percussion weg. Übrig bleiben Fläche, Stab und FX. |

Die Formen **Einbruch**, **Das Loch** und **Schleppe** nutzen sie. Die wirklich ruhigen Stile (Ambient-Techno, Downtempo, Dub,
Dub-Techno) bekommen sie nicht; Synthwave und Darkwave schon – dort gehört beides zum Genre.

### Ungerade Phrasen im Bogen (ab 1.64, `bogen.SCHNITTE`)

Ein langer Bogen bestand bis 1.63 aus gleich langen Viertaktern (8 Takte = 4+4, 16 = 4+4+4+4) – die Frage lag darum in jedem
Wurf auf Takt 4, die Antwort auf Takt 8. Jetzt darf er auch schief geteilt werden: **5+3** (hinkender Vordersatz), **3+5**
(gedehnte Antwort), **6+2** (später Schluss), **2+6** (kurzer Ruf, lange Antwort), bei 16 Takten auch **5+3+4+4**,
**4+4+5+3**, **3+5+4+4**, **5+3+5+3**, **6+2+4+4**, **4+4+6+2** und **5+5+3+3**. Die Gesamtlänge bleibt 8 bzw. 16 Takte: der
Bogen passt weiter in jeden Liedteil und läuft nie gegen die Lied-Kette. Gekürzte Phrasen behalten ihren Schluss (er rückt
einen Takt vor), gedehnte bekommen ein Echo des Hook-Kopfs eine Oktave tiefer und schließen erst danach. Wie gern ein Stil
schief teilt, steht als `schief` in `bogen.STIL` (Glitch-Hop 1,4 · Hi-Tech 1,3 · Dark Psy und Psycore 1,2 · Techno und
Dub-Techno 0,4–0,5); der Charakter zieht daran mit.

### Lage und Einsatz des Hakens

Der Haken beginnt auf dem **Grundton** (50 %), der **Terz** (30 %) oder der **Quinte** (20 %) – alles Akkordtöne, die Linie
bleibt in der Harmonie – und setzt auf der **Eins**, im **Auftakt** (zwei bis vier Sechzehntel davor, im Schleifen-Raster also
am Ende), **nach der Eins** oder **synkopiert** ein. Ein Zitat behält seine eigene Gestalt.

### Phrasen-Formen und Motiv-Verwandlungen

Eine Phrase sind vier Takte, je Takt ein Baustein: **A** das Motiv · **B** sein zweiter Takt · **C** die Antwort (schließt) ·
**A'** offen · **B'** schließt · **S** Sequenz aufwärts · **T** Sequenz abwärts · **U** Umkehrung · **K** Krebs (der Takt
rückwärts) · **L** ausgedünnt (nur die Viertel, dafür länger) · **V** verziert (Nebennote vor dem gehaltenen Ton) · **R** nur
der Rhythmus auf einem Ton · **D** Diminution (zweimal halb so lang) · **G** Augmentation (doppelt so lang) · **W** um ein
Achtel versetzt · **P** ein ganzer Takt Pause. Aus drei bis vier Formen je Familie wurden neun bis zwölf.

In den Familien mit **sparsamen** Melodien (techno, ruhig, welle) hat jede Form die Gestalt **„A ? A ?“** – Takt 1 und Takt 3
sind immer das Motiv. Ohne diese Regel verfehlten Downtempo, Dub-Techno und Synthwave die Pflicht „die Melodie ist ein Motiv“:
dort trägt die Melodie wenige Töne, und ein ausgedünnter oder versetzter dritter Takt lässt das Motiv verschwinden.

### Auswahl mit Abstand statt Maximum

Die Engine würfelt **24** Hook-Kandidaten (bis 1.58: fünf). In die engere Wahl kommt, wer die **Mindest-Güte** 0,78 erreicht,
höchstens 0,045 unter dem besten liegt **und** dessen Rhythmus wiederkehrt (≥ 0,35) und dessen Kopf zurückkommt (≥ 0,45).
Daraus gewinnt der, der sich vom **Gedächtnis der letzten zwölf Würfe** dieses Stils am stärksten unterscheidet
(Hook-Einsätze, Kontur, Motiv, Lead-Art, Lage, Einsatz – `gedaechtnis.py`). Der Würfel liest das Gedächtnis nur; geschrieben
wird es in der Oberfläche, nachdem ein Wurf auf dem Tisch liegt – darum gilt weiterhin „gleiche Saat = gleicher Track“.

### Überraschungen (`ueberraschung.py`)

Etwa jeder sechste Wurf bekommt **ein** seltenes Ereignis (Einstellung „Überraschungen: aus · selten · öfter“, ab Werk
„selten“): *Loch vor dem Drop* (alles bricht weg bis auf die Fläche) · *Kick aus* · *Halbtempo* · *Taktart* (vier Durchläufe in Dreivierteln) · *Mediante* ·
*Melodie allein* (eine Oktave höher) · *Rückwärts* · *Stotter-Fill* · *Nur Percussion*. Jede sitzt **taktgenau** auf einer
Grenze der Lied-Kette, ist **nie lauter als der Drop** (sie nimmt weg oder verschiebt, sie legt nie eine Spur dazu), gilt nur
in den Stilen, zu denen sie passt (Dub bekommt keine – dort ist die Kette eine genaue Folge von Mischpult-Zuständen), und es
gibt höchstens eine je Wurf. Sie belegt den Variations-Platz **D2** und bekommt dort einen Namen; D3 und D4 bleiben frei.

## Für alle Stile: Tonleitern und Modi (ab 1.71)

Der **Grundton bleibt heilig** – er kommt vom Wurf oder von der Handpan und ändert sich nie, wenn ein Modus gewürfelt wird.
Gewürfelt wird nur das Tongeschlecht darüber. Statusleiste und Wurfkarte nennen beides („Fis Phrygisch-Dominant“).

Die elf Leitern (die gespeicherten Namen; in Klammern, wie sie im Bild heißen):

| Leiter | Stufen | Klang |
|---|---|---|
| Dur | 0 2 4 5 7 9 11 | hell, aufgelöst |
| Mixolydisch | 0 2 4 5 7 9 10 | hell mit weicher Septime (ab 1.71; stand vorher in zwei Stil-Listen, gab es aber nicht) |
| Pentatonik | 0 3 5 7 10 | fünf Töne, nichts reibt |
| Dorisch | 0 2 3 5 7 9 10 | Moll mit heller Sexte |
| Moll | 0 2 3 5 7 8 10 | die Grundfarbe |
| Harmonisch (**Harmonisch Moll**) | 0 2 3 5 7 8 11 | Moll mit Leitton – **übermäßige Sekunde** zwischen 6 und 7 |
| Phrygisch | 0 1 3 5 7 8 10 | kleine Sekunde über dem Grundton: der Sog nach unten |
| Hijaz (**Phrygisch-Dominant**, Freygish) | 0 1 4 5 7 8 10 | kleine Sekunde *und* große Terz – **übermäßige Sekunde** zwischen 2 und 3 |
| Ganzton | 0 2 4 6 8 10 | sechs Töne, kein Halbton, kein Grundton-Zug – schwebend (ab 1.71) |
| Doppelharmonisch (byzantinisch) | 0 1 4 5 7 8 11 | **zwei** übermäßige Sekunden – das Finsterste, was noch singt (ab 1.71) |
| Lokrisch | 0 1 3 5 6 8 10 | verminderte Quinte, kein tragender Grundton-Akkord – der Boden fehlt (ab 1.71) |

Die übermäßige Sekunde in Harmonisch Moll, Phrygisch-Dominant und Doppelharmonisch **ist** der Klang von Dark Psy, Psycore und
Hi-Tech; Phrygisch gibt den Sog nach unten. Lokrisch ist überall selten und gehört den härtesten Stilen – mehr als 12 % der
Würfe eines Stils bekommt es nirgends.

Dabei gelten die Regeln der Stile weiter: **Dark Psy würfelt ausschließlich dunkle Leitern** (Pflicht), Dark Psy, Hi-Tech und
Psycore nie Dur oder Mixolydisch (Verbot), **Synthwave nie eine dunkle** (das wäre Darkwave), **Darkwave nur „Moll oder
dunkler“**, und **Dub nur Leitern mit Moll-Dreiklang auf dem Grundton** – der Skank *ist* ein Moll-Dreiklang, über einem
Dur-Grundton klingt kein Riddim.

**Pentatonik** steht in keiner Tabelle: sie war auch bis 1.65 in keiner Stil-Liste, und gemessen ist sie die am wenigsten
eingängige Leiter (0,90 gegen 0,93 im Schnitt – fünf Töne geben einem Haken zu wenig Kontur). Von Hand wählbar bleibt sie,
und die Handpan-Erkennung kennt sie weiter.

Wie oft ein Stil welche Leiter würfelt (`generator.LEITER_FAMILIE` je Familie, `generator.LEITER_STIL` je Stil):

| Stil | Leitern |
|---|---|
| Tekk | Moll 32 % · Phrygisch 25 % · Dorisch 14 % · Harmonisch 14 % · Hijaz 10 % · Doppelharmonisch 5 % |
| Hardtekk | Moll 30 % · Phrygisch 26 % · Harmonisch 16 % · Hijaz 11 % · Dorisch 9 % · Doppelharmonisch 5 % · Lokrisch 3 % |
| Techno | Moll 34 % · Phrygisch 22 % · Dorisch 20 % · Harmonisch 13 % · Ganzton 6 % · Hijaz 5 % |
| Acid | Moll 36 % · Phrygisch 25 % · Dorisch 16 % · Harmonisch 12 % · Hijaz 6 % · Ganzton 5 % |
| Psy-Bounce | Moll 30 % · Phrygisch 22 % · Dorisch 16 % · Harmonisch 14 % · Hijaz 11 % · Doppelharmonisch 4 % · Ganzton 3 % |
| Ambient-Techno | Moll 35 % · Dorisch 31 % · Dur 12 % · Mixolydisch 11 % · Phrygisch 8 % · Ganzton 4 % |
| Psytrance | Moll 29 % · Dorisch 20 % · Phrygisch 20 % · Harmonisch 14 % · Hijaz 9 % · Ganzton 5 % · Doppelharmonisch 3 % |
| Dark Psy | Phrygisch 30 % · Hijaz 23 % · Harmonisch 21 % · Doppelharmonisch 17 % · Lokrisch 9 % |
| Hi-Tech | Phrygisch 26 % · Hijaz 21 % · Harmonisch 17 % · Moll 14 % · Doppelharmonisch 9 % · Dorisch 6 % · Ganzton 4 % · Lokrisch 3 % |
| Psycore | Phrygisch 26 % · Harmonisch 23 % · Hijaz 19 % · Doppelharmonisch 13 % · Moll 13 % · Lokrisch 6 % |
| Downtempo | Moll 35 % · Dorisch 30 % · Dur 12 % · Phrygisch 9 % · Mixolydisch 7 % · Harmonisch 5 % · Ganzton 2 % |
| Dub | Moll 36 % · Dorisch 30 % · Phrygisch 20 % · Harmonisch 14 % |
| Dub-Techno | Moll 37 % · Dorisch 31 % · Phrygisch 17 % · Harmonisch 10 % · Ganzton 5 % |
| Synthwave | Moll 42 % · Dorisch 23 % · Dur 23 % · Mixolydisch 12 % |
| Darkwave | Moll 32 % · Harmonisch 22 % · Phrygisch 22 % · Hijaz 14 % · Doppelharmonisch 10 % |
| Hip-Hop | Moll 34 % · Dorisch 21 % · Phrygisch 18 % · Harmonisch 16 % · Mixolydisch 11 % |
| Dubstep | Moll 30 % · Phrygisch 23 % · Harmonisch 17 % · Dorisch 13 % · Hijaz 8 % · Doppelharmonisch 6 % · Lokrisch 4 % |
| Glitch-Hop | Moll 34 % · Dorisch 21 % · Phrygisch 18 % · Harmonisch 16 % · Mixolydisch 11 % |

**Der Charakter zieht mit.** Wie `bogen_schief` den Schnitt des Bogens zieht, zieht `leiter_dunkel` (aus den Achsen *licht*
und *wildheit*, `charakter.regler`) an der Leiter: „Katakombe“, „Gewitter“ und „Scherbe“ greifen eher zu Lokrisch und
Doppelharmonisch, „Schimmer“ und „Weite“ bleiben bei Moll und Dorisch. Gemessen über 40 Saaten Dark Psy: Finsternis 0,68
(Katakombe) gegen 0,55 (Schimmer) – derselbe Stil, andere Farbe. Die Würfel-Art färbt wie bisher mit („Dunkel“, „Verträumt“).

## Für alle Stile: Teile ohne Melodie (ab 1.71)

Bei Dark Psy läuft oft über 16 bis 32 Takte überhaupt keine Melodie – nur Bass, Drums und Atmosphäre, und genau das macht den
Sog. Bis 1.65 spielte in jedem vollen Teil eine Melodie. Jetzt lässt ein ganzer Liedteil sie weg: **stumm**, nicht leise (die
Regie legt Pegel *und* Dichte der Melodie-Spur auf 0; die zweite Stimme schweigt mit).

- nie im **Drop** und nie im **Aufbau** – dort ist die Melodie die Spannung, die der Drop einlöst; nie im Intro, nie im Outro
- also im **Hauptteil** und im **Breakdown**, und dort lieber im zweiten Durchlauf als gleich beim ersten Mal
- nie zwei Teile hintereinander, nie unter acht Takten, und nie so viele, dass ein Wurf ganz ohne Melodie bliebe
- wie oft, sagen Stil und Charakter: Dark Psy 60 %, Psycore 55 %, Hi-Tech 40 %, Techno 38 %, Tekk 22 %, Synthwave 12 % je
  möglichem Teil – mal dem Regler `mel_pause` des Charakters (sparsam und hypnotisch = eher stumm, dicht und erzählend = trägt
  die Melodie durch). Gemessen über 40 Saaten Dark Psy: „Katakombe“ 22 Würfe mit stummem Teil, „Fieber“ 4.

Die Wurfkarte zeigt die Zeile „Teile ohne Melodie“, die Lied-Anzeige schreibt „· ohne Melodie“ hinter den Teil.

## Für alle Stile: Melodie und Bass

- **Melodie = Motiv.** Ein kurzer Haken, der wiederkehrt (Frage und Antwort, Sequenz); auf den betonten Zählzeiten stehen
  Akkordtöne; die Variationen spielen dasselbe Motiv abgewandelt (Antwort, Abwandlung, gedehnt, eine Lage höher), nicht
  fremde neue Linien. Gemessen als **Einprägsamkeit** (kehrt der Rhythmus wieder? gehören die Melodien der Variationen zum
  selben Motiv?) und **Kontur** (keine wilden Sprünge über die Quinte – ein solcher Sprung wird eine Oktave zum Vorgänger hin
  geklappt, derselbe Ton, nur nah).
- **Nie zwei Leadstimmen zugleich dicht im selben Register:** spielen Melodie und Stab/Arpeggio beide dicht in derselben Lage,
  tritt der Stab zurück.
- **Bass:** sitzt mit der Kick (der Bass macht ihr Platz, Pumpen am Anschlag), folgt den Grundtönen mit den Figuren des
  Stils, ist **trocken und mittig** (kein Hall, kein Echo auf dem Sub, Mono) und **voll**: Sub plus etwas Sättigung, damit er
  auch auf kleinen Boxen zu hören ist.
- **Synth-Melodien und -Akkorde klingen breit** (Unisono/Verstimmung, „Fett“); Hall und Echo liegen auf Melodie, Akkorden
  und Effekten, nie auf Kick und Sub.

## Für alle Stile: Der Bass-Bogen (ab 1.67)

**Die Handschrift des Stils geht vor (ab 1.69).** Jede Familie hat Stufen, die sie nicht bekommt (`bassbogen.STUFEN_TABU`):
Synthwave und Darkwave kein „rollend“, „treibend“, „Triolen“, „trocken“ oder „knapp“ – dort sitzt der Bass auf dem Raster und
dazwischen liegt nichts; die ruhigen Stile kein „trocken“ und „knapp“ – dort soll er lang und warm klingen, und wo ein Ton
schon vor dem Bogen stand, behält er mindestens seine alte Länge (nie aber so lang, dass er in die nächste tragende Kick
klingt). Eine verbotene Stufe wird durch die nächstmildere ersetzt, nicht weggelassen.

Bei Psy ist der **Bass die eigentliche Hauptstimme**, nicht die Melodie. Bis 1.65 hatte ein Wurf trotzdem nur eine
Bassfigur: die Variationen bekamen kleine Abwandlungen (eine Wendung am Taktende, Oktavsprünge, im Intro jeder zweite Ton),
aber welche Sechzehntel besetzt sind und wie lang die Töne klingen, war vom Intro bis zum Outro dasselbe.

Seit 1.67 bekommt der Bass denselben Bogen über das ganze Lied, den die Melodie seit 1.44 hat (`bassbogen.py`):

- **Eine Bogen-Form je Wurf**, gewürfelt aus dem Vorrat der Stil-Familie und in der Wurfkarte benannt: *Sog von unten ·
  Zwei Herzen · Treppe · Pumpe · Maschine · Welle · Triolen-Sog*. Der Track-Charakter zieht mit (`bass_bogen`:
  „Maschinenraum“ will eine Figur, die steht, „Erzähler“ und „Gewitter“ eine, die sich entwickelt).
- **Je Stelle im Lied eine Stufe der Figur:** knapp · mit Lücke · atmend · voll · trocken · gezogen · rollend · treibend ·
  mit Oktaven · mit Wendung · Triolen · weg. Die Stufen ändern die Figur selbst – welche Sechzehntel besetzt sind, welche
  Stufen der Tonleiter, wie lang die Töne sind –, nicht nur die Lautstärke. „Mit Lücke“ macht aus „K–BBB“ ein „K–B B“;
  „knapp“ lässt bei einer rollenden Figur jede zweite Viertel ganz weg (die Rolle bleibt eine Rolle); „Triolen“ schiebt die
  Rollentöne auf das Triolen-Raster (Versatz ±33 % eines Sechzehntels) – der Triolen-Bass des Hi-Tech.
- **Der zweite Durchlauf klingt anders als der erste:** Haupt 2/3 und Voll 2/3 bekommen ausdrücklich andere Stufen als
  Haupt und Voll.
- **Je Teil eine eigene Filterfahrt des Basses** (die Regie legt sie live auf Spur 4, wie den Verlauf der Melodie auf
  Spur 5): Intro auf, Aufbau weiter auf mit Resonanz, Drop als langsame Welle, Breakdown und Outro zu. Bei Dark Psy und
  Hi-Tech ganz, bei den ruhigen Stilen flach; sie dreht den Bass nie ganz zu.
- **Die Kick behält ihren Platz:** kein Basston sitzt auf einem tragenden Kick-Schlag, und keiner klingt noch, wenn die
  nächste Viertel-Kick kommt. Seitenkette, Pegel und Filter rührt der Bogen nicht an – er schreibt nur Noten.
- **Die Handschrift des Stils geht vor:** verletzt der Bogen eine Bass-Pflicht oder ein Bass-Verbot (oben in diesem Dokument
  und in `genres.py`), werden die kühnsten Stellen der Reihe nach zurückgenommen, bis sie wieder stimmt. Wo ein Stil die
  Zahl der Rollentöne nach oben begrenzt (Psy-Bounce: K–B–B), wächst die Figur über Oktaven statt über mehr Töne.
- **Dub bleibt außen vor:** dort ist der Bass Ton für Ton ein Riddim aus der Sammlung, und seine Entwicklung macht der
  Dub-Mischer.

## Für alle Stile: Die Textur-Schicht (ab 1.67)

Was Dark Psy „tief“ macht, ist eine Schicht unter und zwischen den Stimmen, die **nie stehen bleibt**: Rauschen,
Granulares, Atmosphäre, rückwärts laufende Reste, langsam wandernde Resonanzen. Flächen (Spur 7) und Effekte (Spur 8) gab
es schon – aber die spielen Muster und wiederholen sich alle zwei Takte.

- **Sie wiederholt sich nicht.** Über acht Minuten gleicht kein Abschnitt einem früheren: ihre Bewegung ist eine Summe von
  Schwingungen, deren Dauern paarweise in keinem einfachen Verhältnis stehen (23 bis 307 Sekunden, je Wurf gewürfelt und
  noch einmal um einen krummen Faktor gedehnt). Gerechnet wird sie in `textur.py`, viermal je Sekunde von der Regie
  geschickt – gleiche Saat, gleiche Schicht.
- **Sie ist leise und trägt nicht den Takt:** höchstens rund 30 dB unter der Summe, Hochpass bei 170–260 Hz je Stil-Familie
  (unten gehört der Platz Kick und Bass). Lautheit und Platz im Spektrum kommen aus `schliff.py`; angehoben wird sie nie.
- **Je Stil verschieden stark:** Dark Psy, Psycore und Hi-Tech viel · Psytrance, Dub-Techno und Downtempo mittel · Techno,
  Tekk und Hardtekk wenig. Die ruhigen Stile bekommen eine andere Art – weich und langsam („weit“) statt körnig und
  wandernd („fein“).
- **Der Charakter zieht mit** (`textur`): „Katakombe“ und „Sog“ bekommen viel davon, „Maschinenraum“ und „Fieber“ fast
  nichts – aber nur zu vier Zehnteln, damit der Stil die Hauptsache bleibt.
- **Im Break deutlicher als im Drop.**
- **Wo sie sitzt:** als eigener Weg im Klang-Kern (`engine.c`, `tm_textur`). Eine neunte Spur geht nicht (acht
  Nummern-Tasten, acht Bits je Stumm-Maske, Projekt-Format), die neunte unsichtbare Stimme gehört der zweiten Stimme – und
  beide wären Schritt-Stimmen, die sich alle paar Takte wiederholen. Genau das soll die Schicht nicht.

## Melodien (ab 1.29): die Melodie-Engine

Vorher klangen die Leads – besonders über dem rollenden Psy-Bass – oft wahllos: jede fünfte Note hatte keinen Grund (kein Akkordton, kein
Durchgang), auf Schlag 1 und 3 lag nur in 70–85 % ein Akkordton, im Psycore saß jede fünfte Note einzeln auf einer Nebennote des Basses,
und die Variationen spielten fremde neue Linien statt des Hooks (das Haupt-Motiv war nur in 30–55 % der Variationen zu erkennen). Ein
Grund lag im Kern: die Melodie wurde mit dem Akkord parallel verschoben und dann auf die Leiter abgerundet – aus der Terz über einem
Dur-Akkord wurde so eine Sekunde gegen den Bass. Die Melodie-Engine (`melodie.py`, gerufen von `generator.erzeugen`) setzt die
Melodie aller Variationen deshalb neu:

1. **Harmonischer Plan zuerst.** Grundton und Akkordfolge stehen, der Bass folgt ihnen. Psy, Techno und Acid spielen oft über einem
   Orgelpunkt (der Bass bleibt auf dem Grundton, die Melodie trägt die Bewegung); verminderte Akkorde kommen nicht vor. Die Melodie
   folgt den Akkorden **„in der Leiter“** (Spur-Wert *Folgt* = 3, im Kern `folge_diatonisch`): Terz bleibt Terz, Quinte bleibt
   Quinte – so steht auf jeder betonten Zählzeit ein Akkordton, egal welcher Akkord gerade liegt.
2. **Ein Motiv aus der Bibliothek** (Stufen relativ zur Tonart, je Stil 10–27 Motive) – die **Lead-Art** des Stils formt daraus die Linie.
3. **Phrasen über vier Takte.** Die Melodie-Spur ist 64 Schritte lang und läuft über zwei Durchläufe des Musters (A B A C, A A A C, A A' A C,
   Sequenz, Umkehrung): Takt 2 endet offen, Takt 4 kommt nach Hause; am Ende jeder Zwei-Takt-Hälfte bleibt ein Atemzug frei – dort
   antwortet der Bass (Ruf und Antwort).
4. **Spannungsbogen über die Liedform:** Intro nur ein, zwei lange Töne · Hauptteil nur der Ruf (Takt 1 und 3) · Drop („Voll“) der ganze
   Hook · „Voll 2“ eine andere Form desselben Hooks (manchmal die Antwort eine Oktave höher) · „Voll 3“ mit Durchgangstönen ·
   Breakdown gehalten (die Gerüsttöne des Hooks, lang und gebunden) · Aufbau steigend (der Anfang des Motivs viermal, jedes Mal eine
   Akkord-Sprosse höher) · Gipfel eine Lage höher oder dichter (Psycore: die Raserei) · Outro der Anfang und der Grundton.
5. **Jede Note hat einen Grund.** Auf den Vierteln Akkordtöne; dazwischen Durchgänge, Wechselnoten und Vorhalte, die sich im nächsten
   Ton um höchstens zwei Stufen auflösen; chromatische Nebennoten (Dark Psy) lösen sich im Halbton auf. Kein Halbton gegen den
   klingenden Bass auf einem Schlag (über jedem Akkord der Folge geprüft). Keine einzelne Note auf einem ungeraden Sechzehntel, auf dem
   der Bass eine Nebennote spielt – sie rückt aufs Achtel (über dem rollenden KBBB-Bass liegt die Lead zwischen den Bass-Akzenten oder
   bewusst unisono auf den Ankerpunkten). Kein Sprung über die Quinte außer der Oktave. Was keinen Grund hat, rückt auf den nächsten
   Akkordton.
6. **Klang passend zur Lead-Art** (nur Synth-Melodien, ohne dem Stil Pflicht oder Verbot zu nehmen): Acid-Riff mit Resonanz und
   Gleiten, Rolling-Arp kurz und gegatet, Ruf mit Pitchbend, Echo-Antwort als Pluck mit langem Echo, Gate-Pad als Quint-Fläche … Die
   Oktavlage wird so gewählt, dass die Melodie um ihre Ziel-Höhe liegt und mindestens eine Quinte über dem höchsten Bass-Ton bleibt;
   sie läuft über den Mastering-Bus „Musik“.

Messen: `python3 werkzeug/melodie_messen.py [Würfe je Stil]` (Akkordton auf Schlag 1/3 und auf allen Vierteln, Anteil begründeter
Noten, Halbton gegen den Bass, Groove-Bezug, Zufallstreffer zwischen den Bass-Tönen, Motiv-Wiederholung in der Phrase, Haupt-Motiv in
den Variationen, Register, Schluss). Der Test `tests/melodie_test.py` prüft das je Stil (≥ 90 % Akkordtöne auf den Vierteln, ≥ 95 %
begründete Noten, Groove-Bezug ≥ 95 %, Motiv kehrt in ≥ 50 % der Phrasen wieder, Haupt-Motiv in ≥ 40 % der Variationen, Halbton gegen
den Bass auf einem Schlag höchstens 1 % – Dark Psy darf reiben, gezählt, höchstens 5 %).

### Lead-Arten

| Lead-Art | was man hört |
|---|---|
| Rolling-Arp | gebrochene Akkorde in Sechzehnteln mit Gate – rollt mit dem Bass |
| Acid-Riff | 303-Riff mit Akzenten und Slides |
| Ruf | lange Rufe, die von unten hineingleiten (Pitchbend) |
| Oktav-Hook | Hook, der zwischen den Oktaven springt |
| Echo-Antwort | kurzer Ruf, das Echo antwortet in der Pause |
| Gate-Pad | gegatete Quint-Fläche in Sechzehnteln |
| Stab-Reibung | kurze, dunkle Stabs mit Pausen und Halbton-Reibung |
| Kletterer | chromatische Klettermotive |
| Rückwärts | Töne, die rückwärts anschwellen und hineingleiten |
| Raser | rasende Sechzehntel mit wandernden Akzenten um eine tragende Linie |
| Tragend | lange, singende Töne über dem schnellen Beat |
| Zwitscher | zwitschernde Mikro-Motive mit Wirbeln und Oktavsprüngen |
| Hypno | hypnotische Sequenz aus ein bis drei Tönen, der Filter wandert |
| Hupe | einprägsame Hupen-Hooks auf dem Offbeat |
| Lead-Hook | singbarer Lead-Hook |
| Melodica | sparsame Melodica-Phrasen mit viel Platz fürs Echo |
| Singend | gehaltene, singbare Linie |
| Glocken | luftige Glocken-Töne mit Echo |
| Synth-Arp | arpeggierte Akkorde |
| Synth-Hook | Lead mit Hook |
| Klage | fallende, klagende Linie |
| Kalt-Arp | kaltes Achtel-Arpeggio |
| Loop-Motiv | kurzes Motiv wie aus einer Platte geschnitten, das sich wiederholt |
| Trap-Glocke | Glocken-Figur in Achteln |
| Chip-Arp | Chip-Arpeggio |

### Lead-Arten je Stil

Gewürfelt nach Gewicht; die Bauarten Erzähler, Lauf, Arpeggio, Weite und Gesang wählen die passende Lead-Art. Spielt ein Instrument
(Aufnahme) die Melodie, bleiben die schnellen Figuren dem Synth.

Ab 1.59 hat jeder Stil mindestens **vier** Lead-Arten, die auch eine **Aufnahme** spielen kann (in den Würfel-Arten mit
Aufnahme – zusammen rund 84 % der Würfe – blieben in Dark Psy sonst nur drei übrig), und die Gewichte sind flacher. Neu als
„auch für Instrumente“ gelten **Kletterer** und **Hypno**: ein chromatisches Klettermotiv und eine Sequenz aus ein bis drei
Tönen kann jedes Instrument spielen. Dieselbe Lead-Art kommt nicht gleich wieder (×0,12 direkt danach, ×0,5 in den letzten
drei Würfen – Gedächtnis in `gedaechtnis.py`).

| Stil | Lead-Arten |
|---|---|
| Psytrance | Rolling-Arp (20) · Acid-Riff (16) · Oktav-Hook (16) · Ruf (14) · Echo-Antwort (14) · Tragend (10) · Gate-Pad (8) · Lead-Hook (8) |
| Psy-Bounce | Acid-Riff (24) · Oktav-Hook (22) · Echo-Antwort (18) · Hupe (14) · Rolling-Arp (14) · Lead-Hook (10) |
| Dark Psy | Stab-Reibung (22) · Kletterer (20) · Rückwärts (14) · Echo-Antwort (12) · Ruf (12) · Oktav-Hook (12) · Rolling-Arp (8) · Tragend (8) |
| Psycore | Raser (32) · Tragend (28) · Ruf (14) · Klage (14) · Oktav-Hook (10) |
| Hi-Tech | Zwitscher (38) · Oktav-Hook (20) · Echo-Antwort (16) · Lead-Hook (10) · Rolling-Arp (8) · Tragend (8) |
| Techno | Hypno (48) · Echo-Antwort (18) · Oktav-Hook (18) · Loop-Motiv (10) · Stab-Reibung (6) |
| Acid | Acid-Riff (74) · Hypno (18) · Oktav-Hook (8) |
| Tekk | Lead-Hook (34) · Hupe (30) · Oktav-Hook (22) · Echo-Antwort (8) · Glocken (6) |
| Hardtekk | Lead-Hook (40) · Hupe (34) · Oktav-Hook (16) · Echo-Antwort (10) |
| Ambient-Techno | Singend (32) · Glocken (32) · Echo-Antwort (18) · Tragend (10) · Hypno (8) |
| Downtempo | Singend (40) · Glocken (28) · Loop-Motiv (24) · Klage (8) |
| Dub | je nach Instrument – Melodica/Mundharmonika: Melodica (60) · Echo-Antwort (25) · Singend (15); Bläser: Bläsersatz (50) · Melodica (30) · Echo-Antwort (20); Flöte/Shehnai: Singend · Melodica · Echo-Antwort; Sitar/Kalimba/Handpan/Zither: Melodica · Echo-Antwort · Glocken |
| Dub-Techno | Glocken (32) · Singend (26) · Hypno (26) · Tragend (10) · Echo-Antwort (6) |
| Synthwave | Synth-Hook (46) · Synth-Arp (32) · Singend (12) · Glocken (10) |
| Darkwave | Klage (40) · Kalt-Arp (26) · Synth-Hook (18) · Singend (10) · Glocken (6) |
| Hip-Hop | Loop-Motiv (46) · Singend (18) · Trap-Glocke (18) · Glocken (10) · Klage (8) |
| Dubstep | Trap-Glocke (40) · Singend (40) · Loop-Motiv (12) · Klage (8) |
| Glitch-Hop | Chip-Arp (42) · Loop-Motiv (42) · Trap-Glocke (10) · Hupe (6) |

### Die Bibliothek (alle Motive eigen)

Alle Motive der Bibliothek sind für die Tekk-Maschine geschrieben (eigen, keine Melodie eines geschützten Songs). Sie stehen als
Stufen relativ zur Tonart in `melodie.py`; der Würfel überträgt sie in die Leiter des Tracks, formt sie zu Phrasen und wandelt sie ab.
**Ab 1.59 sind es 340 Motive** (vorher 130 plus 66 Haken): je Familie kam ein Dutzend neuer **Rhythmus-Gestalten** dazu, weil
der Vorrat an Gestalten klein war, obwohl die Zahl der Motive groß aussah – fast alle setzten auf der Eins ein und füllten
gleichmäßige Achtel oder Viertel. Neu je Familie: *Drei-drei-zwei* (3-3-2-Gruppen) · *Auftakt* · *punktiert* (lang–kurz) ·
*Nur das Und* (alles auf dem Offbeat) · *Pochen* (nur der Rhythmus auf einem Ton) · *Pendel* (zwei Töne über acht Takte) ·
*Loch in der Mitte* (ein Takt Pause) · *Bindung* (über die Taktgrenze gehalten) · *Verdichtung* (wachsende Dichte) ·
*Spiegel* (spiegelbildlicher Rhythmus) · *Zwei kurz eine lange* · *später Einsatz*. Dark Psy bekam zusätzlich acht lange und
singbare Haken (*Nebelbogen, Aus der Tiefe, Letzter Atem, Hohler Ruf, Finsterer Haken, Krähenruf, Schaukel im Dunkeln, Dunkle
Terzen*) – der Stil kannte bis 1.58 drei lange und keinen einzigen singbaren, darum hatten „Ruf“ und „Rolling-Arp“ dort nur
drei Motive zur Wahl.

- **psy** (Psytrance, Psy-Bounce, Hi-Tech): Rollende Anker (riff) · Kreisel (riff) · Gate-Treppe (riff) · Sog nach unten (riff) · Phrygische Wende (riff) · Offbeat-Stich (riff) · Wellenlauf (riff) · Oktavpendel (hook) · Hüpfer (hook) · Spiegel (hook) · Zwei-Takt-Frage (hook) · Leiter hinauf (hook) · Ruf und Echo (lang) · Weiter Bogen (lang) · Gate-Fläche (lang)
- **dark** (Dark Psy): Kletterer (chrom) · Stich und Pause (stab) · Tritonus-Schatten (chrom) · Fallende Chromatik (chrom) · Stabs (stab) · Dunkle Achse (stab) · Spinne (stab) · Abgrund (lang) · Ruf aus dem Nebel (lang) · Tritonus-Ruf (chrom) · Halbton-Pendel (stab) · Kriecher (chrom) · Schleicher (riff)
- **core** (Psycore, Dubstep): Fernes Licht (lang) · Sturz (lang) · Aufschrei (lang) · Trauerbogen (lang) · Klage hoch (lang) · Ostinato der Nacht (hook) · Glockenturm (hook) · Pfad (hook) · Zwielicht (lang) · Abstieg in Terzen (hook) · Wächter (lang) · Dämmerfall (lang)
- **hitech** (Hi-Tech, Glitch-Hop): Zwitscher (zwitscher) · Doppelpiep (zwitscher) · Piepser (zwitscher) · Tropfen (zwitscher) · Laser-Hüpfer (zwitscher) · Morse (zwitscher) · Kolibri (zwitscher) · Sprungfeder (zwitscher) · Funkenflug (zwitscher) · Glitzer (zwitscher) · Kreisel klein (zwitscher)
- **techno** (Techno, Dub-Techno): Ein Ton (hypno) · Zwei Töne (hypno) · Terz-Puls (hypno) · Quint-Kreis (hypno) · Moll-Haken (hypno) · Sekund-Reibung (hypno) · Drei auf acht (hypno) · Tiefer Puls (hypno) · Stufe (hook) · Bogen (hypno)
- **acid** (Acid): Säure (riff) · Gleiter (riff) · Gummiband (riff) · Quietscher (riff) · Sprung-Säure (riff) · Treiber (riff) · Wurm (riff) · Pfeife (riff) · Hacken (riff) · Zwei-Takt-Säure (riff) · Tropfende Säure (riff)
- **tekk** (Psy-Bounce, Tekk, Hardtekk): Hupe (hupe) · Hupe hoch (hupe) · Doppelhupe (hupe) · Rave-Fanfare (hook) · Ohrwurm (hook) · Treppe (hook) · Galopp-Hook (hook) · Schunkler (hook) · Fahnen (hook) · Kinderlied (hook) · Säge (hupe) · Stampfer (hupe)
- **ambient** (Ambient-Techno, Downtempo, Dub-Techno): Atem (lang) · Morgen (lang) · Wiegen (hook) · Glasperlen (glocke) · Tropfstein (glocke) · Schweben (lang) · Sehnsucht (lang) · Spieluhr (glocke) · Wellengang (hook) · Nebelhorn (lang) · Lichtung (lang) · Sternbild (glocke)
- **dub** (Dub): Ruf der Melodica (hook) · Antwort im Hall (hook) · Seufzer (lang) · Wanderer (hook) · Sonnenseite (hook) · Riddim-Pfiff (hook) · Klage am Hafen (lang) · Offbeat-Melodie (hook) · Echo-Sprung (hook) · Rocksteady (hook) · Bass-Echo (hook)
- **welle** (Synthwave, Darkwave): Nachtfahrt (hook) · Neon (hook) · Kassette (hook) · Horizont (lang) · Klage (lang) · Fallende Nacht (lang) · Kaltes Licht (arp) · Uhrwerk (arp) · Spiegelsaal (arp) · Sehnsucht 84 (hook) · Gewitter (lang) · Laufband (arp)
- **hiphop** (Downtempo, Hip-Hop, Dubstep, Glitch-Hop): Kiste (hook) · Staub (hook) · Rhodes-Gang (hook) · Glocke (glocke) · Glocke hoch (glocke) · Glocke tief (glocke) · Chip (arp) · Chip hoch (arp) · Loop-Seufzer (hook) · Sample-Haken (hook) · Nachtzug (hook) · Hüpfball (riff)

### Eingängigkeit (ab 1.40): Haken mit Gesicht, der beste von fünf, der Hook im ganzen Lied

Was die Melodien bis 1.39 weniger eingängig machte als produzierte Musik, zeigte sich beim Ansehen der Würfe: Töne und Harmonie
stimmten, aber der **Rhythmus hatte kein Gesicht** – viele Motive liefen in gleichmäßigen Achteln oder Vierteln über den Dreiklang,
manche Lead-Art dampfte ein Motiv auf einen Ton je Takt ein, und der Hook tauchte erst im Drop auf. Seit 1.40:

- **Messung** (`ohrwurm.py`): acht Werte von 0 bis 1 am Hook des vollen Teils – *Rhythmus kehrt wieder* · *Profil* (lang neben
  kurz, Vorgriff/Synkope, drei bis sechs Töne) · *Akkordtöne auf den Vierteln* · *Kontur* (Schritte und Terzen statt Sprünge) ·
  *Gipfel* (Umfang bis zur Dezime, ein seltener Höhepunkt) · *Atem* (Lücken gehören zum Hook) · *Form* (Takt 3 = Takt 1, Takt 2
  offen, Takt 4 zu Hause) · *Kopf* (die ersten Töne kehren wieder, gleich oder als Sequenz). Dazu über das Lied die *Wiederkehr*
  (in wie vielen Teilen der Hook zu erkennen ist). Die Soll-Werte für Dichte und Pausen richten sich nach der Lead-Art (lange
  Rufe, Sechzehntel-Figuren, Dub-Ruf mit Echo-Raum, Achtel-Hooks).
- **Auswahl:** die Engine würfelt je Track **fünf Kandidaten** (Motiv, Phrasen-Form, Spielweise), setzt jeden so, wie er im vollen
  Teil klänge, und nimmt den besten – fest je Saat. Ein kleines, je Saat festes Rauschen hält die Vielfalt (zwei fast gleich gute
  Hooks wechseln sich ab). Zitate bleiben, wie sie sind. Der Messwert steht im Projekt (`p["melodie"]["punkte"]`), auf dem Blatt
  des Tracks (Zeile „Melodie“, in Prozent) und im Bewertungs-Tagebuch (`eingaengig`) – so lässt sich die Messung an echten
  Urteilen eichen.
- **66 neue Haken** (alle eigen, siehe unten): der Rhythmus trägt die Erkennung – Tonwiederholung, lang–kurz, Vorgriff, Lücke;
  meist zwei Takte (Frage und Antwort) mit einem Höhepunkt. Über dem rollenden Psy-Bass liegen sie auf dem Achtel-Raster.
- **Rolling-Arp mit Takt-Gate:** das Gate läuft über einen ganzen Takt (drei-drei-zwei, Atemzug am Ende) statt viermal dasselbe
  Viertel – der Arp bekommt einen Rhythmus, den man wiedererkennt.
- **Der Hook im ganzen Lied:** das **Intro deutet ihn an** (leise, nur der Kopf, ein Takt von vieren – nur wo das Intro sonst keine
  Melodie hätte, höchstens vier Töne; nicht im Dub – dort gehört es dem Riddim –, nicht in Synthwave/Darkwave und ab 1.43 nicht in der Psy-Familie – dort wurde das Intro in einzelnen Würfen lauter als der Drop) · der **Breakdown** hält die tragenden Töne des Hooks **auf dessen
  Einsätzen** (vorher auf einer festen Form) · eine Figur fällt in jeder Variation gleich (dieselben Stabs fehlen, dieselben
  Zwitscher springen) · die tragende Linie atmet am Ende jeder Zwei-Takt-Hälfte ein Achtel (Psycore bleibt gebunden).
- **Messen:** `python3 werkzeug/ohrwurm_messen.py [Würfe] [--art Instrumente] [--repo ÄLTERER_STAND]`, Test `tests/ohrwurm_test.py`.

Die neuen Haken:

- **psy**: Fragezeichen (hook) · Sprungbrett (hook) · Dreiklang-Ruf (hook) · Wippe (hook) · Kette (riff) · Federball (riff) · Nachhall (riff) · Stolperstein (riff) · Leuchtturm (lang) · Steigflug (lang)
- **dark**: Morsezeichen (stab) · Klopfer (stab) · Hinkebein (stab) · Sog (chrom) · Krähe (chrom) · Unruhe (lang) · Schattenlauf (riff)
- **core**: Heimweh (lang) · Sternenwache (lang) · Nachtmarsch (hook) · Wiederkehr (lang) · Zwei Schwestern (hook)
- **hitech**: Specht (zwitscher) · Echo-Piep (zwitscher) · Kuckuck (zwitscher) · Robotergruß (zwitscher) · Grille (zwitscher)
- **techno**: Tresillo (hypno) · Anklopfen (hypno) · Nachtschicht (hypno) · Zahnrad (hypno) · Fließband (hypno) · Signal (hook)
- **acid**: Zange (riff) · Blubber (riff) · Schraube (riff) · Kaugummi (riff) · Zwickmühle (riff)
- **tekk**: Kirmes (hook) · Mitsing (hook) · Wecker (hook) · Hopser (hook) · Schlachtruf (hook) · Tröte (hupe) · Feierabend (hupe)
- **ambient**: Zugvögel (lang) · Heimkehr (lang) · Federleicht (hook) · Kreise im Wasser (hook) · Tautropfen (glocke) · Windspiel (glocke) · Leuchtkäfer (glocke)
- **dub**: Kingston-Gruß (hook) · Schaukel (hook) · Hafenlicht (hook) · Abendruf (lang) · Zwei Schritte (hook)
- **welle**: Lichterkette (hook) · Polaroid (hook) · Pulsar (arp) · Mitternacht (lang)
- **hiphop**: Kopfnicker (hook) · Plattenkiste (hook) · Eiszapfen (glocke) · Münzschacht (arp) · Wackelkontakt (riff)

**Was die Zahl nicht kann:** sie misst Handwerk (Wiederholung, Gestalt, Auflösung), nicht ob eine Melodie berührt. Sie hebt den
Durchschnitt und sortiert Belangloses aus. Warum es darüber hinaus Grenzen gibt, steht in der ANLEITUNG („Neu in Version 1.40“).

### Melodie-Bögen (ab 1.44): die Melodie über 8 oder 16 Takte, zweite Stimme

Die bekannte Grenze der Melodie-Engine war „vier Takte, dann von vorn“ und „eine Stimme“. Seit 1.44 gibt es eine zweite
**Spielmethode „Bögen“** (`bogen.py`) und eine optionale **zweite Stimme** (`zweit.py`). Beide sind der letzte Schritt des
Würfels und ändern am Track sonst nichts: „Kurz (4 Takte)“ bleibt Note für Note das Verhalten von 1.43, dieselbe Saat gibt in
beiden Methoden denselben Track – nur die Gestaltung der Melodie unterscheidet sich.

**Wie ein Bogen entsteht.** Aus der Phrase P einer Variation (vier Takte, so wie „Kurz“ sie spielt) werden zwei oder vier
Phrasen: *offen* (letzter Ton auf Quinte/Sekunde – die Frage) · *zu* (Grundton – die Antwort) · *Sprosse* (Töne eine oder zwei
Akkord-Sprossen höher: Sequenz) · *dicht* (Durchgangstöne) · *dünn* (nur die Gerüsttöne, lang) · *Kopf* (nur der Anfang) ·
*Ruf* (zwei Takte Ruf, zwei Takte Antwort). Veränderte Phrasen laufen durch dieselben Regeln wie jede Melodie (Akkordtöne auf
den Schlägen, keine Reibung am Bass); danach bekommt der Bogen **einen** höchsten Ton, Atempausen und seinen Lautstärke-Verlauf.
Fünf Ausformungen je Wurf, die beste nach `ohrwurm.bogen_werte` (Handwerk je Phrase 30 % · Wiederkehr des Hooks 22 % ·
Höhepunkt 16 % · Periode 12 % · Atem 10 % · Verlauf 10 %).

| Form | Phrasen (P = die kurze Phrase) | Höhepunkt |
|---|---|---|
| **Welle** | P leise · zweite Hälfte höher, offen · alles eine Sprosse höher · Gerüsttöne, schließt | Takt 11 von 16 |
| **Aufstieg** | Gerüsttöne, offen · P · eine Sprosse höher, offen · Anfang höher, schließt | Takt 14 |
| **Gipfel und Abstieg** | P · verdichtet, offen · zwei Sprossen höher, dann fallend · Gerüsttöne, schließt | Takt 10 |
| **Antwort im Drop** | Intro/Breakdown/Groove: nur der Kopf des Hooks, offen – im Drop: P schließt · höher, offen · höher · P schließt | Takt 11 |
| **Atem** | P · nur sein erster Takt (Echo), dann Stille · höher, offen · Gerüsttöne, schließt | Takt 11 |
| **Ruf und Echo** | P · sein Kopf eine Oktave tiefer, leise · Anfang höher · Kopf, schließt | Takt 10 |
| **Schichtung** (Psy) | nur Takt 1 und 3 · P · verdichtet, Schluss höher · P schließt | Takt 11 |
| **Lead-Verlauf** (Psy) | P · zweite Hälfte höher, offen · alles höher · P schließt | Takt 11 |
| **Sog** | P offen · P · verdichtet, offen · Anfang höher, schließt (8 Takte: offen · verdichtet, schließt) | Takt 12 bzw. 6 |
| **Frage und Antwort** | P offen · P schließt | Takt 6 von 8 |
| **Steigerung** | P · Anfang höher und verdichtet, schließt | Takt 6 |
| **Treppe** | P offen · Anfang eine/zwei Sprossen höher, schließt | Takt 5 |
| **Ruf und Antwort** | Ruf (Takt 1–2 des Hooks) + Antwort eine Oktave tiefer · Ruf höher + der Schluss des Hooks | Takt 5 |
| **Doppelruf** | Ruf · Ruf höher, offen · lange Antwort: Schluss des Hooks, dann Gerüsttöne | Takt 3 |

Ruhige Teile (Intro, Breakdown, Groove) bleiben offen: P · höher, offen (bzw. bei 16 Takten: offen · Kopf · höher, offen ·
ein langer Spannungston). Die Regie führt Filter (±0,05 mal Stil-Stärke), Pegel (höchstens ±0,4 dB) und Hall der Melodie über
den Bogen mit.

| Stil | Takte | Atempause | Formen (Gewicht) | zweite Stimme (Gewicht) |
|---|---|---|---|---|
| Tekk | 8 | 4/16 | Frage und Antwort 30 · Steigerung 30 · Treppe 25 · Welle 15 | Schatten 35 · Antwort 35 · Parallele 30 |
| Hardtekk | 8 | 4/16 | Frage und Antwort 30 · Steigerung 30 · Treppe 25 · Welle 15 | Schatten 40 · Antwort 40 · Parallele 20 |
| Techno | 8 | 3/16 | Frage und Antwort 35 · Steigerung 35 · Treppe 15 · Welle 15 | Schatten 40 · Bordun 30 · Antwort 30 |
| Acid | 8 | 2/16 | Frage und Antwort 30 · Steigerung 30 · Treppe 25 · Welle 15 | Schatten 40 · Antwort 35 · Bordun 25 |
| Psy-Bounce | 8 | 3/16 | Schichtung 30 · Lead-Verlauf 35 · Sog 20 · Gipfel und Abstieg 15 | Schatten 40 · Antwort 35 · Gegenstimme 25 |
| Ambient-Techno | 16 | 10/16 | Welle 28 · Aufstieg 18 · Gipfel und Abstieg 22 · Antwort im Drop 16 · Atem 16 | Bordun 30 · Gegenstimme 30 · Antwort 20 · Umspielung 20 |
| Psytrance | 16 oder 8 | 3/16 | Schichtung 30 · Lead-Verlauf 35 · Sog 20 · Gipfel und Abstieg 15 | Gegenstimme 35 · Schatten 30 · Antwort 20 · Umspielung 15 |
| Dark Psy | 16 oder 8 | 3/16 | Schichtung 30 · Lead-Verlauf 35 · Sog 20 · Gipfel und Abstieg 15 | Bordun 35 · Gegenstimme 35 · Schatten 30 |
| Hi-Tech | 8 oder 16 | 2/16 | Schichtung 30 · Lead-Verlauf 35 · Sog 20 · Gipfel und Abstieg 15 | Schatten 40 · Antwort 40 · Bordun 20 |
| Psycore | 16 oder 8 | 2/16 | Lead-Verlauf 40 · Gipfel und Abstieg 25 · Schichtung 20 · Sog 15 | Gegenstimme 40 · Bordun 30 · Schatten 30 |
| Downtempo | 16 | 8/16 | Welle 28 · Aufstieg 18 · Gipfel und Abstieg 22 · Antwort im Drop 16 · Atem 16 | Antwort 30 · Parallele 25 · Gegenstimme 25 · Umspielung 20 |
| Dub | 16 | 12/16 | Ruf und Echo 35 · Atem 30 · Welle 20 · Antwort im Drop 15 | Antwort 45 · Bordun 20 · Schatten 20 · Parallele 15 |
| Dub-Techno | 16 | 10/16 | Atem 30 · Welle 30 · Gipfel und Abstieg 20 · Aufstieg 20 | Bordun 35 · Gegenstimme 35 · Schatten 30 |
| Synthwave | 16 | 6/16 | Welle 28 · Aufstieg 18 · Gipfel und Abstieg 22 · Antwort im Drop 16 · Atem 16 | Parallele 30 · Umspielung 30 · Gegenstimme 20 · Schatten 20 |
| Darkwave | 16 | 6/16 | Welle 28 · Aufstieg 18 · Gipfel und Abstieg 22 · Antwort im Drop 16 · Atem 16 | Umspielung 30 · Gegenstimme 30 · Schatten 25 · Parallele 15 |
| Hip-Hop | 8 | 6/16 | Ruf und Antwort 45 · Doppelruf 25 · Ruf und Echo 30 | Antwort 45 · Schatten 25 · Parallele 15 · Gegenstimme 15 |
| Dubstep | 8 | 6/16 | Ruf und Antwort 45 · Doppelruf 25 · Ruf und Echo 30 | Antwort 45 · Schatten 30 · Gegenstimme 25 |
| Glitch-Hop | 8 | 4/16 | Ruf und Antwort 45 · Doppelruf 25 · Ruf und Echo 30 | Antwort 45 · Schatten 30 · Gegenstimme 25 |

**Zweite Stimme** – Arten: *Antwort* (füllt die Pausen des Hooks, löst auf) · *Parallele* (Terz/Sexte in der Leiter, nie in
der Psy-Familie) · *Gegenstimme* (lange Töne in Gegenbewegung) · *Schatten* (tragende Töne eine Oktave tiefer) · *Bordun*
(Orgelpunkt auf dem Grundton der Tonart, folgt den Akkorden nicht) · *Umspielung* (gebrochene Akkordtöne auf den „Und“).
Regeln, die ein Test an jeder Linie prüft: immer mindestens eine kleine Terz unter dem klingenden Melodieton oder in seiner
Pause (keine Stimmkreuzung), auf den schweren Zeiten keine Sekunde gegen die Melodie und kein Halbton gegen den Bass, nie
Akzente. Trägt die gewürfelte Art beim Hook nichts (Antwort ohne Pausen), kommt die nächste des Stils.

**Technik.** Der Kern (engine.c) kann je Variation eine *Langspur* für die Melodie spielen (bis 256 Schritte; sie überlagert
die Melodie-Spur, das Muster bleibt) und hat eine neunte, unsichtbare Stimme für die zweite Stimme: sie leiht sich die Regler
der Melodie-Spur (Synth: andere Welle, Aufnahme: dieselbe, dunkler) oder – wenn Melodie und Akkord-Spur beide Synths sind – für
Gegenstimme, Bordun und Umspielung die der Akkord-Spur als Einzelton; eigener Pegel, eigene Seite (±0,3), eigener Filter,
Hochpass ab 140 Hz. Eine neunte Spur im Projekt ging nicht (acht Nummern-Tasten, acht Bits je Stumm-Maske, Projekt-Format).
Umschalten merkt der Kern vor und übernimmt es am Phrasenende. **Mischung** (`schliff.zweit_pegel`): Ziel 6–7 dB unter der
Melodie; der Ausgleich je Art und Klang (Synth/Aufnahme/Akkord-Spur, Säge ⇄ Rechteck) kommt aus dem Mess-Abgleich, der die
zweite Stimme eigens zählt (`p_zweit`, `a_zweit`).

**Was bleibt.** Die Akkordfolge ist in beiden Methoden dieselbe – der Bogen entwickelt die Melodie, nicht die Harmonie. Ein
Bogen ist nie länger als der kürzeste Liedteil seiner Variation. Aufbauten und Outro haben keinen Bogen.

### Zitat-Würfe: gemeinfreie Melodien

Selten (etwa jeder 25. Wurf) wird der Hook eine Abwandlung einer gemeinfreien Melodie – übertragen in die Leiter des
Tracks (aus Moll wird Phrygisch, Dorisch …), gespielt in der Lead-Art des Stils, über einem Orgelpunkt (die Vorlage bringt ihre eigene
Bewegung mit). Chromatische Töne der Vorlage bleiben, ihre Töne werden nicht „gerichtet“. Nur Volkslieder, Kirchengesang und Klassik
lange vor 1929 – keine Melodien geschützter Songs. Im Projekt steht unter `p["melodie"]["zitat"]`, woher der Hook stammt.

| Melodie | Herkunft | Familien |
|---|---|---|
| In der Halle des Bergkönigs | Edvard Grieg, Peer Gynt (1875) | psy, dark, core, hitech, acid, tekk, hiphop |
| Dies irae | gregorianische Sequenz (13. Jahrhundert) | dark, core, techno, welle, hiphop, ambient |
| Toccata d-Moll | Johann Sebastian Bach, Toccata und Fuge BWV 565 (um 1705) | psy, dark, core, techno |
| Korobeiniki | russisches Volkslied (1861) | tekk, hitech, psy, acid, hiphop |
| Für Elise | Ludwig van Beethoven, Bagatelle WoO 59 (1810) | welle, hiphop, ambient |
| Ode an die Freude | Ludwig van Beethoven, 9. Sinfonie (1824) | welle, hiphop, tekk |
| Kanon in D | Johann Pachelbel (um 1680) | welle, ambient |
| Greensleeves | englisches Volkslied (16. Jahrhundert) | dub, ambient, hiphop |
| Gymnopédie Nr. 1 | Erik Satie (1888) | ambient |
| Kleine Fuge g-Moll | Johann Sebastian Bach, BWV 578 (um 1707) | psy, techno, acid |
| Trauermarsch | Frédéric Chopin, Sonate b-Moll op. 35 (1839) | core, dark, welle, hiphop |
| Mondschein-Arpeggio | Ludwig van Beethoven, Sonate op. 27 Nr. 2 (1801) | welle |
| Schwanensee | Pjotr Tschaikowski (1876) | welle, core |
| Hava Nagila | chassidische Volksweise | dark, hitech, psy |
| Drunken Sailor | Seemannslied (traditionell) | tekk, dub, psy |
| Bruder Jakob | Volkslied (18. Jahrhundert) | hiphop, dub, ambient |
| Sakura Sakura | japanisches Volkslied | ambient, dark, hitech, psy |

## Tekk

- **Tempo** 166–176 BPM · **Mastering** `Druck`
- **Pflicht:** gerade Kick, die **hüpft** (Vorschläge zwischen den Vierteln: Hüpfer, Stolperer, Doppelschlag) · Off-Beat-Bass,
  der mit der Kick springt · ein rauer, hüpfender Lead (Rechteck, wenig Resonanz)
- **Verbote:** Swing · Psy-Effekt · rollender Psy-Bass · Halbtakt-Snare (keine Bauart „Halbzeit“)
- **Bauarten:** Familie „tekk“ ohne Halbzeit · **Ketten:** Bogen, Kaltstart, Zwei Gipfel, Wellen, Langer Anlauf, Tür ins Haus
- **Übergänge:** Aufbau, Bass-Tausch, Morphen, Wirbel
- **Mischung · Raum · Breite · Timing (ab 1.39):** laut und dicht – die Kick trägt, Bass und Lead stehen dicht dahinter, die Hats klar darüber. Kurzer, trockener Raum, damit bei 170 BPM nichts verschmiert. *Pegel gegen die Kick (dB):* Snare −6,5 · Hats −13,0 · Bass −3,0 · Melodie −4,5 · Akkorde/Fläche −8,5. *Raum:* Vorverzögerung 10 ms, Hochpass 260 Hz, Ducking 50 %, Dämpfung 45 %, Hats 5 % im Raum. *Breite:* Hats/Percussion 30 %, Fläche/Akkorde 40 %, Effekte 50 % – Kick, Bass mittig, Snare und Melodie fast. *Timing:* fast starr – Snare, Hats, Percussion bis 0,6 ms später.

## Hardtekk

- **Tempo** 180–192 BPM · **Mastering** `Hart`
- **Pflicht:** die Kick **stampft gerade** und ist **verzerrt** · Clap auf Zwei und Vier · Off-Beat-Bass · Hats in Sechzehnteln ·
  eine Lead-Figur, die sich wiederholt
- **Verbote:** Swing · Psy-Effekt · hüpfende Kick wie im Tekk · rollender Psy-Bass · Bauarten Halbzeit und Bruch
- **Übergänge:** Aufbau, Wirbel, Bass-Tausch
- **Mischung · Raum · Breite · Timing (ab 1.39):** noch dichter: die verzerrte Kick vorn, die Lead-Figur fast gleichauf. Sehr trockener Raum mit starkem Ducking – nichts hängt zwischen den Schlägen. *Pegel gegen die Kick (dB):* Snare −5,0 · Hats −12,0 · Bass −2,0 · Melodie −4,5 · Akkorde/Fläche −7,5. *Raum:* Vorverzögerung 8 ms, Hochpass 300 Hz, Ducking 60 %, Dämpfung 45 %, Hats 4 % im Raum. *Breite:* Hats/Percussion 25 %, Fläche/Akkorde 35 %, Effekte 50 % – Kick, Bass mittig, Snare und Melodie fast. *Timing:* maschinell straff (nur der Anschlag lebt) – Snare, Hats, Percussion bis 0,3 ms später.

## Techno

- **Tempo** 128–136 BPM · **Mastering** `Druck`
- **Pflicht:** gerade Kick · Clap/Snare auf Zwei und Vier · offene Hat auf dem „und“ · **tiefer Off-Beat-Bass, der nachklingt**
- **Geschärft in 1.41:** Bass 1 dB zurück, Hats/Percussion/Snare 0,5–1 dB und Melodie/Stab 1 dB vor – der Anteil unter 200 Hz fällt von rund 82 auf 80 %; mehr wäre ein Eingriff in den Charakter (die Kick trägt allein die halbe Mischung).
  („Rumpeln“) · eine kurze, trockene **Sequenz** (wenig Resonanz) statt Acid-Linie, Stabs mit Echo
- **Verbote:** Psy-Effekt · rollender Bass · **gleitende Töne** (das ist Acid)
- **Übergänge:** Filter-Tunnel, Morphen, Staffel
- **Mischung · Raum · Breite · Timing (ab 1.39):** dunkel und hypnotisch – der Bass fast so laut wie die Kick, die Höhen zurückgenommen. Mittelgroßer, dunkler Raum auf Clap, Sequenz und Akkorden. *Pegel gegen die Kick (dB):* Snare −7,0 · Hats −12,5 · Bass −3,3 · Melodie −3,8 · Akkorde/Fläche −7,5. *Raum:* Vorverzögerung 16 ms, Hochpass 230 Hz, Ducking 50 %, Dämpfung 50 %, Hats 7 % im Raum. *Breite:* Hats/Percussion 35 %, Fläche/Akkorde 45 %, Effekte 55 % – Kick, Bass mittig, Snare und Melodie fast. *Timing:* fast starr – Snare, Hats, Percussion bis 1,0 ms später.

## Acid

- **Tempo** 136–144 BPM · **Mastering** `Druck`
- **Pflicht:** **die 303-Linie** – ein Synth mit viel Resonanz, Akzenten und gebundenen, gleitenden Tönen, in jedem Wurf. Würfel-Arten
  wie „Instrumente“ legen ihr Instrument auf die Akkord-Spur, nie an die Stelle der 303 · Hats in Sechzehnteln
- **Verbote:** ein Instrument statt der 303 · Psy-Effekt · rollender Psy-Bass
- **Übergänge:** Filter-Tunnel, Wechselspiel, Wurzel
- **Mischung · Raum · Breite · Timing (ab 1.39):** die 303 ist der Star: vorn, mittig, fast trocken (vorher lag sie gut 3 dB zu tief); der Bass tritt hinter sie. Eine reine Sub-Kick bekommt Obertöne und einen kürzeren Ausklang. *Pegel gegen die Kick (dB):* Snare −7,5 · Hats −13,5 · Bass −4,5 · Melodie −4,0 · Akkorde/Fläche −10,5. *Raum:* Vorverzögerung 12 ms, Hochpass 250 Hz, Ducking 45 %, Dämpfung 40 %, Hats 6 % im Raum. *Breite:* Hats/Percussion 30 %, Fläche/Akkorde 35 %, Effekte 50 % – Kick, Bass mittig, Snare und Melodie fast. *Timing:* fast starr – Snare, Hats, Percussion bis 1,0 ms später.

## Psy-Bounce

- **Tempo** 146–152 BPM · **Mastering** `Druck`
- **Pflicht:** der **Bounce-Bass K–B–B**: nach jeder Kick eine Lücke, dann zwei Bass-Sechzehntel, das zweite oft eine Oktave
  höher · **Psy-Effekt** (Phaser/Flanger) auf Linie und Akkorden – auch wenn ein Instrument spielt
- **Verbote:** Swing · der volle KBBB-Rollbass (das ist Psytrance) · Bauart Halbzeit
- **Übergänge:** Aufbau, Bass-Tausch, Morphen
- **Mischung · Raum · Breite · Timing (ab 1.39):** Kick und hüpfender Bass trocken und mittig, Lead und Psy-Effekt im Raum; Bass und Lead je gut 1,5 dB weiter vorn als bisher. *Pegel gegen die Kick (dB):* Snare −7,5 · Hats −13,5 · Bass −3,2 · Melodie −5,0 · Akkorde/Fläche −10,0. *Raum:* Vorverzögerung 14 ms, Hochpass 300 Hz, Ducking 55 %, Dämpfung 35 %, Hats 5 % im Raum. *Breite:* Hats/Percussion 35 %, Fläche/Akkorde 50 %, Effekte 60 % – Kick, Bass mittig, Snare und Melodie fast. *Timing:* maschinell straff (nur der Anschlag lebt) – Snare, Hats, Percussion bis 0,3 ms später.

## Ambient-Techno

- **Tempo** 112–124 BPM · **Mastering** `Weit`
- **Pflicht:** weiche gerade Kick · **Flächen, die lang liegen** (auch Würfel-Arten bringen nur lange Flächen) · ein weiches
- **Geschärft in 1.41:** eine Aufnahme als Fläche steht 6 dB, eine als Melodie 2 dB weiter vorn (in den Instrument-Arten bestand die Mischung sonst aus Kick und Sub); Flächen liegen immer lang (keine kurz angerissenen Aufnahmen); das Intro deutet den Hook an.
  Instrument statt Acid
- **Verbote:** Psy-Effekt · Acid-Linie · Zerre · Bauarten Halbzeit, Bruch, Versetzt
- **Übergänge:** Abbau, Kaskade, lange Blenden
- **Mischung · Raum · Breite · Timing (ab 1.39):** breit und dynamisch – Flächen und Raum tragen, die Kick ist weich und nicht mehr als ein Viertel der Mischung, die Melodie klar hörbar (vorher 18 dB unter der Kick). Großer Raum mit langer Vorverzögerung; der Mono-Wächter hält die Summe mono-fest. *Pegel gegen die Kick (dB):* Snare −9,5 · Hats −15,5 · Bass −7,0 · Melodie −9,0 · Akkorde/Fläche −11,0. *Raum:* Vorverzögerung 32 ms, Hochpass 170 Hz, Ducking 25 %, Dämpfung 50 %, Hats 12 % im Raum. *Breite:* Hats/Percussion 30 %, Fläche/Akkorde 30 %, Effekte 40 % – Kick, Bass mittig, Snare und Melodie fast. *Timing:* leicht zurückgelehnt – Snare, Hats, Percussion bis 2,0 ms später.

## Psytrance

- **Tempo** 140–146 BPM · **Mastering** `Straff`
- **Pflicht:** **rollender KBBB-Bass** (drei Bass-Sechzehntel nach jeder Kick) · Psy-Effekt · Effekt-Schläge im Takt ·
  eher hell: Moll und Dorisch, auch Phrygisch – das Dunkle gehört dem Dark Psy
- **Verbote:** Swing · Halbtakt-Snare
- **Ketten:** Reise, Bogen, Langer Anlauf, Zwei Gipfel · **Übergänge:** Aufbau, Bass-Tausch, Vorbote
- **Mischung · Raum · Breite · Timing (ab 1.39):** straffer Sub (Kick und rollender Bass trocken, mittig, zusammen höchstens zwei Drittel der Energie) und Präsenz für Lead und Hats. Der Raum liegt nur auf Lead, Fläche und Effekten – mit hohem Hochpass und starkem Ducking, damit zwischen Kick und Bass nichts mulmt. *Pegel gegen die Kick (dB):* Snare −7,7 · Hats −10,5 · Bass −2,4 · Melodie −4,8 · Akkorde/Fläche −7,5. *Raum:* Vorverzögerung 20 ms, Hochpass 320 Hz, Ducking 60 %, Dämpfung 30 %, Hats 5 % im Raum. *Breite:* Hats/Percussion 35 %, Fläche/Akkorde 50 %, Effekte 60 % – Kick, Bass mittig, Snare und Melodie fast. *Timing:* maschinell straff (nur der Anschlag lebt) – Snare, Hats, Percussion bis 0,0 ms später.

## Dark Psy

- **Tempo** 150–164 BPM · **Mastering** `Straff`
- **Pflicht:** rollender KBBB-Bass · **dunkle Tonleiter** (Phrygisch, Harmonisch Moll, Phrygisch-Dominant, Doppelharmonisch,
  Lokrisch – auch „Verträumt“ bleibt darin; Moll und Dorisch gibt es hier ab 1.71 gar nicht mehr) ·
  Effekt-Schläge am Ende der Phrase, die Fläche reibt einen Halbton
- **Verbote:** Swing · Dur
- **Übergänge:** Bass-Tausch, Morphen, Wechselspiel
- **Effekt-Spur (ab 1.37):** Zen, Alien, Kreisch, Quetscher, Glitch, Tropfen, Blubber, Grollen, Zap – die schrillen (Alien,
  Kreisch, Kettensäge, Quetscher) mit halbem Gewicht, also etwa 23 % statt 45 % der Würfe; ruhige (Blubber, Tropfen, Zap) rund 45 %
- **Mischung · Raum · Breite · Timing (ab 1.39):** wie Psytrance, aber der Raum ist größer und dunkler, die Fläche steht tief hinten, die Effekte breit am Rand. *Pegel gegen die Kick (dB):* Snare −8,5 · Hats −12,5 · Bass −2,5 · Melodie −3,7 · Akkorde/Fläche −13,0. *Raum:* Vorverzögerung 26 ms, Hochpass 300 Hz, Ducking 55 %, Dämpfung 40 %, Hats 6 % im Raum. *Breite:* Hats/Percussion 35 %, Fläche/Akkorde 50 %, Effekte 60 % – Kick, Bass mittig, Snare und Melodie fast. *Timing:* maschinell straff (nur der Anschlag lebt) – Snare, Hats, Percussion bis 0,0 ms später.

## Hi-Tech

- **Tempo** 178–198 BPM · **Mastering** `Hart`
- **Pflicht:** **Snare auf den Off-Beats** · der zwitschernde Synth-Lead mit Wirbeln und Oktavsprüngen (bleibt immer der Synth) ·
- **Geschärft in 1.41:** Rolling-Arp seltener (8 statt 18 – zweimal schlecht bewertet), dafür mehr Zwitscher und Oktav-Hook.
  Psy-Effekt
- **Verbote:** Swing · Dur
- **Übergänge:** Wirbel, Morphen, Aufbau
- **Mischung · Raum · Breite · Timing (ab 1.39):** trocken, hell, schnell – der kürzeste Raum aller Stile; die zwitschernde Lead direkt hinter der Kick. *Pegel gegen die Kick (dB):* Snare −6,0 · Hats −10,5 · Bass −2,0 · Melodie −3,9 · Akkorde/Fläche −11,5. *Raum:* Vorverzögerung 8 ms, Hochpass 360 Hz, Ducking 60 %, Dämpfung 30 %, Hats 4 % im Raum. *Breite:* Hats/Percussion 30 %, Fläche/Akkorde 45 %, Effekte 60 % – Kick, Bass mittig, Snare und Melodie fast. *Timing:* maschinell straff (nur der Anschlag lebt) – Snare, Hats, Percussion bis 0,0 ms später.

## Psycore

- **Tempo** 200–228 BPM · **Mastering** `Straff`
- **Pflicht:** gerade Kick ohne Gnade · rollender Bass · Psy-Effekt · eine **tragende, ruhige Melodie** darüber; höchstens eine
  dichte Variation (der Gipfel)
- **Verbote:** Swing · Dur
- **Ketten:** Dauerdruck, Tür ins Haus, Zwei Gipfel · **Übergänge:** Wirbel, Wechselspiel
- **Effekt-Spur (ab 1.37):** Zen, Grollen, Kettensäge, Kreisch, Alien, Glitch und neu Blubber, Tropfen, Zap – die schrillen
  (Alien, Kreisch, Kettensäge) mit halbem Gewicht: etwa 19 % statt 53 % der Auswahl. Grund: in den Bewertungen vom
  10./11.12.2026 wurde 21-mal „klang raus“ gedrückt, fast nur auf diese Effekte. Dazu gilt für alle Stile: sind aus einer
  Unterfamilie („psy Alien“) drei oder mehr Klänge verbannt, kommt der Rest davon nur noch ein Viertel so oft
- **Synth-Melodie (ab 1.46):** dunkel und organisch statt Säge – oft das neue **Dreieck** mit leicht verstimmter Säge daneben
  („Tragend“ und „Ruf“: Filter 42–54 %, Resonanz 20–34 %, wenig Hüllkurven-Hub), nie mehr „hell + scharf“, nicht über C6.
  Gemessen an der Einzelstimme: Schwerpunkt 925 → 722 Hz, Anteil 2–5 kHz −12,6 → −16,6 dB, 5–10 kHz −21,9 → −28,6 dB.
  Dasselbe gilt sinngemäß für Dark Psy (718 → 593 Hz), Psytrance (927 → 631 Hz) und Hi-Tech (1140 → 679 Hz; der Zwitscher-Lead
  bleibt scharf, aber mit gedeckelter Resonanz-Spitze). Wer für die Aufgabe „Acid“ (so heißt die Melodie-Spur der Psy-Stile)
  alle Synth-Sorten verbannt, bekommt die Melodie als Aufnahme. Regler für alle Stile: „Synth-Helligkeit“ im Feinschliff
- **Mischung · Raum · Breite · Timing (ab 1.39):** unten rast der Beat trocken, darüber steht die tragende Melodie vorn (2 dB mehr als bisher) in einem dunklen Raum. *Pegel gegen die Kick (dB):* Snare −7,5 · Hats −12,5 · Bass −3,0 · Melodie −5,0 · Akkorde/Fläche −10,5. *Raum:* Vorverzögerung 18 ms, Hochpass 330 Hz, Ducking 60 %, Dämpfung 40 %, Hats 4 % im Raum. *Breite:* Hats/Percussion 30 %, Fläche/Akkorde 50 %, Effekte 60 % – Kick, Bass mittig, Snare und Melodie fast. *Timing:* maschinell straff (nur der Anschlag lebt) – Snare, Hats, Percussion bis 0,0 ms später.

## Downtempo

- **Tempo** 84–104 BPM · **Mastering** `Satt`
- **Pflicht:** Swing · Snare auf Zwei und Vier · satte Kick, warmer Bass, breite Fläche in zwei Schichten
- **Verbote:** Kick gerade durch · Psy-Effekt · Wobble · Bauart Halbzeit (die Snare auf der Drei gehört Dub und Dubstep)
- **Übergänge:** Abbau, Kaskade, Übergabe
- **Mischung · Raum · Breite · Timing (ab 1.39):** warm und satt – tiefer Bass, die Melodie deutlich vorn (vorher 14 dB unter der Kick), die zweite Flächen-Schicht hörbar statt nur gerechnet. Gedämpfter, mittelgroßer Raum. *Pegel gegen die Kick (dB):* Snare −6,5 · Hats −14,0 · Bass −3,5 · Melodie −7,5 · Akkorde/Fläche −13,0. *Raum:* Vorverzögerung 22 ms, Hochpass 170 Hz, Ducking 25 %, Dämpfung 55 %, Hats 10 % im Raum. *Breite:* Hats/Percussion 40 %, Fläche/Akkorde 55 %, Effekte 55 % – Kick, Bass mittig, Snare und Melodie fast. *Timing:* zurückgelehnt – Snare, Hats, Percussion bis 4,0 ms später.

## Dub

**Von Grund auf neu in Version 1.35** (`dub.py`): Riddims aus der Hand, vier Spielarten, das Mischpult als Dramaturgie.

**Was Dub ausmacht – die Analyse, nach der gebaut wurde**

- **Tempo:** Dub wird in Vierteln bei **124–150 BPM** gezählt (gefühlt halb so schnell: 62–75). Ein Takt hat 16 Schritte: Rim/Snare
  auf der **Drei**, der Skank auf **Zwei und Vier**, die Hats in Achteln mit betontem „und“. Roots-Platten (King Tubby, Lee Perry,
  Augustus Pablo) liegen meist bei 125–140, UK-Steppers (Jah Shaka, Iration Steppas, Alpha & Omega) bei 135–145, digitaler Dub
  etwas darüber, Ethno-/Psydub (Ott und Verwandte) im selben Feld mit Halbtakt-Gefühl.
- **Schlagzeug-Grammatik:** *One Drop* – Kick und Rim fallen zusammen auf die Drei, die Eins bleibt leer · *Rockers* – Kick auf Eins
  und Drei · *Steppers* – Kick auf jeder Viertel, Rim auf der Drei · *gebrochen* (Psydub) – Kick auf der Eins und synkopiert um die
  Drei. Leise Ghost-Notes auf der Rim, am Phrasenende der Timbale-Lauf; die Hat spielt Achtel mit betontem „und“, den Shuffle
  („ts – ts-t“), nur das „und“ oder die offene Hat auf Zwei und Vier („Flying Cymbal“).
- **Bass:** die Leitstimme. Ein **Riddim** ist eine feste, zweitaktige Figur: Grundton auf der Eins, Dreiklangstöne, Achtel und
  punktierte Achtel, Pausen (meist um die Drei), der zweite Takt antwortet dem ersten. Tief (Grundton 49–92 Hz), rund, ohne
  Klick, trocken und mittig.
- **Harmonik:** ein oder zwei Moll-Akkorde je zwei Takte – i–iv, i–VII, i–v, i–VI, phrygisch i–♭II – oder ein Orgelpunkt.
- **Skank und Bubble:** der Skank ist ein kurzer Akkord auf Zwei und Vier (Klavier und Orgel zusammen, Orgel, Gitarre), als
  „chk-a“ doppelt, bei Steppers auf jedem „und“; die Orgel-Bubble spielt links–rechts–links auf den Achteln dazwischen.
- **Melodie:** Melodica, Bläsersatz, Flöte, Mundharmonika – sparsam, mit Platz für das Echo.
- **Arrangement = Mix-Performance:** das Pult ist das Instrument. Spuren fallen heraus (Drum & Bass, Version ohne Kick), ein
  einzelner Schlag fliegt ins Bandecho (der letzte Skank, der letzte Melodieton, die Rim der letzten Drei), die Rim schlägt in den
  Federhall, die Rückkopplung steigt, der Tiefpass fährt – **am Ende einer Phrase von acht oder sechzehn Takten**, nie gestreut.
- **Aufbau über 3–5 Minuten:** erst die „Platte“ (Riddim, dann mit Melodie), dann die „Version“ (zerlegt: Drum & Bass, Echo-Loch,
  Hall-Fahne, Filter-Fahrt), am Ende wieder alle.
- **Klangbild:** warm, tief, räumlich – gedämpfte Höhen, Bandecho auf der punktierten Achtel, langer dunkler Hall.

**Warum der Dub bis 1.30 schlecht klang** (gemessen an zwei Würfen, siehe ANLEITUNG „Dub neu“): Er spielte das richtige Raster im
**halben Tempo** (66–80 BPM): ein Skank alle 1,6 s, die Drei nur alle 3,3 s – der Riddim kroch. Die Bass-Figuren waren **gewürfelt**
(Zufallsstufen auf neun Rhythmen) und wurden danach noch von Arrangeur, „zweitem Takt“, „Antwort“ und „Handschrift“ verändert –
kein wiedererkennbarer Riddim. Bass, Kick, Skank-Akkord und Orgel waren **berechnete** Klänge; der Skank klang dünn (ein Ton
oder ein Synth-Akkord). Die Echo-Würfe steckten in fast jeder Variation und kamen so alle zwei Takte – kein Ereignis mehr; das
Echo war sauber-digital (helle, gleichbleibende Wiederholungen). Die Regie setzte Becken und Rückwärts-Becken an die Übergänge.

**So ist der neue Dub gebaut**

- **Tempo** 124–150 BPM · **Mastering** `Dub` · Tonleitern Moll, Dorisch, Phrygisch, Harmonisch Moll (alle mit
  Moll-Dreiklang auf dem Grundton – der Skank ist einer)
- **Spielarten** (je Wurf eine):
  - **Roots** (124–140, viel Swing): One Drop oder Rockers, echter E-Bass mit zugedrehten Höhen oder der runde Dub-Bass,
    Klavier-Orgel-Skank, Orgel-Bubble oder Nyabinghi-Herzschlag, Melodica/Bläsersatz/Flöte, Federhall und Sirene.
  - **Steppers** (134–146): Kick auf jeder Viertel, kreisender Sub-Bass, Orgel-Skank (auch auf jedem „und“), Hat nur auf dem „und“,
    Sirene, Phaser auf Hat und Skank.
  - **Ethno-Dub** (126–142): Handtrommel-Muster (Maqsum, Baladi, Keherwa, Ayub) auf Tabla, Darbuka, Djembe, Udu, Rahmentrommel,
    Conga; Shaker statt Hi-Hat; Darbuka/Tabla/Rahmentrommel als „Rim“; Sub-Bass, der gleitet; Melodie auf Shehnai, Sitar, Flöten,
    Kalimba, Handpan, Zungentrommel, Dan Tranh, Koto; auf Spur 8 oft ein **Bordun** (Didgeridoo, Tanpura) oder Gong,
    Klangschale, Nepal-Glocke, Ozeantrommel.
  - **Digital** (138–150, fast ohne Swing): Trommelmaschinen (Linn, 505, CR-78, Rhythm King), der Bass pulst in Achteln
    (Rechteck-Synth), Synth- oder Dub-Akkord, Kuhglocke und Maschinen-Conga, Melodica.
- **Die Riddim-Sammlung** (22 ausgeschriebene Riddims – Bass, Trommel-Spielweise, Skank, Hat und Akkorde gehören zusammen; der
  Würfel wählt, stimmt in die Tonart und lässt den Bass unangetastet): Steinweg · Tiefer Fluss · Wurzelgrund · Morgenland ·
  Langer Atem · Treppe · Hinterhof (Roots) · Marsch · Zion-Tor · Unterstrom · Krieger · Tiefland (Steppers) · Karawane ·
  Tempelhof · Wüstenwind · Mondfähre · Basar · Lehmkrug (Ethno-Dub) · Schaltkreis · Kassette · Neonlicht · Funkturm (Digital).
  „Spur würfeln“ auf dem Bass gibt die Figur eines anderen Riddims über denselben Akkorden.
- **Der Skank als voller Klang:** eine Sample-Spur spielt nur einen Ton zugleich – deshalb sind die Skanks fertige Moll-Dreiklänge
  aus echten Aufnahmen (Klavier, Orgel, E-Gitarre; `ton Skank …`). Über Dur-Akkorden (VII, VI, ♭II) spielt der Skank den
  Moll-Dreiklang eine kleine Terz tiefer (über dem Bass klingt das als Dur mit Sexte): alle Töne bleiben in der Tonleiter.
- **Timing („laid back“):** die Kick sitzt; die Rim der Drei liegt rund 16 % eines Sechzehntels dahinter, der Skank 12 %, der Bass
  6 %, die Hat-„und“ 10 % – fest je Stelle wie bei einem Schlagzeuger, mit wenig Streuung; dazu Swing je Spielart. Digital bleibt
  Maschine.
- **Variationen = Zustände des Mischpults:** Intro (Skank und Hat im Echo, der Rim-Lauf ruft die Band) · **Riddim** · **Vokal**
  (mit Melodie; der Skank darunter schlicht auf Zwei und Vier) · **Echo-Loch** (ein Skank, ein Ton und die Rim im Echo, der Bass
  kommt im zweiten Takt zurück) · **Version** (das Phrasenende: die Trommeln setzen auf der letzten Drei aus, die Rim schlägt in
  die Feder, der letzte Skank fliegt ins Echo, die Rückkopplung steigt bis zur Eins) · **Version 2** (ohne Kick) · Vokal 2 ·
  **Vokal 3** (Phrasenende der Melodie: ihr letzter Ton fliegt) · **Alle** · **Hall-Fahne** · **Drum & Bass** · Outro ·
  **Filter-Fahrt**. Riddim, Vokal und Drum & Bass bleiben trocken – der Wurf ist ein Ereignis.
- **Liedformen** setzen die Zustände taktgenau zu Phrasen von acht oder sechzehn Takten: „vierzehn Takte Riddim, zwei Takte
  Version“, „vierzehn Takte Vokal, zwei Takte Vokal 3“, „Drum & Bass, am Ende die Filter-Fahrt“. Formen: **Platte und Version** (am häufigsten), Sitzung, Schleife,
  Ebbe und Flut, Bogen, Soundsystem.
- **Bandecho** (Klang-Kern, neue Echo-Art): Tiefpässe und Hochpass in der Rückkopplung (jede Wiederholung dunkler und dünner),
  weiche Bandsättigung (hohe Rückkopplung dröhnt warm statt zu übersteuern), leicht schwankender Bandlauf (die Echos verstimmen
  sich um ein paar Cent). Echo-Zeit punktierte Achtel, manchmal Viertel oder punktierte Viertel.
- **Pausen ohne Abriss:** in Echo-Loch, Hall-Fahne und am Phrasenende trägt die Echo-Fahne (Rückkopplung 0,8–0,84) über die Lücke;
  die Lückenfahne des Kerns (1.18) bleibt nur das Netz darunter.
- **Bauarten:** Grundform, Weite, Keim, Langer Atem, Luftloch (der Riddim selbst bleibt immer unangetastet).
- **Würfel-Arten** färben nur die Melodie-Stimme (Orchester = Hörner und Posaunen, Verträumt = Melodica, Rhodes, Vibraphon,
  Dunkel = Baritonsax, Tuba).
- **Pflicht:** 124–150 BPM · Rim auf der Drei · Skank neben dem Schlag · der Bass atmet (mindestens ein Viertel Pause) ·
  Echo-Würfe · lange Echos. (Geändert gegenüber 1.12: das Tempo – 66–80 war das halbe Tempo eines Riddims; alles andere gilt
  weiter und wird jetzt von der Riddim-Sammlung selbst eingehalten.)
- **Verbote:** Snare auf Zwei und Vier (Downtempo, Hip-Hop) · Wobble (Dubstep) · Synth-Melodie · Hat-Wirbel · Psy-Effekt auf der
  Melodie (der Phaser gehört im Dub Hat und Skank)
- **Abgrenzung:** gegen **Dub-Techno** (gerade Kick bei 114–124, Akkorde im Nebel statt eines Riddims, kein Rim auf der Drei),
  gegen **Dubstep** (Wobble-Bass, Sub-Drops, keine Skanks), gegen **Downtempo** (Snare auf Zwei und Vier, Flächen), gegen
  **Techno** (auch Steppers hat die Rim auf der Drei, den Skank und einen Bass, der atmet).
- **Übergänge der Regie:** ein Schlag Stille, Bandstopp, Hall-Fahne – keine Becken.
- **Mischung · Raum · Breite · Timing (ab 1.39):** tiefer, warmer Bass, der trägt (eine dünne Kick bekommt die Sub-Schicht), gedämpfte Höhen, viel Raum mit langer Vorverzögerung und kaum Ducking. Die Pegel von Skank, Bubble, Melodie und Trommeln stellt weiter das Dub-Mischpult (dub.py). *Pegel gegen die Kick (dB):* Bass −4,8. *Raum:* Vorverzögerung 34 ms, Hochpass 200 Hz, Ducking 20 %, Dämpfung wie gewürfelt, Hats 8 % im Raum. *Breite:* Hats/Percussion 30 %, Fläche/Akkorde 40 %, Effekte 50 % – Kick, Bass mittig, Snare und Melodie fast. *Timing:* zurückgelehnt – Snare, Hats, Percussion bis 5,0 ms später.

## Dub-Techno

- **Tempo** 114–124 BPM · **Mastering** `Weit`
- **Pflicht:** gerade, weiche Kick · **Dub-Akkorde neben dem Schlag** mit langem Echo · viel Hall
- **Geschärft in 1.41:** der Akkord ist der Puls – jede Figur schlägt je Takt mindestens zweimal neben dem Schlag (Offbeat-Achtel, drei versetzte Schläge, „und“ nach Zwei und Vier …), ein Schlag betont, die anderen leiser; vorher fiel oft nur ein Schlag je Takt (hohl in den unteren Mitten). Bass nur tief und rund (Sub, Dub, Warm, Reese weich, FM tief, E-Bass – kein Kontrabass, kein Jazzbass) mit etwas Sättigung; Melodie ein Ton im Echo (Tasten, Glöckchen, Schlagwerk, Zupfer – keine Solo-Bläser); Akkord etwas offener, Hats und Akkord 1–1,5 dB weiter vorn.
- **Geschärft in 1.56:** der gefilterte Akkord bekommt **Sättigung** (Obertöne zwischen 800 Hz und 3 kHz) und ein etwas
  offeneres Filter, der **Hall-Rückweg** ist weniger gedämpft (0,60 → 0,48 – die Fahne des Akkords soll Obertöne behalten, nicht
  zu Mulm werden), die **Hats** behalten ihr oberes Ende. Gemessen über 12 Saaten: Präsenz −24,2 → −22,6 dB, untere Mitten
  −13,3 → −12,3 dB, Tracks außerhalb der Korridore 3 → 2 von 12, Lautheit unverändert. Dunkel, tief und weit bleibt der Stil.
- **Geschärft in 1.57:** die Sättigung des Akkords richtet sich jetzt nach dem **gewürfelten Akkord selbst** – liegt sein
  gemessener Schwerpunkt unter 550 Hz, bekommt er mehr Obertöne (0,44 statt 0,30) und ein etwas offeneres Filter (0,96 statt
  0,93); ein heller Akkord bleibt, wie er war. Dazu stehen die **Hats 0,8 dB weiter vorn** (−13,0 → −12,2 dB gegen die Kick):
  das Luft-Band lag in mehreren Würfen genau auf der unteren Kante. Gemessen über 12 Saaten: Tracks außerhalb der Korridore
  **2 → 1 von 12**, Präsenz im dunkelsten Wurf −29,8 → −29,0 dB, Lautheit unverändert.
- **Verbote:** Psy-Effekt · Acid-Linie · Bauarten Halbzeit und Bruch
- **Übergänge:** Kaskade, Abbau, Nebel
- **Mischung · Raum · Breite · Timing (ab 1.39):** tief und dunkel – die Akkorde sind der Klang des Stils und stehen jetzt 7 dB weiter vorn im großen, gedämpften Raum; die Kick weich darunter. *Pegel gegen die Kick (dB):* Snare −10,0 · Hats −14,5 · Bass −4,0 · Melodie −10,5 · Akkorde/Fläche −8,5. *Raum:* Vorverzögerung 28 ms, Hochpass 180 Hz, Ducking 35 %, Dämpfung 60 %, Hats 10 % im Raum. *Breite:* Hats/Percussion 35 %, Fläche/Akkorde 50 %, Effekte 55 % – Kick, Bass mittig, Snare und Melodie fast. *Timing:* leicht zurückgelehnt – Snare, Hats, Percussion bis 2,0 ms später.

## Synthwave

- **Tempo** 86–108 BPM · **Mastering** `Welle`
- **Pflicht:** Gate-Snare auf Zwei und Vier · **treibender Achtel-Bass, der in Oktaven springt** (Oktav-Hüpfer, Galopp, Lauf) ·
  Arpeggio oder klagende Melodie, breite Fläche · Moll, Dorisch, auch Dur und Mixolydisch
- **Verbote:** Swing · Psy-Effekt · dunkle Tonleitern (die gehören dem Darkwave) · Bauart Halbzeit
- **Ketten:** Strophe und Refrain, Brücke, Bogen · **Übergänge:** Vorbote, Staffel, Abbau
- **Mischung · Raum · Breite · Timing (ab 1.39):** hell und breit, große Gate-Snare, der Lead singt vorn (3 dB mehr). Die Flächen sind schon breit – die Breite hält sich zurück. *Pegel gegen die Kick (dB):* Snare −6,0 · Hats −11,5 · Bass −2,5 · Melodie −6,0 · Akkorde/Fläche −9,5. *Raum:* Vorverzögerung 24 ms, Hochpass 200 Hz, Ducking 30 %, Dämpfung 40 %, Hats 8 % im Raum. *Breite:* Hats/Percussion 30 %, Fläche/Akkorde 30 %, Effekte 40 % – Kick, Bass mittig, Snare und Melodie fast. *Timing:* maschinell straff (nur der Anschlag lebt) – Snare, Hats, Percussion bis 0,5 ms später.

## Darkwave

- **Tempo** 112–132 BPM · **Mastering** `Welle`
- **Pflicht:** **sturer Achtel-Bass wie eine Maschine** (Post-Punk) · Moll oder dunkler · kalte Arpeggien, Gate-Snare
- **Verbote:** Swing · Psy-Effekt · Oktav-Hüpfer im Bass (das ist Synthwave) · Dur
- **Übergänge:** Vorbote, Nebel, Abbau
- **Mischung · Raum · Breite · Timing (ab 1.39):** kalt und weit: Gate-Snare groß, die klagende Melodie vorn, Flächen breit, dunkler Hall. *Pegel gegen die Kick (dB):* Snare −6,2 · Hats −12,5 · Bass −2,6 · Melodie −5,5 · Akkorde/Fläche −10,5. *Raum:* Vorverzögerung 28 ms, Hochpass 200 Hz, Ducking 30 %, Dämpfung 50 %, Hats 8 % im Raum. *Breite:* Hats/Percussion 30 %, Fläche/Akkorde 30 %, Effekte 40 % – Kick, Bass mittig, Snare und Melodie fast. *Timing:* maschinell straff (nur der Anschlag lebt) – Snare, Hats, Percussion bis 0,5 ms später.

## Hip-Hop

- **Tempo** Boom Bap 86–96, Lo-Fi 72–88 (mit Swing), Trap 134–150 (halbes Tempo) · **Mastering** `Beat`
- **Pflicht:** Boom Bap und Lo-Fi mit Swing und Snare hinter dem Schlag · Trap mit **Hat-Wirbeln** und 808 · die Strophe lässt
  Platz für die Stimme
- **Verbote:** Kick gerade durch · Psy-Effekt · Wobble
- **Ketten:** Strophe und Refrain, Brücke · **Übergänge:** Übergabe, Puzzle, Abbau
- **Mischung · Raum · Breite · Timing (ab 1.39):** die Snare knallt, der Bass ist rund (eine lange 808 tritt etwas zurück, ein gezupfter Kontrabass kommt vor), die Melodie 3 dB weiter vorn. Kleiner, trockener Raum. *Pegel gegen die Kick (dB):* Snare −3,5 · Hats −14,0 · Bass −2,7 · Melodie −8,0 · Akkorde/Fläche −11,5. *Raum:* Vorverzögerung 10 ms, Hochpass 220 Hz, Ducking 30 %, Dämpfung 55 %, Hats 6 % im Raum. *Breite:* Hats/Percussion 30 %, Fläche/Akkorde 40 %, Effekte 45 % – Kick, Bass mittig, Snare und Melodie fast. *Timing:* zurückgelehnt – Snare, Hats, Percussion bis 5,0 ms später (Trap: bis 1 ms).

## Dubstep

- **Tempo** 138–142 BPM · **Mastering** `Beat`
- **Pflicht:** Snare auf der Drei (halbes Tempo) · **immer der Wobble-Bass** (die Rate wechselt von Ton zu Ton)
- **Verbote:** Swing · Psy-Effekt · **Hat-Wirbel** (die gehören dem Trap – Dubstep setzt versetzte Einzelschläge)
- **Übergänge:** Aufbau, Bass-Tausch
- **Mischung · Raum · Breite · Timing (ab 1.39):** Wobble-Bass und riesige Snare vorn, die Melodie ist Nebenrolle, steht aber nicht mehr im Keller; mittlerer Raum mit Ducking. *Pegel gegen die Kick (dB):* Snare −5,5 · Hats −15,0 · Bass −4,0 · Melodie −10,0 · Akkorde/Fläche −13,0. *Raum:* Vorverzögerung 18 ms, Hochpass 250 Hz, Ducking 50 %, Dämpfung 45 %, Hats 6 % im Raum. *Breite:* Hats/Percussion 35 %, Fläche/Akkorde 50 %, Effekte 60 % – Kick, Bass mittig, Snare und Melodie fast. *Timing:* fast starr – Snare, Hats, Percussion bis 1,0 ms später.

## Glitch-Hop

- **Tempo** 100–112 BPM · **Mastering** `Beat`
- **Pflicht:** **Snare-Stotter** in jedem vollen Teil · sprechender, hüpfender Bass · Blips
- **Verbote:** Kick gerade durch · Psy-Effekt
- **Übergänge:** Puzzle, Morphen, Übergabe
- **Mischung · Raum · Breite · Timing (ab 1.39):** knackige Snare, das Chip-Arpeggio vorn (vorher 13 dB unter der Kick), klare Hats; kurzer Raum. *Pegel gegen die Kick (dB):* Snare −5,5 · Hats −14,5 · Bass −3,4 · Melodie −8,5 · Akkorde/Fläche −11,0. *Raum:* Vorverzögerung 10 ms, Hochpass 280 Hz, Ducking 45 %, Dämpfung 40 %, Hats 5 % im Raum. *Breite:* Hats/Percussion 35 %, Fläche/Akkorde 50 %, Effekte 60 % – Kick, Bass mittig, Snare und Melodie fast. *Timing:* leicht zurückgelehnt – Snare, Hats, Percussion bis 2,0 ms später.

## Für alle Stile: Extra-Spuren (ab 1.101)

Vier weitere Instrumente je Track (`extra.py`), alles Aufnahmen, nie Gesang. Die erste Wahl steht vorn; was in der Wurfkarte „raus“
ist, kommt nicht wieder. Jedes Instrument spielt je Track nur einmal. „Zugleich“ = höchstens so viele auf einmal / im letzten Drop.

Leitgedanken: In der Psy-Familie tragen Welt-Instrumente und tiefe Streicher, dazu Holz und Fell statt Blech. Tekk bekommt E-Gitarre,
Sax, Klavier und Kuhglocke, die Ruhigen Holzbläser, Harfe und Handpan, die Wellen Streicher und Glocken, die Beat-Familie Bläser und
Jazzgitarre. Helle, nasale Aufnahmen (gedämpfte Trompete, Geige) laufen durch ein dunkleres Filter, damit nichts sticht.

| Stil | Zweite Melodie | Begleitfigur | Percussion | Halteton | Akzent | zugleich |
|---|---|---|---|---|---|---|
| Psytrance | Sitar, Bassflöte, Altflöte, Violine, Psalter, Klarinette | Kalimba, Koto, Mbira, Zupfer, Zungentrommel | Darbuka, Conga echt, Djembe, Shaker klein, Bongo | Celli, Tanpura, Fläche warm, Streicher weich | Gong, Klangschale, Chimes | 2/3 |
| Dark Psy | Celli, Sitar, Bassflöte, Klarinette, Cello, Fagott, Psalter Bogen kurz | Mbira, Kalimba weich, Balafon, Koto, Marimba | Holz weich, Rahmentrommel, Holzblock, Schlitztrommel, Metall | Celli Tremolo, Drone, Didgeridoo, Tanpura | Gong, Klangschale, Pauke, Echo Tropfen | 2/2 |
| Psycore | Celli, Cello, Bassflöte, Fagott, Klarinette, Sitar, Horn | Mbira, Kalimba weich, Marimba, Koto, Zungentrommel | Holz weich, Schlitztrommel, Rahmentrommel gedämpft, Darbuka | Celli Tremolo, Dröhnen, Didgeridoo, Streicher weich | Gong, Pauke, Klangschale | 1/2 |
| Hi-Tech | Koto, Klarinette, Vibraphon, Sitar, Altflöte | Kalimba, Mbira, Xylophon, Dan Tranh, Balafon | Holzblock, Glitch Blip, Bongo, Klick | Celli, Fläche Glas, Metall | Echo Tropfen, Glitch Stotter, Klangschale | 1/2 |
| Psy-Bounce | E-Gitarre, Tenorsax, Rhodes, Trompete Dämpfer, Vibraphon | Kalimba, Clavi, Marimba, E-Gitarre kurz | Bongo, Conga echt, Shaker klein, Cajon | Celli, Fläche warm, Orgel leise | Bläsersatz, Gong, Röhrenglocke | 2/3 |
| Tekk | E-Gitarre, Tenorsax, E-Piano, Violine, Trompete Dämpfer, Klavier alt, Klarinette | Clavi, Marimba, Celli Pizzicato, E-Gitarre kurz, Vibraphon, Cembalo | Kuhglocke, Conga echt, Bongo, Tamburin, Shaker klein | Celli, Orgel leise, Fläche warm | Bläsersatz, Röhrenglocke, Gong, Amboss | 2/3 |
| Hardtekk | E-Gitarre, Posaune, Celli, Klavier alt, Horn | Celli Pizzicato, Clavi, Marimba, Cembalo | Metall, Bremstrommel, Kuhglocke, Conga echt | Celli Tremolo, Orgel leise | Amboss, Bläsersatz, Pauke | 1/2 |
| Techno | Rhodes, Vibraphon, E-Piano, Trompete Dämpfer, Celli | Marimba, Clavi, Kalimba, Marimba weich | Conga echt, Shaker klein, Claves, Metall, Ride Akustik | Truhenorgel, Celli, Fläche Glas | Echo Tropfen, Röhrenglocke, Gong | 2/3 |
| Acid | Rhodes, Nylon, Vibraphon, E-Piano, Klarinette | Marimba, Clavi, Kalimba | Kuhglocke, Conga echt, Tamburin, Claves | Celli, Orgel leise, Fläche warm | Röhrenglocke, Echo Tropfen | 2/3 |
| Ambient-Techno | Altflöte, Rhodes, Violine, Klarinette, Harfe, Okarina | Handpan weich, Harfe, Kalimba weich, Vibraphon, Zungentrommel | Shaker klein, Rahmentrommel, Udu, Holz weich | Streicher weich, Celli, Fläche warm, Truhenorgel | Klangschale, Glocke weich, Chimes | 2/3 |
| Downtempo | Nylon, Tenorsax, Querflöte, Violine, Rhodes, Cello | Harfe, Vibraphon, Kalimba weich, E-Piano, Volksharfe | Cajon, Conga echt, Shaker klein, Rahmentrommel, Udu | Streicher weich, Celli, Bratschen, Fläche warm | Chimes, Klangschale, Glocke weich | 2/3 |
| Dub | Melodica, Posaune, Tenorsax, E-Gitarre, Shehnai | Kalimba, E-Gitarre kurz, Balafon, Clavi | Bongo, Conga echt, Djembe, Shaker klein, Holzblock | Truhenorgel, Horn | Dub Sirene, Bläsersatz, Echo Tropfen | 1/2 |
| Dub-Techno | Rhodes, Melodica, Vibraphon, Altflöte | Marimba, Kalimba weich, Marimba weich | Shaker klein, Holz weich, Conga echt | Fläche warm, Truhenorgel, Streicher weich | Echo Tropfen, Klangschale | 2/2 |
| Synthwave | E-Gitarre, Altsax, E-Piano, Violine, Horn | Glockenspiel, Celesta, Vibraphon, Clavi | Tamburin, Shaker klein, Conga echt | Geigen, Streicher weich, Fläche warm | Röhrenglocke, Chimes | 2/3 |
| Darkwave | Violine, Cello, Klavier, Klarinette, E-Gitarre dunkel | Cembalo, Glocke weich, Celli Pizzicato, Harfe | Tamburin, Rahmentrommel, Metall | Celli, Pfeifenorgel Flöten, Streicher weich | Röhrenglocke, Gong, Pauke | 2/3 |
| Hip-Hop | Tenorsax, Trompete Dämpfer, Jazzgitarre, Querflöte, Vibraphon, Nylon | Harfe, Rhodes, Vibraphon, Geigen Pizzicato, Celesta | Bongo, Conga echt, Shaker klein, Tamburin, Cajon | Geigen, Streicher weich, Orgel leise | Bläsersatz, Chimes, Vinyl Scratch | 2/3 |
| Dubstep | Violine, Horn, Klavier, Cello, Klarinette | Vibraphon, Harfe, Kalimba, Celesta | Metall, Shaker klein, Holz weich, Conga echt | Celli, Streicher weich, Horn | Bläsersatz, Pauke, Gong | 2/3 |
| Glitch-Hop | Trompete Dämpfer, Rhodes, E-Gitarre, Tenorsax, Koto | Kalimba, Marimba, Clavi, Balafon | Glitch Blip, Bongo, Holzblock, Shaker klein | Fläche Glas, Celli, Orgel leise | Glitch Stotter, Bläsersatz, Echo Tropfen | 2/3 |

Lautstärke unter der Melodie: zweite Melodie 2,5 dB, Figur 8, Halteton 9, Akzent 6; Percussion 15 dB unter der Kick. Gerechnet aus der
gemessenen Lautheit jedes Klangs, nachgemessen über 144 Durchläufe am Klang-Kern (Streuung rund ±3 dB).

## Für alle Stile: wie ein fertiges Lied (ab 1.15)

Ab Version 1.15 klingt ein gewürfelter Track wie ein fertiges Lied. Sechs Dinge greifen ineinander:

- **Zwei Takte mit Plan** (Würfel, `generator._zweiter_takt`): der zweite Takt jeder Variation antwortet dem ersten. Die Melodie
  fragt (Takt 1 endet offen auf Quinte oder Sekunde) und antwortet (Takt 2 schließt auf Grundton oder Terz); ist Takt 2 eine reine
  Kopie, enden seine letzten Töne anders. Der Bass hat am Ende von Takt 2 eine andere Endfigur (Durchgang zum Grundton; in den
  Techno-Familien der Oktav-Sprung). Die Trommeln wandeln das Ende von Takt 2 ab (Ghost-Snare, offene Hat, Kick-Vorschlag, beim
  Trap ein Hat-Wirbel). Techno bleibt minimal (nur der Schlusston), Psy lässt den Bass rollen und wandelt Lead und Effekte ab, Dub
  lässt den zweiten Takt dem Echo.
- **Fills** (Regie, `regie.py`, als Zusatzmuster im Klang-Kern – die gespeicherte Variation bleibt, wie sie ist): an den
  Phrasengrenzen kleine (ein Schlag), an den größeren Grenzen mittlere, an den großen große Fills; je Stil ein eigener Vorrat
  (unten), nie zweimal derselbe hintereinander.
- **Liedformen mit Spannungskurve** (`generator.liedform`): je Stil eigene Formen (unten) aus Teilen mit Rolle und Energie –
  Intro, Aufbau, Drop/Höhepunkt, Breakdown, zweiter Aufbau, zweiter Drop, Outro, bei den Liedhaften Strophe, Refrain, Bridge –
  von 8, 16 oder 32 Takten. Die **Stimmung** (Würfel-Art) wählt mit (Minimal und Verträumt mögen die ruhigen Formen, Wild die
  drängenden) und dehnt die Teile: Verträumt lange Intros und Breakdowns, Wild kurze Intros und lange Drops, Minimal lange
  Grooves, Dunkel lange Breakdowns. Ein Wurf wiederholt die Form der letzten drei Würfe nicht.
- **Übergänge zwischen den Teilen** (Regie): Riser, Rauschfahnen, Snare-Build mit steigender Dichte, Filter-Öffnung über den
  ganzen Aufbau, Einschlag, Rückwärts-Becken, Becken, Bandstopp, Hall-Fahne, kurze Stille vor dem Drop – im Kern gerechnet
  (keine Aufnahmen), je Stil eine eigene Auswahl (unten).
- **Langsame Entwicklung** (Regie): innerhalb eines Teils wandern Filter, Hall und Echo, die Dichte der Becken und Percussion, die
  Lautstärke der Flächen, das Panorama und die Resonanz – als Kurve je Teil. Kick und Bass bleiben unberührt.
- **Gehaltene Melodien** (Würfel, `generator._gehalten`): lange Töne über zwei bis acht Schläge, Haltebögen über die Taktgrenze,
  gebunden (Synths gleiten), mit längerem Ausklang und langsam öffnendem Filter (`fan`, Filter-Anstieg); im Breakdown und in den
  ruhigen Teilen, während der Drop rhythmisch bleibt. Wo eine Variation keine Melodie hat (Breakdown, Outro der Ruhigen), singt
  dort das Motiv des vollen Teils gehalten. Manchmal spielt darunter eine Gegenmelodie aus kurzen Tönen.

Messen: `python3 tests/lied_test.py` (Anteil Phrasen mit Fill, keine Fill-Wiederholung, Energiekurve je Form Takt für Takt,
Antwort im zweiten Takt, Anteil gehaltener Töne, Begrenzer, Rechenlast), Hörproben: `python3 werkzeug/lied_hoerprobe.py`.

Schreibweise der Formen: Teil (Takte). Die Rolle eines Teils steht im Namen (Drop, Aufbau, Breakdown …; Schwebe = sanfter Aufbau,
Höhepunkt = sanfter Drop, Refrain/Hook = Drop, Strophe = Groove, Bridge = Breakdown, Stopp = kurzer Abbruch).

### Tekk – Liedformen, Fills, Übergänge

- **Rave-Bogen** – Intro mit Kick, Groove, Aufbau, ein langer Drop, Breakdown, zweiter Aufbau, zweiter Drop, Outro: Intro (16) · Groove (16) · Aufbau (8) · Drop (32) · Breakdown (8) · Aufbau 2 (8) · Drop 2 (24) · Outro (8)
- **Kaltstart** *(drängend)* – kein Intro – es geht mit dem Drop los, dann erst Luft holen: Drop (16) · Groove (16) · Breakdown (8) · Aufbau (8) · Drop 2 (32) · Groove 2 (8) · Outro (8)
- **Doppel-Drop** *(drängend)* – zwei Drops gleich hintereinander, nach dem Breakdown ein dritter: Intro (8) · Aufbau (8) · Drop (16) · Aufbau 2 (8) · Drop 2 (32) · Breakdown (8) · Aufbau 3 (8) · Drop 3 (16) · Outro (8)
- **Langer Atem** *(ruhig)* – lange Grooves, ein einziger großer Drop: Intro (16) · Groove (32) · Aufbau (8) · Drop (32) · Breakdown (8) · Groove 2 (16) · Outro (16)
- **Fills** (Phrasen 4/8/16 Takte): klein kurzer Wirbel, Doppelschlag, Ghost-Notes, offene Hat, Atemholen, Kick-Vorschlag · mittel Snare-Wirbel, Snare-Roll, Tom-Lauf, Drop-out, Kick-Aussetzer, Rückwärts-Becken · groß großer Wirbel, großer Tom-Lauf, Pause und Becken, Kick-Aussetzer und Becken, Rückwärts und Becken
- **Übergänge** – in den Drop: Riser über 8 Takte, Snare-Build über 4, Stille, Einschlag und Becken oder Rauschfahne über 8 Takte, Snare-Build über 2, Stille, Einschlag oder kurze Rauschfahne, Rückwärts-Becken, Stille, Becken; in den Breakdown: Hall-Fahne, Rauschfahne abwärts, Becken oder Rauschfahne abwärts, Kick-Aussetzer oder Bandstopp, Hall-Fahne; in den Aufbau: Rückwärts-Becken, Becken oder großer Fill; in Groove/Strophe: großer Fill, Becken oder großer Fill; ins Outro: Hall-Fahne, Becken oder großer Fill, Becken; zurück ins Intro: Rückwärts-Becken, Becken
- **Gehaltene Melodie:** im Break (wenn dort eine Melodie spielt, nicht in jedem Wurf)

### Hardtekk – Liedformen, Fills, Übergänge

- **Hardstyle-Bogen** – kurzes Intro, langer Drop, Breakdown, zweiter Drop: Intro (8) · Aufbau (8) · Drop (32) · Breakdown (8) · Aufbau 2 (8) · Drop 2 (32) · Outro (16)
- **Dauerfeuer** *(drängend)* – fast nur Drops: Drop (32) · Breakdown (8) · Aufbau (8) · Drop 2 (32) · Outro (8)
- **Doppel-Drop** *(drängend)* – zwei Drops gleich hintereinander: Intro (8) · Aufbau (8) · Drop (16) · Aufbau 2 (8) · Drop 2 (32) · Breakdown (8) · Aufbau 3 (8) · Drop 3 (16) · Outro (8)
- **Langer Atem** *(ruhig)* – lange Grooves, ein großer Drop: Intro (16) · Groove (32) · Aufbau (8) · Drop (32) · Breakdown (8) · Groove 2 (16) · Outro (16)
- **Fills** (Phrasen 4/8/16 Takte): klein kurzer Wirbel, Doppelschlag, Kick-Vorschlag, Atemholen · mittel Snare-Wirbel, Snare-Roll, Kick-Aussetzer, Drop-out · groß großer Wirbel, Kick-Aussetzer und Becken, Pause und Becken
- **Übergänge** – in den Drop: Riser über 8 Takte, Snare-Build über 4, Stille, Einschlag und Becken oder Rauschfahne über 8 Takte, Snare-Build über 2, Stille, Einschlag; in den Breakdown: Hall-Fahne, Rauschfahne abwärts, Becken oder Rauschfahne abwärts, Kick-Aussetzer oder Bandstopp, Hall-Fahne; in den Aufbau: Rückwärts-Becken, Becken oder großer Fill; in Groove/Strophe: großer Fill, Becken oder großer Fill; ins Outro: Hall-Fahne, Becken oder großer Fill, Becken; zurück ins Intro: Rückwärts-Becken, Becken
- **Gehaltene Melodie:** im Break (wenn dort eine Melodie spielt, nicht in jedem Wurf)

### Techno – Liedformen, Fills, Übergänge

- **DJ-Werkzeug** *(ruhig)* – Intro und Outro mit Kick zum Mischen, lange Grooves, ein Drop: Intro (16) · Groove (32) · Aufbau (8) · Drop (32) · Breakdown (8) · Groove 2 (16) · Outro (16)
- **Hypnose** *(ruhig)* – kreist lange, bevor es aufgeht: Intro (16) · Groove (48) · Breakdown (8) · Aufbau (8) · Drop (32) · Outro (16)
- **Bogen** – der klassische Bogen mit zwei Drops: Intro (16) · Groove (16) · Aufbau (8) · Drop (32) · Breakdown (16) · Aufbau 2 (8) · Drop 2 (16) · Outro (8)
- **Kaltstart** *(drängend)* – fängt gleich im Groove an: Groove (24) · Drop (32) · Breakdown (8) · Aufbau (8) · Drop 2 (16) · Outro (8)
- **Fills** (Phrasen 8/16/32 Takte): klein Ghost-Notes, offene Hat, Atemholen, Kick-Vorschlag · mittel Kick-Aussetzer, Drop-out, Ghost-Notes, Rückwärts-Becken · groß Kick-Aussetzer und Becken, Rückwärts und Becken, Pause und Becken
- **Übergänge** – in den Drop: leise Rauschfahne, eine Sechzehntel Stille, Becken oder Rauschfahne über 8 Takte, Snare-Build über 2, Stille, Einschlag oder kurze Rauschfahne, Rückwärts-Becken, Stille, Becken; in den Breakdown: Rauschfahne abwärts, Kick-Aussetzer oder Hall-Fahne, Rauschfahne abwärts, Becken; in den Aufbau: Rückwärts-Becken, Becken oder Rückwärts-Becken; in Groove/Strophe: Rückwärts-Becken, Becken oder kurze Rauschfahne, Becken; ins Outro: Hall-Fahne, Becken; zurück ins Intro: Rückwärts-Becken
- **Gehaltene Melodie:** im Break (wenn dort eine Melodie spielt, nicht in jedem Wurf)

### Acid – Liedformen, Fills, Übergänge

- **Säure-Bogen** – die 303 schält sich heraus, Drop, Breakdown, zweiter Drop: Intro (16) · Groove (16) · Aufbau (8) · Drop (32) · Breakdown (8) · Aufbau 2 (8) · Drop 2 (24) · Outro (8)
- **Hypnose** *(ruhig)* – die Linie kreist lange: Intro (16) · Groove (48) · Breakdown (8) · Aufbau (8) · Drop (32) · Outro (16)
- **Langer Anlauf** *(ruhig)* – es dauert, bis es voll wird: Intro (24) · Groove (24) · Aufbau (8) · Drop (32) · Outro (16)
- **Kaltstart** *(drängend)* – gleich mit dem Drop: Drop (16) · Groove (16) · Breakdown (8) · Aufbau (8) · Drop 2 (32) · Outro (8)
- **Fills** (Phrasen 8/16/32 Takte): klein Ghost-Notes, offene Hat, Doppelschlag · mittel Kick-Aussetzer, Snare-Wirbel, Drop-out · groß Kick-Aussetzer und Becken, großer Wirbel, Rückwärts und Becken
- **Übergänge** – in den Drop: Rauschfahne über 8 Takte, Snare-Build über 2, Stille, Einschlag oder leise Rauschfahne, eine Sechzehntel Stille, Becken oder Riser über 8 Takte, Snare-Build über 4, Stille, Einschlag und Becken; in den Breakdown: Hall-Fahne, Rauschfahne abwärts, Becken oder Rauschfahne abwärts, Kick-Aussetzer oder Bandstopp, Hall-Fahne; in den Aufbau: Rückwärts-Becken, Becken oder großer Fill; in Groove/Strophe: großer Fill, Becken oder großer Fill; ins Outro: Hall-Fahne, Becken oder großer Fill, Becken; zurück ins Intro: Rückwärts-Becken, Becken
- **Gehaltene Melodie:** im Break (wenn dort eine Melodie spielt, nicht in jedem Wurf)

### Psy-Bounce – Liedformen, Fills, Übergänge

- **Bounce-Bogen** – Intro, Bounce, Drop, Breakdown, zweiter Drop: Intro (16) · Groove (16) · Aufbau (8) · Drop (32) · Breakdown (16) · Aufbau 2 (8) · Drop 2 (24) · Outro (8)
- **Doppel-Drop** *(drängend)* – zwei Drops gleich hintereinander: Intro (8) · Aufbau (8) · Drop (16) · Aufbau 2 (8) · Drop 2 (32) · Breakdown (8) · Aufbau 3 (8) · Drop 3 (16) · Outro (8)
- **Kaltstart** *(drängend)* – gleich mit dem Drop: Drop (16) · Groove (16) · Breakdown (16) · Aufbau (8) · Drop 2 (32) · Outro (8)
- **Langer Atem** *(ruhig)* – lange Grooves, ein großer Drop: Intro (16) · Groove (24) · Aufbau (8) · Drop (32) · Breakdown (8) · Groove 2 (16) · Outro (8)
- **Fills** (Phrasen 8/16/32 Takte): klein kurzer Wirbel, offene Hat, Atemholen · mittel Snare-Roll, Kick-Aussetzer, Drop-out · groß großer Wirbel, Kick-Aussetzer und Becken, Rückwärts und Becken
- **Übergänge** – in den Drop: Rauschfahne, Riser, Snare-Roll, ein Schlag Stille, Einschlag oder Rauschfahne über 8 Takte, Snare-Build über 2, Stille, Einschlag; in den Breakdown: Hall-Fahne, Rauschfahne abwärts, Becken oder Rauschfahne abwärts, Kick-Aussetzer oder Bandstopp, Hall-Fahne; in den Aufbau: Rückwärts-Becken, Becken oder großer Fill; in Groove/Strophe: großer Fill, Becken oder großer Fill; ins Outro: Hall-Fahne, Becken oder großer Fill, Becken; zurück ins Intro: Rückwärts-Becken, Becken
- **Gehaltene Melodie:** Break

### Ambient-Techno – Liedformen, Fills, Übergänge

- **Flächen-Aufbau** – die Flächen bauen sich auf, kein harter Drop – es blüht auf und atmet wieder aus: Intro (16) · Schwebe (8) · Höhepunkt (32) · Breakdown (8) · Schwebe 2 (8) · Höhepunkt 2 (24) · Outro (16)
- **Gezeiten** *(ruhig)* – füllt sich, läuft leer, füllt sich wieder: Intro (16) · Groove (16) · Höhepunkt (16) · Breakdown (8) · Groove 2 (16) · Schwebe (8) · Höhepunkt 2 (16) · Outro (16)
- **Langer Atem** *(ruhig)* – lange Grooves, ein weiter Höhepunkt: Intro (24) · Groove (32) · Schwebe (8) · Höhepunkt (32) · Outro (16)
- **Nachtfahrt** *(ruhig)* – gleich unterwegs, zwei Höhepunkte: Groove (24) · Höhepunkt (16) · Breakdown (8) · Schwebe (8) · Höhepunkt 2 (32) · Outro (16)
- **Fills** (Phrasen 8/16/32 Takte): klein Ghost-Notes, offene Hat, Atemholen · mittel Kick-Aussetzer, Rückwärts-Becken, Ghost-Notes · groß Rückwärts und Becken, Kick-Aussetzer und Becken
- **Übergänge** – in den Drop: leise Rauschfahne, Rückwärts-Becken (kein Einschlag) oder Rückwärts-Becken, Becken; in den Breakdown: Hall-Fahne, Rückwärts-Becken oder Hall-Fahne, Rauschfahne abwärts, Becken; in den Aufbau: Rückwärts-Becken; in Groove/Strophe: Rückwärts-Becken, Becken oder Rückwärts-Becken; ins Outro: Hall-Fahne, Becken; zurück ins Intro: Rückwärts-Becken
- **Gehaltene Melodie:** Intro, Break, Aufbau, Outro, Haupt 2

### Psytrance – Liedformen, Fills, Übergänge

- **Reise** – langes Intro, Drop, Breakdown mit Fläche und Melodie, zweiter Drop: Intro (32) · Groove (16) · Aufbau (8) · Drop (32) · Breakdown (16) · Aufbau 2 (8) · Drop 2 (32) · Outro (16)
- **Doppel-Drop** *(drängend)* – Doppel-Drop: der zweite kommt gleich nach dem ersten: Intro (16) · Aufbau (8) · Drop (16) · Aufbau 2 (8) · Drop 2 (32) · Breakdown (16) · Aufbau 3 (8) · Drop 3 (24) · Outro (8)
- **Langes Intro** *(ruhig)* – ein langer Weg zu einem großen Drop: Intro (32) · Groove (32) · Breakdown (16) · Aufbau (8) · Drop (32) · Outro (16)
- **Kaltstart** *(drängend)* – gleich mit dem rollenden Bass: Drop (24) · Groove (16) · Breakdown (16) · Aufbau (8) · Drop 2 (32) · Outro (8)
- **Fills** (Phrasen 8/16/32 Takte): klein offene Hat, Atemholen, Doppelschlag · mittel Snare-Roll, Kick-Aussetzer, Drop-out, Rückwärts-Becken · groß großer Wirbel, Kick-Aussetzer und Becken, Pause und Becken
- **Übergänge** – in den Drop: Rauschfahne, Riser, Snare-Roll, ein Schlag Stille, Einschlag oder Rauschfahne über 8 Takte, Snare-Build über 2, Stille, Einschlag; in den Breakdown: Hall-Fahne, Rauschfahne abwärts, Becken oder Rauschfahne abwärts, Kick-Aussetzer; in den Aufbau: Rückwärts-Becken, Becken oder großer Fill; in Groove/Strophe: großer Fill, Becken oder großer Fill; ins Outro: Hall-Fahne, Becken oder großer Fill, Becken; zurück ins Intro: Rückwärts-Becken, Becken
- **Gehaltene Melodie:** Break

### Dark Psy – Liedformen, Fills, Übergänge

- **Abstieg** – tief hinein: langes Intro, Drop, finsterer Breakdown, zweiter Drop: Intro (32) · Groove (16) · Aufbau (8) · Drop (32) · Breakdown (16) · Aufbau 2 (8) · Drop 2 (32) · Outro (8)
- **Doppel-Drop** *(drängend)* – Doppel-Drop: Intro (16) · Aufbau (8) · Drop (16) · Aufbau 2 (8) · Drop 2 (32) · Breakdown (16) · Aufbau 3 (8) · Drop 3 (16) · Outro (8)
- **Langes Intro** *(ruhig)* – ein langer Weg zu einem großen Drop: Intro (32) · Groove (32) · Breakdown (16) · Aufbau (8) · Drop (32) · Outro (16)
- **Ritual** – kreisend, zwei Breakdowns: Groove (32) · Breakdown (8) · Aufbau (8) · Drop (32) · Breakdown 2 (8) · Aufbau 2 (8) · Drop 2 (16) · Outro (8)
- **Fills** (Phrasen 8/16/32 Takte): klein offene Hat, Atemholen · mittel Snare-Roll, Kick-Aussetzer, Drop-out · groß großer Wirbel, Kick-Aussetzer und Becken, Pause und Becken
- **Übergänge** – in den Drop: Rauschfahne, Riser, Snare-Roll, ein Schlag Stille, Einschlag oder Rauschfahne, Bandstopp, Einschlag oder Rauschfahne über 8 Takte, Snare-Build über 2, Stille, Einschlag; in den Breakdown: Hall-Fahne, Rauschfahne abwärts, Becken oder Bandstopp, Hall-Fahne oder Rauschfahne abwärts, Kick-Aussetzer; in den Aufbau: Rückwärts-Becken, Becken oder großer Fill; in Groove/Strophe: großer Fill, Becken oder großer Fill; ins Outro: Hall-Fahne, Becken oder großer Fill, Becken; zurück ins Intro: Rückwärts-Becken, Becken
- **Gehaltene Melodie:** Break

### Hi-Tech – Liedformen, Fills, Übergänge

- **Zwitscher-Reise** – Intro, Drop, Breakdown, zweiter Drop: Intro (16) · Groove (24) · Aufbau (8) · Drop (32) · Breakdown (16) · Aufbau 2 (8) · Drop 2 (32) · Outro (8)
- **Doppel-Drop** *(drängend)* – Doppel-Drop: Intro (8) · Aufbau (8) · Drop (16) · Aufbau 2 (8) · Drop 2 (32) · Breakdown (16) · Aufbau 3 (8) · Drop 3 (16) · Outro (8)
- **Sturm** *(drängend)* – fast nur Drops: Drop (32) · Breakdown (8) · Aufbau (8) · Drop 2 (32) · Breakdown 2 (8) · Aufbau 2 (8) · Drop 3 (32) · Outro (8)
- **Langes Intro** *(ruhig)* – ein langer Weg zu einem großen Drop: Intro (32) · Groove (16) · Breakdown (16) · Aufbau (8) · Drop (32) · Outro (16)
- **Fills** (Phrasen 8/16/32 Takte): klein Stotter, Doppelschlag, Atemholen · mittel Snare-Roll, Stotter, Drop-out · groß großer Wirbel, Pause und Becken, Kick-Aussetzer und Becken
- **Übergänge** – in den Drop: Rauschfahne, Riser, Snare-Roll, ein Schlag Stille, Einschlag oder Riser über 8 Takte, Snare-Build über 4, Stille, Einschlag und Becken; in den Breakdown: Hall-Fahne, Rauschfahne abwärts, Becken oder Rauschfahne abwärts, Kick-Aussetzer oder Bandstopp, Hall-Fahne; in den Aufbau: Rückwärts-Becken, Becken oder großer Fill; in Groove/Strophe: großer Fill, Becken oder großer Fill; ins Outro: Hall-Fahne, Becken oder großer Fill, Becken; zurück ins Intro: Rückwärts-Becken, Becken
- **Gehaltene Melodie:** Break

### Psycore – Liedformen, Fills, Übergänge

- **Dauerdruck** *(drängend)* – kaum Pausen: fast nur Drops: Intro (16) · Drop (32) · Aufbau (8) · Drop 2 (32) · Breakdown (16) · Aufbau 2 (8) · Drop 3 (32) · Groove (16) · Outro (8)
- **Tür ins Haus** *(drängend)* – fängt mit dem Gipfel an: Drop (32) · Breakdown (16) · Groove (32) · Aufbau (8) · Drop 2 (32) · Groove 2 (16) · Outro (8)
- **Doppel-Drop** *(drängend)* – Doppel-Drop: Intro (32) · Aufbau (8) · Drop (32) · Aufbau 2 (8) · Drop 2 (32) · Breakdown (16) · Aufbau 3 (8) · Drop 3 (32) · Outro (8)
- **Langes Intro** *(ruhig)* – ein langer Weg zu einem großen Drop: Intro (32) · Groove (32) · Breakdown (16) · Aufbau (8) · Drop (32) · Outro (16)
- **Fills** (Phrasen 8/16/32 Takte): klein Atemholen, offene Hat · mittel Snare-Roll, Drop-out, Kick-Aussetzer · groß Pause und Becken, großer Wirbel, Kick-Aussetzer und Becken
- **Übergänge** – in den Drop: Rauschfahne, Riser, Snare-Roll, ein Schlag Stille, Einschlag oder Rauschfahne, Bandstopp, Einschlag; in den Breakdown: Hall-Fahne, Rauschfahne abwärts, Becken oder Rauschfahne abwärts, Kick-Aussetzer oder Bandstopp, Hall-Fahne; in den Aufbau: Rückwärts-Becken, Becken oder großer Fill; in Groove/Strophe: großer Fill, Becken oder großer Fill; ins Outro: Hall-Fahne, Becken oder großer Fill, Becken; zurück ins Intro: Rückwärts-Becken, Becken
- **Gehaltene Melodie:** Break

### Downtempo – Liedformen, Fills, Übergänge

- **Strophe und Refrain** – Strophe, Refrain, Strophe, Refrain, Bridge, letzter Refrain: Intro (8) · Strophe (16) · Refrain (16) · Strophe 2 (16) · Refrain 2 (16) · Bridge (8) · Aufbau (8) · Refrain 3 (16) · Outro (8)
- **Sitzung** *(ruhig)* – ruhig und lang, die Bridge kommt früh: Intro (16) · Strophe (16) · Bridge (8) · Strophe 2 (16) · Refrain (16) · Aufbau (8) · Refrain 2 (16) · Outro (8)
- **Ebbe und Flut** *(ruhig)* – füllt sich, läuft leer, füllt sich wieder: Intro (8) · Groove (16) · Refrain (16) · Breakdown (16) · Aufbau (8) · Refrain 2 (16) · Outro (16)
- **Kaltstart** *(drängend)* – gleich mit dem Refrain: Refrain (16) · Strophe (16) · Bridge (8) · Aufbau (8) · Refrain 2 (24) · Outro (8)
- **Fills** (Phrasen 4/8/16 Takte): klein Ghost-Notes, Rim-Lauf, Doppelschlag, Atemholen · mittel Percussion-Lauf, Rückwärts-Becken, Kick-Aussetzer, Tom-Lauf · groß Rückwärts und Becken, Percussion-Lauf und Becken, großer Tom-Lauf
- **Übergänge** – in den Drop: Rückwärts-Becken, Becken oder leise Rauschfahne, Rückwärts-Becken (kein Einschlag) oder kurze Rauschfahne, Rückwärts-Becken, Stille, Becken; in den Breakdown: Hall-Fahne, Rückwärts-Becken oder Hall-Fahne, Rauschfahne abwärts, Becken; in den Aufbau: Rückwärts-Becken, Becken; in Groove/Strophe: großer Fill, Becken oder Rückwärts-Becken, Becken; ins Outro: Hall-Fahne, Becken; zurück ins Intro: Rückwärts-Becken
- **Gehaltene Melodie:** Break, Aufbau, Outro, Voll 3

### Dub – Liedformen, Fills, Übergänge

(Takte bei 124–150 BPM; „Riddim (14+2)“ = vierzehn Takte Riddim, zwei Takte Version mit dem Echo-Wurf. Höchstens 16 Ketten-Einträge.)

- **Platte und Version** – erst die Platte mit Melodie, dann die Version auf der B-Seite: zerlegt, im Echo: Intro (4) · Riddim (14+2) · Vokal (14+2) · Echo-Loch (4) · Drum & Bass (8) · Version (14+2) · Hall-Fahne (2) · Alle (16) · Vokal 2 (14+2) · Drum & Bass 2 (14+2) · Outro (8)
- **Sitzung** *(ruhig)* – lange im Riddim, der Mischer spielt: Intro (4) · Riddim (14+2+8) · Vokal (14+2) · Version (8+6+2) · Echo-Loch (4) · Hall-Fahne (2) · Alle (8+6+2) · Drum & Bass (8) · Outro (8)
- **Schleife** *(ruhig)* – kreist um den Riddim – wenig Auf und Ab: Riddim (4+10+2) · Version (8+6+2) · Echo-Loch (4) · Filter-Fahrt (2) · Vokal (14+2) · Drum & Bass (8) · Alle (16+14+2) · Outro (8)
- **Ebbe und Flut** *(ruhig)* – füllt sich, läuft leer, füllt sich wieder: Intro (4) · Riddim (6+2) · Vokal (14+2) · Echo-Loch (4) · Version (16) · Hall-Fahne (2) · Alle (8+6+2) · Drum & Bass (6+2) · Vokal 2 (14+2) · Outro (8)
- **Bogen** – der Bogen: einmal voll, einmal zerlegt: Intro (4) · Riddim (14+2) · Vokal (8+6+2) · Echo-Loch (4) · Filter-Fahrt (2) · Alle (8+6+2) · Version (16+14+2) · Outro (8)
- **Soundsystem** *(drängend)* – gleich mit Trommeln und Bass: Riddim (8+6+2) · Alle (8+6+2) · Echo-Loch (4) · Version (8+6+2) · Filter-Fahrt (2) · Alle 2 (16) · Drum & Bass (8) · Vokal (14+2) · Outro (8)
- **Fills** (Phrasen 8/16/32 Takte – die großen Würfe stehen schon in den Variationen, die Regie setzt die kleinen dazwischen): klein Rim-Lauf, Atemholen, Ghost-Notes · mittel Rim-Lauf, Echo-Wurf, Drop-out · groß großer Echo-Wurf, Drop-out, Rim-Lauf
- **Übergänge** – in den Drop: ein Schlag Stille oder Hall-Fahne oder Bandstopp und Hall-Fahne; in den Breakdown: Bandstopp und Hall-Fahne oder Hall-Fahne; in den Aufbau: Hall-Fahne; in Groove/Strophe: Hall-Fahne oder ein Schlag Stille; ins Outro: Hall-Fahne; zurück ins Intro: Hall-Fahne (keine Becken, keine Rauschfahnen)
- **Gehaltene Melodie:** Aufbau, Outro

### Dub-Techno – Liedformen, Fills, Übergänge

- **Nebelbank** *(ruhig)* – lange im Nebel, ein weiter Höhepunkt: Intro (16) · Groove (32) · Breakdown (8) · Schwebe (8) · Höhepunkt (32) · Outro (16)
- **Dub-Bogen** – Aufbau, Höhepunkt, Breakdown im Echo, zweiter Höhepunkt: Intro (16) · Groove (16) · Schwebe (8) · Höhepunkt (32) · Breakdown (16) · Schwebe 2 (8) · Höhepunkt 2 (16) · Outro (16)
- **Gezeiten** *(ruhig)* – füllt sich und läuft leer: Intro (16) · Groove (16) · Höhepunkt (16) · Breakdown (16) · Groove 2 (16) · Schwebe (8) · Höhepunkt 2 (16) · Outro (16)
- **Kaltstart** *(drängend)* – gleich unterwegs: Groove (24) · Höhepunkt (16) · Breakdown (8) · Schwebe (8) · Höhepunkt 2 (32) · Outro (16)
- **Fills** (Phrasen 8/16/32 Takte): klein Ghost-Notes, offene Hat, Echo-Wurf · mittel Kick-Aussetzer, Rückwärts-Becken, Echo-Wurf · groß Rückwärts und Becken, Kick-Aussetzer und Becken
- **Übergänge** – in den Drop: leise Rauschfahne, Rückwärts-Becken (kein Einschlag) oder Rückwärts-Becken, Becken; in den Breakdown: Hall-Fahne, Rauschfahne abwärts, Becken oder Hall-Fahne, Rückwärts-Becken; in den Aufbau: Rückwärts-Becken; in Groove/Strophe: Rückwärts-Becken, Becken oder Rückwärts-Becken; ins Outro: Hall-Fahne, Becken; zurück ins Intro: Rückwärts-Becken
- **Gehaltene Melodie:** Intro, Break, Aufbau, Outro

### Synthwave – Liedformen, Fills, Übergänge

- **Strophe und Refrain** – Strophe, Refrain, Strophe, Refrain, Bridge, letzter Refrain: Intro (8) · Strophe (16) · Refrain (16) · Strophe 2 (16) · Refrain 2 (16) · Bridge (8) · Aufbau (8) · Refrain 3 (16) · Outro (8)
- **Brücke** – die lange Bridge teilt das Lied: Intro (8) · Strophe (16) · Refrain (16) · Bridge (16) · Aufbau (8) · Refrain 2 (32) · Outro (8)
- **Nachtfahrt** *(ruhig)* – ein langes Intro, dann Strophe und Refrain: Intro (16) · Strophe (24) · Refrain (16) · Bridge (8) · Strophe 2 (16) · Aufbau (8) · Refrain 2 (16) · Outro (16)
- **Kaltstart** *(drängend)* – gleich mit dem Refrain: Refrain (16) · Strophe (16) · Refrain 2 (16) · Bridge (8) · Aufbau (8) · Refrain 3 (16) · Outro (8)
- **Fills** (Phrasen 4/8/16 Takte): klein Doppelschlag, kurzer Tom-Lauf, offene Hat · mittel Tom-Lauf, Snare-Wirbel, Drop-out · groß großer Tom-Lauf, Pause und Becken, Rückwärts und Becken
- **Übergänge** – in den Drop: Tom-Aufbau im letzten Takt, Becken, leise Rauschfahne oder kurze Rauschfahne, Rückwärts-Becken, Stille, Becken oder Rauschfahne über 8 Takte, Snare-Build über 2, Stille, Einschlag; in den Breakdown: Hall-Fahne, Rauschfahne abwärts, Becken oder Hall-Fahne, Rückwärts-Becken; in den Aufbau: großer Fill oder Rückwärts-Becken, Becken; in Groove/Strophe: großer Fill, Becken oder großer Fill; ins Outro: Hall-Fahne, Becken; zurück ins Intro: Rückwärts-Becken, Becken
- **Gehaltene Melodie:** Voll 2, Break, Intro

### Darkwave – Liedformen, Fills, Übergänge

- **Strophe und Refrain** – Strophe, Refrain, Strophe, Refrain, Bridge, letzter Refrain: Intro (8) · Strophe (16) · Refrain (16) · Strophe 2 (16) · Refrain 2 (16) · Bridge (8) · Aufbau (8) · Refrain 3 (16) · Outro (8)
- **Brücke** – die lange Bridge teilt das Lied: Intro (8) · Strophe (16) · Refrain (16) · Bridge (16) · Aufbau (8) · Refrain 2 (32) · Outro (8)
- **Maschine** – die Maschine läuft lange, bevor der Refrain kommt: Intro (16) · Strophe (32) · Refrain (16) · Bridge (8) · Aufbau (8) · Refrain 2 (16) · Outro (16)
- **Kaltstart** *(drängend)* – gleich mit dem Refrain: Refrain (16) · Strophe (16) · Refrain 2 (16) · Bridge (8) · Aufbau (8) · Refrain 3 (16) · Outro (8)
- **Fills** (Phrasen 4/8/16 Takte): klein Doppelschlag, kurzer Tom-Lauf, Atemholen · mittel Tom-Lauf, Kick-Aussetzer, Drop-out · groß großer Tom-Lauf, Pause und Becken, Rückwärts und Becken
- **Übergänge** – in den Drop: Tom-Aufbau im letzten Takt, Becken, leise Rauschfahne oder kurze Rauschfahne, Rückwärts-Becken, Stille, Becken oder Rauschfahne über 8 Takte, Snare-Build über 2, Stille, Einschlag; in den Breakdown: Hall-Fahne, Rauschfahne abwärts, Becken oder Bandstopp, Hall-Fahne; in den Aufbau: Rückwärts-Becken, Becken; in Groove/Strophe: großer Fill, Becken oder großer Fill; ins Outro: Hall-Fahne, Becken; zurück ins Intro: Rückwärts-Becken, Becken
- **Gehaltene Melodie:** Break, Intro

### Hip-Hop – Liedformen, Fills, Übergänge

- **Strophe und Hook** – Strophe, Hook, Strophe, Hook, Bridge, letzte Hook: Intro (4) · Strophe (16) · Hook (8) · Strophe 2 (16) · Hook 2 (8) · Bridge (8) · Beat (6) · Stopp (2) · Hook 3 (8) · Outro (8)
- **Brücke** – die lange Bridge teilt den Beat: Intro (4) · Strophe (16) · Hook (8) · Bridge (16) · Beat (6) · Stopp (2) · Hook 2 (16) · Outro (8)
- **Sitzung** *(ruhig)* – lange Strophen: Intro (8) · Strophe (32) · Hook (8) · Bridge (8) · Beat (6) · Stopp (2) · Hook 2 (8) · Outro (8)
- **Kaltstart** *(drängend)* – gleich mit der Hook: Hook (8) · Strophe (16) · Hook 2 (8) · Bridge (8) · Beat (6) · Stopp (2) · Hook 3 (8) · Outro (8)
- **Fills** (Phrasen 4/8/16 Takte): klein Ghost-Notes, Atemholen, Percussion-Lauf · mittel Drop-out, Kick-Aussetzer, Percussion-Lauf · groß Pause und Becken, Rückwärts und Becken
- **Übergänge** – in den Drop: ein Schlag Stille, Becken oder Rauschfahne, Bandstopp, Einschlag oder Rückwärts-Becken, Becken; in den Breakdown: Bandstopp, Hall-Fahne oder Stille, Hall-Fahne; in den Aufbau: Rückwärts-Becken; in Groove/Strophe: ein Schlag Stille, Becken oder Rückwärts-Becken, Becken; ins Outro: großer Fill, Becken oder Hall-Fahne, Becken; zurück ins Intro: Rückwärts-Becken
- **Gehaltene Melodie:** im Break (wenn dort eine Melodie spielt, nicht in jedem Wurf)

### Dubstep – Liedformen, Fills, Übergänge

- **Build-Drop-Switch** – Aufbau, Drop, der Switch (ein anderer Bass), Breakdown, zweiter Aufbau, zweiter Drop: Intro (16) · Aufbau (8) · Drop (16) · Switch (16) · Breakdown (8) · Aufbau 2 (8) · Drop 2 (16) · Switch 2 (8) · Outro (8)
- **Doppel-Drop** *(drängend)* – Doppel-Drop: Intro (8) · Aufbau (8) · Drop (16) · Aufbau 2 (8) · Drop 2 (32) · Breakdown (8) · Aufbau 3 (8) · Drop 3 (16) · Outro (8)
- **Halbzeit-Reise** *(ruhig)* – lang und schwer, ein großer Drop: Intro (16) · Groove (24) · Aufbau (8) · Drop (32) · Breakdown (16) · Groove 2 (16) · Outro (8)
- **Kaltstart** *(drängend)* – gleich mit dem Drop: Drop (16) · Switch (16) · Breakdown (16) · Aufbau (8) · Drop 2 (32) · Switch 2 (16) · Outro (8)
- **Fills** (Phrasen 8/16/32 Takte): klein Atemholen, Doppelschlag, Kick-Vorschlag · mittel Snare-Roll, Drop-out, Kick-Aussetzer · groß Pause und Becken, großer Wirbel
- **Übergänge** – in den Drop: Riser über 8 Takte, Snare-Build über 4, ein Schlag Stille, Einschlag, Becken oder ein Schlag Stille, Becken; in den Breakdown: Bandstopp, Hall-Fahne oder Hall-Fahne, Rauschfahne abwärts, Becken oder Stille, Hall-Fahne; in den Aufbau: kurze Rauschfahne, Becken oder Rückwärts-Becken, Becken; in Groove/Strophe: großer Fill, Becken; ins Outro: Hall-Fahne, Becken; zurück ins Intro: Rückwärts-Becken, Becken
- **Gehaltene Melodie:** keine (Spur 6 ist der Wobble-Bass)

### Glitch-Hop – Liedformen, Fills, Übergänge

- **Strophe und Hook** – Strophe, Hook, Strophe, Hook, Bridge, letzte Hook: Intro (4) · Strophe (16) · Hook (8) · Strophe 2 (16) · Hook 2 (8) · Bridge (8) · Beat (6) · Stopp (2) · Hook 3 (8) · Outro (8)
- **Stotter-Bogen** – Aufbau, Drop, Breakdown, zweiter Drop: Intro (8) · Groove (16) · Aufbau (8) · Drop (16) · Breakdown (8) · Aufbau 2 (8) · Drop 2 (24) · Outro (8)
- **Sitzung** *(ruhig)* – lange im Groove: Intro (8) · Groove (32) · Drop (16) · Bridge (8) · Beat (6) · Stopp (2) · Drop 2 (8) · Outro (8)
- **Kaltstart** *(drängend)* – gleich mit dem Drop: Drop (16) · Groove (16) · Bridge (8) · Beat (6) · Stopp (2) · Drop 2 (24) · Outro (16)
- **Fills** (Phrasen 4/8/16 Takte): klein Stotter, Atemholen, Doppelschlag · mittel Stotter, Drop-out, Snare-Roll · groß Pause und Becken, großer Wirbel
- **Übergänge** – in den Drop: Rauschfahne, Bandstopp, Einschlag oder ein Schlag Stille, Becken oder Riser über 8 Takte, Snare-Build über 4, Stille, Einschlag und Becken; in den Breakdown: Bandstopp, Hall-Fahne oder Stille, Hall-Fahne; in den Aufbau: Rückwärts-Becken, Becken; in Groove/Strophe: großer Fill, Becken oder ein Schlag Stille, Becken; ins Outro: großer Fill, Becken; zurück ins Intro: Rückwärts-Becken, Becken
- **Gehaltene Melodie:** keine (Spur 6 ist der Wobble-Bass)

