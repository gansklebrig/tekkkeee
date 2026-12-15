# Tekk-Maschine

Groovebox für den Zynthian V5: Schritt-Raster, eigene Klänge, ein Würfel für komplette tanzbare Tracks – läuft allein
im Vollbild, ohne Rechner.

- 8 Spuren (jede Sample oder Synth), 16 Muster mit bis zu 64 Schritten, eigene Länge je Spur
- je Schritt: Ton, Anschlag/Akzent, Länge, Slide, Wirbel (Ratchet), Chance
- 1086 Klänge ab Werk, alle gemeinfrei (CC0): echte Aufnahmen (Sonic Pi, Versilian VCSL, Meadowlark, VSCO 2 CE, Karoryfer, Virtuosity Drums) –
  darunter Flügel, E-Pianos, Orgeln, Gitarren, Harfen, Saxofone, Kontrabass, akustische und Lofi-Schlagzeuge –, 155 berechnete
  Psy-/Dunkel-Klänge, 164 berechnete ruhige Klänge und Instrumente und 31 Tekk-Klänge;
- 18 Würfel-Stile von Hardtekk, Hi-Tech und Psycore über Synthwave und Darkwave bis Downtempo, Dub, Dub-Techno, Hip-Hop (Boom Bap, Lo-Fi, Trap), Dubstep (mit Wobble-Bass) und Glitch-Hop, dazu 8 Würfel-Arten (Instrumente, Orchester, Verträumt, Dunkel, Minimal, Wild …); Würfeln bei laufender Musik mit Übergang;
  Nachweis in `samples/frei/LIZENZ.md`. Jeder Stil mit eigener Handschrift (Pflicht, Verbote, eigene Würfelregeln – siehe [GENRES.md](GENRES.md)); Dub als Riddim mit Dub-Mischpult (One Drop, Rockers, Steppers, Echo-Würfe, Versionen). Klang-Regal zum Durchstöbern, eigene WAVs dazu
