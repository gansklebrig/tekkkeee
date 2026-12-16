# -*- coding: utf-8 -*-
"""
Tekk-Maschine – „Mitspielen: Tekk hört zu“ (ab 1.48): die Maschine dünnt die Melodie aus, sobald er spielt, und antwortet
in seinen Pausen.

Gedacht für die Bühne: die Handpan (Neotone) schickt ihre Noten über die DIN-Buchse, die TR-8S gibt den Takt. Was hier
passiert, hängt nur an den mitgehörten MIDI-Noten:

  ERKENNEN      Aus den Anschlägen (Kanal aus dem MIDI-Weg, sonst alle) entsteht eine geglättete Spielaktivität: Anschläge
                je Takt, Anschlagstärke, Dichte. Daraus „spielt“ / „Pause“ mit Hysterese, alles taktbezogen: zum Einsetzen
                braucht es zwei Anschläge in einem Dreiviertel-Takt (oder einen Akzent), zum Aufhören eine ganze Pause
                (einstellbar ½ / 1 / 2 Takte). Ein einzelner Ton zwischendurch ändert nichts.
  PLATZ MACHEN  Melodie-Stimme und zweite Stimme treten zurück – nur über die Versätze der Regie (engine.c
                tm_regie_versatz: Pegel, Filter, Dichte je Spur, im Kern über 0,3 s gleitend) und über tm_zweit. Kein
                neuer DSP, keine Note wird abgeschnitten: ein Versatz hält nur neue Töne zurück, klingende laufen aus.
                  leicht    Melodie −5 dB und dunkler, zweite Stimme aus
                  mittel    −6 dB und ausgedünnt (nur noch die wichtigen Schritte: Hook-Kopf und lange Töne)
                  ganz      Melodie und zweite Stimme pausieren (Pegel 0) – Akkord/Fläche, Drums und Bass laufen weiter
                Dazu wird der Bereich der Handpan (etwa 150–1200 Hz) freigeräumt: Akkord/Fläche etwas leiser und dunkler,
                die Effekt-Spur (Stab/Würfe) zurückgenommen. Die Übergänge laufen über 1 Takt hinein, 2 Takte hinaus.
  ANTWORTEN     In seiner Pause legt die Maschine eine Antwort als Zusatzmuster auf die Melodie-Spur (regie.zusatz_bytes →
                engine.c tm_zusatz). Das beginnt immer am nächsten Taktanfang, dauert höchstens 1–2 Takte (nie länger als
                seine Phrase) und lässt die gespeicherte Variation unangetastet:
                  Hook           der Kopf des Track-Hooks kommt zurück
                  Echo           sein zuletzt gespieltes Motiv (3–8 Töne), aufs Raster quantisiert, in die Leiter des
                                 Tracks gelegt und variiert (Umkehrung · Sequenz · ausgedünnt) – nie eine stumpfe Wiederholung
                  Frage–Antwort  er fragt, die Maschine antwortet mit dem Nachsatz des Bogens und endet auf dem Grundton
                Setzt er wieder ein, hört die Antwort sofort auf, neue Töne zu setzen (Ausklang, kein Abschneiden).
  DYNAMIK       Auf Wunsch (eng begrenzt): spielt er dicht und kräftig, gehen Becken/Percussion und das Master-Filter einen
                Hauch auf, spielt er leise und spärlich, wieder zurück. Die Liedform bleibt unberührt.
  TAKT          Kommt keine Clock und steht die Musik, schlägt die Maschine das Tempo seines Spiels vor („Handpan: ~96 BPM
                – übernehmen?“) – nur als antippbarer Vorschlag, nie von selbst. Gerechnet wie in ZynSimple
                (klangkern.c „Tempo aus der Handpan“): Phasen-Kohärenz auf Viertel, Achtel, Sechzehntel, Halbtempo-Regel,
                Einrasten erst bei zweimal demselben Ergebnis.

Auftrittssicher: Hier läuft nichts im Ton-Rückruf. Die Anschläge kommen über denselben Weg wie das Gehör (maschine.py legt
„N <note> <vel> <kanal>“ in eine begrenzte Warteschlange, die Oberfläche holt sie je Bild ab); gerechnet wird im
Oberflächen-Faden, die Antwort-Noten werden vorab gebaut und als fertige Schritte geschickt. Geht hier etwas schief, fängt
die Oberfläche es ab und die Maschine spielt normal weiter.

Reine Rechnung: kein Gerät, kein Ton, keine Oberfläche, keine Uhr – die Zeit kommt immer von außen (so lässt es sich prüfen).
"""
import collections
import math
import random as _random

