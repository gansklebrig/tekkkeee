#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Zweite Ladung freier Klänge (alle CC0): echte Instrumente und akustische Schlagzeuge – für Downtempo, Dub und alles
Gemütliche. Ergänzt samples/frei und hängt die Herkunft an samples/frei/LIZENZ.md an.

  python3 werkzeug/mehr_bauen.py <ordner-mit-den-quellen> [--plan]     (--plan: nur zeigen, was gewählt würde)

Quellen (jeweils `git clone --filter=blob:none --no-checkout`, die Dateien werden einzeln geholt):
  VCSL                                  https://github.com/sgossner/VCSL                      CC0
  VSCO-2-CE                             https://github.com/sgossner/VSCO-2-CE                 CC0   (Versilian Studios Chamber Orchestra 2, Community Edition:
                                                                                                     Streicher, Holz, Blech, Pauken – das klassische Orchester)
  karoryfer.meatbass                    https://github.com/sfzinstruments/karoryfer.meatbass  CC0   (Kontrabass)
  karoryfer.growlybass                  …/karoryfer.growlybass                                CC0   (E-Bass)
  dsmolken.double-bass                  …/dsmolken.double-bass                                CC0   (Kontrabass, gezupft)
  karoryfer.black-and-green-guitars     …/karoryfer.black-and-green-guitars                   CC0   (E-Gitarren)
  karoryfer.emilyguitar                 …/karoryfer.emilyguitar                               CC0   (Gitarre)
  karoryfer.shinyguitar                 …/karoryfer.shinyguitar                               CC0   (Stahlsaiten- und Jazzgitarre)
  karoryfer.weresax                     …/karoryfer.weresax                                   CC0   (Altsaxofon)
  virtuosity_drums                      …/virtuosity_drums                                    CC0   (Schlagzeug, auch „lofi“; Percussion)
  karoryfer.swirly-drums                …/karoryfer.swirly-drums                              CC0   (Besen-Schlagzeug, Cajon, Darbuka, Djembe)
  karoryfer.big-rusty-drums             …/karoryfer.big-rusty-drums                           CC0   (großes altes Schlagzeug)
  karoryfer.frankensnare                …/karoryfer.frankensnare                              CC0   (viele Snares)
  karoryfer.gogodze-phu-vol-i           …/karoryfer.gogodze-phu-vol-i                         CC0   (Bobobo-Trommeln, Cajon)
  karoryfer.bear-sax                    …/karoryfer.bear-sax                                  CC0   (Baritonsaxofon)
  karoryfer.war-tuba                    …/karoryfer.war-tuba                                  CC0   (Tuba)
  karoryfer.caveman-cosmonaut           …/karoryfer.caveman-cosmonaut                         CC0   (Pfeifenorgel, einzelne Register)
  karoryfer.pastabass                   …/karoryfer.pastabass                                 CC0   (vier E-Bässe)
