#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tekk-Maschine für Android – Vorrat für den schnellen Start (ruft werkzeug/bauen.py auf).

  vorrat.py <ordner der Tekk-Maschine (Zynthian)> <ordner web> <anzahl>   →  JSON auf der Standard-Ausgabe

Rechnet mit dem Python des Bau-Rechners – über dieselbe Brücke (web/api.py) wie später die App –, was die Oberfläche
braucht, bevor der Würfel im Handy geladen ist:
  • info     = api.info() (Stile, Regler, Klang-Fächer …)
  • tracks   = ein paar fertig gewürfelte Tracks samt Befehlen für den Klang-Kern und Mastering-Werten: damit steht beim
               allerersten Start sofort ein spielbarer Track da (danach nimmt die App den zuletzt gespeicherten Stand).
"""
import json
import os
import sys
import tempfile


def main():
    kern, web, anzahl = sys.argv[1], sys.argv[2], int(sys.argv[3])
    sys.path[0:0] = [kern, web]
    raus, sys.stdout = sys.stdout, sys.stderr            # was der Würfel nebenbei druckt, gehört nicht in die Antwort
    import api
    os.environ["TM_DATEN"] = tempfile.mkdtemp(prefix="tekk-vorrat-")     # (api.py zeigt auf /daten – den gibt es nur in der App)

    def ruf(name, *argumente):
        return json.loads(api.ruf(name, json.dumps(argumente)))

    tracks = []
    for _ in range(anzahl):
        p = ruf("wuerfeln", None, "Tekk", "Gemischt")
        tracks.append({"p": p, "befehle": ruf("befehle", p),
                       "master": ruf("master_werte", {"master_an": True}, p.get("stil") or "", 1, {"saat": p.get("saat") or 0, "hiphop_art": p.get("hiphop_art") or ""})})
    json.dump({"info": ruf("info"), "tracks": tracks}, raus, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
