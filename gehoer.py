# -*- coding: utf-8 -*-
"""Gehör für die Handpan: aus den gespielten MIDI-Noten Grundton und Leiter lesen.

Eine Handpan hat eine feste Skala mit dem tiefen „Ding“ als Grundton. Das Gehör sammelt die Noten in einem gleitenden
Fenster und sucht unter den Leitern der Tekk-Maschine die, in die der Tonvorrat am besten passt:
  • Grundton: der tiefste Ton, der mehr als einmal kam (der Ding), und wie oft ein Ton gespielt wird
  • Leiter: alle gespielten Töne sollen hineinpassen, möglichst wenige Töne der Leiter sollen fehlen
  • Sicherheit 0 … 1: wie gut es passt, wie viele verschiedene Töne da sind, wie klar der Grundton vorn liegt
Entschieden wird erst ab genug verschiedenen Tönen – und eine neue Tonart muss sich eine Weile halten, bevor sie gilt
(Hysterese): eine einzelne Note lässt nichts springen.

Rein rechnend: keine Pfade, kein Ton, keine Oberfläche – die Uhrzeit kommt von außen (so lässt es sich prüfen)."""
import collections

NOTEN = ["C", "Cis", "D", "Es", "E", "F", "Fis", "G", "As", "A", "B", "H"]
# die Leitern der Tekk-Maschine (wie modell.SKALEN, ohne „Chromatisch“) – die Reihenfolge entscheidet bei Gleichstand
LEITERN = collections.OrderedDict([
    ("Moll", (0, 2, 3, 5, 7, 8, 10)), ("Phrygisch", (0, 1, 3, 5, 7, 8, 10)), ("Dorisch", (0, 2, 3, 5, 7, 9, 10)),
    ("Harmonisch", (0, 2, 3, 5, 7, 8, 11)), ("Hijaz", (0, 1, 4, 5, 7, 8, 10)), ("Pentatonik", (0, 3, 5, 7, 10)),
    ("Dur", (0, 2, 4, 5, 7, 9, 11))])
# wie Handpan-Bauer die Skalen nennen (Tonvorrat über dem Ding) – nur für die Anzeige („D Kurd“)
HANDPAN_NAMEN = [
    ("Kurd", (0, 2, 3, 5, 7, 8, 10)), ("Celtic Minor", (0, 2, 3, 5, 7, 10)), ("Integral", (0, 2, 3, 7, 8, 10)),
    ("Pygmy", (0, 2, 3, 7, 10)), ("Hijaz", (0, 1, 4, 5, 7, 8, 10)), ("Hijaz", (0, 1, 4, 5, 7, 10)),
    ("Harmonisch-Moll", (0, 2, 3, 5, 7, 8, 11)), ("Harmonisch-Moll", (0, 2, 3, 7, 8, 11)), ("Dorisch", (0, 2, 3, 5, 7, 9, 10)),
    ("Phrygisch", (0, 1, 3, 5, 7, 8, 10)), ("Moll-Pentatonik", (0, 3, 5, 7, 10)), ("Dur", (0, 2, 4, 5, 7, 9, 11))]

MIN_TOENE = 5            # so viele verschiedene Töne (ohne Oktave) braucht eine Entscheidung
MIN_ANSCHLAEGE = 10      # und so viele Anschläge
SICHER_AB = 0.55         # ab dieser Sicherheit gilt ein Ergebnis
FENSTER_S = 90.0         # gleitendes Fenster
HALTE_S = 6.0            # so lange muss eine neue Tonart vorn liegen …
HALTE_NOTEN = 6          # … und so viele Noten lang
FREMD_AB = 4             # so viele Töne außerhalb der geltenden Leiter (unter den letzten 24) stellen sie in Frage
GILT_S = 600.0           # ohne neue Noten gilt die Entscheidung noch so lange (Pause zwischen zwei Stücken)


def auswerten(noten):
    """noten: MIDI-Noten (Folge) → None (zu wenig) oder
    {"grund": 0–11, "skala": Name, "sicher": 0…1, "toene": wie viele verschiedene, "anschlaege": n, "vorrat": Töne über dem Grundton}"""
    noten = [int(n) for n in noten if 0 <= int(n) <= 127]
    if len(noten) < MIN_ANSCHLAEGE:
        return None
    je_note = collections.Counter(noten)
    klassen = collections.Counter(n % 12 for n in noten)
    if len(noten) >= 24:                                      # bei vielen Tönen ist ein einzelner ein Ausrutscher
        klassen = collections.Counter({k: c for k, c in klassen.items() if c >= 2})
    if len(klassen) < MIN_TOENE:
        return None
    summe = float(sum(klassen.values()))
    meist = float(max(klassen.values()))
    wieder = [n for n, c in je_note.items() if c >= 2 and n % 12 in klassen]
    ding = min(wieder) % 12 if wieder else None               # der tiefste Ton, der wiederkam
    wahl = []
    for g in klassen:
        grund_wert = 0.5 * (klassen[g] / meist) + (0.5 if g == ding else 0.0)
        rel = {(k - g) % 12: c / summe for k, c in klassen.items()}
        for rang, (name, stufen) in enumerate(LEITERN.items()):
            fremd = sum(a for t, a in rel.items() if t not in stufen)          # Anteil der Anschläge außerhalb der Leiter
            fehlt = len([s for s in stufen if s not in rel])                    # Töne der Leiter, die nie kamen
            wahl.append((grund_wert - 3.0 * fremd - 0.04 * fehlt - 0.001 * rang, g, name, fremd, grund_wert))
    wahl.sort(key=lambda w: -w[0])
    wert, g, name, fremd, grund_wert = wahl[0]
    zweiter = max([w[4] for w in wahl if w[1] != g] or [0.0])                   # der beste andere Grundton
    vorsprung = max(0.0, grund_wert - zweiter)
    sicher = max(0.0, 1.0 - 3.0 * fremd) * min(1.0, len(klassen) / 6.0) * (0.7 + 0.3 * min(1.0, vorsprung / 0.3))
    return {"grund": g, "skala": name, "sicher": round(sicher, 3), "toene": len(klassen), "anschlaege": len(noten),
            "vorrat": tuple(sorted((k - g) % 12 for k in klassen))}


