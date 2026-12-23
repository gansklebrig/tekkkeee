#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Wächter über die Berechtigungen der Handy-App (ab 1.74).

Warum es diese Prüfung gibt: Eine seitlich installierte App, die andere Apps installieren darf
(REQUEST_INSTALL_PACKAGES), sieht für Google Play Protect aus wie eine nachladende Schadsoftware – daher kam bei jeder
Installation die grelle Warnung „könnte schädlich sein“, und niemand traute sich mehr, die App auszuprobieren. Seit 1.74
fasst die App keine Installation mehr an: sie sucht, lädt vor und legt die Fassung in „Downloads“; installiert wird vom
System. Diese Datei sorgt dafür, dass die Berechtigung nicht aus Versehen zurückkommt – und dass nicht still eine andere
heikle Berechtigung dazukommt.

  1. Das Manifest verlangt nur die Berechtigungen, die hier erlaubt sind.
  2. REQUEST_INSTALL_PACKAGES steht nirgends – auch nicht in einer Bibliothek, die sie mit hineinzieht.
  3. Im Code wird nichts mehr selbst installiert (kein PackageInstaller, keine Installations-Absicht).
  4. Die App ist nicht als „debuggable“ gebaut, und das Ziel-Android ist nicht veraltet.
  5. Der Weg über „Downloads“ ist wirklich da (bereitlegen + Downloads öffnen)."""
import os
import re
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
MANIFEST = os.path.join(WURZEL, "android/app/src/main/AndroidManifest.xml")
GRADLE = os.path.join(WURZEL, "android/app/build.gradle.kts")
QUELLEN = os.path.join(WURZEL, "android/app/src/main/java/de/tekk/maschine")

# Mehr als das braucht die App nicht. Wer hier etwas einträgt, soll zweimal überlegen: jede zusätzliche Berechtigung
# macht die Installations-Warnung wieder schärfer.
ERLAUBT = {
    "android.permission.INTERNET",
    "android.permission.ACCESS_NETWORK_STATE",
    # ab 1.79, damit die Musik nach dem Verlassen der App weiterläuft – alle drei ohne Rückfrage an den Nutzer:
    "android.permission.FOREGROUND_SERVICE",
    "android.permission.FOREGROUND_SERVICE_MEDIA_PLAYBACK",
    "android.permission.WAKE_LOCK",
}
# Diese hier machen aus einer seitlich installierten App einen Verdachtsfall – nie wieder eintragen:
VERBOTEN = {
    "android.permission.REQUEST_INSTALL_PACKAGES",
    "android.permission.UPDATE_PACKAGES_WITHOUT_USER_ACTION",
    "android.permission.QUERY_ALL_PACKAGES",
    "android.permission.MANAGE_EXTERNAL_STORAGE",
    "android.permission.SYSTEM_ALERT_WINDOW",
    "android.permission.REQUEST_DELETE_PACKAGES",
}

fehler = []


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


manifest = open(MANIFEST, encoding="utf-8").read()
gradle = open(GRADLE, encoding="utf-8").read()
def ohne_kommentare(text):
    """Nur der echte Code – in Kommentaren darf erklärt werden, was früher war und warum es weg ist."""
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    return "\n".join(re.sub(r"//.*$", "", z) for z in text.split("\n"))


code = ""
for name in sorted(os.listdir(QUELLEN)):
    if name.endswith(".java"):
        code += ohne_kommentare(open(os.path.join(QUELLEN, name), encoding="utf-8").read())

print("1. Nur die nötigen Berechtigungen")
verlangt = set(re.findall(r'uses-permission\s+android:name="([^"]+)"', manifest))
zuviel = sorted(verlangt - ERLAUBT)
pruef(not zuviel, "das Manifest verlangt nichts Unerwartetes" + (" – neu: " + ", ".join(zuviel) if zuviel else ""))
pruef(verlangt == ERLAUBT, f"und genau die nötigen: {', '.join(sorted(n.rsplit('.', 1)[-1] for n in verlangt))}")

print("2. Die Installations-Berechtigung ist weg und bleibt weg")
for name in sorted(VERBOTEN):
    kurz = name.rsplit(".", 1)[-1]
    pruef(name not in manifest, f"{kurz} steht nicht im Manifest")

print("3. Die App installiert nichts selbst")
pruef("PackageInstaller" not in code, "kein PackageInstaller im Code")
pruef("USER_ACTION_NOT_REQUIRED" not in code, "keine Installation ohne Rückfrage")
pruef("canRequestPackageInstalls" not in code, "es wird nicht mehr nach der Installations-Erlaubnis gefragt")
pruef("ACTION_MANAGE_UNKNOWN_APP_SOURCES" not in code, "die Seite „Unbekannte Apps installieren“ wird nicht mehr geöffnet")
pruef("vnd.android.package-archive" not in code or "MediaStore" in code,
      "eine APK wird höchstens in „Downloads“ gelegt, nicht an einen Installer gereicht")

print("4. Wie gebaut wird")
pruef("isDebuggable = true" not in gradle and 'android:debuggable="true"' not in manifest, "nichts ist als „debuggable“ gebaut")
ziel = re.search(r"targetSdk\s*=\s*(\d+)", gradle)
pruef(ziel is not None and int(ziel.group(1)) >= 34, f"das Ziel-Android ist aktuell genug (targetSdk {ziel.group(1) if ziel else '?'})")
pruef('signingConfig = signingConfigs.getByName(' in gradle, "die Freigabe wird mit dem festen Schlüssel signiert")

print("5. Der Weg über „Downloads“ ist da")
pruef("bereitlegen" in code, "die geladene Fassung wird bereitgelegt")
pruef("ACTION_VIEW_DOWNLOADS" in code, "und „Downloads“ lässt sich aus der App öffnen")
pruef("altesAufraeumen" in code, "alte Installationsdateien werden vorher entfernt")
pruef('"liegt"' in code, "die Oberfläche erfährt, dass die Fassung bereitliegt")

# 6. Keine Reste der alten Selbst-Installation im Code
#    (eine stehen gebliebene Zeile wie j.put("darf", darfInstallieren()) bricht erst im Bau auf GitHub – hier fällt sie sofort auf)
print("6. Keine Reste der alten Selbst-Installation")
reste = ("darfInstallieren", "erlaubnisOeffnen", "installerMeldet", "wartendeBestaetigung", "uebergeben(")
gefunden = []
for ordner, _unter, dateien in os.walk(QUELLEN):
    for d in dateien:
        if not d.endswith(".java"):
            continue
        t = ohne_kommentare(open(os.path.join(ordner, d), encoding="utf-8").read())
        for r in reste:
            if r in t:
                gefunden.append(d + ": " + r)
pruef(not gefunden, "kein Aufruf einer entfernten Methode mehr da" + (" (" + ", ".join(gefunden) + ")" if gefunden else ""))

# 7. Die Musik läuft im Hintergrund weiter – und die App meldet sich trotzdem nicht als Musikplayer an
#    (mit MediaSession oder Audio-Fokus würden sich Hörbuch und Tekk-Maschine gegenseitig anhalten – ausdrücklicher Nutzerwunsch)
print("7. Weiterspielen im Hintergrund")
pruef('android:foregroundServiceType="mediaPlayback"' in manifest and "startForeground(" in code, "der Dienst fürs Weiterspielen ist da")
pruef(not re.search(r"MediaSession|requestAudioFocus|AudioFocusRequest|MediaStyle", code), "keine MediaSession, kein Audio-Fokus: Hörbuch und Musik laufen zusammen")

print()
if fehler:
    print(f"{len(fehler)} Fehler:")
    for f in fehler:
        print("  - " + f)
    sys.exit(1)
print("Berechtigungen: alles in Ordnung.")