In jedem dieser Repos liegt die Lizenz als Datei (CC0 1.0 Universal) bzw. steht bei VCSL im README."""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frei_bauen as FB  # noqa: E402

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIEL = os.path.join(HIER, "samples", "frei")
FB.MAX.update(taste=3.0, saite=2.8, blas=2.5, streich=2.8)
SF = "https://github.com/sfzinstruments/"
REPOS = {"VCSL": "https://github.com/sgossner/VCSL", "VSCO-2-CE": "https://github.com/sgossner/VSCO-2-CE", **{n: SF + n for n in (
    "karoryfer.meatbass", "karoryfer.growlybass", "dsmolken.double-bass", "karoryfer.black-and-green-guitars", "karoryfer.emilyguitar",
    "karoryfer.shinyguitar", "karoryfer.weresax", "virtuosity_drums", "karoryfer.swirly-drums", "karoryfer.big-rusty-drums",
    "karoryfer.frankensnare", "karoryfer.gogodze-phu-vol-i", "karoryfer.bear-sax", "karoryfer.war-tuba", "karoryfer.caveman-cosmonaut", "karoryfer.pastabass")}}
C2, C3, C4, C5 = 36, 48, 60, 72
# (Repo, Ordner-Muster, Datei-Muster, Gruppe, Name, Töne (MIDI) ODER Anzahl)
REGELN = [
    ("VCSL", r"Grand Piano, Steinway B", r"JHPiano_Sus_Close_.*_vl3_rr1", "taste", "Flügel", [C2, 43, C3, 55, C4, 67, C5]),
    ("VCSL", r"Upright Piano, Knight", r"Player_vl2_rr1_", "taste", "Klavier", [C3, 55, C4, C5]),
    ("VCSL", r"TX81Z/FM Piano", r"_vl2", "taste", "E-Piano", [C2, C3, 55, C4, C5]),
    ("VCSL", r"TX81Z/FM Piano", r"_vl2", "bass", "FM Tief", [24, 31]),
    ("VCSL", r"TX81Z/Clavisynth", r"_vl2", "taste", "Clavi", [C2, C3, C4]),
    ("VCSL", r"TX81Z/Piano 1", r"_vl2", "taste", "Digitalpiano", [C3, C4]),
    ("VCSL", r"Pipe Organ", r"Man3Open", "taste", "Orgel", [C2, 45, 51, C4]),
    ("VCSL", r"Renaissance Organ", r".", "taste", "Truhenorgel", [C3, C4]),
    ("VCSL", r"Harpsichord, French", r".", "taste", "Cembalo", [C3, C4]),
    ("VCSL", r"Concert Harp", r"KSHarp_.*_mf", "saite", "Harfe", [C3, 55, C4, 67, C5]),
    ("VCSL", r"Folk Harp", r"Normal_.*_v2_RR1", "saite", "Volksharfe", [43, 55, 62]),
    ("VCSL", r"Psaltery", r"Pluck_rr1", "saite", "Psalter", [58, 64, 70]),
    ("VCSL", r"Psaltery", r"LongBow_rr1", "atmo", "Psalter Bogen", [58, 64]),
    ("VCSL", r"Dan Tranh", r"^[A-G]#?\d_f_1", "saite", "Dan Tranh", [47, 56, 63]),
    ("VCSL", r"Strumstick", r"Finger_.*_vl2_rr1", "saite", "Strumstick", [50, 55, 62]),
    ("VCSL", r"Didgeridoo", r"Sus", "blas", "Didgeridoo", 3),
    ("VCSL", r"Didgeridoo", r"Bark", "blas", "Didgeridoo Stoß", 2),
    ("VCSL", r"Tenor Saxophone", r"NV_Main_.*_vl2_rr1", "blas", "Tenorsax", [43, 50, 55, C4]),
    ("VCSL", r"Tenor Saxophone", r"Staccato_Main_.*_vl2_rr1", "blas", "Tenorsax kurz", [C3, 55]),
    ("VCSL", r"Ocarina, Typical", r"Sus_[A-G]#?\d\.wav", "blas", "Okarina", [64, 69, C5]),
    ("VCSL", r"Harmonica-Hohner-Special20-C", r"Normal_[A-G]", "blas", "Mundharmonika", [C4, 67, C5]),
    ("VCSL", r"Baroque Tenor Recorder", r".", "blas", "Blockflöte", [C4, 67]),
    ("VCSL", r"Baroque Bass Recorder", r".", "blas", "Bassflöte", [C3, 55]),
    ("VCSL", r"Aerophones/Free Aerophones/Siren", r".", "fx", "Handsirene", 2),
    ("karoryfer.meatbass", r"Samples/pizz", r"_vl3_rr1", "bass", "Kontrabass", [28, 33, 38, 43]),
    ("karoryfer.meatbass", r"Samples/arco$", r"_vl3_down", "bass", "Kontrabass Bogen", [28, 33, 40]),
    ("dsmolken.double-bass", r"^pizz$", r"pizz_[a-g]b?\d_ma", "bass", "Jazzbass", [31, 36, 43]),
    ("karoryfer.growlybass", r"sustain", r"_f_rr1", "bass", "E-Bass", [28, 33, 38, 43]),
    ("karoryfer.growlybass", r"staccato", r"_rr1", "bass", "E-Bass kurz", [33, 40]),
    ("karoryfer.black-and-green-guitars", r"green/ord", r"twang_.*_mf_rr1", "saite", "E-Gitarre", [40, 45, 50, 55, 59, 64]),
    ("karoryfer.black-and-green-guitars", r"black/ord", r"_mf_rr1", "saite", "E-Gitarre dunkel", [45, 52, 57]),
    ("karoryfer.black-and-green-guitars", r"green/stac", r"_rr1", "saite", "E-Gitarre kurz", [52, 57, 64]),
    ("karoryfer.emilyguitar", r"notes", r"_mf_rr1", "saite", "Gitarre", [52, 57, 62, 67]),
    ("karoryfer.shinyguitar", r"Samples/acoustic", r"^[a-g]b?\d_vl3_rr1_1", "saite", "Stahlgitarre", [45, 52, 57, 64]),
    ("karoryfer.shinyguitar", r"Samples/electric", r"^[a-g]b?\d_vl3_rr1_2", "saite", "Jazzgitarre", [45, 52, 59]),
    ("karoryfer.weresax", r"Samples/alto", r"_p_rr1_cnd", "blas", "Altsax", [55, C4, 64]),
    ("virtuosity_drums", r"Samples/lofi/kick", r"snoff", "kick", "Lofi", 2),
    ("virtuosity_drums", r"Samples/mid/kick", r"snoff", "kick", "Akustik", 2),
    ("virtuosity_drums", r"Samples/lofi/snare$", r"center", "snare", "Lofi", 2),
    ("virtuosity_drums", r"Samples/lofi/snare$", r"crossstick", "snare", "Lofi Rim", 2),
    ("virtuosity_drums", r"Samples/lofi/snare$", r"rimshot", "snare", "Lofi Knall", 1),
    ("virtuosity_drums", r"Samples/mid/snare$", r"center", "snare", "Akustik", 2),
    ("virtuosity_drums", r"Samples/mid/snare$", r"crossstick", "snare", "Rim Holz", 2),
    ("virtuosity_drums", r"Samples/lofi/hh", r".", "hat", "Lofi", 4),
    ("virtuosity_drums", r"Samples/mid/hh", r".", "hat", "Akustik", 4),
    ("virtuosity_drums", r"Samples/mid/ride", r".", "hat", "Ride Akustik", 2),
    ("virtuosity_drums", r"Samples/lofi/ltom", r"center", "perc", "Lofi Tom tief", 1),
    ("virtuosity_drums", r"Samples/lofi/htom", r"center", "perc", "Lofi Tom hoch", 1),
] + [("virtuosity_drums", rf"Samples/perc/{mic}/{was}$", r".", "perc", name, n) for was, mic, name, n in [
    ("agogo", "close", "Agogo V", 2), ("bongoh", "close", "Bongo hoch", 2), ("bongol", "close", "Bongo tief", 2), ("cabasa", "close", "Cabasa V", 1),
    ("claves", "close", "Claves V", 1), ("conga", "close", "Conga V", 3), ("cowbell", "close", "Kuhglocke V", 1), ("guiro", "close", "Guiro V", 2),
    ("shaker", "close", "Shaker V", 2), ("tambourine", "close", "Tamburin V", 2), ("triangle", "close", "Triangel V", 1), ("tumba", "close", "Tumba", 2),
    ("vibraslap", "close", "Vibraslap V", 1), ("cuica", "oh", "Cuica", 2), ("timbales", "oh", "Timbales", 2), ("woodblock", "oh", "Holzblock V", 1)]] + [
    ("karoryfer.swirly-drums", rf"^Samples/{was}$", r"_rr1", g, name, n) for was, g, name, n in [
        ("cajon_kick", "kick", "Cajon", 2), ("kick_buzz", "kick", "Schnarr", 1), ("marching_kick", "kick", "Pauke", 2),
        ("snare_main", "snare", "Besen", 2), ("snare_dig", "snare", "Besen Stich", 1), ("snare_edge", "snare", "Besen Rand", 1),
        ("snare_flutter", "snare", "Besen Flattern", 1), ("snare_stir", "snare", "Besen Rühren", 2),
        ("hat_closed", "hat", "Besen zu", 2), ("hat_tight", "hat", "Besen eng", 1), ("hat_half", "hat", "Besen halb", 1), ("hat_open", "hat", "Besen offen", 2),
        ("hat_foot", "hat", "Besen Fuß", 1), ("hat_sizzling", "hat", "Besen Sizzle", 1), ("ride", "hat", "Besen Ride", 2), ("splash", "hat", "Besen Splash", 1),
        ("darbouka", "perc", "Darbuka S", 3), ("djembe", "perc", "Djembe", 3), ("hbongo", "perc", "Bongo S hoch", 1), ("lbongo", "perc", "Bongo S tief", 1),
        ("cowbell", "perc", "Kuhglocke S", 1), ("tom_floor", "perc", "Standtom", 1), ("tom_mhi", "perc", "Tom Besen", 1)]] + [
    ("karoryfer.big-rusty-drums", r"kick_24/kick/kick$", r"_rr1", "kick", "Rost", 2),
    ("karoryfer.big-rusty-drums", r"snare_14/center/top$", r"_rr1", "snare", "Rost", 2),
    ("karoryfer.big-rusty-drums", r"hihat_14/cl/cl$", r"_rr1", "hat", "Rost zu", 2),
    ("karoryfer.big-rusty-drums", r"hihat_14/chik/cl$", r"_rr1", "hat", "Rost Tritt", 1),
    ("karoryfer.big-rusty-drums", r"hihat_14/ho/cl$", r"_rr1", "hat", "Rost halb", 1),
    ("karoryfer.big-rusty-drums", r"hihat_14/open/cl$", r"_rr1", "hat", "Rost offen", 2),
    ("karoryfer.big-rusty-drums", r"hihat_14/cl_brush/cl$", r"_rr1", "hat", "Rost Besen", 1),
] + [("karoryfer.frankensnare", rf"Samples/{was}/top$", r"_rr1", "snare", name, n) for was, name, n in [
    ("14a_basic", "Franken 14", 1), ("13b_rimshot", "Franken Rimshot", 1), ("14p_muted", "Franken gedämpft", 1), ("14d_brush", "Franken Besen", 1),
    ("10_basic", "Franken klein", 1), ("20_basic", "Franken groß", 1), ("22_spring", "Franken Feder", 1), ("13b_tamb", "Franken Schellen", 1)]] + [
    ("karoryfer.frankensnare", r"Samples/xtra_claps", r"_rr1", "snare", "Klatscher", 2),
    ("karoryfer.gogodze-phu-vol-i", r"Samples/bobobo", r"bass_.*_rr1", "perc", "Bobobo tief", 2),
    ("karoryfer.gogodze-phu-vol-i", r"Samples/bobobo", r"treble_.*_rr1", "perc", "Bobobo hoch", 2),
    ("karoryfer.gogodze-phu-vol-i", r"Samples/cajon/dyn", r"_rr1", "perc", "Cajon G", 4),
    # ---- dritte Ladung: noch mehr Instrumente ----
    ("VCSL", r"Grand Piano, Kawai(/|$)", r"GPiano_sus_.*_v3_rr1", "taste", "Kawai", [C2, C3, 55, C4, 67, C5, 84]),
    ("VCSL", r"Upright Piano, Yamaha", r"Upright1_Sus_.*_vl2_rr1", "taste", "Pianino", [C3, C4, C5]),
    ("VCSL", r"Grand Piano, Steinway B", r"JHPiano_Sus_Close_.*_vl2_rr1", "taste", "Flügel leise", [C3, C4, C5, 84]),
    ("VCSL", r"Harpsichord, Italian", r".", "taste", "Cembalo I", [C3, C4]),
    ("VCSL", r"Harpsichord, Flemish", r".", "taste", "Cembalo F", [C3, C4, C5]),
    ("VCSL", r"Pipe Organ", r"Man3Quiet", "taste", "Orgel leise", [C2, C3, C4]),
    ("VCSL", r"Pipe Organ", r"Pedal_", "bass", "Orgelpedal", [28, 33]),
    ("VCSL", r"Renaissance Organ", r".", "taste", "Truhenorgel hoch", [67, C5]),
    ("VCSL", r"Concert Harp", r"KSHarp_.*_f1", "saite", "Harfe laut", [C2, 43, 79, 84]),
    ("VCSL", r"Folk Harp", r"Normal_.*_v2_RR1", "saite", "Volksharfe hoch", [67, 74]),
    ("VCSL", r"Strumstick", r"Finger_.*_vl3_rr1", "saite", "Strumstick laut", [50, 57, 62]),
    ("VCSL", r"Dan Tranh", r"vib_mf_1", "saite", "Dan Tranh Vibrato", [51, 58]),
    ("VCSL", r"Harmonica-Hohner-Super64", r".", "blas", "Chromonika", [C4, 67, C5]),
    ("VCSL", r"Harmonica-Hohner-Special20-C", r"Vib_[A-G]", "blas", "Mundharmonika Vibrato", [C4, C5]),
    ("VCSL", r"Saxello", r".", "blas", "Saxello", [C4, 65, 70]),
    ("VCSL", r"Tenor Saxophone", r"Vib_Main", "blas", "Tenorsax Vibrato", [C3, 55]),
    ("VCSL", r"Ocarina, Small", r".", "blas", "Okarina klein", [C5, 79]),
    ("VCSL", r"Ocarina, Typical", r"SusVib_[A-G]#?\d\.wav", "blas", "Okarina Vibrato", [66, 70]),
    ("VCSL", r"Baroque Alto Recorder", r".", "blas", "Altflöte", [65, C5]),
    ("VCSL", r"Baroque Soprano Recorder", r".", "blas", "Sopranflöte", [C5, 79]),
    ("VCSL", r"Psaltery", r"Spic_rr1", "saite", "Psalter Bogen kurz", [C4, 66]),
    ("karoryfer.bear-sax", r"Samples", r"_vl3_rr1", "blas", "Baritonsax", [33, 40, 45, 52]),
    ("karoryfer.war-tuba", r"Samples", r"_s_vl2_rr1_cnd", "blas", "Tuba", [28, 33, 40]),
    ("karoryfer.caveman-cosmonaut", r"Samples", r"^flutes_", "taste", "Pfeifenorgel Flöten", [C3, C4, C5]),
    ("karoryfer.caveman-cosmonaut", r"Samples", r"^clarinet_", "taste", "Pfeifenorgel Klarinette", [C4, 67]),
    ("karoryfer.caveman-cosmonaut", r"Samples", r"^trompette_", "taste", "Pfeifenorgel Trompete", [C4, 67]),
    ("karoryfer.caveman-cosmonaut", r"Samples", r"^trombone_", "taste", "Pfeifenorgel Posaune", [C3, 55]),
    ("karoryfer.caveman-cosmonaut", r"Samples", r"^all_all_all_", "taste", "Pfeifenorgel voll", [C3, C4]),
    ("karoryfer.caveman-cosmonaut", r"Samples", r"^bass_16_2_", "bass", "Orgelbass", [36, 43]),
    ("karoryfer.pastabass", r"samples/fetuccine", r"_vl3_rr1", "bass", "E-Bass F", [28, 33, 38, 43]),
    ("karoryfer.pastabass", r"samples/linguine", r"_vl3_rr1", "bass", "E-Bass L", [28, 36, 43]),
    ("karoryfer.pastabass", r"samples/tagliatelle", r"_vl2_rr1", "bass", "E-Bass T", [33, 40]),
    ("karoryfer.pastabass", r"samples/spaghetti", r"_vl2_rr1", "bass", "E-Bass S", [28, 38]),
    # ---- vierte Ladung: das klassische Orchester ----
    ('VSCO-2-CE', 'Strings/Solo Violin/Arco Vib', '.', 'streich', 'Violine', [55, 60, 67, 72, 79, 84]),
    ('VSCO-2-CE', 'Strings/Solo Violin/Pizz', 'v2|V2|.', 'streich', 'Violine Pizzicato', [60, 67, 72]),
    ('VSCO-2-CE', 'Strings/Solo Violin/spic', '.', 'streich', 'Violine kurz', [60, 67, 74]),
    ('VSCO-2-CE', 'Strings/Solo Violin/Trem', '.', 'streich', 'Violine Tremolo', [62, 69]),
    ('VSCO-2-CE', 'Strings/Violin Section/susVib', '.', 'streich', 'Geigen', [55, 62, 67, 72, 79]),
    ('VSCO-2-CE', 'Strings/Violin Section/Pizz', '.', 'streich', 'Geigen Pizzicato', [60, 67, 74]),
    ('VSCO-2-CE', 'Strings/Violin Section/Spic', '.', 'streich', 'Geigen kurz', [60, 67, 72]),
    ('VSCO-2-CE', 'Strings/Violin Section/Trem', '.', 'streich', 'Geigen Tremolo', [60, 67]),
    ('VSCO-2-CE', 'Strings/Viola Section/susvib', '.', 'streich', 'Bratschen', [48, 55, 60, 67]),
    ('VSCO-2-CE', 'Strings/Viola Section/pizz', '.', 'streich', 'Bratschen Pizzicato', [55, 62]),
    ('VSCO-2-CE', 'Strings/Viola Section/spic', '.', 'streich', 'Bratschen kurz', [55, 62]),
    ('VSCO-2-CE', 'Strings/Cello Section/susvib', '.', 'streich', 'Celli', [36, 43, 48, 55]),
    ('VSCO-2-CE', 'Strings/Cello Section/pizzT', '.', 'streich', 'Celli Pizzicato', [36, 43, 48]),
    ('VSCO-2-CE', 'Strings/Cello Section/spic', '.', 'streich', 'Celli kurz', [36, 43, 48]),
    ('VSCO-2-CE', 'Strings/Cello Section/trem', '.', 'streich', 'Celli Tremolo', [43, 48]),
    ('VSCO-2-CE', 'Strings/Solo Contrabass/SusVib', '.', 'bass', 'Kontrabass gestrichen', [28, 33, 38]),
    ('VSCO-2-CE', 'Strings/Solo Contrabass/Pizz', '.', 'bass', 'Kontrabass Pizzicato', [28, 33, 40]),
    ('VSCO-2-CE', 'Strings/Solo Contrabass/Spic', '.', 'bass', 'Kontrabass kurz', [28, 36]),
    ('VSCO-2-CE', 'Woodwinds/Flute/susvib', '.', 'blas', 'Querflöte', [60, 67, 72, 79]),
    ('VSCO-2-CE', 'Woodwinds/Flute/stac', '.', 'blas', 'Querflöte kurz', [67, 72, 79]),
    ('VSCO-2-CE', 'Woodwinds/Flute/susNV', '.', 'blas', 'Querflöte gerade', [65, 74]),
    ('VSCO-2-CE', 'Woodwinds/Piccolo/Sus', '.', 'blas', 'Piccolo', [84]),
    ('VSCO-2-CE', 'Woodwinds/Oboe/Vib', '.', 'blas', 'Oboe', [60, 65, 70, 77]),
    ('VSCO-2-CE', 'Woodwinds/Oboe/Stacc', 'rr1', 'blas', 'Oboe kurz', [62, 67, 74]),
    ('VSCO-2-CE', 'Woodwinds/Clarinet/susLong', '.', 'blas', 'Klarinette B', [50, 55, 60, 67, 74]),
    ('VSCO-2-CE', 'Woodwinds/Clarinet/stac', 'rr1', 'blas', 'Klarinette B kurz', [55, 62, 69]),
    ('VSCO-2-CE', 'Woodwinds/Bassoon/vib', '.', 'blas', 'Fagott', [36, 43, 48, 55]),
    ('VSCO-2-CE', 'Woodwinds/Bassoon/stac', '.', 'blas', 'Fagott kurz', [41, 48]),
    ('VSCO-2-CE', 'Brass/F Horn/sus', '.', 'blas', 'Horn', [41, 48, 55, 60]),
    ('VSCO-2-CE', 'Brass/F Horn/stac', '.', 'blas', 'Horn kurz', [48, 55]),
    ('VSCO-2-CE', 'Brass/F Horn/mute', '.', 'blas', 'Horn gestopft', [53]),
    ('VSCO-2-CE', 'Brass/Trumpet/susvib', '.', 'blas', 'Trompete', [58, 63, 67, 72]),
    ('VSCO-2-CE', 'Brass/Trumpet/stac', '.', 'blas', 'Trompete kurz', [60, 67, 72]),
    ('VSCO-2-CE', 'Brass/Trumpet/harmonM-sus', '.', 'blas', 'Trompete Dämpfer', [62, 69]),
    ('VSCO-2-CE', 'Brass/Tenor Trombone/sus', '.', 'blas', 'Posaune', [40, 46, 53, 58]),
    ('VSCO-2-CE', 'Brass/Tenor Trombone/stac', '.', 'blas', 'Posaune kurz', [46, 53]),
    ('VSCO-2-CE', 'Brass/Tuba/sus', '.', 'blas', 'Basstuba', [29, 34, 41]),
    ('VSCO-2-CE', 'Brass/Tuba/stac', '.', 'blas', 'Basstuba kurz', [34]),
    ('VSCO-2-CE', 'Keys/Upright Nr1', '_mf_RR1', 'taste', 'Klavier alt', [36, 48, 60, 72]),
    ('VSCO-2-CE', 'Percussion/Xylo', '.', 'ton', 'Xylophon', [65, 72, 79]),
    ('VSCO-2-CE', 'Percussion/Marimba', '.', 'ton', 'Marimba Konzert', [48, 60]),
    ('VSCO-2-CE', 'Percussion/Glock', '.', 'ton', 'Glockenspiel Konzert', [79, 84]),
    ('VSCO-2-CE', 'Percussion/Timpani$', 'Hit', 'perc', 'Pauke', 4),
    ('VSCO-2-CE', 'Percussion/Timpani/Rolls', '.', 'fx', 'Paukenwirbel', 2),
    ('VSCO-2-CE', 'VSCO 1 Percussion/varMetal/Gong', '.', 'fx', 'Gong Konzert', 2),
    ('VSCO-2-CE', 'VSCO 1 Percussion/drums/snare', '.', 'snare', 'Konzert', 3),
    ('VSCO-2-CE', 'VSCO 1 Percussion/drums/bass', '.', 'kick', 'Konzert', 2),
    ('VSCO-2-CE', 'VSCO 1 Percussion/varWood/log_drum', '.', 'perc', 'Schlitztrommel K', 3),
]
NOTE = re.compile(r"^([A-Ga-g])([#b]?)(-?\d)$")
STUFE = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}


def ton(datei):
    for t in re.split(r"[_.\- ]", os.path.basename(datei)):
        m = NOTE.match(t)
        if m:
            return STUFE[m.group(1).lower()] + {"#": 1, "b": -1, "": 0}[m.group(2)] + 12 * (int(m.group(3)) + 1)
    return None


def staerke(datei):
    m = re.search(r"vl(\d+)", datei)
    return int(m.group(1)) if m else 0


def liste(repo_ordner):
    aus = subprocess.run(["git", "-C", repo_ordner, "ls-tree", "-r", "--name-only", "HEAD"], capture_output=True, text=True, check=True).stdout
    return [z for z in aus.splitlines() if z.lower().endswith((".wav", ".flac"))]


def waehlen(dateien, ordner, muster, was):
    k = [d for d in dateien if re.search(ordner, os.path.dirname(d)) and re.search(muster, os.path.basename(d))
         and not re.search(r"(?i)(^|[_\-])rel(ease)?([_.\-]|$)|[a-z]Rel_|_Rel_|noise|PedO", os.path.basename(d))]     # keine Loslass- und Nebengeräusche
    if isinstance(was, int):                                    # Schlagwerk: n Stück, gleichmäßig über die Arten verteilt, eher kräftig
        arten = {}
        for d in k:
            arten.setdefault(re.sub(r"_?vl\d+|_?rr\d+", "", os.path.basename(d)), []).append(d)
        raus = []
        namen = sorted(arten)
        for i in range(min(was, len(namen))):
            g = sorted(arten[namen[i * len(namen) // min(was, len(namen))]], key=staerke)
            raus.append(g[min(len(g) - 1, int(len(g) * 0.72))])
        if len(namen) == 1 and was > 1:                         # nur eine Art: verschiedene Anschlagstärken
            g = sorted(arten[namen[0]], key=staerke)
            raus = [g[min(len(g) - 1, int(len(g) * a))] for a in ([0.55, 0.85] if was == 2 else [0.4, 0.65, 0.9, 0.99][:was])]
        return list(dict.fromkeys(raus))
    mit = [(ton(d), d) for d in k if ton(d) is not None]
    raus = []
    for ziel in was:
        if mit:
            n, d = min(mit, key=lambda e: (abs(e[0] - ziel), e[1]))
            if abs(n - ziel) <= 4 and d not in raus:
                raus.append(d)
    return raus


def holen(repo_ordner, pfad, cache):
    ziel = os.path.join(cache, re.sub(r"[^A-Za-z0-9._-]", "_", os.path.basename(repo_ordner) + "__" + pfad))
    if not os.path.exists(ziel) or os.path.getsize(ziel) < 100:
        with open(ziel, "wb") as f:
            subprocess.run(["git", "-C", repo_ordner, "cat-file", "-p", f"HEAD:{pfad}"], stdout=f, check=True)
    return ziel


def main(quellen, nur_plan=False):
    cache = os.path.join(quellen, "cache")
    os.makedirs(cache, exist_ok=True)
    listen, zeilen, zahl = {}, {}, {}
    if not nur_plan:                                            # was diese Ladung früher gebaut hat, erst weg – dann bleibt nichts Verwaistes liegen
        try:
            eigen = open(os.path.join(ZIEL, "LIZENZ.md"), encoding="utf-8").read().split("## Zweite Ladung")[1].split("\n## ")[0]
            for name in re.findall(r"^\| ([^|]+) \| `", eigen, re.M):
                if os.path.exists(os.path.join(ZIEL, name + ".wav")):
                    os.remove(os.path.join(ZIEL, name + ".wav"))
        except (OSError, IndexError):
            pass
    try:
        alt_eigen = open(os.path.join(ZIEL, "LIZENZ.md"), encoding="utf-8").read().split("## Zweite Ladung")[1]
    except (OSError, IndexError):
        alt_eigen = ""
    for repo, ordner, muster, g, name, was in REGELN:
        ro = os.path.join(quellen, repo)
        if repo not in listen:
            listen[repo] = liste(ro)
        gew = waehlen(listen[repo], ordner, muster, was)
        if not gew:
            print("NICHTS GEFUNDEN:", repo, ordner, muster)
        for pfad in gew:
            zahl[(g, name)] = zahl.get((g, name), 0) + 1
            voll = f"{g} {name} {zahl[(g, name)]}"
            if nur_plan:
                print(f"{voll:34s} ← {repo}: {pfad}")
                continue
            if os.path.exists(os.path.join(ZIEL, voll + ".wav")):
                if f"| {voll} |" not in alt_eigen:
                    raise SystemExit(f"Name schon vergeben (ältere Ladung): {voll}")
                os.remove(os.path.join(ZIEL, voll + ".wav"))
            try:
                if FB.schreiben(ZIEL, voll, FB.lesen(holen(ro, pfad, cache)), g):
                    zeilen.setdefault(repo, []).append(f"| {voll} | `{pfad}` |")
            except subprocess.CalledProcessError as e:
                print("FEHLT:", repo, pfad, e)
    if nur_plan:
        return
    liz = os.path.join(ZIEL, "LIZENZ.md")
    txt = open(liz, encoding="utf-8").read()
    marke = "\n## Zweite Ladung: Instrumente und akustische Schlagzeuge"
    rest = txt.split(marke)[1] if marke in txt else ""
    danach = ("\n## " + rest.split("\n## ", 1)[1]) if "\n## " in rest else ""
    txt = txt.split(marke)[0].rstrip() + "\n" + marke + "\n\nGebaut mit `werkzeug/mehr_bauen.py`. Alle Quellen stehen unter **CC0 1.0** (Lizenzdatei im jeweiligen Repo).\n"
    for repo, zs in zeilen.items():
        txt += f"\n### {repo}\n\n{REPOS[repo]}\n\n| Klang | Datei |\n|---|---|\n" + "\n".join(zs) + "\n"
    open(liz, "w", encoding="utf-8").write(txt.rstrip("\n") + "\n" + danach)
    print(sum(len(z) for z in zeilen.values()), "Klänge geschrieben")


if __name__ == "__main__":
    main(sys.argv[1], "--plan" in sys.argv)
