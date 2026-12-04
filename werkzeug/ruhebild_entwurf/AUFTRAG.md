# Auftrag: Ruhebild „Teich mit Soundsystem“ für die Tekk-Maschine

Abgestimmt mit ihm am 4.12.2026 (Chat zu Hotkeys/Ruhebild). **Bitte einbauen** – in die Zynthian-Fassung und danach in die Handy-App (Regel: beide Plattformen gleich halten).

Vorlage: `skizze.svg` (öffnen – Sterne und Glühwürmchen funkeln), `skizze.png`, Maße und Farben in `skizze_bauen.py`.
Die Ente und der Teich gibt es schon im Mischpult (ZynSimple, `zynsimple/screen.py`: `draw_idle`, `_teich`, und das wandernde Tastenlicht ab „Tasten im Ruhebild“). Sein Wunsch: genau diese Ente, „sehr sweet“.

## Was zu sehen ist

- **Nachthimmel** mit Mond und Sternen, die **minimal funkeln** (jeder Stern im eigenen langsamen Takt, nur über den Boxen).
- **Boxenwand über die ganze Breite hinter dem Teich**, die Boxen stehen **vollständig auf dem Ufer** – nichts wird vom Teich abgeschnitten.
  - **Mitte: ein riesiger Sub** (Treiber etwa doppelt so groß wie die anderen), darauf ein breites Topteil (Horn zwischen zwei Mitteltönern), als Krone ein flaches Horn mit **Discokugel** auf einem Stab.
  - **Ringsum verschieden hohe Stapel** (Skyline statt glatter Wand): außen schlanke Säulen mit kleinen Line-Array-Reihen, Doppel-Sub-Türme, Kisten mit zwei kleinen Subs nebeneinander, Hochtöner-Hörner oben.
  - Bei jedem Start die Seitenstapel leicht neu zusammenwürfeln (Riese bleibt in der Mitte), damit es nicht immer gleich aussieht.
- **Deko:** Lichterkette in Bögen von Stapelspitze zu Stapelspitze (warme Lämpchen in Gold, Rosa, Orange, Gelb, Grün), Topfpflanze links oben, Kerze mit Nachtfalter rechts oben, Aufkleber: Herz, Stern und ein **dezentes „161“** (klein, verblichen, schräg).
- **Eingewachsen:** Gras, Schilf, Rohrkolben und Büsche wachsen ein Stück vor die unteren Boxen, Efeu rankt an den Außenstapeln und an der Seite des Riesen hoch.
- **Teich** vorn (dunkles Moosgrün, kein Blau), Seerosenblätter, eine Seerose, **die Ente** schwimmt gemächlich hin und her, **ein Frosch** am linken Rand, **Glühwürmchen** über Ufer und Wasser, Schilf an beiden Rändern.
- Kleine **Bernstein-Lampe** an einer Box = Bereitschaft.

## Was sich bewegt („mehr Leben“)

- Ohne Musik: das Soundsystem „schläft“ (nur die Bernstein-Lampe glimmt), alles andere lebt leise: Sterne funkeln, Glühwürmchen schweben und glimmen, Schilf und Gras wiegen sich leicht, die Kerze flackert, der Falter kreist, der Frosch blinzelt ab und zu und hüpft selten ins Wasser und wieder raus (kleiner Platscher mit Ringen), die Ente schwimmt und taucht manchmal kurz den Kopf ein.
- Mit Musik (nach der echten Lautstärke – „vielleicht spielt sie nur ganz leise“): die Sub-Membranen pumpen leicht im Takt (bei leiser Musik nur ein Zucken), Wasser kräuselt sich vor der Wand im Takt, Lichterkette pulsiert, Discokugel wirft ein paar Lichtpunkte, der Frosch nickt mit, Glühwürmchen werden etwas munterer, ab und zu treibt eine kleine Note zum Teich. Nie wild – es bleibt ein Ruhebild.

## Bedienung und Regeln

- Erscheint nach einer Zeit ohne Eingabe; Einstellung „Ruhebild nach: nie · 20 s · 45 s · 1½ min · 3 min“ (Standard wie im Mischpult 45 s).
- Die erste Taste/Berührung/Reglerdrehung holt nur das Pult zurück und löst nichts aus. Die Musik läuft ungestört weiter.
- **Tastenlicht** wie im Mischpult-Ruhebild: ein weiches Licht wandert über die Tasten, Nachbarn glimmen mit; bei Musik pulsiert es dezent im Takt. Kein Blau. (Über `karte()` bzw. die eine Licht-Quelle, nicht nebenher.)
- **Sparsam:** Himmel, Wand, Ufer einmal auf eine Surface vorzeichnen; pro Bild nur Membranen, Ente, Frosch, Wasser, Lichter, Sterne neu. Etwa 8–10 Bilder pro Sekunde, keine Last im Ton-Faden. Im Auftritts-Modus erlaubt (ist nur Bild), Dauertest-Vertrag beachten.
- Beamer (1280×720) und Display (800×480) über `S()` skalieren.

## Abschluss

- `VERSION` erhöhen, `ANLEITUNG.md` „Neu in Version …“, Test (Ruhebild ohne Bildschirm zeichnen, Bildschirmfoto als Artefakt; Zufallstest kommt nicht in eine Sackgasse).
- Handy-App: dasselbe Bild (Canvas), eigene Einstellung, nachziehen und dort testen.
- Danach diesen Ordner `werkzeug/ruhebild_entwurf/` gern löschen.
