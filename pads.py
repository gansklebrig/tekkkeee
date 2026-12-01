# -*- coding: utf-8 -*-
"""Pads der Live-Seite: acht Knöpfe, die einzelne Klänge abfeuern – Ansagen, Sätze, Weisheiten, Hupen, Effekte. Auf die nächste Achtel gesetzt.

Bänke: je acht Plätze; ein Platz nennt Anfänge von Klang-Namen (aus dem Fach „frei“). Gespielt wird der erste vorhandene;
tonale Klänge (Vocal-Chops, gesungene Vokale, Chor) werden in die Tonart des Tracks gestimmt, Rufe und Effekte nicht.
Geteilt von der Zynthian-Oberfläche und der Handy-App."""
import klang

# (Beschriftung, Farbe als Name aus bild.SPUR_FARBEN-Reihenfolge 0–7, Klang-Anfänge, gestimmt?)
def _l(name):
    return ("pad Lesung " + name,)


def _t(name):
    return ("pad Trash " + name,)


def _a(*namen):
    return tuple("pad " + n for n in namen)


BAENKE = {
    "Stimmen": [                                               # das Beste gemischt – die Bank, mit der man anfängt
        ("Go!", 0, _a("Ansage Go M"), False),
        ("Ready?", 1, _a("Ansage Ready M"), False),
        ("Level Up", 2, _a("Ansage Level Up F"), False),
        ("Fight!", 3, _a("Ansage Fight"), False),
        ("3 2 1 Go", 4, _a("Ansage Drei Zwei Eins Go M"), False),
        ("Neues Zeitalter", 5, _a("Satz Neues Zeitalter"), False),
        ("Schwingung", 6, _a("Weisheit Alles ist Schwingung"), False),
        ("Lufthorn", 7, _a("Lufthorn 1"), False),
    ],
    "Ansagen": [
        ("Ready?", 0, _a("Ansage Ready F"), False),
        ("Go!", 1, _a("Ansage Go F"), False),
        ("Go Go Go", 2, _a("Ansage Go Go Go M"), False),
        ("Power Up", 3, _a("Ansage Power Up M"), False),
        ("Level Up", 4, _a("Ansage Level Up M"), False),
        ("Hurry Up", 5, _a("Ansage Hurry Up M"), False),
        ("Final Round", 6, _a("Ansage Final Round M"), False),
        ("Game Over", 7, _a("Ansage Game Over M"), False),
    ],
    "Ansager": [
        ("Fight!", 0, _a("Ansage Fight"), False),
        ("Begin", 1, _a("Ansage Begin"), False),
        ("Combo", 2, _a("Ansage Combo"), False),
        ("Prepare Yourself", 3, _a("Ansage Prepare Yourself"), False),
        ("Round One", 4, _a("Ansage Round One"), False),
        ("Flawless Victory", 5, _a("Ansage Flawless Victory"), False),
        ("Sudden Death", 6, _a("Ansage Sudden Death"), False),
        ("Winner", 7, _a("Ansage Winner"), False),
    ],
    "Sätze": [
        ("Neues Zeitalter", 0, _a("Satz Neues Zeitalter"), False),
        ("Wieder atmen", 1, _a("Satz Wieder atmen"), False),
        ("Klangfarben", 2, _a("Satz Klangfarben"), False),
        ("Um Mitternacht", 3, _a("Satz Um Mitternacht"), False),
        ("Kopf hoch!", 4, _a("Satz Kopf hoch"), False),
        ("Nein, du Genie", 5, _a("Satz Nein du Genie"), False),
        ("Zombie", 6, _a("Satz Zombie"), False),
        ("Oh oh oh", 7, _a("Satz Oh oh oh"), False),
    ],
    "Sätze 2": [
        ("Wie Inseln", 0, _a("Satz Wie Inseln"), False),
        ("Kurz, schmerzlos", 1, _a("Satz Kurz und schmerzlos"), False),
        ("In einer Minute", 2, _a("Satz In einer Minute"), False),
        ("Woher das Geld?", 3, _a("Satz Woher das Geld"), False),
        ("Schäme dich", 4, _a("Satz Schäme dich"), False),
        ("Ich weiß …", 5, _a("Satz Ich weiß was Sie denken"), False),
        ("Der Arzt schwieg", 6, _a("Satz Der Arzt schwieg"), False),
        ("Komm, geh weg", 7, _a("Satz Komm geh weg"), False),
    ],
    "Weisheiten": [
        ("Schwingung", 0, _a("Weisheit Alles ist Schwingung"), False),
        ("Atme", 1, _a("Weisheit Atme"), False),
        ("Lass los", 2, _a("Weisheit Lass los"), False),
        ("Wir sind eins", 3, _a("Weisheit Wir sind eins"), False),
        ("Zeit: Illusion", 4, _a("Weisheit Zeit ist Illusion"), False),
        ("Folge dem Klang", 5, _a("Weisheit Folge dem Klang"), False),
        ("Alles fließt", 6, _a("Weisheit Alles fließt"), False),
        ("Wach auf", 7, _a("Weisheit Wach auf"), False),
    ],
    "Weisheiten 2": [
        ("Universum", 0, _a("Weisheit Du bist das Universum"), False),
        ("Drittes Auge", 1, _a("Weisheit Drittes Auge"), False),
        ("Meditation", 2, _a("Weisheit Tanz ist Meditation"), False),
        ("Hör den Bass", 3, _a("Weisheit Hör auf den Bass"), False),
        ("Hier und Jetzt", 4, _a("Weisheit Hier und Jetzt"), False),
        ("Frequenz", 5, _a("Weisheit Spür die Frequenz"), False),
        ("Nichts ist, wie …", 6, _a("Weisheit Nichts ist wie es scheint"), False),
        ("Bewusstsein", 7, _a("Weisheit Das Bewusstsein tanzt"), False),
    ],
    "Tao": [
        ("Der ewige Sinn", 0, _l("Tao Der ewige Sinn"), False),
        ("Der ewige Name", 1, _l("Tao Der ewige Name"), False),
        ("Nichtsein", 2, _l("Tao Nichtsein"), False),
        ("Sein, Nichtsein", 3, _l("Tao Sein und Nichtsein"), False),
        ("Wie eine Flöte", 4, _l("Tao Wie eine Flöte"), False),
        ("Geist des Tals", 5, _l("Tao Geist des Tals"), False),
        ("Der große Ton", 6, _l("Tao Der große Ton"), False),
        ("Eins, Zwei, Drei", 7, _l("Tao Eins Zwei Drei"), False),
    ],
    "Tao 2": [
        ("Selbst kennen", 0, _l("Tao Wer sich selber kennt"), False),
        ("Selbst besiegen", 1, _l("Tao Wer sich selber besiegt"), False),
        ("Das Weiche siegt", 2, _l("Tao Das Weiche siegt"), False),
        ("Wie das Wasser", 3, _l("Tao Wie das Wasser"), False),
        ("Tausend Meilen", 4, _l("Tao Tausend Meilen"), False),
        ("Wahre Worte", 5, _l("Tao Wahre Worte"), False),
        ("Wer weiß …", 6, _l("Tao Wer weiß redet nicht"), False),
        ("Ohne aus der Tür", 7, _l("Tao Ohne aus der Tür"), False),
    ],
    "Tao 3": [
        ("Augen blind", 0, _l("Tao Augen blind"), False),
        ("Ohren taub", 1, _l("Tao Ohren taub"), False),
        ("Dreißig Speichen", 2, _l("Tao Dreißig Speichen"), False),
        ("Rückkehr", 3, _l("Tao Rückkehr"), False),
        ("Das große Bild", 4, _l("Tao Das große Bild"), False),
        ("Güte, Tiefe", 5, _l("Tao Güte in der Tiefe"), False),
        ("Kleine Fische", 6, _l("Tao Kleine Fische"), False),
        ("Der Weise", 7, _l("Tao Der Weise"), False),
    ],
    "Tao 4": [
        ("Wirken ohne Handeln", 0, _l("Tao Wirken ohne Handeln"), False),
        ("Immer strömend", 1, _l("Tao Immer strömend"), False),
        ("Opferhunde", 2, _l("Tao Opferhunde"), False),
        ("Festhalten", 3, _l("Tao Festhalten"), False),
        ("Werk vollbracht", 4, _l("Tao Werk vollbracht"), False),
        ("Herzen toll", 5, _l("Tao Herzen toll"), False),
        ("Schaffe Leere", 6, _l("Tao Schaffe Leere"), False),
        ("Halb wird ganz", 7, _l("Tao Halb wird ganz"), False),
    ],
    "Tao 5": [
        ("Es gibt ein Ding", 0, _l("Tao Es gibt ein Ding"), False),
        ("Lernen und Sinn", 1, _l("Tao Lernen und Sinn"), False),
        ("Weich und schwach", 2, _l("Tao Weich und schwach"), False),
        ("Mund verschließen", 3, _l("Tao Mund verschließen"), False),
        ("Gnade", 4, _l("Tao Gnade"), False),
        ("Ohne Machen", 5, _l("Tao Ohne Machen"), False),
        ("Das Allerweichste", 6, _l("Tao Das Allerweichste"), False),
        ("Verliert nichts", 7, _l("Tao Verliert nichts"), False),
    ],
    "Heraklit": [
        ("Same River", 0, _l("Heraklit Same River"), False),
        ("We Are, Are Not", 1, _l("Heraklit We Are And Are Not"), False),
        ("Fire", 2, _l("Heraklit Exchanged For Fire"), False),
        ("War Is the Father", 3, _l("Heraklit War Is The Father"), False),
        ("Hidden Harmony", 4, _l("Heraklit Hidden Harmony"), False),
        ("Way Up, Way Down", 5, _l("Heraklit Way Up And Down"), False),
        ("Sun Is New", 6, _l("Heraklit Sun Is New"), False),
        ("In Change Is Rest", 7, _l("Heraklit In Change Is Rest"), False),
    ],
    "Heraklit 2": [
        ("Ever-Living Fire", 0, _l("Heraklit Ever Living Fire"), False),
        ("Bow and Lyre", 1, _l("Heraklit Bow And Lyre"), False),
        ("Nature Hides", 2, _l("Heraklit Nature Loves"), False),
        ("Character", 3, _l("Heraklit Character"), False),
        ("Good and Evil", 4, _l("Heraklit Good And Evil"), False),
        ("Time Is a Child", 5, _l("Heraklit Child Playing"), False),
        ("Beautiful Harmony", 6, _l("Heraklit Beautiful Harmony"), False),
        ("One World", 7, _l("Heraklit One World"), False),
    ],
    "Griechen": [
        ("From All Comes One", 0, _l("Heraklit From All Comes One"), False),
        ("Immortals", 1, _l("Heraklit Immortals Are Mortal"), False),
        ("Light at Night", 2, _l("Heraklit Light At Night"), False),
        ("All Things Are One", 3, _l("Heraklit All Things Are One"), False),
        ("Sound and Silence", 4, _l("Pythagoras Sound And Silence"), False),
        ("Harmony and Number", 5, _l("Pythagoras Harmony And Number"), False),
        ("Rhythm and Melody", 6, _l("Pythagoras Rhythm And Melody"), False),
        ("Thought and Being", 7, _l("Parmenides Thought And Being"), False),
    ],
    "Griechen 2": [
        ("Portion of All", 0, _l("Anaxagoras Portion Of Everything"), False),
        ("Mingling", 1, _l("Anaxagoras Mingling"), False),
        ("Vision of the Unseen", 2, _l("Anaxagoras Vision Of The Unseen"), False),
        ("Hair from Not-Hair?", 3, _l("Anaxagoras Hair"), False),
        ("Dogs Bark", 4, _l("Heraklit Dogs Bark"), False),
        ("Gold Seekers", 5, _l("Heraklit Gold Seekers"), False),
        ("Sun Is New", 6, _l("Heraklit Sun Is New"), False),
        ("War Is the Father", 7, _l("Heraklit War Is The Father"), False),
    ],
    "Nietzsche": [
        ("Monsters", 0, _l("Nietzsche Monsters"), False),
        ("The Abyss", 1, _l("Nietzsche Abyss"), False),
        ("Beyond Good & Evil", 2, _l("Nietzsche Beyond Good And Evil"), False),
        ("Music", 3, _l("Nietzsche Music"), False),
        ("Moral Phenomena", 4, _l("Nietzsche Moral Phenomena"), False),
        ("Insanity", 5, _l("Nietzsche Insanity"), False),
        ("Around the Hero", 6, _l("Nietzsche Around The Hero"), False),
        ("Love Every Fate", 7, _l("Nietzsche Love Every Fate"), False),
    ],
    "Nietzsche 2": [
        ("Child at Play", 0, _l("Nietzsche Maturity"), False),
        ("Great Sentiments", 1, _l("Nietzsche Great Sentiments"), False),
        ("Explained", 2, _l("Nietzsche Explained"), False),
        ("Tree of Knowledge", 3, _l("Nietzsche Tree Of Knowledge"), False),
        ("Signs of Health", 4, _l("Nietzsche Signs Of Health"), False),
        ("Concealing Oneself", 5, _l("Nietzsche Concealing Oneself"), False),
        ("Desires", 6, _l("Nietzsche Desires"), False),
        ("Conscience Bites", 7, _l("Nietzsche Conscience"), False),
    ],
    "Hume": [
        ("Abstract Reasoning?", 0, _l("Hume Abstract Reasoning"), False),
        ("Matter of Fact?", 1, _l("Hume Matter Of Fact"), False),
        ("To the Flames", 2, _l("Hume To The Flames"), False),
        ("Bundle of Perceptions", 3, _l("Hume Bundle Of Perceptions"), False),
        ("A Kind of Theatre", 4, _l("Hume Theatre"), False),
        ("Catch Myself", 5, _l("Hume Catch Myself"), False),
        ("Above the Clouds", 6, _l("Hume Above The Clouds"), False),
        ("True Sceptic", 7, _l("Hume True Sceptic"), False),
    ],
    "Trash": [
        ("Kommissionspräsidentin!", 0, _t("Frau Kommissionspräsidentin"), False),
        ("Oomen-Ruijten, bitte!", 1, _t("Frau Oomen-Ruijten bitte"), False),
        ("Verzögert-epigäisch", 2, _t("Verzögert epigäisch"), False),
        ("Embryo gekrümmt", 3, _t("Der Embryo ist gekrümmt"), False),
        ("Gössner parteilos", 4, _t("Gössner ist parteilos"), False),
        ("Getriebeöl", 5, _t("Getriebeöl"), False),
        ("Tanz subventionieren", 6, _t("Tanz subventionieren"), False),
        ("Alles Leben auslöschen", 7, _t("Alles Leben auslöschen"), False),
    ],
    "Trash 2": [
        ("Neunkirchen-Seelscheid", 0, _t("Neunkirchen-Seelscheid"), False),
        ("Achänen, Pappus", 1, _t("Achänen und Pappus"), False),
        ("USB-Schnittstelle", 2, _t("USB-Schnittstelle"), False),
        ("Interlaken?", 3, _t("Was ist in Interlaken passiert"), False),
        ("Der Verbraucher", 4, _t("Liest der Verbraucher"), False),
        ("Herr Kommissar", 5, _t("Herr Kommissar"), False),
        ("Feuerstöße", 6, _t("Feuerstöße"), False),
        ("Besitzt einen Hund", 7, _t("Besitzt einen Hund"), False),
    ],
    "Trash 3": [
        ("Myon-Kammern", 0, _t("Myon-Kammern"), False),
        ("Staubfäden", 1, _t("Staubfäden"), False),
        ("Junge Leute gehen weg", 2, _t("Die jungen Leute gehen weg"), False),
        ("Bangladesch", 3, _t("Neujahr in Bangladesch"), False),
        ("Olivbraun", 4, _t("Überwiegend olivbraun"), False),
        ("Band löste sich auf", 5, _t("Die Band löste sich auf"), False),
        ("Zukunft der Menschheit", 6, _t("Zukunft der Menschheit"), False),
        ("Diskussionen dauern", 7, _t("Die Diskussionen dauern an"), False),
    ],
    "Chops": [
        ("Ah-Chop", 0, ("stimme Chop Ah 2",), True),
        ("Da-Chop", 1, ("stimme Chop Da 2",), True),
        ("Ya-Chop", 2, ("stimme Chop Ya 3",), True),
        ("Na-Chop", 3, ("stimme Chop Na 2",), True),
        ("Oh-Chop", 4, ("stimme Chop Oh 2",), True),
        ("Wa-Chop", 5, ("stimme Chop Wa 2",), True),
        ("Chor Ah", 6, ("stimme Vokal A", "atmo Chor"), True),
        ("Roboter", 7, ("stimme Roboter 1", "stimme Mehackit Robot1"), False),
    ],
    "Hupen": [
        ("Lufthorn", 0, _a("Lufthorn 1"), False),
        ("Lufthorn ×3", 1, _a("Lufthorn Dreifach"), False),
        ("Lufthorn kurz", 2, _a("Lufthorn kurz"), False),
        ("Lufthorn tief", 3, _a("Lufthorn 2"), False),
        ("Trillerpfeife", 4, _a("Trillerpfeife"), False),
        ("Pfeife ×3", 5, _a("Trillerpfeife Dreifach"), False),
        ("Alarm", 6, _a("Alarm"), False),
        ("Sub-Drop", 7, _a("Sub Drop"), False),
    ],
    "Effekte": [
        ("Scratch", 0, ("fx Scratch 1", "fx Vinyl Scratch"), False),
        ("Einschlag", 1, ("fx Impact1", "fx Einschlag", "fx Cineboom"), False),
        ("Sirene", 2, ("fx Dub Sirene", "fx Handsirene"), False),
        ("Rückwärts", 3, ("fx Rückwärts", "fx Swoosh"), False),
        ("Backspin", 4, ("fx Vinyl Backspin", "fx Vinyl Rewind"), False),
        ("Federhall", 5, ("fx Federhall 1",), False),
        ("Gong", 6, ("fx Gong",), False),
        ("Crash", 7, ("fx Linn Crash", "fx 505 Crash"), False),
    ],
    "Laser": [
        ("Laser", 0, _a("Laser 1"), False),
        ("Laser 2", 1, _a("Laser 2"), False),
        ("Großer Laser", 2, _a("Großer Laser"), False),
        ("Phaser auf", 3, _a("Phaser Auf"), False),
        ("Phaser ab", 4, _a("Phaser Ab"), False),
        ("Power-Up", 5, _a("Power Up 2"), False),
        ("Zap", 6, _a("Zap Auf"), False),
        ("Explosion", 7, _a("Explosion 1"), False),
    ],
    "Ork-Rufe": [                                               # die alten, geschrienen Rufe – wer es hart mag
        ("Are You Ready", 0, ("stimme Ruf Are You Ready",), False),
        ("Here We Go", 1, ("stimme Ruf Here We Go",), False),
        ("Lets Go", 2, ("stimme Ruf Lets Go",), False),
        ("Drop The Bass", 3, ("stimme Ruf Drop The Bass",), False),
        ("Yeah", 4, ("stimme Ruf Yeah",), False),
        ("Turn It Up", 5, ("stimme Ruf Turn It Up",), False),
        ("Hey!", 6, ("stimme Ausruf Hey",), False),
        ("Growl", 7, ("stimme Growl A",), False),
    ],
}
BANK_NAMEN = list(BAENKE)


