#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Attrappe für ZynSimples dj/bluetooth.py (für tests/bluetooth_test.py und den Zufallstest).
Zustand in der JSON-Datei BT_ZUSTAND: {"eingerichtet", "an", "ziel", "name", "geraete": [{mac, name, gekoppelt, verbunden, audio,
koppelbar?, erreichbar?}], "gefunden": [...] (erscheint erst nach „suchen“), "schlaf": {befehl: sekunden}, "aufrufe": [...] }.
Antwortet wie das Original: EINE Zeile JSON auf stdout, Fehler in "fehler"."""
import json
import os
import sys
import time

DATEI = os.environ.get("BT_ZUSTAND", "/tmp/bt-attrappe.json")


def lesen():
    try:
        with open(DATEI, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"eingerichtet": False, "an": False, "ziel": "", "name": "", "geraete": []}


def schreiben(z):
    with open(DATEI + ".neu", "w", encoding="utf-8") as f:
        json.dump(z, f, ensure_ascii=False)
    os.replace(DATEI + ".neu", DATEI)


def stand(z):
    g = [{k: d.get(k, False) if k != "name" else d.get("name", d["mac"]) for k in ("mac", "name", "gekoppelt", "verbunden", "audio")}
         for d in z.get("geraete", [])]
    ziel = z.get("ziel") or ""
    verbunden = any(d["mac"] == ziel and d["verbunden"] for d in g)
    return {"da": True, "eingerichtet": bool(z.get("eingerichtet")), "an": bool(z.get("an")), "ziel": ziel, "name": z.get("name") or "",
            "verbunden": verbunden, "bruecke": bool(z.get("an") and verbunden and z.get("eingerichtet")), "geraete": g}


def geraet(z, mac):
    return next((d for d in z.get("geraete", []) if d["mac"] == mac), None)


def main(args):
    was = args[0] if args else "stand"
    z = lesen()
    z.setdefault("aufrufe", []).append(" ".join(args))
    schreiben(z)
    time.sleep(float(z.get("schlaf", {}).get(was, 0)))
    z = lesen()
    if z.get("kaputt"):
        print("das ist kein JSON")
        return
    if was == "stand":
        return stand(z)
    if was == "suchen":
        bekannt = {d["mac"] for d in z.get("geraete", [])}
        z["geraete"] = z.get("geraete", []) + [d for d in z.pop("gefunden", []) if d["mac"] not in bekannt]
        schreiben(z)
        return stand(z)
    if was == "verbinden":
        mac = args[1] if len(args) > 1 else ""
        d = geraet(z, mac)
        if d is None:
            return {"fehler": "Ungültige Geräte-Adresse"}
        if not d.get("gekoppelt"):
            if not d.get("koppelbar", True):
                return {"fehler": "Koppeln ging nicht – ist das Gerät im Kopplungs-Modus (meist Bluetooth-Taste lange drücken)?"}
            d["gekoppelt"] = True
        if not d.get("erreichbar", True):
            schreiben(z)
            return {"fehler": "Verbinden ging nicht – Gerät eingeschaltet und in der Nähe?"}
        for x in z["geraete"]:
            x["verbunden"] = x is d
        z.update(an=True, ziel=mac, name=d.get("name", mac))
        schreiben(z)
        return {"ok": True, "text": f"✓ Verbunden mit „{d.get('name', mac)}“ – die Musik kommt in ein paar Sekunden auch dort"}
    if was == "trennen":
        d = geraet(z, z.get("ziel") or "")
        if d:
            d["verbunden"] = False
        z["an"] = False
        schreiben(z)
        return {"ok": True, "text": "✓ Bluetooth getrennt – Musik nur noch über den Kabelausgang"}
    if was == "vergessen":
        mac = args[1] if len(args) > 1 else ""
        z["geraete"] = [d for d in z.get("geraete", []) if d["mac"] != mac]
        if z.get("ziel") == mac:
            z.update(an=False, ziel="", name="")
        schreiben(z)
        return {"ok": True, "text": "✓ Gerät vergessen"}
    if was in ("an", "aus"):
        if was == "an" and not z.get("ziel"):
            return {"fehler": "Erst ein Gerät suchen und antippen"}
        z["an"] = was == "an"
        schreiben(z)
        return {"ok": True, "text": "✓"}
    if was == "einrichten":
        z["eingerichtet"] = True
        schreiben(z)
        return {"ok": True, "text": "✓ Bluetooth-Ton eingerichtet (bluez-alsa-utils, zita-ajbridge)"}
    return {"fehler": "Unbekannter Befehl"}


if __name__ == "__main__":
    erg = main(sys.argv[1:])
    if erg is not None:
        print(json.dumps(erg, ensure_ascii=False))
