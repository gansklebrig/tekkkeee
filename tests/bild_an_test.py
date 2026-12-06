#!/usr/bin/env python3
"""Ruhebild bleibt für immer: nichts in der Tekk-Maschine schaltet das Bild ab.

Wunsch (6.12.2026): „Das Ruhebild soll niemals verschwinden.“ Geprüft wird:
  1. sitzung.sh schaltet Bildschirmschoner und DPMS aus (`xset s off -dpms s noblank`) und das Hintergrundlicht an.
  2. Kein Programmteil schaltet das Bild selbst ab (kein „dpms force off“, kein „xset s on“, kein bl_power=1 …).
  3. Das Ruhebild hat keine Zeit, nach der es endet: die Einstellungen kennen nur „Ruhebild nach“ und „Party nach“,
     und ruhe_pruefen beendet das Ruhebild nur nach einer Eingabe oder für das Update-Bild.
Aufruf (im Repo): python3 tests/bild_an_test.py   → Rückgabe 1, wenn etwas schiefging"""
import ast
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fehler = 0


def pruef(text, ok, info=""):
    global fehler
    print(("ok   " if ok else "FEHLER ") + text + ("" if ok else f"  ({info})"))
    fehler += 0 if ok else 1


# 1. Sitzung
s = open(os.path.join(REPO, "sitzung.sh"), encoding="utf-8").read()
pruef("sitzung.sh setzt „xset s off -dpms s noblank“", "xset s off -dpms s noblank" in s)
pruef("sitzung.sh schaltet das Hintergrundlicht an", 'echo 0 > "$b"' in s and "bl_power" in s)
pruef("xset kommt vor dem Start der Maschine", s.find("xset s off") < s.find("tekk.py"))

# 2. Niemand schaltet das Bild ab
VERBOTEN = [r"dpms\s+force\s+(off|standby|suspend)", r"xset\s+s\s+on\b", r"xset\s+s\s+blank", r"xset\s+s\s+[1-9]",
            r"xset\s+\+dpms", r"echo\s+1\s*>\s*\S*bl_power", r"powersave_control\.sh\s+on", r"consoleblank=[1-9]",
            r"IdleAction=(?!ignore)", r"vcgencmd\s+display_power\s+0", r"DPMS"]
funde = []
for wurzel, ordner, dateien in os.walk(REPO):
    ordner[:] = [o for o in ordner if o not in (".git", "tests", "werkzeug", "samples", "web")]
    for n in dateien:
        if not n.endswith((".py", ".sh", ".service", ".c")) and n not in ("tekk-maschine",):
            continue
        p = os.path.join(wurzel, n)
        for i, z in enumerate(open(p, encoding="utf-8", errors="ignore").read().splitlines(), 1):
            code = z.split("#", 1)[0] if not n.endswith(".c") else z.split("//", 1)[0]
            if any(re.search(v, code) for v in VERBOTEN):
                funde.append(f"{os.path.relpath(p, REPO)}:{i}: {z.strip()[:90]}")
pruef("kein Programmteil schaltet das Bild ab", not funde, "; ".join(funde[:5]))

# 3. Ruhebild ohne Ablaufzeit
quelle = open(os.path.join(REPO, "tekk.py"), encoding="utf-8").read()
baum = ast.parse(quelle)
ruhe = next((f for f in ast.walk(baum) if isinstance(f, ast.FunctionDef) and f.name == "ruhe_pruefen"), None)
pruef("ruhe_pruefen gefunden", ruhe is not None)
if ruhe is not None:
    txt = ast.get_source_segment(quelle, ruhe)
    # das Ruhebild endet nur über ruhe_wecken – und das nur nach einer Eingabe oder fürs Update-Bild
    weck = [z.strip() for z in txt.splitlines() if "ruhe_wecken" in z or "ruhe_an = False" in z]
    pruef("Ruhebild endet nur durch Eingabe oder Update-Bild",
          len(weck) == 1 and "self.eingabe_zeit > self.ruhe_seit or self.update_bild() is not None" in txt, weck)
schluessel = set(re.findall(r'"([a-z_]*(?:dunkel|bild_aus|schwarz|abschalt|standby|schlaf)[a-z_]*)"', quelle))
pruef("keine Einstellung zum Abdunkeln/Abschalten des Bildes", not schluessel, schluessel)

print("Bild-an-Test: alles in Ordnung" if not fehler else f"{fehler} Fehler")
sys.exit(1 if fehler else 0)
