#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Der API-2-Test der gemeinsamen Bibliothek (gemeinsam2_test.py aus ZynSimple) gegen die Ersatzkopie der Tekk-Maschine.

Die Vorlage liegt unverändert in tests/zyngemeinsam/gemeinsam2_test.py.vorlage (beim Erneuern der Ersatzkopie mit kopieren;
Endung .vorlage, weil sie zu ZynSimple gehört und nicht unter unsere Code-Prüfung fällt). Sie erwartet den Aufbau von
ZynSimple (<wurzel>/gemeinsam/zyngemeinsam): der wird hier in einem Probe-Ordner nachgestellt. Abschnitt 11 (DJ-Pult)
prüft ein Programm von ZynSimple und fällt weg.
    python3 tests/gemeinsam2_test.py"""
import os
import shutil
import subprocess
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
T = tempfile.mkdtemp(prefix="tekk-zg2-")
os.makedirs(os.path.join(T, "tests"))
os.symlink(os.path.join(WURZEL, "zyngemeinsam_ersatz"), os.path.join(T, "gemeinsam"))
with open(os.path.join(HIER, "zyngemeinsam", "gemeinsam2_test.py.vorlage"), encoding="utf-8") as f:
    quelle = f.read()
anfang = quelle.find("# 11) DJ-Pult")
ende = quelle.find("shutil.rmtree(T, ignore_errors=True)", anfang)
if anfang > 0 and ende > anfang:
    anfang = quelle.rfind("# ----", 0, anfang)
    quelle = quelle[:anfang] + "# (Abschnitt 11 – DJ-Pult – gehört zu ZynSimple)\n" + quelle[ende:]
with open(os.path.join(T, "tests", "gemeinsam2_test.py"), "w", encoding="utf-8") as f:
    f.write(quelle)
r = subprocess.run([sys.executable, os.path.join(T, "tests", "gemeinsam2_test.py")], cwd=T)
shutil.rmtree(T, ignore_errors=True)
sys.exit(r.returncode)
