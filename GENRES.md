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

Das Feld **Mastering** nennt das Profil der Summen-Kette im Ton-Kern (EQ, Kompressor, Sättigung, Begrenzer – siehe `mastering.py`);
es steht im Würfel unter `STILE[stil]["mastering"]` und in jedem Projekt unter `p["mastering"]`.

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

| Stil | Lead-Arten |
|---|---|
| Psytrance | Rolling-Arp (22) · Acid-Riff (18) · Ruf (14) · Oktav-Hook (16) · Echo-Antwort (14) · Gate-Pad (8) |
| Psy-Bounce | Acid-Riff (26) · Oktav-Hook (26) · Echo-Antwort (18) · Hupe (14) · Rolling-Arp (16) |
| Dark Psy | Stab-Reibung (26) · Kletterer (24) · Rückwärts (16) · Echo-Antwort (12) · Ruf (12) · Rolling-Arp (10) |
| Psycore | Raser (45) · Tragend (40) · Ruf (15) |
| Hi-Tech | Zwitscher (50) · Oktav-Hook (18) · Rolling-Arp (18) · Echo-Antwort (14) |
| Techno | Hypno (60) · Echo-Antwort (20) · Oktav-Hook (20) |
| Acid | Acid-Riff (80) · Hypno (20) |
| Tekk | Lead-Hook (40) · Hupe (35) · Oktav-Hook (25) |
| Hardtekk | Lead-Hook (45) · Hupe (40) · Oktav-Hook (15) |
| Ambient-Techno | Singend (40) · Glocken (40) · Echo-Antwort (20) |
| Downtempo | Singend (50) · Glocken (25) · Loop-Motiv (25) |
| Dub | je nach Instrument – Melodica/Mundharmonika: Melodica (60) · Echo-Antwort (25) · Singend (15); Bläser: Bläsersatz (50) · Melodica (30) · Echo-Antwort (20); Flöte/Shehnai: Singend · Melodica · Echo-Antwort; Sitar/Kalimba/Handpan/Zither: Melodica · Echo-Antwort · Glocken |
| Dub-Techno | Glocken (40) · Singend (30) · Hypno (30) |
| Synthwave | Synth-Hook (60) · Synth-Arp (40) |
| Darkwave | Klage (50) · Kalt-Arp (30) · Synth-Hook (20) |
| Hip-Hop | Loop-Motiv (60) · Singend (20) · Trap-Glocke (20) |
| Dubstep | Trap-Glocke (50) · Singend (50) |
| Glitch-Hop | Chip-Arp (50) · Loop-Motiv (50) |

### Die Bibliothek (alle Motive eigen)

Alle Motive der Bibliothek sind für die Tekk-Maschine geschrieben (eigen, keine Melodie eines geschützten Songs). Sie stehen als
Stufen relativ zur Tonart in `melodie.py`; der Würfel überträgt sie in die Leiter des Tracks, formt sie zu Phrasen und wandelt sie ab.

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

## Hardtekk

- **Tempo** 180–192 BPM · **Mastering** `Hart`
- **Pflicht:** die Kick **stampft gerade** und ist **verzerrt** · Clap auf Zwei und Vier · Off-Beat-Bass · Hats in Sechzehnteln ·
  eine Lead-Figur, die sich wiederholt
- **Verbote:** Swing · Psy-Effekt · hüpfende Kick wie im Tekk · rollender Psy-Bass · Bauarten Halbzeit und Bruch
- **Übergänge:** Aufbau, Wirbel, Bass-Tausch

## Techno

- **Tempo** 128–136 BPM · **Mastering** `Druck`
- **Pflicht:** gerade Kick · Clap/Snare auf Zwei und Vier · offene Hat auf dem „und“ · **tiefer Off-Beat-Bass, der nachklingt**
  („Rumpeln“) · eine kurze, trockene **Sequenz** (wenig Resonanz) statt Acid-Linie, Stabs mit Echo
- **Verbote:** Psy-Effekt · rollender Bass · **gleitende Töne** (das ist Acid)
- **Übergänge:** Filter-Tunnel, Morphen, Staffel

## Acid

- **Tempo** 136–144 BPM · **Mastering** `Druck`
- **Pflicht:** **die 303-Linie** – ein Synth mit viel Resonanz, Akzenten und gebundenen, gleitenden Tönen, in jedem Wurf. Würfel-Arten
  wie „Instrumente“ legen ihr Instrument auf die Akkord-Spur, nie an die Stelle der 303 · Hats in Sechzehnteln
- **Verbote:** ein Instrument statt der 303 · Psy-Effekt · rollender Psy-Bass
- **Übergänge:** Filter-Tunnel, Wechselspiel, Wurzel

## Psy-Bounce

- **Tempo** 146–152 BPM · **Mastering** `Druck`
- **Pflicht:** der **Bounce-Bass K–B–B**: nach jeder Kick eine Lücke, dann zwei Bass-Sechzehntel, das zweite oft eine Oktave
  höher · **Psy-Effekt** (Phaser/Flanger) auf Linie und Akkorden – auch wenn ein Instrument spielt
- **Verbote:** Swing · der volle KBBB-Rollbass (das ist Psytrance) · Bauart Halbzeit
- **Übergänge:** Aufbau, Bass-Tausch, Morphen

## Ambient-Techno

- **Tempo** 112–124 BPM · **Mastering** `Weit`
- **Pflicht:** weiche gerade Kick · **Flächen, die lang liegen** (auch Würfel-Arten bringen nur lange Flächen) · ein weiches
  Instrument statt Acid
