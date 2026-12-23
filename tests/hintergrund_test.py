#!/usr/bin/env python3
"""Spielt die App weiter, wenn man sie verlässt? (ab 1.79) – auf einem echten Android im Emulator.

    hintergrund_test.py <app.apk> [minuten] [--nur-messen]

Installiert die App, tippt auf Start, geht zum Startbildschirm und wartet. „Spielt noch“ heißt: Der Prozess, in dem der
Klang-Kern rechnet, verbraucht weiter Rechenzeit – eingefroren verbraucht er keine. Dazu: der Dienst steht im Vordergrund,
Bildschirm aus ändert nichts, „Stopp“ in der Benachrichtigung hält die Musik an, und es gibt weder MediaSession noch
Audio-Fokus (sonst würde ein Hörbuch angehalten)."""
import re
import subprocess
import sys
import time

APK = sys.argv[1]
MIN = float(sys.argv[2]) if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else 4
MESSEN = "--nur-messen" in sys.argv
PAKET = "de.tekk.maschine"
fehler = []
WEB = set()                                    # Kennungen unserer Web-Prozesse, sobald sie bekannt sind


def sh(b, zeit=60):
    try:
        return subprocess.run(["adb", "shell", b], capture_output=True, text=True, timeout=zeit).stdout
    except subprocess.TimeoutExpired:
        return ""


def pruef(ok, text):
    print(("  ✓ " if ok else "  ✗ ") + text, flush=True)
    if not ok:
        fehler.append(text)


def prozesse():
    """→ {pid: name} der App und ihres Web-Prozesses (der Ton rechnet im sandboxed_process der Web-Ansicht)."""
    erg = {}
    for z in sh("ps -A -o PID,NAME").splitlines():
        t = z.split(None, 1)
        if len(t) == 2 and (PAKET in t[1] or "sandboxed_process" in t[1]):
            erg[t[0]] = t[1].strip()
    # Web-Prozesse anderer Apps zählen nicht mit: unsere hängen an unserem Paket (dumpsys nennt den Auftraggeber)
    unsere = set(re.findall(r"(\d+):[^ ]*sandboxed_process[^ ]*/", sh(f"dumpsys activity services {PAKET} | grep -E 'sandboxed'"))) | WEB
    return {i: n for i, n in erg.items() if PAKET in n or not unsere or i in unsere}


def rechenzeit():
    s = 0
    for pid in prozesse():
        m = re.search(r"\) \S+ (?:\S+ ){10}(\d+) (\d+)", sh(f"cat /proc/{pid}/stat"))
        s += int(m[1]) + int(m[2]) if m else 0
    return s / 100.0


def last(sek):
    a, t = rechenzeit(), time.time()
    time.sleep(sek)
    return 100.0 * (rechenzeit() - a) / (time.time() - t)


def stand():
    p = prozesse()
    adj = {n.split(":")[-1][-28:]: sh(f"cat /proc/{i}/oom_score_adj").strip() for i, n in p.items()}
    fr = sum(1 for i in p if "1" == sh(f"cat /sys/fs/cgroup/apps/uid_*/pid_{i}/cgroup.freeze /sys/fs/cgroup/uid_*/pid_{i}/cgroup.freeze 2>/dev/null").strip()[:1])
    return f"Vorrang {adj} · eingefroren {fr} von {len(p)}"


subprocess.run(["adb", "root"], capture_output=True)
time.sleep(4)
subprocess.run(["adb", "wait-for-device"])
sh(f"pm uninstall {PAKET}")
print(subprocess.run(["adb", "install", "-r", APK], capture_output=True, text=True).stdout.strip()[-60:])
print("Android", sh("getprop ro.build.version.release").strip(), "· Einfrieren:", sh("device_config get activity_manager_native_boot use_freezer").strip() or "?")
sh("logcat -c")
sh(f"monkey -p {PAKET} -c android.intent.category.LAUNCHER 1")


def klingt():
    """Gibt die App gerade Ton aus? (Android führt Buch über jeden Ton-Ausgang)"""
    m_ = re.search(r"uid[:=](\d+)", sh(f"pm list packages -U {PAKET}"))
    uid = m_[1] if m_ else "?"
    return any(f"u/pid:{uid}/" in z and "state:started" in z for z in sh("dumpsys audio").splitlines())


# Ein frisch gestarteter Emulator richtet sich minutenlang ein und schiebt Hinweise über die App. Darum: warten, bis die App vorn
# und ruhig ist, und so lange auf Start tippen, bis wirklich Ton herauskommt – erst dann beginnt die Prüfung.
dichte = int(re.findall(r"(\d+)", sh("wm density"))[-1]) / 160
ruhe, spielt = 0.0, False
for versuch in range(40):
    time.sleep(8)
    vorne = sh("dumpsys window | grep mCurrentFocus").strip()
    if versuch < 3:
        ruhe = last(5)
    print(f"  Start {versuch}: vorne {vorne[-60:]} · Last {ruhe:.0f} %", flush=True)
    if PAKET not in vorne or "Not Responding" in vorne:
        sh("input keyevent KEYCODE_ENTER" if "Not Responding" in vorne else f"monkey -p {PAKET} -c android.intent.category.LAUNCHER 1")
        continue
    if versuch < 3:
        continue
    # Nach 45 s ohne Eingabe kommt das Ruhebild; der erste Tipp weckt dann nur. Also tippen, bis Ton da ist.
    sh(f"input tap {int(30 * dichte)} {int(24 * dichte)}")
    time.sleep(6)
    if klingt():
        spielt = True
        break
