#!/bin/bash
# Baut den Klang-Kern (engine.c der Tekk-Maschine, unverändert) als WebAssembly.   Aufruf: kern_bauen.sh <engine.c> <ziel.wasm>
set -e
HIER="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$HIER/.kern"
cp "$1" "$HIER/.kern/engine.c"
CLANG="${CLANG:-clang}"
"$CLANG" --target=wasm32 -O2 -nostdlib -ffreestanding -fno-builtin -I"$HIER/kern/inc" \
  -Wall -Wextra -Wno-unused-parameter \
  -Wl,--no-entry -Wl,--export-dynamic -Wl,--allow-undefined -Wl,--initial-memory=8388608 -Wl,-z,stack-size=262144 \
  -Wl,--export=tm_init -Wl,--export=tm_set_g -Wl,--export=tm_get_g -Wl,--export=tm_set_p -Wl,--export=tm_set_len \
  -Wl,--export=tm_set_tlen -Wl,--export=tm_set_sample -Wl,--export=tm_set_mip -Wl,--export=tm_play -Wl,--export=tm_szene -Wl,--export=tm_queue -Wl,--export=tm_queue_art -Wl,--export=tm_master -Wl,--export=tm_master_get \
  -Wl,--export=tm_zusatz_aus -Wl,--export=tm_regie_versatz -Wl,--export=tm_regie_klang -Wl,--export=tm_regie_aus -Wl,--export=tm_luecke_pegel -Wl,--export=tw_zusatz -Wl,--export=tw_zusatz_setzen \
  -Wl,--export=tw_lang -Wl,--export=tw_lang_setzen -Wl,--export=tm_zweit -Wl,--export=tm_lang_gleich \
  -Wl,--export=tw_zweit_klang -Wl,--export=tw_zweit_slots -Wl,--export=tw_zweit_basis -Wl,--export=tw_zweit_gain \
  -Wl,--export=tm_extra -Wl,--export=tm_extra_maske -Wl,--export=tw_lagen -Wl,--export=tm_textur -Wl,--export=tm_textur_aus -Wl,--export=tm_fx -Wl,--export=tm_fx_aus -Wl,--export=tm_folge_b \
  -Wl,--export=tm_trigger -Wl,--export=tm_release -Wl,--export=tm_pad -Wl,--export=tm_pad_stop -Wl,--export=tm_pad_send -Wl,--export=tm_pad_fx -Wl,--export=tm_pad_radio \
  -Wl,--export=tw_ein_l -Wl,--export=tw_ein_r -Wl,--export=tw_aus_l -Wl,--export=tw_aus_r -Wl,--export=tw_zustand \
  -Wl,--export=tw_schritte -Wl,--export=tw_midi_ein -Wl,--export=tw_midi_aus -Wl,--export=tw_schritt_bytes \
  -Wl,--export=tw_schritte_setzen -Wl,--export=tw_block -Wl,--export=tw_sample_platz -Wl,--export=tw_sample_frei \
  -o "$2" "$HIER/kern/huelle.c"
echo "Kern gebaut: $2 ($(stat -c %s "$2") Bytes)"