import bogen as _bogen
import melodie as _mel

PLATZ = ("leicht", "mittel", "ganz")
ANTWORT = ("aus", "Hook", "Echo", "Frage–Antwort")
PAUSE_TAKTE = (0.5, 1.0, 2.0)
PAUSE_TEXT = {0.5: "½ Takt", 1.0: "1 Takt", 2.0: "2 Takte"}
STANDARD = {"hoert_zu": False, "hoert_platz": "mittel", "hoert_antwort": "Hook", "hoert_pause": 1.0, "hoert_dynamik": False}
PLATZ_TEXT = {"leicht": "leicht (Melodie leiser und dunkler, zweite Stimme aus)",
              "mittel": "mittel (Melodie ausgedünnt: nur Hook-Kopf und lange Töne)",
              "ganz": "ganz (Melodie und zweite Stimme pausieren, Fläche bleibt)"}
ANTWORT_TEXT = {"aus": "aus", "Hook": "Hook (der Hook des Tracks kommt zurück)",
                "Echo": "Echo (sein Motiv, quantisiert, in der Leiter, variiert)",
                "Frage–Antwort": "Frage–Antwort (der Nachsatz des Bogens, endet auf dem Grundton)"}

# ---- Erkennen ----
EIN_FENSTER = 0.75              # in Takten: so weit zurück zählen die Anschläge fürs Einsetzen
EIN_ANSCHLAEGE = 2              # so viele Anschläge im Fenster heißen „er spielt“
EIN_STARK = 118                 # ein einzelner, kräftig angeschlagener Ton genügt auch (ein Akzent)
GLATT_S = 0.8                   # Zeitkonstante der geglätteten Spielaktivität (Sekunden)
DICHT = 8.0                     # so viele Anschläge je Takt gelten als „dicht“ (Aktivität 1,0)
MERKEN = 48                     # so viele Anschläge bleiben im Gedächtnis

# ---- Platz machen: die Versätze je Stärke ----
MELODIE, AKKORD, EFFEKT = 5, 6, 7
SUMME = -1
PLATZ_WERTE = {
    # (Pegel-Faktor Melodie, Filter-Versatz Melodie, Dichte Melodie, zweite Stimme an?)
    "leicht": (0.562, -0.10, 1.0, False),         # −5,0 dB
    "mittel": (0.501, -0.16, 0.30, False),        # −6,0 dB und ausgedünnt (lange Töne bleiben, Läufe fallen weg)
    "ganz": (0.0, -0.20, 0.0, False),             # Melodie pausiert
}
AKKORD_PEGEL = 0.85             # −1,4 dB: der Bereich der Handpan wird frei
AKKORD_FILTER = -0.05
EFFEKT_PEGEL = 0.75             # −2,5 dB: Stab/Effekt-Würfe treten zurück
EFFEKT_DICHTE = 0.6
REIN_TAKTE = 1.0                # so lange gleitet der Platz hinein …
RAUS_TAKTE = 2.0                # … und so lange wieder heraus
ABBRUCH_TAKTE = 0.5             # setzt er mitten in der Antwort wieder ein: schneller herein
ANTWORT_TAKTE = 0.75            # steht eine Antwort an: so schnell gleitet der Platz heraus (vor dem nächsten Taktanfang)

# ---- Dynamik folgen (sehr enge Grenzen) ----
DYN_CUT = 0.05                  # Master-Filter
DYN_VOL = 0.06                  # Becken und Percussion (≈ ±0,5 dB)
DYN_DICHTE = 0.2                # nur nach unten (Dichte kann nicht über 1)

# ---- Antwort ----
ANTWORT_VEL = 104               # nie ein Akzent (ab 110 öffnet der Kern das Filter) – bleibt im Synth-Raum
ECHO_TOENE = (3, 8)             # so viele seiner letzten Töne greift das Echo auf
ECHO_VARIANTEN = ("Umkehrung", "Sequenz", "ausgedünnt")

