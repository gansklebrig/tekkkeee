/* Tekk-Maschine für Android – Hülle um den unveränderten Klang-Kern (engine.c) für WebAssembly.
 *
 * Der Kern bleibt Zeile für Zeile derselbe wie auf dem Zynthian; hier steht nur, was ihm ohne Betriebssystem fehlt:
 * Speicher (malloc/free), memset/memcpy und feste Puffer für Ton, Schritte und Zustand, die der Browser füllt.
 */
#include <stddef.h>
#include <stdint.h>

extern unsigned char __heap_base;
#define SEITE 65536u

void *memset(void *z, int c, size_t n) { unsigned char *p = z; while (n--) *p++ = (unsigned char)c; return z; }
void *memcpy(void *z, const void *q, size_t n) { unsigned char *a = z; const unsigned char *b = q; while (n--) *a++ = *b++; return z; }

/* ---- Speicher: Liste freier Stücke, nach Adresse sortiert; Nachbarn wachsen beim Freigeben wieder zusammen ---- */
typedef struct Frei { size_t n; struct Frei *weiter; } Frei;
static Frei *frei_liste;
static uintptr_t ende;

static void *mehr(size_t n) {
    if (!ende) ende = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15;
    uintptr_t alt = ende, neu = alt + n, hat = (uintptr_t)__builtin_wasm_memory_size(0) * SEITE;
    if (neu > hat) {
        size_t seiten = (neu - hat + SEITE - 1) / SEITE;
        if (__builtin_wasm_memory_grow(0, seiten) == (size_t)-1) return 0;
    }
    ende = neu;
    return (void *)alt;
}
void free(void *p) {
    if (!p) return;
    Frei *b = (Frei *)((char *)p - 16), **z = &frei_liste;
    while (*z && *z < b) z = &(*z)->weiter;
    b->weiter = *z; *z = b;
    if (b->weiter && (char *)b + b->n == (char *)b->weiter) { b->n += b->weiter->n; b->weiter = b->weiter->weiter; }
    for (Frei *v = frei_liste; v && v != b; v = v->weiter)
        if (v->weiter == b && (char *)v + v->n == (char *)b) { v->n += b->n; v->weiter = b->weiter; break; }
}
void *malloc(size_t n) {
    n = ((n + 15) & ~(size_t)15) + 16;                       /* 16 Byte Kopf: Größe des Stücks */
    for (Frei **z = &frei_liste; *z; z = &(*z)->weiter) {
        Frei *b = *z;
        if (b->n < n) continue;
        if (b->n >= n + 64) { Frei *rest = (Frei *)((char *)b + n); rest->n = b->n - n; rest->weiter = b->weiter; *z = rest; b->n = n; }
        else *z = b->weiter;
        return (char *)b + 16;
    }
    Frei *b = mehr(n);
    if (!b) return 0;
    b->n = n;
    return (char *)b + 16;
}
void *calloc(size_t a, size_t b) { void *p = malloc(a * b); if (p) memset(p, 0, a * b); return p; }

#include "../.kern/engine.c"

/* ---- feste Puffer, die der Browser direkt beschreibt und liest ---- */
#define BLOCK 4096
static float ein_l[BLOCK], ein_r[BLOCK], aus_l[BLOCK], aus_r[BLOCK], zustand[64];
static MEv midi_ein[256], midi_aus[256];
static int n_aus;
static uint8_t schritte[NSTEP * 7];

float *tw_ein_l(void) { return ein_l; }
float *tw_ein_r(void) { return ein_r; }
float *tw_aus_l(void) { return aus_l; }
float *tw_aus_r(void) { return aus_r; }
float *tw_zustand(void) { tm_state(zustand); return zustand; }
uint8_t *tw_schritte(void) { return schritte; }
/* Regie (Kern ab Tekk-Maschine 1.15): Zusatzmuster für Fills – alle 8 Spuren × 64 Schritte */
static uint8_t zusatz[NSTEP * 7 * NT];
uint8_t *tw_zusatz(void) { return zusatz; }
void tw_zusatz_setzen(int maske, int stumm, int ab, int len) { tm_zusatz(maske, stumm, ab, len, (const Step *)zusatz); }
/* Lange Bögen und zweite Stimme (Kern ab Tekk-Maschine 1.44): eine Linie bis 256 Schritte je Variation */
static uint8_t lang[LANG_N * 7];
uint8_t *tw_lang(void) { return lang; }
void tw_lang_setzen(int p, int stimme, int len) { tm_set_lang(p, stimme, len, len > 0 ? (const Step *)lang : 0); }
/* Eigener Klang der zweiten Stimme (Kern ab Tekk-Maschine 1.54): Sample-Platz, Stimmung, Ausklang, Pegel und ihre Lagen.
   Die Felder liegen hier, damit die Oberfläche sie füllen kann – tm_zweit_klang bekommt nur Zeiger darauf. */
static int zw_slots[8];
static float zw_basis[8], zw_gain[8];
int *tw_zweit_slots(void) { return zw_slots; }
float *tw_zweit_basis(void) { return zw_basis; }
float *tw_zweit_gain(void) { return zw_gain; }
void tw_zweit_klang(int slot, float tune, float keyref, float decay, float rel, float vol, int n) {
    tm_zweit_klang(slot, tune, keyref, decay, rel, vol, n, zw_slots, zw_basis, zw_gain);
}
/* Lagen einer Spur (ab App 1.80 für die Extra-Spuren 9 … 12) – über dieselben Felder */
void tw_lagen(int t, int n) { tm_set_lagen(t, n, zw_slots, zw_basis, zw_gain); }
uint8_t *tw_midi_ein(void) { return (uint8_t *)midi_ein; }
uint8_t *tw_midi_aus(void) { return (uint8_t *)midi_aus; }
int tw_schritt_bytes(void) { return (int)sizeof(Step); }
void tw_schritte_setzen(int p, int t) { tm_set_steps(p, t, (const Step *)schritte); }
int tw_block(int n, int mit_eingang, int nmi) {
    if (n > BLOCK) n = BLOCK;
    n_aus = 0;
    tm_process(n, mit_eingang ? ein_l : 0, mit_eingang ? ein_r : 0, aus_l, aus_r, midi_ein, nmi, midi_aus, &n_aus, 256);
    return n_aus;
}
float *tw_sample_platz(int n) { return (float *)malloc((size_t)(n + 4) * sizeof(float)); }
void tw_sample_frei(float *p) { free(p); }