- Synth mit Filter-Hüllkurve, Slide, Sub, Akkorden – von Hüpf-Bass über Acid bis Fläche
- 20 Bauarten je Wurf (Hypnose, Riff, Frage und Antwort, Dreierfigur, Halbzeit, Bruch, Keim …): derselbe Stil, anders gebaut – je Stil-Familie ein eigener Vorrat
- Würfel: Tekk, Hardtekk, Techno, Acid, Psy-Bounce, Psytrance, Dark Psy, Hi-Tech, Psycore, Ambient-Techno – je Track zwölf Muster (Intro, Haupt, Voll, Break und acht Variationen)
- Probe mitschreiben (ab 1.36): läuft im Mischpult/in der Zentrale eine Probe, schreibt die Tekk-Maschine mit (MIDI-Eingang je Kanal, Clock, Thru an DIN/USB, JACK/Lücken/Pegel-Spitze, Bedienung, Würfe, Fehler) – Schalter auch im Menü „Takt und MIDI“; der Probe-Bericht zeigt die Zeile „Tekk: …“; ohne Probe keine Mehrlast
- Ab 1.37: **Eingang (Handpan)** gut sichtbar – MENU ganz oben und ALT + Regler 2 (an/aus, Lautstärke, Pegelanzeige, Hall/Echo-Anteil; öffnet beim Einschalten den Eingang der Soundkarte, ab Werk aus, bleibt über Würfeln und Laden) · **Kette hält** (ZS3 + PLAY oder Knopf im Spielen-Fenster: die Variation läuft in Schleife, nochmal = Kette läuft von dort weiter) · **Synth-Klänge bewerten und ausblenden** („Acid · Säge · hell · scharf“; „raus“ tauscht sofort, MENU → „Verbannte Klänge wieder zulassen“), Unterfamilien mit drei verbannten Klängen kommen seltener, schrille Psy-Effekte in Psycore/Dark Psy halb so oft – siehe ANLEITUNG „Neu in Version 1.37“
- Dub neu (ab 1.35): 22 ausgeschriebene Riddims in vier Spielarten (Roots, Steppers, Ethno-Dub, Digital) bei 124–150 BPM, Skank als voller Akkord aus echten Aufnahmen, zurückgelehntes Timing, Echo-Würfe am Phrasenende, Bandecho im Klang-Kern; Klang-Familie „Welt“ (Tabla, Darbuka, Udu, Sitar, Shehnai, Didgeridoo, Tanpura, Klangschale …) im Regal – siehe GENRES.md und ANLEITUNG „Dub neu“
- Melodie-Engine (ab 1.29): Melodien mit Grund – Akkordtöne auf den Vierteln, Phrasen über vier Takte, ein Hook, der in allen Teilen wiederkehrt, Lead-Arten je Stil (Rolling-Arp, Acid-Riff, Ruf, Stabs, Raser, Zwitscher, Hupe …), über 130 eigene Motive und seltene Zitat-Würfe aus gemeinfreien Melodien (siehe [GENRES.md](GENRES.md))
- Beat bauen mit vier Reglern: Figur (80 fertige Rhythmen und Linien) · Dichte · Drehen · Lebendig; Variation und Auto-Fill
- 7 Werk-Presets (Tekk, Hardtekk, Acid, Dark Psy, Psytrance, Ambient), 16 Synth-Klänge; eigene Klänge und Stimmungen speichern, laden, löschen
- Regler-Bewegungen aufzeichnen (Automation je Muster), Klänge vom USB-Stick holen
- USB-Mikros werden beim Einstecken erkannt und auf den Eingang gelegt (für fast alle Mikros: Rate, Kanäle, Ausweichwege)
- Mikro auf die Pads: aufnehmen, automatisch zuschneiden und zerteilen, jede Aufnahme eine eigene Bank; Singen mit Stimm-Korrektur („Autotune“) am Eingang
- Bühne mit acht Pads in vielen Bänken (Ansagen, Sätze, Weisheiten, Philosophie-Lesungen, „Rausch & Visionen“ (Sätze über Drogen, Rausch und Bewusstsein aus LibriVox-Lesungen), Chops, Hupen, Effekte, Laser – auf die nächste Achtel), Wurfkarte mit Bewertung von Wurf und Übergang, Lied als Zeitleiste
- Halte-Ebenen auf den Tasten (Stumm, Spur, Muster, Bauen, Pads, Schnellgriffe) mit passendem Tastenlicht und Tastenkarte im Bild
- Wächter gegen Hänger: nichts blockiert die Oberfläche; steht sie doch, startet sie allein neu, der Ton läuft weiter
- Akkordfolge (Bass, Acid, Stabs und tonale Samples wandern mit), Lied-Kette mit Wiederholungen, acht Stumm-Szenen im Takt,
  Übergang auf Knopfdruck, Mikro-Timing je Schritt, Psy-Effekt (Phaser, Flanger, Bit-Brecher), Bedienung vom Handy
