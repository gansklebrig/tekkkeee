# Tekk-Maschine – Anleitung

## Starten und zurück

- Start: im Mischpult (ZynSimple) über die Programme, oder per SSH `tekk-maschine start`.
  Beim allerersten Start werden einmalig Pakete geladen (Internet nötig), der Klang-Kern gebaut und die Klänge berechnet.
- Zurück: **MENU** → „Mischpult (ZynSimple)“. Dort stehen auch DJ-Pult, Barden Beats und Bard Hero.
- BACK 3 Sekunden halten öffnet das Menü ebenfalls.

## Das Bild

| Bereich | Inhalt |
|---|---|
| oben | Start/Stop · Tempo (antippen = Tempo tippen) · INT/EXT · Tonart · Muster · Takt-Punkte · Auslastung · Menü |
| Mitte | die gewählte Ansicht |
| rechts | die vier Drehregler – zeigen immer, was sie gerade ändern. Am Display: hoch/runter ziehen, antippen = drücken |
| unten | fünf Ansichten + Aufnahme |

## Tasten am Zynthian

| Taste | Funktion |
|---|---|
| PAD · CTRL · MIXER · ZS3 · ALT | Raster · Klang · Mischer · Muster · Live |
| PLAY · STOP | Start/Stop · Stop (alle Töne aus) |
| REC | gespielte Noten ins Muster schreiben · ALT+REC = Mitschnitt als WAV |
| F1 · F2 · F3 · F4 | Fill · Aufbau · Stotter · Break – solange gehalten |
| TEMPO | Tempo tippen (3× oder öfter) |
| Pfeile · SEL · BACK | bewegen · setzen/auslösen · zurück zum Raster |
| MENU | Projekt, andere Programme, Takt und MIDI, Eingang, Update |

## Die Ansichten

**Raster** – alle 8 Spuren, 16 Schritte. Leeres Feld antippen setzt einen Schritt. Gesetzten Schritt antippen wählt ihn
aus, nochmal antippen löscht ihn. Regler: 1 Ton (drücken: Slide) · 2 Anschlag (drücken: Akzent) · 3 Länge (drücken:
Wirbel ×2–4) · 4 Chance (drücken: löschen). Spurname = wählen und vorhören, M = stumm. Bei langen Mustern blättert
„Takt 1/2“.

**Klang** – oben die Spur, darunter Seiten mit je vier Reglern. „Spur würfeln“ erfindet nur diese Spur neu. Jede Spur
kann Sample oder Synth sein. „Klang wählen“ zeigt alle Klänge zum Durchhören.

**Mischer** – Pegel ziehen, Solo, Stumm, Summe, Eingangspegel. Regler: Pegel · Pan · Hall · Lautstärke.

**Muster** – 16 Plätze; antippen wechselt im Takt. „Neuen Track würfeln“ fragt nur nach dem Stil. Kopieren, Leeren,
Rückgängig (12 Schritte), Kette (Reihenfolge der Muster als Lied), Tonart, Metronom, Takt von hier/von außen.
Regler: Tempo · Swing · Musterlänge · Länge der gewählten Spur (für versetzte Rhythmen).

**Live** – sechs Flächen zum Festhalten, Filter (Mitte = offen), Delay-Echos, Master-Zerre, Mitschnitt.
Regler: Filter (drücken: Mitte) · Delay-Echos · Hall-Pegel · Transponieren.

## Mit der Band

- **TR-8S gibt den Takt:** Muster → „Takt: von außen (Slave)“. Start/Stop an der TR-8S startet und stoppt die Maschine;
  oben steht dann das erkannte Tempo, „EXT“ leuchtet grün, wenn Clock ankommt.
- **Maschine gibt den Takt:** „Takt: von hier (Master)“ – Clock, Start und Stop gehen an alle MIDI-Ausgänge.
- **Tonart:** Muster → Tonart auf Handpan/Didgeridoo stellen. Bass, Acid und Stabs folgen sofort.
- **Handpan oder Mikrofon durch die Effekte:** MENU → Eingang → Pegel aufdrehen, Hall/Delay nach Geschmack.
- **Externe Synths spielen lassen:** Klang → Seite „Ton“ bzw. „Effekte“ → „MIDI-Kanal raus“ für die Spur setzen.
- **Keytar/Neotone spielt eine Spur:** Spur wählen und spielen; mit REC landen die Noten im Muster.

## Klänge

Ab Werk sind 211 Klänge dabei, sortiert in Kicks, Snares & Claps, Hats & Becken, Percussion, Bass-Töne, Töne & Flächen
und Effekte. 180 davon sind freie Aufnahmen (CC0, gemeinfrei – auch für Auftritte und Veröffentlichungen), die Quellen
stehen in `samples/frei/LIZENZ.md`. Der Würfel greift bei jedem Wurf in diesen Vorrat. Jeder Klang lässt sich im Raster
mit Regler 1 auch in der Tonhöhe spielen – so werden Bass-Töne und Flächen zu Melodien.

### Eigene Klänge

WAV-Dateien (mono oder stereo, beliebige Rate, bis 30 s) nach
`/zynthian/zynthian-my-data/tekkmaschine/samples/eigene` legen. Sie erscheinen in „Klang wählen“ ganz oben.

## Dateien

| Ordner in `/zynthian/zynthian-my-data/tekkmaschine` | Inhalt |
|---|---|
| `projekte` | gespeicherte Projekte (der letzte Stand wird zusätzlich automatisch gesichert) |
| `samples/eigene` · `samples/werk` | eigene und eingebaute Klänge |
| `aufnahmen` | Mitschnitte |

## Updates

MENU → „Nach Updates suchen“. Kanal „Stabil“ bekommt nur Versionen, deren Tests grün sind. Abgebrochene Updates werden
fortgesetzt, alte Dateien räumt „Alte Update-Dateien aufräumen“ weg. Das Repository steht in der Datei `REPO`.

## Wenn etwas nicht geht

`tekk-maschine pruefen` (per SSH) zeigt Pakete, Dienste, JACK, MIDI und das Protokoll.