SPRACHE_WEIT = 1.0                                       # Gesprochenes wird höchstens so viele Halbtöne verschoben (6 % schneller/langsamer)
PAD_DB = -2.0                                            # so laut steht ein Pad bei 100 %: 2 dB unter einer typischen Kick
PEGEL_STUFEN = (0.5, 0.7, 1.0, 1.4, 2.0, 2.8)             # Pad-Pegel (1,0 = 100 %)
SEND_STUFEN = (0.0, 0.15, 0.3, 0.5, 0.75, 1.0)           # Pad-Echo und Pad-Hall


def _finden(anfaenge):
    alle = klang.frei_liste()
    for a in anfaenge:
        for n in alle:
            if n == a or n.startswith(a + " ") or n.startswith(a):
                return "frei/" + n
    return None


def _sprache(kennung):
    """gesprochen (Ansage, Satz, Weisheit, Ruf)? Dann darf nur ganz sanft gestimmt werden."""
    n = kennung.split("/", 1)[-1]
    return n.startswith(("pad Ansage ", "pad Satz ", "pad Weisheit ", "pad Lesung ", "pad Trash ", "stimme Ruf ", "stimme Ausruf ", "stimme Growl ", "stimme Roboter", "stimme Mehackit"))


def _verschiebung(kennung, gestimmt, grundton, skala, stimmen):
    """Um wie viele Halbtöne das Pad verschoben wird, damit es zur Tonart passt (None = bleibt, wie es ist).
    - gestimmte Pads (Chops, Chor): immer genau auf den Grundton,
    - Effekte mit klarem Ton (Lufthorn, Pfeife, Alarm, Sirene …): auf Grundton oder Quinte, was näher liegt,
    - Gesprochenes: höchstens einen Halbton, auf den nächsten Ton der Tonleiter – das hört man als „passt“, nicht als Verzerrung."""
    if gestimmt:
        return klang.stimmung(kennung, grundton)
    if not stimmen:
        return None
    if _sprache(kennung):
        import modell
        return klang.stimmung(kennung, grundton, tuple(modell.SKALEN.get(skala) or modell.SKALEN["Moll"]), weit=SPRACHE_WEIT)
    return klang.stimmung(kennung, grundton, (0, 7))


