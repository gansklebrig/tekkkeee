#!/bin/bash
# Tekk-Maschine installieren oder aktualisieren (auf dem Zynthian, als root):  bash install.sh
# Kopiert nach /zynthian/zynthian-my-data/tekk-maschine (die vorige Version bleibt als tekk-maschine.vorher),
# richtet den Befehl „tekk-maschine“ und den Dienst ein. Projekte, Einstellungen, eigene Klänge und Aufnahmen liegen
# getrennt in /zynthian/zynthian-my-data/tekkmaschine und bleiben erhalten.
set -e
SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="${TM_DIR:-/zynthian/zynthian-my-data/tekk-maschine}"
VER=$(cat "$SRC/VERSION" 2>/dev/null || echo "?")

echo "SCHRITT 1/3 Kopiere Tekk-Maschine $VER"
if [ "$SRC" != "$DEST" ]; then
    if [ -d "$DEST" ]; then
        rm -rf "$DEST.vorher"
        mv "$DEST" "$DEST.vorher"
    fi
    mkdir -p "$DEST"
    cp -r "$SRC"/. "$DEST"/
    rm -rf "$DEST/.git" "$DEST/.github" "$DEST/tests"
fi
find "$DEST" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true
chmod +x "$DEST"/tekk-maschine "$DEST"/*.sh "$DEST"/*.py 2>/dev/null || true

echo "SCHRITT 2/3 Richte Befehl und Dienst ein"
if [ -d /run/systemd/system ] && [ -z "$TM_KEIN_DIENST" ]; then
    TM_DIR="$DEST" bash "$DEST/tekk-maschine" einrichten
else
    echo "(kein systemd – Dienst übersprungen)"
fi

# alles wirklich auf die Karte bringen, solange noch die Installations-Anzeige steht – sonst stockt die Karte später mitten im Spiel
sync 2>/dev/null || true
echo "SCHRITT 3/3 Fertig"
echo "Fertig! Version $VER ist installiert."
