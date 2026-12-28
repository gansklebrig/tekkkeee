"""Gemeinsame Hilfe für Tests, die eine Variation außerhalb der Lied-Kette brauchen."""
import modell as M


def ungenutzt(p):
    """Eine belegte Variation, die in der Lied-Kette nicht vorkommt. Ab 1.105 spielt ein langes Lied oft jede belegte Variation –
    dann wird eine aus der Mitte aus der Kette genommen (nie Anfang oder Ende, nie zweimal dasselbe hintereinander)."""
    k = p["kette"]
    voll = [i for i in range(M.NPAT) if not M.muster_leer(p["muster"][i])]
    for i in voll:
        if i not in k:
            return i
    for frei in sorted(set(k) - {k[0], k[-1]}, key=k.count):
        neu = list(k)
        for i, x in enumerate(k):
            if x == frei:
                ersatz = [y for y in voll if y not in (frei, neu[i - 1], k[i + 1])]
                if not ersatz:
                    break
                neu[i] = ersatz[0]
        if frei not in neu:
            p["kette"][:] = neu
            return frei
    raise AssertionError(f"keine Variation lässt sich aus der Kette nehmen: {k}")
