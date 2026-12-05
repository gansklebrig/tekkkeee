#!/usr/bin/env python3
"""Spät gebrauchte Module (Ruhebild, Update-Gans) lädt ein Hintergrund-Faden beim Start – der Hauptfaden liest dafür nie
von der (manchmal sehr langsamen) SD-Karte. Solange der Faden lädt, kommt das Ruhebild einen Takt später statt zu warten."""
import os
import sys
import threading
import time

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HIER)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import tekk  # noqa: E402

fehler = 0


def pruef(text, ok):
    global fehler
    print(("ok   " if ok else "FEHLER ") + text)
    fehler += 0 if ok else 1


for n in tekk.VORLADEN:
    sys.modules.pop(n, None)
pruef("vor dem Laden: nichts fertig", not tekk.modul_fertig("ruhebild"))
t = threading.Thread(target=tekk.vorladen, daemon=True)
t.start()
t.join(30)
pruef("Vorladen fertig", tekk.VORGELADEN.is_set() and not tekk.VORLADEN_LAEUFT.is_set())
pruef("alle Module geladen", all(tekk.modul_fertig(n) for n in tekk.VORLADEN))


class Halbfertig:                                   # wie ein Modul mitten im Laden
    class __spec__:
        _initializing = True


sys.modules["halbfertig_test"] = Halbfertig
pruef("halb geladenes Modul gilt nicht als fertig", not tekk.modul_fertig("halbfertig_test"))
t0 = time.monotonic()
pruef("Prüfen kostet nichts", tekk.modul_fertig("ruhebild") and time.monotonic() - t0 < 0.01)
print("Vorlade-Test: alles in Ordnung" if not fehler else f"{fehler} Fehler")
sys.exit(1 if fehler else 0)
