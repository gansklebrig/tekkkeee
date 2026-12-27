# Tekk-Maschine

Eine Groovebox für den Zynthian V5. Sie läuft allein im Vollbild, ganz ohne Rechner.
Ein Würfel baut komplette, tanzbare Tracks, von Tekk und Psytrance bis Dub und Downtempo.
Du spielst mit, drehst daran oder lässt sie einfach laufen.

## Was sie kann

- **Würfeln:** 18 Stile (Hardtekk, Psytrance, Dark Psy, Psycore, Techno, Dub, Hip-Hop, Ambient …), jeder Track mit Intro, Aufbau,
  Drop und Breakdown. Zwei Würfe desselben Stils klingen verschieden. Würfeln geht auch bei laufender Musik, mit Übergang.
- **Extra-Spuren:** Zu den acht Spuren kommen vier weitere Instrumente (zweite Melodie, Begleitfigur, Percussion, Halteton oder Akzent),
  die sich im Lied abwechseln. So klingt der zweite Drop anders als der erste.
- **Effekte:** Hall, Echo, Stottern, Gate und Filterfahrten werden mitgewürfelt, je Spur und Liedteil. Häufigkeit einstellbar.
- **Radio:** Die Maschine spielt und würfelt von selbst weiter, ohne Pause. Tonart und Tempo bleiben auf Wunsch fest, damit die Handpan mitspielen kann.
- **Selbst bauen:** 8 Spuren, 16 Muster mit bis zu 64 Schritten, je Schritt Ton, Akzent, Länge, Slide, Wirbel und Chance.
- **Klänge:** über 1000 freie Klänge ab Werk (echte Aufnahmen und Synths), eigene WAVs und USB-Stick dazu.
- **Live:** Filter, Delay, Hall, Zerre, Fill, Stotter, Break, Szenen, Pads mit Ansagen und Effekten.
- **Mit der Band:** MIDI-Clock als Master oder Slave, Handpan und Keytar werden mitgehört, MIDI-Thru, Tonart folgt auf Wunsch der Handpan.
  „Tekk hört zu“ nimmt die Melodie zurück, sobald du spielst.
- **Mikro und Eingang:** Handpan oder Mikro mit Hall und Echo, aufnehmen, zerschneiden, auf Pads legen, Stimm-Korrektur.
- **Fertiger Klang:** Mastering auf der Summe mit gleichbleibender Lautstärke.
- **Vom Handy aus:** Bedienung im WLAN unter `http://<zynthian>:8085`.
- **Sicher auf der Bühne:** Nichts blockiert die Oberfläche. Hängt sie doch, startet sie neu, und der Ton läuft weiter.

Es gibt sie auch als Android-App und als Web-App fürs iPhone (Zweige `android` und `gh-pages`).

## Installieren

Per SSH auf dem Zynthian, mit Internet:

```
curl -sL https://github.com/gansklebrig/tekkkeee/archive/refs/heads/main.tar.gz | tar xz -C /root && bash /root/tekkkeee-main/install.sh && tekk-maschine start
```

Danach holt sie sich Updates selbst (Menü → Gerät → Update). Das Menü sind acht Kacheln – Projekt, Lied, Klang, Mitspielen, Takt & MIDI, Bühne, Programme, Gerät –, jede mit ihrer kurzen Liste. Verlinkt ist sie mit Mischpult, DJ-Pult, Barden Beats und Bard Hero.

## Mehr lesen

- [ANLEITUNG.md](ANLEITUNG.md): Bedienung, Tasten, alle Neuerungen Version für Version
- [GENRES.md](GENRES.md): was jeden Stil ausmacht
- Freie Klänge und Lizenzen: `samples/frei/LIZENZ.md`
