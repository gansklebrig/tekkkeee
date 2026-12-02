# -*- coding: utf-8 -*-
"""Pads der Live-Seite: acht Knöpfe, die einzelne Klänge abfeuern – Ansagen, Sätze, Weisheiten, Hupen, Effekte. Auf die nächste Achtel gesetzt.

Bänke: je acht Plätze; ein Platz nennt Anfänge von Klang-Namen (aus dem Fach „frei“). Gespielt wird der erste vorhandene;
tonale Klänge (Vocal-Chops, gesungene Vokale, Chor) werden in die Tonart des Tracks gestimmt, Rufe und Effekte nicht.
Geteilt von der Zynthian-Oberfläche und der Handy-App."""
import re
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
    "Tao 6": [
        ("Einheit", 0, _l("Tao Einheit"), False),
        ("Er wirkt", 1, _l("Tao Er wirkt"), False),
        ("Geheimes Leben", 2, _l("Tao Geheimes Leben"), False),
        ("Seele bilden", 3, _l("Tao Seele bilden"), False),
        ("Menschen lieben", 4, _l("Tao Menschen lieben"), False),
        ("Man schaut", 5, _l("Tao Man schaut"), False),
        ("Gestaltlose Gestalt", 6, _l("Tao Gestaltlose Gestalt"), False),
        ("Alter Anfang", 7, _l("Tao Alter Anfang"), False),
    ],
    "Tao 7": [
        ("Klarheit", 0, _l("Tao Klarheit"), False),
        ("Das Ewige", 1, _l("Tao Das Ewige"), False),
        ("Werft weg das Wissen", 2, _l("Tao Werft weg das Wissen"), False),
        ("Großes Opfer", 3, _l("Tao Großes Opfer"), False),
        ("Herz eines Toren", 4, _l("Tao Herz eines Toren"), False),
        ("Ach so klug", 5, _l("Tao Ach so klug"), False),
        ("Ich allein", 6, _l("Tao Ich allein"), False),
        ("Der Same", 7, _l("Tao Der Same"), False),
    ],
    "Tao 8": [
        ("Frei von Sorgen", 0, _l("Tao Frei von Sorgen"), False),
        ("Wirbelsturm", 1, _l("Tao Wirbelsturm"), False),
        ("Auf den Zehen", 2, _l("Tao Auf den Zehen"), False),
        ("Allein steht es", 3, _l("Tao Allein steht es"), False),
        ("Im Kreis", 4, _l("Tao Im Kreis"), False),
        ("Mutter der Welt", 5, _l("Tao Mutter der Welt"), False),
        ("Seinen Namen", 6, _l("Tao Seinen Namen"), False),
        ("Nach der Erde", 7, _l("Tao Nach der Erde"), False),
    ],
    "Tao 9": [
        ("Nach dem Himmel", 0, _l("Tao Nach dem Himmel"), False),
        ("Nach dem Sinn", 1, _l("Tao Nach dem Sinn"), False),
        ("Nach sich selber", 2, _l("Tao Nach sich selber"), False),
        ("Guter Wanderer", 3, _l("Tao Guter Wanderer"), False),
        ("Guter Redner", 4, _l("Tao Guter Redner"), False),
        ("Guter Rechner", 5, _l("Tao Guter Rechner"), False),
        ("Ewiges Leben", 6, _l("Tao Ewiges Leben"), False),
        ("Geistiges Ding", 7, _l("Tao Geistiges Ding"), False),
    ],
    "Tao 10": [
        ("Wer sie behandelt", 0, _l("Tao Wer sie behandelt"), False),
        ("Waffen", 1, _l("Tao Waffen"), False),
        ("Überströmend", 2, _l("Tao Überströmend"), False),
        ("Kein Ende", 3, _l("Tao Kein Ende"), False),
        ("Das Unsichtbare", 4, _l("Tao Das Unsichtbare"), False),
        ("Sein und Schein", 5, _l("Tao Sein und Schein"), False),
        ("Das Eine", 6, _l("Tao Das Eine"), False),
        ("Wurde fest", 7, _l("Tao Wurde fest"), False),
    ],
    "Tao 11": [
        ("Durch das Eine", 0, _l("Tao Durch das Eine"), False),
        ("Klarer Sinn", 1, _l("Tao Klarer Sinn"), False),
        ("Höchstes Leben", 2, _l("Tao Höchstes Leben"), False),
        ("Höchste Reinheit", 3, _l("Tao Höchste Reinheit"), False),
        ("Keine Ecken", 4, _l("Tao Keine Ecken"), False),
        ("Nach dem Licht", 5, _l("Tao Nach dem Licht"), False),
        ("Wie dumm", 6, _l("Tao Wie dumm"), False),
        ("Wie stumm", 7, _l("Tao Wie stumm"), False),
    ],
    "Tao 12": [
        ("Reinheit und Stille", 0, _l("Tao Reinheit und Stille"), False),
        ("Kein Genüge", 1, _l("Tao Kein Genüge"), False),
        ("Weiß doch alles", 2, _l("Tao Weiß doch alles"), False),
        ("Einen Anfang", 3, _l("Tao Einen Anfang"), False),
        ("Tiefe Wurzel", 4, _l("Tao Tiefe Wurzel"), False),
        ("Unten bleiben", 5, _l("Tao Unten bleiben"), False),
        ("Das Große im Kleinen", 6, _l("Tao Das Große im Kleinen"), False),
        ("Als Leichtes", 7, _l("Tao Als Leichtes"), False),
    ],
    "Tao 13": [
        ("Als Kleines", 0, _l("Tao Als Kleines"), False),
        ("Drei Schätze", 1, _l("Tao Drei Schätze"), False),
        ("Durch Liebe", 2, _l("Tao Durch Liebe"), False),
        ("Gehen ohne Beine", 3, _l("Tao Gehen ohne Beine"), False),
        ("Leicht zu verstehen", 4, _l("Tao Leicht zu verstehen"), False),
        ("Von selbst", 5, _l("Tao Von selbst"), False),
        ("Gesellen des Lebens", 6, _l("Tao Gesellen des Lebens"), False),
        ("Gefällt", 7, _l("Tao Gefällt"), False),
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
    "Griechen 3": [
        ("Bad Witnesses", 0, _l("Heraklit Bad Witnesses"), False),
        ("If You Do Not Hope", 1, _l("Heraklit If You Do Not Hope"), False),
        ("Neither Plainly", 2, _l("Heraklit Neither Plainly"), False),
        ("Death of Earth", 3, _l("Heraklit Death Of Earth"), False),
        ("Never Sets", 4, _l("Heraklit Never Sets"), False),
        ("Day and Night", 5, _l("Heraklit Day And Night"), False),
        ("Comes and Goes", 6, _l("Heraklit Comes And Goes"), False),
        ("Strife Is Right", 7, _l("Heraklit Strife Is Right"), False),
    ],
    "Griechen 4": [
        ("One Wisdom", 0, _l("Heraklit One Wisdom"), False),
        ("The Bow", 1, _l("Heraklit The Bow"), False),
        ("Beginning and End", 2, _l("Heraklit Beginning And End"), False),
        ("Limits of the Soul", 3, _l("Heraklit Limits Of The Soul"), False),
        ("Inquired of Myself", 4, _l("Heraklit Inquired Of Myself"), False),
        ("Sickness", 5, _l("Heraklit Sickness"), False),
        ("Self Control", 6, _l("Heraklit Self Control"), False),
        ("One Day", 7, _l("Heraklit One Day"), False),
    ],
    "Griechen 5": [
        ("After Death", 0, _l("Heraklit After Death"), False),
        ("One End", 1, _l("Heraklit One End"), False),
        ("Night and Day", 2, _l("Parmenides Night And Day"), False),
        ("Continuous One", 3, _l("Parmenides Continuous One"), False),
        ("Light and Dark", 4, _l("Parmenides Light And Dark"), False),
        ("Borrowed Light", 5, _l("Parmenides Borrowed Light"), False),
        ("At His Feet", 6, _l("Thales At His Feet"), False),
        ("God Is the Mind", 7, _l("Thales God Is The Mind"), False),
    ],
    "Griechen 6": [
        ("Mind and Thought", 0, _l("Xenophanes Mind And Thought"), False),
        ("In the Beginning", 1, _l("Xenophanes In The Beginning"), False),
        ("Our Wisdom", 2, _l("Xenophanes Our Wisdom"), False),
        ("Their Gods", 3, _l("Xenophanes Their Gods"), False),
        ("Incomprehensible", 4, _l("Xenophanes Incomprehensible"), False),
        ("Without Beginning", 5, _l("Xenophanes Without Beginning"), False),
        ("Compressed Cloud", 6, _l("Xenophanes Compressed Cloud"), False),
        ("All Together", 7, _l("Anaxagoras All Together"), False),
    ],
    "Griechen 7": [
        ("Weakness of Senses", 0, _l("Anaxagoras Weakness Of Senses"), False),
        ("Infinite Worlds", 1, _l("Anaximenes Infinite Worlds"), False),
        ("Hear My Words", 2, _l("Empedokles Hear My Words"), False),
        ("Solitude", 3, _l("Empedokles Solitude"), False),
        ("Breathe", 4, _l("Empedokles Breathe"), False),
        ("Will of Chance", 5, _l("Empedokles Will Of Chance"), False),
        ("Strange Place", 6, _l("Empedokles Strange Place"), False),
        ("Nothing", 7, _l("Zenon Nothing"), False),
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
    "Nietzsche 3": [
        ("Truth is a Woman", 0, _l("Nietzsche Truth Is A Woman"), False),
        ("Will to Truth", 1, _l("Nietzsche Will To Truth"), False),
        ("Will to Power", 2, _l("Nietzsche Will To Power"), False),
        ("Falseness", 3, _l("Nietzsche Falseness"), False),
        ("Untruth", 4, _l("Nietzsche Untruth"), False),
        ("Stoicism", 5, _l("Nietzsche Stoicism"), False),
        ("Tyrannical Impulse", 6, _l("Nietzsche Tyrannical Impulse"), False),
        ("Cause and Effect", 7, _l("Nietzsche Cause And Effect"), False),
    ],
    "Nietzsche 4": [
        ("Refutable", 0, _l("Nietzsche Refutable"), False),
        ("Mythology", 1, _l("Nietzsche Mythology"), False),
        ("Strong and Weak", 2, _l("Nietzsche Strong And Weak"), False),
        ("Interpretation", 3, _l("Nietzsche Interpretation"), False),
        ("Sail Away", 4, _l("Nietzsche Sail Away"), False),
        ("The Rule", 5, _l("Nietzsche The Rule"), False),
        ("Understood", 6, _l("Nietzsche Understood"), False),
        ("The Very Few", 7, _l("Nietzsche The Very Few"), False),
    ],
    "Nietzsche 5": [
        ("Follies", 0, _l("Nietzsche Follies"), False),
        ("Pure Air", 1, _l("Nietzsche Pure Air"), False),
        ("Bad Character", 2, _l("Nietzsche Bad Character"), False),
        ("Ticklish", 3, _l("Nietzsche Ticklish"), False),
        ("Mighty Unity", 4, _l("Nietzsche Mighty Unity"), False),
        ("From Within", 5, _l("Nietzsche From Within"), False),
        ("The Devil", 6, _l("Nietzsche The Devil"), False),
        ("No Arguments", 7, _l("Nietzsche No Arguments"), False),
    ],
    "Nietzsche 6": [
        ("Loves the Mask", 0, _l("Nietzsche Loves The Mask"), False),
        ("Goodness in Craft", 1, _l("Nietzsche Goodness In Craft"), False),
        ("Needs a Mask", 2, _l("Nietzsche Needs A Mask"), False),
        ("Own Tests", 3, _l("Nietzsche Own Tests"), False),
        ("A Prison", 4, _l("Nietzsche A Prison"), False),
        ("Own Liberation", 5, _l("Nietzsche Own Liberation"), False),
        ("Conserve Oneself", 6, _l("Nietzsche Conserve Oneself"), False),
        ("My Opinion", 7, _l("Nietzsche My Opinion"), False),
    ],
    "Nietzsche 7": [
        ("Good is no Longer Good", 0, _l("Nietzsche Good Is No Longer Good"), False),
        ("Abyss is for the Profound", 1, _l("Nietzsche Abyss Is For The Profound"), False),
        ("Rare for the Rare", 2, _l("Nietzsche Rare For The Rare"), False),
        ("Love Brings to Light", 3, _l("Nietzsche Love Brings To Light"), False),
        ("Great Epochs", 4, _l("Nietzsche Great Epochs"), False),
        ("Platonism", 5, _l("Nietzsche Platonism"), False),
        ("Wander", 6, _l("Nietzsche Wander"), False),
        ("Free Spirits", 7, _l("Nietzsche Free Spirits"), False),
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
    "Carroll": [
        ("Strangeness", 0, _l("Carroll Strangeness"), False),
        ("Wretched Night", 1, _l("Carroll Wretched Night"), False),
        ("Wings", 2, _l("Carroll Wings"), False),
        ("Gibber", 3, _l("Carroll Gibber"), False),
        ("Made of Money", 4, _l("Carroll Made Of Money"), False),
        ("Tibbets", 5, _l("Carroll Tibbets"), False),
        ("Have I Slept", 6, _l("Carroll Have I Slept"), False),
        ("The Sea", 7, _l("Carroll The Sea"), False),
    ],
    "Carroll 2": [
        ("An Idiot", 0, _l("Carroll An Idiot"), False),
        ("Choose the Sea", 1, _l("Carroll Choose The Sea"), False),
        ("Mystic Awful", 2, _l("Carroll Mystic Awful"), False),
        ("Failed Entirely", 3, _l("Carroll Failed Entirely"), False),
        ("Didn't Matter", 4, _l("Carroll Didn't Matter"), False),
        ("Unpleasant People", 5, _l("Carroll Unpleasant People"), False),
        ("Saddest Music", 6, _l("Carroll Saddest Music"), False),
        ("Full of Blubber", 7, _l("Carroll Full Of Blubber"), False),
    ],
    "Carroll 3": [
        ("No Escape", 0, _l("Carroll No Escape"), False),
        ("But a Thought", 1, _l("Carroll But A Thought"), False),
        ("The More Exceeds", 2, _l("Carroll The More Exceeds"), False),
        ("Cheese of Chalk", 3, _l("Carroll Cheese Of Chalk"), False),
        ("Engaging", 4, _l("Carroll Engaging"), False),
        ("Spasmodic", 5, _l("Carroll Spasmodic"), False),
        ("Mental Squint", 6, _l("Carroll Mental Squint"), False),
        ("Sensation", 7, _l("Carroll Sensation"), False),
    ],
    "Carroll 4": [
        ("Sailed Backwards", 0, _l("Carroll Sailed Backwards"), False),
        ("Human Perversity", 1, _l("Carroll Human Perversity"), False),
        ("Balanced Mind", 2, _l("Carroll Balanced Mind"), False),
        ("Place for a Snark", 3, _l("Carroll Place For A Snark"), False),
        ("Three Times", 4, _l("Carroll Three Times"), False),
        ("Forgotten His Name", 5, _l("Carroll Forgotten His Name"), False),
        ("Toasted Cheese", 6, _l("Carroll Toasted Cheese"), False),
        ("Courage is Perfect", 7, _l("Carroll Courage Is Perfect"), False),
    ],
    "Carroll 5": [
        ("Conventional Signs", 0, _l("Carroll Conventional Signs"), False),
        ("Absolute Blank", 1, _l("Carroll Absolute Blank"), False),
        ("Judicious Advice", 2, _l("Carroll Judicious Advice"), False),
        ("Silence Supreme", 3, _l("Carroll Silence Supreme"), False),
        ("Striking a Light", 4, _l("Carroll Striking A Light"), False),
        ("Smiles and Soap", 5, _l("Carroll Smiles And Soap"), False),
        ("Vanish Away", 6, _l("Carroll Vanish Away"), False),
        ("Quivering Curds", 7, _l("Carroll Quivering Curds"), False),
    ],
    "Carroll 6": [
        ("Hebrew and Dutch", 0, _l("Carroll Hebrew And Dutch"), False),
        ("Try All That You Don't", 1, _l("Carroll Try All That You Don't"), False),
        ("Jubjub", 2, _l("Carroll Jubjub"), False),
        ("Perfectly True", 3, _l("Carroll Perfectly True"), False),
        ("But the Brain", 4, _l("Carroll But The Brain"), False),
        ("Ahead of the Fashion", 5, _l("Carroll Ahead Of The Fashion"), False),
        ("Seventy Years", 6, _l("Carroll Seventy Years"), False),
        ("Guilty", 7, _l("Carroll Guilty"), False),
    ],
    "Carroll 7": [
        ("Utter Inanity", 0, _l("Carroll Utter Inanity"), False),
        ("Boojum", 1, _l("Carroll Boojum"), False),
        ("X Squared", 2, _l("Carroll X Squared"), False),
        ("Toothache", 3, _l("Carroll Toothache"), False),
        ("Absolute Prostration", 4, _l("Carroll Absolute Prostration"), False),
        ("What's O'Clock", 5, _l("Carroll What's O'Clock"), False),
        ("Little Souls", 6, _l("Carroll Little Souls"), False),
        ("Golden Slime", 7, _l("Carroll Golden Slime"), False),
    ],
    "Miller": [
        ("Cease to Be", 0, _l("Miller Cease To Be"), False),
        ("Income Tax", 1, _l("Miller Income Tax"), False),
        ("Naughty Surd", 2, _l("Miller Naughty Surd"), False),
        ("Never Algebra", 3, _l("Miller Never Algebra"), False),
        ("Just a Chore", 4, _l("Miller Just A Chore"), False),
        ("No One Knows", 5, _l("Miller No One Knows"), False),
        ("You Know What", 6, _l("Miller You Know What"), False),
        ("The Residue", 7, _l("Miller The Residue"), False),
    ],
    "Miller 2": [
        ("Corrupt Politics", 0, _l("Miller Corrupt Politics"), False),
        ("Pockets", 1, _l("Miller Pockets"), False),
        ("Face of Nature", 2, _l("Miller Face Of Nature"), False),
        ("Reached on Foot", 3, _l("Miller Reached On Foot"), False),
        ("Behave as If", 4, _l("Miller Behave As If"), False),
        ("Too Emotional", 5, _l("Miller Too Emotional"), False),
        ("No Poise", 6, _l("Miller No Poise"), False),
        ("The Oak Tree", 7, _l("Miller The Oak Tree"), False),
    ],
    "Miller 3": [
        ("Afraid of Mice", 0, _l("Miller Afraid Of Mice"), False),
        ("We Feel", 1, _l("Miller We Feel"), False),
        ("A Fad", 2, _l("Miller A Fad"), False),
        ("Honestly", 3, _l("Miller Honestly"), False),
        ("Beautiful Present", 4, _l("Miller Beautiful Present"), False),
        ("Very Human Beings", 5, _l("Miller Very Human Beings"), False),
        ("Hooray", 6, _l("Miller Hooray"), False),
        ("Hip Hip Hooray", 7, _l("Miller Hip Hip Hooray"), False),
    ],
    "Feminismus": [
        ("What Is Feminism", 0, _l("Feminismus What Is Feminism"), False),
        ("Except a Man", 1, _l("Feminismus Except A Man"), False),
        ("How to Be a Woman", 2, _l("Feminismus How To Be A Woman"), False),
        ("Longing to Be Free", 3, _l("Feminismus Longing To Be Free"), False),
        ("Tyrannies Afar", 4, _l("Feminismus Tyrannies Afar"), False),
        ("So Much Alike", 5, _l("Feminismus So Much Alike"), False),
        ("Domestic Duties", 6, _l("Feminismus Domestic Duties"), False),
        ("Do Not Want Pockets", 7, _l("Feminismus Do Not Want Pockets"), False),
    ],
    "Feminismus 2": [
        ("Not the Train", 0, _l("Feminismus Not The Train"), False),
        ("Benefit Men", 1, _l("Feminismus Benefit Men"), False),
        ("The Armory", 2, _l("Feminismus The Armory"), False),
        ("Manly Man", 3, _l("Feminismus Manly Man"), False),
        ("Unfit for Government", 4, _l("Feminismus Unfit For Government"), False),
        ("Jobs Back", 5, _l("Feminismus Jobs Back"), False),
        ("Wives Support Husbands", 6, _l("Feminismus Wives Support Husbands"), False),
        ("Quick and Red", 7, _l("Feminismus Quick And Red"), False),
    ],
    "Feminismus 3": [
        ("Nonsense Talked by Men", 0, _l("Feminismus Nonsense Talked By Men"), False),
        ("Pardoned Crook", 1, _l("Feminismus Pardoned Crook"), False),
        ("No Home", 2, _l("Feminismus No Home"), False),
        ("Patriotic Angels", 3, _l("Feminismus Patriotic Angels"), False),
        ("Biased Attestation", 4, _l("Feminismus Biased Attestation"), False),
        ("Melt Away", 5, _l("Feminismus Melt Away"), False),
        ("Enslaved", 6, _l("Feminismus Enslaved"), False),
        ("What Men Believe", 7, _l("Feminismus What Men Believe"), False),
    ],
    "Feminismus 4": [
        ("Not Inferior", 0, _l("Feminismus Not Inferior"), False),
        ("In No Way Inferior", 1, _l("Feminismus In No Way Inferior"), False),
        ("Equal, Not Slave", 2, _l("Feminismus Equal Not Slave"), False),
        ("Equal Terms", 3, _l("Feminismus Equal Terms"), False),
        ("Better, Not Worse", 4, _l("Feminismus Better Not Worse"), False),
        ("Never Be Slaves", 5, _l("Feminismus Never Be Slaves"), False),
        ("Champion", 6, _l("Feminismus Champion"), False),
        ("Equal of Any Poet", 7, _l("Feminismus Equal Of Any Poet"), False),
    ],
    "Feminismus 5": [
        ("Arranged to Suit Men", 0, _l("Feminismus Arranged To Suit Men"), False),
        ("Mere Figment", 1, _l("Feminismus Mere Figment"), False),
        ("Men Triumph", 2, _l("Feminismus Men Triumph"), False),
        ("Price of Pride", 3, _l("Feminismus Price Of Pride"), False),
        ("Law Unaltered", 4, _l("Feminismus Law Unaltered"), False),
        ("Economic Basis", 5, _l("Feminismus Economic Basis"), False),
        ("Infallibility", 6, _l("Feminismus Infallibility"), False),
        ("Merely a Thing", 7, _l("Feminismus Merely A Thing"), False),
    ],
    "Feminismus 6": [
        ("Complementary Halves", 0, _l("Feminismus Complementary Halves"), False),
        ("Divided Whole", 1, _l("Feminismus Divided Whole"), False),
        ("Hand in Hand", 2, _l("Feminismus Hand In Hand"), False),
        ("The Word Different", 3, _l("Feminismus The Word Different"), False),
        ("Bald-Headed", 4, _l("Feminismus Bald Headed"), False),
        ("Men Become Women", 5, _l("Feminismus Men Become Women"), False),
        ("Keep a Secret", 6, _l("Feminismus Keep A Secret"), False),
        ("Free Creature", 7, _l("Feminismus Free Creature"), False),
    ],
    "Feminismus 7": [
        ("Moral Strength", 0, _l("Feminismus Moral Strength"), False),
        ("Pure Intellect", 1, _l("Feminismus Pure Intellect"), False),
        ("Sex War", 2, _l("Feminismus Sex War"), False),
        ("Free Human Beings", 3, _l("Feminismus Free Human Beings"), False),
        ("Heart of Iron", 4, _l("Feminismus Heart Of Iron"), False),
        ("Thinking Animal", 5, _l("Feminismus Thinking Animal"), False),
        ("Soul of Sappho", 6, _l("Feminismus Soul Of Sappho"), False),
        ("Three Times", 7, _l("Feminismus Three Times"), False),
    ],
    "Menschlich": [
        ("Das dunkle Weib", 0, _l("Menschlich Dunkles Weib"), False),
        ("Mannheit und Weibheit", 1, _l("Menschlich Mannheit Und Weibheit"), False),
        ("Das Weiche siegt", 2, _l("Menschlich Das Weiche Siegt"), False),
        ("Durch Stille", 3, _l("Menschlich Durch Stille"), False),
        ("Wasser", 4, _l("Menschlich Wasser"), False),
        ("Weiß jedermann", 5, _l("Menschlich Weiß Jedermann"), False),
        ("Keine Verworfenen", 6, _l("Menschlich Keine Verworfenen"), False),
        ("Stoff für die Guten", 7, _l("Menschlich Stoff Für Die Guten"), False),
    ],
    "Menschlich 2": [
        ("Warum wegwerfen?", 0, _l("Menschlich Warum Wegwerfen"), False),
        ("Menschen retten", 1, _l("Menschlich Menschen Retten"), False),
        ("Menschenmord", 2, _l("Menschlich Menschenmord"), False),
        ("Indefeasible Worth", 3, _l("Menschlich Indefeasible Worth"), False),
        ("Equal Rights", 4, _l("Menschlich Equal Rights"), False),
        ("Without Pay", 5, _l("Menschlich Without Pay"), False),
        ("Judge of Another", 6, _l("Menschlich Judge Of Another"), False),
        ("All Human Beings Alike", 7, _l("Menschlich All Human Beings Alike"), False),
    ],
    "Menschlich 3": [
        ("Self-Evident", 0, _l("Menschlich Self-Evident"), False),
        ("Some Talent", 1, _l("Menschlich Some Talent"), False),
        ("Before we Observe It", 2, _l("Menschlich Before We Observe It"), False),
        ("Mantle of Glory", 3, _l("Menschlich Mantle Of Glory"), False),
        ("Responded to the Need", 4, _l("Menschlich Responded To The Need"), False),
        ("Moral Equal", 5, _l("Menschlich Moral Equal"), False),
        ("Unity", 6, _l("Menschlich Unity"), False),
        ("Worth His Salt", 7, _l("Menschlich Worth His Salt"), False),
    ],
    "Menschlich 4": [
        ("Rights of the Few", 0, _l("Menschlich Rights Of The Few"), False),
        ("Human Kindness", 1, _l("Menschlich Human Kindness"), False),
        ("Women Will Go On", 2, _l("Menschlich Women Will Go On"), False),
        ("Two Legs", 3, _l("Menschlich Two Legs"), False),
        ("Being Different", 4, _l("Menschlich Being Different"), False),
        ("Uncommonly Glad", 5, _l("Menschlich Uncommonly Glad"), False),
        ("Wooden Fences", 6, _l("Menschlich Wooden Fences"), False),
        ("Football for Women", 7, _l("Menschlich Football For Women"), False),
    ],
    "Chesterton": [
        ("Unable to Wander", 0, _l("Chesterton Unable To Wander"), False),
        ("Extraordinary Visions", 1, _l("Chesterton Extraordinary Visions"), False),
        ("The Nursery", 2, _l("Chesterton The Nursery"), False),
        ("Like the Tides", 3, _l("Chesterton Like The Tides"), False),
        ("Love Makes the World", 4, _l("Chesterton Love Makes The World"), False),
        ("Paint Before Draw", 5, _l("Chesterton Paint Before Draw"), False),
        ("Defining", 6, _l("Chesterton Defining"), False),
        ("A Toy and a Trick", 7, _l("Chesterton A Toy And A Trick"), False),
    ],
    "Chesterton 2": [
        ("Easy to Please", 0, _l("Chesterton Easy To Please"), False),
        ("Abolishes Something", 1, _l("Chesterton Abolishes Something"), False),
        ("I Am Heavy", 2, _l("Chesterton I Am Heavy"), False),
        ("Verging on Indifference", 3, _l("Chesterton Verging On Indifference"), False),
        ("Beetroots", 4, _l("Chesterton Beetroots"), False),
        ("A Hundred Arts", 5, _l("Chesterton A Hundred Arts"), False),
        ("Coal Owner", 6, _l("Chesterton Coal Owner"), False),
        ("Powers of a Saint", 7, _l("Chesterton Powers Of A Saint"), False),
    ],
    "Chesterton 3": [
        ("Free Men", 0, _l("Chesterton Free Men"), False),
        ("A Good Murder", 1, _l("Chesterton A Good Murder"), False),
        ("Like An Eagle", 2, _l("Chesterton Like An Eagle"), False),
        ("A Squeak", 3, _l("Chesterton A Squeak"), False),
        ("Enthusiasm for Pigs", 4, _l("Chesterton Enthusiasm For Pigs"), False),
        ("Pigs Can Fly", 5, _l("Chesterton Pigs Can Fly"), False),
        ("Has Shape", 6, _l("Chesterton Has Shape"), False),
        ("Somewhat Mortal", 7, _l("Chesterton Somewhat Mortal"), False),
    ],
    "Chesterton 4": [
        ("Whale and Death", 0, _l("Chesterton Whale And Death"), False),
        ("Humorous", 1, _l("Chesterton Humorous"), False),
        ("Laughable Whale", 2, _l("Chesterton Laughable Whale"), False),
        ("Cosmic Conspirators", 3, _l("Chesterton Cosmic Conspirators"), False),
        ("No Way of Behaving", 4, _l("Chesterton No Way Of Behaving"), False),
        ("Ten Hats", 5, _l("Chesterton Ten Hats"), False),
        ("Pagoda of Hats", 6, _l("Chesterton Pagoda Of Hats"), False),
        ("What He Wants", 7, _l("Chesterton What He Wants"), False),
    ],
    "Chesterton 5": [
        ("Proper Use", 0, _l("Chesterton Proper Use"), False),
        ("A Drum", 1, _l("Chesterton A Drum"), False),
        ("Not Been Granted", 2, _l("Chesterton Not Been Granted"), False),
        ("Order Stars", 3, _l("Chesterton Order Stars"), False),
        ("No Metaphors", 4, _l("Chesterton No Metaphors"), False),
        ("Prodigal Father", 5, _l("Chesterton Prodigal Father"), False),
        ("Price of Humility", 6, _l("Chesterton Price Of Humility"), False),
        ("Our Blunders", 7, _l("Chesterton Our Blunders"), False),
    ],
    "Hypnose": [
        ("Mesmerism", 0, _l("Hypnose Mesmerism"), False),
        ("Number 26", 1, _l("Hypnose Number 26"), False),
        ("Intensely Cold", 2, _l("Hypnose Intensely Cold"), False),
        ("Stand Still", 3, _l("Hypnose Stand Still"), False),
        ("Deafening", 4, _l("Hypnose Deafening"), False),
        ("Mighty Fire", 5, _l("Hypnose Mighty Fire"), False),
        ("Beings All About", 6, _l("Hypnose Beings All About"), False),
        ("Absorbed", 7, _l("Hypnose Absorbed"), False),
    ],
    "Hypnose 2": [
        ("Mighty Chord", 0, _l("Hypnose Mighty Chord"), False),
        ("Expanding", 1, _l("Hypnose Expanding"), False),
        ("Not Silence", 2, _l("Hypnose Not Silence"), False),
        ("Consciousness Lost", 3, _l("Hypnose Consciousness Lost"), False),
        ("Believe Anything", 4, _l("Hypnose Believe Anything"), False),
        ("Intoxication", 5, _l("Hypnose Intoxication"), False),
        ("Imaginary Beings", 6, _l("Hypnose Imaginary Beings"), False),
        ("Obey Suggestions", 7, _l("Hypnose Obey Suggestions"), False),
    ],
    "Adler": [
        ("Unperturbed", 0, _l("Adler Unperturbed"), False),
        ("Divine Completeness", 1, _l("Adler Divine Completeness"), False),
        ("Within Reach", 2, _l("Adler Within Reach"), False),
        ("Great Secret", 3, _l("Adler Great Secret"), False),
        ("Ultimate End", 4, _l("Adler Ultimate End"), False),
        ("Nirvana", 5, _l("Adler Nirvana"), False),
        ("Good and Goodness", 6, _l("Adler Good And Goodness"), False),
        ("Thy Last Hour", 7, _l("Adler Thy Last Hour"), False),
    ],
    "Adler 2": [
        ("Still Beautiful", 0, _l("Adler Still Beautiful"), False),
        ("Farthest Bounds", 1, _l("Adler Farthest Bounds"), False),
        ("Tough Fibre", 2, _l("Adler Tough Fibre"), False),
        ("My Neighbour", 3, _l("Adler My Neighbour"), False),
        ("Far More", 4, _l("Adler Far More"), False),
        ("Sin in the Abstract", 5, _l("Adler Sin In The Abstract"), False),
        ("Fallen as He Did", 6, _l("Adler Fallen As He Did"), False),
        ("Change Places", 7, _l("Adler Change Places"), False),
    ],
    "Adler 3": [
        ("Forgiveness", 0, _l("Adler Forgiveness"), False),
        ("Human Shape", 1, _l("Adler Human Shape"), False),
        ("What We Have Been", 2, _l("Adler What We Have Been"), False),
        ("Theory in the Air", 3, _l("Adler Theory In The Air"), False),
        ("The Contradiction", 4, _l("Adler The Contradiction"), False),
        ("Truly Two", 5, _l("Adler Truly Two"), False),
        ("Take Care of Themselves", 6, _l("Adler Take Care Of Themselves"), False),
        ("To the Finish", 7, _l("Adler To The Finish"), False),
    ],
    "Warfield": [
        ("In Our Sins", 0, _l("Warfield In Our Sins"), False),
        ("Other Side of Death", 1, _l("Warfield Other Side Of Death"), False),
        ("Great Harvest", 2, _l("Warfield Great Harvest"), False),
        ("Faith in a Fact", 3, _l("Warfield Faith In A Fact"), False),
        ("The Heart Itself", 4, _l("Warfield The Heart Itself"), False),
        ("Prayer Meeting", 5, _l("Warfield Prayer Meeting"), False),
        ("Bewildered", 6, _l("Warfield Bewildered"), False),
        ("Steam in It", 7, _l("Warfield Steam In It"), False),
    ],
    "Warfield 2": [
        ("Sucking the Honey", 0, _l("Warfield Sucking The Honey"), False),
        ("Digestion", 1, _l("Warfield Digestion"), False),
        ("Greatly True", 2, _l("Warfield Greatly True"), False),
        ("Give Us Life", 3, _l("Warfield Give Us Life"), False),
        ("Die Not", 4, _l("Warfield Die Not"), False),
        ("Repair Thou It", 5, _l("Warfield Repair Thou It"), False),
        ("Appalling Spectacle", 6, _l("Warfield Appalling Spectacle"), False),
        ("A Mind", 7, _l("Warfield A Mind"), False),
    ],
    "Balladen": [
        ("Beg Your Bacon", 0, _l("Ballade Beg Your Bacon"), False),
        ("Any Food", 1, _l("Ballade Any Food"), False),
        ("Injure Nothing", 2, _l("Ballade Injure Nothing"), False),
        ("Ding Dong", 3, _l("Ballade Ding Dong"), False),
        ("Wholesome Hunger", 4, _l("Ballade Wholesome Hunger"), False),
        ("Never Waked", 5, _l("Ballade Never Waked"), False),
        ("Constant Mistress", 6, _l("Ballade Constant Mistress"), False),
        ("Night Crow", 7, _l("Ballade Night Crow"), False),
    ],
    "Balladen 2": [
        ("Apollo", 0, _l("Ballade Apollo"), False),
        ("Bloody Wars", 1, _l("Ballade Bloody Wars"), False),
        ("Tom Rhinoceros", 2, _l("Ballade Tom Rhinoceros"), False),
        ("Horse of Air", 3, _l("Ballade Horse Of Air"), False),
        ("Ghosts and Shadows", 4, _l("Ballade Ghosts And Shadows"), False),
        ("World's End", 5, _l("Ballade World's End"), False),
        ("Three Ravens", 6, _l("Ballade Three Ravens"), False),
        ("Hey Down", 7, _l("Ballade Hey Down"), False),
    ],
    "Balladen 3": [
        ("Breakfast", 0, _l("Ballade Breakfast"), False),
        ("Yo Ho Ho", 1, _l("Ballade Yo Ho Ho"), False),
        ("Never Despair", 2, _l("Ballade Never Despair"), False),
        ("Moustache", 3, _l("Ballade Moustache"), False),
        ("Will Decay", 4, _l("Ballade Will Decay"), False),
        ("Bushy Tail", 5, _l("Ballade Bushy Tail"), False),
        ("Twinkydoodle", 6, _l("Ballade Twinkydoodle"), False),
        ("Box of Gold", 7, _l("Ballade Box Of Gold"), False),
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
    "Trash 4": [
        ("Chill-Out-Schiene", 0, _t("Chill-Out-Schiene"), False),
        ("Repetitive Gesten", 1, _t("Repetitive Gesten"), False),
        ("Rhythmisch ausgesaugt", 2, _t("Rhythmisch ausgesaugt"), False),
        ("Logik modifiziert", 3, _t("Logik modifiziert"), False),
        ("Berühren sich nicht", 4, _t("Berühren sich nicht"), False),
        ("Zeit zum Nachdenken", 5, _t("Zeit zum Nachdenken"), False),
        ("Geschwätz, Unsinn", 6, _t("Geschwätz Unsinn"), False),
        ("Raus aus meinem Laden!", 7, _t("Raus aus meinem Laden"), False),
    ],
    "Trash 5": [
        ("Ich verstehe das nicht", 0, _t("Ich verstehe das nicht"), False),
        ("War zu bescheiden", 1, _t("Zu bescheiden"), False),
        ("Zutiefst human", 2, _t("Zutiefst human"), False),
        ("Kopf oder Zahl", 3, _t("Kopf oder Zahl"), False),
        ("Lautstärkeregler!", 4, _t("Lautstärkeregler"), False),
        ("Nasenlöcher", 5, _t("Nasenlöcher"), False),
        ("Herausforderungen", 6, _t("Herausforderungen"), False),
        ("Fräsmaschine?", 7, _t("Fräsmaschine"), False),
    ],
    "Trash 6": [
        ("Kofferraum auf?", 0, _t("Kofferraum"), False),
        ("Zwei Dinge", 1, _t("Zwei Dinge"), False),
        ("Schweröl", 2, _t("Schweröl"), False),
        ("Keine Trumpffarbe", 3, _t("Keine Trumpffarbe"), False),
        ("Tüte Süßigkeiten", 4, _t("Tüte Süßigkeiten"), False),
        ("Wichtige Richtlinie", 5, _t("Wichtige Richtlinie"), False),
        ("Mogli weigert sich", 6, _t("Mogli weigert sich"), False),
        ("Gespött der Medien", 7, _t("Gespött der Medien"), False),
    ],
    "Trash 7": [
        ("Politischer Wille?", 0, _t("Politischer Wille"), False),
        ("Europa hilfreich", 1, _t("Europa hilfreich"), False),
        ("Keine Entscheidung", 2, _t("Keinerlei Entscheidung"), False),
        ("Nicht alleine", 3, _t("Nicht alleine gewinnen"), False),
        ("Voll und ganz", 4, _t("Voll und ganz"), False),
        ("Der Stöpsel", 5, _t("Der Stöpsel"), False),
        ("Ungestüm", 6, _t("Ungestüm"), False),
        ("Glückwunsch!", 7, _t("Herzlichen Glückwunsch"), False),
    ],
    "Trash 8": [
        ("Zwei Euro pro Paar", 0, _t("Zwei Euro pro Paar"), False),
        ("Begrüßenswert", 1, _t("Begrüßenswerte Methode"), False),
        ("Biomüll", 2, _t("Biomüll"), False),
        ("Zu nobel", 3, _t("Zu nobel"), False),
        ("Selten fertig", 4, _t("Selten fertiggestellt"), False),
        ("Kein Bezugspunkt", 5, _t("Kein Bezugspunkt"), False),
        ("Teufelskreis", 6, _t("Teufelskreis"), False),
        ("Canyons", 7, _t("Canyons"), False),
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


LIEBLINGE = "★ Lieblinge"                                    # füllt sich selbst: die meistgespielten und am besten bewerteten Pads


def _eintrag(name, farbe, anfaenge, gestimmt, grundton, skala, stimmen):
    k = _finden(anfaenge)
    e = {"name": name, "farbe": farbe, "kennung": k, "slot": -1, "rate": 1.0, "gain": 0.8, "st": 0.0}
    if k:
        e["slot"] = klang.platz(k)[0]
        st = _verschiebung(k, gestimmt, int(grundton) % 12, skala, stimmen)
        if st is not None:
            e["rate"], e["st"] = round(2.0 ** (st / 12.0), 5), st
        m = klang.merkmal(k)                                    # Pads stehen vorn: knapp unter der Kick, nicht so leise wie eine Begleitspur
        if m:
            e["gain"] = round(max(0.3, min(2.5, 10 ** ((klang.KICK_BEZUG + PAD_DB - m["laut"]) / 20.0))), 3)
    return e


_NACH_KENNUNG = None


def nach_kennung():
    """Kennung („frei/pad Lesung Tao Wasser“) → (Bank, Pad-Zeile) – für die Lieblinge-Bank und das Nachrücken"""
    global _NACH_KENNUNG
    if _NACH_KENNUNG is None:
        _NACH_KENNUNG = {}
        for b, zeilen in BAENKE.items():
            for z in zeilen:
                k = _finden(z[2])
                if k and k not in _NACH_KENNUNG:
                    _NACH_KENNUNG[k] = (b, z)
    return _NACH_KENNUNG


def belegung(bank, grundton=0, skala=None, stimmen=True, weg=(), lieblinge=()):
    """→ Liste von acht Einträgen: {"name", "farbe", "kennung", "slot", "rate", "gain", "st"} (kennung None, wenn der Klang fehlt;
    st = Verschiebung in Halbtönen). stimmen=False: nur die gestimmten Pads (Chops) folgen der Tonart.
    weg: ausgeblendete Kennungen – an ihre Stelle rückt ein anderer Klang aus derselben Kategorie.
    lieblinge: Kennungen für die Bank „★ Lieblinge“ (die besten zuerst)."""
    weg = set(weg or ())
    if bank == LIEBLINGE:
        nk = nach_kennung()
        raus = []
        for k in lieblinge or ():
            if k in nk and k not in weg and len(raus) < 8:
                z = nk[k][1]
                raus.append(_eintrag(z[0], len(raus), z[2], z[3], grundton, skala, stimmen))
        while len(raus) < 8:
            raus.append({"name": "–", "farbe": len(raus), "kennung": None, "slot": -1, "rate": 1.0, "gain": 0.8, "st": 0.0})
        return raus
    zeilen = BAENKE.get(bank) or BAENKE["Stimmen"]
    raus = [_eintrag(name, farbe, anfaenge, gestimmt, grundton, skala, stimmen) for name, farbe, anfaenge, gestimmt in zeilen]
    if weg and any(e["kennung"] in weg for e in raus):
        kat = kategorie(bank if bank in BAENKE else "Stimmen")
        da = {e["kennung"] for e in raus}
        vorrat = (z for b in BANK_NAMEN if b != bank and kategorie(b) == kat for z in BAENKE[b])
        for i, e in enumerate(raus):
            if e["kennung"] not in weg:
                continue
            for z in vorrat:
                k = _finden(z[2])
                if k and k not in weg and k not in da:
                    raus[i] = _eintrag(z[0], e["farbe"], z[2], z[3], grundton, skala, stimmen)
                    da.add(k)
                    break
            else:
                raus[i] = dict(e, name="–", kennung=None, slot=-1)
    return raus


# Kategorien für die Bank-Reiter über den Pads (Bühnen-Layouts A und B): Name, Kürzel, welche Bänke dazugehören
KATEGORIEN = [
    ("Stimmen", ("Stimmen", "Ansagen", "Ansager")),
    ("Sätze", ("Sätze", "Weisheiten")),
    ("Tao", ("Tao",)),
    ("Griechen", ("Heraklit", "Griechen")),
    ("Nietzsche", ("Nietzsche",)),
    ("Hume", ("Hume",)),
    ("Unsinn", ("Carroll",)),
    ("Feminismus", ("Miller", "Feminismus")),
    ("Menschlich", ("Menschlich",)),
    ("Paradox", ("Chesterton",)),
    ("Trance", ("Hypnose",)),
    ("Weisheit", ("Adler", "Warfield")),
    ("Balladen", ("Balladen",)),
    ("Trash", ("Trash",)),
    ("Effekte", ("Chops", "Hupen", "Effekte", "Laser", "Ork-Rufe")),
]
EIGENE = "● Eigene"


def kategorie(bank):
    """zu welcher Kategorie gehört diese Bank? (Mikro-Aufnahmen → „● Eigene“)"""
    if bank == LIEBLINGE:
        return LIEBLINGE
    if bank not in BAENKE:
        return EIGENE
    for name, anfaenge in KATEGORIEN:
        if any(bank == a or bank.startswith(a + " ") for a in anfaenge):
            return name
    return "Effekte"


def gruppe(bank):
    """Gruppe einer Bank: „Tao 7“ → „Tao“, „Feminismus 2“ → „Feminismus“ (für die kurzen Bank-Listen)"""
    return re.sub(r"\s+\d+$", "", bank)
