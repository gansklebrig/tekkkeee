# -*- coding: utf-8 -*-
"""Der Bass-Bogen (ab 1.67): die Bassfigur entwickelt sich über das ganze Lied – wie die Melodie seit 1.44.

Bis 1.65 hatte ein Wurf **eine** Bassfigur. Die dreizehn Variationen bekamen davon nur kleine Abwandlungen
(generator.bass_luft, bass_sprung, bass_wende): eine Wendung am Taktende, ein paar Oktavsprünge, im Intro jeder zweite
Ton. Welche Sechzehntel besetzt sind, wie lang die Töne sind und wie dicht es rollt, war vom Intro bis zum Outro
dasselbe. Bei Psy ist der Bass aber die Hauptstimme: wenn er sich nicht entwickelt, entwickelt sich der Track nicht.

Hier bekommt der Bass denselben Bogen wie die Melodie, nur mit anderen Mitteln:

  Entwicklung   Jede Variation steht für eine Stelle im Lied (Intro, Haupt, Voll, Break, Gipfel, Outro …). Der Bogen sagt
                je Stelle, welche **Stufe** der Figur dort spielt: knapp · atmend · voll · rollend · treibend · ausgedünnt ·
                weg. Die Stufen ändern die Figur selbst – welche Sechzehntel besetzt sind, welche Stufen der Tonleiter,
                wie lang die Töne sind –, nicht nur die Lautstärke.
  Zweiter Lauf  Haupt 2/3 und Voll 2/3 bekommen ausdrücklich andere Stufen als Haupt und Voll: der zweite Durchlauf des
                Lieds klingt im Bass anders als der erste.
  Filterfahrt   Je Teil eine eigene Fahrt der Filterfrequenz des Basses (verlauf() – die Regie legt sie live auf Spur 4,
                genau wie bogen.verlauf die der Melodie auf Spur 5). Bei Dark Psy und Hi-Tech ist diese wandernde
                Filterfrequenz das halbe Genre.
  Rollen        Die Psy-Grundregel bleibt: die Kick steht auf der Viertel, der Bass füllt die Lücken. Keine Stufe setzt je
                einen Basston auf einen Kick-Schlag, und kein Basston klingt noch, wenn die nächste Kick kommt
                (kick_frei) – der Platz unter 200 Hz gehört der Kick, die Seitenkette der Mischung erledigt den Rest.
  Hi-Tech       Die Stufe „triole“ schiebt die Rollentöne auf das Triolen-Raster (Versatz ±33 % eines Sechzehntels):
                der „Triolen-Bass“, ohne am Raster der Maschine zu drehen.

Die Handschrift des Stils geht vor (genres.py): nach dem Bogen wird geprüft, ob die Bass-Pflichten des Stils noch
erfüllt sind („rollender Bass (KBBB)“, „Off-Beat-Bass“, „treibender Achtel-Bass“, „der Bass atmet“). Ist eine verletzt,
werden die ausgedünnten Stellen der Reihe nach zurückgenommen, bis sie wieder stimmt – notfalls der ganze Bogen.

Alles hier ist reine Rechnung (kein Gerät, kein Ton) und läuft unverändert in der Handy-Fassung. Gleiche Saat = gleicher
Wurf: alles Gewürfelte kommt aus random.Random("<Stil>/<Saat>/bassbogen").
"""
import math
import random as _random

try:
    import charakter as _ch
except ImportError:                      # pragma: no cover
    _ch = None
try:
    import genres as _genres
except ImportError:                      # pragma: no cover
    _genres = None

# Die dreizehn Plätze der Variationen (modell.ROLLE kennt dieselben Rollen)
PLAETZE = {0: "intro", 1: "haupt", 2: "voll", 3: "break", 4: "haupt2", 5: "haupt3", 6: "voll2", 7: "voll3",
           8: "gipfel", 9: "aufbau", 10: "nackt", 11: "outro", 12: "aufbau2"}

# ---------------------------------------------------------------------------------------------------------
# Die Stufen: was aus der Figur dieser Variation wird. Jede Stufe ist eine Kette von Schritten (siehe _stufe).
#   knapp     nur die tragenden Töne – die Figur ist angedeutet, nicht ausgespielt
#   atem      die letzte Viertel jedes Takts schweigt
#   voll      die Figur, wie der Würfel sie gebaut hat
#   kurz      dieselben Töne, trocken abgeschnitten (der kurze Abfall zur nächsten Kick)
#   lang      dieselben Töne, so lang wie möglich – bis kurz vor die nächste Kick
#   roll      alle freien Sechzehntel zwischen den Kicks besetzt: die volle rollende Figur
#   treiber   roll, aber die Betonung wandert auf das letzte Sechzehntel der Viertel (es drängt nach vorn)
#   oktav     einzelne unbetonte Töne springen eine Oktave
#   wende     am Ende des zweiten Takts eine Wendung (Oktave/Quinte)
#   triole    die Rollentöne auf dem Triolen-Raster (Hi-Tech)
#   weg       kein Bass
# ---------------------------------------------------------------------------------------------------------
STUFEN = ("knapp", "luecke", "atem", "voll", "kurz", "lang", "roll", "treiber", "oktav", "wende", "triole", "weg")
STUFEN_TEXT = {"knapp": "knapp", "luecke": "mit Lücke", "atem": "atmend", "voll": "voll", "kurz": "trocken", "lang": "gezogen",
               "roll": "rollend", "treiber": "treibend", "oktav": "mit Oktaven", "wende": "mit Wendung", "triole": "Triolen",
               "weg": "weg"}

