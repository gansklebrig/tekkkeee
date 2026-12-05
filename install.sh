#!/bin/bash
# Tekk-Maschine installieren oder aktualisieren (auf dem Zynthian, als root):  bash install.sh
# Kopiert nach /zynthian/zynthian-my-data/tekk-maschine (die vorige Version bleibt als tekk-maschine.vorher),
# richtet den Befehl „tekk-maschine“ und den Dienst ein. Projekte, Einstellungen, eigene Klänge und Aufnahmen liegen
# getrennt in /zynthian/zynthian-my-data/tekkmaschine und bleiben erhalten.
set -e
# Leise auf der Karte: Ein Update schreibt viel – läuft gleichzeitig Musik, soll deren Speichern nicht warten (04.12.:
# 27 s für eine kleine Datei, während ZynSimple installierte). Rechenzeit ebenso hinten an.
ionice -c 3 -p $$ >/dev/null 2>&1 || true
renice -n 10 -p $$ >/dev/null 2>&1 || true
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
    # liegt die Quelle auf derselben Karte, genügen Verweise (geht sofort, braucht keinen zweiten Platz) – sonst kopieren
    cp -al "$SRC"/. "$DEST"/ 2>/dev/null || { rm -rf "$DEST"; mkdir -p "$DEST"; cp -r "$SRC"/. "$DEST"/; }
    rm -rf "$DEST/.git" "$DEST/.github" "$DEST/tests"
fi
find "$DEST" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true
chmod +x "$DEST"/tekk-maschine "$DEST"/*.sh "$DEST"/*.py 2>/dev/null || true

echo "SCHRITT 2/3 Richte Befehl und Dienst ein"
if [ -d /run/systemd/system ] && [ -z "$TM_KEIN_DIENST" ]; then
    TM_DIR="$DEST" bash "$DEST/tekk-maschine" einrichten
    # Brücke für USB-Mikros gleich mitbringen (ein Update hat ohnehin Internet). Geht es nicht, kann man sie später im Menü laden.
    if ! command -v zita-a2j >/dev/null 2>&1 && [ ! -e /zynthian/zynthian-my-data/auftritt-modus ] && command -v apt-get >/dev/null 2>&1; then
        echo "(lade die Brücke für USB-Mikros)"
        DEBIAN_FRONTEND=noninteractive timeout 180 apt-get install -y -q --no-install-recommends zita-ajbridge >/dev/null 2>&1 || true
    fi
else
    echo "(kein systemd – Dienst übersprungen)"
fi

echo "SCHRITT 3/3 Schreibe auf die Karte (bis zu zwei Minuten)"
# alles wirklich auf die Karte bringen, solange noch die Installations-Anzeige steht – sonst stockt die Karte später mitten
# im Spiel. Nur das eigene Laufwerk (ein hakender USB-Stick darf das nicht aufhalten) und höchstens zwei Minuten.
if command -v timeout >/dev/null 2>&1; then
    timeout 120 sync -f "$DEST" 2>/dev/null || true
fi
echo "Fertig! Version $VER ist installiert."
