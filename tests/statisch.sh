#!/bin/bash
# Code-Prüfung: Python ohne Tippfehler/unbenutzte Namen, Shell-Skripte ohne Syntaxfehler.
set -e
cd "$(dirname "$0")/.."
python3 -m pyflakes *.py tests/*.py          # (tests/zyngemeinsam/: unveränderte Vorlage aus ZynSimple)
for f in tekk-maschine *.sh; do bash -n "$f"; done
gcc -O2 -Wall -Wextra -Werror -fPIC -shared -o /tmp/libtekk-pruef.so engine.c -lm
echo "Code-Prüfung: alles sauber"