# ---------------------------------------------------------------------------------------------------------
# Die Bogen-Formen: je Platz eine Kette von Stufen. Was nicht dasteht, bleibt „voll“.
# Die Formen sind so gebaut, dass die vollen Teile (Voll, Gipfel) nie dünner werden als der Stil es vorgibt –
# ausgedünnt wird nur dort, wo der Track ohnehin Luft holt (Intro, Break, Outro).
# ---------------------------------------------------------------------------------------------------------
FORMEN = {
    "Sog von unten": {
        "text": "knapp im Intro, Stufe für Stufe dichter, im Drop die volle Rolle",
        "plan": {"intro": ("knapp", "lang"), "haupt": ("luecke", "lang"), "voll": ("roll",), "break": ("knapp", "atem", "lang"),
                 "haupt2": ("luecke", "oktav"), "haupt3": ("roll", "kurz"), "voll2": ("roll", "wende"), "voll3": ("roll", "oktav"),
                 "gipfel": ("roll", "treiber"), "nackt": ("roll", "lang"), "outro": ("knapp", "atem"), "aufbau": ("voll",), "aufbau2": ("roll",)},
    },
    "Zwei Herzen": {
        "text": "der zweite Durchlauf hat eine andere Figur als der erste",
        "plan": {"intro": ("knapp", "atem"), "haupt": ("luecke", "kurz"), "voll": ("voll", "wende"), "break": ("weg",),
                 "haupt2": ("roll", "oktav"), "haupt3": ("roll", "treiber"), "voll2": ("roll", "oktav"), "voll3": ("roll", "treiber"),
                 "gipfel": ("roll", "oktav", "treiber"), "nackt": ("luecke", "lang"), "outro": ("atem", "lang"),
                 "aufbau": ("voll",), "aufbau2": ("roll",)},
    },
    "Treppe": {
        "text": "jeder Teil eine Stufe dichter, das Outro fällt zurück",
        "plan": {"intro": ("knapp", "lang"), "haupt": ("luecke", "atem", "kurz"), "voll": ("voll",), "break": ("knapp", "atem"),
                 "haupt2": ("luecke", "wende"), "haupt3": ("voll", "oktav"), "voll2": ("roll",), "voll3": ("roll", "wende"),
                 "gipfel": ("roll", "treiber"), "nackt": ("voll", "lang"), "outro": ("knapp", "lang"),
                 "aufbau": ("voll",), "aufbau2": ("roll",)},
    },
    "Pumpe": {
        "text": "voll und ausgedünnt im Wechsel – der Bass atmet mit dem Lied",
        "plan": {"intro": ("atem", "lang"), "haupt": ("luecke", "atem", "kurz"), "voll": ("roll",), "break": ("knapp", "atem", "lang"),
                 "haupt2": ("knapp", "oktav"), "haupt3": ("roll", "kurz"), "voll2": ("roll", "treiber"), "voll3": ("voll", "wende"),
                 "gipfel": ("roll", "treiber"), "nackt": ("roll", "lang"), "outro": ("atem",), "aufbau": ("voll",), "aufbau2": ("roll",)},
    },
    "Maschine": {
        "text": "durchgehend dicht – nur Intro, Break und Outro weichen ab",
        "plan": {"intro": ("knapp", "kurz"), "haupt": ("luecke",), "voll": ("roll",), "break": ("knapp", "atem"),
                 "haupt2": ("roll", "oktav"), "haupt3": ("luecke", "treiber"), "voll2": ("roll", "treiber"), "voll3": ("roll", "wende"),
                 "gipfel": ("roll", "treiber"), "nackt": ("roll", "lang"), "outro": ("atem", "lang"), "aufbau": ("voll",), "aufbau2": ("roll",)},
    },
    "Welle": {
        "text": "schwillt an und ebbt wieder ab, zweimal über das Lied",
        "plan": {"intro": ("knapp", "lang"), "haupt": ("luecke",), "voll": ("roll", "wende"), "break": ("atem", "lang"),
                 "haupt2": ("atem", "kurz"), "haupt3": ("voll", "oktav"), "voll2": ("roll", "treiber"), "voll3": ("roll",),
                 "gipfel": ("roll", "oktav"), "nackt": ("voll", "lang"), "outro": ("knapp", "atem", "lang"),
                 "aufbau": ("voll",), "aufbau2": ("roll",)},
    },
    "Triolen-Sog": {
        "text": "der zweite Durchlauf kippt in Triolen",
        "plan": {"intro": ("knapp", "kurz"), "haupt": ("luecke",), "voll": ("roll", "treiber"), "break": ("knapp", "atem"),
                 "haupt2": ("triole",), "haupt3": ("triole", "oktav"), "voll2": ("roll", "triole"), "voll3": ("roll", "treiber"),
                 "gipfel": ("roll", "treiber", "oktav"), "nackt": ("roll", "lang"), "outro": ("atem", "lang"),
                 "aufbau": ("voll",), "aufbau2": ("roll",)},
    },
}