- **Verbote:** Psy-Effekt · Acid-Linie · Zerre · Bauarten Halbzeit, Bruch, Versetzt
- **Übergänge:** Abbau, Kaskade, lange Blenden

## Psytrance

- **Tempo** 140–146 BPM · **Mastering** `Straff`
- **Pflicht:** **rollender KBBB-Bass** (drei Bass-Sechzehntel nach jeder Kick) · Psy-Effekt · Effekt-Schläge im Takt ·
  eher hell: Moll und Dorisch, auch Phrygisch
- **Verbote:** Swing · Halbtakt-Snare
- **Ketten:** Reise, Bogen, Langer Anlauf, Zwei Gipfel · **Übergänge:** Aufbau, Bass-Tausch, Vorbote

## Dark Psy

- **Tempo** 150–164 BPM · **Mastering** `Straff`
- **Pflicht:** rollender KBBB-Bass · **dunkle Tonleiter** (Phrygisch, Harmonisch, Hijaz – auch „Verträumt“ bleibt darin) ·
  Effekt-Schläge am Ende der Phrase, die Fläche reibt einen Halbton
- **Verbote:** Swing · Dur
- **Übergänge:** Bass-Tausch, Morphen, Wechselspiel
- **Effekt-Spur (ab 1.37):** Zen, Alien, Kreisch, Quetscher, Glitch, Tropfen, Blubber, Grollen, Zap – die schrillen (Alien,
  Kreisch, Kettensäge, Quetscher) mit halbem Gewicht, also etwa 23 % statt 45 % der Würfe; ruhige (Blubber, Tropfen, Zap) rund 45 %

## Hi-Tech

- **Tempo** 178–198 BPM · **Mastering** `Hart`
- **Pflicht:** **Snare auf den Off-Beats** · der zwitschernde Synth-Lead mit Wirbeln und Oktavsprüngen (bleibt immer der Synth) ·
  Psy-Effekt
- **Verbote:** Swing · Dur
- **Übergänge:** Wirbel, Morphen, Aufbau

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

## Downtempo

- **Tempo** 84–104 BPM · **Mastering** `Satt`
- **Pflicht:** Swing · Snare auf Zwei und Vier · satte Kick, warmer Bass, breite Fläche in zwei Schichten
- **Verbote:** Kick gerade durch · Psy-Effekt · Wobble · Bauart Halbzeit (die Snare auf der Drei gehört Dub und Dubstep)
- **Übergänge:** Abbau, Kaskade, Übergabe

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

- **Tempo** 124–150 BPM · **Mastering** `Dub` · Tonleitern Moll, Dorisch, Phrygisch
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

## Dub-Techno

- **Tempo** 114–124 BPM · **Mastering** `Weit`
- **Pflicht:** gerade, weiche Kick · **Dub-Akkorde neben dem Schlag** mit langem Echo · viel Hall
- **Verbote:** Psy-Effekt · Acid-Linie · Bauarten Halbzeit und Bruch
- **Übergänge:** Kaskade, Abbau, Nebel

## Synthwave

- **Tempo** 86–108 BPM · **Mastering** `Welle`
- **Pflicht:** Gate-Snare auf Zwei und Vier · **treibender Achtel-Bass, der in Oktaven springt** (Oktav-Hüpfer, Galopp, Lauf) ·
  Arpeggio oder klagende Melodie, breite Fläche · Moll, Dorisch, auch Dur
- **Verbote:** Swing · Psy-Effekt · dunkle Tonleitern (die gehören dem Darkwave) · Bauart Halbzeit
- **Ketten:** Strophe und Refrain, Brücke, Bogen · **Übergänge:** Vorbote, Staffel, Abbau

## Darkwave

- **Tempo** 112–132 BPM · **Mastering** `Welle`
- **Pflicht:** **sturer Achtel-Bass wie eine Maschine** (Post-Punk) · Moll oder dunkler · kalte Arpeggien, Gate-Snare
- **Verbote:** Swing · Psy-Effekt · Oktav-Hüpfer im Bass (das ist Synthwave) · Dur
- **Übergänge:** Vorbote, Nebel, Abbau

## Hip-Hop

- **Tempo** Boom Bap 86–96, Lo-Fi 72–88 (mit Swing), Trap 134–150 (halbes Tempo) · **Mastering** `Beat`
- **Pflicht:** Boom Bap und Lo-Fi mit Swing und Snare hinter dem Schlag · Trap mit **Hat-Wirbeln** und 808 · die Strophe lässt
  Platz für die Stimme
- **Verbote:** Kick gerade durch · Psy-Effekt · Wobble
- **Ketten:** Strophe und Refrain, Brücke · **Übergänge:** Übergabe, Puzzle, Abbau

## Dubstep

- **Tempo** 138–142 BPM · **Mastering** `Beat`
- **Pflicht:** Snare auf der Drei (halbes Tempo) · **immer der Wobble-Bass** (die Rate wechselt von Ton zu Ton)
- **Verbote:** Swing · Psy-Effekt · **Hat-Wirbel** (die gehören dem Trap – Dubstep setzt versetzte Einzelschläge)
- **Übergänge:** Aufbau, Bass-Tausch

## Glitch-Hop

- **Tempo** 100–112 BPM · **Mastering** `Beat`
- **Pflicht:** **Snare-Stotter** in jedem vollen Teil · sprechender, hüpfender Bass · Blips
- **Verbote:** Kick gerade durch · Psy-Effekt
- **Übergänge:** Puzzle, Morphen, Übergabe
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