def belegung(bank, grundton=0, skala=None, stimmen=True):
    """→ Liste von acht Einträgen: {"name", "farbe", "kennung", "slot", "rate", "gain", "st"} (kennung None, wenn der Klang fehlt;
    st = Verschiebung in Halbtönen). stimmen=False: nur die gestimmten Pads (Chops) folgen der Tonart."""
    raus = []
    for name, farbe, anfaenge, gestimmt in BAENKE.get(bank) or BAENKE["Stimmen"]:
        k = _finden(anfaenge)
        e = {"name": name, "farbe": farbe, "kennung": k, "slot": -1, "rate": 1.0, "gain": 0.8, "st": 0.0}
        if k:
            e["slot"] = klang.platz(k)[0]
            st = _verschiebung(k, gestimmt, int(grundton) % 12, skala, stimmen)
            if st is not None:
                e["rate"], e["st"] = round(2.0 ** (st / 12.0), 5), st
            m = klang.merkmal(k)                            # Pads stehen vorn: knapp unter der Kick, nicht so leise wie eine Begleitspur
            if m:
                e["gain"] = round(max(0.3, min(2.5, 10 ** ((klang.KICK_BEZUG + PAD_DB - m["laut"]) / 20.0))), 3)
        raus.append(e)
    return raus