# Je Stil-Familie der Vorrat an Formen (Name, Gewicht). „core“ und „psy“ kennen den Triolen-Sog.
VORRAT = {
    "psy":    [("Sog von unten", 26), ("Zwei Herzen", 22), ("Maschine", 16), ("Treppe", 14), ("Welle", 12), ("Triolen-Sog", 10)],
    "core":   [("Zwei Herzen", 24), ("Sog von unten", 22), ("Triolen-Sog", 18), ("Maschine", 16), ("Treppe", 12), ("Pumpe", 8)],
    "tekk":   [("Treppe", 26), ("Pumpe", 22), ("Sog von unten", 20), ("Maschine", 18), ("Zwei Herzen", 14)],
    "techno": [("Maschine", 28), ("Sog von unten", 22), ("Treppe", 20), ("Welle", 16), ("Pumpe", 14)],
    "ruhig":  [("Welle", 32), ("Pumpe", 24), ("Treppe", 20), ("Sog von unten", 14), ("Zwei Herzen", 10)],
    "dub":    [("Pumpe", 34), ("Welle", 30), ("Treppe", 20), ("Sog von unten", 16)],
    "welle":  [("Treppe", 28), ("Welle", 26), ("Maschine", 22), ("Zwei Herzen", 14), ("Pumpe", 10)],
    "hiphop": [("Pumpe", 30), ("Welle", 26), ("Treppe", 24), ("Zwei Herzen", 20)],
}

# Wie stark der Bogen je Stil-Familie ausschlägt (0 = aus, 1 = voll). Bei Psy ist der Bass die Hauptstimme – dort ganz;
# wo eine Aufnahme den Bass spielt (Dub, Hip-Hop) bleibt mehr von der gespielten Figur stehen.
STAERKE = {"psy": 1.0, "core": 1.0, "tekk": 0.8, "techno": 0.75, "ruhig": 0.6, "dub": 0.5, "welle": 0.6, "hiphop": 0.5}
# Welche Stufen eine Familie **nicht** bekommt (ab 1.68). Der Bogen darf die Handschrift eines Stils nicht überschreiben:
#   welle  Synthwave und Darkwave leben davon, dass der Bass auf dem Raster sitzt und nichts dazwischen liegt. „roll“,
#          „treiber“ und „triole“ setzen Töne zwischen die Bass-Töne, „kurz“ und „knapp“ nehmen ihnen die Länge – beides
#          misst tests/melodie_test.py als Genre-Verstoß („groove ≥ 95 %“, „keine Zufallstreffer zwischen den Bass-Tönen“).
#   ruhig  Dort soll der Bass lang und warm klingen; „kurz“ und „knapp“ machen ihn trocken (gemessen: Downtempo fiel von
#          3,0 auf 2,5 Schritte mittlerer Länge).
# Eine verbotene Stufe wird nicht weggelassen, sondern durch die nächstmildere ersetzt, damit der Bogen seine Gestalt behält.
STUFEN_TABU = {"welle": {"roll": "voll", "treiber": "oktav", "triole": "voll", "kurz": "voll", "knapp": "atem"},
               "ruhig": {"kurz": "lang", "knapp": "atem", "treiber": "oktav", "triole": "voll"}}
