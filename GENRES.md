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
