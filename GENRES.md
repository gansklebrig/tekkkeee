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

## Downtempo

- **Tempo** 84–104 BPM · **Mastering** `Satt`
- **Pflicht:** Swing · Snare auf Zwei und Vier · satte Kick, warmer Bass, breite Fläche in zwei Schichten
- **Verbote:** Kick gerade durch · Psy-Effekt · Wobble · Bauart Halbzeit (die Snare auf der Drei gehört Dub und Dubstep)
- **Übergänge:** Abbau, Kaskade, Übergabe

## Dub

Von Grund auf neu in Version 1.12: ein **Riddim** und ein **Mischpult**, das ihn zerlegt.

- **Tempo** 66–80 BPM (Halbtakt-Gefühl) · **Mastering** `Dub`
- **Spielarten** (je Wurf eine): **One Drop** (die Eins bleibt leer, Kick und Rim fallen zusammen auf die Drei) ·
  **Rockers** (Kick auf Eins und Drei) · **Steppers** (Kick auf jeder Viertel). Die Rim schlägt in allen dreien auf der Drei.
- **Bass als Leitstimme:** tief und rund (Dub-, Sub-, warme Bässe oder ein Sinus mit Sub), eine zweitaktige Figur mit
  **Pausen** – Frage im ersten Takt, Antwort im zweiten, aus Grundton, Terz, Quarte, Quinte und der Septime darunter.
- **Skank:** kurze Akkorde auf Zwei und Vier (bei Rockers/Steppers auch auf jedem „und“, oder „chk-chk“ doppelt) · dazu die
  **Orgel-Bubble** auf den Sechzehnteln dazwischen (oder eine Handtrommel mit fallendem Lauf).
- **Melodica oder Bläser**, sparsam: eine luftige Linie, im zweiten Takt oft nur ihr Anfang (das Echo erzählt den Rest);
  Bläser spielen kurze Stöße neben dem Schlag.
- **Das Mischpult spielt mit** (eingebaute Bewegungen in den Variationen): **Echo-Würfe** (das Echo einer Spur kurz ganz
  auf – Skank, Rim, Melodica), **Federhall-Schläge** auf die Rim, **Echo-Fahnen** (die Rückkopplung des Echos geht hoch),
  **Filterfahrten** (Tiefpass auf, Resonanz singt), Sirene und Feder an den Enden der Phrasen.
- **Variationen = Versionen desselben Riddims:** Intro (Schlagzeug zählt ein, der Bass kommt im zweiten Takt) · **Riddim** ·
  **Vokal** (mit Melodica/Bläsern) · **Echo-Loch** (alles bricht weg, nur ein Skank, ein Ton und die Rim stehen im Echo, der
  Bass kommt im zweiten Takt zurück) · **Version** (der Skank fällt heraus und kommt mit Echo wieder) · **Version 2** (die Kick
  fällt heraus) · Vokal 2 und 3 · **Alle** (mit Sirene) · **Hall-Fahne** (Kick und Bass weg, alles schwimmt im Hall) ·
  **Drum & Bass** · Outro (die Echos werden länger, der Tiefpass schließt sich) · **Filter-Fahrt**.
- **Ketten:** „**Platte und Version**“ (erst die Platte mit Melodie, dann die Version auf der B-Seite) am häufigsten, dazu
  Sitzung, Schleife, Ebbe und Flut, Bogen.
- **Bauarten:** Grundform, Hypnose, Frage und Antwort, Luftloch, Langer Atem, Weite, Keim, Hymne.
- **Klänge:** runde Dub-Kick, Rim/Rimshot, Staub- und Rost-Hats, Dub-Orgel, Dub-Akkord, kurze E-Gitarre oder Clavi,
  Melodica, Posaune, Trompete, Saxofone, Bläsersatz; Effekte: Dub-Sirene, Handsirene, Federhall, Echo-Tropfen, Bandstopp.
  Echo auf punktierte Achtel oder Achtel, viel Rückkopplung.
- **Würfel-Arten** färben nur die Bläser-Stimme (Orchester = Hörner und Posaunen, Verträumt = Melodica, Rhodes, Vibraphon,
  Dunkel = Baritonsax, Tuba) – Skank, Orgel und Bass bleiben.
- **Pflicht:** Rim auf der Drei · Skank neben dem Schlag · der Bass atmet (mindestens ein Viertel Pause) · Echo-Würfe ·
  lange Echos
- **Verbote:** Snare auf Zwei und Vier (Downtempo, Hip-Hop) · Wobble (Dubstep) · Synth-Melodie · Hat-Wirbel · Psy-Effekt
- **Abgrenzung:** gegen **Downtempo** (Snare auf Zwei und Vier, Swing, Flächen), gegen **Dubstep** (140, Wobble-Bass,
  Sub-Drops, keine Skanks), gegen **Dub-Techno** (gerade Kick, 114–124, Akkord-Stabs im Nebel).
- **Übergänge:** Kaskade, Echo-Brücke („dub“), Abbau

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

- **Platte und Version** – erst die Platte mit Melodie, dann die Version auf der B-Seite: zerlegt, im Echo: Intro (4) · Riddim (8) · Vokal (16) · Echo-Loch (4) · Version (16) · Hall-Fahne (2) · Alle (10) · Vokal 2 (8) · Outro (8)
- **Sitzung** *(ruhig)* – lange im Riddim, der Mischer spielt: Intro (4) · Riddim (16) · Vokal (8) · Version (8) · Echo-Loch (4) · Hall-Fahne (2) · Alle (16) · Outro (8)
- **Schleife** *(ruhig)* – kreist um den Riddim – wenig Auf und Ab: Riddim (16) · Version (16) · Echo-Loch (4) · Riddim 2 (8) · Filter-Fahrt (2) · Vokal (8) · Outro (8)
- **Ebbe und Flut** *(ruhig)* – füllt sich, läuft leer, füllt sich wieder: Intro (4) · Riddim (8) · Vokal (8) · Echo-Loch (8) · Version (8) · Hall-Fahne (2) · Alle (8) · Drum & Bass (4) · Outro (8)
- **Bogen** – der Bogen: einmal voll, einmal zerlegt: Intro (4) · Riddim (8) · Vokal (16) · Echo-Loch (4) · Filter-Fahrt (2) · Alle (8) · Version (8) · Outro (8)
- **Fills** (Phrasen 4/8/16 Takte): klein Rim-Lauf, Echo-Wurf, Atemholen · mittel Echo-Wurf, Rim-Lauf, Drop-out · groß großer Echo-Wurf, Pause und Becken, Rückwärts und Becken
- **Übergänge** – in den Drop: ein Schlag Stille, Becken oder Rückwärts-Becken, Becken oder Rauschfahne, Bandstopp, Einschlag; in den Breakdown: Bandstopp, Hall-Fahne oder Hall-Fahne, Rauschfahne abwärts, Becken; in den Aufbau: Rückwärts-Becken; in Groove/Strophe: Rückwärts-Becken, Becken oder Hall-Fahne, Rückwärts-Becken; ins Outro: Hall-Fahne, Becken; zurück ins Intro: Rückwärts-Becken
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