# Wie stark die Filterfahrt des Basses je Stil-Familie ausschlägt. Dark Psy und Hi-Tech: ganz.
FAHRT = {"psy": 1.0, "core": 1.0, "tekk": 0.65, "techno": 0.7, "ruhig": 0.45, "dub": 0.4, "welle": 0.45, "hiphop": 0.35}
# Stile, bei denen der Bass auf der Kick sitzt (808, Dub-Riddim, Achtel-Bass): dort gilt „kick_frei“ nicht –
# die Figur selbst sagt, ob sie die Kick meidet (siehe _meidet_kick).
CUT_MIN = 0.14                                      # so weit darf die Filterfahrt den Bass höchstens zudrehen
# Dub bleibt außen vor: dort ist der Bass Ton für Ton ein Riddim aus der Sammlung (dub.py), an dem nichts herumwürfelt –
# genau wie Arrangeur und zweiter Takt ihn in Ruhe lassen. Seine Entwicklung macht der Dub-Mischer (Spuren heraus, Echo).
OHNE_BOGEN = ("Dub",)
# Die beiden Aufbauten werden nie ausgedünnt, nur dichter: ein Aufbau ist eine Steigerung, und die Lied-Prüfung misst
# genau das Takt für Takt (tests/lied_test.py, „Energiekurve: Aufbau steigt“). Was dort an Bass steht, hat der Würfel mit
# Absicht stehen lassen – der Bogen darf ihn verdichten, aber nicht wegnehmen.
# Wo der Stil die Zahl der Rollentöne nach OBEN begrenzt, darf „dichter“ nicht heißen „mehr Töne“: Psy-Bounce lebt vom
# K–B–B (genres.py: bass_roll höchstens 2,3) – ein voller Roll wäre Psytrance. Dort wächst die Figur über Oktaven.
ROLL_ERSATZ = {"Psy-Bounce": "oktav"}
# Umgekehrt: Stile, deren Genre den Oktav-Hüpfer im Bass gerade ausschließt (genres.py, Darkwave: „Oktav-Hüpfer im Bass –
# das ist Synthwave“). Sie teilen sich die Bogen-Formen mit Synthwave, für das der Oktav-Sprung die Handschrift ist; darum
# wird die Stufe hier durch eine ersetzt, die dieselbe Aufgabe erfüllt (Abwechslung im zweiten Durchgang), ohne zu springen.
# (Aufgefallen in 1.93: Seit die Aufbau-Muster vier Takte lang sind, verschieben sich die Gewichte im Wurf gerade so weit,
# dass Darkwave über die Grenze von 15 % Oktav-Schritten rutschte.)
OKTAV_ERSATZ = {"Darkwave": "wende"}


def familie(stil):
    try:
        import generator
        return generator.bau_familie(stil)
    except Exception:                                # pragma: no cover
        return "tekk"


# ---------------------------------------------------------------------------------------------------------
# Werkzeug auf einer Figur: {Position: [vel, note, länge, chance, wirbel, slide, versatz]}
# ---------------------------------------------------------------------------------------------------------
def _fig(spur, L_):
    return {k: list(s) for k, s in enumerate(spur[:L_]) if s}


def _kicks(mu, L_):
    """Die Kick-Schläge, die den Takt tragen – die auf den Vierteln. Vorschläge und Wirbel-Kicks dazwischen (Tekk,
    Hi-Tech, Gipfel) sind Verzierung; dort stand der Bass auch bis 1.65 und soll dort weiter stehen dürfen."""
    return sorted(k for k in range(L_) if mu["spuren"][0][k] and k % 4 == 0)


def _meidet_kick(b, kpos):
    """Meidet diese Figur die tragenden Kick-Schläge? (Psy, Tekk, Techno – im Gegensatz zu 808, Dub und Achtel-Bass)"""
    if not b or not kpos:
        return False
    return not any(k in kpos for k in b)


def _naechste_kick(pos, kpos, L_):
    for k in kpos:
        if k > pos:
            return k
    return (kpos[0] + L_) if kpos else (pos + L_)


def _kick_frei(b, kpos, L_):
    """Kein Basston klingt noch, wenn die nächste Kick kommt – und keiner sitzt auf einem Kick-Schlag."""
    if not kpos:
        return b
    raus = {}
    for pos in sorted(b):
        if pos in kpos:
            continue
        s = list(b[pos])
        platz = _naechste_kick(pos, kpos, L_) - pos
        s[2] = max(1, min(int(s[2]), platz))
        raus[pos] = s
    return raus


def _ton(b, pos, L_):
    """Welcher Ton gehört an diese Stelle? Der des nächstgelegenen Tons davor – so bleibt die Akkordfolge heil."""
    davor = [k for k in b if k <= pos]
    if davor:
        return b[max(davor)][1]
    return b[min(b)][1] if b else 0