# ---- Tempo aus der Handpan (Vorbild: ZynSimple klangkern.c) ----
T_MIN, T_MAX = 70.0, 170.0
T_GEW = (0.45, 0.35, 0.2)       # Gewicht von Viertel, Achtel, Sechzehntel
T_SCHWELLE = 0.36
T_HALB_SPIELRAUM = 0.14
T_WIRBEL_S = 0.11
T_FENSTER_S = 12.0
T_MIN_ANSCHLAEGE = 8


def wert(e, key):
    """Eine Einstellung mit Rückfall auf den Standard (auch wenn Unsinn in der Datei steht)."""
    v = e.get(key, STANDARD[key])
    if key == "hoert_platz":
        return v if v in PLATZ else STANDARD[key]
    if key == "hoert_antwort":
        return v if v in ANTWORT else STANDARD[key]
    if key == "hoert_pause":
        try:
            v = float(v)
        except (TypeError, ValueError):
            return STANDARD[key]
        return min(PAUSE_TAKTE, key=lambda x: abs(x - v))
    return bool(v)


def takt_sekunden(bpm):
    """Länge eines Takts (4/4) in Sekunden"""
    try:
        bpm = float(bpm)
    except (TypeError, ValueError):
        bpm = 170.0
    return 240.0 / max(40.0, min(300.0, bpm if bpm == bpm and bpm > 0 else 170.0))


# ---------------------------------------------------------------------------------------------------------
# Die Antwort-Noten
# ---------------------------------------------------------------------------------------------------------
def _schritt(vel, note, laenge):
    """ein Schritt für ein Zusatzmuster (regie.zusatz_bytes): [Kennung, vel, note, länge, chance, wirbel, versatz]"""
    return [1, int(max(1, min(ANTWORT_VEL, vel))), int(max(-64, min(63, note))), int(max(1, min(16, laenge))), 100, 1, 0]


def _melodie_noten(p, m):
    """Die Melodie, die Variation m gerade spielt (Bogen oder kurze Phrase) → ([(pos, vel, note, länge)], Länge)"""
    try:
        noten, n = _bogen.noten_von(p, m)
    except Exception:
        return [], 0
    skala = p.get("skala") or "Moll"
    raus = [(int(x["p"]), int(x["v"]), int(_bogen.ton(x, skala)), max(1, int(x["d"]))) for x in noten]
    return sorted(raus), int(n)


