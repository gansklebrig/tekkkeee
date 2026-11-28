# -*- coding: utf-8 -*-
"""
Tekk-Maschine – Klänge vom USB-Stick holen.

  sticks()                 eingesteckte Sticks/Karten (hängt sie nötigenfalls selbst ein, nur lesend)
  inhalt(pfad)             Ordner und Klang-Dateien darin
  uebernehmen(dateien, ziel)   nach <daten>/samples/eigene kopieren: WAV direkt, anderes (MP3, FLAC, AIFF, OGG …)
                           wird mit ffmpeg zu WAV; alles wird auf 30 s begrenzt, vorhandene Namen bleiben unangetastet
"""
import json
import os
import shutil
import subprocess
import wave

AUDIO = {".wav", ".mp3", ".flac", ".aif", ".aiff", ".ogg", ".oga", ".opus", ".m4a", ".aac", ".wv"}
WEG = {"System Volume Information", "$RECYCLE.BIN", "RECYCLER", "LOST.DIR"}
LESBAR = {"vfat", "exfat", "ntfs", "ntfs3", "ext4", "ext3", "ext2", "hfsplus"}
MAX_SEK = 30


def ist_klang(name):
    return not name.startswith(".") and os.path.splitext(name.lower())[1] in AUDIO


def _laufwerke():
    try:
        out = subprocess.run(["lsblk", "-J", "-o", "NAME,PATH,TYPE,TRAN,FSTYPE,LABEL,MOUNTPOINT"], capture_output=True,
                             text=True, timeout=3).stdout
        baum = json.loads(out).get("blockdevices", [])
    except Exception:
        return []
    teile = []
    for d in baum:
        if d.get("tran") != "usb":
            continue
        for k in d.get("children") or [d]:
            if k.get("type") in ("part", "disk"):
                teile.append({"pfad": k.get("path"), "format": k.get("fstype") or "", "name": k.get("label") or k.get("name") or "USB",
                              "ort": k.get("mountpoint") or ""})
    return teile


def sticks():
    """[(name, ordner)] – was noch nicht eingehängt ist, wird lesend eingehängt."""
    raus = []
    for t in _laufwerke():
        ort = t["ort"]
        if not ort and t["format"] in LESBAR:
            ziel = os.path.join("/media/root", "".join(c for c in t["name"] if c.isalnum() or c in "-_ ") or "USB")
            try:
                os.makedirs(ziel, exist_ok=True)
                typ = ["-t", "ntfs3"] if t["format"] in ("ntfs", "ntfs3") else []
                if subprocess.call(["mount", "-o", "ro"] + typ + [t["pfad"], ziel], stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, timeout=20) == 0:
                    ort = ziel
            except (OSError, subprocess.TimeoutExpired):
                pass
        if ort and ort not in [o for _, o in raus]:
            raus.append((t["name"], ort))
    for basis in ("/media/root", "/media"):
        try:
            for d in sorted(os.listdir(basis)):
                p = os.path.join(basis, d)
                if os.path.ismount(p) and p not in [o for _, o in raus]:
                    raus.append((d, p))
        except OSError:
            pass
    return raus


def inhalt(pfad):
    """→ (ordner [(name, pfad, anzahl klänge darin)], dateien [(name, pfad)])"""
    ordner, dateien = [], []
    try:
        namen = sorted(os.listdir(pfad), key=str.lower)
    except OSError:
        return [], []
    for n in namen:
        p = os.path.join(pfad, n)
        if n in WEG or n.startswith("."):
            continue
        if os.path.isdir(p):
            try:
                anz = sum(1 for f in os.listdir(p) if ist_klang(f))
                unter = any(os.path.isdir(os.path.join(p, f)) for f in os.listdir(p)[:200])
            except OSError:
                continue
            if anz or unter:
                ordner.append((n, p, anz))
        elif ist_klang(n):
            dateien.append((n, p))
    return ordner, dateien[:400]


def _wav_kurz(quelle, ziel):
    """WAV kopieren, höchstens MAX_SEK lang"""
    with wave.open(quelle) as w:
        if w.getnframes() <= w.getframerate() * MAX_SEK:
            shutil.copyfile(quelle, ziel + ".neu")
        else:
            with wave.open(ziel + ".neu", "wb") as z:
                z.setparams(w.getparams())
                z.writeframes(w.readframes(w.getframerate() * MAX_SEK))
    os.replace(ziel + ".neu", ziel)


def uebernehmen(dateien, ziel_ordner, melden=None):
    """→ (übernommen [namen], übersprungen [(name, grund)])"""
    os.makedirs(ziel_ordner, exist_ok=True)
    ok, nein = [], []
    for i, q in enumerate(dateien):
        if melden:
            melden(i, len(dateien), os.path.basename(q))
        stamm = os.path.splitext(os.path.basename(q))[0][:60]
        ziel = os.path.join(ziel_ordner, stamm + ".wav")
        if os.path.exists(ziel):
            nein.append((stamm, "gibt es schon"))
            continue
        try:
            if q.lower().endswith(".wav"):
                try:
                    _wav_kurz(q, ziel)
                    ok.append(stamm + ".wav")
                    continue
                except (wave.Error, EOFError):
                    pass                                # z. B. 32-Bit-Float-WAV → ffmpeg versucht es
            if not shutil.which("ffmpeg"):
                nein.append((stamm, "nur WAV geht ohne ffmpeg"))
                continue
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", q, "-t", str(MAX_SEK), "-ac", "2", "-ar", "44100",
                                "-c:a", "pcm_s16le", "-f", "wav", ziel + ".neu"], capture_output=True, timeout=60)
            if r.returncode == 0 and os.path.getsize(ziel + ".neu") > 100:
                os.replace(ziel + ".neu", ziel)
                ok.append(stamm + ".wav")
            else:
                nein.append((stamm, "lässt sich nicht lesen"))
        except (OSError, subprocess.TimeoutExpired) as e:
            nein.append((stamm, str(e)[:40]))
        finally:
            try:
                os.remove(ziel + ".neu")
            except OSError:
                pass
    return ok, nein
