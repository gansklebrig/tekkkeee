#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Schnitt-Fenster (ab 1.08): eine Aufnahme selbst zuschneiden und auf ein Pad einer eigenen Bank legen.

Oben das Wellenbild mit Anfang (grün) und Ende (rot), darunter die Zeilen wie in jeder Liste. Die vier Drehregler sind hier
fest belegt – egal, welche Zeile gewählt ist: 1 = Anfang, 2 = Ende, 3 = Pad, 4 = Bank. Drücken/SEL auf einer Zeile tut, was
dort steht. Nichts hier blockiert: gebaut wird das Fenster in einem Hintergrund-Faden (liest die Bänke von der Karte), Vorhören und
Speichern schreiben im Hintergrund, der Ton lädt den Klang selbst. Beim Zeichnen wird nichts gelesen.
"""
import os
import threading
import time

import numpy as np
import pygame

import bild as B
import mikro

NEUE_BANK = "+ neue Bank"


class Schnitt(B.Liste):
    KOPF_H = 118
    karten_art = "schnitt"
    menue_regler = (0, 1, 2, 3)                             # Einstellungsseite mit festen Reglern: Anfang · Ende · Pad · Bank

    def __init__(self, app, x, daten, vorher=None):
        self.x = np.asarray(x, dtype=np.float32)
        self.daten = daten
        self.n = len(self.x)
        self.von, self.bis = mikro.stille_grenzen(self.x)
        self.huelle = mikro.huelle_bild(self.x, 360)
        eigene = [n for n, _ in mikro.baenke(daten)]
        self.eigene = eigene
        self.belegt = {b: mikro.pads_der_bank(daten, b) for b in eigene}     # einmal lesen – nie beim Zeichnen
        jetzt = app.e.get("pad_bank", "")
        self.bank = jetzt if jetzt in eigene else NEUE_BANK
        self.pad = self._freies_pad()
        self.zuletzt_gedreht = 0.0
        zeilen = [
            {"text": "Anfang (Regler 1)", "wert": lambda: self._zeit(self.von), "dreh": lambda d: self.schieben("von", d)},
            {"text": "Ende (Regler 2)", "wert": lambda: self._zeit(self.bis), "dreh": lambda d: self.schieben("bis", d)},
            {"text": "▶ Vorhören", "wert": lambda: f"{(self.bis - self.von) / mikro.RATE:.2f} s", "ok": self.vorhoeren, "farbe": B.GRUEN},
            {"text": "Stille vorn und hinten abschneiden", "ok": self.stille_weg},
            {"text": "Auf Pad (Regler 3)", "wert": self._pad_text, "dreh": self.pad_dreh},
            {"text": "In Bank (Regler 4)", "wert": lambda: self.bank, "dreh": self.bank_dreh},
            {"text": "✓ Auf das Pad legen", "ok": self.speichern, "farbe": B.GOLD2},
            {"text": "Zerteilen wie bisher (neue Bank: Pad 1 ganz, 2–8 Stücke)", "ok": self.zerteilen},
            {"text": "Verwerfen (die Aufnahme bleibt als „letzte Aufnahme“)", "ok": self.zurueck, "farbe": B.TX2},
        ]
        super().__init__(app, "Schnitt · Aufnahme zuschneiden", zeilen, wahl=0, vorher=vorher)

    # ---- Werte ----
    @staticmethod
    def _zeit(i):
        return f"{i / mikro.RATE:.2f} s"

    def _freies_pad(self):
        if self.bank == NEUE_BANK:
            return 0
        belegt = self.belegt.get(self.bank, [None] * 8)
        return belegt.index(None) if None in belegt else 0

    def _pad_text(self):
        if self.bank == NEUE_BANK:
            return f"Pad {self.pad + 1} · frei"
        alt = self.belegt.get(self.bank, [None] * 8)[self.pad]
        return f"Pad {self.pad + 1} · " + (f"ersetzt „{alt}“" if alt else "frei")

    def schieben(self, was, d):
        """10 ms je Raste; schnell gedreht (unter 0,12 s seit der letzten Raste) 50 ms"""
        jetzt = time.monotonic()
        schritt = int(mikro.RATE * (0.05 if jetzt - self.zuletzt_gedreht < 0.12 else 0.01))
        self.zuletzt_gedreht = jetzt
        luecke = int(mikro.RATE * 0.03)
        if was == "von":
            self.von = max(0, min(self.bis - luecke, self.von + d * schritt))
        else:
            self.bis = min(self.n, max(self.von + luecke, self.bis + d * schritt))

    def pad_dreh(self, d):
        self.pad = (self.pad + int(d)) % 8

    def bank_dreh(self, d):
        wahl = self.eigene + [NEUE_BANK]
        i = wahl.index(self.bank) if self.bank in wahl else len(wahl) - 1
        self.bank = wahl[(i + (1 if d > 0 else -1)) % len(wahl)]
        self.pad = self._freies_pad()

    # ---- Taten ----
    def stille_weg(self):
        v, b = mikro.stille_grenzen(self.x[self.von:self.bis])
        if b - v >= int(mikro.RATE * 0.03):
            self.von, self.bis = self.von + v, self.von + b
        self.app.melde(f"Stille abgeschnitten: {self._zeit(self.von)} – {self._zeit(self.bis)}", 1.5)

    def vorhoeren(self):
        x, von, bis, app = self.x, self.von, self.bis, self.app

        def lauf():
            s = mikro.schnitt_signal(x, von, bis)
            if s is None:
                return app.melde("Zu kurz oder nichts zu hören", 2)
            pfad = os.path.join(mikro.ordner(self.daten), "roh", "vorhoeren.wav")
            try:
                os.makedirs(os.path.dirname(pfad), exist_ok=True)
                mikro.klang.wav_schreiben(pfad, s, mikro.RATE)
            except OSError as e:
                return app.melde(f"Vorhören geht nicht: {e}", 3)
            app.ton.cmd(c="pad_stop")
            app.ton.cmd(c="sample", slot=mikro.VORHOER_PLATZ, pfad=pfad, pad=0.8 * app.pad_wert("pad_laut"))
        threading.Thread(target=lauf, daemon=True).start()

    def speichern(self):
        self.app.schnitt_speichern(self.x, self.von, self.bis, None if self.bank == NEUE_BANK else self.bank, self.pad)

    def zerteilen(self):
        self.app.schnitt_zerteilen(self.x[self.von:self.bis])

    # ---- Drehregler: fest belegt ----
    def nav(self, n):
        if isinstance(n, tuple) and len(n) == 3 and 0 <= n[2] < 4:
            d = n[1]
            [lambda: self.schieben("von", d), lambda: self.schieben("bis", d), lambda: self.pad_dreh(d), lambda: self.bank_dreh(d)][n[2]]()
            self.wahl = (0, 1, 4, 5)[n[2]]
            return
        return super().nav(n)

    # ---- Wellenbild ----
    def kopf_malen(self, s, r):
        B.kasten(s, B.BG, r, 6)
        n = len(self.huelle)
        if n and self.n:
            bw = r.w / n
            a = int(self.von / self.n * n)
            b = int(self.bis / self.n * n)
            mitte = r.centery
            for i, h in enumerate(self.huelle):
                farbe = B.GOLD if a <= i < b else B.LINIE
                hh = max(1, int(h * (r.h / 2 - 4)))
                pygame.draw.line(s, farbe, (int(r.x + i * bw), mitte - hh), (int(r.x + i * bw), mitte + hh))
            xa = int(r.x + self.von / self.n * r.w)
            xb = int(r.x + self.bis / self.n * r.w)
            pygame.draw.line(s, B.GRUEN, (xa, r.y), (xa, r.bottom), 2)
            pygame.draw.line(s, B.ROT, (xb, r.y), (xb, r.bottom), 2)
        B.kasten(s, B.BG, pygame.Rect(r.x + B.S(4), r.y + B.S(2), B.S(300), B.S(16)), 4)
        B.text(s, f"{self.n / mikro.RATE:.1f} s aufgenommen · Schnitt {self._zeit(self.von)} – {self._zeit(self.bis)}", 12,
               (r.x + B.S(8), r.y + B.S(10)), B.TX2, "links")

        def tipp(p):                                         # ins Bild tippen/ziehen: die nähere Marke (Anfang oder Ende) springt dorthin
            pos = int((p[0] - r.x) / max(1, r.w) * self.n)
            if abs(pos - self.von) <= abs(pos - self.bis):
                self.von = max(0, min(self.bis - int(mikro.RATE * 0.03), pos))
            else:
                self.bis = min(self.n, max(self.von + int(mikro.RATE * 0.03), pos))
        self.app.zonen.neu(r, tipp=tipp, drag=tipp)
