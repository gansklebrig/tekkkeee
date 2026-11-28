#!/bin/bash
# Code-Prüfung: JavaScript und Shell auf Schreibfehler, die Python-Brücke mit pyflakes.
set -e
cd "$(dirname "$0")/.."
for f in web/*.js tests/*.js; do node --check "$f"; done
python3 -m pyflakes web/api.py werkzeug/*.py tests/*.py
bash -n werkzeug/kern_bauen.sh
echo "Code-Prüfung: in Ordnung"
