#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fünfte Ladung freier Klänge: das Fach „pad“ – Sprüche, Ansagen und Hupen für die Pads der Live-Seite.

Eigenes Fach, damit der Würfel sie nicht von selbst als Effekt- oder Stimm-Spur nimmt (nur die Ansagen vor dem Drop holt er sich gezielt).

  1. Ansagen (echte Aufnahmen, englisch, Mann/Frau/Ansager): „Go!“, „Ready?“, „Level up“, „Fight!“ … – Kenney „Voiceover Pack“ und
     „Voiceover Pack (Fighter)“, CC0. Spiegel: https://github.com/zuujis-cc0/opengameart-kenney-sound-effect
  2. Sätze (echte Aufnahmen, deutsch, eine Sprecherin): schräge und große Sätze – rhasspy „dataset-voice-kerstin“, CC0.
     https://github.com/rhasspy/dataset-voice-kerstin
  3. Weisheiten (deutsch, COMPUTERSTIMME – keine Aufnahme): eigene kurze Sprüche, gesprochen von Piper mit der Stimme „Thorsten“
     (Datensatz Thorsten-Voice, CC0), tiefer gelegt und mit Hall.
  4. Spiel-Effekte (Aufnahmen/Synth von Kenney, CC0): Laser, Phaser, Power-Up, Explosion … – „Digital SFX“ und „Sci-Fi Sounds“.
  5. Selbst berechnet (CC0): Lufthorn, Trillerpfeife, Sub-Drop, Alarm.

  python3 werkzeug/sprueche_bauen.py <kenney-spiegel> <dataset-voice-kerstin> <piper-stimme.onnx>
         (kerstin mit git clone --filter=blob:none --no-checkout; Piper: pip install piper-tts; danach klang_messen.py)
