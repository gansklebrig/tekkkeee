# -*- coding: utf-8 -*-
"""
Tekk-Maschine – Bedienung vom Handy: eine kleine Seite im WLAN (http://<zynthian>:8085), auch aus der Zynthian-Zentrale
verlinkt. Start/Stop, Muster wechseln, Spuren stumm, Szenen, Übergang, Würfeln, Tempo, Filter, Live-Effekte, Kette hält,
Eingang (Handpan), Melodie (Kurz ⇄ Bögen, zweite Stimme) und Mastering samt Synth-Helligkeit.

Der Server läuft in einem eigenen Faden und fasst die Maschine nie selbst an: Befehle landen in einer Schlange, die
die Oberfläche bei jedem Bild abarbeitet; der Stand wird viermal je Sekunde von der Oberfläche bereitgelegt.
Es gibt keine Befehle, die Dateien oder das System berühren – außer dem WLAN-Wechsel (Seite „WLAN“: Netz wählen,
Passwort mit der Handy-Tastatur), der wie am Gerät über netz.Verwalter im Hintergrund läuft.

Ab 1.99 mit PIN: Im WLAN eines Veranstaltungsorts konnte sonst jeder die Musik stoppen. Das Handy fragt einmal danach und
merkt sie sich. Sie steht am Gerät (MENU → Gerät → Fernbedienung am Handy), dort lässt sie sich auch abschalten.
"""
import hmac
import json
import os
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import eingang
import generator
import mastering
import radio
import modell as M
import netzwahl

PORT = int(os.environ.get("TM_FERN_PORT", "8085"))
_server = None

# ---- Zugang (ab 1.99) ---------------------------------------------------------------------------------------------
ZUGANG = ("pin", "frei", "aus")
ZUGANG_TEXT = {"pin": "mit PIN", "frei": "ohne PIN", "aus": "aus"}
LOKAL = ("127.0.0.1", "::1")                                 # das Gerät selbst braucht keine PIN
VERSUCHE, SPERRE_SEK = 5, 30.0
_falsch = {}                                                 # Adresse → [Fehlversuche, gesperrt bis]; je Handy, damit niemand die anderen aussperrt
_falsch_schloss = threading.Lock()


def zugang(app):
    v = app.e.get("fern_zugang", "pin")
    return v if v in ZUGANG else "pin"


def pin_sicher(app, neu=False):
    """Die PIN – beim ersten Mal gewürfelt und gespeichert."""
    p = str(app.e.get("fern_pin") or "")
    if neu or len(p) != 4 or not p.isdigit():
        p = f"{random.SystemRandom().randrange(10000):04d}"
        app.e["fern_pin"] = p
        app.einst_speichern()
        with _falsch_schloss:
            _falsch.clear()
    return p


def pruefen(app, adresse, pin):
    """Darf diese Anfrage? → (True, 0) oder (False, Sekunden bis zum nächsten Versuch). Ohne PIN zählt sie nicht als Fehlversuch."""
    z = zugang(app)
    if z == "aus":
        return adresse in LOKAL, 0
    if z == "frei" or adresse in LOKAL:
        return True, 0
    jetzt = time.monotonic()
    with _falsch_schloss:
        n, bis = _falsch.get(adresse, (0, 0.0))
        if jetzt < bis:
            return False, int(bis - jetzt) + 1
        if not pin:
            return False, 0
        if hmac.compare_digest(str(pin).encode("utf-8", "replace"), str(app.e.get("fern_pin") or "----").encode()):
            _falsch.pop(adresse, None)
            return True, 0
        n += 1
        if len(_falsch) > 200:
            _falsch.clear()
        _falsch[adresse] = (0, jetzt + SPERRE_SEK) if n >= VERSUCHE else (n, 0.0)
        return False, int(SPERRE_SEK) if n >= VERSUCHE else 0


def menue_zeile(app):
    """Die Zeile im Menü (Gerät): drehen = mit PIN / ohne PIN / aus, antippen = Adresse und PIN zeigen."""
    def dreh(d):
        app.e["fern_zugang"] = ZUGANG[(ZUGANG.index(zugang(app)) + (1 if d >= 0 else -1)) % len(ZUGANG)]
        app.einst_speichern()

    def wert():
        return ZUGANG_TEXT[zugang(app)] + (f" · {pin_sicher(app)}" if zugang(app) == "pin" else "")

    def zeigen():
        app.melde("Fernbedienung am Handy ist aus" if zugang(app) == "aus" else
                  f"Am Handy öffnen: {netzwahl.fern_adresse(app)}{netzwahl.fern_pin(app)}", 8)
    return {"text": "Fernbedienung am Handy (antippen = Adresse zeigen)", "wert": wert, "dreh": dreh, "ok": zeigen}