def _lage(p, m, toene):
    """Oktav-Versatz, damit die Antwort in der Lage der Melodie liegt"""
    L, _ = _melodie_noten(p, m)
    if not L or not toene:
        return 0
    mitte_m = sorted(x[2] for x in L)[len(L) // 2]
    mitte_a = sorted(toene)[len(toene) // 2]
    return 12 * int(round((mitte_m - mitte_a) / 12.0))


def _in_leiter(halbton, skala):
    """den Halbton auf den nächsten Ton der Leiter legen (nie chromatisch)"""
    st, _ = _bogen.stufe(int(halbton), skala)
    return _bogen.ton({"s": st, "c": 0}, skala), st


def _hook(p, m, schritte, skala):
    """Der Kopf des Hooks: die ersten Schritte der Melodie dieser Variation (ohne Melodie: die von Variation 2)."""
    for mm in (m, 2, 3, 6, 8, 1, 0):
        L, n = _melodie_noten(p, mm)
        if L:
            break
    else:
        return {}
    raus = {}
    for pos, vel, note, d in L:
        if pos >= schritte:
            break
        raus[pos] = _schritt(vel, note, min(d, schritte - pos))
    return raus


def _nachsatz(p, m, schritte, skala):
    """Der Nachsatz: die letzten Schritte des Bogens (sonst der Melodie), ausgedünnt, der letzte Ton auf dem Grundton."""
    for mm in (m, 2, 3, 6, 8, 1, 0):
        L, n = _melodie_noten(p, mm)
        if L and n:
            break
    else:
        return {}
    ab = max(0, n - schritte)
    teil = [(pos - ab, vel, note, d) for pos, vel, note, d in L if pos >= ab]
    if len(teil) < 2:                                          # zu wenig am Ende: die ganze Linie ausdünnen
        teil = [(i * (schritte // max(1, min(4, len(L)))), vel, note, d) for i, (pos, vel, note, d) in enumerate(L[:4])]
    # ausdünnen: höchstens vier Töne, der erste je Viertel
    gewaehlt, letzt = [], -9
    for pos, vel, note, d in teil:
        if pos - letzt >= 3 and len(gewaehlt) < 4:
            gewaehlt.append((pos, vel, note, d))
            letzt = pos
    if not gewaehlt:
        return {}
    raus = {}
    for i, (pos, vel, note, d) in enumerate(gewaehlt):
        bis = gewaehlt[i + 1][0] if i + 1 < len(gewaehlt) else schritte
        if i == len(gewaehlt) - 1:                             # der Schluss: auf den Grundton (die nächste Oktave darunter/darüber)
            note = min((12 * o for o in range(-4, 5)), key=lambda k: abs(k - note))
        raus[pos] = _schritt(vel - 6, note, max(1, min(12, bis - pos)))
    return raus


def _echo(gehoert, p, m, schritte, takt_s, skala, nr=0):
    """Sein zuletzt gespieltes Motiv aufgreifen: die letzten 3–8 Töne, aufs Sechzehntel-Raster quantisiert, in die Leiter
    gelegt, in die Lage der Melodie gebracht und variiert. → (Schritte, Art der Variation) – nie eine stumpfe Wiederholung."""
    toene = list(gehoert)[-ECHO_TOENE[1]:]
    if len(toene) < ECHO_TOENE[0]:
        return {}, ""
    t0 = toene[0][2]
    einheit = max(1e-6, takt_s / 16.0)
    grund = int(p.get("grundton", 0))
    roh = []
    for note, vel, zeit in toene:
        pos = int(round((zeit - t0) / einheit))
        h, _st = _in_leiter(int(note) - grund, skala)
        roh.append((pos, int(vel), h))
    # mehrere Töne auf demselben Schritt: nur den ersten; dann auf das Fenster stauchen
    einmal = {}
    for pos, vel, h in roh:
        einmal.setdefault(pos, (vel, h))
    folge = [(pos, v, h) for pos, (v, h) in sorted(einmal.items())]
    if len(folge) < ECHO_TOENE[0]:
        return {}, ""
    spanne = folge[-1][0] - folge[0][0]
    if spanne >= schritte:                                     # seine Phrase war länger als das Fenster: zusammenziehen
        f = (schritte - 2) / float(max(1, spanne))
        folge = [(int(round(pos * f)), v, h) for pos, v, h in folge]
        einmal = {}
        for pos, v, h in folge:
            einmal.setdefault(pos, (v, h))
        folge = [(pos, v, h) for pos, (v, h) in sorted(einmal.items())]
    folge = [(pos - folge[0][0], v, h) for pos, v, h in folge]
    # variieren – nie nur wiederholen; danach in die Lage der Melodie bringen
    for i in range(len(ECHO_VARIANTEN)):
        art = ECHO_VARIANTEN[(nr + i) % len(ECHO_VARIANTEN)]
        neu = _variieren(folge, art, skala, schritte)
        if neu and _anders(neu, folge):
            return _echo_schritte(_einpassen(neu, p, m, skala), schritte), art
    neu = _variieren(folge, "Sequenz", skala, schritte) or folge
    return _echo_schritte(_einpassen(neu, p, m, skala), schritte), "Sequenz"


def _einpassen(folge, p, m, skala):
    """Die Töne in die Lage der Melodie legen (ganze Oktaven) und keinen weiter als eine Oktave aus der Mitte lassen –
    sonst schießt eine Umkehrung oder Sequenz in den Keller oder in die Höhe."""
    if not folge:
        return folge
    okt = _lage(p, m, [h for _, _, h in folge])
    folge = [(pos, v, h + okt) for pos, v, h in folge]
    mitte = sorted(h for _, _, h in folge)[len(folge) // 2]
    raus = []
    for pos, v, h in folge:
        while h - mitte > 12:
            h -= 12
        while mitte - h > 12:
            h += 12
        raus.append((pos, v, _in_leiter(h, skala)[0]))
    return raus


def _variieren(folge, art, skala, schritte):
    """Umkehrung (Intervalle gespiegelt) · Sequenz (eine Akkord-Sprosse höher) · ausgedünnt (jeder zweite Ton, länger)"""
    if not folge:
        return []
    if art == "Umkehrung":
        h0 = sorted(h for _, _, h in folge)[len(folge) // 2]        # um die Mitte des Motivs spiegeln (die Lage bleibt)
        neu = [(pos, v, 2 * h0 - h) for pos, v, h in folge]
    elif art == "Sequenz":
        neu = []
        for pos, v, h in folge:
            st, _ = _bogen.stufe(h, skala)
            neu.append((pos, v, _bogen.ton({"s": _mel.leiter_akkord(_mel.sprosse(st) + 1), "c": 0}, skala)))
    else:                                                      # ausgedünnt
        neu = [(pos, v, h) for i, (pos, v, h) in enumerate(folge) if i % 2 == 0 or i == len(folge) - 1]
        if len(neu) < 2:
            neu = list(folge)
    # alles in der Leiter halten und im Fenster
    raus = []
    for pos, v, h in neu:
        if 0 <= pos < schritte:
            raus.append((pos, v, _in_leiter(h, skala)[0]))
    return raus


def _anders(a, b):
    """Mindest-Variation: andere Tonfolge oder anderer Rhythmus"""
    return [(p_, h) for p_, _, h in a] != [(p_, h) for p_, _, h in b]


def _echo_schritte(folge, schritte):
    raus = {}
    for i, (pos, v, h) in enumerate(folge):
        bis = folge[i + 1][0] if i + 1 < len(folge) else schritte
        raus[int(pos)] = _schritt(min(ANTWORT_VEL, max(50, v - 8)), h, max(1, min(12, bis - pos)))
    return raus


def antwort_bauen(art, p, m, gehoert, takte, takt_s, nr=0):
    """→ ({Schritt: Schritt-Liste} für die Melodie-Spur, Länge in Schritten, Beschreibung) oder ({}, 0, "")"""
    skala = p.get("skala") or "Moll"
    schritte = int(max(16, min(32, 16 * max(1, min(2, int(takte))))))
    name = art
    try:
        if art == "Hook":
            s = _hook(p, m, schritte, skala)
        elif art == "Echo":
            s, variante = _echo(gehoert, p, m, schritte, takt_s, skala, nr)
            name = f"Echo ({variante})" if s else art
        elif art == "Frage–Antwort":
            s = _nachsatz(p, m, schritte, skala)
        else:
            return {}, 0, ""
    except Exception:                                          # bei einem Fehler lieber keine Antwort – die Maschine spielt normal weiter
        return {}, 0, ""
    if not s:
        return {}, 0, ""
    return s, schritte, name


# ---------------------------------------------------------------------------------------------------------
# Tempo aus dem Spiel (nur als Vorschlag, wenn keine Clock kommt und die Musik steht)
# ---------------------------------------------------------------------------------------------------------
def _bewerten(an, bpm, ref):
    """Phasen-Kohärenz der Anschläge auf Viertel, Achtel, Sechzehntel (0 … 1, minus Abstand zur Mitte der Suche)"""
    P = 60.0 / bpm
    punkte = 0.0
    for g, teil in enumerate((1.0, 2.0, 4.0)):
        per = P / teil
        re = im = sw = 0.0
        for zeit, w in an:
            ph = 2.0 * math.pi * ((zeit / per) % 1.0)
            re += w * math.cos(ph)
            im += w * math.sin(ph)
            sw += w
        punkte += T_GEW[g] * (math.sqrt(re * re + im * im) / sw if sw > 0 else 0.0)
    return punkte - 0.12 * abs(math.log(bpm / ref, 2))


def tempo_schaetzen(anschlaege, ref=110.0):
    """anschlaege: [(Zeit, Stärke 0…1)] der letzten Sekunden → (BPM, Sicherheit) oder (0, 0).
    Wie in ZynSimple (klangkern.c): grobe Suche 70–170 BPM, fein nachsuchen, Halbtempo-Regel, Sicherheit abzüglich dessen,
    was auch Zufall bei so wenigen Anschlägen erreicht."""
    an = list(anschlaege)
    if len(an) < T_MIN_ANSCHLAEGE or an[-1][0] - an[0][0] < 3.0:
        return 0.0, 0.0
    best, bb = -9.0, 0.0
    b = T_MIN
    while b <= T_MAX + 1e-9:                                   # grob (2 BPM), dann fein (0,25 BPM)
        sc = _bewerten(an, b, ref)
        if sc > best:
            best, bb = sc, b
        b += 2.0
    b = max(T_MIN, bb - 2.0)
    while b <= min(T_MAX, bb + 2.0) + 1e-9:
        sc = _bewerten(an, b, ref)
        if sc > best:
            best, bb = sc, b
        b += 0.25
    if bb >= 140.0:                                            # halbes Tempo, wenn es fast genauso gut passt (ruhiger Puls)
        h = bb * 0.5
        if _bewerten(an, h, ref) >= best - T_HALB_SPIELRAUM:
            bb = h
    sw = sum(w for _, w in an)
    sw2 = sum(w * w for _, w in an)
    neff = (sw * sw / sw2) if sw2 > 0 else 0.0
    roh = _bewerten(an, bb, ref) + 0.12 * abs(math.log(bb / ref, 2))
    sicher = roh - 0.6 / math.sqrt(max(1.0, neff))
    if neff < 12.0 or sicher < T_SCHWELLE:                      # freies Spiel ohne Puls: kein Vorschlag
        return 0.0, round(sicher, 3)
    return round(bb, 1), round(sicher, 3)


# ---------------------------------------------------------------------------------------------------------
# Der Zuhörer
# ---------------------------------------------------------------------------------------------------------
class Zuhoerer:
    """Hört die Anschläge, entscheidet „spielt“/„Pause“ und sagt, wie weit Platz gemacht wird. Alle Zeiten von außen."""

    def __init__(self, pause_takte=1.0):
        self.pause_takte = float(pause_takte)
        self.anschlaege = collections.deque(maxlen=MERKEN)     # (Note, Stärke, Zeit)
        self.gesehen = 0                                       # wie viele Noten überhaupt kamen (Hinweis im Menü)
        self.letzt = None                                      # Zeit des letzten Anschlags
        self.spielt = False                                    # er spielt gerade
        self.seit = 0.0                                        # seit wann dieser Zustand gilt
        self.aktivitaet = 0.0                                  # geglättet 0 … 1 (Anschläge je Takt)
        self.staerke = 0.0                                     # geglättet 0 … 1 (Anschlagstärke)
        self.phrase = 0.0                                      # wie lange seine letzte Phrase dauerte (Takte)
        self.wechsel = None                                    # "ein" / "aus" beim letzten takt(), sonst None
        self._zeit = 0.0
        self._phrase_ab = None

    def vergessen(self):
        self.anschlaege.clear()
        self.letzt = None
        self.spielt = False
        self.aktivitaet = self.staerke = self.phrase = 0.0
        self.wechsel = None
        self._phrase_ab = None

    # -- ein Anschlag --
    def note(self, note, vel, zeit):
        self.gesehen += 1
        self.anschlaege.append((int(note), max(1, min(127, int(vel or 100))), float(zeit)))
        self.letzt = float(zeit)

    def seit_letzt(self, jetzt):
        return 1e9 if self.letzt is None else max(0.0, float(jetzt) - self.letzt)

    # -- je Bild --
    def takt(self, jetzt, takt_s):
        """→ "spielt" / "pause" / "still" (noch nie etwas gehört bzw. lange nichts)"""
        jetzt = float(jetzt)
        dt = max(0.0, min(1.0, jetzt - self._zeit))
        self._zeit = jetzt
        takt_s = max(0.25, float(takt_s))
        # geglättete Spielaktivität: Anschläge je Takt und Anschlagstärke
        fenster = 2.0 * takt_s
        letzte = [a for a in self.anschlaege if jetzt - a[2] <= fenster]
        dichte = min(1.0, (len(letzte) / max(1e-6, fenster / takt_s)) / DICHT)
        kraft = (sum(a[1] for a in letzte) / len(letzte) / 127.0) if letzte else 0.0
        a = 1.0 - math.exp(-dt / GLATT_S) if dt > 0 else 0.0
        self.aktivitaet += (dichte - self.aktivitaet) * a
        self.staerke += (kraft - self.staerke) * a
        # Hysterese, taktbezogen
        war = self.spielt
        if not self.spielt:
            grenze = jetzt - EIN_FENSTER * takt_s
            neu = [x for x in self.anschlaege if x[2] >= grenze]
            if len(neu) >= EIN_ANSCHLAEGE or any(x[1] >= EIN_STARK for x in neu):
                self.spielt = True
                self.seit = jetzt
                self._phrase_ab = min(x[2] for x in neu)
        elif self.seit_letzt(jetzt) >= self.pause_takte * takt_s:
            self.spielt = False
            self.seit = jetzt
            if self._phrase_ab is not None and self.letzt is not None:
                self.phrase = max(0.0, (self.letzt - self._phrase_ab) / takt_s)
            self._phrase_ab = None
        self.wechsel = None if war == self.spielt else ("ein" if self.spielt else "aus")
        if self.spielt:
            return "spielt"
        return "pause" if self.seit_letzt(jetzt) < 30.0 else "still"

    # -- Tempo-Vorschlag --
    def tempo(self, ref=110.0):
        """(BPM, Sicherheit) aus den Anschlägen der letzten 12 s – oder (0, 0)"""
        if not self.anschlaege:
            return 0.0, 0.0
        ende = self.anschlaege[-1][2]
        an, letzt_t = [], None
        for _n, vel, zeit in self.anschlaege:
            if ende - zeit > T_FENSTER_S:
                continue
            w = (max(0.05, min(1.0, vel / 127.0))) ** 1.5
            if letzt_t is not None and zeit - letzt_t < T_WIRBEL_S:
                w *= 0.3                                       # schneller Wirbel: zählt kaum fürs Tempo
            an.append((zeit, w))
            letzt_t = zeit
        return tempo_schaetzen(an, ref)


class Mitspiel:
    """Fasst alles zusammen: Zuhörer, Platz-machen-Verlauf und die Antwort. Die Oberfläche ruft note() und takt() auf und
    führt aus, was takt() zurückgibt – sie selbst kennt weder Kern noch Bild."""

    def __init__(self, saat=0):
        self.ohr = Zuhoerer()
        self.r = _random.Random(saat)
        self.f = 0.0                       # wie weit Platz gemacht ist (0 … 1)
        self.ziel = 0.0
        self.rampe = REIN_TAKTE
        self.antwort = None                # {"bis": Takt-Nummer, "name": …, "takte": …}
        self.antwort_nr = 0
        self.warte_antwort = False         # eine Antwort ist fällig, sobald ein Taktanfang kommt
        self.zustand = "still"
        self.zweit_an = True
        self._zeit = 0.0
        self.verlauf = []                  # (Sekunde, Text) – für die Messung und die Probe-Mitschrift

    # -- Einstellungen übernehmen --
    def stellen(self, e):
        self.ohr.pause_takte = wert(e, "hoert_pause")

    def aus(self):
        """„hört zu“ wurde ausgeschaltet oder die Musik steht: alles zurück auf neutral."""
        self.ohr.vergessen()
        self.f = self.ziel = 0.0
        self.antwort = None
        self.warte_antwort = False
        self.zustand = "still"
        self.zweit_an = True

    def note(self, note, vel, zeit):
        self.ohr.note(note, vel, zeit)

    # -- je Bild --
    def takt(self, jetzt, e, p, m, bpm, takt_nr, schritt, spielt_musik):
        """→ {"versatz": {(Spur, Art): Wert}, "antwort": (Schritte, Länge, Name) oder None, "antwort_aus": bool,
             "zweit_an": bool, "zustand": "spielt"/"pause"/"antwortet"/"still", "text": Zeile für die Leiste}"""
        jetzt = float(jetzt)
        dt = max(0.0, min(1.0, jetzt - self._zeit))
        self._zeit = jetzt
        takt_s = takt_sekunden(bpm)
        zu = self.ohr.takt(jetzt, takt_s)
        plan = {"versatz": {}, "antwort": None, "antwort_aus": False, "zweit_an": True, "zustand": zu, "text": ""}
        platz = wert(e, "hoert_platz")
        art = wert(e, "hoert_antwort")
        # ---- Antwort planen und beenden ----
        if self.ohr.wechsel == "aus" and art != "aus" and spielt_musik:
            self.warte_antwort = True
        if self.ohr.wechsel == "ein":
            self.warte_antwort = False
            if self.antwort is not None:                       # er setzt wieder ein: keine neuen Antwort-Töne mehr
                self.antwort = None
                plan["antwort_aus"] = True
                self.rampe = ABBRUCH_TAKTE
                self.verlauf.append((round(jetzt, 1), "Antwort weich abgebrochen (er spielt wieder)"))
        if self.antwort is not None and takt_nr >= self.antwort["bis"]:
            self.antwort = None
            plan["antwort_aus"] = True
        if self.warte_antwort and self.antwort is None and spielt_musik and not self.ohr.spielt:
            takte = 2 if self.ohr.phrase >= 2.0 else 1
            s, n, name = antwort_bauen(art, p, m, self.ohr.anschlaege, takte, takt_s, self.antwort_nr)
            if s:
                self.antwort_nr += 1
                self.warte_antwort = False
                self.antwort = {"bis": takt_nr + 1 + max(1, n // 16), "name": name, "takte": max(1, n // 16)}
                plan["antwort"] = (s, n, name)
                self.verlauf.append((round(jetzt, 1), f"Antwort: {name} ({max(1, n // 16)} Takt(e))"))
            else:
                self.warte_antwort = False
        # ---- Platz machen: Ziel und Verlauf ----
        neu_ziel = 1.0 if (self.ohr.spielt and spielt_musik) else 0.0
        if neu_ziel > self.ziel:
            self.rampe = min(self.rampe, REIN_TAKTE) if plan["antwort_aus"] else REIN_TAKTE
        elif neu_ziel < self.ziel:
            # steht eine Antwort an, gleitet der Platz schneller heraus – die Melodie ist frei, bevor die Antwort einsetzt
            self.rampe = ANTWORT_TAKTE if (self.antwort is not None or self.warte_antwort) else RAUS_TAKTE
        self.ziel = neu_ziel
        schritt_f = dt / max(1e-6, self.rampe * takt_s)
        self.f += max(-schritt_f, min(schritt_f, self.ziel - self.f))
        self.f = max(0.0, min(1.0, self.f))
        plan["versatz"] = self.versatz(platz, bool(wert(e, "hoert_dynamik")))
        plan["zweit_an"] = not (self.ohr.spielt or self.antwort is not None or self.f > 0.02)
        self.zweit_an = plan["zweit_an"]
        # ---- Anzeige ----
        if self.antwort is not None:
            plan["zustand"] = "antwortet"
            plan["text"] = "hört zu · antwortet"
        elif self.ohr.spielt:
            plan["text"] = "hört zu · du spielst"
        elif self.ohr.gesehen:
            plan["text"] = "hört zu · Pause"
        else:
            plan["text"] = "hört zu · keine Handpan-Noten"
        self.zustand = plan["zustand"]
        return plan

    def versatz(self, platz, dynamik=False):
        """Die Versätze für die Regie (leer, solange kein Platz gemacht wird)"""
        w = {}
        f = self.f
        if f > 0.001:
            vol, cut, dichte, _zw = PLATZ_WERTE.get(platz, PLATZ_WERTE["mittel"])
            w[(MELODIE, "vol")] = round(1.0 + (vol - 1.0) * f, 4)
            w[(MELODIE, "cut")] = round(cut * f, 4)
            if dichte < 0.999:
                w[(MELODIE, "dichte")] = round(1.0 + (dichte - 1.0) * f, 4)
            w[(AKKORD, "vol")] = round(1.0 + (AKKORD_PEGEL - 1.0) * f, 4)
            w[(AKKORD, "cut")] = round(AKKORD_FILTER * f, 4)
            w[(EFFEKT, "vol")] = round(1.0 + (EFFEKT_PEGEL - 1.0) * f, 4)
            w[(EFFEKT, "dichte")] = round(1.0 + (EFFEKT_DICHTE - 1.0) * f, 4)
        if dynamik:
            d = self.dyn()
            if abs(d) > 0.02:
                w[(SUMME, "cut")] = round(w.get((SUMME, "cut"), 0.0) + DYN_CUT * d, 4)
                for t in (2, 3):
                    w[(t, "vol")] = round(w.get((t, "vol"), 1.0) * (1.0 + DYN_VOL * d), 4)
                    if d < 0:
                        w[(t, "dichte")] = round(1.0 + DYN_DICHTE * d, 4)
        return w

    def dyn(self):
        """−1 … 1: wie dicht und kräftig er gerade spielt (0 = wie gewohnt)"""
        if not self.ohr.gesehen:
            return 0.0
        x = 0.6 * self.ohr.aktivitaet + 0.4 * max(0.0, min(1.0, (self.ohr.staerke - 0.35) / 0.4))
        return max(-1.0, min(1.0, (x - 0.45) / 0.45))

    def text_menue(self, e):
        """Die Wertspalte der Menüzeile „Tekk hört zu“"""
        if not wert(e, "hoert_zu"):
            return "aus"
        if not self.ohr.gesehen:
            return "an · keine Handpan-Noten gesehen"
        return {"spielt": "an · du spielst", "antwortet": "an · antwortet", "pause": "an · Pause"}.get(self.zustand, "an · hört zu")
