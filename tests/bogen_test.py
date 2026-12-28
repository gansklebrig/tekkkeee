#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lange Bögen und zweite Stimme (ab 1.44).

  1. „Kurz“ ist das alte Verhalten: dieselbe Saat gibt Note für Note den Track von 1.43 (Prüfsummen in kurz_referenz.json),
     und der Schritt, der Bögen und zweite Stimme dazulegt, ändert am Track nichts.
  2. Bögen: je Stil die richtige Länge und eine seiner Formen, fest je Saat; nie länger als der kürzeste Liedteil der Variation;
     ein Höhepunkt; der Hook kehrt wieder; die Periode schließt im vollen Teil und bleibt davor offen; alle Töne in der Leiter –
     auch in den Tonarten der Handpan (D Moll, Phrygisch/Kurd, Hijaz, Dorisch, Pentatonik).
  3. Zweite Stimme: je Stil eine seiner Arten, nie Parallelen in der Psy-Familie; keine Stimmkreuzung, keine Sekunde auf schwerer
     Zeit, kein Halbton gegen den Bass, keine Akzente; „im Drop“ nur in den vollen Teilen.
  4. Projekt: alte Dateien laden unverändert (= Kurz, zweite Stimme aus), Speichern → Laden verlustfrei, Beschädigtes fällt weg,
     von Hand geänderte Melodie lässt den Bogen ruhen.
  5. Kern: der Bogen spielt statt der Melodie des Musters (16 Takte), Umschalten gilt ab dem Phrasenende, die zweite Stimme
     klingt nur, wenn sie an ist, und schweigt mit der Melodie; Unsinn wird abgewiesen; Rechenlast.
  6. Regie: Filter, Pegel und Hall der Melodie folgen dem Bogen – nur in der Spielmethode „Bögen“.

  python3 tests/bogen_test.py            prüfen
  python3 tests/bogen_test.py --referenz die Prüfsummen neu schreiben (nur wenn der Würfel für „Kurz“ ABSICHTLICH geändert wurde)"""
import copy
import ctypes
import hashlib
import json
import os
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
TMP = tempfile.mkdtemp(prefix="tekk-bogen-")
os.environ.update(TM_DATEN=TMP, TM_TON_SHM=TMP + "/zustand", TM_UI_SOCK=TMP + "/ui", TM_TON_SOCK=TMP + "/ton")

import bogen  # noqa: E402
import generator  # noqa: E402
import geschmack  # noqa: E402
generator.LIED_LAENGE = "kurz"                           # (die Referenz und die Bogenlängen gelten für die Liedform, wie sie dasteht)
import klang  # noqa: E402
import melodie  # noqa: E402
import modell as M  # noqa: E402
import ohrwurm  # noqa: E402
import regie  # noqa: E402
import zweit  # noqa: E402

REFERENZ = os.path.join(HIER, "kurz_referenz.json")
SAATEN_REF = (1, 2, 3, 7, 11, 23)
NEU = ("spielmethode", "zweitstimme", "bogen", "zweit", "extra", "extras", "motiv", "signatur", "b_teil", "verlauf")
fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


def summe(p):
    """Prüfsumme der NOTEN des Tracks (ab 1.46): jede Variation Schritt für Schritt (Anschlag, Ton, Länge, Chance, Wirbel, Bindung,
    Versatz), Längen, Lied-Kette, Akkordfolge, Tonart, Tempo, Liedform, Lead-Art und Motiv, dazu die Namen der Spuren und welche
    Aufnahmen spielen. Die Regler der Synth-Stimmen (Welle, Filter, Resonanz, Oktave …) gehören nicht dazu: 1.46 stellt sie mit
    Absicht dunkler und wärmer ein – „Kurz = 1.43“ heißt seitdem: dieselben Noten, nicht mehr derselbe Klang. Die Referenz wurde
    mit dieser Funktion am unveränderten Stand 1.45 gezogen (dort war „Kurz“ Wert für Wert der Track von 1.43) und ab 1.49 für die
    Psy-Familie neu gezogen: dort deutet das Intro den Hook wieder an (1.42/1.43 war das abgeschaltet, weil das Intro zu laut
    wurde – die Ursache lag im Mastering und ist behoben, siehe ANLEITUNG „Neu in Version 1.49“). Betroffen waren genau die
    56 Würfe der fünf Psy-Stile; alle anderen 160 blieben Wert für Wert gleich.
    Ab 1.101 neu gezogen, weil keine Synth-Melodie mehr über D6 steigt (melodie.decke – in Psycore lagen 15 % der gespielten Töne
    über C6, der Nutzer hörte sie als „hochschrill“). Beleg über genau diese 216 Würfe:
      * Mit TM_LEAD_DECKE=0 sind **216 von 216** Würfen Wert für Wert die von 1.100 – es gibt keine zweite Ursache.
      * 163 Würfe sind auch so unverändert. In den 53 anderen liegen 1017 Melodietöne **genau eine Oktave (oder zwei)
        tiefer**, dazu 12 Akkord-Schläge eine Oktave (sie weichen der Melodie aus). Anschlag, Länge, Chance, Wirbel, Bindung und
        Versatz bleiben. Fast alle stehen
        im Gipfel und in den beiden Aufbauten (Plätze 8, 9 und 12). Kette, Akkorde, Tonart, Form und alle anderen Spuren: gleich.
      * Die Extra-Spuren (extra.py) gehen nicht ein: Sie ziehen aus einem eigenen Würfel und stehen neben dem Track.
    Ab 1.64 neu gezogen, weil der Track-Charakter jetzt auch den Groove trägt (generator._charakter_groove): Snare, Hats und
    Percussion liegen je nach Charakter einen Hauch vor oder hinter dem Schlag. Das ändert am Track ausschließlich den
    **Versatz** (Feld 7 der Schritte auf den Spuren 1 bis 3). Nachgeprüft über alle 18 Stile × 6 Saaten: mit auf null gesetztem
    Versatz ist der Track in 108 von 108 Würfen Wert für Wert derselbe wie in 1.63; der Versatz selbst wandert im Mittel um
    3,9 % und höchstens 15 % eines Sechzehntels (bei 170 BPM rund 3,5 bzw. 13 ms). Anschläge, Töne, Längen, Chance, Wirbel und
    Bindung sind unverändert.
    Ab 1.67 neu gezogen, weil der Bass jetzt einen Bogen über das ganze Lied hat (bassbogen.py): die Bassfigur entwickelt
    sich über die Teile, statt vom Intro bis zum Outro dieselbe zu bleiben. Beleg, dass sonst nichts anders ist – beide
    Stände (1.65 und 1.67) wurden über dieselben 216 Würfe (18 Stile × 6 Saaten × frei/D Moll) Feld für Feld verglichen,
    mit genau den Angaben, die in diese Prüfsumme eingehen:
      * In **216 von 216** Würfen ist das einzige veränderte Feld `muster[*]["spuren"][4]` – die Bass-Spur. Kick, Snare,
        Hat, Percussion, Melodie, Akkorde und Effekte sind Schritt für Schritt gleich, ebenso Längen, `tlen`, Lied-Kette,
        Akkordfolge, Tonart, Tempo, Liedform, Bauart, Würfel-Art, Lead-Art, Motiv und die Besetzung der Spuren.
      * 12 Würfe sind ganz unverändert: das sind die 12 Dub-Würfe – dort ist der Bass Ton für Ton ein Riddim aus der
        Sammlung, und der Bogen lässt ihn in Ruhe (bassbogen.OHNE_BOGEN).
      * Innerhalb der Bass-Spur: von 3456 Variationen bleiben 1888 (55 %) unverändert; die Zahl der Basstöne steigt von
        26 181 auf 27 399 (+4,7 %). Geändert haben sich Anschlag (5742 Schritte), neue Töne (2376), Länge (2254), Tonhöhe
        (1235), Töne weg (1158) und Versatz (414 – der Triolen-Bass bei Hi-Tech und Psycore). Chance, Wirbel und Bindung
        sind in keinem einzigen Schritt anders.
    Ab 1.69 neu gezogen, weil der Bass-Bogen die Handschrift der ruhigen Stile und der Wellen nicht mehr überschreibt
    (bassbogen.STUFEN_TABU und die Längen-Zusage für die ruhige Familie). Nachgeprüft über alle 18 Stile × 3 Saaten: ohne die
    Bass-Spur ist der Track in 54 von 54 Würfen Wert für Wert derselbe wie in 1.68; geändert hat sich die Bass-Spur in 15
    Würfen, und zwar ausschließlich in Ambient-Techno, Downtempo, Dub-Techno, Synthwave und Darkwave – genau den Stilen, deren
    Genre-Prüfungen (tests/melodie_test.py: „der Bass klingt länger und wärmer“, „groove ≥ 95 %“, „keine Zufallstreffer
    zwischen den Bass-Tönen“) vorher fielen.
    Ab 1.70 neu gezogen, weil in den ruhigen Stilen, den Wellen und Dub ein voller Teil nicht mehr länger gewürfelt wird
    (generator.DROP_NICHT_LAENGER – sonst deckte der doppelt so lange Höhepunkt den Raum zu, siehe ANLEITUNG „Neu in
    Version 1.70“). Beleg über genau diese 216 Referenz-Würfe:
      * Schaltet man **allein die Drop-Grenze** ab (DROP_NICHT_LAENGER = ()), sind **216 von 216** Würfen Wert für Wert die
        von 1.69 – es gibt also keine zweite Ursache. Der neue Kick-Charakter (generator.KICK_ARTEN) ändert an den Noten
        nichts: er stellt nur die Regler der Kick-Stimme, und die gehören wie alle Stimmen-Regler nicht zu dieser Prüfsumme.
      * 162 der 216 Würfe bleiben auch so unverändert. Von den 54 anderen ändert sich **ausschließlich** `kette_n` (die
        Längen der Lied-Teile); `muster`, `len`, `tlen`, `kette`, `akkorde`, `grundton` und `skala` sind in allen 216 Würfen
        gleich, der Inhalt der Muster in keinem einzigen Wurf anders.
      * Betroffen sind genau die fünf Stile mit der neuen Grenze: Ambient-Techno 8, Downtempo 12, Dub-Techno 12,
        Synthwave 12, Darkwave 10 Würfe.
    Dazu kommt in 1.70 die zweite Korrektur an der Halbzeit: in Tekk und Psytrance verbietet das Genre die Halbtakt-Snare
    (genres.py), deshalb bleibt die Snare dort im Raster stehen, während Kick, Hats und Percussion auf halbe Zeit gehen
    (generator.HALBZEIT_SNARE_BLEIBT). Beleg, wieder über genau diese 216 Würfe:
      * **206 von 216** Würfen sind davon gar nicht berührt. Die 10 anderen sind genau die 10 Tekk- und Psytrance-Würfe,
        die überhaupt eine Halbzeit bekommen (Tekk 4, Psytrance 6) – kein weiterer.
      * Anders ist in ihnen **allein das Muster der Halbzeit** (Platz 4 oder 5, nie ein anderer): dort behält die Snare
        alle ihre Schläge (5 statt 2 bzw. 6 statt 3), und die Hats ändern in vier Würfen nur ihren **Versatz** – der
        Groove-Wächter (groove_entzerren) weicht dem neuen Nachbarn aus. Kette, Akkorde, Tonart, Längen und alle
        übrigen zwölf Muster sind Schritt für Schritt gleich.
    Ab 1.73 noch einmal neu gezogen: das Leiserspielen geschieht jetzt **vor** den Spielweisen, damit die zweite Stimme der
    endgültigen Linie folgt (sonst kam beim späteren „Spielweisen neu rechnen“ eine andere zweite Stimme heraus –
    tests/synth_bann_test.py). Geändert hat sich dadurch nur, dass die zweite Stimme der leiseren Linie folgt; stellt man die
    Regel still (AUFBAU_LINIE_LEISER = 1.0), tut sie nichts, und der Wurf ist Wert für Wert der von 1.71.

    Ab 1.72 noch einmal neu gezogen, weil eine dichte Linie im Aufbau jetzt leiser spielt (generator.aufbau_zaehmen – sonst war
    der Aufbau der lauteste Augenblick des Liedes, lauter als der Drop; tests/liedteil_test.py). Beleg über genau diese 216 Würfe:
      * Mit stillgelegter Regel (AUFBAU_LINIE_LEISER = 1.0) sind **216 von 216** Würfen Wert für Wert die von 1.71 – es gibt
        keine zweite Ursache.
      * 106 der 216 Würfe sind auch ohne das Stilllegen unverändert. In den 110 anderen ändert sich **ausschließlich die
        Anschlagstärke** von 1459 Tönen, und zwar immer nach unten; Noten, Lagen und Zeiten bleiben, wie sie waren.
      * Berührt sind nur die beiden Aufbau-Variationen (Platz 9 in 29, Platz 12 in 90 Würfen) und darin nur die Linie und die
        Stabs (Spur 5 und 6). Kein Trommel-Schlag, keine Kette, keine Tonart.

    Ab 1.71 neu gezogen. Zwei Dinge haben sich geändert, und **nur** diese zwei:
      1. Die Tonleiter kommt aus einer Gewichtstabelle je Stil (generator.LEITER_FAMILIE / LEITER_STIL), und vier Leitern sind
         dazugekommen (Lokrisch, Doppelharmonisch, Ganzton, Mixolydisch).
      2. Nach dem Bass-Bogen zieht die Melodie wieder aufs Raster des Basses nach (melodie.raster_nachziehen): seit 1.67
         schreibt der Bass-Bogen die Bassfigur um, **nachdem** die Melodie schon gegen die alte gerichtet war – einzelne
         Melodie-Noten landeten dadurch auf einer Bass-Nebennote.
    Beleg, über genau diese 216 Würfe gerechnet (18 Stile × 6 Saaten, frei und in D Moll):
      · Schaltet man beides ab – die Leiter von 1.70 erzwungen (generator.leiter_wuerfeln vorübergehend ersetzt, damit der
        Würfel genauso rollt wie im Betrieb) und melodie.raster_nachziehen auf „tut nichts“ –, dann sind **216 von 216 Würfen
        Wert für Wert die von 1.70**. Es gibt also keine dritte Ursache.
      · 108 der 216 Würfe sind auch ohne dieses Abschalten unverändert. Von den 108 Würfen mit freier Tonart unterscheiden sich
        90, davon 83 mit einer anderen Leiter und 7 nur durch den Raster-Nachzug; von den 108 in D Moll unterscheiden sich 18,
        alle nur durch den Raster-Nachzug (dort wird keine Leiter gewürfelt).
      · Der Raster-Nachzug rückt über alle 108 freien Würfe zusammen **100 Noten** (im Mittel eine je Wurf) um ein Sechzehntel.
        Gerückt wird dabei nie eine einzelne Note, sondern immer ein ganzes Sechzehntel des Takts über alle Variationen – sonst
        zerfiele die Treue des Motivs (genres.py: „die Melodie ist ein Motiv“). Töne, Längen, Anschlag und alles andere bleiben
        unberührt. Gemessen (melodie.messen „kollision“, 24 Saaten je Stil) sinken die Zufallstreffer zwischen den Bass-Tönen:
        Downtempo 2,4 → 0,4 %, Techno 2,5 → 1,3 %, Hardtekk 2,1 → 0,7 %, Tekk 2,1 → 1,6 % – alle unter der Grenze von 2 %.
    Ab 1.76 neu gezogen, weil der **Aufbau jetzt den Hook zitiert** (melodie._steigend, melodie._steigend2): im ersten Takt
    steht ein Takt des Hooks unverändert, im zweiten steigt er durch den Akkord. Bis 1.74 lief im Aufbau eine halbe Motiv-Zelle
    viermal versetzt bzw. eine reine Tonleiter-Treppe – gemessen war das Thema dort in 14 % der Aufbau-Variationen zu erkennen,
    im Drop in 91 %; im Aufbau lief also etwas, das sonst nirgends im Lied vorkommt. Jetzt sind es 61 %.
    Beleg über genau diese 216 Würfe (18 Stile × 6 Saaten, frei und in D Moll):
      * Stellt man das Zitat still (melodie.AUFBAU_ZITAT = False, dann baut der Aufbau wieder genau wie 1.74), sind
        **216 von 216** Würfen Wert für Wert die von 1.74 (und damit von 1.75: dort wurde nur die Bildrate geändert) – es gibt
        keine zweite Ursache.
      * In **195 von 216** Würfen sind **allein die beiden Aufbau-Plätze** anders (Platz 9 in 176, Platz 12 in 204 Würfen).
      * In den übrigen 21 Würfen wirkt die neue Linie auf die Stimmen, die sie lesen: Platz 11 in 13 Würfen, die Plätze 3, 6, 7
        und 8 in je 4, Platz 2 in 2 (beides derselbe Psytrance-Wurf, Saat 2, frei und in D Moll). Zwei Wege führen dahin, beide
        gewollt: melodie.raster_nachziehen zieht ein ganzes Sechzehntel **aller** Variationen aufs Raster des Basses, wenn die
        neue Aufbau-Linie dort auf eine Bass-Nebennote fällt (nie eine einzelne Note – sonst zerfiele die Treue des Motivs),
        und der Groove-Wächter lässt Hats und Percussion dem neuen Nachbarn ausweichen.
      * Gezählt über alle 216 Würfe: die Aufbau-Linien tragen 4156 → 4284 Töne (+3 %). Kette, Längen, Akkorde, Tonart, Tempo,
        Liedform, Bauart, Lead-Art, Motiv und die Besetzung der Spuren sind in **allen** 216 Würfen unverändert.

    Ab 1.78 neu gezogen, weil die beiden **Haupt-Groove-Plätze jetzt den Keim des Hooks tragen** (melodie.GROOVE_KEIM) und
    weil in den ruhigen Stilen der Bass nur noch in den vollen Teilen antwortet (generator.RUHIG_BASS_NUR_VOLL). Bis 1.77
    standen die Plätze 1 und 4 in fast jedem Wurf ganz ohne Melodie da (gemessen 12 von 12 Würfen in Dark Psy, Techno, Dub und
    Darkwave): In diese Liste kamen nur Plätze, in denen schon Noten lagen – die Engine schrieb dort also nie etwas hin,
    obwohl ihre eigene Rollen-Tabelle „keim“ und „keim2“ vorsieht. Über ein ganzes Lied lief das Thema dadurch nur über 57 %
    der gespielten Takte (werkzeug/liedgefuehl.py, Maß „thema“); jetzt sind es 69 %.
    Beleg über genau diese 216 Würfe:
      * Mit beiden Schaltern aus (melodie.GROOVE_KEIM = False, generator.RUHIG_BASS_NUR_VOLL = False) sind **216 von 216**
        Würfen Wert für Wert die von 1.77 – es gibt keine dritte Ursache.
      * Die Melodie-Töne auf den Plätzen 1 und 4 steigen über alle 216 Würfe von 862 auf 3598. Der Keim bleibt dünn: höchstens
        vier Anschläge je Takt (melodie.KEIM_DICHTE), in den ruhigen Stilen zwei, und er spielt 15 % leiser als eine volle
        Melodie – sonst war der Teil vor dem Drop zu laut (tests/liedteil_test.py: Downtempo Saat 21) und die untere Mitte zu
        voll (tests/abgleich_test.py).
      * 182 der 216 Würfe unterscheiden sich. Nur in 12 davon sind **allein** die Plätze 1 und 4 anders: Eine Melodie, wo
        vorher keine war, verschiebt die Würfelketten der Schritte, die danach über die Noten laufen (Antwort, Anschlag,
        Groove, Handschrift) – darum liegen in vielen Würfen auch Hats und Percussion anders. Die Muster bleiben dabei gültige
        Muster desselben Stils: alle Genre-Prüfungen, der Mess-Abgleich und die Vielfalt sind unverändert (werkzeug/vielfalt.py:
        45,4 % vorher wie nachher, Zwillinge 3,0 %).
      * Kette, Längen, Akkorde, Tonart, Tempo, Liedform, Bauart, Lead-Art, Motiv und die Besetzung der Spuren sind in allen
        216 Würfen unverändert (nur das Feld „muster“ ist anders).

    Ab 1.80 neu gezogen, weil ein Aufbau jetzt **zweistufig** sein kann (generator.AUFBAU_ZWEI): Hinter die eine Aufbau-
    Variation kommt die andere – erst die dünnere Stufe, dann die dichtere. Bis 1.79 standen alle 379 Aufbau-Bausteine aller
    594 Liedformen auf **zwei Takten**, und gemessen waren Aufbau-Teile im Schnitt 8 bis 9 Takte lang, davon aber nur 1,9
    Takte wirklich Aufbau – der Rest war eine nackte Variation davor. Jetzt sind es 2,55 Takte; 101 von 297 Aufbau-Teilen sind
    zweistufig. Wiederholt wird dabei nichts: Die beiden Plätze tragen verschiedene Muster, und jeder läuft genau einen
    Durchlauf (tests/kern_test.py: „kein Aufbau wird wiederholt“).
    Beleg über genau diese 216 Würfe:
      * Mit AUFBAU_ZWEI auf null sind **216 von 216** Würfen Wert für Wert die von 1.79 – es gibt keine zweite Ursache. Der
        Entscheid zieht einen **eigenen** Würfel (f"{stil}/{saat}/aufbau-zwei"), damit der Würfel der Liedform genauso
        weiterrollt wie bisher.
      * 78 der 216 Würfe unterscheiden sich, und in **allen 78** sind ausschließlich `kette` und `kette_n` anders: kein
        Muster, keine Melodie, kein Klang, keine Tonart, kein Tempo. Die Kette wächst im Mittel von 10,90 auf 11,31 Einträge.
      * Zwei Bedingungen halten die Energiekurve gerade: Die zweite Stufe kommt nur, wenn der Aufbau der letzte Baustein
        seines Teils ist, und nur, wenn sie mindestens so dicht ist wie das, was im selben Teil davor lief.

    Möglich ist der erste Beleg, weil der Würfel `r` des Wurfs an der alten Stelle weiter genau so zieht wie bis 1.70 und das
    Ergebnis wegwirft (generator._leiter_alt_ziehen); die Leiter selbst kommt aus einem eigenen Würfel (f"{stil}/{saat}/leiter").
    Unabhängig von der Python-Fassung: keine gerundeten Kommazahlen-Summen (melodie.punkte bleibt draußen).
    Beleg 1.85 (Durchlauf): Mit `generator.DURCHLAUF_BOGEN = False` sind 214 der 216 Würfe Wert für Wert die von 1.84. Anders
    sind nur Ambient-Techno/7 (frei und in D Moll) – der einzige Wurf der Referenz mit der Liedform „Durchlauf“ in einem der
    drei ruhigen Stile. Dub hat eine eigene Form desselben Namens und ist ausgenommen (`generator.FORM_BOGEN_STILE`).
    Die vier Dub-Würfe, die sich gegenüber der Referenz von 1.80 geändert hatten (Dub/3 und Dub/11, je frei und in D Moll),
    stammen aus 1.82: Dort bekamen die Formen „Showcase“ und „Steppers“ den Riddim mit Wurf (`#1/14 #4/2`), weil
    tests/genre_identitaet_test.py zu Recht verlangt, dass in jedem Dub-Wurf auf den Riddim die Version mit dem Echo-Wurf
    folgt. Die Formen sind dadurch 14 statt 16 bzw. 13 statt 14 Einträge lang, und über die Länge wählen diese beiden Saaten
    eine andere Form.

    Beleg 1.86 (Swing und Wellen-Handschrift): Der gestreute Swing ändert **keinen einzigen** der 216 Würfe – er ist ein
    Spielwert des Kerns, keine Note. Die halbe Groove-Handschrift für die Wellen ändert 20 Würfe, und zwar ausschließlich
    Synthwave (8) und Darkwave (12), also genau die Familie „welle“; mit `generator._GROOVE_STAERKE = {"welle": 0.0}` sind auch
    diese 20 Wert für Wert die von 1.85. Geändert ist in ihnen allein Feld 7 der Trommelspuren (der Versatz je Schritt in % eines
    Sechzehntels) – kein Ton, keine Länge, keine Kette.

    Beleg 1.88 (zweite Phrasenlänge): Mit den alten Einträgen in `bogen.STIL` – also je Stil wieder nur eine Länge – sind alle
    216 Würfe Wert für Wert die von 1.87. Geändert ist nur, welche der beiden Längen ein Wurf bekommt; die Längen selbst, die
    Bogen-Formen und alles andere bleiben. Gemessen: Melodie-Vielfalt im Mittel 52 → 58 %, Eingängigkeit unverändert 93 %.

    Beleg 1.89 (Bruch sparsamer): Mit `generator.BRUCH_SPARSAM = False` sind 212 der 216 Würfe Wert für Wert die von 1.88.
    Anders sind nur Psy-Bounce/7 und Tekk/23 (je frei und in D Moll) – die beiden Referenz-Würfe mit der Bauart „Bruch“ in
    einem Stil, dessen Genre die durchlaufende Viertel-Kick verlangt. Dort bleibt jetzt „Haupt 3“ gerade.

    Ab 1.93 neu gezogen, weil das **Aufbau-Muster vier Takte lang** ist. Bis 1.92 war es zwei Takte lang, ein Aufbau-Teil aber
    sechs bis zehn Takte – das Muster lief darum zwei- bis fünfmal hintereinander durch. Genau das hat der Nutzer gemeldet:
    „zweimal nacheinander den gleichen Aufbaumoment, das klingt falsch“. Jetzt trägt der Aufbau vier Takte: Der Wirbel steigt
    über die ganze Länge, die Melodie steigt über vier Takte durch (melodie._vier_takte), Hats, Linie und Fläche tragen das
    Bett zweimal, die Filterfahrt läuft über alle vier Takte, und der Baustein direkt davor läuft nur noch einen Durchlauf –
    oder entfällt, wenn er dichter wäre als der Aufbau. Zwei Behelfe aus der Zeit des kurzen Aufbaus sind damit aus: der
    zweistufige Aufbau (1.80) und die zwei Wirbel-Blöcke der Regie (1.92).
    Beleg über genau diese 216 Würfe:
      * Mit `TM_AUFBAU_VIER=0` – dem gemeinsamen Schalter von `generator.AUFBAU_VIER_KETTE`, `melodie.AUFBAU_VIER` und
        `regie.WIRBEL_ZWEI_BLOECKE` – sind **204 von 216** Würfen Wert für Wert die von 1.92. Die Formeln für `wirbel` und
        `wirbel2`, die Zähmung der Trommeln und die beiden Melodie-Regeln stehen dafür in beiden Fassungen im Quelltext.
      * Dubstep bleibt bei zwei Takten (`modell.AUFBAU_VIER_AUS`): Dort ist der Aufbau fast leer – zwei Snare-Schläge, ein
        paar Hi-Hats, kein Bass, keine Kick. Vier Takte davon heben den **Anteil** des Präsenz-Bands an der Gesamtenergie um
        gut ein dB (werkzeug/abgleich.py misst Anteile, nicht Pegel – darum hilft kein Leisermachen), und Dubsteps Korridor
        ist eng: höchstens −14,75 dB. Über sechs Saaten gemessen lag der Stil mit vier Takten durchweg 1 bis 1,5 dB darüber
        (Saat 27: −13,6 statt −15,9). Gemeldet hatte der Nutzer den doppelten Aufbaumoment für Tekk, Dark Psy und Psycore.
      * Die anderen 12 sind **alle** Darkwave und kommen nicht vom Aufbau, sondern von einer Genre-Pflicht: Darkwave teilte
        sich die Bogen-Formen mit Synthwave, für das der Oktav-Sprung im Bass die Handschrift ist – und die Familie „welle“
        setzte „treiber“ ohnehin auf „oktav“ um (bassbogen.STUFEN_TABU). Damit hüpfte Darkwaves Bass in Oktaven, was sein
        Genre gerade ausschließt (genres.py: „Oktav-Hüpfer im Bass – das ist Synthwave“). Aufgefallen ist das erst jetzt: Weil
        der Vorlauf vor dem Aufbau kürzer ist, wiegen die vollen Teile im Wurf etwas schwerer, und zwei von 40 Würfen
        rutschten über die Grenze von 15 %. Jetzt ersetzt `bassbogen.OKTAV_ERSATZ` die Stufe für Darkwave durch „wende“, und
        `bass_anders=("tief",)` hält auch die Bauart „Anderer Bass“ in Darkwaves Handschrift.
      * Gemessen über alle 422 Aufbau-Teile der 301 Liedformen: Vorher war der Teil in **408** von 422 Fällen länger als das
        Muster – am häufigsten 8 Takte (153) oder 10 Takte (189) bei zwei Takten Muster, also vier- bis fünfmal derselbe
        Aufbaumoment. Jetzt sind **325** der 422 Teile genau vier Takte lang: ein einziger Durchlauf, keine Wiederholung.
        Länger sind nur noch 83, und das mit Absicht: 8 (17), 12 (34), 16 (18), 32 (12) und 48 Takte (2) – die langen
        Steigerungen von Formen wie „Treppe“ und „Mauer“, über die die Regie ihre Riser und Filterfahrten zieht
        (regie.STEIGUNG_UEBER_AUFBAU). Mehr als vier Takte kann ein Muster nicht tragen: `modell.NSTEP` ist 64 Schritte.
      * Die Energiekurve steigt in jedem Aufbau-Teil durch (tests/lied_test.py), und kein Aufbau ist lauter als sein Drop
        (tests/liedteil_test.py) – dafür sorgt die Rampe über das Muster (generator.AUFBAU_RAMPE, 0,72 → 1,15).

    Ab 1.94 neu gezogen – vier Schritte, jeder mit eigenem Schalter; mit `TM_KEIM3=0 TM_AUFBAU_OKTAVE=0 TM_VORLAUF_NACKT=0
    TM_LEADS_FLACH=0` sind **216 von 216** Würfen Wert für Wert die von 1.93 (nachgemessen):
      * `TM_KEIM3=0` – Platz 5 („keim3", die dritte Haupt-Variation) dünnte bis 1.93 so aus, dass nur die **erste Takthälfte**
        stehen blieb. Damit verschwand das Thema aus der zweiten Hälfte, und gemessen trug der Platz das Thema in 8 von 12
        Synthwave-Würfen nicht mehr. Jetzt bleibt je **Schlag** der erste Ton: ebenso dünn, aber über den ganzen Takt – genau
        das, woran das Maß „thema" das Thema erkennt (werkzeug/liedgefuehl.py). Gemessen: Platz 5 ohne Thema 8 → 1 von 12
        (Synthwave), 5 → 3 (Dark Psy), 5 → 2 (Hi-Tech); Maß „thema" im Mittel 93,6 → 94,2 %. Ändert 186 der 216 Würfe.
      * `TM_AUFBAU_OKTAVE=0` – die zweite Hälfte des vier Takte langen Aufbaus stand zwei Akkord-Sprossen höher; aus dem
        Grundton wurde die Quinte, und das Thema war dort nicht mehr zu hören (Aufbau-Plätze ohne Thema: 32/116 in 1.92,
        41/116 mit zwei Sprossen). Drei Sprossen sind eine **Oktave** – dieselben Tonklassen, und eine Oktave nach oben ist
        ohnehin die Geste eines Aufbaus. Gemessen: 34/116, also wieder fast der Stand von 1.92. Ändert 204 der 216 Würfe.
      * `TM_LEADS_FLACH=0` – die Gewichte der Lead-Arten (`melodie.STIL_LEADS`) sind flacher, und jeder Stil hat ein bis zwei
        Arten mehr, die zu seinem Genre gehören. Der Vorsatz von 1.59 („drei Arten dürfen nicht 80 % der Würfe decken") galt
        vorher nur in sechs von achtzehn Stilen: Acid lag bei 100 % (drei Arten überhaupt), Glitch-Hop bei 94 %, Downtempo und
        Dubstep bei 92 %, Hardtekk und Synthwave bei 90 %, Tekk bei 86 %. Jetzt hält ihn jeder Stil. Eine Lead-Art prägt den
        Klang eines Tracks mehr als alles andere – das ist die Stellschraube mit der größten Wirkung auf die Vielfalt.
        Die alten Gewichte stehen als `melodie.LEADS_1_93` daneben.
      * Dass ein Aufbau seine zweite Hälfte **nicht** anhebt, wenn seine Linie schon über der neunten Stufe liegt, hängt am
        selben Schalter wie die Oktave. Ohne diese Bedingung lagen Hi-Techs Melodien zu hoch (tests/synth_bann_test.py:
        95 % der Töne im Mittel bei MIDI 87,8 statt höchstens 85,0, und 45 % der Würfe über E6 statt höchstens 30 %) – daran
        ist der CI-Lauf von 1.93 gescheitert.
      * `TM_VORLAUF_NACKT=0` – die nackte Variation („N") vor einem Aufbau wird auf **zwei** Durchläufe gekürzt statt auf
        einen und entfällt nie. Ein Durchlauf nahm einem Track seinen Atemzug: In Dubstep Saat 27 schrumpfte der nackte Platz
        von 18 auf 4 von 88 Takten, und der Anteil des Präsenz-Bands stieg über den Korridor des Genres
        (tests/abgleich_test.py). Zwei Durchläufe geben dem Aufbau genau die Takte, die er selbst dazubekommen hat.
        Ändert 140 der 216 Würfe.
      * Nicht am Schalter, weil sie die Kette kürzen und nicht die Noten ändern: `generator.INTRO_SEK` (ein Intro dauert
        höchstens 24 Sekunden statt bis zu 61 – die Länge stand in Takten, und ein Takt dauert je nach Tempo 1,4 bis 2,3 s)
        und `generator.ERSTER_VOLL` (der erste volle Teil steht in den ersten 45 % des Stücks; gemessen lag er im Mittel bei
        26 %, einzelne Würfe aber bei 71 %). Beide nehmen nur Durchläufe weg, nie einen Eintrag, und ziehen die Teil-Längen
        mit (`_teile_takte_neu`). Abschalten: `TM_INTRO_SEK=0`, `TM_ERSTER_VOLL=0`.
      * Ebenfalls ohne Schalter, weil sie nur den Pegel betreffen: `schliff.LEAD_KLASSE_NACH` (eine Lead-Art, die selten
        spielt, steht lauter – gemessen lagen die Anteile der Arten 14 dB auseinander) und Glitch-Hops Lead-Ziel, das 2 dB
        nach vorn gerückt ist (sein Bass steht so weit vorn wie die Kick).
    1.96 ändert an der Referenz **nichts**: Der Ausgleich je Schwingungsform (`schliff.WELLE_NACH`) wirkt nur auf die Pegel im

    1.97 ändert an der Referenz **nichts**: `generator.stil_finden` und `generator.leiter_finden` liefern für jeden
    gültigen Namen genau den Stil bzw. die Leiter von vorher – aufgelöst wird nur, was bis 1.96 still zu „Tekk“ wurde
    bzw. mitten im Wurf einen KeyError warf. `bogen["takte"]` ist eine Angabe für die Wurfkarte und geht in keinen Ton ein.

    Ab 1.99 neu gezogen, weil Dubstep keinen zweistufigen Aufbau mehr hat (`generator.AUFBAU_ZWEI_AN`): zwei Aufbauten direkt
    hintereinander, auch zwei verschiedene, sind genau das, was der Nutzer nicht will. Beleg: mit TM_AUFBAU_ZWEI=1 sind
    **216 von 216** Würfen die von 1.98; ohne den Schalter ändern sich fünf, alle in Dubstep (Saat 1, 11 und 23).
    Mischpult, nicht auf eine einzige Note. Alle 216 Würfe bleiben Wert für Wert die von 1.95 – nachgemessen mit und ohne
    `TM_WELLE_AUSGLEICH`.

    Ab 1.95 neu gezogen, und diesmal eng begrenzt – mit `TM_SCHLUSS_HOEHER=0 TM_TEXTUR_ANDERS=0` sind **200 von 216** Würfen
    Wert für Wert die von 1.94:
      * `TM_SCHLUSS_HOEHER=0` – die neue Überraschung „Schluss höher" (der letzte Drop einen Ganzton oder eine kleine Terz
        höher) fällt weg. Sie ersetzt genau **einen** Ketten-Eintrag und fügt nichts ein; die Kette bleibt so lang, wie die
        Liedform sie gebaut hat. Gemessen kommt sie in 5 von 216 Würfen vor – wie die anderen Überraschungen also selten.
      * `TM_TEXTUR_ANDERS=0` – die Textur-Schicht nimmt wieder immer die Art ihres Stils. Mit dem Schalter an wechselt etwa
        jeder vierte Wurf auf die Nachbar-Art (`textur.ART_NACHBAR`): „karg" wird „weit", „weit" wird „fein" oder „karg".
        Der **Pegel** bleibt dabei der des Stils (`min(GRENZE[art], GRENZE[Stil-Art])`) – die geborgte Art ändert die Farbe,
        nicht die Lautstärke. Ohne diese Grenze lag ein Downtempo-Wurf 1,3 LU über dem Drop (tests/liedteil_test.py).
        Gemessen in Tekk: vorher 16 von 20 Würfen „karg 1", jetzt 9.
      * Die übrigen **16** Würfe kommen von zwei Nacharbeiten an alten Überraschungen. Zehn davon (Acid 2, Dark Psy 2,
        Dub-Techno 2, Dubstep 2, Psytrance 2) hatten ein **leeres** Muster in der Kette: „Nur Percussion" nimmt alles Tonale
        weg, und wo die Vorlage weder Trommeln noch Percussion trug, blieb gar nichts übrig. `_einfuegen` lässt jetzt kein
        leeres Muster mehr in die Kette (zentral, also für jede Überraschung), und `_nur_percussion` gibt den Platz wieder
        frei. Ein Loch in der Kette wäre kein Einfall gewesen – tests/kern_test.py verlangt das auch so.
      * Die anderen sechs (Dub-Techno 4, Glitch-Hop 2) kommen von der Nacharbeit an „Melodie allein": Der eine Takt
        ganz ohne Trommeln gehört jetzt zum Liedteil **danach** (`_einfuegen(teil_nach=True)`) und spielt 18 % leiser. Im
        Teil davor zog er dessen Lautheit herunter – gemessen fiel der erste Refrain eines Downtempo-Wurfs dadurch von −12,1
        auf −13,5 LUFS und lag damit unter der Strophe davor (tests/liedteil_test.py). Es sind genau die sechs Würfe, die
        diese Überraschung ziehen.
      * Dazu, ohne Einfluss auf die Noten: Die Kürzer von 1.94 lassen einen **stummen** Teil nie unter acht Takte fallen
        (`_stumm_zu_kurz`). Daran war der CI-Lauf von 1.94 gescheitert (tests/modi_test.py).

    Dass alle vier viele Würfe ändern, liegt an der Melodie-Engine: Eine Note mehr oder weniger verschiebt die Würfelketten
    der Schritte, die danach über die Noten laufen (Antwort, Anschlag, Groove, Handschrift). Kette, Längen, Akkorde, Tonart,
    Tempo, Liedform, Bauart und die Besetzung der Spuren bleiben; geändert ist das Feld „muster" (beim nackten Vorlauf auch
    `kette_n`).
"""
    noten = {"muster": [{"spuren": m["spuren"], "len": m["len"], "tlen": m["tlen"]} for m in p["muster"]],
             "kette": p.get("kette"), "kette_n": p.get("kette_n"), "akkorde": p.get("akkorde"), "grundton": p.get("grundton"), "skala": p.get("skala"),
             "bpm": p["g"].get("bpm"), "form": p.get("form"), "bau": p.get("bau"), "art": p.get("art"),
             "melodie": {k: v for k, v in (p.get("melodie") or {}).items() if k in ("art", "motiv", "zitat", "form")},
             "spuren": [[sp["name"], sp.get("eigen") or "", int(sp["p"].get("sample", 0)) if float(sp["p"].get("typ", 0)) < 0.5 else "synth"] for sp in p["spuren"]]}
    return hashlib.sha256(json.dumps(noten, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:20]


def summe_ganz(p):
    """Prüfsumme des ganzen Tracks ohne die Angaben von Bogen und zweiter Stimme (für: „der Schritt legt nur seine Angaben dazu“)"""
    p = {k: v for k, v in p.items() if k not in NEU}
    if isinstance(p.get("melodie"), dict):
        p["melodie"] = {k: v for k, v in p["melodie"].items() if k != "punkte"}
    return hashlib.sha256(json.dumps(p, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:20]


def referenz_bauen():
    ref = {}
    for stil in generator.STIL_NAMEN:
        for saat in SAATEN_REF:
            for gt, sk in ((None, None), (2, "Moll")):
                ref[f"{stil}/{saat}/{gt}/{sk}"] = summe(generator.erzeugen(stil, saat=saat, grundton=gt, skala=sk))
    return ref


if "--referenz" in sys.argv:
    with open(REFERENZ, "w", encoding="utf-8") as f:
        json.dump(referenz_bauen(), f, ensure_ascii=False, indent=0, sort_keys=True)
    print("Referenz geschrieben:", REFERENZ)
    sys.exit(0)

# ---------------------------------------------------------------------------------------------------------
print("1. „Kurz“ = das Verhalten von 1.43")
with open(REFERENZ, encoding="utf-8") as f:
    ref = json.load(f)
ist = referenz_bauen()
anders = [k for k in ref if ist.get(k) != ref[k]]
pruef(len(ref) == 216 and not anders, "216 Würfe (18 Stile × 6 Saaten, frei und in D Moll): Note für Note der Track von 1.43 (Noten, Kette, Akkorde, Aufnahmen – "
      "der Klang der Synth-Stimmen ist ab 1.46 mit Absicht wärmer, die Psy-Familie und Hi-Tech deuten ab 1.49 im Intro wieder an)" + (f" – anders: {anders[:5]}" if anders else ""))
b_, z_, x_, k_, v_ = generator.bogen, generator.zweit, generator.extra, generator.komposition, generator.verlauf
ohne = []
for stil in generator.STIL_NAMEN:
    generator.bogen = generator.zweit = generator.extra = generator.komposition = generator.verlauf = None
    a = generator.erzeugen(stil, saat=5, grundton=2)
    generator.bogen, generator.zweit, generator.extra, generator.komposition, generator.verlauf = b_, z_, x_, k_, v_
    b = generator.erzeugen(stil, saat=5, grundton=2)
    ohne.append(not any(k in a for k in NEU) and summe_ganz(a) == summe_ganz(b) and "bogen" in b and "zweit" in b)
pruef(all(ohne), "der Schritt „Bögen und zweite Stimme“ legt nur seine eigenen Angaben dazu – der Track bleibt Wert für Wert gleich")
p = generator.erzeugen("Tekk", saat=4, grundton=2)
pruef("spielmethode" not in p and M.spielmethode(p) == "kurz" and M.zweitstimme(p) == "aus", "ein Wurf ohne Angabe spielt „Kurz“ ohne zweite Stimme (die Oberfläche setzt die Wahl des Nutzers)")
bef = list(M.befehle(p))
pruef(all(b["n"] == 0 for b in bef if b["c"] == "lang") and [b["an"] for b in bef if b["c"] == "zweit"] == [0],
      "… und schickt dem Kern keinen Bogen und keine zweite Stimme")

# ---------------------------------------------------------------------------------------------------------
print("2. Bögen")
SAATEN = range(1, 11)
alle = {}
for stil in generator.STIL_NAMEN:
    for saat in SAATEN:
        alle[(stil, saat)] = generator.erzeugen(stil, saat=saat, grundton=2)
# Ab 1.88 kennt **jeder** Stil beide Phrasenlängen, 8 und 16 Takte; welche ein Wurf nimmt, entscheidet der Track-Charakter
# (bogen.py: `bogen_lang` – „erzählend“ nimmt den langen Bogen, „hypnotisch“ den kurzen). Bis 1.87 hatte jeder Stil außer der
# Psy-Familie genau eine Länge, und damit atmete die Melodie in **jedem** Wurf eines Stils auf demselben Raster
# (werkzeug/vielfalt.py, Merkmal „Phrasenlänge“: 0 % Unterschied in 14 von 18 Stilen – nur Psytrance, Dark Psy, Psycore und
# Hi-Tech kannten beide). Beide Längen sind in all diesen Genres gewöhnlich: Techno und Tekk leben von langen Linien, die sich
# über 16 Takte entwickeln, und eine Ambient-Fläche darf auch ein kurzes Motiv tragen. Die erste Zahl bleibt die des Stils.
# Was bleibt: Die Länge gehört zu ihrem Stil (`bogen.STIL[stil]["takte"]`), die Daten passen zu ihr, und für Aufbau und Outro
# läuft nie ein Bogen.
LANG_UND_KURZ = (8, 16)
ok_form = ok_len = ok_platz = ok_fest = True
formen_je_stil = {}
gipfel_einmal = gipfel_n = 0
hook_w, schluss_ok, schluss_n, offen_ok, offen_n, punkte = [], 0, 0, 0, 0, []
leiter_fehler = 0
mit_bogen = 0
for (stil, saat), p in alle.items():
    b = p["bogen"]
    formen_je_stil.setdefault(stil, set()).add(b["form"])
    ok_form &= b["form"] in [f for f, _ in bogen.STIL[stil]["formen"]] and b["form"] in bogen.FORM_TEXT
    ok_len &= b["takte"] in bogen.STIL[stil]["takte"] and b["takte"] in LANG_UND_KURZ and set(bogen.STIL[stil]["takte"]) == set(LANG_UND_KURZ)
    platz = {}
    for m, n in zip(p["kette"], p["kette_n"]):
        platz[m] = min(platz.get(m, 99), n * 2)
    skala = p["skala"]
    st = set(M.SKALEN[skala])
    mit_bogen += bool(b["muster"])
    for m, d in b["muster"].items():
        m = int(m)
        ok_len &= d["n"] in (128, 256) and d["n"] // 16 <= b["takte"] and m not in bogen.OHNE_BOGEN
        ok_platz &= d["n"] // 16 <= platz.get(m, 99) + 2          # (6 bzw. 14 Takte: der Aufbau/die Wende übernimmt den Schluss)
        noten, n = bogen.noten_von(p, m, "bogen")
        hook = bogen.phrase_lesen(p["muster"][m], skala)
        kurz_chrom = any(x["c"] for x in hook)
        if not kurz_chrom:
            leiter_fehler += sum(1 for x in noten if bogen.ton(x, skala) % 12 not in st)
        w = ohrwurm.bogen_werte(noten, n, (p.get("melodie") or {}).get("art"), hook, bogen.KLASSE.get(m, "groove"))
        hook_w.append(w["wiederkehr"])
        toene = [bogen.ton(x, skala) for x in noten]
        gipfel_n += 1
        gipfel_einmal += toene.count(max(toene)) == 1
        letzt = noten[-1]
        if bogen.KLASSE.get(m) == "drop":
            schluss_n += 1
            schluss_ok += letzt["s"] % 7 in (0, 2) and not letzt["c"]
            if m == 2:
                punkte.append(w["punkte"])
        elif bogen.KLASSE.get(m) in ("frage", "groove"):
            offen_n += 1
            offen_ok += letzt["s"] % 7 != 0 or bool(letzt["c"])
    p2 = generator.erzeugen(stil, saat=saat, grundton=2)
    ok_fest &= json.dumps(p2["bogen"], sort_keys=True) == json.dumps(b, sort_keys=True) and json.dumps(p2["zweit"], sort_keys=True) == json.dumps(p["zweit"], sort_keys=True)
pruef(ok_form, "jeder Wurf hat eine Bogen-Form seines Stils (benannt, mit Beschreibung)")
pruef(all(len(v) >= 2 for v in formen_je_stil.values()) and len(set().union(*formen_je_stil.values())) >= 12, f"je Stil mehrere Formen über zehn Saaten (mindestens zwei, zusammen mindestens zwölf): {min(len(v) for v in formen_je_stil.values())}–{max(len(v) for v in formen_je_stil.values())}")
pruef(ok_len, "Länge je Stil: jeder Stil kennt 8 und 16 Takte, der Charakter wählt – nie ein Bogen für Aufbau und Outro")
pruef(ok_platz, "kein Bogen ist länger als der kürzeste Liedteil, in dem seine Variation in der Kette steht")
pruef(mit_bogen == len(alle), f"jeder Wurf hat Bögen ({mit_bogen} von {len(alle)})")
pruef(ok_fest, "gleiche Saat = gleicher Bogen und gleiche zweite Stimme")
pruef(gipfel_einmal >= 0.9 * gipfel_n, f"ein einziger höchster Ton je Bogen: {gipfel_einmal} von {gipfel_n} (mindestens 90 %)")
pruef(sum(hook_w) / len(hook_w) >= 0.85, f"der Hook kehrt wieder: im Mittel in {100 * sum(hook_w) / len(hook_w):.0f} % der Phrasen zu erkennen (mindestens 85 %)")
pruef(schluss_ok >= 0.9 * schluss_n, f"im vollen Teil schließt der Bogen auf Grundton oder Terz: {schluss_ok} von {schluss_n}")
pruef(offen_ok >= 0.9 * offen_n, f"Intro, Breakdown und Groove bleiben offen (die Antwort bringt der Drop): {offen_ok} von {offen_n}")
pruef(sum(punkte) / len(punkte) >= 0.8 and min(punkte) >= 0.6, f"Bogen-Messung des vollen Teils: im Mittel {sum(punkte) / len(punkte):.2f} (≥ 0,80), schwächster {min(punkte):.2f} (≥ 0,60)")
pruef(leiter_fehler == 0, f"alle Töne der Bögen liegen in der Leiter ({leiter_fehler} daneben)")
# Hook bleibt Hook: eine Phrase des Bogens ist die kurze Phrase, Ton für Ton (bis auf Schluss und Höhepunkt); bei „Ruf und
# Antwort“ sind es die ersten zwei Takte (der Ruf) – die Antwort ist der Schluss des Hooks oder sein Echo
woertlich = ruf_ok = ruf_n = rest_n = 0
for (stil, saat), p in alle.items():
    d = p["bogen"]["muster"].get("2")
    if not d:
        continue
    mu = p["muster"][2]
    kurz = {k: s[1] for k, s in enumerate(mu["spuren"][5][:64]) if s}
    if (mu["tlen"][5] or mu["len"]) == 32:
        kurz.update({k + 32: v for k, v in list(kurz.items())})
    ruf = p["bogen"]["form"] in ("Ruf und Antwort", "Doppelruf", "Ruf und Echo") and d["n"] == 128
    soll = {k: v for k, v in kurz.items() if k < 32} if ruf else kurz
    # Ab 1.64 sind die Phrasen nicht mehr alle vier Takte lang (bogen.SCHNITTE) – geprüft wird an den echten Phrasengrenzen.
    # Gesucht ist die Phrase, in der der Hook steht; eine gekürzte Phrase kann ihn nur so weit zeigen, wie sie lang ist.
    schnitt = [t for t in (p["bogen"].get("schnitt") or []) if t]
    if sum(schnitt) * 16 != d["n"]:
        schnitt = [4] * (d["n"] // 64)
    treffer, ab = 0, 0
    for t_ph in schnitt:
        lang = {int(k) - ab: s[1] for k, s in d["s"].items() if ab <= int(k) < ab + 16 * t_ph}
        im = {k: v for k, v in soll.items() if k < 16 * t_ph} or soll
        treffer = max(treffer, sum(1 for k, v in im.items() if lang.get(k) == v) / max(1, len(im)))
        ab += 16 * t_ph
    if ruf:
        ruf_n += 1
        ruf_ok += treffer >= 0.7
    else:
        rest_n += 1
        woertlich += treffer >= 0.7
pruef(woertlich >= 0.95 * rest_n and ruf_ok >= 0.9 * ruf_n, f"der Hook steht im Bogen so, wie „Kurz“ ihn spielt (mindestens 70 % seiner Töne in einer Phrase): {woertlich} von {rest_n}"
      f" · Ruf und Antwort (die ersten zwei Takte): {ruf_ok} von {ruf_n}")
# Tonarten der Handpan
hp_ok, hp_n, hp_leiter, hp_punkte = 0, 0, 0, []
for skala in ("Moll", "Phrygisch", "Hijaz", "Dorisch", "Pentatonik"):
    for stil in ("Ambient-Techno", "Downtempo", "Dub", "Dub-Techno", "Dark Psy", "Psytrance", "Tekk"):
        for saat in (2, 5, 9):
            p = generator.erzeugen(stil, saat=saat, grundton=2, skala=skala)
            hp_n += 1
            hp_ok += p["skala"] == skala and p["grundton"] == 2 and bool(p["bogen"]["muster"]) and bool(p["zweit"]["kurz"])
            st = set(M.SKALEN[skala])
            for m in p["bogen"]["muster"]:
                noten, n = bogen.noten_von(p, int(m), "bogen")
                if not any(x["c"] for x in bogen.phrase_lesen(p["muster"][int(m)], skala)):
                    hp_leiter += sum(1 for x in noten if bogen.ton(x, skala) % 12 not in st)
                for meth in ("kurz", "bogen"):
                    Z, _ = zweit.noten_von(p, int(m), meth)
                    if p["zweit"]["art"] != "Bordun":
                        hp_leiter += sum(1 for x in Z if bogen.ton(x, skala) % 12 not in st)
            if p["bogen"].get("punkte"):
                hp_punkte.append(p["bogen"]["punkte"]["punkte"])
pruef(hp_ok == hp_n and hp_leiter == 0, f"Handpan-Tonarten (D Moll, Phrygisch/Kurd, Hijaz, Dorisch, Pentatonik × 7 Stile × 3 Saaten): Bögen und zweite Stimme da, "
      f"alle Töne in der Leiter ({hp_ok}/{hp_n}, {hp_leiter} daneben)")
pruef(sum(hp_punkte) / len(hp_punkte) >= 0.8, f"… und die Bögen messen dort im Mittel {sum(hp_punkte) / len(hp_punkte):.2f} (≥ 0,80)")
# Messung unterscheidet
p = alle[("Downtempo", 3)]
noten, n = bogen.noten_von(p, 2, "bogen")
hook = bogen.phrase_lesen(p["muster"][2], p["skala"])
gut = ohrwurm.bogen_werte(noten, n, None, hook)
platt = ohrwurm.bogen_werte([dict(x, p=x["p"] + 64 * k) for k in range(n // 64) for x in hook], n, None, hook)
wirr = ohrwurm.bogen_werte([dict(x, s=(x["s"] * 7 + x["p"]) % 11, p=(x["p"] * 5) % n) for x in noten], n, None, hook)
# Beim durcheinander geworfenen Bogen wird **mindestens eines** der Einzelmaße schlechter – welches, hängt vom Wurf ab: Die
# Umrechnung `(p*5) % n` kann die Einsätze zufällig wieder auf das Raster des Hooks legen, dann bleibt „hook“ oben und dafür
# fallen Periode und Atem. Vorher stand hier nur „hook“; das hing an diesem einen Wurf (ab 1.94).
pruef(gut["punkte"] > platt["punkte"] + 0.05 and gut["punkte"] > wirr["punkte"] + 0.1 and platt["verlauf"] < 0.5
      and any(wirr[k_] < gut[k_] for k_ in ("hook", "periode", "atem", "gipfel")),
      f"die Bogen-Messung unterscheidet: Bogen {gut['punkte']:.2f} · viermal dieselbe Phrase {platt['punkte']:.2f} · "
      f"durcheinander {wirr['punkte']:.2f} (schlechter in: "
      f"{[k_ for k_ in ('hook', 'periode', 'atem', 'gipfel') if wirr[k_] < gut[k_]]})")
mb = ohrwurm.messen_bogen(p)
pruef(mb and mb["boegen"] >= 3 and 0 <= mb["wiederkehr_alle"] <= 1, "messen_bogen() misst alle Bögen eines Projekts")

# ---------------------------------------------------------------------------------------------------------
print("3. Zweite Stimme")
PSY = ("Psytrance", "Dark Psy", "Psycore", "Hi-Tech", "Psy-Bounce")
verstoesse = {"kreuzung": 0, "sekunde": 0, "bass": 0, "akzent": 0}
ok_art = ok_psy = ok_regler = True
arten = {}
linien = 0
for (stil, saat), p in alle.items():
    z = p["zweit"]
    arten.setdefault(stil, set()).add(z["art"])
    ok_art &= z["art"] in zweit.ARTEN and z["art"] in [a for a, _ in zweit.STIL[stil]] + ["Schatten", "Gegenstimme"]
    ok_psy &= not (stil in PSY and z["art"] == "Parallele")
    ok_regler &= 0.05 <= z["gain"] <= 4.0 and 0.2 <= abs(z["pan"]) <= 0.4 and z["quelle"] in (5, 6) and (z["frei"] == 1) == (z["art"] == "Bordun")
    if z["quelle"] == 6:
        ok_regler &= p["spuren"][5]["p"]["typ"] >= 0.5 and p["spuren"][6]["p"]["typ"] >= 0.5
    for meth in ("kurz", "bogen"):
        for m in z[meth]:
            Z, N = zweit.noten_von(p, int(m), meth)
            L, N2 = bogen.noten_von(p, int(m), meth)
            mu = p["muster"][int(m)]
            f = zweit.pruefen(Z, L, N, p["skala"], melodie._bass_toene(mu["spuren"][4], mu["len"]), melodie._reibt_fuer(p), z["art"] == "Bordun")
            linien += 1
            ok_regler &= N == N2
            for k, v in f.items():
                verstoesse[k] += v
pruef(ok_art and all(len(v) >= 2 for v in arten.values()), "je Stil eine seiner Arten (mindestens zwei verschiedene über zehn Saaten)")
pruef(ok_psy, "nie Terz-/Sext-Parallelen in der Psy-Familie")
pruef(not any(verstoesse.values()), f"{linien} Linien: keine Stimmkreuzung, keine Sekunde auf schwerer Zeit, kein Halbton gegen den Bass, keine Akzente {verstoesse}")
pruef(ok_regler, "Pegel, Seite, Quelle: leiser, seitlich, Akkord-Klang nur wenn beide Synths sind; der Bordun folgt den Akkorden nicht")
pruef(all("2" in p["zweit"]["kurz"] for p in alle.values() if any(p["muster"][2]["spuren"][5])), "jeder Hook hat eine zweite Stimme (für „Kurz“)")

print("3b. Ihr eigener Klang (ab 1.54)")
eigen_n = ok_eigen = ok_lage = ok_hell = ok_fremd = ok_bann = ok_pegel = True
eigen_da = 0
raus_ = set(geschmack.laden()["raus"]) if geschmack is not None else set()
for (stil, saat), p in alle.items():
    z = p["zweit"]
    k = str(z.get("klang") or "")
    if not k:
        continue
    eigen_da += 1
    gt = int(p.get("grundton", 0)) % 12
    m = klang.merkmal(k) or {}
    name = k[5:] if k.startswith("frei/") else k
    ok_eigen &= k.startswith("frei/") and klang.frei_slot(name) is not None and bool(m)
    ok_eigen &= not any(name.startswith(x) for x in ("stimme ", "pad ", "psy ", "fx ", "kick ", "snare ", "hat ", "perc "))
    lage = zweit._lage(k, gt)
    von, bis = zweit.TON_LAGE.get(z["art"], zweit.TON_LAGE_SONST)
    ok_lage &= lage is not None and von <= lage <= bis
    ok_hell &= float(m.get("hell", 9999)) <= zweit.HELL_MAX
    if z["art"] != "Parallele":
        ok_fremd &= zweit._familie(k) != zweit._familie(p["spuren"][5].get("eigen") or "")
    ok_bann &= k not in raus_
    ok_pegel &= 0.05 <= float(z["gain"]) <= 4.0 and abs(float(z["vol"]) - 1.0) < 1e-6 and -2 <= int(z["okt"]) <= 3
pruef(eigen_da >= 0.8 * len(alle), f"fast jeder Wurf bekommt einen eigenen Klang ({eigen_da} von {len(alle)})")
pruef(ok_eigen, "er steht im Klang-Regal, ist vermessen – und ist nie Gesang, Sprache, Geräusch oder eine Trommel")
pruef(ok_lage, "er ist gestimmt und liegt in der Lage seiner Art (Bordun und Schatten dürfen tiefer)")
pruef(ok_hell, f"er ist nie schrill (Helligkeit höchstens {zweit.HELL_MAX} Hz)")
pruef(ok_fremd, "er ist ein ANDERES Instrument als die Melodie (nur die Parallele darf dasselbe)")
pruef(ok_bann, "nie ein verbannter Klang")
pruef(ok_pegel, "Pegel, Lage und Faktor im Rahmen (mit eigenem Klang hängt sie am Fader der Melodie: der ganze Pegel steckt im Faktor)")
# „raus“ tauscht auf die nächste Paarung – die Linie bleibt
p = copy.deepcopy(alle[("Psytrance", 3)])
vorher_k, vorher_linie = p["zweit"].get("klang"), json.dumps(p["zweit"]["kurz"], sort_keys=True)
neu_k = zweit.klang_tauschen(p, "Psytrance")
pruef(bool(vorher_k) and bool(neu_k) and neu_k != vorher_k and json.dumps(p["zweit"]["kurz"], sort_keys=True) == vorher_linie,
      f"„raus“ tauscht sofort auf die nächste Paarung ({str(vorher_k)[5:]} → {str(neu_k)[5:]}) – die Linie bleibt, wie sie war")
# ältere Projekte: ohne „klang“ leiht sie sich wieder den der Melodie (slot −1)
p2 = copy.deepcopy(alle[("Psytrance", 3)])
p2["zweit"].pop("klang", None)
p2["zweit"]["lagen"] = []
bef2 = [b for b in M.befehle_zweit(p2) if b["c"] == "zweit_klang"]
pruef(len(bef2) == 1 and bef2[0]["slot"] == -1, "ein älteres Projekt ohne eigenen Klang leiht sich wieder den der Melodie")
bef3 = [b for b in M.befehle_zweit(alle[("Psytrance", 3)]) if b["c"] == "zweit_klang"]
pruef(len(bef3) == 1 and bef3[0]["slot"] >= klang.FREI_AB, "mit eigenem Klang geht sein Sample-Platz an den Kern")
p = copy.deepcopy(alle[("Psytrance", 3)])
p["zweitstimme"] = "drop"
lang1 = {b["m"]: b["n"] for b in M.befehle(p) if b["c"] == "lang" and b["st"] == 1}
pruef(all((n > 0) == (m in M.DROP_MUSTER and str(m) in p["zweit"]["kurz"]) for m, n in lang1.items()) and any(lang1.values()),
      "„im Drop“: die zweite Stimme geht nur für Voll, Voll 2, Voll 3 und Gipfel an den Kern")
p["zweitstimme"] = "immer"
lang1 = {b["m"]: b["n"] for b in M.befehle(p) if b["c"] == "lang" and b["st"] == 1}
pruef(sum(1 for n in lang1.values() if n) == len(p["zweit"]["kurz"]) and [b["an"] for b in M.befehle(p) if b["c"] == "zweit"] == [1], "„durchgehend“: für jede Variation mit Melodie")
p["spielmethode"] = "bogen"
lang = {(b["m"], b["st"]): b["n"] for b in M.befehle(p) if b["c"] == "lang"}
pruef(all(lang[(int(m), 0)] == d["n"] and lang[(int(m), 1)] in (0, d["n"]) for m, d in p["bogen"]["muster"].items()),
      "mit „Bögen“: Bogen und zweite Stimme einer Variation sind gleich lang")

# ---------------------------------------------------------------------------------------------------------
print("4. Projekt")
p = copy.deepcopy(alle[("Dub-Techno", 2)])
p["spielmethode"], p["zweitstimme"] = "bogen", "drop"
pfad = os.path.join(TMP, "p.json")
M.speichern(pfad, p)
q = M.laden(pfad)
pruef(q["bogen"] == p["bogen"] and q["zweit"] == p["zweit"] and M.spielmethode(q) == "bogen" and M.zweitstimme(q) == "drop"
      and list(M.befehle(q)) == list(M.befehle(p)), "Speichern → Laden: Spielmethode, zweite Stimme und alle Linien verlustfrei")
alt = {k: v for k, v in json.loads(json.dumps(M._packen(p))).items() if k not in NEU}
q = M._entpacken(alt)
pruef(M.spielmethode(q) == "kurz" and M.zweitstimme(q) == "aus" and "bogen" not in q and all(b["n"] == 0 for b in M.befehle(q) if b["c"] == "lang"),
      "ein älteres Projekt lädt unverändert: „Kurz“, zweite Stimme aus")
generator.spielweisen(q)
pruef(q["bogen"]["muster"] and q["zweit"]["kurz"] and q["bogen"] == p["bogen"], "… und lässt sich nachrüsten (derselbe Bogen wie beim Würfeln)")
kaputt = json.loads(json.dumps(M._packen(p)))
kaputt["bogen"] = {"form": 7, "takte": "x", "muster": {"2": {"n": 99999, "s": {}}, "3": "nein", "x": {}, "5": {"n": 128, "s": {"3": ["a"], "500": [100, 0, 1], "4": [100, 3, 2]}}}}
kaputt["zweit"] = {"art": None, "gain": "laut", "pan": 99, "quelle": 12, "kurz": [1, 2], "bogen": {"2": {"n": 64, "s": {"0": [90, float("nan"), 1]}}}}
kaputt["spielmethode"], kaputt["zweitstimme"] = "quer", 5
q = M._entpacken(kaputt)
pruef(M.spielmethode(q) == "kurz" and list(q["bogen"]["muster"]) == ["5"] and list(q["bogen"]["muster"]["5"]["s"]) == ["4"] and q["zweit"]["gain"] == 0.5
      and q["zweit"]["pan"] == 1.0 and q["zweit"]["quelle"] == 6 and q["zweit"]["kurz"] == {} and len(list(M.befehle(q))) > 100,
      "beschädigte Angaben fallen weg oder auf den Grundwert – das Projekt lädt und lässt sich schicken")
q = copy.deepcopy(p)
m_ = int(next(iter(q["bogen"]["muster"])))
pruef(M.bogen_von(q, m_) is not None, "der Bogen gilt, solange die Melodie des Musters die ist, zu der er geschrieben wurde")
frei = next(k for k in range(64) if not q["muster"][m_]["spuren"][5][k])
q["muster"][m_]["spuren"][5][frei] = [100, 0, 1, 100, 1, 0, 0]
pruef(M.bogen_von(q, m_) is None and M.zweit_von(q, m_) is None and not bogen.gueltig(q), "Melodie von Hand geändert: Bogen und zweite Stimme dieser Variation ruhen – es klingt das Muster")
generator.spielweisen(q)
pruef(M.bogen_von(q, m_) is not None and bogen.gueltig(q), "… neu rechnen bringt sie zurück (zur geänderten Melodie)")
duenn = M.lang_duenn(p["bogen"]["muster"][str(m_)], 40)
pruef(0 < len(duenn["s"]) < len(p["bogen"]["muster"][str(m_)]["s"]) and duenn["n"] == p["bogen"]["muster"][str(m_)]["n"], "im Würfel-Übergang lichtet sich auch der Bogen")
bef = [b for b in M.befehle_spielweise(p) if b["c"] == "lang"]
pruef(all("gleich" not in b for b in bef) and all(b.get("gleich") == 1 for b in M.befehle_muster(p, 2) if b["c"] == "lang"),
      "Umschalten schickt ohne „gleich“ (der Kern wechselt am Phrasenende), ein neuer Stand mit „gleich“")

# ---------------------------------------------------------------------------------------------------------
print("5. Kern")
import maschine  # noqa: E402
import numpy as np  # noqa: E402

RATE, BLOCK = 48000, 64
kern = maschine.Kern(RATE)
L = kern.lib
mi, mo, nmo = (maschine.MEv * 256)(), (maschine.MEv * 256)(), ctypes.c_int(0)
aus_l, aus_r = np.zeros(BLOCK, np.float32), np.zeros(BLOCK, np.float32)


def schritte_bytes(d, n=64):
    roh = bytearray()
    for i in range(n):
        s = d.get(i)
        roh += M.SCHRITT.pack(1, s[0], s[1], s[2], 100, 1, 0) if s else b"\0" * 7
    return bytes(roh)


def laufen(schritte, lesen=None):
    """so viele Sechzehntel rechnen; lesen(z, schritt_nr) je neuem Schritt"""
    summe_, letzter, gezaehlt = 0.0, None, 0
    while gezaehlt < schritte:
        L.tm_process(BLOCK, None, None, aus_l.ctypes.data, aus_r.ctypes.data, ctypes.addressof(mi), 0, ctypes.addressof(mo), ctypes.addressof(nmo), 256)
        nmo.value = 0
        summe_ += float((aus_l.astype(np.float64) ** 2).sum())
        z = kern.zustand()
        if z[0] > 0.5 and int(z[18]) * 16 + int(z[1]) % 16 != letzter:
            letzter = int(z[18]) * 16 + int(z[1]) % 16
            gezaehlt += 1
            if lesen:
                lesen(z, gezaehlt)
        pruef_nan = np.isfinite(aus_l).all()
        if not pruef_nan:
            raise SystemExit("Kern liefert NaN")
    return summe_


def frisch():
    L.tm_init(float(RATE))
    L.tm_set_g(M.GI["bpm"], 300.0)
    L.tm_set_len(0, 32)
    for t in range(8):
        L.tm_set_p(t, M.PI["typ"], 1.0 if t in (5, 6) else 0.0)
        L.tm_set_steps(0, t, schritte_bytes({}))
    L.tm_set_p(5, M.PI["decay"], 0.3)
    L.tm_set_tlen(0, 5, 64)


frisch()
L.tm_set_steps(0, 5, schritte_bytes({0: [100, 0, 2], 16: [100, 3, 2]}))
einsaetze = []
L.tm_play(1)
laufen(70, lambda z, k: einsaetze.append(int(z[18]) * 16 + int(z[1]) % 16) if int(z[16]) & 32 else None)
pruef(sorted(set(einsaetze))[:3] == [0, 16, 64] and all(kern.zustand()[51] == 0 for _ in range(1)), f"ohne Bogen spielt die Melodie des Musters (Einsätze {sorted(set(einsaetze))[:4]}), der Kern meldet keine Bogen-Stelle")
L.tm_play(0)
frisch()
L.tm_set_steps(0, 5, schritte_bytes({0: [100, 0, 2], 16: [100, 3, 2]}))
bog = {0: [100, 0, 2], 70: [100, 5, 2], 130: [100, 7, 2], 250: [100, 12, 2]}
L.tm_set_lang(0, 0, 256, schritte_bytes(bog, 256))
einsaetze, stellen = [], []
L.tm_play(1)
laufen(300, lambda z, k: (einsaetze.append(k - 1) if int(z[16]) & 32 else None, stellen.append(float(z[51]))))
pruef([e for e in sorted(set(einsaetze)) if e < 256] == [0, 70, 130, 250] and 256 in einsaetze and 16 not in einsaetze,
      f"der Bogen spielt statt der Melodie des Musters, 16 Takte lang, dann von vorn (Einsätze {sorted(set(einsaetze))})")
pruef(int(stellen[5]) == 1 and int(stellen[100]) == 7 and abs(stellen[100] - int(stellen[100]) - 0.016) < 0.002 and int(stellen[280]) == 2,
      "der Kern meldet die Stelle im Bogen (Takt und Länge) – daran führt die Regie Filter und Hall")
# Umschalten am Phrasenende
einsaetze = []
start = [None]


def merk(z, k):
    if start[0] is None:
        start[0] = int(z[18]) * 16 + int(z[1]) % 16
    if int(z[16]) & 32:
        einsaetze.append(int(z[18]) * 16 + int(z[1]) % 16)


laufen(20, merk)                                       # irgendwo im Bogen
L.tm_set_lang(0, 0, 0, None)                           # „Kurz“ – vorgemerkt
einsaetze = []
stand = []
laufen(64, lambda z, k: (merk(z, k), stand.append((int(z[18]) * 16 + int(z[1]) % 16, float(z[51])))))
wechsel = next((s for s, st_ in stand if st_ == 0), None)
pruef(wechsel is not None and wechsel % 64 == 0, f"Umschalten auf „Kurz“ gilt genau am Phrasenende (Schritt {wechsel} – ein Vielfaches von 64)")
L.tm_play(0)
L.tm_set_lang(0, 0, 128, schritte_bytes(bog, 128))
pruef(True, "steht die Maschine, gilt es sofort")
L.tm_play(1)
st0 = []
laufen(3, lambda z, k: st0.append(float(z[51])))
pruef(st0 and int(st0[-1]) == 1 and abs(st0[-1] - 1.008) < 0.002, "… beim nächsten Play ist der Bogen (8 Takte) da")
L.tm_play(0)
# zweite Stimme
frisch()
L.tm_set_steps(0, 5, schritte_bytes({0: [100, 12, 4], 32: [100, 12, 4]}))
zw = (ctypes.c_double * 2)()
L.tm_set_lang(0, 1, 64, schritte_bytes({8: [90, 0, 4], 40: [90, 3, 4]}))
L.tm_play(1)
laufen(64)
L.tm_zweit_energie(zw)
pruef(zw[0] == 0.0, "zweite Stimme aus: sie klingt nicht, auch wenn ihre Linie im Kern liegt")
L.tm_zweit(1, 5, 0.5, 0.3, 0.0, -0.1, 0.08, 0.0, 0, -1)
bits = []
e5 = (ctypes.c_double * 8)()
L.tm_spur_energie(e5)
laufen(64, lambda z, k: bits.append((int(z[18]) * 16 + int(z[1]) % 16) % 64) if int(z[16]) & 256 else None)
L.tm_zweit_energie(zw)
L.tm_spur_energie(e5)
abstand = 10 * np.log10(e5[5] / max(zw[0], 1e-12))
pruef(zw[0] > 0 and sorted(set(bits)) == [8, 40], f"an: sie spielt ihre eigene Linie (Einsätze {sorted(set(bits))}) neben der Melodie")
pruef(3.0 < abstand < 12.0, f"… mit dem halben Pegel der Melodie-Spur leiser als diese ({abstand:.1f} dB darunter)")
L.tm_set_p(5, M.PI["mute"], 1.0)
laufen(40)
L.tm_zweit_energie(zw)
laufen(64)
L.tm_zweit_energie(zw)
pruef(zw[0] < 1e-6, "Melodie stumm: die zweite Stimme schweigt mit")
L.tm_set_p(5, M.PI["mute"], 0.0)
L.tm_set_g(M.GI["breakmask"] if "breakmask" in M.GI else 19, float(1 << 5))
laufen(64)
L.tm_zweit_energie(zw)
laufen(64)
L.tm_zweit_energie(zw)
pruef(zw[0] < 1e-6, "Melodie im Break ausgeblendet („Melodie weg“): die zweite Stimme auch")
L.tm_set_g(M.GI["breakmask"] if "breakmask" in M.GI else 19, 0.0)
L.tm_zweit(0, 5, 0.5, 0.3, 0.0, 0.0, 0.0, 0.0, 0, -1)
laufen(80)
L.tm_zweit_energie(zw)
laufen(64)
L.tm_zweit_energie(zw)
pruef(zw[0] < 1e-6, "wieder aus: sie klingt aus und schweigt")
# Unsinn
L.tm_set_lang(-1, 0, 64, schritte_bytes({}, 64))
L.tm_set_lang(99, 0, 64, schritte_bytes({}, 64))
L.tm_set_lang(0, 5, 64, schritte_bytes({}, 64))
L.tm_set_lang(0, 0, 9999, schritte_bytes({}, 64))
L.tm_set_lang(0, 0, -3, None)
L.tm_set_lang(0, 1, 64, None)
L.tm_zweit(1, 77, float("nan"), 0.0, 0.0, 0.0, 0.0, 0.0, 0, 0)
L.tm_zweit(1, 77, 1e30, -1e30, 99.0, 5.0, -5.0, 9.0, 7, 99)
L.tm_lang_gleich()
laufen(64)
pruef(True, "Unsinn (falsche Plätze, Längen, NaN) wird abgewiesen – der Kern rechnet weiter")
m = maschine.Maschine()
m.rate, m.block, m.kern = RATE, BLOCK, kern
for b in ({"c": "lang", "m": 0, "st": 0, "n": 300, "d": "00" * 7 * 300}, {"c": "lang", "m": 0, "st": 0, "n": 64, "d": "00"}, {"c": "lang", "m": 0, "st": 1, "n": 0},
          {"c": "zweit"}, {"c": "zweit", "an": 1, "quelle": 6, "gain": 0.4, "welle": 2, "frei": 1}):
    m.befehl(b)
while kern.q:
    f_, a_ = kern.q.popleft()
    f_(*a_)
laufen(32)
pruef(True, "die Befehle „lang“ und „zweit“ der Ton-Maschine: auch mit falscher Länge kein Fehler")
L.tm_play(0)
# Rechenlast: ein voller Track mit und ohne zweite Stimme
p = copy.deepcopy(alle[("Psytrance", 3)])


def last_vorbereiten(methode, zw_art):
    L.tm_init(float(RATE))
    q = copy.deepcopy(p)
    q["spielmethode"], q["zweitstimme"] = methode, zw_art
    for b in M.befehle(q):
        m.befehl(b)
    while kern.q:
        f_, a_ = kern.q.popleft()
        try:
            f_(*a_)
        except Exception:
            pass
    L.tm_queue(2)
    L.tm_play(1)


def last_messen(bloecke=1200):
    t0 = time.perf_counter()
    for _ in range(bloecke):
        L.tm_process(BLOCK, None, None, aus_l.ctypes.data, aus_r.ctypes.data, ctypes.addressof(mi), 0, ctypes.addressof(mo), ctypes.addressof(nmo), 256)
        nmo.value = 0
    return (time.perf_counter() - t0) / (bloecke * BLOCK / RATE)


# abwechselnd messen und je Fassung den besten Lauf nehmen (ein belegter Rechner verfälscht sonst den Vergleich)
zeiten = {"kurz": 1e9, "bogen": 1e9, "zweit": 1e9}
for _ in range(4):
    for name, (meth, zw_art) in (("kurz", ("kurz", "aus")), ("bogen", ("bogen", "aus")), ("zweit", ("bogen", "immer"))):
        last_vorbereiten(meth, zw_art)
        zeiten[name] = min(zeiten[name], last_messen())
        L.tm_play(0)
a_, b__, c_ = zeiten["kurz"], zeiten["bogen"], zeiten["zweit"]
pruef(b__ < a_ * 1.15 + 0.003 and c_ < a_ * 1.4 + 0.005, f"Rechenlast je Block (nur die Synth-Spuren, ohne Aufnahmen): Kurz {100 * a_:.2f} % · Bögen {100 * b__:.2f} % · mit zweiter Stimme {100 * c_:.2f} % der Echtzeit "
      "– Bögen kosten nichts, die zweite Stimme eine Synth-Stimme")

# ---------------------------------------------------------------------------------------------------------
print("6. Regie")
p = copy.deepcopy(alle[("Techno", 2)])
gesendet = []
z = [0.0] * 64
z[0], z[2] = 1.0, float(p["kette"][0])


def versatz_bei(methode, takt, laenge=8):
    q = dict(p, spielmethode=methode)
    r = regie.Regie(lambda **b: gesendet.append(b), saat=1)
    del gesendet[:]
    z[51] = takt + 1 + laenge / 1000.0
    z[1], z[18] = 0.0, float(takt)
    r.tick(q, dict(regie.STANDARD), z, lied=None, jetzt=1.0)
    return {(w[0], w[1]): w[2] for b in gesendet if b.get("c") == "regie_versatz" for w in b["w"]}


anfang, gipfel, kurz_ = versatz_bei("bogen", 0), versatz_bei("bogen", 5), versatz_bei("kurz", 5)
cut = (5, regie.RV["cut"])
pruef(cut in anfang and cut in gipfel and gipfel[cut] > anfang[cut] + 0.03, f"„Bögen“: der Filter der Melodie öffnet sich zum Höhepunkt ({anfang.get(cut)} → {gipfel.get(cut)})")
pruef(kurz_.get(cut, 0.0) == versatz_bei("kurz", 0).get(cut, 0.0), "„Kurz“: kein Bogen-Verlauf")
werte_ = [bogen.bogen_kurve(f, x / 20.0) for f in bogen.FORM_TEXT for x in range(21)]
pruef(all(-1.0 <= w <= 1.0 for w in werte_) and all(abs(bogen.bogen_kurve("Welle", x / 100.0) - bogen.bogen_kurve("Welle", (x + 1) / 100.0)) < 0.08 for x in range(100)),
      "der Verlauf ist stetig (kein Sprung im Filter) und bleibt in seinen Grenzen")
v = bogen.verlauf(p, 5, 8)
pruef(abs(v[(5, "vol")] - 1.0) <= 0.06 and abs(v[(5, "cut")]) <= 0.08, "… dezent: Pegel höchstens ±0,5 dB, Filter nur ein Stück")

print()
if fehler:
    print(f"{len(fehler)} Fehler:")
    for f in fehler:
        print("  -", f)
    sys.exit(1)
print("Alles in Ordnung.")