time.sleep(12)
vorn = last(15)
print(f"Rechenlast: Ruhe {ruhe:.0f} % · spielt im Vordergrund {vorn:.0f} %")
pruef(spielt and klingt(), "nach dem Tipp auf Start läuft die Musik (Android meldet Ton)")
dienst = sh(f"dumpsys activity services {PAKET}")
if not MESSEN:
    pruef("isForeground=true" in dienst, "der Dienst steht im Vordergrund")
# wer rechnet am meisten? Das ist unser Web-Prozess mit dem Klang-Kern
def je(pid):
    m = re.search(r"\) \S+ (?:\S+ ){10}(\d+) (\d+)", sh(f"cat /proc/{pid}/stat"))
    return int(m[1]) + int(m[2]) if m else 0


a_ = {i: je(i) for i in prozesse()}
time.sleep(5)
WEB.add(max((i for i, n in prozesse().items() if "sandboxed" in n), key=lambda i: je(i) - a_.get(i, 0)))
sh("input keyevent KEYCODE_HOME")
time.sleep(3)
# wie im Alltag: danach andere Apps öffnen – erst dann rutscht eine verlassene App ganz nach hinten und wird eingefroren
for andere in ("android.settings.SETTINGS", "android.settings.DISPLAY_SETTINGS"):
    sh(f"am start -a {andere}")
    time.sleep(3)
for p_ in ("com.google.android.deskclock", "com.android.camera2", "com.google.android.dialer", "com.android.dialer", "com.google.android.contacts",
           "com.android.contacts", "com.google.android.calendar", "com.google.android.apps.messaging", "com.android.chrome"):
    sh(f"monkey -p {p_} -c android.intent.category.LAUNCHER 1")
    time.sleep(3)
sh("input keyevent KEYCODE_HOME")
time.sleep(3)
werte = []
ende = time.time() + MIN * 60
while time.time() < ende:
    werte.append(last(20))
    print(f"  {MIN - (ende - time.time()) / 60:4.1f} min im Hintergrund: {werte[-1]:5.1f} % · Ton {klingt()} · {stand()}", flush=True)
grenze = 0.7                                   # eingefroren heißt: gar keine Rechenzeit mehr
if MESSEN:
    print("ERGEBNIS:", "spielt weiter" if min(werte) > grenze else f"verstummt nach etwa {werte.index(next(w for w in werte if w <= grenze)) * 20 + 5} s")
    sys.exit(0)
pruef(min(werte) > grenze and klingt(), f"{MIN:.0f} Minuten im Hintergrund: nie eingeschlafen (kleinste Last {min(werte):.1f} %)")
sh("input keyevent KEYCODE_SLEEP")
time.sleep(5)
dunkel = [last(20) for _ in range(4)]
pruef(min(dunkel) > grenze and klingt(), f"Bildschirm aus: spielt weiter (kleinste Last {min(dunkel):.1f} %)")
sh("input keyevent KEYCODE_WAKEUP")
sh("wm dismiss-keyguard")
sitz = sh("dumpsys media_session")
zeilen = [z.strip()[:150] for z in sitz.split("Audio playback")[0].splitlines() if PAKET in z]        # (darunter steht nur, wer zuletzt Ton machte)
pruef(not zeilen, "keine MediaSession – das Handy hält die App nicht für einen Musikplayer" + (": " + " | ".join(zeilen) if zeilen else ""))
fokus = sh("dumpsys audio").split("Audio Focus stack")[-1][:1500]
pruef(PAKET not in fokus, "kein Audio-Fokus – ein Hörbuch läuft daneben weiter")
sh(f"am start-service -n {PAKET}/.Weiterspielen -a {PAKET}.STOPP")           # (als root: derselbe Auftrag wie der Knopf „Stopp“)
time.sleep(8)
pruef("isForeground=true" not in sh(f"dumpsys activity services {PAKET}"), "„Stopp“ in der Benachrichtigung beendet den Dienst")
sh(f"monkey -p {PAKET} -c android.intent.category.LAUNCHER 1")
time.sleep(8)
aus = last(10)                                   # (der Ton-Ausgang bleibt auch bei Stille offen – darum zählt hier die Rechenzeit)
pruef(aus < vorn / 2, f"… und die Musik steht (Last {aus:.0f} % statt {vorn:.0f} %)")
absturz = sh("logcat -d -b crash")
pruef(PAKET not in absturz, "kein Absturz" + (": " + absturz[:600] if PAKET in absturz else ""))
print("\n" + (f"{len(fehler)} Fehler" if fehler else "Alles in Ordnung."))
sys.exit(1 if fehler else 0)