def _knapp(r, b, L_, kpos):
    """Knapp. Rollt die Figur, fällt jede zweite Viertel ganz weg – die Rolle bleibt eine Rolle, sie setzt nur seltener
    an (das muss so sein: wer aus einem KBBB-Bass einzelne Töne herausnimmt, hat keinen Psy-Bass mehr, sondern einen
    kaputten; genres.py verlangt „rollender Bass (KBBB)“). Sonst bleiben nur die tragenden Töne jeder Viertel."""
    if len(b) <= 2:
        return dict(b)
    if _rollt_schon(b):
        raus = {k: list(v) for k, v in b.items() if (k // 4) % 2 == 0}
        return raus or dict(b)
    je = {}
    for pos in sorted(b):
        je.setdefault(pos // 4, []).append(pos)
    raus = {}
    for _, poss in sorted(je.items()):
        raus[poss[0]] = list(b[poss[0]])
        for p_ in poss[1:]:
            if b[p_][0] >= 112:
                raus[p_] = list(b[p_])
    return raus or dict(b)


def _luecke(r, b, L_, kpos):
    """Eine Lücke in der Rolle: in jeder zweiten Viertel fällt das mittlere Sechzehntel weg – aus „K–BBB“ wird „K–B B“.
    Die Figur ist dieselbe und doch eine andere: andere Sechzehntel sind besetzt, es hüpft statt zu rollen."""
    if len(b) <= 3:
        return dict(b)
    raus = {}
    for k in sorted(b):
        if k % 4 == 2 and (k // 4) % 2 == 1 and len([x for x in b if x // 4 == k // 4]) >= 3:
            continue
        raus[k] = list(b[k])
    return raus or dict(b)


def _atem(r, b, L_, kpos):
    """Die letzte Viertel jedes Takts schweigt – der Bass holt Luft."""
    raus = {k: list(v) for k, v in b.items() if k % 16 < 12}
    return raus or dict(b)


def _kurz(r, b, L_, kpos):
    raus = {}
    for k, v in b.items():
        s = list(v)
        s[2] = 1
        raus[k] = s
    return raus


def _lang(r, b, L_, kpos):
    """So lang wie möglich – bis zum nächsten Ton, höchstens bis kurz vor die nächste Kick."""
    poss = sorted(b)
    raus = {}
    for i, k in enumerate(poss):
        s = list(b[k])
        bis = poss[i + 1] if i + 1 < len(poss) else (poss[0] + L_)
        s[2] = max(1, min(8, bis - k))
        raus[k] = s
    return raus


def _rollt_schon(b):
    """Rollt die Figur schon (zwei und mehr Töne je Viertel zwischen den Schlägen)? Dann heißt „dichter“ etwas anderes
    als bei einem Off-Beat-Bass: dort würde ein voller Roll die Handschrift des Stils zerstören (genres.py: Tekk,
    Hardtekk und Techno verbieten den rollenden Psy-Bass ausdrücklich)."""
    je = {}
    for k in b:
        if k % 4:
            je[k // 4] = je.get(k // 4, 0) + 1
    # Die Schwelle liegt bei 2,5 und nicht bei 2: ein Off-Beat-Bass mit Doppelschlag („doppel“ im Tekk: Sechzehntel 2 und 3
    # jeder Viertel) hat genau zwei Töne je Viertel und ist trotzdem kein rollender Bass. Würde er wie einer behandelt,
    # machte der volle Roll daraus einen Psy-Bass – und genau den verbietet Tekk (genres.py).
    return bool(je) and (sum(je.values()) / float(len(je))) >= 2.5


def _roll(r, b, L_, kpos):
    """Dichter. Rollt die Figur schon, bekommt jedes freie Sechzehntel zwischen den Kicks einen Ton – die volle rollende
    Figur. Ein Off-Beat-Bass bekommt dagegen nur in jeder zweiten Viertel einen Nachschlag: er bleibt ein Off-Beat-Bass."""
    if not b:
        return dict(b)
    raus = {k: list(v) for k, v in b.items()}
    frei = set(kpos or range(0, L_, 4))
    if _rollt_schon(b):
        lauter = [96, 112, 90]
        for pos in range(L_):
            if pos in raus or pos in frei or pos % 4 == 0:
                continue
            raus[pos] = [lauter[(pos % 4) - 1], _ton(b, pos, L_), 1, 100, 1, 0, 0]
        return raus
    for pos in sorted(b):
        nach = pos + 1
        if (pos // 4) % 2 != 1 or nach >= L_ or nach in raus or nach in frei or nach % 4 == 0:
            continue
        raus[nach] = [max(60, int(b[pos][0]) - 18), _ton(b, pos, L_), 1, 100, 1, 0, 0]
    return raus


def _treiber(r, b, L_, kpos):
    """Die Betonung wandert auf das letzte Sechzehntel der Viertel: es drängt in die nächste Kick."""
    raus = {}
    for k, v in b.items():
        s = list(v)
        s[0] = min(124, s[0] + 12) if k % 4 == 3 else max(64, s[0] - 8)
        raus[k] = s
    return raus


def _oktav(r, b, L_, kpos):
    """Einzelne unbetonte Töne springen eine Oktave – hinauf, oder (wenn sie schon oben sind) hinunter."""
    raus = {k: list(v) for k, v in b.items()}
    kand = [k for k in sorted(raus) if k % 4 != 2 and raus[k][0] < 112]
    if not kand:
        kand = [k for k in sorted(raus)][1:]
    for k in kand[::r.choice([2, 2, 3])][:4]:
        raus[k][1] = raus[k][1] + 12 if raus[k][1] < 12 else raus[k][1] - 12
    return raus


def _wende(r, b, L_, kpos):
    """Am Ende des zweiten Takts eine Wendung: die Oktave statt des Grundtons – und zwar nur sie. Der Bass folgt der
    Akkordfolge (p[„folgt“] = 1): der Kern schiebt ihn Takt für Takt auf den Grundton des Akkords. Steht in der Figur ein
    anderes Intervall, reibt es sich über jedem zweiten Akkord. Genau darum hält sich auch generator.bass_wende seit jeher
    an Grundton und Oktave (tests/kern_test.py prüft es)."""
    raus = {k: list(v) for k, v in b.items()}
    spaet = [k for k in sorted(raus) if k >= L_ - 4]
    if not spaet:
        return raus
    wohin = r.choice([0, 1])
    for i, k in enumerate(spaet):
        if i % 2 == wohin:
            raus[k][1] = raus[k][1] + 12 if raus[k][1] < 12 else raus[k][1] - 12
            raus[k][0] = min(124, raus[k][0] + 6)
    return raus


def _triole(r, b, L_, kpos):
    """Der Triolen-Bass (Hi-Tech): die Rollentöne stehen auf dem Triolen-Raster (Versatz ±33 % eines Sechzehntels).
    Das Raster der Maschine bleibt unberührt – nur der Versatz des Schritts sagt, wann der Ton wirklich klingt."""
    raus = {}
    for k in sorted(b):
        rest = k % 4
        if rest == 0:
            raus[k] = list(b[k])
            continue
        s = list(b[k])
        s[2] = 1
        if rest == 1:
            s[6] = 33
            raus[k] = s
        elif rest == 3:
            s[6] = -33
            raus[k] = s
        # das mittlere Sechzehntel fällt weg: aus vier Sechzehnteln werden drei Triolen
    return raus or dict(b)


_WERK = {"knapp": _knapp, "luecke": _luecke, "atem": _atem, "kurz": _kurz, "lang": _lang, "roll": _roll, "treiber": _treiber,
         "oktav": _oktav, "wende": _wende, "triole": _triole}
# Wie weit eine Stufe von der gewürfelten Figur abrückt. Verletzt der Bogen die Handschrift des Stils, werden die
# Variationen in dieser Reihenfolge zurückgenommen – die kühnsten zuerst.
WAGNIS = {"weg": 4.0, "knapp": 3.0, "triole": 2.5, "atem": 2.0, "luecke": 1.8, "roll": 1.5, "treiber": 1.0, "oktav": 1.0, "wende": 0.6,
          "kurz": 0.3, "lang": 0.3, "voll": 0.0}


def _stufe(r, b, L_, kpos, kette, frei):
    """Eine Kette von Stufen auf die Figur anwenden. frei: die Kick-Schläge freihalten (siehe _meidet_kick)."""
    if "weg" in kette:
        return {}
    raus = {k: list(v) for k, v in b.items()}
    for name in kette:
        fn = _WERK.get(name)
        if fn is not None and raus:
            raus = fn(r, raus, L_, kpos)
    if frei:
        raus = _kick_frei(raus, kpos, L_)
    for s in raus.values():                           # nie außerhalb dessen, was ein Schritt tragen kann
        s[0] = max(1, min(127, int(s[0])))
        s[1] = max(-64, min(63, int(s[1])))
        s[2] = max(1, min(16, int(s[2])))
        s[6] = max(-50, min(50, int(s[6])))
    return raus


# ---------------------------------------------------------------------------------------------------------
# Der Bogen setzen
# ---------------------------------------------------------------------------------------------------------
def form_waehlen(r, stil, schwung=1.0):
    """Die Bogen-Form dieses Wurfs. „schwung“ (Charakter): wer erzählt, nimmt die Formen mit großem Ausschlag."""
    v = VORRAT.get(familie(stil)) or VORRAT["tekk"]
    gross = ("Sog von unten", "Zwei Herzen", "Treppe", "Triolen-Sog")
    gew = [g * ((0.5 + 0.9 * schwung) if n in gross else max(0.2, 1.6 - 0.7 * schwung)) for n, g in v]
    return r.choices([n for n, _ in v], gew)[0]


# Unter diesen Gewichtungen muss die Handschrift des Stils stehen: **jede Variation für sich** und alle dreizehn zusammen.
# Jede einzeln, weil eine Lied-Kette jede von ihnen beliebig oft hintereinander spielen darf – was in einer Variation keine
# Handschrift mehr hat, hat sie in einem Lied, das vor allem diese Variation spielt, auch nicht. Fest und unabhängig von
# der Liedform (siehe _bass_pflichten).
GEWICHTE = tuple([(m,) for m in range(13)] + [tuple(range(13))])


def _bass_pflichten(stil, p):
    """Welche Bass-Pflichten des Stils sind gerade verletzt? → {(Nummer der Gewichtung, Text)} (Texte aus genres.py)

    Geprüft wird über **alle dreizehn Variationen gleich gewichtet**, nicht über die Lied-Kette dieses Wurfs. Das muss so
    sein: die Muster eines Wurfs dürfen nicht davon abhängen, welche Liedform gewürfelt wurde (tests/kern_test.py,
    „jede Liedform in jedem Stil … Muster unberührt“) – sonst klänge derselbe Bass je nach Form anders. Die Frage lautet
    ohnehin „hat dieser Bass noch die Handschrift des Stils?“ und nicht „wie oft wird er gespielt?“."""
    if _genres is None:
        return []
    raus = set()
    try:
        for i, kette in enumerate(GEWICHTE):
            f = _genres.merkmale(dict(p, kette=list(kette), kette_n=[1] * len(kette)))
            fehlt, gebrochen = _genres.pruefen(stil, f)
            raus |= {(i, t) for t in list(fehlt) + list(gebrochen) if "ass" in t}      # „Bass“ und „bass“
    except Exception:                                # pragma: no cover – eine Prüfung darf nie einen Wurf verhindern
        return set()
    return raus


def setzen(p, stil=None, saat=None):
    """Den Bass-Bogen über die Variationen legen (ändert Spur 4 der Muster 0–12). → p["bassbogen"]"""
    stil = stil or p.get("stil") or "Tekk"
    saat = p.get("saat", 0) if saat is None else saat
    if stil in OHNE_BOGEN:
        p["bassbogen"] = {"form": "–", "text": "der Riddim bringt seine eigene Entwicklung mit", "stufen": {}}
        return p["bassbogen"]
    fam = familie(stil)
    st = float(STAERKE.get(fam, 0.7))
    schwung = 1.0
    if _ch is not None:
        try:
            schwung = float(_ch.fuer(p).get("bass_bogen", 1.0))
        except Exception:                            # pragma: no cover
            schwung = 1.0
    r = _random.Random(f"{stil}/{saat}/bassbogen")
    form = form_waehlen(r, stil, schwung)
    plan = FORMEN[form]["plan"]
    vorher = [[list(s) if s else None for s in p["muster"][m]["spuren"][4]] for m in range(min(13, len(p["muster"])))]
    # Was schon vor dem Bogen nicht stimmte, zählt nicht gegen ihn: der Bogen steht früh im Würfel (vor Handschrift und
    # Feinschliff), da sind die Klang-Pflichten („der Bass ist trocken und mittig“) noch gar nicht gesetzt.
    schon = _bass_pflichten(stil, p)
    stufen = {}
    gesetzt = []
    for m in range(min(13, len(p["muster"]))):
        mu = p["muster"][m]
        L_ = int(mu.get("tlen", [0] * 8)[4] or mu["len"])
        b = _fig(mu["spuren"][4], L_)
        if not b:
            continue                                  # wo der Würfel keinen Bass vorsieht (Aufbau), kommt auch keiner hin
        kette = tuple(ROLL_ERSATZ.get(stil, x) if x == "roll" else (OKTAV_ERSATZ.get(stil, x) if x == "oktav" else x)
                      for x in plan.get(PLAETZE.get(m, "haupt"), ("voll",)))
        tabu = STUFEN_TABU.get(fam)                   # ab 1.68: die Handschrift der Familie geht vor (siehe STUFEN_TABU)
        if tabu:
            kette = tuple(dict.fromkeys(tabu.get(x, x) for x in kette)) or ("voll",)
        # Danach noch einmal: Die Familie „welle“ ersetzt „treiber“ durch „oktav“ – das ist Synthwaves Handschrift, und so
        # käme die Stufe bei Darkwave durch die Hintertür wieder herein, obwohl sie oben schon ersetzt wurde.
        if stil in OKTAV_ERSATZ:
            kette = tuple(dict.fromkeys(OKTAV_ERSATZ[stil] if x == "oktav" else x for x in kette)) or ("voll",)
        if st < 1.0 and schwung * st < 0.75 and kette[0] in ("weg", "knapp") and r.random() > 0.55 * st * schwung:
            kette = ("atem",) + kette[1:]             # schwacher Bogen: lieber atmen als wegnehmen
        kpos = _kicks(mu, L_)
        frei = _meidet_kick(b, kpos)
        neu = _stufe(_random.Random(f"{stil}/{saat}/bassbogen/{m}"), b, L_, kpos, kette, frei)
        if not neu and not frei:
            neu = b                                   # ein Bass, der auf der Kick sitzt, verschwindet nicht ganz
        if fam == "ruhig":
            # In den ruhigen Stilen soll der Bass **lang und warm** klingen (tests/melodie_test.py misst die mittlere Länge).
            # Der Bogen darf dort die Figur entwickeln, aber keinem Ton seine Länge nehmen: wo ein Ton schon vorher stand,
            # behält er mindestens seine alte Länge.
            alt_ = {k: v for k, v in b.items()}
            for k, s_ in neu.items():
                if k in alt_ and len(s_) > 2 and len(alt_[k]) > 2:
                    # ... aber nie so lang, dass er in die nächste tragende Kick klingt – das bleibt die härtere Regel.
                    bis = min(((kp - k) % L_) for kp in kpos) if kpos else L_
                    s_[2] = max(int(s_[2]), min(int(alt_[k][2]), max(1, int(bis))))
        stufen[str(m)] = "+".join(STUFEN_TEXT.get(x, x) for x in kette)
        gesetzt.append((m, kette, neu, L_))
        for k in range(L_):
            mu["spuren"][4][k] = None
        for k, s in neu.items():
            mu["spuren"][4][k] = list(s)
    # ---- Die Handschrift des Stils geht vor: ausgedünnte Stellen zurücknehmen, bis die Bass-Pflichten wieder stimmen ----
    zurueck = []
    for _ in range(len(gesetzt) + 1):
        offen = _bass_pflichten(stil, p) - schon
        if not offen:
            break
        # Zuerst die Variationen zurücknehmen, die für sich allein nicht mehr zum Stil passen (die ersten dreizehn
        # Gewichtungen sind genau die einzelnen Variationen), danach nach dem Wagnis ihrer Stufen.
        einzeln = {GEWICHTE[i][0] for i, _ in offen if len(GEWICHTE[i]) == 1}
        kand = [(m, kette) for m, kette, _, _ in gesetzt if m not in zurueck and (not einzeln or m in einzeln)]
        if not kand:
            kand = [(m, kette) for m, kette, _, _ in gesetzt if m not in zurueck]
        if not kand:
            for m in range(len(vorher)):              # nichts hilft mehr: der ganze Bogen zurück
                p["muster"][m]["spuren"][4] = [list(s) if s else None for s in vorher[m]]
            p["bassbogen"] = {"form": "–", "text": "der Stil lässt hier keinen Bogen zu", "stufen": {}}
            return p["bassbogen"]
        m = max(kand, key=lambda x: (sum(WAGNIS.get(y, 0.0) for y in x[1]), x[0]))[0]
        zurueck.append(m)
        p["muster"][m]["spuren"][4] = [list(s) if s else None for s in vorher[m]]
        stufen[str(m)] = STUFEN_TEXT["voll"]
    p["bassbogen"] = {"form": form, "text": FORMEN[form]["text"], "stufen": stufen}
    return p["bassbogen"]


def karten_text(p):
    """Was in der Wurfkarte steht: „Zwei Herzen – der zweite Durchlauf hat eine andere Figur als der erste“"""
    b = p.get("bassbogen") if isinstance(p.get("bassbogen"), dict) else None
    if not b or not b.get("form") or b.get("form") == "–":
        return "–"
    return f"{b['form']} – {b.get('text', '')}".strip(" –")


# ---------------------------------------------------------------------------------------------------------
# Die Filterfahrt des Basses: je Teil eine eigene, zur Energie des Teils passend.
# Die Regie ruft das live (regie.Regie._versatz) – genau wie bogen.verlauf für die Melodie.
# ---------------------------------------------------------------------------------------------------------
def _glatt(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def verlauf(p, stil, rolle, x, takt=0, takte=16):
    """→ {(4, "cut"): …, (4, "res"): …}: wo das Filter des Basses an dieser Stelle des Teils steht (x = 0 … 1).

    Intro    das Filter geht über den Teil auf – der Bass schält sich heraus
    Aufbau   es fährt weiter auf, die Resonanz kommt dazu: der Sog vor dem Drop
    Drop     eine langsame Welle über den Teil (bei Dark Psy und Hi-Tech das halbe Genre)
    Break    es zieht zu, bis vom Bass nur noch ein Brummen bleibt
    Groove   eine ganz langsame Welle, flacher als im Drop
    Outro    es zieht zu und bleibt zu
    """
    st = float(FAHRT.get(familie(stil), 0.6))
    if _ch is not None:
        try:
            st *= float(_ch.fuer(p).get("bass_fahrt", 1.0))
        except Exception:                            # pragma: no cover
            pass
    x = max(0.0, min(1.0, float(x)))
    welle = math.sin(2 * math.pi * (float(takt) / max(8.0, float(takte))))
    cut, res = 0.0, 0.0
    if rolle == "intro":
        cut = -0.11 * (1 - _glatt(x / 0.85))
    elif rolle == "aufbau":
        cut = -0.08 * (1 - _glatt(x))
        res = 0.05 * _glatt(x)
    elif rolle == "drop":
        cut = 0.045 * welle + 0.02 * _glatt(x)
        res = 0.025 * max(0.0, welle)
    elif rolle == "breakdown":
        cut = -0.13 * _glatt(x / 0.7)
    elif rolle == "groove":
        cut = 0.03 * welle
        res = 0.015 * max(0.0, welle)
    elif rolle == "outro":
        cut = -0.12 * _glatt(x)
    cut *= st
    res *= st
    try:                                             # nie weiter zu, als der Bass es verträgt (sonst bleibt nur Brummen)
        grund = float(p["spuren"][4]["p"].get("cut", 0.35))
        cut = max(cut, CUT_MIN - grund)
    except Exception:                                # pragma: no cover
        pass
    if abs(cut) < 0.002 and abs(res) < 0.002:
        return {}
    return {(4, "cut"): round(cut, 4), (4, "res"): round(res, 4)}