def stand(app):
    p, z = app.projekt, app.z
    return {"name": p.get("name", ""), "spielt": app.spielt(), "bpm": round((z[4] if (z and app.e["clock"] == "extern" and z[4] > 0) else p["g"]["bpm"]), 1),
            "tonart": M.tonart_text(p), "akt": p["akt"], "laeuft": int(z[2]) if (z and z[0] > 0.5) else -1, "vor": int(z[3]) if z else -1,
            "muster": [{"n": M.MUSTER_NAMEN[i], "t": ((p.get("titel") or []) + [""] * 16)[i], "leer": M.muster_leer(p["muster"][i])} for i in range(M.NPAT)],
            "spuren": [{"n": sp["name"], "stumm": bool(sp["p"]["mute"]), "pegel": round(min(1.0, z[5 + i] * 1.5), 2) if z else 0} for i, sp in enumerate(p["spuren"])],
            "szenen": [s is not None for s in p["szenen"]], "filter": p["g"]["filter"], "vol": p["g"]["vol"], "stil": app.stil(), "stile": generator.STIL_NAMEN,
            "live": dict(app.live), "kette": app.e["lied"], "start": app.start_variation() if (not app.spielt() or app.wartet_auf_takt()) else -1,
            "wartet": app.wartet_auf_takt(), "ueb": bool(app.ueb), "rec": app.rec, "master": mastering.fern_stand(app),
            "haelt": bool(getattr(app, "kette_haelt", False)), "eingang": eingang.an(app),
            "radio": radio.stand(app),                       # Radio (ab 1.66): an/aus, Sender, Restzeit, was als Nächstes kommt
            # Melodie: Spielmethode, zweite Stimme und ihr eigener Klang (am Handy ab 1.54)
            "melodie": {"methode": M.spielmethode(p), "methoden": [[k, M.SPIELMETHODE_TEXT[k]] for k in M.SPIELMETHODEN],
                        "bogen": (p.get("bogen") or {}).get("form", ""),
                        "zweit": M.zweitstimme(p), "zweite": [[k, M.ZWEITSTIMME_TEXT[k]] for k in M.ZWEITSTIMME],
                        "zweit_art": (p.get("zweit") or {}).get("art", ""),
                        "zweit_klang": str((p.get("zweit") or {}).get("klang") or "").split("/")[-1]}}


def ausfuehren(app, b):
    """Ein Befehl vom Handy – läuft im Faden der Oberfläche."""
    c, v = b.get("c"), b.get("v")
    if isinstance(v, float) and not (v == v and abs(v) < 1e9):   # NaN/unendlich: kein Wert (sonst spränge z. B. die Lautstärke auf voll)
        return
    if c == "play":
        app.play()
    elif c == "stop":
        app.panik()
    elif c == "muster" and isinstance(v, int) and 0 <= v < M.NPAT:
        app.variation_waehlen(v)
    elif c == "stumm" and isinstance(v, int) and 0 <= v < M.NT:
        app.stumm(v)
    elif c == "szene" and isinstance(v, int) and 0 <= v < 8:
        app.sz_speichern = False
        app.szene(v)
    elif c == "ueb":
        app.uebergang()
    elif c == "wuerfeln":
        app.wuerfeln(app.stil())
    elif c == "stil" and v in generator.STILE:
        app.e["stil"] = v
    elif c == "bpm" and isinstance(v, (int, float)):
        app.glob_aendern("bpm", d=max(-10, min(10, int(v))))
    elif c in ("filter", "vol") and isinstance(v, (int, float)):
        app.glob_aendern(c, wert=float(v))
    elif c == "live" and v in app.live:
        app.live_setzen(v, bool(b.get("an")))
    elif c == "kette":
        app.kette_schalten()
    elif c == "kette_haelt":                                # „Kette hält“ (ab 1.37, am Handy ab 1.40): die laufende Variation in Schleife
        app.kette_halten()
    elif c == "radio":                                      # Radio an/aus (am Handy ab 1.66)
        radio.umschalten(app)
    elif c == "radio_weiter":
        radio.weiter(app)
    elif c == "radio_fest":
        radio.festhalten(app)
    elif c == "radio_gut":
        radio.bewerten(app, bool(b.get("gut", True)))
    elif c == "radio_sender":
        app.radio_sender_weiter(1 if (b.get("d") or 1) > 0 else -1)
    elif c == "eingang":                                    # Eingang (Handpan) hörbar an/aus – dieselbe Einstellung wie am Gerät
        eingang.schalten(app, bool(b["an"]) if isinstance(b.get("an"), bool) else None)
    elif c == "methode" and v in M.SPIELMETHODEN:           # Melodie: Kurz ⇄ Bögen (am Handy ab 1.54)
        app.spielmethode_setzen(v)
    elif c == "zweit" and v in M.ZWEITSTIMME:               # zweite Stimme: aus · im Drop · durchgehend
        app.zweitstimme_setzen(v)
    elif c == "master":                                     # Mastering: an/aus, Lautheit, Wärme, Breite, Synth-Helligkeit
        mastering.vom_handy(app, b)
    elif c in ("wlan_suchen", "wlan_verbinden"):              # WLAN: Netz wählen, Passwort mit der Handy-Tastatur
        netzwahl.vom_handy(app, c, b)
    elif c == "laut":
        app.sz_speichern = False
        for t in range(M.NT):
            if app.projekt["spuren"][t]["p"]["mute"]:
                app.stumm(t)