- ✎ Halten (ab 1.27): Bearbeiten wie an einem Step-Sequencer – die bearbeitete Variation wiederholt sich, Lied-Kette, Regie und Auto-Fill warten, der Takt läuft weiter; andere Variation wählen = dort bleiben; aus = die Kette läuft ab hier weiter (Raster-Knopf „✎ Halten“, PAD + PLAY, BACK; gleich wie in der Handy-App)
- Variationen: antippen spielt sofort (oder nur wählen), Wechsel sofort/Schlag/Takt/Phrase, Play beginnt bei der angezeigten Variation („▶ startet hier“, mit dem Projekt gespeichert), Variationen außerhalb der Kette werden eingebaut oder die Kette ab hier neu gewürfelt (mit Rückgängig)
- Klingt wie ein fertiges Lied (ab 1.15): Liedformen je Stil und Stimmung mit Spannungskurve (Intro, Aufbau, Drop, Breakdown, zweiter Drop, Outro – oder Strophe, Refrain, Bridge), Fills an den Phrasengrenzen, Übergänge zwischen den Teilen (Riser, Rauschfahnen, Snare-Build, Einschlag, Rückwärts-Becken, Bandstopp, Hall-Fahne – im Kern gerechnet), langsame Entwicklung innerhalb der Teile, zwei Takte mit Plan (Frage und Antwort), gehaltene Melodien; die Statusleiste zeigt „Aufbau 2/4 – Drop in 8 Takten“
- Spielen (ein Fenster für Variationen und Live): Filter-Feld zum Anfassen, Fill, Aufbau, Stotter, Break zum Festhalten (F1–F4), Filter, Delay, Hall, Zerre, Pumpen (Sidechain)
- Mikro: Gain −12 … +30 dB vor allem anderen mit Pegelanzeige, Autotune zum Zuschalten (auch als Hotkey), Aufnahmen selbst schneiden (Wellenbild, Vorhören) und auf eigene Pad-Bänke legen
- MIDI-Clock als Master oder Slave; gespielte Noten (Handpan, Keytar) werden mitgehört (Tonart folgt der Handpan auf Wunsch: vorschlagen oder automatisch – Grundton und Leiter aus dem Tonvorrat, mit Hysterese; die Regeln der Stile bleiben), lösen auf Wunsch auch Klänge aus und lassen sich aufnehmen; MIDI-Thru (Standard an): was an den Eingängen ankommt, geht an die Ausgänge weiter, z. B. Handpan an der DIN-Buchse → Synth am DIN-Ausgang, Kanal rein (Filter) und Kanal raus (umschreiben, z. B. 1 → 5) frei wählbar; Noten der Spuren nach außen (Kanal je Spur) nur, wenn eingeschaltet
- Audio-Eingang (Handpan, Mikrofon, Instrument) mit Hall und Delay, Mitschnitt als WAV
- Genres geschärft (ab 1.41): erste Messung der Würfel-Arten Instrumente/Orchester/Verträumt/Dunkel/Minimal/Wild – **Aufnahmen als Melodie und Akkorde stehen vorn** (vorher 5–13 dB zu leise), **Dub-Techno** mit Akkord-Puls und eigenen Klang-Vorräten, Ambient-Techno-Flächen vorn, Techno weniger basslastig
- Eingängigkeit (ab 1.40): **Haken mit Gesicht** – 66 neue Motive mit eigenem Rhythmus, je Track der **beste von fünf** Hook-Kandidaten nach einer Messung (`ohrwurm.py`: Rhythmus kehrt wieder, Profil, Akkordtöne, Kontur, Höhepunkt, Atem, Frage/Antwort, Kopf), fest je Saat; der Hook zieht sich durchs Lied (Intro deutet ihn an, Breakdown hält seine Töne); Messwert auf dem Track-Blatt und im Bewertungs-Tagebuch · `werkzeug/ohrwurm_messen.py`
- Feinschliff (ab 1.39): **Klänge stimmen** (jeder tonale Klang auf den Cent in der Tonart – mitgelieferte Tabelle mit Gegenprobe, eigene Aufnahmen misst ein Hintergrund-Faden am Gerät; Kick auf Grundton/Quinte) · **ein gemeinsamer Raum** je Stil (Vorverzögerung, Hochpass im Rückweg, Ducking durch die Kick, Diffusion) · **Breite je Rolle** (Hats, Flächen, Effekte breit und mono-fest, Bass/Kick/Melodie mittig, Mono-Wächter) · **Mess-Abgleich je Genre** (`werkzeug/abgleich.py`: Lautheit, True Peak, Bänder, Korrelation, Anteil jeder Spur gegen Zielkorridore – daraus Mischregeln im Würfel: Kick-Maß, Melodie vorn, Platz im Spektrum) · **Leben in den Drums** (kein Schlag wie der andere, fest je Saat) – einstellbar unter MENU → „Klang – der Feinschliff“; der Kern rechnet dafür rund 4 % mehr (gemessen am PC: 127 → 133 µs je Block von 5333 µs)
- Mastering auf der Summe (Standard an): klingt wie fertig produziert – Bus-Gruppen mit Mono-Bass und leichtem Kick-Ducking, EQ, Kleber, drei Bänder, Band-Sättigung, Stereo-Breite, Begrenzer (−1 dBTP) und gleichbleibende Lautheit (Auftritt −12 · Zuhause −14 · Club −9 LUFS); Profil je Stil, weich gemorpht
- Tonart frei wählbar – alle Melodien ziehen mit
- WLAN am Gerät: Netze suchen, verbinden, IP-Adresse groß; Passwort über die Bildschirm-Tastatur (QWERTZ, Drehregler als Zusatz) oder bequem am Handy (Fernbedienung)
- Bluetooth: Musik zusätzlich an einen Bluetooth-Lautsprecher oder eine Anlage schicken (Menü → Gerät → 🎧 Bluetooth; braucht ZynSimple 10.0)
- Ruhebild „Teich mit Soundsystem“ nach einer Weile ohne Eingabe (nie · 20 s · 45 s · 1½ min · 3 min): Boxenwand mit riesigem Sub, die Ente aus dem Mischpult, Frosch und Glühwürmchen – bewegt sich nach der echten Lautstärke; die Gans sitzt am Ufer und schaut herum (wahlweise mit Joint), und läuft lange Musik ohne Eingabe, wird es zur Party (nie · 2 · 5 · 10 · 20 min): die Gans tanzt mit Fuchs, Hase, Igel, Eichhörnchen, Eule und Frosch – „Ruhebild jetzt zeigen“ im Menü und als Hotkey
- Verlinkt mit Mischpult (ZynSimple), DJ-Pult, Barden Beats und Bard Hero; Updates von GitHub mit einem Tipp
- Gemeinsame Bibliothek der Zynthian-Apps (zyngemeinsam, ab 1.17): EIN MIDI-Weg für alle Programme (Takt-Quelle, Thru Handpan → Streichfett, Kanäle, Selbsterkennung), dieselbe „Was spielt gerade“-Leiste wie in jeder App, Bühnen-Check (Handpan, Testnote, Takt, Testton, Eingang, USB, Rechner, Speicher), Auftritts-Modus, gemeinsame Tasten-Grundkarte; eine Ersatzkopie liegt bei – fehlt die Bibliothek, läuft alles auf dem eigenen Weg weiter
- Aufnahmen starten und stoppen nur nach 5 s Halten von REC (auch ALT + REC = Mitschnitt, REC + PLAY = Mikro) – ebenso die Touch-Knöpfe „Aufn.“, „Mitschnitt“, „mitschreiben“, „● Mikro“ und „● Aufnehmen“ im Menü (SEL oder Antippen 5 s halten); ein einfacher Druck nimmt nie auf
- Hotkeys und Drehregler gelten auch im Menü: ist ein Menü, eine Liste, das Klang-Regal oder die Hilfe offen, gehören nur Pfeile, SEL, BACK, MENU und Regler 1 dem Menü – F1–F4, ALT + …, PLAY, STOP, TEMPO, REC (5 s), Ebene + Nummer und Regler 2–4 wirken wie auf der zuletzt benutzten Seite (ab 1.20)

## Installieren (per SSH auf dem Zynthian, mit Internet)

```
curl -sL https://github.com/gansklebrig/tekkkeee/archive/refs/heads/main.tar.gz | tar xz -C /root && bash /root/tekkkeee-main/install.sh && tekk-maschine start
```

Anleitung: [ANLEITUNG.md](ANLEITUNG.md) · Das GitHub-Repository für Updates steht in der Datei `REPO`.
