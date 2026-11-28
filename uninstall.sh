#!/bin/bash
# Tekk-Maschine entfernen. Mit --alles auch Projekte, Einstellungen, eigene Klänge und Aufnahmen.
DEST="${TM_DIR:-/zynthian/zynthian-my-data/tekk-maschine}"
systemctl stop tekk-maschine.service 2>/dev/null
rm -f /etc/systemd/system/tekk-maschine.service /usr/local/bin/tekk-maschine
systemctl daemon-reload 2>/dev/null
rm -rf "$DEST" "$DEST.vorher"
[ "$1" == "--alles" ] && rm -rf /zynthian/zynthian-my-data/tekkmaschine
echo "Tekk-Maschine entfernt$([ "$1" == "--alles" ] && echo " (mit allen Daten)")."
systemctl start zynthian.service 2>/dev/null