"""
import os
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import frei_bauen as FB  # noqa: E402
import psy_bauen as P  # noqa: E402

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIEL = os.path.join(HIER, "samples", "frei")
KOPF = "\n## Das Fach „pad“: Ansagen, Sätze, Weisheiten, Hupen"
FB.MAX.update(pad=6.5)
SR = FB.RATE

VO = "voiceover-pack-40-lines/Voiceover Pack/"
FI = "voiceover-pack-fighter-40-taunts/kenney_voiceoverFighter/Audio/"
# Name → Datei(en); mehrere Dateien werden im Abstand von 0,5 s hintereinander gesetzt (Countdown)
ANSAGEN = {
    "Go M": VO + "Male/go.ogg", "Ready M": VO + "Male/ready.ogg", "Set M": VO + "Male/set.ogg", "Go Go Go M": VO + "Male/war_go_go_go.ogg",
    "Level Up M": VO + "Male/level_up.ogg", "Power Up M": VO + "Male/power_up.ogg", "Hurry Up M": VO + "Male/hurry_up.ogg",
    "Game Over M": VO + "Male/game_over.ogg", "You Win M": VO + "Male/you_win.ogg", "Congratulations M": VO + "Male/congratulations.ogg",
    "New Highscore M": VO + "Male/new_highscore.ogg", "Mission Completed M": VO + "Male/mission_completed.ogg",
    "Objective Achieved M": VO + "Male/objective_achieved.ogg", "Final Round M": VO + "Male/final_round.ogg", "Time Over M": VO + "Male/time_over.ogg",
    "Correct M": VO + "Male/correct.ogg", "Wrong M": VO + "Male/wrong.ogg",
    "Drei Zwei Eins Go M": [VO + "Male/3.ogg", VO + "Male/2.ogg", VO + "Male/1.ogg", VO + "Male/go.ogg"],
    "Go F": VO + "Female/go.ogg", "Ready F": VO + "Female/ready.ogg", "Level Up F": VO + "Female/level_up.ogg", "Power Up F": VO + "Female/power_up.ogg",
    "Hurry Up F": VO + "Female/hurry_up.ogg", "Game Over F": VO + "Female/game_over.ogg", "You Win F": VO + "Female/you_win.ogg",
    "Congratulations F": VO + "Female/congratulations.ogg", "Final Round F": VO + "Female/final_round.ogg",
    "Mission Completed F": VO + "Female/mission_completed.ogg",
    "Drei Zwei Eins Go F": [VO + "Female/3.ogg", VO + "Female/2.ogg", VO + "Female/1.ogg", VO + "Female/go.ogg"],
    "Fight": FI + "fight.ogg", "Begin": FI + "begin.ogg", "Combo": FI + "combo.ogg", "Flawless Victory": FI + "flawless_victory.ogg",
    "Prepare Yourself": FI + "prepare_yourself.ogg", "Sudden Death": FI + "sudden_death.ogg", "Round One": FI + "round_1.ogg",
    "Winner": FI + "winner.ogg", "Time": FI + "time.ogg", "Choose Your Character": FI + "choose_your_character.ogg", "Ready": FI + "ready.ogg",
}
# Nummer im Datensatz → (Name, Wörter von–bis oder None für den ganzen Satz)
SAETZE = {
    "1010": ("Neues Zeitalter", None), "0882": ("Wieder atmen", None), "1413": ("Klangfarben", None), "1614": ("Um Mitternacht", None),
    "0512": ("Kopf hoch", None), "0790": ("Nein du Genie", None), "1649": ("Zombie", None), "0733": ("Wie Inseln", None),
    "0783": ("Kurz und schmerzlos", None), "0608": ("In einer Minute", None), "0894": ("Oh oh oh", (0, 3)), "2383": ("Woher das Geld", None),
    "2258": ("Schäme dich", None), "0501": ("Komm geh weg", None), "1895": ("Ich weiß was Sie denken", None), "0081": ("Poetisch", None),
    "1228": ("Weder noch", None), "1699": ("Der Arzt schwieg", None), "0140": ("Pinocchio", None), "0365": ("Irgendwoher", None),
}
# eigene Sprüche (frei erfunden bzw. Allgemeingut) – Name → gesprochener Text
WEISHEITEN = {
    "Alles ist Schwingung": "Alles ist Schwingung.", "Atme": "Atme ein. Atme aus.", "Lass los": "Lass los.",
    "Wir sind eins": "Wir sind alle eins.", "Zeit ist Illusion": "Zeit ist eine Illusion.", "Folge dem Klang": "Folge dem Klang.",
    "Du bist das Universum": "Du bist das Universum.", "Alles fließt": "Alles fließt.", "Der Weg ist das Ziel": "Der Weg ist das Ziel.",
    "Drittes Auge": "Öffne dein drittes Auge.", "Tanz ist Meditation": "Tanzen ist Meditation.", "Hör auf den Bass": "Höre auf den Bass.",
    "Hier und Jetzt": "Es gibt nur das Hier und Jetzt.", "Stille zwischen den Tönen": "Die Musik wohnt in der Stille zwischen den Tönen.",
    "Wach auf": "Wach auf.", "Spür die Frequenz": "Spüre die Frequenz.", "Nichts ist wie es scheint": "Nichts ist, wie es scheint.",
    "Das Bewusstsein tanzt": "Das Bewusstsein tanzt.",
}
DIG = "63-digital-sound-effects-lasers-phasers-space-etc/Digital_SFX_Set/"
SCI = "sci-fi-sounds/sci-fi_sounds/Audio/"
SPIEL = {
    "Laser 1": DIG + "laser1.mp3", "Laser 2": DIG + "laser4.mp3", "Laser 3": DIG + "laser7.mp3", "Phaser Auf": DIG + "phaserUp3.mp3",
    "Phaser Ab": DIG + "phaserDown2.mp3", "Power Up 1": DIG + "powerUp2.mp3", "Power Up 2": DIG + "powerUp7.mp3", "Zap Auf": DIG + "zapThreeToneUp.mp3",
    "Zap Ab": DIG + "zapThreeToneDown.mp3", "Sprung": DIG + "phaseJump2.mp3", "Dreiklang": DIG + "threeTone1.mp3", "Weltraumschrott": DIG + "spaceTrash3.mp3",
    "Explosion 1": SCI + "explosionCrunch_000.ogg", "Explosion 2": SCI + "lowFrequency_explosion_000.ogg", "Kraftfeld": SCI + "forceField_001.ogg",
    "Großer Laser": SCI + "laserLarge_002.ogg", "Computer": SCI + "computerNoise_001.ogg", "Schub": SCI + "thrusterFire_002.ogg",
}


def kuerzen(x, schwelle=0.03):
    """Stille vorn und hinten weg"""
    an = np.nonzero(np.abs(x) > np.abs(x).max() * schwelle)[0]
    return x[max(0, an[0] - 200):an[-1] + int(0.05 * SR)] if len(an) else x


def sprache(x):
    """Sprache für die Bühne: Rumpeln weg, etwas dichter, voll ausgesteuert"""
    x = x - P.svf(x, 90.0, 0.7, "lp")
    x = P.sat(x / max(1e-9, np.abs(x).max()), 1.8)
    return P.blende(x / max(1e-9, np.abs(x).max()) * 0.9, 0.002, 0.04)


def umtasten(x, faktor):
    """langsamer und tiefer (faktor > 1) wie ein Band"""
    n = int(len(x) * faktor)
    return np.interp(np.arange(n) / faktor, np.arange(len(x)), x)


def lufthorn(f, sek, seed, dreifach=False):
    """Druckluft-Fanfare: drei verstimmte Sägen durch eine Trichter-Resonanz, mit Anblasen von unten und Absacken am Ende"""
    def stoss(dauer, s):
        t = P.T(dauer)
        r = P.R(s)
        zug = 1 - 0.09 * np.exp(-t / 0.035) - 0.16 * np.clip((t - (dauer - 0.16)) / 0.16, 0, 1) ** 2
        x = np.zeros(len(t))
        for mal, verst in ((1.0, 0.0), (1.26, 0.004), (1.5, -0.005), (2.0, 0.003)):
            phase = np.cumsum(f * mal * (1 + verst) * zug * (1 + 0.004 * np.sin(2 * np.pi * 6 * t + r.uniform(0, 6)))) / SR
            x += (2 * (phase % 1) - 1) / mal ** 0.5
        x += 0.05 * r.standard_normal(len(t))
        x = P.svf(x, 1250.0, 2.5, "bp") * 1.6 + P.svf(x, 2600.0, 3.0, "bp") * 0.8 + 0.25 * x
        x = P.sat(x / np.abs(x).max(), 3.0)
        return x * np.minimum(1, t / 0.012) * np.clip((dauer - t) / 0.05, 0, 1)
    if not dreifach:
        return stoss(sek, seed)
    teile = [stoss(0.13, seed), np.zeros(int(0.06 * SR)), stoss(0.13, seed + 1), np.zeros(int(0.06 * SR)), stoss(0.13, seed + 2),
             np.zeros(int(0.07 * SR)), stoss(sek, seed + 3)]
    return np.concatenate(teile)


def pfeife(sek, seed, dreifach=False):
    """Trillerpfeife: hoher Ton, den die Kugel flattern lässt, mit Atem"""
    def stoss(dauer, s):
        t = P.T(dauer)
        r = P.R(s)
        tr = 0.5 + 0.5 * np.sin(2 * np.pi * 43 * t + r.uniform(0, 6))
        phase = np.cumsum(2850 * (1 + 0.035 * tr) * (1 - 0.03 * np.exp(-t / 0.02))) / SR
        x = np.sin(2 * np.pi * phase) * (0.55 + 0.45 * tr) + 0.3 * np.sin(4 * np.pi * phase) * tr
        x += 0.35 * P.svf(r.standard_normal(len(t)), 3000.0, 1.5, "bp")
        return x * np.minimum(1, t / 0.008) * np.clip((dauer - t) / 0.03, 0, 1)
    if not dreifach:
        return stoss(sek, seed)
    return np.concatenate([stoss(0.11, seed), np.zeros(int(0.07 * SR)), stoss(0.11, seed + 1), np.zeros(int(0.07 * SR)), stoss(sek, seed + 2)])


def sub_drop(sek=2.2):
    t = P.T(sek)
    f = 30 + 110 * np.exp(-t / 0.45)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR)
    return P.sat(x, 1.5) * np.minimum(1, t / 0.005) * np.clip((sek - t) / 0.4, 0, 1)


def alarm(sek=1.6):
    t = P.T(sek)
    f = np.where((t * 5).astype(int) % 2 == 0, 932.0, 698.0)
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.6 + np.sin(2 * np.pi * np.cumsum(f) / SR)
    x = P.svf(x, 2200.0, 1.2, "lp")
    return x * np.minimum(1, t / 0.004) * np.clip((sek - t) / 0.05, 0, 1)


def main(kenney, kerstin, piper_stimme):
    import json
    zeilen = []

    def ablegen(name, x, quelle, datei):
        if FB.schreiben(ZIEL, "pad " + name, x, "pad"):
            zeilen.append(f"| pad {name} | {quelle} | {datei} |")

    # 1. Ansagen
    for name, dateien in ANSAGEN.items():
        if isinstance(dateien, str):
            x = kuerzen(FB.lesen(os.path.join(kenney, dateien)))
            datei = "`" + dateien.split("/", 2)[2] + "`"
        else:
            x = np.zeros(int((0.5 * (len(dateien) - 1) + 1.5) * SR))
            for i, d in enumerate(dateien):
                teil = kuerzen(FB.lesen(os.path.join(kenney, d)))[:int(1.4 * SR)]
                x[int(0.5 * i * SR):int(0.5 * i * SR) + len(teil)] += teil
            x = kuerzen(x)
            datei = "aus " + ", ".join("`" + os.path.basename(d) + "`" for d in dateien)
        ablegen("Ansage " + name, sprache(x), "Kenney Voiceover", datei)
    # 2. Sätze
    ausrichtung = {}
    for zeile in open(os.path.join(kerstin, "kerstin_align.jsonl"), encoding="utf-8"):
        e = json.loads(zeile)
        ausrichtung[e["id"]] = [w for w in e["words"] if w["word"] != "<eps>" and w["phones"]]
    texte = dict(z.rstrip("\n").split("|", 1) for z in open(os.path.join(kerstin, "metadata.csv"), encoding="utf-8"))
    pfade = [f"verified/de_rhasspy-{nr}.flac" for nr in SAETZE]
    subprocess.run(["git", "-C", kerstin, "checkout", "HEAD", "--"] + pfade, check=True)
    for nr, (name, teil) in SAETZE.items():
        x = FB.lesen(os.path.join(kerstin, f"verified/de_rhasspy-{nr}.flac"))
        text = texte["de_rhasspy-" + nr]
        if teil:
            w = ausrichtung["de_rhasspy-" + nr][teil[0]:teil[1]]
            von = w[0]["phones"][0]["start"]
            bis = w[-1]["phones"][-1]["start"] + w[-1]["phones"][-1]["duration"]
            x = x[max(0, int((von - 0.03) * SR)):int((bis + 0.06) * SR)]
            text = " ".join(text.split()[teil[0]:teil[1]])
        ablegen("Satz " + name, sprache(kuerzen(x)), "dataset-voice-kerstin", f"`de_rhasspy-{nr}` – „{text}“")
    # 3. Weisheiten (Computerstimme)
    with tempfile.TemporaryDirectory() as tmp:
        for name, text in WEISHEITEN.items():
            wav = os.path.join(tmp, "w.wav")
            subprocess.run([sys.executable, "-m", "piper", "-m", piper_stimme, "-f", wav, "--length-scale", "1.12", "--sentence-silence", "0.35"],
                           input=text.encode("utf-8"), check=True, capture_output=True)
            x = umtasten(kuerzen(FB.lesen(wav)), 2 ** (2.5 / 12))
            x = sprache(x)
            x = np.concatenate([x, np.zeros(int(0.9 * SR))])
            x = P.hall(x, 1.4, 0.35, 0.3, seed=len(name))
            ablegen("Weisheit " + name, x / np.abs(x).max() * 0.9, "Piper, Stimme Thorsten (Computerstimme)", f"„{text}“")
    # 4. Spiel-Effekte
    for name, d in SPIEL.items():
        x = kuerzen(FB.lesen(os.path.join(kenney, d)), 0.01)[:int(3.0 * SR)]
        ablegen(name, P.blende(x / max(1e-9, np.abs(x).max()) * 0.9, 0.001, 0.05), "Kenney " + ("Digital SFX" if d.startswith(DIG) else "Sci-Fi Sounds"),
                "`" + os.path.basename(d) + "`")
    # 5. berechnet
    for name, x in (("Lufthorn 1", lufthorn(392.0, 1.0, 11)), ("Lufthorn 2", lufthorn(311.0, 1.3, 12)), ("Lufthorn Dreifach", lufthorn(392.0, 0.9, 13, True)),
                    ("Lufthorn kurz", lufthorn(415.0, 0.28, 14)), ("Trillerpfeife", pfeife(0.7, 21)), ("Trillerpfeife Dreifach", pfeife(0.6, 22, True)),
                    ("Sub Drop", sub_drop()), ("Alarm", alarm())):
        ablegen(name, x / np.abs(x).max() * 0.9, "berechnet", "`werkzeug/sprueche_bauen.py`")

    liz = os.path.join(ZIEL, "LIZENZ.md")
    vorn, _, rest = open(liz, encoding="utf-8").read().partition(KOPF)
    rest = rest.partition("\n## ")[2]                       # spätere Abschnitte (Lesungen, Trash) bleiben erhalten
    text = vorn.rstrip("\n")
    text += (KOPF + "\n\nGebaut von `werkzeug/sprueche_bauen.py`. Alles gemeinfrei (CC0 1.0).\n\n"
             "- **Ansagen und Spiel-Effekte:** Kenney (www.kenney.nl) – Voiceover Pack, Voiceover Pack (Fighter), Digital SFX, Sci-Fi Sounds – CC0. "
             "Geholt vom Spiegel https://github.com/zuujis-cc0/opengameart-kenney-sound-effect\n"
             "- **Sätze:** rhasspy, dataset-voice-kerstin, https://github.com/rhasspy/dataset-voice-kerstin – CC0. Echte Aufnahmen einer Sprecherin.\n"
             "- **Weisheiten:** KEINE Aufnahmen, sondern eine Computerstimme: eigene Sprüche, gesprochen von Piper (https://github.com/rhasspy/piper, MIT) "
             "mit der Stimme „Thorsten (low)“. Deren Datensatz Thorsten-Voice ist CC0; das Stimm-Modell wurde laut seiner Karte auf einem Modell der "
             "englischen Stimme „Ryan“ weitertrainiert, deren Datensatz (RyanSpeech) unter CC BY-NC-SA 4.0 steht. In den Klängen hier steckt keine "
             "Aufnahme daraus. Wer ganz sichergehen will, löscht die Dateien `pad Weisheit …`.\n"
             "- **Lufthorn, Trillerpfeife, Sub Drop, Alarm:** berechnet.\n\n"
             "| Klang | Quelle | Datei / Text |\n|---|---|---|\n" + "\n".join(zeilen) + "\n")
    if rest:
        text += "\n## " + rest
    open(liz, "w", encoding="utf-8").write(text)
    print(len(zeilen), "Klänge im Fach pad")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