def starten(app):
    global _server
    if _server is not None or os.environ.get("TM_KEINE_FERN"):
        return

    pin_sicher(app)

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _raus(self, code, typ, daten):
            self.send_response(code)
            self.send_header("Content-Type", typ)
            self.send_header("Content-Length", str(len(daten)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(daten)

        def _darf(self):
            """PIN aus dem Kopf „X-Pin“ (die Seite) oder ?pin=… (das Protokoll als Link). Sonst 401 – die Seite fragt dann danach."""
            frage = self.path.partition("?")[2]
            pin = self.headers.get("X-Pin") or next((t[4:] for t in frage.split("&") if t.startswith("pin=")), "")
            ok, warte = pruefen(app, self.client_address[0], pin)
            if not ok:
                self._raus(401, "application/json", json.dumps({"pin": zugang(app) == "pin", "aus": zugang(app) == "aus", "falsch": bool(pin), "warte": warte}).encode())
            return ok

        def do_GET(self):
            weg = self.path.split("?", 1)[0]
            if weg in ("/", "/index.html"):
                try:
                    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fern.html"), "rb") as f:
                        return self._raus(200, "text/html; charset=utf-8", f.read())
                except OSError:
                    return self._raus(500, "text/plain", b"fern.html fehlt")
            if not self._darf():
                return
            if weg == "/protokoll":                              # für die Fehlersuche: am Handy öffnen, kopieren, schicken
                return self._raus(200, "text/plain; charset=utf-8", app.protokoll_text(120).encode("utf-8"))
            if weg == "/api/wlan":                               # nur lesen – Passwörter kommen hier nie vor
                return self._raus(200, "application/json", json.dumps(app.netz.fuer_handy(), ensure_ascii=False).encode("utf-8"))
            if weg == "/api/stand":
                return self._raus(200, "application/json", json.dumps(app.fern_stand, ensure_ascii=False).encode("utf-8"))
            self._raus(404, "text/plain", b"nicht gefunden")

        def do_POST(self):
            try:
                n = int(self.headers.get("Content-Length", 0))
                if self.path.split("?", 1)[0] != "/api/tun" or not 0 < n < 2048:
                    raise ValueError
                roh = self.rfile.read(n)                     # erst lesen, dann prüfen – sonst reißt die Verbindung beim Absagen ab
                if not self._darf():
                    return
                b = json.loads(roh.decode("utf-8"))
                if not isinstance(b, dict):
                    raise ValueError
                app.fern_q.append(b)
                self._raus(200, "application/json", b'{"ok":true}')
            except (ValueError, OSError):
                self._raus(400, "application/json", b'{"ok":false}')
    try:
        _server = ThreadingHTTPServer(("0.0.0.0", PORT), H)
        _server.daemon_threads = True
        threading.Thread(target=_server.serve_forever, daemon=True).start()
    except OSError as e:
        print("Fernbedienung startet nicht:", e)