def handpan_name(e):
    """Wie die Handpan-Skala heißt („Kurd“, „Celtic Minor“ …) – oder der Name der Leiter, wenn sie keinen eigenen hat."""
    vorrat = tuple(e.get("vorrat") or ())
    for name, stufen in HANDPAN_NAMEN:
        if vorrat == stufen:
            return name
    return e["skala"]


def text(e):
    """„D Kurd“ – und die Leiter der Maschine dahinter, wenn sie anders heißt: „D Kurd (Moll)“"""
    n = handpan_name(e)
    return f"{NOTEN[e['grund'] % 12]} {n}" + (f" ({e['skala']})" if n not in (e["skala"], "Harmonisch-Moll", "Moll-Pentatonik") else "")


def leiter_fuer_genre(skala, erlaubt):
    """Die Leiter der Handpan, wenn der Stil sie erlaubt – sonst die nächstliegende erlaubte (die meisten gemeinsamen Töne,
    die wenigsten fremden; bei Gleichstand die erste der Liste). → (Leiter, angepasst?)"""
    erlaubt = [s for s in erlaubt if s in LEITERN]
    if skala in erlaubt or not erlaubt or skala not in LEITERN:
        return skala, False
    soll = set(LEITERN[skala])
    return min(erlaubt, key=lambda s: len(soll ^ set(LEITERN[s]))), True


class Ohr:
    """Sammelt Noten über ein gleitendes Fenster und entscheidet mit Hysterese. Alle Zeiten kommen von außen (Sekunden)."""

    def __init__(self, fenster=FENSTER_S, halte_s=HALTE_S, halte_noten=HALTE_NOTEN, gilt_s=GILT_S):
        self.fenster, self.halte_s, self.halte_noten, self.gilt_s = fenster, halte_s, halte_noten, gilt_s
        self.noten = collections.deque(maxlen=160)             # (Note, Zeit)
        self.fest = None                                       # die geltende Entscheidung (wie auswerten) oder None
        self.anwaerter = None                                  # [(Grundton, Leiter), seit wann, wie viele Noten]
        self.zuletzt = 0.0

    def vergessen(self):
        self.noten.clear()
        self.fest = self.anwaerter = None

    def note(self, n, zeit):
        """Eine gespielte Note – → die geltende Entscheidung (kann sich dabei ändern) oder None"""
        self.noten.append((int(n), float(zeit)))
        self.zuletzt = float(zeit)
        return self.entscheiden(zeit, neu=True)

    def lesen(self, zeit):
        """Was das Fenster gerade sagt (ohne Hysterese) – oder None"""
        while self.noten and zeit - self.noten[0][1] > self.fenster:
            self.noten.popleft()
        return auswerten([n for n, _ in self.noten])

    def entscheiden(self, zeit, neu=False):
        if self.fest and zeit - self.zuletzt > self.gilt_s:    # lange nichts gehört: die Entscheidung verfällt
            self.fest = self.anwaerter = None
        ab = None
        if self.fest:
            # Gilt schon eine Tonart, zählt für einen Wechsel nur, was seit dem ersten fremden Ton kam – sonst ergäbe die
            # Mischung aus alter und neuer Handpan für ein paar Sekunden eine dritte Tonart. Wenige fremde Töne sind Ausrutscher.
            stufen = {(self.fest["grund"] + x) % 12 for x in LEITERN[self.fest["skala"]]}
            fremde = [z for n, z in list(self.noten)[-24:] if n % 12 not in stufen and zeit - z <= self.fenster]
            if len(fremde) < FREMD_AB:
                self.anwaerter = None
                e = self.lesen(zeit)
                if e and (e["grund"], e["skala"]) == (self.fest["grund"], self.fest["skala"]):
                    self.fest = e                              # dieselbe Tonart: Sicherheit und Tonvorrat nachführen
                return self.fest
            ab = fremde[0]
            e = auswerten([n for n, z in self.noten if z >= ab])
        else:
            e = self.lesen(zeit)
        if not e or e["sicher"] < SICHER_AB:
            self.anwaerter = None
            return self.fest
        k = (e["grund"], e["skala"])
        if self.fest and k == (self.fest["grund"], self.fest["skala"]):
            self.anwaerter = None
            return self.fest
        if not self.anwaerter or self.anwaerter[0] != k:
            self.anwaerter = [k, zeit, 0]
        if neu:
            self.anwaerter[2] += 1
        if zeit - self.anwaerter[1] >= self.halte_s and self.anwaerter[2] >= self.halte_noten:
            self.fest, self.anwaerter = e, None
            while ab is not None and self.noten and self.noten[0][1] < ab:
                self.noten.popleft()                           # die Töne der alten Tonart zählen nicht mehr mit
        return self.fest
